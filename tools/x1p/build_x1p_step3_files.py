# X1P step 3: the print and laser files of the motor tower (issue 637, ADR-0046). Run headless:
#   freecadcmd tools/x1p/build_x1p_step3_files.py
# It takes the shapes from x1p_step3_model.py, puts each printed part in its print pose, checks it, and writes to
# CAD/19_x1p_tower/parts/ one STEP file per part (19-21 to 19-51) and one laser DXF for a 12 x 24 in sheet of 1/8 in
# acrylic. The report, with the parts and hardware lists, goes to CAD/19_x1p_tower/19-20_X1P_step3_v01_files_checks.txt.
# When a check fails it writes nothing and ends with exit code 1. ASCII, mm.
#
# A file whose group is still open (x1p_step3_inputs.py) ends in _NOT_FOR_PRINT or _NOT_FOR_CUT. When a group is
# released its marker goes, and the script deletes the marked file, so that the folder never holds both.
import glob
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App
import numpy as np
import Part
import scipy.ndimage as Ndimage

import x1p_geom as G
import x1p_step3_inputs as I
import x1p_step3_model as M
import x1p_step3_screws as Screws

V = App.Vector
Bed, Layer, Grid = 256.0, 0.2, 0.25
FlipX, OnEdge = (((1, 0, 0), 180),), (((1, 0, 0), 90),)
OnSide = OnEdge + (((0, 0, 1), math.degrees(math.atan(M.BeamSlope))),)  # its tilted pocket along the bed's x
Density = {"PLA": 1.24, "PET-CF": 1.30}
Report19 = os.path.join(G.OutDir, "19-20_X1P_step3_v01_files_checks.txt")
# an M4 thread is tapped in the comb; everything else in the sheet is cut to size
Kerf, Scale = I.Get("KerfSide"), I.Get("LaserScale")
SheetX, SheetY = 609.6, 304.8
LaserFile = "19-45_X1P_s3_combs_scale_bar_acrylic_0.125in_v01_1pcs_laser"


def Prints():
    """(number, name, part of the model, material, count, group, turn into the print pose, how to print it)"""
    flat = "flat"
    shim = [(47, "fork_motor_shim", "fork motor shim", "PLA", 1, "D", (), flat)]  # only for a shaft over 20.8
    rows = [
        (21, "drive_tray", "drive tray", "PLA", 1, "A", (), "as modeled, the pocket for the belt open at the top"),
        (22, "elevator_motor_pulley_30T", "elevator motor pulley", "PLA", 1, "A", (), "wide flange on the bed"),
        (23, "elevator_screw_pulley_30T", "elevator screw pulley", "PLA", 1, "A", (), "wide flange on the bed"),
        (24, "elevator_post_foot", "elevator post foot", "PET-CF", 1, "A", (), "as installed"),
        (25, "elevator_post_cap", "elevator post cap", "PET-CF", 1, "A", FlipX, "upside down, its flat top on the bed"),
        (26, "far_rod_foot", "far rod foot", "PLA", 1, "A", (), "as installed, the rod's hole on top"),
        (27, "home_switch_bracket", "home switch bracket", "PLA", 1, "A", (), "as installed"),
        (28, "cassette_B_top_tie", "cassette top tie", "PLA", 1, "A", FlipX, "upside down, the combs' pockets on top"),
        (
            29,
            "drive_top",
            "drive top",
            "PLA",
            1,
            "B",
            (),
            "as installed; two saddles print as bridges, open the two holes in them with a 4.4 drill",
        ),
        (30, "bushing_housing", "bushing housing", "PLA", 1, "B", FlipX, "upside down, its flange on the bed"),
        (31, "cassette_B_foot", "cassette foot", "PLA", 1, "B", FlipX, "upside down, its top on the bed"),
        (32, "cassette_B_seat", "cassette seat", "PLA", 1, "B", (), "as installed"),
        (
            33,
            "far_rod_top_tie",
            "far rod top tie",
            "PLA",
            1,
            "B",
            (),
            "as installed, the rod's blind hole ends in a bridge",
        ),
        (34, "strap_front", "strap front left", "PET-CF", 2, "B", (), flat),
        (35, "strap_rear", "strap rear left", "PET-CF", 2, "B", (), flat),
        (36, "deck", "deck", "PLA", 1, "C", (), "as installed"),
        (37, "fork_left_rail", "fork left rail", "PET-CF", 1, "C", (), "groove on the bed, nut pockets from below"),
        (38, "fork_right_rail", "fork right rail", "PET-CF", 1, "C", (), "as installed, the four pegs on top"),
        (39, "fork_link_bar", "fork link bar front", "PET-CF", 2, "C", OnEdge, "on its long edge, with a brim"),
        (40, "pinion", "pinion 1", "PLA", 2, "C", FlipX, "upside down, as in step 2"),
        (41, "switch_bracket_A", "switch bracket A", "PLA", 1, "C", (), "as installed"),
        (42, "switch_bracket_B", "switch bracket B", "PLA", 1, "C", (), "as installed"),
        (46, "nut_yoke", "nut yoke", "PET-CF", 1, "D", (), "as installed, its tongue on the bed"),
        (48, "mask_sensor_emitter_holder", "emitter holder", "PLA", 1, "D", (), "as installed"),
        (
            49,
            "mask_sensor_receiver_holder",
            "receiver holder",
            "PLA",
            1,
            "D",
            OnSide,
            "on its side; one bridge over the pocket",
        ),
        (50, "cable_clamp", "cable clamp", "PLA", 1, "D", (), "as installed"),
        (51, "socket_holder", "socket holder", "PLA", 1, "D", (), "standing, as installed"),
    ]
    return rows + (shim if M.ShimT else [])


