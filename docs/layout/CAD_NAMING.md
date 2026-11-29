# CAD file naming: plan

Plan for issue #271, written 2026-11-25, updated 2026-11-28 with the owner's decisions of that day, and updated 2026-11-29 with two process tokens and the group 15 file set. Nothing has been renamed yet. Names are from `origin/main` at `42a174c` (#293), except group 15, which is from `59916da` (#306). Where each folder goes, and the order of the moves, is in `README.md` in this folder.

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
| `N0.6_PET-CF` | PET-CF prints |
| `N0.4` alone | FFF on the 0.4 mm nozzle, material open |
| `cast_Ecoflex-00-10` | silicone cast in a printed mold (the Gripper-B pad, group 14) |
| `laser` (`laser_engrave` for an engrave layer) | laser-cut parts, and every profile-cut sheet part, SendCutSend metal included |
| `machined` | a part with milled features |
| `stock` | cut and drilled by hand from bought bar or tube |

A profile-cut sheet part carries its material and thickness as feature tags and stays `laser`, as `6-04_Plate_G90_galvanized_0.030in_..._laser` does (owner, 2026-11-29).

A process note follows the process when one part comes in several prints, for example `_N0.4_PLA_white` and `_N0.4_PLA_black` for the two colors of a two-color print.

## 2. Rules for RMR

1. **One ID space with the partner head-CAD repo.** Groups 1 to 9 are taken: 1 to 5 by the head, 6 to 8 by the shared filter cartridge, mask and latch test, and 9 by the head proposal. RMR-only subsystems take groups 10 and up, so an ID never means two parts. The same part gets the same name in both repos (6-01 is 6-01 everywhere). The groups below are agreed with the partner head-CAD repo.
2. **Print files** (STEP/STL/DXF that someone prints or cuts) take the full name, with `Npcs` and process.
3. **Sources and companions** take `ID_Part_vNN` plus a role suffix and no pcs or process: `.FCStd`, `.SLDPRT`, `_assembly.step`, `_checks.txt`, `_sketch.png`, `_section.png`. Use group ID `-00` for a model that covers several parts. Use `_ref` for reference geometry nobody prints.
4. **Versions become integers per part, numbered in git history order.** Date stamps go (git keeps the dates). Mappings: `v20260914-A` to `v01`, `-B` to `v02`, and so on. The tip cap and the lid diffuser each have an A in history (`01f7cec` and `4f2a1a2`), so their B becomes `v02`.
5. **Folders move in the same PR as their files** (`README.md` in this folder, section 5), so each file is moved once and each generator is edited once.
6. **SolidWorks files (Gripper-A, PSU DIN mount, the catch basin, ResinMask) are renamed inside SolidWorks only** (Rename in the FeatureManager, or Pack and Go). An SLDASM finds its parts by file name, so `git mv` would break `gripper assembly.SLDASM` and `finger assembly.SLDASM`.

Groups:

