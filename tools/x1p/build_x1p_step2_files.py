# X1P step 2: the print and laser files (issue 623, ADR-0045). Run headless:
#   freecadcmd tools/x1p/build_x1p_step2_files.py
# It takes the shapes from x1p_step2_model.py, puts each printed part in its print pose, and writes to
# CAD/19_x1p_tower/parts/ one STEP file per part (25) and one laser DXF for a 24 x 18 in sheet of 1/8 in acrylic. The
# report, with the parts and hardware lists, goes to CAD/19_x1p_tower/19-61_X1P_step2_v04_files_checks.txt. When a check
# fails it writes nothing and ends with exit code 1. ASCII, mm.
#
# The file names say N0.4_PET-CF because the parts were released under these names. docs/layout/CAD_NAMING.md plans the
# 0.6 nozzle for PET-CF.
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App
import Part

import x1p_fasteners as Fasteners
import x1p_geom as G
import x1p_step2_model as M

V, Xc = App.Vector, M.Xc
Box, Cyl = G.Box, G.Cyl
FlipX, OnSide = ((1, 0, 0), 180), ((0, 1, 0), 90)
Density = {"PLA": 1.24, "PET-CF": 1.30}


def BearingBores():
    """Two bores for two bearings each, to choose the pinion's bore: 13.3 with 1 dot, 13.4 with 2 dots."""
    s = Box(0, 50, 0, 24, 0, 12.0)
    for i, d in enumerate((13.3, 13.4)):
        s = s.cut(Cyl(d / 2, 13 + 24 * i, 12, 2.0, 13)).cut(Cyl(5.0, 13 + 24 * i, 12, -1, 3))
        for j in range(i + 1):
            s = s.cut(Cyl(0.9, 2.5 + 24 * i, 3.0 + 4 * j, 11.4, 13))
    return s


def Prints():
    """(file stem, shape, material, count, turn into the print pose, how to print it)"""
    left, right, link = M.ForkLocal(0.0)[:3]
    base, ringC, _, ringLift = M.Rings(M.ZfUp(3))[0][:4]  # the stack at one rod: base, 16.0, 16.0, 5.7
    top = M.PlatLow
    flange = "flange on the bed; pin hole on top; long flange end over rail "
    nutIn = "as modeled; nut pocket on the inboard face, toward the plate's middle"
    bridge = "as installed, bottom and tongues on the bed; "
    return [
        ("19-91_X1P_s2_deck_v03", M.DeckLocal, "PLA", 1, None, "as modeled; both pinion insert pockets open from below"),
        ("19-92_X1P_s2_fork_left_rail_v01", left, "PET-CF", 1, None, "groove on the bed; M2 nut pockets from below"),
        ("19-93_X1P_s2_fork_right_rail_v01", right, "PET-CF", 1, None, "nut pockets from below, nubs on top"),
        ("19-94_X1P_s2_link_bar_v01", link, "PET-CF", 2, None, "as modeled, countersinks on top"),
        ("19-95_X1P_s2_pinion_v01", M.PinionLocal, "PLA", 2, FlipX, "upside down; bore 13.3, flank 0.05 (1 dot)"),
        ("19-96_X1P_s2_idler_v01", M.IdlerLocal, "PLA", 1, None, "bearing pocket on the bed"),
        ("19-97_X1P_s2_comb_foot_A_left_v01", M.FeetA["comb foot A left"], "PLA", 1, None, nutIn),
        ("19-98_X1P_s2_comb_foot_A_right_v01", M.FeetA["comb foot A right"], "PLA", 1, None, nutIn),
        ("19-99_X1P_s2_cassette_B_foot_v01", M.BFoot, "PLA", 1, FlipX, "upside down: its top on the bed, no supports"),
        ("19-70_X1P_s2_clamp_bar_v01", M.Bars["clamp bar L"], "PLA", 2, OnSide, "flat"),
        ("19-71_X1P_s2_stub_left_v02", M.Seat["stub L"], "PLA", 1, None, flange + "L"),
        ("19-64_X1P_s2_stub_right_v01", M.Seat["stub R"], "PLA", 1, None, flange + "R"),
        ("19-72_X1P_s2_rear_seat_v01", M.Seat["rear seat"], "PLA", 1, None, "flange on the bed"),
        ("19-73_X1P_s2_rod_foot_v02", M.RodFoot["rod foot 1"], "PLA", 4, None, "as modeled"),
        ("19-74_X1P_s2_ring_base_22.90_v01", base, "PLA", 4, None, "flat; closed ring, on the rod before the deck"),
        ("19-75_X1P_s2_ring_C_16.00_v01", ringC, "PLA", 8, None, "flat; C ring, snaps over the rod"),
        ("19-76_X1P_s2_ring_C_5.70_v01", ringLift, "PLA", 4, None, "flat; C ring, the lift"),
        ("19-77_X1P_s2_plate_foot_v03", M.PlateFeet["plate foot 1"], "PLA", 4, None, "15 tall; counterbore down"),
        ("19-79_X1P_s2_test_two_bearing_bores_v01", BearingBores(), "PLA", 1, None, "1 dot 13.3, 2 dots 13.4"),
        ("19-68_X1P_s2_lift_platform_v01", M.Platform(top), "PLA", 1, None, "flat underside on the bed, peg up"),
        ("19-67_X1P_s2_lift_screw_v01", M.LiftScrew(top), "PLA", 1, None, "upright, collar on the bed; no supports"),
        ("19-66_X1P_s2_thumb_wheel_v01", M.Wheel(top), "PLA", 1, None, "flat; 16 notches, the wide one is zero"),
        ("19-65_X1P_s2_lift_pedestal_v01", M.Pedestal, "PLA", 1, None, "flat; inserts from below"),
        ("19-62_X1P_s2_bridge_rear_seat_v01", M.Bridges["bridge rear seat"], "PLA", 1, None, bridge + "inserts on top"),
        ("19-63_X1P_s2_bridge_pedestal_v01", M.Bridges["bridge pedestal"], "PLA", 1, None, bridge + "head pockets on top"),
    ]


