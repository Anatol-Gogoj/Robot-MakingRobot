# Builds the servo-driven, bistable tip cap for the 150 mL syringe (issue 243): an arm that presses
# a standard size 00 solid silicone stopper onto the syringe tip between doses, a yoke that carries
# the arm's pivot, the micro servo and the over-centre strut, and a bracket that hangs the yoke
# from the dispenser shelf rail: a 2020 aluminium drop post on two corner brackets, the yoke bolted
# to its slot. The machine carries the cap; every run uses one syringe type, so it is set up once. Concept and owner decisions: the 2026-11-21 B-driven flip study,
# section 9 (cap chosen over any flip, a common silicone stopper as the seal, tool-less swap).
# Owner 2026-11-23: the stopper's big end faces the tip; its small end sits in a tapered socket.
#
# Run with FreeCAD's console:  freecadcmd tools/build_tip_cap.py
# Writes CAD/10_dispense/10-10_Tip_cap_v03.FCStd, one STEP per printed part (print orientation, 10-11 to 10-17),
# _checks.txt, _sketch.png, the order list _bom.csv (issue 378), and the whole assembly with its
# hardware, bracket and the machine's reference parts: _assembly.step (closed) and _assembly_open.step (open, with the bowl at the dispense
# pose). FreeCAD runs headless only (ADR-0042). A headless run writes the two assembly STEPs flat and grey; the
# committed ones have colours and a group tree, so restore them after a run (git checkout) while the geometry is unchanged.
#
# How it works. The arm swings in the vertical plane through the syringe axis, about a pivot beside
# the catheter tip, below the barrel's shoulder. Closed, the stopper's big end presses up on the tip
# end; open, the arm has swung 170 deg and stands up beside the syringe with the stopper face
# pointing down, high enough to clear the spin coater bowl's rim during a dose. A coilover strut
# (a compression spring on a guide rod, from the owner's spring kit) pushes from an anchor on the
# yoke against a crank on the arm. It passes dead centre at 60 deg, near closed, so it presses the
# arm shut (the tip itself is the stop) and holds it open (a stop block on the yoke) with the servo
# limp (DEACTIVATE_SERVOS_AFTER_MOVE). The rod is fixed in the strut's eye on the crank and slides in
# a blind bore in the strut's body on the anchor, inside the spring, so the spring cannot buckle.
# The servo drives the arm through a lost-motion slot: a pin on the servo horn rides in an arc slot
# in the arm, so the servo only has to push the arm past dead centre, and at either rest pose the pin
# sits near the middle of the slot, never loading the servo.
#
# The arm's pivot dowel comes from the yoke's cheek and ends at the arm; the servo shaft comes from
# the other side. The strut runs between the arm and the horn and never crosses the pivot axis. The
# horn pin sits on a ray of the arm the strut never sweeps: a 3 mm dowel pin glued into a printed tube
# that an M2 screw holds to the horn. The hub's end on the cheek face and the tube's end on the arm's
# face hold the arm on the dowel in y, 0.15 off each. Every pin is a stock dowel pin from the owner's
# 1.5 to 6 mm kit (4 x 16 pivot, crank and anchor, 4 x 30 rod, 3 x 8 horn pin); the printed parts turn on
# them directly, so there are no sleeves or bushings.
#
# Frame (cap frame): origin at the nominal tip end centre; z up along the syringe axis; x horizontal
# toward the pivot (along the shelf, toward the B post, away from the side the syringe leaves by);
# y toward the shelf rail the bracket hangs from. Angles in the x-z plane are measured from +x toward
# +z. The arm angle phi is 0 closed and Swing open (counter-clockwise in x-z). Dimensions in mm.
# The syringe is measured (owner, calipers, 2026-11-24). Every machine dimension here is a photo estimate
# (2026-11-20 flip study, dims.md) or a typical catalogue value. The bracket slides in x and z, and M5
# washers between the yoke and the post set y, so the cap is set on the bench with a syringe fitted.

import math
import os

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
OutDir = os.path.join(Root, "CAD", "10_dispense")
Stem = "10-10_Tip_cap_v03"
# print file per part: ID_Part_vNN_Npcs_process (issue 271 naming convention, group 10; 10-12 was the CapShim)
PrintNames = {"CapArm": "10-11_Cap_arm_v03_1pcs_N0.4_ASA", "CapYoke": "10-13_Cap_yoke_v03_1pcs_N0.4_ASA",
              "HornTube": "10-14_Horn_tube_v02_1pcs_N0.4_ASA", "StopperCup": "10-15_Stopper_cup_v03_1pcs_N0.4_ASA",
              "StrutBody": "10-16_Strut_body_v03_1pcs_N0.4_ASA", "StrutEye": "10-17_Strut_eye_v03_1pcs_N0.4_ASA"}

P = dict(
    # Syringe, measured by the owner with calipers (2026-11-24): the catheter tip is 6.60 OD at its end and 10.15
    # at its root, 34 long, bore 3.89; a 5 long shoulder up to the barrel, 42.75 OD (40 bore), 153 long with its
    # finger flanges (2.75 thick, 60 tip to tip, 45 OD between them). The barrel gets 0.5 on its radius for Kapton
    # tape and ovality.
    TipR=3.30, TipBore=3.89, TipBaseR=5.075, ConeZ0=34.0, ShoulderZ=39.0, BarrelR=21.375 + 0.5,
    BarrelTopZ=39.0 + 153.0, FlangeT=2.75, FlangeHubR=22.5,
    # Tip end errors left after the bench set-up (height by sliding the yoke along the post, x by sliding the
    # post along the rail, y by the washers between the yoke and the post), from one syringe to the next: one syringe type
    # for every run, located by the barrel clamp and the flange seat; these allow for that and the set-up
    TipXYTol=1.5, TipZTol=1.5, TipXTol=1.0,
    # Stopper: size 00 solid silicone, PUL FACTORY listing 15 / 11 x 21 mm (Amazon B074RHKP62); the big
    # end is the face on the tip, the small end goes into the socket. Re-run with the delivered sizes.
    StopBigD=15.0, StopSmallD=11.0, StopL=21.0,
    Proud=9.0,             # stopper length standing out of the cup, nominal fit
    Interf=0.2,            # bore smaller than the stopper by this much on diameter (light press fit)
    FloorClear=1.0,        # gap below the small end, so the taper locates the stopper, not the floor
    EdgeR=0.3,             # allowance for the moulded edge radius of the stopper's face
    SiliconeE=2.5,         # MPa, Shore 50A class (Gent's relation); for the face tilt estimate only
    CupWall=2.4, CupFloor=2.5, VentD=3.0,
    LugX=9.0, LugHalfY=7.0,   # the cup's side lug that takes the arm's tang (two M3 screws along y)
    # Arm
    Pivot=(30.0, 20.0),    # x, z of the pivot: beside the catheter tip, below the shoulder, so the arm is
                           # short and the open cap stays inside the bowl
    ArmT=6.0,              # arm plate, y -3..+3
    HubR=7.0, HubY0=-5.85, # hub runs from the arm plate down to 0.15 off the cheek face (8.85 long on the dowel); the
                           # cheek face (-y) and the strut (+y) hold the arm on the dowel in y
    DowelD=4.0, DowelBore=4.1, DowelSlip=4.05,   # 4 mm, a slip fit held by a radial M3 grub screw, because
                           # pressing it in would load the cheek's thin column with the arm in place
    Swing=170.0,           # closed to open
    OverTravel=8.0,        # closed stop without a syringe, past the nominal closed pose
    # Over-centre strut (coilover). Spring from the owner's Pianrui K-P-051-300 kit (304 stainless):
    # 0.7 wire x 7 OD x 25 free, 12 laps (the box label)
    WireD=0.7, SpringOD=7.0, SpringLf=25.0, SpringLaps=12,
    GMod=69000.0,          # MPa, 302/304 stainless spring wire (SMI handbook, 10.0e6 psi). The rate is an
                           # ESTIMATE with active coils = laps - 2 (closed ends assumed): measure it
    TauAllow=650.0,        # MPa, ASSUMED allowable shear at dead centre, about a third of the tensile strength
                           # typical of 302/304 spring wire this size; the kit does not state its wire grade
    SolidMargin=1.0,
    DCAngle=60.0,          # arm angle at which the strut passes dead centre: near closed, so the closed end gets
                           # the force and the open end, which only holds the arm's own weight, gets the stroke
    AnchorDir=75.0,        # direction of the anchor from the pivot: up beside the barrel, above the arm and clear of
                           # the parked cup (at 55 deg the open cup ran into it), and beside the bridge
    CrankR=8.0,            # crank pin on the arm (a 4 mm dowel pin glued in), on the ray that points at the anchor
                           # at dead centre
    SpringDCLen=11.9,      # spring length at dead centre with no seat washer: stays 1.4 off solid even if the box's
                           # "laps" are active coils with unground ends (solid 10.5); small M4 washers on the rod
                           # under the spring then raise the preload once the spring is measured
    SeatShim=0.0,          # total thickness of small M4 washers on the eye's seat, set after measuring the spring
    SeatWasherT=0.5, SeatWasherOD=8.0,   # DIN 433 M4: 4.3 x 8 x 0.5
    AltSpring=dict(Na=12, Solid=10.5),   # the other reading of the box label: 12 active coils, unground ends
    StrutY=7.5,            # the strut's axis plane
    SeatD=7.6, BodyD=7.6, RodD=4.0,   # seats just over the 7.0 spring OD
    PivotDiscR=3.4,        # full-width disc round each strut end's pivot hole (the flats at +-3 would leave 0.3)
    RodL=30.0,             # the guide rod is a 4 x 30 dowel pin from the owner's pin kit, used as delivered; its
                           # depth in the eye follows from the length the strut needs out of the eye
    EyeCT=8.6,             # crank pivot to the eye's spring seat: the rod's bore and the pivot hole keep a web
                           # of at least 2 between them
    PinClr=4.5,            # anchor pivot centre to the bottom of the body's rod bore: a 2.45 web
    RodEngage=3.0,         # least rod engagement in the body's bore, at the longest strut (open, 1.5 N on it)
    BoreSpare=3.0,         # extra bore depth past the rod's deepest point; with RodEngage it keeps the body and the
                           # anchor where they were with the cut 4 x 31.7 rod, so the strut geometry is unchanged
    RodTol=0.3,            # the kit pin's length tolerance, assumed: it is taken from the engagement and the spare
    MinPress=3.5,          # least depth of the rod in the eye
    MinEngage=2.5, MinSpare=2.0,   # least rod engagement and bore spare with the rod's length tolerance taken off
    # Both strut ends turn on 4 mm dowel pins from the kit, steel on ASA as the brass sleeves were before; nothing
    # is clamped. The crank pin (4 x 16) is glued into the arm, the anchor pin (4 x 16) slides through the plate
    # and boss into the body and is held by an M3 x 6 grub screw from the boss's top. The strut is trapped in y
    # between the eye's boss on the arm's face and the body on the boss's face, with 0.45 of play in all
    PinD=4.0, PivotHoleD=4.1, PinPressD=3.9,   # PinPressD: printed hole for a 4 mm pin (as the rod's), drawn 0.1
                           # under it; drilled to pin size after printing and the pin glued in (see the report)
    CrankPinY=(-5.85, 10.15),  # crank pin: through the arm and the hub's edge, set flush with the hub's end
                               # against a flat block; a relief in the cheek face keeps its end off the cheek
    PinRelief=0.5,         # depth of that relief, an annulus over the crank pin's orbit
    CrankLobeR=4.5,        # the arm's lobe round the crank pin
    EyeBossR=3.5, EyeBossY0=3.15,   # the eye's boss bears on the arm's +y face (y 3)
    AnchorBossY0=10.8, AnchorPinY=(5.0, 21.0),   # anchor pin: flush with the plate's +y face, 5.5 in the body
    AnchorBlockHalfX=4.5,  # the boss runs up to the plate top as a block that carries the grub screw (and prints on
                           # the bed with the plate top)
    # Servo: MG90S class micro servo, typical catalogue dimensions, NOT measured. Its ears sit on the
    # plate's +y face; it goes in from +y through the plate's window
    ServoL=22.8, ServoW=12.2, ServoH=22.7, ShaftFromEnd=5.9,
    EarSpan=32.3, EarT=2.5, EarOff=4.0, EarHoleSpacing=27.8,
    CaseTopY=17.0,         # servo case top (shaft side) faces -y here
    HornY=(12.0, 14.0),    # horn arm
    HornCentreScrew=(11.0, 12.0, 2.25),   # the horn's centre screw head below the horn hub: y0, y1, radius
    HornHoleR=15.0,        # horn hole used for the pin; bench-check on the real horn
    PinRel=-60.0,          # the pin's ray from the stopper face's ray: a part of the arm the strut never sweeps
    HornW=5.0,
    StallNm=0.18,          # MG90S class stall torque from seller listings at 4.8 V, as in the concept
    ServoTravel=180.0,     # nominal; Marlin's default pulse range; bench-check
    LostMotion=20.0,       # deg of free play of the pin in the arm's arc slot
    # Horn pin: a 3 x 8 dowel pin from the kit glued into a printed tube that an M2 screw through the horn holds;
    # the pin rides in the arm's slot; the tube's end stays clear of the arm
    HornPinD=3.0, SlotClear=0.4, TubeD=6.0, HornPinL=8.0, HornPinPress=3.3,
    HornGap=1.0,           # the tube's end stays this far off the arm's +y face: the horn's seat height is a
                           # catalogue value, and the arm is held in y by the hub (-y) and the strut (+y), not by it
    HornPilotD=1.6, HornPilotDepth=3.5, HornScrewL=5.0,   # M2 x 5 self-tapping into the tube from the horn's side
    HornFloor=1.2,         # least ASA between the pin's bore and the screw's pilot
    InsertPinRay=180.0,    # the servo goes in last from +y, horn, tube and pin fitted on the bench, with the pin
                           # pointing -x through the plate's open notch; the arm waits at the matching angle
    PeelN=1.0,             # allowance for the stopper sticking to the tip, N at the face, for the servo check
    # Yoke
    CheekY=(-14.0, -6.0),
    StopR=(20.5, 24.0),    # radial band of the two stop blocks, outside the arm's ear and tail lobes
    StopSpan=14.0,         # angular size of each stop block
    StopY1=2.5,            # stop blocks reach into the arm plane to here
    ColumnX=(27.0, 33.0),  # the cheek's column up to the bridge: straight above the pivot, between the open
                           # arm (its edge at about 79 deg) and the barrel; the arm never sweeps there
    BridgeZ=(59.0, 77.0),  # 18 deep (its deflection goes as 1/depth^3), its top level with the plate top, so the
                           # yoke prints upside down on both
    PlateY=(17.0, 21.0), PlateX=(26.0, 71.0), PlateZ0=6.0, PlateTopZ=77.0,   # bottom above the chuck during a dose;
                           # the top carries the strut's anchor boss
    AnchorBossR=4.0,       # under the body's round part, which starts 4.5 from the anchor (past its rod bore's end)
    # Bracket: a 2020 aluminium post hung under the +v shelf rail (2020, rail bottom z 151 above the tip end,
    # photo) on two 2020 corner brackets, one on each x face. The yoke's plate bolts flat to the post's -y slot
    # with two M5 x 12 and drop-in T-nuts, M5 washers between the plate and the post: x slides along the rail,
    # z slides along the post, the washers set y, and the bolts' friction holds the yoke square
    PostX=(48.5, 68.5),    # clear of the anchor pin's hole (x up to 45.4) and of the servo
    PostY=(23.0, 43.0),    # under the rail's footprint
    PostBottomZ=48.0,      # above the bowl rim during a dose (photo: the rim 42 above the tip end then)
    YokeBoltZ=(60.0, 71.0),
    WasherT=1.0, WasherOD=10.0, WasherID=5.3,   # M5 washer, DIN 125 (form A)
    GapWashers=2,          # washers between the plate and the post on each bolt, nominally; 1 to 3 sets y +-1
    BoltL=12.0,            # M5 x 12 socket head
    TNutThread0=1.8, SlotFloor=6.0,   # drop-in T-nut thread starts this far into the slot (under the slot's
                           # lips); the slot's floor; both simplified, as in Post()
    BoltMu=0.2,            # ASSUMED friction coefficient, steel washer on ASA
    BoltPreload=440.0,     # N left per bolt after the ASA creeps under the washers, for the squareness check. DERIVED:
                           # 0.55 (AsaE) x the 800 N from tightening; the steel bolt is far stiffer than the plastic,
                           # so the preload drops with the plastic's creep modulus
    BoltTorque=0.8, NutFactor=0.2,    # N m to tighten the M5s to: a preload T / (K d) of about 800 N
    # Printed ASA. The filament is ASSUMED: ASA from Bambu Lab is on the purchase list, but no spool was checked and
    # Bambu's own data sheet could not be read. The values are from the BEDROCK 3D ASA Technical Data Sheet v1.0; a
    # reseller lists a bending modulus of 1920 MPa for Bambu's, so 1733 is on the safe side
    AsaRho=1.07e-3,        # g/mm3: 1073 kg/m3 (BEDROCK, "General Properties", ISO 1183-1)
    AsaE=950.0,            # MPa, for long-term (creep) deflection. DERIVED: printed flexural modulus XY 1733 MPa
                           # (BEDROCK, "Flexural Properties", ISO 178) x 0.55, the 1000 h tensile creep modulus over
                           # the tensile modulus of moulded ASA, 1100 / 2000 MPa (Luran S 797SE data sheet,
                           # "Mechanical", ISO 899-1 and ISO 527-2; read as a distributor's copy)
    AsaBearing=17.0,       # MPa under a washer, long-term. ASSUMED: half the printed tensile strength XY, 34.6 MPa
                           # (BEDROCK, "Tensile Properties", ISO 527); no data sheet gives a long-term limit
    AsaBreakXY=4.5, AsaBreakZ=1.0,    # %, elongation at break along and across the layers (same table)
    RailY=(23.0, 43.0), RailBottomZ=151.0,
    PostI=6982.0,          # mm4, 2020 profile (Misumi HFS5-2020 catalogue, 0.70 cm4)
    AluE=69000.0,
    TipZUnc=7.0,           # photo uncertainty of the tip end height below the rail
    # Bowl and chuck (photo estimates) for the envelope check
    BowlRimR=95.0, BowlRimUnc=12.5, RimAboveChuck=52.0, DispenseAboveChuck=10.0,
    ChuckClear=5.0,        # least clearance of anything on the syringe above the chuck top during a dose
)

