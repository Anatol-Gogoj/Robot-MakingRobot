# Builds the printed cover for the control box's bare 24 V supply board (issue 581) and checks it.
#
# The board carries up to about 340 V DC, also for a time after unplugging. It stays unpowered until the FINISHED cover,
# printed solid in a material rated UL 94 V-0, is screwed on. A trial cover in PLA is for looking at the fit with the cord
# out, and is taken out of the box afterwards.
#
# The board's sizes are in tools/psu_board.py and nowhere else. After measuring, edit that one file and run this again.
# While one size there is ASSUMED, or has no value, every part, model and template says FIT_ONLY_NOT_FOR_USE in its name and
# the parts have the words engraved. With all sizes MEASURED it writes the trial set (still marked, N0.4_PLA) and the final
# set (N0.4_PC-FR). A run first removes its older files, so a refused board leaves none behind.
#
# Run with freecadcmd, never in the GUI:
#   freecadcmd tools/build_psu_cover.py
# RMR_PSU_MODE  build (default): build, check, write to CAD/13_control_box (or RMR_CAD_OUT)
#               selftest: break the model on purpose, one rule at a time; every rule must notice
#               sweep: which board sizes fit the box; writes 13-20_PSU_cover_v01_sizes.txt
# RMR_PSU_SHARE "0/2" and "1/2" split the cases of selftest or sweep over two runs; a sweep writes its file only when whole
# The last line is "RESULT: PASS" or "RESULT: FAIL". freecadcmd's exit code is always 0, so read that line.
#
# The pieces:
#   hood            front wall, both side walls and roof up to the terminals; air slots left (from 30 up, over the wires that
#                   run beside it), front and right; the hatch's opening. Two screws, from under the base plate into its
#                   front corners.
#   terminal cover  back wall, side walls and roof over the terminals. It drops over the hood's 12 mm tongue, so the hood's
#                   back end cannot lift, and has two screws into its back corners. One 4 mm slot for each wire, the mains
#                   wires apart from the 24 V wires, and a shelf over each group to tie it to.
#   hatch           a plate on the hood's right side, four screws from outside, for the capacitor check. It is reached
#                   through the lower right panel's opening.
# Order, cord out: upper plate off, the mid ring's front right corner bracket out; board in, FG longer than L and N inside
# the cover, so that it pulls out last; V-0 film into the hood; hood in, terminal cover down over the wires, four screws from
# below, bracket back. The hatch's pad stands out further than the gap beside the mid ring, so the hood comes down 5 further
# left (WayIn). The report gives the steps, and the rule "way" measures the gaps on the whole way.
#
# Axes. draw_wiring's x runs from the box's front to its back and its y from left to right, z up: that set is left-handed.
# FreeCAD's is right-handed, so as in tools/build_box_model.py the model's X is that y and its Y is that x. Every helper here
# takes draw_wiring's (x, y, z) and P() turns them, so no part comes out mirrored. z = 0 is the base plate's TOP face.

import math
import os
import shutil
import sys
import tempfile
import traceback

import FreeCAD as App
import Mesh
import Part

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)
OutDir = os.environ.get("RMR_CAD_OUT") or os.path.join(os.path.dirname(Here), "CAD", "13_control_box")
Mark = "FIT_ONLY_NOT_FOR_USE"
Assembly = "13-20_PSU_cover_v01"
PartNames = {"hood": "13-21_PSU_cover_hood_v01", "terminal cover": "13-22_PSU_cover_terminals_v01",
             "hatch": "13-23_PSU_cover_hatch_v01"}


def DropOld():
    """Removes this script's own files of both sets, so that no part or template outlives the sizes it was built for."""
    stuck = []
    for mark, tail in (("", "PC-FR"), ("_" + Mark, "PLA")):
        base = os.path.join(OutDir, Assembly + mark)
        names = [os.path.join(OutDir, n + mark + "_1pcs_N0.4_" + tail + ".step") for n in PartNames.values()]
        for f in names + [base + e for e in (".FCStd", "_assembly.step", "_checks.txt", "_base_plate_holes_template.pdf")]:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except OSError as e:
                stuck.append("%s (%s)" % (f, e.strerror))
    if stuck:
        raise RuntimeError("OLD FILES STILL THERE, delete them by hand, do not print them: " + "; ".join(stuck))


for _m in ("psu_board", "draw_wiring"):
    sys.modules.pop(_m, None)
try:
    import psu_board as B
    import draw_wiring as W
except Exception:                                                    # a slip while typing the sizes in: no old cover may stay
    traceback.print_exc()
    try:
        if os.environ.get("RMR_PSU_MODE", "build") == "build":
            DropOld()
    finally:
        print("RESULT: FAIL (psu_board.py or draw_wiring.py does not load)", flush=True)
    raise
Share = tuple(int(k) for k in os.environ.get("RMR_PSU_SHARE", "0/1").split("/"))   # this run's part of the cases
Fonts = ("C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf")

# Rules the checks hold the model to. They are written here a second time on purpose: the model reads Design below, so a
# wrong number there cannot excuse itself.
RuleAir, RuleFilmAir, RuleWall, RuleLap, RuleOpen = 10.0, 3.0, 3.0, 10.0, 4.0     # issue 581
RuleInsert, RuleGap, RuleLow, RuleUnder = 5.0, 2.0, 30.0, 5.0                      # the control box lead, 2026-12-23
RuleArea = 2800.0                  # mm2 open on each side (issue 581: 28 cm2)
RuleHeightSum = 26.6               # 12 standoff + 1.6 board + 10 air + 3 wall (issue 581)
RuleFanBar, RuleFanBarLong = 2.0, 30.0             # the bars in front of the fans, and their free length (the control box lead)
RuleFanArea = 1000.0               # mm2 of them straight in front of each fan, which stands 1 mm off
RulePost = 1.5                     # round the insert of a cover screw
RuleAbove, RuleAround = 4.0, 1.0
FrontBracket = "mid ring corner, front right"      # the one bracket that comes out for the hood
RuleGroups = 10.0                  # between the mains wires' slots and the 24 V wires' slots
RuleBridge = 15.0                  # the longest flat bridge a print may have without support
RuleOverhang = 45.0
RuleBed = W.OpPrintBed - 6.0       # the owner's Bambu P1S, as the operator panel's parts
LaneEnd = 184.7                    # builder 571, 2026-12-23: the wires beside K2 and K3 need y up to here
FreeFront = 4.0                    # a slot with a part closer than its own width in front of it counts as blocked

# What the model itself decides. SlotW, Rib, SlotL, AreaRight, HatchLap, HatchZ0 and Lap may be given too: they go to
# psu_board.CoverOutside(), which places the joint, the hatch and the slots.
Design = {
    "Wall": B.Wall,
    "FilmLift": 1.5,                                  # plastic over the board's insulating film stands this far off the plate
    "PostH": 8.0, "InsertDeep": 6.0, "HatchInsertDeep": 5.0,
    "HatchPlug": B.HatchPlug, "ShelfOut": 9.0, "ShelfT": 3.0, "TieW": 5.5, "TieT": 2.5,
}


def P(x, y, z):
    """draw_wiring's (x, y, z) as a point of the model."""
    return App.Vector(y, x, z)


def Bx(x0, y0, z0, x1, y1, z1):
    if min(x1 - x0, y1 - y0, z1 - z0) <= 1e-6:
        raise ValueError("empty box %s" % ((x0, y0, z0, x1, y1, z1),))
    return Part.makeBox(y1 - y0, x1 - x0, z1 - z0, P(x0, y0, z0))


def CylZ(x, y, z0, z1, d):
    return Part.makeCylinder(d / 2, z1 - z0, P(x, y, z0))


def CylY(x, y0, y1, z, d):
    """A cylinder along draw_wiring's y, that is from left to right."""
    return Part.makeCylinder(d / 2, y1 - y0, P(x, y0, z), App.Vector(1, 0, 0))


def Prism(pts, move):
    """The polygon pts, each (x, y, z), swept by move (dx, dy, dz)."""
    v = [P(*p) for p in pts]
    return Part.Face(Part.makePolygon(v + [v[0]])).extrude(P(*move))


def Fuse(shapes):
    s = shapes[0].fuse(shapes[1:]) if len(shapes) > 1 else shapes[0]
    return s.removeSplitter()


def Room():
    """The room (x0, y0, x1, y1): front ring, the end of the wire lane beside K2 and K3, mains duct, right ring. draw_wiring's
    SupplyRoom() settles it; without one, as before issue 571's next layout, the lane's end is LaneEnd."""
    if hasattr(W, "SupplyRoom"):
        return tuple(W.SupplyRoom())
    lower = [s for s in W.DeckSolids() if s["deck"] == "lower"]
    duct = [s["box"] for s in lower if s["kind"] == "duct" and s["mains"]][0]
    return (W.Frame, LaneEnd - B.Around, duct[0], W.BoxW - W.Frame)


