# Dispense: syringe adapter and tip cap (CAD group 10)

**State:** the syringe adapter is in use. The tip cap is not built. **Open first:** `10-00_Syringe_adapter_150mL_v06.FCStd`, or its picture `10-00_Syringe_adapter_150mL_v06_sketch.png`.

| You want | File |
|---|---|
| to print the adapter's barrel clamp | `10-01_Barrel_clamp_v04_1pcs_N0.4_PLA.step` |
| to print the plunger clamp | `10-03_Plunger_wedge_frame_v02_1pcs_N0.4_PETG.step` and `10-04_Plunger_wedge_slider_v02_1pcs_N0.4_PETG.step` |
| to see the tip cap | `10-10_Tip_cap_v03_assembly.step` (closed), `10-10_Tip_cap_v03_assembly_open.step` (open) |

- The tip cap closes the syringe between doses. Its prints are `10-11` to `10-17`. **Do not print them yet** (#243).
- Lower version numbers are old. `10-02_Plunger_clamp` is old too: `10-03` and `10-04` replaced it.

Made by `tools/build_plunger_wedge.py` (`10-00` v06, `10-03`, `10-04`) and `tools/build_tip_cap.py` (`10-10` to `10-17`). The dispense settings are in [`docs/head/DISPENSE_150ML.md`](../../docs/head/DISPENSE_150ML.md).
