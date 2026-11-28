# The storage towers interface (issue 275): every number the storage generators share, in one place.
#
# Numbers only: this module imports nothing from FreeCAD, so any script, test or notebook can read it.
# tools/build_stowage_interface.py builds the envelope STEP and the check report from it, and checks the
# mask and cartridge numbers below against tools/build_filter_cartridge.py.
#
# Layout adopted by the owner on 2026-11-28 (docs/adr/0023): S3, library columns A and B coupled on a new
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
Version = "v20261128-A"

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
    # ADR-0015: the box comes out by lifting 37.95 (33.0 to 47.4) and sliding forward under the front
    # middle member, whose underside is at z 335 (build_mask_stowage.py BoxLift, MiddleMemberZ)
    BoxLift=37.95,
    MiddleMemberZ=335.0,
    StoragePlanMargin=1.0,               # build_mask_stowage.py PlanMargin and build_belt_elevator.py's 1 mm to
                                         # the box's screw heads: the strip's usable right edge is BoxLeft - 1
)
Frame["BoxY0"] = (Frame["StripD"] - Frame["BoxDepth"]) / 2               # 0.894: the box is centred front to back
Frame["BoxTop"] = Frame["BoxH"] + Frame["PanelT"]                         # 282.575: the top panel's surface
Frame["BoxTopHeads"] = Frame["BoxTop"] + Frame["HeadM5H"]                 # 287.575: over its screw heads
Frame["BoxLeft"] = Frame["StripW"] - Frame["PanelT"] - Frame["HeadM5H"]   # 258.525: the left panel's screw heads
Frame["StripUseX"] = (0.0, Frame["BoxLeft"] - Frame["StoragePlanMargin"])  # 0 .. 257.525
Frame["StripUseY"] = (0.0, Frame["StripD"])
Frame["LidX"] = (Frame["StripW"], Frame["StripW"] + Frame["BoxW"])         # 266.7 .. 609.6
Frame["LidY"] = (Frame["BoxY0"], Frame["BoxY0"] + Frame["BoxDepth"])       # 0.894 .. 457.894
Frame["LiftClearZ"] = Frame["MiddleMemberZ"] - Frame["BoxLift"]           # 297.05: nothing on the lid above
                                                                          # this during a lift-out (ADR-0015)

