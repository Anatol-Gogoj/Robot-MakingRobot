# Enclosure interface (v20261202-A)

This file states the interface of the RMR's filtered enclosure (issue #332, [ADR-0032](../adr/0032-filtered-enclosure-rigid-skin-tent-and-hepa-displacement.md)). The numbers live in [`tools/enclosure_interface.py`](../../tools/enclosure_interface.py), which imports nothing from FreeCAD. [`tools/build_enclosure_interface.py`](../../tools/build_enclosure_interface.py) builds `CAD/17_enclosure/17-00_Enclosure_interface_v01_envelope_ref.step` from it and writes `17-00_Enclosure_interface_v01_checks.txt` there. Run it with FreeCAD's console:

```
"C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_enclosure_interface.py
```

Every table below repeats the module. If a number here and the module differ, the module is right and this file is stale.

**State:** every position rests on photo estimates and assumptions. The generator reports 0 failed checks and 35 owed: each owed check names the assumed value it rests on, and section 14 lists the measurements that settle them. No enclosure part is drawn until the owed checks of its face pass.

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

A failed check reads **FAIL** when all its inputs are MEAS, CAD, INTERFACE or DERIV, and **OWED** when one is ASSUMED, PHOTO or PROVISIONAL. A DERIV or INTERFACE value computed from weaker inputs takes the weakest of their tags. A check names only the inputs of the axis that failed. The generator exits non-zero only on a FAIL.

## 3. Frame

- **X** is machine X (+ to the right).
- **Y** runs from the front lower member's inner face toward the back. It is the storage interface's strip y.
- **h** is the height above the table: the plane of the gantry's lower members' and the control box's undersides, as in the head and storage interfaces. The bench top is `FootH` (12.95, the 0.51 in rubber feet of `tools/draw_wiring.py`) below h 0.
- The head axis's Y band is the storage interface's reach band, Y 93.69 to 293.69, whichever end Y0 is. Machine Y converts with the head interface's `YZeroAtBack` (True, ASSUMED).

## 4. Owners

