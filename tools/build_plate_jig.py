# Builds the filter cartridge plate bond jig (issue 524): a printed curing stack that centers each G90 steel plate on
# its cartridge body while the plate's bond cures, many cartridges at a time, under one weight.
#
# The bond is made upside down, one cartridge above the other. The base has a flat seat ring, a spigot and three curved
# guide ribs. Each level goes: a plate, face down (its ring face, the face the head's ring meets) on the seat, centred
# by its OD inside the ribs; the bare body (no collar, no filter) over the spigot, which centres it by its sleeve bore,
# its roof and bond land down onto the plate's back face; then a laser-cut 1/8 in acrylic ring on the body's bottom, which is the
# next level's seat. A weight, a printed shell filled with steel BBs, slides down the spigot onto the top body, and its
# force passes through every bond below. Nothing holds a wet bond centred except the jig, so the pairs stay in it until
# they have cured. A printed stencil lays the epoxy on each plate as one even band.
#
# Adhesive: the owner's J-B Weld Original (8265S). The README has the procedure.
#
# Run with FreeCAD's console, from the repo root:
#   freecadcmd -c "exec(open('tools/build_plate_jig.py').read())"
# Writes to CAD/06_filter_cartridge/plate_jig/: the base (6-11), the weight (6-12) and the glue stencil (6-13) as STEP
# files in print orientation, the acrylic ring (6-14) as three DXF files (one ring, and nests of 20 and 5),
# 6-10_Plate_jig_v01.FCStd (one whole stack) and 6-10_Plate_jig_v01_checks.txt.
#
# The cartridge geometry comes from tools/build_filter_cartridge.py (its P dict and Build()), printed-flange variant
# (the body of the print set), loaded without running its Main(), as tools/build_cartridge_jig.py does. No cartridge
# number is retyped here. The storage numbers Check 2 uses are read from tools/build_belt_elevator.py (TubeBore, by
# text) and CAD/15_storage_towers/15-10_Belt_elevator_v04_checks.txt (drop path and beam chords). Jig frame: z = 0 is
# the base's seat top, where the bottom plate's ring face lies; z up; axis = Z. Each cartridge is turned over about X.
# Units mm, N, s.

import math
import os
import re
import sys

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)

# ---- load the cartridge generator's parameters and builders without running its Main()
Src = open(os.path.join(Here, "build_filter_cartridge.py"), encoding="utf-8").read()
Gen = {"__file__": os.path.join(Here, "build_filter_cartridge.py")}
exec(compile(Src[:Src.rindex("\nMain()")], "build_filter_cartridge.py", "exec"), Gen)
P, Build, Annulus, Sector, Rotated, GeometryErrors = (
    Gen[n] for n in ("P", "Build", "Annulus", "Sector", "Rotated", "GeometryErrors"))

# File names, without the extension. This is the only place with the version numbers: when a part's shape changes, give
# it the next vNN here and move the old file to CAD/90_superseded/. The models keep v01 and show the current state.
JigName = "6-10_Plate_jig_v01"             # the model and the check report
BaseName, WeightName = "6-11_Plate_jig_base_v04", "6-12_Plate_jig_weight_v06"
StencilName, RingName = "6-13_Plate_jig_glue_stencil_v01", "6-14_Plate_jig_ring_acrylic_0.125in_v01"

# ---- jig parameters (design proposals unless a comment names a source)
J = dict(
    Levels=12,             # cartridges per stack: four stacks make 48
    # base: floor, seat ring, relief groove, spigot and guide ribs
    PlateClear=0.15,       # radial, plate OD to the ribs' inner faces: the fit's tight corner stays >= 0 (Check 2)
    BoreClear=0.17,        # radial, spigot to the body's sleeve bore
    SeatInset=1.0,         # the seat ring starts this far outside the plate's ID edge; inside it is the relief groove,
                           # under the plate's ID edge and the body's roof and notches
    SeatEdgeChamfer=0.4,   # 45 deg on the seat's inner edge
    GrooveDepth=2.0,       # below the seat
    FloorT=2.0,            # under the groove
    RibT=3.0,              # guide ribs: curved walls, radial thickness
    RibCount=3,
    RibSpanDeg=60.0,       # each; the 60 deg gaps give a finger and a swab room at every level
    RibAngle0=30.0,
    RibLeadIn=1.0,         # 45 deg inside the rib tops: a plate starts between them easily
    RibOverStack=7.0,      # rib top above the nominal stack top: the top plate is still inside them at the tallest
                           # stack (Check 3)
    SpigotWall=3.0,
    SpigotOverStack=30.0,  # spigot top above the nominal stack top: guides the weight
    SpigotChamfer=1.0,     # 45 deg lead-in
    # ring: one between two levels, laser cut from 1/8 in cast acrylic, the same both ways up. It stands on the body's
    # wall, right over the land, and its open middle leaves the plate's ID edge and the roof notches in the air
    RingRibClear=0.35,     # radial, ring OD to the ribs, which keep it in place
    RingInset=1.3,         # ring bore outside the plate's ID edge
    RingT=3.175,
    NestGap=2.0,
    # weight
    WeightBoreClear=0.26,  # radial, weight bore to the spigot: slides freely, and keeps the pads on the body's flat
    WeightR=61.0,          # OD 122: four fit a 256 bed
    NeckR=53.0,            # the weight's lower end goes down inside the ribs
    NeckH=17.0,            # and its wide part stays above the rib tops at the lowest stack (Check 3)
    WeightWall=2.0,        # cavity walls, inner and outer (five 0.4 mm lines: solid)
    WeightTopT=1.6,        # use-top skin (print bed side), with the fill hole
    WeightBottomT=1.6,     # least skin between the cavity's gable apex and the neck
    CavityRectH=73.0,      # straight part of the cavity; a 45 deg gable closes it toward the neck. Sized so the least
                           # force (loosest packing) is ForceMargin x the need (Check 4)
    PadInset=(0.25, 0.2),  # the pad ring stays this far inside the body's flat bottom ring (GrooveOD / 2 out to
                           # BodyOD / 2 - BodyChamfer), inner and outer
    PadH=1.0,
    FillHoleD=14.0,        # steel BBs (4.5 mm) pour in through it, three across; tape over it after filling
    WeightChamfer=1.0,     # lead-in on the bore's use-bottom edge
    # stencil: one 0.2 layer with a ring-shaped window over the middle of the land, and a lip that drops over the
    # plate's edge. Paste is screeded flush with it, so the window sets the dose
    StencilT=0.2,
    StencilBand=1.2,       # window width, radial
    StencilBridges=6,
    StencilBridgeW=1.6,
    StencilClear=0.3,      # radial, lip to the plate OD
    StencilLipH=0.6,       # below the sheet: less than the plate's thickness, so the sheet lies on the plate
    StencilLipT=2.0,
    StencilInset=3.0,      # the sheet reaches this far inside the plate's ID edge and keeps paste off it
    PrintBed=256.0,        # Bambu P1S
)

