# X1P: firmware of the elevator and the fork

This is the firmware for the powered [X1P storage tower](X1P_TOWER.md) (issue #638). It moves two motors: the elevator (letter `A`) and the fork (letter `U`). It takes a set out of a slot of rack B, brings it up to the head, and puts it back. A *set* is a mask with its cartridge in it.

**It has never run on a board.** The rules were tested on a PC against a simulated tower. Its lock and its rules for the head were also tested on a PC together with the firmware's `G0` and `G28`. The rest of the part that talks to Marlin (pins, planner, homes) was only read and compiled. All numbers are assumed until they are measured on the tower.

**The build switch `RMR_X1P_TOWER` in `Configuration.h` is off.** With it off the firmware is byte for byte the same as without this code. With it on, the belt towers' firmware (`RMR_STORAGE_TOWERS`) goes off, because both use the same axes and pins.

All sizes are in mm. Heights are over the bench.

## The machine, as the firmware sees it

| Part | Letter | Counts | Home |
|---|---|---|---|
| elevator | `A` | the height of the fork's underside, up is + | at the bottom, 76.6 |
| fork | `U` | 0 at home, 134.1 fully inside rack B | on the deck, clear of the rack, set by the edge of switch A |

| Input or output | Pin | Level (assumed) |
|---|---|---|
| elevator's home switch | 15 | LOW = closed = home |
| fork switch A | 57 | LOW = closed |
| fork switch B, on rack B's side | 69 | LOW = closed |
| deck sensor, receiver (open collector) | 58 | LOW = beam cut |
| deck sensor, light | 67 | HIGH = on |

- Pins 67 and 69 are assumed to be plain pins. On a RAMPS shield they carry the parts of a thermistor input. The machine's documents say that no such shield is on the Mega, but nobody has looked at the board yet.
- The switches are closed when the part is there. A broken wire reads "not there".
- **Fork home** is both fork switches closed and the count within 0.5 of 0. **Fork fully in** is only switch B closed and the count within 0.5 of 134.1. Each switch also closes for a stretch in between, so one switch alone says nothing.
- **The deck sensor is tested at every reading that matters.** The firmware puts the light off, waits 10 ms, and the receiver must read "cut". Then it puts the light on, waits 10 ms, and reads again. "Light seen with the light off" is a broken receiver wire. "Cut with the light on" is a set, *or a dead light*. Those two look the same, so the firmware never calls that "empty".

## Commands

| Command | What it does |
|---|---|
| `G28 U A` | homes the fork, then the elevator. Push the fork home by hand first: both its switches must be closed |
| `G28 U`, `G28 A` | one of them. `G28 A` only with the fork homed and home |
| `M760 S<1-16>` | take: the set in that slot goes to the head's handover height |
| `M761 S<1-16>` | put: the set on the deck goes into that slot, and the elevator parks low |
| `M761 S<1-16> L1` | the same without an `M762 E1` before it, for bench runs without the head. Look at the deck first |
| `M762` | the report |
| `M762 E1` | the deck must be empty now. Send it after the head has picked the set up |
| `M762 E0` | a set must lie on the deck now. Send it after the head has put the set back |
| `M762 T1`, `M762 T0` | teach mode on, off: the fork may go in at any height. Only with an empty deck. A reset and a home end it too |
| `G1 A<height> F<mm/min>`, `G1 U<depth> F<mm/min>` | one axis, alone on its line, at a tenth of the full speed at most until the slots are taught, and in teach mode |

A bare `G28` never moves the tower. Every tower command answers `ok` only after its motion has ended. A Stop skips `M760`, `M761`, `M762 E` and `M762 T` that were sent before it. `M762 E`, `M762 T` and `M761 L` take 0 or 1 and nothing else.

A take is: deck empty, elevator to the slot, fork in, lift 5.7, fork back, set on the deck, elevator to the handover, set still there. A put is: set on the deck, elevator to the slot plus 5.7, set still there, fork in, down 5.7, fork back, deck empty, elevator to its parking height. With the assumed speeds each takes about 35 s by calculation.

A cycle in a program looks like this. `<down>` is the head's height at the deck, which is not measured yet:

```gcode
G28 U A             ; at the start of a run
M760 S3
G1 Z0 F3000         ; the head's pushers must be up from here on
G1 X506 Y85 F6000
G1 Z<down> F300     ; the head picks the set up
G1 Z0 F300
M762 E1             ; the deck must be empty now
; ... the press, then the pushers up again ...
G1 X506 Y85 F6000
G1 Z<down> F300     ; the head gives the set back, then the pushers up again
G1 Z0 F300
M762 E0             ; the set must be there now
M761 S3
```

## What it prints

| Line | Meaning |
|---|---|
| `echo:RMR_X1P_OK: take S3` | the take worked. Only this line means it, `ok` does not |
| `echo:Move refused: A not referenced (X1P <why>)` | refused. Nothing moved and nothing changed |
| `echo:Move refused: A not referenced (X1P locked: <why>; look, then G28 U A)` | the tower is locked |
| `echo:RMR_X1P: A=327.850 U=0.000 homed=1 up=1 power=1 home=0 forkA=1 forkB=1 deck=set seen=0 teach=0 lock=none` | the report of `M762` |

**Send `M762` by hand before the first program after each flash.** Without the line `echo:RMR_X1P: ...` the firmware on the board has no X1P tower. Then run no tower program and do not send `G28 U A`: every tower command answers only `Unknown command` and `ok`, no page halts on that, and the head would go down.

In the report, `up` is the head, `power` is pin 43, `home`, `forkA` and `forkB` are the three switches (1 = closed), and `seen` is 1 after an `M762 E1`. `deck=broken` is the receiver's wire.

**A refused command also answers `ok`.** What stops a program is the text `Move refused: A not referenced`, also when the fork is meant. Both control pages halt a program and a run on it, as long as **Wait for ok between lines** is ticked, which is the default. Without it the page has sent the next lines already. The page's own hint beside it speaks of the belt towers (`M758`). It does not apply here: do what the text in the brackets says. `ui/tests/x1p-lock.test.mjs` feeds every line of the firmware to both pages.

## The rules

1. **No tower motion without:** Z homed and at 0.5 or higher up, motor power seen on pin 43, no lock, nothing else moving. A pin 43 that is not wired is "no power".
2. **The elevator moves only with the fork home**, by count and by both switches, before, during and after the move. The one exception is the lift of 5.7 in the rack, with the fork fully in.
3. **The fork goes into the rack only at a slot's height, or 5.7 above it with a set in `M761`.** An empty fork at 5.7 above would run into a set. In teach mode it goes in at any height. At least one fork switch must open within 3 mm of home. From 20 to 10 before the full depth switch B must be open. The right switches must be closed at each end.
4. **Slot heights** come from two taught numbers, slot 1 and slot 16, and a straight line between them. The two must lie 240 +- 1 apart, or the firmware does not compile. Until `RMR_X1P_TAUGHT` is on, `M760` and `M761` are refused.
5. **`M761` is refused until an `M762 E1` has passed since the last `M760`.** A dead light looks like a set for ever. Only this change from "set" to "empty" shows that it lives.
6. **The head over the tower:** right of X 341 the head stays at Z 0.5 or higher up. The one way down is at X 506, Y 85, each +- 1, with the fork home and the elevator at the handover. Down there only Z may move. A `G28 Z` is always allowed. It lifts the head to its switch, **lowers it by 1 and lifts it again**. So more than 2 must be free under the head, or under a set that it holds, at Z 0, everywhere right of X 341. The gap at Z 0 between a held set and the tower's highest part is calculated, not measured: 15 nominal, 12.1 in the worst case (step 7 below). Without the tower the way down is 10: `HOMING_BUMP_MM` in `Configuration_adv.h`. More than 2 does not compile with the tower on. **The head's pushers must be up before the head goes right of X 341, and before each Z home there.** A pusher that is down hangs up to 14.25 lower, which can be more than the gap. The firmware does not check it. In teach mode, and with the fork not home, the head must stay up everywhere: a Stop locks then, and a lock would keep it down.
7. **Before a home:** until X and Z are homed, no move may lower the head. Until Z is homed, X may not move right: nobody knows then how low the head is, and the tower stands on that side. An `M84` that lets Z go counts as not homed. With Gripper-B, X homes only after its switch is checked (`RMR_X_SWITCH_MOVED`).
8. **`M92` must not change `A` or `U`.** Then every tower motion is refused until a reset.

### The lock

A fault stops both axes and locks the tower. Then neither axis is homed, and **every `G0` and `G1` is refused, the gantry's too.** `G28` of X, Y, Z and B still works. Only a full `G28 U A` clears the lock:

1. Read the reason with `M762`.
2. Get the head up and clear, as in the next section.
3. Send `M84 A U`, so that both motors turn by hand. The elevator may then sink by its own weight. Take the set off the deck. If the fork is in the rack, turn the elevator's screw until the fork moves freely. Push the fork home until both its switches are closed.
4. Remove the cause.
5. Send `G28 U A`.

What locks:

- a wrong switch, a wrong sensor reading, a count that does not fit, and an empty slot in a take
- a Stop (`M410`) while a tower command runs, in teach mode, or with the fork not home. A Stop with the tower at rest and the fork home does not lock: no position is lost then, and the head may still have to come up
- a loss of motor power with the tower homed. After it, the way out beside the syringe (gotcha 16) stays open, but only if X was homed since the reset, and only between X 0 and X 341. The motors were dead for some of the counted steps, so the count can be some 20 wrong then. If anyone has pushed an axis by hand, do not use this way: reset the board, and go on as in the next section. With Gripper-B and the syringe at today's place that is only Y to the rear and B up (gotcha 34). A head that stood right of X 341 comes free with `G28 Z` or by hand

A dead light or a broken receiver wire keeps the lock, because the home needs an empty deck. Then only a repair helps, or a reset. A reset forgets everything, the zero of the spin coater too: the tower is then not homed, and not locked.

### The head after a reset or a loss of motor power

**Look at the head first, and follow rule 13 of the [run sheet](../bench/RUN_SHEET.md).** `G28` and `G28 Z` lift the head and do not know what is over it. Left of about X 300 that can be the syringe or its rails.

- **Nothing over the head, by rule 13:** right of X 341 look first that the head's pushers are up (rule 6). Send `G28`, then push the fork home and send `G28 U A`. The Z home searches only 60. If the head is 50 or more below its highest place, turn the Z screw by hand first.
- **Gripper-B left of X 300:** rule 13 holds as it stands. The way out is to the *rear*, by hand, never to the right.
- **Gripper-A left of X 300:** one step of rule 13 is different. After a reset **X to the right is refused**. So send `G28 B`, then Y to the rear. Then take the motor power off, hold the head, and push X to the right by hand until it is clear of the syringe, but not beyond X 341: the tower stands there. Then reset the board, switch the power on and send `G28`.

After a loss of motor power home X, Y, Z and B before the tower. The firmware checks only Z: without it `G28 U A` is refused, because the head is not known to be up. If another one is missing, the gantry's moves answer `Move refused: re-home (G28) after motor power loss`. The pages do not halt a program on that line.

## What it cannot see

- **An elevator that loses steps far from its home switch.** There is no sensor up there. The firmware believes its count. The handover is then at a wrong height, and **the fork can go into the rack at a wrong height and hit a comb or a set**. The take or the put can still say that it worked. So send `G28 U A` at the start of each run. From the parking height it takes about 10 s by calculation.
- **Steps that the fork loses in its last 2 mm on the way home, or in its last 4 mm on the way in.** The switches are closed there already, by the drawing.
- **A set that falls off the fork inside the rack during a put.** The deck is empty at the end, as it should be.
- **A light that dies while a set lies on the deck.** The next test for "empty" finds it, and locks.
- **A slot that is not empty.** `M761` puts the set where it is told. The program must know which slot is free.
- **A set that the head still holds.** An `M760` between `M762 E1` and the return brings a second set up, and the head then comes down on it with its own. A program must give the first set back before the next `M760`.
- **A pusher of the head that is down.** It can hit the tower while the head stands at Z 0 (rule 6).
- **Whether rack B is latched.** No input for it exists.
- **A head that someone pushed along X or Y while those motors were off.** They let go by themselves after 120 s without a move, and the firmware keeps its old count. Send `G28` after pushing the head.

## Homes

- **The fork** starts with both switches closed, which is true only near home. It moves slowly away from rack B until switch A opens, 5 mm at most, and then 2.0 back. That is `U` 0. Switch B opening first, or switch A not opening, locks.
- **The elevator** moves down at 1 mm/s until its switch closes, up until it opens, and down until it closes again. Both closings must lie at the same height within 0.3. A short in the switch's wire on the way down is found by this. From the top the home takes about 4 minutes by calculation.
- **The home switch is only 1.0 above the elevator's lower stop** in the assumed numbers. If the switch never closes, the motor pushes against that stop until the firmware gives up. Send `M410` when you hear that.
- **A fork motor that turns the wrong way is not found by the home.** Both switches look the same from there. Step 2 below finds it.

## The numbers

They stand in one block at the end of `Configuration.h`. Each is assumed. After a change run `python tools/x1p_tower_host_test.py`: it takes its expectations from the block, so it also holds after the teaching. Numbers that do not fit together do not compile.

| Number | Value | How to get it |
|---|---|---|
| slot 1 and slot 16, fork going in | 78.1 and 318.1 | teach them |
| lift | 5.7 | from the drawing |
| handover | 327.85 | from the drawing, then a slow run with the head |
| elevator's home, and its limits | 76.6, and 76.6 to 329.0 | measure |
| elevator's hard stops | 75.6 and 330.3 | measure |
| elevator's parking height | 78.1 | chosen |
| fork's full depth, and its hard stop | 134.1 and 134.6 | measure |
| way back from the edge of switch A to home | 2.0 | teach it |
| switch B is open before the full depth | from 20 to 10 | from the drawing, then watch the report |
| steps per mm | 400 (`A`), 50.93 (`U`) | from the drives, check with a ruler |
| directions | open | step 2 below |
| full speed | 10 mm/s (`A`), 50 mm/s (`U`) | chosen |
| X and Y of the handover | 506 and 85 | from the drawing, then a slow run with the head |

## First motions

A person stands at the E-stop. The tower moves only with Z homed, the head up and pin 43 wired. Steps 1 to 5 need no X home. Steps 6 and 7 need one, so with Gripper-B `RMR_X_SWITCH_MOVED` (Task 21 of the run sheet). Do the steps in this order:

1. **Motors without the tower's belts or screw.** Send `M762`. If the line `echo:RMR_X1P: ...` does not come, stop: it is the wrong firmware. Press each switch and break the beam by hand, and compare with the report. Unplug the receiver, then the light: "empty" must not come.
2. **Directions.** Put the elevator by hand 5 to 20 above its home switch: `M762` must show `home=0`. On the switch it would first go *up*, and that is no fault. Push the fork home by hand, into the middle of the way on which `forkA` and `forkB` are both 1, and draw a line on the fork and on the deck. Send `G28 U` and watch the line: the fork must first move *away* from rack B, and then back. The home says that it worked in both directions, so only your eyes find a wrong one. Then send `G28 A`: the elevator must first move *down*. If one goes the wrong way, send `M410`, change `INVERT_U_DIR` or `INVERT_I_DIR`, and flash again. Then `G28`, and this step once more. When both are right, send `M762 T1`, move each axis by 10 mm (`G1 A86.6 F60` and back, then `G1 U10 F300` and back), and measure the travel with a ruler.
3. **E-stop during a slow move.** The axis stops, `M762` shows the lock, and moves are refused. Then power on, look at the head, `G28`, push the fork home, `G28 U A`: only this clears the lock.
4. **Homes, ten times each.** The spread must be 0.1 or less. Then teach the slots: in teach mode move the elevator until the fork goes freely under a set in slot 1, note the height, and do the same at slot 16. Put both numbers in, turn `RMR_X1P_TAUGHT` on, run the host test, flash.
5. **An empty take on every slot, with no set in the rack,** must end with "no set on the deck". Each one locks the tower, so `G28 U A` comes after each. From slot 16 that home takes about 4 minutes, for all 16 slots together about 34 by calculation. Then one set in slots 1, 8 and 16, ten times each.
6. **The Z switch, before the head goes over the tower for the first time.** Home X, Y, Z and B, and put the head left of X 341. Send `G1 Z1 F60`, then `M400`, then `M119`: `z_min` must be `open`. Then send `G28 Z` ten times, and measure the height of the head after each: the spread must be 0.1 or less. If the switch needs more than 1 to open, tell the owner. Do not raise the number.
7. **In the machine:** the handover with the head at a tenth of the speed, dry. Before the head goes right of X 341, and before each Z home there, look that its pushers are up: one that is down hangs up to 14.25 lower, and the firmware does not check it. The handover needs a Z limit that is deep enough. Look at `M211`: with today's Gripper-B limit of Z 40 the head may stop above the set, without a message. Before the first `G28 Z` over the tower measure the gap at Z 0 over the tower's highest part, under the head and under a set that it holds, with the pushers up. Calculated are 15 nominal and 12.1 in the worst case. More than 2 must be free, because the Z home goes down by 1.

## The code

| File | What it holds |
|---|---|
| [`x1p_tower_core.h`](../../firmware/Marlin-2.1.2.7/Marlin/src/feature/x1p_tower_core.h) | every rule, in plain C++ without Marlin |
| [`x1p_tower.cpp`](../../firmware/Marlin-2.1.2.7/Marlin/src/feature/x1p_tower.cpp) | pins, planner and texts |
| [`M760_M762.cpp`](../../firmware/Marlin-2.1.2.7/Marlin/src/gcode/control/M760_M762.cpp) | the three commands |
| [`x1p_tower_host_test.py`](../../tools/x1p_tower_host_test.py) | runs the rules against a simulated tower. It breaks every input, the light and the motors, sends a Stop, cuts the power, lowers the head and drops the set at every step of a take, a put and a home |
| [`g28_rules_host_test.py`](../../tools/g28_rules_host_test.py) | runs the tower's lock and its rules for the head together with the firmware's `G0` and `G28`, for both heads, above all after a loss of motor power |
| [`x1p-lock.test.mjs`](../../ui/tests/x1p-lock.test.mjs) | both pages halt on every refusal |
