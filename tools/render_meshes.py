# Off-screen renderer for the CAD meshes of tools/cad_mesh.py (issue 560). Plain Python with pyvista (VTK); no FreeCAD.
#
# It never shows a window: the plotter is off screen, VTK's own message window is sent to stderr, and the process runs
# below normal priority. On a laptop with two GPUs Windows gives it the integrated one unless told otherwise; the GPU it
# got is printed at start ("renderer").
#
# Uses:
#   python tools/render_meshes.py views <scene.json> --out <prefix> [--views iso,front,top,right] [--size 1800x1200]
#          [--color-by <prop> --colors <json>] [--suffix _provenance]
#       one PNG per view, <prefix>_view_<name><suffix>.png, each fitted to the visible parts as FreeCAD's fitAll().
#   python tools/render_meshes.py gif <frames.json> --out <file.gif>
#       frames.json: {"scene": <scene.json>, "size": [w, h], "fps": 8, "camera": {...},
#                     "frames": [{"parts": {name: [16 floats] or null}, "camera": {...}, "hold": 0, "caption": ""}]}
#       In a frame, "parts" lists every part to draw (its matrix, or null for its manifest placement); a part left out is
#       hidden. camera is {"view": "iso"} (fitted to the first frame, then held) or {"back": [x, y, z],
#       "center": [x, y, z], "height": mm, "up": [x, y, z] (default +Z)}; a frame may set its own.
#   python tools/render_meshes.py shots <scene.json> <shots.json> --out <prefix> [--only name,name]
#       a list of pictures of one scene, each with its own camera, parts and legend: [{"name": "iso", "size": [w, h],
#       "camera": {...}, "hide": [regex, ...], "show": [regex, ...], "only": [regex, ...], "clip": [[nx, ny, nz, x, y, z]],
#       "color_by": prop, "colors": {value: color}, "recolor": [[regex, color], ...],
#       "title": "", "legend": [["#RRGGBB", "text"], ...], "note": ""}].
#       hide and show match part names and add to the scene's own visibility; "only" draws the matching parts alone;
#       "fit" (a list of regexes) fits a camera with a "back" but no "center" to the matching parts.
#   python tools/render_meshes.py serve <mesh dir>
#       JSON lines on stdin, one reply per line on stdout, for tools/cad_mesh.py's RenderClient.
#
# Colors are Paul Tol's (the scene's own, or --colors). Lines are each solid's edges, as FreeCAD's "Flat Lines".

import argparse
import json
import os
import sys

import numpy as np

Views = {                      # back (toward the camera), up: FreeCAD's standard views
    "iso": ((1.0, -1.0, 1.0), (0.0, 0.0, 1.0)),
    "front": ((0.0, -1.0, 0.0), (0.0, 0.0, 1.0)),
    "top": ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
    "right": ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "rear": ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "left": ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "bottom": ((0.0, 0.0, -1.0), (0.0, -1.0, 0.0)),
}
Supersample = 2                 # render at twice the size and scale down: smooth edges without MSAA
FitMargin = 1.08


def LowPriority():
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
        else:
            os.nice(10)
    except Exception:
        pass


