# Reads the 2D outlines of an ASCII DXF, layer by layer, with the standard library alone (issue 565). It reads what CAD
# programs export for flat patterns and refuses the rest by name, so nothing is lost without a word. FreeCAD's own reader
# keeps no layer names for loose lines and takes its scale from each PC's preferences; mask_worker.py uses it as a second,
# independent reading of the same file.
#
# A segment is (x0, y0, x1, y1, bulge): the DXF bulge is the tangent of a quarter of the arc's angle, positive
# counter-clockwise, 0 for a straight line. Ellipses and splines become short lines within CurveTol.

import math
import re

CurveTol = 0.002            # largest distance from a curve to its lines, in mm (scaled for inch files)
UnitNames = {1: ("inch", 25.4), 2: ("feet", 304.8), 4: ("mm", 1.0), 5: ("cm", 10.0), 6: ("m", 1000.0),
             9: ("mil", 0.0254), 13: ("um", 0.001)}
# written beside the geometry and never part of it
Notes = {"TEXT", "MTEXT", "DIMENSION", "ARC_DIMENSION", "LEADER", "MULTILEADER", "MLEADER", "POINT", "ATTDEF", "ATTRIB",
         "VIEWPORT", "HATCH", "TOLERANCE", "ACAD_TABLE", "IMAGE", "WIPEOUT", "XLINE", "RAY"}
Readable = {"LINE", "CIRCLE", "ARC", "LWPOLYLINE", "POLYLINE", "ELLIPSE", "SPLINE"}


class DxfError(ValueError):
    """The file cannot be read; the text is written for the operator."""


class Drawing:
    """Segments by layer, as in the file (no scaling), with what the reader left out."""

    def __init__(self):
        self.Layers = {}               # name -> list of segments
        self.Hidden = set()            # layers that are off or frozen in the file
        self.UnitCode = 0              # $INSUNITS; 0 when the file states none
        self.Skipped = {}              # entity name -> count, for the notes

    def AllSegments(self):
        return [s for segs in self.Layers.values() for s in segs]