def Pose(s, turn):
    q = s.copy()
    if turn:
        q.rotate(V(0, 0, 0), V(*turn[0]), turn[1])
    # the exact box: the plain one is loose around a swept thread
    b = q.optimalBoundingBox()
    q.translate(V(-b.XMin, -b.YMin, -b.ZMin))
    return q


class Report:
    def __init__(self):
        self.Lines, self.Bad = [], []

    def __call__(self, text):
        self.Lines.append(text)

    def Row(self, name, ok, text):
        self.Lines.append("%-74s %-34s %s" % (name, text, "ok" if ok else "BAD"))
        if not ok:
            self.Bad.append(name)


def PosePrints(rep):
    rep("Printed parts (bed 256 x 256):")
    total, posed, how = {k: 0.0 for k in Density}, [], []
    for stem, s, material, n, turn, note in Prints():
        q = Pose(s, turn)
        b = q.optimalBoundingBox()
        name = "%s_%dpcs_N0.4_%s.step" % (stem, n, material)
        good = len(q.Solids) == 1 and q.isValid() and max(b.XLength, b.YLength) <= 250 and b.ZMin > -1e-6
        size = (len(q.Solids), b.XLength, b.YLength, b.ZLength, q.Volume / 1000)
        rep.Row(name, good, "%d solid, %.1f x %.1f x %.1f, %.1f cm3" % size)
        total[material] += q.Volume * n / 1000
        posed.append((name, q))
        how.append("   %-46s %s" % (stem, note))
    for m, v in total.items():
        rep("   %s: %.0f cm3 solid in all, at most %.0f g (infill makes it less)" % (m, v, v * Density[m]))
    rep("\nPrint poses:")
    rep.Lines += how
    return posed


# ---------------- laser: one sheet, each outline moved out by half the kerf and scaled, as the laser test sheet settled
Kerf, Scale = 0.10, 1.0018
SheetX, SheetY = 609.6, 457.2
LaserFile = "19-69_X1P_s2_plate_combs_scale_bar_slot_gauge_acrylic_0.125in_v03_1pcs_laser.dxf"


