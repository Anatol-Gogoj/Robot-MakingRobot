# Enclosure interface (v20261205-C)

This file states the interface of the RMR's filtered enclosure (issue #332, [ADR-0032](../adr/0032-filtered-enclosure-rigid-skin-tent-and-hepa-displacement.md)). The numbers live in [`tools/enclosure_interface.py`](../../tools/enclosure_interface.py), which imports nothing from FreeCAD. [`tools/build_enclosure_interface.py`](../../tools/build_enclosure_interface.py) builds `CAD/17_enclosure/17-00_Enclosure_interface_v01_envelope_ref.step` from it and writes `17-00_Enclosure_interface_v01_checks.txt` there. Run it with FreeCAD's console:

```
"C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_enclosure_interface.py
```

Every table below repeats the module. If a number here and the module differ, the module is right and this file is stale.

**State:** the gantry frame's X position and width, the side 2040s' height, the syringe tower's top and X and the Y steppers' overhang are measured (owner, 2026-12-03, #348); much else still rests on assumptions. The generator (v20261205-C) reports 0 failed checks, 23 owed (Gripper-B against the left members among them, section 6) and 1 conflict (the as-built spin coater lid's swing against the storage library until the owner's option C2 is built, issue #365): each owed check names the value it rests on, and section 14 lists the measurements and decisions that settle them. Enclosure parts are drawn to the interface's current values; no part is cut or ordered until the owed checks of its face pass.

## 1. Change rule

The enclosure lead owns this interface. A value changes only by a PR that edits `tools/enclosure_interface.py` and reruns the generator with 0 failed checks. Part generators read these values and never redefine them. A part builder who needs a different value asks the enclosure lead first.

The module reads, and never retypes:
- the head numbers from `tools/build_head_interface.py` (its plain-number inputs, parsed without FreeCAD; the generator loads the head generator itself and checks that the parser read them right, and that the head's `StripX0` equals the storage interface's strip X),
- the storage numbers from `tools/stowage_interface.py` (revision C),
- the control box numbers from `tools/draw_wiring.py`, with the cable entries of #330 ([ADR-0031](../adr/0031-cable-entries-off-the-left-wall.md)). The module refuses a `draw_wiring.py` without UB, LB, UF and LF.

## 2. Source tags

| Tag | Meaning |
| --- | --- |
| MEAS | measured on the machine or the part |
| CAD | read from another generator or interface module |
| PHOTO | a photo estimate |
| ASSUMED | not measured; section 14 lists what replaces it |
| PROVISIONAL | agreed with another lead, not final |
| INTERFACE | chosen here; the module gives the reason |
| DERIV | derived here; the module gives the arithmetic |

A failed check reads **FAIL** when all its inputs are MEAS, CAD, INTERFACE or DERIV, and **OWED** when one is ASSUMED, PHOTO or PROVISIONAL. A **CONFLICT** is a clash that no pending measurement can remove: a known cross-lane design conflict waiting on an owner decision, filed as an issue. The report counts and lists the conflicts at its top with their issues; like OWED, a CONFLICT does not make the generator exit non-zero. A DERIV or INTERFACE value computed from weaker inputs takes the weakest of their tags. A check names only the inputs of the axis that failed. The generator exits non-zero only on a FAIL.

## 3. Frame

- **X** is machine X (+ to the right).
- **Y** runs from the front lower member's inner face toward the back. It is the storage interface's strip y.
- **h** is the height above the table: the plane of the gantry's lower members' undersides, as in the head and storage interfaces. The gantry stands on the bench with no feet (`GantryFootH` 0, owner, 2026-12-03 and 2026-12-07), so h 0 is the bench (the owner's 419.1 from the table to the front top member's top agrees with h 420 within a tape tick). `GantryFootH` is the one constant the skin's bottom edge, the bench seal and its leak follow. The control box stands on its own rubber feet (owner, 2026-12-07, control box issue #350, ADR-0036): its base plate's underside is at h `BoxFootH` 12.954, read from `tools/draw_wiring.py` `FootH`, and every box height in this interface is its box z plus `BoxFootH` (#419).
- **Machine X** counts from today's X_MIN endstop. The owner says it could probably move a few cm toward -X (not measured, not decided). If it moves by s toward -X, set `XZeroShift` to s: the frame, the side plane, the skin's and tent's side faces and the posts move with it. The positions this interface chooses in machine X (the inlet, the outlet, the pass-throughs, the sensing ports, the panel zones' edges) do not, and neither do the head and storage numbers, which count from machine X0 too: their owners re-place them.
- The head axis's Y band is the storage interface's reach band, Y 93.69 to 293.69. Machine Y converts with the head interface's `YZeroAtBack`, True and measured (owner, 2026-12-03, #295): seen from the front by the operator, X_MIN is at the left (+X runs right) and Y_MIN at the rear (+Y runs toward the front). The head interface still tags it UNMEAS; `tools/enclosure_interface.py` tags it MEAS and refuses to run if the head interface's value changes.

## 4. Owners

| Volume | Owner | Read from |
| --- | --- | --- |
| Skin, chases, collars, tent, openings, pass-throughs, inlet, outlet | enclosure lead | this interface |
| Head swept volume, syringe block, chuck and bowl, B chain | gantry head and dispense lead | `tools/build_head_interface.py` (`EnvB()`, `Obstacles()`) |
| Storage keep-ins, payload zones, the P-ULM hand path, the strip | storage lead | `tools/stowage_interface.py` (`KeepIns`, `PayloadZones`, `AccessPaths`) |
| Control box, its entries, PSU vent, mains span, lift-out | control box lead | `tools/draw_wiring.py` through the module |
| Lid and UV arm swing, argon line and valve, extraction port use | spin coater lead | `LidModel`, `LidOverSwingDeg`, `BasinRimH`, `ValveZone` here (ASSUMED until #302); `LidD`, `LidPlateGap`, `LidPivot`, `LidStowed`, `LidBehindRear`, `LidBottomH`, `LidPivotSide`, `LidParkSide`, `SpinModule` (MEAS, owner 2026-12-04) |
| Sensor probes, their cables and tubes | sensors lead | issue #333; envelopes in section 11 (PROVISIONAL) |

## 5. Envelope

### Gantry frame (reference, not part of the enclosure)

| Item | Value | Tag |
| --- | --- | --- |
| Members | 2020, 6 mm slot | MEAS |
| Inner depth (Y) | 0 to 458.79 (18 1/16 in) | PROVISIONAL: the box needs 463.35 between the members (ADR-0015's open item) |
| Z mast center to the left and right outer edges, head at X0 | 4 in = 101.6; 35 6/32 in = 893.7625 | MEAS (owner, 2026-12-03, #348) |
| Outer width (X) | 995.3625 (was 1000, ASSUMED) | DERIV |
| Outer X | -101.6 to 893.7625 (was -12.2 to 987.8) | DERIV, plus `XZeroShift` (0) |
| Inner X | -81.6 to 873.7625 (was 7.8 to 967.775, the right face derived from the box) | DERIV |
| Outer Y | -20 to 478.79; the owner's tape reads about 19 3/4 in = 501.65 outside, 2.9 more, so the inner depth stays | DERIV |
| Front members (h) | lower 0..20, middle 335..355, top 400..420 | MEAS (`GantryMembers`, ADR-0015) |
| Back members (h) | lower 0..20, center 342..362, top 400..420 | MEAS |
| Side members (h) | lower 0..20, top 400..420, no middle | ASSUMED |
| Front top member's top above the table | 16.5 in = 419.1: h 420 within a tape tick, so no feet today | MEAS |
| Side 2040s | on the front and back top members at the left and right, h 420..460; the Y end plates ride them on V-wheels | height MEAS; plan (over the side members, along the outer depth) ASSUMED |
| Y steppers | on the outer face of each Y end plate, 3 in = 76.2 outside the frame's outer faces (`YStepperOverhang`), riding the Y travel | overhang MEAS; Y sweep (taken as the inner depth) and h band (taken as 360..520) ASSUMED |
| Syringe tower top at B0 | 26 in = 660.4 over the front top member's top: h 1080.4 (`SyringeTowerTop`): the B block (Motor 2) fully raised, its highest point | MEAS (owner via the head lead) |
| Syringe axis | 8.5 in = 215.9 from the left outer edge: X 114.3 (`SyringeAxisX`), 3.3 right of the head interface's `ChuckX` 111 | MEAS; the head lead adopts it in #349 |

The storage strip starts at machine X 350 (`StripLeftMachineX`, the owner's belief) and the box at X 616.7 (frame face) to 959.6, Y 1.94 to 458.94 (`tools/draw_wiring.py` `BoxFrontGap`: the frame centred front to back in the measured gap between the lower members, #350), h 12.954 to 292.354 on its feet. With the measured frame that box runs 94.0 past the right members' inner face (section 6). Against the right members it would stand at X 522.7 to 865.6 and the strip's left edge at X 256.0, which the storage lead sets in the storage interface's revision D (#281); this interface reads `StripLeftX` from there and does not redefine it.

### Rigid lower skin

1/8 in clear cast acrylic screwed with M5 into roll-in T-nuts, on a 3 mm foam gasket tape (ASSUMED part): the front panels on the front members' outer face, the rear panels on spacers off the back members, and the left and right panels in the side plane (below). It runs from the bench (h 0, no feet) to the top members' top face (h 420). A foam or brush strip under each bottom edge seals it to the bench. The gantry has no feet, so there is no gap under the members.

**The pocket under the box** (#419). The box's feet leave a pocket 12.954 tall under its base plate. Its front and back stand over the front and back lower members (the frame 1.94 from the front member's inner face; the lower front and back panels are trimmed to start above the members' top faces), and its right panels' screw heads stand at the right lower member's inner face, so only its left side opens to the work area. A nylon brush or pile strip closes it (`BoxBrushSeal`, INTERFACE): a strip brush about 4 deep with its holder, screwed to the left lower panel's outer face along the box frame's depth, between the lower members' inner faces (only the frame stands between them in their band), its holder from the panel's bottom edge to 15 above it, the bristles hanging straight down to the bench, at most 1 short of it once worn. The holder stays inside the panel's screw-head envelope (`HeadM5H` 5 out), since the storage floor routes (h 30 or lower) run up to 1 mm from that envelope; the generator checks it. The right side gets a brush too only if the box ends up more than a few mm from the right lower member. Operating rule: vacuum under the box at every lift-out (section 13).

**The side plane** (enclosure lead's decision, #348). The Y steppers stand 76.2 outside the frame's outer faces and ride the Y travel, where a film in the frame's faces would hang. So the left and right skin panels and the tent's side walls stand in one vertical plane `SideOut` outside the frame's outer faces, X -207.8 and 999.96. `SideOut` = max(`YStepperOverhang` + `TentWallClear`, `YStepperOverhang` + `HeadSkinClear` + `Member`) = max(101.2, 106.2) = 106.2: the rigid corner posts inside the film stand 10 from the motor face in X whatever the plate's Y extent at the travel ends (not known), and the film then clears the motors by 30 (25 wanted) and meets the skin with no ledge. The plane is derived from the overhang, so it moves back in by itself if the motors are ever mounted inboard. Four outboard 2020 corner posts carry it from the bench (section 5, Tent). The side chases this makes have no cap (below).

| Face | Inner face | Mounting |
| --- | --- | --- |
| Front | Y -23 | on the front members' outer face |
| Rear | Y 539.59 (was 513.79) | on 60.8 mm spacers off the back members' outer face (478.79): `RearSpacer` = max(35 for the chase behind the box, `LidBehindRear` 50.8 + `HeadSkinClear` 10), since the spin coater lid as built sweeps about 50.8 behind that face at its open bump stop (enclosure lead, 2026-12-04); it stays so because the skin may be cut before the C2 bracket is built, and returns to 35 once it is (#365), a one-line change |
| Left | X -207.8 (was -15.2) | in the side plane: on the outboard corner posts and on 106.2 spacers off the left lower member's outer face (-101.6), h 0..20 only (`SideSpacerBand`): at the top members' height the Y steppers sweep through |
| Right | X 999.96 (was 1012.8) | in the side plane: on the outboard corner posts and on 106.2 spacers off the right lower member's outer face (893.76), h 0..20 only |

Skin footprint outside: X -211.0 to 1003.1 (was -18.4 to 1015.9), Y -26.2 to 542.8.

**Chases.** The box's back panel (Y 463.35) faces the rear skin across 76.2 mm of clear chase (`ChaseClear` 50, PROVISIONAL, control box lead). The right chase beside the box runs from the box's right panel to the right skin: 131.2 with the box against the right members, but only 37.2 at today's `StripLeftX` 350, where the box overlaps the right members (OWED on `StripLeftX`). The depth holds at UB, LB and UR, which sit between the members; at the members' own heights the chases are the spacers deep (60.8 at the rear, 106.2 at the sides). UB, LB and UR open into the chases, so their cables stay inside the enclosure. The side plane makes a left chase as well, X -207.8 to -101.6, open to the work area between the left members.

**Chase caps and baffles.** The rear chase runs the full width and doubles as the HEPA inlet's plenum. A 1/8 in strip caps the rear chase's top at h 420, and the tent film seals on it. The side chases have no cap (enclosure lead, 2026-12-03): the side skin and the side film share one plane, so the film needs no ledge to seal on there; the side chases are open to the work area between the side members anyway (no side middle member); and the Y end plates and motors sweep through them from about h 360, so a cap at h 420 would cut their path. Above the side skins' top the side chases are part of the tent's volume. Over each side chase a strip at h 420 runs from the front skin to the corner post's back face (`ChaseCap_FrontLeft`, `ChaseCap_FrontRight`), so the front film's bottom edge seals there as it does on the front top member. Each strip is notched 20 x 20 round the outboard corner post's footprint, since the post runs through h 420 (2026-12-05, #344). In the rear chase a strip at the top of the back center member's band (h 358.8..362, across the chase's whole width; at h 342 it would leave the lid passing under it 3.9, at the top it leaves 20.7) and a strip closing each of its ends toward the side chases (bench to h 420) keep the HEPA air from rising straight to the roof: it enters the work area only between the back lower and center members, below h 342.

**Panel zones.** Each fits one 610 x 457 panel (the 18 in laser bed by the 24 in sheet). A builder may split a zone but never moves its edges.

| Zone | Face | X or Y | Kind | Use |
| --- | --- | --- | --- | --- |
| FL | front | X -211.0..253.5 | hand | syringe swap: a hand each side of the C carriage, from the front |
| FC | front | X 253.5..590 | fixed | the storage strip's front (storage loads from above); S-IN inside |
| FR | front | X 590..1003.1 | hand | the box's lift-out (ADR-0015); carries P-UF and P-LF |
| RL0 | rear | X -211.0..50 | fixed | behind the left chase and the spin coater (split from RL at `RearSplitX` 50 since the skin grew by the left chase) |
| RL | rear | X 50..588 | fixed | the HEPA inlet, P-SENS, P-DP-PLEN, S-OUT |
| RR | rear | X 588..1003.1 | hand | the chase behind the box: UB's and LB's inline pairs (X4..X7, sensor cables, head camera USB, ODrive 24 V, J11) and two of the box's four bracket screws; P-MAINS; P-DP-IN inside; off for a lift-out |
| L | left | Y -26.2..542.8 | fixed | P-AR, P-VALVE, P-EXT |
| R | right | Y -26.2..542.8 | hand | the chase beside the box: UR's six GX16 motor pairs and the gantry PE trunk at about h 184, out of reach through P-PSU (h 34.5..100.5); carries P-PSU; off for a lift-out |

Each zone is 420 tall (h 0 to 420) and, with 2 mm for kerf and edges, fits one sheet. A hand panel holds with knurled M5 thumb screws in the same T-nuts: no tools. The skin takes eight 24 x 24 in sheets (1.50 m2), one per zone; the caps and baffles come from the offcuts.

### Tent

| Item | Value | Tag |
| --- | --- | --- |
| Posts | four outboard 2020 posts in the side plane at the frame's front and back outer corners (X -207.8..-187.8 and 980.0..1000.0, Y -20..0 and 458.8..478.8), from the bench (h 0) to the roof ring (1110 long), each tied to the gantry's corner post by two tie struts (`TieStruts`, below). They replace the posts on the gantry's corners; no post stands on the side 2040s, where the end plates' wheels run (#348). The generator checks that their inner faces stand 10 (`HeadSkinClear`) from the motor face in X: pass; and, as a second line, 10 or more in Y from the Y steppers' sweep: OWED, since that sweep is taken as the whole inner depth | INTERFACE |
| Roof ring | 2020 at h 1110.4..1130.4 over the side plane and the frame's front and back outer faces (2 x 1208, 2 x 459) | INTERFACE |
| Roof height | h 1130.4 = `SyringeTowerTop` 1080.4 + `TentTopClear` 50 (was 1000, ASSUMED) | DERIV from MEAS; the overhead shelf must clear it (owed) |
| Film | clear anti-static film, about 0.3 mm, outside the posts: the side walls in the side plane, the front and rear walls in the frame's outer faces, and over the roof. Its bottom edge seals on a hook-and-loop strip along the front top member's top face and the rear chase cap; on the sides it meets the side skin in one plane | ASSUMED part |
| Side seal band (`SideSealBand`) | the L and R skins' inner faces, Y 0..458.79 (between the outboard posts), h 390..420: the side film runs on below h 420 as a skirt inside the skin, on a hook strip on that band, so inside pressure presses it shut and film and skin stay in one plane. The skin builder keeps the band free of fasteners, spacers and labels; the generator checks that no pass-through and no spacer lies in it (tent builder and enclosure lead, 2026-12-05, #344) | INTERFACE |
| Tie struts (`TieStruts`) | eight 2020 struts, one low and one upper per outboard post, in the post's front or back plane (Y -20..0 and 458.8..478.8) from its inner face to the gantry's corner post (X -187.8..-101.6 and 893.8..980.0): the low tie on the bench (h 0..20), the upper one `HeadSkinClear` 10 under the Y stepper band (h 330..350), so the struts and their brackets never meet the steppers' sweep. Boxes (x0, x1, y0, y1, h0, h1) post by post; the tent builds them and the skin keeps clear of them; the low front-left one backs FL (#344, choice 3) | DERIV from `YStepperZone` (ASSUMED) |
| Clearances | film 25 from anything inside it, roof 50 over the highest part | INTERFACE |
| Gantry tall parts | rails, X beam, carriages, X and Y chains: inside the frame's inner plan below h 600 | ASSUMED |

2020 cut list: 8.92 m (was 7.77 before the tie struts and the roof cross bar were counted, 5.16 before that): seven 1500 sticks. Film: 3.03 m2 before hems (was 2.24).

**Openings in the tent:**

| Name | Where | Closure | Use |
| --- | --- | --- | --- |
| F-STO | front X 350..959.6, h 420..1130.4, and the roof over X 350..959.6 back to Y 440 (the strip and the box's top; the P-ULM hand path's back edge). At today's `StripLeftX` its front part reaches past the gantry's right front post (from X 873.8): OWED until the strip moves to X 256 | two-way zip, L-shaped flap rolled up to the ring | storage loading over the front top member; the lift-out hand path to P-ULM; the two prep towers out upward before a box lift-out (storage and control box leads, 2026-12-02) |
| F-SYR | front X -81.6..253.5, h 420..1130.4 (clear of the gantry's left front post) | two-way zip | syringe swap above FL |
| Outlet | roof X 255..330, Y 183..317 (75 x 134, 100.5 cm2): 20 clear of F-STO, a hand's width right of the syringe tower | open grille in a rigid frame, no flap | the air's way out; sized by the stack effect (section 9) |

## 6. Keep-ins and what the generator checks

Everything inside stays inside the skin's inner faces below h 420 and inside the tent (25 to the film, 50 under the roof) above it. The head stays 10 from the skin (`HeadSkinClear`). The generator also intersects every enclosure solid with every keep-in solid.

| Keep-in | Source | Result |
| --- | --- | --- |
| Gripper-B swept: each tier over X 0..770, the head's Y band and the whole Z travel; mast r 50 to h 560 | head interface | inside the skin and the tent: pass. Against the measured frame: OWED for the body tier (below) |
| Syringe block, B post, B column, swept over B 0 to the head interface's B at a dose (271, PHOTO +-56) | head interface | the syringe block and B column pass. The B post's swept bottom reaches h -9, under the bench now that the bench is h 0 (it passed with the bench at -12.95): OWED on the head interface's photo chain (`SyringeTopB0`, `ShelfU`), which #349 replaces with the measured top. The pass also needs J_MAX_POS (295 today) lowered to the measured B at a dose, the head interface's warning; at 295 the post's bottom reaches h -33 (section 14) |
| B chain placeholder | head interface | OWED: Y -92 to 73 crosses the front skin (UNMEAS place) |
| Chuck, bowl | head interface | pass (the bowl reaches X -15.5 with the chuck at X 111, ASSUMED; measured syringe axis X 114.3) |
| Spin coater basin and #236 UV arm: the basin's envelope, 252.0 across (`BasinD`, CAD: the tight bounding box of the basin's print STEP, spin coater lead, 2026-12-05; was 261.9, the loose box), from the chuck top (the head interface's `ChuckTop`, 140 today; the owner read about h 235 on 2026-12-04, which the head lead adopts in #349) to the basin's rim at h 276.2 (`BasinRimH`, ASSUMED: the module's measured 176.2 to the basin plus the basin, taking the basin on the module and the module on the table). The #236 arm deploys into the bowl by servo overtravel (115 to about 130) while a cam lowers it; the lid stays put | `BasinD`, `BasinRimH` | pass (X -19.9..241.9) |
| Spin coater lid swept slab, as built until the C2 bracket is built. The lid does not hinge up (owner's correction, 2026-12-04): it swings flat, at one height, about a vertical axis on a rear vertical member, measured parked the same day (owner, via the coordinator; X from the frame's left outer face, Y in from the rear exterior face): pivot X 127.0, 31.8 in from the rear (Y 447.0); stowed lid centre X 298.4, 88.9 in (Y 389.9), max X 419.9; a light bump stop at the open end, where the lid reaches about 50.8 behind the rear exterior face; its bottom 60.3 above the chuck top, read at h 235.0, so h 295.3. Derived: the arm 180.7; the swing from cure (the arm pointing at the head interface's chuck, X 111, Y 270.7) to the stowed centre 76.8 deg (75.6 with the chuck under the measured syringe X 114.3; the owner says 'just about 90'); the stop at 77.8 deg, 6.3 past the stowed position. The cure end has no known stop: M280 has no clamp, so 32 deg past cure is reserved (ASSUMED). The lid is 241.3 across (MEAS) and the slab is its plates, 42.86 thick (`LidStackT`: 38.1 apart, MEAS, a 1/16 in LED plate, MEAS, a 1/8 in top plate, ASSUMED), h 295.3..338.1, because the parked lid passes under the back center member (h 342): 3.9 is left there for anything standing above the top plate (owed). Plan: X -102.8..424.3, Y 145.7..529.6 | `LidPivot`, `LidStowed`, `LidBehindRear`, `LidBottomH` (MEAS, Y through `InnerDepth`, PROVISIONAL); `LidOverSwingDeg`, `LidTopPlateT` (ASSUMED); `LidD`, `LidPivotSide`, `LidAsBuiltParkSide` (MEAS) | CONFLICT (#365), one row: the as-built lid parks toward +X, so its swing crosses the library at lid height (the library's pads, payload and spine reach h 350): the library tower, its pad rise and column B's payload zone, at both strip positions, today's `StripLeftX` 350 and the strip at the right members (X 256.0, revision D). The owner decided option C2 on 2026-12-04 (next row); the conflict stays until the C2 bracket is built. A guard check keeps each lid's swept slab within arm + r (301.3) of its pivot axis. The as-built slab stays inside the skin, meets no gantry member, clears the control box, stands 10.0 from the rear skin and 20.7 from the rear baffle |
| Spin coater lid swept slab, design C2 (owner decision, 2026-12-04, #365): the vertical pivot moves to X 64.5, 38.3 in from the rear exterior face (Y 440.5 from the rear face as this interface defines it; the spin coater lead uses 439.7, 0.8 nearer the front); the lid and its 180.7 arm stay; it swings 65 to 67.5 deg toward -X from over the chuck and parks at the rear left. The park stop is at 65 deg (spin coater lead, #302, provisional, 2026-12-04: at least 10 to the back-left post and the left skin with either chuck position, for about 4 points of stamping area; the bracket design re-checks it against the owner's scan). With the head interface's chuck (X 111, Y 270.7) the cure position is at 15.3 deg and the park at -49.7 deg, the parked centre at X -73.3, Y 323.6, its left edge at X -193.9. It needs stops at both ends, rigid at the chuck end (#236), so the sweep runs from cure to park with no over-swing. Same band, h 295.25..338.11. The hinge bracket goes on the rear mid-height member, designed under #302. `LidParkSide` is derived from C2's park against its cure angle: -X. It parks through the frame's left face, inside the band `LeftSideBandClear` (h 295..338) keeps free of left side members | `LidC2`, `LidParkSide` (INTERFACE; effectively ASSUMED through the head interface's chuck); `LeftSideBandClear` (INTERFACE) | Pass: the library at both strip positions (nearest 118.1 at strip 350, 24.1 at 256; the storage lead's FreeCAD check: clear, binding case the closed lid at 22.05); the left skin 13.9 and the frame's back-left post 14.8 (the spin coater lead's figures with this chuck: 18.1 and 11.8); the left side members, by `LeftSideBandClear`; the rear skin 95.3, the rear baffle 43.0, the outboard corner posts 56.5 and the control box. OWED: the lid's top passes 3.9 under the back center member (h 342), vertically, where the as-built lid swings under it: anything above the top plate must fit there (#302) |
| Storage keep-ins and payload zones, as the storage interface's own generator builds them (`tools/build_stowage_interface.py` `KeepInSolids()` and `PayloadSolid()`: primitives, cuts, the strip clip and the masks' footprints; bounding boxes until 2026-12-04, whose corners reached where the shapes do not); storage hardware stays under `StorageCeiling` 350 (`tools/stowage_interface.py`) | storage interface | all pass, except the lid's swing (#365, above) |
| Control box and its lift-out sweep | box numbers | meets no enclosure part: pass. Its right panel with screw heads (X 967.8) runs 94.0 past the right members' inner face (X 873.8) at today's `StripLeftX` 350: OWED until the storage interface's revision D |
| Syringe tower at B0, measured top h 1080.4 | `SyringeTowerTop` (MEAS) | the roof (h 1130.4) stands 50 over it: pass. The head interface's syringe obstacle (top 928, photo chain) is kept as it is; the head lead adopts the measured value in #349 |
| Y steppers: 76.2 outside each side's outer face, over the inner depth, h 360..520 | `YStepperOverhang` (MEAS), `YStepperZone` (ASSUMED) | 30 inside the side film and 10 in X from the outboard posts: pass. Within 20 of the front and rear film (25 wanted) and 0 in Y from the outboard posts (10 wanted): OWED on the plate's Y sweep. They meet no enclosure part (the side chases have no cap) |
| Side 2040s, h 420..460 | `SideRailH` (MEAS), plan ASSUMED | fixed frame parts, inside the tent: pass |
| Gantry tall parts: inside the frame's inner plan up to h 600 | `GantryTallTop` (ASSUMED) | pass: rails and carriages guided on the top members may reach the frame's outer faces, where the film hangs, but not past them (`TallGuidedClear` 0); free-moving parts keep 25. How far the Y carriages stand out is owed |
| Storage camera keep-in (`CameraKeepIn`, up to h 450) | storage interface | left out: a stale storage placeholder, to be removed (#240). Owner direction of 2026-11-28, relayed by the sensors lead on 2026-11-29: "The camera goes on the gantry head, not over the prep towers. The head lead mounts it." It stays a host-side USB device, its cable runs in the X and Y chains to UB (#277), and the head lead's mounting rule keeps camera, bracket and cable exit inside the head envelope |

**The X placement, measured** (owner, 2026-12-03, #348). The frame stands about 94 mm further toward -X than the model assumed: its inner faces are at X -81.6 and 873.76, not 7.8 and 967.8. That settles the old X conflict for the enclosure: no check rests on the frame's X any more, every head tier, the bowl and the syringe block lie inside the skin in X, and the owed checks fell from 37 to 22, with 1 conflict (some of them new). What stays owed near the head rests on other values: the lid's swept slab (its pivot, arm and stops are owed), the B post's bottom (h -9) and the B chain placeholder (through the front skin), all on the head interface's or the lid's assumed values.

**Gripper-B against the left members** (OWED). The head's swept body tier (r 87.7, CAD) at X0 with the head interface's 2 mm margin needs the left inner face at X -89.7 or less; it is at -81.6, so 8.1 short at the top members' height. The round tier overstates the reach: Gripper-B does not rotate, and the head lead's voxel fit of v33 (#349) reaches toward -X, with the head at Z0 (ring face h 396.7), 78.2 at h 421.7..446.7, 80.8 at h 446.7..460.1 (the body) and about 83.4 at h 461.7..499.7 (the camera bridge). Against the side 2040's inner face (X -81.6, h 420..460, taken flush with the member) the first band clears by 3.4 and the body by 0.8, 1.2 under the 2 mm margin; the bridge band stands above the 2040, where the X beam's left end, its corner brackets and the X endstop stand, not measured. The check rests on the side members' heights and on the 2040 standing flush with them (both ASSUMED), so it reads OWED, with the head lead's numbers in its text. No skin or tent change settles it: the head lead takes it under #222 and #349. It needs machine X0 moved toward +X, not -X (the owner's endstop slack runs the other way), or the camera moved to the head's +X side. Gripper-A (r 65, UNMEAS) at X0 clears the left inner face by 14.6, which agrees with the machine homing there today. On the right the body tier clears by 14.1. The profile itself stays in the head interface (#349).

**The box against the right members** (OWED). With today's `StripLeftX` 350 the box's right panel with its screw heads reaches X 967.8, 94.0 past the right members' inner face. Against the right members the box stands at X 522.7 to 865.6 and the strip's left edge at X 256.0. The storage lead sets `StripLeftMachineX` to that in the storage interface's revision D (#281); until it lands, the box check, the right chase's depth and F-STO's clearance to the right front post stay OWED on `StripLeftX`.

## 7. Access and service paths

| Path | What opens | Check |
| --- | --- | --- |
| Storage loading | flap F-STO; the hand goes over the front top member (h 420) | pass |
| Storage lift-out hand path to P-ULM (X 506..606, Y 340..440, h 215..500) | flap F-STO; the gantry parked | under the flap, meets no enclosure part: pass. The storage interface parks the head: "While the connectors in P-ULM are unplugged, the head is parked outside y < 382.6 above z 352". That covers the head only; the X beam, rails and carriages between h 420 and 500 need a park Y clear of the hand path and of the prep towers' plan: OWED, jointly with the head lead |
| Syringe swap: the C carriage from the front at any B, a hand (100) each side | panel FL below h 420, flap F-SYR above | open: pass, but only with the B post behind the barrel seen from the front. With today's placeholder `USign` (UNMEAS; `YZeroAtBack` is measured) the post sits toward the front (Y 72.7..92.7), between the operator and the barrel's axis (Y 270.7): OWED. The hand reaches in between the front members (h 20..335 and 355..400 with FL off, above 420 with F-SYR open). The left hand (from X -31.5) passes the left members' inner face (X -81.6): pass |
| Box lift-out (lift 25, `tools/draw_wiring.py` `LiftL`, in the lift band 20 to 34.5; slide forward, ADR-0015, ADR-0036) | the prep towers out upward through F-STO; hand panels RR, R and FR and collars P-MAINS and P-PSU off | the towers lie under F-STO's roof part, RR opens the rear chase behind the whole box, R the right chase beside it, and the sweep X 608.5..967.8, h to 335 meets nothing fixed, the outboard corner posts included (from X 975.0): pass. F-STO's front part (to X 959.6) reaches past the right front post (from X 873.8) at today's `StripLeftX`: OWED, as the box |
| Spin coater service | the module (two stacked bays, the ODrive in the lower one, held by a magnetic catch; 203.2 across and 176.2 tall from its base up to the basin, MEAS, owner 2026-12-04) lifts out whole: straight up, then out through a hand zone or F-SYR | with its basin (252.0 across) it fits through FL's 464.5-wide opening: pass. Its lift height is owed (#302) |
| Mains switch Q0, the IEC cord | from the room, inside collar P-MAINS | the collar opens 139 x 66; where Q0 sits in it is not known (`MainsCuts` is None), and a whole hand does not fit |

Barrel removal: how the barrel leaves the adapter is owed (section 14).

## 8. Pass-throughs

| Name | Face, position | Size | Seal | Carries |
| --- | --- | --- | --- | --- |
| P-MAINS | rear, X 800.6..939.6, h 34.5..100.5 (the box's mains span `MainsSpan`, lower back window, on the panel trimmed to start at box z 11, `LowerTrim`, #350) | collar 139 x 66, 50 deep, 1.2 wall | gasketed collar from the rear skin to the box's lower back panel; room air inside | IEC inlet cord, Q0, the M20 door gland, the HEPA fan's feed (a new gland in the span: control box lead), the back PE stud |
| P-PSU | right, Y 24.9..264.9, h 34.5..100.5 (`PsuVentSpan`); its top edge 1.59 under the right middle member, h 102.13..122.13 (#350) | collar 240 x 66, from the box's right panel to the right skin (126 deep with the box against the right members), 1.2 wall | gasketed collar from the right skin to the box's lower right panel; off by hand from outside | the PSU fan's exhaust and the box's heat |
| P-UF | front, X 726.7, h 197.24 | 50 | split cable-entry seal in FR | Mega USB, Pi GPIO, camera USB; the bench laptop's USB |
| P-LF | front, X 746.7, h 67.54 | 50 | split cable-entry seal in FR | Pi 5 V, screen 12 V, the E-stop loop |
| P-AR | left, Y 340, h 120 | 10 (ASSUMED) | push-in bulkhead union for 4 mm OD tube (PROVISIONAL, spin coater lead) | argon from the valve outside to the #251 lid diffuser |
| P-VALVE | left, Y 390, h 120 | 16 (M16, ASSUMED) | cable gland with strain relief | the argon valve's coil cable from the pin 42 relay |
| P-SENS | rear, X 500, h 120 | 50 | split cable-entry seal | the outside SPS30 and T/RH cable (#333) |
| P-DP-PLEN | rear, X 430, h 260, beside the FFU | 10 | sealed bulkhead fitting | the tube from the FFU's plenum tap to the SDP810 (#333) |
| P-EXT | left, Y 270.7 (the chuck's Y), h 200 | 50 | capped duct stub | reserved: local extraction at the bowl (section 9) |

The positions of P-MAINS, P-PSU, P-UF and P-LF follow the box entries; P-AR, P-VALVE, P-SENS, P-DP-PLEN and P-EXT are ASSUMED. Every pass-through misses the members behind it and lies inside one panel zone, 10 from its edges. The collars' openings now start 14.54 above the lower members' top faces (box z 21.59 on its feet), so both sleeves have a bottom wall. Each sleeve is a closed tube with 1.2 walls (printed, or thin sheet), except where a member stands closer to the opening's top or bottom edge than a wall plus the member's float against the box (`CollarWall`). P-PSU's top edge is 1.59 under the right middle member's bottom face (#350, h 102.13). A closed tube's top wall would leave only 0.39 there, under the 1.0 a wall needs for print tolerance and a seal (`CollarWallClear`), so from the box's panel out to the member's outer face the sleeve therefore has no top wall: the member closes it with a 6 mm soft foam strip over a slot cover on its bottom face (`CollarEdgeFoam` 6.0, ASSUMED: metric closed-cell sponge tape, no part chosen), and the sleeve still slides out in +X under it. The member is set 0 to 1.5 above its drawn height, never lower (`RightMemberMount`, read from `tools/draw_wiring.py` `RightMidTopTol`, agreed by the control box and enclosure leads on 2026-12-07; #350's assembly sheets 5 and 7), and the box may sit up to 1 lower than drawn as its feet settle (`BoxFootSettle`, `FootSettle`) while the member stays put, so the gap runs 1.59 to 4.09. The strip must be 4.09 / 0.80 = 5.11 thick or more and 1.59 / 0.25 = 6.36 or less to stay inside the working range of a soft PU or EPDM sponge (`CollarEdgeFoamWork` 20 to 75 %, ASSUMED; 75 % stands for the compression-set limit until a part is chosen): 6 mm runs 32 to 74 %. 1/4 in (6.35) would sit on the 75 % limit and 3/16 in (4.76) falls to 14 %. A soft foam strip on the member's inner face (`CollarFoam` 8, 24 to 32 % compressed over `MountPlayRange` 5.4 to 6.09) closes the gap from the member to the box's panel over the collar's width; it wipes the panel during a lift-out. In that band the box's right panels carry only button heads, 2.75 proud. A member across the middle of an opening is a FAIL: the notched sleeve that case needs is parked (enclosure lead, 2026-12-07). The foam's edges and the member's T-slot ends are in `Leaks` (`PsuCollarMember`, 2 cm2). Face u runs from the box's left face on the front and back walls (`tools/draw_wiring.py`, the comment above `PanelWall`).

### Argon line and valve

Proposed by the spin coater lead; the owner has not confirmed the valve outside.
- **Line order on the -X side:** cylinder, regulator, valve, bulkhead P-AR, with room for the 4 mm push-in and a short tube.
- **The valve** (normally closed) has no mount today; it sits loose on the table. Its mount is reserved outside the left skin, next to P-AR: 100 out from the skin, Y 320..440, h 60..200 (`ValveZone`, ASSUMED). The bracket is a later part issue. Its body size and port threads are owed (#251 already asks for the outlet thread).
- **Door cable** (control box lead): the 110 VAC door cable leaves through the M20 gland in P-MAINS and its collar, then runs outside the skin from the rear around to the operator panel (S1, H1) at the front, clear of the FFU intake and the P-PSU exhaust. Its length and sheets are the control box lead's change.
- **Coil cable:** from the pin 42 relay in the box out by UB, along the rear chase (tied to the back members where it crosses the HEPA inlet's air) and out through P-VALVE, about 1.0 m.
- **Inside:** 4 x 2 mm PTFE from P-AR along the left side to the back, then with UB's lid cables to the lid's vertical pivot, which it crosses as a twist about that axis with a service loop along it, not as a hinge bend; PU is acceptable at that crossing (#251). Flow 2 to 5 L/min. 2 m of tube holds pi x 1^2 x 2000 = 6.3 mL, about 0.19 s at 2 L/min.
- **Open item, not designed here:** argon is 1.38 times as dense as air and pools low if the fan stops. The fan-fail signal (`filt low`, #333) closes the argon valve or at least annunciates: software only, category 2 at most. The firmware drops the valve relay on boot and on `kill()` (`M112`) always, and on a motor-power loss only when the contactor's aux contact is wired to pin 43 (gotcha 16, #131).

## 9. Air

**Supply.** One fan-filter unit with an EN 1822 H13 HEPA filter, 40 CFM (0.01888 m3/s) at the design point, outside the rear skin, low on the left. Its outlet enters the rear chase through a 300 x 240 opening (X 100..400, h 60..300, between the back lower and center members): 0.26 m/s at the face. The rear chase, capped and baffled (section 5), spreads it along the back below h 342. House compressed air does not feed the enclosure.

**Why low at the back and out at the roof.** Clean air rises past the spin coater and the storage first, then past the rails and chains, and leaves at the roof with the heat. A top-down supply would carry the rails' and chains' particles down onto the film.

**Outflow by height (displacement with the stack effect).** The target is at least 0.2 m/s outward through every opening (ISO 14644-4 Annex A's displacement concept, "> 0.2 m/s"; the clause is not yet checked against the standard). The air inside is warmer than the room, so the inside-minus-room pressure grows with height by g rho dT / (T + dT) per meter. A large roof outlet would hold the roof near room pressure and leave the low leaks drawing room air in at film height. The generator solves the pressure at the bench that passes the net flow, Q = sum of Cd A sqrt(2 dp(h) / rho) over the openings, and checks each opening.

| Term | Value | Tag |
| --- | --- | --- |
| HEPA supply Q | 40 CFM = 0.01888 m3/s | INTERFACE |
| Drawn by the box's PSU fan to the room | 10 CFM = 0.00472 m3/s | ASSUMED |
| Heat inside | 150 W: the air warms 6.6 K, and the pressure grows 0.259 Pa per meter | ASSUMED |
| Outlet grille, h 1130.4 | 100.5 cm2 (75 x 134) | INTERFACE |
| Leaks (area, height) | bench seal 17.8 at h 0 (0.5 mm over the skin's 3.57 m perimeter); split seals, bulkheads and glands 18 at h 120; panel seams 5 at h 200; the film's seal 34.1 at h 420 (1 mm over its 3.41 m bottom edge); zips 10 at h 700 | ASSUMED |
| Outflow | outlet 0.805 m/s; bench seal 0.683 m/s, the lowest | pass |
| Pressure | about 0.75 Pa at the bench to 1.04 Pa at the outlet: computed, not measured, and no sensor reads it (section 11) | |
| Largest outlet at 150 W and 40 CFM | 249 cm2 | |
| Most heat inside with every opening at 0.2 m/s | 863 W | |
| Least FFU flow with every opening at 0.2 m/s | 27.4 CFM, 68 % of the design flow: `filt low` and `filt high` (#333) bound the flow from below; see section 11 | |

- **The outlet's size** trades margin against pressure. At 196 cm2 the FFU could lose only 13 % of its flow before the bench seal fell under 0.2 m/s; at 100.5 cm2 it can lose a third (a loading filter, the FFU's own tolerance, a stronger PSU fan than assumed), and the pressure is still only about 1 Pa.
- **No flap on the outlet.** A 0.025 mm PET flap on a level grille needs m g / A = 1390 x 25e-6 x 9.81 = 0.34 Pa to lift, against 1.04 Pa there: it would open, and its resistance would raise the pressure at the low leaks a little. It is left out because nothing comes in through an opening that flows out, and with the fan off no wet film is out.
- **Storage flap open:** 7135 cm2 more (it spans the box's top too, and the tent is taller), and room air comes in low (the lowest opening at -0.368 m/s). Open F-STO only with no wet film out.
- **Reserved extraction port P-EXT:** at most 0.00699 m3/s (14.8 CFM) may be drawn there and still keep 0.2 m/s out of every opening. Its inlet sits low in the bowl's trough wall, below the substrate plane, outside the 220 mm disk, tangential in the spin direction (spin coater lead; ASSUMED until #302). It is off, or draws less than the argon flow, whenever the argon valve is open or the chuck spins (the argon window spans the UV cure, not only the spin). Connecting it to any exhaust is not in this interface.
- **The box downstream** (agreed with the control box lead): the box draws work-area air through its top vents and cable slots; its PSU fan blows it to the room through P-PSU. The box is not the enclosure's relief. The HEPA fan runs from the box's switched mains after Q0, so it runs whenever the PSU fan does, and its flow stays above the PSU fan's. If the PSU fan blows into the box (`PsuFanOut`, ASSUMED out), P-PSU would feed room air into the work area: the owner reads the fan's arrow first.
- **Leak flow for the record:** Q = Cd A sqrt(2 dP / rho). At 5 Pa that is 3.7 CFM per 10 cm2.

## 10. Heat and recovery

- 40 CFM carries rho cp Q = 1.2 x 1005 x 0.01888 = 22.8 W/K. 150 W inside (ASSUMED: motors, UV lamp, lid LEDs) warms the work-area air by 6.6 K. The box's own losses leave with its air through P-PSU. This is an input to the box's heat budget (#331).
- Air volume 0.713 m3 (skin and tent, machine not subtracted; was 0.528 before the side plane and the taller roof): 95 air changes per hour. Well mixed, it clears 100x in ln(100) V / Q = 174 s after the tent is opened.
- The heat bounds the outlet's size (section 9): with the 100.5 cm2 outlet the bench seal keeps 0.2 m/s out up to about 863 W inside; a 196 cm2 outlet would hold only to about 280 W.

## 11. Cleanliness numbers and sensing ports

| Quantity | Value |
| --- | --- |
| ISO 14644-1 limit at >= 5 um, C = 10^N (0.1 / 5)^2.08 | class 9: 292 511 per m3; class 7: 2925 per m3 by the formula, 2930 in Table 1 |
| Stokes settling at 5 um, unit density | 0.75 mm/s |
| Settling on a 220 mm substrate per 100 s of open wet film (lower bound) | class 9: about 837; class 7: about 8.4 |
| Gas drawn onto the film at 1000 RPM, 0.886 sqrt(nu omega) | 35 mm/s: the lid gas lands then (#251) |

### Sensing ports

The sensors lead's requirements (issue #333). The envelopes are PROVISIONAL: the parts are not bought, and an SPS30 is taken as about 41 x 41 x 12 from its datasheet's drawing, for the hub builder to confirm.
- **Inside SPS30 (S-IN):** near the spin coater at about bowl-rim height, its nearest point 200 to 300 mm from the bowl's edge; out of the head's swept volume and the FFU's supply; its inlet not facing the bowl and not in line of sight of the open lid (resin spray fouls its optics); inlet and outlet unblocked.
- **Filter dP (`dpfilt`):** the pressure across the HEPA filter, the FFU's plenum (between its fan and its filter) minus the work area, on an SDP810 on the hub. Low means the fan stopped or the flow dropped; rising means the filter is loading. The -125Pa or -500Pa variant is chosen, with margin, from the plenum pressure at 26.7 CFM on the FFU's fan curve (`dpFiltMax`), not from the clean drop at 40 CFM, so a loaded filter cannot saturate the -125Pa part. The same drop can mean a loaded filter or a weak fan, so `filt low` (`dpFiltMin`, the clean filter's drop at 26.7 CFM: a stopped or slowed fan) and `filt high` (`dpFiltMax`: a filter loaded until the flow falls under 26.7 CFM) bound the flow together; a weak fan on a partly loaded filter is caught only by the anemometer reading of section 15.
- **Work-area tap (P-DP-IN):** any still spot inside reachable from the rear chase, its opening across the local flow.
- **Routing (control box lead):** UF and LF leave the box toward the operator panel, outside the envelope. Every sensor cable and tube that starts inside enters the box through UB, by way of the rear chase.
- **Plenum tap (P-DP-PLEN):** a tap on the FFU between its fan and its filter (the FFU part provides it); its tube passes the rear skin through a sealed bulkhead. Both tubes run to the SDP810 in the box, about the same length (coil the shorter), with no kinks.
- **Outside SPS30 (S-OUT):** room air outside, near the FFU's intake, away from the outlet and the PSU exhaust.

With the assumed chuck (X 111, Y 270.7), the head's swept volume covers the whole interior from Y 6 to 381 at rim height, and the 200 to 300 mm band misses the left skin. The inside sensor therefore goes on the inside face of the fixed front panel FC, in the 29 mm between the head's reach and the skin; it moves if the chuck's measured place moves the band. Its cable stays out of the box's lift-out sweep (up to h 335 across the box's width): up FC to the front middle member's top face (h 355 to 400), along it, down the right chase, through a split seal in the corner baffle and along the rear chase to UB. P-DP-IN sits in the rear chase behind the box, in still air away from the inlet, so its tube to UB is short; its dead end at about 0.26 m/s reads about 0.04 Pa of dynamic error, negligible against the filter's drop (control box lead).

| Port | Envelope | Faces | Cable or tube | Check |
| --- | --- | --- | --- | --- |
| S-IN | X 280..321, Y -23..-11, h 170..211, on FC's inside face | +X, away from the bowl | UART to UB, about 1.9 m by the route above (the hub builder checks the length) | 202 from the bowl's edge (200..300); 10 clear of the head; 525 from the inlet |
| S-TRH | X 325..345, Y -23..-13, h 170..190, on FC's inside face beside S-IN (about 20 x 20 x 10, ASSUMED: part not chosen) | +X, away from the bowl | the inside T/RH (#239 `tenc`, `rh`), bundled with S-IN's cable on the same route to UB, about 1.9 m (too long for plain I2C0) | 10 clear of the head; 527 from the inlet |
| P-DP-IN | X 940..960, Y 529.6..539.6, h 300..320, a tube end clipped to RR's inside face in the rear chase, above the box | -X, along the skin, across the flow | dpfilt's downstream tube, about 0.45 m to UB | out of the lift-out sweep; 540 from the inlet |
| S-OUT | X 440..481, on RL's outside face, h 160..201 | down | UART through P-SENS and the rear chase to UB, about 0.4 m | 20 from the FFU |
| P-DP-PLEN | a tap on the FFU's plenum; bulkhead in RL at X 430, h 260 | | dpfilt's upstream tube, about 0.35 m to UB; coil it to match the 0.45 m work-area tube | 5 from the FFU zone |

**Why the filter and not the enclosure.** The enclosure runs at about 0.8 to 1.1 Pa, computed (section 9); the sensors lead worked from the earlier uniform estimate of 0.14 Pa. The SDP810-125Pa's zero-point accuracy is 0.08 Pa (sensors lead, from its datasheet), a large share of the earlier figure and still about 10 % of this one; a 0.13 m/s draft at a port adds 0.01 Pa, and room pressure moves more with HVAC and doors. So the sensors issue drops the enclosure-to-room dP and reads the filter's drop, tens to hundreds of Pa at 40 CFM, against which the enclosure's fraction of a pascal is negligible. The sensors side flags `filt low` and `filt high` against commissioning thresholds; neither stops a run.

The SPS30 is a trend sensor only: it cannot resolve class 7.

## 12. Rough bill of materials (cheapest option, prices not read)

| Item | Quantity | Rejected and why |
| --- | --- | --- |
| 1/8 in clear cast acrylic, 24 x 24 in | 8 sheets (1.50 m2 of skin; the rear cap and baffles from the offcuts) | polycarbonate: dearer for no gain here; corrugated plastic: opaque, the operator watches the run |
| Closed-cell foam gasket tape, about 3 mm compressed | the panels' edges on members and spacers | Misumi HSCP3H EPDM clamp: untested with 3.18 to 3.56 mm acrylic, needs each panel cut to its member window, price not read; HSCKF5 slot covers: the panels cover the outer slots |
| M5 screws and roll-in T-nuts; knurled M5 thumb screws for FL, FR, RR, R | per panel | McMaster 4072N22 hangers and McMaster panel seals (made for 5 mm slots; seals go in before assembly) |
| Spacers 60.8 mm (rear) and 106.2 mm (left and right, to the side plane) | at the rear and side members' slots | a second frame behind the box: more 2020 for the same chase |
| 2020 for posts, roof ring, roof cross bar and tie struts | 8.92 m in seven 1500 sticks: four 1110.4 posts from the bench, roof ring 2 x 1207.8 and 2 x 458.8, one 458.8 roof cross bar and eight 86.2 tie struts to the gantry's corner posts (`TieStruts`), as the tent's cut list 17-31 to 17-35; with corner brackets from the box's kit | steel rod: needs its own clamps and corners |
| Anti-static clear film, about 0.3 mm | 3.03 m2 before hems, two zips | 6 mil polyethylene drop cloth: cheapest, but it charges and pulls dust onto itself; any film is bought only after its 365 to 405 nm transmission is known |
| Hook-and-loop strip | about 3.4 m for the film's seal on the front top member, the rear chase cap and the side skins' top edges | magnetic strip: the members are aluminum |
| Fan-filter unit, EN 1822 H13, about 40 CFM at its filter's pressure drop, 110 VAC | 1 | house compressed air (ADR-0032); a consumer purifier filter labeled H13 without an EN 1822 test |
| Collars P-MAINS, P-PSU (printed or bent sheet, foam gasket) | 2 | |
| Split cable-entry seals (50 mm) | 3 (P-UF, P-LF, P-SENS) | desk grommets with slit bases: they leak |
| Push-in bulkhead union for 4 mm OD tube | 1 (P-AR) | |
| Cable gland, M16, with strain relief | 1 (P-VALVE) | a split seal: the coil cable has no connector to pass |
| Bulkhead fitting for the plenum dP tube | 1 (P-DP-PLEN) | |
| Capped 50 mm duct stub | 1 (P-EXT) | |

## 13. Operating rules

- The HEPA fan runs whenever the box has mains after Q0. No wet film is out with the fan off.
- Open F-STO and F-SYR only with no wet film out.
- Box lift-out, in this order (control box lead, 2026-12-02; the box side is `docs/wiring/interface.md`): unplug the mains cord; free the 110 VAC door cable at the operator panel (S1, H1), since it is wired to X1 inside with no connector; take the two prep towers out upward through F-STO and unplug the UL and ULM beam plugs into the strip; take off RR and R, unplug the UB, LB and UR inline pairs and the gantry PE trunk, and take out the two bracket screws in the right middle member's top face (ADR-0036: the box's only mount, two brackets at the right lower posts); take off P-PSU, P-MAINS and FR, and unplug UF's and LF's inline connectors outside FR and the Mega USB at its far end; then lift 25 (`LiftL`) and slide the box forward under the front middle member.
- **Mount the right middle member at h 102.13 to 103.63 (its top face at 122.13 to 123.63): at or up to 1.5 above its drawn height in the bracket slots, never lower** (#419, `RightMemberMount`, agreed by the control box and enclosure leads, 2026-12-07; #350's assembly sheets 5 and 7). The box's height is fixed by its feet and the member is what floats in the slots. With the box's foot settle of up to 1, the gap from P-PSU's opening (h 100.54 drawn) to the member's bottom face stays 1.59 to 4.09, where the 6 mm foam strip seals at 32 to 74 % compression. Lower, the foam is crushed, and below h 100.54 the member covers the PSU vent.
- **Vacuum under the box at every lift-out** (#419): the pocket under its feet (h 0..12.954) is closed only by the brush on its left side (`BoxBrushSeal`), so dust that settles there leaves only then.
- After any panel or flap was open, wait 3 min (174 s for 100x, rounded up) before a wet step.
- Nothing is stored on the tent's roof; the outlet stays clear.
- **No left side member in the lid band** (`LeftSideBandClear`, h 295..338; owner 2026-12-04, #365): no left side member is recalled there, and any found is moved out of the band, since the C2 lid parks through the frame's left face at that height.

## 14. Owed measurements, in the order they unblock work

In by tape on 2026-12-03 (#348): the gantry's outer width and the machine X of its outer and inner faces, the front top member's height, the side 2040s' height, the syringe tower's top and X, the Y steppers' overhang, and the outer depth as a cross-check. Decided the same day: no feet under the gantry (`GantryFootH` 0); on 2026-12-07 the owner put the control box back on rubber feet (`BoxFootH` 12.954, #350). The head's h datum is settled with them: the owner's heights "above the table" are above h 0.

1. **The storage strip's machine X** (not a reading): the storage lead sets `StripLeftMachineX` to about 256 in the storage interface's revision D (#281), which puts the box against the right members. Settles the box, right chase, F-STO and side-spacer checks (4 owed checks rest on it). `FrontBoxX0`, `RearBoxX0` and P-DP-IN follow the box, so they move with it. Once the box is built, **its X in the gantry**: the gap from its right panel's screw heads to the right members' inner face.
2. **The right middle member as set** (#350): its height once the owner has moved it (h 102.13..122.13 in `tools/draw_wiring.py`, at or above P-PSU's opening, section 13) and its inner face from the box's right panels (`MountPlay` 5.9, low end 5.4, PROVISIONAL), which P-PSU's top edge and its foam strips rest on.
3. **The Y steppers:** the bottom of each Y end plate and of its motor, and the plate's top, as heights, and the Y range the motor sweeps (whether it comes within 10 of the outboard posts' Y or within 25 of the front and rear film).
4. **Free bench width** beyond each side plane, to the nearest neighbor: the instrument cabinet on the left (Y2) side, the operator display's arm pole on the right (Y1) side; and behind the bench. The left needs 150 from the skin for the valve zone, with the cylinder and regulator beyond; the rear 300 for the FFU and a hand at P-MAINS; the right 100.
5. **Member heights on the left and right faces**, any side middle member, and the side 2040s' plan: the left 2040's inner face measured from the Z center at X0, to confirm that the post and the rail are flush (the Gripper-B warning rests on it). **The X beam's left end:** the inboard X and the heights of its corner brackets and the X endstop, above the side 2040 (Gripper-B's camera bridge band).
6. **What moves with Z above the head top** (the 52 over the C-collar is a placeholder; a Z extrusion sliding through its carriage rises above the head at Z0) and **the overhead shelf's height** against the roof at h 1130.4.
7. **The X beam, carriages and rails**: their highest points and plan extents, and how far the Y carriages stand out from the side top members. **The X and Y chains**: position, loop radius, highest point. **A service park position** for the X beam, rails and carriages at a Y clear of the P-ULM hand path and of the prep towers' plan (the storage rule parks the head only); owed jointly with the head lead.
8. **The chuck's place and height** (the head interface's owed values; the head lead adopts the measured syringe X 114.3 and top 1080.4 in #349) and **the spin coater lid and UV arm**: **C2's stops at both ends, rigid at the chuck end** (#236; the as-built lid has a light bump stop at its open end and no known stop at its cure end, where 32 deg is reserved), a low-priority check of **the left side members against the owner's full machine scan** (the rule `LeftSideBandClear`, section 13, keeps h 295..338 free of them), **parts above the lid's top plate**, which must stay under h 342 where the lid passes under the back center member (3.9 left over the plates), the lid's plan angle per servo degree (about 1.06 today), **the basin rim's height** (276.2 taken from the stacking, for the basin envelope), **the top plate's thickness and the diffuser's PC4-M10 fitting height**, the #236 UV arm's swept volume, and **the spin coater module's lift height** for its lift-out, from #302; **the chuck's Y** (the head lead's), which sets the cure position. The owner read the chuck top at about h 235 (head interface: 140); the basin envelope's base moves with it once #349 lands. In since 2026-12-04: the lid's plate gap (38.1), diameter (241.3), its vertical pivot (X 127.0, 31.8 in from the rear), the stowed lid (centre X 298.4, 88.9 in from the rear; max X 419.9), the open bump stop (about 50.8 behind the rear face), its bottom (60.3 over the chuck top), the +X park side, and the module's 203.2 diameter and 176.2 height. **Which side of the barrel the B post stands on**, seen from the front (`USign`): the syringe swap's pass rests on it. The inside sensor's place follows the chuck.
9. **The PSU fan**: direction, diameter, rated flow.
10. **The IEC inlet part** (its flange and cut-out).
11. **The argon valve**: body size and port threads, and the regulator outlet's tube size.
12. **The barrel's removal path**: the owner shows it once.
13. **The tent film's** transmission at 365 to 405 nm.
14. **An action, not a reading:** lower J_MAX_POS to the measured B at a dose (the head interface's warning); the syringe block's pass here holds only then.

**A note, not a measurement:** the X_MIN endstop could probably move a few cm toward -X (owner). If it moves, set `XZeroShift` (section 3).

## 15. Commissioning test (later, not in this interface)

At commissioning and at every filter change, read the face velocity at the FFU's opening with a hand anemometer and record it. It catches a weak fan on a partly loaded filter, which `filt low` and `filt high` cannot tell apart (#333).

One ISO 14644-1 classification with a borrowed 0.1 CFM (2.83 L/min) particle counter at >= 0.5 and >= 5 um, at rest and in operation. At class 7 and >= 5 um (2930 per m3, Table 1) each location needs at least 20 / 2930 m3 = 6.8 L (Annex A), 2.4 min. ISO 14644-1 Table A.1 sets the number of locations from the floor area (about 0.55 m2 here); check the table before the test.

## 16. Checks the generator runs

- The parser read the head numbers as the head generator holds them; the reach band, the mast and the strip's machine X agree across the head and storage interfaces.
- The measured top member against the h 420 design frame; the head's swept tiers inside the measured frame (the head interface's margin, with the head lead's reach by band in the text) and the skin (10); the box inside the right and left members.
- Every keep-in inside the skin below h 420 and inside the tent above it, except the stale storage camera placeholder, with the measured syringe tower, the Y steppers and the side 2040s; the roof 50 over the measured syringe tower and under the overhead shelf; the Y steppers 10 in Y from the outboard posts; the module's feet against `tools/draw_wiring.py`'s; the lid's swept slab against the gantry members and the box, and against the storage keep-ins at both strip positions (a CONFLICT, #365); the spin coater module with its basin through FL.
- The storage flap over the P-ULM hand path and the prep towers, clear of the right front post, and a park position for the hand path; the syringe swap opening and the B post's side of the barrel; RR and R over the chases; the box's lift-out sweep against every fixed part.
- The gantry on the bench and the box on its feet (`GantryFootH` 0 against `tools/draw_wiring.py`'s lower members, `BoxFootH` against its `FootH`), and the lift-out lift inside the lift band with `LiftMargin` at both ends.
- Chase depths at UB, LB and UR; where each box entry opens; the box's back in the back members' plane (its frame inside the back lower member's inner face, 0.15 over `InnerDepth` 458.79, which predates the owner's gap tape of 460.85..460.90; its trimmed panels above that member, its top under the back center member); the brush seal under the box inside the left panel's screw-head envelope, down to the bench, along the frame's depth between the lower members; the storage interface on the same feet as the box (`StorageFeet`, OWED before #421); P-PSU's foam strip compression over the `MountPlay` range.
- The collars against the members: no member across a collar's opening at any setting or settle (FAIL: the notched sleeve is parked), no sleeve wall in a gantry member, corner post or side 2040, and each sleeve sliding out away from the box past every member on its face; a member-closed edge is OWED while the box stands past that member (today's `StripLeftX`).
- The box's right-face screw heads, button heads and UR grommet flange against the P-PSU sleeve (FAIL, both move with the box) and the right skin (OWED on `StripLeftX`), and the foam on the right middle member's inner face over the button heads under it.
- Pass-throughs clear of the members and of each other (a member-closed collar edge filled by `CollarEdgeFoam` inside `CollarEdgeFoamWork` over the member's setting band and the box's foot settle), each in one panel zone; the inlet and the outlet.
- Every enclosure solid against every keep-in solid.
- The sensing ports: S-IN's distance to the bowl and its height, S-IN, S-TRH and P-DP-IN out of the head and the storage keep-ins and away from the inlet and outlet, S-OUT near the FFU, P-DP-PLEN beside it.
- The outflow by height with the stack effect, the largest outlet, the heat limit, the least FFU flow, the extraction limit, the open storage flap, the PSU fan's direction, heat, recovery, settling, the commissioning sample.
- Each panel zone in one panel with 2 mm kerf; the 2020, film and acrylic quantities.
- Free room on each side.

The STEP holds one named solid per skin zone, collar, tent part, the rear chase's cap and baffles, opening, chase, pass-through, sensor envelope and outside zone (FFU, argon valve), the gantry members and side 2040s as reference (`Ref_`), and every keep-in it was checked against (`Keep_`, the Y steppers included).

## 17. Not covered

- The panels', collars' and tent's part design: one builder per part after this merges.
- Connecting P-EXT to any exhaust.
- The box's own heat budget and an upper-bay outlet (#331).
- The sensors' firmware, Run Log fields and the `filt low` and `filt high` flags (#333).
- UV leakage at the lid seam (#104); the tent film is not a UV safety layer.
- The argon valve's bracket (a later part issue) and the fan-fail action on the argon valve (section 8).
- The sensors themselves, their brackets and the hub's tube and cable entries into the box (#333 and the control box lead).
- The HEPA fan's 110 VAC branch: its fuse, its gland in the mains span and the wiring sheets are the control box lead's change.
- A door switch: not required (ADR-0032).
