# The storage towers interface (issue 275): every number the storage generators share, in one place.
#
# Numbers only: this module imports nothing from FreeCAD, so any script, test or notebook can read it.
# tools/build_stowage_interface.py builds the envelope STEP and the check report from it, and checks the
# mask and cartridge numbers below against tools/build_filter_cartridge.py.
#
# Layout adopted by the owner on 2026-11-28 (docs/adr/0024): S3, library columns A and B coupled on a new
# U axis, cartridge tower C (fresh) and D (spent) coupled on the I axis, prep towers T1 and T2 on the
# control box lid, both towers driven by the K1 belt and 50:1 dry worm stage merged in #272.
#
# Frame (as tools/build_mask_stowage.py): x = mm from the strip's left edge (machine +X to the right),
# y = mm from the inner front wall toward the back, z = mm above the table. A head height is its ring
# face: the plane of the head's coupling ring, equal to the top plate face of a coupled cartridge.
#
# Every value names its source. The tags mean:
#   ASSUMED      a layout choice or an estimate nobody has measured
#   UNMEASURED   a physical quantity that must be measured on the machine
#   UNCONFIRMED  supplied by another lead and not yet confirmed by it
#   PROVISIONAL  set by a study that is still running (the pitches wait on #247)
#   PLACEHOLDER  a volume reserved for a study that has not reported (the camera, #240)
#   INTERFACE    chosen here; the reason is in the comment
#
# Change rule: an interface value changes only through the storage lead (session "lead mask library and
# cartridge"), by a PR that edits this file and reruns tools/build_stowage_interface.py. Part generators
# read these values; they never redefine them.

import math

IN = 25.4
Version = "v20261211-T"     # T: for #530 (the mirrored mask frame, lobe ears at 60, 180 and 300 deg), LegSectors
                            # in this frame, no other value; S: for #497, on R: every tower flat head DIN 7991 (ScrewSizes HeadD,
                            # HeadK), the soles' joints from above (SoleHoles M3tap, M4tap, M5tap); R: for #502 (L-J, the library beams' junction tray on strap J5, plugged pigtails), on Q; Q: for #500 (the foot's ears' two sole taps, SoleHoles), on P; P: for #501 (the stock
                            # strap spacers), on O; O: for #498 (the bars' end brackets EndBracket), on
                            # N; N: for #494, on M (see the end of this note); M: for #482, on L; L: for #475 (design A2, owner 2026-12-08): the C and D magazines, CB1's receiver on
                            # a spine bracket (Rx 296 deg r 69, its height unchanged), C's riser tie L7 on the
                            # magazine seat, the seat's keep-in, the fill rule; B: interface revision for #282
                            # (storage lead, 2026-11-28); C: for #300, belt elevator
                            # v4 (layout D1, owner 2026-11-28): counts 44 and 42, the 30T drives, new pad lows and
                            # travels, the library carriage sweep below z 97, and the routes moved out of it; D: for
                            # #387, the beams placed (BeamPlaces) and their keep-ins, and the beams on 5 V; E: for
                            # #396, the tower drives at 1/4 step (#393) and the home frame rule (HomeU, HomeI); F:
                            # for #421, the control box on 12.954 feet (#350): the lid and the tower seats rise
                            # 12.954, the lift-out lift is 25 and SlideBand is derived (unchanged); G: for #442, the
                            # towers mounted to the gantry's lower members, not the bench (two 2020 bars, two sole
                            # plates, straps), the cable ties onto the bars and soles, StowPoint 17 west; H: for
                            # #460 (storage lead, 2026-12-08), the straps .135 in CRS (StrapT 3.429): SendCutSend
                            # stocks no 1/8 in mild steel; I: for #458 (storage lead, 2026-12-08), the StorageTie's
                            # end joints (TieJointKeep N and P) and the cartridge spine's PE lug at z 256..268; J:
                            # for #473 (storage lead, 2026-12-08), the 608 carriers' seats (15-31) on the inspection
                            # after a Z crash (OperatingRules); K: for #480 (storage lead, 2026-12-09), each library
                            # beam arm's tab carries two M3 at least 10 apart (BeamMounts tab field 8), the tabs grown (#480);
                            # M: for #482, every short strap 18 wide (StrapW, J1 and J2) and the library cages
                            # designed (rule 23's cage mounts, OperatingRules), on L (#475); N: for #494 (owner,
                            # 2026-12-09), the library's host fill limit LibFillMax 42 (nA + nB <= 42), so rules 17
                            # and 19 lose their hand procedures for 43 or 44 masks; LibMax, every travel and every
                            # firmware constant stay
                            # P: for #502 (storage and control box leads, 2026-12-09), the library beams' keyed
                            # pigtails and their junction L-J (BeamPigtail, BeamCables, JunctionBoards, LibJunction, the
                            # BeamJunction keep-in and four SensorCableRoute boxes), BeamLib from L-J and PigtailLib, the
                            # switched emitter bus (EmitterFeed, #504), and operating rule 25 until #504 is flashed

# ------------------------------------------------------------------------------------------------ frame
Frame = dict(
    # owner, 2026-11-16: the control box and feeder area is about 24 in in X by 18 1/16 in front to back;
    # the 13.5 in box goes to the right and leaves 10.5 in (build_mask_stowage.py StripW, StripD)
    StripW=10.5 * IN,                    # 266.7: to the box's frame
    StripD=(18 + 1 / 16) * IN,           # 458.7875
    BoxW=13.5 * IN,                      # 342.9 (ADR-0018)
    BoxDepth=457.0,                      # tools/draw_wiring.py BoxD
    BoxH=279.4,                          # tools/draw_wiring.py BoxH: the 2020 frame
    PanelT=3.175,                        # tools/draw_wiring.py PanelT
    HeadM5H=5.0,                         # tools/draw_wiring.py HeadM5H: panel screw heads stand 5 proud
    # #350 (owner and control box lead, 2026-12-07): the control box stands on rubber feet 0.51 in tall (the
    # owner's 1 in feet; tools/draw_wiring.py FootH), the gantry and this strip stay on the bench, so z here is
    # from the bench and the box's bottom is at FootH
    FootH=0.51 * IN,                     # 12.954
    # ADR-0015 as revised by #350 (control box lead, 2026-12-07): the box comes out by lifting 25 and sliding
    # forward under the front middle member. Its underside is at z 335 (owner, scan answers 2026-12-05); the
    # lift-out needs it at 330.529 or higher (box top heads 300.529 + lift 25 + LiftMargin 5, control box lead,
    # #350), and the lifted box's top heads at 325.529 leave 9.47 under it. build_mask_stowage.py BoxLift,
    # MiddleMemberZ
    BoxLift=25.0,
    MiddleMemberZ=335.0,
    StoragePlanMargin=1.0,               # build_mask_stowage.py PlanMargin and build_belt_elevator.py's 1 mm to
                                         # the box's screw heads: the strip's usable right edge is BoxLeft - 1
)
# Box coordinates (tools/draw_wiring.py lines 2961-2962: x = depth from the front, y = width from the left; BoxD,
# BoxW of the 2020 frame, line 2968): box x = strip y - BoxY0 and box y = strip x - StripW, no axis flips (storage
# lead, 2026-11-28). BoxY0 (control box lead, #276, ADR-0015, GantryChecks()): the box's front and back panels bear
# on the front and back lower members, so the frame's front face (box x 0) sits PanelT behind the front lower
# member's inner face, which is taken as strip y 0: ASSUMED. Open owner measurement: between the members the box
# needs 457 + 2 x 3.175 = 463.35 mm, but the strip's measured 18 1/16 in is 458.79, 4.56 short. Either the strip's
# walls are not the lower members' inner faces, or a number is wrong; the owner is measuring the gap between the
# front and back lower members at the box, and the answer may shift every strip y. #276's ring table is authoritative
# for the box once it lands.
Frame["BoxY0"] = Frame["PanelT"]                                          # 3.175, ASSUMED (#276)
Frame["BoxTop"] = Frame["FootH"] + Frame["BoxH"] + Frame["PanelT"]        # 295.529: the top panel's surface
Frame["BoxTopHeads"] = Frame["BoxTop"] + Frame["HeadM5H"]                 # 300.529: over its screw heads
Frame["BoxLeft"] = Frame["StripW"] - Frame["PanelT"] - Frame["HeadM5H"]   # 258.525: the left panel's screw heads
# Every strip keep-in is clipped 1 mm inside the strip's edges (storage lead, 2026-11-28), as the library stack
# zones are (build_belt_elevator.py: x 1.0..257.5). What stands past the strip's left edge (x 0, machine X 350) and
# its front and back walls is not measured; the head overhangs the left edge, which the owner accepted (2026-11-19).
Frame["StripUseX"] = (Frame["StoragePlanMargin"], Frame["BoxLeft"] - Frame["StoragePlanMargin"])  # 1 .. 257.525
Frame["StripUseY"] = (Frame["StoragePlanMargin"], Frame["StripD"] - Frame["StoragePlanMargin"])   # 1 .. 457.7875
Frame["LidX"] = (Frame["StripW"], Frame["StripW"] + Frame["BoxW"])         # 266.7 .. 609.6
Frame["LidY"] = (Frame["BoxY0"], Frame["BoxY0"] + Frame["BoxDepth"])       # 3.175 .. 460.175
Frame["LiftClearZ"] = Frame["MiddleMemberZ"] - Frame["BoxLift"]           # 310.0: nothing on the lid above
                                                                          # this during a lift-out (ADR-0015)

# Transform to machine coordinates.
# X: machine X = MachineX0 + x. MachineX0 = 350 is the owner's belief (2026-11-19), NOT MEASURED.
# Y: the head axis at the rearmost Y is 6.5 in from the inner back wall (owner, 2026-11-16) and Y travels
#    200 mm (Configuration.h Y_MAX_POS); which end is Y0 is not known in this frame (Y homes to MIN), so
#    both mappings are listed. UNMEASURED.
# Z: Gripper-B's ring face is 396.7 above the table at Z0 and Z grows downward (owner, 2026-11-16), so
#    machine Z = RingFaceAtZ0 - ring face.
# The stowage-to-machine transform is this interface's (storage lead, 2026-11-28); #274 references this constant.
StripLeftMachineX = 350.0                # ASSUMED, UNMEASURED: machine X of the strip's left edge (x = 0)
Machine = dict(
    MachineX0=StripLeftMachineX,
    XMaxPos=770.0,                       # Configuration.h X_MAX_POS
    RearAxisFromBack=6.5 * IN,           # owner, 2026-11-16
    YTravel=200.0,                       # Configuration.h Y_MAX_POS (claude.md: 150 unless X >= 350)
    RingFaceAtZ0=396.7,                  # owner, 2026-11-16: Gripper-B, from the head interface (#278, merged)
    ZTravel=10 * IN,                     # owner, 2026-11-16: about 10 in, UNMEASURED
    ZMaxLegacy=186.0,                    # Configuration.h Z_MAX_POS, a Gripper-A value (#222)
)
Machine["HeadXMax"] = Machine["XMaxPos"] - Machine["MachineX0"]                    # 420: ASSUMED reach in x
Machine["ReachBack"] = Frame["StripD"] - Machine["RearAxisFromBack"]               # 293.6875
Machine["ReachFront"] = Machine["ReachBack"] - Machine["YTravel"]                  # 93.6875
Machine["FaceMin"] = Machine["RingFaceAtZ0"] - Machine["ZTravel"]                  # 142.7
Machine["FaceMinLegacy"] = Machine["RingFaceAtZ0"] - Machine["ZMaxLegacy"]         # 210.7


def MachineXYZ(x, y, face):
    """Machine (X, Y if Y0 is at the front, Y if Y0 is at the back, Z) of a head axis at (x, y) with its
    ring face at face. X and Y carry the UNMEASURED assumptions above."""
    return (Machine["MachineX0"] + x, y - Machine["ReachFront"], Machine["ReachBack"] - y,
            Machine["RingFaceAtZ0"] - face)


# ---------------------------------------------------------------------- mask and cartridge (lobe hold)
# Read from tools/build_filter_cartridge.py, lobe hold variant (LobeVariant: PrintedFlange, MaskHold lobe,
# LabelEar), by building it (Build(); levels dict and part bounds, 2026-11-28 at d1bb4aa).
# tools/build_stowage_interface.py rebuilds it and fails if any of these drifts by more than 0.001.
Item = dict(
    ComboPitch=5.462,                    # levels RingFace: mask bottom to the ring face, bare or armed
    CartPitch=4.762,                     # levels StackPitch: cartridge bottom to its plate face
    BarePitch=5.133573,                  # max ZMax of Mask, MaskBall1..3, EarMagnet1..3: one bare mask on another
    CartridgeBottom=0.7,                 # levels CartridgeBottom: collar bottom above the mask bottom
    MaskFrameR=56.0,                     # P FrameOD 112 / 2
    MaskEarR=66.5,                       # P LobeEarOuterR: the three ball-lobe ears (60, 180, 300 deg since #530)
    MaskMaxR=72.769,                     # Mask solid's farthest vertex: the label ear's filleted corner
    PlateR=54.5,                         # P PlateOD 109 / 2: the cartridge's widest part
    BallR=58.5, BallD=4.0,               # P BallR, BallD: the head's ball pairs, r 56.5..60.5
    BallProtrusion=1.5,                  # P BallProtrusion: the head's balls hang this far under the ring face
    # Label ear (issue 240): P LabelTag 12, LabelPocketClear 0.25, LabelPocketR0 59, LabelWall 1, FrameID 101.4,
    # LabelFillet 1, LabelAngle 270; LabelEarDims(): EarR0 = FrameID/2 + 1, EarR1 = R0 + side + wall,
    # width = side + 2 wall
    LabelEarR0=51.7,
    LabelEarR1=72.5,
    LabelEarW=14.5,
    LabelAngle=270.0,
)
# The coupling is three-fold symmetric, so a mask loaded 120 deg off seats as well, and its label ear can
# point at any of three angles until the tower camera reads it (build_mask_stowage.py LabelEarBoxes).
LabelSeatings = tuple((Item["LabelAngle"] + 120.0 * k) % 360.0 for k in range(3))     # 270, 30, 150

# Pitches wait on the thinner cartridge study (#247): PROVISIONAL
PitchesProvisional = True


def LabelEarCorners(x, y, angle, grow=0.0):
    """Plan corners, counterclockwise, of the label ear's rectangle (unfilleted, so it covers the filleted
    ear) of a mask centered at (x, y) with its ear at angle (deg), grown by grow on every side."""
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    w = Item["LabelEarW"] / 2 + grow
    r0, r1 = Item["LabelEarR0"] - grow, Item["LabelEarR1"] + grow
    return [(x + r * ca - s * w * sa, y + r * sa + s * w * ca) for r, s in ((r0, -1), (r1, -1), (r1, 1), (r0, 1))]


def MaskFootprint(x, y, grow=0.0):
    """A mask's plan footprint over its three seatings, grown by grow: ('circle', x, y, r) and
    ('poly', corners) pieces."""
    return ([("circle", x, y, Item["MaskEarR"] + grow)] +
            [("poly", LabelEarCorners(x, y, a, grow)) for a in LabelSeatings])


# ----------------------------------------------------------------------------------- column axes in plan
# build_mask_stowage.py Layout() (L1 = back row, L2 = front row), as the merged check reports list them;
# build_belt_elevator.py puts library column A at L2 and B at L1. The y rows sit SlideY inside the head's
# reach band, so a library or tower pick can slide 10 mm either way.
SlideY = 10.0                            # latch release slide in y, both directions (latch test, issue 226)
_Back = Machine["ReachBack"] - SlideY    # 283.6875
_Front = Machine["ReachFront"] + SlideY  # 103.6875
Axes = dict(
    A=(67.5, _Front),                    # library column A (build_mask_stowage.py PileX, L2)
    B=(67.5, _Back),                     # library column B (L1)
    C=(196.0, _Back - 70.0),             # fresh cartridges (ColX, ColYFromBackRow -70): (196.0, 213.6875)
    D=(196.0, Machine["ReachFront"]),    # spent cartridges (SpentX, front edge of the reach band, no slide)
    T1=(345.0, _Back),                   # prep tower 1, on the box lid (TowerX)
    T2=(345.0, _Front),                  # prep tower 2
)
SlideAt = dict(A=True, B=True, C=False, D=False, T1=True, T2=True)

# ------------------------------------------------------------------------------- faces, travels, counts
# Revision C (#300, layout D1, owner 2026-11-28; the 2026-11-28 v4 capacity study): the library takes 44 masks and the
# cartridge tower 42. Revision B had 32 and 40 (build_mask_stowage.py LibMax and ColCap stay at their #233 values; the
# check report lists them). 46 cartridges on two MGN7C per carriage were rejected: HIWIN G99TE24-2410 p. 88 gives the
# MGN7C C0 1.24 kN, and two of them 23.5 apart take about 890 N each under S2, a static factor of about 1.40 (rule
# 1.5). 44 without the cartridge base bar were rejected: the saddle and spine stand on that bar over the drive.
Counts = dict(
    LibMax=44,                           # masks in the library (revision B: 32)
    CartMax=42,                          # cartridges in C when full (revision B: 40; build_belt_elevator.py NCart)
    DeviceLayers=32,                     # largest device: D takes one spent cartridge per layer
)
Faces = dict(
    S0=344.0,                            # L-E study (build_belt_elevator.py S0): the library's placement surface,
                                         # the top of a column's stack when the whole library is seated in it
    LibCeiling=337.0,                    # L-E: library hardware stays below S0 - 7, outside the stacks
    CPick=350.0,                         # #233 (both generators): ring face at a C pick = C's top plate face
    DEject=355.0,                        # #233 (both generators): ring face at the eject over D
    DLandTop=339.5,                      # #272 lane cart-d: plate face of a spent cartridge landed on a D at its
                                         # highest, and D's tube rim
    TowerStandH=20.0,                    # build_mask_stowage.py TowerStandH: tower seat above the top panel
)
Faces["LibFace"] = Faces["S0"] - Item["BarePitch"] + Item["ComboPitch"]   # 344.328: every library pick and place
Faces["TowerSeat"] = Frame["BoxTop"] + Faces["TowerStandH"]               # 315.529
Faces["TowerPick"] = Faces["TowerSeat"] + Item["ComboPitch"]              # 320.991, bare or armed
Faces["CRim"] = Faces["CPick"] - Item["CartPitch"] - 1.0                  # 344.238: C's top cartridge stands free
Faces["DRelease"] = Faces["DEject"] - Item["CartPitch"]                   # 350.238: a spent cartridge's bottom
                                                                          # when the head lets go over D

Travel = dict(
    # library pads (top of the pad = bottom of the bottom mask); PA + PB = K, L-E
    LibPadMin=Faces["S0"] - Counts["LibMax"] * Item["BarePitch"],         # 118.123 (revision B: 179.726)
    LibPadMax=Faces["S0"],                                                # 344.0
    # cartridge pads; PC + PD = K (build_belt_elevator.py Layout CPMin, CPMax, DPMax)
    CPadMin=Faces["CPick"] - Counts["CartMax"] * Item["CartPitch"],       # 149.996 (revision B: 159.52)
    CPadMax=Faces["CPick"] - Item["CartPitch"],                           # 345.238
    DPadMax=Faces["DLandTop"] - Item["CartPitch"],                        # 334.738
)
Travel["LibK"] = Travel["LibPadMin"] + Travel["LibPadMax"]                # 462.123 (revision B: 523.726)
Travel["CartK"] = Travel["CPadMin"] + Travel["DPadMax"]                   # 484.734: C full and D empty (B: 494.258)
Travel["DPadMin"] = Travel["CartK"] - Travel["CPadMax"]                   # 139.496 (revision B: 149.02)
Travel["U"] = Travel["LibPadMax"] - Travel["LibPadMin"]                   # 225.877: pad A's travel (B: 164.274)
Travel["I"] = Travel["CPadMax"] - Travel["CPadMin"]                       # 195.242: pad C's travel (B: 185.718)
Travel["DCapacity"] = int(round((Travel["DPadMax"] - Travel["DPadMin"]) / Item["CartPitch"])) + 1   # 42

