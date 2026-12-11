# Builds the filter cartridge plate bond jig (issue 524): a printed base that centers the G90 steel plate and the
# cartridge body on one axis while the plate's bond cures, and a printed weight, filled with steel BBs, that presses
# the body onto the plate with a known force.
#
# The bond is made upside down. The plate lies face down (its ring face, the face the head's ring meets) on the base's
# flat seat ring, centred by its OD in a shallow pocket. The bare body (no collar, no filter) drops over a spigot that
# centres it by its sleeve bore, its roof and bond land down onto the plate's back face. The weight slides down the same
# spigot and rests on the body's bottom wall ring, directly over the land. While the weight is on, the plate's ring face
# lies on the seat; after release it springs back by at most the bound Check 3 reports. A relief groove under the
# plate's ID edge and the body's roof keeps squeeze-out away from the jig and leaves the roof notches open to the air
# below them.
#
# Adhesive: Loctite 5 Minute Instant Mix Epoxy (Henkel TDS rev. 2025-04-22). The README has the procedure.
#
# Run with FreeCAD's console, from the repo root:
#   freecadcmd -c "exec(open('tools/build_plate_jig.py').read())"
# Writes CAD/Filter Cartridge/Plate jig/: PlateBondJig-Base.step and PlateBondJig-Weight.step in print orientation,
# PlateBondJig.FCStd (base, weight and the bonded plate and body in place) and PlateBondJig_checks.txt.
#
# The cartridge geometry comes from tools/build_filter_cartridge.py (its P dict and Build()), printed-flange variant
# (the body of the print set), loaded without running its Main(), as tools/build_cartridge_jig.py does. No cartridge
# number is retyped here. The storage numbers Check 2 uses are read from tools/build_belt_elevator.py (TubeBore, by
# text) and CAD/15_storage_towers/15-10_Belt_elevator_v04_checks.txt (drop path and beam chords). Jig frame: z = 0 is
# the seat top, where the plate's ring face lies; z up; axis = Z. The cartridge is turned over about X and lifted so
# its plate spans z 0..PlateT. Units mm, N, s.

import math
import os
import re

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)

# ---- load the cartridge generator's parameters and builders without running its Main()
Src = open(os.path.join(Here, "build_filter_cartridge.py"), encoding="utf-8").read()
Gen = {"__file__": os.path.join(Here, "build_filter_cartridge.py")}
exec(compile(Src[:Src.rindex("\nMain()")], "build_filter_cartridge.py", "exec"), Gen)
P, Build, Annulus, GeometryErrors = (Gen[n] for n in ("P", "Build", "Annulus", "GeometryErrors"))

# ---- jig parameters (design proposals unless a comment names a source)
J = dict(
    # base
    PlateClear=0.15,       # radial, plate OD to the pocket wall: the fit's tight corner stays >= 0 (Check 2)
    BoreClear=0.17,        # radial, spigot to the body's sleeve bore
    SeatInset=1.0,         # the seat ring starts this far outside the plate's ID edge; inside it is the relief groove,
                           # under the plate's ID edge and the body's roof and notches
    SeatEdgeChamfer=0.4,   # 45 deg on the seat's inner edge
    PocketWallH=0.6,       # above the seat: below the plate's back face, so the plate lifts out with the body
    PocketWall=2.4,
    GrooveDepth=2.0,       # below the seat
    FloorT=2.0,            # under the groove
    SpigotWall=3.0,
    SpigotTop=30.0,        # z of the spigot top: guides the weight's bore over 25 mm
    SpigotChamfer=1.0,     # 45 deg lead-in
    # weight
    WeightBoreClear=0.26,  # radial, weight bore to the spigot: slides freely, and keeps the pads on the body's flat
    WeightR=61.0,          # OD 122: four fit a 256 bed
    WeightWall=2.0,        # cavity walls, inner and outer (five 0.4 mm lines: solid)
    WeightTopT=1.6,        # use-top skin (print bed side), with the fill hole
    WeightBottomT=1.6,     # least skin above the cavity's gable apex, use-bottom side
    CavityRectH=66.0,      # straight part of the cavity; a 45 deg gable closes it on the use-bottom side. Sized so the
                           # least force (loosest packing) is ForceMargin x the need (Check 4)
    PadInset=(0.25, 0.2),  # the pad ring stays this far inside the body's flat bottom ring (GrooveOD / 2 out to
                           # BodyOD / 2 - BodyChamfer), inner and outer
    PadH=1.0,
    FillHoleD=8.0,         # steel BBs (4.5 mm) pour in through it; tape over it after filling
    WeightChamfer=1.0,     # lead-in on the bore's use-bottom edge
    PrintBed=256.0,        # Bambu P1S
)

