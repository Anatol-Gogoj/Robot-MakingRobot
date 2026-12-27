"""Recognizable parts of the RMR machine for the planned state of tools/build_asbuilt_assembly.py (18-01, issue #582).

The as-scanned state draws the gantry, the head and the syringe tower as the boxes of their scan points. This module draws
the planned machine with parts one can recognize: slotted extrusion, plates with wheels, NEMA motors, the Gripper-B CAD of
CAD/20_gripper_b/R210_redesign, the 150 mL syringe with its adapter, the lid with its standoffs and arm. Each part carries the tags of
18-00 (where its shape and its place come from), a motion group (Motions below) and a look (its transparency).

A shape here is for looking and for clash checks. It is not a part to cut or print: the placement hold of 2026-12-05 stands
(docs/head/INTERFACE.md), and every size no drawing or reading gives is ASSUMED.

Frame: X = machine X, Y from the front lower member's inner face toward the back, h above the bench (18-00's frame).
Machine Y grows toward the front, so a machine +Y move is a frame -Y move. Imported by build_asbuilt_assembly.py inside
FreeCAD; it has no Main of its own.
"""

import math
import os

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)

HeadFile = "CAD/20_gripper_b/R210_redesign/09_head_proposal/HeadProposal_LobeHold.FCStd"
TowerFile = "CAD/19_x1_tower/19-00_X1_tower_v01.FCStd"
CameraFile = "CAD/16_head_interface/16-10_Camera_holder_v01.FCStd"
ClampFile = "CAD/10_dispense/10-01_Barrel_clamp_v04_1pcs_N0.4_PLA.step"
WedgeFile = "CAD/10_dispense/10-00_Syringe_adapter_150mL_v06.FCStd"      # assembled; the print STEPs lie as printed


# The pose the model is drawn in, in machine coordinates (the firmware's X, Y, Z, B, C); the head axis stands HeadLeft left
# of machine X. The lid is drawn closed, and parked as a second, hidden set of parts
Pose = dict(X=560.0, Y=0.0, Z=0.0, B=0.0, C=30.0)

# ------------------------------------------------------------------------------------------ sizes no source gives
Notes = {
    "Parts.Adapter": ("PROVISIONAL", "issues #542 and #583: the head stands 30 forward and 10 left of today's place. The "
                                     "adapter that carries it is not designed and not drawn"),
    "Parts.HeadAxisY": ("PROVISIONAL", "head lead, 2026-12-23: the head axis at the back stop, ReachBack 293.69 less the "
                                       "30 of issue #542; the back stop itself is known to about 5"),
    "Parts.ZColumn": ("PROVISIONAL", "head lead, 2026-12-23: the scanned Z module 15 higher, its place at Z 0 (+-4): lower "
                                     "end plate h 437 to 451, extrusion to h 755, motor to h 805. The calipers of issue "
                                     "#542 settle it"),
    "Parts.EndPlate": ("ASSUMED", "head lead, 2026-12-23: the lower end plate 75 deep, from 55.4 to 130.4 behind the head "
                                  "axis; not measured (issue #583)"),
    "Parts.Camera": ("PROVISIONAL", "the head camera, its holder and its light as CAD/16_head_interface/16-10 draws them (issue "
                                    "#346): designed, not built. Its place on the head and the holder's upper end will change"),
    "Parts.XBeam": ("PHOTO", "a 2040 beam standing in the scanned box of the X beam (437.9 to 507.9 with its hardware)"),
    "Parts.GantryDetail": ("PHOTO", "plates, wheels, motors and the cable chain: from the photos, inside the scanned "
                                    "boxes"),
    "Parts.SyringeDetail": ("PHOTO", "the syringe tower's posts, plates, rods and motors: from the photos, inside the "
                                     "scanned boxes; the post is drawn upright, but at the scanned heights: "
                                     "setting it upright lifts the syringe by about 7 (issue #583)"),
    "Parts.SyringeShelfH": ("PHOTO", "the shelf rails 151 above the tip (CAD/10_dispense/10-10_Tip_cap_v03)"),
    "Parts.LidPivot": ("PROVISIONAL", "issues #540 and #583: pivot X 92.0, Y 399.5, arm 180.1, 72.5 deg toward -X; no "
                                      "bracket is designed"),
    "Parts.LidHeight": ("PROVISIONAL", "spin coater lead, 2026-12-22: the LED plate's underside 60.3 above the chuck, "
                                       "h 288.0; the lowest point with its wires is not taped"),
    "Parts.LidDetail": ("PHOTO", "standoffs, LED board and arm: from the photos"),
    "Parts.BasinSeat": ("PROVISIONAL", "spin coater lead, 2026-12-22 (issue #579): the basin's floor at the scanned "
                                       "h 191.4, so its rim at h 271.4"),
    "Parts.ModuleBars": ("PHOTO", "the module stands on two 2020 bars along X, 155 apart in the scan; the front "
                                  "bar's left end is on the left member (photo), the rear one is drawn alike; the right "
                                  "ends, X 230 and 250, are not seen in any photo (issue #583 allows 240 and 250)"),
    "Parts.ChuckDisc": ("PROVISIONAL", "the 220 magnet chuck on the scanned hub; its thickness is not measured"),
    "Parts.StripLeft": ("PROVISIONAL", "the storage strip's left edge at X 256.0, so the control box stands against the "
                                       "right members (E.BoxAtRight); storage revision D, issue #281"),
    "Shape.PHOTO": ("PHOTO", "a part's own shape or size is read from photos"),
    "Shape.PROVISIONAL": ("PROVISIONAL", "a part's own shape or size is agreed, not final"),
    "Shape.ASSUMED": ("ASSUMED", "a part's own shape or size is assumed"),
    "Parts.SupplyCover": ("ASSUMED", "issue #581: the 24 V supply is a bare board under a printed cover, drawn at the "
                                     "size of the case it came from; the cover is not designed"),
}

LidPivotX, LidPivotY, LidSwingDeg, LidPlateH = 92.0, 399.5, 72.5, 288.0
LidR, LidSheetT, LidLedT, LidStack = 120.65, 3.175, 1.5875, 42.8625
HeadAxisY0 = 263.7                  # frame Y of the head axis at machine Y 0
HeadLeft = 10.0                     # the head axis left of machine X (the carriage), issue #583
RingFaceZ0 = 394.6                  # h of the head's ring face at Z 0 (pad bottom 390.8 + 3.8)
HeadTopZ0 = 508.0                   # h of the head's top at Z 0 (owner's tape, 2026-11-16)
ColumnW, ColumnD, ColumnDx = 42.6, 22.0, 3.0   # the Z extrusion across X, front to back, and its center right of machine X
ColumnY0 = 323.5                    # its front face at machine Y 0
EndPlateY = (55.4, 130.4)           # the lower end plate, front and back edge behind the head axis
ColumnH = (437.0, 451.0, 755.0, 763.0)      # at Z 0: the lower end plate, the extrusion and the top plate; the motor to 805
HeadZMax = 163.5                    # Z where Gripper-B's pad meets the chuck (head lead); the firmware's 186 is Gripper-A's
HeadXMin = 16.0                     # the head axis's left limit with Gripper-B (issue #545)
GantryXMin = HeadXMin + HeadLeft     # the same in machine X
HeadForward = 30.0                  # the head axis's place in front of today's (issue #542)
# Machine Y is the carriage's here, as in today's firmware. Issue #542's firmware will count Y at the head axis: 30 more
HeadYMax = 170.0                    # the largest with Gripper-B (issue #542, there Y 200); today's firmware allows 200
HeadYLeft = 150.0                   # the largest left of X 350, today's firmware limit beside the syringe tower
ChainFixedX, ChainEndDx = 110.0, 35.0        # the X chain's fixed end, and its moving end right of machine X (photos)
BarGap, BarRight = 155.0, (230.0, 250.0)     # the module's bars: spacing, and the right ends of the front and rear bar


