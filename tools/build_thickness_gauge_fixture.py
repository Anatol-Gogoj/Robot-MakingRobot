# Builds the printed desk fixture of the double-reflection thickness gauge (issue 558; the study is
# docs/sensors/THICKNESS_GAUGE.md, section 11). Nothing in it is bought or printed. Every print file is marked
# not-for-print until the real parts have been measured (the ASSUMED sizes in the Buy table below).
#
# Run with FreeCAD's console, never its GUI:  freecadcmd tools/build_thickness_gauge_fixture.py
#
# It writes CAD/21_thickness_gauge/: 21-00_Thickness_gauge_fixture_v01.FCStd, _assembly.step and _checks.txt, and one
# STEP per printed part in print orientation (PartFiles). A failed check writes nothing.
#
# Every optical number (incidence, focal lengths, working distance, magnification, beam) is read from
# tools/thickness_gauge_calc.py; none is typed here. The sizes of the bought parts are in Buy, each with its source.
#
# Layout. The laser arm and the camera arm stand at the design angle on either side of the vertical and meet at the spot.
#   Base         a plate with two posts that carry the tilt pins, two walls that lock the laser arm and two that hold the
#                camera arm. The tilt pins are in line with the laser line on the film.
#   LaserArm     hangs on the tilt pins. From the spot: a funnel, the beam bore, the lens pocket, the polarizer's recess.
#   LaserTail    closes the recess and holds the laser; its rim carries the polarizer's vernier.
#   PolWheel     holds the polarizer film between the arm and the tail; its rim carries marks every 5 deg.
#   LaserCollar  clamps on the laser's body and shows how far it is turned.
#   CameraArm    a light-tight tube between its walls, on four dowel pins; the board slides in it on CameraSled.
#   Stage        on three M4 screws with springs, reached from above, outside the arms.
#   Hood         lifts off; it closes the space over and beside the spot.
#
# Frames. World: the spot is the origin, x in the plane of incidence toward the camera, y along the laser line, z up,
# z = 0 at the film's top surface. Arm frame, for both arms: y as in the world, Z along the arm away from the spot (r),
# X square to both; X points up for the laser arm and down for the camera arm. An arm is printed standing on its spot
# end, so Z is up on the printer and every seat faces up.
# Units mm and degrees.

import math
import os
import sys
import time

import FreeCAD
import Part

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)
import thickness_gauge_calc as Calc

V = FreeCAD.Vector
Root = os.path.dirname(Here)
OutDir = os.path.join(Root, "CAD", "21_thickness_gauge")
Stem = "21-00_Thickness_gauge_fixture_v01"

# ---------------------------------------------------------------- numbers from the calculator

I = Calc.Inputs
Inc = float(round(Calc.Deg(math.atan(I["NFilm"]))))                # Brewster's angle rounded, as SectionSpacing does
ObjDist, ImgDist, _ = Calc.ThinLens(I["LensF"], I["Mag"])         # lens to film, lens to sensor
CylF = I["CylF"]
BeamD = I["BeamDiaMm"]
LensAperture = I["LensF"] / I["LensN"]
FieldAlong = I["SensorPx"][0] * I["PixelUm"] / I["Mag"] / 1000.0  # along the line: the sensor's long side
FieldAcross = I["SensorPx"][1] * I["PixelUm"] / I["Mag"] / 1000.0
WaistUm = I["Lambda"] * CylF * 1000.0 / (math.pi * 0.5 * BeamD * 1000.0)
RayleighMm = math.pi * WaistUm ** 2 / I["Lambda"] / 1000.0
SlabMm = I["SlabUm"] / 1000.0
SinI, CosI = math.sin(math.radians(Inc)), math.cos(math.radians(Inc))

# ---------------------------------------------------------------- bought parts

# (value, status, source). DRAWING: a dimension on the maker's drawing or page. MODEL: measured in the maker's STEP or
# lens file, so without a tolerance. ASSUMED: no maker's document read gives it. All of them are to be measured on the
# real part before anything is printed. Read 2026-12-23.
Buy = dict(
    LaserD=(11.0, "DRAWING", "Thorlabs QTN010326-E0W rev B (CPS635R); no tolerance given"),
    LaserL=(58.0, "DRAWING", "same, housing without the strain relief"),
    LaserReliefD=(8.8, "MODEL", "Thorlabs STEP of QTN010326-E0W"),
    LaserReliefL=(13.0, "MODEL", "same"),
    LaserPointingMrad=(5.0, "DRAWING", "Thorlabs QTN010326-E0W, beam to housing axis, maximum"),
    CylMountD=(25.4, "DRAWING", "Thorlabs 20045-E0W rev B (LJ1567RM-A), +0.00 / -0.10; a smooth ring, no thread"),
    CylMountT=(8.3, "DRAWING", "same"),
    CylClearD=(21.0, "DRAWING", "same, clear aperture"),
    CylFlangeBack=(100.0 - 95.75, "MODEL", "Thorlabs 20045-S03 lens file: f 100 less the back focal length 95.75"),
    CylFlatRecess=(1.27, "MODEL", "Thorlabs STEP of 20045-E0W: the flat face inside the mount's flat-side face"),
    CylFTol=(0.01, "DRAWING", "Thorlabs 20045-E0W, focal length +-1 %"),
    FilmSide=(25.0, "DRAWING", "Edmund Optics #29-479 page, +0.0 / -0.3"),
    FilmT=(0.19, "DRAWING", "same, +-0.03; the protective films may not be counted"),
    BoardSide=(32.0, "DRAWING", "innomaker U20CAM-9281M manual V11, p. 4"),
    BoardT=(1.6, "MODEL", "innomaker U20CAM-9281.stp"),
    BoardHolePitch=(28.0, "DRAWING", "innomaker manual V11, p. 4"),
    BoardHoleD=(2.1, "DRAWING", "same; the maker's STEP has 3.0, so the M2 screws get washers"),
    SeatPitch=(18.0, "DRAWING", "same"),
    BoardBackH=(4.5, "MODEL", "innomaker STEP, the USB header without its plug"),
    UsbX=(12.8, "MODEL", "innomaker STEP, header center from the board center toward its lower edge, +-0.5"),
    UsbY=(6.55, "MODEL", "same, sideways; the sign depends on the board's turn, so both sides are kept free"),
    SensorH=(1.0, "ASSUMED", "sensor plane above the board's front face"),
    UsbPlugL=(14.0, "ASSUMED", "plug and cable bend behind the board"),
    HolderH=(12.0, "ASSUMED", "Commonlands CLA019-LCP, height from the page's search text; its drawing was not read"),
    HolderSide=(13.5, "ASSUMED", "as the seat fitted by innomaker (its STEP: 13.5 square, 21.9 over the ears)"),
    HolderEars=(21.9, "ASSUMED", "same"),
    HolderEarT=(4.0, "ASSUMED", "same"),
    HolderBore=(10.0, "ASSUMED", "opening under the thread"),
    LensD=(17.0, "ASSUMED", "Commonlands CIL251, largest barrel; its drawing was not read"),
    LensFront=(12.0, "ASSUMED", "same, barrel in front of the lens's principal plane"),
    LensBack=(12.0, "ASSUMED", "same, barrel behind it"),
    SlideL=(76.0, "DRAWING", "Thorlabs TTN139856-E0W (MS10UW2)"),
    SlideW=(26.0, "DRAWING", "same"),
    SlideT=(1.0, "DRAWING", "same; other makes run to about 1.2"),
    SlideTMax=(1.2, "ASSUMED", "thickest slide"),
    SlipSide=(22.0, "DRAWING", "Thorlabs TTN139716-E0W and TTN140104-E0W (CG15CH2, CG00C2), +-0.2"),
    SlipT=(I["GlassUm"] / 1000.0, "DRAWING", "tools/thickness_gauge_calc.py, GlassUm"),
    # The owner's kits. The counts and lengths in them are not listed, so the lengths used are to be checked.
    InsertM4Hole=(5.4, "ASSUMED", "hole for the owner's M4 heat-set insert (owner, 2026-12-18); try one in PETG first"),
    InsertM4L=(6.0, "ASSUMED", "the owner's M4 insert"),
    InsertM2Hole=(3.2, "ASSUMED", "common M2 insert, 3.5 outside; not measured"),
    InsertM2L=(3.0, "ASSUMED", "same"),
    SpringOD=(7.0, "ASSUMED", "the owner's spring kit, label 0.7 x 7 x 25, 12 laps (tools/build_tip_cap.py)"),
    SpringWire=(0.7, "ASSUMED", "same"),
    SpringFree=(25.0, "ASSUMED", "same"),
    SpringLaps=(12.0, "ASSUMED", "same"),
    SpringG=(69000.0, "ASSUMED", "MPa, 302/304 spring wire (tools/build_tip_cap.py)"),
)
B = {k: v[0] for k, v in Buy.items()}

# ---------------------------------------------------------------- the fixture's own numbers

