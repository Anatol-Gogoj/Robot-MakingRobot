# X1 data contract (checker and BoM), version 1.10

v1.10 (2026-12-11): the X1 profile's covers follow the agreed fork rules and the new press path (5a). New:
the slot covers, the deck with a mask, the two cartridge visits. Gone: `fork_in_lowest_slot_B`,
`fork_in_lowest_slot_A`, `fork_raised_in_slot`, `head_press_nearest_tower`. A cover may be required more
than once under one name, each time with other joint values or other payloads.

v1.9 (2026-12-11): every rule now has a known-bad test (`run_rules.py`), and writing them found six
faults in the rules, fixed here. **Rerun the hole, DFM and drive checks:** some parts that passed may FAIL.
- A home switch that its flag never reaches is a FAIL. It was only printed.
- A mover may home in mid travel: `drive["home_edges"]` (5).
- Hole to bend is measured from the hole's edge, not its centre.
- Hole to edge (2 t), press nut to edge and the wall round a hole had 2 to 3 % of slack, so a hole 16 %
  too near an edge passed. The slack is gone. Another cut inside the 2 t ring counts as an edge.
- A part on an undefined mover is reported, and no longer stops the run.

v1.8 (2026-12-11): `S.cover(..., carrier=mover)` counts only payloads that ride that mover, and
`fork_travel_during_press` needs it.

v1.7 (2026-12-11): the X1 profile's press cover is now the one pose nearest the tower (the chuck turns the
substrate, so the head needs no poses all round it), plus the deck and the fork moving over their whole
travel while the head stands there. `head_press_sites` is gone.

v1.6 (2026-12-11): section 5a, the states a check must contain: `S.rest()`, `S.cover()`, a drive's
`travel`, and `Check(..., profile="X1")` for the whole tower. Before it, a combined run checked one sub's
motions without the other sub's payloads, so a deck could pass a full stack unseen. A sub that runs alone
needs no change; the combined run needs all of 5a.

v1.5 (2026-12-11): **the swept check up to v1.4 missed real clashes, so a sweep
that passed under it proves nothing. Rerun every swept check.** It missed a part in the path of a round
face lying across the travel (a horizontal pin, screw or hole, a ball), a part wholly inside the swept
volume, and it reported false clashes for parts that only touch. Section 5 says how it works now. No sub
needs a change.

v1.4 (2026-12-11): one id namespace for parts, fasteners and payloads (1);
where `p0` sits with a head washer (3); flat heads are checked on their own cone (3); a contact that
never touches reports its least gap (7); `with <pn>` for a part bought inside another line (9).
A sub that ran on v1.3 needs no change, unless it used a head washer.

v1.3 (2026-12-11): section 7a, `S.engage()` for a carrier and
its own payload (fork tine, comb pins, lift follower).

v1.2 (2026-12-11): section 10, shared parameters (the 2020 rail on
hand and its T-nuts) as the single source; `CL.Profile2020()`; the T-nut end is now
`("tnut", part, slot_hole, nut_pn)`, M5 hammer-head only. A sub that uses other values is a CONFLICT.

v1.1 (2026-12-11, after the fixtures ran): the `drive` home and ends tuples, the `tnut` end tuple, the
hole-cutting helper, the predefined `fixed` mover, sliding contacts, the exact swept test and `CL.Main`.
Nothing in v1 was removed.

The design comes in two subassemblies, one `Sub` each: A (the fork, the racks and the integration) and
B (the cartridge lifts). The checker (`x1_check_lib.py`) and the BoM (`x1_bom_lib.py`) read only what
this file names. A field that is missing here is added here first, never by a private convention.

Units mm, degrees, grams, newtons, US dollars. Frame: X1's. X = machine X, y from the front
lower member's inner face (front = -y), z above the bench. American English, ASCII only.

## 0. How a subassembly hands over

