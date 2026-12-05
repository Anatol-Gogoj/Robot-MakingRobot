# Builds the enclosure's rigid lower skin (issue 343) from the enclosure interface (tools/enclosure_interface.py, issue
# 332, ADR-0032): the eight 1/8 in acrylic panels, one per panel zone (FL, FC, FR, RL0, RL, RR, L, R), the rear chase's
# cap and baffle (welded to the rear panels in one section per panel), the two corner baffles that close the rear
# chase's ends, the two front chase caps over the side chases, the spacers, the foam seals and the fasteners.
#
# Every enclosure number is read from tools/enclosure_interface.py and none is redefined here; the keep-ins, the
# lids' swept slabs, the box and its lift-out sweep, the frame members and the report format come from
# tools/build_enclosure_interface.py, loaded and run up to its Main(). The values chosen here are part design only
# (hole size, hole pitch, slot play, spacer diameter, clearances, piece length, nest gap), listed in the report.
#
# Run with FreeCAD's console:
#   "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_enclosure_skin.py
# Writes to CAD/17_enclosure/:
#   17-10_Enclosure_skin_v01_assembly.step   every part in the interface frame, with the gantry members and the
#                                            outboard corner posts as Ref_ solids
#   17-10_Enclosure_skin_v01_checks.txt      the checks, the bill of materials and the cut list
#   17-1x/17-2x_..._laser.dxf                one R12 DXF per laser-cut part, seen from outside the enclosure
#   17-10_Enclosure_skin_v01_nest_sheet<k>.dxf  one nest per 24 x 18 in sheet (a 24 x 24 in sheet trimmed for the bed)
#
# Design rules (part design, this generator):
# - Each panel lies inside its zone. Where two zones of one face meet, each panel stops GasketT / 2 short of the edge,
#   and a foam edge seal (the interface's gasket tape, compressed to GasketT) fills the seam. The front and rear panels
#   run to the side planes' outer faces; the side panels stop GasketT short of the front and rear panels' inner faces,
#   and an edge seal fills each corner. Every panel stands GasketT above the bench on an edge seal, the bench seal.
#   No batten or mullion stands behind a seam, so hand panel FL opens its whole zone for the syringe swap.
# - Front panels land on the gasket tape on the front members' and posts' outer faces, screwed into roll-in T-nuts on
#   the slot centrelines. The rear panels sit on spacers (RearSpacer long) on the back members and on the posts' rear
#   faces; where a corner baffle lies between, the spacer is one panel thickness shorter and clamps it. The side panels
#   sit on the outboard corner posts' outer faces and on spacers (SideOut long) on the lower side members only.
# - Hand panels (FL, FR, RR, R) hold with knurled M5 thumb screws in slotted holes, so the edge seals' squeeze can be
#   set by hand; fixed panels with M5 button head screws in round holes. Hand panels skip the middle row.
# - The rear cap (h 416.8..420) and the rear baffle (h 358.8..362) are solvent-welded to the rear panels in one section
#   per panel, so RR's sections come off with RR. The baffle's front edge seals to the back center member's outer face
#   with an edge seal across the interface's ChaseCapT gap, and so does the cap's against the back top member (the rear
#   film's foot lands on it). The corner baffles lap the frame's back corner posts by one member width, for their
#   spacer studs.
# - The front chase caps rest on two 2020 corner brackets each, on VHB tape (no screw heads on the film's ledge),
#   between the outboard and the frame's front corner posts, with an edge seal on their front edge against panel FL
#   or FR.
# - The panels' outer faces stay flat and carry no label or engraving (an amber film on them is an open
#   consideration, owner 2026-12-04): only the fastener heads stand on them.
#
# A check that fails reads FAIL when every input it rests on is firm, and OWED when one is ASSUMED, PROVISIONAL or a
# photo estimate (the interface's rule). The run exits non-zero on a FAIL only.

import contextlib
import io
import math
import os
import sys

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
OutDir = os.path.join(Root, "CAD", "17_enclosure")
Stem = "17-10_Enclosure_skin_v01"
sys.path.insert(0, Here)

import enclosure_interface as E  # noqa: E402
import draw_wiring as Dw  # noqa: E402  (DxfDoc, ObroundPts: the box's R12 writer)
import check_dxf as Cd  # noqa: E402
import check_nest as Cn  # noqa: E402


def LoadGenerator(name):
    """Run a tools/ generator up to its final Main() call and return its namespace."""
    path = os.path.join(Here, name)
    src = open(path, encoding="utf-8").read()
    ns = {"__file__": path}
    exec(compile(src[:src.rindex("\nMain()")], name, "exec"), ns)
    return ns


I = Box3 = Meets = Bb = Report = Fmt = None       # set by Setup(), inside the exception guard at the end


def Setup():
    """Load the interface generator's namespace: its keep-ins, lids, box, frame, collars and report."""
    global I, Box3, Meets, Bb, Report, Fmt
    I = LoadGenerator("build_enclosure_interface.py")
    Box3, Meets, Bb, Report, Fmt = I["Box3"], I["Meets"], I["Bb"], I["Report"], I["Fmt"]

# ------------------------------------------------------------------------------------------ part design values
PartValues = []          # (name, value, source): this generator's own choices, firm (a failed check on them is FAIL)


def Pv(name, value, source):
    PartValues.append((name, value, source))
    return value


HoleD = Pv("HoleD", 5.5, "M5 clearance hole, ISO 273 medium")
SlotPlay = Pv("SlotPlay", 2.0, "hand panels' holes are slots, +-2 along the face, so the edge seals' squeeze is set by "
              "hand (frame and tape tolerance about +-1)")
HoleEdge = Pv("HoleEdge", 10.0, "least distance from a fastener hole's centre to a panel edge: web 7.25 at M5, and an "
              "M5 button head (9.5) stays on the panel")
Pitch = Pv("Pitch", dict(fixed=150.0, hand=250.0), "largest fastener pitch along a row or column: fixed panels squeeze "
           "the gasket evenly, hand panels keep their thumb screws few")
SpacerD = Pv("SpacerD", 10.0, "round aluminium spacer OD, tapped M5 at both ends")
SealFree = Pv("SealFree", 4.8, "the foam edge seal's free thickness (3/16 in; part not chosen): squeezed to GasketT "
              "3.0 in the seams, corners and the bench seal, and to ChaseCapT 3.175 at the cap's, baffle's and front "
              "caps' edges")
DepthTol = Pv("DepthTol", 0.05, "an overlap thinner than this in every direction is a touch, not a clash (float noise "
              "where the interface places two faces flush)")
PostClear = Pv("PostClear", 0.5, "the front chase caps stop this short of the posts at their ends")
StripMax = Pv("StripMax", 440.0, "longest cap or baffle piece, so it nests in a sheet's offcut (451 long between "
              "margins); longer sections are cut in equal pieces and butt-welded on their panel")
NestGap = Pv("NestGap", 3.0, "gap between nested parts and to the sheet's edges (check_nest wants 2)")
Bracket = Pv("Bracket", dict(Leg=20.0, T=3.0), "2020 corner bracket from the box's kit, taken as 20 legs and 3 thick "
             "(not measured): two carry each front chase cap, on VHB tape")
SpacerRows = Pv("SpacerRows", "member band centres", "spacers and front screws sit on the slot centreline of each "
                "member band; posts carry columns at the same pitch")

F, S, M, G = E.Frame, E.Skin, E.Member, E.GasketT

# Pending interface values: the tent builder (#344) adds these to tools/enclosure_interface.py in its PR (enclosure lead,
# 2026-12-05). Until then they are held here, as the lead gave them, and read from the interface once it has them.
# TODO(#344): drop these copies and read E.SideSealBand and E.TieStruts when #344 is on main.
PendingValues = []


def Pending(name, value, source, valid):
    """The interface's value once it has one (refused unless valid() accepts its shape), else the lead's."""
    if hasattr(E, name):
        got = getattr(E, name)
        if not valid(got):
            raise ValueError("tools/enclosure_interface.py %s has a shape this generator does not read: %r" % (name, got))
        PendingValues.append((name, got, "read from tools/enclosure_interface.py"))
        return got
    PendingValues.append((name, value, source))
    return value


SideSealBand = Pending("SideSealBand", dict(Y=(F["InnerY"][0], F["InnerY"][1]), H=(390.0, 420.0)),
                       "enclosure lead for #344, 2026-12-05: the tent's side film runs down as a 30 mm skirt inside the "
                       "L and R skins on a hook strip on their inner faces, Y 0..InnerDepth, h 390..420; no fasteners, "
                       "spacers or labels there",
                       lambda v: isinstance(v, dict) and len(v.get("Y", ())) == 2 and len(v.get("H", ())) == 2)
TieStruts = Pending("TieStruts", [(x0, x1, y0, y1, h0, h1)
                                  for x0, x1 in ((E.Posts[0][0] + E.Member, F["OuterX"][0]),
                                                 (F["OuterX"][1], E.Posts[2][0]))
                                  for y0, y1 in ((F["OuterY"][0], F["OuterY"][0] + E.Member),
                                                 (F["InnerY"][1], F["OuterY"][1]))
                                  for h0, h1 in ((0.0, 20.0), (330.0, 350.0))],
                    "enclosure lead for #344, 2026-12-05: 2020 tie struts in the front and back member planes, h 0..20 "
                    "and 330..350, between each outboard post and the gantry's corner post (the h 0..20 front-left one "
                    "backs FL)",
                    lambda v: isinstance(v, (list, tuple)) and all(len(b) == 6 for b in v))
