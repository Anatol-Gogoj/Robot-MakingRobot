# The drawing checks of issue 565: units, clean outlines, reach, loose pieces, tongues, bridges, contacts.

import os
import shutil
import tempfile
import time
import unittest

import helpers                                             # first: it sets the import path
import numpy as np

import dxf_reader as R
import dxf_writer as W
import mask_picture
import outline_geometry as G
import stencil_checks as C


def Levels(outlines, **limits):
    found = C.CheckOutlines([G.Oriented(np.array(o, float)) for o in outlines], dict(C.Limits, **limits))
    return [(f.Level, f.Text) for f in found]


def Fork(neck, length):
    """A window with a tongue of the stencil reaching into it from below: neck wide, length long."""
    return [[-15, -12, 0], [-neck / 2, -12, 0], [-neck / 2, -12 + length, 0], [neck / 2, -12 + length, 0], [neck / 2, -12, 0],
            [15, -12, 0], [15, 12, 0], [-15, 12, 0]]


class Outlines(unittest.TestCase):
    def Only(self, outlines, level, text):
        found = Levels(outlines)
        self.assertEqual([l for l, _ in found], [level], found)
        self.assertIn(text, found[0][1])

    def test_clean(self):
        self.assertEqual(Levels([W.Box(-10, -10, 10, 10)]), [])
        self.assertEqual(Levels([W.Circle(-8, 0, 5), W.Circle(8, 0, 5)]), [])

    def test_crossing_touching_doubled(self):
        for name, o in (("figure eight", [[[0, 0, 0], [9, 9, 0], [9, 0, 0], [0, 9, 0]]]),
                        ("two cross", [W.Box(0, 0, 9, 9), W.Box(5, 5, 14, 14)]), ("doubled", [W.Box(0, 0, 9, 9)] * 2),
                        ("shared edge", [W.Box(0, 0, 9, 9), W.Box(9, 0, 18, 9)]),
                        ("arc over a line", [W.Box(0, 0, 9, 9), W.Circle(9, 4, 2)])):
            with self.subTest(name):
                found = Levels(o)
                self.assertTrue(found and all(l == "refuse" and "cross, touch" in t for l, t in found), found)

    def test_loose_piece(self):
        self.Only([W.Box(-10, -10, 10, 10), W.Circle(0, 0, 4)], "refuse", "loose piece")

    def test_narrow_opening(self):
        self.Only([W.Box(0, 0, 10, 0.3)], "refuse", "0.30 mm wide")
        self.Only([W.Box(0, 0, 10, 0.8)], "warn", "0.80 mm wide")
        dumbbell = [[-9, -4, 0], [-3, -4, 0], [-3, -0.15, 0], [3, -0.15, 0], [3, -4, 0], [9, -4, 0], [9, 4, 0], [3, 4, 0], [3, 0.15, 0],
                    [-3, 0.15, 0], [-3, 4, 0], [-9, 4, 0]]
        self.assertIn(("refuse", True), [(l, "0.30 mm wide" in t) for l, t in Levels([dumbbell])])

    def test_narrow_bridge(self):
        self.Only([W.Box(0, 0, 10, 5), W.Box(0, 5.6, 10, 11)], "refuse", "bridge")
        self.Only([W.Box(0, 0, 10, 5), W.Box(0, 6.5, 10, 11)], "warn", "bridge")
        self.assertEqual(Levels([W.Box(0, 0, 10, 5), W.Box(0, 8, 10, 13)]), [])

    def test_places_that_narrow_to_a_point(self):
        P = lambda *q: [[x, y, 0.0] for x, y in q]
        for name, o, what in (
                ("corner to corner", [W.Box(0, 0, 5, 5), W.Box(5.6, 5.6, 10, 10)], "bridge"),
                ("checkerboard", [W.Box(5.2 * i, 5.2 * j, 5.2 * i + 5, 5.2 * j + 5) for i in range(3) for j in range(3) if (i + j) % 2 == 0], "bridge"),
                ("two tips", [P((-5, -3), (-0.1, 0), (-5, 3)), P((5, -3), (5, 3), (0.1, 0))], "bridge"),
                ("a tip and an edge", [P((-5, -1), (-0.2, 0), (-5, 1)), W.Box(0, -5, 5, 5)], "bridge"),
                ("pinched", [P((-6, -5), (0, -0.1), (6, -5), (6, 5), (0, 0.1), (-6, 5))], "opening")):
            with self.subTest(name):
                self.assertIn(("refuse", True), [(l, what in t) for l, t in Levels(o)])
        for half in (2.6, 1.76):                             # one sharp corner is not a narrow opening
            self.assertNotIn("refuse", [l for l, _ in Levels([P((0, 0), (10, -half), (10, half))])])

    def test_slender_bridge_beside_a_narrower_short_one(self):
        o = [W.Box(-30, 0, 30, 5), W.Box(-30, 7.1, 30, 12), W.Box(-5, 14.05, 5, 20)]
        self.assertIn(("warn", True), [(l, "2.10 mm wide" in t) for l, t in Levels(o)])

    def test_many_openings_take_seconds(self):
        o = [np.array(W.Circle(3.6 * i, 3.6 * j, 1.0)) for i in range(12) for j in range(12)]
        start = time.time()
        C.CheckOutlines(o, C.Limits)
        self.assertLess(time.time() - start, 20)

    def test_tongue(self):
        self.assertEqual(Levels([Fork(8, 8)]), [])
        self.Only([Fork(5, 17)], "warn", "tongue")
        self.Only([Fork(2.5, 18)], "refuse", "tongue")


