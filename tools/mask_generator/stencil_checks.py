# What a stencil drawing must meet before it becomes a mask, and what P and N make together (issue 565).
#
# Every limit is in Limits. A mask frame file can replace any of them ("Limits" in the frame file), so a new pad or nozzle
# needs no change here.

import math

import numpy as np

import outline_geometry as G

Limits = dict(
    # From issue 565, for the head's foam pad (issue 580): its edge can end at about r 34.5 when the smallest allowed disc
    # sits fully to one side, and r 33.3 is the farthest corner whose pressure was calculated. No stamp has been made yet;
    # a stamp test with the foam pad sets the final values.
    RefuseR=34.5, WarnR=33.3,
    # The CNT area is a second check: it ends at r 37.5, and the filter can sit up to 1.05 off center (0.5 + 0.25 + 0.3,
    # nominal gaps added up). How well the CNT area is centered on the filter is not measured and may lower it.
    CntR=36.4,
    # ASSUMED, no print or stamp test behind them: a 0.4 nozzle, so a line of about 0.45, and a stencil 0.1 thick
    OpeningMin=0.4, OpeningWarn=1.0,           # narrowest place of an opening: refuse under Min, warn under Warn
    BridgeMin=0.9, BridgeWarn=2.0,             # material between two openings: two lines wide at least
    BridgeSlender=20.0,                        # warn when a narrow bridge is this many times longer than wide
    TongueWarn=2.5, TongueRefuse=6.0,          # tongue held at one end: its area / (width of its neck squared), about
                                               # its length over its width
    TongueArea=1.0,                            # smaller tongues are not looked at, mm2
    ContactMin=4.0,                            # bare contact area an electrode must keep outside the other polarity, mm2
    InchSize=3.2,                              # a drawing in mm no larger than this may be in inches (81 mm / 25.4)
)


class Finding:
    def __init__(self, level, text, x=None, y=None):
        self.Level, self.Text, self.X, self.Y = level, text, x, y          # "refuse", "warn" or "note"

    def __repr__(self):
        return "%s: %s" % (self.Level, self.Text)


def At(x, y):
    return "at x %.2f, y %.2f" % (x, y)


def Crossings(flat):
    """Points where outlines cross, touch or run on top of each other."""
    a = np.vstack([G.Edges(f)[0] for f in flat])
    b = np.vstack([G.Edges(f)[1] for f in flat])
    owner = np.concatenate([np.full(len(f), i) for i, f in enumerate(flat)])
    place = np.concatenate([np.arange(len(f)) for f in flat])
    count = np.array([len(f) for f in flat])[owner]
    out = []

    def Side(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])

    n = len(a)
    for i in range(0, n, 256):
        k = slice(i, min(i + 256, n))
        p, q = a[k][:, None], b[k][:, None]
        d1, d2 = Side(p, q, a[None]), Side(p, q, b[None])
        d3, d4 = Side(a[None], b[None], p), Side(a[None], b[None], q)
        gap = np.abs(place[k][:, None] - place[None])
        near = (owner[k][:, None] == owner[None]) & (np.minimum(gap, count[None] - gap) <= 1)
        hit = (d1 * d2 < 0) & (d3 * d4 < 0) & ~near & (np.arange(i, k.stop)[:, None] < np.arange(n)[None])
        for r, c in zip(*np.nonzero(hit)):
            t = d1[r, c] / (d1[r, c] - d2[r, c])
            out.append(tuple(a[c] + t * (b[c] - a[c])))
    if out:
        return out
    # corners that lie on another line: outlines that touch or share an edge
    along = np.concatenate([np.concatenate([[0.0], np.cumsum(np.hypot(*(np.roll(f, -1, 0) - f).T))[:-1]]) for f in flat])
    size = np.hypot(*(b - a).T)
    total = np.array([np.sum(np.hypot(*(np.roll(f, -1, 0) - f).T)) for f in flat])[owner]
    d = b - a
    l2 = np.maximum(np.sum(d * d, axis=1), 1e-18)
    for i in range(n):
        t = np.clip(((a[i, 0] - a[:, 0]) * d[:, 0] + (a[i, 1] - a[:, 1]) * d[:, 1]) / l2, 0, 1)
        e = np.hypot(a[i, 0] - a[:, 0] - t * d[:, 0], a[i, 1] - a[:, 1] - t * d[:, 1])
        s = np.abs(along + t * size - along[i])
        near = (owner == owner[i]) & (np.minimum(s, total - s) <= 0.05)
        if np.any((e < 0.003) & ~near):
            out.append(tuple(a[i]))
    return out


