"""Draw the control box assembly drawing (issue #408): the 2020 frame, the plates, the DIN rails and the
panels, step by step, and the box's fit in the gantry (issue #350, ADR-0036).

Every number comes from tools/draw_wiring.py (imported, never changed) and tools/build_box_model.py
(imported without FreeCAD: its frame, bracket and gantry member functions are pure geometry once its
one Part call, BracketSolid, is swapped for one that returns the bracket's corner and axes). Nothing
here retypes a dimension: the feet (FootH, FootScrew), the lid screw (LidScrew), the trimmed lower front
and back panels (LowerTrim, LowEndScrewZ), the right mount (RightMidTopH, MountBrackets(), MountSpacer(),
MountSpacerBoxes(), MountPanelScrew()), the lift (LiftL) and the measured gap between the lower members
(LowerGapResidual) are draw_wiring.py's named constants and functions.

Writes six US Letter landscape pages to docs/wiring (box_assembly_1_letter.svg to
box_assembly_6_letter.svg) and, with --pdf, prints them through headless Edge into
box_assembly_letter.pdf and reads the PDF's text back with PyMuPDF (CheckPdf).

    python tools/draw_box_assembly.py --pdf

Coordinates are the generator's: x front to back (the frame's front face at x = 0), y left to right,
z up from the base plate's underside.
"""

import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import types

Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)
import draw_wiring as W  # noqa: E402


def LoadBoxModel():
    """tools/build_box_model.py with FreeCAD and Part stubbed out for the import, so its frame
    functions (Posts, RingRails, Brackets, MountBracketSolids, GantryRails, PanelThick) run in plain
    Python. BracketSolid is the only one of them that calls Part; it is replaced by one that returns
    its arguments (inside corner, leg directions, width direction)."""
    stubs = []
    for name in ("FreeCAD", "Part"):
        if name not in sys.modules:
            m = types.ModuleType(name)
            if name == "FreeCAD":
                m.Vector = lambda *a: tuple(a)
                m.GuiUp = False
            sys.modules[name] = m
            stubs.append(name)
    try:
        import build_box_model as B
    finally:
        for name in stubs:
            del sys.modules[name]
    B.BracketSolid = lambda p, a, b, w: (p, a, b, w)
    return B


B = LoadBoxModel()

PaperW, PaperH = 279.4, 215.9      # US Letter, landscape
Margin = 8.0
Pages = 6
SheetNo = 7                        # sheets 1 to 6 are draw_wiring.py's
Drawn = "2026-12-23"

# Paul Tol colors. New parts in a step: Tol light blue; parts already placed: Tol light grey. The
# exploded view sorts the parts into kinds, each a Tol light (or vibrant grey) fill.
NewFill = "#77AADD"                # Tol light, light blue
OldFill = "#DDDDDD"                # Tol light, light grey
KindFill = {"rail": "#DDDDDD", "bracket": "#EE8866", "plate": "#BBBBBB", "acrylic": "#99DDFF",
            "aluminum": "#BBBBBB", "stud": "#555555", "din": "#44BB99", "shim": "#EEDD88",
            "member": "#BBBBBB", "foot": "#555555"}
ShadeRight, ShadeFront = 0.14, 0.30   # black overlay on a box's right and front faces; the top is plain
AcrylicOpacity = 0.35
TextS, SmallS, TitleS, BalloonR = 2.4, 2.15, 2.9, 2.7

# ---------------------------------------------------------------- the parts, from the generators

Cut = {nm: (n, L, ends) for nm, n, L, ends in W.CutPieces()}
CutNames = [nm for nm, _, _, _ in W.CutPieces()]
PanelRows = W.EnclosurePanels()
PanelNames = [r[0] for r in PanelRows]


def ItemTable():
    """[(item, key, label)]: the balloon numbers, in the order of the parts table. The 2020 pieces as
    CutPieces() names them, the two plates, the panels as EnclosurePanels() names them, the brackets,
    studs, DIN rails and the shims."""
    keys = ([("cut", nm) for nm in CutNames] + [("plate", "base"), ("plate", "upper")]
            + [("panel", nm) for nm in PanelNames]
            + [("bracket", None), ("stud", None), ("din", None), ("shim", None), ("foot", None)])
    out = []
    for i, k in enumerate(keys):
        kind, nm = k
        label = {"cut": nm, "plate": "%s plate" % (nm or "").capitalize(), "panel": nm,
                 "bracket": "Corner bracket, cast", "stud": "Locating stud, %s x %s rod" % (W.PostThread, W.Mm(W.StudL)),
                 "din": "DIN rail, as cut", "shim": "Spacer, right mount bracket",
                 "foot": "Rubber foot"}[kind]
        out.append((i + 1, k, label))
    return out


Items = ItemTable()
ItemOf = {k: i for i, k, _ in Items}


def CutItem(group, name):
    """Item number of a 2020 piece from build_box_model's ring and post names."""
    if group == "lower posts":
        return ItemOf[("cut", "Lower post")]
    if group == "upper posts":
        return ItemOf[("cut", "Upper post")]
    if name.startswith("short"):
        return ItemOf[("cut", "Ring rail, short")]
    return ItemOf[("cut", "Bottom ring, long" if group == "bottom ring" else "Mid and lid ring, long")]


def BracketBoxes(p, a, b, w):
    """A cast corner bracket (build_box_model.BracketSolid's L) as two boxes: the leg along a, BracketLegT
    thick along b, and the leg along b, starting past the first so the two do not overlap."""
    L, t, hw = W.Frame, W.BracketLegT, B.BracketW / 2

    def Span(s0, s1, u0, u1):
        pts = [[p[k] + a[k] * s + b[k] * u + w[k] * v for k in range(3)]
               for s in (s0, s1) for u in (u0, u1) for v in (-hw, hw)]
        return tuple(min(q[k] for q in pts) for k in range(3)) + tuple(max(q[k] for q in pts) for k in range(3))

    return [Span(0, L, 0, t), Span(0, t, t, L)]


def PanelBox(name):
    """The panel's box: it lies on its wall's outer face (build_box_model.PanelFrame), PanelThick thick."""
    wall, z0 = W.PanelWall[name]
    _, _, wd, h, _, _ = W.PanelSpec(name)
    t = B.PanelThick(name)
    D, Wd = W.BoxD, W.BoxW
    if wall == "left":
        return (0.0, -t, z0, D, 0.0, z0 + h)
    if wall == "right":
        return (0.0, Wd, z0, D, Wd + t, z0 + h)
    if wall == "front":
        return (-t, 0.0, z0, 0.0, Wd, z0 + h)
    if wall == "back":
        return (D, 0.0, z0, D + t, Wd, z0 + h)
    return (0.0, 0.0, W.BoxH, D, Wd, W.BoxH + t)


def DinRails():
    """[(deck, name, piece id, length as cut, rail dict)]: every drawn DIN rail (UpperRails, LowerRails,
    grown to the cut plan) with its piece in DinCutPlan."""
    piece = {(deck, nm): (rid, L) for rid, _, pieces in W.DinCutPlan for deck, nm, L in pieces}
    out = []
    for deck, rails in (("lower", W.LowerRails()), ("upper", W.UpperRails())):
        for nm, r in rails.items():
            rid, L = piece[(deck, nm)]
            out.append((deck, nm, rid, L, r))
    return out


def DinBox(deck, r):
    """The rail's box as DeckSolids() draws it (its plan box, matched by deck and block), on its deck."""
    floor = W.LoDeck if deck == "lower" else W.UpDeck
    hits = [s["box"] for s in W.DeckSolids() if s["deck"] == deck and s["kind"] == "rail" and s["block"] == r["block"]]
    if len(hits) != 1:
        raise ValueError("DeckSolids() has %d %s rails of block %s" % (len(hits), deck, r["block"]))
    x0, y0, x1, y1 = hits[0]
    return (x0, y0, floor, x1, y1, floor + W.DinRailH)


DinScrew = "%s x %d" % W.ThroughScrews[0][1:3]   # the DIN rail screw, as sheet 4 and NutFits() check it
DinThread = W.ThroughScrews[0][1]


def DinScrews(L):
    """DIN rail screws (DinScrew) for one DIN rail: one per 150 mm, 2 at least, as BomRows() counts them; the
    total is checked against the BoM's own line (Checks)."""
    return max(2, 1 + math.ceil(L / 150.0))


def StudBox(x, y):
    """A locating stud, drawn square at its diameter: StudLow into the lower post top, up through the mid
    ring and the upper plate into the upper post's socket."""
    z0, r = W.MidF0 - W.StudLow, float(W.PostThread[1:]) / 2
    return (x - r, y - r, z0, x + r, y + r, z0 + W.StudL)


def Parts():
    """[dict(group, item, kind, box, label)]: every part the steps place, grouped by when it goes on."""
    out = []

    def Add(group, item, kind, box, label):
        out.append(dict(group=group, item=item, kind=kind, box=tuple(box), label=label))

    for name, box in B.Posts(W.LoDeck, W.MidF0):
        Add("posts_low", CutItem("lower posts", name), "rail", box, "lower post, " + name)
    for name, box in B.RingRails(W.LoDeck, False):
        Add("ring_bottom", CutItem("bottom ring", name), "rail", box, "bottom ring, " + name)
    for name, box in B.RingRails(W.MidF0, True):
        Add("ring_mid", CutItem("mid ring", name), "rail", box, "mid ring, " + name)
    for name, box in B.Posts(W.UpDeck, W.TopIn):
        Add("posts_up", CutItem("upper posts", name), "rail", box, "upper post, " + name)
    for name, box in B.RingRails(W.TopIn, True):
        Add("ring_lid", CutItem("lid ring", name), "rail", box, "lid ring, " + name)
    group = {"bottom ring to lower post": "br_bottom", "lower post to mid ring": "br_joint",
             "upper post on the upper plate": "br_up", "mid ring corner": "br_mid",
             "lid ring corner": "br_lid"}
    for kit, label, (p, a, b, w) in B.Brackets():
        for box in BracketBoxes(p, a, b, w):
            Add(group[kit], ItemOf[("bracket", None)], "bracket", box, label)
    for label, (p, a, b, w) in B.MountBracketSolids():
        for box in BracketBoxes(p, a, b, w):
            Add("mount", ItemOf[("bracket", None)], "bracket", box, label)
    for wall, u, box in W.MountSpacerBoxes():
        Add("mount", ItemOf[("shim", None)], "shim", box, "mount spacer, %s, u %s" % (wall, W.Mm(u)))
    r = W.FootD / 2
    for x, y in W.FootCentres:
        Add("feet", ItemOf[("foot", None)], "foot", (x - r, y - r, -W.FootH, x + r, y + r, 0.0), "rubber foot")
    for kind, z0, t in (("base", 0.0, W.BasePlateT), ("upper", W.UpPlate0, W.UpPlateT)):
        outline = W.PlateGeom(kind)[0]
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        Add({"base": "plate_base", "upper": "plate_up"}[kind], ItemOf[("plate", kind)], "plate",
            (min(xs), min(ys), z0, max(xs), max(ys), z0 + t), kind + " plate")
    for x, y in W.PostCentres:
        Add("studs", ItemOf[("stud", None)], "stud", StudBox(x, y), "locating stud")
    for deck, nm, rid, L, r in DinRails():
        Add("din_" + deck, ItemOf[("din", None)], "din", DinBox(deck, r), "%s %s %s" % (rid, nm, W.Mm(L)))
    for name in PanelNames:
        wall, z0 = W.PanelWall[name]
        grp = "panel_top" if wall == "top" else "panels_low" if W.IsLower(name) else "panels_up"
        Add(grp, ItemOf[("panel", name)], W.PanelSpec(name)[4], PanelBox(name), name)
    return out


AllParts = Parts()
Groups = set(p["group"] for p in AllParts)


def ItemNo(kind, name=None):
    """The balloon number of an item, as text, for the notes."""
    return str(ItemOf[(kind, name)])


# ---------------------------------------------------------------- isometric scene

Sq2, Sq6 = math.sqrt(2.0), math.sqrt(6.0)
ViewDir = (-1.0, 1.0, 1.0)         # toward the viewer: from the front, the right and above


def Iso(p):
    """(right, down) in real mm on the picture plane, seen from the front right, above."""
    x, y, z = p
    return ((x + y) / Sq2, -(x - y + 2.0 * z) / Sq6)


