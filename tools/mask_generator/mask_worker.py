# Builds one mask from a job file inside FreeCAD (issue 565), headless:
#   freecadcmd mask_worker.py          with RMR_MASK_JOB set to the job's JSON file
# mask_generator.py writes the job and starts it. FreeCAD exits 0 whatever happens, so the result file is the only answer:
# no result file, or one without "Ok": true, is a failure.
#
# The mask is today's: tools/build_filter_cartridge.py builds it with the new stencil as its pattern, tools/x1_tower_model.py
# adds the storage features, and the same checks run on it as on today's mask. Their text must match the text recorded for
# the frame, line by line, except the one line that describes the stencil.

import contextlib
import io
import json
import math
import os
import sys
import tempfile
import traceback

sys.dont_write_bytecode = True
Job = json.load(open(os.environ["RMR_MASK_JOB"], encoding="utf-8"))
Here = Job["Here"]
Tools = os.path.dirname(Here)
sys.path[:0] = [Here, Tools]

import FreeCAD
import Part

import mask_marks
import outline_geometry as O

V = FreeCAD.Vector
ZoneR = 37.45               # the stencil's own zone: all openings lie inside, all of the frame outside. The thin floor ends
                            # at r 37.5
StencilLine = "  stencil pattern"


class Failed(RuntimeError):
    """A check that did not pass; the text is written for the operator."""


# ---------------------------------------------------------------- shapes
def OutlineFace(outline):
    edges = []
    for x0, y0, x1, y1, b in O.Segments(outline):
        p, q = V(x0, y0, 0), V(x1, y1, 0)
        if abs(b) < 1e-9:
            edges.append(Part.LineSegment(p, q).toShape())
        else:
            cx, cy, r, a0, sweep = O.ArcOf(x0, y0, x1, y1, b)
            m = a0 + sweep / 2
            edges.append(Part.Arc(p, V(cx + r * math.cos(m), cy + r * math.sin(m), 0), q).toShape())
    return Part.Face(Part.Wire(edges))


def Prism(faces, z0, z1):
    out = []
    for f in faces:
        g = f.copy()
        g.translate(V(0, 0, z0))
        out.append(g.extrude(V(0, 0, z1 - z0)))
    return out


def Bottom(shape):
    return max((f for f in shape.Faces if abs(f.BoundBox.ZMin) < 1e-6 and abs(f.BoundBox.ZMax) < 1e-6), key=lambda f: f.Area)


def BottomHoles(shape):
    """The openings of a mask or a pattern: the holes of its bottom face inside the stencil's zone."""
    f = Bottom(shape)
    return [w for w in f.Wires if not w.isSame(f.OuterWire) and
            max(math.hypot(p.x, p.y) for p in w.discretize(200)) < ZoneR]


def FloorThickness(shape):
    """Thickness of the stencil's thin floor: the lowest flat face over the bottom, at the axis' zone."""
    flat = [f for f in shape.Faces if f.BoundBox.ZLength < 1e-6 and f.BoundBox.ZMin > 1e-3 and f.BoundBox.XMax < ZoneR + 0.2]
    if not flat:
        raise Failed("The frame has no thin stencil floor.")
    return min(f.BoundBox.ZMin for f in flat)


def Refilled(shape):
    """The shape with its present openings closed, and the floor's thickness."""
    thin = FloorThickness(shape)
    fill = Prism([Part.Face(w) for w in BottomHoles(shape)], 0, thin)
    return (shape.fuse(fill).removeSplitter() if fill else shape), thin


def Loaded(name, extra=None):
    """The namespace of a generator script in tools/ without running its Main()."""
    path = os.path.join(Tools, name)
    with open(path, encoding="utf-8") as f:
        src = f.read()
    # build_x1_tower.py drops the loaded tower model so that a second run reads it again; here it must stay
    src = src.replace("sys.modules.pop(Name, None)", "pass")
    ns = {"__file__": path, "__name__": name[:-3]}
    exec(compile(src[:src.rindex("\nMain()")], path, "exec"), ns)
    return ns


# ---------------------------------------------------------------- the frame
def Fingerprint(mask):
    """Numbers that change with any change of the frame: all of the mask outside the stencil's zone, and the zone closed."""
    zone = Part.makeCylinder(ZoneR, 20, V(0, 0, -5))
    out = mask.cut(zone)
    inside, thin = mask.common(zone).Volume, FloorThickness(mask)
    inside += sum(Part.Face(w).Area for w in BottomHoles(mask)) * thin
    c, b = out.CenterOfMass if hasattr(out, "CenterOfMass") else out.Solids[0].CenterOfMass, out.BoundBox
    return dict(Volume=out.Volume, Area=out.Area, Center=[c.x, c.y, c.z], Inside=inside, Floor=thin,
                Box=[b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax])