| Group | Holds | RMR folders today | Folder |
| --- | --- | --- | --- |
| 6 | filter cartridge (shared) | `Filter Cartridge/` (cartridge, print set, `Assembly jig/`) | `6_filter_cartridge/` |
| 7 | mask (shared) | `Filter Cartridge/Lobe hold/` mask, `Exploratory Masks/` (7-9x, reference) | `7_mask/` |
| 8 | latch test (shared) | `Filter Cartridge/Latch test/` | `8_latch_test/` |
| 10 | dispense | `150 mL Syringe Adapter/`, `Tip Cap/` | `10_dispense/` |
| 11 | spin coater | `Spincoater/`, `Spincoater/Lid Diffuser/` | `11_spin_coater/` |
| 12 | frame | `Endstops/`, `PowerSwitch2020Mount`, `PSU DIN mount` | `12_frame/` |
| 13 | control box and operator panel | `Control Box/`, `Operator Panel/` | `13_control_box/` |
| 14 | Gripper-A | `Gripper-A/` (SolidWorks: rename in SolidWorks) | `14_gripper_a/` |
| 15 | storage towers | `Mask Stowage/` (with the `StowageInterface` checks and envelope of #279; `StowageInterface.md` goes to `docs/storage/INTERFACE.md`), `Belt Elevator/` | `15_storage_towers/` |
| 16 | head interface | `Head Interface/` | `16_head_interface/` |
| 90 | superseded | `Filter Sandwich Subassembly/` (its files keep their 6-9x IDs) | `90_superseded/` |

## 3. Mapping (current stem, then proposed stem)

Extensions stay. "Refs" lists the text files outside the CAD tree that name the file. Most part exports are composed by their generator (`"%s-%s.step" % (Stem, name)`), so they show no refs but still change with the generator.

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
| `Filter Sandwich Subassembly/FilterSandwich_v20260908` (.FCStd) | `6-90_Filter_sandwich_v01` | superseded by the cartridge | none |
| `FilterSandwich_v20260909` (.FCStd) | `6-90_Filter_sandwich_v02` | | comments in build_filter_cartridge.py:75 and stowage_interface.py:400 (the proven bore) |
| `FilterSandwich_v20260908-00_LowerDisk`, `-01_UpperDisk` | `6-91_Sandwich_lower_disk_v01`, `6-92_Sandwich_upper_disk_v01`, no pcs or process (superseded) | owner, 2026-11-28 | none |
| `FilterSandwich_v20260909-A-00/-01`, `-B-00/-01` | `6-91_..._v02` / `v03`, `6-92_..._v02` / `v03`, no pcs or process | same | none |

### 7 Mask

| Now | Proposed | Process source | Refs |
| --- | --- | --- | --- |
| `Lobe hold/FilterCartridge-Mask-LobeHold` | `7-02_Mask_ThinMask20261016_LobeHold_v03_1pcs_N0.4` | owner, 2026-11-28 (Latch test README:311 still says 0.2 mm) | generator, Latch test README |
| `Exploratory Masks/ThinMask_20261016.STEP` | `7-90_Stencil_ThinMask20261016_v01_ref.STEP` | input pattern for every mask | **build_filter_cartridge.py:170 `StencilPattern`**, Latch test README; an external head build reads it through this generator |
| `Exploratory Masks/ResinMask_20261016` (.SLDPRT, .STEP) | `7-91_Stencil_ResinMask20261016_v01_ref` | dead end (Form 4L masks warped) | none; rename the SLDPRT in SolidWorks |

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

The version numbers in groups 6 to 8 come from the shared print list. #263 (the label ear, merged) changed the lobe-hold mask after that list was read, so its version is recounted in the group 6 to 8 PR. The seated ball pockets are on the unmerged `claude/ball-pocket-seats` branch, so RMR `main` may be one version behind on the masks. The group 6 to 8 PR checks with checksums which files are identical to the partner's. The shared print list and `Latch test/README.md` name the masks `N0.2`; the group 6 to 8 PR changes the README to the 0.4 mm nozzle and brings the shared print list's names in line with the partner head-CAD repo.

### 10 Dispense

Versions corrected on 2026-11-29 (#313): the first table missed `TipCap_v20261123-A` (`02fb0a0`) and `150mLSyringeAdapter_v20261120-A` (`19d16ad`), which rule 4 counts.

| Now | Proposed | Process source | Refs |
| --- | --- | --- | --- |
| `150mLSyringeAdapter_v20260914-A` (.FCStd) | `10-00_Syringe_adapter_150mL_v01.FCStd` | model | none |
| `..._v20260915-A`, `..._v20260916-A`, `..._v20261123-A` (.FCStd) | `10-00_..._v03`, `v04`, `v06` (0914-B has no FCStd but takes v02; 1120-A, in history only, takes v05) | | build_plunger_wedge.py (0916-A, 1123-A) |
| `..._v20261123-A_Checks.txt`, `_Sketch.png` | `10-00_Syringe_adapter_150mL_v06_checks.txt`, `_sketch.png` | | generator |
| `-CylinderBodyClamp` at 0914-A, 0914-B, 0915-A, 0916-A | `10-01_Barrel_clamp_v01_1pcs_N0.4_PLA` ... `v04_1pcs_N0.4_PLA` | owner, 2026-11-28 | none |
| `-PlungerClamp` at 0914-A, 0914-B | `10-02_Plunger_clamp_v01_1pcs_N0.4_PLA`, `v02_...` (superseded by 10-03 and 10-04) | owner, 2026-11-28 | none |
| `..._v20261123-A-WedgeFrame` | `10-03_Plunger_wedge_frame_v02_1pcs_N0.4_PETG` | owner, 2026-11-28 | generator |
| `..._v20261123-A-WedgeSlider` | `10-04_Plunger_wedge_slider_v02_1pcs_N0.4_PETG` | owner, 2026-11-28 | generator |
| `Tip Cap/TipCap_v20261124-B` (.FCStd) | `10-10_Tip_cap_v03.FCStd` (1123-A and 1124-A are in history) | model | build_tip_cap.py |
| `_Assembly`, `_AssemblyOpen`, `_Checks`, `_Sketch` | `10-10_Tip_cap_v03_assembly`, `_assembly_open`, `_checks`, `_sketch` | | generator; `build_head_interface.py:141` cites `TipCap_v20261124-B_Checks.txt` in a note |
| `-CapArm`, `-CapYoke`, `-HornTube`, `-StopperCup`, `-StrutBody`, `-StrutEye` | `10-11_Cap_arm`, `10-13_Cap_yoke`, `10-14_Horn_tube`, `10-15_Stopper_cup`, `10-16_Strut_body`, `10-17_Strut_eye`, each `_v03_1pcs_N0.4_ASA`, except `10-14_Horn_tube_v02` (first in 1124-A) | owner, 2026-11-28 (ASA replaces the PETG that `TipCap_v20261124-B_Checks.txt` names; the generator's text changes with the rename) | generator |
| `-CapShim` | removed in B (no file on `main`); 10-12 stays unused | | |

### 11 Spin coater

| Now | Proposed | Process source | Refs |
| --- | --- | --- | --- |
| `242mmCatchBasinSpincoater` (.SLDPRT, .STEP) | `11-01_Catch_basin_242mm_v01.SLDPRT`, `11-01_Catch_basin_242mm_v01_1pcs_N0.6_PET-CF.STEP` | owner, 2026-11-28 | build_basin_no_argon.py (`SourcePath`), `build_head_interface.py:129` (a note), `docs/head/INTERFACE.md`; rename the SLDPRT in SolidWorks |
| `242mmCatchBasinSpincoater_Checks.txt`, `_Sections.png` | `11-01_Catch_basin_242mm_v01_checks.txt`, `_sections.png` | | generator |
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
| `PSU DIN mount` (.SLDPRT, .STEP) | `12-07_PSU_DIN_mount_v01.SLDPRT`, `..._v01_1pcs_N0.4.STEP` (PLA or PETG). Refs: `tools/draw_wiring.py:6743`, `docs/adr/0010`, `docs/wiring/bom_frame.csv`. Rename the SLDPRT in SolidWorks |

### 13 Control box and operator panel

| Now | Proposed | Process source | Refs |
| --- | --- | --- | --- |
| `Control Box/ControlBoxBlocks` (.FCStd, .step) | `13-00_Control_box_blocks_v01` | model | claude.md, docs/wiring/README.md, build_box_model.py |
| `Operator Panel/OperatorPanel` (.FCStd, .step) | `13-10_Operator_panel_v01` | model | claude.md, build_operator_panel.py, draw_wiring.py |
| `OperatorPanel_Bracket` | `13-11_Operator_panel_bracket_v01_1pcs_N0.4_PLA` | owner, 2026-11-28; to become PETG later (`build_operator_panel.py:444` says "all PETG") | claude.md |
| `OperatorPanel_CradleLeft` / `_CradleRight` | `13-12_Operator_panel_cradle_left` / `13-13_..._right`, `_v01_1pcs_N0.4_PLA` | same | claude.md |

### 14 Gripper-A (SolidWorks: rename inside SolidWorks, then commit)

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

| Now | Proposed | Refs |
| --- | --- | --- |
| `Mask Stowage/MaskStowage` (.FCStd), `_Checks.txt`, `_Sketch.png` | `15-00_Mask_stowage_v01.FCStd`, `_checks.txt`, `_sketch.png` | build_mask_stowage.py |
| `Mask Stowage/StowageInterface.md` | moves to `docs/storage/INTERFACE.md` (prose, not CAD; mirrors `docs/head/INTERFACE.md`) | build_stowage_interface.py, claude.md, ADR-0024 and the ADR index (dated, keep the old name) |
| `Mask Stowage/StowageInterface_Checks.txt`, `_Envelope.step` | `15-01_Stowage_interface_v01_checks.txt`, `15-01_Stowage_interface_v01_envelope_ref.step` (companions of the interface, #279) | build_stowage_interface.py, claude.md |
| `Belt Elevator/BeltElevator_v20261128-E` (.FCStd, `_Assembly.step`, `_Checks.txt`) | `15-10_Belt_elevator_v04.FCStd`, `_assembly.step`, `_checks.txt` (A, C, D and E are in `main`'s history, rule 4) | build_belt_elevator.py |
| `Belt Elevator/BeltElevator_v20261128-E-<Part>` (39 part STEPs) | `15-11` onward, one ID per part, with version, pcs and process | same |

The `-E` set is v4 (#300, merged as #306). The group 15 builder writes the per-part table: each part's ID, version, count and process, taken from the part's role in `build_belt_elevator.py` (printed, cut or steel). With the tokens above, a profile-cut 6061 or mild steel plate is `laser` with its material and thickness as tags, a milled 6061 part is `machined`, and a part cut from 1018 tube or bar is `stock`.

### 16 Head interface

| Now | Proposed | Refs |
| --- | --- | --- |
| `Head Interface/HeadInterface.FCStd`, `_Assembly.step`, `_Checks.txt` | `16-00_Head_interface_v01.FCStd`, `_assembly.step`, `_checks.txt` | build_head_interface.py, docs/head/INTERFACE.md |
| `Head Interface/HeadInterface_GripperA.step` | `16-01_Envelope_GripperA_v01_ref.step` | same |
| `Head Interface/HeadInterface_GripperB.step` | `16-02_Envelope_GripperB_v01_ref.step` | same |

## 4. What a group PR touches in RMR

- **13 generators** (`tools/build_*.py`). Each `Stem`/`DocName` and each composed `"%s-%s.step"` becomes a per-part table (ID, name, version, pcs, process). Then rebuild each one and diff the geometry, not just the names.
- **Docs:** `claude.md` (File Inventory: the CAD row, the generator rows), `docs/wiring/README.md`, `docs/head/INTERFACE.md`, `docs/wiring/bom_frame.csv`, `tools/draw_wiring.py` labels, `CAD/Filter Cartridge/Assembly jig/README.md`, `CAD/Filter Cartridge/Latch test/README.md`, `CAD/Mask Stowage/StowageInterface.md`, and the generated `*_Checks.txt`. ADRs are dated records and keep the old names.
- **Notes in other generators:** `build_head_interface.py` cites catch basin, tip cap and Gripper-A files in its report notes (`README.md`, section 4); the group 10, 11 and 14 PRs edit those strings and rerun it.
- **Cross-repo:** `build_filter_cartridge.py:170` reads `ThinMask_20261016.STEP`, and an external head build runs that generator. Rename both together, or keep the old path as an alias for one release.
- **SolidWorks:** Gripper-A, PSU DIN mount, the catch basin and ResinMask are renamed in SolidWorks by the owner. Text refs to them get updated afterwards.
- **History:** `git mv` per file. `git log --follow` keeps each file's history.
- **Scope:** one issue, one branch, one PR per group, so each PR rebuilds one to three generators.
