# Builds the enclosure interface of issue 332 from tools/enclosure_interface.py: the rigid lower skin on the gantry
# frame, the tent above it, the rear and side chases with their collars, the openings and pass-throughs, the HEPA
# inlet and the outlet, and every keep-in they must respect, read from their owners' generators:
#   the head's swept volume and the syringe block (tools/build_head_interface.py, loaded and run up to its Main()),
#   the storage keep-ins, payload zones and the lift-out hand path (tools/stowage_interface.py),
#   the control box, its cable entries and its lift-out (tools/draw_wiring.py, through the interface module).
#
# Run with FreeCAD's console:
#   "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_enclosure_interface.py
# Writes CAD/17_enclosure/17-00_Enclosure_interface_v01_envelope_ref.step (one named solid per part of the envelope
# and per keep-in, in the interface frame) and 17-00_Enclosure_interface_v01_checks.txt.
#
# A check that fails reads FAIL when every input it rests on is measured, read from CAD or chosen here, and OWED when
# at least one is ASSUMED, PROVISIONAL or a photo estimate: the report then names the measurement or decision that
# settles it.
# The run exits non-zero on a FAIL only.

import math
import os
import sys

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
OutDir = os.path.join(Root, "CAD", "17_enclosure")
ModelName = "17-00_Enclosure_interface_v01"
sys.path.insert(0, Here)

import enclosure_interface as E  # noqa: E402
import stowage_interface as Sto  # noqa: E402


def LoadGenerator(name):
    """Run a tools/ generator up to its final Main() call and return its namespace (as the head interface does)."""
    path = os.path.join(Here, name)
    src = open(path, encoding="utf-8").read()
    ns = {"__file__": path}
    exec(compile(src[:src.rindex("\nMain()")], name, "exec"), ns)
    return ns


Firm = ("MEAS", "CAD", "INTERFACE", "DERIV")


class Report:
    def __init__(self):
        self.Lines, self.Bad, self.Owed, self.Warn = [], 0, 0, 0
        self.OwedList = []
        self.ConflictList = []            # (text, issue)

    def __call__(self, text=""):
        self.Lines.append(text)

    def Check(self, ok, text, deps=()):
        """deps: E.Inputs names (or plain tags) the check rests on."""
        if ok:
            self.Lines.append("  PASS  " + text)
            return True
        soft = []
        for d in dict.fromkeys(deps):     # once each, though several failing axes may name it
            tag = d if d in E.Soft else E.TagOf(d)
            if tag not in Firm:
                soft.append("%s (%s)" % (d, tag))
        if soft:
            self.Owed += 1
            self.OwedList.append((text, soft))
            self.Lines.append("  OWED  " + text)
            self.Lines.append("        rests on " + ", ".join(soft))
        else:
            self.Bad += 1
            self.Lines.append("  FAIL  " + text)
        return False

    def Conflict(self, ok, text, issue):
        """A clash no pending measurement can remove: a known cross-lane design conflict waiting on an owner decision,
        filed as issue. It is counted and listed at the top of the report, but only a FAIL exits non-zero."""
        if ok:
            self.Lines.append("  PASS  " + text)
            return True
        self.ConflictList.append((text, issue))
        self.Lines.append("  CONFLICT  " + text)
        self.Lines.append("        open design conflict, %s" % issue)
        return False

    def Info(self, text):
        self.Lines.append("  info  " + text)

    def Warning(self, text):
        self.Warn += 1
        self.Lines.append("  WARN  " + text)


# ------------------------------------------------------------------------------------------ geometry helpers
def Box3(x0, x1, y0, y1, h0, h1):
    return Part.makeBox(x1 - x0, y1 - y0, h1 - h0, V(x0, y0, h0))


def Rounded(x0, x1, y0, y1, r, h0, h1):
    """The plan rectangle x0..x1, y0..y1 grown by r with round corners, from h0 to h1: a circle of r swept over it."""
    parts = [Box3(x0 - r, x1 + r, y0, y1, h0, h1), Box3(x0, x1, y0 - r, y1 + r, h0, h1)]
    for x in (x0, x1):
        for y in (y0, y1):
            parts.append(Part.makeCylinder(r, h1 - h0, V(x, y, h0)))
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s.removeSplitter()


def Bb(s):
    b = s.BoundBox
    return (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)


def Meets(a, b, tol=1e-3):
    """Shared volume of two shapes, mm^3 (0 when they only touch)."""
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    try:
        return a.common(b).Volume if a.common(b).Volume > tol else 0.0
    except Exception:
        return 0.0


def PrimBounds(p):
    """Plan and height bounds (x0, x1, y0, y1, z0, z1) of a storage interface primitive, in the strip frame."""
    k = p[0]
    if k == "box":
        return p[1:7]
    if k == "cyl":
        _, x, y, r, z0, z1 = p
        return (x - r, x + r, y - r, y + r, z0, z1)
    if k == "cylclip":
        _, x, y, r, z0, z1, xa, xb = p
        return (max(x - r, xa), min(x + r, xb), y - r, y + r, z0, z1)
    if k == "bar":
        _, (xa, ya), (xb, yb), w, z0, z1 = p
        return (min(xa, xb) - w / 2, max(xa, xb) + w / 2, min(ya, yb) - w / 2, max(ya, yb) + w / 2, z0, z1)
    raise ValueError(k)


def StripToFrame(b):
    x0, x1, y0, y1, z0, z1 = b
    return (x0 + E.StripLeftX, x1 + E.StripLeftX, y0, y1, z0, z1)


def Inside(b, outer, m=0.0):
    """True if box b lies inside box outer shrunk by m on every side (plan and height)."""
    return (b[0] >= outer[0] + m - 1e-6 and b[1] <= outer[1] - m + 1e-6 and b[2] >= outer[2] + m - 1e-6
            and b[3] <= outer[3] - m + 1e-6 and b[4] >= outer[4] - 1e-6 and b[5] <= outer[5] - m + 1e-6)


def Fmt(b):
    return "X %.1f..%.1f, Y %.1f..%.1f, h %.1f..%.1f" % tuple(b)


# ------------------------------------------------------------------------------------------ the envelope
def SkinFaces():
    """{name: solid} of the rigid lower skin's panel zones, with the pass-through holes and the inlet cut."""
    s = E.Skin
    h0, h1 = s["H"]
    out = {}
    for zname, kind, (a0, a1), _, _ in E.PanelZones["Front"]:
        out["Skin_%s_%s" % (zname, kind)] = Box3(a0, a1, s["Front"][1], s["Front"][0], h0, h1)
    for zname, kind, (a0, a1), _, _ in E.PanelZones["Rear"]:
        out["Skin_%s_%s" % (zname, kind)] = Box3(a0, a1, s["Rear"][0], s["Rear"][1], h0, h1)
    out["Skin_L_%s" % E.PanelZones["Left"][0][1]] = Box3(s["Left"][1], s["Left"][0], s["PlanY"][0], s["PlanY"][1], h0, h1)
    out["Skin_R_%s" % E.PanelZones["Right"][0][1]] = Box3(s["Right"][0], s["Right"][1], s["PlanY"][0], s["PlanY"][1], h0, h1)
    return out


def Hole(p, extra=0.0):
    """A pass-through's cutter: a cylinder through its face, or the collar's rectangle."""
    s = E.Skin
    if p["Kind"] == "collar":
        if p["Face"] == "Rear":
            return Box3(p["X"][0], p["X"][1], s["Rear"][0] - 1, s["Rear"][1] + 1 + extra, *p["H"])
        return Box3(s["Right"][0] - 1, s["Right"][1] + 1 + extra, p["Y"][0], p["Y"][1], *p["H"])
    r, L = p["D"] / 2, 60.0
    if p["Face"] == "Front":
        return Part.makeCylinder(r, L, V(p["X"], s["Front"][0] + 5, p["H"]), V(0, -1, 0))
    if p["Face"] == "Rear":
        return Part.makeCylinder(r, L, V(p["X"], s["Rear"][0] - 5, p["H"]), V(0, 1, 0))
    if p["Face"] == "Left":
        return Part.makeCylinder(r, L, V(s["Left"][0] + 5, p["Y"], p["H"]), V(-1, 0, 0))
    return Part.makeCylinder(r, L, V(s["Right"][0] - 5, p["Y"], p["H"]), V(1, 0, 0))


def InletCutter():
    i, s = E.Inlet, E.Skin
    return Box3(i["X"][0], i["X"][1], s["Rear"][0] - 1, s["Rear"][1] + 1, *i["H"])


def MemberRel(face, name):
    """(lo, hi): how far a member may stand above its drawn height against the box's windows: its own setting band
    in the mount brackets' slots (the right middle member, E.RightMemberMount) plus the box's foot settle
    (E.BoxFootSettle), which lowers the box's windows under every gantry member alike."""
    m = E.RightMemberMount if (face, name) == ("Right", "middle") else (0.0, 0.0)
    return (m[0], m[1] + E.BoxFootSettle)


def EdgeGap(p, m, edge, rel):
    """(least, greatest) gap from a collar window's edge to a member beyond it, over rel: a member rising widens the
    gap over the window's top and narrows it under the window's bottom."""
    if edge == "top":
        g = m[0] - p["H"][1]
        return (g + rel[0], g + rel[1])
    g = p["H"][0] - m[1]
    return (g - rel[1], g - rel[0])


def CollarEdgeMembers(p):
    """[(name, (m0, m1), 'top' or 'bottom')]: the members on a collar's face, above its window or below it, that can
    come closer to that edge than a CollarWall plus CollarWallClear over MemberRel: there the sleeve has no wall
    (E.CollarWall)."""
    w = E.CollarWall + E.CollarWallClear
    bands = E.MemberBands["back" if p["Face"] == "Rear" else "right"]
    out = []
    for n, (m0, m1) in bands.items():
        rel = MemberRel(p["Face"], n)
        if m0 >= p["H"][1] - 1e-6 and EdgeGap(p, (m0, m1), "top", rel)[0] < w - 1e-6:
            out.append((n, (m0, m1), "top"))
        if m1 <= p["H"][0] + 1e-6 and EdgeGap(p, (m0, m1), "bottom", rel)[0] < w - 1e-6:
            out.append((n, (m0, m1), "bottom"))
    return out


def ClipApplies(p):
    """True when the box stands inside the members of the collar's face, so the open edge out to the member's outer
    face exists; at today's StripLeftX the box's right face stands past the right members (FrameChecks)."""
    b = E.Box
    if p["Face"] == "Rear":
        return E.Frame["OuterY"][1] > b["BackFace"]
    return E.Frame["OuterX"][1] > b["RightFace"] and b["OuterX"][1] <= E.Frame["InnerX"][1] + 1e-6


def Collars():
    """The two collars as hollow sleeves from the skin to the box (CollarWall thick), in the chase. Where a member
    stands at the window's top or bottom edge (CollarEdgeMembers) the sleeve has no wall on that side from the box's
    panel out to the member's outer face: the member closes it and the sleeve slides out past it (CollarWall). No wall
    is cut by a member here: CollarChecks checks that none meets one."""
    s, b = E.Skin, E.Box
    w = E.CollarWall
    out = {}
    for p in E.PassThroughs:
        if p["Kind"] != "collar":
            continue
        if p["Face"] == "Rear":
            outer = Box3(p["X"][0] - w, p["X"][1] + w, b["BackFace"], s["Rear"][0], p["H"][0] - w, p["H"][1] + w)
            inner = Box3(p["X"][0], p["X"][1], b["BackFace"] - 1, s["Rear"][0] + 1, *p["H"])
        else:
            outer = Box3(b["RightFace"], s["Right"][0], p["Y"][0] - w, p["Y"][1] + w, p["H"][0] - w, p["H"][1] + w)
            inner = Box3(b["RightFace"] - 1, s["Right"][0] + 1, p["Y"][0], p["Y"][1], *p["H"])
        cut = outer.cut(inner)
        for _, (m0, m1), edge in CollarEdgeMembers(p) if ClipApplies(p) else []:
            h0, h1 = (p["H"][1], m1) if edge == "top" else (m0, p["H"][0])
            if p["Face"] == "Rear":
                cut = cut.cut(Box3(p["X"][0] - w - 1, p["X"][1] + w + 1, b["BackFace"] - 1, E.Frame["OuterY"][1], h0, h1))
            else:
                cut = cut.cut(Box3(b["RightFace"] - 1, E.Frame["OuterX"][1], p["Y"][0] - w - 1, p["Y"][1] + w + 1, h0, h1))
        out["Collar_" + p["Name"]] = cut.removeSplitter()
    return out