def Corners(box):
    x0, y0, z0, x1, y1, z1 = box
    return [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]


def Hull(pts):
    """Convex hull, counter-clockwise (monotone chain)."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def Cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and Cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and Cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def InConvex(pt, poly, inset=0.0):
    """Is pt inside the convex polygon (counter-clockwise), at least inset from every edge?"""
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(ex, ey) or 1.0
        if (ex * (pt[1] - a[1]) - ey * (pt[0] - a[0])) / ln < inset:
            return False
    return True


def HullsOverlap(p, q, tol=1e-6):
    """Do two convex polygons share area? Separating-axis test on every edge normal of both."""
    for poly in (p, q):
        n = len(poly)
        for i in range(n):
            ax, ay = poly[(i + 1) % n][1] - poly[i][1], poly[i][0] - poly[(i + 1) % n][0]
            pa = [ax * x + ay * y for x, y in p]
            qa = [ax * x + ay * y for x, y in q]
            if max(pa) <= min(qa) + tol or max(qa) <= min(pa) + tol:
                return False
    return True


class Scene:
    """Axis-aligned boxes drawn in isometric with the painter's algorithm. Two boxes that do not overlap
    have a plane between them along one axis, and the one on the viewer's side of it is drawn later; the
    pairs whose outlines overlap on paper are sorted that way (a topological sort, nearest centroid last
    where the order is free)."""

    def __init__(self):
        self.Boxes = []

    def Add(self, box, fill, item=None, opacity=1.0, bold=False, rail=False, label=""):
        self.Boxes.append(dict(box=box, fill=fill, item=item, opacity=opacity, bold=bold, rail=rail,
                               label=label, hull=Hull([Iso(p) for p in Corners(box)])))

    def Order(self):
        n = len(self.Boxes)
        bb = []
        for b in self.Boxes:
            xs, ys = [p[0] for p in b["hull"]], [p[1] for p in b["hull"]]
            bb.append((min(xs), min(ys), max(xs), max(ys)))
        after = [set() for _ in range(n)]
        indeg = [0] * n
        eps = 1e-6
        for i in range(n):
            a = self.Boxes[i]["box"]
            for j in range(i + 1, n):
                if bb[i][2] <= bb[j][0] or bb[j][2] <= bb[i][0] or bb[i][3] <= bb[j][1] or bb[j][3] <= bb[i][1]:
                    continue
                if not HullsOverlap(self.Boxes[i]["hull"], self.Boxes[j]["hull"]):
                    continue          # side by side on paper: no order between them, so no false cycle
                b = self.Boxes[j]["box"]
                first = None
                for k in range(3):
                    if a[k + 3] <= b[k] + eps:        # a below b along k
                        first = (i, j) if ViewDir[k] > 0 else (j, i)
                        break
                    if b[k + 3] <= a[k] + eps:
                        first = (j, i) if ViewDir[k] > 0 else (i, j)
                        break
                if first and first[1] not in after[first[0]]:
                    after[first[0]].add(first[1])
                    indeg[first[1]] += 1
        depth = [sum(ViewDir[k] * (b["box"][k] + b["box"][k + 3]) / 2 for k in range(3)) for b in self.Boxes]
        done, order = [False] * n, []
        while len(order) < n:
            free = [i for i in range(n) if not done[i] and indeg[i] == 0]
            if not free:                              # a cycle: take the farthest box
                free = [min((i for i in range(n) if not done[i]), key=lambda i: depth[i])]
            i = min(free, key=lambda i: depth[i])
            done[i] = True
            order.append(i)
            for j in after[i]:
                indeg[j] -= 1
        return order

    def Extent(self):
        pts = [p for b in self.Boxes for p in b["hull"]]
        return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))

    def Draw(self, sh, cx, cy, scale):
        """Draw with the picture's centre at paper (cx, cy); scale is real mm per paper mm. Returns a
        function from a real point to paper and the paint order."""
        x0, y0, x1, y1 = self.Extent()
        ox, oy = cx - (x0 + x1) / 2 / scale, cy - (y0 + y1) / 2 / scale

        def P(p):
            u, v = Iso(p)
            return (ox + u / scale, oy + v / scale)

        order = self.Order()
        for i in order:
            b = self.Boxes[i]
            x0_, y0_, z0_, x1_, y1_, z1_ = b["box"]
            faces = [("top", [(x0_, y0_, z1_), (x0_, y1_, z1_), (x1_, y1_, z1_), (x1_, y0_, z1_)], 0.0),
                     ("right", [(x0_, y1_, z0_), (x1_, y1_, z0_), (x1_, y1_, z1_), (x0_, y1_, z1_)], ShadeRight),
                     ("front", [(x0_, y0_, z0_), (x0_, y1_, z0_), (x0_, y1_, z1_), (x0_, y0_, z1_)], ShadeFront)]
            sw = 0.2 if b["bold"] else 0.1
            for _, pts, shade in faces:
                d = "M" + " L".join("%s %s" % (W.Fmt(P(p)[0]), W.Fmt(P(p)[1])) for p in pts) + " Z"
                sh.Add('<path d="%s" style="fill:%s;fill-opacity:%s" stroke="#000" stroke-width="%s" '
                       'stroke-linejoin="round"/>' % (d, b["fill"], W.Fmt(b["opacity"]), W.Fmt(sw)))
                if shade:
                    sh.Add('<path d="%s" style="fill:#000;fill-opacity:%s" stroke="none"/>'
                           % (d, W.Fmt(shade * b["opacity"])))
            if b["rail"]:
                self.SlotLines(sh, b["box"], P)
        return P, order

    @staticmethod
    def SlotLines(sh, box, P):
        """The 6 mm slot of a 2020 rail on each visible long face, as two thin lines."""
        ext = [box[k + 3] - box[k] for k in range(3)]
        k = ext.index(max(ext))
        lo, hi = W.Frame / 2 - W.SlotOpen / 2, W.Frame / 2 + W.SlotOpen / 2
        x0, y0, z0, x1, y1, z1 = box
        segs = []
        for off in (lo, hi):
            if k == 0:      # along x: top face (z1) and right face (y1)
                segs += [((x0, y0 + off, z1), (x1, y0 + off, z1)), ((x0, y1, z0 + off), (x1, y1, z0 + off))]
            elif k == 1:    # along y: top face and front face (x0)
                segs += [((x0 + off, y0, z1), (x0 + off, y1, z1)), ((x0, y0, z0 + off), (x0, y1, z0 + off))]
            else:           # along z: front face and right face
                segs += [((x0, y0 + off, z0), (x0, y0 + off, z1)), ((x0 + off, y1, z0), (x0 + off, y1, z1))]
        for a, b in segs:
            pa, pb = P(a), P(b)
            sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#555" stroke-width="0.07"/>'
                   % (W.Fmt(pa[0]), W.Fmt(pa[1]), W.Fmt(pb[0]), W.Fmt(pb[1])))

    def Anchor(self, i, order, P, scale):
        """A paper point on box i that no box drawn after it covers (translucent ones aside): the centre
        of a visible face, or a point along a long one. None if every candidate is covered."""
        b = self.Boxes[i]
        x0, y0, z0, x1, y1, z1 = b["box"]
        later = [self.Boxes[j] for j in order[order.index(i) + 1:] if self.Boxes[j]["opacity"] >= 0.99]
        cands = []
        for f in (0.5, 0.3, 0.7, 0.15, 0.85):
            mx, my, mz = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, z0 + (z1 - z0) * f
            cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
            cands += [(mx, cy, z1), (cx, my, z1), (x0, my, cz), (x0, cy, mz), (mx, y1, cz), (cx, y1, mz)]
        for clear in (-2.0, 0.6):     # first a point 2 paper mm clear of anything in front, then any visible one
            for p in cands:
                u = Iso(p)
                if not any(InConvex(u, o["hull"], inset=clear * scale) for o in later):
                    return P(p)
        return None


def PlaceBalloons(sh, anchors, xl, xr, ytop, ybot, r=BalloonR):
    """anchors: [(text, (x, y))]. Balloons in two columns, at paper x xl (anchors left of the middle)
    and xr, each column sorted by the anchors' heights and spread so no two touch, with leaders."""
    mid = (xl + xr) / 2
    gap = 2 * r + 0.8
    for side, xc in (("l", xl), ("r", xr)):
        col = sorted([a for a in anchors if (a[1][0] < mid) == (side == "l")], key=lambda a: a[1][1])
        ys = [min(max(a[1][1], ytop + r), ybot - r) for a in col]
        for k in range(1, len(ys)):
            ys[k] = max(ys[k], ys[k - 1] + gap)
        if ys and ys[-1] > ybot - r:
            ys[-1] = ybot - r
            for k in range(len(ys) - 2, -1, -1):
                ys[k] = min(ys[k], ys[k + 1] - gap)
        for (text, (ax, ay)), y in zip(col, ys):
            ex = xc + (r if side == "l" else -r)
            sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width="0.15"/>'
                   % (W.Fmt(ex), W.Fmt(y), W.Fmt(ax), W.Fmt(ay)))
            sh.Add('<circle cx="%s" cy="%s" r="0.45" fill="#000"/>' % (W.Fmt(ax), W.Fmt(ay)))
            sh.Add('<circle cx="%s" cy="%s" r="%s" fill="#fff" stroke="#000" stroke-width="0.25"/>'
                   % (W.Fmt(xc), W.Fmt(y), W.Fmt(r)))
            sh.Text(xc, y + 0.95, text, size=2.6 if len(text) < 3 else 2.2, anchor="middle", weight="bold")


# ---------------------------------------------------------------- page furniture

def NewSheet(page, title):
    sh = W.Sheet("RMR control box assembly, page %d of %d" % (page, Pages), size=(PaperW, PaperH))
    sh.Rect(Margin / 2, Margin / 2, PaperW - Margin, PaperH - Margin, "frame")
    sh.Text(Margin, Margin + 6.2, "RMR control box assembly: " + title, size=4.4, weight="bold")
    sh.Wire([(Margin / 2, PaperH - 13.5), (PaperW - Margin / 2, PaperH - 13.5)], "zl")
    sh.Text(Margin, PaperH - 8.4, "Sheet %d, box assembly. US Letter, landscape, print at 100 %%. Millimetres, "
            "inches in brackets where the shop works in inches. Drawn %s, issues #408, #350, #527, #546 and #571, "
            "from tools/draw_box_assembly.py (numbers: draw_wiring.py, build_box_model.py)."
            % (SheetNo, Drawn), size=2.0)
    sh.Text(PaperW - Margin, PaperH - 8.2, "Page %d of %d" % (page, Pages), size=3.2, anchor="end", weight="bold")
    return sh


def Para(sh, x, y, text, width, size=TextS, lead=None, **kw):
    """Wrapped text from paper y; returns the y under it. width in characters."""
    lead = lead or size * 1.28
    lines = textwrap.wrap(text, width)
    sh.Lines(x, y, lines, size=size, lead=lead, **kw)
    return y + lead * len(lines)


def Bullets(sh, x, y, items, width, size=TextS, lead=None):
    lead = lead or size * 1.28
    for it in items:
        lines = textwrap.wrap(it, width - 2)
        sh.Text(x, y, "-", size=size)
        sh.Lines(x + 2.0, y, lines, size=size, lead=lead)
        y += lead * len(lines) + 0.5
    return y


def Table(sh, x, y, widths, rows, size=SmallS, lead=None, head=True, aligns=None):
    """A ruled table; returns the y under it. Cells may be lists of lines."""
    lead = lead or size * 1.3
    w = sum(widths)
    aligns = aligns or ["l"] * len(widths)
    sh.Wire([(x, y), (x + w, y)], "zl")
    for i, row in enumerate(rows):
        cells = [c if isinstance(c, list) else [c] for c in row]
        h = max(len(c) for c in cells) * lead + 0.9
        cx = x
        for wd, cell, al in zip(widths, cells, aligns):
            for k, s in enumerate(cell):
                tx = cx + wd - 0.8 if al == "r" else cx + 0.8
                sh.Text(tx, y + lead * (k + 1) - 0.35, s, size=size, anchor="end" if al == "r" else "start",
                        weight="bold" if (head and i == 0) else "normal")
            cx += wd
        y += h
        sh.Wire([(x, y), (x + w, y)], "zl" if (head and i == 0) or i == len(rows) - 1 else "sg")
    return y


