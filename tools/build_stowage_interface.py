# Builds the storage towers interface's envelope (issue 275) from tools/stowage_interface.py and checks it.
#
# Run with FreeCAD's console:  freecadcmd tools/build_stowage_interface.py
# Writes CAD/15_storage_towers/15-01_Stowage_interface_v01_envelope_ref.step (one keep-in solid per owner, the
# payload zones and the head's swept volume over every storage pose and transit) and
# CAD/15_storage_towers/15-01_Stowage_interface_v01_checks.txt (CAD group 15, docs/layout/CAD_NAMING.md). The
# interface in prose is docs/storage/INTERFACE.md.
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


def HeadPieces(part, frame, ringOff):
    """The head's steps of one part ('inner' or 'outer') and one frame ('pad' or 'ring'), grown by Grow radially
    and downward: [(piece, z0, z1, name)], z relative to the pad bottom (frame 'pad') or the ring face ('ring').
    A step that ends at the ring face ("R") ends ringOff above the pad bottom."""
    out = []
    for name, r, z0, z1, which, fr in SI.HeadSteps:
        if which == part and fr == frame:
            out.append((("circle", 0.0, 0.0, r + Grow), z0 - Grow, ringOff if z1 == "R" else z1, name))
    return out


def ItemPitch(carry):
    return SI.Item["CartPitch"] if carry == "cartridge" else SI.Item["ComboPitch"]


def CarryPieces(carry, orientationFree=False, growDown=True):
    """What the head carries, grown by Grow radially and, with growDown, downward: [(piece, z0, z1)] relative to
    the ring face. At a work pose the item rests on its stack, so it is not grown downward there."""
    g = Grow if growDown else 0.0
    if carry in ("mask", "combo"):
        z0 = -SI.Item["ComboPitch"] - g
        if orientationFree:
            return [(("circle", 0.0, 0.0, SI.Item["MaskMaxR"] + Grow), z0, 0.0)]
        return [(pc if pc[0] == "circle" else ("poly", pc[1]), z0, 0.0) for pc in SI.MaskFootprint(0.0, 0.0, Grow)]
    if carry == "cartridge":
        return [(("circle", 0.0, 0.0, SI.Item["PlateR"] + Grow), -SI.Item["CartPitch"] - g, 0.0)]
    return []


def Sweep(pieces, path, low, high, floor=None):
    """Pieces swept over a plan path while their reference (pad bottom or ring face) runs from low to high;
    floor, if given, is the lowest absolute z any piece may reach (the compliant pad on the worked item)."""
    out = []
    for pc, z0, z1 in pieces:
        za = low + z0
        if floor is not None:
            za = max(za, floor)
        out.append(PieceAlong(pc, path, za, high + z1))
    return out


def Mast(path, padLow):
    r = SI.HeadMast["R"] + Grow
    return PieceAlong(("circle", 0.0, 0.0, r), path, padLow + SI.HeadDatum["HeadTopAbovePad"], SI.HeadMast["Top"])


def Strip3(pieces):
    return [(pc, z0, z1) for pc, z0, z1, _ in pieces]


LABEL = "ring-floor union (offline)"   # section 4's pass/fail head check; not the firmware move gate


def HeadVolumes(mode, ringFloor=True):
    """{name: solid} of the head's swept volume in one ring mode (SI.HeadModes), in parts the checks treat
    differently. A mode gives the lowest and highest ring face above the pad bottom, (lo, hi). At a work pose the
    pad bottom is W - hi. With ringFloor (the interface's rule, SI.RingFloorRule) the ring face R of every
    ring-borne part is max(P + lo, W) over the worked item, where one rests under the ring (SI.RingFloorAt), because
    the item carries the ring; without it (#278's
    literal union, information) the ring-borne parts reach W - hi + lo. Head-fixed parts take the mode as given. The
    carried item rests on its stack at W. On the crossing plane the pad bottom is at PadForRing(360, Raised) or higher
    in every mode, nothing supports the ring there, and it runs from lo to hi above the pad bottom."""
    lo, hi = SI.HeadModes[mode]
    vols = {}
    cross = SI.Transit["Cross"]["Face"]
    padCross = SI.PadForRing(cross, SI.Transit["Cross"]["State"])
    for k, wp in SI.WorkPoses.items():
        x, y = SI.Axes[k]
        path = [(x, y - SI.SlideY), (x, y + SI.SlideY)] if SI.SlideAt[k] else [(x, y)]
        w = wp["Face"]
        padLow = w - hi
        # R = max(P + lo, W) on the way down to W and up again, where an item rests under the ring
        # (SI.RingFloorAt): the lowest ring face over the sweep is W, and the carried item rests on its stack there
        floored = ringFloor and k in SI.RingFloorAt
        ringLow, ringHigh = (max(padLow + lo, w) if floored else padLow + lo), padCross + hi
        worked = "cartridge" if k in ("C", "D") else "mask"
        outer = Sweep(Strip3(HeadPieces("outer", "pad", hi)), path, padLow, padCross) + [Mast(path, padLow)]
        outer += Sweep(Strip3(HeadPieces("outer", "ring", hi)), path, ringLow, ringHigh)
        # the compliant pad ends at the worked item's bottom, where it presses (section 5 reports the contact)
        inner = Sweep(Strip3(HeadPieces("inner", "pad", hi)), path, padLow, padCross, floor=w - ItemPitch(worked))
        inner += Sweep(Strip3(HeadPieces("inner", "ring", hi)), path, ringLow, ringHigh)
        # the carried item rides on the ring; where the ring is floored it rests on its stack at W
        inner += Sweep(CarryPieces(wp["Carry"], growDown=not floored), path, w if floored else ringLow, ringHigh)
        if k == "D":
            # the released cartridge falls inside D's bore, from its release (bottom DRelease, top DEject) to the
            # landing (bottom DPadMax, top DLandTop)
            inner.append(Cyl(x, y, SI.Item["PlateR"] + Grow, SI.Travel["DPadMax"] - Grow, SI.Faces["DEject"]))
        vols["HeadWorkOuter_" + k] = FuseAll(outer)
        vols["HeadWorkInner_" + k] = FuseAll(inner)
    # crossing plane: the head axis anywhere over the strip's reach band, the pad at padCross or higher, the ring
    # lo to hi above it, with an armed mask in any orientation; it covers the A to B moves too
    c = SI.CrossRegion
    path = [(c["XMin"], SI.Machine["ReachFront"]), (c["XMax"], SI.Machine["ReachFront"]),
            (c["XMax"], SI.Machine["ReachBack"]), (c["XMin"], SI.Machine["ReachBack"])]
    padTop = SI.HeadDatum["PadBottomAtZ0"]
    # the pad is not trimmed to a carried mask: empty moves cross here too
    pieces = Sweep(Strip3(HeadPieces("outer", "pad", hi) + HeadPieces("inner", "pad", hi)), path, padCross, padTop)
    pieces += Sweep(Strip3(HeadPieces("inner", "ring", hi) + HeadPieces("outer", "ring", hi)) +
                    CarryPieces("combo", True), path, padCross + lo, padTop + hi)
    vols["HeadCross"] = FuseAll(pieces + [Mast(path, padCross)])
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
        if k["Name"] in AtMembers:
            # ADDED (#442): the bars and their end angles reach the lower members' inner faces (y 0 and MemberGap)
            (x0, x1) = SI.Frame["StripUseX"]
            s = s.common(Box(x0, x1, 0.0, SI.MemberGap, -1.0, 2000.0))
        elif k["Name"] not in OnLid:
            # every strip keep-in stays 1 mm inside the strip's edges
            (x0, x1), (y0, y1) = SI.Frame["StripUseX"], SI.Frame["StripUseY"]
            s = s.common(Box(x0, x1, y0, y1, -1.0, 2000.0))
        out[k["Name"]] = s
        cutVol[k["Name"]] = (v0, v0 - s.Volume)
    return out, cutVol