P = dict(
    TiltDeg=2.0,                    # the laser arm's fine tilt, each way
    StageUp=0.5, StageDown=1.5,     # stage travel from nominal: down for the 1 mm slab N1 on its slide
    SledTravel=5.0,                 # coarse focus, each way
    SpacerHeights=(6, 8, 10, 12),   # between the board and the lens holder
    # Laser arm (arm frame)
    ArmHalf=20.8, CheekIn=16.0, CheekLow=6.5, CheekHigh=19.0, CheekEnd=8.0,
    LowZ=4.0,                       # world height of the laser arm's cut underside
    FunnelR=14.0, BeamBore=12.0,
    LockR=80.0, TiltR=70.0, TiltY=13.0, TiltPinGap=2.0, TiltScrewL=30.0,
    ShimTotal=2.0,                  # shims 0.5 + 0.5 + 1.0, split before and behind the lens mount
    LensPocketPlay=0.2, ClampLand=0.1, HeadRoom=3.0, HeadRoomR=23.0,
    # Polarizer wheel and tail
    WheelR=30.0, WheelT=10.0, WheelPlay=0.2, FlangeHalf=33.0, NotchY=20.0, NotchX=23.0, FlangeT=7.0, FlangeBolt=27.0,
    FilmPocket=0.4, RetainerT=3.2, RetainerR=26.0, RetainerScrew=22.0, PolAperture=16.0,
    MarkMain=5.0, MarkVernier=4.5, VernierN=10, MarkW=0.8, MarkD=0.6,
    LaserStop=2.0, LaserAperture=7.0, LaserPlay=0.2, TubeR=10.5, TubeL=46.0, CollarR=17.0, CollarT=8.0,
    # Camera arm (arm frame, X down)
    CamHalf=21.0, CamFront=25.0, CamLowZ=3.5, CamMouth=14.0, CamBore=26.0, CamConeEnd=40.0, CamSquareR=82.0, CamSquare=17.7,
    SledHalf=17.5, SledPost=7.0, SledPostL=10.0, SledRingL=14.0, SledBar=8.5, SledWall=3.5,
    CamPins=((44.0, 8.0), (76.0, -8.0)), CamScrews=((54.0, -6.0), (72.0, 9.0)),        # (r, X)
    # Base (world)
    BaseTop=-22.0, BaseT=9.0, BaseX=(-94.0, 100.0), BaseY=51.0, WallIn=21.2, WallT=6.0, PostX=9.0, PostTop=45.8,
    LaserWallR=89.0, CamWallR=82.0, WallStart=32.0, WallN=14.0,
    PinD=4.0, PinPress=3.95, PinSlip=4.1, PinL=12.0, HoleM4=4.5, HoleM2=2.4,
    # Stage (world, at nominal height)
    StageL=58.0, StageHalf=14.9, GuideHalf=13.25, GuideTop=-0.4, StageBottom=-9.0, WingTop=-4.0, WingX=(13.0, 30.5),
    WingIn=34.0, StageScrews=((22.0, 42.0), (-22.0, 42.0), (0.0, -42.0)), StageScrewL=25.0, SpringPocket=1.0,
    SlipGap=5.0, WellX=(-4.0, 10.0), WellY=8.0, WellDepth=6.0,
    # Hood (world)
    HoodIn=28.0, HoodT=2.5, HoodX=36.0, RoofX=27.0, RoofT=3.0,
    # Rules
    Bed=256.0, OverhangDeg=45.0, SmallHole=6.2, MinMove=0.4, MinEngageM4=4.0, MinEngageM2=2.0, EscapeDeg=10.0,
)

PartFiles = {
    "Base": "21-11_Gauge_base_v01_not-for-print_1pcs_N0.4_PETG.step",
    "LaserArm": "21-12_Laser_arm_v01_not-for-print_1pcs_N0.4_PETG.step",
    "LaserTail": "21-13_Laser_tail_v01_not-for-print_1pcs_N0.4_PETG.step",
    "PolWheel": "21-14_Polarizer_wheel_v01_not-for-print_1pcs_N0.4_PETG.step",
    "FilmRetainer": "21-15_Film_retainer_v01_not-for-print_1pcs_N0.4_PETG.step",
    "LaserCollar": "21-16_Laser_collar_v01_not-for-print_1pcs_N0.4_PETG.step",
    "Shim05": "21-17_Lens_shim_0.5mm_v01_not-for-print_2pcs_N0.4_PETG.step",
    "Shim10": "21-18_Lens_shim_1.0mm_v01_not-for-print_1pcs_N0.4_PETG.step",
    "CameraArm": "21-19_Camera_arm_v01_not-for-print_1pcs_N0.4_PETG.step",
    "CameraSled": "21-20_Camera_sled_v01_not-for-print_1pcs_N0.4_PETG.step",
    "CameraCap": "21-21_Camera_cap_v01_not-for-print_1pcs_N0.4_PETG.step",
    "Spacer6": "21-22_Lens_spacer_6mm_v01_not-for-print_1pcs_N0.4_PETG.step",
    "Spacer8": "21-23_Lens_spacer_8mm_v01_not-for-print_1pcs_N0.4_PETG.step",
    "Spacer10": "21-24_Lens_spacer_10mm_v01_not-for-print_1pcs_N0.4_PETG.step",
    "Spacer12": "21-25_Lens_spacer_12mm_v01_not-for-print_1pcs_N0.4_PETG.step",
    "Stage": "21-26_Sample_stage_v01_not-for-print_1pcs_N0.4_PETG.step",
    "Hood": "21-27_Spot_hood_v01_not-for-print_1pcs_N0.4_PETG.step",
}
Flipped = ("Hood", "CameraSled", "CameraCap", "LaserCollar")       # printed upside down against their own frame

# Stations along the laser arm, from the spot
CylFace = CylF - B["CylFlangeBack"] - B["CylFlatRecess"]           # the mount's flat-side face with the waist on the spot
PocketR = CylFace - P["ShimTotal"] / 2.0                           # the lens pocket's shoulder
ClampR = PocketR + P["ShimTotal"] + B["CylMountT"] - P["ClampLand"]
RecessR = ClampR + P["HeadRoom"]
FlangeR = RecessR - 3.0                                            # full flange from here
ArmEnd = RecessR + P["WheelT"] + P["WheelPlay"]
LaserFront = ArmEnd + P["LaserStop"]
TubeEnd = ArmEnd + P["FlangeT"] + P["TubeL"]
CollarR0 = TubeEnd + 0.3
LaserEnd = LaserFront + B["LaserL"]
# Stations along the camera arm
SensorR = ObjDist + ImgDist
BoardFront = SensorR + B["SensorH"]
BoardBack = BoardFront + B["BoardT"]
SledRing0 = BoardBack + P["SledPostL"]
SledRing1 = SledRing0 + P["SledRingL"]
SledClampR = SledRing0 + P["SledRingL"] / 2.0
CamEnd = SledRing1 + P["SledTravel"] + 7.0
BaseBottom = P["BaseTop"] - P["BaseT"]
WallOut = P["WallIn"] + P["WallT"]


# ---------------------------------------------------------------- solids

def Cyl(r, h, p=(0, 0, 0), d=(0, 0, 1)):
    return Part.makeCylinder(r, h, V(*p), V(*d))


def Cone(r0, r1, h, p=(0, 0, 0), d=(0, 0, 1)):
    return Part.makeCone(r0, r1, h, V(*p), V(*d))


def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def PrismY(pts, y0, y1):
    """Extrude a polygon of (x, z) points along y."""
    w = Part.makePolygon([V(x, y0, z) for x, z in pts] + [V(pts[0][0], y0, pts[0][1])])
    return Part.Face(w).extrude(V(0, y1 - y0, 0))


def PrismX(pts, x0, x1):
    """Extrude a polygon of (y, z) points along x."""
    w = Part.makePolygon([V(x0, y, z) for y, z in pts] + [V(x0, pts[0][0], pts[0][1])])
    return Part.Face(w).extrude(V(x1 - x0, 0, 0))


def TearX(r, y, z, x0, x1):
    """A horizontal hole along x with a 45 deg roof toward +z, which prints without support."""
    k = r / math.sqrt(2.0)
    roof = PrismX([(y - k, z + k), (y + k, z + k), (y, z + 2 * k)], x0, x1)
    core = PrismX([(y - k, z), (y + k, z), (y + k, z + k), (y - k, z + k)], x0, x1)
    return Cyl(r, x1 - x0, (x0, y, z), (1, 0, 0)).fuse([roof, core])


def Frustum(h0, h1, z0, z1):
    def Sq(h, z):
        return Part.makePolygon([V(-h, -h, z), V(h, -h, z), V(h, h, z), V(-h, h, z), V(-h, -h, z)])
    return Part.makeLoft([Sq(h0, z0), Sq(h1, z1)], True, True)


def Fuse(first, *rest):
    return first.fuse(list(rest)).removeSplitter() if rest else first


def Cut(s, *tools):
    return s.cut(list(tools)).removeSplitter()


def Place(shape, arm, tilt=0.0):
    """From an arm frame (or the world, arm None) to the world. A positive tilt raises the incidence."""
    s = shape.copy()
    if arm == "laser":
        s.rotate(V(0, 0, 0), V(0, 1, 0), -(Inc + tilt))
    elif arm == "camera":
        s.rotate(V(0, 0, 0), V(0, 1, 0), Inc)
    return s


def ArmPoint(arm, x, z):
    """World (x, z) of a point (X, r) of an arm frame, no tilt."""
    if arm == "laser":
        return -SinI * z + CosI * x, CosI * z + SinI * x
    return SinI * z + CosI * x, CosI * z - SinI * x


def UnderCut(low, x):
    """r at which the underside, x from the arm's axis (positive down), reaches the world height low."""
    return (low + SinI * x) / CosI


# ---------------------------------------------------------------- printed parts

def BuildLaserArm():
    h, low, top = P["ArmHalf"], P["CheekLow"], P["CheekHigh"]
    prof = [(-low, -P["CheekEnd"]), (top, -P["CheekEnd"]), (h, -P["CheekEnd"] + h - top), (h, ArmEnd), (-h, ArmEnd),
            (-h, UnderCut(P["LowZ"], h)), (-low, UnderCut(P["LowZ"], low))]
    s = PrismY(prof, -h, h)
    a = P["BeamBore"] / 2.0
    f0, f1 = P["FunnelR"], P["FunnelR"] + P["CheekIn"] * 1.05     # its two roofs just steeper than 45 deg, to a ridge
    funnel = PrismX([(-P["CheekIn"], -50), (P["CheekIn"], -50), (P["CheekIn"], f0), (0, f1), (-P["CheekIn"], f0)], -h - 1, h + 1)
    s = Cut(s, funnel)
    g = P["FlangeHalf"]
    s = Fuse(s, Frustum(h, g, FlangeR - (g - h), FlangeR), Box(-g, g, -g, g, FlangeR, ArmEnd))
    lensR = (B["CylMountD"] + P["LensPocketPlay"]) / 2.0
    tools = [Cyl(a, PocketR - f0 + 0.5, (0, 0, f0)), Cyl(lensR, ClampR - PocketR + 0.01, (0, 0, PocketR)),
             Cyl(P["HeadRoomR"], RecessR - ClampR + 0.01, (0, 0, ClampR)),
             Cyl(P["WheelR"] + P["WheelPlay"], ArmEnd - RecessR + 1, (0, 0, RecessR)),
             Box(P["NotchX"], g + 1, -P["NotchY"], P["NotchY"], RecessR, ArmEnd + 1)]
    # Tilt pins, lock screws, tilt screw
    tools.append(Cyl(P["PinSlip"] / 2, 2 * h + 2, (0, -h - 1, 0), (0, 1, 0)))
    for sgn in (-1, 1):
        tools.append(Cyl(B["InsertM4Hole"] / 2, 7.0 + 1, (0, sgn * (h + 1), P["LockR"]), (0, -sgn, 0)))
    y, r = P["TiltY"], P["TiltR"]
    tools += [Cyl(P["HoleM4"] / 2, 2 * h + 2, (-h - 1, y, r), (1, 0, 0)),
              Cyl(B["InsertM4Hole"] / 2, 7.0 + 1, (-h - 1, y, r), (1, 0, 0)), TearX(4.2, y, r, 1.5, h + 1)]
    for x, yy in FlangeBolts():
        tools.append(Cyl(B["InsertM4Hole"] / 2, 8.0, (x, yy, ArmEnd - 7.0)))
    for x, yy in LensClamps():
        tools.append(Cyl(B["InsertM2Hole"] / 2, 5.0, (x, yy, ClampR - 4.0)))
    # The lens's cylinder axis is set to these two grooves, along y
    for sgn in (-1, 1):
        y0, y1 = sorted((sgn * (lensR + 0.6), sgn * (P["HeadRoomR"] - 0.5)))
        tools.append(Box(-0.4, 0.4, y0, y1, ClampR - 0.5, ClampR + 1))
    return Cut(s, *tools)