```python
import x1_check_lib as CL
def Build():
    S = CL.Sub("A")              # prefix; every id below starts with "A/" (B: "B/")
    ...                          # S.part(), S.hole(), S.fastener(), S.mover(), S.state(), ...
    return S
```
Run it under freecadcmd as `CL.Main(lambda: 0 if not CL.Check([Build()], "report.txt")["fails"] else 1)`:
freecadcmd swallows tracebacks and exit codes, and `Main` keeps both (output prints above FreeCAD's banner).
Then either `CL.Check([S])` in the same process, or `S.export(folder)` (one BREP per solid and
`manifest.json`) and `CL.Check([CL.Load(folder_A), CL.Load(folder_B)])` for the combined run.
Ids are unique across all subs (the prefix makes them so). One mover is predefined and shared: `fixed` (the
frame, the bench, the gantry members); every other mover id carries the prefix. The frame and the gantry mount belong to
A (integration); B references A's ids only in its own `contact()` and `fastener()` entries.

## 1. Parts

`S.part(id, label, kind, proc, mat, solid, mover, stock="", vendor="", pn="", located_by=None,
tol=None, bends=0, flange_max=0.0, note="")`

- `solid`: a `Part.Shape` (one solid, or a compound of solids for a bought assembly) in its
  mover's frame, **with every hole already cut** by the subassembly from its own hole table (2).
  The checker never cuts a hole from a screw. Declare the part's holes first, then
  `solid=CL.CutHoles(raw, S.holes_of(id))`.
- `qty`: instances the part stands for in the BoM (default 1; each placed copy is better its own part).
- `kind`: free text for the report only (`frame`, `plate`, `carriage`, `rail`, `block`, `motor`,
  `screw`, `nut`, `bearing`, `coupling`, `switch`, `stop`, `spring`, `magnet`, `cable`, `ref`).
  **The checker never excludes anything by kind.** `ref` parts (the gantry members, keep-outs, the
  head envelope) are still checked against every non-ref item.
- `proc`: `laser` (SendCutSend sheet), `bend` (SendCutSend sheet, bent), `print` (P1S), `cut`
  (stock cut in house), `machined`, `bought`, `ref`.
- `mat`: `5052-H32`, `6061-T6`, `PETG`, `PETG-CF`, `304 SS`, `303 SS`, `alloy steel`, `brass`,
  `CRS 1008`, `NdFeB`, ... (density table in the lib; an unknown material is a FAIL).
- `stock`: the gauge for laser/bend (".080 in"), the bar or profile for cut ("2020 L 342.9").
- `vendor`, `pn`: the orderable part number, or `pn="NO_PN"` with the reason in `note`.
- `located_by`: the id of the part this part is located on (for the tolerance chain, 6).
- `tol`: the part's surface position uncertainty in mm; `None` takes the process default (6).
- `bends`, `flange_max`: for `bend` parts, the number of bends and the longest flange (angle term).

## 2. Holes (the hole table, independent of the screws)

`S.hole(id, part, p, axis, dia, depth=None, op="clear", size="M3", purpose="")`

- `p`: the hole's entry point on the part's surface, in the part's mover frame; `axis`: unit vector
  into the part; `depth=None`: through.
- `op`: `clear`, `csk`, `cbore` (add `cbore=(dia, depth)`), `tap`, `thread` (a bought part's own
  thread: give `thread_len`), `insert` (heat-set: give `insert=(pn, length)`), `pem` (give
  `pem=(pn, thread_len)`), `slot` (give `slot_len`, along `slot_dir`), `pilot`, `pin`.
- The checker probes every record against the solid: the hole's bore must be empty and walled
  (metal 1.0, print 0.8 to the outside or the next hole: `build_belt_elevator.py` `HoleWallMetal`,
  `HoleWallPrint`), and its diameter must suit its op and size (clear: ISO 273 fine to coarse; tap:
  the ISO 2306 tap drill +-0.1; insert: the insert's hole). A hole no fastener uses needs `purpose`.

## 3. Fasteners

`S.fastener(id, size, kind, L, p0, d, mover, stack, end, washers=(), load_N=None, note="")`

- `kind`: `shcs`, `bhcs`, `fhcs`, `lowhead`, `setscrew`, `stud`. `L`: length under the head (the
  overall length for `fhcs` and `setscrew`). `p0`: the head's seat point; `d`: unit direction into
  the joint. Heads are ISO 4762 / 7380 / 10642 / DIN 7984 from `build_belt_elevator.py` `FastData`.
- `stack`: the clamped parts in joint order, each `(part_id, hole_id)`; the hole must belong to that
  part. `end`: where the thread ends, one of:
  `("tap", part, hole)`, `("thread", part, hole)`, `("insert", part, hole)`, `("pem", part, hole)`,
  `("nut", "ISO4032")`, `("nylock", "ISO7040")`, `("tnut", part, slot_hole, nut_pn)` (the slot record,
  6.2 wide, as the hole; `nut_pn` a hammer-head nut of section 10, today `"HNTAP5-5"`). The slot's
  depth and the nut's thread come from section 10, never from the joint: the v1.1 form with its own
  numbers is a CONFLICT. A screw and every part it joins sit on one mover, or it is a FAIL.
  A nut is placed by the checker on the far face of the last stack part, on a washer.
- `washers`: `("head", size)` and/or `("nut", size)` (ISO 7089 from `NutWasher`).
  `p0` stays the head's seat. With a head washer that is the washer's top face, so the first stack part
  starts one washer thickness under `p0`, and `L` still counts from `p0`. A `p0` left on the part is a FAIL.
- A flat head (`fhcs`) has `p0` on the part's surface. It FAILs if material stands inside its cone, if its
  countersink does not bear on the cone, or if it stands more than 0.05 proud.
- An id names one thing. A fastener or payload with a part's id is a FAIL.
- `load_N`: the joint's tension per screw when known; then the strip check runs (4).
- A fastener rides its own `mover`. Its head, shank and nut are items in every overlap check.

## 4. Thread engagement (the converse check; rules from `build_belt_elevator.py`)

Engaged length `Le` = the length of the screw inside the threaded member, less one pitch of lead-in
(`Mat["LeadIn"]`). Required:
- `tap`, `thread`, `insert`: `Le >= 1.5 d` in aluminum, brass, printed parts and inserts, `Le >= 1.0 d`
  in steel (the storage lead's "M3 in a bracket engaged >= 4.5"), capped at the member's own thread
  length less one pitch for inserts and PEMs; and the tip at least 0.5 short of a blind hole's floor.
- `nut`, `nylock`, `pem`: the tip at least `NutProtrude` = 2 pitches past the nut's far face (`NutScrewL`).
- `tnut` (hammer-head, section 10): the tip reaches the end of the nut's thread (full thread; the slot
  leaves no room to protrude), and stays 0.2 short of the profile's core, 6.1 under the slot face, so
  the screw does not bottom. Example: M5 x 8 through a 3 mm bracket leg ends 5.0 under the face, at
  the end of a 5.0 thread and 1.1 off the core; M5 x 10 bottoms (FAIL). A joint that cannot protrude declares
  `note="protrude blocked: <why>"` and then needs the tip at least 1 pitch past the far face.
- With `load_N`: strip `pi d Le / 2 x 0.58 x yield` at least `1.3 x load` (`StripSF`).
- The screw's shank must not touch a `clear` hole's wall; in its threaded member the overlap must not
  exceed the thread's own annulus over `Le` plus 5 %; its head must seat on the first stack part.

## 5. Movers, states and sweeps

`S.mover(id, parent=None, joint=("fixed",) | ("prismatic", axis) | ("revolute", point, axis),
pos_tol=0.2, drive=None)`

- A part's solid is in its mover's frame; a joint value 0 is the solid as given.
- `drive`: for every motor-driven mover, `dict(motor=part_id, kind="leadscrew"|"belt"|"servo",
  lead=2.0, dm=7.0, starts=1, speed=mm_s, accel=mm_s2, curve="17HS08-1004S", current_A=0.5,
  home=(switch_part, stop_part, flag_part, home_state), ends=(stop_low_part, stop_high_part),
  extra_mass_g=0, friction_N=0, brake=False)`. A mover that homes in mid travel gives
  `home_edges=[(switch_part, flag_part, joint_value), ...]` in place of `home`: 0.5 to one side of each
  value the flag must press the switch, and 0.5 to the other side it must not. A driven mover with no `home` or no `ends` is a FAIL
  (it cannot home, or it runs off its screw). At `home_state` the flag (a part on the mover) must
  touch its stop within 0.02, and the home value must be the lowest or highest joint value of all
  states; at every other extreme state the flag keeps 0.3 to both end stops. List the flag and
  switch as a contact with the plunger overlap you designed. For `leadscrew` drives the checker
  computes the moving mass from the solids (densities in the lib, payload densities ASSUMED), the
  torque at mu 0.15 and 0.20, the motor's torque at speed from its cited curve, and fails a margin
  under 1.5; a vertical screw must self-lock with margin (needs mu over 0.10) unless `brake=True`.
- `S.state(key, title, joints={mover: value}, payloads={payload_id: (carrier_mover, local_placement)})`.
  Every mover not named keeps 0. Every state is checked in full.
- `S.sequence(name, [state keys])`: the motions. Between two consecutive states each joint is
  interpolated linearly in joint space, and each payload rides the carrier named in the later state.
  The checker refuses a sequence in which a payload's world placement jumps at a hand-off
  (over 0.01 mm). Pure translations are tested exactly: the mover's items are swept (the item
  united with the prisms of its leading faces, each round face split where it turns over along the
  travel), one distance gives the least gap over the whole motion, and a body wholly inside another
  is a clash. Planes, cylinders, cones and spheres are exact, and
  a gap within 0.1 of its limit is measured again on the moving part itself. A free-form face that turns over along
  the travel is bounded by a 0.01 mesh, and a gap to it is given less 0.01. Motions with a revolute joint are split into 10 deg pieces and sampled adaptively: an
  interval is split until the gap lower bound (least sampled gap less half the largest point travel)
  clears the rule; at 0.05 of travel the bound may sit 0.025 under the rule (the stated slack), and
  past 600 samples per pair the interval is UNPROVEN, a FAIL.
- Two parts that touch while they move relative to each other (a block on its rail, a tray on a
  rail) must be a listed contact (7): an unlisted touch cannot be proved clear while it moves.

## 5a. The states a check must contain

The checker compares every pair of items, but only where a state or a motion brings them together. A post
that stands in a full stack is found only in a state with the full stack. So the important conditions are
declared, and the checker verifies each one against the model.

- `S.rest(key)`: the state this sub stands in while another sub moves. Give the fullest one: B's rest
  state holds both full stacks. In a combined run its joints and payloads are added to every state that
  only other subs define. A sub with payloads or movers and no rest state is a FAIL there.
- `S.cover(name, states=[], payloads=[], count=None, joints={}, swept=None,
  carrier=None, why="")`: a condition that
  must have been looked at. Some state (or each state in `states`) must hold the `joints` and at least
  `count` of the `payloads`. Payloads are exact ids, or `"B/cF*"` with a count. With
  `carrier`, only payloads riding that mover count. With
  `swept=(mover, low, high)`, motions under that condition must cover the whole range, together: a mask on the fork's
  B seat may cover one part and a mask on its A seat the rest.
- `drive["travel"] = (low, high)`: the mover's whole working travel, the lowest slot included. The states
  must reach both ends.

`Check([A, B], ..., profile="X1")` runs the whole tower and requires these covers by name:

| Cover | Owner | Must hold |
|---|---|---|
| `fresh_stack_full`, `spent_stack_full` | B | 41 cartridges each |
| `deck_travel_past_full_stacks` | A | all 82 cartridges, `swept` over the deck's whole travel |
| `deck_travel_with_B_mask`, `deck_travel_with_A_mask` | A | 1 mask, `carrier` the fork, the fork at that mask's own home, `swept` over the deck's whole travel |
| `slot_<rack>_<slot>_lift` | A | the fork at full depth, the deck `swept` from the insertion to the raised height |
| `slot_<rack>_<slot>_empty` | A | 3 times, the empty fork `swept` from full depth to its home: the deck at the insertion height, and at the lowest and highest height of the lower recovery band |
| `slot_<rack>_<slot>_mask` | A | 3 times, 1 mask, `carrier` the fork, `swept` the same way: the deck at the raised height, and at both ends of the upper recovery band |
| `head_press_path` | A | the head's joints at the press |
| `deck_travel_during_press` | A | the head there, `swept` over the deck's whole travel |
| `fork_travel_during_press` | A | the head there, 1 mask, `carrier` the fork, `swept` over the fork's whole travel |
| `head_at_fresh_pick`, `head_at_spent_release` | A | twice each, the head down at that stack, the deck as high as the rule allows: with an empty fork, and with a mask waiting on it |

- `<rack>` is `B` or `A`; `<slot>` is `lowest`, `middle` or `top`. The slots between repeat at the same
  pitch, so they need no state of their own.
- **The press path:** the head comes down at one point and slides to others. Model it as one `ref` part, the
  volume the head sweeps over the whole path, on the head's mover. Then one state stands for all of it.
- A mask leaving its slot is checked against its own rack's ties because every pair is checked: do not
  list a contact between a mask and a tie.

## 6. Payloads and tolerances

`S.payload(id, kind, solid=CL.Mask() | CL.Cartridge(), tol=0.2)`: the real solids from
`tools/build_filter_cartridge.py` (built into `payloads/` by `make_payloads.py`). Each instance is its own payload.

- Every payload keeps **2.000 nominal** to every item except its listed contacts (7). No allowance:
  1.9995 is a FAIL.
- Worst case = nominal less the two sides' tolerance chains: each side's own `tol` plus every part
  on its `located_by` chain, plus each mover's `pos_tol` when the two sides are on different movers.
  Defaults (all ASSUMED, listed in the report's OWED as measurements): laser 0.13, bend 0.13 +
  0.25 per bend + `flange_max x tan 1 deg`, print 0.20, cut 0.5, machined 0.05, bought 0.10.
- Worst case at least **1.0**, or FAIL. The report gives nominal and worst case for every payload pair
  under 3.0.

## 7. Allowed contacts

`S.contact(a, b, reason, max_mm3, states=None)`: one per pair of exact ids. No patterns, no kinds.
Generate long lists in code if you must; each entry is still one explicit pair.
- Every listed pair is still measured in every state and sweep; over `max_mm3` is a FAIL; the
  report gives each pair's largest volume, and a pair that never touches is reported as unused, with
  its least gap. A guide (a stack in its rods) shows up there with its play.
- A payload's contacts are its seat only (its fork tines, its stack neighbors, its lift follower).
  A seat the payload leaves and returns to is an engagement (7a), not a plain contact.
- A screw needs no contact entry for its own stack (4 sets its allowance); every other overlap of a
  screw, including screw against screw, is a FAIL unless listed.

## 7a. Engagements: a carrier and its own payload

`S.engage(carrier, payload, reason, max_mm3, engaged_states, approach_min)`: one pair of exact ids
(the tine and the one mask it lifts; each comb pin and the one mask that rests on it).
- In `engaged_states` the pair is a listed contact: overlap at most `max_mm3`. This also covers any
  motion that starts or ends in one of those states (the seating and the lift-off).
- In every other state, and in every motion whose two end states are both outside them, the pair
  needs a positive gap. The nominal gap less both tolerance chains (section 6: each side's process
  tolerance, its `located_by` chain, and the `pos_tol` of the movers they do not share) is the worst
  case. A worst case at or under `approach_min`, the stated allowance (0 or more, required), is a
  FAIL, and so is any overlap there.
- The 2.0 payload rule does not apply to that one pair. It still applies to every other item: the
  masks above and below, the tine against the neighboring masks, and the neighboring slots' comb pins.
- A hand-off needs a state where both carriers touch the payload: the comb's engaged states and the
  tine's must share it, and the payload's world placement must be the same through it (section 5).
  The order is approach, touch, lift, out.
- The report lists every engagement with its least nominal gap and worst case outside its engaged
  states (section ENGAGEMENTS).

## 8. Margins, conflicts and OWED

- `S.margin(id, value, required, unit, inputs=[(name, value, source, basis)])`, `basis` one of
  `MEAS`, `VENDOR`, `CALC`, `ASSUMED`. Below `required` is a FAIL whatever the basis. The lib's
  `MotorMargin`, `EulerMargin`, `TabMargin` compute the usual ones; the checker also computes the
  motor margin itself for every `drive`.
- `S.param(name, value, unit, source)`: a shared number. The same name with two values across subs
  is a CONFLICT.
- `S.conflict(text, issue="")`: a known design clash. Never OWED.
- `S.owed(text, kind, blocks=[check ids])`, `kind` one of `measure`, `vendor`, `drawing`,
  `print_test`, `bench_test`. If any check it blocks fails, the item is reported as that FAIL.
  A design clash filed as OWED is rejected and reported as a CONFLICT.

## 9. BoM fields (read by `x1_bom_lib.py`)

Part number conventions the BoM understands: a HIWIN rail with one block is `MGN12HZ0C-<length>-1`
(an unlisted length gets a QUOTE line); a `cut` part names the stock it is cut from by a
length-priced part number (`4143N19`), and the BoM packs the cut lengths into stock lengths; a
fastener's `pn` is optional (the lib knows the read packs and kits by size, kind and length).
- A part bought inside another line (a rail's block, a screw's nut, a pair's second half) takes
  `pn="with <that line's pn>"`. It costs $0. If no line orders that pn, or the line brings too few, the
  BoM flags a FAIL (BUNDLE_MISSING, BUNDLE_SHORT).
- The repo's own part-number text finds its price. A base number with a variant in words
  (`6133N11 (8 mm bore)`) is priced as the base number and flagged PN_VARIANT.


From the parts: `vendor`, `pn` (or `NO_PN`), `proc`, `mat`, `stock`. From the fasteners: size,
kind, length, and the nut, washer, insert, PEM or T-nut each ends in. Lines the model does not draw
go in `S.bom_extra(group, part, pn, vendor, qty, unit, note)`. Prices come from the lib's price book
(the vendor pages read on 2026-12-11 first, then the repo purchase BoM); a line with no price is reported
UNPRICED, never zero.

## 10. Shared parameters (single source: `x1_check_lib.Shared`, `TNuts`)

Read them from the lib (`CL.Shared["Slot2020Lip"][0]`); never retype them. A sub that states one of
these names with another value (`S.param()`), or builds a T-nut joint with its own slot numbers, is a
CONFLICT.

2020 rail on hand (IXGNIJ, 6 mm slot), from a measured drawing,
2026-12-11. These are measured values, not assumed:

| Name | Value |
|---|---|
| `Slot2020Opening` | 6.2 |
| `Slot2020Lip` | 1.8 |
| `Slot2020Depth` | 6.1, outer face to the core |
| `Slot2020UnderLip` | 4.3 |
| `Profile2020Core` | 7.8 |
| `Slot2020Chamber` | 11 wide |
| `Slot2020WallDeg` | 45 |
| `Profile2020Bore` | 5 |

`CL.Profile2020(axis, a0, a1, c1, c2)` builds the profile from these numbers.
- The drawing gives the chamber's width and wall angle but not where the wall meets the core, so the
  builder places that corner itself.
- The corner voids are not modeled: the profile is solid there, which is conservative for clashes.

T-nuts: **M5 hammer-head only.** Roll-in and ball-spring nuts are loose in this rail, and a joint
that names one FAILs.
- `HNTAP5-5` is the candidate: thread 5, body 8 x 15, neck 5.8.
- Its thread length (5.0) and its thread start (0.0 under the slot face, neck flush) are ASSUMED,
  and every report lists them as OWED until the kit nut is measured.

