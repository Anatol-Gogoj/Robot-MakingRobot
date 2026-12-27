"""Draw the operator panel assembly drawing (issue #437): the front plate, the printed cradle and bracket, the
display, the 2020 ring and spines, the controls and the VESA 100 plate the panel is mounted by, step by step,
in the style of sheet 7 (tools/draw_box_assembly.py, #408). The panel hangs on a locking tilt bracket bolted to
the RMR frame (owner, 2026-12-07). Page 7 draws the sliding mount that holds it (#438) from the numbers of
tools/build_panel_mount.py, imported without FreeCAD.

Every number comes from the operator panel layout in tools/draw_wiring.py (the Op* constants and functions:
OpDisplay, OpHousing, OpWindow, OpPlate, OpControls, OpFrameCuts(), OpFrameEnds(), OpFans, OpCradleLap,
OpPrintBed and the rest; imported, never changed) and from tools/build_operator_panel.py, the model in
CAD/13_control_box (imported without FreeCAD: its Frame(), Control(), LegProfile() and the cradle and leg
screw lists are plain geometry once Part.makeBox and Part.makeCylinder are swapped for functions that return
a box's corners). Nothing here retypes a dimension. The display, cradle and bracket are drawn as boxes
built from the same constants the model uses; the bracket's true side profile (LegProfile) is drawn in
section A-A. The scene, balloon, table and PDF helpers are tools/draw_box_assembly.py's, so its own checks
run on import and a failure there stops this generator too.

Writes seven US Letter landscape pages to docs/wiring (operator_panel_assembly_1_letter.svg to
operator_panel_assembly_7_letter.svg) and, with --pdf, prints them through headless Edge into
operator_panel_assembly_letter.pdf and reads the PDF's text back with PyMuPDF (CheckPdf).

    python tools/draw_operator_panel_assembly.py --pdf

Coordinates are the model's: X to the right and Z up as the operator sees the panel, Y into the machine,
the display's front face at Y = 0 and the plate in front of it (Y < 0).
"""

import math
import os
import re
import sys
import textwrap
import types

Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)
import draw_wiring as W  # noqa: E402
import draw_box_assembly as A  # noqa: E402
import build_panel_mount as M  # noqa: E402


def LoadPanelModel():
    """tools/build_operator_panel.py with FreeCAD and Part stubbed out for the import. Part.makeBox and
    Part.makeCylinder (always along +Y there) return the solid's bounding box (x0, y0, z0, x1, y1, z1),
    which is the solid itself for a box; nothing else of Part is called by the functions used here."""
    saved = {n: sys.modules.get(n) for n in ("FreeCAD", "Part", "build_operator_panel")}
    fc = types.ModuleType("FreeCAD")
    fc.Vector = lambda *a: tuple(float(v) for v in a)
    fc.GuiUp = False
    part = types.ModuleType("Part")

    def MakeBox(w, d, h, base=(0.0, 0.0, 0.0)):
        x, y, z = base
        return (x, y, z, x + w, y + d, z + h)

    def MakeCylinder(r, h, base=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0)):
        if tuple(axis) != (0.0, 1.0, 0.0):
            raise ValueError("a cylinder not along +Y: %r" % (axis,))
        x, y, z = base
        return (x - r, y, z - r, x + r, y + h, z + r)

    part.makeBox, part.makeCylinder = MakeBox, MakeCylinder
    sys.modules["FreeCAD"], sys.modules["Part"] = fc, part
    sys.modules.pop("build_operator_panel", None)
    try:
        import build_operator_panel as O
    finally:
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m
    return O


O = LoadPanelModel()

PaperW, PaperH = A.PaperW, A.PaperH
Margin = A.Margin
Pages = 7
SheetNo = 8                        # sheet 7 is the control box assembly
Drawn = "2026-12-07"
Changed = ("#437 and #438", "2026-12-27")      # the pages that the sliding mount changed
TextS, SmallS, TitleS = A.TextS, A.SmallS, A.TitleS
NewFill, OldFill = A.NewFill, A.OldFill
AcrylicOpacity = A.AcrylicOpacity
Mm, MmIn, Fmt = W.Mm, A.MmIn, W.Fmt

# ---------------------------------------------------------------- the layout, read once

BW, BH, BR = W.OpDisplay
HW, HH, HR, HT = W.OpHousing
WW, WH = W.OpWindow
PW, PH, PR = W.OpPlate
T = W.OpPlateT
P20 = W.OpProfile
(IW, IH, IR), (OW, OH, OR), (RingX, RingZ) = W.OpRing()
Wall, Depth = W.OpCradleWall, W.OpCradleDepth
BrSide, BrT, BrArm = W.OpBracket
BrY0 = O.BrY0
LapX0, LapX1, LapE = W.OpCradleLap
CradleScrews, LegScrews, FrameScrews = W.OpCradleScrews(), W.OpLegScrews(), W.OpFrameScrews()
FrameCuts = W.OpFrameCuts()
FrameEnds = W.OpFrameEnds()
Use = W.OpBomUse()
RailZ = PH / 2 - P20 / 2           # the ring rails' centre lines, as build_operator_panel.Frame() places them


def BezelRule():
    """The least bezel overlap build_operator_panel.Checks() accepts, read from its source (it is a literal
    there, not a named constant)."""
    src = open(os.path.join(Here, "build_operator_panel.py"), encoding="utf-8").read()
    m = re.search(r"if min\(over\) < ([0-9.]+):", src)
    if not m:
        raise ValueError("build_operator_panel.Checks() no longer states its bezel overlap rule as 'min(over) < n'")
    return float(m.group(1))


def ControlName(name):
    """'power knob', 'E-stop', ...: the control's name in sheet 2D's wiring list (OpWiring)."""
    for row in W.OpWiring:
        if row[0].startswith(name + " "):
            return row[0][len(name) + 1:]
    raise KeyError("no %s in OpWiring" % name)


def Diagonal():
    """The lit area's diagonal in inches, the display's size class."""
    return "%.1f in" % (math.hypot(*W.OpLit) / 25.4)


def KitPerBracket():
    """(screws, sliding T-nuts) that come with each cast corner bracket, from the kit's BoM line."""
    for r in W.BomRows():
        if r[3].startswith("Corner bracket kit"):
            m = re.search(r"(\d+) cast corner brackets.*?(\d+) M5 sliding T-nuts, (\d+) M5 socket", r[5])
            if m:
                n, nuts, screws = (int(g) for g in m.groups())
                return screws // n, nuts // n
    raise ValueError("no corner bracket kit line in BomRows() that names its screws and T-nuts")


# ---------------------------------------------------------------- the parts, as boxes in the model's frame

def CradleBoxes(side):
    """One cradle half as boxes, split as build_operator_panel.CradleHalves() splits the ring: the left half
    keeps the back layer of each lap (Y from Depth/2), the right half the front layer, each tongue LapE short
    of the other half's shoulder."""
    half = Depth / 2
    zt, zb = (IH / 2, OH / 2), (-OH / 2, -IH / 2)
    out = []
    for z0, z1 in (zt, zb):
        if side == "left":
            out.append((-OW / 2, 0.0, z0, LapX0, Depth, z1))
            out.append((LapX0, half, z0, LapX1 - LapE, Depth, z1))
        else:
            out.append((LapX1, 0.0, z0, OW / 2, Depth, z1))
            out.append((LapX0 + LapE, 0.0, z0, LapX1, half, z1))
    sx = -1 if side == "left" else 1
    x0, x1 = sorted((sx * IW / 2, sx * OW / 2))
    out.append((x0, 0.0, -IH / 2, x1, Depth, IH / 2))
    return out


def DisplayBoxes():
    """The display's body to the depth of its rounded edge, and the rear housing from there to its back face.
    The model's back rises from the edge to OpDisplayBack beside the housing; drawn here as part of the
    housing box."""
    return [(-BW / 2, 0.0, -BH / 2, BW / 2, W.OpDisplayEdge, BH / 2),
            (-HW / 2, W.OpDisplayEdge, -HH / 2, HW / 2, HT, HH / 2)]


def LegGeom():
    """(za, zi, zo): where a strut leaves the arm, and the ring's inner and outer edges under its foot, from
    build_operator_panel.LegProfile()."""
    pts, a, b = O.LegProfile(Depth)
    return a[0], b[0], pts[4][0]


def BracketBoxes():
    """The bracket as blocks: the pad plate, and for each leg its arm, its strut (as a block from the arm
    down to the display's back) and its foot on the ring. Section A-A draws the true profile."""
    za, zi, zo = LegGeom()
    a = BrArm / 2
    out = [(-BrSide / 2, BrY0, -BrSide / 2, BrSide / 2, BrY0 + BrT, BrSide / 2)]
    for sz in (1, -1):
        def Z(z0, z1):
            return (z0, z1) if sz > 0 else (-z1, -z0)
        out.append((-a, BrY0, Z(BrSide / 2, za)[0], a, BrY0 + BrT, Z(BrSide / 2, za)[1]))
        out.append((-a, Depth + W.OpLegFoot, Z(za, zo)[0], a, BrY0 + BrT, Z(za, zo)[1]))
        out.append((-a, Depth, Z(zi, zo)[0], a, Depth + W.OpLegFoot, Z(zi, zo)[1]))
    return out


CutOfFrame = {"Rail": "rail (top, bottom)", "Post": "post (left, right)", "Spine": "spine", "Riser": "riser"}
CutAxis = {"rail (top, bottom)": 0, "post (left, right)": 2, "spine": 2, "riser": 1}   # length along X, Y or Z


def FrameParts():
    """[(cut name or 'kit' or 'arm', box)] from build_operator_panel.Frame(), checked against OpFrameCuts():
    the same pieces, counts and lengths."""
    if sorted(CutOfFrame.values()) != sorted(nm for nm, _, _ in FrameCuts):
        raise ValueError("OpFrameCuts() names %s" % sorted(nm for nm, _, _ in FrameCuts))
    out = []
    for name, box, fill, src in O.Frame():
        key = next((CutOfFrame[k] for k in CutOfFrame if name.startswith(k)), None)
        if key is None:
            key = "kit" if name.startswith("CornerBracket") else "arm" if name == "ArmPlate" else None
        if key is None:
            raise ValueError("build_operator_panel.Frame() has a part %s this drawing does not know" % name)
        out.append((key, box))
    for nm, n, L in FrameCuts:
        got = [b for k, b in out if k == nm]
        k = CutAxis[nm]
        if len(got) != n or any(abs(b[k + 3] - b[k] - L) > 1e-6 for b in got):
            raise ValueError("the model's %s: %d pieces %s long, OpFrameCuts() %d x %s"
                             % (nm, len(got), [Mm(b[k + 3] - b[k]) for b in got], n, Mm(L)))
    if sum(1 for k, _ in out if k == "kit") != Use["brackets"]:
        raise ValueError("the model has %d corner brackets, OpBomUse() %d"
                         % (sum(1 for k, _ in out if k == "kit"), Use["brackets"]))
    return out


Frame = FrameParts()


def ItemTable():
    keys = ([("plate", None), ("cradle", "left"), ("cradle", "right"), ("display", None), ("bracket", None)]
            + [("cut", nm) for nm, _, _ in FrameCuts] + [("kit", None), ("arm", None)]
            + [("control", n) for n, _, _, _ in W.OpControls])
    out = []
    for i, (kind, nm) in enumerate(keys):
        label = {"plate": "Front plate", "cradle": "Cradle, %s half" % nm, "display": "Touch display, " + Diagonal(),
                 "bracket": "Display bracket", "cut": "2020 %s" % nm, "kit": "Cast corner bracket",
                 "arm": "VESA %s mount plate" % Mm(W.OpArmVesa),
                 "control": "%s %s" % (nm, ControlName(nm) if kind == "control" else "")}[kind]
        out.append((i + 1, (kind, nm), label))
    return out


Items = ItemTable()
ItemOf = {k: i for i, k, _ in Items}


def ItemNo(kind, name=None):
    return str(ItemOf[(kind, name)])


# fills for the exploded view: the model's own colors (build_operator_panel.Fill, Paul Tol)
KindFill = {"plate": O.Fill["plate"], "cradle": O.Fill["cradle"], "display": O.Fill["display"],
            "bracket": O.Fill["bracket"], "rail": "#DDDDDD", "kit": "#EE8866", "arm": O.Fill["arm"],
            "rear": O.Fill["rear"], "legend": O.Fill["legend"]}