# ------------------------------------------------------------------------------------ axes and pins
# Drive (build_belt_elevator.py): 17HS08 into a 50:1 worm. Revision C (#300): GT2 30T on the common shaft (revision B:
# 60T): 60 mm of belt per wheel turn, so 1.2 mm per motor turn. Revision E (#396): both tower TB6600s run at 1/4 step
# (800 steps per motor turn), owner decision 2026-12-05 in #393, relayed by the firmware lead: with U enabled the
# Mega's stepper ISR budget is about 23.3 kHz (Marlin 2.1.2.7 stepper.h cycle counts, 7 axes, 128x multistepping);
# 1/8 step at MaxTowerFeed needs 26.7 kHz and does not fit, 1/4 step needs 13.3 kHz. The other axes stay at 1/8
# step (claude.md axis map; the DIP switches are still to be confirmed on every driver, and the tower drivers' 1/4
# setting goes on the wiring sheets through the control box lead). The firmware is #393. MaxTowerFeed is KHK's
# sliding limit for a dry PG wheel, 1.0 m/s, reached at 23.8 mm/s with the 16 mm worm.
DriveTeeth = 30
DriveMmPerMotorRev = DriveTeeth * 2.0 / 50.0                              # 1.2 (revision B: 2.4)
MaxTowerFeed = 20.0                       # mm/s, U and I (revision C, #300); the firmware is #393
StepsPerMotorRev = 200 * 4                                                # 1/4 step: owner 2026-12-05, #393
StepsPerMm = StepsPerMotorRev / DriveMmPerMotorRev                        # 666.667 (revisions C, D: 1333.333)
MaxTowerStepRate = MaxTowerFeed * StepsPerMm                              # 13333 steps/s (C, D: 26667)
AxisMap = dict(
    U=dict(
        Drives="library tower: column A up and column B down by the same amount",
        Position="u = pad A top - LibPadMin, 0 .. Travel U; +U raises A (INTERFACE, new axis)",
        StepPin=37, DirPin=41, EnablePin=49,            # ADR-0022; CONFIRMED (control box lead, #276)
        Driver="eighth TB6600 on the drivers' rail, fuse F2-12, set to 0.5 A (owner decision 2026-11-28, #300: the "
               "lowest setting on the common TB6600 DIP table, so a stall stays near 94 N at the pad with the 30T); a bench "
               "step confirms 0.5 A on the installed units' printed table; the control box lead puts it on the wiring "
               "sheets",
        MaxPin=57, MinPin=58,                           # U_MAX = beam A, U_MIN = beam B: CONFIRMED (#276)
        OnePickSteps=Item["BarePitch"] * StepsPerMm,    # 3422.4 steps per bare mask: absolute targets, no drift
    ),
    I=dict(
        Drives="cartridge tower: column C up and column D down by the same amount",
        Position="i = pad C top - CPadMin, 0 .. Travel I; A- raises C, as the filter feeder's jog does today "
                 "(Configuration.h I_HOME_DIR 1, claude.md Stamp block). UNCONFIRMED for the belt drive",
        StepPin=2, DirPin=9, EnablePin=12,              # pins_RAMPS_14_RMR.h, today's I axis (G-code letter A)
        Driver="today's A (I) TB6600 on fuse F2-5, set to 0.5 A (owner decision 2026-11-28, #300), as U's",
        MaxPin=15,                                      # C's beam B1 on today's I endstop pin: CONFIRMED (#276)
        OnePickSteps=Item["CartPitch"] * StepsPerMm,    # 3174.7 steps per cartridge (today 1523.84 at 320/mm); the
                                                        # steps/mm change is the firmware's (#393)
    ),
)
# Beam sensors: pins CONFIRMED (control box lead, 2026-11-28, #276). Where each beam sits: BeamPlaces below (#387).
BeamPins = dict(
    LibraryA=dict(Pin=57, Use="U_MAX: A's stack top at the pick height"),
    LibraryB=dict(Pin=58, Use="U_MIN: B's stack top at the pick height"),
    CB1=dict(Pin=15, Use="C's beam B1, on the I endstop pin: C's stack top"),
    CB2=dict(Pin=47, Use="C's beam B2: C's stack top, a second beam that must agree with B1"),
    DOptional=dict(Pin=59, Use="D's beam, optional"),
)
# Beam wiring rule: CONFIRMED (control box lead, #276; supply changed to 5 V by that lead on 2026-12-05 for #387,
# when the owner chose the Adafruit 2167 break-beams, whose supply is 3.3 to 5.5 V). The box side (P-UL pole labels,
# ReservedFuses F1-1, the wiring sheets) follows in the control box lead's own issue.
BeamWiring = dict(
    Supply="5 V from the Mega's 5V pin through a 0.2 A PTC, live through the motor-bus E-stop (the Mega runs on the "
           "Pi's USB); FB1 F1-1 (24 V) no longer feeds the beams",
    Output="NPN open collector only: the Mega's internal pull-up plus 4.7 k to the Mega's 5 V. Never PNP or "
           "push-pull",
    Return="the beam's 0 V returns to 0V-S",
    Poles="3 per beam at P-UL (5 V, 0 V, output); CHANGED (#502): LibraryA's cable has 5 (5 V, signal, 0 V and the "
          "emitters' switched 5 V Sw and its return 0 V Sw, BeamPigtail Cables); the emitters no longer tap a beam "
          "cable at the column: all four (A, B, CB1 and CB2 Tx, on the library head plate) take the switched emitter "
          "bus (BeamPlaces EmitterFeed), switched in the box for #504's emitter-off self-test",
    Sense="beam broken = triggered, for every beam (the receiver's output sinks, the pin reads LOW, "
          "*_ENDSTOP_INVERTING true as for the NO switches). A dark emitter reads triggered: in a move toward the "
          "beam it stops the axis, but a home that starts on a dark beam ends at once, in the wrong place, so every "
          "home and stack reference starts from a beam seen clear (OperatingRules). A cut or unplugged receiver cable "
          "reads untriggered, as an open NO switch does today: unplugging LibraryA's cable leaves pin 57 clear and "
          "darkens CB1's and CB2's emitters (they read triggered). Endstops act only while homing "
          "(ENDSTOPS_ALWAYS_ON_DEFAULT is off): outside a home the pick program reads the beams between short moves. "
          "On main only pin 15 has a reader (M119); pins 57, 58 and 47 have none (PINS_DEBUGGING is off, so M43 is not "
          "compiled): the U and I firmware issue must add one (M119 entries or an M756-style report) before any U move "
          "or beam-checked C pick",
    # ADDED (#502; control box lead, 2026-12-09): the library beams' pull-up sits on their junction board (L-J), on
    # the box side of the receiver's plug. A break between the board and the box reads broken (#483's 47 k pull-down
    # at the Mega); a break between the board and the receiver (the element's lead, a 0.1 in joint, the PH plug pulled)
    # reads CLEAR. Only #504's emitter-off self-test catches that, so it is a precondition (OperatingRules)
    SenseGap="library beams (#502): a receiver-side break (element lead, 0.1 in joint, PH plug) reads clear, not "
             "broken; a box-side break reads broken only with #483's 47 k pull-down at the Mega (#391, open); "
             "#504's emitter-off self-test in rmr_towers::home() closes the receiver side, so L-J's library wiring is not "
             "connected to the Mega until #504's firmware is flashed (OperatingRules, a hard precondition; storage lead, "
             "2026-12-09). C's receivers keep their splice and today's scheme",
)

# ------------------------------------------------------------------------------------------ beams (#387)
# The part (owner, 2026-12-05: the SICK laser retroreflective at $414 each is too expensive; use a cheap break-beam).
# Vendor lines read 2026-12-05 from adafruit.com/product/2167 and its datasheet C2916.pdf (HD-DS25CM-3MM).
BeamPart = dict(
    Name="IR break-beam sensor pair, 3 mm LEDs", Vendor="Adafruit", PartNumber="2167", PriceEach=2.95,
    Supply=(3.3, 5.5),                   # "Power Voltage: 3.3 - 5.5VDC"
    EmitterMa=20.0,                      # "Emitter Current Draw: 10mA @ 3.3V, 20mA @ 5V"
    Output="open collector transistor output, 100 mA sink; no pull-up in the receiver",
    ResponseMs=2.0,                      # "Response Time: <2 ms"
    RangeBare=250.0,                     # "Sensing Distance: Approx 25cm / 10"", bare, no aperture
    Housing=(20.0, 10.0, 8.0),           # "Dimensions: 20mm x 10mm x 8mm"; not used: the elements move to BeamHolder
    LeadLength=230.0,                    # "Cable Length: 230mm"
    Fallback="Adafruit 2168 (5 mm LEDs, about 50 cm bare, $5.95), if the 3 mm pair is too weak behind the slits",
    Ambient="unmodulated: the Learn guide warns that sunlight's infrared upsets it; it works inside the enclosure",
)
# The holder: a printed block (black PETG) that takes the element out of the Adafruit housing, with a horizontal slit
# in front of it so the beam is about as tall as the slit. ASSUMED, designed around without a bench gate (owner,
# 2026-12-05, relayed by the coordinator); one pair is opened and checked at assembly (Testing):
# a 3 mm element with a 3.8 flange, the slit 1.0 over the element's center (so the holder rises only 1.7 over the
# beam), 0.8 walls. Each holder is L along the beam from its slit face, W across, Up over and Down under the beam.
BeamHolder = dict(L=10.0, W=7.0, Up=1.7, Down=3.7, Slit=(0.5, 3.0), Material="PETG, black", Process="printed",
                  SlitMaking="two strips of black vinyl tape on the holder's face, 0.5 apart (ASSUMED; bench-tuned)")
# Beam heights (INTERFACE, #387):
#   library: the top mask at the pick height has its frame at S0 - BarePitch .. + 3.53 (338.866..342.40); one pitch
#   lower its frame top is at 337.27 and its balls and bosses reach 338.866. A 0.5 beam at 339.9 is inside the first
#   with 0.78 below it, 2.38 over the lower frame and 0.78 over the balls and bosses. The holder's top (341.6) stays
#   under the head's legs (342.33 grown) inside the leg ring.
#   C: the stack top is at CPick (350) standing and at CPick - CartPitch (345.238) after a pick. A 0.5 beam at 346.1
#   is blocked by the first with 3.65 above it and clear of the second by 0.61, so the beam alone proves a pick. The
#   holder's top (347.8) stays under the legs at C (348 grown). The beam passes over C's tube rim (344.238), so the
#   tube is not cut.
BeamZ = dict(Library=339.9, Cart=346.1)


def _Polar(col, deg, r):
    x0, y0 = Axes[col]
    return (round(x0 + r * math.cos(math.radians(deg)), 3), round(y0 + r * math.sin(math.radians(deg)), 3))


# Where each beam sits (INTERFACE, #387): a chord across its own column, both ends on the column's near side, so both
# ends are wired from that side; no cable goes round a column. Ends are (column angle deg, radius), the angle from
# machine +x counterclockwise, the radius to the slit face. Found by a free-space search against the head's swept
# volumes, the stack zones, every other keep-in and every part at all states (tools/build_belt_elevator.py checks it).
# The chord's distance from the column axis is D: a library chord within the frame band (r 50.7..56: 51.9 for A is
# inside the frame wall, 49.8 for B crosses it twice) and a C chord inside the cartridge body (r 50.2 less 1.5 of
# play), so every item in the stack blocks it, not only the 0.76 plates.
BeamPlaces = dict(
    LibraryA=dict(Column="A", Z=BeamZ["Library"], Rx=(130.0, 82.0), Tx=(27.5, 84.0),
                  Job="U_MAX: blocked when A's top mask is at the pick height, clear one pitch lower; G28 U (+U "
                      "raises A) homes on it",
                  EmitterFeed="the switched emitter bus (LibraryA's cable, 5 V Sw, #502)"),
    LibraryB=dict(Column="B", Z=BeamZ["Library"], Rx=(235.0, 86.0), Tx=(340.0, 78.0),
                  Job="U_MIN: as LibraryA for B (U- raises B)",
                  EmitterFeed="the switched emitter bus (LibraryA's cable, 5 V Sw, #502)"),
    # CHANGED (#475): Rx 292.5 deg r 70 -> 296 r 69: its holder and bracket stay 3.3 or more outside D's lift column
    # (a hand lift tilts; the coordinator's 2 mm rule, 2026-12-09) and 1.3 off cartridge idler CD1
    CB1=dict(Column="C", Z=BeamZ["Cart"], Rx=(296.0, 69.0), Tx=(185.0, 70.0),
             Job="I_MAX (pin 15): blocked while C's top cartridge is at the pick face, clear after a pick (which "
                 "proves it); the stack is raised in short steps until it blocks, then about %.1f more brings the "
                 "next top to the pick face (the trip point lies anywhere in the 0.5 beam: +-0.25). For a home on it, "
                 "the U and I firmware issue must make a move toward I_MAX raise C (AxisMap I: A- raises C today, "
                 "UNCONFIRMED for the belt drive)" % (Faces["CPick"] - BeamZ["Cart"]),
             EmitterFeed="the switched emitter bus (LibraryA's cable, 5 V Sw, #502; on LibraryA's cable since "
                         "the control box lead's 2026-12-05 rule)"),
    CB2=dict(Column="C", Z=BeamZ["Cart"], Rx=(60.0, 84.0), Tx=(195.0, 84.0),
             Job="a second stack-top beam on its own chord at B1's height (pin 47, no firmware endstop); the host "
                 "reads B1 and B2 after every short raise and stops on any disagreement, so a beam stuck clear (a cut "
                 "receiver lead reads clear) costs at most one step past the pick face; both emitters hang on "
                 "LibraryA's cable, so a dead feed darkens both and they agree: the start-from-clear rule catches "
                 "that. Pin 47 has no reader on main: the U and I firmware issue adds one first (BeamWiring Sense)",
             EmitterFeed="the switched emitter bus (LibraryA's cable, 5 V Sw, #502; on LibraryA's cable since "
                         "the control box lead's 2026-12-05 rule)"),
)
for _k, _b in BeamPlaces.items():
    _b["RxXY"] = _Polar(_b["Column"], *_b["Rx"])
    _b["TxXY"] = _Polar(_b["Column"], *_b["Tx"])
# The optional fifth beam on D (pin 59) is not placed: the field rail has no room for its block (PR #377).

# ----------------------------------------------------------------------------------- home frame (#396, #393)
# The storage lead's answer to #393 (2026-12-05), revision E. The native frame stays the pad frame of AxisMap
# (u = pad A top - LibPadMin, i = pad C top - CPadMin), so the soft endstops 0 .. Travel stay true; they stay on for U
# and I. Beam A, beam B and CB1 find a stack's top, never a pad, so a home alone cannot set that frame:
#   beam A trips at u = Travel U - nA * BarePitch - TripBelowPick A
#   beam B trips at u = nB * BarePitch + TripBelowPick B
#   CB1 trips at i = Travel I - (nC - 1) * CartPitch - TripBelowPick C
# The first term of each is the pose with the stack's top item at the pick height. A beam trips while its stack rises
# into it from below, before that pose, by TripBelowPick: the height of the top item's highest material on the beam's
# rays at the pick pose less the beam's centre (BeamZ), +- BeamHalfBand (one convention for every beam, storage lead
# 2026-12-05). The storage lead's first wording in #393 put each trip at the pick pose; corrected here.
# HOMING (the firmware is #393; the count-setting M-code's number is the firmware lead's):
#   - G28 U homes on beam A, G28 A on CB1. A bare G28 does not home the towers. Homing order when named: Z, lid, Y, B,
#     gripper, X, U, A, then C (owner, 2026-12-05, #393).
#   - Right after G28 U (G28 A) the host sends nA (nC), and an RMR M-code, never G92, sets the native position from it
#     (HomeU, HomeI), so the soft endstops stay true. It refuses unless that axis homed since the last reset or
#     motor-power loss and has not moved since; it refuses nA outside 0 .. HomeMax U (0: EmptyTripU below) and nC
#     outside 1 .. HomeMax I, the only counts a home can give (a full column cannot trip its beam, so a full count right
#     after a home is a miscount). It moves nothing; a refusal prints one line and still answers ok (claude.md gotcha
#     25). The host's own counts afterwards go up to its fill limits (revision N: the library to LibFillMax, 42 in
#     all, nA + nB; revision L: the host fills C to
#     CartFillMax, 41, so D with its riser takes a whole C batch; CartMax stays 42).
#   - A home needs a free slot, nA <= LibMax - 1 (G28 U) or nC <= CartMax - 1 (G28 A), and starts from the beam seen
#     clear: a full column's top stands at the pick height at the bottom of its travel (S0, CPick) and above it
#     everywhere else, so its beam never sees the top come up from below. Capacity stays 44 and 42: the frame is the
#     pad frame, so adding or removing an item changes only the host's count, never u or i (OperatingRules has the
#     procedures).
#   - Seen clear (storage lead, 2026-12-05): inside a library stack only the mask frames (0 .. 3.534 over each mask's
#     bottom) are on the rays, so the beam reads clear in the 1.6 gap of every pitch. A miscounted stack lowered until
#     the beam first reads clear can stop in such a gap and home on a lower frame, off by whole pitches, with masks
#     above the pick face at the home pose. So the beam counts as seen clear only once it has read clear over a
#     continuous lowering of at least ClearRun (the largest clear gap inside a stacked column, plus the beam's 0.5 and
#     ClearRunMargin; COMPUTED by tools/build_belt_elevator.py ClearRuns, which fails on a drift over 0.001 or a
#     ClearRun not under a pitch, so a top is always found).
#   - The host keeps nA, nB, nC and nD across resets: the worm stages are self-locking (#282), so a reset moves no
#     stack. After a hand load the operator enters the counts.
#   - Check: after the count, a bounded move toward beam B must trip at u = BeamBTripU(nB) within BeamBCheckTol, or the
#     cycle stops for a recount; only with nA + nB <= BeamBCheckMaxSum (42). At the home pose HomeU(nA) - BeamBTripU(nB)
#     = (LibMax - nA - nB) * BarePitch - TripA - TripB: -5.0 with 44 masks (B already blocked: the two tops sum to
#     2 * S0, so with a full library one beam is always blocked) and +0.13 with 43, inside the bands. Never move +U past
#     A's trip to clear B: A's top would rise over S0, out of its payload zone, and nothing here checks that. CHANGED
#     (#494, revision N, owner 2026-12-09): the host fills the library with at most LibFillMax (42) masks, so the check
#     always runs; the hand procedure for 43 or 44 masks (storage lead, 2026-12-05) is gone. The tolerance carries A's
#     band (A's trip set u), B's band and 0.5, under a fifth of BarePitch, so a count off by one mask fails. It catches
#     a wrong sum nA + nB, not a wrong split (a mask counted in the wrong column), so the beams and the seek bound
#     (OperatingRules, revision D) stay the primary limit.
# Empty columns: an empty C never trips CB1 (its pad top is at most CPadMax, under the beam's lower edge by
# CEmptyClear), so G28 A needs nC >= 1. An empty A trips beam A on its own pad (BeamPlaces: the pad is read as the
# stack's top): the top of A's pad parts is the pad ring's top face, at the pad datum itself
# (tools/build_belt_elevator.py LibCarriage: the ring r 47..58 from pad - PadRingT to pad, on the disc; both library
# chords, 51.94 and 49.76 from the axis, cross it), so LibPadTopOverDatum is 0. EmptyTripU is the u at which that face
# reaches beam A's centre.
BeamHalfBand = BeamHolder["Slit"][0] / 2.0                                    # 0.25: the trip lies anywhere in the slit
LibPadTopOverDatum = 0.0                  # CAD: tools/build_belt_elevator.py LibCarriage, pad ring top = pad
CartPadTopOverDatum = 0.0                 # CAD: tools/build_belt_elevator.py, C's pad cylinder pad - PadT .. pad
TripBelowPick = dict(
    # A and B: COMPUTED by tools/build_belt_elevator.py (LibTripHeights): the highest mask, ball, magnet or tag material
    # on the beam's three rays at the ear-to-front seating (label ear at 270, the owner's loading rule of 2026-12-04,
    # #240), at the pick pose, less BeamZ Library. It fails on a drift over 0.001 and reports the 30 and 150 seatings.
    # Bench-calibrated per beam (#396 Testing); 0 < trip < BarePitch.
    A=2.500,                                        # COMPUTED: frame top 3.534 at all three seatings
    B=2.500,                                        # COMPUTED: frame top 3.534 at all three seatings
    C=Faces["CPick"] - BeamZ["Cart"],                                                   # 3.900 (BeamPlaces CB1)
)
EmptyTripU = BeamZ["Library"] - LibPadTopOverDatum - Travel["LibPadMin"]                 # 221.777
CEmptyClear = BeamZ["Cart"] - BeamHalfBand - (Travel["CPadMax"] + CartPadTopOverDatum)    # 0.612
BeamBCheckTol = 2.0 * BeamHalfBand + 0.5                                      # 1.0: A's band, B's band and 0.5
BeamBCheckMaxSum = Counts["LibMax"] - 2                                       # 42: nA + nB at most for the B check
ClearRunMargin = 0.5
ClearRun = dict(                          # COMPUTED by tools/build_belt_elevator.py ClearRuns: largest clear gap
    Library=2.600,                    # inside a stacked column + the beam's 0.5 + ClearRunMargin: library gap 1.600
    Cart=1.000,                       # C gap 0.000: stacked cartridges are continuous on the rays
)


HomeMax = dict(U=Counts["LibMax"] - 1, I=Counts["CartMax"] - 1)           # 43 and 41: the most a column holds at a home


def HomeU(nA):
    """Native u the count-setting M-code sets after G28 U with nA masks in column A (0 .. HomeMax U)."""
    if not 0 <= nA <= HomeMax["U"]:
        raise ValueError("nA outside 0 .. HomeMax U")
    return EmptyTripU if nA == 0 else Travel["U"] - nA * Item["BarePitch"] - TripBelowPick["A"]


def HomeI(nC):
    """Native i the count-setting M-code sets after G28 A with nC cartridges in column C (1 .. HomeMax I)."""
    if not 1 <= nC <= HomeMax["I"]:
        raise ValueError("nC outside 1 .. HomeMax I")
    return Travel["I"] - (nC - 1) * Item["CartPitch"] - TripBelowPick["C"]


def BeamBTripU(nB):
    """Native u at which beam B should trip with nB masks in column B (the recount check). With B empty its own pad
    ring trips it: B's pad top is LibK - (u + LibPadMin) = LibPadMax - u, so u = LibPadMax - BeamZ - pad top (4.100)."""
    if nB == 0:
        return Travel["LibPadMax"] - (BeamZ["Library"] - LibPadTopOverDatum)
    return nB * Item["BarePitch"] + TripBelowPick["B"]


AxisMap["U"]["Home"] = ("G28 U on beam A (U_MAX) with nA <= 43, then the count-setting M-code with nA sets u = HomeU(nA); "
                        "never G92. Soft endstops on, 0 .. Travel U. Not in a bare G28 (#393, #396)")
AxisMap["I"]["Home"] = ("G28 A on CB1 (I_MAX) with 1 <= nC <= 41, then the count-setting M-code with nC sets "
                        "i = HomeI(nC); never G92. Soft endstops on, 0 .. Travel I. Not in a bare G28 (#393, #396)")
HomingOrder = ("Z", "lid", "Y", "B", "gripper", "X", "U", "A", "C")   # owner, 2026-12-05 (#393); U, A and C only when named


def BeamEnd(key, end):
    """(slit face point, unit vector along the beam toward the other end) of one end ('Rx' or 'Tx') of a beam."""
    b = BeamPlaces[key]
    p, q = b[end + "XY"], b[("Tx" if end == "Rx" else "Rx") + "XY"]
    n = math.dist(p, q)
    return p, ((q[0] - p[0]) / n, (q[1] - p[1]) / n)


