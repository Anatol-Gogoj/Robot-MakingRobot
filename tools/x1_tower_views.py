# Pictures of the X1 forklift storage tower's concept (issue 534), drawn in the FreeCAD GUI. tools/build_x1_tower.py
# calls Render() at the end of a GUI run; a console run skips the pictures. Colors are Paul Tol's.

import os

import FreeCAD
import FreeCADGui
from PIL import Image, ImageChops, ImageDraw, ImageFont
from pivy import coin

import x1_tower_interface as I
import x1_tower_model as M

V = FreeCAD.Vector
X = I.X1
Note = "Concept, not built or ordered"


class Camera:
    """One FreeCAD view with a fixed orthographic camera and cutting planes."""

    def __init__(self, view):
        self.View, self.Planes = view, []

    def Look(self, back, center, height):
        """Look along -back at the center; height is the picture's height in mm."""
        z = V(*back).normalize()
        x = V(0, 0, 1).cross(z).normalize()
        y = z.cross(x)
        q = FreeCAD.Rotation(FreeCAD.Matrix(x.x, y.x, z.x, 0, x.y, y.y, z.y, 0, x.z, y.z, z.z, 0, 0, 0, 0, 1)).Q
        self.View.setCameraType("Orthographic")
        c = self.View.getCameraNode()
        c.orientation.setValue(coin.SbRotation(*q))
        c.position.setValue(coin.SbVec3f(*center) + coin.SbVec3f(z.x, z.y, z.z) * 3000.0)
        c.focalDistance.setValue(3000.0)
        c.height.setValue(height)
        c.nearDistance.setValue(10.0)
        c.farDistance.setValue(6000.0)

    def Cut(self, *planes):
        """Hide everything behind each plane: (normal toward what stays, a point on it)."""
        scene = self.View.getSceneGraph()
        for p in self.Planes:
            scene.removeChild(p)
        self.Planes = []
        for normal, point in planes:
            node = coin.SoClipPlane()
            node.plane.setValue(coin.SbPlane(coin.SbVec3f(*normal), coin.SbVec3f(*point)))
            scene.insertChild(node, 0)
            self.Planes.append(node)

    def Save(self, path, width, height):
        FreeCADGui.updateGui()
        self.View.saveImage(path, width, height, "White")
        return path


def Font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def Trimmed(path):
    im = Image.open(path).convert("RGB")
    box = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
    return im.crop(box) if box else im


