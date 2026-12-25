# CAD file naming: plan

Plan for issue #271, written 2026-11-25, updated 2026-11-28 with the owner's decisions of that day, and updated 2026-11-29 with two process tokens and the group 15 file set. Groups 10 to 16 are renamed (#313, #319, #317, #335, #323, #312, #311); the other groups are not, and group 90 will be renumbered by #324. Names are from `origin/main` at `42a174c` (#293), except group 15, which is from `59916da` (#306). Where each folder goes, and the order of the moves, is in `README.md` in this folder.

Sections 1 and 2 (the convention, the process tokens, the rules and the group table) move to `CAD/README.md` in the last step of the plan, their permanent home (owner, 2026-12-02); the file mapping (section 3) and the notes for each group PR (section 4) are not moved, and git history keeps them.

## 1. The convention

The partner head-CAD repo that shares the ID space names its print files `ID_Part_version_Npcs_process.step`. In full:

`<group>-<nn>[P|S]_<Part_name>_v<NN>[a-z]_<feature tags>_<N>pcs_<process>[_<process note>].<ext>`

- Group number = subsystem folder. `P` = proposal, `S` = stand-in.
- The version is an integer per part (v24, v27, v29b).
- The name is the print list: ID, what, how many, how.

### Process tokens

Every FFF print is on the 0.4 mm nozzle except PET-CF, which is printed on the 0.6 mm nozzle (owner, 2026-11-28). That includes the stencil masks of groups 7 and 8: their 0.1 mm first layer prints on the 0.4 mm nozzle.