def BeamHolderBar(key, end, grow=0.0):
    """The holder of one beam end as a ("bar", a, b, w, z0, z1) primitive: from its slit face back L along the beam."""
    (x, y), (ux, uy) = BeamEnd(key, end)
    h, z = BeamHolder, BeamPlaces[key]["Z"]
    a = (x + ux * grow, y + uy * grow)
    b = (x - ux * (h["L"] + grow), y - uy * (h["L"] + grow))
    return ("bar", a, b, h["W"] + 2 * grow, z - h["Down"] - grow, z + h["Up"] + grow)


# Mounts and leads of the beam ends (INTERFACE, #387; the part generator builds the mounts from these). Library ends:
# a printed arm under the holder (z ArmZ) to the library head plate's edge, a web up its edge and a tab screwed onto
# its top (TabZ, under the head's inner volume at 338.87 grown). C's emitters: a printed standoff on the head plate's
# wide part. C's receivers: a printed saddle bonded on C's tube below its rim and an arm out under the holder.
# Leads: each element's own leads run along its mount to the library head plate hole (library ends and C's emitters,
# which splice there to the beam cables) or, for C's receivers, over the cartridge idler head (B1) or round C's tube
# outside its keep-in (B2) to the top of C's riser, where they splice to B1's and B2's cables.
_LibArmZ = (BeamZ["Library"] - BeamHolder["Down"] - 3.0, BeamZ["Library"] - BeamHolder["Down"])     # 333.2..336.2
_TabZ = (Faces["LibCeiling"] - 0.15, Faces["LibCeiling"] - 0.15 + 1.5)                             # 336.85..338.35
_CArmZ = (BeamZ["Cart"] - BeamHolder["Down"] - 4.0, BeamZ["Cart"] - BeamHolder["Down"])            # 338.4..342.4
_FlangeZ1 = _TabZ[0] + 2.5                                                                        # 339.35
_SaddleZ = (Faces["LibCeiling"] + 0.5, _CArmZ[1])   # 337.5..342.4: over the StorageTie's keep-in (to 337), under C's rim
# CHANGED (#480, C4; 12-09 tower teardown): each library arm's tab carries two M3 at least 10 apart (a tab's 8th field
# lists its screws' (x, y); a tab without it has one screw at its centre), so one knock cannot turn the arm about a
# single screw. The two -x arms' tabs grow along the plate's -x edge, parallel to their webs; A Tx's runs from the
# plate's corner as a strip over the arm band to the bridge (its screws clear the StorageTie bracket's counterbores,
# whose heads sit 0.2 under the plate's top, under the strip); B Tx's grows an ear toward -x, clear of the plain
# cheek's draw screw (x 101.25, y 205.93) and C2's standoff. Every screw hole in the head plate stays at least 2.72
# (SendCutSend's tap hole / 2 + 0.056 in, 6061 .187) from the plate's edges and holes, so SendCutSend taps it
BeamMounts = dict(
    LibraryA=dict(
        Rx=[("arm", (9.88, 167.43), (45.6, 174.0), 6.0, _LibArmZ),
            ("box", 45.6, 48.1, 170.5, 177.5, _LibArmZ[0], _TabZ[1]),
            ("tab", 48.1, 56.1, 170.0, 188.0, _TabZ[0], _TabZ[1], ((52.1, 174.0), (52.1, 184.0)))],
        Tx=[("arm", (146.92, 141.54), (140.5, 150.8), 6.0, _LibArmZ),
            ("box", 138.0, 140.5, 149.5, 152.0, _LibArmZ[0], _TabZ[1]),
            ("tab", 131.0, 138.0, 150.0, 157.0, _TabZ[0], _TabZ[1], ((135.0, 153.0), (118.0, 168.0))),
            ("arm", (134.5, 153.5), (115.0, 170.64), 7.0, _TabZ)]),
    LibraryB=dict(
        Rx=[("arm", (13.46, 211.56), (45.6, 206.0), 6.0, _LibArmZ),
            ("box", 45.6, 48.1, 202.5, 209.5, _LibArmZ[0], _TabZ[1]),
            ("tab", 48.1, 56.1, 192.0, 210.0, _TabZ[0], _TabZ[1], ((52.1, 206.0), (52.1, 196.0)))],
        Tx=[("arm", (145.51, 258.69), (109.0, 212.5), 8.0, _LibArmZ),
            ("box", 105.5, 112.5, 209.1, 212.5, _LibArmZ[0], _TabZ[1]),
            ("tab", 105.0, 113.0, 201.0, 209.1, _TabZ[0], _TabZ[1], ((109.0, 205.05), (100.0, 197.5))),
            ("tab", 96.0, 105.5, 194.0, 201.5, _TabZ[0], _TabZ[1], ())]),
    CB1=dict(
        # CHANGED (#475): off C's tube (C lifts out): an arm under the holder and a web down the cartridge spine's
        # -x face, bonded to it (epoxy, as the saddle was; the bond carries only the receiver's own weight, no load path:
        # no bond credit); the web stays 1.09 off the StorageTie and 1.1 over 15-87
        Rx=[("arm", (225.81, 151.91), (233.67, 147.52), 8.0, (_CArmZ[1] - 1.8, _CArmZ[1])),
            ("box", 230.45, 234.45, 146.0, 151.6, 319.1, _CArmZ[1])],
        # a column under the holder on a 2.5 flange; 2 x M3 button heads (1.65 tall, ISO 7380) in the flange at
        # (116.5, 201.5) and (123.0, 201.5), their tops 1.4 under the holder; the holder goes on after them
        Tx=[("box", 114.0, 125.5, 199.0, 209.0, _TabZ[0], _FlangeZ1),
            ("box", 118.0, 125.0, 205.0, 209.0, _TabZ[0], _CArmZ[1])]),
    CB2=dict(
        Rx=[("saddle", 58.8, 10.0, _SaddleZ),
            ("arm", (226.6, 264.2), (241.97, 289.48), 6.0, _CArmZ)],
        # CHANGED (#427): 2 x M3 button heads in the flange at (110.5, 182.5) and (117.0, 188.5), off the column; the
        # flange widened to x 120 and y 180 for them (at (105.5, 186.0) and (115.5, 186.0) the holes cut the column)
        Tx=[("box", 103.0, 120.0, 180.0, 193.0, _TabZ[0], _FlangeZ1),
            ("box", 107.0, 114.0, 185.0, 192.0, _TabZ[0], _CArmZ[1])]),
)
BeamSaddle = dict(R=(58.0, 60.5), Bond="epoxy on the tube's outer wall, below its rim (ASSUMED)")
# Lead polylines (x, y, z), element to splice. The library head plate hole is LA HeadHole (63.5..80.5, 185.1..196.9);
# the leads splice there to the beam cables (SI.CablePaths BeamLib starts there). C's riser top is the BeamCD point
# (251.0, 182.5, 343.75).
_PlateZ = _TabZ[0] + 0.7       # a lead lying on the head plate, 1.4 tall
_Hole = (72.0, 191.0, _PlateZ)
_Riser = (251.0, 182.5, 343.75)
BeamLeads = dict(
    LibraryA=dict(Rx=[(4.97, 168.36, 336.6), (45.6, 174.0, 335.5), (52.0, 174.0, _PlateZ), (63.5, 186.0, _PlateZ),
                      _Hole],
                  Tx=[(151.83, 140.61, 336.6), (140.5, 150.8, 335.5), (134.0, 154.0, _PlateZ), (110.0, 164.0, _PlateZ),
                      (97.0, 172.0, _PlateZ), (80.5, 186.0, _PlateZ), _Hole]),
    LibraryB=dict(Rx=[(8.75, 209.88, 336.6), (45.6, 206.0, 335.5), (52.0, 206.0, _PlateZ), (63.5, 196.0, _PlateZ),
                      _Hole],
                  Tx=[(150.22, 260.37, 336.6), (109.0, 212.5, 335.5), (109.0, 205.0, _PlateZ), (85.0, 200.0, _PlateZ),
                      _Hole]),
    CB1=dict(Rx=[(234.98, 146.79, 345.9), (236.0, 146.0, 345.9), (246.0, 149.5, 345.9), (248.0, 149.5, 345.4),
                 (251.0, 150.0, 342.0), (251.0, 177.0, 342.0), _Riser],
             Tx=[(117.72, 212.78, 343.0), (121.5, 207.0, _PlateZ), (100.0, 200.0, _PlateZ), _Hole]),
    CB2=dict(Rx=[(245.93, 292.52, 343.0), (226.6, 264.2, 342.6), (239.3, 256.1, 342.6), (249.2, 243.4, 342.6),
                 (255.3, 228.9, 342.6), (255.6, 213.7, 342.6), (254.2, 197.5, 342.6), _Riser],
             Tx=[(106.93, 185.86, 343.0), (110.5, 188.5, _PlateZ), (85.0, 190.0, _PlateZ), _Hole]),
)
# The supports each lead lies on (generator part names). The generator checks that every stretch of a lead farther
# than BeamLeadReach from all of them is at most RouteTieMax long; the ties themselves (2.5 mm nylon, two per lead,
# ASSUMED) are not placed.
BeamLeadReach = 3.0
BeamLeadTies = dict(
    LibraryA=dict(Rx=["BeamArmLibraryARx", "LibHeadPlate"], Tx=["BeamArmLibraryATx", "LibHeadPlate"]),
    LibraryB=dict(Rx=["BeamArmLibraryBRx", "LibHeadPlate"], Tx=["BeamArmLibraryBTx", "LibHeadPlate"]),
    CB1=dict(Rx=["BeamArmCB1Rx", "IdlerHeadCD"], Tx=["BeamStandCB1Tx", "LibHeadPlate"]),
    CB2=dict(Rx=["BeamArmCB2Rx", "TubeC"], Tx=["BeamStandCB2Tx", "LibHeadPlate"]),
)
# Which tower each beam end stands on (its owner in the keep-ins): C's emitters stand on the library head plate
BeamEndsOn = dict(LibraryTower=[("LibraryA", "Rx"), ("LibraryA", "Tx"), ("LibraryB", "Rx"), ("LibraryB", "Tx"),
                                ("CB1", "Tx"), ("CB2", "Tx")],
                  CartridgeTower=[("CB1", "Rx"), ("CB2", "Rx")])
BeamLeadW, BeamLeadH = 3.0, 1.4      # a lead's width and height: 3 x 26 AWG side by side (ASSUMED)

# ------------------------------------------------------------------------------------- beam pigtails (#502)
# ADDED (#502, revision R; control box lead and storage lead, 2026-12-09): the library side of the beams is wired with
# bought, pre-crimped, keyed parts, so the owner solders nothing there. Each 2167 element now ships with factory-crimped
# 0.1 in male header pins on its 230 mm leads ("IR Break Beam Sensors with Premium Wire Header Ends", adafruit.com
# product 2167, read 2026-12-09). Each library element's pins plug, colour to colour, into an Adafruit 826 extension
# (0.1 in female to male, 150 mm, 28 AWG), and that into an Adafruit 3894 (three 0.1 in female sockets to a JST PH 3-pin
# plug, 200 mm). The PH plug is polarized, so it cannot go on reversed, and it plugs into a jack of an Adafruit 5971
# junction board at L-J (LibJunction below). The 0.1 in joints are made once at the bench and ride the spine conduit;
# only the PH plug is unplugged in service. Every PH plug is tied to its board's tray within 30 mm (PH has no positive
# latch; control box lead). Family and pinout: JST PH 2.0 mm, STEMMA order (the 5971's jacks: pin 1 GND, 2 VIN, 3
# SIGNAL, from its schematic in adafruit/Adafruit-Chainable-DS18B20-Extender-Breakout-PCB, read 2026-12-09)
# C's two receivers keep their solder splice at the top of C's riser and today's wiring (storage lead, 2026-12-09):
# no fixed place on the cartridge tower reaches UL (the spine's -x face is walled off by the carriages and the bridge,
# and at the riser the wedge between C's tube and RigidX is under 10.2 x 18); they move to a junction on the spine's
# -x face in the C lift-out issue, which re-places CB2
BeamPigtail = dict(
    Family="JST PH 2.0 mm 3-pin, STEMMA pinout: black 0 V, red 5 V, white signal",
    ElementEnds="0.1 in male header pins, factory-crimped on the 2167's 230 mm leads (adafruit.com/product/2167)",
    Ext=dict(Vendor="Adafruit", PartNumber="826", DigiKey="1528-826-ND", Price=3.95, Pack=40, Length=150.0,
             Awg=28, Note="Premium Female/Male 'Extension' Jumper Wires, 40 x 6 in (150 mm), 28 AWG; Digi-Key "
                          "$3.95 a pack, 262 in stock, read 2026-12-09"),
    Adapter=dict(Vendor="Adafruit", PartNumber="3894", DigiKey="1528-3894-ND", Price=1.25, Length=200.0,
                 Note="STEMMA JST PH 2mm 3-Pin to Female Socket Cable, 200 mm; Digi-Key $1.25, 2,173 in stock, read "
                      "2026-12-09; wire gauge not stated"),
    Board=dict(Vendor="Adafruit", PartNumber="5971", DigiKey="1528-5971-ND", Price=4.50, Size=(25.3, 18.0, 10.2),
               PullUp=4.7,
               Note="Chainable DS18B20 Extender Breakout: two JST PH 3-pin jacks (X1, X4) and a 1x3 screw block "
                    "(JP3, 2.54 mm pitch: VIN, SIGNAL, GND), all bussed; R2 4.7 k SIGNAL to VIN (jumper SJ3); red Sig "
                    "LED behind 4.7 k from a 74LVC1G04 inverter (lit while SIGNAL is LOW); green ON LED behind 47 k; "
                    "25.3 x 18.0 x 10.2 mm, 3.1 g (adafruit.com/product/5971 and its schematic); Digi-Key $4.50, 77 in "
                    "stock, read 2026-12-09"),
    # the emitter boards' link (CHANGED, #502 review): an Adafruit 4336 plug-to-plug from one board's jack into an
    # Adafruit 4046, whose three tinned leads go into the next board's screw block, one per screw (a jack-to-jack link
    # would leave only two emitter jacks in the chain). The 4046's end is a "JST PH 3-pin cable socket", the inline
    # mate of a STEMMA cable's plug (adafruit.com product 4046, read 2026-12-09), not of a board's jack; the 4336's two
    # plugs are the STEMMA boards' (product 4336)
    Link=dict(Vendor="Adafruit", PartNumber="4046", DigiKey="1528-2826-ND", Price=0.95, Length=200.0,
              Note="JST PH 2mm 3-Pin Socket to Color Coded Cable, 200 mm, tinned leads, the inline mate of a STEMMA "
                   "cable's plug; Digi-Key $0.95, 926 in stock, read 2026-12-09; wire gauge not stated"),
    LinkPlug=dict(Vendor="Adafruit", PartNumber="4336", DigiKey="1528-4336-ND", Price=0.75, Length=100.0, Awg=22,
                  Note="JST PH 2mm 3-pin Plug-Plug Cable, 100 mm, 22 AWG, red power, black ground, white signal, "
                       "for STEMMA boards; Digi-Key $0.75, 1,471 in stock, read 2026-12-09"),
    # the board's 3D envelope (ASSUMED but for the outline): the jacks face out of its two short ends (along L), the
    # screw block on one long edge (W); a mated PH plug and its wires' bend take PlugOut beyond each short end, the
    # cable's conductors TermOut beyond the long edge
    PlugOut=10.0, TermOut=12.0,
    TieWithin=30.0,          # control box lead: every PH plug and every cable tied within this of its board
    # OWED until a board is in hand: the screw block's wire range. The cables' conductors take 0.34 mm2 (22 AWG)
    # ferrules (control box lead); if one does not fit the 2.54 mm block, the fallback is a WAGO 221-413 joining the
    # conductor to the tinned lead of an Adafruit 4046 on a 4336 in the jack (the 4046's gauge is unread)
    BlockRange="OWED",
)
# The cables from L-J to UL (control box lead, 2026-12-09). UL is full (4 cables), so the emitters' switched feed
# rides in LibraryA's cable: Encore C0763A.41.10, 6 x 22 AWG 7/30, overall Flexfoil 100 % and drain, PVC, 300 V,
# -20..80 C, 5.56 OD (Digi-Key attributes; the Encore datasheet is OWED), $1.73/ft, 500 ft in stock, read 2026-12-09.
# No pairs: signal A and its 0 V on adjacent conductors. LibraryB stays on Belden 8771 (3 x 22 AWG, foil, drain).
# Drains folded back and insulated at L-J, bonded at the box only (ShieldRule)
BeamCables = dict(
    LibraryA=dict(Cable="Encore C0763A.41.10", DigiKey="6135-C0763A.41.10-DS-ND", PricePerFt=1.73, OD=5.56,
                  Conductors="5 V, signal A, 0 V (to RA); 5 V Sw, 0 V Sw (to E1); one spare, folded back at both ends"),
    LibraryB=dict(Cable="Belden 8771", DigiKey="135-877106010000-DS-ND", PricePerFt=3.241, OD=5.06,
                  Conductors="5 V, signal B, 0 V (to RB)"),
)
# The junction boards at L-J: what lands in each board's screw block and what plugs into its two jacks. The receiver
# boards' signal nets carry one 4.7 k each (#483's 1.06 mA and 4.55 V hold); the emitter boards' signal net joins only
# the emitters' empty white sockets and the links' white leads, so their pull-ups load nothing and no jumper is cut
# Jacks: (south jack, north jack), an element (BeamPlaces key and end), "link" (the 4046 to the next board) or None.
# The receivers' boards sit east, under the cartridge worm motor's corner (x >= 196.85, y <= 222.95, z >= 51.85), so
# their used jack is the north one, which a finger reaches from above (Beam junction check)
JunctionBoards = dict(
    E3=dict(Block="link from E2 (red 5 V Sw, white -, black 0 V Sw)", Jacks=(("CB1", "Tx"), ("CB2", "Tx")),
            Bus="emitters"),
    E2=dict(Block="link from E1", Jacks=(("LibraryB", "Tx"), "link"), Bus="emitters"),
    E1=dict(Block="LibraryA: 5 V Sw, -, 0 V Sw", Jacks=(("LibraryA", "Tx"), "link"), Bus="emitters"),
    RA=dict(Block="LibraryA: 5 V, signal A, 0 V", Jacks=(None, ("LibraryA", "Rx")), Bus="beam A"),
    RB=dict(Block="LibraryB: 5 V, signal B, 0 V", Jacks=(None, ("LibraryB", "Rx")), Bus="beam B"),
)


def BeamSaddleBar(deg, half, z, grow=0.0):
    """A saddle on C's tube as a ("bar", ...) primitive that covers its arc: radially from R0 - grow to R1 + grow."""
    r0, r1 = BeamSaddle["R"][0] - grow, BeamSaddle["R"][1] + grow
    w = 2 * BeamSaddle["R"][1] * math.sin(math.radians(half)) + 2 * grow
    return ("bar", _Polar("C", deg, r0), _Polar("C", deg, r1), w, z[0] - grow, z[1] + grow)


def BeamMountPrims(key, end, grow=0.0, growUp=None):
    """The mount of one beam end as keep-in primitives, grown by grow (growUp upward, default grow)."""
    up = grow if growUp is None else growUp
    out = []
    for m in BeamMounts[key][end]:
        if m[0] == "arm":
            out.append(("bar", m[1], m[2], m[3] + 2 * grow, m[4][0] - grow, m[4][1] + up))
        elif m[0] in ("box", "tab"):
            out.append(("box", m[1] - grow, m[2] + grow, m[3] - grow, m[4] + grow, m[5] - grow, m[6] + up))
        elif m[0] == "saddle":
            s = BeamSaddleBar(m[1], m[2], m[3], grow)
            out.append(s[:5] + (m[3][1] + up,))
    return out


def BeamKeepAdds(ends):
    """Keep-in primitives for the beam ends in ends, (key, "Rx" or "Tx") pairs: every holder, mount and lead channel,
    holders and mounts grown 0.5 in plan and downward and 0.1 upward (C's holders stand 0.2 under the head's grown
    legs), lead channels BeamLeadW + 1 wide and BeamLeadH + 0.4 tall (on the head plate they start at its top). A lead
    channel stops where the lead enters an existing cable route (C's riser, the D beam route over the cartridge idler
    head) or the library spine's hole."""
    out = []
    for k, end in ends:
        out.append(BeamHolderBar(k, end, 0.5)[:5] + (BeamPlaces[k]["Z"] + BeamHolder["Up"] + 0.1,))
        out += BeamMountPrims(k, end, 0.5, 0.1)
        pts = BeamLeads[k][end]
        for a, b in zip(pts[:-1], pts[1:]):
            if b == pts[-1] and k.startswith("CB") and end == "Rx":
                break                      # the last stretch is inside C's riser route
            if k == "CB1" and end == "Rx" and a[0] >= 248.0:
                break                      # from x 248 it is in the D beam route over the idler head
            h = BeamLeadH / 2 + 0.2
            z0, z1 = min(a[2], b[2]) - h, max(a[2], b[2]) + h
            if z0 < _TabZ[0] < z1 and max(a[2], b[2]) < _TabZ[1]:
                z0 = _TabZ[0]              # a lead on the head plate's top lies on it
            out.append(("bar", (a[0], a[1]), (b[0], b[1]), BeamLeadW + 1.0, z0, z1))
    return out