Px, Pz = P["Pivot"]
Rad = math.radians
Deg = math.degrees


def Polar(r, a, c=(Px, Pz)):
    return (c[0] + r * math.cos(Rad(a)), c[1] + r * math.sin(Rad(a)))


def Rot2(p, phi, c=(Px, Pz)):
    a = Rad(phi)
    dx, dz = p[0] - c[0], p[1] - c[1]
    return (c[0] + dx * math.cos(a) - dz * math.sin(a), c[1] + dx * math.sin(a) + dz * math.cos(a))


def Cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


FaceDir0 = Deg(math.atan2(0.0 - Pz, 0.0 - Px))      # pivot to the face centre, closed
ArmR = math.hypot(Px, Pz)
CrankRel = P["AnchorDir"] - FaceDir0 - P["DCAngle"]   # the crank's ray points at the anchor at dead centre
CrankAng0 = FaceDir0 + CrankRel
CrankPt0 = (Px + P["CrankR"] * math.cos(math.radians(CrankAng0)), Pz + P["CrankR"] * math.sin(math.radians(CrankAng0)))
EarAng0 = FaceDir0 + P["PinRel"]
SpringDm = P["SpringOD"] - P["WireD"]
SpringNa = P["SpringLaps"] - 2
SpringK = P["GMod"] * P["WireD"] ** 4 / (8 * SpringDm ** 3 * SpringNa)
SpringSolid = P["SpringLaps"] * P["WireD"]


def StrutLen(phi, D):
    a = Rot2(CrankPt0, phi)
    A = (Px + D * math.cos(math.radians(P["AnchorDir"])), Pz + D * math.sin(math.radians(P["AnchorDir"])))
    return math.hypot(a[0] - A[0], a[1] - A[1])


def StrutRange(D):
    Ls = [StrutLen(-P["OverTravel"] + (P["Swing"] + P["OverTravel"]) * k / 356, D) for k in range(357)]
    return min(Ls), max(Ls)


# The body's length follows from the rod's travel over the swing; the anchor distance follows from the
# spring length wanted at dead centre (fixed point, a few passes). One anchor hole: the seal is tuned with a
# few small M4 washers on the eye's seat (they shorten the spring), not by moving the anchor
BodyCA = 25.0
for _ in range(8):
    DNom = P["CrankR"] + P["EyeCT"] + P["SpringDCLen"] + BodyCA
    lo_, hi_ = StrutRange(DNom)
    BodyCA = P["PinClr"] + P["BoreSpare"] + P["RodEngage"] + (hi_ - lo_)
DNom = P["CrankR"] + P["EyeCT"] + P["SpringDCLen"] + BodyCA
AnchorDs = (DNom,)
# rod length out of the eye's seat: the gap to the body's seat at the longest strut, plus the engagement
RodOut = StrutRange(DNom)[1] - P["EyeCT"] - BodyCA + P["RodEngage"]
P["RodPress"] = P["RodL"] - RodOut   # the kit rod's length sets how deep it sits in the eye
HornH = P["ArmT"] / 2 + P["HornGap"]   # the horn tube's end, off the arm's +y face


def StopDia(d):
    """Stopper diameter at depth d below its big-end face."""
    return P["StopBigD"] + (P["StopSmallD"] - P["StopBigD"]) * d / P["StopL"]


MouthZ = -P["Proud"]
CupOutR = StopDia(P["Proud"]) / 2 + P["CupWall"]
CupBotZ = -P["StopL"] - P["FloorClear"] - P["CupFloor"]
# The arm's tang sits in the cup lug's slot, outside the cup's wall; the two M3 screws through lug and tang are
# placed so the tang keeps an equal wall above, below and between them
TangX0 = CupOutR + 0.2
TangZ = (CupBotZ + 2.2, MouthZ - 0.5)
ScrewR = 1.6
NutAcrossCorners = 6.35   # M3 hex nut (ISO 4032: 5.5 across flats); the button heads are 5.7 across
_edge = 0.5 * (TangZ[1] - TangZ[0] - NutAcrossCorners - 0.1)   # screws as far apart as two nuts need
LugScrews = [(CupOutR + 4.5, TangZ[0] + _edge), (CupOutR + 4.5, TangZ[1] - _edge)]
LugFilletR = 2.0       # concave fillet where the lug's flat sides meet the cup's cylinder
LugCornerR = 1.5       # the lug's outer corners


# ---------------------------------------------------------------- geometry helpers

def XZSolid(pts, y0, y1):
    w = Part.makePolygon([V(x, y0, z) for x, z in pts] + [V(pts[0][0], y0, pts[0][1])])
    return Part.Face(w).extrude(V(0, y1 - y0, 0))


def CylY(c, r, y0, y1):
    return Part.makeCylinder(r, y1 - y0, V(c[0], y0, c[1]), V(0, 1, 0))


def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def Hull(pts):
    pts = sorted(set((round(x, 6), round(z, 6)) for x, z in pts))
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and Cross((lo[-1][0] - lo[-2][0], lo[-1][1] - lo[-2][1]), (p[0] - lo[-2][0], p[1] - lo[-2][1])) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and Cross((hi[-1][0] - hi[-2][0], hi[-1][1] - hi[-2][1]), (p[0] - hi[-2][0], p[1] - hi[-2][1])) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def CirclePts(c, r, n=48):
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def Sector(r0, r1, a0, a1, n=24, c=(Px, Pz)):
    out = [Polar(r1, a0 + (a1 - a0) * k / n, c) for k in range(n + 1)]
    if r0 <= 1e-9:
        return out + [c]
    return out + [Polar(r0, a1 - (a1 - a0) * k / n, c) for k in range(n + 1)]


def RotY(shape, phi):
    """Rotate a cap-frame shape by the arm angle phi about the pivot (counter-clockwise in x-z)."""
    s = shape.copy()
    s.rotate(V(Px, 0, Pz), V(0, -1, 0), phi)
    return s


# ---------------------------------------------------------------- the parts, closed pose

def Stopper():
    return Part.makeCone(P["StopSmallD"] / 2, P["StopBigD"] / 2, P["StopL"], V(0, 0, -P["StopL"]))


def CupOutline():
    """The cup and its lug in plan (x-y), as one wire of exact lines and arcs: the cylinder, a concave fillet
    of LugFilletR into each flat side of the lug, and the lug's outer corners rounded by LugCornerR."""
    R, h, rf, rc = CupOutR, P["LugHalfY"], LugFilletR, LugCornerR
    xe = CupOutR + P["LugX"]
    xf = math.sqrt((R + rf) ** 2 - (h + rf) ** 2)            # fillet centre (xf, +-(h + rf))
    k = R / (R + rf)
    segs = []
    # the cylinder from its upper tangent point round the back to the lower one
    tU = (xf * k, (h + rf) * k)
    tL = (xf * k, -(h + rf) * k)
    back = V(-R, 0, 0)
    segs.append(Part.Arc(V(tU[0], tU[1], 0), back, V(tL[0], tL[1], 0)).toShape())
    for s in (-1, 1):
        # fillet from the cylinder to the flat side, then the side to the corner, the corner, and the end
        c = (xf, s * (h + rf))
        t0 = (tL if s < 0 else tU)
        t1 = (xf, s * h)
        mid = (c[0] - rf * math.cos(math.atan2(c[1] - 0.5 * (t0[1] + t1[1]), c[0] - 0.5 * (t0[0] + t1[0]))),
               c[1] - rf * math.sin(math.atan2(c[1] - 0.5 * (t0[1] + t1[1]), c[0] - 0.5 * (t0[0] + t1[0]))))
        segs.append(Part.Arc(V(t0[0], t0[1], 0), V(mid[0], mid[1], 0), V(t1[0], t1[1], 0)).toShape())
        segs.append(Part.LineSegment(V(xf, s * h, 0), V(xe - rc, s * h, 0)).toShape())
        cc = (xe - rc, s * (h - rc))
        m = (cc[0] + rc * math.cos(math.radians(45)), cc[1] + s * rc * math.sin(math.radians(45)))
        segs.append(Part.Arc(V(xe - rc, s * h, 0), V(m[0], m[1], 0), V(xe, s * (h - rc), 0)).toShape())
    segs.append(Part.LineSegment(V(xe, -(h - rc), 0), V(xe, h - rc, 0)).toShape())
    return Part.Wire(Part.__sortEdges__(segs))


def Cup():
    face = Part.Face(CupOutline())
    face.translate(V(0, 0, CupBotZ))
    cup = face.extrude(V(0, 0, MouthZ - CupBotZ))
    i = P["Interf"]
    rm = (StopDia(P["Proud"]) - i) / 2
    rs = (P["StopSmallD"] - i) / 2
    bore = Part.makeCone(rs, rm, P["StopL"] - P["Proud"], V(0, 0, -P["StopL"]))
    bore = bore.fuse(Part.makeCylinder(rs, P["FloorClear"] + 0.01, V(0, 0, -P["StopL"] - P["FloorClear"])))
    bore = bore.fuse(Part.makeCylinder(rm, 1.0, V(0, 0, MouthZ - 0.01)))
    cup = cup.cut(bore)
    cup = cup.cut(Part.makeCylinder(P["VentD"] / 2, P["CupFloor"] + 2, V(0, 0, CupBotZ - 1)))
    # slot for the arm's tang, open at the top and at +x; it stays outside the cup's cylinder, so the wall round
    # the stopper keeps its full thickness
    h = P["ArmT"] / 2 + 0.15
    cup = cup.cut(Box(CupOutR, CupOutR + P["LugX"] + 1, -h, h, TangZ[0] - 0.2, MouthZ + 1))
    for x, z in LugScrews:
        cup = cup.cut(CylY((x, z), ScrewR, -P["LugHalfY"] - 1, P["LugHalfY"] + 1))
    return cup.removeSplitter()


TangRect = [(TangX0, TangZ[0]), (CupOutR + P["LugX"] + 3.0, TangZ[0]),
            (CupOutR + P["LugX"] + 3.0, TangZ[1]), (TangX0, TangZ[1])]
EarEnds0 = [Polar(P["HornHoleR"], EarAng0 + s * P["LostMotion"] / 2) for s in (-1, 1)]
SlotW = P["HornPinD"] + P["SlotClear"]


def ArmProfile():
    hub = CirclePts((Px, Pz), P["HubR"])
    link = Hull(hub + TangRect)
    tail = Hull(hub + CirclePts(CrankPt0, P["CrankLobeR"]))      # crank lobe
    ear = Hull(hub + CirclePts(EarEnds0[0], SlotW / 2 + 2.0) + CirclePts(EarEnds0[1], SlotW / 2 + 2.0))
    return link, tail, ear


def Arm():
    y0, y1 = -P["ArmT"] / 2, P["ArmT"] / 2
    link, tail, ear = ArmProfile()
    arm = XZSolid(link, y0, y1).fuse(XZSolid(tail, y0, y1)).fuse(XZSolid(ear, y0, y1))
    arm = arm.fuse(CylY((Px, Pz), P["HubR"] - 0.02, P["HubY0"], y0 + 1.0))   # hub, longer on the cheek side
    arm = arm.cut(CylY((Px, Pz), P["DowelBore"] / 2, P["HubY0"] - 1, y1 + 1))
    # lost-motion arc slot for the horn pin
    w = SlotW / 2
    a0, a1 = EarAng0 - P["LostMotion"] / 2, EarAng0 + P["LostMotion"] / 2
    arm = arm.cut(XZSolid(Sector(P["HornHoleR"] - w, P["HornHoleR"] + w, a0, a1), y0 - 1, y1 + 1))
    for e in EarEnds0:
        arm = arm.cut(CylY(e, w, y0 - 1, y1 + 1))
    for x, z in LugScrews:
        arm = arm.cut(CylY((x, z), ScrewR, y0 - 1, y1 + 1))
    # bore for the 4 x 16 crank pin, through the arm and the edge of the hub
    arm = arm.cut(CylY(CrankPt0, P["PinPressD"] / 2, P["HubY0"] - 1, y1 + 1))
    return arm.removeSplitter()


def CrankPin():
    """The 4 x 16 crank pin glued into the arm; the strut's eye turns on it."""
    return CylY(CrankPt0, P["PinD"] / 2, *P["CrankPinY"])


def StopAngles():
    """Angles of the two stop faces in the stop band: the arm's outline at the open pose (most
    counter-clockwise) and at the over-travel pose (most clockwise)."""
    link, tail, ear = ArmProfile()
    pts = []
    for poly in (link, tail, ear):
        for k in range(len(poly)):
            a, b = poly[k], poly[(k + 1) % len(poly)]
            for j in range(21):
                pts.append((a[0] + (b[0] - a[0]) * j / 20, a[1] + (b[1] - a[1]) * j / 20))
    r0, r1 = P["StopR"]

    def Angles(phi):
        out = []
        for p in pts:
            q = Rot2(p, phi)
            r = math.hypot(q[0] - Px, q[1] - Pz)
            if r0 - 0.5 <= r <= r1 + 0.5:
                out.append(Deg(math.atan2(q[1] - Pz, q[0] - Px)))
        return out
    return max(Angles(P["Swing"])), min(Angles(-P["OverTravel"]))


StopOpenA, StopClosedA = StopAngles()
AnchorPts = [Polar(d, P["AnchorDir"]) for d in AnchorDs]
AnchorPt = AnchorPts[0]
AnchorGrubY = 0.5 * (P["AnchorBossY0"] + P["PlateY"][0])   # the grub screw comes down the block's middle onto the pin


def Teardrop(c, r):
    """A circle with a 45 deg point toward +z: prints without support upside down (z down)."""
    return CirclePts(c, r, 64) + [(c[0], c[1] + r * math.sqrt(2))]