# one layer closes a hole that starts in a bridge; the screw or a drill opens it. Hole x, y, radius, height of the layer
Skins = {"drive top": [(x, y, 2.2, 20.0) for x, y in M.LipHoles]}


def Name(no, name, material, n, group):
    tail = "_NOT_FOR_PRINT" if group in I.Open else ""
    return "19-%02d_X1P_s3_%s_v01_%dpcs_N0.4_%s%s.step" % (no, name, n, material, tail)


def Pose(s, turns=()):
    q = s.copy()
    for axis, angle in turns:
        q.rotate(V(0, 0, 0), V(*axis), angle)
    b = q.optimalBoundingBox()
    q.translate(V(-b.XMin, -b.YMin, -b.ZMin))
    return q


# ---------------- supports: the part is cut into layers, and each layer must rest on the one below it or bridge it
def Raster(s, z, nx, ny):
    """The section at height z as pixels, by counting how many edges of its wires lie left of each pixel's center."""
    ys = (np.arange(ny) + 0.5) * Grid
    flips = np.zeros((ny, nx + 1), int)
    for w in s.slice(V(0, 0, 1), z):
        p = np.array([(v.x, v.y) for v in w.discretize(Deflection=0.02)])
        if len(p) < 3:
            continue
        if np.hypot(*(p[0] - p[-1])) > 1e-6:
            p = np.vstack([p, p[:1]])
        for (xa, ya), (xb, yb) in zip(p[:-1], p[1:]):
            if ya == yb:
                continue
            rows = np.nonzero((ys >= min(ya, yb)) & (ys < max(ya, yb)))[0]
            if len(rows):
                x = xa + (ys[rows] - ya) * (xb - xa) / (yb - ya)
                np.add.at(flips, (rows, np.clip(np.ceil(x / Grid - 0.5).astype(int), 0, nx)), 1)
    return np.cumsum(flips, axis=1)[:, :nx] % 2 == 1


def Reach(new, below, dy, dx):
    """For each new pixel the steps to the layer below, going over new pixels only; a large number when there is none."""
    far, d = 10**6, np.where(below, 0, 10**6)
    ny, nx = new.shape
    if dy == 0:
        for c in range(1, nx) if dx > 0 else range(nx - 2, -1, -1):
            d[:, c] = np.where(new[:, c], np.minimum(d[:, c - dx] + 1, far), d[:, c])
        return d
    for r in range(1, ny) if dy > 0 else range(ny - 2, -1, -1):
        prev = np.full(nx, far)
        if dx == 0:
            prev = d[r - dy]
        elif dx > 0:
            prev[1:] = d[r - dy][:-1]
        else:
            prev[:-1] = d[r - dy][1:]
        d[r] = np.where(new[r], np.minimum(prev + 1, far), d[r])
    return d


def Bridged(new, below):
    """The shortest way over new pixels from the layer below to the layer below, in four directions."""
    span = np.full(new.shape, 10.0**6)
    for dy, dx, f in ((0, 1, 1.0), (1, 0, 1.0), (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2))):
        way = Reach(new, below, dy, dx) + Reach(new, below, -dy, -dx) - 1
        span = np.minimum(span, np.where(way < 10**5, way * f, 10.0**6))
    return span * Grid