def SameFingerprint(a, b):
    def Close(u, v, tol):
        return all(abs(x - y) <= tol for x, y in zip(u, v))
    return (Close([a["Volume"], a["Area"], a["Inside"]], [b["Volume"], b["Area"], b["Inside"]], 0.05) and
            Close(a["Center"] + a["Box"] + [a["Floor"]], b["Center"] + b["Box"] + [b["Floor"]], 0.001))


def BuildOnFrame(frame, outlines, tempDir):
    """(mask before marks, parts, levels, settings, generator, tower model or None)."""
    x1 = None
    if frame["Base"] == "x1":
        import x1_tower_interface
        odd = sorted(set(frame.get("Storage", {})) - set(x1_tower_interface.X1))
        if odd:
            raise Failed("The frame file sets storage numbers that do not exist: %s" % ", ".join(odd))
        x1_tower_interface.X1.update(frame.get("Storage", {}))
        import x1_tower_model as x1
        gen = x1._Gen
    else:
        gen = Loaded("build_filter_cartridge.py")
    p = dict(gen["P"], **gen["LobeVariant"])
    odd = sorted(set(frame.get("Settings", {})) - set(p))
    if odd:
        raise Failed("The frame file sets generator settings that do not exist: %s" % ", ".join(odd))
    p.update(frame.get("Settings", {}))
    root = os.path.dirname(Tools)
    blank, thin = Refilled(Part.read(os.path.join(root, p["StencilPattern"])))
    cuts = Prism([OutlineFace(o) for o in outlines], -1.0, thin + 0.2)
    pattern = blank.cut(cuts).removeSplitter()
    p["StencilPattern"] = os.path.join(tempDir, "stencil.step")
    pattern.exportStep(p["StencilPattern"])
    parts, levels = gen["Build"](p)
    mask = parts["Mask"]
    if x1:
        x1.Levels.update(FrameTop=levels["FrameTop"], RingFace=levels["RingFace"], MaskTop=levels["RingFace"] - p["LobeGap"],
                         StackPitch=levels["StackPitch"])
        x1._P.update(p)
        x1.MaskBefore = mask
        mask = x1.BuildMask()
    elif frame["Base"] == "step":
        mask, thin = Refilled(Part.read(frame["File"]))
        mask = mask.cut(Prism([OutlineFace(o) for o in outlines], -1.0, thin + 0.2)).removeSplitter()
    for c in frame.get("Cuts", []):
        z0, z1 = c["Z0"], c["Z1"]
        mask = mask.cut(Part.makeCylinder(c["R"], z1 - z0, V(c["X"], c["Y"], z0)) if "R" in c else
                        Part.makeCone(c["R0"], c["R1"], z1 - z0, V(c["X"], c["Y"], z0)))
    mask = mask.removeSplitter()
    if len(mask.Solids) != 1:
        raise Failed("The mask falls into %d pieces." % len(mask.Solids))
    return mask.Solids[0], parts, levels, p, gen, x1


def CheckFeatures(mask, frame):
    """The storage features are really there: probes of the frame file that must hit material or miss it."""
    for f in frame["StorageFeatures"]:
        if not f.get("Solid") and not f.get("Open"):
            raise Failed("The frame file names %s but not where to look for them." % f["What"])
        for key, wanted in (("Solid", 1.0), ("Open", 0.0)):
            for x, y in f.get(key, []):
                z0, z1, r = f["Z"][0], f["Z"][1], f["R"]
                probe = Part.makeCylinder(r, z1 - z0, V(x, y, z0))
                share = mask.common(probe).Volume / probe.Volume
                if abs(share - wanted) > 1e-3:
                    raise Failed("The mask frame lacks a storage feature the machine needs: %s at x %.2f, y %.2f." % (f["What"], x, y))


