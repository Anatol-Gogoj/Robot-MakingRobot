# X1P step 3: the pictures of the motor tower and of its printed parts (issue 637, ADR-0046). Run headless, after
# build_x1p_step3_files.py:
#   freecadcmd tools/x1p/render_x1p_step3.py
# It draws the model of x1p_step3_model.py and reads the STEP files 19-2x to 19-5x in CAD/19_x1p_tower/parts/. It writes
# CAD/19_x1p_tower/19-20_X1P_step3_v01_<view>.png. X1P_VIEWS=overall,drive_from_below draws only these views. The renderer
# (tools/cad_mesh.py, tools/render_meshes.py) needs a Python with pyvista: RMR_RENDER_PYTHON, or the first one on PATH
# that has it.
#
# Colors: Paul Tol's bright scheme. Fork red, other prints yellow, acrylic cyan, masks blue, cartridges green, motors dark,
# moving cables purple. The masks carry the stand-in stencil. The gantry's members and the parked lid are plain boxes.
import glob
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [Here, os.path.dirname(Here)]
import cad_mesh as Mesh
import Part

import x1p_geom as G
import x1p_step3_model as M

Stem = os.path.join(G.OutDir, "19-20_X1P_step3_v01_")
Size = (1800, 1200)
Tol = dict(
    blue="#4477AA",
    red="#EE6677",
    green="#228833",
    yellow="#CCBB44",
    cyan="#66CCEE",
    purple="#AA3377",
    grey="#BBBBBB",
    dark="#555555",
    white="#EEEEEE",
)
Eye = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]
Lid = (177.0, 418.0, 277.0, 519.0, 284.0, 337.0)  # today's lid, parked, as in build_x1p_step3.py
Only = [v for v in os.environ.get("X1P_VIEWS", "").split(",") if v]


def Render(parts, shots):
    """parts: (key, shape, color, transparency); shots: (view, direction to the eye, center, height, keys)"""
    shots = [s for s in shots if not Only or s[0] in Only]
    used = {k for s in shots for k in s[4]}
    if not shots:
        return
    tmp = tempfile.mkdtemp(prefix="x1p_")
    try:
        scene = Mesh.HeadlessParts(tmp, 0.15)
        try:
            for key, shape, color, clear in parts:
                if key in used:
                    # a compound has no placement of its own, so none is lost
                    scene.Add(key, Part.makeCompound([shape]), Tol[color], clear)
            for view, back, center, height, keys in shots:
                camera = Mesh.Camera(scene.Client, lambda keys=keys: {k: (True, Eye) for k in keys})
                camera.Look(back, center, height)
                camera.Save(Stem + view + ".png", *Size)
                print("wrote", view)
        finally:
            scene.Close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def Color(name, part):
    if part["group"] == "fork":
        return "red"
    if part["make"].startswith("print"):
        return "yellow"
    if part["make"] == M.Laser:
        return "cyan"
    return "dark" if "motor" in name or "switch" in name or "sensor" in name else "grey"


def Tower():
    """The tower at the handover with a set on the fork and a set in every slot, at its final place."""
    rows = []
    for n, p in M.Parts().items():
        rows.append((n, M.Place(p, M.ZHand, M.SeatHome), Color(n, p), 0))
    rows.append(("carried mask", M.CarriedSet(M.SeatHome, M.ZHand, M.Mask()), "blue", 0))
    rows.append(("carried cartridge", M.CarriedSet(M.SeatHome, M.ZHand, M.Cartridge()), "green", 0))
    for k in range(1, M.Slots + 1):
        rows.append(("stored mask %d" % k, M.StoredSet(k, M.Mask()), "blue", 0))
        rows.append(("stored cartridge %d" % k, M.StoredSet(k, M.Cartridge()), "green", 0))
    for k in (0, 1):
        rows.append(("moving cable %d" % (k + 1), M.Loop(M.ZHand, k), "purple", 0))
    return rows