def FlangeBolts():
    b = P["FlangeBolt"]
    return [(b, b), (b, -b), (-b, b), (-b, -b)]


def LensClamps():
    r = B["CylMountD"] / 2.0 + 2.6
    return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in (0, 120, 240)]


def RimMarks(r, z0, z1, angles, depth):
    """Grooves along the axis in a rim of radius r. Angle 0 is +X (up), positive toward +y."""
    out = []
    for a in angles:
        g = Box(r - depth, r + 1, -P["MarkW"] / 2, P["MarkW"] / 2, z0, z1)
        g.rotate(V(0, 0, 0), V(0, 0, 1), a)
        out.append(g)
    return out


def BuildWheel():
    z0 = RecessR + P["WheelPlay"] / 2.0
    z1 = z0 + P["WheelT"]
    s = Cyl(P["WheelR"], P["WheelT"], (0, 0, z0))
    retZ = z1 - P["RetainerT"] - 0.2
    f = (B["FilmSide"] + 0.3) / 2.0
    tools = [Cyl(P["PolAperture"] / 2, P["WheelT"] + 2, (0, 0, z0 - 1)), Cyl(P["RetainerR"] + 0.2, 10, (0, 0, retZ)),
             Box(-f, f, -f, f, retZ - P["FilmPocket"], retZ + 1)]
    for sgn in (-1, 1):
        tools.append(Cyl(B["InsertM2Hole"] / 2, 4.5, (0, sgn * P["RetainerScrew"], retZ - 4.0)))
    n = int(round(360.0 / P["MarkMain"]))
    ang = [k * P["MarkMain"] for k in range(n)]
    tools += RimMarks(P["WheelR"], z1 - 4.0, z1 + 1, [a for a in ang if a % 15], P["MarkD"])
    tools += RimMarks(P["WheelR"], z1 - 6.5, z1 + 1, [a for a in ang if a % 15 == 0 and a], P["MarkD"])
    tools += RimMarks(P["WheelR"], z0 - 1, z1 + 1, [0.0], 2 * P["MarkD"])
    return Cut(s, *tools)


def BuildRetainer():
    z1 = RecessR + P["WheelPlay"] / 2.0 + P["WheelT"] - 0.2
    z0 = z1 - P["RetainerT"]
    s = Cyl(P["RetainerR"], P["RetainerT"], (0, 0, z0))
    tools = [Cyl(P["PolAperture"] / 2, 20, (0, 0, z0 - 5))]
    for sgn in (-1, 1):
        y = sgn * P["RetainerScrew"]
        tools += [Cyl(P["HoleM2"] / 2, 20, (0, y, z0 - 5)), Cyl(2.2, 10, (0, y, z1 - 2.1))]
    return Cut(s, *tools)


def BuildTail():
    g, z0, z1 = P["FlangeHalf"], ArmEnd, ArmEnd + P["FlangeT"]
    s = Cut(Box(-g, g, -g, g, z0, z1), Box(P["NotchX"], g + 1, -P["NotchY"], P["NotchY"], z0 - 1, z1 + 1))
    # The vernier's arch: a piece of rim with the wheel's radius
    half = P["VernierN"] * P["MarkVernier"] / 2.0 + 3.0
    k = math.tan(math.radians(half))
    wedge = Part.Face(Part.makePolygon([V(0, 0, z0), V(60, -60 * k, z0), V(60, 60 * k, z0), V(0, 0, z0)])).extrude(
        V(0, 0, P["FlangeT"]))
    s = Fuse(s, Cyl(P["WheelR"], P["FlangeT"], (0, 0, z0)).common(wedge), Cyl(P["TubeR"], TubeEnd - z0, (0, 0, z0)),
             Cone(P["TubeR"], P["CollarR"], P["CollarR"] - P["TubeR"], (0, 0, TubeEnd - 3.0 - P["CollarR"] + P["TubeR"])),
             Cyl(P["CollarR"], 3.0, (0, 0, TubeEnd - 3.0)))
    tools = [Cyl(P["LaserAperture"] / 2, 10, (0, 0, z0 - 1)),
             Cyl((B["LaserD"] + P["LaserPlay"]) / 2, 200, (0, 0, LaserFront))]
    for x, y in FlangeBolts():
        tools.append(Cyl(P["HoleM4"] / 2, 20, (x, y, z0 - 1)))
    y = (P["RetainerR"] + P["WheelR"]) / 2.0
    tools += [Cyl(B["InsertM2Hole"] / 2, 5.0, (0, y, z1 - 4.0)), Cyl(P["HoleM2"] / 2, 20, (0, y, z0 - 1))]
    tools += [Cyl(B["InsertM2Hole"] / 2, 4.0, (P["TubeR"] - 3.4, 0, LaserLockR()), (1, 0, 0)),
              Cyl(P["HoleM2"] / 2, 12.0, (0, 0, LaserLockR()), (1, 0, 0))]
    v0 = -P["VernierN"] * P["MarkVernier"] / 2.0
    tools += RimMarks(P["WheelR"], z0 - 1, z1 + 1, [v0 + i * P["MarkVernier"] for i in range(1, P["VernierN"] + 1)], P["MarkD"])
    tools += RimMarks(P["WheelR"], z0 - 1, z1 + 1, [v0], 2 * P["MarkD"])
    tools += RimMarks(P["CollarR"], TubeEnd - 4, TubeEnd + 1, [90.0], P["MarkD"])
    return Cut(s, *tools)


def LaserLockR():
    return ArmEnd + P["FlangeT"] + 20.0


def BuildCollar():
    s = Cyl(P["CollarR"], P["CollarT"], (0, 0, CollarR0))
    z = CollarR0 + P["CollarT"] / 2.0
    tools = [Cyl((B["LaserD"] + P["LaserPlay"]) / 2, 40, (0, 0, CollarR0 - 5)), Cyl(P["HoleM2"] / 2, 20, (0, 0, z), (1, 0, 0)),
             Cyl(B["InsertM2Hole"] / 2, 5.0, (P["CollarR"] - 4.0, 0, z), (1, 0, 0))]
    tools += RimMarks(P["CollarR"], CollarR0 - 1, CollarR0 + 3.0, [a for a in range(10, 360, 10)], P["MarkD"])
    tools += RimMarks(P["CollarR"], CollarR0 - 1, CollarR0 + 20.0, [90.0], P["MarkD"])
    return Cut(s, *tools)


def BuildShim(t):
    return Cyl(B["CylMountD"] / 2 - 0.1, t).cut(Cyl(11.0, 10, (0, 0, -1)))


def BuildCameraArm():
    h, r0 = P["CamHalf"], P["CamFront"]
    xLow = (CosI * r0 - P["CamLowZ"]) / SinI                       # X where the front face meets the height CamLowZ
    s = PrismY([(-h, r0), (xLow, r0), (h, UnderCut(P["CamLowZ"], h)), (h, CamEnd), (-h, CamEnd)], -h, h)
    q, sq = P["CamSquare"], P["CamSquareR"]
    tools = [Cone(P["CamMouth"] / 2, P["CamBore"] / 2, P["CamConeEnd"] - r0, (0, 0, r0)), Cyl(P["CamMouth"] / 2, 2, (0, 0, r0 - 1)),
             Cyl(P["CamBore"] / 2, sq - P["CamConeEnd"] + 1, (0, 0, P["CamConeEnd"])), Box(-q, q, -q, q, sq, CamEnd + 1)]
    w, t = P["HoleM4"] / 2, P["SledTravel"]
    a, b = SledClampR - t - w, SledClampR + t
    tools.append(PrismX([(-w, a), (w, a), (w, b), (0, b + w * 1.5), (-w, b)], -h - 1, -q + 1))
    for sgn in (-1, 1):
        for r, x in P["CamPins"]:
            tools.append(Cyl(P["PinSlip"] / 2, 7.0, (x, sgn * (h + 1), r), (0, -sgn, 0)))
        for r, x in P["CamScrews"]:
            tools.append(Cyl(B["InsertM4Hole"] / 2, 8.0, (x, sgn * (h + 1), r), (0, -sgn, 0)))
    for x, y in CapScrews():
        tools.append(Cyl(B["InsertM2Hole"] / 2, 5.0, (x, y, CamEnd - 4.0)))
    return Cut(s, *tools)


def CapScrews():
    k = (P["CamHalf"] + P["CamSquare"]) / 2.0 + 0.1
    return [(k - 0.4, k - 0.4), (-k + 0.4, -k + 0.4)]


def BuildSled():
    h, w = P["SledHalf"], P["SledWall"]
    s = Box(-h, h, -h, h, SledRing0, SledRing1)
    s = s.cut(Box(-h + P["SledBar"], h - w, -h + w, h - w, SledRing0 - 1, SledRing1 + 1))
    c = B["BoardHolePitch"] / 2.0
    k = P["SledPost"] / 2.0
    posts = [Box(x - k, x + k, y - k, y + k, BoardBack, SledRing1) for x in (-c, c) for y in (-c, c)]
    s = Fuse(s, *posts)
    u = B["UsbY"] + 4.15 + 1.0                                     # room for the USB header and its plug, either way round
    tools = [Box(0, B["UsbX"] + 1.65 + 1.0, -u, u, BoardBack - 1, SledRing1 + 1)]
    tools += [Cyl(B["InsertM2Hole"] / 2, 5.0, (x, y, BoardBack - 1)) for x in (-c, c) for y in (-c, c)]
    tools += [Cyl(P["HoleM2"] / 2, 8.0, (x, y, BoardBack - 1)) for x in (-c, c) for y in (-c, c)]
    tools.append(Cyl(B["InsertM4Hole"] / 2, 8.0, (-h - 1, 0, SledClampR), (1, 0, 0)))
    return Cut(s, *tools)


