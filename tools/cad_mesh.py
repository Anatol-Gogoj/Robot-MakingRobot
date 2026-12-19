# Meshes for the off-screen renderer (issue 560). Runs inside FreeCAD, headless (freecadcmd), never in the GUI.
#
# It turns FreeCAD shapes into triangle meshes and edge lines, written as binary PLY files with a JSON manifest
# (scene.json) that carries each part's color, transparency, visibility, placement and string properties. The renderer,
# tools/render_meshes.py, reads them in a separate Python with pyvista (VTK), off screen. A Blender showcase render can read
# the same files: the face PLYs import as they are, and scene.json gives the colors and placements.
#
# Formats (all lengths in mm, little endian):
#   <key>.ply        vertices (float x, y, z) and triangles, in the part's own frame. Each face of the solid has its own
#                    vertices, so curved faces shade smooth and edges between faces stay sharp.
#   <key>_edges.ply  vertices and line segments (element edge, int vertex1, int vertex2): the solid's edges, as FreeCAD
#                    draws them in "Flat Lines".
#   scene.json       {"parts": [{"name", "mesh", "edges", "color", "transparency", "visible", "lines", "lineColor",
#                    "lineWidth", "matrix", "props"}]}. matrix is the 4 x 4 placement, row major; transparency is 0..100
#                    as in FreeCAD. Parts that share a shape share one mesh key.
#
# Also here: the FCStd's view colors read without the GUI (FcstdStyles), and RenderClient, which runs
# tools/render_meshes.py --serve as a child process for scripts that render many frames (tools/x1_tower_animation.py).

import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

import FreeCAD

Here = os.path.dirname(os.path.abspath(__file__))
DefaultDeviation = 0.5          # FreeCAD's default view deviation, in percent of the part's size
AngularDeflection = 0.5         # radians, as FreeCAD's tessellate()
TolBright = ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377", "#BBBBBB"]


# ------------------------------------------------------------------------------------------ priority
def LowPriority():
    """Run this process below normal priority, so a render does not compete with the desktop."""
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
        else:
            os.nice(10)
    except Exception:
        pass


# ------------------------------------------------------------------------------------------ meshes
def Deflection(shape, deviation=DefaultDeviation):
    """FreeCAD's own rule for the view mesh: the box's three sizes summed, / 300, x deviation."""
    b = shape.BoundBox
    return max((b.XLength + b.YLength + b.ZLength) / 300.0 * deviation, 1e-3)


def Local(shape):
    """The shape in its own frame: a copy with its placement cleared."""
    s = shape.copy()
    s.Placement = FreeCAD.Placement()
    return s


def Triangles(shape, deflection):
    """Points (n x 3 float32) and triangles (m x 3 int32); each face keeps its own points."""
    pts, tris, n = [], [], 0
    shape.tessellate(deflection)
    for f in shape.Faces:
        p, t = f.tessellate(deflection)
        if not t:
            continue
        pts.extend((v.x, v.y, v.z) for v in p)
        tris.extend((a + n, b + n, c + n) for a, b, c in t)
        n += len(p)
    return np.array(pts, np.float32).reshape(-1, 3), np.array(tris, np.int32).reshape(-1, 3)


def EdgeLines(shape, deflection):
    """Points and segments of every edge, each edge a polyline."""
    pts, segs, n = [], [], 0
    for e in shape.Edges:
        try:
            p = e.discretize(Deflection=deflection)
        except Exception:
            continue
        if len(p) < 2:
            continue
        pts.extend((v.x, v.y, v.z) for v in p)
        segs.extend((n + k, n + k + 1) for k in range(len(p) - 1))
        n += len(p)
    return np.array(pts, np.float32).reshape(-1, 3), np.array(segs, np.int32).reshape(-1, 2)


def WritePly(path, pts, tris=None, segs=None):
    head = ["ply", "format binary_little_endian 1.0", "comment RMR tools/cad_mesh.py, mm",
            "element vertex %d" % len(pts), "property float x", "property float y", "property float z"]
    if tris is not None:
        head += ["element face %d" % len(tris), "property list uchar int vertex_indices"]
    if segs is not None:
        head += ["element edge %d" % len(segs), "property int vertex1", "property int vertex2"]
    with open(path, "wb") as f:
        f.write(("\n".join(head + ["end_header"]) + "\n").encode("ascii"))
        f.write(np.ascontiguousarray(pts, "<f4").tobytes())
        if tris is not None:
            rec = np.zeros(len(tris), dtype=[("n", "u1"), ("i", "<i4", (3,))])
            rec["n"], rec["i"] = 3, tris
            f.write(rec.tobytes())
        if segs is not None:
            f.write(np.ascontiguousarray(segs, "<i4").tobytes())