def Mm3(v):
    """v to 0.0001, trailing zeros dropped: the sheet thicknesses (1/8 in = 3.175, 1/16 in = 1.5875)."""
    t = ("%.4f" % (v + 1e-9)).rstrip("0")
    return t[:-1] if t.endswith(".") else t


def FootText():
    """'12.95 (0.51 in)': the feet's height to 0.01 mm and 0.01 in. MmIn() rounds to 1/32 in, which turns
    0.51 in into 1/2."""
    return "%s (%s in)" % (Mm3(round(W.FootH, 2)), Mm3(round(W.FootH / 25.4, 2)))


def MmIn(v):
    """'457 (18)': millimetres, then inches to the nearest 1/32 (sheet 6's Inch32)."""
    return "%s (%s)" % (W.Mm(v), W.Inch32(v))


# ---------------------------------------------------------------- checks and sheet 4's screw text

def SheetFourScrews():
    """{'lid': ..., 'foot': ...}: draw_wiring.py's LidScrew and FootScrew as sheet text (#350); the foot
    screw reads 'M5 (length owed)' until a foot is calipered (FootStack)."""
    return {"lid": W.ScrewName(W.LidScrew), "foot": W.ScrewName(W.FootScrew)}


def Checks():
    """Run the generator's own checks first, and hold this sheet's counts to the BoM's."""
    fits = W.ScrewFits()
    if fits[0][0] != "base plate to bottom ring, from below":
        raise ValueError("ScrewFits() no longer starts with the base plate's ring screw")
    W.PanelChecks()
    W.GantryChecks()
    W.DinPlanChecks()
    bom = {r[3]: r for r in W.BomRows()}
    if len(B.Brackets()) != W.FrameBrackets or len(B.MountBracketSolids()) != len(W.MountBrackets()):
        raise ValueError("build_box_model draws %d frame and %d mount brackets, draw_wiring counts %d and %d"
                         % (len(B.Brackets()), len(B.MountBracketSolids()), W.FrameBrackets, len(W.MountBrackets())))
    dinRow = [r for k, r in bom.items() if k.startswith("Socket head %s," % DinScrew)][0]
    m = re.search(r"DIN rails (\d+)", dinRow[10])
    total = sum(DinScrews(L) for _, _, _, L, r in DinRails())
    if not m or int(m.group(1)) != total:
        raise ValueError("the BoM's DIN rail screw count (%s) is not this sheet's %d" % (dinRow[10], total))
    plate = [r for k, r in bom.items()
             if k.startswith("Socket head %s," % fits[0][1]) and "both plates" in r[10]][0]
    if int(plate[6]) != 2 * len(W.RingHoles()) - len(W.FootCentres):
        raise ValueError("the BoM's plate screw count %s is not 2 x %d less the %d at the feet"
                         % (plate[6], len(W.RingHoles()), len(W.FootCentres)))
    kitNuts = [r for k, r in bom.items() if k.startswith("Corner bracket kit")][0][10]
    m = re.search(r"plate screws (\d+)", kitNuts)
    if not m or int(m.group(1)) != 2 * len(W.RingHoles()):
        raise ValueError("the BoM's kit nut use (%s) does not count the %d plate screws" % (
            kitNuts, 2 * len(W.RingHoles())))
    # the M5 panel and mount screws and their roll-in nuts, against the BoM's "used for" text
    acr, alu, mount, button = PanelScrewCounts()
    m5x8 = [r for k, r in bom.items() if k.startswith("Socket head M5 x 8")][0][10]
    m = re.search(r"panels (\d+), mount brackets to the gantry (\d+)", m5x8)
    if not m or (int(m.group(1)), int(m.group(2))) != (acr + alu, len(W.MountBrackets())):
        raise ValueError("the BoM's M5 x 8 use (%s) is not %d panel + %d mount"
                         % (m5x8, acr + alu, len(W.MountBrackets())))
    nuts = [r for k, r in bom.items() if k.startswith("Roll-in spring T-nut M5")][0][10]
    m = re.search(r"panels (\d+), gantry mount (\d+)", nuts)
    if not m or (int(m.group(1)), int(m.group(2))) != (acr + alu + mount + button, len(W.MountBrackets())):
        raise ValueError("the BoM's M5 roll-in nut use (%s) is not %d panel + %d mount" % (
            nuts, acr + alu + mount + button, len(W.MountBrackets())))
    return {j: (scr, tip, caught) for j, scr, tip, caught in fits}


def RingNuts(slots):
    """(per long rail, per short rail, in all): the kit T-nuts a ring's rails take for the plate's ring holes and,
    with slots, the upper-post brackets' plate legs (BracketSlots(), one per rail at each end)."""
    c = W.Frame / 2
    holes = W.RingHoles()
    long_ = sum(1 for _, y in holes if abs(y - c) < 1e-6)
    short = sum(1 for x, _ in holes if abs(x - c) < 1e-6)
    if slots:
        alongX = sum(1 for x0, y0, x1, y1 in W.BracketSlots() if x1 - x0 > y1 - y0 and abs((y0 + y1) / 2 - c) < 1e-6)
        alongY = sum(1 for x0, y0, x1, y1 in W.BracketSlots() if y1 - y0 > x1 - x0 and abs((x0 + x1) / 2 - c) < 1e-6)
        long_, short = long_ + alongX, short + alongY
    total = 2 * long_ + 2 * short
    if total != len(holes) + (len(W.BracketSlots()) if slots else 0):
        raise ValueError("the ring nuts per rail (%d long, %d short) do not add up" % (long_, short))
    return long_, short, total


def JoinShort():
    """The module joint brackets along the mid ring's short rails: their ring nuts go in at step 4."""
    return sum(1 for k, label, _ in B.Brackets() if k == "lower post to mid ring" and label.endswith("short rail"))


def ShortRails(group):
    return [p for p in AllParts if p["group"] == group and p["label"].endswith("short, front")
            or p["group"] == group and p["label"].endswith("short, back")]


def LongRails(group):
    return [p for p in AllParts if p["group"] == group and ", long, " in p["label"]]


def Side(pt):
    """Where a plan point (x, y) lies on the plate, in words: 'back right', or 'back, left of centre' when it is
    within a sixth of the width or depth of the middle on that axis."""
    def Word(v, span, lo, hi):
        if abs(v - span / 2) < span / 6:
            return "%s of centre" % (hi if v > span / 2 else lo)
        return hi if v > span / 2 else lo
    fb, lr = Word(pt[0], W.BoxD, "front", "back"), Word(pt[1], W.BoxW, "left", "right")
    return "%s, %s" % (fb, lr) if "centre" in fb + lr else "%s %s" % (fb, lr)


def KitCount(kit):
    return sum(1 for k, _, _ in B.Brackets() if k == kit)


def PanelScrewCounts():
    """(acrylic M5 x 8, aluminum M5 x 8 with a washer, mount bracket panel screws, button head M5 x 8):
    from PanelScrews(); a panel's screw at a mount bracket (MountBrackets()) goes through the bracket
    instead, and one beside the mount member is a button head (ButtonScrews())."""
    acr = alu = mount = button = 0
    buttons = W.ButtonScrews()
    for name, n, _, _, mat, _ in PanelRows:
        wall, z0 = W.PanelWall[name]
        for u, v in W.PanelScrews(name):
            if any(w == wall and name == W.MountPanelOf(w) and abs(u - mu) < 1e-6 and abs(z0 + v - mz) < 1e-6
                   for w, mu, mz in W.MountBrackets()):
                mount += n
                continue
            if (name, round(u, 3), round(v, 3)) in buttons:
                button += n
            elif mat == "aluminum":
                alu += n
            else:
                acr += n
    return acr, alu, mount, button


Fits = Checks()
Screws4 = SheetFourScrews()


# ---------------------------------------------------------------- page 1: exploded isometric

# How far each group is pulled apart in the exploded view, in real mm.
Explode = {"plate_base": (0, 0, -110), "din_lower": (0, 0, -110),
           "ring_mid": (0, 0, 150), "br_mid": (0, 0, 150), "plate_up": (0, 0, 215), "din_upper": (0, 0, 215),
           "posts_up": (0, 0, 285), "br_up": (0, 0, 285), "ring_lid": (0, 0, 355), "br_lid": (0, 0, 355)}
PanelPush = 70.0                   # the panel inset: wall panels pulled straight out from their walls
TopLift = 90.0                     # ... and the top lifted off


def Shift(box, d):
    return tuple(box[k] + d[k % 3] for k in range(6))


def PanelOffset(p):
    wall = W.PanelWall[p["label"]][0]
    if wall == "top":
        return (0, 0, TopLift)
    dx, dy = {"front": (-PanelPush, 0), "back": (PanelPush, 0), "left": (0, -PanelPush),
              "right": (0, PanelPush)}[wall]
    return (dx, dy, 0)


def Balloon(sc, P, order, scale, want=None):
    """[(text, paper point)]: one anchor per item, on its nearest visible box. want, if given, is the set
    of items that must each get one."""
    anchors, seen = [], set()
    for i in sorted(range(len(sc.Boxes)), key=lambda i: -order.index(i)):
        it = sc.Boxes[i]["item"]
        if it is None or it in seen:
            continue
        a = sc.Anchor(i, order, P, scale)
        if a:
            anchors.append((str(it), a))
            seen.add(it)
    if want is not None and seen != set(want):
        raise ValueError("no visible anchor for items %s" % sorted(set(want) - seen))
    return anchors


def FitScale(sc, w, h):
    x0, y0, x1, y1 = sc.Extent()
    return max((x1 - x0) / w, (y1 - y0) / h)


