# Filter cartridge and stamping mask

**State:** being printed and tested. **Open first:** the table below.

The cartridge holds the filter. The mask holds the cartridge and has the stencil that gives the electrode its shape. [Gripper-B](../20_gripper_b/) picks up the mask.

| You want | File | Pieces |
|---|---|---|
| **the mask to print** | `Lobe hold/FilterCartridge-Mask-LobeHold.step` | 1, then test it before you print more |
| cartridge body | `Print 0.4mm nozzle/FilterCartridge-Body.step` | 3 |
| cartridge collar | `Print 0.4mm nozzle/FilterCartridge-Collar-Gap-0.10.step` | 3 |
| cartridge steel plate, laser cut | `FilterCartridge-Plate-G90-0.030in.dxf` | 4 |
| hand tool that holds the collar, if you work without the assembly jig | `Print 0.4mm nozzle/FilterCartridge-CollarSpanner.step` | 1 |
| to glue the plate to the body | [`Plate jig/README.md`](Plate%20jig/README.md) | |
| to put a filter in the cartridge | [`Assembly jig/README.md`](Assembly%20jig/README.md) | |

- Print everything here with the **0.4 mm nozzle**. Print the mask with the stencil down and a **first layer of 0.1 mm**, because the stencil is that thin.
- The material of the mask, the body and the collar is not decided yet (#326). The jigs' READMEs name theirs.
- A mask made before 2026-12-11 does not fit the head: its frame is the mirror image ([ADR-0039](../../docs/adr/0039-mask-frame-mirrored-to-meet-the-head.md)).

**Do not print these:**

- `Print 0.4mm nozzle/FilterCartridge-Mask.step` is a retired mask, for an older way to hold it on the cartridge.
- `FilterCartridge-Shim.step` is not used.
- `Print 0.4mm nozzle/FilterCartridge-PlateStandIn.step` is a plastic plate for fit checks only. It does not replace the steel plate.
- The other files at the top of this folder, `FilterCartridge.FCStd`, `FilterCartridge-*.step` and `FilterCartridgePrintedFlange*`, are exports of the models.

`Latch test/` holds test masks and a test pile, not machine parts. Its [README](Latch%20test/README.md) has the test procedure. That README still asks for a 0.2 mm nozzle in places: use 0.4 mm.

Made by `tools/build_filter_cartridge.py`, `build_cartridge_jig.py`, `build_plate_jig.py` and `build_latch_test.py`. Do not edit the files by hand.
