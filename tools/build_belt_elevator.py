# Builds the belt drive of both storage towers (issue 267) and checks it in 3D.
#   Library tower (mask columns A and B, new U axis) and cartridge tower (C fresh, D spent, I axis): each is ONE
#   shared belt tower. A 17HS08 pancake stepper turns a home-built 50:1 worm stage (McMaster 57545K633 steel worm,
#   McMaster 4037N133 nylon wheel, run dry) on an 8 mm common shaft that carries one GT2 60T drive pulley. One loop
#   per tower: one column's carriage clamps the rising run, the other column's carriage the falling run, so the two
#   pads move in opposite directions by the same amount. Both carriages ride profile rails on one rigid metal spine.
#   The worm holds both stacks with the motor unpowered.
# Design basis: the 2026-11-27 belt elevator study (local, not in the repo) and its two predecessors, the
# 2026-11-20 storage study lanes L-E (library columns, cage) and C (cartridge tower). Every value below names
# its source or says ASSUMED. Changes this model makes to the study are marked CHANGED with the reason.
#
# Run with FreeCAD's console:  freecadcmd tools/build_belt_elevator.py
# Writes CAD/Belt Elevator/: the FCStd (snapshot state, every part in a group tree), an assembly STEP, one STEP
# per printed, cut or steel part (placed at the origin, in model orientation) and the check report.
#
# Frame: as tools/build_mask_stowage.py: x = mm from the strip's left edge (machine +X to the right), y = mm from
# the inner front wall (toward the back), z = mm above the table. Column positions come from that generator's
# Layout(): library column A sits at its L2 position, B at L1, C and D at C and D. No column moved in v2.
#
# v2 (2026-11-28, LEGO_BRIEF_V2: "one shared belt tower per elevator, and nothing flimsy"). The owner rejected v1
# for its four belt towers (a loop, an idler bracket and two guide rods per column) and its thin cantilevers
# (8 x 6 printed pad arms, free-standing 8 mm rods in 20 mm printed feet, brackets on rod tops). v2 merges two
# design lanes, each named in the CHANGED notes below; the model holds exactly two belt loops (checked).
#   Library tower, lane lib-alt. CHANGED: one GT2 60T loop "AB" in the x-z plane at y 191, between columns A and B,
#   on v1's worm stage (unchanged, shaft along y at x 114, now 100 mm long, y 117..217, with one printed pillow
#   block). Carriage A clamps the -x run and carriage B the +x run. The spine is a 6061 rectangular tube
#   38.1 x 19.05 x 3.175 (1.5 x 0.75 x 1/8 in, stock size ASSUMED) at x 52.9..91.0, with a 4.76 mm 6061 fin on its
#   -x face from the 6.35 mm 6061 base plate to the spine top (anchor and top brace). One MGN12 rail is screwed
#   along each y face (A on -y, B on +y). Each carriage is two MGN12H blocks 55 apart, a 6.35 mm plate (A: mild
#   steel, B: 6061) with a belt clamp tab, a 6.35 x 30 mm 6061 arm under a 6.35 mm 6061 pad disc (r 58, hole r 30)
#   and a 3.18 mm ring r 47..58. Carriage A's steel (plate, bias bar, tab) is the study's 612 g bias. The idler
#   runs in two printed 608 sliders (4 mm walls) on two 6061 cheeks under a 6061 head plate on the spine top.
#   The reference cages' top-ring slots follow the new arm roots (A about 84, B about 276 deg; B's arm crosses
#   ring B), a change to L-E's cage. LabelAngle stays 270 (build_filter_cartridge.py is not edited).
#   Cartridge tower, lane cart-fixed. CHANGED: C and D stay at their v1 positions; the tower stands in the wedge
#   between their tubes on the +x side (x 237..257.5 near y 153.7). One loop in the y-z plane at x 245.5: a 60T
#   drive pulley on a shaft along x at z 40 (under the tubes) and two 20T toothed idlers at z 336.5 for the top
#   U-turn. Carriage D clamps the -y run, carriage C the +y run. The spine is a 5/8 x 3/4 in 1018 steel bar on a
#   steel base bar (slotted for the runs) and two steel posts; one MGN9 rail on each y face, two MGN9C blocks per
#   carriage. Each carriage is one machined 6061 part: a 3/16 in plate on the blocks and a 3/8 in web through its
#   tube's slot (now at -39.9 deg for C, +39.9 deg for D) into the bore under a 3/16 in 6061 pad disc (r 54). An
#   idler head on the spine top carries both idlers; a 6061 tie runs from it over D's rim to a 1 in square steel
#   front post in front of D (brace in y, the spine's weak axis). v1's worm stage parts are kept and turned 90 deg
#   (wheel axis along x, motor toward +y), with a housing 1.5 mm narrower along the wheel axis.
#   Kept from v1 (lane cart-d): D's landing top 339.5 under the eject face 355 (a 15.5 mm drop) with a 1.5 mm
#   lead-in on D's rim. Kept checks: every v1 check (MinGap 1.0, HeadMargin 2.0, stack zones with the label ear,
#   clamp windows, 62 head poses, the drop path, bounds). ADDED: S1/S2/S3 structural checks and the brief's rules
#   for both towers (LibStructural, CartStructure), the loop count, and MinGap from the cartridge tower's fixed
#   parts to every stack zone, cage and tube.

import math
import os

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)

# ---- load build_mask_stowage.py (and through it build_filter_cartridge.py) without running its Main()
Src = open(os.path.join(Here, "build_mask_stowage.py"), encoding="utf-8").read()
Cut = Src.rindex("\nMain()")
Sto = {"__file__": os.path.join(Here, "build_mask_stowage.py")}
exec(compile(Src[:Cut], "build_mask_stowage.py", "exec"), Sto)
SL, CartP, MaskP = Sto["L"], Sto["CartP"], Sto["MaskP"]

Version = "v20261128-C"     # CHANGED (v2): the integrated two-tower design (lanes lib-alt and cart-fixed)

# CHANGED (v2): P keeps v1's values for the record, but no code reads these any more, since v1's per-column loops,
# rod-and-LM8UU carriages, risers and bias plate are gone: CheekT, IdlerBearing, IdlerCheekT, SliderW, RodBlockHalfX,
# RodD, RodDx, LmOD, LmL, CarHalfX, CarHalfY, CarH, WindowX, WindowY, FootW, FootH, PadT, CartPadR, ArmW, JogT,
# LibRiserR, LibRiserDeg, CRiser, DRiser, BiasT, BiasHubGap, BiasFloor, BiasEndX, B688, ClampRun, CartShaftBlocks,
# ShaftBlockT, CartWheelY, CartMotorSign, CartShaftY, and the A, B, C, D entries of LoopY and HubSide. The shared
# towers' values are in LA (library, lane lib-alt) and PC (cartridge, lane cart-fixed).
P = dict(
    # ---- process numbers (2026-11-20 study constraints; build_mask_stowage.py)
    NLib=32,                # masks in the library (constraints process.library_size)
    NCart=40,               # cartridges in C when full (build_mask_stowage.py ColCap)
    S0=344.0,               # L-E: the placement surface every library pick and place is set up at
    LibCeiling=337.0,       # L-E: fixed hardware near a library column stays below S0 - 7 (informational check)
    TransitLib=354.0,       # L-E: ring face for the L1 <-> L2 transit
    CPick=350.0,            # #233: ring face at a C pick = top plate face of C's top cartridge
    DEject=355.0,           # #233: ring face at the eject over D
    # CHANGED from the belt study's 2.0 (lane cart-d): D's landing top (the plate face of a spent cartridge landed on
    # a D at its highest) comes down from 353 to 339.5, under the grown head envelope's bottom at an A pick (340.8)
    # and at a C pick (346.5); both envelopes overlap D in plan. Cost: the spent cartridge drops 15.5 mm, not 2, and
    # the first 10.74 of it (release bottom 350.24 to the rim at 339.5) is unguided. The rim's lead-in captures a plate
    # released up to 3.0 mm off centre; one released further lands on the rim's 0.5 mm flat and can cock. It cannot
    # wedge across the bore: the plate's section diagonal sqrt(109^2 + 4.76^2) = 109.1 < 112. Checked: the drop path.
    DLandGap=15.5,
    # ---- drive shaft and pulleys
    ShaftZ=40.0,            # belt study: common shaft axis
    ShaftD=8.0,             # Phidgets TRM4000_0 8 mm ground shaft, 0.5 m (belt study parts table); each common shaft
                            # (library 404, cartridge 367) and the idler axles are cut from it
    PulleyTeeth=60,         # Phidgets TRM4105_0 GT2 60T, 8 mm bore
    PulleyOD=37.69,         # TRM4105_0 mechanical drawing: tooth tip diameter 37.69
    PulleyToothW=11.0,      # drawing: toothed width 11
    PulleyHubD=24.0,        # drawing: hub diameter 24
    PulleyHubL=5.0,         # drawing: total length 16 less the toothed 11
    FlangeOD=43.0,          # printed belt guide flange (the pulley has none): ASSUMED, sets the idler top
    FlangeT=1.5,
    CollarOD=16.0,          # 8 mm set screw shaft collar, ASSUMED (not read)
    CollarL=8.0,
    SpacerOD=12.0,          # printed spacer between an idler's plain-side flange and its bearing
    SpacerL=2.0,
    # ---- belt: GT2, 2 mm pitch, 6 mm wide, about 1.38 thick (belt study, ASSUMED from listings)
    BeltW=6.0,
    BeltT=1.38,
    # ---- idler. CHANGED: the library idlers sit 6.9 lower than the study's 314.9, so their flanges and bracket stay
    # under the cage's top ring (z 332.5); the cartridge tower keeps 314.9
    # CHANGED (lane lib-alt): library idler 308 -> 299.5, so its flange top (321) stays 1.5 under the head plate (322.5)
    # and the head plate stays under the cage rings (332.5). CHANGED (lane cart-fixed): library only; the cartridge
    # tower's two 20T idlers are PC["IdlerZ"]
    IdlerZ={"lib": 299.5},
    CheekT=8.0,             # printed cheek around a 608 (7 wide)
    # CHANGED (lane cart-d): D's idler runs on two 688ZZ (8 x 16 x 5, ASSUMED: ISO 15 dimension series 18, not read)
    # in 6 mm cheeks and sliders, so its bracket fits in front of D's tube (y 0..35.7) with no notch in the tube
    IdlerBearing={"A": "B608", "B": "B608", "C": "B608", "D": "B688"},
    IdlerCheekT={"A": 8.0, "B": 8.0, "C": 8.0, "D": 6.0},
    CheekBar=(4.0, 3.0),    # bracket material under and over the slider slot
    SliderW=30.0,           # printed axle slider holding the 608, in a slot in each cheek
    SliderH=26.0,
    TakeUp=4.0,             # slot length beyond the slider, each way: +-4 on the axle, +-8 on the loop
    RodBlockHalfX=6.0,      # rod block around each guide rod top, x half width
    # ---- guide rods and carriages
    RodD=8.0,
    RodDx=30.0,             # belt study: rods at +-30 from the loop centre
    LmOD=15.0,              # LM8UU 8 x 15 x 24
    LmL=24.0,
    CarHalfX=39.5,          # CHANGED from the study's 36: two LM8UU (OD 15) at +-30 need 37.5 plus a wall
    CarHalfY=10.0,
    CarH=30.0,              # CHANGED from the study's 36 (drawn) to keep the carriage clear of both pulleys
    WindowX=6.0,            # free run window through the carriage (study sheet d: 6 mm)
    WindowY=10.0,
    FootW=16.0,             # printed rod foot on the table
    FootH=20.0,
    # ---- pads and arms
    # CHANGED from the study's 66: pad top to carriage centre; see the clamp window check. CHANGED (lane cart-d): per
    # column, since D's lower landing moves D's travel down 13.5 mm and 76 would put D's carriage into its drive
    # flanges; D's window is 58.3..70.5, the other columns keep 76
    # CHANGED (lane lib-alt): A and B 76 -> 93, the middle of the new library window (82.5..104.2) for a 24 mm tab.
    # CHANGED (lane cart-fixed): C 76 -> 54.7, D 64.4 -> 44.2, the middles of their windows in the shared tower
    # (carriage 66.8 tall between the base bar and the idler head; see the clamp window check)
    ClampDrop={"A": 93.0, "B": 93.0, "C": 54.7, "D": 44.2},
    PadT=6.0,               # L-E PlatformT
    LibPadR0=47.0,          # belt study sheet e: library pad ring r 47..58 under the bottom mask's frame
    LibPadR1=58.0,
    CartPadR=54.0,          # belt study: disc d 108 under the bottom cartridge's plate
    ArmW=8.0,
    JogT=6.0,               # horizontal jog from the carriage to the riser, at the carriage top
    # riser positions (plan): outside each idler bracket and outside the cage or tube (CHANGED: the study's arm
    # ran straight from the carriage, through the idler bracket's footprint)
    LibRiserR=74.0,         # library riser centre radius from its column axis, outside the cage's top ring (r 72)
    # CHANGED (lane lib-rearrange): per column, angle from the column axis toward its own loop. A: -45, so the riser
    # stands 6.9 mm behind loop A's idler bracket (y <= 40.5) and inside carriage A's x range; B: +60, midway between
    # B's cage rods at 0 and 120 deg, 18.7 mm in front of loop B's bracket (y >= 370.5), inside carriage B's x range.
    # Was A: +40, B: -40, toward the old loops in the gap.
    LibRiserDeg={"A": -45.0, "B": 60.0},
    CRiser=(196.0, 280.0),  # between C's tube (y <= 271.7) and C's idler bracket (y >= 289.2)
    # beside D's idler bracket on +x, clear of the control box (x 258.5). CHANGED from (244, 26) (lane cart-d): the
    # arm from D's pad to (244, 26) touched the bracket's back corner; to (250, 26) it passes about 5 mm from it, and
    # the riser (x 246..254) stays 3.5 mm off the box's screw heads
    DRiser=(250.0, 26.0),
    # ---- library bias weight on carriage A (belt study section 5: 6 N, 612 g of steel)
    BiasG=612.0,
    SteelDensity=7.85e-3,   # g/mm^3
    # CHANGED (lane lib-rearrange): the bias is one stepped steel plate on carriage A's -y face (toward the front
    # wall), since carriage A now runs between column A and the wall. Its body lies in front of the drive pulley's
    # hub end and the shaft end, so it can hang far below the carriage; a 2 mm lip over the hub joins it to the
    # carriage. Was two blocks, on the +y and -y faces of the old carriage A in the gap.
    BiasT=8.0,              # plate body thickness in y
    BiasHubGap=2.0,         # plate body to the drive hub end and the shaft end, in y
    BiasFloor=2.0,          # lowest the plate body may reach over the table, with carriage A at its lowest
    BiasEndX=1.5,           # plate inset from each end of the carriage, in x
    # ---- worm stage, local frame (u along the worm axis toward the motor, v along the wheel axis, z up)
    WormPD=16.0, WormOD=18.0, WormL=32.0, WormBore=6.0,      # McMaster 57545K633
    WheelOD=53.0, WheelFace=10.0, WheelHubD=30.0, WheelHubL=10.0, WheelBore=8.0,   # McMaster 4037N133 = KHK PG1-50R1
    CentreDist=33.0,        # KHK PG1-50R1 mounting distance 33 (print the housing at 33.1, belt study)
    RollPinD=2.0,
    B626=(6.0, 19.0, 6.0), B608=(8.0, 22.0, 7.0),            # bore, OD, width
    B688=(8.0, 16.0, 5.0),  # 688ZZ, ASSUMED (ISO 15 dimension series 18; no datasheet read). CHANGED: new, D's idler
    CouplerD=14.0, CouplerL=20.0,                            # 5-to-6 mm coupler, ASSUMED
    # 17HS08-1004S: CHANGED from 22 / 24 (ASSUMED) to the StepperOnline listing read 2026-11-28: 42 x 42 x 21.5 mm
    # body, 5 mm shaft 20 mm long
    MotorSide=42.3, MotorL=21.5, MotorShaftD=5.0, MotorShaftL=20.0,
    MotorPilotD=22.0, MotorPilotH=2.0, MotorHoleSpacing=31.0,         # NEMA 17 face
    # housing outside. The -v wall stands 2 mm off the worm (OD 18); the motor wall is a 9 mm standoff (CHANGED from
    # 13 with the 20 mm shaft), so the motor shaft starts where the worm shaft ends, in the coupler's middle
    Hu=(-37.0, 59.0), Hv=(-18.0, 24.0), Hz=(0.0, 95.0),
    HLeftWall=8.0, HMotorWall=9.0, HFloor=12.0, HRoof=4.0, HWallV=7.0,
    RibU=(19.0, 27.0), RibZ0=62.0,                            # rib carrying the motor-side 626
    SplitZ=73.0,            # housing halves split at the worm axis
    # ---- placement (belt study section 3; the wheel planes are this model's)
    # CHANGED (lane lib-rearrange): LibShaftX 96 -> 114. Loop A's idler bracket (x 78..150) then clears A's label ear
    # at its 270 deg seating (x <= 74.7) by 3.3 mm, and carriage A (x 74.5..153.5) clears carriage D (x >= 156.5) by
    # 3.0 mm where both run in front of their columns.
    LibShaftX=114.0, LibWheelY=136.0, LibMotorSign=1,
    CartShaftX=196.0, CartWheelY=351.0, CartMotorSign=-1,
    # CHANGED (lane lib-rearrange): A 177.69 -> 23.5 (in front of column A: the bracket runs y 4..40.5, 6 mm off A's
    # pad ring at its nearest corner and 4 mm off the front wall; the bias plate body ends 3 mm off the wall);
    # B 209.69 -> 390.0 (behind column B: carriage B, which runs down to z 88.7, clears the cartridge worm motor
    # (y <= 372.2, z <= 94.2) by 7.8 mm in y)
    # D: CHANGED from 18 (lane cart-d): with the 688 cheeks D's bracket spans y 1..33.5, 2.2 mm in front of D's tube
    # CHANGED (lane lib-alt): the library's one loop "AB" at y 191 replaces loops A and B (their entries stay unused)
    LoopY={"A": 23.5, "B": 390.0, "AB": 191.0, "C": 308.69, "D": 16.0},
    # which side of each pulley the hub faces (+1 = +y); the bracket and the risers depend on it
    # CHANGED (lane lib-rearrange): B 1 -> -1. Both library hubs now face -y: loop A's hub faces the front wall and
    # its collar and pillow block face column A; loop B's collar and pillow block face the back, its hub column B
    # CHANGED (lane lib-alt): loop AB's hubs face -y (toward the worm stage); its collar and pillow block face +y
    HubSide={"A": -1, "B": -1, "AB": -1, "C": -1, "D": 1},
    # which run (-1 = -x, +1 = +x) each carriage clamps; the other run passes through its window
    ClampRun={"A": -1, "B": 1, "C": -1, "D": 1},
    # CHANGED (lane lib-rearrange): the library shaft runs from loop A's hub end (flush) to past loop B's pillow block
    # CHANGED (lane lib-alt): the library shaft runs from just inside the housing's -v wall (y 118) through both housing
    # 608s to one pillow block past the collar: y 117..217, 100 long (was 404)
    LibShaftY=(117.0, 217.0), CartShaftY=(2.0, 369.0),
    # CHANGED (lane lib-alt): one pillow block, 1 mm past the drive collar (y 198..206), on the library base plate
    LibShaftBlocks=(207.0,),  # y of the low face of each 608 pillow block beside the housing's own two
    CartShaftBlocks=(286.0, 30.0),
    ShaftBlockT=9.0, ShaftBlockW=30.0,
    # ---- reference solids (not part of this design)
    CageRodD=6.0, CageRodR=62.5, CageRodT=7.75,     # L-E: six rods, two straddling each ear
    CageZ0=130.0,           # L-E sketch: spider top
    CageRingR=(60.0, 72.0), CageRingZ=(332.5, 337.0),
    SpiderZ=(125.0, 130.0), SpiderArmW=20.0, SpiderR=66.0, SpiderPostW=20.0,
    TubeBore=112.0, TubeWall=2.0,      # #233 C: bore 3 over the 109 plate; D gets the same tube (belt study)
    # D's rim: CHANGED from 350 (lane cart-d): it is D's landing top now (Layout DLandTop), so a full D stands inside
    # its tube; a 1.5 mm 45 deg lead-in on the rim's inside edge (CHANGED, new) widens the capture of a dropped plate
    # from 1.5 to 3.0 mm radial
    TubeZ0=140.0, DRimChamfer=1.5, TubeSlotW=24.0,
    # ---- checks
    MinGap=1.0,             # moving parts to anything they are not designed to touch, over the whole travel
    HeadMargin=SL["HeadMargin"],
    SweepSteps=12,
    WheelTorqueNm=1.96,     # KHK PG1-50R1 allowable torque (Lewis), catalog section 9 pp. 344-345
    MotorTorqueNcm=16.0,    # 17HS08-1004S holding torque, omc-stepperonline listing (belt study)
    MuDryLow=0.2,           # belt study: assumed run-in lower bound of dry nylon on steel
)

