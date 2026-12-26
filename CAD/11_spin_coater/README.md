# Spin coater: catch basin and lid diffuser (CAD group 11)

**State:** designed, not printed. **Open first:** `11-10_Lid_diffuser_v02_assembly.step`, or its picture `11-10_Lid_diffuser_v02_section.png`.

The catch basin stands around the chuck and catches the resin that spins off. The lid diffuser sits in the middle of the UV lid and lets argon flow down onto the wet film.

| You want | File |
|---|---|
| to print the catch basin | `11-01_Catch_basin_242mm_v02_1pcs_N0.6_PET-CF.STEP` (85 mm tall) |
| to see the basin cut open | `11-01_Catch_basin_242mm_v02_sections.png` |
| to print the lid diffuser | `11-11_Lid_diffuser_cup_v02_1pcs_N0.4_ASA.step` and `11-12_Lid_diffuser_face_v02_1pcs_N0.4_ASA.step`. After printing, tap the cup M10 x 1 and drill the holes in the face through with a 1.0 mm bit |
| to change the diffuser | `tools/build_lid_diffuser.py`. `11-10_Lid_diffuser_v02.FCStd` is what it writes |
| the diffuser's parts to buy | `11-10_Lid_diffuser_v02_bom.csv` |

- **Do not print from `11-01_Catch_basin_242mm_v01.SLDPRT`.** It is still the old shape: 100 mm tall, with an argon channel in the floor. Its rim could touch the closed lid (#579).
- A wider, egg-shaped basin will replace `11-01` v02, so that Gripper-B can press beside the chuck's center (#584). It is not drawn yet. Print v02 only if a basin is needed before that.
- The `_checks.txt` files list what the scripts checked. Nothing here has been tested on the machine.

Made by `tools/build_basin_no_argon.py` (`11-01` v02) and `tools/build_lid_diffuser.py` (`11-10` to `11-12`). Do not edit the files by hand, except the `.SLDPRT`, which no script writes. How the spin coater is driven is in [`docs/spincoater/CONTRACT.md`](../../docs/spincoater/CONTRACT.md).