def Dedup(points):
    q = []
    for a in points:
        if not q or math.hypot(a[0] - q[-1][0], a[1] - q[-1][1]) > 1e-6:
            q.append(a)
    if math.hypot(q[0][0] - q[-1][0], q[0][1] - q[-1][1]) < 1e-6:
        q.pop()
    return q


def Outline(points, circles=(), dx=0.0, dy=0.0):
    """An outline's face and its round holes, apart: FreeCAD offsets the outline, a hole's kerf comes off its radius."""
    ring = [V(a + dx, b + dy, 0) for a, b in Dedup(points)]
    return Part.Face(Part.makePolygon(ring + ring[:1])), [(a + dx, b + dy, r) for a, b, r in circles]


def LaserParts():
    """(name, outline) at the finished sizes, placed on the sheet."""
    x0, y0 = Xc - 100.0, -12.0  # the plate's corner in the model
    holes = [(x - x0, y - y0, 2.2) for x, y in M.PlateHoles]
    holes.append((60.0, 6.0, 1.5))  # a 3.0 hole marks the front edge
    holes.append((M.LiftHole[0] - x0, M.LiftHole[1] - y0, M.LiftHole[2]))
    out = [("base plate", Outline([(0, 0), (200, 0), (200, 450), (0, 450)], holes, 4.0, 3.0))]
    clamp = [(M.ClampU, M.ClampZ - M.Z0, 2.2)]
    low = min(v for _, v in M.CombPts)
    for i, (dx, dy) in enumerate(((212.0, 10.0), (318.0, 10.0), (212.0, 78.0), (318.0, 78.0))):
        out.append(("comb %d" % (i + 1), Outline(M.CombPts, clamp, dx, dy - low)))
    # an L, 150 along x and 100 along y, to measure the scale of both axes
    out.append(("scale bar", Outline([(0, 0), (150, 0), (150, 10), (10, 10), (10, 100), (0, 100)], (), 430.0, 10.0)))
    gauge, dots = [(0, 0), (90, 0), (90, 24)], []
    widths = (2.73, 2.80, 2.87, 2.94, 3.00)
    for i in reversed(range(5)):
        c, h = 9 + 18 * i, widths[i] / 2
        gauge += [(c + h, 24), (c + h, 14), (c - h, 14), (c - h, 24)]
    for i in range(5):
        dots += [(9 + 18 * i + (j - i / 2.0) * 3.2, 5.0, 0.5) for j in range(i + 1)]
    return out + [("slot gauge", Outline(gauge + [(0, 24)], dots, 430.0, 130.0))]


def Cut(outline):
    """What the laser follows: polylines, circles, and the outline's box."""
    face, holes = outline
    g = face.makeOffset2D(Kerf, join=2)
    g.scale(Scale, V(0, 0, 0))
    polys = [Dedup([(v.x, v.y) for v in w.discretize(Deflection=0.005)]) for w in g.Wires]
    return polys, [(a * Scale, b * Scale, (r - Kerf) * Scale) for a, b, r in holes], g.BoundBox


def LaserSheet(rep):
    rep("\nLaser sheet (kerf offset %.2f a side, scale %.4f; the sizes are the finished parts):" % (Kerf, Scale))
    polys, circles, boxes = [], [], []
    for name, outline in LaserParts():
        p, c, b = Cut(outline)
        polys += p
        circles += c
        boxes.append(b)
        f = outline[0].BoundBox
        at = (name, f.XLength, f.YLength, b.XMin, b.YMin, len(c))
        rep("   %-12s %6.1f x %6.1f at (%.1f, %.1f), %d holes" % at)
    x0, x1 = min(b.XMin for b in boxes), max(b.XMax for b in boxes)
    y0, y1 = min(b.YMin for b in boxes), max(b.YMax for b in boxes)
    good = min(x0, y0) >= 2 and x1 <= SheetX - 2 and y1 <= SheetY - 2
    name = "laser job inside the 24 x 18 in sheet (%.1f x %.1f) with 2 mm all round" % (SheetX, SheetY)
    rep.Row(name, good, "X %.1f..%.1f, Y %.1f..%.1f" % (x0, x1, y0, y1))
    return polys, circles