# ADDED (lane lib-alt): the shared library tower. Plan, at x 52.9..148: loop plane y 191; spine tube y 181.475..200.525;
# rail A on its -y face, rail B on its +y face; carriage A's plate y 162.125..168.475, carriage B's y 213.525..219.875.
LA = dict(
    LoopY=191.0,            # belt plane; 191 keeps rail B (y <= 208.5) 2.2 mm from B's 270 deg label ear (y >= 211.2)
    # spine: 6061-T6 rectangular tube 1.5 x 0.75 x 0.125 in, ASSUMED a stock size (McMaster carries 6061 rectangular
    # tube; this size not read). Section properties are computed from these dimensions, not read
    SpineX=(52.9, 91.0),    # 38.1 along x; 1.5 mm from loop AB's -x flanges (x 92.5)
    SpineH=19.05,           # along y
    SpineWall=3.175,
    SpineZ0=6.35,           # stands on the base plate
    HeadZ0=322.5,           # spine top = head plate bottom
    # fin: 4.76 mm 6061 plate (SendCutSend) on the spine's -x face, base plate to spine top; its narrow part (above the
    # knee) keeps 1.1 mm from the pads (r 58) and 3 mm from the stack zones; its foot spreads under the columns
    # knee at z 124, 1 mm under the cage spiders (z 125..130): a knee at 165 put the sloped edge into both spiders' arms
    # FinY narrowed from (161, 226.5) to (161.5, 226.0): the pads cleared it by only 1.14 and 1.02 mm
    FinT=4.76, FinY=(161.5, 226.0), FinFootY=(131.0, 251.0), FinKneeZ=124.0,
    BaseT=6.35,             # 6061 base plate on the table (SendCutSend), screwed down (screws not modelled)
    # MGN12 rail and MGN12H block: ASSUMED from memory of the HIWIN MGN table (rail 12 x 8; block 27 wide, 45.4 long,
    # 13 over the rail base, 3 under-clearance), not read
    RailW=12.0, RailH=8.0, RailX=82.0, RailZ=(55.0, 320.5),
    BlockW=27.0, BlockL=45.4, BlockH=13.0, BlockH1=3.0,
    BlockPitch=55.0,        # block centre to centre, two per carriage
    BlockTopDrop=23.5,      # pad top to the upper block's top: blocks stay 2 mm under the head plate
    BlockC0N=3900.0,        # ASSUMED static rating per block (N), conservative guess; HIWIN data not read
    BlockK=3.0e4,           # ASSUMED radial stiffness per block (N/mm = 30 N/um); not read
    # carriage plates: A 6.35 mild steel (it is most of the bias mass), B 6.35 6061; both SendCutSend
    PlateT=6.35,
    UpperX=(68.5, 95.5),    # upper part: over the blocks only, so the idler cheeks (x >= 99) clear it
    PlateTopDrop=14.0,      # plate top under the pad top: under the cage ring (332.5) at the highest pad (344)
    LowerTopDrop=70.0,      # lower part top: 1.5 under the idler cheeks (275.5) at the highest pad
    BiasBotDrop=134.0,      # A's lower part and bias bar bottom: 1.7 over the drive shaft at the lowest pad
    BiasX=(96.5, 147.5),    # steel bias bar on plate A's +y face; 147.5 (was 148) leaves 1.7 to C's tube
    BiasY1=179.0,           # bias bar +y face: 1.5 from the drive hub (y 180.5)
    TabT=6.35, TabH=24.0,   # belt clamp tab, on the run's inner face (clamp plate and screws not modelled)
    ArmX=(70.5, 76.85),     # 6.35 x 30 aluminium arm (y-z plane), under the pad along its diameter
    ArmD=30.0, ArmReach=40.0,
    PadDiscT=6.35, PadRingT=3.18, PadHoleR=30.0,   # 6061 disc r 58 (hole r 30) + 3.18 ring r 47..58 under the frame
    # HeadNarrowY starts at 170.0 (was 169.5): carriage plate A (y <= 168.475) passed it by 1.03 mm
    HeadT=6.35, HeadNarrowY=(170.0, 210.0), HeadWideX=97.0,
    CheekT=6.35, CheekX=(99.0, 129.0),
    SliderW=30.0, SliderH=32.0, SliderT=9.0, CheekBar=4.0,   # printed 608 slider: walls 4 (x) and 5 (z)
    PillowT=10.0,           # CHANGED from 9 for the library block: 48.7 tall / 10 = 4.9, under the 6x rule
    # structural inputs (v2 brief, except where ASSUMED)
    StackN=32 * 0.14,       # full library stack
    BiasN=6.0,
    BeltT0=20.0,            # ASSUMED GT2 6 mm preload per run (N); not measured
    StallN=110.0,
    HandN=20.0,
    EAl=69000.0, GAl=26000.0, ESt=200000.0, GSt=79000.0, EPetgS=1000.0, EPetgST=2000.0,
    SAl=138.0,              # 6061-T6 allowable: yield 276 / 2, ASSUMED factor
    SSt=125.0,              # mild steel allowable: yield 250 (ASSUMED) / 2
    SPetgS=15.0, SPetgST=30.0,
    RhoAl=2.70e-3, RhoSt=7.85e-3, RhoPetg=1.27e-3,
    PadS1Limit=0.05, S3Limit=0.5,
)


# ---- CHANGED, new (lane cart-fixed): the shared cartridge tower. Plan values are in the generator's frame; the loop
# centre y (yL, midway between C and D, 153.69) is derived in CartGeom(). Every part here is new.
PC = dict(
    # loop plane and drive: the belt runs in the plane x = BeltX; 60T drive pulley on a shaft along x at P["ShaftZ"]
    BeltX=245.5,            # belt centre; 6 mm belt at x 242.5..248.5
    DriveTeethX=(240.0, 251.0),     # TRM4105_0 toothed width 11, centred on the belt
    DriveHubX=(251.0, 256.0),       # its hub (24 x 5) toward +x, 1.5 mm inside the strip's limit (257.5)
    DrivePlainFlangeX=(238.5, 240.0),
    DriveHubFlangeX=(251.0, 252.5),
    ShaftX=(196.5, 256.0),  # 8 mm shaft from inside the housing's far 608 to the hub end, cut from TRM4000_0
    # worm stage: v1's parts (WormStage), turned +90 deg about z, so the wheel axis runs along x and the motor sits
    # toward +y. CHANGED: its housing is 1.5 mm narrower along the wheel axis than v1's (P["Hv"] -18..24): the -v
    # wall (worm side) stands 1.5 mm off the worm instead of 2, the +v wall 1.0 mm off the wheel hub instead of 2.
    # Housing x 195.75..236.25: 1.25 mm off the library's worm motor (x <= 194.5) and 1.25 mm off the carriage
    # blocks (x >= 237.5) where they run down beside it; the drive pulley's plain flange starts at 238.5
    WheelX=218.75, WormRot=90.0, Hv=(-17.5, 23.0),
    HousingTop=95.0,        # = P["Hz"][1]; the webs stay above it where they pass over the housing
    # top turn: two 20T GT2 toothed idlers (two bearings each) on M5 axles cantilevered from the idler head.
    # Ooznest "20 Teeth 6mm GT 2MR Timing Belt Toothed Idler (5mm Bore)" (read 2026-11-28): 20 teeth, bore 5, tooth
    # width 7, two bearings. Flange diameter 18 and flange thickness 0.75 are ASSUMED (not listed).
    IdlerZ=336.5,           # axle height: flange top 345.5, 1.0 under the grown head envelope at a C pick (346.5)
    IdToothR=6.112,         # 20T: pitch diameter 12.73, tip diameter 12.73 - 0.508 (GT2 pitch line offset, ASSUMED)
    IdToothW=7.0, IdFlangeR=9.0, IdFlangeT=0.75, IdBoreR=2.5,
    IdX=(241.25, 249.75),   # idler stack, centred on the belt
    AxleNutX=(238.5, 241.0), AxleNutR=4.0,  # thin M5 nut on the free end of each axle
    # idler head: 6061 block on the spine's top end, x 250.25..257.5 beside the idlers; a raised lug at its -y end
    # takes the tie bar
    HeadX=(250.25, 257.5), HeadY=(131.0, 176.0), HeadZ1=345.5, HeadLugY1=141.0, HeadLugZ1=350.4,
    HeadBoltR=2.0,          # 2 x M4 into the spine's top (tapped), not modelled beyond the hole
    # spine: 1018 cold-drawn steel bar 5/8 x 3/4 in (McMaster 1018 rectangular bar, size ASSUMED stocked, not read):
    # 15.875 in y (the wedge allows MGN9 blocks only with a spine this thin) and 19.05 in x (the housing stops it
    # from reaching further toward -x below z 96)
    SpineBX=19.05, SpineBY=15.875, SpineX1=257.5, SpineTop=326.5,
    # base: two 3/4 in square 1018 posts (z 0..62.5) and a 3/4 x 1/4 in 1018 bar across them over the drive pulley
    # (flange top 61.5); the bar has a slot for each belt run (1.5 mm round the belt)
    BasePostY=((111.0, 130.05), (177.33, 196.38)), BasePostZ1=62.5, BaseBarT=6.35, SlotMargin=1.5,
    # guides: HIWIN MGN9 rail and two MGN9C blocks per carriage (catalog G99TE24-2410 p. 88, read 2026-11-28):
    # H 10, H1 2, W 20, B 15, C 10, L1 18.9, L 28.9, rail WR 9 x HR 6.5 (M3 at pitch 20), C 1.86 kN, C0 2.55 kN,
    # MR 11.76, MP 7.35, MY 7.35 N.m, block 0.016 kg, rail 0.38 kg/m; radial stiffness 59 N/um at preload Z0 (p. 81,
    # table 2-4-7). CHANGED from one MGN9H (C0 4.02 kN, MP 18.62 N.m): its static factor under S2 was 0.90; two
    # short blocks 29.9 apart carry the arm's moment as a force couple
    RailX=247.5, RailWR=9.0, RailHR=6.5, BlkH=10.0, BlkH1=2.0, BlkW=20.0, BlkL=28.9, BlkL1=18.9, BlkN=2, BlkGap=1.0,
    BlkC0=2550.0, BlkMR=11760.0, BlkMP=7350.0, BlkMY=7350.0, BlkG=16.0, BlkK=59000.0,
    # carriage: 6061 plate 3/16 in on the blocks; each belt end sits in a toothed slot milled into the plate's end and
    # is held by a 4 mm 6061 cap with 2 x M3 (ASSUMED); a 6061 web 3/8 in from the plate through the tube's slot into
    # the bore under the pad. CHANGED from a 1/4 in web: across the web, S3 needed the stiffer section
    PlateT=4.76, PlateH=58.8, ClampH=4.0, ClampX=(242.0, 249.0),
    WebT=9.525, WebAimX=243.5, WebFar=-48.0, PadR=54.0, PadT=4.76,
    TubeKeep=59.5,          # plan radius from a column axis that the carriage plate stays outside (tube r 58 + 1.5)
    # top tie (brace): 6061 bar, SendCutSend 3/16 in plate cut 10 tall, from the idler head over D's tube rim
    # (339.5) to the front post; x >= 251.6 keeps it 1.1 off D's drop path (r 54.5), z <= 350.4 keeps it 1.1 under
    # the grown head envelope at the D eject (351.5)
    TieX=(251.6, 256.36), TieZ=(340.6, 350.4),
    # front post: 1 in square 1018 bar standing in front of D on the table
    FrontPost=(232.1, 257.5, 1.0, 26.4), FrontPostZ1=350.4,
    BeltPreload=10.0,       # N per run, ASSUMED (the stack weight sets the working tension)
)

# ---- CHANGED, new (lane cart-fixed): materials for the structural checks (v2 brief)
Mat = dict(
    PetgE=2000.0, PetgESus=1000.0, PetgAllowSus=15.0, PetgAllow=30.0,    # brief: E short/sustained (ASSUMED), allowables
    AlE=69000.0, AlG=26000.0, AlYield=276.0,                             # brief: 6061-T6; G 26 GPa ASSUMED
    StE=200000.0, StG=80000.0, StYield=370.0,                            # brief: E; G and 1018 CD yield ASSUMED
    ShaftYield=350.0, BoltYield=640.0,                                   # 8 mm ground shaft, 8.8 bolts: ASSUMED
    YieldSF=1.5,            # short-term allowable of a metal part = yield / 1.5 (ASSUMED, the brief gives PETG only)
    AlRho=2.70e-3, StRho=7.85e-3,                                        # g/mm^3
    CartN=0.31, NCart=40, StallN=110.0, HandN=20.0,                      # brief: S1 cartridge weight, S2, S3
    S1Max=0.05, S3Max=0.5,
    BlkSF=1.5,              # least static safety factor of a guide block under S2 (HIWIN fs, ASSUMED level)
)

# Paul Tol bright and muted
TolBlue, TolCyan, TolGreen, TolYellow = (0x44, 0x77, 0xAA), (0x66, 0xCC, 0xEE), (0x22, 0x88, 0x33), (0xCC, 0xBB, 0x44)
TolRed, TolPurple, TolGrey = (0xEE, 0x66, 0x77), (0xAA, 0x33, 0x77), (0xBB, 0xBB, 0xBB)
Dark = (0x33, 0x33, 0x33)


class Item:
    """One solid. Role: printed, bought, steel, belt or ref. Mover: None for fixed parts, else the column key."""

    def __init__(self, name, group, shape, role, color, mover=None, partKey=None):
        self.Name, self.Group, self.Shape, self.Role = name, group, shape, role
        self.Color, self.Mover, self.PartKey = color, mover, partKey


