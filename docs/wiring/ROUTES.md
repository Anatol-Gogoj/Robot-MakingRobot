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

The head's cables end at one connector place, right of the head's adapter. From there to the head, leave a loop that lets the head move up by 5 mm.

## Rules

- In both chains, motors and the ground wire go in front of the divider, signals and USB behind it.
- Keep motor and signal cables 42 mm apart, or put a bonded aluminum part between them, or cross at a right angle. The report lists every place that has none of the three.
- Three aluminum screens belong to this plan: the shelf under the X chain, the plates on the carriage, and the strip on the syringe's mast. The slots of the beam need their covers.
- Shields connect to the box only ([`interface.md`](interface.md)).
- To lift the box out, unplug every pair and take the ground wire off the ground bar. Nothing here hangs in the box's way out.
- The storage tower gets one connector place each at entries UL and ULM. Its cables are not routed.

## Cut lengths

Route length, plus 5 % of the fixed part, plus 150 mm at each end, rounded up to 50. "OPEN" names what still has to be measured or decided.

<!-- ROUTES-TABLE:BEGIN (written by tools/check_machine_routes.py) -->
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