def Views():
    rows = Tower()
    names = [r[0] for r in rows]
    rows += [("clear " + n, s, color, 70) for n, s, color, _ in rows if n == "drive tray"]  # to see the belt from below
    group = {n: p["group"] for n, p in M.Parts().items()}

    def Pick(test):
        return [r[0] for r in rows if test(r[0])]

    def Stored(n):
        return n.startswith("stored ")

    def Carried(n):
        return n.startswith("carried ")

    def Head(n):
        return Carried(n) or group.get(n) in ("fork", "pinion", "elevator")

    def Drive(n):
        words = ("drive t", "elevator motor", "elevator screw", "elevator belt", "screw bearing", "elevator post foot")
        return n.startswith(words + ("home switch", "thrust", "clear drive tray")) and n != "drive tray"

    def Rack(n):
        return n.startswith(("cassette ", "stored ", "base cassette"))

    xc = M.Xc
    shots = [
        ("overall", (-0.8, -1.0, 0.45), (xc + 40, 200, 168), 510, names),
        ("from_the_right", (1.0, -0.55, 0.35), (xc + 40, 200, 178), 470, names),
        ("handover", (1.0, -0.8, 0.9), (xc, 205, M.ZHand - 10), 270, Pick(Head)),
        (
            "deck_without_the_set",
            (1.0, -0.6, 1.0),
            (xc, 205, M.ZHand - 10),
            260,
            Pick(lambda n: Head(n) and not Carried(n)),
        ),
        (
            "deck_from_below",
            (0.6, -0.8, -1.0),
            (xc, 205, M.ZHand - 30),
            270,
            Pick(lambda n: Head(n) and not Carried(n)),
        ),
        (
            "drive_from_below",
            (0.5, -0.9, -1.0),
            (400, 190, 45),
            200,
            Pick(Drive),
        ),
        ("rack_B", (-0.75, -1.0, 0.35), (326, 70, 176), 430, Pick(Rack)),
    ]
    # the two places, from above
    for place, dx in M.Places.items():
        keys = []
        for n, s, color, clear in rows[:]:
            if n in Tower.Names:
                key = "%s %s" % (place, n)
                rows.append((key, G.Moved(s, dx), color, clear))
                keys.append(key)
        for n, b in M.Gantry.items():
            if "top" not in n:
                rows.append(("%s %s" % (place, n), G.Box(*b), "white", 0))
                keys.append("%s %s" % (place, n))
        if place == "first":
            rows.append(("lid", G.Box(*Lid), "white", 55))
            keys.append("lid")
        shots.append(("%s_place_from_above" % place, (0, -0.0001, 1), (475, 228, 200), 560, keys))
    return rows, shots


def PrintedParts():
    """One of each print file, in its print pose, in rows."""
    files = sorted(glob.glob(os.path.join(G.PartsDir, "19-??_X1P_s3_*.step")))
    want = 27 + (M.ShimT > 0)  # the shim under the fork's motor only has a file when a long shaft needs it
    if len(files) != want:
        raise RuntimeError("%d step 3 print files in %s, %d expected" % (len(files), G.PartsDir, want))
    parts, x, y, row = [], 0.0, 0.0, 0.0
    for path in files:
        s = Part.Shape()
        s.read(path)
        b = s.BoundBox
        if x + b.XLength > 640:
            x, y, row = 0.0, y + row + 20.0, 0.0
        name = os.path.basename(path)
        color = "red" if "PET-CF" in name else "yellow"
        parts.append((name[:5], G.Moved(s, x - b.XMin, y - b.YMin, -b.ZMin), color, 0))
        x, row = x + b.XLength + 20.0, max(row, b.YLength)
    height = max((y + row) * 1.05, 445)
    return parts, [("printed_parts", (0, -0.0001, 1), (320, (y + row) / 2, 0), height, [p[0] for p in parts])]


def Main():
    Mesh.LowPriority()
    Tower.Names = {r[0] for r in Tower()}
    Render(*Views())
    if not Only or "printed_parts" in Only:
        Render(*PrintedParts())
    return 0


G.Run(Main)
