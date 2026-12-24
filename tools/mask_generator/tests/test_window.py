# The window of the mask generator (issue 565), driven without showing it: every question can be answered, and the picture and
# the end of a run appear. Needs a desktop session; skipped without one.

import argparse
import os
import time
import tkinter as tk
import unittest

from helpers import FlowCase, L, MaskId, W
import mask_window


class Shown(FlowCase):
    def Open(self, **k):
        try:
            root = tk.Tk()
        except tk.TclError as e:
            self.skipTest("no desktop: %s" % e)
        root.withdraw()
        options = argparse.Namespace(**dict(dict(p=[], n=[], name="", library=self.Library.Folder, frame=None), **k))
        self.W = mask_window.Window(options, root)
        self.addCleanup(self.Shut)
        return self.W

    def Shut(self):
        try:
            self.W.Waiting = True
            self.W.Close()
            self.W.Thread.join(10)
        except tk.TclError:
            pass

    def Buttons(self):
        return {b.cget("text"): b for b in self.W.Asking.winfo_children() if b.winfo_class() == "TButton"}

    def Until(self, button):
        """Run the window until this button is there."""
        end = time.time() + 60
        while time.time() < end:
            self.W.Root.update()
            for text, b in self.Buttons().items():
                if text.startswith(button):
                    return b
            time.sleep(0.01)
        self.fail("no button %r; the window says:\n%s" % (button, self.W.Log.get("1.0", "end")))

    def Type(self, text):
        self.Until("OK")
        self.W.Entry.delete(0, "end")
        self.W.Entry.insert(0, text)
        self.Buttons()["OK"].invoke()
        self.W.Root.update()

    def test_one_set(self):
        p, n = W.Write(os.path.join(self.Dir, "P.dxf"), W.Example(-1)), W.Write(os.path.join(self.Dir, "N.dxf"), W.Example(1))
        w = self.Open()
        for f in (p, n):
            self.Until("Choose files")
            w.Answer([f], f)
        self.Type("demo-P")                                   # the P goes, the tool adds it itself
        self.Until("Yes, build").invoke()
        self.assertTrue(w.Canvas.find_all())
        self.Type("nonsense")
        self.Until("OK")
        self.assertIn("An ID looks like", " ".join(c.cget("text") for c in w.Asking.winfo_children() if c.winfo_class() == "TLabel"))
        self.Type(MaskId("20260105", 1))
        self.Type(MaskId("20260105", 2))
        self.Until("Another set")
        self.assertEqual([m["Design"] for m in L.MaskLibrary(self.Library.Folder).Masks()], ["demo-P", "demo-N"])
        self.Buttons()["Another set"].invoke()
        self.Until("Choose files")

    def test_stop_and_problems(self):
        w = self.Open()
        self.Until("Stop").invoke()
        self.Until("Another set")
        self.assertIn("Nothing was saved", w.Log.get("1.0", "end"))
        self.Shut()
        bad = W.Write(os.path.join(self.Dir, "P.dxf"), {"OPENINGS": [W.Box(0, 0, 9, 9)] * 2})
        w = self.Open(p=[bad], n=[bad + "x"], name="demo")
        self.Until("Another set")
        self.assertIn("PROBLEM", w.Log.get("1.0", "end"))

    def test_close_while_building(self):
        w = self.Open()
        self.Until("Choose files")
        w.Waiting = False
        w.Close()
        self.assertTrue(w.Root.winfo_exists())                # the first click only warns


if __name__ == "__main__":
    unittest.main()
