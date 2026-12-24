"""Unit tests for the mask library's service, mask_service.py (issue 564). No Pi, no websockets, no machine.

    python -m unittest pi-panel/test_mask_service.py      (from the repo root)

The library is a real one in a temporary folder. All designs and IDs are invented.
"""

import base64
import contextlib
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import unittest.mock

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mask_service as S  # noqa: E402

L = S.L
ExampleSettings = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mask_library_settings.example.json")
Square = [[[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]]]


def MaskId(n):
    return "20260105-%03d-%d" % (n, L.DammDigit("20260105%03d" % n))


def Tag(n, angle=270.0):
    return S.Read("tag", MaskId(n) if isinstance(n, int) else n, angle)


def FileBytes(path):
    with open(path, "rb") as f:
        return f.read()


class Crash(BaseException):
    """The power went off."""


class ServiceCase(unittest.TestCase):
    """A library with d-P r1 (masks 1 and 2), d-N r1 (mask 3) and e-P r1 (mask 4), all printed, none in the machine."""

    Template = None                                          # the files of that library, made once

    def setUp(self):
        self.Dir = tempfile.mkdtemp(prefix="rmr_mask_service_")
        self.addCleanup(shutil.rmtree, self.Dir, True)
        self.Folder = os.path.join(self.Dir, "library")
        self.States, self.Req = [], 0
        # These tests cut the power by an exception, so waiting for the real disk adds only time.
        quick = unittest.mock.patch("os.fsync")
        quick.start()
        self.addCleanup(quick.stop)
        os.makedirs(self.Folder)
        if ServiceCase.Template is None:
            shutil.copyfile(ExampleSettings, os.path.join(self.Folder, S.SettingsName))
            self.Open()
            self.Fill()
            ServiceCase.Template = self.Disk()
        for name, content in ServiceCase.Template.items():
            with open(os.path.join(self.Folder, name), "wb") as f:
                f.write(content)
        self.States.clear()
        self.Open()

    def Fill(self):
        for n, design in ((1, "d-P"), (2, "d-P"), (3, "d-N"), (4, "e-P")):
            self.Ok("new_mask", id=MaskId(n), design=design, revision=1, polarity=design[-1], frame_name="example-frame",
                    frame_version="2")

    def Open(self):
        """Start the service, as after a restart of the Pi."""
        self.Service = S.MaskService(self.Folder, None, self.States.append)
        return self.Service

    @property
    def Data(self):
        return self.Service.Library.Data

    def Mask(self, n):
        return S.FindMask(self.Data, MaskId(n))

    def Where(self, n):
        return self.Mask(n).get("Place"), self.Mask(n).get("Slot")

    def Holds(self, slot):
        row = next(r for r in self.Service.State()["Slots"] if r["Slot"] == slot)
        return row["Holds"], row["Id"]

    def Send(self, op, **fields):
        self.Req += 1
        message = dict({"_rmr": "library", "op": op, "req": "r%d" % self.Req, "change": self.Data["Change"]}, **fields)
        answer = self.Service.Handle(json.loads(json.dumps(message)))
        self.assertEqual((answer["op"], answer["req"]), (op, message["req"]))
        self.assertEqual(len({"ok", "confirm", "choose", "error"} & set(answer)), 1, answer)
        json.dumps(answer, allow_nan=False)
        return answer

    def Ok(self, op, **fields):
        answer = self.Send(op, **fields)
        self.assertTrue(answer.get("ok"), answer)
        return answer

    def Refused(self, pattern, op, **fields):
        """The request gives an error, and nothing on the disk changes."""
        before = self.Disk()
        answer = self.Send(op, **fields)
        self.assertRegex(answer.get("error", "no error: %s" % answer), pattern)
        self.assertEqual(self.Disk(), before)
        return answer

    def Asks(self, pattern, op, **fields):
        """The request asks first and changes nothing; the same request, confirmed, goes through."""
        before = self.Disk()
        for more in ({}, {"confirm": False}):
            answer = self.Send(op, **dict(fields, **more))
            self.assertRegex(answer.get("confirm", "not asked: %s" % answer), pattern)
        self.assertEqual(self.Disk(), before)
        return self.Ok(op, confirm=True, **fields)

    def Disk(self):
        return {p: FileBytes(os.path.join(r, p)) for r, _, files in os.walk(self.Folder) for p in files if not p.endswith(".lock")}

    def History(self):
        with open(self.Service.Library.History, encoding="utf-8") as f:
            return [json.loads(x) for x in f]

    def Load(self, **slots):
        for slot, n in slots.items():
            self.Ok("add", id=MaskId(n), slot=slot)


class SettingsFile(ServiceCase):
    def Try(self, **change):
        path = os.path.join(self.Folder, S.SettingsName)
        with open(ExampleSettings, encoding="utf-8") as f:
            d = json.load(f)
        d.update(change)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(d, f)
        return S.Settings(path)

    def test_example_is_valid(self):
        self.assertEqual(self.Try().Names(), ["A1", "A2", "A3", "B1", "B2", "B3"])

    def test_wrong_ones(self):
        a = {"Name": "A1", "Rack": "A"}
        for change in ({"Slots": []}, {"Slots": [a, {"Name": "a1", "Rack": "B"}]}, {"Slots": [{"Name": "A1"}]}, {"Slots": [1]},
                       {"Frames": [{"Name": "x", "Version": 2}]}, {"Frames": None}, {"TagAngle": None}, {"TagAngle": float("nan")},
                       {"TagAngleTolerance": 60}, {"TagAngleTolerance": 0}, {"TagAngleTolerance": True}, {"FormatVersion": 2}):
            with self.subTest(change), self.assertRaises(S.LibraryError):
                self.Try(**change)

    def test_missing_or_broken_file_names_the_example(self):
        path = os.path.join(self.Folder, S.SettingsName)
        with open(path, "w") as f:
            f.write("{")
        with self.assertRaisesRegex(S.LibraryError, "cannot be read"):
            self.Open()
        os.remove(path)
        with self.assertRaisesRegex(S.LibraryError, "example"):
            self.Open()

    def test_angles(self):
        s = self.Try(TagAngle=355)
        self.assertEqual([s.AngleFits(a) for a in (355, 4.9, 365, 344, 6, 115, -5)], [True, True, True, False, False, False, True])