# ------------------------------------------------------------------------------------------ shapes
def Box(x0, x1, y0, y1, h0, h1):
    return Part.makeBox(x1 - x0, y1 - y0, h1 - h0, V(x0, y0, h0))


def Cyl(r, x, y, h0, h1):
    return Part.makeCylinder(r, h1 - h0, V(x, y, h0))


def CylAlong(r, p, axis, length):
    return Part.makeCylinder(r, length, V(*p), V(*axis))


def RoundPlate(x0, x1, y0, y1, h0, h1, r, axis="Z"):
    """A plate with its four corner edges along axis rounded."""
    s = Box(x0, x1, y0, y1, h0, h1)
    d = dict(X=V(1, 0, 0), Y=V(0, 1, 0), Z=V(0, 0, 1))[axis]
    edges = [e for e in s.Edges if e.tangentAt(e.FirstParameter).cross(d).Length < 1e-6]
    return s.makeFillet(r, edges)


def SlotProfile(w, d, slot=6.2, deep=5.5):
    """Outline of a slotted extrusion w x d (multiples of 20): one slot per 20 on every side, centred on the origin."""
    pts = []

    def Side(p0, along, inward, n):
        for k in range(n):
            c = p0 + along * (20.0 * k + 10.0)
            for a, b in ((-slot / 2, 0.0), (-slot / 2, deep), (slot / 2, deep), (slot / 2, 0.0)):
                pts.append(c + along * a + inward * b)

    nw, nd = int(round(w / 20.0)), int(round(d / 20.0))
    x, y = V(1, 0, 0), V(0, 1, 0)
    for corner, along, inward, n in ((V(-w / 2, -d / 2, 0), x, y, nw), (V(w / 2, -d / 2, 0), y, x * -1, nd),
                                     (V(w / 2, d / 2, 0), x * -1, y * -1, nw), (V(-w / 2, d / 2, 0), y * -1, x, nd)):
        pts.append(corner)
        Side(corner, along, inward, n)
    return Part.Face(Part.makePolygon(pts + [pts[0]]))


def Extrusion(x0, x1, y0, y1, h0, h1, axis):
    """Slotted extrusion filling the box, its length along axis; a cross section that is no multiple of 20 (a scanned
    member) is a plain bar."""
    dx, dy, dh = x1 - x0, y1 - y0, h1 - h0
    w, d, length = dict(X=(dy, dh, dx), Y=(dx, dh, dy), Z=(dx, dy, dh))[axis]
    if abs(w / 20.0 - round(w / 20.0)) > 1e-6 or abs(d / 20.0 - round(d / 20.0)) > 1e-6:
        return Box(x0, x1, y0, y1, h0, h1)
    s = SlotProfile(w, d).extrude(V(0, 0, length))
    c = V((x0 + x1) / 2, (y0 + y1) / 2, (h0 + h1) / 2)
    if axis == "X":           # profile x to machine Y, profile y to h
        m = FreeCAD.Matrix(0, 0, 1, x0, 1, 0, 0, c.y, 0, 1, 0, c.z, 0, 0, 0, 1)
    elif axis == "Y":         # profile x to machine X, profile y to h
        m = FreeCAD.Matrix(1, 0, 0, c.x, 0, 0, -1, y1, 0, 1, 0, c.z, 0, 0, 0, 1)
    else:
        m = FreeCAD.Matrix(1, 0, 0, c.x, 0, 1, 0, c.y, 0, 0, 1, h0, 0, 0, 0, 1)
    out = s.copy()
    out.transformShape(m, True)
    return out


def Nema(size, length, base, axis, shaft=20.0, shaftR=2.5):
    """A stepper motor: its mounting face centred at base, the shaft along axis (a unit vector on X, Y or Z)."""
    c = size * 0.11
    a = size / 2.0
    pts = [V(-a + c, -a, 0), V(a - c, -a, 0), V(a, -a + c, 0), V(a, a - c, 0), V(a - c, a, 0), V(-a + c, a, 0),
           V(-a, a - c, 0), V(-a, -a + c, 0)]
    body = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, -length))
    body = body.fuse([Cyl(size * 0.26, 0, 0, 0.0, 2.0), Cyl(shaftR, 0, 0, 0.0, shaft)])
    s = body.copy()
    s.Placement = FreeCAD.Placement(V(*base), FreeCAD.Rotation(V(0, 0, 1), V(*axis)))
    return s


def Wheel(x0, x1, y, h, r=12.0):
    """A V-wheel turning about X between x0 and x1."""
    t = x1 - x0
    s = Part.makeCone(r - t / 4.0, r, t / 4.0, V(x0, y, h), V(1, 0, 0))
    s = s.fuse([Part.makeCylinder(r, t / 2.0, V(x0 + t / 4.0, y, h), V(1, 0, 0)),
                Part.makeCone(r, r - t / 4.0, t / 4.0, V(x0 + 3.0 * t / 4.0, y, h), V(1, 0, 0))])
    return s.removeSplitter()


def ChainLinks(points, width, thick, y0):
    """Cable chain links along a polyline of (x, h) centres, width in Y from y0; one compound."""
    pitch, out = 20.0, []
    walk, rest = [], 0.0
    for (xa, ha), (xb, hb) in zip(points, points[1:]):
        seg = math.hypot(xb - xa, hb - ha)
        t = rest
        while t < seg:
            walk.append((xa + (xb - xa) * t / seg, ha + (hb - ha) * t / seg, math.degrees(math.atan2(hb - ha, xb - xa))))
            t += pitch
        rest = t - seg
    for x, h, deg in walk:
        link = Box(-pitch * 0.43, pitch * 0.43, 0.0, width, -thick / 2, thick / 2)
        link.Placement = FreeCAD.Placement(V(x, y0, h), FreeCAD.Rotation(V(0, 1, 0), -deg))
        out.append(link)
    return Part.makeCompound(out)


def FlatChain(points, tall, thick, h0):
    """ChainLinks lying on its side: points are (X, Y) and the links stand from h0 up."""
    s = ChainLinks(points, tall, thick, -(h0 + tall))
    s.rotate(V(0, 0, 0), V(1, 0, 0), -90.0)
    return s


def Arc(cx, ch, r, a0, a1, n=12):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), ch + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def ReadStepSolids(rel):
    s = Part.Shape()
    s.read(os.path.join(Root, *rel.split("/")))
    return s.Solids


_FcstdCache = {}


def ReadFcstd(rel):
    """[(group label, label, shape in the document's frame)] of an FCStd's solid-bearing features, read headless, once."""
    if rel not in _FcstdCache:
        _FcstdCache[rel] = _ReadFcstd(rel)
    return [(group, label, s.copy()) for group, label, s in _FcstdCache[rel]]


def _ReadFcstd(rel):
    doc = FreeCAD.openDocument(os.path.join(Root, *rel.split("/")), True)
    out = []
    try:
        for o in doc.Objects:
            shape = getattr(o, "Shape", None)
            if shape is None or shape.isNull() or not shape.Solids:
                continue
            if o.isDerivedFrom("App::Part") or o.isDerivedFrom("App::DocumentObjectGroup"):
                continue
            group = o.getParentGroup() or o.getParentGeoFeatureGroup()
            s = shape.copy()
            if hasattr(o, "getGlobalPlacement"):          # else a plain feature: its shape is already placed
                s.Placement = o.getGlobalPlacement()
            out.append((group.Label if group else "", o.Label, s))
    finally:
        FreeCAD.closeDocument(doc.Name)
    return out


