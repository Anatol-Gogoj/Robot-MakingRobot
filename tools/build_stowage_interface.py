# Builds the storage towers interface's envelope (issue 275) from tools/stowage_interface.py and checks it.
#
# Run with FreeCAD's console:  freecadcmd tools/build_stowage_interface.py
# Writes CAD/Mask Stowage/StowageInterface_Envelope.step (one keep-in solid per owner, the payload zones and
# the head's swept volume over every storage pose and transit) and CAD/Mask Stowage/StowageInterface_Checks.txt.
#
# Checks (a failure counts as failed):
#   1. the mask and cartridge numbers in stowage_interface.py match tools/build_filter_cartridge.py's lobe hold
#      variant, rebuilt here
#   2. no two keep-ins or payload zones of different owners share volume
#   3. every keep-in and payload zone lies inside the strip or on the box lid
#   4. the head's swept volume, grown by HeadMargin, shares volume with no keep-in or payload zone, except the
#      pairs stowage_interface.py allows (the head at a stack, with that stack)
#   5. every work face and transit face lies in the ring face range, every work pose in the head's reach, and D
#      takes the largest device
#   6. no lid keep-in covers the top panel's driver vents; the pigtail parking volumes lie inside their routes and
#      within a pigtail of their grommet; the storage pins are distinct
#   9. every value the interface shares with today's generators still agrees (a drift fails)
# Warnings: every assumption still open, the motor and sensor routes' separation where it is under 50 mm, and every
# part of today's tools/build_belt_elevator.py that leaves its owner's keep-in, meets the head or collides with
# another (section 8). Section 9, the mismatch report, compares today's build_mask_stowage.py and
# build_belt_elevator.py with the interface, value by value.
#
# Frame: tools/stowage_interface.py (x from the strip's left edge, y from the inner front wall, z above the table).

import math
import os
import sys

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
sys.path.insert(0, Here)
sys.dont_write_bytecode = True          # no tools/__pycache__ in the repo
import stowage_interface as SI  # noqa: E402

Tol = 1e-3            # mm^3: shared volume below this is contact, not overlap
Grow = SI.HeadMargin


def LoadGenerator(name):
    """Execute a generator's source up to its final Main() call and return its namespace."""
    path = os.path.join(Here, name)
    src = open(path, encoding="utf-8").read()
    cut = src.rindex("\nMain()")
    ns = {"__file__": path}
    exec(compile(src[:cut], name, "exec"), ns)
    return ns


# ---------------------------------------------------------------------------------------------- solids
def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def Cyl(x, y, r, z0, z1):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def Bar(pa, pb, w, z0, z1):
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    length = math.hypot(dx, dy)
    b = Part.makeBox(length, w, z1 - z0, V(0, -w / 2, z0))
    b.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(math.atan2(dy, dx)))
    b.translate(V(pa[0], pa[1], 0))
    return b


def Prism(pts, z0, z1):
    """A vertical prism over a convex plan polygon (counterclockwise or not)."""
    wire = Part.makePolygon([V(p[0], p[1], z0) for p in pts] + [V(pts[0][0], pts[0][1], z0)])
    return Part.Face(wire).extrude(V(0, 0, z1 - z0))


def Hull(pts):
    """Convex hull of plan points (monotone chain), counterclockwise."""
    pts = sorted(set((round(p[0], 9), round(p[1], 9)) for p in pts))
    if len(pts) < 3:
        return pts

    def Cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and Cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and Cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def FuseAll(shapes):
    shapes = [s for s in shapes if s is not None]
    if not shapes:
        return None
    out = shapes[0]
    if len(shapes) > 1:
        out = out.fuse(shapes[1:])
    try:
        out = out.removeSplitter()
    except Exception:
        pass
    return out


def PrimShape(p):
    kind = p[0]
    if kind == "box":
        return Box(*p[1:7])
    if kind == "cyl":
        return Cyl(*p[1:6])
    if kind == "cylclip":
        x, y, r, z0, z1, xa, xb = p[1:8]
        return Cyl(x, y, r, z0, z1).common(Box(xa, xb, y - r - 1, y + r + 1, z0 - 1, z1 + 1))
    if kind == "bar":
        return Bar(*p[1:6])
    raise ValueError("unknown primitive %r" % (kind,))


def PieceAlong(piece, path, z0, z1):
    """A plan piece (('circle', x, y, r) or ('poly', pts), given at the head axis (0, 0)) swept over a
    convex path of axis positions (a list of 1, 2 or 4 plan points), as a vertical solid from z0 to z1.
    Exact for a convex piece: the Minkowski sum of the piece and the path's hull."""
    if piece[0] == "circle":
        _, cx, cy, r = piece
        pts = [(cx + px, cy + py) for px, py in path]
        solids = [Cyl(px, py, r, z0, z1) for px, py in pts]
        h = Hull(pts)
        if len(h) == 2:
            solids.append(Bar(h[0], h[1], 2 * r, z0, z1))
        elif len(h) >= 3:
            solids.append(Prism(h, z0, z1))
            for k in range(len(h)):
                solids.append(Bar(h[k], h[(k + 1) % len(h)], 2 * r, z0, z1))
        return FuseAll(solids)
    pts = [(qx + px, qy + py) for qx, qy in piece[1] for px, py in path]
    return Prism(Hull(pts), z0, z1)