def BuildCap():
    h, q = P["CamHalf"], P["CamSquare"] - 0.2
    s = Fuse(Box(-h, h, -h, h, CamEnd, CamEnd + 3.0), Box(-q, q, -q, q, CamEnd - 4.0, CamEnd))
    tools = [Box(q - 9.0, h + 1, -3.0, 3.0, CamEnd - 5, CamEnd + 4)]               # cable notch at the lower edge
    for x, y in CapScrews():
        tools += [Cyl(P["HoleM2"] / 2, 20, (x, y, CamEnd - 10)), Cyl(3.0, 6.0, (x, y, CamEnd - 6.0))]
    return Cut(s, *tools)


def BuildSpacer(t):
    a = B["HolderSide"] / 2.0
    s = Fuse(Box(-a, a, -a, a, 0, t), Box(-3.0, 3.0, -B["HolderEars"] / 2, B["HolderEars"] / 2, 0, t))
    k = B["HolderBore"] / 2.0
    tools = [Box(-k, k, -k, k, -1, t + 1)]
    tools += [Cyl(P["HoleM2"] / 2, t + 2, (0, sgn * B["SeatPitch"] / 2, -1)) for sgn in (-1, 1)]
    return Cut(s, *tools)


def TiltContact():
    """The dowel pin the tilt screw stands on: its axis in the laser arm's frame at zero tilt, and in the world."""
    x = -P["ArmHalf"] - P["TiltPinGap"] - 2.0 - P["PinD"] / 2.0
    wx, wz = ArmPoint("laser", x, P["TiltR"])
    return x, wx, wz


def BuildBase():
    top, w0, w1 = P["BaseTop"], P["WallIn"], WallOut
    s = Box(P["BaseX"][0], P["BaseX"][1], -P["BaseY"], P["BaseY"], BaseBottom, top)
    r, n, x0 = P["LaserWallR"], P["WallN"], P["WallStart"]
    a, b = ArmPoint("laser", n, r), ArmPoint("laser", -P["ArmHalf"], r)
    topAt = (x0 * CosI + n) / SinI                                 # the line X = n above the arm's axis, at |x| = WallStart
    xEnd = -(r - CosI * 26.0) / SinI                               # the end line's x at z = 26
    laser = [(-x0, top - 1), (xEnd, top - 1), (xEnd, 26.0), b, a, (-x0, topAt)]
    r = P["CamWallR"]
    a, b = ArmPoint("camera", -n, r), ArmPoint("camera", P["CamHalf"], r)
    cam = [(x0, top - 1), (b[0] + 4, top - 1), (b[0] + 4, b[1] - 4 * SinI / CosI * 0 - 6), b, a, (x0, topAt)]
    solids = []
    for y0, y1 in ((w0, w1), (-w1, -w0)):
        solids += [PrismY(laser, y0, y1), PrismY(cam, y0, y1), Box(-P["PostX"], P["PostX"], y0, y1, top - 1, P["PostTop"])]
    # Corbel under the tilt screw, 45 deg underneath, with a groove for the dowel pin
    _, px, pz = TiltContact()
    ct = pz - 0.3
    y0 = P["TiltY"] - 6.6
    solids.append(PrismX([(y0, ct), (w0 + 1, ct), (w0 + 1, ct - 3 - (w0 + 1 - y0) * 1.02), (y0, ct - 3)], px - 9, px + 9))
    s = Fuse(s, *solids)
    tools = [Cyl(P["PinPress"] / 2, 2 * w1 + 4, (0, -w1 - 2, 0), (0, 1, 0)),
             Cyl(P["PinPress"] / 2, P["PinL"] + 0.4, (px, y0 + 0.4, pz), (0, 1, 0)),
             Box(px - P["PinPress"] / 2, px + P["PinPress"] / 2, y0 + 0.4, y0 + 0.8 + P["PinL"], pz, ct + 1)]
    # Lock slots, square to the arm at LockR
    e = P["LockR"] * math.radians(P["TiltDeg"]) + 0.8
    for y in (-w1 - 1, w0 - 1):
        slot = Box(-e, e, y, y + P["WallT"] + 2, P["LockR"] - P["HoleM4"] / 2, P["LockR"] + P["HoleM4"] / 2)
        slot = slot.fuse([Cyl(P["HoleM4"] / 2, P["WallT"] + 2, (x, y, P["LockR"]), (0, 1, 0)) for x in (-e, e)])
        tools.append(Place(slot, "laser"))
        for r, x in P["CamPins"]:
            tools.append(Place(Cyl(P["PinPress"] / 2, P["WallT"] + 2, (x, y, r), (0, 1, 0)), "camera"))
        for r, x in P["CamScrews"]:
            tools.append(Place(Cyl(P["HoleM4"] / 2, P["WallT"] + 2, (x, y, r), (0, 1, 0)), "camera"))
    for x, y in P["StageScrews"]:
        tools += [Cyl(B["SpringOD"] / 2 + 0.4, 10, (x, y, top - P["SpringPocket"])),
                  Cyl(B["InsertM4Hole"] / 2, 20, (x, y, top - P["SpringPocket"] - 7.0)), Cyl(P["HoleM4"] / 2, 40, (x, y, BaseBottom - 1))]
    return Cut(s, *tools)


def BuildStage():
    b, half = P["StageBottom"], P["StageHalf"]
    seat = -B["SlideT"]
    s = Box(-P["StageL"], P["StageL"], -half, half, b, P["GuideTop"])
    s = s.cut(Box(-P["StageL"] - 1, P["StageL"] + 1, -P["GuideHalf"], P["GuideHalf"], seat, 5))
    x0, x1 = P["WingX"]
    out = P["BaseY"] - 1.0
    wings = [Box(x0, x1, -out, out, b, P["WingTop"]), Box(-x1, -x0, -out, out, b, P["WingTop"]),
             Box(-x1, x1, P["WingIn"], out, b, P["WingTop"]), Box(-x1, x1, -out, -P["WingIn"], b, P["WingTop"])]
    s = Fuse(s, *wings)
    # The channel between the guides goes through the wings
    tools = [Box(-P["StageL"] - 1, P["StageL"] + 1, -P["GuideHalf"], P["GuideHalf"], seat, 5),
             Box(P["WellX"][0], P["WellX"][1], -P["WellY"], P["WellY"], seat - P["WellDepth"], 5)]
    tools += [Cyl(P["HoleM4"] / 2, 30, (x, y, b - 1)) for x, y in P["StageScrews"]]
    for k in range(-10, 11):                                       # marks every 2 mm on the guides, wider every 10
        w = 0.7 if k % 5 == 0 else 0.4
        tools.append(Box(2.0 * k - w, 2.0 * k + w, -half - 1, half + 1, P["GuideTop"] - 0.5, 5))
    return Cut(s, *tools)


def BuildHood():
    y0, y1, z0 = P["HoodIn"], P["HoodIn"] + P["HoodT"], 0.0
    top = P["PostTop"] + 0.2
    solids = [Box(-P["RoofX"], P["RoofX"], -y1, y1, top, top + P["RoofT"])]
    for sgn in (-1, 1):
        a, b = sorted((sgn * y0, sgn * y1))
        solids.append(Box(-P["HoodX"], P["HoodX"], a, b, z0, top + P["RoofT"]))
        for x in (-1, 1):                                          # ribs that hold the hood on the posts along x
            u0, u1 = sorted((x * (P["PostX"] + 0.3), x * (P["PostX"] + 2.3)))
            c, d = sorted((sgn * (y0 - 3.0), sgn * (y0 + 0.5)))
            solids.append(Box(u0, u1, c, d, 6.0, top + 0.5))
    s = Fuse(*solids)
    return Cut(s, Box(-3.0, 3.0, -y1 - 1, y1 + 1, -1.0, 3.0))      # clear of the tilt pins' ends


# ---------------------------------------------------------------- bought parts as reference solids

def RefLaser():
    return Fuse(Cyl(B["LaserD"] / 2, B["LaserL"], (0, 0, LaserFront)),
                Cyl(B["LaserReliefD"] / 2, B["LaserReliefL"], (0, 0, LaserEnd))).cut(Cyl(2.5, 2.5, (0, 0, LaserFront)))


def RefCylLens():
    ring = Cyl(B["CylMountD"] / 2, B["CylMountT"], (0, 0, CylFace)).cut(Cyl(B["CylClearD"] / 2, 20, (0, 0, CylFace - 1)))
    return ring


def RefBoard():
    a, c = B["BoardSide"] / 2, B["BoardHolePitch"] / 2
    s = Box(-a, a, -a, a, BoardFront, BoardBack)
    s = Fuse(s, Box(B["UsbX"] - 1.65, B["UsbX"] + 1.65, -B["UsbY"] - 4.15, -B["UsbY"] + 4.15, BoardBack, BoardBack + B["BoardBackH"]))
    tools = [Cyl(B["BoardHoleD"] / 2, 10, (x, y, BoardFront - 1)) for x in (-c, c) for y in (-c, c)]
    tools += [Cyl(1.1, 10, (0, sgn * B["SeatPitch"] / 2, BoardFront - 1)) for sgn in (-1, 1)]
    return Cut(s, *tools)


def RefHolder(spacer):
    a, top = B["HolderSide"] / 2, BoardFront - spacer
    s = Fuse(Box(-a, a, -a, a, top - B["HolderH"], top),
             Box(-3.0, 3.0, -B["HolderEars"] / 2, B["HolderEars"] / 2, top - B["HolderEarT"], top))
    tools = [Cyl(6.0, 40, (0, 0, top - B["HolderH"] - 1))]
    tools += [Cyl(1.0, 20, (0, sgn * B["SeatPitch"] / 2, top - B["HolderEarT"] - 1)) for sgn in (-1, 1)]
    return Cut(s, *tools)


def RefLens(spacer):
    """The M12 lens: its large barrel in front of the holder, its 12 mm thread inside."""
    front, back = ObjDist - B["LensFront"], ObjDist + B["LensBack"]
    holderTop = BoardFront - spacer - B["HolderH"]
    s = Cyl(B["LensD"] / 2, min(back, holderTop) - front, (0, 0, front))
    if back > holderTop:
        s = Fuse(s, Cyl(5.98, back - holderTop + 0.01, (0, 0, holderTop - 0.01)))
    return s


# Screws: name, frame, size, length, the point under the head, the drive direction, washer thickness, the insert's outer
# end (distance along the drive from the point under the head), whether it is an adjuster (reached with everything
# fitted), and the parts that are fitted when it is first driven (None: everything).
HeadM = {4: (7.0, 4.0), 2: (3.8, 2.0)}


