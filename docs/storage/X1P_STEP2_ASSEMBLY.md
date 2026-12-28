# X1P step 2: files, assembly and tests

This guide builds the hand-moved prototype of the [X1P storage tower](X1P_TOWER.md) and tests it. The prototype has the full deck and fork, three slots in each rack, and rack B as the lift-out cassette with its draw latch. It stands on an acrylic base plate over two 2020 rails and two printed bridges. It has no motor and is not connected to the machine.

**State on 2026-12-26:** most parts are printed, but the deck 19-91 v03 is not, and the acrylic sheet 19-69 is not cut. The prototype is not put together. None of the tests below has been run, so the order of work is not tried either.

All sizes are in mm. "Front" is the end with rack B. Left and right are as seen from the front.

![The prototype with masks](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_overall.png)

The masks (blue) come later: no mask for X1P is released for printing yet. The tests that need one say so. The draw latch is drawn as plain blocks.

The sizes that step 1 settled, and the two that are chosen but not tried, are in [X1P_TOWER.md](X1P_TOWER.md#the-fits).

## 1. Print

The files are in [`CAD/19_x1p_tower/parts/`](../../CAD/19_x1p_tower/parts/). Each one lies in its print pose, and none needs supports. The parts were released for a 0.4 nozzle and a bed of 256 x 256.

- PLA: layers of 0.2, 4 walls, 25 % fill.
- PET-CF: the same settings, a dried spool and a 0.4 hardened steel nozzle. Watch the print: the nozzle can clog.

| File | Count | Material | What to know |
|---|---|---|---|
| `19-91_X1P_s2_deck_v03` | 1 | PLA | Both insert pockets are open from below. In the older deck v02 they were closed |
| `19-92_X1P_s2_fork_left_rail_v01` | 1 | PET-CF | Groove on the bed, M2 nut pockets from below |
| `19-93_X1P_s2_fork_right_rail_v01` | 1 | PET-CF | Nubs on top |
| `19-94_X1P_s2_link_bar_v01` | 2 | PET-CF | Countersinks on top |
| `19-95_X1P_s2_pinion_v01` | 2 | PLA | Upside down. One dot stands for flank 0.05. Bore 13.3 |
| `19-96_X1P_s2_idler_v01` | 1 | PLA | Bearing pocket on the bed. It stands in for the motor's pulley |
| `19-97_X1P_s2_comb_foot_A_left_v01`, `19-98_..._right_v01` | 1 each | PLA | They differ: the nut pocket faces the middle of the plate |
| `19-99_X1P_s2_cassette_B_foot_v01` | 1 | PLA | Upside down, its top on the bed |
| `19-70_X1P_s2_clamp_bar_v01` | 2 | PLA | Flat |
| `19-71_X1P_s2_stub_left_v02`, `19-64_X1P_s2_stub_right_v01` | 1 each | PLA | Flange on the bed. The long flange end lies over a rail |
| `19-72_X1P_s2_rear_seat_v01` | 1 | PLA | Flange on the bed. Rear stub and latch post in one |
| `19-73_X1P_s2_rod_foot_v02` | 4 | PLA | Two screws go into the rail under it |
| `19-74_X1P_s2_ring_base_22.90_v01` | 4 | PLA | Closed ring: goes on the rod before the deck |
| `19-75_X1P_s2_ring_C_16.00_v01` | 8 | PLA | C ring, one slot of height |
| `19-76_X1P_s2_ring_C_5.70_v01` | 4 | PLA | C ring, the lift from "going in" to "mask lifted" |
| `19-77_X1P_s2_plate_foot_v03` | 4 | PLA | 15 tall, under the rails' ends. Counterbore down |
| `19-79_X1P_s2_test_two_bearing_bores_v01` | 1 | PLA | Test block: one dot 13.3, two dots 13.4, each two bearings deep |
| `19-68_X1P_s2_lift_platform_v01` | 1 | PLA | Flat side on the bed, peg up. The deck rests on it |
| `19-67_X1P_s2_lift_screw_v01` | 1 | PLA | Upright, collar on the bed. Thread 14 x 4 |
| `19-66_X1P_s2_thumb_wheel_v01` | 1 | PLA | Flat. It is the nut. 16 notches, 0.25 of height each; the wide one is zero |
| `19-65_X1P_s2_lift_pedestal_v01` | 1 | PLA | Flat. The wheel turns on it |
| `19-62_X1P_s2_bridge_rear_seat_v01` | 1 | PLA | Bottom and both tongues on the bed. Two inserts from the top |
| `19-63_X1P_s2_bridge_pedestal_v01` | 1 | PLA | Bottom and both tongues on the bed. Pockets for screw heads on top |

![One of each printed part](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_printed_parts.png)

Yellow is PLA, red is PET-CF.

## 2. Laser

One 12 x 24 in sheet of 1/8 in cast acrylic: `19-69_X1P_s2_plate_combs_scale_bar_slot_gauge_acrylic_0.125in_v04_1pcs_laser.dxf`. The older file, v03, has the same parts on a 24 x 18 in sheet. Cut only one of the two. It holds the base plate (200 x 450), four combs, a scale bar and a slot gauge. The unit is mm, and everything is on the layer CUT.

- The kerf and the scale are already in the file: the outlines are 0.10 outside, the holes 0.10 inside, and all of it is scaled by 1.0018. Cut on the lines, with no kerf correction in the laser software. These values belong to one laser. On another laser, cut the test sheet 19-87 first.
- Measure the sheet's thickness at three places before you cut, and write it down. The design assumes 2.87.
- The four combs are the same part. Cut all four in this one job. Write 1 to 4 on them as they come off.
- The plate has a single 3.0 hole near its front edge, left of the middle. With that hole toward you and on your left, the plate is the right way up.

## 3. Hardware

| Part | Count | Where |
|---|---|---|
| M4 heat-set insert, 6 long | 15 | deck 2, cassette B foot 4, comb feet A 4, lift pedestal 3, rear seat's bridge 2 |
| 624ZZ bearing | 5 | pinions 4, idler 1. The test block borrows two |
| 2020 extrusion, 450 long | 2 | rails under the plate |
| M4 slide-in nut for the 2020's 6 slot | 20 | per rail 6 in the top slot and 4 in the bottom slot. Roll-in and ball-spring nuts sat loose in the rail used here |
| M4 x 8 socket head | 5 | plate to the rails at the back 2, lift pedestal from below 3 |
| M4 x 10 socket head | 10 | plate feet 4, comb feet A from below 4, clamp bars' lower screws 2 |
| M4 x 12 socket head | 10 | bridge tongues 4, cassette B comb clamps 2, stubs into the rails 2, rear seat into its bridge 2 |
| M4 x 16 socket head | 12 | pinions 2, rod feet 8, stubs with nuts 2 |
| M4 x 20 socket head | 3 | idler 1, comb foot A clamps 2 |
| M4 nut | 5 | idler 1, comb foot A clamps 2, under the plate 2 (stubs) |
| M4 washer | 17 | stub nuts 2, comb feet A 4, bridge tongues 4, clamp bars 4, idler 1, back rail screws 2 |
| M2 x 4 countersunk, with an M2 nut | 8 | link bars to the fork rails |
| M2 x 8 countersunk | 4 | draw latch: base 2, keeper 2, threaded straight into the print |
| Dowel pin 5 x 20 | 2 | locate cassette B |
| Rod 5 x 250 | 4 | guide the deck |
| Spring wire 0.8 | 4 pieces of 45 | the deck's four hold-downs |
| GT2 belt 280 x 6, closed loop | 1 | pinions and idler. The prototype can start without it |
| McMaster 1734A36 draw latch | 1 | locks cassette B |

`tools/x1p/build_x1p_step2_files.py` checks the counts of the M4 parts against the model.

## 4. Before you put it together

### Test A: the bore for two bearings (19-79)

- Push two 624ZZ into the 13.3 bore (one dot), one on top of the other, by thumb or in a vise with a flat plate. Then try the 13.4 bore (two dots).
- Pass: both go in fully without heat, and neither turns in its bore when you twist its outer race.
- If 13.3 passes, the printed pinions are right. If only 13.4 passes, stop: the pinions need a new bore before any bearing goes into them.

### Test B: the laser sheet

- Scale bar: measure both legs on the outside. They are drawn 150.00 and 100.00 long and 10.00 wide.
- Slot gauge: the slots are 2.73, 2.80, 2.87, 2.94 and 3.00 wide (one to five dots). Push a scrap of the same sheet into each. Write down the tightest one it enters by hand.
- Combs: on each one, measure from the top of the lowest tooth to the top of the highest. It is drawn 32.00.

### Inserts

- Every M4 insert hole is 5.4, and that size has not been tried. First press one insert into the 5.4 hole of the PLA fit block 19-86 from step 1, the smallest of its three insert holes. Thread in an M4 x 16 and pull hard by hand. Go on only if it holds and no plastic bulges up around it.
- PLA takes about 200 to 220 °C on the iron. Keep the insert straight.
- If an insert turns or pulls out, that part's holes must get 0.2 smaller.

### Rings

Push one 16.0 C ring (19-75) onto a loose rod. By calculation it is stiff: 70 N or more. If it does not go on with a firm push of the thumb, file 0.2 off each lip, so that its mouth goes from 4.4 to 4.8. Then do all twelve.

## 5. Put it together

Every M4 screw takes a 3 mm hex key. The order matters, because some screws go in from below and are hard to reach later.

### Step 1: rails, bridges and feet, upside down

![Rails, bridges and feet from below](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_frame_from_below.png)

The picture looks at the bottom. The front end is at the lower edge, toward you, as the parts lie on the bench in this step.

1. Lay each rail on a flat surface with a straightedge along it. Note any gap over 0.2, and put the straighter face up.
2. Load the nuts first. Nuts cannot pass each other in a slot, so keep the order of the table. Both rails take the same nuts in the same places. Measure from the rail's front end. If a nut is missed, it can still be slid in later, because nothing covers a rail's end.

   | Slot | Nuts | Positions from the front end | Order |
   |---|---|---|---|
   | Top | 6 | 24 (stub), 115 and 139 (front rod foot), 299 and 323 (back rod foot), 440 (back screw) | all from the front end: 440 first, then 323, 299, 139, 115, 24 |
   | Bottom | 4 | 10 (foot), 95 (rear seat's bridge), 219.6 (pedestal's bridge), 440 (foot) | 219.6, 95 and 10 from the front end, 440 from the back end |

3. Press two inserts into the top of the rear seat's bridge (19-62), flush.
4. Mark the front long side of each bridge now, while it is the right way up, because each one also fits when it is turned around. Seen from the front: on 19-62 the insert farther from the middle is on the right. On 19-63 the big hole is left of the middle and nearer the front.
5. Turn both rails upside down on the bench, bottom slots up, front ends toward you, 165.3 apart center to center.
6. Lay the bridges across them upside down, front toward you: their top faces on the bench, a tongue over each rail. The middle of 19-62 is 95 from the rails' front ends, the middle of 19-63 is 219.6.
7. Screw each tongue into its nut with an M4 x 12 and a washer, finger tight only.
8. Screw a foot (19-77) onto each end of each rail, its center 10 in from the end: M4 x 10 through the counterbore into a bottom nut. Tighten.

### Step 2: the parts that are screwed to the plate from below

Do this with the plate on its own. On the frame there is only about 30 of room under it.

1. Pedestal (19-65): press in three inserts from below, flush. Screw it onto the plate over the 19 hole with three M4 x 8 from under the plate, no washers. An M4 x 10 is too long: it hits the end of the hole.
2. Comb feet A (19-97 left, 19-98 right): press two inserts into the underside of each, flush. Screw each foot on from below with two M4 x 10 and washers. The nut pocket near the top faces the middle of the plate.
3. Stubs (19-71 left, 19-64 right): press a dowel pin into the top of each, with 8 left standing. Fit each stub with an M4 x 16 at its short end, a washer and a nut under the plate, snug. The long end lies toward the plate's edge and stays open for now.

### Step 3: the plate on the frame

1. Turn the frame the right way up. Lay the plate on the rails and bridges, the marker hole toward you and on your left. The pedestal's three screw heads drop into the pockets of the bridge. Move the bridge a little until they do.
2. Fix the back of the plate with an M4 x 8 and a washer at each rail's last hole.
3. Fix the long end of each stub with an M4 x 12 into the rail's nut, no washer. Then tighten the stubs' M4 x 16.
4. Rear seat (19-72): two M4 x 12, no washers, through the plate into the inserts of its bridge. If they do not find the inserts, move the bridge.
5. Screw the latch's keeper to the front face of the rear seat with two M2 x 8 countersunk screws now, while the front is open.
6. Tip the frame on its side and tighten the four tongue screws. When the frame stands, their heads are only about 4 above the bench.

### Step 4: rods and rod feet

1. Screw down the four rod feet (19-73) with two M4 x 16 each into the rail's nuts under them. The counterbores face up, and the rod hole is on the inboard side.
2. Push a rod into each foot. It should go in snug by hand. If it is loose, use a drop of thin CA glue.
3. Slide a base ring (19-74) down each rod onto its foot.

### Step 5: rack A

![Rack A and its feet](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_rack_A_feet.png)

*Seen from behind, from the left side: the left foot is the near one, at the right of the picture.*

![The prototype from above, without masks](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_top.png)

1. Stand comb 1 in the left foot and comb 2 in the right foot, teeth toward the front, pushed down onto the slot's floor.
2. Put an M4 nut into the pocket on the foot's inner side. Put an M4 x 20 through from the outer side, through the comb's small hole and into the nut. Snug it, so that the slot pinches the comb.

### Step 6: rack B, the cassette

![Rack B, the cassette](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_rack_B_cassette.png)

1. Cassette B foot (19-99): press in four inserts. Two go into the inboard faces of the bar pockets. Two go behind the comb slots: reach through the bar pocket and the empty slot to the inboard wall.
2. Screw the latch's base to the front face of the foot's boss, the face in the notch, with two M2 x 8 countersunk screws. Open the lever to reach them. There is only 30 of room in front of the screws, so use a short driver.
3. Stand combs 3 and 4 in the slots, teeth toward the rear, pushed down onto the slot's floor. Lay a clamp bar (19-70) in each bar pocket.
4. Lower screw: M4 x 10 with a washer into its insert. Clamp screw: M4 x 12 with a washer, through the bar and the comb's hole into the insert behind it.
5. Set the foot on the stubs, onto the two pins, and close the latch. Its lever lies flat when it is closed.

Close the latch before the fork goes into rack B. With the latch open, the height of the cassette is less certain, and that uses up the gap.

### Step 7: the lift, before the deck

![The deck lift](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_lift.png)

![The deck lift from the side](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_lift_side.png)

The pictures show the deck in place (see-through). It comes in step 9.

1. Thread the wheel (19-66) onto the screw (19-67) from its square end, flat side toward the collar, down to the collar.
2. Push the screw's square top into the socket of the platform (19-68). A drop of CA glue holds it.
3. Lower the screw through the pedestal, the plate and the bridge until the wheel sits on the pedestal. Turn the platform so that its peg is on the left and its open window on the right.
4. Turn the wheel until the platform is all the way down.

### Step 8: deck and fork, on the bench

![The deck with the fork](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_deck_and_fork.png)

![The deck from below](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_deck_from_below.png)

1. Check the deck and the fork together first: slide the left rail (19-92) along the whole rib by hand, before any pinion or wire is on. There must be no tight spot. If there is one, sand the rib's sides lightly.
2. Turn the deck (19-91) upside down and press an insert into each of its two pockets from below, up to its ledge. It ends 1.0 inside the underside. Nothing may stand proud there, because the lift's platform lies against it.
3. Hold-down wires: **wear eye protection when you cut spring wire.**
   - Cut four pieces of 0.8 spring wire, 45 long. That is 4 more than the bent wire needs.
   - On each piece, bend the last 3.5 of one end to a right angle. This is the foot.
   - Push the long end through one of the four holes in the outer wall of the left lane, so that the foot lies where the fork's ledge will run.
   - Bend the other end the opposite way, flat, so that it rests on the small pad outside the wall. Trim this tail to about 3.
   - Press each foot down with a finger. It must spring back by itself.
4. Pinions (19-95): press two 624ZZ into each. Screw each pinion onto its pad with an M4 x 16, snug, free to spin.
5. Idler (19-96): push a 624ZZ into its pocket. An M4 x 20 goes up through the slot in the deck's block, then a washer, the idler, and a nut in its top bore.
6. Belt, if there is one: around both pinion pulleys and the idler. Slide the idler along its slot until the belt is just taut, then tighten the nut.
7. Fork: join the two rails (19-92, 19-93) with the two link bars (19-94), M2 x 4 countersunk down into M2 nuts in the rails' pockets. The nuts must not stick out under the rails.
8. Slide the fork onto the deck from one end, the groove on the rib and the rail's ledge under the four wires, until its teeth run through both pinions and it stands in the middle. It cannot be laid on from above, because the wires and their walls are in the way.

### Step 9: the deck on the rods, and how to use it

1. Lower the deck with its fork over the four rods. The platform's peg goes into the 12 hole in the deck, and the window goes around the idler's screw head. The deck comes to rest on the four base rings. The fork is now at the height for going into slot 1.
2. To lift the deck, turn the wheel until the deck is about 1 above the next ring height. Snap the rings on under the four tabs, and turn back until the deck sits on them. The rings set the height, not the screw.
   - From "going in" to "mask lifted": one 5.7 ring (19-76) on each rod.
   - To the next slot: take the 5.7 rings off and put one 16.0 ring (19-75) on each rod.
3. The wheel stops by itself 2 below the lowest rest and 1 above slot 3 lifted. Do not force it past either stop.
4. When masks exist: two go into rack A, slots 1 and 2, two into rack B, slots 2 and 3, and one onto the fork.

## 6. Tests

Copy this table, write the material and the result into each row, and add it to a comment on issue [#623](https://github.com/Anatol-Gogoj/Robot-MakingRobot/issues/623).

| Test | How | Pass | Result |
|---|---|---|---|
| A. Bearing bores | Section 4 | 13.3 passes | not run |
| B. Laser sheet | Section 4: the sheet's thickness, both legs of the scale bar, the tightest gauge slot, tooth 1 to tooth 3 on all four combs | 150.00, 100.00 and 32.00, each within 0.10 | not run |
| Rings | Calipers on every ring's height before use. One C ring onto a loose rod by thumb (section 4) | Each within 0.05 of 22.90, 16.00 or 5.70. The ring snaps on without a tool and does not crack. Write down whether the mouth had to be filed | not run |
| C. Fork in and out | At each height, push the fork by its pinions to full depth in a rack and back to home, first empty, then with a mask | No hard spot, no rubbing on a comb. The link bars clear the pinions (drawn 0.6): if they touch, sand the pinions' top faces by 0.5. With a mask: look for scuffs on its underside from the link bars (drawn 1.0 below it) | not run. The part with a mask waits for a mask |
| D. Wires | All four wires in, fork on the deck, belt off. Push the fork along with a kitchen scale. Then hold the deck upside down and hang 100 g from the middle of the left rail | With 100 g hanging, the rail stays on the deck. Write down the grams for pushing: 100 g was the limit in step 1, with two wires | not run |
| E. Combs straight | On each comb, the tops of teeth 1 to 3 against a straightedge. Left comb against right comb at each slot | Within 0.10 | not run |
| F. Put-back of cassette B | Ten put-backs with the latch closed, with dial indicators on the tooth tips of the lowest and the highest slot. Then three with the latch open | Height within 0.10 at every tooth tip. At the highest slot: front to back within 0.20, sideways within 0.30 | not run |
| G. Latch by hand | Open the latch with two fingers through the notch in front of the boss, lift the cassette straight up, put it back, close the latch | Opens and closes by hand, without a tool | not run |
| H. Lift | Turn the wheel from the lowest stop to the highest and back, with the fork at home, then with the fork in a rack carrying a mask | No sticking at any height. The deck stays put when you let go | not run. The part with a mask waits for a mask |
| I. Notes | Anything that rubbed, cracked, printed badly or needed force | | not run |

Not in step 2: the cassette's lock switch, the deck's mask sensor (its hole takes the platform's peg), hold-down magnets and the motor.
