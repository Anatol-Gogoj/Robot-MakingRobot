# Builds the enclosure's softwall tent (issue 344, ADR-0032) from the enclosure interface (tools/enclosure_interface.py):
#   the four outboard 2020 corner posts from the bench, the 2020 roof ring and a roof cross bar beside the outlet,
#   the ties from each post to the gantry's corner post, cast corner brackets at every joint,
#   the film cover (one sealed cover of taped panels: four walls, the roof, the F-SYR flap and the L-shaped F-STO flap)
#   with its hems, flanges, side skirts, zips and hook-and-loop strips,
#   the roof outlet's printed grille frame and clamp ring,
# and checks every part against the keep-ins the interface generator builds (tools/build_enclosure_interface.py,
# loaded and run up to its Main(): the head's swept volume, the syringe block, the spin coater lids and basin, the
# storage keep-ins, the Y steppers, the control box and its lift-out).
#
# Every interface number is read from tools/enclosure_interface.py; none is redefined here. The part-design values
# below (Local) carry their own tags: a failed check that rests on an ASSUMED or PROVISIONAL value reads OWED, a
# failed check on firm values reads FAIL, and only a FAIL makes the run exit non-zero.
#
# Run with FreeCAD's console:
#   "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_enclosure_tent.py
# Writes to CAD/17_enclosure/:
#   17-30_Tent_v01.FCStd, 17-30_Tent_v01_assembly.step (closed), 17-30_Tent_v01_assembly_open.step (flaps rolled),
#   17-30_Tent_v01_checks.txt, 17-30_Tent_v01_patterns.pdf (cut sheets, cut list, assembly),
#   17-41_Outlet_frame_v01_1pcs_N0.4_PETG.step and 17-42_Outlet_clamp_ring_v01_1pcs_N0.4_PETG.step (print pose),
#   17-43_Tent_film_panels_v01_9pcs_stock.dxf (the film panels at 1:1, mm, nested on the film sheet).
# The 2020 cuts (17-31 to 17-35) and the bought brackets (17-36) have no file: the cut list is in the checks and the
# patterns PDF.

import math
import os
import sys

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
OutDir = os.path.join(Root, "CAD", "17_enclosure")
Stem = "17-30_Tent_v01"
sys.path.insert(0, Here)

import enclosure_interface as E  # noqa: E402


def LoadGenerator(name):
    """Run a tools/ generator up to its final Main() call and return its namespace."""
    path = os.path.join(Here, name)
    src = open(path, encoding="utf-8").read()
    ns = {"__file__": path}
    exec(compile(src[:src.rindex("\nMain()")], name, "exec"), ns)
    return ns


I = LoadGenerator("build_enclosure_interface.py")   # the interface generator's geometry, keep-ins and air model
Box3, Bb, Meets, Fmt = I["Box3"], I["Bb"], I["Meets"], I["Fmt"]

# ------------------------------------------------------------------------------------------ part-design values
# Values of this part, not of the interface: (value, tag, source). The tags mean what they mean in the interface.
Local = {}


def L(name, value, tag, source):
    Local[name] = (value, tag, source)
    return value


HL = L("HookLoopT", 4.0, "ASSUMED", "engaged hook-and-loop pair, both tapes with their adhesive; part not chosen")
HookW = L("HookW", 20.0, "INTERFACE", "hook-and-loop tape width, 3/4 in class, as wide as a 2020 face")
FilmT = L("FilmT", 0.3, "ASSUMED", "film thickness: the interface's 'about 0.3 mm'; the recommended McMaster 52365T54 "
          "static-control vinyl is 12 mil (0.30 mm)")
FilmRho = L("FilmRho", 1300.0, "ASSUMED", "film density, kg/m3, flexible PVC taken as 1.3 g/cm3; not read from a "
            "datasheet")
SheetWL = L("SheetWL", (60 * E.IN, 120 * E.IN), "ASSUMED", "film sheet: McMaster 52365T54 static-control vinyl curtain, "
            "5 x 10 ft (the recommended film; part not bought)")
SkirtL = L("SkirtL", E.SideSealBand["H"][1] - E.SideSealBand["H"][0], "CAD", "the side film's skirt inside the side "
           "skin: the interface's SideSealBand, h %.0f..%.0f (#344, 2026-12-05); "
           % (E.SideSealBand["H"][0], E.SideSealBand["H"][1]) + "room for a 20 mm "
           "hook strip with 5 mm each side")
Fw = L("FlangeW", E.Member + HL, "DERIV", "the rear wall's bottom flange: across the hook strip (20) from the film "
       "plane, which stands HookLoopT out from the 2020 faces")
FrontSealY1 = L("FrontSealY1", min(E.TentPlan["Y"][0] + E.Member, E.ReachFront - E.Head["BRBody"] - E.HeadSkinClear),
                "DERIV", "the front seal's inner edge on the front top member: HeadSkinClear in front of the head's widest "
                "tier at its front reach (ReachFront - BRBody = %.2f), so the strip is %.1f wide there (16 mm, 5/8 in "
                "tape)" % (E.ReachFront - E.Head["BRBody"], min(E.TentPlan["Y"][0] + E.Member, E.ReachFront -
                                                                E.Head["BRBody"] - E.HeadSkinClear) - E.TentPlan["Y"][0]))
FwF = L("FrontFlangeW", FrontSealY1 - (E.TentPlan["Y"][0] - HL), "DERIV", "the front walls' and flaps' bottom flange: "
        "from the film plane (HookLoopT out from the 2020 faces) to FrontSealY1")
Td = L("TurnDown", E.Member + HL, "DERIV", "the roof's edge turned down over the ring's outer faces (20) from the roof, "
       "which lies HookLoopT over the ring top")
Cw = L("CornerWrap", E.Member, "INTERFACE", "the side walls wrap this far around each post onto its front or back face, "
       "under the front or rear wall: a taped lap seam on the post")
HingeLap = L("HingeLap", 25.0, "INTERFACE", "the flaps' taped hinge laps")
ZipW = L("ZipW", 32.0, "ASSUMED", "a zip's two tapes together, across; part not chosen")
ZipT = L("ZipT", 2.0, "ASSUMED", "a zip's thickness over the film")
RollTeff = L("RollTeff", 1.0, "ASSUMED", "effective thickness of a hand-rolled flap with its zip tapes (loose roll, "
             "about 3x the film)")
RoofPull = L("RoofPull", 20.0, "ASSUMED", "roof film pretension when hooked to the ring, N per m of edge (a firm hand "
             "pull); an install instruction, not measured")
StockL = L("StockL", 1500.0, "ASSUMED", "2020 stock length (6 mm slot, the gantry's profile): 1500 mm sticks; the box's "
           "1000 mm sticks (tools/draw_wiring.py StickL) are shorter than a post")
BracketLeg = L("BracketLeg", 20.0, "CAD", "cast 2020 corner bracket, 17 x 20 (tools/draw_wiring.py BracketW and the "
               "TOCLUX kit of its BoM)")
BracketW = L("BracketW", E.Dw.BracketW, "CAD", "tools/draw_wiring.py BracketW")
# the outlet's grille frame
OFlange = L("OutletFlange", 15.0, "INTERFACE", "the grille frame's and clamp ring's flanges round the opening (front, "
            "back and left; on the right the cross bar backs the film)")
OPlateT = L("OutletPlateT", 3.0, "INTERFACE", "printed plate thickness of the grille frame and the clamp ring")
OBarW = L("OutletBarW", 2.5, "INTERFACE", "grille bar width (2 along Y, 3 along X, and a rail OutletPlateT wide along "
          "the right edge, against the cross bar)")
OBarD = L("OutletBarD", 4.0, "INTERFACE", "grille bar depth, tops flush with the frame's top face")
OBossD = L("OutletBossD", 8.0, "INTERFACE", "M3 boss under the frame, with a hex nut pocket")
OBossH = L("OutletBossH", 6.0, "INTERFACE", "M3 boss depth under the plate, with the nut pocket at its bottom")
OScrewL = L("OutletScrewL", 12.0, "INTERFACE", "M3 x 12 socket head through clamp ring, film, plate and boss into a hex "
            "nut in the boss's pocket")
ONutAF = L("OutletNutAF", 5.9, "INTERFACE", "the nut pocket across flats: an M3 nut is 5.5, plus clearance for a print")
ONutT = L("OutletNutT", 2.4, "CAD", "M3 hex nut thickness (ISO 4032)")

# ------------------------------------------------------------------------------------------ interface numbers
T = E.TopMemberTop                     # h 420: the tent's bottom seal plane
Htop = E.TentTopH                      # h 1130.4: the roof ring's top
RingH0 = E.TentRingH[0]                # h 1110.4
X0, X1 = E.TentPlan["X"]               # the side plane
Y0, Y1 = E.TentPlan["Y"]               # the frame's front and back outer faces
M = E.Member
W = Htop - T                           # wall height, 710.4
H0 = E.Skin["H"][0]                    # the bench, h 0 (GantryFootH 0)
FSYR = [o for o in E.TentOpenings if o["Name"] == "F-SYR"][0]
FSTO = [o for o in E.TentOpenings if o["Name"] == "F-STO"][0]
OUT = E.Outlet
Rails2040 = {n: Bb(s) for n, s in I["FrameMembers"]() if n.endswith("rail2040")}
GPosts = {n: Bb(s) for n, s in I["FrameMembers"]() if n.startswith("post_")}
Members = {n: Bb(s) for n, s in I["FrameMembers"]()}
# the posts: E.Posts lists (x, y) of their -X, -Y corner; left posts at X0, right at X1 - M; front at Y0, back at Y1 - M
PostName = {}
for (px, py) in E.Posts:
    PostName[(px, py)] = ("L" if px < 0.5 * (X0 + X1) else "R") + ("F" if py < 0.5 * (Y0 + Y1) else "B")

# the tie struts are the interface's (E.TieStruts, #344 choice 3): the lower ties lie on the bench, the upper ones
# HeadSkinClear under the Y steppers' (ASSUMED) band, so the struts and their brackets never meet the steppers' sweep,
# whatever its Y extent
TieLow, TieUp = sorted(set((b[4], b[5]) for b in E.TieStruts))
TieOf = {}                              # (post, "low" or "up"): its tie box
for b in E.TieStruts:
    owner = [p for p in E.Posts
             if abs(b[2] - p[1]) < 1e-9 and (abs(b[0] - (p[0] + M)) < 1e-9 or abs(b[1] - p[0]) < 1e-9)]
    if len(owner) != 1:
        raise ValueError("tools/enclosure_interface.py TieStruts box %r does not start at one outboard post" % (b,))
    TieOf[(owner[0], "low" if (b[4], b[5]) == TieLow else "up")] = tuple(b)
if len(TieOf) != 2 * len(E.Posts):
    raise ValueError("tools/enclosure_interface.py TieStruts: %d ties for %d posts, want a low and an upper tie each"
                     % (len(TieOf), len(E.Posts)))
# the roof cross bar: right of the outlet, under the roof, from the front ring rail to the back one; it carries the
# grille frame on its -X face and backs the roof film along F-STO's left zip
Bar = (OUT["X"][1], OUT["X"][1] + M)


# ------------------------------------------------------------------------------------------ report
class Report(I["Report"]):
    """The interface generator's report, with this generator's own values resolved first."""

    def Check(self, ok, text, deps=()):
        if ok:
            self.Lines.append("  PASS  " + text)
            return True
        soft = []
        for d in dict.fromkeys(deps):
            tag = Local[d][1] if d in Local else (d if d in E.Soft else E.TagOf(d))
            if tag not in I["Firm"]:
                soft.append("%s (%s)" % (d, tag))
        if soft:
            self.Owed += 1
            self.OwedList.append((text, soft))
            self.Lines.append("  OWED  " + text)
            self.Lines.append("        rests on " + ", ".join(soft))
        else:
            self.Bad += 1
            self.Lines.append("  FAIL  " + text)
        return False


# ------------------------------------------------------------------------------------------ geometry helpers
def Bracket(p, a, b, w):
    """A cast corner bracket as its envelope: a right triangle with legs BracketLeg along unit vectors a and b from the
    inside corner p, BracketW wide along w (centred on p)."""
    P, A, B, Wv = V(*p), V(*a) * BracketLeg, V(*b) * BracketLeg, V(*w)
    base = P - Wv * (BracketW / 2.0)
    face = Part.Face(Part.makePolygon([base, base + A, base + B, base]))
    return face.extrude(Wv * BracketW)


def BoxGap(a, b):
    return I["BoxGap"](a, b)


def MemberDeps(name):
    """What a gantry member's place rests on: the front and back members' heights are measured, the corner posts' X too
    (FramePlace); the side members' heights and the 2040s' plan are not."""
    if name.endswith("rail2040"):
        return ["SideRails"]
    if name.startswith(("left", "right")):
        return ["MemberBands.left/right"]
    return ["MemberBands.front/back"] + list(I["FramePlace"])


def Dist(a, b, need):
    """Least distance between two solids, or a value >= need when their bounding boxes are already that far apart."""
    g = BoxGap(Bb(a), Bb(b))
    if g >= need + 1.0:
        return g
    return a.distToShape(b)[0]