| Token | Use |
| --- | --- |
| `N0.4_PLA`, `N0.4_PETG`, `N0.4_ASA` | FFF prints on the 0.4 mm nozzle |
| `N0.4_PC-FR` | flame-retardant polycarbonate, rated UL 94 V-0, on the 0.4 mm nozzle (the 24 V supply's cover, #581) |
| `N0.6_PET-CF` | PET-CF prints |
| `N0.4` alone | FFF on the 0.4 mm nozzle, material open |
| `cast_Ecoflex-00-10` | silicone cast in a printed mold (the Gripper-B pad, group 14) |
| `laser` (`laser_engrave` for an engrave layer) | laser-cut parts, and every profile-cut sheet part, SendCutSend metal included |
| `machined` | a part with milled features |
| `stock` | cut and drilled by hand from bought bar or tube |

A profile-cut sheet part carries its material and thickness as feature tags and stays `laser`, as `6-04_Plate_G90_galvanized_0.030in_..._laser` does (owner, 2026-11-29).

A process note follows the process when one part comes in several prints, for example `_N0.4_PLA_white` and `_N0.4_PLA_black` for the two colors of a two-color print.

## 2. Rules for RMR

1. **One ID space with the partner head-CAD repo.** Groups 1 to 9 are taken: 1 to 5 by the head, 6 to 8 by the shared filter cartridge, mask and latch test, and 9 by the head proposal. The imported CAD in groups 1 to 5 and 9 keeps its source names and contents under `CAD/R210_redesign/` (#519). The RMR resin variant of 2-05P lives separately in `09_head_proposal/sla_ring/` under that folder. RMR-only subsystems take groups 10 and up, so an ID never means two parts. The same part gets the same name in both repos (6-01 is 6-01 everywhere). The groups below are agreed with the partner head-CAD repo.
2. **Print files** (STEP/STL/DXF that someone prints or cuts) take the full name, with `Npcs` and process.
3. **Sources and companions** take `ID_Part_vNN` plus a role suffix and no pcs or process: `.FCStd`, `.SLDPRT`, `_assembly.step`, `_checks.txt`, `_sketch.png`, `_section.png`. Use group ID `-00` for a model that covers several parts. Use `_ref` for reference geometry nobody prints. Two more conventions (owner, 2026-11-29):
   - **A block of ten per subassembly.** A subassembly takes the next round ID of its group, and its parts take the IDs after it: 10-10 the tip cap, 11-10 the lid diffuser, 13-10 the operator panel, 14-10 the finger and 14-20 the pad mold. A subassembly with more than nine parts runs on through the next blocks: 15-10 the belt elevator, with its 39 parts at 15-11 to 15-49. The IDs a block leaves unused are intended gaps, not missing files.
   - **`-9x` for a reference or superseded part inside a live group:** 7-90 and 7-91 (the stencils), 14-90 to 14-92 (Gripper-A's stress ball, servo and screw adapter). Group 90 holds whole superseded designs instead, with their own 90-xx IDs: the filter sandwich, first planned as 6-90 to 6-92, takes 90-00 to 90-02 (#324).
4. **Versions become integers per part, numbered in git history order.** Date stamps go (git keeps the dates). Mappings: `v20260914-A` to `v01`, `-B` to `v02`, and so on. The lid diffuser has an A in history (`4f2a1a2`), so its B becomes `v02`. The tip cap has three versions in history, 1123-A (`02fb0a0`), 1124-A (`01f7cec`) and 1124-B (`144ff9a`), so its 1124-B becomes `v03`.
5. **Folders move in the same PR as their files** (`README.md` in this folder, section 5), so each file is moved once and each generator is edited once.
6. **SolidWorks files are renamed with `git mv`, and an assembly is repointed to its renamed parts.** A file that no SLDASM references (the PSU DIN mount, the catch basin, ResinMask, every STEP) is moved with `git mv` only, so it stays byte-identical. An SLDASM finds its parts by file name, so a plain `git mv` breaks it. For an assembly: list the files it references through the SolidWorks API (COM, `ISldWorks.GetDocumentDependencies2`), `git mv` its parts and the SLDASM itself, and point the SLDASM at each new part path with `ISldWorks.ReplaceReferencedDocument`. Then open it through the API (`OpenDoc6`): it must report no missing references, and its dependency list must show only new paths. Only the SLDASM files change bytes. Group 14 was renamed this way (#323).

Groups:

| Group | Holds | RMR folders before the move | Folder |
| --- | --- | --- | --- |
| 1 to 5 | RMR 210 redesign head, cassette and magazine (designer credited in its README) | (new, #519) | `R210_redesign/` (`01_head_test_MG995/`, `02_head_and_cassette/`, `03_stand_ins/`, `05_magazine/`, assembly in `00_assembly/`) |
| 6 | filter cartridge (shared) | `Filter Cartridge/` (cartridge, print set, `Assembly jig/`) | `6_filter_cartridge/` |
| 7 | mask (shared) | `Filter Cartridge/Lobe hold/` mask, `Exploratory Masks/` (7-9x, reference) | `7_mask/` |
| 8 | latch test (shared) | `Filter Cartridge/Latch test/` | `8_latch_test/` |
| 9 | head proposal (2-05P, 2-11P, 2-13P) | (new, #519) | `R210_redesign/09_head_proposal/` |
| 10 | dispense | `150 mL Syringe Adapter/`, `Tip Cap/` | `10_dispense/` |
| 11 | spin coater | `Spincoater/`, `Spincoater/Lid Diffuser/` | `11_spin_coater/` |
| 12 | frame | `Endstops/`, `PowerSwitch2020Mount`, `PSU DIN mount` | `12_frame/` |
| 13 | control box and operator panel | `Control Box/`, `Operator Panel/` | `13_control_box/` |
| 14 | Gripper-A | `Gripper-A/` (SolidWorks assemblies, rule 6) | `14_gripper_a/` |
| 15 | storage towers (belt towers, parked: the fallback to group 19 since ADR-0040) | `Mask Stowage/` (with the `StowageInterface` checks and envelope of #279; `StowageInterface.md` goes to `docs/storage/INTERFACE.md`), `Belt Elevator/` | `15_storage_towers/` |
| 16 | head interface | `Head Interface/` | `16_head_interface/` |
| 17 | enclosure | (new) | `17_enclosure/` |
| 18 | machine assembly | (new) | `18_machine_assembly/` |
| 19 | X1 forklift storage tower, the plan for storage (#534, ADR-0040): a concept, not built, so it holds no print or cut files yet. Planned blocks: 19-10 fork and deck, 19-30 racks, 19-40 elevator, 19-60 cartridge lifts (19-60 itself holds their reference solids) | (new) | `19_x1_tower/` |
| 90 | superseded | `Filter Sandwich Subassembly/` (90-00 to 90-02, #324; rule 3) | `90_superseded/` |

## 3. Mapping (current stem, then proposed stem)

For the groups already moved, the first column is the name before the move. Extensions stay. "Refs" lists the text files outside the CAD tree that name the file. Most part exports are composed by their generator (`"%s-%s.step" % (Stem, name)`), so they show no refs but still change with the generator.

### 6 Filter cartridge (print names as in the shared print list)

| Now | Proposed | Process source | Refs |
| --- | --- | --- | --- |
| `Print 0.4mm nozzle/FilterCartridge-Body` | `6-01_Cartridge_body_v01_3pcs_N0.4` | shared print list | build_filter_cartridge.py, Assembly jig README |
| `Print 0.4mm nozzle/FilterCartridge-Collar-Gap-0.10` | `6-02_Collar_gap-0.10_printed_jaw_v01_3pcs_N0.4` | same | generator |
| `Print 0.4mm nozzle/FilterCartridge-CollarSpanner` | `6-03_Collar_spanner_v01_1pcs_N0.4` | same | generator |
| `FilterCartridge-Plate-G90-0.030in.dxf` | `6-04_Plate_G90_galvanized_0.030in_v02_4pcs_laser` | same | generator, Latch test README |
| `Print 0.4mm nozzle/FilterCartridge-PlateStandIn` | `6-05_Plate_standin_printed_fit_only_v02_1pcs_N0.4` | same | generator |
| `Print 0.4mm nozzle/FilterCartridge-Mask` | no ID: retired (the `MaskHold="plate"` weak-magnet hold, a recorded dead end). A content PR stops exporting it before the group 6 to 8 move (`README.md`, section 5, step 8) | - | generator |
| `FilterCartridge-Shim` | `6-06_Shim_v01`, no pcs or process: the owner does not use it, and the printed flange replaced it | owner, 2026-11-28 | none |
| `Assembly jig/CartridgeAssemblyJig_White` / `_Black` | `6-07_Assembly_jig_v01_1pcs_N0.4_PLA_white` / `_black` | owner, 2026-11-28 | Assembly jig README |
| `Assembly jig/CartridgeKnob_White` / `_Black` | `6-08_Assembly_jig_knob_v01_1pcs_N0.4_PLA_white` / `_black` | owner, 2026-11-28 | Assembly jig README |
| `Assembly jig/CartridgeAssemblyJig.FCStd` | `6-07_Assembly_jig_v01.FCStd` | model | build_cartridge_jig.py, Assembly jig README |
| `FilterCartridge.FCStd`, `-Body`, `-Collar`, `-Mask`, `-Plate` | `6-00_Cartridge_model_v01.FCStd`, `6-00_Cartridge_model_v01_Body.step`, ... | model exports, not prints | generator, both READMEs |
| `FilterCartridgePrintedFlange` (+ `-Body/-Collar/-Mask/-Plate`) | `6-00_Cartridge_model_printed_flange_v01` (+ `_Body` ...) | model | generator |
| `Lobe hold/FilterCartridgeLobeHold.FCStd` | `6-00_Cartridge_model_LobeHold_v01.FCStd` | model | generator |
| `Filter Sandwich Subassembly/FilterSandwich_v20260908` (.FCStd) | `90-00_Filter_sandwich_v01` (group 90, owner, 2026-11-29; first planned as 6-90) | superseded by the cartridge | none |
| `FilterSandwich_v20260909` (.FCStd) | `90-00_Filter_sandwich_v02` | | comments in build_filter_cartridge.py:75 and stowage_interface.py:400 (the proven bore) |
| `FilterSandwich_v20260908-00_LowerDisk`, `-01_UpperDisk` | `90-01_Sandwich_lower_disk_v01`, `90-02_Sandwich_upper_disk_v01`, no pcs or process (superseded) | owner, 2026-11-28 | none |
| `FilterSandwich_v20260909-A-00/-01`, `-B-00/-01` | `90-01_..._v02` / `v03`, `90-02_..._v02` / `v03`, no pcs or process | same | none |

### 7 Mask

| Now | Proposed | Process source | Refs |
| --- | --- | --- | --- |
| `Lobe hold/FilterCartridge-Mask-LobeHold` | `7-02_Mask_ThinMask20261016_LobeHold_v03_1pcs_N0.4` | owner, 2026-11-28 (Latch test README:311 still says 0.2 mm) | generator, Latch test README |
| `Exploratory Masks/ThinMask_20261016.STEP` | `7-90_Stencil_ThinMask20261016_v01_ref.STEP` | input pattern for every mask | **build_filter_cartridge.py:170 `StencilPattern`**, Latch test README; an external head build reads it through this generator |
| `Exploratory Masks/ResinMask_20261016` (.SLDPRT, .STEP) | `7-91_Stencil_ResinMask20261016_v01_ref` | dead end (Form 4L masks warped) | none; rename the SLDPRT with `git mv` (rule 6: no SLDASM uses it) |

### 8 Latch test

| Now | Proposed | Process source |
| --- | --- | --- |
| `LatchTest-Mask-Recess0.0` / `0.5` / `1.0` | `8-01/8-02/8-03_Latch_mask_recess0.0/0.5/1.0_v03_1pcs_N0.4` | owner, 2026-11-28 (README:25-27 still say 0.2 mm) |
| `LatchTest-PullTool` | `8-04_Pull_tool_v02_1pcs_N0.4` | README:28 |
| `LatchTest-PileSeat` | `8-05_Pile_seat_v03_1pcs_N0.4` | README:29 |
| `LatchTest-Base-acrylic-3mm` / `-engrave` (.dxf) | `8-06_Base_acrylic_3mm_v02_1pcs_laser` / `_laser_engrave` | README:30-31 |
| `Lobe hold/LatchTest-LobeHold-PullTool` | `8-07_Pull_tool_LobeHold_v02_1pcs_N0.4` | README:310 |
| `Lobe hold/LatchTest-LobeHold-Mask-Recess0.0/0.5/1.0` | `8-08/8-09/8-10_Latch_mask_LobeHold_recess0.0/0.5/1.0_v02_1pcs_N0.4` | owner, 2026-11-28 (README:309 still says 0.2 mm) |
| `LatchTest.FCStd` | `8-00_Latch_test_model_v01.FCStd` | model |

Refs: `build_latch_test.py` (writes every name, from line 393), `Latch test/README.md`.

The version numbers in groups 6 to 8 come from the shared print list. #263 (the label ear, merged) changed the lobe-hold mask after that list was read, so its version is recounted in the group 6 to 8 PR. The seated ball pockets are on the unmerged `claude/ball-pocket-seats` branch, so RMR `main` may be one version behind on the masks. #530 (2026-12-11) moved the ears of every mask, the lobes of both pull tools and the ear marks of the pile seat, so those count one version more. The group 6 to 8 PR checks with checksums which files are identical to the partner's. The shared print list and `Latch test/README.md` name the masks `N0.2`; the group 6 to 8 PR changes the README to the 0.4 mm nozzle and brings the shared print list's names in line with the partner head-CAD repo.

### 10 Dispense

Versions corrected on 2026-11-29 (#313): the first table missed `TipCap_v20261123-A` (`02fb0a0`) and `150mLSyringeAdapter_v20261120-A` (`19d16ad`), which rule 4 counts.

| Now | New | Process source | Refs |
| --- | --- | --- | --- |
| `150mLSyringeAdapter_v20260914-A` (.FCStd) | `10-00_Syringe_adapter_150mL_v01.FCStd` | model | none |
| `..._v20260915-A`, `..._v20260916-A`, `..._v20261123-A` (.FCStd) | `10-00_..._v03`, `v04`, `v06` (0914-B has no FCStd but takes v02; 1120-A, in history only, takes v05) | | build_plunger_wedge.py (0916-A, 1123-A) |
| `..._v20261123-A_Checks.txt`, `_Sketch.png` | `10-00_Syringe_adapter_150mL_v06_checks.txt`, `_sketch.png` | | generator |
| `-CylinderBodyClamp` at 0914-A, 0914-B, 0915-A, 0916-A | `10-01_Barrel_clamp_v01_1pcs_N0.4_PLA` ... `v04_1pcs_N0.4_PLA` | owner, 2026-11-28 | none |
| `-PlungerClamp` at 0914-A, 0914-B | `10-02_Plunger_clamp_v01_1pcs_N0.4_PLA`, `v02_...` (superseded by 10-03 and 10-04) | owner, 2026-11-28 | none |
| `..._v20261123-A-WedgeFrame` | `10-03_Plunger_wedge_frame_v02_1pcs_N0.4_PETG` | owner, 2026-11-28 | generator |
| `..._v20261123-A-WedgeSlider` | `10-04_Plunger_wedge_slider_v02_1pcs_N0.4_PETG` | owner, 2026-11-28 | generator |
| `Tip Cap/TipCap_v20261124-B` (.FCStd) | `10-10_Tip_cap_v03.FCStd` (1123-A and 1124-A are in history) | model | build_tip_cap.py |
| `_Assembly`, `_AssemblyOpen`, `_Checks`, `_Sketch` | `10-10_Tip_cap_v03_assembly`, `_assembly_open`, `_checks`, `_sketch` | | generator; `build_head_interface.py` cites `CAD/10_dispense/10-10_Tip_cap_v03_checks.txt` in its notes (changed with group 16, #311) |
| `-CapArm`, `-CapYoke`, `-HornTube`, `-StopperCup`, `-StrutBody`, `-StrutEye` | `10-11_Cap_arm`, `10-13_Cap_yoke`, `10-14_Horn_tube`, `10-15_Stopper_cup`, `10-16_Strut_body`, `10-17_Strut_eye`, each `_v03_1pcs_N0.4_ASA`, except `10-14_Horn_tube_v02` (first in 1124-A) | owner, 2026-11-28 (ASA replaces the PETG that `TipCap_v20261124-B_Checks.txt` names; the generator's text changes with the rename) | generator |
| `-CapShim` | removed in B (no file on `main`); 10-12 stays unused | | |

### 11 Spin coater

| Now | Proposed | Process source | Refs |
| --- | --- | --- | --- |
| `242mmCatchBasinSpincoater` (.SLDPRT, .STEP) | `11-01_Catch_basin_242mm_v01.SLDPRT`, `11-01_Catch_basin_242mm_v01_1pcs_N0.6_PET-CF.STEP` (print file at v02 since #579: 85 mm tall, was 100; the SLDPRT stays at v01) | owner, 2026-11-28 | build_basin_no_argon.py (`OutDir`, `Stem`; `SourcePath` keeps the old path, since it is read at the source commit), `build_head_interface.py:133` (a note), `docs/head/INTERFACE.md`. Done in #319: the SLDPRT is renamed with `git mv` (a standalone part: no SLDASM uses it) |
| `242mmCatchBasinSpincoater_Checks.txt`, `_Sections.png` | `11-01_Catch_basin_242mm_v01_checks.txt`, `_sections.png` (v02 since #579) | | generator |
| `Lid Diffuser/LidDiffuser_v20261124-B` (.FCStd) | `11-10_Lid_diffuser_v02.FCStd` | model | build_lid_diffuser.py |
| `...-B-Cup` | `11-11_Lid_diffuser_cup_v02_1pcs_N0.4_ASA` | owner, 2026-11-28; LidDiffuser Checks.txt:1 "ASA by FFF, 0.4 mm nozzle" | generator |
| `...-B-FacePart` | `11-12_Lid_diffuser_face_v02_1pcs_N0.4_ASA` | same | generator |
| `..._Assembly`, `_Checks`, `_Section` | `11-10_Lid_diffuser_v02_assembly`, `_checks`, `_section` | | generator |

### 12 Frame

Process: owner, 2026-11-28. No text refs except the PSU mount.

| Now | Proposed |
| --- | --- |
| `Endstops/Motor1EndStopBumper` (.FCStd), `-Body.step` | `12-01_Endstop_bumper_motor1_v01.FCStd`, `12-01_Endstop_bumper_motor1_v01_1pcs_N0.4_PLA.step` |
| `Endstops/Motor1EndStopMount` (.FCStd only) | `12-02_Endstop_mount_motor1_v01.FCStd` (a print export, when made, is `..._v01_1pcs_N0.4_PLA.step`) |
| `Endstops/Motor3EndStopBumper`, `-Body` | `12-03_Endstop_bumper_motor3_v01`, `..._v01_1pcs_N0.4_PLA` |
| `Endstops/Motor3EndStopMount`, `-Body` | `12-04_Endstop_mount_motor3_v01`, `..._v01_1pcs_N0.4_PLA` |
| `Endstops/SyringeAxisEndstop`, `-Body` | `12-05_Endstop_syringe_axis_v01`, `..._v01_1pcs_N0.4_PLA` |
| `PowerSwitch2020Mount` (.FCStd), `-Body.step` | `12-06_Power_switch_mount_2020_v01.FCStd`, `..._v01_1pcs_N0.4.step` (PLA or PETG) |
| `PSU DIN mount` (.SLDPRT, .STEP) | `12-07_PSU_DIN_mount_v01.SLDPRT`, `..._v01_1pcs_N0.4.STEP` (PLA or PETG). Refs: `tools/draw_wiring.py:6743`, `docs/adr/0010`, `docs/wiring/bom_frame.csv`. Done in #323: the SLDPRT is renamed with `git mv` (a standalone part: no SLDASM uses it) |

### 13 Control box and operator panel (done in #335)

| Now | Proposed | Process source | Refs |
| --- | --- | --- | --- |
| `Control Box/ControlBoxBlocks` (.FCStd, .step) | `13-00_Control_box_blocks_v01` | model | claude.md, docs/wiring/README.md, docs/adr/README.md (scopes of 0018 to 0022), build_box_model.py |
| `Operator Panel/OperatorPanel` (.FCStd, .step) | `13-10_Operator_panel_v01` | model | claude.md, build_operator_panel.py, draw_wiring.py |
| `OperatorPanel_Bracket` | `13-11_Operator_panel_bracket_v01_1pcs_N0.4_PLA` | owner, 2026-11-28; to become PETG later (`build_operator_panel.py:445` says "all PETG") | claude.md |
| `OperatorPanel_CradleLeft` / `_CradleRight` | `13-12_Operator_panel_cradle_left` / `13-13_..._right`, `_v01_1pcs_N0.4_PLA` | same | claude.md |
| new (#581) | `13-20_PSU_cover_v01` (assembly), `13-21_PSU_cover_hood_v01`, `13-22_PSU_cover_terminals_v01`, `13-23_PSU_cover_hatch_v01`; the prints `..._1pcs_N0.4_PC-FR`. While a size of the board is assumed, `_FIT_ONLY_NOT_FOR_USE` follows the version and the prints are `N0.4_PLA` | build_psu_cover.py, #581 | claude.md |

### 14 Gripper-A (done in #323)

Every printed part is PET-CF on the 0.6 mm nozzle, 1 piece each, except the finger nail and the gear rack, 2 pieces each (owner, 2026-11-28). The cast pad is the one part that is not printed. The SLDPRT sources take `ID_Part_vNN`; their STEP print exports take the full name.

| Now | Proposed source | Proposed print export |
| --- | --- | --- |
| `gripper assembly.SLDASM` | `14-00_Gripper_A_assembly` | - |
| `gripper_base v37` | `14-01_Base_v37` | `14-01_Base_v37_1pcs_N0.6_PET-CF` |
| `gripper_top v14` ... `v18` | `14-02_Top_v14` ... `v18` | `14-02_Top_v15_1pcs_N0.6_PET-CF` ... `v18_...` (v14 has no STEP) |
| `gripper mount v19` | `14-03_Mount_v19` | `14-03_Mount_v19_1pcs_N0.6_PET-CF` |
| `gripper knuckle v15` | `14-04_Knuckle_v15` | `14-04_Knuckle_v15_1pcs_N0.6_PET-CF` |
| `Gear Rack` | `14-05_Gear_rack_v01` | `14-05_Gear_rack_v01_2pcs_N0.6_PET-CF` |
| `finger assembly.SLDASM` | `14-10_Finger_assembly` | - |
| `finger back v9` | `14-11_Finger_back_v09` | `14-11_Finger_back_v09_1pcs_N0.6_PET-CF` |
| `finger front v6` | `14-12_Finger_front_v06` | `14-12_Finger_front_v06_1pcs_N0.6_PET-CF` |
| `finger nail v10` | `14-13_Finger_nail_v10` | `14-13_Finger_nail_v10_2pcs_N0.6_PET-CF` |
| `PadOvermoldBase_v01` ... `v04` | `14-20_Pad_overmold_base_v01` ... `v04` | `..._v04_1pcs_N0.6_PET-CF` (the printed mold for 14-21, so it takes the same count and process) |
| `RubberPadOvermold^gripper assembly` (+ `_20260921-A` ... `_v20261022-A`, 8 versions) | `14-21_Pad_overmold_v01` ... `v08` in date order (the undated one first) | `..._v08_1pcs_cast_Ecoflex-00-10`: the Gripper-B pad, cast in 14-20, not printed |
| `stress ball`, `Servo v1 (not printed)`, `servo geared screw adapter v1 (not printed)` | `14-90_Stress_ball_ref` (Gripper-A's pad, a bought stress ball), `14-91_Servo_v01_ref`, `14-92_Servo_screw_adapter_v01_ref` | - |

Gripper-A keeps its SolidWorks version numbers. The pad overmold and its mold (14-20, 14-21) are the Gripper-B pad, an Ecoflex 00-10 cast (owner, 2026-11-28). They stay in group 14 because they were made inside `gripper assembly.SLDASM` (the `^gripper assembly` in the name) and sit in its folder; Gripper-A's own pad was the stress ball (14-90). Refs: `build_head_interface.py:115,117` cite `RubberPadOvermold^gripper assembly_v20261022-A.STEP` and `gripper_top v18.STEP` in notes, and `docs/head/INTERFACE.md` the first of them.

### 15 Storage towers

Moved for issue #312, from `59916da` (#306). The folder is `CAD/15_storage_towers/`.

| Now | New | Refs |
| --- | --- | --- |
| `Mask Stowage/MaskStowage` (.FCStd), `_Checks.txt`, `_Sketch.png` | `15-00_Mask_stowage_v01.FCStd`, `_checks.txt`, `_sketch.png` | build_mask_stowage.py |
| `Mask Stowage/StowageInterface.md` | `docs/storage/INTERFACE.md` (prose, not CAD; mirrors `docs/head/INTERFACE.md`, owner, 2026-11-29) | build_stowage_interface.py (a comment), claude.md; the texts of ADR-0024, ADR-0028 and ADR-0030 keep the old name (dated records), and the ADR index gives the new path (owner, 2026-11-29) |
| `Mask Stowage/StowageInterface_Checks.txt`, `_Envelope.step` | `15-01_Stowage_interface_v01_checks.txt`, `15-01_Stowage_interface_v01_envelope_ref.step` (companions of the interface, #279) | build_stowage_interface.py, claude.md, docs/storage/INTERFACE.md |
| `Belt Elevator/BeltElevator_v20261128-E` (.FCStd, `_Assembly.step`, `_Checks.txt`) | `15-10_Belt_elevator_v04.FCStd`, `_assembly.step`, `_checks.txt` (A, C, D and E are in `main`'s history, rule 4) | build_belt_elevator.py, claude.md |
| `Belt Elevator/BeltElevator_v20261128-E-<Part>` (39 part STEPs) | `15-11` to `15-49`, below | build_belt_elevator.py (`PartFiles`) |

The `-E` set is v4 (#300, merged as #306).

The checks text keeps the design revision labels (`Belt elevator v20261128-E`, interface `v20261128-C`): they name the design revision that ADR-0028 and ADR-0030 cite, not a file.

Each part's version counts the sets in `main`'s history that exported a STEP under its part key (letters in brackets), as rule 4 does for the model. A part whose geometry is fixed within a set takes the next version, so its file cannot be mistaken for the old one (15-14 v04, #417). Pcs is the number of instances `build_belt_elevator.py` builds with that part key. Process follows the generator's role and comments: `printed` is PETG, which its creep and wall checks assume; a sheet part the generator buys from SendCutSend is `laser`, with material and thickness as tags; the carriages C and D, "one machined 6061 part" each, are `machined`; a part the generator takes from a named bought bar or tube is `stock` (both tokens are in section 1's table). Where the generator names a material but no process, the token is `TBD`, a placeholder until the owner picks one, and the part is listed for the owner below. The file name is the `New` stem plus `.step`.

| ID | Now (`-E-<Part>`) | New stem | Ver | Pcs | Process | From the generator |
| --- | --- | --- | --- | --- | --- | --- |
| 15-11 | LibSpineFoot | `15-11_Lib_spine_foot_v06_6061_1pcs_machined` | v06 (#500: two ears on the y faces, one vertical M5 each into the sole, in place of the angles 15-81; v05 (#501, the rail stops as two ledges; v04 (#427; v03 (D, E, #436)))) | 1 | machined | SendCutSend CNC from 6061: the foot under the library spine tube with drilled cable channels, the rail stops as two ledges 4.75 out of its y faces (#501), an integral spigot in the bore's -x end tapped for 2 x M5 clamp screws, and 0.3 relief under each rail (#436, #443) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-12 | LibSpineFin | `15-12_Lib_spine_fin_v06_6061_4.76mm_1pcs_laser` | v06 (#482: 2 x M3 tapped through for the cage sockets; v05 (#427; v04 (C, D, E, #436))) | 1 | laser | "4.76 mm 6061 plate (SendCutSend)", with the spigot clamp screws' 2 x 5.5 holes (#436) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-13 | LibBasePlate | `15-13_Lib_sole_plate_v09_MIC-6_6.35mm_1pcs_laser` | v09 (#500: the foot ears' M5 7.0 out; v08 (#480; v07 (#473, SendCutSend taps, MIC-6 cast plate; v06 (#427; v05 (C, D, E, #442, #441))))) | 1 | laser | the library sole plate: 6.35 6061 under the whole library tower, round carriage A's lowest sweep, held to the 2020 bars by straps; countersunk holes for the parts screwed on from below (#442; v03 was the base plate on the table); the worm housing's 4 hold-down holes and 2 stud holes tapped M3 (#441) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-14 | LibHeadPlate | `15-14_Lib_head_plate_v09_6061_4.76mm_1pcs_laser` | v09 (#482: 2 x M3 tapped for each cage's locating pins, 1 x M3 for the idler guard; v08 (#480; v07 (#458; v06 (#427; v05 (#439; v04 #417; v03 was C, D, E))))) | 1 | laser | 4.76 6061 head plate with an oblong cable hole and the StorageTie arm; 2 x 3.4 counterbored 6.0 x 3.2 in the arm for the StorageTie bracket 15-88's M3 socket heads, drilled in house (#458); its wide part over the cheeks to x 132.75, with the 4 cheek draw screws through it (#439) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-15 | LibIdlerCheek | `15-15_Lib_idler_cheek_hub_v07_6061_6.35mm_1pcs_laser` | v07 (#480; v06 (#473, 3.0 ligament; v05 (#427; v04 (#439; v03 C, D, E)))) | 1 | laser | the hub (-y) 6.35 6061 cheek, one SKF 625-2Z (seat lasered undersize, reamed 16 H7); hangs on 2 x M3 draw screws edge-tapped in its top edge (#439); SendCutSend .250 (#410) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-16 | ShaftBlockLib | `15-16_Lib_shaft_block_v07_6061_10mm_1pcs_machined` | v07 (#481, reamed through seat; v06 (#473, SendCutSend roll taps; v05 (#427; v04 (C, D, E, #436)))) | 1 | machined | a 10 mm 6061 pillow block holding the shaft's floating 608 in a 22 H7 through bore, reamed by the owner from the STEP's 21.75 pilot (#481) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-17 | - | retired | - | 0 | - | retired by #501: the rail stops are ledges of the foot 15-11 (v05), bought finished from SendCutSend CNC; never reuse 15-17 |
| 15-18 | LibCarriagePlateA | `15-18_Lib_carriage_plate_A_v06_mild_steel_6.35mm_1pcs_laser` | v06 (#480; v05 (#473, SendCutSend taps; v04 (C, D, E, #440))) | 1 | laser | "A 6.35 mild steel ... both SendCutSend"; an ear past its -x edge for the pad arm's root block (#440) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-19 | LibCarriagePlateB | `15-19_Lib_carriage_plate_B_v06_6061_6.35mm_1pcs_laser` | v06 (#480; v05 (#473, SendCutSend taps; v04 (C, D, E, #440))) | 1 | laser | "B 6.35 6061; both SendCutSend"; the same ear (#440) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-20 | LibBiasBar | `15-20_Lib_bias_bar_A_v04_mild_steel_9.53mm_1pcs_laser` | v04 (C, D, E, #410) | 1 | laser | steel: the bias bar on plate A's +y face, notched over the drive shaft; 9.53 (.375, #410) |
| 15-21 | LibTabA | `15-21_Lib_tab_A_v06_steel_6.35mm_1pcs_laser` | v06 (#480; v05 (#439; C, D, E, #410)) | 1 | laser | steel: carriage A's 6.35 belt clamp tab; the rack's 1.5 pocket, grown to y 201.5 (#439) |
| 15-22 | LibTabB | `15-22_Lib_tab_B_v05_6061_6.35mm_1pcs_laser` | v05 (#480; v04 (#439; C, D, E)) | 1 | laser | cut: carriage B's 6.35 6061 belt clamp tab; the rack's pocket, grown to y 180.5 (#439) |
| 15-23 | LibPadArmA | `15-23_Lib_pad_arm_A_v04_mild_steel_6.35mm_1pcs_laser` | v04 (#473, nut joint; v03 (D, E, #440)) | 1 | laser | steel: A's 6.35 x 30 pad arm ("A's pad parts are mild steel"), its root notched over block 1's M3 heads (#440) |
| 15-24 | LibPadArmB | `15-24_Lib_pad_arm_B_v04_6061_6.35mm_1pcs_laser` | v04 (#473, nut joint; v03 (D, E, #440)) | 1 | laser | cut: B's 6.35 x 30 6061 pad arm, the same notch (#440) |
| 15-25 | LibPadDiscA | `15-25_Lib_pad_disc_A_v02_mild_steel_9.53mm_1pcs_laser` | v02 (D, E) | 1 | laser | steel: A's 9.53 pad disc, r 58, hole r 30 |
| 15-26 | LibPadDiscB | `15-26_Lib_pad_disc_B_v03_6061_6.35mm_1pcs_laser` | v03 (#480; v02 (D, E)) | 1 | laser | cut: B's 6.35 6061 pad disc, r 58, hole r 30 |
| 15-27 | LibPadRingA | `15-27_Lib_pad_ring_A_v04_mild_steel_3.43mm_1pcs_laser` | v04 (#480; v03 (D, E, #410)) | 1 | laser | steel: A's pad ring, r 47 to 58; 3.43 (.135, #410) |
| 15-28 | LibPadRingB | `15-28_Lib_pad_ring_B_v03_6061_3.18mm_1pcs_laser` | v03 (#480; v02 (D, E)) | 1 | laser | cut: B's 3.18 6061 pad ring, r 47 to 58 Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-29 | WormHousingLower | `15-29_Worm_housing_lower_lib_v06_1pcs_N0.4_PETG` | v06 (A, C, D, E, #442, #441) | 1 | N0.4_PETG | printed: the library worm stage's lower housing; 6.35 off its bottom, on the sole, the carriers' feet let into its floor (#442); split with the motor wall at the worm axis, the blind 626 seat with a 2.0 lip, the pin access hole, 4 counterbored hold-down holes in the floor's corners and 2 stud holes (#441) |
| 15-30 | WormHousingUpper | `15-30_Worm_housing_upper_lib_v05_1pcs_N0.4_PETG` | v05 (A, C, D, E, #441) | 1 | N0.4_PETG | printed: its upper housing, with the motor wall's top, the stud holes and the stud nuts' corner steps (#441) |
| 15-31 | BearingCarrier | `15-31_Bearing_carrier_v07_6061_15mm_4pcs_machined` | v07 (#481, reamed through seat for an F608; v06 (#473, SendCutSend roll taps; v05 (#427; v04 (D, E, #442, #441)))) | 4 | machined | 6061, one per drive shaft bearing (a flanged F608, the flange on the cavity face, #481), in both towers: the library's two and the cartridge's two are one part since #427 (15-36 retired); the 22 H7 seat a through bore reamed from the STEP's 21.75 pilot, 2 x M4 tapped through its foot from below |
| 15-32 | FlangeHubSide | `15-32_Drive_flange_hub_side_v04_2pcs_N0.4_PETG` | v04 (A, C, D, E) | 2 | N0.4_PETG | printed: the hub-side belt flange of each tower's drive pulley |
| 15-33 | FlangePlainSide | `15-33_Drive_flange_plain_side_v04_2pcs_N0.4_PETG` | v04 (A, C, D, E) | 2 | N0.4_PETG | printed: the plain-side flange of each drive pulley |
| 15-34 | WormHousingLowerCart | `15-34_Worm_housing_lower_cart_v06_1pcs_N0.4_PETG` | v06 (C, D, E, #430, #442, #441) | 1 | N0.4_PETG | printed: the cartridge worm stage's lower housing, with a 1.5 deep relief round the bottom idler axle's nut over its tension travel (#430); 6.35 off its bottom, on the sole (#442); as 15-29 v06, its +x face 1.0 inside the spine, the nut relief a full-height slot, trimmed past the base bar and the library motor (#441) |
| 15-35 | WormHousingUpperCart | `15-35_Worm_housing_upper_cart_v04_1pcs_N0.4_PETG` | v04 (C, D, E, #441) | 1 | N0.4_PETG | printed: its upper housing, as 15-30 v05, its +x face 1.0 inside the spine (#441) |
| 15-36 | - | retired | - | 0 | - | retired by #427: the cartridge's two 608 carriers are 15-31, the same part (checked identical); never reuse 15-36 |
| 15-37 | CartSpine | `15-37_Cart_spine_v09_steel_tube_0.75in_0.120in_wall_1pcs_stock` | v09 (#475: the magazine seat's 2 x M4 tapped in the -x wall; v08 (#458: the tie bracket's 2 x M4, the PE lug at z 262; v07 (#460: the rail holes at x 243; v06 (#427; v05 (C, D, E, #430, #436)))) | 1 | stock | "a 3/4 in square low-carbon steel tube, 0.120 in wall (stock size ASSUMED, not read)", one M5 tapped hole for the PE lug (#416; at z 262 since #458), the idler head's 12.0 slot milled down its +x wall and 2 x M4 tapped in its -x wall (#430), 2 x 4.5 holes in its -x wall for the spigot clamp (#436); 2 x M4 tapped through its -x wall for the StorageTie bracket 15-87 (#458) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-38 | CartSaddle | `15-38_Cart_saddle_v05_1018_bar_0.75in_1pcs_stock` | v05 (#460: the relief bands at x 243; v04 (#427; v03 (D, E, #436))) | 1 | stock | 3/4 in square 1018 bar (McMaster 9143K19), -x face ground to 17.75, a 5.5 hole along its axis for the axial M5, a 0.3 x 3 relief band under each rail at its top (#436) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-39 | BasePost1 | `15-39_Cart_base_post_1_v04_1018_bar_0.5x0.75in_1pcs_stock` | v04 (#427; v03 (D, E, #442)) | 1 | stock | "two 1/2 x 3/4 in 1018 bars standing on edge", 6.35 shorter on the cartridge sole, one M5 flat head from below (#442) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-40 | BasePost2 | `15-40_Cart_base_post_2_v04_1018_bar_0.5x0.75in_1pcs_stock` | v04 (#427; v03 (D, E, #442)) | 1 | stock | the second bar, with the cable tie holes; as 15-39 (#442) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-41 | BaseBar | `15-41_Cart_base_bar_v07_1018_6.35mm_1pcs_laser` | v07 (#480; v06 (#427; v05 (C, D, E, #430, #436))) | 1 | laser | steel: "a 1018 plate 1/4 in across them", slotted round both belt runs, one M4 tapped hole for the bottom idler's jack screw (#430), one M5 tapped hole for the saddle spigot's axial screw (#436) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-42 | IdlerBlockCD | `15-42_Cart_idler_block_v03_6061_4.75mm_1pcs_laser` | v03 (#427; v02 (E, #430)) | 1 | laser | 6061 .187, the bottom idler's M5 axle (tapped), 2 x M4 tapped for its guide screws in the angle 15-59; slides in z as the cartridge belt's tensioner (#430, #439) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-43 | IdlerHeadCD | `15-43_Cart_idler_head_v06_6061_4.75mm_1pcs_laser` | v06 (#480; v05 (#427; v04 (C, D, E, #430))) | 1 | laser | 6061 .187, two M5 axles (tapped), a tongue into the spine's slot with 2 x M4 countersunk (#430) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-44 | CarriageArmC | `15-44_Cart_carriage_C_v07_6061_1pcs_machined` | v07 (#473, SendCutSend roll taps; v06 (#460; v05 (#427; v04 (#439; C, D, E)))) | 1 | machined | "one machined 6061 part": a 3/16 in plate and a 3/8 in web; the belt groove and the rack's recess in the plate's inner face (#439); the plate's -x end square in the tube's slot, 1/4 in over its -x part (a 1/16 in boss to x 244.5, so the machined part comes from 1/4 in stock), both MGN7H screw columns with a clamp bar pocket each, the -x one in the boss under the web's access holes (#460) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-45 | CarriageArmD | `15-45_Cart_carriage_D_v07_6061_1pcs_machined` | v07 (#473, SendCutSend roll taps; v06 (#460; v05 (#427; v04 (#439; C, D, E)))) | 1 | machined | the same, for D Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-46 | PadCart | `15-46_Cart_pad_v05_6061_4.76mm_3pcs_laser` | v05 (#480; v04 (#478; v03 (C, D, E))) | 3 | laser | cut: the 3/16 in 6061 pad disc of carriages C and D, r 54, with four comb notches 14 wide at +-60 and +-120 deg from the web, r 42 out through the rim, for the lift-out tube magazines' ledges (#478, #475); the third is the D riser, screwed to D's pad through the same three holes (#475) |
| 15-47 | StorageTie | `15-47_Storage_tie_v04_mild_steel_1.88mm_1pcs_laser` | v04 (#458; v03 (D, E, #410)) | 1 | laser | a flat steel bar on edge, 1.88 x 37 (.074, #410), cut from sheet, with a 5.5 clearance hole for its PE screw; under the head plate's arm its top is 331.5 and it reaches x 121.75; 4 x 3.4 holes for its brackets' M3 (#458) |
| 15-48 | StowPointPost | `15-48_Stow_point_post_v02_1018_bar_12mm_welded_1pcs_TBD` | v02 (D, E) | 1 | TBD | steel: a 12 mm square 1018 post welded to a steel foot plate. Not to be built: #390 removes it (#442 moved it 17 west in the model only) |
| 15-49 | RiserTiePost | `15-49_Riser_tie_post_v01_1018_bar_12mm_welded_1pcs_TBD` | v01 (E) | 1 | TBD | steel: the same build (`stowage_interface.py` `RiserTiePost`). Not to be built: #390 removes it |
| 15-59 | IdlerBlockAngleCD | `15-59_Cart_idler_block_angle_v03_steel_angle_1x1x0.125in_1pcs_stock` | v03 (#427; v02 (#430, #442)) | 1 | stock | a steel angle 1 x 1 x 1/8 in cut 19 long (stock size ASSUMED), one slot open at its leg's top for 15-42's guide screws over the tension travel (#430); its foot on the cartridge sole with 2 x M3 flat head tapped into it, its leg cut to 19.05 so its top stays at z 25.4 (#442) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-60 | CartSaddleSpigot | `15-60_Cart_saddle_spigot_v02_1018_bar_0.5in_1pcs_stock` | v02 (#460: the rail grooves at x 243; v01 (#436)) | 1 | stock | 1018 bar 50 long (McMaster 9143K17), long edges chamfered 1, fitted to the spine tube's bore at most 0.05 a side, an axial 5.5 hole counterbored at its top, 2 x M4 tapped through into it from the -x side, a 1.5 groove down each y face under the rails' M2 (#436, #443) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-61 | TubeC | `15-61_Cart_tube_C_v03_1pcs_N0.4_PETG` | v03 (#475; v02 (#460; v01 (#436))) | 1 | N0.4_PETG | printed: column C's tube, OD 116, wall 2, its flat at the box's slide, slot built in (#436); no flat facing the spine (#460); v03: a lift-out magazine with four comb ledges in the pad's notches, a key notch in the bottom edge, its foot at 145.1 and D's rim lead-in (#475) |
| 15-62 | TubeD | `15-62_Cart_tube_D_v03_1pcs_N0.4_PETG` | v03 (#475; v02 (#460; v01 (#436))) | 1 | N0.4_PETG | printed: column D's tube, the same with the rim's lead-in (#436); v03: the same lift-out magazine, its foot at 140.656 (#475) |
| 15-63 | CartSolePlate | `15-63_Cart_sole_plate_v05_MIC-6_6.35mm_1pcs_laser` | v05 (#480; v04 (#473, SendCutSend taps, MIC-6 cast plate; v03 (#427; v02 (#442, #441)))) | 1 | laser | the cartridge sole plate: 6.35 6061 under the cartridge worm stage, posts and idler angle, notched under the bottom idler block, held to bar M by straps (#442); the worm housing's 6 holes tapped M3 (#441) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-64 | LibArmRoot | `15-64_Lib_arm_root_block_A_v03_6061_1pcs_machined` | v03 (#500: SendCutSend CNC; v02 (#427; v01 (#440))) | 1 | machined | SendCutSend CNC 6061 block 12.7 x 19.05 x 26.9 on pad arm A's -x face: 2 x M4 clearance along y into the plate's ear, 2 x M3 countersunk along x through the arm into nuts (#440, #473, #500) |
| 15-66 | StrapBridge | `15-66_Storage_strap_bridge_v02_mild_steel_3.43mm_1pcs_laser` | v02 (#460: .135 in CRS; v01 (#442)) | 1 | laser | the same, 64 long, over bar M to both soles: a hole 24 either side of the slot (#442) |
| 15-67 | - | retired | - | 0 | - | retired by #498: the bars' end angles are four cast 2020 corner brackets from the control box frame kit's spares (bought, no file); never reuse 15-67 |
| 15-68 | LibIdlerCheekPlain | `15-68_Lib_idler_cheek_plain_v04_6061_6.35mm_1pcs_laser` | v04 (#480; v03 (#473, 3.0 ligament; v02 (#427; v01 (#439)))) | 1 | laser | the plain (+y) idler cheek, as 15-15 with its draw screws at x 101.25 and 129.75 (#439) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-69 | LibBeltRack | `15-69_Lib_belt_rack_v02_2pcs_N0.4_PET-CF` | v02 (#427; v01 (#439)) | 2 | N0.4_PET-CF | printed PET-CF GT2 rack in each library tab's pocket, pinned by the clamp plate's 2 x M3 (#439) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-70 | CartBeltRack | `15-70_Cart_belt_rack_v01_2pcs_N0.4_PET-CF` | v01 (#439) | 2 | N0.4_PET-CF | printed PET-CF GT2 rack on the MGN7H blocks, in the cartridge carriage's recess (#439) |
| 15-71 | - | not used | - | 0 | - | not used: reserved for a cartridge clamp cap the design dropped (the carriage's groove floor is the cap, #439); never reassign |
| 15-72 | LibBeltClamp | `15-72_Lib_belt_clamp_plate_v03_mild_steel_3.43mm_2pcs_laser` | v03 (#460: .135 in CRS; v02 (#427; v01 (#439))) | 2 | laser | .135 in CRS clamp plate on each library run's back, 2 x M3 (#439) Holes from the fastener table (#427): `_holes.txt` beside the STEP, and its template or drawing. |
| 15-73 | DriveSpacerFace | `15-73_Lib_drive_spacer_face_v03_1pcs_N0.4_PETG` | v03 (#498: 0.05 shorter, end play 0.30 with shim rings; v02 (#482: its number as edge notches; v01 (#441))) | 1 | N0.4_PETG | printed PETG spacer 8.1 x 12 x 4.4, the library wheel's face to its 608's inner ring; #482: n edge notches on both ends, n its number less 72 (15-73 one ... 15-79 seven) |
| 15-74 | DriveSpacerHub | `15-74_Lib_drive_spacer_hub_v03_1pcs_N0.4_PETG` | v03 (#498: 0.05 shorter, end play 0.30 with shim rings; v02 (#482: its number as edge notches; v01 (#441))) | 1 | N0.4_PETG | the same, 2.4 long, the library hub's end to its 608; #482: n edge notches on both ends, n its number less 72 (15-73 one ... 15-79 seven) |
| 15-75 | DriveSpacerFaceCart | `15-75_Cart_drive_spacer_face_v03_1pcs_N0.4_PETG` | v03 (#498: 0.05 shorter, end play 0.30 with shim rings; v02 (#482: its number as edge notches; v01 (#441))) | 1 | N0.4_PETG | the same, 3.9 long, in the cartridge stage; #482: n edge notches on both ends, n its number less 72 (15-73 one ... 15-79 seven) |
| 15-76 | DriveSpacerHubCart | `15-76_Cart_drive_spacer_hub_v03_1pcs_N0.4_PETG` | v03 (#498: 0.05 shorter, end play 0.30 with shim rings; v02 (#482: its number as edge notches; v01 (#441))) | 1 | N0.4_PETG | the same, 1.4 long, in the cartridge stage; #482: n edge notches on both ends, n its number less 72 (15-73 one ... 15-79 seven) |
| 15-77 | WormSpacerLeft | `15-77_Worm_spacer_left_v03_2pcs_N0.4_PETG` | v03 (#498: 0.05 shorter, end play 0.30 with shim rings; v02 (#482: its number as edge notches; v01 (#441))) | 2 | N0.4_PETG | printed PETG spacer 6.1 x 10 x 12.9, the worm's -u end to its left 626's inner ring, in both stages; #482: n edge notches on both ends, n its number less 72 (15-73 one ... 15-79 seven) |
| 15-78 | WormSpacerRib | `15-78_Lib_worm_spacer_rib_v03_1pcs_N0.4_PETG` | v03 (#498: 0.05 shorter, end play 0.30 with shim rings; v02 (#482: its number as edge notches; v01 (#441))) | 1 | N0.4_PETG | the same, 2.9 long, the library worm to its rib 626; #482: n edge notches on both ends, n its number less 72 (15-73 one ... 15-79 seven) |
| 15-79 | WormSpacerRibCart | `15-79_Cart_worm_spacer_rib_v03_1pcs_N0.4_PETG` | v03 (#498: 0.05 shorter, end play 0.30 with shim rings; v02 (#482: its number as edge notches; v01 (#441))) | 1 | N0.4_PETG | the same, 1.2 long, in the cartridge stage; #482: n edge notches on both ends, n its number less 72 (15-73 one ... 15-79 seven) |
| 15-50 | BeamHolder | `15-50_Beam_holder_v02_8pcs_N0.4_PETG` | v02 (#427; v01 #387) | 8 | N0.4_PETG | printed: the storage beams' holder, one per beam end (Adafruit 2167 behind its slit; the slit and bore are not modelled), its M2 to its mount; not listed here before #427 |
| 15-51 | BeamMountLibraryARx | `15-51_Beam_arm_A_rx_v03_1pcs_N0.4_PETG` | v03 (#480; v02 (#427; v01 #387)) | 1 | N0.4_PETG | printed: library beam A's receiver arm, under its holder, with a web up the head plate's edge and a tab screwed onto its top; not listed here before #427 |
| 15-52 | BeamMountLibraryATx | `15-52_Beam_arm_A_tx_v03_1pcs_N0.4_PETG` | v03 (#480; v02 (#427; v01 #387)) | 1 | N0.4_PETG | printed: library beam A's emitter arm, as 15-51; not listed here before #427 |
| 15-53 | BeamMountLibraryBRx | `15-53_Beam_arm_B_rx_v03_1pcs_N0.4_PETG` | v03 (#480; v02 (#427; v01 #387)) | 1 | N0.4_PETG | printed: library beam B's receiver arm, as 15-51; not listed here before #427 |
| 15-54 | BeamMountLibraryBTx | `15-54_Beam_arm_B_tx_v03_1pcs_N0.4_PETG` | v03 (#480; v02 (#427; v01 #387)) | 1 | N0.4_PETG | printed: library beam B's emitter arm, as 15-51; not listed here before #427 |
| 15-55 | - | retired | - | 0 | - | retired by #475: CB1's receiver moved off C's tube to 15-90; never reuse 15-55 |
| 15-56 | BeamMountCB1Tx | `15-56_Beam_standoff_B1_tx_v02_1pcs_N0.4_PETG` | v02 (#427; v01 #387) | 1 | N0.4_PETG | printed: CB1's emitter standoff on the head plate's wide part, 2 x M3 button heads in its flange; not listed here before #427 |
| 15-57 | BeamMountCB2Rx | `15-57_Beam_saddle_B2_rx_v01_1pcs_N0.4_PETG` | v01 (#387) | 1 | N0.4_PETG | printed: CB2's receiver saddle, as 15-55; not listed here before #427 |
| 15-58 | BeamMountCB2Tx | `15-58_Beam_standoff_B2_tx_v02_1pcs_N0.4_PETG` | v02 (#427; v01 #387) | 1 | N0.4_PETG | printed: CB2's emitter standoff, as 15-56; its flange widened to x 120 and y 180 for its two M3 (#427); not listed here before #427 |
| 15-80 | LibSpineTube | `15-80_Lib_spine_tube_v02_6061_tube_1.5x0.75x0.125in_1pcs_stock` | v02 (#481, rail screws in every second hole; v01 (#427)) | 1 | stock | 6061 rectangular tube 1.5 x 0.75 x 0.125 in (stock size ASSUMED), the library spine: the spigot clamp's 2 x 5.5, the PE lead's M5, the fin's 2 x M4, the head plate angles' 2 x M4 and the MGN12 rails' M3, transfer-drilled from the rails (#427) |
| 15-81 | - | retired | - | 0 | - | retired by #500: the foot 15-11 (v06) has two machined ears, each held by one vertical M5 into the sole; never reuse 15-81 |
| 15-82 | LibHeadAngle | `15-82_Lib_head_angle_v01_steel_angle_0.75x0.75x0.125in_2pcs_stock` | v01 (#427) | 2 | stock | steel angle 3/4 x 3/4 x 1/8 in cut 14.0, under the library head plate on the tube's y faces: 1 x M4 tapped in the tube's wall (#416), 1 x M4 from the plate into its leg (#427) |
| 15-83 | TieBase | `15-83_Tie_base_v01_13pcs_N0.4_PETG` | v01 (#427) | 13 | N0.4_PETG | printed PETG tie base 12 x 12 x 6, an M3 hole 3.0 off the tie point and a tunnel for the tie; 3 screwed into a sole, 10 on the bench on acrylic foam tape (#427, #414) |
| 15-84 | LibArmRootB | `15-84_Lib_arm_root_block_B_v02_6061_1pcs_machined` | v02 (#500: SendCutSend CNC; v01 (#427)) | 1 | machined | B's root block, the mirror image of 15-64 (SendCutSend CNC, #500) |
| 15-85 | StrapShortNarrow | `15-85_Storage_strap_short_narrow_v02_mild_steel_3.43mm_4pcs_laser` | v02 (#460: .135 in CRS; v01 (#427)) | 4 | laser | .135 in CRS strap 40 x 18 for J1 to J4 (#482; 15-65, J1 and J2 at 20 wide, is dropped) (was: J3 and J4, 15-65 J1 and J2, 20 wide) (#427) |
| 15-86 | CartBlockClamp | `15-86_Cart_block_clamp_bar_v02_mild_steel_1.9mm_8pcs_laser` | v02 (#460; v01 (#427)) | 8 | laser | 0.075 in mild steel bar 6.3 x 21 with two notches 13 apart on one long edge (2.4 wide, round-ended, 3.0 deep) for the M2, one per screw column of each MGN7H block: its two M2 bear on it and it bears on the printed carriage plate, in a pocket open to the plate's nearer end, pushed home against the pocket's closed end (#427, #460, storage lead) |
| 15-87 | TieBracketP | `15-87_Tie_bracket_cart_v01_6061_1pcs_machined` | v01 (#458) | 1 | machined | SendCutSend CNC from 6061: the StorageTie's +x bracket, an L block on the cartridge spine's -x face, 2 x M4 counterbored into the spine's wall under the tie, 2 x M3 tapped for the tie (#458) |
| 15-88 | TieBracketN | `15-88_Tie_bracket_lib_v01_6061_bar_0.25x1in_1pcs_stock` | v01 (#458) | 1 | stock | the StorageTie's -x bracket: 6061 flat bar 1/4 x 1 in sawn 13.5 long under the head plate's arm, 2 x M3 tapped from its top for the arm's screws and 2 x M3 tapped through for the tie (#458) |
| 15-89 | MagazineSeat | `15-89_Cart_magazine_seat_v01_1pcs_N0.4_PETG` | v01 (#475) | 1 | N0.4_PETG | printed: the magazine seat: D's cup, C's front arc and the bridge on the cartridge spine's -x face (2 x M4), D's leg on bar M; the seat switch pockets |
| 15-90 | BeamMountCB1Rx | `15-90_Beam_bracket_B1_rx_v01_1pcs_N0.4_PETG` | v01 (#475) | 1 | N0.4_PETG | printed: CB1's receiver bracket, an arm under the holder and a web bonded on the cartridge spine's -x face (replaces 15-55) |
| 15-97 | MagazineSeatCBack | `15-97_Cart_magazine_seat_C_back_v01_1pcs_N0.4_PETG` | v01 (#475) | 1 | N0.4_PETG | printed: the magazine seat's C back arc, C's leg on bar M, the lug for C's riser tie L7 (15-91 and 15-92 are kept for CB2's fixed brackets, 15-93 to 15-96 reserved by the storage lead) |
| 15-98 | CageTopRingA | `15-98_Lib_cage_top_ring_A_v01_1pcs_N0.4_PETG` | v01 (#482) | 1 | N0.4_PETG | library cage A's top ring: one C ring r 59.5..69, open over the lobe ears and the label ear, bridged outside the lobe ears, two key bosses, a tab onto 15-14 (print with supports under the tab), the bridges at 120 and 240 deg out to r 72, a breakaway print tie across the front gap (cut off after the epoxy cures) over two set-screw pins, debossed front arrows and MAX tick (#482) |
| 15-99 | CageTopRingB | `15-99_Lib_cage_top_ring_B_v01_1pcs_N0.4_PETG` | v01 (#482) | 1 | N0.4_PETG | the same for cage B, with a slot over pad arm B (#482) |
| 15-100 | CageBaseRingA | `15-100_Lib_cage_base_ring_A_v01_1pcs_N0.4_PETG` | v01 (#482) | 1 | N0.4_PETG | library cage A's base ring r 59.5..68, open round the pad arm and the carriage, a peg into the fin socket (#482) |
| 15-101 | CageBaseRingB | `15-101_Lib_cage_base_ring_B_v01_1pcs_N0.4_PETG` | v01 (#482) | 1 | N0.4_PETG | the same for cage B (#482) |
| 15-102 | CageSocketA | `15-102_Lib_cage_fin_socket_A_v02_1pcs_N0.4_PETG` | v02 (#494: the lock boss; v01 #482) | 1 | N0.4_PETG | socket on the spine fin's -x face for cage A's peg, 1 x M3 into the fin, a lip on the fin's -y edge against turning, the M3 x 16 lock screw's pilots in both walls and its 2.0 boss on the -x face (#482, #494) |
| 15-103 | CageSocketB | `15-103_Lib_cage_fin_socket_B_v02_1pcs_N0.4_PETG` | v02 (#494: the lock boss; v01 #482) | 1 | N0.4_PETG | the same for cage B, its M3 x 16 lock on the boss (#482, #494) |
| 15-104 | CageLeg | `15-104_Lib_cage_leg_v01_4pcs_N0.4_PETG` | v01 (#482) | 4 | N0.4_PETG | loose leg under a base ring's far side, at the old spider leg places (#482) |
| 15-105 | LibIdlerGuard | `15-105_Lib_idler_guard_v01_1pcs_N0.4_PETG` | v01 (#482) | 1 | N0.4_PETG | cover on the library idler's +x side, on a block under 15-14, 1 x M3 from below, keyed on the plate's +x edge (#482, C14) |
| 15-106 | CartIdlerGuard | `15-106_Cart_idler_guard_v01_1pcs_N0.4_PETG` | v01 (#482) | 1 | N0.4_PETG | shield on the cartridge C-side top idler's -x face, bonded on 15-87's top (#482, C14) |

For the owner: 2 rows are `TBD`: 15-48 and 15-49, which #390 removes. #436 made 15-11 and 15-16 `machined` and 15-38 `stock`. #430 made 15-42 and 15-43 `laser` around the 3693N11 idler. #410 set the other flat parts to `laser` at SendCutSend stock thicknesses, or to `machined` (the 608 carriers). The process token in each name changes when the owner picks one; the ID, name, version, tags and pcs stay.

### 16 Head interface

| Now | New | Refs |
| --- | --- | --- |
| `Head Interface/HeadInterface.FCStd`, `_Assembly.step`, `_Checks.txt` | `16-00_Head_interface_v01.FCStd`, `_assembly.step`, `_checks.txt` | build_head_interface.py, docs/head/INTERFACE.md |
| `Head Interface/HeadInterface_GripperA.step` | `16-01_Envelope_GripperA_v01_ref.step` | same |
| `Head Interface/HeadInterface_GripperB.step` | `16-02_Envelope_GripperB_v01_ref.step` | same |

## 4. What a group PR touches in RMR

- **13 generators** (`tools/build_*.py`). Each `Stem`/`DocName` and each composed `"%s-%s.step"` becomes a per-part table (ID, name, version, pcs, process). Then rebuild each one and diff the geometry, not just the names.
- **Docs:** `claude.md` (File Inventory: the CAD row, the generator rows), `docs/wiring/README.md`, `docs/head/INTERFACE.md`, `docs/wiring/bom_frame.csv`, `tools/draw_wiring.py` labels, `CAD/Filter Cartridge/Assembly jig/README.md`, `CAD/Filter Cartridge/Latch test/README.md`, `docs/storage/INTERFACE.md`, and the generated `*_Checks.txt`. ADR texts are dated records and keep the old names; the ADR index (`docs/adr/README.md`) gives the new paths.
- **Notes in other generators:** `build_head_interface.py` cites catch basin, tip cap and Gripper-A files in its report notes (`README.md`, section 4); the group 10, 11 and 14 PRs edit those strings and rerun it.
- **Cross-repo:** `build_filter_cartridge.py:170` reads `ThinMask_20261016.STEP`, and an external head build runs that generator. Rename both together, or keep the old path as an alias for one release.
- **SolidWorks:** rule 6. A standalone SLDPRT (PSU DIN mount, the catch basin, ResinMask) is renamed with `git mv`. An assembly's parts are renamed with `git mv` and the SLDASM is repointed with `ReplaceReferencedDocument`, then opened through the API to check for missing references (#323). Text refs are updated in the same PR.
- **History:** `git mv` per file. `git log --follow` keeps each file's history.
- **Scope:** one issue, one branch, one PR per group, so each PR rebuilds one to three generators.
