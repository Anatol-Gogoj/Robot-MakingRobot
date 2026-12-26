# X1P step 1: the test pieces that settled the fits (issue 623, ADR-0045). They are not parts of the tower. Run headless:
#   freecadcmd tools/x1p/build_x1p_step1.py
# It writes nine STEP files (19-80 to 19-86, 19-88, 19-89) and the laser file 19-87 to CAD/19_x1p_tower/parts/, and
# CAD/19_x1p_tower/19-80_X1P_step1_v01_checks.txt. It ends with exit code 1 when a check fails. ASCII, mm.
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App
import Part

import x1p_geom as G

V, P = App.Vector, G.P
LinkY = -31.0  # middle of the link plate


def Dots(shape, n, x, y, step, z0, z1):
    """Marks a piece with n round dots."""
    for j in range(n):
        shape = shape.cut(G.Cyl(0.9, x, y + step * j, z0, z1))
    return shape


# ---------------- printed pieces
SpringA, SpringB = G.Spring(-25.0, 1, 0.8, 21.0), G.Spring(25.0, -1, 0.6, 14.3)
Lane = G.Lane(-40.0, 40.0, [SpringA, SpringB], [0.0], lips=[(1.5, 6.0)])
RailT = G.Rail(-50.0, 50.0, pocket=(LinkY,))


def TestPinions():
    """Three pinions, 0.05, 0.10 and 0.15 taken off each flank, with 1, 2 and 3 dots in the hub's open end."""
    out = {}
    for k, f in enumerate((0.05, 0.10, 0.15)):
        s = G.Pinion(f)
        for j in range(k + 1):
            a = math.radians(25 * j)
            s = s.cut(G.Cyl(0.7, 8.0 * math.cos(a), 8.0 * math.sin(a), -20, P["hubZ"] + 1.0))
        out[f] = s
    return out


def LinkPlate():
    s = G.Box(-63.4, -40.0, LinkY - 9.0, LinkY + 9.0, *P["linkZ"])
    r, rh, top = P["m2hole"] / 2, P["m2head"] / 2 + 0.001, P["linkZ"][1]
    for dy in (-5, 5):
        s = s.cut(G.Cyl(r, -60.6, LinkY + dy, 0, 9))
        s = s.cut(G.Cone(r, rh, -60.6, LinkY + dy, top - (P["m2head"] - P["m2hole"]) / 2, top + 0.001))
    return s


def GrooveGauge():
    """Grooves 2.8, 3.0 and 3.2 wide, 1 to 3 dots on top."""
    s = G.Box(0, 45, 0, 25, 0, 5.2)
    for i, w in enumerate((2.8, 3.0, 3.2)):
        x = 8.5 + 14 * i
        s = Dots(s.cut(G.Box(x - w / 2, x + w / 2, -1, 26, -1, P["groove"][2])), i + 1, x, 5, 4, 4.4, 6)
    return s


def FitBlock():
    """Bearing pockets 13.0 to 13.2, insert holes 5.4 to 5.8, M2 nut pockets 4.0 to 4.3."""
    s = G.Box(0, 62, 0, 42, 0, 9.0)
    for i, d in enumerate((13.0, 13.1, 13.2)):
        s = s.cut(G.Cyl(d / 2, 11 + 20 * i, 10.5, 4.0, 10)).cut(G.Cyl(5.0, 11 + 20 * i, 10.5, -1, 10))
    for i, d in enumerate((5.4, 5.6, 5.8)):
        s = s.cut(G.Cyl(d / 2, 11 + 20 * i, 26, 1.0, 10))
    for i, a in enumerate((4.0, 4.1, 4.2, 4.3)):
        s = s.cut(G.Hex(a, 8 + 15 * i, 36.5, 9 - P["nutH"], 10))
        s = s.cut(G.Cyl(P["m2hole"] / 2, 8 + 15 * i, 36.5, -1, 10))
    for i in range(3):
        s = Dots(s, i + 1, 1.8 + 20 * i, 4, 4, 8.4, 10)
    return s


