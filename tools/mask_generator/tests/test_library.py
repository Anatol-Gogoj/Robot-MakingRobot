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

    def Item(self, design="d-P", revision=1, pol="P", n=1):
        d = L.NewDesign(design, revision, pol, [[[0, 0, 0], [1, 0, 0], [0, 1, 0]]], [], (0, 0), [], "", "t")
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
        self.assertEqual([h["What"] for h in self.History()], ["design added", "mask added"])

    def test_same_entry_is_entered_once(self):
        d, m = self.Add()
        self.Library.Save([d], [m])
        self.assertEqual((len(self.Library.Designs()), len(self.Library.Masks())), (1, 1))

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
        self.Add(other, design="e-P", n=2)
        self.assertEqual(len(L.MaskLibrary(self.Library.Folder).Masks()), 2)
        errors = []

        def Many(k):
            try:
                self.Add(L.MaskLibrary(self.Library.Folder), design="t%d-P" % k, n=10 + k)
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
        with self.assertRaises(L.LibraryError):
            self.Library.Save([], [], [(maskId, "in library", "")])
        with self.assertRaises(L.LibraryError):
            self.Library.Save([], [], [(MaskId("20260105", 99), "void", "")])

    def test_crash_between_history_and_library(self):
        self.Add()
        with open(self.Library.History, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"Change": 2, "Time": "t", "By": "person", "What": "mask added", "Id": "x", "Detail": {}}) + "\n{\"cut")
        for _ in range(2):                                 # the second start adds nothing more
            library = L.MaskLibrary(self.Library.Folder)
            self.assertEqual(len(library.Masks()), 1)
        with open(self.Library.History, encoding="utf-8") as f:
            self.assertEqual(f.read().count('"Unfinished"'), 1)
        self.Add(library, design="e-P", n=2)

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
