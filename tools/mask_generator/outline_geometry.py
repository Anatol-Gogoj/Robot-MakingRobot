# Closed outlines of a stencil: joining, checking, measuring and comparing them (issue 565). Standard library and numpy.
#
# An outline is an (n, 3) array of [x, y, bulge], closed, counter-clockwise. The bulge belongs to the segment that starts
# at the row (the DXF rule: tangent of a quarter of the arc's angle). Lengths in mm.

import math

import numpy as np

JoinTol = 0.01              # ends this close are one point
SameTol = 0.05              # two outlines are the same when neither leaves the other by more than this
FlatTol = 0.002             # largest distance from an arc to its lines when it is flattened


# ---------------------------------------------------------------- arcs
def ArcOf(x0, y0, x1, y1, b):
    """(cx, cy, r, start angle, signed sweep) of a segment with a bulge."""
    c = math.hypot(x1 - x0, y1 - y0)
    off = c * (1 - b * b) / (4 * b)
    cx = (x0 + x1) / 2 - (y1 - y0) / c * off
    cy = (y0 + y1) / 2 + (x1 - x0) / c * off
    return cx, cy, math.hypot(x0 - cx, y0 - cy), math.atan2(y0 - cy, x0 - cx), 4 * math.atan(b)


def Segments(outline):
    a = np.asarray(outline, float)
    n = np.roll(a, -1, axis=0)
    return [(a[i, 0], a[i, 1], n[i, 0], n[i, 1], a[i, 2]) for i in range(len(a))]


def Flatten(outline, tol=FlatTol):
    """The outline as (n, 2) points, arcs cut into lines within tol."""
    pts = []
    for x0, y0, x1, y1, b in Segments(outline):
        pts.append((x0, y0))
        if abs(b) > 1e-9:
            cx, cy, r, a0, sweep = ArcOf(x0, y0, x1, y1, b)
            step = 2 * math.acos(max(0.0, 1 - tol / r)) if r > tol else math.pi / 2
            n = max(1, int(math.ceil(abs(sweep) / max(step, 1e-3))))
            pts += [(cx + r * math.cos(a0 + sweep * k / n), cy + r * math.sin(a0 + sweep * k / n)) for k in range(1, n)]
    return np.array(pts)