class HandEdits(ServiceCase):
    def test_added_by_hand_is_there_after_a_restart(self):
        self.assertEqual(self.Ok("add", id=MaskId(1), slot="b3")["not_usable"], [])
        self.Open()
        self.assertEqual((self.Where(1), self.Mask(1)["SeenBy"]), (("library", "B3"), "hand"))
        self.assertEqual(self.Holds("B3"), ("mask", MaskId(1)))
        self.assertEqual(self.Holds("B2"), ("never looked at", None))
        last = self.History()[-1]
        self.assertEqual((last["What"], last["By"], last["Id"]), ("mask put in", "person", MaskId(1)))

    def test_by_name(self):
        answer = self.Send("add", design="D-p", slot="A1")   # upper and lower case are the same name
        self.assertEqual([m["Id"] for m in answer["choose"]], [MaskId(1), MaskId(2)])
        self.assertEqual(self.Ok("add", design="d-N", slot="A1")["id"], MaskId(3))
        self.assertEqual(self.Ok("add", design="e-P", revision=1, slot="A2")["id"], MaskId(4))
        self.Refused("no mask of the design e-P r2", "add", design="e-P", revision=2, slot="A3")
        self.Refused("no mask of the design x-P", "remove", design="x-P")
        self.Load(B1=1)
        self.assertEqual(self.Ok("remove", design="d-P")["id"], MaskId(1))     # only one of the two is in the machine
        self.Refused("can be taken out", "remove", design="d-P")

    def test_a_name_with_its_slot(self):
        self.Load(A1=1, A2=2)
        self.assertEqual(self.Ok("remove", design="d-P", slot="A2")["id"], MaskId(2))

    def test_names_that_do_not_agree(self):
        """void and retired are final, so they must not take one name and ignore the other."""
        self.Load(A1=1, B3=3, A2=4)
        for op in ("void", "retired", "printed", "cleaned", "remove"):
            with self.subTest(op):
                self.Refused("not in slot B3", op, id=MaskId(4), slot="B3")
                if op != "printed":                          # it is printed already
                    self.Refused("not in slot A1", op, design="d-N", slot="A1")
                self.Refused("not a mask of the design", op, id=MaskId(4), design="d-N")
        self.Ok("cleaned", design="d-P", slot="A1")          # two masks of the design: the slot says which
        self.assertEqual([bool(self.Mask(n)["LastCleaned"]) for n in (1, 2)], [True, False])
        self.Ok("void", id=MaskId(4), design="E-p", slot="a2")
        self.assertEqual(self.Mask(4)["State"], "void")

    def test_occupied_slot_asks(self):
        self.Load(B3=1)
        self.Asks("B3 holds %s.*out of the machine" % MaskId(1), "add", id=MaskId(3), slot="B3")
        self.assertEqual((self.Where(1), self.Where(3)), (("out", None), ("library", "B3")))

    def test_id_in_another_slot_asks(self):
        self.Load(B3=1)
        self.Asks("recorded in slot B3", "add", id=MaskId(1), slot="A1")
        self.assertEqual((self.Where(1), self.Holds("B3")), (("library", "A1"), ("empty", None)))

    def test_confirm_counts_only_after_the_question(self):
        self.Load(B3=1)
        self.assertIn("confirm", self.Send("add", id=MaskId(3), slot="B3", confirm=True))
        self.Load(A1=4)                                      # the library moved on, so the answer to the question is old
        self.assertIn("confirm", self.Send("add", id=MaskId(3), slot="B3", confirm=True))
        self.assertIn("confirm", self.Send("add", id=MaskId(2), slot="B3", confirm=True))      # another request
        self.assertEqual(self.Where(1), ("library", "B3"))

    def test_retired_mask_keeps_its_slot(self):
        self.Load(B3=1)
        self.Ok("retired", slot="B3", note="bent")
        self.assertEqual((self.Mask(1)["State"], self.Where(1)), ("retired", ("library", "B3")))
        self.assertEqual(self.Service.State()["Masks"][0]["NotUsable"], ["It is retired."])
        self.assertIn("confirm", self.Send("add", id=MaskId(2), slot="B3"))
        self.assertEqual(self.Ok("remove", id=MaskId(1))["id"], MaskId(1))
        self.Asks("is retired", "add", id=MaskId(1), slot="B3")

    def test_states(self):
        self.Refused("no mask in slot A1", "void", slot="A1")
        self.Ok("void", id=MaskId(1), note="warped")
        self.assertEqual((self.Mask(1)["State"], self.Mask(1)["Note"]), ("void", "warped"))
        self.Refused("stays so", "printed", id=MaskId(1))
        self.assertTrue(self.Ok("printed", id=MaskId(2))["already"])
        self.assertIsNone(self.Mask(2)["LastCleaned"])
        self.Ok("cleaned", id=MaskId(2))
        self.assertIsNotNone(self.Mask(2)["LastCleaned"])
        self.Refused("500", "retired", id=MaskId(2), note="x" * 501)

    def test_remove(self):
        self.Load(B3=1)
        self.Refused("not in slot A1", "remove", id=MaskId(1), slot="A1")
        self.Ok("remove", slot="B3")
        self.assertEqual((self.Where(1), self.Holds("B3")), (("out", None), ("empty", None)))
        self.Refused("already recorded as empty", "remove", slot="B3")
        self.Refused("not in the machine", "remove", id=MaskId(1))
        self.Ok("remove", slot="A2")                         # nobody had looked there: a person says that it is empty
        self.assertEqual(self.Holds("A2"), ("empty", None))

    def test_wrong_requests(self):
        for pattern, op, fields in (
                ("no slot", "add", dict(id=MaskId(1), slot="Z9")), ("no slot", "add", dict(id=MaskId(1))),
                ("no slot", "add", dict(id=MaskId(1), slot=["B3"])), ("check digit", "add", dict(id="20260105-001-0", slot="B3")),
                ("Say which mask", "add", dict(slot="B3")), ("no mask 2026", "add", dict(id=MaskId(9), slot="B3")),
                ("does not know", "delete", {}), ("does not know", "_Do", {}), ("does not know", "", {})):
            with self.subTest(op=op, **fields):
                self.Refused(pattern, op, **fields)
        for message in ({}, {"op": ["get"]}, {"op": {"a": 1}, "req": [1]}, {"op": "add", "change": 1e999}):
            self.assertIn("error", self.Service.Handle(message))

    def test_state_goes_out_once_per_change(self):
        self.States.clear()
        self.Load(B3=1)
        self.Send("add", id=MaskId(3), slot="B3")            # asks
        self.Refused("no slot", "add", id=MaskId(3), slot="Z")
        self.Ok("get")
        self.assertEqual([s["Change"] for s in self.States], [self.Data["Change"]])
        other = L.MaskLibrary(self.Folder)                   # the generator writes to the same folder
        other.Update("mask", MaskId(2), {"Note": "x"}, "note")
        self.assertEqual(self.Ok("get")["change"], other.Data["Change"])
        self.assertEqual(len(self.States), 2)


class OldChange(ServiceCase):
    def test_second_screen_with_the_same_old_change_is_refused(self):
        seen = self.Data["Change"]
        self.Ok("add", id=MaskId(1), slot="B3", change=seen)
        answer = self.Refused("changed since", "add", id=MaskId(3), slot="A1", change=seen)
        self.assertTrue(answer["stale"])
        self.assertEqual((answer["state"]["Change"], answer["change"]), (seen + 1, seen + 1))
        for change in (None, True, "4", seen + 9):
            self.assertTrue(self.Send("add", id=MaskId(3), slot="A1", change=change).get("stale"), change)

    def test_change_id_is_applied_once(self):
        seen = self.Data["Change"]
        self.Ok("void", id=MaskId(1), change=seen, change_id="c0c0c0c0-1")
        before = self.Disk()
        self.assertTrue(self.Ok("void", id=MaskId(1), change=seen, change_id="c0c0c0c0-1")["already"])     # sent again
        self.Open()
        self.assertTrue(self.Ok("void", id=MaskId(1), change=seen, change_id="c0c0c0c0-1")["already"])
        self.assertEqual(self.Disk(), before)
        self.Refused("change_id", "void", id=MaskId(2), change_id=5)