def Pairs(path):
    with open(path, "rb") as f:
        raw = f.read()
    if raw.startswith(b"AutoCAD Binary DXF"):
        raise DxfError("This is a binary DXF. Export it again as an ASCII (text) DXF.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if text.strip() and not re.fullmatch(r"\s*[0-9]+\s*", lines[0]):
        raise DxfError("This is not a DXF drawing. Export the sketch as DXF.")
    while lines and not lines[-1].strip():
        lines.pop()
    if len(lines) < 4 or len(lines) % 2:
        raise DxfError("This is not a complete DXF file (it is empty or cut off).")
    out = []
    for i in range(0, len(lines), 2):
        try:
            out.append((int(lines[i]), lines[i + 1].strip()))
        except ValueError:
            raise DxfError("The DXF file is damaged: line %d should be a number. Export it again." % (i + 1))
    if out[-1] != (0, "EOF"):
        raise DxfError("The DXF file is cut off: its end mark is missing. Export it again.")
    return out


def Num(value, what):
    try:
        x = float(value)
    except ValueError:
        x = math.nan
    if not math.isfinite(x):
        raise DxfError("The DXF has a bad number in %s: %r" % (what, value[:40]))
    return x


def Entities(pairs):
    """Split code/value pairs into (type, pairs) at every code 0."""
    out = []
    for code, value in pairs:
        if code == 0:
            out.append((value.upper(), []))
        elif out:
            out[-1][1].append((code, value))
    return out


def Sections(pairs):
    out, name, body, wait = {}, None, [], False
    for code, value in pairs:
        if code == 0 and value == "SECTION":
            name, body, wait = None, [], True
        elif wait and code == 2:
            name, wait = value.upper(), False
        elif code == 0 and value == "ENDSEC":
            if name:
                out.setdefault(name, []).extend(body)
            name = None
        elif name:
            body.append((code, value))
    return out


class Placing:
    """The plane part of a placement: x' = A x + b, with |det A| > 0 and equal scale in both directions."""

    def __init__(self, a=1.0, b=0.0, c=0.0, d=1.0, x=0.0, y=0.0):
        self.M = (a, b, c, d, x, y)

    def Point(self, px, py):
        a, b, c, d, x, y = self.M
        return a * px + b * py + x, c * px + d * py + y

    def Flips(self):
        a, b, c, d, _, _ = self.M
        return a * d - b * c < 0

    def Then(self, other):
        """This placement first, then the other."""
        a, b, c, d, x, y = self.M
        e, f, g, h, _, _ = other.M
        px, py = other.Point(x, y)
        return Placing(e * a + f * c, e * b + f * d, g * a + h * c, g * b + h * d, px, py)

    def Segment(self, s):
        x0, y0, x1, y1, b = s
        return self.Point(x0, y0) + self.Point(x1, y1) + (-b if self.Flips() else b,)


def First(body, code, default=None):
    for c, v in body:
        if c == code:
            return v
    return default


def Value(body, code, what, default=None):
    v = First(body, code)
    if v is None:
        if default is None:
            raise DxfError("A %s in the DXF has no value for code %d." % (what, code))
        return default
    return Num(v, what)


def Side(body, what):
    """True when the entity is drawn on the back of the plane (extrusion 0, 0, -1), which mirrors its x."""
    n = [Value(body, c, what, d) for c, d in ((210, 0.0), (220, 0.0), (230, 1.0))]
    if abs(n[0]) > 1e-6 or abs(n[1]) > 1e-6 or abs(abs(n[2]) - 1.0) > 1e-6:
        raise DxfError("A %s in the DXF is tilted out of the drawing plane." % what)
    return n[2] < 0


def ArcSegments(cx, cy, r, a0, a1):
    """An arc counter-clockwise from a0 to a1 (radians), in pieces of at most half a turn."""
    sweep = (a1 - a0) % (2 * math.pi)
    if sweep < 1e-9:
        sweep = 2 * math.pi
    n = 2 if sweep > math.pi * 1.001 else 1
    pts = [(cx + r * math.cos(a0 + sweep * k / n), cy + r * math.sin(a0 + sweep * k / n)) for k in range(n + 1)]
    if abs(sweep - 2 * math.pi) < 1e-9:
        pts[-1] = pts[0]
    b = math.tan(sweep / n / 4)
    return [pts[k] + pts[k + 1] + (b,) for k in range(n)]


def LinesThrough(at, t0, t1, tol, closed=False):
    """Lines within tol of the curve at(t): halves an interval until its quarter points lie close to the chord."""
    def Off(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        c = math.hypot(dx, dy)
        if c < 1e-12:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        return abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / c

    def Split(ta, a, tb, b, depth):
        if depth >= 5:
            inside = [at(ta + (tb - ta) * k / 4) for k in (1, 2, 3)]
            if max(Off(p, a, b) for p in inside) <= tol or depth >= 16:
                return [b]
        tm = (ta + tb) / 2
        m = at(tm)
        return Split(ta, a, tm, m, depth + 1) + Split(tm, m, tb, b, depth + 1)

    a, b = at(t0), at(t1)
    if closed:
        b = a
    pts = [a] + Split(t0, a, t1, b, 0)
    # drop points that add nothing: straight parts were cut into 32 as well
    keep = [pts[0]]
    for i in range(1, len(pts) - 1):
        if Off(pts[i], keep[-1], pts[i + 1]) > tol / 20 or math.hypot(pts[i][0] - keep[-1][0], pts[i][1] - keep[-1][1]) > 200 * tol:
            keep.append(pts[i])
    keep.append(pts[-1])
    return [keep[i] + keep[i + 1] + (0.0,) for i in range(len(keep) - 1)]


def SplineSegments(body, tol):
    degree = int(Value(body, 71, "SPLINE"))
    knots = [Num(v, "SPLINE") for c, v in body if c == 40]
    weights = [Num(v, "SPLINE") for c, v in body if c == 41]
    xs = [Num(v, "SPLINE") for c, v in body if c == 10]
    ys = [Num(v, "SPLINE") for c, v in body if c == 20]
    n = len(xs)
    if n < degree + 1 or len(ys) != n or len(knots) != n + degree + 1:
        raise DxfError("A SPLINE in the DXF has no usable control points. Export it as arcs or a polyline.")
    if not weights:
        weights = [1.0] * n
    if len(weights) != n:
        raise DxfError("A SPLINE in the DXF has a broken weight list. Export it as arcs or a polyline.")

    def At(t):
        k = degree
        while k < n - 1 and t >= knots[k + 1]:
            k += 1
        d = [(xs[j] * weights[j], ys[j] * weights[j], weights[j]) for j in range(k - degree, k + 1)]
        for r in range(1, degree + 1):
            for j in range(degree, r - 1, -1):
                lo, hi = knots[j + k - degree], knots[j + 1 + k - r]
                a = 0.0 if hi == lo else (t - lo) / (hi - lo)
                d[j] = tuple((1 - a) * u + a * v for u, v in zip(d[j - 1], d[j]))
        return d[degree][0] / d[degree][2], d[degree][1] / d[degree][2]

    # one run per knot span, so a corner at a repeated knot stays a corner
    spans = sorted(set(knots[degree:n + 1]))
    out = []
    for a, b in zip(spans, spans[1:]):
        out += LinesThrough(lambda t, b=b: At(t) if t < b else At(b - (b - a) * 1e-12), a, b, tol)
    ends = At(spans[0]), At(spans[-1])
    if out and math.hypot(ends[0][0] - ends[1][0], ends[0][1] - ends[1][1]) < tol:
        out[-1] = out[-1][:2] + out[0][:2] + (0.0,)
    return out


def EllipseSegments(body, tol):
    cx, cy = Value(body, 10, "ELLIPSE"), Value(body, 20, "ELLIPSE")
    mx, my = Value(body, 11, "ELLIPSE"), Value(body, 21, "ELLIPSE")
    ratio = Value(body, 40, "ELLIPSE")
    t0, t1 = Value(body, 41, "ELLIPSE", 0.0), Value(body, 42, "ELLIPSE", 2 * math.pi)
    s = -1.0 if Side(body, "ELLIPSE") else 1.0           # its points are world points; the minor axis changes side
    if t1 <= t0:
        t1 += 2 * math.pi
    full = abs(t1 - t0 - 2 * math.pi) < 1e-6
    nx, ny = -my * ratio * s, mx * ratio * s
    return LinesThrough(lambda t: (cx + mx * math.cos(t) + nx * math.sin(t), cy + my * math.cos(t) + ny * math.sin(t)),
                        t0, t1, tol, full)


def PolySegments(points, closed):
    """points: (x, y, bulge). Closed when the flag says so."""
    out = []
    n = len(points)
    for i in range(n if closed else n - 1):
        x0, y0, b = points[i]
        x1, y1, _ = points[(i + 1) % n]
        if math.hypot(x1 - x0, y1 - y0) > 1e-9:
            out.append((x0, y0, x1, y1, b))
    return out


def Flat(body, what, seen):
    """Remember the entity's height; a drawing at two heights is no flat pattern."""
    code = 38 if what == "LWPOLYLINE" else 30
    zs = [Num(v, what) for c, v in body if c in ((code, 31) if what == "LINE" else (code,))]
    seen.update(round(z, 4) for z in zs or [0.0])
    if len(seen) > 1:
        raise DxfError("The DXF is not flat: its lines lie at different heights (z).")


def Geometry(items, blocks, tol, drawing, place, layer0, depth, heights, loose):
    """loose(layer): True for a layer that is not cut; what cannot be read there is left out instead of refused."""
    i = 0
    while i < len(items):
        kind, body = items[i]
        i += 1
        if First(body, 67, "0") == "1":                  # on a paper layout, not in the drawing itself
            if kind not in Notes:
                drawing.Skipped["paper space " + kind] = drawing.Skipped.get("paper space " + kind, 0) + 1
            while kind == "POLYLINE" and i < len(items) and items[i][0] in ("VERTEX", "SEQEND"):
                i += 1
            continue
        layer = First(body, 8, "0")
        if layer == "0" and layer0 is not None:
            layer = layer0                               # layer 0 inside a block takes the layer of the insert
        segs = None
        free = kind != "INSERT" and loose(layer)
        if free and kind not in Readable:
            drawing.Skipped[kind] = drawing.Skipped.get(kind, 0) + 1
            continue
        level = set() if free else heights
        if First(body, 60, "0") == "1" and not free:
            raise DxfError("The DXF holds a hidden %s on layer %s. Show or delete the hidden objects, and export again." % (kind, layer))
        if kind == "LINE":
            Flat(body, kind, level)
            segs = [tuple(Value(body, c, kind) for c in (10, 20, 11, 21)) + (0.0,)]
            if math.hypot(segs[0][2] - segs[0][0], segs[0][3] - segs[0][1]) < 1e-9:
                segs = []
        elif kind in ("CIRCLE", "ARC"):
            Flat(body, kind, level)
            r = Value(body, 40, kind)
            if r <= 0:
                raise DxfError("A %s in the DXF has no radius." % kind)
            a0 = math.radians(Value(body, 50, kind)) if kind == "ARC" else 0.0
            a1 = math.radians(Value(body, 51, kind)) if kind == "ARC" else 2 * math.pi
            segs = ArcSegments(Value(body, 10, kind), Value(body, 20, kind), r, a0, a1)
        elif kind == "LWPOLYLINE":
            Flat(body, kind, level)
            pts = []
            for c, v in body:
                if c == 10:
                    pts.append([Num(v, kind), 0.0, 0.0])
                elif c == 20 and pts:
                    pts[-1][1] = Num(v, kind)
                elif c == 42 and pts:
                    pts[-1][2] = Num(v, kind)
            segs = PolySegments(pts, int(Value(body, 70, kind, 0.0)) & 1)
        elif kind == "POLYLINE":
            flags = int(Value(body, 70, kind, 0.0))
            if flags & (16 | 64):
                raise DxfError("The DXF holds a mesh (POLYLINE). Export the flat outline.")
            pts = []
            while i < len(items) and items[i][0] == "VERTEX":
                v = items[i][1]
                if not int(Value(v, 70, "VERTEX", 0.0)) & 16:        # a spline frame's control point is not on the line
                    Flat(v, "VERTEX", level)
                    pts.append((Value(v, 10, "VERTEX"), Value(v, 20, "VERTEX"), Value(v, 42, "VERTEX", 0.0)))
                i += 1
            if i < len(items) and items[i][0] == "SEQEND":
                i += 1
            segs = PolySegments(pts, flags & 1)
        elif kind == "ELLIPSE":
            Flat(body, kind, level)
            segs = EllipseSegments(body, tol)
        elif kind == "SPLINE":
            segs = SplineSegments(body, tol)
        elif kind == "INSERT":
            if depth > 8:
                raise DxfError("The DXF nests blocks more than 8 deep.")
            name = First(body, 2, "").upper()
            if name not in blocks:
                raise DxfError("The DXF uses a block that it does not hold: %s" % name)
            base, inner = blocks[name]
            sx, sy = Value(body, 41, kind, 1.0), Value(body, 42, kind, 1.0)
            if abs(abs(sx) - abs(sy)) > 1e-9 * abs(sx) or sx == 0:
                raise DxfError("The DXF stretches a block (%s) differently in x and y. Explode it first." % name)
            a = math.radians(Value(body, 50, kind, 0.0))
            back = Side(body, kind)
            cols, rows = int(Value(body, 70, kind, 1.0)) or 1, int(Value(body, 71, kind, 1.0)) or 1
            stepX, stepY = Value(body, 44, kind, 0.0), Value(body, 45, kind, 0.0)
            for m in range(cols):
                for n in range(rows):
                    p = Placing(sx, 0, 0, sy, -base[0] * sx + m * stepX, -base[1] * sy + n * stepY)
                    p = p.Then(Placing(math.cos(a), -math.sin(a), math.sin(a), math.cos(a),
                                       Value(body, 10, kind), Value(body, 20, kind)))
                    if back:
                        p = p.Then(Placing(-1, 0, 0, 1))
                    Geometry(inner, blocks, tol, drawing, p.Then(place), layer, depth + 1, heights, loose)
            continue
        elif kind in Notes or kind in ("SEQEND",):
            drawing.Skipped[kind] = drawing.Skipped.get(kind, 0) + 1
            continue
        else:
            raise DxfError("The DXF holds a %s, which this tool cannot read. Export only lines, arcs, circles, "
                           "polylines, ellipses and splines." % kind)
        if kind in ("CIRCLE", "ARC", "LWPOLYLINE", "POLYLINE") and Side(body, kind):
            segs = [Placing(-1, 0, 0, 1).Segment(s) for s in segs]
        if segs:
            drawing.Layers.setdefault(layer, []).extend(place.Segment(s) for s in segs)


def ReadDxf(path, loose=lambda layer: False):
    """The Drawing in the file, in the file's own units. loose(layer): True for a layer that is not cut."""
    sections = Sections(Pairs(path))
    if "ENTITIES" not in sections:
        raise DxfError("The DXF holds no drawing (no ENTITIES section).")
    d = Drawing()
    header = sections.get("HEADER", [])
    for k, (code, value) in enumerate(header[:-1]):
        if code == 9 and value.upper() == "$INSUNITS":
            d.UnitCode = int(Num(header[k + 1][1], "$INSUNITS"))
    for kind, body in Entities(sections.get("TABLES", [])):
        if kind == "LAYER" and First(body, 2) is not None:
            if int(Value(body, 70, "LAYER", 0.0)) & 1 or Value(body, 62, "LAYER", 7.0) < 0:
                d.Hidden.add(First(body, 2))
    blocks, name = {}, None
    for kind, body in Entities(sections.get("BLOCKS", [])):
        if kind == "BLOCK":
            name = First(body, 2, "").upper()
            blocks[name] = ((Value(body, 10, kind, 0.0), Value(body, 20, kind, 0.0)), [])
        elif kind == "ENDBLK":
            name = None
        elif name is not None:
            blocks[name][1].append((kind, body))
    # curve tolerance in the file's units
    tol = CurveTol / UnitNames.get(d.UnitCode, ("", 1.0))[1]
    Geometry(Entities(sections["ENTITIES"]), blocks, tol, d, Placing(), None, 0, set(),
             lambda layer: layer in d.Hidden or loose(layer))
    if not d.Layers:
        raise DxfError("The DXF holds no lines, arcs or outlines.")
    return d