class Place(unittest.TestCase):
    def test_reach(self):
        for r, level in ((33.2, []), (33.4, ["warn"]), (34.4, ["warn"]), (34.6, ["refuse"]), (36.5, ["refuse", "refuse"])):
            got, found = C.CheckReach([np.array(W.Circle(0, 0, r))], C.Limits)
            self.assertAlmostEqual(got, r, places=3)
            self.assertEqual([f.Level for f in found], level, r)
        # the bulge of an arc counts, not only its ends
        self.assertAlmostEqual(C.CheckReach([np.array([[30, -10, 0.4], [30, 10, 0], [0, 0, 0]], float)], C.Limits)[0], 34.0, places=3)

    def test_limits_come_from_the_frame(self):
        self.assertEqual([f.Level for f in C.CheckReach([np.array(W.Circle(0, 0, 35))], dict(C.Limits, WarnR=35.5, RefuseR=36.0))[1]], [])

    def test_units(self):
        folder = tempfile.mkdtemp(prefix="rmr_mask_test_")
        self.addCleanup(shutil.rmtree, folder, True)
        for size, units, scale, odd in ((60, 4, 1.0, False), (2.4, 1, 25.4, False), (2.4, 4, 1.0, True), (60, 1, 25.4, True),
                                        (60, None, None, False), (60, 3, None, True), (6, 5, 10.0, False)):
            with self.subTest(size=size, units=units):
                d = R.ReadDxf(W.Write(os.path.join(folder, "a.dxf"), {"0": [W.Box(0, 0, size, size)]}, units=units))
                _, got, _, finding = C.Unit(d, C.Limits)
                self.assertEqual((got, finding is not None), (scale, odd))


class Pair(unittest.TestCase):
    def Check(self, p, n, contacts=None):
        A = lambda q: [np.array(o, float) for o in q]
        return C.CheckPair({"P": [("p", A(p))], "N": [("n", A(n))]}, {k: [("p", A(v))] for k, v in (contacts or {}).items()}, C.Limits)

    def test_overlap_area(self):
        devices, found = self.Check([W.Box(0, 0, 20, 10)], [W.Box(10, 0, 30, 10)])
        self.assertEqual(len(devices), 1)
        self.assertAlmostEqual(devices[0][3], 100.0, places=2)
        self.assertEqual(found, [])

    def test_no_overlap_and_no_contact(self):
        devices, found = self.Check([W.Box(0, 0, 9, 9)], [W.Box(20, 0, 29, 9)])
        self.assertEqual((devices, len(found)), ([], 2))
        devices, found = self.Check([W.Box(0, 0, 9, 9)], [W.Box(-5, -5, 15, 15)])
        self.assertEqual((len(devices), [f.Level for f in found]), (1, ["warn"]))
        self.assertIn("no free place", found[0].Text)

    def test_contact_zone(self):
        zone = {"P": [W.Box(0, 0, 4, 10)]}
        self.assertEqual(self.Check([W.Box(0, 0, 20, 10)], [W.Box(10, 0, 30, 10)], zone)[1], [])
        self.assertIn("covered", self.Check([W.Box(0, 0, 20, 10)], [W.Box(3, 0, 30, 10)], zone)[1][0].Text)
        self.assertIn("not all inside", self.Check([W.Box(1, 0, 20, 10)], [W.Box(10, 0, 30, 10)], zone)[1][0].Text)


class Picture(unittest.TestCase):
    def test_svg(self):
        import xml.etree.ElementTree as X
        o = [np.array(W.Paddle(0, 5, 9, 20, 2.5, 1))]
        scene = mask_picture.Scene({"P": [("a<b", o, [])], "N": [("n", o, o)]}, C.Limits, {}, [C.Finding("warn", "x", 1.0, 2.0)], "T", ["l"])
        root = X.fromstring(mask_picture.Svg(scene).encode())
        polygons = [e for e in root if e.tag.endswith("polygon")]
        self.assertEqual(sum(e.get("fill") == "url(#N)" for e in polygons), 2)          # the opening and its key
        # y is up in the drawing and down in the file: the pad above the axis has negative y
        pad = next(e for e in polygons if e.get("fill-opacity"))
        ys = [float(q.split(",")[1]) for q in pad.get("points").split()]
        self.assertAlmostEqual(min(ys), -14.0, places=2)


if __name__ == "__main__":
    unittest.main()