class Model:
    """The cover for one set of board sizes. sizes overrides psu_board's Board, design overrides Design, caps the probe
    points."""

    def __init__(self, sizes=None, design=None, caps=None):
        self.d = d = dict(Design)
        d.update(design or {})
        self.room = Room()
        self.other = bool(sizes)                                    # not the board that draw_wiring draws
        if abs(B.WindowFrom - W.Frame) > 0.05 or abs(B.Value("RingUnder") - W.MidF0 + W.LoDeck) > 0.5:
            raise ValueError("psu_board has the lower panel's opening at %s to %s, draw_wiring at %.1f to %.1f: the drawing must show the real box first"
                             % (B.WindowFrom, B.Value("RingUnder"), W.Frame, W.MidF0 - W.LoDeck))
        self.laneTall = getattr(W, "SupplyStack", B.LaneTall)        # the wires tied beside K2 and K3
        self.edge = self.room[1] + B.Around                         # nothing of the cover may stand left of this
        self.caps = list(caps or B.CapPoints)
        self.g = g = B.CoverOutside(self.room, sizes, self.caps, design)
        self.why = list(g["why"])
        self.notes = []
        v = g["sizes"]
        x0, y0, x1, y1 = self.box = g["box"]
        self.H = H = g["height"]
        t = d["Wall"]
        by1 = g["board"][3]
        self.xs = xs = g["joint"]
        root0 = g["root"]              # the hood ends at xs, its tongue thickens from root0
        lap, slit, play = d.get("Lap", B.Lap), B.Slit, B.Play
        z0, z1 = v["Standoff"] - v["TailLength"], max(v["PartTop"], v["SinkTop"])
        lives = [Bx(q[0], q[1], z0, q[2], q[3], z1) for q in g["lives"]]
        self.live = Fuse(lives)
        lx0, ly0, lx1, ly1 = g["outline"]
        self.whole = Bx(lx0, ly0, z0, lx1, ly1, z1)                 # the board with all that sticks out, live or not
        r = RuleAir                                                 # the insulating film reaches this far past the board
        film = Fuse([Bx(lx0 - r, ly0, 0, lx1 + r, ly1, d["FilmLift"]), Bx(lx0, ly0 - r, 0, lx1, ly1 + r, d["FilmLift"])]
                    + [CylZ(cx, cy, 0, d["FilmLift"], 2 * r) for cx in (lx0, lx1) for cy in (ly0, ly1)])
        self.film = []                                              # (name, zone lined with V-0 film)

        # ---- hood
        hood = Bx(x0, y0, 0, xs, y1, H).cut(Bx(x0 + t, y0 + t, -1, xs + 1, y1 - t, H - t))
        c0, c1 = play, play + t

        def Inside(a, off, zlow=-1.0):
            """The cavity's section at x = a, off in from the walls and the roof, as a closed wire."""
            q = [P(a, y0 + t + off, zlow), P(a, y1 - t - off, zlow), P(a, y1 - t - off, H - t - off), P(a, y0 + t + off, H - t - off)]
            return Part.makePolygon(q + [q[0]])
        plug = Bx(root0, y0 + t, 0, xs, y1 - t, H - t)
        plug = plug.cut(Part.makeLoft([Inside(root0, 0.0), Inside(xs - B.Root, c1)], True, True))
        plug = plug.cut(Bx(xs - B.Root, y0 + t + c1, -1, xs + 1, y1 - t - c1, H - t - c1))
        tongue = Bx(xs, y0 + t + c0, 0, xs + lap + slit, y1 - t - c0, H - t - c0).cut(
            Bx(xs - 1, y0 + t + c1, -1, xs + lap + 2, y1 - t - c1, H - t - c1))
        lift = Bx(root0 - 1, y0 + t + 1e-3, -1, xs + lap + 2, y1 - t - 1e-3, d["FilmLift"])
        tongue = plug.fuse(tongue).cut(lift)
        self.film.append(("tongue", Bx(root0 - 0.01, y0 + t - 0.01, 0, xs + lap + 1, y1 - t + 0.01, H - t + 0.01)))
        if "front" in g["film"]:
            self.film.append(("front wall", Bx(x0 - 1, y0 - 1, -1, x0 + t + 0.01, y1 + 1, H - t)))
            self.notes.append("The front wall stands closer than 10 to live metal: line it with V-0 film. It has no slots.")
        posts, holes, self.screws = {"hood": [], "terminal cover": []}, {"hood": [], "terminal cover": []}, []
        rh = B.Boss
        for (cx, cy, needsFilm, _), piece, name in zip(g["screws"], ("hood", "hood", "terminal cover", "terminal cover"),
                                                    ("front left", "front right", "back left", "back right")):
            ax = (x0 + 0.5, cx) if piece == "hood" else (cx, x1 - 0.5)
            ay = (y0 + 0.5, cy) if cy < (y0 + y1) / 2 else (cy, y1 - 0.5)
            top = d["PostH"] if piece == "hood" else H - 0.5
            sx, ox = (rh, ax[0]) if piece == "hood" else (-rh, ax[1])
            sy, oy = (rh, ay[0]) if cy < (y0 + y1) / 2 else (-rh, ay[1])
            # one outline: a block in the corner with a round edge toward the board
            q = [P(ox, oy, 0), P(cx + sx, oy, 0), P(cx + sx, cy, 0), P(cx, cy + sy, 0), P(ox, cy + sy, 0)]
            arc = Part.Arc(q[2], P(cx + sx * math.sqrt(0.5), cy + sy * math.sqrt(0.5), 0), q[3]).toShape()
            post = Part.Face(Part.Wire([Part.makeLine(q[0], q[1]), Part.makeLine(q[1], q[2]), arc, Part.makeLine(q[3], q[4]),
                                        Part.makeLine(q[4], q[0])])).extrude(App.Vector(0, 0, top))
            # the film's round corner can just touch the round edge: a cut along that line leaves a stray edge and no mesh
            posts[piece].append(post.cut(film) if post.common(film).Volume > 0.05 else post)
            holes[piece].append(CylZ(cx, cy, -1, d["InsertDeep"], B.InsertHole))
            self.screws.append({"name": name, "at": (cx, cy), "film": needsFilm, "insert": CylZ(cx, cy, 0, B.InsertL, B.InsertD),
                                "screw": CylZ(cx, cy, -W.BasePlateT - 2.4, 6.0 - W.BasePlateT, 3.0)})
            if needsFilm:
                self.film.append(("%s screw post" % name, Bx(cx - rh - 0.01, cy - rh - 0.01, -1, cx + rh + 0.01, cy + rh + 0.01, top + 0.01)))
                self.notes.append("The %s screw's boss: V-0 film over its whole side toward the board, folded under the boss, where the "
                                  "screw goes through it and holds it." % name)

        # ---- the hatch and its pad, in the band between the bottom ring and the mid ring
        (p0, hz0, p1, hz1), (hx0, zo0, hx1, zo1) = g["hatch"]["box"], g["hatch"]["opening"]
        pad = (p0, p1)
        self.hatchOpening = (hx0, zo0, hx1, zo1)
        a, b = B.FanSize / 2, B.FanThick / 2
        self.fans = [Bx(f[0] - a, f[1] - b, f[2] - a, f[0] + a, f[1] + b, f[2] + a) for f in g["fans"]]
        self.bracketOut = FrontBracket
        yo = y1 + B.PadT
        padShape = Prism([(pad[0] - B.PadT, y1 - 0.5, hz0), (pad[0] - B.PadT, y1, hz0), (pad[0], yo, hz0), (pad[1], yo, hz0),
                          (pad[1], y1 - 0.5, hz0)], (0, 0, hz1 - hz0))
        ch = max(0.0, (zo1 - zo0 - RuleBridge + 0.5) / 2)

        def Opening(y, deep, k):
            """The hatch opening's outline, k smaller all round, from y on over deep."""
            a, b, e, f, c = hx0 + k, hx1 - k, zo0 + k, zo1 - k, ch + 0.4142 * k - k if ch else 0.0
            q = [(a, e), (b - c, e), (b, e + c), (b, f - c), (b - c, f), (a, f)] if c > 0 else [(a, e), (b, e), (b, f), (a, f)]
            return Prism([(p[0], y, p[1]) for p in q], (0, deep, 0))
        hole = Opening(y1 - t - 1, t + B.PadT + 2, 0.0)
        s = B.HatchScrewIn
        self.hatchScrews = [(px, pz) for px in (pad[0] + s, pad[1] - s) for pz in (hz0 + s, hz1 - s)]
        hatch = Fuse([Bx(pad[0], yo, hz0, pad[1], yo + B.HatchT, hz1), Opening(yo - d["HatchPlug"], d["HatchPlug"] + 0.5, B.HatchPlay)])
        padHoles = []
        for px, pz in self.hatchScrews:
            hatch = hatch.cut(CylY(px, yo - 1, yo + B.HatchT + 1, pz, 3.4))
            padHoles.append(CylY(px, yo - d["HatchInsertDeep"], yo + 1, pz, B.InsertHole))
            self.screws.append({"name": "hatch", "at": (px, pz), "film": False, "insert": CylY(px, yo - B.InsertL, yo, pz, B.InsertD),
                                "screw": Fuse([CylY(px, yo + B.HatchT - 8.0, yo + B.HatchT, pz, 3.0),
                                               CylY(px, yo + B.HatchT, yo + B.HatchT + 2.4, pz, 5.6)])})
        self.pad, self.padZ, self.hatchFace = pad, (hz0, hz1), yo + B.HatchT

        # ---- air slots
        w, rib = d.get("SlotW", B.SlotW), d.get("Rib", B.Rib)
        self.grille = g["grille"]
        slots = [Bx(a, y0 - 1, z, b, y0 + t + 0.5, y) for a, z, b, y in g["slots"]["left"]]
        slots += [Bx(a, y1 - t - 0.5, z, b, y1 + 0.5, y) for a, z, b, y in g["slots"]["right"]]
        slots += [Bx(x0 - 1, a, z, x0 + t + 0.5, b, y) for a, z, b, y in g["slots"]["front"]]
        hood = Fuse([hood, tongue, padShape] + posts["hood"])
        hood = (hood.cut(Part.makeCompound(slots)) if slots else hood).cut([hole] + padHoles + holes["hood"])

        # ---- terminal cover
        xt = xs + slit
        cover = Bx(xt, y0, 0, x1, y1, H).cut(Bx(xt - 1, y0 + t, -1, x1 - t, y1 - t, H - t))
        zt = max(v["TerminalTop"], W.DuctTall[W.DuctNarrow] + max(od for _, od in B.Wires24 + B.WiresMains) + 1.5)      # over the duct's wall
        self.exits, shelves, cuts = {}, [], []
        for group, wires, at in (("24 V", B.Wires24, B.Wires24At), ("mains", B.WiresMains, B.WiresMainsAt)):
            yc, pitch = by1 - at, w + rib
            ys = [yc + (i - (len(wires) - 1) / 2.0) * pitch for i in range(len(wires))]
            for y in ys:
                cuts.append(Bx(x1 - t - 1, y - w / 2, -1, x1 + 0.5, y + w / 2, zt))
            e0, e1 = ys[0] - w / 2, ys[-1] + w / 2
            z0 = zt + 1.0
            out, half = d["ShelfOut"], d["TieT"] + 3.0
            s0, s1 = e0 - half - 1.0, e1 + half + 1.0
            shelves.append(Prism([(x1 - 0.5, s0, z0), (x1 + out, s0, z0), (x1 + out, s0, z0 + d["ShelfT"]),
                                  (x1, s0, z0 + d["ShelfT"] + out), (x1 - 0.5, s0, z0 + d["ShelfT"] + out)], (0, s1 - s0, 0)))
            for y in (e0 - 1.0 - d["TieT"], e1 + 1.0):
                cuts.append(Bx(x1 + 1.5, y, z0 - 1, x1 + 1.5 + d["TieW"], y + d["TieT"], z0 + d["ShelfT"] + out + 1))
            self.exits[group] = {"y": ys, "wires": wires, "span": (e0, e1), "shelf": (s0, s1), "top": zt}
            if z0 + d["ShelfT"] + out > H:
                self.why.append("terminals: the tie shelf over the wires would stand over the roof")
        cover = Fuse([cover] + posts["terminal cover"] + shelves).cut(cuts + holes["terminal cover"])
        self.parts = {"hood": hood, "terminal cover": cover, "hatch": hatch}

    # ------------------------------------------------------------ what stands round the cover
    def Neighbors(self):
        """[(name, box)] over the base plate's top: the lower deck's parts, the rings, the posts and the corner brackets."""
        out = []
        for s in W.DeckSolids():
            if s["deck"] != "lower" or s["key"] in ("PSU24", "PSU") or (s["kind"] == "rail" and s["block"] == "PSU"):
                continue
            b = s["box"]
            out.append((s["label"] or s["key"] or s["block"] + " rail", (b[0], b[1], 0.0, b[2], b[3], s["top"])))
        f, mid, up = W.Frame, W.MidF0 - W.LoDeck, W.UpPlate0 - W.LoDeck
        v = self.g["sizes"]
        for name, z0, z1, a, b in (("bottom ring", 0.0, f, 0.0, 0.0), ("mid ring", mid, up, v["RingFrontIn"], v["RingRightIn"])):
            out += [(name + ", front", (a, 0.0, z0, f + a, W.BoxW, z1)), (name + ", right", (0.0, W.BoxW - f - b, z0, W.BoxD, W.BoxW - b, z1))]
        out.append(("post, front right", (0.0, W.BoxW - f, f, f, W.BoxW, mid)))
        out.append(("upper plate", (0.0, 0.0, up, W.BoxD, W.BoxW, up + W.UpPlateT)))
        for name, b in W.CornerBrackets():
            if "right" in name and "upper" not in name and "lid" not in name:
                out.append((name, (b[0], b[1], b[2] - W.LoDeck, b[3], b[4], b[5] - W.LoDeck)))
        return out

    def PrintPose(self, name, shape=None):
        """A piece as it goes on the bed: the hood on its front wall, the terminal cover on its roof, the hatch on its outside."""
        s = (shape or self.parts[name]).copy()
        axis, ang = {"hood": ((1, 0, 0), 90), "terminal cover": ((1, 0, 0), 180), "hatch": ((0, 1, 0), 90)}[name]
        s.rotate(App.Vector(0, 0, 0), App.Vector(*axis), ang)
        b = s.BoundBox
        s.translate(App.Vector(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin))
        return s


# ---------------------------------------------------------------- checks
def BoxGap(a, b):
    """The clear distance between two axis-parallel boxes, along the axis that parts them most; negative if they overlap."""
    return max(max(b[k] - a[k + 3], a[k] - b[k + 3]) for k in range(3))


def Dist(a, b):
    """The least distance of two shapes. FreeCAD's search fails on some cut solids; then face by face, which gives the same
    for shapes that do not hold each other. A face that fails too raises."""
    try:
        return a.distToShape(b)[0]
    except RuntimeError:
        if not a.Faces:
            raise
        if a.common(b).Volume > 1e-6:
            return 0.0
        return min(f.distToShape(q)[0] for f in a.Faces for q in b.Faces)


