# X1: the forklift storage tower (concept)

> **Replaced:** the plan for storage is X1P, the printable forklift tower, since 2026-12-25 ([X1P_TOWER.md](X1P_TOWER.md),
> [ADR-0045](../adr/0045-x1p-printable-forklift-tower-replaces-x1.md)). This file stays as the concept it came from.

> **Concept only. Nothing here is built, ordered, printed or tested.** The owner approved the concept on 2026-12-11 and
> made X1 the plan for storage ([ADR-0040](../adr/0040-x1-forklift-tower-replaces-the-belt-towers.md)). The belt towers
> ([INTERFACE.md](INTERFACE.md)) are the fallback. The model has no fasteners, wiring or frame mount, so do not cut or print
> from it. The detailed design follows in its own PR.

X1 stores 39 bare masks in two fixed racks and hands them to the head one at a time. A fork with two thin blades rides on
an elevator. It slides under a mask, the elevator rises a few millimeters and lifts the mask off its pins, the fork draws
it out, and the elevator carries it up to the head. Fresh and spent cartridges stand in two stacks beside the racks, each
on its own lift.

| | |
|---|---|
| Capacity | 39 masks at a pitch of 11.7: cassette B 22 (front, lifts out), rack A 17 (rear); 41 cartridges per stack at the drawn pitch of 4.762 (section 8) |
| Mask | one print without supports: today's mask plus four tabs, one hole, one slot and four notches |
| Presentation to the head | mask axis X 330.78, y 208.6; mask bottom at h 343.05 |
| Checks | 196 at fixed positions and 124 movements, 0 FAIL; one gap at the fresh cartridge pick is OPEN (section 6) |
| Cost | ESTIMATE: about $2,080 as designed, about $1,370 with cheaper parts (section 7) |

Lengths are in mm. X is machine X, y runs from the inner face of the gantry's front lower member toward the rear, and h is
the height above the bench. In the mask's own frame, z 0 is the stencil's bottom face.

![One cycle, animated](../../CAD/19_x1_tower/19-00_X1_tower_v01_cycle.gif)

The animation shows the order that keeps the rules of section 8: the head takes the fresh cartridge first and the mask second.
After the press it puts the mask back on the fork, and then it drops the spent cartridge. The head lead has not confirmed this
order yet, and the two-stage release it needs (the mask first, the cartridge later) is not tested. The press itself is not
shown.

## 1. How a mask moves

1. The deck stops with the fork's nubs 1.45 under the tabs of the chosen mask.
2. The fork slides in: 134.1 into cassette B, or 132.4 into rack A. Each blade has one seat per rack, 29.6 apart.
3. The deck rises 4.3. The nubs enter the mask's hole and slot, and the mask rises 1.85 off its rack.
4. The fork slides out, and the deck carries the mask up to the head.

Putting a mask back runs the same steps in reverse. The deck moves vertically only with the fork at home. A mask goes back
to the rack whose seat it lies on. The pick from rack A is in
[its own storyboard](../../CAD/19_x1_tower/19-00_X1_tower_v01_storyboard_A.png).

![The fork takes a mask, animated](../../CAD/19_x1_tower/19-00_X1_tower_v01_closeup_fork.gif)

![The head takes the mask at the presentation, animated](../../CAD/19_x1_tower/19-00_X1_tower_v01_closeup_presentation.gif)

![Pick from cassette B](../../CAD/19_x1_tower/19-00_X1_tower_v01_storyboard_B.png)

![Closeups: the deck, masks in the rack, the fresh and the spent lift](../../CAD/19_x1_tower/19-00_X1_tower_v01_closeups.png)

## 2. The mask

![The mask](../../CAD/19_x1_tower/19-00_X1_tower_v01_mask.png)

The picture is older than the recesses under the head's legs (#573).

- **Tabs.** Four tabs run from z 0 to the frame's top at 3.534. They stand on the print bed as the ears do, so they need no
  supports. On the left they leave room for the lead-in fingers of the head's ring.
