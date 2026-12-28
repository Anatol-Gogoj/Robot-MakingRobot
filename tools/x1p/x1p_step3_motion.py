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
        over=M.ZHome - M.ZLow,
        both=span(s["both"]),
        aOpen=s["aOpen"],
        bOpen=s["bOpen"],
        back=s["aOpen"] - M.SeatHome,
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

- **y** is the distance to the rear from the inner face of the gantry's front lower member. The fork's y is the center of the set on it. Rack B is at the front, so the fork goes in toward smaller y.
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

These are starting values. Each slot height and the handover height are taught on the real tower, and the firmware must keep them in a table. The pitch can still change after the hand tests.

## Take and put back

1. Take from slot n: elevator to the slot's empty height, fork to full depth, elevator %(up).1f up, fork home.
2. Put back into slot n: elevator to the slot's lifted height, fork to full depth, elevator %(up).1f down, fork home.
3. Give the set to the head: deck to the handover height, then the head comes down. The feet and the ring may go down only on a set. Without one, the feet would meet the fork.

## Switches

All switches are closed when things are good or in place. A broken wire then looks like "not in place", and the tower must stop.

| Input | Closed |
|---|---|
| Fork A | y %(aClosed)s |
| Fork B | y %(bClosed)s |
| Elevator home | near h %(zhome).1f; where it clicks is found on the tower |
| Mask sensor | see below |

- **Both fork switches closed = the fork is near home,** y %(both)s. At full depth in rack B only B is closed.
- **Exact home:** move slowly to the rear until A opens, nominal y %(aOpen).1f, then %(back).1f back to the front. B opens about %(later).1f later.
- The spans are for a move to the rear, with the switches as drawn. A lever opens later than it closes, so the other way they differ by about 0.5.
- The switches shift by up to 0.2 in height when they are mounted. Both still close only near home then.

**No switch tells on which side of home the fork stands.** After a power cut with both open, or with only one closed, the firmware does not know where the fork is. It may be in the rack, so the elevator must not move. The fork can always leave the rack at the height at which it went in: move it slowly to the rear until A and B close and A opens. If that does not happen within the stroke of %(stroke).1f and a few mm more, stop and lock the tower. The rear hard stop is behind home, and there only A is closed.

## Mask sensor

A light beam crosses the place of the mask on the fork, outside every opening. Read it only with the fork at home or at full depth; in between, parts of the fork cross the beam.

- The emitter must have its own output, so that the firmware can switch it off. Its receiver gives LOW when the beam is cut.
- **Beam free means "no mask" only after this test:** switch the emitter off, and the input must go to "mask". If it does not, lock the tower.
- Read it before and after every take and every put.

## Rules the firmware must keep

1. The elevator moves only with the fork home, by step count and by both switches. The one exception is the lift or the drop of %(up).1f in a slot, with the fork at full depth by step count and with only switch B closed.
2. The fork moves only at a taught height, and only with the head at Z 0. It never moves farther to the rear than A's opening point.
3. The head comes down over the tower only with the deck at the handover.
4. Any doubt locks all moves of the tower until it is homed: a wrong sensor answer, a switch that does not agree with the count, Stop, a power cut.
5. After a stop with the head down, first lift the head straight up, then move the fork.

## Motors

Axis A is on pins 2, 9 and 12, axis U on pins 37, 41 and 49. The pins of the four inputs and of the emitter are not chosen here: see [`PIN_MAP.md`](../wiring/PIN_MAP.md). Directions are found on the tower.

## Places

The same tower stands first beside today's lid and later at its final place. Only the base slides along X. The handover is at X %(xFirst).2f first and at X %(xFinal).2f later, so X must be one number in the firmware.

## What these numbers still wait for

| Number in `x1p_step3_inputs.py` | Now | What settles it |
|---|---|---|
%(waits)s
"""