class WindowCheck:
    """Windows only: a hook on this thread that sees every window message as it is handled, so a window that is shown
    even for one frame is counted (WM_SHOWWINDOW, SWP_SHOWWINDOW or WS_VISIBLE). VTK makes its windows on this thread.
    Shown: the windows seen shown; it should stay empty."""

    def __init__(self):
        self.Shown, self.Hook, self.Proc = set(), None, None
        if sys.platform != "win32":
            return
        import ctypes
        import ctypes.wintypes as wt

        class Ret(ctypes.Structure):
            _fields_ = [("lResult", wt.LPARAM), ("lParam", wt.LPARAM), ("wParam", wt.WPARAM), ("message", wt.UINT),
                        ("hwnd", wt.HWND)]

        class Pos(ctypes.Structure):
            _fields_ = [("hwnd", wt.HWND), ("after", wt.HWND), ("x", ctypes.c_int), ("y", ctypes.c_int),
                        ("cx", ctypes.c_int), ("cy", ctypes.c_int), ("flags", wt.UINT)]

        user32 = ctypes.windll.user32
        user32.CallNextHookEx.argtypes = [wt.HHOOK, ctypes.c_int, wt.WPARAM, wt.LPARAM]
        user32.CallNextHookEx.restype = wt.LPARAM
        user32.GetWindowLongW.restype = ctypes.c_long
        user32.SetWindowsHookExW.restype = wt.HHOOK

        def Proc(code, wparam, lparam):
            if code >= 0:
                m = Ret.from_address(lparam)
                if (m.message == 0x0018 and m.wParam) or (m.message == 0x0047 and
                                                         Pos.from_address(m.lParam).flags & 0x0040) or \
                        user32.GetWindowLongW(m.hwnd, -16) & 0x10000000:
                    self.Shown.add(m.hwnd)
            return user32.CallNextHookEx(None, code, wparam, lparam)

        self.User32 = user32
        self.Proc = ctypes.WINFUNCTYPE(wt.LPARAM, ctypes.c_int, wt.WPARAM, wt.LPARAM)(Proc)
        self.Hook = user32.SetWindowsHookExW(12, self.Proc, None, ctypes.windll.kernel32.GetCurrentThreadId())

    def Report(self):
        if self.Hook:
            self.User32.UnhookWindowsHookEx(self.Hook)
            self.Hook = None
        text = "window check: %s" % ("%d window(s) SHOWN" % len(self.Shown) if self.Shown else
                                     "no window shown" if sys.platform == "win32" else "not checked")
        print(text, file=sys.stderr)
        return text


def QuietVtk():
    """VTK's warnings to stderr: on Windows its default output window is a window."""
    from vtkmodules.vtkCommonCore import vtkOutputWindow
    w = vtkOutputWindow.GetInstance()
    if hasattr(w, "SetDisplayModeToAlwaysStdErr"):
        w.SetDisplayModeToAlwaysStdErr()


def Rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[k:k + 2], 16) / 255.0 for k in (0, 2, 4))


def ReadPly(path):
    """Points and the face or edge index array of a binary PLY written by tools/cad_mesh.py."""
    with open(path, "rb") as f:
        head = []
        while True:
            line = f.readline().decode("ascii").strip()
            head.append(line)
            if line == "end_header":
                break
        counts = {}
        for line in head:
            if line.startswith("element "):
                _, name, n = line.split()
                counts[name] = int(n)
        pts = np.frombuffer(f.read(12 * counts["vertex"]), "<f4").reshape(-1, 3)
        if "face" in counts:
            rec = np.frombuffer(f.read(13 * counts["face"]), dtype=[("n", "u1"), ("i", "<i4", (3,))])
            return pts, rec["i"], "face"
        segs = np.frombuffer(f.read(8 * counts.get("edge", 0)), "<i4").reshape(-1, 2)
        return pts, segs, "edge"


