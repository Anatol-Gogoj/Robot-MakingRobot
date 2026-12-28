# X1P step 3: files, parts and assembly

This guide is for the first motor version of the [X1P storage tower](X1P_TOWER.md): an elevator, a fork and one rack for 16 complete sets. A set is a mask with its cartridge in it. How it moves is in [`X1P_STEP3_MOTION.md`](X1P_STEP3_MOTION.md).

**This is a design on paper. Nothing of it is built, and the order of work below is not tried.** Many files still wait for a test or for a bought part. They have `_NOT_FOR_PRINT` or `_NOT_FOR_CUT` in their names. Do not print or cut those.

All sizes are in mm. "Front" is the operator's side, where the rack is. Left and right are as seen from the front.

![The motor tower with a set on the fork and a set in every slot](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_overall.png)

Blue is masks, green cartridges, red the fork, yellow the other prints, cyan acrylic, grey bought parts and bars. The masks carry a stand-in stencil.

## 1. What is in it, and what is not

- Two motors: one turns the elevator's screw, one drives the fork.
- One rack, rack B in front, 16 slots.
- **Not in it:** rack A, cartridge lifts, cartridge stacks and a lock switch for the rack. Rack A keeps its place in the model.
- **The rack's lock switch has no place yet.** The two holes for the draw latch's keeper cross the pocket that was planned for it. For now two M4 screws hold the rack, so it cannot be lifted out by hand.
- **Two places, the same parts.** The tower first stands beside today's lid, with its left side at X 428. Its final place is 175 farther to the left, at X 253. Only the base moves, together with the top tie and the four straps on the gantry. The two places are the numbers in `Places` in `tools/x1p/x1p_step3_model.py`.

## 2. Print