# ---- material and process data
M = dict(
    # J-B Weld Original Cold Weld, twin tube 8265S (product page jbweld.com/product/j-b-weld-twin-tube, read
    # 2026-12-11): "sets in 4 to 6 hours and reaches full cure in 15 to 24 hours. Leave the parts undisturbed for the
    # entire cure."; "Mixed at a ratio of 1:1"; "tensile strength of 6220 PSI" (other listings give 5020); "Sand both
    # surfaces dull and rough, then clean with acetone and let them dry. For a bonded joint, aim for a 1/8 to 3/16 inch
    # layer and hold the parts with tape or light contact rather than heavy clamping, which squeezes out too much
    # epoxy."; "does not bond well to polyethylene, polypropylene, HDPE". THIS JOINT IS FAR THINNER than that advice (3.2
    # to 4.8 mm): the plate has to lie on the body. Neither the page nor the SDS (2024-10-16) gives a working time, a
    # viscosity, a joint strength or the steel filler's particle size, or mentions zinc, galvanized steel, PETG or PLA.
    SetS=(14400.0, 21600.0),
    CureS=86400.0,         # the long end of "15 to 24 hours"
    TensilePsi=6220.0,
    PasteVisc=1.0e-3,      # N s / mm^2 (1000 Pa s), ASSUMED for a steel-filled paste, high to be conservative
    PasteYield=3.0e-4,     # N / mm^2 (300 Pa), ASSUMED for a paste that does not sag; information only
    BondlineRef=0.05,      # ASSUMED reference bondline: the dose must cover the land at it, and the weight must squeeze
                           # the film to it within SqueezeS
    SqueezeS=3600.0,       # a quarter of the shortest set time
    LevelS=120.0,          # ASSUMED time to build one level (README steps 4 to 8)
    BuildMaxS=2700.0,      # ASSUMED: one stack must go together within 45 min of mixing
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
    # tolerances for the worst-corner fits and stack heights (no RSS)
    PrintDiaTol=0.15,      # ASSUMED: +-0.15 on a printed diameter (P1S, PETG)
    PlateDiaTol=0.127,     # SendCutSend laser cutting +-0.005 in on parts under 12 in (their FAQ, "What is your cut
                           # tolerance?")
    CoaxTol=0.10,          # ASSUMED: rib walls to spigot, one print, over the stack's height (a lean counts here)
    RunoutTol=0.05,        # ASSUMED: the printed body's sleeve bore to its OD, radially (the jig locates the bore, the
                           # mask and the tubes the OD)
    PrintHTol=0.10,        # ASSUMED: a printed height (the body)
    RingTRange=(2.54, 3.56),  # McMaster 8560K259: 1/8 in cast acrylic, -0.025 to +0.015 in (tools/draw_wiring.py)
    RingDiaTol=0.25,       # ASSUMED: +-0.25 on a diameter cut on the owner's laser, kerf not compensated
    AcrylicDensity=1.19,   # g/cm^3, ASSUMED handbook value
    AcrylicE=3300.0,       # MPa, ASSUMED handbook value, high end
    RingSaddle=0.05,       # the README rejects a ring that lets a 0.05 feeler under it on glass
    Sheets=((609.6, 457.2, 20, RingName + "_nest_20pcs_24x18in.dxf"),   # one 24 x 24 in sheet, trimmed for the 18 in
            (609.6, 152.4, 5, RingName + "_nest_5pcs_24x6in.dxf")),     # laser bed, and its offcut
    PlateTTol=0.076,       # ASSUMED: +-0.003 in on 0.030 in G90 sheet
    StorageInsideRule=2.0, # the storage lead's rule: a beam chord stays 2 inside the body's guaranteed edge
    # the head's pusher (the worst case the head lead set until the Gripper-B designer confirms the upper step):
    # two 30 deg arc feet pushing the plate at its OD
    PushArcDeg=30.0,
)