class MeshRenderer:
    """One off-screen plotter; parts are added once and posed, shown and hidden per picture."""

    def __init__(self, meshDir):
        import pyvista as pv
        from vtkmodules.vtkRenderingCore import vtkLight
        self.Check = WindowCheck()
        QuietVtk()
        self.Pv, self.Dir = pv, meshDir
        self.Plot = pv.Plotter(off_screen=True, window_size=(800, 600), lighting="none")
        self.Plot.set_background("white")
        light = vtkLight()
        light.SetLightTypeToHeadlight()
        light.SetIntensity(1.0)
        self.Plot.renderer.AddLight(light)
        self.Plot.enable_depth_peeling(number_of_peels=12, occlusion_ratio=0.0)
        self.Plot.enable_parallel_projection()
        self.Meshes, self.Parts = {}, {}            # mesh file: (faces, edges); name: dict(actors, style)

    def Renderer(self):
        self.Plot.screenshot(None, return_img=True)       # the context exists only after a first render
        info = self.Plot.render_window.ReportCapabilities()
        line = [s for s in info.splitlines() if "renderer string" in s]
        return line[0].split(":", 1)[1].strip() if line else "unknown"

    def Load(self, mesh, edges):
        if mesh not in self.Meshes:
            pv = self.Pv
            pts, tris, _ = ReadPly(os.path.join(self.Dir, mesh))
            faces = pv.PolyData(pts.astype(float), np.hstack([np.full((len(tris), 1), 3), tris]).ravel()) if len(tris) \
                else None
            if faces is not None:
                faces = faces.compute_normals(cell_normals=False, point_normals=True, split_vertices=False,
                                              consistent_normals=False, auto_orient_normals=False)
            lines = None
            if edges and os.path.exists(os.path.join(self.Dir, edges)):
                epts, segs, _ = ReadPly(os.path.join(self.Dir, edges))
                if len(segs):
                    lines = pv.PolyData(epts.astype(float), lines=np.hstack([np.full((len(segs), 1), 2), segs]).ravel())
            self.Meshes[mesh] = (faces, lines)
        return self.Meshes[mesh]

    def Part(self, name, mesh=None, edges=None, color="#BBBBBB", transparency=0, lines=True, lineColor="#333333",
             lineWidth=1.0, like=None, matrix=None, visible=True, **_):
        if like is not None:
            p = self.Parts[like]
            mesh, edges, color, transparency, lines, lineColor, lineWidth = (p["mesh"], p["edges"], p["color"],
                                                                             p["transparency"], p["lines"],
                                                                             p["lineColor"], p["lineWidth"])
        faces, edgeLines = self.Load(mesh, edges)
        opacity = 1.0 - transparency / 100.0
        actors = []
        if faces is not None:
            a = self.Plot.add_mesh(faces, color=Rgb(color), opacity=opacity, smooth_shading=True, ambient=0.45,
                                   diffuse=0.55, specular=0.10, specular_power=20, culling=False, reset_camera=False)
            m = a.GetMapper()
            m.SetResolveCoincidentTopologyToPolygonOffset()
            m.SetRelativeCoincidentTopologyPolygonOffsetParameters(1.5, 1.5)
            actors.append(a)
        if lines and edgeLines is not None:
            a = self.Plot.add_mesh(edgeLines, color=Rgb(lineColor), line_width=lineWidth * Supersample,
                                   lighting=False, reset_camera=False)
            actors.append(a)
        self.Parts[name] = dict(actors=actors, faces=faces is not None, mesh=mesh, edges=edges, color=color, transparency=transparency,
                                lines=lines, lineColor=lineColor, lineWidth=lineWidth, matrix=matrix, visible=visible)
        self.Pose(name, matrix)

    def Pose(self, name, matrix):
        if matrix is None:
            return
        m = np.array(matrix, float).reshape(4, 4)
        for a in self.Parts[name]["actors"]:
            a.user_matrix = m

    def Recolor(self, name, color):
        p = self.Parts[name]
        p["color"] = color
        if p["actors"] and p["faces"]:
            p["actors"][0].prop.color = Rgb(color)

    def Show(self, shown):
        """shown: {name: matrix or None}; every other part is hidden."""
        for name, p in self.Parts.items():
            seen = name in shown
            for a in p["actors"]:
                a.visibility = seen
            if seen and shown[name] is not None:
                self.Pose(name, shown[name])

    def Bounds(self):
        """Corners of every visible actor's box, after its placement (clip planes are not taken into account)."""
        out = []
        for p in self.Parts.values():
            for a in p["actors"][:1]:
                if a.visibility:
                    b = a.GetBounds()
                    out += [(x, y, z) for x in b[0:2] for y in b[2:4] for z in b[4:6]]
        return np.array(out) if out else np.zeros((1, 3))

    def Camera(self, size, camera):
        """camera: {"view": name} fitted to what is visible, or {"back", "center", "height"} (x1_tower_views.Camera)."""
        w, h = size
        if "view" in camera:
            back, up = Views[camera["view"]]
        else:
            back, up = camera["back"], camera.get("up", (0.0, 0.0, 1.0))
        z = np.array(back, float)
        z /= np.linalg.norm(z)
        x = np.cross(up, z)
        if np.linalg.norm(x) < 1e-9:
            x = np.cross((0.0, 1.0, 0.0), z)
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        if "view" in camera:
            c = self.Bounds()
            u, v = c @ x, c @ y
            mid = (u.min() + u.max()) / 2.0, (v.min() + v.max()) / 2.0
            center = x * mid[0] + y * mid[1] + z * float(np.mean(c @ z))
            half = max((v.max() - v.min()) / 2.0, (u.max() - u.min()) / 2.0 * h / float(w)) * FitMargin or 1.0
        else:
            center = np.array(camera["center"], float)
            half = camera["height"] / 2.0 * h / float(min(w, h))        # FreeCAD's height spans the shorter side
        self.Fitted = dict(back=list(map(float, back)), up=list(map(float, up)), center=[float(v) for v in center],
                           height=float(half * 2.0 * min(w, h) / float(h)))
        cam = self.Plot.camera
        cam.focal_point = tuple(center)
        cam.position = tuple(center + z * 5000.0)
        cam.up = tuple(y)
        cam.parallel_projection = True
        cam.parallel_scale = half
        self.Plot.renderer.ResetCameraClippingRange()

    def Clip(self, planes):
        from vtkmodules.vtkCommonDataModel import vtkPlane
        objs = []
        for p in planes or []:
            q = vtkPlane()
            q.SetNormal(*p[0:3])
            q.SetOrigin(*p[3:6])
            objs.append(q)
        for part in self.Parts.values():
            for a in part["actors"]:
                m = a.GetMapper()
                m.RemoveAllClippingPlanes()
                for q in objs:
                    m.AddClippingPlane(q)

    def Render(self, path, size, camera, shown=None, clip=None):
        from PIL import Image
        if shown is not None:
            self.Show(shown)
        w, h = int(size[0]), int(size[1])
        self.Plot.window_size = (w * Supersample, h * Supersample)
        self.Clip(clip)
        self.Camera((w, h), camera)
        self.Plot.render()                          # a resize leaves the old frame in the buffer until a full render
        self.Plot.renderer.ResetCameraClippingRange()
        img = self.Plot.screenshot(None, return_img=True)
        im = Image.fromarray(img).convert("RGB").resize((w, h), Image.LANCZOS)
        if path:
            im.save(path)
        return im

    def Close(self):
        self.Plot.close()
        return self.Check.Report()


