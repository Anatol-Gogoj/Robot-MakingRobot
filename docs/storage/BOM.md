# Storage towers: bill of materials

**Parked (owner, 2026-12-11): the belt towers are the fallback to the X1 forklift tower (#534). Do not order or print any belt tower part.**

The bill of materials of the two belt towers of the storage strip: the library tower (mask columns A and B, the new U axis) and the cartridge tower (columns C and D, the reused I axis). It covers design v4 (revision `v20261128-E`, layout D1, ADR-0030) on the storage interface's revision C.

The BoM is the generated file [`CAD/15_storage_towers/15-10_Belt_elevator_v04_bom.csv`](../../CAD/15_storage_towers/15-10_Belt_elevator_v04_bom.csv). Never edit it by hand.

## How the CSV is made

`tools/build_belt_elevator.py` writes the CSV in the same run that writes the check report, from the same model:

```
"C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_belt_elevator.py
```

- **Made parts** (printed, laser cut, machined, stock, TBD) come from `PartFiles`. The run stops if a file name's count token (`1pcs`, `2pcs`) differs from the number of solids in the model. Material and process come from the file name.
- **Bought parts and belts** come from the model's solids. The run stops if no BoM line claims a solid.
- **Fasteners** come from the Joints section of the checks and from the parts' comments, summed by size. The run stops if Joints checks a joint that has no BoM row, or a joint whose fastener size the row does not list. Fastener lengths are not designed.
- **Electrics and cable hardware** come from `tools/stowage_interface.py` (U driver, beam pins and wiring rule, cable paths, pigtail connectors, tie points). The generator reads these values and does not redefine them.
- **Lengths:** rails, shafts and stock are cut lengths from the model. Each belt is its loop length on the pitch line plus 60 mm for each clamp, rounded up to 10 mm; how many pieces it is cut into depends on the clamps, which are not designed. Each strip-side cable is its path in `CablePaths` times 1.15. Both allowances are ASSUMED.

Columns: `Library`, `Cartridge` and `Cables` (the stow point, riser post and tie bases) split the quantity, and `Qty` is the total. `Status` is one of:

- **CHOSEN:** the source names the part, or the size of a standard part, and v4 fixes it.
- **ASSUMED:** the source gives a size or a stand-in, but no part is chosen.
- **OPEN:** no part is chosen at all.

`Decide in` names the issue or ADR that settles a line. The CSV has no prices.

## Order now

The priced order list, one table per vendor with the prices read on 2026-12-07, is [`ORDER_2026-12-07.md`](ORDER_2026-12-07.md), and the study of making parts in house is [`COST_STUDY_2026-12-07.md`](COST_STUDY_2026-12-07.md) (#407). Where they differ from the lines below, they are newer. [`COST_DOWN_2026-12-07.md`](COST_DOWN_2026-12-07.md) (#426) proposes printed, laser-cut and stock routes, reviewed by the storage lead, that bring the order to about $1,110. #436 applied its edits 2, 6, 7 and 8: the cartridge saddle and its spigot from bar stock and the C and D tubes as prints. It dropped edits 4 and 5 (the owner mills the 22 H7 seats) and edit 1 (#390 removes the posts). How the parts go together is in [`ASSEMBLY.md`](ASSEMBLY.md).

Order the lines with `Status` CHOSEN and a process that is not TBD:

- Drive: two 17HS08-1004S motors (StepperOnline), two McMaster 57545K633 worms, two McMaster 4037N133 wheels and one spare (KHK PG1-50R1; the spare: owner 2026-12-07, after the Z crash finding of #435), the 626, 608 and SKF 625-2Z bearings, the two common shafts and two worm shafts bought to length with their set-screw flats (Misumi SSFR8 and SSFR6, 304, not hardened; the owner chose unhardened 303 on 2026-12-07, and Misumi offers 304 only, #501; the codes come from the model) and one spare common shaft of each length (owner 2026-12-07), three McMaster 3693N11 20T toothed idlers (owner 2026-12-07; their bearings are not listed, and the check needs C0r at least 168 N each, so read the marking on arrival).
- Guides: HIWIN MGN12 rails with four MGN12H blocks (library), MGN7 rails with four MGN7H blocks (cartridge), each rail with its blocks as one set. The CSV gives no rail order codes. HIWIN G99TE24-2410 p. 88 (read 2026-12-07) confirms the model's MGN12 rail: 12 x 8, M3 x 8 bolts at a 25 mm pitch, end distance 10. Genuine HIWIN costs about four times the generic sets, so by the owner's 25 % rule the order is generic (#407).
- Belt: about 1.5 m of GT2 6 mm open belt in all.
- Made parts with a process: the laser-cut flat parts (SendCutSend, every one at a stock thickness: 15-12 to 15-15, 15-18 to 15-28, 15-41 to 15-43, 15-46, 15-47, the plain idler cheek 15-68 and the library belt clamp plates 15-72), the PETG prints (15-29, 15-30, 15-32 to 15-35, the C and D tubes 15-61 and 15-62), the PET-CF belt racks (15-69, 15-70, #439), the machined parts (the library spine foot 15-11 at SendCutSend CNC, with the rail stops as two ledges since #501; the 608 carriers 15-31 and 15-36, whose 22 H7 seats the owner reams; #496 retired the shaft block 15-16 for the laser plate 15-113; the cartridge carriages 15-44 and 15-45), and the stock parts cut by hand (the base posts 15-39 and 15-40, the cartridge spine 15-37, whose slot for the idler head is milled, the bottom idler block's angle 15-59, the saddle 15-38 from 3/4 in 1018 bar and its spigot 15-60 from 1/2 in 1018 bar, and the library pad arms' root blocks 15-64 from 1/2 x 3/4 in 6061 bar).
- Electrics: the U axis TB6600 (ADR-0022) and the 4.7 k beam pull-ups. The TB6600 is also a line in `docs/wiring/bom_frame.csv`, so order it once. The I axis reuses today's driver.
- Beams (#387): six Adafruit 2167 IR break-beam pairs, 3 mm LEDs, $2.95 a pair (four beams and two spares; the holders are printed without a bench gate, owner 2026-12-05, and a spare is opened and checked against them at assembly), and about 15 ft of Belden 8771 (3 x 22 AWG, foil shield and drain, 5.06 mm OD, by the foot). The holders, arms, standoffs and saddles (15-50 to 15-58) are PETG prints. The P-UL terminal blocks (WAGO 2020-1201, ADR-0031) and the beams' 0.2 A PTC are on the control box's list, not this one.

## Decide first

Lines with `Status` ASSUMED or OPEN, or with process TBD:

| Decide in | Lines |
|---|---|
| #282 | ASSUMED: the GT2 30T drive pulleys (8 mm bore), the 5-to-6 mm couplers, the 8 mm collar, the library GT2 20T pulley and its 5 mm shaft, the 6 mm worm shafts, the cartridge idlers' M5 axles and thin nuts, the stock sizes of both spine tubes (15-37 and the library's 6061 tube), the steel angles, the fasteners (sizes from Joints, lengths not designed), the tie mounts, ties, tube clips, PE lugs and PE leads, and the edge trim for the cable holes. OPEN: the fasteners the model does not count, and guards over the pulley nips and the worm mesh. |
| #326 | Process TBD: 15-48 and 15-49, which #390 removes, and the two not-modelled parts above. #410 set the other flat parts to laser at a SendCutSend stock thickness, or to machined (the 608 carriers 15-31 and 15-36); #436 made 15-11 and 15-16 machined and 15-38 stock. |
| #436 | ASSUMED: the cartridge spigot 15-60's fit (at most 0.05 a side to the spine tube's bore, measured on arrival), and the medium-strength threadlocker on the spine base joints' screws. #441 chose the rated 2 x 30 spring pins (McMaster 91611A114); its M3 studs (threaded rod) have no part number yet. |
| #430 | ASSUMED: the bottom idler block's steel angle (15-59, 1 x 1 x 1/8 in stock) and its two guide sleeves, the cartridge belt's M4 x 8 jack screw, the six 5 x 7 x 0.5 idler shims and the two aluminum spacers in the cartridge spine's bore. 15-42 and 15-43 are laser cut around the 3693N11 since #430, and 15-42 is the cartridge loop's tensioner (#439). |
| ADR-0029 | The two GX16-5 motor pigtail connector pairs: the owner confirms GX16-5 before ordering. |
| #387 bench | ASSUMED: two Adafruit 2168 pairs (5 mm LEDs) as a range fallback, needed only if the 3 mm pair is too weak behind its 0.5 mm slits; the slit tape, the saddles' epoxy and the lead splices. |
| No issue yet | ASSUMED: the two shielded motor cables. |
| Control box lead | OPEN, not ordered: D's optional fifth beam. Per PR #377 (open, not merged yet) its 3-pole block (10.5 mm) no longer fits the field rail, which has 4.3 mm left. A required D beam goes back to the control box lead as its own issue. |

## Not in this BoM

- The masks and cartridges: the model uses them as references only. The library cages are built parts since #482 (15-98 to 15-104, PETG prints, with 16 rods of 6 mm 304 bought at 240 (Misumi PSSFG6-240, #501) and two thumb screws, BoM lines "Cage rod" and "Knurled-head thumb screw"); the spiders are gone. The C and D tubes are printed parts since #436 (15-61, 15-62), with their flats, slot and lead-in built in; the checks still use them as references.
- The control box and its pigtails' box side, apart from the U driver, the beam pull-ups and the P-UL terminal blocks (CHOSEN, WAGO 2020-1201, ordered on the control box's list), which the storage beams need. The beams' 0.2 A PTC on the Mega's 5V pin is the control box lead's.
- The firmware for the U axis and the new I steps per mm (666.7 at 1/4 step, #396) and the 20 mm/s feed cap: separate work (#393).

## Safety notes

- The guards over the pulley nips and the worm mesh: #482 adds a cover on the library idler's open +x side (15-105) and a shield on the -x face of the cartridge's C-side top idler (15-106). OPEN: the cartridge's D-side top idler, the top span between the two (the head's D work volume and C1's beam lead leave no room) and the worm mesh. Keep hands off the cartridge tower's top while it runs.
- The worm holds both stacks with the motor unpowered. Inspect the nylon wheel after any stall or crash; one spare wheel is on the order (owner, 2026-12-07).
- The beam sensors must be NPN open collector (`BeamWiring`); the Adafruit 2167 receiver is. The beams run on 5 V, so no 24 V conductor shares a cable with a Mega input.
- Every beam reads triggered when broken, so a dark emitter stops its axis. A cut receiver cable reads clear, as an open switch does: check every beam before the first move after wiring work (`OperatingRules`).