def MatrixOf(placement):
    m = placement.toMatrix()
    return [m.A11, m.A12, m.A13, m.A14, m.A21, m.A22, m.A23, m.A24, m.A31, m.A32, m.A33, m.A34, 0.0, 0.0, 0.0, 1.0]


def Hex(rgb):
    return "#%02X%02X%02X" % tuple(int(round(max(0.0, min(1.0, c)) * 255)) for c in rgb[:3])


def SafeKey(text):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text)[:80] or "part"


class MeshWriter:
    """Writes the meshes of one scene into a folder and collects its manifest."""

    def __init__(self, outDir, deviation=DefaultDeviation):
        self.Dir, self.Deviation = outDir, deviation
        os.makedirs(outDir, exist_ok=True)
        self.Parts, self.Keys = [], set()

    def Mesh(self, key, shape, deviation=None):
        """Writes one shape's meshes under a key, once; returns the key, or None for a shape with no faces."""
        key = SafeKey(key)
        if key in self.Keys:
            return key
        s = Local(shape)
        if not s.Faces and not s.Edges:
            return None
        d = Deflection(s, self.Deviation if deviation is None else deviation)
        pts, tris = Triangles(s, d)
        WritePly(os.path.join(self.Dir, key + ".ply"), pts, tris=tris)
        epts, segs = EdgeLines(s, d)
        WritePly(os.path.join(self.Dir, key + "_edges.ply"), epts, segs=segs)
        self.Keys.add(key)
        return key

    def Add(self, name, key, color="#BBBBBB", transparency=0, visible=True, lines=True, lineColor="#333333",
            lineWidth=1.0, matrix=None, props=None):
        part = dict(name=name, mesh=key + ".ply", edges=key + "_edges.ply", color=color, transparency=int(transparency),
                    visible=bool(visible), lines=bool(lines), lineColor=lineColor, lineWidth=float(lineWidth),
                    matrix=matrix or MatrixOf(FreeCAD.Placement()), props=props or {})
        self.Parts.append(part)
        return part

    def Save(self, extra=None):
        data = dict(units="mm", source="tools/cad_mesh.py", parts=self.Parts)
        data.update(extra or {})
        with open(os.path.join(self.Dir, "scene.json"), "w", newline="\n") as f:
            json.dump(data, f, indent=1)
        return os.path.join(self.Dir, "scene.json")


# ------------------------------------------------------------------------------------------ FCStd view colors
def Unpack(value):
    """FreeCAD's packed color, 0xRRGGBBAA, to '#RRGGBB'."""
    v = int(value) & 0xFFFFFFFF
    return "#%02X%02X%02X" % ((v >> 24) & 255, (v >> 16) & 255, (v >> 8) & 255)


def FcstdStyles(path):
    """The view style of each object in an FCStd's GuiDocument.xml, read without the GUI:
    {object name: dict(color, transparency, visible, lines, lineColor, lineWidth)}."""
    z = zipfile.ZipFile(path)
    if "GuiDocument.xml" not in z.namelist():
        return {}
    out = {}
    for vp in ET.fromstring(z.read("GuiDocument.xml")).iter("ViewProvider"):
        props = {p.get("name"): p for p in vp.iter("Property")}
        s = {}

        def Child(name, tag):
            p = props.get(name)
            return None if p is None else p.find(tag)

        e = Child("Visibility", "Bool")
        if e is not None:
            s["visible"] = e.get("value") == "true"
        e = Child("Transparency", "Integer")
        if e is not None:
            s["transparency"] = int(e.get("value"))
        e = Child("DisplayMode", "Integer")
        if e is not None:
            s["lines"] = e.get("value") == "0"          # Part view modes: 0 Flat Lines, 1 Shaded, 2 Wireframe, 3 Points
        e = Child("LineColor", "PropertyColor")
        if e is not None:
            s["lineColor"] = Unpack(e.get("value"))
        e = Child("LineWidth", "Float")
        if e is not None:
            s["lineWidth"] = float(e.get("value"))
        e = Child("ShapeColor", "PropertyColor")               # before FreeCAD 1.0
        if e is not None:
            s["color"] = Unpack(e.get("value"))
        e = Child("ShapeAppearance", "MaterialList")           # FreeCAD 1.0 and later: a binary file in the zip
        if e is not None and e.get("file") in z.namelist():
            b = z.read(e.get("file"))
            if len(b) >= 12 and int.from_bytes(b[0:4], "little") >= 1:
                s["color"] = Unpack(int.from_bytes(b[8:12], "little"))      # count, ambient, diffuse, ...
        out[vp.get("name")] = s
    return out