def LoadScene(r, scenePath):
    with open(scenePath) as f:
        scene = json.load(f)
    for p in scene["parts"]:
        r.Part(**p)
    return scene


def Shown(r):
    return {n: None for n, p in r.Parts.items() if p["visible"]}


def Gif(images, path, fps=8, holds=None, colors=128):
    """Frames to one GIF with one shared palette. holds: extra hundredths of a second per frame index."""
    from PIL import Image
    holds = holds or {}
    step, (w, h) = max(1, len(images) // 24), images[0].size
    sample = images[::step]
    strip = Image.new("RGB", (w, h * len(sample)))
    for k, im in enumerate(sample):
        strip.paste(im, (0, k * h))
    palette = strip.quantize(colors, method=Image.Quantize.MEDIANCUT)
    flat = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in images]
    times = [int(1000 / fps) + 10 * int(holds.get(k, 0)) for k in range(len(images))]
    flat[0].save(path, save_all=True, append_images=flat[1:], duration=times, loop=0, optimize=True, disposal=1)


# ------------------------------------------------------------------------------------------ commands
def ViewsCommand(args):
    r = MeshRenderer(os.path.dirname(os.path.abspath(args.scene)))
    print("renderer: %s" % r.Renderer(), file=sys.stderr)
    LoadScene(r, args.scene)
    if args.color_by:
        colors = json.loads(open(args.colors).read() if os.path.exists(args.colors) else args.colors)
        with open(args.scene) as f:
            for p in json.load(f)["parts"]:
                value = p["props"].get(args.color_by)
                if value in colors:
                    r.Recolor(p["name"], colors[value])
    w, h = (int(v) for v in args.size.lower().split("x"))
    for name in args.views.split(","):
        path = "%s_view_%s%s.png" % (args.out, name, args.suffix)
        r.Render(path, (w, h), dict(view=name), Shown(r))
        print(path)
    r.Close()