# ---------------- bought hardware for one prototype
Hardware = [
    ("M4 heat-set insert, 6 long", 15, "deck 2, B foot 4, comb feet A 4, lift pedestal 3, rear seat's bridge 2"),
    ("624ZZ bearing", 5, "pinions 4, idler 1 (the test block borrows two)"),
    ("2020 extrusion, 450 long", 2, "rails under the plate along y, ends square"),
    ("M4 slide-in nut, 6 slot", 20, "per rail 6 in the top slot and 4 in the bottom slot"),
    ("M4 x 8 socket head", 5, "plate to the rails at the back 2 (washers), lift pedestal from below 3"),
    ("M4 x 10 socket head", 10, "plate feet 4, comb feet A from below 4 (washers), clamp bars' lower screws 2 (washers)"),
    ("M4 x 12 socket head", 10, "bridge tongues 4 and B comb clamps 2 (washers), stubs to rails 2, rear seat 2"),
    ("M4 x 16 socket head", 12, "pinions 2, rod feet into the rails 8, stubs with nuts 2"),
    ("M4 x 20 socket head", 3, "idler 1, comb foot A clamps 2"),
    ("M4 nut", 5, "idler 1, comb foot A clamps 2, under the plate 2 (stubs)"),
    ("M4 washer", 17, "stub nuts 2, comb feet A 4, bridge tongues 4, clamp bars 4, idler 1, rear rail screws 2"),
    ("M2 x 4 countersunk, with M2 nut", 8, "link bars to the fork rails"),
    ("M2 x 8 countersunk", 4, "latch: base 2 into the B foot, keeper 2 into the rear seat (1.8 pilots)"),
    ("5 x 20 dowel pin", 2, "locating pins, pressed into the stubs"),
    ("5 x 250 rod", 4, "the deck's guide rods"),
    ("Spring wire 0.8", 4, "hold-downs, %s long when bent and trimmed; cut 45"),
    ("GT2 belt 280 x 6, closed loop", 1, "pinions and idler; the prototype can start without it"),
    ("McMaster 1734A36 draw latch", 1, "locks rack B's cassette"),
]


def HardwareList(rep):
    c = Fasteners.Counts()
    listed = {h[0]: h[1] for h in Hardware}
    want = {"M4 x %d socket head" % k: n for k, n in c["screws"].items()}
    want["M4 heat-set insert, 6 long"], want["M4 slide-in nut, 6 slot"] = c["inserts"], c["railNuts"]
    want["M4 nut"], want["M4 washer"] = c["nuts"], c["washers"]
    for k, n in sorted(want.items()):
        rep.Row("hardware list, %s" % k, listed.get(k) == n, "%s listed, %d in the check" % (listed.get(k), n))
    known = all(k in want for k in listed if k.startswith("M4 x"))
    rep.Row("hardware list: no M4 screw length the check does not know", known, "")
    wires = "/".join("%.0f" % w for w in sorted({round(s["cut"], 0) for s in M.Springs}))
    rep("\nHardware:")
    for name, n, use in Hardware:
        rep("   %-34s %3d   %s" % (name, n, use % wires if "%s" in use else use))


def Main():
    rep = Report()
    posed = PosePrints(rep)
    polys, circles = LaserSheet(rep)
    HardwareList(rep)
    rep("\n" + ("ALL OK" if not rep.Bad else "BAD: " + "; ".join(rep.Bad)))
    text = "\n".join(rep.Lines) + "\n"
    print(text)
    if rep.Bad:
        print("checks failed: nothing written")
        return 1
    os.makedirs(G.PartsDir, exist_ok=True)
    for name, q in posed:
        q.exportStep(os.path.join(G.PartsDir, name))
    G.Dxf(os.path.join(G.PartsDir, LaserFile), polys, circles)
    report = os.path.join(G.OutDir, "19-61_X1P_step2_v04_files_checks.txt")
    with open(report, "w", encoding="ascii", newline="\n") as f:
        f.write(text)
    return 0


G.Run(Main)
