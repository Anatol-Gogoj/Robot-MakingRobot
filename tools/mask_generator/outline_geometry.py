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
def OpenEnds(points):
    """The problems for open ends: a missing line leaves two, so the nearest ones are named together."""
    p = np.array(points[:200], float).reshape(-1, 2)                       # a message lists a few; more would only take time
    far = np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1))
    out, free = [], set(range(len(p)))
    for a, b in sorted(((a, b) for a in range(len(p)) for b in range(a + 1, len(p))), key=lambda k: far[k]):
        if a in free and b in free:
            free -= {a, b}
            out.append(("a line is missing or too short: one open end at x %.2f, y %.2f and the other" % tuple(p[a]), *p[b]))
    return out + [("an open end: the outline is not closed", *p[a]) for a in sorted(free)]


def Join(segments, tol=JoinTol):
    """(outlines, problems). Order and direction of the segments do not matter. A problem is (text, x, y). Ends that meet
    exactly are joined first; only ends that are then still open are joined over a gap up to tol, so an outline of very short
    lines stays as it is."""
    exact = 1e-4
    ends = np.array([[s[0], s[1]] for s in segments] + [[s[2], s[3]] for s in segments]).reshape(-1, 2)
    n, node, where, cells = len(segments), np.full(2 * len(segments), -1), [], {}
    for i, (x, y) in enumerate(ends):
        kx, ky = int(math.floor(x / exact)), int(math.floor(y / exact))
        for cell in ((cx, cy) for cx in (kx - 1, kx, kx + 1) for cy in (ky - 1, ky, ky + 1)):
            for j in cells.get(cell, ()):
                if node[i] < 0 and math.hypot(where[j][0] - x, where[j][1] - y) <= exact:
                    node[i] = j
        if node[i] < 0:
            node[i] = len(where)
            where.append((x, y))
            cells.setdefault((kx, ky), []).append(int(node[i]))
    keep = [i for i in range(n) if node[i] != node[i + n] or abs(segments[i][4]) > 1.0]           # no lines of zero length
    if not keep:
        return [], [("nothing but points", 0.0, 0.0)]
    segs = [segments[i] for i in keep]
    node = np.array([node[i] for i in keep] + [node[i + n] for i in keep])
    count = np.bincount(node, minlength=len(where))
    free = [k for k in range(len(where)) if count[k] == 1]
    pairs = sorted((math.hypot(where[a][0] - where[b][0], where[a][1] - where[b][1]), a, b)
                   for k, a in enumerate(free) for b in free[k + 1:] if abs(where[a][0] - where[b][0]) <= tol)
    met = set()
    for gap, a, b in pairs:
        if gap <= tol and a not in met and b not in met:
            met |= {a, b}
            node[node == b] = a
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
    problems += OpenEnds([where[n] for n, users in at.items() if len(users) == 1])
    for n, users in at.items():
        if len(users) > 2:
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
            out.append(Oriented(Simpler(o)))
    return out, problems


def Simpler(outline, tol=FlatTol):
    """The outline without corners that lie within tol of the straight line past them (a curve saved as very many lines)."""
    n = len(outline)
    straight = np.abs(outline[:, 2]) < 1e-9
    if n < 16 or np.count_nonzero(straight) < 12:
        return outline
    # start at a corner that stays: the farthest one from the center
    first = int(np.argmax(np.hypot(*(outline[:, :2] - outline[:, :2].mean(axis=0)).T)))
    o = np.roll(outline, -first, axis=0)
    straight = np.roll(straight, -first)
    keep, last = [0], 0
    for i in range(1, n):
        a, b = o[last, :2], o[(i + 1) % n, :2]
        d, between = b - a, o[last + 1:i + 1, :2] - a
        size = math.hypot(*d)
        flat = size > 1e-9 and np.all(straight[last:i + 1]) and np.max(np.abs(between[:, 0] * d[1] - between[:, 1] * d[0])) / size <= tol
        if not flat or i - last > 200:
            keep.append(i)
            last = i
    return o[keep] if len(keep) >= 3 else outline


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
        self.Points = [Samples(f, 0.5)[0] for f in self.Flat]


