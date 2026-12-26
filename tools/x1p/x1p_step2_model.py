# X1P step 2, the hand-moved prototype (issue 623, ADR-0046): its geometry. The full deck lane and fork, three slots per
# rack, on an acrylic base plate. The deck slides on four 5 mm rods and stands on printed height rings. Rack B is the
# lift-out cassette of x1p_cassette_b.py, moved down so that its stubs stand on the base plate. It writes nothing.
#
# Frame: machine X (Xc = 330.78 is the fork's center line), machine y, z above the base plate's underside. ASCII, mm.
#
# build_x1p_step2.py checks this model and writes the assembly, build_x1p_step2_files.py writes the print and laser
# files, render_x1p_step2.py draws the pictures.
import math

import FreeCAD as App
import Part

import x1p_cassette_b as B
import x1p_geom as G

V, P = App.Vector, G.P
Box, Cyl, Moved = G.Box, G.Cyl, G.Moved
# ---------------- what the step 1 test pieces and the laser test sheet settled (docs/storage/X1P_TOWER.md)
P.update(insD=B.InsD, nutAF=4.3, nutH=1.9, flank=0.05, brgOD=13.2, groove=(-66.0, 2.65, 2.0), combT=2.87)
Xc = P["xc"]
Sheet = 2.87  # the acrylic sheet, measured
RodD = 4.96  # the 5 mm rods, measured
FeetH = 35.0  # base plate's underside over the bench: 2020 rail (20) and plate foot (15)
Dz = Sheet - B.StubZ[0]  # the tower's stubs start at h 20 on the base members, these on the plate's top
Z0 = B.Z0 + Dz  # top of slot 1's teeth, where a mask rests
Y0, LatchFace = B.Y0, B.LatchFace
Steel = {
    "pin 1": Moved(B.Pins[0], dz=Dz),
    "pin 2": Moved(B.Pins[1], dz=Dz),
    "latch keeper": Moved(B.Keeper, dz=Dz),
}
LatchB, HookB = Moved(B.LatchMoving, dz=Dz), Moved(B.Hook, dz=Dz)

# ---------------- rack B's mounts on the plate
ClampU, ClampZ = 20.0, 54.0  # each comb's one clamp hole (laser, 4.4): u in the spine, h inside its foot
# Two 2020 rails run under the plate along y, 5.3 outboard of the rods, because the bare 2.87 plate on corner feet would
# sag by 8 to 14 mm (calculated). The rod feet, the stubs and two rear screws hold the plate to them with slide-in nuts.
RailX = (Xc - 83.0 - 5.3, Xc + 71.7 + 5.3)


def Pilot(x, h):
    """1.8 pilot: an M2 countersunk screw cuts its thread in the print."""
    return Part.makeCylinder(0.9, 13.0, V(x, LatchFace - 0.5, h + Dz), V(0, 1, 0))


BasePilots = [Pilot(326.5, 59.46), Pilot(326.5, 70.58)]  # under the two 3.30 holes of the latch's base
KeeperPilots = [Pilot(322.54, 42.79), Pilot(330.46, 42.79)]


def StubHoleX(s):
    """X of a stub's two screws: the one into the rail, the one with a nut under the plate."""
    x0, x1 = B.StubX[s]
    return (RailX[0], x1 + 5.0) if s == "L" else (RailX[1], x0 - 5.0)


def Stub(s):
    x0, x1 = B.StubX[s]
    px, py = B.PinXY[0 if s == "L" else 1]
    hr, hn = StubHoleX(s)
    f0, f1 = (hr - 5.0, x1 + 10.0) if s == "L" else (x0 - 10.0, hr + 5.0)
    st = Box(x0, x1, Y0, Y0 + 20.0, Sheet, Sheet + 40.0).fuse(Box(f0, f1, Y0, Y0 + 20.0, Sheet, Sheet + 5.0))
    # press hole for a 5 x 20 dowel pin, 12 deep
    st = st.cut(Cyl(2.5, px, py, Sheet + 28.0, Sheet + 41.0))
    for x in (hr, hn):
        st = st.cut(Cyl(2.2, x, Y0 + 10.0, Sheet - 1, Sheet + 6))
    return st.removeSplitter()


