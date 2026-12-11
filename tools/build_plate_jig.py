# Builds the filter cartridge plate bond jig (issue 524): a printed base that centers the G90 steel plate and the
# cartridge body on one axis while the plate's bond cures, and a printed weight, filled with steel BBs, that presses
# the body onto the plate with a known force.
#
# The bond is made upside down. The plate lies face down (its ring face, the face the head's ring meets) on the base's
# flat seat ring, centred by its OD in a shallow pocket. The bare body (no collar, no filter) drops over a spigot that
# centres it by its sleeve bore, its roof and bond land down onto the plate's back face. The weight slides down the same
# spigot and rests on the body's bottom wall ring, directly over the land. The plate's ring face thus takes the seat's
# flatness, and the adhesive takes up the printed land's unflatness. A relief groove under the plate's ID edge and the
# body's roof keeps squeeze-out away from every jig face and the roof notches open to the air below them.
#
# Adhesive: Loctite 5 Minute Instant Mix Epoxy (Henkel TDS rev. 2025-04-22). The README has the procedure.
#
# Run with FreeCAD's console:  freecadcmd tools/build_plate_jig.py
# Writes CAD/Filter Cartridge/Plate jig/: PlateBondJig-Base.step and PlateBondJig-Weight.step in print orientation,
# PlateBondJig.FCStd (base, weight and the bonded plate and body in place) and PlateBondJig_checks.txt.
#
# The cartridge geometry comes from tools/build_filter_cartridge.py (its P dict and Build()), printed-flange variant
# (the body of the print set), loaded without running its Main(), as tools/build_cartridge_jig.py does. No cartridge
# number is retyped here. Jig frame: z = 0 is the seat top, where the plate's ring face lies; z up; axis = Z. The
# cartridge is turned over about X and lifted so its plate spans z 0..PlateT. Units mm, N, s.

import math
import os

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))

# ---- load the cartridge generator's parameters and builders without running its Main()
Src = open(os.path.join(Here, "build_filter_cartridge.py"), encoding="utf-8").read()
Gen = {"__file__": os.path.join(Here, "build_filter_cartridge.py")}
exec(compile(Src[:Src.rindex("\nMain()")], "build_filter_cartridge.py", "exec"), Gen)
P, Build, Annulus, GeometryErrors = (Gen[n] for n in ("P", "Build", "Annulus", "GeometryErrors"))

# ---- jig parameters (design proposals unless a comment names a source)
J = dict(
    # base
    PlateClear=0.15,       # radial, plate OD to the pocket wall: the fit's tight corner stays >= 0 (Fits)
    BoreClear=0.17,        # radial, spigot to the body's sleeve bore
    SeatR0=47.0,           # the seat ring supports the plate face from here out to the pocket wall; inside it is the
                           # relief groove, under the plate's ID edge (r 46) and the body's roof and notches
    SeatEdgeChamfer=0.4,   # 45 deg on the seat's inner edge
    PocketWallH=0.6,       # above the seat: below the plate's back face, so the plate lifts out with the body
    PocketWall=2.4,
    GrooveDepth=2.0,       # below the seat
    FloorT=2.0,            # under the groove
    SpigotWall=3.0,
    SpigotTop=30.0,        # z of the spigot top: guides the weight's bore over 25 mm
    SpigotChamfer=1.0,     # 45 deg lead-in
    # weight
    WeightBoreClear=0.4,   # radial, weight bore to the spigot: slides freely
    WeightR=61.0,          # OD 122: four fit a 256 bed
    WeightWall=2.0,        # cavity walls, inner and outer
    WeightTopT=1.6,        # use-top skin (print bed side), with the fill hole
    WeightBottomT=1.6,     # least skin above the cavity's gable apex, use-bottom side
    CavityRectH=62.0,      # straight part of the cavity; a 45 deg gable closes it on the use-bottom side. Sized so the
                           # least force (loosest packing) is ForceMargin x the need (Check 4)
    PadR=(48.4, 49.2),     # pad ring on the body's bottom wall ring (flat from GrooveOD / 2 to BodyOD / 2 - BodyChamfer)
    PadH=1.0,
    FillHoleD=8.0,         # steel BBs (4.5 mm) pour in through it; tape over it after filling
    FillHoleR=49.6,
    WeightChamfer=1.0,     # lead-in on the bore's use-bottom edge
    PrintBed=256.0,        # Bambu P1S
)

