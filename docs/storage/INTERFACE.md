# Storage towers interface (v20261211-T)

> **Parked** since 2026-12-11 ([ADR-0040](../adr/0040-x1-forklift-tower-replaces-the-belt-towers.md)). The plan for storage
> is X1P, the printable forklift tower ([X1P_TOWER.md](X1P_TOWER.md)). This file describes the belt towers, which stay as
> the fallback.

This file states the interface between the storage towers, the prep towers, the control box and the gantry head
(issue #275). The numbers live in [`tools/stowage_interface.py`](../../tools/stowage_interface.py), which imports
nothing from FreeCAD. [`tools/build_stowage_interface.py`](../../tools/build_stowage_interface.py) builds
`CAD/15_storage_towers/15-01_Stowage_interface_v01_envelope_ref.step` from it and writes
`15-01_Stowage_interface_v01_checks.txt` there. Run it with FreeCAD's console:

```
freecadcmd tools/build_stowage_interface.py
```

Every table below repeats the module. If a number here and the module differ, the module is right and this file
is stale.

How the towers go together (the order the geometry allows, the spine base joints, torques and threadlocker) is in
[`ASSEMBLY.md`](ASSEMBLY.md) (#436).

The layout is S3 with the K1 belt and worm drive ([ADR-0024](../../docs/adr/0024-storage-s3-layout-with-k1-belt-drive.md)).
Library columns A and B are coupled on a new U axis. The cartridge tower's columns C (fresh) and D (spent) are
coupled on the I axis. The prep towers T1 and T2 stand on the control box lid.

## Change rule

The storage lead owns this interface (session "lead mask library and cartridge"). A value changes only by a PR
that edits `tools/stowage_interface.py` and reruns the generator, with 0 failed checks. Part generators read
these values and never redefine them. A part builder who needs a different value asks the storage lead first.

## Revision B (#282)

Approved by the storage lead and, for the slide band, the cable routes, the edge trim and bonding, by the control
box lead (2026-11-28). It fits the interface to the shared belt towers of #282 (one loop per elevator pair,
`tools/build_belt_elevator.py` v20261128-D), which #279's keep-ins, drawn around the merged #272 model, did not
allow.

| Value | #279 (A) | Revision B |
|---|---|---|
| `LibraryTower` | v1's loop boxes in front of A (y 1..52) and behind B (y 343..419), the long shaft box (y 1..419) and three pillow blocks | released; `LibrarySpine` between A and B: x 46..148 at y 160..180 and x 46..137 at y 180..222 (both z 30..337), x 46..137 at y 171..211 below z 30; the library motor box ends at x 194.75 |
| StorageTie | none | in `LibraryTower`: the head plate's arm x 110..138, y 150..164.15, z 332.09..336.85, in the head plate's plane, joined to the plate's wide part by a bridge x 110..126 to y 180.4, one piece with 15-14 v04 (#417); the bar x 138..234.45, y 152.69..154.69, z 300..337 (0.5 mm to C's and D's keep-ins, 1.0 mm to their tubes at x 196); its PE screw x 138..148, y 146..161, z 312..325; its end joints (revision I, #458, `TieJointKeep`): N x 119..138, y 149.5..161, z 300..332.09 under the arm, P x 224..234.45, y 147..161, z 270..318 on the cartridge spine's -x face |
| `CartridgeTower` | v1's loops, brackets, risers, D's arm, the shaft box (x 190..202) and the worm stage at y 325..374 | released; columns C and D cut at x 253.5; `CartridgeSpine` x 234.45..249.5 at y 125..183 and x 249.5..253.5 at y 125..177 (z 96..346.5), the saddle the same from z 70 (from x 235.75), the base x 235.75..253.5 at y 110..177 and x 235.75..249.5 at y 177..197 (z 0..70), the spine's PE lug on its -x face x 228.5..234.45, y 148..160, z 256..268 (revision I; z 284..296 before); `CartridgeDrive` x 194.75..235.75, y 114..211, z 0..97 |
| `SensorCableRoute` | right-edge floor channel (x 238..257.525, y 1..222), beam drops (x 80..96, y 176..300, z 0..97), UL riser (x 240..257.525, y 146..170, z 0..215), UL jog | library beams inside the library spine tube (in through the head plate, out through its solid 6061 foot) to x 76..88, y 205.1..212, z 6.35..30, then the band (unchanged); a floor connector x 250..257.525, y 188..212, z 0..30; the beam plug stow x 240..257.525, y 197..212, z 0..30; C's riser x 250..256.5, y 177..188, z 0..346 into UL; D's beam cable from beside D's rim over the cartridge idler head (x 248..254.5, y 121..177, z 341.5..346) and down C's riser into UL |
| `MotorCableRoute` | ULM riser to x 257.525 from the table to z 215 | x <= 256.5 above z 37.954; the I motor cable on the floor (`IMotorRoute`): along the motor's +y face x 218..253.5, y 232.5..237, z 52..94, a drop x 250..253.5 to the table, and a floor run x 250..257.525, y 237..365.9, z 0..30 to the ULM riser, tied to table tie mounts at most 100 apart (control box lead, #277) |
| `StowPoint` | none | x 156..190, y 395..415, z 0..214: a 12 mm square steel post welded on a foot plate held by 2 x M4, with a hook at its top, for the strip-side connector halves at a lift-out (S3: 0.21 mm at 20 N) |
| Slide band | every strip keep-in at x <= 257.525 (`BoxSlideClear`) | inside z 37.954..325.529 (`SlideBand`): rigid parts at x <= 253.5, routes and clipped cables at x <= 256.5 (`RouteRule`); `BoxSlideClear` holds elsewhere |
| Edge trim | none | `EdgeTrim` 1.5 mm (ASSUMED) at every hole and tube end a cable passes |
| Bonding | none | `PeRule`: the cartridge spine, the StorageTie and the library spine each get a PE home-run lead (ADR-0009) |
| Close-route stretch | beam A's drop 6 mm from the U band; 98 mm within 42 mm | the library spine's exit 35.1 mm from the U band; the U motor cable 60 mm within 42 mm at the worst position in its route boxes (nearest 35.1; 42 mm on its centreline), limit 150, never closer than 6; the I motor cable on the floor 114 mm at the worst position in its route boxes (motor face run 36, drop 52, floor run 27; nearest 10.5, its drop to the library band; 84 mm on its centreline), limit 150, never closer than 6; no motor route crosses a sensor route |
| Shields and crossings | | `ShieldRule`: motor and beam cables shielded, drained at the box end only; `CrossingRule`: a motor cable crosses a sensor route only at about 90 deg (control box lead, #277) |
| Operating rules | | three added: the motor connectors' stow at a lift-out, the beam cables' plugs tied flat in the beam plug stow, and the worm wheel inspection after any elevator stall or crash (owner, 2026-11-28) |
| Cut-order overlaps | | listed in `AllowedInGroupOverlaps` and its comment: in-group overlaps (spines, bases, drive with the columns) and the library worm motor box inside D's column circle below D's tube, which `LibraryTower` takes from `CartridgeTower`; a tower part stays outside every cut volume |

## Revision C (#300)

It fits the interface to belt elevator v4 (layout D1 of the 2026-11-28 v4 capacity study, the owner's choice;
`tools/build_belt_elevator.py` v20261128-E). Each tower's capacity is bound by its carriage window, so v4 fits
30T drive pulleys, a 20T library top idler and shorter carriages, and the library carriages now run down beside the
spine to z 2. Routes that stood in that sweep move. The control box lead's rules hold: 42 mm separation where
possible, under 150 mm near length, never closer than 6 mm, ties every 100 mm or less, rigid parts at x <= 253.5
and flexible routes at x <= 256.5 in the slide band, and floor routes with tops under z 32.954.

| Value | Revision B | Revision C |
|---|---|---|
| `Counts` | 32 masks, 40 cartridges | 44 masks, 42 cartridges. 46 on two MGN7C per carriage fail S2 on HIWIN G99TE24-2410 p. 88 (C0 1.24 kN: static factor about 1.40 against 1.5); 44 without the cartridge base bar leave the spine nothing to stand on |
| `Travel` | library pads 179.726..344.0, U 164.274; C 159.52..345.238, D 149.02..334.738, I 185.718 | library pads 118.123..344.0 (pad A + pad B = 462.123), U 225.877; C 149.996..345.238, D 139.496..334.738 (pad C + pad D = 484.734), I 195.242 |
| Drive | GT2 60T, 2.4 mm per motor turn, 666.667 steps per mm | GT2 30T (`DriveTeeth`), 1.2 mm per motor turn, 1333.333 steps per mm and a 20 mm/s cap on U and I (`MaxTowerFeed`; firmware is a later issue); U and I drivers at 0.5 A (owner decision 2026-11-28: the lowest setting on the common TB6600 DIP table, a 94 N stall at the pad), confirmed on the installed units' printed table by a bench step |
| `LibraryTower` columns | r 80 from z 97 | r 80 from z 74 (`LibColZ0`): the pad arms reach z 75.4 |
| Library cage spiders | posts 23 x 23 on the column axes | three legs per column, 10 mm square at r 55 (A at 120, 240 and 330 deg, B at 30, 120 and 240 deg; `LibSpider`), keep-in boxes 12 x 12 to z 74; the spider is a ring r 45..65.5 at z 97..102, gapped at the pad arm (revision M, #482: no spider ring; the cages' loose legs use two of the places) |
| `LibrarySpine` below z 30 | x 46..137, y 171..211 | x 46..148 at y 160..180 and x 46..137 at y 180..222: the carriages' sweep |
| StorageTie arm | z 320..331 | z 320..337 (the head plate is at z 332.09..336.85) |
| `CartridgeDrive` | y 114..211 | y 106..202: the worm wheel's axis moves from y 153.69 to 144.15 for the 30T on D's run |
| U motor cable | north of the library worm stage: drop x 175..189, y 157.5..170; band x 32..189, y 162..170; duct from y 162 | south of it: drop x 175..189, y 100..114.5 (from the motor's south face); band x 32..189, y 100..112; duct x 2..32 from y 100 |
| I motor cable (`IMotorRoute`) | face run x 218..253.5, y 232.5..237; drop x 250..253.5; floor run x 250..257.525 from y 237 | face run x 218..244, y 222.95..227.45 (the motor's +y face moved with the wheel axis); drop x 240..244; floor run x 236..257.525, y 227.45..365.9, widened over its whole length for the tie bases |
| Library beam cables | out of the spine foot's +y face (x 76..88, y 205.1..212), then the band x 80..257.525, y 212..222 | out of the foot's +x face, east under the 30T drive (x 91..194.5, y 181.5..197, z to 27; on the base plate to x 130), north at x 180..194.5, east under the cartridge worm motor (x 180..250, y 203..215, z 0..28), and the floor connector x 250..257.525, y 188..215 to C's riser |
| Close-route stretch | the U motor cable within 42 mm of the sensor route for 60 mm; the I motor cable for 114 mm, nearest 10.5 | the U motor cable never within 42 mm (nearest 59.0); the I motor cable for 108 mm (motor face run 26, drop 52, floor run 30), nearest 7.9 (its drop to the beam band: TIGHT, the closest approach in the strip; the I motor M119 bench step stays, with a rigid tie rail as the fallback), limit 150, never closer than 6. No motor route passes over or under a sensor route. Approved by the control box lead (recorded on #277) |
| Cable paths and ties | the floor tie mounts not modelled | `CablePaths` (each cable's centreline, anchor to grommet; the library spine is a conduit) and `CableTies` (30 tie points: 19 tie bases 12 x 12 x 6 (CHOSEN #427: printed PETG part 15-83 with an M3 counterbored for a low head under a 5.2 x 1.5 tie tunnel; screwed into a sole, or on the bench on acrylic foam tape); the riser tie post; two holes in the cartridge base post; the idler head's top; clips on C's tube with up to 10 mm standoff). Largest free length: U 90, I 96.8, library beams 97, D's and C's beams 90, against 100. `TieBase` is one named value; a check keeps every base, with its cable, 6 mm off the other kind's route (nearest 7.9) |
| `RiserTiePost` | none | a 12 mm square steel post on an 8 mm foot plate (2 x M4), x 239..251, y 381..405, z 0..200, inside the ULM riser, with tie holes at z 15, 100 and 185; P-ULM sits over it |
| Operating rules | the wheel inspection after any stall (the S2 stall 1.26x the life rating) | the same rule; with the 30T drives the S2 stall is under the rating (1.27 N.m library, 1.20 N.m cartridge, against 1.96) |

History: #277 (2026-12-02, approved by the storage lead): LL leaves `CableEntries`, UR's text and u (120) and ULM's
text change, the motor connector is GX16-5, and `tools/draw_wiring.py` checks UL, ULM and the connector against
this module. No geometry changed; the revision stays C.

## Revision D (#387)

It places the four storage beams and chooses their part. The owner rejected a $414 laser retroreflective sensor
(2026-12-05) and chose Adafruit's IR break-beam pair. The control box lead moved the beams to 5 V for it. No value of
revision C moves; revision D adds the beams, their keep-ins and three operating rules. The storage lead approved
it on 2026-12-05 (geometry, keep-ins and B2), with the reader, seek-bound and real-solid changes below.

| Value | Revision C | Revision D |
|---|---|---|
| `BeamPart` | none | Adafruit 2167, IR break-beam pair with 3 mm LEDs, $2.95 a pair: 3.3 to 5.5 V, 20 mA emitter at 5 V, open-collector receiver (100 mA sink, no pull-up), under 2 ms, about 250 mm bare. Fallback: Adafruit 2168 (5 mm LEDs, about 500 mm) |
| `BeamWiring` | 24 V from FB1 F1-1 | 5 V from the Mega's 5V pin through a 0.2 A PTC, live through the motor-bus E-stop (control box lead, 2026-12-05). Three poles per beam at P-UL. Sense: beam broken = triggered, for every beam |
| `BeamHolder` | none | a printed holder (black PETG) that takes the element out of its Adafruit housing, with a 0.5 mm horizontal slit of black tape in front: L 10 along the beam, W 7, 1.7 over and 3.7 under the beam (ASSUMED; the owner chose on 2026-12-05 to print without a bench gate, and one pair is opened and checked at assembly) |
| `BeamZ` | none | library 339.9, C 346.1 (below) |
| `BeamPlaces` | "not designed" | each beam a chord across its own column, both ends on the column's near side, found by a free-space search against the head's swept volumes, the stack zones, every other keep-in and every part at all states (table below) |
| `BeamMounts` | none | library ends: a printed arm under the holder, a web up the library head plate's edge and a tab screwed onto its top with two M3 at least 10 apart (revision K, #480: one screw let a knock turn the arm); C's emitters: printed standoffs on the head plate's wide part; C's receivers: printed saddles bonded on C's tube below its rim (z 337.5 to 342.4) with an arm out under the holder |
| `BeamLeads` | none | each element's own 230 mm lead runs on its mount to a splice: the library ends and C's emitters at the library head plate's hole (BeamLib's start), C's receivers at the top of C's riser (BeamCD's third point); C2's receiver lead runs round C's tube outside its keep-in, B1's over the cartridge idler head |
| `LibraryBeams`, `CartridgeBeams` | none | keep-ins round every holder, mount and lead channel (0.5 in plan and down, 0.1 up), owned by the tower each end stands on: C's emitters stand on the library head plate, so they are `LibraryBeams` |
| `OperatingRules` | 11 | 14: a first-power beam check (each pin clear, then triggered by a card; then LibraryA's cable unplugged: CB1 and CB2 read triggered, LibraryA clear); every home or stack reference starts from a beam seen clear, with CB1 and CB2 agreeing; and a bound on every library stack seek (last trip plus one pitch plus 1 mm), `G28 U` only with the head outside both library columns, U's homing distance one column's stroke (storage lead) |

| Beam | Pin | Receiver (deg, r) | Emitter (deg, r) | Beam z | Chord D from axis | What it detects |
|---|---|---|---|---|---|---|
| LibraryA | 57 (U_MAX) | 130, 82 | 27.5, 84 | 339.9 | 51.94, inside the frame wall (r 50.7 to 56) | A's top mask at the pick height: its frame band (338.866 to 342.4) holds the 0.5 beam with 0.78 to spare; one pitch lower the frame top (337.27) is 2.38 under it and the balls and bosses (338.866) 0.78 |
| LibraryB | 58 (U_MIN) | 235, 86 | 340, 78 | 339.9 | 49.76, crossing the frame twice | as LibraryA for B |
| CB1 | 15 (I_MAX) | 292.5, 70 | 185, 70 | 346.1 | 41.39, inside the cartridge body (r 50.2 less 1.5 of play) | C's stack top: blocked while the top cartridge is at the pick face (3.65 to spare), clear after a pick (the next top, 345.238, is 0.61 under the beam), so it proves each pick; the stack is raised in short steps until it blocks, then about 3.9 more (+-0.25, the beam's height) to the pick face |
| CB2 | 47 | 60, 84 | 195, 84 | 346.1 | 32.15 | a second stack-top beam at CB1's height on its own chord (no firmware endstop); the host reads CB1 and CB2 after every short raise and stops on any disagreement |

The beams stop nothing by themselves outside a home: Marlin's endstops act only while homing
(`ENDSTOPS_ALWAYS_ON_DEFAULT` is off, `docs/firmware/REFERENCE.md`, Limit Switches), so the pick program reads them between short moves. On
main every beam has a reader since #393: `M757` prints `echo:RMR_BEAMS: A=<0|1> B=<0|1> C1=<0|1> C2=<0|1>` from
pins 57, 58, 15 and 47 (1 = broken), and `M119` reports the three endstops (U_MAX, U_MIN, I_MAX).
`G28 U` homes on LibraryA (+U raises A) and `G28 A` on CB1 (+A raises C: the firmware homes I to I_MAX, so a move
toward I_MAX must raise C). Both directions are UNCONFIRMED on the belt drive (`INVERT_U_DIR`, `INVERT_I_DIR`):
the first bench step of #393 jogs each tower a few mm and corrects them.

The holders' tops stand 0.73 under the head's legs at A and B (grown 2.0) and 0.20 under them at C, inside the leg
ring. That is the trick: a holder only 1.7 tall over its beam fits under the legs, so both ends of a chord can sit
on the near side, and no lead goes round a column. C's beams pass 1.61 over its tube rim, so the tube is not cut. A
library beam is also blocked by its own pad when the column is empty and the pad comes up, as a mask would be; C's
pad tops out at 345.238, under C's beams. Nothing else crosses any beam over both towers' travel
(`tools/build_belt_elevator.py`, Storage beams).

The 2026-11-20 storage study put B2 at the second plate (z 344.4). In v4 that height lies 0.6 over C's tube rim, and
the head's legs at C come down to 348 (grown), so B2 is now a second stack-top beam; a double pick still shows,
because raising the stack after it takes two pitches before CB1 blocks. The owner accepted this on 2026-12-05, on the storage lead's
approval: it is the only thing that catches a cut receiver lead on C.

## Revision E (#396)

It sets the tower drives' step mode and the home frame, so the U and I firmware (#393) builds on settled numbers.
No geometry moves. The storage lead approved the home frame wording on 2026-12-05 ([ADR-0034](../adr/0034-storage-home-frame-trip-offsets-and-quarter-step.md)).

| Value | Revision D | Revision E |
|---|---|---|
| `StepsPerMotorRev` | 1600, 1/8 step, ASSUMED | 800, 1/4 step: owner decision 2026-12-05 in #393. With U enabled, Marlin 2.1.2.7's AVR stepper ISR budget is about 23.3 kHz (7 axes, 128x multistepping); 1/8 step at 20 mm/s needs 26.7 kHz, 1/4 step 13.3 kHz |
| `StepsPerMm` | 1333.333 | 666.667 (1.2 mm per motor turn) |
| `MaxTowerStepRate` | none | 13333 steps/s at `MaxTowerFeed` 20 mm/s (revision D: 26667) |
| `OnePickSteps` | 6844.8 per bare mask, 6349.3 per cartridge | 3422.4 per bare mask, 3174.7 per cartridge |
| `TripBelowPick` | none | how far under the pick pose each beam trips as its stack rises into it, measured to the beam's center, +-0.25: A 2.50 and B 2.50 (COMPUTED from the mask solids at the ear-to-front seating, bench-calibrated), C 3.9 |
| `ClearRun`, `ClearRunMargin` | none | the run a lowering must read clear before a beam counts as seen clear: the largest clear gap inside a stacked column plus the beam's 0.5 and 0.5 of margin. library 2.600 (a 1.600 gap between frames), C 1.000 (stacked cartridges leave no gap on the rays); COMPUTED, under a pitch |
| `EmptyTripU` | none | 221.777: the u at which A's empty pad reaches beam A's center |
| `CEmptyClear` | none | 0.612: an empty C's pad top (at most 345.238) under CB1's lower edge, so an empty C never trips CB1 |
| `BeamBCheckTol`, `BeamBCheckMaxSum` | none | 1.0 (A's 0.25 band, B's 0.25 band and 0.5); the check runs only with nA + nB <= 42 |
| `HomeMax` | none | 43 masks in A for `G28 U`, 41 cartridges in C for `G28 A`: the count-setting M-code's ranges |
| `HomeU()`, `HomeI()`, `BeamBTripU()` | none | the native position the count-setting M-code sets, and where beam B must trip in the recount check |
| `HomingOrder` | none | Z, lid, Y, B, gripper, X, U, A, then C (owner, 2026-12-05, #393) |
| `OperatingRules` | 14 | 21: the home frame, seen clear over `ClearRun`, the counts and the beam B check, a fresh C load, a full column after a reset, masks ear to the front, and no tower home in a bare `G28` |

### Home frame

The storage lead's answer to #393 (2026-12-05). The native frame is the pad frame of `AxisMap`: u = pad A top -
`LibPadMin`, i = pad C top - `CPadMin`. The soft endstops stay on, 0 to 225.877 for U and 0 to 195.242 for I. Beam A,
beam B and CB1 find a stack's top, never a pad, so a home alone cannot set that frame. With nA, nB and nC items in
columns A, B and C:

- Beam A trips at u = 225.877 - nA x 5.134 - `TripBelowPick` A.
- Beam B trips at u = nB x 5.134 + `TripBelowPick` B. With B empty its own pad ring trips it, at
  u = 344 - 339.9 = 4.100.
- CB1 trips at i = 195.242 - (nC - 1) x 4.762 - `TripBelowPick` C.

The first terms are the poses with the stack's top item at the pick height. A beam trips while its stack rises into
it from below, before that pose. `TripBelowPick` is the height of the top item's highest material on the beam's rays
at the pick pose, less the beam's center, +-0.25. The lead's first wording in #393 put each trip at the pick pose.

- CB1: the cartridge's top face, 350 at the pick face, against the beam at 346.1: 3.9.
- Beam A and beam B: `tools/build_belt_elevator.py` (`LibTripHeights`) finds the highest point of the mask, its
  balls, its magnets and its tag on each beam's three rays at the 270 seating, with the label ear to the front (the
  owner's loading rule of 2026-12-04, #240). The interface carries that value, and the generator fails on a drift
  over 0.001. Its report also gives the 30 and 150 seatings. Today the highest material on both beams' rays is the
  mask frame's top, 3.534 over the mask's bottom, at all three seatings, so A and B are 2.50. Balls, magnets and the
  tag stay off the rays. The values are calibrated at the bench (Testing of #396).

Seen clear. Inside a library stack only the mask frames are on the rays, so the beam reads clear in the gap of every
pitch. A miscounted stack lowered until the beam first reads clear can stop in such a gap and home on a lower frame.
The home is then off by whole pitches, with masks above the pick face at the home pose. So a beam counts as seen
clear only after it has read clear over a continuous lowering of at least `ClearRun`. `ClearRun` is the largest clear
gap inside a stacked column, plus the beam's 0.5 and 0.5 of margin. `tools/build_belt_elevator.py` (`ClearRuns`)
computes it through four stacked items: library at its three seatings, C every 15 deg. It fails on a drift over 0.001
or a `ClearRun` not under a pitch, so a top is always found. Library: 2.600, from the 1.600 gap between frames
(5.134 - 3.534). C: 1.000, since stacked cartridges leave no gap on the rays.

The firmware is #393:

- `G28 U` homes on beam A, and `G28 A` on CB1. A bare `G28` does not home the towers. The homing order when named
  is Z, lid, Y, B, gripper, X, U, A, then C. Each tower home first lowers the tower until its beam reads clear over
  `ClearRun` (rule 16), at most `TripBelowPick` + `BeamHalfBand` + `ClearRun` + 1.0 (U 6.35, A 6.15), stopping at
  once on beam B while U lowers, then makes one approach with no bump, bounded to one column stroke. A tower accepts
  a trip only in that approach, after the clear run. A beam B stop or no clear run within the bound refuses the home
  (`echo:Home refused: ...`, the axis left unhomed); an approach that never trips (an empty C, a cut receiver lead)
  ends at the top stop and kills the firmware, as a failed home does.
- Right after the home the host sends the count, and `M758 U<nA>` or `M758 A<nC>`, never `G92`, sets
  u = `HomeU(nA)` or i = `HomeI(nC)` and prints `echo:RMR_STACK: axis=U n=<n> pos=<mm>`. The soft endstops stay
  true. A `G0` or `G1` with a U (A) word is refused until both have run since the last reset or motor-power loss:
  `echo:Move refused: U not referenced (G28 U, then M758 U<n>)`.
- The M-code refuses unless that axis homed since the last reset or motor-power loss and has not moved since. It
  refuses nA outside 0 to 43 and nC outside 1 to 41 (`HomeMax`). Those are the only counts a home can give: a full
  column cannot trip its beam, so a full count right after a home is a miscount. The host's own counts still go to
  44 and 42 afterwards. The M-code moves nothing, and a refusal prints one line and still answers `ok` (`claude.md`
  gotcha 25).
- A home needs a free slot, and it starts from the beam seen clear. A full column's top stands at the pick height at
  the bottom of its travel (`S0`, `CPick`) and above it everywhere else. With nC = 42 the trip would fall at
  i = -3.9. Capacity stays 44 and 42. The frame is the pad frame, so adding or removing an item changes only the
  host's count, never u or i. Operating rules 18 and 19 give the procedures.
- Empty columns: with A empty, A's own pad trips beam A. The top of A's pad parts is the pad ring's top face, at the
  pad datum itself (`tools/build_belt_elevator.py` `LibCarriage`: the ring r 47 to 58 runs from pad - `PadRingT` to
  pad, on the disc, and both library chords cross it). So nA = 0 sets u = `EmptyTripU`, 221.777. An empty C never
  trips CB1 (`CEmptyClear`), so `G28 A` needs nC >= 1.

The host (a UI follow-up):

- It keeps nA, nB, nC and nD across resets. The worm stages are self-locking, so a reset moves no stack. After a
  hand load the operator enters the counts.
- After the count it makes a bounded move toward beam B. Beam B must trip at u = `BeamBTripU(nB)` within 1.0, or the
  cycle stops for a recount. The tolerance holds A's band (A's trip set u), B's band and 0.5. That is under a fifth
  of a pitch, so a count off by one mask still fails. It catches a wrong sum nA + nB, not a wrong split, so the beams
  and the seek bound (operating rule 14) stay the primary limit.
- The check runs only with nA + nB <= 42. At the home pose the gap to B's trip is (44 - nA - nB) x 5.134 - 5.0:
  -5.0 with a full library (the two tops sum to 2 x `S0`, so one beam is always blocked) and +0.13 with 43, inside
  the bands. Never move +U past A's trip to clear B: A's top would rise over `S0`, out of its payload zone, and
  nothing in this interface checks that. With 43 or 44 masks the operator lifts masks off the tops by hand until the
  sum is 42, runs the check, puts them back and enters the counts. (Revision N withdraws this procedure: the host
  never fills the library past 42.)

Considered, not taken (storage lead, 2026-12-05): homing a full column from a D or pad-low reference, and one pitch
more bottom travel on the pads. The lead raises the second at the post-scan tower revision.

## Revision F (#421)

The control box stands on rubber feet again (#350, owner and control box lead, 2026-12-07): the owner's 1 in feet,
0.51 in (12.954 mm) tall, under the box only. The gantry and the storage strip stay on the bench, so every z in this
frame is still from the bench, and the box lid and everything on it rise by `FootH`. The control box lead chose a
25 mm lift-out lift, so the slide band does not move. Nothing else of #281 is in this revision.

| Value | Revision E | Revision F |
|---|---|---|
| `FootH` | none (the box on the bench) | 12.954 (#350) |
| `BoxTop`, `BoxTopHeads` | 282.575, 287.575 | 295.529, 300.529 (`FootH` + `BoxH` + `PanelT`, + `HeadM5H`) |
| `TowerSeat`, `TowerPick` | 302.575, 308.037 | 315.529, 320.991 |
| `BoxLift` | 37.95 | 25 (#350). `MiddleMemberZ` stays 335 (owner, scan answers 2026-12-05); the lift-out needs 330.529 or higher (box top heads + lift + LiftMargin 5, #350), so the lifted box's heads at 325.529 leave 9.47 |
| `LiftClearZ` | 297.05 | 310.0 |
| `SlideBand` | 37.954 to 325.529, floor 32.954 (numbers) | the same, now derived: `FootH` + `BoxLift`, `BoxTopHeads` + `BoxLift`, and 5 under the first; asserted unchanged |
| `LidMember` top | z 279.4 | z 292.354 (`FootH` + `BoxH`) |
| `PrepTowers`, `CameraKeepIn` | from z 282.575, 287.575 | from z 295.529, 300.529 (the camera keep-in's top stays at 450) |

`CableEntries` (UL, ULM, UR) stay in box z here: `tools/draw_wiring.py` StorageCrossCheck() compares them with the
box's own z, and adds `FootH` only once #350 lands.

## Revision G (#442)

The towers no longer screw into the bench (owner, 2026-12-07: "We cannot screw into the bench at this time."). The
tower audit (#435) found that nothing registered them to the gantry and that their narrow bases tipped the columns'
tops by about 1.2 mm on the bench's +-0.8 mm. Every tower stays where revision F has it in the strip frame; only the
mounts are added. Design agreed with the storage lead and the control box lead on 2026-12-07.

- Two 2020 bars lie on the bench from the front lower member's inner face to the back one's: bar L at x 2..22 and
  bar M at x 174..194 (`StorageBars`). These are the only full-length free bands at z 0..20: bar L left of the
  library spider legs, bar M 1.0 off both worm housings. Each end sits in a cast 2020 corner bracket (`EndBracket`,
  #498: four spares of the control box frame's kit, in place of the steel angles 15-67) on the member's inner-face
  slot; the bar's T-nut slides in the bar's side slot, so the bar's end gap stays free. Bar L's angles are on its +x face and bar M's on
  its -x face, clear of #390's crossing over the back member at x 236..253.5.
- Every part that stood on the bench stands on one of two 6.35 6061 sole plates (`Soles`). The library sole is 15-13
  grown, and the cartridge sole is the new part 15-63. Each part that stood at z 0 loses `SoleT` at its bottom, so no
  bearing, shaft, pad or face moves in z. Parts screw on from below (DIN 7991 flush with the sole's bottom, #497, `SoleHoles`)
  before a sole goes down.
- Each sole is held to the bars by straps on the bars' top slots (`SoleJoints`: J1..J4 short, J5 a bridge over bar M to
  both soles), .135 in CRS (`StrapT` 3.429, revision H, #460: SendCutSend stocks no 1/8 in mild steel). The straps lie
  on the bars' tops beside the soles, never under them, so the soles' datum does not change. The bars' side slot, at z 10, is only 3.65 over the sole's top, so no angle bracket's screw head fits
  there. At each sole screw an M5 x 25 socket head goes in from above through two washers, the strap and a 10 OD
  stock spacer 14 long (`SpacerL`, `SpacerOD`: McMaster 94669A085, uncut since #501; was 3/8 OD cut to 13.65), tapped
  into the sole (5.57 of thread since #501, 5.92 at revision H; a countersunk screw from below could not be held while its
  nut was tightened). The strap's other hole is slotted +-1.5 in x for an M5 and a T-nut in the bar's top slot, 24
  (`StrapPitch`) from the sole screw, over shim stock equal to that sole's shim plus (its measured thickness + `SpacerL` - 20), `StrapShimNom` 0.35 as
  drawn, to `StrapShimTol` 0.05, so the strap stays level (`StrapZ0` its bottom; revision P, #501). As a lever
  on the bar's edge the strap puts 1.4 times the sole screw's load on the T-nut screw; the T-nut's pull-out is not
  read from a maker's data (OWED). Every sole hole's centre stands at least 1.5 d from the sole's edge
  (`SoleEdgeMin`, storage lead).
- The parts that sat on the old base plate keep their joints to it, now to the library sole: the spine foot 15-11
  (through its two steel angles) screws in from above, tapped in the sole as it was in 15-13 v03. The shaft plate
  15-113 (#496, in 15-16's place and on its two M4 holes) takes 2 x M4 from below into square nuts in its T-slots. Those holes are #427's to draw. The 608 carriers screw on from below through an 8 deep inboard foot, so
  their 2 x M4 thread into 5.65 of the foot with 2.35 walls; the 7.0 edge taps that review #451 flagged are gone.
- Level and register (tower review #451; storage lead, 2026-12-08): both soles' tops within `SoleLevelTol` (0.05) of
  each other across bar M, against cross-tower margins of 0.10 and 0.44. The towers are registered in y at their
  drawn place to `RegisterY` (+0.5) behind it, never in front, with a gauge from the front member's face: column D's
  axis is exactly at the head's front reach.
- Flatness on receipt (storage lead, 2026-12-08): a straightedge and feelers along each sole's drive shaft, the
  library sole along y (123) and the cartridge sole along x (58.5); the limits are the bows that tilt the 608s to
  10 arcmin (`BearingTiltGuide`: SKF's "about 2 to 10 minutes of arc" for single row deep groove bearings, read
  through a reseller's copy: SECONDARY), printed in the 15-10 checks (0.136 and 0.082). Both soles are MIC-6 cast
  plate (#473); a sole over its limit is fly-cut flat in that area on the knee mill, the sole at least `SoleMinT` 6.0
  thick (storage lead, 2026-12-08). The top is the parts' datum and the bottom's bow goes into the shims. The straps'
  spacers are the stock 14 (#501); the shim under each strap's bar end takes up the sole's measured thickness.
- The soles' rise (shims and bow, at most 1.85) lifts the whole storage frame. With both soles at one height every
  storage-internal margin stands; the pick program adds the measured rise to every storage Z, the transit plane
  included. At the full rise 0.35 is left under `StorageCeiling`.
- Plumb: shims (steel or brass shim packs, at most `ShimMax` 1.6) under each sole's corners, set with a square at
  assembly. The checks add `ShimMax` and `SoleFlatness` (0.25, ASSUMED, storage lead: SendCutSend states no flatness;
  straightedge on receipt, OWED) to the highest part: 349.65 against `StorageCeiling` 350. Every pick's Z is taught
  on the machine after assembly.
- Cable ties: the U cable runs beside bar L's +x face (x 26.5, `UBarLX`) from the U band to the back channel, under the straps J1
  and J2 and inside their spacers, tied to T-slot tie mounts in bar L's side slot. It never rides over a strap's
  T-nut screw (storage lead, 2026-12-08). It crosses bar M on its top at y 106 and y 432, with a T-slot tie mount on
  the bar at every crossing (control box lead). The beam cable crosses bar M
  at y 189..209 (L3 on it). L2 and L4 screw into the soles. The other bench tie bases are adhesive. U2 became two bench
  bases (x 128 and 58), and the back channel's centreline moved from y 438 to 432 (6.8 clear of the end brackets of #498). The
  beam cable runs at z 10.5 over the cartridge sole at x 251 (cable OD ASSUMED 6.0). That makes 32 tie points.
- Keep-ins `StorageMounts`, `LibrarySole` (in `LibraryTower`'s group) and `CartridgeSole` (in `CartridgeTower`'s) come
  first. Both cable routes cut them, so a cable lies on a sole's or a bar's top, and the beam plug stow's floor is the
  cartridge sole's top over y 197..202. `CartridgeTower` cuts `StorageMounts` and `LibrarySole`: C's and D's column
  keep-ins reach the floor at x >= 136.5. The library worm box now ends at x 173.5 (175 before). `StorageMounts` runs
  from member face to member face (y 0..`MemberGap`), past `StripD`.
- `StowPoint` moved 17 west (x 139..173) in the model only. The stow post 15-48 and the riser tie post 15-49 are not to
  be built: #390 removes them.

| Value | Revision F | Revision G |
|---|---|---|
| `MemberGap` | none | 461.80: MEAS, the owner's tape reading A2 at the strip centre (2026-12-07), relayed by the coordinator; PROVISIONAL at the bars (M2) |
| `SoleT`, `SoleMinT`, `SoleFlatness`, `ShimMax` | none | 6.35, 6.0 (after a fly-cut), 0.25 (ASSUMED), 1.6 |
| `SoleLevelTol`, `RegisterY` | none | 0.05; 0..+0.5 behind the drawn place |
| `StorageBars` | none | 2020, x 2..22 and 174..194, y 1..460.80 (cut 459.80; a gap of 459.80..470.80 at the bar takes it) |
| `StowPoint` | x 156..190 | x 139..173 (model only) |
| `CableTies` U | 13, bases on the table | 15: 5 in bar L's side slot, 2 on bar M's top, 5 adhesive bench bases, 3 on the riser post |
| `TieBaseOnPlate` | L1 | L1, L2, L4 (screwed into a sole) |

Owed readings (the coordinator relays them):
- M1: the lower members' extrusion and orientation at the strip, and the inner-face slot's height (ASSUMED 2020 on
  the bench, slot at z 10).
- M2: the gap at each bar (the bar is cut to `MemberGap` - 2; a gap of 459.80..470.80 at the bar takes it).
- M3: bench flatness under the four footprints.
- M4: what already stands on the members' inner faces or the bench in the strip, x 0..257.

## Revision H (#460)

- The straps (15-65, 15-66, 15-85) are .135 in CRS: `StrapT` 3.175 -> 3.429 (storage lead, 2026-12-08). SendCutSend
  stocks no 1/8 in mild steel. The straps lie on the bars' tops beside the soles, never under them, so the soles, the
  tower seats and every pick height are unchanged. `StorageMounts` grows 0.254 in z over the straps. The M5 x 25 sole
  screws keep their length and engage 5.92 of the sole's thread (6.18 before); the T-nut screws' lengths follow
  `StrapT`.

| Value | Revision G | Revision H |
|---|---|---|
| `StrapT` | 3.175 (1/8 in mild steel) | 3.429 (.135 in CRS) |

## Revision I (#458)

The StorageTie's end joints are designed (storage lead, 2026-12-08). Bent end tabs on the tie were ruled out: with
SendCutSend's bend for .074 mild steel (effective radius .063 in, die .472 in, cut features at least half the die from
the bend line), every hole beside a bend lies at least 3.5 + r off the tie's plane. At +x that is in the cartridge
spine's corner, since the tie runs on the spine's centreline; at -x it is on mask A's ear. The tie stays flat and is
screwed face to face to a side bracket at each end (friction joints): at -x a 6061 bar under the head plate's arm
(15-88), at +x a machined 6061 block on the spine's -x face (15-87, 2 x M4 into the spine's wall). The tie reaches
x 121.75 under the arm (its top 331.5 there) and stops 0.5 short of the spine.

| Value | Revision H | Revision I |
|---|---|---|
| `TieJointKeep` N | none (x 119..138 partly `LibraryTower`, partly unowned) | x 119..138, y 149.5..161, z 300..332.09, in `LibraryTower` with the StorageTie: 2.43 off payload A (its stack and ear), 1.12 off carriage A |
| `TieJointKeep` P | none (unowned) | x 224..234.45, y 147..161, z 270..318, in `LibraryTower` with the StorageTie: 1.33 off C's keep-in and 1.95 off D's at x 224 |
| `CartridgeTower` spine PE lug box | x 228.5..234.45, y 148..160, z 284..296 | z 256..268 (the lug at z 262, under the bracket) |
| `TieKeep` | x 138..234.45, y 152.69..154.69, z 300..337 | unchanged (the corridor through the C-D gap) |

## Revision L (#475)

The C and D tubes are magazines (design A2, the owner's choice of 2026-12-08). D lifts out now. C gets the same
ledges and seat, but stays seated while CB2's receiver is on its tube (see the table); until then C is refilled by
the handful method (round one). Revision K is not used. Four
comb ledges, printed into each tube's foot, stand in the four notches of the cartridge pad 15-46 v04 (#478). Lifting a
seated tube 0.6 hands D's whole stack to the ledges, so a person lifts a whole column out and empties it or fills it at
the bench. The tubes stay plain cylinders outside. Anything on a tube's outside would rise through the StorageTie,
15-87 or the CB1 receiver during the lift. The fixed magazine seat does the locating: 15-89 (D's cup, the bridge on
the cartridge spine's -x face and C's front arc) and 15-97 (C's back arc with C's leg and the lug for riser tie L7).
Each cup is a slide fit round the tube's foot (r 58.05..60.2, from 6 under the foot to 45 over it). Its radial play
is 0.05, hand-fitted, so a seated tube's rim stays within 0.64 of its axis (2 x 0.05 / 45 x 199 + 0.2 straightness),
against the 2.0 pad-to-bore clearance. A tongue on the cup's
floor at the web's far side enters a notch in the tube's bottom edge, so a magazine seats one way only. There is no
latch: gravity and the cup hold a seated tube.

| Value | Revision J | Revision L |
|---|---|---|
| Tube feet (`TubeZ0`, generator) | C 140.0, D 133.5 | C 145.1 (the ledges' top 1.90 under the lowest pad, 0.51 under `G28 A`'s deepest lowering with 41), D 140.656 (0.6 under the D riser's top at D's lowest pad) |
| D's pad | 15-46 alone | 15-46 plus a third 15-46 on it, the notches aligned (the D riser), screwed with the pad by D's three pad screws, now M3 x 16 flat heads from the riser's countersinks into the web (6.48 engaged; the web's tap is 15-45's own, 7.0 deep, so 15-45 is main's part; #409 rechecks this for a printed carriage): an empty D magazine's first landing is D's rim, the drop stays 15.5 |
| Fill rule | C to `CartMax` (42) | C to `CartFillMax` (41). `CartMax`, every travel and every firmware constant (`I_MAX_POS`, `HomeMax`) stay |
| CB1 receiver | 292.5 deg, r 70, on a saddle bonded on C's tube | 296 deg, r 69, on a printed bracket (15-90) bonded on the cartridge spine's -x face (epoxy, as the saddle was). The bond carries only the receiver's own weight; it is no load path. Its holder and arm stay 3.3 or more outside D's lift column. The beam's height is unchanged, so `TripBelowPick` C and the firmware constants stay |
| CB2 receiver | on a saddle bonded on C's tube | unchanged, so C stays seated. No chord with both ends on fixed parts fits: the spine pocket holds CB1's receiver, the tie line between the tubes has no room outside both lift columns, C's +x side is the slide band, and the way round C's back crosses B's head volume above 339.8. Re-placing CB2 (15-91, 15-92 kept for its brackets) makes C lift out too |
| C's riser ties `L7`, `D2`, `D3` | on C's tube at z 142, 320, 230 (standoff clips) | `L7` on 15-97's lug at z 140 (C's new foot is at 145.1); `D2` and `D3` unchanged. When C lifts out, they move to the spine's -x face (storage lead, 2026-12-09) |
| `CartridgeTower` | the columns, spine, base and drive | plus `MagazineKeep`: a cylinder r 61 round each tube's foot (foot - 10.5 to foot + 45.5), the two legs on bar M, a box round each seat switch's boss and body at its leg (x 176.5..194.5, 11.5 along y, foot - 15.5 to foot), the bridge, and the lug for tie L7 |

Lift path. D leaves straight up about 290 (C would need 285), over the front top member (h 400..420), through the
tent's F-STO flap. Nothing lower works: the gap between the front middle and top members is 45. The head parks at the
back right (machine X >= 724, Y at its rear end). The 2026-12-05 scan (local) puts the X beam's front face at y 398 at
the rear park, 126 behind C's tube (y 271.7). The beam sits 104..142 behind the head's axis, not on it, so #349's
"half-width under 21" condition does not apply. The generator lifts D's tube 300 in steps against every fixed part
(`LiftGap` 1.0; 2.0 for the beam hardware, so a tilted hand lift cannot move a beam). Only the StorageTie is under
2.0 (1.06: it sits at the tubes' tangent, where they are 4.0 apart), a flat face a tilted lift slides on.

Seat switches. One Omron D2F-01F-D3 per cup (pin plunger, solder terminals, micro load: OF max 0.74 N, PT max 0.5,
OT min 0.25, MD max 0.12, OP 5.5 +-0.3; Omron D2F datasheet), its body 0.35 under the floor at the leg, pressed by the
tube's bottom edge (the tube weighs about 1.8 N) and shimmed to operate in the last 0.2 of a seat. The body is modelled
at the datasheet's 12.7 x 5.8 (6.6 tall, scaled from its drawing) with the 1.2 x 2.9 plunger tab 4.4 from one end. It
goes in from inside the cup (tube out): down through an opening in the floor 3.6 inward of its place, then 3.6 outward
under the cup wall onto a 0.2 shim seat on a boss under the leg. The terminals run in a slot along that path, the
leads leave through a 2.5 x 2.5 channel out of the leg's outer face, and the wall's foot is notched over the plunger.
The generator checks that the body keeps 0.1 or more from the seat along the whole path and that the plunger is free
to 1.3 over the body. Wired C to NO, so closed means seated, LOW with the input pulled up; a broken lead reads unseated. The
pins and the firmware are #476, the UI #477.

## Revision M (#482)

Revision M follows L (#475). The library cages are designed (teardown set C; `build_belt_elevator.py` `CG`), and every short strap is 18 wide.

- Each cage is one unit that lifts off with no tool: a printed top ring, a printed base ring and eight 6 mm rods (six
  guide rods, two key rods at 30 and 150 deg that stop a mask loaded 120 deg off, C11). The spider ring is gone: it
  sat under the pad and stopped the lift-off. Both rings stay outside r 59.5 (1.5 off the pad), so a cage lifts past
  the pad, the pad arm and a loaded stack.
- The top ring is one C-shaped part, r 59.5..69: open over each lobe ear inside r 67.5 and over the label ear at 270,
  with a bridge outside each lobe ear; the bridges at 120 and 240 deg reach r 72 (at A's 0 deg the ring reaches
  x 136.5, `LibColXMax`, 1.5 short of D's tube), cut at x 1.5 and 1.0 under the head plate's -y edge. A tab lies on
  the head plate's top in the beam mounts' tab band (336.85..338.35), clear of the beam leads, and drops over two M3 set screws in 15-14. The base ring's peg
  drops into a printed socket on the spine fin's -x face (z 82..96), where a knurled M3 x 14 thumb screw locks it, as
  a cross pin in double shear (since #494: McMaster 99607A273, M3 x 16 uncut, its collar on a printed 2.0 boss on the
  socket's -x face, 2.5 of thread in the socket's far wall; #491's thicker wall is not needed).
- Two loose legs per cage stand on the bench at two of the old spider leg places (A at 240 and 330 deg, B at 30 and 120
  deg), inside their keep-in boxes; the boxes at A 120 and B 240 are now unused.
- `CartridgeTower` gains two boxes for the shield on the C-side top idler's -x face (15-106, C14), bonded on the
  StorageTie bracket 15-87's top: x 226..233.5, y 155.6..161, z 318..321 (its foot) and x 232.3..233.5,
  y 155.6..167.0, z 318..341 (the shield, under the head's inner work volume at C), 1.0 off carriage C's blocks and C's tube.
- The straps J1 and J2 are 18 wide, as J3 and J4 (`StrapW`): one part, 15-85, four pieces; 15-65 is dropped. The
  narrow strap's reason, its clearance at J3 and J4, is unchanged.

| Value | Revision L | Revision M |
|---|---|---|
| `LibraryCageTopRing` | three segments inside r 66 (reference) | one C ring, r 59.5..69, bridged over the lobe ears, the 120 and 240 deg bridges to r 72 (built) |
| `LibSpider` | ring r 45..65.5 at z 97..102 on three legs | no ring; its leg places hold the cages' loose legs |
| `StrapW`, `SoleJoints` J1 and J2 | 20 (J1, J2), 18 (J3, J4) | 18 for all four |
| `CartridgeTower` | no box on 15-87's top | two boxes for the idler shield 15-106 |

## Revision N (#494)

The owner set the library's fill limit to 42 masks on 2026-12-09: the host never puts more than 42 masks in the
library, A and B together (nA + nB <= 42). The capacity every part is sized for stays 44 (`LibMax`), and so do every
travel and every firmware constant: `M758 U` still takes 0 to 43 per column (`HomeMax` U), and nothing in the firmware
changes. The limit is a host rule, as C's fill limit of 41 (`CartFillMax`, revision L) is
([ADR-0037](../adr/0037-storage-library-fill-limit-42.md)).

Two hand procedures go with it (the 12-09 tower teardown, finding C20 item 4):

- Operating rule 17: the beam B check needs nA + nB <= 42. Within the fill limit it always runs, so the operator no
  longer lifts masks off the tops to run it.
- Operating rule 19: a full column can no longer meet a home. The library holds at most 42 masks in all, so
  nA <= 42 < 43 (`HomeMax` U); C holds at most 41, which is `HomeMax` I. Every `G28 U` and `G28 A` has a free slot.
  At every library home pose within the limit, beam B's trip lies 3.667 or more past u (least with A empty and B at
  42), over both beams' bands (0.5), so B reads clear when U homes.

`tools/build_stowage_interface.py` checks both: the fill limits against the beam B check's sum and `HomeMax`, and the
least gap to B's trip over every home pose within the limit. Either one failing fails the build.

Operating rule 18 also changes: a fresh C load goes up to 41 (`CartFillMax`), not 42. That corrects a leftover from
revision L, which set C's fill limit but left rule 18 at `CartMax` (storage lead, 2026-12-09).

| Value | Revision M | Revision N |
|---|---|---|
| `LibFillMax` | none (the host filled to 44) | 42 = `LibMax` - 2, nA + nB |
| `LibMax`, travels, `HomeMax`, `BeamBCheckMaxSum` | 44, as revision C; 43 and 41; 42 | unchanged |
| Operating rules 17, 19 | hand procedures for 43 or 44 masks and for a full A or C after a reset | withdrawn: the fill limits keep a free slot at every home |
| Operating rule 18 | a fresh C load up to 42 | up to 41 (`CartFillMax`) |

## Revision O (#498)

A catalog swap from the 12-09 cost-down study (wave 1) changes the interface; it moves no column, face, travel or
firmware constant.

- The bars' end angles 15-67 (steel angle, cut and drilled) are four cast 2020 corner brackets from the control box
  frame kit's spares (`EndBracket`, CS6a.3). The same corner and the same screw line at z 10, so the bars, the straps
  and their spacers do not change. `MountBoxes` draws the brackets, 17 wide in z (1.5..18.5).

| Value | Revision N | Revision O |
|---|---|---|
| Bar end hardware | `EndAngle`, 3/4 x 3/4 x 1/8 in steel, 20 tall, slotted +-1.5 | `EndBracket`, cast 2020 corner bracket, legs 20 x 3.5, 17 wide, hole 10 from the corner (ASSUMED until measured); `EndAngle` stays the section of 15-81 and 15-82 |

## Revision P (#501)

Stock bought to length (wave 2 of the 12-09 cost-down study) changes the strap stack; it moves no column, face, travel
or firmware constant, and no sole or tower seat.

- The strap spacers are a stock part used uncut (McMaster 94669A085), so the strap's bar end stands on shim stock to
  keep the strap level. The strap's top rises 0.35 as drawn; the sole screws keep 5.57 of thread.

| Value | Revision O | Revision P |
|---|---|---|
| `SpacerL` | `StorageBars` H - `SoleT`, 13.65, cut to the sole's measured thickness | 14.0, stock (`SpacerLTol` +-0.13, measured at assembly) |
| `SpacerOD` | 3/8 in (9.525) | 10.0 |
| Strap bottom | the bar's top, z 20 | `StrapZ0` = 20 + `StrapShimNom` (0.35 as drawn), on shim stock to `StrapShimTol` 0.05 |


## Revision Q (#500, provisional)

Letters settle at merge (storage lead, 2026-12-09): O is #498's, P #501's. The library spine foot's two angles 15-81
are gone (#500): the foot 15-11 (v06, SendCutSend CNC) has two machined ears on its y faces, x 53.4..66.0, 12.5 out
and 10.6 tall on the sole, each held by one vertical M5 x 16 into a SendCutSend tap in the sole. The two M5 tapped
holes in the library sole (`SoleHoles` Library) move from (60.4, 169.975) and (60.4, 212.025) to (60.4, 174.475) and
(60.4, 207.525), 7.0 off the foot's y faces. Nothing else in the interface changes. #497 also changes the soles'
holes: whichever merges second reconciles `SoleHoles`, and the soles are requoted once, after both.

## Revision R (#502)

The library side of the storage beams is wired with bought, pre-crimped, keyed parts, so the owner solders nothing
there (`BeamPigtail`, `JunctionBoards`, `LibJunction`; control box lead and storage lead, 2026-12-09).

- The Adafruit 2167 ships with factory-crimped 0.1 in male header pins on its 230 mm leads (adafruit.com, product
  2167). Each library-tower element (A Rx, A Tx, B Rx, B Tx, CB1 Tx, CB2 Tx) plugs, colour to colour, into Adafruit
  826 extension jumpers (150 mm, 28 AWG), as many as its path needs, and those into an Adafruit 3894 (0.1 in sockets
  to a JST PH 3-pin plug, 200 mm). The 0.1 in joints are made once at the bench and ride the spine's conduit.
- The PH plug is polarized, so it cannot go on reversed. It plugs into a jack of an Adafruit 5971 junction board
  at L-J. The pinout is STEMMA order: black 0 V, red 5 V, white signal (the 5971's schematic: pin 1 GND, 2 VIN,
  3 SIGNAL). Every plug is tied to its tray within 30 mm, since PH has no positive latch.
- L-J: five boards (west to east E3, E2, E1, RA, RB) stand on edge in a printed PETG tray, 15-138. The tray sits on
  strap J5's top (z 23.78), under C's magazine seat and west of the cartridge worm motor. A free-space probe found
  it at all 13 states of both towers; the strip beside the spine foot has no room. The tray has pockets over J5's
  screws and is held by tool-free printed hooks over J5's long edges, at x 158.5..164 and 170..173, out of J5's
  clamp and clear of the boards' tie slots and the emitters' pigtails (no tape: the storage lead takes no bond credit,
  plugging pushes the tray 10 to 20 N, and J5's screws must stay reachable). Rigid hooks take J5's north edge and snap
  legs its south edge; the tray slides on and off by hand (ASSEMBLY.md).
- Each board's cable is landed in its screw block at the bench, with a 0.34 mm2 ferrule on each conductor. A board
  lifts straight out of its slot for service, since its screws face the next board.
- Cables (`BeamCables`): LibraryA's Belden 8771 becomes an Encore C0763A.41.10 (6 x 22 AWG, overall foil and drain,
  5.56 OD). It carries the receiver's 5 V, signal and 0 V to RA, and the emitters' switched 5 V Sw and 0 V Sw to E1.
  UL is full (4 cables), so the emitter feed rides in A's cable. LibraryB stays on 8771.
- `CablePaths` `BeamLib` now starts at L-J (tie LJS on the tray, L3 on bar M); `PigtailLib` is the pigtails' path
  from the head plate's hole down the conduit and along the band to the tray (ties L1, L2, LJP).
- Emitters: all four emitters ride one switched bus (E1, E2, E3; each link an Adafruit 4336 plug-to-plug from a
  board's jack into an Adafruit 4046, whose tinned leads go into the next board's screw block) for #504's emitter-off
  self-test. `BeamPlaces` `EmitterFeed` names that bus. A dead feed darkens every
  emitter, so every beam reads broken: the safe side.
- Sense (`BeamWiring` `SenseGap`): each receiver's 4.7 k pull-up is on its board. A break between the board and the
  box reads broken only with #483's 47 k pull-down at the Mega (#391, open), but a break on the receiver side (the element's lead, a
  0.1 in joint, the PH plug pulled) reads CLEAR. #504's emitter-off self-test in `rmr_towers::home()` closes that,
  and it is a hard precondition (operating rule 25): L-J's library beam wiring is not connected to the Mega until #504's
  firmware is flashed.
- C's two receivers keep their solder splice at the top of C's riser and today's wiring (storage lead, 2026-12-09).
  No fixed place on the cartridge tower reaches UL with a board: the spine's -x face is walled off by the carriages
  and the bridge, and at the riser the wedge between C's tube and `RigidX` is under 10.2 x 18. They move to a
  junction on the spine's -x face in the C lift-out issue, which also re-places CB2.
- Owed: the 5971 screw block's wire range (if a 0.34 mm2 ferrule does not fit, a WAGO 221-413 joins the conductor
  to a 4046's tinned lead); the Encore datasheet; the 4046's gauge; the hooks' fit on J5 (a bench print first).

| Value | Revision Q | Revision R |
|---|---|---|
| `BeamLeads` | each element's lead to a solder splice at the head plate's hole (library, C's emitters) or the riser top (C's receivers) | unchanged geometry; the library-tower leads end in their 0.1 in pins at the hole, C's receivers still at a splice |
| `BeamPigtail`, `JunctionBoards`, `LibJunction` | none | the parts, the five boards and their jacks, and L-J's tray on strap J5 |
| `CablePaths` `BeamLib` | the head plate's hole to UL, 740 mm, 338 in the spine's conduit | L-J to UL, 336 mm; `PigtailLib` (new) carries the pigtails through the conduit, 461 mm |
| `CableTies` | `BeamLib` L1 to L7 | `PigtailLib` L1, L2, LJP; `BeamLib` LJS, L3 to L7 |
| `KeepIns` | none for L-J | `BeamJunction` (`CableRoutes` group, cut by `CartridgeTower`); four `SensorCableRoute` boxes round the tray |
| `BeamWiring` `Poles` | 3 per beam at P-UL | 5 for LibraryA (5 V, signal, 0 V, 5 V Sw, 0 V Sw), 3 for the others |
| Operating rules | 24 | 25: L-J's library wiring not connected to the Mega until #504 is flashed; the hand block check after plug work as commissioning |

## Revision S (#497)

Every tower flat head is DIN 7991 (storage lead and coordinator, 2026-12-09): `ScrewSizes` gives its head's dk max
(`HeadD`, 6.0 / 8.0 / 10.0 for M3 / M4 / M5, the sizes of SendCutSend's countersinks) and its head height (`HeadK`,
1.7 / 2.3 / 2.8); revision N gave ISO 10642's 6.72 / 8.96 / 11.2, whose heads stood 0.4 to 0.6 proud in those
countersinks. Every countersink is drawn with its mouth at `HeadD`. McMaster's 91294A flat heads meet both
standards (read 2026-12-09), so the bought screws do not change.

No SendCutSend countersink stays in a sole's bench face (the storage lead's flat-head rule 1, 2026-12-09: SendCutSend's
fixed countersinks hold +-0.38 mm, so a head can stand proud). `SoleHoles` changes (#500's foot ear holes of revision Q stay as they are; the soles are requoted once, after both):

| Holes | Revision R | Revision S |
|---|---|---|
| Library 608 carriers, 4 | `M4csk`, flat heads from below into the carrier's foot | `M4tap`, M4 x 10 button heads from above through the foot |
| Cartridge 608 carriers, 4 | `M4csk`, as the library's | `M4tap`, as the library's |
| Cartridge base posts, 2 | `M5csk` at x 242.15, a flat head from below into the post | `M5tap` at x 240.0, one M5 x 60 from the base bar's top through the bar and the post (the post's tie holes need the 2.15) |
| Library shaft plate 15-113 (was 15-16), 2 | `M4csk` at (106, 204) and (122, 204), flat heads from below into square nuts (#496) | `M3tap` at (99.7, 203.765), an M3 x 50 down 15-113 v02's -x side, and `M4tap` at (126.35, 212.65), an M4 x 12 through its +y tab (clear of #502's route at x 131), each on a shim stack, with a third, compression-only shim pad under a foot at its -x end (#497, absorbing #503) |

## Revision T (#530)

The mask's frame is mirrored left to right (owner, 2026-12-11, [ADR-0039](../adr/0039-mask-frame-mirrored-to-meet-the-head.md)),
so its ball-lobe ears meet Gripper-B's lobes with the label ear to the front. The label ear stays at 270 deg. No column,
face, travel, keep-in or firmware constant changes: with the mirrored mask the library beams trip at the same height
(`TripBelowPick` 2.500), and the clear runs and `HomeU` stay.

- `LegSectors` (information only, in no check) is now in this interface's frame. It listed the angles of Gripper-B's CAD
  frame, which is mounted turned 180 deg (owner, 2026-12-03).
- **The library cages do not fit the mirrored mask.** The rods and ear passes of 15-98 to 15-101 still stand at the old
  ear places, and `tools/build_belt_elevator.py` still models those. Do not print them. Their redesign, #531, is parked.

| Value | Revision S | Revision T |
|---|---|---|
| Ball-lobe ears | 0, 120, 240 deg | 60, 180, 300 deg |
| `LegSectors` angles | 60, 180, 300 deg | 0, 120, 240 deg |

## Source tags

| Tag | Meaning |
|---|---|
| ASSUMED | a layout choice or an estimate nobody has measured |
| UNMEASURED | a physical quantity that must be measured on the machine |
| UNCONFIRMED | supplied by another lead and not yet confirmed by it |
| PROVISIONAL | set by a study that is still running (the pitches wait on #247) |
| PLACEHOLDER | a volume reserved for a study that has not reported (the camera, #240) |
| INTERFACE | chosen here, for the reason given |

## Frame and machine coordinates

The frame is the one in `tools/build_mask_stowage.py`:

- x is the distance from the strip's left edge, along machine +X.
- y is the distance from the inner front wall, toward the back.
- z is the height above the table.

A head height is its ring face: the plane of the head's coupling ring. It is also the top plate face of a
coupled cartridge.

| Quantity | Value | Source |
|---|---|---|
| Strip | x 0 to 266.7 (10.5 in), y 0 to 458.79 (18 1/16 in) | owner, 2026-11-16 |
| Usable strip | x 1 to 257.525, y 1 to 457.79 | every strip keep-in is clipped 1 mm inside the strip's edges (storage lead); the box left panel's screw heads are at x 258.525. What stands past the strip's left edge and its walls is UNMEASURED; the head overhangs the left edge (owner, 2026-11-19) |
| Control box | 457 x 342.9 x 279.4 frame (`draw_wiring.py` line 2968); box x = strip y - 3.175 and box y = strip x - 266.7, no axis flips. The box's front and back panels bear on the front and back lower members, so the frame's front face sits PanelT behind the front lower member's inner face, taken as strip y 0 (ASSUMED). Open owner measurement: between the members the box needs 463.35 mm, but the strip's 18 1/16 in is 458.79, 4.56 short; the answer may shift every strip y. #276's ring table is authoritative once it lands | `tools/draw_wiring.py` lines 2961-2969; #276, ADR-0015 |
| Box lid | x 266.7 to 609.6, top panel at z 295.529, screw heads to 300.529 (the box on 12.954 feet, the strip on the bench) | `tools/draw_wiring.py` BoxH, PanelT, HeadM5H; #350 FootH |
| Lift-out clearance | nothing on the lid above z 310.0 while the box comes out | ADR-0015, #350: member at 335 (the lift-out needs 330.529 or higher), lift 25 |
| Machine X | X = StripLeftMachineX + x, StripLeftMachineX = 350 (one named constant; #274 references it) | owner's belief, 2026-11-19: ASSUMED, UNMEASURED |
| Head reach in x | to x 420 (X_MAX_POS 770 less 350) | ASSUMED, UNMEASURED |
| Head reach in y | y 93.69 to 293.69 (200 mm of Y; the rear axis is 6.5 in from the back wall) | owner, 2026-11-16; Configuration.h |
| Machine Y | Y = y - 93.69 if Y0 is at the front, Y = 293.69 - y if it is at the back | UNMEASURED: Y0's end is not known in this frame |
| Machine Z | Z = 390.8 - pad bottom (Gripper-B's pad bottom, the head datum, is 390.8 above the table at Z0); the ring face is 5.9 (raised) or 3.8 (seated) above the pad | head lead, #274, 2026-11-28 |
| Ring face range | 142.7 to 396.7 (about 10 in of Z); 210.7 and up with the legacy Z_MAX_POS 186 | owner; Configuration.h |

Every storage pose is at machine Z 75.71 or less (see Moves and transit plane). The storage towers need no change to
the legacy Z limit. Gripper-B's own Z limit is still #222's.

## Owners

| Keep-in (STEP solid) | Owner | Part builder | Status |
|---|---|---|---|
| `LibraryTower`, `LibraryPadRise`, `Payload_A`, `Payload_B` | storage lead | belt model migration onto the interface | from `build_belt_elevator.py` v20261128-A |
| `CartridgeTower`, `Payload_C`, `Payload_D` | storage lead | belt model migration; D bin (#37) | from `build_belt_elevator.py` v20261128-A |
| `PrepTowers`, `Payload_T1`, `Payload_T2` | storage lead | mask stowage migration onto S3 | from `build_mask_stowage.py` |
| `CameraKeepIn` | storage lead, for #240 | #240 camera mount study | PLACEHOLDER |
| `MotorCableRoute`, `SensorCableRoute` | storage lead in the strip; control box electronics lead at the wall | both | drawn here from #276's rules; pending that lead's review |
| `HeadSwept` | gantry head lead | #274 | from the head interface's checked envelope (`docs/head/INTERFACE.md`, #278, merged) |
| `LidCrossMemberRef` (reference only) | control box electronics lead | #276 | HFS5-2040 on edge in the lid ring (#276); its band, centered under the towers, is confirmed (#276) |

Hardware of an owner stays inside its keep-in at every state of its travel. The masks or cartridges it holds stay
inside its payload zones.

## Column axes

| Column | Plan axis (x, y) | What | Latch slide |
|---|---|---|---|
| A | (67.5, 103.69) | library column on U (the old L2) | +-10 in y |
| B | (67.5, 283.69) | library column on U (the old L1) | +-10 in y |
| C | (196.0, 213.69) | fresh cartridges, on I | none |
| D | (196.0, 93.69) | spent cartridges, on I | none |
| T1 | (345.0, 283.69) | prep tower on the box lid | +-10 in y |
| T2 | (345.0, 103.69) | prep tower on the box lid | +-10 in y |

Source: `tools/build_mask_stowage.py` Layout(), as the merged check reports list it. The y rows sit 10 mm inside
the head's reach band, so a pick can slide 10 mm either way (latch test, issue 226).

## Faces and travels

| Quantity | Value | Source |
|---|---|---|
| S0, the library's placement surface | 344.0 | L-E study, `build_belt_elevator.py` S0 |
| Library pick and place face | 344.328 = S0 - bare pitch + combo pitch | L-E |
| Library ceiling (hardware outside the stacks) | 337.0 | L-E: S0 - 7 |
| C pick face | 350.0 | #233 |
| C tube rim | 344.238 | one pitch and 1 mm under the pick |
| D eject face | 355.0 | #233 |
| D landing top and tube rim | 339.5 | #272 lane cart-d |
| Released cartridge's bottom over D | 350.238; it falls 15.5 to 334.738, and clears the landed cartridge's top (339.5) by 10.74 | #272 |
| Tower seat | 315.529 (20 above the top panel at 295.529) | `build_mask_stowage.py` |
| Tower pick face | 320.991, bare or armed | `build_mask_stowage.py` |
| Library pads | 118.123 to 344.0; pad A + pad B = 462.123 | revision C (#300) |
| U travel (pad A) | 225.877 = 44 bare pitches | derived |
| C pad | 149.996 to 345.238 | revision C (#300) |
| D pad | 139.496 to 334.738; pad C + pad D = 484.734 | revision C (#300) |
| I travel (pad C) | 195.242 = 41 cartridge pitches | derived |
| Library | 44 masks; the host fills at most 42 in all, nA + nB (`LibFillMax`) | revision C (#300, layout D1); the fill limit revision N (#494) |
| C | 42 cartridges when full; D takes all 42 | revision C (#300, layout D1) |
| Largest device | 32 layers | `build_mask_stowage.py` DeviceLayers |

## Mask and cartridge

Read from `tools/build_filter_cartridge.py`, lobe hold variant, by building it. The generator rebuilds it on every
run and fails if a value drifts by more than 0.001.

| Quantity | Value | Where in `build_filter_cartridge.py` |
|---|---|---|
| Combo pitch (mask bottom to ring face, bare or armed) | 5.462 | levels RingFace |
| Cartridge pitch (bottom to plate face) | 4.762 | levels StackPitch |
| Bare mask pitch (one bare mask on another) | 5.1336 | top of the balls and ear bosses |
| Mask frame | r 56.0 | FrameOD |
| Ball-lobe ears (60, 180, 300 deg, revision T) | r 66.5 | LobeEarOuterR, EarAngles |
| Label ear | r 51.7 to 72.5, 14.5 wide, at 270 deg; filleted corner at r 72.77 | LabelEarDims(), LabelAngle |
| Cartridge plate (widest part) | r 54.5 | PlateOD |
| Head balls | r 56.5 to 60.5, 1.5 under the ring face | BallR, BallD, BallProtrusion |
| C and D tube bore | r 56.0 = plate r + 1.5 | issue 275; `build_belt_elevator.py` TubeBore |

The pitches are PROVISIONAL: #247 studies a thinner cartridge. A mask can seat at any of three angles (the
coupling is three-fold symmetric), so a mask's footprint is the r 66.5 circle and the label ear at 270, 30 and
150 deg.

## Head envelope and datum

Gripper-B, from the head interface (`docs/head/INTERFACE.md`, #278, merged 2026-11-28; issue #274). The radii are measured from the designer's assembly model, published with the designer's OK (2026-11-28).

- The datum is the pad bottom P, fixed to the head. It is 117.2 below the head top and 390.8 above the table at
  Z0, so machine Z = 390.8 - P.
- The ring floats on the kc1 coupling, in one of two states:
  - raised: ring face R = P + 5.9 (396.7 at Z0);
  - seated: R = P + 3.8 (394.6 at Z0).
- Which state applies at each pick is the Gripper-B designer's open question. Every check here covers both.

| Step | r | Height | Frame | Part | Note |
|---|---|---|---|---|---|
| Ball pairs | 60.5 | -1.5 to 0 | above R | inner | on the ring (#278; `build_filter_cartridge.py`) |
| Ecoflex pad | 40.0 | 0 to R | above P | inner | the datum; fixed to the head, up to the ring face |
| Legs | 74.2 | 0 to 21.9 | above R | outer | on the ring; a full circle. Sectors, information only (#274, #278): three legs at 0, 120 and 240 deg (60, 180 and 300 in Gripper-B's CAD frame, revision T), about +-8 deg wide, reach r 74.2; elsewhere the ring reaches r 65.3 |
| Body and racks (extended) | 87.7 | 25.7 to 67.2 | above P | outer | fixed to the head |
| Carriages | 60.1 | 67.2 to 117.2 | above P | outer | fixed to the head, to the head top |
| Z carriage | 50.0 | 117.2 to z 560 | above P | outer | `build_mask_stowage.py` HeadMastR, MastTop: ASSUMED. #278's placeholder ends at P + 169.2; this one is taller, so more conservative |

The tiers are the head interface's final checked envelope (#278, which the head lead owns). The radii are measured
from the designer's assembly model, published with the designer's OK (2026-11-28).

How the checks place the ring (section 4):

- The check that passes or fails is the ring-floor union (offline): #278's union of both ring states, with the
  ring floor below. Head-fixed parts (pad, body, carriages, mast) take the union everywhere: the pad P to P + 5.9,
  with P at its lowest at a work pose, W - 5.9.
- Ring floor: at a work pose over A, B, C, T1 or T2 the ring rests on the worked item, so its face cannot go below
  the work face W. The item carries the ring. Every ring-borne part (balls, legs) takes R = max(P + 3.8, W) seated
  and R = max(P + 5.9, W) raised, over the worked item only. At P = W - 5.9 a seated ring would sit at W - 2.1,
  inside the item, so the item lifts it to W.
- At the D eject the held cartridge hangs in air, 15.5 over the landing, so nothing lifts the ring: the union holds
  there, and the carried cartridge rides on the ring.
- On approaches and transits nothing supports the ring, and the union holds unchanged: R from P + 3.8 to P + 5.9.
- The seated and raised states, and #278's literal union with no floor, are reported as information.
- The firmware move gate (#274) checks only its own obstacle zones and does not model the storage stacks: they are
  pick targets, and the pick program owns their approach. #278's 86 cases show the move gate leaves every storage
  pose open. Neither the 1.34 mm literal-union ball hit at C nor the 0.44 crossing-plane margin is a move gate
  number; both are pick-program clearances, checked offline here.

Margins (head grown by 2 mm, so each is on top of the 2 mm), seated / raised / ring-floor union (offline) / literal
union:

| Volume | Seated | Raised | Ring-floor union (offline) | Literal union |
|---|---|---|---|---|
| Work, outer, C | 2.26 | 2.26 | 2.26 | 0.16 |
| Work, outer, A | 2.33 | 2.33 | 2.33 | 0.23 |
| Work, outer, B | 5.33 | 5.33 | 5.33 | 3.23 |
| Work, outer, D | 3.00 | 3.00 | 0.90 (no floor at D) | 0.90 |
| Work, outer, T1 | 1.61 | 1.61 | 1.61 | 1.36 |
| Work, outer, T2 | 0.80 | 0.80 | 0.80 | 0.80 |
| Crossing plane | 0.44 | 1.61 | 0.44 | 0.44 |
| Work, inner, C (balls, outside C's column) | 0.76 | 0.76 | 0.76 | hits `CartridgeTower` (1.34 into it) |

- The ring-floor union's tightest margin is 0.44 on the crossing plane, against `Payload_C`. Then 0.76 for C's balls
  (grown bottom 346.5 over the keep-in's 345.738), 0.80 at T2, 0.90 at D (against `Payload_C`) and 1.61 at T1.
- The inner volumes are measured to their own owner's keep-in outside their column only, against that keep-in with
  the column cut away; the checks confirm that the cut adds up.
- The literal union passes the legs 2.1 under the ring face over the worked item. That gives 0.16 at C and 0.23 at
  A, and it puts C's balls into `CartridgeTower`.
- Keep-in allowances behind the margins at C and A. Both keep-ins are kept as they are:
  - At C the limit is the `CartridgeTower` keep-in over C's column, top 345.738 (CRim + 1.5). That is 0.5 above
    the real pad arm C at its highest (345.238). Measured to the pad arm, C's margins are 0.5 larger
    (2.76 seated, as #274 gives).
  - At A the limit is D's column in `CartridgeTower`, top 340.0 (DLandTop + 0.5), 0.5 above D's real tube rim
    (339.5). #274 measures A against A's own pad arm (338.866), which gives 3.46. Against D's real rim the
    ring-floor union's margin would be 2.83.

Finer measured profile (#274), **informative, not checked**. The checks use the tiers above only.

| Band | r | Height | Frame |
|---|---|---|---|
| pad | 40.0 | 0 to 2.3 | above P |
| legs | 74.2 | 0 to 24 | above R: they ride on the ring (P + 3.8 to 27.8 seated, P + 5.9 to 29.9 raised) |
| racks, retracted | 83.7 | 28.8 to 53.8 | above P |
| body | 86.9 | 53.8 to 67.2 | above P |
| top | 60.0 | 67.2 to 117.2 | above P |

The checks grow the head by 2 mm, radially and downward. A keep-in that touches `HeadSwept` keeps 2 mm to the
real head.

The inner steps (balls and pad) and the carried item act on the stack being worked. At a stack K they may share
volume with K's owner only inside K's column: K's footprint, grown by 2 mm and swept over its latch slide. The
pad is Ecoflex, so the swept volume ends it at the worked item's bottom. The pad contacts are listed below. The
item resting on its stack at a work face is not grown downward there.

### Pad contacts (checks section 5)

The pad (r 40) against what lies under it, at every pose, in both ring states:

| Pose | Raised: pad bottom, nearest, gap | Seated: pad bottom, nearest, gap |
|---|---|---|
| A, B: top bare mask, a mask under it | 338.428, stencil, -0.94 | 340.528, stencil, +1.16 |
| A, B: the last mask, on the library pad | 338.428, stencil, -0.94 | 340.528, stencil, +1.16 |
| T1, T2: bare mask on the seat | 315.091, stencil, -0.94 | 317.191, stencil, +1.16 |
| T1, T2: armed mask on the seat | 315.091, cartridge body, -5.14 (also on the filter, the CNT film and the stencil) | 317.191, cartridge body, -3.04 |
| C: top cartridge, a cartridge under it | 344.100, cartridge body, -5.14 (also on the filter and the CNT film) | 346.200, cartridge body, -3.04 |
| C: the last cartridge, on pad C | 344.100, cartridge body, -5.14 (also on the filter and the CNT film) | 346.200, cartridge body, -3.04 |
| D: the held spent cartridge | 349.100, cartridge body, -5.14 (also on the filter and the CNT film) | 351.200, cartridge body, -3.04 |

- In the raised state the pad hangs 0.44 under a mask's bottom. It presses the stencil (0.5 thick at its rim)
  0.94 mm at every mask pick, and reaches the filter and the CNT film of a cartridge.
- In the seated state it clears a bare mask's stencil by 1.16.
- At D the held cartridge hangs in air, so nothing lifts the ring: the seated row applies unless the coupling
  holds the ring raised.
- The last item changes nothing. The library pad is a ring (r 47 to 58), outside the pad's r 40, so the pad never
  reaches it. At C the pad lands on the cartridge body before it reaches pad C. At D the landing is 9.6 below the
  held cartridge.
- The cartridge body's bore is r 39.0, smaller than the pad's r 40. So at every cartridge and armed-mask pose,
  in both states, the pad lands on the body's top rim, 0.762 under the ring face. It compresses 3.04 mm seated
  and 5.14 mm raised.
- These are interface conflicts, open with the head lead (#274) and the Gripper-B designer:

1. Bare mask picks in the raised state press the stencil 0.94 mm.
2. The pad (r 40) against the cartridge bore (r 39.0) puts the pad on the body's rim and, raised, onto the filter.
   It closes with #281: bore r 41 (`SleeveID` 82 in `tools/build_filter_cartridge.py`), 1 mm radial clearance to
   the pad, which stays at r 40 (owner, 2026-11-28). It leaves the proven FilterSandwich_v20260909 bore of 78. The
   checks hold the bore to a minimum of r 40.5 (pad r 40 + 0.5); until #281 lands, the bore r 39.0 is a known
   warning.
   - #281 must also move the body's roof notches. `RoofNotchR` is 40.0 to 44.2, and the r 41 bore cuts them.
     `build_filter_cartridge.py` asks for 0.8 of wall to the bore and 1.0 to the plate's ID (r 46), so the notches
     fit only from r 41.8 to about r 44.46.
   - The 1 mm clearance is under the interface's HeadMargin of 2, and the head's XY position is UNMEASURED.
   - Until #281: cartridge and armed-mask picks with Gripper-B are not allowed; the pad would land 3.04 mm on the
     body rim even seated (operating rule 3; storage lead, 2026-11-28).
3. With the bore at r 41, the pad passes the bore. Raised, it then presses the filter 1.52 mm at every cartridge
   and armed-mask pose; seated, it clears the filter by 0.58. This one stays open.

Interim operating rules: for 1 and 3, every pick and place, bare masks, armed masks and cartridges, in the seated
state only; seated means the head stops at ring contact, P = W - 3.8. For 2, no cartridge or armed-mask pick with
Gripper-B until #281 lands.

Rejected: a central relief in the tower seat (r 42, 1.94 deep). At a tower the raised pad bottom is 0.44 below the
seat top; the seated one is 1.66 above it. But the mask's stencil lies on the seat over the relief, so the pad
reaches the stencil first, and a relief would only let the stencil bow.

## Moves and transit plane

Storage moves go straight down at a stack and straight across at one transit plane. The plane serves every
storage move, A to B and back included (storage lead, 2026-11-28):

| | Ring face, raised | Pad bottom | Ring face, seated | Machine Z |
|---|---|---|---|---|
| Transit plane | 360.0 | 354.1 | 357.9 | 36.7 |

- **Why 360:** it clears StorageCeiling 350 with an armed mask under the ring in either state. The lowest head
  point is the seated mask's bottom, 352.44 (350.44 grown). The legs stay 7.9 over C's top cartridge (5.9
  grown), so no move depends on a plan gap to C's column. #274 takes this one number.
- **354 is dropped:** the A to B transit at 354 relied on a 1.5 mm plan gap to C's column.
- **377 is dropped:** it came from `build_mask_stowage.py`'s lead-screw top (365), which S3 does not have.
- **Lowest face that passes** (information): 359.56 raised, for an armed mask under a seated ring over C's top, grown.
  Under the earlier ring-face model the values were 352.0 for A to B and 357.46 for the crossing.

StorageCeiling is 350.0 (INTERFACE): no storage hardware or payload in the strip rises above it. C's top plate face
is the highest item. The generator checks it against the head's lowest point on the plane in both ring states.

What the single plane costs:

- Each descent or ascent at A or B grows from 354.0 - 344.328 = 9.672 mm to 15.672 mm.
- A triangular Z move of d takes 2 sqrt(d / a). At Z's 100 mm/s^2 (docs/firmware/REFERENCE.md, Configuration.h) that is 0.622 s
  against 0.792 s one way. The peak is 39.6 mm/s, under Z's 50.
- That is 0.340 s more per descent and ascent. A pile move is a pick at one column and a place at the other, so it
  costs 0.679 s more.
- The #233 search planner gives at most 31 pile moves per layer and, for its worst recipe, a mean of 10.9.
- So a layer takes 21.1 s more at worst and 7.4 s more on the mean, against a 475 s window.
- The window comes from the 2026-11-20 storage study brief, section 2 (storage lead). `idle()` does not read serial
  commands during `M750` (docs/firmware/BENCH_FINDINGS.md), so nothing moves during the spin. That leaves the 480 s cure,
  less 5 s for the step in flight at UV-off.
- `build_mask_stowage.py`'s `SpinCureSeconds` (530, spin plus cure) is wrong for this purpose.

Every storage pose in three ways. The ring face at the item is the coupling height; the pad bottom and machine Z
follow from the ring state:

| Stack | Ring face at the item | Raised: pad bottom, Z | Seated: pad bottom, Z |
|---|---|---|---|
| A, B | 344.328 | 338.428, 52.37 | 340.528, 50.27 |
| C | 350.000 | 344.100, 46.70 | 346.200, 44.60 |
| D | 355.000 | 349.100, 41.70 | 351.200, 39.60 |
| T1, T2 | 320.991 | 315.091, 75.71 | 317.191, 73.61 |

Every storage pose is at machine Z 75.71 or less. The storage towers need no change to the legacy Z limit;
Gripper-B's own Z limit is still #222's. The tower floor zones are #274's. `HeadSwept` covers:

- each descent from the transit plane to a work face, with the latch slide;
- the crossing plane over the reach band (head axis x 0 to 345) from 360 up.

West of x 0 (machine X under 350), Y reaches only 150 (docs/firmware/REFERENCE.md), and that route is the head lead's.

## State rules

Some keep-ins are clear of the head only in some states. The towers' controller keeps these rules:

1. While the head is at library column K's work pose, pad K is at or below S0 - bare pitch, 338.866. A pick
   from K leaves at least one mask in K. A place onto K first sets K's top to that height, because pad A plus
   pad B is constant. So the rule holds for every library move. Above it, the pad and its riser rise into
   `LibraryPadRise`, which the head's outer steps at K may share. The generator checks the belt model against
   this rule.
2. While the head is over a payload zone, the payload's top is at or below the zone's top: S0 (344.0) for A and
   B, 350.0 for C, 339.5 for D, 320.991 for T1 and T2.

## Keep-ins

Each keep-in is a union of boxes, cylinders and bars, less the keep-ins it names as cuts. The module lists every
primitive with its reason. The boxes were drawn around `build_belt_elevator.py`'s parts over 13 states of each
tower, with about 1 mm or more of margin where the neighbors allow it.

| Keep-in | What it holds | Bounds | Cut by |
|---|---|---|---|
| `LibraryTower` | columns A and B, r 80 from z 74 to the 337 ceiling, cut at x 136.5; the spider legs; `LibrarySpine` between A and B (spine, fin, rails, carriages, loop, idler, head plate, shaft and pillow block); the worm stage; the StorageTie and the head plate's arm (revision B; revision C: the columns from z 74, the spider legs, the carriages' sweep below z 30) | x 1 to 234.45, y 23.7 to 363.7, z 0 to 337 | both cable routes |
| `LibraryPadRise` | the pads and risers of A and B above the ceiling, to S0 | r 80 about A and B, x up to 136.5, z 337 to 344 | none; state rule 1 |
| `CartridgeTower` | columns C and D, r 58.5 from the table to 345.74 (C) and 340 (D), cut at x 253.5; `CartridgeSpine` (spine, saddle, base, carriages, idlers, idler head); `CartridgeDrive` (the turned worm stage under the tubes) (revision B) | x 137.5 to 253.5, y 35.2 to 272.2, z 0 to 346.5 | both cable routes, `LibraryTower` |
| `PrepTowers` | the two tower stands: foot, post, seat | 122 x 122 about each tower axis, z 295.529 to 315.529 | none |
| `CameraKeepIn` | PLACEHOLDER for the #240 camera, behind the towers, off the driver vents | x 300 to 390, y 385 to 455, z 300.529 to 450 | none |
| `MotorCableRoute` | the U and I motor cables to ULM, their tie bases and the riser tie post (revision C) | x 1 to 257.525, y 100 to 457.8, z 0 to 215 | none |
| `SensorCableRoute` | the beam cables to UL and their tie bases (revision B; revision C: the library band) | x 91 to 257.525, y 121 to 215, z 0 to 346 | none |
| `StowPoint` | the stow post and hook for the strip-side connector halves (revision B; not to be built, #390 removes it) | x 139 to 173, y 395 to 415, z 0 to 214 (17 west, revision G, model only) | none |
| `LibraryBeams` | the beam ends on the library tower: both ends of LibraryA and LibraryB and the emitters of CB1 and CB2, with their mounts and leads (revision D) | x 3.73 to 153.17, y 136.59 to 264.31, z 332.7 to 347.9 | both cable routes |
| `CartridgeBeams` | the receivers of CB1 and CB2 on their saddles on C's tube, with their leads (revision D) | x 210.13 to 257.52, y 140.15 to 296.0, z 337.0 to 347.9 | both cable routes |

Every strip keep-in is clipped 1 mm inside the strip's edges. Columns A and B at r 80 about x 67.5 would reach
x -12.5; clipped, they stop at x 1.0. Nothing of today's library hardware stands past x 1.0 except the reference
cage top ring, which the belt model must change (see the mismatch report). The library cage's top ring is three
segments inside r 66 (S3 brief, 2.39 mm to D).

The column boundary at x 136.5 lies between library stack zone A (x 134.0) and D's tube (x 138.0). The library
tower's columns start at z 74 (revision C), where the pad arms reach at the lowest pads, beside and over the
library worm stage (it ends at z 95). The library worm motor sits inside D's column circle below D's tube.

The C and D tubes' supports are not designed yet. They stand inside `CartridgeTower`'s columns, clear of the
cable routes' cuts.

Payload zones: A and B are the mask footprint from 118.123 to 344.0. C is the plate circle from 149.996 to 350.0,
and D from 139.496 to 339.5. T1 and T2 are the mask footprint from 315.529 to 320.991.

## Cable routes, entries and pigtails

Source: the control box interface, #276 (CONFIRMED by the control box lead, 2026-11-28), from
`tools/draw_wiring.py` CableEntries, GrommetAt() and PanelWindow(). The grommets are 50 mm holes halfway up their
panel's window. Box u runs from the box's front face to the back, so strip y = 3.175 + u. The upper side panels'
window runs from z 109.18 to 259.4, so v 96.7 is z 184.29.

| Entry | Wall | Strip y | z | Storage cables |
|---|---|---|---|---|
| UL | upper left | 185.2 | 184.3 | the storage beam cables only (4 at most); the 5 gantry field cables leave through UB (#277) |
| ULM | upper left | 393.2 | 184.3 | the worm-stage motor cables U and I only |
| UR | upper right | 123.2 | 184.3 | none (the 6 gantry and syringe block motor cables and the gantry PE trunk; the status tower leaves through UB, #277) |

The motor cables end in an inline GX16-5 connector (pin 5 the shield drain) on a pigtail of about 300 mm from ULM, parked in P-ULM, so the
box lifts out unplugged. The beam cables plug into terminal blocks inside the box (P-UL below). Each cable stays inside its tower's keep-in until
it reaches its route. The routes are drawn here from #276's rules and are pending that lead's review:

| Route | Piece | Box | For |
|---|---|---|---|
| `MotorCableRoute` | U drop and band (revision C) | x 175 to 189, y 100 to 114.5, z 30 to 97; then x 32 to 189, y 100 to 112, z 0 to 30 | the U motor cable, from the library worm motor's south face, west under D's column and column A, south of the worm stage's 608 carrier (y 118); tie bases at x 182 and 105 |
| `MotorCableRoute` | left-edge duct | x 2 to 32, y 100 to 419, z 0 to 30 (cut by bar L and the library sole, revision G) | the U motor cable, clear of the spider legs (x >= 34); revision G: beside bar L's +x face at x 26.5, tied to T-slot mounts in its side slot at y 106, 196, 286, 376 and 432 |
| `MotorCableRoute` | back channel | x 0 to 257.525, y 419 to 457.8, z 0 to 30 | the U motor cable, east to the ULM riser |
| `MotorCableRoute` | ULM riser | x 238 to 257.525 below z 37.954, x 238 to 256.5 above, y 365.9 to 457.8, z 0 to 215 | up the wall to ULM |
| `MotorCableRoute` | I motor cable (revision C, `IMotorRoute`) | x 218 to 244, y 222.95 to 227.45, z 52 to 94; x 240 to 244, y 222.95 to 227.45, z 0 to 52; x 236 to 257.525, y 227.45 to 365.9, z 0 to 30 | from the cartridge worm motor's +y face (under C's tube, which starts at z 140), along that face at the motor's height, down just past the motor's +x side to a tie base on the table, and north on the table to the ULM riser; the pieces lie in C's column keep-in, which the route cuts, as far as y 236; tie bases at y 234, 300, 360 and 372, then the riser tie post |
| `MotorCableRoute` | riser tie post (revision C) | x 239 to 251, y 381 to 405, z 0 to 200 (inside the ULM riser) | both motor cables tied at z 15, 100 and 185 on their way up to ULM |
| `SensorCableRoute` | library band (revision C) | x 91 to 130, y 181.5 to 197, z 6.35 to 27 (on the library base plate); x 130 to 194.5, same y, z 0 to 27; x 180 to 194.5, y 197 to 215, z 0 to 28; x 180 to 250, y 203 to 215, z 0 to 28 | the library beams, inside the library spine tube from its top (through the head plate), out of a channel in its solid foot through the +x face (x 91, y 186 to 196, z 12 to 24), between the two carriages' blocks, east under the 30T drive (its flanges' bottom z 27.5), north of carriage A's bias bar and south of the pillow block, then north and east under the cartridge worm motor, north of its housing (y 201.45); tie bases at x 110 (on the base plate), 160, (187, 199), 220 and 250 |
| `SensorCableRoute` | floor connector | x 250 to 257.525, y 188 to 215, z 0 to 30 | the band's east end to C's riser |
| `SensorCableRoute` | beam plug stow (revision B) | x 240 to 257.525, y 197 to 212, z 0 to 30 | at a lift-out the library and C beam cables' plugs lie flat here, tied to the tie point (two holes) in the C-side base post |
| `SensorCableRoute` | C's riser (revision B) | x 250 to 256.5, y 177 to 188, z 0 to 346 | C's beams and the library beams up C's tube wall into UL, D's cable down it; at most two 5 mm cables side by side at any height (each leaves into UL's 50 mm tall hole at its own height); 1.0 mm off carriage C's plate, 1.3 mm off C's column (both tight); revision C: tied at z 45 to the cartridge base post (two new holes) and with standoff clips on C's tube at z 142, 230 and 320, at most 97 apart |
| `SensorCableRoute` | D's cable (revision B) | x 248 to 254.5, y 121 to 177, z 341.5 to 346 | from beside D's rim over the cartridge idler head (tied to its top) to the top of C's riser; 0.75 mm to the idlers' flanges, 2.2 mm to the head's work volume at D, 0.8 mm to T2's swept body, under the grown ball pairs at a C pick (346.5) |

The routes cut the floor under C's column (the library band and the floor connector): the C and D tube supports
stand clear of them.

Before revision B the two routes were 6 mm apart where the U motor band (y 162 to 170) passed beam A's drop (x 80
to 96, from y 176), and at least 42 mm apart elsewhere. Revision B takes beam A's drop away: the library beams run
inside the library spine tube. Revision B also moves the I motor cable to the floor (C's tube starts at z 140, so
the earlier route at z 52 to 94 had nothing to tie to over 129 mm). Taken anywhere in its route boxes, it comes within
42 mm of the library band for 114 mm (motor face run 36, drop 52, floor run 27), under the 150 mm limit, and no closer
than 10.5 mm (its drop, 10.5 north of the band), over the 6 mm minimum (`CloseRouteMin`, control box lead, #277; checks
section 6). It crosses no sensor route. The 42 / 150 / 6 mm rule is the control box lead's judgment, not a standard; the
bench step in #282 (the I motor at its maximum feed and acceleration while `M119` is polled, beams A and B on pins 57
and 58 and B1 and B2 on 15 and 47 unchanged) is the real test, with a rigid tie rail at x <= 253.5 as the fallback. #276 asks for 50 where possible. Beside the library worm stage it is not
possible:

- the U motor sits about 30 mm in y from UL's hole line;
- the spider post blocks the floor south of the worm stage;
- the cartridge shaft and carriage C block a route north along x 196;
- beam A must come down from column A, whose keep-in ends at y 178 to 183.

The library beam band moved from y 176 to 186 to y 212 to 222 (storage lead, 2026-11-28) to shorten the stretch.

The control box lead accepted the stretch (#276), on these conditions:

- The beam cable is shielded over the stretch, with its shield drained at the box end only, to a PE terminal
  (USLKG 5) at the field rail's end by UL. Never drain it to 0V-S or to the shield bar.
- The U motor cable is shielded and drained at its driver.
- No 90 deg crossing.
- The stretch where the routes are under 42 mm apart is under 150 mm long.

The generator measures that stretch along the U motor cable's path. It is 42 mm in revision B on the cable's centreline (98 mm before), and 60 mm with the cable anywhere in its route's boxes (nearest 35.1 mm), the method the control box lead applies;
under the limit: the U motor band beside the library spine's foot exit. The beam cable's shield runs over the exit and the
band beside it.

Pins 57 and 58 are U's limit inputs. If `M119` or a U home shows a false trigger, this stretch is the first
suspect.

### Connector parks and hand paths

The motor cables through ULM end in a mated inline connector, so that the box lifts out unplugged (#276). Before
the box slides out, the unplugged box-side ends go back inside through ULM (the control box lead's lift-out
procedure). A mated GX16-5 is about 22 across by 60 long (ASSUMED). A park needs a hand path with a 100 x 100 mm hand-and-forearm section (ASSUMED, not from a standard):

- from the strip's open front; or
- from above, with the gantry parked clear and the towers off (a lift-out service step).

The strip's front is not open in practice. At the front edge, up to the 337 tower ceiling, the towers' front drive
zones leave only x 1 to 74 and x 236 to 258 free (checks: the hand path probes). So both parks have to be reached
from above.

| Park | Holds | Box | Hand path (from above) | Gaps |
|---|---|---|---|---|
| P-ULM (`MotorConnectorPark`, adopted) | 2 mated GX16-5, the U and I worm motors | x 160 to 257.525, y 380 to 440, z 215 to 245, on top of the ULM riser | x 156 to 256, y 340 to 440, from z 500 down to 215 | farthest corner within the 300 mm pigtail (checks section 6); the hand path keeps 1.5 mm to `LibraryTower` and clears every belt-model part at every state (carriage B stays at x <= 153.5, carriage C at y <= 318.7) |
| P-UL | the three library beam cables | inside the box; no strip volume (#276) | from inside the box, top panel off | their plugs (about 10 x 15 mm) pass UL's grommet slit |

P-UL is inside the box (control box lead, #276):

- The library beam cables land on pluggable terminal blocks at the field rail's end behind UL.
- At a lift-out the top panel comes off with the towers and the camera, the plugs are unplugged inside, and the
  cables are drawn out through UL into the strip.
- The strip-side beam cables carry no inline connector at the box, and the UL riser has no parking volume.

P-UL had no place in the strip: near UL the only floor room, between C and D, holds one connector, and the
back-right pocket would have needed about 650 mm pigtails.

Only UL and ULM may open into the strip (#276). Since #277 they are the only grommets on the box's left wall: the
operator panel feeds leave by the front grommet LF, the ODrive feeds by the back grommet LB, and the gantry field
cables by the back grommet UB. The checks fail any other grommet on that wall.

Findings (storage lead, 2026-11-28):

- The strip's front is closed in practice (the free runs above). Operator loading and service in the strip is from
  above, with the towers off where needed.
- No gantry cable path fits through the storage strip. A band stacked on the beam channel was rejected; the gantry
  cables route outside the strip (control box lead).

The box slides out forward with its left panel's screw heads at strip x 258.525. Every strip keep-in ends by x
257.525, 1 mm inside that line. Revision B adds the control box lead's LiftMargin rule: inside the band the raised box
sweeps (z 37.954 to 325.529), rigid parts stay at x <= 253.5 and routes and clipped cables at x <= 256.5, tied flat
to a rigid part at least every 100 mm, with no free loops and no clip heads or tie tails toward the box (`RouteRule`,
checks section 6). The motor connector park is the operating volume; at a lift-out its strip-side halves hang on the
stow point (`StowPoint`), x <= 253.5. The belt model's parts end by x 253.5 in the band and by x 255.75 (the idler
head's PE lug, above the band) everywhere (checked).

## Axes and pins

The belt drive gives 1.2 mm per motor turn (revision C; revision B: 2.4 with a 60T): a 17HS08 into a 50:1 worm,
with a GT2 30T pulley on the common shaft. Both tower TB6600s run at 1/4 step (800 steps per turn; owner decision
2026-12-05 in #393, revision E), so 666.667 steps per mm. The other axes stay at 1/8 step. The firmware (#393)
sets 666.667 steps per mm on both and caps U and I at 20 mm/s (`MaxTowerFeed`): at 23.8 mm/s the worm slides at KHK's
limit for a dry PG wheel, 1.0 m/s. Before #393 Configuration.h gave the A (I) axis 33 mm/s. At 20 mm/s a tower steps
at 13.3 kHz. 1/8 step would
need 26.7 kHz, over the Mega's stepper ISR budget of about 23.3 kHz with U enabled. The tower drivers' 1/4 step
setting goes on the wiring sheets through the control box lead.

| Axis | Drives | Pins and driver (CONFIRMED, #276) | Steps per item |
|---|---|---|---|
| U (new) | A up and B down by the same amount; +U raises A (INTERFACE) | STEP 37, DIR 41, ENABLE 49; U_MAX 57 (beam A), U_MIN 58 (beam B); eighth TB6600 on fuse F2-12, 0.5 A (owner decision 2026-11-28, revision C) | 3422.4 per bare mask |
| I (G-code letter A) | C up and D down by the same amount; A- raises C, as the filter feeder's jog does today (UNCONFIRMED for the belt drive) | STEP 2, DIR 9, ENABLE 12; C's beam B1 on 15, today's I endstop pin; driver A on F2-5, 0.5 A, as U's | 3174.7 per cartridge (1523.84 at the old 320 per mm); 666.667 per mm in the firmware since #393 |

Homes (revision E, #396): `G28 U` on beam A and `G28 A` on CB1, each followed by the count-setting M-code
(`HomeU`, `HomeI`, counts 0 to 43 and 1 to 41), never `G92`; soft endstops on for both; neither axis homes in a bare `G28`. The home frame
section of revision E has the rule.

Beams (CONFIRMED, #276): library A on 57 (U_MAX), library B on 58 (U_MIN), C's B1 on 15 and B2 on 47, D's
optional beam on 59. Where each sits, and what it detects: revision D above (`BeamPlaces`). D's beam is not placed.

Beam wiring rule (CONFIRMED, #276; supply changed by the control box lead on 2026-12-05, #387):

- Supply: 5 V from the Mega's 5V pin through a 0.2 A PTC, live through the motor-bus E-stop (the Mega runs on the
  Pi's USB). FB1 F1-1 (24 V) no longer feeds the beams; the box side follows in the control box lead's issue.
- Outputs: NPN open collector only, with the Mega's internal pull-up plus 4.7 k to the Mega's 5 V. Never PNP or
  push-pull.
- Return: the beam's 0 V returns to 0V-S.
- Poles: three per beam at P-UL (5 V, 0 V, output). Each emitter takes its 5 V and 0 V off a beam cable at the
  column: LibraryA's and LibraryB's off their own; CB1's and CB2's off LibraryA's (control box lead, 2026-12-05).
- Sense: beam broken = triggered, for every beam. A dark emitter reads triggered: in a move toward the beam it
  stops the axis, but a home that starts on a dark beam ends at once in the wrong place, so every home and stack
  reference starts from the beam seen clear. A cut or unplugged receiver cable reads untriggered, as an open NO
  switch does today. Unplugging LibraryA's cable leaves pin 57 clear (its receiver is off) and darkens CB1's and
  CB2's emitters (they read triggered); CB1 == CB2 cannot catch that common feed, the start-from-clear rule does.

## Box lid and prep tower mounts

**Rule** (ADR-0015, #276; lift revised by #350): during a lift-out the box rises 25 under the front middle member
(underside z 335). That leaves 9.47 mm over the top panel's M5 heads (z 300.529, on the feet).
Anything taller on the lid:

- comes off by hand;
- stands on hard points;
- covers none of the top panel's driver vents.

The prep towers (armed pick at 321.0) and the camera keep-in (to 450) are taller, so both follow the rule.

The driver vents (`tools/draw_wiring.py` TopVents(), ADR-0022) are 24 slots at x 425.2 to 513.2, y 35.2 to 293.2
in this frame. The generator checks every lid keep-in against them: the tower stands clear them by 19.2 mm, the
armed masks by 13.7 mm and the camera keep-in by 100 mm.

**Lid cross member** (#276): one HFS5-2040 standing on edge in the lid ring.

- It runs front to back along box x, 20 wide and 40 deep, its top flush with the lid ring's top (box z 279.4,
  z 292.354 here on the feet, under the top panel).
- It is end-tapped M5 into the front and back ring members, with no corner brackets, and lifts off with the lid
  module.
- It is centered under the towers, which stay at strip x 345.0: box y 78.3, band 68.3 to 88.3 (strip x 335 to 355),
  y 23.2 to 440.2 (box x 20 to 437), confirmed (#276). #276 first gave box y 86.5, which is strip x 353.2.
- It is a reference solid in the envelope STEP (`LidCrossMemberRef`).

**Hard points** (#276): knurled M5 thumb screws into roll-in T-nuts in the member's top slot, through the foot and
the top panel. They hold a tower down against the latch pull only, and a tower comes off by hand. Each tower's foot
bears on the panel over the member's 20 mm top face.

| What | Foot | Thumb screws (on the member's centreline, x 345) |
|---|---|---|
| T1 | x 290 to 400, y 228.69 to 338.69 | y 243.69 and 323.69 (tower axis +-40; box x 240.5 and 320.5) |
| T2 | x 290 to 400, y 48.69 to 158.69 | y 63.69 and 143.69 (box x 60.5 and 140.5) |
| Camera mount (PLACEHOLDER) | inside `CameraKeepIn` | y 395 and 423.2 (box x 391.8 and 420; the back one 17 mm from the back ring member) |

**Design load per tower** (storage lead and head lead, 2026-11-28):

| Case | Load | Basis |
|---|---|---|
| Normal | 3 N down | stand and armed mask, the 0.27 kg upper bound below |
| Fault | 1530 N down, PROVISIONAL (3 N m, eta 0.4, 5 mm lead) | Z (a NEMA 23 on a TB6600, owner) driven into a tower to motor stall: F = 2 pi eta T / p plus Z's moving weight under 30 N. At 3 N m, the top of the NEMA 23 range: 1508 + 30 N. An example NEMA 23 at 1.9 N m gives 980 N. At 3 N m a multi-start trapezoidal screw (eta 0.5 to 0.65) gives about 1900 to 2450 N, and a ball screw (eta about 0.9) about 3400 N |
| Up | the latch-magnet pull only (#226) | a flat seat cannot be hooked |
| Lateral | about 100 N per thumb screw, UNMEASURED | friction of a hand-tight thumb screw in a roll-in T-nut (#276). Above it the tower slides along the member's slot as a mechanical fuse: nothing breaks, but the pick pose is lost |

Open owner measurements: the Z motor's nameplate holding torque, the Z driver's current, and the Z screw's type,
diameter and starts.

The member carries 1530 N at about 68 MPa (#276). Its limit loads (#276):

- A6063-T5: 2480 N at yield, 1650 N with a 1.5 factor;
- A6N01-T5: 4620 N and 3080 N.

The fault load goes down through the foot onto the panel over the member; the thumb screws carry none of it. The
earlier finding that no foot lands on the lid ring is resolved by the member (#276). #274's
firmware floor zone over T1 and T2 refuses commanded moves only, so it does not lower the design load. The control
box lead sized the member for it. The stand itself is not sized for 1530 N, which is an open item:
either it survives the load, or it is a sacrificial part whose failure does not damage the lid.

Mass per tower, an upper bound: the stand is 224 g if printed solid in PETG (1.27 g/cm3, ASSUMED: foot 73, post 2,
seat 90 cm3), with a 16 g G90 ring. An armed mask is about 45 g (its printed parts as PETG; its balls, magnets and
plate as steel). That is 0.27 kg static per tower.

## Operating rules

1. After any crash or any unplanned contact with T1 or T2, re-register both towers before the next run. A tower
   slides along the lid member's slot above about 100 N per thumb screw (UNMEASURED, #276).
2. Every pick and place (bare masks, armed masks and cartridges) in the seated ring state only, until the pad
   conflicts are settled. Seated means the head stops at ring contact: P = W - 3.8.
3. Until #281: cartridge and armed-mask picks with Gripper-B are not allowed; the pad would land 3.04 mm on the
   body rim even seated.
4. While the head works at library column K, pad K is at or below 338.866 (state rule 1).
5. While the head is over a payload zone, the payload's top is at or below the zone's top (state rule 2).
6. While the connectors in P-ULM are unplugged, the head is parked outside y < 382.6 above z 352: P-ULM's hand path
   crosses the head's crossing plane there.
7. At a lift-out the top panel comes off with the towers and the camera. The beam plugs are unplugged inside the box,
   and the beam cables drawn out through UL. The motor connectors in P-ULM are unplugged, and their box-side ends
   go back inside through ULM before the box slides (#276).
8. If `M119` or a U home shows a false trigger on pins 57 or 58, the stretch where the U motor cable runs beside the
   library beam cable is the first suspect.
9. Revision B, at a lift-out: unplug the motor connectors in P-ULM, stow the strip-side halves on the stow point at
   the park's -x side (`StowPoint`), and push the box-side halves back through ULM (#282, control box lead).
10. Revision B, at a lift-out: lay the beam cables' terminal plugs flat in the beam plug stow (floor, x 240 to
    257.525, y 197 to 212, z <= 30) and tie them to the tie point in the C-side base post, never hanging free.
11. After any elevator stall or crash, inspect the worm wheel's teeth (both towers' KHK PG1-50R1), and replace the
    wheel if a tooth shows a step or flank wear (owner decision 2026-11-28, Accept, inspect after stall; #282). With
    revision C's 30T drives the S2 stall is under the wheel's life rating itself, and the rule stays.
12. Revision D, before the first U or I move after any wiring work: read each beam's pin with `M757` (#393: one
    line, `A`, `B`, `C1`, `C2`, 1 = broken).
    Each must read clear, then triggered with a card in its beam. Then unplug LibraryA's cable at P-UL: CB1 and CB2 must read triggered (their emitters hang on
    it) and LibraryA reads clear (its receiver is unplugged). A beam that reads clear while blocked has a cut
    receiver lead or cable: repair it before the axis moves.
13. Revision D: every home on a beam (`G28 U`, and I once its firmware homes on CB1) and every C stack reference
    starts from the beam seen clear: lower the stack (or drive U away) until it reads clear, within one pitch; if it
    never clears, stop (a dark emitter, or LibraryA's cable unplugged). CB1 and CB2 must agree at every check of C's
    stack; if they disagree, stop the cycle. The beams are unmodulated infrared: run them inside the enclosure, out of
    direct sunlight.
14. Revision D (storage lead): LibraryA and LibraryB are single beams, and a cut receiver lead reads clear. Every
    stack seek on a library beam stops at the last trip position plus one pitch plus 1 mm, and a seek that reaches that
    bound without a trip stops the cycle. `G28 U` runs only with the head parked outside both library columns' plan.
    The firmware (#393) limits each tower's approach to one column's stroke, not Marlin's 1.5 x travel, and its
    lowering to rule 16's bound.
15. Revision E (#396, the storage lead's answer to #393): the native frame is the pad frame, and the soft endstops
    stay on for U and I. After `G28 U` the host sends nA, and after `G28 A` it sends nC. The RMR count-setting M-code
    (never `G92`) then sets u = `HomeU(nA)` or i = `HomeI(nC)`. It refuses unless that axis homed since the last reset
    or motor-power loss and has not moved since. It refuses nA outside 0 to 43 and nC outside 1 to 41, since a home
    needs a free slot. nA = 0 sets u = `EmptyTripU`. The host's own counts afterwards go up to its fill limits: 42
    masks in all, nA + nB (`LibFillMax`, revision N), and 41 cartridges in C (`CartFillMax`, revision L).
16. Revision E: rule 13's "seen clear" means clear over a continuous lowering of at least `ClearRun`. A shorter clear
    reading is a gap between items, and the lowering goes on. Every home and stack reference starts that way.
    `G28 U` and `G28 A` do this lowering themselves (#393), since a tower that is not referenced refuses every
    `G0`/`G1`. The firmware bounds it at `TripBelowPick` + `BeamHalfBand` + `ClearRun` + 1.0 (U 6.35, A 6.15, storage
    lead 2026-12-07), which holds because a stack top never stands above its pick face; a lowering that reaches the
    bound without a clear run refuses the home (a dark emitter, or a stack above its pick face: check `M757`, recount).
17. Revision E: the host keeps nA, nB, nC and nD across resets (the worm stages are self-locking). After a hand load
    the operator enters the counts. Before trusting a count, the host makes a bounded move toward beam B, which must
    trip at u = `BeamBTripU(nB)` within 1.0; otherwise the cycle stops for a recount. Run it only with nA + nB <= 42.
    Never move +U past A's trip to clear B. Revision N (#494, owner 2026-12-09): the host fills the library with at
    most 42 masks (`LibFillMax`), so the check always runs. It catches a wrong sum, not a wrong split, so rule 14
    stays the primary limit.
18. Revision E, a fresh C load: with at least one cartridge in C, run `G28 A` and send nC. Then lower C to its load
    position in the known frame, load by hand up to 41 (`CartFillMax`; revision N corrects 42, a leftover from
    revision L), and enter the new count. No home is needed while the board stays up.
19. Revision N (#494, owner 2026-12-09; was revision E's hand procedure for a full A or a full C after a reset or
    a motor-power loss): no column is full at a home. The host fills the library with at most 42 masks in all
    (`LibFillMax`, nA + nB) and C with at most 41 (`CartFillMax`), so nA <= 42 < 43 (`HomeMax` U) and nC <= 41
    (`HomeMax` I): every `G28 U` and `G28 A` has a free slot. At every home pose within the limit beam B's trip lies
    3.67 or more past u (least with A empty and B at 42; `build_stowage_interface.py` checks it). If a hand load ever
    leaves a column past its limit, lift the extra items off by hand and enter the counts before any home.
20. Revision E: load every mask with its label ear to the front (the owner's rule of 2026-12-04, #240).
    `TripBelowPick` A and B are computed at that seating (the trip offsets in `15-10_Belt_elevator_v04_checks.txt`).
21. Revision E (owner, 2026-12-05, #393): a bare `G28` does not home the towers; `G28 U` and `G28 A` only. The homing
    order when named is Z, lid, Y, B, gripper, X, U, A, then C.
22. After any Z crash at a tower (#441), before the tower moves again: support carriage A by hand or lower it to its
    stop, since a sheared wheel pin frees the shaft and the heavier side runs down. Then check the wheel pin, the shaft
    at the pin (twist, an oval hole), the wheel's teeth, the housing's left wall and rib (the worm's thrust), and the
    15-31 seats (an unbounded Z stall bends the 4.0 ligament over each 608 past yield) and the library sole around its
    carriage hole (1.48 to MIC-6's yield at a crash; #473). The Z
    float over the towers is bounded at 110 N (#446, `TowerLoads` `FloatBoundN`), which every tower member carries
    with a factor of 1.5. An unbounded Z stall (`FaultDownN`) puts about 14.6 N.m on the wheel, past the pin's
    10.7 N.m. A spare wheel and a spare shaft length are kept; `ASSEMBLY.md` has the swap.
23. Any library worm stage service (inspection, pin, wheel) first unloads column A and lifts cage A (rods and rings)
    off as one unit (#441). The upper housing half sits 2.0 under the cage's base ring and needs 9.5 to clear its 626s.
    Revision M (#482): the cage mounts are designed: undo the cage's thumb screw at the fin socket and take the cage
    out: lift it straight up about 336, until its lowest point, the peg's tip, is 1.0 over the front top member (h 421; the check sweeps it there), then carry it out forward over that member through the open F-STO flap, with the gantry parked at Y_MIN (rear), the head moved in X off the library and at Z0, and the X beam's front face behind the cage's back edge + 1.0 (that face's y at Y_MIN is owed: the interface's gantry zone, GantryTallTop, is ASSUMED, and no ParkPosition is set). A freed cage cannot go sideways: the top members, the side 2040s and C's legs box it in; nothing
    is taken apart and nothing screws into the bench (`ASSEMBLY.md`, Library cages). The cartridge housing's +x face is trimmed 1.0 inside the spine, so its halves lift out and leave toward -y with C
    and D run up.
24. Revision M (#482): the library idler's open +x side has a printed cover (15-105) and the cartridge's C-side top
    idler a shield on its -x face (15-106). The D-side top idler and the top span between the two are not guarded (the
    head's D work volume comes down to 332.7 beside it, and C1's beam lead runs 1.9 over the span): keep hands off the
    cartridge tower's top while it runs.
25. Revision R (#502), a hard precondition (storage lead, 2026-12-09): a receiver-side break at the library beams
    (the element's lead, a 0.1 in joint, a PH plug pulled at L-J) reads clear, not broken, and a home on it drives the
    column into its top stop and loads its worm wheel (rule 11's inspection). L-J's library beam wiring is not
    connected to the Mega until #504's firmware is flashed: its emitter-off self-test makes `rmr_towers::home()` refuse
    a home unless every beam reads broken with the emitters off. Until then the library beams stay on #483's wiring,
    or the U tower is not homed. After any plug work at L-J or P-UL, the commissioning check (not the safeguard):
    block each beam by hand in turn and read `M757`: that beam's key (A, B, C1, C2) reads 1 and every other key 0;
    unblock it and all read 0 (a swapped A and B receiver plug fails it).

## Manufacturing rules

The storage lead's rules for every tower part, from #439 (2026-12-08). A builder follows them without asking again.

1. **Edge-tapped holes.** A hole tapped into the edge of a plate is allowed only when all four hold:
   1. each wall beside the hole is at least 1.75 mm;
   2. it is drilled and tapped on the mill in a vise against the part's faces, not by hand;
   3. at S1 and S3 the load is under 10 % of the screw's allowable; at S2 the joint keeps a safety factor of at least
      1.5 against thread strip and against bursting the walls (the radial component, about F tan 30 deg, on the two
      walls over the engaged length), and the joint is on the after-stall inspection list (`ASSEMBLY.md`). (Rewritten
      by the storage lead for #427, 2026-12-08: the rule guards a thin tapped edge against repeated working loads; a
      one-off stall is covered by the after-stall inspection.)
   4. the drawing calls it out (tap drill, depth, thread).
   `tools/build_belt_elevator.py` checks every edge-tapped joint against it (Joints, Edge-tapped holes): the library
   idler cheeks' draw screws and the tabs' plate joints (#439), the pad discs to their arms and the cartridge pads to
   their webs (#427). Since #497 (owner 2026-12-09: no owner hole work) no laser part is edge-tapped: the library's
   edge joints go into square nuts in laser windows (DIN 562 M3 in the pad arms and tab A, 18-8 M2.5 thin square
   nuts in the idler cheeks) or printed pilots (tab B), checked under Joints (Square nut joints) with the windows' web
   at least 2.0; the cartridge pads' web taps
   are SendCutSend CNC's (15-44, 15-45).
2. **Belt clamps.** No credit for a bond or for friction in any tower belt clamp. Each belt end meshes, teeth to
   teeth, with a toothed rack that bears on metal or on pins in bearing; a clamp plate or cap only keeps the teeth in
   mesh, and its lift room at zero clamp force stays under the tooth height (0.75) less 0.25. A clamp design is
   proven by the pull test in `BELT_TENSION.md` before its parts are ordered.

## Mismatch report

Section 9 of `15-01_Stowage_interface_v01_checks.txt` lists every number where today's `tools/build_mask_stowage.py` or
`tools/build_belt_elevator.py` differs from the interface. In every row the interface keeps its value, for the
reason given there. Section 8 lists every part of today's belt model that leaves its owner's keep-in or meets the
head. The differences:

| Generator | Quantity | Today | Interface | Why |
|---|---|---|---|---|
| mask stowage | library | fixed piles L1, L2; picks at 185.5 to 344.6 | coupled columns A, B; every pick and place at 344.328 | S3 (ADR-0024) |
| mask stowage | library bottom | stand top 180.0 | pads 118.123 to 344.0 | S3 (revision C) |
| mask stowage | C elevator | I-axis lead screw, rods and screw at y + 95, screw top 365 | K1 belt drive, nothing in the strip over 350 | #272 |
| mask stowage | D | fixed bin, rim 180, eject drop 175 | coupled column, landing 339.5, drop 15.5 | #272 lane cart-d |
| mask stowage | D bore and wall | 3.5 radial clearance, 2.5 wall | 1.5 and 2.0, as C's tube | issue 275; #272 |
| mask stowage | transit | 377.0 for every straight move | 360.0 for every storage move | its 365 screw top is gone |
| belt model | A to B transit | 354.0 (L-E) | 360.0 | one plane for every move (storage lead, 2026-11-28); at 354 the move relied on a plan gap to C's column |
| mask stowage | head envelope | r 77.5 / 81 / 50 | #278 tiers 40 / 74.2 / 87.7 / 60.1 | #278 (merged) |
| belt model | cage top rings A and B | r 72, out to x -4.5 (references) | inside the strip | resolved by revision M (#482): built rings r 59.5..69, cut at x 1.5 |
| belt model | cage top ring A against D's tube | they collided: 56.3 mm3 shared (r 72 reference) | short of D's tube | resolved by revision M (#482): x max 136.5 (`LibColXMax`), 1.5 off the tube |
| belt model | head envelope | `build_mask_stowage.py` HeadEnvelope | #274 steps | with the #274 steps every belt-model part clears the head (checks section 8) |

The two generators agree with the interface on 32 other values (a drift in any of them fails the checks), listed in the checks file: the six axes, S0, the
library ceiling, the C pick, D's eject and landing, the pad ranges, the tube bore, the counts,
the tower seat and pick, the head reach and the head margin.

## Not covered

- The beams' range behind their 0.5 mm slits (Adafruit rates the bare pair only), the elements' size out of their
  housings, and the threshold at which a partly covered beam switches: bench steps of #387.
- D's optional beam (pin 59): not placed.
- The C and D tube supports: inside their tower's keep-in, not drawn. The library cages' supports are drawn since
  revision M (#482).
- The head's route west of the strip, toward the spin coater: the head lead's.
