# X1P: the printable forklift storage tower

**X1P is the plan for storage since 2026-12-25 ([ADR-0046](../adr/0046-x1p-printable-forklift-tower-replaces-x1.md)).** It is a prototype in the making, not a working tower. The first test pieces were printed and set the fits. Most parts of the hand-moved prototype are printed, but not put together. No test of it has been run, no mask has been tested on it, and it has no motor.

X1P will store 32 bare masks in two racks and hand them to the head one at a time. It works like a small forklift: a fork slides under a mask, the deck rises a few millimeters and lifts the mask off its rack, the fork draws it out, and the deck carries it up to the head. Fresh and spent cartridges will stand in two stacks beside the racks.

All sizes are in mm. X is machine X, y runs from the front to the rear.

![The hand-moved prototype, step 2](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_overall.png)

The picture shows the model of the prototype. Blue is masks. They carry a stand-in stencil, and none is printed for X1P yet. The draw latch is drawn as plain blocks.

| | |
|---|---|
| Files | [`CAD/19_x1p_tower/`](../../CAD/19_x1p_tower/) |
| How to build and test the prototype | [`X1P_STEP2_ASSEMBLY.md`](X1P_STEP2_ASSEMBLY.md) |
| Scripts | [`tools/x1p/`](../../tools/x1p/) |
| The concept it replaces | [`X1_TOWER.md`](X1_TOWER.md) |

## Why it replaces X1

[X1](X1_TOWER.md) and X1P work the same way. X1 holds 39 masks, but its fork is two thin steel blades and its racks are steel combs, all laser cut by a vendor. X1P uses only 3D prints, acrylic cut on the lab's own laser, and catalog parts. A worn or broken part can be made again in the lab. The change costs 7 masks: the printed fork is taller than the steel blades, it passes over the highest points of the masks, and prints need more tolerance. So the racks need a pitch of 16.0, where X1 has 11.7.

The owner chose this design on 2026-12-16 and made it the public plan on 2026-12-25.

## How it is built

- **Fork.** Two printed rails, 5.2 tall, joined by two thin link bars, so they move as one part. The left rail has a rack on its side and a groove on its underside. The right rail has four round nubs that hold the mask.
- **Deck.** One print. The rib on its left lane sits in the groove and guides the fork. The right lane only carries the other rail. Bent spring wires press the left rail down.
- **Drive.** Two printed pinions turn on fixed screws, on two bearings each, and a closed belt keeps them in step. In the prototype they are pushed by hand. An idler sits where the motor will be.
- **Racks.** Rack B in front and rack A behind, 16 masks each (three each in the prototype). Each rack is two acrylic combs. The mask rests on their teeth, and small bumps hold it in place. Rack B is a cassette that lifts out by hand. Two pins locate it, and a bought draw latch pulls it down onto three pads.
- **Mask.** X1's mask with its four tabs, plus four holes for the fork's nubs. Two of the holes locate the mask, and two wider ones let the unused nubs through.

![The deck and the fork](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_deck_and_fork.png)

![The prototype from its left side: rack A on the left, rack B on the right](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_side.png)

## The steps

| Step | What it is |
|---|---|
| 1 | small test pieces that settle the fits |
| 2 | a prototype moved by hand: the full deck and fork, three slots in each rack, on a base plate on the bench. A printed screw lifts the deck |
| 3 | the powered tower: motors, elevator, switches, 32 slots and the cartridge lifts. It gets its own pull request |

## What is real

State on 2026-12-26.

