> **Superseded by `docs/head/INTERFACE.md`.** Archived draft of 2026-11-23 from the source repository's `filter_mask/INTERFACE.md`, kept as written. Paths in it are the source repository's layout.

# Head and filter/mask interface (draft for Wonjin's review)

Where Wonjin's head (ring, legs, pad, release tips) meets Anatol's filter cartridge and mask. Each side can
change freely away from these numbers. A change to one of them needs both of us.

Frame:
- head axis at the origin, z up;
- angles counterclockwise from machine +X, seen from above;
- "ring face" is the underside of the head ring that the cassette or cartridge sits against.

Head numbers were measured on the v33 assembly STEP (`RMR210_v33_step1_stack_preview`). Filter/mask numbers
come from `tools/build_filter_cartridge.py`.

## What the head provides today (v33)

| Feature | Value |
| --- | --- |
| Ring at the face | r 43 to 56 (bore Ø86, OD Ø112) |
| Pick magnets | 6 positions at r 51.5, at 50/70/170/190/290/310 deg, each two 6 x 1.75 discs; magnet face 1.375 above the ring face (0.6 floor + 0.8 spacer) |
| Legs | 3 at 60/180/300 deg, reach about r 82, bottoms 0.675 below the ring face |
| Ring-to-leg magnets (kc1) | r 61.3 at 65.6/185.6/305.6 deg |
| Release tips (ball transfers, Ø8) | r 54.1 at 41.1 and 221.1 deg; ball bottom 0.33 below the ring face in the stack preview, 7.51 above it (retracted) in the v33 machine assembly |
| Pad (Ecoflex) | Ø80 body, contact face about Ø61, tip 5.9 below the ring face; the Ø80 body starts about 3.5 above the tip |

## What the filter/mask side provides

| Feature | Value |
| --- | --- |
| Cartridge body | OD 100.4; clamp sleeve bore Ø78; 4.762 tall from its bottom to the plate top |
| Plate (pick target) | G90 galvanized steel 0.030 in (0.762), ID 92, OD 109, on top of the cartridge; its top face sits on the ring face |
| Filter | Ø90 PTFE, band r 39 to 45 clamped; CNT area Ø75 |
| Cartridge stack pitch | 4.762 |
| Mask frame | bore Ø101.4 (0.5 lead-in chamfer), OD Ø112, top 3.534 above the mask bottom |
| Stencil | ThinMask_20261016: 0.5 thick at the rim, 0.1 over the Ø75 CNT area; two L-shaped electrode openings, 1700 mm^2, reaching r 33.3 |
| Mask ears | 3 at 0/120/240 deg, out to r 62, 9 wide; a Ø4 steel ball in each at r 58.5, centre 3.134 above the mask bottom (top 5.134) |
| Weak magnets in the mask | 3 x 2 mm at r 53.0, 60/180/300 deg, flush with the frame top; they pull the mask up to the plate |
| Held position | ring face 5.462 above the mask bottom; cartridge bottom 0.7 (0.2 above the stencil rim); filter top 4.38 below the ring face; CNT film 0.76 above the thinned stencil |
| Stored combo (mask + cartridge) | 5.462 pitch (the ring face height: the next mask rests on the plate); latch magnets 3 x 2 mm at r 53, 90/270 deg, in the mask bottom; release slide +10 mm in Y |

## Changes the head would need (proposed)

1. **Ball pairs for the mask.**
   - Add three lobes to the ring at 0/120/240 deg, out to at least r 62.
   - Each lobe carries a tangential pair of Ø4 steel balls at r 58.5: centres ±2.83 mm apart tangentially, 0.5 above the ring face, so each ball protrudes 1.5 below it.
   - Each pair holds one mask ball with contact normals 45 deg from vertical, six contacts in all.
   - These angles are 60 deg from the legs and clear of the kc1 tabs.
2. **Pad height and width.**
   - At rest the pad tip must stay at least 0.5 above the filter, so no lower than 3.9 below the ring face. Today it is 5.9 below, so it needs to rise 2.0 or more.
   - No part of the pad within about 6 of its tip may be wider than Ø76, because it presses through the Ø78 sleeve bore.
   - The contact face has to cover the electrode openings, which reach r 33.3. The v33 pad covers 86 % of their area at its tip and 96 % from 1 mm up. About 74 mm^2, mostly inside its central Ø19 cavity, is never pressed. So the face needs to cover r 0 to 33.3 with no relief over the openings, within the Ø76 limit.