def Parts():
    """[dict(group, item, kind, box, label)] in the model's frame."""
    out = []

    def Add(group, item, kind, box, label, fill=None):
        out.append(dict(group=group, item=item, kind=kind, box=tuple(box), label=label,
                        fill=fill or KindFill[kind]))

    Add("plate", ItemOf[("plate", None)], "plate", (-PW / 2, -T, -PH / 2, PW / 2, 0.0, PH / 2), "plate")
    for side in ("left", "right"):
        for b in CradleBoxes(side):
            Add("cradle_" + side[0], ItemOf[("cradle", side)], "cradle", b, "cradle " + side)
    for b in DisplayBoxes():
        Add("display", ItemOf[("display", None)], "display", b, "display")
    for b in BracketBoxes():
        Add("bracket", ItemOf[("bracket", None)], "bracket", b, "bracket")
    for key, b in Frame:
        if key in ("kit", "arm"):
            Add({"kit": "kits", "arm": "arm"}[key], ItemOf[(key, None)], key, b, key)
        else:
            Add("ring" if key in ("rail (top, bottom)", "post (left, right)") else "spines",
                ItemOf[("cut", key)], "rail", b, key)
    for n, kind, x, z in W.OpControls:
        rear, front = O.Control(kind, x, z)
        Add("ctl_rear", ItemOf[("control", n)], "rear", rear, n + " body")
        for tag, b in front:
            Add("ctl_front", ItemOf[("control", n)], "legend" if tag == "legend" else "rear", b, n + " " + tag,
                fill=O.Fill[tag])
    return out


AllParts = Parts()
Groups = set(p["group"] for p in AllParts)


# ---------------------------------------------------------------- checks the drawing states

def BoxGap(a, b):
    """Least distance between two boxes (0 if they touch or overlap)."""
    d = [max(0.0, a[k] - b[k + 3], b[k] - a[k + 3]) for k in range(3)]
    return math.sqrt(sum(v * v for v in d))


def DiscHitsBox(cx, cz, r, box):
    """Does the disc of radius r at (cx, cz) in the XZ plane meet the box's XZ footprint?"""
    nx = min(max(cx, box[0]), box[3])
    nz = min(max(cz, box[2]), box[5])
    return math.hypot(cx - nx, cz - nz) < r


def FanAir():
    """[(x, z, gap, what)]: for each fan grille (OpFans), the free air behind it: the distance from the
    housing's back face to the first frame part whose footprint meets the grille, as
    build_operator_panel.FanChecks() measures it. The bracket is left out: its pad plate is cut out round
    each grille (FanCut())."""
    out = []
    for x, z in W.OpFans:
        hits = [(b[1] - HT, k) for k, b in Frame if b[4] > HT and DiscHitsBox(x, z, W.OpFanD / 2, b)]
        gap, what = min(hits) if hits else (float("inf"), "nothing")
        out.append((x, z, gap, what))
    return out


def FanCut():
    """(grille radius, the bracket's cut-out radius round it)."""
    return W.OpFanD / 2, W.OpFanD / 2 + W.OpFanClear


PortBox = O.PortZone()            # the room the display's plugs need, ASSUMED in the model


def FrameClearance():
    """(least gap, between what): the frame against the controls' bodies, the cradle, the display, the bracket
    and the plugs' room, as build_operator_panel.Clearances() checks it. The bracket is taken as its blocks,
    which enclose its struts, so the gap found is never larger than the model's."""
    frame = [p for p in AllParts if p["kind"] in ("rail", "kit", "arm")]
    other = [p for p in AllParts if p["group"] in ("ctl_rear", "cradle_l", "cradle_r", "display", "bracket")]
    other = other + [dict(box=PortBox, label="plugs' room")]
    best = (float("inf"), "")
    for f in frame:
        for o in other:
            g = BoxGap(f["box"], o["box"])
            if g < best[0]:
                best = (g, "%s to %s" % (f["label"], o["label"]))
    return best


def SlotTip(thread, length, stack):
    """(tip past the slot face, least, most) for a screw into a slot T-nut. The rule (3 threads past the lip,
    0.5 short of the floor) is draw_wiring.ScrewFits()', written there inline, as in build_operator_panel."""
    return length - stack, W.SlotLip + 3 * W.ThreadPitch[thread], W.SlotDepth - 0.5


def Checks():
    """The fits the steps rely on; raises on one that fails."""
    bad = []
    over = ((BW - WW) / 2, (BH - WH) / 2)
    if min(over) < BezelRule():
        bad.append("bezel overlap %s" % Mm(min(over)))
    for x, z, gap, what in FanAir():
        if gap < W.OpFanExhaust:
            bad.append("%s %s behind the fan at x %s" % (what, Mm(gap), Mm(x)))
    rg, rc = FanCut()
    if rc <= rg:
        bad.append("the bracket's fan cut-out is no larger than the grille")
    g, what = FrameClearance()
    if g < W.OpFrameGap:
        bad.append("frame clearance %s (%s)" % (Mm(g), what))
    for thread, length, stack in (("M5", W.OpFrameScrewL, T), ("M4", W.OpArmScrewL, W.OpArmPlate[1])):
        tip, lo, hi = SlotTip(thread, length, stack)
        if not lo <= tip <= hi:
            bad.append("%s x %s tip %s" % (thread, Mm(length), Mm(tip)))
    joints = 2 * dict((nm, n) for nm, n, _ in FrameCuts)["post (left, right)"] + \
        dict((nm, n) for nm, n, _ in FrameCuts)["riser"]
    if joints != Use["m5 x 30"] or len(FrameScrews) != Use["m5 nuts"] or Use["m4 x 8"] != Use["m4 nuts"]:
        bad.append("joint or screw counts differ from OpBomUse() %s" % Use)
    if W.OpBracketGap > 0:
        bad.append("OpBracketGap > 0 adds foam pads (build_operator_panel.Pads()) that this sheet does not draw")
    stack = T + W.OpLegendPlate[1]
    if stack > W.OpPlateMaxT:
        bad.append("S2 clamps %s" % Mm(stack))
    if bad:
        raise ValueError("operator panel checks: " + "; ".join(bad))
    return over


Over = Checks()
KitScrews, KitNuts = KitPerBracket()


def ScrewsPerSide():
    """(M5 plate screws up each post, along each rail), from OpFrameScrews()."""
    px = PW / 2 - P20 / 2
    post = sum(1 for x, z in FrameScrews if abs(abs(x) - px) < 1e-6)
    rail = sum(1 for x, z in FrameScrews if abs(abs(z) - RailZ) < 1e-6)
    if post + rail != len(FrameScrews):
        raise ValueError("an OpFrameScrews() screw is on neither a post nor a rail")
    return post // 2, rail // 2


def PerSpine():
    return Use["m4 nuts"] // dict((nm, n) for nm, n, _ in FrameCuts)["spine"]


def ControlWords():
    """'left column, top to bottom: S2 (E-stop), ...; right column: ...' from OpControls."""
    out = []
    for side, test in (("left", lambda x: x < 0), ("right", lambda x: x > 0)):
        col = sorted((c for c in W.OpControls if test(c[2])), key=lambda c: -c[3])
        out.append("%s column, top to bottom: %s" % (side, ", ".join("%s (%s)" % (c[0], ControlName(c[0]))
                                                                        for c in col)))
    return "; ".join(out)


def PressShort():
    if W.OpBracketPress > 0:
        return "legs printed %s short of the gap" % A.Mm3(W.OpBracketPress)
    return "bracket printed to exact contact"


def InsertsOf(side):
    """(front inserts, back inserts) in one cradle half: a screw at x below the lap's start is in the left
    half (CradleHalves keeps everything there full depth)."""
    left = lambda x: x < LapX0                                    # noqa: E731
    f = sum(1 for x, _ in CradleScrews if left(x) == (side == "left"))
    b = sum(1 for x, _ in LegScrews if left(x) == (side == "left"))
    return f, b


# ---------------------------------------------------------------- scenes

def ToScene(box):
    """Model box to draw_box_assembly's scene frame: scene x = -Y, y = -X, z = Z. That frame is left-handed
    (x front to back, y left to right, z up) and the model's is right-handed, so the map has determinant -1
    and the picture is not mirrored."""
    x0, y0, z0, x1, y1, z1 = box
    return (-y1, -x1, z0, -y0, -x0, z1)


def ScenePt(p):
    x, y, z = p
    return (-y, -x, z)


# The views look at the panel from behind (the side it is built from), a little from the operator's left and
# from above: ViewModel points toward the viewer in the model's frame. Its scene direction has the signs of
# draw_box_assembly.ViewDir (-, +, +), so its painter's order and visible faces (top, right, front) hold.
ViewModel = (-0.75, 1.0, 0.5)


def Basis():
    n = math.sqrt(sum(c * c for c in ViewModel))
    look = tuple(-c / n for c in ViewModel)
    r = (look[1], -look[0], 0.0)                         # look x up (0, 0, 1)
    rn = math.hypot(r[0], r[1])
    r = (r[0] / rn, r[1] / rn, 0.0)
    u = (r[1] * look[2] - r[2] * look[1], r[2] * look[0] - r[0] * look[2], r[0] * look[1] - r[1] * look[0])
    return r, u


Right, Up = Basis()


def PanelIso(p):
    """Scene point to (right, down) on the picture plane: back to the model's frame, then onto the view."""
    m = (-p[1], -p[0], p[2])
    return (sum(m[k] * Right[k] for k in range(3)), -sum(m[k] * Up[k] for k in range(3)))


class PanelView:
    """Swap draw_box_assembly's projection, view direction and face shading for this sheet's while the
    pages are built: its Scene reads them as module globals."""

    def __enter__(self):
        self.Saved = (A.Iso, A.ViewDir, A.ShadeFront, A.ShadeRight)
        A.Iso = PanelIso
        A.ViewDir = (-ViewModel[1], -ViewModel[0], ViewModel[2])
        A.ShadeFront, A.ShadeRight = 0.06, 0.26          # the panel's back faces the viewer: keep it light
        return self

    def __exit__(self, *exc):
        A.Iso, A.ViewDir, A.ShadeFront, A.ShadeRight = self.Saved
        return False


def Shift(box, d):
    return tuple(box[k] + d[k % 3] for k in range(6))


# exploded view: each group pulled along +Y (toward the viewer, behind the panel), the cradle halves also apart
Explode = {"plate": (0, 0, 0), "cradle_l": (-30, 45, 0), "cradle_r": (30, 45, 0), "display": (0, 95, 0),
           "bracket": (0, 165, 0), "ring": (0, 240, 0), "spines": (0, 310, 0), "kits": (0, 310, 0),
           "arm": (0, 390, 0), "ctl_rear": (0, 0, 0), "ctl_front": (0, -130, 0)}


def SceneOf(parts, offset, fill, item, bold=lambda p: False):
    sc = A.Scene()
    for p in parts:
        op = AcrylicOpacity if p["kind"] == "plate" else 1.0
        sc.Add(ToScene(Shift(p["box"], offset(p))), fill(p), item=item(p), opacity=op, bold=bold(p),
               rail=(p["kind"] == "rail"), label=p["label"])
    return sc


def Balloons(sc, P, order, scale, want):
    return A.Balloon(sc, P, order, scale, want)


# ---------------------------------------------------------------- page furniture

def NewSheet(page, title, issue="#437", drawn=Drawn, source="draw_wiring.py's Op* layout and build_operator_panel.py"):
    sh = W.Sheet("RMR operator panel assembly, page %d of %d" % (page, Pages), size=(PaperW, PaperH))
    sh.Rect(Margin / 2, Margin / 2, PaperW - Margin, PaperH - Margin, "frame")
    sh.Text(Margin, Margin + 6.2, "RMR operator panel assembly: " + title, size=4.4, weight="bold")
    sh.Wire([(Margin / 2, PaperH - 13.5), (PaperW - Margin / 2, PaperH - 13.5)], "zl")
    sh.Text(Margin, PaperH - 8.4, "Sheet %d, operator panel assembly. US Letter, landscape, print at 100 %%. "
            "Millimetres, inches in brackets for the shop. Drawn %s, issue %s, from "
            "tools/draw_operator_panel_assembly.py (numbers from %s)." % (SheetNo, drawn, issue, source), size=2.0)
    sh.Text(PaperW - Margin, PaperH - 8.2, "Page %d of %d" % (page, Pages), size=3.2, anchor="end", weight="bold")
    return sh