- **Under the head's legs.** Three recesses 1.2 deep in the mask's top, from r 56 outward, give the head's three legs room
  when a crash pushes the ring and the mask up (#573). One of them reaches into both right tabs, whose top is at 2.334 there. How strong a tab is
  under a leg is not checked.
- **On the fork.** The tabs lie on the flat tops of both blades. The hole in the left front tab sets x and y, and the slot
  in the left rear tab sets the rotation. Each has 0.15 of clearance per side. Only the left blade has nubs.
- **In the rack.** The notches stand over pins 0.4 tall, with a play of 0.4 in y and 0.3 in x to each side.
- **Finding the nubs.** The chamfered hole and slot catch a mask that is up to 0.65 off in x and 0.85 in y. The expected
  error is about 0.49 and 0.56 (root sum of squares), but the worst case is about 1.2. A test print must confirm it.
- **What does not change,** checked by volume: the stencil, the balls, the magnets and their bosses, and the face that the
  head's ejector feet land on, less the recesses under the legs (one foot keeps 58 of its 63 mm2).
- **Contact with the film.** The tabs touch the layer at z 0 out to r 78.75 at four corners; today the label ear reaches
  r 72.77. The contact outside the stencil grows from 2303 to 3334 mm2. The owner accepted this on 2026-12-11.
- **Hand.** X1 needs the mirrored mask frame of [ADR-0039](../adr/0039-mask-frame-mirrored-to-meet-the-head.md), whose ears
  meet Gripper-B's lobes with the label in front.

## 3. Racks and fork

![Fork and rack in section](../../CAD/19_x1_tower/19-00_X1_tower_v01_details.png)

- **Racks.** Two combs per rack, laser cut from 304 stainless .060 in.
- **Pitch.** What sets 11.7 is the fork passing beside the lobe ear of the mask below.
- **Blades.** 304 stainless .060 in, 132.9 long and 3.13 tall without the nubs, with a T5 rack cut into the lower edge. They
  run beside the masks, over pinions and through guide shoes on the deck.
- **Ordering the blades.** SendCutSend refused a bare blade as too narrow: its smallest part in this sheet is
  0.25 x 0.375 in. Both blades are therefore drawn in one carrier sheet and snapped out after cutting. The carrier has no
  quote yet.
- **Other blades cost masks:** bar stock 1.5 x 4 gives 36 masks, 1/16 x 3/16 in key stock 34, and wider laser cut blades 37
  or 32. All are in the check report.
- **Ledge.** A .020 in stainless wire bonded along each blade holds its tail down in the shoes. It clears the racks by 1.0.

## 4. The elevator's deck

![The deck](../../CAD/19_x1_tower/19-00_X1_tower_v01_deck.png)

- On the right, a 1515 post with an MGN12H rail stands between the two cartridge stacks, and a Tr8x2 lead screw 300 long beside
  it. The nut hangs below the rail's block. A belt at the screw's foot drives it; its motor is not drawn yet.
- On the far side, one 8 mm smooth rod with a long ball bushing (LM8LUU) stops the deck from tilting. Two ribs, 1/8 x 15,
  stiffen the deck's plate.
- A narrow L-shaped tie plate, 304 stainless .250 in, holds the rod's top to the gantry's front middle member. It must
  follow when that member is raised. One M5 screw runs down through it into the rod's tapped end, so it comes off with the
  rod standing. Do not run the deck with the tie off.

How far the deck's far edge moves, from
[the stiffness report](../../CAD/19_x1_tower/19-00_X1_tower_v01_stiffness.txt). All values are ESTIMATES. Each range runs from
"rail and post act as one piece" to "they slip on each other".

| | Own weight | Head crash, 110 N (assumed) |
|---|---|---|
| No rod, flat plate (the first layout) | 0.08 to 0.12 | 1.9 to 2.7 |
| **Rod, ribs and narrow tie, at the presentation** | 0.02 to 0.03 | 0.30 to 0.42 |
| The same at mid travel, the worst height | 0.02 to 0.03 | 0.30 to 0.47 |
| The 8 mm rod without a tie | 0.03 to 0.07 | 0.52 to 1.17 |
| A 12 mm rod without a tie | 0.02 to 0.05 | 0.40 to 0.76 |

- Without a tie the rod leans on its foot alone. The model takes that foot as rigid, but the base rail under it would twist,
  so the real movement would be larger.
- An earlier, wide gusset (X 155 to 255) was dropped. It stood in the way of the syringe swap, a cable bundle, and the
  lift-out of the basin and lid. The narrow tie starts at X 241.
- The model leaves out twist about x, which adds an estimated 0.10 to 0.15 at the fork's ends in a crash, slip in the screwed
  joints, and flex of the base.
- The rod's housing stands in the hand room of a syringe swap: about 80 to 86 of the 100 assumed are left. Try one barrel swap
  with it fitted.
- The bushing's housing has slotted screws. It is tightened with the deck at the top and then at the bottom, so the rod sets
  itself parallel to the rail.
- With ball guides the jam number (2 x friction x offset / guide length) is about 0.05. It must stay under 1.

## 5. Tolerances behind the pitch

The pitch rests on ASSUMED tolerances that add up linearly: 0.13 per laser cut part, and 0.20 each for the mask, the deck,
the fork and cassette B. If the first prints and bench runs measure 0.10, 0.05, 0.10 and 0.10 for those four, racks cut again
at a pitch of 10.7 hold 43 masks within the same height. The masks would not change.

## 6. Checks

| Report | What it checks |
|---|---|
| [`19-00_X1_tower_v01_checks.txt`](../../CAD/19_x1_tower/19-00_X1_tower_v01_checks.txt) | gaps at fixed positions, and overlaps among the tower's parts with the deck at every slot |
| [`19-00_X1_tower_v01_motion_checks.txt`](../../CAD/19_x1_tower/19-00_X1_tower_v01_motion_checks.txt) | the gaps along each whole movement, at 6 of the 39 slots, plus the deck's travel, the lifts' carriages at any height, the head coming down, and cassette B and both cartridge magazines lifting out by hand |

The rule for a mask is 2.0 to everything by the drawing, and 1.0 with every tolerance against it. The fits between the head
and the tabs, the strip's edge and the cartridge lifts' lowest plate are exceptions.

**OPEN: the head is 0.2 too close to the fresh lift when it takes a cartridge.** With its ring face at h 342 and the ring raised,
the head's body starts at h 361.8. The tie on top of the lift's post ends at h 360.0, which leaves 1.80 where 2.0 is needed. The
tie has to become thinner or lower.

| Gap | By the drawing | With the head 1 mm and 2 deg off |
|---|---|---|
| Ring's fingers and saddles to the tabs (a fit) | 4.60 | 1.30 |
| Head's legs to the tabs (a fit, the smallest gap at the head once it is off) | 2.45 | 1.25 |
| Ring's fingers and saddles to the left blade | 2.97 | 1.90 |
| Head's low parts to a full spent stack | 8.84 | 8.84 |
| Mask to the strip's left edge | 0.19 | |
| Mask to the cartridge lifts' lowest plate, in plan only: it lies below the masks | 1.82 | |

**Press.** The chuck turns the substrate for stamping (owner, 2026-12-11, #339), so the head never presses toward the tower. The
head's planned axis is X 166.1, y 208.8 at the outer press, then along y to 293.7 on its way to the rear, and X 116, y 251 at the
center press. With the head's whole height straight above the outer press and that way:

| From the head to | Gap |
|---|---|
| A mask anywhere on its way | 3.4 |
| The deck and the bushing's housing, at any height | 3.7 |
| Stored masks / racks and their ties | 5.4 / 5.8 |
| The rod, its foot and tie | 6.9 |

At the center press every gap is over 50. The positions are planned and wait on a tape reading; the chuck's height (h 227.7)
comes from a 3D scan.

**What the reports cover.** The overlap check compares the base frame, the gantry members, the elevator, the rod, the racks, the
cartridge lifts, two full stacks and every deck part. The movement check covers the blades, the masks, the lifts' carriages and
the head. An earlier layout passed narrower checks although the elevator's post stood inside the fresh stack; a review found it.

Not covered: the fork in its own shoes and pinions, the deck on its own rail, rod and screw, and the fits inside the cartridge
lifts.

## 7. Cost

**Every figure here is an ESTIMATE of 2026-12-11.** Only the four rack combs have a vendor quote behind them. Masks,
cartridges, tax and labor are not included. The estimate is older than the last design changes: it carries an allowance for the
far side guide, a guess for the fork's blades, and nothing for the deck's ribs. The quoted combs had an
earlier shape.

| | Low | Expected | High |
|---|---|---|---|
| As designed | $1,880 | $2,080 | $2,430 |
| With cheaper parts | $1,240 | $1,370 | $1,670 |

The owner's target is about $1,500. The belt towers' lines in the purchase BoM, now parked, add up to
$5,104.23 before shipping and tax ([summary](../BOM_PURCHASE_2026-12-08_summary.csv)).

## 8. Before X1 goes into the machine

1. **The spin coater lid's new hinge must be fitted first.** Today the lid parks inside the storage strip. The same lid gets a
   new pivot and swings to the other side, toward -X (owner, 2026-12-11), so the model leaves the lid out.
2. **Gripper-B needs a trim.** On the lobe beside the fork, the fingers and the saddle are cut back to r 66 from 1.5 under the
   ring's face down. Without it the left blade has only 0.36 to 0.50 of room.
3. **The head needs a keep-out zone** for the rod and its tie. Both stand inside the space the lowered head sweeps.
4. **The deck must stand low while the head visits a cartridge stack:** its datum at h 327.92 or lower, against 339.92 at the
   presentation. Higher up, the deck or a waiting mask comes too close to the head. No mask may leave cassette B's top slot
   during a fresh pick, and the head must not bring a mask to either stack.
5. **The presentation must be taught by jogging.** The frame's numbers come from tape and scan.
6. **The front middle member's height** must be set before the rod's. This tie works with the member's top face between h 330.9
   and 358.8 (now 355); the control box's lift-out needs its underside at h 330.5 or higher.
7. **The prep towers' seats must take the mirrored mask** and its 136.3 wide outline. Masks printed before the change do not
   fit X1.
8. **The fresh pick may lie out of the head's reach.** The head's rearmost axis is 6.5 in from the back members, and Y travels
   200. With the gantry's inner depth as used here (458.79, provisional), the pick at y 96 is at machine Y 197.7. With the
   tape reading at the storage strip (461.80) it is at Y 200.7, past the soft limit, where no teaching can reach. Measure the
   depth, then move the fresh stack or the whole tower at least 3 to the rear, with margin. A head adapter that hangs Gripper-B
   25 further forward (#542, planned) would also give the reach.
9. **The cartridge count waits on #529.** The pitch of 4.762 leaves out the glue under the steel plate. At 0.15 more per
   cartridge the fresh stack holds 40.
10. **The mask must lift off a fresh layer with its tabs on.** The contact outside the stencil grows by 45 %, and the head holds
    the mask with about 7 N at most (an upper bound). Test this with the printed bench kit, before any metal is ordered.
11. **OWED:** the footprint of the spin coater module's adjustable extrusions at its new place, before the rod's foot is fixed.
12. **OWED:** the Z carriage above Gripper-B (#349). It passes the tie's height during a press.

## 9. Still to design

- The axes, pins, drivers and firmware. X1 has four motors (elevator, fork, two cartridge lifts); the belt towers have two.
- The tie on the fresh lift's post, under the head (section 6).
- Where the head camera reads a mask's label (#240). A mask in a rack is covered by the one above, so it must be read on the
  deck. On paper that works: with the head's axis at about X 293, y 210 and at the top of its travel, the camera stands over the
  label about 79 above it, close to its 80 focus. The head's lowest point is then at about h 390, well over the tie (361.35),
  the tower's highest part. Not checked in CAD.
- Whether the two prep towers on the control box lid are still needed. They exist to put a cartridge into a mask before the press
  and to take it out afterward. In the order of the animation, the head does both itself, so they would have no job in normal
  running. That order is not confirmed, so they stay until it is tested.
- A way for the spent stack to find its top: it counts by steps, so an error in the pitch adds up.
- The place of the elevator's motor, its belt and the screw's bearings. The nut's yoke passes the rail and the post at 1.0, with
  no tolerance counted yet.
- What the fork and the deck do after a reset or a power loss in the middle of a pick, and the room that takes in the racks.
- Fasteners, the base frame's mount, cassette B's locating pins, cables, home switches, the pinions' bearings, the fork
  motor's belt, the wire ledges' bond, and the load path of a head crash.
- A priced bill of materials, and the cartridge lifts' own generator and documents.
- Room for more: without the lid's old park, the strip has height for more slots in rack A. Nobody has asked for them.

## 10. Swapping magazines by hand

Each cartridge stack stands in a magazine: a seat ring, three rods and a collar. The magazine stands loose on three legs and
lifts off with its stack inside, 41 cartridges at most. Cassette B lifts out with its 22 masks. Rack A stays in.

![Swapping the cartridge magazines, animated](../../CAD/19_x1_tower/19-00_X1_tower_v01_magazine_swap.gif)

1. **Make room and make it safe.** Send the deck to its lowest position with the fork home, and both lifts' followers to their homes
   (h 128). Each stack then rests on its magazine's seat ring. Park the head away from the tower and switch the motor power off,
   because a hand goes in. The lifts stand on their bottom stops and need no power.
2. **Take the empty fresh magazine out.** Hold it near the top at its right side; there is no room for fingers elsewhere. Lift it
   straight up by 310 and bring it out to the front. Its feet then pass 12 over the gantry's front top member (h 420).
3. **Put the full one in** the same way, upright, and lower it onto its three legs. **Its seat ring must open toward the lift's
   post.** The legs are evenly spaced, so it also sits down turned by a third of a turn and looks right, but then the lift would
   push the magazine up.
4. **Take the full spent magazine out,** held at two opposite sides near the top, also straight up by 310 and out to the front.
   A full magazine weighs about 1.2 kg (ESTIMATE: the cartridges' density is assumed).
5. **Put an empty one in.** It fits only one way round. Never put a filled one in, because the spent lift counts from zero.
6. **Switch the motor power on and home the machine and both lifts.** The fresh lift rises until its stack breaks the light beam at
   h 334.3. That gives the count, and the stack goes on to the pick height, h 342. The spent lift comes up to take its first
   cartridge.

Keep a magazine upright. Only the seat ring carries the stack, and nothing closes the top.

![The same steps as a storyboard](../../CAD/19_x1_tower/19-00_X1_tower_v01_magazine_swap.png)

Cassette B goes the same way, but it needs a lift of 360 to bring its foot over the front top member.

![Cassette B lifts out](../../CAD/19_x1_tower/19-00_X1_tower_v01_cassette_swap.png)

The movement check proves these paths against the tower, the racks and the front members, straight up and with the parts at their
nominal places. Each magazine stands on its legs, so it touches them at the start. The other smallest gaps:

| Moved by hand | Smallest gap |
|---|---|
| Fresh magazine | 2.0 to its own follower, 2.3 to the top mask of cassette B |
| Spent magazine | 0.97 to its own follower at the start, 1.35 to the fresh magazine on the way up |
| Cassette B | 2.0 to the guide rod's tie |

**Not proven:**

- **Room for the hand.** Nobody has tried to reach in and hold a magazine there. The red marks show where the drawing leaves room
  for fingers; there is no handle. Nothing guides the magazine once it is off its legs, so it will probably brush its neighbor.
- **The fresh magazine can go in turned** (step 3). A key or a mark that prevents it is still to be designed.
- **The lift ends at h 432 and the top of a magazine at h 647.** The way past the head's gantry, the tent and its flap is not
  checked.
- **The way out to the front** is checked only in the pictures' frames, not along the whole path.
- **The spent lift has no sensor for its stack's top.** It counts steps. After a swap it must be told that the stack is empty, and
  a cartridge that lands crooked goes unnoticed.
- **What holds cassette B in place** is not designed (locating pins, section 9).

## 11. Files

| File | What it is |
|---|---|
| [`tools/x1_tower_interface.py`](../../tools/x1_tower_interface.py) | every number, with its source; plain Python |
| [`tools/x1_tower_model.py`](../../tools/x1_tower_model.py) | the geometry |
| [`tools/build_x1_tower.py`](../../tools/build_x1_tower.py) | builds the model, checks it and writes the files |
| [`tools/x1_tower_views.py`](../../tools/x1_tower_views.py) | the still pictures of the pick, the mask and the deck, in a FreeCAD GUI run only |
| [`tools/x1_tower_animation.py`](../../tools/x1_tower_animation.py) | the animations, the closeups and the swap storyboards, also in the GUI only. It compares what moves with everything else and stops on an overlap |
| [`tools/check_x1_tower_motion.py`](../../tools/check_x1_tower_motion.py) | the movement checks |
| [`tools/x1_tower_stiffness.py`](../../tools/x1_tower_stiffness.py) | the deck's stiffness |
| [`tools/x1_check/`](../../tools/x1_check/README.md) | the checker and the BoM library for the detailed design, with their data contract and tests; the concept does not use them |
| `CAD/19_x1_tower/19-00_X1_tower_v01*` | their output: the model (`.FCStd`, `_assembly.step`), the mask and the blade carrier as reference shapes (`_ref.step`; this mask has the four tabs, so it is not the mask `tools/build_filter_cartridge.py` writes today), reports and pictures |
| `CAD/19_x1_tower/19-60_Cartridge_lifts_v01_ref.FCStd` | an input: the solids of the two cartridge lifts as designed on 2026-12-11 (the state with one-piece seat rings), for the checks and the pictures. Their generator comes with the detailed design |

```
freecadcmd tools/build_x1_tower.py
freecadcmd tools/check_x1_tower_motion.py
python tools/x1_tower_stiffness.py
```

The pictures need the FreeCAD GUI: run `tools/build_x1_tower.py`, then `tools/x1_tower_animation.py`, each from a macro in
`freecad.exe`.

## Sources

- HIWIN MGN12H, stiffness and ratings: [MGN and MGW catalog](https://damencnc.com/userdata/file/3455-3_HIWIN_MGN_and_MGW_Product_Catalog_2023.pdf).
- LM8LUU, 8 x 15 x 45: [MISUMI linear bushings](https://in.c.misumi-ec.com/book/VONA1_MYT_V/pdf/0018.pdf).
- 1515 extrusion: [MISUMI HFS3](https://mx.misumi-ec.com/es/pdf/fa/2019/2019_US_2876.pdf).
- Friction of ball guides: [THK](https://tech.thk.com/en/products/pdf/en_b00_015.pdf).
- The guide length rule: [igus](https://www.igus.com/info/linear-guides-the-2-1-rule-ca),
  [PBC Linear](https://pbclinear.com/blogs/blog/white-paper-demystifying-the-2-1-ratio).
- Laser cutting limits: SendCutSend on [stainless steel](https://sendcutsend.com/materials/stainless-steel/) and
  [small parts](https://sendcutsend.com/blog/best-practices-for-designing-and-laser-cutting-small-parts/).
