# Storage towers: in-house cost study, 2026-12-07

**Parked (owner, 2026-12-11): the belt towers are the fallback to the X1 forklift tower (#534). Do not order or print any belt tower part.**

For each bought or outsourced part of the storage towers (design v4, revision `v20261128-E`), this compares buying or outsourcing it as designed against three in-house options: printing on the Bambu P1S (256 mm bed; PETG, ASA or PET-CF), cutting it on the lab's laser (18 x 32 in bed), or building it from 2020 aluminum extrusion. The prices are in [`ORDER_2026-12-07.md`](ORDER_2026-12-07.md). Issue #407.

No tower geometry changes here. A swap that needs a generator change has its own issue: #409 (PET-CF carriages) and #410 (stock thicknesses for the flat #326 parts).

## Method

The structural checks are those of `tools/build_belt_elevator.py`, as written to `CAD/15_storage_towers/15-10_Belt_elevator_v04_checks.txt` on main 34723b8:

- S1: the sustained load (stack, belt preload). Each pad's whole chain must move at most 0.05 mm. Sustained stress limits: 6061 138 MPa, PETG 15 MPa.
- S2: a stall, 110 N at a pad. Short-term stress limits: 6061 138 or 184 MPa (the two towers use different factors), PETG 30 MPa.
- S3: a hand load, 20 N, at most 0.5 mm.
- Creep: the supports of the drive pulley and the worm's end walls under the sustained belt pull.

A material swap keeps the part's shape, so its own stress is unchanged and its own deflection scales with 1 / E:

- 6061-T6: E 69,000 MPa (generator).
- PETG: E 2,000 MPa short-term and 1,000 MPa sustained (generator, ASSUMED there). Bambu's PETG HF data sheet gives 1,810 MPa in X-Y and 1,540 MPa in Z (ISO 527; third-party copy of the sheet, read 2026-12-07).
- PET-CF: E 4,730 MPa in X-Y and 2,160 MPa in Z (Bambu PET-CF data sheet V1 and V2, ISO 527, read 2026-12-07). Sustained taken as half of that, 2,365 MPa, by the generator's PETG ratio (ASSUMED). The PETG stress limits are used for PET-CF too, because the sheets read give no tensile strength I could use (conservative, ASSUMED).

Only the part's own share of a chain is scaled. Where the report lists a chain, the new total is the old total less the part's old share plus its new share. Rows where most of the deflection is the spine's (the S3 rows "y (spine)", "x (spine)") are not scaled.

Laser: the lab's laser is taken as a CO2 laser, the usual kind with an 18 x 32 in bed. A CO2 laser does not cut aluminum or steel, so in-house cutting means acrylic only. Cast acrylic's E is about 3 GPa (ASSUMED, no sheet read), the same class as PETG, and it is brittle and creeps. It is no better than PETG for any loaded part below, and 1/8 in sheet is thinner than every part's 4.76 to 9.53 mm, so it is not studied part by part. The 5052 on hand is 1/16 in (`docs/wiring/bom_frame.csv`), too thin for any part here. A CO2 laser can cut acrylic jigs and drilling templates for these parts.

## Results by part

| Part | As designed | Option | What the checks say | Risk | Recommendation |
|---|---|---|---|---|---|
| 15-12 Lib spine fin | SendCutSend 6061 .187 | print | 325.7 mm long: over the 256 mm bed | - | **SendCutSend** |
| 15-13 Lib base plate | SendCutSend 6061 .250 | print | Takes the spine's S2 base moment through 4 x M5 (278 N per bolt); bolts clamped on PETG lose preload by creep; the spine's base rotation is multiplied up to the pads | Pad drift | **SendCutSend** |
| 15-19 Lib carriage plate B | SendCutSend 6061 .250 | PETG / PET-CF | Own S1 share 0.0031 mm becomes 0.214 / 0.090; pad B chain 0.238 / 0.114 against 0.05: **FAIL** | - | **SendCutSend** |
| 15-14 Lib head plate | TBD, 6061 .187 | PETG / PET-CF | S1 0.0153 mm becomes 1.06 / 0.45 against 0.05: **FAIL**. S2 47.7 MPa against 30: **FAIL** (cracks in a stall) | Belt slack, a broken idler support | **SendCutSend** now; PETG only as a fit-check copy, never under belt tension |
| 15-15 Lib idler cheek (2) | TBD, 6061 .250 | PETG | S1 7.35 MPa against 15 and S2 24.7 against 30: pass, with a margin of 1.2 at S2. The cheek carries a 625 under 59.7 N sustained; the generator models no creep of that seat | Creep of the seat slackens loop AB below its 30 N preload | **SendCutSend** (aluminum is cheap at this size) |
| 15-22 Lib tab B | TBD, 6061 .250 | PETG | Own S1 share 0.0069 mm: pad B chain 0.034 against 0.05, pass. S2 5.2 MPa, S1 0.45 MPa: pass. S3 tip 0.12 against 0.5: pass | The 2 x M3 belt clamp screws need heat-set inserts (66 N per bolt at S2) | **Print in PETG** with M3 inserts |
| 15-24 Lib pad arm B | TBD, 6061 .250 | PETG / PET-CF | Own S1 share 0.0016 becomes 0.110 / 0.047; pad B chain 0.136 / 0.072: **FAIL**. Arm twist under S3 0.198 becomes 6.8 / 2.9 against 0.5: **FAIL** | Pad B sits off level | **SendCutSend** |
| 15-26 Lib pad disc B | TBD, 6061 .250 | PETG / PET-CF | Own S1 share 0.0024 becomes 0.166 / 0.070; chain 0.190 / 0.095: **FAIL**. S2 17.4 MPa: pass | Pad B sags under the stack | **SendCutSend** |
| 15-28 Lib pad ring B | TBD, 6061 .125 | PETG | Not checked by the generator | Unknown | **SendCutSend**, in the same batch |
| 15-46 Cart pad (2) | TBD, 6061 .187 | PETG / PET-CF | S1 own share 0.0000: pass. S2 60.0 MPa at the side edge against 30: **FAIL** | Cracks in a stall, with cartridges on it | **SendCutSend** |
| 15-18, 15-21, 15-23, 15-25, 15-27, 15-20, 15-17 (steel A side) | steel | any | Steel is functional: the magnetic pad and the bias mass (owner, 2026-12-05) | - | **Steel**: 15-18, 15-21, 15-23, 15-25 on SendCutSend now; 15-17, 15-20, 15-27 on SendCutSend at the stock thicknesses #410 set (4.75, 9.53, 3.43) |
| 15-31, 15-36 bearing carriers (6061, 7.0) | TBD | PETG / PET-CF | Creep: the drive supports lift 0.00517 mm in 6061, 0.357 in PETG (generator) and 0.151 in PET-CF, against the 0.05 chain: **FAIL** | Both pads drift up under the belt | **6061, machined** (#410, storage lead: the carriers set the worm mesh, so their 608 seat is not laser cut) |
| 15-16 Lib shaft block | TBD, 6061, stepped | print | Carries the belt's sustained pull (generator: "PETG would creep") | As above | **Machine shop** |
| 15-44, 15-45 Cart carriages C and D | machined 6061 | PETG | Web C share S1 0.0007 becomes 0.048; pad C chain 0.064 against 0.05: **FAIL** | - | - |
| | | **PET-CF** | Web share becomes 0.020; pad C chain 0.036: pass. Web neck S2 16.7 MPa against 30: pass. 53 cm3 and 43 cm3, both inside the bed | Not checked: the 4 x M2 MGN7H screws per block (647 N per block on two screws at S2) in M2 heat-set inserts; the toothed belt slot and wedge in a printed part; the block faces' flatness. Print with the web in X-Y (Z is 2,160 MPa) | **Print in PET-CF once #409 passes**; get the machine shop quote only as the fallback |
| Library spine (6061 rect tube) | McMaster $28.14 | 2020 extrusion | The spine's torsion sets S3 "far rim, horizontal x": 0.423 mm (A) and 0.459 mm (B) against 0.5, with the tube's J about 38,400 mm4 (Bredt, from 38.1 x 19.05 x 3.175). An open slotted 2020 profile's J is of order 1,000 mm4 (my estimate from its wall thicknesses; no maker publishes it), about 40 times less: **FAIL** by a wide margin. A 2020 face also gives the 12 mm rail no flat datum across its slot | Pad twist under a hand load | **Tube** (it is $28) |
| Cartridge spine 15-37 (steel tube) | McMaster $6.90 | 2020 extrusion | Aluminum has a third of steel's E, plus the open section: the S3 rows of 0.45 mm against 0.5 ("pad C far edge, across the web") fail | - | **Tube** |
| Worm housings 15-29, 15-30, 15-34, 15-35; flanges 15-32, 15-33 | printed PETG | PET-CF or ASA | Already printed. The worm thrust into the end wall moves the belt 0.0009 mm (lib) and 0.0006 mm (cart) in PETG: no need for a stiffer material | - | **PETG as designed** (about 360 cm3 in all) |
| Rails MGN12 and MGN7 | HIWIN, $345.48 for both sets | Amazon generic, $89.02 plus 4 extra blocks (unpriced) | The S1 chain counts the blocks at HIWIN's radial stiffness, 105 N/um at preload Z0 (BlocksA S1 0.0018 mm). A generic block with clearance adds its play to every pad chain, whose margin is 0.018 mm (A) and 0.023 mm (B) | Pad position play | **Generic** (the owner's 25 % rule). At assembly, measure each carriage's play under a 20 N reversal; above 0.015 mm, buy the HIWIN set for that tower |

## Rails

- **Generic from Amazon.** The lab cannot buy from AliExpress (owner, 2026-12-07). Amazon's generic sets have one block per rail: iMetrx MGN12H 350 mm, 2 rails and 2 blocks, $41.99; Coavoo MGN7H 300 mm, 2 rails and 2 blocks, $47.03. The design has two blocks per rail. Genuine HIWIN, $345.48, would be within 25 % only if the four extra blocks cost more than $187.36 together, so the rule picks generic.
- **One block per rail does not pass.** The checks were scaled with the generator's own block models: a pair's pitch stiffness k s^2 / 2, one block's own tilt k L1^2 / 12 (the cartridge guide model in `tools/build_belt_elevator.py`, L1 from HIWIN G99TE24-2410 p. 88), and roll k (rail width / 2)^2 per block, so one block halves the roll stiffness. All three models are the generator's, ASSUMED there.
  - Library, pad A, S1 chain: with one MGN12H (k 105 N/um, L1 32.4 mm, tilt stiffness 9.2e6 N.mm/rad against the pair's 1.13e8), the blocks' share grows from 0.0018 to 0.022 mm. The chain becomes 0.0525 mm against 0.05: **FAIL**.
  - Library, pad B, S1 chain: 0.0011 grows to 0.0135, so the chain is 0.039: pass.
  - Library, pad B, S3 far rim in x: the block roll doubles from 0.060 to 0.120, so the row is 0.519 mm against 0.5: **FAIL**. Pad A: 0.479, pass.
  - Library, S2: the 17.4 N.m stall couple on one MGN12H against MP 36.26 N.m gives a static factor of 2.08: pass.
  - Cartridge, S2: the carriage's MP 9.40 and MY 11.18 N.m on one MGN7H, against its rated MP and MY of 4.80 N.m (HIWIN p. 88), give static factors of 0.51 and 0.43: **FAIL**. The block would be overloaded by about two times in a stall.
  - So each rail needs its two blocks, and the order has two extra MGN12H and two extra MGN7H blocks. A one-block carriage would also be a geometry change to the generator.
- **Machining the blocks in house: no.** A recirculating-ball block needs hardened, ground raceways and matched balls. No in-house shop can make them, and a printed or plain sliding block would lose the stiffness the S1 chain counts on.
- **Fit risk.** A generic block bought separately has no guaranteed fit or preload on a generic rail. At assembly, measure each carriage's play under a 20 N reversal. If it is above 0.015 mm, the library pad A chain (margin 0.018 mm) no longer closes; buy the HIWIN set for that tower.

## Tapped holes in place of rivet nuts

Owner, 2026-12-07: tap the spine walls and drop the rivet nuts and their tool ($63.82). The generator follow-up is #416.

- **Head plate to the library spine:** 4 x M4 into the spine's 6061 wall, 3.175 mm thick, drilled 3.3 mm.
  - Load: 70 N per bolt in shear under S2 (Joints: "library head plate to spine top", 8.0 MPa in the bolt).
  - Bearing on the hole wall: 70 / (4 x 3.175) = 5.5 MPa.
  - Engagement: 3.175 / 0.7 = 4.5 threads.
  - Thread shear capacity in tension, by the usual approximation (half the major-diameter cylinder): pi x 4 x 3.175 x 0.5 = 20 mm2. At 6061-T6's shear strength of 207 MPa (ASM, through MatWeb) that is about 4 kN, nearly 60 times the S2 load.
- **PE leads:** M5 tapped into the library spine (6061, 3.175 mm, 3.175 / 0.8 = 4.0 threads) and the cartridge spine (steel, 3.05 mm, 3.8 threads), drilled 4.2 mm, with a star washer under the ring lug (ADR-0009). They carry no structural load. Bonding is through the screw, the thread and the washer's bite into bare metal.
- A thread in a thin wall can be stripped by an over-tightened screw. Tighten the M4s by hand with a short key; HIWIN gives 186 N.cm for M3 into iron (catalog p. 84) as a reference for the scale.

## Belt

Phidgets lists TRM4218_0's working tension as 27 N, under the design's 30 N preload per run (LA BeltT0) and far under the S2 run tension of 151 N. Phidgets' figure may follow a conservative life rule; this study did not read the belt's break strength or tooth rating, and the generator's belt clamp check says the tooth rating was not read either. Before ordering, read the rating of one 6 mm GT2 belt with a stated break strength (glass or steel cord), or accept the Phidgets belt and check it at the first stall. Owner's decision (2026-12-07): the Phidgets belt, inspected after the first stall. The owner then moved the belt to McMaster 3682N1 (GT2, 6 mm, fiberglass-reinforced neoprene, same day); its working tension was not read, and the inspect-after-the-first-stall rule stays.

## Summary

- Swaps recommended now: carriages 15-44 and 15-45 in PET-CF (after #409), tab 15-22 in PETG, Amazon generic rails with two blocks per rail, the rated McMaster 625-2Z (6153K15, 845 N static) in place of SKF.
- Not recommended: PETG or PET-CF for 15-13, 15-14, 15-16, 15-19, 15-24, 15-26, 15-31, 15-36, 15-46; 2020 extrusion for either spine; in-house laser cutting for any load-bearing part.
- The owner's decision to print the aluminum flat parts in PETG first (15-14, 15-15, 15-22, 15-24, 15-26, 15-28, 15-46) still works for fit checks and for setting the column heights. As running parts, four of them fail S1 or S2 in PETG (15-14, 15-24, 15-26, 15-46), 15-15 risks creep at its bearing seat, 15-28 is not checked, and only 15-22 passes. So the order list cuts all but 15-22 in aluminum in the same SendCutSend batch: a second order would be hard to place before the RMR runs.