def Font(size):
    from PIL import ImageFont
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def Annotate(im, title, legend, note):
    """A title at the top left, a color legend under it and a note at the bottom, on a white band of their own height."""
    from PIL import Image, ImageDraw
    w, h = im.size
    big, small, step = Font(max(18, w // 52)), Font(max(14, w // 75)), max(22, w // 48)
    d = ImageDraw.Draw(im)
    rows, x = [[]], 16
    for color, text in legend:
        need = step + 8 + d.textlength(text, font=small) + 28
        if x + need > w - 16 and rows[-1]:
            rows.append([])
            x = 16
        rows[-1].append((x, color, text))
        x += need
    head = (step + 18 if title else 8) + (len(rows) * (step + 4) + 8 if legend else 0)
    foot = step + 6 if note else 0
    out = Image.new("RGB", (w, h + head + foot), "white")
    out.paste(im, (0, head))
    d = ImageDraw.Draw(out)
    y = 10
    if title:
        d.text((16, y), title, fill="#222222", font=big)
        y += step + 10
    for row in rows if legend else []:
        for x, color, text in row:
            d.rectangle((x, y + 3, x + step - 6, y + step - 5), fill=color, outline="#333333")
            d.text((x + step + 2, y + 2), text, fill="#222222", font=small)
        y += step + 4
    if note:
        d.text((16, h + head + 4), note, fill="#555555", font=small)
    return out


def ShotsCommand(args):
    import re
    r = MeshRenderer(os.path.dirname(os.path.abspath(args.scene)))
    print("renderer: %s" % r.Renderer(), file=sys.stderr)
    scene = LoadScene(r, args.scene)
    props = {p["name"]: p["props"] for p in scene["parts"]}
    base = {p["name"]: p["color"] for p in scene["parts"]}
    with open(args.shots) as f:
        shots = json.load(f)
    wanted = args.only.split(",") if args.only else None

    def Match(patterns, name):
        return any(re.search(q, name) for q in patterns)

    for s in shots:
        if wanted and s["name"] not in wanted:
            continue
        for name, color in base.items():
            if s.get("color_by"):
                color = s.get("colors", {}).get(props[name].get(s["color_by"]), color)
            for pattern, other in s.get("recolor", []):
                color = other if re.search(pattern, name) else color
            r.Recolor(name, color)
        seen = {n for n, p in r.Parts.items() if p["visible"]}
        seen |= {n for n in r.Parts if Match(s.get("show", []), n)}
        seen -= {n for n in seen if Match(s.get("hide", []), n)}
        if s.get("only"):
            seen = {n for n in seen if Match(s["only"], n)}
        camera = dict(s.get("camera", dict(view="iso")))
        size = s.get("size", [1800, 1200])
        if "back" in camera and "center" not in camera:
            fit = {n: None for n in seen if Match(s["fit"], n)} if s.get("fit") else dict.fromkeys(seen)
            r.Show(fit)
            Views["_fit"] = (tuple(camera["back"]), tuple(camera.get("up", (0.0, 0.0, 1.0))))
            r.Camera(size, dict(view="_fit"))
            camera = dict(r.Fitted)
        im = r.Render(None, size, camera, dict.fromkeys(seen), s.get("clip"))
        path = "%s_%s.png" % (args.out, s["name"])
        Annotate(im, s.get("title", ""), s.get("legend", []), s.get("note", "")).save(path)
        print(path)
    r.Close()


def GifCommand(args):
    with open(args.frames) as f:
        spec = json.load(f)
    scenePath = os.path.join(os.path.dirname(os.path.abspath(args.frames)), spec["scene"])
    r = MeshRenderer(os.path.dirname(scenePath))
    print("renderer: %s" % r.Renderer(), file=sys.stderr)
    LoadScene(r, scenePath)
    images, holds, fixed = [], {}, None
    for k, fr in enumerate(spec["frames"]):
        camera = fr.get("camera", fixed or spec.get("camera", dict(view="iso")))
        images.append(r.Render(None, spec["size"], camera, fr["parts"], fr.get("clip")))
        if fixed is None and "view" in camera and "camera" not in fr:
            fixed = r.Fitted                        # a view is fitted to the first frame and then held still
        if fr.get("hold"):
            holds[k] = fr["hold"]
    Gif(images, args.out, spec.get("fps", 8), holds)
    r.Close()
    print("%s: %d frames, %.2f MB" % (args.out, len(images), os.path.getsize(args.out) / 1e6))


def Serve(args):
    sys.stdout.flush()
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")      # the reply pipe; nothing else may write to it
    os.dup2(2, 1)                               # VTK, drivers and print() go to stderr from here on
    sys.stdout = sys.stderr
    r = MeshRenderer(args.dir)
    out.write(json.dumps(dict(ok=True, renderer=r.Renderer())) + "\n")
    out.flush()
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            c = json.loads(line)
            cmd = c.pop("cmd")
            if cmd == "quit":
                out.write(json.dumps(dict(ok=True, check=r.Close())) + "\n")
                out.flush()
                return
            if cmd == "part":
                r.Part(**c)
            elif cmd == "render":
                shown = {n: m for n, m in c["parts"].items() if n in r.Parts}
                r.Render(c["path"], c["size"], c["camera"], shown, c.get("clip"))
            else:
                raise ValueError("unknown command %r" % cmd)
            reply = dict(ok=True)
        except Exception as e:
            reply = dict(ok=False, error="%s: %s" % (type(e).__name__, e))
        out.write(json.dumps(reply) + "\n")
        out.flush()
    r.Close()


def Main():
    LowPriority()
    ap = argparse.ArgumentParser(description="Off-screen renders of tools/cad_mesh.py meshes (pyvista)")
    sub = ap.add_subparsers(dest="command", required=True)
    v = sub.add_parser("views")
    v.add_argument("scene")
    v.add_argument("--out", required=True, help="prefix: <out>_view_<name>.png")
    v.add_argument("--views", default="iso,front,top,right")
    v.add_argument("--size", default="1800x1200")
    v.add_argument("--color-by", default=None, help="a part property whose value picks the color")
    v.add_argument("--colors", default="{}", help="JSON or a JSON file: {value: '#RRGGBB'}")
    v.add_argument("--suffix", default="")
    g = sub.add_parser("gif")
    g.add_argument("frames")
    g.add_argument("--out", required=True)
    t = sub.add_parser("shots")
    t.add_argument("scene")
    t.add_argument("shots")
    t.add_argument("--out", required=True, help="prefix: <out>_<name>.png")
    t.add_argument("--only", default="")
    s = sub.add_parser("serve")
    s.add_argument("dir")
    args = ap.parse_args()
    dict(views=ViewsCommand, gif=GifCommand, shots=ShotsCommand, serve=Serve)[args.command](args)


if __name__ == "__main__":
    Main()