# ---------------------------------------------------------------------------------------- cable entries
# tools/draw_wiring.py CableEntries, GrommetAt() and PanelWindow() (main d1bb4aa), as the control box interface
# (#276) gives them: 50 mm grommets halfway up their panel's window. Box u (front to back, from the box's front
# face) maps to strip y = BoxY0 + u; the left wall is the strip's x = BoxLeft side. Heights: the upper side
# panels start at z 87.59 (MidF0) and their window runs from v 21.59 to 171.81, so z 109.18 to 259.4, center
# v 96.7 = z 184.29; the lower side panels' window runs from z 21.59 to 87.59, center 54.59.
GrommetHole = 50.0
CableEntries = dict(
    UL=dict(Wall="upper left", U=182.0, Y=Frame["BoxY0"] + 182.0, Z=184.29,
            Carries="the storage beam cables only, 4 at most; the 5 gantry field cables leave through UB (#277)"),
    ULM=dict(Wall="upper left", U=390.0, Y=Frame["BoxY0"] + 390.0, Z=184.29,
             Carries="the worm-stage motor cables U and I only (#276, #277)"),
    UR=dict(Wall="upper right", U=120.0, Y=Frame["BoxY0"] + 120.0, Z=184.29,
            Carries="the 6 gantry and syringe block motor cables X, Y1, Y2, Z, B, C and the gantry PE trunk; the "
                    "status tower leaves through UB (#277)"),
)
# CONFIRMED (control box lead, 2026-11-28, #276): both worm-stage motor cables, U and I, enter through ULM; the
# three beam cables through UL. Since #277 (ADR-0031) the box's left wall carries only UL and ULM: LL is gone (the
# operator panel feeds leave by the front grommet LF, the ODrive feeds by the back grommet LB, the gantry field
# cables by the back grommet UB). tools/draw_wiring.py InterfaceChecks() reads UL, ULM and the motor connector from
# here and fails if the box disagrees.
StorageCableEntry = dict(UMotor="ULM", IMotor="ULM", Beams="UL")
# The motor cables through ULM end in an inline connector on a pigtail of about 300 mm from the grommet, so the box
# lifts out unplugged (#276); the mated pair rests in P-ULM (CableParking below). The beam cables through UL end on
# pluggable terminal blocks inside the box instead (P-UL below).
Pigtail = dict(Length=300.0, MotorConnector="GX16-5",   # pin 5 the shield drain (ADR-0029, #277)
               MotorConnectorEnvelope=(22.0, 60.0),    # diameter, mated length: ASSUMED (storage lead; not read)
               BeamPlug=(10.0, 15.0))                  # about, control box lead (#276)
# Only UL and ULM may open into the strip (control box lead, #276); any other grommet on the box's left wall fails.
StripEntries = ("UL", "ULM")
CloseRouteMin = 6.0                      # revision B (#277): a motor route never comes closer than this to a sensor route
MinRouteSeparation = 50.0                # #276: motor and sensor routes at least 50 mm apart where possible
# Beside the library worm stage the U motor band (y 162..170) runs 6 mm from beam A's drop (x 80..96, from y 176), the
# only part of the sensor route near it since the library beam band moved to y 212..222 (storage lead, 2026-11-28).
# ACCEPTED by the control box lead (#276) with conditions: the beam cable is shielded over that stretch, its shield
# drained at the box end only, to a PE terminal (USLKG 5) at the field rail's end by UL, never to 0V-S or the shield
# bar; the U motor cable is shielded and drained at its driver; no 90 deg crossing; and the stretch where the routes
# are under 42 mm apart is under 150 mm long (the generator measures it along the U motor cable's path: section 6).
# Revision C (#300): that stretch is gone. The U motor band moves to y 100..112 and the library beam cables leave the
# spine foot's +x face (CloseRouteStretch); the shielding and drain conditions stay for both cables.
# Hand paths (storage lead, 2026-11-28): a 100 x 100 mm hand-and-forearm section (ASSUMED, not from a standard), from
# above with the gantry parked clear and the towers off (a lift-out service step), clear of every fixed storage part
# and of the towers' moving parts at any travel position (carriage B stays at x <= 153.5 and carriage C at y <= 318.7).
# Findings (storage lead, 2026-11-28): the strip's front is closed in practice (the towers' front drive zones leave
# only x 1..74 and x 236..258 free at the front edge up to the 337 ceiling), so operator loading and service in the
# strip is from above, with the towers off where needed. No gantry cable path fits through the storage strip (a band
# stacked on the beam channel was rejected): the gantry cables route outside the strip (control box lead).
AccessPaths = {
    "P-ULM": ("box", 156.0, 256.0, 340.0, 440.0, 215.0, 500.0),
}
HandSection = 100.0
# The box slides out forward along y with its left side panel's screw heads at strip x 258.525 (control box lead,
# #276): every storage part stays at least 1 mm inside that line over the whole slide (checked).
BoxSlideClear = 1.0
# Revision B (#282; control box lead via the storage lead, 2026-11-28): the box's lift-out wants LiftMargin (5 mm,
# tools/draw_wiring.py GantryChecks()) at its left panel's screw heads over the whole slide, so in the band the raised
# box sweeps, from its lifted bottom to its lifted top (feet 12.954 + lift 25, box top heads 300.529 + lift; until
# #421 no feet and lift 37.954, the same band), rigid parts (tubes,
# risers, brackets, spines, the tie) stay at x <= RigidX and flexible routes and clipped cables at x <= FlexX. This
# replaces BoxSlideClear (1.0 mm, x <= 257.525) in that band; below and above it BoxSlideClear still holds.
# FloorZ1: the raised box's bottom (Z0) less LiftMargin; below it the strip may use x up to BoxSlideClear (the floor
# connector and the beam plug stow, z <= 30, control box lead 2026-11-28). The checks use FloorZ1..Z1 as the band.
# #421: derived from the feet and the lift; the band is where it was before the feet (asserted).
SlideBand = dict(Z0=Frame["FootH"] + Frame["BoxLift"], Z1=Frame["BoxTopHeads"] + Frame["BoxLift"],
                 FloorZ1=Frame["FootH"] + Frame["BoxLift"] - 5.0, RigidX=253.5, FlexX=256.5)  # 5: LiftMargin
assert all(abs(SlideBand[k] - v) < 1e-6 for k, v in (("Z0", 37.954), ("Z1", 325.529), ("FloorZ1", 32.954))), \
    "SlideBand moved: %r" % (SlideBand,)
# Flexible routes inside the slide band (control box lead's conditions): tied flat to a rigid part at least every
# 100 mm; no free loops; no clip heads or tie tails pointing toward the box, and tails cut flush.
RouteRule = ("a cable inside the slide band (x > RigidX) is tied flat to a rigid part at least every 100 mm, has no free "
             "loops, and has no clip head or tie tail pointing toward the box; tails are cut flush")
RouteTieMax = 100.0
# Edge protection (control box lead): a grommet or edge trim wherever a cable passes a hole or a tube end. Size
# ASSUMED until chosen: a 1.5 mm edge trim; every such hole is drawn with that much room all round.
EdgeTrim = 1.5
# Bonding (ADR-0009, control box lead): the cartridge spine and the StorageTie each get their own PE home-run lead to
# the gantry's ground bar, on a PE stud or tapped hole on each (the library spine gets one too); cable drains stay
# bonded at the box end only.
PeRule = "cartridge spine, StorageTie and library spine: one PE home-run lead each to the gantry's ground bar (ADR-0009)"
# Revision B: the library beam cables leave the library spine's foot at x 76..88, y 205.1..212, 35.1 mm from the U
# motor band; beam A's drop at y 176 is gone.
# Revision C (#300): the library carriages sweep x 52..148, y 160..222 down to z 2 (pad low 118.123), so the U motor
# band leaves it for y 100..112 (south of the library worm stage, under column A) and the library beam cables leave the
# spine foot's +x face and run east under the drive pulley (y 181.5..197). The U motor route's boxes are then 59.0 mm from
# the sensor route at the closest (its duct to the beam band's west end), and the U motor cable no longer runs beside a sensor cable; the near-length rule stays, enforced on every
# motor route piece (build_stowage_interface.py section 6).
CloseRouteStretch = dict(X=None, Y=None, Gap=None, MaxNearLength=150.0, NearGap=42.0,
                         Shield="beam and motor cables shielded; drains at the box end only, the beam drains to a PE "
                                "terminal (USLKG 5) at the field rail's end by UL; never to 0V-S or the shield bar")

# ------------------------------------------------------------------------------------- box lid rule
# #276 and ADR-0015 (lift revised by #350): during a lift-out the box rises 25 under the front middle member
# (underside z 335), which leaves 9.47 mm over the top panel's M5 heads (z 300.529, on the feet).
# Anything taller on the lid comes off without tools,
# sits on hard points through the top panel into the lid ring, and covers none of the top panel's driver vents.
# The towers and the camera mount stand on the lid cross member below.
# Driver vents (tools/draw_wiring.py TopVents(), ADR-0022): 24 slots, 4 wide on an 8 pitch, three over each
# TB6600, box x 32..290 (front to back) and box y 158.5..246.5 (from the left wall); in this frame:
TopVents = dict(X=(Frame["StripW"] + 158.5, Frame["StripW"] + 246.5),        # 425.2 .. 513.2
                Y=(Frame["BoxY0"] + 32.0, Frame["BoxY0"] + 290.0))          # 35.175 .. 293.175
# Lid ring (tools/draw_wiring.py: 2020 members under the top panel, on the box's perimeter):
LidRing = dict(Member=20.0,
               LeftX=(Frame["StripW"], Frame["StripW"] + 20.0),             # 266.7 .. 286.7
               RightX=(Frame["StripW"] + Frame["BoxW"] - 20.0, Frame["StripW"] + Frame["BoxW"]),
               FrontY=(Frame["BoxY0"], Frame["BoxY0"] + 20.0),
               BackY=(Frame["BoxY0"] + Frame["BoxDepth"] - 20.0, Frame["BoxY0"] + Frame["BoxDepth"]))
# Lid cross member (control box lead, #276, 2026-11-28): one HFS5-2040 on edge in the lid ring, running front to
# back along box x, its top flush with the lid ring's top (box z BoxH, under the 1/8 in top panel; z FootH + BoxH
# here, #421), 20 wide and 40
# deep, end-tapped M5 into the front and back ring members, no corner brackets; part of the lid module. The towers
# and the camera mount stand on it. The towers stay at strip x 345.0 and the member is centered under them, at box y
# 78.3, band 68.3..88.3 (confirmed by the control box lead, #276, 2026-11-28; #276 first gave box y 86.5, which is
# strip x 353.2 in draw_wiring.py's frame).
LidMemberBoxY = (Axes["T1"][0] - Frame["StripW"] - 10.0, Axes["T1"][0] - Frame["StripW"] + 10.0)
LidMember = dict(Section="HFS5-2040 on edge", X=(Frame["StripW"] + LidMemberBoxY[0], Frame["StripW"] + LidMemberBoxY[1]),
                 Depth=40.0,
                 Y=(Frame["BoxY0"] + 20.0, Frame["BoxY0"] + Frame["BoxDepth"] - 20.0),
                 ZTop=Frame["FootH"] + Frame["BoxH"])
# Hard points (#276): two knurled M5 thumb screws per tower into roll-in T-nuts in the member's top slot, on its
# centerline at +-40 along box x from the tower axis, through the foot and the top panel; they hold a tower down
# against the latch pull only, and a tower comes off by hand. The camera mount uses two on the same centerline.
# This replaces the earlier candidate corner points; the finding that no foot lands on the lid ring is resolved by
# the member (#276).
_Hx = (LidMember["X"][0] + LidMember["X"][1]) / 2
HardPoints = dict(
    T1=[(_Hx, Axes["T1"][1] - 40.0), (_Hx, Axes["T1"][1] + 40.0)],
    T2=[(_Hx, Axes["T2"][1] - 40.0), (_Hx, Axes["T2"][1] + 40.0)],
    # INTERFACE, inside CameraKeepIn (PLACEHOLDER): box x 391.8 and 420.0, the back one 17 mm from the back lid ring
    # member's inner face (box x 437) so a T-nut fits (storage lead, 2026-11-28)
    Camera=[(_Hx, 395.0), (_Hx, Frame["BoxY0"] + 420.0)],
)
# Tower design load (storage lead, head lead and control box lead, 2026-11-28; #276):
TowerLoads = dict(
    NormalN=3.0,             # static: stand and armed mask, the 0.27 kg upper bound below
    # fault: Z (a NEMA 23 on a TB6600, owner) driven into a tower to motor stall, F = 2 pi eta T / p plus Z's moving
    # weight under 30 N. PROVISIONAL at T = 3 N m (the top of the NEMA 23 range, about 0.5 to 3 N m), eta 0.4 and a
    # 5 mm lead: 2 pi x 0.4 x 3 / 0.005 = 1508 N + 30 = 1530 N. At 1.9 N m (an example NEMA 23) it is 980 N; at 3 N m
    # a multi-start trapezoidal screw (eta 0.5 to 0.65) gives about 1900 to 2450 N and a ball screw (eta about 0.9)
    # about 3400 N
    FaultDownN=1530.0,
    # ADDED (#441): the Z float bound over the towers (#446): the Gripper-B ring float trips Z and holds at most this
    # force at trip + FloatBoundTravel of overtravel. The tower members are checked at it (build_belt_elevator.py S2,
    # 110 N); above about 117 N the cartridge idlers' MR105 bearings (C0r 168 N ASSUMED) drop under fs 1.5
    FloatBoundN=110.0, FloatBoundTravel=1.0,
    FloatBoundBasis="#446 float spec, head lead 2026-12-08 (coordinator decision: no tower part changes for the crash "
                    "case)",
    FaultBasis="PROVISIONAL (3 N m, eta 0.4, 5 mm lead); 980 N at 1.9 N m; 1900 to 2450 N for a multi-start "
               "trapezoidal screw and about 3400 N for a ball screw at 3 N m",
    OwnerMeasurements="Z motor's nameplate holding torque; Z driver current; Z screw's type, diameter and starts",
    Up="the latch-magnet pull only (#226): a flat seat cannot be hooked",
    Path="down through the foot onto the top panel over the member's 20 mm top face; the thumb screws carry none of it",
    MemberLimits="#276: the 2040 carries 1530 N at about 68 MPa; limit loads 2480 N at yield and 1650 N with a 1.5 "
                 "factor (A6063-T5), 4620 and 3080 N (A6N01-T5)",
    Note="#274's firmware floor zone over T1 and T2 refuses commanded moves only, so it does not lower the design load",
    # lateral (#276): an XY crash into a tower is held only by the friction of the hand-tight thumb screws in their
    # roll-in T-nuts, about 100 N per screw (estimated, UNMEASURED); above it the tower slides along the member's slot
    # (box x) as a mechanical fuse: nothing breaks, but the pick pose is lost
    LateralSlipN=100.0,
)
# Operating rules
OperatingRules = [
    "Mounts (#442): nothing screws into the bench. The bars hold both towers to the gantry's lower members by "
    "clamping (their place in y set with a gauge, RegisterY); a sole is never moved with its straps loose and the tower "
    "on it; after any move or a crash, check the towers plumb with the square and re-teach the picks (XY and Z) on the "
    "machine.",
    "After any crash or any unplanned contact with T1 or T2, re-register both towers before the next run (#276: a "
    "tower slides along the lid member's slot above about 100 N per thumb screw, UNMEASURED).",
    "Every pick and place (bare masks, armed masks and cartridges) in the seated ring state only, until the pad "
    "conflicts are settled (storage lead, 2026-11-28; head lead and the Gripper-B designer). Seated means the head stops at ring contact: P = W - 3.8. Raised, the pad "
    "presses a mask's stencil 0.94 mm, and even with the bore fix (#281) it presses the filter 1.52 mm.",
    "Until #281: cartridge and armed-mask picks with Gripper-B are not allowed; the pad would land 3.04 mm on the "
    "body rim even seated (storage lead, 2026-11-28).",
    "While the head works at library column K, pad K is at or below S0 - BarePitch (state rule 1).",
    "While the head is over a payload zone, the payload's top is at or below the zone's top (state rule 2).",
    "While the connectors in P-ULM are unplugged, the head is parked outside y < 382.6 above z 352 (its hand path "
    "crosses the head's crossing plane there).",
    "At a lift-out, the top panel comes off with the towers and the camera, the beam plugs are unplugged inside the box "
    "and the beam cables drawn out through UL; the motor connectors in P-ULM are unplugged and their box-side ends go "
    "back inside through ULM before the box slides (#276).",
    "Revision C (#300): if M119 or a U or I home shows a false trigger on pins 15, 47, 57 or 58 (the beams), the I "
    "motor cable's drop, 7.9 mm from the library beam band, is the first suspect; the fallback is a rigid tie rail at x "
    "<= RigidX. Revision B: if M119 or a U home shows a false trigger on pins 57 or 58 (U's limit inputs), the stretch where the U motor "
    "cable runs beside the library beam cable is the first suspect (#276).",
    "Revision B, at a lift-out: unplug the motor connectors in P-ULM, stow the strip-side halves on the stow point at "
    "the park's -x side (StowPoint, x <= RigidX), push the box-side halves back through ULM (#282, control box lead).",
    "Revision B, at a lift-out: when the beam cables are drawn out through UL, lay their terminal plugs (the library, "
    "C and D beam cables) flat in the beam plug stow (floor, x 240 to 257.525, y 197 to 212, z <= 30) and tie them to "
    "the tie point in the C-side base post, never hanging free; nothing flexible stays past FlexX in the slide band "
    "(#282, control box lead).",
    "After any elevator stall or crash, inspect the worm wheel's teeth (both towers' KHK PG1-50R1), and replace the "
    "wheel if a tooth shows a step or flank wear (owner decision 2026-11-28, Accept, inspect after stall; #282). With "
    "the 30T drives of revision C (#300) the S2 stall is under the wheel's life rating itself, and the rule stays.",
    "Revision D (#387): every beam reads triggered when its beam is broken (BeamWiring Sense). Before the first U or I "
    "move after any wiring work, read each beam's pin (M119 for pin 15; pins 57, 58 and 47 have no reader on main, so "
    "the U and I firmware issue's reader comes first): clear, then triggered with a card in the beam. Then unplug "
    "LibraryA's cable at P-UL: CB1, "
    "CB2 and (since #502) LibraryB must read triggered (all four emitters hang on it) and LibraryA reads clear (its own "
    "receiver is unplugged). A beam that reads clear while blocked has a cut receiver lead or cable, as an open NO switch would: "
    "repair it before the axis moves.",
    "Revision D (#387): every home on a beam (G28 U, and I once its firmware homes on B1) and every C stack reference "
    "starts from the beam seen clear: lower the stack (or drive U away) until the beam reads clear, within one pitch; "
    "if it never clears, stop (a dark emitter or LibraryA's cable unplugged). CB1 and CB2 must agree at every check of "
    "C's stack; if they disagree, stop the cycle. The beams are unmodulated infrared: run them inside the enclosure, "
    "out of direct sunlight.",
    "Revision D (#387, storage lead): LibraryA and LibraryB are single beams, and a cut receiver lead reads clear. Every "
    "stack seek on a library beam stops at the last trip position plus one pitch plus 1 mm; a seek that reaches that "
    "bound without a trip stops the cycle. G28 U runs only with the head parked outside both library columns' plan. The "
    "U firmware issue limits U's homing distance to one column's stroke, not Marlin's 1.5 x travel.",
    "Revision E (#396, storage lead's answer to #393): the native frame is the pad frame (AxisMap), and the soft "
    "endstops stay on for U (0 .. Travel U) and I (0 .. Travel I). The beams find stack tops only: after G28 U the "
    "host sends nA, after G28 A it sends nC, and the RMR count-setting M-code (never G92) sets u = HomeU(nA) or "
    "i = HomeI(nC). The M-code refuses unless that axis homed since the last reset or motor-power loss and has not "
    "moved since, and refuses nA outside 0 .. 43 or nC outside 1 .. 41 (HomeMax: a home needs a free slot); nA = 0 "
    "sets u = EmptyTripU (A's empty pad trips beam A). The host's own counts afterwards go up to its fill limits: "
    "42 masks in all, nA + nB (LibFillMax, revision N), and 41 cartridges in C (CartFillMax, revision L).",
    "Revision E (#396): rule 13's 'seen clear' means clear over a continuous lowering of at least ClearRun (library "
    "and C); a shorter clear reading is a gap between items, and the lowering goes on. Every home and stack reference "
    "starts that way.",
    "Revision E (#396): the host keeps nA, nB, nC and nD across resets; the worm stages are self-locking, so a reset "
    "moves no stack. After a hand load the operator enters the counts. Before trusting a count, the host makes a "
    "bounded move toward beam B, which must trip at u = BeamBTripU(nB) within BeamBCheckTol (1.0); otherwise the "
    "cycle stops for a recount. Run it only with nA + nB <= 42, and never move +U past A's trip to clear B. Revision "
    "N (#494, owner 2026-12-09): the host fills the library with at most LibFillMax (42) masks, so the check always "
    "runs. It catches a wrong sum nA + nB, not a wrong split, so the beams and the seek bound above stay the primary "
    "limit.",
    "Revision E (#396), a fresh C load: with at least one cartridge in C, G28 A and send nC; then lower C to its load "
    "position in the known frame, load by hand up to CartFillMax (41; revision N corrects CartMax, a leftover from "
    "revision L), and enter the new count. No home is needed while the "
    "board stays up.",
    "Revision N (#494, owner 2026-12-09; was revision E's hand procedure for a full A or a full C after a reset or a "
    "motor-power loss): no column is full at a home. The host fills the library with at most LibFillMax (42) masks in "
    "all (nA + nB) and C with at most CartFillMax (41), so nA <= 42 < HomeMax U (43) and nC <= HomeMax I (41): every "
    "G28 U and G28 A has a free slot, and at every home pose within the limit beam B's trip lies 3.67 or more past "
    "u (least with A empty and B at 42; build_stowage_interface.py checks it). If a hand load ever leaves a column past its limit, lift the extra items off by hand and enter the counts "
    "before any home.",
    "Revision E (#396): load every mask with its label ear to the front (the owner's rule of 2026-12-04, #240): "
    "TripBelowPick A and B are computed at that seating (build_belt_elevator.py report, trip offsets).",
    "Revision E (#396, owner 2026-12-05 in #393): a bare G28 does not home the towers; G28 U and G28 A only. The "
    "homing order when named is Z, lid, Y, B, gripper, X, U, A, then C (HomingOrder).",
    "After any Z crash at a tower (#441; storage lead, 2026-12-07): before the tower moves again, support carriage A by "
    "hand or lower it to its stop (a sheared wheel pin frees the shaft, and the heavier side runs down), then check "
    "the wheel pin, the shaft at the pin (twist, an oval hole), the wheel's teeth, the housing's left wall and rib "
    "(the worm's thrust), the 15-31 seats (the 608 carriers' 4.0 ligament over each seat, which an unbounded Z "
    "stall bends past yield: build_belt_elevator.py, Bearing seat ligaments; #473) and the library sole around its "
    "carriage hole (a crack at the east ligament: 1.48 to MIC-6's yield at a crash, #473). An unbounded Z stall (FaultDownN) puts about 14.6 N.m on the wheel, past the pin's 10.7; a "
    "spare wheel and a spare shaft length are kept (docs/storage/ASSEMBLY.md has the swap).",
    "Any library worm stage service (inspection, pin, wheel) first unloads column A and lifts cage A (rods and "
    "rings) off as one unit (#441). The upper housing half sits 2.0 under the cage's base ring and needs 9.5 to clear "
    "its 626s. Revision M (#482): the cage mounts are designed: undo the cage's thumb screw at the fin socket and take "
    "the cage: "
    "lift it straight up about 336, until its lowest point, the peg's tip, is 1.0 over the front top member (h 421; the check sweeps it there), then carry it out forward over that member through the open F-STO flap, with the gantry parked at Y_MIN (rear), the head moved in X off the library and at Z0, and the X beam's front face behind the cage's back edge + 1.0 (that face's y at Y_MIN is owed: the interface's gantry zone, GantryTallTop, is ASSUMED, and no ParkPosition is set). A freed cage cannot go sideways: the top members, the side 2040s and C's legs box it in; nothing is taken apart and nothing screws into the bench (docs/storage/ASSEMBLY.md, Library cages).",
    "Revision M (#482, C14): the library idler's open +x side has a printed cover (15-105) and the cartridge's C-side "
    "top idler a shield on its -x face (15-106). The D-side top idler and the top span between the two are not "
    "guarded (the head's D work volume comes down to 332.7 beside it, and C1's beam lead runs 1.9 over the span): "
    "keep hands off the cartridge tower's top while it runs.",
    "Revision L (#475): D is a lift-out magazine; C has the same ledges and seat but stays seated while CB2's "
    "receiver is on its tube (no chord with both ends on fixed parts fits yet), so C is refilled by the handful "
    "method. The host fills C with at most CartFillMax (41) cartridges; D carries a fixed riser (a third 15-46 screwed "
    "with its pad), so an empty D magazine's first landing is its rim. A D swap runs with the head parked at the back "
    "right (machine X >= 724, Y at its rear end) and D's pad at its lowest (C empty): lift D straight out (its stack "
    "rides its ledges), seat an empty D (notch over the tongue), then refill C by hand, G28 A, M758 A<nC> and M757.",
    "Revision R (#502), a hard precondition (storage lead, 2026-12-09): the library beams' pull-ups sit on their "
    "junction boards at L-J, so a receiver-side break (the element's lead, a 0.1 in joint, a PH plug pulled) reads "
    "clear, not broken (BeamWiring SenseGap), and a home on it drives the column into its top stop and loads its worm "
    "wheel (rule 11's inspection). L-J's library beam wiring is not connected to the Mega until #504's firmware (the "
    "emitter-off self-test in rmr_towers::home(), which refuses a home unless every beam reads broken with the emitters "
    "off) is flashed. Until then the library beams stay on #483's wiring, or the U tower is not homed. After any plug "
    "work at L-J or P-UL, the commissioning check (not the safeguard): block each beam by hand in turn and read M757: "
    "that beam's key (A, B, C1, C2) reads 1 and every other key 0; unblock it and all read 0 (a swapped A and B "
    "receiver plug fails it).",
]
# The cartridge body's bore against the pad: the bore must be at least the pad's r 40 plus 0.5. The owner's fix
# (2026-11-28) is a bore of r 41 (SleeveID 82), issue #281, after this interface merges; the pad stays at r 40.
PadBore = dict(PadR=40.0, MinR=40.5, FixR=41.0, FixIssue=281)
# ADDED (#475, revision L): the host never fills C past CartFillMax, so D (with its riser, one pitch) always takes
# a whole C batch; CartMax and every travel and firmware constant stay
CartFillMax = Counts["CartMax"] - 1                                          # 41
# ADDED (#494, revision N, owner 2026-12-09): the host never fills the library past LibFillMax masks in all
# (nA + nB), so the beam B check always runs (BeamBCheckMaxSum) and every G28 U has a free slot (HomeMax U); LibMax 44
# (the capacity every part is sized for), every travel and every firmware constant (M758 U 0..43) stay
LibFillMax = Counts["LibMax"] - 2                                            # 42
# Interface conflicts, open with the head lead (#274) and the Gripper-B designer:
PadConflicts = [
    dict(What="bare mask picks in the raised ring state: the pad hangs 0.44 under the mask's bottom and presses its "
              "stencil 0.94 mm (rim 0.5 thick)",
         Interim="seated-only picks (OperatingRules)"),
    dict(What="the pad (r 40) is wider than the cartridge body's bore (r 39.0, build_filter_cartridge.py SleeveID 78.0, "
              "'proven bore'): at every cartridge and armed-mask pose the pad lands on the body's rim (0.762 under the "
              "ring face, compressing 3.04 seated, 5.14 raised) and, raised, reaches the filter",
         Fixes="closes with #281: bore r 41 (SleeveID 82 in tools/build_filter_cartridge.py), 1 mm radial clearance "
               "to the pad, which stays at r 40 (owner, 2026-11-28). The minimum is r 40.5 (PadBore). It leaves the "
               # that file is CAD/90_superseded/90_filter_sandwich/90-00_Filter_sandwich_v02.FCStd now
               "proven FilterSandwich_v20260909 bore of 78. #281 must also move the body's roof notches "
               "(RoofNotchR 40.0..44.2, which the r 41 bore cuts; build_filter_cartridge.py requires 0.8 of wall to "
               "the bore and 1.0 to the plate ID r 46, so they fit only from r 41.8 to about r 44.46). The 1 mm "
               "clearance is under HeadMargin 2, and the head's XY position is UNMEASURED",
         Interim="until #281: cartridge and armed-mask picks with Gripper-B are not allowed; the pad would land "
                 "3.04 mm on the body rim even seated (OperatingRules)"),
    dict(What="with the bore fix above (r 41, #281), the raised pad passes the bore and "
              "presses the filter 1.52 mm at every cartridge and armed-mask pose; seated it clears the filter by 0.58",
         Interim="seated-only cartridge and armed-mask picks, as for bare masks (OperatingRules)"),
]
# Rejected: a central relief in the tower seat under the pad (r 42, 1.94 deep). The mask's stencil lies on the seat
# over it, so the pad reaches the stencil first, and a relief would only let the stencil bow (storage lead, 2026-11-28).
# Prep tower stand (build_mask_stowage.py Stand(): foot 110 square x 6, post 20 square, seat OD 120 x 8 with a
# G90 ring flush in its top; 20 tall on the top panel). Not sized for TowerLoads FaultDownN: open item.
PrepTowerStand = dict(FootW=110.0, FootT=6.0, PostW=20.0, SeatOD=120.0, SeatT=8.0, StandH=20.0,
                      PetgDensity=1.27e-3,     # g/mm^3, ASSUMED (typical PETG datasheet value), solid print as an
                                               # upper bound
                      SteelDensity=7.85e-3)    # g/mm^3