StubHoles = [(x, Y0 + 10.0) for s in "LR" for x in StubHoleX(s)]
RearSeatHoles = [(309.0, 83.0), (356.0, 83.0)]


def RearSeat():
    r = Moved(B.LatchPost(), dz=Dz).fuse(Box(304.0, 361.0, 66.0, 100.0, Sheet, Sheet + 5.0))
    for p in KeeperPilots:
        r = r.cut(p)
    for x, y in RearSeatHoles:
        r = r.cut(Cyl(2.2, x, y, Sheet - 1, Sheet + 6))
    return r.removeSplitter()


def FootB():
    top = B.FootTopIn + Dz
    # the latch's boss trimmed to the foot's top: one flat face to print on
    f = Moved(B.Foot(), dz=Dz).cut(
        Box(B.LatchX[0] - 3.0, B.LatchX[1] + 1.0, LatchFace - 1.0, LatchFace + 15.0, top, 100.0)
    )
    for p in BasePilots:
        f = f.cut(p)
    for s in "LR":
        # insert in the slot's inboard wall for the clamp screw: bar, comb, insert
        c0, c1 = B.CombX[s]
        xi, d = (c1 + 0.15, 1) if s == "L" else (c0 - 0.15, -1)
        f = f.cut(Part.makeCylinder(P["insD"] / 2, 7.0, V(xi, Y0 + ClampU, ClampZ), V(d, 0, 0)))
    return f.removeSplitter()


def ClampBar(s):
    """Printed clamp bar in the foot's bar pocket: its lower screw goes into the foot's insert, the clamp screw through the
    bar and the comb into the insert behind the comb."""
    c0, c1 = B.CombX[s]
    x0, x1 = (c0 - 4.0, c0) if s == "L" else (c1, c1 + 4.0)
    b = Box(x0, x1, Y0, Y0 + B.BarW, B.BarFloor + Dz, B.FootTopIn + Dz)
    for y, z in ((34.0, 69.0 + Dz), (Y0 + ClampU, ClampZ)):
        b = b.cut(Part.makeCylinder(2.2, 10, V(x0 - 1, y, z), V(1, 0, 0)))
    return b


BFoot = FootB()
Bars = {"clamp bar L": ClampBar("L"), "clamp bar R": ClampBar("R")}
Seat = {"stub L": Stub("L"), "stub R": Stub("R"), "rear seat": RearSeat()}


# ---------------- combs, three teeth, laser cut, and rack A's two fixed feet
def CombPoints():
    """The comb's outline; its bottom at v -21 rests on the slot's floor."""
    p = G.CombOutline(3)
    p[0], p[1] = (0.0, -21.0), (P["spineU"], -21.0)
    return p


CombPts = CombPoints()
RearA = 413.5  # rack A's comb spines: their rear edge


def CombHole(s, y):
    return Part.makeCylinder(2.2, 5, V(B.CombX[s][0] - 1, y, ClampZ), V(1, 0, 0))


def CombB(s):
    c = G.PolyYZ([(Y0 + u, v) for u, v in CombPts], *B.CombX[s])
    return Moved(c, dz=Z0).cut(CombHole(s, Y0 + ClampU))


def CombA(s):
    c = G.PolyYZ([(RearA - u, v) for u, v in CombPts], *B.CombX[s])
    return Moved(c, dz=Z0).cut(CombHole(s, RearA - ClampU))


Combs = {
    "comb B left": CombB("L"),
    "comb B right": CombB("R"),
    "comb A left": CombA("L"),
    "comb A right": CombA("R"),
}


def HexX(af, x0, x1, y, z):
    r = af / math.sqrt(3)
    a = [math.radians(60 * i + 30) for i in range(6)]
    return G.PolyYZ([(y + r * math.cos(q), z + r * math.sin(q)) for q in a], x0, x1)


# 2 inboard of the comb, so the heads under the plate clear the rails
FootAX = {s: sum(B.CombX[s]) / 2 + (2.0 if s == "L" else -2.0) for s in "LR"}
FootAY = (391.0, 411.0)
FootAHoles = [(FootAX[s], y) for s in "LR" for y in FootAY]