def MeshFault(shape):
    """What is wrong with the mesh that a slicer or a renderer makes of the shape, or "" if it is closed and as large as it."""
    m = Mesh.Mesh(shape.tessellate(0.1))
    if not m.isSolid():
        return "open mesh"
    off = abs(m.Volume - shape.Volume) / shape.Volume
    return "" if off < 0.005 else "mesh %.1f %% off in volume" % (100 * off)


def Section(model, side, depth=RuleWall / 2):
    """The openings of one side of the closed cover, found from the solids and not from the list of cuts: the faces that
    hood and terminal cover leave open at that depth in the wall, its middle by default. Returns (faces, inward normal)."""
    x0, y0, x1, y1 = model.box
    H, h = model.H, depth
    q = {"left": ([(x0, y0 + h, 0), (x1, y0 + h, 0), (x1, y0 + h, H), (x0, y0 + h, H)], (0, 1, 0)),
         "right": ([(x0, y1 - h, 0), (x1, y1 - h, 0), (x1, y1 - h, H), (x0, y1 - h, H)], (0, -1, 0)),
         "front": ([(x0 + h, y0, 0), (x0 + h, y1, 0), (x0 + h, y1, H), (x0 + h, y0, H)], (1, 0, 0)),
         "back": ([(x1 - h, y0, 0), (x1 - h, y1, 0), (x1 - h, y1, H), (x1 - h, y0, H)], (-1, 0, 0)),
         "roof": ([(x0, y0, H - h), (x1, y0, H - h), (x1, y1, H - h), (x0, y1, H - h)], (0, 0, -1))}[side]
    v = [P(*p) for p in q[0]]
    face = Part.Face(Part.makePolygon(v + [v[0]]))
    left = face.cut([model.parts["hood"], model.parts["terminal cover"]])
    return [f for f in left.Faces if f.Area > 1e-4], P(*q[1])


def Dims(face):
    b = face.BoundBox
    return sorted((b.XLength, b.YLength, b.ZLength))[1:]


def Overhangs(shape):
    """[(what, z)] of down-facing surfaces in print pose, steeper than RuleOverhang, that nothing carries. A flat ceiling
    passes only as a bridge: at most RuleBridge long with material under both of its ends. A round hole up to 6 across
    prints as it is."""
    lim = math.cos(math.radians(RuleOverhang)) + 1e-3
    bad = []
    solid = shape.Solids[0] if len(shape.Solids) == 1 else shape
    for f in shape.Faces:
        b = f.BoundBox
        if b.ZMax < 1e-3:
            continue
        surf = f.Surface
        if surf.TypeId == "Part::GeomCylinder" and surf.Radius <= 3.0:
            continue
        pts, tris = f.tessellate(0.1)
        steep = None
        for t in tris:
            c = (pts[t[0]] + pts[t[1]] + pts[t[2]]) * (1.0 / 3.0)
            u, v = surf.parameter(c)
            if f.normalAt(u, v).z < -lim and c.z > 1e-3:
                steep = c
                break
        if steep is None:
            continue
        ok = False
        if surf.TypeId == "Part::GeomPlane" and b.ZLength < 1e-3:
            z, xm, ym = b.ZMin - 0.2, f.CenterOfMass.x, f.CenterOfMass.y
            for length, p, q in ((b.XLength, App.Vector(b.XMin - 0.3, ym, z), App.Vector(b.XMax + 0.3, ym, z)),
                                 (b.YLength, App.Vector(xm, b.YMin - 0.3, z), App.Vector(xm, b.YMax + 0.3, z))):
                ok = ok or (length <= RuleBridge + 1e-6 and solid.isInside(p, 1e-4, True) and solid.isInside(q, 1e-4, True))
        if not ok:
            bad.append(("%s %.1f x %.1f" % (surf.TypeId.replace("Part::Geom", "").lower(), b.XLength, b.YLength), steep.z))
    return bad