# ---- material and process data
M = dict(
    # Loctite 5 Minute Instant Mix Epoxy, Henkel TDS rev. April 22, 2025 (ref. 250221 / 250222): "Viscosity: ~ 11,000
    # cps"; "Place objects together within 40 seconds of adhesive application"; "Gel Time: 5 -7 minutes"; "Usable
    # Strength: 20 minutes"; "reaches handling strength in 1 hour"; "Full Cure Time: 24 hours"; "Tensile Shear
    # Strength: 2500 psi (17.2 N/mm2) 24-hr cure sandblasted, CRS"; "Roughen smooth surfaces for better adhesion by
    # sandblasting or sanding with emery cloth"; "Not recommended for polyethylene, polypropylene". It gives no tensile,
    # peel or clamp-pressure figure and says nothing on zinc or galvanized steel.
    EpoxyVisc=11.0e-6,     # N s / mm^2 (11 Pa s)
    EpoxyPlaceS=40.0,
    EpoxyGelS=(300.0, 420.0),
    EpoxyHandlingS=3600.0,
    EpoxyShear=17.2,       # N/mm^2 on sandblasted cold-rolled steel
    BondlineRef=0.05,      # ASSUMED reference bondline: the dose is sized to fill the land at it, and the weight must
                           # squeeze the film to it within SqueezeS
    FilmStart=0.5,         # ASSUMED film height of the dots before squeeze
    SqueezeS=60.0,
    DotD=2.2,              # the dot size the README asks for (a 2.2 mm ball each); 12 of them fill the land at BondlineRef
    DotCount=12,
    StationS=60.0,         # ASSUMED time to dose one plate, place its body and set its weight (README steps 4 to 6)
    # Bambu PETG Basic, X-Y Young's modulus: 1460 +-190 MPa (Bambu TDS V2.0, third-party copy) and 2780 +-65 MPa (the
    # PETG Matte launch table); the two published figures disagree, so the band spans both
    PetgE=(1460.0, 2780.0),
    PetgDensity=1.25,      # g/cm^3, ASSUMED typical PETG; the weight prints solid (walls and skins only)
    SteelE=200000.0,       # MPa, ASSUMED handbook value for carbon steel
    SteelG=77000.0,
    SteelDensity=7.85,
    BBPacking=(0.55, 0.64),  # ASSUMED: loose random packing in a narrow cavity to random close packing
    # Daisy PrecisionMax .177 BBs, 6000-count bottle (item 980060-444): 5.1 gr per BB in retailer listings
    # (Palmetto State Armory, The Gun Dock); stocked at Walmart, Academy, Bass Pro, Tractor Supply
    BBGrain=5.1,
    BBPerPack=6000,
    # Flatness the clamp must close, ASSUMED (nothing measured): G90 sheet as laser cut, and the body's bond land as
    # printed (it prints on the bed face: the print set's Body is flipped)
    PlateSaddle=0.2,
    BodySaddle=0.1,
    ForceMargin=1.5,       # least weight force over the need
    # tolerances for the worst-corner fits
    PrintDiaTol=0.15,      # ASSUMED: +-0.15 on a printed diameter (P1S, PETG)
    PlateDiaTol=0.127,     # SendCutSend laser cutting +-0.005 in on parts under 12 in (their FAQ, "What is your cut
                           # tolerance?")
    CoaxTol=0.05,          # ASSUMED: pocket and spigot printed in one part, coaxial within this radially
    RunoutTol=0.05,        # ASSUMED: the printed body's sleeve bore to its OD, radially (the jig locates the bore, the
                           # mask and the tubes the OD)
    StorageInsideRule=2.0, # the storage lead's rule: a beam chord stays 2 inside the body's guaranteed edge
    # the head's pusher (the worst case the head lead set until the Gripper-B designer confirms the upper step):
    # two 30 deg arc feet pushing the plate at its OD
    PushArcDeg=30.0,
)

Out = os.path.join(Root, "CAD", "Filter Cartridge", "Plate jig")
Report = []


def Log(s=""):
    print(s)
    Report.append(s)


def Cartridge():
    """The printed-flange cartridge (the print set's body) turned over into the jig frame: plate face down on z = 0.
    Returns (parts in the jig frame, levels, p)."""
    p = dict(P)
    p["PrintedFlange"] = True
    parts, lv = Build(p)
    zFace = lv["RingFace"]
    out = {}
    for n in ("Plate", "Body", "Collar", "Filter"):
        s = parts[n].copy()
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
        s.translate(V(0, 0, zFace))
        out[n] = s
    return out, lv, p


def Levels(p, lv):
    zb = p["FlangeT"] if p["PrintedFlange"] else p["ShimT"]
    bodyH = p["BodyTop"] - zb                       # body from its bottom face to its roof
    return dict(PlateTop=p["PlateT"], BodyBottom=p["PlateT"] + bodyH, BodyH=bodyH, zb=zb)


def SpigotR(p):
    return p["SleeveID"] / 2 - J["BoreClear"]


def PocketR(p):
    return p["PlateOD"] / 2 + J["PlateClear"]


def SeatR0(p):
    return p["PlateID"] / 2 + J["SeatInset"]


