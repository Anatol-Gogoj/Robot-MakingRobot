# Gripper-A, the first head (CAD group 14)

**State:** on the machine. **Open first:** `14-00_Gripper_A_assembly.SLDASM` (SolidWorks). There is no STEP file of the whole head yet.

| You want | Open |
|---|---|
| the whole head | `14-00_Gripper_A_assembly.SLDASM` |
| the finger | `14-10_Finger_assembly.SLDASM`, with its parts `14-11` to `14-13` |
| the top plate | the assembly uses `14-02_Top` v16. v18 is the newest file. v14, v15 and v17 are old |
| bought parts, for reference | `14-90` to `14-92` (stress ball, servo, servo screw adapter) |

**`14-20` and `14-21` belong to Gripper-B**, the [next head](../20_gripper_b/). They are here because Gripper-A's assembly uses them too.

- `14-20_Pad_overmold_base` v04 is the printed base that carries the press pad.
- `14-21_Pad_overmold` v08 is the printed mold for the pad, not the pad, although its name says `cast_Ecoflex`. `docs/layout/CAD_NAMING.md` still has the two the wrong way round.
- The lower version numbers of both are old.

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

The rubber pad and its overmold (`14-20_*`, `14-21_*`) are new work, not from OpenBuilds. They are licensed under CERN-OHL-S-2.0 like the rest of the hardware.

The license texts are in `LICENSES/`. `REUSE.toml` records this mapping.