def FacingWidths(flat, inward, step=0.1):
    """For each place along the outlines: the distance to the boundary that faces it across the opening (inward) or across
    the material (not inward). Rows of (width, x, y, x on the other side, y, outline, other outline), narrowest first.
    Faces that meet in a corner are no width: along the same outline the way round must be 5 times the width."""
    a = np.vstack([G.Edges(f)[0] for f in flat])
    b = np.vstack([G.Edges(f)[1] for f in flat])
    owner = np.concatenate([np.full(len(f), i) for i, f in enumerate(flat)])
    size = np.hypot(*(b - a).T)
    keep = size > 1e-9
    starts = np.concatenate([np.concatenate([[0.0], np.cumsum(np.hypot(*(np.roll(f, -1, 0) - f).T))[:-1]]) for f in flat])
    a, b, owner, size, starts = a[keep], b[keep], owner[keep], size[keep], starts[keep]
    d = b - a
    normal = np.column_stack([-d[:, 1], d[:, 0]]) / size[:, None] * (1.0 if inward else -1.0)
    total = np.array([np.sum(np.hypot(*(np.roll(f, -1, 0) - f).T)) for f in flat])
    pts, seg, along = [], [], []
    for i in range(len(a)):
        n = max(1, int(math.ceil(size[i] / step)))
        for k in range(n):
            t = (k + 0.5) / n
            pts.append(a[i] + t * d[i])
            seg.append(i)
            along.append(starts[i] + t * size[i])
    pts, seg, along = np.array(pts), np.array(seg), np.array(along)
    l2 = size ** 2
    rows = []
    for i in range(0, len(pts), 512):
        p, s = pts[i:i + 512], seg[i:i + 512]
        t = np.clip(((p[:, None, 0] - a[None, :, 0]) * d[None, :, 0] + (p[:, None, 1] - a[None, :, 1]) * d[None, :, 1]) / l2, 0, 1)
        qx, qy = a[None, :, 0] + t * d[None, :, 0] - p[:, None, 0], a[None, :, 1] + t * d[None, :, 1] - p[:, None, 1]
        w = np.hypot(qx, qy)
        ahead = qx * normal[s][:, None, 0] + qy * normal[s][:, None, 1]
        facing = normal[s] @ normal.T < -0.5
        way = np.abs(starts[None] + t * size[None] - along[i:i + 512][:, None])
        way = np.minimum(way, total[owner][None] - way)
        same = owner[s][:, None] == owner[None]
        w = np.where(facing & (ahead > 0.7 * w) & (w > 1e-9) & (~same | (way > 5 * w)), w, np.inf)
        k = np.argmin(w, axis=1)
        r = np.arange(len(p))
        for j in np.nonzero(np.isfinite(w[r, k]))[0]:
            rows.append((float(w[j, k[j]]), float(p[j, 0]), float(p[j, 1]), float(p[j, 0] + qx[j, k[j]]),
                         float(p[j, 1] + qy[j, k[j]]), int(owner[s[j]]), int(owner[k[j]])))
    rows.sort()
    if not rows:
        return rows
    mid = np.array([[(r[1] + r[3]) / 2, (r[2] + r[4]) / 2] for r in rows])
    ok = G.Inside(mid, flat) == inward
    return [r for r, good in zip(rows, ok) if good]


def SmallestSpan(pts):
    """The least width of an outline between two parallel lines."""
    best = math.inf
    d = np.roll(pts, -1, 0) - pts
    l = np.hypot(*d.T)
    n = np.column_stack([-d[:, 1], d[:, 0]])[l > 1e-9] / l[l > 1e-9][:, None]
    for i in range(0, len(n), 256):
        h = n[i:i + 256] @ pts.T
        best = min(best, float(np.min(h.max(axis=1) - h.min(axis=1))))
    return best