def FlatRing(p):
    """The body's flat bottom ring: from the bayonet grooves' outer radius to where the bottom chamfer starts."""
    return p["GrooveOD"] / 2, p["BodyOD"] / 2 - p["BodyChamfer"]


def PadR(p):
    f0, f1 = FlatRing(p)
    return f0 + J["PadInset"][0], f1 - J["PadInset"][1]


# ------------------------------------------------------------------ base
def BuildBase(p):
    rs, rp = SpigotR(p), PocketR(p)
    ro = rp + J["PocketWall"]
    zg = -J["GrooveDepth"]
    z0 = zg - J["FloorT"]
    rsi = rs - J["SpigotWall"]
    s0 = SeatR0(p)
    # one revolved profile (r, z): spigot tube, floor under the groove, seat ring, pocket wall
    c, ce = J["SpigotChamfer"], J["SeatEdgeChamfer"]
    prof = [(rsi, z0), (ro, z0), (ro, J["PocketWallH"]), (rp, J["PocketWallH"]), (rp, 0.0), (s0 + ce, 0.0),
            (s0, -ce), (s0, zg), (rs, zg), (rs, J["SpigotTop"] - c), (rs - c, J["SpigotTop"]), (rsi, J["SpigotTop"])]
    base = Revolved(prof)
    return base.removeSplitter(), dict(z0=z0, zg=zg, ro=ro, rs=rs, rsi=rsi, rp=rp)


# ------------------------------------------------------------------ weight
def WeightProfile(p, zBottom):
    """The weight's outer profile and its cavity, as (r, z) polygons in the use pose: the pad ring's underside at
    zBottom (the body's bottom face)."""
    rb = SpigotR(p) + J["WeightBoreClear"]
    R, w = J["WeightR"], J["WeightWall"]
    ra, rc = rb + w, R - w                           # cavity inner and outer radius
    g = (rc - ra) / 2                                 # 45 deg gable height
    zPadTop = zBottom + J["PadH"]                     # the weight's use-bottom face
    zCav0 = zPadTop + J["WeightBottomT"] + g          # cavity's gable eaves; the apex is g lower, mid cavity
    zCav1 = zCav0 + J["CavityRectH"]
    zTop = zCav1 + J["WeightTopT"]
    ch = J["WeightChamfer"]
    outer = [(rb + ch, zPadTop), (R, zPadTop), (R, zTop), (rb, zTop), (rb, zPadTop + ch)]
    cavity = [(ra, zCav1), (ra, zCav0), ((ra + rc) / 2, zCav0 - g), (rc, zCav0), (rc, zCav1)]
    return outer, cavity, dict(rb=rb, ra=ra, rc=rc, g=g, zPadTop=zPadTop, zCav0=zCav0, zCav1=zCav1, zTop=zTop)


def Revolved(pts):
    face = Part.Face(Part.makePolygon([V(r, 0, z) for r, z in pts] + [V(pts[0][0], 0, pts[0][1])]))
    s = face.revolve(V(0, 0, 0), V(0, 0, 1), 360)
    return Part.Solid(s) if s.ShapeType == "Shell" else s


def BuildWeight(p, zBottom):
    outer, cavity, k = WeightProfile(p, zBottom)
    w = Revolved(outer).cut(Revolved(cavity))
    r0, r1 = PadR(p)
    w = w.fuse(Annulus(r0, r1, zBottom, k["zPadTop"] + 0.01))
    hole = Part.makeCylinder(J["FillHoleD"] / 2, J["WeightTopT"] + 1.0, V((k["ra"] + k["rc"]) / 2, 0, k["zCav1"] - 0.5))
    w = w.cut(hole)
    return w.removeSplitter(), k


# ------------------------------------------------------------------ checks
def PrintPose(shape, flip):
    s = shape.copy()
    if flip:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    s.translate(V(0, 0, -s.BoundBox.ZMin))
    return s


def Overhangs(shape):
    """Worst down-facing surface off the bed, in deg from vertical (0 = a wall, 90 = a flat ceiling), sampled at the
    centroid of every triangle of every face's tessellation, so narrow faces are sampled too. FreeCAD's normalAt
    returns the outward normal with the face's orientation included. Returns (angle, z)."""
    worst, where = 0.0, None
    for f in shape.Faces:
        pts, tris = f.tessellate(0.05)
        for t in tris:
            c = (pts[t[0]] + pts[t[1]] + pts[t[2]]) * (1.0 / 3.0)
            if c.z < 1e-3:
                continue
            u, v = f.Surface.parameter(c)
            n = f.normalAt(u, v)
            if n.z >= -1e-6:
                continue
            ang = 90.0 - math.degrees(math.acos(min(1.0, -n.z)))
            if ang > worst:
                worst, where = ang, c.z
    return worst, where