def Changes(s):
    """The heights at which the section can change: (z, z) of level faces, (low, high) of faces that lean."""
    out = []
    for f in s.Faces:
        u0, u1, v0, v1 = f.ParameterRange
        n = [
            abs(f.normalAt(u0 + a * (u1 - u0), v0 + b * (v1 - v0)).z)
            for a in (0.13, 0.5, 0.87)
            for b in (0.17, 0.6, 0.9)
        ]
        if max(n) > 1e-6:
            out.append((f.BoundBox.ZMin, f.BoundBox.ZMax))
    return np.array(out)


def Overhang(s):
    """The worst places over all layers, as (size, (x, y, z)): the longest bridge, the widest ledge round a hole that is
    over air, and the farthest free edge."""
    b = s.BoundBox
    nx, ny = int(b.XMax / Grid) + 2, int(b.YMax / Grid) + 2
    worst = {k: (0.0, None) for k in ("bridge", "ledge", "edge")}
    changes, last, below = Changes(s), 0.0, None

    def Note(kind, size, where, box, z):
        if where.any():
            m = np.where(where, size, -1.0)
            r, c = np.unravel_index(m.argmax(), m.shape)
            if m[r, c] > worst[kind][0]:
                worst[kind] = (float(m[r, c]), ((c + box[1].start) * Grid, (r + box[0].start) * Grid, z))

    # the middle of each layer; a hair is added, so that no cut runs along a face
    for z in np.arange(Layer / 2, b.ZMax, Layer) + 0.0037:
        if below is not None and not ((changes[:, 0] <= z) & (changes[:, 1] >= last)).any():
            last = z
            continue
        now, last = Raster(s, z, nx, ny), z
        new = now & ~below if below is not None else np.zeros_like(now)
        if new.any():
            r, c = np.nonzero(new.any(axis=1))[0], np.nonzero(new.any(axis=0))[0]
            box = np.s_[max(r[0] - 1, 0) : r[-1] + 2, max(c[0] - 1, 0) : c[-1] + 2]
            n, u = new[box], below[box]
            away = Ndimage.distance_transform_edt(~below)[box] * Grid
            span = Bridged(n, u)
            Note("bridge", span, n & (span < 10**5) & (away > Limits["edge"]), box, z)
            loose = n & (span >= 10**5)
            if loose.any():
                # a ledge round a hole: with the hole closed it is a bridge
                closed = (Ndimage.binary_fill_holes(now)[box] & ~u) | n
                ledge = loose & (Bridged(closed, u) < Limits["bridge"])
                Note("ledge", away, ledge, box, z)
                Note("edge", away, loose & ~ledge, box, z)
        below = now
    return worst


# what a 0.4 nozzle prints without supports: PLA over 23 between two walls, a free edge of 1.6, a ledge of 2.7 at a hole
Limits = dict(bridge=23.0, ledge=2.7, edge=1.6)


class Report:
    def __init__(self):
        self.Lines, self.Bad = [], []

    def __call__(self, text):
        self.Lines.append(text)

    def Row(self, name, ok, text):
        self.Lines.append("%-78s %-58s %s" % (name, text, "ok" if ok else "BAD"))
        if not ok:
            self.Bad.append(name)