def FootA(s):
    """A block with a 3.20 slot. One M4 x 20 goes across it through the comb's clamp hole, its head outboard, its nut in a
    4.2 deep pocket on the inboard face. Two inserts from below, flush with the bottom."""
    x0, x1 = B.CombX[s]
    f = Box(x0 - 9.0, x1 + 9.0, 386.0, 416.0, Sheet, 58.0)
    f = f.cut(Box(x0 - 0.165, x1 + 0.165, 387.0, 414.5, Z0 - 21.0, Z0))
    yc = RearA - ClampU
    f = f.cut(Part.makeCylinder(2.2, 40, V(x0 - 20, yc, ClampZ), V(1, 0, 0)))
    f = f.cut(HexX(7.3, x1 + 4.8, x1 + 10, yc, ClampZ) if s == "L" else HexX(7.3, x0 - 10, x0 - 4.8, yc, ClampZ))
    for y in FootAY:
        f = f.cut(Cyl(P["insD"] / 2, FootAX[s], y, Sheet - 1, Sheet + 7.0))
    return f


FeetA = {"comb foot A left": FootA("L"), "comb foot A right": FootA("R")}

# ---------------- deck: one print with the left lane (rib, wires, pinion bays), the right lane, a floor and the rod tabs
Springs = [
    G.Spring(120.0, 1, 0.8, 21.0),
    G.Spring(186.0, -1, 0.8, 21.0),
    G.Spring(216.0, 1, 0.8, 21.0),
    G.Spring(294.0, -1, 0.8, 21.0),
]
PinY = (156.5, 244.5)
RodXY = [(Xc - 83.0, 115.0), (Xc - 83.0, 299.0), (Xc + 71.7, 115.0), (Xc + 71.7, 299.0)]
Sensor = (292.8, 198.0)  # hole for a mask sensor that is not designed yet; in step 2 the lift platform's peg sits in it
IdlerX, IdlerY = 333.3, 200.5  # for a closed belt 280 long: 32 tooth pinions and a smooth idler
FloorY = (137.0, 266.0)  # the floor stays clear of the stored masks, because the deck climbs past them


def BuildDeck(openPockets=True):
    """The floor goes in after G.Lane has cut the two pinion inserts' pockets, so they are cut again through the floor.
    openPockets=False leaves them closed, as deck v02 was: no insert can go in. The screw check uses it as a control."""
    bot = P["laneBot"]
    d = G.Lane(105.0, 309.0, Springs, list(PinY))
    d = d.fuse(Box(53.5, 62.7, 105.0, 309.0, bot, 0.0))  # right lane
    d = d.fuse(Box(-74.0, 62.7, 105.0, 309.0, bot, bot + 4.0))  # floor
    for x, y in RodXY:
        # tab with a 5.4 slide hole
        x -= Xc
        d = d.fuse(Box(x - 9.0, x + 9.0, y - 10.0, y + 10.0, bot, bot + 8.0)).cut(Cyl(2.7, x, y, bot - 1, 5))
    d = d.cut(Cyl(6.0, Sensor[0] - Xc, Sensor[1], bot - 1, bot + 5.0))
    # idler block with a slot along x: the idler's axis can go from X 327.3 to 339.3
    ix = IdlerX - Xc
    d = d.fuse(Box(ix - 12.0, ix + 12.0, 190.5, 210.5, bot, -9.4))
    d = d.cut(Box(ix - 8.2, ix + 8.2, 198.3, 202.7, bot - 1, 0))
    x0, x1 = P["laneX"][1], 53.5
    ends = [Box(x0, x1, a, b, bot - 1, bot + 4.0 + 0.001) for a, b in ((100.0, FloorY[0]), (FloorY[1], 315.0))]
    d = d.cut(ends[0].fuse(ends[1]))
    if openPockets:
        for y in PinY:
            d = d.cut(Cyl(P["insD"] / 2, P["pinX"], y, bot - 1, P["insTop"]))
    return d.removeSplitter()


DeckLocal = BuildDeck()


def Deck(zf):
    """The deck with the fork's underside at height zf."""
    return Moved(DeckLocal, Xc, 0, zf)


def Wires(zf):
    return [Moved(G.Wire(s, True), Xc, 0, zf) for s in Springs]


# one dot: flank 0.05
PinionLocal = G.Pinion(0.05).cut(Cyl(0.7, 8.0, 0.0, -20, P["hubZ"] + 1.0))


