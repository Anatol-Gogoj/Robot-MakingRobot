# CAD

One folder per part of the machine. Each folder's `README.md` names its state and the file to open first.

| Folder | What it is | State | Open first |
|---|---|---|---|
| [`14_gripper_a/`](14_gripper_a/) | Gripper-A, the first head | on the machine | `14-00_Gripper_A_assembly.SLDASM` |
| [`20_gripper_b/`](20_gripper_b/) | Gripper-B, the next head. Its source files and most print files are in [`R210_redesign/`](20_gripper_b/R210_redesign/), with an older cassette and a magazine | designed, not on the machine | `20-00_Gripper_B_head_v01_assembly.step` |
| [`06_filter_cartridge/`](06_filter_cartridge/) | filter cartridge, with the jigs to glue and assemble it | being printed and tested | its README |
| [`07_mask/`](07_mask/) | stamping mask, and the stencil pattern in it | shape ready, waits for the real electrode designs | its README |
| [`08_latch_test/`](08_latch_test/) | test masks and a test pile for magnetic latches | **parked**, not machine parts | do not print |
| [`10_dispense/`](10_dispense/) | syringe adapter and tip cap | adapter in use, tip cap not built | its README |
| [`11_spin_coater/`](11_spin_coater/) | catch basin and the lid's argon diffuser | designed, not printed | `11-10_Lid_diffuser_v02_assembly.step` |
| [`12_frame/`](12_frame/) | endstop, power switch and power supply mounts | partly in use | its README |
| [`13_control_box/`](13_control_box/) | control box and operator panel | panel built, box in assembly | `13-00_Control_box_blocks_v01.step` |
| [`15_storage_towers/`](15_storage_towers/) | belt towers for masks and cartridges | **parked**, the fallback | do not print or order |
| [`19_x1p_tower/`](19_x1p_tower/) | X1P, the printable forklift tower, the plan for storage | hand-moved prototype, printed in part, not put together, not tested. First version with motors (step 3) drawn, not built; files marked `_NOT_FOR_PRINT` or `_NOT_FOR_CUT` are not released | `19-61_X1P_step2_v04_overall.png`, `19-20_X1P_step3_v01_overall.png` |
| [`19_x1_tower/`](19_x1_tower/) | X1 forklift tower, the concept before X1P | earlier concept, do not print or cut | `19-00_X1_tower_v01_cycle.gif` |
| [`16_head_interface/`](16_head_interface/) | the space each head needs, and the head camera holder | reference | `16-00_Head_interface_v01_assembly.step` |
| [`17_enclosure/`](17_enclosure/) | acrylic skin and tent around the machine | paused, do not cut | `17-10_Enclosure_skin_v01_assembly.step` |
| [`18_machine_assembly/`](18_machine_assembly/) | the whole machine | reference | `18-01_Asbuilt_assembly_v01_asscanned_view_iso.png` |
| [`21_thickness_gauge/`](21_thickness_gauge/) | desk fixture for the layer thickness gauge test | drawn, waits for measurements, do not print | `21-00_Thickness_gauge_fixture_v01_assembly.step` |
| [`90_superseded/`](90_superseded/) | old versions of parts from the other folders | do not print or use | - |

A STEP file opens in any CAD program. An `.FCStd` file needs FreeCAD 1.1. `.SLDPRT` and `.SLDASM` files need SolidWorks.

**Do not edit a file that a script makes.** Most folders are written by a script in [`tools/`](../tools/README.md). Change the script and run it again.

## How to read a file name

`10-03_Plunger_wedge_frame_v02_1pcs_N0.4_PETG.step`

| Piece | Meaning |
|---|---|
| `10-03` | group 10 (dispense), part 3. The group is the folder's number. Groups 6 to 8 have a zero in the folder's name only: `6-01` is in `06_filter_cartridge/` |
| `Plunger_wedge_frame` | the part |
| `v02` | version 2 of this part. Use the highest number, unless the folder's README says otherwise |
| `1pcs` | make one |
| `N0.4_PETG` | how to make it: 0.4 mm nozzle, PETG |

| Process in the name | Meaning |
|---|---|
| `N0.4_PLA`, `N0.4_PETG`, `N0.4_ASA` | printed, 0.4 mm nozzle |
| `N0.6_PET-CF`, `N0.4_PET-CF` | printed, 0.6 or 0.4 mm nozzle |
| `N0.2_PETG`, `N0.2_PLA` | printed, 0.2 mm nozzle (only in `R210_redesign/`) |
| `N0.4` alone | printed, 0.4 mm nozzle, material not decided yet |
| `SLA_ClearV5` | resin print, Clear V5 |
| `laser` | laser cut. `laser_engrave` is the engraving for the same sheet |
| `machined` | needs a mill or a lathe |
| `not-for-print` | drawn, waits for measurements: do not print (only in `21_thickness_gauge/`) |
| `stock` | cut by hand from bought bar, tube or film |

A `.dxf` with `nest` in its name is several laser parts laid out on one sheet. Any other name with no `pcs` and no process is not a file to print or cut: it is a source (`.FCStd`, `.SLDPRT`), an `_assembly`, a check report (`_checks.txt`), a picture, or a reference shape (`_ref`). Two exceptions: the pad's mold `20-11` is a print, but its process is not recorded. The plate jig's parts `6-11`, `6-12` and `6-13` are prints, and the jig's README says how to print them.

The files in `20_gripper_b/R210_redesign/` keep the names their designer gave them. The full naming rules are in [`docs/layout/CAD_NAMING.md`](../docs/layout/CAD_NAMING.md). They do not list groups 20 (Gripper-B) and 21 (thickness gauge) yet. For groups 6 to 8 they still show the old folders; the table above has the new ones.

## Old folder names

Older decision records (`docs/adr/`), issues and pull requests use these names:

| Old name | Now |
|---|---|
| `150 mL Syringe Adapter/`, `Tip Cap/` | `10_dispense/` |
| `Spincoater/`, `Spincoater/Lid Diffuser/` | `11_spin_coater/` |
| `Endstops/`, `PSU DIN mount`, `PowerSwitch2020Mount` | `12_frame/` |
| `Control Box/`, `Operator Panel/` | `13_control_box/` |
| `Filter Cartridge/`, with `Print 0.4mm nozzle/`, `Assembly jig/`, `Plate jig/` | `06_filter_cartridge/` |
| `Filter Cartridge/Lobe hold/`, `Exploratory Masks/` | `07_mask/` |
| `Filter Cartridge/Latch test/` | `08_latch_test/` |
| `Gripper-A/` | `14_gripper_a/` |
| `R210_redesign/` | `20_gripper_b/R210_redesign/` |
| `Belt Elevator/`, `Mask Stowage/`, `Four Stack/` | `15_storage_towers/` |
| `Head Interface/` | `16_head_interface/` |
| `Filter Sandwich Subassembly/` | `90_superseded/90_filter_sandwich/` |