3. **Release tips.**
   - At r 54.1, a tip's Ø8 ball covers r 50.1 to 58.1, half off the plate (r 46 to 54.5).
   - Either move the tips to r 50 or less, or the plate grows to OD 112 (r 56) on this side. Say which.
   - Superseded by the stepped release below (agreed 2026-11-19): an arc foot on each rod replaces the ball transfer, and its upper step reaches 2.0 mm onto the plate.
4. **No change needed:**
   - The pick magnets all land fully on the plate ring.
   - The leg angles stay; the storage layouts' clearances (3 to 5 mm to neighbours) assume legs at 60/180/300.

## Proposal: lobe hold and a stepped release with two arc feet (2026-11-19)

**Why.** A first bench piece showed the mask's three 3 x 2 mm weak magnets cannot lift it off a pressed layer.
They pull the mask up to the cartridge plate across 1.17 mm: at most about 1.0 N for all three (N52 against ideal
steel, surface-charge estimate). They cannot simply grow, because the latch magnets that keep a mask on its pile
must out-pull them and have only about 3.2 mm of radial room under the plate ring.

**What (agreed with Wonjin, 2026-11-19).** The head holds the mask itself, with magnets in the ball lobes.
Stepped pushers release the two in order: each foot's lower step lands on the mask's push flange and pushes
the mask down, then its upper step reaches the cartridge plate and pushes the cartridge off. Because the mask
always leaves first, by the height of the step, the mask and the cartridge can both be held as strongly as we
like: their holds no longer have to be balanced against each other. Anatol's refinement: keep the two push rods,
180 deg apart where today's tips are, and give each a foot that is an arc centred on the rod, so the load is spread along the flange and
the plate instead of landing on a point.

| Feature | Value |
| --- | --- |
| Ring lobes (2-05P) | 3 at 0/120/240 deg, r 55.4 to 66.5, 14 wide, the ring's full 9.75 height (6 tall without the lead-in), widened from r 61 out to r 68.0 to 16.8 wide to carry the lead-in fingers; the ball pairs of change 1 above (Ø4.4 pockets with a 90 deg conical seat that sets each ball's height; the mask's ears use 120 deg), plus a 3 x 2 mm magnet flush with the face at r 63.5 (pocket Ø3.4) |
| Mask ears (7-02) | out to r 66.5; a 3 x 2 mm magnet on a boss at r 63.5, its top 0.33 below the ring face when held |
| Lobe hold | about 2.4 N per lobe, 7.2 N in all with 3 x 2 mm magnets (facing N52 pairs at 0.33 mm, upper bound) against 1.0 N for the weak magnets; the weak magnets go |
| Mask push flange (7-02) | the frame top, 1.928 below the ring face, widened to r 58.8 all the way round except 78 to 102 deg (+Y), where the latch test seat's slide scale must stay visible. Its underside rises at 45 deg from 0.3 above the stencil face, so it never touches the layer and prints without support |
| Feet (2-11P) | two, one on each push rod, centred on it (41.14 and 221.14 deg), each a 20 deg arc. The lobe at 240 deg limits the arc next to rod B to about 20.6 deg; a 30 deg arc would need the ears and lobes turned. Drive, racks and rods stay as they are |
| Foot on the rod | a separate SLA part in place of the tip spacer 2-11 and the ball transfer: a Ø8 boss (the spacer's diameter, so it runs in the ring's tip notch) with a Ø5.0 socket for the rod's Ø4.8 shaft and a Ø3.0 hole for its Ø2.8 stud; its top sits where the spacer's top was. Assembly as today: the rod goes down through the carriage, then the foot slides onto it from below and is glued. There is no set screw: its Ø1.6 pilot printed too small in SLA, the glued feet held, and the rod may turn in its carriage (bench, 2026-11-23). The foot's corner at the counter-clockwise end is cut back to r 57.2 over 1.8 deg to clear the leg at 60 deg |
| Lower step | an arc from r 55.0 (plate OD r 54.5 + 0.5) to r 58.3 (0.5 inside the flange edge): about 65 mm^2 on the mask per foot, against about 7 mm^2 for a Ø3 pin |
| Upper step | an arc from r 52.5 to r 58.3: 2.0 mm onto the plate (r 52.5 to 54.5) |
| Step height | the lower step reaches 1.93 + S below the upper step, where S is the stage 1 travel. S = 4.0 for 3 x 2 mm lobe magnets: 5.93 |
| Retracted | the lower step 0.5 or more above the ring face, so nothing sticks out below it |
| Ring slots (2-05P) | one per foot, an arc from r 52.2 out through the outside edge, 20.7 deg wide, full height, centred on the rods. The upper step must reach the plate, which lies under the ring, so the slot cuts the ring there. The slot at 41 deg would cut into the pick magnet pocket at 50 deg, so that pick magnet moves to 56.1 deg (its pocket and spacer copied along the ring): 1.26 mm of ring stays between them. The pick magnets are otherwise where they were |