C = E.ChaseCapT
Top = E.TopMemberTop
Bot = S["H"][0]                                      # the bench, h -FootH (0)
CapH = (Top - C, Top)
PanelH = (Bot + G, S["H"][1])                        # the panels stand GasketT above the bench on the bench seal
Faces = ("Front", "Rear", "Left", "Right")
Outward = dict(Front=V(0, -1, 0), Rear=V(0, 1, 0), Left=V(-1, 0, 0), Right=V(1, 0, 0))


def Thick(face):
    """(t0, t1): the panel's extent across its face (Y for front and rear, X for the sides), low to high."""
    return dict(Front=(S["Front"][1], S["Front"][0]), Rear=S["Rear"], Left=(S["Left"][1], S["Left"][0]),
                Right=S["Right"])[face]


def FaceBox(face, a0, a1, t0, t1, h0, h1):
    if face in ("Front", "Rear"):
        return Box3(a0, a1, t0, t1, h0, h1)
    return Box3(t0, t1, a0, a1, h0, h1)


def Spread(a, b, pitch):
    """Evenly spaced points from a to b, at most pitch apart (both ends included)."""
    if b < a - 1e-9:
        return []
    if b - a < 1e-9:
        return [a]
    n = int(math.ceil((b - a) / pitch - 1e-9))
    return [a + (b - a) * i / n for i in range(n + 1)]


def Band(face, name):
    b = E.MemberBands[face][name]
    return (b[0] + b[1]) / 2.0


# ------------------------------------------------------------------------------------------ layout
IDs = {"FL": "17-11", "FC": "17-12", "FR": "17-13", "RL0": "17-14", "RL": "17-15", "RR": "17-16", "L": "17-17",
       "R": "17-18"}


def Panels():
    out = []
    for face in ("Front", "Rear"):
        zones = E.PanelZones[face]
        for i, (name, kind, (a0, a1), (h0, h1), use) in enumerate(zones):
            b0 = a0 + (G / 2.0 if i > 0 else 0.0)
            b1 = a1 - (G / 2.0 if i < len(zones) - 1 else 0.0)
            out.append(dict(Name=name, Face=face, Kind=kind, A=(b0, b1), H=PanelH, Zone=((a0, a1), (h0, h1)), Use=use))
    for face in ("Left", "Right"):
        name, kind, (a0, a1), (h0, h1), use = E.PanelZones[face][0]
        out.append(dict(Name=name, Face=face, Kind=kind, A=(S["InY"][0] + G, S["InY"][1] - G), H=PanelH,
                        Zone=((a0, a1), (h0, h1)), Use=use))
    for p in out:
        p["ID"] = IDs[p["Name"]]
        p["T"] = Thick(p["Face"])
        p["Holes"] = []           # dict(A, H, Kind round|slot, Backing, Screw)
    return out


def Seams(face):
    z = E.PanelZones[face]
    return [z[i][2][1] for i in range(len(z) - 1)]


CornerX = dict(Left=(S["InX"][0], F["InnerX"][0]), Right=(F["InnerX"][1], S["InX"][1]))   # lap the frame's corner posts
FramePostX = (F["InnerX"][0] - M / 2.0, F["InnerX"][1] + M / 2.0)                          # the frame posts' centres
PostCentres = [(px + M / 2.0, py + M / 2.0) for px, py in E.Posts]                        # the outboard corner posts


def InCorner(x):
    return any(c[0] - 1e-6 <= x <= c[1] + 1e-6 for c in CornerX.values())


def Layout(lidSlabs):
    """Panels with their holes, the spacers, and the spacer positions dropped near a lid."""
    panels = Panels()
    spacers, dropped = [], []
    rowsF = [(n, Band("front", n)) for n in ("lower", "middle", "top")]
    rowsB = [(n, Band("back", n)) for n in ("lower", "center", "top")]
    hBot, hTop = rowsF[0][1], rowsF[-1][1]
    for p in panels:
        face, kind = p["Face"], p["Kind"]
        a0, a1 = p["A"]
        lo, hi = a0 + HoleEdge, a1 - HoleEdge
        pitch = Pitch[kind]
        pts = []                                   # (a, h, backing, spacer kind "rear" or "side" or None)
        if face == "Front":
            rows = rowsF if kind == "fixed" else [rowsF[0], rowsF[-1]]
            for n, h in rows:
                for x in Spread(max(lo, FramePostX[0]), min(hi, FramePostX[1]), pitch):
                    pts.append((x, h, "front %s member" % n, None))
            for cx, cy in PostCentres:
                if cy < 0 and lo <= cx <= hi:
                    for h in Spread(hBot, hTop, pitch):
                        pts.append((cx, h, "outboard post", None))
            if kind == "fixed":
                for cx in FramePostX:
                    if lo <= cx <= hi:
                        for h in ((rowsF[0][1] + rowsF[1][1]) / 2.0, (rowsF[1][1] + rowsF[2][1]) / 2.0):
                            pts.append((cx, h, "frame corner post", None))
        elif face == "Rear":
            rows = rowsB if kind == "fixed" else [rowsB[0], rowsB[-1]]
            xs = Spread(max(lo, FramePostX[0]), min(hi, FramePostX[1]), pitch)
            xs += [cx for cx, cy in PostCentres if cy > 0 and lo <= cx <= hi]
            for n, h in rows:
                for x in xs:
                    pts.append((x, h, "back %s member" % n if not InCorner(x) else "post through a corner baffle",
                                "rear"))
        else:
            side = -1 if face == "Left" else 1
            for cx, cy in PostCentres:
                if (cx < 0) == (side < 0) and lo <= cy <= hi:
                    for h in Spread(hBot, hTop, pitch):
                        pts.append((cy, h, "outboard post", None))
            hs = sum(E.SideSpacerBand) / 2.0
            edge = HoleEdge + SpacerD / 2.0
            for y in Spread(F["InnerY"][0] + edge, F["InnerY"][1] - edge, pitch):
                pts.append((y, hs, "lower side member", "side"))
        seen = set()
        for a, h, back, sp in pts:
            key = (round(a, 2), round(h, 2))
            if key in seen:
                continue
            seen.add(key)
            hole = dict(A=a, H=h, Kind="round" if kind == "fixed" else "slot", Backing=back,
                        Screw="M5 thumb" if kind == "hand" else "M5 button head")
            if sp:
                sd = Spacer(face, a, h, sp)
                if lidSlabs and h > Band("back", "lower") + 1 and h < Band("back", "top") - 1:
                    dist = min(s.distToShape(sd["Solid"])[0] for s in lidSlabs)
                    if dist < E.HeadSkinClear - 1e-6:
                        dropped.append((p["Name"], a, h, dist))
                        continue
                hole["Spacer"] = sd
                spacers.append(sd)
            p["Holes"].append(hole)
    # the corner baffles' clamping spacers on every back row, whatever the panel behind them takes
    for side, (x0, x1) in CornerX.items():
        for x in (x0 + M / 2.0 if side == "Left" else x1 - M / 2.0, FramePostX[0] if side == "Left" else FramePostX[1]):
            for n, h in rowsB:
                if not any(abs(s["A"] - x) < 1e-6 and abs(s["H"] - h) < 1e-6 for s in spacers):
                    sd = Spacer("Rear", x, h, "rear")
                    sd["Free"] = True                  # clamps the corner baffle, no panel screw at its end
                    spacers.append(sd)
    return panels, spacers, dropped


def Spacer(face, a, h, kind):
    r = SpacerD / 2.0
    if kind == "rear":
        base = F["OuterY"][1] + (C if InCorner(a) else 0.0)
        end = S["Rear"][0]
        solid = Part.makeCylinder(r, end - base, V(a, base, h), V(0, 1, 0))
        part = "17-28" if InCorner(a) else "17-27"
    else:
        if face == "Left":
            base, end = F["OuterX"][0], S["Left"][0]
        else:
            base, end = F["OuterX"][1], S["Right"][0]
        solid = Part.makeCylinder(r, abs(end - base), V(base, a, h), V(-1 if face == "Left" else 1, 0, 0))
        part = "17-29"
    return dict(Face=face, A=a, H=h, L=abs(end - base), Solid=solid, Part=part, Free=False)


def PanelSolid(p):
    face = p["Face"]
    t0, t1 = p["T"]
    s = FaceBox(face, p["A"][0], p["A"][1], t0, t1, p["H"][0], p["H"][1])
    for hl in p["Holes"]:
        s = s.cut(HoleCutter(face, hl["A"], hl["H"], hl["Kind"]))
    for ps in PassFor(p):
        s = s.cut(I["Hole"](ps))
    if face == "Rear" and p["A"][0] <= E.Inlet["X"][0] and E.Inlet["X"][1] <= p["A"][1]:
        s = s.cut(I["InletCutter"]())
    return s.removeSplitter()


def HoleCutter(face, a, h, kind):
    t0, t1 = Thick(face)
    r = HoleD / 2.0
    L = t1 - t0 + 2.0
    def Cyl(aa):
        if face in ("Front", "Rear"):
            return Part.makeCylinder(r, L, V(aa, t0 - 1.0, h), V(0, 1, 0))
        return Part.makeCylinder(r, L, V(t0 - 1.0, aa, h), V(1, 0, 0))
    if kind == "round":
        return Cyl(a)
    c = Cyl(a - SlotPlay).fuse(Cyl(a + SlotPlay))
    c = c.fuse(FaceBox(face, a - SlotPlay, a + SlotPlay, t0 - 1.0, t1 + 1.0, h - r, h + r))
    return c.removeSplitter()