# Transform to machine coordinates.
# X: machine X = MachineX0 + x. MachineX0 = 350 is the owner's belief (2026-11-19), NOT MEASURED.
# Y: the head axis at the rearmost Y is 6.5 in from the inner back wall (owner, 2026-11-16) and Y travels
#    200 mm (Configuration.h Y_MAX_POS); which end is Y0 is not known in this frame (Y homes to MIN), so
#    both mappings are listed. UNMEASURED.
# Z: Gripper-B's ring face is 396.7 above the table at Z0 and Z grows downward (owner, 2026-11-16), so
#    machine Z = RingFaceAtZ0 - ring face.
Machine = dict(
    MachineX0=350.0,                     # ASSUMED, UNMEASURED: strip left edge at machine X 350
    XMaxPos=770.0,                       # Configuration.h X_MAX_POS
    RearAxisFromBack=6.5 * IN,           # owner, 2026-11-16
    YTravel=200.0,                       # Configuration.h Y_MAX_POS (claude.md: 150 unless X >= 350)
    RingFaceAtZ0=396.7,                  # owner, 2026-11-16: Gripper-B, from #274's body (pending its merge)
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
    MaskEarR=66.5,                       # P LobeEarOuterR: the three ball-lobe ears (0, 120, 240 deg)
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
    ear) of a mask centred at (x, y) with its ear at angle (deg), grown by grow on every side."""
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
Counts = dict(
    LibMax=32,                           # masks in the library (build_mask_stowage.py LibMax, study library_size)
    CartMax=40,                          # cartridges in C when full (ColCap; build_belt_elevator.py NCart)
    DeviceLayers=32,                     # largest device: D takes one spent cartridge per layer
)
Faces = dict(
    S0=344.0,                            # L-E study (build_belt_elevator.py S0): the library's placement surface,
                                         # the top of a column's stack when all 32 masks are seated
    LibCeiling=337.0,                    # L-E: library hardware stays below S0 - 7, outside the stacks
    CPick=350.0,                         # #233 (both generators): ring face at a C pick = C's top plate face
    DEject=355.0,                        # #233 (both generators): ring face at the eject over D
    DLandTop=339.5,                      # #272 lane cart-d: plate face of a spent cartridge landed on a D at its
                                         # highest, and D's tube rim
    TowerStandH=20.0,                    # build_mask_stowage.py TowerStandH: tower seat above the top panel
)
Faces["LibFace"] = Faces["S0"] - Item["BarePitch"] + Item["ComboPitch"]   # 344.328: every library pick and place
Faces["TowerSeat"] = Frame["BoxTop"] + Faces["TowerStandH"]               # 302.575
Faces["TowerPick"] = Faces["TowerSeat"] + Item["ComboPitch"]              # 308.037, bare or armed
Faces["CRim"] = Faces["CPick"] - Item["CartPitch"] - 1.0                  # 344.238: C's top cartridge stands free
Faces["DRelease"] = Faces["DEject"] - Item["CartPitch"]                   # 350.238: a spent cartridge's bottom
                                                                          # when the head lets go over D

Travel = dict(
    # library pads (top of the pad = bottom of the bottom mask); PA + PB = K, L-E
    LibPadMin=Faces["S0"] - Counts["LibMax"] * Item["BarePitch"],         # 179.726
    LibPadMax=Faces["S0"],                                                # 344.0
    # cartridge pads; PC + PD = K (build_belt_elevator.py Layout CPMin, CPMax, DPMax)
    CPadMin=Faces["CPick"] - Counts["CartMax"] * Item["CartPitch"],       # 159.52
    CPadMax=Faces["CPick"] - Item["CartPitch"],                           # 345.238
    DPadMax=Faces["DLandTop"] - Item["CartPitch"],                        # 334.738
)
Travel["LibK"] = Travel["LibPadMin"] + Travel["LibPadMax"]                # 523.726
Travel["CartK"] = Travel["CPadMin"] + Travel["DPadMax"]                   # 494.258: C full and D empty
Travel["DPadMin"] = Travel["CartK"] - Travel["CPadMax"]                   # 149.02
Travel["U"] = Travel["LibPadMax"] - Travel["LibPadMin"]                   # 164.274: pad A's travel
Travel["I"] = Travel["CPadMax"] - Travel["CPadMin"]                       # 185.718: pad C's travel
Travel["DCapacity"] = int(round((Travel["DPadMax"] - Travel["DPadMin"]) / Item["CartPitch"])) + 1   # 40

# ------------------------------------------------------------------------------------ axes and pins
# Drive (build_belt_elevator.py): 17HS08 into a 50:1 worm, GT2 60T on the common shaft: 120 mm of belt per
# wheel turn, so 2.4 mm per motor turn. TB6600 at 1/8 step (1600 steps per motor turn) is ASSUMED, as for
# the other axes (claude.md axis map; the DIP switches are still to be confirmed on every driver).
DriveMmPerMotorRev = 60 * 2.0 / 50.0                                      # 2.4
StepsPerMotorRev = 200 * 8                                                # ASSUMED 1/8 step
StepsPerMm = StepsPerMotorRev / DriveMmPerMotorRev                        # 666.667
AxisMap = dict(
    U=dict(
        Drives="library tower: column A up and column B down by the same amount",
        Position="u = pad A top - LibPadMin, 0 .. Travel U; +U raises A (INTERFACE, new axis)",
        StepPin=37, DirPin=41, EnablePin=49,            # ADR-0022 (drawn; firmware pending)
        Driver="eighth TB6600 on the drivers' rail, F2-12 (ADR-0022)",
        HomeSwitchPin=57,                               # control box lead draft v0 (U MIN, A3): UNCONFIRMED
        OnePickSteps=Item["BarePitch"] * StepsPerMm,    # 3422.4 steps per bare mask: absolute targets, no drift
    ),
    I=dict(
        Drives="cartridge tower: column C up and column D down by the same amount",
        Position="i = pad C top - CPadMin, 0 .. Travel I; A- raises C, as the filter feeder's jog does today "
                 "(Configuration.h I_HOME_DIR 1, claude.md Stamp block). UNCONFIRMED for the belt drive",
        StepPin=2, DirPin=9, EnablePin=12,              # pins_RAMPS_14_RMR.h, today's I axis (G-code letter A)
        Driver="today's A (I) TB6600",
        HomeSwitchPin=15,                               # today's I_MAX endstop; where the switch sits on the belt
                                                        # tower is not designed
        OnePickSteps=Item["CartPitch"] * StepsPerMm,    # 3174.7 steps per cartridge (today 1523.84 at 320/mm)
    ),
)
# Beam sensors, from issue 275's body (the 2026-11-20 storage study), all UNCONFIRMED. Conflicts with the
# control box lead's draft v0 (2026-11-28) are listed; the control box lead assigns pins.
BeamPins = dict(
    LibraryA=dict(Pin=57, Conflict="the control box lead's draft reserves 57 (A3) for the U MIN endstop"),
    LibraryB=dict(Pin=58, Conflict="the draft reserves 58 (A4) for a C column top or elevator sensor"),
    CB1=dict(Pin=15, Conflict="15 is today's I_MAX endstop (pins_RAMPS_14_RMR.h)"),
    CB2=dict(Pin=47, Conflict="the draft proposes 47 for the C (K) MAX endstop of the syringe swap"),
    DOptional=dict(Pin=59, Conflict="none known; 59 (A5) is in the draft's free pool"),
)

# ---------------------------------------------------------------------------------------- cable entries
# tools/draw_wiring.py CableEntries and GrommetAt() (main d1bb4aa): 50 mm grommets halfway up their panel's
# window. Box u (front to back) maps to strip y = BoxY0 + u; the left wall is the strip's x = BoxLeft side.
# Heights: upper panels' window from z 87.59 to 259.4 (centre 184.29); lower 21.59 to 87.59 (centre 54.59).
GrommetHole = 50.0
CableEntries = dict(
    UL=dict(Wall="upper left", U=182.0, Y=Frame["BoxY0"] + 182.0, Z=184.29,
            Carries="field cables: endstops, servos, lid switch, valve, UV (draw_wiring); storage beams proposed"),
    ULM=dict(Wall="upper left", U=390.0, Y=Frame["BoxY0"] + 390.0, Z=184.29,
             Carries="7 motor cables' back run (draw_wiring); the I motor cable today"),
    LL=dict(Wall="lower left", U=390.0, Y=Frame["BoxY0"] + 390.0, Z=54.59,
            Carries="ODrive 24 V, Pi 5 V, screen 12 V, E-stop loop (draw_wiring)"),
    UR=dict(Wall="upper right", U=292.0, Y=Frame["BoxY0"] + 292.0, Z=184.29,
            Carries="U motor cable and the status tower (ADR-0022): faces away from the strip, see the md"),
)
# What the interface proposes (UNCONFIRMED until the control box lead agrees): the U and I motor cables
# reach the box through ULM, the beam cables through UL. ADR-0022 sends U's cable through UR.
StorageCableEntry = dict(UMotor="ULM", IMotor="ULM", Beams="UL")

# ------------------------------------------------------------------------------------- head envelope
# Gripper-B, stepped, radius by height above the ring face F. From #274's body (public), pending its merge;
# the gantry head lead is confirming the ring-face reference and the legs' sector frame. Nothing here comes
# from Wonjin Kim's CAD. Each step is a full circle about the head axis (conservative where #274 gives sectors).
# (name, r, z0, z1, part) with z relative to F; part is "inner" (acts on the item being worked, inside the
# mask frame's reach) or "outer" (must clear every fixed part, the worked stack's included).
HeadSteps = [
    # the head's ball pairs hang BallProtrusion under F (build_filter_cartridge.py), r 56.5..60.5
    ("Balls", Item["BallR"] + Item["BallD"] / 2, -Item["BallProtrusion"], 0.0, "inner"),
    # Ecoflex pad, r 40: #274 says it hangs 3.8 under F, #222 says 5.9. UNRESOLVED: the interface carries 5.9.
    ("Pad", 40.0, -5.9, -Item["BallProtrusion"], "inner"),
    # legs: r 74.2 in three sectors of about +-8 deg, 65.3 elsewhere (#274), F..F+24; build_mask_stowage.py's
    # Gripper-B v33 preview has them hang 0.7 under F, which the interface keeps (the larger)
    ("Legs", 74.2, -0.7, 24.0, "outer"),
    # racks, retracted: #274 gives F+25..F+50; F+24..F+25 is not stated and takes the larger neighbour
    ("Racks", 83.7, 24.0, 50.0, "outer"),
    ("Body", 86.9, 50.0, 63.4, "outer"),
    ("Top", 60.0, 63.4, 113.4, "outer"),
]
# Above the head: the Z carriage, as build_mask_stowage.py HeadMastR and MastTop (ASSUMED)
HeadMast = dict(R=50.0, Top=560.0)
HeadMargin = 2.0                         # build_mask_stowage.py HeadMargin: the head is grown by this, radially and
                                         # downward, for every check; a keep-in touching it keeps 2 mm to the head

# ------------------------------------------------------------------------------------ transit faces
# One ring face per move, with its reason. Storage moves are vertical at a stack and straight at a transit
# face between stacks; the tower moves during a transit, and the interface requires every payload top to be
# at or below its zone's top (PayloadZones) whenever the head is over it.
StorageCeiling = 350.0                   # INTERFACE: no storage hardware or payload in the strip rises above this
                                         # (C's top plate face, the highest item); the head's crossing plane is
                                         # set from it
Transit = dict(
    AB=dict(Face=354.0, Carry="mask",
            Moves="library column A to B and back: digging and restacking",
            Why="build_belt_elevator.py TransitLib (L-E). The grown legs (r 76.2) overlap C's top cartridge in "
                "plan by 2.2 mm at x 67.5 and stay 1.3 mm over it (350); a carried mask's grown footprint ends "
                "1.5 mm short of C's column in plan; a mask over a column clears its stack top (S0) by 2.5"),
    Cross=dict(Face=360.0, Carry="combo",
               Moves="every other storage move: A or B to T1 or T2 and back, C to T1 or T2, T1 or T2 to D, and "
                     "crossing the strip toward the work area; empty moves too",
               Why="clears StorageCeiling 350 with an armed mask (combo pitch 5.462) under the face and the "
                   "2 mm head margin (352.46), with 2.5 to spare; one plane for the whole strip, so no move "
                   "needs a path-specific height. Machine Z 36.7"),
)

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
# about 1 mm or more of margin where the neighbours allow it; tools/build_stowage_interface.py lists every
# belt-model part that leaves its owner's keep-in.
_A, _B, _C, _D = Axes["A"], Axes["B"], Axes["C"], Axes["D"]
LibColR = 80.0                           # riser centre r 74 (LibRiserR), its 8 x 8 section reaches r 79.66; cage ring r 72
LibColXMax = 136.5                       # INTERFACE: between library stack zone A (x 134.0) and D's tube (x 138.0)
CartColR = 58.5                          # tube r 58 (TubeBore 112 / 2 + TubeWall 2) + 0.5
LowFloorTop = 97.0                       # both worm stages end at z 95.0 (Hz); 2 mm over them
KeepIns = [
    dict(Name="CableRoutes", Owner="storage lead in the strip; control box electronics lead at the wall",
         Status="UNCONFIRMED: proposed here, no reply from the control box lead yet",
         Adds=[
             # channel on the table along the strip's right edge, under the C and D tubes, to the box wall
             ("box", 238.0, 257.525, 1.0, 457.8, 0.0, 30.0),
             # channel on the table behind the library shaft, along the back wall, for the library beams and
             # for the box's field and power cables on their way to the gantry
             ("box", 0.0, 257.525, 419.0, 457.8, 0.0, 30.0),
             # riser up the box wall to UL, in the gap between the C and D tubes (UL's hole spans y 157.9..207.9)
             ("box", 240.0, 257.525, 152.5, 170.0, 0.0, 215.0),
             # riser up the box wall to ULM and LL (y 365.9..415.9)
             ("box", 238.0, 257.525, 365.9, 415.9, 0.0, 215.0),
             # U motor cable: from the library worm motor's end (x 194.5) over the cartridge shaft to the channel
             ("box", 196.0, 240.0, 146.0, 162.0, 50.0, LowFloorTop),
         ],
         Cuts=[]),
    dict(Name="LibraryTower", Owner="storage lead; part builder of the belt model migration",
         Status="from build_belt_elevator.py v20261128-A",
         Adds=[
             # columns A and B: cage, pad and pad arm, from just over the worm stages to the L-E ceiling
             ("cylclip", _A[0], _A[1], LibColR, 98.0, Faces["LibCeiling"], 0.0, LibColXMax),
             ("cylclip", _B[0], _B[1], LibColR, 98.0, Faces["LibCeiling"], 0.0, LibColXMax),
             # spider posts to the table (L-E: 20 x 20)
             ("box", _A[0] - 11.5, _A[0] + 11.5, _A[1] - 11.5, _A[1] + 11.5, 0.0, 98.0),
             ("box", _B[0] - 11.5, _B[0] + 11.5, _B[1] - 11.5, _B[1] + 11.5, 0.0, 98.0),
             # loop A, its bracket, carriage A and the bias plate, in front of column A
             ("box", 74.0, 154.5, 0.5, 52.0, 0.0, Faces["LibCeiling"]),
             # loop B, its bracket and carriage B, behind column B (y >= 376 keeps 3.85 off the cartridge motor)
             ("box", 74.0, 154.5, 376.0, 419.0, 0.0, Faces["LibCeiling"]),
             # carriage B's jog to its riser and bracket B's front, over the cartridge worm stage
             ("box", 74.0, 154.5, 343.0, 376.0, 100.0, Faces["LibCeiling"]),
             # common shaft (x 114, z 40, d 8) and its pillow blocks at y 39.5, 280, 406
             ("box", 108.0, 120.0, 1.0, 419.0, 34.0, 46.0),
             ("box", 97.0, 131.0, 38.5, 49.5, 0.0, 56.0),
             ("box", 97.0, 131.0, 279.0, 290.0, 0.0, 56.0),
             ("box", 97.0, 131.0, 405.0, 416.0, 0.0, 56.0),
             # worm stage: housing, then motor (17HS08, x 153..194.5, z 51.85..94.15)
             ("box", 75.0, 175.0, 113.0, 162.0, 0.0, LowFloorTop),
             ("box", 151.0, 196.0, 113.0, 159.0, 50.0, LowFloorTop),
         ],
         Cuts=["CableRoutes"]),
    # The pad ring and its riser rise above the library ceiling, to S0, when a column is empty. The head's
    # outer steps at that column may share this volume, because of the state rule: whenever the head is at
    # column K's work pose, pad K is at or below S0 - BarePitch (338.866). A pick from K leaves at least one
    # mask in K, and a place onto K sets K's top to S0 - BarePitch first (PA + PB = K), so the rule holds for
    # every library move; tools/build_stowage_interface.py checks it against the belt model.
    dict(Name="LibraryPadRise", Group="LibraryTower", Owner="storage lead; part builder of the belt model migration",
         Status="from build_belt_elevator.py v20261128-A (PadArmA, PadArmB up to the pad top)",
         Adds=[("cylclip", _A[0], _A[1], LibColR, Faces["LibCeiling"], Faces["S0"], 0.0, LibColXMax),
               ("cylclip", _B[0], _B[1], LibColR, Faces["LibCeiling"], Faces["S0"], 0.0, LibColXMax)],
         Cuts=[],
         AllowHead=["HeadWorkOuter_A", "HeadWorkOuter_B"],
         Rule="pad K at or below S0 - BarePitch (%.3f) whenever the head is at K" % (Faces["S0"] - Item["BarePitch"])),
    dict(Name="CartridgeTower", Owner="storage lead; part builder of the belt model migration and D bin (#37)",
         Status="from build_belt_elevator.py v20261128-A",
         Adds=[
             # columns C and D: tube, pad and the arm inside the tube; the tube supports stand inside these
             ("cyl", _C[0], _C[1], CartColR, 0.0, Faces["CRim"] + 1.5),     # pad top 345.24 at its highest
             ("cyl", _D[0], _D[1], CartColR, 0.0, Faces["DLandTop"] + 0.5),
             # loop C, bracket C, carriage C and the shaft block at y 286
             ("box", 156.0, 236.0, 286.0, 327.0, 0.0, 338.0),
             # C's riser (196, 280) and arm through the tube slot
             ("box", 190.0, 202.0, 268.0, 286.0, 90.0, Faces["CRim"] + 1.5),
             # loop D, bracket D, carriage D
             ("box", 156.0, 236.0, 0.5, 35.0, 0.0, 338.0),
             # D's arm from the pad to its riser (250, 26), the riser and its jog to carriage D
             ("bar", (_D[0], _D[1]), (250.0, 26.0), 12.0, 90.0, 336.0),
             ("box", 234.0, 256.0, 18.0, 32.0, 66.0, 336.0),
             # common shaft (x 196, z 40) and its blocks at y 30 and 286
             ("box", 190.0, 202.0, 1.0, 371.0, 34.0, 46.0),
             ("box", 180.0, 212.0, 29.0, 40.0, 0.0, 56.0),
             # worm stage: housing (and the I motor's cable along it to the channel), then the motor
             ("box", 135.0, 238.0, 325.0, 371.5, 0.0, LowFloorTop),
             ("box", 113.5, 159.0, 327.0, 374.0, 50.0, LowFloorTop),
         ],
         Cuts=["CableRoutes", "LibraryTower"]),
    dict(Name="PrepTowers", Owner="storage lead; part builder of the mask stowage migration",
         Status="from build_mask_stowage.py (foot 110 square, seat OD 120, stand 20 on the top panel)",
         Adds=[("box", Axes[k][0] - 61.0, Axes[k][0] + 61.0, Axes[k][1] - 61.0, Axes[k][1] + 61.0,
                Frame["BoxTop"], Faces["TowerSeat"]) for k in ("T1", "T2")],
         Cuts=[]),
    dict(Name="CameraKeepIn", Owner="#240 camera mount study, through the storage lead",
         Status="PLACEHOLDER until the #240 mount study reports",
         # on the box lid right of the towers, between their rows, outside the head's swept volume at the
         # towers (x <= 345 + 86.9 + 2 = 433.9)
         Adds=[("box", 436.0, 516.0, Axes["T2"][1] + 65.0, Axes["T1"][1] - 65.0, Frame["BoxTopHeads"], 450.0)],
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
CrossRegion = dict(XMin=-60.0, XMax=Axes["T1"][0])   # INTERFACE: head axis x range of the crossing plane over the
                                                     # strip (to the strip's left edge and past it toward the work
                                                     # area, which the head lead owns), up to the towers

# Pairs of solids allowed to share volume, by design. Everything else must not overlap.
#   (HeadWorkOuter_K, Payload_K): the head's outer steps over the stack it works
#   (HeadWorkInner_K, Payload_K) and (HeadWorkInner_K, <owner of K>): the balls, the pad and the carried item
#     act on the stack being worked; that contact is build_filter_cartridge.py's to check
AllowedHeadOverlap = "work volume at stack K with K's payload; inner work volume with K's owner"