# ------------------------------------------------------------------------------------- head envelope
# Gripper-B (head lead, #274, 2026-11-28). The datum is the pad bottom P, fixed to the head: 117.2 below the head
# top and 390.8 above the table at Z0, so machine Z = 390.8 - P. The ring floats on the kc1 coupling in one of two
# states: raised (ring face R = P + 5.9; 396.7 at Z0) or seated (R = P + 3.8; 394.6 at Z0). Which state applies at
# each pick is the Gripper-B designer's open question; the interface checks both. The radii are measured from the designer's assembly model, published with the designer's OK (2026-11-28).
HeadDatum = dict(PadBottomAtZ0=390.8, HeadTopAbovePad=117.2, RingAbovePad=dict(Raised=5.9, Seated=3.8))
RingStates = ("Raised", "Seated")


def PadForRing(face, state):
    """Pad bottom P when the ring face is at face in the given ring state."""
    return face - HeadDatum["RingAbovePad"][state]


def MachineZ(padBottom):
    return HeadDatum["PadBottomAtZ0"] - padBottom


# Stepped envelope, a full circle per step about the head axis: (name, r, z0, z1, part, frame). frame "pad": z
# relative to the pad bottom P (fixed to the head); frame "ring": z relative to the ring face R (rides on the ring).
# z1 "R" ends the step at the ring face, wherever the ring state puts it. part "inner" acts on the item being worked,
# inside the mask frame's reach; "outer" must clear every fixed part, the worked stack's included. The tiers are the
# head interface's final checked envelope (#278, which the head lead owns). Fixed to the head: pad r 40 (P..R), body
# r 87.7 with the racks extended (P+25.7..67.2), carriages r 60.1 (P+67.2..117.2), then the Z carriage. On the ring:
# legs r 74.2 (R..R+21.9) and the ball pairs r 60.5 (R-1.5..R). The radii are measured from the designer's assembly
# model, published with the designer's OK (2026-11-28).
HeadSteps = [
    # the ball pairs ride on the ring, hanging BallProtrusion under it (build_filter_cartridge.py: r 60.5, 1.5; #278)
    ("Balls", Item["BallR"] + Item["BallD"] / 2, -Item["BallProtrusion"], 0.0, "inner", "ring"),
    # Ecoflex pad, the datum, up to the ring face
    ("Pad", 40.0, 0.0, "R", "inner", "pad"),
    # legs, a full circle, on the ring (sectors: LegSectors, information only)
    ("Legs", 74.2, 0.0, 21.9, "outer", "ring"),
    # body and racks (extended)
    ("Body", 87.7, 25.7, 67.2, "outer", "pad"),
    # carriages, to the head top
    ("Top", 60.1, 67.2, 117.2, "outer", "pad"),
]
# How the checks place the ring: (lowest, highest) ring face above P. "Seated" and "Raised" are the two states, each
# held through a pick. "Union" is #278's union of both, which section 4 passes or fails as the ring-floor union (offline): in the
# head's frame the ring-borne parts take every
# height either state gives them (pad P..P+5.9, balls P+2.3..5.9, legs P+3.8..27.8), with P at its lowest at a work
# pose (W - 5.9), and the ring-borne parts floored at W (RingFloorRule). That is what section 4 passes or fails;
# the two states and the literal union (no floor) are reported as information.
HeadModes = dict(Seated=(3.8, 3.8), Raised=(5.9, 5.9), Union=(3.8, 5.9))
HeadPassFail = "Union"     # the ring-floor union (offline); not the firmware move gate (MoveGateNote)
# Ring floor (storage lead, 2026-11-28): at a work pose the ring rests on the worked item, so its face cannot go
# below the work face W. Every ring-borne part (balls, legs) takes R = max(P + 3.8, W) seated and max(P + 5.9, W)
# raised, over the worked item only. Only where an item rests under the ring at W: at the D eject the held cartridge
# hangs in air (DEject is 15.5 over the landing), so nothing lifts the ring there and the union holds, the carried
# cartridge riding on the ring. On approaches and transits nothing supports the ring either, and the union holds
# unchanged; head-fixed parts (pad, body, carriages, mast) take the union everywhere.
RingFloorAt = ("A", "B", "C", "T1", "T2")
# The firmware move gate (#274) checks only its own obstacle zones and does not model the storage stacks: they are
# pick targets, and the pick program owns their approach. #278's 86 cases show the move gate leaves every storage
# pose open. No margin in section 4 is a move gate number; each is a pick-program clearance checked offline here.
MoveGateNote = ("the firmware move gate (#274) checks only its own obstacle zones and does not model the storage "
                "stacks, which are pick targets whose approach the pick program owns; #278's 86 cases show it leaves "
                "every storage pose open, so these margins are pick-program clearances checked offline, not move gate "
                "numbers")
RingFloorRule = "R = max(P + ring offset, W) for ring-borne parts over the worked item; the item carries the ring"
# Leg sectors, information only and in no check (#274, #278): three legs, about +-8 deg wide, reach r 74.2; elsewhere at
# that height the ring reaches r 65.3. They are at 60, 180 and 300 deg in Gripper-B's CAD frame, which is mounted turned
# 180 deg (owner, 2026-12-03), so at 0, 120 and 240 deg here (#530; the CAD's angles stood here before). Every check uses
# the full circle.
LegSectors = dict(Angles=(0.0, 120.0, 240.0), HalfWidthDeg=8.0, R=74.2, RElsewhere=65.3)
# Above the head: the Z carriage, as build_mask_stowage.py HeadMastR and MastTop (ASSUMED). #278 gives a mast
# placeholder of r 50 from P+117.2 to P+169.2; this one runs from P+117.2 to z 560 at every pose, which is taller and
# so more conservative.
HeadMast = dict(R=50.0, Top=560.0)
HeadMargin = 2.0                         # build_mask_stowage.py HeadMargin: the head is grown by this, radially and
                                         # downward, for every check; a keep-in touching it keeps 2 mm to the head

# ------------------------------------------------------------------------------------ transit faces
# One transit plane for every move (storage lead, 2026-11-28), with its reason. Storage moves are vertical at a stack and straight at a transit
# face between stacks; the tower moves during a transit, and the interface requires every payload top to be
# at or below its zone's top (PayloadZones) whenever the head is over it.
StorageCeiling = 350.0                   # INTERFACE: no storage hardware or payload in the strip rises above this
                                         # (C's top plate face, the highest item); checked against the head's lowest
                                         # point on the crossing plane in both ring states
Transit = dict(
    Cross=dict(Face=360.0, State="Raised", Carry="combo",
               Moves="every storage move, A to B and back included (storage lead, 2026-11-28), crossing toward the "
                     "work area, and empty moves",
               Why="ring face 360.0 in the raised state, pad bottom 354.1, machine Z 36.7 (seated, the ring face at "
                   "the same height is 357.9). It clears StorageCeiling 350 with an armed mask under the ring, seated "
                   "(352.44 nominal, 350.44 grown), and the legs stay 7.9 over C's top cartridge (5.9 grown), so no plan "
                   "constraint is left; one plane for the whole strip, and one number for #274"),
)
# What dropping the 354.0 A to B transit costs (storage lead, 2026-11-28; checked in the generator): each descent
# and ascent at A or B grows from 354.0 - LibFace = 9.672 to 15.672 mm. A triangular Z move of d at a takes
# 2 sqrt(d / a); at Configuration.h's Z acceleration (100 mm/s^2, claude.md) and with the peak speed under Z's
# 50 mm/s, that is 0.622 s against 0.792 s one way, 0.340 s more per descent and ascent. A pile move is a pick at
# one column and a place at the other, so two of them: 0.680 s more per move. The #233 search planner
# (build_mask_stowage.py, which these columns keep the move counts of) gives at most 31 and at worst a mean of
# 10.9 pile moves per layer: 21.1 s and 7.4 s more, against a 475 s window. The window (storage lead, from the
# 2026-11-20 storage study brief, section 2): idle() does not read serial commands during M750 (claude.md, Bench
# findings), so nothing moves during the spin; that leaves the 480 s cure less 5 s for the step in flight at UV-off.
# build_mask_stowage.py's SpinCureSeconds 530 (spin + cure) is wrong for this purpose.
TransitCost = dict(OldFace=354.0, ZAccel=100.0, ZFeed=50.0, MaxMovesPerLayer=31, MeanMovesPerLayer=10.9,
                   WindowSeconds=475.0)
# Revision C (#300): layer time at 44 masks, from the 2026-11-28 v4 capacity study's simulation (docs/storage/v4-capacity/,
# PR #305; rerun for #300): 200 random 32-layer devices, U at 10 mm/s and 50 mm/s^2 (under MaxTowerFeed), the "x column"
# policy. Mean 176 s, p95 375 s, worst 480 s; 1 of 6200 layers over the 475 s window (by 5 s, which delays the next step
# and fails nothing). At 32 masks: p95 280 s, worst 354 s
LayerTime = dict(Masks=44, MeanS=176.0, P95S=374.8, MaxS=479.8, OverWindow="1 of 6200", UFeed=10.0, UAccel=50.0)
# Lowest transit faces that pass, for information (generator section 5): 359.56 for the whole strip under this head
# model (an armed mask under a seated ring over C's top, grown); 352.0 and 357.46 were the A to B and crossing values
# under the earlier ring-face model.


# ------------------------------------------------------------------------------------- mounts (#442)
# Owner, 2026-12-07: "We cannot screw into the bench at this time." Audit #435: the towers stood on narrow bases
# screwed into the bench, with nothing registering them to the gantry. Storage lead's scope (#442) and design v0
# (agreed 2026-12-07 with the storage and control box leads):
#   - two 2020 bars on the bench from the front lower member's inner face to the back one's, each end in a slotted
#     steel angle on the member's inner-face slot (+-1.5 in y for the gap's spread); they are the only free full-length
#     bands at z 0..20 (bar L at x 2..22, left of the library spider legs; bar M at x 174..194, 1.0 off both worm
#     housings);
#   - every tower part that stood on the bench stands on one of two 6061 sole plates (SoleT), and each part that stood
#     at z 0 loses SoleT at its bottom, so nothing moves in z; parts screw on from below (ISO 10642 flush with the
#     sole's bottom), assembled before the sole goes down;
#   - each sole is held to the bars by straps on the bars' top slots (the side slot, at z 10, is only 3.65 over the
#     sole's top: no bracket screw head fits there, builder #442 2026-12-08): an M5 socket head from above through the
#     strap and a spacer, tapped into the sole (review #451 pass: a countersunk screw from below cannot be held while its
#     nut is tightened); the strap's other hole takes an M5 and a T-nut in the bar's top slot (slotted +-1.5 in x), over
#     shim washers equal to that sole's shim, so the strap stays level;
#   - plumb: shims under each sole's corners (steel or brass shim packs, at most ShimMax), set with a square at
#     assembly (storage lead). The shims raise the whole storage frame by the soles' measured rise (SoleRise, at most
#     ShimMax + SoleFlatness): with both soles at one height (SoleLevelTol) every storage-internal margin stands, and the
#     pick program adds the rise to every storage Z, the transit plane included (tower review #451).
# Owed (OWED or PROVISIONAL until the owner reads them; the coordinator relays):
#   M1: the lower members' extrusion and orientation at the strip, and the inner-face slot's height (ASSUMED 2020 on
#       the bench, its inner slot at z 10, as tools/enclosure_interface.py's member top at h 20);
#   M2: the gap between the members' inner faces at the two bars (MemberGap is the strip-centre reading);
#   M3: bench flatness under the four footprints (straightedge and feelers); the shims take up to ShimMax;
#   M4: what is already on the members' inner faces or the bench in the strip, x 0..257.
SoleT = 6.35                             # 6061 .250 (SendCutSend: "+/- .005" tolerance" laser cut; no flatness stated)
SoleFlatness = 0.25                      # ASSUMED, storage lead 2026-12-07, no SCS figure; straightedge on receipt, OWED:
                                         # over each sole's longest dimension, carried as a z error
ShimMax = 1.6                            # INTERFACE (storage lead): the most shim under a sole's corner
# The most a 608 may tilt against its shaft (arcmin): "Single bearings  ~ 2 to 10 minutes of arc" under "Permissible
# misalignment" in SKF's deep groove ball bearing specifications, read through a reseller's copy (coolenbearings.com,
# 2026-12-08; SKF's own page did not render): SECONDARY. The upper value is used: a sole whose bow tilts a drive
# shaft's 608 past it is fly-cut flat there (storage lead, 2026-12-08, #473: the soles are MIC-6 cast plate)
BearingTiltGuide = 10.0
# Level and register (#442; tower review #451, 2026-12-08). The cross-tower margins are small (the head's legs at C to
# the library beam holders 0.10; the transit plane to C's top item 0.44), so both soles are set to one height:
# measured across bar M with a straightedge, their tops within SoleLevelTol of each other after shimming. Column D's
# axis is exactly at the head's front reach (Axes D = ReachFront): the towers are registered in y at their drawn place
# to RegisterY behind it, never in front (a gauge from the front member's inner face at assembly), so D stays inside the
# reach; a spent cartridge then drops at most RegisterY[1] off D's axis, inside its 1.5 radial clearance in the tube
SoleLevelTol = 0.05                      # INTERFACE (storage lead, 2026-12-08): the two soles' tops within this
SoleRiseMax = ShimMax + SoleFlatness     # the most the shims and a bowed sole raise the storage frame (1.85)
HousingUplift = 213.0                    # #441, 2026-12-07: a crash's separating force on a worm housing, up (N)
RegisterY = (0.0, 0.5)                   # INTERFACE (storage lead, 2026-12-08): towers' y registration, drawn place to
                                         # +0.5 behind it
# Receipt (storage lead, 2026-12-08; reversed in #473: MIC-6 primary): both soles are MIC-6 cast plate. On arrival a
# straightedge along each drive shaft line against the receipt limits (the checks' Mounts section); a sole over its
# limit is fly-cut flat in that area on the knee mill (one setup, lightly clamped), staying at least SoleMinT thick.
# The top is the datum for every part on it, the bottom's bow going into the shims. CHANGED (#501): the straps'
# spacers are the stock 14.0 (SpacerL); the shim under each strap's bar end takes up the sole's measured thickness
SoleMinT = 6.0
MemberGap = 461.80                       # MEAS, the owner's tape reading A2 at the strip centre (2026-12-07), relayed by
                                         # the coordinator; PROVISIONAL at the bars (M2). The box-end residuals 3.85..3.90
                                         # give about 460.9 there (enclosure_interface.py). StripD (458.79, ASSUMED) is
                                         # not changed here: the frame's open question