def SignedArea(pts):
    x, y = pts[:, 0], pts[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def Area(outline):
    """Exact, arcs included."""
    a = np.asarray(outline, float)
    total = SignedArea(a[:, :2])
    for x0, y0, x1, y1, b in Segments(a):
        if abs(b) > 1e-9:
            _, _, r, _, sweep = ArcOf(x0, y0, x1, y1, b)
            total += r * r / 2 * (sweep - math.sin(sweep))
    return total


def Reversed(outline):
    a = np.asarray(outline, float)
    return np.column_stack([a[::-1, 0], a[::-1, 1], -np.roll(a[::-1, 2], -1)])


def Oriented(outline):
    return Reversed(outline) if Area(outline) < 0 else np.asarray(outline, float)


def MaxRadius(outline):
    """Farthest point of the outline from the origin, arcs taken exactly: (radius, x, y)."""
    best = (0.0, 0.0, 0.0)
    for x0, y0, x1, y1, b in Segments(outline):
        cands = [(x0, y0)]
        if abs(b) > 1e-9:
            cx, cy, r, a0, sweep = ArcOf(x0, y0, x1, y1, b)
            a = math.atan2(cy, cx)                       # the arc's farthest point lies beyond its center
            turn = (a - a0) % (2 * math.pi) if sweep > 0 else (a0 - a) % (2 * math.pi)
            if turn <= abs(sweep):
                cands.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        for x, y in cands:
            if math.hypot(x, y) > best[0]:
                best = (math.hypot(x, y), x, y)
    return best


# ---------------------------------------------------------------- moving
class Motion:
    """x' = R x + t, R a turn by Deg after an optional mirror left to right (x -> -x)."""

    def __init__(self, deg=0.0, mirror=False, dx=0.0, dy=0.0):
        self.Deg, self.Mirror, self.Dx, self.Dy = (deg + 180.0) % 360.0 - 180.0, bool(mirror), dx, dy
        if self.Deg == -180.0:
            self.Deg = 180.0

    def Matrix(self):
        c, s = math.cos(math.radians(self.Deg)), math.sin(math.radians(self.Deg))
        r = np.array([[c, -s], [s, c]])
        return r @ np.diag([-1.0, 1.0]) if self.Mirror else r

    def Points(self, pts):
        return pts @ self.Matrix().T + np.array([self.Dx, self.Dy])

    def Outline(self, outline):
        a = np.asarray(outline, float)
        out = np.column_stack([self.Points(a[:, :2]), -a[:, 2] if self.Mirror else a[:, 2]])
        return Reversed(out) if self.Mirror else out

    def Inverse(self):
        m = self.Matrix()
        t = -m.T @ np.array([self.Dx, self.Dy])
        # a mirror followed by a turn is its own inverse in the linear part
        return Motion(self.Deg if self.Mirror else -self.Deg, self.Mirror, float(t[0]), float(t[1]))

    def IsNothing(self, tol=SameTol):
        return not self.Mirror and abs(self.Deg) < 0.05 and math.hypot(self.Dx, self.Dy) <= tol

    def OnlyMoves(self):
        return not self.Mirror and abs(self.Deg) < 0.05

    def Near(self, other, reach=40.0):
        """Both put every point within reach of the origin at the same place, within 2 SameTol."""
        if self.Mirror != other.Mirror:
            return False
        corners = np.array([[reach, 0], [-reach, 0], [0, reach], [0, -reach]])
        return float(np.max(np.hypot(*(self.Points(corners) - other.Points(corners)).T))) <= 2 * SameTol

    def Text(self):
        parts = []
        turn = self.Deg
        if self.Mirror:
            if abs(abs(turn) - 180.0) < 0.05:
                parts.append("mirrored front to back")
                turn = 0.0
            else:
                parts.append("mirrored left to right")
        if abs(turn) >= 0.05:
            half = abs(abs(turn) - 180.0) < 0.05
            parts.append("turned half a turn" if half else "turned %.1f deg %s" % (
                abs(turn), "counter-clockwise" if turn > 0 else "clockwise"))
        if self.OnlyMoves() or not parts:
            parts.append("moved %.2f mm to the %s and %.2f mm to the %s" % (
                abs(self.Dx), "right" if self.Dx >= 0 else "left", abs(self.Dy), "back" if self.Dy >= 0 else "front"))
        elif math.hypot(self.Dx, self.Dy) > SameTol:
            parts.append("moved (%.2f, %.2f) mm" % (round(self.Dx, 2) + 0.0, round(self.Dy, 2) + 0.0))
        return " and ".join(parts)


def Moved(outlines, motion):
    return [motion.Outline(o) for o in outlines]


# ---------------------------------------------------------------- joining loose segments
def Join(segments, tol=JoinTol):
    """(outlines, problems). Order and direction of the segments do not matter. A problem is (text, x, y)."""
    segs = [s for s in segments if math.hypot(s[2] - s[0], s[3] - s[1]) > tol or abs(s[4]) > 1.0]
    if not segs:
        return [], [("nothing but points", 0.0, 0.0)]
    ends = np.array([[s[0], s[1]] for s in segs] + [[s[2], s[3]] for s in segs])
    node, where = np.full(len(ends), -1), []
    cells = {}
    for i, (x, y) in enumerate(ends):
        kx, ky = int(math.floor(x / tol)), int(math.floor(y / tol))
        for cx in (kx - 1, kx, kx + 1):
            for cy in (ky - 1, ky, ky + 1):
                for j in cells.get((cx, cy), ()):
                    if node[i] < 0 and math.hypot(where[j][0] - x, where[j][1] - y) <= tol:
                        node[i] = j
        if node[i] < 0:
            node[i] = len(where)
            where.append((x, y))
            cells.setdefault((kx, ky), []).append(int(node[i]))
    m, problems, seen, at = len(segs), [], {}, {}
    for i, s in enumerate(segs):
        a, b = int(node[i]), int(node[i + m])
        key = (a, b, round(s[4], 3)) if a <= b else (b, a, round(-s[4], 3))
        if a == b:
            problems.append(("a line that starts and ends at the same point", s[0], s[1]))
        if key in seen:
            problems.append(("a line drawn twice", (s[0] + s[2]) / 2, (s[1] + s[3]) / 2))
        seen[key] = i
        at.setdefault(a, []).append(i)
        at.setdefault(b, []).append(i)
    if problems:
        return [], problems
    for n, users in at.items():
        if len(users) == 1:
            problems.append(("an open end: the outline is not closed", where[n][0], where[n][1]))
        elif len(users) > 2:
            problems.append(("%d lines meet in one point" % len(users), where[n][0], where[n][1]))
    if problems:
        return [], problems
    left, outlines = set(range(m)), []
    while left:
        i = min(left)
        start = here = int(node[i])
        rows = []
        while True:
            left.discard(i)
            a, b, s = int(node[i]), int(node[i + m]), segs[i]
            forward = a == here
            rows.append((where[here][0], where[here][1], s[4] if forward else -s[4]))
            here = b if forward else a
            if here == start:
                break
            i = next(j for j in at[here] if j in left)
        outlines.append(np.array(rows))
    out = []
    for o in outlines:
        if abs(Area(o)) < tol * tol:
            problems.append(("an outline without any area", o[0][0], o[0][1]))
        else:
            out.append(Oriented(o))
    return out, problems


# ---------------------------------------------------------------- distances
def Edges(pts):
    return pts, np.roll(pts, -1, axis=0)


def ToSegments(points, a, b, chunk=2048):
    """For each point: (distance to the nearest segment a-b, its index, the nearest point)."""
    d = b - a
    l2 = np.maximum(np.sum(d * d, axis=1), 1e-18)
    dist, idx, near = np.empty(len(points)), np.empty(len(points), int), np.empty((len(points), 2))
    for i in range(0, len(points), chunk):
        p = points[i:i + chunk]
        t = np.clip(((p[:, None, 0] - a[None, :, 0]) * d[None, :, 0] + (p[:, None, 1] - a[None, :, 1]) * d[None, :, 1]) / l2, 0, 1)
        qx, qy = a[None, :, 0] + t * d[None, :, 0], a[None, :, 1] + t * d[None, :, 1]
        e = np.hypot(p[:, None, 0] - qx, p[:, None, 1] - qy)
        k = np.argmin(e, axis=1)
        r = np.arange(len(p))
        dist[i:i + chunk], idx[i:i + chunk] = e[r, k], k
        near[i:i + chunk] = np.column_stack([qx[r, k], qy[r, k]])
    return dist, idx, near


def Samples(pts, step):
    """Points along a closed polygon, its corners included, at most step apart: (points, segment index, position)."""
    a, b = Edges(pts)
    out, seg, pos, s = [], [], [], 0.0
    for i in range(len(a)):
        l = math.hypot(*(b[i] - a[i]))
        n = max(1, int(math.ceil(l / step)))
        for k in range(n):
            out.append(a[i] + (b[i] - a[i]) * k / n)
            seg.append(i)
            pos.append(s + l * k / n)
        s += l
    return np.array(out), np.array(seg), np.array(pos), s


def Inside(points, polygons):
    """Even-odd test against all polygons together."""
    points = np.atleast_2d(points)
    odd = np.zeros(len(points), bool)
    for pts in polygons:
        a, b = Edges(pts)
        for i in range(0, len(points), 4096):
            x, y = points[i:i + 4096, 0][:, None], points[i:i + 4096, 1][:, None]
            up = (a[None, :, 1] > y) != (b[None, :, 1] > y)
            with np.errstate(divide="ignore", invalid="ignore"):
                cross = a[None, :, 0] + (y - a[None, :, 1]) * (b[None, :, 0] - a[None, :, 0]) / (b[None, :, 1] - a[None, :, 1])
            odd[i:i + 4096] ^= (np.sum(up & (x < cross), axis=1) % 2).astype(bool)
    return odd


def Deviation(p, q):
    """Largest distance between two flattened closed outlines, measured both ways."""
    return max(float(np.max(ToSegments(Samples(p, 0.5)[0], *Edges(q))[0])),
               float(np.max(ToSegments(Samples(q, 0.5)[0], *Edges(p))[0])))


# ---------------------------------------------------------------- comparing whole stencils
class Shape:
    """A stencil's cut outlines, prepared for comparing."""

    def __init__(self, outlines):
        self.Outlines = [Oriented(o) for o in outlines]
        self.Flat = [Flatten(o) for o in self.Outlines]
        self.Areas = np.array([Area(o) for o in self.Outlines])
        self.Centers = np.array([Centroid(f) for f in self.Flat])
        self.Center = (self.Areas @ self.Centers) / self.Areas.sum()
        self.Length = np.array([float(np.sum(np.hypot(*(np.roll(f, -1, 0) - f).T))) for f in self.Flat])


def Centroid(pts):
    x, y = pts[:, 0], pts[:, 1]
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    c = x * yn - xn * y
    return np.array([np.sum((x + xn) * c), np.sum((y + yn) * c)]) / (3 * np.sum(c))


def Off(a, b, motion=None, tol=SameTol):
    """Largest deviation of Shape a (after motion) from Shape b, or None when they do not match outline by outline."""
    if len(a.Flat) != len(b.Flat):
        return None
    flat = [motion.Points(f) if motion else f for f in a.Flat]
    centers = np.array([motion.Points(c[None])[0] for c in a.Centers]) if motion else a.Centers
    left, worst = set(range(len(b.Flat))), 0.0
    for i in range(len(flat)):
        best = None
        for j in sorted(left, key=lambda j: float(np.hypot(*(centers[i] - b.Centers[j])))):
            if np.hypot(*(centers[i] - b.Centers[j])) > 4 * tol + 0.01 * math.sqrt(b.Areas[j]):
                break
            if abs(a.Areas[i] - b.Areas[j]) > tol * (a.Length[i] + b.Length[j]):
                continue
            d = Deviation(flat[i], b.Flat[j])
            if d <= tol and (best is None or d < best[0]):
                best = (d, j)
        if best is None:
            return None
        worst = max(worst, best[0])
        left.discard(best[1])
    return worst


def Same(a, b, tol=SameTol):
    return Off(a, b, None, tol) is not None


def FindMotion(a, b, tol=SameTol):
    """The simplest Motion that lays Shape a on Shape b, or None. A turn or a move is preferred to a mirror, and of several
    turns that fit (a symmetric stencil) the smallest."""
    if len(a.Flat) != len(b.Flat) or abs(a.Areas.sum() - b.Areas.sum()) > tol * (a.Length.sum() + b.Length.sum()):
        return None
    if np.any(np.abs(np.sort(a.Areas) - np.sort(b.Areas)) > tol * 2 * max(a.Length.max(), b.Length.max())):
        return None
    segA = np.vstack([Edges(f)[0] for f in b.Flat]), np.vstack([Edges(f)[1] for f in b.Flat])
    step = max(0.25, a.Length.sum() / 1500)
    ptsA = np.vstack([Samples(f, step)[0] for f in a.Flat])
    ptsB = np.vstack([Samples(f, step)[0] for f in b.Flat])
    few = ptsA[::len(ptsA) // 150 + 1]

    def Spectrum(pts, center):
        d = pts - center
        r, t = np.hypot(d[:, 0], d[:, 1]), np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360.0
        h = np.zeros((40, 720))
        np.add.at(h, (np.minimum((r / (rMax / 39.0)).astype(int), 39), (t * 2).astype(int) % 720), 1.0)
        return np.fft.rfft(h + np.roll(h, 1, axis=1) + np.roll(h, -1, axis=1), axis=1)

    rMax = max(np.max(np.hypot(*(ptsA - a.Center).T)), np.max(np.hypot(*(ptsB - b.Center).T))) + 1e-9
    found = []
    for mirror in (False, True):
        flip = Motion(0.0, mirror)
        pts, center = flip.Points(ptsA), flip.Points(a.Center[None])[0]
        score = np.fft.irfft(np.sum(np.conj(Spectrum(pts, center)) * Spectrum(ptsB, b.Center), axis=0), 720)
        peaks = [k for k in range(720) if score[k] >= score[k - 1] and score[k] >= score[(k + 1) % 720]]
        peaks = sorted(peaks, key=lambda k: -score[k])[:24]
        for deg in [0.0, 90.0, 180.0, -90.0] + [k / 2.0 for k in peaks]:
            m = Motion(deg, mirror, *(float(v) for v in b.Center - Motion(deg).Points(center[None])[0]))
            m, rms = Fit(few, segA, m)                                        # with few points first: most guesses end here
            if rms > 0.5:
                continue
            m, _ = Fit(ptsA, segA, m)
            if Off(a, b, m, tol) is not None:
                found.append(m)
        if found:
            break
    if not found:
        return None

    def Plainness(m):
        turn = min(abs(m.Deg), 180.0 - abs(m.Deg)) if m.Mirror else abs(m.Deg)
        return round(turn, 1), round(abs(m.Deg), 1), math.hypot(m.Dx, m.Dy)

    best = min(found, key=Plainness)
    # a turn that is zero within the tolerance is reported as a plain move
    for deg in (0.0, 90.0, 180.0, -90.0):
        if abs((best.Deg - deg + 180.0) % 360.0 - 180.0) < 0.2:
            c = Motion(deg, best.Mirror).Points(a.Center[None])[0]
            m = Motion(deg, best.Mirror, *(float(v) for v in b.Center - c))
            if Off(a, b, m, tol) is not None:
                return m
    return best


def Fit(pts, seg, m):
    """Improve a first guess by moving the points onto their nearest places on the other outline: (motion, rms distance)."""
    last = None
    for _ in range(25):
        p = m.Points(pts)
        d, _, q = ToSegments(p, *seg)
        rms = float(np.sqrt(np.mean(d * d)))
        if last is None and rms > 3.0:
            break
        if rms < 1e-5 or (last is not None and last - rms < 1e-6):
            break
        last = rms
        pc, qc = p.mean(axis=0), q.mean(axis=0)
        u, v = p - pc, q - qc
        turn = math.atan2(float(np.sum(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0])), float(np.sum(u * v)))
        r = Motion(math.degrees(turn))
        shift = qc - r.Points((pc - np.array([m.Dx, m.Dy]))[None])[0]
        m = Motion(m.Deg + math.degrees(turn), m.Mirror, float(shift[0]), float(shift[1]))
    return m, rms


# ---------------------------------------------------------------- centering
def EnclosingCircle(points):
    """Center and radius of the smallest circle around the points (Welzl, in a fixed order)."""
    pts = np.unique(np.round(points, 6), axis=0)
    pts = pts[np.random.RandomState(565).permutation(len(pts))]

    def Of2(a, b):
        c = (a + b) / 2
        return c[0], c[1], math.hypot(*(a - c))

    def Of3(a, b, c):
        ax, ay = b - a
        bx, by = c - a
        d = 2 * (ax * by - ay * bx)
        if abs(d) < 1e-12:
            return max((Of2(a, b), Of2(a, c), Of2(b, c)), key=lambda k: k[2])
        ux = (by * (ax * ax + ay * ay) - ay * (bx * bx + by * by)) / d
        uy = (ax * (bx * bx + by * by) - bx * (ax * ax + ay * ay)) / d
        return a[0] + ux, a[1] + uy, math.hypot(ux, uy)

    def Next(k, start, end):
        bad = np.nonzero(np.hypot(pts[start:end, 0] - k[0], pts[start:end, 1] - k[1]) > k[2] + 1e-7)[0]
        return start + int(bad[0]) if len(bad) else None

    k = (pts[0][0], pts[0][1], 0.0)
    i = Next(k, 1, len(pts))
    while i is not None:
        k = (pts[i][0], pts[i][1], 0.0)
        j = Next(k, 0, i)
        while j is not None:
            k = Of2(pts[i], pts[j])
            h = Next(k, 0, j)
            while h is not None:
                k = Of3(pts[i], pts[j], pts[h])
                h = Next(k, h + 1, j)
            j = Next(k, j + 1, i)
        i = Next(k, i + 1, len(pts))
    return float(k[0]), float(k[1]), float(k[2])


# ---------------------------------------------------------------- areas shared by two stencils
def Rows(polygons, ys):
    """For each height y: the sorted x where the polygons' outlines cross it (even-odd)."""
    a = np.vstack([Edges(p)[0] for p in polygons]) if polygons else np.empty((0, 2))
    b = np.vstack([Edges(p)[1] for p in polygons]) if polygons else np.empty((0, 2))
    out = []
    for y in ys:
        hit = (a[:, 1] > y) != (b[:, 1] > y)
        p, q = a[hit], b[hit]
        out.append(np.sort(p[:, 0] + (y - p[:, 1]) * (q[:, 0] - p[:, 0]) / (q[:, 1] - p[:, 1])))
    return out


def SharedLength(u, v):
    """Length common to two sorted lists of interval ends."""
    i = j = 0
    total = 0.0
    while i + 1 < len(u) and j + 1 < len(v):
        lo, hi = max(u[i], v[j]), min(u[i + 1], v[j + 1])
        total += max(0.0, hi - lo)
        if u[i + 1] < v[j + 1]:
            i += 2
        else:
            j += 2
    return total


def SharedArea(p, q, step=0.02):
    """Area common to two sets of polygons (each set without overlaps in itself)."""
    if not p or not q:
        return 0.0
    y0 = max(min(f[:, 1].min() for f in p), min(f[:, 1].min() for f in q))
    y1 = min(max(f[:, 1].max() for f in p), max(f[:, 1].max() for f in q))
    x0 = max(min(f[:, 0].min() for f in p), min(f[:, 0].min() for f in q))
    x1 = min(max(f[:, 0].max() for f in p), max(f[:, 0].max() for f in q))
    if y1 <= y0 or x1 <= x0:
        return 0.0
    n = max(1, int(math.ceil((y1 - y0) / step)))
    h = (y1 - y0) / n
    ys = y0 + h * (np.arange(n) + 0.5)
    return h * sum(SharedLength(u, v) for u, v in zip(Rows(p, ys), Rows(q, ys)))
