# X1P step 3: how the motor tower moves

For the firmware. `tools/x1p/build_x1p_step3.py` writes this page from the model, so do not edit it. All numbers are from the drawing: **nothing was built or measured yet.** Lengths in mm.

The tower has two motors and one rack. Rack B holds 16 complete sets: a mask with its cartridge in it. The elevator (axis A) carries a deck, and the fork (axis U) slides on the deck. The fork brings one set to the handover, and the head takes it there.

- **y** is the distance to the rear from the inner face of the gantry's front lower member. The fork's y is the center of the set on it. Rack B is at the front, so the fork goes in toward smaller y. **This y is not G-code Y**, which runs the other way.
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

These are starting values. Three heights are taught on the real tower: slot 1, slot 16 and the handover. The firmware works out the slots between: h(n) = h(1) + (n - 1) (h(16) - h(1)) / 15. The pitch can still change after the hand tests.

## The other documents still describe the belt towers

[`REFERENCE.md`](../firmware/REFERENCE.md) and [`PIN_MAP.md`](../wiring/PIN_MAP.md) have the parked belt towers on the axes A and U: 666.667 steps per mm, both at 1/4 step, both homing to their upper end. For this tower the numbers on this page count instead: A at 1/4 step, homing **downward**; U at 1/8 step, homing as described below.

**No speed is chosen yet.** The belt towers' feeds do not fit: 1200 mm/min would turn this screw at 600 turns per minute. Start slowly on the bench and home at the slowest speed.

The motors are 17HS08-1004S. Their limit is 1.0 A per phase, so set the drivers to 1.0 A at most. The upper hard stop is drawn for the force of this motor, about 150 N.

## Switches

All switches are closed when things are good or in place. A broken wire then looks like "not in place", and the tower must stop.

| Input | Closed |
|---|---|
| Fork A | y 175.7 to 181.0, 207.0 to 210.6, 309.8 to 311.9 |
| Fork B | y 74.0 to 78.2, 104.2 to 107.8, 207.0 to 211.6 |
| Elevator home | from h 76.6 down to the hard stop. It opens again at h 76.8 on the way up |
| Mask sensor | see below |

- **Both fork switches closed = the fork is near home,** y 207.0 to 210.6. At full depth in rack B only B is closed.
- The fork's spans are for a move to the rear, with the switches as drawn. A lever opens later than it closes, so the other way they differ by about 0.5.
- The switches shift by up to 0.2 when they are mounted. Both fork switches still close together only near home then, and the elevator's home moves by up to 0.2.

## Home

Home the tower at the start of every run. Order: first the head to Z 0, then the fork, then the elevator. **One closed switch does not tell where the fork is.** Both close at other places too, one at a time.

**Fork.** The firmware never searches for home. It starts only when A and B are both closed and no mask is on the fork. If not, it refuses, and a person pushes the fork home by hand, with the E-stop pressed: see "After a Stop or a power cut". Then move slowly to the rear:

1. A must open within 5, nominal at y 210.6. Keep this point.
2. Go on. B must open after A: still closed 0.3 after A opened, and open before 2.5. Nominal is 1.0.
3. Go back to the front, to 2.0 in front of the point where A opened. This is y 208.6. Both must be closed again.

In every other case stop and lock the tower. Line 2 finds a short between the two wires and a B that is stuck closed. With such a B the home would also start at y 175.7 to 181.0, where A alone closes, and end at a wrong place.

**Elevator,** with the fork at home:

1. If the home switch is closed, move up until it opens. Lock the tower if it is still closed after 5.
2. The switch must be open now. Move down slowly until it closes. This is home, nominal h 76.6. Lock the tower if it does not close within 257.

**Check of the elevator's count.** No other switch sees the elevator. So after each put it goes from its parking height, which the firmware chooses low over the switch, down to the home switch at the homing speed. The count at which the switch closes may differ by 0.2 at most from the count at the last home, because the height chain has no more to give. If it differs more, steps were lost: lock the tower. Compare it with that home and not with the drawn 76.6, so that it does not matter how the switch is mounted.

## Take, put back, give

The fork is at home, the head is at Z 0, and every line must be true before the next one starts.

| | Take from slot n | Put into slot n |
|---|---|---|
| Before | no set is out, sensor free | this set came from slot n since the last tower home, sensor cut |
| 1 | elevator to the slot's empty height | elevator to the slot's lifted height |
| 2 | fork to full depth, only B closed, sensor free | fork to full depth, only B closed, sensor free |
| 3 | elevator 5.7 up | elevator 5.7 down |
| 4 | fork home, both closed, sensor cut | fork home, both closed, sensor free |
| After | the firmware remembers slot n as empty | it forgets slot n, and the elevator goes down to its home switch |

**Check on every stroke that no step was lost.** The switches are closed over several mm, so "closed" alone does not show it. Store two fork positions when the slots are taught: where B closes on the way in, nominal y 77.8, and where A closes on the way home, nominal y 207.0. If one of them comes more than 1.0 earlier or later on a stroke, stop before the elevator moves and lock the tower. A fork that is 3 short lifts the mask beside its holes.

**Nothing sees whether a slot is full.** A set that is put into a full slot hits the set in it. So only one set may be out at a time, and the firmware puts it back only into the slot that it came from. After a reset, a lock or a tower home the firmware knows no such slot. Then a person looks at the slot and at the deck, and the command needs `L1`. After somebody has filled a slot by hand, send `G28 U A`.