def Checks(m, only=None):
    """[(rule, passed, text)]. The rules look at the solids; only names the ones to run."""
    out = []
    hood, cover, hatch = (m.parts[k] for k in ("hood", "terminal cover", "hatch"))
    x0, y0, x1, y1 = m.box
    H, live, v = m.H, m.live, m.g["sizes"]

    def Run(rule):
        return only is None or rule in only

    def Say(rule, ok, text):
        out.append((rule, bool(ok), text))

    if Run("place"):
        Say("place", not m.why, "; ".join(m.why) if m.why else "the sizes leave room for the cover, its screws and its hatch")
    if Run("solid"):
        ok = all(len(s.Solids) == 1 and s.isValid() for s in m.parts.values())
        Say("solid", ok, "each piece is one valid solid: " + ", ".join("%s %d" % (k, len(s.Solids)) for k, s in m.parts.items()))

    if Run("mesh"):
        bad = ["%s: %s" % (k, MeshFault(s)) for k, s in m.parts.items() if MeshFault(s)]
        Say("mesh", not bad, "each piece makes a closed mesh of its own volume, for the slicer" if not bad else "; ".join(bad))

    if Run("air"):
        # cut the film zones off each piece: what is left keeps RuleAir, what is inside a zone keeps the film's distance
        least, filmLeast = (1e9, ""), (1e9, "")
        zones = Fuse([z for _, z in m.film]) if m.film else None
        lost = 0.0                                                   # plastic that is in neither part: a failed cut must not pass
        for k, s in m.parts.items():
            bare = s.cut(zones) if zones else s
            if bare.Faces:
                least = min(least, (Dist(bare, live), k))
            lined = s.common(zones) if zones else Part.Shape()
            inZone = lined.Volume if lined.Faces else 0.0
            lost = max(lost, abs(s.Volume - inZone - (bare.Volume if bare.Faces else 0.0)))
            if inZone > 1e-3:
                filmLeast = min(filmLeast, (Dist(lined, live) - B.FilmT, k))
        Say("air", least[0] >= RuleAir - 1e-4, "bare plastic to live metal: %.2f (%s), %.0f wanted" % (least + (RuleAir,)))
        Say("air", lost < 0.5 and least[0] < 1e8, "bare and lined plastic together are the whole piece, within %.2f mm3" % lost)
        Say("air", RuleFilmAir - 1e-4 <= filmLeast[0] < 1e8 or not m.film, "film to live metal where the inside is lined (%s): %.2f, %.0f wanted"
            % (", ".join(n for n, _ in m.film), filmLeast[0], RuleFilmAir))
    if Run("gap"):
        gap = min((s.distToShape(m.whole)[0], k) for k, s in m.parts.items())
        Say("gap", gap[0] >= RuleGap - 1e-4, "cover to anything of the board, live or not: %.2f (%s), %.0f wanted" % (gap + (RuleGap,)))
    if Run("insert"):
        worst = min((min(s["insert"].distToShape(live)[0], s["screw"].distToShape(live)[0]) - (0.0 if not s["film"] else RuleInsert - RuleAir),
                     s["name"], s["film"]) for s in m.screws)
        real = worst[0] + (RuleInsert - RuleAir if worst[2] else 0.0)
        lined = [s["name"] for s in m.screws if s["film"]]
        Say("insert", worst[0] >= RuleAir - 1e-4, "metal of a screw or insert to live metal: %.2f (%s%s), %.0f wanted; corners whose boss is "
            "lined with film: %s" % (real, worst[1], ", lined" if worst[2] else "", RuleInsert if worst[2] else RuleAir, ", ".join(lined) or "none"))
    if Run("post"):
        # each cover screw's boss is really there: plastic all round the insert's hole, and a closed end over it
        least = (1e9, "")
        for s, piece in zip(m.screws[:4], (hood, hood, cover, cover)):
            cx, cy = s["at"]
            z0, z1 = m.d["FilmLift"], m.d["InsertDeep"]
            want = CylZ(cx, cy, z0, z1 + 1.5, B.InsertHole + 2 * RulePost).cut(CylZ(cx, cy, z0 - 1, z1, B.InsertHole))
            least = min(least, (piece.common(want).Volume / want.Volume, s["name"]))
        Say("post", least[0] >= 0.999, "plastic %.1f thick round each cover screw's insert hole and over its end: %.1f %% of it is there (%s)"
            % (RulePost, 100 * least[0], least[1]))
    if Run("under"):
        free = v["Standoff"] - v["TailLength"] - 2 * B.FilmT
        Say("under", free >= RuleUnder and v["Standoff"] >= 12.0, "longest solder tail to the doubled film on the base plate: %.1f, %.0f wanted, "
            "on standoffs of %.0f, 12 wanted" % (free, RuleUnder, v["Standoff"]))
        if hasattr(W, "FootCentres"):
            gap = min(math.hypot(s["at"][0] - x, s["at"][1] - y) - W.FootD / 2 - 3.0 for s in m.screws[:4] for x, y in W.FootCentres)
            Say("under", gap >= 1.0, "the cover's screw heads to the box's feet: %.1f, 1 wanted" % gap)
        Say("under", B.ScrewHead < 8.0, "the cover's screw heads hang %.1f below the base plate, 8 at most" % B.ScrewHead)

    # ---- openings, read from the solids
    faces = {}
    if any(Run(r) for r in ("openings", "joint", "ribs", "area", "fan", "hatch", "exits")):
        for side in ("left", "right", "front", "back", "roof"):
            faces[side] = Section(m, side)
    joint, hatchHole, slots = {}, None, {k: [] for k in faces}
    ox0, oz0, ox1, oz1 = m.hatchOpening
    for side, (fs, n) in faces.items():
        for f in fs:
            c, dim = f.CenterOfMass, Dims(f)
            if side != "front" and side != "back" and abs(c.y - m.xs) < 1.0 and f.BoundBox.YLength < 1.0:
                joint.setdefault(side, []).append(f)
            elif side == "right" and ox0 < c.y < ox1 and oz0 < c.z < oz1 and dim[0] > 10.0:
                hatchHole = f
            else:
                slots[side].append(f)
    if Run("openings"):
        Say("openings", not slots["roof"], "openings in the roof: %d" % len(slots["roof"]))
        w = max([(Dims(f)[0], k) for k in slots for f in slots[k]] or [(0.0, "none")])
        Say("openings", w[0] <= RuleOpen + 1e-3, "widest opening: %.2f (%s), %.0f at most" % (w + (RuleOpen,)))
        near = (1e9, "")
        for k in slots:
            n = faces[k][1]
            for f in slots[k]:
                g = f.copy()
                g.translate(n * (RuleWall / 2))
                near = min(near, (g.distToShape(live)[0], k))
        Say("openings", near[0] >= RuleAir - 1e-4, "nearest opening to live metal: %.2f (%s), %.0f wanted" % (near + (RuleAir,)))
        low = min([f.BoundBox.ZMin for f in slots["left"]] or [RuleLow])
        Say("openings", low >= RuleLow - 1e-3, "lowest opening on the left, over the wires beside it: %.1f, %.0f wanted" % (low, RuleLow))
    if Run("joint"):
        # the slit between the two pieces must be closed behind by the hood's tongue over RuleLap
        # behind the walls and the play round the tongue; the slit's own way through the walls is not a leak
        t = RuleWall + B.Play
        behind = Bx(x0, y0 + t, -1, x1, y1 - t, H - t)
        lap, leak = 1e9, 0.0
        for side in ("left", "right", "roof"):
            n = faces[side][1]
            for f in joint.get(side, []):
                g = f.copy()
                g.translate(n * (RuleWall / 2 + B.Play + RuleWall / 2))       # the middle of the tongue
                b = g.BoundBox
                for step in range(0, 11):                                             # the slit, moved along the lap
                    h = g.copy()
                    h.translate(P(step * RuleLap / 10.0, 0, 0))
                    rest = [r for r in h.common(behind).cut([hood, cover]).Faces if r.Area > 1e-3 and r.BoundBox.ZMax > 1.6]
                    leak = max([leak] + [r.Area for r in rest])
                lap = min(lap, hood.BoundBox.YMax - b.YMax)
        # below 1.6 the slit is open, for the film on the base plate: from there live metal keeps the full air
        mouth = min(Bx(m.xs, y, 0, m.xs + B.Slit, y + 0.01, m.d["FilmLift"]).distToShape(live)[0] for y in (y0 + RuleWall, y1 - RuleWall - 0.01))
        Say("joint", mouth >= RuleAir - 1e-3, "the slit's open end at the base plate to live metal: %.1f, %.0f wanted" % (mouth, RuleAir))
        ok = len(joint) == 3 and leak <= 1e-3 and lap >= RuleLap - 1e-3
        Say("joint", ok, "the tongue runs %.1f behind the slit between the pieces, %.0f wanted, open past it: %.2f mm2"
            % (lap, RuleLap, leak))
    if Run("ribs"):
        least, fanBar = (1e9, ""), 1e9
        for k in slots:
            fs = slots[k]
            for i, a in enumerate(fs):
                for b in fs[i + 1:]:
                    ba, bb = a.BoundBox, b.BoundBox
                    gap = max(ba.XMin - bb.XMax, bb.XMin - ba.XMax, ba.YMin - bb.YMax, bb.YMin - ba.YMax, ba.ZMin - bb.ZMax,
                              bb.ZMin - ba.ZMax)
                    if k == "right":
                        fanBar = min(fanBar, gap)
                    else:
                        least = min(least, (gap, k))
        Say("ribs", least[0] >= RuleWall - 1e-3, "thinnest bar between two openings: %.2f (%s), %.0f wanted" % (least + (RuleWall,)))
        long_ = max([Dims(f)[1] for f in slots["right"]] or [0.0])
        Say("ribs", fanBar >= RuleFanBar - 1e-3 and long_ <= RuleFanBarLong, "thinnest bar in front of the fans, behind the panel's guards: %.2f, %.0f "
            "wanted, %.0f long between uprights, %.0f at most" % (fanBar, RuleFanBar, long_, RuleFanBarLong))
    if Run("wall"):
        # the same openings must show just under the wall's outer face and just under the depth RuleWall: any other
        # difference is a spot where the wall is thinner than RuleWall
        thin = (0.0, "")
        for side in ("left", "right", "front", "back", "roof"):
            outer, n = Section(m, side, 0.02)
            inner, _ = Section(m, side, RuleWall - 0.02)
            for one, other, step in ((outer, inner, 0.04 - RuleWall), (inner, outer, RuleWall - 0.04)):
                moved = [f.copy() for f in other]
                for f in moved:
                    f.translate(n * step)
                rest = sum(f.Area for g in one for f in (g.cut(moved) if moved else g).Faces)
                thin = max(thin, (rest, side))
        Say("wall", thin[0] <= 0.5, "walls %.0f thick or more on all five sides; area where they are thinner: %.2f mm2 %s"
            % (RuleWall, thin[0], thin[1] if thin[0] > 0.5 else ""))
        roots = min(B.PadT + m.d["Wall"] - m.d["HatchInsertDeep"], B.HatchT)
        Say("wall", roots >= RuleWall - 1e-6, "floor behind the hatch's inserts and the hatch itself: %.1f" % roots)

    if Run("area"):
        right = sum(f.Area for f in slots["right"])
        left = sum(f.Area for f in slots["left"])
        Say("area", right >= RuleArea, "open on the right: %.1f cm2, %.0f wanted" % (right / 100, RuleArea / 100))
        Say("area", left >= RuleArea, "open on the left: %.1f cm2, %.0f wanted" % (left / 100, RuleArea / 100))
        free = FreeArea(m, slots)
        Say("area", free["left"] + free["front"] >= RuleArea, "intake with %.0f mm or more free in front of it: left %.1f + front %.1f = %.1f "
            "cm2, %.0f wanted; the slots are cut as psu_board says: %s" % (FreeFront, free["left"] / 100, free["front"] / 100,
            (free["left"] + free["front"]) / 100, RuleArea / 100, ", ".join("%s %.1f" % (k, a / 100) for k, a in sorted(m.g["area"].items()))))
        off = max(abs(sum(f.Area for f in slots[k]) - m.g["area"][k]) for k in m.g["area"])
        Say("area", off < 1.0, "the areas psu_board gives to the heat calculation are the solids' own, within %.2f mm2" % off)
    if Run("fan"):
        boxes = [s.BoundBox for s in m.fans]
        f = m.g["fan"]
        x = (min(b.YMin for b in boxes), max(b.YMax for b in boxes))
        win = W.PanelWindow("Lower side, right")
        ok = all(b.YMin >= win[0] and b.YMax <= win[2] and b.ZMin + W.LoDeck >= win[1] and b.ZMax + W.LoDeck <= win[3] for b in boxes)
        Say("fan", x[0] >= W.Frame + B.FanFromRing - 1e-6 and all(q.YMin - p.YMax >= B.FanGap - 1e-6 for p, q in zip(boxes, boxes[1:])),
            "%d fans side by side, %.1f apart, the first %.1f behind the front rail" % (len(boxes), B.FanGap, x[0] - W.Frame))
        if hasattr(W, "LowFansAt") and not m.other:
            at = [(p[0], p[1] - W.LoDeck) for p in W.LowFansAt()]
            Say("fan", len(at) == len(m.g["fans"]) and all(abs(p[0] - c[0]) < 0.05 and abs(p[1] - c[2]) < 0.05 for p, c in zip(at, m.g["fans"])),
                "draw_wiring has the fans at the same places, x %s, %.1f up" % (" and ".join("%.1f" % p[0] for p in at), at[0][1]))
        Say("fan", ok, "the %.0f mm fans at x %.1f to %.1f stand in the lower right panel's opening" % (B.FanSize, x[0], x[1]))
        gaps = [min((q.distToShape(s)[0], k) for k, s in m.parts.items()) for q in m.fans]
        hit = min((BoxGap((b.YMin, b.XMin, b.ZMin, b.YMax, b.XMax, b.ZMax), box), n) for b in boxes for n, box in m.Neighbors()
                  if "ring," not in n or n.startswith("corner"))
        Say("fan", all(0.99 <= q[0] <= 2.0 for q in gaps), "fans to the cover: %s, 1 to 2 wanted" % ", ".join("%.2f (%s)" % q for q in gaps))
        seen = []
        for c in m.g["fans"]:
            ring = Part.Face(Part.Wire(Part.makeCircle(B.FanHole / 2, P(c[0], y1 - RuleWall / 2, c[2]), App.Vector(1, 0, 0))))
            seen.append(ring.common(slots["right"]).Area if slots["right"] else 0.0)
        Say("fan", min(seen) >= RuleFanArea and abs(sum(seen) - m.g["fanArea"]) < 20.0, "slots straight in front of each fan's %.0f mm opening: "
            "%s cm2, %.0f wanted (psu_board counts %.1f in all)" % (B.FanHole, " and ".join("%.1f" % (a / 100) for a in seen), RuleFanArea / 100,
                                                                    m.g["fanArea"] / 100))
        Say("fan", hit[0] >= 1.0, "fan to the nearest part of the box: %.1f (%s), 1 wanted" % hit)
        air = min(q.distToShape(live)[0] for q in m.fans)
        Say("fan", air >= RuleAir, "fans to live metal: %.1f, %.0f wanted" % (air, RuleAir))
        inFront = min(max(0.0, min(b.YMax, m.grille[1]) - max(b.YMin, m.grille[0])) for b in boxes)
        Say("fan", inFront >= 45.0, "slots in front of %.0f or more of each fan's %.0f mm width, 45 wanted" % (inFront, B.FanSize))
    if Run("height"):
        part = max(v["PartTop"], v["SinkTop"]) - v["Standoff"] - v["BoardThick"]
        top = max(s.BoundBox.ZMax for s in m.parts.values())
        Say("height", top >= part + v["Standoff"] + v["BoardThick"] + RuleAir + RuleWall - 1e-3,
            "the cover's top is at %.1f: %.1f + the tallest part's %.1f over the board (the issue's sum is %.1f, more only for larger slots)"
            % (top, top - part, part, RuleHeightSum))
        Say("height", top + RuleAbove <= v["LowestAbove"] + 1e-6, "free up to the lowest thing above (%.1f): %.1f, %.0f wanted"
            % (v["LowestAbove"], v["LowestAbove"] - top, RuleAbove))
    if Run("neighbors"):
        least, brk = (1e9, ""), (1e9, "")
        near = [(n, b) for n, b in m.Neighbors() if BoxGap((x0, y0, 0, x1 + 10, y1 + 12, H), b) < 12.0]
        solids = [(n, Bx(*b)) for n, b in near]
        bounds = []
        for p in m.parts.values():
            q = p.BoundBox
            bounds.append((p, (q.YMin, q.XMin, q.ZMin, q.YMax, q.XMax, q.ZMax)))
        for (n, s), (_, b) in zip(solids, near):
            for p, q in bounds:
                best = brk if n.startswith("corner bracket") else least
                if BoxGap(q, b) >= best[0]:                          # the outlines alone are further apart
                    continue
                best = min(best, (p.distToShape(s)[0], n))
                if n.startswith("corner bracket"):
                    brk = best
                else:
                    least = best
        Say("neighbors", least[0] >= RuleAround - 1e-3, "cover to the nearest part beside it: %.2f (%s), %.0f wanted" % (least + (RuleAround,)))
        Say("neighbors", y0 >= m.edge - 1e-6, "the left wall stands at y %.1f, the wires beside it need up to %.1f" % (y0, m.edge))
        up = v["RingUnder"] - max(hatch.BoundBox.ZMax, m.padZ[1])
        Say("neighbors", up >= RuleAbove - 1e-6, "hatch and its pad to the mid ring's right rail above them: %.1f, %.0f wanted" % (up, RuleAbove))
        # the 4 mm rule is for what stands OVER the cover; a bracket beside it in the window keeps RuleAround
        over = [(b[2] - H, n) for n, b in near if n.startswith("corner bracket") and b[2] >= H - 1e-6 and b[0] < x1 and b[3] > x0
                and b[1] < y1 and b[4] > y0]
        Say("neighbors", brk[0] >= RuleAround - 1e-3, "cover to the nearest corner bracket: %.2f (%s), %.0f wanted" % (brk + (RuleAround,)))
        Say("neighbors", not over or min(over)[0] >= RuleAbove, "drawn bracket over the cover: %s, %.0f wanted"
            % ("%.1f higher" % min(over)[0] if over else "none", RuleAbove))
    if Run("way"):
        WayChecks(m, Say)
    if Run("overlap"):
        named = list(m.parts.items()) + [("fan %d" % (i + 1), q) for i, q in enumerate(m.fans)] + [("board", live)]
        bad = ["%s and %s" % (a, b) for i, (a, s) in enumerate(named) for b, q in named[i + 1:] if s.common(q).Volume > 1e-3]
        Say("overlap", not bad, "no two solids share volume" if not bad else "sharing volume: " + ", ".join(bad))
    if Run("hatch"):
        HatchChecks(m, hatchHole, Say)
    if Run("exits"):
        e = m.exits
        need = max(od for g in e.values() for _, od in g["wires"])
        width = min([Dims(f)[0] for f in slots["back"]] or [0.0])
        total = sum(len(g["wires"]) for g in e.values())
        Say("exits", len(slots["back"]) == total and width >= need + 0.2, "%d slots for %d wires in the back wall; %.1f wide for a %.1f wire"
            % (len(slots["back"]), total, width, need))
        over = max(f.BoundBox.ZMax for f in slots["back"]) - W.DuctTall[W.DuctNarrow] if slots["back"] else 0.0
        Say("exits", over >= need + 1.0, "a wire goes out over the mains duct's wall: %.1f free for a %.1f wire, 1 more wanted" % (over, need))
        a, b = sorted(g["span"] for g in e.values())
        Say("exits", b[0] - a[1] >= RuleGroups, "mains wires to 24 V wires at the wall: %.1f, %.0f wanted" % (b[0] - a[1], RuleGroups))
        s0, s1 = sorted(g["shelf"] for g in e.values())
        inner = (y0 + B.ScrewIn + B.InsertHole / 2 + B.ScrewWall, y1 - B.ScrewIn - B.InsertHole / 2 - B.ScrewWall)
        ok = s1[0] - s0[1] >= 0.5 and a[0] >= inner[0] + 1 and b[1] <= inner[1] - 1 and s0[0] >= y0 and s1[1] <= y1
        Say("exits", ok, "each group has its own tie shelf, and its slots miss the screw posts")
    if Run("print"):
        for k in m.parts:
            s = m.PrintPose(k)
            b = s.BoundBox
            Say("print", max(b.XLength, b.YLength, b.ZLength) <= RuleBed, "%s on the bed: %.0f x %.0f x %.0f, %.0f at most"
                % (k, b.XLength, b.YLength, b.ZLength, RuleBed))
            bad = Overhangs(s)
            Say("print", not bad, "%s prints without supports%s" % (k, "" if not bad else ": %s at z %.1f" % bad[0]))
    return out


