# X1P step 3, the motor tower with two motors: elevator, fork and rack B (issue 637, ADR-0046). It holds the numbers and
# draws every part; build_x1p_step3.py checks them, build_x1p_step3_files.py writes the print and laser files. It writes
# nothing. ASCII, mm. Nothing here was built yet.
#
# Frame: machine X, y from the front lower member's inner face to the rear, h above the bench, the tower at its final
# place. ShiftX moves the whole tower along X (Places): the parts are the same, only the base slides along the gantry.
# Parts that ride the elevator are drawn with the fork's underside at h 0 (z), the fork's own parts also with the center
# of its seat at y 0 (u). Place() puts them where they belong. Local x = X - Xc.
#
# Rack A is switched off (RackAOn): its place is kept free, and the member that will carry it holds the cables for now.
# The lifts for loose cartridges are not here either: each mask is stored with its cartridge in it (a set).
import functools
import math
import os
import sys

import FreeCAD as App
import Part

import x1p_cassette_b as B
import x1p_geom as G
import x1p_step3_inputs as I

V, P, Get = App.Vector, G.P, I.Get
Box, Cyl, Cone, Hex = G.Box, G.Cyl, G.Cone, G.Hex
PolyXY, PolyYZ, PolyXZ, Moved = G.PolyXY, G.PolyYZ, G.PolyXZ, G.Moved
P.update(
    insD=Get("InsertM4"),
    nutAF=Get("NutM2"),
    nutH=1.9,
    flank=0.05,
    brgOD=Get("BoreTwo") - 0.1,
    groove=(-66.0, Get("GrooveW"), 2.0),
    combT=Get("Sheet"),
    # lower than in step 2: with a 1.0 thick link bar and 1.0 of air over the pinion, a carried mask keeps 2.0
    pinZ=(-0.3, 1.2),
    toothH=1.8,
    beltZ=(-7.9, -0.8),  # 5.95 between the pulley's cone and its upper flange, for a belt 6 wide; step 2 has 5.65
)
Xc = P["xc"]
Places = {"first": 175.0, "final": 0.0}
RackAOn = False