# ---- material and process data
M = dict(
    # Loctite 5 Minute Instant Mix Epoxy, Henkel TDS rev. April 22, 2025 (ref. 250221 / 250222): "Viscosity: ~ 11,000
    # cps"; "Place objects together within 40 seconds of adhesive application"; "Gel Time: 5 -7 minutes"; "Usable
    # Strength: 20 minutes"; "Full Cure Time: 24 hours"; "Tensile Shear Strength: 2500 psi (17.2 N/mm2) 24-hr cure
    # sandblasted, CRS"; "Not recommended for polyethylene, polypropylene"
    EpoxyVisc=11.0e-6,     # N s / mm^2 (11 Pa s)
    EpoxyPlaceS=40.0,
    EpoxyGelS=(300.0, 420.0),
    EpoxyUsableS=1200.0,
    EpoxyShear=17.2,       # N/mm^2 on sandblasted cold-rolled steel; the printed body is the weaker side here
    BondlineTarget=0.05,   # ASSUMED target: the ring face rises by the bondline
    FilmStart=0.5,         # ASSUMED film height of the dots before squeeze
    SqueezeS=60.0,         # squeeze to the target within this, well inside the gel time
    DotD=2.5,              # ASSUMED dot size the README asks for (a 2.5 mm ball each)
    DotCount=12,
    # Bambu PETG Basic, X-Y Young's modulus: 1460 +-190 MPa (Bambu TDS V2.0, third-party copy) and 2780 +-65 MPa (the
    # PETG Matte launch table); the two published figures disagree, so the band spans both
    PetgE=(1460.0, 2780.0),
    PetgDensity=1.25,      # g/cm^3, ASSUMED typical PETG
    SteelE=200000.0,       # MPa, ASSUMED handbook value for carbon steel
    SteelG=77000.0,
    SteelDensity=7.85,
    BBPacking=(0.55, 0.64),  # ASSUMED: loose random packing in a narrow cavity to random close packing
    # Flatness the clamp must close, ASSUMED (nothing measured): G90 sheet as laser cut, and the body's bond land as
    # printed (it prints on the bed face, PrintSet's Body is flipped)
    PlateSaddle=0.2,
    BodySaddle=0.1,
    ForceMargin=1.5,       # least weight force over the need
    # tolerances for the worst-corner fits
    PrintDiaTol=0.15,      # ASSUMED: +-0.15 on a printed diameter (P1S, PETG)
    PlateDiaTol=0.127,     # SendCutSend laser cutting +-0.005 in on parts under 12 in (their FAQ, "What is your cut
                           # tolerance?")
    CoaxTol=0.05,          # ASSUMED: pocket and spigot printed in one part, coaxial within this radially
    BodyHTol=0.10,         # ASSUMED: printed body height
)

Out = os.path.join(os.path.dirname(Here), "CAD", "Filter Cartridge", "Plate jig")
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