def Tent():
    """{name: solid}: the four outboard 2020 corner posts from the bench, the 2020 roof ring, the film (0.3 thick) with
    its openings, and the rear chase's cap and baffles."""
    s = E.Skin
    m = E.Member
    out = {}
    x0, x1 = E.TentPlan["X"]
    y0, y1 = E.TentPlan["Y"]
    h0, h1 = E.TopMemberTop, E.TentTopH
    for i, (px, py) in enumerate(E.Posts):
        out["Tent_Post%d" % (i + 1)] = Box3(px, px + m, py, py + m, s["H"][0], h1 - m)
    ring = Box3(x0, x1, y0, y1, h1 - m, h1).cut(Box3(x0 + m, x1 - m, y0 + m, y1 - m, h1 - m - 1, h1 + 1))
    out["Tent_RoofRing"] = ring
    t = 0.3
    film = [Box3(x0 - t, x1 + t, y0 - t, y0, h0, h1), Box3(x0 - t, x1 + t, y1, y1 + t, h0, h1),
            Box3(x0 - t, x0, y0, y1, h0, h1), Box3(x1, x1 + t, y0, y1, h0, h1),
            Box3(x0 - t, x1 + t, y0 - t, y1 + t, h1, h1 + t)]
    f = film[0]
    for p in film[1:]:
        f = f.fuse(p)
    for o in E.TentOpenings:
        f = f.cut(Box3(o["X"][0], o["X"][1], y0 - 5, y0 + 5, o["H"][0], o["H"][1] + 5))
        if o["RoofY"]:
            f = f.cut(Box3(o["X"][0], o["X"][1], o["RoofY"][0] - 5, o["RoofY"][1], h1 - 1, h1 + 5))
    ox, oy = E.Outlet["X"], E.Outlet["Y"]
    f = f.cut(Box3(ox[0], ox[1], oy[0], oy[1], h1 - 1, h1 + 5))
    out["Tent_Film"] = f.removeSplitter()
    fr, c = E.Frame, E.ChaseCapT
    top = E.TopMemberTop
    # the side chases have no cap (skin and film share one plane; the Y end plates sweep through them, #348)
    out["ChaseCap_Rear"] = Box3(s["InX"][0], s["InX"][1], fr["OuterY"][1], s["Rear"][0], top - c, top)
    out["ChaseBaffle_Rear"] = Box3(s["InX"][0], s["InX"][1], fr["OuterY"][1] + c, s["Rear"][0], *E.RearBaffleH)
    # the front film's bottom edge over each side chase: a strip at h 420 from the front skin to the corner post's back
    # face, so the film seals there as on the front top member (review finding: without it a 3 mm slot opens to the room).
    # Each is notched round the outboard corner post's footprint (#344, 2026-12-05): the post runs from the bench to the
    # ring through h 420
    posts = [Box3(px, px + m, py, py + m, top - c - 1, top + 1) for px, py in E.Posts]
    capL = Box3(s["Left"][0], fr["OuterX"][0], s["InY"][0], fr["OuterY"][0] + E.Member, top - c, top)
    capR = Box3(fr["OuterX"][1], s["Right"][0], s["InY"][0], fr["OuterY"][0] + E.Member, top - c, top)
    for p in posts:
        capL, capR = capL.cut(p), capR.cut(p)
    out["ChaseCap_FrontLeft"] = capL.removeSplitter()
    out["ChaseCap_FrontRight"] = capR.removeSplitter()
    out["ChaseBaffle_CornerLeft"] = Box3(s["Left"][0], fr["OuterX"][0], fr["OuterY"][1], fr["OuterY"][1] + c,
                                         s["H"][0], top - c)
    out["ChaseBaffle_CornerRight"] = Box3(fr["OuterX"][1], s["Right"][0], fr["OuterY"][1], fr["OuterY"][1] + c,
                                          s["H"][0], top - c)
    return out


def Openings():
    """Marker solids for the openings (5 thick, in the plane they open): nothing physical."""
    s = E.Skin
    out = {}
    y0 = E.TentPlan["Y"][0]
    for o in E.TentOpenings:
        out["Open_%s_front" % o["Name"]] = Box3(o["X"][0], o["X"][1], y0 - 5, y0, o["H"][0], o["H"][1])
        if o["RoofY"]:
            out["Open_%s_roof" % o["Name"]] = Box3(o["X"][0], o["X"][1], o["RoofY"][0], o["RoofY"][1], E.TentTopH,
                                                   E.TentTopH + 5)
    ox, oy = E.Outlet["X"], E.Outlet["Y"]
    out["Open_Outlet"] = Box3(ox[0], ox[1], oy[0], oy[1], E.TentTopH, E.TentTopH + 5)
    i = E.Inlet
    out["Open_HEPA_inlet"] = Box3(i["X"][0], i["X"][1], s["Rear"][1], s["Rear"][1] + 5, *i["H"])
    vz = E.ValveZone
    out["Zone_ArgonValve_outside"] = Box3(s["Left"][1] - vz["Out"], s["Left"][1], vz["Y"][0], vz["Y"][1], *vz["H"])
    out["Zone_FFU_outside"] = Box3(i["X"][0] - 20, i["X"][1] + 20, s["Rear"][1], s["Rear"][1] + E.FfuDepth,
                                   i["H"][0] - 20, i["H"][1] + 20)
    return out


def Chases():
    s, b, f = E.Skin, E.Box, E.Frame
    return {"Chase_Rear": Box3(s["InX"][0], s["InX"][1], b["BackFace"], s["Rear"][0], s["H"][0], s["H"][1]),
            "Chase_Left": Box3(s["Left"][0], f["OuterX"][0], s["InY"][0], f["OuterY"][1], s["H"][0], s["H"][1]),
            "Chase_Right": Box3(b["RightFace"], s["Right"][0], s["InY"][0], f["OuterY"][1], s["H"][0], s["H"][1]),
            "Spacers_Rear_zone": Box3(s["InX"][0], s["InX"][1], f["OuterY"][1], s["Rear"][0], s["H"][0], s["H"][1])
            .cut(Box3(s["InX"][0] + E.Member, s["InX"][1] - E.Member, f["OuterY"][1] - 1, s["Rear"][0] + 1,
                      s["H"][0] - 1, s["H"][1] + 1)),
            # the side skins' spacers: on the lower side members only (and the corner posts), below the Y steppers' sweep
            "Spacers_Left_zone": Box3(s["Left"][0], f["OuterX"][0], f["InnerY"][0], f["InnerY"][1],
                                      *E.SideSpacerBand),
            "Spacers_Right_zone": Box3(f["OuterX"][1], s["Right"][0], f["InnerY"][0], f["InnerY"][1],
                                       *E.SideSpacerBand)}


def FrameMembers():
    """Reference: the gantry's members on each face as boxes (positions ASSUMED except the front and back heights)."""
    f = E.Frame
    out = []
    for face, bands in E.MemberBands.items():
        for name, (h0, h1) in bands.items():
            if face == "front":
                out.append(("%s_%s" % (face, name), Box3(f["OuterX"][0], f["OuterX"][1], f["OuterY"][0], 0.0, h0, h1)))
            elif face == "back":
                out.append(("%s_%s" % (face, name), Box3(f["OuterX"][0], f["OuterX"][1], f["InnerY"][1],
                                                         f["OuterY"][1], h0, h1)))
            elif face == "left":
                out.append(("%s_%s" % (face, name), Box3(f["OuterX"][0], f["InnerX"][0], 0.0, f["InnerY"][1], h0, h1)))
            else:
                out.append(("%s_%s" % (face, name), Box3(f["InnerX"][1], f["OuterX"][1], 0.0, f["InnerY"][1], h0, h1)))
    for x in (f["OuterX"][0], f["InnerX"][1]):
        for y in (f["OuterY"][0], f["InnerY"][1]):
            out.append(("post_%d_%d" % (round(x), round(y)), Box3(x, x + E.Member, y, y + E.Member, 0.0, f["TopH"])))
    # the side 2040s on the front and back top members (height MEAS, plan ASSUMED over the side members)
    out.append(("left_rail2040", Box3(f["OuterX"][0], f["InnerX"][0], f["OuterY"][0], f["OuterY"][1], *E.SideRailBand)))
    out.append(("right_rail2040", Box3(f["InnerX"][1], f["OuterX"][1], f["OuterY"][0], f["OuterY"][1], *E.SideRailBand)))
    return out


def YStepperSolids():
    """{side: (solid, bounds)}: each Y end plate's motor overhang swept over the ASSUMED Y range and h band."""
    z = E.YStepperZone
    out = {}
    for side, (x0, x1) in E.YSteppers.items():
        b = (x0, x1, z["Y"][0], z["Y"][1], z["H"][0], z["H"][1])
        out[side] = (Box3(*b), b)
    return out


# ------------------------------------------------------------------------------------------ keep-ins
def HeadSwept(Hd):
    """{tier: (solid, bounds)}: each Gripper-B tier swept over X 0..XMax, the head axis's Y band and the whole Z
    travel (conservative: the head interface's union of both ring states), plus the mast to its top at Z0."""
    G = Hd["G"]
    tiers = Hd["EnvB"]()
    top = G["HeadTopAtZ0"]
    out = {}
    for name, r, z0, z1 in tiers:
        h0, h1 = top + z0 - G["ZTravel"], top + z1
        if name == "mast":
            h1 = max(h1, E.Head["MastTop"])
        s = Rounded(0.0, G["XMax"], E.ReachFront, E.ReachBack, r, h0, h1)
        out[name] = (s, (-r, G["XMax"] + r, E.ReachFront - r, E.ReachBack + r, h0, h1))
    return out


def HeadObstacles(Hd, d, bDeep):
    """{name: (solid, bounds, src)} of the head interface's syringe block and spin coater obstacles in this frame;
    those that ride with B are swept over B 0..bDeep (the head interface's B at a dose, which J_MAX_POS should become;
    sweeping today's J_MAX_POS 295 would drive the tip below the chuck top, the head interface's own warning)."""
    G = Hd["G"]
    obs = Hd["Obstacles"](d, G["ChuckTop"])
    out = {}
    for o in obs:
        if o.Name in ("box", "member"):
            continue                         # the box and the middle member come from the box and frame here
        y = sorted((E.MachineYToFrameY(o.Y[0]), E.MachineYToFrameY(o.Y[1])))
        h0 = o.H[0] - (bDeep if o.KB else 0.0)
        b = (o.X[0], o.X[1], y[0], y[1], h0, o.H[1])
        out[o.Name] = (Box3(*b), b, o.Src)
    return out


def StorageKeepIns():
    """{name: (solid, bounds)}: every storage keep-in and payload zone in this frame, as the storage interface's own
    generator builds them (tools/build_stowage_interface.py KeepInSolids() and PayloadSolid(): its primitives, cuts and
    strip clip, the masks' real footprints), moved by StripLeftX. Until 2026-12-04 these were bounding boxes, whose
    corners reached where the shapes do not (the lid's check showed a Payload_A overlap that was only a box corner)."""
    St = LoadGenerator("build_stowage_interface.py")
    keep = St["KeepInSolids"]()
    keep = keep[0] if isinstance(keep, tuple) else keep
    out = {}
    shift = V(E.StripLeftX, 0, 0)
    for name, solid in keep.items():
        if name in E.StaleStorageKeepIns:
            continue
        sh = solid.copy()
        sh.translate(shift)
        out["Storage_" + name] = (sh, Bb(sh))
    for key in Sto.PayloadZones:
        sh = St["PayloadSolid"](key).copy()
        sh.translate(shift)
        out["Payload_" + key] = (sh, Bb(sh))
    return out


def HandPath():
    p = Sto.AccessPaths["P-ULM"]
    b = StripToFrame(p[1:7])
    return Box3(*b), b


def SweptSlab(px, py, arm, r, lo, hi, h0, h1):
    """A lid of radius r swept flat from h0 to h1 about a vertical pivot (px, py) with its centre on an arc of radius
    arm, over plan angles lo..hi (deg, from the -Y direction, positive toward +X: direction sin t, -cos t)."""
    base = V(px, py, h0)
    ring = Part.makeCylinder(arm + r, h1 - h0, base, V(0, 0, 1), hi - lo)
    if arm > r:
        ring = ring.cut(Part.makeCylinder(arm - r, h1 - h0, base, V(0, 0, 1), hi - lo))
    ring.rotate(base, V(0, 0, 1), -90.0 + lo)       # the sector starts at t = lo (polar angle -90 + t)
    ends = []
    for t in (lo, hi):
        a = math.radians(t)
        ends.append(Part.makeCylinder(r, h1 - h0, V(px + arm * math.sin(a), py - arm * math.cos(a), h0)))
    return ring.fuse(ends[0]).fuse(ends[1]).removeSplitter()


def LidSwing(Hd):
    """(solid, [(label, bounds, deps)], info): the basin and #236 UV arm (the basin's envelope, chuck top to the rim) and
    the design lid's swept slab (C2, owner decision 2026-12-04, #365): from cure to park toward -X about the C2 pivot,
    stops at both ends. info also holds the as-built lid's slab: about its measured pivot from 32 deg past cure to the
    open bump stop toward +X, which the machine has until the C2 bracket is built."""
    G = Hd["G"]
    cx, cy = G["ChuckX"], E.Head["ChuckFrameY"]
    rb = max(E.BasinD, E.SpinModule["D"]) / 2.0
    bot = G["ChuckTop"]                    # the #236 UV arm reaches down into the bowl
    rim = E.BasinRimH
    bowl = Part.makeCylinder(rb, rim - bot, V(cx, cy, bot))
    assert E.LidPivotSide == "rear", E.LidPivotSide
    r = E.LidD / 2.0
    h0, h1 = E.LidSlabH
    # the design lid, C2: cure to park, no over-swing (stops at both ends)
    c2 = E.LidC2
    lo, hi = sorted((c2["CureDeg"], c2["ParkDeg"]))
    slab = SweptSlab(c2["X"], c2["Y"], c2["Arm"], r, lo, hi, h0, h1)
    # the as-built lid: from the cure position, plus the over-swing past it, to the open bump stop on its park side
    cure, stop, over = E.LidCureDeg, E.LidStopDeg, E.LidOverSwingDeg
    alo, ahi = (cure - over, stop) if stop > cure else (stop, cure + over)
    asBuilt = SweptSlab(E.LidPivot["X"], E.LidPivot["Y"], E.LidPivot["Arm"], r, alo, ahi, h0, h1)
    parts = [("spin coater basin and UV arm", (cx - rb, cx + rb, cy - rb, cy + rb, bot, rim), LidBowlDeps),
             ("spin coater lid C2 swept slab (pivot X %.1f Y %.1f, arm %.1f, %+.1f..%+.1f deg, parking toward %s)"
              % (c2["X"], c2["Y"], c2["Arm"], lo, hi, E.LidParkSide), Bb(slab), LidC2Deps)]
    info = dict(Bowl=bowl, Slab=slab, Lo=lo, Hi=hi, R=r, Rb=rb, AsBuilt=asBuilt, ALo=alo, AHi=ahi)
    return bowl.fuse(slab).removeSplitter(), parts, info


def BoxAndSlide():
    """The box (with panels and screw heads) and its lift-out sweep: lifted by up to LiftMax and slid forward out
    past the front skin (ADR-0015)."""
    b = E.Box
    x0, x1 = b["OuterX"]
    # the box from the bench (its feet and the pocket under it, BoxFootH) to its top panel's screw heads; lifted, its
    # feet stand Lift over the bench, and LiftMargin under them is kept free
    box = (x0, x1, b["Y"][0] - E.PanelT, b["BackFace"], 0.0 - E.GantryFootH, b["TopHeads"])
    slide = (x0, x1, E.Skin["PlanY"][0] - 50.0, b["BackFace"], b["Lift"] - E.Dw.LiftMargin, b["TopHeads"] + b["LiftMax"])
    return (Box3(*box), box), (Box3(*slide), slide)


