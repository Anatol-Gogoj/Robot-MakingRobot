# Geometry of the X1 forklift storage tower's concept (issue 534, ADR-0040). Every number comes from
# tools/x1_tower_interface.py; the mask and the cartridge are built by tools/build_filter_cartridge.py, and the low
# parts of the head come from CAD/20_gripper_b/R210_redesign/09_head_proposal/. tools/build_x1_tower.py and
# tools/check_x1_tower_motion.py import this module inside FreeCAD. It writes nothing.
#
# The fork side that carries the nubs stands under the mask's lobe ear at the left. The fork, the combs and the deck's
# side lanes are drawn with that side at the right, about X1["BuildX"], and mirrored by Handed(), so the side lanes
# keep their margins to the strip's edge.

import math
import os

import FreeCAD
import Part

import x1_tower_interface as I

V = FreeCAD.Vector
X = I.X1
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
HeadDir = os.path.join(Root, "CAD", "20_gripper_b", "R210_redesign", "09_head_proposal")
LiftsFile = os.path.join(Root, "CAD", "19_x1_tower", "19-60_Cartridge_lifts_v01_ref.FCStd")
SaddleFile = "2-13P_LobeSaddle_ear_lead-in_30deg_proposal_3pcs_SLA_ClearV5.step"
LobeTrim = dict(R=66.0, Below=1.5)     # the trim the concept counts on: on the lobe beside the fork, no finger or saddle
                                       # beyond this radius from 1.5 under the ring face down; its root stays


# ---------------------------------------------------------------- helpers
def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def CylX(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def CylZ(r, x, y, z0, z1):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def At(shape, x=0.0, y=0.0, z=0.0):
    s = shape.copy()
    s.translate(V(x, y, z))
    return s


def Turned(shape, deg):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, 0, 1), deg)
    return s


def ProfileYZ(points, x0, t):
    """A closed (y, z) polygon extruded from x0 by t along +X."""
    ring = [V(x0, y, z) for y, z in points]
    return Part.Face(Part.makePolygon(ring + ring[:1])).extrude(V(t, 0, 0))


def Handed(shape):
    """A part drawn with the lobe side at the right about BuildX, mirrored to its place about MaskX."""
    return shape.mirror(V((X["BuildX"] + X["MaskX"]) / 2, 0, 0), V(1, 0, 0))


def MirrorX(shape):
    return shape.mirror(V(0, 0, 0), V(1, 0, 0))


# ---------------------------------------------------------------- mask and cartridge
def LoadGenerator():
    """The namespace of build_filter_cartridge.py without running its Main()."""
    path = os.path.join(Here, "build_filter_cartridge.py")
    with open(path, encoding="utf-8") as f:
        src = f.read()
    end = src.rfind("\nMain()")
    if end < 0:
        raise ValueError("build_filter_cartridge.py has no final Main() call")
    ns = {"__file__": path, "__name__": "build_filter_cartridge"}
    exec(compile(src[:end], path, "exec"), ns)
    return ns


_Gen = LoadGenerator()
_P = dict(_Gen["P"], **_Gen["LobeVariant"])
_Parts, _Levels = _Gen["Build"](_P)
if not any(abs(a % 360.0 - 180.0) < 1e-6 for a in _Gen["EarAngles"]):
    raise ValueError("the fork needs the mirrored mask frame of ADR-0039: an ear at 180 deg, toward -x")
Levels = dict(FrameTop=_Levels["FrameTop"], RingFace=_Levels["RingFace"], MaskTop=_Levels["RingFace"] - _P["LobeGap"],
              StackPitch=_Levels["StackPitch"])
MaskExtras = [n for n in _Parts if n.startswith(("MaskBall", "EarMagnet", "LabelTag"))]
BallR, EarMagnetR, BoreR = _P["BallR"], _P["LobeMagR"], _P["FrameID"] / 2
LandingR = (_P["FrameOD"] / 2 - 1.0, _P["PushFlangeR"] - 0.5)      # where the head's ejector feet push the mask down
LandingGap = _P["PushFlangeGap"]


Design = I.Design(I.ActiveCase, Levels)
Motion = I.Motion(Design)
MaskBefore = _Parts["Mask"]


def NubX(side):
    """Middle of a blade in the mask's frame, before the mirror."""
    return X["BladeXPlain"] - X["BladeT"] / 2 if side == "Plain" else X["BladeXLobe"] + X["BladeT"] / 2