def HeadPieces(part, itemPitch=None):
    """The head's stepped profile, grown by Grow radially and downward: [(piece, z0, z1, name)] relative to the
    ring face F, for the 'inner' or 'outer' steps. The Ecoflex pad is compliant: with itemPitch (the pitch of the
    item the head works or carries) it ends at that item's bottom, F - itemPitch, where it presses. The mast's
    top is absolute and handled by the caller."""
    out = []
    for name, r, z0, z1, which in SI.HeadSteps:
        if which == part:
            zb = z0 - Grow
            if name == "Pad" and itemPitch is not None:
                zb = max(zb, -itemPitch)
            out.append((("circle", 0.0, 0.0, r + Grow), zb, z1, name))
    return out


def ItemPitch(carry):
    return SI.Item["CartPitch"] if carry == "cartridge" else SI.Item["ComboPitch"]


def CarryPieces(carry, orientationFree=False, growDown=True):
    """What the head carries, grown by Grow radially and, with growDown, downward: [(piece, z0, z1)] relative to
    F. At a work pose the item rests on its stack, so it is not grown downward there."""
    g = Grow if growDown else 0.0
    if carry in ("mask", "combo"):
        z0 = -SI.Item["ComboPitch"] - g
        if orientationFree:
            return [(("circle", 0.0, 0.0, SI.Item["MaskMaxR"] + Grow), z0, 0.0)]
        return [(pc if pc[0] == "circle" else ("poly", pc[1]), z0, 0.0) for pc in SI.MaskFootprint(0.0, 0.0, Grow)]
    if carry == "cartridge":
        return [(("circle", 0.0, 0.0, SI.Item["PlateR"] + Grow), -SI.Item["CartPitch"] - g, 0.0)]
    return []


def Sweep(pieces, path, faceLow, faceHigh):
    """Pieces swept over a plan path and a range of ring faces."""
    return [PieceAlong(pc, path, faceLow + z0, faceHigh + z1) for pc, z0, z1 in pieces]


def Mast(path, faceLow):
    r = SI.HeadMast["R"] + Grow
    top = SI.HeadSteps[-1][3]                 # the head's top step ends where the Z carriage starts
    return PieceAlong(("circle", 0.0, 0.0, r), path, faceLow + top, SI.HeadMast["Top"])


def HeadVolumes():
    """{name: solid} of the head's swept volume, in parts the checks treat differently."""
    vols = {}
    cross = SI.Transit["Cross"]["Face"]
    for k, wp in SI.WorkPoses.items():
        x, y = SI.Axes[k]
        path = [(x, y - SI.SlideY), (x, y + SI.SlideY)] if SI.SlideAt[k] else [(x, y)]
        f = wp["Face"]
        outer = Sweep([(pc, z0, z1) for pc, z0, z1, _ in HeadPieces("outer")], path, f, cross) + [Mast(path, f)]
        worked = "cartridge" if k in ("C", "D") else "mask"
        inner = Sweep([(pc, z0, z1) for pc, z0, z1, _ in HeadPieces("inner", ItemPitch(worked))], path, f, cross)
        inner += Sweep(CarryPieces(wp["Carry"], growDown=False), path, f, cross)
        if k == "D":
            # the released cartridge falls from DRelease to the landing, inside D's bore
            inner.append(Cyl(x, y, SI.Item["PlateR"] + Grow, SI.Faces["DLandTop"] - Grow, SI.Faces["DRelease"]))
        vols["HeadWorkOuter_" + k] = FuseAll(outer)
        vols["HeadWorkInner_" + k] = FuseAll(inner)
    # A to B transit, at its face, over the slide range of both ends
    t = SI.Transit["AB"]["Face"]
    xa, ya = SI.Axes["A"]
    _, yb = SI.Axes["B"]
    path = [(xa, ya - SI.SlideY), (xa, yb + SI.SlideY)]
    pieces = [(pc, z0, z1) for pc, z0, z1, _ in HeadPieces("outer") + HeadPieces("inner", ItemPitch("mask"))]
    vols["HeadTransitAB"] = FuseAll(Sweep(pieces + CarryPieces("mask"), path, t, t) + [Mast(path, t)])
    # crossing plane: the head axis anywhere over the strip's reach band, at the crossing face or higher,
    # with an armed mask in any orientation
    c = SI.CrossRegion
    path = [(c["XMin"], SI.Machine["ReachFront"]), (c["XMax"], SI.Machine["ReachFront"]),
            (c["XMax"], SI.Machine["ReachBack"]), (c["XMin"], SI.Machine["ReachBack"])]
    top = SI.Machine["RingFaceAtZ0"]
    vols["HeadCross"] = FuseAll(Sweep(pieces + CarryPieces("combo", True), path, cross, top) + [Mast(path, cross)])
    return vols


def PayloadColumn(key):
    """Stack K's footprint grown by Grow and swept over K's latch slide, as a prism over every height: the only
    place where the head's inner work volume at K (balls, pad, carried item) may share volume with K's owner."""
    x, y = SI.Axes[key]
    path = [(0.0, -SI.SlideY), (0.0, SI.SlideY)] if SI.SlideAt[key] else [(0.0, 0.0)]
    path = [(x + px, y + py) for px, py in path]
    if SI.PayloadZones[key]["Kind"] == "mask":
        pieces = [pc if pc[0] == "circle" else ("poly", pc[1]) for pc in SI.MaskFootprint(0.0, 0.0, Grow)]
    else:
        pieces = [("circle", 0.0, 0.0, SI.Item["PlateR"] + Grow)]
    return FuseAll([PieceAlong(pc, path, -10.0, 1000.0) for pc in pieces])


