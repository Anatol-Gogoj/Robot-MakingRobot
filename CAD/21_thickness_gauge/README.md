# Thickness gauge desk fixture (CAD group 21)

**State:** drawn, not printed, and no part is bought. **Do not print from these files:** they wait for the real parts' measurements. **Open first:** `21-00_Thickness_gauge_fixture_v01_assembly.step`.

The fixture holds a small laser and a camera at 56 deg over a coated glass slide. The two reflections, from the top and the bottom of the film, give the film's thickness. It is a desk test and has nothing to do with the machine yet.

| Files | What they are |
|---|---|
| `21-00_Thickness_gauge_fixture_v01_assembly.step`, `.FCStd` | the model, with the bought parts as plain shapes |
| `21-00_Thickness_gauge_fixture_v01_checks.txt` | the check report, with each size's source and the screws needed |
| `21-11` to `21-28` | one STEP per printed part, in print orientation, marked `not-for-print` |

Read [`docs/sensors/THICKNESS_GAUGE.md`](../../docs/sensors/THICKNESS_GAUGE.md), section 11, for how it goes together and what to measure first. The laser is Class 3R: switch it off before the hood, an end gate or the camera cap comes off.

The files are made by `tools/build_thickness_gauge_fixture.py`. Do not edit them by hand.