def RingSaddleForce(E, G, I, Jt, R, w, n=2):
    """Least uniform ring force (N) that presses a ring with an n-wave out-of-plane saddle of amplitude w flat onto a
    flat face. A thin curved beam (bending EI, torsion GJ) under a harmonic load q cos(n theta) deflects
    w = q R^4 (n^2 + EI/GJ) / (EI n^2 (n^2 - 1)^2), which tends to the straight-beam q / (EI k^4), k = n / R, for large n.
    A uniform load p0 keeps every point in contact while p0 >= q, so F = 2 pi R q."""
    EI, GJ = E * I, G * Jt
    q = w * EI * n * n * (n * n - 1) ** 2 / (R ** 4 * (n * n + EI / GJ))
    return 2 * math.pi * R * q


def RectJ(b, t):
    """Saint-Venant torsion constant of a b x t rectangle, the usual approximation."""
    b, t = max(b, t), min(b, t)
    return b * t ** 3 / 3 * (1 - 0.63 * t / b)


def BodySection(p):
    """Out-of-plane bending I (about the radial axis through the centroid) of the body's ring section (sleeve, roof
    over the collar pocket, wall; knurls and bayonet grooves ignored), and its torsion J taken as the solid bounding
    rectangle's. Both are upper bounds, and a stiffer body needs more force to flatten, so the need is conservative.
    Returns (I, J, mean radius)."""
    zb = p["FlangeT"]
    top = p["BodyTop"]
    rects = [  # (r0, r1, z0, z1) above the cartridge bottom
        (p["SleeveID"] / 2, p["SleeveOD"] / 2, zb + p["ClampGap"], top),
        (p["SleeveOD"] / 2, p["WallID"] / 2, p["CavityTop"], top),
        (p["WallID"] / 2, p["BodyOD"] / 2, zb, top)]
    A = sum((r1 - r0) * (z1 - z0) for r0, r1, z0, z1 in rects)
    zc = sum((r1 - r0) * (z1 - z0) * (z0 + z1) / 2 for r0, r1, z0, z1 in rects) / A
    I = sum((r1 - r0) * (z1 - z0) ** 3 / 12 + (r1 - r0) * (z1 - z0) * ((z0 + z1) / 2 - zc) ** 2
            for r0, r1, z0, z1 in rects)
    Jt = RectJ(p["BodyOD"] / 2 - p["SleeveID"] / 2, top - zb)
    rm = sum((r1 - r0) * (z1 - z0) * (r0 + r1) / 2 for r0, r1, z0, z1 in rects) / A
    return I, Jt, rm


def FilmAt(F, t, h0, L, b):
    """Squeeze film height after t s under F (Stefan, a long strip of width b and length L): 1/h^2 = 1/h0^2 + 2 F t /
    (mu L b^3)."""
    return 1 / math.sqrt(1 / h0 ** 2 + 2 * F * t / (M["EpoxyVisc"] * L * b ** 3))


def Meniscus(area):
    """Leg r of a concave quarter-round fillet (area (1 - pi/4) r^2) holding area mm^2 per mm of edge."""
    return math.sqrt(area / (1 - math.pi / 4))


def StorageNumbers():
    """TubeBore from tools/build_belt_elevator.py (by text: that generator needs FreeCAD and builds the towers), and
    the drop path's nearest and the CB beam chords from its check report. Returns a dict, or raises if any is gone."""
    src = open(os.path.join(Here, "build_belt_elevator.py"), encoding="utf-8").read()
    m = re.search(r"\bTubeBore=([0-9.]+)", src)
    rep = open(os.path.join(Root, "CAD", "15_storage_towers", "15-10_Belt_elevator_v04_checks.txt"),
               encoding="utf-8", errors="replace").read()
    d = re.search(r"drop path \(r [0-9.]+,.*?nearest ([0-9.]+)", rep)
    ch = re.findall(r"chord ([0-9.]+) from the axis, inside the cartridge body \(r ([0-9.]+) less the stack's ([0-9.]+)",
                    rep)
    if not (m and d and ch):
        raise RuntimeError("storage numbers not found (TubeBore %s, drop path %s, chords %d)" % (bool(m), bool(d), len(ch)))
    return dict(TubeBore=float(m.group(1)), Drop=float(d.group(1)), Chords=[float(c[0]) for c in ch],
                ChordBodyR=float(ch[0][1]), ChordPlay=float(ch[0][2]))


