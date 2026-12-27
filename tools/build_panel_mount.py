# Builds the sliding mount of the operator panel (issue 438): the panel hangs at the right front corner of the gantry and
# slides 225 mm to the left along the front top member. Four M5 screws lock it, all with one 4 mm hex key.
#
# Frame: X to the right, Y toward the back, Z = h above the bench. The front faces of the gantry's front members are at
# Y -20. D is how far the panel stands to the left of its right end (0 to 225).
#
# What holds what:
#   uprights      two 2020 bars on the front faces of the front top and front middle members
#   crossbars     two 2020 bars between them, at the heights of the tilt mount's two holes
#   hangers       aluminum angle on each upright's back slot. It rests on top of the top member, so the panel hangs there even
#                 with all four lock screws loose. Lock screws 1 and 2 go down through it into the member's top slot.
#   foot screws   lock screws 3 and 4, from the front through a steel pad and the upright into the middle member's front slot.
#                 The left one carries the push on the E-stop, so its nut is a steel bar 30 long.
#   tilt mount    Peerless PT630, the version of sheet LIT-1284 rev 1 (2019). The older version (LIT-0574, 2011) has another
#                 wall plate and does not fit these crossbars.
#   plug carrier  a print on the middle member's bottom slot. It does not move. The uprights pass over it.
#
# NOT FOR CUTTING. The numbers in Assumed below are not measured. The front middle member still has to be raised to h 335.
#
# Run with FreeCAD's console, headless:   freecadcmd tools/build_panel_mount.py
#   RMR_CHECK=1        build and check only, write nothing
#   RMR_CAD_OUT=<dir>  write there instead of CAD/13_control_box
#   RMR_SCENE_OUT=<dir>  also write scene_D<n>.FCStd with the panel and the front of the gantry, for pictures
# It writes 13-30_Operator_panel_mount_v01 (.FCStd, .step, _checks.txt) and the print 13-31. If a check fails it writes
# nothing and exits with 1. tools/draw_operator_panel_assembly.py imports this file without FreeCAD for its numbers.

import math
import os
import sys

try:
    import FreeCAD
    import Part
    V = FreeCAD.Vector
except ImportError:                 # the drawing script needs only the numbers
    FreeCAD = Part = V = None

try:
    Here = os.path.dirname(os.path.abspath(__file__))
except NameError:
    Here = os.path.join(os.getcwd(), "tools")
Root = os.path.dirname(Here)
if Here not in sys.path:
    sys.path.insert(0, Here)
sys.dont_write_bytecode = True
import draw_wiring as W  # noqa: E402

Stem = "13-30_Operator_panel_mount_v01"
CarrierFile = "13-31_Operator_panel_plug_carrier_v01_1pcs_N0.4_PETG.step"
OutDir = os.environ.get("RMR_CAD_OUT") or os.path.join(Root, "CAD", "13_control_box")

# ------------------------------------------------------------------------------------------ inputs
# Every number that nobody has measured on the real part, in one place: value, where it comes from, what to do.
Assumed = {
    "MiddleTopH": (W.Frame + W.GantryMidGap + W.Frame, "front middle member raised to h 335 to 355 (ADR-0015); today it is "
                   "lower", "raise it, then measure"),
    "CornerPlateX": (831.6, "left edge of the frame's right front corner plate, from photos", "measure"),
    "MemberX": ((-168.2, 873.6), "the front members' ends, from the scan (18-01)", "not critical"),
    "BracketHoleIn": (W.BracketHoleIn, "hole of the kit's cast bracket from its inside corner; only for the test that "
                      "rules it out", "not used"),
    "LightD": (70.0, "the status light's foot, larger than the usual 50 to 60", "measure the light"),
    "LightH": (334.0, "the status light's height", "measure the light"),
    "PlugLargeD": (20.0, "GX16 inline pair, outside", "measure the first pair"),
    "PlugLargeL": (65.0, "GX16 inline pair, mated, without strain reliefs", "measure the first pair"),
    "PlugSmallD": (16.0, "GX12 inline pair, outside", "measure the first pair"),
    "PlugSmallL": (55.0, "GX12 inline pair, mated, without strain reliefs", "measure the first pair"),
    "PlugCableD": (7.5, "the thickest cable at the plugs, 5 x 22 AWG continuous flex", "measure them"),
    "KitNut": ((10.0, 10.0, 3.2), "the bracket kit's slide-in M5 nut: width, length, thickness", "measure one"),
    "DropNut": ((8.0, 12.0, 3.8), "drop-in M5 nut for the top member's top slot, whose ends are closed: width, length, thickness. "
                "Such nuts sit loose in this rail until they are tight", "try one first, then measure it"),
    "Torque": (2.0, "tightening torque of the four lock screws, Nm", "bench test"),
    "Friction": (0.2, "friction of screw threads and of aluminum on aluminum", "bench test"),
    "PushN": (200.0, "a hard hit on the E-stop, N", "-"),
    "MassKg": (4.8, "panel, mount and status light", "weigh the panel"),
}


def A(name):
    return Assumed[name][0]


# The PT630, sheet LIT-1284 rev 1. "print" is printed on the sheet, "scaled" is read off its line drawing by the printed
# sizes (good to about 0.5). Heights w count from the pivot, distances v from the back of the wall plate.
Pt = {
    "WallH": (89.0, "print"), "WallW": (82.0, "scaled"), "WallT": (2.2, "scaled"),
    "WallTopW": (76.3, "scaled"), "HoleTopW": (63.6, "scaled"), "HoleLowW": (0.2, "scaled"),
    "HoleD": (7.3, "scaled"), "SlotL": (18.3, "scaled"),
    "AdapterS": (114.3, "print"), "Vesa": (100.0, "print"), "AdapterT": (2.1, "scaled"), "AdapterW": (29.1, "scaled"),
    "FlangeX": (41.8, "scaled"), "FlangeT": (1.9, "scaled"),
    "Depth": (51.05, "print"), "PivotV": (38.1, "scaled"),
    "UpperV": (35.9, "scaled"), "UpperW": (48.0, "scaled"),
    "HeadX": (51.8, "scaled"), "NutX": (34.0, "scaled"), "HeadD": (11.0, "scaled"), "HandleX": (81.3, "scaled"), "HubD": (16.1, "scaled"),
    "LeverL": (46.6, "scaled"), "LeverW": (10.5, "scaled"),
    "TiltUp": (5.0, "print"), "TiltDown": (15.0, "print"),
}


def P(name):
    return Pt[name][0]


# ------------------------------------------------------------------------------------------ the design
S20 = W.Frame                               # 2020
Travel = 225.0                              # farther left the status light meets storage cassette B on its way out
Stations = (0.0, 125.0, 225.0)
PanelX, PanelH, Tilt = 816.0, 500.0, 5.0     # the panel's middle at the right end
FrontY = -S20                               # front faces of the gantry's front members
UpY = (FrontY - S20, FrontY)                # the uprights
UpX = (658.0, 816.0)                        # their center lines at D 0
UpH = (336.0, 566.0)
TopH = W.GantryTopH + S20                   # top face of the front top member, 420
MidH = (A("MiddleTopH") - S20, A("MiddleTopH"))
HoleH = 463.0                               # lower hole of the tilt mount = center line of the low crossbar
PivotH = HoleH - P("HoleLowW")
CrossH = (HoleH, PivotH + P("HoleTopW"))    # center lines of the crossbars
ExtraHoleX = -27.0                          # two holes drilled in the wall plate, onto the crossbars
FootH = 345.0                               # center line of the middle member
PadS, PadHt, PadT = 20.0, 18.0, 5.0         # steel pad under a foot screw's head
AngleLeg, AngleT, AngleL = 25.4, 3.175, 20.0   # 1 x 1 x 1/8 in aluminum angle with sharp corners
HangerUpHole = 17.0                         # hole of the leg on the upright, above the member's top
HangerFlat = 20.0                           # the leg on the member is cut to the member's width
LockHole = 6.0                              # in the leg on the member: the screw passes the button head only when pushed back
LongNut = (10.0, 30.0, 3.0)                 # width, length, thickness: steel bar, tapped M5 in the middle
StopX = 418.0                               # left stop: a washer 10 across under an M5 screw