The files are in [`CAD/19_x1p_tower/parts/`](../../CAD/19_x1p_tower/parts/), `19-21` to `19-51`. Each one lies in its print pose, and none needs supports. The settings are those of [step 2](X1P_STEP2_ASSEMBLY.md#1-print): PLA with 4 walls and 25 % fill, PET-CF with a dried spool and a 0.4 hardened steel nozzle.

| Group | Waits for | Files |
|---|---|---|
| A | nothing | 19-21 drive tray, 19-22 and 19-23 elevator pulleys, 19-24 post foot (PET-CF), 19-25 post cap, 19-26 far rod foot, 19-27 home switch bracket, 19-28 rack's top tie |
| B | the insert test of step 2, or a height on the gantry | 19-29 drive top, 19-30 bushing housing, 19-31 rack's foot, 19-32 rack's seat, 19-33 far rod top tie, 19-34 and 19-35 straps (PET-CF, 2 each) |
| C | the hand tests of step 2 | 19-36 deck, 19-37 and 19-38 fork rails (PET-CF), 19-39 link bars (PET-CF, 2), 19-40 pinions (2), 19-41 and 19-42 switch brackets, 19-45 the two combs (laser) |
| D | a bought part in hand | 19-46 nut yoke (PET-CF), 19-47 fork motor shim, 19-48 and 19-49 mask sensor holders, 19-50 cable clamp, 19-51 socket holder |

- The link bars stand on their long edge. Use a brim.
- The drive top has two holes that a thin layer closes. Open them with a 4.4 drill.
- The two elevator pulleys are different: one has a round bore and a set screw for the motor, the other a flat for the screw.

![One of each printed part](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_printed_parts.png)

## 3. Laser

`19-45_X1P_s3_combs_scale_bar_acrylic_0.125in_v01_1pcs_laser` holds the rack's two combs and a scale bar on one 12 x 24 in sheet of 1/8 in cast acrylic. Kerf and scale are in the file, as in [step 2](X1P_STEP2_ASSEMBLY.md#2-laser). Cut both combs in one job. Then tap M4 into the small hole near the top of each comb: the screw that holds the comb on its aluminum bar goes into it.

## 4. Parts to cut and to buy

The full list, counted in the model, is in [`19-20_X1P_step3_v01_files_checks.txt`](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_files_checks.txt): bars, flats, rod, bought parts, every screw, and where each slide-in nut sits. Measure these when they arrive, because prints depend on them:

| Part | Measure | Drawn |
|---|---|---|
| NEMA 17 motor, 20 long | length of the shaft from the motor's face | 24.0 |
| Tr8x2 nut | flange, body, length, hole circle | flange 22.0 x 3.5, body 10.2, length 15.0, circle 16.0 |
| Beam pair of the mask sensor | housing, and where the LED sits in it | 20 x 10 x 9, LED 5.0 from one end |
| Moving cables | outside diameter | 8.0 at most |

Use slide-in nuts only. Roll-in and ball-spring nuts sat loose in the rail used here.

## 5. Put it together

Load the slide-in nuts of each bar before you close its ends. A nut cannot pass another nut or a corner bracket's nut.

### Step 1: the base

1. Lay out the seven base bars on a flat bench. Load the nuts, then join the bars with the corner brackets. Check the diagonals before you tighten.
2. Tap M5 into the upper end of the elevator post and slide its nuts in: twelve M3 on the left side for the rail, two M4 at the front for its foot.
3. Screw the rail to the post with twelve M3 x 8, snug at first. Run the block along it, then tighten from the middle to the ends. Keep the block on the rail.
4. Set the post on the base's stub with its bracket and the printed foot (19-24). It must stand square both ways.
5. Screw the cap (19-25) on the post last. It is the elevator's upper stop.

### Step 2: the elevator's drive, on the bench

![The drive from below](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_drive_from_below.png)

1. Press four inserts into the drive top (19-29) from below. Put the flanged bearing into it.
2. Screw the motor onto the drive top from below with four M3 x 10 and washers, loose enough to slide.
3. Push the motor's pulley (19-22) onto the shaft, wide flange down, and tighten its M3 set screw on the shaft's flat.
4. Lay the belt around both pulleys. Slide the motor until the belt is taut, then tighten its screws.
5. Put the washer into the drive tray (19-21), then screw the tray on from below with four M4 x 12.
6. Set the drive on the two cross bars and fix it with two M4 x 10 and washers.
7. Fix the home switch to its bracket (19-27) and the bracket to the drive top.

### Step 3: screw, yoke and deck

1. Screw the Tr8x2 nut under the tongue of the yoke (19-46) with three M3 x 10.
2. Screw the yoke to the lower holes of the rail's block with two M3 x 8.
3. File a flat on the lower end of the Tr8x2 screw, for the flat in its pulley (19-23). Thread the screw down through the nut, the bearing and into the pulley until it stands on the washer.
4. On the bench, fit the deck (19-36) first: inserts, two aluminum flats, spring wires, the emitter's holder, the fork's motor with its shim. The flats go in before the switches.
5. Screw the deck to the upper holes of the block with two M3 x 12, then the yoke to the deck with two M3 x 20.
6. Screw the bushing's housing (19-30) under the deck's left side with two M4 x 8.
7. Fix the far rod's foot (19-26) to the left base bar. Lower the rod through the bushing into the foot.
8. Drive the deck to the top by turning the screw by hand. Only now fix the top tie (19-33) to the gantry's front middle bar, so that the rod finds its own line.

### Step 4: the fork

![The deck and the fork without a set](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_deck_without_the_set.png)

1. Press two 624ZZ into each pinion (19-40). Screw both on with M4 x 16 button heads. A socket head is too tall: the fork passes over it.
2. Lay the belt around the motor's pulley and both pinions. Slide the motor until it is taut, then tighten its four screws from above.
3. Join the two rails with the link bars, M2 x 4 countersunk into M2 nuts.
4. Slide the fork onto the deck, the groove on the rib, under the wires.
5. Fit the two fork switches last. Set each one so that it clicks with a 0.8 leaf under the rail's pad and stays open with 1.3.

### Step 5: the rack

![Rack B](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_rack_B.png)

1. Screw the seat (19-32) onto its base bar with two M4 x 12 and washers. Press its two inserts in first.
2. Fit the two stubs, 20 long pieces of 2020 with a dowel pin on top, on the front bar with their corner brackets.
3. Stand each comb in the foot (19-31) beside its aluminum bar. Lower screw: M4 x 10 with a washer. Upper screw: M4 x 6 button head into the thread in the comb.
4. Push the top tie (19-28) over the upper ends of both combs.
5. Set the rack on the two pins and hold it with two M4 x 16.

### Step 6: cables and gantry

1. Screw the cable post to the right base bar with its two brackets. Fix the clamp (19-50) and the socket holder (19-51) on its front face.
2. Hang the two moving cables from the deck's arm in a loop to the clamp. The loop must not get tighter than a radius of 38. One cable feeds the fork's motor, the other has six cores for the two fork switches and the mask sensor.
3. Tie the base to the gantry's lower members with the four straps. Nothing is screwed into the bench.

## 6. Checks before any motor power

| Check | Pass |
|---|---|
| Turn the elevator by hand from stop to stop | no tight spot, the stops touch at h 74.6 and 330.3 |
| Push the fork by hand through its whole stroke at every slot height | no rubbing on a comb, no hard spot |
| Straightedge over the comb teeth, left against right | within 0.10 |
| Put a set into slots 1, 8 and 16 by hand | it sits flat and does not touch the set below |
| Mask sensor: output LOW with the beam cut, and also with the emitter off | both |
| Hold a printed mask between emitter and receiver | the output goes LOW: the print stops infrared light |

The mask sensor's last check decides whether the print is dark enough for infrared. If it is not, no motor may carry a set.

## 7. What the drawing does not show

- **The height chain is tight.** By calculation, with every error at its worst and in the bad direction, a set on the fork keeps 0.78 to the set below, or 0.62 if the humidity changes by 20 %. The rule for bare masks was 1.0.
- The fork's reach under load, the printed fits and the belt's grip can only be tested on real parts.
- The head's feet may go down over the tower only on a set. Without one they meet the fork.