def Turned(shape, dx, dy, dz, deg):
    s = shape.copy()
    s.transformShape(FreeCAD.Placement(V(dx, dy, dz), FreeCAD.Rotation(V(0, 0, 1), deg)).toMatrix(), True)
    return s


# ------------------------------------------------------------------------------------------ builders
# Each builder gets Put(name, sub, shape, kind, geo, deps, group, look, note): 18-00's Add with the motion group and the
# look. kind "part" is CAD from a file; "placeholder" is drawn here.
def BuildFrame(Put, E, FrameScan):
    """The frame of the planned machine: every member at its scanned place, the front middle member raised (ADR-0015)."""
    fs = FrameScan
    x0, x1 = E.Frame["OuterX"][0], fs["RightInnerX"] + E.Member
    xi0, xi1 = fs["LeftInnerX"], fs["RightInnerX"]
    d = fs["InnerDepth"]
    base = ["Scan.XScale", "Scan.XOrigin", "Scan.InnerDepth"]
    m = E.Member

    def Bar(name, xa, xb, ya, yb, ha, hb, axis, deps, note=""):
        # a scanned band is 20 +- 1.6: draw a real 20 bar on its top face
        if abs((hb - ha) - 20.0) < 3.0:
            ha = hb - 20.0
        Put("Frame_" + name, "Frame", Extrusion(xa, xb, ya, yb, ha, hb, axis), "placeholder", "MEAS", base + deps, "", 0,
            note)

    top = 420.0
    for face, bands in fs["Bands"].items():
        ya, yb = (-m, 0.0) if face == "front" else (d, d + m)
        for name, (h0, h1) in bands.items():
            deps, note = ["Scan.Bands"], "2020 member at its scanned height"
            if name == "lower":
                h0, h1 = 0.0, 20.0
            elif name == "top":
                h0, h1 = 400.0, 420.0
            if face == "front" and name == "middle":
                h0, h1 = E.MemberBands["front"]["middle"]
                deps, note = ["Plan.FrontMiddleRaised", "MemberBands.front/back"], "2020 member, raised (planned)"
            Bar("%s_%s" % (face, name), xi0, xi1, ya, yb, h0, h1, "X", deps, note)
    for side, (xa, xb) in (("left", (x0, xi0)), ("right", (xi1, x1))):
        Bar(side + "_lower", xa, xb, 0.0, d, 0.0, 20.0, "Y", ["Scan.SideLikeFront"])
        Bar(side + "_top", xa, xb, 0.0, d, 400.0, 420.0, "Y", ["Scan.SideLikeFront"])
        Bar(side + "_middle", xa, xb, 0.0, d, fs["SideMiddle"][side][0], fs["SideMiddle"][side][1], "Y", ["Scan.SideMiddle"])
        (ry0, ry1), _ = fs["Rails"][side]
        Put("Frame_%s_rail2040" % side, "Frame", Extrusion(xa, xb, ry0, ry1, top, top + 40.0, "Y"), "placeholder", "MEAS",
            base + ["Scan.Rails"] + (["Scan.RightRailBackEnd"] if side == "right" else []), "", 0, "side 2040 rail")
        for y in (-m, d):
            Bar("post_%s_%s" % (side, "front" if y < 0 else "back"), xa, xb, y, y + m, 0.0, top, "Z", ["Scan.Bands"],
                "corner post")
    # corner plates on the front and back faces, as in the photos
    for side, xo, sx in (("left", x0, 1.0), ("right", x1, -1.0)):
        for face, ya, yb in (("front", -m - 4.0, -m), ("back", d + m, d + m + 4.0)):
            pts = [(0, 330), (22, 330), (62, 386), (62, 420), (22, 458), (0, 458)]
            poly = [V(xo + sx * u, ya, h) for u, h in pts]
            s = Part.Face(Part.makePolygon(poly + [poly[0]])).extrude(V(0, yb - ya, 0))
            s = s.cut(Box(x0, x1, ya - 1.0, yb + 1.0, top, top + 40.0).cut(Box(xi0, xi1, ya - 1.0, yb + 1.0, top, top + 40.0)))
            Put("Frame_corner_plate_%s_%s" % (side, face), "Frame", s, "placeholder", "PHOTO",
                base + ["Parts.GantryDetail"], "", 0, "corner plate, size from the photos")