def Screws():
    out = []

    def Add(name, frame, size, length, p, d, insertAt, parts=None, washer=0.0):
        out.append(dict(Name=name, Frame=frame, Size=size, Length=length, P=V(*p), D=V(*d), InsertAt=insertAt,
                        Parts=parts, Washer=washer))
    h, w1 = P["ArmHalf"], WallOut
    for sgn in (-1, 1):
        s = "+y" if sgn > 0 else "-y"
        Add("Lock screw " + s, "laser", 4, 12.0, (0, sgn * (w1 + 0.8), P["LockR"]), (0, -sgn, 0), w1 + 0.8 - h, None, 0.8)
        for i, (r, x) in enumerate(P["CamScrews"]):
            Add("Camera arm screw %d %s" % (i + 1, s), "camera", 4, 12.0, (x, sgn * w1, r), (0, -sgn, 0), w1 - P["CamHalf"])
    x, _, _ = TiltContact()
    tip = x + P["PinD"] / 2.0
    Add("Tilt screw", "laser", 4, P["TiltScrewL"], (tip + P["TiltScrewL"], P["TiltY"], P["TiltR"]), (-1, 0, 0),
        tip + P["TiltScrewL"] + h - 7.0)
    for i, (xx, y) in enumerate(FlangeBolts()):
        Add("Tail screw %d" % (i + 1), "laser", 4, 12.0, (xx, y, ArmEnd + P["FlangeT"]), (0, 0, -1), P["FlangeT"])
    for i, (xx, y) in enumerate(LensClamps()):
        Add("Lens clamp %d" % (i + 1), "laser", 2, 4.0, (xx, y, ClampR + P["ClampLand"] + 0.3), (0, 0, -1),
            P["ClampLand"] + 0.3, ("LaserArm", "CylLens"), 0.3)
    zR = RecessR + P["WheelPlay"] / 2.0 + P["WheelT"] - 0.2 - 2.1
    retZ = RecessR + P["WheelPlay"] / 2.0 + P["WheelT"] - P["RetainerT"] - 0.2
    for sgn in (-1, 1):
        Add("Film screw %s" % ("+y" if sgn > 0 else "-y"), "laser", 2, 4.0, (0, sgn * P["RetainerScrew"], zR), (0, 0, -1),
            zR - retZ, ("PolWheel", "FilmRetainer"))
    y = (P["RetainerR"] + P["WheelR"]) / 2.0
    tip = RecessR + P["WheelPlay"] / 2.0 + P["WheelT"]
    Add("Polarizer lock", "laser", 2, 10.0, (0, y, tip + 10.0), (0, 0, -1), tip + 10.0 - ArmEnd - P["FlangeT"])
    rL = B["LaserD"] / 2.0
    Add("Laser lock", "laser", 2, 8.0, (rL + 8.0, 0, LaserLockR()), (-1, 0, 0), rL + 8.0 - (P["TubeR"] - 0.4))
    Add("Collar screw", "laser", 2, 12.0, (rL + 12.0, 0, CollarR0 + P["CollarT"] / 2), (-1, 0, 0), rL + 12.0 - P["CollarR"])
    Add("Sled clamp", "camera", 4, 10.0, (-P["CamHalf"] - 0.8, 0, SledClampR), (1, 0, 0),
        P["CamHalf"] + 0.8 - P["SledHalf"], None, 0.8)
    c = B["BoardHolePitch"] / 2.0
    for i, (xx, y) in enumerate([(x, y) for x in (-c, c) for y in (-c, c)]):
        Add("Board screw %d" % (i + 1), "camera", 2, 6.0, (xx, y, BoardFront - 0.3), (0, 0, 1), 0.3 + B["BoardT"],
            ("CameraSled", "CameraBoard", "LensHolder", "LensSpacer"), 0.3)
    for i, (xx, y) in enumerate(CapScrews()):
        Add("Cap screw %d" % (i + 1), "camera", 2, 6.0, (xx, y, CamEnd + 3.0), (0, 0, -1), 3.0)
    for i, (xx, y) in enumerate(P["StageScrews"]):
        Add("Stage screw %d" % (i + 1), None, 4, P["StageScrewL"], (xx, y, P["WingTop"]), (0, 0, -1),
            P["WingTop"] - P["BaseTop"] + P["SpringPocket"])
    return out


Adjusters = ("Lock screw", "Tilt screw", "Polarizer lock", "Laser lock", "Collar screw", "Sled clamp", "Stage screw")


def ScrewSolid(s):
    hd, hh = HeadM[s["Size"]]
    p, d = s["P"], s["D"]
    shank = Part.makeCylinder(s["Size"] / 2.0 - 0.02, s["Length"], p, d)
    head = Part.makeCylinder(hd / 2.0, hh, p, V(-d.x, -d.y, -d.z))
    return shank.fuse(head).removeSplitter()


def WasherSolid(s):
    od, bore = (9.0, 4.3) if s["Size"] == 4 else (5.0, 2.2)
    return Part.makeCylinder(od / 2, s["Washer"], s["P"], s["D"]).cut(
        Part.makeCylinder(bore / 2, 5, s["P"] - s["D"], s["D"]))


def InsertSpan(s):
    L = B["InsertM4L"] if s["Size"] == 4 else B["InsertM2L"]
    return s["InsertAt"], s["InsertAt"] + L


def InsertSolid(s):
    a, b = InsertSpan(s)
    od = B["InsertM4Hole"] if s["Size"] == 4 else B["InsertM2Hole"]
    p = s["P"] + V(s["D"].x * a, s["D"].y * a, s["D"].z * a)
    ring = Part.makeCylinder(od / 2 - 0.005, b - a, p, s["D"])
    return ring.cut(Part.makeCylinder(s["Size"] / 2.0, b - a, p, s["D"]))


def Pins():
    out = []
    y0 = WallOut + 0.5 - P["PinL"]
    for sgn in (-1, 1):
        s = "+y" if sgn > 0 else "-y"
        out.append(("Tilt pin " + s, None, Cyl(P["PinD"] / 2, P["PinL"], (0, sgn * y0, 0), (0, sgn, 0))))
        for i, (r, x) in enumerate(P["CamPins"]):
            out.append(("Camera pin %d %s" % (i + 1, s), "camera", Cyl(P["PinD"] / 2, P["PinL"], (x, sgn * y0, r), (0, sgn, 0))))
    _, px, pz = TiltContact()
    out.append(("Tilt screw seat pin", None, Cyl(P["PinD"] / 2, P["PinL"], (px, P["TiltY"] - 6.0, pz), (0, 1, 0))))
    return out


def Springs(dz=0.0):
    out = []
    z0 = P["BaseTop"] - P["SpringPocket"]
    for i, (x, y) in enumerate(P["StageScrews"]):
        L = P["StageBottom"] + dz - z0
        out.append(("Stage spring %d" % (i + 1), Cyl(B["SpringOD"] / 2, L, (x, y, z0)).cut(
            Cyl(B["SpringOD"] / 2 - B["SpringWire"], L, (x, y, z0)))))
    return out


# ---------------------------------------------------------------- the model

def BuildAll():
    """Every solid in its own frame: name -> (frame, kind, shape). kind: print, bought, kit."""
    m = {}
    for n, f, s in (("Base", None, BuildBase()), ("LaserArm", "laser", BuildLaserArm()), ("LaserTail", "laser", BuildTail()),
                    ("PolWheel", "laser", BuildWheel()), ("FilmRetainer", "laser", BuildRetainer()),
                    ("LaserCollar", "laser", BuildCollar()), ("CameraArm", "camera", BuildCameraArm()),
                    ("CameraSled", "camera", BuildSled()), ("CameraCap", "camera", BuildCap()), ("Stage", None, BuildStage()),
                    ("Hood", None, BuildHood())):
        m[n] = (f, "print", s)
    half = P["ShimTotal"] / 2.0
    a = BuildShim(1.0)
    a.translate(V(0, 0, PocketR))
    b = BuildShim(0.5).fuse(Moved(BuildShim(0.5), (0, 0, 0.5))).removeSplitter()
    b.translate(V(0, 0, PocketR + half + B["CylMountT"]))
    m["ShimFront"], m["ShimBack"] = ("laser", "print", a), ("laser", "print", b)
    sp = P["SpacerHeights"][-1]
    m["LensSpacer"] = ("camera", "print", Moved(BuildSpacer(sp), (0, 0, BoardFront - sp)))
    m["Laser"] = ("laser", "bought", RefLaser())
    m["CylLens"] = ("laser", "bought", RefCylLens())
    f = B["FilmSide"] / 2.0
    zf = RecessR + P["WheelPlay"] / 2.0 + P["WheelT"] - P["RetainerT"] - 0.2 - P["FilmPocket"]
    m["PolarizerFilm"] = ("laser", "bought", Box(-f, f, -f, f, zf, zf + B["FilmT"]))
    m["CameraBoard"] = ("camera", "bought", RefBoard())
    m["LensHolder"] = ("camera", "bought", RefHolder(sp))
    m["CameraLens"] = ("camera", "bought", RefLens(sp))
    g, L, W, T = P["SlipGap"] / 2, B["SlideL"], B["SlideW"] / 2, B["SlideT"]
    for n, x in (("SlideLeft", -g - L), ("SlideRight", g)):
        m[n] = (None, "sample", Box(x, x + L, -W, W, -T, 0))
    c = B["SlipSide"] / 2
    m["CoverGlass"] = (None, "sample", Box(-c, c, -c, c, 0, B["SlipT"]))
    for s in Screws():
        m[s["Name"]] = (s["Frame"], "kit", ScrewSolid(s))
        if s["Washer"]:
            m[s["Name"] + " washer"] = (s["Frame"], "kit", WasherSolid(s))
        m[s["Name"] + " insert"] = (s["Frame"], "kit", InsertSolid(s))
    for n, fr, s in Pins():
        m[n] = (fr, "kit", s)
    for n, s in Springs():
        m[n] = (None, "kit", s)
    return m


def Moved(s, v):
    s = s.copy()
    s.translate(V(*v))
    return s


SledGroup = ("CameraSled", "CameraBoard", "LensHolder", "CameraLens", "LensSpacer", "Board screw", "Sled clamp")
StageGroup = ("Stage", "SlideLeft", "SlideRight", "CoverGlass")


def InGroup(name, group):
    return any(name == g or name.startswith(g + " ") for g in group)