def BuildExploded():
    sh = NewSheet(1, "exploded view")
    sh.Text(Margin, Margin + 11.6, "Left: the frame, plates, studs and DIN rails pulled apart along the lines they go "
            "together on. Right: the panels. Not to scale. The numbers are the items on page 2.", size=TextS)
    frameGroups = [g for g in Groups if not g.startswith("panel") and g not in ("mount", "feet")]
    sc = Scene()
    for p in AllParts:
        if p["group"] in frameGroups:
            sc.Add(Shift(p["box"], Explode.get(p["group"], (0, 0, 0))), KindFill[p["kind"]], item=p["item"],
                   rail=(p["kind"] == "rail"), label=p["label"])
    area = (Margin + 12.0, 24.0, 168.0, PaperH - 16.0)
    scale = FitScale(sc, area[2] - area[0] - 14.0, area[3] - area[1] - 2.0)
    P, order = sc.Draw(sh, (area[0] + area[2]) / 2, (area[1] + area[3]) / 2, scale)
    want = set(p["item"] for p in AllParts if p["group"] in frameGroups)
    PlaceBalloons(sh, Balloon(sc, P, order, scale, want), area[0] - 3.0, area[2] + 3.0, area[1] + 2, area[3] - 2)
    sh.Text(area[0] - 3.0, area[3] + 1.5, "Feet: page 3. Mount brackets and their spacers: page 6.", size=SmallS)

    # the panels, pulled off the assembled frame
    px0, px1 = 184.0, PaperW - Margin - 3.5
    sh.Text(px0 - 4.0, 28.0, "Panels", size=TitleS, weight="bold")
    sp = Scene()
    for p in AllParts:
        if p["group"].startswith("panel"):
            sp.Add(Shift(p["box"], PanelOffset(p)), KindFill[p["kind"]], item=p["item"],
                   opacity=AcrylicOpacity if p["kind"] == "acrylic" else 1.0, label=p["label"])
        elif p["group"] in frameGroups and not p["group"].startswith("din") and p["group"] != "studs":
            sp.Add(p["box"], "#FFFFFF", rail=False, label=p["label"])
    pw, ph = px1 - px0 - 12.0, 66.0
    ps = FitScale(sp, pw, ph)
    P2, order2 = sp.Draw(sh, (px0 + px1) / 2, 31.0 + ph / 2, ps)
    wantP = set(p["item"] for p in AllParts if p["group"].startswith("panel"))
    PlaceBalloons(sh, Balloon(sp, P2, order2, ps, wantP), px0, px1, 31.0, 31.0 + ph)

    # key
    kx, ky = px0 - 4.0, 104.0
    sh.Text(kx, ky, "Key", size=TitleS, weight="bold")
    rows = [["Item", "Part"]] + [[str(i), lab] for i, _, lab in Items]
    y = Table(sh, kx, ky + 1.4, [8.0, 54.0], rows, size=2.0, lead=2.45, aligns=["r", "l"])
    y += 3.0
    for k, (kind, what) in enumerate((("rail", "2020"), ("bracket", "bracket"), ("plate", "5052 aluminum"),
                                      ("acrylic", "acrylic"), ("din", "DIN rail"), ("stud", "%s stud" % W.PostThread))):
        xx, yy = kx + (k % 3) * 28.0, y + (k // 3) * 4.0
        sh.Add('<rect x="%s" y="%s" width="4.5" height="2.8" fill="%s" stroke="#000" stroke-width="0.15"/>'
               % (W.Fmt(xx), W.Fmt(yy), KindFill[kind]))
        sh.Text(xx + 5.5, yy + 2.3, what, size=2.0)
    return sh


# ---------------------------------------------------------------- page 2: parts and fasteners

StepNo = {"bottom ring": 1, "base plate": 2, "lower rails": 3, "mid ring": 4, "upper plate": 5, "upper posts": 6,
          "upper rails": 7, "lid ring": 8, "join": 9, "panels": 10}


def JointRows():
    """[(joint, count, each, step, [(hardware, per joint)])]: every joint of the box and what it takes."""
    kit, nut = "kit M5 screw", "kit sliding T-nut"
    br = "corner bracket (%s)" % ItemNo("bracket")
    m5n = "M5 roll-in T-nut"
    plain = "%s plain nut" % DinThread
    din = DinRails()
    acr, alu, mount, button = PanelScrewCounts()
    nRing, nPost = len(W.RingHoles()), len(W.PostCentres)
    walls = [wall for wall, _, _ in W.MountBrackets()]

    def F(j):
        return Fits[j][0]

    def Tip(j):
        return "tip %s" % W.Mm(round(Fits[j][1], 1))

    bp, up, leg = ("base plate to bottom ring, from below", "upper plate to mid ring",
                   "upper-post bracket leg through the upper plate")
    acrJ, aluJ = "acrylic panel to the frame", "aluminum back panel to the frame"
    mr, mg = W.MountJoint("right"), "mount bracket to a gantry member"
    bj = "button head panel screw beside the mount member"
    _, _, headW = W.MountPanelScrew("right")
    spT = W.MountSpacer(W.MountPlay["right"])
    ring = ["1 bracket, 2 kit M5 screws,", "2 kit sliding T-nuts"]
    return [
        ("Bottom ring to lower posts", KitCount("bottom ring to lower post"), ring + ["(slide the nuts in first)"],
         StepNo["bottom ring"], [(br, 1), (kit, 2), (nut, 2)]),
        ("Base plate to bottom ring", W.BaseRingScrews(),
         ["%s from below into a kit" % F(bp), "sliding T-nut (step %d), " % StepNo["bottom ring"] + Tip(bp)],
         StepNo["base plate"], [(F(bp), 1), (nut, 1)]),
        ("Feet, through the plate", len(W.FootCentres),
         ["1 rubber foot (%s), %s through" % (ItemNo("foot"), Screws4["foot"]),
          "it and a ring hole into that hole's", "kit sliding T-nut (step %d)" % StepNo["bottom ring"]],
         StepNo["base plate"], [("rubber foot (%s)" % ItemNo("foot"), 1), ("foot screw, %s" % Screws4["foot"], 1),
                                (nut, 1)]),
        ("Locating studs", nPost, ["%s into the lower post top," % W.Mm(W.StudLow), "blue threadlocker"],
         StepNo["base plate"], [("%s x %s threaded rod" % (W.PostThread, W.Mm(W.StudL)), 1)]),
        ("DIN rails, lower deck", sum(DinScrews(L) for d, _, _, L, _ in din if d == "lower"),
         ["%s down through the plate," % DinScrew, "%s under it, blue threadlocker" % plain], StepNo["lower rails"],
         [(DinScrew, 1), (plain, 1)]),
        ("Mid ring corners", KitCount("mid ring corner"), ring, StepNo["mid ring"], [(br, 1), (kit, 2), (nut, 2)]),
        ("Upper plate to mid ring", nRing, ["%s, kit sliding T-nut" % F(up), "(step %d), " % StepNo["mid ring"]
                                            + Tip(up)], StepNo["upper plate"],
         [(F(up), 1), (nut, 1)]),
        ("Upper posts on the plate", KitCount("upper post on the upper plate"),
         ["1 bracket; post leg: kit M5 screw", "and kit sliding T-nut; plate leg:",
          "%s through the plate's slot" % F(leg), "into its second kit T-nut (step %d), %s"
          % (StepNo["mid ring"], Tip(leg))], StepNo["upper posts"],
         [(br, 1), (kit, 1), (nut, 2), (F(leg), 1)]),
        ("DIN rails, upper deck", sum(DinScrews(L) for d, _, _, L, _ in din if d == "upper"),
         ["%s down through the plate," % DinScrew, "%s under it, blue threadlocker" % plain], StepNo["upper rails"],
         [(DinScrew, 1), (plain, 1)]),
        ("Lid ring corners", KitCount("lid ring corner"), ring, StepNo["lid ring"], [(br, 1), (kit, 2), (nut, 2)]),
        ("Lid ring to upper posts", nPost, ["%s through the lid ring's" % Screws4["lid"],
                                            "%s%s hole into the tapped post top" % (W.Dia, W.Mm(W.HolePost))],
         StepNo["lid ring"], [(Screws4["lid"], 1)]),
        ("Lower posts to mid ring", KitCount("lower post to mid ring"), ring + ["(holds the two modules)"],
         StepNo["join"], [(br, 1), (kit, 2), (nut, 2)]),
        ("Acrylic panels", acr, ["%s into an M5 roll-in T-nut," % F(acrJ), Tip(acrJ)], StepNo["panels"],
         [(F(acrJ), 1), (m5n, 1)]),
        ("Aluminum back panel", alu, ["%s and a flat washer, M5" % F(aluJ), "roll-in T-nut, " + Tip(aluJ)],
         StepNo["panels"], [(F(aluJ), 1), ("M5 flat washer, back panel screws", 1), (m5n, 1)]),
        ("Button heads by the member", button, ["%s, button head ISO 7380, into" % F(bj),
                                                "an M5 roll-in T-nut, " + Tip(bj), "(never a socket head)"],
         StepNo["panels"], [("%s button head, ISO 7380" % F(bj), 1), (m5n, 1)]),
        ("Mount brackets, right panel leg", walls.count("right"),
         ["%s, %d flat washer%s under the" % (F(mr), headW, "" if headW == 1 else "s"),
          "head, through leg, %s spacer (%s)" % (W.Mm(spT), ItemNo("shim")),
          "and acrylic into the post's M5 roll-in", "T-nut, " + Tip(mr)], "p. 6",
         [(F(mr), 1), ("M5 flat washer, mount screws", headW), ("spacer (%s)" % ItemNo("shim"), 1), (m5n, 1)]),
        ("Mount brackets, gantry leg", len(walls),
         ["1 bracket, %s into an M5" % F(mg), "roll-in T-nut in the member"], "p. 6",
         [(br, 1), (F(mg), 1), (m5n, 1)]),
    ] if mount == len(walls) else None


OpenItems = [
    "#350: caliper one rubber foot, steel washer to bottom face: it sets the foot screws' length (FootStack; until "
    "then %s)." % Screws4["foot"],
    "#350: the right middle member's inner face, taped from the right panels' outer face, sets the spacers (%s "
    "nominal, PROVISIONAL) and may change the mount's panel screw (page 6)." % W.Mm(W.MountSpacer(W.MountPlay["right"])),
    "#350: " + W.ButtonText(W.GantryChecks()) + ". Tape both members' inner faces; measure a loaded foot's settling "
    "(%s assumed)." % W.Mm(W.FootSettle),
    "The cast bracket's leg thickness (%s assumed) and hole positions. Measure the first bracket before "
    "tightening any joint." % W.Mm(W.BracketLegT),
    "#527: caliper the PE bond screws' ring lug: its tongue may be %s mm thick at most (%s assumed, sheet 4)."
    % (W.Mm(W.BondFit()["lug max"]), W.Mm(W.BondLugT))]


def OpenBox(sh, x, y, w):
    """The open items, in a box."""
    lines = []
    for it in OpenItems:
        lines.append(textwrap.wrap(it, int(w / 1.02) - 5))
    lead = 2.0 * 1.28
    h = 6.5 + sum(len(ls) * lead + 0.6 for ls in lines)
    sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="#fff" stroke="#000" stroke-width="0.4"/>'
           % (W.Fmt(x), W.Fmt(y), W.Fmt(w), W.Fmt(h)))
    sh.Text(x + 2.0, y + 4.2, "OPEN: not settled when this sheet was drawn", size=2.4, weight="bold")
    yy = y + 8.0
    for ls in lines:
        sh.Text(x + 2.0, yy, "-", size=2.0)
        sh.Lines(x + 4.0, yy, ls, size=2.0, lead=lead)
        yy += len(ls) * lead + 0.6
    return y + h


def BuildTables():
    sh = NewSheet(2, "parts and fasteners")
    din = DinRails()
    x = Margin
    sh.Text(x, 26.0, "A  Parts", size=TitleS, weight="bold")
    rows = [["Item", "Part", "Cut or size, mm (in)", "Qty", "Material, end work"]]
    for i, (kind, nm), lab in Items:
        if kind == "cut":
            n, L, ends = Cut[nm]
            rows.append([str(i), lab, MmIn(L), str(n), "2020, 6 mm slot; %s" % ends])
        elif kind == "plate":
            outline = W.PlateGeom(nm)[0]
            rows.append([str(i), lab, "%s x %s" % (W.Mm(max(p[0] for p in outline)), W.Mm(max(p[1] for p in outline))),
                         "1", "5052-H32, 1/16 in (deck_%s_plate.dxf)" % nm])
        elif kind == "panel":
            _, n, wd, h, mat, _ = W.PanelSpec(nm)
            rows.append([str(i), lab.split(":")[0], "%s x %s" % (W.Mm(wd), W.Mm(h)), str(n),
                         "cast acrylic, 1/8 in" if mat == "acrylic" else "5052, 1/16 in (template DXF)"])
        elif kind == "bracket":
            rows.append([str(i), lab, "%s wide, leg %s" % (W.Mm(B.BracketW), W.Mm(W.BracketLegT)),
                         str(len(B.Brackets()) + len(B.MountBracketSolids())),
                         "kit: %d frame + %d mount = the box's %d" % (
                             len(B.Brackets()), len(B.MountBracketSolids()),
                             len(B.Brackets()) + len(B.MountBracketSolids()))])
        elif kind == "stud":
            rows.append([str(i), lab, W.Mm(W.StudL), str(len(W.PostCentres)), "steel; blue threadlocker"])
        elif kind == "din":
            rows.append([str(i), lab, "pages 3 and 4", str(len(din)), "aluminum TS35 x 7.5; sheet 6, section R"])
        elif kind == "shim":
            rows.append([str(i), lab, "%s x %s, %s thick" % (W.Mm(B.BracketW), W.Mm(W.MountSpacerH),
                                                            W.Mm(W.MountSpacer(W.MountPlay["right"]))),
                         str(len(W.MountSpacerBoxes())), "5052 or printed, %s%s hole; thickness per the tape, "
                         "page 6" % (W.Dia, W.Mm(W.HoleM5))])
        else:
            rows.append([str(i), lab, "%s across, %s tall" % (W.Mm(W.FootD), W.Mm(W.FootH)), str(len(W.FootCentres)),
                         "B08B87SRRG, on hand; under the long bottom rails, page 3"])
    y = Table(sh, x, 27.8, [8.0, 40.0, 29.0, 8.0, 64.0], rows, size=SmallS, aligns=["r", "l", "l", "r", "l"])
    y = Para(sh, x, y + 3.2, "2020 lengths and their sticks: sheet 6, section B (inches to the nearest 1/32; cut to "
             "the millimetres). Panels: panels_acrylic_1.dxf to _3.dxf and the back panel template.", 92, size=SmallS)

    # totals for the bench
    rowsJ = JointRows()
    if rowsJ is None:
        raise ValueError("the panel screws at the mount brackets do not match MountBrackets()")
    tot = {}
    for _, n, _, _, hw in rowsJ:
        for what, k in hw:
            tot[what] = tot.get(what, 0) + n * k
    sh.Text(x, y + 4.0, "C  Hardware to lay out before you start", size=TitleS, weight="bold")
    items = sorted(tot.items(), key=lambda kv: (not kv[0].startswith("corner"), not kv[0].startswith("kit"),
                                                kv[0]))
    half = (len(items) + 1) // 2
    cols = [items[:half], items[half:]]
    yy, yEnd = y + 5.4, 0.0
    for c, col in enumerate(cols):
        yEnd = max(yEnd, Table(sh, x + c * 75.0, yy, [55.0, 12.0], [["Hardware", "Qty"]] + [[k, str(v)] for k, v in col],
                               size=SmallS, aligns=["l", "r"]))
    if OpenBox(sh, x, yEnd + 3.5, 148.0) > PaperH - 14.5:
        raise ValueError("sheet 7, page 2: the open items run into the footer")

    # fasteners per joint
    fx = 162.0
    sh.Text(fx, 26.0, "B  Fasteners per joint", size=TitleS, weight="bold")
    rows = [["Joint", "No.", "Each joint", "Step"]] + [[j, str(n), each, str(st)] for j, n, each, st, _ in rowsJ]
    y = Table(sh, fx, 27.8, [37.0, 7.0, 51.0, 9.0], rows, size=2.0, lead=2.5, aligns=["l", "r", "l", "l"])
    Para(sh, fx, y + 3.0,
             "No. counts joints, or screws where a joint is one screw. Each tip is ScrewFits(): 0.5 short of the slot "
             "floor and 3 threads or more into its T-nut. Kit sliding T-nuts go into the slot before the joint "
             "closes; roll-in T-nuts drop in later. Not listed: the PE bond, wire duct and ground bar screws, fitted with the "
             "wiring (sheets 2 and 4).", 60, size=2.0)
    return sh