| State | What |
|---|---|
| Printed and tried | the step 1 test pieces in PLA, and the groove gauge 19-90 and one fit block 19-86 also in PET-CF. They set the fits. The hold-down wires and the link plate of step 1 were not fitted, and the row of insert holes in the fit block was not tried |
| Tried, one step 2 fit | the PET-CF fork rail slides well on the printed deck's rib (by feel, with a little wobble) |
| Printed, not put together | the step 2 parts in PLA and PET-CF, except those in the next row |
| Released, not made yet | the deck 19-91 v03 is not printed, and the acrylic sheet 19-69 is not cut. The sheet holds the base plate and the racks' combs. An earlier deck, v02, was printed, but no insert goes into its pinion pockets |
| Not run | all step 2 tests, A to I |
| Not printed, not tested | masks on the fork or in a rack |
| Design on paper | step 3. Nothing of it is ordered |

## The fits

Measured in December 2026 on the step 1 test pieces, with the lab's printer and laser:

| Fit | Value | Tried in |
|---|---|---|
| Pocket for one 624ZZ bearing | 13.2 | PLA and PET-CF |
| Pocket for an M2 nut, across flats | 4.3 | PLA and PET-CF |
| Fork rail's groove on the 2.6 rib | 2.65 wide, 2.0 deep | the gauge in PET-CF on a PLA rib |
| Pinion, taken off each tooth flank | 0.05 | PLA |
| Laser kerf in 1/8 in cast acrylic | 0.20, so 0.10 on each side | test sheet 19-87 |
| Laser scale | 0.16 to 0.21 % too small, so files are drawn at 1.0018 | test sheet 19-87 |
| Thickness of the 1/8 in acrylic sheet | 2.87 (2.83 to 2.90 at 13 places) | one sheet |
| Guide rods, 5 mm nominal | 4.96 | the rods in use |

Chosen, not measured:

| Fit | Value | Why |
|---|---|---|
| Hole for an M4 heat-set insert | 5.4 | chosen by the owner. An insert held well in the 5.6 hole of the test lane 19-80, and 5.4 has not been tried |
| Pinion's bore for two bearings | 13.3 | two bearings were very hard to press into 13.1. The test block 19-79 has 13.3 and 13.4 to try |

Another printer, filament, laser or sheet gives other values. Print the test pieces first.

## What is open

- **A carried mask passes too close over the link bars.** The gap is 1.0, and the rule for moving parts is 2.0. This is accepted for step 2, where test C looks for rubbing. Step 3 needs more room there.
- **The right fork rail has no hold-down in step 2.** By calculation its front tip hangs 0.28 low when the fork is fully in rack B, and 0.68 low with a mask on it.
- **32 masks need two taught slots.** By calculation the pitch of 16.0 holds only if the lowest and the highest slot of each rack are taught on the machine and the slots between them are worked out from those two.
- **The mask needs a check on a print.** X1P needs X1's tabs and the four holes. No mask with them is released for printing.
- **The cassette's lock is not settled.** The machine must know that rack B is latched before the fork moves. How it is sensed is not decided, and the firmware has no input for it.
- **The powered tower is not designed in this repo.** Motors, drivers, the mask sensor, the cartridge lifts and the cost are open. The firmware for the elevator and the fork is written and off, with assumed numbers and pins: [`X1P_FIRMWARE.md`](X1P_FIRMWARE.md). Until its switch is on, the `A` and `U` axes in the firmware belong to the parked belt towers and do not fit X1P.

## Checks

| Report | What it checks |
|---|---|
| [`19-61_X1P_step1_v01_checks.txt`](../../CAD/19_x1p_tower/19-61_X1P_step1_v01_checks.txt) | step 1: overlaps, wire forces, sizes of the test pieces |
| [`19-61_X1P_step2_v04_checks.txt`](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_checks.txt) | step 2: gaps of the fork, mask and deck in five positions, the deck lift, and whether every insert and screw can be reached |
| [`19-61_X1P_step2_v04_files_checks.txt`](../../CAD/19_x1p_tower/19-61_X1P_step2_v04_files_checks.txt) | step 2: the print files, the laser sheet and the hardware count |

These reports check the drawing. Only the tests in [`X1P_STEP2_ASSEMBLY.md`](X1P_STEP2_ASSEMBLY.md) can show that the prototype works.