def MaskTabs():
    """The four tabs to add, before the mirror."""
    keep = Part.makeCylinder(X["TabRin"], 20, V(0, 0, -5))
    z0, z1 = X["TabBottom"], Levels["FrameTop"]
    out = []
    for sgn in (-1, 1):
        a, b = sorted((sgn * X["TabY"][0], sgn * X["TabY"][1]))
        out.append(Box(X["TabXPlain"], -40.0, a, b, z0, z1).cut(keep))
        a, b = sorted((sgn * X["TabYLobe"], sgn * X["TabY"][1]))
        out.append(Box(40.0, X["TabXLobe"], a, b, z0, z1).cut(keep))
    return out


def MaskCuts():
    """The hole, the slot, their chamfers at the print bed, and the notches for the rack pins, before the mirror."""
    z0, z1 = X["TabBottom"] - 1.0, Levels["FrameTop"] + 1.0
    xc, hx, ch = NubX("Lobe"), X["BladeT"] / 2 + X["Fit"], X["HoleChamfer"]
    out = []
    for yc, hy in ((X["HoleY"], X["NubBase"] / 2 + X["Fit"]), (X["SlotY"], X["SlotHalfY"])):
        out.append(Box(xc - hx, xc + hx, yc - hy, yc + hy, z0, z1))
        zb, zt, o = X["TabBottom"] - 0.5, X["TabBottom"] + ch, ch + 0.5
        alongY = [V(xc - hx - o, yc - 10, zb), V(xc + hx + o, yc - 10, zb), V(xc + hx, yc - 10, zt),
                  V(xc - hx, yc - 10, zt)]
        alongX = [V(xc - 10, yc - hy - o, zb), V(xc - 10, yc + hy + o, zb), V(xc - 10, yc + hy, zt),
                  V(xc - 10, yc - hy, zt)]
        out.append(Part.Face(Part.makePolygon(alongY + alongY[:1])).extrude(V(0, 20, 0)).common(
            Part.Face(Part.makePolygon(alongX + alongX[:1])).extrude(V(20, 0, 0))))
    for yc in (-X["PinY"], X["PinY"]):
        y0, y1, w = yc - X["NotchHalfY"], yc + X["NotchHalfY"], X["CombT"] + 3.0
        out.append(Box(X["CombXPlain"] - w, X["CombXPlain"] + X["NotchPlayX"], y0, y1, z0, z1))
        out.append(Box(X["CombXLobe"] - X["NotchPlayX"], X["CombXLobe"] + w, y0, y1, z0, z1))
    return out


def BuildMask():
    body = MaskBefore
    for t in MaskTabs():
        body = body.fuse(MirrorX(t))
    for c in MaskCuts():
        body = body.cut(MirrorX(c))
    # the generator cut the recesses under the head's legs before the tabs were there: cut them into the tabs too (issue
    # 573). They are placed by the head's legs, so they are not mirrored
    recess = _Gen["LegRecess"](_P, Levels["FrameTop"])
    return (body.cut(recess) if recess else body).removeSplitter()


def LegRoom():
    """The generator's check of the room under the head's legs, on the mask with its tabs."""
    return _Gen["LegRoom"](MaskBody, Levels, _P)


MaskBody = BuildMask()
Mask = Part.makeCompound([MaskBody] + [_Parts[n] for n in MaskExtras])


def MaskAt(y, z):
    return At(Mask, X["MaskX"], y, z)


def SlotMask(rack, i):
    return MaskAt(Motion.MaskY[rack], Motion.SlotZ(rack, i))


def Cartridge():
    """A cartridge with its ring face at z 0."""
    return At(Part.makeCompound([_Parts[n] for n in ("Collar", "Body", "Plate", "Filter")]), 0, 0, -Levels["RingFace"])


# ---------------------------------------------------------------- fork
def BladeX0(side):
    return X["BuildX"] + (X["BladeXPlain"] - X["BladeT"] if side == "Plain" else X["BladeXLobe"])


def NubProfile(yc):
    b, t, z = X["NubBase"] / 2, X["NubTop"] / 2, X["BladeH"]
    return [(yc + b, z), (yc + b, z + X["NubStraight"]), (yc + t, z + X["NubH"]), (yc - t, z + X["NubH"]),
            (yc - b, z + X["NubStraight"]), (yc - b, z)]