# ---------------------------------------------------------------- step views

def StepScene(show, new, dz=0.0, lift=None):
    """A scene of the parts in the groups show, those in new drawn in light blue and bold; lift raises
    some groups by their own amount, to show a module before it goes down onto the rest."""
    lift = lift or {}
    for g in tuple(show) + tuple(new):
        if g not in Groups:
            raise KeyError("no parts in group %r" % g)
    sc = Scene()
    for p in AllParts:
        if p["group"] not in show and p["group"] not in new:
            continue
        isNew = p["group"] in new
        kind = p["kind"]
        op = AcrylicOpacity if kind == "acrylic" else 1.0
        sc.Add(Shift(p["box"], (0, 0, dz + lift.get(p["group"], 0.0))), NewFill if isNew else OldFill,
               item=p["item"] if isNew else None,
               opacity=op, bold=isNew, rail=(kind == "rail"), label=p["label"])
    return sc


def IsoCell(sh, x, y, w, ph, key, title, show, new, notes, scale, dz=0.0, width=58, lift=None, arrows=()):
    """One step: title, the isometric (ph paper mm tall at most) with the new parts ballooned, then the notes.
    arrows: [(from, to)] real points, drawn as arrows over the picture."""
    sh.Text(x, y, "%d  %s" % (StepNo[key], title), size=TitleS, weight="bold")
    sc = StepScene(show, new, dz, lift)
    x0, y0, x1, y1 = sc.Extent()
    h = (y1 - y0) / scale
    cy = y + 3.0 + h / 2
    P, order = sc.Draw(sh, x + w / 2, cy, scale)
    for a, b in arrows:
        Arrow(sh, P(a), P(b))
    want = set(p["item"] for p in AllParts if p["group"] in new)
    PlaceBalloons(sh, Balloon(sc, P, order, scale, want), x + BalloonR, x + w - BalloonR, y + 2.5, cy + h / 2 + 1.0)
    return Bullets(sh, x, y + 3.0 + ph + 3.5, notes, width, size=SmallS)