def Centroid(pts):
    x, y = pts[:, 0], pts[:, 1]
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    c = x * yn - xn * y
    return np.array([np.sum((x + xn) * c), np.sum((y + yn) * c)]) / (3 * np.sum(c))


def Off(a, b, motion=None, tol=SameTol):
    """Largest deviation of Shape a (after motion) from Shape b, or None when they do not match outline by outline."""
    if len(a.Flat) != len(b.Flat):
        return None
    m = motion or Motion()
    centers = m.Points(a.Centers)
    far = np.hypot(centers[:, None, 0] - b.Centers[None, :, 0], centers[:, None, 1] - b.Centers[None, :, 1])
    near = (far <= 4 * tol + 0.01 * np.sqrt(b.Areas)[None]) & (
        np.abs(a.Areas[:, None] - b.Areas[None]) <= tol * (a.Length[:, None] + b.Length[None]))
    if not np.all(near.any(axis=1)) or not np.all(near.any(axis=0)):
        return None
    left, worst = set(range(len(b.Flat))), 0.0
    for i in range(len(a.Flat)):
        best = None
        for j in sorted((j for j in np.nonzero(near[i])[0] if j in left), key=lambda j: far[i, j]):
            d = max(float(np.max(ToSegments(m.Points(a.Points[i]), *Edges(b.Flat[j]))[0])),
                    float(np.max(ToSegments(b.Points[j], *Edges(m.Points(a.Flat[i])))[0])))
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
    """The simplest Motion that lays Shape a on Shape b, or None. A turn or a move is preferred to a mirror."""
    plain, mirrored = FindMotions(a, b, tol)
    return plain or mirrored


def FindMotions(a, b, tol=SameTol):
    """(the simplest Motion without a mirror that lays Shape a on Shape b, the simplest one with a mirror), each None when
    there is none. A symmetric stencil has both. Of several turns that fit, the smallest."""
    if len(a.Flat) != len(b.Flat) or abs(a.Areas.sum() - b.Areas.sum()) > tol * (a.Length.sum() + b.Length.sum()):
        return None, None
    if np.any(np.abs(np.sort(a.Areas) - np.sort(b.Areas)) > tol * 2 * max(a.Length.max(), b.Length.max())):
        return None, None
    if np.any(np.abs(np.sort(a.Length) - np.sort(b.Length)) > 0.05 * b.Length.max()):
        return None, None
    reach = np.hypot(*(a.Centers - a.Center).T)
    guesses = GuessByCenters if len(a.Flat) > 1 and reach.max() > 2.0 else GuessByOutline

    def Plainness(m):
        turn = min(abs(m.Deg), 180.0 - abs(m.Deg)) if m.Mirror else abs(m.Deg)
        return round(turn, 1), round(abs(m.Deg), 1), math.hypot(m.Dx, m.Dy)

    out = []
    for mirror in (False, True):
        found = [m for m in guesses(a, b, mirror, tol) if Off(a, b, m, tol) is not None]
        best = min(found, key=Plainness) if found else None
        # a turn that is zero within the tolerance is reported as a plain move
        for deg in (0.0, 90.0, 180.0, -90.0) if best else ():
            if abs((best.Deg - deg + 180.0) % 360.0 - 180.0) < 0.2:
                m = Placed(a, b, deg, mirror)
                if Off(a, b, m, tol) is not None:
                    best = m
                    break
        out.append(best)
    return tuple(out)


def Placed(a, b, deg, mirror):
    """The Motion with this turn that puts the center of Shape a on that of Shape b."""
    c = Motion(deg, mirror).Points(a.Center[None])[0]
    return Motion(deg, mirror, *(float(v) for v in b.Center - c))


