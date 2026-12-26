# Animations and closeups of the X1 forklift storage tower's concept (issue 534, ADR-0040): one whole cycle, the fork
# under a mask, the presentation, and the swap of the cartridge magazines and of mask cassette B by hand. CONCEPT: not
# built, not ordered.
#
# Geometry: tools/x1_tower_model.py. Runs headless with freecadcmd (issue 560): the parts go to tools/cad_mesh.py's meshes
# and tools/render_meshes.py draws them off screen with pyvista, below normal priority, with no window. It still runs in
# the FreeCAD GUI by macro, where FreeCAD draws them; the closeups (_closeups.png) are drawn only there.
# It writes CAD/19_x1_tower/19-00_X1_tower_v01_: _cycle.gif, _closeup_fork.gif, _closeup_presentation.gif,
# _magazine_swap.gif, _magazine_swap.png, _cassette_swap.png and _closeups.png. The environment variable X1_SHOTS picks
# some of them: cycle, fork, presentation, swap, cassette, closeups.
#
# Before it draws a movement it compares what moves with everything else in every frame, and stops on any overlap. That
# guards the pictures; the gaps are proven by tools/build_x1_tower.py and tools/check_x1_tower_motion.py.
#
# The head is the published envelope and the low parts of the head proposal (CAD/20_gripper_b/R210_redesign/09_head_proposal/).
# Cartridges in a stack are drawn as plain rings with the real outline. Colors are Paul Tol's.

import math
import os
import shutil
import sys
import tempfile

import FreeCAD
import FreeCADGui
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)
for Name in ("x1_tower_views", "x1_tower_model", "x1_tower_interface", "cad_mesh"):
    sys.modules.pop(Name, None)
import cad_mesh as C
import x1_tower_interface as I
import x1_tower_model as M
import x1_tower_views as W

V = FreeCAD.Vector
X = I.X1
L = I.Lifts
OutDir = os.path.join(os.path.dirname(Here), "CAD", "19_x1_tower")
Stem = "19-00_X1_tower_v01"
Fps = 8
Pitch = M.Levels["StackPitch"]
Colors = dict(Frame="#BBBBBB", Comb="#4477AA", Tie="#77AADD", Mask="#AA3377", Moving="#EE6677", Fork="#228833",
              Deck="#CCBB44", Steel="#DDDDDD", Motor="#555555", Head="#66CCEE", Sleeve="#44AA99", Carriage="#EE8866",
              Fresh="#DDCC77", FreshDark="#B8A44C", Spent="#999933", SpentDark="#6F6F22")


def Rgb(name):
    h = Colors[name]
    return tuple(int(h[k:k + 2], 16) / 255.0 for k in (1, 3, 5))


def Ease(u):
    """A minimum jerk profile from 0 to 1."""
    u = max(0.0, min(1.0, u))
    return u * u * u * (10 - 15 * u + 6 * u * u)


def PlainCartridge():
    """A cartridge's outline, bottom at z 0: the body and the steel plate on it."""
    p = M._P
    body = M.CylZ(p["BodyOD"] / 2, 0, 0, 0, p["BodyTop"]).cut(M.CylZ(p["SleeveID"] / 2, 0, 0, -1, 9))
    plate = M.CylZ(p["PlateOD"] / 2, 0, 0, p["BodyTop"], Pitch).cut(M.CylZ(p["PlateID"] / 2, 0, 0, -1, 9))
    return body.fuse(plate).removeSplitter()


# ---------------------------------------------------------------- scene
class Scene:
    """Every part as a movable object. Pose() places them from a dict of joints."""

    def __init__(self, title):
        self.Doc = FreeCAD.newDocument(title)
        self.Objects, self.Shapes = {}, {}
        self.Gui = FreeCAD.GuiUp
        if self.Gui:
            self.Camera = W.Camera(FreeCADGui.getDocument(self.Doc.Name).activeView())
        else:                                               # headless: meshes to the off-screen renderer
            self.MeshDir = tempfile.mkdtemp(prefix="x1_mesh_")
            self.Parts, self.Visible = C.HeadlessParts(self.MeshDir, 0.2), {}
            self.Camera = C.Camera(self.Parts.Client, self.State)

    def State(self):
        """Every part: (seen, its placement as a matrix)."""
        return {n: (self.Visible[n], C.MatrixOf(o.Placement)) for n, o in self.Objects.items()}

    def Add(self, name, shape, color, see=0, lines=True):
        o = self.Doc.addObject("Part::Feature", name)
        o.Shape = shape
        if self.Gui:
            v = o.ViewObject
            v.ShapeColor, v.LineColor = Rgb(color), (0.2, 0.2, 0.2)
            v.LineWidth, v.PointSize, v.Transparency = 1.0, 1.0, see
            v.DisplayMode = "Flat Lines" if lines else "Shaded"
            v.Deviation = 0.2
        else:
            self.Parts.Add(name, shape, Colors[color], see, lines, "#333333", 1.0)
            self.Visible[name] = True
        self.Objects[name], self.Shapes[name] = o, shape
        return name

    def Copy(self, name, proto, x, y, z):
        """A part that shares the prototype's shape and color."""
        o = self.Doc.addObject("App::Link", name)
        o.LinkedObject = self.Objects[proto]
        if not self.Gui:
            self.Parts.Like(name, proto)
            self.Visible[name] = True
        self.Objects[name], self.Shapes[name] = o, self.Shapes[proto]
        self.Place(name, x, y, z)
        return name

    def Place(self, name, x=0.0, y=0.0, z=0.0):
        self.Objects[name].Placement = FreeCAD.Placement(V(x, y, z), FreeCAD.Rotation())

    def Show(self, name, seen=True):
        if self.Gui:
            self.Objects[name].ViewObject.Visibility = bool(seen)
        else:
            self.Visible[name] = bool(seen)

    def Shape(self, name):
        p = self.Objects[name].Placement.Base
        return M.At(self.Shapes[name], p.x, p.y, p.z)

    def Seen(self, name):
        return self.Objects[name].ViewObject.Visibility if self.Gui else self.Visible[name]

    def Close(self):
        FreeCAD.closeDocument(self.Doc.Name)
        if not self.Gui:
            self.Parts.Close()
            shutil.rmtree(self.MeshDir, ignore_errors=True)