class NewRecords(ServiceCase):
    def Fields(self, n=9, **more):
        return dict(dict(id=MaskId(n), design="f-P", revision=1, polarity="P", frame_name="example-frame", frame_version="2"), **more)

    def test_by_hand(self):
        self.assertEqual(self.Ok("new_mask", **self.Fields(slot="A3"))["not_usable"], [])
        self.assertEqual((self.Where(9), self.Mask(9)["State"]), (("library", "A3"), "printed"))
        d = self.Service.Library.Design("f-P", 1)
        self.assertEqual((d["Outlines"], d["Number"]), (None, 4))
        self.assertEqual(self.Ok("new_mask", **self.Fields(8, design="F-p"))["ok"], True)
        self.assertEqual(self.Mask(8)["Design"], "f-P")      # as the library writes it
        self.assertRegex(self.Ok("new_mask", **self.Fields(7, frame_version="1"))["not_usable"][-1], "frame")

    def test_by_hand_into_an_occupied_slot(self):
        self.Load(A3=1)
        self.Asks("A3 holds", "new_mask", **self.Fields(slot="A3"))
        self.assertEqual((self.Where(9), self.Where(1)), (("library", "A3"), ("out", None)))

    def test_by_hand_wrong(self):
        for pattern, more in (("already used", dict(id=MaskId(1))), ("check digit", dict(id="20260105-009-0")), ("polarity", dict(polarity="N")),
                              ("polarity", dict(polarity="X")), ("name", dict(design="../f-P")), ("name", dict(design="f-P\n")),
                              ("name", dict(design=None)), ("next one is 1", dict(revision=2)), ("next one is 2", dict(design="d-P", revision=3)),
                              ("whole number", dict(revision=True)), ("whole number", dict(revision=0)), ("frame", dict(frame_version=2)),
                              ("no slot", dict(slot="Z"))):
            with self.subTest(**more):
                self.Refused(pattern, "new_mask", **self.Fields(**more))

    # ---- from the generator
    def Design(self, name="g-P", number=4, revision=1, outlines=None, **more):
        dxf = b"0\r\nEOF\r\n" + name.encode() + b"\xb0"
        r = L.NewDesign(name, number, revision, name[-1], outlines or [[[0, 0, 0], [2, 0, 0], [0, 2, number / 10.0]]], [], (0, 0), [],
                        hashlib.sha256(dxf).hexdigest(), "t")
        r.update(more)
        return dict(record=r, files={"Dxf": base64.b64encode(dxf).decode(), "Preview": base64.b64encode(b"<svg/>").decode()})

    def SentMask(self, design, n=9, **more):
        r = L.NewMask(MaskId(n), design["Design"], design["Revision"], design["Polarity"], "example-frame", "2", "t")
        r["Step"] = "masks/%s/x.step" % r["Id"]
        r.update(more)
        return dict(record=r, files={"FrameFile": base64.b64encode(b"{}").decode()}, design_entry=design["EntryId"])

    def test_sent(self):
        d = self.Design()
        sent = self.Ok("add_design", **d)["sent"]
        m = self.SentMask(d["record"], Place="library", Slot="B3", Stamps=7, SeenBy="camera", Later=1)
        self.Ok("add_mask", **m)
        self.Open()
        got, mask = self.Service.Library.Design("g-P", 1), self.Mask(9)
        self.assertEqual((got["Dxf"], got["Preview"], got["SentToPi"], got["Outlines"]),
                         ("designs/g-P/r1/drawing.dxf", "designs/g-P/r1/preview.svg", sent, d["record"]["Outlines"]))
        self.assertEqual(FileBytes(self.Service.Library.Path(got["Dxf"])), base64.b64decode(d["files"]["Dxf"]))
        self.assertEqual((mask["Place"], mask["Slot"], mask["Stamps"], mask["SeenBy"], mask["Later"], mask["State"]),
                         (None, None, 0, None, 1, "designed"))     # where a mask is, only this machine says
        self.assertEqual((mask["FrameFile"], mask["Step"]), ("masks/%s/frame.json" % MaskId(9), m["record"]["Step"]))
        full = self.Ok("get", full=True)["state"]["Designs"][-1]
        self.assertIn("Outlines", full)
        self.assertNotIn("Outlines", self.Ok("get")["state"]["Designs"][-1])

    def test_sent_twice(self):
        d = self.Design()
        seen = self.Data["Change"]
        self.Ok("add_design", change=seen, **d)
        m = self.SentMask(d["record"])
        self.Ok("add_mask", **m)
        before = self.Disk()
        self.assertTrue(self.Ok("add_design", change=seen, **d)["already"])
        self.assertTrue(self.Ok("add_mask", change=seen, **m)["already"])
        self.assertEqual(self.Disk(), before)

    def test_entry_id_of_another_record(self):
        """An answer "ok" for a record that was not saved would lose a mask."""
        d = self.Design()
        self.Ok("add_design", **d)
        m = self.SentMask(d["record"])
        self.Ok("add_mask", **m)
        for op, fields in (("add_mask", self.SentMask(d["record"], 10, EntryId=d["record"]["EntryId"])),
                           ("add_mask", self.SentMask(d["record"], 10, EntryId=m["record"]["EntryId"])),
                           ("add_design", self.Design("h-P", 5, EntryId=d["record"]["EntryId"])),
                           ("add_design", self.Design("h-P", 5, EntryId=m["record"]["EntryId"]))):
            with self.subTest(op):
                self.Refused("belongs to another record", op, **fields)
        again = self.SentMask(d["record"], EntryId=m["record"]["EntryId"], Id=MaskId(9).replace("-", ""))
        self.assertTrue(self.Ok("add_mask", **again)["already"])

    def test_large_unknown_fields(self):
        """They would go to every page after every change."""
        self.Refused("design record that was sent is too large", "add_design", **self.Design(Later="x" * 30000))
        d = self.Design()
        self.Ok("add_design", **d)
        self.Refused("mask record that was sent is too large", "add_mask", **self.SentMask(d["record"], Later="x" * 30000))

    def test_same_key_from_another_pc(self):
        d = self.Design()
        self.Ok("add_design", **d)
        self.Ok("add_mask", **self.SentMask(d["record"]))
        other = self.Design()
        answer = self.Refused("already has another g-P r1", "add_design", **other)
        self.assertEqual((answer["conflict"]["sent"]["EntryId"], answer["conflict"]["library"]["EntryId"]),
                         (other["record"]["EntryId"], d["record"]["EntryId"]))
        answer = self.Refused("already used for another mask", "add_mask", **self.SentMask(d["record"]))
        self.assertEqual(answer["conflict"]["library"]["Id"], MaskId(9))
        self.Refused("not the design this mask was made from", "add_mask", **self.SentMask(other["record"], 10))

    def test_design_numbers(self):
        answer = self.Refused("must be 4", "add_design", **self.Design(number=1))
        self.assertEqual(answer["number"], 4)
        answer = self.Refused("must be 1", "add_design", **self.Design("d-P", number=9, revision=2))
        self.assertEqual((answer["number"], answer["conflict"]["library"]["Design"]), (1, "d-P"))
        self.Ok("add_design", **self.Design("d-P", number=1, revision=2))

    def test_same_drawing_asks(self):
        self.Ok("add_design", **self.Design(outlines=Square))
        self.Asks("exactly this drawing, as g-P r1", "add_design", **self.Design("h-P", 5, outlines=Square))

    def test_wrong_ones(self):
        def D(**more):
            return self.Design(**more)
        good = self.Design()
        bad = dict(good, files=dict(good["files"], Dxf=base64.b64encode(b"other").decode()))
        for pattern, message in (
                ("name", D(Design="../../x-P")), ("name", D(Design="g/P-P")), ("polarity", D(Polarity="N")), ("EntryId", D(EntryId="x")),
                ("EntryId", D(EntryId=None)), ("Outlines", D(Outlines=[[[0, 0]]])), ("Outlines", D(Outlines=[])), ("Shift", D(Shift=[1])),
                ("Number", D(Number="4")), ("MadeWith", D(MadeWith=[["x", 0]])), ("Created", D(Created=None)), ("same letters", D(name="D-P", revision=2)),
                ("revision", D(revision=2)), ("not the one that its record names", bad), ("form", dict(good, record=[])),
                ("files", dict(good, files={"../x": ""})), ("one piece", dict(good, files={"Dxf": "%%%"})), ("one piece", dict(good, files={"Dxf": 5}))):
            with self.subTest(pattern=pattern):
                self.Refused(pattern, "add_design", **message)
        nan = self.Design(Later=float("nan"))
        self.assertIn("numbers", self.Service.Handle(dict(nan, op="add_design", change=self.Data["Change"]))["error"])
        d = self.Service.Library.Design("d-P", 1)
        for pattern, message in (
                ("ID looks like", self.SentMask(d, Id="../x")), ("State", self.SentMask(d, State="in library")), ("Note", self.SentMask(d, Note=None)),
                ("no d-P r7", self.SentMask(dict(d, Revision=7))), ("not the design", dict(self.SentMask(d), design_entry=None)),
                ("name", self.SentMask(d, Polarity="N"))):
            with self.subTest(pattern=pattern):
                self.Refused(pattern, "add_mask", **message)


