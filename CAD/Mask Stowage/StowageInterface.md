# Storage towers interface (v20261128-A)

This file states the interface between the storage towers, the prep towers, the control box and the gantry head
(issue #275). The numbers live in [`tools/stowage_interface.py`](../../tools/stowage_interface.py), which imports
nothing from FreeCAD. [`tools/build_stowage_interface.py`](../../tools/build_stowage_interface.py) builds
`StowageInterface_Envelope.step` from it and writes `StowageInterface_Checks.txt`. Run it with FreeCAD's console:

```
freecadcmd tools/build_stowage_interface.py
```

Every table below repeats the module. If a number here and the module differ, the module is right and this file
is stale.

The layout is S3 with the K1 belt and worm drive ([ADR-0023](../../docs/adr/0023-storage-s3-layout-with-k1-belt-drive.md)).
Library columns A and B are coupled on a new U axis. The cartridge tower's columns C (fresh) and D (spent) are
coupled on the I axis. The prep towers T1 and T2 stand on the control box lid.

## Change rule

The storage lead owns this interface (session "lead mask library and cartridge"). A value changes only by a PR
that edits `tools/stowage_interface.py` and reruns the generator, with 0 failed checks. Part generators read
these values and never redefine them. A part builder who needs a different value asks the storage lead first.

## Source tags

| Tag | Meaning |
|---|---|
| ASSUMED | a layout choice or an estimate nobody has measured |
| UNMEASURED | a physical quantity that must be measured on the machine |
| UNCONFIRMED | supplied by another lead and not yet confirmed by it |
| PROVISIONAL | set by a study that is still running (the pitches wait on #247) |
| PLACEHOLDER | a volume reserved for a study that has not reported (the camera, #240) |
| INTERFACE | chosen here, for the reason given |

## Frame and machine coordinates

The frame is the one in `tools/build_mask_stowage.py`:

- x is the distance from the strip's left edge, along machine +X.
- y is the distance from the inner front wall, toward the back.
- z is the height above the table.

A head height is its ring face: the plane of the head's coupling ring. It is also the top plate face of a
coupled cartridge.

| Quantity | Value | Source |
|---|---|---|
| Strip | x 0 to 266.7 (10.5 in), y 0 to 458.79 (18 1/16 in) | owner, 2026-11-16 |
| Usable strip | x 0 to 257.525, y 0 to 458.79 | box left panel's screw heads at x 258.525, less 1 mm |
| Control box | 457 x 342.9 x 279.4 frame, centred in y (y 0.894 to 457.894) | `tools/draw_wiring.py`, ADR-0018 |
| Box lid | x 266.7 to 609.6, top panel at z 282.575, screw heads to 287.575 | `tools/draw_wiring.py` BoxH, PanelT, HeadM5H |
| Lift-out clearance | nothing on the lid above z 297.05 while the box comes out | ADR-0015: member at 335, lift 37.95 |
| Machine X | X = 350 + x | owner's belief, 2026-11-19: ASSUMED, UNMEASURED |
| Head reach in x | to x 420 (X_MAX_POS 770 less 350) | ASSUMED, UNMEASURED |
| Head reach in y | y 93.69 to 293.69 (200 mm of Y; the rear axis is 6.5 in from the back wall) | owner, 2026-11-16; Configuration.h |
| Machine Y | Y = y - 93.69 if Y0 is at the front, Y = 293.69 - y if it is at the back | UNMEASURED: Y0's end is not known in this frame |
| Machine Z | Z = 396.7 - ring face (Gripper-B's ring face is 396.7 above the table at Z0) | owner, 2026-11-16; #274's body, pending its merge |
| Ring face range | 142.7 to 396.7 (about 10 in of Z); 210.7 and up with the legacy Z_MAX_POS 186 | owner; Configuration.h |

Every storage work face lies at 308.0 or higher, which is Z 88.7 or less. The storage towers need no change to
the legacy Z limit. Gripper-B's own Z limit is still #222's.

## Owners

| Keep-in (STEP solid) | Owner | Part builder | Status |
|---|---|---|---|
| `LibraryTower`, `LibraryPadRise`, `Payload_A`, `Payload_B` | storage lead | belt model migration onto the interface | from `build_belt_elevator.py` v20261128-A |
| `CartridgeTower`, `Payload_C`, `Payload_D` | storage lead | belt model migration; D bin (#37) | from `build_belt_elevator.py` v20261128-A |
| `PrepTowers`, `Payload_T1`, `Payload_T2` | storage lead | mask stowage migration onto S3 | from `build_mask_stowage.py` |
| `CameraKeepIn` | storage lead, for #240 | #240 camera mount study | PLACEHOLDER |
| `CableRoutes` | storage lead in the strip; control box electronics lead at the wall | both | UNCONFIRMED |
| `HeadSwept` | gantry head lead | #274 | from #274's body, pending its merge |

Hardware of an owner stays inside its keep-in at every state of its travel. The masks or cartridges it holds stay
inside its payload zones.

## Column axes

| Column | Plan axis (x, y) | What | Latch slide |
|---|---|---|---|
| A | (67.5, 103.69) | library column on U (the old L2) | +-10 in y |
| B | (67.5, 283.69) | library column on U (the old L1) | +-10 in y |
| C | (196.0, 213.69) | fresh cartridges, on I | none |
| D | (196.0, 93.69) | spent cartridges, on I | none |
| T1 | (345.0, 283.69) | prep tower on the box lid | +-10 in y |
| T2 | (345.0, 103.69) | prep tower on the box lid | +-10 in y |

Source: `tools/build_mask_stowage.py` Layout(), as the merged check reports list it. The y rows sit 10 mm inside
the head's reach band, so a pick can slide 10 mm either way (latch test, issue 226).

## Faces and travels

| Quantity | Value | Source |
|---|---|---|
| S0, the library's placement surface | 344.0 | L-E study, `build_belt_elevator.py` S0 |
| Library pick and place face | 344.328 = S0 - bare pitch + combo pitch | L-E |
| Library ceiling (hardware outside the stacks) | 337.0 | L-E: S0 - 7 |
| C pick face | 350.0 | #233 |
| C tube rim | 344.238 | one pitch and 1 mm under the pick |
| D eject face | 355.0 | #233 |
| D landing top and tube rim | 339.5 | #272 lane cart-d |
| Released cartridge's bottom over D | 350.238; it falls 10.74, 15.5 from the eject face | #272 |
| Tower seat | 302.575 (20 above the top panel at 282.575) | `build_mask_stowage.py` |
| Tower pick face | 308.037, bare or armed | `build_mask_stowage.py` |
| Library pads | 179.726 to 344.0; pad A + pad B = 523.726 | L-E |
| U travel (pad A) | 164.274 = 32 bare pitches | derived |
| C pad | 159.52 to 345.238 | `build_belt_elevator.py` |
| D pad | 149.02 to 334.738; pad C + pad D = 494.258 | `build_belt_elevator.py` |
| I travel (pad C) | 185.718 = 39 cartridge pitches | derived |
| Library | 32 masks | study library_size |
| C | 40 cartridges when full; D takes all 40 | `build_mask_stowage.py` ColCap |
| Largest device | 32 layers | `build_mask_stowage.py` DeviceLayers |

## Mask and cartridge

Read from `tools/build_filter_cartridge.py`, lobe hold variant, by building it. The generator rebuilds it on every
run and fails if a value drifts by more than 0.001.

| Quantity | Value | Where in `build_filter_cartridge.py` |
|---|---|---|
| Combo pitch (mask bottom to ring face, bare or armed) | 5.462 | levels RingFace |
| Cartridge pitch (bottom to plate face) | 4.762 | levels StackPitch |
| Bare mask pitch (one bare mask on another) | 5.1336 | top of the balls and ear bosses |
| Mask frame | r 56.0 | FrameOD |
| Ball-lobe ears (0, 120, 240 deg) | r 66.5 | LobeEarOuterR |
| Label ear | r 51.7 to 72.5, 14.5 wide, at 270 deg; filleted corner at r 72.77 | LabelEarDims(), LabelAngle |
| Cartridge plate (widest part) | r 54.5 | PlateOD |
| Head balls | r 56.5 to 60.5, 1.5 under the ring face | BallR, BallD, BallProtrusion |
| C and D tube bore | r 56.0 = plate r + 1.5 | issue 275; `build_belt_elevator.py` TubeBore |

The pitches are PROVISIONAL: #247 studies a thinner cartridge. A mask can seat at any of three angles (the
coupling is three-fold symmetric), so a mask's footprint is the r 66.5 circle and the label ear at 270, 30 and
150 deg.

## Head envelope

Gripper-B, stepped, as radius by height above the ring face F. The steps come from #274's body (public), pending
its merge. The gantry head lead is confirming the ring-face reference and the legs' sector frame. Nothing comes
from Wonjin Kim's CAD.

| Step | r | From F | Part | Note |
|---|---|---|---|---|
| Balls | 60.5 | -1.5 to 0 | inner | `build_filter_cartridge.py` |
| Ecoflex pad | 40.0 | -5.9 to -1.5 | inner | #274 says 3.8 under F, #222 says 5.9: UNRESOLVED, the larger is kept |
| Legs | 74.2 | -0.7 to +24 | outer | three sectors of about +-8 deg; modelled as a full circle. The 0.7 drop is the Gripper-B v33 preview's |
| Racks, retracted | 83.7 | +24 to +50 | outer | #274 gives +25; +24 to +25 is not stated and takes the larger neighbor |
| Body | 86.9 | +50 to +63.4 | outer | |
| Top | 60.0 | +63.4 to +113.4 | outer | |
| Z carriage | 50.0 | +113.4 to z 560 | outer | `build_mask_stowage.py` HeadMastR, MastTop: ASSUMED |

The checks grow the head by 2 mm, radially and downward. A keep-in that touches `HeadSwept` keeps 2 mm to the
real head. The inner steps act on the stack being worked. Their contact with it is
`build_filter_cartridge.py`'s to check, not this interface's.

## Moves and transit faces

Storage moves go straight down at a stack and straight across at a transit face. There is one face per move:

| Move | Face | Carries | Why |
|---|---|---|---|
| A to B and back (digging, restacking) | 354.0 (Z 42.7) | a bare mask | L-E's value, kept. The grown legs overlap C's top cartridge by 2.2 mm in plan and stay 1.3 mm over it. A carried mask's grown footprint ends 1.5 mm short of C's column in plan, and it clears a column's stack top (S0) by 2.5 |
| Every other storage move: A or B to T1 or T2 and back, C to T1 or T2, T1 or T2 to D, crossing the strip toward the work area, and empty moves | 360.0 (Z 36.7) | up to an armed mask | Clears StorageCeiling 350 with an armed mask (5.462) under the face and the 2 mm margin, with 2.5 to spare. One plane for the whole strip, so no move needs a height of its own |

StorageCeiling is 350.0 (INTERFACE). No storage hardware or payload in the strip rises above it. C's top plate
face is the highest item.

The head comes down at each stack from 360 to its work face: 344.328 at A and B, 350.0 at C, 355.0 at D and
308.037 at T1 and T2. `HeadSwept` covers each such descent with the latch slide, the A to B transit, and the
crossing plane over the reach band (head axis x -60 to 345) from 360 up. West of x 0 the head is the head lead's.

## State rules

Some keep-ins are clear of the head only in some states. The towers' controller keeps these rules:

1. While the head is at library column K's work pose, pad K is at or below S0 - bare pitch, 338.866. A pick
   from K leaves at least one mask in K. A place onto K first sets K's top to that height, because pad A plus
   pad B is constant. So the rule holds for every library move. Above it, the pad and its riser rise into
   `LibraryPadRise`, which the head's outer steps at K may share. The generator checks the belt model against
   this rule.
2. While the head is over a payload zone, the payload's top is at or below the zone's top: S0 (344.0) for A and
   B, 350.0 for C, 339.5 for D, 308.037 for T1 and T2.

## Keep-ins

Each keep-in is a union of boxes, cylinders and bars, less the keep-ins it names as cuts. The module lists every
primitive with its reason. The boxes were drawn around `build_belt_elevator.py`'s parts over 13 states of each
tower, with about 1 mm or more of margin where the neighbors allow it.

| Keep-in | What it holds | Bounds | Cut by |
|---|---|---|---|
| `LibraryTower` | columns A and B, r 80 from z 98 to the 337 ceiling, cut at x 136.5; spider posts; loop A, bracket A, carriage A and the bias plate in front of A; loop B, bracket B and carriage B behind B; the common shaft at x 114 and its pillow blocks; the worm stage | x 0 to 196, y 0.5 to 419, z 0 to 337 | `CableRoutes` |
| `LibraryPadRise` | the pads and risers of A and B above the ceiling, to S0 | r 80 about A and B, x up to 136.5, z 337 to 344 | none; state rule 1 |
| `CartridgeTower` | columns C and D, r 58.5 from the table to 345.74 (C) and 340 (D); loops, brackets and carriages of C and D; the risers and D's arm; the common shaft at x 196; the worm stage and the I motor cable along it | x 113.5 to 256, y 0.5 to 374, z 0 to 345.74 | `CableRoutes`, `LibraryTower` |
| `PrepTowers` | the two tower stands: foot, post, seat | 122 x 122 about each tower axis, z 282.575 to 302.575 | none |
| `CameraKeepIn` | PLACEHOLDER for the #240 camera | x 436 to 516, y 168.69 to 218.69, z 287.575 to 450 | none |
| `CableRoutes` | see below | x 0 to 257.525, y 1 to 457.8, z 0 to 215 | none |

The column boundary at x 136.5 lies between library stack zone A (x 134.0) and D's tube (x 138.0). The library
tower's columns start at z 98, over both worm stages (they end at z 95). The cartridge worm motor sits inside
column B's circle below that height.

The C and D tubes' supports are not designed yet. They stand inside `CartridgeTower`'s columns. The cut by
`CableRoutes` keeps the table under the tubes free for x 238 and up, to a height of 30.

Payload zones: A and B are the mask footprint from 179.726 to 344.0. C is the plate circle from 159.52 to 350.0,
and D from 149.02 to 339.5. T1 and T2 are the mask footprint from 302.575 to 308.037.

## Cable routes and entries (UNCONFIRMED)

The control box's grommets are 50 mm holes halfway up their panel's window (`tools/draw_wiring.py`
CableEntries, GrommetAt()). Box u runs from front to back, so strip y = 0.894 + u.

| Entry | Wall | Strip y | z | Carries today |
|---|---|---|---|---|
| UL | upper left | 182.9 | 184.3 | field cables: endstops, servos, lid switch, valve, UV |
| ULM | upper left | 390.9 | 184.3 | the motor cables' back run (7 of 8) |
| LL | lower left | 390.9 | 54.6 | ODrive 24 V, Pi 5 V, screen 12 V, E-stop loop |
| UR | upper right | 292.9 | 184.3 | U's motor cable and the status tower (ADR-0022) |

Routes in the strip, proposed here:

| Route | Box | For |
|---|---|---|
| Right channel | x 238 to 257.525, y 1 to 457.8, z 0 to 30 | every storage cable, along the table under the C and D tubes to the box wall |
| Back channel | x 0 to 257.525, y 419 to 457.8, z 0 to 30 | the library's beam cables; the box's field and power cables on their way to the gantry |
| UL riser | x 240 to 257.525, y 152.5 to 170, z 0 to 215 | up the wall to UL, in the gap between the C and D tubes |
| ULM and LL riser | x 238 to 257.525, y 365.9 to 415.9, z 0 to 215 | up the wall to ULM and LL |
| U motor run | x 196 to 240, y 146 to 162, z 50 to 97 | from the library worm motor's end over the cartridge shaft to the channel |

The interface proposes that the U and I motor cables enter through ULM and the beam cables through UL. ADR-0022
sends U's motor cable through UR, on the wall that faces away from the strip. The control box lead decides. The
UL riser reaches only the front 12 mm of UL's hole, because C's tube stands behind it.

## Axes and pins

The belt drive gives 2.4 mm per motor turn: a 17HS08 into a 50:1 worm, with a GT2 60T pulley on the common shaft.
At 1/8 step (1600 steps per turn, ASSUMED as for the other axes) that is 666.667 steps per mm.

| Axis | Drives | Pins | Steps per item |
|---|---|---|---|
| U (new) | A up and B down by the same amount; +U raises A (INTERFACE) | STEP 37, DIR 41, ENABLE 49 (ADR-0022, firmware pending); home switch 57 (control box lead's draft, UNCONFIRMED) | 3422.4 per bare mask |
| I (G-code letter A) | C up and D down by the same amount; A- raises C, as the filter feeder's jog does today (UNCONFIRMED for the belt drive) | STEP 2, DIR 9, ENABLE 12 (`pins_RAMPS_14_RMR.h`); home switch 15, today's I_MAX | 3174.7 per cartridge (1523.84 today at 320 per mm) |

Beam sensors, all UNCONFIRMED. The control box lead assigns the pins.

| Beam | Pin (issue 275, from the 2026-11-20 study) | Conflict |
|---|---|---|
| Library A | 57 | the control box lead's draft reserves 57 (A3) for the U MIN endstop |
| Library B | 58 | the draft reserves 58 (A4) for a C column top or elevator sensor |
| C B1 | 15 | 15 is today's I_MAX endstop |
| C B2 | 47 | the draft proposes 47 for the syringe's C (K) MAX endstop |
| D, optional | 59 | none known: 59 (A5) is in the draft's free pool |

## Mismatch report

Section 8 of `StowageInterface_Checks.txt` lists every number where today's `tools/build_mask_stowage.py` or
`tools/build_belt_elevator.py` differs from the interface. In every row the interface keeps its value, for the
reason given there. Section 7 lists every part of today's belt model that leaves its owner's keep-in or meets the
head. The differences:

| Generator | Quantity | Today | Interface | Why |
|---|---|---|---|---|
| mask stowage | library | fixed piles L1, L2; picks at 185.5 to 344.6 | coupled columns A, B; every pick and place at 344.328 | S3 (ADR-0023) |
| mask stowage | library bottom | stand top 180.0 | pads 179.726 to 344.0 | S3 |
| mask stowage | C elevator | I-axis lead screw, rods and screw at y + 95, screw top 365 | K1 belt drive, nothing in the strip over 350 | #272 |
| mask stowage | D | fixed bin, rim 180, eject drop 175 | coupled column, landing 339.5, drop 15.5 | #272 lane cart-d |
| mask stowage | D bore and wall | 3.5 radial clearance, 2.5 wall | 1.5 and 2.0, as C's tube | issue 275; #272 |
| mask stowage | transit | 377.0 for every straight move | 354.0 (A to B) and 360.0 (the rest) | its 365 screw top is gone |
| mask stowage | head envelope | r 77.5 / 81 / 50 | #274 steps: 74.2 / 83.7 / 86.9 / 60 | #274, pending its merge |
| belt model | cage top rings A and B (references) | r 72, out to x -4.5 | the strip ends at x 0 | the rings need a flat or a smaller radius on their -x side |
| belt model | cage top ring A against D's tube | overlap 1.5 mm in plan at z 332.5 to 337 (axes 128.5 apart; r 72 and r 58) | library stops at x 136.5, D's tube starts at 138.0 | ring A needs a flat on its +x side too |
| belt model | head envelope | `build_mask_stowage.py` HeadEnvelope | #274 steps | with the #274 steps every belt-model part clears the head (checks section 7) |

The two generators agree with the interface on 32 other values, listed in the checks file: the six axes, S0, the
library ceiling, the A to B transit, the C pick, D's eject and landing, the pad ranges, the tube bore, the counts,
the tower seat and pick, the head reach and the head margin.

## Not covered

- The beams' positions and the home switches' places on the belt towers: not designed.
- The C and D tube supports and the library cages' supports: inside their tower's keep-in, not drawn.
- The top panel's driver vents (ADR-0022): the tower feet and the camera must not cover them. Their positions are
  not checked here.
- The head's route west of the strip, toward the spin coater: the head lead's.