# plug carrier
CarX = (567.0, 659.0)                       # with the panel at the left end, foot screw 4 stands between plugs 1 and 2
CarLowH = 329.0                             # nothing of the mount is lower: the box needs h 321 on its way out
BoxOutH = 321.0
ShelfT, SeatT = 5.0, 6.0                    # under the uprights; under the member
SeatY = FrontY + 1.0                        # the thicker seat starts behind the uprights
PlateY = (-64.0, -60.0)
PlateH = (354.0, 404.0)
LegX = ((567.0, 573.0), (640.0, 646.0))
LegY = (-64.0, -52.0)
CarScrewX = (581.0, 645.0)
CarSink = 0.7                               # countersunk heads this far below the face
PlugPitch = 22.0
PlugX = [(CarX[0] + CarX[1]) / 2 + (i - 1.5) * PlugPitch for i in range(4)]
Plugs = [("status light, 24 V", "GX16, 8 pins", "Large"), ("status light, signals", "GX12, 5 pins", "Small"),
         ("E-stop loop", "GX16, 9 pins", "Large"), ("5 V feed", "type open", "Large")]
PlugH = PlateH[0] - 5.0                      # lower ends of the plugs: just above the foot screws' key, for the bend over them
Notch = (606.0, 632.0, -50.0)               # X, X, Y: in the shelf, for the cables without a plug pair here (USB, screen)
ThroughD = 8.0                              # room for them, between the plate and the foot screws' heads

# The cables from the plugs to a tie on the high crossbar. The plugs stand still and the tie slides, so each cable lies in a
# rolling loop: to the left on a low lane, round a U and back to the right on a high lane. The U moves half as far as the panel,
# and the cable keeps its length. X of the U's middle at D 0, lane Y, low lane h, high lane h.
TieX = 700.0                                # at D 0
ThroughY = PlateY[1] + ThroughD / 2 + 0.5   # behind the plate, up to the pads' top
Loops = [("status light, 24 V", 548.0, -75.1, 444.0, 504.0), ("status light, signals", 548.0, -66.0, 444.0, 504.0),
         ("E-stop loop", 576.0, -57.5, 444.0, 504.0), ("5 V feed", 576.0, -49.0, 444.0, 504.0),
         ("Mega USB", 576.0, -52.5, 392.0, 531.0), ("sensor hub USB", 576.0, -52.5, 401.0, 522.0),
         ("screen 12 V", 576.0, -52.5, 410.0, 513.0)]
LaneAtX = (568.0, 589.0, 611.0)             # where cables 2, 3 and 4 reach their lanes
BendTimes = 4.0                             # least bend radius of a cable's center line, in cable thicknesses
ThroughTop = 350.0                          # so far the cables without a plug pair go straight up
RidgeX, RidgeS = 6.0, 3.0                   # two ridges per plug, 45 degrees
StrapW, StrapH = 4.0, 12.0
StrapRowH = (364.0, 384.0)                  # lower edges of the two rows of strap slots

WasherM5, WasherBig, WasherM4, WasherM6 = W.WasherM5, 1.2, 1.0, 1.6
Head = {"M4": (7.0, 4.0), "M5": (8.5, 5.0), "M6": (10.0, 6.0), "button": (9.5, 2.75)}

# Every screw into a slot nut: name, thread, length, what lies between head and slot face, how many.
SlotScrews = [
    ("lock screw 1, 2: hanger to top member", "M5", 8, [AngleT], 2),
    ("lock screw 3, 4: pad, upright, middle member", "M5", 30, [PadT, S20], 2),
    ("hanger to upright (button head)", "M5", 8, [AngleT], 2),
    ("tilt mount's own holes to right upright", "M5", 8, [WasherBig, P("WallT")], 2),
    ("tilt mount's drilled holes to crossbars", "M5", 8, [WasherM5, P("WallT")], 2),
    ("tilt mount's front plate to panel spines", "M4", 8, [WasherM4, P("AdapterT")], 4),
    ("plug carrier (countersunk)", "M5", 10, [SeatT - CarSink], 2),
    ("left stop", "M5", 6, [WasherM5], 1),
]
JointL = 40.0                               # M6 through an upright into a crossbar's tapped end
JointDeep = JointL - S20 - WasherM6
KeyR = 4.62 / 2 + 1.0                       # a 4 mm hex key over its corners, and 1 of air
MemberGap = TopH - S20 - MidH[1]            # between the two front members: set it with a block of this height
GapPlay = (W.HoleM5 - 5.0) / 2 + (W.SlotOpen - 5.0) / 2     # how far a foot screw can stand off its slot's middle

CutList = [("Upright", "2020", 2, UpH[1] - UpH[0]), ("Crossbar", "2020", 2, UpX[1] - UpX[0] - S20),
           ("Hanger", "aluminum angle 1 x 1 x 1/8 in", 2, AngleL), ("Pad", "steel bar 20 x 5", 2, PadHt),
           ("Long nut", "steel bar 10 x 3", 1, LongNut[1])]

Lines, Failed = [], []
Kept = {}                    # shapes that are slow to make


def ThroughX():
    """The cables without a plug pair here, side by side in the shelf's notch."""
    return Notch[0] + 4.5, (Notch[0] + Notch[1]) / 2, Notch[1] - 4.5


def KeyFree():
    """The ranges of D in which neither a leg of the carrier nor a cable stands in front of a foot screw."""
    r = A("PlugCableD") / 2
    bars = list(LegX) + [(x - r, x + r) for x in PlugX] + [(x - ThroughD / 2, x + ThroughD / 2) for x in ThroughX()]
    shut = sorted((x - b - KeyR, x - a + KeyR) for x in UpX for a, b in bars)
    out, at = [], 0.0
    for lo, hi in shut:
        if lo > at and at < Travel:
            out.append((at, min(lo, Travel)))
        at = max(at, hi)
    if at < Travel:
        out.append((at, Travel))
    return [(math.ceil(a), math.floor(b)) for a, b in out if math.floor(b) - math.ceil(a) >= 3]


def TestPull(force=300.0):
    """The bench test: the force at S2's height, and the same moment about the top member at a place on the upright: (N, h)."""
    mid, h = TopH - S20 / 2, UpH[1] - 10.0
    return math.ceil(force * (Loads()[0][2] - mid) / (h - mid) / 10.0) * 10.0, h


def Say(text=""):
    Lines.append(text)
    print(text)


def Check(ok, text):
    Say("%s  %s" % ("PASS" if ok else "FAIL", text))
    if not ok:
        Failed.append(text)
    return ok


def Control(fails, text):
    """A test that must find a fault: it passes when the check it tries reports one."""
    Check(fails, "counter-test, must be caught: " + text)


def TipRule(thread):
    """Least and most length of a screw past the slot face (the rule of ScrewFits() in draw_wiring.py)."""
    return W.SlotLip + 3 * W.ThreadPitch[thread], W.SlotDepth - 0.5


def PanelPoint(x, y, z, tilt=Tilt, d=0.0):
    """A point of the panel's own frame (13-10: x right, y into the machine, z up) in the machine's frame."""
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    ahead = P("Depth") - P("PivotV") + (W.OpSpineY + S20 - y)       # in front of the pivot, along the panel's normal
    up = P("AdapterW") + z
    return (PanelX - d + x, UpY[0] - P("PivotV") - ahead * c + up * s, PivotH + ahead * s + up * c)


# ------------------------------------------------------------------------------------------ solids
def Box(x0, x1, y0, y1, h0, h1):
    return Part.makeBox(x1 - x0, y1 - y0, h1 - h0, V(x0, y0, h0))


def Cyl(d, a, b):
    a, b = V(*a), V(*b)
    return Part.makeCylinder(d / 2.0, (b - a).Length, a, b - a)


def Extrusion(length):
    """A 2020 bar with its slots along +Z from the origin, centered on X and Y (the rail's profile, draw_wiring.py)."""
    h, core = S20 / 2, W.RailCore / 2
    o, c, lip = W.SlotOpen / 2, W.SlotCavity / 2, W.SlotLip
    deep = h - core
    side = [(o, h), (o, h - lip), (c, h - lip), (c, h - deep + (c - core)), (core, h - deep)]
    pts = []
    for k in range(4):
        a = -math.pi / 2 * k
        ca, sa = round(math.cos(a)), round(math.sin(a))
        run = [(-x, y) for x, y in side] + [(x, y) for x, y in reversed(side)] + [(h, h)]
        pts += [(x * ca - y * sa, x * sa + y * ca) for x, y in run]
    wire = Part.makePolygon([V(x, y, 0) for x, y in pts + pts[:1]])
    bar = Part.Face(wire).extrude(V(0, 0, length))
    return bar.cut(Part.makeCylinder(W.BoreD / 2, length))


def BarX(x0, x1, y, h):
    s = Extrusion(x1 - x0)
    s.rotate(V(0, 0, 0), V(0, 1, 0), 90)
    s.translate(V(x0, y, h))
    return s


def BarZ(x, y, h0, h1):
    s = Extrusion(h1 - h0)
    s.translate(V(x, y, h0))
    return s