class TagDecision(ServiceCase):
    """One row for each result of the table in issue 240."""

    def test_table(self):
        self.Ok("new_mask", id=MaskId(5), design="d-P", revision=2, polarity="P", frame_name="example-frame", frame_version="2")
        self.Ok("new_mask", id=MaskId(6), design="d-P", revision=1, polarity="P", frame_name="example-frame", frame_version="1")
        self.Ok("new_mask", id=MaskId(7), design="d-P", revision=1, polarity="P", frame_name="example-frame", frame_version="2")
        self.Ok("retired", id=MaskId(7))
        typed = S.Read("tag", MaskId(1), None, True)
        before = self.Disk(), json.dumps(self.Data)
        for name, read, go, offer, seen in (
                ("expected ID and angle", Tag(1), True, None, 1),
                ("within the tolerance", Tag(1, 279), True, None, 1),
                ("scanned as a link", Tag("https://example.org/s/" + MaskId(1)), True, None, 1),
                ("typed by the operator", typed, True, None, 1),
                ("good picture, no tag", S.Read("no tag"), False, "type", None),
                ("same design and revision", Tag(2), False, "confirm", 2),
                ("same, typed", S.Read("tag", MaskId(2), None, True), False, "confirm", 2),
                ("same design, turned", Tag(2, 30), False, "swap", 2),
                ("same design, another revision", Tag(5), False, "swap", 5),
                ("same design, a frame that does not fit", Tag(6), False, "swap", 6),
                ("same design, but retired", Tag(7), False, "swap", 7),
                ("another design", Tag(4), False, "swap", 4),
                ("the other polarity", Tag(3), False, "swap", 3),
                ("expected ID, turned", Tag(1, 30), False, "swap", 1),
                ("expected ID, just past the tolerance", Tag(1, 281), False, "swap", 1),
                ("not a mask's ID", Tag("SAMPLE-12"), False, "swap", None),
                ("a wrong check digit", Tag("20260105-001-0"), False, "swap", None),
                ("not in the records", Tag(99), False, "swap", None),
                ("no picture", S.Read("no picture"), False, "camera", None),
                ("an ID without an angle", Tag(1, None), False, "camera", None),
                ("an ID with a broken angle", Tag(1, float("nan")), False, "camera", None)):
            with self.subTest(name):
                d = S.Decide(self.Mask(1), read, self.Data["Masks"], self.Service.Settings)
                self.assertEqual((d.Go, d.Offer, d.Seen and d.Seen["Id"]), (go, offer, seen and MaskId(seen)))
                self.assertEqual(bool(d.Why), not go)
        self.assertEqual((self.Disk(), json.dumps(self.Data)), before)       # the function changes nothing
        with self.assertRaises(S.LibraryError):
            S.Decide(self.Mask(1), S.Read("something"), self.Data["Masks"], self.Service.Settings)

    def test_the_right_mask_is_not_enough(self):
        for read in (Tag(1), S.Read("tag", MaskId(1), None, True)):
            for pattern, change in (("retired", dict(State="retired")), ("void", dict(State="void")), ("printed", dict(State="designed")),
                                    ("frame", dict(FrameVersion="1"))):
                with self.subTest(pattern, typed=read.Typed):
                    mask = dict(self.Mask(1), Place="fork", Slot="A1", **change)
                    d = S.Decide(mask, read, [mask], self.Service.Settings)
                    self.assertEqual((d.Go, d.Offer), (False, "swap"))
                    self.assertRegex(d.Why, pattern)

    def test_another_mask_that_the_head_holds(self):
        other = dict(self.Mask(2), Place="head", Slot="A2")
        d = S.Decide(self.Mask(1), Tag(2), [self.Mask(1), other], self.Service.Settings)
        self.assertEqual((d.Go, d.Offer), (False, "swap"))
        self.assertRegex(d.Why, "two masks carry its ID")


class Usable(ServiceCase):
    def test_every_reason(self):
        good = dict(self.Mask(1), Place="library", Slot="B3")
        self.assertEqual(S.NotUsable(good, self.Service.Settings), [])
        for pattern, change in (("printed", dict(State="designed")), ("void", dict(State="void")), ("retired", dict(State="retired")),
                                ("not known", dict(State="x")), ("do not know where", dict(Place=None)), ("out of", dict(Place="out")),
                                ("fork", dict(Place="fork")), ("head", dict(Place="head")), ("turned", dict(Turned=True)),
                                ("settings", dict(Slot="Z9")), ("frame", dict(FrameVersion="1")), ("frame", dict(FrameName="x"))):
            with self.subTest(pattern):
                why = S.NotUsable(dict(good, **change), self.Service.Settings)
                self.assertEqual(len(why), 1)
                self.assertRegex(why[0], pattern)


class Moves(ServiceCase):
    def setUp(self):
        super().setUp()
        self.Load(B3=1, A1=3)

    def OnDisk(self, n):
        with open(self.Service.Library.File, encoding="utf-8") as f:
            m = S.FindMask(json.load(f), MaskId(n))
        return m["Place"], m["Slot"]

    def test_one_layer(self):
        s = self.Service
        s.Pick(MaskId(1))
        self.assertEqual(self.OnDisk(1), ("fork", "B3"))
        self.assertEqual(self.Holds("B3"), ("away", MaskId(1)))
        with self.assertRaisesRegex(S.LibraryError, "not read"):
            s.ToHead(MaskId(1))
        self.assertTrue(s.TagRead(MaskId(1), Tag(1)).Go)
        s.ToHead(MaskId(1))
        self.assertEqual(self.OnDisk(1), ("head", "B3"))
        s.Stamped(MaskId(1))
        s.ToFork(MaskId(1))
        self.assertEqual(s.Returned(MaskId(1))["Found"], [])
        self.assertEqual((self.OnDisk(1), self.Mask(1)["Stamps"], self.Mask(1)["SeenBy"]), (("library", "B3"), 1, "camera"))

    def test_only_usable_masks_and_one_on_the_fork(self):
        for n, pattern in ((2, "do not know where"), (9, "no mask")):
            with self.assertRaisesRegex(S.LibraryError, pattern):
                self.Service.Pick(MaskId(n))
        self.Service.Pick(MaskId(1))
        with self.assertRaisesRegex(S.LibraryError, "already holds"):
            self.Service.Pick(MaskId(3))
        for do in (self.Service.ToFork, self.Service.Stamped):
            with self.assertRaisesRegex(S.LibraryError, "not on the head"):
                do(MaskId(1))
        self.Refused("on the fork. Say first", "add", id=MaskId(2), slot="B3")     # its slot is not free
        self.Asks("moving", "remove", id=MaskId(1))
        with self.assertRaisesRegex(S.LibraryError, "not on the fork"):
            self.Service.TagRead(MaskId(1), Tag(1))

    def test_after_a_restart_a_person_says_where_it_is(self):
        for place in ("fork", "head"):
            for op, fields, where in (("put_back", {}, ("library", "B3")), ("put_back", dict(id=MaskId(1)), ("library", "B3")),
                                      ("put_back", dict(slot="B3"), ("library", "B3")), ("remove", dict(id=MaskId(1)), ("out", None)),
                                      ("remove", dict(slot="B3"), ("out", None)), ("add", dict(id=MaskId(1), slot="B3"), ("library", "B3")),
                                      ("add", dict(id=MaskId(1), slot="A2"), ("library", "A2"))):
                with self.subTest(place=place, op=op, **fields):
                    if self.Where(1) != ("library", "B3"):
                        self.Send("add", id=MaskId(1), slot="B3")
                        self.Send("add", id=MaskId(1), slot="B3", confirm=True)
                    self.Service.Pick(MaskId(1))
                    if place == "head":
                        self.Service.TagRead(MaskId(1), Tag(1))
                        self.Service.ToHead(MaskId(1))
                    self.Open()
                    self.assertRegex(self.Service.State()["Blocked"], "Say first where mask %s" % MaskId(1))
                    before = self.Disk()
                    for move in (lambda: self.Service.Pick(MaskId(3)), lambda: self.Service.Returned(MaskId(1)),
                                 lambda: self.Service.TagRead(MaskId(1), Tag(1)), lambda: self.Service.ToHead(MaskId(1)),
                                 lambda: S.Relearn(self.Service).Start()):
                        with self.assertRaisesRegex(S.LibraryError, "Say first"):
                            move()
                    self.assertEqual(self.Disk(), before)
                    self.Ok(op, **fields)
                    self.assertEqual((self.Where(1), self.Service.Blocked()), (where, ""))
                    self.Service.Pick(MaskId(3))
                    self.Service.Returned(MaskId(3))

    def test_motion_fault_needs_a_person_too(self):
        self.Service.Pick(MaskId(1))
        self.Service.MotionFault("crash switch")
        with self.assertRaisesRegex(S.LibraryError, "Say first"):
            self.Service.Returned(MaskId(1))
        self.Ok("put_back")
        self.Service.Pick(MaskId(1))                         # and the same slot is fine again after that

    def test_other_mask_confirmed(self):
        self.Load(A2=2)
        s = self.Service
        s.Pick(MaskId(1))
        with self.assertRaisesRegex(S.LibraryError, "no other mask"):
            s.AcceptOther(MaskId(1))
        self.assertEqual(s.TagRead(MaskId(1), Tag(2)).Offer, "confirm")
        self.assertEqual(s.AcceptOther(MaskId(1)), MaskId(2))
        self.assertEqual((self.Where(1), self.Where(2), self.Holds("A2")[0]), ((None, None), ("fork", "B3"), "unknown"))
        s.ToHead(MaskId(2))
        s.ToFork(MaskId(2))
        s.Returned(MaskId(2))
        self.assertEqual(self.Where(2), ("library", "B3"))

    def test_refused_masks_go_back_as_what_was_read(self):
        self.Load(A2=4)
        for read, holds, found in ((Tag(1, 150), ("mask", MaskId(1)), ["turned"]), (S.Read("no tag"), ("unknown", None), ["unreadable"]),
                                   (Tag(99), ("unknown", None), ["unknown ID"]), (Tag(4), ("mask", MaskId(4)), ["moved"]),
                                   (S.Read("no picture"), ("mask", MaskId(1)), [])):
            with self.subTest(found):
                if self.Mask(1)["Turned"] or self.Where(1) != ("library", "B3"):
                    self.Send("add", id=MaskId(1), slot="B3")
                    self.Send("add", id=MaskId(1), slot="B3", confirm=True)
                self.assertEqual((self.Where(1), self.Mask(1)["Turned"]), (("library", "B3"), False))
                self.Service.Pick(MaskId(1))
                self.assertFalse(self.Service.TagRead(MaskId(1), read).Go)
                with self.assertRaisesRegex(S.LibraryError, "not read"):
                    self.Service.ToHead(MaskId(1))
                self.assertEqual(self.Service.Returned(MaskId(1))["Found"], found)
                self.assertEqual(self.Holds("B3"), holds)

    def test_camera_fault_changes_no_record(self):
        self.Service.Pick(MaskId(1))
        before = self.Disk()
        self.assertEqual(self.Service.TagRead(MaskId(1), S.Read("no picture", "timeout")).Offer, "camera")
        self.assertEqual(self.Disk(), before)

    def test_typed_id(self):
        self.Service.Pick(MaskId(1))
        self.assertEqual(self.Service.TagRead(MaskId(1), S.Read("no tag")).Offer, "type")
        self.assertTrue(self.Service.TagRead(MaskId(1), S.Read("tag", MaskId(1), None, True)).Go)
        self.assertEqual(self.Mask(1)["SeenBy"], "hand")
        self.Service.ToHead(MaskId(1))

    def test_typing_does_not_overrule_the_camera(self):
        typed = S.Read("tag", MaskId(1), None, True)
        for reads in ([], [Tag(1, 30)], [Tag(4)], [Tag(99)], [S.Read("no picture")], [S.Read("no tag"), Tag(1, 30)],
                      [Tag(4), S.Read("no picture")]):
            with self.subTest(str(reads)):
                self.Service.Pick(MaskId(1))
                for read in reads:
                    self.assertFalse(self.Service.TagRead(MaskId(1), read).Go)
                before = self.Disk()
                with self.assertRaisesRegex(S.LibraryError, "typed only after"):
                    self.Service.TagRead(MaskId(1), typed)
                with self.assertRaisesRegex(S.LibraryError, "not read"):
                    self.Service.ToHead(MaskId(1))
                self.assertEqual(self.Disk(), before)
                self.Service.MotionFault("end of this case")
                self.Send("put_back")
                self.Send("add", id=MaskId(1), slot="B3")
        self.Service.Pick(MaskId(1))
        self.Service.TagRead(MaskId(1), S.Read("no tag"))
        self.Service.TagRead(MaskId(1), S.Read("no picture"))                 # says nothing, so the offer to type stands
        self.assertEqual(self.Service.TagRead(MaskId(1), S.Read("tag", MaskId(4), None, True)).Offer, "swap")
        self.assertTrue(self.Service.TagRead(MaskId(1), typed).Go)              # the person corrects a typed ID

    def test_marked_while_the_machine_has_it(self):
        s = self.Service
        for state in ("retired", "void"):
            for read_first in (True, False):
                with self.subTest(state, read_first=read_first):
                    self.setUp()
                    s = self.Service
                    s.Pick(MaskId(1))
                    if read_first:
                        self.assertTrue(s.TagRead(MaskId(1), Tag(1)).Go)
                    self.Ok(state, id=MaskId(1))
                    if not read_first:
                        self.assertEqual(s.TagRead(MaskId(1), Tag(1)).Offer, "swap")
                    with self.assertRaisesRegex(S.LibraryError, state):
                        s.ToHead(MaskId(1))
                    s.Returned(MaskId(1))
                    self.assertEqual(self.Where(1), ("library", "B3"))
        self.setUp()
        s = self.Service
        s.Pick(MaskId(1))
        s.TagRead(MaskId(1), Tag(1))
        s.ToHead(MaskId(1))
        s.MayStamp(MaskId(1))
        self.Ok("retired", id=MaskId(1))
        with self.assertRaisesRegex(S.LibraryError, "retired"):
            s.MayStamp(MaskId(1))
        s.ToFork(MaskId(1))                                  # it can still go back
        s.Returned(MaskId(1))

    def test_a_read_does_not_outlive_its_mask(self):
        s = self.Service
        s.Pick(MaskId(1))
        self.assertTrue(s.TagRead(MaskId(1), Tag(1)).Go)
        self.Asks("records show the fork without a mask", "put_back")
        self.assertEqual((s.Checked, s.Reading), (None, None))
        scan = S.Relearn(s)
        scan.Start(["B3"])
        scan.SlotStarted("B3")
        for do in (lambda: s.ToHead(MaskId(1)), lambda: s.TagRead(MaskId(1), Tag(1)), lambda: s.Returned(MaskId(1))):
            with self.assertRaisesRegex(S.LibraryError, "relearn has mask"):
                do()
        scan.Tag(S.Read("no picture"))                       # the scan is over, but its mask is still on the fork
        with self.assertRaisesRegex(S.LibraryError, "relearn has mask"):
            s.TagRead(MaskId(1), Tag(1))
        scan.Back()

    def test_no_moves_and_no_placing_while_a_relearn_runs(self):
        S.Relearn(self.Service).Start()
        with self.assertRaisesRegex(S.LibraryError, "relearn"):
            self.Service.Pick(MaskId(1))
        self.Refused("relearn is running", "add", id=MaskId(2), slot="A2")
        self.Refused("relearn is running", "remove", id=MaskId(1))
        self.Ok("cleaned", id=MaskId(1))