def ColorOfDeck(name):
    if name.startswith(("Pinion", "Shaft", "CrossShaft", "RailBlock", "ScrewNut", "FarBushing", "Shoe")):
        return "Steel"
    return "Motor" if name.startswith(("ForkMotor", "Belt")) else "Deck"


class Tower(Scene):
    """The whole tower. Joints:
    Deck, Fork     the deck's datum and the fork's position
    HeadAt         the ring face's center (x, y, z)
    Mask           where the moving mask is: ("Slot",), ("Fork",) or ("Head",)
    Taken          where the moving cartridge is: ("Fresh",), ("Head",), ("Drop", z) or ("Spent",)
    FreshTop, SpentTop   height of each stack's top; FreshCount, SpentCount without the moving one
    CarF, CarS     height of each lift's follower; left out, it is under its stack
    SleeveF, SleeveS     where each magazine is, as a shift (x, y, z) from its legs"""

    def __init__(self, title, slot=("B", 16), maskLines=True):
        Scene.__init__(self, title)
        self.Slot = slot
        for n, s in M.Fixed.items():
            if n.startswith("Stack") or (n.startswith("Lift") and "Sleeve" in n):
                continue
            color = "Deck" if n in ("FarFoot", "FarTie") else "Frame" if n.startswith(("Base", "Gantry", "ElevatorPost")) else \
                "Motor" if "Motor" in n or n == "ElevatorPulley" else "Steel"
            self.Add(n, s, color)
        for rack in "BA":
            for side in ("Lobe", "Plain"):
                self.Add("Comb%s%s" % (rack, side), M.Comb(rack, side), "Comb")
        for n, s in M.RackTies().items():
            self.Add(n, s, "Tie")
        self.Add("MaskShape", M.Mask, "Mask", 0, maskLines)
        self.Show("MaskShape", False)
        self.Masks = {}
        for rack in "BA":
            for i in range(M.Motion.Counts[rack]):
                self.Masks[(rack, i)] = self.Copy("Mask%s%02d" % (rack, i + 1), "MaskShape", X["MaskX"], M.Motion.MaskY[rack],
                                                  M.Motion.SlotZ(rack, i))
        self.Show(self.Masks[slot], False)
        self.Add("MovingMask", M.Mask, "Moving")
        self.Deck = [self.Add("Deck" + n, s, ColorOfDeck(n)) for n, s in M.Deck.items()]
        self.Fork = [self.Add("Blade" + n, s, "Fork") for n, s in M.Blades.items()]
        self.Sleeves, self.Cars, self.Stacks = {}, {}, {}
        ring = PlainCartridge()
        for s, color in (("F", "Fresh"), ("S", "Spent")):
            self.Sleeves[s] = [self.Add(n, p, "Sleeve") for n, p in M.LiftParts.items()
                               if n.startswith("Lift" + s) and "Sleeve" in n]
            self.Cars[s] = [self.Add(n, p, "Carriage") for n, p in M.Carriages.items() if n.startswith("Carriage" + s)]
            for k, shade in enumerate((color, color + "Dark")):
                self.Add("Cartridge%s%d" % (s, k), ring, shade, 0, False)
                self.Show("Cartridge%s%d" % (s, k), False)
            self.Stacks[s] = [self.Copy("Stack%s%02d" % (s, k), "Cartridge%s%d" % (s, k % 2), 0, 0, 0)
                              for k in range(L["Count"])]
        self.Add("MovingFresh", ring, "Fresh")
        self.Add("MovingSpent", ring, "Spent")
        face, pad = 0.0, -I.RingOverPad
        self.Head = [self.Add("Head" + n, s, "Head") for n, s in M.HeadLow(at=(0, 0, 0)).items()]
        for n, r, b0, o0, b1, o1 in I.HeadTiers:
            if n not in ("FootR", "BallPairs"):
                base = dict(R=face, P=pad)
                self.Head.append(self.Add("Tier" + n, M.CylZ(r, 0, 0, base[b0] + o0, base[b1] + o1), "Head", 70))
        self.Doc.recompute()

    def Pose(self, j):
        for n in self.Deck:
            self.Place(n, 0, 0, j["Deck"])
        for n in self.Fork:
            self.Place(n, 0, j["Fork"], j["Deck"])
        rack, i = self.Slot
        hx, hy, hz = j["HeadAt"]
        for n in self.Head:
            self.Place(n, hx, hy, hz)
        mask = dict(Slot=(X["MaskX"], M.Motion.MaskY[rack], M.Motion.SlotZ(rack, i)),
                    Fork=(X["MaskX"], j["Fork"] + (X["SeatPitch"] if rack == "A" else 0.0), j["Deck"] + M.Motion.Seat()),
                    Head=(hx, hy, hz - M.Levels["RingFace"]))[j["Mask"]]
        self.Place("MovingMask", *mask)
        for s, top, count in (("F", j["FreshTop"], j["FreshCount"]), ("S", j["SpentTop"], j["SpentCount"])):
            x, y = L["Axis"][s]
            dx, dy, up = j["Sleeve" + s]
            for n in self.Sleeves[s]:
                self.Place(n, dx, dy, up)
            for n in self.Cars[s]:
                self.Place(n, 0, 0, j.get("Car" + s, top - count * Pitch))
            for k, n in enumerate(self.Stacks[s]):
                self.Show(n, k < count)
                if k < count:
                    self.Place(n, x + dx, y + dy, top - (count - k) * Pitch + up)
        where = j["Taken"]
        for n, key in (("MovingFresh", "Fresh"), ("MovingSpent", "Spent")):
            self.Show(n, where is not None and j["Color"] == key)
            if where == "Head":
                self.Place(n, hx, hy, hz - Pitch)
            elif where == "Fresh":
                self.Place(n, *L["Axis"]["F"], j["FreshTop"])
            elif where is not None:
                self.Place(n, *L["Axis"]["S"], where)

    def ShowHead(self, seen):
        for n in self.Head:
            self.Show(n, seen)


