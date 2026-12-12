# X1: the forklift storage tower (concept)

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
| Capacity | 39 masks at a pitch of 11.7: cassette B 22 (front, lifts out), rack A 17 (rear); 41 cartridges per stack |
| Mask | one print without supports: today's mask plus four tabs, one hole, one slot and four notches |
| Presentation to the head | mask axis X 330.78, y 205.6; mask bottom at h 343.05 |
| Checks | @CHECKS@ (section 6) |
| Cost | ESTIMATE: about $2,080 as designed, about $1,370 with cheaper parts (section 7) |

Lengths are in mm. X is machine X, y runs from the inner face of the gantry's front lower member toward the rear, and h is
the height above the bench. In the mask's own frame, z 0 is the stencil's bottom face.

![Pick from cassette B](../../CAD/19_x1_tower/19-00_X1_tower_v01_storyboard_B.png)

## 1. How a mask moves

1. The deck stops with the fork's nubs 1.45 under the tabs of the chosen mask.
2. The fork slides in: 131.1 into cassette B, or 135.4 into rack A. Each blade has one seat per rack, 29.6 apart.
3. The deck rises 4.3. The nubs enter the mask's hole and slot, and the mask rises 1.85 off its rack.
4. The fork slides out, and the deck carries the mask up to the head.

Putting a mask back runs the same steps in reverse. The deck moves vertically only with the fork at home. A mask goes back
to the rack whose seat it lies on. The pick from rack A is in
[its own storyboard](../../CAD/19_x1_tower/19-00_X1_tower_v01_storyboard_A.png).

## 2. The mask

![The mask](../../CAD/19_x1_tower/19-00_X1_tower_v01_mask.png)

- **Tabs.** Four tabs run from z 0 to the frame's top at 3.534. They stand on the print bed as the ears do, so they need no
  supports. On the left they leave room for the lead-in fingers of the head's ring.
- **On the fork.** The tabs lie on the flat tops of both blades. The hole in the left front tab sets x and y, and the slot
  in the left rear tab sets the rotation. Each has 0.15 of clearance per side. Only the left blade has nubs.
- **In the rack.** The notches stand over pins 0.4 tall, with a play of 0.4 in y and 0.3 in x to each side.
- **Finding the nubs.** The chamfered hole and slot catch a mask that is up to 0.65 off in x and 0.85 in y. The expected
  error is about 0.49 and 0.56 (root sum of squares), but the worst case is about 1.2. A test print must confirm it.
- **What does not change,** checked by volume: the stencil, the balls, the magnets and their bosses, and the face that the
  head's ejector feet land on.
- **Contact with the film.** The tabs touch the layer at z 0 out to r 78.75 at four corners; today the label ear reaches
  r 72.77. The contact outside the stencil grows from 2303 to 3334 mm2. The owner accepted this on 2026-12-11.
- **Hand.** The mask frame is mirrored left-right so that its ears meet Gripper-B's lobes with the label in front (#530). The
  real stencil is not mirrored. Until #530 is on `main`, `tools/x1_tower_model.py` mirrors the whole mask itself, so the
  pictures also show the stencil's openings mirrored. Afterward it uses the generator's mask as it is.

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
  or 33. All are in the check report.
- **Ledge.** A .025 in stainless wire bonded along each blade holds its tail down in the shoes.

## 4. The elevator's deck

![The deck](../../CAD/19_x1_tower/19-00_X1_tower_v01_deck.png)

- A Tr8x2 lead screw, an MGN12H rail and a 1515 post stand on the right.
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
| The same at mid travel, the worst height | 0.02 to 0.03 | 0.30 to 0.46 |
| The 8 mm rod without a tie | 0.03 to 0.07 | 0.52 to 1.18 |
| A 12 mm rod without a tie | 0.03 to 0.05 | 0.40 to 0.77 |

- Without a tie the rod leans on its foot alone. The model takes that foot as rigid, but the base rail under it would twist,
  so the real movement would be larger.
- An earlier, wide gusset (X 155 to 255) was dropped. It stood in the way of the syringe swap, a cable bundle, the press
  path, and the lift-out of the basin and lid. The narrow tie starts at X 241.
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
at a pitch of 10.7 hold 43 masks. The masks would not change.

## 6. Checks