def Check(base, bk, weight, wk, cart, lv, L, p):
    bad = 0
    plate, body = cart["Plate"], cart["Body"]
    landIn, landOut = p["PlateID"] / 2, p["BodyOD"] / 2
    Log("Cartridge (from tools/build_filter_cartridge.py, printed flange): plate ID %.1f / OD %.1f x %.3f; body OD %.1f, "
        "sleeve bore %.1f, body height %.2f (BodyTop %.1f less the %.1f flange); bond land r %.2f..%.2f" % (
            p["PlateID"], p["PlateOD"], p["PlateT"], p["BodyOD"], p["SleeveID"], L["BodyH"], p["BodyTop"], L["zb"],
            landIn, landOut))
    Log("Jig frame: seat top z 0 = the plate's ring face; plate z 0..%.3f; body z %.3f..%.3f (its bottom face up)" % (
        L["PlateTop"], L["PlateTop"], L["BodyBottom"]))
    for name, s in (("base", base), ("weight", weight)):
        err = GeometryErrors(s)
        ok = len(s.Solids) == 1 and s.isValid() and not err
        Log("  %s: %d solid, valid %s, self-check %s" % (name, len(s.Solids), s.isValid(), "ok" if not err else err[:120]))
        bad += not ok

    # 1. nothing overlaps a cartridge part; the plate rests on the seat, the weight on the body
    Log("1. Overlaps and contacts (assembled, nominal, no bondline):")
    for jn, js in (("base", base), ("weight", weight)):
        for cn in ("Plate", "Body"):
            ov = js.common(cart[cn]).Volume
            Log("  %-6s / %-5s overlap %.4f mm^3, nearest %.3f" % (jn, cn.lower(), ov, js.distToShape(cart[cn])[0]))
            bad += ov > 1e-3
    ovBW = base.common(weight).Volume
    Log("  base / weight overlap %.4f, nearest %.3f" % (ovBW, base.distToShape(weight)[0]))
    bad += ovBW > 1e-3
    pl = plate.copy()
    pl.translate(V(0, 0, -0.05))
    w2 = weight.copy()
    w2.translate(V(0, 0, -0.05))
    cPlate, cWeight = pl.common(base).Volume, w2.common(body).Volume
    Log("  control: plate 0.05 lower overlaps the seat %.3f, weight 0.05 lower overlaps the body %.3f (both must be > 0: "
        "each rests where it should)" % (cPlate, cWeight))
    bad += cPlate <= 0 or cWeight <= 0
    dSpig = base.distToShape(body)[0]
    wall = base.common(Annulus(p["PlateOD"] / 2, bk["ro"] + 1.0, 0.01, J["PocketWallH"] + 1.0))
    dWall = wall.distToShape(plate)[0]
    Log("  measured: body to the base %.3f (the spigot; BoreClear %.2f); plate edge to the pocket wall %.3f "
        "(PlateClear %.2f)" % (dSpig, J["BoreClear"], dWall, J["PlateClear"]))
    bad += abs(dSpig - J["BoreClear"]) > 0.01 or abs(dWall - J["PlateClear"]) > 0.01

    # 2. fits at the worst tolerance corners (no RSS), and what the off-centre plate does in service
    t, tp = M["PrintDiaTol"] / 2, M["PlateDiaTol"] / 2
    cx, ro_ = M["CoaxTol"], M["RunoutTol"]
    plateTight, plateLoose = J["PlateClear"] - t - tp, J["PlateClear"] + t + tp
    boreTight, boreLoose = J["BoreClear"] - 2 * t, J["BoreClear"] + 2 * t
    wBoreTight = J["WeightBoreClear"] - 2 * t
    ecc = plateLoose + boreLoose + cx + ro_
    Log("2. Fits (radial; printed diameters +-%.2f ASSUMED, plate +-%.3f SendCutSend; no tape or film in any fit):" % (
        M["PrintDiaTol"], M["PlateDiaTol"]))
    Log("  plate in the pocket: nominal %.3f, tight corner %.3f, loose corner %.3f" % (J["PlateClear"], plateTight, plateLoose))
    Log("  body bore on the spigot: nominal %.3f, tight corner %.3f, loose corner %.3f" % (J["BoreClear"], boreTight, boreLoose))
    Log("  weight bore on the spigot: nominal %.3f, tight corner %.3f" % (J["WeightBoreClear"], wBoreTight))
    bad += plateTight < 0 or boreTight < 0 or wBoreTight < 0.1
    Log("  STATED LIMIT e, the plate's centring error on the body's OD, worst corner: %.3f = plate loose %.3f + body bore "
        "loose %.3f + pocket-to-spigot coaxiality %.2f (ASSUMED) + body bore-to-OD runout %.2f (ASSUMED)" % (
            ecc, plateLoose, boreLoose, cx, ro_))
    S = StorageNumbers()
    tubePlay = (S["TubeBore"] - p["PlateOD"]) / 2
    chordEdge = S["ChordBodyR"] - S["ChordPlay"]
    Log("  with e, the storage margins (the storage lead's limits, from main's 15-10 report and TubeBore %.1f):" % S["TubeBore"])
    Log("    C and D tube: plate play %.2f - e = %.2f (must be > 0)" % (tubePlay, tubePlay - ecc))
    Log("    D's drop path: nearest %.2f - e = %.2f (must be > 0)" % (S["Drop"], S["Drop"] - ecc))
    for c in S["Chords"]:
        Log("    CB beam chord %.2f from the axis, inside the body's guaranteed edge r %.2f less the stack's %.2f less e "
            "less %.1f = %.2f (must be <=)" % (c, S["ChordBodyR"], S["ChordPlay"], M["StorageInsideRule"],
                                               chordEdge - ecc - M["StorageInsideRule"]))
        bad += c > chordEdge - ecc - M["StorageInsideRule"]
    bad += tubePlay - ecc <= 0 or S["Drop"] - ecc <= 0
    magIn = (P["StrongMagR"] - P["StrongMagD"] / 2) - P["PlateID"] / 2
    float_ = (P["FrameID"] - P["BodyOD"]) / 2
    Log("  information: the head reference ring's pick magnets (r %.1f..%.1f, not Gripper-B's) keep %.2f to the plate's "
        "ID edge; e plus the body's %.2f float in the mask bore is %.2f, so an inner magnet edge can overrun the plate's ID "
        "by %.2f on a worst-corner part" % (P["StrongMagR"] - P["StrongMagD"] / 2, P["StrongMagR"] + P["StrongMagD"] / 2,
                                           magIn, float_, ecc + float_, max(0.0, ecc + float_ - magIn)))

    # 3. the plate's seat and flatness under the weight
    r0, r1 = PadR(p)
    f0, f1 = FlatRing(p)
    seatFlat = SeatR0(p) + J["SeatEdgeChamfer"]
    Log("3. Seat and load path:")
    Log("  seat ring flat r %.2f..%.2f under the plate; bond land r %.2f..%.2f; weight pads r %.2f..%.2f on the body's "
        "flat bottom ring r %.2f..%.2f, which stands on the land: pads -> wall -> land -> plate -> seat in one column" % (
            seatFlat, PocketR(p), landIn, landOut, r0, r1, f0, f1))
    bad += r0 < max(seatFlat, landIn) or r1 > min(landOut, f1)
    off = wk["offset"]
    Log("  pads stay on the flat ring with the weight and body off centre by %.3f (weight bore loose + body bore loose): "
        "pads r %.2f..%.2f against %.2f..%.2f, at least %.2f of pad width on the flat" % (
            off, r0 - off, r1 + off, f0, f1, min(r1 - off, f1) - max(r0 - off, f0)))
    bad += (r1 - off) <= f0 + 0.2 or (r0 + off) >= f1 - 0.2

    # 4. clamp force against the need
    Ep = M["PetgE"][1]                               # stiffer body: more force to flatten (conservative)
    Ib, Jb, rb = BodySection(p)
    bw = (p["PlateOD"] - p["PlateID"]) / 2
    Ipl, Jpl = bw * p["PlateT"] ** 3 / 12, RectJ(bw, p["PlateT"])
    rpl = (p["PlateOD"] + p["PlateID"]) / 4
    fPlate = RingSaddleForce(M["SteelE"], M["SteelG"], Ipl, Jpl, rpl, M["PlateSaddle"])
    fBody = RingSaddleForce(Ep, Ep / 2.7, Ib, Jb, rb, M["BodySaddle"])
    landW = landOut - landIn
    landL = 2 * math.pi * (landIn + landOut) / 2
    href, h0, ts = M["BondlineRef"], M["FilmStart"], M["SqueezeS"]
    fSq = M["EpoxyVisc"] * landL * landW ** 3 * (1 / href ** 2 - 1 / h0 ** 2) / (2 * ts)
    need = fPlate + fBody + fSq
    g = 9.81e-3                                      # N per g
    shell = weight.Volume / 1000 * M["PetgDensity"]
    cav = wk["cavity"] / 1000
    bb = [cav * M["SteelDensity"] * k for k in M["BBPacking"]]
    fMin, fMax = (shell + bb[0]) * g, (shell + bb[1]) * g
    gate = M["ForceMargin"] * need / g / 1000
    landA = math.pi * (landOut ** 2 - landIn ** 2)
    bbG = M["BBGrain"] * 0.06479891
    packKg = M["BBPerPack"] * bbG / 1000
    Log("4. Clamp force (dead weight, steel BBs in a printed PETG shell):")
    Log("  weight: shell %.0f g (solid) + BBs %.0f..%.0f g (cavity %.1f cm^3 x steel %.2f x packing %.2f..%.2f) = "
        "%.0f..%.0f g: %.2f..%.2f N, %.4f..%.4f MPa on the %.0f mm^2 land" % (
            shell, bb[0], bb[1], cav, M["SteelDensity"], M["BBPacking"][0], M["BBPacking"][1], shell + bb[0],
            shell + bb[1], fMin, fMax, fMin / landA, fMax / landA, landA))
    Log("  need: %.2f N = flatten a %.2f saddle in the plate (ring, steel) %.2f + a %.2f saddle in the body (ring, E %.0f, "
        "J of the solid section) %.2f + squeeze the epoxy from %.2f to %.2f in %.0f s %.2f (%.0f Pa s, land %.2f wide x "
        "%.0f long)" % (need, M["PlateSaddle"], fPlate, M["BodySaddle"], Ep, fBody, h0, href, ts, fSq,
                        M["EpoxyVisc"] * 1e6, landW, landL))
    Log("  least force / need = %.2f (must be >= %.1f); the body's own weight adds to it and is not counted" % (
        fMin / need, M["ForceMargin"]))
    bad += fMin < M["ForceMargin"] * need
    Log("  fill gate for the README: a filled weight must weigh %.3f kg or more (%.1f x the need); a full fill at the "
        "loosest packing gives %.3f kg" % (gate, M["ForceMargin"], (shell + bb[0]) / 1000))
    bad += (shell + bb[0]) / 1000 < gate
    Log("  BBs: Daisy PrecisionMax .177, %d per bottle at %.1f gr = %.3f g each, %.2f kg per bottle; one weight takes "
        "%.2f..%.2f kg, four take %.2f..%.2f kg: buy %d bottles" % (
            M["BBPerPack"], M["BBGrain"], bbG, packKg, bb[0] / 1000, bb[1] / 1000, 4 * bb[0] / 1000, 4 * bb[1] / 1000,
            math.ceil(4 * bb[1] / 1000 / packKg)))
    kPl, kBo = fPlate / M["PlateSaddle"], fBody / M["BodySaddle"]
    Log("  springback after release, upper bound (plate and body as separate rings, no composite action): the plate's "
        "%.2f saddle returns to %.3f; the jig holds it %.0f min (handling strength, TDS) before release" % (
            M["PlateSaddle"], M["PlateSaddle"] * kPl / (kPl + kBo), M["EpoxyHandlingS"] / 60))

    # 5. adhesive: dose, film, squeeze-out, working time
    dotV = M["DotCount"] * math.pi * M["DotD"] ** 3 / 6
    hGel = FilmAt(fMax, M["EpoxyGelS"][0], h0, landL, landW)
    h60 = FilmAt(fMin, ts, h0, landL, landW)
    Log("5. Adhesive (Loctite 5 Minute Instant Mix Epoxy):")
    Log("  dose: %d dots of %.1f = %.0f mm^3 (%.3f mL); the land at %.2f takes %.0f mm^3" % (
        M["DotCount"], M["DotD"], dotV, dotV / 1000, href, landA * href))
    Log("  film (Stefan): %.3f after %.0f s at the least force, %.3f at the gel time under the most force. Nothing "
        "spaces the joint: the film keeps thinning until it gels or the land's high spots touch the plate (bench item)" % (
            h60, ts, hGel))
    notch = landIn - math.hypot(p["RoofNotchR"][1], p["RoofNotchWidth"] / 2)
    gap = (lv["CartridgeBottom"] + p["BodyTop"]) - lv["FrameTop"]
    for k, lab in ((1.0, "as asked"), (2.0, "twice the dose")):
        e = k * dotV - landA * hGel
        rIn = Meniscus(e / 2 / (2 * math.pi * landIn))
        rOut = Meniscus(e / 2 / (2 * math.pi * landOut))
        Log("  %s: excess %.0f mm^3 over the film at gel, half each way, concave fillets: r %.2f at the plate's ID edge "
            "(the roof notches' corners are %.2f further in); r %.2f at the land's outer edge, which in service hangs %.2f "
            "above the mask frame's top (FrameTop), leaving %.2f (the dose as asked must leave >= 0.3)" % (
                lab, e, rIn, notch, rOut, gap, gap - rOut))
        if k == 1.0:
            bad += rIn >= notch or gap - rOut < 0.3
        else:                                        # an overdose: the README's swab step takes the outer bead off
            bad += rIn >= notch
            Log("    (an outer bead this size is what the README's swab step removes; the gate is the dose as asked)")
    dRelief = base.distToShape(Part.Vertex(V(landIn, 0, L["PlateTop"])))[0]
    Log("  the land's inner edge (r %.1f, z %.3f) is %.2f from the nearest jig face (relief groove %.1f deep below the "
        "seat, r %.2f..%.2f)" % (landIn, L["PlateTop"], dRelief, J["GrooveDepth"], SpigotR(p), SeatR0(p)))
    bad += dRelief < 1.0
    n = int(M["EpoxyGelS"][0] // M["StationS"])
    Log("  working time: the TDS's 40 s runs per joint, from the dots to the body; the batch must close within the gel "
        "time, %.0f s at least. At %.0f s per station that is %d stations per mix (the jig set is 4)" % (
            M["EpoxyGelS"][0], M["StationS"], n))
    bad += n < 4

    # 6. print: bed, orientation, overhangs
    Log("6. Print (Bambu P1S %.0f bed, no supports, PETG):" % J["PrintBed"])
    for name, s, flip in (("base", base, False), ("weight", weight, True)):
        q = PrintPose(s, flip)
        bb_ = q.BoundBox
        ang, z = Overhangs(q)
        four = 2 * max(bb_.XLength, bb_.YLength) + 5.0
        Log("  %-6s %s: %.1f x %.1f x %.1f; four per plate %s (%.0f with 5 gaps); worst down-facing surface off the bed "
            "%.1f deg from vertical%s (limit 45.0)" % (
                name, "upside down" if flip else "as used", bb_.XLength, bb_.YLength, bb_.ZLength,
                "yes" if four <= J["PrintBed"] else "no", four, ang, "" if z is None else " at z %.2f" % z))
        bad += max(bb_.XLength, bb_.YLength) > J["PrintBed"] or ang > 45.0 + 1e-3
    for name, s in (("weight printed as used", weight), ("base printed upside down", base)):
        ang, _ = Overhangs(PrintPose(s, name.startswith("base")))
        Log("  control: the %s shows a %.1f deg ceiling (must be > 45: the check sees it)" % (name, ang))
        bad += ang <= 45.0

    # 7. the service load on the bond (reported, not designed here)
    vBody = cart["Body"].Volume + cart["Collar"].Volume + cart["Filter"].Volume
    hang = vBody / 1000 * M["PetgDensity"] * g
    rf = p["PlateOD"] / 2
    rc = (landIn + landOut) / 2
    kPeel = 6 * (rf - rc) / landW ** 2 - 1 / landW
    s = math.radians(M["PushArcDeg"]) * rf
    Log("7. Service (information for the storage and head leads; the jig does not change it):")
    Log("  the bond is the only path between plate and body: the pick magnets hold the plate, and the body, collar and "
        "filter hang from the land (about %.2f N at rest, PETG assumed); land %.0f mm^2, plate overhang %.2f" % (
            hang, landA, rf - landOut))
    Log("  pusher on the overhang (the head lead's worst case: two %.0f deg arc feet at r %.1f, the body held below): the "
        "plate levers about the land's outer edge r %.2f and lifts its inner edge r %.2f. Rigid plate on a linear bond "
        "over the %.2f land: tension at r %.2f = F / s x (6 (r_f - r_c) / b^2 - 1 / b) = %.3f x F / s MPa, s = %.1f "
        "mm of foot arc" % (M["PushArcDeg"], rf, landOut, landIn, landW, landIn, kPeel, s))
    Log("  so each 1 MPa the joint takes in tension allows %.1f N per foot. The TDS gives no tensile or peel strength "
        "(only %.1f N/mm^2 lap shear on steel) and the printed body is the other adherend: the cap per foot is UNKNOWN. "
        "The rigid-plate model understates the edge peak (a thin plate on a compliant bond concentrates it)" % (
            s / kPeel, M["EpoxyShear"]))
    Log("Checks failing: %d" % bad)
    return bad


def Export(name, shape, flip):
    s = PrintPose(shape, flip)
    path = os.path.join(Out, name)
    s.exportStep(path)
    back = Part.read(path)
    if GeometryErrors(back) or len(back.Solids) != 1 or abs(back.Volume - s.Volume) > 1e-3 * s.Volume:
        raise RuntimeError("%s fails after STEP round trip" % path)
    bb = s.BoundBox
    Log("  wrote %s: %.1f x %.1f x %.2f mm, re-import ok" % (name, bb.XLength, bb.YLength, bb.ZLength))


def Main():
    cart, lv, p = Cartridge()
    L = Levels(p, lv)
    base, bk = BuildBase(p)
    weight, wk = BuildWeight(p, L["BodyBottom"])
    t = M["PrintDiaTol"] / 2
    wk["offset"] = (J["WeightBoreClear"] + 2 * t) + (J["BoreClear"] + 2 * t)
    _, cavity, _ = WeightProfile(p, L["BodyBottom"])
    wk["cavity"] = Revolved(cavity).Volume
    Log("Plate bond jig (issue 524), generated by tools/build_plate_jig.py")
    Log("Base: OD %.1f, seat z 0, groove floor z %.1f, bottom z %.1f, spigot r %.2f to z %.1f; weight: OD %.1f, bore r %.2f, "
        "z %.3f..%.2f" % (2 * bk["ro"], bk["zg"], bk["z0"], bk["rs"], J["SpigotTop"], 2 * J["WeightR"], wk["rb"],
                          L["BodyBottom"], wk["zTop"]))
    bad = Check(base, bk, weight, wk, cart, lv, L, p)
    os.makedirs(Out, exist_ok=True)
    for old in os.listdir(Out):                        # a renamed or retired export must not linger
        if old.endswith(".step"):
            os.remove(os.path.join(Out, old))
    if not bad:
        Log("Exports (print orientation):")
        Export("PlateBondJig-Base.step", base, False)
        Export("PlateBondJig-Weight.step", weight, True)
        doc = FreeCAD.newDocument("PlateBondJig")
        for n, s in (("Base", base), ("Weight", weight), ("Plate", cart["Plate"]), ("Body", cart["Body"])):
            doc.addObject("Part::Feature", n).Shape = s
        doc.recompute()
        fc = os.path.join(Out, "PlateBondJig.FCStd")
        doc.saveAs(fc)
        FreeCAD.closeDocument(doc.Name)
        Log("  saved PlateBondJig.FCStd (base, weight, plate and body as bonded)")
    with open(os.path.join(Out, "PlateBondJig_checks.txt"), "w", encoding="ascii", errors="replace", newline="\n") as f:
        f.write("\n".join(Report) + "\n")
    if bad:
        raise SystemExit("plate bond jig checks failed")


Main()
