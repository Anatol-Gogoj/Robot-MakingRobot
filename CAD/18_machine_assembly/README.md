# The whole machine (CAD group 18)

**State:** reference, to look at and to check for clashes. Nothing is made from these files. **Open first:** `18-01_Asbuilt_assembly_v01_asscanned_view_iso.png`.

![The machine as scanned](18-01_Asbuilt_assembly_v01_asscanned_view_iso.png)

| Files | What they show |
|---|---|
| `18-01_Asbuilt_assembly_v01_assembly.step`, `..._asscanned_view_*.png` | the machine as it was scanned on 2026-12-05, as simple blocks |
| `18-01_Asbuilt_assembly_v01_planned_assembly.step`, `..._planned_view_*.png` | the same machine after the planned moves, with the planned parts. It shows the belt storage towers, which are parked, and not the X1 tower |
| `18-00_Machine_assembly_v01...` | every design in its planned place, from before the scan, also with the belt towers. Use `18-01` |

The `_checks.txt` files list the clashes. Made by `tools/build_asbuilt_assembly.py` (`18-01`) and `tools/build_machine_assembly.py` (`18-00`). Do not edit the files by hand.