def PassFor(p):
    """The interface's pass-throughs in this panel."""
    out = []
    for ps in E.PassThroughs:
        if ps["Face"] != p["Face"]:
            continue
        key = "X" if p["Face"] in ("Front", "Rear") else "Y"
        span = ps[key] if isinstance(ps[key], tuple) else (ps[key] - ps["D"] / 2.0, ps[key] + ps["D"] / 2.0)
        if p["A"][0] <= span[0] and span[1] <= p["A"][1]:
            out.append(ps)
    return out


def RearSections(panels):
    """{panel name: (x0, x1)}: each rear panel's share of the rear chase's width for its cap and baffle section."""
    out = {}
    for p in panels:
        if p["Face"] == "Rear":
            out[p["Name"]] = (max(p["A"][0], S["InX"][0]), min(p["A"][1], S["InX"][1]))
    return out


def Pieces(x0, x1):
    n = max(1, int(math.ceil((x1 - x0) / StripMax - 1e-9)))
    return [(x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n) for i in range(n)]


CapY = (F["OuterY"][1] + C, S["Rear"][0])
BaffleY = (F["OuterY"][1] + C, S["Rear"][0])
FrontCapY = (F["OuterY"][0], F["OuterY"][0] + M)


def FrontCapX():
    out = {}
    for side in ("Left", "Right"):
        ob = [px for px, py in E.Posts if py < 0 and ((px < 0) == (side == "Left"))][0]
        if side == "Left":
            out[side] = (ob + M + PostClear, F["OuterX"][0] - PostClear)
        else:
            out[side] = (F["OuterX"][1] + PostClear, ob - PostClear)
    return out


def BuildSolids(panels, spacers):
    """{name: dict(Shape, Group, Kind, Part)}: every solid of the skin. Group: the hand panel a solid leaves with, or
    'fixed'. Kind: panel, cap, baffle, corner, frontcap, spacer, bracket, seal."""
    out = {}

    def Add(name, shape, group, kind, part=None):
        out[name] = dict(Shape=shape, Group=group, Kind=kind, Part=part)

    for p in panels:
        Add("%s_Panel_%s" % (p["ID"], p["Name"]), PanelSolid(p), p["Name"] if p["Kind"] == "hand" else "fixed", "panel",
            p["ID"])
        p["SolidName"] = "%s_Panel_%s" % (p["ID"], p["Name"])
        # the bench seal under each panel
        t0, t1 = p["T"]
        Add("Seal_Bench_%s" % p["Name"], FaceBox(p["Face"], p["A"][0], p["A"][1], t0, t1, Bot, Bot + G),
            p["Name"] if p["Kind"] == "hand" else "fixed", "seal")
    kindOf = {p["Name"]: p["Kind"] for p in panels}
    # seams: an edge seal between the two panels, bench to top, kept on the fixed panel (both fixed: the left one)
    for face in ("Front", "Rear"):
        t0, t1 = Thick(face)
        zones = E.PanelZones[face]
        for i, s in enumerate(Seams(face)):
            a, b = zones[i][0], zones[i + 1][0]
            Add("Seal_Seam_%s_%s" % (a, b), FaceBox(face, s - G / 2.0, s + G / 2.0, t0, t1, Bot, Top), "fixed", "seal")
    # corners: an edge seal at each end of a side panel, kept on the side panel
    for face, pname in (("Left", "L"), ("Right", "R")):
        t0, t1 = Thick(face)
        grp = pname if kindOf[pname] == "hand" else "fixed"
        Add("Seal_Corner_%s_front" % pname, FaceBox(face, S["InY"][0], S["InY"][0] + G, t0, t1, Bot, Top), grp, "seal")
        Add("Seal_Corner_%s_rear" % pname, FaceBox(face, S["InY"][1] - G, S["InY"][1], t0, t1, Bot, Top), grp, "seal")
    # front gasket tape on the members' and posts' outer faces (stuck to the frame)
    ft = (S["Front"][0], F["OuterY"][0])
    for n, (h0, h1) in E.MemberBands["front"].items():
        Add("Seal_Face_front_%s" % n, Box3(F["InnerX"][0], F["InnerX"][1], ft[0], ft[1], h0, h1), "fixed", "seal")
    for x0, x1, tag in ((F["OuterX"][0], F["InnerX"][0], "frame_left"), (F["InnerX"][1], F["OuterX"][1], "frame_right")):
        Add("Seal_Face_post_%s" % tag, Box3(x0, x1, ft[0], ft[1], Bot, Top), "fixed", "seal")
    for px, py in E.Posts:
        if py < 0:
            Add("Seal_Face_post_outboard_%s" % ("left" if px < 0 else "right"), Box3(px, px + M, ft[0], ft[1], Bot, Top),
                "fixed", "seal")
    # rear cap and baffle sections, welded to their panel
    sec = RearSections(panels)
    for pname, (x0, x1) in sec.items():
        grp = pname if kindOf[pname] == "hand" else "fixed"
        cid = {"RL0": "17-21", "RL": "17-22", "RR": "17-23"}[pname]
        bid = {"RL0": "17-24", "RL": "17-25", "RR": "17-26"}[pname]
        for k, (a, b) in enumerate(Pieces(x0, x1)):
            Add("%s_Rear_cap_%s_%d" % (cid, pname, k + 1), Box3(a, b, CapY[0], CapY[1], *CapH), grp, "cap", cid)
            Add("%s_Rear_baffle_%s_%d" % (bid, pname, k + 1), Box3(a, b, BaffleY[0], BaffleY[1], *E.RearBaffleH), grp,
                "baffle", bid)
        Add("Seal_CapFront_%s" % pname, Box3(x0, x1, F["OuterY"][1], F["OuterY"][1] + C, *CapH), grp, "seal")
        sx0, sx1 = max(x0, F["InnerX"][0]), min(x1, F["InnerX"][1])
        if sx1 > sx0:
            Add("Seal_BaffleFront_%s" % pname, Box3(sx0, sx1, F["OuterY"][1], F["OuterY"][1] + C, *E.RearBaffleH), grp,
                "seal")
    for s in Seams("Rear"):
        Add("Seal_CapSeam_%.0f" % s, Box3(s - G / 2.0, s + G / 2.0, F["OuterY"][1], CapY[1], *CapH), "fixed", "seal")
        Add("Seal_BaffleSeam_%.0f" % s, Box3(s - G / 2.0, s + G / 2.0, F["OuterY"][1], BaffleY[1], *E.RearBaffleH),
            "fixed", "seal")
    # corner baffles (lapping the frame's back corner posts) with their spacer holes and bench seal
    for side, (x0, x1) in CornerX.items():
        sh = Box3(x0, x1, F["OuterY"][1], F["OuterY"][1] + C, Bot + G, Top - C)
        for sp in spacers:
            if sp["Face"] == "Rear" and x0 <= sp["A"] <= x1:
                sh = sh.cut(Part.makeCylinder(HoleD / 2.0, C + 2.0, V(sp["A"], F["OuterY"][1] - 1.0, sp["H"]), V(0, 1, 0)))
        Add("17-19_Corner_baffle_%s" % side, sh.removeSplitter(), "fixed", "corner", "17-19")
        Add("Seal_Bench_corner_%s" % side, Box3(x0, x1, F["OuterY"][1], F["OuterY"][1] + C, Bot, Bot + G), "fixed",
            "seal")
    # front chase caps on brackets, with an edge seal on their front edge
    for side, (x0, x1) in FrontCapX().items():
        Add("17-20_Front_chase_cap_%s" % side, Box3(x0, x1, FrontCapY[0], FrontCapY[1], *CapH), "fixed", "frontcap",
            "17-20")
        Add("Seal_FrontCap_%s" % side, Box3(x0, x1, S["Front"][0], F["OuterY"][0], *CapH), "fixed", "seal")
        for k, (face, dirn) in enumerate(BracketFaces(side)):
            Add("Bracket_front_%s_%d" % (side, k + 1), BracketSolid(face, dirn), "fixed", "bracket")
    for i, sp in enumerate(spacers):
        Add("%s_Spacer_%s_%d" % (sp["Part"], sp["Face"], i + 1), sp["Solid"], "fixed", "spacer", sp["Part"])
    return out


def BracketFaces(side):
    """(post face X, direction of the bracket's horizontal leg) for the two brackets under a front chase cap."""
    x0, x1 = FrontCapX()[side]
    return [(x0 - PostClear, 1.0), (x1 + PostClear, -1.0)]


def BracketSolid(fx, d):
    L, T = Bracket["Leg"], Bracket["T"]
    y0, y1 = FrontCapY
    hTop = CapH[0]
    xa, xb = sorted((fx, fx + d * T))
    vert = Box3(xa, xb, y0, y1, hTop - L, hTop)
    xa, xb = sorted((fx, fx + d * L))
    hor = Box3(xa, xb, y0, y1, hTop - T, hTop)
    return vert.fuse(hor).removeSplitter()


# ------------------------------------------------------------------------------------------ DXF
def U(p, a):
    """A panel's DXF u of a face coordinate a, seen from outside (front: +X right; rear: +X left; left side: +Y left;
    right side: +Y right)."""
    a0, a1 = p["A"]
    return a - a0 if p["Face"] in ("Front", "Right") else a1 - a


def A(p, u):
    a0, a1 = p["A"]
    return a0 + u if p["Face"] in ("Front", "Right") else a1 - u