def Yoke():
    cy0, cy1 = P["CheekY"]
    r0, r1 = P["StopR"]
    cx0, cx1 = P["ColumnX"]
    cheek = XZSolid(CirclePts((Px, Pz), 8.0), cy0, cy1)
    cheek = cheek.fuse(XZSolid([(cx0, Pz), (cx1, Pz), (cx1, P["BridgeZ"][1]), (cx0, P["BridgeZ"][1])], cy0, cy1))
    for (a0, a1), rc in (((StopOpenA, StopOpenA + P["StopSpan"]), 7.9), ((StopClosedA - P["StopSpan"], StopClosedA), 7.8)):
        # each hull on its own circle radius: shared polygon edges make the boolean invalid
        cheek = cheek.fuse(XZSolid(Hull(CirclePts((Px, Pz), rc, 47) + Sector(0.0, r1, a0, a1)), cy0, cy1))
        # the stop block itself; 1 mm into the cheek and a hair inside its outline, so the boolean has no
        # coincident edges to trip on
        cheek = cheek.fuse(XZSolid(Sector(r0, r1 - 0.05, a0 + 0.02, a1 - 0.02), cy1 - 1.0, P["StopY1"]))
    yoke = cheek.cut(CylY((Px, Pz), P["DowelSlip"] / 2, cy0 - 1, cy1 + 0.5))
    # relief under the crank pin's end as it orbits, kept MinWall inside the cheek's outline so it leaves no
    # slivers where the outline comes near it (there the pin's end runs 0.15 off the face, as the hub's does)
    r0, r1 = P["CrankR"] - P["PinD"] / 2 - 0.3, P["CrankR"] + P["PinD"] / 2 + 0.3
    ring = CylY((Px, Pz), r1, cy1 - P["PinRelief"], cy1 + 0.01).cut(CylY((Px, Pz), r0, cy1 - 1, cy1 + 1))
    outline = max(cheek.slice(V(0, 1, 0), cy1 - 0.25), key=lambda w: Part.Face(w).Area)
    inner = Part.Face(outline).makeOffset2D(-MinWall)
    inner.translate(V(0, cy1 - P["PinRelief"] - 1.0 - (cy1 - 0.25), 0))
    yoke = yoke.cut(ring.common(inner.extrude(V(0, P["PinRelief"] + 2.0, 0))))
    # radial M3 grub screw from below into the dowel hole
    yoke = yoke.cut(Part.makeCylinder(1.25, 8.5, V(Px, 0.5 * (cy0 + cy1), Pz - 9.0), V(0, 0, 1)))
    # bridge over to the servo plate
    yoke = yoke.fuse(Box(cx0, cx1, cy0, P["PlateY"][1], P["BridgeZ"][0], P["BridgeZ"][1]))
    # servo plate: the body goes through the window from +y, the ears sit on the +y face
    px0, px1 = P["PlateX"]
    plate = Box(px0, px1, P["PlateY"][0], P["PlateY"][1], P["PlateZ0"], P["PlateTopZ"])
    sz0 = Pz - P["ShaftFromEnd"]
    plate = plate.cut(Box(Px - P["ServoW"] / 2 - 0.4, Px + P["ServoW"] / 2 + 0.4, P["PlateY"][0] - 1, P["PlateY"][1] + 1,
                          sz0 - 0.4, sz0 + P["ServoL"] + 0.4))
    zc = sz0 + P["ServoL"] / 2
    for s in (-1, 1):
        plate = plate.cut(CylY((Px, zc + s * P["EarHoleSpacing"] / 2), 0.85, P["PlateY"][0] - 1, P["PlateY"][1] + 1))
    yoke = yoke.fuse(plate)
    # the plate's +y face bolts flat to the post, M5 washers between them; clearance holes for the M5 bolts
    sx = 0.5 * sum(P["PostX"])
    for z in P["YokeBoltZ"]:
        yoke = yoke.cut(CylY((sx, z), 2.75, P["PlateY"][0] - 1, P["PlateY"][1] + 1))
    # anchor boss: the anchor pin's hole (one per entry of AnchorDs), run up to the plate top as a block that
    # carries the pin's grub screw
    hx = P["AnchorBlockHalfX"]
    outline = sum((Teardrop(a, P["AnchorBossR"]) + [(a[0] - hx, P["PlateTopZ"]), (a[0] + hx, P["PlateTopZ"])]
                   for a in AnchorPts), [])
    boss = XZSolid(Hull(outline), P["AnchorBossY0"], P["PlateY"][0] + 0.01)
    yoke = yoke.fuse(boss)
    for a in AnchorPts:
        yoke = yoke.cut(CylY(a, P["PivotHoleD"] / 2, P["AnchorBossY0"] - 1, P["PlateY"][1] + 1))
        yoke = yoke.cut(Part.makeCylinder(1.25, P["PlateTopZ"] - a[1] + 1.0, V(a[0], AnchorGrubY, a[1]), V(0, 0, 1)))
    return yoke.removeSplitter()


def Post():
    """2020 aluminium post (bought, cut to length), simplified: four 6.2 x 6 slots and the centre bore."""
    x0, x1 = P["PostX"]
    y0, y1 = P["PostY"]
    z0, z1 = P["PostBottomZ"], P["RailBottomZ"]
    p = Box(x0, x1, y0, y1, z0, z1)
    sx, sy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    for bx0, bx1, by0, by1 in ((sx - 3.1, sx + 3.1, y0 - 1, y0 + 6), (sx - 3.1, sx + 3.1, y1 - 6, y1 + 1),
                               (x0 - 1, x0 + 6, sy - 3.1, sy + 3.1), (x1 - 6, x1 + 1, sy - 3.1, sy + 3.1)):
        p = p.cut(Box(bx0, bx1, by0, by1, z0 - 1, z1 + 1))
    return p.cut(Part.makeCylinder(2.1, z1 - z0 + 2, V(sx, sy, z0 - 1)))


def Brackets():
    """Two 2020 corner brackets (bought), on the post's x faces, their other legs under the rail."""
    x0, x1 = P["PostX"]
    y0, y1 = P["PostY"]
    zt = P["RailBottomZ"]
    out = None
    for xf, sd in ((x0, -1), (x1, 1)):
        a, b = sorted((xf, xf + sd * 3.0))
        c, d = sorted((xf, xf + sd * 20.0))
        br = Box(a, b, y0 + 1, y1 - 1, zt - 20.0, zt).fuse(Box(c, d, y0 + 1, y1 - 1, zt - 3.0, zt))
        out = br if out is None else out.fuse(br)
    return out


# ---------------------------------------------------------------- reference parts (not printed)

def Syringe():
    s = Part.makeCone(P["TipR"], P["TipBaseR"], P["ConeZ0"], V(0, 0, 0))
    s = s.fuse(Part.makeCone(P["TipBaseR"], P["BarrelR"], P["ShoulderZ"] - P["ConeZ0"], V(0, 0, P["ConeZ0"])))
    s = s.fuse(Part.makeCylinder(P["BarrelR"], P["BarrelTopZ"] - P["ShoulderZ"], V(0, 0, P["ShoulderZ"])))
    # the flange's hub at the top (45 OD); the finger flanges' outline and direction are not measured, so left out
    s = s.fuse(Part.makeCylinder(P["FlangeHubR"], P["FlangeT"], V(0, 0, P["BarrelTopZ"] - P["FlangeT"])))
    return s.cut(Part.makeCylinder(P["TipBore"] / 2, 2.0, V(0, 0, -1.0)))   # the tip's bore at its end


def Servo():
    sz0 = Pz - P["ShaftFromEnd"]
    body = Box(Px - P["ServoW"] / 2, Px + P["ServoW"] / 2, P["CaseTopY"], P["CaseTopY"] + P["ServoH"], sz0, sz0 + P["ServoL"])
    e = (P["EarSpan"] - P["ServoL"]) / 2
    ey = P["CaseTopY"] + P["EarOff"]
    ears = Box(Px - P["ServoW"] / 2, Px + P["ServoW"] / 2, ey, ey + P["EarT"], sz0 - e, sz0 + P["ServoL"] + e)
    dome = CylY((Px, Pz), 5.9, P["HornY"][1] + 1.6, P["CaseTopY"] + 0.01)
    return body.fuse(ears).fuse(dome)


HornPinY = (HornH + P["HornPinPress"] - P["HornPinL"], HornH + P["HornPinPress"])


def HornTube(c=(0.0, 0.0)):
    """Printed tube between the horn and the arm, centred on c in x-z: the M2 screw comes in from the horn's
    side, the 3 x 8 pin is glued into the end that faces the arm."""
    t = CylY(c, P["TubeD"] / 2, HornH, P["HornY"][0])
    t = t.cut(CylY(c, (P["HornPinD"] - 0.1) / 2, HornH - 1.0, HornH + P["HornPinPress"]))       # pin bore
    t = t.cut(CylY(c, P["HornPilotD"] / 2, P["HornY"][0] - P["HornPilotDepth"], P["HornY"][0] + 1.0))
    return t.removeSplitter()


def HornParts(psi):
    """Horn with its centre screw and the M2 x 5 pin screw; the printed tube; the 3 x 8 pin; at the absolute
    horn angle psi."""
    y0, y1, rr = P["HornCentreScrew"]
    hub = CylY((Px, Pz), 3.5, P["HornY"][0], P["CaseTopY"]).fuse(CylY((Px, Pz), rr, y0, y1 + 0.01))
    L = P["HornHoleR"] + 3.0
    bar = XZSolid(Hull(CirclePts((Px, Pz), P["HornW"] / 2) + CirclePts(Polar(L - P["HornW"] / 2, psi), P["HornW"] / 2)),
                  P["HornY"][0], P["HornY"][1])
    pin = Polar(P["HornHoleR"], psi)
    head = CylY(pin, 1.9, P["HornY"][1], P["HornY"][1] + 1.4)
    screw = CylY(pin, 1.0, P["HornY"][1] - P["HornScrewL"], P["HornY"][1])
    return {"horn": hub.fuse(bar).fuse(head).fuse(screw), "tube": HornTube(pin),
            "pin": CylY(pin, P["HornPinD"] / 2, *HornPinY)}


def HornStack(psi):
    """Everything on the horn as one solid, for the clearance checks."""
    h = HornParts(psi)
    return h["horn"].fuse(h["tube"]).fuse(h["pin"])


def AnchorHardware(a):
    """The 4 x 16 anchor pin through the plate and boss into the body, and its M3 x 6 grub screw from the
    block's top (modelled at the tap drill size)."""
    pin = CylY(a, P["PinD"] / 2, *P["AnchorPinY"])
    grub = Part.makeCylinder(1.2, 6.0, V(a[0], AnchorGrubY, a[1] + P["PinD"] / 2), V(0, 0, 1))
    return pin.fuse(grub)


def CylX(x0, x1, r):
    """Cylinder along the strut's local x, on the strut's axis plane."""
    return Part.makeCylinder(r, x1 - x0, V(x0, P["StrutY"], 0), V(1, 0, 0))


def PinHoleY(x, r=None):
    r = P["PivotHoleD"] / 2 if r is None else r
    return Part.makeCylinder(r, 20, V(x, P["StrutY"] - 10, 0), V(0, 1, 0))


def SlabCut(x0, x1):
    """Removes material outside y 4.5..10.5 between x0 and x1, around a pivot."""
    y0, y1 = P["StrutY"] - 3.0, P["StrutY"] + 3.0
    return Box(x0, x1, y0 - 10, y0, -10, 10).fuse(Box(x0, x1, y1, y1 + 10, -10, 10))


def PivotDisc():
    """A disc round a strut end's pivot hole, across the strut's whole width, so the flats leave a full wall."""
    return Part.makeCylinder(P["PivotDiscR"], 6.0, V(0, P["StrutY"] - 3.0, 0), V(0, 1, 0))


def StrutEye(boss=True):
    """The eye on the crank, in the strut's local frame: crank pivot at x 0, the strut along +x. Its boss
    bears on the arm's +y face (in place of the washers under the old crank screw)."""
    rs = P["SeatD"] / 2
    e = CylX(-4.0, P["EyeCT"], rs).cut(SlabCut(-5.0, 4.0))
    e = e.fuse(PivotDisc())             # full width round the pivot hole, where the flats would thin it
    if boss:
        e = e.fuse(CylY((0.0, 0.0), P["EyeBossR"], P["EyeBossY0"], P["StrutY"] - 3.0 + 0.01))
    e = e.cut(PinHoleY(0.0))
    e = e.cut(CylX(P["EyeCT"] - P["RodPress"], P["EyeCT"] + 1, P["RodD"] / 2 - 0.05))   # rod bore
    return e.removeSplitter()


def StrutBody():
    """The guide body on the anchor, local frame: anchor pivot at x 0, the strut along -x."""
    b = CylX(-BodyCA, 4.0, P["BodyD"] / 2).cut(SlabCut(-P["PinClr"], 5.0))   # flats under the boss, off the rod bore
    b = b.fuse(PivotDisc()).cut(PinHoleY(0.0))
    b = b.cut(CylX(-BodyCA - 1, -P["PinClr"], P["RodD"] / 2 + 0.1))                     # blind rod bore
    return b.removeSplitter()


def PlaceStrut(shape, origin, u):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, -1, 0), Deg(math.atan2(u[1], u[0])))
    s.translate(V(origin[0], 0, origin[1]))
    return s


def StrutAt(phi, anchor=None, parts=("eye", "rod", "spring", "body"), eyeBoss=True):
    """The strut at arm angle phi, in the cap frame (eyeBoss False leaves out the eye's boss, which bears on
    the arm by design, for the clearance checks)."""
    A = AnchorPt if anchor is None else anchor
    T = Rot2(CrankPt0, phi)
    d = (A[0] - T[0], A[1] - T[1])
    L = math.hypot(*d)
    u = (d[0] / L, d[1] / L)
    out = []
    if "eye" in parts:
        out.append(PlaceStrut(StrutEye(eyeBoss), T, u))
    if "rod" in parts:
        out.append(PlaceStrut(CylX(P["EyeCT"] - P["RodPress"], P["EyeCT"] + RodOut, P["RodD"] / 2), T, u))
    if "spring" in parts:
        s0, s1 = P["EyeCT"], L - BodyCA
        sp = CylX(s0, s1, P["SpringOD"] / 2).cut(CylX(s0 - 1, s1 + 1, P["SpringOD"] / 2 - P["WireD"]))
        out.append(PlaceStrut(sp, T, u))
    if "body" in parts:
        b = StrutBody()
        b.translate(V(L, 0, 0))
        out.append(PlaceStrut(b, T, u))
    sh = out[0]
    for o in out[1:]:
        sh = sh.fuse(o)
    return sh


# ---------------------------------------------------------------- mechanics

ArmGravity = {}   # filled once by Checks: mass (g) and centre of mass (x, z) of arm, cup and stopper, closed


def GravityM(phi):
    """Moment of the arm's own weight about the pivot (counter-clockwise positive)."""
    if not ArmGravity:
        return 0.0
    c = Rot2(ArmGravity["cog"], phi)
    return -ArmGravity["m"] / 1000 * 9.81 * (c[0] - Px)


def SpringState(phi, anchor=None, k=None, shim=None):
    """Spring length, its force and its moment on the arm plus the arm's weight (counter-clockwise,
    opening, positive)."""
    a = AnchorPt if anchor is None else anchor
    k = SpringK if k is None else k
    shim = P["SeatShim"] if shim is None else shim
    t = Rot2(CrankPt0, phi)
    d = (t[0] - a[0], t[1] - a[1])              # the strut pushes the crank away from the anchor
    L = math.hypot(*d)
    s = L - P["EyeCT"] - BodyCA - shim
    F = k * (P["SpringLf"] - s) if s < P["SpringLf"] else 0.0
    M = Cross((t[0] - Px, t[1] - Pz), (F * d[0] / L, F * d[1] / L)) + GravityM(phi)
    return s, F, M


def FaceState(phi):
    """Face centre and the face normal (pointing out of the face, toward the tip when closed)."""
    return Rot2((0.0, 0.0), phi), (-math.sin(Rad(phi)), math.cos(Rad(phi)))


def ContactGap(phi, tip):
    """Smallest signed distance of the tip end ring above the face plane (in the x-z section)."""
    c, n = FaceState(phi)
    return min(n[0] * (tip[0] + s * P["TipR"] - c[0]) + n[1] * (tip[1] - c[1]) for s in (-1, 1))