def Cyl(r, z0, z1, x, y):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def CylY(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def CylX(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def RingY(ri, ro, y0, y1, x, z):
    s = CylY(ro, y0, y1, x, z)
    return s.cut(CylY(ri, y0 - 1, y1 + 1, x, z)) if ri > 0 else s


def TowerOf(key):
    return "lib" if key in ("A", "B", "AB") else "cart"     # CHANGED (lane lib-alt): loop AB


def IdlerZ(key):
    return P["IdlerZ"][TowerOf(key)]


def ClampDrop(key):
    """CHANGED, new (lane cart-d): the clamp drop is set per column."""
    return P["ClampDrop"][key]


def CheekZ(key):
    """Idler bracket bottom and top: the slider slot (slider plus take-up each way) and a bar under and over it."""
    z = IdlerZ(key)
    if TowerOf(key) == "lib":
        # CHANGED (lane lib-alt): the library cheeks run from under the slider's lowest take-up to the head plate
        return z - LA["SliderH"] / 2 - P["TakeUp"] - LA["CheekBar"], LA["HeadZ0"]
    half = P["SliderH"] / 2 + P["TakeUp"]
    return z - half - P["CheekBar"][0], z + half + P["CheekBar"][1]


def Bar(p0, p1, w, z0, z1):
    """A box of width w from plan point p0 to p1 (both ends square)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    b = Part.makeBox(length, w, z1 - z0, V(0, -w / 2, z0))
    b.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(math.atan2(dy, dx)))
    b.translate(V(p0[0], p0[1], 0))
    return b


# ---------------------------------------------------------------------------------------------------- layout
def Layout():
    parts, c = Sto["Build"](MaskP)
    bare = max(parts[n].BoundBox.ZMax for n in ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1",
                                                 "EarMagnet2", "EarMagnet3") if n in parts)
    d = Sto["Layout"](c, bare)
    g = dict(d=d)
    g["Col"] = {"A": d["L2"], "B": d["L1"], "C": d["C"], "D": d["D"]}
    g["LibP"] = d["BarePitch"]
    g["CartP"] = d["CartPitch"]
    g["Combo"] = d["ComboPitch"]
    g["PulleyPD"] = P["PulleyTeeth"] * 2.0 / math.pi
    g["R"] = g["PulleyPD"] / 2
    g["BeltR0"] = P["PulleyOD"] / 2                   # belt back on the tooth tips (teeth not modelled)
    g["BeltR1"] = g["BeltR0"] + P["BeltT"]
    g["LibK"] = 2 * P["S0"] - P["NLib"] * g["LibP"]   # L-E: PA + PB = K
    g["LibPMin"] = P["S0"] - P["NLib"] * g["LibP"]
    g["LibPMax"] = P["S0"]
    g["CPMin"] = P["CPick"] - P["NCart"] * g["CartP"]
    g["CPMax"] = P["CPick"] - g["CartP"]
    g["DPMax"] = P["DEject"] - g["CartP"] - P["DLandGap"]
    g["DLandTop"] = P["DEject"] - P["DLandGap"]       # CHANGED, new: plate face of a cartridge landed on D at its highest
    # CHANGED, new: bottom of the grown head envelope at a library pick and at a C pick (both overlap D in plan)
    g["HeadBotLib"] = P["S0"] - g["LibP"] + g["Combo"] + SL["HeadLowZ0"] - P["HeadMargin"]
    g["HeadBotC"] = P["CPick"] + SL["HeadLowZ0"] - P["HeadMargin"]
    g["CartK"] = g["CPMin"] + g["DPMax"]              # C full and D empty
    g["LibFace"] = P["S0"] - g["LibP"] + g["Combo"]   # L-E LibFace: pick and place
    g["FlangeTopDrive"] = P["ShaftZ"] + P["FlangeOD"] / 2
    g["FlangeBotIdler"] = {t: z - P["FlangeOD"] / 2 for t, z in P["IdlerZ"].items()}
    g["LoopLen"] = {t: 2 * (z - P["ShaftZ"]) + math.pi * g["PulleyPD"] for t, z in P["IdlerZ"].items()}
    return g


def PadRange(g, key):
    if key in ("A", "B"):
        return g["LibPMin"], g["LibPMax"]
    if key == "C":
        return g["CPMin"], g["CPMax"]
    return g["CartK"] - g["CPMax"], g["DPMax"]


def Pads(g, tower, t):
    """Pad tops of both columns of a tower; t in 0..1 runs the first column from its low to its high end."""
    if tower == "lib":
        pa = g["LibPMin"] + t * (g["LibPMax"] - g["LibPMin"])
        return {"A": pa, "B": g["LibK"] - pa}
    pc = g["CPMin"] + t * (g["CPMax"] - g["CPMin"])
    return {"C": pc, "D": g["CartK"] - pc}


def LoopX(key):
    return P["LibShaftX"] if key in ("A", "B", "AB") else P["CartShaftX"]   # CHANGED (lane lib-alt): loop AB


# ---------------------------------------------------------------------------------------------------- worm stage
def WormStage(g, tower):
    """Housing halves, worm, wheel, bearings, coupler and motor, built in the local frame (u, v, z) and placed."""
    u0, u1 = P["Hu"]
    v0, v1 = P["Hv"] if tower == "lib" else PC["Hv"]       # CHANGED (lane cart-fixed): its own width for the cart
    z0, z1 = P["Hz"]
    zs, zw = P["ShaftZ"], P["ShaftZ"] + P["CentreDist"]
    # housing: outer block less the cavity, with bearing bores
    outer = Box(u0, u1, v0, v1, z0, z1)
    cav = Box(u0 + P["HLeftWall"], u1 - P["HMotorWall"], v0 + P["HWallV"], v1 - P["HWallV"], z0 + P["HFloor"],
              z1 - P["HRoof"])
    h = outer.cut(cav)
    rib = Box(P["RibU"][0], P["RibU"][1], v0 + P["HWallV"], v1 - P["HWallV"], P["RibZ0"], z1 - P["HRoof"])
    h = h.fuse(rib)
    b626, b608 = P["B626"], P["B608"]
    h = h.cut(CylX(b626[1] / 2, u0 - 1, u0 + P["HLeftWall"] + 1, 0, zw))          # left 626 bore
    h = h.cut(CylX(b626[1] / 2, P["RibU"][0] - 1, P["RibU"][1] + 1, 0, zw))         # rib 626 bore
    h = h.cut(CylY(b608[1] / 2, v0 - 1, v1 + 1, 0, zs))                             # both 608 bores
    h = h.cut(CylX(P["MotorPilotD"] / 2 + 0.1, u1 - P["HMotorWall"] - 1, u1 + 1, 0, zw))
    hs = P["MotorHoleSpacing"] / 2
    for dv in (-hs, hs):
        for dz in (-hs, hs):
            h = h.cut(CylX(1.7, u1 - P["HMotorWall"] - 1, u1 + 1, dv, zw + dz))
    h = h.removeSplitter()
    lowerKeep = Box(u0 - 1, u1 + 1, v0 - 1, v1 + 1, z0 - 1, P["SplitZ"]).fuse(
        Box(u1 - P["HMotorWall"], u1 + 1, v0 - 1, v1 + 1, z0 - 1, z1 + 1))
    lower = h.common(lowerKeep).removeSplitter()
    upper = h.cut(lowerKeep).removeSplitter()
    items = [("HousingLower", lower, "printed", TolYellow, "WormHousingLower"),
             ("HousingUpper", upper, "printed", TolYellow, "WormHousingUpper")]
    # wheel (teeth band centred on the worm, hub toward +v) and its roll pin hole
    wheel = RingY(P["WheelBore"] / 2, P["WheelOD"] / 2, -P["WheelFace"] / 2, P["WheelFace"] / 2, 0, zs).fuse(
        RingY(P["WheelBore"] / 2, P["WheelHubD"] / 2, P["WheelFace"] / 2, P["WheelFace"] / 2 + P["WheelHubL"], 0, zs))
    pinV = P["WheelFace"] / 2 + P["WheelHubL"] / 2
    pin = CylX(P["RollPinD"] / 2, -P["WheelHubD"] / 2, P["WheelHubD"] / 2, pinV, zs)
    wheel = wheel.cut(pin).removeSplitter()
    items += [("Wheel", wheel, "bought", TolBlue, None), ("RollPin", pin, "bought", Dark, None)]
    # worm on its shaft, two 626, coupler, motor
    worm = CylX(P["WormOD"] / 2, -P["WormL"] / 2, P["WormL"] / 2, 0, zw).cut(
        CylX(P["WormBore"] / 2, -P["WormL"] / 2 - 1, P["WormL"] / 2 + 1, 0, zw))
    cpl0 = u1 - P["HMotorWall"] - 1.0 - P["CouplerL"]
    wshaft = CylX(P["WormBore"] / 2, u0 + 1.0, cpl0 + P["CouplerL"] / 2, 0, zw)
    items += [("Worm", worm, "bought", Dark, None), ("WormShaft", wshaft, "bought", TolGrey, None)]
    for nm, ua in (("Bearing626Left", u0 + 1.0), ("Bearing626Rib", P["RibU"][0] + 1.0)):
        items.append((nm, CylX(b626[1] / 2, ua, ua + b626[2], 0, zw).cut(CylX(b626[0] / 2, ua - 1, ua + b626[2] + 1,
                                                                                0, zw)), "bought", TolGrey, None))
    cpl = CylX(P["CouplerD"] / 2, cpl0, cpl0 + P["CouplerL"], 0, zw).cut(
        CylX(P["WormBore"] / 2, cpl0 - 1, cpl0 + P["CouplerL"] / 2, 0, zw)).cut(
        CylX(P["MotorShaftD"] / 2, cpl0 + P["CouplerL"] / 2, cpl0 + P["CouplerL"] + 1, 0, zw))
    items.append(("Coupler", cpl, "bought", TolGrey, None))
    ms = P["MotorSide"] / 2
    motor = Box(u1, u1 + P["MotorL"], -ms, ms, zw - ms, zw + ms).fuse(
        CylX(P["MotorPilotD"] / 2, u1 - P["MotorPilotH"], u1, 0, zw)).fuse(
        CylX(P["MotorShaftD"] / 2, u1 - P["MotorShaftL"], u1 - P["MotorPilotH"], 0, zw))
    items.append(("Motor17HS08", motor, "bought", Dark, None))
    for nm, va in (("Bearing608WallLow", v0), ("Bearing608WallHigh", v1 - b608[2])):
        items.append((nm, RingY(b608[0] / 2, b608[1] / 2, va, va + b608[2], 0, zs), "bought", TolGrey, None))
    # place: rotate 180 deg about z for a motor on -x, then move the wheel axis to (shaft x, wheel plane y).
    # CHANGED (lane cart-fixed): the cartridge stage turns +90 deg instead (wheel axis along x, motor toward +y) and
    # its wheel plane sits at x = PC["WheelX"] on the loop centre y; sx, wy are then the wheel's x and the shaft's y
    if tower == "lib":
        sx, wy, sign = P["LibShaftX"], P["LibWheelY"], P["LibMotorSign"]
        ang = 180.0 if sign < 0 else 0.0
    else:
        sx, wy, sign = PC["WheelX"], CartLoopY(g), 1
        ang = PC["WormRot"]
    out = []
    for nm, shp, role, col, pk in items:
        s = shp.copy()
        if ang:
            s.rotate(V(0, 0, 0), V(0, 0, 1), ang)
        s.translate(V(sx, wy, 0))
        # CHANGED (v2): the cartridge housing is 1.5 mm narrower (PC["Hv"]), so its halves get their own STEP names;
        # with v1's shared names only the library housing was exported
        if pk and tower == "cart":
            pk += "Cart"
        out.append(Item("%s%s" % ("Lib" if tower == "lib" else "Cart", nm), "WormStage" + tower.capitalize(), s,
                        role, col, None, pk))
    return out, pin, sx, wy, ang


# ---------------------------------------------------------------------------------------------------- pulleys
def PulleyStack(g, key, z, idler):
    """Pulley (teeth and hub), its two flanges, and a collar (drive) or a spacer (idler) on the plain side."""
    x, yl = LoopX(key), P["LoopY"][key]
    hs = P["HubSide"][key]
    tw, fl = P["PulleyToothW"], P["FlangeT"]
    t0, t1 = yl - tw / 2, yl + tw / 2
    hub = (t0 - P["PulleyHubL"], t0) if hs < 0 else (t1, t1 + P["PulleyHubL"])
    pulley = RingY(P["ShaftD"] / 2, P["PulleyOD"] / 2, t0, t1, x, z).fuse(
        RingY(P["ShaftD"] / 2, P["PulleyHubD"] / 2, hub[0], hub[1], x, z)).removeSplitter()
    hubFace = t0 if hs < 0 else t1
    plainFace = t1 if hs < 0 else t0
    fh = (hubFace - fl, hubFace) if hs < 0 else (hubFace, hubFace + fl)
    fp = (plainFace, plainFace + fl) if hs < 0 else (plainFace - fl, plainFace)
    flHub = RingY(P["PulleyHubD"] / 2 + 0.1, P["FlangeOD"] / 2, fh[0], fh[1], x, z)
    flPlain = RingY(P["ShaftD"] / 2, P["FlangeOD"] / 2, fp[0], fp[1], x, z)
    outer = fp[1] if hs < 0 else fp[0]
    L = P["SpacerL"] if idler else P["CollarL"]
    od = P["SpacerOD"] if idler else P["CollarOD"]
    sp = (outer, outer + L) if hs < 0 else (outer - L, outer)
    keeper = RingY(P["ShaftD"] / 2, od / 2, sp[0], sp[1], x, z)
    tag = "Idler" if idler else "Drive"
    grp = "Loop" + key
    span = dict(hubEnd=(hub[0] if hs < 0 else hub[1]), plainEnd=(sp[1] if hs < 0 else sp[0]))
    return [Item("Pulley%s%s" % (tag, key), grp, pulley, "bought", TolGrey),
            Item("FlangeHub%s%s" % (tag, key), grp, flHub, "printed", TolGreen, None, "FlangeHubSide"),
            Item("FlangePlain%s%s" % (tag, key), grp, flPlain, "printed", TolGreen, None, "FlangePlainSide"),
            Item(("Spacer" if idler else "Collar") + "%s%s" % (tag, key), grp, keeper,
                 "printed" if idler else "bought", TolGrey, None, "IdlerSpacer" if idler else None)], span


# ---------------------------------------------------------------------------------------------------- library shaft
# CHANGED (v2): v1's IdlerBracket, RodsAndFeet, Carriage, Belt and bias plate builders are removed; no tower uses them.
def ShaftAndBlocks(g, tower, pin, sx, wy, ang):
    """The library's common shaft and its pillow block. Library only since lane cart-fixed (the cartridge shaft is
    in CartFixed)."""
    y0, y1 = P["LibShaftY"]
    shaft = CylY(P["ShaftD"] / 2, y0, y1, sx, P["ShaftZ"])
    pinW = pin.copy()
    if ang:
        pinW.rotate(V(0, 0, 0), V(0, 0, 1), ang)
    pinW.translate(V(sx, wy, 0))
    shaft = shaft.cut(pinW)
    grp = "Shaft" + tower.capitalize()
    items = [Item(("Lib" if tower == "lib" else "Cart") + "CommonShaft", grp, shaft, "bought", TolGrey)]
    b608 = P["B608"]
    # CHANGED (lane lib-alt): the library block stands on the base plate, is 10 thick and centres its 608
    for yb in P["LibShaftBlocks"]:
        t, w = LA["PillowT"], P["ShaftBlockW"] / 2
        z0 = LA["BaseT"]
        b0 = yb + (t - b608[2]) / 2
        blk = Box(sx - w, sx + w, yb, yb + t, z0, P["ShaftZ"] + b608[1] / 2 + 4).cut(
            CylY(b608[1] / 2, b0, b0 + b608[2], sx, P["ShaftZ"])).cut(
            CylY(P["ShaftD"] / 2 + 1, yb - 1, yb + t + 1, sx, P["ShaftZ"]))
        items.append(Item("ShaftBlock%s_y%.0f" % (tower.capitalize(), yb), grp, blk, "printed", TolYellow, None,
                          "ShaftBlockLib"))
        items.append(Item("Shaft608%s_y%.0f" % (tower.capitalize(), yb), grp,
                          RingY(b608[0] / 2, b608[1] / 2, b0, b0 + b608[2], sx, P["ShaftZ"]), "bought",
                          TolGrey))
    return items


# ---------------------------------------------------------------------------------------------------- moving parts
def RiserPoint(g, key):
    """CHANGED (lane lib-alt): the root of a library pad arm on its carriage plate; the reference cage's top-ring slot
    follows it (A about 84 deg, B about 276 deg). Library columns only (v2)."""
    return (LA["ArmX"][0] + LA["ArmX"][1]) / 2, LibCarriageY(key)["plateOut"]


def ArmAngle(g, key):
    if TowerOf(key) == "cart":
        return math.degrees(CartGeom(g)["Theta"][key])     # CHANGED (lane cart-fixed): the web's plane
    cx, cy = g["Col"][key]
    rx, ry = RiserPoint(g, key)
    return math.degrees(math.atan2(ry - cy, rx - cx))


def FreeRun(g, key):
    """CHANGED (lane cart-fixed): for C or D, the run of the shared loop that the other column clamps, whole height;
    it passes on the far side of the spine. The library's free-run check is in Checks (its loop has no free run)."""
    q = CartGeom(g)
    y0, y1 = q["RunY"]["D" if key == "C" else "C"]
    return Box(q["BeltX0"], q["BeltX1"], y0, y1, P["ShaftZ"], PC["IdlerZ"])


# ---------------------------------------------------------------------------------------------------- library tower
# ADDED (lane lib-alt): the shared library tower: spine, fin, rails, base plate, head, idler, carriages, one belt.
def LibCarriageY(key):
    """y planes of one library carriage: spine face, rail top, block faces, plate faces (A on -y, B on +y)."""
    s = -1 if key == "A" else 1
    face = LA["LoopY"] + s * LA["SpineH"] / 2
    d = dict(sign=s, face=face, railTop=face + s * LA["RailH"], blockIn=face + s * LA["BlockH1"],
             blockOut=face + s * LA["BlockH"])
    d["plateIn"] = d["blockOut"]
    d["plateOut"] = d["blockOut"] + s * LA["PlateT"]
    return d


def YR(a, b):
    return min(a, b), max(a, b)


def LibTabX(g, key):
    """Belt clamp tab x range: on the inner face of its run (A: -x run, B: +x run)."""
    xs = P["LibShaftX"]
    if key == "A":
        return xs - g["BeltR0"], xs - g["BeltR0"] + LA["TabT"]
    return xs + g["BeltR0"] - LA["TabT"], xs + g["BeltR0"]


def LibFixed(g):
    """Fixed parts of the shared library tower (the worm stage and the shaft come from WormStage/ShaftAndBlocks)."""
    items = []
    grp = "LibTower"
    xs, yb = P["LibShaftX"], LA["LoopY"]
    drv, dspan = PulleyStack(g, "AB", P["ShaftZ"], False)
    idl, ispan = PulleyStack(g, "AB", IdlerZ("AB"), True)
    items += drv + idl
    x0, x1 = LA["SpineX"]
    h, w = LA["SpineH"], LA["SpineWall"]
    z0, z1 = LA["SpineZ0"], LA["HeadZ0"]
    y0, y1 = yb - h / 2, yb + h / 2
    tube = Box(x0, x1, y0, y1, z0, z1).cut(Box(x0 + w, x1 - w, y0 + w, y1 - w, z0 - 1, z1 + 1))
    items.append(Item("SpineTube", grp, tube, "bought", TolGrey))
    # fin: polygon in the y-z plane on the spine's -x face
    ft, kz = LA["FinT"], LA["FinKneeZ"]
    fy0, fy1 = LA["FinY"]
    py = [(LA["FinFootY"][0], LA["BaseT"]), (LA["FinFootY"][1], LA["BaseT"]), (fy1, kz), (fy1, z1), (fy0, z1),
          (fy0, kz)]
    wire = Part.makePolygon([V(x0 - ft, y, z) for y, z in py] + [V(x0 - ft, py[0][0], py[0][1])])
    fin = Part.Face(wire).extrude(V(ft, 0, 0))
    items.append(Item("SpineFin", grp, fin, "cut", TolYellow, None, "LibSpineFin"))
    # rails, one per spine face
    for key in ("A", "B"):
        c = LibCarriageY(key)
        ra, rb = YR(c["face"], c["railTop"])
        items.append(Item("Rail" + key, grp, Box(LA["RailX"] - LA["RailW"] / 2, LA["RailX"] + LA["RailW"] / 2, ra, rb,
                                                 LA["RailZ"][0], LA["RailZ"][1]), "bought", TolGrey))
    # base plate: under the fin foot and the spine, clear of the worm housing (y <= 160 for x >= 77), and under the
    # pillow block
    bx0 = x0 - ft
    pb = P["LibShaftBlocks"][0]
    base = Box(bx0, 76.0, LA["FinFootY"][0], LA["FinFootY"][1], 0, LA["BaseT"]).fuse(
        Box(76.0, x1, 161.0, LA["FinFootY"][1], 0, LA["BaseT"])).fuse(
        Box(x1, xs + P["ShaftBlockW"] / 2, pb - 5.0, pb + LA["PillowT"] + 1.0, 0, LA["BaseT"])).removeSplitter()
    items.append(Item("LibBasePlate", grp, base, "cut", TolYellow, None, "LibBasePlate"))
    # idler: sliders with 608s on the inner faces of two cheeks; cheeks hang from the head plate
    b608 = P["B608"]
    zi = IdlerZ("AB")
    cz0, cz1 = CheekZ("AB")
    hubEnd, plainEnd = ispan["hubEnd"], ispan["plainEnd"]
    sl = {"hub": (hubEnd - 1.0 - LA["SliderT"], hubEnd - 1.0), "plain": (plainEnd, plainEnd + LA["SliderT"])}
    ch = {"hub": (sl["hub"][0] - LA["CheekT"], sl["hub"][0]), "plain": (sl["plain"][1], sl["plain"][1] + LA["CheekT"])}
    for side in ("hub", "plain"):
        sa, sb = sl[side]
        slider = Box(xs - LA["SliderW"] / 2, xs + LA["SliderW"] / 2, sa, sb, zi - LA["SliderH"] / 2,
                     zi + LA["SliderH"] / 2).cut(CylY(b608[1] / 2, sa - 1, sb + 1, xs, zi))
        items.append(Item("IdlerSlider_" + side, grp, slider, "printed", TolGreen, None, "LibIdlerSlider"))
        ba, bb = (sb - b608[2], sb) if side == "hub" else (sa, sa + b608[2])
        items.append(Item("Idler608_" + side, grp, RingY(b608[0] / 2, b608[1] / 2, ba, bb, xs, zi), "bought", TolGrey))
        ca, cb = ch[side]
        items.append(Item("IdlerCheek_" + side, grp, Box(LA["CheekX"][0], LA["CheekX"][1], ca, cb, cz0, cz1), "cut",
                          TolYellow, None, "LibIdlerCheek"))
    items.append(Item("IdlerAxleAB", grp, CylY(P["ShaftD"] / 2, sl["hub"][1] - b608[2], sl["plain"][0] + b608[2],
                                               xs, zi), "bought", TolGrey))
    # head plate: narrow over the spine and fin (clear of the carriage plates and B's label ear), wide over the cheeks
    hz0, hz1 = z1, z1 + LA["HeadT"]
    head = Box(bx0, LA["HeadWideX"], LA["HeadNarrowY"][0], LA["HeadNarrowY"][1], hz0, hz1).fuse(
        Box(LA["HeadWideX"], LA["CheekX"][1], ch["hub"][0], ch["plain"][1], hz0, hz1)).removeSplitter()
    items.append(Item("LibHeadPlate", grp, head, "cut", TolYellow, None, "LibHeadPlate"))
    geo = dict(slider=sl, cheek=ch, head=(hz0, hz1), dspan=dspan, ispan=ispan)
    return items, geo


def LibCarriage(g, key, pad):
    """One library carriage at pad top 'pad': two blocks, plate, belt tab, arm, pad disc and ring (A: bias bar)."""
    c = LibCarriageY(key)
    cx, cy = g["Col"][key]
    grp, items = "Moving" + key, []
    # blocks
    top = pad - LA["BlockTopDrop"]
    rx0, rx1 = LA["RailX"] - LA["RailW"] / 2, LA["RailX"] + LA["RailW"] / 2
    ya, yb_ = YR(c["blockIn"], c["blockOut"])
    ra, rb = YR(c["face"], c["railTop"])
    for n in range(2):
        zt = top - n * LA["BlockPitch"]
        blk = Box(LA["RailX"] - LA["BlockW"] / 2, LA["RailX"] + LA["BlockW"] / 2, ya, yb_, zt - LA["BlockL"], zt).cut(
            Box(rx0, rx1, ra - 1, rb, zt - LA["BlockL"] - 1, zt + 1))
        items.append(Item("Block%s%d" % (key, n + 1), grp, blk, "bought", TolGrey, key))
    # plate: upper part over the blocks, lower part across to the tab (A: also to the bias bar's end)
    zc = pad - ClampDrop(key)
    tz0, tz1 = zc - LA["TabH"] / 2, zc + LA["TabH"] / 2
    tx0, tx1 = LibTabX(g, key)
    pa, pb = YR(c["plateIn"], c["plateOut"])
    ux0, ux1 = LA["UpperX"]
    upper = Box(ux0, ux1, pa, pb, pad - LA["LowerTopDrop"], pad - LA["PlateTopDrop"])
    if key == "A":
        lower = Box(ux0, LA["BiasX"][1], pa, pb, pad - LA["BiasBotDrop"], pad - LA["LowerTopDrop"])
    else:
        lower = Box(ux0, tx1, pa, pb, tz0, pad - LA["LowerTopDrop"])
    plate = upper.fuse(lower).removeSplitter()
    role = "steel" if key == "A" else "cut"
    items.append(Item("CarriagePlate" + key, grp, plate, role, Dark if key == "A" else TolBlue, key,
                      "LibCarriagePlate" + key))
    yBelt0, yBelt1 = LA["LoopY"] - P["BeltW"] / 2, LA["LoopY"] + P["BeltW"] / 2
    if key == "A":
        bias = Box(LA["BiasX"][0], LA["BiasX"][1], c["plateIn"], LA["BiasY1"], pad - LA["BiasBotDrop"],
                   pad - LA["LowerTopDrop"])
        items.append(Item("BiasBarA", grp, bias, "steel", Dark, key, "LibBiasBar"))
        tab = Box(tx0, tx1, LA["BiasY1"], yBelt1 + 1.0, tz0, tz1)
    else:
        tab = Box(tx0, tx1, yBelt0 - 1.0, c["plateIn"], tz0, tz1)
    items.append(Item("CarriageTab" + key, grp, tab, "steel" if key == "A" else "cut", TolBlue, key, "LibTab" + key))
    # arm (y-z plane) from the plate's outer face to past the pad centre, under the pad disc
    padT = LA["PadDiscT"] + LA["PadRingT"]
    ay = (cy - LA["ArmReach"], c["plateOut"]) if key == "A" else (c["plateOut"], cy + LA["ArmReach"])
    arm = Box(LA["ArmX"][0], LA["ArmX"][1], ay[0], ay[1], pad - padT - LA["ArmD"], pad - padT)
    items.append(Item("PadArm" + key, grp, arm, "cut", TolGreen, key, "LibPadArm"))
    disc = Cyl(P["LibPadR1"], pad - padT, pad - LA["PadRingT"], cx, cy).cut(
        Cyl(LA["PadHoleR"], pad - padT - 1, pad + 1, cx, cy))
    ring = Cyl(P["LibPadR1"], pad - LA["PadRingT"], pad, cx, cy).cut(Cyl(P["LibPadR0"], pad - padT, pad + 1, cx, cy))
    items.append(Item("PadDisc" + key, grp, disc, "cut", TolGreen, key, "LibPadDisc"))
    items.append(Item("PadRing" + key, grp, ring, "cut", TolGreen, key, "LibPadRing"))
    return items


def LibBelt(g, pads):
    """The one library loop: arcs, the -x run cut at A's tab, the +x run cut at B's tab. Mover A (it moves with both)."""
    xs, yb = P["LibShaftX"], LA["LoopY"]
    r0, r1 = g["BeltR0"], g["BeltR1"]
    y0, y1 = yb - P["BeltW"] / 2, yb + P["BeltW"] / 2
    zb, zt = P["ShaftZ"], IdlerZ("AB")

    def Run(side, za, zb_):
        xa, xb = sorted((xs + side * r0, xs + side * r1))
        return Box(xa, xb, y0, y1, za, zb_)

    lowArc = RingY(r0, r1, y0, y1, xs, zb).common(Box(xs - r1 - 1, xs + r1 + 1, y0 - 1, y1 + 1, zb - r1 - 1, zb))
    topArc = RingY(r0, r1, y0, y1, xs, zt).common(Box(xs - r1 - 1, xs + r1 + 1, y0 - 1, y1 + 1, zt, zt + r1 + 1))
    belt = lowArc.fuse(topArc)
    h = LA["TabH"] / 2
    for key, side in (("A", -1), ("B", 1)):
        zc = pads[key] - ClampDrop(key)
        belt = belt.fuse(Run(side, zb, zc - h)).fuse(Run(side, zc + h, zt))
    return [Item("BeltAB", "MovingA", belt.removeSplitter(), "belt", TolRed, "A")]


def LibMoving(g, t):
    pads = Pads(g, "lib", t)
    out = LibCarriage(g, "A", pads["A"]) + LibCarriage(g, "B", pads["B"]) + LibBelt(g, pads)
    return out, pads


# ---------------------------------------------------------------------------------------------------- cartridge tower
# CHANGED, new (lane cart-fixed): the shared cartridge tower. See the header and PC.
def RingX(ri, ro, x0, x1, y, z):
    s = CylX(ro, x0, x1, y, z)
    return s.cut(CylX(ri, x0 - 1, x1 + 1, y, z)) if ri > 0 else s


def CartLoopY(g):
    """The loop's centre y: midway between C and D (their tubes are 4 mm apart there at x 196)."""
    return (g["Col"]["C"][1] + g["Col"]["D"][1]) / 2


def CartGeom(g):
    """Derived plan and height values of the shared tower, and the web profile of each column."""
    q = {}
    yL = CartLoopY(g)
    q["yL"] = yL
    r0, r1 = g["BeltR0"], g["BeltR1"]
    q["BeltX0"], q["BeltX1"] = PC["BeltX"] - P["BeltW"] / 2, PC["BeltX"] + P["BeltW"] / 2
    q["RunY"] = {"D": (yL - r1, yL - r0), "C": (yL + r0, yL + r1)}
    q["Sgn"] = {"D": -1.0, "C": 1.0}
    q["SpineX"] = (PC["SpineX1"] - PC["SpineBX"], PC["SpineX1"])
    q["SpineY"] = (yL - PC["SpineBY"] / 2, yL + PC["SpineBY"] / 2)
    q["Face"] = {"D": q["SpineY"][0], "C": q["SpineY"][1]}
    q["BlockTop"] = {k: q["Face"][k] + q["Sgn"][k] * PC["BlkH"] for k in "CD"}
    q["PlateOut"] = {k: q["BlockTop"][k] + q["Sgn"][k] * PC["PlateT"] for k in "CD"}
    q["BaseTop"] = PC["BasePostZ1"] + PC["BaseBarT"]
    q["IdlerY"] = {"D": yL - r0 + PC["IdToothR"], "C": yL + r0 - PC["IdToothR"]}
    q["IdlerBot"] = PC["IdlerZ"] - PC["IdFlangeR"]
    q["CarH"] = PC["PlateH"] + 2 * PC["ClampH"]
    q["BeltPt"] = {k: (PC["BeltX"], sum(q["RunY"][k]) / 2) for k in "CD"}
    q["HousingX1"] = PC["WheelX"] - PC["Hv"][0]     # the turned housing's +x face (local v -> x = WheelX - v)
    q["RailPt"] = {k: (PC["RailX"], q["Face"][k] + q["Sgn"][k] * PC["RailHR"] / 2) for k in "CD"}
    q["Theta"], q["Web"] = {}, {}
    for k in "CD":
        cx, cy = g["Col"][k]
        ym = (q["BlockTop"][k] + q["PlateOut"][k]) / 2
        th = math.atan2(ym - cy, PC["WebAimX"] - cx)
        q["Theta"][k] = th
        c, sn = math.cos(th), abs(math.sin(th))
        h = PC["WebT"] / 2
        d = ClampDrop(k)
        p0, p1 = PadRange(g, k)
        w = dict(d=d)
        # the tall part (up to the pad) ends 1 mm short of the idlers' -x face; the root (down to the plate's
        # bottom) starts 1.5 mm past the housing's +x face; between them the web is a neck from the plate top to the
        # inner part's bottom. Inner part: from the pad down to Din, which keeps it 1.5 over the housing at the
        # lowest pad
        w["sT"] = (PC["IdX"][0] - 1.0 - h * sn - cx) / c
        w["sH"] = (q["HousingX1"] + 1.5 + h * sn - cx) / c
        w["sEnd"] = (abs(q["BlockTop"][k] - cy) - h * math.cos(th)) / sn
        w["Din"] = p0 - (PC["HousingTop"] + 1.5)
        w["Top2"] = -d + PC["PlateH"] / 2
        w["Bot2"] = -d - PC["PlateH"] / 2
        if not (w["sT"] < w["sH"] < w["sEnd"]) or not (w["Top2"] > -w["Din"]):
            raise ValueError("web of %s does not close: %s" % (k, w))
        q["Web"][k] = w
    return q


def WebDepth(w, s):
    """Web depth at s (mm along the arm from the column axis toward the spine)."""
    top = -PC["PadT"] if s <= w["sT"] else w["Top2"]
    bot = -w["Din"] if s <= w["sH"] else w["Bot2"]
    return top - bot


def WebSolid(g, q, key, pad):
    w = q["Web"][key]
    cx, cy = g["Col"][key]
    pt = PC["PadT"]
    pts = [(PC["WebFar"], -pt), (w["sT"], -pt), (w["sT"], w["Top2"]), (w["sEnd"], w["Top2"]),
           (w["sEnd"], w["Bot2"]), (w["sH"], w["Bot2"]), (w["sH"], -w["Din"]), (PC["WebFar"], -w["Din"])]
    wire = Part.makePolygon([V(s, 0, z) for s, z in pts] + [V(pts[0][0], 0, pts[0][1])])
    sol = Part.Face(wire).extrude(V(0, PC["WebT"], 0))
    sol.translate(V(0, -PC["WebT"] / 2, pad))
    sol.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(q["Theta"][key]))
    sol.translate(V(cx, cy, 0))
    return sol