def Arrow(sh, a, b, head=1.8):
    """A black arrow on paper from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy) or 1.0
    ux, uy = dx / ln, dy / ln
    bx, by = b[0] - ux * head, b[1] - uy * head
    sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width="0.35"/>'
           % (W.Fmt(a[0]), W.Fmt(a[1]), W.Fmt(bx), W.Fmt(by)))
    pts = [b, (bx - uy * head * 0.45, by + ux * head * 0.45), (bx + uy * head * 0.45, by - ux * head * 0.45)]
    sh.Add('<path d="M%s Z" style="fill:#000" stroke="none"/>'
           % " L".join("%s %s" % (W.Fmt(px), W.Fmt(py)) for px, py in pts))


def PlanCell(sh, x, y, deck, scale, title):
    """A DIN rail step: the deck from above, front at the left, left wall at the top (as sheets 2 to 4),
    each rail lettered; the table (returned as rows) says which piece of the cut plan it is and where."""
    sh.Text(x, y, "%d  %s" % (StepNo[deck + " rails"], title), size=TitleS, weight="bold")
    v = W.View(sh, x + 2.0, y + 4.0, W.BoxD, W.BoxW, scale, down=True)
    F = W.Frame
    v.Box(0, 0, W.BoxD, W.BoxW, fill="#fff", stroke=0.3)
    for a0, b0, a1, b1 in ((0, 0, W.BoxD, F), (0, W.BoxW - F, W.BoxD, W.BoxW), (0, 0, F, W.BoxW),
                           (W.BoxD - F, 0, W.BoxD, W.BoxW)):
        v.Box(a0, b0, a1, b1, fill=OldFill, stroke=0.12)
    for px, py in W.PostCentres:
        v.Box(px - F / 2, py - F / 2, px + F / 2, py + F / 2, fill="#BBBBBB", stroke=0.15)
    if deck == "upper":
        for s in W.CableSlots:
            v.Obround(*s, fill="#fff", stroke=0.2)
    for s in W.DeckSolids():
        if s["deck"] == deck and s["kind"] == "duct":
            x0, y0, x1, y1 = s["box"]
            v.Box(x0, y0, x1, y1, fill="none", dashed=True, stroke=0.12)
    for bar in W.BarsOn("base" if deck == "lower" else "upper"):
        x0, y0, x1, y1 = W.BarBox(bar)
        v.Box(x0, y0, x1, y1, fill="none", dashed=True, stroke=0.12)
        if W.GroundBars[bar][3]:
            sh.Text(v.X((x0 + x1) / 2), v.Y((y0 + y1) / 2) + 0.6, bar, size=1.6, anchor="middle")
        else:
            sh.Text(v.X((x0 + x1) / 2) + 0.6, v.Y((y0 + y1) / 2), bar, size=1.6, anchor="middle", rot=-90)
    px, py = W.PeStud["base" if deck == "lower" else "upper"]
    v.Hole(px, py, 2 * W.HoleM5, fill="#fff")
    sh.Text(v.X(px) - 1.8, v.Y(py) + 0.7, "PE", size=1.8, anchor="end")
    rows = [["Key", "Piece", "Rail", "Cut", "Along", "From", "To", "Centre", "Screws"]]
    k = 0
    for dk, nm, rid, L, r in DinRails():
        if dk != deck:
            continue
        key = "abcdefghij"[k]
        k += 1
        bx = DinBox(dk, r)
        x0, y0, x1, y1 = bx[0], bx[1], bx[3], bx[4]
        v.Box(x0, y0, x1, y1, fill=NewFill, stroke=0.25)
        label = "%s  %s %s" % (key, rid, nm)
        along = (x1 - x0 if r["alongX"] else y1 - y0) / scale
        if len(label) * 2.1 * 0.56 > along - 2.0:
            label = key
        if r["alongX"]:
            sh.Text(v.X((x0 + x1) / 2), v.Y((y0 + y1) / 2) + 0.75, label, size=2.1, anchor="middle", weight="bold")
        else:
            sh.Text(v.X((x0 + x1) / 2) + 0.75, v.Y((y0 + y1) / 2), label, size=2.1, anchor="middle",
                    weight="bold", rot=-90)
        rows.append([key, rid, nm, W.Mm(L), "x" if r["alongX"] else "y", W.Mm(round(r["a0"], 1)),
                     W.Mm(round(r["a1"], 1)), W.Mm(round(r["centre"], 1)), str(DinScrews(L))])
    sh.Text(v.X(0), v.Y(W.BoxW) + 3.0, "front", size=2.0)
    sh.Text(v.X(W.BoxD), v.Y(W.BoxW) + 3.0, "back", size=2.0, anchor="end")
    sh.Text(v.X(W.BoxD / 2), v.Y(W.BoxW) + 3.0, "left wall at the top", size=2.0, anchor="middle")
    return rows


RailNotes = ("Piece: the rail's mark on sheet 6, section R. From, To and Centre are deck mm: x from the frame's front "
             "face, y from its left face (the plate's edges). Screws: %s down through a %s%s hole, a plain %s nut under "
             "it, no washer, at least %s from a rail end (sheet 4); drill the plate at assembly, the holes are not in "
             "its DXF. Blue threadlocker on the threads below the plate just before each nut; let it cure (time on its "
             "label) before the module is moved. "
             "OWED: the rails' slot width (an %s needs 5.2 or more). Dashed: the wire ducts (sheet 2), fitted with "
             "the wiring: the same nuts, screws only snug, threadlocker kept off their plastic base."
             % (DinScrew, W.Dia, W.Mm(W.HoleM5), DinThread, W.Mm(W.ScrewEnd), DinThread))


# ---------------------------------------------------------------- page 3: lower module

def CoverSteps(sh, x, y, width):
    """How the 24 V supply's board and cover go in with the mid ring on, as numbered steps (issue #581, whose
    tools/build_psu_cover.py checks this way in: least gap 1.0); returns the y under them. The hood goes down Psu.PadT to the
    left of its place until its foot is just over the wires beside K2 and K3. A board too wide for that, or a mid ring that
    stands in the way (ringOff in tools/psu_board.py), needs the ring off, and the steps then say so."""
    left, foot = W.Psu.PadT, math.floor(W.Psu.LaneTall + W.Psu.WayClear)
    if foot < W.SupplyStack:
        raise ValueError("the cover's foot at %s does not pass the wires beside K2 and K3, %s high" % (foot, W.Mm(W.SupplyStack)))
    ringOff = W.SupplyCover()["ringOff"]
    steps = ["Cord out, upper plate (%s) off with all that stands on it." % ItemNo("plate", "upper"),
             "Mid ring's front right corner bracket (%s) out: two M5 screws, from above. The other brackets hold the ring."
             % ItemNo("bracket"),
             "Film, board on its standoffs, its wires on. Pull the fans' lead pair aside at the front right corner.",
             "Front piece of the cover (hood): down %s to the left of its place until its foot is %s over the plate, %s to the right, "
             "then down. If it touches the ring, stop: loosen the ring or take it off." % (W.Mm(left), foot, W.Mm(left)),
             "Rear piece (terminal cover) straight down. Four M3 x 6 from under the base plate.",
             "Bracket and upper plate back, hatch on, then the panel with the fans."]
    if ringOff:
        steps[1] = "Mid ring off: this board's cover does not pass it."
        steps[3] = "Front piece of the cover (hood) straight down."
        steps[5] = "Mid ring and upper plate back, hatch on, then the panel with the fans."
    sh.Text(x, y, "24 V supply's cover, mid ring %s" % ("off" if ringOff else "on"), size=TitleS, weight="bold")
    y += 4.2
    for i, text in enumerate(steps):
        sh.Text(x, y, "%d" % (i + 1), size=SmallS)
        lines = textwrap.wrap(text, width - 2)
        sh.Lines(x + 2.6, y, lines, size=SmallS, lead=SmallS * 1.28)
        y += SmallS * 1.28 * len(lines) + 0.5
    return Para(sh, x, y + 0.6, "Later, to take it off: cord out, 10 minutes, panel and hatch off, each large capacitor under 5 V. "
                "Unplug the wires between the decks. Then %s, or lift the upper module off, the %d brackets under the mid ring "
                "first." % ("steps 1 and 2", KitCount("lower post to mid ring")), width, size=SmallS)


def BuildLowerSteps():
    sh = NewSheet(3, "lower module (steps 1 to 3)")
    lowGroups = ("posts_low", "ring_bottom", "br_bottom", "plate_base", "studs", "din_lower", "feet")
    scale = FitScale(StepScene(lowGroups, ()), 112.0, 62.0)
    n, L, _ = Cut["Lower post"]
    _, Lb, _ = Cut["Bottom ring, long"]
    _, Ls, _ = Cut["Ring rail, short"]
    IsoCell(sh, Margin, 26.0, 128.0, 62.0, "bottom ring", "Bottom ring and lower posts",
            (), ("posts_low", "ring_bottom", "br_bottom"),
            ["On a flat bench, front toward you: %d lower posts (%s, %s), the %d long bottom rails (%s, %s) between "
             "the posts along the side walls, %d short rails (%s, %s) between the posts at the front and the back."
             % (n, ItemNo("cut", "Lower post"), MmIn(L), Cut["Bottom ring, long"][0],
                ItemNo("cut", "Bottom ring, long"), MmIn(Lb), len(ShortRails("ring_bottom")),
                ItemNo("cut", "Ring rail, short"), MmIn(Ls)),
             "%d brackets (%s) on the ring's top face, one along each rail at each post. Slide each kit T-nut into "
             "its slot before the joint closes; square each corner with the try square, then tighten."
             % (KitCount("bottom ring to lower post"), ItemNo("bracket")),
             "Every rail's PE bond hole is drilled and tapped before assembly (sheet 6). In each ring turn the %s; posts' "
             "holes face along the side walls, the bottom ring's up, the mid and lid rings' down. Its %s goes in after "
             "the T-nuts of its slot: it blocks the slot." % (W.BondEndText(), W.ScrewName(W.BondScrew)),
             "Before each rail goes in, slide the base plate's kit T-nuts into its bottom slot for step %d: %d in "
             "each long rail, %d in each short (%d in all). No nut passes once the ring is closed."
             % ((StepNo["base plate"],) + RingNuts(False))], scale, width=112)
    IsoCell(sh, 144.0, 26.0, 128.0, 62.0, "base plate", "Base plate, feet, studs",
            ("posts_low", "ring_bottom", "br_bottom"), ("plate_base", "studs", "feet"),
            ["Set the frame on the base plate (%s), turned so its PE stud hole is toward the %s (x %s, y %s), "
             "its %d ring holes under the slot centre lines: %d x %s from below into the step %d kit T-nuts, the "
             "%d holes of the feet left free. Feet (%s): %d, on the %s ring hole in from each end of the long bottom "
             "rails, %s from the rail's end, each %s through the foot's washer and the plate into that hole's kit T-nut. "
             "An older plate's corner or foot holes stay empty. They stand %s, so every head and "
             "nut under the plate clears the bench, and stay inside the frame's front and back faces (ADR-0036)."
             % (ItemNo("plate", "base"), Side(W.PeStud["base"]),
                W.Mm(W.PeStud["base"][0]), W.Mm(W.PeStud["base"][1]), len(W.RingHoles()), W.BaseRingScrews(),
                Fits["base plate to bottom ring, from below"][0], StepNo["bottom ring"], len(W.FootCentres),
                ItemNo("foot"), len(W.FootCentres), ("first", "second", "third")[W.FootRingHole],
                W.Mm(W.FootRailIn), Screws4["foot"], FootText()),
             "Ground bars %s: drill their holes with the bar as the template (sheet 4); an M5 and ring lug on the PE stud."
             % " and ".join(W.BarsOn("base")),
             "Studs (%s): %s into each lower post top with blue threadlocker, %s standing above it."
             % (ItemNo("stud"), W.Mm(W.StudLow), W.Mm(W.StudL - W.StudLow))], scale, width=112)
    rows = PlanCell(sh, Margin, 130.0, "lower", 5.4, "Lower DIN rails on the base plate")
    tx = 101.0
    y = Table(sh, tx, 126.5, [9.0, 11.0, 19.0, 11.0, 11.0, 12.0, 12.0, 14.0, 13.0], rows, size=SmallS,
              aligns=["l", "l", "l", "r", "l", "r", "r", "r", "r"])
    Para(sh, tx, y + 3.4, RailNotes + " Under the base plate the nuts and tails stand clear of the bench on "
         "the feet (NutFits, sheet 4). The plate is already drilled for older rail places: sheet 4 says which old holes to "
         "reuse. The 24 V supply has no rail: its board stands on standoffs in front of the mains duct, under its printed "
         "cover (at the right and step %d), to issue #581's drawing. Leave it unpowered: step %d says until when. Wire the lower deck (sheet 2A) before step %d, every 110 VAC terminal "
         "finger-safe or covered (ADR-0013); bond each part to PE and measure it (sheet 4)." % ((StepNo["join"],) * 3), 118,
         size=SmallS)
    CoverSteps(sh, 217.0, 123.0, 45)
    return sh


# ---------------------------------------------------------------- page 4: upper module

def BuildUpperSteps():
    sh = NewSheet(4, "upper module, on the bench (steps 4 to 8)")
    dz = -W.MidF0                  # the upper module stands on the bench while it is built
    allUp = ("ring_mid", "br_mid", "plate_up", "posts_up", "br_up", "din_upper", "ring_lid", "br_lid")
    scale = FitScale(StepScene(allUp, (), dz), 78.0, 56.0)
    _, Ll, ends = Cut["Mid and lid ring, long"]
    _, Ls, _ = Cut["Ring rail, short"]
    cw = 88.0
    IsoCell(sh, Margin, 26.0, cw - 4, 56.0, "mid ring", "Mid ring", (), ("ring_mid", "br_mid"),
            ["%d long rails (%s, %s; %s) along the side walls, %d short (%s, %s) between them; %d brackets (%s) in "
             "the inside corners, kit T-nuts in first." % (
                 len(LongRails("ring_mid")), ItemNo("cut", "Mid and lid ring, long"), MmIn(Ll), ends,
                 len(ShortRails("ring_mid")), ItemNo("cut", "Ring rail, short"), MmIn(Ls),
                 KitCount("mid ring corner"), ItemNo("bracket")),
             "Before each short rail goes in, slide %d kit T-nuts into its bottom slot for step %d (%d in all): "
             "the slot is closed once the ring is." % (
                 JoinShort() // len(ShortRails("ring_mid")), StepNo["join"], JoinShort()),
             "Top slots, before each rail goes in: %d kit T-nuts per long rail, %d per short (%d), for steps %d "
             "and %d." % (RingNuts(True) + (StepNo["upper plate"], StepNo["upper posts"])),
             "The studs pass the long rails' %s%s holes in step %d." % (W.Dia, W.Mm(W.HolePost), StepNo["join"])], scale, dz, width=48)
    IsoCell(sh, Margin + cw, 26.0, cw - 4, 56.0, "upper plate", "Upper plate", ("ring_mid", "br_mid"), ("plate_up",),
            ["Line the kit T-nuts of step %d up under the plate's %d ring holes and %d bracket slots." % (
                 StepNo["mid ring"], len(W.RingHoles()), len(W.BracketSlots())),
             "Upper plate (%s) on, turned so its PE stud hole is toward the %s, as on sheet 4; %d x %s. Edge "
             "trim on the %d cable slots." % (
                 ItemNo("plate", "upper"), Side(W.PeStud["upper"]),
                 len(W.RingHoles()), Fits["upper plate to mid ring"][0], len(W.CableSlots))],
            scale, dz, width=48)
    IsoCell(sh, Margin + 2 * cw, 26.0, cw - 4, 56.0, "upper posts", "Upper posts", ("ring_mid", "br_mid", "plate_up"),
            ("posts_up", "br_up"),
            ["%d upper posts (%s, %s), the %s%s socket down, over the plate's corner holes; a loose stud as a pin "
             "lines each one up." % (Cut["Upper post"][0], ItemNo("cut", "Upper post"), MmIn(Cut["Upper post"][1]),
                                     W.Dia, W.Mm(W.HolePost)),
             "%d brackets (%s): plate leg %s through the bracket's hole and the plate's slot into the mid ring's "
             "kit T-nut from step %d; the kit's second nut is that one."
             % (KitCount("upper post on the upper plate"), ItemNo("bracket"),
                Fits["upper-post bracket leg through the upper plate"][0], StepNo["mid ring"])],
            scale, dz, width=48)
    rows = PlanCell(sh, Margin, 130.0, "upper", 5.4, "Upper DIN rails on the upper plate")
    tx = 101.0
    y = Table(sh, tx, 126.5, [9.0, 11.0, 19.0, 11.0, 11.0, 12.0, 12.0, 14.0, 13.0], rows, size=SmallS,
              aligns=["l", "l", "l", "r", "l", "r", "r", "r", "r"])
    rules = " ".join("%s." % W.ScrewEndText(u, lo, hi) for u, _, lo, hi, _ in W.ScrewEndRules() if u["kind"] == "rail")
    Para(sh, tx, y + 3.0, "As in step %d.%s Ground bars %s as in step %d, and the PE stud; wire the upper deck (sheet 2B) before "
         "step %d." % (StepNo["lower rails"], " " + rules if rules else "", ", ".join(W.BarsOn("upper")),
                       StepNo["base plate"], StepNo["join"]), 92, size=SmallS)
    IsoCell(sh, 218.0, 126.0, 54.0, 30.0, "lid ring", "Lid ring",
            ("ring_mid", "br_mid", "plate_up", "posts_up", "br_up", "din_upper"), ("ring_lid", "br_lid"),
            ["Like the mid ring (%s, %s; %d brackets). %d x %s through its holes into the post tops: the lid comes off "
             "alone with these." % (ItemNo("cut", "Mid and lid ring, long"), ItemNo("cut", "Ring rail, short"),
                                    KitCount("lid ring corner"), len(W.PostCentres), Screws4["lid"])],
            FitScale(StepScene(allUp, (), dz), 48.0, 30.0), dz, width=31)
    return sh


# ---------------------------------------------------------------- page 5: join and panels

FinalPh = 113.0                    # the pictures of steps 9 and 10, tall
JoinLift = 80.0                    # step 9 shows the upper module this far up, about to go down


def BuildFinalSteps():
    sh = NewSheet(5, "join the modules, panels (steps 9 and 10)")
    frame = ("posts_low", "ring_bottom", "br_bottom", "plate_base", "studs", "din_lower", "ring_mid", "br_mid",
             "plate_up", "posts_up", "br_up", "din_upper", "ring_lid", "br_lid")
    upper = {g: JoinLift for g in ("ring_mid", "br_mid", "plate_up", "din_upper", "posts_up", "br_up", "ring_lid",
                                   "br_lid")}
    scale = max(FitScale(StepScene(frame + ("br_joint", "panels_low", "panels_up", "panel_top"), ()), 114.0, FinalPh),
                FitScale(StepScene(frame, ("br_joint",), lift=upper), 114.0, FinalPh))
    F = W.Frame
    arrows = [((x, y, W.MidF0 + JoinLift - 4.0), (x, y, W.MidF0 + 6.0))
              for x, y in ((-F / 2, F / 2), (-F / 2, W.BoxW - F / 2), (W.BoxD - F / 2, W.BoxW + F / 2))]
    IsoCell(sh, Margin, 26.0, 128.0, FinalPh, "join", "Upper module onto the lower one", frame, ("br_joint",),
            ["Mid ring already on the lower posts (the box as it stands on 2026-12-23): fit the 24 V supply and its cover as "
             "issue #581's drawing says (page 3), with the upper plate off and the mid ring%s." % (
                 " off, too: this board's cover does not pass it" if W.SupplyCover()["ringOff"] else "'s front right corner bracket out"),
             "New build: before this step, with the lower deck wired, fit the 24 V supply: film, board on its standoffs, its "
             "wires; the hood straight down, the terminal cover straight down over the wires, 4 x M3 x 6 from under the base plate.",
             "Leave the supply unpowered until the finished cover is screwed on, the box is closed and issue #581's checks are "
             "done.",
             "Lower the upper module straight down onto the %d studs: each passes the mid ring's hole and the plate "
             "into its upper post's socket, which lines the decks up." % len(W.PostCentres),
             "Before lowering it: %d kit T-nuts into the mid ring's long rails' bottom slots from their ends (the "
             "studs close them), and %d into the lower posts' inner slots from their tops. The %d for the short "
             "rails went in at step %d." % (KitCount("lower post to mid ring") - JoinShort(),
                                            KitCount("lower post to mid ring"), JoinShort(), StepNo["mid ring"]),
             "%d brackets (%s) under the mid ring, one along each rail at each post."
             % (KitCount("lower post to mid ring"), ItemNo("bracket")),
             "Plug the inter-deck terminals, clamp the PE link, measure each part to PE (sheet 4)."],
            scale, width=96, lift=upper, arrows=arrows)
    acr, alu, mount, button = PanelScrewCounts()
    acrItems = sorted(int(ItemNo("panel", n)) for n in PanelNames if W.PanelSpec(n)[4] == "acrylic")
    seated = tuple(g for g in frame if g != "studs")   # inside the posts once seated; they would only tangle the order
    IsoCell(sh, 144.0, 26.0, 128.0, FinalPh, "panels", "Panels", seated + ("br_joint",),
            ("panels_low", "panels_up", "panel_top"),
            ["M5 roll-in T-nuts first, at the panel holes. Acrylic (%s): %d x %s; the aluminum lower back (%s): "
             "%d x %s with a flat washer. Snug the acrylic by hand." % (
                 ", ".join(str(i) for i in acrItems), acr, Fits["acrylic panel to the frame"][0],
                 ItemNo("panel", W.BackPanel), alu, Fits["aluminum back panel to the frame"][0]),
             "The lower front and back panels start at z %s, over the bottom ring, with their bottom screws at z %s. "
             "The %s's bottom post holes are %s x %s slots: those %d screws go in with the mount brackets, in the "
             "gantry (page 6). The %d screws beside the right gantry member are ISO 7380 button heads, never "
             "socket heads (page 6)." % (W.Mm(W.LowerTrim), W.Mm(W.LowEndScrewZ), W.MountPanelOf("right").lower(),
                                        W.Mm(W.HoleM5), W.Mm(W.MountSlotL), mount, button),
             "Two supply fans (%s mm) on the %s's inside, before the outlet fan and before that panel goes on, blowing out: %d x "
             "M4 x %s button heads from outside, each nut on the outer flange, never through both; no tool reaches the nuts later. The panel's slots are the guards; F1-%d (ADR-0044).%s"
             % (W.Mm(W.Psu.FanSize), W.PsuVentPanel.lower(), 4 * W.Psu.FanCount, W.LowFanScrew, W.LowFanFuse,
                " Not for cutting while the 24 V board's sizes are ASSUMED." if W.Psu.Assumed() else ""),
             "Outlet fan on the %s's inside before that panel goes on: its guard against the acrylic, 4 x M4 x 40 button "
             "heads from outside, blowing out; F1-%d (ADR-0044)." % (W.FanPanel.lower(), W.FanFuse),
             "Top (%s) last: %d x %s into the lid ring only, so the lid comes off alone."
             % (ItemNo("panel", W.TopPanel), len(W.PanelScrews(W.TopPanel)), Fits["acrylic panel to the frame"][0])],
            scale, width=108)
    return sh


# ---------------------------------------------------------------- page 6: fit in the gantry

SpacerTol = 0.5                    # control box lead, 2026-12-07: |play - spacer| <= this; play <= this, no spacer


def TipRange():
    """(least, most) tip past the rail face that ScrewFits() accepts: three threads past the slot lip, and
    0.5 short of the slot floor."""
    return W.SlotLip + 3 * W.ThreadPitch["M5"], W.SlotDepth - 0.5


def BuildGantryFit():
    sh = NewSheet(6, "fit in the gantry")
    F, t, tb, tf = W.Frame, W.BracketLegT, W.BasePlateT, W.PanelT
    g = W.GantryChecks()
    rails = dict(B.GantryRails())
    front, back, rMid, rLow = rails["front lower"], rails["back lower"], rails["right middle"], rails["right lower"]
    zm = W.MountScrewZ - W.BracketHoleIn            # the right middle member's top face, box z
    if abs(rMid[5] - zm) > 1e-6:
        raise ValueError("build_box_model's right middle member is not at the mount's top face")
    spT = W.MountSpacer(W.MountPlay["right"])
    thread, Lp, headW = W.MountPanelScrew("right")
    scrP = "%s x %d" % (thread, Lp)
    scrM = Fits["mount bracket to a gantry member"][0]
    lo, hi = TipRange()
    sp, ft = ItemNo("shim"), ItemNo("foot")
    zB = -W.FootH                                   # the bench

    # ------------------------------------------------ A: right side, lower module, in the gantry
    S = 4.2
    A0 = front[0] - 6.0
    aSpan = back[3] + 6.0 - A0
    X = lambda x: x - A0           # noqa: E731
    sh.Text(Margin, 27.0, "A  From the right side, lower module and the mount (1:%s)" % W.Fmt(S), size=TitleS,
            weight="bold")
    va = W.View(sh, Margin + 2.0, 31.0, aSpan, max(W.UpPlate0, zm + F) + 4.0 - zB, S, b0=zB)
    va.Line([(X(A0), zB), (X(back[3] + 6.0), zB)], "zl")
    va.Box(X(front[0]), front[2], X(front[3]), front[5], fill=KindFill["member"], stroke=0.2)
    va.Box(X(back[0]), back[2], X(back[3]), back[5], fill=KindFill["member"], stroke=0.2)
    va.Box(X(-tf), W.LowerTrim, X(0), W.LowerPanelH, fill=KindFill["acrylic"], stroke=0.2)
    va.Box(X(W.BoxD), W.LowerTrim, X(W.BoxD + tb), W.LowerPanelH, fill=KindFill["aluminum"], stroke=0.2)
    va.Box(X(0), 0, X(W.BoxD), tb, fill=KindFill["plate"], stroke=0.15)
    for a0 in (0.0, W.BoxD - F):
        va.Box(X(a0), W.LoDeck, X(a0 + F), W.MidF0, fill=KindFill["rail"], stroke=0.2)
    va.Box(X(F), W.LoDeck, X(W.BoxD - F), W.LoDeck + F, fill=KindFill["rail"], stroke=0.2)
    va.Box(X(0), W.MidF0, X(W.BoxD), W.UpPlate0, fill=KindFill["rail"], stroke=0.2)
    for x in sorted(set(x for x, _ in W.FootCentres)):
        va.Box(X(x - W.FootD / 2), zB, X(x + W.FootD / 2), 0, fill=KindFill["foot"], stroke=0.15)
    va.Box(X(rMid[0]), rMid[2], X(rMid[3]), rMid[5], fill="none", dashed=True, stroke=0.3)
    for _, u, _ in W.MountBrackets():
        va.Box(X(u - B.BracketW / 2), zm, X(u + B.BracketW / 2), zm + F, fill=KindFill["bracket"], stroke=0.2)
    sh.Text(va.X(X(W.BoxD / 2)), va.Y(W.LoDeck + F / 2) + 0.8, "bottom ring", size=2.0, anchor="middle")
    sh.Text(va.X(X(W.BoxD / 2)), va.Y(W.MidF0 + F / 2) + 0.8, "mid ring", size=2.0, anchor="middle")
    sh.Text(va.X(X(W.BoxD / 2)), va.Y((rMid[2] + rMid[5]) / 2) + 0.8,
            "right middle member (dashed, in front), top face h %s" % Mm3(round(W.RightMidTopH, 2)), size=2.0,
            anchor="middle", halo=True)
    sh.Text(va.X(X(front[0])), va.Y(zB) + 3.4, "front lower member", size=2.0)
    sh.Text(va.X(X(back[3])), va.Y(zB) + 3.4, "back lower member", size=2.0, anchor="end")
    yd = va.Y(zB) + 9.0
    xa, xb = va.X(X(front[3])), va.X(X(back[0]))
    for xx in (xa, xb):
        sh.Wire([(xx, yd - 1.3), (xx, yd + 1.3)], "sg")
    sh.Wire([(xa, yd), (xb, yd)], "sg")
    sh.Text((xa + xb) / 2, yd - 0.7, "measured between the lower members: %s + %s to %s" % (
        W.Mm(W.BoxD), Mm3(W.LowerGapResidual[0]), Mm3(W.LowerGapResidual[1])), size=2.2, anchor="middle",
        halo=True, weight="bold")
    sh.Text((xa + xb) / 2, yd + 3.2, "below the members' top faces (h %s): the %s frame and its feet, %s front to "
            "back; the lower front and back panels start at h %s, over them" % (
                W.Mm(F), W.Mm(W.BoxD), Mm3(round(g["feet span"], 2)), Mm3(W.LowerTrim + W.FootH)), size=2.0, anchor="middle")

    # ------------------------------------------------ B: plan through the right members
    b0, b1 = W.BoxW - 60.0, rMid[4] + 8.0
    Y = lambda y: y - b0           # noqa: E731
    yB = va.Y(zB) + 22.0
    sh.Text(Margin, yB - 3.0, "B  From above, the right side at the mount (1:%s)" % W.Fmt(S), size=TitleS,
            weight="bold")
    vb = W.View(sh, Margin + 2.0, yB, aSpan, b1 - b0, S, down=True)
    vb.Box(X(front[0]), Y(b0), X(front[3]), Y(b1), fill=KindFill["member"], stroke=0.2)
    vb.Box(X(back[0]), Y(b0), X(back[3]), Y(b1), fill=KindFill["member"], stroke=0.2)
    vb.Box(X(rMid[0]), Y(rMid[1]), X(rMid[3]), Y(rMid[4]), fill=KindFill["member"], stroke=0.2)
    bx = PanelBox("Lower side, right")
    vb.Box(X(bx[0]), Y(bx[1]), X(bx[3]), Y(bx[4]), fill=KindFill["acrylic"], stroke=0.2)
    for _, box in B.RingRails(W.LoDeck, False):
        if box[4] > b0:
            vb.Box(X(box[0]), Y(max(box[1], b0)), X(box[3]), Y(box[4]), fill=KindFill["rail"], stroke=0.15)
    for _, box in B.Posts(W.LoDeck, W.MidF0):
        if box[4] > b0:
            vb.Box(X(box[0]), Y(box[1]), X(box[3]), Y(box[4]), fill="#BBBBBB", stroke=0.2)
    for _, u, (x0, y0, _, x1, y1, _) in W.MountSpacerBoxes():
        vb.Box(X(x0), Y(y0), X(x1), Y(y1), fill=KindFill["shim"], stroke=0.25)
    for _, u, _ in W.MountBrackets():
        vb.Box(X(u - B.BracketW / 2), Y(W.BoxW + tf + spT), X(u + B.BracketW / 2), Y(W.BoxW + tf + spT + F),
               fill="none", dashed=True, stroke=0.25)
        sh.Text(vb.X(X(u)) + (3.0 if u < W.BoxD / 2 else -3.0), vb.Y(Y(b1)) + 3.2,
                "bracket, spacer (%s)" % sp, size=2.0, anchor="start" if u < W.BoxD / 2 else "end")
    sh.Text(vb.X(X(W.BoxD / 2)), vb.Y(Y((rMid[1] + rMid[4]) / 2)) + 0.8, "right middle member", size=2.0,
            anchor="middle", halo=True)
    sh.Text(vb.X(X(W.BoxD / 2)), vb.Y(Y(W.BoxW - 30)) + 0.8, "box: front at the left, right wall at the bottom",
            size=2.0, anchor="middle")
    sh.Text(Margin, vb.Y(Y(b1)) + 7.0, "Dashed: the %d mount brackets' horizontal legs, on the member." %
            len(W.MountBrackets()), size=SmallS)

    # ------------------------------------------------ C: detail at a right post, 1:1
    dy0, dy1, dz0, dz1 = W.BoxW - 24.0, rMid[4] + 4.0, zm - 24.0, zm + F + 10.0
    C = lambda y: y - dy0          # noqa: E731
    Z = lambda z: z - dz0          # noqa: E731
    xC, yC = 180.0, 34.0
    sh.Text(150.0, 27.0, "C  Right post, spacer, bracket and member (1:1)", size=TitleS, weight="bold")
    sh.Text(150.0, 30.6, "a section on the post's screw line, seen from the front", size=2.0)
    vc = W.View(sh, xC, yC, dy1 - dy0, dz1 - dz0, 1.0)
    face = W.BoxW + tf
    for b0, b1, kind in ((W.LoDeck, W.MidF0, "rail"), (W.MidF0, W.UpPlate0, "rail"), (W.UpPlate0, W.UpDeck, "plate"),
                         (W.UpDeck, W.TopIn, "rail")):
        if b1 > dz0 and b0 < dz1:
            vc.Box(C(W.BoxW - F), Z(max(b0, dz0)), C(W.BoxW), Z(min(b1, dz1)), fill=KindFill[kind], stroke=0.25)
    vc.Box(C(W.BoxW), Z(dz0), C(face), Z(min(dz1, W.LowerPanelH)), fill=KindFill["acrylic"], stroke=0.25)
    if dz1 > W.LowerPanelH:
        vc.Box(C(W.BoxW), Z(W.LowerPanelH), C(face), Z(dz1), fill=KindFill["acrylic"], stroke=0.25)
    zs = W.MountScrewZ
    vc.Box(C(face), Z(zs - W.MountSpacerH / 2), C(face + spT), Z(zs + W.MountSpacerH / 2), fill=KindFill["shim"],
           stroke=0.3)
    vc.Poly([(C(rMid[1] + u), Z(zm - v)) for u, v in W.RailProfile()], fill=KindFill["member"], stroke=0.25)
    xc = face + spT
    vc.Poly([(C(xc), Z(zm)), (C(xc + F), Z(zm)), (C(xc + F), Z(zm + t)), (C(xc + t), Z(zm + t)),
             (C(xc + t), Z(zm + F)), (C(xc), Z(zm + F))], fill=KindFill["bracket"], stroke=0.3)
    hw = headW * W.WasherM5
    vc.Box(C(W.BoxW - hi), Z(zs - 2.5), C(xc + t + hw), Z(zs + 2.5), fill="#888888", stroke=0.15)
    vc.Box(C(xc + t + hw), Z(zs - W.HeadM5 / 2), C(xc + t + hw + W.HeadM5H), Z(zs + W.HeadM5 / 2),
           fill="#BBBBBB", stroke=0.2)
    if hw:
        vc.Box(C(xc + t), Z(zs - 5.0), C(xc + t + hw), Z(zs + 5.0), fill="#DDDDDD", stroke=0.15)
    lMem = int(re.search(r"x (\d+)", scrM).group(1))
    xm = xc + W.BracketHoleIn
    vc.Box(C(xm - W.HeadM5 / 2), Z(zm + t), C(xm + W.HeadM5 / 2), Z(zm + t + W.HeadM5H), fill="#BBBBBB", stroke=0.2)
    vc.Box(C(xm - 2.5), Z(zm + t - lMem), C(xm + 2.5), Z(zm + t), fill="#888888", stroke=0.15)

    def Call(yr, zr, lines, tx, ty, anchor="start"):
        px, py = vc.X(C(yr)), vc.Y(Z(zr))
        ex = tx + (-0.6 if anchor == "start" else 0.6)
        sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width="0.15"/>'
               % (W.Fmt(px), W.Fmt(py), W.Fmt(ex), W.Fmt(ty - 0.7)))
        sh.Add('<circle cx="%s" cy="%s" r="0.35" fill="#000"/>' % (W.Fmt(px), W.Fmt(py)))
        sh.Lines(tx, ty, lines, size=2.0, lead=2.4, anchor=anchor, halo=True)

    lx, rx = vc.X(C(dy0)) - 3.0, vc.X(C(dy1)) + 3.0
    top = vc.Y(Z(dz1))
    upper = zs > W.UpDeck
    Call(W.BoxW - F / 2, dz1 - 4, ["%s post (%s)" % (("upper", ItemNo("cut", "Upper post")) if upper else
                                                     ("lower", ItemNo("cut", "Lower post")))], lx, top + 4.0, "end")
    Call(W.BoxW - F / 2, (max(W.MidF0, dz0) + min(W.UpPlate0, dz1)) / 2, ["mid ring"], lx, top + 14.0, "end")
    Call(W.BoxW + tf / 2, zs + 8, ["%s (%s)," % (W.MountPanelOf("right").lower(), ItemNo("panel", W.MountPanelOf("right"))),
                                   "%s x %s slot" % (W.Mm(W.HoleM5), W.Mm(W.MountSlotL))], lx, top + 30.0, "end")
    Call(xc + t + hw + W.HeadM5H / 2, zs + W.HeadM5 / 2,
         ["%s, %d flat washer%s under" % (scrP, headW, "" if headW == 1 else "s"),
          "the head; tip %s..%s past the" % (W.Mm(round(lo, 1)), W.Mm(hi)), "post face (ScrewFits)"], rx, top + 1.0)
    Call(face + spT / 2, zs - W.MountSpacerH / 2 + 1, ["spacer (%s), %s nominal:" % (sp, W.Mm(spT)),
                                                       "5052 or printed, %s%s hole" % (W.Dia, W.Mm(W.HoleM5))],
         rx, top + 10.0)
    Call(xm + 2, zm + t + W.HeadM5H, ["%s into the member's T-nut" % scrM], rx, top + 17.0)
    Call(xc + F - 3, zm + t / 2, ["mount bracket (%s)" % ItemNo("bracket")], rx, top + 21.0)
    Call(rMid[4] - 3, zm - 3, ["right middle member,", "top face h %s" % Mm3(round(W.RightMidTopH, 2))], rx, top + 26.0)
    OpenBox(sh, Margin, vb.Y(Y(b1)) + 10.0, 132.0)
    yN = vc.Y(Z(dz0)) + 9.0
    sh.Text(150.0, yN, "Spacer drawn at its nominal %s; the two socket heads overlap in the corner, as on sheet 5."
            % W.Mm(spT), size=2.0)

    # ------------------------------------------------ notes
    nx = 150.0
    sh.Text(nx, yN + 6.0, "Fit, in order", size=TitleS, weight="bold")
    Bullets(sh, nx, yN + 10.0, [
        "Measure first, at both box ends: the right middle member's inner face from the right panels' outer face "
        "line (the play), and the %s's acrylic with calipers. Make the %d spacers (%s), one block "
        "each, to the play within %s (%s nominal, PROVISIONAL); play %s or less: none. Play below 0: stop, send the "
        "readings to the control box lead." % (W.MountPanelOf("right").lower(), len(W.MountSpacerBoxes()), sp,
                                               W.Mm(SpacerTol), W.Mm(spT),
                                               W.Mm(SpacerTol)),
        "Set the right middle member's top face to %s, over the bench at both ends (the slot takes %s%s)."
        % (W.MidTopText(), "\u00b1", W.Mm((W.MountSlotL - W.HoleM5) / 2)),
        "The box stands on its %d feet (%s, %s) on the bench between the lower front and back members (ADR-0036). "
        "Centre the frame front to back (about %s each side, feeler or shim card) before tightening the right "
        "brackets: their T-nuts' clamp on the member is all that holds Y, inside the %s the lower members leave. "
        "The mount locates the box; it is not structural." % (len(W.FootCentres), ft, FootText(),
                                                              Mm3(W.BoxFrontGap), Mm3(round(g["frame gap"], 2))),
        "At each right post: the spacer under the vertical leg, %s with %d flat washer%s under the head "
        "(nominal) through leg, spacer and the panel's %s x %s slot into the post's roll-in T-nut; the horizontal "
        "leg on the member, %s into a roll-in T-nut in the member. Washers: %s." % (
            scrP, headW, "" if headW == 1 else "s", W.Mm(W.HoleM5), W.Mm(W.MountSlotL), scrM,
            W.MountWasherText("right")),
        "Taking the box out: unplug the mains cord first, take both brackets off, lift %s and slide it forward "
        "under the front middle member (its underside at h %s or more); sheet 5." % (
            W.Mm(W.LiftL), Mm3(round(g["front middle least h"], 3)))],
        98, size=2.1)
    return sh


# ---------------------------------------------------------------- output

def Build():
    return [BuildExploded(), BuildTables(), BuildLowerSteps(), BuildUpperSteps(), BuildFinalSteps(),
            BuildGantryFit()]


def SvgName(page):
    return "box_assembly_%d_letter.svg" % page


def FindEdge():
    for p in (shutil.which("msedge"), r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if p and os.path.exists(p):
            return p
    raise FileNotFoundError("Microsoft Edge not found; print the SVGs to PDF by hand (docs/wiring/README.md)")


def MakePdf(svgs, pdf):
    """Print the pages into one PDF through headless Edge, one SVG a page on an 11 x 8.5 in page with no
    margin, and wait until the file stops growing: Edge can still be writing when its call returns."""
    body = []
    for s in svgs:
        s = re.sub(r"^<\?xml[^>]*>\s*", "", s)
        body.append('<div class="pg">%s</div>' % s)
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>@page{size:11in 8.5in;margin:0}'
            'html,body{margin:0;padding:0}div.pg{width:11in;height:8.5in;overflow:hidden;'
            'page-break-after:always;break-after:page}div.pg:last-child{page-break-after:auto;break-after:auto}'
            'svg{display:block}</style></head><body>%s</body></html>' % "".join(body))
    tmp = tempfile.mkdtemp(prefix="rmr_box_assembly_")
    page = os.path.join(tmp, "box_assembly.html")
    with open(page, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    if os.path.exists(pdf):
        os.remove(pdf)
    try:
        try:
            run = subprocess.run([FindEdge(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                                  "--user-data-dir=" + os.path.join(tmp, "profile"),
                                  "--print-to-pdf=" + os.path.abspath(pdf), "file:///" + page.replace("\\", "/")],
                                 check=False, capture_output=True, timeout=180)
        except subprocess.TimeoutExpired:
            raise RuntimeError("Edge did not return within 180 s printing %s" % pdf)
        last, stable = -1, 0
        for _ in range(120):
            size = os.path.getsize(pdf) if os.path.exists(pdf) else -1
            stable = stable + 1 if size == last and size > 0 else 0
            if stable >= 3:
                break
            last = size
            time.sleep(0.5)
        else:
            raise RuntimeError("Edge did not finish writing %s (exit %d): %s" % (
                pdf, run.returncode, run.stderr.decode("utf-8", "replace")[-400:]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def CheckPdf(pdf):
    """Read the PDF back with PyMuPDF: the page count, Letter landscape pages, and on each page its page
    marker and its title."""
    import pymupdf
    doc = pymupdf.open(pdf)
    if doc.page_count != Pages:
        raise ValueError("%s has %d pages, %d expected" % (pdf, doc.page_count, Pages))
    titles = ["exploded view", "parts and fasteners", "lower module", "upper module", "join the modules",
              "fit in the gantry"]
    for i, p in enumerate(doc):
        if abs(p.rect.width - 792) > 1 or abs(p.rect.height - 612) > 1:
            raise ValueError("page %d is %.0f x %.0f pt, not Letter landscape" % (i + 1, p.rect.width, p.rect.height))
        text = p.get_text()
        for want in ("Page %d of %d" % (i + 1, Pages), titles[i]):
            if want not in text:
                raise ValueError("page %d of %s does not read back %r" % (i + 1, pdf, want))
    t2 = doc[1].get_text()
    for nm in CutNames:
        if nm not in t2:
            raise ValueError("page 2 does not read back the part %r" % nm)
    if "to the play within" not in doc[5].get_text() or "OPEN" not in doc[1].get_text():
        raise ValueError("pages 2 and 6 do not read back the spacer note and the open items")
    # numbers: every 2020 cut length with its inches, the bracket total, and the gap between the members
    words = set(t2.replace("(", " ").replace(")", " ").split())
    for nm, n, L, _ in W.CutPieces():
        if W.Mm(L) not in words or W.Inch32(L).split()[-1] not in words:
            raise ValueError("page 2 does not read back %s's %s mm (%s in)" % (nm, W.Mm(L), W.Inch32(L)))
    if str(len(B.Brackets()) + len(B.MountBracketSolids())) not in words:
        raise ValueError("page 2 does not read back the bracket count")
    t6 = doc[5].get_text()
    for want in ("%s + %s to %s" % (W.Mm(W.BoxD), Mm3(W.LowerGapResidual[0]), Mm3(W.LowerGapResidual[1])),
                 "h %s" % Mm3(round(W.RightMidTopH, 2))):
        if want not in t6:
            raise ValueError("page 6 does not read back %r" % want)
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
    if "--pdf" in sys.argv:
        pdf = os.path.join(outDir, "box_assembly_letter.pdf")
        MakePdf(svgs, pdf)
        print("wrote %s: %d pages read back with PyMuPDF" % (pdf, CheckPdf(pdf)))


if __name__ == "__main__":
    Main()
