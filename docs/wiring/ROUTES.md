# Cable and hose routes

What goes where on the planned machine (issue #585). The routes are in [`tools/machine_routes.py`](../../tools/machine_routes.py), which wins where the two differ. [`tools/check_machine_routes.py`](../../tools/check_machine_routes.py) looks for the smallest gaps over all allowed poses of X, Y, Z, B, C and the lid. It writes the table below and the [check report](../../CAD/18_machine_assembly/18-02_Cable_routes_v01_checks.txt), which also names what it leaves out.

**Do not cut or order anything from this page yet.** The syringe and the spin coater stand at their new place (issue #583) only on paper, and the scan is good to about 5 mm. Tape the places first, then run the check again.

Directions are as you stand in front of the machine.

## The three trunks

1. **Motors, from the box's right side.** Under the right middle member, up its outer face at the front, and into a hanging loop. The two syringe motors leave this trunk at the front post and cross to the left along the top of the front middle member.
2. **Signals, from the box's back.** Behind the back center member. To the right: around the rear corner and forward along the right middle member, into a second hanging loop. To the left: around the left rear corner and forward on the inner face of the left middle member, under the parked lid.
3. **Spin coater, from the box's back, low.** The 24 V feed runs on the rear face of the back lower member and the serial link on its top face.

One ground wire leaves the box with the motors. It ends at a ground bar on top of the right middle member. From that bar, one wire goes to the frame and one goes with the motors to the beam, the carriage and the Z module.

## The moving parts

| Moves in | Carried by | Where |
|---|---|---|
| Y | Two hanging loops, no chain | Right side, outside the frame: fixed ends on the right rail's front end, moving ends on an arm on the beam. Motors inside, signals outside |
| X | Drag chain, inside 18 x 63 mm, radius 75 mm | Upright behind and over the beam, on a tray. The bend is to the right, away from the syringe |
| Z | Drag chain, inside 18 x 50 mm, radius 75 mm | An arch at the right of the Z column. Nothing goes in front of the column or on its left (issue #542) |
| Syringe height | Two hanging loops | Left of the syringe tower, from a mast on the left rail's front end |
| Lid | One flat loop, lamp cable and argon hose in one wrap | Beside the pivot, on the lid's top plate and under the back center member |

Both chains are a common size that several makers sell, but outer widths differ by a few mm. Compare them before one is bought.

The head's cables end at one connector place, right of the head's adapter. From there to the head, leave a loop that lets the head move up by 5 mm. In the gripper servo's cable, use two cores for plus, two for ground and one for the signal: a stalled servo draws too much for single cores over that length.

## Rules

- In both chains, motors and the ground wire go in front of the divider, signals and USB behind it.
- Keep motor and signal cables 42 mm apart, or put a bonded aluminum part between them, or cross at a right angle. The report lists the places that have none of the three, at the drawn pose and at sampled poses of what moves.
- Three aluminum screens belong to this plan: the shelf under the X chain, the plates on the carriage, and the strip on the syringe's mast, which goes on down the left front post. Fix each with a screw and a toothed washer on bare metal to the gantry's frame. The beam and the carriage move on wheels, so their two screens also need the gantry's ground wire, which runs with the motors.
- The left Y motor's lead on the beam is shielded too. Its shield goes to pin 5 of its inline connector, so it still ends at the box only. The covers of the beam's slots only hold the cables in; plastic ones will do.
- At the box and at the head, plugs with 24 V (lamp, argon valve, head light), servo plugs, and plugs of Mega inputs must not fit each other: use different pin counts or keys. Several of them are the same plug family, and 24 V on a Mega input destroys it.
- Bench check before the first automatic run: turn every motor and watch every limit switch and the crash switch. An earlier Z switch wire picked up motor noise.
  - Send `M119` repeatedly while each motor turns. It shows only the moment it is asked, so a short pulse can be missed.
  - The crash switch is not in `M119`. A false trip stops the machine with `Z CRASH STOP`.
- The left Y motor's lead on the beam is 24 AWG. Set that motor's driver to 1.5 A, and never above 2 A peak, before the motor gets power. The 2 A is ASSUMED: check it for the cable that is bought. Set every driver by its motor's label before motor power, not only this one.
- The check holds only while the machine keeps to these limits. Y is the carriage's place, as in today's firmware; Gripper-B's firmware will count 30 more (issue #542).
  - **Syringe.** Y is 50 or less left of X 300. The syringe goes down only right of X 300, with Y 110 or less and the lid parked. The firmware's syringe guard (issue #568) enforces the X, Y and syringe limits once it is set to the syringe's new place (issue #583). The lid is up to the operator and the programs.
  - **Head up.** The head is up (Z 0 to 10) except at its working places: over the chuck, at the mask, and at the two cartridge stacks. No firmware rule enforces this, so every program has to.
  - **Y at most 170 with Gripper-B.** Today's firmware allows 200. Its limit comes with issue #542.
- The head's camera is not built yet, and its place on the head will change (issue #346). The check keeps a room free for it that holds the drawn place and the corrected one. The syringe's motor loop clears this room by only about 0.5 mm more than it needs. When the camera's holder is final, or after the readings of issue #583, run the check again.
- Shields connect to the box only ([`interface.md`](interface.md)).
- To lift the box out, unplug the mains cord first. Then unplug every pair. Take the ground wire off the ground bar last. The full order is in [`interface.md`](interface.md). Going back: ground wire first, mains cord last. Nothing here hangs in the box's way out.
- The storage tower gets one connector place each at entries UL and ULM. Its cables are not routed.

## Cut lengths

Route length, plus 5 % of the fixed part, plus 150 mm at each end, rounded up to 50. "OPEN" names what still has to be measured or decided.

<!-- ROUTES-TABLE:BEGIN (written by tools/check_machine_routes.py) -->
| Run | Cable or hose | Cut, mm | From | To | State |
|---|---|---|---|---|---|
| X motor | 5 x 22 AWG, shielded, continuous flex | 3850 | box UR | X motor on the carriage | OPEN: which way the motor's plug faces (photo) |
| Y1 motor (right) | 5 x 22 AWG, shielded, continuous flex | 1500 | box UR | right Y motor | PASS |
| Y2 motor (left), moving part | 5 x 22 AWG, shielded, continuous flex | 1350 | box UR | inline connector on the Y arm | PASS |
| Y2 motor (left), beam part | 4 x 24 AWG, shielded, thin enough for a 2020 slot | 1850 | inline connector on the Y arm | left Y motor | PASS |
| Z motor | 5 x 22 AWG, shielded, continuous flex | 4050 | box UR | Z motor's lead, right of the column | OPEN: which way the Z motor's plug faces (photo): the lead passes a gap of 11 beside the motor |
| Ground trunk | 12 AWG green THHN wire | 500 | box UR, bar GB3 | gantry's ground bar | PASS |
| Ground wire, gantry | 12 AWG green silicone wire | 3850 | gantry's ground bar | carriage and Z module | OPEN: ring lugs on the beam, the carriage and the Z module: spots to scrape bare |
| Ground wire, frame | 12 AWG green THHN wire | 350 | gantry's ground bar | right middle member | PASS |
| X limit switch | 4 x 26 AWG, shielded, continuous flex | 3450 | box UB | switch at the beam's left end | OPEN: the switch's place along the beam (photo, +-4) |
| Y limit switch | 4 x 26 AWG, shielded, continuous flex | 1400 | box UB | left rail, outer face at the rear | OPEN: the switch's place on the rail (photo, +-4) |
| Z limit switch | 1 shielded twisted pair, 24 AWG, continuous flex | 4850 | box UB | switch on the column's right face | OPEN: the switch's size on the column (photo of issue #583): its board's top is at about h 517 at Z0, and h 480 to 520 is kept free for 20 to the right |
| Gripper servo | 5 x 22 AWG, shielded, continuous flex | 4850 | box UB | head connector place | OPEN: the head's adapter (issue #542) is not designed, so its connector place is ASSUMED |
| Head light | 4 x 26 AWG, shielded, continuous flex | 4850 | box UB | head connector place | OPEN: the head's adapter (issue #542) is not designed, so its connector place is ASSUMED |
| Crash switch | 1 shielded twisted pair, 24 AWG, continuous flex | 4850 | box UB | head connector place | OPEN: the head's adapter (issue #542) is not designed, so its connector place is ASSUMED |
| Camera USB, moving part | USB 2.0, continuous flex, A plug to A socket | 3600 | right rail's front end | camera on the head | OPEN: the fixed part to the Pi: the operator panel has no place on the machine yet |
| B motor (syringe height) | 5 x 22 AWG, shielded, continuous flex | 2100 | box UR | B motor | PASS |
| C motor (plunger) | 5 x 22 AWG, shielded, continuous flex | 2800 | box UR | C motor | PASS |
| B limit switch | 4 x 26 AWG, shielded, continuous flex | 1950 | box UB | switch left of the B column | PASS |
| C_MIN switch | 4 x 26 AWG, shielded, continuous flex | 2650 | box UB | plunger drive | PASS |
| C_MAX switch | 4 x 26 AWG, shielded, continuous flex | 2650 | box UB | plunger drive | OPEN: the switch is not fitted; drawn to C_MIN's place |
| Tip cap servo | 5 x 22 AWG, shielded, continuous flex | 2650 | box UB | plunger drive | OPEN: the box has no terminal for it yet; its lead's length down to the cap; drawn to C_MIN's place |
| Lamp supply | 5 x 22 AWG, shielded, continuous flex | 1250 | box UB | lid | OPEN: the place of lid switch S4, which this cable passes first: drawn at the lid loop's fixed end; where the LED drivers' terminals are on the lid; what carries the loop between the lid's plate and the member: its sag is not checked |
| Lid servo | 5 x 22 AWG, shielded, continuous flex | 1050 | box UB | back center member at the pivot | OPEN: the lid's servo has no place yet (issue #540): cut length to the left rear corner, longer than to the pivot |
| Lid switch S5 | 4 x 26 AWG, shielded, continuous flex | 800 | box UB | beside S4, at the lid loop's fixed end | OPEN: the two lid switches (S4 in the lamp's 24 V, S5 to pin 39) are not fitted and have no place |
| Argon valve | 5 x 22 AWG, shielded, continuous flex | 1600 | box UB | gland P-VALVE in the left skin | OPEN: the valve's place outside the left skin: add the length from the gland to it; the coil's current (its fuse is 2 A) |
| ODrive feed, 24 V | 2 x 14 AWG twisted pair, 24 V | 1200 | box LB | spin coater module, left rear | OPEN: the module's cable entry (photo): left rear is ASSUMED |
| ODrive serial link, J11 | 2 shielded twisted pairs, 24 AWG, continuous flex | 1150 | box LB | spin coater module, left rear | OPEN: the module's cable entry (photo): left rear is ASSUMED |
| Argon hose | PTFE tube 4 x 2 mm | 1550 | bulkhead P-AR in the left skin | diffuser fitting on the lid | OPEN: the valve's place outside the left skin and its thread (issue #251) |
| X chain | 23 links | 702 | tray on the beam, X 440 | carriage, 60 right of machine X, 746 over the bench | PASS |
| Z chain | 13 links | 396 | carriage, 197 right of machine X, 680 over the bench | Z module's top plate, 47 right of machine X | PASS |
<!-- ROUTES-TABLE:END -->

## Brackets this needs

None is designed. The CAD reference shows stand-ins, to hold the space:

- a tray for the X chain, on a 2020 bar held at the beam's right end, with the aluminum shelf under it
- a plate on the front of the X carriage, for the X chain's moving end, the Z chain's fixed end and two screens
- an angle at the Z module's top plate, for the Z chain's moving end
- an arm on the beam and a stub on the right rail, for the Y loops
- a mast on the left rail with its screen strip, and a clamp on the syringe's post, for the syringe loops
- a tie pad on the lid's top plate, for the lid's loop
- the ground bar on the right middle member
- the place for the head's connectors
