# Writes small DXF files for the tests and the examples of the mask generator (issue 565): layers of closed outlines
# [[x, y, bulge], ...], as polylines or as loose lines and arcs. Not part of the tool.
#
#   python dxf_writer.py       writes the drawings in ../example/ again

import math
import os
import random


def Entity(kind, layer, *pairs):
    return "".join("%3d\n%s\n" % (c, v if isinstance(v, (str, int)) else "%.9f" % v) for c, v in ((0, kind), (8, layer)) + pairs)


def Polyline(layer, o):
    return Entity("LWPOLYLINE", layer, (90, len(o)), (70, 1), *[q for x, y, b in o for q in ((10, x), (20, y), (42, b))])


def Loose(layer, o, rng):
    """The outline as single lines and arcs, in a random order and with random line directions."""
    out = []
    for (x0, y0, b), (x1, y1, _) in zip(o, o[1:] + o[:1]):
        if abs(b) < 1e-9:
            if rng.random() < 0.5:
                x0, y0, x1, y1 = x1, y1, x0, y0
            out.append(Entity("LINE", layer, (10, x0), (20, y0), (11, x1), (21, y1)))
            continue
        if b < 0:
            x0, y0, x1, y1, b = x1, y1, x0, y0, -b
        chord, half = math.hypot(x1 - x0, y1 - y0), 2 * math.atan(b)
        r, k = chord / 2 / math.sin(half), chord / 2 / math.tan(half)
        cx, cy = (x0 + x1) / 2 - (y1 - y0) / chord * k, (y0 + y1) / 2 + (x1 - x0) / chord * k
        out.append(Entity("ARC", layer, (10, cx), (20, cy), (40, r), (50, math.degrees(math.atan2(y0 - cy, x0 - cx))),
                          (51, math.degrees(math.atan2(y1 - cy, x1 - cx)))))
    rng.shuffle(out)
    return "".join(out)


def Write(path, layers, units=4, loose=False, extra="", tables="", blocks=""):
    """layers: {name: [outline, ...]}."""
    rng = random.Random(1)
    body = "".join(Loose(n, [list(q) for q in o], rng) if loose else Polyline(n, o) for n, outlines in layers.items() for o in outlines)
    head = "  9\n$ACADVER\n  1\nAC1015\n" + ("  9\n$INSUNITS\n 70\n%d\n" % units if units is not None else "")
    with open(path, "w", encoding="ascii", newline="\n") as f:
        for name, text in (("HEADER", head), ("TABLES", tables), ("BLOCKS", blocks), ("ENTITIES", body + extra)):
            if text:
                f.write("  0\nSECTION\n  2\n%s\n%s  0\nENDSEC\n" % (name, text))
        f.write("  0\nEOF\n")
    return path


def Box(x0, y0, x1, y1):
    return [[x0, y0, 0.0], [x1, y0, 0.0], [x1, y1, 0.0], [x0, y1, 0.0]]


def Circle(x, y, r):
    return [[x - r, y, 1.0], [x + r, y, 1.0]]


def Paddle(x, y, r, reach, half, side):
    """A round pad with a straight contact tab to one side: side 1 is right, -1 is left."""
    s = math.sqrt(r * r - half * half)
    turn = 2 * math.pi - 2 * math.asin(half / r)             # the arc that goes round the back
    b = math.tan(turn / 8)
    right = [[x + s, y + half, b], [x - r, y, b], [x + s, y - half, 0.0], [x + reach, y - half, 0.0], [x + reach, y + half, 0.0]]
    if side > 0:
        return right
    return [[2 * x - px, 2 * y - py, pb] for px, py, pb in right]


# the example device: two round pads, one above the other, with the P tabs to the left and the N tabs to the right
Marks = [Circle(-16.0, 0.0, 0.75), Circle(16.0, 0.0, 0.75)]


def Example(side, r=9.0):
    return {"OPENINGS": [Paddle(0.0, y, r, 22.0, 2.5, side) for y in (-12.0, 12.0)],
            "CONTACT": [Box(*q) for q in [(min(14.0 * side, 21.0 * side), y - 2.0, max(14.0 * side, 21.0 * side), y + 2.0)
                                                        for y in (-12.0, 12.0)]],
            "REGISTRATION": Marks}


if __name__ == "__main__":
    folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "example")
    Write(os.path.join(folder, "example_P.dxf"), Example(-1))
    Write(os.path.join(folder, "example_N.dxf"), Example(1), loose=True)
    Write(os.path.join(folder, "example_N_wider.dxf"), Example(1, 9.5))