**Stage 1 against magnet strength.** After stage 1 the mask sits S below its seat, and the lobe pull left
at that distance is what the latch must beat on the pile. Two latch magnets give at most about 6.7 N flush,
2.2 N at the 0.5 mm recess and 0.88 N at 1.0 mm. A stronger lobe magnet needs a longer stage 1, which means a
taller step (all three lobes, N52, upper bounds):

| Lobe magnet | Hold | Left after S = 4 mm | 6 mm | 8 mm |
| --- | --- | --- | --- | --- |
| 3 x 2 mm | 7.2 N | 0.26 N | 0.09 N | 0.04 N |
| 4 x 2 mm | 11.9 N | 0.67 N | 0.25 N | 0.11 N |
| 5 x 2 mm | 17.0 N | 1.33 N | 0.54 N | 0.25 N |
| 6 x 2 mm | 22.2 N | 2.21 N | 0.97 N | 0.47 N |

Bigger lobe magnets also need a wider ear and lobe: the ear is 9 wide. The feet push in turn against the
mask's hold (stage 1), then the cartridge's (stage 2: six pick magnet pairs), so the drive has to deliver the
larger of the two, not their sum. Two diametral feet push through the axis, like the lobe hold, so with equal
forces the mask and the cartridge come off level.

**How the cycle uses it.**
- At the chuck no stage runs: the lobe magnets lift the mask off the layer with the cartridge.
- On the pile (combo-pile library), after the -10 mm slide that sets the latch, stage 1 runs while the head lifts,
  as in today's release (K15 to K17). The latch keeps the mask on the pile and the spent cartridge comes up.
- Over the spent-cartridge tube, stage 2 ejects the cartridge.
- Stage 1 should stop close to where the upper step meets the plate: a short stop leaves more pull on the mask
  (0.69 N after 2.5 mm with 3 x 2 mm magnets), and travel past it starts pushing the cartridge.

**Checks** (`tools/build_head_proposal.py`, run on the v33 assembly, with the reference feet):
- The lobes add no overlap with any head part; the added lobes pass the self-check on their own, and the
  ring reports no more findings than the 42 the imported ring already has.
- The lobe magnet is 0.330 from the ear magnet. The ring balls touch the mask ball. Nothing of ours overlaps
  the ring.
- Each ring slot keeps 1.26 mm of ring to the nearest pick magnet (the moved one); the moved pocket adds no
  overlap with any head part.
- Each foot's lower step is on the flange and its upper step 2.0 mm onto the plate. The lower step meets the
  mask after 2.43 mm of travel and the upper step meets the plate after 6.43, a stage 1 of 4.00.