**Give the set to the head**

1. The sensor is cut. Elevator to the handover. From here the tower stands still.
2. The head goes to the handover at Z 0, then straight down. It takes the set and goes straight up to Z 0.
3. The sensor must be free now. If it is still cut, the set stayed on the fork: lock.

**Take a set back from the head**

1. The fork is empty and the sensor free. Switch the emitter off and on again: the input must go to "mask" and back to free. Without this a dead emitter looks like a mask in line 3. Elevator to the handover. From here the tower stands still.
2. The head brings the set to the handover at Z 0, then straight down until the set lies on the fork. It lets go and goes straight up to Z 0.
3. The sensor must be cut now. If it is free, the set is still on the head: lock.

The head's feet and its ring may go down here only when there is a set, on the fork or on the head. Without one the feet would meet the fork.

## Where the head goes

All taught in the end. These are the values from the drawings, for the head's vertical axis:

| G-code | Value |
|---|---|
| X | 505.78 at the first place, 330.78 at the final place. The same tower stands first beside today's lid and later at its final place, so X must be one number in the firmware |
| Y | 85.1 |
| Z | 33.5 when the ring touches the mask, 35.6 when the mask has pushed the ring all the way up |

**Teach X and Y before the head goes all the way down.** Its lowest part passes the fork at only 1.5. Stop well above the mask, look from the front and from the side, correct X and Y, and only then go on.

The Z values rest on one number that is calculated and not taped: how high the ring's face hangs at Z 0 (`RingFaceAtZ0`). It lies between 369 and 376, so Z can come out anywhere from 30.5 to 39.6. A Gripper-B build stops at Z 40 today (#222). The head then reaches the handover, in the worst case with only 0.4 left.

## Mask sensor

A light beam crosses the place of the mask on the fork, outside every opening. Read it only with the head at Z 0.

| Fork | Beam free | Beam cut |
|---|---|---|
| at home, at every height | no mask on the fork | a mask on the fork |
| at full depth in rack B | always, with and without a mask. It does not tell whether the slot is full | a fault: lock |
| between them | means nothing | means nothing: the fork itself cuts the beam |

- The emitter must have its own output, so that the firmware can switch it off. Its receiver gives LOW when the beam is cut.
- **Beam free means "no mask" only after this test:** switch the emitter off, and the input must go to "mask". If it does not, lock the tower.

## Rules the firmware must keep

1. The elevator moves only with the head at Z 0 and the fork home, by step count and by both switches. The one exception is the lift or the drop of 5.7 in a slot, with the fork at full depth by step count and with only switch B closed.
2. The fork moves only with the head at Z 0 and the elevator at a slot's empty or lifted height. It never leaves home at the handover height: a set going in there hits the rack's top. Homing is the one exception. It moves the fork at most 7.5 to the rear and back.
3. The fork never goes farther to the rear than A's opening point, except while it is homed.
4. The head comes down over the tower only with the fork home and the deck at the handover. The tower stands still until the head is back at Z 0.
5. Any doubt locks the tower: a wrong sensor answer, a switch that does not agree with the count, a Stop during a tower motion, a power cut. While it is locked, the firmware refuses every `G0` and `G1`, the gantry's too. `G28` of X, Y, Z and B stays allowed.
6. A lock ends only when a person has cleared the fork and the tower was homed with `G28 U A`. `M18` and `M84` let the motors go, so they count as a power cut.

## After a Stop or a power cut

The firmware has no elevator jog before a home, and it does not bring the fork out by itself. A Stop (`M410`) during a tower motion locks the tower too. A person clears it:

1. If the head stands over the tower, bring it away with `G28`. A locked tower allows this, and it does not move the tower. After an E-stop or a power cut, first do rules 10 and 13 of the [run sheet](../bench/RUN_SHEET.md#5-rules-for-all-tasks). This needs the tower's own firmware: after its switch, Z goes back down only 1 there, and 10 in other builds.
2. Press the E-stop and keep it pressed. Turn off the UV lamp and the gas valve as in rule 10.
3. Turn the elevator's screw by hand until the fork is free, and push the fork home. Where to hold the screw is in section 7 of the [guide](X1P_STEP3_ASSEMBLY.md#7-free-the-fork-by-hand).
4. Reset the board, then release the E-stop. Home the machine as in rule 13, and send `G28 U A`.

The commands and all cases will be in `docs/storage/X1P_FIRMWARE.md`, which comes with the firmware.

**E-stop.** The tower firmware refuses every tower motion until pin 43 is wired. Only this pin tells it that motor power was lost.

## Pins

Axis A is on pins 2, 9 and 12, axis U on pins 37, 41 and 49. The pins of the four inputs and of the emitter are not chosen here. Directions are found on the tower.

## What these numbers still wait for

| Number in `x1p_step3_inputs.py` | Now | What settles it |
|---|---|---|
| RingFaceAtZ0 | 372 | height of the head's ring face over the bench at Z 0 with the ring free, taped on the machine |
| RingFace | 338.5 | chosen for the drawing, not a reading: RingFaceAtZ0 shows whether the head reaches it |
| Pitch | 16 | step 2 tests C, E and F together |
| PutBack | 0.2 | step 2 test F: height spread of cassette B after lift-out |
| CombLine | 0.1 | step 2 test E and the first three teeth |
| TiltRight | 0 | step 2 test C: drop of the right rail's front tip in rack B |
