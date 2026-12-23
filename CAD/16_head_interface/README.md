# Head interface and head camera (CAD group 16)

**State:** reference. **Open first:** `16-00_Head_interface_v01_assembly.step`.

These files show how much space the head needs. They are not the heads. Those are in [`14_gripper_a/`](../14_gripper_a/) and [`20_gripper_b/`](../20_gripper_b/).

| Files | What they are |
|---|---|
| `16-00` | both heads as simple bodies, with the things they must not touch |
| `16-01`, `16-02` | the space that Gripper-A and Gripper-B sweep |
| `16-03` | the space of the head camera |
| `16-10` to `16-13` | the camera holder with its light: designed, not built |

The text is [`docs/head/INTERFACE.md`](../../docs/head/INTERFACE.md). Made by `tools/build_head_interface.py` and `tools/build_camera_holder.py`. Do not edit the files by hand.