# ------------------------------------------------------------------------------------------ the rigid frame
def Frame():
    """{name: solid} of the 2020 parts and the brackets, and the cut list [(id, name, length, count)]."""
    out, cuts = {}, []
    ring = (RingH0, Htop)
    for (px, py) in E.Posts:
        out["Post_" + PostName[(px, py)]] = Box3(px, px + M, py, py + M, H0, RingH0)
    out["Ring_front"] = Box3(X0, X1, Y0, Y0 + M, *ring)
    out["Ring_back"] = Box3(X0, X1, Y1 - M, Y1, *ring)
    out["Ring_left"] = Box3(X0, X0 + M, Y0 + M, Y1 - M, *ring)
    out["Ring_right"] = Box3(X1 - M, X1, Y0 + M, Y1 - M, *ring)
    out["Ring_crossbar"] = Box3(Bar[0], Bar[1], Y0 + M, Y1 - M, *ring)
    brackets = {}
    for (px, py) in E.Posts:
        n = PostName[(px, py)]
        sx = 1 if n[0] == "L" else -1
        sy = 1 if n[1] == "F" else -1
        xi = px + M if sx > 0 else px            # the post's inner faces
        yi = py + M if sy > 0 else py
        # top corner: post to the long rail, post to the side rail, side rail to the long rail
        brackets["Br_%s_top_long" % n] = Bracket((xi, py + M / 2, RingH0), (0, 0, -1), (sx, 0, 0), (0, 1, 0))
        brackets["Br_%s_top_side" % n] = Bracket((px + M / 2, yi, RingH0), (0, 0, -1), (0, sy, 0), (1, 0, 0))
        brackets["Br_%s_top_ring" % n] = Bracket((xi, yi, RingH0 + M / 2), (sx, 0, 0), (0, sy, 0), (0, 0, 1))
        # the ties to the gantry's corner post (outer face at the frame's outer X), at the bench and under the steppers
        gx = E.Frame["OuterX"][0] if sx > 0 else E.Frame["OuterX"][1]
        tx = (xi, gx) if sx > 0 else (gx, xi)
        for tag, (h0, h1) in (("low", TieLow), ("up", TieUp)):
            tb = TieOf[((px, py), tag)]
            if max(abs(u - w) for u, w in zip(tb, (tx[0], tx[1], py, py + M, h0, h1))) > 1e-9:
                raise ValueError("tie %s %s: the interface's box %r is not the post-to-frame strut" % (n, tag, tb))
            out["Tie_%s_%s" % (n, tag)] = Box3(*tb)
            hz, dz = (h1, 1) if tag == "low" else (h0, -1)      # brackets on top of the low tie, under the upper one
            brackets["Br_%s_tie%s_post" % (n, tag)] = Bracket((xi, py + M / 2, hz), (0, 0, dz), (sx, 0, 0), (0, 1, 0))
            brackets["Br_%s_tie%s_frame" % (n, tag)] = Bracket((gx, py + M / 2, hz), (0, 0, dz), (-sx, 0, 0),
                                                               (0, 1, 0))
    for yy, sy in ((Y0 + M, 1), (Y1 - M, -1)):
        brackets["Br_crossbar_%s" % ("front" if sy > 0 else "back")] = Bracket(
            (Bar[0], yy, RingH0 + M / 2), (-1, 0, 0), (0, sy, 0), (0, 0, 1))
    tie = abs(out["Tie_LF_low"].BoundBox.XLength)
    cuts = [("17-31", "post", RingH0 - H0, 4), ("17-32", "ring rail, front and back", X1 - X0, 2),
            ("17-33", "ring rail, left and right", Y1 - Y0 - 2 * M, 2),
            ("17-34", "roof cross bar", Y1 - Y0 - 2 * M, 1), ("17-35", "tie strut", tie, 8)]
    return out, brackets, cuts


def Hooks():
    """{name: solid}: the hook-and-loop pairs (engaged, HookLoopT thick) on the frame and the skin."""
    out = {}
    r2040 = sorted(Rails2040.values())
    # bottom seal, front: the front top member's top between the side 2040s' feet, and the front chase caps over the
    # side chases (the interface's ChaseCap_FrontLeft/Right) between the posts and the frame
    out["Hook_seal_front_member"] = Box3(r2040[0][1], r2040[1][0], Y0, FrontSealY1, T, T + HL)
    out["Hook_seal_front_capL"] = Box3(X0 + M, E.Frame["OuterX"][0], Y0, FrontSealY1, T, T + HL)
    out["Hook_seal_front_capR"] = Box3(E.Frame["OuterX"][1], X1 - M, Y0, FrontSealY1, T, T + HL)
    for i, b in enumerate(r2040):
        out["Hook_seal_2040end_%d" % (i + 1)] = Box3(b[0], b[1], Y0 - HL, Y0, T, b[5])
    # bottom seal, rear: on the rear chase cap behind the wall plane
    out["Hook_seal_rear_cap"] = Box3(X0, X1, Y1 + HL, Y1 + HL + HookW, T, T + HL)
    # bottom seal, sides: the side skins' inner faces between the posts, under the skirts
    for side, x in (("L", X0), ("R", X1)):
        xs = (x, x + HL) if side == "L" else (x - HL, x)
        sb = E.SideSealBand
        out["Hook_seal_skin%s" % side] = Box3(xs[0], xs[1], sb["Y"][0], sb["Y"][1], sb["H"][0] + 5, sb["H"][1] - 5)
    # holding strips: the posts' film faces from h 420 to the ring, the ring's outer faces and top, the cross bar's top
    for (px, py) in E.Posts:
        n = PostName[(px, py)]
        xs = (px - HL, px) if n[0] == "L" else (px + M, px + M + HL)
        ys = (py - HL, py) if n[1] == "F" else (py + M, py + M + HL)
        out["Hook_post%s_side" % n] = Box3(xs[0], xs[1], py, py + M, T, RingH0)
        out["Hook_post%s_face" % n] = Box3(px, px + M, ys[0], ys[1], T, RingH0)
    out["Hook_ring_front"] = Box3(X0, X1, Y0 - HL, Y0, RingH0, Htop)
    out["Hook_ring_back"] = Box3(X0, X1, Y1, Y1 + HL, RingH0, Htop)
    out["Hook_ring_left"] = Box3(X0 - HL, X0, Y0, Y1, RingH0, Htop)
    out["Hook_ring_right"] = Box3(X1, X1 + HL, Y0, Y1, RingH0, Htop)
    out["Hook_ring_top"] = (Box3(X0, X1, Y0, Y1, Htop, Htop + HL)
                            .cut(Box3(X0 + M, X1 - M, Y0 + M, Y1 - M, Htop - 1, Htop + HL + 1)))
    out["Hook_crossbar_top"] = Box3(Bar[0], Bar[1], Y0 + M, Y1 - M, Htop, Htop + HL)
    return out