# ------------------------------------------------------------------ base
def BuildBase(p):
    rs, rp = SpigotR(p), PocketR(p)
    ro = rp + J["PocketWall"]
    zg = -J["GrooveDepth"]
    z0 = zg - J["FloorT"]
    rsi = rs - J["SpigotWall"]
    # one revolved profile (r, z): spigot tube, floor under the groove, seat ring, pocket wall
    c, ce = J["SpigotChamfer"], J["SeatEdgeChamfer"]
    prof = [(rsi, z0), (ro, z0), (ro, J["PocketWallH"]), (rp, J["PocketWallH"]), (rp, 0.0), (J["SeatR0"] + ce, 0.0),
            (J["SeatR0"], -ce), (J["SeatR0"], zg), (rs, zg), (rs, J["SpigotTop"] - c), (rs - c, J["SpigotTop"]),
            (rsi, J["SpigotTop"])]
    face = Part.Face(Part.makePolygon([V(r, 0, z) for r, z in prof] + [V(prof[0][0], 0, prof[0][1])]))
    base = face.revolve(V(0, 0, 0), V(0, 0, 1), 360)
    base = Part.Solid(base) if base.ShapeType == "Shell" else base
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
    r0, r1 = J["PadR"]
    w = w.fuse(Annulus(r0, r1, zBottom, k["zPadTop"] + 0.01))
    hole = Part.makeCylinder(J["FillHoleD"] / 2, J["WeightTopT"] + 1.0, V(J["FillHoleR"], 0, k["zCav1"] - 0.5))
    w = w.cut(hole)
    return w.removeSplitter(), k


# ------------------------------------------------------------------ checks
def PrintPose(shape, flip):
    s = shape.copy()
    if flip:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    s.translate(V(0, 0, -s.BoundBox.ZMin))
    return s


def Overhangs(shape, limitDeg=45.0):
    """Down-facing surface steeper than limitDeg from vertical and not on the bed: sampled on a 5 x 5 grid of every
    face. Returns (worst angle from vertical of any down-facing sample off the bed, its z)."""
    worst, where = 0.0, None
    for f in shape.Faces:
        u0, u1, v0, v1 = f.ParameterRange
        for i in range(5):
            for j in range(5):
                u = u0 + (u1 - u0) * (i + 0.5) / 5
                v = v0 + (v1 - v0) * (j + 0.5) / 5
                pt = f.valueAt(u, v)
                if not f.isInside(pt, 1e-6, True):
                    continue
                n = f.normalAt(u, v)                 # FreeCAD returns it outward, orientation included
                if n.z >= -1e-6 or pt.z < 1e-3:
                    continue
                ang = 90.0 - math.degrees(math.acos(min(1.0, -n.z)))   # 0 = vertical wall, 90 = flat ceiling
                if ang > worst:
                    worst, where = ang, pt.z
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
    """Saint-Venant torsion constant of a b x t rectangle (b >= t), the usual approximation."""
    b, t = max(b, t), min(b, t)
    return b * t ** 3 / 3 * (1 - 0.63 * t / b)


def BodySection(p):
    """Out-of-plane bending I (about the radial axis through the centroid) and torsion J of the body's ring section:
    sleeve, roof over the collar pocket, and wall, as rectangles (knurls and bayonet grooves ignored: this
    overestimates the stiffness, so the force need is conservative)."""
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
    Jt = sum(RectJ(r1 - r0, z1 - z0) for r0, r1, z0, z1 in rects)
    rm = sum((r1 - r0) * (z1 - z0) * (r0 + r1) / 2 for r0, r1, z0, z1 in rects) / A
    return I, Jt, rm