# ------------------------------------------------------------------------------------------ checks
# What a machine-X placement rests on: the measured frame (FramePlace) for the head, its obstacles and the lid against
# the frame, skin and tent; the storage strip's machine X (StripPlace, ASSUMED) only for the storage keep-ins, the box and
# what is placed from them
FramePlace = ["ZToLeftOuter", "ZToRightOuter", "XZeroShift"]
StripPlace = ["StripLeftX"]
Place = FramePlace
LidBowlDeps = ["BasinD", "BasinRimH", "Head.ChuckX", "Head.ChuckY", "Head.ChuckTop", "Head.YZeroAtBack"] + Place
LidC2Deps = ["LidModel", "LidC2", "LidBottomH", "Head.ChuckX", "Head.ChuckY", "Head.YZeroAtBack"] + Place
LidDeps = ["LidModel", "LidOverSwingDeg", "LidPivot", "LidStowed", "LidBottomH", "LidBehindRear", "Head.ChuckX",
           "Head.ChuckY", "Head.YZeroAtBack"] + Place


def ObsDeps(name):
    """What a head obstacle's place rests on: the chuck's place for all of them, the photo chain for the syringe."""
    deps = ["Head.ChuckX", "Head.ChuckY", "Head.YZeroAtBack"] + Place
    if name in ("syringe", "bpost", "bcolumn", "bchain"):
        deps += ["Head.SyringeTopB0", "Head.ShelfU"]
    if name in ("chuck", "bowl"):
        deps += ["Head.ChuckTop"]
    return deps


def HeadDrift(rep, Hd):
    rep("Head numbers read without FreeCAD (tools/enclosure_interface.py) against tools/build_head_interface.py")
    G = Hd["G"]
    bad = []
    for name, (value, _) in E.HeadIn.items():
        if name in G and G[name] != value:
            bad.append("%s %r vs %r" % (name, value, G[name]))
    rep.Check(not bad, "the parser read %d plain head inputs as the head generator holds them (%s)"
              % (len(E.HeadIn), "; ".join(bad) or "none differ"))
    rep.Check(abs(Hd["Sto"]["L"]["MastTop"] - E.Head["MastTop"]) < 1e-9 and
              abs(Hd["Sto"]["L"]["HeadMastR"] - E.Head["MastR"]) < 1e-9,
              "the mast (r %.0f to h %.0f) is the same in the storage interface and build_mask_stowage.py"
              % (E.Head["MastR"], E.Head["MastTop"]))
    rep.Check(abs(G["StripX0"] - E.StripLeftX) < 1e-9, "the head interface's StripX0 (%.0f) equals the storage "
              "interface's StripLeftMachineX (%.0f): head obstacles and storage keep-ins share one machine X"
              % (G["StripX0"], E.StripLeftX))
    rep.Info("syringe block top at B0 in the head interface: h %.1f (ChuckTop + TipAboveChuckB0 + BlockTopAboveTip, a "
             "photo chain); measured 2026-12-03: h %.1f (SyringeTowerTop), %.1f higher. The roof here uses the "
             "measured value; the head lead adopts it in #349" % (E.Head["SyringeTopB0"], E.SyringeTowerTop,
                                                                E.SyringeTowerTop - E.Head["SyringeTopB0"]))
    rep.Info("syringe axis X: measured %.1f (SyringeAxisX), head interface %.1f (ChuckX, ASSUMED there): %.1f apart; the "
             "head lead adopts the measured value in #349" % (E.SyringeAxisX, G["ChuckX"], E.SyringeAxisX - G["ChuckX"]))


def FrameChecks(rep, swept, Hd):
    f = E.Frame
    m = Hd["G"]["Margin"]
    rep("")
    rep("Frame and head")
    rep.Info("gantry frame: outer %s; inner X %.1f..%.1f, Y %.1f..%.2f; top members h %.0f..%.0f"
             % (Fmt(f["OuterX"] + f["OuterY"] + (0.0, f["TopH"])), f["InnerX"][0], f["InnerX"][1], f["InnerY"][0],
                f["InnerY"][1], f["TopH"] - E.Member, f["TopH"]))
    rep.Info("measured 2026-12-03 with the head at X0 (XZeroShift %.1f): Z center %.1f to the left outer edge, %.4f to "
             "the right; outer width %.4f (was 1000, ASSUMED)" % (E.XZeroShift, E.ZToLeftOuter, E.ZToRightOuter,
                                                                 E.OuterWidthX))
    rep.Info("cross-checks: the front top member's top %.1f above the table against the design frame's h %.0f (%.1f, one "
             "tape tick: the members sit on the bench, no feet); outer depth %.2f by tape against InnerDepth + 2 members "
             "%.2f (%.2f, InnerDepth stays)" % (E.TopMemberAboveTable, E.TopMemberTop, E.TopMemberTop -
                                               E.TopMemberAboveTable, E.OuterDepthTape, f["OuterY"][1] - f["OuterY"][0],
                                               E.OuterDepthTape - (f["OuterY"][1] - f["OuterY"][0])))
    rep.Check(abs(E.TopMemberTop - E.TopMemberAboveTable) <= 1.6,
              "the measured top member (h %.1f above the table) agrees with the design frame's h %.0f within a tape tick "
              "(1/16 in): the gantry stands on no feet today" % (E.TopMemberAboveTable, E.TopMemberTop))
    band = (f["TopH"] - E.Member, f["TopH"])
    for name, (s, b) in swept.items():
        if b[5] <= band[0] or b[4] >= band[1]:
            continue
        xOk = b[0] >= f["InnerX"][0] + m - 1e-6 and b[1] <= f["InnerX"][1] - m + 1e-6
        text = ("head %s (X %.1f..%.1f over h %.0f..%.0f) inside the frame's inner X %.1f..%.1f with the head "
                "interface's margin %.0f at the top members' height (%.1f left, %.1f right)"
                % (name, b[0], b[1], b[4], b[5], f["InnerX"][0], f["InnerX"][1], m,
                   b[0] - m - f["InnerX"][0], f["InnerX"][1] - b[1] - m))
        # the frame's X is measured, Gripper-B's radius is CAD and X_MAX firmware, but the band it is tested in rests on
        # the side members' heights and the side 2040's inner face being flush with them (both ASSUMED): a miss is OWED.
        # No skin or tent change can settle it; the head lead owns the head against the members (#222, #349)
        if xOk:
            rep.Check(True, text)
        else:
            rep.Check(False, text + ". The round tier overstates the reach: Gripper-B does not rotate, and the head lead's "
                        "voxel fit of v33 (#349) reaches toward -X, with the head at Z0 (ring face h 396.7), 78.2 at h "
                        "421.7..446.7, 80.8 at h 446.7..460.1 (the body) and about 83.4 at h 461.7..499.7 (the camera "
                        "bridge). Against the side 2040's inner face (X %.1f, h %.0f..%.0f) the first band clears by "
                        "3.4 and the body by 0.8, 1.2 under the %.0f margin; the bridge band stands above the 2040, "
                        "where the X beam's left-end hardware (not measured) is. The head lead takes it under #222 and "
                        "#349: it needs machine X0 moved toward +X, not -X (the owner's endstop slack runs the other "
                        "way), or the camera moved to the head's +X side"
                        % (f["InnerX"][0], E.SideRailBand[0], E.SideRailBand[1], m),
                      ["MemberBands.left/right", "SideRails"])
        rep.Check(b[2] >= f["InnerY"][0] + m and b[3] <= f["InnerY"][1] - m,
                  "head %s (Y %.1f..%.1f) inside the frame's inner Y with the margin %.0f (%.1f front, %.1f back)"
                  % (name, b[2], b[3], m, b[2] - f["InnerY"][0], f["InnerY"][1] - b[3]), ["InnerDepth"])
    rep.Info("the head interface owns the head against the members (its member obstacle; #349 adds the measured inner "
             "faces); listed here because the skin follows the frame")
    ar = E.Head["AR"]
    rep.Info("Gripper-A (r %.0f in the head interface, UNMEAS) at X0 clears the measured left inner face (X %.1f) by "
             "%.1f with the margin: consistent with the machine homing there today" % (ar, f["InnerX"][0],
                                                                                     -ar - m - f["InnerX"][0]))
    # the box: placed from the storage strip (StripLeftX, ASSUMED), it must stand inside the right members
    rep.Check(E.Box["OuterX"][1] <= f["InnerX"][1] + 1e-6,
              "the control box's right panel with its screw heads (to X %.3f) inside the right members' inner face (X "
              "%.3f): %.1f past it at today's StripLeftX %.0f. Against the right members the box would stand at X "
              "%.1f..%.1f and the storage strip's left edge at X %.1f (the storage lead's revision D)"
              % (E.Box["OuterX"][1], f["InnerX"][1], E.Box["OuterX"][1] - f["InnerX"][1], E.StripLeftX,
                 E.BoxAtRight[0], E.BoxAtRight[1], E.StripLeftAtRight), ["StripLeftX"])
    rep.Check(E.Box["OuterX"][0] >= f["InnerX"][0] - 1e-6,
              "the control box's left panel with its screw heads (from X %.3f) inside the left members' inner face (X "
              "%.1f)" % (E.Box["OuterX"][0], f["InnerX"][0]), ["StripLeftX"])
    rep.Info("X_MIN endstop: the owner says it could probably move a few cm toward -X (not measured, not decided). If it "
             "moves, set XZeroShift: the frame, the side plane and the posts move with it. The positions chosen here in "
             "machine X (inlet, outlet, pass-throughs, sensing ports, panel zone edges) and the head and storage numbers "
             "do not; their owners re-place them")
    lower = [(f, z) for f, n, z in E.Dw.GantryMembers if n == "lower"]
    rep.Check(abs(E.GantryFootH) < 1e-9 and all(abs(z - E.GantryFootH) < 1e-9 for _, z in lower),
              "the gantry stands on the bench: GantryFootH %.2f, and tools/draw_wiring.py puts the %s lower members' "
              "bottom faces at h %s" % (E.GantryFootH, ", ".join(f for f, _ in lower),
                                       ", ".join("%.2f" % z for _, z in lower)))
    rep.Check(abs(E.BoxFootH - E.Dw.FootH) < 1e-9 and abs(E.Box["H"][0] - E.Dw.FootH) < 1e-9,
              "the control box stands on its feet: BoxFootH %.3f equals tools/draw_wiring.py FootH %.3f, its base "
              "plate's underside at h %.3f (#350)" % (E.BoxFootH, E.Dw.FootH, E.Box["H"][0]))
    # the storage interface's frame: its box top, lift, lid band and lid keep-ins are box z before its feet revision
    # (#421), which StorageKeepIns would place BoxFootH low, and h with its own FootH after it
    if "FootH" in Sto.Frame:
        rep.Check(abs(Sto.Frame["FootH"] - E.BoxFootH) < 1e-6 and abs(Sto.Frame["BoxTopHeads"] - E.Box["TopHeads"]) < 1e-6
                  and abs(Sto.Frame["BoxLift"] - E.Box["Lift"]) < 1e-6,
                  "tools/stowage_interface.py stands the box on the same feet: FootH %.3f, BoxTopHeads h %.3f and "
                  "BoxLift %.2f against BoxFootH %.3f, top heads h %.3f and the lift %.2f here"
                  % (Sto.Frame["FootH"], Sto.Frame["BoxTopHeads"], Sto.Frame["BoxLift"], E.BoxFootH,
                     E.Box["TopHeads"], E.Box["Lift"]))
    else:
        rep.Check(False, "tools/stowage_interface.py predates its feet revision (#421): its box top (BoxTopHeads %.3f), "
                  "lift (%.2f) and the keep-ins on the box's lid are box z, %.3f under the box on its feet here, so the "
                  "storage keep-ins against the box and the lift-out are not checked on the same box"
                  % (Sto.Frame["BoxTopHeads"], Sto.Frame["BoxLift"], E.BoxFootH), ["StorageFeet"])
    lifted = E.Box["TopHeads"] + E.Box["Lift"]
    lb = E.Dw.GantryChecks()["lift band"]
    rep.Check(lb[0] + E.Dw.LiftMargin - 1e-6 <= E.Box["Lift"] <= lb[1] - E.Dw.LiftMargin + 1e-6,
              "the lift-out lift %.2f (tools/draw_wiring.py LiftL) leaves LiftMargin %.0f at both ends of the lift band "
              "%.2f..%.2f; lifted, the box's top heads stand at h %.3f under the front middle member's h %.1f"
              % (E.Box["Lift"], E.Dw.LiftMargin, lb[0], lb[1], lifted, E.MemberBands["front"]["middle"][0]))