def Screw(face, into, length, thread, stack, head=None):
    """A screw whose head sits on top of `stack` over the point `face`, pointing along `into`."""
    f, n = V(*face), V(*into)
    hd, hk = Head[head or thread]
    under = f - n * stack
    d = float(thread[1:])
    return Part.makeCylinder(d / 2, length, under, n).fuse(Part.makeCylinder(hd / 2, hk, under - n * hk, n)).removeSplitter()


def Washer(face, into, stackBelow, t, od, bore):
    f, n = V(*face), V(*into)
    base = f - n * (stackBelow + t)
    return Part.makeCylinder(od / 2, t, base, n).cut(Part.makeCylinder(bore / 2, t, base, n))


def SlotNut(face, into, along, size, bore):
    """A nut under the lips of the slot at `face`: width across the slot, length along it, thickness."""
    w, l, t = size
    f, n, a = V(*face), V(*into), V(*along)
    c = n.cross(a)
    base = f + n * W.SlotLip
    corner = [base + a * (i * l / 2) + c * (j * w / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    nut = Part.Face(Part.makePolygon(corner + corner[:1])).extrude(n * t)
    return nut.cut(Part.makeCylinder(bore / 2, t, base, n))


def Hanger(x):
    s = Box(x - AngleL / 2, x + AngleL / 2, FrontY, FrontY + HangerFlat, TopH, TopH + AngleT)
    s = s.fuse(Box(x - AngleL / 2, x + AngleL / 2, FrontY, FrontY + AngleT, TopH, TopH + AngleLeg)).removeSplitter()
    s = s.cut(Cyl(LockHole, (x, FrontY / 2, TopH - 1), (x, FrontY / 2, TopH + 6)))
    return s.cut(Cyl(W.HoleM5, (x, FrontY - 1, TopH + HangerUpHole), (x, FrontY + 6, TopH + HangerUpHole)))


def Upright(x):
    s = BarZ(x, (UpY[0] + UpY[1]) / 2, *UpH)
    s = s.cut(Cyl(W.HoleM5, (x, UpY[0] - 1, FootH), (x, UpY[1] + 1, FootH)))
    for h in CrossH:
        s = s.cut(Cyl(6.6, (x - 11, UpY[0] + 10, h), (x + 11, UpY[0] + 10, h)))
    return s


def Carrier(lift=0.0, plateY=PlateY):
    """The plug carrier. lift and plateY are for the counter-tests."""
    x0, x1 = CarX
    s = Box(x0, x1, plateY[0], SeatY, CarLowH, CarLowH + ShelfT)
    s = s.fuse(Box(x0, x1, SeatY, 0.0, CarLowH, CarLowH + SeatT))
    s = s.fuse(Box(x0, x1, plateY[0], plateY[1], PlateH[0], PlateH[1]))
    for a, b in LegX:
        s = s.fuse(Box(a, b, plateY[0], plateY[0] + LegY[1] - LegY[0], CarLowH, PlateH[0]))
        s = s.fuse(Box(a, b, plateY[0], plateY[0] + LegY[1] - LegY[0], PlateH[0], PlateH[0] + 8.0))
    for x in PlugX:
        for dx in (-RidgeX, RidgeX):
            tri = [V(x + dx - RidgeS, plateY[0], PlateH[0]), V(x + dx + RidgeS, plateY[0], PlateH[0]),
                   V(x + dx, plateY[0] - RidgeS, PlateH[0])]
            s = s.fuse(Part.Face(Part.makePolygon(tri + tri[:1])).extrude(V(0, 0, PlateH[1] - PlateH[0])))
    # a 45 degree foot under the right leg's end, for printing (the left leg lies on the bed)
    a, e = LegX[1][0], LegY[1] - plateY[1] if plateY == PlateY else 8.0
    tri = [V(a - e, plateY[1], PlateH[0]), V(a, plateY[1], PlateH[0]), V(a, plateY[1] + e, PlateH[0])]
    s = s.fuse(Part.Face(Part.makePolygon(tri + tri[:1])).extrude(V(0, 0, 8.0)))
    s = s.removeSplitter()
    s = s.cut(Box(Notch[0], Notch[1], plateY[0] - 1, Notch[2], CarLowH - 1, CarLowH + ShelfT + 1))
    for x in [PlugX[0] - PlugPitch / 2 + i * PlugPitch for i in range(5)]:
        for h in StrapRowH:
            s = s.cut(Box(x - StrapW / 2, x + StrapW / 2, plateY[0] - 5, plateY[1] + 12, h, h + StrapH))
    for x in CarScrewX:
        s = s.cut(Cyl(W.HoleM5, (x, FrontY / 2, CarLowH - 1), (x, FrontY / 2, CarLowH + 8)))
        s = s.cut(Part.makeCone(5.6 + 0.1, 2.6, 3.1, V(x, FrontY / 2, CarLowH + CarSink)))
        s = s.cut(Cyl(11.4, (x, FrontY / 2, CarLowH - 1), (x, FrontY / 2, CarLowH + CarSink)))
    for i, x in enumerate(PlugX):               # one to four dots mark the places
        for k in range(i + 1):
            s = s.cut(Cyl(2.0, (x - 3.0 * i / 2 + 3.0 * k, plateY[0] - 1, PlateH[1] - 3.0),
                          (x - 3.0 * i / 2 + 3.0 * k, plateY[0] + 1.0, PlateH[1] - 3.0)))
    s.translate(V(0, 0, lift))
    return s


def PlugPlace(i, plateY=PlateY):
    """Plug pair i: (Y of its middle, diameter, length). It lies on two 45 degree ridges."""
    size = Plugs[i][2]
    d, l = A("Plug%sD" % size), A("Plug%sL" % size)
    r = d / 2
    return plateY[0] - (max(r, math.sqrt(2) * r + RidgeS - RidgeX) if RidgeX < r else r), d, l


def PlugSolids(plateY=PlateY):
    out = {}
    for i in range(len(Plugs)):
        y, d, l = PlugPlace(i, plateY)
        out["Ref_plug_%d" % (i + 1)] = Cyl(d, (PlugX[i], y, PlugH), (PlugX[i], y, PlugH + l))
        out["Ref_plug_cable_%d" % (i + 1)] = Cyl(A("PlugCableD"), (PlugX[i], y, BoxOutH), (PlugX[i], y, PlugH))
    y = plateY[1] + ThroughY - PlateY[1]
    for i, x in enumerate(ThroughX()):
        out["Ref_plug_through_%d" % (i + 1)] = Cyl(ThroughD, (x, y, BoxOutH), (x, y, ThroughTop))
    return out


def CableD(i):
    return A("PlugCableD") if i < len(Plugs) else ThroughD


def Bent(points, d):
    """A cable along `points` = [(x, y, h, bend radius)]: (pieces, length). It stops when a bend does not fit its two sides."""
    p = [V(*q[:3]) for q in points]
    out, length, at = [], 0.0, p[0]
    for i in range(1, len(p) - 1):
        a, b, r = (p[i] - p[i - 1]).normalize(), (p[i + 1] - p[i]).normalize(), points[i][3]
        turn = a.getAngle(b)
        if turn < 1e-6:
            continue
        cut = r * math.tan(turn / 2)
        start, end = p[i] - a * cut, p[i] + b * cut
        if (start - at).dot(a) < -1e-6 or (p[i + 1] - end).dot(b) < -1e-6:
            raise RuntimeError("a bend of radius %.1f does not fit at %s" % (r, tuple(p[i])))
        if (start - at).Length > 1e-6:
            out.append(Part.makeCylinder(d / 2, (start - at).Length, at, a))
        axis = a.cross(b)
        middle = start + axis.cross(a).normalize() * r
        disk = Part.Face(Part.Wire(Part.makeCircle(d / 2, start, a)))
        out.append(disk.revolve(middle, axis, math.degrees(turn)))
        length += (start - at).Length + r * turn
        at = end
    if (p[-1] - at).Length > 1e-6:
        out.append(Part.makeCylinder(d / 2, (p[-1] - at).Length, at, p[-1] - at))
    return out, length + (p[-1] - at).Length


def LoopPoints(i, d):
    """Corners of cable i from its plug to the tie, with the panel at d."""
    what, u, lane, low, high = Loops[i]
    r, half = BendTimes * CableD(i), (high - low) / 2
    u -= d / 2
    if i < len(Plugs):
        x, (y, _, l) = PlugX[i], PlugPlace(i)
        pts = [(x, y, PlugH + l, 0), (x, y, low, r)] + ([(LaneAtX[i - 1], lane, low, r)] if i else [])
    else:
        x = ThroughX()[i - len(Plugs)]
        pts = [(x, ThroughY, ThroughTop, 0), (x, ThroughY, ThroughTop + 4.0, r), (x, lane, low, r)]
    return pts + [(u - half, lane, low, half), (u - half, lane, high, half), (TieX - d, lane, high, 0)]


def LoopLength(i, d=0.0):
    """Length of cable i from its plug (or the shelf) to the tie, by plain sums. The drawing uses it without FreeCAD."""
    pts = LoopPoints(i, d)
    total = sum(math.dist(a[:3], b[:3]) for a, b in zip(pts, pts[1:]))
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, v = ([(q[k] - p[k]) / math.dist(p[:3], q[:3]) for k in range(3)] for p, q in ((a, b), (b, c)))
        turn = math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(u, v)))))
        total -= b[3] * (2 * math.tan(turn / 2) - turn)
    return total