def FreeArea(m, slots):
    """{side: mm2} of the intake slots with nothing of the box closer than FreeFront in front of them, by a 1 mm grid."""
    x0, y0, _, _ = m.box
    near = [b for _, b in m.Neighbors()]
    out = {}
    for side in ("left", "front"):
        total = 0.0
        for f in slots[side]:
            b = f.BoundBox
            u0, u1 = (b.YMin, b.YMax) if side == "left" else (b.XMin, b.XMax)
            nu, nz = max(1, int(round(u1 - u0))), max(1, int(round(b.ZLength)))
            hit = 0
            for i in range(nu):
                for j in range(nz):
                    u, z = u0 + (i + 0.5) * (u1 - u0) / nu, b.ZMin + (j + 0.5) * b.ZLength / nz
                    if side == "left":
                        hit += any(q[0] < u < q[3] and q[2] < z < q[5] and q[4] <= y0 + 1e-6 and q[4] > y0 - FreeFront for q in near)
                    else:
                        hit += any(q[1] < u < q[4] and q[2] < z < q[5] and q[3] <= x0 + 1e-6 and q[3] > x0 - FreeFront for q in near)
            total += f.Area * (1.0 - hit / float(nu * nz))
        out[side] = total
    return out


def WayIn(m, name):
    """The moves that bring a piece to its place, each ((dy, dz) from, (dy, dz) to), off its place."""
    if name != "hood" or m.g["ringOff"]:
        return [((0.0, 150.0), (0.0, 0.0))]
    side, foot = -B.PadT, B.LaneTall + B.WayClear
    return [((side, 150.0), (side, foot)), ((side, foot), (0.0, foot)), ((0.0, foot), (0.0, 0.0))]


def WayChecks(m, Say):
    """Each piece on its way in, in fitting order, with the upper plate off and the mid ring on. Along one straight move a box
    that stands still sweeps, seen from the piece, a longer box: the least gap to that box is the least gap on the way."""
    around = []
    for n, b in m.Neighbors():
        if "upper" in n or "lid ring" in n or (m.g["ringOff"] and "mid ring" in n):
            continue
        around.append((n, b))
    ks = [b for n, b in around if n in ("K2", "K3")]
    lane = (min(b[0] for b in ks), max(b[4] for b in ks), 0.0, max(b[3] for b in ks), m.edge, m.laneTall)
    Say("way", m.laneTall <= B.LaneTall + 1e-6, "the wires beside K2 and K3 stand %.1f high, the hood's way counts on %.1f at most" % (m.laneTall, B.LaneTall))
    q = m.whole.BoundBox
    board = (q.YMin, q.XMin, q.ZMin, q.YMax, q.XMax, q.ZMax)
    for name in ("hood", "terminal cover"):
        piece = m.parts[name]
        e = piece.BoundBox
        own = (e.YMin, e.XMin, e.ZMin, e.YMax, e.XMax, e.ZMax)
        least, cut = (1e9, "", 0), 0.0
        for step, (p0, p1) in enumerate(WayIn(m, name)):
            for n, b in around + [("the board and its parts", board), ("lane", lane)]:
                if name == "hood" and m.bracketOut and n.endswith(m.bracketOut):
                    continue
                s = (b[0], b[1] - max(p0[0], p1[0]), b[2] - max(p0[1], p1[1]), b[3], b[4] - min(p0[0], p1[0]), b[5] - min(p0[1], p1[1]))
                if n == "lane":                                      # they may touch it, so the volume shared on each whole move
                    cut = max(cut, piece.common(Bx(*s)).Volume)
                    continue
                if BoxGap(own, s) >= least[0]:
                    continue
                gap = piece.distToShape(Bx(*s))[0]
                if gap < least[0]:
                    least = (gap, n, step + 1)
        how = ("straight down" if len(WayIn(m, name)) == 1 else "down %.0f further left, right by %.0f with its foot %.1f over the plate, "
               "then down" % (B.PadT, B.PadT, B.LaneTall + B.WayClear))
        ring = "OFF, the hood does not pass it" if m.g["ringOff"] else "on" + (
            ", its front right corner bracket out" if name == "hood" and m.bracketOut else "")
        Say("way", least[0] >= RuleAround - 1e-3, "the %s goes in %s, mid ring %s: least gap %.2f, to: %s, on move %d; %.0f wanted"
            % ((name, how, ring) + least + (RuleAround,)))
        Say("way", cut < 1e-3, "the %s and the wires beside K2 and K3: %s" % (name,
            "never in them on any move, touching at most" if cut < 1e-3 else "it goes through them, %.0f mm3" % cut))
    hood, cover = m.parts["hood"], m.parts["terminal cover"]
    hit = []
    e = cover.BoundBox                                               # only the hood's tongue reaches under the terminal cover
    tongue = hood.common(Bx(e.YMin, e.XMin - 1, -1, e.YMax, e.XMax + 1, m.H + 1))
    for dz in [2.0 * i for i in range(int(m.H / 2) + 2)]:            # steps of 2: any two walls that meet are thicker together
        p = cover.copy()
        p.translate(App.Vector(0, 0, dz))
        if p.common(tongue).Volume > 1e-3:
            hit.append("%.0f" % dz)
    Say("way", not hit, "the terminal cover passes the hood on its way down%s" % ("" if not hit else ", but not at %s up" % ", ".join(hit[:4])))


def HatchChecks(m, opening, Say):
    hatch = m.parts["hatch"]
    b = hatch.BoundBox
    if opening is None:
        Say("hatch", False, "no hatch opening found in the right wall")
        return
    o = opening.BoundBox
    lap = min(o.YMin - b.YMin, b.YMax - o.YMax, o.ZMin - b.ZMin, b.ZMax - o.ZMax)
    rim = m.hatchFace - B.HatchT - b.XMin                            # how far its rim stands in the opening, and how tightly
    way = opening.copy()
    way.translate(App.Vector(m.hatchFace - B.HatchT - rim / 2 - o.XMin, 0, 0))
    slit = way.cut(hatch).Area / (2 * (o.YLength + o.ZLength)) if rim > 0.1 else 9.9
    if slit > 0.4:
        rim = 0.0
    Say("hatch", lap + rim >= RuleLap - 1e-3 and lap >= 6.0, "the hatch laps its %.0f x %.0f opening by %.1f all round and its rim stands %.1f "
        "in it: %.1f along the seam, %.0f wanted" % (o.YLength, o.ZLength, lap, rim, lap + rim, RuleLap))
    win = W.PanelWindow("Lower side, right")
    wz = (win[1] - W.LoDeck, win[3] - W.LoDeck)
    Say("hatch", b.YMin >= win[0] and b.YMax <= win[2] and b.ZMin >= wz[0] + 0.5 and b.ZMax <= wz[1] - 0.5,
        "the hatch (z %.1f to %.1f) stands inside the lower right panel's opening (z %.1f to %.1f)" % (b.ZMin, b.ZMax, wz[0], wz[1]))
    # panel off (the fans come with it), upper plate and mid ring on: the hatch, its screws and a driver come straight out to the right
    around = [(n, Bx(*q)) for n, q in m.Neighbors() if q[4] > m.box[3] - 1.0]
    way = [("the hatch", Bx(b.YMin, m.hatchFace - B.HatchT, b.ZMin, b.YMax, b.XMax + 60.0, b.ZMax))]
    way += [("a screwdriver", CylY(x, m.hatchFace, m.hatchFace + 120.0, z, 7.0)) for x, z in m.hatchScrews]
    hit = ["%s meets the %s" % (k, n) for k, s in way for n, q in around if s.common(q).Volume > 1e-3]
    Say("hatch", not hit, "hatch and screwdriver come straight out to the right with the panel off and the upper plate on%s" % (": " + hit[0] if hit else ""))
    # a straight 4 mm probe from outside to each capacitor point, 1 clear of the cover and the frame
    bx0, _, _, by1 = m.g["board"]
    far = []
    hood = m.parts["hood"]
    for name, along, inn, z in m.caps:
        t = (bx0 + along, by1 - inn, z)
        best = 0.0
        for i in range(7):
            for j in range(9):
                q = (o.YMin + (i + 0.5) * o.YLength / 7, m.hatchFace, o.ZMin + (j + 0.5) * o.ZLength / 9)
                k = 150.0 / math.sqrt(sum((q[a] - t[a]) ** 2 for a in range(3)))
                end = tuple(t[a] + (q[a] - t[a]) * k for a in range(3))
                line = Part.makeLine(P(*t), P(*end))
                gap = line.distToShape(hood)[0]
                if gap > best:
                    best = max(best, min([gap] + [line.distToShape(s)[0] for _, s in around]))
            if best >= 3.0:
                break
        if best < 3.0:
            far.append("%s (%.1f)" % (name, best))
    Say("hatch", not far, "nothing of the cover or the frame is in the way of a straight 4 mm probe to %s (parts on the board are not "
        "known here: try it on the real one)" % ("all %d capacitor points" % len(m.caps) if not far else "the points, but for: " + ", ".join(far)))


# ---------------------------------------------------------------- text, files
def Text(lines, size, depth):
    """Solids of the lines, centred on the origin, readable from +Z."""
    font = next((f for f in Fonts if os.path.exists(f)), None)
    if font is None:
        raise RuntimeError("no font found for the engraving: " + ", ".join(Fonts))
    solids, rows = [], []
    for i, line in enumerate(lines):
        row = []
        for wires in Part.makeWireString(line, font, size, 0):
            wires = [w for w in wires if w.isClosed()]
            if not wires:
                continue
            faces = sorted((Part.Face(w) for w in wires), key=lambda f: -f.Area)
            keep = None
            for f in faces:                                         # holes lie inside an earlier outline, i dots do not
                keep = f if keep is None else (keep.cut(f) if keep.common(f).Area > 0.5 * f.Area else keep.fuse(f))
            row.append(keep.extrude(App.Vector(0, 0, depth)))
        c = Part.makeCompound(row)
        b = c.BoundBox
        c.translate(App.Vector(-(b.XMin + b.XMax) / 2, -i * size * 1.45, 0))
        rows.append(c)
    whole = Part.makeCompound(rows)
    b = whole.BoundBox
    whole.translate(App.Vector(0, -(b.YMin + b.YMax) / 2, 0))
    for s in whole.Solids:
        solids.append(s)
    return Part.makeCompound(solids)


