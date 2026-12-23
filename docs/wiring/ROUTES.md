# Cable and hose routes

What goes where on the planned machine (issue #585). The routes are in [`tools/machine_routes.py`](../../tools/machine_routes.py), which wins where the two differ. [`tools/check_machine_routes.py`](../../tools/check_machine_routes.py) checks them over the whole travel and writes the table below and the [check report](../../CAD/18_machine_assembly/18-02_Cable_routes_v01_checks.txt).

**Do not cut or order anything from this page yet.** The syringe and the spin coater stand at their new place (issue #583) only on paper, and the scan is good to about 5 mm. Tape the places first, then run the check again.

Directions are as you stand in front of the machine.

## The three trunks

1. **Motors, from the box's right side.** Under the right middle member, up its outer face at the front, and into a hanging loop. The two syringe motors leave this trunk at the front post and cross to the left along the front middle member.
2. **Signals, from the box's back.** Behind the back center member. To the right: around the rear corner and forward along the right middle member, into a second hanging loop. To the left: around the left rear corner and forward on the inner face of the left middle member, under the parked lid.
3. **Spin coater, from the box's back, low.** The 24 V feed on the rear face of the back lower member, the serial link on its top face, so the aluminum is between them.

## The moving parts

| Moves in | Carried by | Where |
|---|---|---|
| Y | Two hanging loops, no chain | Right side, outside the frame: fixed ends on the right rail's front end, moving ends on an arm on the beam. Motors inside, signals outside |
| X | Drag chain, inside 18 x 63 mm, radius 75 mm | Upright over the back half of the beam, on a tray. The bend is to the right, away from the syringe |
| Z | Drag chain, inside 18 x 50 mm, radius 75 mm | An arch at the right of the Z column. Nothing goes in front of the column or on its left (issue #542) |
| Syringe height | Two hanging loops | Left of the syringe tower, from a mast on the left rail's front end |
| Lid | One flat loop, lamp cable and argon hose in one wrap | Beside the pivot, on the lid's top plate and under the back center member |

Both chains are a common size that several makers sell, but outer widths differ by a few mm. Compare them before one is bought.

## Rules

- Motors and the ground wire on one side of the chain's divider, signals and USB on the other. Outside the chains the two groups have their own loops, and a grounded aluminum shelf lies between them on the beam.
- Shields connect to the box only (`docs/wiring/interface.md`).
- The storage tower gets one connector place, at the box's left side. Its cables are not routed.

## Cut lengths

Route length, plus 5 % of the fixed part, plus 150 mm at each end, rounded up to 50. "OPEN" names what still has to be measured or decided.

<!-- ROUTES-TABLE:BEGIN (written by tools/check_machine_routes.py) -->
<!-- ROUTES-TABLE:END -->

## Brackets this needs

None is designed. The CAD reference shows stand-ins, to hold the space:

- a tray for the X chain, on a 2020 bar held at the beam's right end, with the aluminum shelf under it
- a plate on the front of the X carriage, for the X chain's moving end and the Z chain's fixed end
- an angle at the Z module's top plate, for the Z chain's moving end
- an arm on the beam and a stub on the right rail, for the Y loops
- a mast on the left rail and a clamp on the syringe's post, for the syringe loops
- a post on the lid's arm, for the lid's loop