class World:
    """The racks as they really are: what lies in each slot, as the read that it gives, or None."""

    def __init__(self, case, **slots):
        self.Case, self.Slots, self.Fork = case, slots, None

    def Run(self, scan, slots=99, camera=None):
        """Do up to so many slots. camera: the slot at which the camera fails."""
        for _ in range(slots):
            slot = scan.Next()
            if slot is None:
                return
            scan.SlotStarted(slot)
            self.Case.assertEqual(self.Case.OnDisk()["Relearn"]["Now"], slot)          # before the fork moves
            read = self.Slots.get(slot)
            if read is None:
                scan.Empty()
                continue
            self.Slots[slot], self.Fork = None, read
            ok = scan.Tag(S.Read("no picture", "timeout") if slot == camera else read)
            self.Case.assertEqual(ok, slot != camera)
            self.Slots[slot], self.Fork = read, None
            scan.Back()


class RelearnCase(ServiceCase):
    def OnDisk(self):
        with open(self.Service.Library.File, encoding="utf-8") as f:
            return json.load(f)

    def Report(self):
        return self.Service.State()["Relearn"]["Report"]

    def Check(self):
        """What must be true at any time: one mask in one place, one slot with one thing in it."""
        data = self.OnDisk()
        slots = [m["Slot"] for m in data["Masks"] if m["Place"] in ("library", "fork", "head")] + [n["Slot"] for n in data["Slots"]]
        self.assertEqual(len(slots), len(set(slots)), data)
        for m in data["Masks"]:
            self.assertEqual(m["Slot"] is not None, m["Place"] in ("library", "fork", "head"), m)

    def Mixed(self):
        """Mask 1 is where the records say, slot A2 is empty, mask 3 lies turned, mask 4 has moved, and one tag cannot be read."""
        self.Load(A1=1, A2=2, B1=3, B2=4)
        return World(self, A1=Tag(1), A3=S.Read("no tag"), B1=Tag(3, 30), B3=Tag(4))

    def CheckMixed(self):
        r = self.Report()
        self.assertEqual([e["Slot"] for e in r["Empty"]], ["A2", "B2"])
        self.assertEqual(r["Unreadable"], [{"Slot": "A3", "Recorded": None}])
        self.assertEqual(r["Turned"], [{"Slot": "B1", "Id": MaskId(3)}])
        self.assertEqual(r["Moved"], [{"Id": MaskId(4), "From": "B2", "Slot": "B3"}])
        self.assertEqual(r["NotFound"], [{"Id": MaskId(2), "Slot": "A2"}])
        self.assertEqual((r["SeenTwice"], r["UnknownId"], r["New"], r["Read"], r["Of"]), ([], [], [], 6, 6))
        self.assertEqual([self.Where(n) for n in (1, 2, 3, 4)], [("library", "A1"), (None, None), ("library", "B1"), ("library", "B3")])
        self.assertEqual((self.Mask(1)["SeenBy"], self.Mask(3)["Turned"], self.Holds("A3")), ("camera", True, ("unknown", None)))
        self.assertEqual([m["Id"] for m in self.Service.State()["Masks"] if not m["NotUsable"]], [MaskId(1), MaskId(4)])
        self.Check()


