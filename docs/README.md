# Documents

One line per document. For the machine itself, start with the [README](../README.md) of the repository. For CAD files, see [`CAD/README.md`](../CAD/README.md).

## Work at the machine

| Document | What it is |
|---|---|
| [`bench/RUN_SHEET.md`](bench/RUN_SHEET.md) | the bench checklist: safety rules and the open tasks |
| [`bench/RUN_SHEET_2026-08_results.md`](bench/RUN_SHEET_2026-08_results.md) | results of the finished bench tasks, August and September 2026. Do not work from it |
| [`head/DISPENSE_150ML.md`](head/DISPENSE_150ML.md) | settings for the 150 mL syringe, and where they come from |
| [`spincoater/ODRIVE_CONFIG.md`](spincoater/ODRIVE_CONFIG.md) | the settings of the spin coater's motor controller (ODrive S1) |
| [`spincoater/SpincoaterPinMap.jfif`](spincoater/SpincoaterPinMap.jfif) | the pins of the ODrive's connector J11 |

`spincoater/lid_diffuser_sketch.png` is an early sketch. The current lid diffuser is in [`CAD/11_spin_coater/`](../CAD/11_spin_coater/).

## Wiring

| Document | What it is |
|---|---|
| [`wiring/README.md`](wiring/README.md) | list of all wiring sheets, plates and cut files. They show the planned control box |
| [`wiring/wiring_schematic_legal.pdf`](wiring/wiring_schematic_legal.pdf) | sheet 1, every circuit on one page |
| [`wiring/wiring_din_rails_legal.pdf`](wiring/wiring_din_rails_legal.pdf) | sheets 2A to 2E, the same circuits as they lie in the box |
| [`wiring/PIN_MAP.md`](wiring/PIN_MAP.md) | every Arduino Mega pin and how to wire it |
| [`wiring/ROUTES.md`](wiring/ROUTES.md) | where each cable and hose runs on the planned machine, and how long to cut it. Do not cut from it yet |
| [`wiring/interface.md`](wiring/interface.md) | every pin, fuse and cable place, also the reserved and the free ones |
| [`wiring/box_assembly_letter.pdf`](wiring/box_assembly_letter.pdf) | how the control box goes together |
| [`wiring/operator_panel_assembly_letter.pdf`](wiring/operator_panel_assembly_letter.pdf) | how the operator panel goes together |

## Buy

| Document | What it is |
|---|---|
| [`BOM_PURCHASE_2026-12-08.xlsx`](BOM_PURCHASE_2026-12-08.xlsx) | the main purchase list, by priority. The `.csv` files beside it hold the same sheets. **Order only the lines with the status `to buy`.** `check first`: buy it only if an earlier order never arrived. `stock first`: look in the lab's bins first. The rest is not to be bought now |
| [`BOM_ORDER.md`](BOM_ORDER.md) | order list of the tip cap and the argon purge only |
| [`wiring/bom_frame.csv`](wiring/bom_frame.csv) | parts of the control box and its frame |

## Design contracts

These say how much space, travel and which signals each part may use. Read them before you change a part.

| Document | For |
|---|---|
| [`head/INTERFACE.md`](head/INTERFACE.md) | both gantry heads, the syringe and the camera |
| [`storage/README.md`](storage/README.md) | mask and cartridge storage |
| [`enclosure/INTERFACE.md`](enclosure/INTERFACE.md) | the enclosure |
| [`sensors/SENSOR_HUB.md`](sensors/SENSOR_HUB.md) | the USB sensor hub (nothing is built yet) |
| [`sensors/HEAD_CAMERA.md`](sensors/HEAD_CAMERA.md) | the program that reads mask tags and checks stencils with the head camera (the camera is not bought yet) |
| [`sensors/THICKNESS_GAUGE.md`](sensors/THICKNESS_GAUGE.md) | an optical gauge for the thickness of one layer: study and desk test (nothing is bought or built yet) |

## Decisions and rules

| Document | What it is |
|---|---|
| [`adr/README.md`](adr/README.md) | why things are the way they are: one short record per decision |
| [`layout/CAD_NAMING.md`](layout/CAD_NAMING.md) | naming rules for CAD files |
| [`layout/README.md`](layout/README.md) | the plan for the folders of this repository. It is not about the machine's layout |
| [`../claude.md`](../claude.md) | rules for work on this repository, one line per gotcha, and where the details are |

## Firmware and control pages

| Document | What it is |
|---|---|
| [`firmware/REFERENCE.md`](firmware/REFERENCE.md) | axes, pins, settings, G-code, build, and the list of changed Marlin files |
| [`firmware/GOTCHAS.md`](firmware/GOTCHAS.md) | the numbered traps, in full |
| [`firmware/BENCH_FINDINGS.md`](firmware/BENCH_FINDINGS.md) | what was measured on the machine or read from the code |
| [`spincoater/CONTRACT.md`](spincoater/CONTRACT.md) | the spin coater's commands `M750` to `M754`: every printed line, failure and time limit |
| [`../ui/UI_REFERENCE.md`](../ui/UI_REFERENCE.md) | the two control pages in detail |