def BuildGantry(Put, E, Xc, FrameScan):
    """The moving gantry: beam, end plates, wheels, Y motors and the chain (group GantryY), the X carriage with its motor
    (GantryX), the Z column with its motor (HeadZ)."""
    dyB = -Pose["Y"]
    hx, up = Pose["X"], -Pose["Z"]
    y = ["Scan.XScale", "Parts.GantryDetail"]
    xl, xr = E.Frame["OuterX"][0], FrameScan["RightInnerX"] + E.Member

    def G(name, shape, group, geo="PHOTO", deps=(), note=""):
        Put("Gantry_" + name, "Frame", shape, "placeholder", geo, list(deps) or y, group, 0, note)

    by0, by1 = 404.0 + dyB, 424.0 + dyB
    G("X_beam", Extrusion(xl, xr, by0, by1, 464.0, 504.0, "X"), "GantryY", "PHOTO", ["Scan.Gantry.Xbeam", "Parts.XBeam"],
      "2040 beam")
    for side, xp, out in (("left", xl, -1.0), ("right", xr, 1.0)):
        a, b = sorted((xp + out * 6.0, xp + out * 12.0))
        # the plate's outline in the scan: Y 357 to 458, h 370 (photos) to 506, its lower corners cut
        poly = [V(a, u + dyB, h) for u, h in ((357, 398), (384, 370), (432, 370), (458, 398), (458, 492), (444, 506),
                                              (371, 506), (357, 492))]
        plate = Part.Face(Part.makePolygon(poly + [poly[0]])).extrude(V(b - a, 0, 0))
        plate = plate.cut(CylAlong(11.5, (a - 1.0, 409.0 + dyB, 395.0), (1, 0, 0), b - a + 2.0))
        deps = ["Scan.Gantry.Yplate_" + side, "Parts.GantryDetail"]
        G("Y_plate_" + side, plate, "GantryY", "MEAS", deps, "end plate that rolls on the side 2040")
        ia, ib = sorted((xp + out * 6.0, xp - out * 14.0))
        for k, wy in enumerate((374.0, 442.0)):
            G("Y_wheel_%s_%d" % (side, k), Wheel(ia + 4.0, ib - 4.0, wy + dyB, 473.0, 11.0), "GantryY", "PHOTO", deps,
              "V-wheel on top of the side 2040")
        G("Y_motor_" + side, Nema(42.3, 42.0, (xp + out * 12.0, 409.0 + dyB, 395.0), (-out, 0.0, 0.0), 10.0), "GantryY",
          "PHOTO", ["Scan.Gantry.Ystepper_" + side, "Parts.GantryDetail"], "NEMA 17 outboard of the end plate")
    # X chain behind the beam: it lies on its side and loops to the back; fixed end at the left, moving end on the carriage
    cx = hx + ChainEndDx
    loop = (cx + ChainFixedX) / 2.0 + 373.0
    path = [(ChainFixedX, 546.0 + dyB), (loop, 546.0 + dyB)] + Arc(loop, 496.0 + dyB, 50.0, 90.0, -90.0) + [(cx, 446.0 + dyB)]
    G("X_chain", FlatChain(path, 20.0, 15.0, 476.0), "GantryXChain", "PHOTO", ["Scan.Gantry.Xchain"] + y,
      "cable chain, its links as blocks; it lies on its side, loops toward the back and re-forms as X moves")
    G("X_chain_bracket", Box(96.0, 126.0, by1, 558.0 + dyB, 472.0, 476.0), "GantryY", "PHOTO", y, "bracket at the chain's "
      "fixed end")

    # the X carriage: plates over and under the beam's faces, wheels, the X motor, the Z nut block
    def X(name, shape, note=""):
        G("X_" + name, shape, "GantryX", "PHOTO", ["Parts.GantryDetail", "Parts.HeadAxisY"], note)

    X("plate_front", RoundPlate(hx - 45.0, hx + 45.0, 396.0 + dyB, 401.0 + dyB, 440.0, 576.0, 10.0, "Y"),
      "carriage plate, front")
    X("plate_back", RoundPlate(hx - 45.0, hx + 60.0, 427.0 + dyB, 432.0 + dyB, 422.0, 556.0, 10.0, "Y").cut(
        CylAlong(11.5, (hx, 420.0 + dyB, 445.0), (0, 1, 0), 20.0)), "carriage plate, back; it carries the X motor and the "
      "chain's end")
    for k, (wx, wh) in enumerate(((-28.0, 515.0), (28.0, 515.0), (-28.0, 453.0), (28.0, 453.0))):
        X("wheel_%d" % k, CylAlong(11.0, (hx + wx, 402.0 + dyB, wh), (0, 1, 0), 24.0), "wheel on the beam")
    X("motor", Nema(42.3, 42.0, (hx, 432.0 + dyB, 445.0), (0.0, -1.0, 0.0), 12.0), "X motor behind the beam")
    zx = hx + ColumnDx
    screwY = 363.0 + dyB
    X("z_nut_block", Box(zx - 21.5, zx + 21.5, 346.0 + dyB, 380.0 + dyB, 467.0, 534.0).cut(
        Cyl(8.4, zx, screwY, 400.0, 600.0)), "nut block of the Z module; it stays while the column moves")
    for k, sx in enumerate((-1.0, 1.0)):
        a, b = sorted((zx + sx * 8.0, zx + sx * 21.5))
        X("z_spacer_%d" % k, Box(a, b, 380.0 + dyB, 396.0 + dyB, 470.0, 531.0), "printed spacer plate")

    # the Z module: extrusion, end plates, screw and motor; it moves with X, Y and Z
    p0, c0, c1, p1 = (h + up for h in ColumnH)
    yc = ColumnY0 + dyB

    def Z(name, shape, geo="PHOTO", note=""):
        Put("Head_" + name, "Head", shape, "placeholder", geo, ["Scan.Column", "Parts.ZColumn", "Parts.HeadAxisY"], "HeadZ",
            0, note)

    w = ColumnW / 2
    body = Box(zx - w, zx + w, yc, yc + ColumnD, c0, c1)
    for sx in (-1.0, 1.0):                                # two slots in the front, one in each side
        body = body.cut(Box(zx + sx * 15.5 - 3.0, zx + sx * 15.5 + 3.0, yc, yc + 7.0, c0, c1))
        a, b = sorted((zx + sx * w, zx + sx * (w - 6.0)))
        body = body.cut(Box(a, b, yc + 8.0, yc + 14.0, c0, c1))
    Z("Z_column", body, "PHOTO", "extrusion of the Z ball-screw module that carries the head")
    ay = HeadAxisY0 + dyB
    Put("Head_Z_plate_bottom", "Head", Box(zx - 30.0, zx + 30.0, ay + EndPlateY[0], ay + EndPlateY[1], p0, c0).cut(
        Cyl(11.5, zx, screwY, p0 - 1, c0 + 1)), "placeholder", "ASSUMED", ["Scan.Column", "Parts.ZColumn", "Parts.HeadAxisY",
        "Parts.EndPlate"], "HeadZ", 0, "lower end plate of the Z module, 75 deep (assumed)")
    Z("Z_plate_top", Box(zx - 30.0, zx + 30.0, 331.0 + dyB, 379.0 + dyB, c1, p1).cut(Cyl(11.5, zx, screwY, c1 - 1, p1 + 1)),
      "PHOTO", "upper end plate of the Z module")
    Z("Z_screw", Cyl(8.0, zx, screwY, p0 + 2.0, c1 - 26.0), "PHOTO", "ball screw, 5 mm per turn")
    Z("Z_bearing", Box(zx - w, zx + w, yc + ColumnD, 379.0 + dyB, c1 - 39.0, c1 - 27.0).cut(Cyl(8.4, zx, screwY, c0, c1)),
      "PHOTO", "bearing block at the screw's top")
    Z("Z_coupler", Cyl(11.0, zx, screwY, c1 - 26.0, c1 - 2.0), "PHOTO", "coupler")
    Z("Z_motor", Nema(42.3, 42.0, (zx, screwY, p1), (0, 0, -1), 9.0), "PHOTO", "Z motor on top; it rides with Z")


def BuildHead(Put):
    """Gripper-B from CAD/20_gripper_b/R210_redesign (v33 head with the lobe hold ring proposal), turned so CAD +x is machine -X."""
    hx, ay, h0 = Pose["X"] - HeadLeft, HeadAxisY0 - Pose["Y"], RingFaceZ0 - Pose["Z"]
    deps = ["Parts.HeadAxisY", "Parts.Adapter", "Head.HeadTopAtZ0"]
    sideA = ("Foot_A", "Carriage_A", "Tube_A", "Rod_A", "Piston_A", "Cap_A", "CapPin_A", "Spring_A", "Spring2_A", "ChordPin_A",
             "Dowel_A")
    n, seat = 0, None
    for group, label, s in ReadFcstd(HeadFile):
        if label == "RMR_Mask":                           # how far a held mask reaches below the ring's face
            seat = -s.optimalBoundingBox().ZMin
        if not group.endswith(("ring_and_feet", "_v33_head", "_v33_pusher_drive")):
            continue                                      # the original ring, the ball transfers and the drawn mask
        motion = "HeadZ"
        if label.startswith("Rack_"):
            motion = "Rack" + label[-1]
        elif label.startswith("Pinion") or label.startswith("Horn_adapter") or "pinion" in label or "M3x6_adapter" in label:
            motion = "Pinion"
        elif label.startswith(sideA):
            motion = "PusherA"
        elif label.startswith(tuple(k.replace("_A", "_B") for k in sideA)):
            motion = "PusherB"
        elif label.startswith(("Ring_proposal", "Ball", "LobeMagnet", "Magnet_", "Spacer_hold")):
            # the legs and the magnets in them are fixed to the head; the ring rests on them and rises
            motion = "HeadZ" if label.startswith("Magnet_kc1_leg") else "RingFloat"
        Put("Head_GripperB_" + label, "Head", Turned(s, hx, ay, h0, 180.0), "part", "CAD", deps, motion, 0, HeadFile)
        n += 1
    # the head camera with its holder and light, in 16-10's frame: the head axis at 0, z 0 at the head's top
    for _, label, s in ReadFcstd(CameraFile):
        if not label.startswith("GripperB_envelope"):
            Put("Head_Camera_" + label, "Head", Turned(s, hx, ay, HeadTopZ0 - Pose["Z"], 180.0), "part", "CAD",
                deps + ["Parts.Camera"], "HeadZ", 0, CameraFile + " (issue #346, not built)")
    # a mask held by the ring, its label ear to the front, without a cartridge
    for _, label, s in ReadFcstd(TowerFile):
        if label == "MaskShape":
            Put("Head_Mask_on_ring", "Head", Turned(s, hx, ay, h0 - seat, 0.0), "part", "CAD", deps, "RingMask", 0,
                "a mask of %s, %.2f below the ring's face as %s seats it" % (TowerFile, seat, HeadFile))
    return n