- Each foot is one solid centred on its rod, and its socket fits the rod with no overlap. Foot and rod, swept
  10.4 mm down, touch nothing in the head (the drive's moving parts left out) and nothing of the cartridge
  before stage 2.
- `print/9_head_proposal/HeadProposal_LobeHold_top.png` shows the slots, feet, magnets and flange from above;
  `_sections.png` cuts through a lobe and through foot A on its rod at 41 deg; both predate the lead-in fingers. `HeadProposal_MagnetRoles.png`
  (`tools/draw_magnet_roles.py`) shows which magnet does what: a section through a lobe, a top view and a table
  of jobs and forces.
- The ring with its lead-in fingers is one solid and overlaps nothing in the head that ring 2-05 did not. The
  fingers clear the seated mask by 0.40 mm at the ear's sides (0.33 anywhere) and the head balls by 0.50. Turned
  over for the face-up print, the only faces over air are the 0.6 mm floors of the nine magnet pockets (six pick,
  three kc1); each is a full disc, with a 0.2 mm membrane over its Ø2 knock-out hole.

**Lead-in fingers (2026-11-23).** On the bench the balls seated well once they meshed, but a mask picked
up slightly turned did not mesh. The ball pairs alone pull an ear in only while its tangential error d satisfies
d < 2.83 - 4 sin(atan mu): 2.0 mm at mu 0.2, 1.0 mm at mu 0.5 (about 1 deg of clocking at r 58.5); mu is not
measured. Past that a mask ball sits on a head ball: the mask hangs 4.00 - 2.83 = 1.17 mm low and turned, its
frame top 3.10 below the ring face instead of 1.93, and each lobe pair pulls across 0.33 + 1.17 = 1.50 mm
instead of 0.33 mm (0.71 N instead of 2.46 N per pair). The bench measured "about 3 mm".

| Feature | Value |
| --- | --- |
| Part | part of ring 2-05P: a dry fit of the glued-on saddles worked (bench, 2026-11-23). Each lobe runs the ring's full height and widens to the fingers' outer faces, so the ring prints face up without supports (the magnet pocket floors bridge, see the checks). The saddles 2-13P (two cheeks, a back plate and a lip over each lobe, 0.15 glue gaps) remain, with `LeadInIntegrated` False, for a lobe ring without fingers already printed |
| Fingers | one each side of the mask ear, r 61.0 out to r 68.0, y 4.9 to 8.4 from the lobe centre plane: 0.4 clear of the 9 mm ear when the balls are seated, so the balls alone set the pose. Each finger hangs straight from the ring face. The push flange runs all the way round to r 58.8, so the fingers start 2.2 outside it and carry a 1.5 mm, 45 deg chamfer on their inner bottom edge |
| Lead-in | straight to 2.06 below the ring face, then a 30 deg chamfer (from vertical) to the tip, 4.46 below the face: 1.0 above the mask's bottom face, so a finger never reaches below the mask it holds. 30 deg because, when the head comes down on a mask lying on a pile, friction acts at the finger and under the mask (raised by the latch or stacked ear magnets): with one mu at both, the face steers only while atan(mu) < (90 - angle) / 2, so mu < 0.58 at 30 deg against 0.32 at 55 deg |
| Capture, measured | `LeadInSweep` offsets the ear region of the seated mask, raises it from 6 mm below its seat and records its first contact. Steered or clear: tangential 1.5 mm (2.0 lands on the tip), a turn of 1.0 deg (2.0 lands on the tip), radial 4.0 mm. The ball pairs alone take about 1.0 mm tangential at mu 0.5 |
| Why so little | the ear must be steered within 1.0 mm before a mask ball can land on a head ball (ear top 3.10 below the face), and the finger tips stop 4.46 below it. That leaves 1.36 mm of rise: capture is about 1.0 + 1.36 tan(angle), 1.8 mm at 30 deg and 2.9 mm at 55 deg. The friction limit and the vertical room pull opposite ways, so the fingers add about 0.5 to 0.8 mm |
| Neighbours | the next mask down stays 1.33 below the finger tips in a combo pile (pitch 5.462) and 1.00 in the bare library (pitch 5.134); rod B's foot slot ends about 0.7 deg (0.7 mm) from the lead-in at 240 deg, and the foot sweep runs against the ring with its fingers |

**Alongside the fingers**, two cheap changes add capture:
- Lower the ball friction: the ball capture grows to about 2.4 mm at mu 0.1 (a drop of oil or dry PTFE on the balls).
- Keep the masks clocked in storage: the head never turns, so a mask placed by it and held by a key in its pile
  or tower seat comes back within the ball capture.

**Open, for Wonjin.**
- The lobes with the lead-in: the ring's full height, 16.8 wide from r 61 out to r 68.0, with fingers 4.46 below the face.
  Nothing in v33 sits over them (the first part above is 41 mm higher, and the pusher drive swept 12 mm down
  never reaches them), and the ring's back is one flat plane, so the ring prints face up.
- Face up, your 0.6 mm magnet pocket floors print as bridges, with a 0.2 mm membrane over each knock-out hole.
  Is that acceptable, or should the floors stay on the bed?
- The stroke: stage 1 ends 6.43 mm below the retracted pose, and stage 2 needs a few mm more to clear the pick
  magnets. The v33 files show the tips 7.84 mm apart between retracted and set out.
- Moving the pick magnet at 50 deg to 56.1 deg, with 1.26 mm of ring left to the slot.
- Which way do the lobe magnets face? The ear magnets go marked face up; the head's must attract them.

**Not yet measured.** The layer's adhesion to the stencil decides how much hold is enough. RMR's latch test
README, section "Lobe hold variant", has the bench checks (L1 hold, L1b residual, L2 lift off a layer, L3
push-off by hand).

## Open decisions

- **Pick target.**
  - Option A, the cassette: mask frame 2-10 with six M3 nuts, clamp ring 2-09, the filter clamped onto the mask.
  - Option B, the cartridge: the filter clamped in its own cartridge, picked by its galvanized steel plate, with a separate reusable mask.
  - The two do not share a ring face, so pick one.
- **Storage.**
  - With the cassette: return stacks R1 and R2, 20 per stack.
  - With the cartridge: a cartridge column on the filter feeder plus a mask library. The proposal is combo piles held by latch magnets, and test 8-xx checks it.
- **Ownership.** If option B is chosen, 2-09 and 2-10 move to `filter_mask/` and the head keeps the ring, legs, pad and tips.