def Check(base, bk, weight, wk, cart, lv, L, p):
    bad = 0
    plate, body = cart["Plate"], cart["Body"]
    Log("Cartridge (from tools/build_filter_cartridge.py, printed flange): plate ID %.1f / OD %.1f x %.3f; body OD %.1f, "
        "sleeve bore %.1f, body height %.2f (BodyTop %.1f less the %.1f flange); bond land r %.2f..%.2f" % (
            p["PlateID"], p["PlateOD"], p["PlateT"], p["BodyOD"], p["SleeveID"], L["BodyH"], p["BodyTop"], L["zb"],
            p["PlateID"] / 2, p["BodyOD"] / 2))
    Log("Jig frame: seat top z 0 = the plate's ring face; plate z 0..%.3f; body z %.3f..%.3f (its bottom face up)" % (
        L["PlateTop"], L["PlateTop"], L["BodyBottom"]))
    for name, s in (("base", base), ("weight", weight)):
        err = GeometryErrors(s)
        ok = len(s.Solids) == 1 and s.isValid() and not err
        Log("  %s: %d solid, valid %s, self-check %s" % (name, len(s.Solids), s.isValid(), "ok" if not err else err[:120]))
        bad += not ok

    # 1. nothing overlaps a cartridge part; the plate rests on the seat, the weight on the body
    Log("Overlaps and contacts (assembled, nominal, no bondline):")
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
    dWall = base.distToShape(plate)[0]
    Log("  body to the base %.3f (the spigot, BoreClear %.2f); plate edge to the pocket wall: radial %.3f (PlateClear)" % (
        dSpig, J["BoreClear"], PocketR(p) - p["PlateOD"] / 2))
    bad += abs(dSpig - J["BoreClear"]) > 0.01 or dWall > 1e-3

    # 2. fits at the worst tolerance corners (no RSS)
    t, tp, cx = M["PrintDiaTol"] / 2, M["PlateDiaTol"] / 2, M["CoaxTol"]
    plateTight = J["PlateClear"] - t - tp           # pocket printed small, plate cut large
    plateLoose = J["PlateClear"] + t + tp
    boreTight = J["BoreClear"] - t - t              # spigot printed large, body bore printed small
    boreLoose = J["BoreClear"] + t + t
    wBoreTight = J["WeightBoreClear"] - t - t
    ecc = plateLoose + boreLoose + cx
    Log("Fits (radial; printed diameters +-%.2f ASSUMED, plate +-%.3f SendCutSend, pocket-to-spigot coaxiality %.2f ASSUMED):"
        % (M["PrintDiaTol"], M["PlateDiaTol"], cx))
    Log("  plate in the pocket: nominal %.3f, tight corner %.3f, loose corner %.3f" % (J["PlateClear"], plateTight, plateLoose))
    Log("  body bore on the spigot: nominal %.3f, tight corner %.3f, loose corner %.3f" % (J["BoreClear"], boreTight, boreLoose))
    Log("  weight bore on the spigot: nominal %.3f, tight corner %.3f" % (J["WeightBoreClear"], wBoreTight))
    bad += plateTight < 0 or boreTight < 0 or wBoreTight < 0.1
    # what an off-centre plate does: the head's pick magnets must stay on steel, and the plate inside the C/D tube bore
    magIn = (P["StrongMagR"] - P["StrongMagD"] / 2) - P["PlateID"] / 2
    magOut = P["PlateOD"] / 2 - (P["StrongMagR"] + P["StrongMagD"] / 2)
    float_ = (P["FrameID"] - P["BodyOD"]) / 2
    limit = min(magIn, magOut)
    Log("  plate centring error, worst corner: %.3f = plate loose %.3f + body loose %.3f + coaxiality %.2f" % (
        ecc, plateLoose, boreLoose, cx))
    Log("    limit %.3f: the head reference ring's pick magnets (r %.1f..%.1f) stay on the plate (r %.1f..%.1f); for "
        "comparison the body floats %.2f radially in the mask bore, and the C and D tube bore leaves the plate 1.5 (docs/storage/INTERFACE.md)"
        % (limit, P["StrongMagR"] - P["StrongMagD"] / 2, P["StrongMagR"] + P["StrongMagD"] / 2, P["PlateID"] / 2,
           P["PlateOD"] / 2, float_))
    bad += ecc > limit

    # 3. the plate's seat and flatness under the weight
    r0, r1 = J["PadR"]
    landIn, landOut = p["PlateID"] / 2, p["BodyOD"] / 2
    flatIn = p["GrooveOD"] / 2
    flatOut = p["BodyOD"] / 2 - p["BodyChamfer"]
    Log("Seat and load path:")
    Log("  seat ring r %.2f..%.2f under the plate; bond land r %.2f..%.2f; weight pads r %.2f..%.2f on the body's flat "
        "bottom ring r %.2f..%.2f, which stands on the land: pads -> wall -> land -> plate -> seat in one column" % (
            J["SeatR0"] + J["SeatEdgeChamfer"], PocketR(p), landIn, landOut, r0, r1, flatIn, flatOut))
    off = wk["offset"]
    Log("  pads stay on the flat ring with the weight and body off centre by %.3f (weight bore loose + body bore loose): "
        "pads r %.2f..%.2f against %.2f..%.2f" % (off, r0 - off, r1 + off, flatIn, flatOut))
    bad += r0 < max(J["SeatR0"], landIn) or r1 > min(landOut, flatOut)
    bad += (r1 - off) <= flatIn or (r0 + off) >= flatOut    # some pad width always on the flat, both sides
    Log("  plate overhang (r %.2f..%.2f) rests on the seat too; the plate's ring face is the seat's flatness (the seat is "
        "the top face of a %.1f tall print: check it with a straightedge before first use)" % (
            landOut, p["PlateOD"] / 2, J["FloorT"] + J["GrooveDepth"]))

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
    h, h0, ts = M["BondlineTarget"], M["FilmStart"], M["SqueezeS"]
    fSq = M["EpoxyVisc"] * landL * landW ** 3 * (1 / h ** 2 - 1 / h0 ** 2) / (2 * ts)
    need = fPlate + fBody + fSq
    g = 9.81e-3                                      # N per g
    shell = weight.Volume / 1000 * M["PetgDensity"]
    cav = wk["cavity"] / 1000
    bb = [cav * M["SteelDensity"] * k for k in M["BBPacking"]]
    fMin, fMax = (shell + bb[0]) * g, (shell + bb[1]) * g
    landA = math.pi * (landOut ** 2 - landIn ** 2)
    Log("Clamp force (dead weight, steel BBs in a printed PETG shell):")
    Log("  weight: shell %.0f g + BBs %.0f..%.0f g (cavity %.1f cm^3 x steel %.2f x packing %.2f..%.2f) = %.0f..%.0f g: "
        "%.2f..%.2f N, %.4f..%.4f MPa on the %.0f mm^2 land" % (
            shell, bb[0], bb[1], cav, M["SteelDensity"], M["BBPacking"][0], M["BBPacking"][1], shell + bb[0],
            shell + bb[1], fMin, fMax, fMin / landA, fMax / landA, landA))
    Log("  need: %.2f N = flatten a %.2f saddle in the plate (ring, steel) %.2f + a %.2f saddle in the body (ring, E %.0f) "
        "%.2f + squeeze the epoxy from %.2f to %.2f in %.0f s %.2f (%.0f Pa s, land %.2f wide x %.0f long)" % (
            need, M["PlateSaddle"], fPlate, M["BodySaddle"], Ep, fBody, h0, h, ts, fSq, M["EpoxyVisc"] * 1e6, landW, landL))
    Log("  least force / need = %.2f (must be >= %.1f); the body's own weight adds to it and is not counted" % (
        fMin / need, M["ForceMargin"]))
    bad += fMin < M["ForceMargin"] * need
    Log("  the TDS names no clamp pressure; it asks only that parts go together within %.0f s and stay put through the "
        "%.0f..%.0f s gel time; usable strength at %.0f s" % (
            M["EpoxyPlaceS"], M["EpoxyGelS"][0], M["EpoxyGelS"][1], M["EpoxyUsableS"]))

    # 5. adhesive volume and where the squeeze-out goes
    dotV = M["DotCount"] * math.pi * M["DotD"] ** 3 / 6
    filmV = landA * h
    exc = dotV - filmV
    Log("Adhesive: %d dots of %.1f = %.0f mm^3 (%.3f mL); the land at %.2f takes %.0f mm^3" % (
        M["DotCount"], M["DotD"], dotV, dotV / 1000, h, filmV))
    for k, lab in ((1.0, "as asked"), (2.0, "twice the dose")):
        e = k * dotV - filmV
        rIn = math.sqrt(4 * (e / 2) / (math.pi * 2 * math.pi * landIn) * 1.0)
        rOut = math.sqrt(4 * (e / 2) / (math.pi * 2 * math.pi * landOut))
        notch = landIn - math.hypot(p["RoofNotchR"][1], p["RoofNotchWidth"] / 2)
        Log("  %s: excess %.0f mm^3, half each way: quarter-round fillet r %.2f at the plate ID edge (the roof notches "
            "are %.2f further in) and r %.2f at the land's outer edge (the pocket wall is %.2f out)" % (
                lab, e, rIn, notch, rOut, PocketR(p) - landOut))
        bad += rIn >= notch or rOut >= PocketR(p) - landOut
    dRelief = base.distToShape(Part.Vertex(V(landIn, 0, L["PlateTop"])))[0]
    Log("  the land's inner edge (r %.1f, z %.3f) is %.2f from the nearest jig face (relief groove %.1f deep below the "
        "seat, r %.2f..%.1f)" % (landIn, L["PlateTop"], dRelief, J["GrooveDepth"], SpigotR(p), J["SeatR0"]))
    bad += dRelief < 1.0
    Log("  dose guard: %.0f mm^3 per side reaches no notch and no jig face; even so, PP packing tape on the seat and the "
        "spigot is the release (the TDS: not recommended for polypropylene)" % (exc / 2))

    # 6. print: bed, orientation, overhangs
    Log("Print (Bambu P1S %.0f bed, no supports, PETG):" % J["PrintBed"])
    for name, s, flip in (("base", base, False), ("weight", weight, True)):
        q = PrintPose(s, flip)
        bb_ = q.BoundBox
        ang, z = Overhangs(q)
        four = 2 * max(bb_.XLength, bb_.YLength) + 5.0
        Log("  %-6s %s: %.1f x %.1f x %.1f; four per plate %s (%.0f with 5 gaps); worst down-facing surface off the bed "
            "%.1f deg from vertical%s (limit 45.0)" % (
                name, "upside down" if flip else "as used", bb_.XLength, bb_.YLength, bb_.ZLength,
                "yes" if four <= J["PrintBed"] else "no", four, ang, "" if z is None else " at z %.2f" % z))
        bad += max(bb_.XLength, bb_.YLength) > J["PrintBed"] or ang > 45.0 + 1e-6
    ang, _ = Overhangs(PrintPose(weight, False))
    Log("  control: the weight printed as used has a %.1f deg ceiling (its cavity top; must be > 45: the check sees it)"
        % ang)
    bad += ang <= 45.0

    # 7. the service load on the bond (reported, not designed here)
    vBody = cart["Body"].Volume + cart["Collar"].Volume + cart["Filter"].Volume
    hang = vBody / 1000 * M["PetgDensity"] * g
    Log("Service (reported for the storage lead; the jig does not change it):")
    Log("  the bond is the only path between plate and body: the pick magnets hold the plate, and the body, collar and "
        "filter hang from the land (about %.2f N at rest, PETG assumed)" % hang)
    Log("  land %.0f mm^2; the plate overhangs the body by %.2f. Peel at the land's outer edge (r %.2f) comes from any "
        "load on the overhang: the reference pick magnets (r %.1f..%.1f) sit half over it, and a pusher foot landing "
        "outside r %.2f bends it against the bond" % (
            landA, p["PlateOD"] / 2 - landOut, landOut, P["StrongMagR"] - P["StrongMagD"] / 2,
            P["StrongMagR"] + P["StrongMagD"] / 2, landOut))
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
    outer, cavity, _ = WeightProfile(p, L["BodyBottom"])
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