| Report | What it checks |
|---|---|
| [`19-00_X1_tower_v01_checks.txt`](../../CAD/19_x1_tower/19-00_X1_tower_v01_checks.txt) | the model's solids at fixed positions |
| [`19-00_X1_tower_v01_motion_checks.txt`](../../CAD/19_x1_tower/19-00_X1_tower_v01_motion_checks.txt) | the gaps along each whole movement, at 6 of the 39 slots, plus the deck's travel, the head coming down and cassette B lifting out |

The rule for a mask is 2.0 to everything by the drawing, and 1.0 with every tolerance against it. The fits between the head
and the tabs, the strip's edge and the cartridge lifts' leftmost plate are exceptions. The reports mark what the concept does
not meet yet as OPEN, and fail on anything else:

| OPEN | What the checks found |
|---|---|
| Elevator's post and the fresh cartridges | the post stands inside the stack (1983 mm3 with a full stack) and cuts its collar |
| Lead screw's nut and the spent cartridges | the nut and its yoke pass through a full stack (129 and 161 mm3) |
| Lead screw's nut and its coupling | they meet at the two lowest slots; at the lowest, the deck's right side frame meets the coupling too |
| A rack's lifted top mask and its top tie | 1.02, needs 2.0, in both racks |
| The blades' wire ledges and the combs | 0.84, needs 1.0 |
| Press sites toward rack A | 64.5 off the chuck's axis, 67.5 wanted (below) |

**So the elevator cannot stay where it is drawn.** The study's own reports passed because they never compared the fixed parts
with each other, the deck's guided parts with the cartridge stacks, or the blades with the whole combs. The planned fixes: the
post moves clear between the two stacks, the screw moves toward the front with its nut at the top of the bracket, the racks'
ties go up, and the wire gets thinner.

| Gap | By the drawing | With the head 1 mm and 2 deg off |
|---|---|---|
| Ring's fingers and saddles to the tabs (a fit) | 4.60 | 1.30 |
| Head's legs to the tabs (a fit, the smallest gap at the head) | 1.25 | 1.25 |
| Ring's fingers and saddles to the left blade | 2.97 | 1.90 |
| Ring's fingers to the parked lid | 5.95 | 5.94 |
| Head's low parts to a full spent stack | 8.84 | 8.84 |
| Mask to the strip's left edge | 0.19 | |
| Mask to the cartridge lifts' leftmost plate, which must stay below the masks | 1.82 | |

**Press sites.** The head comes straight down over a site on the chuck, so its whole height passes whatever stands beside it.
The chuck's planned axis is X 116, y 251, and its top is at h 227.7 in the machine scan. With 2 of margin, the head can
press this far from that axis:

| What stands there | Least reach | Direction (0 right, 90 rear, -90 front) |
|---|---|---|
| **Rack A with all 17 slots** | **64.5** | 24 deg; under 67.5 from 12 to 36 deg |
| Rack A with 16 or 15 slots, 38 or 37 masks in all | 64.5 | 24 deg |
| Rack A with 14 slots, 36 masks in all | 73.4 | 24 deg |
| Rod and tie | 70.2 | -36 deg |
| Cassette B | 115 | -48 deg |
| Elevator's post; the deck parked low | over 120 | |

The owner wants a 210 mm substrate stamped, so sites must reach 67.5 in every direction. As drawn, only 14 slots in rack A
allow that, which leaves 36 masks. The owner accepts 39; fewer is the owner's decision and still **open**. Moving rack A about
13 toward the rear is the planned way to keep all 39, not checked yet. The deck must stand low during a press.

Not covered: the fork in its own shoes and pinions, the deck on its own rail, rod and screw, and the cartridge lifts' real
parts (simple solids stand in for their rods, stacks and collar).

## 7. Cost

**Every figure here is an ESTIMATE of 2026-12-11.** Only the four rack combs have a vendor quote behind them. Masks,
cartridges, tax and labor are not included. The estimate is older than the last design changes: it carries an allowance for the
far side guide, a guess for the fork's blades, and nothing for the deck's ribs.

| | Low | Expected | High |
|---|---|---|---|
| As designed | $1,880 | $2,080 | $2,430 |
| With cheaper parts | $1,240 | $1,370 | $1,670 |