def Overlaps(scene, moving, held=()):
    """Pairs that share space: each moving object against every other one that is seen. held: pairs of name starts that
    touch or ride on each other."""
    out, others = [], [n for n in scene.Objects if scene.Seen(n)]
    boxes = {n: scene.Shape(n).BoundBox for n in others}
    for a in moving:
        if a not in boxes:
            continue
        for b in others:
            if b in moving or not boxes[a].intersect(boxes[b]):
                continue
            if any((a.startswith(p) and b.startswith(q)) or (a.startswith(q) and b.startswith(p)) for p, q in held):
                continue
            v = scene.Shape(a).common(scene.Shape(b)).Volume
            if v > 0.5:
                out.append("%s in %s %.1f mm3" % (a, b, v))
    return out


# ---------------------------------------------------------------- frames
def Project(p, back, center, height, size):
    """A point's pixel in a picture of the given size taken by Camera.Look()."""
    z = V(*back).normalize()
    x = V(0, 0, 1).cross(z).normalize()
    y = z.cross(x)
    d = V(*p) - V(*center)
    s = min(size) / float(height)
    return size[0] / 2.0 + d.dot(x) * s, size[1] / 2.0 - d.dot(y) * s


def Arrow(draw, a, b, color="#222222", width=4):
    draw.line([a, b], fill=color, width=width)
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    for s in (-1, 1):
        draw.line([b, (b[0] - 16 * math.cos(t + s * 0.5), b[1] - 16 * math.sin(t + s * 0.5))], fill=color, width=width)


