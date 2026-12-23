# Every row of issue 565's table "What the tool asks", and the rules around it, without FreeCAD:
#   python -m unittest test_flow       from this folder

import copy
import os
import unittest

from helpers import FlowCase, M, L, MaskId, Script, W
import outline_geometry as G


def Pads(side, r=9.0):
    return [W.Paddle(0.0, y, r, 22.0, 2.5, side) for y in (-12.0, 12.0)]


def Lone(side, r=9.0):
    """A shape without any symmetry, so a turned or mirrored copy cannot pass for the original."""
    return [W.Paddle(0.0, -10.0, r, 20.0, 2.5, side), W.Paddle(3.0, 11.0, 6.0, 15.0, 1.5, side)]


class Table(FlowCase):
    def setUp(self):
        super().setUp()
        self.P = self.Draw("a_P.dxf", Lone(-1), W.Marks)
        self.N = self.Draw("a_N.dxf", Lone(1), W.Marks)
        self.First = self.Go(self.P, self.N, ids=2)

    def Titles(self, records):
        return [(r["Design"], r["Revision"]) for r in records]

    def test_row1_no_similar_design_becomes_revision_1(self):
        self.assertEqual(self.Titles(self.First[1]), [("demo-P", 1), ("demo-N", 1)])
        self.assertEqual(self.Titles(self.Library.Designs()), [("demo-P", 1), ("demo-N", 1)])
        for m in self.First[1]:
            self.assertTrue(os.path.isfile(self.Library.Path(m["Step"])) and os.path.isfile(self.Library.Path(m["FrameFile"])))
            d = self.Library.Design(m["Design"], m["Revision"])
            for field in ("Dxf", "Preview"):
                self.assertTrue(os.path.isfile(self.Library.Path(d[field])))
            self.assertEqual((m["FrameName"], m["FrameVersion"]), (self.Frame["Name"], self.Frame["Version"]))
            self.assertTrue(m["ToolVersion"].startswith(M.Version))

    def test_row2_same_shapes_same_frame_reprint(self):
        ui, made = self.Go(self.P, self.N, ("existing", "reprint"), ("existing", "reprint"), ids=2)
        self.assertEqual(self.Titles(made), [("demo-P", 1), ("demo-N", 1)])
        self.assertEqual(len(self.Library.Designs()), 2)
        self.assertEqual(len({m["Id"] for m in self.Library.Masks()}), 4)
        self.assertIn("%s: designed" % self.First[1][0]["Id"], ui.Asked[0][1])      # says which mask is there and where

    def test_row2_same_shapes_cancel(self):
        self.Unchanged(M.Cancelled, self.P, self.N, ("existing", "cancel"))

    def test_row2_use_what_is_there(self):
        self.Go(self.P, self.N, ("existing", "reuse"), ("existing", "reuse"))
        self.assertEqual(len(self.Library.Masks()), 2)

    def test_row2_other_drawing_of_the_same_shapes(self):
        """Loose lines and arcs, other start points and order, P given in inches: still the same design."""
        p = self.Draw("other_P.dxf", [[[v / 25.4 for v in q[:2]] + q[2:] for q in o] for o in Lone(-1)],
                      [[[v / 25.4 for v in q[:2]] + q[2:] for q in o] for o in W.Marks], units=1, loose=True)
        n = self.Draw("other_N.dxf", [o[3:] + o[:3] for o in Lone(1)[::-1]], W.Marks, loose=True)
        self.Go(p, n, ("existing", "reuse"), ("existing", "reuse"))

    def test_row3_same_shapes_new_frame(self):
        for older, text in ((None, "Not known whether"), (dict(Fits=False, Why="tabs moved"), "Does NOT fit the machine any more: tabs moved"),
                            (dict(Fits=True), "Still fits the machine")):
            self.Frame = copy.deepcopy(self.Frame)
            old = "%s/1" % self.Frame["Name"]
            self.Frame["Version"] = "2"
            self.Frame["OlderVersions"] = {old: older} if older else {}
            script = Script(("existing", "cancel"))
            with self.assertRaises(M.Cancelled):
                M.Generate(script, self.Library, self.Frame, [self.P], [self.N], "demo")
            self.assertIn(text, script.Asked[0][1])
        _, made = self.Go(self.P, self.N, ("existing", "reprint"), ("existing", "reprint"), ids=2)
        self.assertEqual(self.Titles(made), [("demo-P", 1), ("demo-N", 1)])
        self.assertEqual({m["FrameVersion"] for m in made}, {"2"})
        self.assertEqual(len(self.Library.Designs()), 2)

    def test_row3_old_mask_that_does_not_fit_is_not_offered(self):
        self.Frame = dict(self.Frame, Version="2", OlderVersions={"%s/1" % self.Frame["Name"]: dict(Fits=False)})
        with self.assertRaisesRegex(AssertionError, "reuse is not offered"):
            self.Go(self.P, self.N, ("existing", "reuse"))

    def test_row4_same_name_other_shapes_new_revision(self):
        p, n = self.Draw("b_P.dxf", Lone(-1, 8.0), W.Marks), self.Draw("b_N.dxf", Lone(1, 8.0), W.Marks)
        _, made = self.Go(p, n, ("samename", "revision"), ("samename", "revision"), ids=2)
        self.assertEqual(self.Titles(made), [("demo-P", 2), ("demo-N", 2)])

    def test_row4_same_name_other_shapes_new_design(self):
        p, n = self.Draw("b_P.dxf", Lone(-1, 8.0), W.Marks), self.Draw("b_N.dxf", Lone(1, 8.0), W.Marks)
        _, made = self.Go(p, n, ("samename", "rename"), ("name", "second"), ids=2)
        self.assertEqual(self.Titles(made), [("second-P", 1), ("second-N", 1)])

    def test_row4_names_differ_only_in_case(self):
        p, n = self.Draw("b_P.dxf", Lone(-1, 8.0), W.Marks), self.Draw("b_N.dxf", Lone(1, 8.0), W.Marks)
        _, made = self.Go(p, n, ("samename", "revision"), ("samename", "revision"), ids=2, name="DEMO")
        self.assertEqual(self.Titles(made), [("demo-P", 2), ("demo-N", 2)])

    def test_row5_same_shapes_other_name(self):
        self.Unchanged(M.Cancelled, self.P, self.N, ("othername", "cancel"), name="second")
        ui, made = self.Go(self.P, self.N, ("othername", "use"), ("othername", "use"), ("existing", "reprint"), ("existing", "reuse"),
                           ids=1, name="second")
        self.assertEqual(self.Titles(made), [("demo-P", 1)])

    def test_row6_moved_turned_mirrored_warn_and_ask(self):
        for motion, text in ((G.Motion(0, False, 2, 1), "moved"), (G.Motion(30), "turned"), (G.Motion(180), "turned"),
                             (G.Motion(0, True), "mirrored"), (G.Motion(90, True, 1, 0), "mirrored")):
            p, n = self.Draw("m_P.dxf", Lone(-1), W.Marks, motion), self.Draw("m_N.dxf", Lone(1), W.Marks, motion)
            with self.subTest(motion=motion.Text()):
                ui, _ = self.Unchanged(M.Cancelled, p, n, ("moved", "cancel"))
                self.assertIn(text, ui.Asked[0][1])
                self.assertTrue(ui.Asked[0][1].startswith("WARNING"))
                # put back as a set, both are the designs that are there
                self.Go(p, n, ("moved", "set"), ("existing", "reuse"), ("existing", "reuse"))

    def test_row6_intended(self):
        turn = G.Motion(90)
        p, n = self.Draw("m_P.dxf", Lone(-1), W.Marks, turn), self.Draw("m_N.dxf", Lone(1), W.Marks, turn)
        _, made = self.Go(p, n, ("moved", "keep"), ("moved", "keep"), ids=2, name="turned")
        self.assertEqual(self.Titles(made), [("turned-P", 1), ("turned-N", 1)])

    def test_row6_only_one_drawing_moved(self):
        n = self.Draw("m_N.dxf", Lone(1), W.Marks, G.Motion(0, False, 1.5, 0))
        self.Go(self.P, n, ("moved", "one"), ("existing", "reuse"), ("existing", "reuse"))

    def test_row7_swapped_warns_and_asks(self):
        ui, _ = self.Unchanged(M.Cancelled, self.N, self.P, ("swapped", "cancel"))
        self.assertTrue(ui.Asked[0][1].startswith("WARNING"))
        self.Go(self.N, self.P, ("swapped", "swap"), ("existing", "reuse"), ("existing", "reuse"))

    def test_row7_intended(self):
        _, made = self.Go(self.N, self.P, ("swapped", "keep"), ("swapped", "keep"), ids=2, name="inverse")
        self.assertEqual(self.Titles(made), [("inverse-P", 1), ("inverse-N", 1)])

    def test_row8_only_n_changed(self):
        n = self.Draw("b_N.dxf", Lone(1, 8.5), W.Marks)
        ui, made = self.Go(self.P, n, ("existing", "reuse"), ("samename", "revision"), ids=1)
        self.assertEqual(self.Titles(made), [("demo-N", 2)])
        self.assertEqual(self.Library.Revisions("demo-P")[-1]["Revision"], 1)
        # the new N sits where the P mask that stays has its zero, or the two would not line up
        self.assertEqual(self.Library.Design("demo-N", 2)["Shift"], self.Library.Design("demo-P", 1)["Shift"])
        self.assertIn(["demo-P", 1], self.Library.Design("demo-N", 2)["MadeWith"])

    def test_row9_failed_print(self):
        for state, k in (("void", 0), ("retired", 1)):
            old = self.First[1][k]["Id"]
            answers = [("existing", "failed"), ("whatfailed", state), ("existing", "reuse")]
            if k:
                # P has its reprint now; ask for N
                answers = [("existing", "reuse"), ("existing", "failed"), ("whatfailed", state)]
            _, made = self.Go(self.P, self.N, *answers, ids=1)
            self.assertEqual(self.Library.Mask(old)["State"], state)
            self.assertNotEqual(made[0]["Id"], old)
            self.assertEqual(self.Titles(made), [(self.First[1][k]["Design"], 1)])

    def test_row9_which_of_several(self):
        self.Go(self.P, self.N, ("existing", "reprint"), ("existing", "reuse"), ids=1)
        old = self.First[1][0]["Id"]
        self.Go(self.P, self.N, ("existing", "failed"), ("whichmask", old), ("whatfailed", "void"), ("existing", "reuse"), ids=1)
        self.assertEqual(self.Library.Mask(old)["State"], "void")

    def test_void_is_kept_when_the_run_is_cancelled(self):
        self.Unchanged(M.Cancelled, self.P, self.N, ("existing", "failed"), ("whatfailed", "void"), ("existing", "reuse"),
                       ("confirm", "cancel"))
        self.assertEqual(self.Library.Mask(self.First[1][0]["Id"])["State"], "designed")


