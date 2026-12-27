# The library on the Pi (issue 633): copying from it, sending to it, and every way in which that can go wrong. The Pi is
# pi_server.py with the real MaskService, in a temporary folder. test_bridge.py uses the real bridge.
#   python -m unittest test_pi       from this folder

import base64
import hashlib
import json
import os
import re
import shutil
import socket
import threading
import unittest
import unittest.mock

from helpers import FlowCase, L, M, MaskId, Script, W
import mask_frame
import pi_library as P
import pi_link
from pi_server import PiServer, Places, Repo, WaitFor

Send = ("send", "send")


def Square(k):
    """A stencil that no other k has."""
    return [[[float(x), float(y), 0.0] for x, y in ((0, 0), (10 + k, 0), (10 + k, 7), (0, 5))]]


class PiCase(FlowCase):
    """A PC with a library, and a Pi. No connection may be open while a question is, and only library messages may arrive."""

    def setUp(self):
        super().setUp()
        for patch in (unittest.mock.patch("os.fsync"), unittest.mock.patch.object(P, "BusySeconds", 0.01),
                      unittest.mock.patch.dict(os.environ)):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("RMR_MASK_LIBRARY", None)
        pi_link.Stopped.clear()
        self.Server = PiServer(os.path.join(self.Dir, "pi"))
        self.addCleanup(self.Server.Stop)
        self.addCleanup(lambda: self.assertEqual(self.Server.Bad, []))

    def Pc(self, name="pc2"):
        return L.MaskLibrary(os.path.join(self.Dir, name))

    def Pi(self, library=None):
        return P.PiLibrary(self.Server.Address, library or self.Library)

    def Ui(self, *answers):
        test = self

        class Watched(Script):
            def _Next(self, key, question):
                WaitFor(lambda: not test.Server.Clients)
                return super()._Next(key, question)
        return Watched(*answers)

    def Make(self, name="demo-P", revision=1, k=None, n=None, library=None, trial=False, number=None, **more):
        """A design (unless it is there) and a mask of it, as the tool saves them. Returns the mask's record."""
        library, self.Count = library or self.Library, self.Count + 1
        k, there = self.Count if k is None else k, library.Design(name, revision)
        dxf, svg, frame, step = (os.path.join(self.Dir, "%d.%s" % (self.Count, end)) for end in ("dxf", "svg", "json", "step"))
        for path, text in ((dxf, "drawing %s %s" % (name, k)), (svg, "<svg/>"), (step, "step"),
                           (frame, json.dumps({"Name": "f", "NotForPrint": "a trial"} if trial else {"Name": "f"}))):
            with open(path, "w") as f:
                f.write(text)
        with open(dxf, "rb") as f:
            r = L.NewDesign(name, number or library.Number(name), revision, name.rstrip("0123456789")[-1], Square(k), [], (0, 0), [],
                            hashlib.sha256(f.read()).hexdigest(), "t")
        r.update(more)
        m = L.NewMask(MaskId("20260106", n or self.Count), name, revision, r["Polarity"], "example-frame", "2", "t")
        library.Save([] if there else [dict(Record=r, Files={"Dxf": dxf, "Preview": svg}, Names={"Dxf": "drawing.dxf", "Preview": "preview.svg"})],
                     [dict(Record=m, Files={"Step": step, "FrameFile": frame}, Names={"FrameFile": "frame.json"})])
        return m

    def Send(self, *answers, library=None, asked=True, pi=None):
        """One try to send. Returns (script, whether everything is there)."""
        ui, pi = self.Ui(*answers), pi or self.Pi(library)
        done = pi.Send(ui, asked)
        self.assertEqual(ui.Answers, [], "questions that were not asked")
        self.assertIsNone(pi.Link)
        return ui, done

    def Files(self, folder):
        out = {}
        for path, _, names in os.walk(folder):
            for n in names:
                with open(os.path.join(path, n), "rb") as f:
                    out[os.path.relpath(os.path.join(path, n), folder)] = f.read()
        return out

    def Same(self, library=None, designs=None, masks=None):
        """Every record is on both sides once, with its files on the Pi and the same SentToPi."""
        here, there = L.MaskLibrary((library or self.Library).Folder).Data, self.Server.Data()
        for field in ("Designs", "Masks"):
            a, b = ({r["EntryId"]: r for r in side[field]} for side in (here, there))
            self.assertEqual(sorted(a), sorted(b))
            self.assertEqual((len(a), len(b)), (len(here[field]), len(there[field])))
            for entry, r in a.items():
                self.assertEqual(r["SentToPi"], b[entry]["SentToPi"])
        for d in there["Designs"]:
            if d["DxfSha256"]:
                for field in ("Dxf", "Preview"):
                    self.assertTrue(os.path.isfile(os.path.join(self.Server.Folder, *d[field].split("/"))), d["Design"])
        for want, field in ((designs, "Designs"), (masks, "Masks")):
            if want is not None:
                self.assertEqual(len(there[field]), want)