def PinionAt(y, zf):
    """A pinion at y, turned so that a tooth meets the rack's gap at the nearest multiple of pi."""
    q = PinionLocal.copy()
    q.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees((y - round(y / math.pi) * math.pi) / 10.0))
    q.translate(V(Xc + P["pinX"], y, zf))
    return q


def IdlerPart():
    """Smooth flanged idler on one 624ZZ in a 13.2 pocket from below. An M4 x 20 goes up through the block's slot, a washer
    lies under it, and its nut sits in the top bore."""
    s = Cyl(7.5, 0, 0, -7.8, -0.6).fuse(Cyl(9.5, 0, 0, -8.6, -7.8)).fuse(Cyl(9.5, 0, 0, -0.6, 0.4))
    return s.cut(Cyl(6.6, 0, 0, -9, -3.6)).cut(Cyl(5.7, 0, 0, -3.7, 1)).removeSplitter()


IdlerLocal = IdlerPart()


def Idler(zf):
    return Moved(IdlerLocal, IdlerX, IdlerY, zf)


def BeltLength(dx=0.0):
    """Length of the belt around the pitch circles of both pinions and the smooth idler, the idler moved by dx."""
    c = [(P["pinX"] + Xc, PinY[0], 10.186), (IdlerX + dx, IdlerY, 8.5), (P["pinX"] + Xc, PinY[1], 10.186)]
    n = len(c)
    straight = 0.0
    wraps = []
    for i in range(n):
        (xa, ya, _), (xb, yb, rb), (xd, yd, rd) = c[i - 1], c[i], c[(i + 1) % n]
        straight += math.sqrt((xd - xb) ** 2 + (yd - yb) ** 2 - (rb - rd) ** 2)
        turn = math.atan2(yd - yb, xd - xb) - math.atan2(yb - ya, xb - xa)
        wraps.append((rb, turn % (2 * math.pi)))
    # the wraps of a convex loop add up to one turn; the small correction of the tangent lines is left out
    whole = sum(t for _, t in wraps)
    return straight + sum(r * t * 2 * math.pi / whole for r, t in wraps)


# ---------------- fork: the left rail (rack, groove), the right rail with four nubs, two link bars held with M2 screws
NubY = (-20.0, 9.6, 20.0, 49.6)


def ForkLocal(sb):
    """sb = y of the seat for a mask of rack B."""
    left = G.Rail(sb - 71.5, sb + 88.5, pocket=(sb - 33.5, sb + 48.5))
    gx, gw, _ = P["groove"]
    a, b = gx - gw / 2, gx + gw / 2
    # the groove's mouth chamfer
    left = left.cut(G.PolyXZ([(a - 1.3, -1.0), (b + 1.3, -1.0), (b, 0.3), (a, 0.3)], sb - 72.5, sb + 89.5))
    y0, y1 = sb - 71.5, sb + 88.5
    right = G.PolyXY([(58.0, y0), (58.0, y1), (51.0, y1), (51.0, sb - 34.0), (54.0, y0)], 0, P["hT"])
    right = right.fuse(Box(58.0, 59.5, y0, y1, 0, 1.5))
    r, top = P["m2hole"] / 2, P["linkZ"][1]
    bars = []
    for yc in (sb - 33.5, sb + 48.5):
        right = right.cut(Box(50.5, 55.6, yc - 9.1, yc + 9.1, P["linkZ"][0], 10))
        bar = Box(-63.4, 55.5, yc - 9.0, yc + 9.0, *P["linkZ"])
        for dy in (-5, 5):
            right = right.cut(Cyl(r, 53.0, yc + dy, -1, 10)).cut(G.Hex(P["nutAF"], 53.0, yc + dy, -1, P["nutH"]))
        for x in (-60.6, 53.0):
            for dy in (-5, 5):
                sink = G.Cone(r, P["m2head"] / 2 + 0.001, x, yc + dy, top - (P["m2head"] / 2 - r), top + 0.001)
                bar = bar.cut(Cyl(r, x, yc + dy, 0, 9)).cut(sink)
        bars.append(bar)
    for y in NubY:
        right = right.fuse(Cyl(1.5, 56.0, sb + y, P["hT"], P["hT"] + 1.0))
    return [left.removeSplitter(), right.removeSplitter()] + bars


