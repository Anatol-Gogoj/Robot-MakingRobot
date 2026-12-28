# X1P step 3: how the motor tower moves

For the firmware. `tools/x1p/build_x1p_step3.py` writes this page from the model, so do not edit it. All numbers are from the drawing: **nothing was built or measured yet.** Lengths in mm.

The tower has two motors and one rack. Rack B holds 16 complete sets: a mask with its cartridge in it. The elevator (axis A) carries a deck, and the fork (axis U) slides on the deck. The fork brings one set to the handover, and the head takes it there.

- **y** is the distance to the rear from the inner face of the gantry's front lower member. The fork's y is the center of the set on it. Rack B is at the front, so the fork goes in toward smaller y.
- **h** is the height over the bench. The elevator's h is the fork's underside.

## Fork, axis U

| What | Value |
|---|---|
| Motor pulley, wheel on the pinion | 16 and 32 teeth |
| Pinion's pitch radius | 10.0 |
| Way per motor turn | 31.416 |
| Steps per mm at 1/8 step | 50.93 |
| Full depth in rack B | y 74.5 |
| Home and handover, the same place | y 208.6 |
| Stroke | 134.1 |
| Hard stop at the front | y 74.0 |
| Hard stop at the rear | y 311.9, far past home |

## Elevator, axis A

| What | Value |
|---|---|
| Screw, belt | Tr8x2, one start; belt 1:1 |
| Way per motor turn | 2.0 |
| Steps per mm at 1/4 step | 400 |
| Slot n, fork going in empty or coming out empty | h 78.1 + 16.0 (n - 1) |
| Slot n, fork with the set lifted | 5.7 higher |
| Handover | h 327.85, for the head's ring face at h 338.5 |
| Home | h 76.6, 1.5 under slot 1 and 2.0 over the lower hard stop |
| Hard stops | h 74.6 and 330.3 |

| Slot | h, fork empty | h, set lifted |
|---|---|---|
| 1 | 78.1 | 83.8 |
| 2 | 94.1 | 99.8 |
| 3 | 110.1 | 115.8 |
| 4 | 126.1 | 131.8 |
| 5 | 142.1 | 147.8 |
| 6 | 158.1 | 163.8 |
| 7 | 174.1 | 179.8 |
| 8 | 190.1 | 195.8 |
| 9 | 206.1 | 211.8 |
| 10 | 222.1 | 227.8 |
| 11 | 238.1 | 243.8 |
| 12 | 254.1 | 259.8 |
| 13 | 270.1 | 275.8 |
| 14 | 286.1 | 291.8 |
| 15 | 302.1 | 307.8 |
| 16 | 318.1 | 323.8 |

These are starting values. Each slot height and the handover height are taught on the real tower, and the firmware must keep them in a table. The pitch can still change after the hand tests.

## Take and put back

1. Take from slot n: elevator to the slot's empty height, fork to full depth, elevator 5.7 up, fork home.
2. Put back into slot n: elevator to the slot's lifted height, fork to full depth, elevator 5.7 down, fork home.
3. Give the set to the head: deck to the handover height, then the head comes down. The feet and the ring may go down only on a set. Without one, the feet would meet the fork.

## Switches

All switches are closed when things are good or in place. A broken wire then looks like "not in place", and the tower must stop.

| Input | Closed |
|---|---|
| Fork A | y 175.7 to 181.0, 207.0 to 210.6, 309.8 to 311.9 |
| Fork B | y 74.0 to 78.2, 104.2 to 107.8, 207.0 to 211.6 |
| Elevator home | near h 76.6; where it clicks is found on the tower |
| Mask sensor | see below |

- **Both fork switches closed = the fork is near home,** y 207.0 to 210.6. At full depth in rack B only B is closed.
- **Exact home:** move slowly to the rear until A opens, nominal y 210.6, then 2.0 back to the front. B opens about 1.0 later.
- The spans are for a move to the rear, with the switches as drawn. A lever opens later than it closes, so the other way they differ by about 0.5.
- The switches shift by up to 0.2 in height when they are mounted. Both still close only near home then.

**No switch tells on which side of home the fork stands.** After a power cut with both open, or with only one closed, the firmware does not know where the fork is. It may be in the rack, so the elevator must not move. The fork can always leave the rack at the height at which it went in: move it slowly to the rear until A and B close and A opens. If that does not happen within the stroke of 134.1 and a few mm more, stop and lock the tower. The rear hard stop is behind home, and there only A is closed.

## Mask sensor

A light beam crosses the place of the mask on the fork, outside every opening. Read it only with the fork at home or at full depth; in between, parts of the fork cross the beam.

- The emitter must have its own output, so that the firmware can switch it off. Its receiver gives LOW when the beam is cut.
- **Beam free means "no mask" only after this test:** switch the emitter off, and the input must go to "mask". If it does not, lock the tower.
- Read it before and after every take and every put.

## Rules the firmware must keep

1. The elevator moves only with the fork home, by step count and by both switches. The one exception is the lift or the drop of 5.7 in a slot, with the fork at full depth by step count and with only switch B closed.
2. The fork moves only at a taught height, and only with the head at Z 0. It never moves farther to the rear than A's opening point.
3. The head comes down over the tower only with the deck at the handover.
4. Any doubt locks all moves of the tower until it is homed: a wrong sensor answer, a switch that does not agree with the count, Stop, a power cut.
5. After a stop with the head down, first lift the head straight up, then move the fork.

## Motors

Axis A is on pins 2, 9 and 12, axis U on pins 37, 41 and 49. The pins of the four inputs and of the emitter are not chosen here: see [`PIN_MAP.md`](../wiring/PIN_MAP.md). Directions are found on the tower.

## Places

The same tower stands first beside today's lid and later at its final place. Only the base slides along X. The handover is at X 505.78 first and at X 330.78 later, so X must be one number in the firmware.

## What these numbers still wait for

| Number in `x1p_step3_inputs.py` | Now | What settles it |
|---|---|---|
| RingFace | 338.5 | height of the head's ring face at the handover, taped on the machine |
| Pitch | 16 | step 2 tests C, E and F together |
| PutBack | 0.2 | step 2 test F: height spread of cassette B after lift-out |
| CombLine | 0.1 | step 2 test E and the first three teeth |
| TiltRight | 0 | step 2 test C: drop of the right rail's front tip in rack B |