def Caption(size, title, text, note=W.Note):
    """An empty frame with its title line, its step and the concept note."""
    im = Image.new("RGB", size, (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((12, 8), title, fill="#555555", font=W.Font(15))
    d.text((12, 28), text, fill="#222222", font=W.Font(21))
    f = W.Font(14)
    d.text((size[0] - 12 - d.textlength(note, font=f), 9), note, fill="#555555", font=f)
    return im


def Gif(frames, holds, path, colors=128):
    """Frames to one GIF with one palette. holds: extra hundredths of a second per frame index."""
    step, (w, h) = max(1, len(frames) // 24), frames[0].size
    strip = Image.new("RGB", (w, h * (len(frames[::step]) + 1)))
    for k, f in enumerate(frames[::step]):
        strip.paste(f, (0, k * h))
    for k, c in enumerate(Colors.values()):                 # small parts keep their color, too
        strip.paste(Image.new("RGB", (w // len(Colors) + 1, h), c), (k * w // len(Colors), strip.height - h))
    palette = strip.quantize(colors, method=Image.Quantize.MEDIANCUT)
    flat = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    times = [int(1000 / Fps) + 10 * holds.get(k, 0) for k in range(len(frames))]
    flat[0].save(path, save_all=True, append_images=flat[1:], duration=times, loop=0, optimize=True, disposal=1)
    print("%s: %d frames, %.2f MB" % (os.path.basename(path), len(frames), os.path.getsize(path) / 1e6))


class Film:
    """Frames of one movement after another, each joint eased from its last value to the next."""

    def __init__(self, joints):
        self.Now, self.Frames, self.Holds = dict(joints), [], {}

    def Set(self, **to):
        self.Now.update(to)

    def Move(self, text, seconds, hold=0.0, **to):
        start = dict(self.Now)
        n = max(1, int(round(seconds * Fps)))
        for k in range(1, n + 1):
            u = Ease(k / float(n))
            for key, end in to.items():
                a = start[key]
                self.Now[key] = tuple(p + (q - p) * u for p, q in zip(a, end)) if isinstance(end, tuple) else a + (end - a) * u
            self.Frames.append((text, dict(self.Now)))
        if hold:
            self.Holds[len(self.Frames) - 1] = int(hold * 100)


def Path(suffix):
    return os.path.join(OutDir, Stem + suffix)


# ---------------------------------------------------------------- shots
def RestPose(**change):
    """The tower at rest: the deck at its lowest, both lifts ready, the head high over the fresh stack."""
    fx, fy = L["Axis"]["F"]
    j = dict(Deck=M.Motion.Lowest, Fork=X["PassY"], HeadAt=(fx, fy, 396.7), Mask="Slot", Taken=None, Color="Fresh",
             FreshTop=L["FPickFace"], FreshCount=30, SpentTop=339.0, SpentCount=11, SleeveF=(0.0, 0.0, 0.0),
             SleeveS=(0.0, 0.0, 0.0))
    j.update(change)
    return j


def CycleFilm():
    """One cycle: fresh cartridge, mask, press (not shown), mask back, spent cartridge."""
    m, (rack, i) = M.Motion, ("B", 16)
    z, yRack, yPass = m.SlotZ(rack, i), X["CassetteY"], X["PassY"]
    f, s = L["Axis"]["F"], L["Axis"]["S"]
    high, pickF, dropS = 396.7, L["FPickFace"], L["SReleaseFace"]
    onMask = X["PresentZ"] + M.Levels["RingFace"]
    here = (X["MaskX"], yPass)
    film = Film(RestPose(FreshCount=29, Taken="Fresh"))
    film.Move("1. The head takes a fresh cartridge", 1.0, HeadAt=(*f, pickF))
    film.Set(Taken="Head")
    film.Move("1. The head takes a fresh cartridge", 0.9, HeadAt=(*f, high))
    film.Move("2. The fresh stack rises by one cartridge", 0.6, 0.3, FreshTop=pickF)
    return film, dict(z=z, yRack=yRack, yPass=yPass, s=s, high=high, dropS=dropS, onMask=onMask, here=here, pickF=pickF)


def Cycle(tmp):
    film, c = CycleFilm()
    m = M.Motion
    # the moving cartridge leaves the fresh stack, which then rises by one pitch under its beam
    n = len(film.Frames)
    for k, (text, j) in enumerate(film.Frames):
        if text.startswith("1."):
            j["FreshTop"] = c["pickF"] - Pitch
            j["Taken"] = "Head" if j["Taken"] == "Head" else "Fresh"
        else:
            u = Ease((k - n + 7) / 6.0)
            j["FreshTop"] = c["pickF"] - Pitch * (1 - u)
    film.Set(FreshTop=c["pickF"])
    over = (*c["here"], c["high"])
    film.Move("3. The deck goes to the mask's slot", 1.2, Deck=m.Insert(c["z"]), HeadAt=over)
    film.Move("4. The fork slides in under the mask", 1.1, Fork=c["yRack"])
    film.Move("5. The deck rises 4.3 mm: the mask lifts off its pins", 0.8, 0.3, Deck=m.Lifted(c["z"]))
    Swap(film, m.Insert(c["z"]), c["z"])
    film.Set(Mask="Fork")
    film.Move("6. The fork draws the mask out over the deck", 1.1, Fork=c["yPass"])
    film.Move("7. The deck carries it up to the head", 1.0, 0.2, Deck=m.Present)
    film.Move("8. The head takes the mask", 0.8, 0.3, HeadAt=(*c["here"], c["onMask"]))
    film.Set(Mask="Head")
    film.Move("8. The head takes the mask", 0.7, HeadAt=over)
    away = (205.0, c["yPass"], c["high"])
    film.Move("9. Press on the spin coater's chuck (not shown)", 0.8, 0.8, HeadAt=away)
    film.Set(Color="Spent")
    film.Move("10. The head brings the mask back", 0.8, HeadAt=over)
    film.Move("10. The head brings the mask back", 0.8, 0.2, HeadAt=(*c["here"], c["onMask"]))
    film.Set(Mask="Fork")
    film.Move("10. The head brings the mask back", 0.7, HeadAt=over)
    film.Move("11. The mask goes back to its slot", 1.0, Deck=m.Lifted(c["z"]))
    film.Move("11. The mask goes back to its slot", 1.0, Fork=c["yRack"])
    film.Move("11. The mask goes back to its slot", 0.7, 0.2, Deck=m.Insert(c["z"]))
    Swap(film, m.Insert(c["z"]), c["z"])
    film.Set(Mask="Slot")
    film.Move("11. The mask goes back to its slot", 0.9, Fork=c["yPass"], HeadAt=(*c["s"], c["high"]))
    film.Move("12. The head drops the spent cartridge on its stack", 0.9, 0.2, HeadAt=(*c["s"], c["dropS"]))
    film.Set(Taken=c["dropS"] - Pitch)
    film.Move("12. The head drops the spent cartridge on its stack", 0.2, 0.2, Taken=339.0)
    film.Move("12. The head drops the spent cartridge on its stack", 0.7, HeadAt=(*c["s"], c["high"]))
    film.Move("13. The spent stack steps down by one cartridge", 0.6, 0.8, SpentTop=339.0 - Pitch, Taken=339.0 - Pitch)
    scene = Tower("X1Cycle", maskLines=False)
    moving = scene.Deck + scene.Fork + ["MovingMask", "MovingFresh", "MovingSpent"] + scene.Head
    layout = (("From the left: racks, deck and fork", (-1.0, -0.75, 0.55), (350.0, 205.0, 235.0), 480.0, (8, 84, 440, 470), None),
              ("From the right: the cartridge stacks", (1.0, -0.75, 0.55), (385.0, 195.0, 235.0), 480.0, (452, 84, 440, 470),
               None))
    frames = Rendered(scene, film, (900, 560), layout, "X1 forklift tower: one cycle", tmp, moving)
    scene.Close()
    Gif(frames, film.Holds, Path("_cycle.gif"))


def Swap(film, low, z):
    """Within the deck's step, the mask changes between its pins and the fork where the blades' tops meet the tabs."""
    touch = z - M.Motion.Seat()
    for k in range(len(film.Frames) - 1, -1, -1):
        text, j = film.Frames[k]
        if not (low - 1e-6 <= j["Deck"] <= low + M.Design["Step"] + 1e-6) or abs(j["Fork"] - X["CassetteY"]) > 1e-6:
            break
        j["Mask"] = "Fork" if j["Deck"] >= touch else "Slot"


def Guard(text, overlaps):
    if overlaps:
        raise ValueError("%s: %s" % (text, "; ".join(overlaps[:6])))


Held = (("MovingMask", "Blade"), ("MovingMask", "Comb"), ("MovingMask", "Head"), ("MovingMask", "Tier"),
        ("MovingFresh", "Head"), ("MovingSpent", "Head"), ("MovingFresh", "Tier"), ("MovingSpent", "Tier"),
        ("Blade", "DeckPinion"), ("Deck", "FarRod"), ("Carriage", "LiftSw"))        # LiftSw: pressed home switches


def Rendered(scene, film, size, layout, title, tmp, moving, every=2, marks=None):
    """The film's frames. layout: rows of (name, back, center, height, box in the frame, what to show or None)."""
    frames = []
    for k, (text, j) in enumerate(film.Frames):
        scene.Pose(j)
        if k % every == 0:
            Guard(text, Overlaps(scene, [n for n in moving if scene.Seen(n)], Held))
        im = Caption(size, title, text)
        for side, (name, back, center, height, (x, y, w, h), only) in enumerate(layout):
            seen = None
            if only is not None:
                seen = {n: scene.Seen(n) for n in scene.Objects}
                for n in scene.Objects:
                    scene.Show(n, n.startswith(only))
            scene.Camera.Look(back, center, height)
            im.paste(Image.open(scene.Camera.Save(os.path.join(tmp, "p%d.png" % side), w, h)).convert("RGB"), (x, y))
            d = ImageDraw.Draw(im)
            if marks and only is None:
                marks(d, j, text, lambda p: tuple(a + b for a, b in zip((x, y), Project(p, back, center, height, (w, h)))))
            if name:
                d.text((x + 6, y - 20), name, fill="#555555", font=W.Font(15))
            if seen is not None:
                d.rectangle((x, y, x + w - 1, y + h - 1), outline="#BBBBBB")
                for n, v in seen.items():
                    scene.Show(n, v)
        frames.append(im)
    return frames


def Slab(shape, x, half=0.25, axis="X"):
    """A thin slice of a part across X or Y. It stays a true section while the part moves in the slice's plane only."""
    b = shape.BoundBox
    if axis == "Y":
        return shape.common(M.Box(b.XMin - 1, b.XMax + 1, x - half, x + half, b.ZMin - 1, b.ZMax + 1))
    return shape.common(M.Box(x - half, x + half, b.YMin - 1, b.YMax + 1, b.ZMin - 1, b.ZMax + 1))


# ---------------------------------------------------------------- closeup: the fork under a mask
def ForkCloseup(tmp):
    m, rack, i = M.Motion, "B", 16
    z, yRack, yPass = m.SlotZ(rack, i), X["CassetteY"], X["PassY"]
    scene = Tower("X1Fork", (rack, i))
    for n in list(scene.Objects):
        if n.startswith(("Base", "Gantry", "Comb", "Lift", "Carriage", "Stack", "Rack", "Cassette", "Far", "Elevator")):
            scene.Show(n, False)
    for key, n in scene.Masks.items():
        scene.Show(n, key[0] == rack and abs(key[1] - i) == 1)
    scene.ShowHead(False)
    for side in ("Lobe", "Plain"):
        comb = M.Comb(rack, side)
        b = comb.BoundBox
        scene.Add("CombNear" + side, comb.common(M.Box(b.XMin - 1, b.XMax + 1, b.YMin - 1, b.YMax + 1, z - 24.0, z + 20.0)),
                  "Comb")
    mirror = lambda x: X["BuildX"] + X["MaskX"] - x
    xFork = mirror(X["BuildX"] + M.NubX("Lobe"))
    xComb = mirror(X["BuildX"] + X["CombXLobe"] + X["CombT"] / 2)
    for tag, x in (("Fork", xFork), ("Pin", xComb)):
        scene.Add("Cut%sMask" % tag, Slab(M.Mask, x - X["MaskX"]), "Moving")
        for k in (i - 1, i + 1):
            scene.Add("Cut%sNext%d" % (tag, k), Slab(M.SlotMask(rack, k), x), "Mask")
    scene.Add("CutForkBlade", Slab(M.Blades["Lobe"], xFork), "Fork")
    scene.Add("CutPinComb", Slab(M.Comb(rack, "Lobe"), xComb), "Comb")
    for n in scene.Objects:
        if n.startswith("Cut"):
            scene.Show(n, False)
    pose = scene.Pose

    def Pose(j):
        pose(j)
        p = scene.Objects["MovingMask"].Placement.Base
        for tag in ("Fork", "Pin"):
            scene.Place("Cut%sMask" % tag, p.x, p.y, p.z)
        scene.Place("CutForkBlade", 0, j["Fork"], j["Deck"])
    scene.Pose = Pose
    film = Film(RestPose(Deck=m.Insert(z), FreshCount=0, SpentCount=0))
    film.Move("At rest: the mask lies on four pins of the rack", 0.2, 1.5)
    film.Move("The fork slides in, 1.45 mm under the tabs", 2.2, 0.8, Fork=yRack)
    film.Move("The deck rises 4.3 mm: the mask lifts 1.85 mm off its pins", 2.8, 1.5, Deck=m.Lifted(z))
    Swap(film, m.Insert(z), z)
    film.Set(Mask="Fork")
    film.Move("The fork draws the mask out over the deck", 2.2, 1.2, Fork=yPass)
    moving = scene.Deck + scene.Fork + ["MovingMask"]
    layout = (("Only the mask and its two neighbors are shown", (-1.0, -0.62, 0.42), (322.0, 128.0, z - 8.0), 148.0,
               (10, 84, 860, 330), None),
              ("Section along the blade: nubs in the tab's hole and slot", (-1.0, 0.0, 0.0), (xFork, yRack, z + 1.0), 24.0,
               (10, 440, 560, 170), ("CutFork",)),
              ("Section along the rack's tooth: one pin", (-1.0, 0.0, 0.0), (xComb, yRack - X["PinY"], z + 1.0), 11.0,
               (580, 440, 290, 170), ("CutPin",)))
    frames = Rendered(scene, film, (880, 620), layout, "X1 forklift tower: the fork takes a mask", tmp, moving)
    scene.Close()
    Gif(frames, film.Holds, Path("_closeup_fork.gif"))


# ---------------------------------------------------------------- closeup: the presentation
def PresentationCloseup(tmp):
    m, rack, i = M.Motion, "B", 16
    scene = Tower("X1Present", (rack, i))
    for n in scene.Objects:
        if n.startswith(("Base", "Lift", "Carriage", "Stack")):
            scene.Show(n, False)
    onMask, here = X["PresentZ"] + M.Levels["RingFace"], (X["MaskX"], X["PassY"])
    slices = [("CutHead" + n, s, 0.0, "Head") for n, s in M.HeadLow(at=(0, 0, 0)).items()]
    slices += [("CutMask", M.Mask, 0.0, "Moving"), ("CutCartridge", PlainCartridge(), 0.0, "Fresh")]
    slices += [("CutDeck" + n, s, here[1], ColorOfDeck(n)) for n, s in M.Deck.items()]
    slices += [("CutBlade" + n, s, here[1] - X["PassY"], "Fork") for n, s in M.Blades.items()]
    for n, s, y, color in slices:
        cut = Slab(s, y, axis="Y")
        if cut.Volume > 1e-6:
            scene.Add(n, cut, color)
    for n in scene.Objects:
        if n.startswith("Cut"):
            scene.Show(n, False)
    pose = scene.Pose

    def Pose(j):
        pose(j)
        p, (hx, hy, hz) = scene.Objects["MovingMask"].Placement.Base, j["HeadAt"]
        for n in scene.Objects:
            if n.startswith("CutHead"):
                scene.Place(n, hx, hy, hz)
            elif n.startswith(("CutDeck", "CutBlade")):
                scene.Place(n, 0, j["Fork"] if n.startswith("CutBlade") else 0, j["Deck"])
        scene.Place("CutMask", p.x, p.y, p.z)
        scene.Place("CutCartridge", hx, hy, hz - Pitch)
    scene.Pose, high = Pose, 22.0
    film = Film(RestPose(Deck=m.Present, Mask="Fork", Taken="Head", HeadAt=(*here, onMask + high), FreshCount=0, SpentCount=0))
    film.Move("The deck presents the mask; the head already holds a fresh cartridge", 0.2, 1.8)
    film.Move("The head comes down: its ball lobes meet the mask's ears", 2.2, 1.5, HeadAt=(*here, onMask))
    film.Set(Mask="Head")
    film.Move("The magnets in the lobes hold the mask: it leaves the fork", 2.2, 1.5, HeadAt=(*here, onMask + high))
    moving = scene.Head + ["MovingMask", "MovingFresh"]
    layout = (("", (-1.0, -0.95, 0.38), (330.0, 205.0, 362.0), 170.0, (10, 60, 860, 340), None),
              ("Section through the head's axis, seen from the front: blades green, cartridge yellow", (0.0, -1.0, 0.0),
               (here[0], here[1], onMask + 9.0), 46.0, (10, 428, 860, 230), ("Cut",)))
    frames = Rendered(scene, film, (880, 668), layout, "X1 forklift tower: the presentation", tmp, moving)
    scene.Close()
    Gif(frames, film.Holds, Path("_closeup_presentation.gif"))


# ---------------------------------------------------------------- swapping the cartridge magazines by hand
Rest = L["StackZ"]["F"][0]                                  # a stack in its sleeve rests on the seat ring at this height
Up, Out = I.MagazineLiftOut, -230.0                         # straight up, then toward the operator


def SwapFilm():
    full, home = L["Count"], L["FollowerHome"]
    fullTop = Rest + full * Pitch
    film = Film(RestPose(FreshCount=0, FreshTop=Rest, CarF=L["FPickFace"] - 4.0, SpentCount=full, SpentTop=fullTop,
                         CarS=Rest))
    step = lambda n, t: "%d. %s" % (n, t)
    t = step(1, "Deck at its lowest, followers home, head away, motor power off")
    film.Move(t, 1.2, 1.4, CarF=home, CarS=home)
    for s, color, first, n in (("F", "fresh", "empty", 2), ("S", "spent", "full", 4)):
        key, then = "Sleeve" + s, "full" if first == "empty" else "empty"
        count = "FreshCount" if s == "F" else "SpentCount"
        top = "FreshTop" if s == "F" else "SpentTop"
        film.Move(step(n, "Lift the %s %s magazine straight up, %.0f mm" % (first, color, Up)), 1.8, 0.3, **{key: (0, 0, Up)})
        film.Move(step(n, "Take it out over the front top member"), 1.0, 0.5, **{key: (0.0, Out, Up)})
        film.Set(**{count: full if then == "full" else 0, top: fullTop if then == "full" else Rest})
        t = step(n + 1, "Bring the empty one in and lower it onto its three legs" if s == "S" else
                 "Full one in, its ring open toward its post, onto its three legs")
        film.Move(t, 1.0, 0.1, **{key: (0.0, 0.0, Up)})
        film.Move(t, 1.8, 0.5, **{key: (0.0, 0.0, 0.0)})
    t = step(6, "Motor power on, home everything: the followers come up")
    film.Move(t, 0.4, CarF=Rest, CarS=home + 40.0)
    film.Move(t, 1.2, 1.6, CarF=L["FPickFace"] - full * Pitch, FreshTop=L["FPickFace"], CarS=339.0)
    return film


def FrontTop():
    x0, x1, y0, y1 = I.Members["FrontMiddle"][:4]
    return M.Box(max(x0, I.MemberDrawX[0]), min(x1, I.MemberDrawX[1]), y0, y1, *I.FrontTopMember)


# where fingers have room at a seated sleeve's top: F only at its right, S at two opposite sides
Grips = dict(F=((509.0, 100.0),), S=((398.5, 235.8), (510.0, 205.0)))


def GripMarks(d, j, text, P):
    """Arrows beside a magazine that a hand moves, and where the hand holds it."""
    for s, word in (("F", "fresh"), ("S", "spent")):
        if word + " magazine" in text or ("onto its three legs" in text and text[0] == ("3" if s == "F" else "5")) or (
                "out over" in text and text[0] == ("2" if s == "F" else "4")):
            (x, y), (dx, dy, dz) = L["Axis"][s], j["Sleeve" + s]
            high = 337.0 + dz
            if "onto" in text:
                a, b = (0, 70.0), (0, 25.0)
            elif "out over" in text:
                a, b = (0, 45.0), (-60.0, 45.0)
            else:
                a, b = (0, 25.0), (0, 70.0)
            Arrow(d, P((x + dx, y + dy + a[0], high + a[1])), P((x + dx, y + dy + b[0], high + b[1])), "#222222", 5)
            for gx, gy in Grips[s]:
                u, v = P((gx + dx, gy + dy, high - 12.0)), P((gx + dx, gy + dy, high + 4.0))
                d.line([u, v], fill="#CC3311", width=7)
            size = 20 if d.im.size[0] > 800 else 17
            label = "hold it here"
            d.text((u[0] + 16, u[1] - 20), label, fill="#CC3311", font=W.Font(size), stroke_width=3, stroke_fill="#FFFFFF")


SwapBack, SwapCenter = (1.0, -0.62, 0.42), (395.0, 130.0, 345.0)


def SwapScene(title):
    scene = Tower(title)
    scene.Add("GantryFrontTop", FrontTop(), "Frame")
    scene.ShowHead(False)
    scene.Show("MovingMask", False)
    scene.Show(scene.Masks[scene.Slot], True)
    return scene


def MagazineSwap(tmp):
    scene, film = SwapScene("X1Swap"), SwapFilm()
    moving = [n for s in "FS" for n in scene.Sleeves[s] + scene.Cars[s] + scene.Stacks[s]]
    layout = (("", SwapBack, SwapCenter, 700.0, (10, 60, 700, 640), None),)
    title = "X1 forklift tower: swapping the cartridge magazines by hand"
    frames = Rendered(scene, film, (720, 705), layout, title, tmp, moving, 1, GripMarks)
    Gif(frames, film.Holds, Path("_magazine_swap.gif"))
    tiles, picked = [], []
    for k, (text, j) in enumerate(film.Frames):
        later = film.Frames[k + 1][0] if k + 1 < len(film.Frames) else ""
        if text != later:
            picked.append(k)
    for k in picked:
        text, j = film.Frames[k]
        if "onto its three legs" in text:
            k -= int(1.2 * Fps)                             # halfway down tells more than seated
            text, j = film.Frames[k]
        scene.Pose(j)
        scene.Camera.Look(SwapBack, SwapCenter, 700.0)
        path = scene.Camera.Save(os.path.join(tmp, "s%d.png" % k), 900, 900)
        im = Image.open(path).convert("RGB")
        GripMarks(ImageDraw.Draw(im), j, text, lambda p: Project(p, SwapBack, SwapCenter, 700.0, (900, 900)))
        im.save(path)
        tiles.append((path, text))
    scene.Close()
    Sheet("Swapping the cartridge magazines by hand: fresh (yellow) first, then spent (olive)", tiles, 3, (620, 600),
          Path("_magazine_swap.png"))


def Sheet(title, tiles, columns, size, path):
    """Numbered pictures in reading order, not trimmed, so every one has the same scale."""
    (w, h), rows = size, (len(tiles) + columns - 1) // columns
    sheet = Image.new("RGB", (w * columns, 62 + h * rows), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    d.text((14, 14), title, fill="#222222", font=W.Font(28))
    d.text((w * columns - 14 - d.textlength(W.Note, font=W.Font(20)), 20), W.Note, fill="#555555", font=W.Font(20))
    for k, (picture, text) in enumerate(tiles):
        x, y = (k % columns) * w, 62 + (k // columns) * h
        im = Image.open(picture).convert("RGB")
        im.thumbnail((w - 8, h - 46))
        sheet.paste(im, (x + (w - im.width) // 2, y + 42))
        d.rectangle((x, y, x + w - 1, y + h - 1), outline="#BBBBBB")
        size = 20
        while d.textlength(text, font=W.Font(size)) > w - 20:
            size -= 1
        d.text((x + 10, y + 10), text, fill="#222222", font=W.Font(size))
    sheet.save(path, optimize=True)
    print("%s: %.2f MB" % (os.path.basename(path), os.path.getsize(path) / 1e6))


# ---------------------------------------------------------------- mask cassette B, out by hand
def CassetteSwap(tmp):
    scene = SwapScene("X1Cassette")
    parts = [n for n in scene.Objects if n.startswith(("CombB", "CassetteTie", "MaskB"))]
    home = {n: scene.Objects[n].Placement.Base for n in parts}
    scene.Pose(RestPose(CarF=L["FollowerHome"], CarS=L["FollowerHome"], FreshCount=0, SpentCount=0))
    back, center, height = (-1.0, -0.75, 0.42), (360.0, 120.0, 355.0), 800.0
    up, out = I.CassetteLiftOut, -300.0
    steps = (("1. Deck at its lowest, fork home, head away from the tower", (0, 0)),
             ("2. Lift the cassette straight up off the base", (0, up / 2)),
             ("3. At %.0f mm its foot clears the front top member" % up, (0, up)),
             ("4. Take it out to the front. Back in: the same way", (out, up)))
    tiles, last = [], (0, 0)
    for k, (text, at) in enumerate(steps):
        for u in range(1, 13):
            y, z = (a + (b - a) * u / 12.0 for a, b in zip(last, at))
            for n in parts:
                scene.Place(n, home[n].x, home[n].y + y, home[n].z + z)
            Guard(text, Overlaps(scene, parts))
        last = at
        scene.Camera.Look(back, center, height)
        path = scene.Camera.Save(os.path.join(tmp, "c%d.png" % k), 900, 900)
        if k in (1, 2, 3):
            im = Image.open(path).convert("RGB")
            P = lambda p: Project(p, back, center, height, (900, 900))
            top = (X["MaskX"], X["CassetteY"] + at[0], 350.0 + at[1])
            a, b = ((0, 12, 0), (0, 12, 55)) if k < 3 else ((0, 0, 25), (0, -80, 25))
            Arrow(ImageDraw.Draw(im), P([p + q for p, q in zip(top, a)]), P([p + q for p, q in zip(top, b)]), "#222222", 6)
            im.save(path)
        tiles.append((path, text))
    scene.Close()
    Sheet("Mask cassette B (22 masks, purple, in its blue racks) lifts out by hand", tiles, 4, (560, 560),
          Path("_cassette_swap.png"))


# ---------------------------------------------------------------- closeup pictures
def Closeups(tmp):
    rack, i = "B", 16
    size, tiles = (1300, 1000), []
    scene = Tower("X1Closeups", (rack, i))

    def Take(name, text, j, back, center, height, hide=(), keep=None, masks=None, head=True):
        """One picture; keep: a box, the parts are really cut at its faces."""
        for n in scene.Objects:
            scene.Show(n, not n.startswith(("MaskShape", "Cartridge") + tuple(hide)))
        for key, n in scene.Masks.items():
            scene.Show(n, key != scene.Slot and (masks is None or key in masks))
        scene.ShowHead(head)
        scene.Pose(j)
        made = []
        if keep is not None:
            seen = [n for n in scene.Objects if scene.Seen(n)]
            for n in seen:
                part = scene.Shape(n)
                if keep.BoundBox.isInside(part.BoundBox):
                    continue
                scene.Show(n, False)
                part = part.common(keep)
                if part.isNull() or part.Volume < 1e-6:
                    continue
                o = scene.Objects[n]
                v = (o.LinkedObject if o.TypeId == "App::Link" else o).ViewObject
                c = scene.Doc.addObject("Part::Feature", "Keep" + n)
                c.Shape = part
                c.ViewObject.ShapeColor, c.ViewObject.Transparency, c.ViewObject.LineWidth = v.ShapeColor, v.Transparency, 1.0
                c.ViewObject.PointSize = 1.0
                made.append(c.Name)
            scene.Doc.recompute()
        scene.Camera.Look(back, center, height)
        path = scene.Camera.Save(os.path.join(tmp, name + ".png"), *size)
        for n in made:
            scene.Doc.removeObject(n)
        tiles.append((path, text))

    lifts = ("Lift", "Carriage", "Stack")
    Take("deck", "Fork (green) and deck with a mask on the way up; racks and lifts hidden",
         RestPose(Deck=230.0, Mask="Fork", FreshCount=0, SpentCount=0), (-1.0, -0.8, 0.6), (330.0, 208.0, 222.0), 235.0,
         ("Comb", "Rack", "Cassette", "Base", "Gantry", "FarTie") + lifts, None, (), False)
    Take("below", "Masks in cassette B's comb racks from below; each lies on four pins",
         RestPose(FreshCount=0, SpentCount=0), (-0.75, -0.6, -0.62), (330.78, 76.0, M.Motion.SlotZ(rack, 0) + 6.0), 170.0,
         ("CombA", "RackTie", "RackBack", "Cassette", "Base", "Gantry", "Far", "Elevator", "Deck", "Blade") + lifts, None,
         [(rack, k) for k in range(5)], False)
    fx, fy = L["Axis"]["F"]
    sx, sy = L["Axis"]["S"]
    big = 900.0
    Take("fresh", "Fresh lift, cut through the stack: the head's ring meets the top cartridge",
         RestPose(HeadAt=(fx, fy, L["FPickFace"]), FreshCount=L["Count"], SpentCount=11),
         (0.25, -1.0, 0.32), (fx + 4.0, fy, 285.0), 300.0, ("Gantry", "Mask", "MovingMask", "Deck", "Blade", "Far", "Comb", "Rack", "Cassette"),
         M.Box(-big, big, fy, big, -10.0, big), ())
    drop = L["SReleaseFace"] - Pitch
    Take("spent", "Spent lift, cut: the head lets go %.1f mm above the stack" % (drop - 339.0),
         RestPose(HeadAt=(sx, sy, L["SReleaseFace"]), SpentCount=24, Taken=drop, Color="Spent"),
         (0.25, -1.0, 0.32), (sx + 4.0, sy, 285.0), 300.0, ("Gantry", "Mask", "MovingMask", "Deck", "Blade", "Far", "Comb", "Rack", "Cassette"),
         M.Box(-big, big, sy, big, -10.0, big), ())
    scene.Close()
    Sheet("Closeups. Fresh cartridges yellow, spent olive, sleeves teal, the lifts' carriages orange", tiles, 2, (900, 740),
          Path("_closeups.png"))


Shots = dict(cycle=Cycle, fork=ForkCloseup, presentation=PresentationCloseup, swap=MagazineSwap, cassette=CassetteSwap,
             closeups=Closeups)
GuiOnly = ("closeups",)                                     # cuts parts through their view objects


def Main():
    if not FreeCAD.GuiUp:
        C.LowPriority()
    wanted = [n for n in os.environ.get("X1_SHOTS", "").split(",") if n] or list(Shots)
    if not FreeCAD.GuiUp:
        for n in [n for n in wanted if n in GuiOnly]:
            print("%s: drawn only in the FreeCAD GUI, skipped" % n)
        wanted = [n for n in wanted if n not in GuiOnly]
    with tempfile.TemporaryDirectory(prefix="x1_tower_") as tmp:
        for n in wanted:
            Shots[n](tmp)


Main()
