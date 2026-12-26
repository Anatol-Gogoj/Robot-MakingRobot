# X1 forklift storage tower (CAD group 19)

**State:** an earlier concept. The plan for storage is X1P, in [`19_x1p_tower/`](../19_x1p_tower/) ([ADR-0046](../../docs/adr/0046-x1p-printable-forklift-tower-replaces-x1.md)). **Do not print or cut from these files.** **Open first:** `19-00_X1_tower_v01_cycle.gif`, then `19-00_X1_tower_v01_assembly.step`.

The tower stores the masks in two racks. A small fork, like a forklift, brings one mask at a time to the head.

| Files | What they are |
|---|---|
| `19-00_X1_tower_v01...gif`, `...png` | how it works, in pictures |
| `19-00_X1_tower_v01_assembly.step`, `.FCStd` | the model |
| `19-00..._ref.step` | a mask and the fork's carrier, as reference shapes |
| `19-00..._checks.txt`, `_motion_checks.txt`, `_stiffness.txt` | check reports |
| `19-60_Cartridge_lifts_v01_ref.FCStd` | the cartridge lifts, as reference shapes |

Read [`docs/storage/X1_TOWER.md`](../../docs/storage/X1_TOWER.md) for the design and what is still open. The older belt towers are in [`15_storage_towers/`](../15_storage_towers/). They are parked.

The `19-00` files are made by `tools/build_x1_tower.py`, `x1_tower_animation.py`, `check_x1_tower_motion.py` and `x1_tower_stiffness.py`. Do not edit them by hand. No script makes `19-60` yet: the others read it.