class RelearnScan(RelearnCase):
    def test_mixed_library(self):
        world = self.Mixed()
        scan = S.Relearn(self.Service)
        scan.Start()
        world.Run(scan)
        self.assertEqual(self.Service.State()["Relearn"]["State"], "done")
        self.CheckMixed()
        self.Open()                                          # the list is still there after a restart
        self.CheckMixed()
        # The operator loads the turned mask again, and names the one that could not be read.
        self.Ok("add", id=MaskId(3), slot="B1")
        self.assertFalse(self.Mask(3)["Turned"])
        self.Asks("unidentified mask lies in slot A3", "add", id=MaskId(2), slot="A3")
        self.assertEqual(self.Where(2), ("library", "A3"))

    def test_stopped_halfway_and_continued(self):
        for restart in (False, True):
            with self.subTest(restart=restart):
                self.setUp()
                world, scan = self.Mixed(), S.Relearn(self.Service)
                scan.Start()
                world.Run(scan, 3)
                scan.Stop()
                self.assertIsNone(scan.Next())
                self.assertIsNone(self.Report()["NotFound"])                # not said before the scan is complete
                self.assertEqual(self.Report()["Left"], [{"Id": MaskId(2), "Slot": "A2"}])
                self.assertEqual(self.Where(4), ("library", "B2"))          # not read yet, so its record stands
                if restart:
                    self.Open()
                    scan = S.Relearn(self.Service)
                scan.Continue()
                self.assertEqual(scan.Next(), "B1")
                world.Run(scan)
                self.CheckMixed()

    def test_stop_with_a_mask_on_the_fork(self):
        self.Load(A1=1)
        scan = S.Relearn(self.Service)
        scan.Start()
        scan.SlotStarted("A1")
        scan.Stop()
        self.assertEqual(scan.Scan["State"], "stopping")
        scan.Tag(Tag(1))
        scan.Back()
        self.assertEqual((scan.Scan["State"], self.Where(1), len(scan.Scan["Done"])), ("stopped", ("library", "A1"), 1))
        scan.Stop()                                          # nothing left to stop
        with self.assertRaises(S.LibraryError):
            scan.SlotStarted("A2")

    def test_cut_off_without_stop(self):
        """The service dies between two slots: the scan can go on."""
        world, scan = self.Mixed(), S.Relearn(self.Service)
        scan.Start()
        world.Run(scan, 2)
        self.Open()
        self.assertEqual((self.Service.State()["Relearn"]["State"], self.Service.Blocked()), ("stopped", ""))
        scan = S.Relearn(self.Service)
        scan.Continue()
        world.Run(scan)
        self.CheckMixed()

    def test_camera_gone_halfway(self):
        self.Load(A1=1, A2=2, B1=3, B2=4)
        world = World(self, A1=Tag(1), A2=Tag(2), B1=Tag(3), B2=Tag(4))
        records = {n: dict(self.Mask(n)) for n in (2, 3, 4)}
        scan = S.Relearn(self.Service)
        scan.Start()
        world.Run(scan, camera="A2")
        state = self.Service.State()
        self.assertEqual((state["Relearn"]["State"], state["Relearn"]["Now"]), ("fault", None))
        self.assertRegex(state["Relearn"]["Why"], "Camera fault: timeout")
        self.assertEqual([r["Holds"] for r in state["Slots"]].count("unknown"), 0)
        self.assertEqual({n: dict(self.Mask(n)) for n in (2, 3, 4)}, records)
        self.assertEqual((self.Report()["Read"], self.Service.Blocked()), (1, ""))
        scan.Continue()                                      # the camera is plugged in again
        world.Run(scan)
        self.assertEqual((self.Report()["Read"], self.Report()["NotFound"]), (6, []))

    def test_camera_gone_at_a_slot_without_a_record(self):
        """The fork took a mask from a slot that counted as empty. Then the slot is not empty, whoever the mask is."""
        for empty in (True, False):
            with self.subTest(empty=empty):
                self.setUp()
                if empty:
                    self.Ok("remove", slot="A1")
                    self.assertEqual(self.Holds("A1"), ("empty", None))
                world, scan = World(self, A1=Tag(1)), S.Relearn(self.Service)
                scan.Start()
                world.Run(scan, camera="A1")
                self.assertEqual((self.Holds("A1"), self.Service.Blocked()), (("unknown", None), ""))
                self.assertIn("confirm", self.Send("add", id=MaskId(2), slot="A1"))
                scan.Continue()
                world.Run(scan)
                self.assertEqual(self.Where(1), ("library", "A1"))

    def test_typing_does_not_overrule_the_camera(self):
        self.Load(A1=1)
        scan, typed = S.Relearn(self.Service), S.Read("tag", MaskId(1), None, True)
        scan.Start(["A1"])
        scan.SlotStarted("A1")
        for read in (None, Tag(1, 30)):
            if read:
                scan.Tag(read)
            with self.assertRaisesRegex(S.LibraryError, "typed only after"):
                scan.Tag(typed)
        scan.Tag(S.Read("no tag"))
        scan.Tag(typed)
        scan.Back()
        self.assertEqual((self.Where(1), self.Mask(1)["SeenBy"]), (("library", "A1"), "hand"))

    def test_not_found_names_every_missing_mask(self):
        self.Load(A1=1, A2=2, B3=4, B2=3)
        self.Ok("remove", id=MaskId(2))                      # taken out by a person: not missing
        world, scan = World(self, A1=Tag(1)), S.Relearn(self.Service)
        scan.Start(["B3"])
        world.Run(scan)
        path = os.path.join(self.Folder, S.SettingsName)     # slot B2 gets another name while mask 3 is recorded in it
        settings = json.loads(FileBytes(path))
        next(s for s in settings["Slots"] if s["Name"] == "B2")["Name"] = "C2"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings, f)
        self.Open()
        scan = S.Relearn(self.Service)
        scan.Start()
        world.Run(scan)
        self.assertEqual(self.Report()["NotFound"], [{"Id": MaskId(3), "Slot": "B2"}, {"Id": MaskId(4), "Slot": None}])
        self.assertEqual([self.Where(n) for n in (1, 2, 3, 4)], [("library", "A1"), ("out", None), (None, None), (None, None)])
        self.Ok("retired", id=MaskId(4))                     # the operator gives it up
        scan.Start()
        world.Run(scan)
        self.assertEqual([m["Id"] for m in self.Report()["NotFound"]], [MaskId(3)])

    def test_continue_after_the_machine_got_another_slot(self):
        scan = S.Relearn(self.Service)
        scan.Start()
        scan.Stop()
        path = os.path.join(self.Folder, S.SettingsName)
        settings = json.loads(FileBytes(path))
        settings["Slots"].append({"Name": "C1", "Rack": "new"})
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings, f)
        self.Open()
        with self.assertRaisesRegex(S.LibraryError, "slots have changed"):
            S.Relearn(self.Service).Continue()               # it would be "complete" without a look at C1

    def test_motion_fault(self):
        self.Load(A1=1, A2=2)
        world, scan = World(self, A1=Tag(1), A2=Tag(2)), S.Relearn(self.Service)
        scan.Start()
        world.Run(scan, 1)
        scan.SlotStarted("A2")
        scan.MotionFault("tower fault")
        self.assertEqual((scan.Scan["State"], self.Where(1), self.Where(2)), ("fault", ("library", "A1"), ("fork", "A2")))
        for do in (scan.Back, scan.Empty, scan.Continue, lambda: scan.Tag(Tag(2))):
            with self.assertRaisesRegex(S.LibraryError, "Say first"):
                do()
        self.Ok("put_back")
        scan.Continue()
        self.assertEqual(scan.Next(), "A2")                  # read again: the slot was not finished
        world.Run(scan)
        self.assertEqual((self.Report()["NotFound"], self.Where(2)), ([], ("library", "A2")))

    def test_unknown_mask_on_the_fork_at_a_restart(self):
        """No record had a mask in the slot, and still the fork may hold one."""
        for op, fields, holds in (("put_back", {}, "unknown"), ("remove", dict(slot="A1"), "empty"), ("add", dict(id=MaskId(1), slot="A1"), "mask")):
            with self.subTest(op):
                self.setUp()
                scan = S.Relearn(self.Service)
                scan.Start()
                scan.SlotStarted("A1")
                self.Open()
                self.assertRegex(self.Service.Blocked(), "from slot A1")
                if op == "put_back":
                    self.Ok(op, **fields)
                else:                                        # the fork may still hold it, so its slot alone says too little
                    self.Asks("nobody has identified.*Confirm only", op, **fields)
                self.assertEqual((self.Holds("A1")[0], self.Service.Blocked()), (holds, ""))
                scan = S.Relearn(self.Service)
                scan.Continue()
                self.assertEqual(scan.Next(), "A1")

    def test_seen_twice(self):
        self.Load(A1=1)
        world, scan = World(self, A1=Tag(1), A3=Tag(1), B2=Tag(1)), S.Relearn(self.Service)
        scan.Start()
        world.Run(scan)
        self.assertEqual(self.Report()["SeenTwice"], [{"Id": MaskId(1), "Slots": ["A1", "A3", "B2"]}])
        self.assertEqual([self.Holds(s)[0] for s in ("A1", "A3", "B2")], ["unknown"] * 3)     # nobody knows which is the right one
        self.assertEqual((self.Where(1), self.Report()["NotFound"]), ((None, None), []))
        self.Check()

    def test_moved_forward_and_back(self):
        """Two masks have changed places: each is found once, whichever slot comes first."""
        self.Load(A1=1, B3=3)
        world, scan = World(self, A1=Tag(3), B3=Tag(1)), S.Relearn(self.Service)
        scan.Start()
        world.Run(scan, 1)
        self.assertEqual((self.Where(1), self.Where(3), self.Holds("B3")[0]), ((None, None), ("library", "A1"), "unknown"))
        world.Run(scan)
        self.assertEqual(self.Report()["Moved"], [{"Id": MaskId(3), "From": "B3", "Slot": "A1"}, {"Id": MaskId(1), "From": "A1", "Slot": "B3"}])
        self.assertEqual((self.Where(1), self.Report()["NotFound"]), (("library", "B3"), []))
        self.Check()

    def test_moved_by_hand_while_stopped_is_not_seen_twice(self):
        self.Load(A1=1)
        world, scan = World(self, A1=Tag(1)), S.Relearn(self.Service)
        scan.Start()
        world.Run(scan, 2)
        scan.Stop()
        self.Asks("recorded in slot A1", "add", id=MaskId(1), slot="B3")
        world.Slots = {"B3": Tag(1)}
        scan.Continue()
        world.Run(scan)
        self.assertEqual((self.Report()["SeenTwice"], self.Report()["NotFound"], self.Where(1)), ([], [], ("library", "B3")))

    def test_unknown_id_and_a_mask_that_was_out(self):
        world, scan = World(self, A1=Tag(99), A2=Tag("SAMPLE-1"), A3=Tag(2)), S.Relearn(self.Service)
        scan.Start()
        world.Run(scan)
        self.assertEqual([(e["Slot"], e["Tag"]) for e in self.Report()["UnknownId"]], [("A1", MaskId(99)), ("A2", "SAMPLE-1")])
        self.assertEqual(self.Report()["New"], [{"Id": MaskId(2), "Slot": "A3"}])
        self.assertIn("confirm", self.Send("add", id=MaskId(1), slot="A1"))        # nothing goes on top of an unknown mask

    def test_only_these_slots(self):
        self.Load(A1=1, B3=4)
        scan = S.Relearn(self.Service)
        scan.Start(["b3"])
        World(self).Run(scan)
        r = self.Report()
        self.assertEqual((r["Of"], r["Empty"], r["NotFound"], r["Left"]),
                         (1, [{"Slot": "B3", "Recorded": MaskId(4)}], None, [{"Id": MaskId(4), "Slot": "B3"}]))
        self.assertEqual(self.Where(1), ("library", "A1"))
        with self.assertRaises(S.LibraryError):
            scan.Start([])

    def test_wrong_order(self):
        scan = S.Relearn(self.Service)
        for do in (scan.Continue, lambda: scan.SlotStarted("A1"), scan.Back, scan.Empty, lambda: scan.Tag(Tag(1))):
            with self.assertRaises(S.LibraryError):
                do()
        scan.Start()
        for do in (scan.Start, scan.Continue, lambda: scan.SlotStarted("A2"), lambda: scan.SlotStarted(None), scan.Back):
            with self.assertRaises(S.LibraryError):
                do()
        scan.SlotStarted("A1")
        self.assertIsNone(scan.Next())
        with self.assertRaisesRegex(S.LibraryError, "was not read"):
            scan.Back()
        scan.Tag(Tag(1))
        with self.assertRaisesRegex(S.LibraryError, "not empty"):
            scan.Empty()


