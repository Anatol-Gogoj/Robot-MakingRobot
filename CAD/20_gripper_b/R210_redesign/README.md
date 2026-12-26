# RMR 210 redesign (Gripper-B head, cassette, magazine)

This folder holds the CAD of the RMR 210 redesign: the Gripper-B head, the cassette and the stack magazine. It is CAD version v33 (assembly STEP) with the v34b mask frame (print files), dated 2026-11-16.

It is not the as-built machine. The machine as it is built and planned is in the groups 10 and up of `CAD/` (for example `CAD/16_head_interface/` for the head envelope that RMR checks against, and `CAD/18_machine_assembly/` for the whole machine).

## Designer and source

- **Wonjin Kim** designed the RMR 210 redesign: every file in this folder outside `09_head_proposal/`.
- The files come from his RMR 210 / Gripper-B work, shared with this project. They are copied byte-identical from that source at its state of 2026-11-16. Only the folder names differ, except for the archived bill of materials (see Archive).
- `09_head_proposal/` is Anatol Gogoj's head proposal, built on Wonjin's v33 head. RMR generates the [Clear V5 ring](#2-05p-clear-v5-ring) in `09_head_proposal/sla_ring/` from the imported PETG proposal.

The design of the head belongs to Wonjin. Change requests for it go to him, not to this folder.

## What is here

| Folder | Contents |
| --- | --- |
| `00_assembly/` | `RMR210_full_assembly_STEP.zip`: one STEP file, `RMR210_v33_machine_and_MAG_v04.step` (49.1 MB unzipped, 165 named and coloured components): the head at its working position over the plate, and the stack magazine 300 mm behind it. Unzip it before you open it; the unzipped STEP is not committed |
| `01_head_test_MG995/` | print STEPs 1-01 to 1-04: the head test with an MG995 servo |
| `02_head_and_cassette/` | print STEPs 2-01 to 2-15: the head and the cassette |
| `03_stand_ins/` | print STEP 3-S03: a stand-in for a bought part |
| `05_magazine/` | print STEPs 5-01 and 5-02: the magazine platforms. The source folder is `4_magazine`, but the parts carry 5-xx IDs, so the folder takes the ID group |
| `09_head_proposal/` | Anatol's head proposal (see below) |
| `renders/` | six CAD renders: `head_overview.png`, `magazine_overview.png`, `magazine_front.png`, `magazine_iso.png`, `magazine_top.png`, `magazine_R_platform.png` |
| `archive/` | `RMR210_BOM_ARCHIVED_2026-11-16.xlsx`, see below |

The print STEPs are in print orientation (bed at z = 0), in mm, z up. The STL files and preview pictures of the source are not copied: the STEP is their source. Any CAD program (FreeCAD, SolidWorks, Fusion, Onshape, Inventor) opens the STEPs.

The IDs of groups 1 to 5 and 9 are shared with the source, so the file names stay as they are there (`docs/layout/CAD_NAMING.md`, rule 1). A print file name is `ID_Part_version_Npcs_process.step`, where `Npcs` is how many to print.

The animation of one stamping cycle (pick, stamp, place on the return stack), `stack_cycle.mp4`, is not in git. It is an asset of the release [`r210-cad-2026-11-16`](https://github.com/Anatol-Gogoj/Robot-MakingRobot/releases/tag/r210-cad-2026-11-16).

## The redesign in short

- **Head:** a servo turns a pinion that moves two racks. The racks set two spring-loaded release tips out. A magnet ring holds the cassette, and three legs couple the ring to the head. The head stamps the cassette onto the polymer plate by moving down, then places it on a stack.
- **Cassette:** a printed mask frame with the stencil mask, a 90 mm filter, and a clamp ring that presses the filter on.
- **Magazine:** four columns of 2020 aluminium profile. Supply columns A and B sit on the filter feeder. Return columns R1 and R2 have fixed printed platforms (20 cassettes each, 40 per run), and the head goes down to the stack top.
- **Profile:** 2020 with a 6 mm slot (modelled 20.0 x 20.0, slot opening 6.2, slot depth 6.0). The R platform fits a 2020 from 19.6 to 21.0 wide with a slot at least 5.5 deep. A column guide needs a slot opening of at least 6.0, because the cassette tab is 5.8 wide.

## Print list

| Folder | ID | Part | Pieces | Process | File |
| --- | --- | --- | --- | --- | --- |
| 01_head_test_MG995 | 1-01 | Body: the head's main part (servo, racks and legs mount on it) | 1 | FDM, 0.4 mm nozzle, PETG | `1-01_Body_v24_O2_1pcs_N0.4_PETG.step` |
| 01_head_test_MG995 | 1-02 | Jig for the MG995 test servo on the gantry's Z axis | 1 | FDM, 0.4 mm nozzle, PETG | `1-02_Jig_MG995_v27_cut9_1pcs_N0.4_PETG.step` |
| 01_head_test_MG995 | 1-03 | Pinion for the MG995 test servo | 1 | FDM, 0.4 mm nozzle, PETG | `1-03_Pinion_MG995_v02_1pcs_N0.4_PETG.step` |
| 01_head_test_MG995 | 1-04 | Gauge: assembly tool that centres the body on the jig | 1 | FDM, 0.4 mm nozzle, PETG | `1-04_Gauge_MG995_tool_1pcs_N0.4_PETG.step` |
| 02_head_and_cassette | 2-01 | Seat: fixed cassette seat beside the plate | 1 | FDM, 0.4 mm nozzle, PETG | `2-01_Seat_1pcs_N0.4_PETG.step` |
| 02_head_and_cassette | 2-02 | Rack: driven by the servo pinion, sets the release tips out | 2 | FDM, 0.4 mm nozzle, PETG | `2-02_Rack_v24_O2_ext4.0_2pcs_N0.4_PETG.step` |
| 02_head_and_cassette | 2-03 | Carriage: holds a release tip and its spring | 2 | SLA, Clear V5 resin | `2-03_Carriage_v26_KO1.5_2pcs_SLA_ClearV5.step` |
| 02_head_and_cassette | 2-04 | Gripper top: guides the two racks | 1 | FDM, 0.4 mm nozzle, PETG | `2-04_Gripper_top_v32_wide_rails_1pcs_N0.4_PETG.step` |
| 02_head_and_cassette | 2-05 | Ring: holds the cassette with magnets | 1 | FDM, 0.2 mm nozzle, PETG | `2-05_Ring_v27_floor0.6_2x6x1.75_KO2_key_1pcs_N0.2_PETG.step` |
| 02_head_and_cassette | 2-06 | Top cap of the tip spring tube | 2 | SLA, Clear V5 resin | `2-06_Cap_top_v23_plug6_2pcs_SLA_ClearV5.step` |
| 02_head_and_cassette | 2-07 | Leg: three legs between the head and the ring | 3 | FDM, 0.2 mm nozzle, PETG, 5 mm brim | `2-07_Leg_v27_KC1_6x1.75_KO2_3pcs_N0.2_PETG_brim5mm.step` |
| 02_head_and_cassette | 2-09 | Clamp ring: presses the filter onto the mask (cassette) | 1 | FDM, 0.2 mm nozzle, PETG | `2-09_Clamp_ring_v29b_6bridges_tongues_D1.4_1pcs_N0.2_PETG.step` |
| 02_head_and_cassette | 2-10 | Mask frame: the cassette frame with the stencil mask (v34b: six M3 steel nuts in top pockets) | 1 | FDM, 0.2 mm nozzle, PLA | `2-10_Mask_frame_v34b_M3nuts_1pcs_N0.2_PLA.step` |
| 02_head_and_cassette | 2-11 | Spacer under the ball transfer (release tip) | 2 | SLA, Clear V5 resin | `2-11_BT_spacer_D8xD5.2x4.1_2pcs_SLA_ClearV5.step` |
| 02_head_and_cassette | 2-12 | Rod of the release tip | 2 | SLA, Clear V5 resin | `2-12_Rod_v07_setout7_D4.8_collar_D9_2pcs_SLA_ClearV5.step` |
| 02_head_and_cassette | 2-13 | Tube of the tip spring | 2 | SLA, Clear V5 resin | `2-13_Tube_v23_plug6_2pcs_SLA_ClearV5.step` |
| 02_head_and_cassette | 2-14 | Piston of the tip spring | 2 | SLA, Clear V5 resin | `2-14_Piston_v23_2pcs_SLA_ClearV5.step` |
| 02_head_and_cassette | 2-15 | Spacer under the ring magnets, 0.4 mm (four thicknesses; print the one in use) | 8 | SLA, Clear V5 resin | `2-15_Spacer_hold_D5.8x0.4_1notch_8pcs_SLA_ClearV5.step` |
| 02_head_and_cassette | 2-15 | Spacer under the ring magnets, 0.6 mm | 8 | SLA, Clear V5 resin | `2-15_Spacer_hold_D5.8x0.6_2notch_8pcs_SLA_ClearV5.step` |
| 02_head_and_cassette | 2-15 | Spacer under the ring magnets, 0.8 mm | 8 | SLA, Clear V5 resin | `2-15_Spacer_hold_D5.8x0.8_3notch_8pcs_SLA_ClearV5.step` |
| 02_head_and_cassette | 2-15 | Spacer under the ring magnets, 1.0 mm | 8 | SLA, Clear V5 resin | `2-15_Spacer_hold_D5.8x1.0_4notch_8pcs_SLA_ClearV5.step` |
| 03_stand_ins | 3-S03 | Stand-in for the bought ball transfer (until it arrives) | 2 | FDM, 0.4 mm nozzle, PETG | `3-S03_BallTransfer_dummy_real6mm_standin_v04_hole2.9_2pcs_N0.4_PETG.step` |
| 05_magazine | 5-01 | R platform: fixed platform of the return columns R1 and R2 | 2 | FDM, 0.4 mm nozzle, PETG | `5-01_R_platform_v05_2pcs_N0.4_PETG.step` |
| 05_magazine | 5-02 | Supply platform: adapter on the filter feeder. Its hole pattern was not confirmed: do not print | 2 | FDM, 0.4 mm nozzle, PETG | `5-02_Supply_platform_v03_2pcs_N0.4_PETG.step` |

The source has no 2-08. The hand steps (steel strips in the mask frame, magnets in the ring, tip assembly) and the bench tests are in Wonjin's design notes, which are not in this folder.

## 09_head_proposal: Anatol's head proposal

A proposal for Wonjin's head, not a change to his design: ring 2-05 with three lobes (ball pairs, a magnet and two lead-in fingers each) and two arc slots, plus the feet that go on the push rods, for the lobe hold mask. Its interface is now `docs/head/INTERFACE.md`.

| ID | Part | Pieces | Process | File |
| --- | --- | --- | --- | --- |
| 2-05P | Ring 2-05 v27 with three lobes (Ø4 ball pairs, a 3 x 2 mm magnet and two lead-in fingers each), two 20 deg arc slots for the feet, and the pick pocket beside the slot at 303.8795 deg in the print frame. Prints face up, with no supports | 1 | FDM, 0.2 mm nozzle, PETG | `2-05P_Ring_v27_lobes_lead-in_balls_3x2mag_arc_slots_proposal_1pcs_N0.2_PETG_face-up.step` |
| 2-11P | Foot: a 20 deg stepped arc on push rod 2-12, in place of tip spacer 2-11 and the ball transfer | 2 | SLA, Clear V5 resin | `2-11P_Foot_20deg_arc_on_rod_2-12_LM4.0_proposal_2pcs_SLA_ClearV5.step` |
| 2-13P | Lobe saddle: the lead-in fingers as a separate part, only for a lobe ring without fingers that is already printed | 3 | SLA, Clear V5 resin | `2-13P_LobeSaddle_ear_lead-in_30deg_proposal_3pcs_SLA_ClearV5.step` |

- `HeadProposal_LobeHold.FCStd`: the whole v33 head with the proposal, in groups (the proposed ring, the arc feet, the balls and magnets, the lobe hold mask and cartridge, Wonjin's head, the push rods, and the parts the feet replace, hidden).
- `HeadProposal_LobeHold_top.png`, `HeadProposal_LobeHold_sections.png`, `HeadProposal_MagnetRoles.png`: renders of the proposal.
- `tools/`: `build_head_proposal.py`, `style_head_proposal.py` and `draw_magnet_roles.py`, which made the files above. They are a reference and do not run here: they expect the source repository's layout and the RMR branch `claude/ball-pocket-seats`, which issue #518 ports.
- `archive/`: the drafts `INTERFACE_DRAFT_2026-11-23.md` and `README_DRAFT_2026-11-23.md` from the source, superseded by `docs/head/INTERFACE.md`.

The source's filter cartridge, mask and latch test files (groups 6 to 8) are not copied: RMR's own generators make them (`tools/build_filter_cartridge.py`, `tools/build_latch_test.py`). Its filter and mask interface reference STEP is not copied either: `CAD/16_head_interface/` (16-00) supersedes it.

### 2-05P Clear V5 ring

Print one [SLA ring](09_head_proposal/sla_ring/2-05P_Ring_v27_lobes_lead-in_trim0_KC2fill_D6.16_R1_1pcs_SLA_ClearV5.step) for the resin version of 2-05P. Use Clear V5 on the Form 4L at 0.05 mm layers. Place supports on the back (z = 0) and keep the pockets, drains, V grooves, ball seats and fingers clear.

The ring keeps the six ball seats in the lobes and fills the three old KC2 pockets in the ring face. All nine magnet pockets in the back have smooth Ø6.16 mm walls and a Ø2 mm drain through the 0.60 mm floor. The 20 upright outside corners have a 1 mm radius.

Only the +X fingers step back from x = 68 to x = 66 mm above z = 11.25 mm. This flat cut leaves the outer corners at radius 66.42 mm. The [X1 concept](../../../docs/storage/X1_TOWER.md) assumes a radial cut to 66 mm on both the fingers and the saddle. Check clearance to the fork before using this print there.

Run [`tools/build_sla_ring.py`](../../../tools/build_sla_ring.py) with FreeCAD's Python to compare a fresh build with the published STEP and checks. Pass `--write` to regenerate them. The imported PETG STEP is the only input.

[Checks](09_head_proposal/sla_ring/2-05P_Ring_v27_checks.txt) · [Face](09_head_proposal/sla_ring/2-05P_Ring_v27_face.png) · [Back](09_head_proposal/sla_ring/2-05P_Ring_v27_back.png) · [Pocket section](09_head_proposal/sla_ring/2-05P_Ring_v27_section.png) · [Outer corners](09_head_proposal/sla_ring/2-05P_Ring_v27_corners.png)

### 9-10 Foam press pad and the r 56.2 foot

[`foam_pad/`](09_head_proposal/foam_pad/README.md) holds a press pad cut from silicone foam, its printed base (which keeps the mounting of `Pad_base_v04`), the gluing jig and the guide to cut, glue, measure and mount it. IDs 9-10 to 9-16.

`foot_r56.2/` holds [foot 2-11P with its lower step at r 56.2](09_head_proposal/foot_r56.2/2-11P_Foot_20deg_arc_on_rod_2-12_LM4.0_lower_step_r56.2_2pcs_SLA_ClearV5.step) instead of 55.0, so that it lands on the mask frame and never on the edge of a cartridge plate. Print two in Clear V5 resin, in place of the imported 2-11P file, which stays as it was.

Both are generated by [`tools/build_foam_pad.py`](../../../tools/build_foam_pad.py) (issue #580). Neither has been made or tested.

## Archive

`archive/RMR210_BOM_ARCHIVED_2026-11-16.xlsx` is a snapshot of the redesign's bill of materials, not RMR's purchase list. Its prices are as of 2026-11-16. It is the only imported file changed from its source. It has a new name, and the 25 links on its Fabrication sheet to the designer's own repository were removed. Every cell's text and the vendor links are kept. RMR's own purchase lists are `docs/BOM_ORDER.md` and the `docs/BOM_PURCHASE_2026-12-08` files.

## License

The files in this folder are licensed by the designer's agreement of 2026-12-11, as mapped in the repository's `REUSE.toml`, which also gives the copyright holders:

- CAD files and renders: CERN-OHL-S-2.0.
- Scripts (`09_head_proposal/tools/*.py`): GPL-3.0-or-later.
- This README, the archived drafts and the archived BoM: CC-BY-SA-4.0.

The license texts are in `LICENSES/`, and `LICENSE` at the repository root explains the split.