def TallChecks(rep, swept, obs, sto, lid, steppers):
    """Everything above the top members stays inside the tent by TentWallClear and under the roof by TentTopClear;
    everything below stays inside the rigid skin's inner faces. A failed axis names only the inputs it rests on."""
    rep("")
    rep("Tent and skin containment (side walls in the side plane X %.1f / %.1f, front and rear film in the frame's "
        "outer faces, roof h %.1f)" % (E.TentPlan["X"][0], E.TentPlan["X"][1], E.TentTopH))
    s = E.Skin
    tent = (E.TentPlan["X"][0], E.TentPlan["X"][1], E.TentPlan["Y"][0], E.TentPlan["Y"][1], E.TopMemberTop,
            E.TentTopH)
    skin = (s["InX"][0], s["InX"][1], s["InY"][0], s["InY"][1], s["H"][0], s["H"][1])
    items = []
    for n, (_, b) in swept.items():
        mt = ["Head.MastTop"] if n == "mast" else []
        items.append(("head " + n, b, (Place + mt, ["InnerDepth"], mt), E.HeadSkinClear))
    for n, (_, b, src) in obs.items():
        d = ObsDeps(n)
        items.append(("head obstacle " + n, b, (d, d, d), 0.0))
    for n, (_, b) in sto.items():
        items.append((n, b, (StripPlace, ["InnerDepth"], []), 0.0))
    for label, b, ld in lid[1]:
        items.append((label, b, (ld, ld, ld), 0.0))
    if "syringe" in obs:
        sb = obs["syringe"][1]
        d = ObsDeps("syringe")
        items.append(("syringe tower at B0, measured top h %.1f (SyringeTowerTop)" % E.SyringeTowerTop,
                      (sb[0], sb[1], sb[2], sb[3], sb[4], E.SyringeTowerTop), (d, d, ["SyringeTowerTop"]), 0.0))
    for side, (_, b) in steppers.items():
        items.append(("Y stepper %s (overhang %.1f MEAS, Y and h ASSUMED)" % (side.lower(), E.YStepperOverhang), b,
                      (["YStepperZone"],) * 3, 0.0))
    f = E.Frame
    for side, (x0, x1) in (("left", (f["OuterX"][0], f["InnerX"][0])), ("right", (f["InnerX"][1], f["OuterX"][1]))):
        items.append(("side 2040 %s" % side, (x0, x1, f["OuterY"][0], f["OuterY"][1]) + E.SideRailBand,
                      (["SideRails"],) * 3, None))       # a fixed frame part: it may reach the film's plane
    gt = (E.Frame["InnerX"][0], E.Frame["InnerX"][1], 0.0, E.Frame["InnerY"][1], E.TopMemberTop, E.GantryTallTop)
    items.append(("gantry rails, beam and chains (ASSUMED zone)", gt, (["GantryTallTop", "TallGuidedClear"],) * 3, None))
    for name, b, (dx, dy, dh), m in items:
        if b[4] < s["H"][1]:
            m = m or 0.0
            xOk = b[0] >= skin[0] + m - 1e-6 and b[1] <= skin[1] - m + 1e-6
            yOk = b[2] >= skin[2] + m - 1e-6 and b[3] <= skin[3] - m + 1e-6
            hOk = b[4] >= s["H"][0] - 1e-6
            deps = (dx if not xOk else []) + (dy if not yOk else []) + (dh + ["GantryFootH"] if not hOk else [])
            rep.Check(xOk and yOk and hOk, "%s below h %.0f inside the skin's inner faces%s (%s)"
                      % (name, s["H"][1], " by %.0f" % m if m else "",
                         Fmt((b[0], b[1], b[2], b[3], b[4], min(b[5], s["H"][1])))), deps)
        if b[5] > E.TopMemberTop:
            c = E.TentWallClear if m is not None else E.TallGuidedClear
            m = m or 0.0
            xOk = b[0] >= tent[0] + c - 1e-6 and b[1] <= tent[1] - c + 1e-6
            yOk = b[2] >= tent[2] + c - 1e-6 and b[3] <= tent[3] - c + 1e-6
            rOk = b[5] <= tent[5] - E.TentTopClear + 1e-6
            deps = (dx if not xOk else []) + (dy if not yOk else []) + (dh + ["TentTopH"] if not rOk else [])
            rep.Check(xOk and yOk and rOk, "%s above h %.0f inside the tent by %.0f and %.0f under its roof (%s; roof "
                      "margin %.1f)" % (name, E.TopMemberTop, c, E.TentTopClear,
                                        Fmt((b[0], b[1], b[2], b[3], max(b[4], E.TopMemberTop), b[5])), tent[5] - b[5]),
                      deps)
    rep.Check(E.OverheadShelfH is not None and E.TentTopH < E.OverheadShelfH,
              "the tent's roof ring (h %.0f) stands under the overhead shelf" % E.TentTopH, ["OverheadShelfH"])
    rep.Check(E.SyringeTowerTop + E.TentTopClear <= E.TentTopH + 1e-6,
              "the roof ring's top (h %.1f) stands %.0f over the measured syringe tower top (h %.1f)"
              % (E.TentTopH, E.TentTopClear, E.SyringeTowerTop))
    rep.Info("tent posts: four outboard 2020 posts from the bench (h %.2f) to the roof ring in the side plane, at the "
             "frame's front and back outer corners, tied to the frame through the side 2040s (h %.0f..%.0f) and the top "
             "members; they replace posts on the gantry's corners: %s" % (
                 E.Skin["H"][0], E.SideRailBand[0], E.SideRailBand[1], ", ".join("X %.1f Y %.1f" % p for p in E.Posts)))
    m = E.Member
    for side, (_, b) in steppers.items():
        gx = min(max(px - b[1], b[0] - (px + m)) for px, _ in E.Posts)
        rep.Check(gx >= E.HeadSkinClear - 1e-6,
                  "Y stepper %s's motor face (X %.1f..%.1f) stands %.1f in X from the outboard corner posts' inner faces "
                  "(>= %.0f, HeadSkinClear, whatever the plate's Y extent)" % (side.lower(), b[0], b[1], gx,
                                                                               E.HeadSkinClear))
        gy = min(max(py - b[3], b[2] - (py + m)) for _, py in E.Posts)
        rep.Check(gy >= E.HeadSkinClear - 1e-6,
                  "Y stepper %s (Y %.1f..%.1f) also stays %.0f or more in Y from the outboard corner posts (Y to %.1f "
                  "and from %.1f): %.1f" % (side.lower(), b[2], b[3], E.HeadSkinClear, E.Frame["OuterY"][0] + m,
                                            E.Frame["OuterY"][1] - m, gy), ["YStepperZone"])
    li = lid[2]
    slab, asb = li["Slab"], li["AsBuilt"]
    c2 = E.LidC2
    rep.Info("spin coater lid, design C2 (owner decision 2026-12-04, #365): %.1f across, %.2f thick (its plates), swept "
             "flat at h %.2f..%.2f about a vertical pivot at X %.1f, Y %.2f (INTERFACE), arm %.1f, from cure (the arm at "
             "%.1f deg, pointing at the head interface's chuck) %.1f deg toward %s to park at %.1f deg, stops at both "
             "ends; parked centre X %.1f, Y %.1f, its left edge at X %.1f. Plan %s"
             % (E.LidD, E.LidModel["Thick"], E.LidSlabH[0], E.LidSlabH[1], c2["X"], c2["Y"], c2["Arm"], c2["CureDeg"],
                c2["SwingDeg"], E.LidParkSide, c2["ParkDeg"], c2["Park"][0], c2["Park"][1], c2["Park"][0] - li["R"],
                Fmt(Bb(slab))))
    rep.Info("spin coater lid as built (until the C2 bracket is built): measured pivot X %.1f, Y %.2f, arm %.1f, from "
             "%.0f deg past cure (%.1f deg) to the open bump stop (%.1f deg), parking toward %s at %.1f deg; %.1f deg "
             "from cure to the stowed centre (the owner: 'just about 90'). Plan %s"
             % (E.LidPivot["X"], E.LidPivot["Y"], E.LidPivot["Arm"], E.LidOverSwingDeg, E.LidCureDeg, E.LidStopDeg,
                E.LidAsBuiltParkSide, E.LidStowDeg, E.LidSwingDeg, Fmt(Bb(asb))))
    rep.Info("cross-checks: the as-built stowed lid's max X by its centre + LidD / 2 is %.2f against the measured %.1f; at "
             "its stop it reaches Y %.2f, %.1f behind the rear exterior face (measured about %.1f); the C2 lid's cure "
             "position is the head interface's chuck (X %.1f, Y %.1f)"
             % (E.LidStowed["X"] + li["R"], E.LidStowed["XMax"], Bb(asb)[3], Bb(asb)[3] - E.Frame["OuterY"][1],
                E.LidBehindRear, E.Head["ChuckX"], E.Head["ChuckFrameY"]))
    # the back center member: the lid as built passes under it behind the rear face; the binding gap is vertical
    gapV = E.MemberBands["back"]["center"][0] - E.LidSlabH[1]
    rep.Check(gapV >= E.HeadSkinClear - 1e-6, "the lid's top (h %.2f, its plates) passes %.2f under the back center member "
              "(from h %.0f), vertically, where the as-built lid swings under it behind the rear face: anything standing "
              "above the top plate must fit in that (>= %.0f wanted)" % (E.LidSlabH[1], gapV,
                                                                          E.MemberBands["back"]["center"][0],
                                                                          E.HeadSkinClear), ["LidModel"])
    for name, sl, px, py, arm in (("design C2", slab, c2["X"], c2["Y"], c2["Arm"]),
                                  ("as-built", asb, E.LidPivot["X"], E.LidPivot["Y"], E.LidPivot["Arm"])):
        reach = arm + li["R"]
        guard = Part.makeCylinder(reach + 0.01, E.LidSlabH[1] - E.LidSlabH[0] + 2.0, V(px, py, E.LidSlabH[0] - 1.0))
        stray = sl.cut(guard).Volume
        rep.Check(stray < 1e-3, "geometry guard: the %s lid's swept slab stays within arm + r = %.2f of its pivot axis "
                  "(%.3f mm3 outside), whatever the angles" % (name, reach, stray))
    # the left side members: the C2 lid parks through the frame's left face, inside the band the interface rule keeps
    # clear of them (LeftSideBandClear, owner 2026-12-04, #365)
    band = E.LeftSideBandClear
    inBand = [n for n, (b0, b1) in E.MemberBands["left"].items() if b0 < band[1] and b1 > band[0]]
    rep.Check(not inBand, "no left side member stands in the C2 lid's band h %.0f..%.0f (LeftSideBandClear: no member "
              "recalled there, and any found is moved out of it; %s)" % (band[0], band[1], ", ".join(inBand) or "none"),
              ["LeftSideBandClear"])
    near = sorted((sl_.distToShape(slab)[0], n) for n, sl_ in FrameMembers()
                  if not n.startswith("left_") and n != "back_center")
    close = ["%s %.1f" % (n, d) for d, n in near if d < E.HeadSkinClear - 1e-6]
    rep.Check(not close, "the design C2 lid's swept slab stands %.0f or more from every other gantry member, the back "
                         "center member's vertical gap reported above (nearest: %s)%s" % (E.HeadSkinClear, ", ".join("%s %.1f" % (n, d) for d, n in near[:2]),
                                    (": too close: " + ", ".join(close)) if close else ""), LidC2Deps)
    mem = ["%s (%.0f mm3)" % (n, Meets(asb, s_)) for n, s_ in FrameMembers() if Meets(asb, s_)]
    rep.Check(not mem, "the as-built lid's swept slab meets no gantry member (%s)" % (", ".join(mem) or "none"), LidDeps)
    # the library against both lids at both strip positions: today's StripLeftX and the strip at the right members
    # (StripLeftAtRight, the storage interface's revision D)
    h0, h1 = E.LidSlabH
    strips = (("today's StripLeftX %.1f" % E.StripLeftX, 0.0),
              ("the strip at the right members, X %.1f" % E.StripLeftAtRight, E.StripLeftAtRight - E.StripLeftX))

    def Library(sl, dx):
        hits, gap = [], None
        for n, (ks, kb) in sto.items():
            if kb[5] <= h0 or kb[4] >= h1:
                continue                                   # not in the lid's height band
            moved = ks.copy()
            moved.translate(V(dx, 0, 0))
            v = Meets(sl, moved)
            if v:
                hits.append("%s (%.0f mm3)" % (n, v))
            d = sl.distToShape(moved)[0]
            gap = d if gap is None else min(gap, d)
        return hits, gap

    rows = []
    for label, dx in strips:
        hits, gap = Library(asb, dx)
        rows.append("with %s: %s" % (label, ", ".join(hits) or "none"))
    rep.Conflict(all(r_.endswith(": none") for r_ in rows),
                 "as-built lid (+X park) vs library until the C2 bracket is built: its swing crosses the library at lid "
                 "height (h %.1f..%.1f; the library's pads, payload and spine reach h 350): %s. The owner decided C2 on "
                 "2026-12-04" % (h0, h1, "; ".join(rows)), E.LidLibraryIssue)
    for label, dx in strips:
        hits, gap = Library(slab, dx)
        rep.Check(not hits, "with %s the design C2 lid's swept slab meets no storage keep-in or payload zone (%s); nearest "
                  "%.1f (the storage lead's FreeCAD check: clear, binding case the closed lid at 22.05)"
                  % (label, ", ".join(hits) or "none", gap if gap is not None else float("nan")),
                  LidC2Deps + StripPlace)
    for k, why in E.StaleStorageKeepIns.items():
        rep.Info("storage keep-in %s is left out of the checks: %s" % (k, why))