class PowerCut(RelearnCase):
    """The power goes at every step between two writes. The library must load, and no mask may be shown in a slot that it has
    left."""

    def Cut(self, number, after):
        """The service's write number so many fails, before or after it reached the disk."""
        library, count = self.Service.Library, [0]

        def Wrapped(old):
            def Write(*a):
                count[0] += 1
                if count[0] == number and not after:
                    raise Crash()
                old(*a)
                if count[0] == number:
                    raise Crash()
            return Write
        library._Append, library._Write = Wrapped(library._Append), Wrapped(library._Write)

    def Every(self, work, finish):
        """Run work(world) with a cut at write 1, 2, ... until it gets through, and check and finish each time."""
        cuts = 0
        for number in range(1, 200):
            for after in (False, True):
                self.setUp()
                self.Load(A1=1, A3=3, B2=4)
                world = World(self, A1=Tag(1), A3=Tag(3), B2=Tag(4))
                self.Cut(number, after)
                try:
                    work(world)
                except Crash:
                    cuts += 1
                    self.Open()
                    self.Check()
                    for m in self.Data["Masks"]:
                        if m.get("Place") == "library":
                            self.assertEqual(world.Slots.get(m["Slot"]), Tag(m["Id"]), (number, after, m))
                    if world.Fork:
                        self.assertTrue(self.Service.Blocked(), (number, after))
                    finish(world)
                    self.assertEqual([self.Where(n) for n in (1, 3, 4)], [("library", "A1"), ("library", "A3"), ("library", "B2")])
                else:
                    return cuts
        self.fail("this never ends")

    def Sort(self, world):
        """The operator looks at the fork and says where the mask is."""
        if world.Fork:
            slot = next(s for s in ("A1", "A3", "B2") if not world.Slots[s])
            world.Slots[slot], world.Fork = world.Fork, None
        if self.Service.Blocked():
            self.Ok("put_back")
        self.assertEqual(self.Service.Blocked(), "")

    def test_in_a_run(self):
        def Work(world):
            s = self.Service
            s.Pick(MaskId(1))
            world.Fork, world.Slots["A1"] = world.Slots["A1"], None
            s.TagRead(MaskId(1), world.Fork)
            s.ToHead(MaskId(1))
            s.Stamped(MaskId(1))
            s.ToFork(MaskId(1))
            world.Slots["A1"], world.Fork = world.Fork, None
            s.Returned(MaskId(1))
        self.assertGreaterEqual(self.Every(Work, self.Sort), 2 * 2 * 6)

    def test_in_a_relearn(self):
        def Work(world):
            scan = S.Relearn(self.Service)
            scan.Start()
            world.Run(scan)

        def Finish(world):
            self.Sort(world)
            scan = S.Relearn(self.Service)
            if scan.Scan is None:
                scan.Start()
            elif scan.Scan["State"] != "done":
                scan.Continue()
            world.Run(scan)
            self.assertEqual((self.Report()["NotFound"], self.Report()["Read"]), ([], 6))
        self.assertGreaterEqual(self.Every(Work, Finish), 2 * 2 * 13)

    def test_in_a_mixed_relearn(self):
        """The same with a mask that has moved, a turned one, one without a readable tag and a missing one."""
        for number in range(1, 200):
            for after in (False, True):
                self.setUp()
                world, scan = self.Mixed(), S.Relearn(self.Service)
                self.Cut(number, after)
                try:
                    scan.Start()
                    world.Run(scan)
                except Crash:
                    self.Open()
                    self.Check()
                    if world.Fork:
                        self.assertTrue(self.Service.Blocked(), (number, after))
                        world.Slots[next(s for s, r in world.Slots.items() if r is None)], world.Fork = world.Fork, None
                    if self.Service.Blocked():
                        self.Ok("put_back")
                    scan = S.Relearn(self.Service)
                    if scan.Scan is None:
                        scan.Start()
                    elif scan.Scan["State"] != "done":
                        scan.Continue()
                    world.Run(scan)
                    self.CheckMixed()
                else:
                    self.CheckMixed()
                    self.assertGreater(number, 2 * 13)
                    return
        self.fail("this never ends")

    def test_in_a_hand_edit(self):
        def Work(world):
            self.Send("add", id=MaskId(1), slot="B3")
            world.Slots["B3"], world.Slots["A1"] = world.Slots["A1"], None
            try:
                self.Send("add", id=MaskId(1), slot="B3", confirm=True)
            except Crash:
                # A person moves first and enters it then, so here the record may be one step behind.
                world.Slots["A1"], world.Slots["B3"] = Tag(1), None
                if self.Open().Library.Mask(MaskId(1))["Slot"] == "B3":
                    world.Slots["B3"], world.Slots["A1"] = Tag(1), None
                raise

        def Finish(world):
            if self.Where(1) != ("library", "A1"):
                self.Asks("recorded in slot B3", "add", id=MaskId(1), slot="A1")
        self.assertEqual(self.Every(Work, Finish), 4)