def SolveContact(tip, anchor=None, k=None, shim=None):
    """Arm angle where the face meets the tip end; the tip force with the load at the touching edge
    and at the ring's centre (the two ends of its range as the silicone takes up the tilt); the
    offset of the tip centre from the face centre. None if the arm reaches its over-travel stop first."""
    lo, hi = -P["OverTravel"], 25.0
    if ContactGap(lo, tip) > 0:
        return None
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if ContactGap(mid, tip) > 0:
            hi = mid
        else:
            lo = mid
    phi = 0.5 * (lo + hi)
    c, n = FaceState(phi)
    _, _, Ms = SpringState(phi, anchor, k, shim)
    Fs = []
    for q in ((tip[0] + (1 if n[0] < 0 else -1) * P["TipR"], tip[1]), tip):
        Fs.append(Ms / Cross((q[0] - Px, q[1] - Pz), n))
    off = math.hypot((tip[0] - c[0]) * n[1] - (tip[1] - c[1]) * n[0], P["TipXYTol"])
    return phi, min(Fs), max(Fs), off


# ---------------------------------------------------------------- checks

def MinDist(a, b):
    return a.distToShape(b)[0]


def MaxRadius(shape):
    pts, _ = shape.tessellate(0.1)
    return max(math.hypot(p.x, p.y) for p in pts)


def Overhang(shape):
    """Area of flat faces off the bed that face downward at more than 45 deg from vertical."""
    a = 0.0
    for f in shape.Faces:
        if f.Surface.__class__.__name__ != "Plane" or f.BoundBox.ZMin < 1e-3:
            continue
        u0, u1, v0, v1 = f.ParameterRange
        n = f.normalAt(0.5 * (u0 + u1), 0.5 * (v0 + v1))
        if n.z < -0.7071:
            a += f.Area
    return a


MinWall = 1.2


def HoleWall(shape, normal, off, c, r):
    """Least wall round a hole of radius r centred on c, in the section of shape by the plane normal . p = off:
    the distance from c to the nearest section edge that is not the hole's own, less r."""
    d = 9e9
    for wire in shape.slice(V(*normal), off):
        for e in wire.Edges:
            cv = getattr(e.Curve, "Center", None)
            if cv is not None and (cv - c).Length < 0.05 and abs(e.Curve.Radius - r) < 0.05:
                continue
            d = min(d, e.distToShape(Part.Vertex(c))[0])
    return d - r


def BedArea(shape):
    """Area of the faces lying on z = 0 (the build plate)."""
    return sum(f.Area for f in shape.Faces if f.BoundBox.ZMax < 1e-3)