The owner's target is about $1,500. The belt towers' purchase BoM asks $5,089.57 before shipping and tax
([summary](../BOM_PURCHASE_2026-12-08_summary.csv)).

## 8. Before X1 goes into the machine

1. **The spin coater lid in use today must come out first.** It parks inside the storage strip. Remove it, or fit the planned
   lid.
2. **Gripper-B needs a trim.** On the lobe beside the fork, the fingers and the saddle are cut back to r 66 from 1.5 under the
   ring's face down. Without it the left blade has only 0.36 to 0.50 of room.
3. **The head needs a keep-out zone** for the rod and its tie. Both stand inside the space the lowered head sweeps.
4. **The presentation must be taught by jogging.** The frame's numbers come from tape and scan.
5. **The front middle member's height** must be set before the rod's. This tie works with the member's top face between h 328.9
   and 358.8 (now 355); the control box's lift-out needs its underside at h 330.5 or higher.
6. **The prep towers' seats must take the mirrored mask** and its 136.3 wide outline. Masks printed before the change do not
   fit X1.
7. **OWED:** the footprint of the spin coater module's adjustable extrusions at its new place, before the rod's foot is fixed.
8. **OWED:** the Z carriage above Gripper-B (#349). It passes the tie's height during a press.

## 9. Still to design

- The axes, pins, drivers and firmware. X1 has four motors (elevator, fork, two cartridge lifts); the belt towers have two.
- The OPEN clashes and gaps of section 6.
- Fasteners, the base frame's mount, cassette B's locating pins, cables, home switches, the pinions' bearings, the fork
  motor's belt, the wire ledges' bond, and the load path of a head crash.
- The cartridge lifts as real parts, and a priced bill of materials.

## 10. Files

| File | What it is |
|---|---|
| [`tools/x1_tower_interface.py`](../../tools/x1_tower_interface.py) | every number, with its source; plain Python |
| [`tools/x1_tower_model.py`](../../tools/x1_tower_model.py) | the geometry |
| [`tools/build_x1_tower.py`](../../tools/build_x1_tower.py) | builds the model, checks it and writes the files |
| [`tools/x1_tower_views.py`](../../tools/x1_tower_views.py) | the pictures, in a FreeCAD GUI run only |
| [`tools/check_x1_tower_motion.py`](../../tools/check_x1_tower_motion.py) | the movement checks |
| [`tools/x1_tower_stiffness.py`](../../tools/x1_tower_stiffness.py) | the deck's stiffness |
| [`tools/x1_check/`](../../tools/x1_check/README.md) | the checker and the BoM library for the detailed design, with their data contract and tests; the concept does not use them |
| `CAD/19_x1_tower/19-00_X1_tower_v01*` | their output: the model (`.FCStd`, `_assembly.step`), the mask and the blade carrier as reference shapes (`_ref.step`; this mask has the four tabs, so it is not the mask `tools/build_filter_cartridge.py` writes today), reports and pictures |

```
freecadcmd tools/build_x1_tower.py
freecadcmd tools/check_x1_tower_motion.py
python tools/x1_tower_stiffness.py
```

The pictures need the FreeCAD GUI: run `tools/build_x1_tower.py` from a macro in `freecad.exe`.

## Sources

- HIWIN MGN12H, stiffness and ratings: [MGN and MGW catalog](https://damencnc.com/userdata/file/3455-3_HIWIN_MGN_and_MGW_Product_Catalog_2023.pdf).
- LM8LUU, 8 x 15 x 45: [MISUMI linear bushings](https://in.c.misumi-ec.com/book/VONA1_MYT_V/pdf/0018.pdf).
- 1515 extrusion: [MISUMI HFS3](https://mx.misumi-ec.com/es/pdf/fa/2019/2019_US_2876.pdf).
- Friction of ball guides: [THK](https://tech.thk.com/en/products/pdf/en_b00_015.pdf).
- The guide length rule: [igus](https://www.igus.com/info/linear-guides-the-2-1-rule-ca),
  [PBC Linear](https://pbclinear.com/blogs/blog/white-paper-demystifying-the-2-1-ratio).
- Laser cutting limits: SendCutSend on [stainless steel](https://sendcutsend.com/materials/stainless-steel/) and
  [small parts](https://sendcutsend.com/blog/best-practices-for-designing-and-laser-cutting-small-parts/).