def PosePrints(rep, only=None):
    rep("Printed parts, each in its print pose (bed %.0f x %.0f, layers %.1f, nozzle 0.4):" % (Bed, Bed, Layer))
    parts, total, posed, how = M.Parts(), {k: 0.0 for k in Density}, [], []
    for no, name, part, material, n, group, turn, note in Prints():
        if only and str(no) not in only:
            continue
        q = parts[part]["shape"]
        for x, y, r, z in Skins.get(part, ()):
            q = q.fuse(G.Cyl(r + 0.5, x, y, z, z + Layer)).removeSplitter()
        q = Pose(q, turn)
        b = q.optimalBoundingBox()
        worst = Overhang(q)
        over = [k for k, (size, _) in worst.items() if size > Limits[k]]
        file = Name(no, name, material, n, group)
        foot = sum(f.Area for f in q.Faces if f.BoundBox.ZMax < 1e-4)
        good = len(q.Solids) == 1 and q.isValid() and max(b.XLength, b.YLength) <= Bed - 6 and foot > 20
        good = good and parts[part]["make"] == ("print " + material) and not over
        size = (len(q.Solids), b.XLength, b.YLength, b.ZLength, q.Volume / 1000)
        text = "%d solid, %.1f x %.1f x %.1f, %.1f cm3" % size
        text += "; bridge %.1f, ledge %.1f, edge %.1f" % tuple(worst[k][0] for k in Limits)
        for k in over:
            text += "; %s at (%.1f, %.1f, %.1f)" % ((k,) + worst[k][1])
        rep.Row(file, good, text)
        total[material] += q.Volume * n / 1000
        posed.append((file, q))
        how.append("   %-34s %s" % (file[:33].split("_v01")[0], note))
    for m, v in total.items():
        rep("   %s: %.0f cm3 solid in all, at most %.0f g (infill makes it less)" % (m, v, v * Density[m]))
    rep(
        "   Supports, from the layers on a grid of %.2f: bridge = longest way over air between two walls (limit %.0f),"
        % (Grid, Limits["bridge"])
    )
    rep(
        "   ledge = over air round a hole (limit %.1f), edge = free edge (limit %.1f). No part needs supports."
        % (Limits["ledge"], Limits["edge"])
    )
    rep("\nPrint poses:")
    rep.Lines += how
    return posed


def SamePrints(rep):
    """Parts that are printed twice from one file must be the same shape."""
    parts = M.Parts()
    for a, b in (
        ("strap front left", "strap front right"),
        ("strap rear left", "strap rear right"),
        ("fork link bar front", "fork link bar rear"),
        ("pinion 1", "pinion 2"),
    ):
        p, q = Pose(parts[a]["shape"]), Pose(parts[b]["shape"])
        rest = p.cut(q).Volume + q.cut(p).Volume
        rep.Row("%s and %s are the same print" % (a, b), rest < 0.01, "%.4f mm3 differ" % rest)
    made = {p for _, _, p, *_ in Prints()} | {"strap front right", "strap rear right", "fork link bar rear", "pinion 2"}
    left = sorted(n for n, p in parts.items() if p["make"].startswith("print") and n not in made)
    rep.Row("every printed part of the model has a file", not left, ", ".join(left) or "%d parts" % len(made))


# ---------------- laser: one sheet, each outline moved out by half the kerf and scaled, as in step 2
def Dedup(points):
    q = []
    for a in points:
        if not q or math.hypot(a[0] - q[-1][0], a[1] - q[-1][1]) > 1e-6:
            q.append(a)
    if math.hypot(q[0][0] - q[-1][0], q[0][1] - q[-1][1]) < 1e-6:
        q.pop()
    return q


def LaserSheet(rep):
    rep("\nLaser sheet (kerf offset %.2f a side, scale %.4f; the sizes are the finished parts):" % (Kerf, Scale))
    comb = [(v, u) for u, v in M.CombPoints()]  # the comb lies along the sheet
    low, wide = min(p[0] for p in comb), max(p[1] for p in comb) - min(p[1] for p in comb)
    hole = (M.HangV - low, M.HangY - M.B.Y0, 1.65)
    first = min(p[1] for p in comb)
    todo = []
    for i in range(2):
        dy = 6.0 + i * (wide + 6.0) - first
        todo.append(
            ("comb %d" % (i + 1), [(a - low + 6.0, b + dy) for a, b in comb], [(hole[0] + 6.0, hole[1] + dy, hole[2])])
        )
    bar = [(0, 0), (150, 0), (150, 10), (10, 10), (10, 100), (0, 100)]
    x0 = max(a for _, pts, _ in todo for a, _ in pts) + 8.0
    todo.append(("scale bar", [(a + x0, b + 6.0) for a, b in bar], []))
    # one strip goes under each comb's tab while its height is set; both stay with the tools
    strip = [(0, 0), (30, 0), (30, 8), (0, 8)]
    for i in range(2):
        todo.append(("strip %d" % (i + 1), [(a + x0, b + 114.0 + 16.0 * i) for a, b in strip], []))
    polys, circles, boxes = [], [], []
    for name, pts, holes in todo:
        ring = [V(a, b, 0) for a, b in Dedup(pts)]
        face = Part.Face(Part.makePolygon(ring + ring[:1]))
        g = face.makeOffset2D(Kerf, join=2)
        g.scale(Scale, V(0, 0, 0))
        polys += [Dedup([(v.x, v.y) for v in w.discretize(Deflection=0.005)]) for w in g.Wires]
        circles += [(a * Scale, b * Scale, (r - Kerf) * Scale) for a, b, r in holes]
        boxes.append(g.BoundBox)
        f = face.BoundBox
        rep(
            "   %-10s %6.1f x %6.1f at (%.1f, %.1f), %d holes"
            % (name, f.XLength, f.YLength, f.XMin, f.YMin, len(holes))
        )
    x0, x1 = min(b.XMin for b in boxes), max(b.XMax for b in boxes)
    y0, y1 = min(b.YMin for b in boxes), max(b.YMax for b in boxes)
    good = min(x0, y0) >= 2 and x1 <= SheetX - 2 and y1 <= SheetY - 2
    title = "laser job inside the 24 x 12 in sheet (%.1f x %.1f) with 2 mm all round" % (SheetX, SheetY)
    rep.Row(title, good, "X %.1f..%.1f, Y %.1f..%.1f" % (x0, x1, y0, y1))
    rep("   the round hole in each comb is 3.3 for an M4 thread, tapped by hand")
    # the drawn outline against the model's comb, back from kerf and scale
    model = M.Parts()["cassette comb left"]["shape"]
    area = model.Volume / model.BoundBox.XLength
    flat = Part.Face(Part.makePolygon([V(a, b, 0) for a, b in Dedup(comb)] + [V(*Dedup(comb)[0], 0)])).Area
    rest = abs(flat - math.pi * hole[2] ** 2 - area)
    rep.Row("the comb on the sheet is the model's comb", rest < 0.1, "%.3f mm2 differ" % rest)
    return polys, circles


