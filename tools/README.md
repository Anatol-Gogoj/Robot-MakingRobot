# Tools

Scripts that make the CAD files, the drawings and the lists, and scripts that check them. Files made by a script are never edited by hand: change the script and run it again.

- **FreeCAD scripts** run with FreeCAD's console program, from the root of the repository. FreeCAD 1.1 is the version in use: `"C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_tip_cap.py`. It can end without an error code when a script fails, so read its output.
  - `build_box_model.py`, `build_operator_panel.py`, `build_plate_jig.py` and `build_sla_ring.py` do not start this way. Use the command at the top of each script.
- **Python scripts** run with plain Python 3: `python tools/check_wiring_pins.py`.

The comment at the top of each script says what it reads, what it writes and what else it needs.

## 1. CAD generators (FreeCAD)

| Script | Makes | In |
|---|---|---|
| `build_filter_cartridge.py` | filter cartridge, its steel plate, the stamping mask | `CAD/06_filter_cartridge/` and `CAD/07_mask/` |
| `build_cartridge_jig.py` | jig and knob to assemble a cartridge | `CAD/06_filter_cartridge/assembly_jig/` |
| `build_plate_jig.py` | jig to glue the steel plates | `CAD/06_filter_cartridge/plate_jig/` |
| `build_latch_test.py` | test masks and test pile | `CAD/08_latch_test/` |
| `mask_generator/` | masks from the P and N drawings of a device. A program with its own window. See its [README](mask_generator/README.md) | your mask library, outside this repository |
| `build_plunger_wedge.py` | syringe adapter v06 and its plunger clamp | `CAD/10_dispense/` |
| `build_tip_cap.py` | syringe tip cap | `CAD/10_dispense/` |
| `build_basin_no_argon.py` | catch basin without the argon channel | `CAD/11_spin_coater/` |
| `build_lid_diffuser.py` | argon diffuser in the lid | `CAD/11_spin_coater/` |
| `build_box_model.py` | control box block model | `CAD/13_control_box/` |
| `build_operator_panel.py` | operator panel | `CAD/13_control_box/` |
| `build_panel_mount.py` | the operator panel's sliding mount (13-30) and its plug carrier (13-31) | `CAD/13_control_box/` |
| `build_mask_stowage.py` | layout of the belt towers (parked) | `CAD/15_storage_towers/` |
| `build_belt_elevator.py` | belt towers and their shop files (parked) | `CAD/15_storage_towers/` |
| `build_camera_holder.py` | head camera holder and light | `CAD/16_head_interface/` |
| `build_enclosure_skin.py` | acrylic skin | `CAD/17_enclosure/` |
| `build_enclosure_tent.py` | tent | `CAD/17_enclosure/` |
| `build_asbuilt_assembly.py`, with `machine_parts.py` and `machine_checks.py` | the machine as scanned and as planned (18-01), with its clash checks and the table of its moving parts | `CAD/18_machine_assembly/` |
| `check_machine_routes.py`, with `machine_routes.py` | cable and hose routes of the planned machine (18-02), with their smallest gaps over all allowed poses. It also writes the cut lengths in [`docs/wiring/ROUTES.md`](../docs/wiring/ROUTES.md) | `CAD/18_machine_assembly/` |
| `build_machine_assembly.py` | every design in its planned place (18-00) | `CAD/18_machine_assembly/` |
| `build_x1_tower.py`, with `x1_tower_model.py` and `x1_tower_views.py` | X1 storage tower (earlier concept) | `CAD/19_x1_tower/` |
| `x1_tower_animation.py` | the X1 tower's animations | `CAD/19_x1_tower/` |
| `x1p/build_x1p_step1.py`, `x1p/build_x1p_groove_gauge.py` | X1P storage tower: test pieces of step 1, with their checks | `CAD/19_x1p_tower/` |
| `x1p/build_x1p_step2.py`, with `x1p_geom.py`, `x1p_step2_model.py`, `x1p_cassette_b.py` and `x1p_fasteners.py` | X1P's hand-moved prototype: model and gap checks. It takes the mask from `x1_tower_model.py`, which opens a file in `CAD/19_x1_tower/`, so keep that folder | `CAD/19_x1p_tower/` |
| `x1p/build_x1p_step2_files.py` | the prototype's print and laser files, and its screw count | `CAD/19_x1p_tower/parts/` |
| `x1p/render_x1p_step2.py` | the prototype's pictures | `CAD/19_x1p_tower/` |
| `x1p/build_x1p_sheet_v04.py` | the prototype's laser parts laid out again for one 12 x 24 in sheet. Plain Python, no FreeCAD | `CAD/19_x1p_tower/parts/` |
| `x1p/build_x1p_step3.py`, with `x1p_step3_inputs.py`, `x1p_step3_model.py`, `x1p_step3_screws.py` and `x1p_step3_motion.py` | X1P's first version with motors: model, checks of all motions, and the page of motions for the firmware. Every number that is not measured yet is one line in the inputs file. About 15 minutes in one piece; its header says how to split it | `CAD/19_x1p_tower/`, `docs/storage/X1P_STEP3_MOTION.md` |
| `x1p/build_x1p_step3_files.py` | step 3's print and laser files, with a check that no print needs supports, and the list of all parts | `CAD/19_x1p_tower/parts/` |
| `x1p/render_x1p_step3.py` | step 3's pictures | `CAD/19_x1p_tower/` |
| `export_gripper_b.py` | Gripper-B's assembly STEP | `CAD/20_gripper_b/` |
| `build_thickness_gauge_fixture.py` | desk fixture of the thickness gauge (not for print yet) | `CAD/21_thickness_gauge/` |
| `build_sla_ring.py` | Gripper-B's ring for resin printing | `CAD/20_gripper_b/R210_redesign/09_head_proposal/sla_ring/` |
| `build_foam_pad.py` | Gripper-B's foam press pad with its gluing jig, and the pusher foot with its step at r 56.2 | `CAD/20_gripper_b/R210_redesign/09_head_proposal/foam_pad/` and `foot_r56.2/` |

