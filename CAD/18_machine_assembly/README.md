# The whole machine (CAD group 18)

**State:** reference, to look at and to check for clashes. Nothing is cut or printed from these files. **Open first:** `18-01_Asbuilt_assembly_v01_planned_view_iso.png` for the plan, `18-01_Asbuilt_assembly_v01_asscanned_view_iso.png` for the machine as it was.

![The planned machine](18-01_Asbuilt_assembly_v01_planned_view_iso.png)

| Files | What they show |
|---|---|
| `18-01_Asbuilt_assembly_v01_assembly.step`, `..._asscanned_view_*.png` | the machine as it was scanned on 2026-12-05, as simple blocks |
| `18-01_Asbuilt_assembly_v01_planned_assembly.step`, `..._planned_view_*.png` | the machine as planned: the new head Gripper-B with a mask and its camera, the syringe and the spin coater at their new place, the 85 mm basin, the X1 storage tower (the earlier concept; its replacement [X1P](../19_x1p_tower/README.md) is not in this model yet), the control box and the enclosure |
| `18-01_Asbuilt_assembly_v01_checks.txt` | the clashes, and what each one rests on |
| `..._planned_clashes.json`, `..._planned_motions.json` | the planned machine's clashes as data, and every moving part with its axis, travel and home |
| `18-02_Cable_routes_v01_ref.step`, `..._checks.txt`, `..._table.csv` | the cable and hose routes of the planned machine: the shapes, the smallest gaps, and the list of cables. Read [`ROUTES.md`](../../docs/wiring/ROUTES.md) first |
| `18-00_Machine_assembly_v01...` | every design in its planned place, from before the scan, with the belt towers, which are parked. Use `18-01` |

## What will change

- **Control box:** the planned machine shows the box of `13-00_Control_box_blocks_v01.step`. A block of the old power supply's size stands for the bare 24 V board and its cover. The new air path and the fans of [#571](https://github.com/Anatol-Gogoj/Robot-MakingRobot/issues/571) and the mains inlet are not drawn. The box model itself follows in [#548](https://github.com/Anatol-Gogoj/Robot-MakingRobot/issues/548).
- **Rebuild:** `18-01` is made again after PR [#578](https://github.com/Anatol-Gogoj/Robot-MakingRobot/pull/578) is merged and after the readings of [#583](https://github.com/Anatol-Gogoj/Robot-MakingRobot/issues/583) are in. Until then the places of the head, the syringe, the spin coater and the lid are planned or taken from the scan and photos. The report marks such values PROVISIONAL, PHOTO or ASSUMED, and a clash that rests on one reads OWED.
- **Not drawn, because not designed:** the head's adapter, the lid's servo (its hinge is a plain block), the basin's opening at the right rear. Cables and hoses are in `18-02`, not in `18-01`.

Made by `tools/build_asbuilt_assembly.py` (`18-01`), `tools/check_machine_routes.py` (`18-02`) and `tools/build_machine_assembly.py` (`18-00`). Do not edit the files by hand.

The planned machine holds a copy of the head Gripper-B. Credits and licenses are in [its README](../20_gripper_b/README.md) and in `REUSE.toml` at the root of the repository.
