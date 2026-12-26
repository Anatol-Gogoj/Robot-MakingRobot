# Rack B of X1P, the lift-out cassette (issue 623, ADR-0046): the numbers and shapes that the step 2 prototype takes from
# it. The cassette is two acrylic combs on a printed foot. The foot stands on three pads, two 5 mm pins locate it (one in
# a hole, one in a slot), and a draw latch pulls it down onto its pads. It writes nothing and reads nothing. ASCII, mm.
#
# Frame: machine X, y from the front lower member's inner face to the rear, h above the bench, as on the tower. The step 2
# model moves everything down by StubZ[0] less its base plate, because its stubs stand on that plate.
#
# The latch is a bought part, McMaster 1734A36 (stainless draw latch). LatchBoxes gives the outer size of each of its nine
# pieces as a plain box, which is enough for the clearance checks. The maker's CAD is not in this repository.
import FreeCAD as App
import Part

import x1p_geom as G

V = App.Vector
Box, Cyl = G.Box, G.Cyl
# ---------------- numbers
Z0 = 86.2  # the lowest mask's rest
Y0 = 2.0  # front of the combs' spine
Bot = -20.0  # bottom of the combs under Z0, in the foot
CombX = dict(L=(259.24 - 2.87, 259.24), R=(391.82, 391.82 + 2.87))  # inner faces are the datum; 2.87 measured sheet
FootX = (253.065, 397.995)  # the foot's ends: a 3.0 comb and a 3.175 flat bar outside each inner face
BarT, BarW = 3.175, 38.1  # room for a 1/8 x 1-1/2 in flat bar on the comb's outer face
BarFloor = 62.0  # floor of the bar pockets: 2 of print under the bar
FootZ, FootTopIn = 60.0, 75.8  # underside of the pads, top of the foot
Pads = ((270.1, 17.0), (381.0, 17.0), (326.5, 97.0))
StubZ = (20.0, 60.0)
StubX = dict(L=(253.1, 273.1), R=(378.0, 398.0))
PinR, PinXY = 2.5, ((263.1, 12.0), (388.0, 12.0))
InsD = 5.4  # hole for an M4 heat-set insert (owner, 2026-12-18)
LatchX, LatchFace, LatchStrikeTop = (320.15, 332.85), 66.0, 49.65
# ---------------- the latch: outer sizes of McMaster 1734A36, x across, y off its base, z along it with the keeper at +z
LatchBoxes = (
    ("keeper", (-6.73, 6.73), (-2.79, 3.05), (8.26, 17.91)),
    ("base", (-4.45, 4.45), (-2.79, 1.88), (-16.23, 7.54)),
    ("lever", (-5.31, 5.31), (-2.79, 2.79), (-17.91, 7.54)),
    ("spring guide", (-4.45, 4.45), (-1.46, 1.08), (-10.14, 2.56)),
    ("spring 1", (-4.10, -1.05), (-1.12, 2.39), (-5.87, -0.13)),
    ("spring 2", (1.05, 4.10), (-1.12, 2.39), (-5.87, -0.13)),
    ("lever pivot pin", (-5.44, 5.44), (-1.26, 1.77), (3.78, 6.80)),
    ("hook", (-6.35, 6.35), (-2.79, 2.36), (-9.01, 13.31)),
    ("lever-to-hook pin", (-7.11, 6.48), (-2.41, 0.89), (-8.63, -5.32)),
)
# upside down on the plane y = LatchFace, the keeper's end at h 40
LatchPlace = App.Placement(V(326.5, LatchFace - 2.794, 40.0 + 17.907), App.Rotation(V(1, 0, 0), 180))


def LatchPiece(name):
    x, y, z = next(b[1:] for b in LatchBoxes if b[0] == name)
    s = Box(*x, *y, *z)
    s.Placement = LatchPlace.multiply(s.Placement)
    return s


Keeper = LatchPiece("keeper")
Hook = LatchPiece("hook")
LatchMoving = Part.makeCompound([LatchPiece(b[0]) for b in LatchBoxes if b[0] not in ("keeper", "hook")])
Pins = [Cyl(PinR, x, y, StubZ[1] - 12.0, FootZ + 8.0) for x, y in PinXY]


# ---------------- printed parts
def Foot():
    """Front plate and a rear tongue to the rear pad, the comb slots, the bars' pockets, the latch's boss, the pin holes."""
    f = Box(*FootX, Y0, 42.0, FootZ + 1.0, FootTopIn).fuse(Box(300.0, 353.0, 42.0, 100.0, FootZ + 1.0, FootTopIn))
    for x, y in Pads:
        f = f.fuse(Cyl(3.0, x, y, FootZ, FootZ + 1.0))
    for s in "LR":
        c0, c1 = CombX[s]
        # comb slot, floor 1.0 under the comb
        f = f.cut(Box(c0 - 0.15, c1 + 0.15, Y0 - 1, Y0 + 26.3, Z0 + Bot - 1.0, FootTopIn + 1))
        # bar pocket, open outboard
        b0, b1 = (c0 - BarT - 1, c0) if s == "L" else (c1, c1 + BarT + 1)
        f = f.cut(Box(b0, b1, Y0 - 1, Y0 + BarW + 0.2, BarFloor, FootTopIn + 1))
        # insert for the bar's lower screw
        xi, d = (c0, 1) if s == "L" else (c1, -1)
        f = f.cut(Part.makeCylinder(InsD / 2, 7.0, V(xi, 34.0, 69.0), V(d, 0, 0)))
    # boss behind the latch's base, from h 55.5: the lever's short end swings back below it
    f = f.fuse(Box(LatchX[0] - 2.0, LatchX[1] + 0.45, LatchFace, LatchFace + 14.0, 55.5, 78.0))
    # notch in front of the boss, open below: the lever's swing and two fingers to open it
    f = f.cut(Box(314.5, 338.5, 30.0, LatchFace, 50.0, 80.0)).removeSplitter()
    # the left pin has a round hole, the right one a slot along x
    (xa, ya), (xb, yb) = PinXY
    f = f.cut(Cyl(2.6, xa, ya, FootZ - 1, FootZ + 12))
    return f.cut(Box(xb - 4.0, xb + 4.0, yb - 2.6, yb + 2.6, FootZ - 1, FootZ + 12))


def LatchPost():
    """The post that holds the keeper: the rear stub and the block on its front, with a step beside the lever. The lock
    switches of the later tower are not in it."""
    stub = Box(316.5, 336.5, 80.0, 100.0, *StubZ)
    block = Box(LatchX[0] - 2.0, LatchX[1] + 16.0, LatchFace, LatchFace + 14.0, StubZ[0], LatchStrikeTop)
    return stub.fuse(block.cut(Box(333.5, 340.5, LatchFace - 1, LatchFace + 4.0, 48.5, 51.0)))