def FlatBlade(side):
    """One laser cut blade before its mirror: y 0 under the mask in cassette B's seat, z 0 at its lower edge."""
    x0, t, h = BladeX0(side), X["BladeT"], X["BladeH"]
    y0, y1 = X["BladeY"]
    pts = [(y0, 0.0), (y1, 0.0), (y1, h)]
    for yc in sorted(X["NubY"], reverse=True) if side == "Lobe" else ():
        pts += NubProfile(yc)
    blade = ProfileYZ(pts + [(y0, h)], x0, t)
    w, d = X["SnapRecess"]
    for yc in X["SnapY"]:
        blade = blade.cut(Box(x0 - 0.5, x0 + t + 0.5, yc - w / 2, yc + w / 2, h - d, h + 2))
    g0, g1 = X["ToothGap"]
    y = X["ToothY"][0]
    while y + X["ToothPitch"] <= X["ToothY"][1] + 1e-6:
        blade = blade.cut(ProfileYZ([(y - g0 / 2, -0.1), (y + g0 / 2, -0.1), (y + g1 / 2, X["ToothDepth"]),
                                     (y - g1 / 2, X["ToothDepth"])], x0 - 0.5, t + 1.0))
        y += X["ToothPitch"]
    return blade


def BuildBlade(side):
    """A blade with its wire ledge, in its final hand."""
    x0, (y0, y1) = BladeX0(side), X["BladeY"]
    xs = x0 - X["LedgeW"] if side == "Plain" else x0 + X["BladeT"]
    ledge = Box(xs, xs + X["LedgeW"], y0 + 2.0, y1 - 2.0, 0.0, X["LedgeH"])
    return Handed(FlatBlade(side).fuse(ledge).removeSplitter())


Blades = {side: BuildBlade(side) for side in ("Lobe", "Plain")}
BladeBodies = {s: Handed(Box(BladeX0(s), BladeX0(s) + X["BladeT"], X["BladeY"][0], X["BladeY"][1], 0.0, X["BladeH"]))
               for s in ("Lobe", "Plain")}
Nubs = Part.makeCompound([Handed(ProfileYZ(NubProfile(y), BladeX0("Lobe"), X["BladeT"])) for y in X["NubY"]])


def BladesAt(fork, deck):
    return [At(Blades[s], 0, fork, deck) for s in ("Lobe", "Plain")]


def BladeCarrier():
    """Both blades in one laser cut sheet part, as they would be cut: x 0..BladeT, the sheet in the y-z plane."""
    gap, rail, mid, web, t = 2.0, 6.0, 5.0, 6.0, X["BladeT"]
    y0, y1 = X["BladeY"]
    hLobe, hPlain = X["BladeH"] + X["NubH"], X["BladeH"]
    rows = [("Lobe", rail + gap, hLobe), ("Plain", rail + gap + hLobe + gap + mid + gap, hPlain)]
    width = rows[1][1] + hPlain + gap + rail
    part = Box(0, t, y0 - gap - web, y1 + gap + web, 0, width)
    for _, z, h in rows:
        part = part.cut(Box(-1, t + 1, y0 - gap, y1 + gap, z - gap, z + h + gap))
    for side, z, h in rows:
        part = part.fuse(At(FlatBlade(side), -BladeX0(side), 0, z))
        for yc in X["SnapY"]:
            part = part.fuse(Box(0, t, yc - X["SnapW"] / 2, yc + X["SnapW"] / 2,
                                 z + X["BladeH"] - X["SnapRecess"][1], z + h + gap))
    return part.removeSplitter()


# ---------------------------------------------------------------- racks
def CombX0(side):
    return X["BuildX"] + (X["CombXPlain"] - X["CombT"] if side == "Plain" else X["CombXLobe"])


def SpineY(rack):
    return X["CassetteSpineY"] if rack == "B" else X["RackSpineY"]


def CombTooth(rack, side, i):
    """One comb tooth with its two pins."""
    y0, y1 = (SpineY("B")[1], X["CassetteToothTip"]) if rack == "B" else (X["RackToothTip"], SpineY("A")[0])
    z, yc = Motion.SlotZ(rack, i) + X["TabBottom"], Motion.MaskY[rack]
    b, t = X["PinBase"] / 2, X["PinTop"] / 2
    pts = [(y0, z - X["CombToothH"]), (y1, z - X["CombToothH"]), (y1, z)]
    for yp in (yc + X["PinY"], yc - X["PinY"]):
        pts += [(yp + b, z), (yp + t, z + X["PinH"]), (yp - t, z + X["PinH"]), (yp - b, z)]
    return Handed(ProfileYZ(pts + [(y0, z)], CombX0(side), X["CombT"]))