def Engraved(m, fitOnly):
    """The pieces with their words. The final roof stays plain: an engraving would thin its wall."""
    out = {k: s.copy() for k, s in m.parts.items()}
    x0, y0, x1, y1 = m.box
    warn = ["340 V", "Unplug, wait", "10 minutes,", "measure."] + ([] if fitOnly else ["V-0 PC ONLY", "FILM INSIDE"])

    def Fit(lines, w, h, depth):
        size = 10.0
        t = Text(lines, size, depth)
        k = min(w / t.BoundBox.XLength, h / t.BoundBox.YLength, 1.0)
        return Text(lines, size * k, depth)
    if fitOnly:
        for name, a, b in (("hood", x0, m.xs), ("terminal cover", m.xs, x1)):
            t = Fit(["FIT ONLY", "NOT FOR USE"], y1 - y0 - 16, b - a - 12, 1.0)
            t.translate(App.Vector((y0 + y1) / 2, (a + b) / 2, m.H - 0.6))
            out[name] = out[name].cut(t)
        warn = ["FIT ONLY", "NOT FOR USE"] + warn
    t = Fit(warn, m.pad[1] - m.pad[0] - 17, m.padZ[1] - m.padZ[0] - 4, 1.0)
    t.rotate(App.Vector(0, 0, 0), App.Vector(1, 1, 1), 120)          # reads along the box's depth, faces right
    t.translate(App.Vector(m.hatchFace - 0.8, (m.pad[0] + m.pad[1]) / 2, sum(m.padZ) / 2))
    out["hatch"] = out["hatch"].cut(t)
    return out