OnLid = {"PrepTowers", "CameraKeepIn"}
AtMembers = {"StorageMounts"}            # ADDED (#442): from member face to member face in y (SI.MemberGap)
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
    heads = {mode: HeadVolumes(mode) for mode in SI.HeadModes}
    heads["UnionLiteral"] = HeadVolumes(SI.HeadPassFail, ringFloor=False)
    head = heads[SI.HeadPassFail]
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
        elif n in AtMembers:
            (x0, x1), (y0, y1), z0 = SI.Frame["StripUseX"], (0.0, SI.MemberGap), 0.0
            where = "in the strip between the members (y 0..MemberGap %.2f)" % SI.MemberGap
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
    Line("4. Head swept volume (Gripper-B tiers from #278, grown by %.1f) against the keep-ins and payload zones" % Grow)
    Line("   allowed by the interface: the work volume at stack K with K's payload; the inner work volume (balls, "
         "compliant pad, carried item) with K's owner, inside K's column only (K's footprint grown by %.0f)" % Grow)
    for n, (heads_, rule) in AllowHead.items():
        if heads_:
            Line("   and %s with %s, under the state rule: %s" % (n, ", ".join(heads_), rule))
    column = {k: PayloadColumn(k) for k in pay}

    def HeadCheck(hv):
        """[(head volume, its bound box, hits, (gap, nearest))] for one mode's head volumes."""
        out = []
        for hn in sorted(hv):
            hs = hv[hn]
            k = hn.split("_")[1] if "_" in hn else None
            hits, near = [], (1e9, "")
            outside = None
            if k is not None and hn.startswith("HeadWorkInner"):
                outside = hs.cut(column[k])          # only inside stack K's own column
                vin = hs.common(column[k]).Volume
                vout = 0.0 if outside.isNull() else outside.Volume
                if abs(hs.Volume - vin - vout) > max(1.0, 1e-6 * hs.Volume):
                    Fail("  %s: the cut by %s's column does not add up (%.1f = %.1f inside + %.1f outside?)" % (
                        hn, k, hs.Volume, vin, vout))
            for n in names:
                allowed = False
                probe = hs
                target = solid[n]
                if k is not None:
                    if n == "Payload_" + k:
                        allowed = True
                    elif outside is not None and owner.get(n, n) == ownerOf[k]:
                        probe = outside
                        target = solid[n].cut(column[k])   # the owner outside the column, not its material inside
                if n in AllowHead and hn in AllowHead[n][0]:
                    allowed = True
                v = Shared(probe, solid[n])
                if v > Tol and not allowed:
                    hits.append("%s %.2f mm^3" % (n, v))
                if (not allowed and v <= Tol and not probe.isNull() and probe.Volume > Tol and not target.isNull()
                        and target.Volume > Tol):
                    # an inner volume is measured to its own owner outside K's column only
                    bbe = FreeCAD.BoundBox(probe.BoundBox)
                    bbe.enlarge(20.0)
                    if bbe.intersect(target.BoundBox):
                        gv = Gap(probe, target)
                        if gv < near[0]:
                            near = (gv, n if probe is hs else n + " (outside its column)")
            out.append((hn, hs.BoundBox, hits, near))
        return out

    margins = {}
    Line("   " + SI.MoveGateNote)
    runs = [(SI.HeadPassFail, "%s: both ring states, ring-borne parts floored at the worked item's ring face "
                              "(R = max(P + lo, W)) at %s, pass or fail" % (LABEL, ", ".join(SI.RingFloorAt)), True),
            ("Seated", "seated, information; inside the %s, so it cannot hit what that clears" % LABEL, False),
            ("Raised", "raised, information; inside the %s, so it cannot hit what that clears" % LABEL, False),
            ("UnionLiteral", "#278's literal union with no floor at the worked item, information: it puts the ring "
                             "below the item it rests on", False)]
    for mode, title, gate in runs:
        lo, hi = SI.HeadModes[SI.HeadPassFail if mode == "UnionLiteral" else mode]
        Line("  %s (ring face P + %.1f to P + %.1f):" % (title, lo, hi))
        tightest = (1e9, "", "")
        for hn, bb, hits, near in HeadCheck(heads[mode]):
            margins[(mode, hn)] = "HITS" if hits else ("%.2f" % near[0] if near[0] < 1e8 else "> 20")
            txt = "    %-18s %s" % (hn, BBText(bb))
            if hits and gate:
                Fail(txt + "  HITS " + "; ".join(hits))
            elif hits:
                Line(txt + "  hits " + "; ".join(hits) + " (information)")
            else:
                Line(txt + "  ok; nearest %s" % ("%s %.2f mm" % (near[1], near[0]) if near[0] < 1e8 else "over 20 mm"))
                if near[0] < tightest[0]:
                    tightest = (near[0], hn, near[1])
        if tightest[0] < 1e8:
            Line("    tightest head margin, %s (grown by %.1f): %.2f mm, %s against %s" % (
                LABEL if gate else mode.lower(), Grow, tightest[0], tightest[1], tightest[2]))
    Line("  head margins by pose (mm, grown by %.1f; seated / raised / %s / literal union):" % (Grow, LABEL))
    for hn in sorted(head):
        Line("    %-18s %s" % (hn, " / ".join(margins[(m_, hn)] for m_ in ("Seated", "Raised", SI.HeadPassFail,
                                                                         "UnionLiteral"))))
    Line()

    # ---- 5. faces, reach, travels, the pad
    Line("5. Poses, reach, travels and the pad (pad bottom P is the datum, machine Z = %.1f - P; ring face R = P + 5.9 "
         "raised, P + 3.8 seated)" % SI.HeadDatum["PadBottomAtZ0"])
    zmax = SI.Machine["ZTravel"]
    for k, wp in SI.WorkPoses.items():
        x, y = SI.Axes[k]
        w = wp["Face"]
        ys = (y - SI.SlideY, y + SI.SlideY) if SI.SlideAt[k] else (y, y)
        okR = (x <= SI.Machine["HeadXMax"] and ys[0] >= SI.Machine["ReachFront"] - 1e-6
               and ys[1] <= SI.Machine["ReachBack"] + 1e-6)
        parts_ = []
        okZ = True
        for st_ in SI.RingStates:
            pb = SI.PadForRing(w, st_)
            z_ = SI.MachineZ(pb)
            okZ = okZ and 0.0 <= z_ <= zmax
            parts_.append("%s P %.3f Z %.2f" % (st_.lower(), pb, z_))
        X, Yf, Yb, _ = SI.MachineXYZ(x, y, w)
        txt = "  %-3s axis (%.2f, %.4f), ring face %.3f at the item: %s; machine X %.1f, Y %.1f (Y0 front) or %.1f" % (
            k, x, y, w, "; ".join(parts_), X, Yf, Yb)
        if okZ and okR:
            Line(txt + "  ok")
        else:
            Fail(txt + ("" if okZ else " OUT OF Z RANGE") + ("" if okR else " OUT OF REACH"))
    t = SI.Transit["Cross"]
    pc = SI.PadForRing(t["Face"], t["State"])
    seatedR = pc + SI.HeadDatum["RingAbovePad"]["Seated"]
    txt = "  transit plane: ring face %.1f raised, pad bottom %.1f, ring face %.1f seated at that height, machine Z %.1f" % (
        t["Face"], pc, seatedR, SI.MachineZ(pc))
    Line(txt + "  ok") if 0.0 <= SI.MachineZ(pc) <= zmax else Fail(txt + " OUT OF Z RANGE")
    lowest = min(pc, seatedR - SI.Item["ComboPitch"], seatedR - SI.Item["BallProtrusion"]) - Grow
    txt = ("  lowest head point on the transit plane, both ring states, carrying an armed mask: %.2f grown (seated, "
           "the mask's bottom), against StorageCeiling %.1f" % (lowest, SI.StorageCeiling))
    Line(txt + "  ok") if lowest >= SI.StorageCeiling else Fail(txt)
    need = SI.StorageCeiling + Grow + SI.Item["ComboPitch"] + (SI.HeadDatum["RingAbovePad"]["Raised"] -
                                                                 SI.HeadDatum["RingAbovePad"]["Seated"])
    Line("  lowest transit face that passes (information): %.2f raised, from the armed mask under a seated ring over "
         "C's top, grown; 360.0 keeps %.2f" % (need, t["Face"] - need))
    low = min(wp["Face"] for wp in SI.WorkPoses.values())
    Line("  highest machine Z at a storage pose: %.2f (raised, at T1 and T2); the legacy Z_MAX_POS %.0f (information)"
         % (SI.MachineZ(SI.PadForRing(low, "Raised")), SI.Machine["ZMaxLegacy"]))
    tc = SI.TransitCost
    d0, d1 = tc["OldFace"] - SI.Faces["LibFace"], t["Face"] - SI.Faces["LibFace"]
    t0, t1 = 2 * math.sqrt(d0 / tc["ZAccel"]), 2 * math.sqrt(d1 / tc["ZAccel"])
    vpk = tc["ZAccel"] * t1 / 2
    perTrip = 2 * (t1 - t0)
    perMove = 2 * perTrip
    txt = ("  one transit plane: each descent or ascent at A or B grows from %.3f to %.3f mm; at %.0f mm/s^2 a "
           "triangular move takes %.3f against %.3f s (peak %.1f mm/s, under %.0f): %.3f s more per descent and ascent, "
           "%.3f s per pile move (a pick and a place), %.1f s on the worst layer (%d moves) and %.1f s on the mean "
           "(%.1f), against the %.0f s window (spin plus cure less the step in flight)" % (
               d0, d1, tc["ZAccel"], t1, t0, vpk, tc["ZFeed"], perTrip, perMove, perMove * tc["MaxMovesPerLayer"],
               tc["MaxMovesPerLayer"], perMove * tc["MeanMovesPerLayer"], tc["MeanMovesPerLayer"], tc["WindowSeconds"]))
    Line(txt + "  ok") if vpk <= tc["ZFeed"] else Fail(txt + " (not triangular)")
    tr = SI.Travel
    Line("  travels (derived, so not checks): U %.3f = %d bare pitches, I %.3f = %d cartridge pitches, D pad %.3f..%.3f"
         % (tr["U"], SI.Counts["LibMax"], tr["I"], SI.Counts["CartMax"] - 1, tr["DPadMin"], tr["DPadMax"]))
    checks = [
        ("D holds %d >= %d layers" % (tr["DCapacity"], SI.Counts["DeviceLayers"]),
         tr["DCapacity"] >= SI.Counts["DeviceLayers"]),
        ("I travel %.1f within today's I axis travel 343 (Configuration.h)" % tr["I"], tr["I"] <= 343.0),
        ("a released cartridge falls %.2f (bottom %.3f to %.3f), and its bottom clears the landed cartridge's top "
         "%.1f by %.2f" % (SI.Faces["DRelease"] - SI.Travel["DPadMax"], SI.Faces["DRelease"], SI.Travel["DPadMax"],
                          SI.Faces["DLandTop"], SI.Faces["DRelease"] - SI.Faces["DLandTop"]),
         SI.Faces["DRelease"] > SI.Faces["DLandTop"]),
        # ADDED (#494, revision N): the host fill limits keep every home's free slot and the beam B check
        ("host fill limits (revision N): library %d masks in all (nA + nB) <= the beam B check's sum %d and <= HomeMax U "
         "%d; C %d <= HomeMax I %d" % (SI.LibFillMax, SI.BeamBCheckMaxSum, SI.HomeMax["U"], SI.CartFillMax,
                                       SI.HomeMax["I"]),
         SI.LibFillMax <= SI.BeamBCheckMaxSum and SI.LibFillMax <= SI.HomeMax["U"]
         and SI.CartFillMax <= SI.HomeMax["I"]),
    ]
    # ADDED (#494, revision N): at every library home pose within the fill limit, beam B's trip lies past u by more
    # than both beams' bands, so B reads clear when U homes (the least gap over every nA + nB <= LibFillMax)
    gB = min((SI.HomeU(a) - SI.BeamBTripU(b), a, b) for a in range(0, SI.HomeMax["U"] + 1)
             for b in range(0, SI.LibFillMax + 1) if a + b <= SI.LibFillMax)
    checks.append(("library home poses within the fill limit: beam B's trip lies at least %.3f past u (nA %d, nB %d), "
                   "over both beams' bands %.2f" % (gB[0], gB[1], gB[2], 2 * SI.BeamHalfBand),
                   gB[0] > 2 * SI.BeamHalfBand))
    for txt, ok in checks:
        Line("  " + txt + "  ok") if ok else Fail("  " + txt)
    Line("  steps: %.3f per mm (%dT GT2 on a 50:1 worm, %d steps per motor turn, 1/4 step: owner 2026-12-05, #393); "
         "one mask %.1f, one cartridge %.1f steps; U and I capped at %.0f mm/s, %.0f steps/s (firmware #393)" % (
             SI.StepsPerMm, SI.DriveTeeth, SI.StepsPerMotorRev, SI.AxisMap["U"]["OnePickSteps"],
             SI.AxisMap["I"]["OnePickSteps"], SI.MaxTowerFeed, SI.MaxTowerStepRate))
    lt = SI.LayerTime
    Line("  layer time at %d masks (the v4 capacity study's simulation, U at %.0f mm/s): mean %.0f s, p95 %.0f s, worst %.0f s "
         "against the %.0f s window; %s layers over it (information)" % (lt["Masks"], lt["UFeed"], lt["MeanS"], lt["P95S"],
                                                                         lt["MaxS"], tc["WindowSeconds"], lt["OverWindow"]))
    # the pad (r 40, ungrown) against every surface under it, at every pose, in both ring states
    Line("  pad bottom against what lies under it (within r 40; gap > 0 clear, < 0 the pad presses that far):")
    maskNames = ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1", "EarMagnet2", "EarMagnet3", "LabelTag")
    cartNames = ("Collar", "Body", "Plate", "Filter", "CntFilm")
    label = {"Mask": "stencil", "CntFilm": "CNT film", "Filter": "filter", "Body": "cartridge body",
             "Collar": "collar", "Plate": "plate"}

    def Placed(names, top):
        """Parts in the combo frame, moved so that their ring face (combo pitch above the mask bottom) is at top."""
        out = []
        for n in names:
            if n in parts:
                sh = parts[n].copy()
                sh.translate(V(0, 0, top - levels["RingFace"]))
                out.append((n, sh))
        return out

    seatTop = SI.Faces["TowerSeat"]
    seatSolid = Cyl(0.0, 0.0, SI.PrepTowerStand["SeatOD"] / 2, seatTop - SI.PrepTowerStand["SeatT"], seatTop)
    # the towers' pads under the last item (build_belt_elevator.py: library pad ring r 47..58 and pad C disc r 54,
    # both 6 thick); their tops sit at the last item's bottom
    bel = LoadGenerator("build_belt_elevator.py")
    bp = bel["P"]
    libPadTop = SI.Faces["LibFace"] - SI.Item["ComboPitch"]
    libPad = Cyl(0.0, 0.0, bp["LibPadR1"], libPadTop - bp["PadT"], libPadTop).cut(
        Cyl(0.0, 0.0, bp["LibPadR0"], libPadTop - bp["PadT"] - 1.0, libPadTop + 1.0))
    cPadTop = SI.Travel["CPadMax"]
    cPad = Cyl(0.0, 0.0, bp["CartPadR"], cPadTop - bp["PadT"], cPadTop)
    dLand = Cyl(0.0, 0.0, SI.Item["PlateR"] + 1.0, SI.Faces["DLandTop"] - 1.0, SI.Faces["DLandTop"])
    cases = [
        ("A, B: top bare mask, a mask under it", SI.Faces["LibFace"],
         [("worked " + n, sh) for n, sh in Placed(maskNames, SI.Faces["LibFace"])] +
         [("next " + n, sh) for n, sh in Placed(maskNames, SI.Faces["LibFace"] - SI.Item["BarePitch"])]),
        ("T1, T2: bare mask on the seat", SI.Faces["TowerPick"],
         [("worked " + n, sh) for n, sh in Placed(maskNames, SI.Faces["TowerPick"])] + [("seat", seatSolid)]),
        ("T1, T2: armed mask on the seat", SI.Faces["TowerPick"],
         [("worked " + n, sh) for n, sh in Placed(maskNames + cartNames, SI.Faces["TowerPick"])] + [("seat", seatSolid)]),
        ("A, B: the last mask, on the library pad", SI.Faces["LibFace"],
         [("worked " + n, sh) for n, sh in Placed(maskNames, SI.Faces["LibFace"])] + [("library pad", libPad)]),
        ("C: top cartridge, a cartridge under it", SI.Faces["CPick"],
         [("worked " + n, sh) for n, sh in Placed(cartNames, SI.Faces["CPick"])] +
         [("next " + n, sh) for n, sh in Placed(cartNames, SI.Faces["CPick"] - SI.Item["CartPitch"])]),
        ("C: the last cartridge, on pad C", SI.Faces["CPick"],
         [("worked " + n, sh) for n, sh in Placed(cartNames, SI.Faces["CPick"])] + [("pad C", cPad)]),
        ("D: the held spent cartridge at the eject", SI.Faces["DEject"],
         [("worked " + n, sh) for n, sh in Placed(cartNames, SI.Faces["DEject"])] + [("D landing", dLand)]),
    ]
    padFind = {}

    def Nice(what):
        if what in ("seat", "library pad", "pad C", "D landing", "-"):
            return {"seat": "seat top", "-": "nothing within 30 mm"}.get(what, what + " top")
        base = what.split(" ", 1)[-1]
        return what.split(" ", 1)[0] + " " + label.get(base, base)

    def PadUnder(solids, pb, w, r):
        """[(gap, name)] of what lies under a pad of radius r with its bottom at pb, nearest first."""
        probe = Cyl(0.0, 0.0, r, pb - 30.0, w)
        res = []
        for n, sh in solids:
            c_ = sh.common(probe)
            if c_.Volume > 1e-6:
                res.append((pb - c_.BoundBox.ZMax, n))
        return sorted(res)

    padR = [st[1] for st in SI.HeadSteps if st[0] == "Pad"][0]
    if abs(SI.PadBore["PadR"] - padR) > 1e-9:
        Fail("  PadBore PadR %.2f is not the head's pad r %.2f (HeadSteps)" % (SI.PadBore["PadR"], padR))
    for title, w, solids in cases:
        for st_ in SI.RingStates:
            pb = SI.PadForRing(w, st_)
            res = PadUnder(solids, pb, w, padR)
            gap, what = res[0] if res else (float("inf"), "-")
            nice = Nice(what)
            fragile = [label.get(n.split(" ", 1)[-1], "") for g_, n in res if g_ < 0 and n.split(" ", 1)[-1] in
                       ("Mask", "CntFilm", "Filter")]
            padFind[(title, st_)] = (gap, nice)
            txt = "    %-42s %-6s P %.3f: nearest %s, gap %.2f%s" % (
                title, st_.lower(), pb, nice, gap, ("; presses on " + ", ".join(sorted(set(fragile)))) if fragile else "")
            Warn(txt) if gap < 0 else Line(txt)
    # the body-bore fix: with the bore at r 41 (#281) the pad (r 40) passes through it; what does it meet then?
    Line("  with the bore fix of r %.1f (#%d; the pad stays r %.1f), at the cartridge poses (information):" % (
        SI.PadBore["FixR"], SI.PadBore["FixIssue"], SI.PadBore["PadR"]))
    for title, w, solids in cases:
        if not any(n.endswith(("Body", "pad C", "D landing")) for n, _ in solids):
            continue
        for st_ in SI.RingStates:
            pb = SI.PadForRing(w, st_)
            # the body drops out (its bore is then wider than the pad); the collar's bore is r 45.3
            res = [rv for rv in PadUnder(solids, pb, w, SI.PadBore["PadR"]) if not rv[1].endswith("Body")]
            gap, what = res[0] if res else (float("inf"), "-")
            txt = "    %-42s %-6s P %.3f: nearest %s, gap %.2f" % (title, st_.lower(), pb, Nice(what), gap)
            Warn(txt) if gap < 0 else Line(txt)
    under = seatTop - SI.PadForRing(SI.Faces["TowerPick"], "Raised")
    Line("  the seat alone: the raised pad bottom at a tower is %.2f below the seat top, the seated one %.2f above it. "
         "A relief would be radius 42 (pad 40 + 2) and %.2f deep (+ 1.5), but the mask's stencil lies on the seat over "
         "it, so the pad reaches the stencil first (lines above): a relief would let the stencil bow, not protect it "
         "(REJECTED, storage lead)" % (under, -(seatTop - SI.PadForRing(SI.Faces["TowerPick"], "Seated")),
                                           under + 1.5))
    body = parts["Body"]
    lo_, hi_ = 0.0, 60.0
    for _ in range(30):
        mid = (lo_ + hi_) / 2
        if body.common(Cyl(0.0, 0.0, mid, -5.0, 15.0)).Volume > 1e-6:
            hi_ = mid
        else:
            lo_ = mid
    txt = "  the cartridge body's bore r %.2f against the minimum r %.1f (pad r %.1f + 0.5)" % (
        lo_, SI.PadBore["MinR"], SI.PadBore["PadR"])
    if lo_ >= SI.PadBore["MinR"] - 1e-6:
        Line(txt + "  ok")
    else:
        Warn(txt + ": known, closes with #%d (bore r %.1f)" % (SI.PadBore["FixIssue"], SI.PadBore["FixR"]))
    Line("  the cartridge body's bore is r %.2f, under the pad's r 40: the pad lands on the body's top rim (%.3f under "
         "the ring face) at every cartridge and armed-mask pose, in both ring states (head lead, #274)" % (
             lo_, levels["RingFace"] - body.BoundBox.ZMax))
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
    cs = SI.CloseRouteStretch
    # the length of the U motor cable's path (its route's centerline: along the band, then up the drop to the motor)
    # that runs within NearGap of the sensor route's keep-in, sampled every mm
    # revision C (#300): the U motor cable's whole path (SI.CablePaths), motor to ULM
    poly = SI.CablePaths["U"]["Points"]
    near = 0.0
    for (ax, ay, az), (bx, by, bz) in zip(poly[:-1], poly[1:]):
        seg = math.dist((ax, ay, az), (bx, by, bz))
        n_ = max(1, int(seg))
        for i in range(n_):
            f0 = (i + 0.5) / n_
            pt = Part.Vertex(V(ax + (bx - ax) * f0, ay + (by - ay) * f0, az + (bz - az) * f0))
            if pt.distToShape(keep["SensorCableRoute"])[0] < cs["NearGap"]:
                near += seg / n_
    txt = ("  motor route to sensor route: %.1f mm apart at the closest (rule: at least %.0f; %s); the U motor cable's path "
           "runs within %.0f mm of the sensor route for %.0f mm (limit %.0f)" % (
               sep, SI.CloseRouteMin, cs["Shield"], cs["NearGap"], near, cs["MaxNearLength"]))
    Line(txt + "  ok") if near < cs["MaxNearLength"] else Warn(txt + ": OVER THE LIMIT, reported to the storage lead")
    # the routes cut the cartridge keep-in, so check them here against C's and D's columns, uncut, where the tubes stand
    for key in ("C", "D"):
        cx, cy = SI.Axes[key]
        # revision B: each column at its own keep-in top (C to its rim + 1.5, D to its landing top + 0.5)
        tz0 = {"C": 140.0, "D": 133.5}[key]          # revision C (#300): D's tube starts at z 133.5
        col = Cyl(cx, cy, SI.CartColR, tz0, SI.Faces["CRim"] + 1.5 if key == "C" else SI.Faces["DLandTop"] + 0.5)
        for rn in ("MotorCableRoute", "SensorCableRoute"):
            v, g_ = Shared(keep[rn], col), Gap(keep[rn], col)
            txt = "  %s against %s's column (r %.1f, z %.1f up, uncut): gap %.2f" % (rn, key, SI.CartColR, tz0, g_)
            Line(txt + "  ok") if v <= Tol and g_ >= 1.0 - 1e-6 else Fail(txt + ("  OVERLAP %.1f mm^3" % v if v > Tol else
                                                                              "  UNDER 1 MM"))
    ul = SI.CableEntries["UL"]
    # revision B: C's riser is the piece north of y 170, D's cable the piece south of it (each measured alone)
    reach = keep["SensorCableRoute"].common(Box(240.0, 257.525, 170.0, ul["Y"] + SI.GrommetHole / 2,
                                                ul["Z"] - SI.GrommetHole / 2, ul["Z"] + SI.GrommetHole / 2))
    bb = reach.BoundBox if reach.Volume > Tol else None
    txt = "  sensor route at UL's hole (y %.1f..%.1f, z %.1f..%.1f): it reaches y %s" % (
        ul["Y"] - SI.GrommetHole / 2, ul["Y"] + SI.GrommetHole / 2, ul["Z"] - SI.GrommetHole / 2,
        ul["Z"] + SI.GrommetHole / 2, ("%.1f..%.1f, %.1f mm of the hole's width" % (bb.YMin, bb.YMax,
                                                                                   bb.YMax - max(bb.YMin, ul["Y"] - SI.GrommetHole / 2)))
        if bb else "none")
    # revision B (#282): C's riser carries two 5 mm cables side by side (10 mm); D's cable leaves the cartridge spine
    # through a slot in its +x face just in front of UL's hole and bends into it across the gap to the panel
    # C's riser carries two 5 mm cables side by side: 11 mm with 1 mm of play
    Line(txt + "  ok") if bb and bb.YMax - max(bb.YMin, ul["Y"] - SI.GrommetHole / 2) >= 11.0 - 1e-6 else Fail(txt)
    # D's cable comes down C's riser from over the idler head: the riser must run above UL's hole to meet it
    over = keep["SensorCableRoute"].common(Box(240.0, 257.525, 170.0, ul["Y"] + SI.GrommetHole / 2,
                                               ul["Z"] + SI.GrommetHole / 2, 400.0))
    top = over.BoundBox.ZMax if over.Volume > Tol else 0.0
    txt = "  D's beam cable: C's riser runs from UL's hole up to z %.1f, where the route over the idler head joins it" % top
    Line(txt + "  ok") if top >= 341.5 else Fail(txt)
    # hand paths to the connector parks: clear of every keep-in and payload but the park and route they serve
    for pn, prim in SI.AccessPaths.items():
        hp = PrimShape(prim)
        hits = [(n, Shared(hp, solid[n])) for n in names if owner[n] != "CableRoutes" and Shared(hp, solid[n]) > Tol]
        near = min(((Gap(hp, solid[n]), n) for n in names if owner[n] != "CableRoutes"), default=(float("nan"), "-"))
        txt = "  hand path to %s (%.0f x %.0f from above, %s): nearest tower solid %s %.2f" % (
            pn, SI.HandSection, SI.HandSection, BBText(hp.BoundBox), near[1], near[0])
        Line(txt + "  ok") if not hits else Fail(txt + "  HITS " + ", ".join("%s %.0f" % h for h in hits))
    # revision B (#282): inside the box's slide band, rigid owners' keep-ins at x <= RigidX and cable routes at x <=
    # FlexX (the motor connector park is the operating volume; its halves are stowed at a lift-out, OperatingRules)
    sb = SI.SlideBand
    band = Box(sb["RigidX"], 400.0, -10.0, 600.0, sb["FloorZ1"], sb["Z1"])
    for n in names:
        if n in onLid or n.startswith("Payload_") or n == "MotorConnectorPark":
            continue
        lim = sb["FlexX"] if owner[n] == "CableRoutes" and n != "StowPoint" else sb["RigidX"]
        c_ = solid[n].common(band)
        if c_.Volume <= Tol:
            continue
        xm = c_.BoundBox.XMax
        txt = "  slide band z %.3f..%.3f: %-18s reaches x %.3f (limit %.1f, %s)" % (
            sb["FloorZ1"], sb["Z1"], n, xm, lim, "route" if owner[n] == "CableRoutes" else "rigid")
        Line(txt + "  ok") if xm <= lim + 1e-6 else Fail(txt)
    Line("  route rule in the slide band: " + SI.RouteRule)
    for grp_, what_ in SI.AllowedInGroupOverlaps.items():
        Line("  allowed inside the %s group only: %s" % (grp_, what_))
    # revision B: the I motor cable's path (IMotorRoute: along the motor's +y face at the motor axis, down to the table,
    # north on the table to the ULM riser, up to ULM) against every sensor route piece
    ipoly = SI.CablePaths["I"]["Points"]          # revision C (#300): from SI.CablePaths
    inear, imin = 0.0, 1e9
    for (ax, ay, az), (bx, by, bz) in zip(ipoly[:-1], ipoly[1:]):
        seg = math.dist((ax, ay, az), (bx, by, bz))
        n_ = max(1, int(seg))
        for i in range(n_):
            f0 = (i + 0.5) / n_
            pt = Part.Vertex(V(ax + (bx - ax) * f0, ay + (by - ay) * f0, az + (bz - az) * f0))
            d_ = pt.distToShape(keep["SensorCableRoute"])[0]
            imin = min(imin, d_)
            if d_ < cs["NearGap"]:
                inear += seg / n_
    txt = ("  the I motor cable's centreline path runs within %.0f mm of the sensor route for %.0f mm (limit %.0f); nearest "
           "%.1f mm" % (cs["NearGap"], inear, cs["MaxNearLength"], imin))
    Line(txt + "  ok") if inear < cs["MaxNearLength"] else Fail(txt)
    # the U motor cable, box-based the same way (the method the control box lead applies; the centreline figure above
    # is information): its route's pieces in order, each sliced every 1 mm along the cable's direction
    mAdds = [p_ for p_ in SI.KeepIns if p_["Name"] == "MotorCableRoute"][0]["Adds"]

    def NearAlong(prim, axis):
        """1 mm slices of a box primitive along axis (0 x, 1 y, 2 z): (near length, nearest gap, where)."""
        lo_, hi_ = prim[1 + 2 * axis], prim[2 + 2 * axis]
        n_, m_, w_ = 0.0, 1e9, None
        v_ = lo_
        while v_ < hi_ - 1e-6:
            c_ = list(prim[1:7])
            c_[2 * axis], c_[2 * axis + 1] = v_, min(v_ + 1.0, hi_)
            d_ = Box(*c_).distToShape(keep["SensorCableRoute"])[0]
            if d_ < m_:
                m_, w_ = d_, v_
            if d_ < cs["NearGap"]:
                n_ += c_[2 * axis + 1] - v_
            v_ += 1.0
        return n_, m_, w_

    # drop (z), band (x), left-edge duct (y), back channel (x), ULM riser below and above FloorZ1 (z); the I motor
    # pieces come first in MotorCableRoute (SI.IMotorRoute)
    uAdds = mAdds[len(SI.IMotorRoute):]
    if len(uAdds) != 6:
        raise ValueError("MotorCableRoute: expected 6 U motor pieces after IMotorRoute, found %d" % len(uAdds))
    uPieces = [("drop", uAdds[1], 2), ("band", uAdds[0], 0), ("duct", uAdds[2], 1), ("back channel", uAdds[3], 0),
               ("ULM riser", uAdds[4], 2), ("ULM riser", uAdds[5], 2)]
    unear, umin, uwhat = 0.0, 1e9, ""
    for nm_, prim_, ax_ in uPieces:
        n_, m_, w_ = NearAlong(prim_, ax_)
        unear += n_
        if m_ < umin:
            umin, uwhat = m_, "%s at %s %.0f" % (nm_, "xyz"[ax_], w_)
    txt = ("  the U motor route's boxes (drop, band, duct, back channel, ULM riser), worst position in each: within %.0f mm "
           "of the sensor route for %.0f mm (limit %.0f); nearest %.1f mm (%s); nowhere closer than %.0f mm" % (
               cs["NearGap"], unear, cs["MaxNearLength"], umin, uwhat, SI.CloseRouteMin))
    Line(txt + "  ok") if unear < cs["MaxNearLength"] and umin >= SI.CloseRouteMin else Fail(txt)
    # revision B (#282, control box lead on #277): the I motor cable on the floor (SI.IMotorRoute), box-based the same
    # way: each piece sliced every 1 mm along the direction the cable runs in it, a slice near if any point of it is
    # within NearGap of SensorCableRoute; enforced: under MaxNearLength and nowhere closer than CloseRouteMin
    iNames = [pc_[0] for pc_ in SI.IMotorRoute]
    inearB, iminB, iwhat = 0.0, 1e9, ""
    parts_ = []
    for nm_, prim_, ax_ in SI.IMotorRoute:
        n_, m_, w_ = NearAlong(prim_, ax_)
        inearB += n_
        parts_.append("%s %.0f" % (nm_, n_))
        if m_ < iminB:
            iminB, iwhat = m_, "%s at %s %.0f" % (nm_, "xyz"[ax_], w_)
    txt = ("  the I motor route's boxes (%s), worst position in each: within %.0f mm of the sensor route for %.0f mm "
           "(%s; limit %.0f); nearest %.1f mm (%s); nowhere closer than %.0f mm" % (
               ", ".join(iNames), cs["NearGap"], inearB, ", ".join(parts_), cs["MaxNearLength"], iminB, iwhat,
               SI.CloseRouteMin))
    Line(txt + "  ok") if inearB < cs["MaxNearLength"] and iminB >= SI.CloseRouteMin else Fail(txt)
    # the I route's floor piece: top under FloorZ1 and x inside the box slide line (checked); the tie mounts are
    # information (not modelled: the count that keeps them at most RouteTieMax apart)
    fl_ = [pc_[1] for pc_ in SI.IMotorRoute if pc_[0] == "floor run"][0]
    txt = "  the I motor floor run: top z %.1f (FloorZ1 %.3f), x to %.3f (slide line %.3f)" % (
        fl_[6], SI.SlideBand["FloorZ1"], fl_[2], SI.Frame["BoxLeft"] - SI.BoxSlideClear)
    Line(txt + "  ok") if (fl_[6] <= SI.SlideBand["FloorZ1"] and
                           fl_[2] <= SI.Frame["BoxLeft"] - SI.BoxSlideClear + 1e-6) else Fail(txt)
    # revision C (#300): the tie spacing along every cable path (SI.CablePaths, SI.CableTies), the drops included: each
    # tie is projected onto its path (it must lie within TieOffPath of it), and the free length between neighbouring
    # ties, and from each end (the anchor at the strip end, the grommet at the box) to the nearest tie, must be at most
    # RouteTieMax. A stretch inside a closed tube (Conduit) counts as held. build_belt_elevator.py checks that every tie
    # point sits on a modelled support
    TieOffPath = 8.0
    for pn_, path_ in SI.CablePaths.items():
        pts_ = path_["Points"]
        cum_ = [0.0]
        for a_, b_ in zip(pts_[:-1], pts_[1:]):
            cum_.append(cum_[-1] + math.dist(a_, b_))
        total_ = cum_[-1]

        def Project(p_):
            best_ = (1e9, 0.0)
            for i_, (a_, b_) in enumerate(zip(pts_[:-1], pts_[1:])):
                ab_ = [b_[k_] - a_[k_] for k_ in range(3)]
                l2_ = sum(v_ * v_ for v_ in ab_)
                t_ = 0.0 if l2_ == 0 else max(0.0, min(1.0, sum((p_[k_] - a_[k_]) * ab_[k_] for k_ in range(3)) / l2_))
                q_ = [a_[k_] + t_ * ab_[k_] for k_ in range(3)]
                d_ = math.dist(p_, q_)
                if d_ < best_[0]:
                    best_ = (d_, cum_[i_] + t_ * math.sqrt(l2_))
            return best_

        held_ = [(cum_[i_], cum_[j_]) for i_, j_ in path_["Conduit"]]
        marks_ = [(0.0, "anchor"), (total_, "grommet " + path_["Entry"])]
        off_ = []
        for tn_, tp_, sup_ in SI.CableTies[pn_]:
            d_, s_ = Project(tp_)
            marks_.append((s_, tn_))
            if d_ > TieOffPath:
                off_.append("%s %.1f off the path" % (tn_, d_))
        for a_, b_ in held_:
            marks_ += [(a_, "conduit start"), (b_, "conduit end")]
        marks_.sort()
        gaps_ = []
        for (sa_, na_), (sb_, nb_) in zip(marks_[:-1], marks_[1:]):
            if any(a_ - 1e-6 <= sa_ and sb_ <= b_ + 1e-6 for a_, b_ in held_):
                continue
            gaps_.append((sb_ - sa_, na_, nb_))
        gmax_ = max(gaps_)
        txt = ("  ties along the %s cable (%s to %s, %.0f mm%s): %d ties, largest free length %.1f mm (%s to %s), limit "
               "%.0f" % (pn_, path_["Anchor"], path_["Entry"], total_,
                         "; %.0f mm in a conduit" % sum(b_ - a_ for a_, b_ in held_) if held_ else "",
                         len(SI.CableTies[pn_]), gmax_[0], gmax_[1], gmax_[2], SI.RouteTieMax))
        if off_:
            Fail(txt + "; ties off the path: " + ", ".join(off_))
        elif gmax_[0] <= SI.RouteTieMax + 1e-6:
            Line(txt + "  ok")
        else:
            Fail(txt)
    nBase_ = [t_[0] for v_ in SI.CableTies.values() for t_ in v_ if t_[2] == "base"]
    nBar_ = sum(1 for v_ in SI.CableTies.values() for t_ in v_ if t_[2] in ("BarL", "BarM"))
    Line("  tie hardware (#442: nothing screws into the bench): %d tie bases (%.0f x %.0f x %.0f, ASSUMED), %d screwed "
         "into a sole (%s, M3 tapped in it) and %d on their adhesive pads on the bench; %d T-slot tie mounts in the bars' "
         "top slots; the riser tie post (x %.0f..%.0f, y %.0f..%.0f, to z %.0f, not to be built: #390 removes it); in "
         "the storage BoM; the I motor floor run, %.0f mm long, is %.1f wide (revision B: 7.5)"
         % (len(nBase_), SI.TieBase["W"], SI.TieBase["L"], SI.TieBase["H"],
            sum(1 for n_ in nBase_ if n_ in SI.TieBaseOnPlate), ", ".join(sorted(SI.TieBaseOnPlate)),
            sum(1 for n_ in nBase_ if n_ not in SI.TieBaseOnPlate), nBar_,
            SI.RiserTiePost["PostX"][0], SI.RiserTiePost["PostX"][1],
            SI.RiserTiePost["PostY"][0], SI.RiserTiePost["PostY"][1], SI.RiserTiePost["Top"], fl_[4] - fl_[3],
            fl_[2] - fl_[1]))
    # crossings (control box lead, #277): wherever a motor route piece shares a point with a sensor route piece, the
    # two must run along different horizontal axes (a crossing at about 90 deg) and the motor piece must not run along
    # the sensor piece; a sensor piece runs along its longest side
    sPieces = [p_ for p_ in SI.KeepIns if p_["Name"] == "SensorCableRoute"][0]["Adds"]
    allM = [("I " + nm_, prim_, ax_) for nm_, prim_, ax_ in SI.IMotorRoute] + [
        ("U " + nm_, prim_, ax_) for nm_, prim_, ax_ in uPieces]
    crossings, bad_ = [], []
    for mn_, mp_, ma_ in allM:
        for sp_ in sPieces:
            if Box(*mp_[1:7]).distToShape(Box(*sp_[1:7]))[0] > 1e-6:
                continue
            ext_ = [sp_[2] - sp_[1], sp_[4] - sp_[3], sp_[6] - sp_[5]]
            sa_ = ext_.index(max(ext_))
            crossings.append("%s (along %s) with the sensor piece %s (along %s)" % (
                mn_, "xyz"[ma_], BBText(Box(*sp_[1:7]).BoundBox), "xyz"[sa_]))
            if ma_ == sa_:
                bad_.append(crossings[-1])
    gapMS = min(Box(*mp_[1:7]).distToShape(Box(*sp_[1:7]))[0] for _, mp_, _ in allM for sp_ in sPieces)
    txt = "  motor routes crossing sensor routes: %s; %s" % (
        "; ".join(crossings) if crossings else "none (the pieces' nearest approach %.1f mm)" % gapMS, SI.CrossingRule)
    Line(txt + "  ok") if not bad_ else Fail(txt + "  NOT A 90 DEG CROSSING: " + "; ".join(bad_))
    # revision C (#300, control box lead): every place where a motor route piece and a sensor route piece overlap in
    # plan, whatever their heights (one passing under the other), listed with the angle between their runs: 90 deg when
    # they run along different axes (a vertical drop over a floor band counts as 90), 0 when along the same axis (fails)
    pc_, pbad_ = [], []
    for mn_, mp_, ma_ in allM:
        for sp_ in sPieces:
            ox_ = min(mp_[2], sp_[2]) - max(mp_[1], sp_[1])
            oy_ = min(mp_[4], sp_[4]) - max(mp_[3], sp_[3])
            if ox_ <= 1e-6 or oy_ <= 1e-6:
                continue
            ext_ = [sp_[2] - sp_[1], sp_[4] - sp_[3], sp_[6] - sp_[5]]
            sa_ = ext_.index(max(ext_))
            ang_ = 0 if ma_ == sa_ else 90
            pc_.append("%s (along %s, z %.0f..%.0f) over or under the sensor piece %s (along %s): %d deg" % (
                mn_, "xyz"[ma_], mp_[5], mp_[6], BBText(Box(*sp_[1:7]).BoundBox), "xyz"[sa_], ang_))
            if ang_ == 0:
                pbad_.append(pc_[-1])
    txt = ("  motor and sensor routes overlapping in plan (one passing over the other), with the angle between their runs:"
           " %s" % ("; ".join(pc_) if pc_ else "none: no motor route piece passes over or under a sensor route piece, the "
                    "library beam band's jog (x 180..194.5) and its run under the cartridge worm motor included (the motor "
                    "is a tower part, z >= 51.85, not a route)"))
    Line(txt + "  ok") if not pbad_ else Fail(txt + "  PARALLEL: " + "; ".join(pbad_))
    # revision C (#300, control box lead): a tie base (SI.TieBase, its size one named value, ASSUMED until the part is
    # chosen) with its 5 mm cable on top must keep a motor cable CloseRouteMin from every sensor route and a sensor cable
    # CloseRouteMin from every motor route; rerun with the real part's size once it is chosen
    tb_ = SI.TieBase
    tworst_, tfail_ = (1e9, ""), []
    for pn_, ties_ in SI.CableTies.items():
        other_ = keep["SensorCableRoute"] if pn_ in ("U", "I") else keep["MotorCableRoute"]
        for tn_, (tx_, ty_, tz_), sup_ in ties_:
            if sup_ != "base":
                continue
            z0_ = SI.TieBaseOnPlate.get(tn_, 0.0)
            b_ = Box(tx_ - tb_["W"] / 2, tx_ + tb_["W"] / 2, ty_ - tb_["L"] / 2, ty_ + tb_["L"] / 2, z0_,
                     z0_ + tb_["H"] + 5.0)
            d_ = b_.distToShape(other_)[0]
            if d_ < tworst_[0]:
                tworst_ = (d_, "%s %s" % (pn_, tn_))
            if d_ < SI.CloseRouteMin - 1e-6:
                tfail_.append("%s %s %.1f" % (pn_, tn_, d_))
    txt = ("  tie bases (%.0f x %.0f x %.0f, ASSUMED) with a 5 mm cable on top, to the other kind's route: nearest %.1f mm (%s), "
           "rule at least %.0f" % (tb_["W"], tb_["L"], tb_["H"], tworst_[0], tworst_[1], SI.CloseRouteMin))
    Line(txt + "  ok") if not tfail_ else Fail(txt + "  UNDER: " + ", ".join(tfail_))
    Line("  shields: " + SI.ShieldRule)
    # the box's slide path: every strip keep-in at least BoxSlideClear inside the left panel's screw-head line
    line = SI.Frame["BoxLeft"] - SI.BoxSlideClear
    worst = max((solid[n].BoundBox.XMax, n) for n in names if n not in onLid)
    txt = "  box slide path: every strip keep-in ends by x %.3f (screw-head line %.3f less %.1f); the largest is %s at %.3f" % (
        line, SI.Frame["BoxLeft"], SI.BoxSlideClear, worst[1], worst[0])
    Line(txt + "  ok") if worst[0] <= line + 1e-6 else Fail(txt)
    for key, e in SI.CableEntries.items():
        if "left" not in e["Wall"]:
            continue
        txt = "  %s on the box's %s wall opens into the strip at y %.1f..%.1f, z %.1f..%.1f" % (
            key, e["Wall"], e["Y"] - SI.GrommetHole / 2, e["Y"] + SI.GrommetHole / 2, e["Z"] - SI.GrommetHole / 2,
            e["Z"] + SI.GrommetHole / 2)
        if key in SI.StripEntries:
            Line(txt + ": allowed  ok")
        else:
            Fail(txt + ": only UL and ULM may (#276, #277)")
    Line("  P-UL: inside the box, no strip volume (#276): the beam cables plug into terminal blocks behind UL")
    for kind, entry in (("Motor", "ULM"),):
        pk = SI.CableParking[kind]
        e = SI.CableEntries[entry]
        x0, x1, y0, y1, z0, z1 = pk[1:7]
        far = max(math.dist((SI.Frame["StripW"] - SI.Frame["PanelT"], e["Y"], e["Z"]), (x, y, z))
                  for x in (x0, x1) for y in (y0, y1) for z in (z0, z1))
        home = keep["MotorConnectorPark"]
        inRoute = Shared(Box(*pk[1:7]), home) >= Box(*pk[1:7]).Volume - Tol
        txt = "  %s park %s: farthest corner %.0f mm from %s's center (pigtail %.0f), inside its keep-in %s" % (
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
    tl = SI.TowerLoads
    Line("  tower design load: normal %.0f N down; fault %.0f N down, %s; up: %s; path: %s; %s; lateral: about %.0f N "
         "per thumb screw before the tower slides along the slot (UNMEASURED)" % (
             tl["NormalN"], tl["FaultDownN"], tl["FaultBasis"], tl["Up"], tl["Path"], tl["MemberLimits"],
             tl["LateralSlipN"]))
    Warn("  open owner measurements for the tower fault load: %s" % tl["OwnerMeasurements"])
    lm = SI.LidMember
    member = Box(lm["X"][0], lm["X"][1], lm["Y"][0], lm["Y"][1], lm["ZTop"] - lm["Depth"], lm["ZTop"])
    for k in ("T1", "T2"):
        x, y = SI.Axes[k]
        fx = (x - st["FootW"] / 2, x + st["FootW"] / 2)
        fy = (y - st["FootW"] / 2, y + st["FootW"] / 2)
        bears = fx[0] <= lm["X"][0] and fx[1] >= lm["X"][1] and lm["Y"][0] <= fy[0] and fy[1] <= lm["Y"][1]
        hp = SI.HardPoints[k]
        hpOk = all(lm["X"][0] < hx < lm["X"][1] and fx[0] < hx < fx[1] and fy[0] < hy < fy[1] for hx, hy in hp)
        txt = "  %s foot x %.1f..%.1f, y %.2f..%.2f bears on the lid member's top (x %.1f..%.1f); thumb screws at %s" % (
            k, fx[0], fx[1], fy[0], fy[1], lm["X"][0], lm["X"][1], ", ".join("(%.1f, %.2f)" % q for q in hp))
        Line(txt + "  ok") if bears and hpOk else Fail(txt)
    cam = keep["CameraKeepIn"].BoundBox
    camOk = all(lm["X"][0] < hx < lm["X"][1] and cam.XMin < hx < cam.XMax and cam.YMin < hy < cam.YMax and
                lm["Y"][0] < hy < lm["Y"][1] for hx, hy in SI.HardPoints["Camera"])
    txt = "  camera mount thumb screws at %s, on the member's centerline and inside the camera keep-in" % (
        ", ".join("(%.1f, %.1f)" % q for q in SI.HardPoints["Camera"]))
    Line(txt + "  ok") if camOk else Fail(txt)
    Line("  lid member band x %.1f..%.1f (box y %.1f..%.1f), centered on the tower axes: confirmed (#276; its record "
         "there is being updated)" % (lm["X"][0], lm["X"][1], SI.LidMemberBoxY[0], SI.LidMemberBoxY[1]))
    Warn("  the tower stand is not sized for the %.0f N fault load: either it survives it, or it is a sacrificial part "
         "whose failure does not damage the lid (open item)" % tl["FaultDownN"])
    Warn("  box lift-out (ADR-0015, #276): nothing on the lid above z %.2f; an armed tower reaches %.3f and the camera "
         "keep-in %.1f, so both come off by hand (thumb screws)" % (
             SI.Frame["LiftClearZ"], SI.Faces["TowerPick"], keep["CameraKeepIn"].BoundBox.ZMax))
    Line("  pins CONFIRMED (#276): U STEP %d, DIR %d, ENABLE %d, U_MAX %d (beam A), U_MIN %d (beam B); I STEP %d, "
         "DIR %d, ENABLE %d; C beams B1 %d, B2 %d; D beam %d (optional)" % (
             SI.AxisMap["U"]["StepPin"], SI.AxisMap["U"]["DirPin"], SI.AxisMap["U"]["EnablePin"],
             SI.AxisMap["U"]["MaxPin"], SI.AxisMap["U"]["MinPin"], SI.AxisMap["I"]["StepPin"],
             SI.AxisMap["I"]["DirPin"], SI.AxisMap["I"]["EnablePin"], SI.BeamPins["CB1"]["Pin"],
             SI.BeamPins["CB2"]["Pin"], SI.BeamPins["DOptional"]["Pin"]))
    Line("  operating rules:")
    for r_ in SI.OperatingRules:
        Line("    - " + r_)
    Line("  interface conflicts, open with the head lead and the Gripper-B designer:")
    for c_ in SI.PadConflicts:
        Line("    - " + c_["What"] + ("; interim: " + c_["Interim"] if "Interim" in c_ else "") +
             ("; " + c_["Fixes"] if "Fixes" in c_ else ""))
    used = ([SI.AxisMap["U"][k] for k in ("StepPin", "DirPin", "EnablePin")] +
            [SI.AxisMap["I"][k] for k in ("StepPin", "DirPin", "EnablePin")] + [b["Pin"] for b in SI.BeamPins.values()])
    txt = "  storage pins distinct from each other (against the whole board: tools/check_wiring_pins.py, #276): %s" % (
        sorted(used))
    Line(txt + "  ok") if len(used) == len(set(used)) else Fail(txt)
    Line()

    # ---- warnings: open assumptions
    Line("7. Open assumptions")
    Warn("  strip left edge at machine X %.0f (StripLeftMachineX) and head X reach to x %.0f: NOT MEASURED" % (
        SI.StripLeftMachineX, SI.Machine["HeadXMax"]))
    Warn("  which end of Y is Y0 in this frame: UNMEASURED (both mappings listed in section 5)")
    Line("  head envelope: the head interface's checked envelope (docs/head/INTERFACE.md, #278, merged; pad 40, legs "
         "74.2, body 87.7, carriages 60.1); leg sectors are information only")
    Warn("  which ring state applies at each pick (raised or seated) is the Gripper-B designer's open question: every "
         "check here covers both")
    Warn("  camera keep-in: PLACEHOLDER until the #240 mount study reports")
    Warn("  the motor connector size (mated GX16-5, 22 x 60) is ASSUMED")
    Warn("  the box's front-to-back place (box x = strip y - %.3f, the frame PanelT behind the front lower member, "
         "#276) is ASSUMED; open owner measurement: between the lower members the box needs %.2f against the strip's "
         "%.2f, which may shift every strip y" % (
             SI.Frame["BoxY0"], SI.Frame["BoxDepth"] + 2 * SI.Frame["PanelT"], SI.Frame["StripD"]))
    Warn("  beams (#387): %s %s placed (BeamPlaces); the elements' size out of their housings and the range behind "
         "the 0.5 mm slits are bench steps (wiring rule: %s)" % (
             SI.BeamPart["Vendor"], SI.BeamPart["PartNumber"], SI.BeamWiring["Output"].split(":")[0]))
    Line()

    # ---- today's belt model against the interface
    Line("8. Today's tools/build_belt_elevator.py (%s) against the keep-ins and the head (13 states per tower)" %
         bel["Version"])
    g = bel["Layout"]()
    fixed, refs, _, _ = bel["Fixed"](g)

    def OwnerOfPart(it):
        # revision B (#282): the belt model names each part's keep-in owner itself (OwnerOf)
        return bel["OwnerOf"](it)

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
    slideLine = SI.Frame["BoxLeft"] - SI.BoxSlideClear
    xmaxPart = max((it.Shape.BoundBox.XMax, it.Name) for it, _, _ in items)
    txt = "  box slide path: the belt model's parts end by x %.2f (%s), against %.3f" % (xmaxPart[0], xmaxPart[1], slideLine)
    Line(txt + "  ok") if xmaxPart[0] <= slideLine + 1e-6 else Fail(txt)
    handHits = set()
    for pn, prim in SI.AccessPaths.items():
        hp = PrimShape(prim)
        for it, state, _ in items:
            if it.Role != "zone" and Shared(hp, it.Shape) > Tol:
                handHits.add("%s: %s (%s)" % (pn, it.Name, state))
    txt = "  hand paths against every belt-model part at every state"
    Line(txt + "  ok, none") if not handHits else Fail(txt + ": " + "; ".join(sorted(handHits)[:10]))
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
        "S3: coupled columns put every pick and place at LibFace (ADR-0024)")
    Row("mask_stowage", "library: highest pick face", d["LibFullPick"], SI.Faces["LibFace"], "as above")
    Row("mask_stowage", "library stand top (bottom mask)", L["LibStandTop"], SI.Travel["LibPadMin"],
        "S3: pad A/B travel %.2f..%.1f" % (SI.Travel["LibPadMin"], SI.Travel["LibPadMax"]))
    Row("mask_stowage", "library capacity", L["LibMax"], SI.Counts["LibMax"],
        "revision C (#300): the coupled library holds 44; build_mask_stowage.py's #233 piles keep 32, and its search "
        "simulation runs with them (the 44-mask layer time is SI.LayerTime)")
    Row("mask_stowage", "C pick face", L["ColPick"], SI.Faces["CPick"], "")
    Row("mask_stowage", "C tube rim", d["ColRim"], SI.Faces["CRim"], "")
    Row("mask_stowage", "C capacity", L["ColCap"], SI.Counts["CartMax"],
        "revision C (#300): the coupled cartridge tower holds 42; build_mask_stowage.py's #233 column keeps its 40")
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
    Row("mask_stowage", "head low step r (face -1.5..+19.8)", L["HeadLowR"], 74.2, "#278 legs r 74.2 at P+3.8..25.7")
    Row("mask_stowage", "head mid step r (+19.8..+61.3)", L["HeadMidR"], 87.7,
        "#278 body r 87.7 (racks extended) at P+25.7..67.2, larger than the coarse 81")
    Row("mask_stowage", "head top step r (+61.3..+111.3)", L["HeadTopR"], 60.1, "#278 carriages r 60.1 to the head top")
    Row("mask_stowage", "head X reach (assumed)", L["HeadXMax"], SI.Machine["HeadXMax"], "")
    Row("mask_stowage", "head margin", L["HeadMargin"], SI.HeadMargin, "")
    # build_belt_elevator.py (#272)
    Row("belt_elevator", "S0", P["S0"], SI.Faces["S0"], "")
    Row("belt_elevator", "library ceiling", P["LibCeiling"], SI.Faces["LibCeiling"], "")
    Row("belt_elevator", "A-B transit face", P["TransitLib"], SI.Transit["Cross"]["Face"],
        "one transit plane for every storage move (storage lead, 2026-11-28): at 354 the A-B move depended on a plan "
        "gap to C's column; the cost is in section 5")
    Row("belt_elevator", "C pick", P["CPick"], SI.Faces["CPick"], "")
    Row("belt_elevator", "D eject", P["DEject"], SI.Faces["DEject"], "")
    Row("belt_elevator", "D landing top", g["DLandTop"], SI.Faces["DLandTop"], "")
    Row("belt_elevator", "library pad min", g["LibPMin"], SI.Travel["LibPadMin"], "")
    Row("belt_elevator", "C pad max", g["CPMax"], SI.Travel["CPadMax"], "")
    Row("belt_elevator", "D pad min", g["CartK"] - g["CPMax"], SI.Travel["DPadMin"], "")
    Row("belt_elevator", "tube bore r - plate r", P["TubeBore"] / 2 - SI.Item["PlateR"], 1.5, "")
    # revision C (review): the counts come from the belt model's own travels, not from P (which reads SI.Counts)
    Row("belt_elevator", "cartridges in C, from its pad travel", int(round((g["CPMax"] - g["CPMin"]) / g["CartP"])) + 1,
        SI.Counts["CartMax"], "")
    Row("belt_elevator", "masks in the library, from its pad travel", int(round((g["LibPMax"] - g["LibPMin"]) / g["LibP"])),
        SI.Counts["LibMax"], "")
    # CHANGED (revision M, #482): the cages are built parts (one C-shaped top ring with outer bridges over the lobe ears,
    # r 59.5..69, cut at x 1.5); the rows check that both rings stay inside the strip and short of D's tube
    cage = [it for it in refs if it.Name in ("CageRingA", "CageRingB", "CageBaseA", "CageBaseB")]
    cxMin = min(it.Shape.BoundBox.XMin for it in cage)
    cxMax = max(it.Shape.BoundBox.XMax for it in cage)
    Row("belt_elevator", "cage rings inside the strip (x min %.3f >= %.3f): 1 = yes" % (cxMin, SI.Frame["StripUseX"][0]),
        1 if cxMin >= SI.Frame["StripUseX"][0] - 1e-6 else 0, 1, "BELT MODEL MUST CHANGE: a cage ring leaves the strip")
    Row("belt_elevator", "cage rings short of D's tube (x max %.3f <= %.3f): 1 = yes" % (cxMax, SI.LibColXMax),
        1 if cxMax <= SI.LibColXMax + 1e-6 else 0, 1, "BELT MODEL MUST CHANGE: a cage ring reaches D's tube")
    Row("belt_elevator", "head envelope", "coarse 77.5/81/50", "#278 tiers", "#278 (merged)")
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
    outDir = os.path.join(Root, "CAD", "15_storage_towers")
    os.makedirs(outDir, exist_ok=True)
    open(os.path.join(outDir, "15-01_Stowage_interface_v01_checks.txt"), "w", encoding="ascii",
         newline="\n").write(text)

    # ---- envelope STEP: one solid per keep-in and payload zone, and the head's swept volume
    doc = FreeCAD.newDocument("StowageInterface")
    objs = []
    for n in names:
        o = doc.addObject("Part::Feature", n)
        o.Shape = solid[n]
        objs.append(o)
    o = doc.addObject("Part::Feature", "LidCrossMemberRef")
    o.Shape = member
    objs.append(o)
    o = doc.addObject("Part::Feature", "HeadSwept")
    o.Shape = FuseAll(list(head.values()))
    objs.append(o)
    doc.recompute()
    import Import
    Import.export(objs, os.path.join(outDir, "15-01_Stowage_interface_v01_envelope_ref.step"))
    FreeCAD.closeDocument(doc.Name)
    print("%d check(s) failed, %d warning(s); wrote %s" % (bad, warn, outDir))


Main()
