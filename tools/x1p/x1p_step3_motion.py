# X1P step 3: the text of docs/storage/X1P_STEP3_MOTION.md (issue 637, ADR-0046). build_x1p_step3.py calls Page() after all
# checks have passed and writes the file, so the numbers cannot differ from the drawing. It writes nothing itself.
# ASCII, mm.
import math

import x1p_geom as G
import x1p_step3_inputs as I
import x1p_step3_model as M

P = G.P
MotorTeeth, StepsPerTurn = 16, 200
ForkMicro, ElevatorMicro, ScrewLead = 8, 4, 2.0
# the head, docs/storage/INTERFACE.md: G-code Y runs to the front from the rear, its zero lies at y 293.69. At Z 0 the pad
# is 390.8 over the bench. The ring's face is 3.8 over the pad, or 5.9 when the ring is pushed up
HeadY0, PadAtZ0, RingFree, RingPushed = 293.69, 390.8, 3.8, 5.9


def ForkPerTurn():
    return math.pi * P["m"] * P["N"] * MotorTeeth / P["pulN"]


def Page(switches):
    """switches: the spans in which each switch is closed, from SwitchPlaces() of build_x1p_step3.py"""
    fork = ForkPerTurn()
    forkSteps = StepsPerTurn * ForkMicro / fork
    lift = ScrewLead * M.PulT / M.PulT
    liftSteps = StepsPerTurn * ElevatorMicro / lift
    s = switches
    span = lambda t: "%.1f to %.1f" % t
    # the way before home on which both fork switches are open, the longest piece of it
    shut = sorted(t for t in s["A"] + s["B"] if t[0] < M.SeatHome - 5)
    openWay = max(b[0] - a[1] for a, b in zip(shut, shut[1:] + [s["both"]]))
    rows = "\n".join("| %d | %.1f | %.1f |" % (n, M.ZIn(n), M.ZUp(n)) for n in range(1, M.Slots + 1))
    waits = "\n".join(
        "| %s | %s | %s |" % (n, ("%g" % I.Get(n)), I.Inputs[n]["settles"])
        for n in ("RingFace", "Pitch", "PutBack", "CombLine", "TiltRight")
    )
    v = dict(
        full=M.SeatB,
        home=M.SeatHome,
        stroke=M.SeatHome - M.SeatB,
        stopB=M.StopB,
        stopRear=M.StopRear,
        fork=fork,
        forkSteps=forkSteps,
        forkMicro=ForkMicro,
        motorTeeth=MotorTeeth,
        wheelTeeth=P["pulN"],
        pitchR=P["m"] * P["N"] / 2,
        lift=lift,
        liftSteps=liftSteps,
        liftMicro=ElevatorMicro,
        first=M.ZIn(1),
        pitch=M.Pitch,
        up=M.Lift,
        last=M.ZUp(M.Slots),
        slots=M.Slots,
        hand=M.ZHand,
        ring=I.Get("RingFace"),
        zhome=M.ZHome,
        zlow=M.ZLow,
        zhigh=M.ZHigh,
        under=M.ZIn(1) - M.ZHome,
        openWay=openWay,
        openLimit=5 * math.ceil((openWay + 3) / 5),
        search=5 * math.ceil((s["bOpen"] - M.StopB) / 5),
        fall=math.ceil(M.ZHigh - M.ZLow) + 1,
        homeShut=s["homeShut"],
        homeOpen=s["homeOpen"],
        headY=HeadY0 - M.SeatHome,
        headZ=PadAtZ0 + RingFree - I.Get("RingFace"),
        headZPushed=PadAtZ0 + RingPushed - I.Get("RingFace"),
        between=M.Slots - 1,
        over=M.ZHome - M.ZLow,
        both=span(s["both"]),
        aOpen=s["aOpen"],
        bOpen=s["bOpen"],
        back=s["aOpen"] - M.SeatHome,
        aFalse=span(s["A"][0]),
        bInto=s["bInto"],
        aBack=s["aBack"],
        jog=math.ceil(M.Lift),
        later=s["bOpen"] - s["aOpen"],
        aClosed=", ".join(span(t) for t in s["A"]),
        bClosed=", ".join(span(t) for t in s["B"]),
        rows=rows,
        waits=waits,
        xFirst=M.Xc + M.Places["first"],
        xFinal=M.Xc + M.Places["final"],
    )
    return Text % v