# ------------------------------------------------------------------------------------------ the film cover
class Panel:
    """A film panel: axis-aligned rectangles in its flat pattern (u, v), each mapped onto a plane of the tent."""

    def __init__(self, pid, name, note):
        self.Id, self.Name, self.Note = pid, name, note
        self.Rects = []          # (u0, u1, v0, v1, map, normal, kind)
        self.Folds, self.Zips, self.HookZones, self.Labels = [], [], [], []
        self.HolesRect, self.HolesCirc = [], []

    def Add(self, u0, u1, v0, v1, mp, normal, kind):
        if u1 - u0 > 1e-6 and v1 - v0 > 1e-6:
            self.Rects.append((u0, u1, v0, v1, mp, normal, kind))

    def Solid(self, kinds=None):
        boxes = []
        for u0, u1, v0, v1, mp, (ax, sg), kind in self.Rects:
            if kinds is not None and kind not in kinds:
                continue
            a, b = mp(u0, v0), mp(u1, v1)
            lo = [min(a[k], b[k]) for k in range(3)]
            hi = [max(a[k], b[k]) for k in range(3)]
            if sg > 0:
                hi[ax] = lo[ax] + FilmT
            else:
                lo[ax] = hi[ax] - FilmT
            boxes.append(Box3(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        if not boxes:
            return None
        s = boxes[0].fuse(boxes[1:]) if len(boxes) > 1 else boxes[0]
        for (u0, u1, v0, v1) in self.HolesRect:
            for r in self.Rects:
                if r[0] <= u0 and u1 <= r[1] and r[2] <= v0 and v1 <= r[3]:
                    a, b = r[4](u0, v0), r[4](u1, v1)
                    s = s.cut(Box3(min(a[0], b[0]) - 1e-3, max(a[0], b[0]) + 1e-3, min(a[1], b[1]) - 1e-3,
                                   max(a[1], b[1]) + 1e-3, min(a[2], b[2]) - 1, max(a[2], b[2]) + 1))
        for (u, v, d) in self.HolesCirc:
            for r in self.Rects:
                if r[0] <= u <= r[1] and r[2] <= v <= r[3]:
                    p = r[4](u, v)
                    s = s.cut(Part.makeCylinder(d / 2.0, 4.0, V(p[0], p[1], p[2] - 2.0)))
        return s.removeSplitter()

    def Flat(self):
        """The flat pattern as one planar face (the union of the rectangles, holes cut)."""
        faces = [Part.makePlane(u1 - u0, v1 - v0, V(u0, v0, 0)) for u0, u1, v0, v1, _, _, _ in self.Rects]
        f = faces[0].fuse(faces[1:]) if len(faces) > 1 else faces[0]
        f = f.removeSplitter()
        for (u0, u1, v0, v1) in self.HolesRect:
            f = f.cut(Part.makePlane(u1 - u0, v1 - v0, V(u0, v0, 0)))
        for (u, v, d) in self.HolesCirc:
            f = f.cut(Part.Face(Part.Wire(Part.makeCircle(d / 2.0, V(u, v, 0)))))
        if len(f.Faces) != 1:
            raise ValueError("panel %s: flat pattern is %d faces" % (self.Name, len(f.Faces)))
        return f.Faces[0]


def FrontMap(x0):
    """Front wall plane, on the hook layer: u = X - x0 (seen from outside, +X right), v from the flange's fold (h 420 +
    HookLoopT) up."""
    return lambda u, v: (x0 + u, Y0 - HL, T + HL + v)


def FrontFlangeMap(x0):
    """The front flange folds inward onto the hook strip on the member top and the front chase caps."""
    return lambda u, v: (x0 + u, Y0 - HL - v, T + HL)


def FrontNotches():
    """X ranges where the front flange cannot fold in: the posts and the side 2040s' feet, with what stands there."""
    n = [(px, px + M, "post") for (px, py) in E.Posts if PostName[(px, py)][1] == "F"]
    n += [(b[0], b[1], "2040") for b in Rails2040.values()]
    return sorted(n)


def AddFrontFlange(p, xa, xb, x0):
    """The flange under a front panel spanning X xa..xb, notched at the posts and the 2040 feet (u from x0). Over a
    2040 foot the wall hooks to the patch on the 2040's front end instead: a loop zone there."""
    xs = [xa]
    for a, b, what in FrontNotches():
        if b <= xa or a >= xb:
            continue
        xs += [max(a, xa), min(b, xb)]
        if what == "2040":
            p.HookZones.append((max(a, xa) - x0, min(b, xb) - x0, 0.0, E.SideRailH - HL))
    xs.append(xb)
    for i in range(0, len(xs), 2):
        if xs[i + 1] - xs[i] > 1e-6:
            p.Add(xs[i] - x0, xs[i + 1] - x0, -FwF, 0.0, FrontFlangeMap(x0), (2, 1), "flange")
            p.HookZones.append((xs[i] - x0, xs[i + 1] - x0, -FwF, -HL))
            p.Folds.append((xs[i] - x0, 0.0, xs[i + 1] - x0, 0.0))


def Panels():
    """The film cover's panels, each with its flat pattern and its place on the tent. The film lies on the hook layer
    (HookLoopT) over the posts and the ring, so its planes stand HL outside the 2020 faces: the side walls at X0 - HL
    and X1 + HL, the front and rear walls at Y0 - HL and Y1 + HL, the roof at TentTopH + HL."""
    out = []
    xL, xR, yF, yB = X0 - HL, X1 + HL, Y0 - HL, Y1 + HL
    Wf = Htop - (T + HL)                       # front and rear walls: from the flange's fold to the ring's top
    # --- roof: u = X - xL, v = Y - yF, seen from above with the front at the bottom
    Lx, Ly = xR - xL, yB - yF
    roof = Panel("ROOF", "Roof", "seen from above, front edge at the bottom; loop on the underside along the ring and "
                 "the cross bar")
    rmap = lambda u, v: (xL + u, yF + v, Htop + HL)
    a, b = FSTO["X"][0] - xL, FSTO["X"][1] - xL
    r1 = FSTO["RoofY"][1] - yF
    for (ua, ub, va, vb) in ((0.0, a, 0.0, Ly), (a, b, r1, Ly), (b, Lx, 0.0, Ly)):
        roof.Add(ua, ub, va, vb, rmap, (2, 1), "roof")
    for (ua, ub) in ((0.0, a), (b, Lx)):          # front turn-down, not over F-STO (the flap folds there)
        roof.Add(ua, ub, -Td, 0.0, lambda u, v: (xL + u, yF, Htop + HL + v), (1, -1), "turn-down")
        roof.Folds.append((ua, 0.0, ub, 0.0))
    roof.Add(0.0, Lx, Ly, Ly + Td, lambda u, v: (xL + u, yB, Htop + HL - (v - Ly)), (1, 1), "turn-down")
    roof.Add(-Td, 0.0, 0.0, Ly, lambda u, v: (xL, yF + v, Htop + HL + u), (0, -1), "turn-down")
    roof.Add(Lx, Lx + Td, 0.0, Ly, lambda u, v: (xR, yF + v, Htop + HL - (u - Lx)), (0, 1), "turn-down")
    roof.Folds += [(0.0, Ly, Lx, Ly), (0.0, 0.0, 0.0, Ly), (Lx, 0.0, Lx, Ly)]
    roof.HookZones += [(HL, a, HL, HL + M), (b, Lx - HL, HL, HL + M), (HL, Lx - HL, Ly - HL - M, Ly - HL),
                       (HL, HL + M, HL, Ly - HL), (Lx - HL - M, Lx - HL, HL, Ly - HL),
                       (Bar[0] - xL, Bar[1] - xL, Y0 + M - yF, Y1 - M - yF)]
    o = OUT
    roof.HolesRect.append((o["X"][0] - xL, o["X"][1] - xL, o["Y"][0] - yF, o["Y"][1] - yF))
    for (x, y) in OutletScrews():
        roof.HolesCirc.append((x - xL, y - yF, 3.4))
    roof.Zips += [(a, 0.0, a, r1), (b, 0.0, b, r1)]
    out.append(roof)
    # --- front wall pieces between the openings (u from each piece's left edge; the end pieces reach the corners of
    # the hook layer, over the side walls' wraps)
    spans, x = [], X0
    for op in sorted((FSYR, FSTO), key=lambda q: q["X"][0]):
        spans.append((x, op["X"][0]))
        x = op["X"][1]
    spans.append((x, X1))
    for i, (xa, xb) in enumerate(spans):
        if xb - xa < 1e-6:
            continue
        ea = xL if abs(xa - X0) < 1e-9 else xa
        eb = xR if abs(xb - X1) < 1e-9 else xb
        p = Panel("WF%d" % (i + 1), "Front wall %d (X %.1f..%.1f)" % (i + 1, ea, eb),
                  "seen from outside; flange folds inward onto the front top member or chase cap")
        p.Add(0.0, eb - ea, 0.0, Wf, FrontMap(ea), (1, -1), "wall")
        AddFrontFlange(p, xa, xb, ea)
        p.HookZones.append((0.0, eb - ea, Wf - M, Wf))
        for (px, py) in E.Posts:
            if PostName[(px, py)][1] == "F" and px < xb and px + M > xa:
                p.HookZones.append((max(px, ea) - ea, min(px + M, eb) - ea, 0.0, RingH0 - (T + HL)))
        for op in (FSYR, FSTO):
            for xe in op["X"]:
                if abs(xe - xa) < 1e-6 or abs(xe - xb) < 1e-6:
                    p.Zips.append((xe - ea, 0.0, xe - ea, Wf))
        out.append(p)
    # --- rear wall: u = xR - X (seen from outside), flange folds outward onto the rear chase cap
    rear = Panel("WB", "Rear wall", "seen from outside; flange folds outward onto the rear chase cap")
    rear.Add(0.0, Lx, 0.0, Wf, lambda u, v: (xR - u, yB, T + HL + v), (1, 1), "wall")
    rear.Add(0.0, Lx, -Fw, 0.0, lambda u, v: (xR - u, yB - v, T + HL), (2, 1), "flange")
    rear.Folds.append((0.0, 0.0, Lx, 0.0))
    rear.HookZones += [(0.0, Lx, -HookW, 0.0), (0.0, Lx, Wf - M, Wf), (HL, HL + M, 0.0, RingH0 - (T + HL)),
                       (Lx - HL - M, Lx - HL, 0.0, RingH0 - (T + HL))]
    out.append(rear)
    # --- side walls: the main wall in the side plane, wraps round the posts onto their front and back faces, a bridge
    # over the skin's top edge and a skirt inside the skin between the posts (SideSealBand)
    Ls = yB - yF
    u0s, u1s = HL + M, HL + (Y1 - Y0) - M       # between the posts
    for side in ("L", "R"):
        p = Panel("W" + side, "%s side wall" % ("Left" if side == "L" else "Right"),
                  "seen from outside; wraps %.0f round each post under the front and rear walls; skirt laps inside "
                  "the side skin" % Cw)
        if side == "L":                         # u = yB - Y: the front at the right
            p.Add(0.0, Ls, 0.0, W, lambda u, v: (xL, yB - u, T + v), (0, -1), "wall")
            p.Add(-Cw, 0.0, 0.0, W, lambda u, v: (xL - u, yB, T + v), (1, 1), "wrap")
            p.Add(Ls, Ls + Cw, 0.0, W, lambda u, v: (xL + (u - Ls), yF, T + v), (1, -1), "wrap")
            p.Add(u0s, u1s, -2 * HL, 0.0, lambda u, v: (xL - v, yB - u, T), (2, 1), "bridge")
            p.Add(u0s, u1s, -2 * HL - SkirtL, -2 * HL, lambda u, v: (X0 + HL, yB - u, T + v + 2 * HL), (0, 1),
                  "skirt")
        else:                                   # u = Y - yF: the back at the right
            p.Add(0.0, Ls, 0.0, W, lambda u, v: (xR, yF + u, T + v), (0, 1), "wall")
            p.Add(-Cw, 0.0, 0.0, W, lambda u, v: (xR + u, yF, T + v), (1, -1), "wrap")
            p.Add(Ls, Ls + Cw, 0.0, W, lambda u, v: (xR - (u - Ls), yB, T + v), (1, 1), "wrap")
            p.Add(u0s, u1s, -2 * HL, 0.0, lambda u, v: (xR + v, yF + u, T), (2, 1), "bridge")
            p.Add(u0s, u1s, -2 * HL - SkirtL, -2 * HL, lambda u, v: (X1 - HL, yF + u, T + v + 2 * HL), (0, -1),
                  "skirt")
        p.Folds += [(0.0, 0.0, 0.0, W), (Ls, 0.0, Ls, W), (u0s, 0.0, u1s, 0.0), (u0s, -2 * HL, u1s, -2 * HL)]
        p.HookZones += [(-Cw, HL + M, 0.0, RingH0 - T), (Ls - HL - M, Ls + Cw, 0.0, RingH0 - T),
                        (-Cw, Ls + Cw, W - M, W), (u0s, u1s, -2 * HL - SkirtL + 5, -2 * HL - 5)]
        out.append(p)
    # --- F-SYR flap: hinged under the roof's front turn-down, zips both sides, flange at the bottom
    a0, a1 = FSYR["X"]
    p = Panel("FSYR", "F-SYR flap (X %.1f..%.1f)" % (a0, a1), "seen from outside; hinge: its top %.0f taped under the "
              "roof's front turn-down; rolls up outward and is strapped to the front ring rail" % M)
    p.Add(0.0, a1 - a0, 0.0, Wf, FrontMap(a0), (1, -1), "flap")
    AddFrontFlange(p, a0, a1, a0)
    p.Zips += [(0.0, 0.0, 0.0, Wf), (a1 - a0, 0.0, a1 - a0, Wf)]
    out.append(p)
    # --- F-STO L-flap: front part, fold over the ring's front top edge, roof part to the hinge lap behind RoofY1
    a0, a1 = FSTO["X"]
    vf = (Htop + HL) - (T + HL)                # the front part reaches the roof's plane
    lr = (FSTO["RoofY"][1] + HingeLap) - yF
    p = Panel("FSTO", "F-STO L-flap (X %.1f..%.1f)" % (a0, a1), "seen from outside; folds over the ring's front top edge; "
              "hinge: its last %.0f taped under the roof behind Y %.0f; rolls up and back onto the back ring rail"
              % (HingeLap, FSTO["RoofY"][1]))
    p.Add(0.0, a1 - a0, 0.0, vf, FrontMap(a0), (1, -1), "flap")
    p.Add(0.0, a1 - a0, vf, vf + lr, lambda u, v: (a0 + u, yF + (v - vf), Htop + HL), (2, 1), "flap")
    p.Folds.append((0.0, vf, a1 - a0, vf))
    AddFrontFlange(p, a0, a1, a0)
    ze = vf + (FSTO["RoofY"][1] - yF)
    p.Zips += [(0.0, 0.0, 0.0, ze), (a1 - a0, 0.0, a1 - a0, ze)]
    p.Folds.append((0.0, ze, a1 - a0, ze))         # the hinge line
    out.append(p)
    return out


def SeamGaps(p):
    """[(text, gap)]: every edge two rectangles of a panel share in the flat pattern, mapped onto the tent through both:
    the two images of the edge's midpoint must coincide, or the pattern would tear or stretch at that fold."""
    out = []
    rs = p.Rects
    for i, r in enumerate(rs):
        for s_ in rs[i + 1:]:
            for (A, B) in ((r, s_), (s_, r)):
                if abs(A[3] - B[2]) < 1e-9:                       # A below B
                    lo, hi = max(A[0], B[0]), min(A[1], B[1])
                    if hi - lo > 1e-6:
                        m = ((lo + hi) / 2, A[3])
                        pa, pb = A[4](*m), B[4](*m)
                        out.append(("%s %s/%s at v %.1f" % (p.Id, A[6], B[6], A[3]),
                                    math.sqrt(sum((pa[k] - pb[k]) ** 2 for k in range(3)))))
                if abs(A[1] - B[0]) < 1e-9:                       # A left of B
                    lo, hi = max(A[2], B[2]), min(A[3], B[3])
                    if hi - lo > 1e-6:
                        m = (A[1], (lo + hi) / 2)
                        pa, pb = A[4](*m), B[4](*m)
                        out.append(("%s %s/%s at u %.1f" % (p.Id, A[6], B[6], A[1]),
                                    math.sqrt(sum((pa[k] - pb[k]) ** 2 for k in range(3)))))
    return out


def Zips(panels):
    """{name: solid}: the zips as bands ZipW across and ZipT thick outside the film, centred on the opening edges."""
    out = {}
    for op in (FSYR, FSTO):
        for k, xe in enumerate(op["X"]):
            front = Box3(xe - ZipW / 2, xe + ZipW / 2, Y0 - HL - FilmT - ZipT, Y0 - HL - FilmT, T + HL, Htop + HL)
            if op["RoofY"]:
                front = front.fuse(Box3(xe - ZipW / 2, xe + ZipW / 2, Y0 - HL, op["RoofY"][1],
                                        Htop + HL + FilmT, Htop + HL + FilmT + ZipT))
            out["Zip_%s_%s" % (op["Name"], "left" if k == 0 else "right")] = front
    return out


# ------------------------------------------------------------------------------------------ the outlet
def OutletScrews():
    o = OUT
    xl = o["X"][0] - OFlange / 2
    xs = (o["X"][0] + 0.2 * (o["X"][1] - o["X"][0]), o["X"][0] + 0.8 * (o["X"][1] - o["X"][0]))
    ym = (o["Y"][0] + 0.3 * (o["Y"][1] - o["Y"][0]), o["Y"][0] + 0.7 * (o["Y"][1] - o["Y"][0]))
    return [(xl, ym[0]), (xl, ym[1]), (xs[0], o["Y"][0] - OFlange / 2), (xs[1], o["Y"][0] - OFlange / 2),
            (xs[0], o["Y"][1] + OFlange / 2), (xs[1], o["Y"][1] + OFlange / 2)]


def Outlet():
    """(frame, clamp ring, free area mm2): the grille frame under the film, its top level with the hook layer on the
    ring, bolted by two tabs to the cross bar's -X face; the U-shaped clamp ring over the film."""
    o = OUT
    ox0, ox1 = o["X"]
    oy0, oy1 = o["Y"]
    top = Htop + HL
    plate = Box3(ox0 - OFlange, ox1, oy0 - OFlange, oy1 + OFlange, top - OPlateT, top)
    plate = plate.cut(Box3(ox0, ox1 + 1, oy0, oy1, top - OPlateT - 1, top + 1))
    bars = []
    for k in (1, 2):
        xc = ox0 + k * (ox1 - ox0) / 3.0
        bars.append(Box3(xc - OBarW / 2, xc + OBarW / 2, oy0, oy1, top - OBarD, top))
    for k in (1, 2, 3):
        yc = oy0 + k * (oy1 - oy0) / 4.0
        bars.append(Box3(ox0, ox1, yc - OBarW / 2, yc + OBarW / 2, top - OBarD, top))
    # a rail along the opening's right edge, against the cross bar, ties the bars' ends to the two tabs
    bars.append(Box3(ox1 - OPlateT, ox1, oy0, oy1, top - OBarD, top))
    frame = plate.fuse(bars)
    tabs = []
    for (ya, yb) in ((oy0 - OFlange, oy0), (oy1, oy1 + OFlange)):
        t = Box3(ox1 - OPlateT, ox1, ya, yb, RingH0 + 2.0, top - OPlateT)
        t = t.cut(Part.makeCylinder(2.75, 2 * OPlateT + 2, V(ox1 - OPlateT - 1, (ya + yb) / 2, RingH0 + M / 2),
                                    V(1, 0, 0)))
        tabs.append(t)
    frame = frame.fuse(tabs)
    for (x, y) in OutletScrews():
        boss = Part.makeCylinder(OBossD / 2, OBossH, V(x, y, top - OPlateT - OBossH))
        frame = frame.fuse(boss)
        frame = frame.cut(Part.makeCylinder(1.7, OBossH + OPlateT + 2, V(x, y, top - OPlateT - OBossH - 1)))
        rc = ONutAF / math.sqrt(3.0)
        nut = Part.makePolygon([V(x + rc * math.cos(math.radians(60 * i + 30)), y + rc * math.sin(math.radians(
            60 * i + 30)), top - OPlateT - OBossH - 1) for i in range(7)])
        frame = frame.cut(Part.Face(nut).extrude(V(0, 0, ONutT + 1)))
    frame = frame.removeSplitter()
    rz = top + FilmT
    ring = Box3(ox0 - OFlange, ox1, oy0 - OFlange, oy1 + OFlange, rz, rz + OPlateT)
    ring = ring.cut(Box3(ox0, ox1 + 1, oy0, oy1, rz - 1, rz + OPlateT + 1))
    for (x, y) in OutletScrews():
        ring = ring.cut(Part.makeCylinder(1.7, OPlateT + 2, V(x, y, rz - 1)))
    # free area: the opening less what the frame covers in it, read off the solid (a 0.5 mm slice under its top)
    free = (ox1 - ox0) * (oy1 - oy0) - frame.common(Box3(ox0, ox1, oy0, oy1, top - 0.5, top)).Volume / 0.5
    return frame, ring.removeSplitter(), free


def Rolls():
    """{name: solid}: the flaps rolled up (the open state): F-SYR onto the front ring rail, F-STO back onto the back
    ring rail behind its hinge line."""
    out = {}
    for op in (FSYR, FSTO):
        length = (W + HL) + ((op["RoofY"][1] - (Y0 - HL)) if op["RoofY"] else 0.0)
        d = math.sqrt(4.0 * length * RollTeff / math.pi)
        if op["RoofY"]:
            c = V(op["X"][0], op["RoofY"][1] + d / 2, Htop + HL + FilmT + d / 2)
        else:                              # hinged under the turn-down: hangs on the ring's front face, strapped there
            c = V(op["X"][0], Y0 - HL - 2 * FilmT - d / 2, Htop - d / 2)
        out["Roll_%s" % op["Name"]] = Part.makeCylinder(d / 2, op["X"][1] - op["X"][0], c, V(1, 0, 0))
    return out


# ------------------------------------------------------------------------------------------ output helpers
def WriteDxf(panels, path, sheetW):
    """All film panels at 1:1 in mm, nested on the film sheet (u along the sheet's length, v across its width), as an
    ASCII R12 DXF: CUT (outlines, holes), FOLD, ZIP, HOOK (loop tape on the film) and TEXT layers. Returns the
    placements and the length used."""
    items = []
    for p in panels:
        f = p.Flat()
        bb = f.BoundBox
        rot = bb.YLength > sheetW - 20 and bb.XLength <= sheetW - 20
        items.append((p, f, bb, rot))
    # column packing: columns follow one another along the sheet's length; in a column the panels stack across its
    # width. Each panel takes the orientation that fits the column and adds the least length; largest panels first.
    gap = 10.0                                    # knife cuts: 10 between panels and to the sheet's edges
    place, cols = [], []
    for p, f, bb, rot0 in sorted(items, key=lambda t: -t[1].Area):
        best = None
        for rot in (False, True):
            w, h = (bb.YLength, bb.XLength) if rot else (bb.XLength, bb.YLength)     # w along the length, h across
            if h + 2 * gap > sheetW:
                continue
            for k, c in enumerate(cols):
                if c["y"] + h + gap <= sheetW:
                    cost = max(0.0, w - c["w"])
                    if best is None or cost < best[0]:
                        best = (cost, k, rot, w, h)
            if best is None or best[0] > w:
                cand = (w + gap, len(cols), rot, w, h)
                if best is None or cand[0] < best[0]:
                    best = cand
        if best is None:
            raise ValueError("panel %s fits no orientation across the sheet" % p.Name)
        _, k, rot, w, h = best
        if k == len(cols):
            x0 = (cols[-1]["x"] + cols[-1]["w"] + gap) if cols else gap
            cols.append(dict(x=x0, y=gap, w=w))
        c = cols[k]
        if w > c["w"]:
            dw = w - c["w"]
            for c2 in cols[k + 1:]:
                c2["x"] += dw
            for i, pl in enumerate(place):
                if pl[6] > k:
                    place[i] = pl[:4] + (pl[4] + dw,) + pl[5:]
            c["w"] = w
        place.append((p, f, bb, rot, c["x"], c["y"], k))
        c["y"] += h + gap
    for i, pl in enumerate(place):
        place[i] = pl[:4] + (cols[pl[6]]["x"],) + pl[5:6]
    used = cols[-1]["x"] + cols[-1]["w"] + gap
    ents = []

    def Poly(pts, layer, closed=True):
        e = ["0", "POLYLINE", "8", layer, "66", "1", "10", "0.0", "20", "0.0", "30", "0.0", "70", "1" if closed else "0"]
        for (a, b) in pts:
            e += ["0", "VERTEX", "8", layer, "10", "%.3f" % a, "20", "%.3f" % b, "30", "0.0"]
        e += ["0", "SEQEND", "8", layer]
        return e

    def Line(a, b, layer):
        return ["0", "LINE", "8", layer, "10", "%.3f" % a[0], "20", "%.3f" % a[1], "30", "0.0",
                "11", "%.3f" % b[0], "21", "%.3f" % b[1], "31", "0.0"]

    def Text(a, h, s, layer="TEXT"):
        return ["0", "TEXT", "8", layer, "10", "%.3f" % a[0], "20", "%.3f" % a[1], "30", "0.0", "40", "%.1f" % h,
                "1", s]

    for p, f, bb, rot, px, py in place:
        def Tr(u, v, bb=bb, rot=rot, px=px, py=py):
            uu, vv = u - bb.XMin, v - bb.YMin
            return (px + (bb.YLength - vv), py + uu) if rot else (px + uu, py + vv)   # rotation by +90 deg

        for w in f.Wires:
            if len(w.Edges) == 1 and w.Edges[0].Curve.TypeId == "Part::GeomCircle":
                c = w.Edges[0].Curve
                q = Tr(c.Center.x, c.Center.y)
                ents += ["0", "CIRCLE", "8", "CUT", "10", "%.3f" % q[0], "20", "%.3f" % q[1], "30", "0.0",
                         "40", "%.3f" % c.Radius]
                continue
            ents += Poly([Tr(v.Point.x, v.Point.y) for v in w.OrderedVertexes], "CUT")
        for (u0, v0, u1, v1) in p.Folds:
            ents += Line(Tr(u0, v0), Tr(u1, v1), "FOLD")
        for (u0, v0, u1, v1) in p.Zips:
            ents += Line(Tr(u0, v0), Tr(u1, v1), "ZIP")
        for (u0, u1, v0, v1) in p.HookZones:
            ents += Poly([Tr(u0, v0), Tr(u1, v0), Tr(u1, v1), Tr(u0, v1)], "HOOK")
        c = Tr(bb.XMin + 40, bb.YMin + 40)
        ents += Text(c, 25.0, "17-43 %s: %s" % (p.Id, p.Name))
    layers = (("SHEET", 8), ("CUT", 7), ("FOLD", 5), ("ZIP", 1), ("HOOK", 3), ("TEXT", 7))
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009",
           "9", "$EXTMIN", "10", "0.0", "20", "0.0", "30", "0.0",
           "9", "$EXTMAX", "10", "%.3f" % used, "20", "%.3f" % sheetW, "30", "0.0",
           "0", "ENDSEC", "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", str(len(layers))]
    for name, col in layers:
        out += ["0", "LAYER", "2", name, "70", "0", "62", str(col), "6", "CONTINUOUS"]
    out += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    out += Poly([(0, 0), (used, 0), (used, sheetW), (0, sheetW)], "SHEET")
    out += ents + ["0", "ENDSEC", "0", "EOF"]
    open(path, "w", encoding="ascii", newline="\n").write("\n".join(out) + "\n")
    jac = []
    for p, f, bb, rot, px, py in place:
        a0 = (px + (bb.YLength - 0.0), py + 0.0) if rot else (px, py)
        a1 = (px + (bb.YLength - 0.0), py + 1.0) if rot else (px + 1.0, py)
        a2 = (px + (bb.YLength - 1.0), py + 0.0) if rot else (px, py + 1.0)
        jac.append((p.Id, (a1[0] - a0[0]) * (a2[1] - a0[1]) - (a1[1] - a0[1]) * (a2[0] - a0[0])))
    return place, used, jac


def ReadDxfCut(path):
    """Read back the CUT layer: [(points)] of closed polylines and [(x, y, r)] of circles."""
    t = open(path, encoding="ascii").read().split("\n")
    pairs = [(t[i].strip(), t[i + 1].strip()) for i in range(0, len(t) - 1, 2)]
    polys, circs, cur, ent, layer = [], [], None, None, None
    k = 0
    while k < len(pairs):
        c, v = pairs[k]
        if c == "0":
            if v == "POLYLINE":
                ent, cur = "P", []
                layer = None
            elif v == "VERTEX":
                ent = "V"
            elif v == "SEQEND":
                if cur is not None and layer == "CUT":
                    polys.append(cur)
                cur, ent = None, None
            elif v == "CIRCLE":
                ent, circ = "C", {}
            else:
                ent = None
            k += 1
            continue
        if ent == "P" and c == "8":
            layer = v
        if ent == "V" and c == "10":
            cur.append([float(v), None])
        if ent == "V" and c == "20":
            cur[-1][1] = float(v)
        if ent == "C":
            if c == "8":
                circ["layer"] = v
            if c in ("10", "20", "40"):
                circ[c] = float(v)
                if c == "40" and circ.get("layer") == "CUT":
                    circs.append((circ["10"], circ["20"], circ["40"]))
        k += 1
    return polys, circs


def PolyArea(pts):
    return abs(sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1] for i in range(len(pts)))) / 2.0