class Machine(ServiceCase):
    """What the settings say about the machine, and what it lacks."""

    def Set(self, **fields):
        path = os.path.join(self.Folder, S.SettingsName)
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in dict(d, **fields).items() if v != "gone"}, f)

    def test_what_it_lacks(self):
        tower, camera, program = S.Parts["tower"], S.Parts["camera"], S.Parts["program"]
        self.assertEqual(self.Service.State()["Lacks"], {"Read": [tower, camera], "Run": [tower, camera, program]})
        self.States.clear()
        self.Service.SetReady("camera")
        self.Service.SetReady("camera")                      # said twice, told once
        self.Service.SetReady("tower")
        self.assertEqual([s["Lacks"] for s in self.States], [{"Read": [tower], "Run": [tower, program]}, {"Read": [], "Run": [program]}])
        self.assertEqual({s["Change"] for s in self.States}, {self.Data["Change"]})
        self.Service.SetReady("program")
        self.assertEqual(self.Service.State()["Lacks"], {"Read": [], "Run": []})
        self.Service.SetReady("camera", False)               # unplugged
        self.assertEqual(self.Service.State()["Lacks"]["Read"], [camera])
        with self.assertRaisesRegex(S.LibraryError, "no part"):
            self.Service.SetReady("arm")
        self.Open()                                          # a restart knows nothing of it
        self.assertEqual(len(self.Service.State()["Lacks"]["Run"]), 3)

    def test_no_message_clears_it_or_moves_a_mask(self):
        self.Ok("add", id=MaskId(1), slot="A1")
        lacks = self.Service.State()["Lacks"]
        for op in sorted(self.Service.Edits) + ["ready", "set_ready", "SetReady", "relearn", "start", "pick", "Pick", "read", "run"]:
            for confirm in (False, True):
                self.Send(op, id=MaskId(1), slot="A1", part="tower", ready=True, state={"Lacks": {}}, confirm=confirm)
                self.assertEqual(self.Service.State()["Lacks"], lacks, op)
                self.assertFalse(S.InHand(self.Data), op)
                self.assertIsNone(self.Data.get("Relearn"), op)

    def test_numbers_for_the_plan(self):
        unknown = {"StackSize": None, "StrokeMm": None}
        for given, want in (("gone", unknown), (None, unknown), ({}, unknown), (unknown, unknown), ({"StackSize": 40}, dict(unknown, StackSize=40)),
                            ({"StackSize": 41, "StrokeMm": 120.5, "About": "x"}, {"StackSize": 41, "StrokeMm": 120.5})):
            with self.subTest(given=given):
                self.Set(Machine=given)
                self.assertEqual(self.Open().State()["Machine"], want)
        for wrong in ([], "x", 0, False, {"StackSize": 0}, {"StackSize": 40.5}, {"StackSize": True}, {"StackSize": "40"}, {"StrokeMm": 0},
                      {"StrokeMm": -1}, {"StrokeMm": "120"}, {"StrokeMm": float("inf")}):
            with self.subTest(wrong=wrong):
                self.Set(Machine=wrong)
                with self.assertRaisesRegex(S.LibraryError, "settings file is wrong.*Machine"):
                    self.Open()

    def test_any_number_of_slots(self):
        long = "Cassette B (front, lifts out)"
        for racks in ({"only one": 1}, {"rack A": 8, long: 8, "rack C": 8}, {"rack %d" % r: 20 for r in range(4)}):
            slots = [{"Name": "%s-%d" % (chr(65 + r), n + 1), "Rack": rack} for r, rack in enumerate(racks) for n in range(racks[rack])]
            with self.subTest(len(slots)):
                self.setUp()
                self.Set(Slots=slots)
                self.Open()
                self.Ok("add", id=MaskId(1), slot=slots[-1]["Name"])
                self.assertEqual([(s["Slot"], s["Rack"]) for s in self.Service.State()["Slots"]], [(s["Name"], s["Rack"]) for s in slots])
                self.assertEqual(self.Holds(slots[-1]["Name"]), ("mask", MaskId(1)))
                scan = S.Relearn(self.Service)
                scan.Start()
                while scan.Next():
                    scan.SlotStarted(scan.Next())
                    if scan.Scan["Now"] == slots[-1]["Name"]:
                        scan.Tag(Tag(1))
                        scan.Back()
                    else:
                        scan.Empty()
                report = self.Service.State()["Relearn"]["Report"]
                self.assertEqual((report["Read"], len(report["Empty"]), report["NotFound"]), (len(slots), len(slots) - 1, []))


class Folders(ServiceCase):
    def test_refused_folders(self):
        os.makedirs(os.path.join(self.Dir, "repo", ".git"))
        os.makedirs(os.path.join(self.Dir, "repo", "library"))
        for pattern, folder, serve in (("git checkout", os.path.join(self.Dir, "repo", "library"), None), ("over HTTP", self.Folder, self.Dir),
                                       ("over HTTP", self.Folder, self.Folder), ("over HTTP", self.Folder, os.path.join(self.Folder, "designs")),
                                       ("does not exist", os.path.join(self.Dir, "none"), None)):
            with self.subTest(pattern), self.assertRaisesRegex(S.LibraryError, pattern):
                S.MaskService(folder, serve)
        self.assertEqual(os.listdir(os.path.join(self.Dir, "repo", "library")), [])
        S.MaskService(self.Folder, self.Folder + "2")        # a name that only begins alike is another folder

    def test_damaged_library_is_left_alone(self):
        for text in ("{", json.dumps({"Format": L.Format, "FormatVersion": 1, "Change": 1})):
            with open(self.Service.Library.File, "w") as f:
                f.write(text)
            before = self.Disk()
            with self.assertRaisesRegex(S.LibraryError, "backup"):
                S.MaskService(self.Folder)
            self.assertEqual(self.Disk(), before)
        self.assertIn("error", self.Service.Handle({"op": "get"}))      # and while the service runs

    def test_backup(self):
        d = NewRecords.Design(self)
        self.Ok("add_design", **d)
        target = os.path.join(self.Dir, "backups")
        done = S.Backup(self.Folder, target)
        self.assertEqual(os.listdir(target), [os.path.basename(done)])
        for f in ("library.json", "history.jsonl", S.SettingsName, os.path.join("designs", "g-P", "r1", "drawing.dxf")):
            self.assertEqual(FileBytes(os.path.join(done, f)), FileBytes(os.path.join(self.Folder, f)), f)
        self.assertEqual(S.MaskService(done).State()["Change"], self.Data["Change"])      # it works as a library

    def test_backup_refused(self):
        os.makedirs(os.path.join(self.Dir, "repo", ".git"))
        os.makedirs(os.path.join(self.Dir, "repo2"))
        for pattern, folder, target in (("git checkout", self.Folder, os.path.join(self.Dir, "repo")), ("inside the library", self.Folder, self.Folder),
                                        ("does not exist", os.path.join(self.Dir, "none"), os.path.join(self.Dir, "b")),
                                        ("no library", os.path.join(self.Dir, "repo2"), os.path.join(self.Dir, "b"))):
            with self.subTest(pattern), self.assertRaisesRegex(S.LibraryError, pattern):
                S.Backup(folder, target)
        self.assertFalse(os.path.exists(os.path.join(self.Dir, "none")))
        self.Ok("add_design", **NewRecords.Design(self))
        os.remove(self.Service.Library.Path("designs/g-P/r1/drawing.dxf"))
        with self.assertRaisesRegex(S.LibraryError, "not complete"):
            S.Backup(self.Folder, os.path.join(self.Dir, "b"))
        self.assertTrue(all(n.endswith(".part") for n in os.listdir(os.path.join(self.Dir, "b"))))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(S.Main(["--library-dir", self.Folder, "--backup", self.Folder]), 2)
        self.assertIn("PROBLEM", out.getvalue())


if __name__ == "__main__":
    unittest.main()
