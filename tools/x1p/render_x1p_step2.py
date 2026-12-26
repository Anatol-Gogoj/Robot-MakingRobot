# X1P step 2: the pictures of the prototype and of its printed parts (issue 623, ADR-0046). Run headless, after
# build_x1p_step2_files.py:
#   freecadcmd tools/x1p/render_x1p_step2.py
# It draws the model of x1p_step2_model.py and reads the STEP files 19-6x to 19-9x in CAD/19_x1p_tower/parts/. It writes
# CAD/19_x1p_tower/19-61_X1P_step2_v04_<view>.png. The renderer (tools/cad_mesh.py, tools/render_meshes.py) needs a
# Python with pyvista: RMR_RENDER_PYTHON, or the first one on PATH that has it.
#
# Colors: Paul Tol's bright scheme. In the pictures the masks carry the stand-in stencil and the draw latch is nine plain
# boxes.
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
import x1p_step2_model as M

Stem = os.path.join(G.OutDir, "19-61_X1P_step2_v04_")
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
    orange="#EE8866",
)
Eye = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]


def Render(parts, shots):
    """parts: (key, shape, color, transparency); shots: (view, direction to the eye, center, height, keys)"""
    tmp = tempfile.mkdtemp(prefix="x1p_")
    try:
        scene = Mesh.HeadlessParts(tmp, 0.15)
        try:
            for key, shape, color, clear in parts:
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


def Prototype():
    home = M.AtHome()
    parts = [("p%03d" % i, s, c, 55 if n == "base plate" else 0) for i, (n, s, c) in enumerate(home)]
    parts.append(("deckClear", next(s for n, s, _ in home if n == "deck"), "grey", 65))

    def Pick(test):
        return ["p%03d" % i for i, (n, _, _) in enumerate(home) if test(n)]

    def Lift(n):
        names = ("lift platform", "lift screw", "thumb wheel", "pedestal", "base plate", "pinion", "idler", "link bar")
        return n in names or n.startswith(("fork ", "rod", "height ring", "plate foot", "rail ", "bridge"))

    def Lane(n):
        return n in ("deck", "idler", "pinion", "wire")

    def RackA(n):
        return n.startswith(("comb foot A", "comb A", "base plate", "plate foot", "rail ", "bridge"))

    def Frame(n):
        return n.startswith(("rail ", "bridge", "plate foot"))

    bare = Pick(lambda n: "mask" not in n)
    everything = Pick(lambda n: True)
    fork = Pick(lambda n: Lane(n) or n.startswith("fork ") or n == "link bar")
    lift = Pick(Lift) + ["deckClear"]
    xc, (lx, ly) = M.Xc, M.LiftXY
    return parts, [
        ("overall", (-0.75, -1.0, 0.6), (xc, 213, 90), 455, everything),
        ("side", (-1, 0.0001, 0.05), (xc, 213, 40), 330, everything),
        ("top", (0, -0.0001, 1), (xc, 213, 60), 480, bare),
        ("rack_B_cassette", (-0.9, -0.8, 0.55), (xc, 35, 45), 250, bare),
        ("deck_and_fork", (1.0, -0.6, 0.9), (xc, 207, 60), 260, fork),
        ("deck_from_below", (-0.6, -0.8, -1.0), (xc - 10, 207, 50), 260, Pick(Lane)),
        ("rack_A_feet", (-0.8, 0.9, 0.6), (325, 401, 40), 230, Pick(RackA)),
        ("frame_from_below", (0, 0.35, -1), (xc, 213, 5), 480, Pick(Frame)),
        ("lift", (-0.55, -0.9, 0.35), (lx, ly, 25), 230, lift),
        ("lift_side", (-1, 0.0001, 0), (lx, ly, 12), 170, lift),
    ]


def PrintedParts():
    """One of each print file, in its print pose, in rows."""
    files = sorted(glob.glob(os.path.join(G.PartsDir, "19-??_X1P_s2_*.step")))
    if len(files) != 25:
        raise RuntimeError("%d step 2 print files in %s, 25 expected" % (len(files), G.PartsDir))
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
    Render(*Prototype())
    Render(*PrintedParts())
    return 0


G.Run(Main)