def World(m, tilt=0.0, stage=0.0, sled=0.0):
    """Every solid in the world for one state of the adjusters."""
    out = {}
    for n, (f, kind, s) in m.items():
        if f == "camera" and sled and InGroup(n, SledGroup):
            s = Moved(s, (0, 0, sled))
        w = Place(s, f, tilt)
        if stage and (n in StageGroup or (n.startswith("Stage screw") and not n.endswith("insert"))):
            w = Moved(w, (0, 0, stage))
        out[n] = w
    if stage:
        out.update(dict(Springs(stage)))
    if tilt:                                                       # the tilt screw turns to stay on its pin
        s = [q for q in Screws() if q["Name"] == "Tilt screw"][0]
        s = dict(s, P=s["P"] + V(TiltScrewMove(tilt), 0, 0))
        out["Tilt screw"] = Place(ScrewSolid(s), "laser", tilt)
    return out


def TiltScrewMove(tilt):
    """How far the tilt screw goes up in the arm (+X) so that its flat tip touches the seat pin at this tilt."""
    x, wx, wz = TiltContact()
    a = math.radians(Inc + tilt)
    return (wx * math.cos(a) + wz * math.sin(a)) - x


# ---------------------------------------------------------------- checks

class Log:
    def __init__(self):
        self.Lines, self.Bad = [], 0

    def Say(self, ok, text):
        self.Bad += not ok
        self.Lines.append(("  ok   " if ok else "  FAIL ") + text)
        print(self.Lines[-1], flush=True)

    def Note(self, text):
        self.Lines.append(text)
        print(text, flush=True)


def BoxGap(a, b):
    p, q = a.BoundBox, b.BoundBox
    return max(p.XMin - q.XMax, q.XMin - p.XMax, p.YMin - q.YMax, q.YMin - p.YMax, p.ZMin - q.ZMax, q.ZMin - p.ZMax)


def Overlap(a, b):
    return 0.0 if BoxGap(a, b) > 0 else a.common(b).Volume


def Gap(a, b, enough):
    """Distance, or the bounding boxes' gap when that is already more than enough."""
    g = BoxGap(a, b)
    return g if g > enough else a.distToShape(b)[0]


def PressFit(a, b):
    """Pairs that overlap on purpose: a 4.0 pin in a 3.95 hole of the base."""
    return "Base" in (a, b) and (" pin" in a or " pin" in b)


def Overlaps(w, first=None, second=None):
    """Pairs that share volume: all pairs, or only those of one solid from each group."""
    bad, keys = [], list(w)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if first is not None and not ((a in first and b in second) or (b in first and a in second)):
                continue
            v = Overlap(w[a], w[b])
            lim = 0.25 * math.pi * (P["PinD"] ** 2 - P["PinPress"] ** 2) * P["PinL"] + 0.5 if PressFit(a, b) else 0.01
            if v > lim:
                bad.append("%s / %s %.2f mm^3" % (a, b, v))
    return bad


def AxisFaces(shape, radius, along):
    """Axis points of the cylinder faces of this radius along a direction."""
    out = []
    for f in shape.Faces:
        s = f.Surface
        if isinstance(s, Part.Cylinder) and abs(s.Radius - radius) < 1e-6 and abs(abs(s.Axis.dot(along)) - 1) < 1e-9:
            out.append(s.Center)
    return out


def OffAxis(points, p, d):
    """Largest distance of axis points from the line through p along d."""
    return max((q - p).cross(d).Length for q in points)


def CheckOptics(m, log):
    log.Note("Optics (every design number from tools/thickness_gauge_calc.py; measured on the solids)")
    dirs = {"laser": V(-SinI, 0, CosI), "camera": V(SinI, 0, CosI)}
    o, ey = V(0, 0, 0), V(0, 1, 0)
    base = m["Base"][2]
    pins = AxisFaces(base, P["PinPress"] / 2, ey)
    tilt = [q for q in pins if abs(q.x) < 5 and abs(q.z) < 5]
    log.Say(len(tilt) >= 2 and OffAxis(tilt, o, ey) < 1e-6,
            "the base's %d tilt pin holes are on the line's axis (y, at the film's top surface)" % len(tilt))
    arm = m["LaserArm"][2]
    holes = AxisFaces(arm, P["PinSlip"] / 2, ey)
    log.Say(len(holes) >= 2 and OffAxis(holes, o, ey) < 1e-6, "the laser arm's tilt pin holes are on the same axis")
    for t in (-P["TiltDeg"], 0.0, P["TiltDeg"]):
        w = Place(arm, "laser", t)
        a = math.radians(Inc + t)
        u = V(-math.sin(a), 0, math.cos(a))
        q = AxisFaces(w, P["BeamBore"] / 2, u)
        if not q:
            log.Say(False, "tilt %+.0f: no beam bore found along %.1f deg" % (t, Inc + t))
            continue
        hit = q[0] - V(u.x, u.y, u.z).multiply(q[0].z / u.z)       # the bore's axis at the film's top surface
        log.Say(hit.Length < 1e-6, "tilt %+.0f deg: incidence %.1f deg, the beam's axis meets the film %.4f mm from the pins' axis" % (
            t, Inc + t, hit.Length))
    cam = Place(m["CameraArm"][2], "camera")
    q = AxisFaces(cam, P["CamBore"] / 2, dirs["camera"])
    log.Say(bool(q) and OffAxis(q, o, dirs["camera"]) < 1e-6, "the camera arm's axis is at %.1f deg and meets the film at the same point" % Inc)
    camPins = AxisFaces(cam, P["PinSlip"] / 2, ey)
    basePins = [p for p in pins if p.x > 20]
    worst = max(min(math.hypot(a.x - b.x, a.z - b.z) for b in basePins) for a in camPins)
    r, x = zip(*P["CamPins"])
    span = math.hypot(r[1] - r[0], x[1] - x[0])
    log.Say(len(camPins) >= 4 and worst < 1e-6, "its pin holes match the base's (%.4f mm); %.1f mm apart, so 0.1 mm of hole error is %.2f deg" % (
        worst, span, math.degrees(0.1 / span)))
    # waist
    lens = m["CylLens"][2].BoundBox
    focus = lens.ZMin + B["CylFlatRecess"] + B["CylFlangeBack"]
    log.Say(abs(focus - CylF) < 0.01, "the cylindrical lens (f %.0f) puts the waist %.3f mm from the film with 1.0 of the %.1f mm of shims in front" % (
        CylF, abs(focus - CylF), P["ShimTotal"]))
    tol = B["CylFTol"] * CylF
    log.Say(P["ShimTotal"] / 2 >= tol - 1e-9 and 0.25 < RayleighMm / 2, "the shims move it +-%.1f mm in 0.5 steps: enough for the "
            "lens's +-%.1f mm of focal length, with at most 0.25 left against a Rayleigh range of +-%.2f" % (P["ShimTotal"] / 2, tol, RayleighMm))
    log.Note("       the red shift of this lens's focus (n 1.5168 at 588 nm, 1.5151 at 635 nm) is +%.2f mm; the shims take it" % (
        CylF * (0.5168 / 0.5151 - 1)))
    # camera
    sensor = m["CameraBoard"][2].BoundBox.ZMin - B["SensorH"]
    log.Say(abs(sensor - ObjDist - ImgDist) < 1e-6, "sensor at %.1f from the film: working distance %.1f + image distance %.1f at M %.2f; the sled "
            "moves it +-%.0f" % (sensor, ObjDist, ImgDist, I["Mag"], P["SledTravel"]))
    s70 = Calc.Spacing(I["DNominal"], Inc, I["NFilm"]) / 1000.0
    slab = Calc.Spacing(I["SlabUm"], Inc, I["NFilm"]) / 1000.0
    log.Say(FieldAlong >= BeamD and FieldAcross / 2 > slab, "field %.2f along the line (line %.1f long) x %.2f across: the 1 mm slab's lines are %.2f "
            "apart, a %.0f um layer's %.3f" % (FieldAlong, BeamD, FieldAcross, slab, I["DNominal"], s70))
    drift = B["LaserPointingMrad"] / 1000.0 * CylF
    log.Say(drift < FieldAcross / 2, "the laser may point %.0f mrad off its body: turning it for power moves the line up to %.2f mm, inside the "
            "field's half height %.2f; set the power before the height mark" % (B["LaserPointingMrad"], drift, FieldAcross / 2))


def LightPaths(tilt, stage):
    """The incoming beam and the camera's view as solids in the world."""
    r = BeamD / 2.0 * 1.5
    beam = Cyl(r, LaserFront - PocketR - 1.0, (0, 0, PocketR + 1.0))
    wedge = Part.makeLoft([Part.makePolygon([V(-a, -r, z), V(a, -r, z), V(a, r, z), V(-a, r, z), V(-a, -r, z)])
                           for a, z in ((0.2, 4.0), (r, PocketR + 1.0))], True, True)
    beam = Place(beam, "laser", tilt), Place(wedge, "laser", tilt)
    a, b, c = FieldAcross / 2, FieldAlong / 2, LensAperture / 2
    end = ObjDist - B["LensFront"] - 0.5
    view = []
    for z in (10.0, end):
        k = z / ObjDist
        x, y = a * (1 - k) + c * k, b * (1 - k) + c * k
        view.append(Part.makePolygon([V(-x, -y, z), V(x, -y, z), V(x, y, z), V(-x, y, z), V(-x, -y, z)]))
    return list(beam) + [Place(Part.makeLoft(view, True, True), "camera")]


def CheckStates(m, log):
    log.Note("States: tilt -%.0f, 0, +%.0f deg; stage %.1f down, nominal, %.1f up; sled +-%.0f" % (
        P["TiltDeg"], P["TiltDeg"], P["StageDown"], P["StageUp"], P["SledTravel"]))
    w0 = World(m)
    bad = Overlaps(w0)
    log.Say(not bad, "nominal: no two of the %d solids overlap%s" % (len(w0), "" if not bad else ": " + "; ".join(bad)))
    ctl = Overlap(Moved(w0["LaserArm"], (3, 0, 0)), w0["Base"]) + Overlap(Moved(w0["LaserArm"], (0, 1, 0)), w0["Base"])
    log.Say(ctl > 1.0, "control: the laser arm moved by 3 along x and by 1 along y does overlap (%.0f mm^3)" % ctl)
    ctl = Moved(w0["LaserArm"], (0, 0, -4))
    log.Say(min(Overlap(ctl, w0["Stage"]), 1.0) >= 1.0, "control: the laser arm lowered by 4 hits the stage")