def Checks(parts):
    out, bad = [], 0

    def Flag(ok):
        nonlocal bad
        bad += 0 if ok else 1
        return "" if ok else "  FAIL"

    arm, cup, yoke = parts["CapArm"], parts["StopperCup"], parts["CapYoke"]
    stopper, syr, servo = Stopper(), Syringe(), Servo()
    post, brk = Post(), Brackets()
    pieces = [(arm, P["AsaRho"]), (cup, P["AsaRho"]), (stopper, 1.15e-3)]      # silicone about 1.15 g/cm3
    m_ = sum(sh.Volume * rho for sh, rho in pieces)
    ArmGravity.update(m=m_, cog=(sum(sh.Solids[0].CenterOfMass.x * sh.Volume * rho for sh, rho in pieces) / m_,
                                 sum(sh.Solids[0].CenterOfMass.z * sh.Volume * rho for sh, rho in pieces) / m_))
    out.append("Tip cap (issue 243): pivot (%.1f, %.1f) from the tip end, arm %.1f to the face, swing %.0f deg" % (Px, Pz, ArmR, P["Swing"]))
    out.append("The syringe is measured (owner, 2026-11-24); machine dimensions are photo estimates; servo and spring are typical")
    out.append("or required values.")
    out.append("")
    out.append("Stopper and cup (size 00 silicone %.0f / %.0f x %.0f, big end on the tip)" % (P["StopBigD"], P["StopSmallD"], P["StopL"]))
    mouth = StopDia(P["Proud"])
    sink = P["Interf"] / ((P["StopBigD"] - P["StopSmallD"]) / P["StopL"])
    out.append("  bore: 1:%.1f taper on diameter, %.2f at the mouth to %.2f at the small end (%.1f under the stopper)," % (
        P["StopL"] / (P["StopBigD"] - P["StopSmallD"]), mouth - P["Interf"], P["StopSmallD"] - P["Interf"], P["Interf"]))
    out.append("    so a pushed-in stopper stands about %.1f proud (%.0f nominal + %.1f from the press fit); %.1f clear below its" % (
        P["Proud"] + sink, P["Proud"], sink, P["FloorClear"]))
    out.append("    small end, so the taper, not the floor, locates it; vent hole %.0f in the floor" % P["VentD"])
    cover = P["StopBigD"] / 2 - P["TipR"]
    out.append("  face %.0f over the %.2f tip end (measured; bore %.2f): %.1f of overlap all round when centred" % (
        P["StopBigD"], 2 * P["TipR"], P["TipBore"], cover))
    out.append("  the seal force pushes the stopper deeper into its taper; uncapping pulls the tip away and")
    out.append("    puts no load on the fit")
    out.append("")
    out.append("Seal force on the tip (strut spring %.1f x %.0f x %.0f, %d laps, seat washers %.1f; the arm's own %.0f g included)" % (
        P["WireD"], P["SpringOD"], P["SpringLf"], P["SpringLaps"], P["SeatShim"], ArmGravity["m"]))
    rows = []
    fLo, fHi, worstOff, worstPhi = 9e9, -9e9, 0.0, 0.0
    for dz in (-P["TipZTol"], 0.0, P["TipZTol"]):
        for dx in (-P["TipXTol"], 0.0, P["TipXTol"]):
            r = SolveContact((dx, dz))
            rows.append(r)
            if r is None:
                continue
            phi, f0, f1, off = r
            fLo, fHi = min(fLo, f0), max(fHi, f1)
            worstOff = max(worstOff, off)
            worstPhi = max(worstPhi, abs(phi))
    nom = SolveContact((0.0, 0.0))
    ok = nom is not None and 1.6 <= nom[1] and nom[2] <= 3.0
    out.append("  nominal: closes at phi %.2f deg with %.2f to %.2f N on the tip (load at the ring edge or centre)%s" % (
        nom[0], nom[1], nom[2], Flag(ok)))
    ok = all(r is not None for r in rows) and fLo >= 1.3 and fHi <= 4.0
    out.append("  tip end +-%.1f in z and +-%.1f in x: %.2f to %.2f N, closing within +-%.1f deg%s" % (
        P["TipZTol"], P["TipXTol"], fLo, fHi, worstPhi, Flag(ok)))
    ok = worstOff <= cover - P["EdgeR"]
    out.append("  worst offset of the tip centre from the face centre (with +-%.1f in y): %.2f; the ring stays on" % (
        P["TipXYTol"], worstOff))
    out.append("    the face up to %.1f, less %.1f for the stopper's moulded edge%s" % (cover, P["EdgeR"], Flag(ok)))
    # tilt: the face meets the tip at phi_c, not square; the ring then touches at one edge first
    wedge = 2 * P["TipR"] * math.tan(Rad(worstPhi))
    perMm = SolveContact((0.0, 1.0))[0]
    a = math.pi * P["TipR"] ** 2
    indent = nom[2] / a / P["SiliconeE"] * 2 * P["TipR"] * math.pi / 4   # flat punch on a half-space, rough
    out.append("  face tilt: %.1f deg per mm of tip height error, so +-%.1f deg over the tolerance: a %.2f wedge across the" % (
        abs(perMm), worstPhi, wedge))
    out.append("    ring, against about %.2f of indentation at 2 N (E %.1f MPa, flat punch, rough). RISK, not checked:" % (
        indent, P["SiliconeE"]))
    out.append("    the seal needs the tip height to repeat within about +-%.1f from one syringe to the next, or a" % (
        math.degrees(math.atan(indent / (2 * P["TipR"]))) / abs(perMm)))
    out.append("    self-aligning cup; bench T4 decides")
    kAlt = P["GMod"] * P["WireD"] ** 4 / (8 * SpringDm ** 3 * P["AltSpring"]["Na"])
    shims = [P["SeatWasherT"] * n for n in range(4)]
    Cs_ = SpringDm / P["WireD"]
    Kw_ = (4 * Cs_ - 1) / (4 * Cs_ - 4) + 0.615 / Cs_
    phisAll = [-P["OverTravel"]] + [P["Swing"] * k / 340 for k in range(341)]

    def StackOk(t):
        """A seat-washer stack is allowed only if the spring stays off solid (both readings of the label) and under
        the allowable shear at its shortest, with both rates."""
        sm = min(SpringState(f, shim=t)[0] for f in phisAll)
        taus = [8 * kk * (P["SpringLf"] - sm) * SpringDm * Kw_ / (math.pi * P["WireD"] ** 3) for kk in (SpringK, kAlt)]
        return sm >= SpringSolid + P["SolidMargin"] and sm >= P["AltSpring"]["Solid"] + 0.5 and max(taus) <= P["TauAllow"]
    okStacks = [t for t in shims if StackOk(t)]
    out.append("  seal by seat washers (%.1f each; ring centre to edge), as estimated (k %.3f) / if 12 coils are active (k %.3f):" % (
        P["SeatWasherT"], SpringK, kAlt))
    out.append("    " + "; ".join("%.1f: %.2f..%.2f / %.2f..%.2f N%s" % (
        t, SolveContact((0.0, 0.0), shim=t)[1], SolveContact((0.0, 0.0), shim=t)[2],
        SolveContact((0.0, 0.0), k=kAlt, shim=t)[1], SolveContact((0.0, 0.0), k=kAlt, shim=t)[2],
        "" if t in okStacks else " (NOT allowed)") for t in shims))
    ok = P["SeatShim"] in okStacks
    out.append("    use at most %.1f of washers: more puts the spring near solid or over the allowable shear%s" % (
        max(okStacks) if okStacks else 0.0, Flag(ok)))
    out.append("")
    out.append("Coilover strut (the spring rides on a %.0f mm steel rod that slides in the body's blind bore)" % P["RodD"])
    phis = [P["Swing"] * k / 340 for k in range(341)]
    states = [SpringState(f) for f in phis]
    Ls = [s_[0] for s_ in states]
    kdc = min(range(len(phis)), key=lambda k: Ls[k])
    phiDC = phis[kdc]
    out.append("  spring rate %.3f N/mm from G %.0f GPa and %d active coils: an ESTIMATE, measure it (a 500 g mass should" % (
        SpringK, P["GMod"] / 1000, SpringNa))
    out.append("    compress it about %.1f mm); solid length %.1f" % (0.5 * 9.81 / SpringK, SpringSolid))
    out.append("  spring length %.1f closed, %.1f at dead centre (phi %.1f), %.1f open; force %.1f / %.1f / %.1f N" % (
        Ls[0], Ls[kdc], phiDC, Ls[-1], states[0][1], states[kdc][1], states[-1][1]))
    allF = phis + [-P["OverTravel"]]
    sMin = min(SpringState(f)[0] for f in allF)
    sMax = max(SpringState(f)[0] for f in allF)
    ok = sMin >= SpringSolid + P["SolidMargin"] and sMin >= P["AltSpring"]["Solid"] + 0.5 and sMax <= P["SpringLf"] - 0.5
    out.append("  shortest %.1f: %.1f off solid as estimated (%.1f), %.1f if 12 coils are active with unground ends (%.1f);" % (
        sMin, sMin - SpringSolid, SpringSolid, sMin - P["AltSpring"]["Solid"], P["AltSpring"]["Solid"]))
    out.append("    longest %.1f against %.1f free: always preloaded%s" % (sMax, P["SpringLf"], Flag(ok)))
    Cs = SpringDm / P["WireD"]
    Kw = (4 * Cs - 1) / (4 * Cs - 4) + 0.615 / Cs
    Ks = 1 + 0.5 / Cs
    Fmax = SpringK * (P["SpringLf"] - sMin)
    tau = 8 * Fmax * SpringDm * Kw / (math.pi * P["WireD"] ** 3)
    ok = tau <= P["TauAllow"]
    out.append("  shear at the shortest: %.0f MPa static (Ks %.2f), %.0f with the Wahl factor (%.2f, %.1f N) against %.0f" % (
        tau * Ks / Kw, Ks, tau, Kw, Fmax, P["TauAllow"]))
    out.append("    assumed; every cap cycle loads it, so it has a finite life: a wear part, swap it if it loses over 0.5 of")
    out.append("    free length%s" % Flag(ok))
    insMin, insMax, bore = RodOut - sMax, RodOut - sMin, BodyCA - P["PinClr"]
    tol = P["RodTol"]
    ok = (insMin - tol >= P["MinEngage"] - 1e-6 and bore - insMax - tol >= P["MinSpare"] - 1e-6
          and P["RodPress"] >= P["MinPress"] - 1e-6)
    out.append("  rod: a %.0f x %.0f dowel pin from the kit, %.1f deep in the eye; it runs %.1f to %.1f deep in the" % (
        P["RodD"], P["RodL"], P["RodPress"], insMin, insMax))
    out.append("    body's %.1f bore, %.1f spare at the bottom; with %.1f on its length, at least %.1f engaged (%.1f needed)" % (
        bore, bore - insMax, tol, insMin - tol, P["MinEngage"]))
    out.append("    and %.1f spare (%.1f needed)%s" % (bore - insMax - tol, P["MinSpare"], Flag(ok)))
    webE = P["EyeCT"] - P["RodPress"] - P["PivotHoleD"] / 2
    webB = P["PinClr"] - P["PivotHoleD"] / 2
    ok = webE >= 1.9 and webB >= 1.9
    out.append("  webs between the rod bores and the pivot holes: eye %.2f, body %.2f%s" % (webE, webB, Flag(ok)))
    webC = P["CrankR"] - P["PinPressD"] / 2 - P["DowelBore"] / 2
    webL = P["CrankLobeR"] - P["PinPressD"] / 2
    ok = webC >= 2.0 and webL >= 2.0
    out.append("  crank pin's bore in the arm, as drawn: %.2f to the dowel bore, %.2f to the crank lobe's edge (0.05 less drilled)%s" % (webC, webL, Flag(ok)))
    grubTop = AnchorPt[1] + P["PinD"] / 2 + 6.0
    ok = grubTop <= P["PlateTopZ"] - 0.3
    out.append("  anchor pin's M3 x 6 grub screw from the block's top: its top sits %.1f below the top face%s" % (
        P["PlateTopZ"] - grubTop, Flag(ok)))
    wallT = (P["TubeD"] - P["HornPinD"] + 0.1) / 2
    webT = (P["HornY"][0] - P["HornPilotDepth"]) - HornPinY[1]
    engT = P["ArmT"] / 2 - HornPinY[0]
    tipT = P["HornPilotDepth"] - (P["HornScrewL"] - (P["HornY"][1] - P["HornY"][0]))
    ok = wallT >= 1.5 and webT >= P["HornFloor"] - 1e-6 and tipT >= 0.3 and engT >= 0.5 * P["ArmT"] + 0.25
    out.append("  horn tube: %.2f wall round the pin's bore as drawn (%.2f after drilling, limit 1.5), %.2f floor between" % (
        wallT, wallT - 0.05, webT))
    out.append("    the bore and the screw's pilot, the M2 x %.0f's tip %.2f off the pilot's bottom; the pin rides %.2f deep in the arm's %.0f slot%s" % (
        P["HornScrewL"], tipT, engT, P["ArmT"], Flag(ok)))
    # hoop strain at a bore that a stiff pin holds open: the interference over the bore's diameter
    s4 = 100.0 * (P["PinD"] - P["PinPressD"]) / P["PinPressD"]
    s3 = 100.0 * 0.1 / (P["HornPinD"] - 0.1)
    out.append("  crank pin, rod and horn pin: do NOT press them into the printed bores (drawn 0.1 under the pin). The ASA round")
    out.append("    a bore would stay stretched by %.1f %% (the two %.0f mm pins) or %.1f %% (the %.0f mm pin), and printed ASA breaks at" % (
        s4, P["PinD"], s3, P["HornPinD"]))
    out.append("    %.1f %% along the layers and %.1f %% across them; printed holes also come out smaller than drawn. Expect cracks" % (
        P["AsaBreakXY"], P["AsaBreakZ"]))
    out.append("    with time (judgment, not tested). Drill the three bores to the pin's size and glue the pins in")
    mOpen, mClosed, mOver = states[-1][2], states[0][2], SpringState(-P["OverTravel"])[2]
    gM = abs(GravityM(P["Swing"]))
    mOpenAlt = SpringState(P["Swing"], k=kAlt)[2]
    ok = mOpen > 2 * gM and mOpenAlt > 1.5 * gM and mClosed < -30.0 and mOver < -30.0
    out.append("  net of the arm's weight (%.1f N mm open): holds open with %.1f N mm (%.1f if 12 coils are active), closed with" % (
        gM, mOpen, mOpenAlt))
    out.append("    %.0f, and at the over-travel stop (no syringe) with %.0f%s" % (-mClosed, -mOver, Flag(ok)))
    peelM = P["PeelN"] * ArmR
    need = max(abs(s[2]) + (peelM if f < 10 else 0.0) for f, s in zip(phis, states))
    springOnly = max(abs(s[2]) for s in states)
    margin = P["StallNm"] * 1000 / need
    ok = margin >= 1.3
    out.append("Servo (MG90S class, %.2f N m stall from seller listings)" % P["StallNm"])
    out.append("  largest spring moment over the swing %.0f N mm; with %.1f N of peel at the face near closed %.0f N mm;" % (
        springOnly, P["PeelN"], need))
    out.append("    stall margin %.1f%s" % (margin, Flag(ok)))
    lm = P["LostMotion"] / 2
    ok = phiDC + lm + 5 <= P["Swing"] and worstPhi + 3 <= lm and P["OverTravel"] + 1 <= lm and P["Swing"] <= P["ServoTravel"] - 5
    out.append("  lost motion +-%.0f deg: opening, the pin drags the arm past dead centre at a horn angle of %.0f; closing" % (
        lm, phiDC + lm))
    out.append("    at %.0f; at rest the pin sits within %.1f deg of mid-slot (tip tolerance), %.0f deg with no syringe;" % (
        phiDC - lm, worstPhi, P["OverTravel"]))
    out.append("    the servo turns %.0f of its nominal %.0f deg%s" % (P["Swing"], P["ServoTravel"], Flag(ok)))
    needT = P["Swing"] - (lm - worstPhi - 1.0)
    out.append("  the servo must really travel at least %.0f deg between S-closed and S-open, or at rest the pin reaches" % needT)
    out.append("    a slot end and the servo holds the arm against the spring; MEASURE it on the bench")
    s0 = (180 - P["Swing"]) / 2
    out.append("  M280 P2: closed S%.0f, open S%.0f; which way S grows turns the arm, and the real travel, are to be" % (s0, s0 + P["Swing"]))
    out.append("    bench-checked: with less travel the spring still snaps the arm home, but the pin then rests up to")
    out.append("    the shortfall off mid-slot")
    out.append("")
    out.append("Clearances over the swing (sampled every 2.5 deg from -%.0f to %.0f)" % (P["OverTravel"], P["Swing"]))
    armHW = CrankPin()
    moving = arm.fuse(cup).fuse(stopper).fuse(armHW)
    # the hub's end bears on the cheek face by design (0.15 off it), holding the arm in -y; the crank pin's end,
    # flush with it, runs over a relief; both are reported on their own below, so check the rest
    hubEnd = CylY((Px, Pz), P["CrankR"] + P["PinD"] / 2 + 0.5, P["HubY0"] - 1.0, -P["ArmT"] / 2)
    movingNoHub = arm.cut(hubEnd).fuse(cup).fuse(stopper).fuse(armHW.cut(hubEnd))
    fixedHW = yoke.fuse(servo).fuse(AnchorHardware(AnchorPt)).fuse(post).fuse(brk)
    worst = {"yoke": 9e9, "syringe": 9e9, "spring": 9e9, "horn": 9e9}
    # the body bears on the boss face by design (0.3 of axial play); check the rest of the yoke
    hx = P["AnchorBlockHalfX"] + 2.5
    yokeNoBoss = yoke.cut(CylY(AnchorPt, P["AnchorBossR"] + 2.5, P["AnchorBossY0"] - 0.5, P["PlateY"][0] + 0.5)).cut(
        Box(AnchorPt[0] - hx, AnchorPt[0] + hx, P["AnchorBossY0"] - 0.5, P["PlateY"][0] + 0.5, AnchorPt[1], P["PlateTopZ"] + 1.0))
    contactOpen = contactClosed = None
    n = int((P["Swing"] + P["OverTravel"]) / 2.5)
    for k in range(n + 1):
        f = -P["OverTravel"] + (P["Swing"] + P["OverTravel"]) * k / n
        m = RotY(moving, f)
        dy = MinDist(RotY(movingNoHub, f), fixedHW)
        if k == 0:
            contactClosed = dy
        elif k == n:
            contactOpen = dy
        elif -P["OverTravel"] + 3.0 <= f <= P["Swing"] - 3.0:   # the arm closes on a stop by design near each end
            worst["yoke"] = min(worst["yoke"], dy)
        if f >= 3.0:
            worst["syringe"] = min(worst["syringe"], MinDist(m, syr))
        sp = StrutAt(f)
        others = RotY(cup.fuse(stopper).fuse(arm), f).fuse(servo).fuse(syr)
        # the eye's boss bears on the arm's face by design: the arm is checked against the strut without it, and
        # everything else against the whole strut
        worst["spring"] = min(worst["spring"], MinDist(StrutAt(f, eyeBoss=False), others),
                              MinDist(sp, RotY(cup.fuse(stopper), f).fuse(servo).fuse(syr)))
        worst["strutYoke"] = min(worst.get("strutYoke", 9e9), MinDist(sp, yokeNoBoss))
        worst["bodyYoke"] = min(worst.get("bodyYoke", 9e9), MinDist(StrutAt(f, parts=("body",)), yoke))
        # pin offset d from mid-slot: before dead centre the pin leads (it pushes the arm there opening; the
        # spring snaps the arm ahead of it closing), past dead centre it trails; at a rest pose it sits where
        # the servo stopped (servo angle 0 closed, Swing open), so near closed d >= -phi and near open
        # d <= Swing - phi
        if f < phiDC:
            lo = max(-lm, -f) if f < 5.0 else 0.0
            ds = sorted(set((lo, max(lo, 0.0), lm)))
        else:
            hi = min(lm, P["Swing"] - f) if f > P["Swing"] - 5.0 else 0.0
            ds = sorted(set((-lm, min(hi, 0.0), hi)))
        for d in ds:
            hs = HornStack(EarAng0 + f + d)
            worst["horn"] = min(worst["horn"], MinDist(hs, yoke.fuse(sp).fuse(syr).fuse(RotY(armHW, f))))
    ok = worst["yoke"] >= 0.5
    out.append("  arm, cup, stopper and crank pin to the yoke, servo, anchor, post and brackets, more than 3 deg from a stop: %.2f%s" % (
        worst["yoke"], Flag(ok)))
    thrust = P["HubY0"] - P["CheekY"][1]
    pinEnd = P["CrankPinY"][0] - (P["CheekY"][1] - P["PinRelief"])
    chain = (P["EyeBossY0"] - P["ArmT"] / 2) + (P["AnchorBossY0"] - (P["StrutY"] + 3.0))
    ok = 0.1 <= thrust <= 0.3 and pinEnd >= 0.3 and chain <= 0.6 and P["HornGap"] > chain + 0.3
    out.append("  y hold of the arm (left out of the line above): its hub's end runs %.2f off the cheek face (the crank" % thrust)
    out.append("    pin's end %.2f off the relief under it), and the other way the eye's boss, rod and body stop it" % pinEnd)
    out.append("    %.2f out at the anchor boss;" % chain)
    out.append("    the horn tube's end stays %.2f off the arm's face, so the servo's seat height never touches it%s" % (
        P["HornGap"], Flag(ok)))
    so = MinDist(RotY(moving, P["Swing"]), yoke)
    sc = MinDist(RotY(moving, -P["OverTravel"]), yoke)
    ok = so <= 0.05 and sc <= 0.05
    out.append("  the arm meets the open stop at %.0f deg (gap %.2f) and the closed stop at -%.0f deg (gap %.2f)%s" % (
        P["Swing"], so, P["OverTravel"], sc, Flag(ok)))
    ok = worst["syringe"] >= 1.0
    out.append("  arm, cup and stopper to the syringe once 3 deg open: %.2f%s" % (worst["syringe"], Flag(ok)))
    ok = worst["spring"] >= 0.5
    out.append("  strut (eye, rod, spring, body) to the arm, cup, stopper, servo and syringe: %.2f%s" % (worst["spring"], Flag(ok)))
    grow = max(0.0, P["SeatWasherOD"] / 2 - P["SeatD"] / 2)
    ok = worst["spring"] - grow >= 0.3
    out.append("    with seat washers (%.0f OD against the seat's %.1f) at least %.2f%s" % (
        P["SeatWasherOD"], P["SeatD"], worst["spring"] - grow, Flag(ok)))
    ok = worst["strutYoke"] >= 0.5
    out.append("  strut to the yoke away from the anchor boss: %.2f (at the boss the body has 0.3 of axial play by design)%s" % (
        worst["strutYoke"], Flag(ok)))
    ok = worst["bodyYoke"] >= 0.25
    out.append("  strut body to the whole yoke, the boss included: %.2f%s" % (worst["bodyYoke"], Flag(ok)))
    out.append("  the spring has 0.8 of radial play on the rod, so it may brush the arm's face near open (rub only)")
    ok = worst["horn"] >= 0.5
    out.append("  horn stack (pin where the motion puts it in its slot) to the yoke, strut, crank pin, syringe: %.2f%s" % (
        worst["horn"], Flag(ok)))
    # assembly path: the servo goes in last from +y, horn, tube and pin already on it, the pin pointing along
    # InsertPinRay through the plate's open notch and into the arm's slot; the arm waits with mid-slot on that
    # ray, the eye and rod hanging on its crank pin, the dowel in
    phiI = (P["InsertPinRay"] - EarAng0 + 180.0) % 360.0 - 180.0
    unit = servo.fuse(HornStack(P["InsertPinRay"]))
    still = yoke.fuse(RotY(arm.fuse(armHW), phiI)).fuse(StrutAt(phiI, parts=("eye", "rod"))).fuse(syr).fuse(Dowel())
    pathMin = 9e9
    for j in range(1, 53):
        u = unit.copy()
        u.translate(V(0, 0.5 * j, 0))
        pathMin = min(pathMin, MinDist(u, still))
    ok = pathMin >= 0.1 and -P["OverTravel"] < phiI < P["DCAngle"] - 10.0
    out.append("  assembly path: the servo with horn, tube and pin goes in last from +y, the pin pointing at %.0f deg into" % (
        P["InsertPinRay"]))
    out.append("    the slot of the arm waiting at %.1f deg (strut not yet in): at least %.2f clear over the last 26 mm%s" % (
        phiI, pathMin, Flag(ok)))
    for nm, shp in (("yoke", yoke), ("post and brackets", post.fuse(brk)), ("servo", servo)):
        d = MinDist(shp, syr)
        ok = d >= 1.5
        out.append("  %s to the syringe: %.2f%s" % (nm, d, Flag(ok)))
    out.append("")
    out.append("Envelope (relative to the tip end)")
    lowest = min(RotY(moving, P["Swing"] * k / 68).BoundBox.ZMin for k in range(69))
    rimR = P["BowlRimR"] - P["BowlRimUnc"]
    lowOut = 9e9
    for k in range(69):
        pts, _ = RotY(moving, P["Swing"] * k / 68).tessellate(0.3)
        for q in pts:
            if math.hypot(q.x, q.y) >= rimR:
                lowOut = min(lowOut, q.z)
    uncap = max(-lowest + 5.0, P["RimAboveChuck"] - lowOut + 5.0 if lowOut < 9e8 else 0.0)
    ob = RotY(moving, P["Swing"])
    rmax = MaxRadius(ob)
    obb = ob.BoundBox
    out.append("  the swing reaches %.1f below the tip end, and beyond the rim's smallest photo radius %.1f it reaches" % (
        -lowest, rimR))
    out.append("    %.1f below the tip end; so uncap and recap with the tip at least %.0f above the chuck top (rim %.0f above it," % (
        -lowOut if lowOut < 9e8 else float("nan"), uncap, P["RimAboveChuck"]))
    out.append("    photo, and 5 to spare); the uncap height is a B value, set on the bench from the measured rim")
    out.append("  parked open: cap at x %.0f..%.0f, z %.0f..%.0f, at most %.1f from the syringe axis (tessellated)" % (
        obb.XMin, obb.XMax, obb.ZMin, obb.ZMax, rmax))
    rimZ = P["RimAboveChuck"] - P["DispenseAboveChuck"]
    ok = rmax <= P["BowlRimR"] - P["BowlRimUnc"] - 2.0
    out.append("  during a dose (tip %.0f above the chuck, rim about %.0f above the tip, photo) the parked cap stays inside" % (
        P["DispenseAboveChuck"], rimZ))
    out.append("    the rim's smallest photo radius %.1f%s" % (P["BowlRimR"] - P["BowlRimUnc"], Flag(ok)))
    ok = obb.ZMin > -P["DispenseAboveChuck"] + 2
    out.append("  parked open, its lowest point is %.1f above the chuck during a dose%s" % (obb.ZMin + P["DispenseAboveChuck"], Flag(ok)))
    out.append("  open, the stopper face points down (%.0f deg), so a drop from it falls into the bowl beside the chuck" % (
        90 + P["Swing"] - 360 if 90 + P["Swing"] > 180 else 90 + P["Swing"]))
    onSyringe = {"yoke": yoke, "post": post, "servo": servo, "anchor pin": AnchorHardware(AnchorPt),
                 "horn": HornStack(EarAng0 + P["Swing"]), "arm, cup and stopper": ob, "strut": StrutAt(P["Swing"])}
    lowName, lowZ = min(((k_, v.BoundBox.ZMin) for k_, v in onSyringe.items()), key=lambda t: t[1])
    ok = lowZ >= -P["DispenseAboveChuck"] + P["ChuckClear"]
    out.append("  during a dose nothing on the syringe comes closer than %.1f to the chuck top (lowest: the %s)%s" % (
        lowZ + P["DispenseAboveChuck"], lowName, Flag(ok)))
    out.append("")
    # below the rim's height during a dose, everything must sit inside the rim's smallest radius
    rimTop = P["RimAboveChuck"] - P["DispenseAboveChuck"]
    rOut, who = 0.0, ""
    for k_, v in onSyringe.items():
        pts, _ = v.tessellate(0.3)
        for q in pts:
            if q.z < rimTop + P["ChuckClear"]:
                r_ = math.hypot(q.x, q.y)
                if r_ > rOut:
                    rOut, who = r_, k_
    ok = rOut <= rimR - 2.0
    pr = max(math.hypot(x, y) for x in P["PostX"] for y in P["PostY"])
    out.append("  during a dose, below the rim's height (+%.0f) nothing reaches past r %.1f (the %s), inside the rim's" % (
        P["ChuckClear"], rOut, who))
    out.append("    smallest photo radius %.1f; the post ends %.1f above the rim (photo) and reaches r %.1f%s" % (
        rimR, P["PostBottomZ"] - rimTop, pr, Flag(ok and P["PostBottomZ"] - rimTop >= P["ChuckClear"])))
    out.append("")
    out.append("Bracket (2020 post on two corner brackets under the +v shelf rail; the yoke bolted to the post's slot)")
    L = P["RailBottomZ"] - P["PostBottomZ"]
    sx = 0.5 * sum(P["PostX"])
    zb = 0.5 * sum(P["YokeBoltZ"])
    F = 2.0
    My, Mx = F * sx, F * 0.5 * sum(P["PostY"])
    th = math.hypot(Mx, My) * L / (P["AluE"] * P["PostI"])
    dPost = th * math.hypot(sx, zb)
    # the compliant part is the ASA yoke: its bridge carries the strut's closed force plus the seal from the cheek
    # (the pivot) to the plate, as a cantilever across y
    Fb = SpringState(0.0)[1] + 2.0
    Lb = P["PlateY"][0] - P["CheekY"][1]
    hb = P["BridgeZ"][1] - P["BridgeZ"][0]
    bb = P["ColumnX"][1] - P["ColumnX"][0]
    dB = Fb * Lb ** 3 / (3 * P["AsaE"] * bb * hb ** 3 / 12)
    sB = Fb * Lb * (hb / 2) / (bb * hb ** 3 / 12)
    ok = dB <= 0.05 and dPost <= 0.01
    out.append("  under the closed load (%.1f N from the strut and the seal) the ASA bridge, %.0f deep over %.0f, deflects about" % (
        Fb, hb, Lb))
    out.append("    %.3f mm at %.1f MPa (E %.0f MPa, long-term, derived); the aluminium post adds %.4f; the bolted joints, with" % (
        dB, sB, P["AsaE"], dPost))
    out.append("    M5 preload far above these loads, are taken as rigid%s" % Flag(ok))
    up = (P["RailBottomZ"] - 20.0) - P["PlateTopZ"]          # the plate's top up to the corner brackets
    down = min(P["YokeBoltZ"]) - 5.0 - P["PostBottomZ"]       # the lower T-nut (10 long) stays in the post
    ok = down >= 3.0 and up >= 3.0
    out.append("  height: the post's bottom must stay above the rim during a dose, a fixed height above the tip end, so the")
    out.append("    post's cut length is the set-up: measure the rail's bottom face to the tip end (photo %.0f +-%.0f), cut the" % (
        P["RailBottomZ"], P["TipZUnc"]))
    out.append("    post square to that less %.0f; then the yoke's T-nuts slide %.0f down and %.0f up in the slot for the fine" % (
        P["PostBottomZ"], down, up))
    out.append("    setting, against about +-1.5 of measuring and cutting error%s" % Flag(ok))
    # square: nothing keys the plate to the post; the two bolts' friction must hold the yoke against turning about
    # y under the loads from outside the cap (the seal's reaction at the tip end and the peel on uncapping; the
    # strut and the servo act inside it)
    zb = 0.5 * sum(P["YokeBoltZ"])
    lever = math.hypot(sx, zb)
    # the largest push at the face: the seal and the peel, or the servo at stall if its S values are set wrong
    fFace = max(fHi + P["PeelN"], P["StallNm"] * 1000 / ArmR)
    need = fFace * lever
    spacing = abs(P["YokeBoltZ"][1] - P["YokeBoltZ"][0])
    have = 2 * P["BoltMu"] * P["BoltPreload"] * spacing / 2
    F0 = P["BoltTorque"] / (P["NutFactor"] * 0.005)
    bearing = F0 / (math.pi / 4 * (P["WasherOD"] ** 2 - 5.5 ** 2))
    ok = have >= 2.0 * need and bearing <= P["AsaBearing"]
    out.append("  square: the plate sits flat on the washers, with no key; the two bolts %.0f apart hold it by friction:" % spacing)
    out.append("    %.0f N mm (mu %.1f ASSUMED and %.0f N a bolt, the preload after the ASA creeps) against %.0f N mm" % (
        have, P["BoltMu"], P["BoltPreload"], need))
    out.append("    from %.1f N at the tip end, %.0f from the bolts (the servo at stall with wrong S values; the seal and the" % (fFace, lever))
    out.append("    peel give %.1f N); tighten to %.1f N m (about %.0f N, %.0f MPa on the ASA under a DIN 125 washer, against %.0f" % (
        fHi + P["PeelN"], P["BoltTorque"], F0, bearing, P["AsaBearing"]))
    out.append("    assumed); set the angle on the bench with the arm closed on a fitted syringe, then tighten; it is not")
    out.append("    keyed, so set it again after the yoke comes off; re-tighten after the first week%s" % Flag(ok))
    low = 0.75 * have                                  # the preload follows the torque
    out.append("    factor against turning: %.1f with the servo at stall (at least 2.0), %.1f for the seal and the peel; with 25 %%" % (
        have / need, have / ((fHi + P["PeelN"]) * lever)))
    out.append("    less torque than that (a loose wrench) %.1f and %.1f, so do not skip the re-tightening. Above about %.1f N m" % (
        low / need, low / ((fHi + P["PeelN"]) * lever), P["BoltTorque"] * P["AsaBearing"] / bearing))
    out.append("    the washers would press on the ASA with more than its assumed limit")
    out.append("  along the shelf: the corner brackets' T-nuts slide in the rail's bottom slot")
    g0 = P["GapWashers"]
    gapOk = abs((P["PostY"][0] - P["PlateY"][1]) - g0 * P["WasherT"]) < 1e-6
    reaches = {g: BoltReach(g) for g in (g0 - 1, g0, g0 + 1)}
    ok = gapOk and all(r - P["TNutThread0"] >= 2.0 and r <= P["SlotFloor"] - 0.5 for r in reaches.values())
    out.append("  across (y): %d M5 washers (%.1f thick, DIN 125) between the plate and the post on each bolt nominally; %d or %d" % (
        g0, P["WasherT"], g0 - 1, g0 + 1))
    out.append("    move the yoke +-%.1f; set it with the arm closed on a fitted syringe, face centred on the tip" % P["WasherT"])
    out.append("  bolts: M5 x %.0f, three washers on each in all (four with %d in the gap), at least one under the head:" % (
        P["BoltL"], g0 + 1))
    gs = sorted(reaches)
    out.append("    its tip reaches %s into the post with %s in the gap, so at least %.1f of" % (
        ", ".join("%.1f" % reaches[g] for g in gs), ", ".join("%d" % g for g in gs), min(reaches.values()) - P["TNutThread0"]))
    out.append("    thread in the T-nut and %.1f clear of the slot's floor (T-nut and slot simplified)%s" % (
        P["SlotFloor"] - max(reaches.values()), Flag(ok)))
    out.append("")
    out.append("Walls round the holes (in a section through each, to the nearest other edge; at least %.1f, three" % MinWall)
    out.append("perimeters of a 0.4 nozzle)")
    sy = 0.5 * (P["ArmT"] / 2 + 0.15 + P["LugHalfY"])
    zc = Pz - P["ShaftFromEnd"] + P["ServoL"] / 2
    yc = P["CheekY"][1] - 1.5     # beside the grub screw's hole, which meets the dowel's hole by design
    zm = MouthZ - 0.3
    rows = [
        ("arm: cup screws", arm, (0, 1, 0), 0.0, [(V(x, 0, z), ScrewR) for x, z in LugScrews]),
        ("arm: crank pin", arm, (0, 1, 0), 0.0, [(V(CrankPt0[0], 0, CrankPt0[1]), P["PinPressD"] / 2)]),
        ("arm: pivot dowel", arm, (0, 1, 0), 0.0, [(V(Px, 0, Pz), P["DowelBore"] / 2)]),
        ("cup lug: screws", cup, (0, 1, 0), sy, [(V(x, sy, z), ScrewR) for x, z in LugScrews]),
        ("cup: stopper bore to the tang slot, at the mouth", cup, (0, 0, 1), zm,
         [(V(0, 0, zm), (StopDia(P["Proud"]) - P["Interf"]) / 2)]),
        ("yoke: servo ear pilots", yoke, (0, 1, 0), 19.0,
         [(V(Px, 19.0, zc + s * P["EarHoleSpacing"] / 2), 0.85) for s in (-1, 1)]),
        ("yoke: M5 bolt holes", yoke, (0, 1, 0), 19.0, [(V(sx, 19.0, z), 2.75) for z in P["YokeBoltZ"]]),
        ("yoke: anchor pin", yoke, (0, 1, 0), 19.0, [(V(AnchorPt[0], 19.0, AnchorPt[1]), P["PivotHoleD"] / 2)]),
        ("yoke: pivot dowel in the cheek", yoke, (0, 1, 0), yc, [(V(Px, yc, Pz), P["DowelSlip"] / 2)]),
    ]
    eye, body = parts["StrutEye"], parts["StrutBody"]
    for yy in (P["StrutY"] - 2.9, P["StrutY"], P["StrutY"] + 2.9):
        rows.append(("strut eye: pivot hole (y %.1f)" % yy, eye, (0, 1, 0), yy, [(V(0, yy, 0), P["PivotHoleD"] / 2)]))
        rows.append(("strut body: pivot hole (y %.1f)" % yy, body, (0, 1, 0), yy, [(V(0, yy, 0), P["PivotHoleD"] / 2)]))
    for xx in (-P["PinClr"] - 0.1, -P["PinClr"] - 1.0, -BodyCA + 1.0):
        rows.append(("strut body: rod bore (x %.1f)" % xx, body, (1, 0, 0), xx,
                     [(V(xx, P["StrutY"], 0), P["RodD"] / 2 + 0.1)]))
    for nm, shp, nrm, off, holes in rows:
        w = min(HoleWall(shp, nrm, off, c, r) for c, r in holes)
        ok = w >= MinWall - 1e-6
        out.append("  %-48s %.2f%s" % (nm, w, Flag(ok)))
    gapN = abs(LugScrews[1][1] - LugScrews[0][1])
    ok = gapN >= NutAcrossCorners + 0.05
    out.append("  cup screws %.2f apart: room for two M3 nuts (%.2f across corners) side by side%s" % (
        gapN, NutAcrossCorners, Flag(ok)))
    out.append("")
    out.append("Printing (each STEP in its print orientation): bed contact, and flat faces facing down off the bed")
    for nm in ("CapArm", "StopperCup", "CapYoke", "StrutEye", "StrutBody", "HornTube"):
        s = PrintPose(nm, parts[nm])
        ba, oh = BedArea(s), Overhang(s)
        down = [f.Area for f in s.Faces if f.Surface.__class__.__name__ == "Plane" and f.BoundBox.ZMin >= 1e-3
                and f.normalAt(*f.ParameterRange[0::2]).z < -0.99]
        ok = ba >= max([0.0] + down) and oh <= 600.0   # the part stands on its largest downward face
        out.append("  %-10s bed %5.0f mm2, overhang %4.0f mm2 (steeper than 45 deg)%s" % (nm, ba, oh, Flag(ok)))
    out.append("  CapArm: +y face down, hub up. StopperCup: mouth up. CapYoke: upside down on its bridge and plate top,")
    out.append("    with a brim. StrutEye and StrutBody: standing on their spring seats, with a brim (small beds). HornTube:")
    out.append("    standing on its horn end, with a brim. ASA.")
    out.append("")
    out.append("Parts and hardware (every pin is a dowel pin from the owner's 1.5 to 6 mm pin kit; no sleeves or bushings)")
    out.append("  stopper: size 00 solid silicone, the PUL FACTORY pack (any size 00; re-run with its sizes)")
    out.append("  servo: MG90S class micro servo with its single-arm horn, on a third servo output (NUM_SERVOS 3);")
    out.append("    it goes in from +y through the plate's window, ears on the plate's +y face, 2 x M2 self-tapping")
    out.append("  strut: spring %.1f x %.0f x %.0f (%d laps) from the Pianrui K-P-051-300 kit; a %.0f x %.0f pin as the rod," % (
        P["WireD"], P["SpringOD"], P["SpringLf"], P["SpringLaps"], P["RodD"], P["RodL"]))
    out.append("    glued in at the bottom of the printed StrutEye's bore (%.1f deep); the printed StrutBody guides it. Drill the" % P["RodPress"])
    out.append("    body's rod bore to %.1f, the eye's and the body's pivot holes and the yoke's anchor hole to %.1f after" % (
        P["RodD"] + 0.2, P["PivotHoleD"]))
    out.append("    printing (they print undersize)")
    # how far a glued pin may stand out of its bore, checked before the epoxy sets. Rod: MinPress less 0.1 for the
    # measuring (it takes less of the body's spare than MinSpare allows). Horn pin: at least what the slot check above
    # needs; nothing in this script limits the other side, so it gets the rod's 0.2
    rodOutMax = P["RodL"] - P["MinPress"] - 0.1
    hornOut = P["HornPinL"] - P["HornPinPress"]
    hornOutMin = P["HornGap"] + 0.5 * P["ArmT"] + 0.25
    out.append("  pin bores (have a %.1f and a %.1f mm drill bit and thin epoxy ready; the order list does not name them): after" % (
        P["PinD"], P["HornPinD"]))
    out.append("    printing, drill by hand until the pin slides in by hand; the printed hole must guide the bit.")
    out.append("    Crank pin: %.1f through the arm, any bit, from the +y face (the hub side is open at the edge)." % P["PinD"])
    out.append("    Rod in the eye %.1f, horn pin in the tube %.1f: these two are blind with a flat floor. Use a bit with its end" % (
        P["PinD"], P["HornPinD"]))
    out.append("    ground flat, or a 2-flute end mill, and stop at the printed floor. A normal drill's point leaves the pin")
    out.append("    standing out about 1 mm too far, or cuts away the thin floor behind the bore")
    out.append("  pivot: %.0f x 16 pin, a slip fit through the cheek into the arm's hub, held by an M3 x 6 grub screw" % P["DowelD"])
    out.append("    from below; the hub's end on the cheek and the strut hold the arm in y")
    out.append("  crank: %.0f x 16 pin glued in from the arm's +y face, flush with the hub's end (the hub on a flat" % P["PinD"])
    out.append("    block); the eye turns on it, its boss on the arm's face")
    out.append("  anchor: %.0f x 16 pin pushed in from the plate's +y face through the boss into the body, flush with the" % P["PinD"])
    out.append("    face, held by an M3 x 6 grub screw from the boss block's top. Tap both grub holes M3")
    out.append("  horn pin: a %.0f x %.0f pin glued in at the bottom of the printed HornTube's bore; the tube is held to the" % (
        P["HornPinD"], P["HornPinL"]))
    out.append("    horn by an M2 x %.0f through the horn's hole at r %.0f (open it to 2.2) into the tube's pilot" % (
        P["HornScrewL"], P["HornHoleR"]))
    out.append("  cup to arm: 2 x M3 x 18 and nuts")
    out.append("  bracket: 2020 aluminium extrusion cut square to %.0f nominally (see height); 2 x 2020 corner brackets with" % (
        P["RailBottomZ"] - P["PostBottomZ"]))
    out.append("    4 x M5 x 10 and drop-in T-nuts (two in the rail's bottom slot, one in each of the post's x slots); yoke")
    out.append("    to post: 2 x M5 x 12 at %.1f N m into spring-loaded drop-in T-nuts in the post's -y slot, with 6 x M5 washers (DIN 125," % (
        P["BoltTorque"]))
    out.append("    5.3 x 10 x 1.0): %d in the gap and %d under the head on each bolt (8 to set 3 in the gap)" % (
        P["GapWashers"], HeadWashers()))
    out.append("  seat washers (only if the measured spring needs more preload): small M4 washers, DIN 433, 4.3 x 8 x 0.5")
    phiI = (P["InsertPinRay"] - EarAng0 + 180.0) % 360.0 - 180.0
    s0 = (180 - P["Swing"]) / 2
    out.append("  assembly: on the bench, dry fit first: the rod and the horn pin must reach the floor of their bores by hand.")
    out.append("    Then glue the crank pin into the arm, the rod into the eye and the horn pin into the tube. Thin epoxy on")
    out.append("    the bore's wall only (for the crank pin only inside the arm's %.0f mm plate); push slowly with a twist, a" % P["ArmT"])
    out.append("    blind hole traps air and glue; wipe off what comes out. Tape on the flat block under the hub. Before it")
    out.append("    sets, measure how far the pins stand out: the rod %.1f (at most %.1f), the horn pin %.1f (%.1f to %.1f); slide the" % (
        RodOut, rodOutMax, hornOut, math.ceil(hornOutMin * 10 - 1e-6) / 10, hornOut + 0.2))
    out.append("    dry StrutBody over the rod to see that it runs freely, and take it off again. Hold the pins down until")
    out.append("    the epoxy sets. No epoxy on anything that turns or slides: the three pins outside their bores, the eye's")
    out.append("    pivot hole, the arm's dowel bore and slot, the hub's end (scrape it flat after curing).")
    out.append("    When it has cured, screw the tube to the horn. Find which way the servo turns: send")
    out.append("    M280 P2 S%.0f, then S%.0f, and watch the spline (seen from +y, the side the servo goes in from, the arm" % (s0, s0 + P["Swing"]))
    out.append("    opens clockwise). Send S%.0f if S grows toward open (S%.0f if not), fit the horn on the nearest spline" % (s0 + phiI, 180 - s0 - phiI))
    out.append("    tooth square to the servo's long side, pointing at the side that faces the syringe, and drive its")
    out.append("    centre screw; the half-tooth error is trimmed later with the closed and open S values.")
    out.append("    (0) post and corner brackets on the rail; yoke on the post (bolts reachable before the arm is in, or")
    out.append("    with it closed); (1) the eye (rod in) on the crank pin, boss to the arm; (2) arm in, hub on the cheek's")
    out.append("    dowel hole; (3) dowel in, grub screw; (4) the servo in from +y through the plate's notch, the horn")
    out.append("    pointing at the syringe, its cable kept on the +y side; turn the arm (about %.0f deg open) to meet the" % phiI)
    out.append("    pin with its slot, and hold the rod pointing at the anchor or hanging down, clear of the horn; ears")
    out.append("    screwed on the plate's +y face; (5) power the servo and send the open S value (no spring yet, so no")
    out.append("    load; do not back-drive the servo by hand): seat washers and spring over the rod, body over both,")
    out.append("    line its hole up with the boss, push the anchor pin in from the plate's +y face until flush, grub")
    out.append("    screw from the top; (6) stopper cup on the arm, stopper in. Measure the spring first (free length,")
    out.append("    coils, end type, rate) and pick the seat washers")
    out.append("")
    out.append("Not known (bench, before printing)")
    out.append("  the stopper sizes as delivered; the tip end below the rail; the barrel's place in the rail gap; what else is")
    out.append("  under the rail at x %.0f..%.0f (and whether the barrel clamp wraps under it there); the servo's sizes, its" % (
        P["PostX"][0] - 20, P["PostX"][1] + 20))
    out.append("  real travel, its horn's holes and how high the horn seats on the spline; the spring's rate;")
    out.append("  the bowl rim's radius and height and the chuck against the dispense pose;")
    out.append("  what the dispensed resin does to printed ASA: leave a drop of it overnight on a bent scrap and look for cracks")
    return out, bad