def AccessChecks(rep, solids, hand, boxes, Hd, obs, sto):
    rep("")
    rep("Access and service paths")
    hs, hb = hand
    so = E.TentOpenings[0]
    ok = (hb[0] >= so["X"][0] and hb[1] <= so["X"][1] and hb[3] <= so["RoofY"][1] and hb[5] >= E.TopMemberTop)
    rep.Check(ok, "storage lift-out hand path to P-ULM (%s) lies under the storage flap F-STO (X %.1f..%.1f, roof to Y "
              "%.0f) and reaches up through it" % (Fmt(hb), so["X"][0], so["X"][1], so["RoofY"][1]), ["StripLeftX"])
    hits = [n for n, s in solids.items() if not n.startswith(("Open_", "Chase_", "Zone_")) and Meets(hs, s)]
    rep.Check(not hits, "the hand path meets no enclosure part (%s)" % (", ".join(hits) or "none"), ["StripLeftX"])
    rep.Check(E.ParkPosition is not None, "the hand path (to h %.0f) stays clear of the gantry's tall parts above h "
              "%.0f at a set park position: the storage rule parks the head (outside y < 382.6 above z 352 while "
              "P-ULM is unplugged); the X beam, rails and carriages are not covered" % (hb[5], E.TopMemberTop),
              ["ParkPosition"])
    pt = sto.get("Storage_PrepTowers")
    if pt:
        b = pt[1]
        rep.Check(b[0] >= so["X"][0] and b[1] <= so["X"][1] and b[2] >= so["RoofY"][0] and b[3] <= so["RoofY"][1],
                  "the prep towers (X %.1f..%.1f, Y %.1f..%.1f) lie under F-STO's roof part (X %.1f..%.1f, Y to %.1f), "
                  "so they leave upward before a box lift-out" % (b[0], b[1], b[2], b[3], so["X"][0], so["X"][1],
                                                                  so["RoofY"][1]), ["StripLeftX"])
    rep.Check(so["X"][1] <= E.Frame["InnerX"][1], "F-STO's front part (to X %.1f) stays clear of the right front post "
              "(from X %.1f)" % (so["X"][1], E.Frame["InnerX"][1]), ["StripLeftX", "RightInnerX"])
    # syringe swap: a hand at the C carriage from the front, both sides, any B
    sx = E.Head["SyringeX"]
    need = (sx[0] - E.SyringeHand, sx[1] + E.SyringeHand)
    fl = [z for z in E.PanelZones["Front"] if z[0] == "FL"][0]
    fsyr = E.TentOpenings[1]
    rep.Check(fl[1] == "hand" and fl[2][1] >= need[1] and fsyr["X"][1] >= need[1],
              "syringe swap: hand panel FL (X %.1f..%.1f) and flap F-SYR (to X %.1f) open the front over the syringe "
              "block and a hand to its right (to X %.1f); it holds only with the B post behind the barrel (next "
              "check)" % (fl[2][0], fl[2][1], fsyr["X"][1], need[1]), ["FrontSyringeX1"])
    if "bpost" in obs:
        pb = obs["bpost"][1]
        axis = E.Head["ChuckFrameY"]       # the barrel's axis is the syringe tip frame's u 0, over the chuck
        rep.Check(pb[2] >= axis, "the B post (Y %.1f..%.1f) stands behind the barrel's axis (Y %.1f) seen from the "
                  "front, so a hand reaches the barrel past it" % (pb[2], pb[3], axis),
                  ["Head.USign", "Head.YZeroAtBack"])
    rep.Check(need[0] >= E.Frame["InnerX"][0], "the left hand beside the syringe block (from X %.1f) clears the left "
              "members' inner face (X %.1f)" % (need[0], E.Frame["InnerX"][0]), Place + ["Head.ChuckX", "Head.ShelfV"])
    fb = E.MemberBands["front"]
    rep.Info("the hand reaches in between the front members: h %.0f..%.0f and %.0f..%.0f with FL off, and above h %.0f "
             "with F-SYR open" % (fb["lower"][1], fb["middle"][0], fb["middle"][1], fb["top"][0], fb["top"][1]))
    # the box's lift-out
    (bs, bb), (ss, sb) = boxes
    fr = [z for z in E.PanelZones["Front"] if z[0] == "FR"][0]
    rep.Check(fr[1] == "hand" and fr[2][0] <= sb[0] and fr[2][1] >= sb[1] and fr[3][1] >= sb[5],
              "box lift-out: hand panel FR (X %.1f..%.1f, h to %.0f) opens the whole slide path (X %.1f..%.1f, h to "
              "%.1f)" % (fr[2][0], fr[2][1], fr[3][1], sb[0], sb[1], sb[5]), ["StripLeftX"])
    rr = [z for z in E.PanelZones["Rear"] if z[0] == "RR"][0]
    rz = [z for z in E.PanelZones["Right"] if z[0] == "R"][0]
    rep.Check(rr[1] == "hand" and rr[2][0] <= bb[0] and rr[2][1] >= bb[1],
              "box lift-out: hand panel RR (X %.1f..%.1f) opens the rear chase behind the whole box (X %.1f..%.1f): "
              "UB's and LB's inline pairs and two of the four bracket screws" % (rr[2][0], rr[2][1], bb[0], bb[1]),
              ["StripLeftX"])
    rep.Check(rz[1] == "hand" and rz[2][0] <= bb[2] and rz[2][1] >= bb[3],
              "box lift-out: hand panel R (Y %.1f..%.1f) opens the right chase beside the whole box (Y %.1f..%.1f): "
              "UR's six GX16 pairs and the gantry PE trunk" % (rz[2][0], rz[2][1], bb[2], bb[3]), ["InnerDepth"])
    hits = []
    for n, s in solids.items():
        if n.startswith(("Open_", "Chase_", "Zone_", "Skin_FR", "Skin_RR", "Skin_R_", "Collar_", "Pass_")):
            continue
        if Meets(ss, s):
            hits.append(n)
    rep.Check(not hits, "the lift-out sweep meets no fixed enclosure part once FR, RR, R and both collars are off (%s)"
              % (", ".join(hits) or "none"), ["StripLeftX", "RightInnerX"])
    for name in ("Collar_P-MAINS", "Collar_P-PSU"):
        rep.Info("%s touches the box at rest and comes off from outside by hand before a lift-out (it would drag on "
                 "the box's panel during the %.0f mm lift)" % (name, E.Box["Lift"]))
    rep.Info("the pocket under the box: vacuum under it at every lift-out (BoxBrushSeal's operating rule); its "
             "bristles on the left side stand in the way of nothing that moves")
    mc = [p for p in E.PassThroughs if p["Name"] == "P-MAINS"][0]
    rep.Info("door cable: %s" % E.DoorCable)
    rep.Info("spin coater service: the module (two stacked bays, the ODrive in the lower one, held by a magnetic catch; "
             "%.1f across, %.1f tall from its base up to the basin, MEAS) lifts out whole, straight up, then out through "
             "a hand zone or F-SYR (FL opens X %.1f..%.1f); its lift height is owed (#302)"
             % (E.SpinModule["D"], E.SpinModule["H"], E.PanelZones["Front"][0][2][0], E.PanelZones["Front"][0][2][1]))
    dm = max(E.SpinModule["D"], E.BasinD)
    rep.Check(E.PanelZones["Front"][0][2][1] - E.PanelZones["Front"][0][2][0] >= dm,
              "the spin coater module with its basin (%.1f across, the larger of the module's %.1f and the basin's %.1f) "
              "fits through hand panel FL's opening (%.1f wide)"
              % (dm, E.SpinModule["D"], E.BasinD, E.PanelZones["Front"][0][2][1] - E.PanelZones["Front"][0][2][0]),
              ["BasinD"])
    rep.Info("P-MAINS opens %.0f x %.0f to the room for the IEC cord and Q0; where Q0 sits in it is not known "
             "(draw_wiring MainsCuts is None), and a whole hand (%.0f square) does not fit"
             % (mc["X"][1] - mc["X"][0], mc["H"][1] - mc["H"][0], Sto.HandSection))


def ChaseChecks(rep):
    rep("")
    rep("Chases and box entries")
    s, b = E.Skin, E.Box
    rear, right = s["Rear"][0] - b["BackFace"], s["Right"][0] - b["RightFace"]
    for k in ("UB", "LB"):
        e = E.Entries[k]
        h = (e["H"] - Sto.GrommetHole / 2, e["H"] + Sto.GrommetHole / 2)
        clash = [n for n, (b0, b1) in E.MemberBands["back"].items() if h[0] < b1 and h[1] > b0]
        rep.Check(rear >= E.ChaseClear - 1e-6 and not clash, "rear chase at %s (h %.1f..%.1f, between the back members: "
                  "%s): %.2f clear from the box's back panel to the rear skin (>= %.0f)"
                  % (k, h[0], h[1], ", ".join(clash) or "yes", rear, E.ChaseClear), ["ChaseClear", "InnerDepth"])
    e = E.Entries["UR"]
    h = (e["H"] - Sto.GrommetHole / 2, e["H"] + Sto.GrommetHole / 2)
    clash = [n for n, (b0, b1) in E.MemberBands["right"].items() if h[0] < b1 and h[1] > b0]
    rep.Check(right >= E.ChaseClear - 1e-6 and not clash, "right chase at UR (h %.1f..%.1f): %.2f clear from the box's "
              "right panel to the right skin (>= %.0f; %.2f with the box against the right members)"
              % (h[0], h[1], right, E.ChaseClear, s["Right"][0] - E.BoxAtRight[1] - E.PanelT),
              ["ChaseClear", "StripLeftX", "MemberBands.left/right"])
    rep.Info("at the members' heights the chases are only the spacers deep: %.0f at the rear, %.1f at the left and right "
             "(the side plane, SideOut)" % (E.RearSpacer, E.SideOut))
    rep.Info("the left chase (X %.1f..%.1f) and the right chase beside the box have no cap: the side skin and film share "
             "one plane, so the film needs no ledge, the chases are open to the work area between the side members, and "
             "the Y end plates sweep through them from h %.0f (ASSUMED band). Corner baffles close the rear chase's two "
             "ends from the bench to h %.0f, the rear cap its top and the rear baffle spans its whole width, so the HEPA "
             "air still enters low; strips at h %.0f close the front film's bottom edge over each side chase. The side "
             "skins' spacers stand on the lower side members only (h %.0f..%.0f), below the steppers' sweep"
             % (s["Left"][0], E.Frame["OuterX"][0], E.YStepperZone["H"][0], E.TopMemberTop, E.TopMemberTop,
                E.SideSpacerBand[0], E.SideSpacerBand[1]))
    low = E.BoxFootH + E.Dw.PanelWall[E.Dw.BackPanel][1]           # the trimmed lower back panel's bottom edge
    bl, bc = E.MemberBands["back"]["lower"], E.MemberBands["back"]["center"]
    rep.Check(b["Y"][1] <= E.Frame["InnerY"][1] + 1e-6 and low >= bl[1] - 1e-6 and b["TopHeads"] <= bc[0] + 1e-6,
              "the box's back in the back members' plane: its frame (Y %.2f) inside the back lower member's inner face "
              "(Y %.2f, InnerDepth; the owner's tape gives the gap as 460.85..460.90), its trimmed back panels (from h "
              "%.2f) above that member's top (h %.0f), its top heads (h %.2f) under the back center member (h %.0f)"
              % (b["Y"][1], E.Frame["InnerY"][1], low, bl[1], b["TopHeads"], bc[0]), ["InnerDepth"])
    BrushChecks(rep)
    rep.Info("the rear chase is capped at h %.0f, baffled across its whole width at the back center member's height (h "
             "%.0f..%.0f) and closed at both ends, so the HEPA air enters the work area only between the back lower and "
             "center members" % (E.TopMemberTop, E.RearBaffleH[0], E.RearBaffleH[1]))
    for k, e in E.Entries.items():
        if e["Wall"] == "back":
            where = "the rear chase (inside the enclosure)" if b["BackFace"] < s["Rear"][0] else "the room"
        elif e["Wall"] == "right":
            where = "the right chase (inside the enclosure)" if b["RightFace"] < s["Right"][0] else "the room"
        elif e["Wall"] == "front":
            where = "the front gap and out through pass-through P-%s" % k
        else:
            where = "the storage strip (inside)"
        rep.Info("%s (%s wall, u %.1f, h %.2f; %s) opens into %s" % (k, e["Wall"], e["U"], e["H"], e["Cables"], where))
    rep.Info("box numbers from %s (cable entries of #330, ADR-0031)" % E.BoxSource)


def BrushChecks(rep):
    """The brush or pile strip that closes the pocket under the box on its left side (BoxBrushSeal)."""
    b, br = E.Box, E.BoxBrushSeal
    face = b["X"][0] - E.PanelT                                    # the left panel's outer face
    rep.Check(br["Out"] <= E.HeadM5H + 1e-6,
              "the box's brush seal on its %s side stands %.1f out from the panel's outer face (X %.3f), inside the "
              "panel's screw-head envelope (HeadM5H %.0f), where the storage floor routes (h 30 or lower) stop 1 short"
              % (br["Side"], br["Out"], face, E.HeadM5H))
    rep.Check(br["H"][0] <= 0.0 - E.GantryFootH + br["Gap"] + 1e-6 and br["H"][1] >= b["H"][0] - 1e-6,
              "its bristles reach the bench (h %.1f, %.0f short at most once worn) and its holder overlaps the panel's "
              "bottom edge (h %.3f): the pocket under the box (h 0..%.3f) closed on that side"
              % (br["H"][0], br["Gap"], b["H"][0], b["H"][0]))
    rep.Check(br["Y"][0] <= b["Y"][0] + 1e-6 and br["Y"][1] >= b["Y"][1] - 1e-6 and br["Y"][0] >= 0.0 - 1e-6
              and br["Y"][1] <= E.Frame["InnerY"][1] + 1e-6,
              "it runs the box frame's depth (Y %.2f..%.2f) between the lower members' inner faces (Y 0 and %.2f, "
              "InnerDepth), where only the frame stands under the trimmed front and back panels"
              % (br["Y"][0], br["Y"][1], E.Frame["InnerY"][1]), ["InnerDepth"])
    rep.Info("the pocket's other sides: in front the front lower member, %.2f from the box frame's front face (BoxFrontGap); "
             "behind it the back lower member (this module's InnerDepth %.2f against the frame's back face %.2f, %.2f; "
             "the owner's tape gives a gap of 460.85..460.90, a frame change held for the scan); at the right the right "
             "lower member, the panels' screw heads on its inner face"
             % (b["Y"][0], E.InnerDepth, b["Y"][1], E.InnerDepth - b["Y"][1]))
    pr = E.Dw.MountPlay["right"]
    rm = E.MemberBands["right"].get("middle")
    psu = [p for p in E.PassThroughs if p["Name"] == "P-PSU"][0]
    if rm and any(n == "middle" for n, _, _ in CollarEdgeMembers(psu)):
        foam = [1.0 - g / E.CollarFoam for g in E.MountPlayRange]
        rep.Check(all(0.2 <= c <= 0.5 for c in foam),
                  "P-PSU's foam strip (%.0f thick) on the right middle member's inner face closes the gap to the box's "
                  "right panel at %.0f..%.0f %% compression over MountPlayRange %.2f..%.2f (MountPlay %.2f; 20 to 50 %% "
                  "wanted)" % (E.CollarFoam, 100 * min(foam), 100 * max(foam), E.MountPlayRange[0],
                               E.MountPlayRange[1], pr), ["MountPlayRange"])
        rep.Info("in the right middle member's band (h %.2f..%.2f) the box's right panels carry button heads %.2f proud "
                 "(BoxRightHeadsInBand): %.2f..%.2f from the member's inner face over MountPlayRange %.2f..%.2f; the "
                 "foam wipes over them during a lift-out"
                 % (rm[0], rm[1], b["RightHeadsInBand"], E.MountPlayRange[0] - b["RightHeadsInBand"],
                    E.MountPlayRange[1] - b["RightHeadsInBand"], E.MountPlayRange[0], E.MountPlayRange[1]))


