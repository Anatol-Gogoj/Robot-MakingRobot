# The library folder of the mask generator (issue 565): one change per run, IDs used once, crashes, other writers.

import json
import os
import threading
import unittest

from helpers import FlowCase, L, MaskId


class Library(FlowCase):
    def setUp(self):
        super().setUp()
        self.Source = os.path.join(self.Dir, "a.txt")
        with open(self.Source, "w") as f:
            f.write("x")

    def Item(self, design="d-P", revision=1, pol="P", n=1, number=0):
        d = L.NewDesign(design, number or self.Library.Number(design), revision, pol, [[[0, 0, 0], [1, 0, 0], [0, 1, 0]]], [], (0, 0), [], "", "t")
        m = L.NewMask(MaskId("20260105", n), design, revision, pol, "f", "1", "t")
        return dict(Record=d, Files={"Dxf": self.Source}), dict(Record=m, Files={"Step": self.Source})

    def Add(self, library=None, **k):
        d, m = self.Item(**k)
        (library or self.Library).Save([d], [m])
        return d, m

    def History(self):
        with open(self.Library.History, encoding="utf-8") as f:
            return [json.loads(l) for l in f]

    def test_ids(self):
        for good in ("20261022-007-5", "202610220075", " 20261023-012-4 ", "https://example.org/s/20261022-007-5"):
            self.assertEqual(L.ParseId(good)[1], "", good)
        for bad in ("", "20261022-007-4", "20261022-070-5", "20261322-007-5", "2026102-007-5", "20261022-000-0", "x"):
            self.assertEqual(L.ParseId(bad)[0], "", bad)

    def test_saved_and_read_again(self):
        self.Add()
        again = L.MaskLibrary(self.Library.Folder)
        self.assertEqual(again.Data, self.Library.Data)
        self.assertEqual((again.Data["Format"], again.Data["FormatVersion"], again.Data["Change"]), ("rmr-mask-library", 1, 1))
        self.assertEqual(again.Data["Slots"], [])
        self.assertEqual(len({h["ChangeId"] for h in self.History()}), 2)
        self.assertEqual([h["What"] for h in self.History()], ["design added", "mask added"])

    def test_same_entry_is_entered_once(self):
        d, m = self.Add()
        maskId = m["Record"]["Id"]
        self.Library.Save([], [], [(maskId, "void", "note")])
        before = open_bytes(self.Library.File), open_bytes(self.Library.History)
        self.Library.Save([d], [m])
        self.Library.Save([d], [m], [(maskId, "void", "note")])
        self.assertEqual((open_bytes(self.Library.File), open_bytes(self.Library.History)), before)
        d2, m2 = self.Item(design="e-P", n=2, number=2)    # sent again together with something new: only the new part counts
        self.Library.Save([d, d2], [m, m2])
        self.assertEqual([h["What"] for h in self.History() if h["Change"] == 3], ["design added", "mask added"])

    def test_id_used_twice_changes_nothing(self):
        self.Add()
        before = open_bytes(self.Library.File)
        with self.assertRaises(L.LibraryError):
            self.Add(design="e-P")
        self.assertEqual(open_bytes(self.Library.File), before)
        self.assertEqual(len(L.MaskLibrary(self.Library.Folder).Designs()), 1)

    def test_revision_and_polarity_must_fit(self):
        self.Add()
        for k in (dict(revision=3), dict(revision=1), dict(design="D-p", revision=2, pol="N")):
            with self.subTest(k), self.assertRaises(L.LibraryError):
                self.Add(n=2, **k)

    def test_two_programs(self):
        """Both opened the library before either saved; the second sees what the first wrote."""
        other = L.MaskLibrary(self.Library.Folder)
        self.Add()
        self.Add(other, design="e-P", n=2, number=2)
        self.assertEqual(len(L.MaskLibrary(self.Library.Folder).Masks()), 2)
        errors = []

        def Many(k):
            try:
                self.Add(L.MaskLibrary(self.Library.Folder), design="t%d-P" % k, n=10 + k, number=10 + k)
            except Exception as e:
                errors.append(e)
        threads = [threading.Thread(target=Many, args=(k,)) for k in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(len(L.MaskLibrary(self.Library.Folder).Masks()), 8)

    def test_states(self):
        _, m = self.Add()
        maskId = m["Record"]["Id"]
        self.Library.Save([], [], [(maskId, "void", "note")])
        self.assertEqual(self.Library.Mask(maskId)["State"], "void")
        for state in ("designed", "in library"):           # void is final, and a place is no state
            with self.assertRaises(L.LibraryError):
                self.Library.Save([], [], [(maskId, state, "")])
        with self.assertRaises(L.LibraryError):
            self.Library.Save([], [], [(MaskId("20260105", 99), "void", "")])

    def test_update_one_record(self):
        _, m = self.Add()
        maskId = m["Record"]["Id"]
        got = self.Library.Update("mask", maskId, {"Place": "library", "Slot": "B3", "SeenBy": "camera"}, "mask put in", {"Why": "x"}, by="machine")
        self.assertEqual((got["Place"], got["Slot"], got["SeenBy"], got["State"]), ("library", "B3", "camera", "designed"))
        h = self.History()[-1]
        self.assertEqual((h["What"], h["By"], h["Id"], h["Detail"], h["Change"]), ("mask put in", "machine", maskId, {"Why": "x"}, 2))
        self.Library.Update("mask", maskId, {"State": "retired", "Note": "bent"}, "mask retired")
        self.assertEqual((self.Library.Mask(maskId)["State"], self.Library.Mask(maskId)["Note"]), ("retired", "bent"))
        self.Library.Update("design", ("d-P", 1), {"SentToPi": "t", "Later": 1}, "design sent")
        self.assertEqual(self.Library.Design("d-P", 1)["Later"], 1)
        before = open_bytes(self.Library.File), open_bytes(self.Library.History)
        for kind, key, fields in (("mask", maskId, {"State": "printed"}), ("mask", maskId, {"Id": "x"}), ("mask", "none", {"Slot": "A1"}),
                                  ("design", ("d-P", 1), {"Outlines": []}), ("design", ("d-P", 2), {"SentToPi": "t"})):
            with self.subTest(fields), self.assertRaises(L.LibraryError):
                self.Library.Update(kind, key, fields, "no")
        self.assertEqual((open_bytes(self.Library.File), open_bytes(self.Library.History)), before)

    def test_general_change(self):
        a, b = self.Add()[1]["Record"]["Id"], self.Add(design="e-P", n=2, number=2)[1]["Record"]["Id"]

        def Swap(data):
            for m, slot in zip(data["Masks"], ("B1", "B2")):
                m["Slot"] = slot
            data["Slots"] = [{"Slot": "B3", "Seen": "empty"}]
        events = [{"What": "relearned", "Id": i, "Detail": {}} for i in (a, b)]
        self.Library.Change(Swap, events, "machine", expect=2)
        again = L.MaskLibrary(self.Library.Folder)
        self.assertEqual(([m["Slot"] for m in again.Masks()], len(again.Data["Slots"]), again.Data["Change"]), (["B1", "B2"], 1, 3))
        self.assertEqual([h["Change"] for h in self.History()][-2:], [3, 3])
        before = open_bytes(self.Library.File), open_bytes(self.Library.History)
        with self.assertRaisesRegex(L.LibraryError, "changed meanwhile"):
            self.Library.Change(Swap, events, expect=2)
        with self.assertRaisesRegex(L.LibraryError, "changed meanwhile"):
            self.Library.Update("mask", a, {"Slot": "C1"}, "x", expect=2)
        with self.assertRaises(ZeroDivisionError):
            self.Library.Change(lambda data: data["Masks"].clear() or 1 / 0, events)
        self.Library.Change(lambda data: [], None)
        self.assertEqual((open_bytes(self.Library.File), open_bytes(self.Library.History)), before)
        self.assertEqual(len(self.Library.Masks()), 2)

    def test_history_with_broken_bytes(self):
        self.Add()
        with open(self.Library.History, "ab") as f:
            f.write(b"\xff\xfe\x00\xc3")
        self.Add(L.MaskLibrary(self.Library.Folder), design="e-P", n=2, number=2)
        self.assertEqual(L.MaskLibrary(self.Library.Folder).Data["Change"], 2)

    def test_lost_library_file_is_not_an_empty_library(self):
        self.Add()
        os.remove(self.Library.File)
        with self.assertRaisesRegex(L.LibraryError, "backup"):
            L.MaskLibrary(self.Library.Folder)
        with self.assertRaisesRegex(L.LibraryError, "backup"):
            self.Add(design="e-P", n=2, number=2)
        self.assertFalse(os.path.exists(self.Library.File))

    def test_first_save_cut_off(self):
        """A crash right after the history line of the very first save: the library starts, empty, and says so."""
        old, calls = self.Library._Write, []

        def Cut(data):
            calls.append(data["Change"])
            if data["Change"]:
                raise KeyboardInterrupt()
            old(data)
        self.Library._Write = Cut
        with self.assertRaises(KeyboardInterrupt):
            self.Add()
        self.assertEqual(calls, [0, 1])
        again = L.MaskLibrary(self.Library.Folder)
        self.assertEqual((again.Masks(), self.History()[-1]["What"]), ([], "Unfinished"))
        self.Add(again)
        self.assertEqual((len(again.Masks()), again.Data["Change"]), (1, 2))

    def test_design_without_a_drawing(self):
        d = L.NewDesign("old-P", 1, 1, "P", None, None, None, [], None, "by hand")
        self.Library.Save([dict(Record=d, Files={})], [])
        again = L.MaskLibrary(self.Library.Folder).Design("old-P", 1)
        self.assertEqual((again["Outlines"], again["Shift"], again["Dxf"]), (None, None, None))

    def test_crash_between_history_and_library(self):
        self.Add()
        with open(self.Library.History, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"Change": 2, "Time": "t", "By": "person", "What": "mask added", "Id": "x", "Detail": {}}) + "\n{\"cut")
        for _ in range(2):                                 # the second start adds nothing more
            library = L.MaskLibrary(self.Library.Folder)
            self.assertEqual(len(library.Masks()), 1)
        with open(self.Library.History, encoding="utf-8") as f:
            self.assertEqual(f.read().count('"Unfinished"'), 1)
        self.Add(library, design="e-P", n=2, number=2)
        self.assertEqual(library.Data["Change"], 3)        # 2 was given out before the crash
        self.assertEqual(len(L.MaskLibrary(self.Library.Folder).Masks()), 2)
        with open(self.Library.History, encoding="utf-8") as f:
            text = f.read()
        self.assertIn('{"cut\n', text)                     # the torn line is kept, the next entry starts on its own line
        self.assertEqual(text.count('"Unfinished"'), 1)

    def test_crash_while_another_program_is_open(self):
        """A crashed change is marked before the next change hides it, also when nobody starts the library again."""
        self.Add()
        with open(self.Library.History, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"Change": 2, "Time": "t", "By": "person", "What": "mask retired", "Id": "x", "Detail": {}}) + "\n")
        self.Add(design="e-P", n=2, number=2)
        self.assertEqual([(h.get("Change"), h["What"]) for h in self.History()][2:],
                         [(2, "mask retired"), (None, "Unfinished"), (3, "design added"), (3, "mask added")])

    def test_save_with_more_in_the_same_change(self):
        d, m = self.Item()
        maskId = m["Record"]["Id"]

        def Place(data):
            next(x for x in data["Masks"] if x["Id"] == maskId).update(Place="library", Slot="B2")
            data["Slots"].append({"Slot": "B2", "Id": maskId})
            return [{"What": "placed", "Id": maskId, "Detail": {}}]
        self.Library.Save([d], [m], by="machine", expect=0, more=Place)
        again = L.MaskLibrary(self.Library.Folder)
        self.assertEqual((again.Mask(maskId)["Slot"], len(again.Data["Slots"]), again.Data["Change"]), ("B2", 1, 1))
        self.assertEqual([(h["Change"], h["By"], h["What"]) for h in self.History()],
                         [(1, "machine", w) for w in ("design added", "mask added", "placed")])
        before = open_bytes(self.Library.File), open_bytes(self.Library.History)
        self.Library.Save([d], [m], more=lambda data: [])
        d2, m2 = self.Item(design="e-P", n=2, number=2)
        for more, expect, error in ((lambda data: 1 / 0, None, ZeroDivisionError), (None, 7, L.LibraryError)):
            with self.assertRaises(error):
                self.Library.Save([d2], [m2], expect=expect, more=more)
        self.assertEqual((open_bytes(self.Library.File), open_bytes(self.Library.History)), before)
        self.assertFalse(os.path.exists(self.Library.Path("designs/e-P")))

    def test_library_file_without_its_fields_is_damaged(self):
        self.Add()
        good, history = json.loads(open_bytes(self.Library.File)), open_bytes(self.Library.History)
        for change in (dict(Change="1"), dict(Change=True), dict(Change=None), dict(Designs={}), dict(Masks=None), dict(Slots="")):
            with open(self.Library.File, "w") as f:
                json.dump(dict(good, **change), f)
            with self.assertRaisesRegex(L.LibraryError, "damaged"):
                L.MaskLibrary(self.Library.Folder)
        with open(self.Library.File, "w") as f:
            json.dump({"Format": L.Format, "FormatVersion": 1, "Change": 0}, f)
        with self.assertRaisesRegex(L.LibraryError, "damaged"):
            L.MaskLibrary(self.Library.Folder)
        self.assertEqual(open_bytes(self.Library.History), history)

    def test_refused_save_copies_nothing(self):
        self.Add()
        d, m = self.Item(design="e-P", n=1, number=2)          # an ID that is there already
        with self.assertRaises(L.LibraryError):
            self.Library.Save([d], [m])
        self.assertFalse(os.path.exists(self.Library.Path("designs/e-P")))

    def test_what_another_program_added_is_kept(self):
        self.Add()
        with open(self.Library.File, encoding="utf-8") as f:
            data = json.load(f)
        data["Slots"], data["Other"] = [{"Slot": "B3"}], 5
        data["Masks"][0].update(Place="library", Slot="B3", Stamps=7)
        with open(self.Library.File, "w", encoding="utf-8") as f:
            json.dump(data, f)
        self.Library.Save([], [], [(data["Masks"][0]["Id"], "retired", "")])
        again = L.MaskLibrary(self.Library.Folder)
        self.assertEqual((again.Data["Slots"], again.Data["Other"]), ([{"Slot": "B3"}], 5))
        m = again.Masks()[0]                               # a retired mask can still lie in its slot
        self.assertEqual((m["State"], m["Place"], m["Slot"], m["Stamps"]), ("retired", "library", "B3", 7))

    def test_design_numbers(self):
        self.Add()
        self.Add(design="e-N", pol="N", n=2)
        self.Add(design="D-p", revision=2, n=3)
        self.assertEqual([d["Number"] for d in self.Library.Designs()], [1, 2, 1])
        for k in (dict(design="f-P", number=2), dict(design="d-P", revision=3, number=9), dict(design="f-N")):
            with self.subTest(k), self.assertRaises(L.LibraryError):
                self.Add(n=4, **k)

    def test_damaged_and_newer_files_are_left_alone(self):
        self.Add()
        for text in ("{", json.dumps({"Format": L.Format, "FormatVersion": 99}), "[]"):
            with open(self.Library.File, "w") as f:
                f.write(text)
            with self.subTest(text), self.assertRaises(L.LibraryError):
                L.MaskLibrary(self.Library.Folder)
            self.assertEqual(open_bytes(self.Library.File), text.encode())

    def test_not_inside_a_git_checkout(self):
        os.makedirs(os.path.join(self.Dir, "repo", ".git"))
        with self.assertRaisesRegex(L.LibraryError, "git"):
            L.MaskLibrary(os.path.join(self.Dir, "repo", "sub", "library"))
        self.assertFalse(os.path.exists(os.path.join(self.Dir, "repo", "sub")))


def open_bytes(path):
    with open(path, "rb") as f:
        return f.read()


if __name__ == "__main__":
    unittest.main()