def NoteBox(sh, x, y, w, head, items, size=2.0):
    """A boxed list (the OPEN and ASSUMED boxes)."""
    lead = size * 1.28
    lines = [textwrap.wrap(it, int(w / (size * 0.51)) - 4) for it in items]
    h = 6.5 + sum(len(ls) * lead + 0.6 for ls in lines)
    sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="#fff" stroke="#000" stroke-width="0.4"/>'
           % (Fmt(x), Fmt(y), Fmt(w), Fmt(h)))
    sh.Text(x + 2.0, y + 4.2, head, size=2.4, weight="bold")
    yy = y + 8.0
    for ls in lines:
        sh.Text(x + 2.0, yy, "-", size=size)
        sh.Lines(x + 4.0, yy, ls, size=size, lead=lead)
        yy += len(ls) * lead + 0.6
    return y + h


def Check(sh, x, top, s=2.6):
    """A check box, its top edge at paper y top."""
    sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="#fff" stroke="#000" stroke-width="0.3"/>'
           % (Fmt(x), Fmt(top), Fmt(s), Fmt(s)))


# ---------------------------------------------------------------- 2D helpers (front, rear and section views)

class Flat:
    """A 2D view: real (u, v) to paper, u right, v up, centred at paper (cx, cy), scale real mm per paper mm."""

    def __init__(self, sh, cx, cy, scale):
        self.Sh, self.Cx, self.Cy, self.S = sh, cx, cy, scale

    def P(self, u, v):
        return self.Cx + u / self.S, self.Cy - v / self.S

    def Poly(self, pts, fill="none", stroke="#000", sw=0.25, dash=False, opacity=1.0):
        d = "M" + " L".join("%s %s" % (Fmt(self.P(u, v)[0]), Fmt(self.P(u, v)[1])) for u, v in pts) + " Z"
        da = (' stroke-dasharray=".05 .55" stroke-linecap="round"' if dash == "dot"
              else ' stroke-dasharray="1.2 .7"' if dash else "")
        self.Sh.Add('<path d="%s" style="fill:%s;fill-opacity:%s" stroke="%s" stroke-width="%s"%s '
                    'stroke-linejoin="round"/>' % (d, fill, Fmt(opacity), stroke, Fmt(sw), da))

    def Box(self, u0, v0, u1, v1, **kw):
        self.Poly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], **kw)

    def Circle(self, u, v, d, fill="none", stroke="#000", sw=0.2, dash=False, opacity=1.0):
        x, y = self.P(u, v)
        da = ' stroke-dasharray="1 .6"' if dash else ""
        self.Sh.Add('<circle cx="%s" cy="%s" r="%s" style="fill:%s;fill-opacity:%s" stroke="%s" '
                    'stroke-width="%s"%s/>' % (Fmt(x), Fmt(y), Fmt(d / 2 / self.S), fill, Fmt(opacity), stroke,
                                               Fmt(sw), da))

    def Line(self, a, b, sw=0.2, dash=False, color="#000"):
        pa, pb = self.P(*a), self.P(*b)
        da = ' stroke-dasharray="2 .8 .4 .8"' if dash == "centre" else (' stroke-dasharray="1.2 .7"' if dash else "")
        self.Sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"%s/>'
                    % (Fmt(pa[0]), Fmt(pa[1]), Fmt(pb[0]), Fmt(pb[1]), color, Fmt(sw), da))

    def Text(self, u, v, s, size=1.8, anchor="middle", dx=0.0, dy=0.0, **kw):
        x, y = self.P(u, v)
        self.Sh.Text(x + dx, y + dy, s, size=size, anchor=anchor, **kw)

    def Dim(self, a, b, off, text, size=1.8, horizontal=True):
        """A dimension from real point a to b, its line off paper mm away (up for horizontal, right for
        vertical), with the text at its middle."""
        pa, pb = self.P(*a), self.P(*b)
        sh = self.Sh
        if horizontal:
            y = min(pa[1], pb[1]) - off
            for p in (pa, pb):
                sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width="0.12"/>'
                       % (Fmt(p[0]), Fmt(p[1]), Fmt(p[0]), Fmt(y - 1.0)))
            DimLine(sh, (pa[0], y), (pb[0], y))
            sh.Text((pa[0] + pb[0]) / 2, y - 0.8, text, size=size, anchor="middle")
        else:
            x = max(pa[0], pb[0]) + off
            for p in (pa, pb):
                sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width="0.12"/>'
                       % (Fmt(p[0]), Fmt(p[1]), Fmt(x + 1.0), Fmt(p[1])))
            DimLine(sh, (x, pa[1]), (x, pb[1]))
            sh.Text(x + 1.0, (pa[1] + pb[1]) / 2 + 0.6, text, size=size)