def BuildSyringe(Put, tip, postX, M):
    """The syringe tower: the B stage and its post (fixed parts), the parts that B lowers (group SyringeB) and the
    plunger drive that C pushes (group PlungerC). tip: (X, Y, h) of the tip at B 0; postX: the tip's X in
    the scan, 3 right of the middle of the B stage and its post, which stay."""
    tx, ty, th = tip
    b, c = -Pose["B"], -Pose["C"]
    D = ["Scan.XScale", "Parts.SyringeDetail"]

    def P(name, shape, group="", geo="PHOTO", deps=(), look=0, kind="placeholder", note=""):
        Put("Syringe_" + name, "Syringe", shape, kind, geo, D + list(deps), group, look, note)

    # B module: a ball-screw module standing on its motor, screw behind the post. The post's middle is 3 left of the
    # scanned tip
    px = postX - 3.0
    sy = 44.0
    F = ["Scan.Syringe.Base_inner"]
    P("B_motor", Nema(56.4, 44.0, (px, sy, 46.0), (0, 0, 1), 14.0, 4.0), "", "PHOTO", F, note="Motor 3, at the bottom")
    for name, h in (("bottom", 46.0), ("top", 418.0)):
        P("B_plate_" + name, Box(px - 29.0, px + 29.0, 2.0, 57.0, h, h + 12.0).cut(
            Cyl(15.0 if h < 100 else 8.4, px, sy, h - 1, h + 13)), "", "PHOTO", F, note="end plate of the B module")
    col = Box(px - 21.25, px + 21.25, 2.0, 30.0, 58.0, 418.0)
    for sx in (-1.0, 1.0):
        col = col.cut(Box(px + sx * 15.5 - 3.0, px + sx * 15.5 + 3.0, 2.0, 9.0, 0, 500))
        a, b_ = sorted((px + sx * 21.25, px + sx * 15.25))
        col = col.cut(Box(a, b_, 13.0, 19.0, 0, 500))
    P("B_column", col, "", "PHOTO", F, note="extrusion of the B module")
    P("B_screw", Cyl(8.0, px, sy, 61.0, 428.0), "", "PHOTO", F, note="ball screw, 5 mm per turn")
    P("B_nut_block", Box(px - 25.0, px + 25.0, 32.0, 58.0, 354.0 + b, 414.0 + b).cut(Cyl(8.4, px, sy, 0, 500)), "SyringeB",
      "PHOTO", F, note="nut block")
    P("B_steel_plate", Box(px - 25.0, px + 25.0, 58.0, 64.0, 345.0 + b, 475.0 + b), "SyringeB", "PHOTO",
      ["Scan.Syringe.Front_post"], note="steel plate that joins the post to the nut block")
    P("B_switch", Box(px - 38.0, px - 25.5, 8.0, 48.0, 376.0, 396.0), "", "PHOTO", F, note="B limit switch board")
    # the post, a 2040 with its wide face to the operator, upright and without the bent strip behind it (issue #583; the scan
    # has it leaning back 2 deg), and its arms
    P("post_2040", Extrusion(px - 20.0, px + 20.0, 64.0, 84.0, 430.0 + b, 945.0 + b, "Z"), "SyringeB", "PHOTO",
      ["Scan.Syringe.Bpost_lower"], note="slotted post")
    panelY = (ty - 110.0, ty - 90.0)                      # the C column rides with the tip
    for k, ax in enumerate((px - 30.0, px + 30.0)):
        P("arm_%d" % k, Extrusion(ax - 10.0, ax + 10.0, 64.0, panelY[0], 890.0 + b, 910.0 + b, "Y"), "SyringeB", "PHOTO",
          ["Scan.Syringe.Upper_column", "Plan.SyringeSlide"], note="short 2020 from the post to the plunger drive's column")
    qx = tx - 3.0                                         # the plunger drive's middle moves with the tip
    P("C_column", Extrusion(qx - 40.0, qx + 40.0, panelY[0], panelY[1], 779.0 + b, 967.0 + b, "Z"), "SyringeB", "PHOTO",
      ["Scan.Syringe.Upper_column", "Plan.SyringeSlide"], note="80 x 20 slotted column behind the plunger drive")
    # plunger drive: acrylic plates, rods, screw, motor
    my = ty - 58.0
    U = ["Scan.Syringe.Top_block", "Plan.SyringeSlide", "Scan.TowerTop"]
    for name, h0, bore, rods in (("plate_motor", 1005.0, 15.5, 0), ("plate_upper", 967.0, 5.3, 1),
                                 ("plate_lower", 769.0, 5.3, 1), ("plate_foot", 739.3, 5.3, 1)):
        s = RoundPlate(qx - 45.0, qx + 45.0, panelY[0], my + 30.0, h0 + b, h0 + 10.0 + b, 6.0).cut(
            Cyl(bore, qx, my, h0 + b - 1, h0 + b + 11))
        for dx in (-32.0, 32.0) if rods else ():
            s = s.cut(Cyl(6.0, qx + dx, my, h0 + b - 1, h0 + b + 11))
        P(name, s, "SyringeB", "PHOTO", U, 60, note="clear acrylic plate")
    for k, (dx, dy) in enumerate(((-22.0, -22.0), (22.0, -22.0), (-22.0, 22.0), (22.0, 22.0))):
        P("standoff_%d" % k, Cyl(3.0, qx + dx, my + dy, 977.0 + b, 1005.0 + b), "SyringeB", "PHOTO", U)
    P("C_motor", Nema(42.3, 1079.9 - 1015.0, (qx, my, 1015.0 + b), (0, 0, -1), 24.0), "SyringeB", "PHOTO", U,
      note="long NEMA 17 of the plunger drive (Motor 2), its top at the scanned h 1079.9")
    P("C_screw", Cyl(5.0, qx, my, 739.3 + b, 991.0 + b), "SyringeB", "PHOTO", U, note="lead screw, 1 mm per turn")
    for k, dx in enumerate((-32.0, 32.0)):
        P("C_rod_%d" % k, Cyl(6.0, qx + dx, my, 739.3 + b, 977.0 + b), "SyringeB", "PHOTO", U, note="guide rod")
    ch = 905.0 + b + c                                    # underside of the plunger carriage
    car = RoundPlate(tx - 44.0, tx + 44.0, my - 16.0, ty + 34.0, ch, ch + 10.0, 6.0)
    for dx, r in ((-32.0, 10.5), (0.0, 5.3), (32.0, 10.5)):
        car = car.cut(Cyl(r, qx + dx, my, ch - 1, ch + 11))
    P("C_carriage", car, "PlungerC", "PHOTO", U, 45, note="acrylic plunger carriage")
    for k, dx in enumerate((-32.0, 32.0)):
        P("C_bearing_%d" % k, Cyl(10.5, qx + dx, my, ch, ch + 52.0).fuse(Cyl(21.0, qx + dx, my, ch + 10.0, ch + 16.0)).cut(
            Cyl(6.05, qx + dx, my, ch - 1, ch + 60)), "PlungerC", "PHOTO", U, note="flanged linear bearing")
    P("C_nut", Cyl(10.0, qx, my, ch + 10.0, ch + 22.0).cut(Cyl(5.05, qx, my, ch, ch + 30)), "PlungerC", "PHOTO", U)
    for _, label, s in ReadFcstd(WedgeFile):              # z 0 is the carriage's underside; the channel opens to the rear
        if label in ("WedgeFrame", "WedgeSlider"):
            P("clamp_" + label[5:].lower(), Turned(s, tx, ty, ch, -135.0), "PlungerC", "CAD", ["Scan.SyringeTip",
              "Plan.SyringeSlide"], 0, "part", WedgeFile)
    P("C_switch", Box(qx - 56.0, qx - 43.5, panelY[1] - 14.0, panelY[1] + 26.0, 925.0 + b, 965.0 + b), "SyringeB", "PHOTO", U,
      note="C limit switch on its bracket")
    # shelf rails and the barrel clamp
    rail0 = th + 151.0 + b
    for k, x in enumerate((tx + 33.0, tx - 33.0)):
        P("shelf_rail_%d" % k, Extrusion(x - 10.0, x + 10.0, 64.0, ty + 39.5, rail0, rail0 + 20.0, "Y"), "SyringeB", "PHOTO",
          ["Scan.SyringeTip", "Plan.SyringeSlide", "Plan.ShelfTrim", "Parts.SyringeShelfH"],
          note="2020 shelf rail, its rear end cut to 39.5 behind the syringe's center (issue #583)")
    P("shelf_spacer", Box(px + 20.0, tx + 23.0, 64.0, 84.0, rail0, rail0 + 20.0), "SyringeB", "ASSUMED",
      ["Scan.SyringeTip", "Plan.SyringeSlide", "Parts.SyringeShelfH"], note="spacer between the post and the right rail, a plain block")
    for s in ReadStepSolids(ClampFile):
        # the print is one half: its bore axis at (34, 32.5), its flange slot 2.6 to 5.4 around the barrel's flange
        for k, deg in enumerate((0.0, 180.0)):
            t = s.copy()
            t.translate(V(-34.0, -32.5, 0.0))
            P("barrel_clamp_%d" % k, Turned(t, tx, ty, th + 186.4 + b, 90.0 + deg), "SyringeB", "CAD",
              ["Scan.SyringeTip", "Plan.SyringeSlide"], 0, "part", ClampFile + ("; the second half mirrored" if k else ""))
    # the syringe: an empty barrel with resin, plunger head and rod
    s0 = th + b
    outer = Part.makeCone(3.3, 5.1, 34.0, V(tx, ty, s0)).fuse([Part.makeCone(5.1, 21.9, 5.0, V(tx, ty, s0 + 34.0)),
                                                               Cyl(21.9, tx, ty, s0 + 39.0, s0 + 189.2),
                                                               Cyl(22.5, tx, ty, s0 + 189.2, s0 + 192.0)])
    bore = Part.makeCone(4.0, 20.0, 5.0, V(tx, ty, s0 + 37.0)).fuse([Cyl(20.0, tx, ty, s0 + 42.0, s0 + 193.0),
                                                                      Cyl(1.9, tx, ty, s0 - 1.0, s0 + 38.0)])
    S = ["Scan.SyringeTip", "Plan.SyringeSlide"]
    P("150mL_barrel", outer.cut(bore).removeSplitter(), "SyringeB", "MEAS", S, 78, note="150 mL barrel, bore 40, measured "
      "2026-11-24")
    ph = s0 + 42.0 + 125.0 + c                            # piston face: 125 above the bore's floor at C 0
    P("resin", Cyl(19.9, tx, ty, s0 + 42.1, ph), "SyringeB", "ASSUMED", S, 0, note="resin in the barrel (changes with C)")
    P("plunger_head", Cyl(19.9, tx, ty, ph, ph + 14.0), "PlungerC", "PHOTO", S)
    rod = Box(tx - 9.0, tx + 9.0, ty - 1.5, ty + 1.5, ph + 14.0, ch - 2.0).fuse(
        Box(tx - 1.5, tx + 1.5, ty - 9.0, ty + 9.0, ph + 14.0, ch - 2.0))
    P("plunger_rod", rod, "PlungerC", "PHOTO", S)
    P("thumb_pad", Cyl(18.4, tx, ty, ch - 2.0, ch - 0.05), "PlungerC", "PHOTO", S)


