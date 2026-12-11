> **Superseded by `docs/head/INTERFACE.md`.** Archived draft of 2026-11-23 from the source repository's `filter_mask/README.md`, kept as written except one repository path, given here as "this repository". Paths in it are the source repository's layout.

# Filter and mask system

Anatol's part of the RMR 210 redesign: the filter cartridge, the stencil mask, and the bench test for a
stored mask library. Wonjin's head design is in the rest of this repository.

`INTERFACE.md` is the contract between the head and these parts: what each side provides at the ring face,
the changes the head would need, and the decisions still open. Please read it before changing the ring,
the pad or the release tips.

## Folders

| Folder | Contents |
| --- | --- |
| `print/6_filter_cartridge/` | cartridge body, bayonet collar, collar spanner, galvanized steel plate (laser DXF), printed plate stand-in |
| `print/7_mask/` | the mask: the ThinMask_20261016 stencil (0.5 mm rim, 0.1 mm over the Ø75 CNT area, two L-shaped electrode openings) in a Ø112 frame with three ball ears |
| `print/8_latch_test/` | latch test for the combo-pile mask library: three test masks, a pull tool, a pile seat, an acrylic base; 8-07 to 8-10 are the lobe hold versions |
| `print/9_head_proposal/` | **proposal for Wonjin, not a change to his design:** ring 2-05 with three lobes (ball pairs and a magnet each) and an arc slot for each of two stepped arc feet (20 deg, centred on the push rods at 41 and 221 deg; one pick magnet moved from 50 to 56 deg), with lead-in fingers on each lobe, plus the feet that go on the rods, for the lobe hold mask; `INTERFACE.md` gives the step numbers; top view and sections in the PNGs |
| `assembly/` | `filter_mask_interface_reference.step`: cartridge, filter, mask, balls and magnets in the held position, z = 0 at the mask bottom, ring face at z = 5.462. `HeadProposal_LobeHold.FCStd`: the whole v33 head with the proposal, head frame, in groups: the proposed ring, the two arc feet, ring balls and lobe magnets; our lobe hold mask, cartridge, filter and magnets; Wonjin's head; the pusher drive with the push rods the feet sit on (purple); the tip spacers and ball transfers the feet replace (hidden); his original ring (hidden) |
| `tools/` | `build_head_proposal.py`: builds and checks `print/9_head_proposal/` and the model from the v33 assembly and the RMR generator; `style_head_proposal.py` (run with the FreeCAD GUI) colours the model's groups; `draw_magnet_roles.py` (matplotlib) draws `HeadProposal_MagnetRoles.png` |

Every magnet pocket is 0.4 mm over the magnet's diameter (Ø3.4 for a 3 mm disc, Ø6.4 for 6 mm); at 0.2 mm the
magnets had to be hammered in. Glue them with CA.

Every ball pocket in 7-01 (v04), 7-02 (v03) and 2-05P is Ø4.4 for a Ø4 ball and ends in a conical seat (120 deg in
the masks, 90 deg in the ring): the ball rests on the cone, which sets its height and centres it. The earlier Ø4.15
press-fit pockets left the CA nowhere to go, and the balls stood proud (bench, 2026-11-23).
- Drop each ball in and press it onto its seat first; then run a medium (gap-filling) CA in at the rim. Never put
  glue in the pocket before the ball.
- Gauge each ball after the glue cures: a ring ball stands 1.50 below the ring face, a mask ball 1.60 above the mask
  frame top. The sum, 3.10 less the 1.17 the coupling takes up, is the 1.93 between the frame top and the ring face.
- The latch test pull tool (8-04, 8-07) keeps its Ø4.15 press-fit pockets.

File names follow this repository's pattern, `ID_Part_version_Npcs_process`. Each part has a STEP, an STL
and a preview picture. `N0.4` and `N0.2` mean FDM with a 0.4 or 0.2 mm nozzle. `laser` means a laser-cut flat part (DXF).

## Print and cut list