def CombTeeth(rack, slots):
    return [CombTooth(rack, side, i) for side in ("Lobe", "Plain") for i in slots if 0 <= i < Motion.Counts[rack]]


def CombZ(rack):
    z = Motion.SlotZ(rack, 0) + X["TabBottom"], Motion.SlotZ(rack, Motion.Counts[rack] - 1) + X["TabBottom"]
    return z[0] - X["CombToothH"] - X["CombMargin"], z[1] + X["TieUp"]


def Comb(rack, side):
    x0, (y0, y1), (z0, z1) = CombX0(side), SpineY(rack), CombZ(rack)
    c = Handed(Box(x0, x0 + X["CombT"], y0, y1, z0, z1))
    for i in range(Motion.Counts[rack]):
        c = c.fuse(CombTooth(rack, side, i))
    return c.removeSplitter()


def RackTies():
    """Stand-ins for the parts that join each rack's two combs."""
    x0, x1 = CombX0("Plain"), CombX0("Lobe") + X["CombT"]
    out = {}
    for rack, name in (("B", "Cassette"), ("A", "Rack")):
        (y0, y1), (z0, z1) = SpineY(rack), CombZ(rack)
        out[name + "TieBottom"] = Handed(Box(x0, x1, y0, y1, z0 - 5.0, z0))
        out[name + "TieTop"] = Handed(Box(x0, x1, y0, y1, z1, z1 + 4.0))
        if rack == "A":
            out["RackBack"] = Handed(Box(x0, x1, y1, y1 + 3.0, z0 - 5.0, z1 + 4.0))
    return out


# ---------------------------------------------------------------- deck, relative to its datum (the blades' lower edge)
def BuildLanes():
    """The two side lanes of the deck under the blades: frame, crash beds, pinions, shoes, belts."""
    out = {}
    y0, y1 = X["DeckY"]
    zPin = 0.6 - X["PinionR"]
    for side, sgn in (("Plain", -1), ("Lobe", 1)):
        xb0 = BladeX0(side)
        xb1 = xb0 + X["BladeT"]
        outer = xb0 if sgn < 0 else xb1                     # the blade's outboard face
        mid = (xb0 + xb1) / 2
        lane = (xb0 - 3.0, xb1 + 2.0) if sgn < 0 else (xb0 - 3.0, xb1 + 3.0)
        out["Side" + side] = Box(lane[0], lane[1], y0, y1, -34.0, -26.0)
        out["BedFront" + side] = Box(xb0, xb1, 134.0, 176.0, -3.0, -0.2)
        out["BedRear" + side] = Box(xb0, xb1, 204.0, 241.0, -3.0, -0.2)
        for k, yp in enumerate(X["PinionY"]):
            out["Pinion%s%d" % (side, k + 1)] = CylX(X["PinionR"] - 0.4, xb0, xb1, yp, zPin)
            a, b = sorted((mid - sgn * 8.5, mid + sgn * 2.0))
            out["Shaft%s%d" % (side, k + 1)] = CylX(2.5, a, b, yp, zPin)
        ledge = outer + sgn * X["LedgeW"]
        for k, ys in enumerate(X["StationY"]):
            a, b = sorted((ledge + sgn * 1.6, outer + sgn * 0.05))
            c, d = sorted((ledge + sgn * 0.1, outer - sgn * 1.0))
            out["Shoe%s%d" % (side, k + 1)] = Box(a, b, ys - 5.0, ys + 5.0, -1.6, X["ShoeTop"]).cut(
                Box(c, d, ys - 6.0, ys + 6.0, -0.1, X["LedgeH"] + 0.1))
        xBelt = mid - 3.0 - sgn * 5.0
        for name, z in (("BeltUpper", -18.0), ("BeltLower", -24.0)):
            out[name + side] = Box(xBelt, xBelt + 6.0, X["PinionY"][0], X["PinionY"][-1], z, z + 1.0)
    out["CrossShaft"] = CylX(2.5, BladeX0("Plain") + 9.3, BladeX0("Lobe") + X["BladeT"] - 9.3, 190.0, zPin)
    return {n: Handed(s) for n, s in out.items()}