def StandIns(m):
    """[(name, solid, color, transparency)] of the board as assumed or measured, the fan and the box round it."""
    g, v = m.g, m.g["sizes"]
    x0, y0, x1, y1 = g["board"]
    z1 = v["Standoff"] + v["BoardThick"]
    out = [("Board", Bx(x0, y0, v["Standoff"], x1, y1, z1), "#228833", 0)]
    for i, (sx, sy) in enumerate((x0 + h[0], y1 - h[1]) for h in B.MountHoles):
        out.append(("Standoff%d" % (i + 1), CylZ(sx, sy, 0, v["Standoff"], 6.0), "#DDDDDD", 0))
    a0, a1 = x0 + v["SinkFrom"], x0 + v["SinkTo"]
    fins = [Bx(a0, y0 + v["SinkLeft"], z1 + 18, a1, y1 - v["SinkRight"], z1 + 22)]
    n = max(2, int((a1 - a0) / 9))
    fins += [Bx(a0 + i * (a1 - a0 - 2) / (n - 1), y0 + v["SinkLeft"], z1 + 22, a0 + i * (a1 - a0 - 2) / (n - 1) + 2, y1 - v["SinkRight"], v["SinkTop"])
             for i in range(n)]
    out.append(("Heatsink_fins_left_to_right", Fuse(fins), "#BBBBBB", 0))
    for i in range(0, len(m.caps) - 1, 2):
        p, q = m.caps[i], m.caps[i + 1]
        cx, cy = x0 + (p[1] + q[1]) / 2, y1 - (p[2] + q[2]) / 2
        d = min(24.0, 2 * (y1 - cy) - 2)
        if i:
            d = min(d, abs(cx - x0 - (m.caps[0][1] + m.caps[1][1]) / 2) - 1)
        out.append(("Capacitor%d" % (i // 2 + 1), CylZ(cx, cy, z1, v["PartTop"], max(6.0, d)), "#4477AA", 0))
    out.append(("Terminals", Bx(x1 - v["TerminalLength"], y0 + 12, z1, x1, y1 - 12, v["TerminalTop"]), "#333333", 0))
    for i, (c, s) in enumerate(zip(g["fans"], m.fans)):
        out.append(("Fan%d_60x60x20" % (i + 1), s.cut(CylY(c[0], c[1] - 20, c[1] + 20, c[2], B.FanHole)), "#CCBB44", 0))
    clip = (0.0, 160.0, -5.0, 282.0, W.BoxW, 200.0)
    for name, b in [("Base_plate", (0.0, 0.0, -W.BasePlateT, W.BoxD, W.BoxW, 0.0))] + m.Neighbors():
        c = tuple(max(b[i], clip[i]) for i in range(3)) + tuple(min(b[i], clip[i]) for i in range(3, 6))
        if min(c[i + 3] - c[i] for i in range(3)) > 0.01 and name != "upper plate" and not name.startswith("mid ring"):
            out.append(("Box_" + "".join(ch if ch.isalnum() else "_" for ch in name), Bx(*c), "#DDDDDD" if "K" not in name else "#EE8866",
                        0 if name == "Base_plate" else 55))
    return out


def Marker(final):
    """The words in a file's name: none only for the final set of a fully measured board."""
    if final and B.Assumed():
        raise RuntimeError("no final files while sizes are assumed: " + ", ".join(B.Assumed()))
    return "" if final else "_" + Mark


def FileNames(final):
    tail = "_1pcs_N0.4_" + ("PC-FR" if final else "PLA")
    return {k: n + Marker(final) + tail + ".step" for k, n in PartNames.items()}


def ReadBack(path, parts):
    """Raises unless every shape of parts is in the STEP file with its volume and makes a closed mesh there."""
    back = Part.Shape()
    back.read(path)
    for k, s in parts.items():
        near = min(back.Solids, key=lambda q: abs(q.Volume - s.Volume))
        fault = MeshFault(near) if abs(near.Volume - s.Volume) < 1e-3 * s.Volume else "not in the file"
        if fault:
            raise RuntimeError("%s, %s: %s" % (os.path.basename(path), k, fault))


def WriteStep(shape, path):
    App.ParamGet("User parameter:BaseApp/Preferences/Mod/Part/STEP").SetString("Scheme", "AP214IS")
    shape.exportStep(path)


def Template(m, path, final):
    """A 1:1 paper template of the four holes in the base plate, one Letter page on its side, as a small PDF."""
    k = 72.0 / 25.4
    ox, oy = 14.0, 24.0                                             # the front rail's and the page's corner, mm from the page's corner
    fx, ry = W.Frame, W.BoxW - W.Frame                              # inner faces of the front and the right rail
    ops = []

    def At(x, y):                                                   # seen from above, the box's front at the page's left
        return ((x - fx + ox) * k, (ry - y + oy) * k)

    def Seg(p, q, w=0.5):
        ops.append("%.2f w %.2f %.2f m %.2f %.2f l S" % ((w,) + At(*p) + At(*q)))

    def Words(x, y, size, text):
        ops.append("BT /F1 %.1f Tf %.2f %.2f Td (%s) Tj ET" % (size, x * k, y * k, text.replace("(", "\\(").replace(")", "\\)")))

    def Ring(x, y, r):
        (cx, cy), r = At(x, y), r * k
        c = 0.5523 * r
        ops.append("0.5 w %.2f %.2f m " % (cx + r, cy) + " ".join("%.2f %.2f %.2f %.2f %.2f %.2f c" % q for q in (
            (cx + r, cy + c, cx + c, cy + r, cx, cy + r), (cx - c, cy + r, cx - r, cy + c, cx - r, cy),
            (cx - r, cy - c, cx - c, cy - r, cx, cy - r), (cx + c, cy - r, cx + r, cy - c, cx + r, cy))) + " S")
    Seg((fx, ry), (fx, m.box[1] - 6), 1.2)
    Seg((fx, ry), (m.box[2] + 4, ry), 1.2)
    bx = m.g["board"]
    ops.append("[3 3] 0 d")
    for q in (m.box, bx):
        for p0, p1 in (((q[0], q[1]), (q[2], q[1])), ((q[2], q[1]), (q[2], q[3])), ((q[2], q[3]), (q[0], q[3])), ((q[0], q[3]), (q[0], q[1]))):
            Seg(p0, p1, 0.3)
    ops.append("[] 0 d")
    for c in m.screws[:4]:
        x, y = c["at"]
        Ring(x, y, B.ScrewHole / 2)
        Seg((x - 4, y), (x + 4, y), 0.3)
        Seg((x, y - 4), (x, y + 4), 0.3)
    for a, b, dia, _ in B.MountHoles:
        x, y = bx[0] + a, bx[3] - b
        Ring(x, y, dia / 2)
        Seg((x - 2.5, y - 2.5), (x + 2.5, y + 2.5), 0.3)
        Seg((x - 2.5, y + 2.5), (x + 2.5, y - 2.5), 0.3)
    for x, y in getattr(W, "FootCentres", []):
        if ry - 175.0 < y < W.BoxW and x < 290.0:
            Ring(x, y, W.FootD / 2)
    Seg((100.0, 250.0), (200.0, 250.0), 1.0)
    for x in (100.0, 200.0):
        Seg((x, 248.0), (x, 252.0), 1.0)
    lx, ly = At(108.0, 246.0)
    Words(lx / k, ly / k, 9, "This line is 100 mm. If not, print again at 100 %.")
    lx, ly = At(108.0, 262.0)
    Words(45, ly / k, 11, "Cord out, wait 10 minutes, measure. TAKE THE BOARD OUT BEFORE DRILLING.")
    top = 24.0 + ry - m.box[1] + 14.0
    first = "" if final else "ASSUMED SIZES: DO NOT DRILL. " if B.Assumed() else "TRIAL SET. "
    Words(14, top + 13, 13, first + "24 V board's cover: four %.1f mm holes in the base plate" % B.ScrewHole)
    Words(14, top + 6, 9, "Seen from above, the box's front on the left. "
          "Lay the two thick lines on the inner faces of the front rail and the right rail.")
    Words(75, 19, 8, "Dashed: the cover and the board. Left thick line: front rail. Lower thick line: right rail.")
    Words(75, 14.5, 8, "Circle with +: cover's screw, %s. Circle with x: standoff. Large circle: a foot of the box, below the plate." % B.CoverScrew)
    Words(75, 10, 8, "Old holes in the plate: keep 7.5 mm or more, center to center. If one is closer, ask first.")
    body = "\n".join(ops).encode("ascii")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 792 612] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(body) + body + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"]
    data, at = b"%PDF-1.4\n", []
    for i, o in enumerate(objs):
        at.append(len(data))
        data += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
    start = len(data)
    data += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % a for a in at)
    data += b"trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, start)
    with open(path, "wb") as f:
        f.write(data)


def Report(m, results, final):
    g, v = m.g, m.g["sizes"]
    lines = ["Printed cover for the bare 24 V supply board: checks (tools/build_psu_cover.py, issue 581)", ""]
    assumed = B.Assumed()
    if not final:
        lines += ["FIT ONLY, NOT FOR USE." + (" These sizes are ASSUMED, not measured: " + ", ".join(assumed) + "." if assumed else
                  " This is the trial set, for a print in PLA with the cord out.")]
    lines += ["The board stays unpowered until the finished cover, solid, in a V-0 rated material, is screwed on.", "",
              "Sizes used (tools/psu_board.py), mm, heights over the base plate's top:"]
    for k, (_, state, what) in B.Board.items():
        lines.append("  %-15s %8s  %-8s %s" % (k, "-" if v[k] is None else v[k] if isinstance(v[k], str) else "%.1f" % v[k], state, what))
    lines += ["", "Results in the control box's own axes (x from the front, y from the left wall):",
              "  board            x %.1f to %.1f, y %.1f to %.1f" % (g["board"][0], g["board"][2], g["board"][1], g["board"][3]),
              "  cover            x %.1f to %.1f, y %.1f to %.1f, top at %.1f" % (m.box[0], m.box[2], m.box[1], m.box[3], m.H),
              "  joint            x %.1f" % m.xs,
              "  60 mm fans       centres x %s, %.1f over the base plate" % (" and ".join("%.1f" % c[0] for c in g["fans"]), g["fan"][2]),
              "  hatch opening    x %.1f to %.1f, z %.1f to %.1f" % (m.hatchOpening[0], m.hatchOpening[2], m.hatchOpening[1], m.hatchOpening[3]),
              "  base plate holes %.1f mm for %s: " % (B.ScrewHole, B.CoverScrew) + "; ".join("(%.1f, %.1f)" % s["at"] for s in m.screws[:4]),
              "  hatch screws     4 x M3 x 8; 8 x M3 inserts 4.0 long, 5.0 across, in 4.2 holes", ""]
    a = [max(0.0, x) for x in (g["outline"][0] - m.box[0] - 3, m.box[2] - 3 - g["outline"][2], g["outline"][1] - m.box[1] - 3, m.box[3] - 3 - g["outline"][3])]
    lines += ["Doubled film on the base plate: 10 past the board on every side, under the bosses and the tongue, but not under a wall. "
              "Room to the walls:", "  front %.1f, back %.1f, left %.1f, right %.1f. Where that is less than 10, turn the film's edge up along the "
              "inside of the wall, and of the tongue: never into the joint between the pieces." % tuple(a)]
    foot = B.LaneTall + B.WayClear
    most = B.Value("Width")
    q = g
    while most < 140.0 and not q["ringOff"] and not q["why"]:
        most += 0.1
        q = B.CoverOutside(m.room, dict(v, Width=most, RightGap=None), m.caps, m.d)
    lines += ["", "This board leaves the hood no way past the mid ring: the ring comes off to fit the cover." if g["ringOff"] else
              "The hood passes the mid ring with a board up to about %.1f wide, with what sticks out. Wider, with these live margins: %s."
              % (most - 0.1 + max(0.0, v["PastLeft"]) + max(0.0, v["PastRight"]), "the box has no room for the cover" if q["why"] else "the ring comes off")]
    lines += ["", "How it goes together:",
              "  1. Cord out, plug in sight, 10 minutes, then measure each large capacitor: under 5 V.",
              "  2. Upper plate off, with all that stands on it. " + ("The mid ring off too: this board leaves the hood no way past it."
              if g["ringOff"] else "Mid ring's front right corner bracket out: two M5 screws, from above. The other brackets hold the ring."),
              "  3. Film on the base plate, board on its standoffs, its wires on. V-0 film into the hood, as below: it cannot go in later.",
              "  4. Hood: " + ("straight down." if g["ringOff"] else "lower it %.0f to the left of its place until its foot is %.0f over the plate, "
              "just over the wires beside K2 and K3. Move it %.0f right, then down." % (B.PadT, foot, B.PadT)),
              "     First pull the fans' lead pair at the front right corner aside. If the hood touches the ring, stop: loosen the ring or take it",
              "     off. Never file or bend the final cover.",
              "  5. Terminal cover: straight down over the wires and the hood's tongue.",
              "  6. Four M3 x 6 from under the base plate.",
              "  7. Bracket and upper plate back, hatch on, then the panel with the fans.",
              "Later: only the hatch comes off with the upper plate on, through the lower right panel's opening. The terminal cover is %.0f tall and"
              % m.H, "that opening %.0f high, so it only comes out upward, with the upper plate off." % (v["RingUnder"] - B.WindowFrom), ""]
    if m.film:
        lines.append("V-0 film %.2f mm on the inside: " % B.FilmT + "; ".join(n for n, _ in m.film) + ". On the tongue it is one folded piece, "
                     "both sides and the roof, folded round the tongue's end, where the terminal cover holds it. No glue alone.")
    lines += m.notes
    mass = {k: s.Volume / 1000 * 1.2 for k, s in m.parts.items()}
    lines += ["Plastic at 1.2 g/cm3 (assumed density), solid: " + ", ".join("%s %.0f g" % i for i in mass.items()), "", "Checks:"]
    lines += ["  %s  %-10s %s" % ("PASS" if ok else "FAIL", rule, text) for rule, ok, text in results]
    lines += ["", "The 10 mm are as drawn. Holes drilled by hand, the print and the tape can take 1 to 2 of them. So measure, with the trial cover",
              "screwed on and again with the final one, before any power: with a depth gauge through the slots (at the back through the wire",
              "slots), from the cover's outside to the board's edge. Less than this on any side: stop, do not use it."]
    tight = []
    for s in B.Sides:
        i = {"front": 0, "left": 1, "back": 2, "right": 3}[s]
        drawn = abs(m.box[i] - g["board"][i])
        lines.append("  %-6s %.1f as drawn, %.1f the least%s" % (s, drawn, g["least"][s], ", with its film" if s in g["film"] else ""))
        if drawn - g["least"][s] < 1.0:
            tight.append(s)
    if tight:
        lines.append("  Less than 1 to spare as drawn: %s. The box has no more room for this board, so a cover fitted 1 off fails here. Live parts"
                     % ", ".join(tight))
        lines.append("  measured further in from the board's edges (LiveLeft, LiveRight and so on) bring the least down.")
    lines += ["  roof   the cover's inside is %.1f over the base plate; the tallest part, measured with the cover off, may reach %.1f"
              % (m.H - RuleWall, m.H - RuleWall - RuleAir),
              "Write FINAL, V-0 PC on the inside of the final hood and terminal cover after the print: only the hatch has room for the words.",
              "The slit between the two pieces is open below 1.5, where the tongue clears the film; the check \"joint\" gives its air."]
    lines += ["", "What these checks do not know: where a part really is on the board, whether the heatsink's insulation is sound, how",
              "much air the fan moves through 4 mm slots, and whether the print is solid. They count the board as live from one live",
              "margin to the other and up to its tallest part."]
    return lines


def Build():
    DropOld()
    why = B.CoverOutside(Room())["why"]
    if why:
        print("the board does not fit, nothing built:\n  " + "\n  ".join(why))
        return False
    m = Model()
    results = Checks(m)
    ok = all(r[1] for r in results)
    for rule, good, text in results:
        print("%s  %-10s %s" % ("PASS" if good else "FAIL", rule, text))
    if not ok:
        print("nothing written")
        return False
    stage = tempfile.mkdtemp(prefix="psu_cover_")                    # nothing reaches OutDir before every file is read back
    try:
        WriteSets(m, results, stage)
        os.makedirs(OutDir, exist_ok=True)
        try:
            for name in sorted(os.listdir(stage)):
                shutil.move(os.path.join(stage, name), os.path.join(OutDir, name))
                print("wrote", os.path.join(OutDir, name))
        except Exception:
            DropOld()
            raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return True


def WriteSets(m, results, folder):
    """The trial set, and the final one once every size is measured, into folder."""
    for final in ([False] if B.Assumed() else [False, True]):
        shown = Engraved(m, not final)
        for k, s in shown.items():
            if len(s.Solids) != 1 or not s.isValid() or MeshFault(s):
                raise RuntimeError("%s: the engraving broke the solid" % k)
        for k, name in FileNames(final).items():
            WriteStep(m.PrintPose(k, shown[k]), os.path.join(folder, name))
            ReadBack(os.path.join(folder, name), {k: shown[k]})
        doc = App.newDocument("PsuCover" + ("Final" if final else "Fit"))
        group = doc.addObject("App::DocumentObjectGroup", "Cover")
        objs = []
        for k, color in (("hood", "#66CCEE"), ("terminal_cover", "#4477AA"), ("hatch", "#EE6677")):
            objs.append((k.capitalize(), shown[k.replace("_", " ")], color, 0, group))
        objs += [(n, s, c, t, None) for n, s, c, t in StandIns(m)]
        for n, s, color, transp, grp in objs:
            o = doc.addObject("Part::Feature", n)
            o.Shape = s
            for prop, val in (("Fill", color), ("Transparency", str(transp)), ("SizeSource", "cover" if grp else "stand-in")):
                o.addProperty("App::PropertyString", prop, "RMR")
                setattr(o, prop, val)
            if grp:
                grp.addObject(o)
        doc.recompute()
        base = os.path.join(folder, Assembly + Marker(final))
        doc.saveAs(base + ".FCStd")
        import Import
        Import.export([o for o in doc.Objects if o.TypeId == "Part::Feature"], base + "_assembly.step")
        ReadBack(base + "_assembly.step", shown)
        with open(base + "_checks.txt", "w", encoding="ascii", newline="\n") as f:
            f.write("\n".join(Report(m, results, final)) + "\n")
        App.closeDocument(doc.Name)
        Template(m, base + "_base_plate_holes_template.pdf", final)


# ---------------------------------------------------------------- the checks' own test
def SelfTest():
    """Break one rule at a time. Each case names the rule that must fail; the good model must pass them all."""
    good = Model()
    base = Checks(good)
    fails = [r for r in base if not r[1]]
    print("good model: %d of %d checks pass" % (len(base) - len(fails), len(base)))
    allOk = not fails
    for r in fails:
        print("  FAIL", r)
    x0, y0, x1, y1 = good.box
    ly1 = good.g["outline"][3]

    def With(part=None, add=None, cut=None, **attrs):
        def make():
            m = Model()
            if part:
                s = m.parts[part]
                m.parts[part] = Fuse([s, add]) if add else s.cut(cut)
            for k, val in attrs.items():
                setattr(m, k, val)
            return m
        return make

    def Moved(dx, dy, dz):
        s = good.live.copy()
        s.translate(P(dx, dy, dz))
        return s

    def Screwed():
        m = Model()
        m.screws[2]["insert"].translate(P(-3.0, 3.0, 0))
        return m

    class NoK(Model):
        def Neighbors(self):
            return [(n, (b[0], b[1], b[2], b[3], b[4] + (7.8 if n == "K2" else 0.0), b[5])) for n, b in Model.Neighbors(self)]

    def LowSlots():
        keep, B.LeftFrom = B.LeftFrom, 23.0
        try:
            return Model()
        finally:
            B.LeftFrom = keep

    def LowRing():
        m = Model()
        m.g["sizes"]["RingUnder"] = m.padZ[1] + 2.0
        return m

    def HighDuct():
        m = Model()
        m.parts["terminal cover"] = Fuse([m.parts["terminal cover"], Bx(x1 - 3, y0 + 9, W.DuctTall[W.DuctNarrow] + 2.0, x1, y1 - 9, H - 1)])
        return m

    def FarFan():
        m = Model()
        m.fans[0].translate(P(0, 4.0, 0))
        return m

    def RingIn():
        m = Model()
        m.g["sizes"]["RingRightIn"] = 1.0
        return m

    def OpenPiece():
        m = Model()
        s = m.parts["terminal cover"]
        m.parts["terminal cover"] = Part.makeCompound(s.Faces[1:])
        return m

    def NearHatch():
        m = Model()
        m.fans[1].translate(P(3.0, 0, 0))
        return m

    H = good.H
    cases = [
        ("board 0.5 further left", "air", With(live=Moved(0, -0.5, 0))),
        ("board 0.5 higher", "air", With(live=Moved(0, 0, 0.5))),
        ("a rib inside the hood without film", "air", With("hood", add=Bx(60, y0 + 2, 30, 64, y0 + 5, 40))),
        ("no film on the tongue", "air", With(film=[])),
        ("an insert 3 further in", "insert", Screwed),
        ("a screw post without its side toward the board", "post", With("terminal cover", cut=Bx(x1 - 12, y0 + 7.4, -1, x1 - 3, y0 + 10, 40))),
        ("slots 5 wide", "openings", lambda: Model(design={"SlotW": 5.0})),
        ("a 3 mm hole in the roof", "openings", With("hood", cut=CylZ(100, 240, H - 5, H + 1, 3.0))),
        ("a finger hole in the left wall", "openings", With("hood", cut=CylY(xMid(good), y0 - 1, y0 + 4, 40, 12.0))),
        ("a board 4 nearer to the fan's slots", "openings", With(live=Moved(0, 4.0, 0))),
        ("a tongue of 8", "joint", lambda: Model(design={"Lap": 8.0})),
        ("a tongue with a notch", "joint", With("hood", cut=Bx(good.xs - 1, y0 + 3.1, 30, good.xs + 20, y0 + 8, 36))),
        ("live metal 4 further left and 3 lower, by the slit's open end", "joint", With(live=Moved(0, -4.0, -3.0))),
        ("ribs of 2", "ribs", lambda: Model(design={"Rib": 2.0})),
        ("no upright across the fans", "ribs", lambda: Model(design={"CrossBar": 0.0})),
        ("bars of 1.5 in front of the fans", "ribs", lambda: Model(design={"RibFan": 1.5})),
        ("walls of 2.4", "wall", lambda: Model(design={"Wall": 2.4})),
        ("a thin spot in the roof", "wall", With("hood", cut=Bx(90, 220, H - 1, 110, 240, H + 1))),
        ("half the slots' area", "area", lambda: Model(design={"AreaRight": 1400.0})),
        ("a part 72 tall", "height", lambda: Model(sizes={"PartTop": 72.0})),
        ("K2 7.8 wider", "neighbors", NoK),
        ("the wires beside K2 need 0.5 more", "neighbors", With(edge=good.edge + 0.5)),
        ("a heatsink 1.5 from the hood", "gap", With(whole=Fuse([good.whole, Bx(60, ly1, 30, 90, y1 - 4.5, 50)]))),
        ("the mid ring 5 lower than the hatch knows", "neighbors", LowRing),
        ("a duct wall 3 higher", "exits", HighDuct),
        ("one fan 5 off the hood", "fan", FarFan),
        ("the second fan 3 further back, at the hatch", "fan", NearHatch),
        ("the mid ring's front right bracket left in", "way", With(bracketOut=None)),
        ("a mid ring 1 further in on the right, taken for on", "way", RingIn),
        ("wires beside K2 and K3 30 high", "way", With(laneTall=30.0)),
        ("a foot on the hood over those wires", "way", With("hood", add=Bx(110, y0 - 4.0, 0, 140, y0 + 1, 4))),
        ("the hatch's pad 10 taller", "way", With("hood", add=Bx(good.pad[0], y1 - 1, good.padZ[1] - 1, good.pad[1], y1 + 5, good.padZ[1] + 10))),
        ("a tongue 1 further in", "way", With("hood", add=Bx(good.xs + 2, y1 - 8.0, 30, good.xs + 10, y1 - 6.0, 50))),
        ("a hatch without its rim", "hatch", lambda: Model(design={"HatchPlug": 0.2})),
        ("an unearthed heatsink 1 from the board's edge, and the other live parts 6 in", "place",
         lambda: Model(sizes={"SinkEarthed": "no", "SinkRight": 1.0, "SinkLeft": 1.0, "LiveLeft": 6.0, "LiveRight": 6.0, "LiveRightAtFan": 6.0, "Width": 118.0})),
        ("a smaller margin beside the fans than on the whole edge", "place", lambda: Model(sizes={"LiveRight": 3.0, "LiveRightAtFan": 1.0})),
        ("the mid ring at 82, above the fans' 83", "place", lambda: Model(sizes={"RingUnder": 82.0})),
        ("a solder tail of 7", "under", lambda: Model(sizes={"TailLength": 7.0})),
        ("left slots from 23 up", "openings", LowSlots),
        ("two rails of the left grille not cut", "area", With("hood", add=Bx(40, y0, 30, 160, y0 + 3, 60))),
        ("a lug on the left wall", "neighbors", With("hood", add=Bx(120, y0 - 8.0, 30, 130, y0 + 1, 40))),
        ("a shelf inside the terminal cover's way down", "way", With("terminal cover", add=Bx(good.xs + 1, y0 + 2, 40, good.xs + 8, y0 + 6, 45))),
        ("the hatch down to 18", "hatch", lambda: Model(design={"HatchZ0": 18.0})),
        ("the hatch laps 6.5", "hatch", lambda: Model(design={"HatchLap": 6.5})),
        ("a capacitor point low behind the wall", "hatch", lambda: Model(caps=[("low", 155.0, 1.0, 2.0)])),
        ("a wire of 4.2", "exits", With(exits=dict(good.exits, mains=dict(good.exits["mains"], wires=[("L", 4.2)] * 4)))),
        ("the wire groups 5 apart", "exits", With(exits=dict(good.exits, mains=dict(good.exits["mains"], span=(good.exits["24 V"]["span"][1] + 5, y1 - 20))))),
        ("a piece 260 long", "print", With("terminal cover", add=Bx(x1 - 1, 240, 60, x1 + 220, 250, 70))),
        ("a ledge that needs support", "print", With("hood", add=Bx(60, y0 + 2, 30, 64, y0 + 9, 60))),
        ("the hatch pushed into the hood", "overlap", With("hatch", add=Bx(good.pad[0], y1, 40, good.pad[0] + 5, y1 + 8, 45))),
        ("the fan beside the slots", "fan", With(grille=(good.g["fan"][0] + 10, good.g["fan"][0] + 90))),
        ("a board too long for the box", "place", lambda: Model(sizes={"Length": 226.0})),
        ("terminals at the front", "place", lambda: Model(sizes={"TerminalEdge": "front"})),
        ("fins front to back", "place", lambda: Model(sizes={"Fins": "along"})),
        ("a piece without one of its faces", "mesh", OpenPiece),
        ("a piece in two halves", "solid", With("hatch", cut=Bx(0, 0, 45, 400, 400, 47))),
    ]
    for what, rule, make in cases[Share[0]::Share[1]]:
        try:
            got = Checks(make(), only=(rule,))
            caught = any(not ok for _, ok, _ in got)
            text = next((t for _, ok, t in got if not ok), "")
        except Exception as e:                                       # a crash is not a check that noticed
            caught, text = False, "crashed: %r" % e
        allOk = allOk and caught
        print("%s  %-46s %-10s %s" % ("caught" if caught else "MISSED", what, rule, text))
    # the marker: no final file name while one size is assumed, and a final one without the words once all are measured
    state = (dict(B.Board), B.CapPointsState, B.WiresState, B.MountHolesState)
    try:
        B.Board = {k: (a, B.MEASURED, c) for k, (a, _, c) in state[0].items()}
        B.CapPointsState = B.WiresState = B.MountHolesState = B.MEASURED
        try:                                                         # the two gaps are still empty
            FileNames(True)
            empty = False
        except RuntimeError:
            empty = True
        print("%s  final files with the board's place still empty" % ("caught" if empty else "MISSED"))
        B.Board = {k: (1.0 if a is None else a, b, c) for k, (a, b, c) in B.Board.items()}
        fine = empty and Mark not in "".join(FileNames(True).values()) and all(Mark in n for n in FileNames(False).values())
        for k in list(B.Board):
            keep = B.Board[k]
            B.Board[k] = (keep[0], B.ASSUMED, keep[2])
            try:
                FileNames(True)
                fine = False
                print("MISSED  final files with %s assumed" % k)
            except RuntimeError:
                pass
            B.Board[k] = keep
    finally:
        B.Board, B.CapPointsState, B.WiresState, B.MountHolesState = state
    print("%s  final file names only when every size is measured" % ("caught" if fine else "MISSED"))
    # not mirrored: seen from the box's front, the hatch is on the right and the terminals are at the back
    b, c = good.parts["hatch"].BoundBox, good.parts["terminal cover"].BoundBox
    side = b.XMin > c.XMax - 1 and c.YMin > good.parts["hood"].BoundBox.YMin and P(1, 0, 0).cross(P(0, 1, 0)).z < 0
    print("%s  hatch on the right, terminals at the back, axes turned as in build_box_model.py" % ("ok    " if side else "WRONG "))
    return allOk and fine and side


def xMid(m):
    return (m.box[0] + m.xs) / 2


# ---------------------------------------------------------------- which boards fit
def Scaled(length, width):
    """The assumed board's inner sizes for another length: the heatsink gets shorter, the rest keeps its distance to the back."""
    less = B.Value("Length") - length
    return {"Length": length, "Width": width, "SinkTo": B.Value("SinkTo") - max(0.0, less), "FanStretch": B.Value("FanStretch") - max(0.0, less),
            "SinkRight": 12.0, "SinkLeft": min(25.0, width / 4)}


def ScaledCaps(length):
    return [(n, a - max(0.0, B.Value("Length") - length), b, z) for n, a, b, z in B.CapPoints]


def Sweep():
    lines = ["A planning table, not a cover: nothing here is for use before the board is measured.", "", "Which boards fit the control box with the printed cover (tools/build_psu_cover.py, issue 581)",
             "Room as drawn in tools/draw_wiring.py: x %.1f to %.1f, y %.1f to %.1f." % (Room()[0], Room()[2], Room()[1], Room()[3]), "",
             "1. Longest board for each width, between the outermost live parts, if the board may still be moved.", "",
             "   live width   longest live length   with V-0 film on the front wall and no slots there"]
    plain = dict({k: 0.0 for k in B.Board if k.startswith(("Past", "Live")) and k != "LowestAbove"}, FrontGap=None, RightGap=None, PartTop=60.0,
                 SinkTop=50.0)
    for w in range(100, 118, 2):
        best = {False: None, True: None}
        for n in range(1500, 2400, 2):
            g = B.CoverOutside(Room(), dict(plain, **Scaled(n / 10.0, float(w))), ScaledCaps(n / 10.0))
            if not g["why"]:
                best[bool(g["film"])] = n / 10.0
        lines.append("   %6d       %7s               %s" % (w, best[False] or "none", best[True] or "-"))
    top = B.Value("LowestAbove") - B.Above - B.Wall - B.Air
    lines += ["", "2. Height: the tallest part may reach %.1f over the base plate if the lowest thing above it is at %.1f, as drawn."
              % (top, B.Value("LowestAbove")), "   In general: lowest thing above, less 17.", "",
              "3. Full model and all checks, board placed where it fits best. Live margins are 0 unless given.", ""]
    allFine = True
    # (length, width, tallest, other sizes, expected to pass)
    near = {"LiveLeft": 2.0, "LiveRight": 2.0, "LiveRightAtFan": 2.0}
    cases = [(160, 100, 50, {}, True), (200, 105, 56, {}, True), (210, 111, 62, {}, True), (217, 111, 60, {}, True),
             (217, 118, 60, {}, False), (217, 118, 60, {"LiveLeft": 3.5, "LiveRight": 1.0, "LiveRightAtFan": 8.0}, False),
             (217, 118, 60, {"LiveLeft": 4.0, "LiveRight": 4.0, "LiveRightAtFan": 4.0}, True),
             (210, 114, 62, {"SinkEarthed": "no", "SinkRight": 1.0, "LiveLeft": 2.0, "LiveRight": 4.0, "LiveRightAtFan": 4.0}, True), (190, 95, 58, {}, True), (232, 122, 62, {}, False),
             (210, 114, 62, {}, False), (210, 114, 62, near, True), (210, 111, 72, {}, False), (210, 111, 62, {"PastRight": 4.0}, True),
             (210, 111, 62, {"FrontGap": 16.0, "RightGap": 14.2}, True)]
    for L, w, top, more, want in cases[Share[0]::Share[1]]:
        s = dict(plain, PartTop=float(top), **Scaled(float(L), float(w)))
        s["SinkTop"] = min(58.0, top - 2.0)
        s.update(more)
        bad = B.CoverOutside(Room(), s, ScaledCaps(float(L)))["why"]  # a board that is refused is not built
        if not bad:
            print("checking %d x %d x %d %s" % (L, w, top, more), flush=True)
            m = Model(sizes=s, caps=ScaledCaps(float(L)))
            bad = [t for _, ok, t in Checks(m) if not ok]
        fine = not bad
        allFine = allFine and fine == want
        label = "%d x %d, tallest %d%s" % (L, w, top, "".join(", %s %s" % (k, a if isinstance(a, str) else "%.4g" % a) for k, a in more.items()))
        lines.append("   %-60s %s%s" % (label, "fits" if fine else "refused", "" if fine == want else "   NOT AS EXPECTED"))
        if fine and m.g["ringOff"]:
            lines.append("      the hood only goes in with the mid ring off")
        if fine and m.film:
            lines.append("      with V-0 film: " + "; ".join(n for n, _ in m.film))
        for t in bad:
            lines.append("      " + t)
    print("\n".join(lines))
    if Share == (0, 1):
        os.makedirs(OutDir, exist_ok=True)
        with open(os.path.join(OutDir, Assembly + "_sizes.txt"), "w", encoding="ascii", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    return allFine


def Main():
    mode = os.environ.get("RMR_PSU_MODE", "build")
    try:
        ok = {"build": Build, "selftest": SelfTest, "sweep": Sweep}[mode]()
    except Exception:
        traceback.print_exc()
        sys.stdout.write(traceback.format_exc())
        ok = False
    if mode == "build" and ok and B.Assumed():
        mode = "build, trial set only, not for use"
    print("RESULT: %s (%s)" % ("PASS" if ok else "FAIL", mode))
    sys.stdout.flush()


Main()