def PlateSolid(g, q, key, z0, z1):
    """Carriage plate: on the block's top face, its -x end cut along the tube keep-out (r TubeKeep)."""
    cx, cy = g["Col"][key]
    ya, yb = q["BlockTop"][key], q["PlateOut"][key]
    xa = cx + math.sqrt(PC["TubeKeep"] ** 2 - (ya - cy) ** 2)
    xb = cx + math.sqrt(PC["TubeKeep"] ** 2 - (yb - cy) ** 2)
    x1 = PC["SpineX1"]
    pts = [(xa, ya), (x1, ya), (x1, yb), (xb, yb)]
    wire = Part.makePolygon([V(x, y, z0) for x, y in pts] + [V(pts[0][0], pts[0][1], z0)])
    return Part.Face(wire).extrude(V(0, 0, z1 - z0))


def CartCarriage(g, key, pad):
    """Carriage of C or D: plate and web (one machined 6061 part), pad, MGN9H block, two belt-end clamps."""
    q = CartGeom(g)
    zc = pad - ClampDrop(key)
    hp = PC["PlateH"] / 2
    plate = PlateSolid(g, q, key, zc - hp, zc + hp)
    car = plate.fuse(WebSolid(g, q, key, pad)).removeSplitter()
    cx, cy = g["Col"][key]
    items = [Item("Carriage" + key, "Moving" + key, car, "cut", TolBlue, key, "CarriageArm" + key)]
    items.append(Item("Pad" + key, "Moving" + key, Cyl(PC["PadR"], pad - PC["PadT"], pad, cx, cy), "cut", TolGreen,
                      key, "PadCart"))
    # blocks: from the top face to H1 off the spine face, notched round the rail with 0.2 clearance; two blocks
    # BlkGap apart, centred on the plate
    f, sg = q["Face"][key], q["Sgn"][key]
    y0, y1 = sorted((q["BlockTop"][key], f + sg * PC["BlkH1"]))
    bx = PC["RailX"]
    ry0, ry1 = sorted((f + sg * (PC["RailHR"] + 0.2), f - sg * 1.0))
    for n, zb in enumerate(BlockZ(zc)):
        blk = Box(bx - PC["BlkW"] / 2, bx + PC["BlkW"] / 2, y0, y1, zb - PC["BlkL"] / 2, zb + PC["BlkL"] / 2)
        blk = blk.cut(Box(bx - PC["RailWR"] / 2 - 0.2, bx + PC["RailWR"] / 2 + 0.2, ry0, ry1, zb - PC["BlkL"],
                          zb + PC["BlkL"]))
        items.append(Item("Block%s%d" % (key, n + 1), "Moving" + key, blk, "bought", Dark, key))
    py0, py1 = sorted((q["BlockTop"][key], q["PlateOut"][key]))
    for n, (za, zb) in enumerate(((zc + hp, zc + hp + PC["ClampH"]), (zc - hp - PC["ClampH"], zc - hp))):
        items.append(Item("CarriageClamp%s%d" % (key, n + 1), "Moving" + key,
                          Box(PC["ClampX"][0], PC["ClampX"][1], py0, py1, za, zb), "cut", TolGrey, key, "BeltClamp"))
    return items


def BlockZ(zc):
    """Centres of a carriage's blocks."""
    s = PC["BlkL"] + PC["BlkGap"]
    return [zc + s * (i - (PC["BlkN"] - 1) / 2.0) for i in range(PC["BlkN"])]


def CartBelt(g, key, pad):
    """The run that carriage key clamps: drive to the carriage's bottom clamp, its top clamp to the idler."""
    q = CartGeom(g)
    zc = pad - ClampDrop(key)
    h = PC["PlateH"] / 2 + PC["ClampH"]
    y0, y1 = q["RunY"][key]
    belt = Box(q["BeltX0"], q["BeltX1"], y0, y1, P["ShaftZ"], zc - h).fuse(
        Box(q["BeltX0"], q["BeltX1"], y0, y1, zc + h, PC["IdlerZ"]))
    return [Item("Belt" + key, "Moving" + key, belt, "belt", TolRed, key)]


def CartFixed(g):
    """Fixed parts of the shared cartridge tower."""
    q = CartGeom(g)
    yL, zs, zi = q["yL"], P["ShaftZ"], PC["IdlerZ"]
    items = []
    ws, pin, sx, wy, ang = WormStage(g, "cart")
    items += ws
    pinW = pin.copy()
    pinW.rotate(V(0, 0, 0), V(0, 0, 1), ang)
    pinW.translate(V(sx, wy, 0))
    items.append(Item("CartCommonShaft", "ShaftCart", CylX(P["ShaftD"] / 2, PC["ShaftX"][0], PC["ShaftX"][1], yL,
                                                           zs).cut(pinW), "bought", TolGrey))
    # drive pulley (TRM4105_0, hub toward +x) and its two printed flanges
    pul = RingX(P["ShaftD"] / 2, P["PulleyOD"] / 2, PC["DriveTeethX"][0], PC["DriveTeethX"][1], yL, zs).fuse(
        RingX(P["ShaftD"] / 2, P["PulleyHubD"] / 2, PC["DriveHubX"][0], PC["DriveHubX"][1], yL, zs)).removeSplitter()
    items.append(Item("PulleyDriveCD", "LoopCD", pul, "bought", TolGrey))
    items.append(Item("FlangePlainDriveCD", "LoopCD", RingX(P["ShaftD"] / 2, P["FlangeOD"] / 2,
                                                            PC["DrivePlainFlangeX"][0], PC["DrivePlainFlangeX"][1],
                                                            yL, zs), "printed", TolGreen, None, "FlangePlainSide"))
    items.append(Item("FlangeHubDriveCD", "LoopCD", RingX(P["PulleyHubD"] / 2 + 0.1, P["FlangeOD"] / 2,
                                                          PC["DriveHubFlangeX"][0], PC["DriveHubFlangeX"][1], yL,
                                                          zs), "printed", TolGreen, None, "FlangeHubSide"))
    # the parts of the belt that do not move: the arc under the drive pulley, the wraps over both idlers, the span
    r0, r1 = g["BeltR0"], g["BeltR1"]
    bx0, bx1 = q["BeltX0"], q["BeltX1"]
    t0, t1 = PC["IdToothR"], PC["IdToothR"] + P["BeltT"]
    yd, yc = q["IdlerY"]["D"], q["IdlerY"]["C"]
    arcs = RingX(r0, r1, bx0, bx1, yL, zs).common(Box(bx0 - 1, bx1 + 1, yL - r1 - 1, yL + r1 + 1, zs - r1 - 1, zs))
    arcs = arcs.fuse(RingX(t0, t1, bx0, bx1, yd, zi).common(Box(bx0 - 1, bx1 + 1, yd - t1 - 1, yd, zi, zi + t1 + 1)))
    arcs = arcs.fuse(RingX(t0, t1, bx0, bx1, yc, zi).common(Box(bx0 - 1, bx1 + 1, yc, yc + t1 + 1, zi, zi + t1 + 1)))
    arcs = arcs.fuse(Box(bx0, bx1, yd, yc, zi + t0, zi + t1))
    items.append(Item("BeltArcsCD", "LoopCD", arcs.removeSplitter(), "belt", TolRed))
    # idlers, axles, nuts
    ix0, ix1, ft = PC["IdX"][0], PC["IdX"][1], PC["IdFlangeT"]
    for n, yi in enumerate((yd, yc)):
        idl = RingX(PC["IdBoreR"], PC["IdToothR"], ix0 + ft, ix1 - ft, yi, zi).fuse(
            RingX(PC["IdBoreR"], PC["IdFlangeR"], ix0, ix0 + ft, yi, zi)).fuse(
            RingX(PC["IdBoreR"], PC["IdFlangeR"], ix1 - ft, ix1, yi, zi)).removeSplitter()
        items.append(Item("IdlerPulleyCD%d" % (n + 1), "LoopCD", idl, "bought", TolGrey))
        items.append(Item("IdlerAxleCD%d" % (n + 1), "LoopCD", CylX(PC["IdBoreR"], PC["AxleNutX"][0], PC["HeadX"][1],
                                                                   yi, zi), "bought", TolGrey))
        items.append(Item("IdlerNutCD%d" % (n + 1), "LoopCD", RingX(PC["IdBoreR"], PC["AxleNutR"], PC["AxleNutX"][0],
                                                                   PC["AxleNutX"][1], yi, zi), "bought", Dark))
    # idler head on the spine's top
    hx0, hx1 = PC["HeadX"]
    hy0, hy1 = PC["HeadY"]
    head = Box(hx0, hx1, hy0, hy1, PC["SpineTop"], PC["HeadZ1"]).fuse(
        Box(hx0, hx1, hy0, PC["HeadLugY1"], PC["HeadZ1"], PC["HeadLugZ1"]))
    for yi in (yd, yc):
        head = head.cut(CylX(PC["IdBoreR"], hx0 - 1, hx1 + 1, yi, zi))
    items.append(Item("IdlerHeadCD", "TowerCD", head.removeSplitter(), "cut", TolYellow, None, "IdlerHeadCD"))
    # spine, rails, base
    sx0, sx1 = q["SpineX"]
    sy0, sy1 = q["SpineY"]
    bt = q["BaseTop"]
    items.append(Item("CartSpine", "TowerCD", Box(sx0, sx1, sy0, sy1, bt, PC["SpineTop"]), "cut", Dark, None,
                      "CartSpine"))
    for k in "CD":
        f, sg = q["Face"][k], q["Sgn"][k]
        ry0, ry1 = sorted((f, f + sg * PC["RailHR"]))
        items.append(Item("Rail" + k, "TowerCD", Box(PC["RailX"] - PC["RailWR"] / 2, PC["RailX"] + PC["RailWR"] / 2,
                                                     ry0, ry1, bt, PC["SpineTop"]), "bought", TolGrey))
    by0, by1 = PC["BasePostY"][0][0], PC["BasePostY"][1][1]
    for n, (y0, y1) in enumerate(PC["BasePostY"]):
        items.append(Item("BasePostCD%d" % (n + 1), "TowerCD", Box(sx0, sx1, y0, y1, 0.0, PC["BasePostZ1"]), "cut",
                          Dark, None, "BasePost"))
    bar = Box(sx0, sx1, by0, by1, PC["BasePostZ1"], bt)
    m = PC["SlotMargin"]
    for k in "CD":
        y0, y1 = q["RunY"][k]
        bar = bar.cut(Box(bx0 - m, bx1 + m, y0 - m, y1 + m, PC["BasePostZ1"] - 1, bt + 1))
    items.append(Item("BaseBarCD", "TowerCD", bar.removeSplitter(), "cut", Dark, None, "BaseBar"))
    # top tie and front post
    fx0, fx1, fy0, fy1 = PC["FrontPost"]
    items.append(Item("TopTieCD", "TowerCD", Box(PC["TieX"][0], PC["TieX"][1], fy1, hy0, PC["TieZ"][0],
                                                 PC["TieZ"][1]), "cut", TolYellow, None, "TopTie"))
    items.append(Item("FrontPostCD", "TowerCD", Box(fx0, fx1, fy0, fy1, 0.0, PC["FrontPostZ1"]), "cut", Dark, None,
                      "FrontPost"))
    return items


# ---------------------------------------------------------------------------------------------------- references
def References(g):
    items = []
    for key in ("A", "B"):
        cx, cy = g["Col"][key]
        arm = ArmAngle(g, key)
        for a in (0.0, 120.0, 240.0):
            t = math.radians(a)
            for s in (-1, 1):
                rx = cx + P["CageRodR"] * math.cos(t) - s * P["CageRodT"] * math.sin(t)
                ry = cy + P["CageRodR"] * math.sin(t) + s * P["CageRodT"] * math.cos(t)
                items.append(Item("CageRod%s_%03.0f%s" % (key, a, "p" if s > 0 else "m"), "Ref" + key,
                                  Cyl(P["CageRodD"] / 2, P["CageZ0"], P["CageRingZ"][0], rx, ry), "ref", TolGrey))
        ring = Cyl(P["CageRingR"][1], P["CageRingZ"][0], P["CageRingZ"][1], cx, cy).cut(
            Cyl(P["CageRingR"][0], P["CageRingZ"][0] - 1, P["CageRingZ"][1] + 1, cx, cy))
        wedge = Part.makeCylinder(P["CageRingR"][1] + 5, P["CageRingZ"][1] - P["CageRingZ"][0] + 2,
                                  V(cx, cy, P["CageRingZ"][0] - 1), V(0, 0, 1), 24.0)
        wedge.rotate(V(cx, cy, 0), V(0, 0, 1), arm - 12.0)
        items.append(Item("CageRing" + key, "Ref" + key, ring.cut(wedge), "ref", TolGrey))
        sp = Cyl(15.0, P["SpiderZ"][0], P["SpiderZ"][1], cx, cy)
        for a in (0.0, 120.0, 240.0):
            sp = sp.fuse(Bar((cx, cy), (cx + P["SpiderR"] * math.cos(math.radians(a)),
                                        cy + P["SpiderR"] * math.sin(math.radians(a))), P["SpiderArmW"],
                             P["SpiderZ"][0], P["SpiderZ"][1]))
        items.append(Item("Spider" + key, "Ref" + key, sp, "ref", TolGrey))
        w = P["SpiderPostW"] / 2
        items.append(Item("SpiderPost" + key, "Ref" + key, Box(cx - w, cx + w, cy - w, cy + w, 0, P["SpiderZ"][0]),
                          "ref", TolGrey))
    rb, ro = P["TubeBore"] / 2, P["TubeBore"] / 2 + P["TubeWall"]
    for key, rim in (("C", P["CPick"] - g["CartP"] - 1.0), ("D", g["DLandTop"])):
        cx, cy = g["Col"][key]
        tube = Cyl(ro, P["TubeZ0"], rim, cx, cy).cut(Cyl(rb, P["TubeZ0"] - 1, rim + 1, cx, cy))
        if key == "D":
            # CHANGED, new (lane cart-d): 45 deg lead-in on the inside of D's rim, inside the 2 mm wall
            ch = P["DRimChamfer"]
            tube = tube.cut(Part.makeCone(rb, rb + ch + 0.5, ch + 0.5, V(cx, cy, rim - ch)))
        a = ArmAngle(g, key)
        slot = Part.makeBox(ro + 5, P["TubeSlotW"], rim - P["TubeZ0"] + 2, V(0, -P["TubeSlotW"] / 2, P["TubeZ0"] - 1))
        slot.rotate(V(0, 0, 0), V(0, 0, 1), a)
        slot.translate(V(cx, cy, 0))
        tube = tube.cut(slot)
        items.append(Item("Tube" + key, "Ref" + key, tube.removeSplitter(), "ref", TolGrey))
    return items


def StackZones(g):
    """Where masks and cartridges can be, over every state: frame r 56, three ears to r 66.5 and the label ear's three
    seatings (build_mask_stowage.py LabelEarBoxes) from the lowest pad to S0 for the library columns; the plate
    (r 54.5) from the lowest pad to the top for C and D. Item.Group carries the column key as 'Zone<key>'."""
    items = []
    frameR, earR = CartP["FrameOD"] / 2, CartP["LobeEarOuterR"]
    for key in ("A", "B"):
        cx, cy = g["Col"][key]
        z0, z1 = g["LibPMin"], P["S0"]
        z = Cyl(frameR, z0, z1, cx, cy)
        for a in (0.0, 120.0, 240.0):
            t = math.radians(a)
            z = z.fuse(Bar((cx + (frameR - 2) * math.cos(t), cy + (frameR - 2) * math.sin(t)),
                           (cx + earR * math.cos(t), cy + earR * math.sin(t)), 9.0, z0, z1))
        for b in Sto["LabelEarBoxes"](cx, cy):
            z = z.fuse(Box(b[0], b[1], b[2], b[3], z0, z1))
        items.append(Item("StackZone" + key, "Zone" + key, z.removeSplitter(), "zone", TolCyan))
    plateR = CartP["PlateOD"] / 2
    for key, z0, z1 in (("C", g["CPMin"], P["CPick"]), ("D", g["CartK"] - g["CPMax"], g["DPMax"] + g["CartP"])):
        cx, cy = g["Col"][key]
        items.append(Item("StackZone" + key, "Zone" + key, Cyl(plateR, z0, z1, cx, cy), "zone", TolCyan))
    return items