# ---------------------------------------------------------------- assembly

# Paul Tol's bright scheme, plus its pale grey for the reference parts
TolColor = dict(blue="#4477AA", cyan="#66CCEE", green="#228833", yellow="#CCBB44", red="#EE6677", purple="#AA3377",
                grey="#BBBBBB", pale="#DDDDDD")


def Rail2020X(x0, x1, y0, z0):
    """A 2020 profile along x (the shelf rail), simplified like Post(): four 6.2 x 6 slots and the centre bore."""
    y1, z1 = y0 + 20.0, z0 + 20.0
    r = Box(x0, x1, y0, y1, z0, z1)
    sy, sz = y0 + 10.0, z0 + 10.0
    for by0, by1, bz0, bz1 in ((sy - 3.1, sy + 3.1, z0 - 1, z0 + 6), (sy - 3.1, sy + 3.1, z1 - 6, z1 + 1),
                               (y0 - 1, y0 + 6, sz - 3.1, sz + 3.1), (y1 - 6, y1 + 1, sz - 3.1, sz + 3.1)):
        r = r.cut(Box(x0 - 1, x1 + 1, by0, by1, bz0, bz1))
    return r.cut(Part.makeCylinder(2.1, x1 - x0 + 2, V(x0 - 1, sy, sz), V(1, 0, 0)))