def CheckMoves(m, tilts, log):
    """The laser arm's tilts against everything fixed, and each with the stage at its three heights."""
    laser = {n for n, (f, k, s) in m.items() if f == "laser"}
    onStage = {n for n in m if n in StageGroup or n.startswith("Stage s")}
    fixed = set(m) - laser - onStage
    for t in tilts:
        for dz in (-P["StageDown"], 0.0, P["StageUp"]):
            w = World(m, t, dz)
            bad = Overlaps(w, laser, onStage)
            if dz == 0.0:
                bad += Overlaps(w, laser, fixed)
            if t == 0.0:
                bad += Overlaps(w, onStage, fixed)
            worst = (9e9, "")
            for a in ("LaserArm", "LaserTail"):
                for b in ("CameraArm", "Stage", "SlideLeft", "SlideRight", "CoverGlass", "Hood"):
                    worst = min(worst, (Gap(w[a], w[b], 3.0), "%s to %s" % (a, b)))
            for b in ("Base", "CameraArm", "Hood"):
                worst = min(worst, (Gap(w["Stage"], w[b], 3.0), "Stage to %s" % b))
            log.Say(not bad and worst[0] >= P["MinMove"], "tilt %+.0f, stage %+.1f: no overlap, least gap between moving parts %.2f (%s)%s" % (
                t, dz, worst[0], worst[1], "" if not bad else "; " + "; ".join(bad)))
            blocked = []
            for i, p in enumerate(LightPaths(t, dz)):
                for n, s in w.items():
                    if n in ("PolarizerFilm", "CoverGlass", "SlideLeft", "SlideRight", "Laser"):
                        continue
                    if Overlap(p, s) > 1e-3:
                        blocked.append("%s by %s" % (("beam", "focused beam", "camera's view")[i], n))
            log.Say(not blocked, "  light path free (beam at 1.5 x its diameter, the camera's full field and aperture)%s" % (
                "" if not blocked else ": " + ", ".join(blocked)))


def CheckSled(m, log):
    w0 = World(m)
    sled = {n for n in m if InGroup(n, SledGroup)}
    for d in (-P["SledTravel"], P["SledTravel"]):
        w = World(m, sled=d)
        bad = Overlaps(w, sled, set(m) - sled)
        g = min(Gap(w[a], w["CameraArm"], 3.0) for a in ("CameraBoard", "LensHolder", "CameraLens"))
        log.Say(not bad and g >= 1.0, "sled %+.0f: no overlap, board, holder and lens at least %.2f from the arm%s" % (
            d, g, "" if not bad else "; " + "; ".join(bad)))
    # samples slide in from either end
    path = Box(-260, 260, -B["SlideW"] / 2 - 0.2, B["SlideW"] / 2 + 0.2, 0.05, B["SlideTMax"] - B["SlideT"] + SlabMm + 0.8)
    hit = [n for n, s in w0.items() if m[n][1] != "sample" and Overlap(path, s) > 1e-3]
    log.Say(not hit, "a slide with a sample up to %.1f high slides in along x from either end under both arms%s" % (
        SlabMm + 0.8, "" if not hit else ": hits " + ", ".join(hit)))
    under = Box(-P["SlipGap"] / 2 + 0.01, P["SlipGap"] / 2 - 0.01, -B["SlipSide"] / 2, B["SlipSide"] / 2, P["StageBottom"] + 2.5, -0.01)
    well = Box(-P["SlipGap"] / 2 + 0.01, P["SlipGap"] / 2 - 0.01, -P["WellY"] + 0.1, P["WellY"] - 0.1, P["StageBottom"] + 3, -0.01)
    log.Say(Overlap(well, w0["Stage"]) < 1e-3 and under.common(w0["CoverGlass"]).Volume < 1e-6,
            "nothing touches the cover glass over the %.0f mm gap; the light that passes it ends in the well under the spot" % P["SlipGap"])
    up = [Moved(w0["Hood"], (0, 0, dz)) for dz in (5, 20, 50)]
    bad = [n for n, s in w0.items() if n != "Hood" and any(Overlap(u, s) > 0.01 for u in up)]
    log.Say(not bad, "the hood lifts straight off%s" % ("" if not bad else ": hits " + ", ".join(bad)))
    # assembly order: each arm goes straight down between its walls before its pins, the stage screws and the hood
    kit = {n for n in m if m[n][1] == "kit"}
    for arm, there in (("LaserArm", ("Base", "Stage", "Tilt screw seat pin")), ("CameraArm", ("Base", "Stage", "Tilt screw seat pin", "LaserArm"))):
        up = [Moved(w0[arm], (0, 0, dz)) for dz in (0, 1, 3, 6, 10, 15, 20, 30, 40, 60, 80)]
        bad = [n for n in there if any(Overlap(u, w0[n]) > 0.01 for u in up)]
        log.Say(not bad, "%s goes straight down into place, with %s fitted%s" % (
            arm, " and ".join(n for n in there if n not in kit), "" if not bad else ": hits " + ", ".join(bad)))


def CheckScrews(m, log):
    log.Note("Screws and inserts (kit sizes; engagement counted on the insert's thread)")
    w = World(m)
    for s in Screws():
        a, b = InsertSpan(s)
        need = P["MinEngageM4"] if s["Size"] == 4 else P["MinEngageM2"]
        moves = [0.0]
        if s["Name"] == "Tilt screw":
            moves = [TiltScrewMove(t) for t in (-P["TiltDeg"], P["TiltDeg"])]
        elif s["Name"].startswith("Stage screw"):
            moves = [P["StageUp"], -P["StageDown"]]                # up: the head rises with the stage
        eng = min(min(b, s["Length"] - mv) - max(a, -mv) for mv in moves)
        # the head and its key come straight in along the axis
        hd, hh = HeadM[s["Size"]]
        d = V(-s["D"].x, -s["D"].y, -s["D"].z)
        way = Place(Part.makeCylinder(hd / 2 + 0.1, 60.0, s["P"] + V(d.x * (hh + 0.05), d.y * (hh + 0.05), d.z * (hh + 0.05)), d), s["Frame"])
        adjust = s["Name"].startswith(Adjusters)
        hits = []
        for n, q in w.items():
            if n.startswith(s["Name"]):
                continue
            if s["Parts"] and not n in s["Parts"]:
                continue
            if Overlap(way, q) > 1e-3:
                hits.append(n)
        log.Say(eng >= need and not hits, "%-24s M%d x %-4g engagement %.1f of %.1f, reached %s%s" % (
            s["Name"], s["Size"], s["Length"], eng, b - a, "with everything fitted" if adjust or not s["Parts"] else "before the next part goes on",
            "" if not hits else "; blocked by " + ", ".join(hits)))
    for t in (-P["TiltDeg"], P["TiltDeg"]):
        x, wx, wz = TiltContact()
        a = math.radians(Inc + t)
        r = -wx * math.sin(a) + wz * math.cos(a)
        log.Say(abs(r - P["TiltR"]) <= 1.5, "tilt %+.0f: the tilt screw goes %+.2f mm and stands on its pin %.2f off its own axis (flat tip r 1.5)" % (
            t, TiltScrewMove(t), r - P["TiltR"]))
    log.Note("       the tilt screw's 0.7 mm pitch is %.2f deg per turn" % math.degrees(0.7 / P["TiltR"]))
    low = P["WingTop"] - P["StageDown"] - P["StageScrewL"]
    log.Say(low >= BaseBottom, "stage at its lowest: the screw tips end %.1f above the desk" % (low - BaseBottom))
    n = B["SpringLaps"] - 2
    D = B["SpringOD"] - B["SpringWire"]
    k = B["SpringG"] * B["SpringWire"] ** 4 / (8 * D ** 3 * n)
    L = [P["StageBottom"] + dz - P["BaseTop"] + P["SpringPocket"] for dz in (P["StageUp"], 0, -P["StageDown"])]
    solid = (B["SpringLaps"] + 1) * B["SpringWire"]
    f = [k * (B["SpringFree"] - x) for x in L]
    log.Say(L[2] > solid + 1.0 and f[0] > 3.0, "stage springs %.1f to %.1f long (solid %.1f), %.1f to %.1f N each: an ESTIMATE from the kit's label" % (
        L[2], L[0], solid, f[0], f[2]))


def Triangles(shape, tol):
    import numpy as np
    pts, tri = shape.tessellate(tol)
    a = np.array([[p.x, p.y, p.z] for p in pts])
    return a[np.array(tri)]


def Escapes(tris, origin, dirs):
    """Indices of the rays from origin that hit no triangle (Moller and Trumbore)."""
    import numpy as np
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    s = np.array(origin) - v0
    q = np.cross(s, e1)
    t2 = (e2 * q).sum(1)
    out = []
    for i, d in enumerate(dirs):
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        u = inv * (s * h).sum(1)
        v = inv * (q @ d)
        t = inv * t2
        if not np.any(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-3)):
            out.append(i)
    return out