# ------------------------------------------------------------------------------------------ the patterns PDF
Tol = dict(blue="#4477AA", cyan="#66CCEE", green="#228833", yellow="#CCBB44", red="#EE6677", purple="#AA3377",
           grey="#BBBBBB", black="#000000")


def WritePdf(path, panels, frame, brackets, cuts, nest, hooks, zipLen, report, outletFree):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import Polygon as MPoly, Rectangle

    A3 = (16.54, 11.69)
    with PdfPages(path) as pdf:
        # page 1: the tent in front elevation, side elevation and roof plan
        fig, axs = plt.subplots(1, 3, figsize=A3, gridspec_kw=dict(width_ratios=[1.25, 0.55, 1.25]),
                                layout="constrained")
        fig.suptitle("17-30 Tent v01 (issue #344): frame, openings and outlet. Machine X, Y from the front lower "
                     "member's inner face, h above the bench. mm", fontsize=11)

        def R(ax, x0, x1, y0, y1, **kw):
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **kw))

        ax = axs[0]
        ax.set_title("Front elevation (from the front)", fontsize=9)
        for n, b in Members.items():
            if n.startswith(("front", "post_")) or n.endswith("rail2040"):
                R(ax, b[0], b[1], b[4], b[5], color=Tol["grey"], alpha=0.6, lw=0)
        for n, s in list(frame.items()) + list(brackets.items()):
            b = Bb(s)
            if b[2] < Y0 + M + 1:
                R(ax, b[0], b[1], b[4], b[5], color=Tol["blue"] if not n.startswith("Br_") else Tol["purple"], lw=0)
        for op, col in ((FSYR, Tol["yellow"]), (FSTO, Tol["cyan"])):
            R(ax, op["X"][0], op["X"][1], op["H"][0], op["H"][1], fill=False, ec=col, lw=2, hatch="//")
            ax.text(sum(op["X"]) / 2, (op["H"][0] + op["H"][1]) / 2, op["Name"], ha="center", fontsize=10)
        R(ax, E.Skin["PlanX"][0], E.Skin["PlanX"][1], H0, T, fill=False, ec=Tol["green"], lw=1, ls="--")
        ax.text(E.Skin["PlanX"][0] + 10, 30, "rigid skin (#343)", color=Tol["green"], fontsize=7)
        ax.plot([X0, X0, X1, X1], [T, Htop, Htop, T], color=Tol["red"], lw=1)
        ax.text(X0, Htop + 20, "film: h %.0f..%.1f, X %.1f..%.2f" % (T, Htop, X0, X1), color=Tol["red"], fontsize=7)
        ax.set_aspect("equal")
        ax.set_xlim(X0 - 60, X1 + 60)
        ax.set_ylim(-30, Htop + 80)
        ax = axs[1]
        ax.set_title("Left side elevation (from -X)", fontsize=9)
        for n, s in list(frame.items()) + list(brackets.items()):
            b = Bb(s)
            if b[0] < X0 + M + 1:
                R(ax, -b[3], -b[2], b[4], b[5], color=Tol["blue"] if not n.startswith("Br_") else Tol["purple"], lw=0)
        for n, b in Members.items():
            if n.startswith("left") or (n.startswith("post_") and b[0] < 0):
                R(ax, -b[3], -b[2], b[4], b[5], color=Tol["grey"], alpha=0.6, lw=0)
        z = E.YStepperZone
        R(ax, -z["Y"][1], -z["Y"][0], z["H"][0], z["H"][1], fill=False, ec=Tol["red"], ls=":", lw=1)
        ax.text(-z["Y"][1] + 5, z["H"][1] + 8, "Y stepper sweep (ASSUMED)", color=Tol["red"], fontsize=6)
        ax.set_aspect("equal")
        ax.set_xlim(-Y1 - 40, -Y0 + 40)
        ax.set_ylim(-30, Htop + 80)
        ax.set_xlabel("-Y")
        ax = axs[2]
        ax.set_title("Roof plan (from above, front at the bottom)", fontsize=9)
        for n, s in frame.items():
            b = Bb(s)
            if b[5] > RingH0 + 1:
                R(ax, b[0], b[1], b[2], b[3], color=Tol["blue"], lw=0)
        R(ax, FSTO["X"][0], FSTO["X"][1], FSTO["RoofY"][0], FSTO["RoofY"][1], fill=False, ec=Tol["cyan"], lw=2,
          hatch="//")
        ax.text(sum(FSTO["X"]) / 2, 200, "F-STO roof part", ha="center")
        R(ax, OUT["X"][0], OUT["X"][1], OUT["Y"][0], OUT["Y"][1], color=Tol["green"], alpha=0.5)
        ax.text(OUT["X"][0], OUT["Y"][1] + 30, "outlet grille", fontsize=8)
        ax.set_aspect("equal")
        ax.set_xlim(X0 - 40, X1 + 40)
        ax.set_ylim(Y0 - 40, Y1 + 40)
        fig.text(0.02, 0.03, "Paul Tol colors: blue 2020, purple brackets, grey gantry (reference), green skin and "
                 "outlet, red film and steppers. Interface %s; every number from tools/enclosure_interface.py."
                 % E.Version, fontsize=7)
        pdf.savefig(fig)
        plt.close(fig)
        # one page per film panel
        for p in panels:
            f = p.Flat()
            fig, ax = plt.subplots(figsize=A3)
            bb = f.BoundBox
            for w in f.Wires:
                if len(w.Edges) == 1 and w.Edges[0].Curve.TypeId == "Part::GeomCircle":
                    c = w.Edges[0].Curve
                    ax.add_patch(plt.Circle((c.Center.x, c.Center.y), c.Radius, fill=False, color="k"))
                    continue
                pts = [(v.Point.x, v.Point.y) for v in w.OrderedVertexes]
                ax.add_patch(MPoly(pts, closed=True, fill=False, ec="k", lw=1.2))
                for (u, v) in pts:
                    ax.plot([u], [v], "o", color="k", ms=2)
                    ax.annotate("%.1f, %.1f" % (u, v), (u, v), fontsize=5, xytext=(3, 3), textcoords="offset points")
            for (u0, u1, v0, v1) in p.HookZones:
                ax.add_patch(Rectangle((u0, v0), u1 - u0, v1 - v0, color=Tol["green"], alpha=0.25, lw=0))
            for (u0, v0, u1, v1) in p.Folds:
                ax.plot([u0, u1], [v0, v1], ls="--", color=Tol["blue"], lw=1)
            for (u0, v0, u1, v1) in p.Zips:
                ax.plot([u0, u1], [v0, v1], color=Tol["red"], lw=2.5)
            ax.set_aspect("equal")
            ax.set_xlim(bb.XMin - 40, bb.XMax + 40)
            ax.set_ylim(bb.YMin - 40, bb.YMax + 40)
            ax.set_title("17-43 %s: %s, flat pattern 1:1 in mm (%.1f x %.1f). %s" % (
                p.Id, p.Name, bb.XLength, bb.YLength, p.Note), fontsize=9)
            fig.text(0.02, 0.02, "Black: cut line, corner coordinates in mm from the pattern origin. Blue dashed: fold. "
                     "Red: zip line (the zip's centre). Green: loop tape on the film (inside face). Cut with a knife on "
                     "a straight edge; never on the laser (PVC gives off HCl). Laps are taped with clear tape.",
                     fontsize=7)
            pdf.savefig(fig)
            plt.close(fig)
        # last page: cut list, bought parts, assembly
        fig = plt.figure(figsize=A3)
        lines = ["17-30 Tent v01: cut list, bought parts and assembly", ""]
        lines.append("2020, 6 mm slot (the gantry's profile), square cuts, no end machining:")
        for pid, name, length, n in cuts:
            lines.append("  %s  %-28s %8.1f mm  x %d" % (pid, name, length, n))
        lines.append("  stock: %s" % nest)
        lines.append("")
        lines.append("17-36 cast 2020 corner brackets with M5 screws and roll-in T-nuts: %d (%d at the ring corners, "
                     "%d at the ties, %d at the cross bar)" % (
                         len(brackets), sum(1 for n in brackets if "_top_" in n), sum(1 for n in brackets if "_tie" in n),
                         sum(1 for n in brackets if "crossbar" in n)))
        lines.append("17-41 outlet grille frame, 17-42 clamp ring: PETG, 0.4 mm nozzle, print as exported; 6 x M3 x 12 "
                     "with hex nuts, 2 x M5 x 10 with roll-in T-nuts into the cross bar's -X slot")
        lines.append("    grille free area %.1f cm2 (the interface's opening %.1f cm2)" % (
            outletFree / 100.0, (OUT["X"][1] - OUT["X"][0]) * (OUT["Y"][1] - OUT["Y"][0]) / 100.0))
        lines.append("17-43 film panels: %s" % ", ".join("%s %s" % (p.Id, p.Name) for p in panels))
        lines.append("Hook-and-loop: %s" % hooks)
        lines.append("Two-way zips: %s" % zipLen)
        lines.append("")
        lines.append("Assembly:")
        for s in AssemblySteps():
            lines.append("  " + s)
        import textwrap
        wrapped = []
        for ln in lines:
            ind = len(ln) - len(ln.lstrip())
            wrapped += textwrap.wrap(ln, 150, subsequent_indent=" " * (ind + 4)) or [""]
        fig.text(0.03, 0.97, "\n".join(wrapped), va="top", family="monospace", fontsize=7.5)
        pdf.savefig(fig)
        plt.close(fig)