def DimLine(sh, a, b, head=1.2):
    """A dimension line with an arrowhead at each end (arrows point outward when the span is short)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy) or 1.0
    ux, uy = dx / ln, dy / ln
    sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width="0.15"/>'
           % (Fmt(a[0]), Fmt(a[1]), Fmt(b[0]), Fmt(b[1])))
    inward = ln > 3 * head
    for p, s in ((a, 1), (b, -1)):
        d = s if inward else -s
        tip = p
        base = (p[0] + ux * head * d, p[1] + uy * head * d)
        pts = [tip, (base[0] - uy * head * 0.35, base[1] + ux * head * 0.35),
               (base[0] + uy * head * 0.35, base[1] - ux * head * 0.35)]
        sh.Add('<path d="M%s Z" style="fill:#000" stroke="none"/>' % " L".join(
            "%s %s" % (Fmt(x), Fmt(y)) for x, y in pts))


def Swatch(sh, x, y, fill, text, opacity=1.0):
    sh.Add('<rect x="%s" y="%s" width="4.5" height="2.8" style="fill:%s;fill-opacity:%s" stroke="#000" '
           'stroke-width="0.15"/>' % (Fmt(x), Fmt(y), fill, Fmt(opacity)))
    sh.Text(x + 5.5, y + 2.3, text, size=2.0)


# ---------------------------------------------------------------- page 1: exploded view

def BuildExploded():
    sh = NewSheet(1, "exploded view")
    sh.Text(Margin, Margin + 11.6, "Seen from behind the panel, a little from the operator's left and from above: the parts pulled "
            "apart along the lines they go together on, the controls' front parts pulled forward through the "
            "plate. Not to scale. The numbers are the items on page 2.", size=TextS)
    sc = SceneOf(AllParts, lambda p: Explode[p["group"]], lambda p: p["fill"], lambda p: p["item"])
    area = (Margin + 12.0, 24.0, 186.0, PaperH - 18.0)
    scale = A.FitScale(sc, area[2] - area[0] - 14.0, area[3] - area[1] - 2.0)
    P, order = sc.Draw(sh, (area[0] + area[2]) / 2, (area[1] + area[3]) / 2, scale)
    want = set(p["item"] for p in AllParts)
    A.PlaceBalloons(sh, Balloons(sc, P, order, scale, want), area[0] - 3.0, area[2] + 3.0, area[1] + 2, area[3] - 2)
    sh.Text(area[0] - 3.0, area[3] + 3.0, "Fasteners: page 2. The display, cradle and bracket are drawn as blocks; "
            "the bracket's true shape is section A-A, page 4.", size=SmallS)

    kx, ky = 200.0, 28.0
    sh.Text(kx, ky, "Key", size=TitleS, weight="bold")
    rows = [["Item", "Part"]] + [[str(i), lab] for i, _, lab in Items]
    y = A.Table(sh, kx, ky + 1.4, [8.0, 58.0], rows, size=2.0, lead=2.45, aligns=["r", "l"])
    y += 3.0
    for k, (fill, what, op) in enumerate(((KindFill["plate"], "acrylic", AcrylicOpacity),
                                          (KindFill["cradle"], "PETG print", 1.0),
                                          (KindFill["bracket"], "PETG print", 1.0),
                                          (KindFill["rail"], "2020", 1.0), (KindFill["kit"], "cast bracket", 1.0),
                                          (KindFill["display"], "bought", 1.0))):
        Swatch(sh, kx + (k % 2) * 33.0, y + (k // 2) * 4.0, fill, what, op)
    y += 14.0
    A.Para(sh, kx, y, "Control colors are the model's (Paul Tol bright); their sizes are ASSUMED (page 2).", 58,
           size=SmallS)
    return sh


# ---------------------------------------------------------------- page 2: parts and fasteners

def PrintFace(name):
    return dict(O.Printables)[name]


def CradleSize(side):
    xs = [b for b in CradleBoxes(side)]
    x0, x1 = min(b[0] for b in xs), max(b[3] for b in xs)
    return x1 - x0


def PartRows():
    rows = [["Item", "Part", "Size, mm (in)", "Qty", "Material, source, file"]]
    for i, (kind, nm), lab in Items:
        if kind == "plate":
            rows.append([str(i), lab, ["%s x %s" % (Mm(PW), Mm(PH)), "%s (%s) thick" % (A.Mm3(T), W.Inch32(T))], "1",
                         ["cast acrylic; laser operator_plate.dxf, front face up:",
                          "window %s x %s, %d x %s%s, %d x %s%s (M3), %d x %s%s (M5)"
                          % (Mm(WW), Mm(WH), len(W.OpControls), W.Dia, Mm(W.OpHoleD), len(CradleScrews), W.Dia,
                             Mm(W.OpScrewD), len(FrameScrews), W.Dia, Mm(W.OpFrameScrewD))]])
        elif kind == "cradle":
            f, b = InsertsOf(nm)
            key = "Cradle" + nm.capitalize()
            rows.append([str(i), lab, ["%s x %s" % (A.Mm3(round(CradleSize(nm), 2)), Mm(OH)), "%s deep" % Mm(Depth)], "1",
                         ["PETG print, %s face down:" % PrintFace(key), O.PrintFiles[key] + ".step",
                          "%d inserts in its front face, %d in its back face" % (f, b)]])
        elif kind == "display":
            rows.append([str(i), lab, ["%s x %s face" % (Mm(BW), Mm(BH)), "%s deep" % Mm(HT)], "1",
                         ["bought; envelope from the owner's scan of 2026-11-11;", "the Pi 5 sits inside its housing "
                          "(owner, 2026-12-07); VESA %s holes stay empty"
                          % Mm(W.OpVesa)]])
        elif kind == "bracket":
            rows.append([str(i), lab, ["pad %s square, %s thick" % (Mm(BrSide), Mm(BrT)), "legs %s wide" % Mm(BrArm)],
                         "1", ["PETG print, %s face down, legs up:" % PrintFace("Bracket"),
                               O.PrintFiles["Bracket"] + ".step"]])
        elif kind == "cut":
            n, L = [(n, L) for c, n, L in FrameCuts if c == nm][0]
            rows.append([str(i), lab, MmIn(L), str(n), textwrap.wrap("2020, %s mm slot; %s" % (Mm(W.SlotOpen), FrameEnds[nm]), 58)])
        elif kind == "kit":
            rows.append([str(i), lab, "%s wide (kit listing)" % Mm(W.OpBracketKit), str(Use["brackets"]),
                         "%d per riser; the frame's bracket kit, %d screws and %d sliding T-nuts each"
                         % (W.OpRiserBrackets, KitScrews, KitNuts)])
        elif kind == "arm":
            rows.append([str(i), lab, "%s square, about %s thick" % (Mm(M.P("AdapterS")), Mm(M.P("AdapterT"))),
                         "1", ["the front plate of the tilt mount, Peerless PT630;",
                               "the mount: page 7"]])
        else:
            _, k, _, _ = [c for c in W.OpControls if c[0] == nm][0]
            extra = ["Collar nut with it."]
            if k == "estop":
                extra = ["With its legend plate, %s%s x %s ASSUMED, under the collar." % (
                    W.Dia, Mm(W.OpLegendPlate[0]), Mm(W.OpLegendPlate[1]))]
            rows.append([str(i), lab, "%s%s hole" % (W.Dia, Mm(W.OpHoleD)), "1",
                         ["22 mm device, size ASSUMED; collar %s%s measured." % (W.Dia, Mm(W.OpCollarD))] + extra])
    return rows


def FastenerRows():
    tipF = W.OpCradleScrewL - T
    legtip = Depth + W.OpLegFoot - W.OpLegScrewL
    m5 = SlotTip("M5", W.OpFrameScrewL, T)
    m4 = SlotTip("M4", W.OpArmScrewL, M.P("AdapterT") + M.WasherM4)
    nIns = len(CradleScrews) + len(LegScrews)
    posts = dict((nm, n) for nm, n, _ in FrameCuts)
    return [["Fastener", "Qty", "Where", "Fit", "Step"],
            [["Heat-set insert M3,", "%s long, %s OD" % (Mm(W.OpInsert[0]), Mm(W.OpInsert[1]))], str(nIns),
             ["cradle ring: %d in its front face (plate screws)," % len(CradleScrews),
              "%d in its back face at x %s%s (bracket feet)" % (len(LegScrews), "±", Mm(W.OpLegScrewX))],
             ["hole %s%s x %s deep; set flush" % (W.Dia, Mm(W.OpInsertD), Mm(W.OpInsertL))], "1"],
            [["M3 x %s pan head" % Mm(W.OpCradleScrewL)], str(len(CradleScrews)),
             ["through the plate into the ring's front inserts:", "%d in the left half, %d in the right"
              % (InsertsOf("left")[0], InsertsOf("right")[0])],
             ["tip %s deep in the %s deep hole" % (A.Mm3(round(tipF, 2)), Mm(W.OpInsertL))], "1"],
            [["M3 x %s socket head" % Mm(W.OpLegScrewL)], str(len(LegScrews)),
             ["down each bracket foot into the ring's back", "inserts, head through the %s%s counterbore"
              % (W.Dia, Mm(W.OpLegCbore))],
             ["tip %s from the ring's front face," % Mm(legtip), "in the %s deep hole" % Mm(W.OpInsertL)], "3"],
            [["M5 x %s socket head," % Mm(W.OpFrameScrewL), "M5 roll-in T-nut"], str(len(FrameScrews)),
             ["through the plate into the ring's front slot:", "%d up each post, %d along each rail"
              % ScrewsPerSide()],
             ["tip %s past the slot face" % A.Mm3(round(m5[0], 2)), "(%s to %s)" % (A.Mm3(m5[1]), A.Mm3(m5[2]))], "4"],
            [["M5 x %s, DIN 125 washer" % Mm(W.OpJointScrewL)], str(Use["m5 x 30"]),
             ["%d post ends (tapped M5) through the rails," % (2 * posts["post (left, right)"]),
              "%d riser back ends (tapped M5) through the spines" % posts["riser"]],
             ["%s%s holes drilled across" % (W.Dia, Mm(W.HoleM5))], "4"],
            [["Kit screw and sliding T-nut"], "%d + %d" % (KitScrews * Use["brackets"], KitNuts * Use["brackets"]),
             ["%d per corner bracket: the riser's side slot" % KitScrews, "and the rail's back slot"],
             ["slide the nuts in before the joint closes"], "4"],
            [["M4 x %s, %s mm washer," % (Mm(W.OpArmScrewL), Mm(M.WasherM4)), "M4 roll-in T-nut"], str(Use["m4 x 8"]),
             ["the VESA %s mount plate to the spines'" % Mm(W.OpArmVesa), "back slots, %d per spine" % PerSpine()],
             ["tip %s past the slot face" % A.Mm3(round(m4[0], 2)), "(%s to %s), plate about %s" % (A.Mm3(m4[1]), A.Mm3(m4[2]),
                                                                                      Mm(M.P("AdapterT")))], "6"],
            [["Collar nut"], str(len(W.OpControls)), ["one with each control"],
             ["clamps %s at most (measured)" % Mm(W.OpPlateMaxT)], "5"]]


Assumed = [
    "The controls' bodies behind the plate and their parts in front of it (OpRearBody, OpFront): sizes assumed, "
    "drawn translucent in the model. Measured: the collars, %s%s across, and the thickest plate a collar nut "
    "clamps, %s (owner, 2026-11-11)." % (W.Dia, Mm(W.OpCollarD), Mm(W.OpPlateMaxT)),
    "The %s%s control hole is the usual 22 mm device hole, not read off these parts' listings: cut one test "
    "hole first." % (W.Dia, Mm(W.OpHoleD)),
    "S2's legend plate (%s%s x %s): assumed. The VESA mount plate's thickness (about %s) is scaled off the PT630's sheet."
    % (W.Dia, Mm(W.OpLegendPlate[0]), Mm(W.OpLegendPlate[1]), Mm(M.P("AdapterT"))),
    "The corner bracket's size is the kit's listing; the 2020 slot's depth and lip, which set the screw tips, are "
    "the brand's table: measure them on the first piece.",
    "The room the display's HDMI and USB plugs need at the housing's left end is assumed in the model.",
    "The fan grilles are about %s%s across (the scan; the owner's photo, scaled by the VESA pitch, reads less)."
    % (W.Dia, Mm(W.OpFanD)),
]

OpenItems = [
    "The print files are named _PLA, but build_operator_panel.py prints all three parts in PETG.",
    "#438: the sliding mount (page 7) waits for its readings, and the cut lengths of the cables wait for docs/wiring/ROUTES.md.",
]


def BuildTables():
    sh = NewSheet(2, "parts and fasteners", *Changed)
    x = Margin
    sh.Text(x, 26.0, "A  Parts", size=TitleS, weight="bold")
    y = A.Table(sh, x, 27.8, [8.0, 34.0, 32.0, 8.0, 80.0], PartRows(), size=SmallS, lead=2.6,
                aligns=["r", "l", "l", "r", "l"])
    y = A.Para(sh, x, y + 3.0, "2020 lengths: inches to the nearest 1/32, cut to the millimetres; %d sticks of the "
               "frame's %s mm stock, sheet 6, section P. The plate's DXF is written by draw_wiring.py "
               "(OpPlateDxf()); the print STEPs and the model by build_operator_panel.py." % (W.OpFrameSticks(),
                                                                                         Mm(W.StickL)), 110,
               size=SmallS)
    fx = 172.0
    sh.Text(fx, 26.0, "B  Fasteners", size=TitleS, weight="bold")
    rows = FastenerRows()
    y2 = A.Table(sh, fx, 27.8, [27.0, 9.0, 59.0], [[r[0], r[1], r[2]] for r in rows], size=1.9, lead=2.35,
                 aligns=["l", "r", "l"])
    sh.Text(fx, y2 + 4.0, "C  Fits and steps", size=TitleS, weight="bold")
    y3 = A.Table(sh, fx, y2 + 5.4, [27.0, 58.0, 10.0], [[r[0], r[3], r[4]] for r in rows], size=1.9, lead=2.35,
                 aligns=["l", "l", "r"])
    A.Para(sh, fx, y3 + 2.6, "Slot screw tips by the rule of draw_wiring.py's ScrewFits(): 3 threads or more "
           "into the T-nut, 0.5 short of the slot floor.", 50, size=1.9)
    NoteBox(sh, Margin, y + 2.0, 160.0, "ASSUMED: not measured when this sheet was drawn", Assumed)
    NoteBox(sh, fx, y3 + 9.0, 95.0, "OPEN", OpenItems)
    return sh


# ---------------------------------------------------------------- step pages

StepNo = {"cradle": 1, "display": 2, "bracket": 3, "frame": 4, "controls": 5, "arm": 6}


def StepScene(show, new, lift=None):
    lift = lift or {}
    for g in tuple(show) + tuple(new):
        if g not in Groups:
            raise KeyError("no parts in group %r" % g)
    parts = [p for p in AllParts if p["group"] in show or p["group"] in new]
    return SceneOf(parts, lambda p: lift.get(p["group"], (0, 0, 0)),
                   lambda p: NewFill if p["group"] in new else OldFill,
                   lambda p: p["item"] if p["group"] in new else None,
                   bold=lambda p: p["group"] in new)


def IsoCell(sh, x, y, w, ph, key, title, show, new, notes, scale, width=58, lift=None, arrows=()):
    sh.Text(x, y, "%d  %s" % (StepNo[key], title), size=TitleS, weight="bold")
    sc = StepScene(show, new, lift)
    x0, y0, x1, y1 = sc.Extent()
    h = (y1 - y0) / scale
    if h > ph + 0.5:
        raise ValueError("step %s's picture is %.1f mm tall, its cell %.1f" % (key, h, ph))
    cy = y + 3.0 + h / 2
    P, order = sc.Draw(sh, x + w / 2, cy, scale)
    for a, b in arrows:
        A.Arrow(sh, P(ScenePt(a)), P(ScenePt(b)))
    want = set(p["item"] for p in AllParts if p["group"] in new)
    A.PlaceBalloons(sh, Balloons(sc, P, order, scale, want), x + A.BalloonR, x + w - A.BalloonR, y + 2.5,
                    cy + h / 2 + 1.0)
    return A.Bullets(sh, x, y + 3.0 + ph + 3.5, notes, width, size=SmallS)


CradleGroups = ("cradle_l", "cradle_r")
Step3 = ("plate",) + CradleGroups + ("display",)
Step4 = Step3 + ("bracket",)
Step5 = Step4 + ("ring", "spines", "kits")
Step6 = Step5 + ("ctl_rear", "ctl_front")


def LapDetail(sh, x, y, scale):
    """The half lap on the cradle's top side, seen from above (X to the right, Y up the page, so the plate is at
    the bottom): the left half keeps the back layer, the right half the front layer, each tongue LapE short of
    the other half's shoulder. (x, y) is the paper point of X = 0 on the plate's back face."""
    v = Flat(sh, x, y, scale)
    lo, hi = LapX0 - 30, LapX1 + 30
    v.Box(lo, -T, hi, 0.0, fill=KindFill["plate"], opacity=AcrylicOpacity, sw=0.2)
    for side, fill in (("left", KindFill["cradle"]), ("right", "#BBCC33")):
        for b in CradleBoxes(side):
            if b[2] < IH / 2 - 1e-6 or b[3] < lo or b[0] > hi:
                continue
            v.Box(max(b[0], lo), b[1], min(b[3], hi), b[4], fill=fill, sw=0.2)
    v.Text(LapX0 - 15, Depth / 2, "left half", size=1.7, dy=0.6)
    v.Text(LapX1 + 15, Depth / 2, "right half", size=1.7, dy=0.6)
    v.Text((lo + hi) / 2, -T, "plate", size=1.6, dy=2.6)
    v.Dim((LapX0, Depth), (LapX1, Depth), 3.0, "lap, x %s to %s" % (Mm(LapX0), Mm(LapX1)), size=1.7)
    sh.Text(v.P(lo, 0)[0], v.P(0, Depth)[1] - 9.0, "Lap on the top side, from above (bottom side the same; %s "
            "gap at each tongue end)" % A.Mm3(LapE), size=1.9, weight="bold")


def BuildSteps12():
    sh = NewSheet(3, "cradle and display (steps 1 and 2)")
    scale = A.FitScale(StepScene(Step3, (), {"display": (0, 45, 0)}), 112.0, 84.0)
    fL, bL = InsertsOf("left")
    fR, bR = InsertsOf("right")
    IsoCell(sh, Margin, 26.0, 128.0, 86.0, "cradle", "Join the cradle halves on the plate",
            ("plate",), CradleGroups,
            ["Heat-set inserts first, flush with the face (a melt lip on the front face would hold the ring off the "
             "plate): left half (%s) %d in its front face and %d in its back face at x %s%s, right half (%s) %d in its "
             "front face." % (ItemNo("cradle", "left"), fL, bL, "±", Mm(W.OpLegScrewX), ItemNo("cradle", "right"),
                              fR),
             "Lay both halves on the bench, front faces up, laps engaged: the right half's tongue (front layer) on "
             "the left half's (back layer), on the top and bottom sides.",
             "Lower the plate (%s) onto them, front face up, its M3 holes over the inserts, and drive %d M3 x %s pan "
             "heads from the front: %d into the left half, %d into the right. The plate holds each half; the lap "
             "only keeps the pocket's walls in line." % (ItemNo("plate"), len(CradleScrews), Mm(W.OpCradleScrewL),
                                                         fL, fR)],
            scale, width=70, lift={"cradle_l": (-20, 40, 0), "cradle_r": (20, 40, 0)})
    LapDetail(sh, 50.0, 176.0, 0.6)
    IsoCell(sh, 144.0, 26.0, 128.0, 86.0, "display", "Seat the display in the cradle",
            ("plate",) + CradleGroups, ("display",),
            ["Turn the plate over onto a soft cloth, front face down, its top edge away from you. Lower the display "
             "(%s) face down into the cradle's pocket: %s x %s, %s larger than the display's straight sides all "
             "round. Its ports are at the housing's left end as the operator sees it, on your right: leave room for "
             "the plugs."
             % (ItemNo("display"), Mm(IW), Mm(IH), A.Mm3(W.OpCradleGap)),
             "The window (%s x %s) is smaller than the display's front face, so the plate's back carries the "
             "bezel on %s at the short sides and %s at the long sides (page 6). Keep the front face clean: "
             "nothing between it and the plate."
             % (Mm(WW), Mm(WH), Mm(Over[0]), Mm(Over[1])),
             "No screw goes into the display's VESA %s holes: the bracket alone sets its depth (step 3)."
             % Mm(W.OpVesa)],
            scale, width=70, lift={"display": (0, 45, 0)})
    return sh


def Leader(sh, target, at, text, size=1.7, anchor="end"):
    """A label at paper point at with a thin leader to the paper point target."""
    sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width="0.12"/>'
           % (Fmt(at[0]), Fmt(at[1]), Fmt(target[0]), Fmt(target[1])))
    sh.Add('<circle cx="%s" cy="%s" r="0.35" fill="#000"/>' % (Fmt(target[0]), Fmt(target[1])))
    sh.Text(at[0] + (-0.8 if anchor == "end" else 0.8), at[1] + 0.6, text, size=size, anchor=anchor)


def Section(sh, cx, cy, scale):
    """Section A-A at X = 0, seen from the operator's right: Y (into the machine) to the right, Z up. Cut parts
    filled; the spines, risers and the VESA mount plate (beyond the cut) dashed, and the free air the fans need
    behind the housing's back face outlined in blue."""
    v = Flat(sh, cx, cy, scale)
    lt = KindFill
    v.Box(-T, -PH / 2, 0.0, PH / 2, fill=lt["plate"], opacity=0.6)
    for s in (1, -1):
        v.Box(0.0, s * IH / 2, Depth, s * OH / 2, fill=lt["cradle"])
        v.Box(0.0, s * (RailZ - P20 / 2), P20, s * (RailZ + P20 / 2), fill=lt["rail"])
    e, wl, bk = W.OpDisplayEdge, W.OpDisplayWall, W.OpDisplayBack
    hb = BH / 2
    top = [(0.0, hb), (wl, hb), (e, hb - (e - wl)), (bk, hb - (e - wl)), (bk, HH / 2), (HT, HH / 2)]
    v.Poly(top + [(u, -z) for u, z in reversed(top)], fill=lt["display"], opacity=0.85)
    pts, _, _ = O.LegProfile(Depth)
    leg = [(y, z) for z, y in pts[1:7]]                      # from where the strut leaves the arm round to its top
    v.Poly(leg + [(y, -z) for y, z in reversed(leg)], fill=lt["bracket"])
    sx, sy = W.OpSpineX, W.OpSpineY
    v.Box(sy, -PH / 2, sy + P20, PH / 2, dash=True, sw=0.2)
    for s in (1, -1):
        v.Box(P20, s * (RailZ - P20 / 2), sy, s * (RailZ + P20 / 2), dash=True, sw=0.2)
    a, at = W.OpArmPlate
    v.Box(sy + P20, -a / 2, sy + P20 + at, a / 2, dash=True, sw=0.2)
    for s in (1, -1):                                        # the foot screws, at x +-8, beyond
        z = s * RingZ
        v.Line((Depth + W.OpLegFoot, z), (Depth + W.OpLegFoot - W.OpLegScrewL, z), sw=0.35, dash=True)
    fz, rg = W.OpFans[0][1], W.OpFanD / 2
    v.Box(HT, fz - rg, HT + W.OpFanExhaust, fz + rg, fill="#99DDFF", opacity=0.3, stroke="#4477AA", sw=0.25,
          dash=True)
    v.Line((HT, fz - rg), (HT, fz + rg), sw=0.8, color="#4477AA")
    v.Line((-T - 4, 0.0), (sy + P20 + at + 6, 0.0), sw=0.12, dash="centre")
    # labels: the cut parts on the left with leaders, the parts beyond on the right
    lx = v.P(-T, 0)[0] - 6.0
    mid = [pts[k] for k in (1, 2, 5, 6)]                     # the strut's four corners, (z, y)
    sz, sy2 = sum(p[0] for p in mid) / 4, sum(p[1] for p in mid) / 4
    for target, z, text in (((-T / 2, -PH / 2 + 12), -PH / 2 + 12, "plate"),
                            ((P20 / 2, RailZ), RailZ, "2020 rail"),
                            ((Depth / 2, (IH + OH) / 4), (IH + OH) / 4 - 9, "cradle"),
                            ((Depth + W.OpLegFoot - 2, RingZ), RingZ - 22, "foot screw, x %s%s" % ("\u00b1",
                                                                                                Mm(W.OpLegScrewX))),
                            ((e / 2, 25.0), 25.0, "display"),
                            ((BrY0 + BrT / 2, -30.0), -30.0, "bracket pad plate"),
                            ((sy2, -sz), -sz, "bracket strut")):
        Leader(sh, v.P(*target), (lx, v.P(0, z)[1]), text)
    rx = v.P(sy + P20 + at, 0)[0] + 3.0
    for target, z, text in (((sy + P20 / 2, PH / 2 - 8), PH / 2 - 8, "spine, x %s%s (beyond)" % ("\u00b1", Mm(sx))),
                            (((P20 + sy) / 2, RailZ), RailZ - 10, "riser (beyond)"),
                            ((sy + P20 + at / 2, a / 2 - 5), a / 2 - 5, "VESA mount plate (beyond, ASSUMED)"),
                            ((HT + W.OpFanExhaust / 2, fz - rg + 4), fz - rg - 6,
                             "free air behind the fan grilles"),
                            ((HT, fz + rg - 4), fz + rg + 6, "fan grilles at x %s%s" % ("\u00b1", Mm(W.OpFans[0][0])))):
        Leader(sh, v.P(*target), (rx, v.P(0, z)[1]), text, anchor="start")
    low = -PH / 2                                            # dimension lines under the view
    for a0, b0, k in ((0.0, Depth, 1), (0.0, HT, 2), (HT, sy, 3)):
        pa, pb = v.P(a0, low), v.P(b0, low)
        yd = pb[1] + 1.5 + 3.5 * k
        for p in (pa, pb):
            sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width="0.12"/>'
                   % (Fmt(p[0]), Fmt(p[1] + 1.0), Fmt(p[0]), Fmt(yd + 1.0)))
        DimLine(sh, (pa[0], yd), (pb[0], yd))
        sh.Text((pa[0] + pb[0]) / 2, yd - 0.7, Mm(b0 - a0), size=1.7, anchor="middle")
    return v