Out = os.path.join(Root, "CAD", "06_filter_cartridge", "plate_jig")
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
    """Heights in the jig frame. Level i's seat is at i * Pitch; StackTop is the top body's bottom face."""
    zb = p["FlangeT"] if p["PrintedFlange"] else p["ShimT"]
    bodyH = p["BodyTop"] - zb                       # body from its bottom face to its roof
    pitch = p["PlateT"] + bodyH + J["RingT"]
    top = (J["Levels"] - 1) * pitch + p["PlateT"] + bodyH
    return dict(PlateTop=p["PlateT"], BodyBottom=p["PlateT"] + bodyH, BodyH=bodyH, zb=zb, Pitch=pitch,
                StackTop=top, RibTop=top + J["RibOverStack"], SpigotTop=top + J["SpigotOverStack"])


def SpigotR(p):
    return p["SleeveID"] / 2 - J["BoreClear"]


def RibR(p):
    return p["PlateOD"] / 2 + J["PlateClear"]


def SeatR0(p):
    return p["PlateID"] / 2 + J["SeatInset"]


def FlatRing(p):
    """The body's flat bottom ring over the land: from the bayonet grooves' outer radius to the bottom chamfer."""
    return p["GrooveOD"] / 2, p["BodyOD"] / 2 - p["BodyChamfer"]


def PadR(p):
    f0, f1 = FlatRing(p)
    return f0 + J["PadInset"][0], f1 - J["PadInset"][1]


def Moved(shape, dz):
    s = shape.copy()
    s.translate(V(0, 0, dz))
    return s


def Revolved(pts):
    face = Part.Face(Part.makePolygon([V(r, 0, z) for r, z in pts] + [V(pts[0][0], 0, pts[0][1])]))
    s = face.revolve(V(0, 0, 0), V(0, 0, 1), 360)
    return Part.Solid(s) if s.ShapeType == "Shell" else s


# ------------------------------------------------------------------ base and ring
def BuildBase(p, L):
    rs = SpigotR(p)
    ri = RibR(p)
    ro = ri + J["RibT"]
    zg = -J["GrooveDepth"]
    z0 = zg - J["FloorT"]
    rsi = rs - J["SpigotWall"]
    s0, ce, c, zs = SeatR0(p), J["SeatEdgeChamfer"], J["SpigotChamfer"], L["SpigotTop"]
    # one revolved profile (r, z): spigot tube, floor under the groove, seat ring out to the ribs' outer radius
    prof = [(rsi, z0), (ro, z0), (ro, 0.0), (s0 + ce, 0.0), (s0, -ce), (s0, zg), (rs, zg), (rs, zs - c), (rs - c, zs),
            (rsi, zs)]
    base = Revolved(prof)
    for i in range(J["RibCount"]):
        a = J["RibAngle0"] + i * 360.0 / J["RibCount"]
        base = base.fuse(Sector(ri, ro, -0.01, L["RibTop"], a - J["RibSpanDeg"] / 2, a + J["RibSpanDeg"] / 2))
    cl = J["RibLeadIn"]
    lead = Part.makeCone(ri, ri + cl, cl, V(0, 0, L["RibTop"] - cl))
    base = base.cut(lead.cut(Part.makeCylinder(ri - 1.0, cl, V(0, 0, L["RibTop"] - cl))))    # ribs only, not the spigot
    return base.removeSplitter(), dict(z0=z0, zg=zg, ro=ro, rs=rs, rsi=rsi, ri=ri)


def RingDims(p):
    """Ring bore radius and outer radius."""
    return p["PlateID"] / 2 + J["RingInset"], RibR(p) - J["RingRibClear"]


def BuildRing(p):
    r0, r1 = RingDims(p)
    return Annulus(r0, r1, 0.0, J["RingT"])