| ID | Part | Pieces | Process | Notes |
| --- | --- | --- | --- | --- |
| 6-01 | Cartridge body (clamp sleeve, bayonet grooves) | 3 | FDM, 0.4 mm nozzle | prints plate face down |
| 6-02 | Collar, locked gap -0.10 mm, printed lower jaw | 3 | FDM, 0.4 mm nozzle | the 0.3 mm jaw flange needs a 0.2 mm first layer and one 0.1 mm layer |
| 6-03 | Collar spanner (hand tool to turn the collar) | 1 | FDM, 0.4 mm nozzle | |
| 6-04 | Plate, G90 galvanized steel 0.030 in (0.762 mm), OD 109 / ID 92 | 4 | laser-cut metal (DXF) | magnetic pick target; SendCutSend stocks this sheet (their 304 stainless is not magnetic, 430 is not offered) |
| 6-05 | Plate stand-in, printed | 1 | FDM, 0.4 mm nozzle | fit checks only: not magnetic |
| 7-01 | Mask, ThinMask_20261016 pattern | 1 | FDM, 0.2 mm nozzle, smooth plate | prints stencil down; the thinned area needs a 0.1 mm first layer |
| 7-02 | Mask, lobe hold: ear magnets on bosses, push flange to r 58.8 for the head's stepped feet, no weak magnets | 1 | FDM, 0.2 mm nozzle, smooth plate | as 7-01; one 3 x 2 mm magnet per ear, marked face up |
| 8-01 | Latch test mask, magnet face flush | 1 | FDM, 0.2 mm nozzle | no dot on the frame top |
| 8-02 | Latch test mask, magnet face 0.5 mm up | 1 | FDM, 0.2 mm nozzle | one dot at 150 deg |
| 8-03 | Latch test mask, magnet face 1.0 mm up | 1 | FDM, 0.2 mm nozzle | two dots |
| 8-04 | Pull tool: stand-in for the head's ring face | 1 | FDM, 0.4 mm nozzle | six 6 x 1.75 magnet pairs, three Ø4 ball pairs, cord hub |
| 8-05 | Pile seat: holds one steel plate (6-04) flush | 1 | FDM, 0.4 mm nozzle | v03: OD 144, 0 to 10 mm slide scale grooved right of the +Y notch |
| 8-06 | Base, 1/8 in acrylic | 1 | laser (cut + engrave DXF) | v02: engrave file has the seat outline and a +Y arrow; the slide scale is on the seat |
| 8-07 | Pull tool, lobe hold: lobes to r 66.5 with a 3 x 2 mm magnet flush with the face | 1 | FDM, 0.4 mm nozzle | as 8-04 otherwise |
| 8-08 | Latch test mask, lobe hold, magnet face flush | 1 | FDM, 0.2 mm nozzle | no dot |
| 8-09 | Latch test mask, lobe hold, magnet face 0.5 mm up | 1 | FDM, 0.2 mm nozzle | one dot |
| 8-10 | Latch test mask, lobe hold, magnet face 1.0 mm up | 1 | FDM, 0.2 mm nozzle | two dots |
| 2-05P | Ring 2-05 v27 with three full-height lobes (Ø4 ball pairs, a 3 x 2 mm magnet and two lead-in fingers each), two 20 deg arc slots for the feet, and the pick magnet at 50 deg moved to 56 deg (proposal) | 1 | FDM, 0.2 mm nozzle, PETG | Wonjin's ring plus lobes (`..._lead-in_..._face-up` files). Prints face up: the STL is turned over, the ring's flat back on the bed and the fingers on top, with no supports. Face up, the 0.6 mm floors of the nine magnet pockets (six pick, three kc1) print as bridges; each carries a 0.2 mm membrane over its Ø2 knock-out hole, so it bridges as a full disc. Poke a membrane out only to use its hole. After the first print, check that the floors are flat (a magnet seated in a pocket should sit 0.6 below the face). Seat and glue the balls as above. A lobe ring without fingers, already printed, takes the glued saddles 2-13P instead (`build_head_proposal.py` with `LeadInIntegrated` False rebuilds that ring); its Ø4.15 pockets can stay: free the balls with a CA debonder, clear the old glue off the pocket floor (an 11/64 in drill, 4.37, turned by hand until its tip just touches the floor 2.5 mm in, and no deeper: the flat floor sets the ball's height), then seat and glue as above |
| 2-13P | Lobe saddle: the lead-in fingers as a separate part, only for a lobe ring without fingers that is already printed (proposal) | 3 | SLA, Clear V5 | glue over each lobe, lip on the lobe top, back plate on its outer end; prints with the lip's top on the bed |
| 2-11P | Foot: 20 deg stepped arc on push rod 2-12, in place of tip spacer 2-11 and the ball transfer (proposal) | 2 | SLA, Clear V5 | slides onto the rod from below; glue (no set screw since 2026-11-23); prints with its flat top on the bed |

Material is not specified yet. The body, collar and spanner have been printed on a 0.4 mm nozzle, and the
-0.10 mm collar gap was chosen from those test prints.

## Latch test (8-xx)

The combo-pile library stores each mask with its next cartridge already seated. Two 3 x 2 mm magnets in each
mask's bottom hold it to the steel plate of the combo below, and a 10 mm slide in +Y releases them. The test
measures whether one latch strength can do all three of these:
- hold the mask down while the head lifts the spent cartridge away;
- let go after the slide;
- leave the combo underneath in place.

The three masks differ only in how far the latch magnet face sits above the mask bottom (0.0, 0.5, 1.0 mm).
Each mask goes through these tests, most of them 10 times:
- strip (the latch holds) and latch pull-off (the latch force itself);
- release after the 10 mm slide, and double pick (the combo below stays);
- a slide scan from 0 to 10 mm, read on the scale grooved into the 8-05 seat;
- slide force, re-arm, and bare mask on bare mask;
- CNT storage contact, on the chosen mask only.

The recess is chosen by force margins, not by slide distance. The full procedure, assembly steps and results
sheet are in the RMR repository's `CAD/Filter Cartridge/Latch test/README.md`.

Parts to buy, with about 20 % spares:
- four 6-04 plates;
- fifteen 3 x 2 mm N52 magnets (exactly 2.0 mm thick: it sets the recess);
- twelve 6 x 1.75 mm magnets, or 6 x 2 / 6 x 1.5 (the tool pockets are open at the top);
- fifteen Ø4 chrome-steel balls;
- a force gauge with peak hold and 1 g resolution (a luggage scale's 10 g steps are too coarse).

## Where these files come from

Generated by `tools/build_filter_cartridge.py` and `tools/build_latch_test.py` in the RMR repository
(this repository, PRs #224, #226 and #228). Those scripts check every part (boolean self-check, overlaps,
clearances, the bayonet twist path, stacking, controls) and read every STEP back. Change the scripts and
re-export; do not edit these files by hand. Maintained by Anatol Gogoj.
