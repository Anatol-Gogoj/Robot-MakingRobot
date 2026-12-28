# Gripper-B, the head on the machine (CAD group 20)

**State:** on the machine, on its own collar. **Open first:** `20-00_Gripper_B_head_v01_assembly.step`.

![Gripper-B head](20-00_Gripper_B_head_v01_view.png)

In the picture: red is the press pad, light blue the ring that holds the mask, yellow the feet that push the mask off, purple the legs, blue the body, green the parts that move the feet.

Gripper-B picks up a stamping mask with its filter cartridge, presses it on the substrate and puts it back. It is the head on the machine today. The earlier head, Gripper-A, is in [`14_gripper_a/`](../14_gripper_a/).

The head is **Wonjin Kim's** RMR 210 design, version 33. This project changed three things: a ring with three lobes that hold the mask, arc-shaped feet that push the mask off, and a cast press pad. Credits are in the [RMR 210 README](R210_redesign/README.md).

| You want | Open |
|---|---|
| the whole head | `20-00_Gripper_B_head_v01_assembly.step` |
| the same head in FreeCAD, with colors, the mask and the cartridge | [`HeadProposal_LobeHold.FCStd`](R210_redesign/09_head_proposal/HeadProposal_LobeHold.FCStd) |
| the other print files of the head | `1-01`, `1-02` and `1-03` in [`01_head_test_MG995/`](R210_redesign/01_head_test_MG995/); `2-02`, `2-03`, `2-04`, `2-06`, `2-07`, `2-12`, `2-13`, `2-14` and one thickness of `2-15` in [`02_head_and_cassette/`](R210_redesign/02_head_and_cassette/). The [print list](R210_redesign/README.md#print-list) says what each one is |
| the ring, resin print (the one in the assembly) | [`sla_ring/`](R210_redesign/09_head_proposal/sla_ring/) |
| the feet, resin print | `2-11P_Foot...step` in [`09_head_proposal/`](R210_redesign/09_head_proposal/) |
| the press pad's printed base | `pad/20-10_Gripper_B_pad_base_v04_1pcs_N0.6_PET-CF.STEP` |
| the printed mold for the press pad | `pad/20-11_Gripper_B_pad_mold_v08.STEP`. Print it. How the first one was printed is not recorded, so its name has no process. The pad itself is cast in it, in silicone (Ecoflex 00-10) |
| the planned foam press pad, not made or tested yet | [`foam_pad/`](R210_redesign/09_head_proposal/foam_pad/): a pad cut from silicone foam, to replace the cast one, with its own printed base, gluing jig and guide |
| the planned feet, not made or tested yet | [`foot_r56.2/`](R210_redesign/09_head_proposal/foot_r56.2/): the same feet with the lower step moved out, so they never land on a cartridge plate |
| the space the head needs | [`docs/head/INTERFACE.md`](../../docs/head/INTERFACE.md) |
| the mask | [`07_mask/`](../07_mask/) |
| the filter cartridge | [`06_filter_cartridge/`](../06_filter_cartridge/) |

**Do not print these for Gripper-B:** `2-05` and `2-11` (the ring and the feet above replace them), and `2-01`, `2-09` and `2-10` (an older cassette).

Gripper-A's assembly uses the pad's base and mold too. Their SolidWorks files are still in [`14_gripper_a/`](../14_gripper_a/), as `14-20_Pad_overmold_base_v04.SLDPRT` and `14-21_Pad_overmold_v08.SLDPRT`. Older versions are in [`90_superseded/20_gripper_b/`](../90_superseded/20_gripper_b/).

[`tools/export_gripper_b.py`](../../tools/export_gripper_b.py) makes the assembly and the picture from `HeadProposal_LobeHold.FCStd` and the resin ring. Do not edit them by hand.

## License

The assembly and its picture: CERN-OHL-S-2.0, Copyright 2026 Wonjin Kim, and 2026 Anatol Gogoj and contributors. `REUSE.toml` at the root of the repository records this.
