# Builds Gripper-B's foam press pad (issue 580): a disc cut from 1 in soft silicone foam on a printed base that hangs
# from the head's top plate as today's cast pad does, the gluing jig, the cutting discs, and the pusher foot 2-11P with
# its lower step at r 56.2.
#
# The parts, from the head down:
#   base          the top half of Pad_base_v04 (four ears, cross screw bores), cut from the head model and never
#                 redrawn, on a flat plate with undercut glue holes. One size for every foam thickness.
#   second glue   takes up what is left of the foam's thickness error. It cures in the jig with no load on it.
#   backing disc  thin, printed, crowned toward the foam. Three thicknesses cover the foam's tolerance.
#   first glue    thin: the foam is pressed on the disc by a weight while it cures.
#   foam          its skin faces the filter.
#
# Why the crown is in the disc and not in the jig's floor: liquid glue carries no load, so the foam's back relaxes
# while the glue cures. Foam laid in a dished floor springs most of the way back to flat (CrownFromDish), and a crowned
# base over a flat floor only makes the glue thinner in the middle. Pressing the foam onto a crowned disc until the glue
# is thin is what bends it. The foam is as thick as it is stiff in shear, so the face keeps about half of the disc's
# crown (CrownFromDisc).
#
# Cross screws: M3 x 30 countersunk, flush in the ears, with an M3 nut captive in the far ear. The tongue's holes are
# 3.8 and the old ears' 3.5, so a plain M3 screw lets the pad hang 0.65 below its seat, more than the 0.4 between the
# foam and the filter. Here the countersink sits ScrewPull lower than the screw can go, so tightening the screw pulls the
# base up onto the tongue. The nut has no room to rise in its pocket, or the screw would tilt and let the base down again
# (Held). Lips beside the top plate's r 17.5 boss center the pad in x.
#
# The way off the head: the ring hangs on hooks of the three legs, so ring and legs come down together (3 screws), then
# the top plate with the pad on it (2 screws). The feet stay on.
#
# Run with FreeCAD's console, headless:   freecadcmd tools/build_foam_pad.py
#   FOAM_T=<mm>     the foam's measured thickness: picks the disc and the thickness the model is drawn with
#   FOAM_CHECK=1    build and check only, write nothing
# Writes CAD/20_gripper_b/R210_redesign/09_head_proposal/foam_pad/ and .../foot_r56.2/. Never edit those files by hand.
# Frame: the head model's. Head axis at the origin, z = 0 at the ring face, +z up toward the servo. Units mm.

import math
import os
import sys
import time

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

import FreeCAD
import Part

V = FreeCAD.Vector

# ---- the one input: the foam disc's measured thickness (mean of five points). McMaster 86235K72 is 25.4 +-2.3.
FoamT = float(os.environ.get("FOAM_T", "25.4"))
FoamRange = (23.1, 27.7)

Here = os.path.dirname(os.path.abspath(__file__))
Proposal = os.path.join(os.path.dirname(Here), "CAD", "20_gripper_b", "R210_redesign", "09_head_proposal")
HeadModel = os.path.join(Proposal, "HeadProposal_LobeHold.FCStd")
FootSource = os.path.join(Proposal, "2-11P_Foot_20deg_arc_on_rod_2-12_LM4.0_proposal_2pcs_SLA_ClearV5.step")
PadDir = os.path.join(Proposal, "foam_pad")
FootDir = os.path.join(Proposal, "foot_r56.2")
Stem = "9-10_Foam_pad_v01"
FootFile = "2-11P_Foot_20deg_arc_on_rod_2-12_LM4.0_lower_step_r56.2_2pcs_SLA_ClearV5.step"

P = dict(
    FaceDrop=41.0,          # from the seat to the center of the foam's face: z -3.98, 0.20 below today's pad tip
    FaceCrown=0.20,         # wanted in the face, center to edge
    FoamR=36.5,             # nominal; cut to FoamCut, limited by the jig's bore
    FoamCut=(36.0, 36.45),
                            # SeatZ, the underside of the top plate's tongues (the base's top face and the height
                            # datum), and HoleZ, its cross hole's axis, are read from the head model (ReadDatum)
    CutZ=31.6,              # Pad_base_v04 is kept above this
    PlateZ=27.6,            # the base's glue face
    PlateR=36.3,
    DiscR=36.1,             # 0.35 inside the jig's fingers
    DiscCrown=0.40,         # in terraces of one 0.1 layer
    Terrace=0.10,
    DiscT=(3.3, 4.9, 6.5),  # thickness at the center
    Glue1=0.15,
    Glue2=(0.40, 2.00),     # the second glue line's range
    # glue holes: opening, undercut chamber, vent (radii), and the heights of land, cones and chamber
    HoleOpenR=1.5, HoleChamberR=2.5, HoleVentR=1.3, HoleLand=0.6, HoleChamberH=0.5,
    RimHoles=12, RimHoleR=32.9,
    # cross screws: ISO 10642 M3 x 30, ISO 4032 M3 nuts
    ScrewX=30.0, ScrewD=3.0, ScrewL=30.0, ScrewHeadD=5.8, ScrewLand=0.45,
    TongueHoleR=1.9, EarHoleR=1.75, EarY=15.0,
    ScrewPull=0.30, SinkD=6.4, SinkLand=0.4,
    NutAF=5.5, NutH=2.4, NutPocketAF=5.8, NutPocketY=12.1, NutPocketDrop=0.15, HoleError=0.15,
    TongueHalf=5.0, TongueGap=0.10, BossR=17.5, LipGap=0.15, LipTo=19.2, LipY=13.3,
    # jig
    BoreR=36.45, StepR=25.8, FloorT=5.0, FloorR=47.0,
    FingerT=4.5, FingerW=9.0, FingerTopZ=27.0, FingerAngles=(30, 90, 150, 210, 270, 330),
    BarHalf=57.0, BarGap=0.10, BarH=10.0, PostX=(44.0, 60.0), PostHalf=10.0, CheekZ=43.0,
    GlueWeightN=(6.5, 8.3),    # 0.7 to 0.8 kg on the disc, with a little to spare
    CutterR=36.2, CutterT=5.0,   # clamped foam bulges out and may come out a little smaller
    # foot
    FootStepOld=55.0, FootStep=56.2,
    Bed=256.0,
    FoamE=0.085,            # MPa, at 25 % (Rogers BF-1000's curve; the real foam is not measured)
)
# Loose fits and tolerances the worst corners use (no RSS)
Tol = dict(
    RingPlay=0.50,          # the lifted ring sideways in its foot slots, rod play included (head lead, 2026-12-22)
    PlateCenter=0.803,      # the steel plate on its body, worst corner of the plate jig (6-10_Plate_jig_v01_checks.txt)
    FootFit=0.20,           # the foot on its rod (0.1 socket clearance) and its print (0.1)
)

Lines, Failed = [], []


Clock = [time.time()]


def Say(s=""):
    if s[:2].strip(".").isdigit():      # a section's title: its predecessor's time goes to the console only
        print("      [%.0f s]" % (time.time() - Clock[0]))
        Clock[0] = time.time()
    Lines.append(s)
    print(s)
    sys.stdout.flush()


def Check(ok, text):
    Say("%s  %s" % ("PASS" if ok else "FAIL", text))
    if not ok:
        Failed.append(text)


def Control(ok, text):
    """A deliberately wrong input: the same test must fail on it."""
    Say("%s  control: %s" % ("PASS" if not ok else "FAIL", text))
    if ok:
        Failed.append("control: " + text)