# ---------------------------------------------------------------------------------------------------- assembly
def Fixed(g):
    items = []
    # CHANGED (v2): both towers are shared towers, each with ONE loop. The library worm stage is v1's, unchanged, on
    # the 100 mm library shaft; the library tower is LibFixed (lane lib-alt). The cartridge worm stage is turned and
    # built, with its shaft, drive pulley, idlers, spine and bracing, in CartFixed (lane cart-fixed). v1's four loops,
    # eight guide rods with their printed feet and four idler brackets are gone, so no bracket list is returned.
    ws, pin, sx, wy, ang = WormStage(g, "lib")
    items += ws
    items += ShaftAndBlocks(g, "lib", pin, sx, wy, ang)
    libItems, libGeo = LibFixed(g)
    g["LibGeo"] = libGeo
    items += libItems
    items += CartFixed(g)
    brackets = {}
    refs = References(g) + StackZones(g)
    # CHANGED (lane cart-d): D's tube keeps its whole wall; the notch for D's idler bracket is gone (narrower bracket)
    notch = None
    return items, refs, brackets, notch


def Moving(g, tower, t):
    """CHANGED (v2): the library's moving parts are LibMoving (lane lib-alt), the cartridge tower's CartCarriage and
    CartBelt (lane cart-fixed); v1's Carriage and Belt are gone."""
    if tower == "lib":
        return LibMoving(g, t)
    pads = Pads(g, tower, t)
    out = []
    for key, pad in pads.items():
        out += CartCarriage(g, key, pad) + CartBelt(g, key, pad)
    return out, pads


# ---------------------------------------------------------------------------------------------------- checks
def Near(a, b, gap):
    ba, bb = a.BoundBox, b.BoundBox
    return not (ba.XMax + gap < bb.XMin or bb.XMax + gap < ba.XMin or ba.YMax + gap < bb.YMin or
                bb.YMax + gap < ba.YMin or ba.ZMax + gap < bb.ZMin or bb.ZMax + gap < ba.ZMin)


def Overlap(a, b):
    if not Near(a, b, 0.0):
        return 0.0
    return a.common(b).Volume


def Gap(a, b):
    return a.distToShape(b)[0]


def AllowedStatic(a, b):
    n = {a.Name, b.Name}
    return any(("Worm" in x and "Shaft" not in x) for x in n) and any("Wheel" in x for x in n)


def AllowedContact(m, o):
    """Moving item m may touch o: its own carriage group, the rail its blocks ride, the pulleys its belt wraps.
    CHANGED (v2): v1's LM8UU-on-rod and per-column pulley rules are gone with v1's loops."""
    if o.Mover == m.Mover:
        belt = [x for x in (m, o) if x.Role == "belt"]
        if TowerOf(m.Mover) == "lib":
            # CHANGED (lane lib-alt): only the belt clamp tab may touch the library belt
            return not belt or any(x.Name.startswith("CarriageTab") for x in (m, o))
        return not belt or any(x.Name.startswith("Carriage") for x in (m, o))
    names = {m.Name, o.Name}
    # ADDED (lane lib-alt): the shared belt (mover A) is clamped by carriage B's tab too
    if names == {"BeltAB", "CarriageTabB"}:
        return True
    k = m.Mover
    # ADDED (lanes lib-alt and cart-fixed): an MGN block rides its own rail
    if m.Name.startswith("Block" + k) and o.Name == "Rail" + k:
        return True
    if m.Name == "BeltAB" and o.Name in ("PulleyDriveAB", "PulleyIdlerAB"):    # ADDED (lane lib-alt)
        return True
    # CHANGED, new (lane cart-fixed): a run of the shared loop meets the drive pulley, the two idlers and the fixed
    # arcs of the same belt at its tangent points
    if m.Name == "Belt" + k and o.Name in ("PulleyDriveCD", "IdlerPulleyCD1", "IdlerPulleyCD2", "BeltArcsCD"):
        return True
    return False


# ---------------------------------------------------------------------------------------------------- structure
# ADDED (lane lib-alt): v2 brief structural checks S1 (sustained), S2 (stall 110 N), S3 (20 N hand bump) and the printed
# part rules, for the library tower's parts. Beam formulas per member; sections and lengths come from LA and the model.
def Weight(it):
    rho = {"steel": LA["RhoSt"], "cut": LA["RhoAl"], "printed": LA["RhoPetg"], "bought": LA["RhoSt"]}.get(it.Role, 0.0)
    return it.Shape.Volume * rho * 9.81e-3          # N (blocks counted as solid steel: an overestimate)


def CentroidY(s):
    sols = s.Solids
    v = sum(x.Volume for x in sols)
    return sum(x.Volume * x.CenterOfMass.y for x in sols) / v


def PadStrip(F, e, R, rh, t, E):
    """Pad disc (r R, hole r rh, thickness t) as a tapered cantilever from the arm edge (offset e past the axis) to the
    far rim, tip load F; width = net chord at each station (numeric). Returns tip deflection and root stress."""
    n, L, d = 600, R + e, 0.0
    for i in range(n):
        s = (i + 0.5) * L / n
        u = abs(s - e)
        c = 2 * math.sqrt(max(R * R - u * u, 0.0)) - (2 * math.sqrt(rh * rh - u * u) if u < rh else 0.0)
        d += F * (L - s) ** 2 / (E * c * t ** 3 / 12.0) * (L / n)
    c0 = 2 * math.sqrt(R * R - e * e) - 2 * math.sqrt(rh * rh - e * e)
    return d, F * L / (c0 * t ** 2 / 6.0)


def SpineSection():
    """Composite section of the spine tube and its fin (both 6061). Returns a dict of A, Iw (bending with y
    deflection), Is (x deflection), J, Zw, Zs, centroid (xc, yc), Am and wall t for Bredt shear."""
    x0, x1 = LA["SpineX"]
    B, H, t = x1 - x0, LA["SpineH"], LA["SpineWall"]
    At = B * H - (B - 2 * t) * (H - 2 * t)
    Iwt = (B * H ** 3 - (B - 2 * t) * (H - 2 * t) ** 3) / 12.0
    Ist = (H * B ** 3 - (H - 2 * t) * (B - 2 * t) ** 3) / 12.0
    Am, Pm = (B - t) * (H - t), 2 * ((B - t) + (H - t))
    Jt = 4 * Am ** 2 * t / Pm
    Tf, fy0, fy1 = LA["FinT"], LA["FinY"][0], LA["FinY"][1]
    Df = fy1 - fy0
    Af = Tf * Df
    xt, yt = (x0 + x1) / 2, LA["LoopY"]
    xf, yf = x0 - Tf / 2, (fy0 + fy1) / 2
    yc = (At * yt + Af * yf) / (At + Af)
    xc = (At * xt + Af * xf) / (At + Af)
    Iw = Iwt + At * (yt - yc) ** 2 + Tf * Df ** 3 / 12.0 + Af * (yf - yc) ** 2
    Is = Ist + At * (xt - xc) ** 2 + Df * Tf ** 3 / 12.0 + Af * (xf - xc) ** 2
    cyMax = max(abs(fy0 - yc), abs(fy1 - yc), abs(yt - H / 2 - yc), abs(yt + H / 2 - yc))
    cxMax = max(abs(x0 - Tf - xc), abs(x1 - xc))
    return dict(A=At + Af, Iw=Iw, Is=Is, J=Jt + Df * Tf ** 3 / 3.0, Jt=Jt, Zw=Iw / cyMax, Zs=Is / cxMax, xc=xc, yc=yc,
                Am=Am, t=t, Iwt=Iwt, Ist=Ist)


def LibStructural(g, fixed):
    out, rows = [], []
    nbad = [0]
    E, G, Est, Gst = LA["EAl"], LA["GAl"], LA["ESt"], LA["GSt"]
    S3L = LA["S3Limit"]

    def Row(member, case, load, defl, dlim, sig, slim, note=""):
        ok = (dlim is None or defl <= dlim + 1e-9) and (slim is None or sig <= slim + 1e-9)
        nbad[0] += 0 if ok else 1
        rows.append("%-34s | %-4s | %-22s | %s | %s | %s%s" % (
            member, case, load, ("%.4f mm" % defl).rjust(11) if defl is not None else "          -",
            ("%6.2f MPa" % sig) if sig is not None else "        -",
            ("ok" if ok else "FAIL") + ("" if dlim is None else " (<= %.2f mm)" % dlim) +
            ("" if slim is None else " (<= %.0f MPa)" % slim), ("; " + note) if note else ""))

    sp = SpineSection()
    xs, ySp = P["LibShaftX"], sp["yc"]
    z0 = LA["SpineZ0"]
    R, rh = P["LibPadR1"], LA["PadHoleR"]
    tA, dA = LA["ArmX"][1] - LA["ArmX"][0], LA["ArmD"]
    Ia = tA * dA ** 3 / 12.0
    Za = tA * dA ** 2 / 6.0
    s = LA["BlockPitch"]
    pad = g["LibPMax"]
    hUp = pad - LA["BlockTopDrop"] - LA["BlockL"] / 2 - z0      # upper block centre over the base, highest pad
    Lpad = pad - z0
    whang = {}
    out.append("Structure of the shared library tower (ADDED, lane lib-alt; v2 brief S1/S2/S3 and rules)")
    out.append("  spine: 6061 tube %.1f x %.2f x %.3f plus a %.2f x %.1f fin: A %.0f mm^2, Iw %.0f mm^4 (y deflection;"
               % (LA["SpineX"][1] - LA["SpineX"][0], LA["SpineH"], LA["SpineWall"], LA["FinT"],
                  LA["FinY"][1] - LA["FinY"][0], sp["A"], sp["Iw"]))
    out.append("    tube alone %.0f), Is %.0f (tube alone %.0f), J %.0f (tube, Bredt, %.0f), centroid x %.2f y %.2f;"
               % (sp["Iwt"], sp["Is"], sp["Ist"], sp["J"], sp["Jt"], sp["xc"], sp["yc"]))
    out.append("    computed from the section, not read. ASSUMED: MGN12H static rating %.1f kN and radial stiffness %.0f N/um"
               % (LA["BlockC0N"] / 1000, LA["BlockK"] / 1000))
    out.append("    per block (HIWIN data not read); belt preload %.0f N per run; allowables 6061 %.0f MPa, steel %.0f MPa"
               % (LA["BeltT0"], LA["SAl"], LA["SSt"]))
    out.append("    (yield / 2), PETG %.0f sustained / %.0f short term" % (LA["SPetgS"], LA["SPetgST"]))
    out.append("  member                             | case | load                   |  deflection |   stress  | verdict")
    for key in ("A", "B"):
        parts = LibCarriage(g, key, pad)
        cx, cy = g["Col"][key]
        c = LibCarriageY(key)
        wst = LA["StackN"]
        wPad = sum(Weight(it) for it in parts if it.Name.startswith(("PadDisc", "PadRing")))
        wCar = sum(Weight(it) for it in parts)
        wh = wCar + wst
        whang[key] = wh
        M1 = abs(sum(Weight(it) * (CentroidY(it.Shape) - ySp) for it in parts) + wst * (cy - ySp))
        farY = cy - R if key == "A" else cy + R
        Lfar = abs(farY - ySp)
        La = abs(c["plateOut"] - cy)
        e = LA["ArmX"][0] - cx          # arm edge past the axis, toward the far (-x) rim
        steel = key == "A"
        Et, St = (Est, LA["SSt"]) if steel else (E, LA["SAl"])
        Gp = Gst if steel else G
        if key == "A":
            Lt = (LA["LoopY"] + P["BeltW"] / 2 + 1.0) - LA["BiasY1"]
            hP = LA["BiasBotDrop"] - LA["LowerTopDrop"]
        else:
            Lt = c["plateIn"] - (LA["LoopY"] - P["BeltW"] / 2 - 1.0)
            hP = ClampDrop(key) + LA["TabH"] / 2 - LA["LowerTopDrop"]
        It = LA["TabT"] * LA["TabH"] ** 3 / 12.0
        Zt = LA["TabT"] * LA["TabH"] ** 2 / 6.0
        tx0, tx1 = LibTabX(g, key)
        Lx = abs((tx0 + tx1) / 2 - LA["UpperX"][1])
        yoff = abs(LA["LoopY"] - (c["plateIn"] + c["plateOut"]) / 2)
        Jp = hP * LA["PlateT"] ** 3 / 3.0
        Ip = LA["PlateT"] * hP ** 3 / 12.0
        out.append("  carriage %s: hanging %.2f N (carriage %.2f + stack %.2f), moment on the blocks %.0f N.mm, arm %.1f,"
                   % (key, wh, wCar, wst, M1, La))
        out.append("    far rim %.1f from the spine centroid; tab %.1f long, plate %s %.0f high, tab %.1f from the blocks"
                   % (Lfar, Lt, "steel" if steel else "6061", hP, Lx))
        # ---- S1
        dP, sP = PadStrip(wst / 2, e, R, rh, LA["PadDiscT"], E)
        Fa = wst + wPad
        dA_ = Fa * La ** 3 / (3 * E * Ia) + Fa * La ** 2 / (2 * E * Ia) * R
        dT = wh * Lt ** 3 / (3 * Et * It)
        thB = M1 / (LA["BlockK"] * s * s / 2)
        dB = thB * Lfar
        dS = M1 * hUp / (E * sp["Iw"]) * Lfar
        T1 = wh * yoff
        dPl = T1 * Lx / (Gp * Jp) * yoff + wh * Lx ** 3 / (3 * Et * Ip)
        tot = dP + dA_ + dT + dB + dS + dPl
        Row("Pad%s disc (6061 6.35, tapered)" % key, "S1", "%.2f N at the rim" % (wst / 2), dP, None, sP, LA["SAl"])
        Row("PadArm%s (6061 6.35 x 30)" % key, "S1", "%.2f N, L %.1f" % (Fa, La), dA_, None, Fa * La / Za, LA["SAl"])
        Row("CarriageTab%s (%s)" % (key, "steel" if steel else "6061"), "S1", "%.2f N, L %.1f" % (wh, Lt), dT, None,
            wh * Lt / Zt, St)
        Row("Blocks%s (2 x MGN12H)" % key, "S1", "%.0f N.mm couple" % M1, dB, None, None, None,
            "%.1f N per block" % (M1 / s))
        Row("Spine (rotation at carriage %s)" % key, "S1", "%.0f N.mm" % M1, dS, None, M1 / sp["Zw"], LA["SAl"])
        Row("CarriagePlate%s (twist + bend)" % key, "S1", "%.2f N, %.0f N.mm" % (wh, T1), dPl, None,
            max(T1 * LA["PlateT"] / Jp, wh * Lx / (LA["PlateT"] * hP ** 2 / 6)), St)
        Row("PAD %s TOP, S1 CHAIN TOTAL" % key, "S1", "stack + carriage", tot, LA["PadS1Limit"], None, None)
        # ---- S2: 110 N at the far rim
        F2 = LA["StallN"]
        M2 = M1 + F2 * Lfar
        Row("Pad%s disc" % key, "S2", "110 N at the rim", None, None, PadStrip(F2, e, R, rh, LA["PadDiscT"], E)[1],
            LA["SAl"])
        Row("PadArm%s" % key, "S2", "110 N, L %.1f" % (La + R), None, None, F2 * (La + R) / Za, LA["SAl"])
        Row("CarriageTab%s" % key, "S2", "%.1f N belt" % (F2 + wh), None, None, (F2 + wh) * Lt / Zt, St)
        Row("Blocks%s" % key, "S2", "%.0f N.mm couple" % M2, None, None, None, None,
            "%.0f N per block of %.0f ASSUMED %s" % (M2 / s, LA["BlockC0N"], "ok" if M2 / s <= LA["BlockC0N"] else
                                                    "OVER"))
        if M2 / s > LA["BlockC0N"]:
            nbad[0] += 1
        Row("Spine (carriage %s stalled)" % key, "S2", "%.0f N.mm" % M2, None, None, M2 / sp["Zw"], LA["SAl"])
        T2 = (F2 + wh) * yoff
        Row("CarriagePlate%s" % key, "S2", "%.0f N.mm twist" % T2, None, None,
            max(T2 * LA["PlateT"] / Jp, (F2 + wh) * Lx / (LA["PlateT"] * hP ** 2 / 6)), St * 0.577,
            "shear limit 0.577 x allowable")
        # ---- S3 at the pad: vertical at the far rim, horizontal y, horizontal x at the far rim
        F3 = LA["HandN"]
        d3p, s3p = PadStrip(F3, e, R, rh, LA["PadDiscT"], E)
        Ma = F3 * R
        d3a = F3 * La ** 3 / (3 * E * Ia) + Ma * La ** 2 / (2 * E * Ia) + \
            (F3 * La ** 2 / (2 * E * Ia) + Ma * La / (E * Ia)) * R
        d3t = F3 * Lt ** 3 / (3 * Et * It)
        d3b = F3 * Lfar / (LA["BlockK"] * s * s / 2) * Lfar
        d3s = F3 * Lfar * hUp / (E * sp["Iw"]) * Lfar
        Row("Pad%s far rim, vertical chain" % key, "S3", "20 N", d3p + d3a + d3t + d3b + d3s, S3L,
            max(s3p, F3 * (La + R) / Za, F3 * Lfar / sp["Zw"]), LA["SAl"])
        Row("Pad%s, horizontal y (spine)" % key, "S3", "20 N at z %.0f" % pad, F3 * Lpad ** 3 / (3 * E * sp["Iw"]),
            S3L, F3 * Lpad / sp["Zw"], LA["SAl"])
        cxA = (LA["ArmX"][0] + LA["ArmX"][1]) / 2
        Ls = abs(c["plateOut"] - (cy + (1 if key == "A" else -1) * math.sqrt(R * R - (cxA - cx) ** 2)))
        Tx = F3 * Lfar
        dx = Tx * hUp / (G * sp["J"]) * Lfar + F3 * Lpad ** 3 / (3 * E * sp["Is"]) + \
            F3 * Ls ** 3 / (3 * E * dA * tA ** 3 / 12) + Tx / (LA["BlockK"] * s * s / 2) * Lfar
        Row("Pad%s far rim, horizontal x" % key, "S3", "20 N, %.0f N.mm twist" % Tx, dx, S3L,
            max(Tx / (2 * sp["Am"] * sp["t"]), F3 * Lpad / sp["Zs"]), LA["SAl"] * 0.577,
            "spine torsion, shear limit")
        # plate free corner, 20 N in y (out of plane), and the tab tip 20 N in x
        Lc = (LA["BiasX"][1] if key == "A" else tx1) - LA["UpperX"][1]
        dc = F3 * Lc ** 3 / (3 * Et * hP * LA["PlateT"] ** 3 / 12) + F3 * Lpad ** 3 / (3 * E * sp["Iw"])
        Row("CarriagePlate%s free corner, y" % key, "S3", "20 N, L %.1f" % Lc, dc, S3L,
            F3 * Lc / (hP * LA["PlateT"] ** 2 / 6), St)
        Row("CarriageTab%s tip, x" % key, "S3", "20 N, L %.1f" % Lt, F3 * Lt ** 3 / (3 * Et * LA["TabH"] *
                                                                                    LA["TabT"] ** 3 / 12), S3L,
            F3 * Lt / (LA["TabH"] * LA["TabT"] ** 2 / 6), St)
    # ---- idler head, axle, sliders, spine axial; drive shaft and pillow block
    geo = g["LibGeo"]
    wsum = whang["A"] + whang["B"]
    x0, x1 = LA["SpineX"]
    bH = LA["HeadNarrowY"][1] - LA["HeadNarrowY"][0]
    Ih, Zh = bH * LA["HeadT"] ** 3 / 12.0, bH * LA["HeadT"] ** 2 / 6.0
    Lh = xs - x1
    sl = geo["slider"]
    Lax = (sl["plain"][0] + 3.5) - (sl["hub"][1] - 3.5)
    Iax, Zax = math.pi * P["ShaftD"] ** 4 / 64, math.pi * P["ShaftD"] ** 3 / 32
    cw = LA["CheekX"][1] - LA["CheekX"][0]
    ecc = LA["SliderT"] / 2 + LA["CheekT"] / 2
    yh = P["LibWheelY"] + P["Hv"][1] - P["B608"][2] / 2
    yp = P["LibShaftBlocks"][0] + LA["PillowT"] / 2
    a_, b_ = LA["LoopY"] - yh, yp - LA["LoopY"]
    Ls_ = a_ + b_
    for case, F, Sp, Sa in (("S1", 2 * LA["BeltT0"] + wsum, LA["SPetgS"], LA["SAl"]),
                            ("S2", 2 * (LA["BeltT0"] + LA["StallN"]) + wsum, LA["SPetgST"], LA["SAl"])):
        dl = LA["PadS1Limit"] if case == "S1" else None
        Row("LibHeadPlate (6061 6.35)", case, "%.1f N idler, L %.1f" % (F, Lh), F * Lh ** 3 / (3 * E * Ih), dl,
            F * Lh / Zh, Sa)
        Row("LibIdlerCheek x2 (6061 6.35)", case, "%.1f N each" % (F / 2), None, None,
            F / 2 / (cw * LA["CheekT"]) + F / 2 * ecc / (cw * LA["CheekT"] ** 2 / 6), Sa)
        Row("IdlerAxleAB (steel 8)", case, "%.1f N, span %.1f" % (F, Lax), F * Lax ** 3 / (48 * Est * Iax), dl,
            F * Lax / 4 / Zax, LA["SSt"])
        Row("LibIdlerSlider x2 (PETG)", case, "%.1f N each" % (F / 2), None, None,
            max(F / 2 / (22.0 * 7.0), F / 2 / (2 * 4.0 * LA["SliderT"])), Sp, "608 seat and two 4 mm walls")
        Row("Spine (idler load, eccentric)", case, "%.1f N at %.1f" % (F, xs - sp["xc"]), None, None,
            F / sp["A"] + F * (xs - sp["xc"]) / sp["Zs"], Sa)
        Row("LibCommonShaft (steel 8)", case, "%.1f N, a %.1f b %.1f" % (F, a_, b_),
            F * a_ ** 2 * b_ ** 2 / (3 * Est * Iax * Ls_), dl, F * a_ * b_ / Ls_ / Zax, LA["SSt"])
        Rp = F * a_ / Ls_
        Row("ShaftBlockLib (PETG)", case, "%.1f N" % Rp, None, None,
            max(Rp / (22.0 * 7.0), Rp / (P["ShaftBlockW"] * LA["PillowT"])), Sp, "608 seat and section")
    # S3 at the head plate's corner and the cheek's bottom corner
    F3 = LA["HandN"]
    Lsp = geo["head"][1] - z0
    levX = LA["CheekX"][1] - sp["xc"]
    levY = abs(geo["cheek"]["hub"][0] - sp["yc"])
    Lw = LA["CheekX"][1] - x1
    Row("LibHeadPlate corner, vertical", "S3", "20 N, L %.1f" % Lw, F3 * Lw ** 3 / (3 * E * Ih), S3L, F3 * Lw / Zh,
        LA["SAl"])
    dy = F3 * Lsp ** 3 / (3 * E * sp["Iw"]) + F3 * levX * Lsp / (G * sp["J"]) * levX
    Row("LibHeadPlate corner, y (spine)", "S3", "20 N at z %.1f" % geo["head"][1], dy, S3L,
        max(F3 * Lsp / sp["Zw"], F3 * levX / (2 * sp["Am"] * sp["t"])), LA["SAl"])
    dxh = F3 * Lsp ** 3 / (3 * E * sp["Is"]) + F3 * levY * Lsp / (G * sp["J"]) * levY
    Row("LibHeadPlate corner, x (spine)", "S3", "20 N at z %.1f" % geo["head"][1], dxh, S3L, F3 * Lsp / sp["Zs"],
        LA["SAl"])
    Lc = LA["HeadZ0"] - CheekZ("AB")[0]
    Icw = cw * LA["CheekT"] ** 3 / 12.0
    Row("LibIdlerCheek bottom corner, y", "S3", "20 N, L %.1f" % Lc, F3 * Lc ** 3 / (3 * E * Icw) + dy, S3L,
        F3 * Lc / (cw * LA["CheekT"] ** 2 / 6), LA["SAl"])
    out += ["  " + r for r in rows]
    # ---- rules
    out.append("  Rules (v2 brief)")
    b608 = P["B608"]
    rules = [("LibIdlerSlider (PETG)", min((LA["SliderW"] - b608[1]) / 2, (LA["SliderH"] - b608[1]) / 2),
              max(LA["SliderW"], LA["SliderH"]) / LA["SliderT"]),
             ("ShaftBlockLib (PETG)", min((P["ShaftBlockW"] - b608[1]) / 2, 4.0,
                                          P["ShaftZ"] - b608[1] / 2 - LA["BaseT"]),
              (P["ShaftZ"] + b608[1] / 2 + 4 - LA["BaseT"]) / LA["PillowT"])]
    for nm, wall, ratio in rules:
        ok = wall >= 4.0 - 1e-9 and ratio <= 6.0 + 1e-9
        nbad[0] += 0 if ok else 1
        out.append("    %-24s thinnest load-carrying wall %.2f mm (>= 4), length / smallest section %.1f (<= 6)  %s" % (
            nm, wall, ratio, "ok" if ok else "FAIL"))
    out.append("    printed belt flanges (1.5 mm) guide the belt sideways only and carry no structural load; the worm")
    out.append("    housing is v1's, unchanged (thinnest wall HRoof %.0f mm)" % P["HRoof"])
    out.append("    guides: two MGN12 rails screwed to the spine tube along their whole length (z %.0f..%.1f); no rod"
               % LA["RailZ"])
    out.append("    anchoring: spine tube and fin stand on the 6.35 base plate (screwed to the table, not modelled); the")
    out.append("    fin runs from the base plate to the spine top, so the top is braced to the base plate through it; the")
    out.append("    head plate ties the spine top to the idler cheeks. No tie to another tower or cage.")
    out.append("  structural failures in this section: %d" % nbad[0])
    out.append("")
    return out, nbad[0]