class Sending(PiCase):
    def test_a_set_from_drawings_to_the_pi(self):
        """The done-when of the issue, with a stand-in for FreeCAD. The repo's frame is a trial frame, so sending it is a choice."""
        p, n = W.Write(os.path.join(self.Dir, "P.dxf"), W.Example(-1)), W.Write(os.path.join(self.Dir, "N.dxf"), W.Example(1))
        ui, pi, saved = self.Ui(("confirm", "yes"), *self.Ids(2), ("send", "all")), self.Pi(), []
        self.assertTrue(pi.Start(ui))
        M.Generate(ui, self.Library, self.Frame, [p], [n], "demo", pi, saved)
        self.assertEqual(len(saved), 2)
        self.assertTrue(M.SendToPi(ui, self.Library, pi)[1])
        self.assertEqual([v for v, _ in ui.Offered["send"]], ["no", "all"])         # sending trial masks is never the first answer
        self.assertIn("2 designs and 2 masks", ui.Asked[-1][1])
        self.assertIn("Only while no run is under way.", ui.Asked[-1][1])
        self.assertIn(saved[0]["Id"], ui.Asked[-1][1])
        self.Same(designs=2, masks=2)
        for m in self.Server.Data()["Masks"]:
            self.assertTrue(m["SentToPi"] and os.path.isfile(os.path.join(self.Server.Folder, *m["FrameFile"].split("/"))))
        for d in self.Library.Designs():
            mine = self.Library.Path(d["Dxf"])
            with open(mine, "rb") as a, open(os.path.join(self.Server.Folder, *d["Dxf"].split("/")), "rb") as b:
                self.assertEqual(a.read(), b.read())
        self.assertIn("say so on the Masks tab", ui.Text())

    def test_twice(self):
        self.Make(), self.Make("demo-N")
        self.assertTrue(self.Send(Send)[1])
        before = self.Files(self.Server.Folder), self.Files(self.Library.Folder)
        ui, done = self.Send()
        self.assertTrue(done)
        self.assertIn("has everything", ui.Text())
        self.assertEqual((self.Files(self.Server.Folder), self.Files(self.Library.Folder)), before)
        self.assertFalse(any("change_id" in t for t in self.Server.Texts))

    def test_not_now(self):
        self.Make()
        before = self.Files(self.Library.Folder)
        self.assertFalse(self.Send(("send", "no"))[1])
        self.assertEqual(self.Files(self.Library.Folder), before)
        self.assertEqual({json.loads(t)["op"] for t in self.Server.Texts}, {"get"})

    def test_a_connection_that_breaks(self):
        """At every place, in every kind of message: nothing is lost, nothing is twice, and the next try finishes."""
        for op, which in (("add_design", 1), ("add_design", 2), ("add_mask", 1), ("get", 1)):
            for place in Places:
                with self.subTest(op=op, which=which, place=place):
                    self.tearDownPi()
                    self.Make(), self.Make("demo-N")
                    count = {"add_mask": 3}.get(op, which) if place == Places[0] else which      # there the server knows only "add"
                    self.Server.Break = (op, count, place)
                    ui, done = self.Send(*([Send] if op != "get" else []))
                    self.assertFalse(done)
                    self.assertIsNone(self.Server.Break)
                    self.assertIn("does not answer", ui.Text("warn"))
                    self.assertTrue(self.Send(Send)[1])
                    self.Same(designs=2, masks=2)
                    self.assertIn("has everything", self.Send()[0].Text())

    def tearDownPi(self):
        """A new Pi and a new library."""
        self.Server.Stop()
        self.assertEqual(self.Server.Bad, [])
        for name in ("pi", "library"):
            shutil.rmtree(os.path.join(self.Dir, name), True)
        self.Library, self.Server = L.MaskLibrary(os.path.join(self.Dir, "library")), PiServer(os.path.join(self.Dir, "pi"))
        self.addCleanup(self.Server.Stop)

    def test_the_answer_to_the_last_record_gets_lost(self):
        """Nothing is left to send then, but this PC still has to learn that it arrived."""
        self.Make()
        self.Server.Break = ("add_mask", 1, Places[2])
        self.assertFalse(self.Send(Send)[1])
        self.assertIsNone(self.Library.Masks()[0]["SentToPi"])
        ui, done = self.Send()
        self.assertTrue(done)
        self.Same(designs=1, masks=1)

    def test_the_pi_is_away(self):
        self.Make()
        before = self.Files(self.Library.Folder)
        self.Server.Stop()
        ui, done = self.Send()
        self.assertFalse(done)
        self.assertEqual(len(ui.Said), 1)
        self.assertIn("offers it again", ui.Text("warn"))
        self.assertEqual(self.Files(self.Library.Folder), before)

    def test_noise_and_fragments(self):
        self.Server.Noise = True
        self.Make()
        self.assertTrue(self.Send(Send)[1])
        self.Same(designs=1, masks=1)
        self.assertGreater(len(self.Server.Pongs), 2)
        self.assertEqual(set(self.Server.Pongs), {b"are you there"})

    def test_order_of_revisions(self):
        self.Make("a-P"), self.Make("b-P"), self.Make("a-P", 2), self.Make("a-P", 3)
        self.assertTrue(self.Send(Send)[1])
        self.assertEqual([P.Name(d) for d in self.Server.Data()["Designs"]], ["a-P r1", "b-P r1", "a-P r2", "a-P r3"])

    def test_void_masks_go_too(self):
        m = self.Make()
        self.Library.Save([], [], [(m["Id"], "void", "bad print")])
        self.assertTrue(self.Send(Send)[1])
        self.assertEqual(self.Server.Data()["Masks"][0]["State"], "void")