# Sole outlines: unions of plan rectangles (x0, x1, y0, y1), z 0..SoleT; Holes are cut through them. Library: around
# carriage A's lowest sweep (x 95.5..147.5, y 162.12..178.0 at z 2.12: plate A's lower part and bias bar A), 1.0 off.
# Cartridge: notched under the bottom idler block (x 248.5..253.25, y 158..176, z 1..49.85 over its tension travel)
Soles = dict(
    Library=dict(Rects=[(23.0, 173.0, 113.0, 161.0), (23.0, 94.5, 161.0, 222.0), (94.5, 173.0, 179.0, 222.0),
                        (148.5, 173.0, 161.0, 236.0)], Notches=[]),
    Cartridge=dict(Rects=[(195.0, 253.5, 106.0, 202.0), (195.0, 234.0, 80.0, 106.0), (195.0, 234.0, 202.0, 236.0)],
                   Notches=[(247.5, 253.5, 157.0, 177.0)]),    # 1.0 off the block (x 248.5) over its travel
)
# Holes in the soles: (x, y, kind). Kinds: "M3csk", "M4csk", "M5csk" (ISO 10642 from below, countersunk flush with the
# sole's bottom, the mating part tapped); "M3tap" (tapped through the sole, screw from above).
#   carriers (15-31, 15-36): 2 x M4 each through its foot (build_belt_elevator.py PC CarrierFoot: 8 deep, inboard),
#     10 either side of the shaft's line; a carrier's plate stands on a sole edge in each tower
#   worm housings' lower halves (15-29, 15-34): 4 x M3 tapped each, the screws from above through the cavity floor's
#     corners (#441, storage lead 2026-12-08: a wheel swap lifts the lower half off without moving a sole; #442 had
#     them from below into inserts, 6 inside each end face); and 2 x M3 tapped for the studs through both halves'
#     left wall (#441, 4 inside its end face, 4 and 4.5 inside its side faces)
#   cartridge base posts (15-39, 15-40): 1 x M5 each, at the post's centre (two M5 flat heads, 11.2 across, do not fit
#     side by side in the 19.05 post); the base bar's 2 x M5 on top keep it from turning; post 2's clear of its tie holes
#     at y 193.05
#   the bottom idler block's angle (15-59): 2 x M3 tapped, its flat heads from above (#430's pattern)
#   straps: the sole screw of each joint (Joints below), M5 tapped (the screw from above)
#   the spine foot 15-11 through its two ears (#500: one vertical M5 each, from above, tapped in the sole) and the shaft
#     block 15-16 (2 x M4 flat head from below, tapped in its bottom): #427
#   tie bases on a sole (TieBaseOnPlate): 1 x M3 tapped each
SoleHoles = dict(
    # CHANGED (#497, storage lead's ruling (d)): the 608 carriers' holes are M4 tapped (screws from above on the foot):
    # no SendCutSend countersink in a sole's bench face
    Library=[(104.0, 129.0, "M4tap"), (124.0, 129.0, "M4tap"), (104.0, 149.0, "M4tap"), (124.0, 149.0, "M4tap"),
             (88.2, 128.2, "M3tap"), (88.2, 149.8, "M3tap"), (160.8, 128.2, "M3tap"), (160.8, 149.8, "M3tap"),
             (81.0, 122.0, "M3tap"), (81.0, 155.5, "M3tap"),
             (113.0, 189.0, "M3tap"), (163.0, 189.0, "M3tap"),    # CHANGED (#427): the tie bases' M3, HoleX off
             # ADDED (#427): the spine foot's two screws (M5 tapped, from above; its ears since #500) and 15-113 (#497: an M3 and an M4 from above, tapped)
             # CHANGED (#500, revision Q, provisional): the foot's ears' screws (15-81's angles are gone), 7.0 off the
             # foot's faces (11.5)
             (60.4, 174.475, "M5tap"), (60.4, 207.525, "M5tap"), (99.7, 203.765, "M3tap"), (126.35, 212.65, "M4tap")],
    Cartridge=[(206.0, 134.15, "M4tap"), (206.0, 154.15, "M4tap"), (224.5, 134.15, "M4tap"), (224.5, 154.15, "M4tap"),
               (205.2, 118.35, "M3tap"), (225.3, 118.35, "M3tap"), (205.2, 189.25, "M3tap"), (225.3, 189.25, "M3tap"),
               # CHANGED (#497, #461's requote of 15-63 v07: "Hole-to-Edge Bridging", 0.135 in least): the -x
               # hold-down at x 199.8 (was 199.5), 3.50 of web to the edge at 195.0 (moving the edge cut bar M's gap)
               (231.5, 111.15, "M3tap"), (199.8, 111.15, "M3tap"),
               # CHANGED (#497, storage lead's ruling (d)): the posts' M5 come from the base bar's top, tapped in
               # the sole, at x 240.75 (was 242.15: the post's tie holes), y 120.2 and 187.2 (the bar's M4s and edges)
               (240.75, 120.2, "M5tap"), (240.75, 187.2, "M5tap"),
               (241.0, 162.0, "M3tap"), (241.0, 172.0, "M3tap"), (223.0, 209.0, "M3tap")],   # (#427: L4's M3)
)
# CHANGED (#497; storage lead 2026-12-09, coordinator ruling on #497): every tower flat head is DIN 7991 (dk max
# HeadD, head height HeadK), and every countersink is drawn with its mouth at HeadD: 6.0 / 8.0 / 10.0, SendCutSend's
# countersink sizes for M3 / M4 / M5. Was ISO 10642 (6.72 / 8.96 / 11.2), whose heads stood 0.4 to 0.6 proud in those
# countersinks. Clearance holes and tap drills ISO 273 medium and ISO 2306; DIN 7991 dk and k from memory of the
# standard's table (ASSUMED until a vendor drawing is read)
ScrewSizes = dict(M3=dict(Clear=3.4, HeadD=6.0, HeadK=1.7, Tap=2.5), M4=dict(Clear=4.5, HeadD=8.0, HeadK=2.3, Tap=3.3),
                  M5=dict(Clear=5.5, HeadD=10.0, HeadK=2.8, Tap=4.2))
SoleWebMin = 2.0                         # INTERFACE: the least web from a hole (its countersink) to another or an edge
# Bars: 2020 (Misumi HFS5-2020 or equal, ASSUMED: slot 6.2, centred on each face), cut MemberGap - 2 EndGap long
StorageBars = dict(Profile="2020", W=20.0, H=20.0, SlotZ=10.0, SlotW=6.2,
                   X=dict(L=(2.0, 22.0), M=(174.0, 194.0)), EndGap=1.0)
StorageBars["Y"] = (StorageBars["EndGap"], MemberGap - StorageBars["EndGap"])
# End angles: steel angle 3/4 x 3/4 x 1/8 in (stock size ASSUMED, not read), cut H tall, in the corner between the bar's
# side face and the member's inner face: one leg on each, a hole in each leg at HoleFromCorner and z SlotZ; the bar's
# leg slotted +-Slot along y. The bar's leg bolts to a T-nut in the bar's side slot, which slides along the bar, so the
# bar's end gap is free up to where that T-nut still lies inside the bar (TNutL, ASSUMED); the bars hold the towers to
# the gantry by clamping, and their place in y is set with a gauge (RegisterY), not by a feature. Side: bar L's angles
# on its +x face, bar M's on its -x face (clear of #390's crossing at
# x 236..253.5; storage and control box leads 2026-12-07); the same side at the front member
# CHANGED (#498, CS6a.3, coordinator's ruling 2026-12-09): the bars' end angles are cast 2020 corner brackets (EndBracket), four spares of
# the control box frame's kit (TOCLUX, 17 x 20 mm, docs/wiring/bom_frame.csv; 36 spare after the box, the operator
# panel and the tip cap), not cut and drilled steel angle (15-67, gone). The same corner and the same z SlotZ screw
# line, so the bar's height and the straps' spacers do not change. Leg 20 along each face, legs T thick, W wide in z
# (centred on SlotZ), two side walls SideT thick at its z edges (the cast envelope: tools/draw_wiring.py BracketW and
# BracketLegT, tools/build_enclosure_tent.py BracketLeg; T, SideT and the hole place ASSUMED, measure the first
# bracket), one 5.5 hole a leg HoleFromCorner from the inside corner (tools/draw_wiring.py BracketHoleIn). No slot:
# the T-nut in the bar's side slot slides along the bar, so the end gap stays free up to where that T-nut still lies
# inside the bar, as with the angle's slot
EndAngle = dict(Leg=19.05, T=3.175, H=20.0, HoleFromCorner=12.0, Slot=1.5, Side=dict(L=1, M=-1), TNutL=10.0)   # the steel
                                         # angle section, still used by 15-81 and 15-82 (#427)
EndBracket = dict(Leg=20.0, T=3.5, W=17.0, SideT=2.0, HoleFromCorner=10.0, Slot=0.0, Side=dict(L=1, M=-1),
                  TNutL=10.0)
EndBracket["Z"] = (StorageBars["SlotZ"] - EndBracket["W"] / 2, StorageBars["SlotZ"] + EndBracket["W"] / 2)
# Straps on the bars' top slots: (name, bar, (x0, x1, y0, y1), the T-nut's x, [the sole screws' (x, y)]). A strap is
# .135 in CRS (CHANGED, rev H: 1/8 in mild steel before), StrapW wide (laser), on the bar's top (z 20 .. 20 + StrapT); its
# T-nut hole is slotted +-1.5 in
# x; each sole screw passes a spacer (SpacerOD, SoleT .. bar top) between the sole's top and the strap
StrapT, StrapW = 0.135 * IN, 18.0       # CHANGED (rev H, #460): 3.429 (3.175 before). CHANGED (#482, C16): every
                                         # short strap 18 wide (J1 to J4, one part, 15-85; J1 and J2 were 20), the
                                         # bridge J5 20 (its own part)
# CHANGED (#501): a stock spacer bought finished, McMaster 94669A085 (aluminum, 10 OD -0.13/+0.13, 14 long
# -0.13/+0.13, ID 5.3, read 2026-12-09); was 3/8 in OD cut to length in house
SpacerOD = 10.0
# The sole screws stand 24 off the bar's slot (StrapPitch): at bar L the U cable runs on the sole beside the bar's +x face
# (x 22.5..28.5), under the straps (z 20) and inside their spacers (from x 31.24), never over the strap's T-nut screw
StrapPitch = 24.0
SoleJoints = [
    ("J1", "L", (4.0, 44.0, 121.0, 139.0), 12.0, [(36.0, 130.0)]),          # library, front region (#482: 18 wide)
    ("J2", "L", (4.0, 44.0, 201.0, 219.0), 12.0, [(36.0, 210.0)]),          # library, west region (#482: 18 wide)
    ("J3", "M", (152.0, 192.0, 163.0, 181.0), 184.0, [(160.0, 172.0)]),      # library, east wing
    ("J4", "M", (176.0, 216.0, 82.0, 100.0), 184.0, [(208.0, 91.0)]),       # cartridge, front wing
    ("J5", "M", (152.0, 216.0, 216.0, 236.0), 184.0, [(160.0, 226.0), (208.0, 226.0)]),   # bridge: both soles
]
# Edge breaks (control box lead, 2026-12-08): where the U cable climbs onto the library sole (its front edge, y 113) and
# off it (its back edge, y 222) at x UBarLX, the sole's top edge is broken 1 x 45 deg over (x0, x1), so the cable never
# lies on a cut 6061 corner; filed by hand after the laser (SendCutSend cuts, it does not chamfer). The straps' spacers
# come finished (CHANGED, #501: no deburring), and the ties hold the cable against bar L, never pulling it onto a spacer
SoleEdgeBreaks = dict(Library=[(23.0, 34.0, 113.0, 1), (23.0, 34.0, 222.0, -1)], Cartridge=[])   # (x0, x1, y, +1: the
                                         # sole lies at +y of the edge, -1: at -y); 1.0 x 45 deg
SoleEdgeMin = 1.5                        # INTERFACE (storage lead, 2026-12-08): a sole hole's centre at least 1.5 d from
                                         # the sole's edge (d its nominal size)
# CHANGED (#501, revision P): SpacerL is the stock 14.0 (was StorageBars H - SoleT, 13.65, cut to the sole's measured thickness).
# The strap stays level: its bar end stands on shim stock StrapShimNom thick as drawn (14.0 - 13.65), at assembly that
# sole's own shim + (its measured thickness + the spacer's measured length - StorageBars H), to StrapShimTol (the 9301K5 shim stock's
# steps, 0.05 or finer); the strap's bottom is StrapZ0 as drawn
SpacerL = 14.0
StrapShimNom = SpacerL - (StorageBars["H"] - SoleT)
StrapShimTol = 0.05
SpacerLTol = 0.13                        # ADDED (#501, review): 94669A085's length tolerance, -0.13/+0.13 (read)
StrapZ0 = StorageBars["H"] + StrapShimNom


def SoleOf(x, y):
    """The sole ("Library" or "Cartridge") whose outline holds the plan point (x, y), or None."""
    for nm_, s_ in Soles.items():
        inR = any(r[0] <= x <= r[1] and r[2] <= y <= r[3] for r in s_["Rects"])
        inN = any(r[0] <= x <= r[1] and r[2] <= y <= r[3] for r in s_["Notches"])
        if inR and not inN:
            return nm_
    return None


def MountBoxes():
    """("box", ...) primitives of the bars, the end brackets, the straps and the spacers (the StorageMounts keep-in)."""
    b, a = StorageBars, EndBracket
    out = []
    for k, (x0, x1) in b["X"].items():
        out.append(("box", x0, x1, b["Y"][0], b["Y"][1], 0.0, b["H"]))
        s = a["Side"][k]
        ax = (x1, x1 + a["Leg"]) if s > 0 else (x0 - a["Leg"], x0)
        out.append(("box", ax[0], ax[1], 0.0, a["Leg"], a["Z"][0], a["Z"][1]))      # CHANGED (#498): the brackets
        out.append(("box", ax[0], ax[1], MemberGap - a["Leg"], MemberGap, a["Z"][0], a["Z"][1]))
    for nm_, bar_, (x0, x1, y0, y1), tx_, screws_ in SoleJoints:
        out.append(("box", x0, x1, y0, y1, b["H"], StrapZ0 + StrapT))    # CHANGED (#501): the shims under it
        for sx_, sy_ in screws_:
            out.append(("cyl", sx_, sy_, SpacerOD / 2, SoleT, SoleT + SpacerL))
    return out


def SoleBoxes(name, z1=None):
    """("box", ...) primitives of a sole's outline (its notches left out of the keep-in: nothing else may use them)."""
    return [("box", r[0], r[1], r[2], r[3], 0.0, SoleT if z1 is None else z1) for r in Soles[name]["Rects"]]

# ------------------------------------------------------------------------------------- keep-ins
# A keep-in's Group is its owner's name (its own Name if absent); AllowHead lists head volumes that may share
# its volume under its Rule, a state rule the towers' controller must keep.
# Primitives (all in the frame above):
#   ("box", x0, x1, y0, y1, z0, z1)
#   ("cyl", x, y, r, z0, z1)
#   ("cylclip", x, y, r, z0, z1, x0, x1): a cylinder cut to x0 <= x <= x1
#   ("bar", (xa, ya), (xb, yb), w, z0, z1): a straight bar of width w between two plan points
# A keep-in is the union of its Adds, less every keep-in named in Cuts (taken in this list's order, so
# Cuts may only name keep-ins listed earlier). Hardware of an owner stays inside its keep-in at every
# state of its travel; its payload (the masks or cartridges it holds) stays inside its PayloadZones.
# Each box was drawn around tools/build_belt_elevator.py's parts over their whole travel (13 states) with
# about 1 mm or more of margin where the neighbors allow it; tools/build_stowage_interface.py lists every
# belt-model part that leaves its owner's keep-in.
_A, _B, _C, _D = Axes["A"], Axes["B"], Axes["C"], Axes["D"]
# The library cage's top ring (L-E reference) as three segments inside r 66 (storage lead, 2026-11-28, from the S3
# brief, which gives 2.39 mm to D): the merged #272 model's full ring (r 60..72) reaches x -4.5 and clashes with D's
# tube. The belt model must change: its part issue does it, not this interface.
LibraryCageTopRing = dict(Form="three segments", OuterR=66.0, Z=(332.5, 337.0))
# Revision M (#482): the cages are built (build_belt_elevator.py CG): the top ring is one C-shaped part, r 59.5..69,
# open over each lobe ear inside r 67.5 and over the label ear at 270, bridged outside the lobe ears from r 67.5 to 69
# (1.5 short of D's tube at A's 0 deg: LibColXMax), cut at x 1.5 and 1.0 under the head plate's edge
LibraryCageTopRing.update(Form="one C ring, bridged over the lobe ears", OuterR=69.0)
LibColR = 80.0                           # riser center r 74 (LibRiserR), its 8 x 8 section reaches r 79.66; cage ring r 72
LibColXMax = 136.5                       # INTERFACE: between library stack zone A (x 134.0) and D's tube (x 138.0)
CartColR = 58.5                          # tube r 58 (TubeBore 112 / 2 + TubeWall 2) + 0.5
LowFloorTop = 97.0                       # both worm stages end at z 95.0 (Hz); 2 mm over them
# Revision C (#300): the library pads go down to 118.123, so the pad arms (6.35 x 30 under the pad) reach z 75.4 and
# the library column keep-ins start at LibColZ0, beside the worm stage (x 69..75.35, 1.65 off its housing) and over it;
# the cage spiders (reference, L-E) sit at z 97..102, a ring r 45..65.5 gapped at each pad arm, on three 10 mm square
# legs at r 55 (the revision B posts on the column axes stood where the pad arms now pass)
LibColZ0 = 74.0
LibSpider = dict(Z=(97.0, 102.0), R=(45.0, 65.5), GapDeg=25.0, LegR=55.0, LegW=10.0,
                 LegDeg=dict(A=(120.0, 240.0, 330.0), B=(30.0, 120.0, 240.0)))


def SpiderLegXY(key):
    """Plan centres of a library column's three spider legs."""
    cx, cy = Axes[key]
    return [(cx + LibSpider["LegR"] * math.cos(math.radians(a)), cy + LibSpider["LegR"] * math.sin(math.radians(a)))
            for a in LibSpider["LegDeg"][key]]
# Revision B (#282): the shared belt towers (one loop per pair, ADR-0024). Library: a spine between A and B
# (LibrarySpine). Cartridge: a hollow steel spine in the +x wedge between C and D (CartridgeSpine), its base under the
# tubes (they start at z 140), and the turned worm stage under the tubes (CartridgeDrive). StorageTie: a 2 mm steel
# bar on edge through the gap between C's and D's keep-ins (0.5 mm to each, 1.0 mm to each real tube at x 196), from an
# arm of the library head plate to the cartridge spine. Every v1 loop, bracket, riser and shaft box is released.
LibSpineY = (160.0, 222.0)               # between A's and B's column keep-ins; revision C: the whole band below z 30 too
LibSpineFootY = (171.0, 211.0)           # revision B's band below z 30 (U band <= 170, beam band >= 212); not used in C
LibSpineX = (46.0, 148.0)                # the corner (148, 180) is 0.14 off C's keep-in (r 58.5), the parts there keep
                                         # >= 1.1 (BiasBarA); above y 180 the box stops at x 137
# CartSpine: next to C's riser (x >= 249.5) its +y edge is carriage C's plate (y 175.97) plus 1.0 (storage lead:
# trim rather than an overlap with the riser); further -x it runs to y 183, where carriage C's web crosses to C's tube
# ADDED (#475, revision L): the magazine seat (15-89, 15-97), owned with the cartridge tower: a cup round each tube's
# foot (r 61 from 10.5 under the foot to 45.5 over it), the legs on bar M, the bridge on the spine's -x face, and the lug
# for C's riser tie L7 (tools/build_belt_elevator.py MG)
MagFootZ = dict(C=145.1, D=round(Travel["DPadMin"] + 4.76 - 0.6 - 3.0, 3))    # build_belt_elevator.py P TubeZ0
MagazineKeep = [
    ("cylclip", Axes["C"][0], Axes["C"][1], 61.0, MagFootZ["C"] - 10.5, MagFootZ["C"] + 45.5,
     Axes["C"][0] - CartColR - 1.0, SlideBand["RigidX"]),
    ("cylclip", Axes["D"][0], Axes["D"][1], 61.0, MagFootZ["D"] - 10.5, MagFootZ["D"] + 45.5,
     Axes["D"][0] - CartColR - 1.0, SlideBand["RigidX"]),
    ("box", 176.5, 191.5, 271.5, 310.5, 20.0, MagFootZ["C"] + 20.5),
    ("box", 176.5, 191.5, 0.5, 35.5, 20.0, MagFootZ["D"] + 20.5),
    # ADDED (reviewer's delta 2026-12-09): each seat switch's boss, pocket and body corners (r 61.23) at the leg
    ("box", 176.5, 194.5, 268.5, 280.0, MagFootZ["C"] - 15.5, MagFootZ["C"]),
    ("box", 176.5, 194.5, 27.5, 39.0, MagFootZ["D"] - 15.5, MagFootZ["D"]),
    ("box", 213.5, 234.45, 146.0, 161.5, 149.5, 180.5),
    ("box", 244.5, 250.0, 178.0, 192.5, 134.6, 190.5),
]
CartSpine = dict(X=(234.45, 253.5), Y=(125.0, 183.0), YRiser=177.0, Z=(96.0, 346.5), SaddleX0=235.75,
                 BaseY=(110.0, 197.0), BaseZ1=70.0, BaseX1Riser=249.5)
CartDrive = dict(X=(194.75, 235.75), Y=(106.0, 202.0), Z1=LowFloorTop)   # revision C: housing y 107.15..201.45
                                                                          # (B: 114..211, the wheel at y 153.69)
TieKeep = dict(X=(138.0, 234.45), Y=(152.69, 154.69), Z=(300.0, 337.0))
# ADDED (#458, storage lead 2026-12-08): the StorageTie's end joints. The tie stays a flat laser part and is screwed
# face to face to one side bracket at each end (friction joints): at -x a 6061 flat bar under the head plate's arm
# (15-88), at +x a machined 6061 block on the cartridge spine's -x face (15-87). TieKeep grows only by these two
# boxes (brackets, the tie's end under the arm, screw heads), owned with the StorageTie; both were unowned or inside the
# LibraryTower keep-in before. N: 2.43 off payload A (measured, its stack and ear),
# 1.12 off carriage A (y >= 162.12); P: 1.33 off C's keep-in and 1.95 off D's at x 224, under the spine's PE lug (moved
# to z 256..268) and over nothing moving (pads C and D pass at x <= 227.74 only at y <= 144.23 or y >= 163.14)
TieJointKeep = dict(N=(119.0, 138.0, 149.5, 161.0, 300.0, 332.09),
                    P=(224.0, 234.45, 147.0, 161.0, 270.0, 318.0))