# ------------------------------------------------------------------------------------------------ small shapes
def Cyl(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def Revolve(rz, x=0.0, y=0.0):
    """A solid of revolution about the vertical line at (x, y) from (r, z) points."""
    pts = [V(r, 0, z) for r, z in rz]
    s = Part.Face(Part.makePolygon(pts + pts[:1])).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    s = Part.Solid(s) if s.ShapeType != "Solid" else s
    s.translate(V(x, y, 0))
    return s


def One(shape, what):
    shape = shape.removeSplitter()
    if len(shape.Solids) != 1 or not shape.isValid():
        raise RuntimeError("%s: %d solids, valid %s" % (what, len(shape.Solids), shape.isValid()))
    return shape.Solids[0]


def Overlap(a, b):
    return a.common(b).Volume if a.BoundBox.intersect(b.BoundBox) else 0.0


def InnerR(shape, z):
    """Smallest distance from the head axis to the shape's outline at height z."""
    return min(w.distToShape(Part.Vertex(0, 0, z))[0] for w in shape.slice(V(0, 0, 1), z))


def OuterR(shape):
    """Largest distance from the head axis, from the faces' own points."""
    r = 0.0
    for f in shape.Faces:
        for p in f.tessellate(0.02)[0]:
            r = max(r, math.hypot(p.x, p.y))
    return r


# ------------------------------------------------------------------------------------------------ the head
def LoadHead():
    doc = FreeCAD.openDocument(HeadModel)
    parts = {o.Name: o.Shape.copy() for o in doc.Objects if o.TypeId == "Part::Feature" and not o.Shape.isNull()}
    FreeCAD.closeDocument(doc.Name)
    return parts


def ReadDatum(padBase):
    """The seat plane and the cross hole height, off Pad_base_v04's own faces."""
    ear = [f.Surface.Center.z for f in padBase.Faces if f.Surface.TypeId == "Part::GeomCylinder"
           and abs(f.Surface.Radius - P["EarHoleR"]) < 1e-3 and abs(f.Surface.Axis.y) > 0.999]
    seat = [f for f in padBase.Faces if f.Surface.TypeId == "Part::GeomPlane" and f.BoundBox.ZLength < 1e-4
            and f.normalAt(0, 0).z > 0.9 and 36.5 < f.BoundBox.ZMin < 37.5]
    P["HoleZ"] = round(sum(ear) / len(ear), 5)
    P["SeatZ"] = round(max(seat, key=lambda f: f.Area).BoundBox.ZMin, 5)
    P["FaceZ"] = P["SeatZ"] - P["FaceDrop"]


# what the ring carries with it when it lifts, and what comes off before the top plate drops
Lifts = ("Ring_proposal", "Ball", "LobeMagnet", "Magnet_hold", "Spacer_hold", "Magnet_kc1_ring", "RMR_")
Replaced = ("Pad_", "BallTransfer_", "Spacer_A", "Spacer_B", "Ring_v27")
PlateScrews = ("M3x30_gt", "M3_washer_gt")


def IsLift(n):
    return n.startswith(Lifts) and not n.startswith("BallTransfer")


# ------------------------------------------------------------------------------------------------ the pad
def DiscLevel(r):
    """How far the crowned disc's face stands proud of its edge at radius r, in whole terraces."""
    h = P["DiscCrown"] * (1 - (r / P["FoamR"]) ** 2)
    return P["Terrace"] * max(0, int(math.floor(h / P["Terrace"] + 0.5)))


def TerraceRadii():
    """[(radius, height above the edge inside it)], from the outside in."""
    n = int(round(P["DiscCrown"] / P["Terrace"]))
    return [(P["FoamR"] * math.sqrt(1 - (k - 0.5) * P["Terrace"] / P["DiscCrown"]), k * P["Terrace"])
            for k in range(1, n + 1)]


def PickDisc(t):
    """The disc for a foam of thickness t: (index, second glue line), or None when no disc fits."""
    for k, d in enumerate(P["DiscT"]):
        g = GlueGap(t, d)
        if P["Glue2"][0] - 1e-9 <= g <= P["Glue2"][1] + 1e-9:
            return k, g
    return None


def GlueGap(t, disc):
    return P["PlateZ"] - (P["FaceZ"] + t + P["Glue1"] + disc)


def HoleSpots(padBase):
    """Glue hole centers: the through holes Pad_base_v04 already has, and a ring near the edge."""
    spots = set()
    for f in padBase.Faces:
        s = f.Surface
        if s.TypeId == "Part::GeomCone" and abs(abs(s.Axis.z) - 1) < 1e-6 and f.BoundBox.ZMax > 36.0:
            c = f.BoundBox.Center
            spots.add((round(c.x, 1), round(c.y, 1)))
    rim = [(P["RimHoleR"] * math.cos(math.radians(a)), P["RimHoleR"] * math.sin(math.radians(a)))
           for a in np.arange(P["RimHoles"]) * 360.0 / P["RimHoles"]]
    return sorted(spots), rim


def GlueHole(x, y, z, top):
    """Opening at the face z, undercut chamber, vent up to top. Cones are 45 deg: no supports, face on the bed."""
    a, c, v = P["HoleOpenR"], P["HoleChamberR"], P["HoleVentR"]
    z1 = z + P["HoleLand"]
    z2 = z1 + (c - a)
    z3 = z2 + P["HoleChamberH"]
    z4 = z3 + (c - v)
    return Revolve([(0, z - 0.01), (a, z - 0.01), (a, z1), (c, z2), (c, z3), (v, z4), (v, top), (0, top)], x, y)


def Hex(af, h, z, y0):
    """A hexagonal prism along +y from y0, corners up and down, centered at x 0 and height z."""
    r = af / math.sqrt(3)
    pts = [V(r * math.sin(math.radians(60 * k)), y0, z + r * math.cos(math.radians(60 * k))) for k in range(6)]
    return Part.Face(Part.makePolygon(pts + pts[:1])).extrude(V(0, h, 0))


def ScrewAxisZ():
    """The lowest an M3 screw can lie in the tongue's hole: there it carries the base."""
    return P["HoleZ"] - P["TongueHoleR"] + P["ScrewD"] / 2


def CrossScrew(z, slide=0.0):
    """ISO 10642 M3 along +y at x 0, its head's top at y = -EarY - slide."""
    r, R, k = P["ScrewD"] / 2, P["ScrewHeadD"] / 2, P["ScrewLand"]
    y0 = 0.0
    prof = [(0, y0), (R, y0), (R, y0 + k), (r, y0 + k + R - r), (r, y0 + P["ScrewL"]), (0, y0 + P["ScrewL"])]
    s = Revolve([(a, b) for a, b in prof])
    s.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    s.translate(V(0, -P["EarY"] - slide, z))
    return s


def AtEars(shape):
    """The shape made for x 0, placed at x +ScrewX and, turned half round, at x -ScrewX."""
    a = shape.copy()
    a.translate(V(P["ScrewX"], 0, 0))
    b = shape.copy()
    b.rotate(V(0, 0, 0), V(0, 0, 1), 180)
    b.translate(V(-P["ScrewX"], 0, 0))
    return [a, b]


def Base(padBase, spots, rim, pull=None, nutDrop=None):
    top = padBase.BoundBox.ZMax
    pull = P["ScrewPull"] if pull is None else pull
    upper = padBase.common(Box(-60, 60, -60, 60, P["CutZ"], top + 1))
    # room for the tongues, then the lips that center the base on the boss
    upper = upper.cut(Box(-40, 40, -P["TongueHalf"] - P["TongueGap"], P["TongueHalf"] + P["TongueGap"], P["SeatZ"], top + 1))
    lip = Cyl(P["LipTo"], P["SeatZ"] - 0.5, top).cut(Cyl(P["BossR"] + P["LipGap"], P["SeatZ"], top + 1))
    floor = padBase.common(Box(-60, 60, -60, 60, P["SeatZ"] - 0.02, P["SeatZ"] - 0.01))       # lips only where it holds them
    under = None
    for w in floor.slice(V(0, 0, 1), P["SeatZ"] - 0.015):
        if w.BoundBox.XLength > 30:
            q = Part.Face(w).extrude(V(0, 0, 30))
            under = q if under is None else under.fuse(q)
    lip = lip.common(under)
    y0, y1 = P["TongueHalf"] + P["TongueGap"], P["LipY"]
    for sx in (1, -1):
        for sy in (1, -1):
            q = Box(*(sorted((sx * 10.0, sx * 20.0)) + sorted((sy * y0, sy * y1)) + [P["SeatZ"] - 0.5, top]))
            upper = upper.fuse(lip.common(q))
    base = upper.fuse(Cyl(P["PlateR"], P["PlateZ"], P["CutZ"]))
    for x, y in spots:
        if math.hypot(x, y) < 0.1:
            # the center hole is 6.5 wide from the start: it needs only the narrow opening
            r = max(f.Surface.Radius for f in padBase.Faces if f.Surface.TypeId == "Part::GeomCylinder"
                    and abs(f.Surface.Axis.z) > 0.99 and f.Surface.Radius < 3.5 and math.hypot(
                        f.Surface.Center.x, f.Surface.Center.y) < 0.01)
            z = P["PlateZ"]
            base = base.cut(Revolve([(0, z - 0.01), (2.0, z - 0.01), (2.0, z + 0.6), (r, z + 0.6 + r - 2.0),
                                     (r, P["CutZ"] + 0.01), (0, P["CutZ"] + 0.01)]))
        else:
            base = base.cut(GlueHole(x, y, P["PlateZ"], P["CutZ"] + 0.01))
    for x, y in rim:
        base = base.cut(GlueHole(x, y, P["PlateZ"], P["CutZ"] + 0.01))
    # the ears close the top of four holes: vent those sideways through the column
    for x, y in spots:
        if padBase.isInside(V(x, y, P["SeatZ"] + 2.0), 1e-3, True):
            d = V(x, y, 0)
            d.normalize()
            base = base.cut(Part.makeCylinder(1.1, 40.0, V(x, y, P["CutZ"] + 1.6), d))
    # cross screws: slot, countersink, captive nut
    zs = ScrewAxisZ()
    zc = zs - pull
    r = P["EarHoleR"]
    slot = Part.makeCylinder(r, 40, V(0, -20, zc), V(0, 1, 0)).fuse(
        Part.makeCylinder(r, 40, V(0, -20, P["HoleZ"]), V(0, 1, 0))).fuse(Box(-r, r, -20, 20, zc, P["HoleZ"]))
    R, k = P["SinkD"] / 2, P["SinkLand"]
    sink = Revolve([(0, -1), (R, -1), (R, k), (r, k + R - r), (r, 5), (0, 5)])
    sink.rotate(V(0, 0, 0), V(1, 0, 0), -90)
    sink.translate(V(0, -P["EarY"], zc))
    # The nut may not rise in its pocket: the screw would tilt over the tongue's edge and let the base down again.
    drop = P["NutPocketDrop"] if nutDrop is None else nutDrop
    nut = Hex(P["NutPocketAF"], P["EarY"] - P["NutPocketY"] + 1, zs - drop, P["NutPocketY"])
    for tool in (slot, sink, nut):
        for t in AtEars(tool):
            base = base.cut(t)
    return One(base, "base")


def Disc(thick, z0, spots, rim):
    """The backing disc with its crowned face down; z0 is the lowest point, at the center."""
    c, zt = P["DiscCrown"], z0 + thick
    d = Cyl(P["DiscR"], z0 + c, zt)
    for r, h in TerraceRadii():
        d = d.fuse(Cyl(r, z0 + c - h, zt - 0.5))
    a, w = P["HoleOpenR"], P["HoleChamberR"]
    lo, hi = z0 + c + 0.4, zt - 0.4
    prof = [(0, z0 - 1), (a, z0 - 1), (a, lo), (w, lo + w - a), (w, hi - (w - a)), (a, hi), (a, zt + 1), (0, zt + 1)]
    for x, y in spots + rim:
        d = d.cut(Revolve(prof, x, y))
    return One(d, "disc")


def Foam(t):
    """The foam as glued: its back follows the disc's terraces, its face carries the crown."""
    z0, n, R = P["FaceZ"], 24, P["FoamR"]
    pts = [(0, z0)] + [(R * k / n, z0 + P["FaceCrown"] * (k / float(n)) ** 2) for k in range(1, n + 1)]
    zb = z0 + t + P["DiscCrown"]
    last = 0.0
    pts.append((R, zb))
    for r, h in TerraceRadii():
        pts += [(r, zb - last), (r, zb - h)]
        last = h
    pts.append((0, zb - last))
    clean = [p for k, p in enumerate(pts) if k == 0 or math.dist(p, pts[k - 1]) > 1e-9]
    return Revolve(clean)


def Pad(padBase, t, disc=None, pull=None):
    """All parts of one pad in the head frame."""
    spots, rim = HoleSpots(padBase)
    k = disc if disc is not None else PickDisc(t)[0]
    z0 = P["FaceZ"] + t + P["Glue1"]
    zs = ScrewAxisZ()
    pull = P["ScrewPull"] if pull is None else pull
    # the head's cone stops where it meets the countersink: 45 deg, so ScrewPull lower means ScrewPull further out
    seated = P["SinkLand"] + (P["SinkD"] - P["ScrewHeadD"]) / 2 - P["ScrewLand"] - pull
    nut = Hex(P["NutAF"], P["NutH"], zs, P["NutPocketY"]).cut(
        Part.makeCylinder(P["ScrewD"] / 2, 30, V(0, 0, zs), V(0, 1, 0)))
    s = AtEars(CrossScrew(zs, -seated))
    n = AtEars(nut)
    return dict(Base=Base(padBase, spots, rim, pull), Disc=Disc(P["DiscT"][k], z0, spots, rim), Foam=Foam(t),
                CrossScrew_1=s[0], CrossScrew_2=s[1], CrossNut_1=n[0], CrossNut_2=n[1])


def Glue(pad):
    """The two glue lines, each with the holes filled while it is laid: the disc's in the first, the base's in the second."""
    both = Cyl(P["DiscR"], P["FaceZ"] + 10, P["PlateZ"] + 2.9).cut(pad["Foam"]).cut(pad["Disc"]).cut(pad["Base"])
    split = max(v.Z for v in pad["Disc"].Vertexes)
    return dict(Glue_1=both.common(Cyl(60, -50, split)), Glue_2=both.common(Cyl(60, split, 60)))


# ------------------------------------------------------------------------------------------------ the jig
def TongueHole():
    """The top plate's own cross screw hole: 3.8 with a 90 deg roof."""
    r = P["TongueHoleR"]
    h = r * math.sqrt(2)
    c = r / math.sqrt(2)
    z = P["HoleZ"]
    roof = Part.Face(Part.makePolygon([V(-c, -20, z + c), V(0, -20, z + h), V(c, -20, z + c), V(0, -20, z), V(-c, -20, z + c)]))
    return Part.makeCylinder(r, 40, V(0, -20, z), V(0, 1, 0)).fuse(roof.extrude(V(0, 40, 0)))


def Cradle(crownStep=True, seat=None):
    """Floor, six fingers that center foam and disc, and two posts that carry the bar at the head's seat height."""
    z0 = P["FaceZ"]
    zs = P["SeatZ"] if seat is None else seat
    c = Cyl(P["FloorR"], z0 - P["FloorT"], z0).fuse(
        Box(-P["PostX"][1], P["PostX"][1], -P["PostHalf"], P["PostHalf"], z0 - P["FloorT"], z0))
    if crownStep:      # one 0.2 layer: it holds the crowned face up at its edge during the second gluing
        c = c.fuse(Cyl(P["BoreR"] + 0.5, z0, z0 + P["FaceCrown"]).cut(Cyl(P["StepR"], z0 - 1, z0 + 1)))
    R = P["BoreR"]
    bore = Revolve([(0, z0 + P["FaceCrown"]), (R, z0 + P["FaceCrown"]), (R, P["FingerTopZ"] - 1.5),
                    (R + 1.6, P["FingerTopZ"] + 0.1), (0, P["FingerTopZ"] + 0.1)])
    for a in P["FingerAngles"]:
        f = Box(R - 2, R + P["FingerT"], -P["FingerW"] / 2, P["FingerW"] / 2, z0 - 0.5, P["FingerTopZ"]).cut(bore)
        f = f.common(Cyl(R + P["FingerT"], z0 - 1, 60)).cut(Cyl(R - 0.001, z0 - 2, z0 + P["FaceCrown"]))
        f.rotate(V(0, 0, 0), V(0, 0, 1), a)
        c = c.fuse(f)
    g = P["TongueHalf"] + P["BarGap"]
    for s in (1, -1):
        x0, x1 = P["PostX"]
        post = Box(x0, x1, -P["PostHalf"], P["PostHalf"], z0 - 0.5, P["CheekZ"]).cut(
            Box(x0 - 1, P["BarHalf"] + P["BarGap"], -g, g, zs, 60))
        if s < 0:
            post.rotate(V(0, 0, 0), V(0, 0, 1), 180)
        c = c.fuse(post)
    return One(c, "cradle")


def Bar(gripperTop, spots):
    """The head's tongue and boss again, cut from the top plate, on straight ends that rest in the posts."""
    z0, z1 = P["SeatZ"], P["SeatZ"] + P["BarH"]
    core = gripperTop.common(Cyl(P["BossR"] + 0.1, z0, z1))
    b = core.fuse(Box(10.6, P["BarHalf"], -P["TongueHalf"], P["TongueHalf"], z0, z1)).fuse(
        Box(-P["BarHalf"], -10.6, -P["TongueHalf"], P["TongueHalf"], z0, z1))
    for t in AtEars(TongueHole()):
        b = b.cut(t)
    # the vents of the base's glue holes stay open to the air
    for x, y in spots:
        b = b.cut(Cyl(3.4 if math.hypot(x, y) < 0.1 else 2.1, z0 - 1, z1 + 1, x, y))
    return One(b, "bar")


def Cutter():
    """One of the two discs that clamp the foam while a blade runs along both edges."""
    d = Cyl(P["CutterR"], 0, P["CutterT"])
    for a in (0, 90, 180, 270):       # marks for lining up the two discs, and the center
        g = Box(20, 34, -0.5, 0.5, P["CutterT"] - 0.6, P["CutterT"] + 1)
        g.rotate(V(0, 0, 0), V(0, 0, 1), a)
        d = d.cut(g)
    return One(d.cut(Cyl(1.5, -1, 20)), "cutting disc")


# ------------------------------------------------------------------------------------------------ the foot
def NewFoot(foot, step=None):
    """The foot with its lower step cut back; works in any frame whose z runs along the step."""
    step = P["FootStep"] if step is None else step
    f = [q for q in foot.Faces if q.Surface.TypeId == "Part::GeomCylinder" and abs(q.Surface.Radius - P["FootStepOld"]) < 1e-3]
    if len(f) != 1:
        raise RuntimeError("foot: %d faces of r %.1f" % (len(f), P["FootStepOld"]))
    c, b = f[0].Surface.Center, f[0].BoundBox
    if abs(abs(f[0].Surface.Axis.z) - 1) > 1e-9:
        raise RuntimeError("foot: the step's axis is not along z")
    return One(foot.cut(Cyl(step, b.ZMin - 1 if b.ZMin - foot.BoundBox.ZMin < 1e-6 else b.ZMin,
                            b.ZMax + 1 if foot.BoundBox.ZMax - b.ZMax < 1e-6 else b.ZMax, c.x, c.y)), "foot")


# ------------------------------------------------------------------------------------------------ the crown
def FoamMatrix(t, nu, nr=60, nz=24):
    """Axisymmetric linear elastic foam disc, 4-node elements. Returns r nodes, node index function, stiffness."""
    r, z = np.linspace(0, P["FoamR"], nr + 1), np.linspace(0, t, nz + 1)
    ix = lambda i, j: i * (nz + 1) + j
    e = P["FoamE"] / ((1 + nu) * (1 - 2 * nu))
    D = e * np.array([[1 - nu, nu, nu, 0], [nu, 1 - nu, nu, 0], [nu, nu, 1 - nu, 0], [0, 0, 0, (1 - 2 * nu) / 2]])
    g = 1 / math.sqrt(3)
    a, b = r[1] - r[0], z[1] - z[0]
    I, J, K = [], [], []
    for i in range(nr):
        ke = np.zeros((8, 8))
        for s in (-g, g):
            for q in (-g, g):
                n = np.array([(1 - s) * (1 - q), (1 + s) * (1 - q), (1 + s) * (1 + q), (1 - s) * (1 + q)]) / 4
                dr = np.array([-(1 - q), 1 - q, 1 + q, -(1 + q)]) / (2 * a)
                dz = np.array([-(1 - s), -(1 + s), 1 + s, 1 - s]) / (2 * b)
                rr = r[i] + (s + 1) / 2 * a
                B = np.zeros((4, 8))
                B[0, ::2], B[1, 1::2], B[2, ::2], B[3, ::2], B[3, 1::2] = dr, dz, n / rr, dz, dr
                ke += B.T @ D @ B * rr * a * b / 4
        for j in range(nz):
            d = [2 * m + k for m in (ix(i, j), ix(i + 1, j), ix(i + 1, j + 1), ix(i, j + 1)) for k in (0, 1)]
            for p in range(8):
                I += [d[p]] * 8
                J += d
                K += list(ke[p])
    n = 2 * (nr + 1) * (nz + 1)
    return r, ix, nz, sp.csr_matrix((K, (I, J)), shape=(n, n))


def FoamSolve(K, fixed, lu=None):
    """lu: a dict that keeps the factors for the next call with the same fixed freedoms."""
    u = np.zeros(K.shape[0])
    f = np.array(sorted(fixed))
    u[f] = [fixed[k] for k in f]
    free = np.setdiff1d(np.arange(len(u)), f)
    lu = {} if lu is None else lu
    if "lu" not in lu:
        lu["lu"] = spl.splu(K[free][:, free].tocsc())
    u[free] = lu["lu"].solve(-(K @ u)[free])
    return u


def FaceAfterRelease(r, ix, nz, K, u, axis):
    """The glue holds the foam's back where it is; the face comes free. Returns the crown, r 33 against the center."""
    b = dict(axis)
    for i in range(len(r)):
        for k in (0, 1):
            b[2 * ix(i, nz) + k] = u[2 * ix(i, nz) + k]
    v = FoamSolve(K, b)
    w = np.array([v[2 * ix(i, 0) + 1] for i in range(len(r))])
    return w[-1] - w[0]


def CrownFromDisc(t, nu, newton, level=DiscLevel):
    """Foam pressed on the crowned disc by a weight, glue squeezed thin. Returns the face's crown and the least mean
    pressure in any 8 mm wide band (Pa)."""
    r, ix, nz, K = FoamMatrix(t, nu)
    axis = {2 * ix(0, j): 0.0 for j in range(nz + 1)}
    lu = {}

    def Press(d):
        b = dict(axis)
        for i in range(len(r)):
            b[2 * ix(i, 0) + 1] = 0.0
            b[2 * ix(i, nz) + 1] = -d - level(r[i])
        u = FoamSolve(K, b, lu)
        f = K @ u
        return u, np.array([-f[2 * ix(i, nz) + 1] * 2 * math.pi for i in range(len(r))])
    f0, f1 = Press(0.0)[1].sum(), Press(1.0)[1].sum()
    u, f = Press((newton - f0) / (f1 - f0))
    bands = []
    for a in np.arange(0, P["FoamR"] - 7.9, 2.0):
        m = (r >= a) & (r < a + 8)
        bands.append(f[m].sum() / (math.pi * ((a + 8) ** 2 - a ** 2)) * 1e6)
    return FaceAfterRelease(r, ix, nz, K, u, axis), min(bands)


def CrownFromDish(t, nu, dish):
    """Foam held down in a dished floor with liquid glue on its back (no load): what the face keeps."""
    r, ix, nz, K = FoamMatrix(t, nu)
    axis = {2 * ix(0, j): 0.0 for j in range(nz + 1)}
    b = dict(axis)
    for i in range(len(r)):
        b[2 * ix(i, 0) + 1] = dish * (r[i] / P["FoamR"]) ** 2
    return FaceAfterRelease(r, ix, nz, K, FoamSolve(K, b), axis)


# ------------------------------------------------------------------------------------------------ tests
def Clashes(parts, others, limit=0.01):
    """[(part, other, mm3)] for every pair that shares volume."""
    out = []
    for a, s in parts.items():
        for b, t in others.items():
            v = Overlap(s, t)
            if v > limit:
                out.append((a, b, round(v, 2)))
    return out


def InColumn(others, radius, z0, z1, limit=0.001):
    """Parts that enter the cylinder the pad stays inside. None means no vertical move can make them touch."""
    c = Cyl(radius, z0, z1)
    return [(n, round(v, 3)) for n, v in ((n, Overlap(s, c)) for n, s in others.items()) if v > limit]


def Silhouette(shape, heights, z0, z1):
    """The union of the shape's outlines at some heights as a prism from z0 to z1. Pockets are filled; small holes
    right through (the Body's two locating bosses stand in them) stay open."""
    out = None
    for z in heights:
        for w in shape.slice(V(0, 0, 1), z):
            f = Part.Face(w)
            f.translate(V(0, 0, z0 - z))
            s = f.extrude(V(0, 0, z1 - z0))
            out = s if out is None else out.fuse(s)
    for f in shape.Faces:
        s = f.Surface
        if s.TypeId == "Part::GeomCylinder" and abs(s.Axis.z) > 0.999 and s.Radius < 3 and f.BoundBox.ZMax > shape.BoundBox.ZMax - 0.01 \
                and f.BoundBox.ZLength > 3.9:
            out = out.cut(Cyl(s.Radius, z0 - 1, z1 + 1, s.Center.x, s.Center.y))
    return out


def KeyClear(parts, x, y, r=3.0):
    """A 6 mm driver shaft straight up to a top plate screw from below."""
    return Clashes(dict(Key=Cyl(r, -80, 43.4, x, y)), parts)


def Overhang(shape):
    """Area that faces down more than 45 deg from vertical, off the bed. The part is in print orientation."""
    zb, a = shape.BoundBox.ZMin, 0.0
    for f in shape.Faces:
        p, t = f.tessellate(0.1)
        for i, j, k in t:
            n = (p[j] - p[i]).cross(p[k] - p[i])
            if n.Length < 1e-9 or abs(n.z) / n.Length < 0.7:
                continue
            m = (p[i] + p[j] + p[k]) / 3
            if m.z > zb + 0.05 and f.normalAt(*f.Surface.parameter(m)).z < -0.72:
                a += n.Length / 2
    return a


def PrintPose(shape, flip=False):
    s = shape.copy()
    if flip:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    s.translate(V(0, 0, -s.BoundBox.ZMin))
    return s


# ------------------------------------------------------------------------------------------------ main
def Main():
    t0 = time.time()
    head = LoadHead()
    padBase, top = head["Pad_base_v04"], head["Gripper_top_v32"]
    ReadDatum(padBase)
    if PickDisc(FoamT) is None:
        raise SystemExit("FOAM_T %.2f: no backing disc fits. The discs cover %.1f to %.1f." % (FoamT, *FoamRange))
    spots, rim = HoleSpots(padBase)
    pad = Pad(padBase, FoamT)
    glue = Glue(pad)
    cradle, bar, cutter = Cradle(), Bar(top, spots), Cutter()
    feet = {k: NewFoot(head[k]) for k in ("Foot_A", "Foot_B")}
    printFoot = NewFoot(Part.read(FootSource))
    fixed = {n: s for n, s in head.items() if not IsLift(n) and not n.startswith(Replaced) and n not in feet}
    lifted = {n: s for n, s in head.items() if IsLift(n)}
    k, gap = PickDisc(FoamT)

    Say("Foam pad and pusher foot (issue 580): checks. Written by tools/build_foam_pad.py; never edit by hand.")
    Say("Head frame, mm: z 0 at the ring face, up toward the servo. Calculated from CAD; nothing here is measured on parts.")
    Say()
    Say("Input: foam thickness %.2f. Backing disc %s (%.1f thick), second glue line %.2f." % (FoamT, "ABC"[k], P["DiscT"][k], gap))
    Say("Glue: first line about %.1f mL, second about %.1f mL, holes included." % tuple(glue[g].Volume / 1000 for g in ("Glue_1", "Glue_2")))
    Say()

    Say("1. The base keeps today's mounting")
    ears = Box(-40, 40, -20, 20, P["SeatZ"], padBase.BoundBox.ZMax)
    old, new = padBase.common(ears), pad["Base"].common(ears)
    outside = new.cut(old)
    farAdded = outside.cut(Cyl(P["LipTo"] + 0.01, 0, 60)).Volume
    Check(farAdded < 0.01, "ears z %.2f to %.2f: nothing added to Pad_base_v04's outside the centering lips (%.3f mm3)" % (P["SeatZ"], padBase.BoundBox.ZMax, farAdded))
    Control(outside.cut(Cyl(P["BossR"], 0, 60)).Volume < 0.01, "the lips themselves count as added when they are not excluded (%.1f mm3)" % outside.Volume)
    Say("      removed from the ears: %.0f of %.0f mm3 (tongue gap %.2f a side, countersinks, nut pockets, slots)" % (old.cut(new).Volume, old.Volume, P["TongueGap"]))
    seat = [f for f in pad["Base"].Faces if f.Surface.TypeId == "Part::GeomPlane" and abs(f.BoundBox.ZMin - P["SeatZ"]) < 1e-4 and f.BoundBox.ZLength < 1e-4 and f.normalAt(0, 0).z > 0.9]
    tongue = top.common(Box(-31, 31, -5, 5, P["SeatZ"] - 1, P["SeatZ"] + 1))
    Check(len(seat) > 0 and abs(tongue.BoundBox.ZMin - P["SeatZ"]) < 1e-4, "the base's seat and the tongue's underside are both at z %.2f" % P["SeatZ"])
    Say()

    Say("2. Cross screws: 2 x M3 x 30 countersunk (ISO 10642), 2 x M3 nut (ISO 4032)")
    zs = ScrewAxisZ()

    def Droop(earHoleR, earZ):          # how far the base can hang below its seat on a plain screw
        return (earZ + earHoleR) - (zs + P["ScrewD"] / 2)
    plain = Droop(P["EarHoleR"], P["HoleZ"])
    Say("      a plain M3 screw in today's holes lets the pad hang %.2f below its seat; the foam is only 0.4 from the filter" % plain)

    def Held(base, sag, error, pull=P["ScrewPull"]):
        """Is the base held above this sag? Both parts as solids: the tongue's holes `error` lower than drawn, the base
        `sag` low, the screw's cone home in its countersink, and the screw tilted by every angle its nut could take."""
        at = V(P["ScrewX"], 0, 0)
        b = base.translated(V(0, 0, -sag)).common(Box(P["ScrewX"] - 8, P["ScrewX"] + 4.5, -16, 16, P["SeatZ"] - 2, 60))
        t = top.translated(V(0, 0, -error)).common(Box(P["ScrewX"] - 5, P["ScrewX"] + 5, -5, 5, P["SeatZ"] - 2, 47))
        home = P["SinkLand"] + (P["SinkD"] - P["ScrewHeadD"]) / 2 - P["ScrewLand"]
        axis = zs - pull - sag
        y0 = -P["EarY"] + home + P["ScrewLand"]        # where the cone starts: the screw tilts about it
        # the least tilt that lifts the screw off the tongue's near edge lifts the nut least: more tilt only helps to hold
        need = math.degrees(math.atan2(max(0.0, zs - error - axis), -P["TongueHalf"] - y0))
        for tilt in (0.0, need, need + 0.05, need + 0.2, need + 0.5, need + 1.0):
            lean = math.sin(math.radians(tilt))
            screw = CrossScrew(axis, -home).translated(V(P["ScrewX"], -P["ScrewHeadD"] / 2 * lean, 0))    # a tilted cone sits
            nut = Hex(P["NutAF"], P["NutH"], axis, P["NutPocketY"]).translated(V(P["ScrewX"], P["NutAF"] / math.sqrt(3) * lean, 0))
            for q in (screw, nut):                                                                       # this far out
                q.rotate(V(P["ScrewX"], y0, axis), V(1, 0, 0), tilt)
            if Overlap(screw, t) < 0.02 and Overlap(screw, b) < 0.02 and Overlap(nut, b) < 0.02:
                return False
        return True
    e = P["HoleError"]
    Check(Held(pad["Base"], 0.05, e) and Held(pad["Base"], 0.05, 0.0), "tight screws hold the base within 0.05 of its seat, with the tongue's holes as drawn and %.2f low, however the screw tilts" % e)
    Control(Held(pad["Base"], 0.05, 0.40), "holes 0.40 low: the base can sag")
    Control(Held(Base(padBase, spots, rim, None, -0.30), 0.05, e), "a nut pocket with 0.45 more room above the nut")
    Control(Held(Base(padBase, spots, rim, 0.0), 0.05, e, 0.0), "a countersink that is not set low")
    ends = max(OuterR(pad[n]) for n in ("CrossScrew_1", "CrossScrew_2", "CrossNut_1", "CrossNut_2"))
    wall = InnerR(head["Body"], 45.0)
    Check(ends < wall - 1.0, "screws and nuts reach r %.2f, the Body's wall at the ears is r %.2f" % (ends, wall))
    capHead = math.hypot(P["ScrewX"] + 2.75, 15.0 + 3.0 + 0.5)
    Control(capHead < wall - 1.0, "a socket head screw with a washer on the ear reaches r %.2f" % capHead)
    grip = P["NutH"] - max(0.0, P["NutPocketY"] + P["NutH"] - pad["CrossScrew_1"].BoundBox.YMax)
    Check(grip >= P["NutH"] - 1e-6, "the screw passes the whole nut (%.2f of %.2f)" % (grip, P["NutH"]))
    out = 60.0
    keys = {n: s for n, s in zip(("Key_1", "Key_2"), AtEars(Part.makeCylinder(2.0, out, V(0, -P["EarY"] - 0.6, zs), V(0, -1, 0))))}
    held = dict(Base=pad["Base"], Top=top)
    Check(not Clashes(keys, held), "a 2 mm key reaches both screws from the side with the top plate lowered")
    low = {n: s.translated(V(0, 0, 7)) for n, s in keys.items()}
    Control(not Clashes(low, held), "the same key 7 mm higher runs into the top plate")
    Say()

    Say("3. No overlap in the head, at rest")
    rest = Clashes(pad, dict(fixed, **feet), 0.1)      # the seat's two planes differ by 3e-5 in the head model
    Check(not rest, "base, disc, foam, screws and nuts against the %d other head parts: %s" % (len(fixed) + 2, rest or "none"))
    inside = [(a, b, round(Overlap(pad[a], pad[b]), 3)) for a in pad for b in pad if a < b and Overlap(pad[a], pad[b]) > 0.01
              and not {a, b} <= {"Base", "CrossScrew_1", "CrossScrew_2"}]
    Check(not inside, "among themselves: %s" % (inside or "none"))
    press = max(Overlap(pad["Base"], pad[n]) for n in ("CrossScrew_1", "CrossScrew_2"))
    Check(press < 0.5, "each screw's cone only touches its countersink (%.3f mm3 shared)" % press)
    Control(not Clashes({"Base": pad["Base"].translated(V(3, 0, 0))}, fixed), "the base moved 3.0 in x hits the head")
    Say()

    Say("4. No overlap while the ring lifts (any height), and on the way out")
    reach = max(OuterR(pad[n]) for n in pad)
    col = reach + 0.2
    outer = {n: s for n, s in lifted.items() if n not in ("RMR_Mask", "RMR_Filter", "RMR_CntFilm")}
    hit = InColumn(outer, col, -60, 60)
    Check(not hit, "the pad stays inside r %.2f; of the %d parts that lift with the ring, none comes inside r %.2f: %s" % (reach, len(outer), col, hit or "none"))
    Control(not InColumn(outer, 40.0, -60, 60), "a pad of r 40 meets the cartridge's r 39 lip")
    hung = ("Leg_", "Magnet_kc1_leg", "M3x30_leg")
    ringSet = {n: s for n, s in lifted.items() if not n.startswith("RMR_")}
    legs = {n: s for n, s in fixed.items() if n.startswith(hung[:2])}
    stay = {n: s for n, s in dict(fixed, **feet, **pad).items() if not n.startswith(hung)}

    def Lower(moving, still):
        return [(z, a, b, v) for z in (1, 3, 5, 8, 12, 20, 30) for a, b, v in Clashes({n: s.translated(V(0, 0, -z)) for n, s in moving.items()}, still)]
    fit = max([v for a, b, v in Clashes(legs, stay)] + [0.0])      # the legs' own snug fit in the Body, as imported
    hit = [h for h in Lower(dict(ringSet, **legs), stay) if h[3] > fit + 0.05]
    Check(not hit, "ring and legs lowered together 1 to 30, pad and feet on, the 3 leg screws out: %s (the legs' fit in the Body, %.2f mm3 at rest, left out)" % (hit or "nothing in the way", fit))
    Control(not Lower(dict(Ring_proposal=ringSet["Ring_proposal"]), dict(stay, **legs)), "the ring alone, legs on: it hangs on their hooks")
    keyAt = [head["M3x30_leg_%d" % i].BoundBox.Center for i in range(3)]
    under = dict(stay, **ringSet, **legs)
    hit = [c for q in keyAt for c in Clashes(dict(Key=Cyl(1.5, -80, 26.5, q.x, q.y)), under)]
    Check(not hit, "a 3 mm key reaches the 3 leg screws from below with the ring on: %s" % (hit or "clear"))
    Control(not Clashes(dict(Key=Cyl(1.5, -80, 26.5, keyAt[0].x * 0.8, keyAt[0].y * 0.8)), under), "the same key 14 mm further in")
    down = {n: s for n, s in dict(fixed, **feet).items() if n != "Gripper_top_v32" and not n.startswith(PlateScrews)}
    hit = InColumn(down, col, -120, padBase.BoundBox.ZMax)
    Check(not hit, "then the top plate: ring off, feet on, nothing in the pad's column: %s" % (hit or "none"))
    Control(not InColumn(down, 39.0, -120, padBase.BoundBox.ZMax), "a pad that is r 39 up to its ears would touch the Body")
    zt = top.BoundBox
    shade = Silhouette(top, (47.5, 48.5, 49.5, 50.5), -120, zt.ZMax - 4.0)
    hit = Clashes(dict(TopPlate=shade), down)
    Check(not hit, "the top plate's outline swept down 160: %s. The glued feet stay on" % (hit or "none"))
    drops = [0.5, 2, 4, 6, 8, 10, 13, 17, 22, 30, 40, 60]

    def Drop(x):
        solid = dict(TopPlate=top, **{n: s for n, s in pad.items() if n != "Foam"})
        out = []
        for z in drops:
            out += [(z, a, b) for a, b, v in Clashes({n: s.translated(V(x, 0, -z)) for n, s in solid.items()}, down)]
        return out
    hit = Drop(0.0)
    Check(not hit, "the real top plate with the pad on it, lowered in %d steps from %.1f to %.0f: %s" % (len(drops), drops[0], drops[-1], hit or "touches nothing"))
    drops = [5, 20]
    Control(not Drop(8.0), "the same 8 mm to one side")
    Control(not Clashes(dict(TopPlate=shade.translated(V(0, 8, 0))), down), "the same outline 8 mm to one side hits")
    Say()

    Say("5. Key access to the two M3 x 30 screws of the top plate, from below, ring off")
    below = dict(down, **pad)
    spotsKey = [(head[n].BoundBox.Center.x, head[n].BoundBox.Center.y) for n in ("M3x30_gt_0", "M3x30_gt_1")]
    for x, y in spotsKey:
        hit = KeyClear(below, x, y)
        Check(not hit, "a 6 mm shaft at (%.1f, %.1f): %s" % (x, y, hit or "clear"))
    Control(not KeyClear(below, spotsKey[0][0] - 9, spotsKey[0][1]), "the same shaft 9 mm further in runs into the pad")
    Say()

    Say("6. The foam's edge, worst corner, all errors added")
    sides = math.hypot(P["LipGap"] * P["LipTo"] / math.sqrt(P["LipTo"] ** 2 - P["TongueHalf"] ** 2), P["TongueGap"])
    barPlay = math.hypot(P["BarGap"], P["BarGap"])

    def Edge(bore):
        return bore + sides + sides + barPlay
    edge = Edge(P["BoreR"])
    Say("      a foam disc over r %.2f must be trimmed, not forced into the jig: forced in, it springs back out past the rim" % P["BoreR"])
    Say("      jig bore %.2f, base on the jig's bar %.2f, bar in the posts %.2f, base on the head %.2f: edge within r %.2f" % (P["BoreR"], sides, barPlay, sides, edge))
    film = head["RMR_Mask"].BoundBox.ZMin + 0.115
    rimR = InnerR(head["RMR_Mask"], film)
    Check(edge + Tol["RingPlay"] < rimR, "stencil's thick rim at r %.2f: %.2f left with the ring %.2f off center" % (rimR, rimR - edge - Tol["RingPlay"], Tol["RingPlay"]))
    Control(Edge(37.0) + Tol["RingPlay"] < rimR, "a foam disc of r 37.0")
    lip = min(InnerR(head["RMR_Collar"], -4.7), InnerR(head["RMR_Body"], -3.0))
    left = lip - edge - Tol["PlateCenter"]
    Check(left > 1.0, "cartridge lip at r %.2f: %.2f left for the head's own error at a pick, after the plate's %.2f" % (lip, left, Tol["PlateCenter"]))
    Control(lip - Edge(40.0) - Tol["PlateCenter"] > 1.0, "today's r 40 pad")
    corner = 33.3
    least = P["FoamCut"][0] - (P["BoreR"] - P["FoamCut"][0]) - 2 * sides - barPlay - Tol["RingPlay"]
    Check(least > corner + 0.5, "smallest disc, fully to one side: still %.2f past the stencil's corners at r %.1f" % (least - corner, corner))
    Control(least - 1.0 > corner + 0.5, "a disc cut 1.0 smaller")
    Say()

    Say("7. Face height over the foam's tolerance, and the crown")

    def Height(t, disc=None):
        """(face height, second glue line) measured on the solids."""
        k = disc if disc is not None else (PickDisc(t) or (None,))[0]
        if k is None:
            return None
        d = Disc(P["DiscT"][k], P["FaceZ"] + t + P["Glue1"], spots, rim)
        return Foam(t).BoundBox.ZMin, pad["Base"].BoundBox.ZMin - d.BoundBox.ZMax, "ABC"[k]

    def Good(h):
        return h is not None and abs(h[0] - P["FaceZ"]) < 1e-3 and P["Glue2"][0] - 1e-6 <= h[1] <= P["Glue2"][1] + 1e-6
    for t in (FoamRange[0], 24.5, 25.4, 26.1, FoamRange[1]):
        h = Height(t)
        Check(Good(h), "foam %.1f: disc %s leaves a second glue line of %.2f (0.40 to 2.00) with the face at z %.2f" % (t, h[2], h[1], h[0]))
    Control(Good(Height(28.0)), "foam 28.0: no disc fits")
    Control(Good(Height(FoamRange[1], 1)), "foam %.1f on disc B" % FoamRange[1])
    ranges = ["%s %.2f to %.2f" % ("ABC"[i], P["PlateZ"] - P["FaceZ"] - P["Glue1"] - d - P["Glue2"][1], P["PlateZ"] - P["FaceZ"] - P["Glue1"] - d - P["Glue2"][0]) for i, d in enumerate(P["DiscT"])]
    Say("      the face's height itself is set by the jig: section 8")
    for i, d in enumerate(P["DiscT"]):
        t = P["PlateZ"] - P["FaceZ"] - P["Glue1"] - d - 1.2
        g = Glue(dict(Foam=Foam(t), Disc=Disc(d, P["FaceZ"] + t + P["Glue1"], spots, rim), Base=pad["Base"]))
        Say("      glue with disc %s: first %.1f mL; second %.1f mL at a gap of 1.2, and 4.1 mL more or less for each 1.0 of gap" % ("ABC"[i], g["Glue_1"].Volume / 1000, g["Glue_2"].Volume / 1000))
    Say("      foam thickness each disc takes: " + ", ".join(ranges))
    crowns, least = [], 1e9
    for t in (FoamRange[0], FoamRange[1]):
        for nu in (0.1, 0.3):
            for n in P["GlueWeightN"]:
                c, p = CrownFromDisc(t, nu, n)
                crowns.append(c)
                least = min(least, p)
    low, high = 0.10, 0.25          # over 0.25 the stencil's corners press too little at 1.7 of lift (head lead's model)
    load = "%.0f to %.0f N while gluing, foam %.1f to %.1f, Poisson 0.1 to 0.3" % (*P["GlueWeightN"], *FoamRange)
    Check(max(crowns) <= high, "crown in the face at most %.2f: %.2f to %.2f (%s)" % (high, min(crowns), max(crowns), load))
    deep = CrownFromDisc(25.4, 0.2, 8.0, lambda r: 2 * P["DiscCrown"] * (1 - (r / P["FoamR"]) ** 2))[0]
    Control(deep <= high, "a disc crowned twice as much leaves %.2f" % deep)
    Check(min(crowns) >= low, "the disc really gives a crown: at least %.2f" % min(crowns))
    dish = CrownFromDish(25.4, 0.2, 0.20)
    Control(dish >= low, "a jig floor dished 0.20 with liquid glue leaves %.2f" % dish)
    Control(CrownFromDisc(25.4, 0.2, 8.0, lambda r: 0.0)[0] >= low, "a flat disc")
    Say("      a finished pad is good with 0 to 0.25: a flat face presses the corners too; the crown is there to let air out")
    Check(least > 0, "the foam bears on the disc everywhere: least mean pressure in any 8 mm band %.0f Pa" % least)
    lowP = CrownFromDisc(FoamRange[0], 0.2, 1.0)[1]
    Control(lowP > 0, "1 N is too little: %.0f Pa in the slackest band (a gap)" % lowP)
    Say()

    Say("8. The jig")
    inJig = dict(Base=pad["Base"], Disc=pad["Disc"], Foam=pad["Foam"], CrossScrew_1=pad["CrossScrew_1"], CrossScrew_2=pad["CrossScrew_2"], CrossNut_1=pad["CrossNut_1"], CrossNut_2=pad["CrossNut_2"])

    def JigClash(c, b):
        return Clashes(inJig, dict(Cradle=c, Bar=b), 0.1) + Clashes(dict(Bar=b), dict(Cradle=c))
    flat = Cradle(crownStep=False)
    inJig["Foam"] = pad["Foam"].common(Cyl(P["BoreR"], -20, 60))
    hit = JigClash(flat, bar)
    Check(not hit, "pad, bar and cradle: %s (the foam as cut to the bore, the floor without its step)" % (hit or "no overlap"))
    Control(not JigClash(flat.translated(V(0, 0, 0.5)), bar), "the cradle 0.5 higher")
    solids = {n: s for n, s in inJig.items() if n != "Foam"}
    hit = Clashes(solids, dict(Cradle=cradle))
    Check(not hit, "base, disc and screws against the cradle as printed: %s" % (hit or "no overlap"))
    deep = P["FaceCrown"] * (1 - (P["StepR"] / P["FoamR"]) ** 2)
    Check(deep <= 0.101, "the floor's 0.2 step from r %.1f meets a face of crown 0.20 within %.2f everywhere" % (P["StepR"], deep))
    Control(P["FaceCrown"] * (1 - (10.0 / P["FoamR"]) ** 2) <= 0.101, "the step from r 10")

    def SeatHeight(c):
        """From the floor's center to the posts' tops, on the solid."""
        line = lambda x: c.common(Part.makeLine(V(x, 0, -60), V(x, 0, 60))).BoundBox.ZMax
        return line(50.0) - line(1.0), line(-50.0) - line(1.0)
    want = P["SeatZ"] - P["FaceZ"]
    h = SeatHeight(cradle)
    Check(max(abs(q - want) for q in h) < 1e-3, "posts' tops %.2f and %.2f above the floor's center; the head needs %.2f" % (h[0], h[1], want))
    Control(max(abs(q - want) for q in SeatHeight(Cradle(seat=P["SeatZ"] - 0.2))) < 1e-3, "posts 0.2 short")
    core = Box(-27, 27, -30, 30, P["SeatZ"], P["SeatZ"] + P["BarH"])
    q = bar.common(core)
    full = top.fuse(Box(-39, 39, -5, 5, 0, 60))
    grown = q.Volume - Overlap(q, full)
    hole = AtEars(TongueHole())[0]
    Check(grown < 0.01 and Overlap(hole, top) < 0.05, "the bar is the top plate's own boss and tongue, and its screw holes match (%.3f mm3 off)" % Overlap(hole, top))
    Control(Overlap(hole.translated(V(0.3, 0, 0)), top) < 0.05, "a screw hole 0.3 off")

    def Blocked(b):
        return [s for s in spots if Overlap(b, Cyl(0.8, P["SeatZ"] + 0.1, 46, *s)) > 0.01]
    Check(not Blocked(bar), "every vent under the bar is open")
    Control(not Blocked(top), "the head's own top plate covers them")
    closed = [s for s in spots if padBase.isInside(V(s[0], s[1], P["SeatZ"] + 2.0), 1e-3, True)]

    def SideVents(b):
        return sum(1 for x, y in closed if not b.common(Part.makeLine(V(x, y, P["CutZ"] + 1.6), V(x * 1.6, y * 1.6, P["CutZ"] + 1.6))).Edges)
    Check(len(closed) == 4 and SideVents(pad["Base"]) == 4, "the 4 holes that the ears cover vent through the column's side")
    Control(SideVents(padBase) == 4, "today's base has no side vents")
    Say()

    Say("9. Printing: no supports, 256 mm bed")
    kept = Overhang(PrintPose(padBase.common(Box(-60, 60, -60, 60, P["CutZ"], 60)).fuse(Cyl(P["PlateR"], P["PlateZ"], P["CutZ"]))))
    prints = {
        "9-11_Foam_pad_base_v01_1pcs_N0.4_PETG": (PrintPose(pad["Base"]), 130.0 + kept),
        "9-14_Foam_pad_jig_cradle_v01_1pcs_N0.4_PETG": (PrintPose(cradle), 1.0),
        "9-15_Foam_pad_jig_bar_v01_1pcs_N0.4_PETG": (PrintPose(bar), 30.0),
        "9-16_Foam_cutting_disc_v01_2pcs_N0.4_PETG": (PrintPose(cutter), 1.0),
    }
    for i, d in enumerate(P["DiscT"]):
        prints["9-12_Foam_pad_disc_%s_%.1fmm_v01_1pcs_N0.4_PETG" % ("ABC"[i], d)] = (PrintPose(Disc(d, 0.0, spots, rim), True), 1.0)
    for n, (s, lim) in prints.items():
        b, a = s.BoundBox, Overhang(s)
        Check(max(b.XLength, b.YLength, b.ZLength) < P["Bed"] and a < lim, "%s: %.1f x %.1f x %.1f, %.0f mm2 steeper than 45 deg (limit %.0f)" % (n, b.XLength, b.YLength, b.ZLength, a, lim))
    a = Overhang(PrintPose(pad["Base"], True))
    Control(a < 130.0 + kept, "the base printed ears down: %.0f mm2" % a)
    Say("      base: %.0f mm2 are the fillets under today's ears, kept as they are; 130 is for the tops of the vents, nut pockets and cross holes, all under 6 wide" % kept)
    Say()

    Say("10. The pusher foot 2-11P, lower step r %.1f instead of %.1f" % (P["FootStep"], P["FootStepOld"]))
    for n in feet:
        o, f = head[n], feet[n]
        Check(f.cut(o).Volume < 1e-3, "%s: the new foot lies wholly inside the old one, so slot, rod socket and upper step are unchanged (%.0f mm3 removed)" % (n, o.Volume - f.Volume))
    Control(head["Foot_A"].cut(feet["Foot_A"]).Volume < 1e-3, "the old foot does not lie inside the new one")
    Check(abs(printFoot.Volume - feet["Foot_A"].Volume) < 0.05 and abs(printFoot.BoundBox.ZLength - feet["Foot_A"].BoundBox.ZLength) < 1e-3, "print file and head model agree: %.2f and %.2f mm3" % (printFoot.Volume, feet["Foot_A"].Volume))
    Control(abs(Part.read(FootSource).Solids[0].Volume - feet["Foot_A"].Volume) < 0.05, "today's print file")
    ring = head["Ring_proposal"]
    lifts = (0.0, 1.0, 2.1, 2.6, 3.4)
    hit = [(n, z) for n in feet for z in lifts if Overlap(feet[n], ring.translated(V(0, 0, z))) > 0.01]
    Check(not hit, "in the ring's slots at lifts %s: %s" % (", ".join("%.1f" % z for z in lifts), hit or "clear"))
    turned = feet["Foot_A"].copy()
    turned.rotate(V(0, 0, 0), V(0, 0, 1), 2.0)
    Control(Overlap(turned, ring) < 0.01, "a foot turned 2 deg")
    plateR = OuterR(head["RMR_Plate"])
    budget = Tol["PlateCenter"] + Tol["RingPlay"] + Tol["FootFit"]

    def Room(step):
        return step - plateR - budget
    Check(Room(P["FootStep"]) > 0.15, "clear of the steel plate (r %.1f) by %.2f with it %.2f, the ring %.2f and the foot %.2f off, all one way" % (plateR, Room(P["FootStep"]), Tol["PlateCenter"], Tol["RingPlay"], Tol["FootFit"]))
    Control(Room(P["FootStepOld"]) > 0.15, "today's step: %.2f" % Room(P["FootStepOld"]))

    def Landing(foot, dx=0.0, dy=0.0):
        """Contact area on the mask's push flange, from a 0.05 deep press."""
        z = foot.BoundBox.ZMin
        m = head["RMR_Mask"].common(Box(-80, 80, -80, 80, -6, 0.0)).translated(V(dx, dy, 0))
        s = foot.common(Cyl(80, z, z + 0.05))
        s.translate(V(0, 0, MaskTop - z - 0.05))
        return s.common(m).Volume / 0.05
    ringTop = [f for f in head["RMR_Mask"].Faces if f.Surface.TypeId == "Part::GeomPlane" and f.normalAt(0, 0).z > 0.9 and f.isInside(V(57.5 * math.cos(math.radians(45)), 57.5 * math.sin(math.radians(45)), f.BoundBox.ZMax), 1e-3, True)]
    MaskTop = max(f.BoundBox.ZMax for f in ringTop)
    areas = [Landing(feet[n]) for n in ("Foot_A", "Foot_B")]
    a = math.radians(41.0)
    shifted = [Landing(feet["Foot_A"], s * Tol["RingPlay"] * math.cos(a), s * Tol["RingPlay"] * math.sin(a)) for s in (1, -1)]
    Check(min(areas + shifted) > 25.0, "lands on the mask's flange (top at z %.2f): %.1f and %.1f mm2 centered, %.1f at worst with the ring %.2f off" % (MaskTop, areas[0], areas[1], min(shifted), Tol["RingPlay"]))
    Control(Landing(NewFoot(head["Foot_A"], 57.6)) > 25.0, "a step at r 57.6")
    Say("      today's foot lands on %.1f mm2. Mask as in the head model, without the leg recess of issue 573, which takes about 3 deg off one foot" % Landing(head["Foot_A"]))
    Say()
    Say("%d checks and controls, %d failed" % (sum(1 for s in Lines if s[:4] in ("PASS", "FAIL")), len(Failed)))
    print("time %.0f s" % (time.time() - t0))
    if Failed:
        print("NOT WRITTEN: " + "; ".join(Failed))
        return 1
    if os.environ.get("FOAM_CHECK"):
        return 0
    Write(pad, glue, cradle, bar, cutter, prints, feet, printFoot, top)
    return 0


def Write(pad, glue, cradle, bar, cutter, prints, feet, printFoot, top):
    for d in (PadDir, FootDir):
        os.makedirs(d, exist_ok=True)
    for n, (s, _) in prints.items():
        s.exportStep(os.path.join(PadDir, n + ".step"))
    printFoot.exportStep(os.path.join(FootDir, FootFile))
    doc = FreeCAD.newDocument("FoamPad")

    def Group(name, parts, move=V(0, 0, 0)):
        g = doc.addObject("App::DocumentObjectGroup", name)
        for n, s in parts.items():
            o = doc.addObject("Part::Feature", n if doc.getObject(n) is None else name + "_" + n)
            o.Label = o.Name
            o.Shape = s.translated(move)
            g.addObject(o)
    Group("On_the_head", dict(pad, **glue, Top_plate_2_04_ref=top, **feet))
    jig = dict(pad, **glue, Cradle=cradle, Bar=bar)
    Group("In_the_jig", {"Jig_" + n: s for n, s in jig.items()}, V(160, 0, 0))
    Group("Cutting", {"Cutter_lower": cutter, "Cutter_upper": cutter.translated(V(0, 0, P["CutterT"] + FoamT))}, V(300, 0, 0))
    doc.recompute()
    model = os.path.join(PadDir, Stem + ".FCStd")
    if os.path.exists(model):          # else FreeCAD leaves a .FCBak beside it
        os.remove(model)
    doc.saveAs(model)
    Part.makeCompound(list(pad.values()) + list(glue.values())).exportStep(os.path.join(PadDir, Stem + "_assembly.step"))
    with open(os.path.join(PadDir, Stem + "_checks.txt"), "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(Lines) + "\n")
    print("written to %s and %s" % (PadDir, FootDir))


Code = Main()
sys.stdout.flush()
os._exit(Code)