def CheckMarks(mask, solids, marks, top):
    """Every letter is cut into the flat top, with enough material below it and enough distance to any hole or edge."""
    edges = Part.makeCompound([e for f in mask.Faces if f.BoundBox.ZLength < 1e-6 and abs(f.BoundBox.ZMin - top) < 1e-6
                               for e in f.Edges])
    nearest = math.inf
    for s in solids:
        floor = s.BoundBox.ZMin
        # the letter itself and MinUnder below it must be all material, with nothing above the top
        foot = min(s.Faces, key=lambda f: f.CenterOfMass.z)
        block = foot.extrude(V(0, 0, top - floor)).fuse(foot.extrude(V(0, 0, -marks["MinUnder"])))
        if abs(mask.common(block).Volume - block.Volume) > 1e-3 or mask.common(s).Volume > foot.Area * (top - floor) + 1e-3:
            raise Failed("The printed letters do not lie on a free, flat part of the frame with %.1f mm below them." % marks["MinUnder"])
        nearest = min(nearest, s.distToShape(edges)[0])
    if nearest < marks["MinToEdge"] - 1e-6:
        raise Failed("The printed letters come within %.2f mm of a hole or an edge of the frame; %.1f is needed." % (
            nearest, marks["MinToEdge"]))
    return "marks: at least %.1f mm of material below them, %.2f mm to the nearest hole or edge" % (marks["MinUnder"], nearest)


def TodaysChecks(mask, parts, levels, p, gen, x1):
    """The text of the checks that today's mask passes, run on this one."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        gen["Check"](dict(parts, Mask=mask), levels, p)
        if x1:
            tower = Loaded("build_x1_tower.py")
            x1.MaskBody = mask
            rep = tower["Report"]()
            tower["CheckMask"](rep)
            print("\n".join(rep.Lines))
            if rep.Fails:
                raise Failed("The storage tower's checks fail on this mask:\n%s" % "\n".join(l for l in rep.Lines if "FAIL" in l))
    return [l.rstrip() for l in out.getvalue().splitlines() if l.strip()]


def ComparedChecks(lines, recorded):
    """Differences between the checks' text and the recorded one, the stencil's own lines left out."""
    own = (StencilLine, "  ok   unchanged: the stencil and the frame's bore", "  ok   added")
    a, b = ([l for l in x if not l.startswith(own)] for x in (lines, recorded))
    return ["is      %s\nwas     %s" % (x, y) for x, y in zip(a, b) if x != y] + (
        ["%d lines, recorded %d" % (len(a), len(b))] if len(a) != len(b) else [])


# ---------------------------------------------------------------- the drawing, read a second time
def SecondReading(path, own):
    """FreeCAD's own DXF reader must find the same lines at the same places as dxf_reader.py. own: dxf_reader's lines and arcs
    of all layers, in the file's units."""
    import Import
    doc = FreeCAD.newDocument("SecondReading")
    try:
        Import.readDXF(path, doc.Name)
        shapes = [o.Shape for o in doc.Objects if hasattr(o, "Shape") and o.TypeId == "Part::Feature" and o.Shape.Edges]
        if not shapes:
            raise Failed("FreeCAD's own DXF reader finds nothing in %s. Export the drawing again." % os.path.basename(path))
        runs = [O.np.array([[q.x, q.y] for q in e.discretize(2 if isinstance(e.Curve, Part.Line) else 60)])
                for s in shapes for e in s.Edges if e.Length > 0]
    finally:
        FreeCAD.closeDocument(doc.Name)
    mine = [O.np.vstack([O.Flatten([list(s[:2]) + [s[4]], list(s[2:4]) + [0.0]])[:-1] if abs(s[4]) > 1e-9 else [s[:2]], [s[2:4]]])
            for s in own]
    def Middle(runs):
        lo, hi = (f([f(r, axis=0) for r in runs], axis=0) for f in (O.np.min, O.np.max))
        return (lo + hi) / 2, float(max(hi - lo))
    size = Middle(mine)[1]
    scale = Middle(runs)[1] / size          # it scales by the file's unit
    runs = [r / scale for r in runs]

    def Farthest(a, b):
        """The largest distance of a line of a from the lines of b."""
        pts = O.np.vstack([O.np.vstack([r, (r[:-1] + r[1:]) / 2]) for r in a])
        d = O.ToSegments(pts, O.np.vstack([r[:-1] for r in b]), O.np.vstack([r[1:] for r in b]))[0]
        k = int(O.np.argmax(d))
        return float(d[k]), pts[k]
    off, at = max(Farthest(runs, mine), Farthest(mine, runs), key=lambda x: x[0])
    if off > 2e-3 * size:
        raise Failed("Two DXF readers disagree about %s, by %.2f at x %.2f, y %.2f of the drawing. Export it again with plain lines, "
                     "arcs and polylines." % (os.path.basename(path), off, at[0], at[1]))
    return "second reading by FreeCAD agrees: %d lines and arcs, at most %.4f apart in the drawing's units (scale %.4g)" % (
        len(runs), off, scale)