def Checks(g, fixed, refs, brackets, notch):
    out, bad, warn = [], 0, 0

    def Line(s=""):
        out.append(s)

    Line("Belt elevator %s: checks (tools/build_belt_elevator.py)" % Version)
    Line("=" * 100)
    Line()
    Line("Geometry")
    Line("  60T pitch diameter %.2f; belt on the tooth tips r %.3f..%.3f (teeth not modelled)" % (
        g["PulleyPD"], g["BeltR0"], g["BeltR1"]))
    # ADDED (v2): the owner's rule is one shared belt tower per elevator pair, so the model must hold exactly two
    # loops; a loop is counted by its drive pulley (each loop has one)
    loops = sorted(it.Name[len("PulleyDrive"):] for it in fixed if it.Name.startswith("PulleyDrive"))
    okLoops = len(loops) == 2
    bad += 0 if okLoops else 1
    Line("  belt loops in the model: %d (%s), one per tower: %s" % (len(loops), ", ".join(loops),
                                                                  "ok" if okLoops else "FAIL (must be 2)"))
    z0, z1 = CheekZ("AB")
    # CHANGED (lane lib-alt): the library's one loop AB, its idler in sliders on two 6061 cheeks
    Line("  library (one shared loop AB, lane lib-alt): plane y %.1f, shaft along y at x %.1f, z %.1f; idler axle z %.1f;"
         % (LA["LoopY"], P["LibShaftX"], P["ShaftZ"], P["IdlerZ"]["lib"]))
    Line("    loop length %.1f mm (both ends in carriage A's and B's clamp tabs); idler flanges z %.1f..%.1f (OD %.0f,"
         % (g["LoopLen"]["lib"], g["FlangeBotIdler"]["lib"], P["IdlerZ"]["lib"] + P["FlangeOD"] / 2, P["FlangeOD"]))
    Line("    ASSUMED), idler cheeks z %.1f..%.1f; spine x %.1f..%.1f, y %.2f..%.2f" % (
        z0, z1, LA["SpineX"][0], LA["SpineX"][1], LA["LoopY"] - LA["SpineH"] / 2, LA["LoopY"] + LA["SpineH"] / 2))
    # CHANGED (lane cart-fixed): the shared cartridge tower
    q = CartGeom(g)
    loop = (math.pi * g["PulleyPD"] / 2 + 2 * (PC["IdlerZ"] - P["ShaftZ"]) + math.pi * (2 * PC["IdToothR"] + 0.508) / 2
            + (q["IdlerY"]["C"] - q["IdlerY"]["D"]))
    Line("  cartridge (one shared loop, lane cart-fixed): plane x %.1f, drive shaft along x at z %.1f, two 20T idlers"
         % (PC["BeltX"], P["ShaftZ"]))
    Line("    at z %.1f (y %.2f and %.2f), runs at y %.2f..%.2f (D) and %.2f..%.2f (C); loop length about %.0f mm"
         % (PC["IdlerZ"], q["IdlerY"]["D"], q["IdlerY"]["C"], q["RunY"]["D"][0], q["RunY"]["D"][1],
            q["RunY"]["C"][0], q["RunY"]["C"][1], loop))
    Line("    spine x %.2f..%.2f, y %.2f..%.2f, z %.2f..%.2f; web planes at %+.2f deg (C) and %+.2f deg (D)" % (
        q["SpineX"][0], q["SpineX"][1], q["SpineY"][0], q["SpineY"][1], q["BaseTop"], PC["SpineTop"],
        math.degrees(q["Theta"]["C"]), math.degrees(q["Theta"]["D"])))
    Line("  drive flange top z %.1f" % g["FlangeTopDrive"])
    Line("  library pad top %.2f..%.2f (PA + PB = %.2f); C %.2f..%.2f, D %.2f..%.2f (PC + PD = %.2f)" % (
        g["LibPMin"], g["LibPMax"], g["LibK"], g["CPMin"], g["CPMax"], g["CartK"] - g["CPMax"], g["DPMax"],
        g["CartK"]))
    Line()
    # CHANGED (lane cart-d): the clamp drop is per column, so each column's drop is checked against its own window
    # (the same carriage limits as before: 2 mm over the drive flanges, 2 mm under the idler flanges and the bracket)
    # CHANGED (lane lib-alt): the library carriage's part in the belt plane is its clamp tab (height TabH), kept 2 mm over
    # the drive flanges and 2 mm under the idler flanges and the cheeks. CHANGED (lane cart-fixed): the cartridge
    # carriage (plate and both clamps) stays 2 mm over the base bar (which stands over the drive pulley) and 2 mm under
    # the idler flanges and the idler head
    cq = CartGeom(g)
    los, his = {}, {}
    for k in "AB":
        los[k] = g["FlangeTopDrive"] + 2.0 + LA["TabH"] / 2
        his[k] = min(g["FlangeBotIdler"]["lib"], CheekZ(k)[0]) - 2.0 - LA["TabH"] / 2
    for k in "CD":
        los[k] = cq["BaseTop"] + 2.0 + cq["CarH"] / 2
        his[k] = min(cq["IdlerBot"], PC["SpineTop"]) - 2.0 - cq["CarH"] / 2
    Line("Clamp window (centre of the clamped part = pad top - clamp drop, set per column)")
    Line("  library (clamp tab %.0f tall): centre at least %.2f (2 mm over the drive flanges) and at most %.2f (2 mm"
         % (LA["TabH"], los["A"], his["A"]))
    Line("  under the idler flanges and the cheeks); cartridge (carriage %.1f tall): at least %.2f (2 mm over the base"
         % (cq["CarH"], los["C"]))
    Line("  bar) and at most %.2f (2 mm under the idler flanges and the idler head)" % his["C"])
    Line("  the study's 66 puts every carriage top into its idler pulley at the top of its travel: CHANGED")
    for k in "ABCD":
        lo = los[k]
        p0, p1 = PadRange(g, k)
        dLo, dHi = p1 - his[k], p0 - los[k]
        okDrop = dLo <= ClampDrop(k) <= dHi
        bad += 0 if okDrop else 1
        c0, c1 = p0 - ClampDrop(k), p1 - ClampDrop(k)
        ok = los[k] <= c0 and c1 <= his[k]
        bad += 0 if ok else 1
        Line("    %s pad %.2f..%.2f, drop window %.2f..%.2f, drop %.1f %s -> carriage centre %.2f..%.2f %s" % (
            k, p0, p1, dLo, dHi, ClampDrop(k), "ok" if okDrop else "OUTSIDE", c0, c1, "inside" if ok else "OUTSIDE"))
    Line()

    # ---- D's landing (CHANGED, new, lane cart-d)
    Line("D's landing (lane cart-d): eject face %.1f, landing top %.2f, so a spent cartridge drops %.1f mm" % (
        P["DEject"], g["DLandTop"], P["DLandGap"]))
    for nm, zb in (("library pick", g["HeadBotLib"]), ("C pick", g["HeadBotC"])):
        m = zb - g["DLandTop"]
        ok = m >= P["MinGap"] - 1e-6
        bad += 0 if ok else 1
        Line("  grown head envelope bottom at a %s %.2f: D's top (landing top = tube rim) %.2f under it %s" % (
            nm, zb, m, "ok" if ok else "FAIL (under %.1f)" % P["MinGap"]))
    tubeD = [r for r in refs if r.Name == "TubeD"][0]
    near = []
    for a in fixed:
        if Near(a.Shape, tubeD.Shape, 5.0):
            near.append((Gap(a.Shape, tubeD.Shape), a.Name))
    near.sort()
    okT = not near or near[0][0] >= P["MinGap"] - 1e-6
    bad += 0 if okT else 1
    Line("  fixed parts to D's whole tube (no notch): nearest %s %s" % (
        ", ".join("%s %.2f" % (n, d) for d, n in near[:4]) if near else "none within 5 mm",
        "ok" if okT else "FAIL (under %.1f)" % P["MinGap"]))
    # ADDED: the drop path. The stack zone ends at D's landing top, so nothing else looks at the 15.5 mm fall: a
    # cylinder of the plate's radius from the release (eject face less one cartridge pitch) down to the landing top,
    # against every part of this design over the cartridge tower's travel, with the library at both ends
    relBot = P["DEject"] - g["CartP"]
    dx, dy = g["Col"]["D"]
    path = Cyl(CartP["PlateOD"] / 2, g["DLandTop"], relBot, dx, dy)
    dropHits, dropNear = [], (1e9, "")
    for i in range(P["SweepSteps"] + 1):
        t = i / float(P["SweepSteps"])
        parts = fixed + Moving(g, "cart", t)[0] + Moving(g, "lib", 0.0)[0] + Moving(g, "lib", 1.0)[0]
        for a in parts:
            if not Near(a.Shape, path, 5.0):
                continue
            gd = Gap(a.Shape, path)
            if gd < dropNear[0]:
                dropNear = (gd, "%s at t %.2f" % (a.Name, t))
            if gd < P["MinGap"] - 1e-6:
                dropHits.append("%s %.2f at t %.2f" % (a.Name, gd, t))
    bad += len(set(dropHits))
    Line("  drop path (r %.1f, z %.2f..%.2f, unguided above the rim): %s" % (
        CartP["PlateOD"] / 2, g["DLandTop"], relBot,
        ("ok; nearest %.2f (%s)" % dropNear if dropNear[0] < 1e8 else "ok; nothing within 5 mm") if not dropHits
        else "FAIL: " + "; ".join(sorted(set(dropHits))[:10])))
    Line()

    # ---- static interference among fixed parts
    Line("Fixed parts against each other (snapshot; overlap volume > 0.01 mm^3)")
    clash = []
    for i, a in enumerate(fixed):
        for b in fixed[i + 1:]:
            v = Overlap(a.Shape, b.Shape)
            if v > 0.01 and not AllowedStatic(a, b):
                clash.append("%s/%s %.2f" % (a.Name, b.Name, v))
    bad += len(clash)
    Line("  %s" % ("ok, no overlaps (the worm and wheel share their tooth depth by design)" if not clash else
                   "OVERLAP: " + "; ".join(clash)))
    Line()
    for title, sel in (("the reference cages and tubes", lambda b: b.Role == "ref"),
                       ("the stack zones (where masks and cartridges can be)", lambda b: b.Role == "zone")):
        Line("Fixed parts against %s" % title)
        clash = []
        for a in fixed:
            for b in refs:
                if sel(b) and Overlap(a.Shape, b.Shape) > 0.01:
                    clash.append("%s/%s" % (a.Name, b.Name))
        bad += len(clash)
        Line("  %s" % ("ok" if not clash else "OVERLAP: " + ", ".join(clash)))
    # ADDED (lane lib-rearrange): the overlap test above lets a fixed part touch a stack zone or a cage; for the
    # library tower's fixed parts this also asks for MinGap to every stack zone, cage and tube, and reports the nearest
    # CHANGED (lane lib-alt): the library groups of the shared tower. ADDED (v2): the same MinGap test for the shared
    # cartridge tower's fixed parts (lane cart-fixed checked them by overlap only)
    for tnm, groups in (("library", ("LibTower", "LoopAB", "ShaftLib", "WormStageLib")),
                        ("cartridge", ("TowerCD", "LoopCD", "ShaftCart", "WormStageCart"))):
        near, tooClose = [], []
        for a in fixed:
            if not a.Group.startswith(groups):
                continue
            for b in refs:
                if not Near(a.Shape, b.Shape, 10.0):
                    continue
                dd = Gap(a.Shape, b.Shape)
                near.append((dd, a.Name, b.Name))
                if dd < P["MinGap"] - 1e-6:
                    tooClose.append("%s/%s %.2f" % (a.Name, b.Name, dd))
        bad += len(tooClose)
        Line("  %s fixed parts to every stack zone, cage and tube, at least %.1f: %s" % (
            tnm, P["MinGap"], "ok" if not tooClose else "TOO CLOSE: " + ", ".join(tooClose)))
        for dd, an, bn in sorted(near)[:6]:
            Line("    %-26s %-22s %6.2f mm" % (an, bn, dd))
    if notch:
        Line("  D's tube is cut open in front (y < %.1f, z > %.1f) for D's idler bracket: CHANGED from the study,"
             % notch)
        Line("    a spent cartridge (plate 109) cannot pass that %.0f mm opening" % (
            2 * math.sqrt((P["TubeBore"] / 2) ** 2 - (g["Col"]["D"][1] - notch[0]) ** 2)))
    Line()

    # ---- travel sweep
    Line("Travel sweep: moving parts against everything else, %d states per tower, other tower at both ends" % (
        P["SweepSteps"] + 1))
    worst = {}
    fails = []
    statics = fixed + refs
    for tower, other in (("lib", "cart"), ("cart", "lib")):
        for i in range(P["SweepSteps"] + 1):
            t = i / float(P["SweepSteps"])
            mv, _ = Moving(g, tower, t)
            for to in (0.0, 1.0):
                om, _ = Moving(g, other, to)
                for m in mv:
                    for o in statics + om + [x for x in mv if x.Mover != m.Mover]:
                        if o.Group == "Zone" + m.Mover:
                            continue      # a column's own parts stay under its own pad, so its stack never meets them
                        if not Near(m.Shape, o.Shape, P["MinGap"] + 0.01):
                            continue
                        if AllowedContact(m, o):
                            v = Overlap(m.Shape, o.Shape)
                            if v > 0.01:
                                fails.append("%s/%s overlap %.2f at t %.2f" % (m.Name, o.Name, v, t))
                            continue
                        d = Gap(m.Shape, o.Shape)
                        key = (m.Name, o.Name)
                        if key not in worst or d < worst[key][0]:
                            worst[key] = (d, t)
                        if d < P["MinGap"] - 1e-6:
                            fails.append("%s/%s gap %.2f at t %.2f" % (m.Name, o.Name, d, t))
    fails = sorted(set(fails))
    bad += len(fails)
    if fails:
        Line("  FAIL (gap under %.1f mm):" % P["MinGap"])
        for f in fails[:60]:
            Line("    " + f)
        if len(fails) > 60:
            Line("    ... %d more" % (len(fails) - 60))
    else:
        Line("  ok, every gap >= %.1f mm" % P["MinGap"])
    Line("  tightest gaps (moving part / other, smallest over the travel, t = position of the first column):")
    for (mn, on), (d, t) in sorted(worst.items(), key=lambda kv: kv[1][0])[:14]:
        Line("    %-22s %-30s %6.2f mm at t %.2f" % (mn, on, d, t))
    # CHANGED, new (lane cart-d): the cartridge tower's own tightest gaps, so they are not hidden by the library's
    movers = {}
    for it in Moving(g, "cart", 0.0)[0]:
        movers[it.Name] = it.Mover
    Line("  tightest gaps of the cartridge tower's moving parts (C and D):")
    cart = [(kv[0], kv[1]) for kv in worst.items() if movers.get(kv[0][0]) in ("C", "D")]
    for (mn, on), (d, t) in sorted(cart, key=lambda kv: kv[1][0])[:10]:
        Line("    %-22s %-30s %6.2f mm at t %.2f" % (mn, on, d, t))
    Line()

    # ---- ADDED (integrated, grafted from lane lib-compact): three checks the sweep above does not make
    zones = [o for o in refs if o.Role == "zone"]
    Line("Belts against every stack zone, their own column's included, gap >= %.1f (ADDED: a belt runs the whole"
         % P["MinGap"])
    Line("  height beside its own stack, so the travel sweep's own-zone exemption does not hold for it)")
    bz, nearB = [], (1e9, "")
    for tower in ("lib", "cart"):
        for t in (0.0, 0.5, 1.0):
            for m in Moving(g, tower, t)[0]:
                if m.Role != "belt":
                    continue
                for o in zones:
                    if not Near(m.Shape, o.Shape, P["MinGap"] + 5.0):
                        continue
                    dd = Gap(m.Shape, o.Shape)
                    if dd < nearB[0]:
                        nearB = (dd, "%s/%s at %s t %.1f" % (m.Name, o.Name, tower, t))
                    if dd < P["MinGap"] - 1e-6:
                        bz.append("%s/%s gap %.2f at %s t %.1f" % (m.Name, o.Name, dd, tower, t))
    bz = sorted(set(bz))
    bad += len(bz)
    Line("  %s; nearest %s" % ("ok" if not bz else "FAIL: " + "; ".join(bz),
                              ("%.2f mm (%s)" % nearB) if nearB[0] < 1e8 else "over 6 mm"))
    Line("Free runs against their own carriage's window, over the travel, gap >= %.1f (ADDED: the travel sweep never"
         % P["MinGap"])
    Line("  pairs a belt with its own carriage)")
    fr, frMin = [], {}
    for tower in ("lib", "cart"):
        for i in range(P["SweepSteps"] + 1):
            t = i / float(P["SweepSteps"])
            mv, pads = Moving(g, tower, t)
            if tower == "lib":
                # CHANGED (lane lib-alt): the library loop has no free run (both runs are clamped); instead the belt
                # against every part of carriage A but its tab (the sweep never pairs a mover with its own parts;
                # carriage B's parts are in the sweep, since the belt is mover A)
                belt = [m for m in mv if m.Name == "BeltAB"][0]
                for m in mv:
                    if m.Mover != "A" or m.Role == "belt" or m.Name.startswith("CarriageTab"):
                        continue
                    if not Near(m.Shape, belt.Shape, 5.0):
                        continue
                    dd = Gap(belt.Shape, m.Shape)
                    if "A" not in frMin or dd < frMin["A"][0]:
                        frMin["A"] = (dd, t)
                    if dd < P["MinGap"] - 1e-6:
                        fr.append("BeltAB / %s gap %.2f at t %.2f" % (m.Name, dd, t))
                continue
            for k in pads:
                car = [m for m in mv if m.Name == "Carriage" + k][0]
                dd = Gap(FreeRun(g, k), car.Shape)
                if k not in frMin or dd < frMin[k][0]:
                    frMin[k] = (dd, t)
                if dd < P["MinGap"] - 1e-6:
                    fr.append("free run %s / Carriage%s gap %.2f at t %.2f" % (k, k, dd, t))
    bad += len(fr)
    Line("  %s; tightest %s (library: belt AB to carriage A's parts other than its tab, over 5 mm counts as none)" % (
        "ok" if not fr else "FAIL: " + "; ".join(sorted(set(fr))[:10]),
        ", ".join("%s %.2f" % (k, frMin[k][0]) for k in "ACD" if k in frMin)))
    Line("Library stack zones inside the strip, x 1.0..%.1f, y 0..%.1f (ADDED: build_mask_stowage.py PileX keeps the"
         % (g["d"]["BoxLeft"] - 1.0, SL["StripD"]))
    Line("  ears 1 mm inside the strip's left edge; the same 1 mm holds here for the label ear's seatings: the 150")
    Line("  deg seating starts at x 1.09, so LabelAngle cannot grow past 270 without moving the columns)")
    for o in zones:
        if o.Group not in ("ZoneA", "ZoneB"):
            continue
        bb = o.Shape.BoundBox
        ok = bb.XMin >= 1.0 - 1e-6 and bb.XMax <= g["d"]["BoxLeft"] - 1.0 and bb.YMin >= 0 and bb.YMax <= SL["StripD"]
        bad += 0 if ok else 1
        Line("  %s x %.2f..%.2f, y %.2f..%.2f  %s" % (o.Name, bb.XMin, bb.XMax, bb.YMin, bb.YMax,
                                                     "ok" if ok else "OUTSIDE THE STRIP"))
    Line()

    # ---- head envelope
    Line("Head envelope (build_mask_stowage.py HeadEnvelope, grown by %.1f) against every part at the matching state"
         % P["HeadMargin"])
    poses = []
    for key in ("A", "B"):
        cx, cy = g["Col"][key]
        for n in (1, 2, 16, 31, 32):
            pad = P["S0"] - n * g["LibP"]
            pa = pad if key == "A" else g["LibK"] - pad
            t = (pa - g["LibPMin"]) / (g["LibPMax"] - g["LibPMin"])
            for dy in (0.0, SL["SlideY"], -SL["SlideY"]):
                poses.append(("%s pick, %d mask%s, slide %+.0f" % (key, n, "s" if n > 1 else "", dy), cx, cy + dy,
                              g["LibFace"], "lib", t))
    for n in (1, 2, 20, 39, 40):
        pc = P["CPick"] - n * g["CartP"]
        t = (pc - g["CPMin"]) / (g["CPMax"] - g["CPMin"])
        cx, cy = g["Col"]["C"]
        poses.append(("C pick, %d cartridge%s" % (n, "s" if n > 1 else ""), cx, cy, P["CPick"], "cart", t))
        dx, dy = g["Col"]["D"]
        poses.append(("D eject, C holding %d" % n, dx, dy, P["DEject"], "cart", t))
    d = g["d"]
    for key in ("T1", "T2"):
        for t in (0.0, 1.0):
            poses.append(("%s pick, cartridge tower t %.0f" % (key, t), d[key][0], d[key][1], d["TowerPick"], "cart", t))
    ya, yb = g["Col"]["A"][1], g["Col"]["B"][1]
    for k in range(9):
        y = ya + (yb - ya) * k / 8.0
        for t in (0.0, 1.0):
            poses.append(("transit A-B at y %.0f, library t %.0f" % (y, t), g["Col"]["A"][0], y, P["TransitLib"], "lib",
                          t))
    hits, nearest, layout = [], (1e9, ""), []
    # ADDED (lane lib-rearrange): the nearest library-tower part to the grown envelope, and to the real legs
    # (the measured Gripper-B v33 head of build_mask_stowage.py, not grown by the margin)
    libNear, legNear = (1e9, ""), (1e9, "")

    def IsLib(o):
        return o.Mover in ("A", "B") or o.Group.startswith(("LibTower", "LoopAB", "ShaftLib",
                                                            "WormStageLib"))      # CHANGED (lane lib-alt)

    for name, x, y, face, tower, t in poses:
        head, _ = Sto["HeadEnvelope"](x, y, face, P["HeadMargin"])
        legs, _ = Sto["HeadEnvelope"](x, y, face, 0.0)   # CHANGED: the measured v33 head itself, not grown
        mv, _ = Moving(g, tower, t)
        om, _ = Moving(g, "cart" if tower == "lib" else "lib", 0.5)
        own = name[0] if name[0] in "ABCD" else None
        for o in fixed + mv + om:
            if IsLib(o) and Near(head, o.Shape, 20.0):
                gl = Gap(head, o.Shape)
                if gl < libNear[0]:
                    libNear = (gl, "%s, %s" % (name, o.Name))
                gg = Gap(legs, o.Shape)
                if gg < legNear[0]:
                    legNear = (gg, "%s, %s" % (name, o.Name))
            if not Near(head, o.Shape, 5.0):
                continue
            if Overlap(head, o.Shape) > 1e-3:
                hits.append("%s: %s" % (name, o.Name))
            else:
                gd = Gap(head, o.Shape)
                if gd < nearest[0]:
                    nearest = (gd, "%s, %s" % (name, o.Name))
        for o in refs:
            if own and o.Group in ("Ref" + own, "Zone" + own):
                continue
            if Near(head, o.Shape, 0.0) and Overlap(head, o.Shape) > 1e-3:
                layout.append("%s: %s" % (name, o.Name))
    bad += len(hits) + len(layout)
    Line("  %d poses: library picks and places at S0 with the latch slide, C picks, D ejects, T1/T2, the A-B transit" %
         len(poses))
    Line("  this design's parts: %s" % ("ok, none inside the grown envelope" if not hits else
                                       "HIT: " + "; ".join(hits[:20])))
    if nearest[0] < 1e8:
        Line("  nearest part outside the grown envelope: %.2f mm (%s)" % nearest)
    Line("  library tower only: nearest part to the grown envelope %s; to the real legs %s" % (
        ("%.2f mm (%s)" % libNear) if libNear[0] < 1e8 else "over 20 mm",
        ("%.2f mm (%s)" % legNear) if legNear[0] < 1e8 else "over 20 mm"))
    Line("  the study's layout (other columns' cages, tubes and stack zones): %s" % (
        "ok" if not layout else "HIT (%d): " % len(layout) + "; ".join(sorted(set(layout)))))   # CHANGED: list all
    Line()

    # ---- bounds and the L-E ceiling
    Line("Bounds")
    xs, ys, zs = [], [], []
    allMv = []
    for tower in ("lib", "cart"):
        for t in (0.0, 1.0):
            allMv += Moving(g, tower, t)[0]
    for it in fixed + allMv:
        bb = it.Shape.BoundBox
        xs += [bb.XMin, bb.XMax]
        ys += [bb.YMin, bb.YMax]
        zs += [bb.ZMin, bb.ZMax]
    boxLeft = d["BoxLeft"]
    okB = min(xs) >= 0 and max(xs) <= boxLeft - 1.0 and min(ys) >= 0 and max(ys) <= SL["StripD"] and min(zs) >= -1e-6
    bad += 0 if okB else 1
    Line("  all parts x %.1f..%.1f (strip 0..%.1f less 1 mm to the box's screw heads), y %.1f..%.1f (0..%.1f), "
         "z %.1f..%.1f  %s" % (min(xs), max(xs), boxLeft, min(ys), max(ys), SL["StripD"], min(zs), max(zs),
                               "ok" if okB else "OUT OF BOUNDS"))
    legs = P["TransitLib"] - 1.5 - P["HeadMargin"]
    tallLib = max(it.Shape.BoundBox.ZMax for it in fixed if it.Group.startswith(("LibTower", "LoopAB")))  # CHANGED
    Line("  tallest library-side fixed part z %.2f: L-E ceiling %.1f %s; A-B transit legs with margin %.1f" % (
        tallLib, P["LibCeiling"], "met" if tallLib <= P["LibCeiling"] + 1e-6 else "EXCEEDED, WARNING", legs))
    warn += 0 if tallLib <= P["LibCeiling"] + 1e-6 else 1
    Line()

    # ---- drive numbers
    Line("Worm stage")
    lam = math.atan(1.0 / P["WormPD"])     # module 1, single start: lead pi, so tan(lead angle) = 1 / pitch dia
    for mu in (P["MuDryLow"], 0.4):
        phi = math.atan(mu / math.cos(math.radians(20.0)))
        eta = math.tan(lam) / math.tan(lam + phi)
        tq = P["MotorTorqueNcm"] / 100.0 * 50 * eta
        marg = P["WheelTorqueNm"] / tq
        Line("  mu %.1f: forward efficiency %.3f; a stalled 17HS08 (%.0f N.cm) puts %.2f N.m on the wheel, against KHK's"
             " %.2f N.m (PG1-50R1, Lewis): margin %.2f%s" % (mu, eta, P["MotorTorqueNcm"], tq, P["WheelTorqueNm"], marg,
                                                              "" if marg >= 1.5 else ", WARNING"))
        warn += 0 if marg >= 1.5 else 1
    run = (P["NCart"] * 0.310 + 5.0 + 0.5) * g["R"] / 1000.0
    Line("  running: worst cartridge load %.1f N at r %.2f = %.2f N.m on the wheel shaft, margin %.1f" % (
        P["NCart"] * 0.310 + 5.5, g["R"], run, P["WheelTorqueNm"] / run))
    Line("  centre distance %.1f modelled (KHK mounting distance); print the housing at %.1f for backlash" % (
        P["CentreDist"], P["CentreDist"] + 0.1))
    # CHANGED (lane lib-alt): the bias is carriage A's steel (plate, bias bar, tab); checked against the study's 612 g
    steel = [it for it in LibCarriage(g, "A", g["LibPMin"]) if it.Role == "steel"]
    vol = sum(it.Shape.Volume for it in steel)
    okBias = vol * P["SteelDensity"] >= P["BiasG"] - 1e-6
    bad += 0 if okBias else 1
    Line("  library bias: %.0f g of steel in carriage A (%s), study 612 g (6 N) %s; lowest point z %.2f" % (
        vol * P["SteelDensity"], ", ".join(it.Name for it in steel), "ok" if okBias else "SHORT",
        min(it.Shape.BoundBox.ZMin for it in steel)))
    Line()
    sl, nb = LibStructural(g, fixed)
    out += sl
    bad += nb
    # ---- CHANGED, new (lane cart-fixed): structural checks of the shared cartridge tower
    sl, rows, sb = CartStructure(g)
    out.extend(sl)
    bad += sb
    Line("Not modelled")
    Line("  belt teeth, the toothed belt clamp (slots, plate, 2 x M3), set screws, the housing's joining screws and")
    Line("  its fixing to the table, the feet's and blocks' fixing, any cover over the pulley nips and the worm mesh,")
    Line("  the tubes' and cages' supports, the beams B1/B2 and the library beams, the masks and cartridges")
    Line("  bearing retention and the worm's thrust path are drawn only as bores in the housing")
    Line("  cartridge tower (lane cart-fixed): the screws of the posts, spine, rails, head, tie and pad; the joint of")
    Line("  each web to its carriage plate (modelled as one solid); the worm housing's own strength (v1 part, turned)")
    return out, bad, warn