def Rect(u0, v0, u1, v1):
    return ("poly", [(u0, v0, 0.0), (u1, v0, 0.0), (u1, v1, 0.0), (u0, v1, 0.0)])


def PanelContours(p):
    w = p["A"][1] - p["A"][0]
    h = p["H"][1] - p["H"][0]
    cs = [Rect(0.0, 0.0, w, h)]
    for hl in p["Holes"]:
        u, v = U(p, hl["A"]), hl["H"] - p["H"][0]
        if hl["Kind"] == "round":
            cs.append(("circle", u, v, HoleD))
        else:
            r = HoleD / 2.0
            cs.append(("poly", Dw.ObroundPts(u - SlotPlay - r, v - r, u + SlotPlay + r, v + r)))
    for ps in PassFor(p):
        if ps["Kind"] == "collar":
            key = "X" if p["Face"] in ("Front", "Rear") else "Y"
            us = sorted((U(p, ps[key][0]), U(p, ps[key][1])))
            cs.append(Rect(us[0], ps["H"][0] - p["H"][0], us[1], ps["H"][1] - p["H"][0]))
        else:
            key = "X" if p["Face"] in ("Front", "Rear") else "Y"
            cs.append(("circle", U(p, ps[key]), ps["H"] - p["H"][0], ps["D"]))
    if p["Face"] == "Rear" and p["A"][0] <= E.Inlet["X"][0] and E.Inlet["X"][1] <= p["A"][1]:
        us = sorted((U(p, E.Inlet["X"][0]), U(p, E.Inlet["X"][1])))
        cs.append(Rect(us[0], E.Inlet["H"][0] - p["H"][0], us[1], E.Inlet["H"][1] - p["H"][0]))
    return (w, h), cs


def SmallParts(solids, spacers):
    """[(file stem, (w, h), contours, count)] of the laser-cut parts other than the panels, identical pieces grouped."""
    groups = {}
    for n, d in solids.items():
        if d["Kind"] not in ("cap", "baffle", "corner", "frontcap"):
            continue
        b = Bb(d["Shape"])
        if d["Kind"] in ("cap", "baffle"):
            w, h = b[1] - b[0], b[3] - b[2]
            cs = [Rect(0.0, 0.0, w, h)]
        elif d["Kind"] == "corner":
            w, h = b[1] - b[0], b[5] - b[4]
            cs = [Rect(0.0, 0.0, w, h)]
            for sp in spacers:
                if sp["Face"] == "Rear" and b[0] <= sp["A"] <= b[1]:
                    cs.append(("circle", sp["A"] - b[0], sp["H"] - b[4], HoleD))
        else:
            w, h = b[1] - b[0], b[3] - b[2]
            cs = [Rect(0.0, 0.0, w, h)]
        key = (d["Part"], round(w, 2), round(h, 2),
               tuple(sorted((round(c[1], 2), round(c[2], 2)) for c in cs if c[0] == "circle")))
        groups.setdefault(key, []).append((n, (w, h), cs))
    out = []
    used = {}
    for key, items in sorted(groups.items()):
        pid = key[0]
        used[pid] = used.get(pid, 0) + 1
        name = items[0][0]
        role = {"17-19": "Corner_baffle", "17-20": "Front_chase_cap"}.get(pid)
        if role is None:
            role = "_".join(name.split("_")[1:4])        # Rear_cap_RL, Rear_baffle_RR, ...
        if used[pid] > 1:
            raise RuntimeError("part %s has pieces of more than one size: %s" % (pid, [k for k in groups if k[0] == pid]))
        out.append(("%s_%s" % (pid, role), items[0][1], items[0][2], len(items), [i[0] for i in items]))
    return out


def DxfName(stem, count):
    return "%s_acrylic_0.125in_v01_%dpcs_laser.dxf" % (stem, count)


def Transform(cs, dx, dy, rot, h):
    """Contours moved by (dx, dy), first turned 90 deg counter-clockwise if rot (a part of height h)."""
    out = []
    for c in cs:
        if c[0] == "poly":
            pts = [((h - y, x, b) if rot else (x, y, b)) for x, y, b in c[1]]
            out.append(("poly", [(x + dx, y + dy, b) for x, y, b in pts]))
        else:
            x, y = (h - c[2], c[1]) if rot else (c[1], c[2])
            out.append(("circle", x + dx, y + dy, c[3]))
    return out


SheetW, SheetH = Cn.Sheet       # 609.6 x 457.2: a 24 x 24 in sheet trimmed to the laser bed's 18 in