def RingDxf(p, path, w=None, h=None, count=1):
    """ASCII R12 DXF in mm on layer CUT, in the form tools/check_dxf.py reads: each ring's outer edge a closed
    360-segment polygon, its bore a circle. With a sheet w x h, count rings in a centred grid. Returns the pitch."""
    r0, r1 = RingDims(p)
    pitch = 2 * r1 + J["NestGap"]
    if w is None:
        w = h = 2 * r1
    nx = int((w + J["NestGap"] + 1e-6) // pitch)
    ny = int((h + J["NestGap"] + 1e-6) // pitch)
    if nx * ny != count:
        raise RuntimeError("%s: %d x %d rings fit, not %d" % (os.path.basename(path), nx, ny, count))
    x0, y0 = (w - (nx - 1) * pitch) / 2, (h - (ny - 1) * pitch) / 2
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4",
           "9", "$EXTMIN", "10", "0.0", "20", "0.0", "30", "0.0",
           "9", "$EXTMAX", "10", "%.4f" % w, "20", "%.4f" % h, "30", "0.0", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + i * pitch, y0 + j * pitch
            out += ["0", "POLYLINE", "8", "CUT", "66", "1", "10", "0.0", "20", "0.0", "30", "0.0", "70", "1"]
            for k in range(360):
                a = math.radians(k)
                out += ["0", "VERTEX", "8", "CUT", "10", "%.4f" % (x + r1 * math.cos(a)),
                        "20", "%.4f" % (y + r1 * math.sin(a)), "30", "0.0"]
            out += ["0", "SEQEND", "8", "CUT", "0", "CIRCLE", "8", "CUT", "10", "%.4f" % x, "20", "%.4f" % y,
                    "30", "0.0", "40", "%.4f" % r0]
    out += ["0", "ENDSEC", "0", "EOF"]
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    sys.path.insert(0, Here)
    sys.dont_write_bytecode = True
    from check_dxf import Bbox, Load                 # read back with the repo's own reader
    polys, circles = Load(path)
    boxes = [Bbox(q) for q in polys]
    ok = (len(polys) == count and len(circles) == count and all(q["closed"] for q in polys)
          and all(abs(c[2] - r0) < 1e-3 for c in circles)
          and all(abs(b[2] - b[0] - 2 * r1) < 1e-3 and abs(b[3] - b[1] - 2 * r1) < 1e-3 for b in boxes)
          and min(b[0] for b in boxes) >= -1e-3 and max(b[2] for b in boxes) <= w + 1e-3
          and all(math.hypot(a[0] - b[0], a[1] - b[1]) >= 2 * r1 + 2.0 - 1e-3 for i, a in enumerate(circles)
                  for b in circles[i + 1:])            # 2 between rings at least
          and min(b[1] for b in boxes) >= -1e-3 and max(b[3] for b in boxes) <= h + 1e-3)
    if not ok:
        raise RuntimeError("%s does not read back as written" % path)
    Log("  wrote %s: %d ring(s) of OD %.1f, ID %.1f, on %.1f x %.1f, read back ok" % (
        os.path.basename(path), count, 2 * r1, 2 * r0, w, h))


def StencilDims(p):
    mid = (p["PlateID"] + p["BodyOD"]) / 4           # the land's middle
    r0, r1 = mid - J["StencilBand"] / 2, mid + J["StencilBand"] / 2
    return r0, r1, p["PlateOD"] / 2 + J["StencilClear"]


def BuildStencil(p):
    """The stencil as printed: the sheet on the bed, the lip up. In use it is turned over onto the plate's back face."""
    r0, r1, rl = StencilDims(p)
    t = J["StencilT"]
    s = Annulus(p["PlateID"] / 2 - J["StencilInset"], rl + J["StencilLipT"], 0, t)
    s = s.fuse(Annulus(rl, rl + J["StencilLipT"], 0, t + J["StencilLipH"]))
    window = Annulus(r0, r1, -1.0, t + 1.0)
    n = J["StencilBridges"]
    for i in range(n):
        b = Part.makeBox(J["StencilBand"] + 2.0, J["StencilBridgeW"], t + 4.0,
                         V(r0 - 1.0, -J["StencilBridgeW"] / 2, -2.0))
        window = window.cut(Rotated(b, i * 360.0 / n))
    dose = window.common(Annulus(r0 - 1.0, r1 + 1.0, 0, t)).Volume
    return s.cut(window).removeSplitter(), dict(r0=r0, r1=r1, rl=rl, dose=dose)


# ------------------------------------------------------------------ weight
def WeightProfile(p, zBottom):
    """The weight's outer profile and its cavity, as (r, z) polygons in the use pose: the pad ring's underside at
    zBottom (the top body's bottom face)."""
    rb = SpigotR(p) + J["WeightBoreClear"]
    R, w = J["WeightR"], J["WeightWall"]
    ra, rc = rb + w, R - w                           # cavity inner and outer radius
    g = (rc - ra) / 2                                 # 45 deg gable height
    zPadTop = zBottom + J["PadH"]                     # the neck's lower face
    zNeck = zPadTop + J["NeckH"]                      # the wide part starts here
    zCav0 = zNeck + J["WeightBottomT"] + g            # cavity's gable eaves; the apex is g lower, mid cavity
    zCav1 = zCav0 + J["CavityRectH"]
    zTop = zCav1 + J["WeightTopT"]
    ch, rn = J["WeightChamfer"], J["NeckR"]
    outer = [(rb + ch, zPadTop), (rn, zPadTop), (rn, zNeck), (R, zNeck), (R, zTop), (rb, zTop), (rb, zPadTop + ch)]
    cavity = [(ra, zCav1), (ra, zCav0), ((ra + rc) / 2, zCav0 - g), (rc, zCav0), (rc, zCav1)]
    return outer, cavity, dict(rb=rb, ra=ra, rc=rc, zPadTop=zPadTop, zNeck=zNeck, zCav1=zCav1, zTop=zTop)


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


def Check(parts, cart, lv, L, p):
    bad = 0
    base, bk, ring, weight, wk = (parts[n] for n in ("base", "bk", "ring", "weight", "wk"))
    stencil, tk = parts["stencil"], parts["tk"]
    plate, body = cart["Plate"], cart["Body"]
    N = J["Levels"]
    landIn, landOut = p["PlateID"] / 2, p["BodyOD"] / 2
    Log("Cartridge (from tools/build_filter_cartridge.py, printed flange): plate ID %.1f / OD %.1f x %.3f; body OD %.1f, "
        "sleeve bore %.1f, body height %.2f (BodyTop %.1f less the %.1f flange); bond land r %.2f..%.2f" % (
            p["PlateID"], p["PlateOD"], p["PlateT"], p["BodyOD"], p["SleeveID"], L["BodyH"], p["BodyTop"], L["zb"],
            landIn, landOut))
    Log("Stack: %d levels of %.3f (plate %.3f, body %.2f, ring %.3f); bottom seat z 0, top body's face z %.2f, rib tops "
        "%.2f, spigot top %.2f" % (N, L["Pitch"], p["PlateT"], L["BodyH"], J["RingT"], L["StackTop"], L["RibTop"],
                                   L["SpigotTop"]))
    solids = (("base", base), ("ring", ring), ("weight", weight), ("stencil", stencil))
    for name, s in solids:
        err = GeometryErrors(s)
        ok = len(s.Solids) == 1 and s.isValid() and not err
        Log("  %s: %d solid, valid %s, self-check %s" % (name, len(s.Solids), s.isValid(), "ok" if not err else err[:120]))
        bad += not ok

    # 1. nothing overlaps a cartridge part or another jig part, at every level
    Log("1. Overlaps and contacts (every level, nominal, no bondline):")
    worst, near = {}, {}
    plates = [Moved(plate, i * L["Pitch"]) for i in range(N)]
    bodies = [Moved(body, i * L["Pitch"]) for i in range(N)]
    rings = [Moved(ring, i * L["Pitch"] + L["BodyBottom"]) for i in range(N - 1)]

    def Note(key, a, b):
        worst[key] = max(worst.get(key, 0.0), a.common(b).Volume)
        near[key] = min(near.get(key, 1e9), a.distToShape(b)[0])
    for i in range(N):
        Note("base / plate", base, plates[i])
        Note("base / body", base, bodies[i])
        Note("plate / body (the bond)", plates[i], bodies[i])
        if i < N - 1:
            Note("base / ring", base, rings[i])
            Note("ring / body below", rings[i], bodies[i])
            Note("ring / plate above", rings[i], plates[i + 1])
            Note("ring / plate below", rings[i], plates[i])
    Note("weight / top body", weight, bodies[-1])
    Note("weight / top plate", weight, plates[-1])
    Note("weight / base (spigot and ribs)", weight, base)
    for k in worst:
        Log("  %-32s overlap %.4f mm^3, nearest %.3f" % (k, worst[k], near[k]))
        bad += worst[k] > 1e-3
    for k in ("base / plate", "plate / body (the bond)", "ring / body below", "ring / plate above", "weight / top body"):
        bad += near[k] > 1e-3                        # these must touch
    cPlate = Moved(plate, -0.05).common(base).Volume
    cRing = Moved(rings[0], -0.05).common(body).Volume
    cWeight = Moved(weight, -0.05).common(bodies[-1]).Volume
    Log("  control, each 0.05 lower: bottom plate into the seat %.3f, ring into the body %.3f, weight into the top body "
        "%.3f (all must be > 0: each rests where it should)" % (cPlate, cRing, cWeight))
    bad += min(cPlate, cRing, cWeight) <= 0
    ribs = base.common(Annulus(bk["ri"] - 0.05, bk["ro"] + 1.0, 0.01, L["RibTop"] + 1.0))
    dWall, dSpig = ribs.distToShape(plate)[0], near["base / body"]
    Log("  measured: plate edge to the ribs %.3f (PlateClear %.2f); body to the spigot %.3f (BoreClear %.2f)" % (
        dWall, J["PlateClear"], dSpig, J["BoreClear"]))
    bad += abs(dWall - J["PlateClear"]) > 0.01 or abs(dSpig - J["BoreClear"]) > 0.01

    # 2. fits at the worst tolerance corners (no RSS), and what the off-centre plate does in service
    t, tp = M["PrintDiaTol"] / 2, M["PlateDiaTol"] / 2
    cx, ro_ = M["CoaxTol"], M["RunoutTol"]
    gapDeg = 360.0 / J["RibCount"] - J["RibSpanDeg"]
    toGap = 1 / math.cos(math.radians(gapDeg / 2))   # a disc in separate arc walls moves furthest toward a gap's middle
    plateTight = J["PlateClear"] - t - tp
    plateLoose = (J["PlateClear"] + t + tp) * toGap
    boreTight, boreLoose = J["BoreClear"] - 2 * t, J["BoreClear"] + 2 * t
    wTight = J["WeightBoreClear"] - 2 * t
    tl = M["RingDiaTol"] / 2
    rr0, rr1 = RingDims(p)
    ringTight = bk["ri"] - t - (rr1 + tl)
    ringLoose = (bk["ri"] + t - (rr1 - tl)) * toGap
    ecc = plateLoose + boreLoose + cx + ro_
    Log("2. Fits (radial; printed diameters +-%.2f ASSUMED, plate +-%.3f SendCutSend; no tape or film in any fit):" % (
        M["PrintDiaTol"], M["PlateDiaTol"]))
    Log("  plate in the ribs: nominal %.3f, tight corner %.3f, loose corner %.3f (x%.3f toward a %.0f deg gap)" % (
        J["PlateClear"], plateTight, plateLoose, toGap, gapDeg))
    Log("  body bore on the spigot: nominal %.3f, tight corner %.3f, loose corner %.3f" % (J["BoreClear"], boreTight, boreLoose))
    Log("  ring in the ribs (cut diameters +-%.2f ASSUMED): tight corner %.3f, loose corner %.3f" % (
        M["RingDiaTol"], ringTight, ringLoose))
    Log("  weight bore on the spigot: tight corner %.3f" % wTight)
    bad += plateTight < 0 or boreTight < 0 or ringTight <= 0 or wTight < 0.1
    Log("  STATED LIMIT e, the plate's centring error on the body's OD, worst corner, every level: %.3f = plate loose %.3f "
        "+ body bore loose %.3f + ribs-to-spigot coaxiality %.2f (ASSUMED) + body bore-to-OD runout %.2f (ASSUMED)" % (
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

    # 3. the seats, the load path and the stack's height
    r0, r1 = PadR(p)
    f0, f1 = FlatRing(p)
    seatFlat = SeatR0(p) + J["SeatEdgeChamfer"]
    Log("3. Seats, load path and stack height:")
    Log("  every plate lies on a flat r %.2f..%.2f (base) or %.2f..%.2f (ring); the load runs ring or pads -> body wall -> "
        "land r %.2f..%.2f -> plate -> ring or seat" % (seatFlat, RibR(p), rr0, rr1, landIn, landOut))
    boreIn, idOut = rr0 - tl - ringLoose, landIn + tp + plateLoose
    apart = boreLoose + cx + ro_                     # the body's wall against the ribs the ring follows
    bear = (f1 - apart) - max(f0 - apart, rr0 + tl + ringLoose)
    Log("  ring off centre, worst corner: its bore edge comes in to r %.2f, the plate above's ID edge goes out to r %.2f "
        "(the ring must stay outside it, clear of any squeeze-out); it keeps %.2f of the body's flat wall under it (must "
        "be >= 0.5)" % (boreIn, idOut, bear))
    bad += boreIn <= idOut or bear < 0.5
    Log("  weight pads r %.2f..%.2f on the top body's flat bottom ring r %.2f..%.2f" % (r0, r1, f0, f1))
    bad += r0 < max(seatFlat, landIn) or r1 > min(landOut, f1)
    off = wk["offset"]
    onFlat = min(min(r1 + d, f1) - max(r0 + d, f0) for d in (-off, off))
    Log("  pads stay on the flat with the weight and body off centre by %.3f: at least %.2f of pad width on it" % (
        off, onFlat))
    bad += onFlat < 0.2
    film = J["StencilT"]                             # wet, as screeded: the tallest the stack ever stands
    up = N * (M["PlateTTol"] + M["PrintHTol"] + film) + (N - 1) * (M["RingTRange"][1] - J["RingT"])
    dn = N * (M["PlateTTol"] + M["PrintHTol"]) + (N - 1) * (J["RingT"] - M["RingTRange"][0])
    topPlate = L["StackTop"] - L["BodyH"] - p["PlateT"]
    ribLow = L["RibTop"] - J["RibLeadIn"] - (topPlate + up)
    neckLow = (L["StackTop"] - dn + J["PadH"] + J["NeckH"]) - L["RibTop"]
    guide = L["SpigotTop"] - J["SpigotChamfer"] - (L["StackTop"] + up)
    Log("  stack height, worst corner over %d levels: +%.2f / -%.2f (plate +-%.3f, bodies +-%.2f, both "
        "ASSUMED; rings %.2f..%.2f; epoxy from the wet %.2f band down to nothing)" % (
            N, up, dn, M["PlateTTol"], M["PrintHTol"], M["RingTRange"][0], M["RingTRange"][1], film))
    Log("    tallest, every band still wet: the top plate's underside is %.2f below the ribs' straight walls (must be > the plate's %.3f); the spigot guides the weight "
        "over %.1f" % (ribLow, p["PlateT"], guide))
    Log("    lowest: the weight's wide part stays %.2f above the rib tops (must be > 0: it must not land on them)" % neckLow)
    bad += ribLow <= p["PlateT"] or guide < 15.0 or neckLow <= 0

    # 4. clamp force against the need, at the top level (the levels below also carry the stack above them)
    Ep = M["PetgE"][1]                               # stiffer body: more force to flatten (conservative)
    Ib, Jb, rb = BodySection(p)
    bw = (p["PlateOD"] - p["PlateID"]) / 2
    Ipl, Jpl = bw * p["PlateT"] ** 3 / 12, RectJ(bw, p["PlateT"])
    rpl = (p["PlateOD"] + p["PlateID"]) / 4
    fPlate = RingSaddleForce(M["SteelE"], M["SteelG"], Ipl, Jpl, rpl, M["PlateSaddle"])
    fBody = RingSaddleForce(Ep, Ep / 2.7, Ib, Jb, rb, M["BodySaddle"])
    landW = landOut - landIn
    landL = 2 * math.pi * (landIn + landOut) / 2
    href, h0, ts = M["BondlineRef"], J["StencilT"], M["SqueezeS"]
    fSq = M["PasteVisc"] * landL * landW ** 3 * (1 / href ** 2 - 1 / h0 ** 2) / (2 * ts)
    rT = M["RingTRange"][1]
    fRing = RingSaddleForce(M["AcrylicE"], M["AcrylicE"] / 2.7, (rr1 - rr0) * rT ** 3 / 12, RectJ(rr1 - rr0, rT),
                            (rr0 + rr1) / 2, M["RingSaddle"])
    need = fPlate + fBody + fRing + fSq
    g = 9.81e-3                                      # N per g
    shell = weight.Volume / 1000 * M["PetgDensity"]
    cav = wk["cavity"] / 1000
    bb = [cav * M["SteelDensity"] * k for k in M["BBPacking"]]
    fMin, fMax = (shell + bb[0]) * g, (shell + bb[1]) * g
    gate = M["ForceMargin"] * need / g / 1000
    landA = math.pi * (landOut ** 2 - landIn ** 2)
    bbG = M["BBGrain"] * 0.06479891
    packKg = M["BBPerPack"] * bbG / 1000
    level = (plate.Volume * M["SteelDensity"] + body.Volume * M["PetgDensity"] + ring.Volume * M["AcrylicDensity"]) / 1000
    Log("4. Clamp force (dead weight, steel BBs in a printed PETG shell):")
    Log("  weight: shell %.0f g (solid) + BBs %.0f..%.0f g (cavity %.1f cm^3 x steel %.2f x packing %.2f..%.2f) = "
        "%.0f..%.0f g: %.2f..%.2f N, %.4f..%.4f MPa on the %.0f mm^2 land" % (
            shell, bb[0], bb[1], cav, M["SteelDensity"], M["BBPacking"][0], M["BBPacking"][1], shell + bb[0],
            shell + bb[1], fMin, fMax, fMin / landA, fMax / landA, landA))
    Log("  need: %.2f N = flatten a %.2f saddle in the plate (ring, steel) %.2f + a %.2f saddle in the body (ring, E %.0f, "
        "J of the solid section) %.2f + a %.2f saddle in a %.2f thick ring (E %.0f) %.2f + squeeze the paste from %.2f to %.2f in %.0f min %.2f (%.0f Pa s ASSUMED: J-B "
        "Weld publishes no viscosity)" % (need, M["PlateSaddle"], fPlate, M["BodySaddle"], Ep, fBody,
                                         M["RingSaddle"], rT, M["AcrylicE"], fRing, h0, href, ts / 60,
                                         fSq, M["PasteVisc"] * 1e6))
    Log("  least force / need = %.2f at the top level (must be >= %.1f); the bottom level also carries %.0f g of stack" % (
        fMin / need, M["ForceMargin"], level * (N - 1)))
    bad += fMin < M["ForceMargin"] * need
    Log("  J-B Weld asks for light contact, not heavy clamping, and names no pressure; the most here, at the bottom level, "
        "is %.3f MPa (%.1f psi)" % ((fMax + level * (N - 1) * g) / landA, (fMax + level * (N - 1) * g) / landA * 145.04))
    spare = fMin - fPlate - fBody - fRing
    hStall = M["PasteYield"] * landW ** 2 * landL / (2 * spare)
    Log("  information: a paste with a yield stress stops thinning at h = tau b^2 L / (2 F). At %.0f Pa (ASSUMED) and the "
        "%.2f N left after the three saddles that is %.2f; the bondline adds to the cartridge's height (bench item)" % (
            M["PasteYield"] * 1e6, spare, hStall))
    Log("  fill gate for the README: a filled weight must weigh %.3f kg or more (%.1f x the need); a full fill at the "
        "loosest packing gives %.3f kg" % (gate, M["ForceMargin"], (shell + bb[0]) / 1000))
    bad += (shell + bb[0]) / 1000 < gate
    Log("  BBs: Daisy PrecisionMax .177, %d per bottle at %.1f gr = %.3f g each, %.2f kg per bottle; one weight takes "
        "%.2f..%.2f kg, two take %.2f..%.2f kg: buy %d bottles for two weights" % (
            M["BBPerPack"], M["BBGrain"], bbG, packKg, bb[0] / 1000, bb[1] / 1000, 2 * bb[0] / 1000, 2 * bb[1] / 1000,
            math.ceil(2 * bb[1] / 1000 / packKg)))
    kPl, kBo = fPlate / M["PlateSaddle"], fBody / M["BodySaddle"]
    Log("  springback once the stack is taken apart, upper bound (plate and body as separate rings, no composite action): "
        "the plate's %.2f saddle returns to %.3f; the weight stays on %.0f h (full cure)" % (
            M["PlateSaddle"], M["PlateSaddle"] * kPl / (kPl + kBo), M["CureS"] / 3600))

    # 5. adhesive: dose, squeeze-out, working time
    Log("5. Adhesive (J-B Weld Original), laid by the stencil:")
    dose, r0, r1 = tk["dose"], tk["r0"], tk["r1"]
    shift = J["StencilClear"] + t + tp
    Log("  stencil: a band r %.2f..%.2f, %.1f thick, %d bridges of %.1f; off centre by at most %.2f it still prints on the "
        "land r %.2f..%.2f" % (r0, r1, J["StencilT"], J["StencilBridges"], J["StencilBridgeW"], shift, landIn, landOut))
    bad += r0 - shift < landIn or r1 + shift > landOut or J["StencilLipH"] >= p["PlateT"]
    Log("  dose per bond: %.0f mm^3 (%.3f mL); it must cover the land (%.0f mm^2) at %.2f: %.0f mm^3. For %d levels: %.2f mL "
        "mixed, plus what stays on the card and the stencil" % (dose, dose / 1000, landA, href, landA * href, N,
                                                                 N * dose / 1000))
    bad += dose < landA * href
    notch = landIn - math.hypot(p["RoofNotchR"][1], p["RoofNotchWidth"] / 2)
    gap = (lv["CartridgeBottom"] + p["BodyTop"]) - lv["FrameTop"]
    rIn = Meniscus(dose / 2 / (2 * math.pi * landIn))
    rOut = Meniscus(dose / 2 / (2 * math.pi * landOut))
    Log("  worst squeeze-out (no film left, half each way, concave fillets): r %.2f at the plate's ID edge, which must stay "
        "under the plate's %.3f so it does not reach the ring face (the roof notches' corners are %.2f in); r %.2f at the "
        "land's outer edge, %.2f above the mask frame's top in service, leaving %.2f (must be >= 0.3)" % (
            rIn, p["PlateT"], notch, rOut, gap, gap - rOut))
    Log("  information: a plate at the thin end (%.3f), or more than half the paste going inward, could still let a bead "
        "reach the plate's ring face; the README checks that face on every cartridge" % (p["PlateT"] - M["PlateTTol"]))
    bad += rIn >= p["PlateT"] or rIn >= notch or gap - rOut < 0.3
    dRelief = base.distToShape(Part.Vertex(V(landIn, 0, L["PlateTop"])))[0]
    Log("  the land's inner edge is %.2f from the nearest jig face (groove %.1f deep under the bottom plate, an open ring under the others)" % (
        dRelief, J["GrooveDepth"]))
    bad += dRelief < 1.0
    build = N * M["LevelS"]
    Log("  working time: %d levels at %.0f s (ASSUMED) = %.0f min; J-B Weld gives no working time, so %.0f min is ASSUMED "
        "as the most from mixing to the weight (it sets in %.0f h at the earliest)" % (
            N, M["LevelS"], build / 60, M["BuildMaxS"] / 60, M["SetS"][0] / 3600))
    bad += build > M["BuildMaxS"]

    # 6. print: bed, orientation, overhangs
    Log("6. Print (Bambu P1S %.0f bed, no supports, PETG):" % J["PrintBed"])
    for name, s, flip in (("base", base, False), ("weight", weight, True),
                          ("stencil", stencil, False)):
        q = PrintPose(s, flip)
        bb_ = q.BoundBox
        ang, z = Overhangs(q)
        four = 2 * max(bb_.XLength, bb_.YLength) + 5.0
        Log("  %-7s %s: %.1f x %.1f x %.1f; four per plate %s (%.0f with 5 gaps); worst down-facing surface off the bed "
            "%.1f deg from vertical%s (limit 45.0)" % (
                name, "upside down" if flip else "as used", bb_.XLength, bb_.YLength, bb_.ZLength,
                "yes" if four <= J["PrintBed"] else "no", four, ang, "" if z is None else " at z %.2f" % z))
        bad += max(bb_.XLength, bb_.YLength, bb_.ZLength) > J["PrintBed"] or ang > 45.0 + 1e-3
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
    Log("  so each 1 MPa the joint takes in tension allows %.1f N per foot. J-B Weld gives %.0f psi (%.0f MPa) tensile for "
        "the bulk epoxy, not for a joint on zinc and printed plastic: the cap per foot is UNKNOWN. The rigid-plate model "
        "understates the edge peak (a thin plate on a compliant bond concentrates it)" % (
            s / kPeel, M["TensilePsi"], M["TensilePsi"] * 0.00689476))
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
    old = os.path.join(Out, JigName + "_checks.txt")
    if os.path.exists(old):                          # a run that stops half way must not leave a passing report behind
        os.remove(old)
    cart, lv, p = Cartridge()
    L = Levels(p, lv)
    base, bk = BuildBase(p, L)
    ring = BuildRing(p)
    weight, wk = BuildWeight(p, L["StackTop"])
    stencil, tk = BuildStencil(p)
    t = M["PrintDiaTol"] / 2
    wk["offset"] = (J["WeightBoreClear"] + 2 * t) + (J["BoreClear"] + 2 * t)
    wk["cavity"] = Revolved(WeightProfile(p, L["StackTop"])[1]).Volume
    Log("Plate bond jig (issue 524), generated by tools/build_plate_jig.py")
    Log("Base: OD %.1f, spigot r %.2f, %d ribs of %.0f deg at r %.2f; ring: OD %.1f, ID %.1f, %.3f acrylic; weight: "
        "OD %.1f, neck r %.1f" % (2 * bk["ro"], bk["rs"], J["RibCount"], J["RibSpanDeg"], bk["ri"], 2 * RingDims(p)[1],
                                  2 * RingDims(p)[0], J["RingT"], 2 * J["WeightR"], J["NeckR"]))
    bad = Check(dict(base=base, bk=bk, ring=ring, weight=weight, wk=wk, stencil=stencil, tk=tk),
                cart, lv, L, p)
    os.makedirs(Out, exist_ok=True)
    for old in os.listdir(Out):                        # a renamed or retired export must not linger
        if old.startswith(("6-11_", "6-12_", "6-13_", "6-14_")) and old.endswith((".step", ".dxf")):
            os.remove(os.path.join(Out, old))
    if not bad:
        Log("Exports (print orientation):")
        Export(BaseName + ".step", base, False)
        Export(WeightName + ".step", weight, True)
        Export(StencilName + ".step", stencil, False)
        Log("Laser files (cast acrylic, 1/8 in):")
        RingDxf(p, os.path.join(Out, RingName + "_laser.dxf"))
        for w, h, n, name in M["Sheets"]:
            RingDxf(p, os.path.join(Out, name), w, h, n)
        doc = FreeCAD.newDocument("PlateBondJig")
        doc.addObject("Part::Feature", "Base").Shape = base
        doc.addObject("Part::Feature", "Weight").Shape = weight
        for i in range(J["Levels"]):
            dz = i * L["Pitch"]
            doc.addObject("Part::Feature", "Plate%02d" % (i + 1)).Shape = Moved(cart["Plate"], dz)
            doc.addObject("Part::Feature", "Body%02d" % (i + 1)).Shape = Moved(cart["Body"], dz)
            if i < J["Levels"] - 1:
                doc.addObject("Part::Feature", "Ring%02d" % (i + 1)).Shape = Moved(ring, dz + L["BodyBottom"])
        doc.recompute()
        doc.saveAs(os.path.join(Out, JigName + ".FCStd"))
        FreeCAD.closeDocument(doc.Name)
        Log("  saved %s.FCStd (one whole stack)" % JigName)
    with open(os.path.join(Out, JigName + "_checks.txt"), "w", encoding="ascii", errors="replace", newline="\n") as f:
        f.write("\n".join(Report) + "\n")
    if bad:
        raise SystemExit("plate bond jig checks failed")


Main()
