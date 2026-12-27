# Belt storage towers (CAD group 15)

**State: PARKED since 2026-12-11.** Do not print, cut or order anything here. The plan for storage is the X1P tower in [`19_x1p_tower/`](../19_x1p_tower/).

These are two belt-driven towers that would store the masks and the filter cartridges. They stay here as the fallback ([ADR-0040](../../docs/adr/0040-x1-forklift-tower-replaces-the-belt-towers.md)).

| Files | What they are |
|---|---|
| `15-00_Mask_stowage_v01...` | the layout |
| `15-01_Stowage_interface_v01...` | the space the towers may use |
| `15-10_Belt_elevator_v04...` | the model, the check report and the parts list |
| `15-11` and higher | shop files, one STEP per part, some with hole notes, a drawing or a template |

In the part names, `Lib` is the mask tower (the library) and `Cart` is the cartridge tower. The documents are in [`docs/storage/`](../../docs/storage/README.md).

Made by `tools/build_mask_stowage.py`, `build_stowage_interface.py` and `build_belt_elevator.py`. Do not edit the files by hand.