class Answers(PiCase):
    """One test for each answer of the Pi."""

    def Hook(self, op, do, times=1):
        """Call do(message) before the Pi handles a message; what it returns is the answer instead."""
        left = [times]

        def Before(m):
            if m["op"] == op and left[0]:
                left[0] -= 1
                return do(m)
        self.Server.Before = Before

    def Sent(self, op):
        return [m for m in map(json.loads, self.Server.Texts) if m["op"] == op]

    def test_ok_uses_the_new_change(self):
        self.Make(), self.Make("demo-N")
        self.Send(Send)
        self.assertEqual([m["change"] for m in self.Sent("add_design") + self.Sent("add_mask")], [0, 1, 2, 3])
        self.assertEqual(sum(m.get("full") is True for m in self.Sent("get")), 1)     # the drawings hold up the bridge

    def test_already(self):
        """The same record arrived on another way, together with something that this PC has not seen."""
        self.Make()

        def Do(m):
            self.assertTrue(self.Server.Do("add_design", record=m["record"], files=m["files"])["ok"])
            self.assertTrue(self.Server.Do("new_mask", id=MaskId("20260107", 1), design="other-N", revision=1, polarity="N", frame_name="f",
                                           frame_version="1")["ok"])
        self.Hook("add_design", Do)
        self.assertTrue(self.Send(Send)[1])
        self.Same(designs=2, masks=2)                       # it was compared with the new state before the mask went

    def test_already_for_a_record_that_is_not_there(self):
        self.Make()
        self.Hook("add_design", lambda m: {"ok": True, "already": True, "change": 0})
        ui, done = self.Send(Send)
        self.assertFalse(done)
        self.assertIsNone(self.Library.Designs()[0]["SentToPi"])
        self.assertIn("does not show it", ui.Text("warn"))

    def test_stale(self):
        other = self.Pc()
        self.Make(), self.Make("x-P", library=other, k=50, number=7)

        def Do(m):
            self.assertTrue(self.Send(Send, library=other)[1])
        self.Hook("add_design", Do)
        with unittest.mock.patch.object(self, "Ui", Script):           # here the first PC is still connected
            self.assertTrue(self.Send(Send)[1])
        self.assertEqual(sorted(d["Design"] for d in self.Server.Data()["Designs"]), ["demo-P", "x-P"])
        self.assertIsNotNone(self.Library.Design("x-P", 1))

    def test_stale_and_the_name_is_gone(self):
        other = self.Pc()
        self.Make(), self.Make(library=other, k=50)
        self.Hook("add_design", lambda m: self.Send(Send, library=other) and None)
        with unittest.mock.patch.object(self, "Ui", Script):
            ui, done = self.Send(Send)
        self.assertFalse(done)
        self.assertEqual(ui.Text().count("demo-P r1, number 1"), 2)    # both records are shown
        self.assertEqual(len(self.Server.Data()["Designs"]), 1)

    def test_stale_without_end(self):
        def Other(m=None):
            self.assertTrue(self.Server.Do("new_mask", id=MaskId("20260107", len(self.Server.Service.Library.Masks()) + 1), design="q-P", revision=1,
                                           polarity="P", frame_name="f", frame_version="1")["ok"])
        Other()
        self.Make(number=2), self.Make("demo-N")
        self.Hook("add_design", Other, 5)
        ui, done = self.Send(Send)
        self.assertFalse(done)
        self.assertIn("demo-P r1 was not sent: the library on the Pi changed again and again", ui.Text("warn"))
        self.assertEqual(len(self.Sent("add_design")), 5 + 2)          # then the next one went, after one more look

    def Copy(self):
        """A design whose drawing is already on the Pi under another name: made while the Pi was away."""
        other = self.Pc()
        self.Make("first-P", library=other, k=3)
        self.Send(Send, library=other)
        self.Make("demo-P", k=3, number=2)

    def test_confirm_no(self):
        self.Copy()
        ui, done = self.Send(Send, ("piasks", "leave"))
        self.assertFalse(done)
        self.assertEqual(ui.Offered["piasks"][0][0], "leave")
        self.assertIn("exactly this drawing, as first-P r1", ui.Asked[-1][1])
        self.assertEqual(len(self.Server.Data()["Designs"]), 1)
        self.assertEqual(len(self.Sent("add_mask")), 1)                # its mask did not go either

    def test_confirm_yes(self):
        self.Copy()
        self.assertTrue(self.Send(Send, ("piasks", "send"))[1])
        self.Same(designs=2, masks=2)
        a, b = self.Sent("add_design")[-2:]
        self.assertEqual({k for k in set(a) | set(b) if a.get(k) != b.get(k)}, {"req", "confirm"})

    def test_confirm_after_a_restart_and_after_a_change(self):
        self.Copy()
        server, test, asked = self.Server, self, []

        class Slow(Script):
            def _Next(self, key, question):
                if key == "piasks":
                    asked.append(question)
                    if len(asked) == 1:
                        server.Restart()
                    if len(asked) == 2:
                        test.assertTrue(server.Do("new_mask", id=MaskId("20260107", 1), design="first-P", revision=1, polarity="P", frame_name="f",
                                                  frame_version="1", slot="A1")["ok"])
                return super()._Next(key, question)
        with unittest.mock.patch.object(self, "Ui", Slow):
            self.assertTrue(self.Send(Send, *[("piasks", "send")] * 3)[1])
        self.assertEqual(len(asked), 3)                                # nobody but the operator answers, however often it comes
        self.Same(designs=2, masks=3)

    def test_the_same_design_at_another_place(self):
        """A set that is centered again: the same shapes with another shift. The Pi asks, but its first answer must not split the set."""
        self.Make(k=3), self.Make("demo-N", k=4)
        self.Send(Send)
        self.Make(revision=2, k=3, Shift=[1.0, 0.0]), self.Make("demo-N", 2, k=5)
        ui, done = self.Send(Send, ("piasks", "send"))
        self.assertTrue(done)
        self.assertEqual(ui.Offered["piasks"][0][0], "send")
        self.assertIn("That is this design itself, demo-P r1, at another place on the mask", ui.Asked[-1][1])
        self.Same(designs=4, masks=4)

    def test_same_shapes_that_only_this_tool_finds(self):
        other = self.Pc()
        self.Make("first-P", library=other, k=3)
        self.Send(Send, library=other)
        self.Make("demo-P", k=3.01, number=2)                          # within the tolerance, but not the same numbers
        ui, done = self.Send(Send, ("samethere", "leave"))
        self.assertFalse(done)
        self.assertEqual(ui.Offered["samethere"][0][0], "leave")
        self.assertTrue(self.Send(Send, ("samethere", "send"))[1])
        self.Same(designs=2, masks=2)

    def test_conflict(self):
        self.Make(), self.Make("demo-N")

        def Do(m):
            theirs = dict(m["record"], EntryId="another-entry", Created="then", Number=3)
            return {"error": "The library already has another demo-P r1.", "conflict": {"sent": m["record"], "library": theirs}}
        self.Hook("add_design", Do)
        before = self.Library.Designs()[0]
        ui, done = self.Send(Send)
        self.assertFalse(done)
        text = ui.Text("warn")
        self.assertIn("this PC: demo-P r1, number 1", text)
        self.assertIn("the Pi: demo-P r1, number 3, made then, entry another-", text)
        self.assertEqual(self.Library.Designs()[0], before)
        self.assertEqual([m["Design"] for m in self.Server.Data()["Masks"]], ["demo-N"])

    def test_error_and_the_rest(self):
        self.Make(), self.Make("demo-P", 2), self.Make("demo-N")
        self.Hook("add_design", lambda m: {"error": "The disk is full."})
        ui, done = self.Send(Send)
        self.assertFalse(done)
        self.assertIn("The Pi refused demo-P r1: The disk is full.", ui.Text("warn"))
        self.assertIn("demo-P r2 was not sent, because the revision before it", ui.Text("warn"))
        self.assertEqual([d["Design"] for d in self.Server.Data()["Designs"]], ["demo-N"])
        self.assertTrue(self.Send(Send)[1])
        self.Same(designs=3, masks=3)

    def test_busy(self):
        self.Make()
        self.Hook("add_design", lambda m: {"error": "The library is busy. Try again in a moment."}, 3)
        self.assertTrue(self.Send(Send)[1])

    def test_no_answer(self):
        self.Make()
        go = threading.Event()
        self.Hook("add_design", lambda m: go.wait(20) and {"error": "too late"})
        with unittest.mock.patch.object(pi_link, "AnswerSeconds", 0.5), unittest.mock.patch.object(self, "Ui", Script):
            ui, done = self.Send(Send)
        go.set()
        self.assertFalse(done)
        self.assertIn("no answer within", ui.Text("warn"))

    def test_an_answer_that_means_nothing(self):
        self.Make()
        self.Hook("add_design", lambda m: {"odd": 1})
        ui, done = self.Send(Send)
        self.assertFalse(done)
        self.assertIn("does not understand", ui.Text("warn"))