def Board(title, tiles, columns, size, path):
    """Pictures with their captions on one sheet."""
    w, h = size
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new("RGB", (w * columns, 70 + h * rows), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    draw.text((16, 16), title, fill=(0, 0, 0), font=Font(30))
    tag = Font(22)
    draw.text((w * columns - 16 - draw.textlength(Note, font=tag), 22), Note, fill=(90, 90, 90), font=tag)
    for k, (picture, caption) in enumerate(tiles):
        x, y = (k % columns) * w, 70 + (k // columns) * h
        im = Trimmed(picture)
        im.thumbnail((w - 30, h - 70))
        sheet.paste(im, (x + (w - im.width) // 2, y + 55 + (h - 65 - im.height) // 2))
        draw.text((x + 14, y + 12), caption, fill=(0, 0, 0), font=tag)
        draw.rectangle((x, y, x + w - 1, y + h - 1), outline=(190, 190, 190))
    sheet.quantize(128).save(path, optimize=True)


def Storyboards(model, camera, states, OutPath, TmpPath):
    """Two pictures per step: the tower cut open, and a section along the left blade seen from the left."""
    xFork = X["BuildX"] + X["MaskX"] - (X["BuildX"] + M.NubX("Lobe"))
    for rack, name in (("B", "cassette B (front)"), ("A", "rack A (rear)")):
        tiles = []
        for k, s in enumerate([s for s in states if s["Key"][0] == rack]):
            model.Set(s)
            camera.Cut(((-1, 0, 0), (X["MaskX"] + 30.0, 0, 0)))
            camera.Look((1.0, -1.2, 0.8), (330.0, 210.0, 240.0), 560.0)
            tiles.append((camera.Save(TmpPath("open_" + s["Key"]), 1400, 1200), "%d. %s" % (k + 1, s["Title"])))
            camera.Cut(((1, 0, 0), (xFork - 0.3, 0, 0)), ((-1, 0, 0), (X["MaskX"] - 20.0, 0, 0)))
            camera.Look((-1.0, 0.0, 0.0), (300.0, 218.0, 235.0), 480.0)
            tiles.append((camera.Save(TmpPath("side_" + s["Key"]), 1400, 1200), "%d. From the left: front at the right" % (k + 1)))
        Board("Pick from %s. Pink: the mask being picked; green: the fork" % name, tiles, 4, (640, 600),
              OutPath("_storyboard_%s.png" % rack))


def Hide(doc):
    for o in doc.Objects:
        if hasattr(o, "ViewObject") and o.ViewObject is not None:
            o.ViewObject.Visibility = False


def Sections(model, camera, OutPath, TmpPath):
    """True sections: thin slices of the solids at one slot of cassette B."""
    doc, m, i = model.Doc, M.Motion, M.Motion.Counts["B"] - 5
    yRack, z = X["CassetteY"], m.SlotZ("B", i)
    mirror = lambda x: X["BuildX"] + X["MaskX"] - x
    xFork = mirror(X["BuildX"] + M.NubX("Lobe"))
    xComb = mirror(X["BuildX"] + X["CombXLobe"] + X["CombT"] / 2)
    teeth = [(t, "Comb") for t in M.CombTeeth("B", [i - 1, i, i + 1])]
    group = []

    def Slice(parts, box, back, center, height, name, width=1500, tall=900):
        Hide(doc)
        for o in group:
            doc.removeObject(o.Name)
        del group[:]
        for shape, color in parts:
            cut = shape.common(box)
            if not cut.isNull() and cut.Volume > 1e-6:
                group.append(model.Feature("Section", cut, color))
        doc.recompute()
        camera.Cut()
        camera.Look(back, center, height)
        return camera.Save(TmpPath(name), width, tall)

    def Parts(deck, lift, fork=True):
        masks = [(M.SlotMask("B", i - 1), "Mask"), (M.MaskAt(yRack, z + lift), "Moving"), (M.SlotMask("B", i + 1), "Mask")]
        return masks + teeth + ([(b, "Fork") for b in M.BladesAt(yRack, deck)] if fork else [])

    z0, z1 = z - 15.0, z + 15.0
    yHole, yPin = yRack + X["HoleY"], yRack - X["PinY"]
    across = M.Box(200, 450, yHole - 0.2, yHole + 0.2, z0, z1)
    along = M.Box(xFork - 0.2, xFork + 0.2, 0, 460, z0, z1)
    pin = M.Box(xComb - 0.2, xComb + 0.2, 0, 460, z0, z1)
    d = M.Design
    tiles = [
        (Slice(Parts(m.Insert(z), 0.0), across, (0, -1, 0), (xFork + 1.5, yHole, z + 0.5), 16.0, "before"),
         "Fork in: the nub is %.2f under the tab" % d["Gap"]),
        (Slice(Parts(m.Lifted(z), d["Lift"]), across, (0, -1, 0), (xFork + 1.5, yHole, z + 0.5), 16.0, "lifted"),
         "Lifted: the tab lies on the blade, the nub in its hole"),
        (Slice(Parts(m.Lifted(z), d["Lift"]), along, (-1, 0, 0), (xFork, yRack, z + 1.0), 34.0, "along"),
         "Lifted, along the blade: one nub in the hole, one in the slot"),
        (Slice(Parts(0.0, 0.0, False), pin, (-1, 0, 0), (xComb, yPin, z + 2.0), 12.0, "pin"),
         "At rest: a rack pin in its notch")]
    Board("Fork and rack in section. Pink: the mask being picked; purple: its neighbors; green: fork; blue: rack", tiles, 2,
          (1000, 560), OutPath("_details.png"))
    for o in group:
        doc.removeObject(o.Name)


def MaskViews(model, camera, OutPath, TmpPath):
    Hide(model.Doc)
    model.Proto.ViewObject.Visibility = True
    camera.Cut()
    tiles = []
    for name, up, caption in (("above", 0.9, "From above: tab tops flush with the frame, lower under the head's legs"),
                              ("below", -0.9, "From below: the tabs stand on the print bed")):
        camera.Look((0.6, -0.9, up), (0, 0, 2), 170.0)
        tiles.append((camera.Save(TmpPath("mask_" + name), 1400, 1100), caption))
    Board("The mask with its four tabs, one hole, one slot and four notches", tiles, 2, (900, 720), OutPath("_mask.png"))


def DeckView(model, camera, state, OutPath, TmpPath):
    Hide(model.Doc)
    shown = [model.Deck, model.Fork, model.Carried] + list(model.Deck.Group) + list(model.Fork.Group)
    shown += [o for o in model.Doc.Objects if o.Name.startswith(("Base", "Gantry", "Elevator", "FarRod", "FarFoot", "FarTie"))]
    model.Set(state)
    for o in shown:
        o.ViewObject.Visibility = True
    for o in model.Masks.values():
        o.ViewObject.Visibility = False
    camera.Cut()
    camera.Look((-1.0, -0.9, 0.55), (320.0, 150.0, 190.0), 430.0)
    tile = (camera.Save(TmpPath("deck"), 1500, 1300), "Racks, masks and cartridge lifts hidden")
    Board("The deck at the presentation, with the guide rod at its far side", [tile], 1, (1300, 1080), OutPath("_deck.png"))


def Render(model, states, outDir, stem, tmpDir):
    OutPath = lambda suffix: os.path.join(outDir, stem + suffix)
    TmpPath = lambda name: os.path.join(tmpDir, name + ".png")
    camera = Camera(FreeCADGui.getDocument(model.Doc.Name).activeView())
    everything = {o.Name: o.ViewObject.Visibility for o in model.Doc.Objects if o.ViewObject is not None}
    Storyboards(model, camera, states, OutPath, TmpPath)
    Sections(model, camera, OutPath, TmpPath)
    MaskViews(model, camera, OutPath, TmpPath)
    DeckView(model, camera, next(s for s in states if s["Key"] == "B5"), OutPath, TmpPath)
    camera.Cut()
    for name, seen in everything.items():
        o = model.Doc.getObject(name)
        if o is not None:
            o.ViewObject.Visibility = seen