# CHANGED (#442, storage lead 2026-12-08): 17 west (x 156..190 before), so the post's foot keeps 1.5 to bar M (x 174).
# MODEL ONLY: the post (15-48) and its riser tie post (15-49) are not to be built, #390 removes both; the shift keeps the
# overlap checks honest until #390 deletes them
StowPoint = ("box", 139.0, 173.0, 395.0, 415.0, 0.0, 214.0)   # ASSUMED size: a post and hook, the stowed halves hang
# Connector parks for the pigtails' mated connectors (#276; storage lead, 2026-11-28). The motor cables through ULM
# end in a mated inline connector (lift-out rule); before the box slides out, the unplugged box-side ends go back
# inside through ULM. Mated GX16-5 about 22 across by 60 long, ASSUMED.
# P-ULM (adopted by the storage lead, 2026-11-28): the U and I worm motors' 2 mated GX16-5, on top of the ULM riser
# (which ends at z 215) in the free pocket at the back right; reached from ABOVE through AccessPaths["P-ULM"].
# P-UL: inside the box; no strip volume (control box lead, #276). The library beam cables land on pluggable terminal
# blocks at the field rail's end behind UL; their plugs (about 10 x 15 mm) pass UL's grommet slit. At a lift-out the
# top panel comes off with the towers and the camera, the plugs are unplugged inside, and the cables are drawn out
# through UL into the strip. The strip-side beam cables carry no inline connector at the box.
# Revision B (#282): overlaps between a tower's own boxes are allowed inside its group only: LibrarySpine with A's and
# B's columns (LibraryTower); CartridgeSpine's base and saddle and CartridgeDrive with C's and D's columns
# (CartridgeTower). Section 2 of the checks compares only keep-ins of different owners.
# Cut-order overlaps (other owners): the library worm motor's box lies inside D's column circle below D's tube
# (z 50..97; the tube starts at 140), and CartridgeTower is cut by LibraryTower there; every route cuts the towers it
# crosses (the riser and the floor connector cut C's column floor). A tower part must stay outside the cut volumes.
AllowedInGroupOverlaps = {"LibraryTower": "LibrarySpine and the StorageTie with columns A and B",
                          "CartridgeTower": "CartridgeSpine, its saddle and base, and CartridgeDrive with columns C and D"}
CableParking = dict(
    Motor=("box", 160.0, 257.525, 380.0, 440.0, 215.0, 245.0),
)
# Revision B (#282; storage lead, and the control box lead on #277, 2026-11-28): the I motor cable on the floor. From
# the cartridge worm motor's +y face (y 232.5, x 196.9..239.2, z 51.9..94.2, under C's tube, which starts at z 140)
# it runs along that face at the motor's height to x 253.5, drops to the table at x 250..253.5, and runs north on the
# table to the ULM riser at y 365.9. The first two pieces lie inside C's column keep-in, which this route cuts; the
# floor piece starts at y 237, 0.3 mm outside C's keep-in at (250, 237) (r 58.8 against 58.5, tight, recorded). Its
# top is z 30, under FloorZ1 (32.954), where the box slide allows x <= BoxSlideClear (257.525). Ties (control box
# lead, #277): the first at the end of the motor face run, on the worm stage housing; no mount in the 7.5 mm stretch
# beside C; floor mounts from y 270, where C's keep-in recedes, at most RouteTieMax apart (the first gap is about 85
# mm along the cable: 52 drop + 33 floor). The tie bases are not modelled yet: the v4 builder widens the floor run
# toward -x from y 270, models the screw-down tie bases (top under z 30, into the storage BoM) and adds a tie-spacing
# check along the whole cable path (#282 open item). The route crosses no sensor route; its near length and closest
# approach are measured box-based in the checks (section 6). Pieces: (name, box, axis along which the cable runs: 0
# x, 1 y, 2 z)
# Revision C (#300; routes approved by the control box lead, recorded on #277): the I motor cable's drop comes 7.9 mm
# from the library beam band (y 215), the tightest motor-to-sensor approach in the strip (rule CloseRouteMin 6): TIGHT.
# Its bench step (the I motor at maximum feed and acceleration while M119 is polled; beams A, B, B1 and B2 must stay
# stable) stays in the PR's Testing, with a rigid tie rail at x <= RigidX as the fallback.
# Revision C (#300): the cartridge worm stage's wheel axis moves to y 144.15 for the 30T drive, so the motor's +y face
# is at y 222.95 (revision B: 232.5). The cable drops just past the motor's +x side (x 240..244) instead of at the
# box's edge, onto a tie base on the table, and the floor run is widened toward -x over its whole length (x 236..257.525;
# revision B: 250..257.525), which holds the screw-down tie bases (CableTies) beside the cable. The floor run still
# starts inside C's column, under C's tube (which starts at z 140), and the route cuts that column there.
IMotorRoute = [
    ("motor face run", ("box", 218.0, 244.0, 222.95, 227.45, 52.0, 94.0), 0),  # along the motor's +y face
    ("drop", ("box", 240.0, 244.0, 222.95, 227.45, 0.0, 52.0), 2),             # the drop to the table
    ("floor run", ("box", 236.0, 257.525, 227.45, 365.9, 0.0, 30.0), 1),       # the floor run to the ULM riser
]
# Revision B (control box lead, #277): both storage cable kinds are shielded, each shield drained at the box end only.
# The 42 / 150 / 6 mm near-length rule (CloseRoutes, CloseRouteMin) is the control box lead's judgment, not a
# standard; the bench step in #282's Testing (the I motor at its maximum feed and acceleration while M119 is polled)
# is the real test, with a rigid tie rail at x <= RigidX as the fallback
# ------------------------------------------------------------------------------------- library junction (#502)
# ADDED (#502, revision R; storage lead's rules, 2026-12-09): L-J, the library beams' junction boards (JunctionBoards)
# in a printed PETG tray (15-138) on strap J5's top, under C's magazine seat and west of the cartridge worm motor. A
# free-space probe at all 13 states of both towers found no room beside the spine foot (carriage A sweeps x 55..147.5
# down to z 2.1, carriage B x 55..121.7 down to 12.4; the worm stage and the drive fill the rest), and room here. The
# boards stand on edge in slots west to east (Slots), faces along y, terminal block up; each board's cable is landed at
# the bench, so a board lifts straight out of its slot for service (its screws face the next board). The floor is
# FloorT thick with pockets from below over J5's M5 screws (Pockets: x, y, size along x and y; PocketH deep): each
# head stands on two M5 washers (OD 10), 7.0 tall in all (build_belt_elevator.py MountChecks), so a pocket takes the
# washers with 1.0 round them and the head with 1.0 over it. CHANGED (storage lead, 2026-12-09: no tape, no bond
# credit; plugging pushes the tray 10 to 20 N, and J5's screws must stay reachable): the tray is held by tool-free
# printed hooks over J5's long edges (Hold), out of J5's clamp: two spans in x (Hold X), west of bar M (x 174..194),
# off spacer J51 at the edges, with nothing under J5's heads, and clear of the boards' tie slots and the emitters'
# pigtails (CHANGED, #502 review: one span at x 155..171 walled in E1's and E2's south ties). A rigid hook takes J5's
# north edge; a snap leg, hung from the south tie bar's top so it is long enough to flex, takes its south edge. Fit
# (#502 review: a tilt about the north hook has only about 4 deg of play): set the tray on J5 at the middle of the
# set-down window north of its place (about 1.8), so the north lips pass outside J5's north edge, pull the snap legs'
# feet out (south) about 3.4, lower the tray
# flat, slide it south until the north lips are under J5, and let the snap legs go. Remove: the same in reverse; the
# tray comes off by hand to reach J5's screws. A tie bar
# at each end (TieBarT x TieBarH, tie slots TieSlot wide x tall at each board) takes the PH plugs' and the cables' ties
# within BeamPigtail TieWithin. X0 keeps
# 0.5 off the library tower's keep-in (x <= 137 at y <= 222). The pocket over J5's T-nut screw (x 184) is 16 long:
# its strap hole is slotted +-1.5 in x
LibJunction = dict(X0=137.5, Y0=216.0, Z0=StrapZ0 + StrapT, Rib=1.2, Slot=10.4, RibH=8.0, FloorT=9.0,
                   TieBarT=3.0, TieBarH=10.0, PlugZone=9.0, Slots=("E3", "E2", "E1", "RA", "RB"),
                   # CHANGED (#502 review; storage lead): 14 in y, from y 218.0, so the floor clears the washers
                   # over the whole set-down window of the slide-on fit (build_belt_elevator.py, the hold check)
                   Pockets=[(160.0, 225.0, 12.0, 14.0), (184.0, 225.0, 15.0, 14.0)], PocketH=8.0,
                   TieSlot=(4.0, 2.5), Finger=20.0, FingerH=30.0, Lift=30.0,
                   # the hold: hooks at x X; each lip Lip under J5 (from its edge), LipT thick, LipGap under J5's
                   # bottom; legs LegT thick, the snap leg LegGap off the tray's south face; Release free outside the
                   # snap leg's foot; checked against PlugN (a PH plug's push or pull, storage lead) with PETG's
                   # yield SigmaY and a repeated-snap strain limit StrainMax (both ASSUMED, from memory)
                   # Tol: every printed feature +-Tol (ASSUMED), applied against the design on each limit of the
                   # set-down window (storage lead, 2026-12-09), which must be at least WindowMin wide
                   Hold=dict(X=((158.5, 164.0), (170.0, 173.0)), Lip=1.2, LipT=1.3, LipGap=0.1, LegT=1.0,
                             LegGap=0.5, Release=3.0, PlugN=20.0, SigmaY=50.0, StrainMax=0.015, Tol=0.2,
                             WindowMin=0.5))
_LJ = LibJunction
_LJ["X1"] = _LJ["X0"] + len(_LJ["Slots"]) * (_LJ["Slot"] + _LJ["Rib"]) + _LJ["Rib"]                    # 196.7
_LJ["Y1"] = _LJ["Y0"] + 2 * (_LJ["TieBarT"] + _LJ["PlugZone"]) + BeamPigtail["Board"]["Size"][0]      # 265.3
_LJ["ZF"] = _LJ["Z0"] + _LJ["FloorT"]                                                                   # 32.779
LibJunctionKeep = ("box", _LJ["X0"] - 0.5, _LJ["X1"] + 0.3, _LJ["Y0"] - 2.5, _LJ["Y1"] + 0.7,
                   StorageBars["H"] - 1.5, 51.0)    # z <= 51: 0.85 under the cartridge worm motor (z >= 51.85); down
                                                    # to the hooks' lips under J5 (StorageMounts cuts J5 out of it)


def LibJunctionSlotX(i):
    """The x range of slot i (0 = west) of L-J's tray."""
    x0 = _LJ["X0"] + _LJ["Rib"] + i * (_LJ["Slot"] + _LJ["Rib"])
    return x0, x0 + _LJ["Slot"]


# ------------------------------------------------------------------------------------- cable paths and ties
# Revision C (#300; control box lead's rule, #277: ties every RouteTieMax or less): every storage cable's centreline as a
# polyline, from its anchor at the strip end (the motor body, a drilled exit, a beam) to its grommet in the box's left
# wall (x = StripW - PanelT), with the tie points along it. A stretch inside a closed tube (the library beam cables
# inside the library spine, from the head plate's hole to the foot's channel exit) is a conduit and needs no tie. The
# generator checks the spacing along each path, the drops included (build_stowage_interface.py section 6), and that
# every tie point sits on a modelled part (build_belt_elevator.py). Tie hardware (ASSUMED sizes, not chosen):
#   TieBase: a nylon cable tie mount, 12 x 12 x 6 mm, adhesive-backed with one M3 hole: screwed into a sole, or on the
#            bench on its adhesive (#442: no screws into the bench),
#            for 4.8 mm ties; it stands inside its route keep-in and is in the storage BoM
#   RiserTiePost: (not to be built: #390 removes it) a 12 mm square 1018 steel post on an 8 mm steel foot plate, inside the
#            ULM riser at x 239..251 (x <= RigidX), with tie holes at z 15, 100 and 185; the motor connector park
#            (P-ULM, z 215..245) sits over it
# CHANGED (#427, coordinator 2026-12-08): CHOSEN, printed PETG (15-83; the owner prints the tie bases and clips, #414):
# an M3 hole (Hole) HoleX off the tie point in +x, for a DIN 7984 low head on its top (on a sole), and a tunnel along y
# for the tie (Tunnel: width, bottom, top, its centre's x off the tie point), 1.15 clear of the screw's shank; on the
# bench on double-sided acrylic foam tape (VHB class), with no screw (no screws into the bench). The sole's tapped hole
# is at the tie point + HoleX
TieBase = dict(W=12.0, L=12.0, H=6.0, Screw="M3", Hole=3.4, HoleX=3.0, Tunnel=(5.2, 2.8, 4.3, -2.5))   # a
                                                       # check keeps every base 6 mm off the other kind's route.
                                                       # CHANGED (#442): adhesive-backed with an M3 hole: screwed
                                                       # into a sole (TieBaseOnPlate) or on the bench on its adhesive
RiserTiePost = dict(PostX=(239.0, 251.0), PostY=(387.0, 399.0), Top=200.0, FootY=(381.0, 405.0), FootT=8.0,
                    BoltY=(384.0, 402.0), HoleZ=(15.0, 100.0, 185.0))
_WallX = Frame["StripW"] - Frame["PanelT"]                                   # 263.525: the box's left panel
# tie points: (name, (x, y, z) of the tie, support). Support "base" is a TieBase whose top is under the tie (its centre
# at the point's x, y, on the table, or on the library base plate where z0 is given); anything else names a part of
# build_belt_elevator.py that the tie wraps (the point is on that part's face)
# CHANGED (#442, storage and control box leads 2026-12-07/08): the U cable runs beside bar L's +x face (x 25.5, on the
# bench and the library sole), under the straps J1 and J2 and inside their spacers, tied to T-slot tie mounts in bar
# L's +x side slot (support "BarL", the tie point on the bar's face at z 10); it crosses bar M on its top at y 106 and
# y 432 with a T-slot tie mount in its top slot at each crossing (support "BarM"). U2 of revision C (105, 106) is two
# bench bases (x 128 and 58), so no free length passes 100 with the drops onto bar M; the back channel's centreline
# moves from y 438 to 432, 6.8 clear of the bar end angles. 15 U tie points (13 before)
UBarLX = 26.5                            # INTERFACE (#442): the U cable's centre beside bar L's +x face (22): 1.5 for
                                         # a T-slot tie mount's body, 1.74 to the straps' spacers (from 31.24)
UBackY = 432.0                           # INTERFACE (#442): the U cable's back channel centreline (438 before)
CableTies = dict(
    U=[("U1", (184.0, 106.0, 20.5), "BarM"), ("U2", (128.0, 106.0, 6.0), "base"), ("U3", (58.0, 106.0, 6.0), "base"),
       ("U4", (22.5, 106.0, 10.0), "BarL"), ("U5", (22.5, 196.0, 10.0), "BarL"), ("U6", (22.5, 286.0, 10.0), "BarL"),
       ("U7", (22.5, 376.0, 10.0), "BarL"), ("U8", (22.5, 432.0, 10.0), "BarL"), ("U9", (70.0, 432.0, 6.0), "base"),
       ("U10", (140.0, 432.0, 6.0), "base"), ("U11", (184.0, 432.0, 20.5), "BarM"), ("U12", (250.0, 432.0, 6.0), "base"),
       ("U13", (251.0, 393.2, 15.0), "RiserTiePost"), ("U14", (251.0, 393.2, 100.0), "RiserTiePost"),
       ("U15", (251.0, 393.2, 185.0), "RiserTiePost")],
    I=[("I1", (242.0, 234.0, 6.0), "base"), ("I2", (251.0, 300.0, 6.0), "base"), ("I3", (251.0, 360.0, 6.0), "base"),
       ("I4", (251.0, 372.0, 6.0), "base"), ("I5", (251.0, 391.0, 15.0), "RiserTiePost"),
       ("I6", (251.0, 391.0, 100.0), "RiserTiePost"), ("I7", (251.0, 391.0, 185.0), "RiserTiePost")],
    # CHANGED (#442): L2 and L4 stand on the soles (screwed, M3 tapped in the sole), L3 is a T-slot mount on bar M
    # CHANGED (#502): L1 and L2 now hold the library pigtails (PigtailLib, the emitters' branch to L-J's south side,
    # LJP on its south tie bar); the library cables start at L-J (LJS on its south tie bar) and keep L3 on bar M
    PigtailLib=[("L1", (110.0, 189.0, 12.35), "base"), ("L2", (160.0, 189.0, 12.35), "base"),
                ("LJP", (167.1, 217.5, _LJ["ZF"] + _LJ["TieBarH"]), "JunctionTrayLib")],
    BeamLib=[("LJS", (176.0, 217.5, _LJ["ZF"] + _LJ["TieBarH"]), "JunctionTrayLib"),
             ("L3", (187.0, 199.0, 20.5), "BarM"), ("L4", (220.0, 209.0, 12.35), "base"),
             ("L5", (250.0, 209.0, 6.0), "base"), ("L6", (248.5, 182.5, 45.0), "BasePostCD2"),
             ("L7", (250.5, 182.5, 140.0), "MagazineSeatCBack")],      # CHANGED (#475): under C's new tube foot
    BeamCD=[("D1", (251.25, 150.0, 341.0), "IdlerHeadCD"), ("D2", (248.13, 188.26, 320.0), "TubeC"),
            ("D3", (248.13, 188.26, 230.0), "TubeC")],
)
TieBaseOnPlate = {"L1": 6.35, "L2": 6.35, "L4": 6.35}   # CHANGED (#442): bases on a sole plate (z0), screwed into it
                                        # (M3 tapped in the sole); every other base stands on the bench on its adhesive
                                        # pad (owner 2026-12-07: no screws into the bench)
TieSupportReach = 10.0                  # a tie on C's tube uses a clip with a standoff up to this (ASSUMED): C's riser
                                        # runs 5.1 to 8.9 mm off the tube's surface at y 177..188 (the cables at x 251).
# Clips on C's tube stand on its wall at -26 deg from C's axis (x 248.13, y 188.26), above the edge of the slot for C's
# web (the slot spans about -51.2..-27.4 deg): 13.3 mm from the web's plane, 8.6 from the web; the generator checks
# that no tie point on a tube lies in its slot
TieTubeSlotMargin = 1.0                 # a tube tie point at least this outside the slot's edge
CablePaths = dict(
    # CHANGED (#442): onto bar M's top (z 23: the bar's top 20 + the cable's r 3), down to the bench, west to bar L's +x
    # face, north beside it (x 25.5, z 9.5: on the library sole's top 6.35 + r 3 where it lies on the sole), east along
    # the back channel and over bar M again at y 432
    U=dict(Entry="ULM", Anchor="the library worm motor's cable exit, south face",
           Points=[(182.0, 114.85, 73.0), (182.0, 106.0, 73.0), (182.0, 106.0, 23.0), (172.0, 106.0, 23.0),
                   (166.0, 106.0, 9.0), (UBarLX, 106.0, 9.0), (UBarLX, 106.0, 9.5),
                   (UBarLX, UBackY, 9.5), (30.0, UBackY, 9.0), (170.0, UBackY, 9.0),
                   (174.0, UBackY, 23.0), (194.0, UBackY, 23.0), (198.0, UBackY, 9.0), (253.75, UBackY, 9.0),
                   (253.75, 393.2, 9.0), (253.75, 393.2, 184.3), (_WallX, 393.2, 184.3)], Conduit=[]),
    I=dict(Entry="ULM", Anchor="the cartridge worm motor's cable exit, +y face",
           Points=[(218.0, 225.2, 73.0), (242.0, 225.2, 73.0), (242.0, 225.2, 9.0), (242.0, 234.0, 9.0),
                   (254.0, 234.0, 9.0), (254.0, 391.0, 9.0), (254.0, 391.0, 184.3), (_WallX, 391.0, 184.3)],
           Conduit=[]),
    # ADDED (#502): the library pigtails (2167 lead, 826, 3894) from the head plate's hole down the spine's conduit
    # and along the band to L-J; the polyline is the emitters' branch, to E1's south jack (the receivers' branch, and
    # CB2 Tx's, leave it at x 130 for the tray's west side and its north edge: build_belt_elevator.py PigtailReach).
    # Entry names its end, L-J (no grommet)
    PigtailLib=dict(Entry="L-J",
                    Anchor="the library head plate's hole, where the library-tower elements' leads enter the conduit "
                           "(BeamLeads)",
                    Points=[(72.0, 191.0, 336.85), (72.0, 191.0, 18.0), (91.0, 189.0, 15.0), (130.0, 189.0, 15.0),
                            (160.0, 189.0, 15.0), (167.1, 205.0, 15.0), (167.1, 214.0, _LJ["ZF"] + 11.6),
                            (167.1, 217.5, _LJ["ZF"] + 11.6), (167.1, 223.5, _LJ["ZF"] + 9.0)],     # CHANGED (#502,
                            # #501's strap rise): the points at L-J follow the tray's floor ZF
                    Conduit=[(0, 2)]),
    BeamLib=dict(Entry="UL",
                 Anchor="L-J: LibraryA's cable at E1 and RA, LibraryB's at RB (#502; before, the splice at the library "
                        "head plate's hole, #387)",
                 # CHANGED (#442): on the library sole to bar M (z 15, over the sole's tie bases), along bar M's top
                 # (z 23), onto the cartridge sole's back wing (z 15), then z 10.5 over the cartridge sole at x 251
                 # (its top 6.35 + the cable's r 3.0, OD ASSUMED 6.0, + 1.15; control box lead 2026-12-07)
                 # CHANGED (#502): from L-J's boards over their tops, down past the south tie bar to the band
                 Points=[(176.0, 240.65, _LJ["ZF"] + 20.6), (176.0, 222.0, _LJ["ZF"] + 20.6), (176.0, 217.5, _LJ["ZF"] + 13.0),
                         (176.0, 214.0, _LJ["ZF"] + 7.6),
                         (187.0, 203.0, 23.0), (194.0, 209.0, 23.0), (200.0, 209.0, 15.0), (236.0, 209.0, 15.0),
                         (244.0, 209.0, 10.5), (251.0, 209.0, 10.5), (251.0, 182.5, 10.5), (251.0, 182.5, 184.3),
                         (_WallX, 185.2, 184.3)],
                 Conduit=[]),      # C's riser cable at x 251
    BeamCD=dict(Entry="UL",
                Anchor="D's optional beam (not placed) beside D's rim; C's beam cables start at the riser top, where "
                       "C's receivers' leads splice to them (BeamLeads, #387)",
                Points=[(251.25, 121.0, 343.75), (251.25, 182.5, 343.75), (251.0, 182.5, 343.75),
                        (251.0, 182.5, 184.3), (_WallX, 185.2, 184.3)], Conduit=[]),
)
ShieldRule = ("motor and beam cables shielded; each shield drained at the box end only, never at the strip end "
              "(control box lead, #277)")