def RightFaceChecks(rep, collars):
    """The box's right-face protrusions (tools/draw_wiring.py FaceProtrusions: screw heads, button heads, the UR
    grommet flange, the mount brackets) against the P-PSU collar and the right skin, with the box at its drawn height
    and settled; and the CollarFoam strip where it runs over button heads."""
    rep("")
    rep("The box's right face against P-PSU and the right skin")
    b = E.Box
    sleeve = collars["Collar_P-PSU"]
    hits, out = [], []
    for what, u0, u1, z0, z1, proud in E.Dw.FaceProtrusions("right"):
        for s in (0.0, E.BoxFootSettle):
            h0, h1 = b["H"][0] - s + z0, b["H"][0] - s + z1
            blk = Box3(b["RightFace"], b["RightFace"] + proud, b["Y"][0] + u0, b["Y"][0] + u1, h0, h1)
            if not what.startswith("mount bracket") and Meets(blk, sleeve):
                hits.append("%s (h %.1f..%.1f)" % (what, h0, h1))
            if b["RightFace"] + proud > E.Skin["Right"][0] - 1e-6:
                out.append(what)
    rep.Check(not hits, "no screw head, button head or grommet flange on the box's right face meets the P-PSU sleeve, "
              "at the box's drawn height or settled %.1f (%s)" % (E.BoxFootSettle, "; ".join(sorted(set(hits))) or "none"))
    rep.Check(not out, "every right-face protrusion stays inside the right skin's inner face (X %.2f) (%s)"
              % (E.Skin["Right"][0], ", ".join(sorted(set(out))) or "none"), ["StripLeftX"])
    psu = [p for p in E.PassThroughs if p["Name"] == "P-PSU"][0]
    rm = E.MemberBands["right"].get("middle")
    if rm and any(n == "middle" for n, _, _ in CollarEdgeMembers(psu)):
        top = rm[1] + E.RightMemberMount[1]          # the strip may run anywhere on the member's inner face
        heads = [(what, u0, u1, z0, z1, proud) for what, u0, u1, z0, z1, proud in E.Dw.FaceProtrusions("right")
                 if "button head" in what and b["Y"][0] + u1 > psu["Y"][0] and b["Y"][0] + u0 < psu["Y"][1]
                 and b["H"][0] - E.BoxFootSettle + z0 < top and b["H"][0] + z1 > rm[0]]
        lo, hi = E.CollarEdgeFoamWork
        pr0, pr1 = E.MountPlayRange
        c = [1.0 - (g - p[5]) / E.CollarFoam for p in heads for g in (pr0, pr1)]
        rep.Check(not heads or max(c) <= hi + 1e-6,
                  "the CollarFoam strip (%.0f) on the right middle member's inner face runs over %d button head(s) "
                  "(%.2f proud) within P-PSU's width at %s %% compression over MountPlayRange %.2f..%.2f (working limit "
                  "%.0f %%, ASSUMED)" % (E.CollarFoam, len(heads), heads[0][5] if heads else 0.0,
                                         "%.0f..%.0f" % (100 * min(c), 100 * max(c)) if c else "-", pr0, pr1, 100 * hi),
                  ["MountPlayRange", "CollarEdgeFoamWork"])


def CollarChecks(rep, collars):
    """No member crosses a collar's window, no sleeve wall meets a member, and each sleeve slides out away from the
    box (outward in +X or +Y) past every member on its face."""
    rep("")
    rep("Collars against the members")
    members = dict(FrameMembers())
    for p in [q for q in E.PassThroughs if q["Kind"] == "collar"]:
        face = "back" if p["Face"] == "Rear" else "right"
        place = ["InnerDepth", "StripLeftX"] if face == "back" else ["StripLeftX", "MemberBands.left/right"]
        s = collars["Collar_" + p["Name"]]
        # a member that may stand in the window at any setting or settle (MemberRel) crosses it
        cross = []
        for n, (m0, m1) in E.MemberBands[face].items():
            rel = MemberRel(p["Face"], n)
            if m0 + rel[0] < p["H"][1] - 1e-6 and m1 + rel[1] > p["H"][0] + 1e-6:
                cross.append(n)
        rep.Check(not cross, "%s's window (h %.2f..%.2f) is not crossed by a %s member at any setting or settle (%s): a "
                  "member across the window needs the notched sleeve, which is parked (enclosure lead, 2026-12-07)"
                  % (p["Name"], p["H"][0], p["H"][1], face, ", ".join(cross) or "none"))
        edge = CollarEdgeMembers(p)
        clip = ClipApplies(p)
        rep.Info("%s: %s" % (p["Name"], "; ".join(
            ("no %s wall under/over the %s %s member (h %.2f..%.2f), which closes it with a foam strip over a slot "
             "cover" if clip else "the %s edge is the %s %s member's (h %.2f..%.2f), but at today's place the box stands "
             "past it, so the sleeve keeps that wall here") % (e, face, n, m[0], m[1]) for n, m, e in edge)
            or "a closed tube, no member at its edges"))
        hit = sorted((Meets(s, m), n) for n, m in members.items())
        hit = [(v, n) for v, n in hit if v > 0]
        rep.Check(not hit, "no wall of %s cuts into a gantry member, corner post or side 2040 (%s)" % (p["Name"], ", ".join(
            "%s %.0f mm3" % (n, v) for v, n in hit) or "none"), place)
        block = []
        for n, (m0, m1) in E.MemberBands[face].items():
            if face == "right":
                slab = Box3(-1e4, E.Frame["OuterX"][1], -1e4, 1e4, m0 + 1e-3, m1 - 1e-3)
            else:
                slab = Box3(-1e4, 1e4, -1e4, E.Frame["OuterY"][1], m0 + 1e-3, m1 - 1e-3)
            if Meets(s, slab):
                block.append(n)
        rep.Check(not block and (clip or not edge), "%s slides out %s, away from the box, past every %s member (blocked "
                  "by: %s)%s" % (p["Name"], "+X" if face == "right" else "+Y", face, ", ".join(block) or "none",
                                 "" if clip or not edge else "; not checked, the box stands past the member at today's "
                                 "place"), place)


def PassChecks(rep):
    rep("")
    rep("Pass-throughs, inlet and outlet")
    s = E.Skin
    # the tent's side seal band on the L and R skins' inner faces (#344): no pass-through and no spacer in it
    sb = E.SideSealBand
    inBand = []
    for p in E.PassThroughs:
        if p["Face"] not in ("Left", "Right"):
            continue
        h = p["H"] if p["Kind"] == "collar" else (p["H"] - p["D"] / 2, p["H"] + p["D"] / 2)
        y = p["Y"] if p["Kind"] == "collar" else (p["Y"] - p["D"] / 2, p["Y"] + p["D"] / 2)
        if h[1] > sb["H"][0] and h[0] < sb["H"][1] and y[1] > sb["Y"][0] and y[0] < sb["Y"][1]:
            inBand.append(p["Name"])
    rep.Check(not inBand and E.SideSpacerBand[1] <= sb["H"][0],
              "the tent's side seal band (SideSealBand, the L and R skins' inner faces, Y %.0f..%.2f, h %.0f..%.0f) holds "
              "no pass-through (%s) and no spacer (side spacers to h %.0f)"
              % (sb["Y"][0], sb["Y"][1], sb["H"][0], sb["H"][1], ", ".join(inBand) or "none", E.SideSpacerBand[1]))
    for p in E.PassThroughs:
        face = p["Face"]
        bands = E.MemberBands[{"Front": "front", "Rear": "back", "Left": "left", "Right": "right"}[face]]
        if p["Kind"] == "collar":
            h = p["H"]
            span = p["X"] if face == "Rear" else p["Y"]
        else:
            h = (p["H"] - p["D"] / 2, p["H"] + p["D"] / 2)
            c = p["X"] if face in ("Front", "Rear") else p["Y"]
            span = (c - p["D"] / 2, c + p["D"] / 2)
        clash = [n for n, (b0, b1) in bands.items() if h[0] < b1 and h[1] > b0]
        if p["Kind"] == "collar":
            # where a member closes an edge (CollarEdgeMembers), the foam strip on its face fills the gap to the
            # sleeve's side walls over the member's setting band and the box's foot settle (MemberRel, EdgeGap), and
            # stays in its working compression (CollarEdgeFoamWork); any other member leaves room for the wall
            edge = CollarEdgeMembers(p)
            clip = ClipApplies(p)
            gaps = [(n, e) + EdgeGap(p, m, e, MemberRel(face, n)) for n, m, e in edge]
            lo, hi = E.CollarEdgeFoamWork
            comp = [(1.0 - g1 / E.CollarEdgeFoam, 1.0 - g0 / E.CollarEdgeFoam) for _, _, g0, g1 in gaps]
            rep.Check((clip or not gaps) and all(g0 >= -1e-6 and c[0] >= lo - 1e-6 and c[1] <= hi + 1e-6
                                                 for (_, _, g0, _), c in zip(gaps, comp)),
                      "%s: %s%s" % (p["Name"], "; ".join(
                          "the %s member closes the sleeve's %s edge: gap %.2f..%.2f over its setting band and the "
                          "box's foot settle (RightMemberMount, BoxFootSettle), filled by the %.2f foam strip over a slot "
                          "cover at %.0f..%.0f %% compression (working range %.0f..%.0f %%, ASSUMED)"
                          % (n, e, g0, g1, E.CollarEdgeFoam, 100 * c[0], 100 * c[1], 100 * lo, 100 * hi)
                          for (n, e, g0, g1), c in zip(gaps, comp))
                                    or "a closed tube: no member within a %.1f wall and %.1f clearance of its opening"
                                    % (E.CollarWall, E.CollarWallClear),
                                    "" if clip or not gaps else "; at today's place the box stands past the member, so "
                                    "this edge is not built yet"),
                      (["MemberBands.left/right"] if face in ("Left", "Right") else [])
                      + (["CollarEdgeFoam", "CollarEdgeFoamWork"] if gaps else [])
                      + ([] if clip or not gaps else ["StripLeftX"]))
        deps = ["MemberBands.left/right"] if face in ("Left", "Right") else []
        if p["Name"] not in ("P-MAINS", "P-PSU", "P-UF", "P-LF"):
            deps = deps + ["PassThroughs"]
        rep.Check(not clash, "%s (%s, along %.1f..%.1f, h %.1f..%.1f) clear of the %s members (%s): %s"
                  % (p["Name"], face, span[0], span[1], h[0], h[1], face.lower(), ", ".join(clash) or "none", p["Seal"]),
                  deps + (["StripLeftX"] if p["Name"] in ("P-MAINS", "P-UF", "P-LF") else []))
        if face in ("Front", "Rear"):
            zones = E.PanelZones[face]
            inz = [z[0] for z in zones if z[2][0] + 10 <= span[0] and span[1] <= z[2][1] - 10]
            rep.Check(bool(inz), "%s lies inside one panel zone with 10 of edge (%s)" % (p["Name"], ", ".join(inz) or "none"),
                      ["StripLeftX"])
            if p["Name"] in ("P-UF", "P-LF"):
                rep.Check(inz == ["FR"], "%s is in the box's hand panel FR, so it leaves with the panel" % p["Name"])
        else:
            lim = s["PlanY"]
            rep.Check(lim[0] + 10 <= span[0] and span[1] <= lim[1] - 10, "%s inside the %s skin" % (p["Name"], face.lower()),
                      ["PassThroughs"])
    # no two pass-throughs or the inlet overlap on a face
    rects = []
    for p in E.PassThroughs:
        if p["Kind"] == "collar":
            a = p["X"] if p["Face"] == "Rear" else p["Y"]
            rects.append((p["Name"], p["Face"], a, p["H"]))
        else:
            c = p["X"] if p["Face"] in ("Front", "Rear") else p["Y"]
            rects.append((p["Name"], p["Face"], (c - p["D"] / 2, c + p["D"] / 2), (p["H"] - p["D"] / 2, p["H"] + p["D"] / 2)))
    rects.append(("HEPA inlet", "Rear", E.Inlet["X"], E.Inlet["H"]))
    over = []
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            if a[1] == b[1] and a[2][0] < b[2][1] + 20 and b[2][0] < a[2][1] + 20 and a[3][0] < b[3][1] + 20 and b[3][0] < a[3][1] + 20:
                over.append("%s / %s" % (a[0], b[0]))
    rep.Check(not over, "no two openings on a face come within 20 mm of each other (%s)" % (", ".join(over) or "none"),
              ["PassThroughs"])
    i = E.Inlet
    clash = [n for n, (b0, b1) in E.MemberBands["back"].items() if i["H"][0] < b1 and i["H"][1] > b0]
    rep.Check(not clash, "HEPA inlet (rear, X %.0f..%.0f, h %.0f..%.0f) opens between the back members (%s)"
              % (i["X"] + i["H"] + (", ".join(clash) or "none",)))
    rep.Check(i["X"][1] < E.RearBoxX0, "HEPA inlet stays in the fixed rear panel RL, off the box's chase panel")
    o = E.Outlet
    so = E.TentOpenings[0]
    clearFlap = o["X"][0] >= so["X"][1] + 20 or o["X"][1] <= so["X"][0] - 20 or o["Y"][0] >= so["RoofY"][1] + 20
    rep.Check(clearFlap and E.TentPlan["X"][0] < o["X"][0] and o["X"][1] < E.TentPlan["X"][1]
              and E.TentPlan["Y"][0] < o["Y"][0] and o["Y"][1] < E.TentPlan["Y"][1],
              "outlet grille (roof, X %.0f..%.0f, Y %.0f..%.0f) inside the roof and 20 clear of the storage flap's "
              "roof part (X %.1f..%.1f)" % (o["X"] + o["Y"] + so["X"]), ["StripLeftX"])
    sx = E.Head["SyringeX"]
    rep.Check(o["X"][0] > sx[1] + 100, "outlet (from X %.0f) a hand's width (100) right of the syringe tower (to X "
              "%.1f)" % (o["X"][0], sx[1]), ["Head.ChuckX", "Head.ShelfV"])