def PressNote():
    if W.OpBracketPress > 0:
        how = "its legs are printed %s short of the gap they span, so the screws bend its arms" % A.Mm3(W.OpBracketPress)
    else:
        how = "it is printed to exact contact, its legs as long as the gap they span"
    return ("The bracket presses the display against the plate with no play: %s. If the display rattles, shim "
            "between the pad plate and the housing; never force the struts." % how)


def BuildStep3():
    sh = NewSheet(4, "bracket (step 3) and section A-A")
    scale = A.FitScale(StepScene(Step4, (), {"bracket": (0, 45, 0)}), 116.0, 90.0)
    za, zi, zo = LegGeom()
    pts, a, b = O.LegProfile(Depth)
    angle = math.degrees(math.atan2(a[1] - b[1], b[0] - a[0]))
    rg, rc = FanCut()
    IsoCell(sh, Margin, 26.0, 132.0, 92.0, "bracket", "Fit the bracket over the display",
            Step3, ("bracket",),
            ["Set the bracket (%s) over the rear housing: its pad plate (%s square) flat on the housing's back face, "
             "its two feet on the cradle ring's top and bottom sides, its struts running down past the housing at "
             "about %d deg to the plate. Turn it so the two round cut-outs (%s%s) sit over the display's two fan grilles (%s%s, "
             "at x %s%s, about that size)." % (ItemNo("bracket"), Mm(BrSide), round(angle), W.Dia, Mm(2 * rc), W.Dia, Mm(2 * rg),
                              "±", Mm(W.OpFans[0][0])),
             "%d M3 x %s socket heads down through the feet into the ring's back inserts at x %s%s, the heads reached "
             "through the %s%s counterbores in the struts. Snug them; stop when the feet sit on the ring."
             % (len(LegScrews), Mm(W.OpLegScrewL), "±", Mm(W.OpLegScrewX), W.Dia, Mm(W.OpLegCbore)),
             PressNote()],
            scale, width=70, lift={"bracket": (0, 45, 0)})
    sx0, sy0 = 150.0, 26.0
    sh.Text(sx0, sy0, "Section A-A at x = 0, seen from the operator's right", size=TitleS, weight="bold")
    s = 2.2
    Section(sh, sx0 + 36.0, sy0 + 6.0 + PH / 2 / s, s)
    y = sy0 + 6.0 + PH / s + 19.0
    A.Bullets(sh, sx0, y, [
        "Scale 1:%s. Cut parts filled; dashed: the spines, risers and the VESA mount plate, beyond the cut. The display "
        "is the scan's envelope, simplified; the bracket is its true profile (LegProfile)." % A.Mm3(s),
        "Plate %s, cradle ring %s deep, the housing's back %s from the display's front face, the spines' front face "
        "%s behind the housing: the free air behind the fans (page 6)." % (A.Mm3(T), Mm(Depth), Mm(HT),
                                                                         Mm(min(g for _, _, g, _ in FanAir()))),
        "Foot screws (dashed, at x %s%s): M3 x %s from the foot into the ring's back inserts." % (
            "±", Mm(W.OpLegScrewX), Mm(W.OpLegScrewL))], 104, size=SmallS)
    return sh


def BuildSteps456():
    sh = NewSheet(5, "frame, controls and mount (steps 4 to 6)", *Changed)
    scale = A.FitScale(StepScene(Step6 + ("arm",), (), {"arm": (0, 40, 0)}), 80.0, 72.0)
    posts = dict((nm, (n, L)) for nm, n, L in FrameCuts)
    w = 87.0
    IsoCell(sh, Margin, 26.0, w, 76.0, "frame", "Fit the frame ring and spines", Step4, ("ring", "spines", "kits"),
            ["Ring: the %d posts (%s, tapped M5 both ends) between the %d rails (%s, drilled), %d M5 x %s with a DIN "
             "125 washer from the rails' outer faces. Square it." % (posts["post (left, right)"][0],
                                                                     MmIn(posts["post (left, right)"][1]),
                                                                     posts["rail (top, bottom)"][0],
                                                                     MmIn(posts["rail (top, bottom)"][1]),
                                                                     2 * posts["post (left, right)"][0],
                                                                     Mm(W.OpJointScrewL)),
             "Spines: each riser (%s, tapped at its back end) to its spine (%s) with an M5 x %s and washer from the "
             "spine's back face. Slide the corner brackets' T-nuts into the risers' side slots and the rails' back "
             "slots first; then %d brackets per riser on the rail's back face, spines at x %s%s."
             % (MmIn(posts["riser"][1]), MmIn(posts["spine"][1]), Mm(W.OpJointScrewL), W.OpRiserBrackets, "±",
                Mm(W.OpSpineX)),
             "Lay the frame on the bench, spines down, the ring's front slot up, and drop %d M5 roll-in T-nuts "
             "into that slot under the plate's holes. Lower the panel onto the ring, front face up (its bracket stays "
             "%s clear of the spines), and drive %d M5 x %s through the plate from the front."
             % (len(FrameScrews), Mm(W.OpSpineY - BrY0 - BrT), len(FrameScrews), Mm(W.OpFrameScrewL))],
            scale, width=46, lift={"ring": (0, 40, 0), "spines": (0, 80, 0), "kits": (0, 80, 0)})
    IsoCell(sh, Margin + w, 26.0, w, 76.0, "controls", "Fit the controls", Step5, ("ctl_rear", "ctl_front"),
            ["From the front, each operator through its %s%s hole, as the operator sees it: %s."
             % (W.Dia, Mm(W.OpHoleD), ControlWords()),
             "S2's legend plate goes under its collar: plate + legend plate is %s of the %s a collar clamps."
             % (A.Mm3(T + W.OpLegendPlate[1]), Mm(W.OpPlateMaxT)),
             "From behind, each collar nut. S2's base clamps with two angled screws whose round tips bear on the "
             "plate's back: that face stays bare round its hole, no tape or label there.",
             "Wiring: sheet 2D's list. Sizes behind the plate ASSUMED."],
            scale, width=46, lift={"ctl_front": (0, -40, 0)})
    tip = SlotTip("M4", W.OpArmScrewL, M.P("AdapterT") + M.WasherM4)
    IsoCell(sh, Margin + 2 * w, 26.0, w, 76.0, "arm", "Fit the VESA plate and tilt bracket", Step6, ("arm",),
            ["Drop %d M4 roll-in T-nuts into the spines' back slots, %d per spine, about %s apart." % (
                Use["m4 nuts"], PerSpine(), Mm(W.OpArmVesa)),
             "The VESA %s mount plate (%s) on %d M4 x %s, a %s mm washer under each: an M4 x 10 to 16 would bottom on the "
             "slot floor. Tip %s past the slot face with a plate %s thick: check it on the real plate."
             % (Mm(W.OpArmVesa), ItemNo("arm"), Use["m4 x 8"], Mm(W.OpArmScrewL), Mm(M.WasherM4), A.Mm3(round(tip[0], 2)),
                Mm(M.P("AdapterT"))),
             "The plate is the front plate of the tilt mount (PT630). The mount and how it goes on the gantry: page 7. "
             "Two people hang the panel.",
             "The cables' loops for the slide of %s: page 7. Leave spare length behind the tie there for a future gas spring "
             "arm (#438)." % Mm(M.Travel)],
            scale, width=46, lift={"arm": (0, 40, 0)})
    return sh


