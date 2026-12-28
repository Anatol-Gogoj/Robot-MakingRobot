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
| `G28 U A` | homes the fork, then the elevator. The fork must stand home before: both its switches closed. If it does not, push it home as in [A hand in the tower](#a-hand-in-the-tower) |
| `G28 U`, `G28 A` | one of them. `G28 A` only with the fork homed and home |
| `M760 S<1-16>` | take: the set in that slot goes to the head's handover height. Refused while another set is out (rule 5) |
| `M761 S<1-16>` | put: the set on the deck goes into that slot, and the elevator parks low. Only into the slot of the last `M760` (rule 5) |
| `M761 S<1-16> L1` | the same without the two tests before it (rule 5). Look at the deck and at the slot first |
| `M762` | the report |
| `M762 E1` | the deck must be empty now. Send it after the head has picked the set up |
| `M762 E0` | a set must lie on the deck now. Send it after the head has put the set back |
| `M762 T1`, `M762 T0` | teach mode on, off: the fork may go in at any height. Only with an empty deck. A reset and a home end it too |
| `G1 A<height> F<mm/min>`, `G1 U<depth> F<mm/min>` | one axis, alone on its line, at a tenth of the full speed at most until the slots are taught, and in teach mode |

A bare `G28` never moves the tower. Every tower command answers `ok` only after its motion has ended. A Stop skips `M760`, `M761`, `M762 E` and `M762 T` that were sent before it. `M762 E`, `M762 T` and `M761 L` take 0 or 1 and nothing else.

A take is: deck empty, elevator to the slot, fork in, nothing on the deck, lift 5.7, fork back, set on the deck, elevator to the handover, set still there. A put is: set on the deck, elevator to the slot plus 5.7, set still there, fork in, nothing on the deck, down 5.7, fork back, deck empty, elevator to its parking height, slowly down until its home switch closes, back to the parking height. With the assumed speeds a take needs about 35 s by calculation, and a put about 3 s more.

A cycle in a program looks like this. Two values are not measured yet: `<down>` is the head's height at the deck, by calculation Z 33.5 to 35.6, with all tolerances 30.5 to 39.6, and `<up>` is the servo angle that lifts the head's pushers.

```gcode
G28 U A             ; at the start of a run. Look first: no set on the head
M760 S3
G1 Z0 F3000
M400
M280 P0 S<up>       ; the pushers up, before X 341
G4 S1
G1 X506 Y85 F6000
M400
M280 P0 S<up>       ; once more before the way down: the servo has let go
G4 S1
G1 Z<down> F300     ; the head picks the set up
G1 Z0 F300
M762 E1             ; the deck must be empty now
; ... the press ...
G1 Z0 F3000
M400
M280 P0 S<up>
G4 S1
G1 X506 Y85 F6000
M400
M280 P0 S<up>
G4 S1
G1 Z<down> F300     ; the head gives the set back: its pushers go down, then up again
G1 Z0 F300
M762 E0             ; the set must be there now
M761 S3
```

## What it prints

| Line | Meaning |
|---|---|
| `echo:RMR_X1P_OK: take S3` | the take worked. Only this line means it, `ok` does not |
| `echo:Move refused: A not referenced (X1P <why>)` | refused. Nothing moved and nothing changed. The two refusals of rule 5 about a set that is out end with `; out=<n>` |
| `echo:Move refused: A not referenced (X1P locked: <why>; look, then G28 U A)` | the tower is locked |
| `echo:RMR_X1P: A=327.850 U=0.000 homed=1 up=1 power=1 home=0 forkA=1 forkB=1 inB=130.80 backA=1.60 deck=set seen=0 out=3 teach=0 lock=none` | the report of `M762` |

**Send `M762` by hand before the first program after each flash.** Without the line `echo:RMR_X1P: ...` the firmware on the board has no X1P tower. Then run no tower program and do not send `G28 U A`: every tower command answers only `Unknown command` and `ok`, no page halts on that, and the head would go down.

In the report, `up` is the head, `power` is pin 43, `home`, `forkA` and `forkB` are the three switches (1 = closed), `inB` is where switch B closed on the fork's last way in, `backA` is where switch A closed on its last way home (0.00: it did not close there), also after a lock, `seen` is 1 after an `M762 E1`, and `out` is the slot of the set that is out (0: none). `deck=broken` is the receiver's wire.

**A refused command also answers `ok`.** What stops a program is the text `Move refused: A not referenced`, also when the fork is meant. Both control pages halt a program and a run on it, as long as **Wait for ok between lines** is ticked, which is the default. Without it the page has sent the next lines already. The page's own hint beside it speaks of the belt towers (`M758`). It does not apply here: do what the text in the brackets says. `ui/tests/x1p-lock.test.mjs` feeds every line of the firmware to both pages.

## The rules

1. **No tower motion without:** Z homed and at 0.5 or higher up, motor power seen on pin 43, no lock, nothing else moving. A pin 43 that is not wired is "no power".
2. **The elevator moves only with the fork home**, by count and by both switches, before, during and after the move. The one exception is the lift of 5.7 in the rack, with the fork fully in. **At the end of each `M761` the elevator is checked:** from its parking height it goes slowly down until the home switch closes. That must be where the last home of the tower found it, 76.6 +- 0.2. More must not stay unseen: by calculation 0.28 is left between the fork's pegs and the mask above. If the switch closes elsewhere, the elevator has lost steps. If it does not close down to 76.4, the elevator has lost steps or the switch's wire is broken: look at the switch before the next home. Both lock the tower. The count is never corrected from this, or a slow drift would stay unseen.
3. **The fork goes into the rack only at a slot's height, or 5.7 above it with a set in `M761`.** An empty fork at 5.7 above would run into a set. In teach mode it goes in at any height. At least one fork switch must open within 3 mm of home. From 20 to 10 before the full depth switch B must be open. The right switches must be closed at each end. **In `M760` and `M761` they must also close at the right place:** switch B at 130.8 on the way in, before the elevator lifts or lowers, and switch A at 1.6 on the way home, each +- 1.0. Elsewhere, or not at all, means lost steps, and the tower locks. A plain `G1 U` or `G1 A` is not checked in this way. The firmware knows each place only between two looks at the switch. It locks only when that whole stretch is outside. **With the fork fully in, `M760` and `M761` also read the deck sensor, before the elevator lifts or lowers.** By the drawing the beam is free then, also with a set on the fork. If it is cut, something lies on the deck in the way of the fork that comes home, or the light is out, and the tower locks.
4. **Slot heights** come from two taught numbers, slot 1 and slot 16, and a straight line between them. The two must lie 240 +- 1 apart, or the firmware does not compile. Until `RMR_X1P_TAUGHT` is on, `M760` and `M761` are refused.
5. **`M761` is refused until an `M762 E1` has passed since the last `M760`.** A dead light looks like a set for ever. Only this change from "set" to "empty" shows that it lives. **One set is out at a time.** The firmware remembers the slot of the last `M760` that worked, `out` in the report, until an `M761` has worked. Until then `M761` goes only into that slot, because nothing sees whether a slot is full, and the next `M760` is refused, because the head may still hold the first set. These refusals do not lock. `M761 S<n> L1` goes into any slot: look at the deck and at the slot first. After it no set counts as out. **A lock, a reset, a home of the tower, and teach mode forget the slot.** Then only `L1` puts a set away. It is also the way out when a set came up and the head never took it: look, and send `M761 S<n> L1`. An `M762 E1` would lock there, because the deck is full. **A slot is loaded by hand only as in [A hand in the tower](#a-hand-in-the-tower), and that ends with `G28 U A`.** Without it the firmware may take the slot for an empty one.
6. **The head over the tower:** right of X 341 the head stays at Z 0.5 or higher up. The one way down is at X 506, Y 85, each +- 1, with the fork home and the elevator at the handover. Down there only Z may move. A `G28 Z` is always allowed. It lifts the head to its switch, **lowers it by 1 and lifts it again**. So more than 2 must be free under the head, or under a set that it holds, at Z 0, everywhere right of X 341. The gap at Z 0 between a held set and the tower's highest part is calculated, not measured: 15 nominal, 12.1 in the worst case (step 7 below). Without the tower the way down is 10: `HOMING_BUMP_MM` in `Configuration_adv.h`. More than 2 does not compile with the tower on. **The head's pushers must be up before the head goes right of X 341, and before each Z home there.** A pusher that is down hangs up to 14.25 lower, which can be more than the gap. The firmware does not check it. The servo lets go 2 s after each move, and then only the friction of its gears holds the pushers up. That is probably enough, but it is not measured. So a program sends "pushers up" and waits 1 s before X 341, and again before each way down. On an empty ring a fallen foot still clears the tower by 3.9 or more at Z 0, by calculation, but it can spoil a pick. In teach mode, and with the fork not home, the head must stay up everywhere: a Stop locks then, and a lock would keep it down.
7. **Before a home:** until X and Z are homed, no move may lower the head. Until Z is homed, X may not move right: nobody knows then how low the head is, and the tower stands on that side. An `M84` that lets Z go counts as not homed. With Gripper-B, X homes only after its switch is checked (`RMR_X_SWITCH_MOVED`).
8. **`M92` must not change `A` or `U`.** Then every tower motion is refused until a reset.

### The lock

A fault stops both axes and locks the tower. Then neither axis is homed, and **every `G0` and `G1` is refused, the gantry's too.** `G28` of X, Y, Z and B still works. Only a full `G28 U A` clears the lock:

1. Read the reason with `M762`.
2. Look whether the head holds a set. If the set hangs crooked, move nothing, and go on as in "Taking a set off the head by hand" below.
3. Get the head up and clear, as in "The head after a reset or a loss of motor power" below.
4. If the motors kept their power, the deck is empty, the fork is home and nobody has to touch the tower, send `G28 U A`. If the head holds a set, go on after that home as in "A set that the head still holds" below.
5. In every other case go on as in "A hand in the tower". It ends with the same home.

What locks:

- a wrong switch, a wrong sensor reading, a count that does not fit, lost steps, and an empty slot in a take
- a Stop (`M410`) while a tower command runs, in teach mode, or with the fork not home. A Stop with the tower at rest and the fork home does not lock: no position is lost then, and the head may still have to come up
- a loss of motor power with the tower homed. After it, the way out beside the syringe (gotcha 16) stays open, but only if X was homed since the reset, and only between X 0 and X 341. The motors were dead for some of the counted steps, so the count can be some 20 wrong then. If anyone has pushed an axis by hand, do not use this way: reset the board, and go on as in "The head after a reset or a loss of motor power" below. With Gripper-B and the syringe at today's place that is only Y to the rear and B up (gotcha 34). A head that stood right of X 341 comes free with `G28 Z` or by hand

A dead light or a broken receiver wire keeps the lock, because the home needs an empty deck. Then only a repair helps, or a reset. A reset forgets everything, the zero of the spin coater too: the tower is then not homed, and not locked.

### A hand in the tower

**Nobody puts a hand in the tower while its motors have power.** `M84` is not enough: the next command switches them on again. This order holds for every reason: a lock, a set to take off, a slot to load, a fork to push home. It is rule 4 of [claude.md](../../claude.md) with the tower in it.

1. **Look at the head.** If it holds a set, its pushers stay up until the set is off. If that set hangs crooked, move nothing: see "Taking a set off the head by hand" below. Left of X 341 the head is clear of the tower: leave it there and do not send `G28 Z`, because left of about X 300 the syringe's rails can be over it. Right of X 341 look that its pushers are up (rule 6), lift it with `G28 Z`, and send it to X 320 if no lock and no missing X home stops that. **If the E-stop is pressed already, or the motors have no power, leave it so and send no home.**
2. Press the E-stop button **on the machine** and keep it pressed. The page's E-STOP is not enough: it sends `M112`, which stops the board and leaves the motors their supply. After an `M112`, also from **Stop** in the spin panel, `G28` and `M42` work only after a reset: press the button on the machine, reset the board, and go on here. `M762` must have shown `power=1` before, and `power=0` now. If it showed 0 before, or nobody looked, a broken wire at pin 43 looks the same: then make sure in another way that the motors' supply is off. The head can go down without power: hold it. If it is still right of X 341, hold it all the time, turn the Z screw until it is up, and push it by hand to the left, to about X 320. A hand goes under its old place only after that: with the pushers down only 3.9 is free there at Z 0.
3. Send `M42 P4 S0` and `M42 P42 S0`: UV lamp off, gas valve closed.
4. Now the hand may go in, in this order:
   - **Take everything off the deck.** What lies there is in the way of the fork that comes home, and the screw moves the deck with everything on it.
   - **If the fork is in the rack,** compare `A` in the `M762` of step 2 with the slot's height. *At* the slot's height the fork is free: do not turn the screw. *Over* it, by 5.7 at most, the fork carries the set: turn the elevator's screw *down* by the difference, until the set stands on the comb and the fork moves freely. 5.7 is a little less than three turns (2.0 per turn), counterclockwise seen from above. Do not go lower: by the drawing the set of the next slot is only 2.4 under the fork. After lost steps or a loss of motor power `A` can be wrong. Then go by what you see. Turn the screw with the fingertips, from its rear or left side. At slot 1 its free part is at h 105 to 302, at slot 16 at h 60 to 260.
   - **Push the fork home,** until `M762` shows `forkA=1 forkB=1`. Never pull at a fork that holds. By calculation the elevator does not sink without power, but nobody has tried it. A put that stopped before its way down leaves the set in its own slot in this way.
   - Remove the cause of the lock, and load or empty slots now.
5. Hands out. Look at the head. Gripper-B left of X 300 is pushed to the rear by hand now, while the motors have no power: rule 13 of the [run sheet](../bench/RUN_SHEET.md) says how. Then reset the board.
6. Look that the UV lamp and the gas valve are off. Then release the E-stop.
7. Gripper-A left of X 300 comes free first, as in "The head after a reset or a loss of motor power" below. Then send `G28`, and then `G28 U A`.

- **The reset loses the zero of the spin coater.** In the middle of a device ask the owner before you set a new one.
- **If the head still holds a set,** go on as in the next section.

### A set that the head still holds

A lock, a reset, a home of the tower and teach mode forget that a set is out. The next `M760` is not refused then. It would bring a second set up, and the head would come down on it with its own. **So put the held set away before any `M760`,** once the tower is homed. The set must hang flat on all three ears. If it does not, go on as in [Taking a set off the head by hand](#taking-a-set-off-the-head-by-hand).

1. Send `G1 A327.85 F600`. The elevator goes to the handover.
2. Let the head give the set back, as in the example above. If it does not let go, go on as in [Taking a set off the head by hand](#taking-a-set-off-the-head-by-hand).
3. Send `M762 E0`. Look at the slot: it must be empty.
4. Send `M761 S<n> L1`.

### Taking a set off the head by hand

If the head does not let go, this is the way, and the set goes into its slot by hand. All of it is calculated. Nobody has tried it. Look first how the set hangs:

- **Flat on all three ears.** The pushers may try once more, but only if nothing is locked and their feet were seen to move. Do it down in the handover, at the same height as before: pushers up, then fully down, and wait 1 s. Never do it in the free air: the set would fall. If the set still hangs, do steps 1 and 2 of "A hand in the tower": the head goes to about X 320 at Z 0, clear of the syringe, and the E-stop button on the machine stays pressed.
- **Crooked.** The set can hang lower than the gap over the tower. So no second try, no motor move, no Z home, and no push to the left before the set is off. Press the E-stop button on the machine where the head stands, keep it pressed, and take the set off there. **This is the one exception to steps 1 and 2 of "A hand in the tower".**

Then:

1. `M762` must show `power=0`. Send `M42 P4 S0` and `M42 P42 S0`.
2. A second person holds the coupler of the Z screw. Nobody knows yet whether the head sinks without power, and the set needs both hands.
3. Act as if the servos still had power: the E-stop may not cut their supply. Send no `M280` while a hand is at the head.
4. Wear gloves. One hand takes the label ear in front, the other goes under the mask's outer rim at the rear.
5. Pull the front edge down by 3 to 5, not more. Then pull the rest straight down. Keep the set level for about 20 before it goes sideways.
6. Do not touch the pad, the filter, the stencil openings, the pusher feet, the racks or the camera. Do not hold the head by its ring: it moves and can pinch. Use no tool as a lever.
7. Put the set down on its outer rim. Look at the filter and the balls before it is used again.
8. Go on with "A hand in the tower": after a crooked set with step 2, after a flat one with step 4. The set goes into its slot in step 4 there.

### The head after a reset or a loss of motor power

**Look at the head first, and follow rule 13 of the [run sheet](../bench/RUN_SHEET.md).** `G28` and `G28 Z` lift the head and do not know what is over it. Left of about X 300 that can be the syringe or its rails.

- **The head was over the tower when the motors lost their power:** nobody knows yet whether the head sinks without power, so the gap under it may be gone. Hold the head, look at the gap, and only then let anything move.
- **Nothing over the head, by rule 13:** right of X 341 look first that the head's pushers are up (rule 6). `M762` must show `forkA=1 forkB=1`. If it does not, push the fork home first, as in "A hand in the tower". Then send `G28` and `G28 U A`. The Z home searches only 60. If the head is 50 or more below its highest place, turn the Z screw by hand first.
- **Gripper-B left of X 300:** rule 13 holds as it stands. The way out is to the *rear*, by hand, never to the right.
- **Gripper-A left of X 300:** one step of rule 13 is different. After a reset **X to the right is refused**. So send `G28 B`, then Y to the rear. Then take the motor power off, hold the head, and push X to the right by hand until it is clear of the syringe, but not beyond X 341: the tower stands there. Then reset the board, switch the power on and send `G28`.

After a loss of motor power home X, Y, Z and B before the tower. The firmware checks only Z: without it `G28 U A` is refused, because the head is not known to be up. If another one is missing, the gantry's moves answer `Move refused: re-home (G28) after motor power loss`. The pages do not halt a program on that line.

## What it cannot see

- **Lost steps of the elevator, until the end of the cycle.** There is no sensor up there, and only the check at the end of `M761` looks. Until then the handover is at a wrong height, and **the take itself and the put of that cycle can go into the rack at a wrong height and hit a comb or a set**. Steps lost on the last short way up, after the check, are found at the end of the next `M761`. A loss of 0.2 or less is not reported. So send `G28 U A` at the start of each run. From the parking height it takes about 10 s by calculation.
- **Losses that cancel.** The checks see only what is still lost when they look. A tight spot that costs the elevator 2 on the way up and 2 on the way down is never reported, and the handover was 2 too low all the same. The same holds for a fork that loses way in its last 3.3 on the way in and as much on the way home. So look at the handover's height from time to time.
- **Steps that the fork loses after switch B has closed on the way in, until it is home again.** That is its last 3.3. At best they are found on the way home, after the lift or the setting down.
- **A fork that has lost about 29 to 31 on the way in, until it is home again.** Switch B also closes in the middle of the way, about 30 before the full depth, so this one loss looks like a fork that is fully in. The elevator then lifts with the fork only partly under the set.
- **Steps lost in a plain `G1 A` or `G1 U`.** Nothing checks them, so a height noted in teach mode can be wrong (step 4 below).
- **A fork that lost about 1, or stopped after switch A had closed.** It can stand up to 1.7 beside home, and nothing is reported.
- **A set that falls off the fork inside the rack during a put.** The deck is empty at the end, as it should be.
- **A set that lies on the deck too far from its place while the fork is in the rack.** By the drawing the beam meets a set that lies flat up to 11 from its place, and from 20 on hardly or not at all. A set that the rack's combs push off the fork stays at about 33 or more, so the reading in the rack does not find that one. If the masks need foil because their print lets infrared through, the beam meets a set that lies flat only in part, even at its place. When the reading misses a set there, the elevator moves with it, and the fork comes home into it.
- **A set that slid off the fork within the last 11 before home, in a take.** It lies flat on the deck, about 2 lower than on the fork, and still cuts the beam. The take says that it worked.
- **A light that dies while a set lies on the deck.** The next test for "empty" finds it, and locks. In a put that is with the fork in the rack.
- **A slot that somebody filled by hand after an `M760` had emptied it,** and a full slot with `L1` (rule 5).
- **A set that the head still holds after a `G28 U A` in the middle of a cycle.** That home forgets that a set is out, and so do `G28 U`, `G28 A`, teach mode, a lock and a reset. If the next `M760` goes to a full slot, a second set comes up under the first. A program that was stopped and starts again from its first line begins with such a home. So look at the head after every one, and do as in "A set that the head still holds".
- **A set that is put away with `L1` into another slot.** The firmware does not know which set stands where.
- **A pusher of the head that is down.** It can hit the tower while the head stands at Z 0 (rule 6).
- **Whether rack B is latched.** No input for it exists.
- **A head that someone pushed along X or Y while those motors were off.** They let go by themselves after 120 s without a move, and the firmware keeps its old count. Send `G28` after pushing the head.

## Homes

- **The fork** starts with both switches closed, which is true only near home. It moves slowly away from rack B until switch A opens, 5 mm at most, and on until switch B opens. Then it goes back to 2.0 before the edge of switch A. That is `U` 0. Switch B must open 0.3 to 2.5 after switch A, by the drawing 1.0. It locks when B opens first, when both open together (their two wires touch), and when one of them does not open (it is stuck).
- **The elevator** moves down at 1 mm/s until its switch closes, up until it opens, and down until it closes again. Both closings must lie at the same height within 0.2. A short in the switch's wire on the way down is found by this. If the switch is closed at the start, the elevator first goes up until it opens, 4.0 at most: enough from the lower stop. If the switch is stuck closed, the home locks after these 4.0. From the handover they would end 1.6 over the upper hard stop: the motor then pushes against that stop for 1 to 2 s. The stop is drawn for the force of this motor, about 150 N. From the top the home takes about 4 minutes by calculation.
- **The home switch is only 2.0 above the elevator's lower stop** in the assumed numbers. If the switch never closes, the motor pushes against that stop until the firmware gives up. Send `M410` when you hear that.
- **A fork motor that turns the wrong way is not found by the home.** Both switches look the same from there. Step 2 below finds it.

## The numbers

They stand in one block at the end of `Configuration.h`. Each is assumed. After a change run `python tools/x1p_tower_host_test.py`: it takes its expectations from the block, so it also holds after the teaching. Numbers that do not fit together do not compile.

| Number | Value | How to get it |
|---|---|---|
| slot 1 and slot 16, fork going in | 78.1 and 318.1 | teach them |
| lift | 5.7 | from the drawing |
| handover | 327.85 | from the drawing, then a slow run with the head |
| elevator's home, and its limits | 76.6, and 76.6 to 329.0 | measure |
| elevator's hard stops | 74.6 and 330.3 | measure |
| where the home switch may close at the end of `M761`, and the second time in a home | 76.6 +- 0.2 | from the drawing. More does not compile |
| elevator's parking height | 78.1 | chosen |
| fork's full depth, and its hard stop | 134.1 and 134.6 | measure |
| way back from the edge of switch A to home | 2.0 | teach it |
| where switch B opens after switch A in the home | 0.3 to 2.5 | from the drawing (1.0) |
| where switch B closes on the way in, and switch A on the way home | 130.8 and 1.6 | from the drawing. A mounted switch can sit 0.2 off, so teach them: `inB` and `backA` in the report |
| how far they may be off in `M760` and `M761` | 1.0 | chosen |
| switch B is open before the full depth | from 20 to 10 | from the drawing, then watch the report |
| steps per mm | 400 (`A`), 50.93 (`U`) | from the drives, check with a ruler |
| directions | open | step 2 below |
| full speed | 10 mm/s (`A`), 50 mm/s (`U`) | chosen |
| X and Y of the handover | 506 and 85 | from the drawing, then a slow run with the head |

**The tower's final place.** The numbers for X hold for the tower's first place. At its final place the handover is at X 330.78, 175 farther left, and the head must stay up right of X 166. **Do not move the tower by changing these numbers: one rule is missing, and `X1P_HEAD_X` under 300 does not compile.** Left of X 166 the head comes down beside the tower, at the press places to the right of the chuck's center. **Between X 116 and X 166 it may do that only with the fork home and the elevator at `A` 180 or lower.** Higher up, the head's body would pass the deck by only about 3, calculated with the head as a round body. The parking height, 78.1, keeps this rule. The handover, 327.85, does not, and there the elevator stands after a take. The 180 comes from a check on an earlier model of the tower. Check it on the current drawing, then build the rule, and only then move the tower. `X1P_WINDOW_X` and `X1P_HEAD_X` then change together, both by 175, and so does every X 341, X 320 and X 506 on this page.

## First motions

A person stands at the E-stop. The tower moves only with Z homed, the head up and pin 43 wired. Steps 1 to 5 need no X home. Steps 6 and 7 need one, so with Gripper-B `RMR_X_SWITCH_MOVED` (Task 21 of the run sheet). Do the steps in this order:

1. **Motors without the tower's belts or screw, and the E-stop pressed.** Send `M762`. If the line `echo:RMR_X1P: ...` does not come, stop: it is the wrong firmware. Press each switch and break the beam by hand, and compare with the report. Unplug the receiver, then the light: "empty" must not come.
2. **Directions.** Do not send the first `G28 A` before `M762` has shown the elevator's home switch closed and open (step 1). Put both axes into place with the E-stop pressed, as in "A hand in the tower". The elevator goes 5 to 20 above its home switch: `M762` must show `home=0`. On the switch it would first go *up*, and that is no fault. The fork goes into the middle of the way on which `forkA` and `forkB` are both 1. Draw a line on the fork and on the deck, and fasten a ruler beside each axis, so that it can be read from outside. Then go on with steps 5 and 6 there, and send `G28`. Send `G28 U` and watch the line: the fork must first move *away* from rack B, and then back. The home says that it worked in both directions, so only your eyes find a wrong one. Then send `G28 A`: the elevator must first move *down*. If one goes the wrong way, send `M410`, change `INVERT_U_DIR` or `INVERT_I_DIR`, and flash again. Then do this step once more from its start. When both are right, send `M762 T1`, move each axis by 10 mm (`G1 A86.6 F60` and back, then `G1 U10 F300` and back), and read the travel from the rulers. No hand goes in for that.
3. **Stop and E-stop during a slow move,** with the fork home. First send `G1 A90 F60` and then `M410`: the axis stops, `M762` shows the lock, and `G1 A80 F60` and a small `G1 X` are refused. `G28 U A` clears it, and nothing else does but a reset. Then the same move with the E-stop: the axis stops, `M762` shows `power=0` and the lock, and `G1 A80 F60` is refused. Go on with step 2 of "A hand in the tower".
4. **Homes, ten times each.** The spread must be 0.1 or less. If the elevator's is more, the switch gets fixed: nobody raises the 0.2 of its check. Then teach the slots. Load a set into slot 1 and one into slot 16, as in "A hand in the tower". In teach mode move the elevator until the fork goes freely under a set in slot 1, note the height, and do the same at slot 16. Check each height once more: move the fork home, send `G28 A` and `M762 T1`, go there again, and look. Both must agree within 0.1, or the elevator has lost steps on the way. Then move the fork all the way in and home, `G1 U134.1 F300` and `G1 U0 F300`, five times. Once, send `M762` while the fork is all the way in: it must show `deck=empty`. If it does not, stop: set the sensor's two holders first, and leave `RMR_X1P_TAUGHT` off until then. Send `M762` each time the fork is home again, and note `inB` and `backA`: there switch B closed on the way in, and switch A on the way home. Put in the mean of each, as `X1P_U_B_CLOSES` and `X1P_U_A_CLOSES`. Their tolerance stays 1.0. Put the slot heights in too, turn `RMR_X1P_TAUGHT` on, run the host test, flash.
5. **An empty take on every slot.** Take the sets out of the rack first, as in "A hand in the tower". Each take must end with "no set on the deck". Each one locks the tower, so `G28 U A` comes after each. **Begin with slot 1, five times.** Send `M762` after each take and note `inB`. Compare the mean of the five with the mean of step 4, which was taken at a tenth of the speed: the difference shows how slow the firmware's loop really is. By calculation the fork brakes there and does about 18 mm/s, so 0.25 is a loop of about 19 ms, and the host test covers loops up to 20 ms. **If the difference is more than 0.25, stop there and tell the owner:** the loop is slower than the test covers, or the fork loses steps. Then take from each of the other slots once. From slot 16 that home takes about 4 minutes, for all 16 slots together about 34 by calculation. Then one set in slots 1, 8 and 16, ten times each: load it as in "A hand in the tower", take it with `M760 S<n>`, and put it back with `M761 S<n> L1`. Do not send `M762 E1` in between: without the head the set still lies on the deck, and that locks. **These empty takes and the 30 takes and puts are also the test of the deck sensor with the fork in the rack.** If one of them locks with "something is on the deck with the fork in the rack" and nothing lies there, test the light and the receiver as in step 1, and look at the sensor's two holders. Do not take the check out.
6. **The Z switch, before the head goes over the tower for the first time.** Home X, Y, Z and B, and put the head left of X 341. Send `G1 Z1 F60`, then `M400`, then `M119`: `z_min` must be `open`. Then send `G28 Z` ten times, and measure the height of the head after each: the spread must be 0.1 or less. If the switch needs more than 1 to open, tell the owner. Do not raise the number.
7. **In the machine:** the handover with the head at a tenth of the speed, dry. Before the head goes right of X 341, and before each Z home there, look that its pushers are up: one that is down hangs up to 14.25 lower, and the firmware does not check it. The handover needs a Z limit that is deep enough. By calculation it is at Z 33.5 to 35.6, with all tolerances 30.5 to 39.6. Today's limit of a Gripper-B build is Z 40 (`M211` shows it). Whether that is enough is decided by one reading: the height of the head's ring face over the bench at Z 0. If the handover is deeper than the limit, the head stops above the set, without a message. Before the first `G28 Z` over the tower measure the gap at Z 0 over the tower's highest part, under the head and under a set that it holds, with the pushers up. Do not reach under the head for that. Take heights over the bench and subtract: the lowest point of the head, and of the set, with the head left of the tower, and the tower's highest part with the E-stop pressed. Calculated are 15 nominal and 12.1 in the worst case. More than 2 must be free, because the Z home goes down by 1.

## The code

| File | What it holds |
|---|---|
| [`x1p_tower_core.h`](../../firmware/Marlin-2.1.2.7/Marlin/src/feature/x1p_tower_core.h) | every rule, in plain C++ without Marlin |
| [`x1p_tower.cpp`](../../firmware/Marlin-2.1.2.7/Marlin/src/feature/x1p_tower.cpp) | pins, planner and texts |
| [`M760_M762.cpp`](../../firmware/Marlin-2.1.2.7/Marlin/src/gcode/control/M760_M762.cpp) | the three commands |
| [`x1p_tower_host_test.py`](../../tools/x1p_tower_host_test.py) | runs the rules against a simulated tower. It breaks every input, the light and the motors, sends a Stop, cuts the power, lowers the head and drops the set at every step of a take, a put and a home. It puts something on the deck at every step of the fork's way in. It also lets both axes lose steps at every place, and slows the loop down |
| [`g28_rules_host_test.py`](../../tools/g28_rules_host_test.py) | runs the tower's lock and its rules for the head together with the firmware's `G0` and `G28`, for both heads, above all after a loss of motor power |
| [`x1p-lock.test.mjs`](../../ui/tests/x1p-lock.test.mjs) | both pages halt on every refusal |