def PayloadSolid(key):
    pz = SI.PayloadZones[key]
    x, y = SI.Axes[key]
    z0, z1 = pz["Z"]
    if pz["Kind"] == "mask":
        return FuseAll([Cyl(pc[1], pc[2], pc[3], z0, z1) if pc[0] == "circle" else Prism(pc[1], z0, z1)
                        for pc in SI.MaskFootprint(x, y)])
    return Cyl(x, y, SI.Item["PlateR"], z0, z1)


def KeepInSolids():
    """{name: solid} of the keep-ins, and {name: (volume before the cuts, volume removed)}."""
    out, cutVol = {}, {}
    for k in SI.KeepIns:
        s = FuseAll([PrimShape(p) for p in k["Adds"]])
        v0 = s.Volume
        for c in k["Cuts"]:
            if c not in out:
                raise ValueError("%s cuts %s, which is not listed before it" % (k["Name"], c))
            s = s.cut(out[c])
        out[k["Name"]] = s
        cutVol[k["Name"]] = (v0, v0 - s.Volume)
    return out, cutVol


GroupOf = {k["Name"]: k.get("Group", k["Name"]) for k in SI.KeepIns}
AllowHead = {k["Name"]: (k.get("AllowHead", []), k.get("Rule", "")) for k in SI.KeepIns}


def Shared(a, b):
    if a.isNull() or b.isNull() or a.Volume <= Tol or b.Volume <= Tol:
        return 0.0                              # an empty solid (a cut that removed everything) shares nothing
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    return a.common(b).Volume


def Gap(a, b):
    try:
        return a.distToShape(b)[0]
    except Exception:
        return float("nan")


def BBText(bb):
    return "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)