def BuildTipCap(Put, tip, solids, rel, rot):
    """The tip cap 10-10 (closed), turned as 18-00 turns it, with its arm as its own group. Its reference syringe and shelf
    rail are drawn by BuildSyringe instead."""
    tx, ty, th = tip
    arm = ("CapArm", "StopperCup", "Stopper", "CupScrews", "CrankPin", "StrutEye", "GuideRod", "Spring")
    for label, s in solids:
        if label.startswith(("Syringe_", "ShelfRail")):
            continue
        Put("Syringe_cap_" + label, "Syringe", Turned(s, tx, ty, th - Pose["B"], rot), "part", "CAD",
            ["Scan.SyringeTip", "Plan.SyringeSlide", "Head.USign"], "CapArm" if label.startswith(arm) else "SyringeB", 0, rel)


def LidParts(cx, cy, h0, arm):
    """[(name, shape, look)] of the lid closed over (cx, cy): two clear plates, standoffs, LED board and heatsinks, the arm
    to the pivot at distance arm along +Y (turned by the caller)."""
    t, r = LidSheetT, LidR
    h1 = h0 + LidStack
    out = [("plate_lower", Cyl(r, cx, cy, h0, h0 + LidLedT).cut(Cyl(11.4, cx, cy, h0 - 1, h0 + t + 1)), 65),
           ("plate_upper", Cyl(r, cx, cy, h1 - t, h1).cut(Cyl(8.0, cx, cy, h1 - t - 1, h1 + 1)), 65)]
    n = 14
    posts = [Cyl(3.0, cx + (r - 5.0) * math.cos(2 * math.pi * (k + 0.5) / n), cy + (r - 5.0) * math.sin(2 * math.pi * (k + 0.5) / n),
                 h0 + LidLedT, h1 - t) for k in range(n)]
    out.append(("standoffs", Part.makeCompound(posts), 0))
    sinks = []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            if i or j:
                x, y = cx + 30.0 * i, cy + 30.0 * j
                s = Box(x - 7.0, x + 7.0, y - 7.0, y + 7.0, h0 + LidLedT, h0 + t + 3.0)
                s = s.fuse([Box(x - 7.0 + 3.0 * k, x - 5.5 + 3.0 * k, y - 7.0, y + 7.0, h0 + t + 3.0, h0 + t + 9.0)
                            for k in range(5)])
                sinks.append(s.removeSplitter())
    out.append(("led_heatsinks", Part.makeCompound(sinks), 0))
    boards = [Box(cx - 88.0, cx - 58.0, cy - 25.0, cy + 25.0, h0 + LidLedT, h0 + t + 16.0),
              Box(cx + 58.0, cx + 88.0, cy - 25.0, cy + 25.0, h0 + LidLedT, h0 + t + 16.0)]
    out.append(("led_drivers", Part.makeCompound(boards), 0))
    # the arm: from the plates' back edge to the hub on the pivot
    y0, y1 = cy + r - 26.0, cy + arm
    bar = Box(cx - 16.0, cx + 16.0, y0, y1, h0 + t + 9.0, h0 + t + 21.0).fuse(Cyl(16.0, cx, y1, h0 + t + 9.0, h0 + t + 21.0))
    clear = [p.BoundBox for p in posts]
    for p, bb in zip(posts, clear):
        if bb.YMax > y0 and abs(bb.Center.x - cx) < 22.0:
            bar = bar.cut(Cyl(3.4, bb.Center.x, bb.Center.y, h0, h1))
    out.append(("arm", bar.cut(Cyl(6.0, cx, y1, h0, h1)).removeSplitter(), 0))
    return out