def GuessByCenters(a, b, mirror, tol):
    """Motions that lay the centers of a's outlines on those of b's: one outline of a can only go to outlines of b with the
    same area at the same distance from the middle, and that gives the turn."""
    u, v = a.Centers - a.Center, b.Centers - b.Center
    ru, rv = np.hypot(*u.T), np.hypot(*v.T)
    fits = (np.abs(ru[:, None] - rv[None]) < 4 * tol) & (np.abs(a.Areas[:, None] - b.Areas[None]) <= tol * (a.Length[:, None] + b.Length[None]))
    if not np.all(fits.any(axis=1)):
        return []
    far = np.nonzero(ru > 0.5 * ru.max())[0]
    i = far[np.argmin(fits[far].sum(axis=1))]
    p = Motion(0.0, mirror).Points(u)
    out = []
    for j in np.nonzero(fits[i])[0]:
        deg = math.degrees(math.atan2(v[j, 1], v[j, 0]) - math.atan2(p[i, 1], p[i, 0]))
        m = Placed(a, b, deg, mirror)
        q = m.Points(a.Centers)
        d = np.hypot(q[:, None, 0] - b.Centers[None, :, 0], q[:, None, 1] - b.Centers[None, :, 1])
        k = np.argmin(d, axis=1)
        if d[np.arange(len(k)), k].max() > 10 * tol or len(set(k.tolist())) < len(k):
            continue
        # the best turn for all centers together
        w = b.Centers[k] - b.Center
        q = q - b.Center
        more = math.degrees(math.atan2(float(np.sum(q[:, 0] * w[:, 1] - q[:, 1] * w[:, 0])), float(np.sum(q * w))))
        m = Placed(a, b, m.Deg + more, mirror)
        if ru.max() < 10.0:                              # close centers give a poor turn: use the outlines themselves
            pts, seg = np.vstack(a.Points), (np.vstack(b.Flat), np.vstack([Edges(f)[1] for f in b.Flat]))
            m = Fit(pts[::len(pts) // 400 + 1], seg, m)[0]
        out.append(m)
    return out


def GuessByOutline(a, b, mirror, tol):
    """Motions for one outline, or for outlines around one middle: the turns at which their distances from it agree best."""
    seg = np.vstack(b.Flat), np.vstack([Edges(f)[1] for f in b.Flat])
    step = max(0.25, a.Length.sum() / 1500)
    ptsA, ptsB = (np.vstack([Samples(f, step)[0] for f in s.Flat]) for s in (a, b))
    few = ptsA[::len(ptsA) // 150 + 1]
    rMax = max(np.max(np.hypot(*(ptsA - a.Center).T)), np.max(np.hypot(*(ptsB - b.Center).T))) + 1e-9

    def Spectrum(pts, center):
        d = pts - center
        r, t = np.hypot(d[:, 0], d[:, 1]), np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360.0
        h = np.zeros((40, 720))
        np.add.at(h, (np.minimum((r / (rMax / 39.0)).astype(int), 39), (t * 2).astype(int) % 720), 1.0)
        return np.fft.rfft(h + np.roll(h, 1, axis=1) + np.roll(h, -1, axis=1), axis=1)

    flip = Motion(0.0, mirror)
    score = np.fft.irfft(np.sum(np.conj(Spectrum(flip.Points(ptsA), flip.Points(a.Center[None])[0])) * Spectrum(ptsB, b.Center), axis=0), 720)
    peaks = [k for k in range(720) if score[k] >= score[k - 1] and score[k] >= score[(k + 1) % 720]]
    out = []
    for deg in [0.0, 90.0, 180.0, -90.0] + [k / 2.0 for k in sorted(peaks, key=lambda k: -score[k])[:24]]:
        m, rms = Fit(few, seg, Placed(a, b, deg, mirror))                      # with few points first: most guesses end here
        if rms <= 0.5:
            out.append(Fit(ptsA, seg, m)[0])
    return out


def Likeness(p, q):
    """0 to 1: the area two sets of flattened outlines share, over the area they cover together."""
    shared = SharedArea(p, q, 0.1)
    return shared / max(sum(abs(SignedArea(f)) for f in p) + sum(abs(SignedArea(f)) for f in q) - shared, 1e-9)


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
