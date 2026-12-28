# Gripper-A, the first head (CAD group 14)

**State:** complete, taken off the machine. **Open first:** `14-00_Gripper_A_assembly.SLDASM` (SolidWorks). There is no STEP file of the whole head yet.

| You want | Open |
|---|---|
| the whole head | `14-00_Gripper_A_assembly.SLDASM` |
| the finger | `14-10_Finger_assembly.SLDASM`, with its parts `14-11` to `14-13` |
| the top plate | the assembly uses `14-02_Top` v16. v18 is the newest file. Older ones are in [`90_superseded/14_gripper_a/`](../90_superseded/14_gripper_a/) |
| bought parts, for reference | `14-90` to `14-92` (stress ball, servo, servo screw adapter) |

**`14-20_Pad_overmold_base_v04.SLDPRT` and `14-21_Pad_overmold_v08.SLDPRT` belong to Gripper-B**, the [head on the machine today](../20_gripper_b/): the base of its press pad and the mold for that pad. They are here because Gripper-A's assembly uses them too and finds them by name. To print them, use the STEP files in [`20_gripper_b/pad/`](../20_gripper_b/pad/). `docs/layout/CAD_NAMING.md` still has the two the wrong way round: `14-20` is the base, `14-21` is the mold.

## Origin

Gripper-A's rack-and-pinion gripper (base, top, mount, knuckle, gear rack, fingers, the reference parts and the assemblies) was modified from OpenBuilds designs.

This design incorporates OpenBuilds, LLC design work(s) shared Open Source under the CC BY-SA 4.0 License.

- OpenBuilds: [OpenBuilds.com](https://openbuilds.com)
- License: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

## License

The rack-and-pinion gripper files are licensed under CC-BY-SA-4.0, not under the CERN-OHL-S-2.0 that covers the rest of `CAD/`.

- CC BY-SA 4.0 lets an adaptation be licensed only under CC BY-SA 4.0 or later, the Free Art License 1.3, or GPLv3.
- CERN-OHL-S-2.0 is not one of those licenses.
- The copyright holders are OpenBuilds, LLC and the Robot-Making Robot contributors.

The press pad's base and mold (`14-20_*`, `14-21_*`) are new work, not from OpenBuilds. They are licensed under CERN-OHL-S-2.0 like the rest of the hardware.

The license texts are in `LICENSES/`. `REUSE.toml` records this mapping.