def BuildSpinCoater(Put, chuck, SpinScan, basin, diffuser, backMembers, leftInner):
    """Module, hub, magnet chuck, basin, and the owner's lid on the pivot of issues #540 and #583, closed and parked."""
    cx, cy = chuck
    xy = ["Plan.ChuckX", "Plan.ChuckUnderTip", "Scan.SyringeTip", "Plan.SyringeSlide"]
    sp = SpinScan
    seat = sp["BasinFloor"] - 5.0

    def P(name, shape, group="", geo="MEAS", deps=(), look=0, kind="placeholder", note="", show=True):
        Put("Spin_" + name, "SpinCoater", shape, kind, geo, xy + list(deps), group, look, note, show)

    drum = Cyl(sp["ModuleD"] / 2.0, cx, cy, 20.0, seat).cut(Cyl(sp["HubD"] / 2.0 + 6.0, cx, cy, seat - 40.0, seat + 1.0))
    P("module", drum, "", "MEAS", ["Scan.ModuleD", "Scan.ModuleWallTop"], 0, note="the module as a drum of the scanned "
      "diameter; the motor and the ODrive inside are not drawn")
    for k, y in enumerate((cy - BarGap / 2 - 10.0, cy + BarGap / 2 - 10.0)):
        P("base_bar_%d" % k, Extrusion(leftInner, BarRight[k], y, y + 20.0, 0.0, 20.0, "X"), "", "PHOTO", ["Parts.ModuleBars"],
          note="2020 bar under the module")
    top = sp["HubTop"]
    P("hub", Cyl(sp["HubD"] / 2.0, cx, cy, seat - 39.0, top - 3.0), "Chuck", "MEAS", ["Scan.HubD", "Scan.HubTop"],
      note="the hub on the motor")
    disc = Cyl(110.0, cx, cy, top - 3.0, top)
    P("chuck_220", disc, "Chuck", "ASSUMED", ["Scan.HubTop", "Parts.ChuckDisc"], note="the 220 magnet chuck, its top at the "
      "scanned hub's; thickness not measured")
    for rel, s in basin:
        P("catch_basin_11-01", Turned(s, cx, cy, sp["BasinFloor"], 0.0), "", "CAD", ["Scan.BasinFloor", "Parts.BasinSeat",
          "Plan.Basin1101"], 0, "part", rel)
    # the lid, drawn with its arm along +Y and turned about the chuck so the arm meets the pivot
    dx, dy = LidPivotX - cx, LidPivotY - cy
    arm = math.hypot(dx, dy)
    lean = math.degrees(math.atan2(-dx, dy))              # turn of +Y toward the pivot, counterclockwise
    L = ["Parts.LidPivot", "Parts.LidHeight", "Parts.LidDetail", "LidD"]
    closed = LidParts(cx, cy, LidPlateH, arm)
    parts = [("lid_" + n, s, k, "placeholder", "PHOTO", "") for n, s, k in closed]
    for rel, label, s in diffuser:
        if label != "LedPlate":                           # the 11-10 file's stand-in for the lid's lower plate
            parts.append(("lid_diffuser_" + label, Turned(s, cx, cy, LidPlateH, 0.0), 0, "part", "CAD", rel))
    pivot = V(LidPivotX, LidPivotY, 0.0)
    for name, s, look, kind, geo, note in parts:
        t = s.copy()
        t.rotate(V(cx, cy, 0.0), V(0, 0, 1), lean)
        P(name, t, "Lid", geo, L, look, kind, note or "the owner's lid, closed over the chuck")
        u = t.copy()
        u.rotate(pivot, V(0, 0, 1), -LidSwingDeg)
        P(name.replace("lid_", "lid_parked_", 1), u, "LidParked", geo, L, look, kind, "the same lid, parked", False)
    # the pivot shaft and its bracket on the back member: not designed
    hc0, hc1 = backMembers["center"]                      # nothing of the hinge stands above this member
    y0 = LidPivotY
    hub1 = LidPlateH + LidSheetT + 21.0
    P("lid_pivot_shaft", Cyl(5.0, LidPivotX, y0, LidPlateH + 4.0, hc1), "Lid", "ASSUMED", L, note="pivot shaft")
    s = Box(LidPivotX - 17.0, LidPivotX + 17.0, y0 - 17.0, 461.6, hc0 + 2.0, hc1).cut(Cyl(5.2, LidPivotX, y0, hc0, hc1 + 1))
    P("lid_bracket", s, "", "ASSUMED", L, note="hinge bracket (issue #540), NOT DESIGNED: a plain block; the servo and its "
      "linkage have no place yet and are not drawn")
    P("lid_collar", Cyl(9.0, LidPivotX, y0, hub1, hub1 + 8.0).cut(Cyl(5.05, LidPivotX, y0, hub1 - 1, hub1 + 9)), "Lid",
      "ASSUMED", L)
    return arm, lean


def BuildTower(Put):
    """The storage tower of the repo: the X1 concept (ADR-0040), without its copies of the gantry's members and
    of the head, which this assembly draws itself. The deck stands at the presentation with a mask on the fork."""
    fork = ("DeckBelt",)
    for group, label, s in ReadFcstd(TowerFile):
        if label.startswith("Gantry") or label == "MaskShape" or group == "HeadEnvelope" or not s.Solids:
            continue
        motion, name = "", label
        if group == "Deck":
            motion = "ForkBelt" if label.startswith(fork) else "Deck"
        elif group in ("Fork", "Blades") or label == "CarriedMask":
            motion = "Fork"
        elif group == "Masks":
            motion = "Mask_" + label[4:]
        Put("Storage_X1_" + name, "Storage", s, "part", "CAD", ["Parts.StripLeft"], motion, 0,
            TowerFile + " (concept, ADR-0040)")


def TowerHeadPlaces():
    """[(name, X, frame Y, ring face h, (group, dz) moved first)] where the head works at the X1 concept, from tools/x1_tower_interface.py. The ring
    face stops 0.5 above the mask, which this pose shows on the fork."""
    import x1_tower_interface as X1
    (fx, fy), (sx, sy) = X1.Lifts["Axis"]["F"], X1.Lifts["Axis"]["S"]
    away = ("Deck", -X1.Lifts["VisitDeckBelow"])           # the concept's rule: the deck waits lower during a visit
    return [("take the mask at the presentation", X1.X1["MaskX"], X1.X1["PassY"], X1.X1["PresentZ"] + 5.7, None),
            ("fresh cartridge", fx, fy, X1.Lifts["StackZ"]["F"][1] + 0.5, away),
            ("spent cartridge", sx, sy, X1.Lifts["SReleaseFace"], away)]