def CylX(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def CylY(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def Mirrored(s):
    """The left lane's shapes on the right lane: the ledge at -70 comes to 59.5."""
    return s.mirror(V(-5.25, 0, 0), V(1, 0, 0))


# ---------------------------------------------------------------- heights and strokes
Pitch, Slots, Z0 = Get("Pitch"), 16, B.Z0
Clear, Lift = 8.1, 5.7  # a fork going in lies 8.1 under the mask's rest, 2.9 under the mask; then it rises by 5.7
SeatB, SeatHome = 74.5, 208.6  # y of a mask's center in rack B and at home, which is the fork's y there
ZHome, ZLow = 76.6, 74.6
RingOverFork = 10.65  # the head's ring face over the fork's underside when it takes a mask
ZHand = round(Get("RingFace") - RingOverFork, 2)
ZHigh = ZHand + 2.45
StopB, StopRear = 74.0, 311.9  # the fork's hard stops


def ZIn(n):
    return Z0 - Clear + Pitch * (n - 1)


def ZUp(n):
    return ZIn(n) + Lift


# ---------------------------------------------------------------- fork
PinY = (156.5, 244.5)
BarU = (-33.5, 48.5)  # the two link bars
BarThin, BarMid = 2.2, 1.2  # underside of a link bar over the pinions and the stops, and in its middle
SeatU = (0.0, 29.6)  # where a mask from rack B sits, and later one from rack A

# The two switches of the fork stand on the deck. Their levers run in a channel of the right rail, which holds them down
# at WebZ. A pad at z 0 presses a lever further, past its operating point SetZ. The channel lies beside the rail's body
# and beside the nuts of the link bars, so nothing but a pad can press a lever.
LaneX, Track, TrackWall = 48.2, (46.2, 50.2), 45.2
WebZ, SetZ, RampTop = 1.35, 0.45, 4.55
StripU = (-66.0, 88.5)
SwitchY = dict(B=152.0, A=254.8)
# B at full depth in rack B; both at home (B by a pad that is 1.0 longer, so that A opens first toward the rear)
Pads = ((75.2, 78.1), (-58.2, -56.0), (45.6, 46.8))
# Hard stops of the fork, 0.5 past full depth: two lugs under the right rail, each in its own lane with its own peg on
# the deck. The pegs end at z 1.7, and what passes over them is at 2.2 or higher.
LugA, LugB, LugAu, LugBu, PegTop, PegT = (41.8, 44.8), (38.0, 41.0), (-50.0, -45.9), (64.0, 69.0), 1.7, 6.0


def LeftRail():
    y0, y1 = -71.5, 88.5
    s = G.Rail(y0, y1, pocket=BarU)
    gx, gw, _ = P["groove"]
    a, b = gx - gw / 2, gx + gw / 2
    s = s.cut(PolyXZ([(a - 1.3, -1.0), (b + 1.3, -1.0), (b, 0.3), (a, 0.3)], y0 - 1, y1 + 1))
    # room for the head's fingers at the handover, at both seats
    for c in SeatU:
        s = s.cut(Box(-67.2, -50.0, c - 9.6, c + 9.6, P["hT"] - 0.8, 9.0))
    return s.removeSplitter()


def SwitchStrip():
    """The channel over the levers, with the rail's inner side down to z 0 beside it."""
    u0, u1 = StripU
    x0, x1 = TrackWall, 54.2
    t = 3.2
    top = [(u1, 5.0), (u1 - 4.0, 5.0), (u1 - 5.8, t), (u0 + 5.8, t), (u0 + 4.0, 5.0), (u0, 5.0)]
    s = PolyYZ([(u0, 0.0), (u1, 0.0)] + top, x0, x1)
    under = [(u0 - 1, -1.0), (u1 + 1, -1.0), (u1 + 1, RampTop + 1), (u1 - (RampTop - WebZ), WebZ)]
    under += [(u0 + (RampTop - WebZ), WebZ), (u0 - 1, RampTop + 1)]
    s = s.cut(PolyYZ(under, *Track))
    for a, b in Pads:
        q = [(a - WebZ, WebZ + 0.05), (a - WebZ, WebZ), (a, 0.0), (b, 0.0), (b + WebZ, WebZ), (b + WebZ, WebZ + 0.05)]
        s = s.fuse(PolyYZ(q, Track[0] - 0.1, Track[1] + 0.1))
    for yc in BarU:
        s = s.cut(Box(40.0, 50.8, yc - 10.1, yc + 10.1, 1.9, 9.0))
    return s


def RightRail():
    rl, rz, hl = P["rampL"], P["rampZ"], P["ledgeH"]
    y0, y1 = -71.5, 88.5
    s = PolyXY([(58.0, y0), (58.0, y1), (51.0, y1), (51.0, -34.0), (54.0, y0)], 0, P["hT"])
    s = s.cut(Box(49.0, 54.2, StripU[0], y1 + 1, -1.0, 2.0)).fuse(SwitchStrip())
    s = s.fuse(PolyYZ([(y0, 0), (y1, 0), (y1, rz), (y1 - rl, hl), (y0 + rl, hl), (y0, rz)], 57.5, 59.5))
    for yc in BarU:
        s = s.cut(Box(50.5, 55.6, yc - 9.1, yc + 9.1, P["linkZ"][0], 10))
        for dy in (-5, 5):
            s = s.cut(Cyl(P["m2hole"] / 2, 53.0, yc + dy, -1, 10)).cut(Hex(P["nutAF"], 53.0, yc + dy, -1, P["nutH"]))
    # four pegs for the mask, 1.0 high: a pair for each seat
    for yc in sorted(c + d for c in SeatU for d in (-20.0, 20.0)):
        s = s.fuse(Cyl(1.5, 56.0, yc, P["hT"] - 0.1, P["hT"] + 0.7))
        s = s.fuse(Cone(1.5, 1.0, 56.0, yc, P["hT"] + 0.7, P["hT"] + 1.0))
    s = s.fuse(Box(LugA[0], TrackWall + 0.1, *LugAu, 0.0, 3.2))
    # the arm of the second lug widens at 45 degrees toward its root, so it prints as a bridge
    arm = [(LugB[0], LugBu[0]), (TrackWall + 0.1, LugBu[0]), (TrackWall + 0.1, LugBu[1] + TrackWall + 0.1 - LugB[1])]
    s = s.fuse(PolyXY(arm + [(LugB[1], LugBu[1]), (LugB[0], LugBu[1])], 2.2, 3.2)).fuse(Box(*LugB, *LugBu, 0.0, 3.2))
    return s.removeSplitter()


def LinkBar(yc):
    k = P["linkZ"][1]
    under = [(-63.4, 2.6), (-57.0, 2.6), (-56.4, BarThin), (-33.0, BarThin), (-31.0, BarMid), (36.4, BarMid)]
    under += [(37.4, BarThin), (50.0, BarThin), (50.6, 2.6), (55.5, 2.6)]
    over = [(55.5, k), (50.6, k), (48.8, 3.2), (-55.8, 3.2), (-57.6, k), (-63.4, k)]
    s = PolyXZ(under + over, yc - 9.0, yc + 9.0)
    for x in (-60.6, 53.0):
        for dy in (-5, 5):
            s = s.cut(Cyl(1.15, x, yc + dy, 0, 9)).cut(Cone(1.15, 2.101, x, yc + dy, k - 0.95, k + 0.001))
    return s.removeSplitter()


# ---------------------------------------------------------------- deck
SpringsL = [G.Spring(y, sg, 0.8, 21.0) for y, sg in ((120.0, 1), (186.0, -1), (216.0, 1), (294.0, -1))]
SpringsR = [G.Spring(y, -1, 0.8, 21.0) for y in (169.0, 283.0)]
LB, FT = P["laneBot"], -16.2  # underside of the deck, top of its floor
Mot = (6.22, 200.5)  # fork motor; it slides 4.0 to each side for the belt's tension
ShaftTop = 0.2
ShimT = Get("ShaftLen") - (ShaftTop - LB)  # so that the shaft ends 1.0 under the link bars
ShimT = ShimT if ShimT > 0.4 else 0.0  # the 20 long shaft of the data sheet needs no shim: it ends at -0.2
BlockY, BlockZ, BlockHoles = (145.3, 172.3), (-47.7, -2.3), (148.8, 168.8)  # rail block of the elevator
FlatY = ((141.0, 144.2), (258.8, 262.0))  # two aluminum flats 1/8 x 5/8 on edge stiffen the deck
FlatX, FlatZ, FlatHoles = (-53.0, 61.5), (-16.9, -1.0), (-28.0, 16.0, 32.0)
KneeHoles, KneeNutZ = (
    (58.52, 155.5),
    (58.52, 162.5),
), -7.3  # screws of the yoke's flange, nuts sunk into the right lane
BossSeat = 58.7  # the heads of the screws into the rail block sit here, 8.5 before it
HousHoles = ((263.5 - Xc, 134.5), (263.5 - Xc, 168.5))  # screws of the bushing housing
# the moving cables: center of the cables at the arm and at the post, and their y
CableX, CableY, CableR = (405.0, 481.0), (294.8, 305.2), 38.0
CableD = Get("CableD")


def Flat(k, play=0.0):
    y0, y1 = FlatY[k]
    s = Box(FlatX[0] - play, FlatX[1] + play, y0 - play / 2, y1 + play / 2, *FlatZ)
    if play:  # the slot it goes into, open at the top
        return s.fuse(Box(FlatX[0] - play, FlatX[1] + play, y0 - play / 2, y1 + play / 2, -2.0, 0.5))
    s = s.cut(CylY(4.2, y0 - 1, y1 + 1, Mot[0], -10.8))
    for x in FlatHoles:
        s = s.cut(CylY(1.7, y0 - 1, y1 + 1, x, -9.0))
    return s.removeSplitter()


def SlotX(x, y, r, half, z0, z1):
    """A slot along x, half long to each side of (x, y)."""
    s = Box(x - half, x + half, y - r, y + r, z0, z1)
    return s.fuse(Cyl(r, x - half, y, z0, z1)).fuse(Cyl(r, x + half, y, z0, z1))


def CableArm():
    """At the rear right corner: the two moving cables hang from it, in a tie around its tip."""
    x = CableX[0] - Xc
    s = Box(60.0, x + 3.0, 288.0, 312.0, LB, -9.0)
    for y in CableY:
        s = s.cut(Cyl(CableD / 2 + 0.2, x, y, LB - 1, 0)).cut(
            Box(x, x + 9, y - CableD / 2 - 0.2, y + CableD / 2 + 0.2, LB - 1, 0)
        )
    return s.cut(Box(x - 7.7, x - 5.7, 287.0, 313.0, -17.0, -13.0))


def Deck():
    s = G.Lane(105.0, 309.0, SpringsL, list(PinY))
    s = s.fuse(Box(53.5, 62.7, 105.0, 309.0, LB, 0.0)).fuse(Box(-74.0, 62.7, 137.0, 266.0, LB, FT))
    # the right lane's wires, held by the left lane's walls turned round
    walls = G.Lane(105.0, 309.0, SpringsR, []).common(Box(-76.0, -70.2, 100, 320, -0.5, 5.0))
    s = s.fuse(Mirrored(walls))
    for w in SpringsR:
        a, b = sorted((w["root"], w["back"] - w["sg"] * 3))
        s = s.fuse(Box(62.0, 63.5, a, b, LB, 0.0))
    # two cross ribs, an aluminum flat beside each
    for y0 in (137.0, 262.0):
        s = s.fuse(Box(-57.8, 54.0, y0, y0 + 4.0, FT - 0.1, -1.0))
    for k in (0, 1):
        s = s.cut(Flat(k, 0.2))
        for x in FlatHoles:
            s = s.cut(CylY(1.7, FlatY[k][0] - 6, FlatY[k][1] + 6, x, -9.0))
    for x in FlatHoles:  # the front rib passes the stored sets, so its three screws are sunk
        s = s.cut(Part.makeCone(3.2, 1.7, 1.5, V(x, 137.0, -9.0), V(0, 1, 0)))
    # a hex key's way to the set screw of the motor's pulley
    s = s.cut(Box(Mot[0] - 4.0, Mot[0] + 4.0, 136, 142, -14.5, -7.2))
    for y in PinY:
        s = s.cut(Cyl(P["insD"] / 2, P["pinX"], y, LB - 1, P["insTop"]))
    # boss on the elevator's rail block, its screws from the left
    s = s.fuse(Box(62.0, 67.22, *BlockY, LB, BlockZ[1]))
    for y in BlockHoles:
        s = s.cut(CylX(1.7, 50, 70, y, -15.0)).cut(CylX(3.3, 30, BossSeat, y, -15.0))
    # fork motor
    for sx in (-15.5, 15.5):
        for sy in (-15.5, 15.5):
            s = s.cut(SlotX(Mot[0] + sx, Mot[1] + sy, 1.7, 4.0, LB - 1, FT + 1))
    s = s.cut(SlotX(*Mot, 11.3, 4.0, LB - 1, FT + 1))
    for n in SwitchY:
        x, y = BracketHole(n)
        s = s.cut(Cyl(1.7, x, y, LB - 1, FT + 1)).cut(Hex(5.7, x, y, LB - 1, LB + 2.2))
    # pegs of the fork's hard stops
    ya, yb = StopRear + LugAu[1], StopB + LugBu[0]
    s = s.fuse(Box(*LugA, ya, ya + PegT, FT - 0.1, PegTop)).fuse(Box(LugA[0], 53.6, ya, ya + PegT, LB, -5.0))
    s = s.fuse(Box(*LugB, yb - PegT, yb, FT - 0.1, PegTop)).fuse(Box(LugB[0], 53.6, yb - PegT, yb + 3.0, LB, -5.0))
    for x, y in KneeHoles:
        s = s.cut(Cyl(1.7, x, y, LB - 1, 0.5)).cut(Hex(5.8, x, y, KneeNutZ, 0.5))
    for x, y in HousHoles:
        s = s.cut(Cyl(P["insD"] / 2, x, y, LB - 1, LB + 7.0))
    s = s.fuse(CableArm())
    # ties for the wires on the floor
    for x, y in ((34.5, 180.0), (34.5, 235.0)):
        for d in (-3.5, 1.5):
            s = s.cut(Box(x + d, x + d + 2.0, y - 2.5, y + 2.5, LB - 1, FT + 1))
    s = s.cut(Box(53.0, 64.0, *Window))  # the way in for the cables' cores
    # mask sensor: two screws up through the floor for the emitter, two through the right lane for the receiver. Their
    # holes are slots along y, because the place of the lens in its housing is not measured yet.
    for x, y in EmitterHoles:
        s = s.cut(Box(x - 1.7, x + 1.7, y - 1.5, y + 1.5, LB - 1, FT + 1))
        s = s.cut(Cyl(1.7, x, y - 1.5, LB - 1, FT + 1)).cut(Cyl(1.7, x, y + 1.5, LB - 1, FT + 1))
    for y, z in ReceiverHoles:
        s = s.cut(Box(50.0, 70.0, y - 1.0, y + 1.0, z - 1.7, z + 1.7))
        s = s.cut(CylX(1.7, 50, 70, y - 1.0, z)).cut(CylX(1.7, 50, 70, y + 1.0, z))
    return s.removeSplitter()


# ---- the fork's switches: Omron D2F-01FL3. Its operating point lies 8.5 +-1.2 over its hole axis (data sheet)
SwZ = SetZ - 8.5
SwSide = dict(B=1, A=-1)  # to which side the lever's hinge and the body lie


def BracketHole(n):
    return LaneX - 11.0, SwitchY[n] + SwSide[n] * 6.0


SwitchHoles = (1.0, 7.5)  # the two holes, from the lever's end


def ForkSwitch(n):
    x, y, sg = LaneX, SwitchY[n], SwSide[n]
    span = lambda a, b: sorted((y + sg * a, y + sg * b))
    a, b = span(-2.5, 10.2)
    s = Box(x - 2.9, x + 2.9, a, b, SwZ - 1.5, SwZ + 5.0)
    s = s.fuse(Box(x - 0.5, x + 0.5, a + 1.0, b - 1.0, SwZ - 3.9, SwZ - 1.4))
    s = s.fuse(CylX(1.3, x - 1.5, x + 1.5, y, SetZ - 1.3)).fuse(
        Box(x - 1.5, x + 1.5, *span(0.0, 9.0), SwZ + 4.9, SwZ + 5.6)
    )
    for hy in SwitchHoles:
        s = s.cut(CylX(1.05, x - 4, x + 4, y + sg * hy, SwZ))
    return s.fuse(Box(x - 0.8, x + 0.8, *span(-0.8, 0.8), SwZ + 5.0, SetZ - 1.4)).removeSplitter()


def SwitchBracket(n):
    x, y, sg = LaneX, SwitchY[n], SwSide[n]
    a, b = sorted((y - sg * 3.0, y + sg * 10.7))
    xt = x - 2.95
    s = Box(xt - 3.0, xt, a, b, FT, SwZ + 4.0).fuse(Box(x - 16.0, xt, a, b, FT, FT + 3.0))
    # slots: the switch moves 1.6 up and down
    for hy in (y + sg * 1.0, y + sg * 7.5):
        s = s.cut(Box(xt - 4, xt + 1, hy - 1.1, hy + 1.1, SwZ - 1.6, SwZ + 1.6))
    return s.cut(Cyl(1.7, *BracketHole(n), FT - 1, FT + 4)).removeSplitter()


# ---- mask sensor: a beam pair (Adafruit 2168). The beam leaves the deck's floor under the mask, crosses the mask's
# frame outside every opening and ends over the deck's right edge. Two posts beside the mask do not fit: its tabs leave
# 3.4 on the left.
BeamY, BeamSlope = 233.0, 0.33
BeamFrom, BeamTo = (16.3, -4.616), (67.5, 12.28)  # x, z of the two lenses
HolderTop = 21.0  # the receiver's holder ends here, so that at the upper hard stop nothing reaches over h 351.4
# a piece of foil on top of a mask that lets infrared through, on its right rear tab where the beam comes out: x and y from
# the mask's center, thickness. Never on the underside, which lies on the film.
FoilX, FoilY, FoilT = (50.6, 60.6), (22.3, 27.5), 0.2
BeamL, BeamW, BeamT, LedEnd = Get("BeamL"), Get("BeamW"), Get("BeamT"), Get("LedEnd")
EmitterHoles, ReceiverHoles = ((0.5, 234.0), (0.5, 242.0)), ((229.5, -13.2), (236.5, -13.2))


def BeamDir():
    a = math.atan(BeamSlope)
    return V(math.cos(a), 0, math.sin(a))


def Slab(p, d, u, a, b, w, t):
    """A block on the point p: from a to b along u, w wide about it, from t[0] to t[1] along d."""
    c = d.cross(u)
    o = p.add(u.multiply(a)).add(V(c).multiply(-w / 2)).add(V(d).multiply(t[0]))
    u.normalize()
    m = App.Matrix(u.x, c.x, d.x, o.x, u.y, c.y, d.y, o.y, u.z, c.z, d.z, o.z, 0, 0, 0, 1)
    return Part.makeBox(b - a, w, t[1] - t[0]).transformGeometry(m)


def EmitterBlock(grow=0.0, open_=0.0):
    """The emitter's housing: 20 along y, its lens 5 from one end, the beam away from it to the right and up."""
    y0 = BeamY - LedEnd - grow
    d = BeamDir()
    side = V(-d.z, 0, d.x)
    p = V(BeamFrom[0], y0, BeamFrom[1])
    q = [(-BeamW / 2 - grow, grow), (BeamW / 2 + grow + open_, grow), (BeamW / 2 + grow + open_, -BeamT - grow)]
    q += [(-BeamW / 2 - grow, -BeamT - grow)]
    pts = [p.add(V(side).multiply(a)).add(V(d).multiply(b)) for a, b in q]
    return Part.Face(Part.makePolygon(pts + pts[:1])).extrude(V(0, BeamL + 2 * grow, 0))


def ReceiverAxes():
    d = BeamDir()
    return V(BeamTo[0], BeamY, BeamTo[1]), d, V(d.z, 0, -d.x)


def ReceiverProfile(u0, u1, t0, t1, y0, y1):
    """A block in the receiver's frame: u down along its long side from the lens, t away from the beam."""
    p, d, u = ReceiverAxes()
    pts = [p.add(V(u).multiply(a)).add(V(d).multiply(b)) for a, b in ((u0, t0), (u1, t0), (u1, t1), (u0, t1))]
    pts = [V(q.x, y0, q.z) for q in pts]
    return Part.Face(Part.makePolygon(pts + pts[:1])).extrude(V(0, y1 - y0, 0))


def Receiver():
    return ReceiverProfile(-LedEnd, BeamL - LedEnd, 0.0, BeamT, BeamY - BeamW / 2, BeamY + BeamW / 2)


def EmitterHolder():
    """A tilted pocket on the deck's floor, open at the top, with a foot for two M3."""
    y0, y1 = BeamY - LedEnd - 2.2, BeamY - LedEnd + BeamL + 2.2
    s = Box(5.6, 22.6, y0, y1, FT, -6.0).cut(Box(16.9, 30.0, y0 - 1, y1 + 1, -8.7, 0.0))
    s = s.fuse(Box(-3.6, 6.0, 230.0, 246.0, FT, FT + 3.6)).cut(EmitterBlock(0.15, 12.0))
    for x, y in EmitterHoles:
        s = s.cut(Cyl(1.7, x, y, FT - 1, FT + 5))
    return s.removeSplitter()


def ReceiverHolder():
    """A leg on the deck's right edge and a tilted pocket, open toward the mask."""
    y0, y1 = BeamY - BeamW / 2 - 2.2, BeamY + BeamW / 2 + 2.2
    p, d, u = ReceiverAxes()
    at = lambda a, b: (p.x + u.x * a + d.x * b, p.z + u.z * a + d.z * b)
    low, out = at(BeamL - LedEnd + 2.0, 0.0), at(BeamL - LedEnd + 2.0, BeamT + 2.0)
    leg = [(62.7, -19.5), (68.7, -19.5), (68.7, -9.0), out, at(8.0, BeamT + 2.0), at(8.0, 0.0), low, (66.0, -4.0)]
    leg += [(62.7, -4.0)]
    s = PolyXZ(leg, y0, y1).fuse(ReceiverProfile(-LedEnd - 2.0, BeamL - LedEnd + 2.0, 0.0, BeamT + 2.0, y0, y1))
    s = s.cut(
        ReceiverProfile(
            -LedEnd - 0.2, BeamL - LedEnd + 0.2, -9.0, BeamT + 0.2, BeamY - BeamW / 2 - 0.2, BeamY + BeamW / 2 + 0.2
        )
    )
    for y, z in ReceiverHoles:
        s = s.cut(CylX(1.7, 60, 70, y, z))
    return s.cut(Box(40.0, 95.0, y0 - 1, y1 + 1, HolderTop, 60.0)).removeSplitter()


def Beam(r=1.0):
    """The beam as a thin rod between the two lenses, for the pictures and the check that a mask cuts it."""
    a, b = V(BeamFrom[0], BeamY, BeamFrom[1]), V(BeamTo[0], BeamY, BeamTo[1])
    return Part.makeCylinder(r, a.distanceToPoint(b), a, b.sub(a))


# ---------------------------------------------------------------- under the deck: yoke with nut, bushing housing
ScrewXY, RodXY = (399.6, 177.5), (251.18, 151.5)
TongZ = (-50.2, -46.2)  # the yoke's tongue: the nut hangs under it, and it lands on the lower hard stop
TongX = 386.0  # its left side presses the home switch
NutTop, NutLow = TongZ[0], TongZ[0] - Get("NutFlangeT")
NutScrews = tuple(
    (ScrewXY[0] + Get("NutCircle") / 2 * c, ScrewXY[1] + Get("NutCircle") / 2 * s) for c, s in ((0, 1), (-1, 0), (1, 0))
)


def Yoke():
    """An upright plate on the rail block's lower holes, a flange up against the deck, and the tongue for the nut."""
    x0, x1 = 393.5, 398.0
    s = Box(x0, x1, 145.3, 190.0, TongZ[0], LB).cut(Box(390, 400, 172.8, 195, TongZ[1] + 14.0, 0))
    s = s.fuse(Box(TongX, x1, 158.0, 190.0, *TongZ))
    s = s.fuse(Cyl(11.0, *ScrewXY, *TongZ).cut(Box(380, 420, 160, 172.9, -90, 0)))
    for y in BlockHoles:
        s = s.cut(CylX(1.7, 380, 400, y, -35.0))
    s = s.cut(Cyl(Get("NutBody") / 2 + 0.3, *ScrewXY, -90, 0))
    for x, y in NutScrews:
        s = s.cut(Cyl(1.7, x, y, -90, -40)).cut(Cyl(3.2, x, y, TongZ[1], TongZ[1] + 15.0))
    # flange under the deck's right lane; its underside slopes, so the part prints on its tongue without supports
    s = s.fuse(PolyXZ([(384.5, LB), (x0 + 0.1, LB), (x0 + 0.1, LB - 13.3), (384.5, LB - 4.2)], 151.5, 171.7))
    for x, y in KneeHoles:
        s = s.cut(Cyl(1.7, x + Xc, y, LB - 5, LB + 1)).cut(Cyl(3.2, x + Xc, y, -60.0, LB - 4.2))
    for y in BlockHoles:
        s = s.cut(CylX(3.1, 380, x0, y, -35.0))
    return s.removeSplitter()


def ElevatorNut():
    s = Cyl(Get("NutFlange") / 2, *ScrewXY, NutLow, NutTop)
    s = s.fuse(Cyl(Get("NutBody") / 2, *ScrewXY, NutLow, NutLow + Get("NutLen")))
    for x, y in NutScrews:
        s = s.cut(Cyl(1.75, x, y, -90, 0))
    return s.cut(Cyl(4, *ScrewXY, -90, 0)).removeSplitter()


BushZ = (-21.0 - Get("BushLen"), -21.0)


def Housing():
    x, y = RodXY
    s = Cyl(11.2, x, y, BushZ[0] - 1.2, LB).fuse(Box(x, 270.0, y - 22.0, y + 22.0, LB - 6.0, LB))
    s = s.fuse(Box(x, 262.3, y - 3, y + 3, -40.0, LB - 5.8))
    s = s.cut(Cyl(7.55, x, y, BushZ[0], LB + 1)).cut(Cyl(5.0, x, y, -60, 0))
    for a, b in HousHoles:
        s = s.cut(Cyl(2.2, a + Xc, b, -30, 0)).cut(Cyl(4.1, a + Xc, b, -30, LB - 3.0))
    return s.removeSplitter()


# ---------------------------------------------------------------- base
# 2020 members on the bench, h 0 to 20: X and y ranges. The gantry leaves 456.8 between its lower members, and the base
# keeps 2.0 to both, so that it slides along them
Members = {
    "base front member": (253.1, 488.0, 2.0, 22.0),
    "base left rail": (260.0, 280.0, 22.0, 454.8),
    "base right rail": (488.0, 508.0, 2.0, 454.8),
    "base front cross member": (280.0, 488.0, 128.8, 148.8),
    "base stub": (431.0, 488.0, 148.8, 168.8),
    "base rear cross member": (280.0, 488.0, 225.0, 245.0),
    "base cassette member": (316.5, 336.5, 22.0, 128.8),
}
RackAMember = (280.0, 488.0, 390.0, 410.0)
PostTop = ZHigh + BlockZ[1]  # the deck's boss meets the post's cap there
RailZ = (23.0, PostTop)
PostXY = (411.0, 431.0, 148.8, 168.8)
CablePost = (488.0, 508.0, 290.0, 310.0)
CablePostZ = (20.0, 228.0)
# corner brackets: corner point and the two directions of its legs; they are cast 20 x 20 brackets, 18 wide
Corners = (
    ("front member, left rail", (280.0, 22.0, 10.0), (1, 0, 0), (0, 1, 0)),
    ("front member, right rail", (488.0, 22.0, 10.0), (-1, 0, 0), (0, 1, 0)),
    ("front cross member, left rail", (280.0, 148.8, 10.0), (1, 0, 0), (0, 1, 0)),
    ("front cross member, right rail", (488.0, 128.8, 10.0), (-1, 0, 0), (0, -1, 0)),
    ("stub, right rail", (488.0, 168.8, 10.0), (-1, 0, 0), (0, 1, 0)),
    ("stub, elevator post", (431.0, 158.8, 20.0), (1, 0, 0), (0, 0, 1)),
    ("rear cross member, left rail", (280.0, 225.0, 10.0), (1, 0, 0), (0, -1, 0)),
    ("rear cross member, right rail", (488.0, 245.0, 10.0), (-1, 0, 0), (0, 1, 0)),
    ("cassette member, front member", (336.5, 22.0, 10.0), (1, 0, 0), (0, 1, 0)),
    ("cassette member, front cross member", (316.5, 128.8, 10.0), (-1, 0, 0), (0, -1, 0)),
    ("cable post, front", (498.0, 290.0, 20.0), (0, -1, 0), (0, 0, 1)),
    ("cable post, rear", (498.0, 310.0, 20.0), (0, 1, 0), (0, 0, 1)),
    ("stub left, front member", (273.1, 12.0, 20.0), (1, 0, 0), (0, 0, 1)),
    ("stub right, front member", (398.0, 12.0, 20.0), (1, 0, 0), (0, 0, 1)),
)


def Corner(p, a, b):
    p, a, b = V(*p), V(*a), V(*b)
    w = a.cross(b)
    o = p.add(V(w).multiply(-9.0))
    f = Part.Face(Part.makePolygon([o, o.add(V(a).multiply(20)), o.add(V(b).multiply(20)), o]))
    return f.extrude(V(w).multiply(18.0))


def Strap(x0, x1, y0, y1, holes):
    s = Box(x0, x1, y0, y1, Get("GantryLowTop"), Get("GantryLowTop") + 5.0)
    for x, y in holes:
        s = s.cut(Cyl(2.2, x, y, 10, 40))
    return s


# straps over the gantry's lower members: X and y ranges, holes
Straps = {
    "strap front left": (296.0, 322.0, -18.0, 21.0, ((302.0, -10.0), (316.0, -10.0), (302.0, 12.0), (316.0, 12.0))),
    "strap front right": (350.0, 376.0, -18.0, 21.0, ((356.0, -10.0), (370.0, -10.0), (356.0, 12.0), (370.0, 12.0))),
    "strap rear left": (261.0, 279.0, 420.0, 477.0, ((270.0, 428.0), (270.0, 446.0), (270.0, 468.8))),
    "strap rear right": (489.0, 507.0, 420.0, 477.0, ((498.0, 428.0), (498.0, 446.0), (498.0, 468.8))),
}
# the gantry's own members near the tower; they do not move with it
Gantry = {
    "gantry front lower member": (230.0, 720.0, -20.0, 0.0, 0.0, Get("GantryLowTop")),
    "gantry front middle bar": (230.0, 720.0, -20.0, 0.0, Get("GantryMidTop") - 20.0, Get("GantryMidTop")),
    "gantry front top bar": (230.0, 720.0, -20.0, 0.0, 400.0, 420.0),
    "gantry rear lower member": (230.0, 720.0, 456.8, 476.8, 0.0, Get("GantryLowTop")),
}


def PostFoot():
    s = Box(411.0, 431.0, 128.8, 148.8, 20, 50).fuse(Box(366.0, 411.0, 128.8, 143.5, 20, 34))
    s = s.fuse(PolyXZ([(411.1, 33.9), (411.1, 50), (395.0, 33.9)], 128.8, 143.5))
    for z in (29.0, 42.0):
        s = s.cut(CylY(2.2, 120, 150, 421.0, z)).cut(CylY(4.1, 120, 133.8, 421.0, z))
    for x in (373.0, 389.0):
        s = s.cut(Cyl(2.2, x, 138.8, 19, 60)).cut(Cyl(4.1, x, 138.8, 26.0, 60))
    return s.removeSplitter()


CapT = 9.0


def PostCap():
    """Closes the post and is the upper hard stop: the deck's boss meets its lip. The lip is short, because a set that
    leaves slot 16 passes in front of it. The motor can push about 150 N (0.13 Nm on Tr8x2, efficiency 0.36). At CapT 9
    that bends the cap at its screw with about 30 MPa."""
    z = PostTop
    s = Box(395.6, 431.0, 148.8, 168.8, z, z + CapT).cut(Box(397.4, 411.0, 140, 180, z - 8, z + 1.4))
    s = s.cut(Box(412.0, 440.0, 148.0, 152.0, z - 1.0, z + CapT + 1))  # a wire of the deck passes here
    s = s.cut(Cyl(2.6, 421.0, 158.8, z - 8, z + CapT + 1))
    return s.cut(Cone(2.6, 5.0, 421.0, 158.8, z + CapT - 2.4, z + CapT + 0.01))


# ---- far rod: it guides the deck's left side
RodZ = (6.0, Get("GantryMidTop") + 5.0)
TieT, TieSeat = 6.4, 3.2  # its two screws sit in recesses, so that nothing stands above the tie
TieHoles = ((270.0, -10.0), (308.0, -10.0))


def RodFoot():
    x, y = RodXY
    s = Box(243.0, 259.8, y - 19.0, y + 19.0, 0, 19.0).cut(Cyl(4.05, x, y, RodZ[0], 30))
    for dy in (-13.0, 13.0):
        s = s.cut(CylX(2.2, 240, 262, y + dy, 10.0)).cut(CylX(4.1, 240, 254.8, y + dy, 10.0))
    return s.cut(CylX(1.65, 240, 252, y, 13.0)).removeSplitter()  # M4 set screw, its thread cut by the screw


def RodTie():
    """Holds the rod's upper end: a blind hole for the rod, two screws into the gantry's front middle bar. Its arm is
    narrow beside the rack, whose bars reach X 253.19, so that the rack lifts straight out past it."""
    x, y = RodXY
    z = Get("GantryMidTop")
    arm = [(240.98, -19.0), (251.9, -19.0), (251.9, 44.0), (255.18, 47.28), (255.18, y), (240.98, y)]
    face = Part.Face(Part.makePolygon([V(a, b, z) for a, b in arm + arm[:1]]))
    s = face.extrude(V(0, 0, TieT)).fuse(Cyl(8.0, x, y, z, z + TieT))
    s = s.fuse(Box(240.98, 320.0, -19.0, -1.0, z, z + TieT)).cut(Cyl(4.1, x, y, z - 1, RodZ[1] + 0.4))
    for a, b in TieHoles:
        s = s.cut(Cyl(2.2, a, b, z - 1, z + 9)).cut(Cyl(5.0, a, b, z + TieSeat, z + 9))
    return s.removeSplitter()


# ---------------------------------------------------------------- elevator drive
MotorXY = (444.0, 198.2)
PulT = 30  # both pulleys: 30 teeth, a closed loop of 158
PulZ, PulBeltZ = (1.6, 9.8), (2.3, 8.3)
TrayBolts = ((362.0, 156.0), (362.0, 200.0), (413.3, 204.8), (439.5, 216.4))
LipHoles = ((357.0, 138.8), (357.0, 235.0))
ScrewZ = (2.0, 302.0)
MotorFace = 2.4 + Get("ShaftLen")  # so the shaft reaches past the set screw of its pulley, for any shaft
MotorSeat = MotorFace - 5.5  # the washers of the motor's screws, in the drive top


def Along():
    dx, dy = MotorXY[0] - ScrewXY[0], MotorXY[1] - ScrewXY[1]
    d = math.hypot(dx, dy)
    return math.degrees(math.atan2(dy, dx)), d


def Stadium(r, z0, z1, ext=0.0):
    """Around both axes of the drive."""
    a, d = Along()
    s = SlotX((d + ext) / 2, 0.0, r, (d + ext) / 2, z0, z1).removeSplitter()
    s.rotate(V(0, 0, 0), V(0, 0, 1), a)
    return Moved(s, *ScrewXY)


def SlotAlong(x, y, r, z0, z1, half=2.5):
    s = SlotX(0.0, 0.0, r, half, z0, z1).removeSplitter()
    s.rotate(V(0, 0, 0), V(0, 0, 1), Along()[0])
    return Moved(s, x, y)


def DrivePlan(z0, z1):
    s = Box(350.0, 410.8, 149.0, 212.0, z0, z1).fuse(Stadium(17.0, z0, z1))
    for x, y in TrayBolts[2:]:
        s = s.fuse(Cyl(6.5, x, y, z0, z1))
    return s.cut(Box(410.8, 500, 140, 169.0, -1, 50))


def DrivePocket(z0, z1):
    """Room for the belt and both pulleys. It is narrow between them, because the wall is thin beside the elevator post."""
    return Stadium(11.2, z0, z1).fuse(Cyl(12.8, *ScrewXY, z0, z1)).fuse(SlotAlong(*MotorXY, 12.8, z0, z1))


def DriveTray():
    s = DrivePlan(0.0, 10.0).cut(DrivePocket(1.2, 11.0))
    for x, y in TrayBolts:
        s = s.cut(Cyl(2.2, x, y, -1, 11)).cut(Cyl(4.1, x, y, -1, 4.4))
    return s.removeSplitter()


def DriveTop():
    """Bearing plate and motor mount in one, with the lower hard stop and two saddles over the base's cross members."""
    mx, my = MotorXY
    s = DrivePlan(10.0, 16.3).fuse(Box(mx - 21.5, mx + 21.5, my - 21.5, my + 21.5, 10.0, MotorFace))
    for x, y in TrayBolts[:3]:
        s = s.fuse(Cyl(5.8, x, y, 10.0, 18.6))
    # a saddle ends in a foot beyond its member, so its underside prints as a bridge
    s = s.fuse(Box(350.0, 364.5, 122.0, 128.4, 10.0, 24.5)).fuse(Box(350.0, 364.5, 128.3, 149.1, 20.0, 24.5))
    s = s.fuse(Box(350.0, 364.5, 149.0, 162.0, 16.0, 24.5)).fuse(Box(350.0, 364.5, 195.0, 224.8, 10.0, 24.5))
    s = s.fuse(Box(350.0, 364.5, 224.7, 245.5, 20.0, 24.5)).fuse(Box(350.0, 364.5, 245.4, 251.8, 10.0, 24.5))
    # flanged bearing 608 from below, motor from above
    s = s.cut(Cyl(11.05, *ScrewXY, 9, 20)).cut(Cyl(12.8, *ScrewXY, 9, 11.6)).cut(SlotAlong(mx, my, 11.4, 9, 40))
    for a in (-15.5, 15.5):
        for b in (-15.5, 15.5):
            s = s.cut(SlotAlong(mx + a, my + b, 1.7, 9, 40)).cut(SlotAlong(mx + a, my + b, 3.7, 9, MotorSeat))
    s = s.fuse(Box(386.5, 396.3, 158.0, 165.0, 16.2, ZLow + TongZ[0]))  # lower hard stop: the yoke's tongue lands here
    for x, y in TrayBolts:
        s = s.cut(Cyl(P["insD"] / 2, x, y, 9, 17.0))
    for x, y in LipHoles:
        s = s.cut(Cyl(2.2, x, y, 15, 30))
    return s.cut(Cyl(1.25, *HomeHole, 9, 20)).removeSplitter()


def BeltGrooves(teeth, z0, z1):
    """Grooves of a printed GT2 pulley, 0.8 deep and 1.3 wide, with a wider mouth: a belt's tooth is 0.75 high, about 1.1
    wide, and wider where it meets the belt. 0.1 a side is for the print."""
    r = teeth / math.pi - 0.254 - 0.15
    mouth = PolyXY([(r, -0.65), (r + 0.25, -0.88), (r + 0.25, 0.88), (r, 0.65)], z0, z1)
    one, out = Cyl(0.65, r, 0, z0, z1).fuse(mouth), []
    for i in range(teeth):
        s = one.copy()
        s.rotate(V(0, 0, 0), V(0, 0, 1), 360.0 * i / teeth)
        out.append(s)
    return Part.makeCompound(out)


def Pulley(bore):
    """A 30 tooth GT2 pulley, axis at 0, 0. bore 'motor': round, with a set screw through a groove of the teeth.
    bore 'screw': a flat in the bore, for the flat that is filed on the end of the elevator's screw."""
    ro = PulT * 2 / math.pi / 2 - 0.254
    z0, z1 = PulZ
    s = Cyl(10.7, 0, 0, z0, PulBeltZ[0]).fuse(Cyl(ro, 0, 0, z0, z1 - 0.4))
    # the upper flange is a cone, so it prints without supports; a small hub over it meets only the bearing's inner ring
    s = s.cut(BeltGrooves(PulT, PulBeltZ[0], PulBeltZ[1] + 0.3)).fuse(
        Cone(ro, 10.2, 0, 0, PulBeltZ[1] + 0.2, PulBeltZ[1] + 1.1)
    )
    s = s.fuse(Cyl(5.6, 0, 0, z1 - 0.5, z1))
    if bore == "motor":
        return s.cut(Cyl(2.55, 0, 0, 0, 20)).cut(CylX(1.25, 0, 12, 0, 5.3)).removeSplitter()
    hole = Cyl(4.1, 0, 0, 0, 20).cut(Box(3.1, 9, -9, 9, 0, 20))
    return s.cut(hole).cut(Cyl(5.2, 0, 0, 0, 2.6)).removeSplitter()


HomeHole = (375.0, 195.5)


# The home switch is a D2F-01FL3 like the fork's two, on its side: its lever points to the right and its hinge is on top.
# The left side of the yoke's tongue comes down past the lever and presses it, so an overrun cannot hurt it. The switch is
# set so that its operating point lies SetZ to the right of the tongue's side. It then closes as the tongue's lower edge
# meets the round of the lever's nose, and that is at the elevator's home.
NoseR = 1.3  # D2F data sheet
HomeX = TongX + SetZ - 8.5  # its hole axis
HomeNoseZ = ZHome + TongZ[0] - math.sqrt(NoseR**2 - (NoseR - SetZ) ** 2)
HomeSwitchHoles = tuple(HomeNoseZ + z for z in SwitchHoles)
HomeSlot = 1.5  # the bracket's slots let the switch move this much to each side


def HomeSwitch():
    x, z, y0, y1 = HomeX, HomeNoseZ, 182.1, 187.9
    s = Box(x - 1.5, x + 5.0, y0, y1, z - 2.5, z + 10.2).fuse(Box(x - 3.9, x - 1.4, 184.5, 185.5, z - 1.5, z + 9.2))
    s = s.fuse(CylY(NoseR, 183.5, 186.5, TongX + SetZ - NoseR, z)).fuse(Box(x + 4.9, x + 5.6, 183.5, 186.5, z, z + 9.0))
    s = s.fuse(Box(x + 5.0, TongX + SetZ - 1.4, 183.5, 186.5, z - 0.8, z + 0.8))
    for h in HomeSwitchHoles:
        s = s.cut(CylY(1.05, 180, 190, x, h))
    return s.removeSplitter()


def HomeBracket():
    x0, x1 = HomeX - 5.2, HomeX + 4.6
    s = Box(x0, x1, 188.1, 191.1, 16.3, HomeSwitchHoles[1] + 3.2).fuse(Box(369.0, x1, 188.1, 200.0, 16.3, 19.3))
    for z in HomeSwitchHoles:
        s = s.cut(Box(HomeX - HomeSlot - 1.1, HomeX + HomeSlot + 1.1, 187, 192, z - 1.1, z + 1.1))
    return s.cut(Cyl(1.7, *HomeHole, 10, 30)).removeSplitter()


# ---------------------------------------------------------------- rack B: the cassette with 16 slots on its seat
CombTop = (Slots - 1) * Pitch + 14.0  # over the lowest rest
HangV = 119.0  # the comb hangs on a screw at mid height, so its growth splits up and down
BarX = dict(L=(B.CombX["L"][0] - B.BarT, B.CombX["L"][0]), R=(B.CombX["R"][1], B.CombX["R"][1] + B.BarT))
BarZ = (64.0, Z0 + HangV + 10.0)
TieZ = (Z0 + CombTop - 3.6, Z0 + CombTop + 2.6)  # it stands on the combs, 3.6 over them
TabU, TabZ, ShoulderZ = (3.2, 12.0), B.FootZ + Get("Sheet"), B.FootTopIn + 1.0  # the comb's lower end, in the foot
BarScrewY = (20.0, 34.0)
HangY = B.Y0 + 13.0
FootScrews = ((307.25, 60.0), (345.75, 60.0))  # they hold the cassette down until it gets its draw latch
SeatScrews = ((326.5, 57.0), (326.5, 109.0))
SeatT = 6.0


def CombPoints():
    """The comb's outline (u, v) with its spine lengthened into the top tie, and a tab at its lower end for the foot. The
    tab ends one sheet's thickness over the plane of the foot's pads: a strip of the same sheet under it sets the height.
    """
    q = G.CombOutline(Slots)
    q[-2], q[-1] = (q[-2][0], CombTop), (q[-1][0], CombTop)
    (a, b), v0, v1 = TabU, TabZ - Z0, ShoulderZ - Z0
    foot = [(q[0][0], v1), (a - 0.8, v1), (a, v1 - 0.8), (a, v0), (b, v0), (b, v1 - 0.8), (b + 0.8, v1), (q[1][0], v1)]
    return foot + q[2:]


def Comb(side):
    """Its hang screw comes from outside through the bar into a thread that is tapped in the sheet: a nut or a head on the
    inside would be in the fork's way."""
    s = PolyYZ([(B.Y0 + u, Z0 + v) for u, v in CombPoints()], *B.CombX[side])
    return s.cut(CylX(1.65, B.CombX[side][0] - 1, B.CombX[side][1] + 1, HangY, Z0 + HangV))


def Bar(side):
    """An aluminum flat. Two screws below keep it upright. The hole for the comb is 1.2 too wide, so that the comb's height
    can be set."""
    s = Box(*BarX[side], B.Y0, B.Y0 + B.BarW, *BarZ)
    for y, z, r in [(HangY, Z0 + HangV, 2.6)] + [(y, 69.0, 2.1) for y in BarScrewY]:
        s = s.cut(CylX(r, BarX[side][0] - 1, BarX[side][1] + 1, y, z))
    return s


def CassetteFoot():
    """The foot for both ways to hold it: two M4 screws now, the draw latch later. Its top is one plane, the print bed."""
    s = B.Foot().cut(Box(300.0, 353.0, 60.0, 100.0, B.FootTopIn, B.FootTopIn + 9))
    # the pockets of combs and bars go right through: a floor there would hang in the air when the foot is printed
    for x0, x1 in ((B.CombX["L"][0] - 9.0, B.CombX["L"][0]), (B.CombX["R"][1], B.CombX["R"][1] + 9.0)):
        s = s.cut(Box(x0, x1, B.Y0 - 1, B.Y0 + B.BarW + 0.2, 55.0, B.BarFloor + 1.0))
    # step 2's slot for the comb is open in front; here it is closed again but for the comb's tab, and goes right through
    ya, yb = B.Y0 + TabU[0] - 0.15, B.Y0 + TabU[1] + 0.15
    for side, (c0, c1) in B.CombX.items():
        a, b = (c0, c1 + 0.3) if side == "L" else (c0 - 0.3, c1)
        s = s.fuse(Box(a, b, B.Y0, 42.0, B.FootZ + 1.0, B.FootTopIn))
        s = s.cut(Box(c0 - 0.15, c1 + 0.15, ya, yb, 55.0, B.FootTopIn + 1))
        for y in BarScrewY:
            s = s.cut(CylX(P["insD"] / 2, *((c0 - 1, c0 + 7.0) if side == "L" else (c1 - 7.0, c1 + 1)), y, 69.0))
    for x, y in FootScrews:
        s = s.cut(Cyl(2.2, x, y, 50, 90)).cut(Cyl(4.1, x, y, B.FootTopIn - 5.0, 90))
    for z in (59.46, 70.58):  # pilot holes of the latch's base
        s = s.cut(CylY(0.9, B.LatchFace - 0.5, B.LatchFace + 12.5, 326.5, z))
    return s.removeSplitter()


def CassetteSeat():
    """The rear seat, one print on the base's cassette member: the pad's stub, the wall that takes the latch's keeper,
    and a column under each of the two screws. The columns end 1.0 under the foot, so the screws pull it onto its pads.
    """
    z0 = B.StubZ[0]
    s = Box(300.0, 353.0, 50.0, 116.0, z0, z0 + SeatT).fuse(B.LatchPost())
    s = s.fuse(Box(300.0, 353.0, B.LatchFace, B.LatchFace + 14.0, z0, 48.5))
    for x, y in FootScrews:
        s = s.fuse(Cyl(6.0, x, y, z0, B.StubZ[1])).fuse(Box(x - 6, x + 6, y, B.LatchFace + 1, z0, B.StubZ[1]))
        s = s.cut(Cyl(P["insD"] / 2, x, y, B.StubZ[1] - 10.5, B.StubZ[1] + 1))
    for x, y in SeatScrews:
        s = s.cut(Cyl(2.2, x, y, z0 - 1, z0 + 9))
    for x in (322.54, 330.46):  # pilot holes of the latch's keeper
        s = s.cut(CylY(0.9, B.LatchFace - 0.5, B.LatchFace + 12.5, x, 42.79))
    return s.removeSplitter()


def TopTie():
    """It stands on the upper ends of both combs and keeps them apart."""
    s = Box(BarX["L"][0], BarX["R"][1], B.Y0, 30.0, *TieZ)
    for c0, c1 in B.CombX.values():
        s = s.cut(Box(c0 - 0.15, c1 + 0.15, B.Y0 - 1, B.Y0 + 26.3, TieZ[0] - 1, Z0 + CombTop))
    return s


# ---------------------------------------------------------------- cables at the post
ClampZ, SocketZ = (190.0, 210.0), (60.0, 90.0, 120.0)
LoopFixZ = ClampZ[0]
LoopLow = 48.0  # height of the bend's center when the deck is at its lower stop


def CableClamp():
    """On the post's front face; its nose holds both moving cables against the post's left face with two cable ties."""
    x = CableX[1]
    s = Box(x - 2.5, 506.0, 284.0, 290.0, *ClampZ).fuse(Box(x - 2.5, 488.0, 289.9, 312.0, *ClampZ))
    for y in CableY:
        s = s.cut(Cyl(CableD / 2 + 0.2, x, y, 180, 220)).cut(
            Box(x - 9, x, y - CableD / 2 - 0.2, y + CableD / 2 + 0.2, 180, 220)
        )
    for z in (193.0, 203.0):
        s = s.cut(Box(486.5, 489.0, 287.5, 313.0, z, z + 4.0)).cut(Box(x - 9, 488.1, 287.5, 289.5, z, z + 4.0))
    for z in (195.0, 205.0):
        s = s.cut(CylY(2.2, 280, 291, 498.0, z))
    return s.removeSplitter()


def SocketHolder():
    """A tube on the post's front face with three sockets toward the front: two motors and the signals. The screws are
    reached through the sockets' holes."""
    s = Box(487.0, 513.0, 258.0, 290.0, 42.0, 138.0).cut(Box(490.0, 510.0, 261.0, 286.0, 40, 140))
    for z in SocketZ:
        s = s.cut(CylY(Get("SocketD") / 2 + 0.1, 250, 265, 500.0, z))
    for z in (SocketZ[0], SocketZ[2]):
        s = s.cut(CylY(2.2, 280, 291, 498.0, z))
    return s.removeSplitter()


def LoopPath(zf):
    """Center line of a moving cable (X, h) with the fork's underside at zf: down from the arm, a half circle, up to the
    clamp. Also the height of the bend's center."""
    r = (CableX[1] - CableX[0]) / 2
    top = zf + LB
    length = (ZLow + LB - LoopLow) + (LoopFixZ - LoopLow) + math.pi * r
    c = (top + LoopFixZ + math.pi * r - length) / 2
    return c, top, r, length


# the plugs of the two cables lie on the deck's floor between its two wire ties: x0, x1, y0, y1, height. The fork motor's
# screws and their washers come up to x 29.3 when the motor slides for its belt
PlugRoom = (30.0, 45.0, 191.0, 222.0, 12.0)
# the cables' jackets end on the arm. Their cores run along the deck's right side to a window in the right lane: y, z
Window = (210.0, 222.0, -15.0, -7.0)
CoreWay = (
    (37.5, 206.5),
    (53.5, 216.0),
    (64.0, 216.0),
    (75.0, 226.0),
    (75.0, 288.0),
)  # x, y; round the receiver's holder


def CableLegs():
    """The parts of a moving cable's finished length: cores on the deck, loop, clamp and the rest to the lowest socket."""
    way = CoreWay + ((CableX[0] - Xc, CableY[0]),)
    deck = sum(math.dist(a, b) for a, b in zip(way, way[1:])) + 10.0
    clamp = ClampZ[1] + 5.0 - ClampZ[0]
    return deck, LoopPath(ZLow)[3], clamp, math.pi * CableR + ClampZ[1] + 5.0 - SocketZ[0]


# the elevator's count and its home switch must agree within this at each parking; the height chain counts on it
ParkCheck = 0.20


def Loop(zf, k):
    c, top, r, _ = LoopPath(zf)
    x0, x1, y, q = CableX[0], CableX[1], CableY[k], CableD / 2
    bend = Part.makeTorus(r, q, V(0, 0, 0), V(0, 1, 0)).common(Box(-99, 99, -9, 9, -99, 0))
    s = Moved(bend, (x0 + x1) / 2, y, c)
    if top > c:
        s = s.fuse(Cyl(q, x0, y, c, top + 11.0))
    return s.fuse(Cyl(q, x1, y, c, ClampZ[1] + 5.0))


# ---------------------------------------------------------------- masks and sets
NubHoles = ((20.0, 1.7), (-20.0, 1.7), (9.6, 2.5), (-9.6, 2.5))
Cache = {}


def Mask():
    """X1's public mask with four holes for the fork's pegs. Its stencil is a stand-in. Axis at 0, 0, underside at 0."""
    if "mask" not in Cache:
        tools = os.path.dirname(G.Here)
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import x1_tower_model as X1

        body = X1.MaskBody
        for dy, r in NubHoles:
            body = body.cut(Cyl(r, 56.0, dy, -10, 20))
        extras = [s for s in X1.Mask.Solids[len(X1.MaskBody.Solids) :]]
        Cache["mask"] = Part.makeCompound([body.removeSplitter()] + extras)
    return Cache["mask"]


def Cartridge():
    """The public filter cartridge: body, collar, plate, where it sits in the mask."""
    if "cartridge" not in Cache:
        d = os.path.join(os.path.dirname(os.path.dirname(G.OutDir)), "CAD", "06_filter_cartridge", "model")
        found = []
        for n in ("Body", "Collar", "Plate"):
            s = Part.Shape()
            s.read(os.path.join(d, "6-00_Cartridge_model_printed_flange_v01_%s.step" % n))
            found += s.Solids
        Cache["cartridge"] = Part.makeCompound(found)
    return Cache["cartridge"]


def Set():
    if "set" not in Cache:
        Cache["set"] = Part.makeCompound(Mask().Solids + Cartridge().Solids)
    return Cache["set"]


def StoredSet(n, what=None):
    return Moved(what or Set(), Xc, SeatB, Z0 + Pitch * (n - 1))


def CarriedSet(y, zf, what=None):
    return Moved(what or Set(), Xc, y, zf + P["hT"])


# ---------------------------------------------------------------- everything
Pla, Pet, Cat, Cut, Laser = "print PLA", "print PET-CF", "bought", "cut stock", "laser acrylic"


def ForkMotor():
    z = LB - ShimT
    s = Box(Mot[0] - 21.15, Mot[0] + 21.15, Mot[1] - 21.15, Mot[1] + 21.15, z - 21.5, z)
    return s.fuse(Cyl(11.0, *Mot, z, z + 2.0)).fuse(Cyl(2.5, *Mot, z, z + Get("ShaftLen"))).removeSplitter()


def ForkMotorShim():
    s = Box(Mot[0] - 21, Mot[0] + 21, Mot[1] - 21, Mot[1] + 21, LB - ShimT, LB).cut(Cyl(11.3, *Mot, -60, 0))
    for a in (-15.5, 15.5):
        for b in (-15.5, 15.5):
            s = s.cut(Cyl(1.7, Mot[0] + a, Mot[1] + b, -60, 0))
    return s


def ForkPulley():
    """GT2, 16 teeth, bore 5, for a 6 wide belt, its hub toward the motor."""
    s = Cyl(6.5, *Mot, -13.7, -7.4).fuse(Cyl(16 / math.pi - 0.254, *Mot, -7.5, -0.6)).fuse(Cyl(6.5, *Mot, -0.7, 0.1))
    return s.cut(Cyl(2.5, *Mot, -20, 5)).removeSplitter()


ForkBeltZ = (-6.85, -0.85)


def ForkBeltTangents(e, dx=0.0):
    """The three straight parts of the fork's belt, e outside its pitch line, the motor moved by dx: for each its start,
    its end, and the direction of its outward normal. Counterclockwise: front pinion, motor, rear pinion."""
    big, small = P["pulN"] / math.pi + e, 16 / math.pi + e
    wheels = [(P["pinX"], PinY[0], big), (Mot[0] + dx, Mot[1], small), (P["pinX"], PinY[1], big)]
    out = []
    for (xa, ya, ra), (xb, yb, rb) in zip(wheels, wheels[1:] + wheels[:1]):
        n = math.atan2(yb - ya, xb - xa) - math.acos((ra - rb) / math.hypot(xb - xa, yb - ya))
        out.append(((xa + ra * math.cos(n), ya + ra * math.sin(n)), (xb + rb * math.cos(n), yb + rb * math.sin(n)), n))
    return out


def ForkBeltLength(dx=0.0):
    """Length of the pitch line, and the teeth of the motor's pulley that are in the belt."""
    lines = ForkBeltTangents(0.0, dx)
    wrap = [(b[2] - a[2]) % (2 * math.pi) for a, b in zip(lines, lines[1:] + lines[:1])]  # motor, rear, front pinion
    length = sum(math.dist(a, b) for a, b, _ in lines)
    return length + (16 * wrap[0] + P["pulN"] * (wrap[1] + wrap[2])) / math.pi, 16 * wrap[0] / (2 * math.pi)


def ForkBelt():
    def Hull(e, z0, z1):
        s = PolyXY([q for a, b, _ in ForkBeltTangents(e) for q in (a, b)], z0, z1)
        for x, y, r in ((P["pinX"], PinY[0], P["pulN"]), (*Mot, 16), (P["pinX"], PinY[1], P["pulN"])):
            s = s.fuse(Cyl(r / math.pi + e, x, y, z0, z1))
        return s

    return Hull(0.4, *ForkBeltZ).cut(Hull(-0.24, ForkBeltZ[0] - 1, ForkBeltZ[1] + 1)).removeSplitter()


def ElevatorMotor():
    x, y = MotorXY
    z = MotorFace
    s = Box(x - 21.15, x + 21.15, y - 21.15, y + 21.15, z, z + 21.5).fuse(Cyl(11.0, x, y, z - 2.0, z))
    return s.fuse(Cyl(2.5, x, y, z - Get("ShaftLen"), z)).removeSplitter()


RailHoles = [RailZ[0] + (RailZ[1] - RailZ[0] - 275.0) / 2 + 25.0 * i for i in range(12)]


def ElevatorRail():
    """MGN12, cut so that its ends lie the same distance from a hole. The holes are the data sheet's."""
    s = Box(403, 411, 152.8, 164.8, *RailZ)
    for z in RailHoles:
        s = s.cut(CylX(3.0, 402, 407.5, 158.8, z)).cut(CylX(1.75, 407, 412, 158.8, z))
    return s


def ElevatorScrew():
    x, y = ScrewXY
    return Cyl(4, x, y, *ScrewZ).cut(Box(x + 3.0, x + 9, y - 9, y + 9, 0, ScrewZ[0] + 8.0))


def Bearing608():
    x, y = ScrewXY
    s = Cyl(11.0, x, y, 10.0, 17.0).fuse(Cyl(12.5, x, y, 10.0, 11.5)).cut(Cyl(4, x, y, 0, 30))
    return s.removeSplitter()


def PinionScrew(y):
    s = Cyl(3.8, P["pinX"], y, P["shoulderZ"], P["shoulderZ"] + 2.2)
    return s.fuse(Cyl(2.0, P["pinX"], y, P["shoulderZ"] - 16, P["shoulderZ"]))


@functools.lru_cache(None)
def Parts():
    """{name: dict(shape, group, make)}. Groups: fixed, elevator, fork, pinion."""
    out = {}

    def Add(name, shape, group, make, **more):
        out[name] = dict(shape=shape, group=group, make=make, **more)

    # ---- fork
    Add("fork left rail", Moved(LeftRail(), Xc), "fork", Pet)
    Add("fork right rail", Moved(RightRail(), Xc), "fork", Pet)
    for n, u in zip(("front", "rear"), BarU):
        Add("fork link bar " + n, Moved(LinkBar(u), Xc), "fork", Pet)
    # ---- on the deck
    Add("deck", Moved(Deck(), Xc), "elevator", Pla)
    for k in (0, 1):
        Add("deck flat %d" % (k + 1), Moved(Flat(k), Xc), "elevator", Cut)
    for k, w in enumerate(SpringsL):
        Add("deck wire L%d" % (k + 1), Moved(G.Wire(w, True), Xc), "elevator", Cut)
    for k, w in enumerate(SpringsR):
        Add("deck wire R%d" % (k + 1), Moved(Mirrored(G.Wire(w, True)), Xc), "elevator", Cut)
    for n in SwitchY:
        Add("fork switch " + n, Moved(ForkSwitch(n), Xc), "elevator", Cat)
        Add("switch bracket " + n, Moved(SwitchBracket(n), Xc), "elevator", Pla)
    pinion = G.Pinion().cut(Cyl(0.7, 8.0, 0.0, -20, P["hubZ"] + 1.0))
    pinion = pinion.cut(BeltGrooves(P["pulN"], P["beltZ"][0] + 1.05, P["beltZ"][1])).removeSplitter()
    for k, y in enumerate(PinY):
        Add("pinion %d" % (k + 1), pinion, "pinion", Pla, y=y)
        rings = G.Bearings(y)
        Add("pinion %d bearings" % (k + 1), Moved(rings[0].fuse(rings[1]), Xc), "elevator", Cat)
        Add("pinion %d screw" % (k + 1), Moved(PinionScrew(y), Xc), "elevator", Cat)
    Add("fork motor", Moved(ForkMotor(), Xc), "elevator", Cat)
    if ShimT:
        Add("fork motor shim", Moved(ForkMotorShim(), Xc), "elevator", Pla)
    Add("fork motor pulley", Moved(ForkPulley(), Xc), "elevator", Cat)
    Add("fork belt", Moved(ForkBelt(), Xc), "elevator", Cat)
    Add("mask sensor emitter", Moved(EmitterBlock(), Xc), "elevator", Cat)
    Add("mask sensor receiver", Moved(Receiver(), Xc), "elevator", Cat)
    Add("emitter holder", Moved(EmitterHolder(), Xc), "elevator", Pla)
    Add("receiver holder", Moved(ReceiverHolder(), Xc), "elevator", Pla)
    # ---- under the deck
    block = Box(398, 408, *BlockY, *BlockZ).cut(Box(402.9, 412, 152.7, 164.9, -100, 100))
    Add("elevator rail block", block, "elevator", Cat)
    Add("nut yoke", Yoke(), "elevator", Pet)
    Add("elevator nut", ElevatorNut(), "elevator", Cat)
    Add("bushing housing", Housing(), "elevator", Pla)
    Add("bushing LM8UU", Cyl(7.5, *RodXY, *BushZ).cut(Cyl(4, *RodXY, -60, 0)), "elevator", Cat)
    # ---- base and elevator, fixed
    F = "fixed"
    for n, b in Members.items():
        Add(n, Box(*b, 0.0, 20.0), F, Cut)
    for n, p, a, b in Corners:
        Add("bracket " + n, Corner(p, a, b), F, Cat)
    Add("elevator post", Box(*PostXY, 0.0, PostTop), F, Cut)
    Add("elevator rail", ElevatorRail(), F, Cat)
    Add("elevator screw", ElevatorScrew(), F, Cat)
    Add("screw bearing F608", Bearing608(), F, Cat)
    Add("elevator screw pulley", Moved(Pulley("screw"), *ScrewXY), F, Pla)
    Add("thrust washer M4", Cyl(4.5, *ScrewXY, 1.2, 2.0).cut(Cyl(2.15, *ScrewXY, 0, 5)), F, Cat)
    Add("elevator motor pulley", Moved(Pulley("motor"), *MotorXY), F, Pla)
    Add("elevator motor", ElevatorMotor(), F, Cat)
    Add("elevator belt", Stadium(10.0, 2.4, 8.4).cut(Stadium(9.35, 0, 20)), F, Cat)
    Add("drive tray", DriveTray(), F, Pla)
    Add("drive top", DriveTop(), F, Pla)
    Add("home switch", HomeSwitch(), F, Cat)
    Add("home switch bracket", HomeBracket(), F, Pla)
    Add("elevator post foot", PostFoot(), F, Pet)
    Add("elevator post cap", PostCap(), F, Pet)
    Add("far rod", Cyl(4, *RodXY, *RodZ), F, Cut)
    Add("far rod foot", RodFoot(), F, Pla)
    Add("far rod top tie", RodTie(), F, Pla)
    for n, (x0, x1, y0, y1, holes) in Straps.items():
        Add(n, Strap(x0, x1, y0, y1, holes), F, Pet)
    # ---- rack B
    for s, side in (("L", "left"), ("R", "right")):
        Add("cassette comb " + side, Comb(s), F, Laser)
        Add("cassette bar " + side, Bar(s), F, Cut)
        Add("cassette stub " + side, Box(*B.StubX[s], B.Y0, B.Y0 + 20.0, *B.StubZ).cut(B.Pins["LR".index(s)]), F, Cut)
        Add("cassette pin " + side, B.Pins["LR".index(s)], F, Cat)
    Add("cassette foot", CassetteFoot(), F, Pla)
    Add("cassette seat", CassetteSeat(), F, Pla)
    Add("cassette top tie", TopTie(), F, Pla)
    # ---- cables
    Add("cable post", Box(*CablePost, *CablePostZ), F, Cut)
    Add("cable clamp", CableClamp(), F, Pla)
    Add("socket holder", SocketHolder(), F, Pla)
    if RackAOn:
        for n, s in RackA().items():
            Add(n, s, F, Laser if "comb" in n else Cut)
    return out


def RackA():
    """Rack A's place: cassette B's combs and bars turned round, and the member that carries them. Not in this version."""
    turned = lambda s: s.mirror(V(0, 207.75, 0), V(0, 1, 0))
    out = {"base rack A member": Box(*RackAMember, 0.0, 20.0)}
    for s, side in (("L", "left"), ("R", "right")):
        out["rack A comb " + side], out["rack A bar " + side] = turned(Comb(s)), turned(Bar(s))
    return out


def Place(part, zf, sb):
    """A part's shape with the fork's underside at zf and the fork's seat at y sb."""
    s = part["shape"]
    if part["group"] == "elevator":
        return Moved(s, 0, 0, zf)
    if part["group"] == "fork":
        return Moved(s, 0, sb, zf)
    if part["group"] == "pinion":
        y = part["y"]
        turn = (y - sb) - round((y - sb) / math.pi) * math.pi
        q = s.copy()
        q.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(turn / 10.0))
        return Moved(q, Xc + P["pinX"], y, zf)
    return s