class Restored(PiCase):
    """The Pi was restored from an older backup, or two PCs work with it."""

    def test_missing_records_are_sent_again(self):
        self.Make()
        self.Send(Send)
        kept = self.Files(self.Server.Folder)
        self.Make("demo-N"), self.Make("demo-P", 2)
        self.Send(Send)
        self.Server.Stop()
        shutil.rmtree(self.Server.Folder)
        self.Server = PiServer(os.path.join(self.Dir, "pi"))
        for name, content in kept.items():
            path = os.path.join(self.Server.Folder, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(content)
        self.Server.Restart()
        self.addCleanup(self.Server.Stop)
        ui, done = self.Send(Send)
        self.assertTrue(done)
        self.assertIn("were on the Pi before and are missing there now", ui.Text("warn"))
        self.Same(designs=3, masks=3)

    def test_a_copy_without_its_drawing_waits_for_the_other_pc(self):
        other = self.Pc()
        self.Make(library=other)
        self.Send(Send, library=other)
        self.assertTrue(self.Pi().Start(self.Ui()))                    # this PC has a copy now, without the drawing
        self.assertEqual(self.Library.Designs()[0]["Outlines"], other.Designs()[0]["Outlines"])
        self.Server.Stop()
        shutil.rmtree(self.Server.Folder)
        self.Server = PiServer(os.path.join(self.Dir, "pi"))
        self.addCleanup(self.Server.Stop)
        self.Make("own-P", number=2)
        ui, done = self.Send(Send)
        self.assertFalse(done)
        self.assertIn("demo-P r1, any later revision of it and their masks are not sent: its drawing is not here", ui.Text("warn"))
        self.assertEqual([d["Design"] for d in self.Server.Data()["Designs"]], ["own-P"])
        self.assertTrue(self.Send(Send, library=other)[1])
        self.Same(other, designs=2, masks=2)
        self.assertTrue(self.Send()[1])
        self.Same(designs=2, masks=2)

    def test_what_a_copy_is(self):
        other = self.Pc()
        m = self.Make(library=other)
        self.Send(Send, library=other)
        self.assertTrue(self.Server.Do("add", id=m["Id"], slot="B2")["ok"])
        ui = self.Ui()
        self.Pi().Start(ui)
        self.assertIn("1 design and 1 mask", ui.Text())
        d, m, there = self.Library.Designs()[0], self.Library.Masks()[0], self.Server.Data()
        self.assertEqual((d["Dxf"], d["Preview"], m["Step"], m["FrameFile"]), (None,) * 4)
        self.assertNotIn("NotUsable", m)
        self.assertEqual((m["State"], m["Place"], m["Slot"]), tuple(there["Masks"][0][k] for k in ("State", "Place", "Slot")))
        self.assertEqual((d["SentToPi"], m["SentToPi"]), (there["Designs"][0]["SentToPi"], there["Masks"][0]["SentToPi"]))
        before = self.Files(self.Library.Folder)
        ui = self.Ui()
        self.Pi().Start(ui)
        self.assertEqual((ui.Said, self.Files(self.Library.Folder)), ([], before))
        self.assertFalse(self.Pi().Lacks() and self.Send()[1] is False)

    def test_another_first_revision_came_during_the_question(self):
        """The Pi was exchanged and has another PC's demo-P r1. Our r2 must not become the second revision of that one."""
        test = self
        self.Make()
        self.Send(Send)
        self.Make(revision=2)

        class Slow(Script):
            def _Next(self, key, question):
                test.Server.Exchange()
                other = test.Pc()
                test.Make(library=other, k=60)
                P.PiLibrary(test.Server.Address, other).Send(Script(Send))
                return super()._Next(key, question)
        with unittest.mock.patch.object(self, "Ui", Slow):
            ui, done = self.Send(Send)
        self.assertFalse(done)
        self.assertIn("the revision before it is not on the Pi any more", ui.Text("warn"))
        self.assertIn("cannot stand side by side", ui.Text("warn"))
        self.assertEqual((len(self.Server.Data()["Designs"]), len(self.Server.Data()["Masks"])), (1, 1))

    def test_the_place_of_a_retired_mask(self):
        m = self.Make()
        self.Send(Send)
        self.Server.Do("add", id=m["Id"], slot="B3")
        self.Pi().Start(self.Ui())
        self.Library.Save([], [], [(m["Id"], "retired", "worn")])
        self.Server.Do("retired", id=m["Id"])
        self.Server.Do("remove", id=m["Id"])
        self.Pi().Start(self.Ui())
        here, there = self.Library.Masks()[0], self.Server.Data()["Masks"][0]
        self.assertNotEqual(there["Slot"], "B3")
        self.assertEqual([here[k] for k in ("State", "Place", "Slot")], ["retired", there["Place"], there["Slot"]])

    def test_the_same_change_number_after_a_restore(self):
        self.Make()
        pi = self.Pi()
        self.Send(Send, pi=pi)
        self.Server.Exchange()
        other = self.Pc()
        self.Make("other-N", library=other)
        self.Send(Send, library=other)
        self.assertEqual(self.Server.Data()["Change"], pi.Change)
        self.assertTrue(pi._Look(self.Ui()))
        self.assertTrue(pi.Lacks())

    def test_places_and_states_come_from_the_pi(self):
        a, b, c = self.Make(), self.Make(), self.Make()
        self.Send(Send)
        self.Server.Do("add", id=a["Id"], slot="B3")
        self.Server.Do("retired", id=b["Id"])
        self.Library.Save([], [], [(c["Id"], "void", "bad print")])
        ui = self.Ui()
        self.Pi().Start(ui)
        self.assertEqual([(m["State"], m["Place"], m["Slot"]) for m in self.Library.Masks()],
                         [(self.Server.Data()["Masks"][0]["State"], "library", "B3"), ("retired", None, None), ("void", None, None)])
        for _ in range(2):                                             # at every start, until a person has marked it there
            ui = self.Ui()
            self.Pi().Start(ui)
            self.assertIn("Mask %s is void on this PC, but not on the Pi" % c["Id"], ui.Text("warn"))
        self.assertNotEqual(self.Server.Data()["Masks"][2]["State"], "void")
        self.Server.Do("retired", id=c["Id"])
        ui = self.Ui()
        self.Pi().Start(ui)
        self.assertEqual((ui.Text("warn"), self.Library.Masks()[2]["State"]), ("", "void"))


class TwoPcs(PiCase):
    """The same name, number or ID on this PC and on the Pi."""

    def setUp(self):
        super().setUp()
        self.P, self.N = (self.Draw("%s.dxf" % s, [W.Paddle(0.0, -10.0, 9.0, 20.0, 2.5, k)]) for s, k in (("P", -1), ("N", 1)))

    def Theirs(self, name="demo-P", **k):
        other = self.Pc()
        m = self.Make(name, library=other, k=50, **k)
        self.assertTrue(self.Send(Send, library=other)[1])
        return m

    def Set(self, *answers, name="demo", ids=2, pi=None):
        ui, pi = self.Ui(*answers, *([("confirm", "yes")] + self.Ids(ids) if ids else [])), pi or self.Pi()
        pi.Start(ui)
        made = M.Generate(ui, self.Library, self.Frame, [self.P], [self.N], name, pi)
        self.assertEqual(ui.Answers, [])
        return ui, made

    def test_the_pi_has_the_name(self):
        """The Pi's design is known before the first question, so it is an ordinary new revision."""
        self.Theirs()
        self.Set(("samename", "revision"))
        self.assertEqual([(d["Design"], d["Revision"], d["Number"]) for d in self.Library.Designs()], [("demo-P", 1, 1), ("demo-P", 2, 1), ("demo-N", 1, 2)])
        self.assertTrue(self.Send(("send", "all"))[1])

    def test_the_pi_has_the_same_drawing(self):
        self.Set()
        self.Send(("send", "all"))
        self.Library = self.Pc("pc3")
        ui, pi = self.Ui(("othername", "cancel")), self.Pi()
        pi.Start(ui)
        with self.assertRaises(M.Cancelled):
            M.Generate(ui, self.Library, self.Frame, [self.P], [self.N], "another", pi)
        self.assertIn("already in the library as demo-P r1", ui.Asked[0][1])

    def test_a_clash_after_an_offline_build(self):
        """Both PCs made demo-P while the Pi was away. Both records are shown, neither is changed, and the name is not used again."""
        mine = self.Make(k=1)
        theirs = self.Theirs(n=90)
        before = self.Files(self.Library.Folder), self.Files(self.Server.Folder)
        ui, done = self.Send()
        self.assertFalse(done)
        os.remove(os.path.join(self.Library.Folder, P.HeldName))       # the only new thing: the name is held back, also without the Pi
        self.assertEqual((self.Files(self.Library.Folder), self.Files(self.Server.Folder)), before)
        self.assertEqual(ui.Text("warn").count("demo-P r1, number 1"), 2)
        self.assertEqual(ui.Text("warn").count("Nothing was changed"), 1)
        ui, made = self.Set(("name", "demo"), ("name", "demo2"))
        self.assertIn("do not agree about", ui.Asked[0][1])
        self.assertEqual([(m["Design"], m["Revision"]) for m in made], [("demo2-P", 1), ("demo2-N", 1)])
        self.assertEqual([self.Library.Design(d, 1)["Number"] for d in ("demo2-P", "demo2-N")], [2, 3])
        self.assertTrue(theirs["Id"] != mine["Id"])
        ui, done = self.Send(("send", "all"))
        self.assertFalse(done)
        self.assertEqual(sorted(d["Design"] for d in self.Server.Data()["Designs"]), ["demo-P", "demo2-N", "demo2-P"])

    def test_a_known_clash_when_the_pi_is_away(self):
        """What the Pi holds is kept, so the next run without the Pi does not give it out again."""
        self.Make(k=1)
        self.Theirs(n=90)
        self.Pi().Start(self.Ui())
        self.Server.Stop()
        ui, made = self.Set(("name", "demo"), ("name", "demo2"))
        self.assertIn("does not answer", ui.Text("warn"))
        self.assertEqual([m["Design"] for m in made], ["demo2-P", "demo2-N"])
        pi = self.Pi()
        self.assertEqual((pi.Names, pi.Numbers, pi.Ids), ({"demo-p"}, {1}, {MaskId("20260106", 90)}))
        self.assertTrue(pi.Clash(self.Library.Design("demo-P", 1)))
        self.assertFalse(pi.Clash(dict(self.Library.Design("demo-P", 1), SentToPi="2026-01-01T00:00:00Z")))
        self.assertEqual(P.PiLibrary("", self.Library).Names, set())   # without an address there is no Pi
        with open(os.path.join(self.Library.Folder, P.HeldName), "w") as f:
            f.write("{")
        self.assertEqual(self.Pi().Names, set())
        with unittest.mock.patch.object(P.os, "replace", side_effect=PermissionError("read only")):
            P.SaveHeld(self.Library, {"x-p"}, set(), set())            # no reason to stop a set

    def test_a_replaced_mask_with_a_double_id(self):
        """The remedy of the guide: the print is marked as failed, and the design gets a mask with a new ID."""
        mine = self.Make("mine-P", k=1, n=5, number=20)
        self.Theirs("theirs-P", n=5)
        ui, done = self.Send(Send)
        self.assertFalse(done)
        self.assertIn("Two different masks have the ID", ui.Text("warn"))
        self.Library.Save([], [], [(mine["Id"], "void", "double ID")])
        self.Make("mine-P", n=6)
        ui, done = self.Send(Send)
        self.assertTrue(done)
        self.assertNotIn("Two different", ui.Text())
        self.assertIn("has everything", self.Send()[0].Text())

    def test_names(self):
        """A name that the Pi would refuse, and a set with several P."""
        pi, p, n = self.Pi(), M.Stencil("x", "P"), M.Stencil("y", "N")
        self.assertEqual(M.FreeName(pi, [p, n])("a" * 22)[1], "")
        self.assertIn("up to 22", M.FreeName(pi, [p, n])("a" * 23)[1])
        self.assertIn("up to 20", M.FreeName(pi, [p, p, n])("a" * 21)[1])
        self.assertEqual(M.FreeName(pi, [p, p, n])("a" * 20)[1], "")
        named = M.Stencil("z", "P")
        named.Design = "demo-P1"
        pi.Names = {"demo-p"}
        self.assertEqual(M.FreeName(pi, [named, p, n])("demo")[1], "")  # it will be demo-P2
        self.assertIn("demo-P cannot be used", M.FreeName(pi, [p, n])("demo")[1])

    def test_a_clash_of_numbers(self):
        self.Make("mine-P", k=1)                                       # number 1 here and on the Pi
        self.Theirs("theirs-P", n=90)
        ui, made = self.Set()
        self.assertIn("theirs-P r1 on the Pi and mine-P r1 on this PC", ui.Text("warn"))
        self.assertEqual(self.Library.Design("demo-P", 1)["Number"], 2)
        for name in ("theirs", "mine"):                                # neither name gets another design
            ui = self.Ui(("name", "cancel me"))
            pi = self.Pi()
            pi.Start(ui)
            self.assertIn("do not agree about", M.FreeName(pi, [M.Stencil("x", "P")])(name)[1])
        self.assertEqual(M.FreeName(pi, [M.Stencil("x", "N")])("mine")[1], "")

    def test_two_designs_with_one_record_in_the_way(self):
        """The Pi's a-N is in the way of a-N here by its name, and of demo-N by its number. No new mask may carry that number."""
        self.Make("a-N", k=1), self.Make("demo-N", k=2)                # numbers 1 and 2
        other = self.Pc()
        self.Make("x-P", library=other, k=50, n=90), self.Make("a-N", library=other, k=51, n=91)
        self.Send(Send, library=other)
        ui, pi = self.Ui(), self.Pi()
        pi.Start(ui)
        self.assertEqual(pi.Names, {"a-n", "demo-n", "x-p"})
        self.assertTrue(pi.Clash(self.Library.Design("demo-N", 1)))
        self.assertIn("a-N r1 on the Pi and demo-N r1 on this PC", ui.Text("warn"))
        self.assertIn("do not agree about", M.FreeName(pi, [M.Stencil("x", "N")])("demo")[1])

    def test_numbers_that_could_not_be_copied_are_skipped(self):
        self.Make("mine-P", k=1, number=3)
        other = self.Pc()
        for k in range(1, 8):
            self.Make("t%d-P" % k, library=other, k=50 + k, number=k)
        self.Send(Send, library=other)
        self.Set()
        self.assertEqual([self.Library.Design(d, 1)["Number"] for d in ("demo-P", "demo-N")], [8, 9])

    def test_ids(self):
        self.Make("mine-P", k=1, n=5)
        self.Theirs("theirs-P", n=5, number=9)
        self.Theirs("mine-N", n=77, number=10)
        ui = self.Ui(("confirm", "yes"), ("id", MaskId("20260106", 77)), ("id", MaskId("20260106", 5)), ("id", MaskId("20260106", 6)),
                     ("id", MaskId("20260106", 7)))
        pi = self.Pi()
        pi.Start(ui)
        self.assertIn("Two different masks have the ID", ui.Text("warn"))
        M.Generate(ui, self.Library, self.Frame, [self.P], [self.N], "demo", pi)
        self.assertEqual([a for a, _ in ui.Asked if a == "id"], ["id"] * 4)
        ui, done = self.Send(("send", "all"))
        self.assertFalse(done)

    def test_an_id_of_a_mask_that_could_not_be_copied(self):
        self.Make("demo-P", k=1)
        self.Theirs(n=88)
        pi = self.Pi()
        pi.Start(self.Ui())
        self.assertEqual(pi.Ids, {MaskId("20260106", 88)})
        self.assertIsNone(self.Library.Mask(MaskId("20260106", 88)))

    def test_the_same_drawing_in_a_record_that_could_not_be_copied(self):
        other = self.Pc()
        self.Make("demo-P", k=1)
        ui = self.Ui(("confirm", "yes"), *self.Ids(2))
        M.Generate(ui, other, self.Frame, [self.P], [self.N], "demo")
        self.Send(("send", "all"), library=other)
        ui, pi = self.Ui(("existing", "reuse"), ("name", "demo2"), ("onpi", "cancel")), self.Pi()
        pi.Start(ui)
        with self.assertRaises(M.Cancelled):
            M.Generate(ui, self.Library, self.Frame, [self.P], [self.N], "demo", pi)
        self.assertIn("is on the Pi already, as demo-P r1", ui.Asked[-1][1])

    def test_a_design_that_comes_during_the_questions(self):
        """The number is engraved in the mask, so the tool looks again right before it builds."""
        test, came = self, []

        class Slow(Script):
            def _Next(self, key, question):
                if key == "confirm" and not came:
                    came.append(1)
                    test.Theirs("theirs-P")
                return super()._Next(key, question)
        ui, pi = Slow(("confirm", "yes"), ("confirm", "yes"), *self.Ids(2)), self.Pi()
        pi.Start(ui)
        M.Generate(ui, self.Library, self.Frame, [self.P], [self.N], "demo", pi)
        self.assertEqual(ui.Answers, [])
        self.assertEqual([k for k, _ in ui.Asked if k != "center"], ["confirm", "confirm", "id", "id"])
        self.assertEqual([self.Library.Design(d, 1)["Number"] for d in ("demo-P", "demo-N")], [2, 3])
        self.assertEqual(len(self.Built), 2)
        self.assertTrue(self.Send(("send", "all"))[1])

    def test_the_pi_goes_away_during_the_questions(self):
        test = self

        class Slow(Script):
            def _Next(self, key, question):
                if key == "confirm":
                    test.Server.Stop()
                return super()._Next(key, question)
        ui, pi = Slow(("confirm", "yes"), *self.Ids(2)), self.Pi()
        self.assertTrue(pi.Start(ui))
        self.assertEqual(ui.Text("warn").count("clash"), 0)
        self.assertEqual(len(M.Generate(ui, self.Library, self.Frame, [self.P], [self.N], "demo", pi)), 2)
        self.assertEqual(ui.Text("warn").count("may clash with one there later"), 1)

    def test_a_design_made_by_hand_on_the_pi(self):
        self.assertTrue(self.Server.Do("new_mask", id=MaskId("20260107", 1), design="demo-P", revision=1, polarity="P", frame_name="f",
                                       frame_version="1")["ok"])
        ui, made = self.Set(("samename", "revision"))
        d = self.Library.Design("demo-P", 1)
        self.assertEqual((d["Outlines"], d["Shift"], d["SentToPi"]), (None, None, None))
        self.assertTrue(self.Send(("send", "all"))[1])
        self.Same(designs=3, masks=3)

    def test_a_record_that_makes_no_sense(self):
        """Nothing from the Pi can leave the library folder or stop the tool."""
        self.Theirs()
        real = self.Server.Service.State

        for bad in (dict(Design="../../x-P"), dict(Outlines=[[[0, 0, 0]]]), dict(Outlines="no"), dict(Outlines=[["a"]]), dict(Shift=None),
                    dict(MadeWith=[1]), dict(Polarity="X"), dict(Design="demo"), dict(Marks=[[[10 ** 400, 0, 0], [1, 1, 0]]]),
                    dict(Outlines=[[[0, 0, 0], [1e9, 0, 0], [0, 1e9, 0]]])):
            with self.subTest(bad):
                def State(full=False):
                    s = real(full)
                    s["Designs"] = [dict(s["Designs"][0], **bad)]
                    return s
                self.Server.Service.State = State
                ui, pi = self.Ui(), self.Pi()
                self.assertTrue(pi.Start(ui))
                self.assertIn("this PC cannot copy it", ui.Text("warn"))
                self.assertEqual((self.Library.Designs(), pi.Numbers), ([], {1}))
        for bad in (dict(Designs=None), dict(Designs=[{}]), dict(Masks=[1]), dict(Change="1")):
            with self.subTest(bad):
                self.Server.Service.State = lambda full=False: dict(real(full), **bad)
                ui = self.Ui()
                self.assertFalse(self.Pi().Start(ui))
                self.assertIn("one of them needs an update", ui.Text("warn"))
        mine = self.Make("mine-P")
        for field, entry in (("Designs", mine["EntryId"]), ("Masks", real()["Designs"][0]["EntryId"])):
            with self.subTest(field):
                self.Server.Service.State = lambda full=False: dict(real(full), **{field: [dict(r, EntryId=entry) for r in real(full)[field]]})
                ui = self.Ui()
                self.assertFalse(self.Pi().Start(ui))
                self.assertIn("same entry number", ui.Text("warn"))
        self.Server.Service.State = real
        for fault in (KeyError("x"), StopIteration(), OverflowError("y"), L.LibraryError("z")):
            with self.subTest(fault), unittest.mock.patch.object(P.PiLibrary, "TakeOver", side_effect=fault):
                ui = self.Ui()
                self.assertFalse(self.Pi().Start(ui))
                self.assertIn("could not be taken over", ui.Text("warn"))


class Limits(PiCase):
    def test_as_the_pi_has_them(self):
        def Source(name, pattern):
            with open(os.path.join(Repo, "pi-panel", name), encoding="utf-8") as f:
                return re.search(pattern, f.read(), re.M).group(1)
        self.assertEqual(eval(Source("rmr_bridge.py", r"^LIBRARY_MAX_CHARS = ([0-9* ]+)")), pi_link.MaxMessage)
        self.assertEqual(int(Source("mask_service.py", r"^MaxRecord = (\d+)")), P.MaxRecord)
        self.assertEqual(int(Source("rmr_bridge.py", r"\"--ws-port\", type=int, default=(\d+)")), pi_link.DefaultPort)
        self.assertTrue(Source("rmr_bridge.py", r"(The library is busy[^\"]*)").endswith(P.BusyText))
        self.assertIn(P.BusyText, Source("../tools/mask_generator/mask_library.py", r"(Another program is writing[^\"]*)"))
        self.assertEqual(re.sub(r"\s", "", Source("mask_service.py", r"^LargeFields = (\([^)]*\))")).replace('"', "'"), str(P.LargeFields).replace(" ", ""))

    def test_too_large(self):
        self.Make("big-P"), self.Make("odd-P", Later="x" * P.MaxRecord), self.Make("nan-P", Later=float("nan")), self.Make("demo-P")
        big = self.Library.Design("big-P", 1)
        with open(self.Library.Path(big["Dxf"]), "wb") as f:
            f.write(b"x" * (pi_link.MaxMessage * 3 // 4))
        with open(self.Library.Path(big["Dxf"]), "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        self.Library.Change(lambda d: d["Designs"][0].update(DxfSha256=digest), [{"What": "test"}])
        ui, done = self.Send(Send)
        self.assertFalse(done)
        for text in ("big-P r1, any later revision of it and their masks are not sent: with its drawing it is larger", "odd-P r1, any", "nan-P r1, any"):
            self.assertIn(text, ui.Text("warn"))
        self.assertEqual(([d["Design"] for d in self.Server.Data()["Designs"]], len(self.Server.Data()["Masks"])), (["demo-P"], 1))

    def test_at_the_limit(self):
        """What the tool lets through, the Pi takes."""
        self.Make("a-P", Later="")
        r = {k: v for k, v in self.Library.Designs()[0].items() if k not in P.LargeFields}
        self.Library.Update("design", ("a-P", 1), {"Later": "x" * (P.MaxRecord - len(json.dumps(r)))}, "test")
        self.assertTrue(self.Send(Send)[1])

    def test_a_drawing_that_was_changed(self):
        self.Make()
        with open(self.Library.Path(self.Library.Designs()[0]["Dxf"]), "a") as f:
            f.write("more")
        ui, done = self.Send()
        self.assertFalse(done)
        self.assertIn("was changed after the masks were built", ui.Text("warn"))

    def test_trial_frames(self):
        real, trial = self.Make("demo-P"), self.Make("demo-P", trial=True)
        self.Make("only-P", trial=True)
        self.Make("later-P", trial=True), self.Make("later-P", 2)
        ui, done = self.Send(Send)
        self.assertEqual([v for v, _ in ui.Offered["send"]], ["send", "all", "no"])
        self.assertIn(trial["Id"], ui.Asked[0][1])
        self.assertNotIn(real["Id"], ui.Asked[0][1])
        there = self.Server.Data()
        self.assertEqual([P.Name(d) for d in there["Designs"]], ["demo-P r1", "later-P r1", "later-P r2"])       # r2 needs r1 there
        self.assertEqual([P.Name(m) for m in there["Masks"]], ["demo-P r1", "later-P r2"])
        ui, _ = self.Send(asked=False)                                 # at the start of the window that is no reason to ask
        self.assertIn("On a trial frame", ui.Text())
        self.assertTrue(self.Send(("send", "all"))[1])
        self.Same(designs=4, masks=5)

    def test_a_frame_file_that_is_missing(self):
        """The mask stays here, and the question names its design."""
        m = self.Make(trial=True)
        step = "masks/%s/%s_NOT_FOR_PRINT.step" % (m["Id"], m["Id"])
        self.Library.Update("mask", m["Id"], {"Step": step}, "a trial")
        os.remove(self.Library.Path(m["FrameFile"]))
        ui, done = self.Send(("send", "no"))
        self.assertFalse(done)
        self.assertIn("Mask %s is not sent: its frame file is missing" % m["Id"], ui.Text("warn"))
        self.assertIn("On a trial frame, which is not for the machine: demo-P r1.", ui.Asked[0][1])


class Address(PiCase):
    def test_parse(self):
        for text, want in (("panel", "panel:8765"), (" ws://panel:81/ ", "panel:81"), ("127.0.0.1", "127.0.0.1:8765"), ("[::1]:9", "[::1]:9")):
            self.assertEqual(pi_link.ParseAddress(text), (want, ""))
        for text in ("", "http://panel", "panel:0", "panel:99999", "a b", "panel\r\nX: y", "wss://panel", "panel/x", "::1"):
            self.assertEqual(pi_link.ParseAddress(text)[0], "", text)

    def Closed(self):
        with socket.create_server(("127.0.0.1", 0)) as s:
            return "127.0.0.1:%d" % s.getsockname()[1]

    def test_set_once(self):
        """Asked until a library answers, and saved only then."""
        self.Make()
        ui = self.Ui(("address", "http://x"), ("address", self.Closed()), ("address", self.Server.Address), Send)
        pi, done = M.SendToPi(ui, self.Library, M.OpenPi(ui, self.Library))
        self.assertTrue(done)
        self.assertEqual(ui.Text("refuse").count("The address was not saved"), 1)
        self.assertEqual(P.ReadAddress(self.Library), self.Server.Address)
        self.assertEqual(M.OpenPi(ui, self.Library).Address, self.Server.Address)
        self.assertEqual(M.OpenPi(ui, self.Library, "other").Address, "other:8765")
        with self.assertRaises(M.Refused):
            M.OpenPi(ui, self.Library, "http://x")

    def test_stop_at_the_address(self):
        ui = self.Ui()
        ui.AskText = lambda *_: (_ for _ in ()).throw(M.Cancelled())
        self.assertFalse(M.SendToPi(ui, self.Library, M.OpenPi(ui, self.Library))[1])
        self.assertEqual(P.ReadAddress(self.Library), "")

    def test_a_damaged_file(self):
        for text in ("{", "[]", '{"Address": 1}', '{"Address": "a b"}'):
            with open(os.path.join(self.Library.Folder, P.FileName), "w") as f:
                f.write(text)
            ui = self.Ui()
            self.assertEqual(M.OpenPi(ui, self.Library).Address, "")
            self.assertIn("damaged", ui.Text("warn"))

    def Fails(self, text, address=None):
        with self.assertRaisesRegex(pi_link.LinkError, text):
            P.PiLibrary(address or self.Server.Address, self.Library).Test()

    def test_no_library_there(self):
        self.Server.Greeting = dict(self.Server.Greeting, caps=["state"])
        self.Fails("without a mask library$")
        self.Server.Greeting["library_error"] = "The library has no settings file."
        self.Fails("without a mask library: The library has no settings")
        self.Make()
        ui, done = self.Send()
        self.assertFalse(done)
        self.assertEqual(self.Server.Texts, [])                        # nothing was sent at all

    def test_no_bridge_there(self):
        self.Fails("no bridge runs|no connection", self.Closed())
        self.Server.Greeting = None
        with unittest.mock.patch.object(pi_link, "GreetingSeconds", 0.5):
            self.Fails("does not greet")
            for answer in (b"HTTP/1.0 200 OK\r\n\r\n", b"start\n", b"", b"HTTP/1.1 101 x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           b"Sec-WebSocket-Accept: wrong\r\n\r\n"):
                with self.subTest(answer), socket.create_server(("127.0.0.1", 0)) as s:
                    def Serve():
                        c, _ = s.accept()
                        c.recv(4096)
                        c.sendall(answer)
                        c.close()
                    threading.Thread(target=Serve, daemon=True).start()
                    self.Fails("is not the machine's bridge", "127.0.0.1:%d" % s.getsockname()[1])

    def test_only_library_messages(self):
        """The bridge writes any other text to the machine as G-code."""
        for bad in ("G28", "{}", None, [], {}, {"op": "void"}, {"op": "add"}, {"_rmr": "state", "busy": True}):
            with self.subTest(bad), self.assertRaises(ValueError):
                pi_link.LibraryText(bad)
        self.assertEqual(json.loads(pi_link.LibraryText({"op": "get", "_rmr": "state"}))["_rmr"], "library")
        self.assertTrue(pi_link.LibraryText({"op": "get"}).startswith("{"))
        with pi_link.Link(self.Server.Address) as link, self.assertRaises(ValueError):
            link.Send("G28")
        with open(pi_link.__file__, encoding="utf-8") as f:
            source = f.read()
        self.assertEqual((source.count("sendall"), source.count("self._Frame(Text")), (1, 1))

    def test_without_an_address(self):
        """As before, but for one line at the end."""
        p, n = W.Write(os.path.join(self.Dir, "P.dxf"), W.Example(-1)), W.Write(os.path.join(self.Dir, "N.dxf"), W.Example(1))
        answers = iter(["1", MaskId("20260105", 1), MaskId("20260105", 2)])
        said = []
        with unittest.mock.patch("builtins.input", lambda *_: next(answers)), unittest.mock.patch("builtins.print", lambda *a, **k: said.append(a[0])):
            self.assertEqual(M.Main(["--console", "--library", self.Library.Folder, "--p", p, "--n", n, "--name", "demo"]), 0)
        self.assertEqual([s for s in said if re.search(r"\bPi\b", s)], said[-1:])
        self.assertIn("--send", said[-1])
        self.assertEqual(self.Server.Texts, [])

    def test_from_the_console(self):
        self.Make()
        answers = iter([self.Server.Address, "1"])
        said = []
        with unittest.mock.patch("builtins.input", lambda *_: next(answers)), unittest.mock.patch("builtins.print", lambda *a, **k: said.append(a[0])):
            self.assertEqual(M.Main(["--send", "--library", self.Library.Folder]), 0)
            self.assertEqual(M.Main(["--send", "--library", self.Library.Folder]), 0)
        self.Same(designs=1, masks=1)
        self.Server.Stop()
        with unittest.mock.patch("builtins.print"):
            self.assertEqual(M.Main(["--send", "--library", self.Library.Folder]), 1)

    def test_a_fault_while_sending_does_not_hide_the_masks(self):
        self.Make()
        ui = self.Ui()
        with unittest.mock.patch.object(P.PiLibrary, "Send", side_effect=KeyError("x")):
            self.assertFalse(M.SendToPi(ui, self.Library, self.Pi())[1])
        self.assertIn("is saved on this PC", ui.Text("refuse"))
        self.assertNotIn("No new mask was saved", ui.Text())


if __name__ == "__main__":
    unittest.main()