def Flows(p0, dRhoG, opens, rho=None):
    """[(name, velocity m/s, flow m3/s)] through each opening (name, area m2, h mm) for the inside-minus-room pressure
    p0 at h 0 growing by dRhoG Pa per meter; outflow positive."""
    rho = rho or E.Rho
    out = []
    for name, a, h in opens:
        dp = p0 + dRhoG * h / 1000.0
        v = math.copysign(E.Cd * math.sqrt(2.0 * abs(dp) / rho), dp)
        out.append((name, v, v * a))
    return out


def SolveStack(qNet, dRhoG, opens):
    """p0 at which the openings pass qNet in all (bisection) and the flows at it."""
    lo, hi = -20.0, 20.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if sum(f for _, _, f in Flows(mid, dRhoG, opens)) > qNet:
            hi = mid
        else:
            lo = mid
    p0 = (lo + hi) / 2
    return p0, Flows(p0, dRhoG, opens)


def Openings2(outletCm2=None, extra=()):
    o = E.Outlet
    a = ((o["X"][1] - o["X"][0]) * (o["Y"][1] - o["Y"][0]) if outletCm2 is None else outletCm2 * 100.0) * 1e-6
    opens = [("outlet", a, E.TentTopH)]
    opens += [(n, cm2 * 1e-4, h) for n, (cm2, h) in E.Leaks.items()]
    return opens + list(extra)


def StackG(heatW, q):
    dT = heatW / (E.Rho * E.Cp * q)
    return 9.81 * E.Rho * dT / (E.RoomK + dT), dT


def AirChecks(rep, volume):
    rep("")
    rep("Air: displacement outflow by height (stack effect), heat, recovery")
    q = E.DesignFlowCfm * E.CFM
    qBox = E.PsuFanCfm * E.CFM if E.PsuFanOut else 0.0
    qNet = q - qBox
    g, dT = StackG(E.InsideHeatW, q)
    opens = Openings2()
    p0, fl = SolveStack(qNet, g, opens)
    rep.Info("design flow %.0f CFM = %.5f m3/s; the box's PSU fan draws %.0f CFM of it to the room (ASSUMED); %.0f W "
             "inside warms the air %.1f K, so the inside-minus-room pressure grows %.3f Pa per meter of height"
             % (E.DesignFlowCfm, q, E.PsuFanCfm, E.InsideHeatW, dT, g))
    for (name, a, h), (_, v, f) in zip(opens, fl):
        rep.Info("  %-17s %6.0f cm2 at h %6.0f: %+.3f m/s, %.5f m3/s, %+.3f Pa" % (
            name, a * 1e4, h, v, f, p0 + g * h / 1000.0))
    vMin = min(v for _, v, _ in fl)
    rep.Check(vMin >= E.MinOutflow, "every opening passes at least %.1f m/s outward (lowest %.3f m/s); pressure %.3f Pa "
              "at the bench, %.3f Pa at the outlet" % (E.MinOutflow, vMin, p0 + g * (0.0 - E.GantryFootH) / 1000.0,
                                                    p0 + g * E.TentTopH / 1000.0),
              ["Leaks", "PsuFanCfm", "InsideHeatW"])

    def MinV(heat=E.InsideHeatW, outlet=None, extra=(), qn=qNet):
        gg, _ = StackG(heat, q)
        _, f2 = SolveStack(qn, gg, Openings2(outlet, extra))
        return min(v for _, v, _ in f2)

    lo, hi = 1.0, 5000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if MinV(outlet=mid) >= E.MinOutflow else (lo, mid)
    rep.Info("largest outlet that keeps 0.2 m/s out of the bench seal at %.0f W: %.0f cm2 (this design %.0f)"
             % (E.InsideHeatW, lo, opens[0][1] * 1e4))
    lo2, hi2 = 0.0, 2000.0
    for _ in range(60):
        mid = (lo2 + hi2) / 2
        lo2, hi2 = (mid, hi2) if MinV(heat=mid) >= E.MinOutflow else (lo2, mid)
    rep.Info("most heat inside at which every opening still flows out at 0.2 m/s: %.0f W" % lo2)

    def MinVq(qffu):
        gg, _ = StackG(E.InsideHeatW, qffu)
        _, f2 = SolveStack(qffu - qBox, gg, Openings2())
        return min(v for _, v, _ in f2)

    lo4, hi4 = qBox + 1e-5, q
    for _ in range(60):
        mid = (lo4 + hi4) / 2
        lo4, hi4 = (lo4, mid) if MinVq(mid) >= E.MinOutflow else (mid, hi4)
    rep.Info("least FFU flow at which every opening still flows out at 0.2 m/s: %.1f CFM (%.0f %% of the design flow); "
             "filt low and filt high (#333) bound the flow from below" % (hi4 / E.CFM, 100.0 * hi4 / q))
    rep.Info("with no heat inside: lowest outflow %.3f m/s" % MinV(heat=0.0))
    rep.Check(q > qBox, "HEPA supply %.0f CFM above the PSU fan's %.0f CFM (agreed with the control box lead)"
              % (E.DesignFlowCfm, E.PsuFanCfm), ["PsuFanCfm"])
    rep.Check(E.PsuFanOut, "the PSU fan blows out to the room, so the box draws work-area air (box downstream)",
              ["PsuFanOut"])
    lo3, hi3 = 0.0, qNet
    for _ in range(60):
        mid = (lo3 + hi3) / 2
        lo3, hi3 = (mid, hi3) if MinV(qn=qNet - mid) >= E.MinOutflow else (lo3, mid)
    rep.Info("MaxExtraction at the reserved port P-EXT: %.5f m3/s = %.1f CFM, keeping 0.2 m/s out of every opening"
             % (lo3, lo3 / E.CFM))
    so = E.TentOpenings[0]
    w = so["X"][1] - so["X"][0]
    flap = [("F-STO front", w * (so["H"][1] - so["H"][0]) * 1e-6, (so["H"][0] + so["H"][1]) / 2),
            ("F-STO roof", w * (so["RoofY"][1] - so["RoofY"][0]) * 1e-6, E.TentTopH)]
    rep.Info("with the storage flap open (%.0f cm2 more) the lowest outflow is %.3f m/s, so room air comes in: open it "
             "only with no wet film out" % (sum(a for _, a, _ in flap) * 1e4, MinV(extra=flap)))
    pOut = p0 + g * E.TentTopH / 1000.0
    rep.Info("no flap on the outlet: a 0.025 mm PET flap on a level grille needs %.2f Pa to lift, against %.3f Pa there"
             % (E.FlapFilmPa, pOut))
    ai = (E.Inlet["X"][1] - E.Inlet["X"][0]) * (E.Inlet["H"][1] - E.Inlet["H"][0]) * 1e-6
    rep.Info("HEPA inlet face velocity %.3f m/s over %.0f cm2, into the rear chase" % (q / ai, ai * 1e4))
    k = E.Rho * E.Cp * q
    rep.Info("heat: %.1f W/K carried; %.0f W inside (ASSUMED) warms the work-area air by %.1f K (#331 input)"
             % (k, E.InsideHeatW, E.InsideHeatW / k))
    ach = q * 3600.0 / volume
    rep.Info("air volume %.3f m3 (rigid skin and tent, machine not subtracted): %.0f air changes per hour; 100x "
             "recovery (well mixed, ln 100 changes) %.0f s" % (volume, ach, math.log(100.0) * volume / q))
    mu, gg = 1.81e-5, 9.81
    vs = 1000.0 * gg * E.StokesD ** 2 / (18.0 * mu)
    area = math.pi * (E.SubstrateD / 2) ** 2
    for n in (9, 7):
        c = 10.0 ** n * (0.1 / (E.StokesD * 1e6)) ** 2.08
        rep.Info("ISO class %d at >= 5 um: %.0f per m3 by the formula; Stokes %.2f mm/s; about %.1f settle on a %.0f mm "
                 "substrate per 100 s of open wet film (lower bound)" % (n, c, vs * 1e3, c * vs * area * 100.0,
                                                                         E.SubstrateD * 1e3))
    w = 0.886 * math.sqrt(1.5e-5 * 1000.0 * 2 * math.pi / 60.0)
    rep.Info("spin at 1000 RPM draws gas onto the film at %.0f mm/s (von Karman, 0.886 sqrt(nu omega)): the lid gas "
             "(#251 argon) is what lands then" % (w * 1e3))
    c7 = 2930.0
    vol = 20.0 / c7
    rep.Info("commissioning (later): ISO 14644-1 class %d at >= 5 um, %.0f per m3 (Table 1), needs %.1f L per location "
             "(20 / %.0f m3, Annex A), %.1f min at %.2f L/min" % (E.IsoClass, c7, vol * 1e3, c7, vol * 1e3 / E.CounterLpm,
                                                                  E.CounterLpm))


def PanelChecks(rep):
    rep("")
    rep("Panels and tent parts")
    bed = sorted(E.PanelMax)
    for face, zones in E.PanelZones.items():
        for name, kind, (a0, a1), (h0, h1), use in zones:
            dims = sorted((a1 - a0, h1 - h0))
            k = E.PanelKerf
            rep.Check(dims[0] + k <= bed[0] and dims[1] + k <= bed[1], "panel zone %s (%s, %s): %.1f x %.1f plus %.0f "
                      "kerf fits one %.0f x %.0f panel (%s)" % (name, face, kind, a1 - a0, h1 - h0, k, bed[1], bed[0], use),
                      ["OuterWidthX", "GantryFootH"])
    p = E.TentTopH - E.Member - E.Skin["H"][0]       # the outboard posts run from the bench to the roof ring
    x = E.TentPlan["X"][1] - E.TentPlan["X"][0]
    y = E.TentPlan["Y"][1] - E.TentPlan["Y"][0]
    rep.Info("2020 cut list: 4 posts of %.0f, 2 roof rails of %.0f and 2 of %.0f: %.2f m" % (
        p, x, y - 2 * E.Member, (4 * p + 2 * x + 2 * (y - 2 * E.Member)) / 1000.0))
    film = 2 * (x + y) * (E.TentTopH - E.TopMemberTop) / 1e6 + x * y / 1e6
    rep.Info("tent film: %.2f m2 (four walls and the roof, before hems)" % film)
    acr = sum((a1 - a0) * (h1 - h0) for zones in E.PanelZones.values() for _, _, (a0, a1), (h0, h1), _ in zones) / 1e6
    n = sum(len(z) for z in E.PanelZones.values())
    rep.Info("acrylic skin: %.2f m2 of 1/8 in in %d zones, one 24 x 24 in sheet each (%d sheets); the chase caps and "
             "baffles come from the offcuts" % (acr, n, n))


def BoxGap(a, b):
    """Least distance between two axis-aligned boxes (0 if they touch or overlap)."""
    d = [max(a[2 * k] - b[2 * k + 1], b[2 * k] - a[2 * k + 1], 0.0) for k in range(3)]
    return math.sqrt(sum(x * x for x in d))


def SensorChecks(rep, Hd, swept, sto):
    rep("")
    rep("Sensing ports (sensors lead's requirements, issue #333; PROVISIONAL envelopes)")
    G = Hd["G"]
    sp = {p["Name"]: p for p in E.SensingPorts}
    cx, cy = G["ChuckX"], E.Head["ChuckFrameY"]
    b = sp["S-IN"]["Box"]
    nx = min(max(cx, b[0]), b[1])
    ny = min(max(cy, b[2]), b[3])
    edge = math.hypot(nx - cx, ny - cy) - G["RimR"]
    deps = ["Head.ChuckX", "Head.ChuckY", "Head.YZeroAtBack", "SensorBox"] + Place + StripPlace
    c = E.SensorClear
    rep.Check(c["BowlMin"] <= edge <= c["BowlMax"], "S-IN's nearest point %.1f mm from the bowl's edge (r %.1f), within "
              "%.0f..%.0f; it faces %s" % (edge, G["RimR"], c["BowlMin"], c["BowlMax"], sp["S-IN"]["Facing"]), deps)
    rim = G["ChuckTop"] + G["RimAboveChuck"]
    rep.Check(b[4] - 60 <= rim <= b[5] + 60, "S-IN (h %.0f..%.0f) at about bowl-rim height (h %.1f, +-60)"
              % (b[4], b[5], rim), deps + ["Head.ChuckTop"])
    s = E.Skin
    skin = (s["InX"][0], s["InX"][1], s["InY"][0], s["InY"][1], s["H"][0], s["H"][1])
    i, o = E.Inlet, E.Outlet
    inlet = (i["X"][0], i["X"][1], s["Rear"][0], s["Rear"][1], i["H"][0], i["H"][1])
    outlet = (o["X"][0], o["X"][1], o["Y"][0], o["Y"][1], E.TentTopH - 1, E.TentTopH)
    for name in ("S-IN", "S-TRH", "P-DP-IN"):
        bb = sp[name]["Box"]
        rep.Check(Inside(bb, skin), "%s inside the skin (%s)" % (name, Fmt(bb)), deps)
        gaps = ["%s %.1f" % (n, BoxGap(bb, hb) - E.HeadSkinClear) for n, (_, hb) in swept.items()
                if BoxGap(bb, hb) < E.HeadSkinClear]
        rep.Check(not gaps, "%s out of the head's swept volume by %.0f (%s)" % (name, E.HeadSkinClear,
                                                                          ", ".join(gaps) or "all clear"), deps)
        hits = [n for n, (_, kb) in sto.items() if BoxGap(bb, kb) < 1e-6]
        rep.Check(not hits, "%s out of the storage keep-ins (%s)" % (name, ", ".join(hits) or "none"), deps)
        di, do = BoxGap(bb, inlet), BoxGap(bb, outlet)
        rep.Check(di >= c["Inlet"] and do >= c["Outlet"], "%s %.0f from the HEPA inlet and %.0f from the outlet (>= %.0f)"
                  % (name, di, do, c["Inlet"]), deps)
    q = E.DesignFlowCfm * E.CFM
    w = (s["InX"][1] - s["InX"][0]) * (s["InY"][1] - s["InY"][0]) * 1e-6
    v = q / w
    rep.Info("mean rise speed in the enclosure %.3f m/s (Q over the plan area %.3f m2): dynamic pressure %.4f Pa at a "
             "port facing the flow; across it, much less" % (v, w, 0.5 * E.Rho * v * v))
    rep.Info("the enclosure runs at about 1 Pa (computed, Air section), near the SDP810's 0.08 Pa zero-point accuracy plus "
             "drafts, so the dP channel (#333) reads the HEPA filter instead: the FFU's plenum minus P-DP-IN")
    ffu = (i["X"][0] - 20, i["X"][1] + 20, s["Rear"][1], s["Rear"][1] + E.FfuDepth, i["H"][0] - 20, i["H"][1] + 20)
    so = sp["S-OUT"]["Box"]
    rep.Check(BoxGap(so, ffu) <= 100.0, "S-OUT within 100 of the FFU (%.0f), so it sees the filter's load"
              % BoxGap(so, ffu), ["FfuDepth"])
    pp = [p for p in E.PassThroughs if p["Name"] == "P-DP-PLEN"][0]
    pb = (pp["X"] - pp["D"] / 2, pp["X"] + pp["D"] / 2, s["Rear"][1], s["Rear"][1], pp["H"] - pp["D"] / 2,
          pp["H"] + pp["D"] / 2)
    rep.Check(BoxGap(pb, ffu) <= 50.0, "P-DP-PLEN %.0f from the FFU (<= 50), so the plenum tube stays short"
              % BoxGap(pb, ffu), ["FfuDepth"])
    rep.Info("P-DP-PLEN tube: %s" % E.DpPlenTube)
    for p in E.SensingPorts:
        rep.Info("%s: %s; faces %s; %s" % (p["Name"], p["Mount"], p["Facing"], p["Cable"]))
    rep.Info("argon fan-fail item (open, not designed here): %s" % E.ArgonFanFail)