Pinions, Link, Gauge, Fit = TestPinions(), LinkPlate(), GrooveGauge(), FitBlock()
Comb = G.CombOutline(4)
CombPrinted = G.PolyYZ(Comb, 0, P["combT"])


# ---------------- laser: the comb with four teeth, a scale bar, a slot gauge
def LaserOutlines():
    bar = [(0, 0), (150, 0), (150, 12), (0, 12)]
    slots = []
    for i, w in enumerate((2.8, 3.0, 3.2, 3.4)):
        c = 11 + 16 * i
        slots += [(c - w / 2, 20), (c - w / 2, 8), (c + w / 2, 8), (c + w / 2, 20)]
    gauge = [(0, 0), (70, 0), (70, 20)] + list(reversed(slots)) + [(0, 20)]
    return [[(u + a, v + b) for u, v in q] for q, a, b in ((Comb, 5, 15), (bar, 5, 80), (gauge, 5, 97))]


# ---------------- checks
class Report:
    def __init__(self):
        self.Lines, self.Bad = [], []

    def Row(self, name, ok, text):
        self.Lines.append("%-76s %-30s %s" % (name, text, "ok" if ok else "BAD"))
        if not ok:
            self.Bad.append(name)


def AtPinion(s, turn=0.0):
    q = s.copy()
    q.rotate(V(0, 0, 0), V(0, 0, 1), turn)
    return G.Moved(q, P["pinX"])


def Checks(rep):
    Row, Shared = rep.Row, G.Shared
    for f, s in Pinions.items():
        worst, least = 0.0, 9.0
        for i in range(9):
            y = i * math.pi / 8
            r, q = G.Moved(RailT, 0, y), AtPinion(s, -math.degrees(y / 10.0))
            worst, least = max(worst, Shared(r, q)), min(least, G.Gap(r, q))
        name = "pinion -%.2f per flank: overlap with the rack over one tooth" % f
        Row(name, worst < 1e-4, "%.5f mm3, gap %.3f" % (worst, least))
        v = max(Shared(AtPinion(s), o) for o in [Lane, G.ScrewM4(0)] + G.Bearings(0))
        Row("pinion -%.2f: overlap with lane, bearings, screw" % f, v < 1e-3, "%.4f" % v)
    v = Shared(RailT, Lane)
    Row("rail on the lane: overlap", v < 1e-3, "%.4f mm3" % v)
    for n, dx, dz in (("pushed 0.15 left", -0.15, 0), ("pushed 0.15 right", 0.15, 0), ("lifted 0.35", 0, 0.35)):
        v = Shared(G.Moved(RailT, dx, 0, dz), Lane)
        Row("rail %s: overlap with the lane" % n, v < 1e-3, "%.4f mm3" % v)
    v = Shared(G.Moved(RailT, 0, 0, 0.9), Lane)
    Row("rail lifted 0.9: a lip stops it", v > 1e-3, "%.4f mm3" % v)
    for n, s in (("0.8 wire", SpringA), ("0.6 wire", SpringB)):
        force, press = s["force"], s["press"]
        good = 0.7 < force < 1.4 and s["stress"] < 900
        Row("%s: force on the ledge, bending stress" % n, good, "%.2f N, %.0f MPa" % (force, s["stress"]))
        f0, f1 = force * (press - 0.2) / press, force * (press + 0.2) / press
        Row("%s: force if the print is 0.2 off in height" % n, True, "%.2f to %.2f N" % (f0, f1))
        w = G.Wire(s, True)
        a, b = Shared(w, RailT), Shared(w, Lane)
        Row("%s, pressed: overlap with rail and lane" % n, a < 0.02 and b < 0.02, "%.3f, %.3f mm3" % (a, b))
        v = P["hT"] - w.BoundBox.ZMax
        Row("%s, pressed: its top stays 2.0 under a carried mask" % n, v >= 2.0, "%.2f" % v)
        v = s["z"] - s["d"] / 2 - P["rampZ"]
        Row("%s at rest is over the ramp's low end" % n, v > 0, "%.2f over" % v)
    v = Shared(Link, RailT)
    good = v < 1e-3 and Shared(Link, AtPinion(Pinions[0.10])) < 1e-3
    Row("link plate in its pocket: overlap with rail, pinion", good, "%.4f" % v)
    v = P["insTop"] - P["laneBot"]
    Row("insert pocket depth for a 6 long insert", v >= P["insL"] + 0.8, "%.2f" % v)
    v = min(P["insTop"] - (P["shoulderZ"] - 16), P["insL"])
    Row("M4 x 16 thread in the insert, insert up against its ledge", v >= 4.0, "%.1f" % v)
    v = P["shoulderZ"] - 16 - P["laneBot"]
    Row("screw tip above the lane's underside", v > 0, "%.1f" % v)
    Row("fit block: depth of its insert holes", 8.0 >= P["insL"] + 0.8, "8.0")
    v = P["linkZ"][0] - P["shoulderZ"] - 4
    Row("screw head under the link plate", v > 0.5, "%.2f" % v)