def CableLoops(d):
    """(name -> solid, name -> length) of the seven cables between plug and tie, with the panel at d."""
    solids, lengths = {}, {}
    for i in range(len(Loops)):
        pieces, length = Bent(LoopPoints(i, d), CableD(i))
        solids["Ref_loop_%d" % (i + 1)] = Part.makeCompound(pieces)
        lengths["Ref_loop_%d" % (i + 1)] = length
    return solids, lengths


def FirstLine(i, d):
    """The first plan of the cables, for the counter-test: up beside the plugs and across to the middle of the low crossbar."""
    pts = LoopPoints(i, d)[:2]
    x, y, h = pts[0][:3]
    return Part.makeCompound(Bent([(x, y, h, 0), (x, y, 445.0, 5.0), (737.0 - d, -49.0, HoleH, 0)], CableD(i))[0])


def TiltWall():
    """The PT630's wall plate with its flanges, screws and handle, at D 0."""
    y0 = UpY[0]
    x, w = PanelX, P("WallW") / 2
    top, low = PivotH + P("WallTopW"), PivotH + P("WallTopW") - P("WallH")
    plate = Box(x - w, x + w, y0 - P("WallT"), y0, low, top)
    side = [(0, P("WallTopW")), (18.6, P("WallTopW")), (24.8, 71.9), (26.9, 59.5), (44, 56), (44, -5), (31.8, low - PivotH),
            (0, low - PivotH)]
    for sx in (-1, 1):
        x0 = x + sx * w - (P("WallT") if sx > 0 else 0)
        pts = [V(x0, y0 - v, PivotH + h) for v, h in side]
        plate = plate.fuse(Part.Face(Part.makePolygon(pts + pts[:1])).extrude(V(P("WallT"), 0, 0)))
    plate = plate.removeSplitter()
    hd, half = P("HoleD"), (P("SlotL") - P("HoleD")) / 2
    hTop, hLow = PivotH + P("HoleTopW"), PivotH + P("HoleLowW")
    plate = plate.cut(Cyl(hd, (x, y0 - 9, hTop), (x, y0 + 1, hTop)))
    slot = Box(x - half, x + half, y0 - 9, y0 + 1, hLow - hd / 2, hLow + hd / 2)
    for sx in (-1, 1):
        slot = slot.fuse(Cyl(hd, (x + sx * half, y0 - 9, hLow), (x + sx * half, y0 + 1, hLow)))
    plate = plate.cut(slot)
    for h in (hTop, hLow):
        plate = plate.cut(Cyl(W.HoleM5, (x + ExtraHoleX, y0 - 9, h), (x + ExtraHoleX, y0 + 1, h)))
    # side screws and the handle, one solid each
    yp, yu, hu = y0 - P("PivotV"), y0 - P("UpperV"), PivotH + P("UpperW")
    rods = {}

    def Rod(name, y, h, x0, x1, hx0, hx1, d):
        s = Cyl(6.0, (x + x0, y, h), (x + x1, y, h)).fuse(Cyl(d, (x + hx0, y, h), (x + hx1, y, h)))
        rods[name] = s.removeSplitter()
    hx = P("HeadX")
    Rod("PT630_screw_left_low", yp, PivotH, -hx, -P("NutX"), -hx, -44.5, P("HeadD"))
    Rod("PT630_screw_left_top", yu, hu, -hx, -P("NutX"), -hx, -44.5, P("HeadD"))
    Rod("PT630_screw_right_low", yp, PivotH, P("NutX"), hx, 44.5, hx, P("HeadD"))
    Rod("PT630_handle", yu, hu, 32.0, 47.2, 47.2, 77.6, P("HubD"))
    lever = Box(x + 66.0, x + P("HandleX"), yu - P("LeverW") / 2, yu + P("LeverW") / 2, hu - P("LeverL"), hu)
    rods["PT630_handle"] = rods["PT630_handle"].fuse(lever).removeSplitter()
    for n in rods:
        plate = plate.cut(rods[n])
    return dict({"PT630_wall_plate": plate}, **rods)


def TiltFront(tilt=Tilt):
    """The PT630's front plate, turned about the pivot. It is what 13-10 calls ArmPlate."""
    if "front" not in Kept:
        Kept["front"] = FlatFront()
    s = Kept["front"].copy()
    s.rotate(V(PanelX, UpY[0] - P("PivotV"), PivotH), V(1, 0, 0), -tilt)
    return s


