# The DXF reader and the geometry under it (issue 565).

import math
import os
import shutil
import tempfile
import time
import unittest

import helpers                                             # first: it sets the import path
import numpy as np

import dxf_reader as R
import dxf_writer as W
import outline_geometry as G

E = W.Entity


class Case(unittest.TestCase):
    def setUp(self):
        self.Dir = tempfile.mkdtemp(prefix="rmr_mask_test_")
        self.addCleanup(shutil.rmtree, self.Dir, True)

    def Read(self, layers=None, **more):
        return R.ReadDxf(W.Write(os.path.join(self.Dir, "a.dxf"), layers or {}, **more))

    def Loops(self, drawing, layer="0"):
        loops, problems = G.Join(drawing.Layers[layer])
        self.assertEqual(problems, [])
        return loops

    def Refuses(self, text, **more):
        with self.assertRaisesRegex(R.DxfError, text):
            self.Read(**more)


class Reading(Case):
    def test_loose_lines_equal_polylines(self):
        shape = W.Paddle(1.0, 2.0, 9.0, 20.0, 2.5, -1)
        a = self.Loops(self.Read({"0": [shape]}))
        b = self.Loops(self.Read({"0": [shape]}, loose=True))
        for loops in (a, b):
            self.assertEqual(len(loops), 1)
            self.assertTrue(G.Same(G.Shape(loops), G.Shape([np.array(shape)])))
            self.assertGreater(G.Area(loops[0]), 0)

    def test_arc_saved_as_a_polyline_is_the_same(self):
        ring = [[10 * math.cos(a), 10 * math.sin(a), 0.0] for a in np.linspace(0, 2 * math.pi, 200, endpoint=False)]
        a, b = (G.Shape(self.Loops(self.Read({"0": [o]}))) for o in (ring, W.Circle(0, 0, 10)))
        self.assertTrue(G.Same(a, b))
        self.assertFalse(G.Same(b, G.Shape([np.array(W.Circle(0, 0, 10.2))])))

    def test_circle_full_ellipse_and_spline(self):
        circle = E("CIRCLE", "C", (10, 3.0), (20, 4.0), (40, 5.0))
        ellipse = E("ELLIPSE", "L", (10, 0.0), (20, 0.0), (11, 0.0), (21, 8.0), (40, 0.5), (41, 0.0), (42, 2 * math.pi))
        # a circle of radius 6 as a rational spline of degree 2
        k = math.sqrt(0.5)
        pts = [(6, 0, 1), (6, 6, k), (0, 6, 1), (-6, 6, k), (-6, 0, 1), (-6, -6, k), (0, -6, 1), (6, -6, k), (6, 0, 1)]
        spline = E("SPLINE", "S", (70, 13), (71, 2), (72, 12), (73, 9), *[(40, float(v)) for v in (0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 4)],
                   *[(41, float(w)) for _, _, w in pts], *[q for x, y, _ in pts for q in ((10, float(x)), (20, float(y)), (30, 0.0))])
        d = self.Read(extra=circle + ellipse + spline)
        for layer, area in (("C", 25), ("L", 32), ("S", 36)):
            self.assertAlmostEqual(abs(G.Area(self.Loops(d, layer)[0])), area * math.pi, delta=0.05)

    def test_back_side_is_mirrored_in_x(self):
        o = W.Paddle(5.0, 2.0, 6.0, 12.0, 1.5, 1)
        text = W.Polyline("0", o) + "210\n0.0\n220\n0.0\n230\n-1.0\n"
        got = G.Shape(self.Loops(self.Read(extra=text)))
        self.assertTrue(G.Same(got, G.Shape(G.Moved([np.array(o)], G.Motion(0, True)))))
        self.assertFalse(G.Same(got, G.Shape([np.array(o)])))

    def test_block_turned_scaled_and_repeated(self):
        block = E("BLOCK", "0", (2, "PAD"), (10, 1.0), (20, 0.0)) + W.Polyline("0", W.Box(1, 0, 3, 1)) + E("ENDBLK", "0")
        insert = E("INSERT", "CUT", (2, "PAD"), (10, 10.0), (20, 5.0), (41, 2.0), (42, 2.0), (50, 90.0), (70, 2), (44, 20.0))
        d = self.Read(blocks=block, extra=insert)
        loops = self.Loops(d, "CUT")                       # layer 0 in a block takes the layer of the insert
        wanted = [W.Box(8, 5, 10, 9), W.Box(8, 25, 10, 29)]           # columns run along the turned x
        self.assertTrue(G.Same(G.Shape(loops), G.Shape([np.array(o) for o in wanted])))

    def test_units_hidden_layers_and_notes(self):
        table = "".join("  0\nLAYER\n  2\n%s\n 70\n%d\n 62\n%d\n" % q for q in (("ON", 0, 7), ("OFF", 0, -7), ("ICE", 1, 7)))
        d = self.Read({"ON": [W.Box(0, 0, 1, 1)], "OFF": [W.Box(2, 0, 3, 1)], "ICE": [W.Box(4, 0, 5, 1)]}, units=1, tables=table,
                      extra=E("TEXT", "ON", (10, 0.0), (20, 0.0), (1, "hello")))
        self.assertEqual((d.UnitCode, d.Hidden, d.Skipped), (1, {"OFF", "ICE"}, {"TEXT": 1}))
        self.assertEqual(self.Read({"0": [W.Box(0, 0, 1, 1)]}, units=None).UnitCode, 0)

    def test_what_is_on_a_layer_that_is_not_cut_does_not_matter(self):
        arrow = W.Entity("SOLID", "NOTES", (10, 1.0), (20, 1.0))
        high = W.Entity("LINE", "NOTES", (10, 0.0), (20, 0.0), (30, 5.0), (11, 9.0), (21, 0.0), (31, 5.0))
        path = os.path.join(self.Dir, "a.dxf")
        W.Write(path, {"OPENINGS": [W.Box(0, 0, 9, 9)]}, extra=arrow + high)
        d = R.ReadDxf(path, lambda layer: layer == "NOTES")
        self.assertEqual((len(d.Layers["OPENINGS"]), d.Skipped["SOLID"]), (4, 1))
        with self.assertRaisesRegex(R.DxfError, "SOLID"):
            R.ReadDxf(path)
        W.Write(path, {"OPENINGS": [W.Box(0, 0, 9, 9)]}, extra=W.Entity("LINE", "OPENINGS", (60, 1), (10, 0.0), (20, 0.0), (11, 9.0), (21, 0.0)))
        with self.assertRaisesRegex(R.DxfError, "hidden LINE"):
            R.ReadDxf(path)

    def test_refused_by_name(self):
        self.Refuses("3DFACE", extra=E("3DFACE", "0", (10, 0.0)))
        self.Refuses("not flat", extra=E("LINE", "0", (10, 0.0), (20, 0.0), (30, 0.0), (11, 1.0), (21, 0.0), (31, 2.0)))
        self.Refuses("bad number", extra=E("CIRCLE", "0", (10, "nan"), (20, 0.0), (40, 1.0)))
        self.Refuses("tilted", extra=E("CIRCLE", "0", (10, 0.0), (20, 0.0), (40, 1.0), (210, 1.0), (220, 0.0), (230, 0.0)))
        self.Refuses("no lines", extra=E("TEXT", "0", (1, "x")))

    def test_broken_files(self):
        path = W.Write(os.path.join(self.Dir, "b.dxf"), {"0": [W.Box(0, 0, 9, 9)]})
        with open(path, "rb") as f:
            whole = f.read()
        for raw in (b"", b"hello", b"AutoCAD Binary DXF\r\n\x1a\x00", whole[:len(whole) // 2], whole.replace(b"  0\nEOF\n", b"")):
            with open(path, "wb") as f:
                f.write(raw)
            with self.subTest(raw=raw[:20]), self.assertRaises(R.DxfError):
                R.ReadDxf(path)
        with open(path, "wb") as f:
            f.write(whole.replace(b"\n", b"\r\n"))
        self.assertEqual(len(R.ReadDxf(path).AllSegments()), 4)


class Joining(Case):
    def test_open_and_branching_outlines(self):
        box = [(0, 0, 5, 0, 0.0), (5, 0, 5, 5, 0.0), (5, 5, 0, 5, 0.0)]
        problems = G.Join(box)[1]                                       # one missing line is one problem, with both its ends
        self.assertEqual(len(problems), 1)
        self.assertEqual("%s at x %.2f, y %.2f" % problems[0],
                         "a line is missing or too short: one open end at x 0.00, y 0.00 and the other at x 0.00, y 5.00")
        two = G.Join(box + [(20 + a, b, 20 + c, d, e) for a, b, c, d, e in box])[1]
        self.assertEqual(sorted(x for _, x, _ in two), [0.0, 20.0])
        closed = box + [(0, 5, 0, 0, 0.0)]
        self.assertEqual(G.Join(closed)[1], [])
        self.assertTrue(G.Join(closed + [(0, 0, -3, -3, 0.0)])[1])
        self.assertTrue(G.Join(closed + closed[:1])[1])                 # the same line twice

    def test_small_gap_is_closed(self):
        self.assertEqual(G.Join([(0, 0, 5, 0, 0.0), (5, 0.004, 5, 5, 0.0), (5, 5, 0, 0.004, 0.0)])[1], [])
        self.assertTrue(G.Join([(0, 0, 5, 0, 0.0), (5, 0.1, 5, 5, 0.0), (5, 5, 0, 0, 0.0)])[1])


    def test_curves_of_very_short_lines(self):
        """A closed outline stays closed, however short its lines are, and keeps its shape."""
        for r, n in ((0.5, 90), (0.3, 48), (0.1, 16)):
            with self.subTest(r=r, n=n):
                a = np.linspace(0, math.pi / 2, n + 1)
                c = [(r * math.cos(t), r * math.sin(t)) for t in a] + [(-3, r), (-3, -3), (r, -3)]
                loops, problems = G.Join([p + q + (0.0,) for p, q in zip(c, c[1:] + c[:1])])
                self.assertEqual((len(loops), problems), (1, []))
                self.assertLess(G.Deviation(np.array(c, float), G.Flatten(loops[0])), 0.01)
                self.assertAlmostEqual(abs(G.Area(loops[0])), abs(G.SignedArea(np.array(c, float))), delta=0.01)
        dot = [(0.5 * math.cos(t), 0.5 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 361)[:-1]]
        loops, problems = G.Join([p + q + (0.0,) for p, q in zip(dot, dot[1:] + dot[:1])])
        self.assertEqual((len(loops), problems), (1, []))
        self.assertAlmostEqual(abs(G.Area(loops[0])), math.pi / 4, places=1)


class Motions(unittest.TestCase):
    def test_symmetric_stencil_has_both(self):
        o = [np.array(W.Box(-10, -11, 10, 11), float)]
        plain, mirrored = G.FindMotions(G.Shape(o), G.Shape(G.Moved(o, G.Motion(0, True, 4, 0))))
        self.assertTrue(plain.OnlyMoves() and mirrored.Mirror)

    def test_many_openings(self):
        o = [np.array(W.Circle(4.0 * i - 24, 4.0 * j - 24 + 0.3 * (i == j), 1.0)) for i in range(12) for j in range(12)]
        start = time.time()
        for m in (G.Motion(20, False, 1, 0), G.Motion(-70, True, 0, 2)):
            found = G.FindMotion(G.Shape(o), G.Shape(G.Moved(o, m)))
            self.assertTrue(found and G.Off(G.Shape(G.Moved(o, found)), G.Shape(G.Moved(o, m))) is not None)
        self.assertEqual(G.FindMotions(G.Shape(o), G.Shape([np.array(W.Circle(q[0][0] * 1.03 + 1.03, q[0][1] * 1.03, 1.0)) for q in o])), (None, None))
        self.assertLess(time.time() - start, 20)

    def test_found_again(self):
        o = [np.array(q, float) for q in (W.Paddle(0, -10, 9, 20, 2.5, 1), W.Paddle(3, 11, 6, 15, 1.5, 1))]
        for m in (G.Motion(0, False, 4, -3), G.Motion(37.3, False, 1, 2), G.Motion(12, True, 0, 5), G.Motion(180), G.Motion(0, True)):
            with self.subTest(m=m.Text()):
                found = G.FindMotion(G.Shape(o), G.Shape(G.Moved(o, m)))
                self.assertTrue(found and found.Near(m), found and found.Text())
                self.assertEqual(found.Mirror, m.Mirror)
        self.assertIsNone(G.FindMotion(G.Shape(o), G.Shape(o[:1])))
        self.assertIsNone(G.FindMotion(G.Shape(o), G.Shape([o[0], np.array(W.Paddle(3, 11, 6, 15.3, 1.5, 1))])))

    def test_enclosing_circle(self):
        x, y, r = G.EnclosingCircle(np.array([[0, 0], [10, 0], [5, 1], [5, -5]], float))[:3]
        self.assertAlmostEqual(math.hypot(x - 5, y), 0, places=6)
        self.assertAlmostEqual(r, 5, places=6)


if __name__ == "__main__":
    unittest.main()
