# The window of the mask generator (issue 565), driven without showing it: every question can be answered, and the picture and
# the end of a run appear. Needs a desktop session; skipped without one.

import argparse
import gc
import os
import threading
import time
import tkinter as tk
import unittest
import unittest.mock

from helpers import FlowCase, L, MaskId, W
import mask_window
import pi_library
import test_pi


class Windowed:
    def Open(self, **k):
        try:
            root = tk.Tk()
        except tk.TclError as e:
            self.skipTest("no desktop: %s" % e)
        root.withdraw()
        options = argparse.Namespace(**dict(dict(p=[], n=[], name="", library=self.Library.Folder, frame=None, pi=""), **k))
        self.W = mask_window.Window(options, root)
        self.addCleanup(self.Shut)
        return self.W

    def Shut(self):
        if self.W is None:
            return
        try:
            self.W.Waiting = True
            self.W.Close()
            self.W.Thread.join(10)
        except tk.TclError:
            pass
        self.W = None
        gc.collect()                                          # here, because Tk ends the process when another thread deletes a window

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


class Shown(Windowed, FlowCase):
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
        self.assertIn("No new mask was saved", w.Log.get("1.0", "end"))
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


class WithPi(Windowed, test_pi.PiCase):
    def Log(self):
        return self.W.Log.get("1.0", "end")

    def test_offered_at_the_start(self):
        self.Make()
        self.Open(pi=self.Server.Address)
        self.Until("Send").invoke()
        self.Until("Choose files")
        self.Same(designs=1, masks=1)
        self.Shut()
        self.Open(pi=self.Server.Address)
        self.Until("Choose files")                            # nothing is left to send, so nothing is asked
        self.assertNotIn("Send 1", self.Log())

    def test_address_after_a_set_and_a_fault_in_the_sending(self):
        """After the masks are saved, no message may say that nothing was saved."""
        p, n = W.Write(os.path.join(self.Dir, "P.dxf"), W.Example(-1)), W.Write(os.path.join(self.Dir, "N.dxf"), W.Example(1))
        self.Open(p=[p], n=[n], name="demo")
        self.Until("Yes, build").invoke()
        self.Type(MaskId("20260105", 1))
        self.Type(MaskId("20260105", 2))
        self.Until("Another set")
        self.assertEqual(self.Log().count("library on the Pi"), 1)
        self.Buttons()["Send to the Pi"].invoke()
        self.Type(self.Server.Address)
        self.Until("Send everything")
        self.Server.Stop()
        self.Buttons()[next(t for t in self.Buttons() if t.startswith("Send everything"))].invoke()
        self.Until("Another set")
        self.assertIn("offers it again the next time", self.Log())
        self.assertNotIn("No new mask was saved", self.Log())
        self.assertEqual(pi_library.ReadAddress(self.Library), self.Server.Address)
        self.assertIn("Open the folder of the mask", self.Buttons())

    def test_a_library_that_is_away(self):
        """The buttons come back, whatever stops the sending."""
        self.Open()
        self.Until("Choose files")
        self.Buttons()["Stop"].invoke()
        self.Until("Another set")
        with unittest.mock.patch.object(L, "MaskLibrary", side_effect=FileNotFoundError("the drive is away")):
            self.Buttons()["Send to the Pi"].invoke()
            self.Until("Another set")
        self.assertIn("The sending failed", self.Log())
        self.assertIn("the drive is away", self.Log())

    def test_close_while_sending(self):
        self.Make()
        waits = threading.Event()
        self.addCleanup(waits.set)
        self.Server.Before = lambda m: {"ok": False, "error": "late", "waited": waits.wait(20)} if m["op"] == "add_design" else None
        w = self.Open(pi=self.Server.Address)
        self.Until("Send").invoke()
        test_pi.WaitFor(lambda: any('"add_design"' in t for t in self.Server.Texts))
        w.Close()
        self.assertTrue(w.Root.winfo_exists())                # the first click only warns
        w.Close()
        w.Thread.join(5)
        self.assertFalse(w.Thread.is_alive())                 # it did not wait for the Pi's answer
        self.assertIsNone(L.MaskLibrary(self.Library.Folder).Designs()[0]["SentToPi"])


if __name__ == "__main__":
    unittest.main()
