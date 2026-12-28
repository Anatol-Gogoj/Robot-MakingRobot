# X1P printable forklift storage tower (CAD group 19)

**State:** the plan for storage, as a prototype. The step 1 test pieces were printed and set the fits. Most step 2 parts are printed, but not put together: the deck 19-91 v03 is not printed yet, and the acrylic sheet 19-69 is not cut. Step 3, the first version with motors, is a design on paper. **No step 2 test has been run, no mask has been tested, and nothing has a motor.** **Open first:** `19-61_X1P_step2_v04_overall.png` for step 2, `19-20_X1P_step3_v01_overall.png` for step 3.

X1P will store 32 filter masks in two acrylic racks. A printed fork on an elevator will bring them to the head. These files are the test pieces (step 1), the prototype that is moved by hand, with three slots in each rack (step 2), and the first version with motors, with one rack of 16 slots (step 3).

| Files | What they are |
|---|---|
| `19-61_X1P_step2_v04_assembly.step` | the model of the prototype. Its masks carry a stand-in stencil, and the bought draw latch is nine plain boxes |
| `19-61_X1P_step2_v04_<view>.png` | pictures of the prototype and of its printed parts |
| `19-61_X1P_step2_v04_checks.txt`, `19-61_X1P_step2_v04_files_checks.txt` | the reports for the model, and for the print and laser files |
| `19-61_X1P_step1_v01_checks.txt` | the report for the test pieces |
| `parts/19-62` to `19-77`, `19-79`, `19-91` to `19-99` | step 2: what to print and cut. Each file lies in its print pose |
| `parts/19-80` to `19-90` | step 1: the test pieces |
| `19-20_X1P_step3_v01_assembly.step` | the model of the motor version, at its final place. Sets stand only in slots 1, 2 and 16, to keep the file small |
| `19-20_X1P_step3_v01_<view>.png` | pictures of the motor version, all 16 slots filled |
| `19-20_X1P_step3_v01_checks.txt`, `19-20_X1P_step3_v01_files_checks.txt` | the reports for the model and its motions, and for the print and laser files, with the list of all parts |
| `parts/19-21` to `19-51` | step 3: what to print and cut |

- **`_NOT_FOR_PRINT` and `_NOT_FOR_CUT`:** such a file still waits for a test or for a bought part. Do not make it. The marker goes away when the file is released.
- **Before you print for another machine:** the fits belong to one printer, one laser and one sheet of acrylic. Print and cut the step 1 pieces first.
- **Names:** `_Npcs_` is the count for one prototype, and `_N0.4_` the nozzle. The PET-CF parts were printed with a 0.4 mm hardened steel nozzle. Watch it for clogs.
- **Not here:** 19-78 is the mask, which is not released. The latch is McMaster 1734A36; get its model from the vendor.

Read [`docs/storage/X1P_TOWER.md`](../../docs/storage/X1P_TOWER.md) for the design, the measured fits and what is open, and [`docs/storage/X1P_STEP2_ASSEMBLY.md`](../../docs/storage/X1P_STEP2_ASSEMBLY.md) to build and test the prototype. For step 3, read [`docs/storage/X1P_STEP3_ASSEMBLY.md`](../../docs/storage/X1P_STEP3_ASSEMBLY.md) and [`docs/storage/X1P_STEP3_MOTION.md`](../../docs/storage/X1P_STEP3_MOTION.md). The earlier concept is in [`19_x1_tower/`](../19_x1_tower/).

All files here are made by the scripts in [`tools/x1p/`](../../tools/x1p/). Do not edit them by hand.