def WorstTongue(flat, smallest):
    """The most slender piece of material that is held at one end only: (slenderness, area, neck, x, y) or None. The chord
    across its neck cuts it off, so slenderness = area / neck^2 also finds a big head on a thin neck."""
    worst = None
    for f in flat:
        length = float(np.sum(np.hypot(*(np.roll(f, -1, 0) - f).T)))
        p = G.Samples(f, max(0.25, length / 700))[0]
        p = p[::len(p) // 1200 + 1]                      # a curve drawn as very many short lines
        n = len(p)
        cross = p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]
        run = np.concatenate([[0.0], np.cumsum(cross)])
        whole = run[-1]
        i, j = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
        way = np.where(j > i, run[j] - run[i], run[j] - run[i] + whole)
        area = 0.5 * (way + p[j, 0] * p[i, 1] - p[i, 0] * p[j, 1])            # outline from i to j, back along the chord
        neck2 = (p[i, 0] - p[j, 0]) ** 2 + (p[i, 1] - p[j, 1]) ** 2
        slender = np.where((i != j) & (area < -smallest) & (neck2 > 1e-6), -area / np.maximum(neck2, 1e-6), 0.0)
        order = np.argsort(slender, axis=None)[::-1]
        tried = 0
        for k in order:
            r, c = divmod(int(k), n)
            s = float(slender[r, c])
            if s <= (worst[0] if worst else 1.0) or tried > 4000:
                break
            tried += 1
            t = np.linspace(0.02, 0.98, 25)[:, None]
            if np.any(G.Inside(p[r] + t * (p[c] - p[r]), flat)):
                continue                                                      # the chord crosses an opening
            mid = (p[r] + p[c]) / 2
            worst = (s, -float(area[r, c]), math.sqrt(float(neck2[r, c])), float(mid[0]), float(mid[1]))
            break
    return worst


def CheckOutlines(outlines, limits, what="opening"):
    """Findings about the shape alone; they do not depend on where the drawing's zero is."""
    out = []
    if not outlines:
        return [Finding("refuse", "The drawing holds no %s." % what)]
    flat = [G.Flatten(o) for o in outlines]
    for x, y in Crossings([G.Flatten(o, 0.005) for o in outlines])[:5]:
        out.append(Finding("refuse", "Two lines cross, touch or lie on top of each other %s." % At(x, y), x, y))
    if out:
        return out
    for i, f in enumerate(flat):
        for j, g in enumerate(flat):
            if i != j and G.Inside(f[:1], [g])[0]:
                out.append(Finding("refuse", "A loose piece: the outline %s lies inside another opening, so that piece of the "
                                             "stencil would fall out." % At(*f[0]), *f[0]))
                break
    if out:
        return out

    spans = [(SmallestSpan(f), i) for i, f in enumerate(flat)]
    openings = FacingWidths(flat, True)
    w, x, y = min(spans)[0], *G.Centroid(flat[min(spans)[1]])
    if openings and openings[0][0] < w:
        w, x, y = openings[0][:3]
    if w < limits["OpeningMin"]:
        out.append(Finding("refuse", "An opening is only %.2f mm wide %s. The nozzle needs at least %.2f." % (
            w, At(x, y), limits["OpeningMin"]), x, y))
    elif w < limits["OpeningWarn"]:
        out.append(Finding("warn", "An opening is only %.2f mm wide %s. It may print closed." % (w, At(x, y)), x, y))

    bridges = FacingWidths(flat, False)
    if bridges:
        w, x, y = bridges[0][:3]
        run = 0.1 * sum(1 for r in bridges if r[5] == bridges[0][5] and r[6] == bridges[0][6] and r[0] <= 1.25 * w)
        if bridges[0][5] == bridges[0][6]:
            run /= 2                                                          # both sides belong to the same outline
        if w < limits["BridgeMin"]:
            out.append(Finding("refuse", "The bridge between two openings is only %.2f mm wide %s. It needs at least %.2f." % (
                w, At(x, y), limits["BridgeMin"]), x, y))
        elif w < limits["BridgeWarn"] or run > limits["BridgeSlender"] * w:
            out.append(Finding("warn", "The bridge between two openings is only %.2f mm wide over about %.0f mm %s. At the "
                                       "stencil's 0.1 mm it may tear." % (w, max(run, 1.0), At(x, y)), x, y))

    tongue = WorstTongue(flat, limits["TongueArea"])
    if tongue and tongue[0] > limits["TongueWarn"]:
        s, area, neck, x, y = tongue
        level = "refuse" if s > limits["TongueRefuse"] else "warn"
        out.append(Finding(level, "A tongue of the stencil, %.0f mm2, is held only by a neck %.2f mm wide %s. It can bend or "
                                  "lift%s." % (area, neck, At(x, y), "; hold it at a second place" if level == "refuse" else ""),
                           x, y))
    return out