def Fork(sb, zf):
    return [Moved(s, Xc, 0, zf) for s in ForkLocal(sb)]


# ---------------- rods, rod feet, height rings
RodFoot, RodFootHoles = {}, []
for i, (x, y) in enumerate(RodXY):
    # two M4 x 16 into the rail under it, 12 either side of the rod
    rx = RailX[0] if x < Xc else RailX[1]
    f = Box(x - 11, x + 11, y - 17, y + 17, Sheet, Sheet + 15.0).cut(
        Cyl(RodD / 2 + 0.02, x, y, Sheet + 1.0, Sheet + 16)
    )
    for dy in (-12.0, 12.0):
        f = f.cut(Cyl(2.2, rx, y + dy, Sheet - 1, Sheet + 16)).cut(Cyl(4.0, rx, y + dy, Sheet + 9.0, Sheet + 16))
        RodFootHoles.append((rx, y + dy))
    RodFoot["rod foot %d" % (i + 1)] = f
Rods = {"rod %d" % (i + 1): Cyl(RodD / 2, x, y, Sheet + 1.0, Sheet + 251.0) for i, (x, y) in enumerate(RodXY)}
FootTop = Sheet + 15.0
# heights: G0 is the gap between a resting mask and the fork's nubs, HN the nubs' height, Lift the lift off the teeth
G0, HN, Lift = 1.9, 1.0, P["dm"]


def ZfIn(k):
    """The fork's underside while it goes into slot k."""
    return Z0 + 16.0 * (k - 1) - G0 - HN - P["hT"]


def ZfUp(k):
    """The fork's underside with the mask lifted off slot k."""
    return Z0 + 16.0 * (k - 1) + Lift - P["hT"]


RingBase, RingStep, RingLift = ZfIn(1) + P["laneBot"] - FootTop, 16.0, 5.7


def Rings(zf):
    """The rings over each rod from the rod foot up to the deck's tab: one base ring, then 16.0 rings, then a 5.7 ring when
    lifted. Returns the shapes, rod by rod, and the heights of one stack."""
    extra = zf + P["laneBot"] - FootTop - RingBase
    n = int(math.floor((extra + 0.01) / RingStep))
    rest = extra - RingStep * n
    stack = [RingBase] + [RingStep] * n
    if abs(rest - RingLift) < 0.01:
        stack.append(RingLift)
    elif abs(rest) > 0.01:
        raise ValueError("deck height %.2f is no stack of rings" % zf)
    out = []
    for x, y in RodXY:
        z = FootTop
        for i, h in enumerate(stack):
            r = Cyl(7.0, x, y, z, z + h).cut(Cyl(2.7, x, y, z - 1, z + h + 1))
            if i:
                # C ring: its 4.4 mouth points outboard and snaps over the rod
                x0, x1 = (x - 9.0, x) if x < Xc else (x, x + 9.0)
                r = r.cut(Box(x0, x1, y - 2.2, y + 2.2, z - 1, z + h + 1))
            out.append(r)
            z += h
    return out, stack


# ---------------- base plate, its rails and feet
PlateFeetXY = [(rx, y) for rx in RailX for y in (-2.0, 428.0)]


def PlateFoot(x, y):
    """Under a rail's end, one M4 x 10 up into the nut in the rail's bottom slot."""
    f = Box(x - 10, x + 10, y - 10, y + 10, -FeetH, -20.0).cut(Cyl(2.2, x, y, -FeetH - 1, -19))
    return f.cut(Cyl(4.0, x, y, -FeetH - 1, -FeetH + 10.0))


PlateFeet = {"plate foot %d" % (i + 1): PlateFoot(x, y) for i, (x, y) in enumerate(PlateFeetXY)}
Rails = {
    "rail " + s: Box(x - 10, x + 10, -12.0, 438.0, -20.0, 0.0) for s, x in zip("LR", RailX)
}  # 2020 extrusion, 450 long
RearRailXY = [(rx, 428.0) for rx in RailX]  # M4 x 8 and a washer down into each rail's top nut