def BuildDeck():
    out = BuildLanes()
    bx = X["BuildX"]
    rx, ry = X["RodAxis"]
    out["SideLobe"] = out["SideLobe"].cut(CylZ(X["BushingR"] + 0.6, rx, ry, -40.0, -20.0))
    out["Plate"] = Box(bx - 50.0, bx + 62.0, 138.0, 263.0, -37.0, -33.8)
    for k, y in enumerate((139.6, 259.0)):
        out["Rib%d" % (k + 1)] = Box(274.0, 382.0, y, y + X["RibT"], -37.0 - X["RibH"], -37.0)
    out["ForkMotor"] = Box(bx - 21.0, bx + 21.0, 180.0, 222.0, -58.0, -37.0)
    (bx0, bx1), (y0, y1), (sx, sy) = X["BlockX"], X["BlockY"], X["ScrewAxis"]
    (r0, r1), (z0, z1) = X["RailY"], X["YokeRelZ"]
    out["RailBlock"] = Box(bx0, bx1, y0, y1, *X["BlockRelZ"]).cut(
        Box(X["RailX"][0] - 0.3, bx1 + 1, r0 - 0.3, r1 + 0.3, -60.0, 0.0))
    out["Bracket"] = Box(bx + 62.0, bx0, y0, 168.5, -46.0, -34.1).fuse(
        Box(394.0, bx0, y0, 168.5, z1, -34.1)).removeSplitter()
    out["NutYoke"] = CylZ(11.0, sx, sy, z0, z1).fuse([Box(394.0, 402.0, y0, sy, z0, z1), Box(394.0, 410.0, 163.5, sy, z0, z1)]
                                                     ).cut(CylZ(5.3, sx, sy, -70.0, 0.0)).removeSplitter()
    out["ScrewNut"] = CylZ(11.0, sx, sy, *X["NutFlangeRelZ"]).fuse(CylZ(5.1, sx, sy, *X["NutBodyRelZ"])).cut(
        CylZ(4.2, sx, sy, -80.0, 5.0))
    z0, z1 = X["BushingRelZ"]
    out["FarBushing"] = CylZ(X["BushingR"], rx, ry, z0, z1).cut(CylZ(X["RodR"], rx, ry, z0 - 1, z1 + 1))
    housing = CylZ(X["HousingR"], rx, ry, z0 + 4.0, z1 - 4.0).common(Box(230.0, 255.18, ry - 20.0, ry + 20.0, z0, z1)).fuse(
        Box(255.18, 272.0, ry - 11.0, ry + 11.0, -50.0, -37.0))
    out["FarHousing"] = housing.cut(CylZ(X["BushingR"], rx, ry, z0 - 1, z1 + 1))
    return out


Deck = BuildDeck()
Guided = ("Bracket", "RailBlock", "NutYoke", "ScrewNut", "FarBushing", "FarHousing")     # they ride on the fixed guides


def DeckAt(deck, names=None):
    return {n: At(s, 0, 0, deck) for n, s in Deck.items() if names is None or n in names}


FreeDeck = [n for n in Deck if n not in Guided]


# ---------------------------------------------------------------- fixed parts
def LoadLifts():
    """(fixed parts and seated sleeves, carriages with their follower's top at z 0) of both cartridge lifts."""
    doc = FreeCAD.openDocument(LiftsFile)
    fixed = {"Lift" + o.Name: o.Shape.copy() for o in doc.getObject("Fixed").Group}
    moving = {"Carriage" + o.Name: o.Shape.copy() for o in doc.getObject("Carriages").Group}
    FreeCAD.closeDocument(doc.Name)
    return fixed, moving


LiftParts, Carriages = LoadLifts()


def Stack(stack):
    x, y = I.Lifts["Axis"][stack]
    return CylZ(I.Lifts["CartR"], x, y, *I.Lifts["StackZ"][stack])


def BuildFixed():
    out = {}
    for n, b in I.Base.items():
        out["Base" + n] = Box(*b)
    x0, x1 = I.MemberDrawX
    for n, b in I.Members.items():
        out["Gantry" + n] = Box(max(b[0], x0), min(b[1], x1), *b[2:])
    out["ElevatorRail"] = Box(*X["RailX"], *X["RailY"], *X["RailZ"])
    out["ElevatorPost"] = Box(*X["PostX"], *X["PostY"], 20.0, X["PostTop"])
    sx, sy = X["ScrewAxis"]
    out["ElevatorScrew"] = CylZ(4.0, sx, sy, *X["ScrewZ"])
    out["ElevatorPulley"] = CylZ(X["PulleyR"], sx, sy, *X["PulleyZ"]).cut(CylZ(4.0, sx, sy, 0.0, 60.0))
    rx, ry = X["RodAxis"]
    top = I.Members["FrontMiddle"][5]
    rod = CylZ(X["RodR"], rx, ry, X["RodFootZ"], top)
    out["FarRod"] = rod
    out["FarFoot"] = Box(240.0, 259.8, ry - 11.0, ry + 11.0, 0.0, X["FootTop"]).cut(rod)
    (a0, a1), (y0, y1), r, t = X["TieArmX"], X["TieY"], X["TieEyeR"], X["TieT"]
    edge = [V(a0, y0, top), V(a1, y0, top), V(a1, ry, top), V(rx - r, ry, top), V(a0, ry - r, top)]
    arm = Part.Face(Part.makePolygon(edge + edge[:1])).extrude(V(0, 0, t))
    eye = CylZ(r, rx, ry, top, top + t).common(Box(a0 - r, a1, ry - 2 * r, ry + 2 * r, top - 1, top + t + 1))
    foot = Box(a0, X["TieFootX1"], y0, y1, top, top + t)
    out["FarTie"] = arm.fuse(eye).fuse(foot).cut(CylZ(X["TieHoleR"], rx, ry, top - 1, top + t + 1)).removeSplitter()
    out.update(LiftParts)
    out.update(StackF=Stack("F"), StackS=Stack("S"))
    return out