# ---------------------------------------------------------------------------------------------- checks
def Main():
    out, bad, warn = [], 0, 0

    def Line(s=""):
        out.append(s)

    def Fail(s):
        nonlocal bad
        bad += 1
        Line(s + "  FAILED")

    def Warn(s):
        nonlocal warn
        warn += 1
        Line(s + ", WARNING")

    Line("Storage towers interface %s: checks (tools/build_stowage_interface.py from tools/stowage_interface.py)"
         % SI.Version)
    Line("=" * 100)
    Line()

    # ---- 1. mask and cartridge numbers against build_filter_cartridge.py
    Line("1. Mask and cartridge numbers against tools/build_filter_cartridge.py (lobe hold variant, rebuilt)")
    gen = LoadGenerator("build_filter_cartridge.py")
    p = dict(gen["P"])
    p.update(gen["LobeVariant"])
    parts, levels = gen["Build"](p)
    bare = max(parts[n].BoundBox.ZMax for n in ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1",
                                                 "EarMagnet2", "EarMagnet3") if n in parts)
    maskMaxR = max(math.hypot(v.X, v.Y) for v in parts["Mask"].Vertexes)
    e = gen["LabelEarDims"](p)
    pairs = [("ComboPitch", levels["RingFace"]), ("CartPitch", levels["StackPitch"]), ("BarePitch", bare),
             ("CartridgeBottom", levels["CartridgeBottom"]), ("MaskFrameR", p["FrameOD"] / 2),
             ("MaskEarR", p["LobeEarOuterR"]), ("MaskMaxR", maskMaxR), ("PlateR", p["PlateOD"] / 2),
             ("BallR", p["BallR"]), ("BallD", p["BallD"]), ("BallProtrusion", p["BallProtrusion"]),
             ("LabelEarR0", e["EarR0"]), ("LabelEarR1", e["EarR1"]), ("LabelEarW", e["Width"]),
             ("LabelAngle", p["LabelAngle"])]
    if not (p["MaskHold"] == "lobe" and p["LabelEar"]):
        Fail("  the lobe hold variant has no label ear")
    for key, val in pairs:
        ok = abs(SI.Item[key] - val) <= 1e-3
        txt = "  %-16s interface %9.4f  generator %9.4f" % (key, SI.Item[key], val)
        Line(txt + "  ok") if ok else Fail(txt)
    Warn("  pitches PROVISIONAL until #247 reports: bare mask %.4f, cartridge %.4f, combo %.4f" % (
        SI.Item["BarePitch"], SI.Item["CartPitch"], SI.Item["ComboPitch"]))
    Line()

    # ---- solids
    keep, cutVol = KeepInSolids()
    pay = {k: PayloadSolid(k) for k in SI.PayloadZones}
    head = HeadVolumes()
    ownerOf = {k: SI.PayloadZones[k]["Owner"] for k in pay}

    # ---- 2. keep-ins and payload zones against each other
    Line("2. Keep-ins and payload zones of different owners against each other (shared volume > %.0e mm^3)" % Tol)
    names = list(keep) + ["Payload_" + k for k in pay]
    solid = dict(keep)
    solid.update({"Payload_" + k: v for k, v in pay.items()})
    owner = {n: GroupOf[n] for n in keep}
    owner.update({"Payload_" + k: ownerOf[k] for k in pay})
    clash = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if owner[a] == owner[b]:
                continue
            v = Shared(solid[a], solid[b])
            if v > Tol:
                clash.append("%s / %s %.2f mm^3" % (a, b, v))
    if clash:
        for c in clash:
            Fail("  OVERLAP " + c)
    else:
        Line("  ok, no overlaps among %d solids" % len(names))
    for n, (v0, vc) in cutVol.items():
        if vc > Tol:
            Line("  %s: its cuts (%s) remove %.0f of %.0f mm^3, so it touches what cut it (gap 0.00 below)" % (
                n, ", ".join(c for k in SI.KeepIns if k["Name"] == n for c in k["Cuts"]), vc, v0))
    Line("  closest pairs (gap, mm):")
    gaps = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if owner[a] != owner[b]:
                bba, bbb = solid[a].BoundBox, solid[b].BoundBox
                bbe = FreeCAD.BoundBox(bba)
                bbe.enlarge(10.0)
                if bbe.intersect(bbb):
                    gaps.append((Gap(solid[a], solid[b]), a, b))
    for g, a, b in sorted(gaps)[:12]:
        Line("    %-16s %-16s %6.2f" % (a, b, g))
    Line()

    # ---- 3. inside the strip or on the lid
    Line("3. Every keep-in and payload zone inside the strip (x %.1f..%.3f, y %.1f..%.3f, z >= 0) or on the box lid "
         "(x %.1f..%.1f, y %.3f..%.3f, z >= %.3f)" % (SI.Frame["StripUseX"] + SI.Frame["StripUseY"] +
                                                       SI.Frame["LidX"] + SI.Frame["LidY"] + (SI.Frame["BoxTop"],)))
    onLid = {"PrepTowers", "CameraKeepIn", "Payload_T1", "Payload_T2"}
    for n in names:
        bb = solid[n].BoundBox
        if n in onLid:
            (x0, x1), (y0, y1), z0 = SI.Frame["LidX"], SI.Frame["LidY"], SI.Frame["BoxTop"]
            where = "on the lid"
        else:
            (x0, x1), (y0, y1), z0 = SI.Frame["StripUseX"], SI.Frame["StripUseY"], 0.0
            where = "in the strip"
        ok = (bb.XMin >= x0 - 1e-6 and bb.XMax <= x1 + 1e-6 and bb.YMin >= y0 - 1e-6 and bb.YMax <= y1 + 1e-6
              and bb.ZMin >= z0 - 1e-6)
        txt = "  %-16s %s" % (n, BBText(bb))
        Line(txt + "  " + where) if ok else Fail(txt + "  NOT " + where.upper())
    top = max(solid[n].BoundBox.ZMax for n in names if n not in onLid)
    txt = "  highest storage solid in the strip z %.3f, StorageCeiling %.1f" % (top, SI.StorageCeiling)
    Line(txt + "  ok") if top <= SI.StorageCeiling + 1e-6 else Fail(txt)
    Line()

    # ---- 4. head swept volume
    Line("4. Head swept volume (Gripper-B steps from #274, grown by %.1f) against the keep-ins and payload zones" % Grow)
    Line("   allowed by the interface: the work volume at stack K with K's payload; the inner work volume (balls, "
         "compliant pad, carried item) with K's owner, inside K's column only (K's footprint grown by %.0f)" % Grow)
    for n, (heads, rule) in AllowHead.items():
        if heads:
            Line("   and %s with %s, under the state rule: %s" % (n, ", ".join(heads), rule))
    column = {k: PayloadColumn(k) for k in pay}
    for hn in sorted(head):
        hs = head[hn]
        k = hn.split("_")[1] if "_" in hn else None
        hits, near = [], (1e9, "")
        for n in names:
            allowed = False
            probe = hs
            if k is not None:
                if n == "Payload_" + k:
                    allowed = True
                elif hn.startswith("HeadWorkInner") and owner.get(n, n) == ownerOf[k]:
                    probe = hs.cut(column[k])     # only inside stack K's own column
            if n in AllowHead and hn in AllowHead[n][0]:
                allowed = True
            v = Shared(probe, solid[n])
            if v > Tol and not allowed:
                hits.append("%s %.2f mm^3" % (n, v))
            if not allowed and v <= Tol and probe is hs:
                bbe = FreeCAD.BoundBox(hs.BoundBox)
                bbe.enlarge(20.0)
                if bbe.intersect(solid[n].BoundBox):
                    g = Gap(hs, solid[n])
                    if g < near[0]:
                        near = (g, n)
        txt = "  %-18s %s" % (hn, BBText(hs.BoundBox))
        if hits:
            Fail(txt + "  HITS " + "; ".join(hits))
        else:
            Line(txt + "  ok; nearest %s" % ("%s %.2f mm" % (near[1], near[0]) if near[0] < 1e8 else "over 20 mm"))
    Line()

    # ---- 5. faces, reach, travels
    Line("5. Faces, reach and travels")
    fmin, fmax = SI.Machine["FaceMin"], SI.Machine["RingFaceAtZ0"]
    for k, wp in SI.WorkPoses.items():
        x, y = SI.Axes[k]
        f = wp["Face"]
        ys = (y - SI.SlideY, y + SI.SlideY) if SI.SlideAt[k] else (y, y)
        okZ = fmin <= f <= fmax
        okR = (x <= SI.Machine["HeadXMax"] and ys[0] >= SI.Machine["ReachFront"] - 1e-6
               and ys[1] <= SI.Machine["ReachBack"] + 1e-6)
        X, Yf, Yb, Z = SI.MachineXYZ(x, y, f)
        txt = "  %-3s axis (%.2f, %.4f) face %.3f: machine X %.1f, Y %.1f (Y0 front) or %.1f (Y0 back), Z %.2f" % (
            k, x, y, f, X, Yf, Yb, Z)
        if okZ and okR:
            Line(txt + "  ok")
        else:
            Fail(txt + ("" if okZ else " OUT OF Z RANGE") + ("" if okR else " OUT OF REACH"))
    for k, t in SI.Transit.items():
        txt = "  transit %-5s face %.1f (machine Z %.1f), carrying %s" % (k, t["Face"], fmax - t["Face"], t["Carry"])
        Line(txt + "  ok") if fmin <= t["Face"] <= fmax else Fail(txt + " OUT OF Z RANGE")
    low = min(wp["Face"] for wp in SI.WorkPoses.values())
    Line("  lowest storage work face %.3f: Z %.2f; the legacy Z_MAX_POS %.0f allows faces down to %.1f (information)"
         % (low, fmax - low, SI.Machine["ZMaxLegacy"], SI.Machine["FaceMinLegacy"]))
    tr = SI.Travel
    Line("  travels (derived, so not checks): U %.3f = 32 bare pitches, I %.3f = 39 cartridge pitches, D pad %.3f..%.3f"
         % (tr["U"], tr["I"], tr["DPadMin"], tr["DPadMax"]))
    checks = [
        ("D holds %d >= %d layers" % (tr["DCapacity"], SI.Counts["DeviceLayers"]),
         tr["DCapacity"] >= SI.Counts["DeviceLayers"]),
        ("I travel %.1f within today's I axis travel 343 (Configuration.h)" % tr["I"], tr["I"] <= 343.0),
        ("a released cartridge's bottom falls %.2f, from %.3f to the landing %.1f" % (SI.Faces["DRelease"] - SI.Faces["DLandTop"],
                                                           SI.Faces["DRelease"], SI.Faces["DLandTop"]),
         SI.Faces["DRelease"] > SI.Faces["DLandTop"]),
    ]
    for txt, ok in checks:
        Line("  " + txt + "  ok") if ok else Fail("  " + txt)
    Line("  steps: %.3f per mm (60T GT2 on a 50:1 worm, %d steps per motor turn ASSUMED); one mask %.1f, one cartridge "
         "%.1f steps" % (SI.StepsPerMm, SI.StepsPerMotorRev, SI.AxisMap["U"]["OnePickSteps"],
                         SI.AxisMap["I"]["OnePickSteps"]))
    Line()

    # ---- 6. lid, cables, towers
    Line("6. Box lid, cable routes and prep tower mounts (control box interface #276)")
    vx, vy = SI.TopVents["X"], SI.TopVents["Y"]
    vents = Box(vx[0], vx[1], vy[0], vy[1], SI.Frame["BoxTop"], SI.Frame["BoxTop"] + 300.0)
    for n in sorted(onLid):
        v = Shared(solid[n], vents)
        g_ = Gap(solid[n], vents)
        txt = "  %-12s against the top panel's driver vents (x %.1f..%.1f, y %.1f..%.1f): gap %.2f" % (
            n, vx[0], vx[1], vy[0], vy[1], g_)
        Line(txt + "  ok") if v <= Tol else Fail(txt + "  COVERS VENTS")
    sep = Gap(keep["MotorCableRoute"], keep["SensorCableRoute"])
    txt = "  motor route to sensor route: %.1f mm apart (at least %.0f where possible)" % (sep, SI.MinRouteSeparation)
    Line(txt + "  ok") if sep >= SI.MinRouteSeparation else Warn(txt)
    for kind, entry in (("Motor", "ULM"), ("Sensor", "UL")):
        pk = SI.CableParking[kind]
        e = SI.CableEntries[entry]
        x0, x1, y0, y1, z0, z1 = pk[1:7]
        far = max(math.dist((SI.Frame["StripW"] - SI.Frame["PanelT"], e["Y"], e["Z"]), (x, y, z))
                  for x in (x0, x1) for y in (y0, y1) for z in (z0, z1))
        inRoute = Shared(Box(*pk[1:7]), keep[kind + "CableRoute"]) >= Box(*pk[1:7]).Volume - Tol
        txt = "  %s parking %s: farthest corner %.0f mm from %s's centre (pigtail %.0f), inside its route %s" % (
            kind.lower(), BBText(Box(*pk[1:7]).BoundBox), far, entry, SI.Pigtail["Length"], inRoute)
        Line(txt + "  ok") if far <= SI.Pigtail["Length"] and inRoute else Fail(txt)
    st = SI.PrepTowerStand
    foot = st["FootW"] ** 2 * st["FootT"]
    post = st["PostW"] ** 2 * (st["StandH"] - st["FootT"] - st["SeatT"])
    seat = math.pi * (st["SeatOD"] / 2) ** 2 * st["SeatT"]
    ring = math.pi * (SI.Item["PlateR"] ** 2 - (p["PlateID"] / 2) ** 2) * p["PlateT"]
    standG = (foot + post + seat - ring) * st["PetgDensity"] + ring * st["SteelDensity"]
    steel = ("Plate", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1", "EarMagnet2", "EarMagnet3")
    printed = ("Mask", "Collar", "Body")
    payG = (sum(parts[n].Volume for n in printed if n in parts) * st["PetgDensity"] +
            sum(parts[n].Volume for n in steel if n in parts) * st["SteelDensity"])
    Line("  tower stand mass, solid PETG upper bound: %.0f g (foot %.0f, post %.0f, seat %.0f cm^3; G90 ring %.0f g); "
         "armed mask %.0f g (printed parts as PETG, balls, magnets and plate as steel); %.2f kg static per tower" % (
             standG, foot / 1000, post / 1000, seat / 1000, ring * st["SteelDensity"], payG, (standG + payG) / 1000))
    for k in ("T1", "T2"):
        x, y = SI.Axes[k]
        h = st["FootW"] / 2 - st["HardPointInset"]
        pts = ", ".join("(%.1f, %.2f)" % (x + sx * h, y + sy * h) for sx in (-1, 1) for sy in (-1, 1))
        Line("  %s foot x %.1f..%.1f, y %.2f..%.2f; candidate hard points (foot corners inset %.0f): %s" % (
            k, x - st["FootW"] / 2, x + st["FootW"] / 2, y - st["FootW"] / 2, y + st["FootW"] / 2,
            st["HardPointInset"], pts))
    lx = SI.LidRing["LeftX"]
    Warn("  no candidate hard point lands on the lid ring: its left member is x %.1f..%.1f, %.1f short of the feet; "
         "the control box lead places the hard points (#276)" % (lx[0], lx[1],
                                                                 SI.Axes["T1"][0] - st["FootW"] / 2 - lx[1]))
    Warn("  box lift-out (ADR-0015, #276): nothing on the lid above z %.2f; an armed tower reaches %.3f and the camera "
         "keep-in %.1f, so both come off without tools, on hard points into the lid ring" % (
             SI.Frame["LiftClearZ"], SI.Faces["TowerPick"], keep["CameraKeepIn"].BoundBox.ZMax))
    Line("  pins CONFIRMED (#276): U STEP %d, DIR %d, ENABLE %d, U_MAX %d (beam A), U_MIN %d (beam B); I STEP %d, "
         "DIR %d, ENABLE %d; C beams B1 %d, B2 %d; D beam %d (optional)" % (
             SI.AxisMap["U"]["StepPin"], SI.AxisMap["U"]["DirPin"], SI.AxisMap["U"]["EnablePin"],
             SI.AxisMap["U"]["MaxPin"], SI.AxisMap["U"]["MinPin"], SI.AxisMap["I"]["StepPin"],
             SI.AxisMap["I"]["DirPin"], SI.AxisMap["I"]["EnablePin"], SI.BeamPins["CB1"]["Pin"],
             SI.BeamPins["CB2"]["Pin"], SI.BeamPins["DOptional"]["Pin"]))
    used = [SI.AxisMap["U"][k] for k in ("StepPin", "DirPin", "EnablePin")] +         [SI.AxisMap["I"][k] for k in ("StepPin", "DirPin", "EnablePin")] + [b["Pin"] for b in SI.BeamPins.values()]
    txt = "  storage pins distinct from each other (against the whole board: tools/check_wiring_pins.py, #276): %s" % (
        sorted(used))
    Line(txt + "  ok") if len(used) == len(set(used)) else Fail(txt)
    Line()

    # ---- warnings: open assumptions
    Line("7. Open assumptions")
    Warn("  strip left edge at machine X %.0f (StripLeftMachineX) and head X reach to x %.0f: NOT MEASURED" % (
        SI.StripLeftMachineX, SI.Machine["HeadXMax"]))
    Warn("  which end of Y is Y0 in this frame: UNMEASURED (both mappings listed in section 5)")
    Warn("  head steps from #274's body, pending its merge: the full ring at r 74.2 over F..F+24 (leg sectors are "
         "information only)")
    Warn("  Ecoflex pad drop PENDING #274: #274 says 3.8 under the ring face, #222 says 5.9; the interface carries 5.9 "
         "and treats the pad as compliant, ending at the worked item's bottom. With 5.9 it must compress %.2f on a mask "
         "(A, B, T1, T2) and %.2f on a cartridge (C, D); with 3.8 it hangs free" % (
             5.9 - SI.Item["ComboPitch"], 5.9 - SI.Item["CartPitch"]))
    Warn("  camera keep-in: PLACEHOLDER until the #240 mount study reports")
    Warn("  cable routes drawn here from #276's rules: pending the control box lead's review; the connector sizes "
         "(GX16-4, GX12) are ASSUMED from listings")
    Warn("  beam positions on the columns and the beams' NPN parts: not designed (wiring rule: %s)" % (
        SI.BeamWiring["Output"].split(":")[0]))
    Line()

    # ---- today's belt model against the interface
    Line("8. Today's tools/build_belt_elevator.py (v20261128-A) against the keep-ins and the head (13 states per tower)")
    bel = LoadGenerator("build_belt_elevator.py")
    g = bel["Layout"]()
    fixed, refs, _, _ = bel["Fixed"](g)
    libGroups = ("WormStageLib", "ShaftLib", "LoopA", "LoopB", "BracketA", "BracketB", "RefA", "RefB")
    cartGroups = ("WormStageCart", "ShaftCart", "LoopC", "LoopD", "BracketC", "BracketD", "RefC", "RefD")

    def OwnerOfPart(it):
        if it.Mover in ("A", "B") or it.Group in libGroups:
            return "LibraryTower"
        if it.Mover in ("C", "D") or it.Group in cartGroups:
            return "CartridgeTower"
        return None

    groupSolid = {}
    for n, sh in keep.items():
        grp = GroupOf[n]
        groupSolid[grp] = sh if grp not in groupSolid else groupSolid[grp].fuse(sh)
    items = [(it, "fixed", None) for it in fixed] + [(it, "ref", None) for it in refs if it.Role != "zone"]
    # the state rule of LibraryPadRise: the head works at a library column only while its pad is at or below
    padLimit = SI.Faces["S0"] - SI.Item["BarePitch"] + 1e-6
    span = g["LibPMax"] - g["LibPMin"]
    states = [("lib", s_ / 12.0) for s_ in range(13)] + [("cart", s_ / 12.0) for s_ in range(13)]
    # and the two states at the rule's limit: pad A at it, then pad B at it
    states += [("lib", (padLimit - 1e-6 - g["LibPMin"]) / span), ("lib", (g["LibK"] - padLimit + 1e-6 - g["LibPMin"]) / span)]
    for tower, t_ in states:
        mv, pads = bel["Moving"](g, tower, t_)
        for it in mv:
            items.append((it, "%s t %.4f" % (tower, t_), pads))
    outside, headHits = {}, {}
    skipped = 0
    for it, state, pads in items:
        own = OwnerOfPart(it)
        if own is None:
            continue
        sh = it.Shape
        rest = sh.cut(groupSolid[own])
        v = rest.Volume
        if v > 0.01:
            prev = outside.get(it.Name)
            if prev is None or v > prev[0]:
                outside[it.Name] = (v, state, own, rest.BoundBox)
        for hn, hs in head.items():
            k = hn.split("_")[1] if "_" in hn else None
            probe = hs
            if hn.startswith("HeadWorkInner") and k is not None and ownerOf[k] == own:
                probe = hs.cut(column[k])
            if k in ("A", "B") and pads is not None and k in pads and pads[k] > padLimit:
                skipped += 1
                continue
            if Shared(probe, sh) > Tol:
                headHits.setdefault(it.Name, set()).add(hn)
    for a_, b_ in (("CageRingA", "TubeD"), ("CageRingB", "TubeC"), ("CageRingA", "TubeC"), ("CageRingB", "TubeD")):
        sa = [it for it in refs if it.Name == a_][0].Shape
        sb = [it for it in refs if it.Name == b_][0].Shape
        v = Shared(sa, sb)
        if v > Tol:
            Warn("  %s and %s, reference parts of the merged #272 model, collide: %.1f mm^3 shared" % (a_, b_, v))
    Line("  %d part states checked (13 per tower and the two at the library state rule's limit); %d head checks skipped at library states the state rule excludes (pad K above "
         "%.3f while the head is at K)" % (len(items), skipped, padLimit))
    if outside:
        for n in sorted(outside):
            v, state, own, bb = outside[n]
            Warn("  %-24s %.2f mm^3 outside %s (%s), %s" % (n, v, own, state, BBText(bb)))
    else:
        Line("  every part inside its owner's keep-in at every state")
    if headHits:
        for n in sorted(headHits):
            Warn("  %-24s meets %s" % (n, ", ".join(sorted(headHits[n]))))
    else:
        Line("  no part meets the head's swept volume (the inner work volume at its own tower excepted)")
    Line()

    # ---- mismatch report
    Line("9. Mismatch report: today's generators against the interface (the interface keeps its value; why)")
    sto = LoadGenerator("build_mask_stowage.py")
    L = sto["L"]
    P = bel["P"]
    d = g["d"]
    rows = []

    def Row(gen_, what, theirs, ours, why):
        same = isinstance(theirs, (int, float)) and isinstance(ours, (int, float)) and abs(theirs - ours) < 1e-3
        rows.append((gen_, what, theirs, ours, "agrees" if same else why))

    # build_mask_stowage.py (#233)
    for k in ("A", "B", "C", "D", "T1", "T2"):
        src = {"A": "L2", "B": "L1"}.get(k, k)
        Row("mask_stowage", "axis %s (%s) x" % (k, src), d[src][0], SI.Axes[k][0], "")
        Row("mask_stowage", "axis %s (%s) y" % (k, src), d[src][1], SI.Axes[k][1], "")
    Row("mask_stowage", "library: fixed piles L1/L2, lowest pick face", d["LibFirst"], SI.Faces["LibFace"],
        "S3: coupled columns put every pick and place at LibFace (ADR-0023)")
    Row("mask_stowage", "library: highest pick face", d["LibFullPick"], SI.Faces["LibFace"], "as above")
    Row("mask_stowage", "library stand top (bottom mask)", L["LibStandTop"], SI.Travel["LibPadMin"],
        "S3: pad A/B travel 179.73..344.0")
    Row("mask_stowage", "C pick face", L["ColPick"], SI.Faces["CPick"], "")
    Row("mask_stowage", "C tube rim", d["ColRim"], SI.Faces["CRim"], "")
    Row("mask_stowage", "C capacity", L["ColCap"], SI.Counts["CartMax"], "")
    Row("mask_stowage", "C elevator: I-axis lead screw, rods at y +95, screw top", L["ColPick"] + L["RodTopAbovePick"],
        SI.StorageCeiling, "K1 belt drive (#272); nothing in the strip above StorageCeiling")
    Row("mask_stowage", "D rim (fixed bin)", L["SpentRim"], SI.Faces["DLandTop"],
        "S3: D is C's coupled column, landing 339.5 (#272 lane cart-d)")
    Row("mask_stowage", "D drop: eject face to the landing", L["EjectFace"] - L["SpentRim"],
        SI.Faces["DEject"] - SI.Faces["DLandTop"], "the coupled D lands its top cartridge 15.5 under the eject face (#272)")
    Row("mask_stowage", "D bore radial clearance to the plate", L["SpentClear"], P["TubeBore"] / 2 - SI.Item["PlateR"],
        "issue 275: C and D bore = plate r + 1.5")
    Row("mask_stowage", "D wall", L["SpentWall"], P["TubeWall"], "#272: D gets C's tube")
    Row("mask_stowage", "D eject face", L["EjectFace"], SI.Faces["DEject"], "")
    Row("mask_stowage", "tower seat", d["TowerTop"], SI.Faces["TowerSeat"], "")
    Row("mask_stowage", "tower pick", d["TowerPick"], SI.Faces["TowerPick"], "")
    Row("mask_stowage", "transit face for straight moves", 377.0, SI.Transit["Cross"]["Face"],
        "its ElevatorScrew (365) is gone in S3; 360 clears StorageCeiling with a combo and the margin")
    Row("mask_stowage", "head low step r (face -1.5..+19.8)", L["HeadLowR"], 74.2, "#274 legs: the full ring r 74.2 over F..F+24")
    Row("mask_stowage", "head mid step r (+19.8..+61.3)", L["HeadMidR"], 86.9,
        "#274 racks r 83.7 (+24..+50) and body r 86.9 (+50..+63.4): larger than the coarse 81")
    Row("mask_stowage", "head top step r (+61.3..+111.3)", L["HeadTopR"], 60.0, "#274 r 60.0 to +113.4")
    Row("mask_stowage", "head X reach (assumed)", L["HeadXMax"], SI.Machine["HeadXMax"], "")
    Row("mask_stowage", "head margin", L["HeadMargin"], SI.HeadMargin, "")
    # build_belt_elevator.py (#272)
    Row("belt_elevator", "S0", P["S0"], SI.Faces["S0"], "")
    Row("belt_elevator", "library ceiling", P["LibCeiling"], SI.Faces["LibCeiling"], "")
    Row("belt_elevator", "A-B transit face", P["TransitLib"], SI.Transit["AB"]["Face"], "")
    Row("belt_elevator", "C pick", P["CPick"], SI.Faces["CPick"], "")
    Row("belt_elevator", "D eject", P["DEject"], SI.Faces["DEject"], "")
    Row("belt_elevator", "D landing top", g["DLandTop"], SI.Faces["DLandTop"], "")
    Row("belt_elevator", "library pad min", g["LibPMin"], SI.Travel["LibPadMin"], "")
    Row("belt_elevator", "C pad max", g["CPMax"], SI.Travel["CPadMax"], "")
    Row("belt_elevator", "D pad min", g["CartK"] - g["CPMax"], SI.Travel["DPadMin"], "")
    Row("belt_elevator", "tube bore r - plate r", P["TubeBore"] / 2 - SI.Item["PlateR"], 1.5, "")
    Row("belt_elevator", "cartridges in C", P["NCart"], SI.Counts["CartMax"], "")
    Row("belt_elevator", "masks in the library", P["NLib"], SI.Counts["LibMax"], "")
    cage = [it for it in refs if it.Name == "CageRingA"][0].Shape.BoundBox
    Row("belt_elevator", "cage top ring (reference) x min", cage.XMin, SI.Frame["StripUseX"][0],
        "the strip ends at x 0: the ring (r 72 about x 67.5) needs a flat or a smaller radius on its -x side")
    Row("belt_elevator", "cage top ring A x max (D's tube from x 138.0)", cage.XMax, SI.LibColXMax,
        "ring A (r 72) and D's tube (r 58) have axes 128.89 apart: they collide, 1.11 mm deep in plan at z 332.5..337 "
        "(section 8); the library stops at x 136.5")
    Row("belt_elevator", "head envelope", "coarse 77.5/81/50", "#274 steps", "#274, pending its merge")
    width = max(len(r[1]) for r in rows)
    agree = [r for r in rows if r[4] == "agrees"]
    for gen_, what, theirs, ours, why in rows:
        if why == "agrees":
            continue
        if why == "":
            Fail("  %s %s: expected to agree, %r against %r" % (gen_, what, theirs, ours))
            continue
        tt = ("%.3f" % theirs) if isinstance(theirs, (int, float)) else str(theirs)
        oo = ("%.3f" % ours) if isinstance(ours, (int, float)) else str(ours)
        Line("  %-13s %-*s %12s -> %-12s %s" % (gen_, width, what, tt, oo, why))
    Line("  agree (%d): %s" % (len(agree), "; ".join("%s %s" % (r[0], r[1]) for r in agree)))
    Line()

    out.append("%d check(s) failed, %d warning(s)" % (bad, warn))
    text = "\n".join(out) + "\n"
    print(text)
    outDir = os.path.join(Root, "CAD", "Mask Stowage")
    os.makedirs(outDir, exist_ok=True)
    open(os.path.join(outDir, "StowageInterface_Checks.txt"), "w", encoding="ascii", newline="\n").write(text)

    # ---- envelope STEP: one solid per keep-in and payload zone, and the head's swept volume
    doc = FreeCAD.newDocument("StowageInterface")
    objs = []
    for n in names:
        o = doc.addObject("Part::Feature", n)
        o.Shape = solid[n]
        objs.append(o)
    o = doc.addObject("Part::Feature", "HeadSwept")
    o.Shape = FuseAll(list(head.values()))
    objs.append(o)
    doc.recompute()
    import Import
    Import.export(objs, os.path.join(outDir, "StowageInterface_Envelope.step"))
    FreeCAD.closeDocument(doc.Name)
    print("%d check(s) failed, %d warning(s); wrote %s" % (bad, warn, outDir))


Main()