# ---------------- deck lift: a printed screw hangs from a platform that carries the deck flat, the thumb wheel is its nut
# A lift point more than about 13 from the deck's center of mass would jam the deck on its rods (tabs 8 tall, friction
# 0.3: 8 / (2 x 0.3)). The center of mass moves from y 184 to 227 as the fork reaches into a rack, so the deck rests on a
# flat platform that spans that range. A screw above the deck would cross the fork and the masks, so it hangs below,
# through the plate. Travel: three slots and the 5.7 lift, plus 1 above and 2 below.
MassY = (184.1, 227.1)
LiftXY = (315.5, 205.6)
# V thread with 45 deg flanks: prints upright and flat without supports
Pitch, ThreadH, Crest, ThreadR, ThreadPlay = 4.0, 1.6, 0.4, 7.0, 0.20
CoreR = ThreadR - ThreadH
DeckLow, DeckHigh = ZfIn(1) + P["laneBot"], ZfUp(3) + P["laneBot"]  # deck's underside on its base rings, and at the top
PlatLow, PlatHigh = DeckLow - 1.0, DeckHigh + 1.0  # platform's top: 1 below the deck's rest, and at the upper stop
PlatT, Shoulder, SocketD = 9.0, 1.0, 4.0
PlatY, PlatX = (158.0, 253.0), (284.0, 347.0)
PedTop = Sheet + 7.0  # the wheel turns on the pedestal
WheelTop = PlatLow - PlatT - Shoulder
PlatStop = WheelTop + PlatT  # lower stop: the shoulder passes the nut's bore, so the platform sits on the wheel
ThreadL = (PlatHigh - PlatT - Shoulder) - PedTop  # upper stop: the collar meets the wheel's underside
CollarT = 3.0


def ThreadSweep(rmin, rmaj, z0, length):
    hb = Crest / 2 + (rmaj - rmin)
    pts = [(rmin - 0.3, -hb - 0.3), (rmin, -hb), (rmaj, -Crest / 2), (rmaj, Crest / 2), (rmin, hb), (rmin - 0.3, hb + 0.3)]
    ring = [V(r, 0, z) for r, z in pts]
    path = Part.Wire(Part.makeHelix(Pitch, length + 2 * Pitch, rmin - 0.3))
    s = path.makePipeShell([Part.makePolygon(ring + ring[:1])], True, True)
    s.translate(V(0, 0, z0 - Pitch))
    return s


def LiftScrew(top):
    """The screw that does not turn: spigot into the platform, shoulder, thread, collar. top = the platform's top."""
    tb = top - PlatT - Shoulder
    # the core runs past both ends of the sweep, or the fuse fails
    t = Part.makeCylinder(CoreR - 0.1, ThreadL + 4 * Pitch, V(0, 0, tb - ThreadL - 2 * Pitch))
    t = t.fuse(ThreadSweep(CoreR, ThreadR, tb - ThreadL, ThreadL)).removeSplitter()
    t = t.common(Part.makeCylinder(ThreadR + 1, ThreadL, V(0, 0, tb - ThreadL)))
    # shoulder and spigot pass the nut's 11.2 bore: the wheel threads on from this end
    t = t.fuse(Part.makeCylinder(5.3, Shoulder, V(0, 0, tb)))
    t = t.fuse(Box(-3.5, 3.5, -3.5, 3.5, tb + Shoulder, tb + Shoulder + SocketD - 0.2))
    t = t.fuse(Part.makeCylinder(8.0, CollarT, V(0, 0, tb - ThreadL - CollarT)))
    t.translate(V(LiftXY[0], LiftXY[1], 0))
    return t.removeSplitter()


def Platform(top):
    x0, y0 = LiftXY
    # the window is for the idler's M4 head
    p = Box(*PlatX, *PlatY, top - PlatT, top).cut(Box(322.0, 348.0, 195.0, 206.0, top - PlatT - 1, top + 1))
    p = p.cut(Box(x0 - 3.65, x0 + 3.65, y0 - 3.65, y0 + 3.65, top - PlatT - 1, top - PlatT + SocketD))
    # the peg in the deck's sensor hole keeps the screw from turning
    return p.fuse(Cyl(4.0, *Sensor, top, top + 10.0)).removeSplitter()


