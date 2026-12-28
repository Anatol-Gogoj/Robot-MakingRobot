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

**Fork.** Move slowly to the rear:

1. A and B must both be closed at the same time. If they are when the move starts, go on with 2.
2. A must open, nominal at y 210.6. Keep this point.
3. B must open after A: still closed 0.3 after A opened, and open before 2.5. Nominal is 1.0.
4. Go back to the front, to 2.0 in front of the point where A opened. This is y 208.6. Both must be closed again.

Stop and lock the tower in each of these cases:

- B opens before A, together with A, or not within 2.5 after A
- both stay closed for more than 5 in one go
- both stay open for more than 75 in one go
- 140 in all without an end

These limits find a switch that is stuck closed or a short between the two wires. Either would put home at a wrong place, for example at y 175.7 to 181.0, where A alone closes. They also stop a fork that stood behind home. It may run to its hard stop at the rear before that. By the drawing nothing stands in its way there.

**Elevator,** with the fork at home:

1. If the home switch is closed, move up until it opens. Lock the tower if it is still closed after 5.
2. The switch must be open now. Move down slowly until it closes. This is home, nominal h 76.6. Lock the tower if it does not close within 257.

## Take, put back, give

The fork is at home, the head is at Z 0, and every line must be true before the next one starts.

| | Take from slot n | Put into slot n |
|---|---|---|
| Before | slot n is marked full, sensor free | slot n is marked empty, sensor cut |
| 1 | elevator to the slot's empty height | elevator to the slot's lifted height |
| 2 | fork to full depth, only B closed, sensor free | fork to full depth, only B closed, sensor free |
| 3 | elevator 5.7 up | elevator 5.7 down |
| 4 | fork home, both closed, sensor cut | fork home, both closed, sensor free |
| After | mark slot n empty | mark slot n full |

**Check on every stroke that no step was lost.** The switches are closed over several mm, so "closed" alone does not show it. Store two fork positions when the slots are taught: where B closes on the way in, nominal y 77.8, and where A closes on the way home, nominal y 207.0. If one of them comes more than 1.0 earlier or later on a stroke, stop before the elevator moves and lock the tower. A fork that is 3 short lifts the mask beside its holes.

**Nothing sees whether a slot is full.** A set that is put into a full slot hits the set in it. So the firmware must keep a table of the full slots that lasts through a power cut, and a person confirms it after each loading by hand.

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
| Z | 56.1 when the ring touches the mask, 58.2 when the mask has pushed the ring all the way up |

The Z values come from a scan of the machine that no tape has confirmed. A Gripper-B build stops at Z 40 today (#222), so it does not reach the handover before that limit is raised.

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
2. The fork moves only with the head at Z 0 and the elevator at a slot's empty or lifted height. It never leaves home at the handover height: a set going in there hits the rack's top. Homing is the one exception, and only after a person has looked: see "After a Stop or a power cut".
3. The fork never goes farther to the rear than A's opening point, except while it is homed.
4. The head comes down over the tower only with the fork home and the deck at the handover. The tower stands still until the head is back at Z 0.
5. Any doubt locks all moves of the tower: a wrong sensor answer, a switch that does not agree with the count, a slot marked wrongly, a power cut.
6. A lock ends only when a person has looked and the tower was homed, as after a power cut. `M18` and `M84` let the motors go, so they count as a power cut too.

## After a Stop or a power cut

First lift the head straight up to Z 0.

**The firmware does not see an E-stop today,** because the pin that would tell it (43) is not wired. It goes on with its old counts, and no switch shows that the elevator stands at another height. The fork would then go into the combs. So after every E-stop reset the board before anything else moves, until that pin is wired and tested.

- **After a Stop that keeps the motor power on and the counts right,** the fork may go home only from a slot's empty or lifted height. If the stop came during the lift, first finish the lift, or go back down.
- **After an E-stop, a power cut or a reset** the firmware knows neither the height nor the fork's place. By calculation the elevator keeps its height, because its screw does not turn by itself. A person must look before anything moves:
  - The fork is out of the rack: home the tower. If it stands behind home, first push it by hand to the front until it is just in front of home.
  - The fork is in the rack and free of the mask, or it has lifted the set clear of the comb's pins: home the tower. The fork then leaves at the height it has.
  - The fork is in the rack and somewhere between: **do not home.** Its pegs are in the mask while the comb still holds the mask. Jog the elevator down in steps of 0.5, 6 at most in all, until the set stands on the comb and the pegs are out. Then home the tower. This jog is the only move of the elevator that is allowed before it is homed.
  - A set is on the fork: after homing the sensor is cut. The person says which slot it came from, or takes it off by hand.
- Then the person confirms the table of full slots.

## Pins

Axis A is on pins 2, 9 and 12, axis U on pins 37, 41 and 49. The pins of the four inputs and of the emitter are not chosen here. Directions are found on the tower.

## What these numbers still wait for

| Number in `x1p_step3_inputs.py` | Now | What settles it |
|---|---|---|
| RingFace | 338.5 | height of the head's ring face at the handover, taped on the machine |
| Pitch | 16 | step 2 tests C, E and F together |
| PutBack | 0.2 | step 2 test F: height spread of cassette B after lift-out |
| CombLine | 0.1 | step 2 test E and the first three teeth |
| TiltRight | 0 | step 2 test C: drop of the right rail's front tip in rack B |