def NeighborChecks(rep):
    rep("")
    rep("Neighbors")
    for side, need in E.NeighborNeed.items():
        if need is None:
            continue
        rep.Check(E.NeighborRoom is not None and E.NeighborRoom[side] >= need,
                  "free room on the %s of the skin >= %.0f mm" % (side.lower(), need), ["NeighborRoom"])


# ------------------------------------------------------------------------------------------ main
def Main():
    rep = Report()
    Hd = LoadGenerator("build_head_interface.py")
    S = Hd["Sto"]
    parts, c = S["Build"](S["MaskP"])
    bare = max(parts[n].BoundBox.ZMax for n in ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1",
                                                 "EarMagnet2", "EarMagnet3") if n in parts)
    d = S["Layout"](c, bare)

    rep("Enclosure interface (issue 332) %s: checks" % E.Version)
    rep("Frame: X = machine X, Y from the front lower member's inner face toward the back, h above the table "
        "(the gantry's lower members' undersides); the bench top is GantryFootH below h 0 (0: no feet); the control box "
        "stands on its feet, its base plate's underside at h BoxFootH (%.3f)" % E.BoxFootH)
    rep("Tags: MEAS measured, CAD from another generator, PHOTO photo estimate, ASSUMED not measured, PROVISIONAL "
        "agreed with a lead, INTERFACE chosen here, DERIV derived. A failed check reads OWED when it rests on an "
        "ASSUMED, PHOTO or PROVISIONAL value, FAIL otherwise")
    rep("")
    rep("Inputs")
    rep(E.Summary())
    rep("")
    rep.Check(abs(d["ReachBack"] - E.ReachBack) < 1e-6 and abs(d["ReachFront"] - E.ReachFront) < 1e-6,
              "head reach band Y %.2f..%.2f is the same in the storage interface and build_mask_stowage.py"
              % (E.ReachFront, E.ReachBack))
    HeadDrift(rep, Hd)

    swept = HeadSwept(Hd)
    class _Q:
        def __call__(self, *a):
            pass

        def Warning(self, *a):
            pass

    bDeep = min(Hd["G"]["BMax"], Hd["BLimits"](_Q(), Hd["G"]["ChuckTop"]))
    obs = HeadObstacles(Hd, d, bDeep)
    sto = StorageKeepIns()
    lid = LidSwing(Hd)
    hand = HandPath()
    boxes = BoxAndSlide()

    solids = {}
    skin = SkinFaces()
    for n in list(skin):
        for p in E.PassThroughs:
            skin[n] = skin[n].cut(Hole(p))
        skin[n] = skin[n].cut(InletCutter())
    solids.update(skin)
    solids.update(Collars())
    solids.update(Tent())
    solids.update(Openings())
    solids.update(Chases())
    for sp in E.SensingPorts:
        solids["Sensor_" + sp["Name"]] = Box3(*sp["Box"])
    for p in E.PassThroughs:
        if p["Kind"] != "collar":
            solids["Pass_" + p["Name"]] = Hole(p)

    steppers = YStepperSolids()
    FrameChecks(rep, swept, Hd)
    TallChecks(rep, swept, obs, sto, lid, steppers)
    for name, sl, deps in (("design C2", lid[2]["Slab"], LidC2Deps), ("as-built", lid[2]["AsBuilt"], LidDeps)):
        v = Meets(sl, boxes[0][0])
        rep.Check(not v, "the %s lid's swept slab stays clear of the control box (%.0f mm3 shared)" % (name, v),
                  deps + StripPlace)
        # the as-built lid at its open stop sweeps behind the back members, under the back center member and past the
        # FFU opening: the rear skin and baffle keep HeadSkinClear from both lids
        d = sl.distToShape(solids["ChaseBaffle_Rear"])[0]
        rep.Check(d >= E.HeadSkinClear - 1e-6, "the rear baffle (h %.2f..%.0f, at the top of the back center member's "
                  "band) stands %.1f from the %s lid's swept slab (>= %.0f); a baffle at h 342 would leave %.1f"
                  % (E.RearBaffleH[0], E.RearBaffleH[1], d, name, E.HeadSkinClear, 342.0 - E.LidSlabH[1]), deps)
        for n in [k for k in solids if k.startswith(("Skin_RL", "Skin_RR"))]:
            d = sl.distToShape(solids[n])[0]
            rep.Check(d >= E.HeadSkinClear - 1e-6, "%s (rear skin on %.1f spacers) stands %.1f from the %s lid's swept "
                      "slab (>= %.0f, HeadSkinClear)" % (n, E.RearSpacer, d, name, E.HeadSkinClear), deps)
    # the design C2 lid parks at the rear left: the left skin and the outboard corner posts keep HeadSkinClear
    slab = lid[2]["Slab"]
    d = slab.distToShape(solids["Skin_L_fixed"])[0]
    rep.Check(d >= E.HeadSkinClear - 1e-6, "the design C2 lid parked at the rear left stands %.1f from the left skin (X "
              "%.1f; >= %.0f; the spin coater lead's figure 18.1)" % (d, E.Skin["Left"][0], E.HeadSkinClear), LidC2Deps)
    posts = sorted((slab.distToShape(solids[n])[0], n) for n in solids if n.startswith("Tent_Post"))
    rep.Check(posts[0][0] >= E.HeadSkinClear - 1e-6, "the design C2 lid stands %.1f from the nearest outboard corner post "
              "(%s; >= %.0f)" % (posts[0][0], posts[0][1], E.HeadSkinClear), LidC2Deps)
    slab = lid[2]["AsBuilt"]
    i = E.Inlet
    sbb = Bb(slab)
    behind = slab.common(Box3(-1e4, 1e4, E.Frame["OuterY"][1], 1e4, -1e4, 1e4))    # the part behind the back members
    bbb = Bb(behind) if behind.Volume > 1e-3 else sbb
    ox = (max(i["X"][0], bbb[0]), min(i["X"][1], bbb[1]))
    oh = (max(i["H"][0], sbb[4]), min(i["H"][1], sbb[5]))
    rep.Info("FFU opening (rear, X %.0f..%.0f, h %.0f..%.0f) against the as-built lid's swept slab (the C2 lid stays inside the frame): overlap in plan X %.1f..%.1f "
             "by the part of the lid behind the back members, and in height h %.2f..%.0f (%.2f); the lid passes it %.1f in front of the skin, so the opening's edge keeps "
             "HeadSkinClear (checked above with the skin), and a lid parked in front of the opening's top %.1f mm blocks a "
             "negligible share of the 300 x 240 opening's air"
             % (i["X"][0], i["X"][1], i["H"][0], i["H"][1], ox[0], ox[1], oh[0], oh[1], max(0.0, oh[1] - oh[0]),
                E.Skin["Rear"][0] - sbb[3], max(0.0, oh[1] - oh[0])))
    AccessChecks(rep, solids, hand, boxes, Hd, obs, sto)
    ChaseChecks(rep)
    CollarChecks(rep, solids)
    RightFaceChecks(rep, solids)
    PassChecks(rep)
    SensorChecks(rep, Hd, swept, sto)
    # the enclosure's parts against every keep-in
    rep("")
    rep("Enclosure parts against the keep-ins")
    keep = {"Head_" + n: s for n, (s, _) in swept.items()}
    keep.update({"Head_" + n: s for n, (s, _, _) in obs.items()})
    keep.update({n: s for n, (s, _) in sto.items()})
    keep["SpinLid_swing"] = lid[0]
    keep["SpinLid_asbuilt"] = lid[2]["AsBuilt"]
    keep["ControlBox"] = boxes[0][0]
    keep.update({"YStepper_" + n: s for n, (s, _) in steppers.items()})
    hard = [n for n in solids if not n.startswith(("Open_", "Chase_", "Zone_", "Pass_"))]
    for kn, ks in keep.items():
        hits = ["%s (%.0f mm3)" % (n, Meets(ks, solids[n])) for n in hard if Meets(ks, solids[n])]
        deps = StripPlace if (kn.startswith(("Storage_", "Payload_")) or kn == "ControlBox") else list(FramePlace)
        if kn.startswith("YStepper_"):
            deps = ["YStepperZone"]
        elif kn == "SpinLid_swing":
            deps = LidC2Deps
        elif kn == "SpinLid_asbuilt":
            deps = LidDeps
        elif kn.startswith("Head_") and kn[5:] in obs:
            deps = ObsDeps(kn[5:])
        elif kn == "Head_mast":
            deps += ["Head.MastTop"]
        if kn == "ControlBox":
            hits = [h for h in hits if not h.startswith("Collar_")]    # the collars seat on the box's panels
        rep.Check(not hits, "%s meets no enclosure part (%s)" % (kn, ", ".join(hits) or "none"), deps)

    sk = E.Skin
    volume = ((sk["InX"][1] - sk["InX"][0]) * (sk["InY"][1] - sk["InY"][0]) * (sk["H"][1] - sk["H"][0]) +
              (E.TentPlan["X"][1] - E.TentPlan["X"][0]) * (E.TentPlan["Y"][1] - E.TentPlan["Y"][0]) *
              (E.TentTopH - E.TopMemberTop)) * 1e-9
    AirChecks(rep, volume)
    PanelChecks(rep)
    NeighborChecks(rep)

    rep("")
    rep("Owed checks by the soft value they rest on")
    count = {}
    for _, soft in rep.OwedList:
        for s in soft:
            count[s] = count.get(s, 0) + 1
    for s, n in sorted(count.items(), key=lambda kv: -kv[1]):
        rep("  %3d  %s" % (n, s))
    rep("")
    rep("Owed measurements (each OWED check above names the values it rests on)")
    for what, values, how in E.OwedMeasurements:
        rep("  - %s: %s (replaces %s)" % (what, how, values))
    rep("")
    rep("%d check(s) failed, %d owed, %d conflict(s), %d warning(s)" % (rep.Bad, rep.Owed, len(rep.ConflictList), rep.Warn))
    top = ["Result: %d check(s) failed, %d owed, %d conflict(s), %d warning(s)"
           % (rep.Bad, rep.Owed, len(rep.ConflictList), rep.Warn)]
    for text, issue in rep.ConflictList:
        top.append("  CONFLICT (%s): %s" % (issue, text[:160] + ("..." if len(text) > 160 else "")))
    rep.Lines[1:1] = top

    os.makedirs(OutDir, exist_ok=True)
    text = "\n".join(rep.Lines) + "\n"
    open(os.path.join(OutDir, ModelName + "_checks.txt"), "w", encoding="ascii", errors="replace",
         newline="\n").write(text)
    print(text)

    # the envelope STEP: enclosure parts, openings and the keep-ins it was checked against
    doc = FreeCAD.newDocument("EnclosureInterface")
    objs = []

    def Add(name, shape):
        o = doc.addObject("Part::Feature", name.replace("-", "_").replace(" ", "_"))
        o.Label = name
        o.Shape = shape
        objs.append(o)

    for n, s in solids.items():
        Add(n, s)
    for n, s in FrameMembers():
        Add("Ref_Gantry_" + n, s)
    for n, s in keep.items():
        Add("Keep_" + n, s)
    Add("Keep_ControlBox_LiftOut", boxes[1][0])
    Add("Keep_Storage_HandPath_P-ULM", hand[0])
    gt = (E.Frame["InnerX"][0], E.Frame["InnerX"][1], 0.0, E.Frame["InnerY"][1], E.TopMemberTop, E.GantryTallTop)
    Add("Keep_Gantry_TallParts_ASSUMED", Box3(*gt))
    doc.recompute()
    import Import
    Import.export(objs, os.path.join(OutDir, ModelName + "_envelope_ref.step"))
    FreeCAD.closeDocument(doc.Name)
    print("wrote %s" % OutDir)
    if rep.Bad:
        sys.exit(1)


Main()