def Wheel(top):
    """The nut: hub, web, and a rim with 16 notches, 0.25 of travel each. One wide notch marks zero."""
    h = WheelTop - PedTop
    rim = Cyl(50.0, 0, 0, 0, h).cut(Cyl(44.0, 0, 0, -1, h + 1))
    w = Cyl(14.0, 0, 0, 0, h).fuse(Cyl(50.0, 0, 0, 0, 4.0)).fuse(rim)
    for i in range(16):
        a = math.radians(22.5 * i)
        w = w.cut(Cyl(2.0 if i else 3.0, 50.0 * math.cos(a), 50.0 * math.sin(a), -1, h + 1))
    # the screw's helix in this state, 0.2 wider all round
    tb = top - PlatT - Shoulder
    cutter = Part.makeCylinder(CoreR + ThreadPlay - 0.1, ThreadL + 8 * Pitch, V(0, 0, tb - ThreadL - 4 * Pitch)).fuse(
        ThreadSweep(CoreR + ThreadPlay, ThreadR + ThreadPlay, tb - ThreadL - Pitch, ThreadL + 2 * Pitch)
    )
    cutter.translate(V(0, 0, -PedTop))
    w = w.cut(cutter).removeSplitter()
    w.translate(V(LiftXY[0], LiftXY[1], PedTop))
    return w


PedHoles = [
    (LiftXY[0] + 14.0 * math.cos(math.radians(a)), LiftXY[1] + 14.0 * math.sin(math.radians(a)))
    for a in (90, 210, 330)
]
LiftHole = (LiftXY[0], LiftXY[1], 9.5)  # through the plate: the screw and its collar pass below at the low end


def BuildPedestal():
    """The ring the wheel turns on, three inserts from below for M4 x 8 up through the plate."""
    p = Cyl(20.0, *LiftXY, Sheet, PedTop).cut(Cyl(9.0, *LiftXY, Sheet - 1, PedTop + 1))
    for x, y in PedHoles:
        p = p.cut(Cyl(P["insD"] / 2, x, y, Sheet - 1, Sheet + 6.5))
    return p


Pedestal = BuildPedestal()
PlateHoles = StubHoles + RearSeatHoles + FootAHoles + RodFootHoles + RearRailXY + PedHoles  # all 4.4


def BuildPlate():
    p = Box(Xc - 100.0, Xc + 100.0, -12.0, 438.0, 0.0, Sheet).cut(Cyl(LiftHole[2], *LiftXY, -1, Sheet + 1))
    for x, y in PlateHoles:
        p = p.cut(Cyl(2.2, x, y, -1, Sheet + 1))
    return p


Plate = BuildPlate()

# ---------------- bridges: the rear seat and the pedestal stand on the bare plate between the rails, which would give by
# 0.08 to 0.34 mm per N (calculated). Two printed bridges carry both to the rails: a body between them, its top against
# the plate, and a tongue under each rail, screwed up into a nut in the rail's bottom slot.
BridgeZ, TongueT = -26.0, 6.0


def Bridge(y0, y1):
    b = Box(RailX[0] + 10.2, RailX[1] - 10.2, y0, y1, BridgeZ, 0.0)
    b = b.fuse(Box(RailX[0] - 7.0, RailX[0] + 10.2, y0, y1, BridgeZ, BridgeZ + TongueT))
    b = b.fuse(Box(RailX[1] - 10.2, RailX[1] + 7.0, y0, y1, BridgeZ, BridgeZ + TongueT))
    for rx in RailX:
        b = b.cut(Cyl(2.2, rx, (y0 + y1) / 2, BridgeZ - 1, BridgeZ + TongueT + 1))
    return b


def BridgeRearSeat():
    """Two inserts from the top for the rear seat's screws."""
    b = Bridge(73.0, 93.0)
    for x, y in RearSeatHoles:
        b = b.cut(Cyl(P["insD"] / 2, x, y, -7.0, 0.1))
    return b.removeSplitter()


def BridgePedestal():
    """Pockets for the heads of the pedestal's three screws, and a 19 hole for the lift screw."""
    b = Bridge(LiftXY[1] - 16.0, LiftXY[1] + 20.0).cut(Cyl(9.5, *LiftXY, BridgeZ - 1, 1.0))
    for x, y in PedHoles:
        b = b.cut(Cyl(4.5, x, y, -5.0, 0.1))
    return b.removeSplitter()