def Nest(panelParts, small):
    """[(sheet contours, [(name, x, y, rot)])]: one panel per sheet at its corner, the small parts packed into the
    offcuts by a guillotine first fit (largest first)."""
    sheets = []
    for name, (w, h), cs in panelParts:
        if w + 2 * NestGap > SheetW or h + 2 * NestGap > SheetH:
            raise RuntimeError("panel %s (%.1f x %.1f) does not fit a sheet" % (name, w, h))
        free = [(NestGap + w + NestGap, NestGap, SheetW - NestGap, SheetH - NestGap),
                (NestGap, NestGap + h + NestGap, NestGap + w, SheetH - NestGap)]
        sheets.append(dict(Contours=Transform(cs, NestGap, NestGap, False, h), Free=free,
                           Placed=[(name, NestGap, NestGap, False)]))
    queue = []
    for stem, (w, h), cs, count, _ in small:
        queue += [(stem, w, h, cs)] * count
    queue.sort(key=lambda q: -q[1] * q[2])
    unplaced = []
    for stem, w, h, cs in queue:
        done = False
        for sh in sheets:
            for i, (x0, y0, x1, y1) in enumerate(sh["Free"]):
                for rot in (False, True):
                    pw, ph = (h, w) if rot else (w, h)
                    if pw <= x1 - x0 + 1e-9 and ph <= y1 - y0 + 1e-9:
                        sh["Contours"] += Transform(cs, x0, y0, rot, h)
                        sh["Placed"].append((stem, x0, y0, rot))
                        del sh["Free"][i]
                        right = (x0 + pw + NestGap, y0, x1, y0 + ph)
                        above = (x0, y0 + ph + NestGap, x1, y1)
                        sh["Free"] += [r for r in (right, above) if r[2] - r[0] > 1 and r[3] - r[1] > 1]
                        sh["Free"].sort(key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
                        done = True
                        break
                if done:
                    break
            if done:
                break
        if not done:
            unplaced.append(stem)
    return sheets, unplaced


def Clash(a, b):
    """Shared volume of two shapes (mm3), 0 when they only touch or overlap by less than DepthTol in every direction."""
    v = Meets(a, b)
    if not v:
        return 0.0
    c = a.common(b).BoundBox
    return v if min(c.XLength, c.YLength, c.ZLength) > DepthTol else 0.0


def RunQuiet(fn, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ok = fn(*args)
    return ok, buf.getvalue().strip()


# ------------------------------------------------------------------------------------------ main
def Main():
    rep = Report()
    Hd = I["LoadGenerator"]("build_head_interface.py")
    St = Hd["Sto"]
    parts, c = St["Build"](St["MaskP"])
    bare = max(parts[n].BoundBox.ZMax for n in ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1",
                                                 "EarMagnet2", "EarMagnet3") if n in parts)
    d = St["Layout"](c, bare)

    class QuietReport:
        def __call__(self, *a):
            pass

        def Warning(self, *a):
            pass

    swept = I["HeadSwept"](Hd)
    bDeep = min(Hd["G"]["BMax"], Hd["BLimits"](QuietReport(), Hd["G"]["ChuckTop"]))
    obs = I["HeadObstacles"](Hd, d, bDeep)
    sto = I["StorageKeepIns"]()
    lid = I["LidSwing"](Hd)
    (boxS, boxB), (slideS, slideB) = I["BoxAndSlide"]()
    steppers = I["YStepperSolids"]()
    lids = {"design C2": (lid[2]["Slab"], I["LidC2Deps"]), "as-built": (lid[2]["AsBuilt"], I["LidDeps"])}

    panels, spacers, dropped = Layout([v[0] for v in lids.values()])
    solids = BuildSolids(panels, spacers)
    refs = {"Ref_Gantry_" + n: s for n, s in I["FrameMembers"]()}
    tent = I["Tent"]()
    refs.update({"Ref_Outboard_" + n[5:]: s for n, s in tent.items() if n.startswith("Tent_Post")})
    for k, b in enumerate(TieStruts):
        refs["Ref_TieStrut_%d" % (k + 1)] = Box3(*b)
    collars = I["Collars"]()
    ifSkin = I["SkinFaces"]()

    rep("Enclosure skin (issue 343) from the enclosure interface %s: checks" % E.Version)
    rep("Frame: the interface's (X = machine X, Y from the front lower member's inner face toward the back, h above the "
        "bench). Parts: %s, IDs 17-11 to 17-29 (docs/layout/CAD_NAMING.md group 17)" % Stem)
    rep("A failed check reads OWED when it rests on an ASSUMED, PHOTO or PROVISIONAL interface value, FAIL otherwise; "
        "the part design values below are firm")
    rep("")
    rep("Interface values read (tools/enclosure_interface.py; tags as there)")
    for n in ("SkinT", "GasketT", "Member", "RearSpacer", "SideOut", "SideSpacerBand", "ChaseCapT", "RearBaffleH",
              "PanelKerf", "PanelMax", "HeadSkinClear", "FootH", "StripLeftX", "InnerDepth"):
        v = getattr(E, n) if hasattr(E, n) else None
        rep("  %-16s %-28s %s" % (n, str(round(v, 4) if isinstance(v, float) else v)[:28], E.TagOf(n)))
    rep("  %-16s %s" % ("PanelZones", "; ".join("%s %s %.2f..%.2f" % (z[0], z[1], z[2][0], z[2][1])
                                                for f in Faces for z in E.PanelZones[f])))
    rep("")
    rep("Pending interface values (#344; TODO read from tools/enclosure_interface.py once #344 lands)")
    for n, v, src in PendingValues:
        rep("  %-12s %-34s %s" % (n, str(v)[:34], src))
    rep("")
    rep("Part design values (this generator)")
    for n, v, src in PartValues:
        rep("  %-12s %-34s %s" % (n, str(v)[:34], src))
    rep("")

    # -------------------------------------------------------------- panels
    rep("Panels")
    bed = sorted(E.PanelMax)
    for p in panels:
        (z0, z1), (zh0, zh1) = p["Zone"]
        a0, a1 = p["A"]
        w, h = a1 - a0, p["H"][1] - p["H"][0]
        inZone = z0 - 1e-6 <= a0 and a1 <= z1 + 1e-6 and zh0 - 1e-6 <= p["H"][0] and p["H"][1] <= zh1 + 1e-6
        rep.Check(inZone, "panel %s (%s, %s) %.2f..%.2f x h %.2f..%.2f lies inside its zone %.2f..%.2f x h %.0f..%.0f"
                  % (p["Name"], p["Face"], p["Kind"], a0, a1, p["H"][0], p["H"][1], z0, z1, zh0, zh1))
        zoneSolid = [s for n, s in ifSkin.items() if n.startswith("Skin_%s_" % p["Name"])][0]
        out = solids[p["SolidName"]]["Shape"].cut(zoneSolid).Volume
        rep.Check(out < 1e-3, "panel %s inside the interface's skin solid for its zone (%.3f mm3 outside)" % (p["Name"], out))
        dims = sorted((w, h))
        rep.Check(dims[0] + 2 * NestGap <= SheetH and dims[1] + 2 * NestGap <= SheetW and dims[0] + E.PanelKerf <= bed[0]
                  and dims[1] + E.PanelKerf <= bed[1],
                  "panel %s %.1f x %.1f fits one %.1f x %.1f sheet with %.0f margins and the %.0f x %.0f bed"
                  % (p["Name"], w, h, SheetW, SheetH, NestGap, E.LaserBed[1], E.LaserBed[0]))
        nh = len(p["Holes"])
        nPass = len(PassFor(p))
        rep.Info("panel %s: %d fastener holes (%s), %d pass-through cut(s)%s; %s" % (
            p["Name"], nh, "slots +-%.0f, knurled M5 thumb screws" % SlotPlay if p["Kind"] == "hand"
            else "M5 button head screws", nPass, " and the HEPA inlet" if p["Name"] == "RL" else "", p["Use"]))
    seamDeps = dict(Front=[(E.FrontSyringeX1, "FrontSyringeX1"), (E.FrontBoxX0, "FrontBoxX0")],
                    Rear=[(E.RearSplitX, "RearSplitX"), (E.RearBoxX0, "RearBoxX0")], Left=[], Right=[])
    boxFollow = ("P-MAINS", "P-PSU", "P-UF", "P-LF")         # placed from the box's entries, so from StripLeftX
    for ps in E.PassThroughs:
        hosts = [p for p in panels if ps in PassFor(p)]
        key = "X" if ps["Face"] in ("Front", "Rear") else "Y"
        span = ps[key] if isinstance(ps[key], tuple) else (ps[key] - ps["D"] / 2.0, ps[key] + ps["D"] / 2.0)
        deps = ["StripLeftX"] if ps["Name"] in boxFollow else ["PassThroughs"]
        deps += [n for v, n in seamDeps[ps["Face"]] if span[0] - 1e-6 <= v <= span[1] + 1e-6]
        rep.Check(len(hosts) == 1, "pass-through %s (%s) is cut in exactly one panel (%s)" % (
            ps["Name"], ps["Face"].lower(), ", ".join(h["Name"] for h in hosts)
            or "none: it straddles a seam or runs off the face"), deps)
        for h in hosts:
            hspan = ps["H"] if isinstance(ps["H"], tuple) else (ps["H"] - ps["D"] / 2.0, ps["H"] + ps["D"] / 2.0)
            m = min(span[0] - h["A"][0], h["A"][1] - span[1], hspan[0] - h["H"][0], h["H"][1] - hspan[1])
            rep.Check(m >= 10.0 - 1e-6, "pass-through %s stands %.1f from panel %s's edges (>= 10, the interface's "
                      "section 8 rule)" % (ps["Name"], m, h["Name"]), deps)
    i = E.Inlet
    hosts = [p["Name"] for p in panels if p["Face"] == "Rear" and p["A"][0] <= i["X"][0] and i["X"][1] <= p["A"][1]]
    rep.Check(len(hosts) == 1, "the HEPA inlet (X %.0f..%.0f) is cut in exactly one rear panel (%s)" % (
        i["X"][0], i["X"][1], ", ".join(hosts) or "none"))
    for pname, a, h, dist in dropped:
        rep.Info("no spacer at %s X %.1f, h %.0f: it would stand %.1f from a lid's swept slab (< %.0f, HeadSkinClear)"
                 % (pname, a, h, dist, E.HeadSkinClear))

    # -------------------------------------------------------------- holes on the slot centrelines
    rep("")
    rep("Fasteners on the slot centrelines")
    members = dict(I["FrameMembers"]())
    bad = []
    for p in panels:
        for hl in p["Holes"]:
            back = hl["Backing"]
            if "member" in back and "side" not in back:
                f = "front" if p["Face"] == "Front" else "back"
                band = back.split()[1]
                ok = abs(hl["H"] - Band(f, band)) < 1e-6 and FramePostX[0] - 1e-6 <= hl["A"] <= FramePostX[1] + 1e-6
            elif back == "lower side member":
                ok = abs(hl["H"] - sum(E.SideSpacerBand) / 2.0) < 1e-6 and F["InnerY"][0] < hl["A"] < F["InnerY"][1]
            elif back == "outboard post":
                key = 0 if p["Face"] in ("Front", "Rear") else 1
                ok = any(abs(pc[key] - hl["A"]) < 1e-6 for pc in PostCentres)
            else:
                ok = any(abs(x - hl["A"]) < 1e-6 for x in FramePostX + tuple(pc[0] for pc in PostCentres))
            if not ok:
                bad.append("%s at %.1f h %.1f (%s)" % (p["Name"], hl["A"], hl["H"], back))
    rep.Check(not bad, "every fastener hole lies on a member's or post's slot centreline (%s)" % (", ".join(bad) or "all"))
    # each panel screw's axis meets the member, post or spacer it is meant for, 1 mm behind the panel's inner face
    miss = []
    backs = list(members.values()) + [s for n, s in refs.items() if n.startswith("Ref_Outboard_")]
    for p in panels:
        for hl in p["Holes"]:
            if p["Face"] == "Front":
                pt = V(hl["A"], F["OuterY"][0] + 1.0, hl["H"])
            elif "Spacer" in hl:
                continue                              # its spacer's base is checked below
            else:
                pt = V(S["Left"][0] + 1.0 if p["Face"] == "Left" else S["Right"][0] - 1.0, hl["A"], hl["H"])
            if not any(b.isInside(pt, 1e-6, True) for b in backs):
                miss.append("%s %.1f/%.1f" % (p["Name"], hl["A"], hl["H"]))
    rep.Check(not miss, "each panel screw without a spacer lands on its member or post (%s)" % (", ".join(miss) or "all %d"
              % sum(1 for p in panels for hl in p["Holes"] if "Spacer" not in hl)))
    # each spacer's stud: 1 mm into what it stands on, a back member, a post, or a post through a corner baffle
    missRear, missSide = [], []
    for sp in spacers:
        if sp["Face"] == "Rear":
            pt = V(sp["A"], F["OuterY"][1] - 1.0, sp["H"])
            through = InCorner(sp["A"])
            if not any(b.isInside(pt, 1e-6, True) for b in backs):
                missRear.append("%.1f/%.1f" % (sp["A"], sp["H"]))
            if through:
                cb = [solids[n]["Shape"] for n in solids if solids[n]["Kind"] == "corner"]
                pin = V(sp["A"], F["OuterY"][1] + C / 2.0, sp["H"])
                if any(c.isInside(pin, 1e-6, True) for c in cb):
                    missRear.append("%.1f/%.1f stud blocked by the corner baffle" % (sp["A"], sp["H"]))
        else:
            x = F["OuterX"][0] + 1.0 if sp["Face"] == "Left" else F["OuterX"][1] - 1.0
            if not any(b.isInside(V(x, sp["A"], sp["H"]), 1e-6, True) for b in backs):
                missSide.append("%s %.1f/%.1f" % (sp["Face"], sp["A"], sp["H"]))
    rep.Check(not missRear, "each rear spacer's stud reaches a back member or a post (through its corner baffle's hole "
              "where one lies between) (%s)" % (", ".join(missRear) or "all %d" % sum(
                  1 for sp in spacers if sp["Face"] == "Rear")))
    rep.Check(not missSide, "each side spacer's stud reaches a lower side member (%s)" % (", ".join(missSide) or "all %d"
              % sum(1 for sp in spacers if sp["Face"] != "Rear")), ["MemberBands.left/right"])
    # the largest unfastened gap along each rear row: a dropped spacer (a lid too close) may leave more than Pitch
    for p in panels:
        if p["Face"] != "Rear":
            continue
        for hrow in sorted(set(round(hl["H"], 3) for hl in p["Holes"])):
            xs = sorted(hl["A"] for hl in p["Holes"] if abs(hl["H"] - hrow) < 1e-3)
            gaps = [b - a for a, b in zip(xs, xs[1:])]
            big = max(gaps) if gaps else 0.0
            lidGap = any(d[0] == p["Name"] and abs(d[2] - hrow) < 1e-3 for d in dropped)
            rep.Check(big <= Pitch[p["Kind"]] + 1e-6, "panel %s, row h %.0f: largest gap between fasteners %.1f "
                      "(<= Pitch %.0f)%s" % (p["Name"], hrow, big, Pitch[p["Kind"]],
                                             "; spacers left out near the as-built lid's swept slab" if lidGap else ""),
                      I["LidDeps"] if lidGap else ())
    sb = [sp for sp in spacers if sp["Face"] == "Rear"]
    ok = all(any(abs(sp["H"] - Band("back", n)) < 1e-6 for n in E.MemberBands["back"]) for sp in sb)
    lowSide = all(E.SideSpacerBand[0] <= sp["H"] - SpacerD / 2.0 and sp["H"] + SpacerD / 2.0 <= E.SideSpacerBand[1]
                  for sp in spacers if sp["Face"] != "Rear")
    rep.Check(ok, "the rear spacers stand on the back members' band centres (h %s)" % ", ".join(
        "%.0f" % Band("back", n) for n in E.MemberBands["back"]))
    rep.Check(lowSide, "the side spacers stand on the lower side members only, inside SideSpacerBand h %.0f..%.0f (the Y "
              "end plates and steppers sweep through the side chases above)" % E.SideSpacerBand)
    lens = sorted(set(round(sp["L"], 3) for sp in spacers))
    rep.Check(all(abs(l - E.RearSpacer) < 1e-6 or abs(l - (E.RearSpacer - C)) < 1e-6 or abs(l - E.SideOut) < 1e-6
                  for l in lens), "spacer lengths %s: RearSpacer %.3f, RearSpacer - ChaseCapT %.3f over a corner "
              "baffle, SideOut %.3f" % (", ".join("%.3f" % l for l in lens), E.RearSpacer, E.RearSpacer - C, E.SideOut))

    band = SideSealBand
    inBand = []
    for p in panels:
        if p["Face"] in ("Left", "Right"):
            for hl in p["Holes"]:
                reach = HoleD / 2.0 + (SlotPlay if hl["Kind"] == "slot" else 0.0)
                if (band["Y"][0] - reach < hl["A"] < band["Y"][1] + reach and
                        band["H"][0] - HoleD / 2.0 < hl["H"] < band["H"][1] + HoleD / 2.0):
                    inBand.append("%s hole %.1f/%.1f" % (p["Name"], hl["A"], hl["H"]))
    for face, x in (("Left", S["Left"][0]), ("Right", S["Right"][0])):
        if face == "Left":
            sl = Box3(x, x + 10.0, band["Y"][0], band["Y"][1], *band["H"])
        else:
            sl = Box3(x - 10.0, x, band["Y"][0], band["Y"][1], *band["H"])
        inBand += ["%s (%.0f mm3)" % (n, Meets(sl, dd["Shape"])) for n, dd in solids.items() if Meets(sl, dd["Shape"])]
    rep.Check(not inBand, "the side seal band (Y %.1f..%.1f, h %.0f..%.0f, 10 deep on the L and R skins' inner faces, "
              "#344's hook strip) holds no fastener, spacer or other skin part (%s)"
              % (band["Y"][0], band["Y"][1], band["H"][0], band["H"][1], ", ".join(inBand) or "none"))

    # -------------------------------------------------------------- DXFs
    rep("")
    rep("Laser files (read back with tools/check_dxf.py and tools/check_nest.py)")
    os.makedirs(OutDir, exist_ok=True)
    for old in os.listdir(OutDir):
        if old.startswith(("17-1", "17-2")) and old.endswith(".dxf"):
            os.remove(os.path.join(OutDir, old))
    panelParts, files = [], []
    for p in panels:
        ext, cs = PanelContours(p)
        stem = "%s_Panel_%s" % (p["ID"], p["Name"])
        fn = DxfName(stem, 1)
        open(os.path.join(OutDir, fn), "w", encoding="ascii", newline="\n").write(Dw.DxfDoc(ext, cs))
        files.append(fn)
        panelParts.append((stem, ext, cs))
        p["Dxf"] = fn
    small = SmallParts(solids, spacers)
    for stem, ext, cs, count, _ in small:
        fn = DxfName(stem, count)
        open(os.path.join(OutDir, fn), "w", encoding="ascii", newline="\n").write(Dw.DxfDoc(ext, cs))
        files.append(fn)
    for fn in files:
        ok, text = RunQuiet(Cd.Main, os.path.join(OutDir, fn).replace("\\", "/"))
        rep.Check(ok, "check_dxf: %s" % text.replace("\n", "; "))
    # read back every panel's cuts against the interface and the layout
    for p in panels:
        polys, circles = Cd.Load(os.path.join(OutDir, p["Dxf"]))
        h0 = p["H"][0]
        found = [(A(p, u), v + h0, 2 * r) for u, v, r in circles]
        boxes = [Cd.Bbox(q) for q in polys]
        boxes3 = [(sorted((A(p, b[0]), A(p, b[2]))), (b[1] + h0, b[3] + h0)) for b in boxes]
        errs = []
        for ps in PassFor(p):
            key = "X" if p["Face"] in ("Front", "Rear") else "Y"
            if ps["Kind"] == "collar":
                if not any(abs(a[0] - ps[key][0]) < 0.01 and abs(a[1] - ps[key][1]) < 0.01 and abs(hh[0] - ps["H"][0]) < 0.01
                           and abs(hh[1] - ps["H"][1]) < 0.01 for a, hh in boxes3):
                    errs.append(ps["Name"])
            elif not any(abs(a - ps[key]) < 0.01 and abs(hh - ps["H"]) < 0.01 and abs(dd - ps["D"]) < 0.01
                         for a, hh, dd in found):
                errs.append(ps["Name"])
        if p["Name"] == "RL":
            i = E.Inlet
            if not any(abs(a[0] - i["X"][0]) < 0.01 and abs(a[1] - i["X"][1]) < 0.01 and abs(hh[0] - i["H"][0]) < 0.01 and
                       abs(hh[1] - i["H"][1]) < 0.01 for a, hh in boxes3):
                errs.append("HEPA inlet")
        for hl in p["Holes"]:
            if hl["Kind"] == "round":
                hit = any(abs(a - hl["A"]) < 0.01 and abs(hh - hl["H"]) < 0.01 and abs(dd - HoleD) < 0.01
                          for a, hh, dd in found)
            else:
                hit = any(abs((a[0] + a[1]) / 2.0 - hl["A"]) < 0.01 and abs((hh[0] + hh[1]) / 2.0 - hl["H"]) < 0.01 and
                          abs(a[1] - a[0] - (2 * SlotPlay + HoleD)) < 0.01 for a, hh in boxes3)
            if not hit:
                errs.append("hole %.1f/%.1f" % (hl["A"], hl["H"]))
        names = [ps["Name"] for ps in PassFor(p)] + (["HEPA inlet 300 x 240"] if p["Name"] == "RL" else [])
        rep.Check(not errs, "%s read back: every pass-through (%s) at the interface's position and size, and every "
                  "fastener hole where the layout puts it%s" % (p["Dxf"], ", ".join(names) or "none",
                                                                 (": missing " + ", ".join(errs)) if errs else ""))
    for fn in files:
        txt = open(os.path.join(OutDir, fn), encoding="ascii").read()
        rep.Check("TEXT" not in txt and "\n8\nCUT\n" in txt and all(
            l == "CUT" for k, l in zip(txt.split("\n")[0::2], txt.split("\n")[1::2]) if k == "8"),
            "%s: cut layer only, no text or engraving (the outer faces stay label-free)" % fn)
    sheets, unplaced = Nest(panelParts, small)
    rep.Check(not unplaced, "every cap, baffle and corner piece nests in the panels' offcuts (%s)"
              % (", ".join(unplaced) or "all placed"))
    for k, sh in enumerate(sheets):
        fn = "%s_nest_sheet%d.dxf" % (Stem, k + 1)
        open(os.path.join(OutDir, fn), "w", encoding="ascii", newline="\n").write(
            Dw.DxfDoc((SheetW, SheetH), sh["Contours"]))
        ok, text = RunQuiet(Cn.Main, os.path.join(OutDir, fn).replace("\\", "/"))
        rep.Check(ok, "check_nest: %s" % text.replace("\n", "; "))
        rep.Info("  sheet %d: %s" % (k + 1, ", ".join("%s%s" % (n, " (turned)" if r else "") for n, _, _, r in sh["Placed"])))

    # -------------------------------------------------------------- against each other, the frame and the interface
    rep("")
    rep("Parts against each other, the frame and the interface")
    names = list(solids)
    clash = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = Meets(solids[a]["Shape"], solids[b]["Shape"])
            if v:
                clash.append("%s/%s %.1f" % (a, b, v))
    rep.Check(not clash, "no two skin parts share volume (%d parts; %s)" % (len(names), ", ".join(clash[:8]) or "none"))
    clash = []
    for a in names:
        for b, s in list(refs.items()) + list(collars.items()):
            v = Meets(solids[a]["Shape"], s)
            if v:
                clash.append("%s/%s %.1f" % (a, b, v))
    deps = []
    for cl in clash:
        other = cl.split("/")[1].split()[0]
        if other.startswith("Collar_"):
            deps += ["StripLeftX"]          # the collars follow the box's entries, placed from the strip's machine X
        elif other.startswith(("Ref_Gantry_left_", "Ref_Gantry_right_")):
            deps += ["MemberBands.left/right"] if "rail2040" not in other else ["SideRails"]
        elif other.startswith("Ref_TieStrut_"):
            deps += ["PROVISIONAL"]         # the lead's pending values for #344
    # a clash with a front or back member (MEAS) or a post (DERIV) adds nothing soft: it is a FAIL
    rep.Check(not clash, "no skin part enters a gantry member, an outboard corner post, a tie strut or a collar (%s)"
              % (", ".join(clash[:8]) or "none"), deps)
    low = [n for n, dd in solids.items() if dd["Shape"].BoundBox.ZMin < Bot - 1e-6]
    high = [n for n, dd in solids.items() if dd["Shape"].BoundBox.ZMax > Top + 1e-6]
    rep.Check(not low and not high, "every part between the bench (h %.0f) and the top members' top (h %.0f) (%s)"
              % (Bot, Top, ", ".join(low + high) or "all"))
    plan = (S["PlanX"][0], S["PlanX"][1], S["PlanY"][0], S["PlanY"][1])
    outs = [n for n, dd in solids.items() if not (plan[0] - 1e-6 <= dd["Shape"].BoundBox.XMin and
                                                 dd["Shape"].BoundBox.XMax <= plan[1] + 1e-6 and
                                                 plan[2] - 1e-6 <= dd["Shape"].BoundBox.YMin and
                                                 dd["Shape"].BoundBox.YMax <= plan[3] + 1e-6)]
    rep.Check(not outs, "every part inside the skin's footprint X %.2f..%.2f, Y %.2f..%.2f (%s)"
              % (plan + (", ".join(outs) or "all",)))
    # the interface's caps and baffles against the parts made for them
    ifc = {k: v for k, v in tent.items() if k.startswith(("ChaseCap", "ChaseBaffle"))}
    for kind, ifn in (("cap", ["ChaseCap_Rear"]), ("baffle", ["ChaseBaffle_Rear"]), ("frontcap", ["ChaseCap_FrontLeft",
                                                                                                   "ChaseCap_FrontRight"])):
        env = ifc[ifn[0]]
        for extra in ifn[1:]:
            env = env.fuse(ifc[extra])
        stray = sum(dd["Shape"].cut(env).Volume for dd in solids.values() if dd["Kind"] == kind)
        rep.Check(stray < 1e-3, "the %s pieces lie inside the interface's %s (%.3f mm3 outside)" % (kind, " and ".join(ifn),
                                                                                                    stray))
    env = ifc["ChaseBaffle_CornerLeft"].fuse(ifc["ChaseBaffle_CornerRight"])
    laps = [Box3(F["OuterX"][0], F["InnerX"][0], F["OuterY"][1], F["OuterY"][1] + C, Bot, Top),
            Box3(F["InnerX"][1], F["OuterX"][1], F["OuterY"][1], F["OuterY"][1] + C, Bot, Top)]
    corners = [dd["Shape"] for dd in solids.values() if dd["Kind"] == "corner"]
    allowed = env.fuse(laps[0]).fuse(laps[1])
    stray = sum(cb.Volume - cb.common(allowed).Volume for cb in corners)
    lap = sum(cb.common(lb).Volume for cb in corners for lb in laps)
    rep.Check(stray < 1e-3, "the corner baffles lie inside the interface's ChaseBaffle_CornerLeft and Right but for their "
              "lap of one member width (%.0f) over the frame's back corner posts' rear faces (%.0f mm3 there, %.3f mm3 "
              "elsewhere)" % (M, lap, stray))
    rep.Info("deviation from the interface's solids, for the enclosure lead: the corner baffles run %.0f further inward, "
             "over the frame's back corner posts' rear faces (X %.1f..%.1f and %.1f..%.1f), so the spacer studs clamp them "
             "there and the joint laps instead of butting a post's edge; the space is the rear chase's own, inside "
             "Spacers_Rear_zone" % (M, F["OuterX"][0], F["InnerX"][0], F["InnerX"][1], F["OuterX"][1]))

    # -------------------------------------------------------------- keep-ins
    rep("")
    rep("Skin parts against the keep-ins (the interface's solids)")
    keep = {"Head_" + n: s for n, (s, _) in swept.items()}
    keep.update({"Head_" + n: s for n, (s, _, _) in obs.items()})
    keep.update({n: s for n, (s, _) in sto.items()})
    keep["SpinLid_swing"] = lid[0]
    keep["SpinLid_asbuilt"] = lid[2]["AsBuilt"]
    keep["ControlBox"] = boxS
    keep.update({"YStepper_" + n: s for n, (s, _) in steppers.items()})
    for kn, ks in keep.items():
        hits = ["%s (%.0f mm3)" % (n, Meets(ks, dd["Shape"])) for n, dd in solids.items() if Meets(ks, dd["Shape"])]
        deps = I["StripPlace"] if (kn.startswith(("Storage_", "Payload_")) or kn == "ControlBox") else list(I["FramePlace"])
        if kn.startswith("YStepper_"):
            deps = ["YStepperZone"]
        elif kn == "SpinLid_swing":
            deps = I["LidC2Deps"]
        elif kn == "SpinLid_asbuilt":
            deps = I["LidDeps"]
        elif kn.startswith("Head_") and kn[5:] in obs:
            deps = I["ObsDeps"](kn[5:])
        elif kn == "Head_mast":
            deps = deps + ["Head.MastTop"]
        rep.Check(not hits, "%s meets no skin part (%s)" % (kn, ", ".join(hits[:6]) or "none"), deps)
    for name, (sl, deps) in lids.items():
        near = sorted((sl.distToShape(dd["Shape"])[0], n) for n, dd in solids.items()
                      if sl.BoundBox.isValid() and dd["Shape"].BoundBox.isValid())
        rep.Check(near[0][0] >= E.HeadSkinClear - 1e-6, "the %s lid's swept slab stands %.1f or more from every skin part "
                  "(nearest %s; >= %.0f, HeadSkinClear)" % (name, near[0][0], near[0][1], E.HeadSkinClear), deps)
    for tier, (sl, _) in swept.items():
        dd = min((sl.distToShape(v["Shape"])[0], n) for n, v in solids.items())
        rep.Check(dd[0] >= E.HeadSkinClear - 1e-6, "Gripper-B's swept %s tier stands %.1f or more from every skin part "
                  "(nearest %s; >= %.0f)" % (tier, dd[0], dd[1], E.HeadSkinClear),
                  list(I["FramePlace"]) + (["Head.MastTop"] if tier == "mast" else []))

    # -------------------------------------------------------------- access: hand panels, lift-out
    rep("")
    rep("Access")
    groups = {}
    for n, dd in solids.items():
        groups.setdefault(dd["Group"], []).append(n)
    for p in panels:
        if p["Kind"] != "hand":
            continue
        g = groups[p["Name"]]
        screws = set(hl["Screw"] for hl in p["Holes"])
        rep.Check(screws == {"M5 thumb"}, "hand panel %s holds with knurled M5 thumb screws only, no tools (%d)"
                  % (p["Name"], len(p["Holes"])))
        n = Outward[p["Face"]]
        others = {k: solids[k]["Shape"] for k in solids if k not in g}
        others.update(refs)
        others.update(collars)
        hits = set()
        for dist in [0.5 * k for k in range(1, 41)] + [20.0 + 2.0 * k for k in range(1, 31)]:
            for k in g:
                mv = solids[k]["Shape"].copy()
                mv.translate(n * dist)
                for on, os_ in others.items():
                    if Meets(mv, os_):
                        hits.add(on)
        rep.Check(not hits, "hand panel %s comes off straight %s with its parts (%s) and meets nothing on the way (%s)"
                  % (p["Name"], {"Front": "forward (-Y)", "Rear": "back (+Y)", "Left": "out (-X)", "Right": "out (+X)"}[
                      p["Face"]], ", ".join(x for x in g if not x.startswith(p["ID"])) or "none",
                     ", ".join(sorted(hits)) or "none"), ["StripLeftX"] if any(h.startswith("Collar") for h in hits)
                  else ())
    gone = set(groups.get("FR", []) + groups.get("RR", []) + groups.get("R", []))
    hits = []
    for n, dd in solids.items():
        if n in gone:
            continue
        v = Clash(slideS, dd["Shape"])
        if v:
            hits.append("%s (%.0f mm3)" % (n, v))
    rep.Check(not hits, "box lift-out (docs/enclosure/INTERFACE.md section 13): with FR, RR and R off, the box's sweep "
              "(%s) meets no skin part left in place (%s)" % (Fmt(slideB), ", ".join(hits) or "none"),
              ["StripLeftX", "RightInnerX"])
    order = ("unplug the mains cord; free the door cable at the operator panel (S1, H1); take the two prep towers out "
             "upward through F-STO and unplug the UL and ULM beam plugs into the strip; take off RR (with its cap and "
             "baffle sections) and R; unplug the UB, LB and UR inline pairs and the gantry PE trunk, take out the two back "
             "bracket screws; take off P-PSU, P-MAINS and FR; unplug UF's and LF's inline connectors outside FR and the "
             "Mega USB at its far end; take out the two front bracket screws; lift 33 to 47.4 and slide forward under "
             "the front middle member")
    rep.Info("lift-out order with the skin in place: %s. FR, RR and R hold with thumb screws only, and their removal "
             "paths are checked above" % order)
    fl = [p for p in panels if p["Name"] == "FL"][0]
    need = E.FrontSyringeX1
    rep.Check(fl["Kind"] == "hand" and abs(fl["A"][1] + G / 2.0 - need) < 1e-6,
              "with FL off the syringe swap opening runs to X %.1f (FrontSyringeX1): no batten or mullion behind the FL|FC "
              "seam, only its edge seal, kept on FC" % need, ["SyringeHand"])

    # -------------------------------------------------------------- seals, welds, air
    rep("")
    rep("Seals and welds")
    seals = {n: dd for n, dd in solids.items() if dd["Kind"] == "seal"}
    face = sum(max(Bb(dd["Shape"])[1] - Bb(dd["Shape"])[0], Bb(dd["Shape"])[5] - Bb(dd["Shape"])[4])
               for n, dd in seals.items() if n.startswith("Seal_Face"))

    def Length(dd):
        b = Bb(dd["Shape"])
        return max(b[1] - b[0], b[3] - b[2], b[5] - b[4])
    edge = sum(Length(dd) for n, dd in seals.items() if not n.startswith("Seal_Face"))
    seamToRoom = sum(Length(dd) for n, dd in seals.items() if n.startswith(("Seal_Seam", "Seal_Corner")))
    bench = sum(Length(dd) for n, dd in seals.items() if n.startswith("Seal_Bench"))
    rep.Info("gasket tape on the front members' and posts' outer faces: %.2f m of 20 wide strip (GasketT %.1f compressed)"
             % (face / 1000.0, G))
    rep.Info("edge seals (the same tape, cut to the 3.2 edge, or a 3 mm closed-cell cord): %.2f m, of which %.2f m in the "
             "vertical seams and corners and %.2f m under the bottom edges (the bench seal)" % (edge / 1000.0,
                                                                                          seamToRoom / 1000.0,
                                                                                          bench / 1000.0))
    pl = E.Leaks["PanelSeams"][0]
    rep.Info("the interface budgets %.1f cm2 for the panel seams (ASSUMED): over the %.2f m of seams and corners that is "
             "a mean open gap of %.3f mm; the bench seal's %.1f cm2 is %.2f mm over the %.2f m perimeter"
             % (pl, seamToRoom / 1000.0, pl * 100.0 / seamToRoom, E.Leaks["BottomSeal"][0],
                E.Leaks["BottomSeal"][0] * 100.0 / (E.SkinPerimeter), E.SkinPerimeter / 1000.0))
    welds = []
    for n, dd in solids.items():
        if dd["Kind"] in ("cap", "baffle"):
            b = Bb(dd["Shape"])
            welds.append(b[1] - b[0])
    pieceJoints = sum(1 for n, dd in solids.items() if dd["Kind"] in ("cap", "baffle")) - 2 * len(RearSections(panels))
    rep.Info("solvent welds: %.2f m of cap and baffle edge to the rear panels' inner faces, and %d butt joint(s) between "
             "pieces of one section" % (sum(welds) / 1000.0, pieceJoints))
    rep.Check(all(dd["Group"] in ("fixed", "RR") for n, dd in solids.items() if dd["Kind"] in ("cap", "baffle")),
              "every cap and baffle section is welded to one rear panel and stays with it (RR's leave with RR)")
    rep.Info("the corner baffles and the front chase caps are internal dividers or the film's ledge: their joints are "
             "contact or edge-sealed, and leakage there only short-circuits a little of the HEPA air")

    # -------------------------------------------------------------- bill of materials
    rep("")
    rep("Bill of materials (1/8 in clear cast acrylic: the interface's SkinT, McMaster 8560K259)")
    nSheets = len(sheets)
    rep("  %d sheets 24 x 24 in, each trimmed to 24 x 18 in for the bed; the 24 x 6 in trims are spare" % nSheets)
    for p in panels:
        rep("  %s  1 pc   %.1f x %.1f" % (p["Dxf"], p["A"][1] - p["A"][0], p["H"][1] - p["H"][0]))
    for stem, (w, h), cs, count, _ in small:
        rep("  %s  %d pc   %.1f x %.1f" % (DxfName(stem, count), count, w, h))
    byPart = {}
    for sp in spacers:
        byPart.setdefault((sp["Part"], round(sp["L"], 3)), 0)
        byPart[(sp["Part"], round(sp["L"], 3))] += 1
    for (pid, L), n in sorted(byPart.items()):
        role = {"17-27": "Spacer_rear", "17-28": "Spacer_rear_corner", "17-29": "Spacer_side"}[pid]
        rep("  %s_%.1fmm_v01_%dpcs_stock  10 OD aluminium round bar, cut to %.3f, tapped M5 both ends" % (
            pid + "_" + role, L, n, L))
    holes = [hl for p in panels for hl in p["Holes"]]
    thumb = sum(1 for hl in holes if hl["Screw"] == "M5 thumb")
    button = len(holes) - thumb
    direct = [hl for hl in holes if "Spacer" not in hl]
    rep("  roll-in M5 T-nuts for 2020 (6 mm slot): %d (%d panel screws into members and posts, %d spacers, 4 brackets)"
        % (len(direct) + len(spacers) + 4, len(direct), len(spacers)))
    nCorner = sum(1 for sp in spacers if sp["Part"] == "17-28")
    rep("  M5 set screws as spacer studs, threadlocker on the spacer end so a spacer stays when its thumb screw comes "
        "out: %d x 12, and %d x 16 through a corner baffle" % (len(spacers) - nCorner, nCorner))
    rep("  M5 button head screws (ISO 7380), with M5 washers: %d x 12 over the front gasket, %d x 10 on posts and spacers; "
        "M5 x 10 for the 4 brackets"
        % (sum(1 for p in panels for hl in p["Holes"] if p["Face"] == "Front" and hl["Screw"] != "M5 thumb"),
           sum(1 for p in panels for hl in p["Holes"] if p["Face"] != "Front" and hl["Screw"] != "M5 thumb")))
    rep("  knurled M5 thumb screws, with M5 washers: %d x 12 (FL, FR, over the gasket), %d x 10 (RR, R)"
        % (sum(1 for p in panels for hl in p["Holes"] if p["Face"] == "Front" and hl["Screw"] == "M5 thumb"),
           sum(1 for p in panels for hl in p["Holes"] if p["Face"] != "Front" and hl["Screw"] == "M5 thumb")))
    rep("  2020 corner brackets (the box's kit): 4, under the front chase caps; VHB tape pads, 20 x 20, 4 (the caps on "
        "the brackets: no screw heads on the film's ledge)")
    rep("  closed-cell foam gasket tape, about %.1f free and %.1f compressed: %.1f m of 20 wide on the front faces, "
        "%.1f m of edge seal" % (SealFree, G, face / 1000.0, edge / 1000.0))
    rep("  acrylic solvent cement: for %.2f m of welds" % (sum(welds) / 1000.0))
    rep("  totals: %d button head and %d thumb screw positions, %d spacers" % (button, thumb, len(spacers)))

    # -------------------------------------------------------------- summary
    rep("")
    rep("Owed checks by the soft value they rest on")
    count = {}
    for _, soft in rep.OwedList:
        for s in soft:
            count[s] = count.get(s, 0) + 1
    for s, n in sorted(count.items(), key=lambda kv: -kv[1]):
        rep("  %3d  %s" % (n, s))
    rep("")
    rep("Not for cutting until the interface's owed measurements 1 to 3 are in (docs/enclosure/INTERFACE.md section 14): "
        "the storage strip's machine X (it moves FR, RR and the box's edges), draw_wiring's feet, and the Y steppers")
    rep("")
    rep("%d check(s) failed, %d owed, %d conflict(s), %d warning(s)" % (rep.Bad, rep.Owed, len(rep.ConflictList), rep.Warn))
    rep.Lines[1:1] = ["Result: %d check(s) failed, %d owed, %d conflict(s), %d warning(s)"
                      % (rep.Bad, rep.Owed, len(rep.ConflictList), rep.Warn)]
    text = "\n".join(rep.Lines) + "\n"
    open(os.path.join(OutDir, Stem + "_checks.txt"), "w", encoding="ascii", errors="replace", newline="\n").write(text)
    print(text)

    doc = FreeCAD.newDocument("EnclosureSkin")
    objs = []
    for n, dd in list(solids.items()) + [(k, dict(Shape=s)) for k, s in refs.items()]:
        o = doc.addObject("Part::Feature", n.replace("-", "_").replace(".", "_"))
        o.Label = n
        o.Shape = dd["Shape"]
        objs.append(o)
    doc.recompute()
    import Import
    Import.export(objs, os.path.join(OutDir, Stem + "_assembly.step"))
    FreeCAD.closeDocument(doc.Name)
    print("wrote %s" % OutDir)
    if rep.Bad:
        sys.exit(1)


try:
    Setup()
    Main()
except SystemExit:
    raise
except Exception:
    import traceback
    traceback.print_exc()
    sys.exit(2)                 # freecadcmd itself exits 0 after an uncaught exception
