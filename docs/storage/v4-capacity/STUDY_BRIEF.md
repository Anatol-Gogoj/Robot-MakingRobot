# Storage towers v4: capacity study (2026-11-28)

**TL;DR:** Above the tabletop, the belt towers are bound by the carriage window, not by the floor. The stroke plus the carriage's height must fit between the loop's two turnarounds. Recommended v4 (D1): keep both worm stages where they are, under the pads. Fit 30T drive pulleys on the existing shafts, a 20T top idler on the library, and re-proportioned carriages. That takes the library from **32 to 44 masks** and the cartridges from **40 to 42** (46 if MGN7C blocks pass S2 once their catalog values are read). The brief's ceiling of about 59 masks and 64 cartridges is real only for the floor. Only D3 reaches it (63 and 67): turnarounds and drives through cut-outs in the tabletop. The table is unmeasured, so D3 is an owner decision, not a recommendation.

Files in this folder: `v4_calc.py` (writes `v4_calc.txt` and `v4_calc.json`), `v4_sketch.py` (writes `v4_sketch.png`), and the D1 study model with its sketch and renders (section 7). Every number below is in `v4_calc.txt` unless another source is named.

Source tags:

| Tag | Meaning |
|---|---|
| SI | `tools/stowage_interface.py` v20261128-A (#279, `claude/275-storage-interface-14690c` at bc4f62d) |
| BE | `tools/build_belt_elevator.py` v20261128-D, the v3 working copy of #282 (read 2026-11-28 20:08, before PR #288 merged it on 2026-11-29; not re-read since), and its `_Checks.txt` |
| BS | the 2026-11-27 belt elevator study, `BeltElevator_calc.py` (local) |
| LE, RT | the 2026-11-20 study: `lanes/L-E/L-E_sim.py` and `review/STUDY_BRIEF.md` (RT-ops corrections) |
| ASSUMED | an estimate or a layout choice nobody has measured or read |
| UNCONFIRMED | a value from memory, to be read before use |

## 1. How low can each pad go, and what sets it (Q1)

**The brief's ceiling, checked.**

- Library: (344 - 40) / 5.1336 = 59.2, so **59 masks**. Confirmed.
- Cartridges: D lands 10.5 mm under C's pick (SI `DLandTop` 339.5 against `CPick` 350), so D binds: (339.5 - 40) / 4.762 = 62.9, so **62**, not 64.
- Neither ceiling can be built above the table. Each carriage clamps a run, so it travels the full stroke. The stroke plus the carriage's own height must fit between the bottom and top turnarounds.

**What binds in v3** (BE checks, "Clamp window"):

| Column | Binding item | Numbers | Max N | Holds |
|---|---|---|---|---|
| Library A, B | tab window and rail ends | tab centre 75.5..261.5: the 60T drive flanges (top 61.5, z 40 axle) and the 608 idler cheeks (275.5). Blocks 69.5 above and 30.9 below the tab on rails 45..320.5. Travel 175.1 | 33 | 32 |
| C, D | carriage window | 62.6 tall carriage (2 x MGN7H) in 70.85..324.5: the base bar over the 60T drive and the 20T top idlers at 336.5. Travel 191.05 | 40 | 40 |

None of these sets the floor in v3:

- the worm stages (z 0..95; SI `LowFloorTop` 97);
- the floor cable bands (z 0..30);
- the cage spiders (z 125..130), which sit under the lowest pad by choice;
- the tube bottoms (z 140);
- the table fixing (screws not modelled, BE).

The webs do not set it either. BE sizes each web from its column's lowest pad, so the web's inner part ends 1.5 mm over the cartridge worm housing (BE `CartGeom`: inner depth = lowest pad - 96.5). The webs follow the pads down.

**What binds in v4 (D1).** Both towers stay window-bound, and the stacks now stop right over the worm stages:

- Library (44 masks):
  - tab window 54.5..309: the 30T flange top + 2, and 2 under a 20T idler at axle 320;
  - blocks on rails 12.35..332.09: base plate 6.35, a 6 mm stop (ASSUMED), and a 4.76 mm head plate under the 337 ceiling;
  - two MGN12H at 46.4 pitch (91.8 long), so the block window binds with 2.06 mm spare. Pad low 118.12.
- The library floor bound would allow 46: pad underside (pad top less 9.53) 2 mm over the worm stages.
- If the U-motor band (y 162..170) and the library beam band (y 212..222) stay where they are, carriage A or B stops at z 31 over them, and the library drops to **40**.
- Cartridges (42):
  - carriage window 61.85..324.5, with the base bar now over a 30T drive and a 20T idler at z 40, 9 mm lower than v3's;
  - the 62.6 carriage is unchanged; spare 4.81.
  - C's and D's webs are re-derived the same way: inner depth 53.5 and 43.0 from the pad top (v3: 63.0 and 52.5).

## 2. Where the drives can go (Q2)

| Layout | Library | Cartridges | What it takes |
|---|---|---|---|
| D0, v3 as is | 32 | 40 | nothing |
| **D1, drives stay under the pads, small pulleys** | **44** | **42** (46 with 2 x MGN7C) | 30T drives on today's shafts. A 20T library top idler, a thinner and higher head plate, and longer spine and rails. Library blocks at 46.4 pitch; the cartridge base bar 9 mm lower; shallower webs. Two floor bands move |
| D2, drives at the back, floor omega | 44 (47 with 2 x MGN12C) | 45 | worm stages behind B and C. Tiny turnarounds at the floor, with two belt strands per tower along the floor under B and C to the drive. The strands stack, so the upper turnaround sits at axle 29.5 |
| D3, through the tabletop | 63 | 67 | slots under both spines. Turnaround axles about 53 (library) and 74 (cartridge) below the tabletop; inverted worm stages to about 108 and 129 below it. Pad-level arms and webs; floor bands rerouted |
| D4, drive on top | infeasible | infeasible | no plan room for a worm stage at z 240..337 beside either spine: the A-B gap between keep-ins is 20 mm, the C-D wedge 17 to 21 mm. Nothing may rise above StorageCeiling 350 (SI) |

Scores, 1 to 5, weighted: capacity 3, cost 1, stiffness 2, access 2, cable routes 1, unknowns 2.

| Layout | Capacity | Cost | Stiffness | Access | Routes | Unknowns | Total of 55 |
|---|---|---|---|---|---|---|---|
| D0 | 1 | 5 | 4 | 4 | 3 | 4 | 35 |
| **D1** | 3 | 4 | 4 | 4 | 3 | 4 | **40** |
| D2 | 3 | 2 | 2 | 3 | 3 | 2 | 28 |
| D3 | 5 | 1 | 3 | 2 | 2 | 1 | 30 |

- D2 is not worth it:
  - It gains 0 to 3 masks and 3 cartridges over D1.
  - It doubles the belt length.
  - It puts open belt strands and floor idlers inside the stack footprints, where a dropped mask or cartridge lands.
  - It cuts both floor bands.
  - Its one real gain is motor cables of about 100 mm to ULM.
- D3 does not overtake D1 even at capacity weight 7 (50 against 52). If the table is measured and a cut-out approved (unknowns from 1 to 4), D3 ties at weight 5 and wins at 7.
- Service access:
  - D1 and D0: the worm stages sit under full columns, as today. They come out after both columns are run to their high end and the stacks are lifted out.
  - D3: they are serviced from under the table.
- Refill is from above with the gantry parked in every layout (SI: the strip's front is closed).

## 3. Loads with bigger stacks (Q3)

The 17HS08 and the McMaster 4037N133 nylon wheel stay. Nothing is replaced.

| Check | v3 (60T) | v4 D1 library (30T) | v4 D1 cartridge (30T) | Source |
|---|---|---|---|---|
| Heavier side, N | 19.6 / 15.6 | 22.8 | 16.1 | BE moving weights plus N x 0.14 or 0.31 |
| S2: 110 N + heavier side, torque on the wheel | 2.48 N.m, 1.26x over KHK's 1.96 life rating | 1.27 N.m (1.55x under) | 1.20 N.m (1.63x under) | BE; KHK PG1-50R1 |
| Motor-limited stall, pad force | 94 N at 1.0 A | 94 N at 0.5 A | 94 N at 0.5 A | 17HS08 16 N.cm (BS), mu 0.2 efficiency 0.224 (BE) |
| Running margin, one-way load at mu 0.4 | - | 2.3 (18.3 N) | 3.2 (13.3 N) | 13 N.cm listing scaled to 0.5 A, ASSUMED proportional |
| Belt preload, 1.25 x heavier side | 24.5 / 19.5 against 30 / 25 | 28.4 against 30 | 20.2 against 25 | BE rule |
| Pad S1 chain | 0.0282 / 0.0173 mm | 0.0334 mm | 0.0182 mm | scaled from BE's chains by pad load |
| Belt stretch, full stack | - | 0.010 mm (613 N/mm, the full column sits next to the drive) | similar | BS: EA 15.5 kN |

- With 30T pulleys the S2 torque halves and stays under the wheel's life rating itself. That retires v3's open owner decision (BE checks: "OWNER DECISION, WARNING").
- The cost is half the travel per motor turn: 1.2 mm, 1333.3 steps per mm at 1/8 step. U at 10 mm/s is 500 rpm.
- Both drivers must be set to 0.5 A, so a stall stays at 94 N, under S2's 110 N and the 140 N hand limit (ISO/TS 15066 Table A.2, BS). 0.5 A is the TB6600's lowest DIP step (ASSUMED; read it off the driver's label).
- A 20T drive would add one mask of tab window but no mask, because the blocks bind. At 0.5 A it would also push about 141 N, so 30T it is.
- Library bias: with B full (44 masks, 6.16 N), carriage A needs 1.45 N (148 g) more steel to keep BE's 6 N one-way load on the worm.
- Library S3: the blocks move from 55 to 46.4 mm apart. BE's pitch-couple share grows by 1.40x, adding at most 0.031 to the 0.0765 vertical chain: about 0.11, under 0.5. The tightest S3 member (horizontal x, spine torsion, 0.46) is unchanged: the empty carriage still peaks at pad 344.
- Belt working tension: SDP/SI gives about 21.5 N for 6 mm GT2 and Gates 169 N (BS cannot reconcile them). v3 already runs its 30 N preload above the SDP/SI figure, and v4 does not change that.

## 4. Process (Q4)

Seconds per layer. The simulation uses 200 random 32-layer devices; Configuration.h feed and acceleration limits; LE's dwells; RT's 0.4 s per leg and 0.6 s pick check; and U at 10 mm/s and 50 mm/s² in series. The window is 475 s (SI: the 480 s cure less 5 s).

| Library | Mean pile moves | Worst | Mean s | p95 s | Max s | Layers over 475 s |
|---|---|---|---|---|---|---|
| 32 (v3) | 10.5 | 31 | 136 | 280 | 354 | 0 of 6200 |
| 44 (D1) | 14.3 | 43 | 176 | 376 | 480 | 1 to 3 of 6200 |
| 63 (D3) | 20.7 | 61 | 245 | 533 | 671 | about 600 of 6200 |

- A pile move is one U step of one pitch (0.71 s) whatever the depth. A deeper library costs only the masks above the one wanted.
- At 44, the rare worst layer runs about 5 s over the window. That delays the next step; nothing fails.
- At 63, one layer in ten runs over the window. D3's library is also the slowest.
- Drawing a device's masks from only 32 of the 44 barely helps, since the idle masks start shuffled among the working ones. Sinking them to the column bottoms once, at loading, is the cheap fix. Not simulated.
- D drop: coupled, so the landing stays at 339.5 and the drop at 15.5 mm for every count (SI). D's pad carries up to 13.0 N (v3 12.4 N). The 10.74 mm unguided fall above D's rim is unchanged.
- Mask magnets (#247): the 0.57 N pull acts between neighbours and does not add up with height. The bottom mask carries 6.0 N of stack on its three ears (v3 4.3 N). The double-pick knife edge and the keeper under the bottom mask are #247's; v4 changes neither.
- Loading from above (ASSUMED 8 s per mask plus one U pitch; 15 s per cartridge swap):
  - Library: 6.4 min (v3 4.6).
  - Full cartridge exchange: 11.0 min (v3 10.5).
  - The coupling still brings a spent cartridge up on D for each fresh one lowered into C, so the exchange is one swap per pitch.
- #247 sensitivity at D1's windows:

| Bare mask pitch | 5.134 | 4.8 | 4.6 | 4.4 |
|---|---|---|---|---|
| Masks | 44 | 47 | 49 | 51 |

| Cartridge pitch | 4.762 | 4.512 | 4.262 | 3.762 |
|---|---|---|---|---|
| Cartridges | 42 | 45 | 47 | 53 |

Above the table, a thinner cartridge is the larger lever for C and D.

## 5. Recommended v4 (D1)

Capacity: library A+B **44 masks** (stroke 225.88, pads 118.12..344.0), cartridges C+D **42** (pads C 150.0..345.24, D 139.5..334.74).

**Parts delta against v3**

- Library tower:
  - drive pulley GT2 60T to 30T with an 8 mm bore (part not chosen, ASSUMED available);
  - the 608 idler with 43 mm printed flanges becomes a 20T toothed idler (Ooznest, the one BE's cartridge tower uses) on an M5 axle in new cheeks, at axle 320;
  - head plate 6.35 to 4.76 mm 6061, at 332.09..336.85 (BE S1 head plate 0.0061 mm rises to about 0.0145 mm; S2 stress 26.4 to about 47 MPa, under 138);
  - spine tube about 10 mm longer;
  - two MGN12 rails 275.5 to about 320 mm (12.35..332.09);
  - the same four MGN12H blocks, at 46.4 pitch instead of 55;
  - carriage plates redrawn with the tab beside the blocks;
  - +148 g of bias steel on A;
  - six cage rods about 23 mm longer, and the spiders moved from z 125..130 to below 107.6;
  - the belt loop runs about 590 mm between the turnarounds, plus the clamp ends (BE's v3 loop: 639 mm including them).
- Cartridge tower:
  - the 60T drive becomes a 30T drive plus one 20T idler on a second x axle at z 40 (two bearings in a 6061 carrier). Each pulley takes a 90 deg wrap (7.5 teeth on the 30T);
  - base bar 62.5 to 53.5;
  - spine and MGN7 rails extended down about 9 mm;
  - D's tube down to at most z 133.5 (v3 140); C's stays at 140;
  - webs re-derived from the new lowest pads (BE `CartGeom`): inner depth 53.5 (C) and 43.0 (D) from the pad top, 1.5 over the cartridge housing.
- Optional +4 cartridges: 2 x MGN7C per carriage (46 mm long). It needs the MGN7C's C0 and moments read from HIWIN G99TE24-2410 p. 88 (UNCONFIRMED: about 1.24 kN and 2.8 N.m pitch), and webs 34.4 and 23.9 deep, which need their S1 to S3 checks rerun (v3's web neck is 39.6 deep).
- Electrical: none. Same motors, pins and beams; the U and I drivers' DIP current goes to 0.5 A.

**Interface changes, proposed to the storage lead** (SI names; nothing edited):

| Value | v3 | v4 |
|---|---|---|
| `Counts` LibMax / CartMax | 32 / 40 | 44 / 42 |
| `Travel` LibPadMin / LibK / U | 179.726 / 523.726 / 164.274 | 118.123 / 462.123 / 225.877 |
| `Travel` CPadMin / CartK / DPadMin / I | 159.52 / 494.258 / 149.02 / 185.718 | 149.996 / 484.734 / 139.496 / 195.242 |
| `DriveMmPerMotorRev` / `StepsPerMm` | 2.4 / 666.667 | 1.2 / 1333.333 |
| steps per bare mask / per cartridge | 3422.4 / 3174.7 | 6844.8 / 6349.3 |
| U and I driver current | 1.0 A | 0.5 A (control box lead) |
| Payload zones A, B / C / D bottom | 179.726 / 159.52 / 149.02 | 118.123 / 149.996 / 139.496 |

- Routes (storage lead and control box lead): the library carriages now sweep x 52..154, y 160..222 down to z 12. Three routes must leave that box below z 97:
  - the U-motor floor band (y 162..170): proposed y 100..108, from the U motor's south face west under A to the left-edge duct. It clears A's arms (lowest 78.6) and D's web (lowest 97.5);
  - the library beam band (y 212..222) and beam A's drop (x 80..96): proposed down the hollow library spine, which is builder #282's own proposal for v3.
  - Kept as they are, these routes cap the library at 40.
- Unchanged: column axes, faces, transit 360, StorageCeiling 350, `LowFloorTop` 97, pins, beams, the slide band, and the keep-in boxes' plan outlines.

## 6. Open questions

1. **Owner: may the tabletop be cut?** D3 (63 masks, 67 cartridges) needs it. It also needs the table's material and thickness and about 130 mm free under it beneath both spines. None of that is in the repo; BE lists the table fixing as not designed.
2. **Storage lead and control box lead:** the two floor-band moves above (4 masks depend on them).
3. **Builder:** read the MGN7C (and MGN12C) rows of HIWIN G99TE24-2410 p. 88 before choosing them.
4. **Builder:** confirm a GT2 30T pulley with an 8 mm bore and a flange of 25 mm or less (the windows assume flange r 12.5, ASSUMED).
5. **Bench:** the TB6600's lowest current step and the 17HS08's torque at 0.5 A (assumed proportional to current).
6. **v3 dependencies:** D1 is drawn on v3's revision of the interface, read from #282's working copy before PR #288 merged it (2026-11-29). If the merged generator's spine, base bar, carriage or web dimensions differ, update the inputs in `v4_calc.py` and `D1_geom.py` and rerun them.
7. **Not checked here** (the builder's 3D model must do these):
   - every part against the head's swept volume and the keep-ins at the new low states;
   - the library pad arms passing 0.15 mm beside the U worm housing in x (BE `ArmX` against the housing at x 77);
   - the top idler's cheeks against the cage ring segments (r 66).

## 7. D1 study model, sketch and renders

A FreeCAD study model of D1, built from v3's positions (SI and BE) and this study's D1 changes. It is not the generator: joints, fasteners, belt clamps and the bias steel are not modelled, and the head is not checked.

- `D1_geom.py`: the geometry, pure Python, shared by the model and the sketch. Each dimension names its source or says ASSUMED.
- `D1_model.py` (`freecadcmd D1_model.py`): builds `D1_Model.FCStd` and `D1_Assembly.step`, and writes `D1_Checks.txt`.
- `D1_render.FCMacro` (`freecad.exe D1_render.FCMacro`): builds the model in the GUI with colors and writes `renders_D1/`. The views match v2's `renders_v2`, plus the library tower from the rear.
- `D1_sketch.py` writes `D1_sketch.png`: plan, front view, side view, and the change list.

Snapshot state: A full (44 masks, pad 118.12), B empty; C full (42, pad 150.0), D empty.

Checks (`D1_Checks.txt`):

- No overlap over 0.01 mm³ between any moving part and anything else at 5 states per tower. Designed contacts are excepted: blocks on rails, the belt in its clamps, the pads under their stacks.
- Highest hardware: the cartridge top idler at z 345.5 (StorageCeiling 350). Largest x: 253.5 (the rigid limit in the slide band).
- Tightest gaps:

| Pair | Gap, mm | Note |
|---|---|---|
| Pad arm A to the U worm housing | 0.15 | in x, as in v3 (BE `ArmX` against the housing at x 77) |
| C and D webs to the I worm housing | 1.50 | by construction (BE `CartGeom`) |
| Library blocks to the rail stops and to the head plate | 1.03 | ends of travel |
| Cartridge plates to the base bar | 4.45 | ends of travel |
| Library tab B to the outboard bearing | 2.82 | B at its lowest |

Model choices that the builder must confirm:

- The I worm stage's wheel axis moves from y 153.69 to y 144.15, so the 30T drive sits on D's run and the 20T idler on C's.
- The library drive shaft ends in an outboard 608 block (x 104..124, y 199..207) under the tabs. That needs the base plate extended to x 130.
- The cage spiders sit at z 97..102 with a 25 deg gap at each pad arm and an inner radius of 45.
- The library carriage plates stay at x <= 100 below the tab, clear of the drive shaft.