# ---------------------------------------------------------------- the job
def Run():
    frame = Job["FrameData"]
    outlines = [O.Oriented(o) for o in Job["Outlines"]]
    notes = []
    if Job.get("Dxf"):
        notes.append(SecondReading(Job["Dxf"], Job["DxfLines"]))
    with tempfile.TemporaryDirectory(prefix="rmr_mask_") as tempDir:
        mask, parts, levels, p, gen, x1 = BuildOnFrame(frame, outlines, tempDir)
        CheckFeatures(mask, frame)
        mark = Fingerprint(mask)
        recorded = frame.get("Recorded")
        if not Job.get("Record"):
            if not recorded:
                raise Failed("The frame file %s has no recorded checks. Run: mask_generator --record-frame <file>" % frame["Name"])
            if not SameFingerprint(mark, recorded["Fingerprint"]):
                raise Failed("The mask frame has changed, but its version is still %s. Whoever changed it must raise the "
                             "version in the frame file and record it again." % frame["Version"])
        # the marks: only into the flat top, every letter over solid material
        top = levels["FrameTop"]
        solids = mask_marks.MarkSolids(frame["Marks"], Job["Letter"], Job["Lines"], top)
        notes.append(CheckMarks(mask, solids, frame["Marks"], top))
        marked = mask.cut(solids).removeSplitter()
        if len(marked.Solids) != 1:
            raise Failed("The printed letters cut the mask into pieces.")
        marked = marked.Solids[0]
        lines = TodaysChecks(marked, parts, levels, p, gen, x1)
        if Job.get("Record"):
            return dict(Recorded=dict(Version=frame["Version"], Fingerprint=mark, Checks=lines))
        wrong = ComparedChecks(lines, recorded["Checks"])
        if wrong:
            raise Failed("The mask does not pass the same checks as today's mask:\n%s" % "\n".join(wrong[:6]))
        notes.append("same checks as today's mask: %d lines, all equal but the stencil's own" % len(lines))
        # print orientation: the stencil on the bed, as drawn. Write, read back, and compare the openings with the drawing
        bed = gen["ToBed"](marked)
        err = gen["GeometryErrors"](bed)
        if err:
            raise Failed("The mask's geometry has errors: %s" % err)
        bed.exportStep(Job["Step"])
        back = Part.read(Job["Step"])
        if gen["GeometryErrors"](back) or len(back.Solids) != 1 or abs(back.Volume - bed.Volume) > 1e-4 * bed.Volume:
            raise Failed("The STEP file does not read back as the same mask.")
        made = [O.np.array([[q.x, q.y] for q in LoopPoints(w)]) for w in BottomHoles(back)]
        wanted = [O.Flatten(o) for o in outlines]
        if len(made) != len(wanted) or any(min(O.Deviation(m, w) for w in wanted) > 0.01 for m in made) or any(
                min(O.Deviation(m, w) for m in made) > 0.01 for w in wanted):
            raise Failed("The openings in the STEP file are not the ones in the drawing.")
        b = back.BoundBox
        if abs(b.ZMin) > 1e-6:
            raise Failed("The mask does not lie on the print bed.")
        notes.append("STEP read back: 1 solid, %.1f x %.1f x %.2f mm, %d openings where the drawing has them" % (
            b.XLength, b.YLength, b.ZLength, len(made)))
        return dict(Notes=notes, Checks=lines, Volume=back.Volume, OpenArea=sum(abs(O.Area(o)) for o in outlines))


def LoopPoints(wire):
    pts = []
    for e in wire.OrderedEdges:
        q = e.discretize(2) if isinstance(e.Curve, Part.Line) else e.discretize(Deflection=0.002)
        if e.Orientation == "Reversed":
            q = q[::-1] if pts and (pts[-1] - q[0]).Length > 1e-4 else q
        if pts and (pts[-1] - q[0]).Length > 1e-4:
            q = q[::-1]
        if not pts and len(wire.OrderedEdges) > 1:
            n = wire.OrderedEdges[1]
            if min((q[-1] - v.Point).Length for v in n.Vertexes) > 1e-4:
                q = q[::-1]
        pts += q if not pts else q[1:]
    return pts[:-1] if (pts[0] - pts[-1]).Length < 1e-4 else pts


try:
    Result = dict(Run(), Ok=True)
except Failed as e:
    Result = dict(Ok=False, Error=str(e))
except Exception as e:
    Result = dict(Ok=False, Error="The mask could not be built: %s" % e, Trace=traceback.format_exc())
with open(Job["Result"], "w", encoding="utf-8", newline="\n") as F:
    json.dump(Result, F, indent=1)