# ---------------------------------------------------------------- page 6: final check

def FrontView(sh, cx, cy, s):
    """The panel from the front, as the operator sees it: plate, window, the display's face (dashed) and
    lit area (dotted), the control holes and the screw holes."""
    v = Flat(sh, cx, cy, s)
    v.Box(-PW / 2, -PH / 2, PW / 2, PH / 2, fill=KindFill["plate"], opacity=0.5)
    v.Box(-BW / 2, -BH / 2, BW / 2, BH / 2, fill=KindFill["display"], opacity=0.25, dash=True)
    v.Box(-WW / 2, -WH / 2, WW / 2, WH / 2, fill="#FFFFFF")
    lw, lh = W.OpLit
    v.Box(-lw / 2, -lh / 2, lw / 2, lh / 2, dash="dot", sw=0.3)
    for n, kind, x, z in W.OpControls:
        v.Circle(x, z, W.OpHoleD, fill=O.Fill[kind], opacity=0.6)
        v.Text(x, z, n, size=1.9, dy=0.7, weight="bold")
    for x, z in CradleScrews:
        v.Circle(x, z, W.OpScrewD)
    for x, z in FrameScrews:
        v.Circle(x, z, W.OpFrameScrewD)
    v.Dim((-BW / 2, BH / 2), (-WW / 2, BH / 2), 4.0, Mm(Over[0]), size=1.8)
    v.Dim((BW / 2, BH / 2), (BW / 2, WH / 2), 3.0, Mm(Over[1]), size=1.8, horizontal=False)
    v.Text(0.0, 0.0, "window %s x %s" % (Mm(WW), Mm(WH)), size=2.0)
    v.Text(0.0, -lh / 2, "lit area, dotted", size=1.6, dy=-1.0)
    v.Text(0.0, -BH / 2, "display face, dashed", size=1.6, dy=-1.0)
    return v


def RearView(sh, cx, cy, s):
    """The panel from behind (the operator's left on the right): the housing with its fan grilles, the
    bracket's pad plate with its cut-outs, the spines, the VESA mount plate and the plugs' room."""
    v = Flat(sh, cx, cy, s)

    def B(x0, z0, x1, z1, **kw):
        v.Box(-x1, z0, -x0, z1, **kw)
    B(-PW / 2, -PH / 2, PW / 2, PH / 2, fill="#FFFFFF")
    for k, b in Frame:
        if k in ("rail (top, bottom)", "post (left, right)"):
            B(b[0], b[2], b[3], b[5], fill=KindFill["rail"], sw=0.15)
    B(-OW / 2, -OH / 2, OW / 2, OH / 2, fill=KindFill["cradle"], sw=0.15)
    B(-BW / 2, -BH / 2, BW / 2, BH / 2, fill="#BBBBBB", sw=0.15)
    B(-HW / 2, -HH / 2, HW / 2, HH / 2, fill="#DDDDDD", sw=0.2)
    rg, rc = FanCut()
    B(-BrSide / 2, -BrSide / 2, BrSide / 2, BrSide / 2, fill=KindFill["bracket"], opacity=0.8, sw=0.2)
    for x, z in W.OpFans:
        v.Circle(-x, z, 2 * rc, fill="#DDDDDD")
        v.Circle(-x, z, 2 * rg, fill="#99DDFF", opacity=0.8)
    for k, b in Frame:
        if k == "spine":
            B(b[0], b[2], b[3], b[5], fill=KindFill["rail"], opacity=0.55, sw=0.2)
    a = W.OpArmPlate[0]
    B(-a / 2, -a / 2, a / 2, a / 2, dash=True, sw=0.2)
    for sxx in (1, -1):
        for szz in (1, -1):
            v.Circle(sxx * W.OpArmVesa / 2, szz * W.OpArmVesa / 2, 3.0, fill="#000")
    for n, kind, x, z in W.OpControls:
        side, _ = W.OpRearBody[kind]
        B(x - side / 2, z - side / 2, x + side / 2, z + side / 2, fill=O.Fill["rear"], dash=True, sw=0.15)
        v.Text(-x, z, n, size=1.8, dy=0.6)
    B(PortBox[0], PortBox[2], PortBox[3], PortBox[5], dash=True, sw=0.2)
    v.Text(-(PortBox[0] + PortBox[3]) / 2, PortBox[5], "plugs (ASSUMED)", size=1.4, dy=-0.8)
    v.Text(-W.OpFans[0][0], W.OpFans[0][1], "fan", size=1.6, dy=0.6)
    v.Text(-W.OpFans[1][0], W.OpFans[1][1], "fan", size=1.6, dy=0.6)
    v.Text(0.0, -PH / 2, "operator's left", size=1.6, anchor="end", dx=PW / 2 / s, dy=3.0)
    v.Text(0.0, -PH / 2, "operator's right", size=1.6, anchor="start", dx=-PW / 2 / s, dy=3.0)
    return v


def BuildFinal():
    sh = NewSheet(6, "final check", *Changed)
    s = 3.4
    sh.Text(Margin, 26.0, "Front, as the operator sees it (1:%s)" % A.Mm3(s), size=TitleS, weight="bold")
    FrontView(sh, Margin + 4.0 + PW / 2 / s, 33.0 + PH / 2 / s, s)
    rx = Margin + 4.0 + PW / s + 12.0
    sh.Text(rx, 26.0, "Back (1:%s): fans, bracket cut-outs, spines" % A.Mm3(s), size=TitleS, weight="bold")
    RearView(sh, rx + PW / 2 / s, 33.0 + PH / 2 / s, s)
    y = 33.0 + PH / s + 10.0
    sh.Text(Margin, y, "Check before the panel goes on the machine", size=TitleS, weight="bold")
    fans = FanAir()
    rg, rc = FanCut()
    g, what = FrameClearance()
    rows = [["", "Check", "Drawing (from the layout)", "Rule"]]
    for x, z, gap, wh in fans:
        side = "operator's right" if x > 0 else "operator's left"
        rows.append(["", "Fan at x %s (%s): open, nothing on its grille" % (Mm(x), side),
                     "bracket cut-out %s%s over the grille, about %s%s" % (W.Dia, Mm(2 * rc), W.Dia, Mm(2 * rg)),
                     "grille uncovered"])
        rows.append(["", "Fan at x %s (%s): free air behind it" % (Mm(x), side),
                     "%s to the %s's front face" % (Mm(gap), wh),
                     "%s or more" % Mm(W.OpFanExhaust)])
    rows.append(["", "Bezel overlap, short sides", "%s (display %s, window %s wide)" % (Mm(Over[0]), Mm(BW), Mm(WW)),
                 "%s or more" % Mm(BezelRule())])
    rows.append(["", "Bezel overlap, long sides", "%s (display %s, window %s high)" % (Mm(Over[1]), Mm(BH), Mm(WH)),
                 "%s or more" % Mm(BezelRule())])
    rows.append(["", "Lit area inside the window", "%s all round" % Mm(W.OpWindowMargin), "no plate edge in the UI"])
    rows.append(["", "Frame clear of the controls, cradle, bracket, plugs", "%s (%s)" % (A.Mm3(round(g, 2)), what),
                 "%s or more" % Mm(W.OpFrameGap)])
    rows.append(["", "Display held: no rattle when the panel is tapped", PressShort(),
                 "shim, never force"])
    rows.append(["", "Service loop in every cable between box and panel", "free at both ends of the slide, page 7", "length: #438"])
    rows.append(["", "Every screw snug; no tape or label under S2's base", "", ""])
    y0 = y + 1.4
    lead = 2.6
    A.Table(sh, Margin, y0, [6.0, 64.0, 74.0, 32.0], rows, size=2.0, lead=lead, aligns=["l", "l", "l", "l"])
    rowH = lead + 0.9                                    # every row is one line: draw_box_assembly.Table's height
    for i in range(1, len(rows)):
        Check(sh, Margin + 1.7, y0 + i * rowH + (rowH - 2.6) / 2)
    A.Bullets(sh, 192.0, y + 2.0, [
        "Measure each free-air gap with a depth gauge from the housing's back face to the spine, inside the grille's "
        "outline. The drawing's numbers are the layout's, not measured on the panel.",
        "Air leaves sideways: keep the gaps between the spines, the risers and the ring open; no cable bundle "
        "across a grille.",
        "Section A-A (page 4) shows the free air in depth."], 38, size=SmallS)
    return sh


# ---------------------------------------------------------------- page 7: the sliding mount (#438)

MountFill = {"cut": O.Fill["cradle"], "steel": "#EE6677", "print": "#228833", "tilt": "#CCBB44", "old": OldFill,
             "screw": "#555555"}                 # Paul Tol's bright scheme


def LoopSpan(a, b):
    """Shortest and longest free length of cables a to b, to 5 mm."""
    got = [M.LoopLength(i) for i in range(a, b)]
    return "%d to %d" % (5 * math.floor(min(got) / 5), 5 * math.ceil(max(got) / 5))


def LoopLine(i):
    """The middle line of cable i from its plug to the tie, seen from the front at D = 0, for MountFront()."""
    p = [(x - 655, h - 455, r) for x, _, h, r in M.LoopPoints(i, 0.0)]
    out = [p[0][:2]]
    for (ax, ah, _), (bx, bh, r), (cx, ch, _) in zip(p, p[1:], p[2:]):
        a, c = math.hypot(ax - bx, ah - bh), math.hypot(cx - bx, ch - bh)
        u, v = ((ax - bx) / a, (ah - bh) / a), ((cx - bx) / c, (ch - bh) / c)
        if abs(u[0] * v[0] + u[1] * v[1]) > 0.5:              # no corner in this view
            continue
        for k in range(10):
            t = math.pi / 2 * k / 9
            f, g = r * (1 - math.sin(t)), r * (1 - math.cos(t))
            out.append((bx + u[0] * f + v[0] * g, bh + u[1] * f + v[1] * g))
    return out + [p[-1][:2]]


