# Gantry head and dispense interface

Issue #274. This file is the contract between the gantry head (Gripper-A, Gripper-B), the fixed syringe block (B column, C plunger, tip cap) and everything that moves near them. Builders of #222 (Z limit), #243 (tip cap servo and UI), #7 (Y2 endstop), #4 (C endstops) and the keep-out gate read it. Changes to it go through the gantry head and dispense lead.

`tools/build_head_interface.py` is the source of every number below. It writes `CAD/16_head_interface/`: the two envelopes as STEP files (`16-01_Envelope_GripperA_v01_ref.step`, `16-02_Envelope_GripperB_v01_ref.step`), an assembly STEP, the head camera (`16-03_Head_camera_v01_ref.step`, section 13), an FCStd file and `16-00_Head_interface_v01_checks.txt`, which holds the inputs, the full zone tables and the gate test vectors. If this file and the generator disagree, the generator wins; regenerate and fix this file.

Owner decisions this interface follows (2026-11-28, issue #274):
- The syringe block is fixed to the frame over the spin coater chuck. Only B and C move.
- A firmware gate in `G0_G1.cpp` enforces the keep-out, and both UIs mirror it.
- A bare `G28` stops homing C.
- The syringe stays tip-down with a size 00 stopper cap (#243, #265).

## 1. Source tags

Every number carries one of these tags:

| Tag | Meaning |
| --- | --- |
| MEAS | Measured on the machine or the part. The note says who measured it and when. |
| CAD | Taken from a CAD model or another generator in `tools/`. |
| PHOTO | Photo estimate: the 2026-11-20 flip study (`dims.md`, kept local) or the machine values in `build_tip_cap.py`. |
| UNMEAS | Not measured. A placeholder lets the geometry build, and the checks that depend on it only warn. |
| DERIV | Derived from the others. The arithmetic is shown. |
| LIST | Taken from a vendor listing or data sheet (the head camera's parts, section 13). |

## 2. Frames

- **Machine (native):** X, Y, Z, B in mm, as Marlin holds them after homing. G92 and M206 offsets do not apply. The gate works in native coordinates, so a workspace offset cannot move a zone.
  - X and Y locate the head axis.
  - Z0 is the top of travel, and Z grows downward.
  - B0 is the syringe block up, and B grows downward.
- **Heights:** h is mm above the table.
  - The head top stands at `HeadTopAtZ0` = 508.0 at Z0. MEAS: the owner, 2026-11-16, measured 20.0 in to Gripper-A's C-collar on the Z extrusion.
  - At position Z the head top is at 508.0 - Z, and everything on the head moves with it.
  - Gripper-B's top is assumed to sit in the same place. UNMEAS.
- **Head frame** (the envelope STEPs and the head camera STEP): the head axis is on z, and z = 0 at the head top. Parts below the head top have negative z. x and y are the Gripper-B designer's: +x is machine -X and +y is machine +Y (section 13). Only the camera STEP depends on them; the envelopes are axisymmetric.
- **Stowage frame** (`build_mask_stowage.py`): x runs from the strip's left edge, and machine +X points right. y runs from the inner front wall toward the back. z = h.
  - The storage interface (#275) owns the transform to machine coordinates, through its named strip-left-edge constant. Until that lands, the generator uses the local placeholder `StripX0` = 350 (UNMEAS) and `YZeroAtBack` True. `StripX0` goes away when the generator imports #275's constant.
  - `YZeroAtBack` is MEAS since 2026-12-03: the owner found, seen from the operator's front, Y_MIN at the machine's rear and X_MIN at its left. So machine +Y runs toward the front.
- **Tip frame** (`build_tip_cap.py`, `dims.md`): the origin is the syringe tip end at B0.
  - u runs along the dispenser shelf toward the B post.
  - v runs across the shelf, along machine X.
  - z points up.
  - Machine Y = ChuckY + `USign` * u. The sign is UNMEAS.

## 3. Head envelopes, radius by height

Each envelope is a stack of tiers. A tier is a cylinder about the head axis. Each is axisymmetric. The owner confirmed on 2026-12-03 that the designer's +x is machine -X (section 13); narrowing a tier to its sectors is not done yet.

### Gripper-B (the size the owner will build)

**Datum: the pad bottom.** Gripper-B's primary datum is the bottom of its Ecoflex pad. It is fixed to the head: 117.2 below the head top, so 390.8 above the table at Z0, and 390.8 - Z at position Z. The ring face is derived from it, per ring state (see below): 3.8 above the pad bottom when seated (394.6 at Z0) and 5.9 above it when raised (396.7 at Z0). Every Gripper-B pose and floor in this file is stated as a pad-bottom height, with the ring face alongside. The zone checks run every pose in both ring states.

Source: Gripper-B envelope measured from the designer's assembly model (2026-11-16), published with the designer's OK (2026-11-28). The tiers use only these radii. The head's CAD is public in this repo since #519, with the designer's agreement: [`CAD/20_gripper_b/R210_redesign/`](../../CAD/20_gripper_b/R210_redesign/README.md) (CERN-OHL-S-2.0). For each solid, its largest radius about the head axis is applied over its whole height, so each step is conservative.

**Checked envelope** (the generator's tiers). P is the pad bottom, R the ring face: R = P + 3.8 seated, P + 5.9 raised. Some tiers are fixed to the head; the others ride on the ring and move with R.

| Tier | Mount | r | Above the pad bottom | Source |
| --- | --- | --- | --- | --- |
| mast | head-fixed | 50.0 | 117.2 to 169.2 | UNMEAS: whatever moves with Z above the head top. Placeholder from `build_mask_stowage.py` (MastTop 560, HeadMastR 50) |
| sensor | head-fixed | 87.7 | 67.2 to 117.2 | DERIV: the head sensor zone (section 13, #341), a full circle at the body's r 87.7. With the body tier below it, the envelope covers the zone from P + 28.8 to the head top; the two tiers do not overlap, so a refusal names the tier that causes it. It holds the carriages, spring tubes, chord pins and servo jig (CAD, r 60.05, 67.2 to 117.2). Its top is provisional: the zone runs on to the Z carriage, which the mast tier stands for until it is measured (#349) |
| body | head-fixed | 87.7 | 25.7 to 67.2 | CAD: body r 86.89 over its whole height. Racks r 83.74 retracted, plus 4.0 extended (as modelled), gives 87.7 |
| legs | ring-borne | 74.2 | R to R + 21.9 | CAD: three legs at r 74.18 (sectors of about +-8 deg); the ring is r 65.27 elsewhere. 21.9 = 113.4 - 91.5, the seated ring underside to the body's bottom |
| balls | ring-borne | 60.5 | R - 1.5 to R | CAD: the lobe hold's tangential pairs of 4 mm steel balls on the head's floating ring, at r 58.5 (`build_filter_cartridge.py` BallR, BallD, BallProtrusion). They are not in the designer's model, which has nothing but the pad below the ring face |
| pad | head-fixed | 40.0 | 0 to R | CAD: Ecoflex pad, r 40.0 |

**The gate uses the union of the two ring states**, because the firmware cannot know which state the ring is in. A pose planned for one state must still clear if the ring is in the other. Union per tier, above the pad bottom: pad 0 to 5.9; balls 2.3 to 5.9; legs 3.8 to 27.8; the head-fixed tiers as above. In the head frame (z from the head top): legs -113.4 to -89.4, balls -114.9 to -111.3, pad -117.2 to -111.3. Planned clearance, as in the tower and storage pick checks, runs each ring state at that state's own pose.

**Two rules, and where each applies:**
- **Firmware gate (every move):** the union of both ring states, per tier. The firmware does not know where the items are, so a pose planned for one ring state must still clear if the ring is in the other.
- **Offline clearance checks at work poses (the ring-floor rule):** the ring rests on the worked item, so the ring-borne tiers (legs, ball pairs) sit at R = max(P + 3.8, W), where W is the item's work face. The head-fixed tiers follow P. Under the literal union the ring would sit 2.1 inside the item, which cannot happen. With P = W - 3.8 (seated) or W - 5.9 (raised), R = W either way, so the ring-floor union is the worse of the two states, each at its own pose.

**Measured profile** (issue #274's radii, F = the seated ring face = pad bottom + 3.8), for reference:

| Band above the pad bottom | r | What |
| --- | --- | --- |
| 0 to 3.8 | 40.0 | pad |
| 3.8 to 27.8 seated, 5.9 to 29.9 raised | 74.2 | ring and legs (the checks use r 74.2 as a full ring) |
| 28.8 to 53.8 | 83.7 | racks, retracted (fixed to the head) |
| 53.8 to 67.2 | 86.9 | body (fixed to the head) |
| 67.2 to 117.2 | 60.0 | carriages, tubes, servo jig; top at the head top |

The checked envelope covers this profile at every height, in both ring states (checked). It is wider where it is conservative: it applies each solid's largest radius over that solid's whole height, so the body's r 86.9 (plus 0.8 for extended racks) starts at pad + 25.7, and it has no gap at pad + 27.8 to 28.8. The legs tier is checked as a full ring of r 74.2.

**Leg sectors (informative only, not used in any check):** three legs at 60, 180 and 300 deg in the designer's frame, each about +-8 deg wide, reach r 74.18. Elsewhere at that height the ring reaches r 65.27.

**The pad depth (3.8 or 5.9 below the ring face).** Both numbers are right. They describe two states of the ring.
- The ring couples to the legs through the kc1 magnets, and it can sit 2.1 higher on the head.
- In the assembly STEP the ring is seated: the ring underside is 113.4 below the head top, and the pad is 3.8 below the ring face.
- The designer's stacking preview shows the ring raised: the ring face is 111.3 below the head top, and the pad is 5.9 below it. The legs agree with this: 0.675 below the ring face there, 1.4 above it in the assembly.
- The pad bottom is the same in both states: 113.4 + 3.8 = 111.3 + 5.9 = 117.2 below the head top. So the pad depth fixed to the head is 117.2. At Z0 that puts the pad bottom at 508.0 - 117.2 = 390.8 above the table.
- **Which plane is F.** F is the ring's bottom face, which is also the face the cartridge plate sits against. Because the ring floats, F has two heights on the head: 113.4 below the head top when seated, 111.3 when raised.
- **Resolved, pad against the cartridge bore:** the owner decided it on the cartridge side (#281, owned by the storage lead). The cartridge bore grows from r 39 to r 41 (`SleeveID` 82), leaving 1 mm of radial clearance to the pad, which stays at r 40. The filter clamp ring becomes 4.0 mm wide; #281 still has to check it.
- **Open for the Gripper-B designer (raised by #275):**
  - **Every pick appears to be seated-only:** the head stops at ring contact, P = W - 3.8. With the ring raised, the pad reaches 2.1 lower. It then presses a bare mask's stencil by 0.94, and presses the filter by 1.52 in every cartridge and armed-mask pick, even after #281's bore change; seated, it clears the filter by 0.58 (#279's figures). With one item left at C, A, B and D, it also overlaps the elevator's arm (this generator finds C and A; #279 finds B and D). At the prep towers it reaches 0.44 under the seat top. **The question: does the coupling need the 2.1 mm ring overtravel to engage?** If it does, picks cannot be seated-only, and the pad or the stack geometry has to change.
- **Correction to an input:** the 396.7 used for "ring face at Z0" (`build_mask_stowage.py` RingFaceAtZ0, issue #274) is the raised state, 508.0 - 111.3. With the ring seated, the ring face is at 394.6. Pick heights that couple at the ring face need the ring state settled with the Gripper-B designer. The generator's tower check shows the cost: in the raised state the pad reaches 0.44 below the prep tower seat top, and with the ring seated it stays 1.66 above. A pad 2.0 higher is already an open question for the designer.

### Gripper-A

`CAD/14_gripper_a/` holds parts only. Each is in its own frame, and there is no assembly STEP. The base, mount, knuckle, finger back and servo have no STEP at all. So only two numbers could be measured:

| Tier | r | Height | Source |
| --- | --- | --- | --- |
| mast | 50.0 | head top to +52.0 | UNMEAS, as for Gripper-B |
| body | 65.0 | pad top to head top | UNMEAS placeholder. The top plate (`14-02_Top_v18_1pcs_N0.6_PET-CF.STEP`) is r 53.6 about its bore; fingers, knuckles and servo are not modelled. 58.7 is rounded up with an allowance for the open fingers |
| pad | 58.7 | bottom 51.6 | CAD: `CAD/20_gripper_b/pad/20-11_Gripper_B_pad_mold_v08.STEP`, a disc of r 46.6 with tabs to r 58.7, 51.6 tall |

Gripper-A's height follows from its measured Z limit. At Z 186 its lowest point reaches the chuck, so it stands 508.0 - 186 - H_chuck = 322.0 - H_chuck tall. That is 182.0 with the placeholder H_chuck = 140.

**To close this:** export `14-00_Gripper_A_assembly.SLDASM` from SolidWorks as one STEP, with the fingers open, into `CAD/14_gripper_a/`. The generator then measures it the same way as Gripper-B.

## 4. Z range and soft limits

Mechanical Z travel is about 254 (10 in; MEAS, not exact).

- **Gripper-A:** `Z_MAX_POS 186` stays. MEAS: its fingers bottom out in the spin coater there, and that contact is the stamp press.
- **Gripper-B:**

  `Z_MAX_POS = min( PadAtZ0 - (H_chuck - PressOver), ZTravel - Margin )`

  - `PadAtZ0` = 508.0 - 117.2 = 390.8 (DERIV).
  - `H_chuck` is the chuck top above the table. UNMEAS.
  - `PressOver` is the pad overtravel allowed onto a bare chuck. Take 0 until the press force is characterised: anything lying on the chuck makes the press shallower, so 0 is safe.
  - `Margin` = 2.0 (`build_mask_stowage.py` HeadMargin).
  - With the placeholder H_chuck = 140: min(390.8 - 140.0, 254.0 - 2.0) = 250.8.
  - The pad reaches a bare chuck only if H_chuck >= 390.8 - 252.0 = 138.8. A lower chuck means the Z travel ends first, and Gripper-B cannot press on it.
  - Every storage pick needs much less Z. The deepest is the prep tower: pad bottom 302.14 (ring face 308.04 raised), Z = 390.8 - 302.14 = 88.7. So the chuck press alone sets this limit.
- **Selecting the head:** use a compile-time define, one build per head. `Z_MAX_POS` and the zone table both follow it. A runtime switch could be set wrong without any sign. The define's name is the #222 builder's choice.

## 5. B soft limit

`J_MAX_POS = B_dose`, where B_dose puts the tip end 10 above the chuck top (PHOTO, `build_tip_cap.py` DispenseAboveChuck).
- PHOTO: B_dose = TipAboveChuckB0 - 10 = 281 - 10 = 271, +-56.
- **Today `J_MAX_POS` is 295.** If the photo chain is right, a B move to 295 drives the tip 14 mm into the chuck. Measure B at tip contact with a card on the chuck (section 12, item 4), then lower `J_MAX_POS`.
- The tip cap uncaps and recaps only with the tip at least 63 above the chuck top (CAD, `10-10_Tip_cap_v03_checks.txt`): B_uncap = 281 - 63 = 218 (PHOTO). The #243 UI gates use B_uncap.

## 6. Obstacles

An obstacle is something the head must never touch. Each one is a plan box in machine X and Y, plus a height band. kB = 1 means it rides with B, so its heights drop by B.

| Obstacle | What it protects | Box (machine, placeholders as in section 2) | Margin | Source |
| --- | --- | --- | --- | --- |
| box | Control box top panel, its screw heads and driver vents (ADR-0022) | footprint from `build_mask_stowage.py`, h 0 to 287.6 | 2.0 | CAD (stowage), placement UNMEAS |
| member | Front middle member and the box lift-out path (ADR-0015) | across the strip, h 335 to 355 | 2.0 | CAD z; y UNMEAS (a 2020 assumed in front of the inner front wall) |
| chuck | Chuck top (pad contact is allowed, nothing deeper) | r 110 square at (ChuckX, ChuckY), h 0 to H_chuck | 2.0, but 0 on top for the lowest tier | UNMEAS: the planned chuck for a substrate up to about 220 (owner 2026-11-24, #251; the owner is unsure of the figure); place and height UNMEAS |
| bowl | Basin wall and lid seat | wall r 121.0 inside, 126.5 outside; h 0 to H_chuck + 52 | 2.0 | CAD r: the planned basin `CAD/11_spin_coater/11-01_Catch_basin_242mm_v01_1pcs_N0.6_PET-CF.STEP`, probed from z 35 to its top. PHOTO height (52 is today's bowl, `build_tip_cap.py` RimAboveChuck) |
| syringe | Syringe, shelf, C module, tip cap (rides with B) | u -48.5 to 178, v +-42.5; h from tip - 39.2 to tip + 507 | 2.0 | PHOTO (`dims.md`); CAD cap swing (`10-10_Tip_cap_v03_checks.txt`) |
| bpost | B post and nut block (rides with B) | u 178 to 198, v +-20; h tip - 159 to tip + 342 | 2.0 | PHOTO |
| bcolumn | Fixed B column | u 140 to 236, v +-48 (UNMEAS); h tip0 - 159 to tip0 - 99 | 2.0 | PHOTO z |
| bchain | The B chain's loop, its whole sweep (section 10) | u 198 to 363 (2 x 75 + 15 deep), v +-19; h from tip0 + 200 down 295 + 75 | 2.0 | DERIV size; place UNMEAS (placeholder beside the post, moving end 200 above the tip) |

The spin coater numbers are the planned basin's, because today's bowl (rim r 95 +-12.5, PHOTO) cannot hold the planned 220 mm chuck. If today's bowl stays, set `RimR` and `RimIn` back to it and regenerate. The generator checks that the chuck fits inside the wall.

Here tip = tip0 - B is the tip end's height, and tip0 = H_chuck + 281 (PHOTO, `dims.md`, +-56). The chuck axis is the syringe axis (owner decision). Its placeholder (111, 23) is the Stamp block's press pose (`stSX`, `stSY` in `RMR_Controller.html`). Whether that still matches the spin coater where it stands now is not known.

**The stacks are not obstacles.** L1, L2, T1, T2, C and D are pick targets: the head comes down onto them. Their approach belongs to the pick program, with heights from `build_mask_stowage.py` and `build_belt_elevator.py`. The generator checks Gripper-B at the prep tower picks against the lid, the tower seats and the middle member (section 11).

**Storage (issue #275).** The storage interface gives its work faces as ring face heights in the frame of `RingFaceAtZ0` 396.7, the raised ring. Here they are as pad-bottom heights (ring face - 5.9), with machine Z = 390.8 - pad bottom:

| Pose (stowage x, y) | Pad bottom | Ring face (raised / seated) | Machine Z |
| --- | --- | --- | --- |
| A (67.5, 103.7) and B (67.5, 283.7), pick and place, +-10 Y slide | 338.43 | 344.33 / 342.23 | 52.37 |
| C pick (196.0, 213.7) | 344.10 | 350.00 / 347.90 | 46.70 |
| D eject (196.0, 93.7) | 349.10 | 355.00 / 352.90 | 41.70 |
| T1 (345.0, 283.7) and T2 (345.0, 103.7), +-10 slide | 302.14 | 308.04 / 305.94 | 88.66 |
| Transit plane, every storage move | 354.10 | 360.00 / 357.90 | 36.70 |

Nothing in the strip rises above 350.0 (`StorageCeiling`). If the storage lead's faces mean the seated ring instead, every pad bottom and Z above moves by 2.1; the checks cover both.

Every work face is at Z 88.7 or less, so storage needs nothing from #222. The generator puts Gripper-B at every pose and runs the gate on each vertical approach to the transit plane and on every straight transit between stacks on it. It does this twice, with the ring seated and raised: 86 cases, all allowed. At the transit plane the pad bottom clears the storage ceiling by 4.1 (raised) or 6.2 (seated). The box zones do not cover T1 or T2: a tower pick is at Z 88.66 (pad bottom 302.14), and the shallowest box zone, `box/pad`, starts at Z 101.2.

**Storage pick margins (#278's part-to-part result, storage v4).** These are part-to-part figures from `16-00_Head_interface_v01_checks.txt`: the head's outer tiers, grown by the 2.0 margin, against the belt elevator's parts (`build_belt_elevator.py` v4, #300 and #306), with the ring face at the work face. The generator checks the A picks with 1, 2, 22, 43 and 44 masks and the C picks with 1, 2, 21, 41 and 42 cartridges, v4's capacities (until #285 it used v3's 32 and 40). The nearest part is at the first item each time:

| Pick | Seated | Raised | Ring-floor union | Literal union (the gate's tiers) |
| --- | --- | --- | --- | --- |
| C, 1 cartridge (IdlerPulleyCD2) | 2.50 | 2.50 | 2.50 | 0.40 |
| A, 1 mask (PadRingA) | 3.46 | 3.46 | 3.46 | 1.36 |

- The ring-floor union is the realistic figure at a work pose. The literal union is tight but passing; it fails only if it goes negative.
- At both picks the literal union is 2.10 below the ring-floor union (2.50 - 0.40, 3.46 - 1.36): with a raised plan and a seated ring, the ring-borne tiers sit the ring's 2.1 float lower.
- The gate's 86 storage cases above do not include the elevator's parts. The stacks are pick targets, so they are not gate obstacles; the pick program owns their approach. This part-to-part check is the one that sees the parts.
- The pad and balls work inside the stack and are reported apart, ungrown. Seated, they clear the elevator's parts by 0.96 at the C pick (PadC) and by 1.66 at the A pick (PadRingA, slide +10). Raised, they overlap them with one item left (the seated-only open item in section 3).
- Until storage v4 the nearest parts were the pad arms, PadArmC (2.76) and PadArmA (3.46).

**The storage interface's clearances (authoritative; `CAD/15_storage_towers/15-01_Stowage_interface_v01_checks.txt`, revision C, section 4).** These are grown 2 mm, against the interface's keep-ins and payload zones, which sit above the real parts:

| Pose | Outer tiers: seated / raised / ring-floor union | Inner tiers (balls and pad): all three modes |
| --- | --- | --- |
| C | 1.50 / 1.50 / 1.50 | 0.00 (CartridgeTower, outside its column) |
| A | 2.33 / 2.33 / 2.33 | 1.50 |
| B | 5.33 / 5.33 / 5.33 | 14.82 |
| D | 3.00 / 3.00 / 0.90 | 2.24 |
| T1 | 1.61 / 1.61 / 1.61 | 54.69 |
| T2 | 1.09 / 1.09 / 1.09 | 21.36 |

- Crossing plane, against the carried armed mask over C's payload: 0.44 seated and under the ring-floor union, 1.61 raised.
- Information only: the literal union, which cannot happen at a work pose, hits the CartridgeTower keep-in at C (outer and inner tiers) and leaves 0.23 at A.
- The two reports measure different things: #278's against the elevator's parts as modelled, the interface's against its keep-ins. Until revision C the interface's figure at C was 2.26, 0.5 under #278's 2.76 to PadArmC; the two are not reconciled for v4 here.
- **None of these is a gate margin.** The firmware gate does not model the stacks: they are pick targets, so their approach is the pick program's job.

**Floor zones over the stacks** (the storage lead's decision). With the head axis over a stack's footprint, the pad bottom may not go more than `FloorOver` below its height at that stack's work face. Each floor is a box of the gate's own kind: the footprint's square in plan, and w from the floor down past the Z travel. They are Gripper-B zones only.

| Zone | Floor, pad bottom | Floor, ring face (raised) | Floor, machine Z | Footprint |
| --- | --- | --- | --- | --- |
| floor/A, floor/B | 336.43 | 342.33 | 54.37 | mask frame r 66.5 |
| floor/C | 342.10 | 348.00 | 48.70 | column tube r 58.0 |
| floor/D | 347.10 | 353.00 | 43.70 | spent bin r 60.5 |
| floor/T1, floor/T2 | 300.14 | 306.04 | 90.66 | tower seat r 60.0 |

- **Proposed overtravel: `FloorOver` = 2.0.** This is the storage lead's starting figure. It is the same size as the ring's 2.1 float (section 3), so it can be made final only once the ring state at a pick is settled.
- A floor bounds the depth only with the axis inside the footprint. Beside a stack, the head's clearance is the pick program's job, as before.
- Test vectors: at T1, a descent to 1 below the work face passes and 3 below is refused (`floor/T1`).

**Tower load: UNMEASURED.** The fault bound is the Z axis's stall thrust, F = 2 pi eta T / p, with lead p = 5 mm (docs/firmware/REFERENCE.md, axis map) and T the Z motor's holding torque.
- The owner confirmed on 2026-11-28 that the Z motor is a NEMA 23. Its holding torque is not known, and neither is the screw's efficiency eta.
- With eta = 0.4: F = 2 pi x 0.4 x 1.9 N m / 0.005 m = 955 N at 1.9 N m, and 1508 N at 3 N m.
- Even a ball screw (eta at most about 0.9) gives no more than 1131 N for each N m of holding torque.
- #275 and #276 carry 980 N per tower as a provisional figure. The control box lead sizes the lid hard points from it, so the Z motor's holding torque is item 1 of section 12.

A prep-tower camera keep-in (#240) will come later as a zone of its own.

**Not yet an obstacle: the spin coater lid** (servo P1). Its hinge and its open position are not known (`dims.md`: it "swings flat (inferred)", about 100 mm aside). Add it once measured.

### Known conflict with the placeholders

With the photo chain, the syringe block's bottom at B0 is at h 381.8. The head at Z0 reaches up to 560.0 (with the placeholder mast). So the head cannot pass under the block at Z0. It can reach the chuck only by coming in sideways below the block, at Z greater than 180.2.

With the same placeholders, today's Gripper-A press pose (X 111, Y 23, Z 167) lies inside `syringe/mast`, and today's filter picks (X 607 and 747, Y 143) lie inside `box/pad`, because the control box and the storage strip are not yet where the plan puts them. The generator lists these poses as warnings. **Never enable the gate with a table that does not match the machine as it stands.**

The photo chain does not agree with the owner's measurements either. Suppose the X beam's top is 70 below the tip at B0 (PHOTO) and the head top hangs below the beam. Then H_chuck + 281 - 70 >= 508.0, so H_chuck >= 297, and Gripper-A would be 322.0 - 297 = 25 mm tall or less. Its pad alone is 51.6. So the block's placement stays UNMEAS until items 2 and 3 of section 12 are measured.

## 7. Keep-out zones

The gate tests zones, not obstacles. A zone is the set of head positions at which one tier of the envelope meets one obstacle.

- **Plan:** the obstacle's box grown by the tier radius plus the margin. The square is used, so the zone is conservative by up to 0.41 r at the corners.
- **Height:** the tier (r, z0, z1) at (X, Y, Z) meets the band (h0, h1) when

  `w > HeadTop + z0 - h1 - m` and `w < HeadTop + z1 - h0 + m`, with `w = Z - kB * B`.

  Both bounds are linear in Z and B, so a B move that lowers the block onto a parked head is caught in the same test.
- **Bowl:** a tier may stand below the rim only inside it. The free circle is approximated by its inscribed square, of half width (r_in - r - m) / sqrt(2). The zone becomes four boxes around that square: `-n` and `-s` span the full width, and `-e` and `-w` span the full depth, overlapping them. Because the boxes are open, leaving `-e` and `-w` only as tall as the window would leave the seam plane in no zone. A test vector covers this.
- **Naming:** `<obstacle>/<tier>`, plus the bowl suffix. For example `box/pad` or `syringe/legs`.
- **Count:** 72 zones for Gripper-B (six tiers, the ring's ball pairs included, against seven obstacles, the bowl counting four boxes, plus six floor zones) and 33 for Gripper-A (three tiers). Each bound is rounded outward to 0.01 mm, so rounding only grows a zone.
- **Where they go (#285):** `16-00_Head_interface_v01_checks.txt` lists them as lines of the form `ZONE name, X0, X1, Y0, Y1, w0, w1, kB`. The same run writes them, through `tools/keepout_table.py`, to the firmware's PROGMEM table `firmware/Marlin-2.1.2.7/Marlin/src/feature/keepout_zones.h` (one set per `RMR_HEAD`), to the RMR-KEEPOUT block of both UIs, and with the reference gate's answers to `ui/tests/keepout-vectors.json`. Never edit those by hand; `ui/tests/keepout.test.mjs` checks that all three equal the report.

## 8. Firmware gate contract (`G0_G1.cpp`)

**Built (#285), disabled.** `G0_G1.cpp` calls `keepout::refuses()` (`src/feature/keepout.h`, `keepout.cpp`) right after `get_destination_from_command()`. The segment test is `src/feature/keepout_core.h`, plain C++ with no Marlin includes, and the zones are the generated `src/feature/keepout_zones.h`. All of it compiles only with `KEEPOUT_GATE`, which ships commented in `Configuration_adv.h`; `RMR_HEAD` there picks the zone set (Gripper-A today).

**Where:** in `GcodeSuite::G0_G1()`, after `get_destination_from_command()`. The existing motor-power refusal comes before that call; the gate cannot, because it needs the destination.
- The segment runs from `current_position` to `destination`, with `apply_motion_limits()` applied to a copy. Check the clamped endpoint, because the planner moves to it, not to the commanded point.
- `get_destination_from_command()` has already taken the line's `F` word into `feedrate_mm_s`. Restore the old feedrate on a refusal, so a refused line changes nothing.
- On a refusal: nothing is queued, the refusal line is printed, and Marlin sends its normal `ok`.

**Which moves:** every G0 and G1 that changes X, Y, Z or B (J). A move of only A or C skips the gate, because no zone depends on A or C.

**The test:** a slab test on the straight segment in (X, Y, w):
- Use p(t) = p0 + t (p1 - p0) for t in [0, 1]. The planner moves all axes together in a straight line in joint space, which here (a Cartesian machine with linear B) is the straight line in (X, Y, Z, B).
- Each zone is open: touching a face is allowed, entering is refused.
- If several zones are entered, name the one with the smallest entry t.
- `tools/build_head_interface.py` `SegmentEntry()` and `Gate()` are the reference implementation. The firmware port must give the same answers as the test vectors, which the generator also writes to `ui/tests/keepout-vectors.json` (84 today: its gate tests, the storage approaches and transits, the T1 floor descent, the not-homed rule and descents onto Gripper-A's poses). `python tools/keepout_host_test.py` compiles `keepout_core.h` with the generated table on a host compiler, in float as on the AVR, and runs them; `ui/tests/keepout.test.mjs` runs them through the UIs' port.

**Start inside a zone:** this means the zone table or the position is wrong. For each zone the start lies in, the move must leave that zone the short way, along one of the zone's coordinates (X, Y or w), through the face nearer the start. A move that does not change the zone's coordinates also passes (for example, a B move against a fixed zone). The move must also enter no other zone. Anything else is refused with `(start inside)`.
- The rule cannot assume the obstacle is below the head. The syringe block hangs above it, so for a head 5 into the block from below, moving Z down (away from the block) passes and moving Z up is refused (test vectors).
- Leaving through the far face is refused, because that path crosses the obstacle.

**The syringe guard is separate** (#568, `claude.md` gotcha 34): it covers the X beam and the Z column, which this table does not hold, it is on without `KEEPOUT_GATE`, and `G0_G1.cpp` runs it first. Its way-out and not-homed rules are its own.

**Before homing:** the gate needs X, Y, Z and B both homed (`axis_was_homed()`) and trusted (`axis_is_trusted()`) (owner, 2026-12-02, #285).
- ADR-0023 chose `axis_was_homed()` alone because `DISABLE_IDLE_X` and `DISABLE_IDLE_Y` (120 s) untrust X and Y whenever their drivers idle off, so a trust-based gate would refuse every plan move after a 480 s UV cure. They now go off with the gate: the `KEEPOUT_GATE` block in `Configuration_adv.h` undefines them, and `keepout.cpp` refuses to build with either on. Z is already never released (its lead screw is not backdrivable), and neither is B.
- With idle release off, only `M18`/`M84` (the Controller's Disable Motors button) and a stepper release untrust an axis, and they leave its homed bit set. After them the head can be pushed by hand, so the gate treats the axis as not homed until the next `G28`, as the UIs already do (gotcha 28).
- Cost: the X and Y drivers (and both Y motors) stay at holding current while the gate is on; the control box's heat budget does not include that yet.
- If an axis was never homed (after a reset or a motor-power loss), only a single-axis move of Z or B toward 0 passes. Everything else is refused with `not homed`. This is stricter than today, where the operator can jog before homing.
- Raising B only gains clearance under the block. Raising Z can still meet the block overhead, which the gate cannot know before homing. The operator owns that move.

**Refusal lines.** Each is printed after `SERIAL_ECHO_START()`, so the host sees `echo:` before it.

| Line | When |
| --- | --- |
| `Move refused: keep-out <zone>` | The segment enters `<zone>` |
| `Move refused: keep-out <zone> (start inside)` | The start lies inside `<zone>` and the move does not leave it the short way |
| `Move refused: keep-out not homed (G28)` | X, Y, Z or B was never homed, or is untrusted since `M18`/`M84`, and the move is not a single-axis move of Z or B toward 0 |

These lines were checked against claude.md gotcha 17. No token the UIs match today is a prefix or a substring of them: `Move refused: re-home`, `MOTOR POWER LOST`, `UV inhibited: lid open`, `UV cut: lid opened`, `Error:`, `RMR:HOMED_ALL`. The UIs' regex `/Move refused: re-home/` does not match them, so a keep-out refusal never clears the UIs' homed flag.

Both UIs match `/Move refused: keep-out/` in `homedTrackRx()` (`keepoutRefusedRx()`, #285): the line is logged as an error with an error toast, a running sequencer step fails (`seqFault`) and a running Program Runner halts, both before the refused line's `ok` arrives, since a runner that only waits for `ok` would send the next lines (an `M280`, an `M42`) with the head in the wrong place (gotcha 25). The handler leaves the full-home flag and the C state alone: nothing was unhomed.

**Default: compiled in, disabled.** The gate ships behind `//#define KEEPOUT_GATE` in `Configuration_adv.h`, the same pattern as `UV_LID_INTERLOCK` (gotcha 15). It may be enabled only after the zone table has been regenerated from the measured machine; while the generated table lists inputs that were not measured (`KEEPOUT_TABLE_PLACEHOLDERS`, 26 on 2026-12-02), an enabled build prints a `#warning` saying so. Enabling it also means setting `KEEPOUT.enabled` in both UIs, which `ui/tests/keepout.test.mjs` holds equal to the define. The reason: with today's placeholders, Gripper-A's filter picks (X 607 and 747, Y 143) fall inside `box/pad`, and its press pose (X 111, Y 23, Z 167) falls inside `syringe/mast` (section 6). An enabled gate would refuse the only process that runs today.

**No runtime off switch.** Once enabled, `M211 S0` turns off the soft endstops, not the gate. There is no M-code to disable it.

**Frame.** The zones are in native coordinates, and the gate reads native `current_position`. `G92` and `M206` shift only the logical frame on this build (workspace offsets on), so they cannot move the zones; `keepout.cpp` refuses to build with `NO_WORKSPACE_OFFSETS`, under which `G92` would rewrite the native position.

**Cost.**
- Time, estimated, not measured: the reciprocals of the segment's deltas are taken once per move, in both zone frames (kB 0 and 1). A zone then costs a 25-byte PROGMEM read, six float compares for the start-inside test, and per axis two subtractions, two multiplies and a few compares. At about 150 cycles per AVR float multiply and 100 per add, the worst case is about 2500 cycles, 155 us per zone at 16 MHz, and a zone whose X slab the segment misses drops out after one axis. That gives about 4 to 11 ms per gated move for Gripper-B's 72 zones, about half that for Gripper-A's 33. It matters only for a stream of moves each shorter than that, which this machine does not send. `KEEPOUT_GATE_TIMING` (commented in the `KEEPOUT_GATE` block) prints the measured time of every gated move on the bench.
- Flash, measured (`pio run -e mega2560`, 2026-12-02): 72,446 bytes with the gate off and `ARC_SUPPORT` off, 76,886 with the gate on for Gripper-A (33 zones) and 78,442 for Gripper-B (72 zones), so the gate costs about 4.3 and 5.9 KB; RAM is unchanged (3,649 bytes, 5 fewer with `DISABLE_IDLE_X`/`Y` off).

**What the gate does not cover:**
- **`G2`/`G3`: closed.** `ARC_SUPPORT` is off (owner, 2026-12-02, #285): no sender exists (a grep of both UIs, `pi-panel/`, every `.gcode` file and the tests finds no G2 or G3), and an arc would bypass a gate in `G0_G1.cpp`. G2 and G3 now answer `echo:Unknown command`, and that line is no `Error:`: neither UI's Program Runner or sequencer, nor the bridge's status tower, halts on it, so a program with an arc would skip it and carry on. `keepout.cpp` refuses to build with `ARC_SUPPORT` on. `BEZIER_CURVE_SUPPORT` (G5) was already off.
- **`G28` travel.** The homing moves are not gated. The bare `G28` order is decided (owner, 2026-11-28, #284): today's order with C dropped, lid, Z, Y, B, gripper, X, A; C homes only on a `G28` that names it. Since #364 (owner, 2026-12-04) Z homes before the lid opens, and since #393 (owner, 2026-12-05) A and U home only on a `G28` that names them. So a bare `G28` runs Z, lid, Y, B, gripper, X. The proposed B, Z, Y, X, A was not adopted. The risk stays: Y travels with B wherever it was, so a lowered syringe block can be in the head's path, and raising Z first can drive a head that sits under the block up into it. Since #545 the two heads differ: the gripper close (servo 0) is for Gripper-A only, because on Gripper-B servo 0 is planned for the pushers and their retracted angle is not known. A Gripper-B build does not home X until its X switch has moved about 26 mm to the right (from CAD and a scan, not taped) and `RMR_X_SWITCH_MOVED` is defined: at X0 that head's body reaches the frame's left members. Until then a `G28` homes the other axes and prints `Home refused: X switch not moved for Gripper-B ...`.
- **Servo moves** (`M280`: gripper P0, lid P1, tip cap P2). The lid's sweep is not an obstacle yet (section 6).
- **The spin coater** (`M750` to `M752` rotate the chuck).
- **The stacks** (section 6), and anything not in the zone table.
- **Moves while unhomed.** Only single-axis moves of Z or B toward 0 pass.

**UI mirror (#285).** Both UIs carry the same generated RMR-KEEPOUT block (the zone table and `keepoutGate()`, a port of the reference `Gate()`), and check every write in `sendCmd()` before it goes out. A move the firmware would refuse is not sent: it is logged as an error naming the firmware's refusal line, toasted, and fails a running sequencer step or halts the Program Runner, as the firmware's line does. The firmware stays the authority, so the mirror never refuses on a guess:
- Each page's `KEEPOUT.enabled` must match `KEEPOUT_GATE`; it is off today. Its `head` and `limits` come from the page's `HEAD` and `HEADS` (#542), which must match `RMR_HEAD` and the soft endstops of a build for each head. The test checks all of it.
- The page models the firmware's `current_position` for X, Y, Z and B and its G90/G91 mode from every line written to the port (its own on Web Serial, every client's through the bridge's TX echo), clamps a move to the soft endstops as `apply_motion_limits()` does, sets the axes a `G28` homes to their minimum (0; with Gripper-B X 16 and Y 30, #542), and resets the model from each `M114` report. A report that arrives while a move or a home written after the `M114` is still owed its `ok` is ignored, since it predates that move.
- The page records its own write as it sends it, so a burst of unawaited sends (a jog's `G91`, `G1`, `G90`) is checked in order; on the bridge its own echoes are then skipped and only other senders' writes come in through the echo.
- Wherever the page does not know, the move goes out and the firmware decides: the full-home flag not set; the position or the mode unknown; an axis shifted by a `G92` since it last homed (a `G28` of the axis clears its shift, as `set_axis_is_at_home()` does); an `M206` since the last reset; the soft endstops off (`M211 S0`); or a lower-case line (`GCODE_CASE_INSENSITIVE` is off, so the firmware does not read `g1 x10` as a move). A firmware refusal, a reset, `MOTOR POWER LOST`, an `Error:` line, a cleared `ok` ledger, a failed write, a lower-case move, `G28 O`, `M112` and `M410` make the position unknown until the next `M114`.
- Not seen: an `M206` or an `M211 S0` sent before the page connected to the bridge (RAM only; a reset clears both). A `G92` or `M206` from before shows as shifted limits in the page's `M211` check (#542), and the page then treats those axes as shifted until they home.
- The UIs still do not see moves sent while they were not connected, so the firmware gate remains the safety layer and the mirror only spares a round trip.

## 9. C homing rule

- A bare `G28` no longer homes C (owner decision, #284). Since #393 it does not home the storage towers A and U either. Its order: Z, lid, Y, B, gripper, X (section 8).
- C homes only when the command names it: `G28 C`, during a syringe swap. A `G28` that names every axis also homes it.
- **Homed flags:**
  - The firmware already keeps a homed and trusted flag per axis.
  - The UIs' full-home gate (`RMR:HOMED_ALL`, gotcha 28) means X Y Z B since #394.
  - C gets its own UI state, three-valued (#284):
    - `homed`: the `ok` of a `G28` that named C, from any sender.
    - `no`: firmware evidence that K is unhomed: the `start` banner (a reset), a Web Serial connect (it resets the board), `echo:MOTOR POWER LOST`, the kill() line, and `Move refused: C not homed`.
    - `unknown`: page load, a bridge connect, an `M112` (the kill line may never arrive), the physical E-stop event.
    - `M18`/`M84`, `M999`, a bridge reconnect, a page reload and the re-home refusal never set `no`: none of them unhomes K in the firmware.
  - The Syringe block needs the full home, and refuses dispense, purge and prime only while C is `no`. `unknown` lets the firmware decide: a wrong `homed` costs a refused move, which faults the run, while a wrong `no` would force a `G28 C`, which retracts the plunger mid-device.
  - Since #290 the firmware's `M756` homed-state report sets both flags wherever the UIs ask; the inference stays as the instant update and as the fallback for older firmware (claude.md gotcha 28).
- **Motor-power lock:**
  - Marlin's soft endstops constrain only homed axes (`motion.cpp` `apply_motion_limits()`), so an unhomed C would travel unconstrained.
  - So a G0 or G1 with a C word, while C has not been homed (`axis_was_homed()`), is refused with `Move refused: C not homed (G28 C)`. That covers boot and every motor-power loss.
  - That line contains none of the existing tokens, and `Move refused: re-home` is not a prefix of it (checked).
- **Switches:**
  - C_MIN stays on pin 63 (A9; NO, COM to GND, pullup, `K_MIN_ENDSTOP_INVERTING true`).
  - C_MAX is new: pin 64, the same wiring and polarity, with `USE_KMAX_PLUG` and `K_MAX_ENDSTOP_INVERTING true` (#284).
  - C_MAX is reported by `M119` only and is not a hard limit: K homes to MIN and `ENDSTOPS_ALWAYS_ON_DEFAULT` is off. Once C is homed, the soft limit `K_MAX_POS` (125) protects; before that, C cannot move.
  - **Open, for the owner:** C_MAX as a hard stop during moves. It needs `M120` around the dispense or `ENDSTOPS_ALWAYS_ON_DEFAULT`, and always-on covers every axis; the Z switch's EMI history (gotcha 9) argues against that.

## 10. Syringe block mounts, tip cap servo, pins and cable chains

### Mounts

All of these are PHOTO from `dims.md`, or CAD from `build_tip_cap.py`, in the tip frame. Their machine placement is UNMEAS.

| Mount | Interface | Source |
| --- | --- | --- |
| Shelf rails | Two 2020 rails, 65 c-c, 46 gap. The 43 mm barrel hangs in the gap. The shelf is 253 long, and its free end is 48.5 past the barrel axis | PHOTO |
| B column | A 2 x 2020 post (468 long) on the B nut block, centre u 188 from the barrel axis. A fixed column top plate sits 99 below the tip at B0 | PHOTO |
| Tip cap post | A 2020 aluminium post under the +v shelf rail on two 2020 corner brackets: x 48.5 to 68.5, y 23 to 43 in the cap frame, bottom 48 above the tip end. The yoke bolts to the post's -y slot with two M5 x 12 and drop-in T-nuts, and M5 washers set y. The rail's bottom is 151 above the tip end (PHOTO, +-7) | CAD `build_tip_cap.py` PostX, PostY, PostBottomZ, RailBottomZ |

The tip cap rides with B, so its swing is part of the syringe obstacle: 39.2 below the tip end, and 76.2 from the syringe axis when parked open (CAD, `10-10_Tip_cap_v03_checks.txt`).

### Tip cap servo P2

| Item | Value | Source |
| --- | --- | --- |
| Servo | MG90S class, stall 0.18 N m at 4.8 V | seller listings (`build_tip_cap.py` StallNm) |
| Firmware | `NUM_SERVOS 3`; `SERVO_DELAY { 2000, 2000, 2000 }`; `SERVO2_PIN 44` in `pins_RAMPS_14_RMR.h`, which today `#undef`s `SERVO2_PIN` | #276. The arm is bistable (the over-centre strut holds it with the servo limp), so `DEACTIVATE_SERVOS_AFTER_MOVE` may cut its PWM |
| Travel | At least 164 deg of real travel between S-closed and S-open | CAD, `10-10_Tip_cap_v03_checks.txt`; bench-check |
| Commands | `M280 P2 S5` closed, `M280 P2 S175` open, each after `M400` (gotcha 10) | CAD; which way S grows is to be bench-checked |
| Supply | The servo DDR-30G-5 at 5.4 V on F2-9 behind K2, so the servo is unpowered after an E-stop. 5.56 A rated, overload trip about 6.1 to 8.3 A. The servos move one at a time | ADR-0021, #276 |
| Stall current | UNMEAS, and so are the gripper's and the lid's: the servo budget is unverified. ADR-0021 also lists the 15 A inrush against the 3 A fuse as open | |
| Cable | 3 conductors (signal, 5.4 V, 0 V-S), from the field rail's X terminals out by the new upper-back grommet UB, with a GX12 inline connector on a pigtail of about 300 mm | #276, #277 |

### New pins from the control box electronics lead

Source: the control box lead's pin table, issue #276. The control box lead owns `pins_RAMPS_14_RMR.h`, so any later firmware PR that touches it goes to that lead before it merges. A further pin also goes through that lead. Pin 66 (A12) is taken by Gripper-B's Z crash switch (#447). The free pins are in [`docs/wiring/interface.md`](../wiring/interface.md). I2C and Serial1 are not available, because pins 19, 20 and 21 carry K and J.

| Signal | Pin | Firmware | Notes |
| --- | --- | --- | --- |
| Tip cap servo P2 signal | 44 (PL5, OC5C) | `SERVO2_PIN 44` | With 3 servos on the Mega, the servo ISR runs on Timer4 (`HAL/AVR/ServoTimers.h:59-67`) and drives the pin digitally. Never `analogWrite` pin 44 and never send it `M42 ... S` above 1 |
| C_MAX (K max) endstop | 64 (A10, plain GPIO) | `K_MAX_PIN 64`, `USE_KMAX_PLUG` | NO switch, COM to GND, internal pullup; 2 conductors, out by grommet UB, GX12 pigtail |
| Y2_MIN endstop (#7) | 65 (A11, PK3, plain GPIO) | `Y2_STOP_PIN 65` (or `Y2_MIN_PIN`), `Y_DUAL_ENDSTOPS` | Wired like the other endstops. Stock `pins_RAMPS.h` defines no Y2 stop. Whether `ENDSTOPPULLUPS` covers Y2 in this Marlin version is open for the #7 builder |

### Cable chains

No anchor point is set here. The existing chains' fixed and moving end positions, their inner width, height and bend radius, and the gantry member positions at both ends are owner measurements (section 12, item 11).

**Cable exits from the control box** (issue #277, owner-confirmed). Nothing leaves by the box's left wall, because the storage strip has no room for it.
- Motor cables (X, Y1, Y2, Z, B, C) leave by grommet UR on the upper right wall.
- Field cables leave by a new upper-back grommet, UB: every endstop (C_MIN, C_MAX and Y2_MIN included), the gripper and Gripper-B servos, the tip cap P2 servo, the barrel temperature probe and the electrode probe.
- The Y chain's fixed end and the fixed run to the syringe block both start from the box's right or back wall.
- The grommet positions are in ADR-0031 (#277) and `tools/draw_wiring.py` `CableEntries`; `tools/stowage_interface.py` `CableEntries` copies UL, ULM and UR from there.

**X chain (beam to carriage)** carries the head's cables only. Cable ODs are assumed, not measured:

| Cable | OD |
| --- | --- |
| Z motor | 7 |
| Z switch | 4 |
| Gripper-B servos, 3 x 4.5 (the count is the Gripper-B designer's) | 13.5 |
| Electrode probe, if #238 puts it on the head | 4 |
| Head camera light, a two-conductor cable to the LED driver in the control box (section 13, #346, #373) | 4 |
| Laid flat | 32.5 |
| Head camera USB 2.0 (section 13), to grommet UB | not chosen |
| Thickness probe fiber (#235), continuous flex at a bend radius of 75 | not chosen |

The camera USB and the probe fiber add their ODs to the laid-flat width once they are chosen. USB 2.0 allows 5 m in all; the route from the head through the X and Y chains to UB is about 4 m (estimate, not measured). Past 5 m it needs an active cable or a powered hub in the box (control box lead).

- Inner width at least 1.15 x 32.5 = 37.4, plus a divider: about 45.
- With 20 % spare: 1.15 x 1.2 x 32.5 = 44.9, plus a divider: about 53.

**Y chain (frame to beam):** the X chain's cables, plus the X motor and X switch. The Y motors and the Y2 switch join it if they ride the beam; the owner says which.

**Rules** (control box lead):
- Inner height at least 1.2 x the largest OD. Taking 15 as the largest gives 18.
- Bend radius at least 10 x the motor cable OD: 70 for the assumed 7 mm Z motor cable, 75 for a 7.5 mm one. This is a rule of thumb; check it against the chosen cable's datasheet.
- Moving cables are continuous-flex. Shields drain at the driver only.
- The mated inline connectors park at the Y chain's fixed end.

**Syringe block cables.** The run from the control box to the block is fixed-install cable, because the block is fixed to the frame. On the block:
- The B motor and the B switch stay on the fixed column, so their cable stays fixed.
- The C motor (7), C_MIN (4), C_MAX (4), the tip cap P2 servo (4.5) and the barrel temperature probe (4) ride the B carriage over its 295 of travel: 23.5 laid flat (assumed ODs). They need continuous-flex cable and a short vertical chain or service loop on the block.
- **B chain** (control box lead): inner width at least 32 with a divider (1.15 x 23.5 = 27.0, plus the divider), 15 tall, bend radius at least 75, continuous-flex, over B's 295 of travel.
- Length, with the fixed end at mid-stroke: 295 / 2 + pi x 75 = 147.5 + 235.6 = 383 (rule of thumb).
- The fixed-to-flex junction sits at the chain's fixed end on the block. That is the natural place for the block's service connectors.
- The loop is 2 x 75 = 150 deep beside the block, 165 with the links. Its whole sweep is the `bchain` obstacle (section 6): the moving end ranges 147.5 either side of the fixed end, and the loop reaches 75 below the lower run, so the sweep is 295 + 75 = 370 tall. Its place is a placeholder until the block's cable entry point is measured (section 12, item 12).
- If that zone turns out too big, a thinner continuous-flex cable on the C motor would allow a smaller bend radius, and so a smaller loop.

**Clearance:** the chains and their sweep stay outside every keep-out zone and outside the head's swept volume. The chains are not modelled yet, so no check covers this; add them as obstacles once their positions are measured.

## 11. Checks the generator runs

`16-00_Head_interface_v01_checks.txt` gives the full list. On this commit: 0 failures and 9 warnings, each warning an UNMEAS input or a finding above. The checks:
- The Gripper-B envelope covers issue #274's radii, and its tiers are contiguous.
- Gripper-B at both prep tower picks, at slides of 0 and +-10, in each ring state at its own pose, stays clear of the lid's screw heads (19.0 above them) and of the tower seats (the ball pairs, the lowest part on the ring, 4.0 above the seat top). The pad is compared with the seat with no margin; see section 3.
- Gripper-B at the front-most reach clears the front middle member by 6.0 in plan. The member's y is UNMEAS.
- Every zone is wider than 1 mm on X, Y and w.
- The syringe zone is non-degenerate at B0, at B_dose and at B max.
- The storage pick margins at the A and C picks, per ring state and for the union (section 6).
- The chuck fits inside the basin wall.
- 20 gate test vectors give the expected answers. They cover:
  - a descent onto the box and a slide over it;
  - exits from inside a zone (the short way passes; X, deeper, or two axes are refused);
  - a sideways entry into the syringe band;
  - B lowering the block onto a parked head (refused at 30, allowed at 5);
  - a head under the block leaving downward (passes) and upward (refused);
  - the bowl's seam plane;
  - a press to the bare chuck top (passes) and 1 past it (refused);
  - the not-homed rule, and a move of only A or C, which skips the gate.
- Today's Gripper-A poses are listed against the Gripper-A zones (section 6). Three are inside, as warnings.
- Every storage pose of #275, its vertical approach and every straight transit on the 360.0 plane pass the gate, with the ring seated and raised (86 cases). The pad clears the 350.0 storage ceiling at the transit plane in both ring states. The floor zone at T1 lets a descent reach 1 below the work face and refuses 3 below.
- The gate's Gripper-B envelope covers the head sensor zone, r 87.7 from P + 28.8 to the head top, and the carriages (r 60.1) lie inside it (#341). A warning says the sensor tier's top is provisional (#349).
- The head camera (section 13): each part inside r 87.7 and above P + 28.8, inside the free sector 80 to 162 deg, apart from the others, and inside the gate's checked envelope (since #341 a hard check; margins: light 0.55, board 0.80, bridge 3.24, lens 6.40).
- None of the new refusal lines contains an existing UI token.
- It writes the keep-out table where the firmware and the UIs read it (section 7) and reports the counts: on this commit 33 Gripper-A zones, 72 Gripper-B zones, 84 test vectors and 25 inputs not measured.

## 12. Measurements for the owner, in the order they unblock work

1. **Z motor holding torque (nameplate; the motor is a NEMA 23), and the Z screw type.** These bound the thrust the head can put on a prep tower or the chuck (section 6). The control box lead sizes the lid hard points from it; 980 N per tower is provisional. Reading the label takes a minute.
2. **Chuck top above the table (H_chuck), and the chuck axis in machine X and Y.** Jog Gripper-B or Gripper-A over the chuck and read `M114`; tape the height. This unblocks #222 (Gripper-B's `Z_MAX_POS`) and places the chuck, bowl and syringe zones.
3. **What moves with Z above the head top, and the syringe block's lowest point at B0** (the tip end and the cap), both above the table. This decides whether the head can pass under the block at all (section 6) and sets the mast tier. With the X beam's position it also bounds the top of the head sensor zone, which the sensor tier stops at the head top for now (#349, section 13). It also settles a contradiction: the photo chain for the syringe block (tip 281 above the chuck at B0, X beam 70 below the tip) cannot be squared with the owner's head heights (it would make Gripper-A 25 mm tall or less, section 6).
4. **The tip end's height above the chuck at B0, or B at tip contact** (jog B down with a card on the chuck and read B, `dims.md` item 11). This sets the B soft limit (section 5): `J_MAX_POS` is 295 today, against a photo dose B of 271 +-56.
5. **Which basin and chuck will be fitted, the chuck's diameter, the rim's height above the chuck top, and the lid's hinge and open sweep.** These set the bowl and chuck zones and add the lid as an obstacle. At a press, Gripper-B's body (r 87.7) sits 25.7 above the chuck, below a rim 52 above it, so the body fits inside a rim of inner radius 87.7 + 2.0 = 89.7 or more. The planned basin (r 121) passes; today's bowl (r 95, PHOTO +-12.5) may not.
6. **Machine X of the strip's left edge (#275's constant) and the head's X reach over the strip.** Y_MIN is at the rear (owner, 2026-12-03). These place the box, the member and the storage poses in machine coordinates.
7. **Gripper-A as one STEP:** export `14-00_Gripper_A_assembly.SLDASM` with the fingers open. This replaces the placeholder radius 65.
8. **Gripper-B's ring state at a pick (seated or raised 2.1)** (ask the Gripper-B designer). It settles the pick heights (section 3) and the floor overtravel (section 6). The head's rotation is known: the designer's +x is machine -X (owner, 2026-12-03, section 13), which could narrow the legs tier to its sectors.
9. **Front middle member's y position.**
10. **Tip cap servo:** the real travel between S5 and S175, and the stall current at 5.4 V.
11. **Cable chains:** each existing chain's fixed and moving end positions, its inner width, height and bend radius, and the gantry member positions at both ends. Also whether the Y motors and the Y2 switch ride the beam, and the real ODs of the cables in section 10.
12. **The syringe block's cable entry point** in machine coordinates, where the fixed run from the box meets the block's moving loop.

## 13. Head sensor zone

Issue #295. The owner put the head camera (#240, #339) and the thickness probe (#235) on the gantry head (2026-11-28). This section is the zone they may use and the camera chosen for it. P is Gripper-B's pad bottom. F is the ring underside with the ring seated, F = P + 3.8 (section 3).

### The rule

- Sensors, their brackets and their cable exits stay inside r 87.7 about the head axis and above P + 28.8 (= F + 25).
- They are fixed to the head through our adapter on the Z carriage, so they move with P. Nothing of them rides on the ring.
- The storage lead's check: the lowest pad bottom at any storage pick is P = 302.14 (the prep towers, section 6). So the zone never goes below about h 330.9, and nothing in storage stands there inside r 89.7 (87.7 plus the 2.0 margin). The storage clearances therefore do not change. Checked (storage lead, 2026-12-03): `tools/build_stowage_interface.py`, run from main `c419faa` with one added head tier, a full circle at r 87.7 from P + 67.2 to the head top (P + 117.2), fails 0 checks, and its report is byte-identical to main's. That generator keeps its own copy of the head tiers (`tools/stowage_interface.py` `HeadSteps`, still r 60.1 above P + 67.2), so #341's head interface does not change it; the copy is the storage lead's to update.
- **Covered by the gate (#341).** Gripper-B's checked envelope is r 87.7 from P + 25.7 to the head top, a full circle whatever a sensor's azimuth, since the gate is axisymmetric (section 3): the body tier up to P + 67.2 and the sensor tier above it. The sensor tier replaced the carriages tier (r 60.1 above P + 67.2), which lies inside it. Every part inside the zone is therefore inside the zone table; the generator checks each camera part against the gate's envelope as a hard check. Every Gripper-B storage pose, approach and transit still passes the gate (86 cases), the press to the bare chuck top is still allowed, and the storage pick margins do not change, because a lower tier sets each of them.
- **The zone's top is provisional.** The zone runs up to the Z carriage. The sensor tier stops at the head top (P + 117.2), and above it the mast tier (r 50, UNMEAS) stands for whatever moves with Z until the Z carriage and X beam positions are measured (#349, section 12 item 3). The generator warns about it.

### Gripper-B's real profile

The head lead's re-measurement of the Gripper-B v33 assembly model (2026-12-02): the largest radius at each height, by azimuth in the designer's frame. Its radii are slightly smaller than section 3's per-solid figures (for example the ring r 57.8 against 65.27; an earlier 65.3 did not reproduce), and section 3's tiers stay as they are. A sensor may use what the real head leaves free inside r 87.7.

| Band | Largest radius |
| --- | --- |
| Below F | The pad, r 40. A held mask reaches r 66.5, and its label ear reaches r 72.7 toward machine +Y, the front (90 deg) |
| F to F + 25 | The legs, r 74.1 at 52 to 68, 172 to 188 and 292 to 308 deg; the ring, r 57.8, elsewhere |
| F + 25 to F + 50 | The racks, r 83.5 at 18 to 22 and 198 to 202 deg; the legs, r 74.1 |
| F + 50 to F + 63.4 | The body. It is lobed, not a disc: the bar ends reach r 86.6 at 16 to 22 and 196 to 202 deg, r 75 at the leg azimuths, and notches go down to r 33 at 78 to 110 and 248 to 282 deg |
| Above F + 63.4 | r 59.6 or less up to F + 70; r 59.8 or less above |

- **The body's top is F + 63.4** (P + 67.2), as in section 3 and the checked body tier (head lead's 0.5 mm voxel grid of the v33 model, 2026-12-03): F + 62.5 to 63.4 reaches r 86.6, and F + 63.4 to F + 70 reaches at most r 59.6. An earlier F + 65 was a 2.5 mm band edge.
- **Body clearance to the camera** (#369). From the same grid: in a strip 12.5 either side of the 121 deg direction, over F + 50 to F + 65, the farthest head material is 43.9 out along 121 deg. The board's inner face is at r 62, so the gap is 18 between voxel centres. In a strip 19 either side, the bridge's band clears by 18 or more. At the earlier 338 deg the board's gap was 2.3. The generator does not hold the body model, so these are the head lead's figures, not generator checks.

**Frame mapping (owner, 2026-12-03, #295).** The designer's +x is machine -X, and the designer's +y is machine +Y. The owner also measured that Y_MIN is at the rear and X_MIN at the left, seen from the front where the operator stands. So machine +Y runs toward the front. A mask is loaded with its label ear to the front (owner, 2026-12-04, #240), so the ear is toward machine +Y, at 90 deg in the designer's frame. Until #530 this file put it at 270 deg, the rear. A point at radius a and designer azimuth t sits at machine X offset -a cos t and Y offset a sin t from the head axis.

**The mask on the head (#530).** The mask and storage generators use a third frame, the strip frame: x to the right and y toward the back, so the front is 270 deg. It is the designer's frame turned 180 deg: strip azimuth = designer azimuth + 180.

| Feature | Designer's frame, deg | Strip frame, deg |
| --- | --- | --- |
| The head's ball lobes, and the mask's ears (one ear under each lobe) | 0, 120, 240 | 180, 300, 60 |
| The ring's legs, +-8 | 60, 180, 300 | 240, 0, 120 |
| The mask's label ear | 90 | 270 |
| The middle of the mask's push flange gap | 270 | 90 |

The mask's frame was mirrored left to right in #530 to get there. As first drawn its ears were at 0, 120 and 240 deg in the strip frame, 180 deg off the lobes with the label in front. `tools/build_filter_cartridge.py` checks the ears against the lobes and the legs on every run.

### The head camera

The sensors lead chose a split camera, with the owner's OK of 2026-12-02. The head lead fitted it to the real profile above. Nothing is bought.

| Part | What | Size | Status |
| --- | --- | --- | --- |
| Sensor board | Arducam B0262, the 12 MP IMX477 Mini HQ module: M12 mount, 22-pin CSI, 650 nm IR-cut filter. It replaces the B0452, which is discontinued (#295, 2026-12-03) | Board 24 x 25; 10 thick | Board from the listing; thickness ASSUMED until the mount drawing is in hand |
| Lens | A 12 mm M12 lens. Field about 41 mm at 80 mm, about 0.010 mm per pixel, about 55 px per 0.564 mm module of the mask ID tag (#240) | 14 x 14, 20 to 25 from the board to the lens front | Not chosen. The generator uses 25 |
| Bridge | Arducam B0278 CSI-to-USB UVC adapter, standing on edge directly above the sensor board, joined by a 22-pin ribbon of about 22 mm | 38 x 38 x 16 | Arducam lists the B0262 as compatible; a bench check on the first set is still needed |
| Light | One off-axis amber LED, about 590 nm (direct-emission AlInGaP), on a 16 mm metal-core star beside the lens, tilted in. Deep red is avoided because of the 650 nm IR-cut filter. No ring light: a 30 mm ring around the lens does not fit inside r 87.7 | Star 16, on a 24 x 20 x 1.5 aluminum plate with a 12 x 16 flange; envelope 22.7 x 26.0 in plan, P + 29.3 to P + 51.5 | Place and holder from #346 (below); the LED part is not chosen |
| Cable | USB 2.0 through the X and Y chains to the back grommet UB (ADR-0031) | | Section 10 |

**Pose** (head-fixed):
- The optical axis is vertical, looking down, at r 74.0 and designer azimuth 121 deg. That is machine X +38.1 and Y +63.4 from the head axis (X = -74.0 cos 121, Y = 74.0 sin 121), toward the front on the head's +X side, 31 deg from the label ear.
- It was at 338 deg until #369 (owner, 2026-12-04). There the bridge pointed within 4.6 deg of the line from the chuck centre to the UV lid at its C2 park (#365) and hit the lid while the head stamped, and it was the part that reached farthest toward the left frame (about 83.4 toward -X at X0, past the 81.6 inner face). At 121 deg the bridge clears the parked lid at every site of a 210 mm substrate, by 124 over the chuck centre; the head body alone then limits stamping to about 59 % of the substrate (#365).
- The lens front is at P + 32.0 (F + 28.2), and the optical centre at P + 35.
- The board stands 24 radially and 25 tangentially. Its outer corners reach sqrt((74.0 + 12)^2 + 12.5^2) = 86.9, 0.8 inside r 87.7.
- The bridge's bottom is at F + 65 (P + 68.8). Its centre is at r 74.3, and its 38 x 38 face stands across the radius. As a 16 x 38 box squared to the radius its outer corners reach r 84.5; the head lead's fit gave r 87.2. Both are inside r 87.7.
- Every part lies between 80 and 162 deg, the free sector at r 75 between the legs at 52 to 68 and 172 to 188 deg; 121 deg is its middle. The generator checks the azimuths; the clearance to the body inside that sector is the head lead's voxel figure (above).
- **Light (#346, owner 2026-12-04).** One diffused amber LED 13 deg to one side of the camera, at CAD 108 deg (head lead's choice: the deepest part of the body's notch), r 74, 16.75 from the optical axis. Its star is tilted 12.0 deg in, so the diffuser points at the target under the optical axis, 80 below the optical centre. Glare is handled by a fixed reading offset: on a flat glossy target the specular spot lands 8.2 off the image centre on the light's side (machine dX -7.5, dY +3.4), and the head stops so the tag sits 10 off centre on the far side (machine dX +9.1, dY -4.1). Crossed polarizers or matte-laminated TZe are the fallbacks. The light's envelope here (`LedPlan`, `LedAboveP`) is the holder generator's light rounded outward; the holder generator checks that its light stays inside it.

- **Over a held mask (#530).** The light (108 deg) and the lens (121 deg) stand between and over the held mask's label ear (90 deg) and one of its ball-lobe ears (120 deg) in plan, but well above both. The label ear's top is at P + 1.87 with the ring seated and P + 3.97 with it raised; the lobe ears' magnet bosses, the mask's highest part, are at P + 3.47 and P + 5.57. The light's bottom is at P + 29.3 and the lens front at P + 32.0. The generator checks every camera part against the bosses in the raised state. The tag is read before the pick, with no mask held.

**What it sees.**
- At Z0 the library tag is 84 mm from the optical centre, so the 80 mm image is taken about 4 mm below Z0.
- A held mask cuts 4 % of the field width. Tags and stencils are imaged with no mask held.
- The 75 mm stencil and the 220 mm substrate are larger than one field, so the gantry takes a mosaic.

**Why not the one-board 38 mm camera.** A 38 mm square board keeps its corners inside r 87.7 only with its axis at r 66.6 or less: sqrt((66.6 + 19)^2 + 19^2) = 87.7. That axis is over the held mask's rim (r 66.5), so the held mask blocks its view at every pose.

`tools/build_head_interface.py` (`WithCamera`, `CameraParts()`) builds the camera as three boxes and the light as a prism (its plan outline `LedPlan`, extruded over `LedAboveP`). It writes them in the head frame to `16-03_Head_camera_v01_ref.step`, and at the T1 pick to the assembly STEP. It checks that every part stays inside r 87.7 and above P + 28.8, that the parts do not overlap each other, and that each part stays inside the free sector. The light's envelope reaches r 87.15 (the heat plate's flange), 0.55 inside r 87.7. These are hard checks although the lens height and the board thickness are UNMEAS: a part that leaves the zone with the assumed sizes fails, and the report says which sizes are assumed. It also checks that each part lies inside the gate's checked envelope (#341). The camera stays inside the zone rule, so a camera change inside the zone does not change the keep-out zone table.

### The camera holder and light

`tools/build_camera_holder.py` (#346) generates the holder, the light, the cable path and their checks, and writes `CAD/16_head_interface/16-10_Camera_holder_v01` (FCStd, `_assembly.step`, `_checks.txt`, `_sketch.png`) and the parts `16-11` to `16-13`. It reads the camera pose and the sensor zone from this generator, loaded up to its `Main()`; it never retypes them.

| Part | What | Status |
| --- | --- | --- |
| Holder, `16-11` | One ASA print. A spine with its inner face at r 61 along 121 deg rises 25 above the head top and bolts to our Z carriage adapter with two M4. A foot over the B0262 at P + 62.6 to P + 65.6 carries the board on four posts (M2 thread-forming, the Pi V2 hole pattern), with a window for the 22-pin FFC. Four bosses on the spine's outer face carry the B0278 on edge, its bottom at F + 65. A wing carries three cable tie bars, and an arm reaches down to the light | The adapter face is ASSUMED (owner measurement); the B0262 and B0278 hole patterns are ASSUMED |
| Heat plate, `16-12` | 5052-H32, 24 x 20 x 1.5, with one 12 x 16 flange bent up on its outer edge, held by two M3 button heads into heat-set inserts in the arm's land block. Laser-cut flat (`.dxf`) and bent; anodize or paint it black | The flange's outer top corner reaches r 87.11, 0.59 inside the zone: the bend tolerance must hold it there. In the model it has 0.09 left before the holder generator's 0.5 zone margin fails, and about 0.02 before it leaves `LedPlan`: a design change that moves it out must also widen `LedPlan` |
| Diffuser cap, `16-13` | Natural ASA, OD 9, 0.8 mm window, bonded to the star around the LED. Its lowest point is P + 29.35, above the zone floor at P + 28.8 | |
| Cable | The star's pigtail, a 2-pin inline connector on the wing (P + 86 to P + 106), and the 4 mm two-conductor cable to the chains (section 10). The top tie bar is the strain relief at the cable exit. Only the star and the connector are at the head: the constant-current driver and the SSR are in the control box, switched from Pi GPIO BCM 12 (#373) | |

**Heat.** The design point is 0.5 W continuous: #373 caps the driver there, and nothing turns the light off. Steady state at 30 C ambient, by natural convection and radiation from 1417 mm^2 of plate, flange and star, with no credit for conduction into the arm: a black plate runs at 58 C (junction 65 C), a bare one at 74 C (junction 81 C). Both stay at or below 80 C under the ASA arm, which the generator checks; ASA's heat deflection temperature is about 95 C.

**Optics.** Over the +-20.5 field the irradiance is 63 % to 100 % of its peak, for a Lambertian source at the diffuser. The star clears the lens by 1.8. The light reaches the whole field, and the camera sees the whole field past the light.

**Fit to the head.** The generator samples every surface every 0.8 and checks it against the published profile above and the head lead's sector profile (F + 25 to F + 75, 70 to 150 deg); the least clearance is 1.2, from the spine's inner face to the r 59.8 tier above F + 75. The head lead's voxel fit of the assembly STEP against the Gripper-B v33 model passed (2026-12-05): no head material within 10.2 of the holder or 12 of the other parts. Above the head top neither covers it, because the Z carriage and our adapter are not modelled. Below the head top the holder, the bridge and the connector lie inside the gate's checked envelope, whose sensor tier holds r 87.7 above P + 67.2 (#341). The spine's 25 above the head top is outside it: there the gate has only the mast placeholder (r 50) until #385 models the moving Z assembly.

### The thickness probe

The probe tip stands at P + 28.8 or higher, so its working distance is at least about 30 mm plus the scan clearance. During a grid scan over the chuck, the body (r 87.7 from P + 25.7) must also stay above the bowl rim. With the photo estimates (the rim about 52 above the chuck, at about r 95) that gives P >= film + 28.3. The probe tip is then at least 57.1 above the film (#295, 2026-11-29). A shorter working distance needs a slim drop arm into the bowl, which changes the envelope.

### Still open

- The B0262's mount drawing and lens height (the lens sets the board's height).
- The B0278 with the B0262, on the bench.
- The LED part: its pad positions against the diffuser cap, junction to solder point, and the current for about 10 lm (#346, #373).
- The Z carriage adapter's face and holes, and how far above the head top the holder may rise (#346).
- On the bench: the plate temperature at 0.5 W, the glint and the reading offset with a glossy tag (#346, #240).
- The top of the sensor zone, at the Z carriage, and the envelope of the moving Z assembly above the head top, the holder's spine included (#349, #385).