# ---------------- print files, in print pose
def Pose(s, axis, deg):
    q = s.copy()
    q.rotate(V(0, 0, 0), axis, deg)
    b = q.BoundBox
    q.translate(V(-b.XMin, -b.YMin, -b.ZMin))
    return q


AxisX, AxisY = V(1, 0, 0), V(0, 1, 0)
Files = [
    ("19-80_X1P_test_lane_v02_1pcs_N0.4", Lane, AxisX, 0),
    ("19-81_X1P_test_fork_rail_v01_1pcs_N0.4_PET-CF", RailT, AxisX, 0),
    ("19-82_X1P_test_link_plate_v01_1pcs_N0.4_PET-CF", Link, AxisX, 0),
    ("19-83_X1P_test_pinion_flank0.05_v01_1pcs_N0.4", Pinions[0.05], AxisX, 180),
    ("19-84_X1P_test_pinion_flank0.10_v01_1pcs_N0.4", Pinions[0.10], AxisX, 180),
    ("19-85_X1P_test_pinion_flank0.15_v01_1pcs_N0.4", Pinions[0.15], AxisX, 180),
    ("19-86_X1P_test_fit_block_v01_1pcs_N0.4", Fit, AxisX, 0),
    ("19-88_X1P_test_comb_printed_instead_of_acrylic_v01_1pcs_N0.4", CombPrinted, AxisY, 90),
    ("19-89_X1P_test_groove_gauge_v01_1pcs_N0.4_PET-CF", Gauge, AxisX, 0),
]
LaserFile = "19-87_X1P_test_comb_scale_bar_slot_gauge_acrylic_0.125in_v01_1pcs_laser.dxf"


def Main():
    rep = Report()
    Checks(rep)
    total, posed = 0.0, []
    for name, s, axis, deg in Files:
        q = Pose(s, axis, deg)
        b = q.BoundBox
        good = len(q.Solids) == 1 and q.isValid() and b.ZMin > -1e-6 and max(b.XLength, b.YLength) < 240
        size = (len(q.Solids), b.XLength, b.YLength, b.ZLength, q.Volume / 1000)
        rep.Row(name, good, "%d solid, %.0f x %.0f x %.1f, %.1f cm3" % size)
        total += q.Volume
        posed.append((name, q))
    rep.Lines.append("all prints: %.0f cm3, at most %.0f g solid at 1.27 g/cm3" % (total / 1000, total * 1.27e-3))
    rep.Lines.append("ALL OK" if not rep.Bad else "BAD: " + "; ".join(rep.Bad))
    text = "\n".join(rep.Lines) + "\n"
    print(text)
    if rep.Bad:
        print("checks failed: nothing written")
        return 1
    os.makedirs(G.PartsDir, exist_ok=True)
    for name, q in posed:
        q.exportStep(os.path.join(G.PartsDir, name + ".step"))
    G.Dxf(os.path.join(G.PartsDir, LaserFile), LaserOutlines())
    with open(os.path.join(G.OutDir, "19-80_X1P_step1_v01_checks.txt"), "w", encoding="ascii", newline="\n") as f:
        f.write(text)
    return 0


G.Run(Main)