def MountFront(sh, cx, cy, s):
    """The mount from the front, the panel drawn as a dashed outline. (cx, cy) is X 655, h 455."""
    F = Flat(sh, cx, cy, s)

    def Box(x0, x1, h0, h1, **kw):
        F.Box(x0 - 655, h0 - 455, x1 - 655, h1 - 455, **kw)

    def At(x, h):
        return F.P(x - 655, h - 455)
    lo, hi = 400.0, 905.0
    post = M.A("MemberX")[1]
    Box(post, post + P20, 322, M.TopH, fill=MountFill["old"], sw=0.15)
    Box(lo, post, M.TopH - P20, M.TopH, fill=MountFill["old"], sw=0.15)
    Box(lo, post, M.MidH[0], M.MidH[1], fill=MountFill["old"], sw=0.15)
    cpx = M.A("CornerPlateX")
    F.Poly([(x - 655, h - 455) for x, h in ((cpx + 62, 330), (cpx + 40, 330), (cpx, 386), (cpx, 420), (cpx + 62, 420))],
           fill="#fff", sw=0.15)
    Box(M.StopX - 5, M.StopX + 5, M.TopH, M.TopH + 6, fill=MountFill["screw"], sw=0.1)
    # the left end, dashed
    for x in M.UpX:
        Box(x - 10 - M.Travel, x + 10 - M.Travel, M.UpH[0], M.UpH[1], dash=True, sw=0.12)
    # the mount
    for h in M.CrossH:
        Box(M.UpX[0] + 10, M.UpX[1] - 10, h - 10, h + 10, fill=MountFill["cut"], sw=0.2)
    for x in M.UpX:
        Box(x - 10, x + 10, M.UpH[0], M.UpH[1], fill=MountFill["cut"], sw=0.2)
        Box(x - M.PadS / 2, x + M.PadS / 2, M.FootH - M.PadHt / 2, M.FootH + M.PadHt / 2, fill=MountFill["steel"], sw=0.15)
        F.Circle(x - 655, M.FootH - 455, 8.5, fill=MountFill["screw"], sw=0.1)
        for h in M.CrossH:
            sx = -1 if x == M.UpX[0] else 1
            a = x + sx * 10
            Box(min(a, a + sx * 7.6), max(a, a + sx * 7.6), h - 5, h + 5, fill=MountFill["screw"], sw=0.1)
    def Loops(which):
        for i in which:
            line = LoopLine(i)
            for a, b in zip(line, line[1:]):
                F.Line(a, b, sw=0.3, color="#AA3377")
    Loops(range(len(M.Plugs), len(M.Loops)))          # these three pass behind the carrier's plate
    # the plug carrier stands in front of the uprights
    Box(M.CarX[0], M.CarX[1], M.CarLowH, M.CarLowH + M.ShelfT, fill=MountFill["print"], sw=0.15)
    for a, b in M.LegX:
        Box(a, b, M.CarLowH + M.ShelfT, M.PlateH[0], fill=MountFill["print"], sw=0.15)
    Box(M.CarX[0], M.CarX[1], M.PlateH[0], M.PlateH[1], fill=MountFill["print"], sw=0.15)
    for i, (_, _, size) in enumerate(M.Plugs):
        d, l = M.A("Plug%sD" % size), M.A("Plug%sL" % size)
        Box(M.PlugX[i] - d / 2, M.PlugX[i] + d / 2, M.PlugH, M.PlugH + l, fill="#66CCEE", sw=0.15)
        F.Text(M.PlugX[i] - 655, M.PlateH[0] + 25 - 455, str(i + 1), size=1.8)
    w = M.P("WallW") / 2
    top = M.PivotH + M.P("WallTopW")
    Box(M.PanelX - w, M.PanelX + w, top - M.P("WallH"), top, fill=MountFill["tilt"], sw=0.2, opacity=0.8)
    for h in M.CrossH:
        F.Circle(M.PanelX - 655, h - 455, 15, fill="#fff", sw=0.1)
        F.Circle(M.PanelX - 655, h - 455, 8.5, fill=MountFill["screw"], sw=0.1)
        F.Circle(M.PanelX + M.ExtraHoleX - 655, h - 455, 8.5, fill=MountFill["screw"], sw=0.1)
    c = M.PanelPoint(0, 0, 0)
    x0, h0, h1 = c[0] - PW / 2 - 655, c[2] - PH / 2 - 455, c[2] + PH / 2 - 455
    for a, b in (((x0, h0), (x0, h1)), ((x0, h0), (hi + 12 - 655, h0)), ((x0, h1), (hi + 12 - 655, h1))):
        F.Line(a, b, dash=True)
    F.Text(hi + 12 - 655, h1 - 8, "panel, to X %s" % Mm(M.PanelX + PW / 2), size=1.7, anchor="end")
    F.Dim((M.UpX[0] - M.Travel - 655, M.UpH[1] - 455), (M.UpX[0] - 655, M.UpH[1] - 455), 5.0,
          "slide %s" % Mm(M.Travel))
    F.Dim((M.UpX[0] - 655, M.UpH[1] - 455), (M.UpX[1] - 655, M.UpH[1] - 455), 5.0, "%s centers" % Mm(M.UpX[1] - M.UpX[0]))
    F.Dim((M.UpX[1] + M.ExtraHoleX - 655, M.CrossH[0] - 455), (M.UpX[1] - 655, M.CrossH[0] - 455), -8.0,
          Mm(-M.ExtraHoleX), size=1.6)
    Loops(range(len(M.Plugs)))
    Leader(sh, At(M.Loops[6][1] - 40, 475), (At(490, 0)[0], At(0, 492)[1]), "cable loops", anchor="end")
    x, y = At(M.UpX[1], M.FootH)
    Leader(sh, At(M.UpX[0], M.FootH), (At(700, 0)[0], y + 7.5), "screw 3", anchor="start")
    Leader(sh, (x, y), (x - 6, y + 7.5), "screw 4", anchor="end")
    Leader(sh, At(M.StopX, M.TopH + 5), (At(M.StopX, 0)[0] + 3, At(0, 470)[1]), "left stop, X %s" % Mm(M.StopX), anchor="start")
    Leader(sh, At(M.CarX[0], M.CarLowH + 2), (At(545, 0)[0], y + 7.5), "plug carrier, fixed; X %s to %s" % (
        Mm(M.CarX[0]), Mm(M.CarX[1])))
    F.Text(405 - 655, M.TopH - 14 - 455, "front top member", size=1.7, anchor="start")
    F.Text(405 - 655, M.MidH[0] + 6 - 455, "front middle member", size=1.7, anchor="start")


def MountSide(sh, cx, cy, s):
    """The mount from the right, its front at the left. u is Y, (cx, cy) is Y -100, h 460."""
    F = Flat(sh, cx, cy, s)

    def Box(y0, y1, h0, h1, **kw):
        F.Box(y0 + 100, h0 - 460, y1 + 100, h1 - 460, **kw)

    def At(y, h):
        return F.P(y + 100, h - 460)

    def Tilted(y0, y1, z0, z1, **kw):
        q = [M.PanelPoint(0, y, z) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))]
        F.Poly([(p[1] + 100, p[2] - 460) for p in q], **kw)
    for h in (M.TopH - P20, M.MidH[0]):
        Box(-P20, 0, h, h + P20, fill=MountFill["old"], sw=0.15)
    y0 = M.UpY[0]
    Box(M.PlateY[0], M.SeatY, M.CarLowH, M.CarLowH + M.ShelfT, fill=MountFill["print"], sw=0.15)
    Box(M.SeatY, 0, M.CarLowH, M.CarLowH + M.SeatT, fill=MountFill["print"], sw=0.15)
    Box(M.LegY[0], M.LegY[1], M.CarLowH + M.ShelfT, M.PlateH[0], fill=MountFill["print"], sw=0.15)
    Box(M.PlateY[0], M.PlateY[1], M.PlateH[0], M.PlateH[1], fill=MountFill["print"], sw=0.15)
    Box(M.PlateY[0] - 21, M.PlateY[0] - 1, M.PlugH, M.PlugH + M.A("PlugLargeL"), fill="#66CCEE", sw=0.15)
    Box(*M.UpY, *M.UpH, fill=MountFill["cut"], sw=0.2)
    for h in M.CrossH:
        Box(*M.UpY, h - 10, h + 10, sw=0.12, dash=True)
    top = M.PivotH + M.P("WallTopW")
    Box(y0 - 44, y0, top - M.P("WallH"), top, fill=MountFill["tilt"], sw=0.2, opacity=0.8)
    Tilted(82, 82 + M.P("AdapterT"), -57, 57, fill=MountFill["tilt"], sw=0.2)
    Box(M.FrontY, 0, M.TopH, M.TopH + M.AngleT, fill=MountFill["steel"], sw=0.15)
    Box(M.FrontY, M.FrontY + M.AngleT, M.TopH, M.TopH + M.AngleLeg, fill=MountFill["steel"], sw=0.15)
    Box(M.FrontY / 2 - 4.25, M.FrontY / 2 + 4.25, M.TopH + M.AngleT, M.TopH + M.AngleT + 5, fill=MountFill["screw"], sw=0.1)
    Box(y0 - M.PadT, y0, M.FootH - 9, M.FootH + 9, fill=MountFill["steel"], sw=0.15)
    Box(y0 - M.PadT - 5, y0 - M.PadT, M.FootH - 4.25, M.FootH + 4.25, fill=MountFill["screw"], sw=0.1)
    # the panel
    Tilted(-T, 0, -PH / 2, PH / 2, fill="#fff", sw=0.2)
    for z in (-1, 1):
        Tilted(0, P20, z * RailZ - P20 / 2, z * RailZ + P20 / 2, fill="#fff", sw=0.15)
        Tilted(P20, W.OpSpineY, z * RailZ - P20 / 2, z * RailZ + P20 / 2, fill="#fff", sw=0.15)
    Tilted(W.OpSpineY, W.OpSpineY + P20, -PH / 2, PH / 2, fill="#fff", sw=0.15)
    Tilted(0, HT, -OH / 2, OH / 2, sw=0.12, dash=True)
    sz = [z for n, _, x, z in W.OpControls if n == "S2"][0]
    Tilted(-34.7, -T, sz - 20, sz + 20, fill=MountFill["steel"], sw=0.15)
    F.Dim((100, M.MidH[1] - 460), (100, M.TopH - P20 - 460), 2.5, "%s" % Mm(M.MemberGap), horizontal=False, size=1.7)
    F.Dim((M.UpY[1] + 100, M.UpH[0] - 460), (M.UpY[1] + 100, M.UpH[1] - 460), 14.0, "%s" % Mm(M.UpH[1] - M.UpH[0]),
          horizontal=False, size=1.7)
    F.Text(-185 + 100, 606 - 460, "%s up" % (Mm(M.Tilt) + "°"), size=1.8)
    Leader(sh, At(M.FrontY / 2, M.TopH + 8), (At(4, 0)[0], At(0, 452)[1]), "1, 2", anchor="start")
    Leader(sh, At(y0 - 8, M.FootH), (At(-88, 0)[0], At(0, 338)[1]), "3, 4")
    Leader(sh, At(y0 - 12, 530), (At(-52, 0)[0], At(0, 590)[1]), "PT630", anchor="start")


def MountDetails(sh, x, y):
    """Sections through a hanger and through the left foot, 1:1.25."""
    s = 1.25
    # hanger: u is Y from -45 to 6, v is h from 400
    F = Flat(sh, x + 36, y + 42, s)
    F.Box(-40, 6, -20, 46, fill=MountFill["cut"], sw=0.2)
    F.Box(-20 - W.SlotDepth, 6, -20 - W.SlotLip, 46, fill="#fff", sw=0.12)
    F.Box(-20, 0, 0, 20, fill=MountFill["old"], sw=0.2)
    F.Box(-13, 20 - W.SlotDepth, -7, 20, fill="#fff", sw=0.0)
    F.Box(-15.5, 20 - W.SlotDepth, -4.5, 20 - W.SlotLip, fill="#fff", sw=0.12)
    F.Box(-20, 20, 0, 20 + M.AngleT, fill=MountFill["steel"], sw=0.2)
    F.Box(-20, 20, -20 + M.AngleT, 20 + M.AngleLeg, fill=MountFill["steel"], sw=0.2)
    kw, _, kt = M.A("KitNut")
    F.Box(-10 - kw / 2, 20 - W.SlotLip - kt, -10 + kw / 2, 20 - W.SlotLip, fill="#ddd", sw=0.15)
    F.Box(-20 - W.SlotLip - kt, 32, -20 - W.SlotLip, 42, fill="#ddd", sw=0.15)
    F.Box(-12.5, 20 + M.AngleT - 8, -7.5, 20 + M.AngleT, fill=MountFill["screw"], sw=0.1)
    F.Box(-14.25, 20 + M.AngleT, -5.75, 25 + M.AngleT, fill=MountFill["screw"], sw=0.1)
    v = 20 + M.HangerUpHole
    F.Box(-20 + M.AngleT - 8, v - 2.5, -20 + M.AngleT, v + 2.5, fill=MountFill["screw"], sw=0.1)
    F.Box(-20 + M.AngleT, v - 4.75, -20 + M.AngleT + 2.75, v + 4.75, fill=MountFill["screw"], sw=0.1)
    sh.Text(x, y, "Hanger (1:1.25)", size=2.2, weight="bold")
    F.Dim((-20, 0), (-10, 0), -3.5, "10", size=1.6)
    F.Dim((0, 20), (0, v), 3.0, Mm(M.HangerUpHole), size=1.6, horizontal=False)
    F.Text(-33, 3, "upright", size=1.5)
    F.Text(-10, 3, "top member", size=1.5)
    G = Flat(sh, x + 36, y + 71, s)
    G.Box(-20, -10, 0, 10, fill=MountFill["old"], sw=0.2)
    G.Box(-20 + W.SlotLip, -5.5, -20 + W.SlotDepth, 5.5, fill="#fff", sw=0.12)
    G.Box(-20, -3, -20 + W.SlotLip, 3, fill="#fff", sw=0.0)
    G.Box(-40, -9, -20, 14, fill=MountFill["cut"], sw=0.2)
    G.Box(-40 - M.PadT, -9, -40, 9, fill=MountFill["steel"], sw=0.2)
    lw, ll, lt = M.LongNut
    G.Box(-20 + W.SlotLip, -lw / 2, -20 + W.SlotLip + lt, lw / 2, fill=MountFill["steel"], sw=0.15)
    G.Box(-40 - M.PadT, -2.5, -15, 2.5, fill=MountFill["screw"], sw=0.1)
    G.Box(-50 , -4.25, -40 - M.PadT, 4.25, fill=MountFill["screw"], sw=0.1)
    sh.Text(x, y + 53, "Foot, left (1:1.25)", size=2.2, weight="bold")
    G.Text(-22, -14, "pad, upright, middle member with long nut", size=1.6)