def TowerMotions():
    """Motion rows of the X1 concept. The deck's lowest place leaves out the gap under a mask in its slot (about 1)."""
    import x1_tower_interface as X1
    x = X1.X1
    seat = x["BladeH"] - x["TabBottom"]
    present, low = x["PresentZ"] - seat, x["FirstSlotZ"] - x["NubH"] - seat
    back = x["RackY"] - x["SeatPitch"] - x["PassY"]
    src = "tools/x1_tower_interface.py (concept, ADR-0040)"
    return {
        "Deck": dict(kind="linear", axis=[0, 0, 1], range=[round(low, 2), round(present, 2)], home=round(low, 2),
                     drawn=round(present, 2), unit="mm", parent="", drive="U axis, not built", what="elevator deck; drawn at "
                     "the presentation", source=src, tag="CAD"),
        "Fork": dict(kind="linear", axis=[0, 1, 0], range=[round(x["CassetteY"] - x["PassY"], 2), round(back, 2)], home=0.0,
                     drawn=0.0, unit="mm", parent="Deck", drive="fork motor, not built", what="fork blades and the mask they "
                     "carry; minus to cassette B at the front, plus to rack A at the back", source=src, tag="CAD"),
        "ForkBelt": dict(kind="follows", parent="Deck", what="the fork's belt runs with Fork", drive="with Fork"),
        "Mask_": dict(kind="carried", parent="", what="a mask in its slot; it joins Fork while the fork carries it"),
    }


# ------------------------------------------------------------------------------------------ motion table
def MotionTable(chuck, tip, G):
    """The machine's motion groups: axis or pivot, travel, home and the drawn value, all in the assembly's frame (mm, deg).
    axis is the direction of a positive firmware move. A group without a parent moves relative to the frame."""
    cx, cy = chuck
    hx, hy = Pose["X"] - HeadLeft, HeadAxisY0 - Pose["Y"]
    mm = "mm"
    return {
        "GantryY": dict(kind="linear", axis=[0, -1, 0], range=[0.0, HeadYMax], home=0.0, drawn=Pose["Y"], unit=mm, parent="",
                        drive="G-code Y (two motors)", what="X beam, end plates, Y motors; +Y goes to the front",
                        source="carriage Y: %.0f with Gripper-B (issue #542, whose firmware will call it %.0f), %.0f left of X "
                        "350; today's firmware allows %.0f" % (HeadYMax, HeadYMax + HeadForward, HeadYLeft, G["YMax"]),
                        tag="PROVISIONAL"),
        "GantryX": dict(kind="linear", axis=[1, 0, 0], range=[GantryXMin, G["XMax"]], home=GantryXMin, drawn=Pose["X"], unit=mm,
                        parent="GantryY", drive="G-code X", what="X carriage at machine X; the head axis is "
                        "%.0f left of it" % HeadLeft,
                        source="firmware X_MAX_POS; the head axis from X %.0f on with Gripper-B (issue #545); today's home "
                        "is machine X 0" % HeadXMin,
                        tag="MEAS"),
        "GantryXChain": dict(kind="follows", parent="GantryY", what="cable chain: re-form it for each X (fixed end at X %.0f, "
                             "moving end %.0f right of machine X)" % (ChainFixedX, ChainEndDx), drive="with X"),
        "HeadZ": dict(kind="linear", axis=[0, 0, -1], range=[0.0, HeadZMax], home=0.0, drawn=Pose["Z"], unit=mm, parent="GantryX",
                      drive="G-code Z", what="Z module and Gripper-B; +Z goes down",
                      source="head lead, 2026-12-23: the pad at the chuck; the firmware's Z_MAX_POS 186 is Gripper-A's limit", tag="PROVISIONAL"),
        "Pinion": dict(kind="rotary", axis=[0, 0, 1], pivot=[hx, hy], range=[0.0, None], home=0.0, drawn=0.0, unit="deg",
                       parent="HeadZ", drive="servo 0 (M280 P0)", what="pinion that slides the two racks apart; the servo "
                       "angles are not measured", source="CAD/20_gripper_b/R210_redesign", tag="ASSUMED"),
        "RackA": dict(kind="linear", axis=[1, 0, 0], range=[0.0, 20.0], home=0.0, drawn=0.0, unit=mm, parent="HeadZ",
                      drive="with Pinion", what="rack A", source="head lead, from the CAD (slides 0 to 20)", tag="CAD"),
        "RackB": dict(kind="linear", axis=[-1, 0, 0], range=[0.0, 20.0], home=0.0, drawn=0.0, unit=mm, parent="HeadZ",
                      drive="with Pinion", what="rack B", source="head lead, from the CAD (slides 0 to 20)", tag="CAD"),
        "PusherA": dict(kind="linear", axis=[0, 0, -1], range=[0.0, 14.25], home=0.0, drawn=0.0, unit=mm, parent="HeadZ",
                        drive="with RackA", what="pusher foot A; down 4.25, 7.5, 11.0, 14.25 at a rack slide of 5, 10, 15, 20",
                        source="head lead, from the CAD", tag="CAD"),
        "PusherB": dict(kind="linear", axis=[0, 0, -1], range=[0.0, 14.25], home=0.0, drawn=0.0, unit=mm, parent="HeadZ",
                        drive="with RackB", what="pusher foot B, as A", source="head lead, from the CAD", tag="CAD"),
        "RingFloat": dict(kind="linear", axis=[0, 0, 1], range=[0.0, 12.2], home=0.0, drawn=0.0, unit=mm, parent="HeadZ",
                          drive="pushed up at a press",
                          what="magnet ring with its balls and magnets; rests on the legs and rises when it lands",
                          source="head lead (float 0 to 12.2)", tag="CAD"),
        "RingMask": dict(kind="carried", parent="RingFloat", what="a mask on the ring; hide it while the head holds none"),
        "SyringeB": dict(kind="linear", axis=[0, 0, -1], range=[0.0, 295.0], home=0.0, drawn=Pose["B"], unit=mm, parent="",
                         drive="G-code B", what="syringe, its shelf and the plunger drive; +B goes down",
                         source="firmware J_MAX_POS", tag="MEAS"),
        "PlungerC": dict(kind="linear", axis=[0, 0, -1], range=[0.0, 125.0], home=0.0, drawn=Pose["C"], unit=mm,
                         parent="SyringeB", drive="G-code C", what="plunger carriage, rod and piston; +C dispenses. The "
                         "part named Syringe_resin shrinks with it", source="firmware K_MAX_POS", tag="MEAS"),
        "CapArm": dict(kind="rotary", axis=[1, 0, 0], pivot=None, range=[0.0, None], home=0.0, drawn=0.0, unit="deg",
                       parent="SyringeB", drive="tip cap servo (not in the firmware)", what="tip cap arm, drawn closed; the "
                       "open pose is CAD/10_dispense/10-10_Tip_cap_v03_assembly_open.step", source="issue #243", tag="CAD"),
        "Lid": dict(kind="rotary", axis=[0, 0, -1], pivot=[LidPivotX, LidPivotY], range=[0.0, LidSwingDeg], home=LidSwingDeg,
                    drawn=0.0, unit="deg", parent="", drive="servo 1 (M280 P1): S115 closed, S30 parked",
                    what="lid, arm and shaft; 0 closed over the chuck, %.1f parked toward -X" % LidSwingDeg,
                    source="issues #540 and #583", tag="PROVISIONAL"),
        "LidParked": dict(kind="copy", parent="", what="the lid drawn a second time, parked: hide it when Lid moves"),
        "Chuck": dict(kind="rotary", axis=[0, 0, 1], pivot=[cx, cy], range=[None, None], home=0.0, drawn=0.0, unit="deg",
                      parent="", drive="M750 (ODrive)", what="hub and magnet chuck; turns without a limit",
                      source="chuck axis planned, issue #583", tag="INTERFACE"),
    }