| Volume | Owner | Read from |
| --- | --- | --- |
| Skin, chases, collars, tent, openings, pass-throughs, inlet, outlet | enclosure lead | this interface |
| Head swept volume, syringe block, chuck and bowl, B chain | gantry head and dispense lead | `tools/build_head_interface.py` (`EnvB()`, `Obstacles()`) |
| Storage keep-ins, payload zones, the P-ULM hand path, the strip | storage lead | `tools/stowage_interface.py` (`KeepIns`, `PayloadZones`, `AccessPaths`) |
| Control box, its entries, PSU vent, mains span, lift-out | control box lead | `tools/draw_wiring.py` through the module |
| Lid and UV arm swing, argon line and valve, extraction port use | spin coater lead | `LidModel`, `ValveZone` here (ASSUMED until #302) |
| Sensor probes, their cables and tubes | sensors lead | issue #333; envelopes in section 11 (PROVISIONAL) |

## 5. Envelope

### Gantry frame (reference, not part of the enclosure)

| Item | Value | Tag |
| --- | --- | --- |
| Members | 2020, 6 mm slot | MEAS |
| Inner depth (Y) | 0 to 458.79 (18 1/16 in) | PROVISIONAL: the box needs 463.35 between the members (ADR-0015's open item) |
| Outer width (X) | 1000 | ASSUMED (owner: about 1 m) |
| Right members' inner face | X 967.775: the box's right frame face 959.6 + panel 3.175 + screw heads 5 | ASSUMED |
| Outer X, Y | X -12.2 to 987.8, Y -20 to 478.8 | DERIV |
| Front members (h) | lower 0..20, middle 335..355, top 400..420 | MEAS (`GantryMembers`, ADR-0015) |
| Back members (h) | lower 0..20, center 342..362, top 400..420 | MEAS |
| Side members (h) | lower 0..20, top 400..420, no middle | ASSUMED |

The storage strip starts at machine X 350 (`StripLeftMachineX`, the owner's belief) and the box at X 616.7 (frame face) to 959.6, Y 3.175 to 460.175.

### Rigid lower skin

1/8 in clear cast acrylic screwed to the members' outer faces with M5 into roll-in T-nuts, on a 3 mm foam gasket tape (ASSUMED part). It runs from the bench (h -12.95) to the top members' top face (h 420). A foam or brush strip under each bottom edge seals it to the bench; the gantry's feet are not sealed.

| Face | Inner face | Mounting |
| --- | --- | --- |
| Front | Y -23 | on the front members' outer face |
| Rear | Y 513.79 | on 35 mm spacers off the back members' outer face (478.79) |
| Left | X -15.2 | on the left members' outer face |
| Right | X 1012.8 | on 25 mm spacers off the right members' outer face (987.8) |

Skin footprint outside: X -18.4 to 1015.9, Y -26.2 to 517.0.

**Chases.** The box's back panel (Y 463.35) and right panel (X 962.775) face the skin across 50.4 and 50.0 mm of clear chase (`ChaseClear` 50, PROVISIONAL, control box lead). That depth holds at UB, LB and UR, which sit between the members; at the members' own heights the chases are only the spacers deep (35 and 25). UB, LB and UR open into the chases, so their cables stay inside the enclosure.

**Chase caps and baffles.** The rear chase runs the full width and doubles as the HEPA inlet's plenum. A 1/8 in strip caps each chase's top at h 420 (the tent film seals on it). In the rear chase a strip at the back center member's height (h 342..362) and a strip closing its right end keep the HEPA air from rising straight to the roof: it enters the work area only between the back lower and center members, below h 342.

**Panel zones.** Each fits one 610 x 457 panel (the 18 in laser bed by the 24 in sheet). A builder may split a zone but never moves its edges.

| Zone | Face | X or Y | Kind | Use |
| --- | --- | --- | --- | --- |
| FL | front | X -18.4..253.5 | hand | syringe swap: a hand each side of the C carriage, from the front |
| FC | front | X 253.5..590 | fixed | the storage strip's front (storage loads from above); S-IN inside |
| FR | front | X 590..1015.9 | hand | the box's lift-out (ADR-0015); carries P-UF and P-LF |
| RL | rear | X -18.4..588 | fixed | the HEPA inlet, P-SENS, P-DP-PLEN, S-OUT |
| RR | rear | X 588..1015.9 | hand | the chase behind the box; P-MAINS; P-DP-IN inside |
| L | left | Y -26.2..517.0 | fixed | P-AR, P-VALVE, P-EXT |
| R | right | Y -26.2..517.0 | fixed | P-PSU, which comes off by hand |

Each zone is 433 tall (h -12.95 to 420) and, with 2 mm for kerf and edges, fits one sheet. A hand panel holds with knurled M5 thumb screws in the same T-nuts: no tools. The skin takes seven 24 x 24 in sheets, one per zone; the caps and baffles come from the offcuts.

### Tent

| Item | Value | Tag |
| --- | --- | --- |
| Posts | four 2020 on the frame's four corner posts, h 420 to 980 (560 long); the generator checks each stands on one | INTERFACE |
| Roof ring | 2020 at h 980..1000 in the frame's outer faces (2 x 1000, 2 x 459) | INTERFACE |
| Roof height | h 1000 | ASSUMED: 72 over the syringe block's top (928, PHOTO); the overhead shelf must clear it |
| Film | clear anti-static film, about 0.3 mm, outside the posts in the frame's outer faces, and over the roof; its bottom edge seals on a hook-and-loop strip along the top members' top faces (front, left) and the chase caps (rear, right) | ASSUMED part |
| Clearances | film 25 from anything inside it, roof 50 over the highest part | INTERFACE |
| Gantry tall parts | rails, X beam, carriages, X and Y chains: inside the frame's inner plan below h 600 | ASSUMED |

2020 cut list: 5.16 m. Film: 2.24 m2 before hems.

**Openings in the tent:**

| Name | Where | Closure | Use |
| --- | --- | --- | --- |
| F-STO | front X 350..608.5, h 420..1000, and the roof over X 350..608.5 back to Y 440 (the strip to the box's screw heads, and the P-ULM hand path's back edge) | two-way zip, L-shaped flap rolled up to the ring | storage loading over the front top member; the lift-out hand path to P-ULM |
| F-SYR | front X 7.8..253.5, h 420..1000 (clear of the corner post) | two-way zip | syringe swap above FL |
| Outlet | roof X 700..800, Y 200..300 (100 cm2) | open grille in a rigid frame, no flap | the air's way out; sized by the stack effect (section 9) |

## 6. Keep-ins and what the generator checks

Everything inside stays inside the skin's inner faces below h 420 and inside the tent (25 to the film, 50 under the roof) above it. The head stays 10 from the skin (`HeadSkinClear`). The generator also intersects every enclosure solid with every keep-in solid.

| Keep-in | Source | Result |
| --- | --- | --- |
| Gripper-B swept: each tier over X 0..770, the head's Y band and the whole Z travel; mast r 50 to h 560 | head interface | OWED: the head reaches X -87.7 at X0, and the left skin is at X -15.2 and the tent film at X -12.2 |
| Syringe block, B post, B column, swept over B 0 to the head interface's B at a dose (271, PHOTO +-56) | head interface | pass, but only once J_MAX_POS (295 today) is lowered to the measured B at a dose, the head interface's warning; at 295 the B post's bottom reaches h -33, under the bench (section 14) |
| B chain placeholder | head interface | OWED: Y -92 to 73 crosses the front skin (UNMEAS place) |
| Chuck, bowl | head interface | the bowl reaches X -15.5 (chuck at X 111, ASSUMED) |
| Spin coater lid and #236 UV arm: 30 to 135 deg reserved (the arm deploys by overtravel to about 130 and a cam lowers it into the bowl; M280 has no clamp, so the lid's stops are the limit); r 146.5 about the chuck, from the chuck top (h 140) to rim + 313 | `LidModel` (ASSUMED until #302) | OWED for the same reason |
| Storage keep-ins and payload zones (bounding boxes, cuts ignored) | storage interface | all pass |
| Control box and its lift-out sweep | box numbers | pass |
| Gantry tall parts: inside the frame's inner plan up to h 600 | `GantryTallTop` (ASSUMED) | pass: rails and carriages guided on the top members may reach the frame's outer faces, where the film hangs, but not past them (`TallGuidedClear` 0); free-moving parts keep 25. How far the Y carriages stand out is owed |
| Storage camera keep-in (placeholder up to h 450, Y to 455) | storage interface | OWED: 23.8 to the film at Y 478.8 (25 wanted); the camera has moved to the head |

**The X conflict.** The head's swept volume needs the frame's inner faces at X -89.7 or less and X 859.7 or more (with the head interface's 2 mm margin). The box already touches the right members (their inner face at StripLeftX + 617.775), so a gap there only makes it worse. With the frame 1000 wide outside, the head fits only if the strip's machine X is 241.9 to 252.5, not 350; with StripLeftX 350, the frame must be at least 1097.5 wide outside. 28 of the 35 owed checks rest on these values. Measuring the gantry's outer size and the machine X of its inner faces (section 14, first item) settles them.

## 7. Access and service paths

| Path | What opens | Check |
| --- | --- | --- |
| Storage loading | flap F-STO; the hand goes over the front top member (h 420) | pass |
| Storage lift-out hand path to P-ULM (X 506..606, Y 340..440, h 215..500) | flap F-STO; the head parked clear | under the flap, meets no enclosure part: pass. It passes h 420..500, where the rails, X beam and chains are: OWED until a service park position is set |
| Syringe swap: the C carriage from the front at any B, a hand (100) each side | panel FL below h 420, flap F-SYR above | open: pass. The hand reaches in between the front members (h 20..335 and 355..400 with FL off, above 420 with F-SYR open). The left hand (from X -31.5) passes the left members' inner face (X 7.8): OWED |
| Box lift-out (lift 33 to 47.4, slide forward, ADR-0015) | panel FR, collars P-MAINS and P-PSU off | the sweep X 608.5..967.8, h to 335 meets nothing fixed: pass |
| Mains switch Q0, the IEC cord | from the room, inside collar P-MAINS | the collar opens 139 x 66; where Q0 sits in it is not known (`MainsCuts` is None), and a whole hand does not fit |

Barrel removal: how the barrel leaves the adapter is owed (section 14).

## 8. Pass-throughs

| Name | Face, position | Size | Seal | Carries |
| --- | --- | --- | --- | --- |
| P-MAINS | rear, X 800.6..939.6, h 21.6..87.6 (the box's mains span `MainsSpan`, lower back window) | collar 139 x 66, 50 deep, 1.2 wall | gasketed collar from the rear skin to the box's lower back panel; room air inside | IEC inlet cord, Q0, the M20 door gland, the HEPA fan's feed (a new gland in the span: control box lead), the back PE stud |
| P-PSU | right, Y 26.2..266.2, h 21.6..87.6 (`PsuVentSpan`) | collar 240 x 66, 50 deep, 1.2 wall | gasketed collar from the right skin to the box's lower right panel; off by hand from outside | the PSU fan's exhaust and the box's heat |
| P-UF | front, X 726.7, h 184.29 | 50 | split cable-entry seal in FR | Mega USB, Pi GPIO, camera USB; the bench laptop's USB |
| P-LF | front, X 746.7, h 54.59 | 50 | split cable-entry seal in FR | Pi 5 V, screen 12 V, the E-stop loop |
| P-AR | left, Y 340, h 120 | 10 (ASSUMED) | push-in bulkhead union for 4 mm OD tube (PROVISIONAL, spin coater lead) | argon from the valve outside to the #251 lid diffuser |
| P-VALVE | left, Y 390, h 120 | 16 (M16, ASSUMED) | cable gland with strain relief | the argon valve's coil cable from the pin 42 relay |
| P-SENS | rear, X 500, h 120 | 50 | split cable-entry seal | the outside SPS30 and T/RH cable (#333) |
| P-DP-PLEN | rear, X 430, h 260, beside the FFU | 10 | sealed bulkhead fitting | the tube from the FFU's plenum tap to the SDP810 (#333) |
| P-EXT | left, Y 270.7 (the chuck's Y), h 200 | 50 | capped duct stub | reserved: local extraction at the bowl (section 9) |

The positions of P-MAINS, P-PSU, P-UF and P-LF follow the box entries; P-AR, P-VALVE, P-SENS, P-DP-PLEN and P-EXT are ASSUMED. Every pass-through misses the members behind it and lies inside one panel zone, 10 from its edges. The collars' openings start 1.59 above the lower members' top face. Where a sleeve crosses a lower member it has no bottom wall: the member's top face with a foam strip closes it, so no wall cuts into the member; elsewhere its walls are 1.2 thick (printed, or thin sheet). Face u runs from the box's left face on the front and back walls (`tools/draw_wiring.py`, the comment above `PanelWall`).

### Argon line and valve

Proposed by the spin coater lead; the owner has not confirmed the valve outside.
- **Line order on the -X side:** cylinder, regulator, valve, bulkhead P-AR, with room for the 4 mm push-in and a short tube.
- **The valve** (normally closed) has no mount today; it sits loose on the table. Its mount is reserved outside the left skin, next to P-AR: 100 out from the skin, Y 320..440, h 60..200 (`ValveZone`, ASSUMED). The bracket is a later part issue. Its body size and port threads are owed (#251 already asks for the outlet thread).
- **Coil cable:** from the pin 42 relay in the box out by UB, along the rear chase (tied to the back members where it crosses the HEPA inlet's air) and out through P-VALVE, about 1.0 m.
- **Inside:** 4 x 2 mm PTFE from P-AR along the left side to the back, then with UB's lid cables to the lid hinge, with a loop at the hinge axis; PU is acceptable at that crossing (#251). Flow 2 to 5 L/min. 2 m of tube holds pi x 1^2 x 2000 = 6.3 mL, about 0.19 s at 2 L/min.
- **Open item, not designed here:** argon is 1.38 times as dense as air and pools low if the fan stops. The fan-fail signal (`filt low`, #333) closes the argon valve or at least annunciates: software only, category 2 at most. The firmware already drops the valve relay on boot, `M112` and a motor-power loss (#131).

## 9. Air

**Supply.** One fan-filter unit with an EN 1822 H13 HEPA filter, 40 CFM (0.01888 m3/s) at the design point, outside the rear skin, low on the left. Its outlet enters the rear chase through a 300 x 240 opening (X 100..400, h 60..300, between the back lower and center members): 0.26 m/s at the face. The rear chase, capped and baffled (section 5), spreads it along the back below h 342. House compressed air does not feed the enclosure.

**Why low at the back and out at the roof.** Clean air rises past the spin coater and the storage first, then past the rails and chains, and leaves at the roof with the heat. A top-down supply would carry the rails' and chains' particles down onto the film.

**Outflow by height (displacement with the stack effect).** The target is at least 0.2 m/s outward through every opening (ISO 14644-4 Annex A's displacement concept, "> 0.2 m/s"; the clause is not yet checked against the standard). The air inside is warmer than the room, so the inside-minus-room pressure grows with height by g rho dT / (T + dT) per meter. A large roof outlet would hold the roof near room pressure and leave the low leaks drawing room air in at film height. The generator solves the pressure at the bench that passes the net flow, Q = sum of Cd A sqrt(2 dp(h) / rho) over the openings, and checks each opening.

| Term | Value | Tag |
| --- | --- | --- |
| HEPA supply Q | 40 CFM = 0.01888 m3/s | INTERFACE |
| Drawn by the box's PSU fan to the room | 10 CFM = 0.00472 m3/s | ASSUMED |
| Heat inside | 150 W: the air warms 6.6 K, and the pressure grows 0.259 Pa per meter | ASSUMED |
| Outlet grille, h 1000 | 100 cm2 (100 x 100) | INTERFACE |
| Leaks (area, height) | bench seal 16 at h -13; split seals, bulkheads and glands 18 at h 120; panel seams 5 at h 200; the film's seal 30 at h 420; zips 10 at h 700 | ASSUMED |
| Outflow | outlet 0.823 m/s; bench seal 0.718 m/s, the lowest | pass |
| Pressure | about 0.83 Pa at the bench to 1.09 Pa at the outlet: computed, not measured, and no sensor reads it (section 11) | |
| Largest outlet at 150 W and 40 CFM | 264 cm2 | |
| Most heat inside with every opening at 0.2 m/s | 995 W | |
| Least FFU flow with every opening at 0.2 m/s | 26.6 CFM, 67 % of the design flow: the `filt low` alarm (#333) must trip above it | |

- **The outlet's size** trades margin against pressure. At 196 cm2 the FFU could lose only 13 % of its flow before the bench seal fell under 0.2 m/s; at 100 cm2 it can lose a third (a loading filter, the FFU's own tolerance, a stronger PSU fan than assumed), and the pressure is still only about 1 Pa.
- **No flap on the outlet.** A 0.025 mm PET flap on a level grille needs m g / A = 1390 x 25e-6 x 9.81 = 0.34 Pa to lift, against 1.09 Pa there: it would open, and its resistance would raise the pressure at the low leaks a little. It is left out because nothing comes in through an opening that flows out, and with the fan off no wet film is out.
- **Storage flap open:** 2689 cm2 more, and room air comes in low (the lowest opening at -0.35 m/s). Open F-STO only with no wet film out.
- **Reserved extraction port P-EXT:** at most 0.00737 m3/s (15.6 CFM) may be drawn there and still keep 0.2 m/s out of every opening. Its inlet sits low in the bowl's trough wall, below the substrate plane, outside the 220 mm disk, tangential in the spin direction (spin coater lead; ASSUMED until #302). It is off during a spin, or draws less than the argon bleed then. Connecting it to any exhaust is not in this interface.
- **The box downstream** (agreed with the control box lead): the box draws work-area air through its top vents and cable slots; its PSU fan blows it to the room through P-PSU. The box is not the enclosure's relief. The HEPA fan runs from the box's switched mains after Q0, so it runs whenever the PSU fan does, and its flow stays above the PSU fan's. If the PSU fan blows into the box (`PsuFanOut`, ASSUMED out), P-PSU would feed room air into the work area: the owner reads the fan's arrow first.
- **Leak flow for the record:** Q = Cd A sqrt(2 dP / rho). At 5 Pa that is 3.7 CFM per 10 cm2.

## 10. Heat and recovery

- 40 CFM carries rho cp Q = 1.2 x 1005 x 0.01888 = 22.8 W/K. 150 W inside (ASSUMED: motors, UV lamp, lid LEDs) warms the work-area air by 6.6 K. The box's own losses leave with its air through P-PSU. This is an input to the box's heat budget (#331).
- Air volume 0.528 m3 (skin and tent, machine not subtracted): 129 air changes per hour. Well mixed, it clears 100x in ln(100) V / Q = 129 s after the tent is opened.
- The heat bounds the outlet's size (section 9): with the 100 cm2 outlet the bench seal keeps 0.2 m/s out up to about 995 W inside; a 196 cm2 outlet would hold only to about 280 W.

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
- **Filter dP (`dpfilt`):** the pressure across the HEPA filter, the FFU's plenum (between its fan and its filter) minus the work area, on an SDP810 on the hub. Low means the fan stopped or the flow dropped; rising means the filter is loading. The -125Pa or -500Pa variant follows from the clean filter's drop at 40 CFM, from the FFU's datasheet.
- **Work-area tap (P-DP-IN):** any still spot inside reachable from the rear chase, its opening across the local flow.
- **Routing (control box lead):** UF and LF leave the box toward the operator panel, outside the envelope. Every sensor cable and tube that starts inside enters the box through UB, by way of the rear chase.
- **Plenum tap (P-DP-PLEN):** a tap on the FFU between its fan and its filter (the FFU part provides it); its tube passes the rear skin through a sealed bulkhead. Both tubes run to the SDP810 in the box, about the same length (coil the shorter), with no kinks.
- **Outside SPS30 (S-OUT):** room air outside, near the FFU's intake, away from the outlet and the PSU exhaust.

With the assumed chuck (X 111, Y 270.7), the head's swept volume covers the whole interior from Y 6 to 381 at rim height, and the 200 to 300 mm band misses the left skin. The inside sensor therefore goes on the inside face of the fixed front panel FC, in the 29 mm between the head's reach and the skin; it moves if the chuck's measured place moves the band. Its cable stays out of the box's lift-out sweep (up to h 335 across the box's width): up FC to the front middle member's top face (h 355 to 400), along it, down the right chase, through a split seal in the corner baffle and along the rear chase to UB. P-DP-IN sits in the rear chase behind the box, in still air away from the inlet, so its tube to UB is short.

| Port | Envelope | Faces | Cable or tube | Check |
| --- | --- | --- | --- | --- |
| S-IN | X 280..321, Y -23..-11, h 170..211, on FC's inside face | +X, away from the bowl | UART to UB, about 1.9 m by the route above (the hub builder checks the length) | 202 from the bowl's edge (200..300); 10 clear of the head; 525 from the inlet |
| P-DP-IN | X 940..960, Y 503.8..513.8, h 300..320, a tube end clipped to RR's inside face in the rear chase, above the box | -X, along the skin, across the flow | dpfilt's downstream tube, about 0.45 m to UB | out of the lift-out sweep; 540 from the inlet |
| S-OUT | X 440..481, on RL's outside face, h 160..201 | down | UART through P-SENS and the rear chase to UB, about 0.4 m | 20 from the FFU |
| P-DP-PLEN | a tap on the FFU's plenum; bulkhead in RL at X 430, h 260 | | dpfilt's upstream tube, about 0.35 m to UB; coil it to match the 0.45 m work-area tube | 5 from the FFU zone |

**Why the filter and not the enclosure.** The enclosure runs at about 0.8 to 1.1 Pa, computed (section 9); the sensors lead worked from the earlier uniform estimate of 0.14 Pa. The SDP810-125Pa's zero-point accuracy is 0.08 Pa (sensors lead, from its datasheet), a large share of the earlier figure and still about 10 % of this one; a 0.13 m/s draft at a port adds 0.01 Pa, and room pressure moves more with HVAC and doors. So the sensors issue drops the enclosure-to-room dP and reads the filter's drop, tens to hundreds of Pa at 40 CFM, against which the enclosure's fraction of a pascal is negligible. The sensors side flags `filt low` and `filt high` against commissioning thresholds; neither stops a run.

The SPS30 is a trend sensor only: it cannot resolve class 7.

## 12. Rough bill of materials (cheapest option, prices not read)

| Item | Quantity | Rejected and why |
| --- | --- | --- |
| 1/8 in clear cast acrylic, 24 x 24 in | 7 sheets (1.37 m2 of skin; caps and baffles from the offcuts) | polycarbonate: dearer for no gain here; corrugated plastic: opaque, the operator watches the run |
| Closed-cell foam gasket tape, about 3 mm compressed | the panels' edges on members and spacers | Misumi HSCP3H EPDM clamp: untested with 3.18 to 3.56 mm acrylic, needs each panel cut to its member window, price not read; HSCKF5 slot covers: the panels cover the outer slots |
| M5 screws and roll-in T-nuts; knurled M5 thumb screws for FL, FR, RR | per panel | McMaster 4072N22 hangers and McMaster panel seals (made for 5 mm slots; seals go in before assembly) |
| Spacers 35 mm (rear) and 25 mm (right) | at the rear and right members' slots | a second frame behind the box: more 2020 for the same chase |
| 2020 for posts and roof ring | 5.16 m, with corner brackets from the box's kit | steel rod: needs its own clamps and corners |
| Anti-static clear film, about 0.3 mm | 2.24 m2 before hems, two zips | 6 mil polyethylene drop cloth: cheapest, but it charges and pulls dust onto itself; any film is bought only after its 365 to 405 nm transmission is known |
| Hook-and-loop strip | about 3.0 m for the film's seal on the top members and chase caps | magnetic strip: the members are aluminum |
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
- Before a box lift-out: take off P-PSU and P-MAINS from outside and panel FR; unplug UF's and LF's inline connectors outside FR.
- After any panel or flap was open, wait 3 min (129 s for 100x, rounded up) before a wet step.
- Nothing is stored on the tent's roof; the outlet stays clear.

## 14. Owed measurements, in the order they unblock work

1. **The gantry's outer size and position:** outer X and Y, and the machine X of its left and right inner faces at X0 and X 770. Settles the X conflict (28 owed checks).
2. **The box's X in the gantry:** the gap from the box's right panel to the right members.
3. **Member heights on all four faces**, the left and right sides too, and any side middle member.
4. **The C motor's top at B0** by tape (928 today from a photo chain), and **the overhead shelf's height**.
5. **The X beam, carriages and rails**: their highest points and plan extents, and how far the Y carriages stand out from the side top members. **The X and Y chains**: position, loop radius, highest point. **A service park position** clear of the P-ULM hand path.
6. **The chuck's place and height** (the head interface's owed values) and **the spin coater lid and UV arm**: hinge side, diameter, what stands on it, from #302. The inside sensor's place follows the chuck.
7. **The PSU fan**: direction, diameter, rated flow.
8. **The IEC inlet part** (its flange and cut-out).
9. **The argon valve**: body size and port threads, and the regulator outlet's tube size.
10. **Free room** left, right and behind the bench (the left needs 150 for the valve zone, with the cylinder and regulator beyond; the rear 300 for the FFU and a hand at P-MAINS; the right 100).
11. **The rubber feet**: confirm `draw_wiring.py`'s 0.51 in under the gantry's lower members too.
12. **The barrel's removal path**: the owner shows it once.
13. **The tent film's** transmission at 365 to 405 nm.
14. **An action, not a reading:** lower J_MAX_POS to the measured B at a dose (the head interface's warning); the syringe block's pass here holds only then.

## 15. Commissioning test (later, not in this interface)

One ISO 14644-1 classification with a borrowed 0.1 CFM (2.83 L/min) particle counter at >= 0.5 and >= 5 um, at rest and in operation. At class 7 and >= 5 um (2930 per m3, Table 1) each location needs at least 20 / 2930 m3 = 6.8 L (Annex A), 2.4 min. ISO 14644-1 Table A.1 sets the number of locations from the floor area (about 0.55 m2 here); check the table before the test.

## 16. Checks the generator runs

- The parser read the head numbers as the head generator holds them; the reach band, the mast and the strip's machine X agree across the head and storage interfaces.
- The head's swept tiers inside the frame (the head interface's margin) and the skin (10).
- Every keep-in inside the skin below h 420 and inside the tent above it; the roof under the overhead shelf.
- The storage flap over the P-ULM hand path, and a park position for it; the syringe swap opening; the box's lift-out sweep against every fixed part.
- Chase depths at UB, LB and UR; where each box entry opens; the box's back panel against the back members (ADR-0015's open 4.56 mm).
- Pass-throughs clear of the members and of each other (the collars' bottoms on the members, gasketed), each in one panel zone; the inlet and the outlet.
- Every enclosure solid against every keep-in solid.
- The sensing ports: S-IN's distance to the bowl and its height, S-IN and P-DP-IN out of the head and the storage keep-ins and away from the inlet and outlet, S-OUT near the FFU, P-DP-PLEN beside it.
- The outflow by height with the stack effect, the largest outlet, the heat limit, the least FFU flow, the extraction limit, the open storage flap, the PSU fan's direction, heat, recovery, settling, the commissioning sample.
- Each panel zone in one panel with 2 mm kerf; the 2020, film and acrylic quantities.
- Free room on each side.

The STEP holds one named solid per skin zone, collar, tent part, chase cap and baffle, opening, chase, pass-through, sensor envelope and outside zone (FFU, argon valve), the gantry members as reference (`Ref_`), and every keep-in it was checked against (`Keep_`).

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