# ---------------------------------------------------------------------------------------------------- structure
# CHANGED, new (lane cart-fixed): the v2 brief's structural checks (S1 to S3 and its rules) for the shared cartridge
# tower. Beam formulas per member, sections and lengths from the model (PC, CartGeom). Sign convention: a vertical
# deflection is reported as its magnitude; every contribution at a point is added with its sign.
def RectJ(a, b):
    """Saint-Venant torsion constant of an a x b rectangle (a >= b), Roark's series form."""
    a, b = max(a, b), min(a, b)
    return a * b ** 3 * (1.0 / 3 - 0.21 * (b / a) * (1 - b ** 4 / (12.0 * a ** 4)))


def SpineSolve(couples, forces, ei, ls, lp, cb, kp):
    """Cantilever spine fixed through a base of rotational compliance cb (rad per N.mm), EI = ei up to ls, rigid
    from ls to lp (the idler head), and an elastic prop kp (N/mm, 0 = none) at lp. couples: [(a, m)], forces:
    [(a, F)] in the bending plane at height a over the base top. Returns (slope(a), v(a), M at the base, R)."""
    n = 1200
    dz = lp / n
    zs = [i * dz for i in range(n + 1)]

    def Run(cp, fs, rUnit):
        m0 = [sum(m for a, m in cp if a > z) + sum(f * (a - z) for a, f in fs if a > z) - rUnit * (lp - z)
              for z in zs]
        th = [cb * m0[0]]
        for i in range(1, n + 1):
            e1 = ei if zs[i - 1] < ls else ei * 1e6
            th.append(th[-1] + 0.5 * (m0[i - 1] + m0[i]) / e1 * dz)
        v = [0.0]
        for i in range(1, n + 1):
            v.append(v[-1] + 0.5 * (th[i - 1] + th[i]) * dz)
        return m0, th, v

    m0, th0, v0 = Run(couples, forces, 0.0)
    r = 0.0
    if kp > 0:
        m1, th1, v1 = Run([], [], 1.0)
        r = kp * v0[-1] / (1 - kp * v1[-1])
        m0 = [a - r * (lp - z) for a, z in zip(m0, zs)]
        th0 = [a + r * b for a, b in zip(th0, th1)]
        v0 = [a + r * b for a, b in zip(v0, v1)]

    def At(arr, a):
        i = max(0, min(n, int(round(a / dz))))
        return arr[i]
    return (lambda a: At(th0, a)), (lambda a: At(v0, a)), m0[0], r