def AssemblySteps():
    return [
        "1. Fit two roll-in T-nuts per bracket. Stand each post on the bench in the side plane at its corner and fix its",
        "   two ties: the low one on the bench, the upper one under the Y steppers' band, each on a bracket to the post",
        "   and one to the gantry's corner post (brackets on top of the low tie, under the upper one).",
        "2. Lay the ring on the posts: the front and back rails across the post tops, the side rails between them; the",
        "   cross bar right of the outlet. Square the ring (equal diagonals) before tightening the brackets.",
        "3. Bolt the grille frame's two tabs to the cross bar's -X slot.",
        "4. Stick the hook strips: front top member and front chase caps, the rear chase cap, the side skins' inner",
        "   faces under h 420, the posts' film faces, the ring's outer faces and top, the cross bar's top, the 2040 ends.",
        "5. Cut the panels from the patterns (knife, never the laser). Stick loop tape on the green zones.",
        "6. Hang the side walls, wrap them round the posts, then the rear and front walls over the wraps; tape the",
        "   corner laps. Lay the roof, turn its edges down over the walls' tops on the ring and tape them.",
        "7. Tape the zips' fixed halves to the opening edges, then the flaps' halves; tape the F-SYR hinge under the",
        "   roof's front turn-down and the F-STO hinge under the roof behind its hinge line.",
        "8. Put the film's hole over the grille frame, the clamp ring on top, and the six M3 screws through.",
        "9. Press every flange, skirt and flap bottom onto its hook strip. Ground the film's conductive side as its datasheet says.",
        "Opening: unzip both sides, peel the bottom flange, roll the flap up: F-SYR onto the front ring rail, F-STO up",
        "and back onto the back ring rail; strap the roll. Open either only with no wet film out (ADR-0032).",
    ]