# ------------------------------------------------------------------------------------------ the renderer process
def RenderPython():
    """A Python that has pyvista: RMR_RENDER_PYTHON, else the first python on PATH that imports it."""
    flags = 0x08000000 if sys.platform == "win32" else 0                       # CREATE_NO_WINDOW
    tried = []
    env = os.environ.get("RMR_RENDER_PYTHON")
    candidates = [env] if env else []
    for name in ("python", "python3"):
        exe = shutil.which(name)
        if exe:
            candidates.append(exe)
    if sys.platform == "win32":
        try:
            found = subprocess.run(["where", "python"], capture_output=True, text=True, creationflags=flags).stdout
            candidates += [line.strip() for line in found.splitlines() if line.strip()]
        except OSError:
            pass
    for exe in candidates:
        if exe in tried:
            continue
        tried.append(exe)
        try:
            r = subprocess.run([exe, "-c", "import pyvista"], capture_output=True, creationflags=flags, timeout=120)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if r.returncode == 0:
            return exe
    raise RuntimeError("No Python with pyvista found (tried %s). Set RMR_RENDER_PYTHON." % ", ".join(tried))


class RenderClient:
    """tools/render_meshes.py --serve as a child process: below normal priority, no console window, one JSON line per
    command and per reply."""

    def __init__(self, meshDir, python=None):
        flags = 0
        if sys.platform == "win32":
            flags = 0x08000000 | 0x00004000                     # CREATE_NO_WINDOW, BELOW_NORMAL_PRIORITY_CLASS
        self.Proc = subprocess.Popen([python or RenderPython(), os.path.join(Here, "render_meshes.py"), "serve", meshDir],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                     creationflags=flags)
        hello = self.Read()
        self.Renderer = hello.get("renderer", "")
        print("render_meshes: %s" % self.Renderer)

    def Read(self):
        line = self.Proc.stdout.readline()
        if not line:
            raise RuntimeError("render_meshes.py stopped (exit %s)" % self.Proc.poll())
        reply = json.loads(line)
        if not reply.get("ok", False):
            raise RuntimeError("render_meshes.py: %s" % reply.get("error"))
        return reply

    def Send(self, **cmd):
        self.Proc.stdin.write(json.dumps(cmd) + "\n")
        self.Proc.stdin.flush()
        return self.Read()

    def Close(self):
        if self.Proc.poll() is None:
            try:
                print("render_meshes: %s" % self.Send(cmd="quit").get("check"))
            except Exception as e:
                print("render_meshes: no reply to quit (%s)" % e)
            self.Proc.wait(timeout=30)


class Camera:
    """The headless twin of tools/x1_tower_views.py's Camera: an orthographic look along -back at a center, cutting
    planes, and Save(), which renders the scene's visible parts through the renderer process.
    state(): {name: (visible, 16-float matrix)} for every part of the scene."""

    def __init__(self, client, state):
        self.Client, self.State = client, state
        self.View, self.Planes = None, []

    def Look(self, back, center, height):
        self.View = dict(back=list(back), center=list(center), height=float(height))

    def Cut(self, *planes):
        """Hide everything behind each plane: (normal toward what stays, a point on it)."""
        self.Planes = [list(n) + list(p) for n, p in planes]

    def Save(self, path, width, height):
        state = {n: m for n, (seen, m) in self.State().items() if seen}
        self.Client.Send(cmd="render", path=path, size=[int(width), int(height)], camera=self.View, clip=self.Planes,
                         parts=state)
        return path


class HeadlessParts:
    """Parts of a scene for the renderer process: their meshes, styles and shared meshes."""

    def __init__(self, meshDir, deviation=DefaultDeviation):
        self.Writer = MeshWriter(meshDir, deviation)
        self.Client = RenderClient(meshDir)
        self.Known = set()

    def Add(self, name, shape, color, transparency=0, lines=True, lineColor="#333333", lineWidth=1.0, deviation=None):
        key = self.Writer.Mesh(name, shape, deviation)
        if key is None:                         # nothing to draw; links to it draw nothing either
            return
        self.Known.add(name)
        self.Client.Send(cmd="part", name=name, mesh=key + ".ply", edges=key + "_edges.ply", color=color,
                         transparency=int(transparency), lines=bool(lines), lineColor=lineColor, lineWidth=lineWidth)

    def Like(self, name, proto):
        """A part that shares another part's mesh and style."""
        if proto in self.Known:
            self.Known.add(name)
            self.Client.Send(cmd="part", name=name, like=proto)

    def Close(self):
        self.Client.Close()
