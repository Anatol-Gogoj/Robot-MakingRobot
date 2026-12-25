# Stamping mask (CAD group 7)

**State:** the shape is ready, the electrode pattern is a stand-in. **Open first:** `7-02_Mask_ThinMask20261016_LobeHold_v06_1pcs_N0.4.step`.

The mask has the stencil that gives the electrode its shape. It holds the [filter cartridge](../06_filter_cartridge/), and [Gripper-B](../20_gripper_b/) picks up both.

| You want | File |
|---|---|
| **the mask** | `7-02_Mask_ThinMask20261016_LobeHold_v06_1pcs_N0.4.step` |
| the stencil pattern in it, an input for the script and not a print | `7-90_Stencil_ThinMask20261016_v01_ref.STEP` |
| the mask on its cartridge, in FreeCAD. It always shows the current state, so its number stays v01 | `7-00_Mask_LobeHold_model_v01.FCStd` |
| a mask from your own drawings (trial, not for printing yet) | [`tools/mask_generator/`](../../tools/mask_generator/README.md) |

**Do not print masks for making devices yet.** This file has a stand-in pattern. The real masks wait for the electrode designs and for the step by which the chuck turns between stamps (#339). They will be made with `tools/mask_generator/`. One trial print of this file is fine, to check the first layer and the fit.

- Print with the **0.4 mm nozzle**, the stencil down and a **first layer of 0.1 mm**, because the stencil is that thin.
- The material is not decided yet (#326).
- A mask made before 2026-12-11 does not fit the head: its frame is the mirror image ([ADR-0039](../../docs/adr/0039-mask-frame-mirrored-to-meet-the-head.md)).

Made by `tools/build_filter_cartridge.py`, except `7-90`, which is the owner's drawing. Do not edit the other files by hand.

An older stencil, made for a resin print, is in [`90_superseded/`](../90_superseded/).

## Old file names

| Old name | Now |
|---|---|
| `Filter Cartridge/Lobe hold/FilterCartridge-Mask-LobeHold.step` | `7-02` v06 |
| `Filter Cartridge/Lobe hold/FilterCartridgeLobeHold.FCStd` | `7-00` v01 |
| `Exploratory Masks/ThinMask_20261016.STEP` | `7-90` v01 |