class Rules(FlowCase):
    def test_n_may_be_a_turned_p_without_a_warning(self):
        """Drawings are compared with the library, not with the rest of their own set."""
        p = self.Draw("P.dxf", Pads(-1))
        ui, _ = self.Go(p, self.Draw("N.dxf", Pads(-1), motion=G.Motion(180)), ids=2)
        self.assertEqual([k for k, _ in ui.Asked], ["confirm", "id", "id"])

    def test_nothing_is_asked_for_an_id_before_the_confirmation(self):
        p, n = self.Draw("P.dxf", Pads(-1)), self.Draw("N.dxf", Pads(1))
        self.Unchanged(M.Cancelled, p, n, ("confirm", "cancel"))
        self.assertEqual(self.Built, [])

    def test_ids_are_checked_and_never_used_twice(self):
        p, n = self.Draw("P.dxf", Pads(-1)), self.Draw("N.dxf", Pads(1))
        a, b = MaskId("20260105", 1), MaskId("20260105", 2)
        wrong = a[:-1] + str((int(a[-1]) + 1) % 10)
        ui = Script(("confirm", "yes"), ("id", "banana"), ("id", wrong), ("id", a), ("id", a), ("id", b))
        M.Generate(ui, self.Library, self.Frame, [p], [n], "demo")
        self.assertEqual([m["Id"] for m in self.Library.Masks()], [a, b])
        self.assertIn("already used", ui.Asked[-1][1])
        p2, n2 = self.Draw("P2.dxf", Pads(-1, 8)), self.Draw("N2.dxf", Pads(1, 8))
        ui = Script(("confirm", "yes"), ("id", a), ("id", MaskId("20260105", 3)), ("id", MaskId("20260105", 4)))
        M.Generate(ui, self.Library, self.Frame, [p2], [n2], "other")
        self.assertIn("already used", ui.Asked[2][1])

    def test_common_shift(self):
        move = G.Motion(0, False, 3.0, -2.0)
        p, n = self.Draw("P.dxf", Pads(-1), motion=move), self.Draw("N.dxf", Pads(1), motion=move)
        self.Go(p, n, ("center", "center"), ids=2)
        self.assertEqual([tuple(d["Shift"]) for d in self.Library.Designs()], [(-3.0, 2.0)] * 2)

    def test_not_centered_on_request(self):
        move = G.Motion(0, False, 3.0, -2.0)
        p, n = self.Draw("P.dxf", Pads(-1), motion=move), self.Draw("N.dxf", Pads(1), motion=move)
        self.Go(p, n, ("center", "asdrawn"), ids=2)
        self.assertEqual([tuple(d["Shift"]) for d in self.Library.Designs()], [(0.0, 0.0)] * 2)

    def test_centered_without_a_question_when_it_does_not_fit_as_drawn(self):
        move = G.Motion(0, False, 12.0, 0.0)
        ui = self.Go(self.Draw("P.dxf", Pads(-1), motion=move), self.Draw("N.dxf", Pads(1), motion=move), ids=2)[0]
        self.assertNotIn("center", [k for k, _ in ui.Asked])
        self.assertEqual([tuple(d["Shift"]) for d in self.Library.Designs()], [(-12.0, 0.0)] * 2)

    def test_numbers_and_marks(self):
        self.Go(self.Draw("P.dxf", Pads(-1)), self.Draw("N.dxf", Pads(1)), ids=2)
        self.Go(self.Draw("P2.dxf", Pads(-1, 8)), self.Draw("N2.dxf", Pads(1, 8)), ("samename", "revision"), ("samename", "rename"),
                ("name", "other"), ids=2)
        self.assertEqual([(s.Design, s.Polarity, M.MarkLines(s)) for _, _, _, s in self.Built], [
            ("demo-P", "P", ["1", "R1"]), ("demo-N", "N", ["2", "R1"]), ("demo-P", "P", ["1", "R2"]), ("other-N", "N", ["3", "R1"])])

    def test_a_mask_at_another_place_warns(self):
        """The P that stays was centered with a small N; a new N that needs another place cannot be paired with it."""
        p = self.Draw("P.dxf", [W.Circle(-10, 0, 8)])
        self.Go(p, self.Draw("N.dxf", [W.Circle(-10, 0, 6), W.Circle(-10, 12, 3)]), ("center", "center"), ids=2)
        wide = self.Draw("N2.dxf", [W.Circle(-10, 0, 6), W.Box(-9, 8, 28, 11)])
        self.Unchanged(M.Cancelled, p, wide, ("existing", "reuse"), ("samename", "revision"), ("recenter", "cancel"))
        ui, made = self.Go(p, wide, ("existing", "reuse"), ("samename", "revision"), ("recenter", "recenter"), ids=2)
        self.assertEqual([(m["Design"], m["Revision"]) for m in made], [("demo-P", 2), ("demo-N", 2)])
        a, b = self.Library.Design("demo-P", 2), self.Library.Design("demo-N", 2)
        self.assertEqual(a["Shift"], b["Shift"])
        # and the same pair again finds the two revisions that belong together
        self.Go(p, wide, ("existing", "reuse"), ("existing", "reuse"))
        # the first N again: its own P, at its own place
        self.Go(p, os.path.join(self.Dir, "N.dxf"), ("existing", "reuse"), ("existing", "reuse"))

    def test_design_without_a_drawing_is_not_compared(self):
        self.Library.Save([dict(Record=L.NewDesign("demo-P", 1, 1, "P", None, None, None, [], None, "by hand"), Files={})], [])
        _, made = self.Go(self.Draw("P.dxf", Pads(-1)), self.Draw("N.dxf", Pads(1)), ("samename", "revision"), ids=2)
        self.assertEqual([(m["Design"], m["Revision"]) for m in made], [("demo-P", 2), ("demo-N", 1)])

    def test_too_large_is_refused(self):
        big = [W.Box(-30, -30, 30, 30)]
        _, text = self.Unchanged(M.Refused, self.Draw("P.dxf", big), self.Draw("N.dxf", [W.Circle(0, 0, 5)]))
        self.assertIn("34.5", text)

    def test_wide_warns(self):
        ui, _ = self.Go(self.Draw("P.dxf", [W.Circle(0, 0, 34)]), self.Draw("N.dxf", [W.Circle(0, 0, 5)]), ids=2)
        self.assertIn("r 34.00", ui.Text("warn"))

    def test_several_stencils_of_one_polarity(self):
        p1, p2 = self.Draw("P1.dxf", Pads(-1)), self.Draw("P2.dxf", Pads(-1, 7))
        _, made = self.Go([p1, p2], self.Draw("N.dxf", Pads(1)), ids=3)
        self.assertEqual([m["Design"] for m in made], ["demo-P1", "demo-P2", "demo-N"])

    def test_same_file_or_same_stencil_twice(self):
        p, n = self.Draw("P.dxf", Pads(-1)), self.Draw("N.dxf", Pads(1))
        self.Unchanged(M.Refused, p, p)
        self.Unchanged(M.Refused, [p, self.Draw("P2.dxf", Pads(-1), loose=True)], n)

    def test_unknown_layer_is_asked(self):
        p = W.Write(os.path.join(self.Dir, "P.dxf"), {"OPENINGS": Pads(-1), "ODD": [W.Circle(0, 0, 1)]})
        ui, _ = self.Go(p, self.Draw("N.dxf", Pads(1)), ("layer", "ignore"), ids=2)
        self.assertEqual(len(self.Library.Design("demo-P", 1)["Outlines"]), 2)

    def test_unit_is_asked_when_missing_or_odd(self):
        n = self.Draw("N.dxf", Pads(1))
        self.Go(self.Draw("P.dxf", Pads(-1), units=None), n, ("units", "mm"), ids=2)
        small = [[[q[0] / 25.4, q[1] / 25.4, q[2]] for q in o] for o in Pads(-1)]
        ui, _ = self.Go(self.Draw("P.dxf", small, units=4), n, ("units", "inch"), ("existing", "reuse"), ("existing", "reuse"))
        self.assertIn("In inches", ui.Text("warn"))

    def test_devices_and_missing_overlap(self):
        ui, _ = self.Go(self.Draw("P.dxf", Pads(-1)), self.Draw("N.dxf", Pads(1)), ids=2)
        self.assertIn("2 devices:", ui.Text())
        self.assertNotIn("opening", ui.Text("warn"))                   # only the trial frame's warnings
        ui, _ = self.Go(self.Draw("P.dxf", Pads(-1)), self.Draw("N3.dxf", Pads(1)[:1]), ("existing", "reuse"), ("samename", "revision"), ids=1)
        self.assertIn("makes no device", ui.Text("warn"))

    def test_covered_contact_tab(self):
        p = W.Write(os.path.join(self.Dir, "P.dxf"), W.Example(-1))
        n = self.Draw("N.dxf", [W.Box(-23, -23, 10, 23)], W.Marks[1:])
        ui, _ = self.Go(p, n, ids=2)
        self.assertIn("contact tab of demo-P", ui.Text("warn"))

    def test_frame_without_a_record_is_refused(self):
        self.Frame = dict(self.Frame, Recorded=None)
        self.Unchanged(M.Refused, self.Draw("P.dxf", Pads(-1)), self.Draw("N.dxf", Pads(1)))

    def test_names(self):
        for text, name in (("fin 7", "fin-7"), ("fin_P", "fin"), ("fin-N2", "fin"), ("", ""), ("x" * 30, ""), ("pin", "pin"), ("CON", "CON"), ("P", "")):
            with self.subTest(text=text):
                self.assertEqual(M.CleanName(text)[0], name)


if __name__ == "__main__":
    unittest.main()