Fixed = BuildFixed()
FarSide = [n for n in Fixed if n.startswith("Far")]


def FixedParts(*prefixes):
    return {n: s for n, s in Fixed.items() if n.startswith(prefixes)}


# ---------------------------------------------------------------- head
def HeadEnvelope():
    """Gripper-B's published envelope over the presented mask, each radius grown by HeadMargin."""
    face = X["PresentZ"] + Levels["RingFace"]
    base = dict(R=face, P=face - I.RingOverPad)
    out = {}
    for name, r, b0, o0, b1, o1 in I.HeadTiers:
        z0, z1 = base[b0] + o0, base[b1] + o1
        if z1 - z0 > 0.01:
            out[name] = CylZ(r + I.HeadMargin, X["MaskX"], X["PassY"], z0, z1)
    return out


def LoadHeadLow():
    """The head proposal's parts near the mask, z 0 at the ring face, the lobe at 0 deg toward +x."""
    doc = FreeCAD.openDocument(os.path.join(HeadDir, "HeadProposal_LobeHold.FCStd"))
    groups = [{o.Label: o.Shape.copy() for o in g.Group} for g in doc.Objects
              if g.isDerivedFrom("App::DocumentObjectGroup")]
    FreeCAD.closeDocument(doc.Name)
    ringParts = next(g for g in groups if "Ring_proposal" in g)
    headParts = next(g for g in groups if "Leg_0" in g)
    finger = Part.makeBox(16, 20, 6, V(55, -10, -6))       # one lobe's lead-in fingers: all below the ring face
    ring = ringParts["Ring_proposal"]
    saddle = Part.read(os.path.join(HeadDir, SaddleFile))
    saddle.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    saddle.translate(V(61.0, 0, 7.0))
    low = V(0, 0, -10.0 - LobeTrim["Below"])
    beyond = Part.makeCylinder(90, 10, low).cut(Part.makeCylinder(LobeTrim["R"], 10, low))
    out = {}
    for a in (0, 120, 240):
        out["Finger%d" % a] = ring.common(Turned(finger, a))
        out["Saddle%d" % a] = Turned(saddle, a)
    out["Ring"] = ring.cut(Part.makeCompound([Turned(finger, a) for a in (0, 120, 240)]))
    out["Legs"] = At(Part.makeCompound([s for n, s in headParts.items() if n.startswith(("Leg", "Magnet_kc1_leg"))]),
                     0, 0, -2.125)
    out["Feet"] = Part.makeCompound([ringParts["Foot_A"], ringParts["Foot_B"]])
    out["Balls"] = Part.makeCompound([ringParts["Ball%d" % i] for i in range(1, 7)])
    trimmed = dict(out, Finger0=out["Finger0"].cut(beyond), Saddle0=out["Saddle0"].cut(beyond))
    return {False: out, True: trimmed}


_HeadLow = None


def HeadLow(trim=True, dz=0.0, dx=0.0, dy=0.0, turn=0.0, at=None):
    """The head's low parts over the presented mask, or with the ring face at (x, y, z): the mounted head turns its
    0 deg lobe toward -X."""
    global _HeadLow
    if _HeadLow is None:
        _HeadLow = LoadHeadLow()
    x, y, z = at or (X["MaskX"], X["PassY"], X["PresentZ"] + Levels["RingFace"])
    return {n: At(Turned(s, 180.0 + turn), x + dx, y + dy, z + dz) for n, s in _HeadLow[trim].items()}
