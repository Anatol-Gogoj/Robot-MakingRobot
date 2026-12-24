# Real masks through FreeCAD (issue 565). Slow: about a minute per mask. The classes do not depend on each other; run them
# at the same time to save time:
#   python -m unittest test_masks.ExamplePair      and the same with test_masks.Refusals and test_masks.FrameFromStep

import copy
import json
import os
import unittest

from helpers import FlowCase, M, MaskId, Script, Tool, W
import dxf_reader
import mask_frame
import mask_library as L

RealBuild = M.BuildMasks
Example = os.path.join(Tool, "example")


class Real(FlowCase):
    def setUp(self):
        super().setUp()
        M.BuildMasks = RealBuild
        try:
            M.FindFreeCad()
        except M.Refused as e:
            self.skipTest(str(e))


class ExamplePair(Real):
    def test_two_steps_and_two_library_entries(self):
        """The done-when of the issue. Every STEP was compared with its drawing, and ran the same checks as today's mask, in
        mask_worker.py; a difference would have refused the run."""
        ui = Script(("confirm", "yes"), ("id", MaskId("20260105", 1)), ("id", MaskId("20260105", 2)))
        M.Generate(ui, self.Library, self.Frame, [os.path.join(Example, "example_P.dxf")], [os.path.join(Example, "example_N.dxf")], "example")
        again = L.MaskLibrary(self.Library.Folder)
        self.assertEqual([(m["Design"], m["Revision"]) for m in again.Masks()], [("example-P", 1), ("example-N", 1)])
        self.assertEqual(len(again.Designs()), 2)
        for m in again.Masks():
            with open(again.Path(m["Step"]), "rb") as f:
                self.assertTrue(f.read(20).startswith(b"ISO-10303-21"))
        for text in ("second reading by FreeCAD agrees", "same checks as today's mask", "4 openings where the drawing has them"):
            self.assertEqual(ui.Text("note").count(text), 2, text)


class Refusals(Real):
    """The frame must have what the storage needs, and must be the one that was recorded."""

    def Fails(self, text, job=None, **changes):
        frame = dict(copy.deepcopy(self.Frame), **changes)
        with self.assertRaisesRegex(M.Refused, text):
            M.RunWorker(M.FindFreeCad(), dict(dict(FrameData=M.FrameData(frame), Outlines=[W.Box(-5, -5, 5, 5)], Letter="P", Lines=["1", "R1"],
                                                   Step=os.path.join(self.Dir, "m.step")), **(job or {})), self.Dir, "job")
        self.assertFalse(os.path.exists(os.path.join(self.Dir, "m.step")))

    def test_frame_without_storage_features(self):
        self.Fails("lacks a storage feature the machine needs: tabs", Base="lobe")

    def test_changed_frame_with_the_same_version(self):
        self.Fails("has changed, but its version is still 1", Cuts=[dict(X=57.0, Y=20.0, R=1.0, Z0=2.0, Z1=9.0)])

    def test_letters_need_a_free_flat_place(self):
        marks = copy.deepcopy(self.Frame["Marks"])
        marks["Polarity"]["X"] = -10.0
        self.Fails("letters do not lie", Marks=marks)

    def test_letters_keep_their_distance_from_an_edge(self):
        marks = copy.deepcopy(self.Frame["Marks"])
        marks["Polarity"]["X"] -= 6.0
        self.Fails("letters (come within|do not lie)", Marks=marks)

    def test_a_number_that_does_not_fit(self):
        self.Fails("too long for its place", job=dict(Lines=["123456", "R1"]))

    def test_two_readers_that_disagree(self):
        """The same length and size, but an arc that bulges the other way."""
        dxf = self.Draw("a.dxf", [W.Box(0, 0, 9, 9), [[2.0, 4.0, 0.5], [7.0, 4.0, 0.5]]])
        lines = [[float(v) for v in x] for x in dxf_reader.ReadDxf(dxf).AllSegments()]
        k = next(i for i, x in enumerate(lines) if abs(x[4]) > 0.1)
        lines[k][4] *= -1
        self.Fails("Two DXF readers disagree", job=dict(Dxf=dxf, DxfLines=lines))


class LongestMarks(Real):
    def test_every_letter_has_its_place(self):
        """The widest text the marks allow stays off the holes and off the ring where the ejector feet land, on an N."""
        got = M.RunWorker(M.FindFreeCad(), dict(FrameData=M.FrameData(self.Frame), Outlines=[W.Box(-5, -5, 5, 5)], Letter="N",
                                                Lines=["8888", "R88"], Step=os.path.join(self.Dir, "m.step")), self.Dir, "job")
        self.assertIn("to the nearest hole or edge", "\n".join(got["Notes"]))


class FrameFromStep(Real):
    def test_a_frame_file_with_a_step(self):
        """A lab PC's own frame: a frame file outside the repo that names a STEP file. Recorded first, then used."""
        blank = os.path.join(self.Dir, "blank.step")
        M.RunWorker(M.FindFreeCad(), dict(FrameData=M.FrameData(self.Frame), Outlines=[W.Box(-5, -5, 5, 5)], Letter="P", Lines=["8", "R8"],
                                          Step=blank), self.Dir, "blank")
        # the mask above carries marks on its left tabs; this frame has its own on the right ones
        frame = {k: v for k, v in M.FrameData(self.Frame).items() if k not in ("Recorded", "NotForPrint", "About")}
        frame.update(Name="lab", Version="7", Base="step", File="blank.step", Marks=dict(
            frame["Marks"], Polarity=dict(frame["Marks"]["Polarity"], X=53.5), Design=dict(frame["Marks"]["Design"], X=54.0, Width=8.2)))
        path = os.path.join(self.Dir, "frame.json")
        with open(path, "w") as f:
            json.dump(frame, f)
        ui = Script()
        M.RecordFrame(ui, path)
        loaded = mask_frame.LoadFrame(path)
        self.assertEqual(loaded["Recorded"]["Version"], "7")
        steps = os.path.join(self.Dir, "lab.step")
        got = M.RunWorker(M.FindFreeCad(), dict(FrameData=M.FrameData(loaded), Outlines=[W.Box(-9, -5, 5, 5), W.Circle(20, 0, 3)],
                                                Letter="N", Lines=["12", "R2"], Step=steps), self.Dir, "lab")
        self.assertIn("2 openings where the drawing has them", "\n".join(got["Notes"]))


if __name__ == "__main__":
    unittest.main()