def CheckReach(outlines, limits):
    """Findings about the place on the mask, after the shift."""
    r, x, y = max(G.MaxRadius(o) for o in outlines)
    out = []
    if r > limits["RefuseR"] + 1e-6:
        out.append(Finding("refuse", "An opening reaches r %.2f %s. The head's pad may end at r %.1f." % (
            r, At(x, y), limits["RefuseR"]), x, y))
    if r > limits["CntR"] + 1e-6:
        out.append(Finding("refuse", "An opening reaches r %.2f %s. Beyond r %.1f the filter may carry no CNT." % (
            r, At(x, y), limits["CntR"]), x, y))
    if not out and r > limits["WarnR"] + 1e-6:
        out.append(Finding("warn", "An opening reaches r %.2f %s. The pad's pressure was calculated only out to r %.1f, so the "
                                   "outer part may print weak. Not tested." % (r, At(x, y), limits["WarnR"]), x, y))
    return r, out


def Unit(drawing, limits):
    """(name or "", mm per unit or None, size in the file's numbers, finding or None): what the file says its numbers are,
    and whether that fits."""
    import dxf_reader
    segs = drawing.AllSegments()
    xy = np.array([[s[0], s[1]] for s in segs] + [[s[2], s[3]] for s in segs])
    size = float(np.max(xy.max(axis=0) - xy.min(axis=0)))
    if drawing.UnitCode == 0:
        return "", None, size, None
    if drawing.UnitCode not in dxf_reader.UnitNames:
        return "", None, size, Finding("warn", "The file states a unit this tool does not know (code %d)." % drawing.UnitCode)
    name, scale = dxf_reader.UnitNames[drawing.UnitCode]
    mm = size * scale
    odd = None
    if mm <= limits["InchSize"]:
        odd = Finding("warn", "The file says %s, but the drawing is only %.2f mm across. In inches it would be %.1f mm." % (
            name, mm, size * 25.4))
    elif mm > 4 * limits["RefuseR"] and size <= 4 * limits["RefuseR"]:
        odd = Finding("warn", "The file says %s, but then the drawing is %.0f mm across. In mm it would be %.1f mm." % (
            name, mm, size))
    return name, scale, size, odd


def CheckPair(sets, contacts, limits):
    """P over N. sets: {"P": [(name, outlines), ...], "N": ...}; contacts: the same with contact zones that must stay bare.
    Returns (devices, findings); a device is (P name, N name, P opening, N opening, overlap area, x, y)."""
    out, devices = [], []
    flat = {p: [(name, [G.Flatten(o) for o in outlines]) for name, outlines in sets[p]] for p in ("P", "N")}
    met = {"P": set(), "N": set()}
    for pn, pf in flat["P"]:
        for nn, nf in flat["N"]:
            for i, p in enumerate(pf):
                for j, n in enumerate(nf):
                    if np.any(p.max(0) < n.min(0)) or np.any(n.max(0) < p.min(0)):
                        continue
                    area = G.SharedArea([p], [n])
                    if area > 0.05:
                        lo, hi = np.maximum(p.min(0), n.min(0)), np.minimum(p.max(0), n.max(0))
                        devices.append((pn, nn, i, j, area) + tuple((lo + hi) / 2))
                        met["P"].add((pn, i))
                        met["N"].add((nn, j))
    for pol, other in (("P", "N"), ("N", "P")):
        rest = [(name, f) for name, fs in flat[other] for f in fs]
        for name, fs in flat[pol]:
            for i, f in enumerate(fs):
                c = G.Centroid(f)
                if (name, i) not in met[pol]:
                    out.append(Finding("warn", "The opening of %s %s meets no %s opening, so it makes no device." % (
                        name, At(*c), other), *c))
                    continue
                # each stencil of the other polarity by itself: stencils of one polarity may cover the same place twice
                for otherName, ofs in flat[other]:
                    bare = abs(G.SignedArea(f)) - G.SharedArea([f], ofs)
                    if bare < limits["ContactMin"]:
                        out.append(Finding("warn", "The opening of %s %s keeps only %.1f mm2 outside %s, so there is no free place "
                                                   "for its contact." % (name, At(*c), max(bare, 0.0), otherName), *c))
        for name, zones in contacts.get(pol, []):
            own = [f for n, fs in flat[pol] if n == name for f in fs]
            for z in zones:
                zf = G.Flatten(z)
                c = G.Centroid(zf)
                for otherName, ofs in flat[other]:
                    if G.SharedArea([zf], ofs) > 0.05:
                        out.append(Finding("warn", "The contact tab of %s %s is covered by %s." % (name, At(*c), otherName), *c))
                if G.SharedArea([zf], own) < 0.98 * abs(G.SignedArea(zf)):
                    out.append(Finding("warn", "The contact zone of %s %s is not all inside its own opening." % (name, At(*c)), *c))
    return devices, out