Text = """# X1P step 3: how the motor tower moves

For the firmware. `tools/x1p/build_x1p_step3.py` writes this page from the model, so do not edit it. All numbers are from the drawing: **nothing was built or measured yet.** Lengths in mm.

The tower has two motors and one rack. Rack B holds %(slots)d complete sets: a mask with its cartridge in it. The elevator (axis A) carries a deck, and the fork (axis U) slides on the deck. The fork brings one set to the handover, and the head takes it there.

- **y** is the distance to the rear from the inner face of the gantry's front lower member. The fork's y is the center of the set on it. Rack B is at the front, so the fork goes in toward smaller y. **This y is not G-code Y**, which runs the other way.
- **h** is the height over the bench. The elevator's h is the fork's underside.

## Fork, axis U

| What | Value |
|---|---|
| Motor pulley, wheel on the pinion | %(motorTeeth)d and %(wheelTeeth)d teeth |
| Pinion's pitch radius | %(pitchR).1f |
| Way per motor turn | %(fork).3f |
| Steps per mm at 1/%(forkMicro)d step | %(forkSteps).2f |
| Full depth in rack B | y %(full).1f |
| Home and handover, the same place | y %(home).1f |
| Stroke | %(stroke).1f |
| Hard stop at the front | y %(stopB).1f |
| Hard stop at the rear | y %(stopRear).1f, far past home |

## Elevator, axis A

| What | Value |
|---|---|
| Screw, belt | Tr8x2, one start; belt 1:1 |
| Way per motor turn | %(lift).1f |
| Steps per mm at 1/%(liftMicro)d step | %(liftSteps).0f |
| Slot n, fork going in empty or coming out empty | h %(first).1f + %(pitch).1f (n - 1) |
| Slot n, fork with the set lifted | %(up).1f higher |
| Handover | h %(hand).2f, for the head's ring face at h %(ring).1f |
| Home | h %(zhome).1f, %(under).1f under slot 1 and %(over).1f over the lower hard stop |
| Hard stops | h %(zlow).1f and %(zhigh).1f |

| Slot | h, fork empty | h, set lifted |
|---|---|---|
%(rows)s

These are starting values. Three heights are taught on the real tower: slot 1, slot %(slots)d and the handover. The firmware works out the slots between: h(n) = h(1) + (n - 1) (h(%(slots)d) - h(1)) / %(between)d. The pitch can still change after the hand tests.

## The other documents still describe the belt towers

[`REFERENCE.md`](../firmware/REFERENCE.md) and [`PIN_MAP.md`](../wiring/PIN_MAP.md) have the parked belt towers on the axes A and U: 666.667 steps per mm, both at 1/4 step, both homing to their upper end. For this tower the numbers on this page count instead: A at 1/%(liftMicro)d step, homing **downward**; U at 1/%(forkMicro)d step, homing as described below.

**No speed is chosen yet.** The belt towers' feeds do not fit: 1200 mm/min would turn this screw at 600 turns per minute. Start slowly on the bench and home at the slowest speed.

The motors are 17HS08-1004S. Their limit is 1.0 A per phase, so set the drivers to 1.0 A at most. The upper hard stop is drawn for the force of this motor, about 150 N.

## Switches

All switches are closed when things are good or in place. A broken wire then looks like "not in place", and the tower must stop.

| Input | Closed |
|---|---|
| Fork A | y %(aClosed)s |
| Fork B | y %(bClosed)s |
| Elevator home | from h %(homeShut).1f down to the hard stop. It opens again at h %(homeOpen).1f on the way up |
| Mask sensor | see below |

- **Both fork switches closed = the fork is near home,** y %(both)s. At full depth in rack B only B is closed.
- The fork's spans are for a move to the rear, with the switches as drawn. A lever opens later than it closes, so the other way they differ by about 0.5.
- The switches shift by up to 0.2 when they are mounted. Both fork switches still close together only near home then, and the elevator's home moves by up to 0.2.

## Home

Home the tower at the start of every run. Order: first the head to Z 0, then the fork, then the elevator. **One closed switch does not tell where the fork is.** Both close at other places too, one at a time.

**Fork.** Move slowly to the rear:

1. A and B must both be closed at the same time. If they are when the move starts, go on with 2.
2. A must open, nominal at y %(aOpen).1f. Keep this point.
3. B must open after A: still closed 0.3 after A opened, and open before 2.5. Nominal is %(later).1f.
4. Go back to the front, to %(back).1f in front of the point where A opened. This is y %(home).1f. Both must be closed again.

Stop and lock the tower in each of these cases:

- B opens before A, together with A, or not within 2.5 after A
- both stay closed for more than 5 in one go
- both stay open for more than %(openLimit)d in one go
- %(search)d in all without an end

These limits find a switch that is stuck closed or a short between the two wires. Either would put home at a wrong place, for example at y %(aFalse)s, where A alone closes. They also stop a fork that stood behind home. It may run to its hard stop at the rear before that. By the drawing nothing stands in its way there.

**Elevator,** with the fork at home:

1. If the home switch is closed, move up until it opens. Lock the tower if it is still closed after 5.
2. The switch must be open now. Move down slowly until it closes. This is home, nominal h %(zhome).1f. Lock the tower if it does not close within %(fall)d.

## Take, put back, give

The fork is at home, the head is at Z 0, and every line must be true before the next one starts.

| | Take from slot n | Put into slot n |
|---|---|---|
| Before | slot n is marked full, sensor free | slot n is marked empty, sensor cut |
| 1 | elevator to the slot's empty height | elevator to the slot's lifted height |
| 2 | fork to full depth, only B closed, sensor free | fork to full depth, only B closed, sensor free |
| 3 | elevator %(up).1f up | elevator %(up).1f down |
| 4 | fork home, both closed, sensor cut | fork home, both closed, sensor free |
| After | mark slot n empty | mark slot n full |

**Check on every stroke that no step was lost.** The switches are closed over several mm, so "closed" alone does not show it. Store two fork positions when the slots are taught: where B closes on the way in, nominal y %(bInto).1f, and where A closes on the way home, nominal y %(aBack).1f. If one of them comes more than 1.0 earlier or later on a stroke, stop before the elevator moves and lock the tower. A fork that is 3 short lifts the mask beside its holes.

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
| X | %(xFirst).2f at the first place, %(xFinal).2f at the final place. The same tower stands first beside today's lid and later at its final place, so X must be one number in the firmware |
| Y | %(headY).1f |
| Z | %(headZ).1f when the ring touches the mask, %(headZPushed).1f when the mask has pushed the ring all the way up |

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

1. The elevator moves only with the head at Z 0 and the fork home, by step count and by both switches. The one exception is the lift or the drop of %(up).1f in a slot, with the fork at full depth by step count and with only switch B closed.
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
  - The fork is in the rack and somewhere between: **do not home.** Its pegs are in the mask while the comb still holds the mask. Jog the elevator down in steps of 0.5, %(jog).0f at most in all, until the set stands on the comb and the pegs are out. Then home the tower. This jog is the only move of the elevator that is allowed before it is homed.
  - A set is on the fork: after homing the sensor is cut. The person says which slot it came from, or takes it off by hand.
- Then the person confirms the table of full slots.

## Pins

Axis A is on pins 2, 9 and 12, axis U on pins 37, 41 and 49. The pins of the four inputs and of the emitter are not chosen here. Directions are found on the tower.

## What these numbers still wait for

| Number in `x1p_step3_inputs.py` | Now | What settles it |
|---|---|---|
%(waits)s
"""
