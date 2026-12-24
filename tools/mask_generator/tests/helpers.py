# Shared by the mask generator's tests (issue 565): paths, a script that answers the questions, and a library in a temporary
# folder. FreeCAD is replaced by a stand-in here; test_masks.py uses the real one.

import os
import pathlib
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
Tests = os.path.dirname(os.path.abspath(__file__))
Tool = os.path.dirname(Tests)
sys.path[:0] = [Tool, Tests]

import dxf_writer as W
import mask_frame
import mask_generator as M
import mask_library as L


def MaskId(day, n):
    head = "%s%03d" % (day, n)
    return "%s-%03d-%d" % (day, n, L.DammDigit(head))


class Script:
    """Answers questions from a list of (key, answer), in order. Any other question, or a question left over, is an error."""

    def __init__(self, *answers):
        self.Answers, self.Asked, self.Said, self.Scenes = list(answers), [], [], []
        self.Offered = {}                                     # the options of the last question with each key

    def _Next(self, key, question):
        self.Asked.append((key, question))
        if key == "center" and self.Answers[:1] and self.Answers[0][0] != "center":
            return "center"                                # the usual answer; the tests about centering give it themselves
        if not self.Answers or self.Answers[0][0] != key:
            raise AssertionError("unexpected question %s: %s\nexpected: %s" % (key, question, self.Answers[:1]))
        return self.Answers.pop(0)[1]

    def Say(self, text, level="note"):
        self.Said.append((level, text))

    def Ask(self, key, question, options):
        self.Offered[key] = options
        answer = self._Next(key, question)
        if answer not in [v for v, _ in options]:
            raise AssertionError("%s is not offered: %s\n%s" % (answer, options, question))
        return answer

    def AskText(self, key, question, default, check):
        value, problem = check(self._Next(key, question) or default)
        return self.AskText(key, problem, default, check) if problem else value

    def AskFiles(self, key, question):
        return self._Next(key, question)

    def Show(self, scene, path):
        self.Scenes.append(scene)

    def Busy(self, text):
        pass

    def Text(self, level=None):
        return "\n".join(t for l, t in self.Said if level in (None, l))


class FlowCase(unittest.TestCase):
    """A temporary folder with a library, and masks "built" without FreeCAD."""

    def setUp(self):
        self.Dir = tempfile.mkdtemp(prefix="rmr_mask_test_")
        self.addCleanup(shutil.rmtree, self.Dir, True)
        self.Library = L.MaskLibrary(os.path.join(self.Dir, "library"))
        self.Frame = mask_frame.LoadFrame(mask_frame.RepoFrame)
        self.Built, self.Count = [], 0
        old = M.BuildMasks
        self.addCleanup(setattr, M, "BuildMasks", old)
        M.BuildMasks = self.FakeBuild

    def FakeBuild(self, ui, stencils, frame, shift, folder):
        out = {}
        for s in stencils:
            self.Built.append((s.Design, s.Revision, shift, s))
            out[id(s)] = os.path.join(folder, "%s_r%d.step" % (s.Design, s.Revision))
            with open(out[id(s)], "w") as f:
                f.write("stand-in")
        return out

    def Draw(self, name, openings, marks=(), motion=None, **more):
        layers = {"OPENINGS": openings, "REGISTRATION": list(marks)}
        if motion:
            import numpy as np
            import outline_geometry as G
            layers = {k: [o.tolist() for o in G.Moved([np.array(o, float) for o in v], motion)] for k, v in layers.items()}
        return W.Write(os.path.join(self.Dir, name), {k: v for k, v in layers.items() if v}, **more)

    def Ids(self, n):
        out = [("id", MaskId("20260105", self.Count + k + 1)) for k in range(n)]
        self.Count += n
        return out

    def Go(self, p, n, *answers, ids=0, name="demo"):
        """Run one set; ids: how many masks must be built. Returns (script, records)."""
        ui = Script(*answers, *([("confirm", "yes")] + self.Ids(ids) if ids else []))
        before = len(self.Built)
        made = M.Generate(ui, self.Library, self.Frame, p if isinstance(p, list) else [p], n if isinstance(n, list) else [n], name)
        self.assertEqual(ui.Answers, [], "questions that were not asked")
        self.assertEqual(len(made), ids)
        self.assertEqual(len(self.Built) - before, ids)
        return ui, made

    def Unchanged(self, error, p, n, *answers, name="demo"):
        """The run stops with this error and leaves the library's files as they were."""
        def Files():
            return {str(f): f.read_bytes() for f in pathlib.Path(self.Library.Folder).rglob("*") if f.is_file()}
        before, ui = Files(), Script(*answers)
        with self.assertRaises(error) as e:
            M.Generate(ui, self.Library, self.Frame, p if isinstance(p, list) else [p], n if isinstance(n, list) else [n], name)
        self.assertEqual(ui.Answers, [])
        self.assertEqual(Files(), before)
        self.assertNotIn("id", [k for k, _ in ui.Asked])
        return ui, str(e.exception)