def MountRows():
    where = {"Upright": "2020; %s5.5 through at %s from the bottom end; %s6.6 across at %s and %s: take both from the drilled PT630"
             % (W.Dia, Mm(M.FootH - M.UpH[0]), W.Dia, Mm(M.CrossH[0] - M.UpH[0]), Mm(round(M.CrossH[1] - M.UpH[0], 1))),
             "Crossbar": "2020; both ends tapped M6, 20 deep",
             "Hanger": "aluminum angle 1 x 1 x 1/8 in, sharp corners; one leg cut to %s; %s%s hole in it, %s5.5 in the other"
             % (Mm(M.HangerFlat), W.Dia, Mm(M.LockHole), W.Dia),
             "Pad": "steel bar %s x %s; %s5.5 in the middle" % (Mm(M.PadS), Mm(M.PadT), W.Dia),
             "Long nut": "steel bar %s x %s; tapped M5 in the middle" % (Mm(M.LongNut[0]), Mm(M.LongNut[2]))}
    rows = [["Part", "Qty", "Cut length, mm (in)", "Made from"]]
    for n, _, q, L in M.CutList:
        rows.append([n, str(q), MmIn(L), textwrap.wrap(where[n], 52)])
    rows.append(["Tilt mount", "1", "bought", ["Peerless PT630, sheet LIT-1284 (2019); drill two",
                                              "%s5.5 holes %s to the left of its own two" % (W.Dia, Mm(-M.ExtraHoleX))]])
    rows.append(["Plug carrier", "1", "print, PETG", ["13-31, lying on its left end; no supports"]])
    return rows


def MountScrewRows():
    return [["Screw or nut", "Qty", "Where"],
            ["M5 x 8", "2", "lock screws 1, 2: hanger to the top member"],
            ["M5 x 30", "2", "lock screws 3, 4: pad, upright, middle member"],
            ["M5 x 8 button", "2", "hanger to upright (3 mm key)"],
            ["M6 x 40", "4", "uprights to crossbars; washer 12 x 1.6"],
            ["M5 x 8", "2", "PT630's own holes; washer 15 x 1.2"],
            ["M5 x 8", "2", "PT630's drilled holes; washer 10 x 1"],
            ["M4 x 8, nut", "4", "PT630 to the spines (page 5); its 1 mm washer"],
            ["M5 x 10 flat", "2", "plug carrier, from below"],
            ["M5 x 6", "1", "left stop; washer 10 x 1"],
            ["M5 kit nut", "9", "slid in from the ends: steps 1 and 3"],
            ["M5 drop-in nut", "3", "top member's top slot: step 2"],
            ["Strap", "4", "plugs; slots %s x %s" % (Mm(M.StrapW), Mm(M.StrapH))]]


def BuildMount():
    sh = NewSheet(7, "sliding mount", "#438", "2026-12-27", "build_panel_mount.py")
    s = 3.7
    sh.Text(Margin, 25.0, "Front, panel at the right end, D = 0 (1:%s)" % s, size=TitleS, weight="bold")
    MountFront(sh, Margin + 70.0, 71.0, s)
    sh.Text(157.0, 25.0, "From the right (1:%s)" % s, size=TitleS, weight="bold")
    MountSide(sh, 185.0, 71.0, s)
    MountDetails(sh, 224.0, 27.0)
    y = 116.0
    sh.Text(Margin, y, "Parts: NOT FOR CUTTING yet", size=TitleS, weight="bold")
    yb = A.Table(sh, Margin, y + 1.6, [17.0, 7.0, 21.0, 57.0], MountRows(), size=1.95, lead=2.5, aligns=["l", "r", "l", "l"])
    yb = NoteBox(sh, Margin, yb + 2.0, 102.0, "READ BEFORE CUTTING", [
        "Front middle member raised to h %s to %s: today it is lower. Set the gap between the two front members to %s, "
        "%s%s, with a block." % (Mm(M.MidH[0]), Mm(M.MidH[1]), Mm(M.MemberGap), "±", M.GapPlay),
        "Anything on the front top member between X 420 and 830. Bench height above the floor.",
        "ASSUMED: PT630 sizes scaled from its sheet, plugs, light, corner plate, nuts, torques. All in the _checks.txt "
        "file of 13-30.",
        "Tighten M5 to %s Nm, M4 to 1, M6 to 5 (ASSUMED)." % Mm(M.A("Torque"))], size=2.0)
    x2 = 115.0
    sh.Text(x2, y, "Screws (socket head if not named)", size=TitleS, weight="bold")
    yc = A.Table(sh, x2, y + 1.6, [20.0, 6.0, 48.0], MountScrewRows(), size=1.95, lead=2.5, aligns=["l", "r", "l"])
    NoteBox(sh, x2, yc + 2.0, 74.0, "TO SLIDE THE PANEL: one 4 mm hex key", [
        "Machine off. Head parked at the rear. A second person holds the panel.",
        "Use a long 4 mm hex key, no screwdriver with a thick shank: the plugs are just above it at screws 3 and 4.",
        "Loosen screws 1 to 4 by one turn. Take none out: the panel then still hangs on the top member and leans a "
        "little forward.",
        "Slide. D is the way from the right end. Tighten all four to %s Nm." % Mm(M.A("Torque")),
        "The key reaches screws 3 and 4 at D = %s. Elsewhere a cable or a leg of the carrier is in front: push the cable aside "
        "or slide on." % ", ".join("%d to %d" % f for f in M.KeyFree()),
        "Tilt the panel only at the right end.",
        "Back to the right end before a storage tower is swapped."], size=2.0)
    x3 = 192.0
    sh.Text(x3, y, "Order of assembly", size=TitleS, weight="bold")
    face = M.UpX[0] - P20 / 2                    # the left upright's left face at D = 0
    pull, pullH = M.TestPull()
    steps = [
        "Middle member off. Slide in from its end: the long nut and one kit nut (front slot), two kit nuts (bottom slot). Refit "
        "it, gap %s." % Mm(M.MemberGap),
        "Three drop-in nuts into the top member's top slot. They sit loose until tight: hold them in line through the hole.",
        "Drill the PT630's wall plate first. Its real holes set the uprights' cross holes. Kit nuts: back slot of each upright 1, "
        "front slot of the right upright 2, of each crossbar 1. Join and square it.",
        "Hangers on the uprights' backs, underside %s above the bottom end." % Mm(M.TopH - M.UpH[0]),
        "PT630's wall plate, without its front plate, on the right upright and the crossbars.",
        "Hang the frame on the top member. Push screws 1 and 2 back to pass the button heads. Pads under 3 and 4.",
        "D = 0: right upright %s from the frame's corner plate. From the left upright's left face there: middle of the left stop "
        "%s to the left, left end of the plug carrier %s to the left. Carrier screws stay sunk."
        % (Mm(round(M.A("CornerPlateX") - M.UpX[1] - P20 / 2, 1)), Mm(face - M.StopX), Mm(face - M.CarX[0])),
        "Test without the panel: pull %s N straight back at h %s on the left upright. The foot nut must not move." % (Mm(pull), Mm(pullH)),
        "Front plate on the spines (page 5). Two people hang the panel. Tilt it up to its end (%s%s, no reserve), lock the handle."
        % (Mm(M.Tilt), "°"),
        "Plugs, with straps: 1 light 24 V, 2 light signals, 3 E-stop loop, 4 the 5 V feed. USB and the screen's lead go "
        "through the notch behind them. Lay every cable in a loop as drawn and tie it to the high crossbar, %s right of the left "
        "upright's middle. Plug to tie %s; shelf to tie, for the three others, %s. The clip for the tie is not designed. No cable may move forward. Try it at both ends."
        % (Mm(M.TieX - M.UpX[0]), LoopSpan(0, 4), LoopSpan(4, 7))]
    yy = y + 4.6
    for i, t in enumerate(steps):
        lines = textwrap.wrap(t, 71)
        sh.Text(x3, yy, "%d" % (i + 1), size=2.0, weight="bold")
        sh.Lines(x3 + 4.0, yy, lines, size=2.0, lead=2.6)
        yy += len(lines) * 2.6 + 0.9
    return sh


def Build():
    with PanelView():
        return [BuildExploded(), BuildTables(), BuildSteps12(), BuildStep3(), BuildSteps456(), BuildFinal(),
                BuildMount()]


def SvgName(page):
    return "operator_panel_assembly_%d_letter.svg" % page


Titles = ["exploded view", "parts and fasteners", "cradle and display", "bracket (step 3)", "frame, controls and mount",
          "final check", "sliding mount"]


def CheckPdf(pdf):
    """Read the PDF back with PyMuPDF: page count and size, each page's marker and title, every item, every 2020
    length with its inches, the fan gaps, the bezel overlaps and the ASSUMED and OPEN boxes."""
    import pymupdf
    doc = pymupdf.open(pdf)
    if doc.page_count != Pages:
        raise ValueError("%s has %d pages, %d expected" % (pdf, doc.page_count, Pages))
    for i, p in enumerate(doc):
        if abs(p.rect.width - 792) > 1 or abs(p.rect.height - 612) > 1:
            raise ValueError("page %d is %.0f x %.0f pt, not Letter landscape" % (i + 1, p.rect.width, p.rect.height))
        text = p.get_text()
        for want in ("Page %d of %d" % (i + 1, Pages), Titles[i]):
            if want not in text:
                raise ValueError("page %d of %s does not read back %r" % (i + 1, pdf, want))
    t1, t2, t6 = doc[0].get_text(), doc[1].get_text(), doc[5].get_text()
    for _, _, lab in Items:
        if lab not in t1:
            raise ValueError("page 1's key does not read back %r" % lab)
    for nm, n, L in FrameCuts:
        if "%s (%s)" % (Mm(L), W.Inch32(L)) not in t2:
            raise ValueError("page 2 does not read back %s's %s mm (%s in)" % (nm, Mm(L), W.Inch32(L)))
    for want in ("ASSUMED", "OPEN", O.PrintFiles["Bracket"], O.PrintFiles["CradleLeft"], O.PrintFiles["CradleRight"]):
        if want not in t2.replace("\n", ""):
            raise ValueError("page 2 does not read back %r" % want)
    for x, z, gap, what in FanAir():
        if "%s to the %s" % (Mm(gap), what) not in t6:
            raise ValueError("page 6 does not read back the fan gap %s" % Mm(gap))
    for o in Over:
        if "%s (display" % Mm(o) not in t6:
            raise ValueError("page 6 does not read back the bezel overlap %s" % Mm(o))
    if "#438" not in doc[4].get_text() or "#438" not in t6 or "#438" not in t2:
        raise ValueError("pages 2, 5 and 6 do not read back the mount's issue, #438")
    t7 = doc[6].get_text()
    for n, _, _, L in M.CutList:
        if "%s (%s)" % (Mm(L), W.Inch32(L)) not in t7:
            raise ValueError("page 7 does not read back the %s's %s mm" % (n, Mm(L)))
    for want in ("NOT FOR CUTTING", "Machine off", "one turn", "right end before", "%s Nm" % Mm(M.A("Torque"))):
        if want not in t7:
            raise ValueError("page 7 does not read back %r" % want)
    return doc.page_count


def Main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    outDir = args[0] if args else os.path.join(os.path.dirname(Here), "docs", "wiring")
    os.makedirs(outDir, exist_ok=True)
    svgs = []
    for i, sh in enumerate(Build()):
        path = os.path.join(outDir, SvgName(i + 1))
        text = sh.Svg()
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        svgs.append(text)
        print("wrote", path)
    for x, z, gap, what in FanAir():
        print("fan at (%s, %s): %s mm of free air to the %s" % (Mm(x), Mm(z), Mm(gap), what))
    print("bezel overlap %s (short sides), %s (long sides); frame clearance %s (%s)"
          % (Mm(Over[0]), Mm(Over[1]), A.Mm3(round(FrameClearance()[0], 2)), FrameClearance()[1]))
    if "--pdf" in sys.argv:
        pdf = os.path.join(outDir, "operator_panel_assembly_letter.pdf")
        A.MakePdf(svgs, pdf)
        print("wrote %s: %d pages read back with PyMuPDF" % (pdf, CheckPdf(pdf)))


if __name__ == "__main__":
    Main()