def FlatFront():
    """The front plate at tilt 0."""
    s, half = P("AdapterS") / 2, P("Vesa") / 2
    t = P("AdapterT")
    lobe = s - half
    f = P("FlangeX") + P("FlangeT")
    # flat: x right, v ahead of the wall, h above the pivot, at tilt 0
    y0 = UpY[0]
    front, mid = y0 - P("Depth"), PivotH + P("AdapterW")
    plate = Box(PanelX - f, PanelX + f, front, front + t, mid - 45.0, mid + 45.0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            arm = Box(0, half * math.sqrt(2), 0, t, -lobe, lobe).fuse(
                Part.makeCylinder(lobe, t, V(half * math.sqrt(2), 0, 0), V(0, 1, 0)))
            arm.rotate(V(0, 0, 0), V(0, 1, 0), {(1, 1): -45, (1, -1): 45, (-1, 1): -135, (-1, -1): 135}[(sx, sz)])
            arm.translate(V(PanelX, front, mid))
            plate = plate.fuse(arm)
    # side flange, read off the side view: (v from the wall, height over the pivot)
    prof = [(49, 59.2), (35.9, 59.2), (27.7, 58.2), (15, 52.7), (12.8, 48.5), (12.8, 39.2), (15.9, 37), (19.1, 40),
            (19.1, 46.8), (21.8, 48.8), (25.7, 43.4), (25.7, -4.9), (28.4, -7.8), (31.8, -7.8), (39.6, -3.6), (46.2, -3.6),
            (49, -1.2)]
    for sx in (-1, 1):
        x0 = PanelX + (P("FlangeX") if sx > 0 else -f)
        pts = [V(x0, y0 - v, PivotH + h) for v, h in prof]
        plate = plate.fuse(Part.Face(Part.makePolygon(pts + pts[:1])).extrude(V(P("FlangeT"), 0, 0)))
    plate = plate.removeSplitter()
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, h = PanelX + sx * half, mid + sz * half
            plate = plate.cut(Cyl(4.8, (x, front - 1, h), (x, front + t + 1, h)))
    # room for the pivot screws and the arc of the upper ones
    yp, yu, hu = y0 - P("PivotV"), y0 - P("UpperV"), PivotH + P("UpperW")
    for sx in (-1, 1):
        x0, x1 = sorted((PanelX + sx * (P("FlangeX") - 0.5), PanelX + sx * (f + 0.5)))
        plate = plate.cut(Cyl(7.0, (x0, yp, PivotH), (x1, yp, PivotH)))
        lo, hi = -P("TiltDown"), P("TiltUp")
        arc = None
        for k in range(21):
            # the slot in the plate is where the fixed screw stands for every other tilt, seen from the plate
            q = TurnAbout((yu, hu), (yp, PivotH), -(lo + (hi - lo) * k / 20.0))
            c = Cyl(7.0, (x0, q[0], q[1]), (x1, q[0], q[1]))
            arc = c if arc is None else arc.fuse(c)
        plate = plate.cut(arc)
    return plate


def TurnAbout(p, c, tilt):
    """Point (y, h) turned about c as the panel turns when its tilt grows by `tilt` (top toward the back)."""
    a = math.radians(tilt)
    dy, dh = p[0] - c[0], p[1] - c[1]
    return (c[0] + dy * math.cos(a) + dh * math.sin(a), c[1] + dh * math.cos(a) - dy * math.sin(a))


def Moving(tilt=Tilt):
    """Everything that slides, at D 0: name -> solid."""
    m = {}
    back, down, right = (0, 1, 0), (0, 0, -1), (1, 0, 0)
    kit = A("KitNut")
    y = (UpY[0] + UpY[1]) / 2
    for side, x in zip(("left", "right"), UpX):
        m["Upright_" + side] = Upright(x)
        m["Hanger_" + side] = Hanger(x)
        n = {"left": 1, "right": 2}[side]
        m["Lock_screw_%d_top_%s" % (n, side)] = Screw((x, FrontY / 2, TopH), down, 8, "M5", AngleT)
        m["Nut_top_" + side] = SlotNut((x, FrontY / 2, TopH), down, right, A("DropNut"), 5.0)
        up = (x, FrontY, TopH + HangerUpHole)
        m["Hanger_screw_" + side] = Screw(up, (0, -1, 0), 8, "M5", AngleT, "button")
        m["Hanger_nut_" + side] = SlotNut(up, (0, -1, 0), (0, 0, 1), kit, 5.0)
        pad = Box(x - PadS / 2, x + PadS / 2, UpY[0] - PadT, UpY[0], FootH - PadHt / 2, FootH + PadHt / 2)
        m["Pad_" + side] = pad.cut(Cyl(W.HoleM5, (x, UpY[0] - PadT - 1, FootH), (x, UpY[0] + 1, FootH)))
        foot = (x, FrontY, FootH)
        m["Lock_screw_%d_foot_%s" % (n + 2, side)] = Screw(foot, back, 30, "M5", PadT + S20)
        m["Nut_foot_" + side] = SlotNut(foot, back, right, LongNut if side == "left" else kit, 5.0)
    for name, h in zip(("low", "high"), CrossH):
        bar = BarX(UpX[0] + S20 / 2, UpX[1] - S20 / 2, y, h)
        for side, x, n in (("left", UpX[0], (1, 0, 0)), ("right", UpX[1], (-1, 0, 0))):
            at = (x + n[0] * S20 / 2, y, h)
            sc = Screw(at, n, JointL, "M6", S20 + WasherM6)
            m["Joint_screw_%s_%s" % (name, side)] = sc
            m["Joint_washer_%s_%s" % (name, side)] = Washer(at, n, S20, WasherM6, 12.0, 6.4)
            bar = bar.cut(Part.makeCylinder(3.0, JointDeep, V(*at), V(*n)))
        m["Crossbar_" + name] = bar
        for what, x, t, od in (("own", PanelX, WasherBig, 15.0), ("drilled", PanelX + ExtraHoleX, WasherM5, 10.0)):
            f = (x, UpY[0], h)
            along = (0, 0, 1) if what == "own" else right
            m["PT630_bolt_%s_%s" % (what, name)] = Screw(f, back, 8, "M5", t + P("WallT"))
            m["PT630_washer_%s_%s" % (what, name)] = Washer(f, back, P("WallT"), t, od, 5.3)
            m["PT630_nut_%s_%s" % (what, name)] = SlotNut(f, back, along, kit, 5.0)
    m.update(TiltWall())
    m["PT630_front_plate"] = TiltFront(tilt)
    return m


def PanelBolts(tilt=Tilt):
    """The M4 screws, washers and nuts between the tilt mount's front plate and the panel's spines."""
    m = {}
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    n = (0, -c, s)
    for i, (sx, sz) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        at = PanelPoint(sx * W.OpArmVesa / 2, W.OpSpineY + S20, sz * W.OpArmVesa / 2, tilt)
        m["Panel_bolt_%d" % (i + 1)] = Screw(at, n, 8, "M4", WasherM4 + P("AdapterT"))
        m["Panel_washer_%d" % (i + 1)] = Washer(at, n, P("AdapterT"), WasherM4, 9.0, 4.3)
        m["Panel_nut_%d" % (i + 1)] = SlotNut(at, n, (0, s, c), A("KitNut"), 4.0)
    return m


def Fixed():
    """What stays on the gantry when the panel slides."""
    down, up, right = (0, 0, -1), (0, 0, 1), (1, 0, 0)
    f = {"Plug_carrier": Carrier()}
    for i, x in enumerate(CarScrewX):
        at = CarLowH + CarSink
        cone = Part.makeCone(5.0, 2.5, 2.8, V(x, FrontY / 2, at))
        f["Carrier_screw_%d" % (i + 1)] = cone.fuse(Cyl(5.0, (x, FrontY / 2, at + 2.0), (x, FrontY / 2, at + 10.0))).removeSplitter()
        f["Carrier_nut_%d" % (i + 1)] = SlotNut((x, FrontY / 2, MidH[0]), up, right, A("KitNut"), 5.0)
    s = (StopX, FrontY / 2, TopH)
    f["Stop_screw"] = Screw(s, down, 6, "M5", WasherM5)
    f["Stop_washer"] = Washer(s, down, 0.0, WasherM5, 10.0, 5.3)
    f["Stop_nut"] = SlotNut(s, down, right, A("DropNut"), 5.0)
    return f


def Refs():
    """Solids of the machine round the mount, only to check against."""
    x0, x1 = A("MemberX")
    r = {"Ref_top_member": BarX(x0, x1, FrontY / 2, TopH - S20 / 2),
         "Ref_middle_member": BarX(x0, x1, FrontY / 2, FootH)}
    cx = A("CornerPlateX")
    pts = [(cx + 62, 330), (cx + 40, 330), (cx, 386), (cx, 420), (cx + 62, 420)]
    r["Ref_corner_plate"] = Part.Face(Part.makePolygon([V(x, FrontY - 4, h) for x, h in pts + pts[:1]])).extrude(V(0, 4, 0))
    r["Ref_post"] = Box(x1, x1 + S20, FrontY, 0, 0, TopH)
    r.update(PlugSolids())
    return r


def CheckCables(everything, still):
    """The seven cables between the plugs and the tie, with real bends."""
    Say("Cables between the plugs and the tie on the high crossbar (X %.0f at D = 0)" % TieX)
    long0 = CableLoops(0.0)[1]
    worst, change, d = [], 0.0, 0.0
    while d <= Travel + 1e-6:
        loops, lengths = CableLoops(d)
        worst += Meet(loops, dict(Shift(everything, d), **still)) + Within(loops)
        change = max(change, max(abs(lengths[n] - long0[n]) for n in long0))
        d += 12.5
    Check(not worst, "every 12.5 mm of the slide they meet nothing, and not each other: " + Tell(worst))
    Check(max(abs(LoopLength(i) - long0["Ref_loop_%d" % (i + 1)]) for i in range(len(Loops))) < 0.01,
          "the lengths on page 7 of the drawing are the ones of the solids")
    Check(change < 0.01, "each keeps its length over the slide (%.3f)" % change)
    for d in Stations:
        loops = CableLoops(d)[0]
        a = (1e9, "", "")
        for i, n in enumerate(sorted(loops)):          # a cable touches its own plug, or its own piece below
            rest = {k: v for k, v in dict(Shift(everything, d), **still).items()
                    if k != "Ref_plug_%d" % (i + 1) and not k.startswith("Ref_plug_through")}
            a = min(a, Gap({n: loops[n]}, rest), key=lambda g: g[0])
        b = min((Gap({n: loops[n]}, {k: loops[k] for k in loops if k > n}) for n in sorted(loops)[:-1]), key=lambda g: g[0])
        Check(min(a[0], b[0]) >= 0.5, "D = %.0f: %.1f to the parts (%s to %s), %.1f between cables (%s to %s)" % ((d,) + a + b))
        Say("      %.1f to what slides (%s to %s)" % Gap(loops, Shift(everything, d)))
        Say("      outer box %.1f to %.1f, %.1f to %.1f, %.1f to %.1f" % Bound(loops))
    for i, (what, u, lane, low, high) in enumerate(Loops):
        least = min(q[3] for q in LoopPoints(i, 0.0)[1:-1])
        Check(least >= BendTimes * CableD(i) - 1e-6, "%s, %.1f thick: least bend radius %.1f, lanes at Y %.1f, h %.0f and %.0f, "
              "%.0f long from plug or shelf to tie" % (what, CableD(i), least, lane, low, high, long0["Ref_loop_%d" % (i + 1)]))
    moved = {k: v for k, v in Shift(everything, Travel).items() if k == "PT630_wall_plate"}
    first = {"First_%d" % (i + 1): FirstLine(i, Travel) for i in range(len(Plugs))}
    for n in first:
        Control(bool(Meet({n: first[n]}, moved)), "the first plan of cable %s, straight to the low crossbar at D = %.0f" % (n[-1], Travel))
    Control(bool(Within(first)), "the first plan's cables against each other")
    Say("      The lines are ideal: sag, twist and the straps that keep the cables apart are not calculated.")
    Say()


def Light():
    return Part.makeCylinder(A("LightD") / 2, A("LightH"), V(UpX[0], (UpY[0] + UpY[1]) / 2, UpH[1]))


def PanelSolids(tilt=Tilt):
    """The parts of 13-10, placed on the tilt mount. Its ArmPlate is left out: it is a block with an
    assumed thickness that stands for the tilt mount's front plate, which is here the PT630's own and is checked instead. 13-10
    draws the spines as plain bars; here they get their slots, because the panel's four bolts end in them."""
    if "panel" not in Kept:
        doc = FreeCAD.openDocument(os.path.join(Root, "CAD", "13_control_box", "13-10_Operator_panel_v01.FCStd"), True)
        got = {o.Name: o.Shape.copy() for o in doc.Objects if hasattr(o, "Shape") and o.Shape.Solids and o.Name != "ArmPlate"}
        FreeCAD.closeDocument(doc.Name)
        for n in ("SpineLeft", "SpineRight"):
            b = got[n].BoundBox
            if max(abs(b.XLength - S20), abs(b.YLength - S20), abs(b.YMax - W.OpSpineY - S20)) > 1e-6:
                raise RuntimeError("13-10 has changed: %s" % n)
            got[n] = BarZ((b.XMin + b.XMax) / 2, (b.YMin + b.YMax) / 2, b.ZMin, b.ZMax)
        Kept["panel"] = got
    out = {}
    org = PanelPoint(0, 0, 0, tilt)
    for n, shape in Kept["panel"].items():
        s = shape.copy()
        s.rotate(V(0, 0, 0), V(1, 0, 0), -tilt)
        s.translate(V(*org))
        out["Panel_" + n] = s
    return out


def Shift(parts, d):
    return {n: s.translated(V(-d, 0, 0)) for n, s in parts.items()}


# ------------------------------------------------------------------------------------------ checks
Least = 1e-2                         # mm3: below this two touching faces are not an overlap


def Meet(a, b, skip=()):
    """[(name, name, mm3)] for every pair of a and b that overlaps."""
    out = []
    for n1, s1 in a.items():
        for n2, s2 in b.items():
            if n1 == n2 or (n1, n2) in skip or not s1.BoundBox.intersect(s2.BoundBox):
                continue
            v = s1.common(s2).Volume
            if v > Least:
                out.append((n1, n2, v))
    return out


def Within(parts):
    names = list(parts)
    out = []
    for i, n in enumerate(names):
        out += Meet({n: parts[n]}, {k: parts[k] for k in names[i + 1:]})
    return out


def Tell(found):
    return "none" if not found else "; ".join("%s and %s, %.2f mm3" % f for f in found[:6])


def BoxGap(p, q):
    """Least distance two shapes can have by their boxes."""
    d = [max(0.0, a0 - b1, b0 - a1) for a0, a1, b0, b1 in ((p.XMin, p.XMax, q.XMin, q.XMax), (p.YMin, p.YMax, q.YMin, q.YMax),
                                                           (p.ZMin, p.ZMax, q.ZMin, q.ZMax))]
    return math.sqrt(sum(v * v for v in d))


def Gap(a, b):
    """(distance, name, name) of the two closest solids."""
    pairs = sorted((BoxGap(s1.BoundBox, s2.BoundBox), n1, n2) for n1, s1 in a.items() for n2, s2 in b.items())
    best = (1e9, "", "")
    for least, n1, n2 in pairs:
        if least >= best[0]:
            break
        g = a[n1].distToShape(b[n2])[0]
        if g < best[0]:
            best = (g, n1, n2)
    return best


def OnTheWay(a, b, travel):
    """The solids of a that can come near one of b while a slides `travel` to the left."""
    near = {}
    for n, s in a.items():
        p = s.BoundBox
        if any(p.XMin - travel < q.XMax and p.XMax > q.XMin and p.YMin < q.YMax and p.YMax > q.YMin and p.ZMin < q.ZMax
               and p.ZMax > q.ZMin for q in (t.BoundBox for t in b.values())):
            near[n] = s
    return near


def KeyRooms(d):
    """Room for a 4 mm hex key at the four lock screws. The top ones: the short arm down in the head, the long arm (74) swings
    a quarter turn from the left to the back; or the long arm down and the short arm (29) swings behind the upright."""
    out = {}
    r = KeyR
    y = FrontY / 2
    for n, x in zip((1, 2), UpX):
        x = x - d
        h0 = TopH + AngleT + Head["M5"][1]
        arm = h0 - 2.5 + 29.0
        q = Part.makeCylinder(74.0, 2 * r, V(0, 0, 0), V(0, 0, 1), 90)       # +X to +Y
        q.rotate(V(0, 0, 0), V(0, 0, 1), 90)                                 # +Y to -X
        q.translate(V(x, y, arm - r))
        band = Box(x - 74.0, x + r, y - r, y + r, arm - r, arm + r)
        out["Key_%d_short_arm" % n] = Cyl(2 * r, (x, y, h0), (x, y, arm)).fuse(q).fuse(band)
        top = h0 - 2.5 + 74.0
        half = Part.makeCylinder(29.0, 2 * r, V(x, y, top - r)).common(Box(x - 40, x + 40, y - r, y + 40, top - r, top + r))
        out["Key_%d_long_arm" % n] = Cyl(2 * r, (x, y, h0), (x, y, top)).fuse(half)
    for n, x in zip((3, 4), UpX):
        x = x - d
        yh = UpY[0] - PadT - Head["M5"][1]
        out["Key_%d_front" % n] = Cyl(2 * KeyR, (x, yh, FootH), (x, yh - 200.0, FootH))
    return out


def Loads():
    """The loads of the brief, by hand."""
    f = A("PushN")
    sx, sz = [(x, z) for n, _, x, z in W.OpControls if n == "S2"][0]
    s2 = PanelPoint(sx, -W.OpPlateT - W.OpFront["estop"][1], sz)
    pull = f * (s2[2] - (TopH - S20 / 2)) / ((TopH - S20 / 2) - FootH)
    clamp = A("Torque") / (A("Friction") * 0.005)
    slip = 4 * clamp * A("Friction")
    side = f * abs(s2[1] - UpY[0]) / 1000.0                       # Nm about the vertical
    lever = (S20 / 2, abs(ExtraHoleX) + S20 / 2)
    return s2, pull, clamp, slip, side, lever


def Calc():
    s2, pull, clamp, slip, side, lever = Loads()
    Say("Loads (calculated, no test):")
    Say("  E-stop S2 stands at X %.0f, Y %.0f, h %.0f. A push of %.0f N on it pulls %.0f N on the left foot's nut."
        % (s2[0], s2[1], s2[2], A("PushN"), pull))
    Say("  %.0f Nm on an M5 clamps about %.0f N. A maker of 6 mm slot nuts allows 2.5 Nm on M4, about %.0f N"
        % (A("Torque"), clamp, 2.5 / (A("Friction") * 0.004)))
    Say("  (Bosch Rexroth, catalog 8981 500 201, 12/09, page 4-1). No maker's load for an M5 nut in this rail was found.")
    Say("  Four screws hold %.0f N against sliding (friction %.1f)." % (slip, A("Friction")))
    Say("  %.0f N sideways on S2 turns the tilt mount with %.0f Nm. Its two own screws alone would carry %.0f N each, with the two"
        % (A("PushN"), side, side * 1000 / lever[0] / 2))
    Say("  drilled holes the left pair carries about %.0f N each." % (side * 1000 / lever[1] / 2))
    Check(pull < clamp, "the push on S2 pulls less than the foot screw clamps: %.0f of %.0f N" % (pull, clamp))
    Check(2 * A("PushN") < slip / 2, "a sideways push of %.0f N cannot slide the mount: %.0f N held" % (A("PushN"), slip))
    w = A("MassKg") * 9.81
    ahead = FrontY / 2 - PanelPoint(0, 0, 0)[1]
    drop = TopH - FootH
    lean = math.degrees(math.atan(((LockHole - 5.0) / 2 + (W.SlotOpen - 5.0) / 2) / drop))
    Say("  All four lock screws loose: %.0f N, %.0f in front of the hangers at most, pull %.0f N forward on lock screws 1 and 2 and press"
        % (w, ahead, w * ahead / drop))
    Say("  the feet against the middle member. The screws' play in hole and slot lets the panel lean forward by %.1f degrees." % lean)
    Say("  The hangers' two button screws carry the weight by friction: %.0f N hold %.0f N." % (2 * clamp * A("Friction"), w))
    shear = 14.2 * 240.0                                # M5: 14.2 mm2 at 240 N/mm2, low for any steel screw
    Check(w * ahead / drop < 0.1 * 2 * shear, "loose, the two top lock screws hold the panel by a tenth of what they take in shear, or less")
    Check(2 * clamp * A("Friction") > 10 * w, "the hangers cannot slip down the uprights: 10 times the weight or more")
    f, h = TestPull()
    Say("  Bench test: %.0f N straight back at h %.0f on the left upright turns the mount as 300 N at S2 does." % (f, h))
    Check(side * 1000 / lever[1] / 2 < clamp / 2, "the tilt mount's screws keep half of their clamping force")
    Say()


def BracketClash(hole, leg, second):
    """Do the two screw heads in a corner bracket with holes `hole` from its inside corner meet?"""
    hd, hk = Head["M5"]
    sd, sk = Head[second]
    a = Part.makeCylinder(hd / 2, hk, V(0, hole, leg), V(0, 0, 1))
    b = Part.makeCylinder(sd / 2, sk, V(0, leg, hole), V(0, 1, 0))
    return a.common(b).Volume > Least


def RunChecks():
    Say("Checks of %s" % Stem)
    Say("NOT FOR CUTTING: these numbers are ASSUMED")
    for n in sorted(Assumed):
        v, why, do = Assumed[n]
        Say("  %-14s %-18s %s. To do: %s" % (n, v, why, do))
    Say("The tilt mount (Peerless PT630) is the version of sheet LIT-1284 rev 1. Scaled off its drawing: %s"
        % ", ".join("%s %s" % (n, v) for n, (v, src) in sorted(Pt.items()) if src == "scaled"))
    Say()
    Calc()
    Say("Screws into slot nuts: past the slot face, 3 threads or more in the nut, 0.5 short of the slot's floor")
    for what, thread, length, stack, n in SlotScrews:
        tip, (lo, hi) = length - sum(stack), TipRule(thread)
        Check(lo - 1e-6 <= tip <= hi + 1e-6, "%s x %d, %d pieces, %s: %.2f (%.2f to %.2f)" % (thread, length, n, what, tip, lo, hi))
    Check(JointDeep >= 12.0, "M6 x %.0f, 4 pieces, upright to crossbar end: %.1f deep in the M6 thread" % (JointL, JointDeep))
    tip = 30 - PadT - S20
    t = min(tip - W.SlotLip, LongNut[2]) / W.ThreadPitch["M5"]
    Check(t >= 3.0, "the long nut (%.0f thick) holds %.1f threads" % (LongNut[2], t))
    Check(8 - AngleT - 0.8 >= W.SlotLip + 1.5, "one turn back, a top lock screw still holds its nut")
    Control(not TipRule("M5")[0] <= 30 - 3.0 - S20 <= TipRule("M5")[1], "a pad 3 thick under the M5 x 30")
    Say()

    mount = Moving()
    bolts = PanelBolts()
    panel = PanelSolids()
    fixed, refs, light = Fixed(), Refs(), {"Ref_status_light": Light()}
    own = dict(mount, **bolts)
    for n, s in dict(own, **fixed).items():
        if not s.isValid() or len(s.Solids) != 1:
            Check(False, "%s is one valid solid" % n)
    Say("Overlaps")
    found = Within(own)
    Check(not found, "the mount's own parts: " + Tell(found))
    found = Within(fixed) + Meet(fixed, refs)
    Check(not found, "plug carrier, stop and their screws, with the members and plugs: " + Tell(found))
    ports = {"Panel_PortZone": panel.pop("Panel_PortZone")}
    found = Meet(own, panel)
    Check(not found, "mount and panel 13-10 (tilt %.0f up): %s" % (Tilt, Tell(found)))
    found = Meet(own, ports)
    Check(not found, "mount and the room for the display's plugs: " + Tell(found))
    found = Meet(light, own) + Meet(light, panel)
    Check(not found, "status light: " + Tell(found))
    still = dict(fixed, **refs)
    plugs = {k: v for k, v in refs.items() if k.startswith("Ref_plug")}
    everything = dict(own, **panel, **ports, **light)
    for d in Stations:
        found = Meet(Shift(everything, d), still)
        Check(not found, "at D = %.0f, all that slides with all that stays: %s" % (d, Tell(found)))
    Say()

    Say("Slide")
    movers = OnTheWay(everything, still, Travel)
    worst = []
    right = Gap(own, {"Ref_corner_plate": refs["Ref_corner_plate"]})
    d = -math.floor(right[0])
    while d <= Travel + 1e-6:
        worst += Meet(Shift(movers, d), still)
        d += 2.5
    Check(not worst, "every 2.5 mm from D = %.0f to %.0f: %s" % (-math.floor(right[0]), Travel, Tell(worst)))
    Check(1.0 < right[0] < 10.0, "right stop: %.1f from the %s to the corner plate at D = 0" % (right[0], right[1]))
    Control(bool(Meet(Shift(own, -right[0] - 0.5), {"p": refs["Ref_corner_plate"]})), "D = %.1f, past the right stop" % (-right[0] - 0.5))
    stop = {k: fixed[k] for k in ("Stop_screw", "Stop_washer")}
    left = Gap(Shift(own, Travel), stop)
    Check(left[0] < 0.1, "left stop: %s touches %s at D = %.0f (%.2f)" % (left[1], left[2], Travel, left[0]))
    Control(bool(Meet(Shift(own, Travel + 1.0), stop)), "D = %.0f, past the left stop" % (Travel + 1))
    under = Gap({k: mount[k] for k in ("Upright_left", "Upright_right")},
                {"Shelf": Box(CarX[0] - 300, CarX[1] + 300, PlateY[0], SeatY, CarLowH, CarLowH + ShelfT)})
    Check(under[0] >= 1.5, "the uprights pass %.1f over the carrier's shelf" % under[0])
    Check(under[0] - GapPlay >= 1.0, "with the gap of %.0f between the front members off by %.2f, all that the foot screws' holes allow, "
          "the uprights still clear the shelf" % (MemberGap, GapPlay))
    behind = min(Gap(Shift({k: v for k, v in own.items() if k.startswith(("Pad", "Lock_screw"))}, dd),
                     {"Plug_carrier": fixed["Plug_carrier"]})[0] for dd in range(0, 226, 5))
    Check(behind >= 1.5, "pads and foot screws pass %.1f from the carrier" % behind)
    near = min((Gap(Shift(dict(own, **panel), dd), dict(plugs, Plug_carrier=fixed["Plug_carrier"])) + (dd,)
                for dd in (0, 25, 50, 75, 100, 125, 150, 175, 200, 225)), key=lambda g: g[0])
    Say("      least gap of anything that slides to the carrier or its plugs: %.1f (%s to %s at D = %d)" % near)
    high = {"Plug_carrier": Carrier(lift=10.0)}
    Control(bool(Meet(Shift(own, 50.0), high)), "a plug carrier 10 higher, at D = 50")
    old = PlugSolids((-82.0, -78.0))
    Control(bool(Meet(Shift(panel, 225.0), old)), "plugs in front of a carrier plate at Y -82")
    Say()

    CheckCables(everything, still)

    Say("The box's way out (it needs h %.0f)" % BoxOutH)
    low = min((s.BoundBox.ZMin, n) for n, s in dict(own, **fixed, **panel).items())
    Check(low[0] >= CarLowH - 1e-6, "lowest point of mount and panel: h %.1f (%s)" % low)
    Say()

    Say("Key room: 4 mm hex key, panel on, status light on")
    for d in Stations:
        keys = KeyRooms(d)
        moved = Shift(everything, d)
        for n, s in keys.items():
            found = Meet({n: s}, dict(moved, **dict(still, **CableLoops(d)[0])))
            Check(not found, "D = %.0f, %s: %s" % (d, n, Tell(found)))
    at = (UpX[0], FrontY, TopH + HangerUpHole)
    Control(bool(Meet({"k": KeyRooms(0.0)["Key_1_short_arm"]}, {"s": Screw(at, (0, -1, 0), 8, "M5", AngleT)})),
            "a socket head on the upright's leg of the hanger, in the way of the key for lock screw 1")
    rods = {k: v for k, v in mount.items() if k.startswith(("PT630_screw", "PT630_handle", "PT630_wall"))}
    keys = {"Key_%s" % n: Cyl(2 * KeyR, (PanelX + ExtraHoleX, UpY[0] - P("WallT") - WasherM5 - Head["M5"][1], h),
                              (PanelX + ExtraHoleX, UpY[0] - 90.0, h)) for n, h in zip(("low", "high"), CrossH)}
    g = Gap(keys, rods)
    Check(g[0] > 1.0, "key for the drilled holes' screws, front plate off: %.1f from the %s, with 1 of air in the key" % g[::2])
    yu, hu = UpY[0] - P("UpperV"), PivotH + P("UpperW")
    ring = Cyl(2 * P("LeverL") + 6.0, (PanelX + 66.0, yu, hu), (PanelX + P("HandleX"), yu, hu))
    g = Gap({"handle": ring}, dict(panel, **{k: v for k, v in own.items() if not k.startswith("PT630")}))
    Check(g[0] > 2.0, "the handle can turn a full circle: %.1f to the %s" % g[::2])
    free = KeyFree()
    Say("      a leg or a cable stands in front of a foot screw, except at D = " + ", ".join("%d to %d" % f for f in free))
    Check(all(any(lo <= d <= hi for lo, hi in free) for d in Stations), "both foot screws can be reached at D = 0, 125 and 225")
    for n, back in ((1, 0.5), (0, 0.0)):
        path = {}
        for k in range(1, 26):
            path["s%d" % k] = Screw((UpX[0], FrontY / 2 + back, TopH + k), (0, 0, -1), 8, "M5", AngleT)
        hit = Meet(path, {k: mount[k] for k in ("Hanger_left", "Hanger_screw_left", "Upright_left")})
        if n:
            Check(not hit, "lock screw 1 can go in past the hanger's button head, pushed %.1f back in its %.0f hole: %s"
                  % (back, LockHole, Tell(hit)))
        else:
            Control(bool(hit), "the same screw held in the middle of its hole")
    hold = A("BracketHoleIn")
    Control(BracketClash(hold, W.BracketLegT, "M5"), "the kit's cast bracket with holes %.0f from the corner, two socket heads" % hold)
    Control(BracketClash(hold, W.BracketLegT, "button"), "the same with a button head on the upright")
    Say()

    Say("Tilt (the PT630 goes %.0f up and %.0f down)" % (P("TiltUp"), P("TiltDown")))
    rest = {k: v for k, v in mount.items() if k != "PT630_front_plate"}
    for d in Stations:
        loops = CableLoops(d)[0]
        free = Tilt
        t = Tilt
        while t > -P("TiltDown") - 1e-6:
            swing = dict(PanelSolids(t), PT630_front_plate=TiltFront(t))
            if Meet(swing, rest) or Meet(Shift(dict(swing, **PanelBolts(t)), d), dict(still, **loops)):
                break
            free = t
            t -= 2.5
        text = "D = %.0f: the panel can tilt from %.0f up to %s" % (
            d, Tilt, "%.1f down, the mount's end" % -free if free <= -P("TiltDown") + 1e-6 else
            ("%.1f down" % -free if free < 0 else "%.1f up" % free))
        if d == 0.0:
            Check(free <= -P("TiltDown") + 1e-6, text)
        else:
            Say("      " + text)
    s2 = Loads()[0]
    Check(s2[2] > PivotH, "at %.0f up the tilt mount stands at its end, and S2 (h %.0f) is above the pivot (h %.1f): a push on S2 "
          "goes into that end, not into the handle's clamp" % (Tilt, s2[2], PivotH))
    ahead, tilt = P("Depth") - P("PivotV"), math.radians(Tilt)
    deep = P("PivotV") + ahead * math.cos(tilt) - P("AdapterW") * math.sin(tilt)
    Say("      ASSUMED, from sizes scaled off the sheet: the middle of the front plate stands %.1f + %.1f cos %.0f - %.1f sin %.0f = %.1f"
        % (P("PivotV"), ahead, Tilt, P("AdapterW"), Tilt, deep))
    Say("      in front of the uprights. The first plan had 56 (a block 53 deep and ArmPlate, 3), so the panel is %.1f closer." % (56 - deep))
    Say("      %.0f up is the end of the PT630's travel. There is no reserve." % Tilt)
    c = PanelPoint(0, 0, 0)
    Check(abs(c[2] - PanelH) < 0.5, "the panel's middle: X %.1f, Y %.1f, h %.1f" % c)
    Say()
    Say("Outer boxes at D = 0 (X, Y, h)")
    for n, group in (("mount with tilt mount", own), ("plug carrier", {"c": fixed["Plug_carrier"]}), ("plugs", plugs),
                     ("panel 13-10", dict(panel, **ports)), ("tilt mount's handle", {"h": mount["PT630_handle"]})):
        b = Bound(group)
        Say("  %-22s %.1f to %.1f, %.1f to %.1f, %.1f to %.1f" % ((n,) + b))
    Say()
    Say("%d checks and counter-tests, %d failed" % (sum(1 for s in Lines if s[:4] in ("PASS", "FAIL")), len(Failed)))
    return mount, bolts, panel, fixed, refs, light


def Bound(parts):
    b = [s.BoundBox for s in parts.values()]
    return (min(q.XMin for q in b), max(q.XMax for q in b), min(q.YMin for q in b), max(q.YMax for q in b),
            min(q.ZMin for q in b), max(q.ZMax for q in b))


# ------------------------------------------------------------------------------------------ output
def Kind(name):
    if name.startswith("Ref_"):
        return "reference, not part of the mount"
    if name.startswith("PT630") and "bolt" not in name and "washer" not in name and "nut" not in name:
        return "bought: Peerless PT630, LIT-1284 rev 1, simplified"
    if name.startswith(("Upright", "Crossbar", "Hanger_left", "Hanger_right", "Pad_", "Nut_foot_left")):
        return "cut: NOT FOR CUTTING, assumed sizes"
    if name == "Plug_carrier":
        return "print: NOT FOR USE, assumed sizes"
    return "bought: screw, nut or washer"


def Fill(doc, parts):
    objs = []
    for n, s in parts.items():
        o = doc.addObject("Part::Feature", n)
        o.Label = n
        o.Shape = s
        o.addProperty("App::PropertyString", "Kind", "RMR").Kind = Kind(n)
        objs.append(o)
    doc.recompute()
    return objs


def SaveDoc(doc, path):
    if os.path.exists(path):          # else FreeCAD leaves a .FCBak beside it
        os.remove(path)
    doc.saveAs(path)
    FreeCAD.closeDocument(doc.Name)


def PrintPose():
    """The carrier on its left end: every wall stands upright. The right leg is a bridge of 20 between shelf and plate."""
    s = Carrier()
    s.rotate(V(0, 0, 0), V(0, 1, 0), -90)
    b = s.BoundBox
    if max(b.XLength, b.YLength) > W.OpPrintBed - 6.0:
        raise RuntimeError("the carrier does not fit the print bed")
    s.translate(V(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin))
    return s


def Write(mount, bolts, panel, fixed, refs, light):
    import Import
    os.makedirs(OutDir, exist_ok=True)
    FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Mod/Part/STEP").SetString("Scheme", "AP214IS")
    parts = dict(mount, **bolts, **fixed)
    doc = FreeCAD.newDocument("PanelMount")
    objs = Fill(doc, parts)
    step = os.path.join(OutDir, Stem + ".step")
    Import.export(objs, step)
    Fill(doc, dict(refs, **CableLoops(0.0)[0]))
    SaveDoc(doc, os.path.join(OutDir, Stem + ".FCStd"))
    s = PrintPose()
    path = os.path.join(OutDir, CarrierFile)
    s.exportStep(path)
    back = Part.read(path)
    if len(back.Solids) != 1 or abs(back.Volume - s.Volume) > 1e-3 * s.Volume:
        raise RuntimeError("the carrier fails after the STEP round trip")
    if len(Part.read(step).Solids) != len(parts):
        raise RuntimeError("the mount's STEP does not hold %d solids" % len(parts))
    with open(os.path.join(OutDir, Stem + "_checks.txt"), "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(Lines) + "\n")
    print("written to " + OutDir)


def WriteScenes(where, mount, bolts, panel, fixed, refs, light):
    os.makedirs(where, exist_ok=True)
    slides = dict(mount, **bolts, **panel, **light)
    for d in Stations:
        doc = FreeCAD.newDocument("Scene%d" % d)
        Fill(doc, dict(Shift(slides, d), **fixed, **refs, **CableLoops(d)[0]))
        SaveDoc(doc, os.path.join(where, "scene_D%d.FCStd" % d))
    print("scenes in " + where)


def Main():
    got = RunChecks()
    if os.environ.get("RMR_SCENE_OUT"):
        WriteScenes(os.environ["RMR_SCENE_OUT"], *got)
    if Failed:
        print("NOT WRITTEN: " + "; ".join(Failed))
        return 1
    if not os.environ.get("RMR_CHECK"):
        Write(*got)
    return 0


if FreeCAD is not None and "RMR_IMPORT_ONLY" not in os.environ:
    try:
        Code = Main()
    except Exception:
        import traceback
        traceback.print_exc()
        Code = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(Code)
