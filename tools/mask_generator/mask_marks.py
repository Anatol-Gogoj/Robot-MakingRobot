# Letters for the marks printed into the mask frame (issue 565): design number, revision and polarity, sunk into the frame's top so
# P and N cannot be mixed up. Plain strokes, no font file, so every PC prints the same letters. Runs inside FreeCAD.

import math

import FreeCAD
import Part

V = FreeCAD.Vector

# strokes on a grid 4 wide and 6 high, as lines through grid points
Glyphs = {
    "A": ["00 04 26 44 40", "02 42"], "B": ["00 06 36 45 44 33 03", "33 42 41 30 00"], "C": ["45 36 16 05 01 10 30 41"],
    "D": ["00 06 26 44 42 20 00"], "E": ["46 06 00 40", "03 33"], "F": ["46 06 00", "03 33"],
    "G": ["45 36 16 05 01 10 30 41 43 23"], "H": ["00 06", "40 46", "03 43"], "I": ["10 30", "16 36", "20 26"],
    "J": ["46 41 30 10 01"], "K": ["00 06", "46 02", "13 40"], "L": ["06 00 40"], "M": ["00 06 23 46 40"],
    "N": ["00 06 40 46"], "O": ["01 05 16 36 45 41 30 10 01"], "P": ["00 06 36 45 44 33 03"],
    "Q": ["01 05 16 36 45 41 30 10 01", "22 40"], "R": ["00 06 36 45 44 33 03", "23 40"],
    "S": ["45 36 16 05 04 13 33 42 41 30 10 01"], "T": ["06 46", "26 20"], "U": ["06 01 10 30 41 46"], "V": ["06 20 46"],
    "W": ["06 10 23 30 46"], "X": ["00 46", "06 40"], "Y": ["06 23 46", "23 20"], "Z": ["06 46 00 40"],
    "0": ["01 05 16 36 45 41 30 10 01", "11 35"], "1": ["05 26 20", "10 30"], "2": ["05 16 36 45 44 00 40"],
    "3": ["05 16 36 45 44 33 13", "33 42 41 30 10 01"], "4": ["30 36 02 42"], "5": ["46 06 03 33 42 41 30 10 01"],
    "6": ["45 36 16 05 01 10 30 41 42 33 03"], "7": ["06 46 20"], "8": ["13 04 05 16 36 45 44 33 13 02 01 10 30 41 42 33"],
    "9": ["43 13 04 05 16 36 45 41 30 10 01"], "-": ["13 33"], "_": ["00 40"], " ": [],
}


def Letter(ch, x, y, width, height, stroke, z0, z1):
    """One letter as a solid from z0 to z1, its lower left corner at (x, y), its outside inside width x height; None for a
    blank."""
    solids = []
    sx, sy, h = (width - stroke) / 4.0, (height - stroke) / 6.0, stroke / 2.0
    for line in Glyphs[ch.upper()]:
        pts = [(x + h + int(c[0]) * sx, y + h + int(c[1]) * sy) for c in line.split()]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            l = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / l * h, (by - ay) / l * h
            ring = [V(ax - uy, ay + ux, z0), V(ax + uy, ay - ux, z0), V(bx + uy, by - ux, z0), V(bx - uy, by + ux, z0)]
            solids.append(Part.Face(Part.makePolygon(ring + ring[:1])).extrude(V(0, 0, z1 - z0)))
        for px, py in pts:
            solids.append(Part.makeCylinder(h, z1 - z0, V(px, py, z0)))
    if not solids:
        return None
    return solids[0].multiFuse(solids[1:]).removeSplitter() if len(solids) > 1 else solids[0]


def Lines(box, lines):
    """Lines of text in a box, one above the other: (letter, x, y, width, height) for each letter."""
    out, rows = [], len(lines)
    height = (box["Height"] - (rows - 1) * box["Gap"]) / rows
    for k, line in enumerate(lines):
        width = min(0.65 * height, (box["Width"] - (len(line) - 1) * box["Gap"]) / len(line))
        if width < 3 * box["Stroke"]:
            raise ValueError("%s is too long for its place on the mask frame" % line)
        for i, ch in enumerate(line):
            out.append((ch, box["X"] + i * (width + box["Gap"]), box["Y"] + (rows - 1 - k) * (height + box["Gap"]), width, height))
    return out


def MarkSolids(marks, letter, lines, zTop):
    """The solids to cut out of the frame's top: the polarity letter in its place, the design's lines in theirs."""
    out = []
    for box, text in ((marks["Polarity"], [letter]), (marks["Design"], lines)):
        for ch, x, y, w, h in Lines(box, text):
            out.append(Letter(ch, x, y, w, h, box["Stroke"], zTop - box["Depth"], zTop + 1.0))
    return [s for s in out if s]
