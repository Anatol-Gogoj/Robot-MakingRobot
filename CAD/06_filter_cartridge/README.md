# Filter cartridge (CAD group 6)

**State:** being printed and tested. **Open first:** the table below.

The cartridge holds the filter with the CNT film. The mask holds the cartridge: it is in [`07_mask/`](../07_mask/).

| You want | File | Pieces |
|---|---|---|
| cartridge body | `6-01_Cartridge_body_v02_3pcs_N0.4.step` | 3 |
| cartridge collar | `6-02_Collar_gap-0.10_printed_jaw_v01_3pcs_N0.4.step` | 3 |
| cartridge steel plate, laser cut | `6-04_Plate_v02_G90_galvanized_0.030in_4pcs_laser.dxf` | 3 (the fourth in the file's name was for the [latch test](../08_latch_test/)) |
| hand tool that holds the collar, if you work without the assembly jig | `6-03_Collar_spanner_v01_1pcs_N0.4.step` | 1 |
| to glue the plate to the body | [`plate_jig/README.md`](plate_jig/README.md) | |
| to put a filter in the cartridge | [`assembly_jig/README.md`](assembly_jig/README.md) | |

**Print only three cartridge bodies for now, and mark them TEST 1 to 3.** The thickness of the glue under the steel plate is measured on them. After that the body gets slightly shorter, about 0.15 mm by today's estimate, and only then is a full set printed.

Do not pick up a cartridge with Gripper-B's present 80 mm pad: it is wider than the cartridge's 78 mm opening. A smaller pad is planned (#580).

- None of these parts has been test-printed in today's version, so print one of each first.
- Collars: three, plus one spare. Assembly jig and knob: one each.
- Plate jig: one set for now (base, weight, glue stencil). The second set waits for the three test bodies. The stack is made for 12 levels. With fewer cartridges the weight does not reach them, so something flat has to fill the gap (#543).
- Print everything here with the **0.4 mm nozzle**.
- The material of the body and the collar is not decided yet (#326). The jigs' READMEs name theirs.
- Bodies printed from v01 have no notches in the roof, so the assembly knob cannot turn them.

**Do not print these:**

- `6-05_Plate_standin_printed_fit_only_v02_1pcs_N0.4.step` is a plastic plate for fit checks only. It does not replace the steel plate.
- The files in `model/` are exports of the models, for looking and for checks. They always show the current state, so their number stays v01.

Made by `tools/build_filter_cartridge.py`, `build_cartridge_jig.py` and `build_plate_jig.py`. Do not edit the files by hand.

## Old file names

These files were in `CAD/Filter Cartridge/` until December 2026. Older decision records, issues and pull requests use the old names.

| Old name | Now |
|---|---|
| `Print 0.4mm nozzle/FilterCartridge-Body.step` | `6-01` v02 |
| `Print 0.4mm nozzle/FilterCartridge-Collar-Gap-0.10.step` | `6-02` v01 |
| `Print 0.4mm nozzle/FilterCartridge-CollarSpanner.step` | `6-03` v01 |
| `FilterCartridge-Plate-G90-0.030in.dxf` | `6-04` v02 |
| `Print 0.4mm nozzle/FilterCartridge-PlateStandIn.step` | `6-05` v02 |
| `FilterCartridge-Shim.step` | not used. It is in [`90_superseded/`](../90_superseded/) as `6-06` v01 |
| `Assembly jig/CartridgeAssemblyJig*` | `assembly_jig/6-07` v03 |
| `Assembly jig/CartridgeKnob*` | `assembly_jig/6-08` v01 |
| `Plate jig/PlateBondJig.FCStd`, `_checks.txt` | `plate_jig/6-10` v01 |
| `Plate jig/PlateBondJig-Base.step`, `-Weight`, `-Stencil` | `plate_jig/6-11` v04, `6-12` v06, `6-13` v01 |
| `Plate jig/PlateBondJig-Ring*.dxf` | `plate_jig/6-14` v01 |
| `FilterCartridge.FCStd` and its STEP exports | `model/6-00_Cartridge_model_v01*` |
| `FilterCartridgePrintedFlange*` | `model/6-00_Cartridge_model_printed_flange_v01*` |
| `Print 0.4mm nozzle/FilterCartridge-Mask.step` | deleted. It was a retired mask with weak magnets |