Bridges = {"bridge rear seat": BridgeRearSeat(), "bridge pedestal": BridgePedestal()}
BridgeNutY = (83.0, LiftXY[1] + 2.0)  # y of the tongues' screws, the middle of each bridge

# ---------------- masks: the public X1 mask with four holes for the fork's nubs. Its stencil is the stand-in 7-90.
# The mask comes from tools/x1_tower_model.py, which opens CAD/19_x1_tower/19-60_Cartridge_lifts_v01_ref.FCStd when it
# loads. Without that folder step 2 cannot be built.
# The holes at +-20 locate the mask. The wide ones at +-9.6 let the unused pair of nubs through.
NubHoles = [(20.0, 1.7), (-20.0, 1.7), (9.6, 2.5), (-9.6, 2.5)]
SeatB, SeatA, SeatHome = 74.5, 341.0, 208.6  # y of a mask's center in rack B, in rack A, and of the fork's B seat at home
MaskCache = {}


def MaskLocal(holes=True):
    """The mask with its balls, magnets and label, in its own frame. Loaded only when a script asks for it."""
    if not MaskCache:
        import os
        import sys

        tools = os.path.dirname(G.Here)
        if tools not in sys.path:
            sys.path.insert(0, tools)
        import x1_tower_model as X1

        body = X1.MaskBody
        for dy, r in NubHoles:
            body = body.cut(Cyl(r, 56.0, dy, -10, 20))
        extras = [s for s in X1.Mask.Solids[len(X1.MaskBody.Solids) :]]
        MaskCache[False] = X1.Mask
        MaskCache[True] = Part.makeCompound([body.removeSplitter()] + extras)
    return MaskCache[holes]


def MaskAt(y, z, holes=True):
    return Moved(MaskLocal(holes), Xc, y, z)


def StoredMasks():
    return {
        "mask B slot 2": MaskAt(SeatB, Z0 + 16.0),
        "mask B slot 3": MaskAt(SeatB, Z0 + 32.0),
        "mask A slot 1": MaskAt(SeatA, Z0),
        "mask A slot 2": MaskAt(SeatA, Z0 + 16.0),
    }


# ---------------- everything that stands still, and the whole prototype at home
Fixed = dict(Combs)
Fixed.update(FeetA)
Fixed.update({"B foot": BFoot, "latch (closed)": LatchB, "hook": HookB})
for group in (Seat, Steel, Bars, Rods, RodFoot):
    Fixed.update(group)
Fixed["base plate"] = Plate


def AtHome():
    """(name, shape, color) of every part, the fork at home, the deck at slot 2 lifted, a mask on the fork's B seat."""
    zf = ZfUp(2)
    top = zf + P["laneBot"]
    fork = Fork(SeatHome, zf)
    parts = [("base plate", Plate, "white"), ("deck", Deck(zf), "grey"), ("idler", Idler(zf), "yellow")]
    parts += [("wire", w, "blue") for w in Wires(zf)]
    parts += [("pinion", PinionAt(y, zf), "green") for y in PinY]
    parts += [("fork left rail", fork[0], "red"), ("fork right rail", fork[1], "red")]
    parts += [("link bar", s, "cyan") for s in fork[2:]]
    for group, color in (
        (Combs, "purple"),
        (FeetA, "yellow"),
        ({"B foot": BFoot}, "yellow"),
        (Seat, "yellow"),
        (Bars, "green"),
        (PlateFeet, "yellow"),
        (Rails, "grey"),
        (Bridges, "orange"),
    ):
        parts += [(k, s, color) for k, s in group.items()]
    parts += [
        ("lift platform", Platform(top), "cyan"),
        ("lift screw", LiftScrew(top), "red"),
        ("thumb wheel", Wheel(top), "green"),
        ("pedestal", Pedestal, "yellow"),
    ]
    parts += [(k, s, "dark") for k, s in Steel.items()] + [("latch", LatchB, "dark"), ("hook", HookB, "dark")]
    parts += [(k, s, "dark") for k, s in Rods.items()] + [(k, s, "yellow") for k, s in RodFoot.items()]
    parts += [("height ring", s, "cyan") for s in Rings(zf)[0]]
    parts += [(k, s, "blue") for k, s in StoredMasks().items()]
    return parts + [("carried mask", MaskAt(SeatHome, zf + P["hT"]), "blue")]