# ---------------- what is bought or cut to length, counted from the model
def NutList(rep):
    """Where the slide-in nuts sit, so that they can go in before the slots' ends are closed."""
    bars = {n: (b[0], b[1], b[2], b[3], 0.0, 20.0) for n, b in M.Members.items()}
    bars["elevator post"] = (*M.PostXY, 0.0, M.PostTop)
    bars["cable post"] = (*M.CablePost, *M.CablePostZ)
    bars.update({"gantry: " + n: b for n, b in M.Gantry.items()})
    found = {}
    for t in Screws.Table():
        if t["end"][0] != "slot":
            continue
        at = [s + w * (t["end"][2] + 2.5) for s, w in zip(t["seat"], t["way"])]
        host = [n for n, b in bars.items() if all(b[2 * i] < at[i] < b[2 * i + 1] for i in range(3))]
        if len(host) != 1:
            raise RuntimeError("a rail nut of '%s' is in %d bars" % (t["name"], len(host)))
        b = bars[host[0]]
        along = max(range(3), key=lambda i: b[2 * i + 1] - b[2 * i])
        face = {(0, 1): "left", (0, -1): "right", (1, 1): "front", (1, -1): "rear", (2, 1): "bottom", (2, -1): "top"}
        side = next(face[(i, int(w))] for i, w in enumerate(t["way"]) if w)
        end = "X" if "gantry" in host[0] and along == 0 else ("left", "front", "lower")[along] + " end"
        place = at[along] - (0.0 if end == "X" else b[2 * along])
        found.setdefault((host[0], side, "M%d" % t["d"], end), []).append((place, t["name"]))
    rep("\nSlide-in nuts of the 2020 bars, for the final place. The corner brackets' own nuts come on top:")
    for (bar, side, size, end), rows in found.items():
        rep(
            "   %s, %s slot, %s, from its %s:" % (bar, side, size, end)
            if end != "X"
            else "   %s, %s slot, %s, at X:" % (bar, side, size)
        )
        rep("      " + ", ".join("%.1f %s" % r for r in sorted(rows)))