CrossingRule = ("where a motor cable crosses a sensor route it crosses at about 90 deg (the two run along different "
                "axes) and never runs along it (control box lead, #277)")
KeepIns = [
    # ADDED (#442): the bars, end angles, straps and spacers, and the two soles, listed first: the cable routes cut them
    # (a cable lies on a sole's or a bar's top), and so do the cartridge column keep-ins, which reach the floor
    dict(Name="StorageMounts", Group="StorageMounts", Owner="storage lead; builder #442",
         Status="#442: two 2020 bars between the lower members (MemberGap %.2f, M2 owed), end angles, straps and "
                "spacers. Rule, PROVISIONAL: this keep-in runs in y from member face to member face (0..MemberGap), "
                "past StripD, the one strip keep-in not clipped to StripUseY; the bars' length comes from the "
                "strip-centre reading until M2 is read at the bars" % MemberGap,
         Adds=MountBoxes(), Cuts=[]),
    dict(Name="LibrarySole", Group="LibraryTower", Owner="storage lead; builder #442",
         Status="#442: the library sole plate (15-13 grown), 6.35 6061", Adds=SoleBoxes("Library"), Cuts=[]),
    dict(Name="CartridgeSole", Group="CartridgeTower", Owner="storage lead; builder #442",
         Status="#442: the cartridge sole plate (15-63), 6.35 6061", Adds=SoleBoxes("Cartridge"), Cuts=[]),
    # Cable routes (#276): motor and sensor routes apart. Each storage cable stays inside its tower's keep-in until
    # it reaches its route. The motor connector park (P-ULM) sits on top of the ULM riser.
    dict(Name="MotorCableRoute", Group="CableRoutes",
         Owner="storage lead in the strip; control box electronics lead at the wall (#276)",
         Status="drawn here from #276's rule (U and I motor cables through ULM); route pending that lead's review",
         Adds=[pc_[1] for pc_ in IMotorRoute] + [
             # Revision B: the riser's part in the slide band stops at FlexX; the I motor cable runs on the floor
             # (IMotorRoute above)
             # U motor cable. Revision C (#300): from the library worm motor's south face (y 114.85) down to a floor
             # band south of the worm stage (its 608 carrier starts at y 118), under column A and D's column (both
             # keep-ins are cut here; D's tube starts at z 133.5 and its web at 96.5), west to the strip's left edge.
             # Revision B ran the band at y 162..170, north of the stage, where the library carriages now sweep
             ("box", 32.0, 189.0, 100.0, 112.0, 0.0, 30.0),
             ("box", 175.0, 189.0, 100.0, 114.5, 30.0, LowFloorTop),     # the drop, 0.35 off the motor's south face
             # duct along the strip's left edge, clear of the library spider legs (x >= 34)
             ("box", 2.0, 32.0, 100.0, 419.0, 0.0, 30.0),
             # back channel on the table behind the library, east to the ULM riser
             ("box", 1.0, 257.525, 419.0, 457.7875, 0.0, 30.0),
             # riser up the box wall to ULM (y 393.2, z 184.3), joining the back channel; the parking volume is its top.
             # Revision B: x <= FlexX inside the slide band
             ("box", 238.0, 257.525, 365.9, 457.7875, 0.0, 32.954),
             ("box", 238.0, 256.5, 365.9, 457.7875, 32.954, 215.0),
         ],
         Cuts=["StorageMounts", "LibrarySole", "CartridgeSole"]),
    dict(Name="StowPoint", Group="CableRoutes",
         Owner="storage lead (the post and hook: part builder of #282); control box lead for the connectors",
         Status="revision B (#282): stow point for the strip-side connector halves at a lift-out; the post (12 mm square on a bolted foot "
                "plate, build_belt_elevator.py SP) fits inside it",
         Adds=[StowPoint],
         Cuts=[]),
    dict(Name="MotorConnectorPark", Group="CableRoutes",
         Owner="storage lead in the strip; control box electronics lead for the connectors (#276)",
         Status="P-ULM; connector sizes ASSUMED",
         Adds=[CableParking["Motor"]],
         Cuts=[]),
    dict(Name="SensorCableRoute", Group="CableRoutes",
         Owner="storage lead in the strip; control box electronics lead at the wall (#276)",
         Status="drawn here from #276's rule (three beam cables through UL); route pending that lead's review",
         Adds=[
             # Revision B (#282). Library beams: inside the library spine tube from its top to its foot.
             # Revision C (#300): the library carriages now run down beside the spine to z 13, so the cables leave a
             # channel in the foot through its +x face (x 91), between the two carriages' blocks, and run east on the
             # base plate and then the table under the drive pulley (its flanges' lowest point is z 27.5), north of
             # carriage A's bias block (y <= 179) and south of the pillow block (y >= 199); past the library motor they
             # turn north and run east under the cartridge worm motor (z >= 51.85), north of its housing (y <= 201.45)
             ("box", 91.0, 130.0, 181.5, 197.0, 6.35, 27.0),
             ("box", 130.0, 194.5, 181.5, 197.0, 0.0, 27.0),
             ("box", 180.0, 194.5, 197.0, 215.0, 0.0, 28.0),
             ("box", 180.0, 250.0, 203.0, 215.0, 0.0, 28.0),
             # the band's east end to C's riser, under the slide band (top z 30, under FloorZ1 32.954)
             ("box", 250.0, 257.525, 188.0, 215.0, 0.0, 30.0),
             # beam plug stow: at a lift-out the library and C beam cables' terminal plugs (about 10 x 15) lie flat here,
             # tied to the tie point in the C-side base post, never hanging free (OperatingRules)
             ("box", 240.0, 257.525, 197.0, 212.0, 0.0, 30.0),
             # C's riser: C's and the library beam cables up C's tube wall into UL (hole y 160.175..210.175,
             # z 159.29..209.29), and D's cable down it from over the idler head; it never holds more than two 5 mm
             # cables side by side at one height (11 wide, 6.5 deep), since each leaves into UL's 50 mm tall hole at its
             # own height. Between carriage C's plate (y <= 175.97, 1.0 mm) and C's column (1.3 mm at (250, 188)).
             # Clip points: the C-side base post and base plate to z 68.85, then C's tube from z 140: 71 mm apart,
             # against RouteTieMax 100
             ("box", 250.0, 256.5, 177.0, 188.0, 0.0, 346.0),
             # D's beam cable: from beside D's rim over the cartridge idler head (tied to its top, z >= 341.5) to the
             # top of C's riser. x >= 249 keeps 1.0 to the 3693N11's +x flange (#430; was 248, 0.75 to the Ooznest
             # idler's) and 2.2 to the head's inner work volume at D (r 56.5), x <= 254.5 keeps 0.8 to T2's swept body,
             # y >= 121 keeps it over D's rim, z <= 346 keeps it under the head's grown ball pairs at a C pick (346.5).
             # The beam's place on D is not designed
             ("box", 249.0, 254.5, 121.0, 177.0, 341.5, 346.0),
             # ADDED (#502): round L-J (LibJunction): the drop between the band and the tray's south edge (pigtails up,
             # cables down; x <= 194.5, clear of the cartridge worm housing at y <= 201.45), the receivers' and CB2 Tx's
             # pigtails up the tray's west side (x 131..137: clear of carriage B, x <= 121.7, and the shaft block, x <=
             # 129; inside the library tower's keep-in only to y 222, which cuts this route) and along its north edge
             # (y to 270.5, 1.5 off C's seat leg), and the cables over the boards' tops, under the cartridge worm motor
             # (z >= 51.85). Not up the tray's east side: there the I motor route would run within 42 mm of a sensor
             # route for over 150 mm (#277's rule)
             ("box", 150.0, 194.5, 197.0, _LJ["Y0"] - 2.5, SoleT, 51.0),
             ("box", 131.0, _LJ["X0"] - 0.5, 197.0, _LJ["Y1"] + 5.2, SoleT, 51.0),
             ("box", _LJ["X0"] - 0.5, _LJ["X1"], _LJ["Y1"] + 0.2, _LJ["Y1"] + 5.2, 23.5, 51.0),
             ("box", 160.0, _LJ["X1"], _LJ["Y0"] - 2.0, 257.0, 51.0, 62.0),
         ],
         Cuts=["StorageMounts", "LibrarySole", "CartridgeSole"]),
    # ADDED (#502, revision R): L-J, the library beams' junction tray and boards (LibJunction)
    dict(Name="BeamJunction", Group="CableRoutes",
         Owner="storage lead for the tray (15-138, on strap J5); control box lead for the boards and their wiring (#502)",
         Status="revision R (#502): the library beams' five junction boards in their tray, found by a free-space probe",
         Adds=[LibJunctionKeep], Cuts=["StorageMounts", "LibrarySole", "CartridgeSole"]),
    dict(Name="LibraryTower", Owner="storage lead; part builder of the belt model migration",
         Status="revision C: from build_belt_elevator.py v20261128-E (#300; revision B: v20261128-D, #282)",
         Adds=[
             # columns A and B: cage, pad and pad arm, from the pad arms' lowest (revision C: LibColZ0; B: the worm
             # stages' top) to the L-E ceiling
             ("cylclip", _A[0], _A[1], LibColR, LibColZ0, Faces["LibCeiling"], 1.0, LibColXMax),
             ("cylclip", _B[0], _B[1], LibColR, LibColZ0, Faces["LibCeiling"], 1.0, LibColXMax),
             # Revision C: the spider legs to the table (revision B: one 20 x 20 post on each column axis)
         ] + [("box", lx - LibSpider["LegW"] / 2 - 1.0, lx + LibSpider["LegW"] / 2 + 1.0,
               ly - LibSpider["LegW"] / 2 - 1.0, ly + LibSpider["LegW"] / 2 + 1.0, 0.0, LibColZ0)
              for k_ in ("A", "B") for lx, ly in SpiderLegXY(k_)] + [
             # Revision B: LibrarySpine, between A and B (spine, fin, rails, carriages, loop, idler, head plate, shaft
             # and its pillow block); its overlaps with A's and B's column keep-ins are inside the LibraryTower group.
             # Revision C: below z 30 it takes the carriages' whole sweep (x 46..148, y 160..222; B: y 171..211, the
             # band between the U motor band and the library beam band)
             ("box", LibSpineX[0], LibSpineX[1], LibSpineY[0], 180.0, 30.0, Faces["LibCeiling"]),
             ("box", LibSpineX[0], 137.0, 180.0, LibSpineY[1], 30.0, Faces["LibCeiling"]),
             ("box", LibSpineX[0], LibSpineX[1], LibSpineY[0], 180.0, 0.0, 30.0),
             ("box", LibSpineX[0], 137.0, 180.0, LibSpineY[1], 0.0, 30.0),
             # worm stage: housing, then motor (17HS08, x 153..194.5, z 51.85..94.15); revision B: the motor box ends at
             # x 194.75, where CartridgeDrive starts
             # CHANGED (#442): to x 173.5 (175 before), 0.5 off the housing (173.0) and bar M (174.0)
             ("box", 75.0, 173.5, 113.0, 162.0, 0.0, LowFloorTop),
             ("box", 151.0, CartDrive["X"][0], 113.0, 159.0, 50.0, LowFloorTop),
             # Revision B: StorageTie (owned here; its +x end meets CartridgeSpine at x 234.45): the head plate's arm
             # (outside A's column keep-in), the bar, and its PE screw near the arm
             ("box", 120.0, 138.0, 150.0, 160.0, 320.0, Faces["LibCeiling"]),     # revision C: the head plate at
                                                                                    # z 332.09..336.85 (B: to 331)
             ("box", TieKeep["X"][0], TieKeep["X"][1], TieKeep["Y"][0], TieKeep["Y"][1], TieKeep["Z"][0], TieKeep["Z"][1]),
             ("box", 138.0, 148.0, 146.0, 161.0, 312.0, 325.0),
             # ADDED (#458): the StorageTie's end joints (TieJointKeep)
             ("box",) + TieJointKeep["N"],
             ("box",) + TieJointKeep["P"],
         ],
         Cuts=["MotorCableRoute", "SensorCableRoute"]),
    # The pad ring and its riser rise above the library ceiling, to S0, when a column is empty. The head's
    # outer steps at that column may share this volume, because of the state rule: whenever the head is at
    # column K's work pose, pad K is at or below S0 - BarePitch (338.866). A pick from K leaves at least one
    # mask in K, and a place onto K sets K's top to S0 - BarePitch first (PA + PB = K), so the rule holds for
    # every library move; tools/build_stowage_interface.py checks it against the belt model.
    dict(Name="LibraryPadRise", Group="LibraryTower", Owner="storage lead; part builder of the belt model migration",
         Status="revision C: from build_belt_elevator.py v20261128-E (the pads up to the pad top)",
         Adds=[("cylclip", _A[0], _A[1], LibColR, Faces["LibCeiling"], Faces["S0"], 1.0, LibColXMax),
               ("cylclip", _B[0], _B[1], LibColR, Faces["LibCeiling"], Faces["S0"], 1.0, LibColXMax)],
         Cuts=[],
         AllowHead=["HeadWorkOuter_A", "HeadWorkOuter_B"],
         Rule="pad K at or below S0 - BarePitch (%.3f) whenever the head is at K" % (Faces["S0"] - Item["BarePitch"])),
    dict(Name="CartridgeTower", Owner="storage lead; part builder of the belt model migration and D bin (#37)",
         Status="revision C: from build_belt_elevator.py v20261128-E (#300; revision B: v20261128-D, #282)",
         Adds=[
             # columns C and D: tube, pad and the arm inside the tube; the tube supports stand inside these. Revision
             # B: cut at x = RigidX, the tubes' slide flats (#282)
             ("cylclip", _C[0], _C[1], CartColR, 0.0, Faces["CRim"] + 1.5, _C[0] - CartColR - 1.0, SlideBand["RigidX"]),
             ("cylclip", _D[0], _D[1], CartColR, 0.0, Faces["DLandTop"] + 0.5, _D[0] - CartColR - 1.0, SlideBand["RigidX"]),
             # Revision M (#482, C14): the shield on the C-side top idler's -x face (15-106), its foot on 15-87's top
             ("box", 226.0, 233.5, 155.6, 161.0, 318.0, 321.0),
             ("box", 232.3, 233.5, 155.6, 167.0, 318.0, 341.0),
             # Revision B: CartridgeSpine (spine, saddle, rails, carriages, webs' roots, idlers, idler head and its PE
             # screw, up to z 347, under C's grown legs at 348), its base under the tubes, and CartridgeDrive (the turned
             # worm stage, shaft and drive pulley, the motor under C's tube)
             ("box", CartSpine["X"][0], CartSpine["BaseX1Riser"], CartSpine["Y"][0], CartSpine["Y"][1],
              CartSpine["Z"][0], CartSpine["Z"][1]),
             ("box", CartSpine["BaseX1Riser"], CartSpine["X"][1], CartSpine["Y"][0], CartSpine["YRiser"],
              CartSpine["Z"][0], CartSpine["Z"][1]),
             ("box", CartSpine["SaddleX0"], CartSpine["BaseX1Riser"], CartSpine["Y"][0], CartSpine["Y"][1],
              CartSpine["BaseZ1"], CartSpine["Z"][0]),
             ("box", CartSpine["BaseX1Riser"], CartSpine["X"][1], CartSpine["Y"][0], CartSpine["YRiser"],
              CartSpine["BaseZ1"], CartSpine["Z"][0]),
             # the spine's PE lug on its -x face. CHANGED (#458): z 256..268 (284..296 before), under the StorageTie's
             # +x bracket (TieJointKeep P from z 270), which takes the face at z 270..318
             ("box", 228.5, CartSpine["X"][0], 148.0, 160.0, 256.0, 268.0),
             ("box", CartSpine["SaddleX0"], CartSpine["X"][1], CartSpine["BaseY"][0], CartSpine["YRiser"], 0.0,
              CartSpine["BaseZ1"]),
             ("box", CartSpine["SaddleX0"], CartSpine["BaseX1Riser"], CartSpine["YRiser"], CartSpine["BaseY"][1], 0.0,
              CartSpine["BaseZ1"]),
             ("box", CartDrive["X"][0], CartDrive["X"][1], CartDrive["Y"][0], CartDrive["Y"][1], 0.0, CartDrive["Z1"]),
         ] + MagazineKeep,
         Cuts=["MotorCableRoute", "SensorCableRoute", "BeamJunction", "LibraryTower", "StorageMounts",
               "LibrarySole"]),     # CHANGED (#502): and L-J
    # #387: the beams' holders, mounts and leads (BeamPlaces, BeamMounts, BeamLeads), owned with their tower
    dict(Name="LibraryBeams", Group="LibraryTower", Owner="storage lead; #387 builder",
         Status="#387: the beam ends on the library tower: both ends of LibraryA and LibraryB (arms on the library head "
                "plate) and the emitters of CB1 and CB2 (standoffs on its wide part)",
         Adds=BeamKeepAdds(BeamEndsOn["LibraryTower"]),
         Cuts=["MotorCableRoute", "SensorCableRoute"]),
    dict(Name="CartridgeBeams", Group="CartridgeTower", Owner="storage lead; #387 builder",
         Status="#387: the beam ends on the cartridge tower: the receivers of CB1 and CB2, on saddles bonded on C's tube",
         Adds=BeamKeepAdds(BeamEndsOn["CartridgeTower"]),
         Cuts=["MotorCableRoute", "SensorCableRoute"]),
    dict(Name="PrepTowers", Owner="storage lead; part builder of the mask stowage migration",
         Status="from build_mask_stowage.py (foot 110 square, seat OD 120, stand 20 on the top panel)",
         Adds=[("box", Axes[k][0] - 61.0, Axes[k][0] + 61.0, Axes[k][1] - 61.0, Axes[k][1] + 61.0,
                Frame["BoxTop"], Faces["TowerSeat"]) for k in ("T1", "T2")],
         Cuts=[]),
    dict(Name="CameraKeepIn", Owner="#240 camera mount study, through the storage lead",
         Status="PLACEHOLDER until the #240 mount study reports",
         # on the box lid behind the towers, outside the head's swept volume (head y <= 293.69 + 88.9 = 382.6) and
         # off the driver vents (y <= 293.2); it sees the towers from behind
         Adds=[("box", 300.0, 390.0, 385.0, 455.0, Frame["BoxTopHeads"], 450.0)],
         Cuts=[]),
]
# Payload zones: where an owner's masks or cartridges can be, over every state. The head works inside the
# payload zone of the stack it is at (and nowhere else). Mask zones use MaskFootprint (three seatings).
PayloadZones = dict(
    A=dict(Owner="LibraryTower", Kind="mask", Z=(Travel["LibPadMin"], Faces["S0"])),
    B=dict(Owner="LibraryTower", Kind="mask", Z=(Travel["LibPadMin"], Faces["S0"])),
    C=dict(Owner="CartridgeTower", Kind="cartridge", Z=(Travel["CPadMin"], Faces["CPick"])),
    D=dict(Owner="CartridgeTower", Kind="cartridge", Z=(Travel["DPadMin"], Faces["DLandTop"])),
    T1=dict(Owner="PrepTowers", Kind="mask", Z=(Faces["TowerSeat"], Faces["TowerPick"])),
    T2=dict(Owner="PrepTowers", Kind="mask", Z=(Faces["TowerSeat"], Faces["TowerPick"])),
)

# Work poses: the head comes down at a stack from the crossing face to its work face, with the latch slide
# where SlideAt says, carrying what it carries there. D's work includes the dropped cartridge's fall from
# DRelease to DLandTop.
WorkPoses = dict(
    A=dict(Face=Faces["LibFace"], Carry="mask", What="library pick and place, any count"),
    B=dict(Face=Faces["LibFace"], Carry="mask", What="library pick and place, any count"),
    C=dict(Face=Faces["CPick"], Carry="cartridge", What="pick the top fresh cartridge"),
    D=dict(Face=Faces["DEject"], Carry="cartridge", What="eject the spent cartridge; it drops 15.5 to the landing"),
    T1=dict(Face=Faces["TowerPick"], Carry="combo", What="place or pick a mask, arm it, strip it, stamp from it"),
    T2=dict(Face=Faces["TowerPick"], Carry="combo", What="as T1"),
)
CrossRegion = dict(XMin=0.0, XMax=Axes["T1"][0])    # INTERFACE: head axis x range of the crossing plane, from the
                                                     # strip's left edge to the towers. West of x 0 (machine X < 350)
                                                     # Y reaches only 150 (claude.md) and the route is the head lead's

# Pairs of solids allowed to share volume, by design. Everything else must not overlap.
#   (HeadWorkOuter_K, Payload_K): the head's outer steps over the stack it works
#   (HeadWorkInner_K, Payload_K) and (HeadWorkInner_K, <owner of K>): the balls, the pad and the carried item
#     act on the stack being worked; that contact is build_filter_cartridge.py's to check
AllowedHeadOverlap = "work volume at stack K with K's payload; inner work volume with K's owner"