def CartStructure(g):
    """S1 working (sustained), S2 stall, S3 handling, and the brief's rules, for the parts of the shared tower."""
    q = CartGeom(g)
    out, bad = [], [0]
    rows = []
    Ea, Ga, Es, Gs = Mat["AlE"], Mat["AlG"], Mat["StE"], Mat["StG"]
    aAl, aSt = Mat["AlYield"] / Mat["YieldSF"], Mat["StYield"] / Mat["YieldSF"]
    aSh, aBo = Mat["ShaftYield"] / Mat["YieldSF"], Mat["BoltYield"] / Mat["YieldSF"]
    s1Max, s3Max = Mat["S1Max"], Mat["S3Max"]

    def Row(member, case, load, defl, dmax, stress, smax, note=""):
        ok = (defl is None or abs(defl) <= dmax + 1e-9) and (stress is None or stress <= smax + 1e-9)
        bad[0] += 0 if ok else 1
        dtx = "-" if defl is None else "%.4f mm (<= %.2f)" % (abs(defl), dmax)
        stx = "-" if stress is None else "%.1f MPa (<= %.0f)" % (stress, smax)
        line = "%-24s | %-2s | %-40s | %-21s | %-20s | %s" % (member, case, load, dtx, stx, "ok" if ok else "FAIL")
        rows.append(line + (" (%s)" % note if note else ""))
        out.append("  " + line)
        if note:
            out.append("      " + note)

    # ---- sections
    bx, by = PC["SpineBX"], PC["SpineBY"]
    spIx, spIy = bx * by ** 3 / 12, by * bx ** 3 / 12          # Ix: bending in y (weak); Iy: bending in x
    spZx, spZy = bx * by ** 2 / 6, by * bx ** 2 / 6
    spJ = RectJ(bx, by)
    ls = PC["SpineTop"] - q["BaseTop"]
    lp = PC["TieZ"][0] + (PC["TieZ"][1] - PC["TieZ"][0]) / 2 - q["BaseTop"]      # tie line over the base top
    t = PC["BaseBarT"]
    lb = PC["BasePostY"][1][0] - PC["BasePostY"][0][1]
    barI, barJ = bx * t ** 3 / 12, RectJ(bx, t)
    slotW = (q["BeltX1"] + PC["SlotMargin"]) - (q["BeltX0"] - PC["SlotMargin"])
    barZs = (bx - slotW) * t ** 2 / 6                         # bar section through a belt slot
    postI = bx ** 4 / 12
    postZ = bx ** 3 / 6
    hPost = PC["BasePostZ1"]
    cbx = lb / (12 * Es * barI)                               # central couple on a simply supported bar
    cby = 1.0 / (4 * Gs * barJ / lb) + hPost / (2 * Es * postI)   # the bar twisting, each half into a post
    fx0, fx1, fy0, fy1 = PC["FrontPost"]
    fpB = min(fx1 - fx0, fy1 - fy0)
    fpI, fpZ = fpB ** 4 / 12, fpB ** 3 / 6
    fpL = lp + q["BaseTop"]
    tieL = PC["HeadY"][0] - fy1
    tieT, tieH = PC["TieX"][1] - PC["TieX"][0], PC["TieZ"][1] - PC["TieZ"][0]
    tieA = tieT * tieH
    kPost = 3 * Es * fpI / fpL ** 3
    kTie = Ea * tieA / tieL
    kProp = 1.0 / (1.0 / kPost + 1.0 / kTie)
    nb, sb = PC["BlkN"], PC["BlkL"] + PC["BlkGap"]
    zb = BlockZ(0.0)
    # pitch and yaw: the blocks as springs k at their centres plus each block's own tilt (k L1^2 / 12); roll: k
    # (WR/2)^2 per block. Both models ASSUMED (HIWIN gives no moment stiffness)
    kBlk = PC["BlkK"] * sum(z * z for z in zb) + nb * PC["BlkK"] * PC["BlkL1"] ** 2 / 12
    kRoll = nb * PC["BlkK"] * (PC["RailWR"] / 2) ** 2
    tw = PC["WebT"]

    # ---- moving mass per carriage (6061 parts from the model, the block from the catalog)
    wt = {}
    for k in "CD":
        p0, p1 = PadRange(g, k)
        vol = sum(it.Shape.Volume for it in CartCarriage(g, k, (p0 + p1) / 2) if it.Role == "cut")
        wt[k] = (vol * Mat["AlRho"] + PC["BlkN"] * PC["BlkG"]) * 9.81e-3

    def Web(k):
        return q["Web"][k]

    def WebEI(k, s):
        return Ea * tw * WebDepth(Web(k), s) ** 3 / 12

    def WebInt(k, sF, sP, fn):
        """Integral over the web from max(sF, sP, WebFar) to its root sH of (s - sF)(s - sP) / fn(s)."""
        w = Web(k)
        a, b = max(sF, sP, PC["WebFar"]), w["sH"]
        n = 400
        tot = 0.0
        for i in range(n):
            s = a + (b - a) * (i + 0.5) / n
            tot += (s - sF) * (s - sP) / fn(s) * (b - a) / n
        return tot

    def WebTwist(k, s0, torque):
        w = Web(k)
        a, b = max(s0, PC["WebFar"]), w["sH"]
        n = 200
        tot = 0.0
        for i in range(n):
            s = a + (b - a) * (i + 0.5) / n
            dpt = WebDepth(w, s)
            tot += torque / (Ga * RectJ(dpt, tw)) * (b - a) / n
        return tot

    def Pts(k):
        """Pad points: name, plan point, s along the arm, side offset (0 on the web line)."""
        cx, cy = g["Col"][k]
        th = q["Theta"][k]
        u, n = (math.cos(th), math.sin(th)), (-math.sin(th), math.cos(th))
        r = PC["PadR"]
        return [("far edge", (cx - r * u[0], cy - r * u[1]), -r, 0.0),
                ("near edge", (cx + r * u[0], cy + r * u[1]), r, 0.0),
                ("side edge +", (cx + r * n[0], cy + r * n[1]), 0.0, r),
                ("side edge -", (cx - r * n[0], cy - r * n[1]), 0.0, -r),
                ("centre", (cx, cy), 0.0, 0.0)]

    def Rot(loads, kOwn):
        """Spine rotation (about x, about y) at each loaded carriage, plus the own block's tilt. loads: {k: (F down at
        plan point (x, y), carriage height a over the base top)}. Returns {k: (wx, wy)}, base moments, prop force."""
        cy_, cx_ = [], []
        for k, (f, (px, py), a) in loads.items():
            bxp, byp = q["BeltPt"][k]
            dx, dy = px - bxp, py - byp
            cy_.append((a, f * dy))      # bending in y: 2D couple = -m_x = F dy
            cx_.append((a, f * dx))      # bending in x: 2D couple = m_y = F dx
        sy, vy, my0, ry = SpineSolve(cy_, [], Es * spIx, ls, lp, cbx, kProp)
        sx, vx, mx0, rx = SpineSolve(cx_, [], Es * spIy, ls, lp, cby, 0.0)
        res = {}
        for k, (f, (px, py), a) in loads.items():
            bxp, byp = q["BeltPt"][k]
            dx, dy = px - bxp, py - byp
            wx, wy = -sy(a), sx(a)
            if k == kOwn:
                wx += (-f * dy) / kBlk
                wy += (f * dx) / kBlk
            res[k] = (wx, wy)
        return res, my0, mx0, ry

    def VertAt(k, wv, pt):
        bxp, byp = q["BeltPt"][k]
        rx_, ry_ = pt[0] - bxp, pt[1] - byp
        return wv[0] * ry_ - wv[1] * rx_

    def CarA(k, pad):
        return pad - ClampDrop(k) - q["BaseTop"]

    out.append("Structure of the shared cartridge tower (lane cart-fixed; v2 brief S1 to S3 and rules)")
    out.append("  materials: 6061-T6 E %.0f GPa, allowable %.0f MPa (yield %.0f / %.1f); 1018 steel E %.0f GPa, "
               "allowable %.0f MPa" % (Ea / 1000, aAl, Mat["AlYield"], Mat["YieldSF"], Es / 1000, aSt))
    out.append("  (yield 370 and the factor 1.5 ASSUMED); no printed part carries load in this tower, so PETG creep "
               "does not enter S1;")
    out.append("  S1 is the structure's share at the pad (the belt's stretch is in the drive's own 0.05 of the budget)")
    out.append("  spine 1018 %.2f (x) x %.3f (y), %.1f long over the base top; base bar %.2f x %.2f spanning %.2f "
               "between posts;" % (bx, by, ls, bx, t, lb))
    out.append("  top tie 6061 %.2f x %.1f, %.1f long, to a %.1f square 1018 front post %.1f tall: prop %.0f N/mm in y "
               "(post %.0f, tie %.0f)" % (tieT, tieH, tieL, fpB, fpL, kProp, kPost, kTie))
    out.append("  guide: %d MGN9C %.1f apart on MGN9, radial stiffness %.0f N/um each (HIWIN, Z0); pitch and yaw %.2e"
               " N.mm/rad," % (nb, sb, PC["BlkK"] / 1000, kBlk))
    out.append("  roll %.2e (moment stiffness models ASSUMED: HIWIN gives none); moving mass C %.0f g, D %.0f g"
               % (kRoll, wt["C"] / 9.81e-3, wt["D"] / 9.81e-3))
    for k in "CD":
        w = Web(k)
        out.append("  web %s: 6061 %.2f thick, inner depth %.1f (s %.1f..%.1f), neck %.1f deep (s %.1f..%.1f), root %.0f "
                   "deep to s %.1f" % (k, tw, w["Din"] - PC["PadT"], PC["WebFar"], w["sT"], w["Top2"] + w["Din"],
                                       w["sT"], w["sH"], PC["PlateH"], w["sEnd"]))
    out.append("  member                   | case | load                                     | deflection            | "
               "stress               | verdict")

    # ---- S1: every fill state of the coupled pair (C holds n, D 40 - n), every pad point
    worst = {}
    for n in range(1, Mat["NCart"] + 1):
        tt = (P["CPick"] - n * g["CartP"] - g["CPMin"]) / (g["CPMax"] - g["CPMin"])
        pads = Pads(g, "cart", tt)
        cnt = {"C": n, "D": Mat["NCart"] - n}
        for k in "CD":
            f = {kk: cnt[kk] * Mat["CartN"] + wt[kk] for kk in "CD"}
            loads = {kk: (f[kk], g["Col"][kk], CarA(kk, pads[kk])) for kk in "CD"}
            rot, my0, mx0, ry = Rot(loads, k)
            sStack = cnt[k] * Mat["CartN"]
            for nm, pt, s, side in Pts(k):
                dRot = VertAt(k, rot[k], pt)
                dWeb = -f[k] * WebInt(k, 0.0, s, lambda ss: WebEI(k, ss))
                dPad = 0.0
                if side:
                    pr = sStack / (math.pi * PC["PadR"] ** 2)
                    dPad = -pr * PC["PadR"] ** 4 / (8 * Ea * PC["PadT"] ** 3 / 12)
                dd = dRot + dWeb + dPad
                if k not in worst or abs(dd) > abs(worst[k][0]):
                    worst[k] = (dd, n, nm, dRot, dWeb, dPad, f[k])
    for k in "CD":
        dd, n, nm, dRot, dWeb, dPad, fk = worst[k]
        Row("pad %s top (whole chain)" % k, "S1", "%.1f N stack+parts, C holds %d" % (fk, n), dd, s1Max, None, 0,
            "worst point %s: spine, base and block %.4f, web %.4f, pad plate %.4f" % (nm, dRot, dWeb, dPad))
    # S1 stresses at the heaviest stack
    for k in "CD":
        w = Web(k)
        fk = Mat["NCart"] * Mat["CartN"] + wt[k]
        neck = w["Top2"] + w["Din"]
        sig = fk * w["sH"] / (tw * neck ** 2 / 6)
        Row("web %s neck" % k, "S1", "%.1f N at the column axis" % fk, None, 0, sig, aAl)

    # ---- S2: 110 N at the worst pad point, plus the full stack and the parts, the other column at S1
    f2 = {k: Mat["StallN"] + Mat["NCart"] * Mat["CartN"] + wt[k] for k in "CD"}
    for k in "CD":
        other = "D" if k == "C" else "C"
        w = Web(k)
        neck = w["Top2"] + w["Din"]
        zN = tw * neck ** 2 / 6
        jN = RectJ(neck, tw)
        pts = Pts(k)
        far, side = pts[0], pts[2]
        sB = f2[k] * (w["sH"] - far[2]) / zN
        Row("web %s neck" % k, "S2", "%.0f N at the pad's far edge" % f2[k], None, 0, sB, aAl)
        tq = f2[k] * PC["PadR"]
        sBs = f2[k] * w["sH"] / zN
        tau = tq * tw / jN
        Row("web %s neck" % k, "S2", "%.0f N at the pad's side edge" % f2[k], None, 0,
            math.sqrt(sBs ** 2 + 3 * tau ** 2), aAl, "bending %.1f, torsion %.1f MPa (von Mises)" % (sBs, tau))
        beff = 30.0
        Row("pad %s plate" % k, "S2", "%.0f N at the side edge" % f2[k], None, 0,
            f2[k] * PC["PadR"] / (beff * PC["PadT"] ** 2 / 6), aAl, "cantilever strip %.0f wide (ASSUMED)" % beff)
        bxp, byp = q["BeltPt"][k]
        mxb, myb = f2[k] * abs(far[1][1] - byp), f2[k] * abs(far[1][0] - bxp)
        # the couple's forces on the outer blocks (radial from pitch, lateral from yaw), summed as one load against C0
        arm = max(zb) - min(zb)
        pb = (mxb + myb) / arm
        fs = PC["BlkC0"] / pb
        ok = fs >= Mat["BlkSF"]
        bad[0] += 0 if ok else 1
        line = "%-24s | %-2s | %-40s | %-21s | %-20s | %s" % (
            "MGN9C blocks %s" % k, "S2", "MP %.2f, MY %.2f N.m -> %.0f N/block" % (mxb / 1000, myb / 1000, pb), "-",
            "static fs %.2f (>= %.1f)" % (fs, Mat["BlkSF"]), "ok" if ok else "FAIL")
        rows.append(line)
        out.append("  " + line)
        scr = pb / 2 / 5.03
        Row("block %s screws 4 x M3" % k, "S2", "%.0f N per block on its two loaded screws" % pb, None, 0, scr, aBo)
        # spine, base, tie and front post: the stalled column at its highest carriage, the other one at S1 (full)
        worstSp = None
        for tt in (0.0, 0.5, 1.0):
            pads = Pads(g, "cart", tt)
            loads = {k: (f2[k], far[1], CarA(k, pads[k])),
                     other: (Mat["NCart"] * Mat["CartN"] + wt[other], g["Col"][other], CarA(other, pads[other]))}
            rot, my0, mx0, ry = Rot(loads, k)
            sSp = abs(my0) / spZx + abs(mx0) / spZy
            if worstSp is None or sSp > worstSp[0]:
                worstSp = (sSp, my0, mx0, ry, tt)
        sSp, my0, mx0, ry, tt = worstSp
        Row("spine at its base (%s)" % k, "S2", "%.0f N at %s's far edge, t %.1f" % (f2[k], k, tt), None, 0, sSp, aSt,
            "Mx %.2f, My %.2f N.m" % (my0 / 1000, mx0 / 1000))
        sBar = abs(my0) / 2 / barZs
        tauBar = abs(mx0) / 2 * t / barJ
        Row("base bar (%s)" % k, "S2", "the spine's base moments", None, 0, math.sqrt(sBar ** 2 + 3 * tauBar ** 2), aSt,
            "bending %.1f through a belt slot, torsion %.1f MPa" % (sBar, tauBar))
        Row("base posts (%s)" % k, "S2", "half the twisting moment each", None, 0, abs(mx0) / 2 / postZ, aSt)
        pcr = math.pi ** 2 * Ea * (tieH * tieT ** 3 / 12) / tieL ** 2
        Row("top tie (%s)" % k, "S2", "prop force %.1f N (Euler %.0f N)" % (ry, pcr), None, 0, abs(ry) / tieA, aAl)
        if abs(ry) * 3 > pcr:
            bad[0] += 1
            out.append("      FAIL: the tie's Euler load is under 3 x its force")
        Row("front post (%s)" % k, "S2", "prop force %.1f N at z %.0f" % (ry, fpL), None, 0, abs(ry) * fpL / fpZ, aSt)
    t2 = max(f2.values()) + PC["BeltPreload"]
    lev = PC["HeadX"][0] - (PC["IdX"][0] + PC["IdX"][1]) / 2
    Row("idler axles M5", "S2", "%.0f N belt over a 90 deg wrap, lever %.2f" % (t2, lev), None, 0,
        math.sqrt(2) * t2 * lev / (math.pi * 4.134 ** 3 / 32), aBo, "minor diameter 4.134")
    lev2 = (PC["DriveTeethX"][0] + PC["DriveTeethX"][1]) / 2 - (q["HousingX1"] - P["B608"][2] / 2)
    Row("drive shaft overhang", "S2", "%.0f N (both runs) at %.1f from the 608" % (2 * t2, lev2), None, 0,
        2 * t2 * lev2 / (math.pi * P["ShaftD"] ** 3 / 32), aSh)
    Row("belt clamp screws 2 x M3", "S2", "%.0f N belt" % t2, None, 0, t2 / (2 * 5.03), aBo)

    # ---- S3: 20 N in any direction at the free ends
    fh = Mat["HandN"]
    for k in "CD":
        w = Web(k)
        pts = Pts(k)
        cx, cy = g["Col"][k]
        th = q["Theta"][k]
        u, nrm = (math.cos(th), math.sin(th)), (-math.sin(th), math.cos(th))
        p0, p1 = PadRange(g, k)
        padTop = p1                                   # the highest pad: the longest spine lever
        a = CarA(k, padTop)
        # vertical at the far and the side edge
        for idx in (0, 2):
            nm, pt, s, side = pts[idx]
            rot, my0, mx0, ry = Rot({k: (fh, pt, a)}, k)
            dd = VertAt(k, rot[k], pt) - fh * WebInt(k, s, s, lambda ss: WebEI(k, ss))
            note = ""
            if side:
                beff = 30.0
                dPl = fh * PC["PadR"] ** 3 / (3 * Ea * beff * PC["PadT"] ** 3 / 12)
                dTw = WebTwist(k, 0.0, fh * PC["PadR"]) * PC["PadR"]
                dd = dd - dPl - dTw
                note = "pad strip %.4f, web twist %.4f" % (dPl, dTw)
            sig = fh * (w["sH"] - s) / (tw * (w["Top2"] + w["Din"]) ** 2 / 6)
            Row("pad %s %s" % (k, nm), "S3", "20 N vertical, pad at its top", dd, s3Max, sig, aAl, note)
        # horizontal, tangential (across the web) at the far edge
        nm, pt, s, side = pts[0]
        ft = (fh * nrm[0], fh * nrm[1])
        dLat = fh * WebInt(k, s, s, lambda ss: Ea * WebDepth(w, ss) * tw ** 3 / 12)
        dTw = WebTwist(k, s, fh * (w["Din"] - PC["PadT"]) / 2) * (w["Din"] - PC["PadT"]) / 2
        rpx, rpy = q["RailPt"][k]
        mz = (pt[0] - rpx) * ft[1] - (pt[1] - rpy) * ft[0]
        dRoll = abs(mz) / kRoll * abs(mz) / fh
        spx = (q["SpineX"][0] + q["SpineX"][1]) / 2
        mzs = (pt[0] - spx) * ft[1] - (pt[1] - q["yL"]) * ft[0]
        dTor = abs(mzs) * a / (Gs * spJ) * abs(mzs) / fh
        d = ClampDrop(k)
        syy, vyy, _, _ = SpineSolve([(a, ft[1] * d)], [(a, ft[1])], Es * spIx, ls, lp, cbx, kProp)
        sxx, vxx, _, _ = SpineSolve([(a, ft[0] * d)], [(a, ft[0])], Es * spIy, ls, lp, cby, 0.0)
        dBend = abs((vxx(a) + sxx(a) * d) * nrm[0] + (vyy(a) + syy(a) * d) * nrm[1])
        dd = dLat + dTw + dRoll + dTor + dBend
        sig = fh * (w["sH"] - s) / ((w["Top2"] + w["Din"]) * tw ** 2 / 6)
        Row("pad %s far edge" % k, "S3", "20 N across the web, pad at its top", dd, s3Max, sig, aAl,
            "web bending %.4f, web twist %.4f, block roll %.4f, spine twist %.4f, spine bending %.4f"
            % (dLat, dTw, dRoll, dTor, dBend))
        # horizontal, along the web
        syy, vyy, _, _ = SpineSolve([(a, fh * u[1] * d)], [(a, fh * u[1])], Es * spIx, ls, lp, cbx, kProp)
        sxx, vxx, _, _ = SpineSolve([(a, fh * u[0] * d)], [(a, fh * u[0])], Es * spIy, ls, lp, cby, 0.0)
        dBend = abs((vxx(a) + sxx(a) * d) * u[0] + (vyy(a) + syy(a) * d) * u[1])
        dPitch = fh * d / kBlk * d
        Row("pad %s far edge" % k, "S3", "20 N along the web, pad at its top", dBend + dPitch, s3Max, None, 0,
            "spine bending %.4f, block pitch %.4f" % (dBend, dPitch))
    # spine top (idler head corner)
    hz = PC["HeadZ1"] - q["BaseTop"]
    syy, vyy, myb, ryy = SpineSolve([], [(hz, fh)], Es * spIx, ls, lp, cbx, kProp)
    Row("idler head corner", "S3", "20 N in y (tied)", vyy(hz), s3Max, abs(myb) / spZx, aSt,
        "free, without the tie: %.4f" % SpineSolve([], [(hz, fh)], Es * spIx, ls, lp, cbx, 0.0)[1](hz))
    sxx, vxx, mxb, _ = SpineSolve([], [(hz, fh)], Es * spIy, ls, lp, cby, 0.0)
    Row("idler head corner", "S3", "20 N in x", vxx(hz), s3Max, abs(mxb) / spZy, aSt)
    ovL = q["SpineY"][0] - PC["HeadY"][0]
    hI = (PC["HeadX"][1] - PC["HeadX"][0]) * (PC["HeadZ1"] - PC["SpineTop"]) ** 3 / 12
    Row("idler head overhang", "S3", "20 N down at its -y corner, %.1f out" % ovL, fh * ovL ** 3 / (3 * Ea * hI),
        s3Max, fh * ovL / (hI / ((PC["HeadZ1"] - PC["SpineTop"]) / 2)), aAl)
    Row("front post top", "S3", "20 N in x or y, free (tie ignored)", fh * fpL ** 3 / (3 * Es * fpI), s3Max,
        fh * fpL / fpZ, aSt)
    Row("top tie mid-span", "S3", "20 N in x (across its 4.76)", fh * tieL ** 3 / (48 * Ea * tieH * tieT ** 3 / 12),
        s3Max, fh * tieL / 4 / (tieH * tieT ** 2 / 6), aAl, "simply supported, %.1f span" % tieL)
    Row("top tie mid-span", "S3", "20 N in z", fh * tieL ** 3 / (48 * Ea * tieT * tieH ** 3 / 12), s3Max,
        fh * tieL / 4 / (tieT * tieH ** 2 / 6), aAl)
    Row("carriage plate corner", "S3", "20 N at its +x corner", None, 0, None, 0,
        "the plate is screwed to its block over the block's whole width (x %.1f..%.1f): no free end"
        % (PC["RailX"] - PC["BlkW"] / 2, PC["RailX"] + PC["BlkW"] / 2))

    # ---- rules
    out.append("  rules (v2 brief):")
    out.append("    printed load-carrying walls >= 4 mm: no printed part of this tower carries load (the drive pulley's"
               " two 1.5 mm printed")
    out.append("      flanges only guide the belt's edges); ok")
    out.append("    printed members over 6 x their smallest section: none; ok")
    out.append("    guides: two MGN9 rails screwed to the spine along their whole %.1f length (M3 at pitch 20); no rods;"
               " ok" % ls)
    out.append("    anchored and braced: the base posts and the front post stand on the table (fixing not modelled);"
               " the spine's top is")
    out.append("      tied in y (its weak axis) by the top tie to the front post (prop %.0f N/mm); in x the spine is %.2f "
               "deep; ok" % (kProp, bx))
    out.append("  structural checks: %d failed" % bad[0])
    out.append("")
    return out, rows, bad[0]


# ---------------------------------------------------------------------------------------------------- output
def Main():
    g = Layout()
    fixed, refs, brackets, notch = Fixed(g)
    checks, bad, warn = Checks(g, fixed, refs, brackets, notch)
    print("\n".join(checks))
    outDir = os.path.join(Root, "CAD", "Belt Elevator")
    os.makedirs(outDir, exist_ok=True)
    base = os.path.join(outDir, "BeltElevator_" + Version)
    open(base + "_Checks.txt", "w", encoding="ascii", newline="\n").write(
        "\n".join(checks) + "\n\n%d check(s) failed, %d warning(s)\n" % (bad, warn))

    # snapshot: library columns level (16 and 16), C full and D empty
    libT = ((P["S0"] - 16 * g["LibP"]) - g["LibPMin"]) / (g["LibPMax"] - g["LibPMin"])
    moving = Moving(g, "lib", libT)[0] + Moving(g, "cart", 0.0)[0]
    doc = FreeCAD.newDocument("BeltElevator")
    groups, objs = {}, []

    def Add(it):
        if it.Group not in groups:
            groups[it.Group] = doc.addObject("App::DocumentObjectGroup", it.Group)
        o = doc.addObject("Part::Feature", it.Name)
        o.Shape = it.Shape
        groups[it.Group].addObject(o)
        if FreeCAD.GuiUp:
            o.ViewObject.ShapeColor = tuple(c / 255.0 for c in it.Color)
        if it.Role != "zone":
            objs.append(o)
        return o

    for it in fixed + moving + refs:
        Add(it)
    head, _ = Sto["HeadEnvelope"](g["Col"]["A"][0], g["Col"]["A"][1], g["LibFace"], 0.0)
    h = doc.addObject("Part::Feature", "HeadEnvelopeAtA")
    h.Shape = head
    doc.recompute()
    doc.saveAs(base + ".FCStd")
    import Import
    Import.export(objs, base + "_Assembly.step")
    # one STEP per printed or cut part, at the origin
    done = set()
    for it in fixed + moving:
        if it.Role not in ("printed", "steel", "cut") or not it.PartKey or it.PartKey in done:   # CHANGED: cut plates
            continue
        done.add(it.PartKey)
        s = it.Shape.copy()
        bb = s.BoundBox
        s.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
        s.exportStep(base + "-" + it.PartKey + ".step")
    FreeCAD.closeDocument(doc.Name)
    print("\n%d check(s) failed, %d warning(s); wrote %s" % (bad, warn, outDir))


Main()