def Dowel():
    """4 x 16 dowel pin, from the cheek's outer face into the arm's hub."""
    y0 = P["CheekY"][0]
    return CylY((Px, Pz), P["DowelD"] / 2, y0, y0 + 16.0)


def GrubScrew():
    """M3 x 6 grub screw from below into the dowel hole (modelled at the tap drill size)."""
    yc = 0.5 * sum(P["CheekY"])
    return Part.makeCylinder(1.2, 6.0, V(Px, yc, Pz - P["DowelD"] / 2 - 6.0), V(0, 0, 1))


def CupScrews():
    """2 x M3 x 18 through the cup's lug and the arm's tang, button heads on +y, nuts on -y."""
    h = P["LugHalfY"]
    out = None
    for c in LugScrews:
        s = CylY(c, 1.5, h - 18.0, h).fuse(CylY(c, 2.85, h, h + 1.65)).fuse(CylY(c, 3.2, -h - 2.4, -h))
        out = s if out is None else out.fuse(s)
    return out


def HeadWashers(gap=None):
    """Washers under each bolt's head: three washers on a bolt in all (four with three in the gap), so the
    M5 x 12 always reaches 4 to 5 into the post."""
    gap = P["GapWashers"] if gap is None else gap
    return max(1, 3 - gap)


def BoltReach(gap=None):
    """How far the bolt's tip reaches past the post's face."""
    gap = P["GapWashers"] if gap is None else gap
    return P["BoltL"] - (HeadWashers(gap) + gap) * P["WasherT"] - (P["PlateY"][1] - P["PlateY"][0])


def YokeBolts():
    """2 x M5 x 12 socket head with their head washers, from the plate's -y face into the post's -y slot."""
    sx = 0.5 * sum(P["PostX"])
    yh = P["PlateY"][0] - HeadWashers() * P["WasherT"]      # under the head
    out = None
    for z in P["YokeBoltZ"]:
        s = CylY((sx, z), 2.5, yh, yh + P["BoltL"]).fuse(CylY((sx, z), 4.25, yh - 5.0, yh))
        out = s if out is None else out.fuse(s)
    return out


def YokeWashers():
    """The M5 washers on the bolts: under the heads, and in the gap between the plate and the post."""
    sx = 0.5 * sum(P["PostX"])
    t, ro, ri = P["WasherT"], P["WasherOD"] / 2, P["WasherID"] / 2
    out = None
    for z in P["YokeBoltZ"]:
        for y0 in ([P["PlateY"][0] - t * (k + 1) for k in range(HeadWashers())] +
                   [P["PlateY"][1] + t * k for k in range(P["GapWashers"])]):
            w = CylY((sx, z), ro, y0, y0 + t).cut(CylY((sx, z), ri, y0 - 1, y0 + t + 1))
            out = w if out is None else out.fuse(w)
    return out


def YokeTNuts():
    """2 x M5 drop-in T-nuts in the post's -y slot (simplified to a block with a clearance hole)."""
    sx = 0.5 * sum(P["PostX"])
    y0 = P["PostY"][0]
    out = None
    for z in P["YokeBoltZ"]:
        n = Box(sx - 3.0, sx + 3.0, y0 + 1.8, y0 + 5.8, z - 5.0, z + 5.0).cut(CylY((sx, z), 2.55, y0, y0 + 7.0))
        out = n if out is None else out.fuse(n)
    return out


def BowlRef():
    """The spin coater bowl at the dispense pose (photo estimates): wall and rim, plus the chuck's level."""
    rimZ = P["RimAboveChuck"] - P["DispenseAboveChuck"]
    chuckZ = -P["DispenseAboveChuck"]
    r = P["BowlRimR"]
    wall = Part.makeCylinder(r + 2.0, rimZ - chuckZ + 5.0, V(0, 0, chuckZ - 5.0)).cut(
        Part.makeCylinder(r, rimZ - chuckZ + 7.0, V(0, 0, chuckZ - 6.0)))
    return wall, Part.makeCylinder(r, 1.0, V(0, 0, chuckZ - 1.0))


def AssemblyParts(phi, parts, dispense):
    """Every solid of the cap in place at arm angle phi, as (group, name, shape, colour, transparency).
    dispense adds the bowl and the chuck's level at the dispense pose (only meaningful with the arm open)."""
    out = []

    def Add(group, name, shape, colour, transp=0):
        out.append((group, name, shape, TolColor[colour], transp))

    arm = "Arm (swings)"
    Add(arm, "CapArm", RotY(parts["CapArm"], phi), "blue")
    Add(arm, "StopperCup", RotY(parts["StopperCup"], phi), "cyan")
    Add(arm, "Stopper_size00", RotY(Stopper(), phi), "pale")
    Add(arm, "CupScrews_M3x18", RotY(CupScrews(), phi), "grey")
    Add(arm, "CrankPin_4x16", RotY(CrankPin(), phi), "grey")
    Add(arm, "StrutEye", StrutAt(phi, parts=("eye",)), "yellow")
    Add(arm, "GuideRod_4x30", StrutAt(phi, parts=("rod",)), "grey")
    Add(arm, "Spring_0p7x7x25", StrutAt(phi, parts=("spring",)), "red")
    yoke = "Yoke"
    Add(yoke, "CapYoke", parts["CapYoke"], "green")
    Add(yoke, "StrutBody", StrutAt(phi, parts=("body",)), "yellow")
    Add(yoke, "AnchorPin_4x16_and_grub", AnchorHardware(AnchorPt), "grey")
    Add(yoke, "Dowel_4x16", Dowel(), "grey")
    Add(yoke, "GrubScrew_M3x6", GrubScrew(), "grey")
    Add(yoke, "Servo_MG90S", Servo(), "purple")
    hp = HornParts(EarAng0 + phi)
    Add(yoke, "Horn_and_M2x5", hp["horn"], "grey")
    Add(yoke, "HornTube", hp["tube"], "yellow")
    Add(yoke, "HornPin_3x8", hp["pin"], "grey")
    br = "Bracket"
    Add(br, "Post_2020", Post(), "grey")
    Add(br, "CornerBrackets_2020", Brackets(), "grey")
    Add(br, "YokeBolts_M5x12", YokeBolts(), "grey")
    Add(br, "YokeWashers_M5", YokeWashers(), "red")
    Add(br, "TNuts_M5", YokeTNuts(), "grey")
    mach = "Machine (syringe measured, the rest photo estimates)"
    Add(mach, "Syringe_150mL", Syringe(), "pale", 60)
    rx0, rx1 = P["PostX"][0] - 110.0, P["PostX"][1] + 80.0
    Add(mach, "ShelfRail_2020", Rail2020X(rx0, rx1, P["RailY"][0], P["RailBottomZ"]), "grey", 50)
    if dispense:
        wall, chuck = BowlRef()
        Add(mach, "Bowl", wall, "pale", 70)
        Add(mach, "ChuckLevel", chuck, "pale", 80)
    return out


# Pairs that overlap by design (a press or a thread, or a reference model that stands in for a fitted pair),
# each with its expected volume in mm3 from the fit; more than 10 % over it is a clash and fails
def PressVol(d, L, interf=0.1):
    """Volume a pin of diameter d shares with a press hole interf smaller, over length L."""
    return math.pi * ((d / 2) ** 2 - ((d - interf) / 2) ** 2) * L


def CrankPressVol():
    """The crank pin's press: the arm plate all round, and the part of the annulus inside the hub (r < HubR)."""
    rr, c = P["PinD"] / 2, P["CrankR"]
    cosT = (P["HubR"] ** 2 - c * c - rr * rr) / (2 * c * rr)
    frac = math.acos(max(-1.0, min(1.0, cosT))) / math.pi
    frac = 1.0 - frac   # share of the circle nearer the pivot than HubR
    return PressVol(P["PinD"], P["ArmT"]) + PressVol(P["PinD"], -P["ArmT"] / 2 - P["CrankPinY"][0]) * frac


OverlapOK = {
    frozenset(("Stopper_size00", "StopperCup")): (45.4, "the stopper is a press fit in the cup's taper"),
    frozenset(("GuideRod_4x30", "StrutEye")): (PressVol(P["RodD"], P["RodPress"]), "the rod's bore is drawn 0.1 under the pin, so this goes away once it is drilled"),
    frozenset(("CrankPin_4x16", "CapArm")): (CrankPressVol(), "the crank pin's bore is drawn 0.1 under the pin, so this goes away once it is drilled"),
    frozenset(("HornPin_3x8", "HornTube")): (PressVol(P["HornPinD"], P["HornPinPress"], 0.1), "the pin's bore is drawn 0.1 under the pin, so this goes away once it is drilled"),
    frozenset(("Horn_and_M2x5", "HornTube")): (
        math.pi * (1.0 ** 2 - (P["HornPilotD"] / 2) ** 2) * (P["HornScrewL"] - (P["HornY"][1] - P["HornY"][0])),
        "the M2 screw cuts its thread in the tube's pilot"),
    frozenset(("Horn_and_M2x5", "Servo_MG90S")): (53.9, "the horn's hub sits on the servo's spline"),
}


def Interferences(items):
    """Volume shared by every pair of solids in the assembly, with the pairs allowed above."""
    hits = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if not a[2].BoundBox.intersect(b[2].BoundBox):
                continue
            v = a[2].common(b[2]).Volume
            if v > 0.05:
                hits.append((a[1], b[1], v))
    return hits


def AssemblyChecks(asms):
    out, bad = ["", "Assembly: the printed parts, stopper, servo, horn, strut, pivot and fasteners, bracket and machine",
                 "  references in place. Not modelled: the corner brackets' M5 screws and T-nuts, the servo's M2 screws"], 0
    for label, items in asms:
        bad0 = bad
        for a, b, v in Interferences(items):
            ok = OverlapOK.get(frozenset((a, b)))
            if ok and v <= 1.1 * ok[0]:
                out.append("  %s: %s / %s share %.1f mm3 by design (%s)" % (label, a, b, v, ok[1]))
            else:
                bad += 1
                out.append("  %s: %s / %s share %.1f mm3  <-- FAIL" % (label, a, b, v))
        out.append("  %s: %d solids, no other two share volume" % (label, len(items)) if bad == bad0 else
                   "  %s: %d solids" % (label, len(items)))
    return out, bad


def BuildAssembly(doc, title, items, visible=True, suffix=""):
    """An App::Part tree of the items; labels get the suffix, since a document's labels are unique."""
    import FreeCAD as App
    root = doc.addObject("App::Part", title.replace(" ", "_"))
    root.Label = title
    groups, objs = {}, []
    for g, name, shp, colour, transp in items:
        if g not in groups:
            grp = doc.addObject("App::Part", (title + "_" + g).replace(" ", "_").replace("(", "").replace(")", ""))
            grp.Label = g + suffix
            root.addObject(grp)
            groups[g] = grp
        o = doc.addObject("Part::Feature", name)
        o.Label = name + suffix
        o.Shape = shp
        groups[g].addObject(o)
        objs.append(o)
        if App.GuiUp:
            o.ViewObject.ShapeColor = tuple(int(colour[k:k + 2], 16) / 255.0 for k in (1, 3, 5))
            o.ViewObject.Transparency = transp
    if App.GuiUp and not visible:
        root.ViewObject.Visibility = False
    return root, objs


def ExportAssembly(root, objs, path):
    import FreeCAD as App
    if App.GuiUp:
        import ImportGui
        ImportGui.export([root], path)         # the group tree, with the colours
    else:
        import Import
        Import.export(objs, path)              # without the GUI the tree is written twice over: go flat


# ---------------------------------------------------------------- drawing and output

