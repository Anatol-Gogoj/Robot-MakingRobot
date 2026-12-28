# X1P step 2: the acrylic parts of sheet 19-69 laid out again for one 24 x 12 in sheet (issue 637). Plain Python:
#   python tools/x1p/build_x1p_sheet_v04.py
# It reads the v03 file, which build_x1p_step2_files.py writes for a 24 x 18 in sheet, and writes v04 beside it in
# CAD/19_x1p_tower/parts/. Every part is moved or turned by 90 degrees, no part changes its shape, and none is mirrored:
# the script reads its own file back and compares each part. When that fails it deletes nothing, writes nothing and ends
# with exit code 1. The combs keep the direction they have in v03, teeth along the laser's X, because the scale is not
# exactly the same along both axes. ASCII, mm.
import math
import os
import sys

Here = os.path.dirname(os.path.abspath(__file__))
Dir = os.path.join(os.path.dirname(os.path.dirname(Here)), "CAD", "19_x1p_tower", "parts")
Stem = "19-69_X1P_s2_plate_combs_scale_bar_slot_gauge_acrylic_0.125in_%s_1pcs_laser.dxf"
SheetX, SheetY, Between = 609.6, 304.8, 4.0


def Box(pts):
    return [f(p[i] for p in pts) for f in (min, max) for i in (0, 1)]


def Size(part):
    x0, y0, x1, y1 = Box(part[0])
    return x1 - x0, y1 - y0


def Read(text):
    """[(outline points, holes)]: each hole goes to the one outline whose box holds it."""
    rows = [r.strip() for r in text.split("\n")]
    pairs, polys, circles, cur = list(zip(rows[0::2], rows[1::2])), [], [], None
    for code, val in pairs[pairs.index(("2", "ENTITIES")) + 1 :]:
        if code == "0":
            cur = {}
            if val == "POLYLINE":
                polys.append([])
            elif val == "VERTEX":
                polys[-1].append(cur)
            elif val == "CIRCLE":
                circles.append(cur)
            elif val not in ("SEQEND", "ENDSEC", "EOF"):
                raise ValueError("unknown entity " + val)
        elif cur is not None:
            cur[code] = val
    if any("42" in v for p in polys for v in p):
        raise ValueError("an arc in an outline")
    parts = [([(float(v["10"]), float(v["20"])) for v in p], []) for p in polys]
    for c in circles:
        x, y, r = float(c["10"]), float(c["20"]), float(c["40"])
        host = []
        for part in parts:
            x0, y0, x1, y1 = Box(part[0])
            if x0 < x - r and x + r < x1 and y0 < y - r and y + r < y1:
                host.append(part)
        if len(host) != 1:
            raise ValueError("a hole without one clear part")
        host[0][1].append((x, y, r))
    return parts


def Place(part, turn, x0, y0):
    """A quarter turn counterclockwise if turn, then the corner of its box to x0, y0."""
    pts, holes = part
    if turn:
        pts, holes = [(-y, x) for x, y in pts], [(-y, x, r) for x, y, r in holes]
    left, low = Box(pts)[:2]
    dx, dy = x0 - left, y0 - low
    return [(x + dx, y + dy) for x, y in pts], [(x + dx, y + dy, r) for x, y, r in holes]


def Layout(parts):
    combs = [p for p in parts if len(p[0]) == 76]
    bar, gauge = [p for p in parts if len(p[0]) == 6], [p for p in parts if len(p[0]) == 24]
    plate = max(parts, key=lambda p: Size(p)[0] * Size(p)[1])
    if (len(parts), len(combs), len(bar), len(gauge), len(plate[1])) != (7, 4, 1, 1, 25):
        raise ValueError("v03 is not as expected")
    (ph, pw), (cw, ch), (bh, bw) = Size(plate), Size(combs[0]), Size(bar[0])
    x0, y0 = (SheetX - (pw + Between + cw)) / 2, (SheetY - (bh + 2 * (Between + ch))) / 2
    right, top = x0 + pw + Between, y0 + ph + Between
    return [
        (plate, True, x0, y0),
        (bar[0], True, right, y0),
        (combs[0], False, x0, top),
        (combs[1], False, x0 + cw + Between, top),
        (combs[2], False, right, y0 + bh + Between),
        (combs[3], False, right, y0 + bh + 2 * Between + ch),
        (gauge[0], False, x0 + 2 * (cw + Between), top),
    ]


def Text(parts):
    o = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for pts, holes in parts:
        o += ["0", "POLYLINE", "8", "CUT", "66", "1", "70", "1"]
        for x, y in pts:
            o += ["0", "VERTEX", "8", "CUT", "10", "%.4f" % x, "20", "%.4f" % y]
        o += ["0", "SEQEND", "8", "CUT"]
        for x, y, r in holes:
            o += ["0", "CIRCLE", "8", "CUT", "10", "%.4f" % x, "20", "%.4f" % y, "40", "%.4f" % r]
    return "\n".join(o + ["0", "ENDSEC", "0", "EOF"]) + "\n"


def Same(a, b):
    """Every corner and every hole of two parts within 0.001, corner by corner in the same order."""
    rows = list(zip(a[0] + a[1], b[0] + b[1]))
    return len(a[0]) == len(b[0]) and len(a[1]) == len(b[1]) and all(math.dist(p, q) < 1e-3 for p, q in rows)


def Main():
    with open(os.path.join(Dir, Stem % "v03"), encoding="ascii") as f:
        plan = Layout(Read(f.read()))
    text = Text([Place(*p) for p in plan])
    back = Read(text)
    ok = len(back) == len(plan)
    for new, (old, turn, x0, y0) in zip(back, plan):
        ok = ok and Same(new, Place(old, turn, x0, y0))
        print("%5.1f x %5.1f, %d holes, turned %d deg" % (Size(new) + (len(new[1]), 90 if turn else 0)))
    boxes = [Box(p[0]) for p in back]
    for i, a in enumerate(boxes):
        ok = ok and a[0] > 5 and a[1] > 5 and a[2] < SheetX - 5 and a[3] < SheetY - 5
        for b in boxes[:i]:
            ok = ok and max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3]) > Between - 0.01
    print("ALL OK" if ok else "BAD: nothing written")
    if ok:
        with open(os.path.join(Dir, Stem % "v04"), "w", encoding="ascii", newline="\n") as f:
            f.write(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(Main())
