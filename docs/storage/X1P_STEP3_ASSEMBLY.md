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
- **Two places, the same parts.** The tower first stands beside today's lid, with the rack's left side at X 428. Its final place is 175 farther to the left, at X 253. Only the base moves, together with the top tie and the four straps on the gantry. The two places are the numbers in `Places` in `tools/x1p/x1p_step3_model.py`.

## 2. Print

The files are in [`CAD/19_x1p_tower/parts/`](../../CAD/19_x1p_tower/parts/), `19-21` to `19-51`. Each one lies in its print pose, and none needs supports. The settings are those of [step 2](X1P_STEP2_ASSEMBLY.md#1-print): PLA with 4 walls and 25 % fill, PET-CF with a dried spool and a 0.4 hardened steel nozzle.

| Group | Waits for | Files |
|---|---|---|
| A | nothing | 19-21 drive tray, 19-22 and 19-23 elevator pulleys, 19-24 post foot (PET-CF), 19-25 post cap (PET-CF), 19-26 far rod foot, 19-27 home switch bracket, 19-28 rack's top tie |
| B | the insert test of step 2, or a height on the gantry | 19-29 drive top, 19-30 bushing housing, 19-31 rack's foot, 19-32 rack's seat, 19-33 far rod top tie, 19-34 and 19-35 straps (PET-CF, 2 each) |
| C | the hand tests of step 2 | 19-36 deck, 19-37 and 19-38 fork rails (PET-CF), 19-39 link bars (PET-CF, 2), 19-40 pinions (2), 19-41 and 19-42 switch brackets, 19-45 the two combs (laser) |
| D | a bought part in hand | 19-46 nut yoke (PET-CF), 19-48 and 19-49 mask sensor holders, 19-50 cable clamp, 19-51 socket holder |

- The link bars stand on their long edge. Use a brim.
- The drive top has two holes that a thin layer closes. Open them with a 4.4 drill.
- The two elevator pulleys are different: one has a round bore and a set screw for the motor, the other a flat for the screw. **Print one first and lay the 158 belt around it.** The grooves are drawn 0.1 wider on each side than a belt's tooth, and this is not tested.
- The rack's top tie takes combs up to 3.1 thick. Measure the new acrylic sheet before you print it.
- Open tight round holes with a drill: 5.0 for the motor's shaft, 8.0 for the rod and the screw.
- There is no file 19-47. It is a shim under the fork's motor that only a shaft longer than 20.8 needs.

![One of each printed part](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_printed_parts.png)

## 3. Laser

`19-45_X1P_s3_combs_scale_bar_acrylic_0.125in_v01_1pcs_laser` holds the rack's two combs, a scale bar and two strips of 8 x 30 on one 12 x 24 in sheet of 1/8 in cast acrylic. Kerf and scale are in the file, as in [step 2](X1P_STEP2_ASSEMBLY.md#2-laser). Cut everything in one job, and keep the strips: they set the height of the combs. Then tap M4 into the small hole at half the height of each comb: the screw that holds the comb on its aluminum bar goes into it.

## 4. Parts to cut and to buy

The full list, counted in the model, is in [`19-20_X1P_step3_v01_files_checks.txt`](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_files_checks.txt): bars, flats, rod, bought parts, every screw, and where each slide-in nut sits. Measure these when they arrive, because prints depend on them:

| Part | Measure | Drawn |
|---|---|---|
| NEMA 17 motor, 20 long | length of the shaft from the motor's face | 20.0, and 19 to 21 fits |
| Tr8x2 nut | flange, body, length, hole circle | flange 22.0 x 3.5, body 10.2, length 15.0, circle 16.0 |
| Beam pair of the mask sensor | housing, and where the LED sits in it | 20 x 10 x 9, LED 5.0 from one end |
| Moving cables | outside diameter | 8.0 at most |

Use slide-in nuts only. Roll-in and ball-spring nuts sat loose in the rail used here.

## 5. Put it together

Load the slide-in nuts of each bar before you close its ends. A nut cannot pass another nut or a corner bracket's nut.

### Step 1: the base and the post

1. Lay out the seven base bars on a flat bench. Load the nuts, then join the bars with the corner brackets. Check the diagonals before you tighten.
2. Tap M5 into the upper end of the elevator post and slide its nuts in: twelve M3 on the left side for the rail, two M4 at the front for its foot, and the nut of the stub's corner bracket on the right side. None of them goes in later.
3. Screw the rail to the post with twelve M3 x 8, snug at first. Its upper end is flush with the post's upper end. Run the block along it, then tighten from the middle to the ends. Keep the block on the rail.
4. Screw the printed foot (19-24) to the front of the post with two M4 x 20. Screw the cap (19-25) on the post with one M5 x 20 countersunk. It is the elevator's upper stop.
5. Lay the post aside. It goes to the base after the drive, because its rail stands over the drive.

### Step 2: the elevator's drive and yoke, on the bench

![The drive from below](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_drive_from_below.png)

1. File a flat on the lower 8 of the Tr8x2 screw, 1.0 deep, until its pulley (19-23) slides on.
2. Press four inserts into the drive top (19-29) from below. Put the flanged bearing into it.
3. Screw the motor onto the drive top from below with four M3 x 10 and washers, loose enough to slide.
4. Push the motor's pulley (19-22) onto the shaft, wide flange down. Its lower side is 8.4 below the drive top. Tighten its M3 set screw on the shaft's flat.
5. Put the screw through the bearing into its pulley, so that the pulley has an axle. Lay the belt around both pulleys, slide the motor until the belt is taut, and tighten the motor's screws. Do this well now: the tray covers one of these screws later.
6. Grease the loose M4 washer and lay it into the recess under the screw's pulley. Screw the tray (19-21) on from below with four M4 x 12. Leave the screw in: without it the belt pulls the pulley off its place.
7. Screw the home switch to its bracket (19-27) with two M2 x 12, its lever to the right and the lever's hinge on top. Screw the bracket to the drive top with one M3 x 8. Leave the two M2 loose: step 3 sets the switch.
8. Screw the Tr8x2 nut under the tongue of the yoke (19-46) with three M3 x 10 and nuts. Thread the yoke onto the screw from above, down to about its middle.

### Step 3: the drive on the base, and the deck

1. Set the drive with its screw and the yoke on the two cross bars. Turn the yoke so that its upright plate is on the right, where the rail will be. Fix the drive loosely with two M4 x 10 and washers.
2. Hold the rail's block above the yoke. Lower the post from above into the corner between the front cross member and the left end of the stub, until it stands on the bench. It stands beside the stub, not on it. Fix it with its bracket and with two M4 x 10 through its printed foot. It must stand square both ways.
3. Let the block down to the yoke and screw the yoke to its two lower holes with two M3 x 8. Turn the screw by hand and run the block up and down. When it runs free everywhere, tighten the drive.
4. On the bench, fit the deck (19-36) first: inserts, two aluminum flats, spring wires, the emitter's holder with two M3 x 12 and nuts, and the fork's motor with four M3 x 8 and washers, still loose. Push the pulley with 16 teeth onto the motor's shaft, its hub toward the motor, until its upper face is level with the top of the deck's left lane. Tighten its set screw through the hole in the front rib. Each flat gets three M3 x 10 through its rib, the heads on the outer side of the rib and the nuts on the flat. **The front rib takes countersunk screws, flush with it:** a taller head would hit the stored sets. The flats go in before the switches. The emitter sits in its holder with a drop of glue. Leave its two screws a little loose until step 4.9.
5. Screw the deck to the upper holes of the block with two M3 x 12, then the yoke to the deck with two M3 x 20.
6. Push the LM8UU into its housing (19-30): the deck closes the housing. Screw the housing under the deck's left side with two M4 x 8.
7. Fix the far rod's foot (19-26) to the left base bar with two M4 x 10. Lower the rod through the bushing into the foot, and hold it with the M4 set screw.
8. Set the home switch. Turn the deck down until the top of its left lane is at h 76.6. This is the height of the fork's underside. The switch must click there on the way down. If it does not, slide it to the left or right in its bracket, then tighten it. It must stay closed down to the lower stop.

### Step 4: the fork

![The deck and the fork without a set](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_deck_without_the_set.png)

1. Press two 624ZZ into each pinion (19-40). Screw both on with M4 x 16 button heads. A socket head is too tall: the fork passes over it.
2. Lay the belt around the motor's pulley and both pinions. Slide the motor until it is taut, then tighten its four screws from above.
3. **Join the fork on the deck, not before.** The finished fork cannot pass the two stop pegs on the right lane. First press the eight M2 nuts into the two rails. Screw the rails and the link bars together once on the bench and look at the rails from below: no screw tip may stand out. File one that does flush with the rail, then take the fork apart again. By the drawing the tips end 0.2 inside the rail, and a screw can be 0.2 too long.
4. Slide the left rail (19-37) in from the front, its groove on the rib, under the wires.
5. Lay the right rail (19-38) onto its lane from the inside: hold its inner edge about 6 degrees up, push its outer edge under the two wires, and let it down. Its front end must be level with the left rail's front end.
6. Screw the two link bars (19-39) on from above with M2 x 4 countersunk, the same screws as in 3.
7. Screw the receiver's holder (19-49) to the deck's right edge with two M3 x 20 and nuts. The receiver sits in it with a drop of glue.
8. Fit the two fork switches last. Set the height of each one with feeler leaves between the right rail and the deck, beside the switch: with a 0.2 leaf it must click when the fork comes home, with a 0.7 leaf it must stay open.
9. Set the mask sensor. The emitter's height must be right within 0.4, or the beam does not pass between the fork and the mask as drawn. Before you tighten its screws, and before the glue on the emitter and the receiver is hard, look at the output in five cases. It must be HIGH, beam free, with the fork empty at home, empty at full depth, and at full depth with a set. It must be LOW, beam cut, with a mask alone at home and with a set at home. Do the two cases at full depth again when the rack stands.

### Step 5: into the gantry

The gantry's bars need slide-in nuts too: two M4 in the front middle bar, four in the front lower member, two in the rear one. They go in only from an open end of a bar. Look at the ends first.

1. Set the tower between the gantry's front and rear lower members. The left side of the base's left bar stands at machine X 435.0 at the first place and at X 260.0 at the final place. A few millimeters do not matter, because the handover is taught, but keep 10 free to the parked lid.
2. Tie the base to the lower members with the four straps (19-34, 19-35). Nothing is screwed into the bench.
3. Drive the deck to the top by turning the screw by hand. Only now fix the rod's top tie (19-33) to the gantry's front middle bar with two M4 x 8 button heads and washers, so that the rod finds its own line. The heads sit in the tie's recesses. **Nothing may stand above h 351.4,** so do not use taller heads there.

### Step 6: the rack

![Rack B](../../CAD/19_x1p_tower/19-20_X1P_step3_v01_rack_B.png)

1. Screw the seat (19-32) onto its base bar with two M4 x 12 and washers. Press its two inserts in first.
2. Fit the two stubs, 40 long pieces of 2020 with a dowel pin on top, on the front bar with their corner brackets.
3. Press four inserts into the foot (19-31). Screw each aluminum bar to the foot with two M4 x 10 and washers. The bar must stand square on the foot.
4. **Set the height of the combs.** Stand the foot with its three pads on a flat plate. Lay one 8 x 30 strip from the side under each bar into the foot's slot, flat on the plate. Put the comb's lower end into the slot and press it down on the strip. Screw it to its bar with one M4 x 6 button head: the hole in the bar is wider than the screw, so the comb can find its height. Then pull the strips out.
5. Lay a straightedge over the lowest and the highest teeth of both combs. Left and right must agree within 0.10. If they do not, set the comb again.
6. Push the top tie (19-28) over the upper ends of both combs until it stands on them. A strip of tape keeps it there.
7. Set the rack on the two pins and hold it with two M4 x 16. Without these two screws the rack lifts straight up and out, also with all sets in it.

### Step 7: cables

1. Screw the cable post to the right base bar with its two brackets. Fix the clamp (19-50) and the socket holder (19-51) on its front face.
2. Hang the two moving cables from the deck's arm in a loop to the clamp. The loop must not get tighter than a radius of 38. Between the tie on the arm and the clamp each cable is 268 long. Strip the jacket down to the upper side of the arm: above it the thick cable cannot bend without standing above h 351.4. Lead the bare cores along the deck's right side, round the outside of the receiver's holder, and through the window in the deck's right wall. Hold them on the outside of the wall with tape, no higher than its top. The two plugs lie on the deck's floor beside the window, where 15 x 31 x 12 is free for both together. From the plugs to its socket on the post a finished cable is about 690 long. Only the loop is drawn as a cable, so cut each one 850 long and shorten it at the tower. One cable feeds the fork's motor, the other has six cores for the two fork switches and the mask sensor.

## 6. Checks before any motor power

| Check | Pass |
|---|---|
| Turn the elevator by hand from stop to stop, gently at the ends | no tight spot, the stops touch at h 74.6 and 330.3 |
| Press the E-stop, or leave the motors unplugged, and turn the screw by hand with the fork in the rack at slots 1 and 16, as in section 7 | you can reach it with the tower in the gantry, and the deck moves |
| Home switch | clicks at h 76.6 on the way down and stays closed to the stop |
| Push the fork by hand through its whole stroke at every slot height | no rubbing on a comb, no hard spot |
| Straightedge over the comb teeth, left against right | within 0.10 |
| Put a set into slots 1, 8 and 16 by hand | it sits flat and does not touch the set below |
| Mask sensor: output LOW with the beam cut, and also with the emitter off | both |
| Hold a printed mask between emitter and receiver | the output goes LOW: the print stops infrared light |

One check needs motor power, before the tower carries its first set: home the elevator ten times. The heights must agree within 0.1. The worst-case height chain counts 0.1 for the switch and 0.2 for lost steps that nobody sees.

The mask sensor's last check decides whether the print is dark enough for infrared. If it is not, no motor may carry a set. Then try another filament first. If that does not help, put foil **on top** of the mask's right rear tab, where the beam comes out: 50.6 to 60.6 to the right and 22.3 to 27.5 to the rear of the mask's center, 0.2 thick at most. Put nothing on the mask's underside, because it lies on the film.

## 7. Free the fork by hand

After a Stop, a lock or a power cut the fork can stand in the rack. The tower does not bring it out by itself. The only valid order for this is in `docs/storage/X1P_FIRMWARE.md`, section "A hand in the tower". That file comes with the firmware. This section only adds how to free the fork.

1. Begin with that section: it says what to do with the head, the E-stop, the UV lamp and the gas valve before a hand goes in. Never reach under the head: it is not known whether it sinks without motor power. Look that it has really left, because `G28` can leave it over the tower.
2. Look at the fork.
   - Out of the rack, or in the rack with nothing on it, or with the set lifted clear of the comb's pins: go on with 4.
   - In the rack at a height between these: do not pull it. Its pegs are in the mask while the comb still holds the mask.
3. Let the deck down, 5.7 at most, a little less than three turns of the screw (2.0 per turn). Stop as soon as the set stands on the comb and the fork moves freely. With an ordinary right-hand screw the deck goes down when you turn it counterclockwise, seen from above.
   - **Where to hold the screw:** with your fingertips, from the rear or the left side of the screw. There it is open. At its front and right side only 9 is free to the rail and the post.
   - **At slot 1** the free part is above the deck, from h 105 up to the screw's end at h 302. **At slot 16** it is below the deck, from h 60 to 260. Between them take the longer free part.
4. Push the fork home by hand until both of its switches are closed at the same time. Each of them also clicks once on the way.
5. Take a set off the fork by hand.

This is measured in the drawing only. Whether an arm reaches the screw past the gantry must be tried before any motor power, see section 6.

## 8. What the drawing does not show

- **The height chain is tight.** By calculation, with every error at its worst and in the bad direction, a set on the fork keeps 0.78 to the set below, or 0.62 if the humidity changes by 20 %. The rule for bare masks was 1.0.
- **Some gaps are smaller than the general rule** of 1.0 between moving parts and 2.0 to a set. The report lists each one: a set on the fork passes the combs' teeth at 1.60, the head's lowest part passes the fork at 1.55, and the fork passes its own deck at 0.5 or more, but at 0.2 under the heads of the link bars' screws.
- The fork's reach under load, the printed fits and the belt's grip can only be tested on real parts.
- The head's feet may go down over the tower only on a set. Without one they meet the fork.