def StockList(rep):
    parts = M.Parts()
    rep("\nCut from stock:")
    rows = {}

    def Add(what, n=1):
        rows[what] = rows.get(what, 0) + n

    for n in M.Members:
        b = parts[n]["shape"].BoundBox
        Add("2020 extrusion, 6 slot, %.1f long: %s" % (max(b.XLength, b.YLength), n))
    for n in ("elevator post", "cable post"):
        Add("2020 extrusion, 6 slot, %.1f long: %s" % (parts[n]["shape"].BoundBox.ZLength, n))
    for s in ("left", "right"):
        b = parts["cassette stub " + s]["shape"].BoundBox
        Add("2020 extrusion, 6 slot, %.1f long: the stubs under the cassette's foot, hole 5.0 for a pin" % b.ZLength)
        b = parts["cassette bar " + s]["shape"].BoundBox
        Add(
            "aluminum flat %.1f x %.1f, %.1f long, two holes 4.2 and one 5.2: cassette bar"
            % (b.XLength, b.YLength, b.ZLength)
        )
    for k in (1, 2):
        b = parts["deck flat %d" % k]["shape"].BoundBox
        Add("aluminum flat %.1f x %.1f, %.1f long, three holes 3.4: deck" % (b.YLength, b.ZLength, b.XLength))
    Add("rod 8 mm h6, %.1f long: far rod" % parts["far rod"]["shape"].BoundBox.ZLength)
    b = parts["elevator screw"]["shape"].BoundBox
    Add("screw Tr8x2, one start, %.1f long, its lower end filed flat for the pulley" % b.ZLength)
    Add("rail MGN12H, %.1f long, with one block" % parts["elevator rail"]["shape"].BoundBox.ZLength)
    Add("spring wire 0.8: the deck's hold-downs, cut 45, bent and trimmed", len(M.SpringsL) + len(M.SpringsR))
    for what, n in rows.items():
        rep("   %3d  %s" % (n, what))
    NutList(rep)
    rep("\nBought parts:")
    for n, what in (
        (2, "NEMA 17 motor, 42 x 42 x 20, 5 mm shaft with a flat, %.0f long: elevator, fork" % I.Get("ShaftLen")),
        (1, "GT2 pulley 16 teeth, bore 5, for a 6 mm belt: fork motor"),
        (1, "GT2 belt, closed loop, 280 long, 6 wide: fork"),
        (1, "GT2 belt, closed loop, 158 long, 6 wide: elevator"),
        (4, "bearing 624ZZ: two in each pinion"),
        (1, "bearing F608, 8 x 22 x 7 with a flange: elevator screw"),
        (1, "washer M4: under the elevator screw's pulley, on top of the washers below"),
        (1, "nut Tr8x2 with a flange, one start"),
        (1, "bushing LM8UU, 8 x 15 x 24 (not the 45 long LM8LUU)"),
        (3, "switch Omron D2F-01FL3: two on the fork's deck, one for the elevator's home"),
        (1, "beam pair for the mask sensor, Adafruit 2168"),
        (len(M.Corners), "corner bracket for 2020 with its screws and nuts"),
        (2, "dowel pin 5 x 20: they locate the cassette"),
        (1, "M4 set screw, 6 long: far rod's foot"),
        (1, "M3 set screw, 6 long: elevator motor's pulley"),
        (2, "socket and plug GX16, four contacts: motors"),
        (1, "socket and plug GX16, eight contacts: signals"),
        (2, "moving cable, %.1f thick at most: motor, and six cores for the signals" % I.Get("CableD")),
    ):
        rep("   %3d  %s" % (n, what))
    rep("\nScrews, washers, nuts and inserts, counted in the model:")
    for what, (n, use) in sorted(Screws.Counts().items()):
        rep("   %3d  %-28s %s" % (n, what, ", ".join(use)))


def Main():
    rep = Report()
    only = [w for w in os.environ.get("X1P_ONLY", "").split(",") if w]
    posed = PosePrints(rep, only)
    if only:  # a look at some parts; nothing is written
        print("\n".join(rep.Lines))
        return 0 if not rep.Bad else 1
    SamePrints(rep)
    polys, circles = LaserSheet(rep)
    StockList(rep)
    rep("\nGroups that are not released yet: " + ", ".join("%s (%s)" % (g, I.Groups[g]) for g in sorted(I.Open)))
    rep("\n" + ("ALL OK" if not rep.Bad else "BAD: " + "; ".join(rep.Bad)))
    text = "\n".join(rep.Lines) + "\n"
    print(text)
    if rep.Bad:
        print("checks failed: nothing written")
        return 1
    os.makedirs(G.PartsDir, exist_ok=True)
    keep = {name for name, _ in posed}
    laser = LaserFile + ("_NOT_FOR_CUT" if "C" in I.Open else "") + ".dxf"
    for old in glob.glob(os.path.join(G.PartsDir, "19-??_X1P_s3_*")):
        if os.path.basename(old) not in keep | {laser}:
            os.remove(old)
    for name, q in posed:
        q.exportStep(os.path.join(G.PartsDir, name))
    G.Dxf(os.path.join(G.PartsDir, laser), polys, circles)
    with open(Report19, "w", encoding="ascii", newline="\n") as f:
        f.write(text)
    return 0


G.Run(Main)