def CheckLight(m, tilts, log):
    import numpy as np
    log.Note("Stray light (rays from the spot to every side, against the solids' meshes)")
    dirs, elev = [], []
    for e in np.arange(1.0, 90.0, 2.0):
        n = max(8, int(round(150 * math.cos(math.radians(e)))))
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (int(e) // 2 % 2)) / n
            dirs.append((math.cos(math.radians(e)) * math.cos(a), math.cos(math.radians(e)) * math.sin(a), math.sin(math.radians(e))))
            elev.append(e)
    dirs = np.array(dirs)
    for t in tilts:
        w = World(m, t)
        tris = np.concatenate([Triangles(s, 0.2) for n, s in w.items() if m[n][1] != "sample"])
        worst, count = 0.0, 0
        where = set()
        for y in (-BeamD / 2, 0.0, BeamD / 2):
            for i in Escapes(tris, (0.0, y, 0.3), dirs):
                count += 1
                worst = max(worst, elev[i])
                if elev[i] > P["EscapeDeg"]:
                    where.add((int(elev[i]), int(math.degrees(math.atan2(dirs[i][1], dirs[i][0])))))
        log.Say(worst <= P["EscapeDeg"], "tilt %+.0f: of %d rays above the horizon, %d get out, none above %.0f deg of elevation (highest %.0f)%s" % (
            t, 3 * len(dirs), count, P["EscapeDeg"], worst, "" if not where else "; " + str(sorted(where)[:12])))
        if t == 0:
            noHood = np.concatenate([Triangles(s, 0.2) for n, s in w.items() if m[n][1] != "sample" and n != "Hood"])
            c = [elev[i] for i in Escapes(noHood, (0.0, 0.0, 0.3), dirs)]
            log.Say(bool(c) and max(c) > 60, "control: without the hood %d of %d rays get out, up to %.0f deg" % (len(c), len(dirs), max(c or [0])))
    log.Note("       light below %.0f deg can leave at the stage's two open ends, where the slides go in: keep the fixture below eye" % P["EscapeDeg"])
    log.Note("       level, and never switch the laser on without the hood and the camera arm's cap")


def Overhangs(shape):
    """Down-facing surfaces of a part in print pose that are not on the bed: the steepest angle from straight down, and
    the area beyond the limit. A round horizontal hole up to SmallHole across prints as a short bridge and is left out."""
    lim = math.cos(math.radians(P["OverhangDeg"])) + 2e-3
    worst, area = 90.0, 0.0
    for f in shape.Faces:
        if f.BoundBox.ZMax < 1e-3:
            continue
        s = f.Surface
        if isinstance(s, Part.Cylinder) and 2 * s.Radius <= P["SmallHole"] and abs(s.Axis.z) < 0.9:
            continue
        u0, u1, v0, v1 = f.ParameterRange
        bad = False
        for i in range(7):
            for j in range(7):
                u, v = u0 + (u1 - u0) * (i + 0.5) / 7, v0 + (v1 - v0) * (j + 0.5) / 7
                if not f.isInside(f.valueAt(u, v), 1e-4, True):
                    continue
                n = f.normalAt(u, v)
                if n.z < -1e-6:
                    worst = min(worst, math.degrees(math.acos(min(1.0, -n.z))))
                bad = bad or n.z < -lim
        area += f.Area if bad else 0.0
    return worst, area


def PrintPose(shape, flip):
    s = shape.copy()
    if flip:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    b = s.optimalBoundingBox()
    s.translate(V(-b.Center.x, -b.Center.y, -b.ZMin))
    return s


def PrintParts(m):
    out = {n: m[n][2] for n in PartFiles if n in m}
    out["Shim05"], out["Shim10"] = BuildShim(0.5), BuildShim(1.0)
    for t in P["SpacerHeights"]:
        out["Spacer%d" % t] = BuildSpacer(float(t))
    return {n: PrintPose(out[n], n in Flipped) for n in PartFiles}


def CheckPrints(parts, log):
    log.Note("Print parts (black PETG, 0.4 mm nozzle; NOT FOR PRINT until the bought parts are measured)")
    ctl = Part.makeBox(4, 4, 6).fuse(Part.makeBox(9, 4, 1, V(0, 0, 3)))
    a = Overhangs(ctl)
    log.Say(a[1] > 1.0, "control: the overhang test flags a flat ledge (%.1f mm^2)" % a[1])
    for n, s in parts.items():
        b = s.optimalBoundingBox()
        worst, area = Overhangs(s)
        foot = sum(f.Area for f in s.Faces if f.BoundBox.ZMax < 1e-3)
        log.Say(len(s.Solids) == 1 and s.isValid() and area < 0.5 and max(b.XLength, b.YLength, b.ZLength) <= P["Bed"],
                "%-12s %5.1f x %5.1f x %5.1f, %5.1f cm^3, %6.0f mm^2 on the bed, one solid %s, steepest overhang %.0f deg from straight down, %.1f mm^2 past %.0f" % (
                    n, b.XLength, b.YLength, b.ZLength, s.Volume / 1000, foot, len(s.Solids) == 1 and s.isValid(), worst, area, P["OverhangDeg"]))
    log.Note("       LaserArm stands on the ends of its two cheeks: print it with a wide brim")


def CheckStanding(m, log):
    """The assembly's center of mass against the base plate. Prints counted solid."""
    dens = {"print": 1.27, "bought": 2.7, "kit": 7.9, "sample": 2.5}
    w = World(m)
    mass, x = 0.0, 0.0
    for n, s in w.items():
        g = s.Volume / 1000 * dens[m[n][1]]
        mass += g
        x += g * s.CenterOfMass.x
    # worst case: hollow base, so count its mass at a third
    b = w["Base"].Volume / 1000 * dens["print"]
    x2, m2 = x - b * w["Base"].CenterOfMass.x * 2 / 3, mass - b * 2 / 3
    lo, hi = P["BaseX"]
    log.Say(lo + 30 < x2 / m2 < hi - 30, "stands by itself: center of mass at x %.0f (base printed one third full: x %.0f) over the plate from %.0f to %.0f" % (
        x / mass, x2 / m2, lo, hi))


def CheckScales(log):
    log.Note("Scales")
    step = P["MarkMain"] - P["MarkVernier"]
    log.Say(abs(step - 0.5) < 1e-9 and abs(P["VernierN"] * P["MarkVernier"] - (P["VernierN"] - 1) * P["MarkMain"]) < 1e-9,
            "polarizer: marks every %.0f deg (%.1f mm at the rim), vernier of %d over %.0f deg reads %.1f deg" % (
                P["MarkMain"], math.radians(P["MarkMain"]) * P["WheelR"], P["VernierN"], P["VernierN"] * P["MarkVernier"], step))
    seen = math.degrees(math.acos(P["NotchX"] / P["WheelR"]))
    log.Say(P["VernierN"] * P["MarkVernier"] / 2 + 3 <= seen, "the notch shows the rim over +-%.0f deg, the vernier needs +-%.1f" % (
        seen, P["VernierN"] * P["MarkVernier"] / 2))
    log.Note("       a direct mark every 0.5 deg would be %.2f mm apart at the rim, too fine for a 0.4 mm nozzle" % (math.radians(0.5) * P["WheelR"]))


def Report(log):
    log.Note("Bought parts, as used here (measure each one before printing)")
    for k, (v, tag, src) in Buy.items():
        log.Note("  %-8s %-18s %-8.4g %s" % (tag, k, v, src))
    kit = {}
    for s in Screws():
        kit[(s["Size"], s["Length"])] = kit.get((s["Size"], s["Length"]), 0) + 1
    log.Note("From the owner's kits")
    for (d, l), n in sorted(kit.items(), reverse=True):
        log.Note("  %2d x M%d x %g socket head" % (n, d, l))
    for d in (4, 2):
        log.Note("  %2d x M%d heat-set insert" % (sum(n for (s, _), n in kit.items() if s == d), d))
    wash = {}
    for s in Screws():
        if s["Washer"]:
            wash[s["Size"]] = wash.get(s["Size"], 0) + 1
    log.Note("  %d x M4 washer, %d x M2 washer" % (wash[4], wash[2]))
    log.Note("  %2d x dowel pin %.0f x %.0f" % (len(Pins()), P["PinD"], P["PinL"]))
    log.Note("  %2d x spring %.1f x %.0f x %.0f" % (len(P["StageScrews"]), B["SpringWire"], B["SpringOD"], B["SpringFree"]))
    log.Note("   2 x M2 screw through the board and the lens spacer into the holder: spacer height + about 5 long")


# ---------------------------------------------------------------- output

Tol = {"print": "#4477AA", "bought": "#CCBB44", "kit": "#BBBBBB", "sample": "#66CCEE"}


def Save(m, parts, log):
    import Import
    os.makedirs(OutDir, exist_ok=True)
    for n, s in parts.items():
        path = os.path.join(OutDir, PartFiles[n])
        s.exportStep(path)
        back = Part.read(path)
        if len(back.Solids) != 1 or abs(back.Volume - s.Volume) > 1e-3 * s.Volume:
            raise RuntimeError("%s fails after the STEP round trip" % n)
    doc = FreeCAD.newDocument("ThicknessGaugeFixture")
    objs = []
    for n, s in World(m).items():
        o = doc.addObject("Part::Feature", "".join(c if c.isalnum() else "_" for c in n))
        o.Label = n
        o.Shape = s
        o.addProperty("App::PropertyString", "Kind", "RMR").Kind = m[n][1]
        objs.append(o)
    doc.recompute()
    Import.export(objs, os.path.join(OutDir, Stem + "_assembly.step"))
    doc.saveAs(os.path.join(OutDir, Stem + ".FCStd"))
    FreeCAD.closeDocument(doc.Name)
    with open(os.path.join(OutDir, Stem + "_checks.txt"), "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(log.Lines) + "\n")
    print("Saved %d print parts, the assembly and the report to %s" % (len(parts), OutDir))


def Sections(m, parts, log):
    tilts = (-P["TiltDeg"], 0.0, P["TiltDeg"])
    out = [("optics", lambda: (CheckOptics(m, log), CheckScales(log), CheckStanding(m, log))),
           ("prints", lambda: CheckPrints(parts, log)), ("screws", lambda: CheckScrews(m, log)),
           ("nominal", lambda: CheckStates(m, log))]
    out += [("tilt%d" % i, lambda t=t: CheckMoves(m, (t,), log)) for i, t in enumerate(tilts)]
    out += [("sled", lambda: CheckSled(m, log)), ("light", lambda: CheckLight(m, tilts, log))]
    return out


def Main():
    log = Log()
    log.Note("%s: desk fixture of the double-reflection thickness gauge (issue 558)" % Stem)
    log.Note("NOT FOR PRINT: nothing is bought, and the sizes marked ASSUMED or MODEL below are not measured on real parts.")
    log.Note("Incidence %.0f deg. Along the laser arm: lens mount %.2f to %.2f, polarizer wheel from %.1f, laser %.1f to %.1f, "
             "its strain relief to %.1f. Along the camera arm: lens %.1f, sensor %.1f, end %.1f." % (
                 Inc, CylFace, CylFace + B["CylMountT"], RecessR, LaserFront, LaserEnd, LaserEnd + B["LaserReliefL"], ObjDist, SensorR, CamEnd))
    m = BuildAll()
    b = [s.BoundBox for s in World(m).values()]
    log.Note("Assembled size %.0f x %.0f x %.0f." % (max(q.XMax for q in b) - min(q.XMin for q in b), max(q.YMax for q in b) - min(q.YMin for q in b),
                                                    max(q.ZMax for q in b) - min(q.ZMin for q in b)))
    parts = PrintParts(m)
    only = [n for n in os.environ.get("RMR_GAUGE_ONLY", "").split(",") if n]   # some sections only: writes nothing
    for name, run in Sections(m, parts, log):
        if not only or name in only:
            t0 = time.time()
            run()
            print("[%s: %.0f s]" % (name, time.time() - t0), flush=True)
    if only:
        print("Sections %s: %d checks failing, nothing written" % (", ".join(only), log.Bad))
        return
    Report(log)
    log.Note("Checks failing: %d" % log.Bad)
    debug = os.environ.get("RMR_GAUGE_DEBUG")
    if debug:                                                      # a folder outside the repo for a look at a failing model
        global OutDir
        OutDir = debug
        Save(m, parts, log)
        return
    if log.Bad:
        raise SystemExit("thickness gauge fixture: %d checks failed, nothing written" % log.Bad)
    Save(m, parts, log)


Main()