# ------------------------------------------------------------------------------------------ checks
def Main():
    rep = Report()
    Hd = I["LoadGenerator"]("build_head_interface.py")
    S = Hd["Sto"]
    parts, c = S["Build"](S["MaskP"])
    bare = max(parts[n].BoundBox.ZMax for n in ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1",
                                                 "EarMagnet2", "EarMagnet3") if n in parts)
    d = S["Layout"](c, bare)

    class _Q:
        def __call__(self, *a):
            pass

        def Warning(self, *a):
            pass

    bDeep = min(Hd["G"]["BMax"], Hd["BLimits"](_Q(), Hd["G"]["ChuckTop"]))
    swept = I["HeadSwept"](Hd)
    obs = I["HeadObstacles"](Hd, d, bDeep)
    sto = I["StorageKeepIns"]()
    lid = I["LidSwing"](Hd)
    hand = I["HandPath"]()
    boxes = I["BoxAndSlide"]()
    steppers = I["YStepperSolids"]()
    iface = I["Tent"]()

    frame, brackets, cuts = Frame()
    hooks = Hooks()
    panels = Panels()
    film = {"Film_%s" % p.Id: p.Solid() for p in panels}
    zips = Zips(panels)
    oFrame, oRing, oFree = Outlet()
    rolls = Rolls()
    rigid = dict(frame)
    rigid.update(brackets)
    rigid["Outlet_frame"] = oFrame
    rigid["Outlet_clamp_ring"] = oRing

    rep("Enclosure tent (issue 344) v01 from the enclosure interface %s: checks" % E.Version)
    rep("Frame: X = machine X, Y from the front lower member's inner face toward the back, h above the bench (no feet)")
    rep("A failed check reads OWED when it rests on an ASSUMED, PHOTO or PROVISIONAL value (the interface's or this "
        "part's), FAIL otherwise; only a FAIL exits non-zero")
    rep("")
    rep("Part-design values (this generator; the interface values are in 17-00_Enclosure_interface_v01_checks.txt)")
    for n, (v, t, s) in Local.items():
        vs = ("%.3f" % v) if isinstance(v, float) else str(v)
        rep("  %-14s %-22s %-11s %s" % (n, vs, t, s))
    rep("")
    rep("Interface values used: posts %s; side plane X %.1f / %.4f; film plan Y %.2f..%.4f; ring h %.1f..%.1f; "
        "F-SYR X %.1f..%.1f; F-STO X %.1f..%.1f, roof to Y %.0f; outlet X %.0f..%.0f, Y %.0f..%.0f; TentWallClear "
        "%.0f, TentTopClear %.0f, TallGuidedClear %.0f, HeadSkinClear %.0f" % (
            ", ".join("%s (%.1f, %.2f)" % (PostName[p], p[0], p[1]) for p in E.Posts), X0, X1, Y0, Y1, RingH0, Htop,
            FSYR["X"][0], FSYR["X"][1], FSTO["X"][0], FSTO["X"][1], FSTO["RoofY"][1], OUT["X"][0], OUT["X"][1],
            OUT["Y"][0], OUT["Y"][1], E.TentWallClear, E.TentTopClear, E.TallGuidedClear, E.HeadSkinClear))

    # --- the frame against the interface
    rep("")
    rep("Frame against the interface")
    ok = all(abs(Bb(frame["Post_" + PostName[p]])[0] - p[0]) < 1e-6 and abs(Bb(frame["Post_" + PostName[p]])[2] - p[1])
             < 1e-6 for p in E.Posts)
    rep.Check(ok and all(abs(Bb(frame["Post_" + PostName[p]])[4] - H0) < 1e-6 and
                         abs(Bb(frame["Post_" + PostName[p]])[5] - RingH0) < 1e-6 for p in E.Posts),
              "the four outboard 2020 posts stand at the interface's Posts, from the bench (h %.1f) to the ring (h %.1f): "
              "%.1f long" % (H0, RingH0, RingH0 - H0))
    rb = Bb(frame["Ring_front"].fuse(frame["Ring_back"]).fuse(frame["Ring_left"]).fuse(frame["Ring_right"]))
    rep.Check(abs(rb[0] - X0) < 1e-6 and abs(rb[1] - X1) < 1e-6 and abs(rb[2] - Y0) < 1e-6 and abs(rb[3] - Y1) < 1e-6
              and abs(rb[4] - RingH0) < 1e-6 and abs(rb[5] - Htop) < 1e-6,
              "the roof ring fills the film plan X %.1f..%.2f, Y %.2f..%.2f at h %.1f..%.1f (TentRingH)"
              % (X0, X1, Y0, Y1, RingH0, Htop))
    pts = [Bb(frame["Post_" + PostName[p]]) for p in E.Posts]
    rep.Check(all(b[0] >= X0 - 1e-6 and b[1] <= X1 + 1e-6 and b[2] >= Y0 - 1e-6 and b[3] <= Y1 + 1e-6 for b in pts),
              "every post lies inside the film plan, so the film hangs outside the posts")
    near, ndeps = [], []
    for n, s in rigid.items():
        if n.startswith(("Tie_", "Br_")):
            for gn, gb in Members.items():
                v = Meets(s, Box3(*gb))
                if v:
                    near.append("%s in %s (%.0f mm3)" % (n, gn, v))
                    ndeps += MemberDeps(gn)
    rep.Check(not near, "the ties and brackets meet no gantry member: each tie butts the corner post's outer face (%s)"
              % (", ".join(near) or "none"), ndeps)
    rep.Info("ties: each post to the gantry's corner post on its side, in the front or back member plane, h %.0f..%.0f "
             "(on the bench) and h %.0f..%.0f (top %.0f under the Y steppers' band from h %.0f, YStepperZone); %d "
             "struts of %.1f" % (TieLow + TieUp + (E.HeadSkinClear, E.YStepperZone["H"][0], 8,
                                                     Bb(frame["Tie_LF_low"])[1] - Bb(frame["Tie_LF_low"])[0])))
    rep.Info("the front ties stand behind the front skin's FL and FR panels over the side chases (Y %.0f..%.0f), so "
             "the skin builder (#343) may screw those panels to them at h %.0f..%.0f and %.0f..%.0f"
             % (Y0, Y0 + M, TieLow[0], TieLow[1], TieUp[0], TieUp[1]))
    caps = [n for n in ("ChaseCap_FrontLeft", "ChaseCap_FrontRight") if any(
        Meets(iface[n], frame["Post_" + PostName[p]]) for p in E.Posts)]
    rep.Check(not caps, "the interface's front chase caps are notched round the outboard posts (%s overlap)"
              % (" and ".join(caps) or "none"))
    gapFront = FSTO["X"][0] - FSYR["X"][1]
    rep.Check(gapFront >= ZipW - 1e-6, "the fixed front wall between F-SYR (to X %.1f) and F-STO (from X %.1f) is %.1f "
              "wide, room for both zips' fixed tapes (%.0f together)" % (FSYR["X"][1], FSTO["X"][0], gapFront, ZipW),
              ["StripLeftX", "ZipW"])
    bar = frame["Ring_crossbar"]
    rep.Check(Bar[1] <= FSTO["X"][0] + 1e-6 and Bar[0] >= OUT["X"][1] - 1e-6,
              "the roof cross bar (X %.1f..%.1f) lies between the outlet (to X %.0f) and F-STO (from X %.1f): it backs "
              "the roof film under F-STO's left zip and carries the grille frame" % (Bar[0], Bar[1], OUT["X"][1],
                                                                                    FSTO["X"][0]), ["StripLeftX"])

    # --- the film cover against the interface
    rep("")
    rep("Film cover: flat patterns and their place")
    for p in panels:
        f = p.Flat()
        a2 = f.Area
        a3 = film["Film_%s" % p.Id].Volume / FilmT
        rep.Check(abs(a2 - a3) <= 1e-3 * a2 + 5.0, "panel %s (%s): flat pattern %.4f m2 equals the cover's %.4f m2 in "
                  "place, so the pattern folds onto the tent" % (p.Id, p.Name, a2 * 1e-6, a3 * 1e-6))
    gaps = [g for p in panels for g in SeamGaps(p)]
    bad = ["%s %.3f" % (t, g) for t, g in gaps if g > 1e-6]
    rep.Check(gaps and not bad, "every one of the %d edges two pattern pieces share maps to one line on the tent (the "
              "pattern neither tears nor stretches at a fold; %s)" % (len(gaps), ", ".join(bad) or "all 0.000"))
    laps = []
    roofTd = film["Film_ROOF"].BoundBox
    laps.append(("roof turn-down over the walls' tops on the ring", Htop - RingH0))
    laps.append(("side walls' wraps under the front and rear walls", Cw))
    laps.append(("flaps' hinges", min(M, HingeLap)))
    rep.Check(all(v >= M - 1e-6 for _, v in laps), "taped laps at least %.0f: %s" % (
        M, "; ".join("%s %.0f" % (n, v) for n, v in laps)))
    tot = sum(p.Flat().Area for p in panels) * 1e-6
    x, y = X1 - X0, Y1 - Y0
    nominal = 2 * (x + y) * W / 1e6 + x * y / 1e6
    rep.Info("film: %.2f m2 in the patterns with flanges, skirts, wraps, turn-downs and hinge laps, against %.2f m2 "
             "for the four walls and the roof (the interface's count before hems)" % (tot, nominal))
    # the openings: no fixed film inside them, the flaps cover them exactly
    fixed = [s for n, s in film.items() if n not in ("Film_FSYR", "Film_FSTO")]
    fixedAll = fixed[0].fuse(fixed[1:])
    for op, pid in ((FSYR, "FSYR"), (FSTO, "FSTO")):
        # up to the ring's underside: above it the ring rail stands in the opening, and the roof's front turn-down
        # covers the F-SYR flap's hinge there
        hole = Box3(op["X"][0] + 1, op["X"][1] - 1, Y0 - HL - 5, Y0 - HL + 5, op["H"][0] + HL + 1, RingH0 - 1)
        if op["RoofY"]:
            hole = hole.fuse(Box3(op["X"][0] + 1, op["X"][1] - 1, op["RoofY"][0], op["RoofY"][1] - 1, Htop, Htop + 10))
        v = Meets(fixedAll, hole)
        fb = Bb(film["Film_" + pid])
        rep.Check(not v and abs(fb[0] - op["X"][0]) < 1e-6 and abs(fb[1] - op["X"][1]) < 1e-6,
                  "%s: no fixed film inside the opening (front X %.1f..%.1f, h %.0f to the ring's underside %.1f%s), "
                  "and its flap spans it exactly (X %.1f..%.1f)" % (op["Name"], op["X"][0], op["X"][1], op["H"][0],
                                                                   RingH0,
                                             (", roof to Y %.0f" % op["RoofY"][1]) if op["RoofY"] else "", fb[0], fb[1]))
    ob = (OUT["X"][0] + 0.5, OUT["X"][1] - 0.5, OUT["Y"][0] + 0.5, OUT["Y"][1] - 0.5, Htop - 50, Htop + 200)
    over = [n for n, s in list(film.items()) + list(rigid.items()) + list(zips.items()) + list(hooks.items()) +
            list(rolls.items()) if Meets(s, Box3(*ob)) and Bb(s)[5] > Htop + HL + 1e-6 and not n == "Outlet_frame"]
    rep.Check(not over, "nothing of the tent stands on the roof over the outlet (X %.0f..%.0f, Y %.0f..%.0f), flaps "
              "rolled or not; only the grille frame's bars lie in it, their tops level with the roof (%s)"
              % (OUT["X"][0], OUT["X"][1], OUT["Y"][0], OUT["Y"][1], ", ".join(over) or "none"))
    rep.Check(Meets(film["Film_ROOF"], Box3(*ob)) == 0.0, "the roof film is open over the whole outlet")
    # zips against the outlet and the cross bar
    zl = Bb(zips["Zip_F-STO_left"])
    rep.Check(zl[0] >= Bb(oRing)[1] - 1e-6 and zl[0] >= Bar[0] - 1e-6,
              "F-STO's left zip (X %.1f..%.1f, %.0f across) clears the outlet's clamp ring (to X %.1f) and lies over "
              "the cross bar (X %.1f..%.1f), which backs it" % (zl[0], zl[1], ZipW, Bb(oRing)[1], Bar[0], Bar[1]),
              ["ZipW", "StripLeftX"])
    rep.Info("zips: F-SYR %d x %.0f, F-STO %d x %.0f (front %.0f, round the ring's front edge, roof %.0f), two-way; "
             "the interface budgets the zips' leaks as %.0f cm2 at h %.0f (Leaks)" % (
                 2, W, 2, W + HL + FSTO["RoofY"][1] - (Y0 - HL), W + HL, FSTO["RoofY"][1] - (Y0 - HL),
                 E.Leaks["Zips"][0], E.Leaks["Zips"][1]))

    # --- seal
    rep("")
    rep("Bottom seal and holding strips")
    seal = {n: s for n, s in hooks.items() if n.startswith("Hook_seal")}
    front = sum(Bb(s)[1] - Bb(s)[0] for n, s in seal.items() if "front" in n)
    notch = sum(b - a for a, b, _ in FrontNotches())
    rep.Check(abs(front + notch - (X1 - X0)) < 1e-3,
              "front seal: the flange's hook strips (%.1f) and the notches at the posts and the 2040 feet (%.1f) cover "
              "the front's %.2f" % (front, notch, X1 - X0))
    rep.Info("at each notch the film lies on the post's or the 2040's front face on its own hook strip (2040 ends: "
             "patches %.0f x %.0f); the film's bottom edge meets the skin's top edge there" % (M, E.SideRailH))
    side = Bb(seal["Hook_seal_skinL"])
    rep.Check(abs((side[3] - side[2]) - (Y1 - Y0 - 2 * M)) < 1e-6,
              "side seal: the skirt's hook strip on each side skin's inner face spans between the posts (Y %.1f..%.1f), "
              "h %.0f..%.0f; at the posts the film hooks to the post faces" % (side[2], side[3], side[4], side[5]))
    hl = {"seal": 0.0, "holding": 0.0, "seal16": 0.0}
    for n, s in hooks.items():
        k = "seal" if n.startswith("Hook_seal") else "holding"
        if n.startswith("Hook_seal_front_"):
            k = "seal16"                  # the front member and front caps: the narrow strip (FrontSealY1)
        b = Bb(s)
        ln = (2 * (X1 - X0 + Y1 - Y0) - 4 * M) if n == "Hook_ring_top" else max(b[1] - b[0], b[3] - b[2], b[5] - b[4])
        hl[k] += ln
    nw = FrontSealY1 - Y0
    rep.Info("hook-and-loop: %.0f mm wide (5/8 in) %.2f m on the front seal (front top member and front chase caps); "
             "%.0f mm wide %.2f m on the rest of the bottom seal (rear chase cap, side skins, 2040 ends; the whole seal "
             "%.2f m, the interface: about 3.4 m) and %.2f m holding the cover on the posts, the ring and the cross bar"
             % (nw, hl["seal16"] / 1000, HookW, hl["seal"] / 1000, (hl["seal16"] + hl["seal"]) / 1000,
                hl["holding"] / 1000))
    rep.Info("the cover is one sealed bag of panels joined by taped lap seams (the side walls' corner wraps under the "
             "front and rear walls, the roof's turn-downs over the walls' tops, both hinges), so its only air paths are "
             "its bottom seal, the zips and the outlet: the interface's leak budget (Leaks: TentSeal %.1f cm2 at h %.0f, "
             "Zips %.0f cm2) stays complete" % (E.Leaks["TentSeal"][0], E.Leaks["TentSeal"][1], E.Leaks["Zips"][0]))

    # --- clearances to the keep-ins
    rep("")
    rep("Tent parts against the keep-ins (free film %.0f from moving parts; rigid parts, hook strips and the film held "
        "on them %.0f; no overlap with fixed and guided parts)" % (E.TentWallClear, E.HeadSkinClear))
    keep = {"Head_" + n: s for n, (s, _) in swept.items()}
    keep.update({"Head_" + n: s for n, (s, _, _) in obs.items()})
    keep.update({n: s for n, (s, _) in sto.items()})
    keep["SpinLid_C2_and_basin"] = lid[0]
    keep["SpinLid_asbuilt"] = lid[2]["AsBuilt"]
    keep.update({"YStepper_" + n: s for n, (s, _) in steppers.items()})
    keep["ControlBox"] = boxes[0][0]
    keep["ControlBox_liftout"] = boxes[1][0]
    keep["Storage_HandPath_P-ULM"] = hand[0]
    fixedKeep = {"Gantry_tall_zone": Box3(E.Frame["InnerX"][0], E.Frame["InnerX"][1], 0.0, E.Frame["InnerY"][1],
                                          E.TopMemberTop, E.GantryTallTop)}
    fixedKeep.update({"Gantry_" + n: Box3(*b) for n, b in Members.items()})

    def Deps(kn):
        if kn.startswith(("Storage_", "Payload_", "ControlBox")):
            return list(I["StripPlace"]) + (["RightInnerX"] if kn == "ControlBox_liftout" else [])
        if kn.startswith("YStepper_"):
            return ["YStepperZone"]
        if kn == "SpinLid_C2_and_basin":
            return list(I["LidC2Deps"]) + list(I["LidBowlDeps"])
        if kn == "SpinLid_asbuilt":
            return list(I["LidDeps"])
        if kn.startswith("Head_") and kn[5:] in obs:
            return I["ObsDeps"](kn[5:])
        return list(I["FramePlace"]) + (["Head.MastTop"] if kn == "Head_mast" else [])

    moving = lambda kn: kn.startswith(("Head_", "SpinLid", "YStepper_"))
    # free film (walls, roof, flaps) keeps TentWallClear; film held flat on a hook strip (flanges, skirts, the bridges
    # over the skin, the wraps on the posts, the turn-downs on the ring) cannot move and keeps HeadSkinClear like the
    # strip under it
    Free = ("wall", "roof", "flap")
    soft = {}
    for p in panels:
        sf = p.Solid(Free)
        if sf is not None:
            soft["Film_%s_free" % p.Id] = sf
    soft.update(zips)
    hard = dict(rigid)
    hard.update(hooks)
    for p in panels:
        sh = p.Solid(("skirt", "bridge", "wrap", "turn-down"))
        if sh is not None:
            hard["Film_%s_held" % p.Id] = sh
        sf = p.Solid(("flange",))
        if sf is not None:
            hard["Film_%s_flange" % p.Id] = sf      # the front flanges' inner edge is FrontSealY1, not HL-dependent

    def HlDep(n):
        """Does this part's place depend on HookLoopT? The hook strips, the film planes on them, the zips and the
        grille frame (its top level with the hook layer) do; the 2020 parts, the brackets and the flanges do not."""
        return n.startswith(("Hook_", "Zip_", "Outlet_")) or n.endswith(("_free", "_held"))
    for kn, ks in keep.items():
        if moving(kn):
            fd = sorted((Dist(s, ks, E.TentWallClear), n) for n, s in soft.items())
            hd = sorted((Dist(s, ks, E.HeadSkinClear), n) for n, s in hard.items())
            deps = Deps(kn)
            if (fd[0][0] < E.TentWallClear and HlDep(fd[0][1])) or (hd[0][0] < E.HeadSkinClear and HlDep(hd[0][1])):
                deps = deps + ["HookLoopT"]
            rep.Check(fd[0][0] >= E.TentWallClear - 1e-6 and hd[0][0] >= E.HeadSkinClear - 1e-6,
                      "%s: free film and zips %.1f away (%s; >= %.0f), rigid parts, strips and held film %.1f (%s; >= %.0f)"
                      % (kn, fd[0][0], fd[0][1], E.TentWallClear, hd[0][0], hd[0][1], E.HeadSkinClear), deps)
        else:
            hits = ["%s (%.0f mm3)" % (n, Meets(s, ks)) for n, s in list(soft.items()) + list(hard.items())
                    if Meets(s, ks)]
            rep.Check(not hits, "%s meets no tent part (%s)" % (kn, ", ".join(hits) or "none"), Deps(kn))
    for kn, ks in fixedKeep.items():
        hits = ["%s (%.0f mm3)" % (n, Meets(s, ks)) for n, s in list(soft.items()) + list(hard.items())
                if Meets(s, ks) > 1.0]
        deps = ["GantryTallTop", "TallGuidedClear"] if kn == "Gantry_tall_zone" else MemberDeps(kn[len("Gantry_"):])
        rep.Check(not hits, "%s: no tent part enters it (the film and the flanges may touch, TallGuidedClear %.0f; %s)"
                  % (kn, E.TallGuidedClear, ", ".join(hits) or "none"), deps)
    # the interface's own solids: the skin zones, the chase caps and baffles, the collars (placed from the box, so
    # from the storage strip's machine X)
    own = dict(I["SkinFaces"]())
    own.update({n: sh for n, sh in iface.items() if n.startswith(("ChaseCap_", "ChaseBaffle_"))})
    own.update(I["Collars"]())
    for kn, ks in own.items():
        hits = ["%s (%.0f mm3)" % (n, Meets(s, ks)) for n, s in list(soft.items()) + list(hard.items())
                if Meets(s, ks) > 1.0]
        rep.Check(not hits, "the interface's %s: no tent part enters it; strips and flanges only lie on it (%s)"
                  % (kn, ", ".join(hits) or "none"),
                  ["GasketT"] if kn.startswith("Skin_F") else (list(I["StripPlace"]) if kn.startswith("Collar_") else []))
    # the roof's sag between the ring rails, with the film's weight and the pretension it is hooked with
    wN = FilmRho * FilmT * 1e-3 * 9.81                       # N/m2
    span = (Y1 - Y0 - 2 * M) * 1e-3
    sag = wN * span ** 2 / (8.0 * RoofPull) * 1e3
    allow = E.TentTopClear - E.TentWallClear
    need = wN * span ** 2 / (8.0 * allow * 1e-3)
    rep.Check(sag <= allow + 1e-6, "roof film sag between the front and back ring rails (span %.0f): %.1f mm at %.0f N/m "
              "pretension under its own weight (%.1f N/m2), within %.0f (the roof's %.0f over the tallest part less the "
              "film's %.0f); it needs at least %.1f N/m" % (span * 1e3, sag, RoofPull, wN, allow, E.TentTopClear,
                                                            E.TentWallClear, need),
              ["RoofPull", "FilmRho", "FilmT"])
    g0 = I["StackG"](E.InsideHeatW, E.DesignFlowCfm * E.CFM)[0]
    p00 = I["SolveStack"](E.DesignFlowCfm * E.CFM - (E.PsuFanCfm * E.CFM if E.PsuFanOut else 0), g0,
                          I["Openings2"](outletCm2=oFree / 100.0))[0]
    rep.Info("inside pressure lifts the roof: about %.2f Pa at the roof (the interface's air model with the grille's "
             "free area) against %.1f Pa of film weight" % (p00 + g0 * Htop / 1000, wN))

    # --- access
    # the lead's explicit checks (2026-12-05): the side skirt's stack against the Y steppers as free-moving film; the
    # back-left upper strut against both spin coater lids and the LeftSideBandClear rule; every strut against the hand
    # panels' removal
    sb = E.SideSealBand
    for side, (_, b) in steppers.items():
        face = b[0] if side == "Left" else b[1]                      # the motor face toward the skin
        plane = E.SidePlane[0] if side == "Left" else E.SidePlane[1]
        stack = HL + FilmT
        gap = abs(face - plane) - stack
        hOver = b[4] < sb["H"][1] and b[5] > sb["H"][0]
        rep.Check(not hOver or gap >= E.TentWallClear - 1e-6,
                  "%s skirt (hook strip and loop %.1f + film %.1f on the skin's inner face, h %.0f..%.0f) stands %.1f from "
                  "the Y stepper's motor face (X %.1f, %.1f inside the side plane; its band h %.0f..%.0f %s the skirt's), "
                  "as free-moving film (>= %.0f)" % (side, HL, FilmT, sb["H"][0], sb["H"][1], gap, face,
                                                    abs(face - plane), b[4], b[5], "overlaps" if hOver else "misses",
                                                    E.TentWallClear), ["YStepperZone", "HookLoopT"])
    lidC2, lidAb = lid[2]["Slab"], lid[2]["AsBuilt"]
    lb = [n for n in rigid if n.startswith(("Tie_LB_up", "Br_LB_tieup"))]
    dC2 = min(Dist(rigid[n], lidC2, E.HeadSkinClear) for n in lb)
    dAb = min(Dist(rigid[n], lidAb, E.HeadSkinClear) for n in lb)
    tb = Bb(rigid["Tie_LB_up"])
    rep.Check(dC2 >= E.HeadSkinClear - 1e-6, "the back-left upper strut and its brackets (Y %.2f..%.2f, h %.0f..%.0f) "
              "stand %.1f from the design C2 lid's swept slab (h %.1f..%.1f, parked at the rear left; >= %.0f)"
              % (tb[2], tb[3], Bb(rigid["Br_LB_tieup_post"])[4], tb[5], dC2, E.LidSlabH[0], E.LidSlabH[1],
                 E.HeadSkinClear), list(I["LidC2Deps"]))
    rep.Check(dAb >= E.HeadSkinClear - 1e-6, "the back-left upper strut and its brackets stand %.1f from the as-built "
              "lid's swept slab (>= %.0f)" % (dAb, E.HeadSkinClear), list(I["LidDeps"]))
    band = E.LeftSideBandClear
    rep.Check(tb[2] >= E.Frame["InnerY"][1] - 1e-6, "LeftSideBandClear (h %.0f..%.0f, no left side member there): the "
              "back-left upper strut (h %.0f..%.0f) lies in the back member plane (Y %.2f..%.2f, behind the inner depth "
              "%.2f), not on the left side, so the C2 lid parks past its front face; the left struts add nothing to the "
              "left face between the posts" % (band[0], band[1], tb[4], tb[5], tb[2], tb[3], E.Frame["InnerY"][1]),
              ["LeftSideBandClear"])
    hits = []
    for face, zones in E.PanelZones.items():
        for zname, kind, (a_, b_), (h0_, h1_), _ in zones:
            if kind != "hand":
                continue
            sk = E.Skin
            if face == "Front":
                sw = Box3(a_, b_, sk["Front"][1] - 150.0, sk["Front"][0], h0_, h1_)
            elif face == "Rear":
                sw = Box3(a_, b_, sk["Rear"][0], sk["Rear"][1] + 150.0, h0_, h1_)
            elif face == "Right":
                sw = Box3(sk["Right"][0], sk["Right"][1] + 150.0, a_, b_, h0_, h1_)
            else:
                sw = Box3(sk["Left"][1] - 150.0, sk["Left"][0], a_, b_, h0_, h1_)
            for n, sh in list(rigid.items()) + list(soft.items()) + list(hooks.items()):
                if n.startswith("Hook_seal_skin"):
                    continue                     # on the skin's inner face: it comes off with panel R
                if Meets(sh, sw):
                    hits.append("%s in %s's path" % (n, zname))
    rep.Check(not hits, "the hand panels (%s) come off outward, 150 clear, past no tent part: the struts stand behind "
              "the skin's inner faces (%s)" % (", ".join(z[0] for zs in E.PanelZones.values() for z in zs
                                                         if z[1] == "hand"), ", ".join(hits) or "none"))
    rep.Info("panel R carries the right skirt's hook strip (SideSealBand): peel the skirt off before taking R off and "
             "press it back after; the struts meet the box's lift-out sweep only at today's StripLeftX (the ControlBox "
             "checks above)")

    rep("")
    rep("Access and the open flaps")
    tw = sto.get("Storage_PrepTowers")
    if tw:
        b = tw[1]
        col = Box3(b[0], b[1], b[2], b[3], b[5], Htop + 300)
        hits = [n for n, s in list(hard.items()) + list(rolls.items()) + list(zips.items()) if Meets(s, col)]
        rep.Check(not hits, "the prep towers (X %.1f..%.1f, Y %.1f..%.1f) leave upward through F-STO with the flap rolled: "
                  "no tent part, roll or zip above them (%s)" % (b[0], b[1], b[2], b[3], ", ".join(hits) or "none"),
                  ["StripLeftX"])
    hb = hand[1]
    col = Box3(hb[0], hb[1], hb[2], hb[3], hb[4], Htop + 300)
    hits = [n for n, s in list(hard.items()) + list(rolls.items()) + list(zips.items()) + list(film.items())
            if Meets(s, col) and n not in ("Film_FSTO",)]
    rep.Check(not hits, "the P-ULM hand path (%s) reaches up through F-STO with the flap rolled: no tent part above it "
              "but the flap itself (%s)" % (Fmt(hb), ", ".join(hits) or "none"), ["StripLeftX"])
    rs = Bb(rolls["Roll_F-STO"])
    ry = Bb(rolls["Roll_F-SYR"])
    rep.Info("F-STO rolled: a roll about %.0f across (RollTeff) on the back ring rail, X %.1f..%.1f, top h %.1f; F-SYR "
             "rolled: about %.0f across, hanging on the ring's front face from h %.1f. F-STO is then clear from h %.0f "
             "to the roof, F-SYR from h %.0f to h %.1f" % (rs[3] - rs[2], rs[0], rs[1], rs[5], ry[3] - ry[2], ry[4],
                                                            T + HL, T + HL, ry[4]))
    top = max(Bb(s)[5] for s in list(rolls.values()) + [oRing])
    rep.Check(E.OverheadShelfH is not None and top < E.OverheadShelfH, "the tent's highest part (h %.1f, the rolled "
              "F-STO flap) stands under the overhead shelf" % top, ["OverheadShelfH", "RollTeff"])
    rep.Info("syringe swap: F-SYR opens X %.1f..%.1f from h %.0f to the ring; reaching F-STO's roll on the back rail "
             "takes a reach of about %.0f from the front over the tent's top" % (FSYR["X"][0], FSYR["X"][1], T,
                                                                                   rs[3] - (Y0 - HL)))

    # --- outlet
    rep("")
    rep("Roof outlet")
    fb = Bb(oFrame)
    a0 = (OUT["X"][1] - OUT["X"][0]) * (OUT["Y"][1] - OUT["Y"][0])
    rep.Check(fb[1] <= Bar[0] + 1e-6 and fb[0] >= Bb(frame["Ring_left"])[1] and fb[2] >= Y0 + M and fb[3] <= Y1 - M,
              "the grille frame (%s) lies inside the ring, against the cross bar's -X face" % Fmt(fb))
    zt = Htop + HL - OPlateT / 2                           # mid-plate height
    ex = 0.5                                               # just outside / inside each edge
    cy, cx = (OUT["Y"][0] + OUT["Y"][1]) / 2, (OUT["X"][0] + OUT["X"][1]) / 2
    cell = (OUT["X"][0] + (OUT["X"][1] - OUT["X"][0]) / 6.0, OUT["Y"][0] + (OUT["Y"][1] - OUT["Y"][0]) / 8.0)
    flange = [V(OUT["X"][0] - ex, cy, zt), V(cx, OUT["Y"][0] - ex, zt), V(cx, OUT["Y"][1] + ex, zt)]
    hole = [V(OUT["X"][0] + ex, cell[1], zt), V(cell[0], OUT["Y"][0] + ex, zt), V(cell[0], OUT["Y"][1] - ex, zt),
            V(cell[0], cell[1], zt)]
    rep.Check(all(oFrame.isInside(q, 1e-3, True) for q in flange) and not any(oFrame.isInside(q, 1e-3, True)
                                                                              for q in hole),
              "the grille's opening is the interface's outlet: the frame's plate stands just outside its left, front "
              "and back edges and is open just inside them, X %.0f..%.0f, Y %.0f..%.0f (%.1f cm2); its bars "
              "leave %.1f cm2 free (%.0f %%)" % (OUT["X"][0], OUT["X"][1], OUT["Y"][0], OUT["Y"][1], a0 / 100,
                                                oFree / 100, 100 * oFree / a0))
    q = E.DesignFlowCfm * E.CFM
    qNet = q - (E.PsuFanCfm * E.CFM if E.PsuFanOut else 0.0)
    g, _ = I["StackG"](E.InsideHeatW, q)
    p0, fl = I["SolveStack"](qNet, g, I["Openings2"](outletCm2=oFree / 100.0))
    vmin = min(v for _, v, _ in fl)
    rep.Check(vmin >= E.MinOutflow, "with the grille's free area every opening still flows out at %.1f m/s or more: "
              "lowest %.3f m/s, outlet %.3f m/s, %.3f Pa at the bench and %.3f Pa at the roof (the interface's stack "
              "model)" % (E.MinOutflow, vmin, fl[0][1], p0, p0 + g * Htop / 1000), ["Leaks", "PsuFanCfm", "InsideHeatW"])
    qBox = E.PsuFanCfm * E.CFM if E.PsuFanOut else 0.0

    def LeastFfu(outletCm2):
        lo, hi = qBox + 1e-5, q
        for _ in range(60):
            mid = (lo + hi) / 2
            gg, _ = I["StackG"](E.InsideHeatW, mid)
            _, f2 = I["SolveStack"](mid - qBox, gg, I["Openings2"](outletCm2=outletCm2))
            lo, hi = (lo, mid) if min(v for _, v, _ in f2) >= E.MinOutflow else (mid, hi)
        return hi

    qg, qb = LeastFfu(oFree / 100.0), LeastFfu(a0 / 100.0)
    rep.Check(qg <= qb + 1e-9, "FFU flow margin: with the grille every opening keeps %.1f m/s out down to %.1f CFM from "
              "the FFU (%.0f %% of the %.0f CFM design flow), against %.1f CFM with the bare %.1f cm2 opening: the grille "
              "keeps the interface's margin" % (E.MinOutflow, qg / E.CFM, 100 * qg / q, E.DesignFlowCfm, qb / E.CFM,
                                                 a0 / 100), ["Leaks", "PsuFanCfm", "InsideHeatW"])
    ringTop = Htop + HL + FilmT + OPlateT
    tip = ringTop - OScrewL
    nut0 = Htop + HL - OPlateT - OBossH                    # the boss's bottom: the nut pocket's floor face
    engage = (nut0 + ONutT) - tip
    rep.Check(engage >= 0.8 * ONutT - 1e-6 and tip >= nut0 - 1.0, "outlet clamp: an M3 x %.0f from the clamp ring's top "
              "(h %.1f) ends at h %.1f, through %.1f of the %.1f nut (its pocket h %.1f..%.1f) and %.1f past the boss" % (
                  OScrewL, ringTop, tip, engage, ONutT, nut0, nut0 + ONutT, nut0 - tip if tip < nut0 else 0.0))
    hits = [n for n, s in hard.items() if n not in ("Outlet_frame", "Outlet_clamp_ring", "Ring_crossbar",
                                                     "Hook_crossbar_top") and Meets(s, oFrame.fuse(oRing))]
    rep.Check(not hits, "the grille frame and clamp ring meet no other tent part (%s)" % (", ".join(hits) or "none"))

    # --- quantities
    rep("")
    rep("Quantities")
    Kerf, EndTrim = E.Dw.Kerf, E.Dw.EndTrim
    pieces = sorted([(L_, f"{pid} {nm}") for pid, nm, L_, n in cuts for _ in range(n)], reverse=True)
    sticks = []
    for L_, nm in pieces:
        for s in sticks:
            if s["used"] + Kerf + L_ <= StockL - EndTrim:
                s["used"] += Kerf + L_
                s["p"].append(nm)
                break
        else:
            sticks.append(dict(used=EndTrim + L_, p=[nm]))
    rep.Check(all(L_ <= StockL - EndTrim for L_, _ in pieces), "every 2020 piece fits a %.0f mm stick (longest %.1f)"
              % (StockL, pieces[0][0]), ["StockL"])
    for pid, nm, L_, n in cuts:
        rep.Info("cut list %s %-26s %7.1f x %d" % (pid, nm, L_, n))
    nest = "%d sticks of %.0f (kerf %.0f, end trim %.0f, tools/draw_wiring.py): %s" % (
        len(sticks), StockL, Kerf, EndTrim, "; ".join("[%s]" % ", ".join(s["p"]) for s in sticks))
    rep.Info("2020 total %.2f m; %s" % (sum(L_ for L_, _ in pieces) / 1000, nest))
    rep.Info("17-36 cast corner brackets: %d (%d at the ring corners, %d at the ties, %d at the cross bar), each with "
             "2 M5 screws and roll-in T-nuts; the box's 40-bracket kit has none to spare (tools/draw_wiring.py), so "
             "buy one more kit of the same type" % (len(brackets), sum(1 for n in brackets if "_top_" in n),
                                                   sum(1 for n in brackets if "_tie" in n),
                                                   sum(1 for n in brackets if "crossbar" in n)))
    sw, sl = SheetWL
    dxf = os.path.join(OutDir, "17-43_Tent_film_panels_v01_9pcs_stock.dxf")
    os.makedirs(OutDir, exist_ok=True)
    place, used, jac = WriteDxf(panels, dxf, sw)
    rep.Check(all(abs(d - 1.0) < 1e-9 for _, d in jac), "every panel goes onto the sheet turned or not, never mirrored "
              "(the placement's determinant is +1 for all %d), so all are cut with the same face up" % len(jac))
    rep.Check(all(min(p.Flat().BoundBox.XLength, p.Flat().BoundBox.YLength) <= sw - 40 for p in panels),
              "every panel fits across the film sheet (%.0f wide)" % sw, ["SheetWL"])
    rep.Info("the nest of all %d panels needs %.0f of film %.0f wide: %s" % (
        len(panels), used, sw, "one 5 x 10 ft curtain" if used <= sl else "more than one 5 x 10 ft curtain (%.0f long): "
        "two curtains, or the same film cut to size (McMaster 52365T75)" % sl))
    polys, circs = ReadDxfCut(dxf)
    outer = sorted((PolyArea(p) for p in polys), reverse=True)
    exp = []
    for p in panels:
        f = p.Flat()
        exp.append(max(PolyArea([(v.Point.x, v.Point.y) for v in w.OrderedVertexes]) for w in f.Wires
                       if not (len(w.Edges) == 1 and w.Edges[0].Curve.TypeId == "Part::GeomCircle")))
    exp.sort(reverse=True)
    rep.Check(len(circs) == len(OutletScrews()) and all(abs(a - b) < 1.0 for a, b in zip(outer[:len(exp)], exp)),
              "the DXF reads back: %d panel outlines with the patterns' areas and %d screw holes (layer CUT)"
              % (len(exp), len(circs)))
    rf = [pl for pl in place if pl[0].Id == "ROOF"][0]
    hc = [(c[0], c[1]) for c in circs]
    pat = rf[0].HolesCirc

    def Turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def Near(q):
        return min(hc, key=lambda h: (h[0] - q[0]) ** 2 + (h[1] - q[1]) ** 2)

    def Tr(u, v):
        bb, rot, px, py = rf[2], rf[3], rf[4], rf[5]
        uu, vv = u - bb.XMin, v - bb.YMin
        return (px + (bb.YLength - vv), py + uu) if rot else (px + uu, py + vv)

    ref = Turn(*[(h[0], h[1]) for h in pat[:3]])
    got = Turn(*[Near(Tr(h[0], h[1])) for h in pat[:3]])
    rep.Check(ref * got > 0, "the roof read back from the DXF keeps the outlet screws' turning sense of the pattern (not "
              "mirrored)")
    panelsName = "; ".join("%s %s %.0f x %.0f" % (p.Id, p.Name, p.Flat().BoundBox.XLength, p.Flat().BoundBox.YLength)
                           for p in panels)
    rep.Info("film panels: %s" % panelsName)
    rep.Info("film choice: see the PR (#344): McMaster 52365T54 static-control vinyl, 12 mil; its 365 to 405 nm "
             "transmission is not published and stays owed (the interface's 'tent film UV')")

    # --- write
    rep("")
    rep("Owed checks by the soft value they rest on")
    count = {}
    for _, softs in rep.OwedList:
        for s in softs:
            count[s] = count.get(s, 0) + 1
    for s, n in sorted(count.items(), key=lambda kv: -kv[1]):
        rep("  %3d  %s" % (n, s))
    rep("")
    res = "%d check(s) failed, %d owed, %d warning(s)" % (rep.Bad, rep.Owed, rep.Warn)
    rep(res)
    rep.Lines[1:1] = ["Result: " + res]
    text = "\n".join(rep.Lines) + "\n"
    open(os.path.join(OutDir, Stem + "_checks.txt"), "w", encoding="ascii", errors="replace", newline="\n").write(text)
    print(text)

    zipLen = "F-SYR 2 x %.0f mm, F-STO 2 x %.0f mm" % (W, W + HL + FSTO["RoofY"][1] - (Y0 - HL))
    hookTxt = ("%.0f mm (5/8 in) wide %.2f m on the front seal; %.0f mm wide %.2f m on the rest of the seal and %.2f m "
               "holding" % (FrontSealY1 - Y0, hl["seal16"] / 1000, HookW, hl["seal"] / 1000, hl["holding"] / 1000))
    WritePdf(os.path.join(OutDir, Stem + "_patterns.pdf"), panels, frame, brackets, cuts, nest, hookTxt, zipLen, rep,
             oFree)

    # FCStd and STEPs
    doc = FreeCAD.newDocument("Tent")
    colors = dict(Post=(0.27, 0.47, 0.67), Ring=(0.27, 0.47, 0.67), Tie=(0.27, 0.47, 0.67), Br=(0.67, 0.2, 0.47),
                  Film=(0.4, 0.8, 0.93), Zip=(0.93, 0.4, 0.47), Hook=(0.13, 0.53, 0.2), Outlet=(0.8, 0.73, 0.27),
                  Roll=(0.4, 0.8, 0.93), Ref=(0.73, 0.73, 0.73))
    closed, opened = [], []

    def Add(name, shape, groups):
        o = doc.addObject("Part::Feature", name.replace("-", "_"))
        o.Label = name
        o.Shape = shape
        if FreeCAD.GuiUp:
            o.ViewObject.ShapeColor = colors.get(name.split("_")[0], (0.5, 0.5, 0.5))
            if name.startswith(("Film", "Roll")):
                o.ViewObject.Transparency = 60
        for g in groups:
            g.append(o)
        return o

    for n, s in frame.items():
        Add(n, s, (closed, opened))
    for n, s in brackets.items():
        Add(n, s, (closed, opened))
    for n, s in hooks.items():
        Add(n, s, (closed, opened))
    Add("Outlet_frame", oFrame, (closed, opened))
    Add("Outlet_clamp_ring", oRing, (closed, opened))
    for n, s in film.items():
        if n in ("Film_FSYR", "Film_FSTO"):
            Add(n + "_flap_closed", s, (closed,))
        else:
            Add(n, s, (closed, opened))
    for n, s in zips.items():
        Add(n, s, (closed,))
    for n, s in rolls.items():
        Add(n, s, (opened,))
    for n, s in I["FrameMembers"]():
        Add("Ref_Gantry_" + n, s, (closed, opened))
    doc.recompute()
    import Import
    Import.export(closed, os.path.join(OutDir, Stem + "_assembly.step"))
    Import.export(opened, os.path.join(OutDir, Stem + "_assembly_open.step"))
    fc = os.path.join(OutDir, Stem + ".FCStd")
    if os.path.exists(fc):
        os.remove(fc)                   # no .FCBak next to it
    doc.saveAs(fc)
    FreeCAD.closeDocument(doc.Name)
    # print files: the grille frame upside down (its top face on the bed), the clamp ring flat
    pf = oFrame.copy()
    pf.rotate(V(0, 0, Htop + HL), V(1, 0, 0), 180)
    pf.translate(V(-pf.BoundBox.XMin, -pf.BoundBox.YMin, -pf.BoundBox.ZMin))
    pr = oRing.copy()
    pr.translate(V(-pr.BoundBox.XMin, -pr.BoundBox.YMin, -pr.BoundBox.ZMin))
    pf.exportStep(os.path.join(OutDir, "17-41_Outlet_frame_v01_1pcs_N0.4_PETG.step"))
    pr.exportStep(os.path.join(OutDir, "17-42_Outlet_clamp_ring_v01_1pcs_N0.4_PETG.step"))
    print("wrote %s" % OutDir)
    if rep.Bad:
        sys.exit(1)


try:
    Main()
except SystemExit:
    raise
except Exception:
    import traceback
    traceback.print_exc()
    sys.exit(2)