def Draw(parts, checks, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    tol = {"arm": "#4477AA", "cup": "#66CCEE", "stop": "#CCBB44", "yoke": "#BBBBBB", "syr": "#DDDDDD", "spring": "#228833",
           "note": "#EE6677", "servo": "#AA3377"}
    fig = plt.figure(figsize=(21, 16))
    gs = fig.add_gridspec(2, 3)
    ax1, ax2, ax3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[0, 2])
    ax4, ax5 = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1:])

    def Sect(ax, shp, normal, off, a, b, color, alpha=0.6, lw=0.6):
        for f in shp.slice(V(*normal), off):
            pts = f.discretize(Distance=0.3)
            xs, ys = [getattr(q, a) for q in pts], [getattr(q, b) for q in pts]
            ax.fill(xs, ys, color=color, alpha=alpha, lw=0)
            ax.plot(xs, ys, color="#222222", lw=lw)

    arm, cup, yoke = parts["CapArm"], parts["StopperCup"], parts["CapYoke"]
    post = Post().fuse(Brackets())
    syr = Syringe()
    for ax, phi, title in ((ax1, 0.0, "Closed (phi 0): section y 0"), (ax2, P["Swing"], "Open (phi %.0f): section y 0" % P["Swing"])):
        Sect(ax, syr, (0, 1, 0), 0.0, "x", "z", tol["syr"], 1.0)
        Sect(ax, post, (0, 1, 0), 0.5 * sum(P["PostY"]), "x", "z", tol["yoke"], 0.25, 0.4)
        Sect(ax, yoke, (0, 1, 0), -10.0, "x", "z", tol["yoke"], 0.35, 0.4)
        Sect(ax, RotY(arm, phi), (0, 1, 0), 0.0, "x", "z", tol["arm"])
        Sect(ax, RotY(cup, phi), (0, 1, 0), 0.0, "x", "z", tol["cup"])
        Sect(ax, RotY(Stopper(), phi), (0, 1, 0), 0.0, "x", "z", tol["stop"])
        Sect(ax, StrutAt(phi), (0, 1, 0), P["StrutY"], "x", "z", tol["spring"], 0.45)
        fp = [Rot2((0.0, 0.0), P["Swing"] * k / 60) for k in range(61)]
        ax.plot([p[0] for p in fp], [p[1] for p in fp], ls="--", color=tol["note"], lw=0.8)
        ax.plot([Px], [Pz], "o", color="k", ms=4)
        ax.axvline(P["BowlRimR"] - P["BowlRimUnc"], color=tol["note"], ls=":", lw=0.8)
        ax.set_title(title + " (cheek at y -10 shaded)", fontsize=10)
        ax.set_xlim(-45, 100)
        ax.set_ylim(-50, 160)
    ax1.annotate("stopper face on the tip end", xy=(0, 0), xytext=(-43, 25), fontsize=8, arrowprops=dict(arrowstyle="->"))
    ax1.annotate("coilover strut (section y %.1f)" % P["StrutY"], xy=AnchorPt, xytext=(48, -25), fontsize=8, arrowprops=dict(arrowstyle="->"))
    ax2.annotate("face path", xy=Rot2((0, 0), 80), xytext=(55, -40), fontsize=8, arrowprops=dict(arrowstyle="->", color=tol["note"]))
    ax2.text(P["BowlRimR"] - P["BowlRimUnc"] - 1, 78, "smallest photo\nrim radius", fontsize=7, ha="right", color=tol["note"])
    phis = [P["Swing"] * k / 170 for k in range(171)]
    ax3.plot(phis, [SpringState(f)[2] for f in phis], color=tol["spring"], label="spring moment, N mm (+ opens)")
    ax3.plot(phis, [SpringState(f)[1] * 10 for f in phis], color=tol["arm"], ls="--", label="spring force x 10, N")
    ax3.axhline(0, color="k", lw=0.6)
    ax3.axhline(-P["StallNm"] * 1000, color=tol["note"], ls=":", label="servo stall (MG90S class)")
    ax3.axhline(P["StallNm"] * 1000, color=tol["note"], ls=":")
    ax3.set_xlabel("arm angle from closed, deg")
    ax3.legend(fontsize=8)
    ax3.grid(alpha=0.3)
    ax3.set_title("Strut over the swing", fontsize=10)
    for shp, col in ((yoke, tol["yoke"]), (arm, tol["arm"]), (Servo(), tol["servo"]), (HornStack(EarAng0), tol["note"]),
                     (CrankPin(), tol["note"]), (syr, tol["syr"])):
        Sect(ax4, shp, (0, 0, 1), Pz + 0.3, "x", "y", col, 0.5)
    Sect(ax4, StrutAt(0.0), (0, 0, 1), Pz + 0.3, "x", "y", tol["spring"], 0.5)
    for shp, col in ((yoke, tol["yoke"]), (post, tol["yoke"])):
        Sect(ax4, shp, (0, 0, 1), 0.5 * sum(P["YokeBoltZ"]), "x", "y", col, 0.25, 0.3)
    ax4.set_title("Plan at the pivot (z %.0f), with the post and the plate at the bolts (z %.0f) faint" % (
        Pz, 0.5 * sum(P["YokeBoltZ"])), fontsize=10)
    ax4.set_xlim(-30, 75)
    ax4.set_ylim(-20, 48)
    for a in (ax1, ax2, ax4):
        a.set_aspect("equal")
        a.grid(alpha=0.25)
    ax5.axis("off")
    ax5.text(0, 1, "\n".join(checks), va="top", family="monospace", fontsize=6.0, transform=ax5.transAxes)
    fig.suptitle("Tip cap (issue 243): servo-driven bistable arm with a size 00 silicone stopper (big end on the tip). "
                 "Cap frame: tip end at 0, mm. Photo-estimated machine.", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=90)
    plt.close(fig)


def PrintPose(name, shp):
    s = shp.copy()
    if name == "CapArm":
        s.rotate(V(0, 0, 0), V(1, 0, 0), -90)          # +y face (y 3) down, the hub up
    elif name == "CapYoke":
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)          # upside down, the bridge top on the bed
    elif name == "StrutEye":
        s.rotate(V(0, 0, 0), V(0, 1, 0), 90)           # spring seat down, the pivot end up
    elif name == "HornTube":
        s.rotate(V(0, 0, 0), V(1, 0, 0), -90)          # standing on its horn end, the pin's bore up
    elif name == "StrutBody":
        s.rotate(V(0, 0, 0), V(0, 1, 0), -90)          # spring seat down, the pivot end up
    b = s.optimalBoundingBox()
    s.translate(V(-b.XMin, -b.YMin, -b.ZMin))
    return s


# ---------------------------------------------------------------- bill of materials

# The order list (issue 378). Every size and count comes from P and the check report's hardware section above, so the
# list cannot drift from the model. Columns: what the section is, the part, how many to have on the bench (spares
# included), its size, where it comes from, a part number where one is known, its status and what to do about it now.
#   status: ON HAND (the owner has it: the 1.5 to 6 mm dowel pin kit, the Pianrui K-P-051-300 spring kit, 2020 stock),
#           CHOSEN (the part is chosen; order it), ASSUMED (a choice or a stock item nobody has confirmed),
#           OPEN (not decided; the note says what decides it)
#   order:  NOW, STOCK FIRST (take it from the lab's or the control box build's stock, order only what is missing),
#           ON HAND, PRINT, LATER
BomColumns = ("section", "part", "qty", "size", "vendor", "part number", "status", "order", "notes")
BomSpares = dict(StopperPacks=1, Servos=1)   # one spare stopper pack and one spare servo: the stopper is a wear part,
                                             # and a micro servo with stripped gears stops every run


def BomRows():
    postL = P["RailBottomZ"] - P["PostBottomZ"]
    gaps = (1, 2, 3)                                   # the washer stacks the check report allows (1 to 3 in the gap)
    washers = 2 * max(g + HeadWashers(g) for g in gaps)
    nomWashers = 2 * (P["GapWashers"] + HeadWashers())
    seatMax = 3                                        # the check report's seat washer table runs 0 to 3 washers
    rows = [
        ("HARDWARE", "Stopper pack, size 00 solid silicone", 1 + BomSpares["StopperPacks"],
         "%.0f / %.0f x %.0f mm (big end / small end x length)" % (P["StopBigD"], P["StopSmallD"], P["StopL"]),
         "Amazon", "B074RHKP62", "CHOSEN", "NOW",
         "qty counts packs: one to use and %d spare; PUL FACTORY size 00 listing; Amazon refuses agents, so search 'size 00 solid "
         "silicone stopper'. Pack count not read. Measure the delivered sizes and re-run tools/build_tip_cap.py with them"
         % BomSpares["StopperPacks"]),
        ("HARDWARE", "Micro servo, MG90S class, metal gear, with its single-arm horn", 1 + BomSpares["Servos"],
         "%.1f x %.1f x %.1f mm body (catalogue, not measured)" % (P["ServoL"], P["ServoW"], P["ServoH"]),
         "Amazon", "-", "CHOSEN", "NOW",
         "one to use and %d spare; search 'MG90S metal gear micro servo'. Its two M2 ear screws and horn screw come "
         "with it. Runs on servo output P2 (pin 44, reserved): needs NUM_SERVOS 3 and a third SERVO_DELAY entry in the "
         "firmware, not done yet. Measure the body, the horn's holes and its seat height before printing"
         % BomSpares["Servos"]),
        ("HARDWARE", "2020 aluminium extrusion, the drop post", 1, "cut square to %.0f mm" % postL,
         "stock", "-", "ON HAND", "ON HAND",
         "from the 2020 stock (the control box build has spare sticks); its -y slot takes the yoke's T-nuts, its x "
         "slots the corner brackets'"),
        ("HARDWARE", "Corner bracket for 2020", 2, "cast, 20 series", "stock", "-", "ASSUMED", "STOCK FIRST",
         "assumed from the control box frame's bracket kit (docs/wiring/bom_frame.csv lists 36 spare); one on each x "
         "face of the post"),
        ("HARDWARE", "Socket head cap screw M5 x 10", 4, "M5 x 0.8 x 10", "stock", "-", "ASSUMED", "STOCK FIRST",
         "the corner brackets to the rail and the post; the bracket kit's screws if they are 10 long, else the M5 "
         "assortment"),
        ("HARDWARE", "T-nut M5, roll-in spring type", 4, "M5, 2020 slot", "stock", "-", "ASSUMED",
         "STOCK FIRST",
         "two in the shelf rail's bottom slot, one in each of the post's x slots; it drops into a standing rail. Check the shelf rail's slot width "
         "(5 or 6 mm) against the nut before fitting"),
        ("HARDWARE", "Socket head cap screw M5 x %.0f" % P["BoltL"], 2, "M5 x 0.8 x %.0f" % P["BoltL"], "stock", "-",
         "ASSUMED", "STOCK FIRST", "the yoke to the post, at %.1f N m" % P["BoltTorque"]),
        ("HARDWARE", "T-nut M5, roll-in spring type", 2, "M5, 2020 slot", "stock", "-", "ASSUMED", "STOCK FIRST",
         "in the post's -y slot under the yoke's plate; the roll-in spring T-nuts of the control box build serve"),
        ("HARDWARE", "Flat washer M5, DIN 125 (form A)", washers,
         "%.1f x %.0f x %.1f mm" % (P["WasherID"], P["WasherOD"], P["WasherT"]), "stock", "-", "ASSUMED",
         "STOCK FIRST",
         "%d nominally (%d in the gap and %d under the head on each bolt); %d to set 3 in the gap"
         % (nomWashers, P["GapWashers"], HeadWashers(), washers)),
        ("HARDWARE", "Set screw M3 x 6, cup point", 2, "M3 x 0.5 x 6", "McMaster", "-", "CHOSEN", "STOCK FIRST",
         "the pivot dowel (from below) and the anchor pin (from the boss block's top); tap both holes M3"),
        ("HARDWARE", "Button head screw M3 x 18, ISO 7380", 2, "M3 x 0.5 x 18, head 5.7 x 1.65", "McMaster", "-", "CHOSEN",
         "STOCK FIRST",
         "the stopper cup to the arm, heads on +y; the model's clearances use the button head (CupScrews): a socket "
         "head stands 1.35 taller"),
        ("HARDWARE", "Hex nut M3", 2, "M3 x 0.5", "McMaster", "-", "CHOSEN", "STOCK FIRST", "on the two M3 x 18"),
        ("HARDWARE", "Thread-forming screw for plastic M2 x %.0f" % P["HornScrewL"], 1, "M2 x %.0f" % P["HornScrewL"],
         "McMaster", "-", "CHOSEN", "STOCK FIRST",
         "the horn tube to the horn, through the horn's hole at r %.0f opened to 2.2; a servo's spare horn screw of this "
         "length also serves" % P["HornHoleR"]),
        ("HARDWARE", "Flat washer M4, DIN 433 (small OD)", seatMax,
         "%.1f x %.0f x %.1f mm" % (4.3, P["SeatWasherOD"], P["SeatWasherT"]), "McMaster", "-", "CHOSEN",
         "STOCK FIRST",
         "spring seat washers, only if the measured spring needs more preload (the check report's table allows up to "
         "%d); a DIN 125 M4 (9 OD) does not fit the %.1f seat" % (seatMax, P["SeatD"])),
        ("HARDWARE", "Dowel pin %.0f x 16" % P["DowelD"], 1, "%.0f x 16 mm" % P["DowelD"], "stock", "-", "ON HAND",
         "ON HAND", "from the owner's 1.5 to 6 mm pin kit: the pivot, a slip fit"),
        ("HARDWARE", "Dowel pin %.0f x 16" % P["PinD"], 2, "%.0f x 16 mm" % P["PinD"], "stock", "-", "ON HAND",
         "ON HAND", "from the owner's pin kit: the crank and the anchor, pressed"),
        ("HARDWARE", "Dowel pin %.0f x %.0f" % (P["RodD"], P["RodL"]), 1, "%.0f x %.0f mm" % (P["RodD"], P["RodL"]),
         "stock", "-", "ON HAND", "ON HAND", "the strut's guide rod, pressed into the eye, used as delivered"),
        ("HARDWARE", "Dowel pin %.0f x %.0f" % (P["HornPinD"], P["HornPinL"]), 1,
         "%.0f x %.0f mm" % (P["HornPinD"], P["HornPinL"]), "stock", "-", "ON HAND", "ON HAND",
         "the horn pin, pressed into the horn tube"),
        ("HARDWARE", "Compression spring", 1,
         "wire %.1f, OD %.0f, free length %.0f mm, %d laps" % (P["WireD"], P["SpringOD"], P["SpringLf"], P["SpringLaps"]),
         "stock", "Pianrui K-P-051-300", "ON HAND", "ON HAND",
         "from the owner's spring kit; measure its free length, coils, end type and rate before fitting"),
        ("TOOL", "Drill bits %.1f and %.1f mm" % (P["PivotHoleD"], P["RodD"] + 0.2), 1, "-", "shop", "-", "ASSUMED",
         "STOCK FIRST",
         "the strut body's rod bore to %.1f; the eye's, the body's and the yoke's pivot and anchor holes to %.1f (they "
         "print undersize)" % (P["RodD"] + 0.2, P["PivotHoleD"])),
        ("TOOL", "Tap M3 x 0.5", 1, "-", "shop", "-", "ASSUMED", "STOCK FIRST", "the two grub screw holes"),
    ]
    for key in ("CapArm", "CapYoke", "HornTube", "StopperCup", "StrutBody", "StrutEye"):
        rows.append(("PRINT", key, 1, "ASA, 0.4 mm nozzle", "print", PrintNames[key] + ".step", "CHOSEN", "PRINT",
                     "print pose as written; Bambu P1S"))
    rows += [
        ("OPEN", "Servo cable, pin 44 and the servo supply to the tip cap", 1, "3-wire servo lead", "-", "-", "OPEN",
         "LATER",
         "the route and length from the control box to the syringe tower are not designed (pin 44 is a reservation in "
         "docs/wiring/interface.md); the control box lead owns it"),
    ]
    return [dict(zip(BomColumns, r)) for r in rows]


def WriteBom(path):
    import csv
    rows = BomRows()
    with open(path, "w", encoding="ascii", newline="") as f:
        w = csv.DictWriter(f, fieldnames=BomColumns, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def Main():
    parts = {"CapArm": Arm(), "StopperCup": Cup(), "CapYoke": Yoke(), "StrutEye": StrutEye(), "StrutBody": StrutBody(),
             "HornTube": HornTube()}
    for k, s in parts.items():
        assert s.isValid() and len(s.Solids) == 1, "%s is not one valid solid (%d)" % (k, len(s.Solids))
    checks, bad = Checks(parts)
    closed = AssemblyParts(0.0, parts, dispense=False)
    opened = AssemblyParts(P["Swing"], parts, dispense=True)
    more, bad2 = AssemblyChecks((("closed", closed), ("open at the dispense pose", opened)))
    checks += more
    bad += bad2
    print("\n".join(checks))
    os.makedirs(OutDir, exist_ok=True)
    open(os.path.join(OutDir, Stem + "_checks.txt"), "w", encoding="ascii", newline="\n").write(
        "\n".join(checks) + "\n\n%d check(s) failed\n" % bad)
    Draw(parts, checks, os.path.join(OutDir, Stem + "_sketch.png"))
    print("  wrote %s (%d lines)" % (Stem + "_bom.csv", WriteBom(os.path.join(OutDir, Stem + "_bom.csv"))))
    for name, shp in parts.items():
        PrintPose(name, shp).exportStep(os.path.join(OutDir, PrintNames[name] + ".step"))
    doc = FreeCAD.newDocument("TipCap")
    rc, oc = BuildAssembly(doc, "Tip cap closed", closed)
    ro, oo = BuildAssembly(doc, "Tip cap open at the dispense pose", opened, visible=False, suffix="_open")
    doc.recompute()
    doc.saveAs(os.path.join(OutDir, Stem + ".FCStd"))
    ExportAssembly(rc, oc, os.path.join(OutDir, Stem + "_assembly.step"))
    ExportAssembly(ro, oo, os.path.join(OutDir, Stem + "_assembly_open.step"))
    if not FreeCAD.GuiUp:
        FreeCAD.closeDocument(doc.Name)
    print("\n%d check(s) failed; wrote %s" % (bad, OutDir))


Main()