## 2. Interfaces: numbers that several parts share

| Script | Holds or makes | Text |
|---|---|---|
| `build_head_interface.py` | space and travel of both heads, and the firmware's keep-out zones | [`docs/head/INTERFACE.md`](../docs/head/INTERFACE.md) |
| `keepout_table.py` | writes those zones into the firmware and both control pages. `build_head_interface.py` calls it | |
| `stowage_interface.py`, `build_stowage_interface.py` | belt towers (parked) | [`docs/storage/INTERFACE.md`](../docs/storage/INTERFACE.md) |
| `enclosure_interface.py`, `build_enclosure_interface.py` | enclosure | [`docs/enclosure/INTERFACE.md`](../docs/enclosure/INTERFACE.md) |
| `x1_tower_interface.py` | X1 tower | [`docs/storage/X1_TOWER.md`](../docs/storage/X1_TOWER.md) |

## 3. Drawings, lists and pictures

| Script | Makes | In |
|---|---|---|
| `draw_wiring.py` | wiring diagrams, plates, cut files, control box parts list | `docs/wiring/` |
| `draw_box_assembly.py` | how the control box goes together | `docs/wiring/` |
| `draw_operator_panel_assembly.py` | how the operator panel goes together | `docs/wiring/` |
| `draw_lid_diffuser.py` | an early sketch of the lid diffuser | `docs/spincoater/` |
| `build_purchase_bom.py` | the main purchase list. Reads `purchase_bom_lead_lines.csv` | `docs/BOM_PURCHASE_2026-12-08*` |
| `build_bom_order.py` | order list of the tip cap and the argon purge | `docs/BOM_ORDER.md` |
| `export_meshes.py`, `cad_mesh.py`, `render_meshes.py` | pictures and animations of CAD files, without a FreeCAD window. `render_meshes.py shots` draws a set of titled pictures with legends | where you say |

## 4. Checks

| Script | Checks |
|---|---|
| `check_wiring_pins.py` | the drawn pins against the firmware's pins |
| `check_dxf.py` | laser files with one part. Pass the files as arguments, or it checks nothing |
| `check_nest.py` | laser files with several parts on one sheet. Pass the files as arguments, or it checks nothing |
| `check_tower_constants.py` | the firmware's storage tower numbers against `stowage_interface.py` |
| `keepout_host_test.py` | the firmware's keep-out test, on a PC. Needs a C++ compiler |
| `syringe_guard_host_test.py` | the firmware's syringe guard, on a PC. Needs a C++ compiler |
| `lid_chuck_host_test.py` | that the firmware opens the lid only over a stopped chuck, on a PC. Needs a C++ compiler |
| `spincoater_host_test.py` | that the chuck's motor stays on until the chuck stands at its zero angle, on a PC. Needs a C++ compiler |
| `rmr_stop_host_test.py` | which commands a Stop (`M410`) skips and which still run, on a PC. Needs a C++ compiler |
| `g28_rules_host_test.py` | when `G28` homes X and Y, moves the lid and clears the lock after a motor-power loss, for each head, on a PC. Needs a C++ compiler |
| `check_x1_tower_motion.py` | gaps of the X1 tower along its movements (FreeCAD) |
| `x1_tower_stiffness.py` | sag and tilt of the X1 tower's deck |
| `x1_check/` | checker and parts list for the X1 tower's detailed design. See its [README](x1_check/README.md) |

## 5. Control pages and studies

| Script | Does |
|---|---|
| `sync_runlog.py` | copies the Run Log code from `RMR_Controller.html` to `RMR_Touch.html` |
| `sync_panels.py` | copies the shared panels (`ui/src/panels.css` and `panels.js`, the Plan and the Masks tab) and the run plan (`ui/src/run_plan.js`) into both pages |
| `contrast_check.py` | checks the color themes of both pages for readable contrast |
| `layout_study/` | the study that found the control box layout (ADR-0010) |
| `thickness_gauge_calc.py` | the numbers of the layer thickness gauge study ([`docs/sensors/THICKNESS_GAUGE.md`](../docs/sensors/THICKNESS_GAUGE.md)) |
| `thickness_gauge_capture.py` | takes and fits the camera pictures of the thickness gauge's desk test. `--selftest` needs no camera; no real camera has been tried yet |
