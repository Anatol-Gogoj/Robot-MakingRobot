# Gripper-B, the next head (CAD group 20)

**State:** designed, not on the machine. **Open first:** `20-00_Gripper_B_head_v01_assembly.step`.

![Gripper-B head](20-00_Gripper_B_head_v01_view.png)

In the picture: red is the press pad, light blue the ring that holds the mask, yellow the feet that push the mask off, purple the legs, blue the body, green the parts that move the feet.

Gripper-B picks up a stamping mask with its filter cartridge, presses it on the substrate and puts it back. The head that is on the machine today is Gripper-A, in [`14_gripper_a/`](../14_gripper_a/).

The head is **Wonjin Kim's** RMR 210 design, version 33. This project changed three things: a ring with three lobes that hold the mask, arc-shaped feet that push the mask off, and a cast press pad. Credits are in the [RMR 210 README](../R210_redesign/README.md).

| You want | Open |
|---|---|
| the whole head | `20-00_Gripper_B_head_v01_assembly.step` |
| the same head in FreeCAD, with colors, the mask and the cartridge | [`HeadProposal_LobeHold.FCStd`](../R210_redesign/09_head_proposal/HeadProposal_LobeHold.FCStd) |
| the other print files of the head | `1-01`, `1-02` and `1-03` in [`01_head_test_MG995/`](../R210_redesign/01_head_test_MG995/); `2-02`, `2-03`, `2-04`, `2-06`, `2-07`, `2-12`, `2-13`, `2-14` and one thickness of `2-15` in [`02_head_and_cassette/`](../R210_redesign/02_head_and_cassette/). The [print list](../R210_redesign/README.md#print-list) says what each one is |
| the ring, resin print (the one in the assembly) | [`sla_ring/`](../R210_redesign/09_head_proposal/sla_ring/) |
| the feet, resin print | `2-11P_Foot...step` in [`09_head_proposal/`](../R210_redesign/09_head_proposal/) |
| the press pad's printed base | `14-20_Pad_overmold_base_v04...STEP` in [`14_gripper_a/`](../14_gripper_a/) |
| the printed mold for the press pad | `14-21_Pad_overmold_v08...STEP` in [`14_gripper_a/`](../14_gripper_a/). The name sounds like the pad, but it is the mold |
| the space the head needs | [`docs/head/INTERFACE.md`](../../docs/head/INTERFACE.md) |
| the mask and the cartridge | [`Filter Cartridge/`](../Filter%20Cartridge/) |

**Do not print these for Gripper-B:** `2-05` and `2-11` (the ring and the feet above replace them), and `2-01`, `2-09` and `2-10` (an older cassette).

[`tools/export_gripper_b.py`](../../tools/export_gripper_b.py) makes the assembly and the picture from `HeadProposal_LobeHold.FCStd` and the resin ring. Do not edit them by hand.

## License

The assembly and its picture: CERN-OHL-S-2.0, Copyright 2026 Wonjin Kim, and 2026 Anatol Gogoj and contributors. `REUSE.toml` at the root of the repository records this.
