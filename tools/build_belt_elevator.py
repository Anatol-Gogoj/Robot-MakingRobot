# Builds the belt drive of both storage towers (issue 267) and checks it in 3D.
#   Library tower (mask columns A and B, new U axis) and cartridge tower (C fresh, D spent, I axis): each is ONE
#   shared belt tower. A 17HS08 pancake stepper turns a home-built 50:1 worm stage (McMaster 57545K633 steel worm,
#   McMaster 4037N133 nylon wheel, run dry) on an 8 mm common shaft that carries one GT2 60T drive pulley. One loop
#   per tower: one column's carriage clamps the rising run, the other column's carriage the falling run, so the two
#   pads move in opposite directions by the same amount. Both carriages ride profile rails on one rigid metal spine.
#   The worm holds both stacks with the motor unpowered.
# Design basis: the 2026-11-27 belt elevator study (local, not in the repo) and its two predecessors, the
# 2026-11-20 storage study lanes L-E (library columns, cage) and C (cartridge tower). Every value below names
# its source or says ASSUMED. Changes this model makes to the study are marked CHANGED with the reason.
#
# Run with FreeCAD's console:  freecadcmd tools/build_belt_elevator.py
# Writes CAD/15_storage_towers/ (CAD group 15, docs/layout/CAD_NAMING.md): the FCStd (snapshot state, every part in
# a group tree), an assembly STEP, one STEP per printed, cut or steel part (placed at the origin, in model
# orientation, named by PartFiles) and the check report.
#
# Frame: as tools/build_mask_stowage.py: x = mm from the strip's left edge (machine +X to the right), y = mm from
# the inner front wall (toward the back), z = mm above the table. Column positions come from that generator's
# Layout(): library column A sits at its L2 position, B at L1, C and D at C and D. No column moved in v2.
#
# v2 (2026-11-28, LEGO_BRIEF_V2: "one shared belt tower per elevator, and nothing flimsy"). The owner rejected v1
# for its four belt towers (a loop, an idler bracket and two guide rods per column) and its thin cantilevers
# (8 x 6 printed pad arms, free-standing 8 mm rods in 20 mm printed feet, brackets on rod tops). v2 merges two
# design lanes, each named in the CHANGED notes below; the model holds exactly two belt loops (checked).
#   Library tower, lane lib-alt. CHANGED: one GT2 60T loop "AB" in the x-z plane at y 191, between columns A and B,
#   on v1's worm stage (unchanged, shaft along y at x 114, now 100 mm long, y 117..217, with one printed pillow
#   block). Carriage A clamps the -x run and carriage B the +x run. The spine is a 6061 rectangular tube
#   38.1 x 19.05 x 3.175 (1.5 x 0.75 x 1/8 in, stock size ASSUMED) at x 52.9..91.0, with a 4.76 mm 6061 fin on its
#   -x face from the 6.35 mm 6061 base plate to the spine top (anchor and top brace). One MGN12 rail is screwed
#   along each y face (A on -y, B on +y). Each carriage is two MGN12H blocks 55 apart, a 6.35 mm plate (A: mild
#   steel, B: 6061) with a belt clamp tab, a 6.35 x 30 mm 6061 arm under a 6.35 mm 6061 pad disc (r 58, hole r 30)
#   and a 3.18 mm ring r 47..58. Carriage A's steel (plate, bias bar, tab) is the study's 612 g bias. The idler
#   runs in two printed 608 sliders (4 mm walls) on two 6061 cheeks under a 6061 head plate on the spine top.
#   The reference cages' top-ring slots follow the new arm roots (A about 84, B about 276 deg; B's arm crosses
#   ring B), a change to L-E's cage. LabelAngle stays 270 (build_filter_cartridge.py is not edited).
#   Cartridge tower, lane cart-fixed. CHANGED: C and D stay at their v1 positions; the tower stands in the wedge
#   between their tubes on the +x side (x 237..257.5 near y 153.7). One loop in the y-z plane at x 245.5: a 60T
#   drive pulley on a shaft along x at z 40 (under the tubes) and two 20T toothed idlers at z 336.5 for the top
#   U-turn. Carriage D clamps the -y run, carriage C the +y run. The spine is a 5/8 x 3/4 in 1018 steel bar on a
#   steel base bar (slotted for the runs) and two steel posts; one MGN9 rail on each y face, two MGN9C blocks per
#   carriage. Each carriage is one machined 6061 part: a 3/16 in plate on the blocks and a 3/8 in web through its
#   tube's slot (now at -39.9 deg for C, +39.9 deg for D) into the bore under a 3/16 in 6061 pad disc (r 54). An
#   idler head on the spine top carries both idlers; a 6061 tie runs from it over D's rim to a 1 in square steel
#   front post in front of D (brace in y, the spine's weak axis). v1's worm stage parts are kept and turned 90 deg
#   (wheel axis along x, motor toward +y), with a housing 1.5 mm narrower along the wheel axis.
#   Kept from v1 (lane cart-d): D's landing top 339.5 under the eject face 355 (a 15.5 mm drop) with a 1.5 mm
#   lead-in on D's rim. Kept checks: every v1 check (MinGap 1.0, HeadMargin 2.0, stack zones with the label ear,
#   clamp windows, 62 head poses, the drop path, bounds). ADDED: S1/S2/S3 structural checks and the brief's rules
#   for both towers (LibStructural, CartStructure), the loop count, and MinGap from the cartridge tower's fixed
#   parts to every stack zone, cage and tube.
#
# v3 (2026-11-28, #282): v2 rebuilt on the storage interface (tools/stowage_interface.py, #279) in its revision B
# (approved by the storage lead and the control box lead; it lands with this model in #288). CHANGED throughout:
#   Interface. Positions, faces, travels, keep-ins, cable routes, the head's swept volume (#278's Gripper-B tiers with
#   the ring-floor rule) and the payload columns come from the interface (SI, and IF for its solids); the 62
#   hand-picked head poses are gone. Every part stays inside its owner's keep-in at every state, enters no cable
#   route, and meets no head volume (InterfaceChecks). Rigid parts stay at x <= 253.5 over the box's slide band.
#   Library. The fin and base plate stay inside LibrarySpine (the fin's foot no longer spreads under the columns);
#   the pillow block moves to y 199 and the collar past it; the fin counts non-composite; MGN12H values are read from
#   HIWIN; block roll and the arm's twist are in S3; carriage A's pad parts are steel and its bias bar grows a block,
#   so the one-way load with B full is over 6 N; the plate covers both blocks; bottom rail stops; a PE lug.
#   Cartridge. MGN7H blocks (MGN9 is too wide for the slide band), a hollow 3/4 in steel tube spine on a steel saddle
#   (D's beam cable runs inside it), the loop plane at x 243, posts and base plate inside x 253.5, the belt clamps
#   recessed in the plate ends, access holes in the webs for the block screws, the drive shaft's 608s in 6061
#   carriers, bottom rail stops, flats on both tubes, a PE lug on the idler head. No front post or top tie.
#   StorageTie. A 2 x 37 steel bar on edge through the C-D gap, from an arm of the library head plate to the
#   cartridge spine: it braces both towers' tops in x.
#   Review findings of #282: the worm wheel's stall is held to KHK's 200% starting-torque basis; belt preload 25 N per
#   run; bias on the A-B imbalance; base plate torsion through the belt slots; PETG creep in the S1 chains; joints
#   with fastener checks (Joints); rail end stops; the cage top ring in three segments inside r 66.
#
# v4 (2026-11-28, #300, layout D1 of the 2026-11-28 v4 capacity study, owner's choice): more masks and cartridges with no
# tabletop cut-out, on the storage interface's revision C (counts, pad lows, travels, routes). CHANGED throughout:
#   Capacity. Library 44 masks (v3 32), cartridge tower 42 (v3 40). A coupled belt tower is bound by its carriage window
#   (the stroke plus the carriage's height between the loop's turnarounds), so v4 makes the turnarounds smaller and the
#   carriages shorter. 46 cartridges on two MGN7C per carriage fail S2 on the catalog values (stowage_interface.py
#   Counts); 44 without the cartridge base bar leave the spine nothing to stand on over the drive.
#   Drives. GT2 30T drive pulleys on both towers' shafts at z 40 (v3 60T), so the S2 torque on the worm wheel is under
#   KHK's rating itself and v3's stall decision is retired (its after-stall inspection rule stays). 1.2 mm of belt per
#   motor turn, 666.7 steps per mm at 1/4 step (#396; firmware #393). The U and I drivers run at 0.5 A (owner
#   decision 2026-11-28, the lowest setting on the common TB6600 DIP table: a 94 N stall at the pad).
#   Library. A 20T toothed idler on an M5 axle at z 320 in two 6061 cheeks (v3: a 60T in printed 608 sliders at 299.5)
#   under a 4.76 head plate at z 332.09; the spine and the MGN12 rails run from z 12.35 to the head plate. Each carriage
#   rides two MGN12H 46.4 apart (v3 55) with the pad 58.84 over the pair's centre; the clamp tabs sit on the runs' mean
#   line (a 30T at the bottom and a 20T at the top tilt each run 0.65 deg). Carriage A's bias block hangs to 2 mm over
#   the table beside the spine, notched over the drive shaft, and its pad disc is 9.53 mm steel. The pad arms move
#   1.5 mm toward -x (x 69..75.35), off the worm housing (x 77), which they now pass at the low pads: v3 met the 1.0 mm
#   rule there only because its arms never came down to the housing's height. The spine foot shrinks to the tube's
#   plan, the beam cables leave it through its +x face, and the base plate steps round carriage A's bias block.
#   Cartridge tower. A 30T drive on D's run (the worm wheel's axis moves from y 153.69 to y 144.15) and a 20T idler on
#   C's run at z 40 on an M5 axle in a 6061 block, the base bar 9 mm lower (z 53.5..59.85), webs re-derived from the new
#   lowest pads, D's tube from z 133.5 (v3 140).
#   Cage (L-E reference). The spiders move from z 125..130 to 97..102, as rings r 45..65.5 gapped at the pad arms on
#   three legs each (the v3 posts on the column axes stood where the pad arms now pass).
#   Routes (interface revision C): the U motor band at y 100..112, the library beam cables east under the drive, the I
#   motor floor run widened toward -x, screw-down tie bases and a tie post in the ULM riser (CableTies), and a check
#   that every tie point sits on a part.
#
# Stock thicknesses (#410, 2026-12-07, storage lead's OK): the flat parts whose process was TBD (#326) are cut by
# SendCutSend at a thickness it stocks (materials pages read 2026-12-07: mild steel .030 .048 .059 .074 .104 .119 .135
# .187 .250 .313 .375 .500 in; 6061-T6 .040 .063 .080 .100 .125 .187 .250 .313 .375 .500 .625 .750 in; laser +-.005 in)
# or are machined. CHANGED: the rail stops 5.0 -> 4.75 (cut by hand from 3/16 in 1018 bar: under SendCutSend's
# minimum part size), the bias bar 9.775 -> 9.525 (.375), pad ring A 3.18 ->
# 3.43 (.135; ring B stays 3.18, 6061 .125), tab A 16.75 -> 17.0 deep (it starts at the bias bar's face), and the
# StorageTie 2.0 -> 1.88 (.074, centred in the C-D gap) with a 5.5 clearance hole for its PE screw (was tapped M5). The
# four 608 bearing carriers stay 7.0 and are machined: they locate the drive shafts' 608s, and a laser-cut seat
# (+-0.127 with kerf taper) is not where that tolerance belongs; at 7.95 the cartridge's hub-side carrier also comes
# 0.05 off the wheel hub (grown inward) or into the library worm motor (grown outward). #410 left the cartridge idler
# block (15-42) and head (15-43) to #430, below.
#
# Cartridge idler mounts (#430, owner 2026-12-07: keep the McMaster 3693N11 idler). v4 drew the Ooznest idler (8.5
# wide) and fastened the block and head with M4 tapped into their thin edges (0.97 and 1.22 walls round a 3.3 tap
# drill), the head into a spine end plug it overlapped by 2.7 in x. CHANGED:
#   idlers: McMaster 3693N11 (page and drawing read 2026-12-07): 10.00 wide, 7.00 between the flanges, flange OD
#   15.00, tooth tips 12.22, centered on the belt at x 238.0..248.0; each idler is clamped between a 0.5 shim at its
#   plate and a 0.5 shim under its nut, so the nuts move 1.0 toward -x.
#   head (15-43 v04) and bottom block (15-42 v02): 6061 .187 (4.75), laser, x 248.5..253.25, 0.5 off the idlers' +x
#   flange, filled by a shim). No joint is tapped into a plate's edge.
#   head: a tongue drops into a 12.0 slot milled down the spine's +x wall (15-37 v04); 2 x M4 flat head go through the
#   tongue's countersunk holes and two aluminum spacers across the bore into holes tapped in the spine's -x wall.
#   The head's bottom edge bears on the spine's y walls (the slot runs 1.0 under the tongue), so the idlers' load
#   reaches the spine in bearing; the screws take its moment. The end plug is gone.
#   bottom block and belt tension (#439's cartridge side, storage lead 2026-12-07): the block carries the axle and
#   slides in z, so C's run stays vertical, in an open slot in the leg of a steel angle 1 x 1 x 1/8 in cut 19 long
# (15-59) whose foot is on the cartridge sole (#442): 2 x M4 over steel sleeves in the slot, tapped into the block,
# guide it
#   and take the strand's pull and its moment in bearing; they are never loosened. An M4 cup-point set screw tapped
#   in the base bar (15-41 v04) bears on the block's top edge and holds the belt's upward pull; turning it is the whole
#   adjustment: +-2.0 of travel about z 40 sets the loop length +-1.7 (no toothed steps). CHANGED (#439): the belt
#   ends mesh with a printed rack in the carriage's groove (CartGroove), the fixed belt end.
#   the lower cartridge worm housing (15-34 v04) gets a relief round the bottom axle's end, over its travel, where the
#   moved nut would have reached into its +x face; its wall there stays 5.5 (printed-wall rule 4.0).
#   The carriage webs keep v4's stop (PC WebStopX), so 15-44 and 15-45 do not change; the sweep checks them.
#
# Cost-down edits and spine base joints (#436 with #443; COST_DOWN_2026-12-07.md, storage lead 2026-12-07). CHANGED:
#   library spine foot (15-11 v03, SendCutSend CNC): an integral spigot in the -x end of the tube's bore (LA
#   FootSpigot), clamped by 2 x M5 along x from the fin's -x face, through the fin and the tube's -x wall, into holes
#   tapped through the spigot; the bore's +x part stays open for the beam cables. The foot's y faces are relieved 0.3
#   under the rails (LA RailRelief), so each rail seats on the tube only. The PE lead moves from z 38 to z 72 (LibPe),
#   above the spigot. The library clamp holds even the S2 moment; the cartridge clamp holds S1 and S3 and may slip
#   at S2 (reported; the picks are re-taught after a stall). Torques allow for threadlocker (Mat TorqueK).
#   cartridge saddle (15-38 v03, 3/4 in 1018 bar) and spigot (15-60, new): one M5 from the spigot's top, through the
#   spigot and the saddle, into the base bar (15-41, tapped M5) clamps all three, fitted before the tube: from below
#   the base bar every head is within 0.64 of the drive's hub flange, the saddle's -x face is 0.25 off the worm
#   housing, its y faces carry the rails and +x is SlideX. The spigot (50 long, grooved under the rails' M2) is fitted to the tube's bore at most
#   0.05 per side (PC Spigot*), and the tube is clamped on it by 2 x M4 from its -x face, tapped through into the
#   spigot's axial bore (a friction clamp: the spine's S1 base moment about x reverses over the fill states, so a
#   loose fit would be a repeatability error). The saddle's y faces are relieved 0.3 x 3 at the joint edge only (PC
#   SaddleRelief): the lowest blocks ride wholly over the saddle, so the rails seat on both parts there.
#   15-16 (v04, machined): the floating bearing of the library shaft (#441 locates the shaft at the two carriers): a
#   blind 22 H7 seat 8.5 deep from its +y face, the 1.5 lip on its -y face with a 19.6 hole (LA PillowLipR), so the
#   lip clears the turning inner ring.
#   the C and D tubes: printed PETG parts with STEPs (15-61, 15-62), still in the reference set for the checks.
#   Joints: the library head plate's angles in prying tension; the saddle and spigot rows replaced (#443).
#   Cost-down edits 4 and 5 (laser 15-16 and carriers, bonded seats) are dropped: the owner mills the 22 H7 seats, and
#   the carriers (15-31, 15-36) stay machined and unchanged. Edit 1 (the posts) is dropped: #390 removes them. Edit 3
#   (a laminated foot) stays out.
#
# Pad arm root joint (#440, 2026-12-07; tower audit #435, blocker 2). The library pad arms butted end-on onto the
# carriage plates over block 1, and their 2 x M4 had no screw path. CHANGED: a 6061 root block (1/2 x 3/4 in bar, 26.9
# long, 15-64) on each arm's -x face, screwed into a new ear of the carriage plate past its -x edge (2 x M4) and into
# the arm (2 x M3 flat head); the arm's root is notched over the M3 block-screw heads it covers (two on A, one on B). The arms and the
# pads do not move. The checks count the root rigid while the joint stays closed, and check that it does (LA
# RootTorque, Mat TorqueK) under S1, S2 and S3.
#
# Worm stage (#441, 2026-12-08; tower audit #435 blocker C, review #451 items 5 and 6). The wheel's 2 mm roll pin
# could not be driven once the wheel was in its housing, nothing held either housing down against the worm's
# separating force, and neither shaft was located along its axis. CHANGED, agreed with the storage lead:
#   drive shafts, cross-located: every 608 carrier (15-31, 15-36) gets a blind 22 H7 seat 5.5 deep from its cavity
#   face and a 1.5 lip with a 19.6 hole on its outboard face (P SeatDepth608, LipR608; SKF 608-2Z: D2 19.2, Da max
#   20), so each 608 stands 1.5 into the cavity and takes the thrust toward its own side. The wheel hub is faced 2.0
#   shorter (P WheelHubFace, on a lathe or the knee mill, the spares too) to make that room on the hub side. Printed
#   spacers 8.1 x 12 (SKF da max 12) run from the wheel's face and its hub's end to the inner rings, 0.1 short each
#   (P EndPlayEach), so the shaft's end play is 0.2. The shaft block 15-16 stays the floating bearing (#436).
#   wheel pin: co-drilled through hub and shaft in a jig at the new hub's middle (P pinV, 4 from the face band), a
#   McMaster 91611A114 spring pin (ISO 8752, 600 lbf double shear), pushed in from -u through a 3.0 hole in the
#   housing's left wall (P PinAccessR) and punched out toward +u.
#   worm shafts, cross-located: the left wall's 626 seat is blind from the cavity with a 2.0 lip and a 16.5 hole on its
#   outboard face, the rib's 626 seat has a 2.0 shoulder with a 16.5 hole on its +u side (SKF 626-2Z: D2 16.5, Da max
#   16.6), and printed spacers 6.1 x 10 (SKF da 8.4..11) run from the worm's ends to the inner rings. The worm's S2
#   thrust (about 51 N) no longer reaches the motor's bearings.
#   hold-down: 4 x M3 low head (DIN 7984) from above through the lower half's cavity floor (counterbored) into M3 tapped
#   in the sole (SI.SoleHoles; #442 had them from below into inserts), so a wheel swap lifts the lower half off its
#   carriers with the wheel inside it and never moves a sole; and at the left wall 2 x M3 studs (threaded rod),
#   tapped into the sole through clearance holes in both halves, a washer and a nut on a 3.0 step in the housing's top
#   corners (under carriage D's lowest place); at the motor end the motor's 4 screws join the split motor wall's
#   halves. No heat-set inserts (storage lead: no insertion pressure beside the 626 seat).
#   service: the cartridge housing's +x face is trimmed 1.0 inside the spine's -x face (PC ServiceTrimGap) so its
#   halves lift and leave toward -y with C and D run up; the library upper half sits under cage A's spider and comes off only with cage A lifted off
#   (OperatingRules, docs/storage/ASSEMBLY.md). The motor wall splits at the worm axis with the rest of the housing,
#   so the worm and the motor lift out as one unit, and a wheel swap lifts the lower half off its carriers with the
#   wheel inside it.
#   checks: end play, the 15-16 float with it, the pin, the inserts, the 626 lip and shoulder, the cartridge upper
#   half's lift path, and the crash case: every member's S2 row is checked at 110 N, the bound #446 puts on the Z
#   float over the towers (SI.TowerLoads FloatBoundN); a larger bound fails the check.
#
# Holes and part files (#427, absorbs #416; storage lead, coordinator 2026-12-08; tower audit #435 and review #451). Every
# screw of both towers is one row of a fastener table (Fasteners: its BoM label, size, head, axis, length, and what each
# part it passes gets), and the holes are cut from it (ApplyHoles), so the checks, the assembly STEP and the part STEPs
# see the same holes. CHANGED: the rivet nuts are tapped holes (#416); the undesigned joints are designed (the spine
# foot's two angles 15-81 (#500: replaced by the foot's ears), the head plate's two angles 15-82, bias bar, fin, pad ring, disc, 15-16, base bar to posts);
# the library block and tab screws are flat heads (the worm housing stands 2.1 in front of plate A); the four 608
# carriers are one part (15-31); the spine tube (15-80) and the printed tie base (15-83) are parts. ADDED: the Holes
# check, the copies check, and per part a holes notes file, a template (laser, drilled in house) or a drawing
# (machined, stock), with the STEP as the shop gets it (ShopShape). #427 left the StorageTie's end joints out (no room in
# the interface's keep-ins); #458 designs them (below).
#
# Teardown set B (#481; the 12-09 tower teardown C9, C12, C13, coordinator rulings and the storage lead's conditions).
# CHANGED:
#   bearing seats (C9): the four carriers 15-31 (v07) and 15-16 (v07) get 22 H7 through bores, ordered at a 21.75
#   pilot and reamed once by the owner (PilotAllowBy; a 22 mm machine reamer, McMaster 8851A76, 19.03 shank in the knee
#   mill's 3/4 in R8 collet), so no seat needs a boring head. The carriers' bearings are flanged F608-2Z (McMaster
#   57155K629, drawing read 2026-12-09: width 7.00 over the flange, flange 25 x 1.5); each flange lies on its
#   carrier's cavity face, where #441's 608 stood 1.5 out of it, so the bearing keeps #441's place: each flange stops
#   its bearing moving outboard, the pair locates the shaft both ways, and the spacers, the end play and the wheel
#   are unchanged. 15-16 keeps a plain 608, now free to slide in its bore; its walk is bounded by its inner ring's
#   gaps (the float check), with at least PillowWalkMin of the outer ring in the bore at either end.
#   rail screws (C13): the MGN12 rails take an M3 in every second hole and both end holes (FX Mgn12Skip), 7 per rail
#   (was 12), gated by a rail-screw row under Joints (RailScrewChecks) and the S1 chain with the rail's span between
#   screws; every MGN7 screw stays (ruling). 15-80 v02.
#   rails (C12): matched HIWIN sets, bought cut to the model's lengths; no model change (the purchase BoM).
#
# StorageTie end joints (#458; storage lead 2026-12-08, interface: SI TieJointKeep). Bent end tabs on the tie were ruled
# out: SendCutSend's .074 mild steel bend (effective radius .063, die .472, cut features at least half the die from the
# bend line, https://sendcutsend.com/bending-calculator/ and /guidelines/bend-deformation/) puts any hole beside a bend
# at least 3.5 + r off the tie's plane, which is in the cartridge spine's corner at +x (the tie is on the spine's
# centreline) and on mask A's ear at -x. The tie stays a flat laser part (15-47 v04, every hole laser cut) and is
# screwed face to face to a side bracket at each end, friction joints (TieJoint): at -x a 6061 flat bar under the head
# plate's arm (15-88, stock, sawn and drilled), screwed down through the arm by 2 x M3 in counterbores, holding the tie by
# 2 x M3 tapped in it; at +x a machined 6061 block on the spine's -x face (15-87, SendCutSend CNC), 2 x M4 into the
# spine's wall under the tie and 2 x M3 tapped in it for the tie. The spine's PE lug moves to z 262 (PC PeZ). The
# joints' stiffness is in the prop (kPropX) and their S1, S2 and S3 rows are under Structure.
#
# Shaft plate (#496; the 12-09 cost-down CS1.2, coordinator ruling). CHANGED: the library shaft's floating 608 sits in a
# laser 6061 .375 plate (15-113) in place of the machined block 15-16; its seat is lasered as the 21.75 pilot and reamed
# to 22 H7 with the carriers' (storage lead's ruling F3: a 22.2 bore cut to size left the shaft's S2 bending 9 um from the
# rule); it stands on 2 x M4 from below into square nuts in T-slots of its bottom edge. ShaftPlateChecks gates the fit
# and, at its loosest, the shaft's bending and the carriers' loads.
# CS1.1 (KFL08 flange units for the carriers) is not in this change: on the library's high side carriage A sweeps 2.1
# behind the housing face, and on the cartridge the drive pulley and the library motor stand 0.5 off both faces.

import csv
import math
import os
import re

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)

# ---- load build_mask_stowage.py (and through it build_filter_cartridge.py) without running its Main()
Src = open(os.path.join(Here, "build_mask_stowage.py"), encoding="utf-8").read()
Cut = Src.rindex("\nMain()")
Sto = {"__file__": os.path.join(Here, "build_mask_stowage.py")}
exec(compile(Src[:Cut], "build_mask_stowage.py", "exec"), Sto)
SL, CartP, MaskP = Sto["L"], Sto["CartP"], Sto["MaskP"]

# ---- ADDED (v3): the storage interface (#279). Numbers come from tools/stowage_interface.py; the keep-in solids,
# the head's swept volumes (Gripper-B tiers from #278 with the ring-floor rule) and the payload columns come from
# tools/build_stowage_interface.py, loaded without running its Main(), so this model is checked against exactly
# the solids the interface checks itself with.
import sys
if Here not in sys.path:
    sys.path.insert(0, Here)
import stowage_interface as SI


def LoadGenerator(name):
    """Execute a generator's source up to its final Main() call and return its namespace."""
    path = os.path.join(Here, name)
    src = open(path, encoding="utf-8").read()
    ns = {"__file__": path}
    exec(compile(src[:src.rindex("\nMain()")], name, "exec"), ns)
    return ns


IF = LoadGenerator("build_stowage_interface.py")

Version = "v20261210-W"     # CHANGED (#497): no owner hole work in the laser parts (merged onto V).
                            # v20261210-V (#502): L-J, the library beams' junction tray 15-138 on
                            # strap J5 with its boards and plugs (JunctionParts), the Beam junction checks, the plugged
                            # pigtails' BoM lines; interface revision R. v20261209-U (#500): the foot 15-11 v06's ears hold it to the sole (15-81 gone), the root
                            # blocks 15-64/15-84 SendCutSend CNC; interface revision Q. v20261209-T (#501): shafts, cage rods, studs and bars bought to length (Misumi), the rail
                            # stops as ledges of 15-11 v05 (15-17 retired), stock 14 strap spacers; interface
                            # revision P. v20261209-S (#498): spacers 0.15 short with shim rings (15-73 to 15-79 v03), the bars'
                            # end angles 15-67 replaced by cast 2020 brackets; interface revision O.
                            # v20261209-R (#496): the library shaft plate 15-113 (laser, 15-16 retired);
                            # v20261209-Q (#494): the cage lock is McMaster 99607A273, M3 x 16 uncut on a 2.0 printed
                            # boss on the fin socket, its head modelled as a 6 x 3.5 collar and a 7.5 x 3 knurl;
                            # interface revision N (the library's
                            # host fill limit 42); v20261209-P (#482): the library cages built (CG), the ear keys, the idler
                            # guards (GD), one short strap width; v20261209-O (#475): the C and D tube magazines (design A2): comb ledges, the
                            # magazine seat 15-89 and 15-97, the D riser, CB1's receiver on a spine bracket, C's riser
                            # tie L7 on the seat (D lifts out; C waits for CB2's fixed ends); v20261209-N (#481):
                            # reamed through seats, F608s at the carriers, the MGN12 rail screws in every second hole;
                            # v20261209-M (#480): the 12-09 teardown set A (shop files: laser profiles, through taps,
                            # least-hole pilots; two screws per library beam arm); v20261208-L (#478): the cartridge
                            # pad's four comb notches (15-46 v04); v20261208-K
                            # (#473): the cheeks' 3.0 ligament, M3 nuts on the pad arms' root screws,
                            # SendCutSend's taps; v20261208-J (#458): the StorageTie's end joints (TieJoint);
                            # v20261208-I (#460): both MGN7H screw columns (RailX 243, 1/4 in carriage plates, square
                            # -x end, 8 clamp bars); v20261208-H (#427): every screw's holes and the part files;
                            # v20261208-G (#441): worm stage
                            # pinned, held down and located; v20261208-F (#442) put
                            # the towers on two sole plates, held to two 2020 bars between the gantry's
                            # lower members (interface revision G); v20261128-E (#300) was layout D1, revision C
SoleT = SI.SoleT            # ADDED (#442): every part that stood on the bench stands on a sole this thick

# Output files (issue #312, relayout #271): CAD group 15 names from docs/layout/CAD_NAMING.md. Version above stays the
# design revision the checks print; the file names carry an integer version per part, counted over the -A, -C, -D
# and -E sets in git history (CAD_NAMING.md rule 4). A print name is ID_Part_vNN_<material tags>_<N>pcs_<process>;
# TBD marks a process the owner has not chosen yet. Every exported PartKey must have a row here.
OutDir = ("CAD", "15_storage_towers")
ModelStem = "15-10_Belt_elevator_v04"
PartFiles = {
    # CHANGED (#436): v03, the integral spigot, the rail relief; SendCutSend CNC
    # CHANGED (#501): v05, the rail stops are ledges of the foot (LA RailStopH, RailStopT; 15-17 retired)
    "LibSpineFoot": "15-11_Lib_spine_foot_v06_6061_1pcs_machined",     # CHANGED (#500): v06, #501's ledges and the two ears
    # CHANGED (#436): v04, the spigot clamp's 2 x 5.5 holes
    "LibSpineFin": "15-12_Lib_spine_fin_v06_6061_4.76mm_1pcs_laser",     # CHANGED (#482): v06, the cage sockets' 2 x M3
    # CHANGED (#442): v04, grown into the library sole plate under the whole library tower (SI.Soles), with its holes
    # CHANGED (#441): v05, the worm housing's 4 holes tapped M3 at the floor's corners (were M3 countersunk from below)
    "LibBasePlate": "15-13_Lib_sole_plate_v11_MIC-6_6.35mm_1pcs_laser",     # CHANGED (#497): v11, the carriers' and 15-113's screws from above into taps, no countersink; #500's v09: the foot ears' M5 7.0 out
    # CHANGED (#417): v04, the web joins the arm. CHANGED (#439): v05, its wide part over the wider cheeks (to x 132.75)
    # CHANGED (#497): v10, the draw screws' holes moved in, SendCutSend countersinks for the tie bracket's flat heads
    "LibHeadPlate": "15-14_Lib_head_plate_v10_6061_4.76mm_1pcs_laser",     # CHANGED (#458): 2 x M3 counterbores
    # CHANGED (#482): v09, 2 x M3 tapped for each cage's locating pins (set screws) and 1 x M3 for the library
    # idler guard, on top of #480's v08
    # CHANGED (#439): the cheeks hang on draw screws and differ (LA CheekXSide): 15-15 is the hub (-y) cheek, v04, and
    # the plain (+y) cheek is 15-68
    # CHANGED (#497): square nut windows for the draw screws (were edge-tapped)
    "LibIdlerCheek": "15-15_Lib_idler_cheek_hub_v08_6061_6.35mm_1pcs_laser",
    "LibIdlerCheekPlain": "15-68_Lib_idler_cheek_plain_v05_6061_6.35mm_1pcs_laser",
    # CHANGED (#436): v04, the blind 22 H7 seat with a 19.6 lip hole (the floating bearing); the owner mills it
    # CHANGED (#481): v07, the seat a 22 H7 through bore (21.75 pilot, reamed), no lip
    # CHANGED (#496): 15-16 is RETIRED (as 15-36 by #427; its number is not reused): the floating 608's plate is the
    # laser part 15-113
    "ShaftBlockLib": "15-113_Lib_shaft_plate_v02_6061_1pcs_machined",      # CHANGED (#497): CNC with its base flange
    # REMOVED (#501): "RailStopLib" 15-17 (cut, ripped and drilled from 1018 bar): a ledge of the foot 15-11 now
    # CHANGED (#440): v04, the ear behind the pad arm's root block
    # CHANGED (#497): v07, every hole lasered or SendCutSend-tapped (the upper part 0.15 wider each side; plate A's
    # countersinks gone: button heads)
    "LibCarriagePlateA": "15-18_Lib_carriage_plate_A_v07_mild_steel_6.35mm_1pcs_laser",
    "LibCarriagePlateB": "15-19_Lib_carriage_plate_B_v07_6061_6.35mm_1pcs_laser",
    # CHANGED (#497): two layers (was one .375): 15-20 v05 the inner (.250), 15-107 the outer (.135 CRS, tapped)
    "LibBiasBar": "15-20_Lib_bias_bar_A_v05_mild_steel_1.88mm_1pcs_laser",
    "LibBiasBarOuter": "15-116_Lib_bias_bar_A_outer_v01_mild_steel_6.35mm_1pcs_laser",
    # CHANGED (#410): v04, 17.0 deep (bias bar face). CHANGED (#439): v05 (B v04), the rack's pocket in the belt face
    # and grown in y to the rack's width (LA RackY)
    # CHANGED (#497): tab A v07 with no pocket and square nut windows; tab B printed in PET-CF with its pocket
    "LibTabA": "15-21_Lib_tab_A_v07_mild_steel_1.50mm_1pcs_laser",
    # ADDED (#497, storage lead 2026-12-09): tab A's back layer, the clamp screws' nut windows (its front layer 15-21
    # is the lip the nuts bear on, so the clamp holds the tab)
    "LibTabABack": "15-115_Lib_tab_A_back_v01_mild_steel_4.75mm_1pcs_laser",
    "LibTabB": "15-22_Lib_tab_B_v06_1pcs_N0.4_PET-CF",
    # CHANGED (#440): v03, the root notched over block 1's screw heads
    # CHANGED (#497): the arms' square nut windows; disc A two .187 layers (15-25 v03 the lower, 15-108 the upper);
    # ring A tapped; disc B and ring B with SendCutSend countersinks (DIN 7991)
    "LibPadArmA": "15-23_Lib_pad_arm_A_v05_mild_steel_6.35mm_1pcs_laser",
    "LibPadArmB": "15-24_Lib_pad_arm_B_v05_6061_6.35mm_1pcs_laser",
    "LibPadDiscA": "15-25_Lib_pad_disc_A_v03_mild_steel_4.75mm_1pcs_laser",
    "LibPadDiscAUpper": "15-117_Lib_pad_disc_A_upper_v01_mild_steel_4.75mm_1pcs_laser",
    "LibPadDiscB": "15-26_Lib_pad_disc_B_v05_6061_3.18mm_1pcs_laser",
    "LibPadDiscBUpper": "15-120_Lib_pad_disc_B_upper_v01_6061_3.18mm_1pcs_laser",
    "LibPadRingA": "15-27_Lib_pad_ring_A_v05_mild_steel_3.43mm_1pcs_laser",
    "LibPadRingB": "15-28_Lib_pad_ring_B_v05_6061_3.18mm_1pcs_laser",
    # CHANGED (#442): v05, 6.35 off its bottom (it stands on the sole)
    # CHANGED (#441): v06, the pin access hole, the 626 lip, the inserts; upper v05, the clearance holes
    # CHANGED (#497, storage lead 2026-12-09): v07 and v06, their +y wall trimmed 0.6 (P HousingTrimY) so plate A's
    # button heads pass it at MinGap
    "WormHousingLower": "15-29_Worm_housing_lower_lib_v07_1pcs_N0.4_PETG",
    "WormHousingUpper": "15-30_Worm_housing_upper_lib_v06_1pcs_N0.4_PETG",
    # CHANGED (#442): v03, on the sole, an L with an 8 deep foot (15 overall): machined from 5/8 in bar, not 7 mm plate
    # CHANGED (#441): v04, the blind 22 H7 seat from the cavity face with the 1.5 outboard lip
    # CHANGED (#427): v05, its holes; the cartridge's two (15-36 until v04) are the same part, so 4 pcs
    # CHANGED (#481): v07, the seat a 22 H7 through bore (21.75 pilot, reamed) for an F608, no lip
    "BearingCarrier": "15-31_Bearing_carrier_v08_6061_15mm_4pcs_machined",     # CHANGED (#497): v08, M4 through holes in the foot (was tapped from below)
    "FlangeHubSide": "15-32_Drive_flange_hub_side_v04_2pcs_N0.4_PETG",
    "FlangePlainSide": "15-33_Drive_flange_plain_side_v04_2pcs_N0.4_PETG",
    # CHANGED (#430): v04, the relief round the bottom idler axle's nut (PC NutRelief)
    # CHANGED (#442): v05, 6.35 off its bottom (it stands on the sole)
    # CHANGED (#441): lower v06 and upper v04 as 15-29 and 15-30, both trimmed 1.0 inside the spine's -x face (service)
    "WormHousingLowerCart": "15-34_Worm_housing_lower_cart_v06_1pcs_N0.4_PETG",
    "WormHousingUpperCart": "15-35_Worm_housing_upper_cart_v04_1pcs_N0.4_PETG",
    # CHANGED (#427): 15-36 is retired: the cartridge's carriers are 15-31 (BearingCarrier)
    # ADDED (#441): the printed spacers that locate the drive and worm shafts against their bearings' inner rings
    # CHANGED (#482, C16): v02, each marked with its number as edge notches (SpacerTally)
    "DriveSpacerFace": "15-73_Lib_drive_spacer_face_v03_1pcs_N0.4_PETG",
    "DriveSpacerHub": "15-74_Lib_drive_spacer_hub_v03_1pcs_N0.4_PETG",
    "DriveSpacerFaceCart": "15-75_Cart_drive_spacer_face_v03_1pcs_N0.4_PETG",
    "DriveSpacerHubCart": "15-76_Cart_drive_spacer_hub_v03_1pcs_N0.4_PETG",
    "WormSpacerLeft": "15-77_Worm_spacer_left_v03_2pcs_N0.4_PETG",
    "WormSpacerRib": "15-78_Lib_worm_spacer_rib_v03_1pcs_N0.4_PETG",
    "WormSpacerRibCart": "15-79_Cart_worm_spacer_rib_v03_1pcs_N0.4_PETG",
    # CHANGED (#430): v04, the head's slot down the +x wall and 2 x M4 tapped in the -x wall
    # CHANGED (#436): v05, the spigot clamp's 2 x 4.5 holes in the -x wall
    # CHANGED (#460): v07, the rail holes; CHANGED (#458): v08, the tie bracket's 2 x M4 and the PE lug at z 262
    "CartSpine": "15-37_Cart_spine_v09_steel_tube_0.75in_0.120in_wall_1pcs_stock",     # CHANGED (#475): v09
    # CHANGED (#436): v03, 3/4 in 1018 bar, the axial M5's hole and the rail relief band
    "CartSaddle": "15-38_Cart_saddle_v05_1018_bar_0.75in_1pcs_stock",     # CHANGED (#460): the rail relief band
    # CHANGED (#442): v03, 6.35 shorter (they stand on the sole)
    # CHANGED (#497, storage lead's ruling (d)): 6061, SendCutSend CNC, an M5 clearance hole through its length (the
    # base bar's M5 into the sole), its top's 2 x M4 roll-tapped; was 1018 bar drilled and tapped in house
    "BasePost1": "15-39_Cart_base_post_1_v05_6061_12.7mm_1pcs_machined",
    "BasePost2": "15-40_Cart_base_post_2_v05_6061_12.7mm_1pcs_machined",
    # CHANGED (#436): v05, tapped M5 for the spigot's axial screw
    # CHANGED (#497): machined by Xometry in 1018, its M5 and M4 tapped and the 4.5 drilled by the vendor (it is under
    # SendCutSend's least laser part for tapping, 24.1 x 38.1, no wider bar fits between the cartridge housing and the
    # slide band, and SendCutSend CNC is 6061 only (#461, 2026-12-09)); the geometry is v07's
    "BaseBar": "15-41_Cart_base_bar_v09_1018_6.35mm_1pcs_machined",     # CHANGED (#497): v09, the posts' M4 at +-6.75 and the posts' M5 through     # CHANGED (#430): v04 for the jack screw's hole
    # CHANGED (#430): 6061 .187, laser, around the 3693N11 idler, with face-drilled joints
    # CHANGED (#497; coordinator ruling on #497 CS3.2, CS3.3): SendCutSend CNC, so the vendor taps and countersinks
    # them (both are under SendCutSend's least laser part for tapping, 24.1 x 38.1, and 15-43 under its least part
    # for countersinking, 1 x 4 in; a reversed or low head joint has no room: the StorageTie lands on the spine's -x
    # face and the slide band ends at the head's +x face); the geometry is v03 and v06's
    "IdlerBlockCD": "15-42_Cart_idler_block_v04_6061_4.75mm_1pcs_machined",
    "IdlerHeadCD": "15-43_Cart_idler_head_v07_6061_4.75mm_1pcs_machined",
    # CHANGED (#439): v04, the belt groove and the rack's recess in the plate's inner face (PC Groove); (#460) v06: the
    # 1/4 in plate with a square -x end, both block screw columns and their bar pockets
    "CarriageArmC": "15-44_Cart_carriage_C_v07_6061_1pcs_machined",
    "CarriageArmD": "15-45_Cart_carriage_D_v07_6061_1pcs_machined",
    # CHANGED (#478): v04, the four comb notches; (#480) v05; (#475) 3 pcs: the third is the D riser, screwed to D's
    # pad through the same three holes
    # CHANGED (#497, storage lead's ruling (c)): the pad's lower layer (C, D and the D riser), its upper layer (C and
    # the riser) and D's upper (15-118 with the riser screws' head windows)
    "PadCart": "15-46_Cart_pad_v07_6061_1.6mm_3pcs_laser",
    "PadCartUpper": "15-118_Cart_pad_upper_v01_6061_3.18mm_2pcs_laser",
    "PadCartUpperD": "15-119_Cart_pad_upper_D_v01_6061_3.18mm_1pcs_laser",
    "StorageTie": "15-47_Storage_tie_v04_mild_steel_1.88mm_1pcs_laser",     # CHANGED (#458): bracket holes
    # ADDED (#458): the StorageTie's end brackets (storage lead's numbers)
    "TieBracketP": "15-87_Tie_bracket_cart_v01_6061_1pcs_machined",
    "TieBracketN": "15-88_Tie_bracket_lib_v01_6061_bar_0.25x1in_1pcs_stock",
    "StowPointPost": "15-48_Stow_point_post_v02_1018_bar_12mm_welded_1pcs_TBD",
    "RiserTiePost": "15-49_Riser_tie_post_v01_1018_bar_12mm_welded_1pcs_TBD",
    # ADDED (#430): the bottom idler block's angle, cut and drilled by hand from steel angle stock
    # CHANGED (#442): v02, its foot on the cartridge sole and its leg cut to 19.05 (the top stays at z 25.4)
    "IdlerBlockAngleCD": "15-59_Cart_idler_block_angle_v03_steel_angle_1x1x0.125in_1pcs_stock",
    # ADDED (#442): the cartridge sole plate, the straps that hold the soles to the bars, the bars' end angles
    "CartSolePlate": "15-63_Cart_sole_plate_v08_MIC-6_6.35mm_1pcs_laser",     # CHANGED (#497): v08, its -x edge at 194.6 (SendCutSend hole-to-edge); v07, every hole tapped (carriers and posts from above), no countersink
    # CHANGED (#427): J3 and J4 are 18 wide, J1 and J2 20 (SI.SoleJoints): two parts, 15-65 (20) and 15-85 (18)
    # CHANGED (#482, C16): J1 and J2 are 18 wide too: 4 x 15-85, and 15-65 is dropped (the narrow strap's reason, its
    # clearance at J3 and J4, is unchanged; the strap lever check takes the 18 width)
    "StrapShortNarrow": "15-85_Storage_strap_short_narrow_v02_mild_steel_3.43mm_4pcs_laser",
    "StrapBridge": "15-66_Storage_strap_bridge_v02_mild_steel_3.43mm_1pcs_laser",
    # ADDED (#482, teardown set C): the library cages (CG, CageParts) and the idler guards (C14)
    "CageTopRingA": "15-98_Lib_cage_top_ring_A_v01_1pcs_N0.4_PETG",
    "CageTopRingB": "15-99_Lib_cage_top_ring_B_v01_1pcs_N0.4_PETG",
    "CageBaseRingA": "15-100_Lib_cage_base_ring_A_v01_1pcs_N0.4_PETG",
    "CageBaseRingB": "15-101_Lib_cage_base_ring_B_v01_1pcs_N0.4_PETG",
    "CageSocketA": "15-102_Lib_cage_fin_socket_A_v02_1pcs_N0.4_PETG",     # v02 (#494): the lock boss
    "CageSocketB": "15-103_Lib_cage_fin_socket_B_v02_1pcs_N0.4_PETG",     # v02 (#494): the lock boss
    "CageLeg": "15-104_Lib_cage_leg_v01_4pcs_N0.4_PETG",
    "LibIdlerGuard": "15-105_Lib_idler_guard_v01_1pcs_N0.4_PETG",
    "CartIdlerGuard": "15-106_Cart_idler_guard_v01_1pcs_N0.4_PETG",
    # REMOVED (#498, CS6a.3): 15-67, the bar end angles; four cast 2020 corner brackets (bought, the box kit's spares)
    # ADDED (#436): the cartridge spine's spigot on the saddle, and the C and D tubes as printed parts
    "CartSaddleSpigot": "15-60_Cart_saddle_spigot_v02_1018_bar_0.5in_1pcs_stock",     # CHANGED (#460): rail grooves
    # CHANGED (#475): v03, lift-out magazines: comb ledges, the key notch, new feet (TubeZ0), C's rim lead-in
    "TubeC": "15-61_Cart_tube_C_v03_1pcs_N0.4_PETG",
    "TubeD": "15-62_Cart_tube_D_v03_1pcs_N0.4_PETG",
    # ADDED (#475): the magazine seat (storage lead's numbers 15-89 to 15-97)
    "MagazineSeat": "15-89_Cart_magazine_seat_v01_1pcs_N0.4_PETG",
    "MagazineSeatCBack": "15-97_Cart_magazine_seat_C_back_v01_1pcs_N0.4_PETG",     # 15-91/92 kept for CB2
    # ADDED (#502): L-J's tray, the library beams' junction boards on strap J5 (SI.LibJunction; storage lead's number)
    "JunctionTrayLib": "15-138_Lib_beam_junction_tray_v01_1pcs_N0.4_PETG",
    # ADDED (#387): the storage beams' printed holders and mounts (SI.BeamPlaces, SI.BeamMounts)
    "BeamHolder": "15-50_Beam_holder_v02_8pcs_N0.4_PETG",
    "BeamMountLibraryARx": "15-51_Beam_arm_A_rx_v03_1pcs_N0.4_PETG",
    "BeamMountLibraryATx": "15-52_Beam_arm_A_tx_v03_1pcs_N0.4_PETG",
    "BeamMountLibraryBRx": "15-53_Beam_arm_B_rx_v03_1pcs_N0.4_PETG",
    "BeamMountLibraryBTx": "15-54_Beam_arm_B_tx_v03_1pcs_N0.4_PETG",
    "BeamMountCB1Rx": "15-90_Beam_bracket_B1_rx_v01_1pcs_N0.4_PETG",     # CHANGED (#475): off C's tube (was 15-55)
    "BeamMountCB1Tx": "15-56_Beam_standoff_B1_tx_v02_1pcs_N0.4_PETG",
    "BeamMountCB2Rx": "15-57_Beam_saddle_B2_rx_v01_1pcs_N0.4_PETG",
    "BeamMountCB2Tx": "15-58_Beam_standoff_B2_tx_v02_1pcs_N0.4_PETG",
    # ADDED (#440): the pad arms' root blocks (LA RootBlockX), one per library carriage
    # CHANGED (#427): A's and B's root blocks are mirror images once drilled: two parts, 15-64 (A) and 15-84 (B)
    # CHANGED (#500, coordinator and storage lead 2026-12-09): SendCutSend CNC 6061, not sawn and drilled from bar: no
    # bent or stacked sheet part takes the root joint (a .119 L twists at yield under the S2 arm moment; a .187 L's ear
    # screws would land in the spine fin and cage rods; a laser stack cannot carry holes on two axes)
    "LibArmRoot": "15-64_Lib_arm_root_block_A_v04_6061_1pcs_machined",     # CHANGED (#497): v04, clearance holes for button heads (were countersinks)
    "LibArmRootB": "15-84_Lib_arm_root_block_B_v03_6061_1pcs_machined",     # CHANGED (#497): v03, as 15-64 v04
    # ADDED (#439): the belt clamps' printed toothed racks and the library clamp plates (LA Rack, PC Groove)
    "LibBeltRack": "15-69_Lib_belt_rack_v03_2pcs_N0.4_PET-CF",     # CHANGED (#497): v03, 21.0 long (RackEnd 1.5)
    "CartBeltRack": "15-70_Cart_belt_rack_v01_2pcs_N0.4_PET-CF",
    # ADDED (#427); CHANGED (#460): one per screw column, 8
    "CartBlockClamp": "15-86_Cart_block_clamp_bar_v02_mild_steel_1.9mm_8pcs_laser",
    "LibBeltClamp": "15-72_Lib_belt_clamp_plate_v03_mild_steel_3.43mm_2pcs_laser",     # CHANGED (#460): .135 CRS
    # ADDED (#427): the library spine tube (drilled and tapped), and the angles this issue designs (FX, NewAngles)
    # CHANGED (#481): v02, the rail screws in every second rail hole and both end holes (FX Mgn12Skip)
    "LibSpineTube": "15-80_Lib_spine_tube_v02_6061_tube_1.5x0.75x0.125in_1pcs_stock",
    # REMOVED (#500, storage lead 2026-12-09): "LibFootAngle" 15-81: the foot 15-11 has two ears screwed to the sole
    # (FX FootEar*). A bent .104 CRS angle (15-81 v02) was tried first: its sole screw had no tolerance window in the
    # MIC-6 thread once the washer, shim, sheet (+0.178/-0.152, SendCutSend) and bend tolerances were stacked
    "LibHeadAngle": "15-82_Lib_head_angle_v01_steel_angle_0.75x0.75x0.125in_2pcs_stock",
    # ADDED (#427, coordinator 2026-12-08; the owner prints the tie bases and clips, #414): the tie base
    "TieBase": "15-83_Tie_base_v01_13pcs_N0.4_PETG",
}

# CHANGED (v2): P keeps v1's values for the record, but no code reads these any more, since v1's per-column loops,
# rod-and-LM8UU carriages, risers and bias plate are gone: CheekT, IdlerBearing, IdlerCheekT, SliderW, RodBlockHalfX,
# RodD, RodDx, LmOD, LmL, CarHalfX, CarHalfY, CarH, WindowX, WindowY, FootW, FootH, PadT, CartPadR, ArmW, JogT,
# LibRiserR, LibRiserDeg, CRiser, DRiser, BiasT, BiasHubGap, BiasFloor, BiasEndX, B688, ClampRun, CartShaftBlocks,
# ShaftBlockT, CartWheelY, CartMotorSign, CartShaftY, and the A, B, C, D entries of LoopY and HubSide. The shared
# towers' values are in LA (library, lane lib-alt) and PC (cartridge, lane cart-fixed).
P = dict(
    # ---- process numbers (2026-11-20 study constraints; build_mask_stowage.py)
    NLib=SI.Counts["LibMax"],     # CHANGED (v4): 44, the interface's revision C (v3 32)
    NCart=SI.Counts["CartMax"],   # CHANGED (v4): 42 (v3 40)
    S0=344.0,               # L-E: the placement surface every library pick and place is set up at
    LibCeiling=337.0,       # L-E: fixed hardware near a library column stays below S0 - 7 (informational check)
    TransitLib=354.0,       # L-E: ring face for the L1 <-> L2 transit
    CPick=350.0,            # #233: ring face at a C pick = top plate face of C's top cartridge
    DEject=355.0,           # #233: ring face at the eject over D
    # CHANGED from the belt study's 2.0 (lane cart-d): D's landing top (the plate face of a spent cartridge landed on
    # a D at its highest) comes down from 353 to 339.5, under the grown head envelope's bottom at an A pick (340.8)
    # and at a C pick (346.5); both envelopes overlap D in plan. Cost: the spent cartridge drops 15.5 mm, not 2, and
    # the first 10.74 of it (release bottom 350.24 to the rim at 339.5) is unguided. The rim's lead-in captures a plate
    # released up to 3.0 mm off centre; one released further lands on the rim's 0.5 mm flat and can cock. It cannot
    # wedge across the bore: the plate's section diagonal sqrt(109^2 + 4.76^2) = 109.1 < 112. Checked: the drop path.
    DLandGap=15.5,
    # ---- drive shaft and pulleys
    ShaftZ=40.0,            # belt study: common shaft axis
    ShaftD=8.0,             # 8 mm shaft (study: Phidgets TRM4000_0; #410: McMaster 4143N18); since #501 each common
                            # shaft is bought to length (Misumi SSFR8, ShaftMisumi)
    # CHANGED (v4, #300): GT2 30T drive pulleys, 8 mm bore (part not chosen): toothed width 11 as v3's TRM4105_0, tip
    # diameter = pitch diameter 19.099 less GT2's 0.508 (ASSUMED), hub 16 x 5 (ASSUMED). v3: Phidgets TRM4105_0 60T
    PulleyTeeth=SI.DriveTeeth,
    PulleyOD=SI.DriveTeeth * 2.0 / math.pi - 0.508,
    PulleyToothW=11.0,
    PulleyHubD=16.0,
    PulleyHubL=5.0,
    FlangeOD=25.0,          # printed belt guide flange: ASSUMED (the study's r 12.5), sets the clamp window's bottom
    FlangeT=1.5,
    CollarOD=16.0,          # 8 mm set screw shaft collar, ASSUMED (not read)
    CollarL=8.0,
    SpacerOD=12.0,          # printed spacer between an idler's plain-side flange and its bearing
    SpacerL=2.0,
    # ---- belt: GT2, 2 mm pitch, 6 mm wide, about 1.38 thick (belt study, ASSUMED from listings)
    BeltW=6.0,
    BeltT=1.38,
    # ---- idler. CHANGED: the library idlers sit 6.9 lower than the study's 314.9, so their flanges and bracket stay
    # under the cage's top ring (z 332.5); the cartridge tower keeps 314.9
    # CHANGED (lane lib-alt): library idler 308 -> 299.5, so its flange top (321) stays 1.5 under the head plate (322.5)
    # and the head plate stays under the cage rings (332.5). CHANGED (lane cart-fixed): library only; the cartridge
    # tower's two 20T idlers are PC["IdlerZ"]
    # CHANGED (v4): the library's top turn is a 20T toothed idler (LA IdPul) on an M5 axle at z 320, so the
    # clamp tab's window runs to 309 (v3: a 60T at 299.5)
    IdlerZ={"lib": 320.0},
    CheekT=8.0,             # printed cheek around a 608 (7 wide)
    # CHANGED (lane cart-d): D's idler runs on two 688ZZ (8 x 16 x 5, ASSUMED: ISO 15 dimension series 18, not read)
    # in 6 mm cheeks and sliders, so its bracket fits in front of D's tube (y 0..35.7) with no notch in the tube
    IdlerBearing={"A": "B608", "B": "B608", "C": "B608", "D": "B688"},
    IdlerCheekT={"A": 8.0, "B": 8.0, "C": 8.0, "D": 6.0},
    CheekBar=(4.0, 3.0),    # bracket material under and over the slider slot
    SliderW=30.0,           # printed axle slider holding the 608, in a slot in each cheek
    SliderH=26.0,
    TakeUp=4.0,             # slot length beyond the slider, each way: +-4 on the axle, +-8 on the loop
    RodBlockHalfX=6.0,      # rod block around each guide rod top, x half width
    # ---- guide rods and carriages
    RodD=8.0,
    RodDx=30.0,             # belt study: rods at +-30 from the loop centre
    LmOD=15.0,              # LM8UU 8 x 15 x 24
    LmL=24.0,
    CarHalfX=39.5,          # CHANGED from the study's 36: two LM8UU (OD 15) at +-30 need 37.5 plus a wall
    CarHalfY=10.0,
    CarH=30.0,              # CHANGED from the study's 36 (drawn) to keep the carriage clear of both pulleys
    WindowX=6.0,            # free run window through the carriage (study sheet d: 6 mm)
    WindowY=10.0,
    FootW=16.0,             # printed rod foot on the table
    FootH=20.0,
    # ---- pads and arms
    # CHANGED from the study's 66: pad top to carriage centre; see the clamp window check. CHANGED (lane cart-d): per
    # column, since D's lower landing moves D's travel down 13.5 mm and 76 would put D's carriage into its drive
    # flanges; D's window is 58.3..70.5, the other columns keep 76
    # CHANGED (lane lib-alt): A and B 76 -> 93, the middle of the new library window (82.5..104.2) for a 24 mm tab.
    # CHANGED (lane cart-fixed): C 76 -> 54.7, D 64.4 -> 44.2, the middles of their windows in the shared tower
    # (carriage 66.8 tall between the base bar and the idler head; see the clamp window check)
    # CHANGED (v4): A and B 93 -> 49.3, C 54.7 -> 54.4, D 44.2 -> 43.9, inside the v4 windows (clamp window check)
    ClampDrop={"A": 49.3, "B": 49.3, "C": 54.4, "D": 43.9},
    PadT=6.0,               # L-E PlatformT
    LibPadR0=47.0,          # belt study sheet e: library pad ring r 47..58 under the bottom mask's frame
    LibPadR1=58.0,
    CartPadR=54.0,          # belt study: disc d 108 under the bottom cartridge's plate
    ArmW=8.0,
    JogT=6.0,               # horizontal jog from the carriage to the riser, at the carriage top
    # riser positions (plan): outside each idler bracket and outside the cage or tube (CHANGED: the study's arm
    # ran straight from the carriage, through the idler bracket's footprint)
    LibRiserR=74.0,         # library riser centre radius from its column axis, outside the cage's top ring (r 72)
    # CHANGED (lane lib-rearrange): per column, angle from the column axis toward its own loop. A: -45, so the riser
    # stands 6.9 mm behind loop A's idler bracket (y <= 40.5) and inside carriage A's x range; B: +60, midway between
    # B's cage rods at 0 and 120 deg, 18.7 mm in front of loop B's bracket (y >= 370.5), inside carriage B's x range.
    # Was A: +40, B: -40, toward the old loops in the gap.
    LibRiserDeg={"A": -45.0, "B": 60.0},
    CRiser=(196.0, 280.0),  # between C's tube (y <= 271.7) and C's idler bracket (y >= 289.2)
    # beside D's idler bracket on +x, clear of the control box (x 258.5). CHANGED from (244, 26) (lane cart-d): the
    # arm from D's pad to (244, 26) touched the bracket's back corner; to (250, 26) it passes about 5 mm from it, and
    # the riser (x 246..254) stays 3.5 mm off the box's screw heads
    DRiser=(250.0, 26.0),
    # ---- library bias weight on carriage A (belt study section 5: 6 N, 612 g of steel)
    BiasG=612.0,
    SteelDensity=7.85e-3,   # g/mm^3
    # CHANGED (lane lib-rearrange): the bias is one stepped steel plate on carriage A's -y face (toward the front
    # wall), since carriage A now runs between column A and the wall. Its body lies in front of the drive pulley's
    # hub end and the shaft end, so it can hang far below the carriage; a 2 mm lip over the hub joins it to the
    # carriage. Was two blocks, on the +y and -y faces of the old carriage A in the gap.
    BiasT=8.0,              # plate body thickness in y
    BiasHubGap=2.0,         # plate body to the drive hub end and the shaft end, in y
    BiasFloor=2.0,          # lowest the plate body may reach over the table, with carriage A at its lowest
    BiasEndX=1.5,           # plate inset from each end of the carriage, in x
    # ---- worm stage, local frame (u along the worm axis toward the motor, v along the wheel axis, z up)
    WormPD=16.0, WormOD=18.0, WormL=32.0, WormBore=6.0,      # McMaster 57545K633
    WheelOD=53.0, WheelFace=10.0, WheelHubD=30.0, WheelHubL=10.0, WheelBore=8.0,   # McMaster 4037N133 = KHK PG1-50R1
    CentreDist=33.0,        # KHK PG1-50R1 mounting distance 33 (print the housing at 33.1, belt study)
    RollPinD=2.0,
    # ADDED (#441): the wheel pin, McMaster 91611A114 (spring steel slotted, ISO 8752, 2 x 30, "Double Shear Breaking
    # Strength 600 lbf", read 2026-12-08), pushed in through a 3.0 hole in the left wall on its axis
    RollPinL=30.0, RollPinShearN=600.0 * 4.44822, PinAccessR=1.5,
    # ADDED (#441): the hub faced 2.0 shorter (10 -> 8; McMaster lists hub 30 x 10, overall width 20)
    WheelHubFace=2.0,
    # ADDED (#441): cross-located drive shafts (storage lead, 2026-12-07). SKF 608-2Z (skf.com, read 2026-12-07): d1
    # 12.15, D2 19.2, da 10..12, Da max 20, C0 1.37 kN. A 22 H7 seat (22.000..22.021) is a clearance fit on the 608's
    # 22 0/-0.009, so the seat alone holds the outer ring in no direction.
    # CHANGED (#481, teardown C9): each carrier's seat is a 22 H7 through bore, reamed from a 21.75 pilot, and its
    # bearing is a flanged F608, McMaster 57155K629 (608-2Z, drawing read 2026-12-09: flange OD 25.0 x 1.5, width 7.00
    # over the flange). The flange lies on the carrier's cavity face, where #441's 608 stood 1.5 out of it, so the body
    # is SeatDepth608 in the bore and each bearing keeps #441's place: the flange stops it moving outboard, each of the
    # pair takes the thrust toward its own side, and the spacers, the end play and the wheel do not move.
    # F608Flange: (OD, thickness)
    SeatDepth608=5.5, F608Flange=(25.0, 1.5), Spacer608=(4.05, 6.0), EndPlayEach=0.15,
    # CHANGED (#498, CS4.4, coordinator's ruling 2026-12-09): no sanding. Every printed spacer (15-73 to 15-79, v03) is
    # EndPlayEach 0.15 short (0.1 before), so a shaft's end play with its two spacers is 0.30 as drawn and at least
    # 0.10 with both printed SpacerLenTol long: never tight, never sanded. Read with feelers at assembly; over 0.3, stock
    # 304 shim rings, n x 0.1 on one spacer, bring it back into 0.1..0.3. Each ring's OD stays inside its bearing's
    # inner-ring abutment (da min..da max; an 8 x 14 or 6 x 12 DIN 988 ring would rub the shield): Misumi standard
    # shim rings, part numbers read on us.misumi-ec.com 2026-12-09 (Shim Rings - Standard, 304H, pack of 10, 4 days to
    # ship; the page showed no price without an account): ShimRings (bore, OD, thickness, part number)
    SpacerLenTol=0.1,       # ASSUMED: a printed spacer's length within +-0.1
    ShimRings={"608": (8.0, 12.0, 0.1, "PACK10-CIMRS8-12-0.1"), "626": (6.0, 10.0, 0.1, "PACK10-CIMRS6-10-0.1")},
    # ADDED (#441): cross-located worm shafts. SKF 626-2Z (skf.com, read 2026-12-08): D2 16.5, da 8.4..11, Da max 16.6,
    # C0 0.95 kN. The left 626 sits flush with the left wall's cavity face against a Lip626 lip, the rib's 626 against a
    # Lip626 shoulder on the rib's +u side, both with a 2 x LipR626 hole
    Lip626=2.0, LipR626=8.25, Spacer626=(3.05, 5.0),
    # ADDED (#441, storage lead 2026-12-08, option (b)): the split joint at the left wall is 2 x M3 studs (DIN 976
    # threaded rod, cut to StudL) tapped StudEngage into the sole (its tip StudTipUp over the sole's bottom at its
    # least thickness after the fly-cut, SoleMinT), through clearance holes in both halves, an ISO 7089 washer (7 x 0.5)
    # and an ISO 4032 nut (2.4 tall) on a StepD deep step StepW square in the housing's top corners. The clearance holes
    # leave 2.3 to the left wall's faces, an exception to the 4.0 printed-wall rule (a clearance hole clamped in
    # compression: no insertion pressure, no pull-out; storage lead)
    # CHANGED (#501): the studs are bought to length (Misumi FABS3-94, 304, 94 mm: StudL), so StudTipUp follows from
    # it, 0.5 -> 0.9 (the stud's top stays flush with the nut's)
    SoleMinT=6.0, StudTipUp=0.9, StudL=94.0, StepW=9.0, StepD=3.0, WasherOD=7.0, WasherT=0.5, NutH=2.4,
    # CHANGED (storage lead, 2026-12-08): the lower half is held down from above, by 4 x M3 low head (DIN 7984) through
    # the cavity floor's corners (HoldFloorIn from the cavity's walls) into M3 tapped in the sole, their heads in
    # HoldPocketD counterbores, so a wheel swap lifts the lower half off its carriers without moving a sole. The studs
    # at the left wall stand LeftJointIn from its end and side faces
    HoldFloorIn=3.2, HoldPocketR=3.0, HoldPocketD=1.65, HoldKeyR=1.0, SoleTapLen=6.0,
    LeftJointIn=4.0, JointClearR=1.7,
    LeftJointInV1=4.5,      # the +v stud 4.5 in, so its sole hole keeps 1.5 d from the cartridge sole's edge (x 195)
    # CHANGED (#497, #461's requote of 15-63 v07: SendCutSend's "Hole-to-Edge Bridging", 0.135 in least): the
    # cartridge's +v stud 4.8 in, its sole hole at x 199.8 with 3.50 of web to the edge at 195.0
    LeftJointInV1Cart=4.8,
    B626=(6.0, 19.0, 6.0), B608=(8.0, 22.0, 7.0),            # bore, OD, width
    B688=(8.0, 16.0, 5.0),  # 688ZZ, ASSUMED (ISO 15 dimension series 18; no datasheet read). CHANGED: new, D's idler
    CouplerD=14.0, CouplerL=20.0,                            # 5-to-6 mm coupler, ASSUMED
    # ADDED (#501, review): the L035 jaw hub (McMaster 6133N11) as Lovejoy dimensions its L035 hub (Timken's Lovejoy
    # page for L035, read 2026-12-09): length thru bore CouplerLTB 6.86, its set screw CouplerSL 3.30 from the hub's
    # outer end; McMaster's hub takes an 8-32 (CouplerScrewD 4.17, its page). A bought worm shaft ends inside the bore
    # (never in the jaws or the spider) and past the screw's far edge: WormInHub, the middle of that window
    CouplerLTB=6.86, CouplerSL=3.30, CouplerScrewD=4.17,
    # 17HS08-1004S: CHANGED from 22 / 24 (ASSUMED) to the StepperOnline listing read 2026-11-28: 42 x 42 x 21.5 mm
    # body, 5 mm shaft 20 mm long
    MotorSide=42.3, MotorL=21.5, MotorShaftD=5.0, MotorShaftL=20.0,
    MotorPilotD=22.0, MotorPilotH=2.0, MotorHoleSpacing=31.0,         # NEMA 17 face
    # housing outside. The -v wall stands 2 mm off the worm (OD 18); the motor wall is a 9 mm standoff (CHANGED from
    # 13 with the 20 mm shaft), so the motor shaft starts where the worm shaft ends, in the coupler's middle
    Hu=(-37.0, 59.0), Hv=(-18.0, 24.0), Hz=(0.0, 95.0),
    HLeftWall=8.0, HMotorWall=9.0, HFloor=12.0, HRoof=4.0, HWallV=7.0,
    RibU=(19.0, 27.0), RibZ0=62.0,                            # rib carrying the motor-side 626
    SplitZ=73.0,            # housing halves split at the worm axis
    # ---- placement (belt study section 3; the wheel planes are this model's)
    # CHANGED (lane lib-rearrange): LibShaftX 96 -> 114. Loop A's idler bracket (x 78..150) then clears A's label ear
    # at its 270 deg seating (x <= 74.7) by 3.3 mm, and carriage A (x 74.5..153.5) clears carriage D (x >= 156.5) by
    # 3.0 mm where both run in front of their columns.
    LibShaftX=114.0, LibWheelY=136.0, LibMotorSign=1,
    CartShaftX=196.0, CartWheelY=351.0, CartMotorSign=-1,
    # CHANGED (lane lib-rearrange): A 177.69 -> 23.5 (in front of column A: the bracket runs y 4..40.5, 6 mm off A's
    # pad ring at its nearest corner and 4 mm off the front wall; the bias plate body ends 3 mm off the wall);
    # B 209.69 -> 390.0 (behind column B: carriage B, which runs down to z 88.7, clears the cartridge worm motor
    # (y <= 372.2, z <= 94.2) by 7.8 mm in y)
    # D: CHANGED from 18 (lane cart-d): with the 688 cheeks D's bracket spans y 1..33.5, 2.2 mm in front of D's tube
    # CHANGED (lane lib-alt): the library's one loop "AB" at y 191 replaces loops A and B (their entries stay unused)
    LoopY={"A": 23.5, "B": 390.0, "AB": 191.0, "C": 308.69, "D": 16.0},
    # which side of each pulley the hub faces (+1 = +y); the bracket and the risers depend on it
    # CHANGED (lane lib-rearrange): B 1 -> -1. Both library hubs now face -y: loop A's hub faces the front wall and
    # its collar and pillow block face column A; loop B's collar and pillow block face the back, its hub column B
    # CHANGED (lane lib-alt): loop AB's hubs face -y (toward the worm stage); its collar and pillow block face +y
    HubSide={"A": -1, "B": -1, "AB": -1, "C": -1, "D": 1},
    # which run (-1 = -x, +1 = +x) each carriage clamps; the other run passes through its window
    ClampRun={"A": -1, "B": 1, "C": -1, "D": 1},
    # CHANGED (lane lib-rearrange): the library shaft runs from loop A's hub end (flush) to past loop B's pillow block
    # CHANGED (lane lib-alt): the library shaft runs from just inside the housing's -v wall (y 118) through both housing
    # 608s to one pillow block past the collar: y 117..217, 100 long (was 404)
    # CHANGED (v3): the library shaft ends at y 218.5, past the collar that now sits beyond the pillow block
    # CHANGED (#501): 218.5 -> 218.0, so the shaft is a whole 101 mm (Misumi SSFR); it still ends 0.5 past the collar
    LibShaftY=(117.0, 218.0), CartShaftY=(2.0, 369.0),
    # CHANGED (lane lib-alt): one pillow block, 1 mm past the drive collar (y 198..206), on the library base plate
    # CHANGED (v3, interface revision): the pillow block moves from y 207 to 199, so it stays at y <= 211, off the
    # library beam band (y 212..222); the drive collar moves from between the flange and the block to beyond it
    LibShaftBlocks=(199.0,),  # y of the low face of each 608 pillow block beside the housing's own two
    LibCollarY0=209.5,        # CHANGED (v3): the drive collar's low face, 0.5 past the block (y 209.5..217.5)
    CartShaftBlocks=(286.0, 30.0),
    ShaftBlockT=9.0, ShaftBlockW=30.0,
    # ---- reference solids (not part of this design)
    CageRodD=6.0, CageRodR=62.5, CageRodT=7.75,     # L-E: six rods, two straddling each ear
    CageZ0=130.0,           # L-E sketch: spider top
    CageRingR=(60.0, 72.0), CageRingZ=(332.5, 337.0), CageSegHalf=20.0,     # CHANGED (v3): segments, see References
    # CHANGED (v4, interface revision C): spiders at z 97..102 as gapped rings on three legs (SI.LibSpider)
    SpiderZ=SI.LibSpider["Z"], SpiderArmW=20.0, SpiderR=66.0, SpiderPostW=20.0,
    TubeBore=112.0, TubeWall=2.0,      # #233 C: bore 3 over the 109 plate; D gets the same tube (belt study)
    # D's rim: CHANGED from 350 (lane cart-d): it is D's landing top now (Layout DLandTop), so a full D stands inside
    # its tube; a 1.5 mm 45 deg lead-in on the rim's inside edge (CHANGED, new) widens the capture of a dropped plate
    # from 1.5 to 3.0 mm radial
    # CHANGED (v4): D's tube starts at z 133.5 (v3 140), 6 under D's lowest pad top (139.5); C's stays at 140
    TubeZ0={"C": 140.0, "D": 133.5}, DRimChamfer=1.5, TubeSlotW=24.0,
    # ---- checks
    MinGap=1.0,             # moving parts to anything they are not designed to touch, over the whole travel
    HeadMargin=SL["HeadMargin"],
    SweepSteps=12,
    WheelTorqueNm=1.96,     # KHK PG1-50R1 allowable torque (Lewis), catalog section 9 pp. 344-345
    WheelStartFactor=2.0,   # KHK section 9 rating basis: "Starting torque less than 200% of rated torque"
    PgMaxSliding=1.0,       # KHK section 9: maximum sliding speed of PG wheels, 1 m/s (no lubrication)
    # CHANGED (v4): 33 -> 20 mm/s. At 1.2 mm per motor turn, Configuration.h's 33 mm/s for the A (I) axis would slide
    # the worm at 1.38 m/s, over KHK's 1.0; the firmware issue must cap U and I at this feed (recorded in #300)
    MaxFeedMmS=SI.MaxTowerFeed,
    MotorTorqueNcm=16.0,    # 17HS08-1004S holding torque at its rated 1.0 A, omc-stepperonline listing (belt study)
    MotorTorqueLowNcm=13.0, # the lower listing for the same motor (v4 capacity study), for the running margin
    MotorRatedA=1.0,
    # ADDED (v4): U and I driver current, 0.5 A: owner decision 2026-11-28 (through the storage lead), the lowest setting
    # on the common TB6600 DIP table, so a stall stays near 94 N at the pad with the 30T. A bench step reads the installed
    # units' printed table to confirm 0.5 A is a real setting there (else the nearest setting below, and the drive margin
    # is rechecked). Torque taken as proportional to current (ASSUMED). DriverNextA is the table's next step up, shown
    # for information
    DriverCurrentA=0.5, DriverCurrentConfirmed=True, DriverNextA=1.0,
    DriverPeakA=0.7,        # ADDED (#460): the common TB6600 table's phase peak at its 0.5 A (RMS) setting, ASSUMED
    MuDryLow=0.2,           # belt study: assumed run-in lower bound of dry nylon on steel
)

# ADDED (lane lib-alt): the shared library tower. Plan, at x 52.9..148: loop plane y 191; spine tube y 181.475..200.525;
# rail A on its -y face, rail B on its +y face; carriage A's plate y 162.125..168.475, carriage B's y 213.525..219.875.
LA = dict(
    LoopY=191.0,            # belt plane; 191 keeps rail B (y <= 208.5) 2.2 mm from B's 270 deg label ear (y >= 211.2)
    # spine: 6061-T6 rectangular tube 1.5 x 0.75 x 0.125 in, ASSUMED a stock size (McMaster carries 6061 rectangular
    # tube; this size not read). Section properties are computed from these dimensions, not read
    SpineX=(52.9, 91.0),    # 38.1 along x; 1.5 mm from loop AB's -x flanges (x 92.5)
    SpineH=19.05,           # along y
    SpineWall=3.175,
    SpineZ0=6.35,           # stands on the base plate
    # CHANGED (v4): spine top = head plate bottom 332.09, a 4.76 head plate (v3 6.35 at 322.5) 0.15 under the L-E
    # ceiling (337), so the rails reach the blocks' top stop
    HeadZ0=SI.Faces["LibCeiling"] - 0.15 - 4.76,
    # fin: 4.76 mm 6061 plate (SendCutSend) on the spine's -x face, base plate to spine top; its narrow part (above the
    # knee) keeps 1.1 mm from the pads (r 58) and 3 mm from the stack zones; its foot spreads under the columns
    # knee at z 124, 1 mm under the cage spiders (z 125..130): a knee at 165 put the sloped edge into both spiders' arms
    # FinY narrowed from (161, 226.5) to (161.5, 226.0): the pads cleared it by only 1.14 and 1.02 mm
    # CHANGED (v3, interface revision): the fin stays inside LibrarySpine: y 171..211 up to z 30 (between the U-motor
    # band and the library beam band), then 161.5..221 above z 40; its foot no longer spreads under the columns,
    # since the StorageTie braces the spine top
    FinT=4.76, FinY=(161.5, 221.0), FinFootY=(171.0, 211.0), FinKneeZ=30.0, FinKneeZ1=40.0,
    BaseT=6.35,             # 6061 base plate (SendCutSend); since #442 the library sole (SI.Soles), BaseT = SI.SoleT
    # MGN12 rail and MGN12H block: ASSUMED from memory of the HIWIN MGN table (rail 12 x 8; block 27 wide, 45.4 long,
    # 13 over the rail base, 3 under-clearance), not read
    # CHANGED (v3, review): the rails start at z 54.8, on the stop under each rail's end (a block landing on it is wholly
    # on its rail); the lowest block bottom is 55.83
    # CHANGED (v4): the rails run from a 6 mm stop on the base plate (z 12.35) to the head plate (v3 54.8..320.5)
    RailW=12.0, RailH=8.0, RailX=82.0, RailZ=(12.35, SI.Faces["LibCeiling"] - 0.15 - 4.76), RailStopH=6.0,
    RailStopT=4.75,         # CHANGED (#410): 3/16 in 1018 bar, cut by hand (BomMadeStatus), was 5
    # CHANGED (#501, coordinator ruling on #501: a bought, finished metal stop): the stop is a ledge of the 6061 foot
    # 15-11 (SendCutSend CNC), the same box as the old bar stop (x from the block's -x edge to the tube's +x edge,
    # RailStopT out of each y face, RailStopH tall on the sole), so RailZ and the 1.03 overtravel do not change; its
    # inside corners at most RailStopR (the end mill's radius, under the block's 3.0 under-clearance)
    # CHANGED (#501, review): the ledge starts at RailStopX0 (the block's -x edge is 68.5), so its -x inside corner's
    # radius clears the foot's ear (#500, x to 66.0); its top is drawn RailStopTol under the rail's end (SendCutSend
    # CNC's standard tolerance, +-0.005 in, ASSUMED as remembered, not re-read), so a ledge cut tall never stands
    # over the rail's end and never takes the 1.03 bottom gap under MinGap
    # CHANGED (#501, second review): RailStopR is the vertical inside edge at RailStopX0 only; the edge along the ledge's
    # top and the foot's face runs under the rail's lower end, so it is sharp (RailStopRTop, the end mill's corner) and
    # the rail's chamfer clears it
    RailStopR=1.5, RailStopX0=70.0, RailStopTol=0.13, RailStopRTop=0.2,
    # MGN12H end cap and seal past the steel body (each end): (45.4 - 32.4) / 2 = 6.5, from memory of HIWIN's MGN
    # table, ASSUMED, not read: a block landing on a ledge cut short overhangs the rail's end by at most this
    BlockEndCap=6.5,
    # ADDED (v3, review): a solid 6061 foot under the tube, z 6.35..26.35, reaching to y 205; the tube stands on a
    # spigot on its top (not drawn, 2 x M5 cross bolts). The library beam cables come down the tube's bore into a
    # drilled channel (FootChanV, from the foot's top) and out of a second one through its +y face (FootChanH), so no
    # hole cuts the tube where its torque is highest; they enter the tube through an oblong hole in the head plate
    # CHANGED (v4): the foot keeps to the tube's plan (v3 reached y 205), since carriage B's blocks now run down past it,
    # and the cables leave through its +x face (FootChanX: x from 76 out, y 186..196, z 12..24), between the carriages'
    # blocks and under the drive pulley; its +-y walls keep 4.5 for the rail stops' M3 (none since #501: the stops
    # are ledges of the foot)
    FootZ1=26.35, FootY1=191.0 + 19.05 / 2, FootChanV=(64.0, 80.0, 184.6, 197.4, 12.0), FootChanX=(76.0, 186.0, 196.0,
                                                                                                    12.0, 24.0),
    HeadHole=(63.5, 80.5, 185.1, 196.9),
    # ADDED (#436, #443): the foot's integral spigot in the -x end of the tube's bore, Gap per side to the bore (the
    # tube's inside corner radius is not stated, so the long edges are chamfered Chamfer), from the foot's top (FootZ1)
    # up H; x from the bore's -x face to X1, so the bore's +x part (x X1..87.8) stays open for the beam cables (into
    # FootChanV over x X1..80, 14 wide) and the rail screws' tips (x 82). Clamped by 2 x M5 8.8 socket head (ISO 4762) along x at y ScrewY, z ScrewZ, from the
    # fin's -x face through the fin and the tube's -x wall (clearance 5.5) into holes tapped M5 through the spigot;
    # under-head length ScrewL, so each tip stops short of the open bore. Preload: Torque at K 0.2 (ASSUMED)
    FootSpigot=dict(X1=66.0, Gap=0.125, H=40.0, Chamfer=1.0, ScrewY=191.0, ScrewZ=(31.85, 61.85), ScrewL=16.0,
                    Torque=4.5),
    RailRelief=0.3,         # ADDED (#436, #443): the foot's y faces under the rails, from the rails' bottom to its top
    BlockW=27.0, BlockL=45.4, BlockH=13.0, BlockH1=3.0,
    # CHANGED (v4): 55 -> 46.4 apart (1.0 between the blocks), the upper block's top 12.94 under the pad top (v3 23.5):
    # the pair then stops 1.03 off the rail stop at the lowest pad and 1.03 off the head plate at the highest
    BlockPitch=46.4,
    BlockTopDrop=12.94,
    # CHANGED (v3): read from HIWIN G99TE24-2410 (2026-11-28): MGN12H C0 5.88 kN, MR 38.22, MP 36.26, MY 36.26 N.m
    # (p. 88); radial stiffness 105 N/um at preload Z0 (p. 81, table 2-4-7). v2 had ASSUMED 3.9 kN and 30 N/um
    BlockC0N=5880.0, BlockMR=38220.0,
    BlockK=1.05e5,
    # carriage plates: A 6.35 mild steel (it is most of the bias mass), B 6.35 6061; both SendCutSend
    PlateT=6.35,
    # CHANGED (#497): 0.15 wider each side (was 68.5..95.5, the block's width), so the block screws' 3.4 holes keep
    # SendCutSend's .250 web (1.905) to the plate's edges and are lasered (1.80 before)
    UpperX=(68.35, 95.65),    # upper part: over the blocks
    # CHANGED (v4): plate top 12.6 under the pad top (v3 14): 1.1 under the cage ring (332.5) at the highest pad, and over
    # the upper block's top (12.94)
    PlateTopDrop=12.6,
    # CHANGED (v4): carriage A's bias. v3's lower plate and bias bar hung 134 under the pad and its +y block 116; at
    # v4's lowest pad (118.12) both would go through the table. v4: plate A's lower part (x 95.5..147.5) and a steel
    # bias bar on its +y face (x 96.5..147.5, y to 178.25: 1.15 off the idler's -y cheek, 2.25 off the drive hub) run from
    # 13.5 under the pad (1.59 under the head plate at the highest pad) to 116 under it (2.1 over the table at the
    # lowest), notched over the drive shaft (x 108.5..119.5 up to 72.5 under the pad: 1.6 over the shaft at the lowest)
    # CHANGED (#410): the bias bar is mild steel .375 = 9.525 thick (SendCutSend), so it ends at y 178.0, not
    # 178.25: 1.40 off the idler's -y cheek and 2.50 off the drive hub; carriage A's steel is 2 g lighter, offset by
    # pad ring A. Tab A starts at the bar's face and keeps its belt face, so it grows 16.75 -> 17.0 in y (v04)
    # CHANGED (#497): the bias bar is two mild steel layers (SendCutSend), BiasLayerT (inner .074, outer .250), 8.23
    # in all (was one .375, 9.525: SendCutSend taps no M3 or M4 in .375 steel and lasers no 3.4 hole in it); the outer
    # layer is tapped for the bias screws, M3 x 12 button heads, which clamp both layers to plate A; the bar's face
    # moves 1.295 away from the idler cheek, so the bar keeps MinGap to the sole at the lowest pad
    BiasX=(96.5, 147.5), BiasLayerT=(1.88, 6.35),
    BiasY1=168.475 + 1.88 + 6.35, BiasTopDrop=13.5, BiasBotDrop=116.0, NotchX=(108.5, 119.5), NotchTopDrop=72.5,
    TabT=6.35, TabH=24.0,   # belt clamp tab, on the run's inner face
    # ADDED (#439, storage lead 2026-12-08): the belt clamp. Both belt ends of a run mesh, teeth to teeth, with a
    # printed PET-CF toothed rack (15-69, GT2 profile, teeth not modelled) set RackT deep into a pocket in the tab's
    # belt face, so the run's tooth tips stay on the clamp line (LibRunFace). The pocket ends RackEnd short of the tab's
    # ends, over y RackY. A mild steel clamp plate (15-72, ClampPlateT) on the run's back holds the teeth in mesh; its
    # 2 x M3 at ClampScrewY go through the plate and the rack and are tapped through the tab's face. The load path is
    # teeth -> rack -> the M3 shanks in bearing -> tab: no credit for a bond or for friction (the rule for every
    # tower belt clamp, docs/storage/INTERFACE.md). The tab joins its carriage plate (A: through plate and bias bar)
    # with TabScrewN x M3 along y, edge-tapped TabScrewDepth into the tab's end on the mill (the edge-tap rule)
    # the belt (McMaster 3682N1, GT2 6 mm, fiberglass-reinforced neoprene): its modulus is not published, so EA is
    # taken over BeltEA (ASSUMED, #435) until the bench step measures it; mu is Seiffert's 508C constant for 2M (1.4 g/m
    # per mm of width, read 2026-12-07), weighed on the EA rig; the take-up must hold one tooth and a creep reserve
    BeltEA=(5000.0, 20000.0), BeltMu=8.4e-3, BeltPitch=2.0, CreepReserve=2.0, TakeUpMin=4.0, CheekScrewEngage=6.0,
    # CHANGED (#439, review): the rack starts at y 187 and both clamp screws sit on its +y side (y ClampScrewY, z
    # ClampScrewZ from the tab's centre), so tab A's joint holes (from its -y end, TabScrewDepth of thread and a 1.25
    # drill point) stay EdgeWallMin from the pocket and never meet a clamp screw; tab B's come from its +y end
    # CHANGED (#460, coordinator and storage lead 2026-12-08): ClampPlateT .135 in CRS (3.18 before; SendCutSend stocks
    # no 1/8 in mild steel)
    # CHANGED (#497; coordinator ruling on #497 CS3.4, storage lead): tab B (15-22) is printed in PET-CF with the
    # pocket printed in and its end walls RackEnd 1.5 thick (1.0 before), so the rack is 21.0 long; tab A (15-21) has
    # no pocket: it is one .250 mild steel plate set RackT back from the clamp line (TabAShift), the rack on its face,
    # grown in +y to TabAY1 so its clamp screws' nut windows keep SqNutWeb to its end; the rack's pull goes through the
    # two clamp screws' shanks in bearing into their DIN 562 nuts and the windows' walls (SqNutChecks). Every tab
    # screw goes into a DIN 562 square nut (TabNutIn: the window's near wall from the tab's joint face)
    RackT=1.5, RackEnd=1.5, RackY=(187.0, 201.5), ClampPlateT=3.43, ClampScrewY=197.5, ClampScrewZ=(-6.0, 6.0),
    # tab A's three nut windows: the outer two TabNutIn from the joint face, the middle one TabNutInMid (behind them,
    # so three 5.6 windows fit in the 24 tab with their webs); the outer screws TabScrewPitch from the middle one
    # (8.0 before), so their windows keep SqNutWeb to the tab's ends. Tab B (printed) has no room for a 5.5 nut behind
    # its pocket's 4.85 floor: its five M3 thread-form into printed pilots (no inserts, docs/storage/ASSEMBLY.md), the
    # edge screws on an axis TabBPilotX from its back face, so the pilot keeps a printed wall to the pocket's floor
    # CHANGED (#497, storage lead): tab A is two laser layers, TabALayers (front .059, the lip; back .187, the windows)
    TabAShift=1.5, TabAY1=202.3, TabNutIn=2.0, TabNutInMid=6.0, TabBPilotX=2.4, TabBPilotIn=9.65,
    TabALayers=(1.50, 4.75), TabBTorque=0.22, ClampBTorque=0.08,
    TabScrewN=3, TabScrewDepth=6.0, TabScrewPitch=7.2, RackToothRoot=1.0, PrintTol=0.2, LiftMargin=0.25,
    CheekHoleFloat=0.2,     # ADDED (#439, review): the draw screws' 3.4 holes on a 3.0 shank, the yoke's sideways float
    # CHANGED (v4): x 70.5..76.85 -> 69.0..75.35, 1.65 off the library worm housing (x 77), which the arm passes at the
    # low pads (arm bottom 75.4)
    ArmX=(69.0, 75.35),
    ArmD=30.0, ArmReach=40.0,
    # ADDED (#440, audit #435 blocker 2): the arm's root joint. v4's arm butted end-on onto the plate's outer face over
    # block 1, where its 2 x M4 had no screw path (the block covers the plate's inner face there, and the arm is 98 to
    # 104 long). Now a 6061 root block (bar 1/2 x 3/4 in, cut RootBlockH long) sits on the arm's -x face, on an ear of
    # the carriage plate past its -x edge (x 68.5), where nothing stands behind the plate. Two M4 socket head screws go
    # from the block's free y face through the block into the ear (tapped M4); two M3 flat head screws go from the
    # block's -x face (countersunk, so the face stays 4.5 off the spider ring) into the arm (tapped M3; the tips stay
    # inside its +x face, 1.65 off the worm housing). The arm's end still bears on the plate below its screws. Not on
    # the +x side, as #435 proposed: at the lowest pads the worm housing (x >= 77, y <= 160, z <= 95) stands 2.1 in
    # front of plate A's outer face. The root is notched over the M3 heads of block 1 it covers (BlockScrewHead), so
    # the arm still goes on after the block screws. The block's top stays RootBlockDiscGap under the pad disc
    RootBlockX=12.7, RootBlockY=19.05, RootBlockH=26.9, RootBlockDiscGap=0.5, EarPast=1.0,
    RootScrewDrop=(13.0, 21.0),             # block to ear: under the block's top, at the block's x centre
    RootPinDrop=5.0, RootPinY=(5.5, 14.0),  # arm screws: under the block's top; from the plate's outer face
    BlockScrewHalf=10.0,                    # MGN12H screw pattern 20 x 20 (HIWIN G99TE24-2410 p. 88)
    BlockScrewHead=(5.5, 3.0),              # ISO 4762 M3 head, d x k
    NotchClear=0.5, HeadGap=0.2,            # the arm's notch round a head; the least gap any head may have
    # the ear screws (M4) and the arm screws (M3: two M4 flat heads, 8.96 across, would overlap 8.5 apart) are
    # tightened to RootTorque with medium threadlocker; their preload follows from #436's T = K F d (Mat TorqueK), the
    # lowest for the clamp and the friction, the highest against the tapped thread's strip strength (Mat StripSF).
    # The joint is counted rigid only while every separating force stays under the ear screws' lowest preload and the
    # arm screws' shear under their friction, under S1 and S3 (checked); under S2 the arm screws may slip into
    # bearing (reported, as #436's spigot clamps). RootScrewL: the ear screws (socket head, length under the head) and
    # the arm screws (button head since #497, was flat head; 25 since #473, through the arm into a nut, NutScrewL);
    # RootHeadD: the ISO 7380 head's diameter, 5.7 (McMaster 91239A, read 2026-12-09; ISO 10642's 6.72 before)
    RootScrew=("M4", "M3"), RootTorque=(2.0, 1.0), RootScrewL=(25.0, 25.0), RootHeadD=5.7, RootHeadWall=1.0,
    # CHANGED (v4): A's pad disc is 9.53 steel (bias), B's 6.35 6061 (v3: both 6.35)
    # CHANGED (#410): ring A is mild steel .135 = 3.43 (SendCutSend has no .125 mild steel), ring B 6061 .125 = 3.18;
    # the ring tops stay the pad tops, so the stacks and the beams' trip heights do not move
    # CHANGED (#497): disc A is two .187 mild steel layers (9.50 in all, was one .375): the lower takes the arm screws'
    # 3.4 holes, the upper their socket heads in PadHeadWin windows; ring A is tapped M3 by SendCutSend and its three
    # screws come up from under the lower layer (no countersink in the steel ring's pick face)
    # CHANGED (#497, storage lead's rulings on flush faces): disc B is two .125 6061 layers (6.35 in all) as disc A,
    # the arm screws' socket heads in the upper layer's windows; ring B is tapped M3 by SendCutSend and its three
    # screws come up from under the disc (no SendCutSend countersink in a pick face: +-0.19 proud), RingTorque
    PadDiscT={"A": 9.50, "B": 6.35}, PadRingT={"A": 3.43, "B": 3.18}, PadHoleR=30.0,
    PadDiscLayerT={"A": 4.75, "B": 3.175}, PadHeadWin=6.5, RingTorque=0.2,
    # HeadNarrowY starts at 170.0 (was 169.5): carriage plate A (y <= 168.475) passed it by 1.03 mm
    # CHANGED (v4): HeadT 6.35 -> 4.76
    HeadT=4.76, HeadNarrowY=(170.0, 210.0), HeadWideX=97.0,
    # CHANGED (v4, storage lead after the review): the top turn is a GT2 20T pulley with a 5 mm bore, set-screwed to a
    # 5 mm steel shaft that runs in two SKF 625-2Z (5 x 16 x 5; C0 0.38 kN, C 1.14 kN: SKF catalogue table, read through
    # RS Components, 2026-11-28), one in each 6061 cheek. The idler parts first chosen carry their own small bearings,
    # which their listing does not rate (a 5 mm bore that fits inside a 20T is MR105 class, C0 about 0.17 kN). The
    # pulley's flange r 8, flange 1 thick, toothed width 7 and hub r 6.5 x 6.5 (toward +y) are ASSUMED (a common GT2 20T
    # pulley, not read). CHANGED (#439): the belt is tensioned at the idler (below); v3's printed sliders are gone
    # CHANGED (#439, storage lead 2026-12-07/08): the take-up. Each cheek hangs from the head plate on two M3 x
    # CheekScrewL socket head draw screws (CheekScrewX, on the cheek's mid-plane), their heads on the plate's top and
    # their threads in holes edge-tapped CheekScrewDepth into the cheek's top edge (tap drill CheekTapDrill, on the mill:
    # the edge-tap rule, docs/storage/INTERFACE.md). The belt pulls the idler down, so tightening the screws lifts the
    # cheeks, the 625s, the shaft and the pulley by up to IdlerTakeUp, 2 x that of loop; the cheek top meeting the
    # head plate is the stop. The model draws the lowest setting (the cheek tops IdlerTakeUp under the plate), so the
    # clamp window is v4's. The screws sit where their heads clear the beam standoffs CB1Tx and CB2Tx (#451) and arm
    # BTx, so the
    # two cheeks differ (CheekXSide; CheekX is their envelope); their 625 seats are lasered undersize and reamed 16 H7
    # CHANGED (#497): the cheeks grow at their ends (hub 96.5..130.0, plain 98.0..132.75 before) so each draw screw's
    # nut window keeps SqNutWeb to the cheek's end and its slot SqNutWeb to the 625 bore, with the heads where #451 put
    # them clear of the beam standoffs CB1Tx and CB2Tx and arm BTx (the hub's +x screw moves out to 125.6); the head
    # plate's wide part follows CheekX
    CheekT=6.35, CheekX=(95.95, 132.75), CheekBelowAxle=11.0, CheekGapHub=0.75,
    CheekXSide={"hub": (95.95, 130.25), "plain": (96.7, 132.55)}, IdlerTakeUp=2.5,
    # CHANGED (#497; coordinator ruling CS3.1): each draw screw goes into a DIN 562 square nut in a window CheekNutIn
    # under the cheek's top, its slot running the take-up past the screw's tip; the screws move inboard (3.0 and 3.25
    # from the cheeks' ends before) so each window keeps SqNutWeb to the cheek's ends: 15-14's holes follow
    CheekScrewX={"hub": (100.5, 125.7), "plain": (101.25, 128.0)}, CheekScrewDepth=10.0, CheekTapDrill=2.5,
    CheekNutIn=2.0,
    CheekScrewL=12.0, CheekScrewHead=(4.5, 2.5), CheekScrewSize="M2.5", HeadWebX1=126.0, EdgeWallMin=1.75, EdgeLoadFrac=0.10,
    IdPul=dict(ToothW=7.0, FlangeR=8.0, FlangeT=1.0, HubR=6.5, HubL=6.5, BoreR=2.5),
    Brg625=(5.0, 16.0, 5.0), Brg625C0=380.0, BrgSF=1.5,
    # CHANGED (#496, the 12-09 cost-down CS1.2; storage lead's ruling F3): the floating 608's block is a laser 6061
    # .375 plate (15-113, was 15-16 machined). Its seat is lasered as the 21.75 pilot (PilotAllowBy) and reamed by the
    # owner to 22 H7 in the same set-up as the four 15-31 seats (the idler cheeks' precedent, #480); ShaftBoreD is the
    # finished seat, 22.000..22.021 (H7Up) on the 608's 22 0/-0.009 (Brg608OD), the 608 floating on its outer ring.
    # (A 22.2 bore cut to size was tried first: at its largest the play left the shaft's S2 bending 9 um from the rule.)
    # 2 x M4 flat head from below into DIN 562 thin square nuts (s 7.0 x m 2.2, McMaster 97259A112) in T-slots of its
    # bottom edge, at ShaftSlotX either side of the shaft (SI.SoleHoles, 15-16's two holes); ShaftNutFit round the nut.
    # ShaftMeshAllow: the wheel's allowed move toward the worm (ASSUMED: KHK lists no PG1 centre-distance tolerance on
    # the pages read)
    PillowT=0.375 * 25.4, ShaftBoreD=22.0, Brg608OD=(21.991, 22.0), ShaftMeshAllow=0.10,
    # CHANGED (#497, absorbing #503; storage lead's ruling (B), 2026-12-09): 15-113 v02 is SendCutSend CNC 6061 with a
    # base flange (ShaftFlangeT thick, the footprint and two tabs), its seat still the 21.75 pilot reamed with the 15-31 seats
    # (SendCutSend CNC holds +-0.005 in, not H7). It stands ShaftGap over the sole on a shim stack under each end, set
    # at assembly so the 608's seat takes the shaft's line (fit, then tighten), and is held by one M4 socket head per
    # tab (ShaftTabs) through an x slot (+-ShaftFloat, normal to S2, which is +z only) into SendCutSend's tap
    # in the sole: S2's uplift in the screws' tension, the weight and preload down through the shims, nothing on
    # friction or under the sole. One length ShaftScrewLs serves every stack at ShaftTorque (ShaftPlateChecks). Shims in
    # ShimStep steps (a stainless shim assortment, check first); the stack is read with feelers to FeelerTol
    # Runs 12 and 13 found no room for a flange at -x: the sensors' cable route (x 91..130, y <= 197), block B2 at its
    # lowest (x <= 95.5, y >= 203.5, z >= 13.4) and tie base L1 (x >= 104, y <= 195) leave nowhere for a head over the
    # shim range. So the body grows to x ShaftBodyX0 (1.0 off block B2) and one M3 (ShaftScrewN: x, y, length) runs from
    # a counterbore in its top (ShaftCbore deep) down its full height beside the bore into the sole; at +x one M4
    # through a tab (ShaftTabs: name, (x0, x1, y0, y1), the screw's (x, y)) at the bore's y. A screw on each side of
    # the shaft holds the plate against turning about it (the 608 lets it turn otherwise); the M3's hole is round
    # ShaftHoleN across (+-0.2 in x and y, no S2 component in either), the tab's an x slot
    # CHANGED (storage lead's gates 2026-12-10): the -x face at ShaftBodyX0, 1.0 + CncTol off block B2; the M3's head
    # on a step milled into the top's -x corner (ShaftStep: its floor z, open to the -x face; no counterbore to break
    # out), its hole ShaftHoleN drilled from both faces (SendCutSend CNC: a hole up to .500 in may be 8 x its diameter
    # deep, sendcutsend.com/guidelines/cnc-machining, read 2026-12-10), the two halves offset at most 2 x CncTol
    # CHANGED (#497, after #502's SensorCableRoute box at x 131..137, y >= 197; storage lead's option (1),
    # 2026-12-10): the M4's tab goes +y of the body (ShaftTabs), 1.0 + CncTol off plate B (x <= 121.7) and inside x 130;
    # the bore's uplift then sits off the screws' line, so a compression-only shim pad (ShaftPad: x0, x1, y0, y1) under
    # the body's -x/+y corner takes the tipping in bearing; the M3's shims are ShimODN across, clear of the pad
    ShaftFlangeT=6.0, ShaftGap=1.0, ShaftFloat=0.2, ShaftBodyX0=96.65, CncTol=0.127, ShaftStep=51.5,
    # CHANGED (#497 review, 2026-12-10): the M4 0.25 further +y (the plate floats +-0.25 in y on the tab's 4.5 hole),
    # the tab to the shim's outer edge; the pad moves from the body's +y edge onto a thin foot (ShaftFoot: x0, x1, y0,
    # y1, thickness) under the body's -x end, out to the M4's y, so the M3 takes about the uplift alone (with the pad
    # at the body's edge it took 1.55 times it); the pad is one shim stack of the M4's washers centred at ShaftPad
    ShaftTabs=(("P", (122.83, 130.0, 208.03, 217.2), (126.35, 212.65)),),
    ShaftFoot=(96.65, 105.65, 208.03, 217.2, 2.5), ShaftPad=(101.15, 212.65), ShimODN=7.0,
    ShaftScrewN=(99.7, 203.765, 50.0), ShaftCbore=(6.5, 3.0), ShaftHoleN=3.6, ShaftTorqueN=0.25,
    ShaftScrewLs=(12.0,), ShaftTorque=0.4, ShimStep=0.05, FeelerTol=0.025, ShaftSeatTol=0.127,
    # the shim washers under the flange (OD ShimOD, its outer edge the prying fulcrum) and the flange's machined
    # flatness (ASSUMED until SendCutSend CNC's figure is read)
    ShimOD=9.0, FlangeFlat=0.05,
    # ADDED (#436, storage lead): 15-16 holds the shaft's floating bearing, a plain 608. CHANGED (#481, teardown C9):
    # its seat is a 22 H7 through bore reamed from a 21.75 pilot (was blind 8.5 deep with a 19.6 lip on the -y face).
    # The outer ring slides in the bore; the bearing's walk is bounded by its inner ring's gaps to the drive flange
    # (-y) and the collar (+y), which the float check reads, and PillowWalkMin is the least length of the outer ring
    # that stays in the bore at either end of that walk
    FloatGapMin=0.5, PillowWalkMin=5.0,
    # CHANGED (v4): the base plate steps round carriage A's bias bar (x > 95.0 only from y 180.5)
    BaseStepX=95.0, BaseStepY0=180.5,
    # structural inputs (v2 brief, except where ASSUMED)
    StackN=SI.Counts["LibMax"] * 0.14,       # full library stack (v4: 44 masks)
    BiasN=6.0,
    # CHANGED (v3, #282 review): 20 -> 30 N, so it exceeds 1.25 x the heavier side's hanging weight (checked); a
    # GT2 6 mm belt is set to it with a tension gauge at assembly (the value is a design choice, not measured)
    # CHANGED (#439): 30 -> 33 N with BeltTol, the setting tolerance (+-3 N, the frequency method, docs/storage/
    # BELT_TENSION.md): T0 - BeltTol must exceed 1.25 x the heavier side (23.5 N after #440: 29.4 N); the structural
    # rows take T0 + BeltTol
    BeltT0=33.0, BeltTol=3.0,
    StallN=110.0,
    HandN=20.0,
    EAl=69000.0, GAl=26000.0, ESt=200000.0, GSt=79000.0, EPetgS=1000.0, EPetgST=2000.0,
    SAl=138.0,              # 6061-T6 allowable: yield 276 / 2, ASSUMED factor
    SSt=125.0,              # mild steel allowable: yield 250 (ASSUMED) / 2
    SPetgS=15.0, SPetgST=30.0,
    RhoAl=2.70e-3, RhoSt=7.85e-3, RhoPetg=1.27e-3,
    PadS1Limit=0.05, S3Limit=0.5,
)


# ---- ADDED (v3, interface revision): the StorageTie. A steel flat bar on edge, 2 x 37, straight along x through the
# 3 mm gap between C's and D's keep-ins (0.5 mm to each keep-in, 1.0 mm to each real tube at x 196, both tight). Its
# -x end meets the end face of an in-plane arm of the library head plate (4.76 6061), its +x end the cartridge spine's
# -x face; both joints are bolted angles (2 x M4 each, ASSUMED, not modelled). It braces both towers' tops in x; a
# bar this thin has no stiffness across its plane, so in y each spine stands alone (the dogleg first approved could
# not carry force round its bend). The arm keeps r >= 73.5 from A's axis wherever it is not between A's ears, so it
# stays outside A's stack. A tapped M5 hole near its -x end takes its own PE lead (ADR-0009), screw and ring lug
# ASSUMED 6 mm proud each side.
# CHANGED (#410): mild steel .074 = 1.88 (SendCutSend), laser cut, centred in the gap (1.06 to each tube at x 196); the
# PE hole is a 5.5 clearance hole for an M5 screw and nut (1.88 of thread would be 2.3 turns). TubeFaceY: the C and D
# tubes' nearest faces at x 196, in y (1.0 off v3's 2.0 tie at y 152.69..154.69)
# CHANGED (#417): a bridge joins the arm to the plate's wide part (HeadWeb, the storage lead's pick). v4's narrow and
# wide parts no longer reached the arm, so from v4 to #417 the arm was a separate solid and the prop force had no path
# into the spine top.
# CHANGED (#458): the end joints are designed (TieJoint). The tie runs from x 121.75 (under the arm) to 233.95 (0.5 off
# the spine's -x face); under the arm (x < ArmStepX) its top is ArmTopZ, 0.59 under the arm's underside
ST = dict(X=(121.75, 233.95), Y=(152.75, 154.63), T=1.88, TubeFaceY=(151.69, 155.69), Z=(300.0, 337.0),
          Arm=[(110.0, 164.15), (129.0, 164.15), (138.0, 158.0), (138.0, 150.0), (126.0, 150.0)],
          PeX=143.0, PeZ=318.5, PeR=4.0, PeH=6.0,
          # ADDED (#417): the bridge from the arm to the plate's wide part (HeadWeb) laps this far into each
          WebLap=1.0,
          ArmStepX=138.5, ArmTopZ=331.5)
# ADDED (#458, storage lead 2026-12-08): the StorageTie's end joints, each a side bracket on the tie's +y face held by
# friction (the screws' preload, Mat Mu), inside SI.TieJointKeep.
#   N (-x, 15-88): 6061 flat bar 1/4 x 1 in (stock size ASSUMED, part number not read), sawn 13.5 long, its 25.4 side
#   vertical, its top flat on the head plate arm's underside; 2 x M3 x 8 socket head in counterbores 6.0 x 3.2 deep in
#   the arm (drilled in house: 3.4 is under the plate's 4.76), the heads under the arm's top, tapped in the bar (6.44
#   engaged; the bar's end x 133.0 keeps 1.1 of wall: the beam arm's tapped hole in the arm at x 134.6 ends at its
#   underside, over y <= 154.75); 2 x M3 x 8 socket head from the tie's -y side through the tie, tapped through the bar (6.12 engaged). No
#   nut fits there: one on the bar's +y face would stand 1.0 off carriage A at best (storage lead's rule 2). The arm
#   screws sit between the arm's two sloped edges (walls 1.07 and 1.48, the counterbores 1.1 apart); flat heads would not
#   fit (their 6.72 mouths left 0.06 to the -y edge, first run of #458).
#   P (+x, 15-87): machined 6061 L block (SendCutSend CNC), its lower part across the spine's -x face under the tie, its
#   upper part on the tie's +y face; 2 x M4 x 8 socket head in counterbores along x, on the spine's centreline, tapped in
#   the spine's 3.05 -x wall, the tips 0.6 short of the bore's face (D's beam cable runs in the bore); 2 x M3 x 8 socket
#   head from the tie's -y side, tapped in the block (6.12 engaged). A nut on the block's +y face would meet pad C.
# Stock angle cannot make either bracket: at +x the M4s must sit on the spine's centreline under the tie (the face's
# flat), which no constant section beside the tie reaches; at -x a 3/4 x 3/4 x 1/8 angle needs a ripped leg, and the nut
# under its horizontal leg meets the leg's fillet or comes 0.9 off carriage A.
TieJoint = dict(
    # CHANGED (#497): the bar cut 15.0 long (13.5 before), so the arm screws' through holes clear the tie screws'
    N=dict(X=(119.5, 134.5), Y=(154.63, 160.98), Z=(306.69, 332.09),
           TieScrewX=127.1, TieScrewZ=(316.0, 325.0), TieScrewL=8.0,
           # CHANGED (#497): M3 x 30 socket heads from under the bracket, through it, tapped through the arm by
           # SendCutSend (were M3 x 8 socket heads in counterbores 6.0 x 3.2 made in house in the arm: 15-14 is under
           # SendCutSend's least part for countersinking, 1 x 4 in); the tips stay under the plate's top
           ArmScrewX=(122.6, 131.6), ArmScrewY=157.6, ArmScrewL=30.0),
    P=dict(X=(224.0, 234.45), Y=(147.0, 161.0), Z=(270.0, 318.0), StepZ=299.5,
           TieScrewX=229.2, TieScrewZ=(304.5, 313.5), TieScrewL=8.0,
           SpineScrewZ=(280.0, 292.0), SpineScrewL=8.0, SpineScrewSeatX=228.9, Cbore=(4.0, 4.9)),
    # tightening torques (ASSUMED; dry or with medium threadlocker, Mat TorqueK) and the friction faces (Mat Mu). The M4
    # into the spine's 3.05 wall engages only 2.45 (its tip stays out of the bore). CHANGED (storage lead 2026-12-08):
    # 0.4 N.m, not 0.6: at 0.6 the highest preload with the S2 tension (1065 N) stood close to that thread's strip / 1.3
    # (1226 N), and a hand over-torque strips it with no warning; the bracket's own friction on the spine (TieJointChecks)
    # needs only the lowest preload at 0.4 (500 N each)
    TorqueM3=0.6, TorqueM4=0.4,
)


def TieShape():
    """ADDED (#458): the StorageTie's outline, flat: full height from the arm's step to its +x end, its top lowered to
    ArmTopZ under the head plate's arm (x < ArmStepX), where it reaches the -x bracket."""
    y0, y1 = ST["Y"]
    return Box(ST["X"][0], ST["ArmStepX"], y0, y1, ST["Z"][0], ST["ArmTopZ"]).fuse(
        Box(ST["ArmStepX"], ST["X"][1], y0, y1, ST["Z"][0], ST["Z"][1])).removeSplitter()


def TieBrackets():
    """ADDED (#458): the StorageTie's two end brackets (TieJoint): N, the 6061 bar under the arm (15-88); P, the machined
    6061 L block on the cartridge spine (15-87), its lower part across the spine's face, its upper part on the tie's
    +y face."""
    n, p = TieJoint["N"], TieJoint["P"]
    bN = Box(n["X"][0], n["X"][1], n["Y"][0], n["Y"][1], n["Z"][0], n["Z"][1])
    bP = Box(p["X"][0], p["X"][1], p["Y"][0], p["Y"][1], p["Z"][0], p["StepZ"]).fuse(
        Box(p["X"][0], p["X"][1], ST["Y"][1], p["Y"][1], p["StepZ"], p["Z"][1])).removeSplitter()
    return [Item("TieBracketN", "StorageTie", bN, "cut", TolGreen, None, "TieBracketN"),
            Item("TieBracketP", "StorageTie", bP, "cut", TolGreen, None, "TieBracketP")]


def HeadWeb(ch):
    """ADDED (#417, storage lead's pick): the plan outline (x, y) of the head plate's bridge, from the arm's top edge
    (ST Arm, y 164.15) to the wide part over the cheeks (from y ch["hub"][0], x HeadWideX..CheekX[1]), over x from the
    arm's -x top corner (110) to the wide part's +x edge (CheekX[1], 126). Its -x corner is the arm's own, so the arm's
    r >= 73.5 from A's axis still holds; it laps WebLap into the arm (inside the arm's sloped -x edge) and into the wide
    part, so the fuse makes one solid."""
    lap = ST["WebLap"]
    xa, ya = ST["Arm"][0]
    yw, xc = ch["hub"][0], LA["HeadWebX1"]      # CHANGED (#439): v04's +x corner, not the wider cheeks'
    return [(xa, ya), (xa + 2 * lap, ya - lap), (xc, ya - lap), (xc, yw + lap), (xa, yw + lap)]


# ADDED (v3): the library spine's own PE lead (ADR-0009; not through fasteners) on an M5 rivet nut in the spine
# tube's -y face, left of rail A and under carriage A's lowest blocks; screw and ring lug ASSUMED 5.5 mm proud
# CHANGED (#436): z 38 -> 72, above the foot's spigot (z 26.35..66.35), which fills the bore's -x end at z 38
LibPe = dict(X=60.0, Z=72.0, R=4.75, H=5.5)
# ADDED (v3, storage lead): the stow point post. v3's first post (8 mm square, 210 tall, on the table with no foot)
# moved 0.90 mm under S3's 20 N at its top; this one is 12 mm square 1018 steel, welded to the middle of a steel foot
# plate held to the table by 2 x M4 socket head screws (no washers), one on each side of the post in x, all 0.5 inside
# the StowPoint keep-in; the hook at the top runs 8 mm toward +x. The post is welded on its two y faces only (3 mm
# fillets, 12 long), so the welds stay clear of the screw heads. The table is taken as rigid (ASSUMED). Weld
# allowable: 0.3 x 480 MPa (E70 filler, AWS D1.1 shear on the throat, ASSUMED)
# CHANGED (#442): 17 west with SI.StowPoint (model only: #390 removes the post; it is not to be built)
SP = dict(PostW=12.0, FootX=(139.5, 172.5), FootY=(395.5, 414.5), FootT=8.0, BoltX=(144.0, 168.0), Bolt="M4",
          BoltD=4.5, BoltHeadD=7.0, HookL=8.0, HookT=4.0, HookW=4.0, BoltGrip=13.0, WeldLeg=3.0, WeldAllow=144.0)

# ---- CHANGED, new (lane cart-fixed): the shared cartridge tower. Plan values are in the generator's frame; the loop
# centre y (yL, midway between C and D, 153.69) is derived in CartGeom(). Every part here is new.
PC = dict(
    # ---- CHANGED (v3, interface revision): every rigid part stays at x <= SlideX over the box's slide sweep
    # (z SlideZ0..SlideZ1, tools/draw_wiring.py GantryChecks(): lift 37.954, box top 287.575 + lift), the control box
    # lead's LiftMargin rule. v2's spine, blocks, plates, base and drive hub reached x 257.5.
    SlideX=253.5, SlideZ0=37.954, SlideZ1=325.529,
    # loop plane and drive: the belt runs in the plane x = BeltX; 60T drive pulley on a shaft along x at P["ShaftZ"].
    # CHANGED (v3): 245.5 -> 243.0, so the pulley's hub ends at SlideX
    BeltX=243.0,            # belt centre; 6 mm belt at x 240.0..246.0
    DriveTeethX=(237.5, 248.5),     # TRM4105_0 toothed width 11, centred on the belt
    DriveHubX=(248.5, 253.5),       # its hub (24 x 5) toward +x, ending at SlideX
    DrivePlainFlangeX=(236.0, 237.5),
    DriveHubFlangeX=(248.5, 250.0),
    # CHANGED (#501): 195.75 -> 195.5, so the shaft is a whole 58 mm (Misumi SSFR lengths are whole mm); its -x end
    # stays in the carrier's through bore, 0.5 past the far F608's outer face
    ShaftX=(195.5, 253.5),   # 8 mm shaft from inside the housing's far 608 to the hub end, bought to length (#501)
    # worm stage: v1's parts (WormStage), turned +90 deg about z, so the wheel axis runs along x and the motor sits
    # toward +y; its housing is 1.5 mm narrower along the wheel axis than v1's (P["Hv"] -18..24).
    # CHANGED (v3): WheelX 218.75 -> 218.0, so the housing's +x face (235.5) stays 0.5 mm off the drive pulley's plain
    # flange (236.0); its -x face (195.0) stays 0.5 mm off the library worm motor (x <= 194.5). The housing's motor end
    # is 1.7 mm shorter (Hu1, 59 -> 57.3), so it ends at y 211.0, off the library beam band (y >= 212)
    WheelX=218.0, WormRot=90.0, Hv=(-17.5, 23.0), Hu1=57.3,
    # ADDED (v4): the 30T drive sits on D's run, so the wheel axis (= the drive shaft) is at y 144.15 (v3: on the loop
    # centre, 153.69), with D's run vertical from it to D's top idler; C's run turns under a 20T idler at z 40 on an M5
    # axle in a 6061 block beside the drive's hub, under the base bar's +x corner (CHANGED, #430: the block hangs on its
    # angle and is the loop's tensioner, below). The two bottom pulleys take a 98 and an 82 deg wrap (the strand between
    # them falls 8 deg)
    # CHANGED (#430): the block is 6061 .187 (4.75), laser, x 248.5..253.25 (0.5 off the 3693N11's +x flange, filled by
    # a shim; v4 248.25..253.5 on the table with 2 x M4 tapped into its bottom edge), the axle tapped M5 in it. It is
    # also the cartridge loop's tensioner (#439, storage lead 2026-12-07): it slides in z by +-TensionTravel about the
    # drawn place (BotBlockZ, the axle at ShaftZ), so C's run stays vertical. A steel angle 1 x 1 x 1/8 in (stock size
    # ASSUMED, not read), cut AngleY long, its foot cut to AngleFootX0 (1.5 off the worm housing at x 235.5) and bolted
    # to the cartridge sole (#442; the table before) with 2 x M3 flat head (DIN 7991, #497) countersunk in the foot, so no head
    # sits on the angle's root radius
    # (an M4's 9.0 countersink would break out of the 11.5 foot)
    # (AngleFootScrewX, AngleFootScrewY), stands against the block's -x
    # face under the idler. Its leg has one slot, open at the top (two saw cuts, AngleSlotR wide), that holds two M4
    # socket head screws over steel sleeves (SleeveR, AngleT + SleeveFloat long, ASSUMED) tapped into the block at
    # BlockScrewYZ: the sleeves set the leg's sliding fit, so the screws are tightened once and never loosened, and the
    # sleeves bear on the slot's sides for the strand's pull and its moment. The jack: an M4 x 8 cup-point set screw
    # (JackXY, ASSUMED) tapped in the base bar bears on the block's 4.75 top edge over the axle; the belt pulls the
    # idler up, so the set screw holds the tension (a nylon-patch screw, so it turns again without breaking a thread
    # locker); turning it is the whole adjustment, from above
    # with a 2 mm hex key, carriage C raised and the control box lifted out (the key path is checked). The block's top
    # sits JackL - BaseBarT + TensionTravel under the bar, so the set screw stays flush with the bar's top at the top of
    # travel and keeps 6.35 - 2 TensionTravel of thread in the bar at the bottom. Lowering the
    # idler by e lengthens the loop by about e (1 - (R0 - rI) / (BotIdlerY - DriveY)) (C's run grows e, the strand
    # tilts, the drive's wrap shrinks and the idler's grows)
    DriveY=144.15, BotIdlerY=166.42, BotBlockX=(248.5, 253.25), BotBlockY=(158.0, 176.0), BotBlockZ=(3.0, 49.85),
    TensionTravel=2.0, JackXY=(250.875, 167.0), JackR=2.0, JackL=8.0, JackKeyR=1.2, JackKeyZ=110.0,
    AngleLeg=25.4, AngleT=3.175, AngleY=(157.5, 176.5), AngleFootX0=237.0, AngleSlotR=2.6,
    BlockScrewYZ=(167.0, (12.0, 21.0)), SleeveR=(2.1, 2.5), SleeveFloat=0.125,
    AngleFootScrewX=241.0, AngleFootScrewY=(162.0, 172.0), ScrewM3Clear=1.7, ScrewM3CskR=3.4,
    # ADDED (#430): the bottom axle's nut (AxleNutX) would reach into the lower worm housing's +x face (x 235.5): a
    # relief there, NutRelief[1] deep, from the 608 carrier's pocket (y DriveY + CarrierW / 2, so no thin fin is left
    # between them) to NutRelief[0] past the axle, over its +-TensionTravel; the 7.0 wall stays 5.5
    NutRelief=(5.5, 1.5),
    CarrierW=30.0,          # ADDED (v3): 6061 608 carrier plates, 30 wide along the worm axis, 7 thick (the 608)
    # ADDED (#442): each carrier's foot, inboard (toward the wheel) at its bottom, CarrierFoot[0] deep and from the
    # sole's top to the housing's cavity floor (P HFloor), so its 2 x M4 flat head from below (SI.SoleHoles) land clear of
    # the sole's edges: one carrier of each tower stands on a sole edge (the library's 1 mm off the carriage hole, the
    # cartridge's at x 195 beside bar M), where no countersunk head fits. The wheel (from z 13.5) passes 1.5 over it
    CarrierFoot=(8.0, 12.0),
    # ADDED (#441, review #451 item 6): the housing's +x face is trimmed to ServiceTrimGap inside the spine's -x face
    # over its length, so both halves leave toward -y past the spine and the saddle at service, C and D run up
    ServiceTrimGap=1.0,
    HousingTop=95.0,        # = P["Hz"][1]; the webs stay above it where they pass over the housing
    # ADDED (v3, storage lead): the housing's +x face (x 235.5) is trimmed 0.5 mm over the block zone (z from 56, over
    # the bearing carriers' tops at 55; y within 30 of the loop centre), so the MGN7H blocks (x from 236.5) keep 1.5
    # to it at the ends of travel instead of 1.0; the wall there stays 6.5 thick
    HousingTrim=0.5, HousingTrimZ0=56.0, HousingTrimHalfY=30.0, MinPrintWall=4.0,   # storage lead: printed walls >= 4
    # top turn: two 20T GT2 toothed idlers (two bearings each) on M5 axles cantilevered from the idler head.
    # CHANGED (#430, owner 2026-12-07): McMaster 3693N11, "High-Strength GT Timing Belt Idler Pulley" (product page and
    # its 2-D drawing read 2026-12-07): 2MGT, 20 teeth, 6 mm belt, 5 mm bore, width 10.00, 7.00 between the flanges (so
    # each flange 1.5), flange OD 15.00, tooth tip diameter 12.22 (IdToothR), two flanges, double-sealed steel ball
    # bearings whose size and rating are not listed. v4 drew the Ooznest idler (8.5 wide, flange 18 x 0.75 ASSUMED)
    IdlerZ=336.5,           # axle height: flange top 344.0 (v4 345.5), 4.0 under C's grown legs at a C pick (348)
    IdToothR=6.112,         # 20T: pitch diameter 12.73, tip diameter 12.73 - 0.508 (GT2 pitch line offset, ASSUMED)
    # ADDED (v4, storage lead: no load-carrying bearing stays unrated under S2): each of the cartridge tower's three 20T
    # idlers runs on two MR105ZZ (5 x 10 x 4) inside it; NSK MR105ZZMC3, C0r 168 N, Cr 475 N (NSK engineering page,
    # read 2026-11-28; distributors list the same 168 N). An idler is ordered built on two MR105ZZ (or 5 x 10 x 4
    # bearings with C0r >= 168 N); the belt runs centred on it, so each bearing takes half its load. CHANGED (#430):
    # the 3693N11's bearings are not listed, so two MR105ZZ (C0r 168 N) stay the ASSUMED stand-in until the bearing
    # marking is read on arrival
    IdBrgC0=168.0, IdBrgN=2, IdBrgSF=1.5,
    IdToothW=7.0, IdFlangeR=7.5, IdFlangeT=1.5, IdBoreR=2.5,
    IdX=(238.0, 248.0),     # CHANGED (#430): the 3693N11's 10.00, centered on the belt (v4 238.75..247.25)
    # CHANGED (#430): each idler is clamped by its inner races between two 0.5 shims (ShimT, 5 x 7, ASSUMED: the OD
    # under the bearing's inner race, read on arrival), one at its plate and one under its thin nut (thread locker)
    AxleNutX=(235.0, 237.5), AxleNutR=4.0, ShimT=0.5, ShimR=(2.6, 3.5),
    # ADDED (#430): the carriage webs' tall part keeps v4's stop, 1.0 short of the Ooznest idler's -x face, so the
    # carriages (15-44, 15-45) do not change; the travel sweep checks the webs against the wider 3693N11
    WebStopX=238.75,
    # idler head: 6061 block on the spine's top end beside the idlers. CHANGED (v3): inside SlideX, no tie lug (the
    # StorageTie lands on the spine's -x face), top 341 (axle 336.5 + bore 2.5 + 2); its PE lead is on the spine (PeZ)
    # CHANGED (#430): 6061 .187 (4.75), laser, x 248.5..253.25 (0.5 off the 3693N11's +x flange). v4 stood on an end
    # plug in the spine's bore with 2 x M4 tapped up into its bottom edge, and overlapped the bore by only 2.7 in x.
    # Now a tongue (HeadTongueHalfY either side of the spine's center, down to HeadTongueZ0) drops into a slot
    # (SpineSlotHalfY) milled down the spine's +x wall and through the tube's inner corner radii to x HeadX[0]; 2 x M4
    # flat head (DIN 7991, #497) at HeadScrewZ go through the tongue's countersunk holes, two aluminum spacers across the
    # bore (SpacerR, 11.0 long, ASSUMED) and holes tapped in the spine's -x wall, the screw tips 0.8 inside its -x face,
    # where the StorageTie's end lands (M4 x 20 cut to 18). The head's bottom edge bears on the spine's y walls; the slot
    # runs 1.0 deeper than the tongue (SpineSlotZ0), so a hand-cut slot never makes the tongue's bottom the seat
    HeadX=(248.5, 253.25), HeadY=(135.0, 172.5), HeadZ1=341.0,
    HeadTongueHalfY=5.9, HeadTongueZ0=303.5, SpineSlotHalfY=6.0, SpineSlotZ0=302.5, HeadScrewZ=(309.5, 321.0),
    # M4: clearance 4.8 (not under the 4.75 sheet: SendCutSend's 6061 hole rule), 90 deg countersink to 9.0 (ISO 10642
    # dk 8.96), tap drill 3.3; spacer 4.3 x 7.0 (ASSUMED, not chosen). M5 tap drill 4.2: the axle holes in the head and
    # the block are drawn at it, under the sheet's thickness, so they are drilled and tapped after the laser
    ScrewM4Clear=2.4, ScrewM4CskR=4.5, ScrewM4Tap=1.65, ScrewM5Tap=2.1, SpacerR=(2.15, 3.5),
    # spine. CHANGED (v3): a 3/4 in square low-carbon steel tube, 0.120 in wall (stock size ASSUMED, not read),
    # 19.05 x 19.05, ID 12.95: hollow, so D's beam cable runs inside it. x 234.45..253.5 (its -x face carries
    # the StorageTie), y 144.16..163.21. It stands on a solid steel saddle from the base bar's top to z 96, 1 mm over
    # the worm housing (z 95), whose +x face (235.5) it would otherwise overlap; the saddle is x SaddleX0..253.5
    # CHANGED (v3, review): the wall is 0.120 in (3.048), not 0.065: D's cable's two holes open the closed section over
    # their height, and the thin wall's open-section twist there would have taken S3 over 0.5 (the open J is counted)
    SpineBX=19.05, SpineBY=19.05, SpineWall=3.048, SpineX1=253.5, SpineTop=326.5, SaddleZ1=96.0, SaddleX0=235.75,
    # ADDED (#436, #443, storage lead): the saddle is 3/4 in 1018 bar (McMaster 9143K19) cut to length, its -x face
    # ground to SaddleX0. The spigot is a square SpigotW (the tube's 12.95 bore less 0.05 per side, ASSUMED until the
    # bore is measured: shim two adjacent faces of a 1/2 in 1018 bar, McMaster 9143K17, or mill a larger bar to it),
    # SpigotH long from the saddle's top, long edges chamfered SpigotChamfer. One M5 8.8 socket head, AxialL under the
    # head, from a counterbore AxialCbore (r, depth) in the spigot's top through the spigot and the saddle (5.5) into
    # the base bar, tapped M5 through: it clamps the spigot, the saddle and the bar (AxialTorque), fitted before the
    # tube. The tube is clamped on the spigot by 2 x M4 8.8 socket head from its -x face (4.5 clearance) at ClampZ,
    # tapped through the spigot into its axial bore, ClampL under the head (ClampTorque, at most the thread's strip
    # strength / 1.3). SaddleRelief: (depth, height) of the band in the saddle's y faces under the rails at its top
    # The rails' M2 screws are tapped through the tube's y walls at x RailX: a groove RailGroove (half width, depth) down
    # each of the spigot's y faces keeps their tips off it; the M2 may stand at most the groove's depth inside the wall
    SpigotW=12.85, SpigotH=50.0, SpigotChamfer=1.0, AxialL=90.0, AxialCbore=(4.5, 5.5), AxialTorque=4.0,
    ClampZ=(101.0, 129.0), ClampL=6.0, ClampTorque=1.35, SaddleRelief=(0.3, 3.0), RailGroove=(2.0, 1.5),
    # base: two 1/2 x 3/4 in 1018 bars standing on edge (12.7 in x, 19.05 in y) outside the drive flanges (y 132.19..
    # 175.19), x BasePostX, kept at x <= 248.5 so C's beam riser (x 250..256.5) passes; a 1018 plate 1/4 in across them
    # over the drive pulley (flange top 61.5), x 235.75..253.5 where the belt runs pass (slotted 1.5 mm round each
    # run) and x 235.75..248.5 over the C post, beside the riser
    # CHANGED (v4): posts to z 53.5 (v3 62.5): the base bar sits 1.0 over the 30T drive's flanges (z 52.5)
    BasePostY=((110.83, 129.88), (177.5, 196.55)), BasePostX=(235.8, 248.5), BasePostZ1=53.5, BaseBarT=6.35,
    BaseBarCY=177.0, SlotMargin=1.5,
    # ADDED (#480, #461's requote): the slots' +x margin, so the slot's corner keeps SendCutSend's 1.905 web (.250) to
    # the bar's outline step at x 248.5 (1.5 left 1.88)
    SlotMarginX1=1.25,
    # guides. CHANGED (v3): HIWIN MGN7 rail and two MGN7H blocks per carriage (catalog G99TE24-2410 p. 88, read
    # 2026-11-28): H 8, H1 1.5, W 17, B 12, C 13, L1 21.8, L 30.8, rail WR 7 x HR 4.8 (M2 at pitch 15), C 1.37 kN,
    # C0 1.96 kN, MR 7.64, MP 4.80, MY 4.80 N.m, block 0.015 kg; radial stiffness 63 N/um at preload Z0 (p. 81, table
    # 2-4-7). MGN9 (W 20) does not fit: its block's -x corner would come 1 mm off D's (and C's) tube only at x >= 236.9,
    # 16.6 mm short of SlideX. CHANGED (#460, storage lead 2026-12-08): RailX 245 -> 243 centres the 17 mm block on
    # the belt (x 234.5..251.5, inside RigidX 253.5), so both screw columns (x 237 and 249) clear the belt groove
    # (x 239.9..246.1) by 1.7; at 245 the -x column's hole cut the groove over the plate's whole height
    RailX=243.0, RailWR=7.0, RailHR=4.8, BlkH=8.0, BlkH1=1.5, BlkW=17.0, BlkL=30.8, BlkL1=21.8, BlkN=2, BlkGap=1.0,
    BlkC0=1960.0, BlkMR=7640.0, BlkMP=4800.0, BlkMY=4800.0, BlkG=15.0, BlkK=63000.0,
    BlkScrew="M2", BlkScrewAs=2.07,  # M2 x 0.4 stress area (ISO 898-1), mm^2
    # ADDED (#427, storage lead 2026-12-08); CHANGED (#460): each block is held by its four M2, both columns (x 237 and
    # 249, 13 apart in z); with the +x column alone (#427) the joint failed S2 and opened at S3. The joint is checked in
    # the structure section (BlkScrewCheck). BlkScrewDepth: the block's M2 thread depth, HIWIN M x l = M2 x 2.5 for the
    # MGN7H (ASSUMED: catalog value not re-read). The block's steel at Mat StYield (ASSUMED, its grade is not in the
    # catalog). CHANGED (storage lead 2026-12-08): the carriages are printed PET-CF (#409; machined 6061 is the
    # fallback), so the screw heads bear on a steel clamp bar (BlkClamp, 15-86), one per screw column of each block
    # across its two screws, and the bar bears on the print over its whole area. Each bar lies in a pocket in the
    # plate's outer face: the +x one open to the plate's +x end, T + Seat deep, so the bar's top sits 1.0 under the
    # face (the M2 heads, 2.0 tall, stand 1.0 proud of it; the nearest fixed part over the travel is 4.4 from the face)
    # and the M2 x 6 (BlkScrewL) engages 2.24 of the 2.5 thread and stops 0.26 short of the hole's floor. CHANGED
    # (#460): the -x one is open to the plate's -x end under the web's root (its screws are driven through the web's
    # access holes, ScrewAccessR), in the boss (PlateBoss): T + SeatN deep, so its floor stays 1.06 over the belt
    # groove's floor, and its M2 x 8 (BlkScrewLN) engages 2.24 too. BlkClamp: T 0.075 in mild steel (14 ga, ASSUMED
    # stock, confirm at the requote), W across x, L along z centred on the block. CHANGED (#460 review): the bar has no
    # holes: two notches (2.4 wide, round-ended on the screw's axis) open on its -x edge, Edge from that edge to the
    # screws' axis; one part for both columns, notches toward -x in both. The +x pocket's closed end stands PocketWall
    # past the belt groove's +x wall (a deeper pocket there would open into the groove: the +x face may not rise, the
    # tower keep-in stops at 1.03 over it) and the +x bar rests on it, so its notches meet the screws; the -x bar rests
    # on its pocket's closed end (+x) the same way. HeadStep: the +x pocket's top Seat layer reaches this far past the
    # deep part toward -x, so the M2 head (3.8) clears it. Gap: the pocket's clearance round the bar (ClosedGap at the
    # closed end) and each end in z. Lead: the -x pocket runs on as a relief channel this far past the plate's -x end,
    # through the web's root, so the -x bar slides in clear of it (the slide-in check, gated at SlideMin, the printed
    # PET-CF tolerance; storage lead 2026-12-08) PlateEndOver: the plate's square -x end stands this far past the block's -x edge, inside the tube's web slot
    # (P TubeSlotW; the Checks print its gap); 0, because the cartridge housing's +x face stands 1.05 off it at the
    # lowest pads.
    # BlkScrewTorque 0.12 N.m (ASSUMED): a printed joint keeps the preload low (the print's bearing under the bar at
    # Mat PrintBearing, its creep at Mat PrintCreepLoss) and needs only to stay closed at S1 and S3 (BlkScrewCheck)
    BlkScrewDepth=2.5, BlkScrewL=6.0, BlkScrewLN=8.0, BlkScrewTorque=0.12,
    BlkClamp=dict(T=1.905, W=6.3, Edge=1.8, L=21.0, Gap=0.5, ClosedGap=0.1, PocketWall=1.0, HeadStep=0.2, Seat=1.0,
                  SeatN=0.59, Lead=8.0, SlideMin=0.3), PlateEndOver=0.0,
    # ADDED (#460): the plate's -x part, from its -x end to X1, stands T proud of its outer face (one 1/4 in plate with
    # the +x part milled to 3/16 in; printed as drawn). It keeps the web's plane (set by the plate's 3/16 in mid-plane,
    # CartGeom Theta) and the +x part inside the cartridge tower's keep-in and off the sensor cable route
    PlateBoss=dict(T=1.59, X1=244.5),
    # ADDED (#460): the height of the rail's mid-plane under the block's top face (BlkH - RailHR / 2, the RailPt the
    # roll check uses): a lateral force on the block acts there and tips the block about an edge of the joint
    BlkLatH=5.6,
    BlkB=12.0, BlkC=13.0,             # MGN7H mounting holes: B across the width, C along the length (p. 88)
    ScrewAccessR=2.25,
    # carriage: 6061 plate 3/16 in (CHANGED, #460: 1/4 in over its -x part, PlateBoss) on the blocks and a 6061 web
    # 3/8 in from the plate through the tube's slot into
    # the bore under the pad. CHANGED (v3): PlateH 58.8 -> 62.6 for two MGN7H blocks (30.8 + 1 + 30.8). The belt run
    # passes through a slot in the plate (2.06 mm of plate in front of the belt, 1.32 behind it); each belt end is held
    # in that slot by its teeth against a toothed slot wall and a tapered wedge driven from the plate's end face with
    # one M2 (ASSUMED, not drawn), so nothing sits above or below the plate (ClampH 0): caps there made the carriage
    # 1.7 mm too tall for the travel between the base plate and the idler head
    PlateT=4.76, PlateH=62.6, ClampH=0.0, ClampX=(239.5, 246.5),
    # CHANGED (#439, storage lead 2026-12-08): the slot and wedges above could not be made (a 1.38 slot 62.6 deep, #451);
    # the belt ends now mesh with a printed rack in a groove of the plate's inner face (CartGroove). ClampX is unused
    # CHANGED (#439, review): the rack and its recess at the belt's width (CHANGED, #460: the block screws stand 1.7
    # clear of the groove since RailX 243),
    # and the end walls RackEnd long: each is a lip RackEnd x the rack's backing that bridges the recess's width
    GrooveW=6.2, GrooveLift=0.1, RackEnd=6.0,
    WebT=9.525, WebAimX=245.0, WebFar=-48.0, PadR=54.0, PadT=4.76,
    # CHANGED (#497, storage lead's ruling (c)): each pad is two laser layers, PadLayerT (lower .063, upper .125: 4.76
    # in the model, 4.78 nominal): the lower screwed to the web by socket heads in the upper's windows (LA PadHeadWin),
    # the upper held to the lower by PadHoldL socket heads from under the lower into its SendCutSend taps at PadHoldP
    # (deg from the web direction, r); the D riser is the same two parts, held to each other at PadHoldQ, its screws'
    # heads in windows of D's own upper (15-119). P and Q are mirror images about the web line and D's frame is C's
    # mirrored, so C's lower layer, D's and the riser's are one part (15-46), and C's and the riser's uppers another
    # (15-118), each with three holes. Location holes PadFineClear (ISO 273 fine), so the notches of the four D layers
    # stay aligned (MagChecks)
    PadLayerT=(1.585, 3.175), PadHoldP=((30.0, 30.0), (150.0, 30.0), (-90.0, 30.0)),
    PadHoldQ=((-30.0, 30.0), (-150.0, 30.0), (90.0, 30.0)), PadHoldL=4.0, PadFineClear=3.2,
    # ADDED (#478, owner 2026-12-08, #475 design A2): four comb notches in each pad, open at the rim, for the ledges of
    # the lift-out tube magazines (printed into the C and D tubes' feet, #475): at +-60 and +-120 deg from the column's
    # own web direction (0 = toward the web slot), PadNotchW wide (ledge 10 + 2 x (MinGap 1.0 + key play 1.0)), from
    # r PadNotchR0 out through the rim (r 54), every corner r PadNotchCr. Harmless with today's tubes; the ledges and
    # their checks come with #475
    PadNotchA=(60.0, 120.0, -60.0, -120.0), PadNotchW=14.0, PadNotchR0=42.0, PadNotchCr=1.0,
    # CHANGED (v3, interface revision): the tubes get two flats each, ground along their full height (ASSUMED done by
    # the tube's supplier or in the lab): one at x = SlideX on the +x side (the box's slide), and one facing the spine,
    # 1.0 mm inside the r the blocks' -x corners reach, so they keep MinGap; each leaves >= 1.5 mm of the 2 mm wall.
    # CHANGED (#460): the flat facing the spine is cut only where a block's -x corner lies outside the tube's web slot
    # (with MinGap); since RailX 243 both corners lie inside it, so the tubes have only the SlideX flat. TubeKeep (the
    # slanted plate end) is gone: the plate's square -x end lies in the slot too
    TubeFlatGap=1.0, TubeMinWall=1.5,
    WebChS0=40.0, WebChStep=0.25,     # ADDED (#460): where WebChannelSections slices the web root, and how often
    BeltPreload=25.0,       # CHANGED (v3, #282 review) from 10 N: at 10 N the run carrying C (15.6 N full) went slack
    # PE (ADR-0009): the spine gets its own home-run lead to the gantry's ground bar, tapped M5 in its -x face (#416),
    # off every moving part. CHANGED (#458): z 262 (290 before), under the StorageTie's +x bracket (TieJoint P, from z 270)
    PeLugH=5.0, PeLugR=4.75, PeZ=262.0,   # M5 ring lug OD 9.5 ASSUMED, on the spine's -x face under the bracket
)

# ---- CHANGED, new (lane cart-fixed): materials for the structural checks (v2 brief)
Mat = dict(
    PetgE=2000.0, PetgESus=1000.0, PetgAllowSus=15.0, PetgAllow=30.0,    # brief: E short/sustained (ASSUMED), allowables
    # ADDED (#473, storage lead 2026-12-08: the soles are MIC-6 cast plate, a fly-cut the fallback): MIC-6's tensile
    # yield, 15 ksi, from sendcutsend.com/materials/mic-6-cast-aluminum (read 2026-12-08): every sole check uses it
    SoleYield=103.4,
    AlE=69000.0, AlG=26000.0, AlYield=276.0,                             # brief: 6061-T6; G 26 GPa ASSUMED
    StE=200000.0, StG=80000.0, StYield=370.0,                            # brief: E; G and 1018 CD yield ASSUMED
    ShaftYield=350.0, BoltYield=640.0,                                   # 5 mm idler shaft, 8.8 bolts: ASSUMED
    # ADDED (#481 review): the rail screws are bought as class 12.9 alloy socket heads (McMaster 91290A013 M2 x 6,
    # 91290A113 M3 x 8, pages read 2026-12-09: "Class 12.9", ISO 4762), not the 304 kits: ISO 898-1 12.9 yield
    # Rp0.2 1080 MPa nominal (the same nominal basis as BoltYield's 640 for 8.8); RailScrewChecks uses it
    RailBoltYield=1080.0,
    # ADDED (#410): the 8 mm common shafts were 303 stainless (McMaster 4143N18), yield about 240 MPa annealed
    # (typical handbook value, ASSUMED: McMaster's page gives none)
    # CHANGED (#501): Misumi SSFR 304, not hardened: 172 MPa (25,000 psi), the yield McMaster lists for its ASTM A276
    # annealed 304 rod 1272T38 (read 2026-12-09; "not guaranteed, for comparison"), the lowest of the sources at hand:
    # the A276 Table 2 minimum (30 ksi as remembered) was not read, and Misumi's page gives none
    CommonShaftYield=172.0,
    YieldSF=1.5,            # short-term allowable of a metal part = yield / 1.5 (ASSUMED, the brief gives PETG only)
    # ADDED (#436, #443): the spigot joints. Mu: dry steel and aluminum faces (ASSUMED); TorqueK: T = K F d, from 0.15
    # (threads with medium threadlocker, ASSUMED: no data sheet read) to 0.20 (dry, ASSUMED), so the preload is checked
    # at its highest (K 0.15) against the thread and at its lowest (K 0.20) for the clamp and the friction; thread strip:
    # the internal thread's shear area pi d Le / 2 at 0.58 x yield of the tapped part; StripSF: preload at most
    # strip / 1.3 (storage lead); LeadIn: one pitch at a screw's tip carries no load (ASSUMED); A36 yield 250 (ASSUMED,
    # the base bar); TowerAccel: the towers' firmware acceleration, 50 mm/s^2 (CLAUDE.md, Configuration.h, #393)
    # ADDED (#497, storage lead 2026-12-09): the scale method's +-10 % on a set torque (#497's rows take it)
    Mu=0.15, TorqueK=(0.15, 0.20), ScaleTol=0.10, StripSF=1.3, LeadIn={"M2": 0.4, "M2.5": 0.45, "M3": 0.5, "M4": 0.7, "M5": 0.8}, A36Yield=250.0, TowerAccel=50.0,
    AlRho=2.70e-3, StRho=7.85e-3,                                        # g/mm^3
    CartN=0.31, NCart=SI.Counts["CartMax"], StallN=110.0, HandN=20.0,    # brief: S1 cartridge weight, S2, S3
    S1Max=0.05, S3Max=0.5,
    BlkSF=1.5,              # least static safety factor of a guide block under S2 (HIWIN fs, ASSUMED level)
    # ADDED (#427, storage lead 2026-12-08): printed PET-CF under a clamp, bearing limits (short-term, sustained) in MPa,
    # and the share of a screw's preload a printed joint loses to creep; all ASSUMED (no data sheet read)
    PrintBearing=(30.0, 15.0), PrintCreepLoss=0.5,
)

# Paul Tol bright and muted
TolBlue, TolCyan, TolGreen, TolYellow = (0x44, 0x77, 0xAA), (0x66, 0xCC, 0xEE), (0x22, 0x88, 0x33), (0xCC, 0xBB, 0x44)
TolRed, TolPurple, TolGrey = (0xEE, 0x66, 0x77), (0xAA, 0x33, 0x77), (0xBB, 0xBB, 0xBB)
Dark = (0x33, 0x33, 0x33)


class Item:
    """One solid. Role: printed, bought, steel, belt or ref. Mover: None for fixed parts, else the column key."""

    def __init__(self, name, group, shape, role, color, mover=None, partKey=None):
        self.Name, self.Group, self.Shape, self.Role = name, group, shape, role
        self.Color, self.Mover, self.PartKey = color, mover, partKey


def Cyl(r, z0, z1, x, y):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def CylY(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def CylX(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def RingY(ri, ro, y0, y1, x, z):
    s = CylY(ro, y0, y1, x, z)
    return s.cut(CylY(ri, y0 - 1, y1 + 1, x, z)) if ri > 0 else s


def TowerOf(key):
    return "lib" if key in ("A", "B", "AB") else "cart"     # CHANGED (lane lib-alt): loop AB


def IdlerZ(key):
    return P["IdlerZ"][TowerOf(key)]


def ClampDrop(key):
    """CHANGED, new (lane cart-d): the clamp drop is set per column."""
    return P["ClampDrop"][key]


def CheekZ(key):
    """Idler bracket bottom and top: the slider slot (slider plus take-up each way) and a bar under and over it."""
    z = IdlerZ(key)
    if TowerOf(key) == "lib":
        # CHANGED (v4): the library cheeks run from 7.5 under the M5 axle (bore 2.5 and a 5 mm web) to the head plate
        # CHANGED (#439): at the lowest take-up setting, IdlerTakeUp under the head plate
        # CHANGED (#473): 11.0 under the axle (was 10.0): the 625 seat's ligament 3.0, was 2.0 (LigamentChecks)
        return z - LA["CheekBelowAxle"], LA["HeadZ0"] - LA["IdlerTakeUp"]
    half = P["SliderH"] / 2 + P["TakeUp"]
    return z - half - P["CheekBar"][0], z + half + P["CheekBar"][1]


def Bar(p0, p1, w, z0, z1):
    """A box of width w from plan point p0 to p1 (both ends square)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    b = Part.makeBox(length, w, z1 - z0, V(0, -w / 2, z0))
    b.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(math.atan2(dy, dx)))
    b.translate(V(p0[0], p0[1], 0))
    return b


# ---------------------------------------------------------------------------------------------------- layout
def Layout():
    parts, c = Sto["Build"](MaskP)
    bare = max(parts[n].BoundBox.ZMax for n in ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1",
                                                 "EarMagnet2", "EarMagnet3") if n in parts)
    d = Sto["Layout"](c, bare)
    g = dict(d=d)
    g["Col"] = {"A": d["L2"], "B": d["L1"], "C": d["C"], "D": d["D"]}
    g["LibP"] = d["BarePitch"]
    g["CartP"] = d["CartPitch"]
    g["Combo"] = d["ComboPitch"]
    g["PulleyPD"] = P["PulleyTeeth"] * 2.0 / math.pi
    g["R"] = g["PulleyPD"] / 2
    g["BeltR0"] = P["PulleyOD"] / 2                   # belt back on the tooth tips (teeth not modelled)
    g["BeltR1"] = g["BeltR0"] + P["BeltT"]
    g["LibK"] = 2 * P["S0"] - P["NLib"] * g["LibP"]   # L-E: PA + PB = K
    g["LibPMin"] = P["S0"] - P["NLib"] * g["LibP"]
    g["LibPMax"] = P["S0"]
    g["CPMin"] = P["CPick"] - P["NCart"] * g["CartP"]
    g["CPMax"] = P["CPick"] - g["CartP"]
    g["DPMax"] = P["DEject"] - g["CartP"] - P["DLandGap"]
    g["DLandTop"] = P["DEject"] - P["DLandGap"]       # CHANGED, new: plate face of a cartridge landed on D at its highest
    # CHANGED, new: bottom of the grown head envelope at a library pick and at a C pick (both overlap D in plan)
    g["HeadBotLib"] = P["S0"] - g["LibP"] + g["Combo"] + SL["HeadLowZ0"] - P["HeadMargin"]
    g["HeadBotC"] = P["CPick"] + SL["HeadLowZ0"] - P["HeadMargin"]
    g["CartK"] = g["CPMin"] + g["DPMax"]              # C full and D empty
    g["LibFace"] = P["S0"] - g["LibP"] + g["Combo"]   # L-E LibFace: pick and place
    g["FlangeTopDrive"] = P["ShaftZ"] + P["FlangeOD"] / 2
    # CHANGED (v4): the library's top idler is a 20T (flange r LA IdPul FlangeR); its loop runs from the 30T's pitch circle
    # to the 20T's, each run tilted by the radii's difference over the centre distance
    g["FlangeBotIdler"] = {t: z - LA["IdPul"]["FlangeR"] for t, z in P["IdlerZ"].items()}
    g["IdPD"] = 20 * 2.0 / math.pi
    zt = P["IdlerZ"]["lib"]
    g["LibTilt"] = math.atan2(g["R"] - g["IdPD"] / 2, zt - P["ShaftZ"])
    g["LoopLen"] = {"lib": 2 * math.hypot(zt - P["ShaftZ"], g["R"] - g["IdPD"] / 2) + math.pi * (g["R"] + g["IdPD"] / 2)}
    return g


def PadRange(g, key):
    if key in ("A", "B"):
        return g["LibPMin"], g["LibPMax"]
    if key == "C":
        return g["CPMin"], g["CPMax"]
    return g["CartK"] - g["CPMax"], g["DPMax"]


def Pads(g, tower, t):
    """Pad tops of both columns of a tower; t in 0..1 runs the first column from its low to its high end."""
    if tower == "lib":
        pa = g["LibPMin"] + t * (g["LibPMax"] - g["LibPMin"])
        return {"A": pa, "B": g["LibK"] - pa}
    pc = g["CPMin"] + t * (g["CPMax"] - g["CPMin"])
    return {"C": pc, "D": g["CartK"] - pc}


def LoopX(key):
    return P["LibShaftX"] if key in ("A", "B", "AB") else P["CartShaftX"]   # CHANGED (lane lib-alt): loop AB


# ---------------------------------------------------------------------------------------------------- worm stage
WormFrames = {}     # ADDED (#441): each stage's placement and its hold-down, joint and bearing positions (for checks)
StudLen = [0.0]     # ADDED (#441): the studs' cut length, set by the worm stage checks for the BoM
# ADDED (#501, owner goal 2026-12-09: pure assembly, no cutting): the four shafts are bought to length from Misumi as
# 304 stainless rotary shafts, not hardened (the wheels' 2 mm roll-pin holes are still co-drilled through hub and
# shaft), g6, with their set-screw flats machined (SSFR: L in whole mm; FC/G one flat, from the left end; SFC/SG a
# second flat AG degrees round from the first, at least 2 past it). ShaftFlats() derives each code from the model;
# ShaftMisumi holds them for the BoM: item name -> (code, length, [(flat from, flat to, what)])
ShaftMisumi = {}
# Codes Misumi's configurator confirmed with a price, read 2026-12-09 in the owner's browser (code -> unit price at
# 1-9, ship date). A code the model derives that is not here is "check at order" in the purchase BoM
ShaftMisumiRead = {"SSFR8-101-FC43-G39": (24.38, "Dec 17, 2026"), "SSFR8-58-FC40-G18": (21.13, "Dec 17, 2026"),
                   "SSFR6-70-FC17-G36-AG180-SFC62-SG8": (26.99, "Dec 15, 2026"),
                   "SSFR6-68-FC17-G34-AG180-SFC60-SG8": (26.99, "Dec 15, 2026")}
# the set-screw parts on each shaft and the end FC is measured from (the end at the smaller coordinate: the wheel end
# of the common shafts, the left 626 end of the worm shafts); a flat keeps FlatClear off every bearing, the wheel and
# its roll pin, and covers the whole hub it serves (the set screw's place along it is not read: VXB lists none)
# CHANGED (#501, review): the pulley's flat fills the whole free stretch between its bearings (FlatFree, at most
# FlatMaxG), since VXB lists neither the hub's length nor the screws' place; the worm (McMaster, its screw in a known
# 32 length) and the coupler hub (its bore, P CouplerLTB) take their span widened up to 2 each way
ShaftFlatPlan = [("LibCommonShaft", [("PulleyDriveAB", "FlangeHubDriveAB", "the drive pulley", "free")]),
                 ("CartCommonShaft", [("PulleyDriveCD", "FlangeHubDriveCD", "the drive pulley", "free")]),
                 ("LibWormShaft", [("LibWorm", None, "the worm", 2), ("LibCoupler", None, "the coupler's 6 mm hub", 2)]),
                 ("CartWormShaft", [("CartWorm", None, "the worm", 2), ("CartCoupler", None, "the coupler's 6 mm hub",
                                                                            2)])]
FlatMaxG = 40
# ADDED (#501, storage lead): each hub's set screw(s), for the check that a screw lands wholly on its flat: (centre
# rule, screw diameter). The worm 57545K633's M4 sits about 5.3 from one end (scaled from McMaster's drawing, read
# 2026-12-09; the worm goes on either way round); the 6133N11 hub's 8-32 at P CouplerSL from its outer end (Lovejoy's
# L035 figure); the VXB pulley's screws are unread, so anywhere in the modelled hub, M4 ASSUMED. FlatPosTol: Misumi's flat
# position tolerance, ASSUMED (not read); the shaft's end play (2 x P EndPlayEach + 0.1, its upper limit 0.3) is added
SetScrew = {"worm": ("ends", 5.3, 4.0), "coupler": ("body", None, P["CouplerScrewD"]), "pulley": ("hub", None, 4.0)}
FlatPosTol = 0.3
# Misumi's set-screw flat depth is not read: the strength row takes the flat FlatDepth deep and the section as a round
# of the remaining across-flat size (ASSUMED, conservative); the roll-pin hole a stress factor PinKt on the gross
# section (as #441, ASSUMED); bending from the belt's S2 pull on the pulley (both runs, LibRunS2 each), the shaft
# continuous over its bearings as simple supports (no bearing moment)
FlatDepth, PinKt = 1.0, 3.0
FlatClear = 1.0


def HousingTrimY():
    """ADDED (#497, storage lead 2026-12-09): the library worm housing's +y face: plate A's outer face less an M3 button
    head (FastData Bhcs k) and MinGap, rounded down to 0.1 (159.4; 160.0 before)."""
    return math.floor((LibCarriageY("A")["plateOut"] - FastData["M3"]["Bhcs"][1] - P["MinGap"]) * 10.0) / 10.0


def WormStage(g, tower):
    """Housing halves, worm, wheel, bearings, coupler and motor, built in the local frame (u, v, z) and placed."""
    u0, u1 = P["Hu"]
    v0, v1 = P["Hv"] if tower == "lib" else PC["Hv"]       # CHANGED (lane cart-fixed): its own width for the cart
    ribU = P["RibU"]
    if tower == "cart":
        # CHANGED (v3): the cartridge housing's motor end is 1.7 shorter (ends at y 211.0, off the library beam band);
        # the rib and its 626 move 1.7 toward the worm with it (1.3 off the worm's end), so the coupler keeps 2.0 to it
        u1 = PC["Hu1"]
        ribU = (P["RibU"][0] - (P["Hu"][1] - u1), P["RibU"][1] - (P["Hu"][1] - u1))
    z0, z1 = P["Hz"]
    zs, zw = P["ShaftZ"], P["ShaftZ"] + P["CentreDist"]
    # housing: outer block less the cavity, with bearing bores
    outer = Box(u0, u1, v0, v1, z0, z1)
    cav = Box(u0 + P["HLeftWall"], u1 - P["HMotorWall"], v0 + P["HWallV"], v1 - P["HWallV"], z0 + P["HFloor"],
              z1 - P["HRoof"])
    h = outer.cut(cav)
    rib = Box(ribU[0], ribU[1], v0 + P["HWallV"], v1 - P["HWallV"], P["RibZ0"], z1 - P["HRoof"])
    h = h.fuse(rib)
    b626, b608 = P["B626"], P["B608"]
    # CHANGED (#441): the left 626 seat is blind from the cavity, with a Lip626 lip outboard; the rib's 626 sits
    # against a Lip626 shoulder on the rib's +u side; both lip holes 2 x LipR626
    lp = P["Lip626"]
    h = h.cut(CylX(b626[1] / 2, u0 + lp, u0 + P["HLeftWall"] + 1, 0, zw))          # left 626 seat
    h = h.cut(CylX(P["LipR626"], u0 - 1, u0 + lp + 0.01, 0, zw))                     # its lip hole
    h = h.cut(CylX(b626[1] / 2, ribU[0] - 1, ribU[1] - lp, 0, zw))         # rib 626 seat
    h = h.cut(CylX(P["LipR626"], ribU[1] - lp - 0.01, ribU[1] + 1, 0, zw))       # the shoulder's hole
    h = h.cut(CylY(b608[1] / 2, v0 - 1, v1 + 1, 0, zs))                             # both 608 bores
    h = h.cut(CylX(P["MotorPilotD"] / 2 + 0.1, u1 - P["HMotorWall"] - 1, u1 + 1, 0, zw))
    hs = P["MotorHoleSpacing"] / 2
    for dv in (-hs, hs):
        for dz in (-hs, hs):
            h = h.cut(CylX(1.7, u1 - P["HMotorWall"] - 1, u1 + 1, dv, zw + dz))
    # ADDED (#441): the wheel pin's access hole through the left wall, on the pin's axis
    hubL = P["WheelHubL"] - P["WheelHubFace"]
    pinV = P["WheelFace"] / 2 + hubL / 2
    h = h.cut(CylX(P["PinAccessR"], u0 - 1, u0 + P["HLeftWall"] + 1, pinV, zs))
    # ADDED (#441): the hold-down screws from above through the floor's corners (into M3 tapped in the sole), and the
    # split joint: 2 studs through both halves into the sole, their nuts on steps in the top corners
    fi_ = P["HoldFloorIn"]
    holdUV = [(u, v) for u in (u0 + P["HLeftWall"] + fi_, u1 - P["HMotorWall"] - fi_)
              for v in (v0 + P["HWallV"] + fi_, v1 - P["HWallV"] - fi_)]
    zf_ = z0 + P["HFloor"]
    for (u, v) in holdUV:
        h = h.cut(Cyl(P["JointClearR"], SoleT - 0.01, zf_ + 0.01, u, v))
        h = h.cut(Cyl(P["HoldPocketR"], zf_ - P["HoldPocketD"], zf_ + 0.01, u, v))
    lj = P["LeftJointIn"]
    # CHANGED (review): no joint insert in the rib (it came 1.25 to 1.75 from the 626 seat); at the motor end the
    # motor's 4 screws join the split motor wall's halves
    jointUV = [(u0 + lj, v0 + lj), (u0 + lj, v1 - P["LeftJointInV1Cart" if tower == "cart" else "LeftJointInV1"])]
    for (u, v) in jointUV:
        h = h.cut(Cyl(P["JointClearR"], SoleT - 0.01, z1 + 1, u, v))
    sw_, sd_ = P["StepW"], P["StepD"]
    h = h.cut(Box(u0 - 1, u0 + sw_, v0 - 1, v0 + sw_, z1 - sd_, z1 + 1))
    h = h.cut(Box(u0 - 1, u0 + sw_, v1 - sw_, v1 + 1, z1 - sd_, z1 + 1))
    h = h.removeSplitter()
    # CHANGED (#441, review #451 item 6): the motor wall splits at the worm axis with the rest of the housing (it was
    # whole in the lower half), so the motor's pilot sits in two half-bores and its 4 screws join the wall's halves.
    # Then the motor lifts out with the worm once the upper half is off (the library motor has 0.5 of +x room to the
    # cartridge housing, short of the 10 it needs to leave the coupler), and the lower half tops out at the split, so
    # it lifts off its carriers under the cartridge tubes and TubeD
    lowerKeep = Box(u0 - 1, u1 + 1, v0 - 1, v1 + 1, z0 - 1, P["SplitZ"])
    # CHANGED (#442): the lower half stands on the sole, so its bottom SoleT goes (the cavity floor keeps HFloor - SoleT)
    lower = h.common(lowerKeep).cut(Box(u0 - 1, u1 + 1, v0 - 1, v1 + 1, z0 - 1, SoleT)).removeSplitter()
    upper = h.cut(lowerKeep).removeSplitter()
    items = [("HousingLower", lower, "printed", TolYellow, "WormHousingLower"),
             ("HousingUpper", upper, "printed", TolYellow, "WormHousingUpper")]
    # wheel (teeth band centred on the worm, hub toward +v) and its roll pin hole
    # CHANGED (#441): the hub faced WheelHubFace shorter; the pin at its middle (pinV above)
    wheel = RingY(P["WheelBore"] / 2, P["WheelOD"] / 2, -P["WheelFace"] / 2, P["WheelFace"] / 2, 0, zs).fuse(
        RingY(P["WheelBore"] / 2, P["WheelHubD"] / 2, P["WheelFace"] / 2, P["WheelFace"] / 2 + hubL, 0, zs))
    pin = CylX(P["RollPinD"] / 2, -P["RollPinL"] / 2, P["RollPinL"] / 2, pinV, zs)
    wheel = wheel.cut(pin).removeSplitter()
    items += [("Wheel", wheel, "bought", TolBlue, None), ("RollPin", pin, "bought", Dark, None)]
    # worm on its shaft, two 626, coupler, motor
    worm = CylX(P["WormOD"] / 2, -P["WormL"] / 2, P["WormL"] / 2, 0, zw).cut(
        CylX(P["WormBore"] / 2, -P["WormL"] / 2 - 1, P["WormL"] / 2 + 1, 0, zw))
    cpl0 = u1 - P["HMotorWall"] - 1.0 - P["CouplerL"]
    # CHANGED (#441): the worm shaft starts at the left 626's outboard face; the 626s sit flush with the left wall's
    # cavity face and against the rib's shoulder
    uL626 = u0 + P["HLeftWall"] - b626[2]
    uR626 = ribU[1] - P["Lip626"] - b626[2]
    # CHANGED (#501): bought to a whole mm (Misumi SSFR), so it ends in the coupler hub's bore between the set screw's
    # far edge and the jaws (P CouplerSL, CouplerScrewD, CouplerLTB), rounded to the nearest mm (was to the coupler's
    # middle, cut at assembly: 74.0 and 72.3)
    winH = (P["CouplerSL"] + P["CouplerScrewD"] / 2 + P["CouplerLTB"]) / 2
    wshaft = CylX(P["WormBore"] / 2, uL626, uL626 + round(cpl0 + winH - uL626), 0, zw)
    items += [("Worm", worm, "bought", Dark, None), ("WormShaft", wshaft, "bought", TolGrey, None)]
    # ADDED (#441): the worm spacers, from the worm's ends to the 626s' inner rings, EndPlayEach short
    ri6, ro6 = P["Spacer626"]
    ep = P["EndPlayEach"]
    items.append(("WormSpacerLeft", CylX(ro6, uL626 + b626[2] + ep, -P["WormL"] / 2, 0, zw).cut(
        CylX(ri6, uL626, 0, 0, zw)), "printed", TolGreen, "WormSpacerLeft"))
    items.append(("WormSpacerRib", CylX(ro6, P["WormL"] / 2, uR626 - ep, 0, zw).cut(
        CylX(ri6, 0, uR626, 0, zw)), "printed", TolGreen, "WormSpacerRib"))
    for nm, ua in (("Bearing626Left", uL626), ("Bearing626Rib", uR626)):
        items.append((nm, CylX(b626[1] / 2, ua, ua + b626[2], 0, zw).cut(CylX(b626[0] / 2, ua - 1, ua + b626[2] + 1,
                                                                                0, zw)), "bought", TolGrey, None))
    cpl = CylX(P["CouplerD"] / 2, cpl0, cpl0 + P["CouplerL"], 0, zw).cut(
        CylX(P["WormBore"] / 2, cpl0 - 1, cpl0 + P["CouplerL"] / 2, 0, zw)).cut(
        CylX(P["MotorShaftD"] / 2, cpl0 + P["CouplerL"] / 2, cpl0 + P["CouplerL"] + 1, 0, zw))
    items.append(("Coupler", cpl, "bought", TolGrey, None))
    ms = P["MotorSide"] / 2
    motor = Box(u1, u1 + P["MotorL"], -ms, ms, zw - ms, zw + ms).fuse(
        CylX(P["MotorPilotD"] / 2, u1 - P["MotorPilotH"], u1, 0, zw)).fuse(
        CylX(P["MotorShaftD"] / 2, u1 - P["MotorShaftL"], u1 - P["MotorPilotH"], 0, zw))
    items.append(("Motor17HS08", motor, "bought", Dark, None))
    # CHANGED (#441): each 608 stands out of its carrier's cavity face by lip8. CHANGED (#481): an F608 whose flange
    # (P F608Flange) is that part, on the cavity face (the low bearing's flange at its +v end, the high one's at -v)
    lip8 = b608[2] - P["SeatDepth608"]
    b8 = (v0 + lip8, v1 - lip8 - b608[2])
    fOD, fT = P["F608Flange"]
    for nm, va, fa in (("Bearing608WallLow", b8[0], b8[0] + b608[2] - fT), ("Bearing608WallHigh", b8[1], b8[1])):
        brg_ = RingY(b608[0] / 2, b608[1] / 2, va, va + b608[2], 0, zs).fuse(
            RingY(b608[0] / 2, fOD / 2, fa, fa + fT, 0, zs)).removeSplitter()
        items.append((nm, brg_, "bought", TolGrey, None))
    # ADDED (#441): the drive spacers, from the wheel's face and its hub's end to the 608s' inner rings
    ri8, ro8 = P["Spacer608"]
    items.append(("DriveSpacerFace", RingY(ri8, ro8, b8[0] + b608[2] + ep, -P["WheelFace"] / 2, 0, zs), "printed",
                  TolGreen, "DriveSpacerFace"))
    items.append(("DriveSpacerHub", RingY(ri8, ro8, P["WheelFace"] / 2 + hubL, b8[1] - ep, 0, zs), "printed",
                  TolGreen, "DriveSpacerHub"))
    # place: rotate 180 deg about z for a motor on -x, then move the wheel axis to (shaft x, wheel plane y).
    # CHANGED (lane cart-fixed): the cartridge stage turns +90 deg instead (wheel axis along x, motor toward +y) and
    # its wheel plane sits at x = PC["WheelX"] on the loop centre y; sx, wy are then the wheel's x and the shaft's y
    if tower == "lib":
        sx, wy, sign = P["LibShaftX"], P["LibWheelY"], P["LibMotorSign"]
        ang = 180.0 if sign < 0 else 0.0
    else:
        sx, wy, sign = PC["WheelX"], PC["DriveY"], 1      # CHANGED (v4): the wheel axis at y 144.15 (v3 the loop centre)
        ang = PC["WormRot"]
    if True:
        # ADDED (v3, #282 review): in both stages the drive shaft's two 608s sit in 6061 bearing carriers (7 mm plates in
        # the housing's v walls, from the sole to 4 mm over the bearing, each held to the sole with 2 x M4 (#442; the
        # table before)),
        # so the belt's sustained pull on the drive pulley goes through no PETG (see Creep)
        carrier, cutBoxes = [], []
        fd, fz = PC["CarrierFoot"]
        for va in (v0, v1 - b608[2]):
            # CHANGED (#442): from the sole's top (SoleT), the top unchanged, with its foot inboard
            cw = PC["CarrierW"] / 2
            plate_ = Box(-cw, cw, va, va + b608[2], SoleT, zs + b608[1] / 2 + 4.0)
            fv = (va + b608[2], va + b608[2] + fd) if va == v0 else (va - fd, va)
            foot_ = Box(-cw, cw, fv[0], fv[1], SoleT, fz)
            # CHANGED (#481, teardown C9): a 22 H7 through bore (was #441's blind seat with a 19.6 lip outboard); the
            # F608's flange bears on the cavity face
            seat_ = CylY(b608[1] / 2, va - 1, va + b608[2] + 1, 0, zs)
            cpl_ = plate_.fuse(foot_).removeSplitter().cut(seat_)
            carrier.append(cpl_)
            cutBoxes += [plate_, foot_]
        for n_, cpl_ in enumerate(carrier):
            items.append(("BearingCarrier%d" % (n_ + 1), cpl_, "cut", TolBlue, "BearingCarrier"))
        for n_, it_ in enumerate(items):
            if it_[0] in ("HousingLower", "HousingUpper"):
                cut_ = it_[1]
                for cb_ in cutBoxes:        # CHANGED (#442): the plate and its foot, not the L's bounding box
                    cut_ = cut_.cut(cb_)
                items[n_] = (it_[0], cut_.removeSplitter()) + tuple(it_[2:])
    out = []
    for nm, shp, role, col, pk in items:
        s = shp.copy()
        if ang:
            s.rotate(V(0, 0, 0), V(0, 0, 1), ang)
        s.translate(V(sx, wy, 0))
        if tower == "lib" and nm in ("HousingLower", "HousingUpper"):
            # ADDED (#497, storage lead 2026-12-09): the +y wall trimmed to HousingTrimY (7.0 -> 6.4), so plate A's
            # button heads pass it at MinGap at the lowest pads
            s = s.cut(Box(-1e3, 1e3, HousingTrimY(), 1e3, -1e3, 1e3)).removeSplitter()
        # CHANGED (v2): the cartridge housing is 1.5 mm narrower (PC["Hv"]), so its halves get their own STEP names;
        # with v1's shared names only the library housing was exported
        # CHANGED (#427): the cartridge's 608 carriers are the library's part (15-31, checked identical in Main)
        if pk and tower == "cart" and pk not in ("WormSpacerLeft", "BearingCarrier"):
            pk += "Cart"
        out.append(Item("%s%s" % ("Lib" if tower == "lib" else "Cart", nm), "WormStage" + tower.capitalize(), s,
                        role, col, None, pk))
    WormFrames[tower] = dict(sx=sx, wy=wy, ang=ang, hold=holdUV, joint=jointUV, pinV=pinV, hubL=hubL, b8=b8,
                             uL626=uL626, uR626=uR626, v0=v0, v1=v1, ribU=ribU, u1=u1)
    return out, pin, sx, wy, ang


# ---------------------------------------------------------------------------------------------------- pulleys
def PulleyStack(g, key, z, idler):
    """Pulley (teeth and hub), its two flanges, and a collar (drive) or a spacer (idler) on the plain side."""
    x, yl = LoopX(key), P["LoopY"][key]
    hs = P["HubSide"][key]
    tw, fl = P["PulleyToothW"], P["FlangeT"]
    t0, t1 = yl - tw / 2, yl + tw / 2
    hub = (t0 - P["PulleyHubL"], t0) if hs < 0 else (t1, t1 + P["PulleyHubL"])
    pulley = RingY(P["ShaftD"] / 2, P["PulleyOD"] / 2, t0, t1, x, z).fuse(
        RingY(P["ShaftD"] / 2, P["PulleyHubD"] / 2, hub[0], hub[1], x, z)).removeSplitter()
    hubFace = t0 if hs < 0 else t1
    plainFace = t1 if hs < 0 else t0
    fh = (hubFace - fl, hubFace) if hs < 0 else (hubFace, hubFace + fl)
    fp = (plainFace, plainFace + fl) if hs < 0 else (plainFace - fl, plainFace)
    flHub = RingY(P["PulleyHubD"] / 2 + 0.1, P["FlangeOD"] / 2, fh[0], fh[1], x, z)
    flPlain = RingY(P["ShaftD"] / 2, P["FlangeOD"] / 2, fp[0], fp[1], x, z)
    outer = fp[1] if hs < 0 else fp[0]
    L = P["SpacerL"] if idler else P["CollarL"]
    od = P["SpacerOD"] if idler else P["CollarOD"]
    sp = (outer, outer + L) if hs < 0 else (outer - L, outer)
    if key == "AB" and not idler:
        sp = (P["LibCollarY0"], P["LibCollarY0"] + L)      # CHANGED (v3): beyond the pillow block
    keeper = RingY(P["ShaftD"] / 2, od / 2, sp[0], sp[1], x, z)
    tag = "Idler" if idler else "Drive"
    grp = "Loop" + key
    span = dict(hubEnd=(hub[0] if hs < 0 else hub[1]), plainEnd=(sp[1] if hs < 0 else sp[0]))
    return [Item("Pulley%s%s" % (tag, key), grp, pulley, "bought", TolGrey),
            Item("FlangeHub%s%s" % (tag, key), grp, flHub, "printed", TolGreen, None, "FlangeHubSide"),
            Item("FlangePlain%s%s" % (tag, key), grp, flPlain, "printed", TolGreen, None, "FlangePlainSide"),
            Item(("Spacer" if idler else "Collar") + "%s%s" % (tag, key), grp, keeper,
                 "printed" if idler else "bought", TolGrey, None, "IdlerSpacer" if idler else None)], span


# ---------------------------------------------------------------------------------------------------- library shaft
# CHANGED (v2): v1's IdlerBracket, RodsAndFeet, Carriage, Belt and bias plate builders are removed; no tower uses them.
def ShaftAndBlocks(g, tower, pin, sx, wy, ang):
    """The library's common shaft and its pillow block. Library only since lane cart-fixed (the cartridge shaft is
    in CartFixed)."""
    y0, y1 = P["LibShaftY"]
    shaft = CylY(P["ShaftD"] / 2, y0, y1, sx, P["ShaftZ"])
    pinW = pin.copy()
    if ang:
        pinW.rotate(V(0, 0, 0), V(0, 0, 1), ang)
    pinW.translate(V(sx, wy, 0))
    shaft = shaft.cut(pinW)
    grp = "Shaft" + tower.capitalize()
    items = [Item(("Lib" if tower == "lib" else "Cart") + "CommonShaft", grp, shaft, "bought", TolGrey)]
    b608 = P["B608"]
    # CHANGED (lane lib-alt): the library block stands on the base plate, is 10 thick and centres its 608
    for yb in P["LibShaftBlocks"]:
        t, w = LA["PillowT"], P["ShaftBlockW"] / 2
        z0 = LA["BaseT"]
        b0 = yb + (t - b608[2]) / 2
        # CHANGED (#481, teardown C9): a 22 H7 through bore, reamed (was #436's blind seat from +y with a 19.6 lip
        # hole on -y); the floating 608 slides in it
        # CHANGED (#496): a laser plate (15-113), its seat LA ShaftBoreD (a 21.75 pilot reamed), 4.0 over it; T-slots in its bottom
        # edge for the M4 square nuts (was 15-16, machined, its base tapped M4)
        rB = LA["ShaftBoreD"] / 2
        # CHANGED (#497): v02, CNC with a base flange ShaftGap over the sole (shims under its ends), an x slot at each
        # end for its M4 from above (was #496's T-slots for square nuts and flat heads from below)
        zf = z0 + LA["ShaftGap"]
        zt = zf + LA["ShaftFlangeT"]
        blk = Box(LA["ShaftBodyX0"], sx + w, yb, yb + t, zf, P["ShaftZ"] + rB + 4).cut(
            Box(LA["ShaftBodyX0"] - 1, LA["ShaftScrewN"][0] + FastData["M3"]["Shcs"][0] / 2 + 0.5, yb - 1, yb + t + 1,
                LA["ShaftStep"], P["ShaftZ"] + rB + 5))
        for nm_, (x0_, x1_, y0_, y1_), _ in LA["ShaftTabs"]:
            blk = blk.fuse(Box(x0_, x1_, y0_, y1_, zf, zt))
        fx0, fx1, fy0, fy1, fT = LA["ShaftFoot"]           # ADDED (#497 review): the pad's foot
        blk = blk.fuse(Box(fx0, fx1, fy0, fy1, zf, zf + fT))
        blk = blk.cut(CylY(rB, yb - 1, yb + t + 1, sx, P["ShaftZ"]))
        for nm_, _, (xs_, ys_) in LA["ShaftTabs"]:
            cl = FastData["M4"]["Clear"] / 2
            fl = LA["ShaftFloat"]
            slot = Box(xs_ - fl, xs_ + fl, ys_ - cl, ys_ + cl, zf - 1, zt + 1)
            for ex in (-fl, fl):
                slot = slot.fuse(Cyl(cl, zf - 1, zt + 1, xs_ + ex, ys_))
            blk = blk.cut(slot)
        blk = blk.removeSplitter()
        # CHANGED (v3, review): the pillow block is 6061 (it carries the belt's sustained pull; PETG would creep)
        items.append(Item("ShaftBlock%s_y%.0f" % (tower.capitalize(), yb), grp, blk, "cut", TolBlue, None,
                          "ShaftBlockLib"))
        items.append(Item("Shaft608%s_y%.0f" % (tower.capitalize(), yb), grp,
                          RingY(b608[0] / 2, b608[1] / 2, b0, b0 + b608[2], sx, P["ShaftZ"]), "bought",
                          TolGrey))
    return items


# ---------------------------------------------------------------------------------------------------- moving parts
def RiserPoint(g, key):
    """CHANGED (lane lib-alt): the root of a library pad arm on its carriage plate; the reference cage's top-ring slot
    follows it (A about 84 deg, B about 276 deg). Library columns only (v2)."""
    return (LA["ArmX"][0] + LA["ArmX"][1]) / 2, LibCarriageY(key)["plateOut"]


def ArmAngle(g, key):
    if TowerOf(key) == "cart":
        return math.degrees(CartGeom(g)["Theta"][key])     # CHANGED (lane cart-fixed): the web's plane
    cx, cy = g["Col"][key]
    rx, ry = RiserPoint(g, key)
    return math.degrees(math.atan2(ry - cy, rx - cx))


def FreeRun(g, key):
    """CHANGED (lane cart-fixed): for C or D, the run of the shared loop that the other column clamps, whole height;
    it passes on the far side of the spine. The library's free-run check is in Checks (its loop has no free run)."""
    q = CartGeom(g)
    y0, y1 = q["RunY"]["D" if key == "C" else "C"]
    return Box(q["BeltX0"], q["BeltX1"], y0, y1, P["ShaftZ"], PC["IdlerZ"])


# ---------------------------------------------------------------------------------------------------- library tower
# ADDED (lane lib-alt): the shared library tower: spine, fin, rails, base plate, head, idler, carriages, one belt.
def LibCarriageY(key):
    """y planes of one library carriage: spine face, rail top, block faces, plate faces (A on -y, B on +y)."""
    s = -1 if key == "A" else 1
    face = LA["LoopY"] + s * LA["SpineH"] / 2
    d = dict(sign=s, face=face, railTop=face + s * LA["RailH"], blockIn=face + s * LA["BlockH1"],
             blockOut=face + s * LA["BlockH"])
    d["plateIn"] = d["blockOut"]
    d["plateOut"] = d["blockOut"] + s * LA["PlateT"]
    return d


def YR(a, b):
    return min(a, b), max(a, b)


def LibRunFace(g):
    """CHANGED (v4): the runs' inner (tooth-tip) face offset from the loop axis x at the clamps: the mean of the 30T
    drive's and the 20T idler's tip radii, since each run tilts between them (the clamp holds it on the mean line)."""
    return (g["BeltR0"] + PC["IdToothR"]) / 2


def LibTabX(g, key):
    """Belt clamp tab x range: on the inner face of its run (A: -x run, B: +x run), on the mean line (v4)."""
    xs, f = P["LibShaftX"], LibRunFace(g)
    if key == "A":          # CHANGED (#497): tab A has no pocket, so it stands RackT behind the clamp line
        return xs - f + LA["TabAShift"], xs - f + LA["TabAShift"] + sum(LA["TabALayers"])
    return xs + f - LA["TabT"], xs + f


def ChamferedSquare(x0, x1, y0, y1, z0, z1, c):
    """ADDED (#436): a box with its four edges along z chamfered c."""
    pts = [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
    w = Part.makePolygon([V(x, y, z0) for x, y in pts] + [V(pts[0][0], pts[0][1], z0)])
    return Part.Face(w).extrude(V(0, 0, z1 - z0))


def LibSpigotSolid():
    """ADDED (#436, #443): the library foot's spigot, without its holes (LA FootSpigot)."""
    fs = LA["FootSpigot"]
    x0, w = LA["SpineX"][0], LA["SpineWall"]
    h = LA["SpineH"]
    yb = LA["LoopY"]
    return ChamferedSquare(x0 + w + fs["Gap"], fs["X1"], yb - h / 2 + w + fs["Gap"], yb + h / 2 - w - fs["Gap"],
                           LA["FootZ1"], LA["FootZ1"] + fs["H"], fs["Chamfer"])


def CartSpigotXY(q):
    """ADDED (#436): the cartridge spine's bore centre, which the spigot and the axial M5 share."""
    return (q["SpineX"][0] + q["SpineX"][1]) / 2, (q["SpineY"][0] + q["SpineY"][1]) / 2


def LibFixed(g):
    """Fixed parts of the shared library tower (the worm stage and the shaft come from WormStage/ShaftAndBlocks)."""
    items = []
    grp = "LibTower"
    xs, yb = P["LibShaftX"], LA["LoopY"]
    drv, dspan = PulleyStack(g, "AB", P["ShaftZ"], False)
    items += drv
    x0, x1 = LA["SpineX"]
    h, w = LA["SpineH"], LA["SpineWall"]
    z0, z1 = LA["SpineZ0"], LA["HeadZ0"]
    y0, y1 = yb - h / 2, yb + h / 2
    tube = Box(x0, x1, y0, y1, LA["FootZ1"], z1).cut(Box(x0 + w, x1 - w, y0 + w, y1 - w, z0 - 1, z1 + 1))
    cv, ch_ = LA["FootChanV"], LA["FootChanX"]
    foot = Box(x0, x1, y0, LA["FootY1"], z0, LA["FootZ1"]).cut(Box(cv[0], cv[1], cv[2], cv[3], cv[4], LA["FootZ1"] + 1))
    # CHANGED (v4): the cables leave through the foot's +x face (v3: its +y face, where carriage B's blocks now run)
    foot = foot.cut(Box(ch_[0], x1 + 1, ch_[1], ch_[2], ch_[3], ch_[4]))
    # ADDED (#436, #443): the integral spigot (LA FootSpigot) with its two M5 holes tapped through (drawn at the tap
    # drill), and the 0.3 relief under each rail (LA RailRelief)
    fs = LA["FootSpigot"]
    spg = LibSpigotSolid()
    for zs_ in fs["ScrewZ"]:
        spg = spg.cut(CylX(PC["ScrewM5Tap"], x0, fs["X1"] + 1.0, fs["ScrewY"], zs_))
    foot = foot.fuse(spg).removeSplitter()
    # ADDED (#500): the two ears that hold the foot to the sole (FX FootEar*); their screws' holes come from Fasteners
    ex0, ex1 = FX["FootEarX"]
    for ya, yb2 in ((y0 - FX["FootEarOut"], y0), (y1, y1 + FX["FootEarOut"])):
        foot = foot.fuse(Box(ex0, ex1, ya, yb2, z0, z0 + FX["FootEarH"]))
    foot = foot.removeSplitter()
    rr_ = LA["RailRelief"]
    for ya, yb_ in ((y0 - 1.0, y0 + rr_), (y1 - rr_, y1 + 1.0)):
        foot = foot.cut(Box(LA["RailX"] - LA["RailW"] / 2 - 0.5, LA["RailX"] + LA["RailW"] / 2 + 0.5, ya, yb_,
                            LA["RailZ"][0], LA["FootZ1"] + 1.0))
    # ADDED (#501): the rail stops, one ledge under each rail's end (was the separate bar stop 15-17): from the block's
    # -x edge to the tube's +x edge, RailStopT out of the foot's y face, from the sole up to the rail's bottom
    for key in ("A", "B"):
        c = LibCarriageY(key)
        sa, sb_ = YR(c["face"], c["face"] + c["sign"] * LA["RailStopT"])
        foot = foot.fuse(Box(LA["RailStopX0"], x1, sa, sb_, LA["RailZ"][0] - LA["RailStopH"],
                             LA["RailZ"][0] - LA["RailStopTol"]))
    foot = foot.removeSplitter()
    items.append(Item("SpineFoot", grp, foot, "cut", TolBlue, None, "LibSpineFoot"))
    # ADDED (v3): the hole for the PE lead's M5 rivet nut in the -y wall (LibPe)
    tube = tube.cut(CylY(2.1, y0 - 1, y0 + w + 1, LibPe["X"], LibPe["Z"]))
    # ADDED (#436): the spigot screws' clearance holes in the tube's -x wall
    for zs_ in LA["FootSpigot"]["ScrewZ"]:
        tube = tube.cut(CylX(2.75, x0 - 1, x0 + w + 1, LA["FootSpigot"]["ScrewY"], zs_))
    # CHANGED (#427): the tube is machined (its holes), so it is a made part with a part number (review #451)
    items.append(Item("SpineTube", grp, tube, "cut", TolGrey, None, "LibSpineTube"))
    # fin: polygon in the y-z plane on the spine's -x face
    ft, kz = LA["FinT"], LA["FinKneeZ"]
    fy0, fy1 = LA["FinY"]
    k1 = LA["FinKneeZ1"]
    py = [(LA["FinFootY"][0], LA["BaseT"]), (LA["FinFootY"][1], LA["BaseT"]), (LA["FinFootY"][1], kz), (fy1, k1),
          (fy1, z1), (fy0, z1), (fy0, k1), (LA["FinFootY"][0], kz)]
    wire = Part.makePolygon([V(x0 - ft, y, z) for y, z in py] + [V(x0 - ft, py[0][0], py[0][1])])
    fin = Part.Face(wire).extrude(V(ft, 0, 0))
    for zs_ in LA["FootSpigot"]["ScrewZ"]:          # ADDED (#436): the spigot screws' clearance holes
        fin = fin.cut(CylX(2.75, x0 - ft - 1, x0 + 1, LA["FootSpigot"]["ScrewY"], zs_))
    items.append(Item("SpineFin", grp, fin, "cut", TolYellow, None, "LibSpineFin"))
    # rails, one per spine face (CHANGED, v4: from the rail stops at z 12.35 to the head plate)
    for key in ("A", "B"):
        c = LibCarriageY(key)
        ra, rb = YR(c["face"], c["railTop"])
        items.append(Item("Rail" + key, grp, Box(LA["RailX"] - LA["RailW"] / 2, LA["RailX"] + LA["RailW"] / 2, ra, rb,
                                                 LA["RailZ"][0], LA["RailZ"][1]), "bought", TolGrey))
    # ADDED (v3, #282 review): a steel stop under each rail's end, from the block's -x edge to the tube's +x edge, 5 deep
    # (past the block's under-clearance H1); a block that runs past its travel lands on it while wholly on its rail. The
    # head plate is the top stop. CHANGED (v4): 6 tall on the base plate, screwed (2 x M3, ASSUMED) into the foot's face
    # CHANGED (#410): 4.75 deep (3/16 in 1018 bar, cut by hand: under SendCutSend's minimum part size), was 5
    # CHANGED (#501): the stops are ledges of the foot (above), bought finished with it; no separate part or screws
    # base plate: under the fin foot, the spine and the pillow block. CHANGED (v4): east of x 95.0 it starts at y 180.5,
    # off carriage A's bias bar (y <= 178.0 since #410), which now hangs to 2 mm over the table
    # CHANGED (#442): the base plate is the library sole (SI.Soles Library): one 6.35 plate under the whole library tower
    # (the fin, foot, rail stops, pillow block, carriers and worm housing), around carriage A's lowest sweep, held to the
    # bars by straps; its holes are the parts' and the straps' (SolePlate)
    bx0 = x0 - ft                  # the fin's -x face (the head plate below starts there)
    assert abs(LA["BaseT"] - SoleT) < 1e-9, "the library sole is the base plate: BaseT must equal SI.SoleT"
    items.append(Item("LibBasePlate", grp, SolePlate("Library"), "cut", TolYellow, None, "LibBasePlate"))
    # CHANGED (v4): the top turn is a GT2 20T pulley on a 5 mm shaft in two SKF 625-2Z, one in each 6061 cheek under the
    # head plate (see LA IdPul); the pulley's hub faces +y. Cheek "hub" is the -y cheek (0.75 off the -y flange, 1.40
    # off carriage A's bias bar since #410), cheek "plain" the +y one (0.75 off the hub's end)
    zi = IdlerZ("AB")
    cz0, cz1 = CheekZ("AB")
    ip = LA["IdPul"]
    tw, ftI = ip["ToothW"], ip["FlangeT"]
    iy0, iy1 = yb - tw / 2 - ftI, yb + tw / 2 + ftI
    hy1 = iy1 + ip["HubL"]
    idl = RingY(ip["BoreR"], PC["IdToothR"], yb - tw / 2, yb + tw / 2, xs, zi).fuse(
        RingY(ip["BoreR"], ip["FlangeR"], iy0, yb - tw / 2, xs, zi)).fuse(
        RingY(ip["BoreR"], ip["FlangeR"], yb + tw / 2, iy1, xs, zi)).fuse(
        RingY(ip["BoreR"], ip["HubR"], iy1, hy1, xs, zi)).removeSplitter()
    items.append(Item("PulleyIdlerAB", "LoopAB", idl, "bought", TolGrey))
    gap = LA["CheekGapHub"]
    ch = {"hub": (iy0 - gap - LA["CheekT"], iy0 - gap), "plain": (hy1 + gap, hy1 + gap + LA["CheekT"])}
    b625 = LA["Brg625"]
    for side in ("hub", "plain"):
        ca, cb = ch[side]
        cxa, cxb = LA["CheekXSide"][side]        # CHANGED (#439): each cheek its own width (draw screws)
        cheek = Box(cxa, cxb, ca, cb, cz0, cz1).cut(CylY(b625[1] / 2, ca - 1, cb + 1, xs, zi))
        items.append(Item("IdlerCheek_" + side, grp, cheek, "cut", TolYellow, None,
                          "LibIdlerCheek" if side == "hub" else "LibIdlerCheekPlain"))
        bm = (ca + cb) / 2
        items.append(Item("Idler625_" + side, "LoopAB", RingY(b625[0] / 2, b625[1] / 2, bm - b625[2] / 2,
                                                              bm + b625[2] / 2, xs, zi), "bought", TolGrey))
    shaft = CylY(ip["BoreR"], ch["hub"][0], ch["plain"][1], xs, zi)
    items.append(Item("IdlerShaftAB", "LoopAB", shaft, "bought", TolGrey))
    # head plate: narrow over the spine and fin (clear of the carriage plates and B's label ear), wide over the cheeks
    hz0, hz1 = z1, z1 + LA["HeadT"]
    head = Box(bx0, LA["HeadWideX"], LA["HeadNarrowY"][0], LA["HeadNarrowY"][1], hz0, hz1).fuse(
        Box(LA["HeadWideX"], LA["CheekX"][1], ch["hub"][0], ch["plain"][1], hz0, hz1)).removeSplitter()
    # ADDED (v3, review): the library beam cables' entry into the tube, an oblong hole over its bore (edge trim 1.5)
    hh = LA["HeadHole"]
    head = head.cut(Box(hh[0], hh[1], hh[2], hh[3], hz0 - 1, hz1 + 1))
    # CHANGED (v3): the head plate grows an in-plane arm to the StorageTie (see ST)
    arm = Part.Face(Part.makePolygon([V(x, y, hz0) for x, y in ST["Arm"]] + [V(ST["Arm"][0][0], ST["Arm"][0][1], hz0)]))
    head = head.fuse(arm.extrude(V(0, 0, LA["HeadT"])))
    # ADDED (#417): the bridge that joins the arm to the plate (see ST, HeadWeb). v4 moved the narrow part to y 170 and
    # the wide part to the -y cheek (y 179.4), which left the arm 14.26 off the plate: the part STEP held two solids and
    # the arm carried nothing. The bridge lies over carriage A's plate and bias bar, which stay under the head plate at
    # the highest pad (the travel sweep checks it)
    web = Part.Face(Part.makePolygon([V(x, y, hz0) for x, y in HeadWeb(ch)] + [V(*HeadWeb(ch)[0], hz0)]))
    head = head.fuse(web.extrude(V(0, 0, LA["HeadT"]))).removeSplitter()
    items.append(Item("LibHeadPlate", grp, head, "cut", TolYellow, None, "LibHeadPlate"))
    # ADDED (v3): the StorageTie (group StorageTie, owned by the LibraryTower keep-in) and its PE screw
    tie = TieShape()
    tie = tie.cut(CylY(2.75, ST["Y"][0] - 1, ST["Y"][1] + 1, ST["PeX"], ST["PeZ"]))
    items.append(Item("StorageTie", "StorageTie", tie, "steel", Dark, None, "StorageTie"))
    # ADDED (#458): the end brackets (TieJoint); their holes come from the fastener table
    items += TieBrackets()
    items.append(Item("PeLugTie", "StorageTie", CylY(ST["PeR"], ST["Y"][0] - ST["PeH"], ST["Y"][1] + ST["PeH"],
                                                     ST["PeX"], ST["PeZ"]).cut(
        Box(ST["X"][0], ST["X"][1], ST["Y"][0], ST["Y"][1], ST["Z"][0], ST["Z"][1])).fuse(
        CylY(2.0, ST["Y"][0], ST["Y"][1], ST["PeX"], ST["PeZ"])), "bought", TolGreen))
    yf = LA["LoopY"] - LA["SpineH"] / 2
    items.append(Item("PeLugLib", grp, CylY(LibPe["R"], yf - LibPe["H"], yf, LibPe["X"], LibPe["Z"]).fuse(
        CylY(2.0, yf, yf + LA["SpineWall"], LibPe["X"], LibPe["Z"])), "bought", TolGreen))
    geo = dict(cheek=ch, head=(hz0, hz1), dspan=dspan, idlerY=(iy0, iy1))
    return items, geo


def LibPlateBot():
    """ADDED (v4): the carriage plate's upper part reaches 1 mm under the lower block (pad top less this)."""
    return LA["BlockTopDrop"] + LA["BlockPitch"] + LA["BlockL"] + 1.0


def LibNotch(pad):
    """ADDED (v4): the notch in carriage A's lower plate and bias bar over the drive shaft (open at the bottom)."""
    nx = LA["NotchX"]
    return Box(nx[0], nx[1], LibCarriageY("A")["plateOut"] - 1, LA["BiasY1"] + 1, pad - LA["BiasBotDrop"] - 1,
               pad - LA["NotchTopDrop"])


def BlockScrews(pad):
    """ADDED (#440): (x, z) of the 8 M3 screws of a library carriage's two blocks at pad top 'pad'."""
    top, h = pad - LA["BlockTopDrop"], LA["BlockScrewHalf"]
    out = []
    for n in range(2):
        zc = top - n * LA["BlockPitch"] - LA["BlockL"] / 2
        out += [(LA["RailX"] + dx, zc + dz) for dx in (-h, h) for dz in (-h, h)]
    return out


def ArmRoot(key, pad):
    """ADDED (#440): the root block and its screws at pad top 'pad': block box (x0, x1, y0, y1, z0, z1), the
    block-to-ear screws as (x, z), the arm screws as (y, z), the arm's bottom z."""
    c = LibCarriageY(key)
    padT = LA["PadDiscT"][key] + LA["PadRingT"][key]
    armTop, armBot = pad - padT, pad - padT - LA["ArmD"]
    zt = min(armTop - LA["RootBlockDiscGap"], pad - LA["PlateTopDrop"])
    zb = zt - LA["RootBlockH"]
    assert zb >= armBot - 1e-6, "root block %s reaches under its arm" % key
    x1 = LA["ArmX"][0]
    x0 = x1 - LA["RootBlockX"]
    y0, y1 = YR(c["plateOut"], c["plateOut"] + c["sign"] * LA["RootBlockY"])
    screws = [((x0 + x1) / 2, zt - d) for d in LA["RootScrewDrop"]]
    pins = [(c["plateOut"] + c["sign"] * d, zt - LA["RootPinDrop"]) for d in LA["RootPinY"]]
    return (x0, x1, y0, y1, zb, zt), screws, pins, armBot


def RackBox(g, key, zc):
    """ADDED (#439): the library rack (and its pocket in the tab): RackT deep from the tab's belt face, over y RackY,
    RackEnd short of the tab's ends (tab centre zc)."""
    tx0, tx1 = LibTabX(g, key)
    rx = (tx0 - LA["TabAShift"], tx0 - LA["TabAShift"] + LA["RackT"]) if key == "A" else (tx1 - LA["RackT"], tx1)
    return Box(rx[0], rx[1], LA["RackY"][0], LA["RackY"][1], zc - LA["TabH"] / 2 + LA["RackEnd"],
               zc + LA["TabH"] / 2 - LA["RackEnd"])


def ClampPlateBox(g, key, zc):
    """ADDED (#439): the library clamp plate on the run's back (the belt's thickness outward of the clamp line)."""
    xs, f, t = P["LibShaftX"], LibRunFace(g), P["BeltT"]
    if key == "A":
        x0, x1 = xs - f - t - LA["ClampPlateT"], xs - f - t
    else:
        x0, x1 = xs + f + t, xs + f + t + LA["ClampPlateT"]
    return Box(x0, x1, LA["RackY"][0], LA["RackY"][1], zc - LA["TabH"] / 2, zc + LA["TabH"] / 2)


def LibCarriage(g, key, pad):
    """One library carriage at pad top 'pad': two blocks, plate, belt tab, arm, pad disc and ring (A: bias bar)."""
    c = LibCarriageY(key)
    cx, cy = g["Col"][key]
    grp, items = "Moving" + key, []
    # blocks (CHANGED, v4: 46.4 apart, the upper one's top 12.94 under the pad top)
    top = pad - LA["BlockTopDrop"]
    rx0, rx1 = LA["RailX"] - LA["RailW"] / 2, LA["RailX"] + LA["RailW"] / 2
    ya, yb_ = YR(c["blockIn"], c["blockOut"])
    ra, rb = YR(c["face"], c["railTop"])
    for n in range(2):
        zt = top - n * LA["BlockPitch"]
        blk = Box(LA["RailX"] - LA["BlockW"] / 2, LA["RailX"] + LA["BlockW"] / 2, ya, yb_, zt - LA["BlockL"], zt).cut(
            Box(rx0, rx1, ra - 1, rb, zt - LA["BlockL"] - 1, zt + 1))
        items.append(Item("Block%s%d" % (key, n + 1), grp, blk, "bought", TolGrey, key))
    # plate: the upper part over both blocks; A's lower part runs out to the bias bar's end (notched over the shaft),
    # B's across to its tab
    zc = pad - ClampDrop(key)
    tz0, tz1 = zc - LA["TabH"] / 2, zc + LA["TabH"] / 2
    tx0, tx1 = LibTabX(g, key)
    pa, pb = YR(c["plateIn"], c["plateOut"])
    ux0, ux1 = LA["UpperX"]
    upper = Box(ux0, ux1, pa, pb, pad - LibPlateBot(), pad - LA["PlateTopDrop"])
    if key == "A":
        lower = Box(ux1, LA["BiasX"][1], pa, pb, pad - LA["BiasBotDrop"], pad - LA["BiasTopDrop"])
    else:
        lower = Box(ux1, tx1, pa, pb, tz0, tz1)
    # ADDED (#440): the ear behind the arm's root block, past the plate's -x edge
    rootBox = ArmRoot(key, pad)[0]
    ear = Box(rootBox[0] - LA["EarPast"], ux0, pa, pb, rootBox[4] - LA["EarPast"], pad - LA["PlateTopDrop"])
    plate = upper.fuse(lower).fuse(ear)
    if key == "A":
        plate = plate.cut(LibNotch(pad))
    plate = plate.removeSplitter()
    role = "steel" if key == "A" else "cut"
    items.append(Item("CarriagePlate" + key, grp, plate, role, Dark if key == "A" else TolBlue, key,
                      "LibCarriagePlate" + key))
    yBelt0, yBelt1 = LA["LoopY"] - P["BeltW"] / 2, LA["LoopY"] + P["BeltW"] / 2
    ry0, ry1 = LA["RackY"]
    if key == "A":
        # CHANGED (#497): two layers, the inner on plate A, the outer tapped for the bias screws
        yb_ = c["plateIn"] + LA["BiasLayerT"][0]
        for nm_, ya_, yb2_, pk_ in (("BiasBarA", c["plateIn"], yb_, "LibBiasBar"),
                                     ("BiasBarA2", yb_, LA["BiasY1"], "LibBiasBarOuter")):
            bias = Box(LA["BiasX"][0], LA["BiasX"][1], ya_, yb2_, pad - LA["BiasBotDrop"],
                       pad - LA["BiasTopDrop"]).cut(LibNotch(pad)).removeSplitter()
            items.append(Item(nm_, grp, bias, "steel", Dark, key, pk_))
        # CHANGED (#439): to the rack's width; CHANGED (#497): to TabAY1, no pocket (the rack lies on its face)
        tab = Box(tx0, tx1, LA["BiasY1"], max(yBelt1 + 1.0, ry1, LA["TabAY1"]), tz0, tz1)
    else:
        tab = Box(tx0, tx1, min(yBelt0 - 1.0, ry0 - 1.0), c["plateIn"], tz0, tz1)
    # ADDED (#439): the rack's pocket in the tab's belt face, the rack in it and the clamp plate on the run's back
    rk = RackBox(g, key, zc)
    if key == "B":
        tab = tab.cut(rk).removeSplitter()
        # CHANGED (#497): tab B is printed (PET-CF)
        items.append(Item("CarriageTabB", grp, tab, "printed", TolBlue, key, "LibTabB"))
    else:
        # CHANGED (#497, storage lead): two laser layers, the front (belt side) the lip the clamp nuts bear on
        xf_ = tx0 + LA["TabALayers"][0]
        bb_ = tab.BoundBox
        items.append(Item("CarriageTabA", grp, tab.common(Box(tx0 - 1, xf_, bb_.YMin - 1, bb_.YMax + 1, tz0 - 1, tz1 + 1)),
                          "steel", TolBlue, key, "LibTabA"))
        items.append(Item("CarriageTabA2", grp, tab.common(Box(xf_, tx1 + 1, bb_.YMin - 1, bb_.YMax + 1, tz0 - 1,
                                                               tz1 + 1)), "steel", TolBlue, key, "LibTabABack"))
    items.append(Item("CarriageTabRack" + key, grp, rk, "printed", TolGreen, key, "LibBeltRack"))
    items.append(Item("CarriageTabClamp" + key, grp, ClampPlateBox(g, key, zc), "steel", Dark, key, "LibBeltClamp"))
    # arm (y-z plane) from the plate's outer face to past the pad centre, under the pad disc
    padT = LA["PadDiscT"][key] + LA["PadRingT"][key]
    ay = (cy - LA["ArmReach"], c["plateOut"]) if key == "A" else (c["plateOut"], cy + LA["ArmReach"])
    arm = Box(LA["ArmX"][0], LA["ArmX"][1], ay[0], ay[1], pad - padT - LA["ArmD"], pad - padT)
    # ADDED (#440): the root is notched over every block screw head it would sit on (head height plus NotchClear)
    hr, hk = LA["BlockScrewHead"][0] / 2 + LA["NotchClear"], LA["BlockScrewHead"][1] + LA["NotchClear"]
    ny = YR(c["plateOut"] - c["sign"], c["plateOut"] + c["sign"] * hk)
    for sx, sz in BlockScrews(pad):
        if sx + hr > LA["ArmX"][0] and sx - hr < LA["ArmX"][1]:
            arm = arm.cut(Box(LA["ArmX"][0] - 1, LA["ArmX"][1] + 1, ny[0], ny[1], sz - hr, sz + hr))
    arm = arm.removeSplitter()
    padRole = "steel" if key == "A" else "cut"          # CHANGED (v3): A's pad parts are mild steel (bias)
    items.append(Item("PadArm" + key, grp, arm, padRole, TolGreen, key, "LibPadArm" + key))
    rootBox = ArmRoot(key, pad)[0]
    items.append(Item("ArmRoot" + key, grp, Box(*rootBox), "cut", TolGreen, key,
                      "LibArmRoot" if key == "A" else "LibArmRootB"))     # CHANGED (#427): mirror images
    disc = Cyl(P["LibPadR1"], pad - padT, pad - LA["PadRingT"][key], cx, cy).cut(
        Cyl(LA["PadHoleR"], pad - padT - 1, pad + 1, cx, cy))
    ring = Cyl(P["LibPadR1"], pad - LA["PadRingT"][key], pad, cx, cy).cut(
        Cyl(P["LibPadR0"], pad - padT, pad + 1, cx, cy))
    # CHANGED (#497): both discs in two layers
    zl_ = pad - padT + LA["PadDiscLayerT"][key]
    items.append(Item("PadDisc" + key, grp, disc.common(Box(cx - 99, cx + 99, cy - 99, cy + 99, pad - padT - 1, zl_)),
                      padRole, TolGreen, key, "LibPadDisc" + key))
    items.append(Item("PadDisc%s2" % key, grp, disc.common(Box(cx - 99, cx + 99, cy - 99, cy + 99, zl_, pad + 1)),
                      padRole, TolGreen, key, "LibPadDisc%sUpper" % key))
    items.append(Item("PadRing" + key, grp, ring, padRole, TolGreen, key, "LibPadRing" + key))
    return items


def LibBelt(g, pads):
    """The one library loop: the arc under the 30T drive, the arc over the 20T idler, and each run in two straight
    pieces, from the drive to its carriage's clamp and from the clamp to the idler (CHANGED, v4: each run tilts 0.65 deg
    between the pulleys' radii, and the clamp holds it on the mean line). Mover A (it moves with both)."""
    xs, yb = P["LibShaftX"], LA["LoopY"]
    r0, t = g["BeltR0"], P["BeltT"]
    ri = PC["IdToothR"]
    f = LibRunFace(g)
    y0, y1 = yb - P["BeltW"] / 2, yb + P["BeltW"] / 2
    zb, zt = P["ShaftZ"], IdlerZ("AB")

    def Piece(pa, pb, side):
        """The run's inner face from pa to pb (x, z), the belt's thickness outward of it (side -1: toward -x)."""
        pts = [pa, (pa[0] + side * t, pa[1]), (pb[0] + side * t, pb[1]), pb]
        wire = Part.makePolygon([V(x, y0, z) for x, z in pts] + [V(pts[0][0], y0, pts[0][1])])
        return Part.Face(wire).extrude(V(0, y1 - y0, 0))

    lowArc = RingY(r0, r0 + t, y0, y1, xs, zb).common(Box(xs - r0 - t - 1, xs + r0 + t + 1, y0 - 1, y1 + 1,
                                                          zb - r0 - t - 1, zb))
    topArc = RingY(ri, ri + t, y0, y1, xs, zt).common(Box(xs - ri - t - 1, xs + ri + t + 1, y0 - 1, y1 + 1, zt,
                                                          zt + ri + t + 1))
    belt = lowArc.fuse(topArc)
    h = LA["TabH"] / 2
    for key, side in (("A", -1), ("B", 1)):
        zc = pads[key] - ClampDrop(key)
        qb, qt = (xs + side * f, zc - h), (xs + side * f, zc + h)
        belt = belt.fuse(Piece(Tangent((xs, zb), r0, qb, side), qb, side)).fuse(
            Piece(qt, Tangent((xs, zt), ri, qt, side), side))
    return [Item("BeltAB", "MovingA", belt.removeSplitter(), "belt", TolRed, "A")]


def Tangent(c, r, q, side):
    """ADDED (v4): the point where a line from q (x, z) touches the circle (centre c, radius r) on the side of the loop
    axis given by side (-1: the -x side), in the plane of the loop."""
    dx, dz = q[0] - c[0], q[1] - c[1]
    d = math.hypot(dx, dz)
    a0, da = math.atan2(dz, dx), math.acos(r / d)
    best = None
    for a in (a0 + da, a0 - da):
        p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
        if best is None or side * (p[0] - c[0]) > side * (best[0] - c[0]):
            best = p
    return best


def LibKink(g):
    """ADDED (v4): the largest bend of a library run at its clamp over the travel (deg), with where it happens. A run
    leaves the 30T and reaches the 20T on the mean line through its clamp, so near the ends of travel the short piece
    between the clamp and the near pulley is steep."""
    xs, f, h = P["LibShaftX"], LibRunFace(g), LA["TabH"] / 2
    worst = (0.0, "")
    for t in [i / 48.0 for i in range(49)]:
        pads = Pads(g, "lib", t)
        for key, side in (("A", -1), ("B", 1)):
            zc = pads[key] - ClampDrop(key)
            qb, qt = (xs + side * f, zc - h), (xs + side * f, zc + h)
            tb = Tangent((xs, P["ShaftZ"]), g["BeltR0"], qb, side)
            tt = Tangent((xs, IdlerZ("AB")), PC["IdToothR"], qt, side)
            k = abs(math.degrees(math.atan2(qb[0] - tb[0], qb[1] - tb[1]) - math.atan2(tt[0] - qt[0], tt[1] - qt[1])))
            if k > worst[0]:
                worst = (k, "%s at pad %.1f" % (key, pads[key]))
    return worst


def LibMoving(g, t):
    pads = Pads(g, "lib", t)
    out = LibCarriage(g, "A", pads["A"]) + LibCarriage(g, "B", pads["B"]) + LibBelt(g, pads)
    return out, pads


# ---------------------------------------------------------------------------------------------------- cartridge tower
# CHANGED, new (lane cart-fixed): the shared cartridge tower. See the header and PC.
def CskX(x0, x1, y, z):
    """ADDED (#430): an M4 flat head hole along x through a plate x0..x1, countersunk 90 deg on its +x face."""
    r, rk = PC["ScrewM4Clear"], PC["ScrewM4CskR"]
    return CylX(r, x0 - 1.0, x1 + 1.0, y, z).fuse(
        Part.makeCone(r, rk, rk - r, V(x1 - (rk - r), y, z), V(1, 0, 0))).fuse(CylX(rk, x1, x1 + 1.0, y, z))


def RingX(ri, ro, x0, x1, y, z):
    s = CylX(ro, x0, x1, y, z)
    return s.cut(CylX(ri, x0 - 1, x1 + 1, y, z)) if ri > 0 else s


def CartLoopY(g):
    """The loop's centre y: midway between C and D (their tubes are 4 mm apart there at x 196)."""
    return (g["Col"]["C"][1] + g["Col"]["D"][1]) / 2


def CartLoopLen(g):
    """The cartridge loop's length on the pitch lines (mm): a quarter wrap on the 30T drive, the two vertical runs, a
    quarter wrap on the bottom 20T idler and on each top 20T idler (3/4 of a 20T circle in all), the top span between
    the top idlers and the strand between the bottom pulleys. Moved here from Checks() by #376."""
    q = CartGeom(g)
    rI = (2 * PC["IdToothR"] + 0.508) / 2
    return (math.pi * g["R"] / 2 + 2 * (PC["IdlerZ"] - P["ShaftZ"]) + 3 * math.pi * rI / 2
            + (q["IdlerY"]["C"] - q["IdlerY"]["D"]) + math.hypot(PC["BotIdlerY"] - PC["DriveY"], g["R"] - rI))


def CartGeom(g):
    """Derived plan and height values of the shared tower, and the web profile of each column."""
    q = {}
    yL = CartLoopY(g)
    q["yL"] = yL
    r0, r1 = g["BeltR0"], g["BeltR1"]
    q["BeltX0"], q["BeltX1"] = PC["BeltX"] - P["BeltW"] / 2, PC["BeltX"] + P["BeltW"] / 2
    # CHANGED (v4): D's run leaves the 30T drive (at DriveY), C's run the 20T bottom idler (at BotIdlerY); both are
    # vertical, each over its own top idler
    yD, yC = PC["DriveY"], PC["BotIdlerY"]
    q["RunY"] = {"D": (yD - r1, yD - r0), "C": (yC + PC["IdToothR"], yC + PC["IdToothR"] + P["BeltT"])}
    q["Sgn"] = {"D": -1.0, "C": 1.0}
    q["SpineX"] = (PC["SpineX1"] - PC["SpineBX"], PC["SpineX1"])
    q["SpineY"] = (yL - PC["SpineBY"] / 2, yL + PC["SpineBY"] / 2)
    q["Face"] = {"D": q["SpineY"][0], "C": q["SpineY"][1]}
    q["BlockTop"] = {k: q["Face"][k] + q["Sgn"][k] * PC["BlkH"] for k in "CD"}
    q["PlateOut"] = {k: q["BlockTop"][k] + q["Sgn"][k] * PC["PlateT"] for k in "CD"}
    q["BaseTop"] = PC["BasePostZ1"] + PC["BaseBarT"]
    q["IdlerY"] = {"D": yD - r0 + PC["IdToothR"], "C": yC}
    q["IdlerBot"] = PC["IdlerZ"] - PC["IdFlangeR"]
    q["CarH"] = PC["PlateH"] + 2 * PC["ClampH"]
    q["BeltPt"] = {k: (PC["BeltX"], sum(q["RunY"][k]) / 2) for k in "CD"}
    q["HousingX1"] = PC["WheelX"] - PC["Hv"][0]     # the turned housing's +x face (local v -> x = WheelX - v)
    q["RailPt"] = {k: (PC["RailX"], q["Face"][k] + q["Sgn"][k] * PC["RailHR"] / 2) for k in "CD"}
    q["Theta"], q["Web"] = {}, {}
    for k in "CD":
        cx, cy = g["Col"][k]
        ym = (q["BlockTop"][k] + q["PlateOut"][k]) / 2
        th = math.atan2(ym - cy, PC["WebAimX"] - cx)
        q["Theta"][k] = th
        c, sn = math.cos(th), abs(math.sin(th))
        h = PC["WebT"] / 2
        d = ClampDrop(k)
        p0, p1 = PadRange(g, k)
        w = dict(d=d)
        # the tall part (up to the pad) ends 1 mm short of the idlers' -x face; the root (down to the plate's
        # bottom) starts 1.5 mm past the housing's +x face; between them the web is a neck from the plate top to the
        # inner part's bottom. Inner part: from the pad down to Din, which keeps it 1.5 over the housing at the
        # lowest pad
        w["sT"] = (PC["WebStopX"] - 1.0 - h * sn - cx) / c     # CHANGED (#430): v4's stop (PC WebStopX)
        w["sH"] = (q["HousingX1"] + 1.5 + h * sn - cx) / c
        w["sEnd"] = (abs(q["BlockTop"][k] - cy) - h * math.cos(th)) / sn
        w["Din"] = p0 - (PC["HousingTop"] + 1.5)
        w["Top2"] = -d + PC["PlateH"] / 2
        w["Bot2"] = -d - PC["PlateH"] / 2
        if not (w["sT"] < w["sH"] < w["sEnd"]) or not (w["Top2"] > -w["Din"]):
            raise ValueError("web of %s does not close: %s" % (k, w))
        q["Web"][k] = w
    return q


def WebDepth(w, s):
    """Web depth at s (mm along the arm from the column axis toward the spine)."""
    top = -PC["PadT"] if s <= w["sT"] else w["Top2"]
    bot = -w["Din"] if s <= w["sH"] else w["Bot2"]
    return top - bot


def WebSolid(g, q, key, pad):
    w = q["Web"][key]
    cx, cy = g["Col"][key]
    pt = PC["PadT"]
    pts = [(PC["WebFar"], -pt), (w["sT"], -pt), (w["sT"], w["Top2"]), (w["sEnd"], w["Top2"]),
           (w["sEnd"], w["Bot2"]), (w["sH"], w["Bot2"]), (w["sH"], -w["Din"]), (PC["WebFar"], -w["Din"])]
    wire = Part.makePolygon([V(s, 0, z) for s, z in pts] + [V(pts[0][0], 0, pts[0][1])])
    sol = Part.Face(wire).extrude(V(0, PC["WebT"], 0))
    sol.translate(V(0, -PC["WebT"] / 2, pad))
    sol.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(q["Theta"][key]))
    sol.translate(V(cx, cy, 0))
    return sol


def PlateX0():
    """ADDED (#460): the carriage plate's square -x end."""
    return PC["RailX"] - PC["BlkW"] / 2 - PC["PlateEndOver"]


def BlkColumns():
    """ADDED (#460): the x of an MGN7H block's two screw columns, -x first."""
    return (PC["RailX"] - PC["BlkB"] / 2, PC["RailX"] + PC["BlkB"] / 2)


def ColFace(q, key, side):
    """ADDED (#460): the y of the plate's outer face over screw column side (N: on the boss, P: the plate)."""
    return q["PlateOut"][key] + (q["Sgn"][key] * PC["PlateBoss"]["T"] if side == "N" else 0.0)


def ColSeat(side):
    """ADDED (#460): how far the clamp bar's top sits under that face, and the screw's length, per column."""
    bc = PC["BlkClamp"]
    return (bc["SeatN"], PC["BlkScrewLN"]) if side == "N" else (bc["Seat"], PC["BlkScrewL"])


def PlateSolid(g, q, key, z0, z1):
    """Carriage plate: on the block's top face. CHANGED (#460): its -x end square, PlateEndOver past the blocks' -x
    edge, inside the tube's web slot (it was cut along the tube keep-out, r 59.5)."""
    ya, yb = q["BlockTop"][key], q["PlateOut"][key]
    xa = xb = PlateX0()
    x1 = PC["SpineX1"]
    pts = [(xa, ya), (x1, ya), (x1, yb), (xb, yb)]
    wire = Part.makePolygon([V(x, y, z0) for x, y in pts] + [V(pts[0][0], pts[0][1], z0)])
    plate = Part.Face(wire).extrude(V(0, 0, z1 - z0))
    # ADDED (#460): the boss over the -x part (PC PlateBoss)
    yc_, yd_ = sorted((yb, ColFace(q, key, "N")))
    return plate.fuse(Box(xa, PC["PlateBoss"]["X1"], yc_, yd_, z0, z1)).removeSplitter()


def CartCarriage(g, key, pad):
    """Carriage of C or D: plate and web (one machined 6061 part, access holes over the block screws), pad, two MGN7H
    blocks; the belt ends are held in the plate (see PC)."""
    q = CartGeom(g)
    zc = pad - ClampDrop(key)
    hp = PC["PlateH"] / 2
    plate = PlateSolid(g, q, key, zc - hp, zc + hp)
    car = plate.fuse(WebSolid(g, q, key, pad)).removeSplitter()
    # ADDED (v3, #282 review): access holes through the web's root, coaxial with each block screw the web covers, so
    # the 8 x M2 can be driven with the plate on its blocks (4.5 mm: the M2 head is 3.8 across); drilled from the
    # plate's outer face outward, 20 mm. CHANGED (#460): both columns again (8 x M2 per carriage); the -x column lies
    # under the web's root, so its screws are driven through these (the Joints section checks the head's path)
    yo, sg_ = q["PlateOut"][key], q["Sgn"][key]
    for zb in BlockZ(zc):
        for xs_ in BlkColumns():     # from the plate's 3/16 in face: through the boss too
            for dz in (-PC["BlkC"] / 2, PC["BlkC"] / 2):
                car = car.cut(CylY(PC["ScrewAccessR"], min(yo, yo + sg_ * 20.0), max(yo, yo + sg_ * 20.0),
                                   xs_, zb + dz))
    # ADDED (#439): the belt groove and the rack's recess in the plate's inner face (CartGroove)
    rack, groove = CartGroove(g, q, key, zc)
    car = car.cut(groove).removeSplitter()
    bc = PC["BlkClamp"]
    # ADDED (#427): the clamp bars' pockets in the plate's outer face and the bars (PC BlkClamp). CHANGED (#460): one
    # per screw column of each block (N at -x, P at +x); each pocket is open to the nearer end of the plate
    bars = []
    for n, zb in enumerate(BlockZ(zc)):
        for side, (bx0, bx1), (px0, px1) in BarPockets():
            yf_, (st_, sl_) = ColFace(q, key, side), ColSeat(side)
            ya_, yb_ = sorted((yf_, yf_ - sg_ * (bc["T"] + st_)))
            car = car.cut(Box(px0, px1, ya_, yb_, zb - bc["L"] / 2 - bc["Gap"], zb + bc["L"] / 2 + bc["Gap"]))
            if side == "P":      # CHANGED (#460 review): the head step, Seat deep, toward -x
                ya_, yb_ = sorted((yf_, yf_ - sg_ * st_))
                car = car.cut(Box(px0 - bc["HeadStep"], px0 + 1.0, ya_, yb_, zb - bc["L"] / 2 - bc["Gap"],
                                  zb + bc["L"] / 2 + bc["Gap"]))
            ya_, yb_ = sorted((yf_ - sg_ * st_, yf_ - sg_ * (bc["T"] + st_)))
            bars.append(Item("BlkClamp%s%d%s" % (key, n + 1, side), "Moving" + key, BarSolid(bx0, bx1, ya_, yb_, zb),
                             "cut", TolGrey, key, "CartBlockClamp"))
    car = car.removeSplitter()
    cx, cy = g["Col"][key]
    items = [Item("Carriage" + key, "Moving" + key, car, "cut", TolBlue, key, "CarriageArm" + key)] + bars
    items.append(Item("CarriageRack" + key, "Moving" + key, rack, "printed", TolGreen, key, "CartBeltRack"))
    # CHANGED (#497): two layers; the upper keeps the name Pad<key> (its top is the pad face)
    lt0, lt1 = PC["PadLayerT"]
    items.append(Item("Pad%sL" % key, "Moving" + key, PadSolid(g, key, pad, (0.0, lt0)), "cut", TolGreen, key,
                      "PadCart"))
    items.append(Item("Pad" + key, "Moving" + key, PadSolid(g, key, pad, (lt0, PC["PadT"])), "cut", TolGreen, key,
                      "PadCartUpper" if key == "C" else "PadCartUpperD"))
    if key == "D":
        # ADDED (#475): the D riser, a third 15-46 screwed with D's pad, notches aligned (Moving gives it the pad's holes)
        items.append(Item("PadRiserDL", "MovingD", PadSolid(g, key, pad + PC["PadT"], (0.0, lt0)), "cut", TolGreen,
                          key, "PadCart"))
        items.append(Item("PadRiserD", "MovingD", PadSolid(g, key, pad + PC["PadT"], (lt0, PC["PadT"])), "cut",
                          TolGreen, key, "PadCartUpper"))
    # blocks: from the top face to H1 off the spine face, notched round the rail with 0.2 clearance; two blocks
    # BlkGap apart, centred on the plate
    f, sg = q["Face"][key], q["Sgn"][key]
    y0, y1 = sorted((q["BlockTop"][key], f + sg * PC["BlkH1"]))
    bx = PC["RailX"]
    ry0, ry1 = sorted((f + sg * (PC["RailHR"] + 0.2), f - sg * 1.0))
    for n, zb in enumerate(BlockZ(zc)):
        blk = Box(bx - PC["BlkW"] / 2, bx + PC["BlkW"] / 2, y0, y1, zb - PC["BlkL"] / 2, zb + PC["BlkL"] / 2)
        blk = blk.cut(Box(bx - PC["RailWR"] / 2 - 0.2, bx + PC["RailWR"] / 2 + 0.2, ry0, ry1, zb - PC["BlkL"],
                          zb + PC["BlkL"]))
        items.append(Item("Block%s%d" % (key, n + 1), "Moving" + key, blk, "bought", Dark, key))
    py0, py1 = sorted((q["BlockTop"][key], q["PlateOut"][key]))
    for n, (za, zb) in enumerate(((zc + hp, zc + hp + PC["ClampH"]), (zc - hp - PC["ClampH"], zc - hp))
                                 if PC["ClampH"] > 0 else ()):
        items.append(Item("CarriageClamp%s%d" % (key, n + 1), "Moving" + key,
                          Box(PC["ClampX"][0], PC["ClampX"][1], py0, py1, za, zb), "cut", TolGrey, key, "BeltClamp"))
    return items


def PadNotchCut(z0, z1):
    """ADDED (#478): one comb notch along +x at the origin, z0 to z1: from r PadNotchR0 out past the rim, PadNotchW
    wide, its two inner corners round at PadNotchCr."""
    w, r0, c = PC["PadNotchW"] / 2, PC["PadNotchR0"], PC["PadNotchCr"]
    x1 = PC["PadR"] + 2.0
    cut = Box(r0 + c, x1, -w, w, z0, z1).fuse(Box(r0, x1, -w + c, w - c, z0, z1))
    for sy in (-1, 1):
        cut = cut.fuse(Cyl(c, z0, z1, r0 + c, sy * (w - c)))
    return cut.removeSplitter()


def PadNotchCorners(cx, cy, th):
    """ADDED (#478): the plan points of the notches' rim corners (where a notch's side meets the rim), for the fillet."""
    w, r = PC["PadNotchW"] / 2, PC["PadR"]
    out = []
    for a in PC["PadNotchA"]:
        t = th + math.radians(a)
        u, n = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
        al = math.sqrt(r * r - w * w)
        for sy in (-1, 1):
            out.append((cx + al * u[0] + sy * w * n[0], cy + al * u[1] + sy * w * n[1]))
    return out


def PadSolid(g, key, pad, zr=None):
    """ADDED (#478): the cartridge pad of C or D: the r PadR disc PadT thick, with the four comb notches (PC
    PadNotchA) turned with the column's web; the notches' rim corners are rounded PadNotchCr too. The screw holes are
    cut from the fastener table."""
    cx, cy = g["Col"][key]
    th = CartGeom(g)["Theta"][key]
    z0, z1 = pad - PC["PadT"], pad
    sol = Cyl(PC["PadR"], z0, z1, cx, cy)
    for a in PC["PadNotchA"]:
        cut = PadNotchCut(z0 - 1.0, z1 + 1.0)
        cut.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(th) + a)
        cut.translate(V(cx, cy, 0))
        sol = sol.cut(cut)
    sol = sol.removeSplitter()
    corners = PadNotchCorners(cx, cy, th)
    edges = [e for e in sol.Edges if e.Curve.__class__.__name__ == "Line" and
             abs(abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) - PC["PadT"]) < 1e-6 and
             min(math.hypot(e.Vertexes[0].Point.x - px, e.Vertexes[0].Point.y - py) for px, py in corners) < 0.05]
    if len(edges) != len(corners):
        raise ValueError("pad %s: %d notch rim corners found, %d expected" % (key, len(edges), len(corners)))
    sol = sol.makeFillet(PC["PadNotchCr"], edges)
    if zr is not None:      # ADDED (#497): one layer, from zr[0] to zr[1] over the pad's bottom
        sol = sol.common(Box(cx - 99, cx + 99, cy - 99, cy + 99, z0 + zr[0], z0 + zr[1]))
    return sol


def BarPockets():
    """ADDED (#460): per screw column, (side, the bar's x range, its pocket's x range): the -x pocket open past the
    plate's -x end, the +x one past its +x end. CHANGED (#460 review): each bar's notched edge at -x, Edge from the
    screws' axis; each bar rests on its pocket's closed end (ClosedGap)."""
    bc = PC["BlkClamp"]
    out = []
    for side, xs_ in zip("NP", BlkColumns()):
        bx0 = xs_ - bc["Edge"]
        bx1 = bx0 + bc["W"]
        px = (PlateX0() - bc["Lead"], bx1 + bc["ClosedGap"]) if side == "N" else (bx0 - bc["ClosedGap"],
                                                                                    PC["SpineX1"] + 1.0)
        out.append((side, (bx0, bx1), px))
    return out


def BarSolid(bx0, bx1, ya, yb, zb):
    """ADDED (#460 review): a clamp bar with its two screw notches open on its -x edge (2.4 wide, round on the axis)."""
    bc = PC["BlkClamp"]
    r = FastData[PC["BlkScrew"]]["Clear"] / 2
    bar = Box(bx0, bx1, ya, yb, zb - bc["L"] / 2, zb + bc["L"] / 2)
    for dz in (-PC["BlkC"] / 2, PC["BlkC"] / 2):
        xs_ = bx0 + bc["Edge"]
        bar = bar.cut(Box(bx0 - 1.0, xs_, ya - 1.0, yb + 1.0, zb + dz - r, zb + dz + r)).cut(
            CylY(r, ya - 1.0, yb + 1.0, xs_, zb + dz))
    return bar.removeSplitter()


def CartGroove(g, q, key, zc):
    """ADDED (#439, storage lead 2026-12-08): the cartridge belt clamp in the plate's inner face. The run's tooth tips
    stand RackBacking (1.32) off the MGN7H blocks' top, the teeth toward the blocks, so a printed PET-CF toothed rack
    (15-70, teeth not modelled) lies on the blocks' top under the run, in a recess of the plate RackEnd short of its
    ends: at each end the rack bears on the plate's own end wall (the load path, no bond or friction credit). Both belt
    ends mesh with it, teeth to teeth; over them the groove (GrooveW wide, its floor GrooveLift off the belt's back)
    keeps the teeth in mesh, so the plate is the cap: rack and belt ends are laid on the blocks before the plate is
    screwed down. Returns (rack, cut)."""
    hp = PC["PlateH"] / 2
    bt, sg = q["BlockTop"][key], q["Sgn"][key]
    tip = q["RunY"][key][0] if sg > 0 else q["RunY"][key][1]
    back = tip + sg * P["BeltT"]
    floor_ = back + sg * PC["GrooveLift"]
    gx0, gx1 = q["BeltX0"] - (PC["GrooveW"] - P["BeltW"]) / 2, q["BeltX1"] + (PC["GrooveW"] - P["BeltW"]) / 2
    ya, yb = sorted((bt, tip))
    rack = Box(q["BeltX0"], q["BeltX1"], ya, yb, zc - hp + PC["RackEnd"], zc + hp - PC["RackEnd"])
    ga, gb = sorted((tip, floor_))
    cut = rack.fuse(Box(gx0, gx1, ga, gb, zc - hp - 1.0, zc + hp + 1.0)).removeSplitter()
    return rack, cut


def BlockZ(zc):
    """Centres of a carriage's blocks."""
    s = PC["BlkL"] + PC["BlkGap"]
    return [zc + s * (i - (PC["BlkN"] - 1) / 2.0) for i in range(PC["BlkN"])]


def CartBelt(g, key, pad):
    """The run that carriage key clamps: drive to the carriage's bottom clamp, its top clamp to the idler."""
    q = CartGeom(g)
    zc = pad - ClampDrop(key)
    h = PC["PlateH"] / 2 + PC["ClampH"]
    y0, y1 = q["RunY"][key]
    belt = Box(q["BeltX0"], q["BeltX1"], y0, y1, P["ShaftZ"], zc - h).fuse(
        Box(q["BeltX0"], q["BeltX1"], y0, y1, zc + h, PC["IdlerZ"]))
    return [Item("Belt" + key, "Moving" + key, belt, "belt", TolRed, key)]


def ServiceTrim(q, z0=None):
    """ADDED (#441): the box cut from the cartridge housing's +x face, ServiceTrimGap inside the spine's -x face over the
    housing's whole length (both halves leave toward -y past the spine and the saddle at service): the upper half from
    the split, the lower half over its whole height (z0)."""
    return Box(q["SpineX"][0] - PC["ServiceTrimGap"], q["HousingX1"] + 1.0, PC["DriveY"] + P["Hu"][0] - 1.0,
               PC["DriveY"] + PC["Hu1"] + 1.0, P["SplitZ"] - 0.01 if z0 is None else z0, P["Hz"][1] + 1.0)


def CartFixed(g):
    """Fixed parts of the shared cartridge tower."""
    q = CartGeom(g)
    yL, zs, zi = q["yL"], P["ShaftZ"], PC["IdlerZ"]
    items = []
    ws, pin, sx, wy, ang = WormStage(g, "cart")
    hx1 = q["HousingX1"]
    trim = Box(hx1 - PC["HousingTrim"], hx1 + 1.0, yL - PC["HousingTrimHalfY"], yL + PC["HousingTrimHalfY"],
               PC["HousingTrimZ0"], PC["HousingTop"] + 1.0)
    for it in ws:
        if it.Name in ("CartHousingUpper", "CartHousingLower"):
            it.Shape = it.Shape.cut(trim).removeSplitter()
    # ADDED (#441, review #451 item 6): the +x face trimmed 1.0 inside the spine's -x face, so both halves leave
    for it in ws:
        if it.Name == "CartHousingUpper":
            it.Shape = it.Shape.cut(ServiceTrim(q)).removeSplitter()
        if it.Name == "CartHousingLower":       # over its whole height: it lifts off its carriers at a wheel swap
            it.Shape = it.Shape.cut(ServiceTrim(q, P["Hz"][0] - 1.0)).removeSplitter()
    # ADDED (#430): the relief round the bottom idler axle's nut (PC NutRelief)
    rr, rd = PC["NutRelief"]
    tt = PC["TensionTravel"]
    # CHANGED (#441): a slot over the lower half's whole height, so it lifts off its carriers past the axle and its nut at
    # a wheel swap (the wall behind keeps its 5.5)
    relief = Box(hx1 - rd, hx1 + 1.0, PC["DriveY"] + PC["CarrierW"] / 2, PC["BotIdlerY"] + rr, P["Hz"][0] - 1.0,
                 P["SplitZ"] + 0.01)
    for it in ws:
        if it.Name == "CartHousingLower":
            it.Shape = it.Shape.cut(relief).removeSplitter()
    items += ws
    pinW = pin.copy()
    pinW.rotate(V(0, 0, 0), V(0, 0, 1), ang)
    pinW.translate(V(sx, wy, 0))
    yD, yB = PC["DriveY"], PC["BotIdlerY"]
    items.append(Item("CartCommonShaft", "ShaftCart", CylX(P["ShaftD"] / 2, PC["ShaftX"][0], PC["ShaftX"][1], yD,
                                                           zs).cut(pinW), "bought", TolGrey))
    # drive pulley (CHANGED, v4: GT2 30T on the shaft at y 144.15, hub toward +x) and its two printed flanges
    pul = RingX(P["ShaftD"] / 2, P["PulleyOD"] / 2, PC["DriveTeethX"][0], PC["DriveTeethX"][1], yD, zs).fuse(
        RingX(P["ShaftD"] / 2, P["PulleyHubD"] / 2, PC["DriveHubX"][0], PC["DriveHubX"][1], yD, zs)).removeSplitter()
    items.append(Item("PulleyDriveCD", "LoopCD", pul, "bought", TolGrey))
    items.append(Item("FlangePlainDriveCD", "LoopCD", RingX(P["ShaftD"] / 2, P["FlangeOD"] / 2,
                                                            PC["DrivePlainFlangeX"][0], PC["DrivePlainFlangeX"][1],
                                                            yD, zs), "printed", TolGreen, None, "FlangePlainSide"))
    items.append(Item("FlangeHubDriveCD", "LoopCD", RingX(P["PulleyHubD"] / 2 + 0.1, P["FlangeOD"] / 2,
                                                          PC["DriveHubFlangeX"][0], PC["DriveHubFlangeX"][1], yD,
                                                          zs), "printed", TolGreen, None, "FlangeHubSide"))
    # the parts of the belt that do not move: the arcs under the drive and the bottom idler with the strand between them
    # (CHANGED, v4: the strand, which falls 8 deg, is drawn as the box that covers it), the wraps over both top idlers,
    # the top span
    r0, r1 = g["BeltR0"], g["BeltR1"]
    bx0, bx1 = q["BeltX0"], q["BeltX1"]
    t0, t1 = PC["IdToothR"], PC["IdToothR"] + P["BeltT"]
    yd, yc = q["IdlerY"]["D"], q["IdlerY"]["C"]
    arcs = RingX(r0, r1, bx0, bx1, yD, zs).common(Box(bx0 - 1, bx1 + 1, yD - r1 - 1, yD + r1 + 1, zs - r1 - 1, zs))
    arcs = arcs.fuse(RingX(t0, t1, bx0, bx1, yB, zs).common(Box(bx0 - 1, bx1 + 1, yB - t1 - 1, yB + t1 + 1,
                                                                 zs - t1 - 1, zs)))
    # the strand: the lower common tangent of the two bottom pulleys, the belt's thickness under it
    ph = math.asin((r0 - t0) / (yB - yD))
    n_ = (math.sin(ph), -math.cos(ph))           # the normal under the line, which rises toward the idler
    s0, s1 = (yD + r0 * n_[0], zs + r0 * n_[1]), (yB + t0 * n_[0], zs + t0 * n_[1])
    spts = [s0, s1, (s1[0] + P["BeltT"] * n_[0], s1[1] + P["BeltT"] * n_[1]),
            (s0[0] + P["BeltT"] * n_[0], s0[1] + P["BeltT"] * n_[1])]
    sw = Part.makePolygon([V(bx0, y, z) for y, z in spts] + [V(bx0, spts[0][0], spts[0][1])])
    arcs = arcs.fuse(Part.Face(sw).extrude(V(bx1 - bx0, 0, 0)))
    arcs = arcs.fuse(RingX(t0, t1, bx0, bx1, yd, zi).common(Box(bx0 - 1, bx1 + 1, yd - t1 - 1, yd, zi, zi + t1 + 1)))
    arcs = arcs.fuse(RingX(t0, t1, bx0, bx1, yc, zi).common(Box(bx0 - 1, bx1 + 1, yc, yc + t1 + 1, zi, zi + t1 + 1)))
    arcs = arcs.fuse(Box(bx0, bx1, yd, yc, zi + t0, zi + t1))
    items.append(Item("BeltArcsCD", "LoopCD", arcs.removeSplitter(), "belt", TolRed))
    # idlers, axles, nuts
    ix0, ix1, ft = PC["IdX"][0], PC["IdX"][1], PC["IdFlangeT"]
    for n, yi in enumerate((yd, yc)):
        idl = RingX(PC["IdBoreR"], PC["IdToothR"], ix0 + ft, ix1 - ft, yi, zi).fuse(
            RingX(PC["IdBoreR"], PC["IdFlangeR"], ix0, ix0 + ft, yi, zi)).fuse(
            RingX(PC["IdBoreR"], PC["IdFlangeR"], ix1 - ft, ix1, yi, zi)).removeSplitter()
        items.append(Item("IdlerPulleyCD%d" % (n + 1), "LoopCD", idl, "bought", TolGrey))
        # CHANGED (#430): the axle drawn at the M5 tap drill inside the head (its thread), and the two shims
        items.append(Item("IdlerAxleCD%d" % (n + 1), "LoopCD", CylX(PC["IdBoreR"], PC["AxleNutX"][0], PC["HeadX"][0],
                                                                   yi, zi).fuse(
            CylX(PC["ScrewM5Tap"], PC["HeadX"][0], PC["HeadX"][1], yi, zi)).removeSplitter(), "bought", TolGrey))
        for sx_, nm_ in ((ix1, "P"), (ix0 - PC["ShimT"], "N")):
            items.append(Item("IdlerShimCD%d%s" % (n + 1, nm_), "LoopCD", RingX(PC["ShimR"][0], PC["ShimR"][1], sx_,
                                                                                sx_ + PC["ShimT"], yi, zi), "bought",
                              TolGrey))
        items.append(Item("IdlerNutCD%d" % (n + 1), "LoopCD", RingX(PC["IdBoreR"], PC["AxleNutR"], PC["AxleNutX"][0],
                                                                   PC["AxleNutX"][1], yi, zi), "bought", Dark))
    # ADDED (v4): the bottom idler (the same 20T) on an M5 axle cantilevered from a 6061 block beside the drive's hub; a
    # thin nut on the free end. CHANGED (#430): the block is the loop's tensioner (PC BotBlockX, TensionTravel)
    bix0, bix1 = PC["IdX"]
    idl = RingX(PC["IdBoreR"], PC["IdToothR"], bix0 + ft, bix1 - ft, yB, zs).fuse(
        RingX(PC["IdBoreR"], PC["IdFlangeR"], bix0, bix0 + ft, yB, zs)).fuse(
        RingX(PC["IdBoreR"], PC["IdFlangeR"], bix1 - ft, bix1, yB, zs)).removeSplitter()
    items.append(Item("IdlerPulleyCDBot", "LoopCD", idl, "bought", TolGrey))
    items.append(Item("IdlerAxleCDBot", "LoopCD", CylX(PC["IdBoreR"], PC["AxleNutX"][0], PC["BotBlockX"][0], yB, zs).fuse(
        CylX(PC["ScrewM5Tap"], PC["BotBlockX"][0], PC["BotBlockX"][1], yB, zs)).removeSplitter(), "bought", TolGrey))
    for sx_, nm_ in ((bix1, "P"), (bix0 - PC["ShimT"], "N")):
        items.append(Item("IdlerShimCDBot%s" % nm_, "LoopCD", RingX(PC["ShimR"][0], PC["ShimR"][1], sx_,
                                                                    sx_ + PC["ShimT"], yB, zs), "bought", TolGrey))
    items.append(Item("IdlerNutCDBot", "LoopCD", RingX(PC["IdBoreR"], PC["AxleNutR"], PC["AxleNutX"][0],
                                                       PC["AxleNutX"][1], yB, zs), "bought", Dark))
    bb0, bb1 = PC["BotBlockX"]
    bz0, bz1 = PC["BotBlockZ"]
    blk = Box(bb0, bb1, PC["BotBlockY"][0], PC["BotBlockY"][1], bz0, bz1).cut(
        CylX(PC["ScrewM5Tap"], bb0 - 1, bb1 + 1, yB, zs))
    # CHANGED (#430): 2 x M4 tapped through the block's face for its guide screws (no edge holes)
    sy_, szs_ = PC["BlockScrewYZ"]
    for zh in szs_:
        blk = blk.cut(CylX(PC["ScrewM4Tap"], bb0 - 1, bb1 + 1, sy_, zh))
    items.append(Item("IdlerBlockCDBot", "TowerCD", blk, "cut", TolBlue, None, "IdlerBlockCD"))
    # ADDED (#430): the block's steel angle on the cartridge sole (#442), its leg against the block's -x face under
    # the idler, with one
    # slot open at the leg's top for both guide screws over the tension travel, and the screws' sleeves in it
    ay0, ay1 = PC["AngleY"]
    tt, sr, at_ = PC["TensionTravel"], PC["AngleSlotR"], PC["AngleT"]
    # CHANGED (#442): the foot on the cartridge sole (z SoleT), its 2 x M3 flat head tapped in the sole; the leg cut to
    # AngleLeg - SoleT, so its top stays at AngleLeg (the idler's lowest tension travel keeps its clearance)
    ang_ = Box(bb0 - at_, bb0, ay0, ay1, SoleT, PC["AngleLeg"]).fuse(
        Box(PC["AngleFootX0"], bb0, ay0, ay1, SoleT, SoleT + at_)).removeSplitter()
    ang_ = ang_.cut(CylX(sr, bb0 - at_ - 1, bb0 + 1, sy_, min(szs_) - tt)).cut(
        Box(bb0 - at_ - 1, bb0 + 1, sy_ - sr, sy_ + sr, min(szs_) - tt, PC["AngleLeg"] + 1))
    rc_, rk_ = PC["ScrewM3Clear"], PC["ScrewM3CskR"]
    for yh in PC["AngleFootScrewY"]:
        ang_ = ang_.cut(Cyl(rc_, SoleT - 1.0, SoleT + at_ + 1, PC["AngleFootScrewX"], yh)).cut(
            Part.makeCone(rc_, rk_, rk_ - rc_, V(PC["AngleFootScrewX"], yh, SoleT + at_ - (rk_ - rc_)), V(0, 0, 1)))
    items.append(Item("IdlerBlockAngleCD", "TowerCD", ang_.removeSplitter(), "steel", Dark, None, "IdlerBlockAngleCD"))
    # ADDED (#442): the cartridge sole plate under the worm stage, the posts and the angle (SI.Soles Cartridge)
    items.append(Item("CartSolePlate", "TowerCD", SolePlate("Cartridge"), "cut", TolYellow, None, "CartSolePlate"))
    for n, zh in enumerate(szs_):
        items.append(Item("SleeveBlockCD%d" % (n + 1), "TowerCD", RingX(PC["SleeveR"][0], PC["SleeveR"][1],
                                                                        bb0 - at_ - PC["SleeveFloat"], bb0, sy_, zh),
                          "bought", TolGrey))
    # ADDED (#430): the jack screw, an M4 set screw in the base bar on the block's top edge (drawn at its major diameter
    # under the bar, at the tap drill in it)
    jx, jy = PC["JackXY"]
    items.append(Item("JackScrewCD", "TowerCD", Cyl(PC["JackR"], bz1, PC["BasePostZ1"], jx, jy).fuse(
        Cyl(PC["ScrewM4Tap"], PC["BasePostZ1"], bz1 + PC["JackL"], jx, jy)).removeSplitter(), "bought", TolGrey))
    # idler head on the spine's top. CHANGED (v3): inside SlideX, no tie lug; D's beam cable runs over its top
    hx0, hx1 = PC["HeadX"]
    hy0, hy1 = PC["HeadY"]
    head = Box(hx0, hx1, hy0, hy1, PC["SpineTop"], PC["HeadZ1"])
    # CHANGED (#430): the tongue in the spine's +x slot, with 2 x M4 flat head across the bore (see PC HeadX)
    ty = PC["HeadTongueHalfY"]
    head = head.fuse(Box(hx0, hx1, yL - ty, yL + ty, PC["HeadTongueZ0"], PC["SpineTop"])).removeSplitter()
    for yi in (yd, yc):
        head = head.cut(CylX(PC["ScrewM5Tap"], hx0 - 1, hx1 + 1, yi, zi))
    for zh in PC["HeadScrewZ"]:
        head = head.cut(CskX(hx0, hx1, yL, zh))
    items.append(Item("IdlerHeadCD", "TowerCD", head.removeSplitter(), "cut", TolYellow, None, "IdlerHeadCD"))
    # spine: CHANGED (v3): a hollow 3/4 in square steel tube on a solid steel saddle (see PC)
    sx0, sx1 = q["SpineX"]
    sy0, sy1 = q["SpineY"]
    bt = q["BaseTop"]
    w = PC["SpineWall"]
    tube = Box(sx0, sx1, sy0, sy1, PC["SaddleZ1"], PC["SpineTop"]).cut(
        Box(sx0 + w, sx1 - w, sy0 + w, sy1 - w, PC["SaddleZ1"] - 1, PC["SpineTop"] + 1))
    # CHANGED (v3, review): no cable runs inside the spine (D's beam cable goes over the idler head and down C's riser),
    # so its walls have no hole but the PE lead's: an M5 rivet nut in the -x face under the StorageTie (ADR-0009), with
    # the screw and ring lug ASSUMED 5 mm proud
    pz = PC["PeZ"]
    tube = tube.cut(CylX(2.1, sx0 - 1, sx0 + w + 1, yL, pz))
    # ADDED (#430): the idler head's slot down the +x wall (cut through the inner corner radii to the tongue's -x face)
    # and the 2 x M4 tapped holes in the -x wall; two spacers across the bore between them
    sy_ = PC["SpineSlotHalfY"]
    tube = tube.cut(Box(PC["HeadX"][0], sx1 + 1.0, yL - sy_, yL + sy_, PC["SpineSlotZ0"], PC["SpineTop"] + 1.0))
    for n, zh in enumerate(PC["HeadScrewZ"]):
        tube = tube.cut(CylX(PC["ScrewM4Tap"], sx0 - 1, sx0 + w + 1, yL, zh))
        items.append(Item("SpacerHeadCD%d" % (n + 1), "TowerCD", RingX(PC["SpacerR"][0], PC["SpacerR"][1], sx0 + w,
                                                                       PC["HeadX"][0], yL, zh), "bought", TolGrey))
    # ADDED (#436, #443): the spigot clamp's 2 x M4 clearance holes in the -x wall
    scx, scy = CartSpigotXY(q)
    for zc_ in PC["ClampZ"]:
        tube = tube.cut(CylX(2.25, sx0 - 1, sx0 + w + 1, scy, zc_))
    items.append(Item("CartSpine", "TowerCD", tube.removeSplitter(), "steel", Dark, None, "CartSpine"))
    items.append(Item("PeLugCD", "TowerCD", CylX(PC["PeLugR"], sx0 - PC["PeLugH"], sx0, yL, pz).fuse(
        CylX(2.0, sx0, sx0 + w, yL, pz)), "bought", TolGreen))
    # CHANGED (#436, #443): the saddle has the axial M5's clearance hole and the rail relief band at its top edge; the
    # spigot (15-60) stands on it in the tube's bore, with the counterbore, the axial hole and the clamp's 2 x M4 tapped
    # through into that hole (drawn at the tap drill)
    saddle = Box(PC["SaddleX0"], sx1, sy0, sy1, bt, PC["SaddleZ1"]).cut(Cyl(2.75, bt - 1, PC["SaddleZ1"] + 1, scx, scy))
    rd_, rh_ = PC["SaddleRelief"]
    for ya, yb_ in ((sy0 - 1.0, sy0 + rd_), (sy1 - rd_, sy1 + 1.0)):
        saddle = saddle.cut(Box(PC["RailX"] - PC["RailWR"] / 2 - 0.5, PC["RailX"] + PC["RailWR"] / 2 + 0.5, ya, yb_,
                                PC["SaddleZ1"] - rh_, PC["SaddleZ1"] + 1.0))
    items.append(Item("CartSaddle", "TowerCD", saddle, "steel", Dark, None, "CartSaddle"))
    hw_ = PC["SpigotW"] / 2
    sz0, sz1 = PC["SaddleZ1"], PC["SaddleZ1"] + PC["SpigotH"]
    cr_, cd_ = PC["AxialCbore"]
    spg = ChamferedSquare(scx - hw_, scx + hw_, scy - hw_, scy + hw_, sz0, sz1, PC["SpigotChamfer"]).cut(
        Cyl(2.75, sz0 - 1, sz1 + 1, scx, scy)).cut(Cyl(cr_, sz1 - cd_, sz1 + 1, scx, scy))
    for zc_ in PC["ClampZ"]:
        spg = spg.cut(CylX(PC["ScrewM4Tap"], scx - hw_ - 1, scx, scy, zc_))
    gw_, gd_ = PC["RailGroove"]
    for ya, yb_ in ((scy - hw_ - 1.0, scy - hw_ + gd_), (scy + hw_ - gd_, scy + hw_ + 1.0)):
        spg = spg.cut(Box(PC["RailX"] - gw_, PC["RailX"] + gw_, ya, yb_, sz0 - 1.0, sz1 + 1.0))
    items.append(Item("CartSaddleSpigot", "TowerCD", spg.removeSplitter(), "steel", Dark, None, "CartSaddleSpigot"))
    for k in "CD":
        f, sg = q["Face"][k], q["Sgn"][k]
        ry0, ry1 = sorted((f, f + sg * PC["RailHR"]))
        items.append(Item("Rail" + k, "TowerCD", Box(PC["RailX"] - PC["RailWR"] / 2, PC["RailX"] + PC["RailWR"] / 2,
                                                     ry0, ry1, bt, PC["SpineTop"]), "bought", TolGrey))
    # ADDED (v3, #282 review): the rails run from the base plate's top, so the base plate (under the blocks, between
    # the belt slots) is each block's bottom stop while the block is still wholly on its rail; the idler head is the top
    # stop (Joints prints both gaps)
    # base: CHANGED (v3): two posts at x <= 248.5 and a plate over the pulley, inside SlideX (see PC)
    px0, px1 = PC["BasePostX"]
    by0, by1 = PC["BasePostY"][0][0], PC["BasePostY"][1][1]
    for n, (y0, y1) in enumerate(PC["BasePostY"]):
        post = Box(px0, px1, y0, y1, SoleT, PC["BasePostZ1"])      # CHANGED (#442): on the sole
        if n == 1:
            # ADDED (v3, interface revision B): the beam plugs' tie point, two 3.5 mm holes across the post near its +y
            # face for a cable tie, beside the beam plug stow (OperatingRules)
            for zt in (10.0, 22.0):
                post = post.cut(CylX(1.75, px0 - 1, px1 + 1, y1 - 3.5, zt))
            # ADDED (v4): the library beam cables' tie point in C's riser (SI.CableTies L6), two 3.5 mm holes across
            # the post 3.5 from its +x face
            # CHANGED (#497): 3.0 holes at x px1 - PostTieX (were 3.5 at px1 - 3.5), clear of the base bar's M5 through
            # the post (FX PostScrewX): web 1.0, wall 1.0; the tie at most 2.5 wide (ASSUMED)
            for zt in (40.0, 50.0):
                post = post.cut(CylY(1.5, y0 - 1, y1 + 1, px1 - FX["PostTieX"], zt))
        items.append(Item("BasePostCD%d" % (n + 1), "TowerCD", post, "cut", Dark, None, "BasePost%d" % (n + 1)))
    bar = Box(PC["SaddleX0"], sx1, by0, PC["BaseBarCY"], PC["BasePostZ1"], bt).fuse(
        Box(PC["SaddleX0"], px1, PC["BaseBarCY"], by1, PC["BasePostZ1"], bt))
    m = PC["SlotMargin"]
    for k in "CD":
        y0, y1 = q["RunY"][k]
        bar = bar.cut(Box(bx0 - m, bx1 + PC["SlotMarginX1"], y0 - m, y1 + m, PC["BasePostZ1"] - 1, bt + 1))
    # ADDED (#430): the bottom idler's jack screw, tapped M4 (drawn at the tap drill)
    bar = bar.cut(Cyl(PC["ScrewM4Tap"], PC["BasePostZ1"] - 1, bt + 1, PC["JackXY"][0], PC["JackXY"][1]))
    # ADDED (#436): the spigot's axial M5, tapped through the bar (drawn at the tap drill)
    bar = bar.cut(Cyl(PC["ScrewM5Tap"], PC["BasePostZ1"] - 1, bt + 1, scx, scy))
    # ADDED (#427, storage lead 2026-12-08): the notch over the cartridge worm motor's lower screw head (FX)
    nxB, nyB = FX["BaseBarMotorNotch"]
    bar = bar.cut(Box(PC["SaddleX0"] - 1.0, nxB, nyB, by1 + 1.0, PC["BasePostZ1"] - 1, bt + 1))
    items.append(Item("BaseBarCD", "TowerCD", bar.removeSplitter(), "steel", Dark, None, "BaseBar"))
    # ADDED (#441): the lower half's +x face trimmed under the base bar's y band (PC ServiceTrimGap off the bar), so it
    # lifts off its carriers past the bar at a wheel swap with that much room (it stood 0.25 off it)
    bb_ = bar.BoundBox
    cutB = Box(bb_.XMin - PC["ServiceTrimGap"], q["HousingX1"] + 1.0, bb_.YMin - PC["ServiceTrimGap"],
               bb_.YMax + PC["ServiceTrimGap"], P["Hz"][0] - 1.0, P["SplitZ"] + 0.01)
    # and its -x face trimmed to PC ServiceTrimGap off the library worm motor (it stood 0.5 off it), over the motor's
    # y band, for the same lift (the library stage is not turned: its motor's +x face is LibShaftX + Hu[1] + MotorL)
    mx = P["LibShaftX"] + P["Hu"][1] + P["MotorL"]
    my = (P["LibWheelY"] - P["MotorSide"] / 2, P["LibWheelY"] + P["MotorSide"] / 2)
    cutM = Box(mx - 1.0, mx + PC["ServiceTrimGap"], my[0] - PC["ServiceTrimGap"], my[1] + PC["ServiceTrimGap"],
               P["Hz"][0] - 1.0, P["SplitZ"] + 0.01)
    for it in items:
        if it.Name == "CartHousingLower":
            it.Shape = it.Shape.cut(cutB).cut(cutM).removeSplitter()
    return items


# ---------------------------------------------------------------------------------------------------- references
# ---------------------------------------------------------------------------------------------- the library cages
# ADDED (#482, teardown set C, C10 and C11): the library cages A and B as built parts. Each cage is one unit that lifts
# off upward with no tool: a printed top ring (15-98 A, 15-99 B), a printed base ring (15-100 A, 15-101 B) and eight 6 mm
# stainless rods epoxied into both (six guide rods, two straddling each lobe ear, as the L-E reference; two key rods,
# C11). The spider ring and its three legs (SI.LibSpider) are gone: the spider ring sat under the pad at r 45..65.5 and
# stopped the lift-off. Both rings stay outside r RingR[0] (1.5 off the pad, LibPadR1 58), so the whole cage passes the
# pad, the pad arm and a loaded stack on its way up (a mask's frame r 56, its lobe ears through the top ring's ear
# passes, its label ear at 270 through the label pass).
# Location and retention (storage lead, 2026-12-09: positive retention, a mask pick or a hand bump cannot lift it): the
# top ring's tab lies on the head plate 15-14 and drops over two M3 set screws, tapped in 15-14 with their tops flush
# with the tab's top, as locating pins (the plate's top is crowded with the beam leads, and the head comes down to
# 338.9 there, so no screw head can stand on the tab); the base ring's peg drops into a printed socket screwed to the
# spine fin 15-12 (15-102 A, 15-103 B), and a knurled M3 thumb screw through the socket's wall and the peg locks the cage
# down (finger tight, no tool). Both seats are on the tower, so a sole's shims move the cage with it. Two loose printed
# legs per cage (15-104, 4 alike) stand on the bench under the base ring's far side and carry it there; the issue's
# third leg is the fin socket. Each cage fits one way only: the tab's two holes, the pins and the peg are at one place,
# and cage A's tab does not reach 15-14 on column B.
# C11: two key rods per cage at 30 and 150 deg (SI.LabelSeatings less the front 270): a correctly seated mask has only
# its frame (r 56) there; a mask loaded 120 deg off puts its label ear (r 51.7..72.5) on a key and stops at the top,
# where the operator sees it (the owner's ear-to-front rule, #240, issue #396).
CG = dict(
    RodD=6.0, RodHoleD=6.2,          # 6 mm 304 rod (Misumi PSSFG6-240, bought to length, #501), epoxied in 6.2 holes
    RodZ=(97.0, 337.0),              # every rod (guide and key) from the base ring's bottom to the top ring's top: 240
    KeyDeg=(30.0, 150.0), KeyR=69.0,    # C11: key rods at the label ear's two wrong seatings, centred at r 69
    TopR=(59.5, 69.0), TopZ=(332.5, 337.0),     # top ring band; 69 reaches LibColXMax (136.5) at 0 deg on A
    BaseR=(59.5, 68.0), BaseZ=(97.0, 102.0),    # base ring band, at the old spider's height (2.0 over the housing)
    EarPass=(5.0, 67.5),             # top ring open over |t| < 5.0 (EarWidth 9 / 2 + 0.5) inside r 67.5 (MaskEarR + 1)
    LabelPass=(8.25, 73.5),          # and over |t| < 8.25 (LabelEarW / 2 + 1) inside r 73.5 (LabelEarR1 + 1) at 270
    KeyBossR=4.2,
    # base ring: the sector left out round the pad arm, its root block and the carriage plate (deg), and the cut
    # 1.0 off the spine fin's -x face (x FinCutX) near its ends
    BaseGap=dict(A=(55.0, 100.0), B=(260.0, 305.0)), FinCutX=47.0,
    FinCutY=dict(A=(150.0, 176.0), B=(200.0, 234.0)),
    # top ring A: cut 1.0 under the head plate's -y edge (y 170) over its narrow part; top ring B: the slot over pad arm
    # B, which reaches z 334.5 at the top of its travel (A's reaches 331.0, under the ring)
    TopCutA=(47.0, 98.0, 169.0), ArmSlotB=(68.0, 76.5),
    # a notch under the top ring over the fin's top (332.09), to 1.0 over it, so the ring stays one piece there
    TopCutFin=dict(A=(47.0, 54.0, 150.0, 176.0), B=(47.0, 54.0, 198.0, 234.0)), FinNotchZ=333.6,
    # CHANGED (#482, storage lead): the notch 1.5 over the fin's top (332.09), was 1.0; the lift-off sweep takes the
    # notched ring, so the fin's top stands 1.5 under the swept ring (the gate, LiftGap, is 1.0)
    # CHANGED (#482, storage lead): 2.1 (was 1.2), so the cage lifting past the beam arms keeps LiftGapBeam (2.0); both
    # rings are cut this far off the library beam arms and tabs in plan (SI.BeamMounts)
    BeamArmClear=2.1,
    # tab on 15-14 (TabZ band, as the beam mounts' tabs: under the head's inner volume at 338.9), clear of the beam
    # leads on the plate (SI.BeamLeads), the head angles' screw heads (x <= 64.4) and the hole (from y 185.1): x span,
    # the far y; on B the bridge from the plate to the ring stands 1.1 over pad arm B (334.5 at the top of travel)
    # (B's tab from y 205: the column keep-in above 337 is r 80 round B's axis)
    # CHANGED (#497): B's tab from y 204.8 (205.0 before), so its pin holes keep the printed wall with the pins 0.25 in
    TabX=(65.5, 79.5), TabY=dict(A=(150.0, 179.0), B=(204.8, 236.0)), TabT=1.5, BridgeZB=335.6,
    # CHANGED (#497): B's pins 0.25 in from the head plate's +y edge (y 210), so SendCutSend taps them (2.50 from it
    # before, under its tap hole / 2 + 0.056 in = 2.72)
    Pins=dict(A=((69.0, 174.5), (76.0, 174.5)), B=((69.0, 207.25), (76.0, 207.25))), PinL=6.0, PinHole=3.3,
    # the peg under the base ring (r, deg) into the fin socket's hole (PegHole, its radius, from SocketHoleZ0); the
    # socket on the fin's -x face; the lock: a knurled M3 thumb screw (x 16 since #494) along +x through the socket's -x wall, the
    # peg and into the socket's +x wall, so the peg hangs on the screw in double shear (CHANGED, #482 review: M3 x 9
    # into the peg only; the socket 2 lower, the peg 2.5 longer, so 3.85 of peg stays under the screw's hole).
    # CHANGED (#482, second review): the peg r 3.5 (was 3.0) for its net section across the layers, peg A at 119 deg
    # (was 118) to keep 1.0 between its hole and the socket screw's counterbore (15-12's hole stays), the socket's
    # -x face at x 30 (was 32) for 2.9 of thread there, the lock M3 x 14 (was x 12) for 2.5 of thread in the +x wall,
    # its tip 2.0 off the fin
    Peg=dict(A=(63.5, 119.0), B=(63.5, 242.0)), PegR=3.5, PegZ=85.5, PegHole=3.8, SocketHoleZ0=85.0,
    # (B's -x face at 30.5: its -x, -y corner stays inside the library tower's keep-in, r 80 round B's axis)
    Socket=dict(A=(30.0, 152.0, 172.0), B=(30.5, 213.0, 235.0)), SocketZ=(82.0, 96.0),
    SocketScrew=dict(A=167.3, B=218.0), SocketScrewZ=90.0, SocketCbore=(3.25, 3.5), SocketScrewL=16.0, SocketSeatX=35.5,
    # CHANGED (#494, owner 2026-12-09): the lock is a generic knurled thumb screw, McMaster 99607A273 (18-8, flared
    # collar, M3 x 16 under the collar, in stock; read 2026-12-09), used uncut (no cutting, drilling or tapping beyond
    # assembly, the owner's goal): no stocked knurled M3 x 14 was found. Its head is a 6 x 3.5 collar and a 7.5 x 3
    # knurl (the page's drawing); was one 8 x 5 cylinder (McMaster 92545A, low profile, 5 to 7 weeks). The collar seats
    # on a printed boss (LockBoss: radius, height) on the socket's -x face round the hole; its tip ends about 3.6 to
    # 4.1 off the fin with about 3.0 to 3.5 of thread in the +x wall (#495 review), and 2.0 more thread in the -x wall. DIN 464 (McMaster 92558A340, a 12 x 2.5
    # knurl on a 6 x 5 collar) was tried and rejected: its knurl came 0.46 from the base ring, under LiftGap 1.0
    LockZ=91.0, LockL=16.0, LockHead=(6.0, 3.5, 7.5, 3.0), LockHole=3.3, LockBoss=(3.5, 2.0),
    # ADDED (#482 review): the socket's anti-rotation lip, in the fin's plane against the fin's y edge (A: its -y edge,
    # B: its +y edge) over the socket's height, so the socket cannot turn about its one screw; and the retention gate:
    # RetainN up on the cage (over the 94 to 110 N tower stall, LA StallN), the lock screw 18-8 stainless at ISO 3506
    # A2-50's Rp0.2 210 MPa (ASSUMED: the thumb screw's class is not read), the M3 minor diameter 2.387 (ISO 724)
    RetainN=150.0, LockYield=210.0, M3Minor=2.387,
    # ADDED (#482 review): the top ring's bridges over the lobe ears at 120 and 240 deg out to r 72 (4.5 wide, were 1.5);
    # the 0 deg bridges stay at r 69, held there by LibColXMax (A: D's tube; B: the same interface bound)
    BridgeR=72.0, BridgeHalf=12.0, BridgeDeg=(120.0, 240.0),
    # ADDED (#482 review): a breakaway print tie across the top ring's label gap at 270 deg, in its print STEP only (cut
    # off after the rods' epoxy cures; it would stop a mask's label ear): r 61..65, 1.0 tall at the ring's bottom
    Tie=dict(R=(61.0, 65.0), H=1.0, Over=1.5),
    # loose legs (15-104): a post r 5 at the old spider leg places (SI.SpiderLegXY, inside its keep-in boxes) and a
    # head under the base ring, radial r 50..70, 12 wide, z 85..97
    LegDeg=dict(A=(240.0, 330.0), B=(30.0, 120.0)), LegPostR=5.0, LegHead=(50.0, 70.0, 6.0, 85.0),
    Lift=250.0,                      # the lift-off check's travel, seated to +250 (C10 reviewer fix)
    # ADDED (#482, storage lead 2026-12-09, as #487): the swept cage keeps LiftGap to every part it is not seated on,
    # LiftGapBeam to the beam arms and holders (an optical alignment a knock would move)
    LiftGap=1.0, LiftGapBeam=2.0,
    XMin=1.5,                        # both rings cut 0.5 inside the column keep-ins' x 1.0 (SI LibraryTower)
    Mark=dict(Depth=0.6, ArrowDeg=(258.0, 282.0), MaxDeg=300.0),   # deboss: the front arrows, the MAX tick
)


def _Polar(cx, cy, r, a):
    return cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))


def _Sector(cx, cy, r0, r1, z0, z1, a0, a1):
    """An annular sector from a0 to a1 deg (counterclockwise)."""
    s = Part.makeCylinder(r1, z1 - z0, V(cx, cy, z0), V(0, 0, 1), a1 - a0).cut(Cyl(r0, z0 - 1, z1 + 1, cx, cy))
    s.rotate(V(cx, cy, 0), V(0, 0, 1), a0)
    return s


def _Pass(cx, cy, a, half, r1, z0, z1):
    """The plan band |t| < half from the axis out to r1 along the ray at a deg, as a solid z0..z1."""
    b = Box(0.0, r1, -half, half, z0, z1)
    b.rotate(V(0, 0, 0), V(0, 0, 1), a)
    b.translate(V(cx, cy, 0))
    return b


def CageRods(g, key):
    """(name, x, y, kind) of a cage's rods: the six guide rods of the L-E reference and the two key rods (C11)."""
    cx, cy = g["Col"][key]
    out = []
    for a in (0.0, 120.0, 240.0):
        t = math.radians(a)
        for s in (-1, 1):
            rx = cx + P["CageRodR"] * math.cos(t) - s * P["CageRodT"] * math.sin(t)
            ry = cy + P["CageRodR"] * math.sin(t) + s * P["CageRodT"] * math.cos(t)
            out.append(("CageRod%s_%03.0f%s" % (key, a, "p" if s > 0 else "m"), rx, ry, "guide"))
    for a in CG["KeyDeg"]:
        x, y = _Polar(cx, cy, CG["KeyR"], a)
        out.append(("CageKey%s_%03.0f" % (key, a), x, y, "key"))
    return out


def BeamArmCuts(key, z0, z1):
    """ADDED (#482): the plan cut round column key's library beam arms and tabs, CG BeamArmClear off them, z0..z1."""
    c_ = CG["BeamArmClear"]
    cut = None
    for side in ("Rx", "Tx"):
        for e in SI.BeamMounts["Library" + key][side]:
            if e[0] == "arm":
                (xa_, ya_), (xb_, yb_), w_ = e[1], e[2], e[3]
                L_ = math.hypot(xb_ - xa_, yb_ - ya_)
                bar = Box(-c_, L_ + c_, -w_ / 2 - c_, w_ / 2 + c_, z0, z1)
                bar.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(math.atan2(yb_ - ya_, xb_ - xa_)))
                bar.translate(V(xa_, ya_, 0))
            elif e[0] in ("box", "tab"):
                bar = Box(e[1] - c_, e[2] + c_, e[3] - c_, e[4] + c_, z0, z1)
            else:
                continue
            cut = bar if cut is None else cut.fuse(bar)
    return cut


def CageTie(key, g):
    """ADDED (#482 review): the breakaway print tie across top ring key's label gap at 270 deg (CG Tie), joining the ring
    either side; in the print STEP only, cut off after the rods' epoxy cures."""
    cx, cy = g["Col"][key]
    z0 = CG["TopZ"][0]
    half = CG["LabelPass"][0] + CG["Tie"]["Over"]
    t = Box(-half, half, cy - CG["Tie"]["R"][1], cy - CG["Tie"]["R"][0], z0, z0 + CG["Tie"]["H"])
    t.translate(V(cx, 0, 0))
    return t


def CageParts(g):
    """ADDED (#482): the library cages (see CG): (refs, fixed). The refs are the lift-off units (rings, rods, the
    thumb screws) and the loose legs; the fixed parts are the fin sockets. Each lift-off item carries .Lift, its pieces
    as (solid, z0, z1) prisms, for the lift-off sweep (CageLiftChecks)."""
    refs, fixed = [], []
    rr = CG["RodHoleD"] / 2
    for key in ("A", "B"):
        cx, cy = g["Col"][key]
        rods = CageRods(g, key)
        z0, z1 = CG["TopZ"]
        # ---- top ring
        band = _Sector(cx, cy, CG["TopR"][0], CG["TopR"][1], z0, z1, 0.0, 360.0)
        for a in CG["BridgeDeg"]:          # ADDED (#482 review): the wide bridges over the 120 and 240 deg lobe ears
            band = band.fuse(_Sector(cx, cy, CG["TopR"][1] - 0.5, CG["BridgeR"], z0, z1, a - CG["BridgeHalf"],
                                     a + CG["BridgeHalf"]))
        for a in (0.0, 120.0, 240.0):
            band = band.cut(_Pass(cx, cy, a, CG["EarPass"][0], CG["EarPass"][1], z0 - 1, z1 + 1))
        band = band.cut(_Pass(cx, cy, SI.Item["LabelAngle"], CG["LabelPass"][0], CG["LabelPass"][1], z0 - 1, z1 + 1))
        for nm, x, y, kind in rods:
            if kind == "key":
                band = band.fuse(Cyl(CG["KeyBossR"], z0, z1, x, y))
        if key == "A":
            xa, xb, yc = CG["TopCutA"]
            band = band.cut(Box(xa, xb, yc, yc + 60.0, z0 - 1, z1 + 1))
        else:
            xa, xb = CG["ArmSlotB"]
            band = band.cut(Box(xa, xb, cy - 80.0, cy - 50.0, z0 - 1, z1 + 1))
        band = band.cut(BeamArmCuts(key, z0 - 1, z1 + 1))     # CHANGED (#482): the helper
        band = band.cut(Box(-100.0, CG["XMin"], cy - 100.0, cy + 100.0, z0 - 1, z1 + 1)).removeSplitter()
        fa, fb, fc, fd = CG["TopCutFin"][key]
        # CHANGED (#482, storage lead): the lift-off sweep takes the notched band, as two prisms: outside the notch's
        # plan from z0, over it from FinNotchZ (the notch is 1.5 over the fin's top)
        nbox = Box(fa, fb, fc, fd, z0 - 1, z1 + 1)
        bandLift = [(band.cut(nbox).removeSplitter(), z0, z1),
                    (band.common(Box(fa, fb, fc, fd, CG["FinNotchZ"], z1 + 1)).removeSplitter(), CG["FinNotchZ"], z1)]
        band = band.cut(Box(fa, fb, fc, fd, z0 - 1, CG["FinNotchZ"])).removeSplitter()
        tx0, tx1 = CG["TabX"]
        ty0, ty1 = CG["TabY"][key]
        hz0, hz1 = LA["HeadZ0"], LA["HeadZ0"] + LA["HeadT"]
        tz1 = hz1 + CG["TabT"]
        ny0, ny1 = LA["HeadNarrowY"]
        clr = Cyl(CG["TopR"][0], z0 - 1, tz1 + 1, cx, cy)
        if key == "A":
            over = Box(tx0, tx1, ny0, ty1, hz1, tz1)                       # on the plate
            bz0 = z0
            bridge = Box(tx0, tx1, ty0, ny0 - P["MinGap"], bz0, tz1).cut(clr)    # ring to the plate's edge
            lip = Box(tx0, tx1, ny0 - P["MinGap"], ny0, hz1, tz1)
        else:
            over = Box(tx0, tx1, ty0, ny1, hz1, tz1)
            bz0 = CG["BridgeZB"]
            bridge = Box(tx0, tx1, ny1 + P["MinGap"], ty1, bz0, tz1).cut(clr)
            lip = Box(tx0, tx1, ny1, ny1 + P["MinGap"], hz1, tz1)
        top = band.fuse(over).fuse(bridge).fuse(lip).removeSplitter()
        lift = bandLift + [(bridge, bz0, tz1), (over.fuse(lip).removeSplitter(), hz1, tz1, {"LibHeadPlate"})]
        for nm, x, y, kind in rods:
            top = top.cut(Cyl(rr, z0 - 1, tz1 + 1, x, y))
        # deboss (C10 d, C11): two arrows pointing at the label pass (front, 270), the MAX tick (S0 is 7.0 over the
        # ring's top face: a full column's top mask stands one and a third masks over it)
        dz = CG["Mark"]["Depth"]
        rm = (CG["TopR"][0] + CG["EarPass"][1]) / 2
        for a in CG["Mark"]["ArrowDeg"]:
            sgn = -1.0 if a > SI.Item["LabelAngle"] else 1.0      # pointing toward 270
            pts = []
            for da, dr in ((0.0, -2.5), (0.0, 2.5), (sgn * 5.0, 0.0)):
                pts.append(V(*_Polar(cx, cy, rm + dr, a + da), z1 - dz))
            tri = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, dz + 1.0))
            top = top.cut(tri)
        tick = _Pass(cx, cy, CG["Mark"]["MaxDeg"], 0.5, CG["TopR"][1] - 1.0, z1 - dz, z1 + 1.0).cut(
            Cyl(CG["TopR"][0] + 1.0, z1 - 2, z1 + 2, cx, cy))
        top = top.cut(tick)
        # C10 (c): a 1 x 45 deg lead-in on the top ring's inner top edge
        top = top.cut(Part.makeCone(CG["TopR"][0], CG["TopR"][0] + 1.01, 1.01, V(cx, cy, z1 - 1.0))).removeSplitter()
        it = Item("CageRing" + key, "Ref" + key, top, "printed", TolPurple, None, "CageTopRing" + key)
        it.Lift = lift
        refs.append(it)
        # ---- base ring
        b0, b1 = CG["BaseZ"]
        ga, gb = CG["BaseGap"][key]
        base = _Sector(cx, cy, CG["BaseR"][0], CG["BaseR"][1], b0, b1, gb, ga + 360.0)
        for nm, x, y, kind in rods:
            if kind == "key":
                base = base.fuse(Cyl(CG["KeyBossR"], b0, b1, x, y))
        base = base.cut(Box(-100.0, CG["XMin"], cy - 100.0, cy + 100.0, b0 - 1, b1 + 1))
        fy0, fy1 = CG["FinCutY"][key]
        base = base.cut(Box(CG["FinCutX"], CG["FinCutX"] + 40.0, fy0, fy1, b0 - 1, b1 + 1))
        base = base.cut(BeamArmCuts(key, b0 - 1, b1 + 1))     # ADDED (#482, storage lead): LiftGapBeam on the lift
        pr, pa = CG["Peg"][key]
        px, py = _Polar(cx, cy, pr, pa)
        peg = Cyl(CG["PegR"], CG["PegZ"], b0, px, py)
        lift = [(base.removeSplitter(), b0, b1), (peg, CG["PegZ"], b0, {"CageSocket" + key})]
        base = base.fuse(peg)
        for nm, x, y, kind in rods:
            base = base.cut(Cyl(rr, b0 - 0.01, b1 + 1, x, y))
        it = Item("CageBase" + key, "Ref" + key, base.removeSplitter(), "printed", TolPurple, None,
                  "CageBaseRing" + key)
        it.Lift = lift
        refs.append(it)
        # ---- rods (bought, 6 x 240)
        for nm, x, y, kind in rods:
            rod = Cyl(CG["RodD"] / 2, CG["RodZ"][0], CG["RodZ"][1], x, y)
            it = Item(nm, "Ref" + key, rod, "bought", TolGrey)
            it.Lift = [(rod, CG["RodZ"][0], CG["RodZ"][1])]
            refs.append(it)
        # ---- the lock: a knurled thumb screw (bought) through the socket's -x wall into the peg, head outside it
        sx0, sy0, sy1 = CG["Socket"][key]
        cd_, ch_, kd_, kh_ = CG["LockHead"]       # CHANGED (#494): the collar and the knurl, on the socket's boss
        hx0 = sx0 - CG["LockBoss"][1]
        th = CylX(cd_ / 2, hx0 - ch_, hx0, py, CG["LockZ"]).fuse(
            CylX(kd_ / 2, hx0 - ch_ - kh_, hx0 - ch_, py, CG["LockZ"]))    # its head (the shank is in the holes)
        it = Item("CageThumb" + key, "Ref" + key, th, "bought", Dark)
        it.Lift = []          # it comes out before the lift
        refs.append(it)
        # ---- the fin socket (fixed: screwed to the fin)
        fx0 = LA["SpineX"][0] - LA["FinT"]
        so = Box(sx0, fx0, sy0, sy1, CG["SocketZ"][0], CG["SocketZ"][1])
        # ADDED (#482 review): the anti-rotation lip against the fin's y edge, in the fin's plane (designed contact)
        fy0_, fy1_ = LA["FinY"]
        lip = (Box(fx0, fx0 + LA["FinT"], sy0, fy0_, CG["SocketZ"][0], CG["SocketZ"][1]) if sy0 < fy0_ else
               Box(fx0, fx0 + LA["FinT"], fy1_, sy1, CG["SocketZ"][0], CG["SocketZ"][1]))
        # ADDED (#494): the boss under the lock's collar, round the lock's hole on the -x face
        boss = CylX(CG["LockBoss"][0], sx0 - CG["LockBoss"][1], sx0 + 0.5, py, CG["LockZ"])
        so = so.fuse(lip).fuse(boss).cut(Cyl(CG["PegHole"], CG["SocketHoleZ0"], CG["SocketZ"][1] + 1, px, py))
        fixed.append(Item("CageSocket" + key, "LibTower", so.removeSplitter(), "printed", TolPurple, None,
                          "CageSocket" + key))
        # ---- the loose legs (15-104, alike)
        for n_, a in enumerate(CG["LegDeg"][key]):
            lx, ly = _Polar(cx, cy, SI.LibSpider["LegR"], a)
            r0, r1, hw, hz = CG["LegHead"]
            leg = Cyl(CG["LegPostR"], 0.0, hz, lx, ly).fuse(_Pass(cx, cy, a, hw, r1, hz, b0).cut(
                Cyl(r0, hz - 1, b0 + 1, cx, cy))).removeSplitter()
            refs.append(Item("CageLeg%s%d" % (key, n_ + 1), "Ref" + key, leg, "printed", TolPurple, None, "CageLeg"))
    return refs, fixed


# ADDED (#482, teardown set C, C14): printed guards at the top idlers. The library idler (the 20T on its two cheeks
# under 15-14) is open toward +x, between the cheeks' edges and C's tube: a printed cover (15-105) closes that side, a
# shield at x LibShield from just under the plate's top down to z 310, on a block under the plate's wide part between the
# cheeks, held by 1 x M3 from below, tapped in 15-14 (the block 1.2 off the cheeks, 1.1 off the belt's +x run).
# The cartridge top idlers: the issue's cap over 15-43 does not fit. Over the top span, C1's beam lead runs at z 345.9
# 1.9 over the belt (SI.BeamLeads CB1 Rx), and over the idler head at z 342 (x 251); at y < 140 the head's D work volume
# comes down to 332.7 at x <= 236, beside idler 1, and the CB1 Rx holder and arm stand over its -x side. So this guards
# idler 2 (C's side) on its -x face only (the coordinator's fallback): a printed shield (15-106) standing on the
# StorageTie bracket 15-87's top, bonded with epoxy (it carries no load but a hand's touch; the storage lead's rule for
# the beam holders), 1.0 off carriage C's blocks, C's tube and the StorageTie. Idler 1 (D's side) and the top span stay
# open: the operator keeps hands off the cartridge tower's top while it runs (OperatingRules).
GD = dict(
    LibShield=(133.8, 135.0), LibShieldY=(180.0, 209.1), LibShieldZ=310.0,
    LibBlock=(125.8, 135.0, 187.0, 201.0, 323.0), LibScrew=(129.5, 194.0), LibScrewL=12.0,
    CartFoot=(226.0, 233.5, 155.6, 161.0), CartWall=(232.3, 233.5, 155.6, 167.0), CartWallZ1=341.0,
    # (the shield's top 0.14 under the head's inner work volume at C, 341.14)
)


def IdlerGuards(g):
    """ADDED (#482, C14): the library idler's +x cover (15-105) and the shield on cartridge idler 2's -x face (15-106)."""
    hz0 = LA["HeadZ0"]
    hz1 = hz0 + LA["HeadT"]
    x0, x1 = GD["LibShield"]
    y0, y1 = GD["LibShieldY"]
    bx0, bx1, by0, by1, bz0 = GD["LibBlock"]
    lib = Box(x0, x1, y0, y1, GD["LibShieldZ"], hz1).fuse(Box(bx0, bx1, by0, by1, bz0, hz0))
    # ADDED (#482 review): a key from the shield to the head plate's +x edge (LA CheekX[1]), over the plate's thickness:
    # it bears on that edge both sides of the one screw, so the guard cannot turn about it (designed contact); from
    # 1.2 over the plate's underside, which the cheeks' tops reach at the top of their take-up
    lib = lib.fuse(Box(LA["CheekX"][1], x0, y0, y1, hz0 + 1.2, hz1)).removeSplitter()
    tp = TieJoint["P"]
    fx0, fx1, fy0, fy1 = GD["CartFoot"]
    wx0, wx1, wy0, wy1 = GD["CartWall"]
    cart = Box(fx0, fx1, fy0, fy1, tp["Z"][1], tp["Z"][1] + 3.0).fuse(
        Box(wx0, wx1, wy0, wy1, tp["Z"][1], GD["CartWallZ1"])).removeSplitter()
    return [Item("IdlerGuardAB", "LibTower", lib, "printed", TolPurple, None, "LibIdlerGuard"),
            Item("IdlerGuardCD", "TowerCD", cart, "printed", TolPurple, None, "CartIdlerGuard")]


def References(g):
    items = []
    for key in ("A", "B"):
        cx, cy = g["Col"][key]
        arm = ArmAngle(g, key)
        # CHANGED (#482): the cages are built parts (CageParts); the reference rods, top ring segments, spider ring and
        # spider legs are gone
        pass
    cageRefs, _ = CageParts(g)
    items += cageRefs
    rb, ro = P["TubeBore"] / 2, P["TubeBore"] / 2 + P["TubeWall"]
    for key, rim in (("C", P["CPick"] - g["CartP"] - 1.0), ("D", g["DLandTop"])):
        cx, cy = g["Col"][key]
        tz0 = P["TubeZ0"][key]
        tube = Cyl(ro, tz0, rim, cx, cy).cut(Cyl(rb, tz0 - 1, rim + 1, cx, cy))
        if True:
            # CHANGED, new (lane cart-d): 45 deg lead-in on the inside of D's rim, inside the 2 mm wall. CHANGED (#475):
            # on C's rim too (round one's condition 1: a hand-placed handful has a 3.0 capture)
            ch = P["DRimChamfer"]
            tube = tube.cut(Part.makeCone(rb, rb + ch + 0.5, ch + 0.5, V(cx, cy, rim - ch)))
        # CHANGED (v3, interface revision): two flats, the full height: one at x = SlideX (the box's slide), one facing
        # the spine 1.0 mm inside the r its carriage blocks' -x corners reach (MinGap); both leave >= 1.5 mm of wall
        q = CartGeom(g)
        tube = tube.cut(Box(PC["SlideX"], PC["SlideX"] + 20, cy - ro - 1, cy + ro + 1, tz0 - 1, rim + 1))
        bxc, byc = PC["RailX"] - PC["BlkW"] / 2, q["BlockTop"][key]
        dc = math.hypot(bxc - cx, byc - cy)
        df = dc - PC["TubeFlatGap"]
        a = ArmAngle(g, key)
        # CHANGED (#460): no flat facing the spine where the block's -x corner lies in the web slot with MinGap
        inSlot = SlotOffset(g, key, bxc, byc) <= P["TubeSlotW"] / 2 - P["MinGap"]
        if PC["SlideX"] - cx - rb < PC["TubeMinWall"] - 1e-6 or (not inSlot and df - rb < PC["TubeMinWall"] - 1e-6):
            raise ValueError("tube %s: a flat leaves under %.1f mm of wall" % (key, PC["TubeMinWall"]))
        if not inSlot:
            cut = Part.makeBox(20, 2 * ro + 2, rim - tz0 + 2, V(df, -ro - 1, tz0 - 1))
            cut.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(math.atan2(byc - cy, bxc - cx)))
            cut.translate(V(cx, cy, 0))
            tube = tube.cut(cut)
        slot = Part.makeBox(ro + 5, P["TubeSlotW"], rim - tz0 + 2, V(0, -P["TubeSlotW"] / 2, tz0 - 1))
        slot.rotate(V(0, 0, 0), V(0, 0, 1), a)
        slot.translate(V(cx, cy, 0))
        tube = tube.cut(slot)
        # ADDED (#475): the magazine's four comb ledges and the key notch in the bottom edge
        ledges, mcut = MagTubeFeatures(g, key, tz0, rb)
        tube = tube.fuse(ledges).cut(mcut)
        # CHANGED (#436): printed PETG parts with STEPs (15-61, 15-62), still in the reference set for the checks
        items.append(Item("Tube" + key, "Ref" + key, tube.removeSplitter(), "printed", TolGrey, None, "Tube" + key))
    return items


# ---------------------------------------------------------------------------------------------------- magazines
# ADDED (#475, design A2, owner 2026-12-08; interface revision L): the C and D tubes are magazines; D lifts out now, C
# once CB2's receiver has fixed ends (it is on C's tube: the storage lead's fallback, 2026-12-09). Four comb
# ledges printed into each tube's foot stand in the pad's notches (#478); lifting a seated tube carries its stack on
# them, so a person lifts a whole column out and empties or fills it at the bench. The tubes stay plain cylinders
# outside (nothing past r 58 at any height), because anything on a tube's outside would rise through the StorageTie,
# 15-87 or the CB1 receiver as the tube leaves; the fixed magazine seat (15-89) does the locating instead: a cup round
# each foot, a tongue into a notch in the tube's bottom edge (one way in) and a seat switch. No latch: gravity and the
# cup hold a seated tube (the coordinator's teardown condition 1, 2026-12-09).
MG = dict(
    # ledges: at the pad notches' angles (PC PadNotchA, from the column's web), LedgeW wide, LedgeT thick, from r
    # LedgeR0 into the wall. The notches are 14 wide from r 42 with r 1 inner corners, so a 10 wide ledge from r 45 keeps
    # 2.0 to each notch side and 1.24 to the corner arcs (sqrt(2^2 + 1^2) - 1), over MinGap
    LedgeW=10.0, LedgeT=3.0, LedgeR0=45.0,
    # the cup: a slide fit round the tube (0.05 on its r 58, hand-fitted; CupR below), from
    # CupDown under the tube's foot to CupUp over it, on a floor ring under the tube's bottom edge from FloorR0 (1.5
    # outside the pad's r 54); open +-CupOpen about the web (the carriage's blocks, clamp bars, rack and belt), and at C
    # over CupGapC, where library bias bar A and carriage plate A pass (0.02 from r 60.2 at lib t 0.25..0.75, probe
    # 2026-12-09) and the library tower's keep-in reaches past x 136.5 (y up to 222). CupDown 6 keeps both cups 2 over
    # the reach of the spine clamp screw's hex key at z 129 (the Joints access check)
    # CHANGED (storage lead 2026-12-09, tilt): the cup's radial play is 0.05, hand-fitted (sanded or reamed to the
    # printed tube), so a seated tube's rim stays within (2 x play / CupUp) x its length + TubeStraight of its axis
    CupR=(58.05, 60.2), CupDown=6.0, CupUp=45.0, FloorR0=55.5, CupOpen=16.0, CupGapC=(168.0, 234.0),
    TubeStraight=0.2,       # ASSUMED: a printed tube's straightness over its length
    # the key: a tongue on the floor at the web's far side (web + 180 deg, clear of every ledge by 60 deg) in a notch cut
    # in the tube's bottom edge, KeyFit each side
    KeyW=8.0, KeyH=5.0, KeyFit=0.2, KeyR=(56.2, 58.6),
    # the bridge: between the cups, in the free channel on the cartridge spine's -x face (above the spigot at 146, under
    # the PE lug at 256), 2 x M4 along +x, tapped through the spine's wall; their heads in an open counterbore toward -x
    BridgeX=(214.0, 234.45), BridgeY=(146.5, 161.0), BridgeZ=(150.0, 180.0), BridgeScrewZ=(157.0, 173.0),
    BridgeHeadX=226.0, BridgeCbore=4.4,
    # the legs: one each on bar M's top (z 20), under C's back and D's front (the only bar M crossings with nothing
    # over them up to the foot, probe 2026-12-09), each with 2 x M5 into T-nuts in the bar's top slot (x 184)
    # The leg's foot runs on along the bar, outward, past the column (C to y 310, D to y 1) and takes the two screws
    # there, so a hex key reaches them from above with the seat in place and no tube
    LegX=(177.0, 191.0), LegY={"C": (272.0, 288.0), "D": (19.0, 35.0)}, LegUp=20.0,
    LegFootY={"C": (272.0, 310.0), "D": (1.0, 35.0)}, LegScrewY={"C": (295.0, 304.0), "D": (6.0, 14.0)},
    LegFootT=8.0,
    # the seat switch: Omron D2F-01F-D3 (pin plunger, solder terminals, 30 VDC 0.1 A micro load: OF max 0.74 N, PT
    # max 0.5, OT min 0.25, MD max 0.12, OP 5.5 +-0.3; Omron D2F datasheet, Dimensions/Operating Characteristics) in a
    # pocket under the floor at the leg, its plunger SwitchR from the axis under the tube's bottom edge. The pin works
    # about 0.5 over the body's top, so the body sits SwitchDrop under the floor top (CHANGED, reviewer 2026-12-09: 2.0
    # left the pin under the floor), set with a shim so the switch operates in the last 0.2 of a seat (inside OT 0.25);
    # SwitchR keeps the body 1.1 off the pads radially
    # CHANGED (reviewer 2026-12-09, delta on 20beb43): the switch at its datasheet size and the pocket made fittable.
    # Body 12.7 long (along the tangent n) x 5.8 wide (radial u) x 6.6 tall (5.0 over the mounting holes' line and 1.6
    # under it, scaled from the datasheet's dimension drawing, ASSUMED); the plunger a 1.2 (n) x 2.9 (u) tab 4.4 from
    # one end (PlungerN from the body's middle), free at most 1.3 over the body (OP 5.5 + 0.3 + PT 0.5 - 5.0); the
    # terminals at n -4.75, 0 and +5.2, ASSUMED 4.0 deep with their solder (SwitchTermN, SwitchTermD). The switch goes
    # in from inside the cup with the tube out: lowered at SwitchEntry inward of its place through an opening in the
    # floor (the floor's 0.35 skin over its inner half is gone), then slid SwitchEntry outward under the cup wall onto
    # the pocket's floor (a 0.2 shim seat) on a boss under the leg; the terminals run in a slot along that path and the
    # leads leave through a channel out of the leg's outer face. The wall's foot is notched over the plunger
    SwitchBody=(12.7, 5.8, 6.6), SwitchR={"C": 58.0, "D": 58.0}, SwitchDrop=0.35,
    Plunger=(1.2, 2.9), PlungerN=-1.95, PlungerFree=1.3, SwitchShim=0.2, SwitchFit=0.2, SwitchEntry=3.6,
    SwitchTermN=(-5.4, 5.8), SwitchTermD=4.0, SwitchBoss=(-3.4, 7.0, 8.0), LeadCh=(2.5, 2.5, 25.0),
    # the D riser: a third 15-46 (the same file) on D's pad with its notches over the pad's, so an empty D magazine's
    # first landing is D's rim (DPadMax 334.738 + PadT = 339.5) and the drop stays 15.5; CartMax 42 and every travel
    # and firmware constant stay; the host fills C with at most CartMax - 1 (SI CartFillMax, the coordinator's teardown
    # condition 3, 2026-12-09). D's ledges sit HandOff under the riser's top at D's lowest pad
    HandOff=0.6,
    # the riser is SCREWED (reviewer and coordinator, 2026-12-09; not bonded): D's three pad screws become RiserScrewL
    # flat heads from the riser's countersinks through both plates' holes into the web's taps, so one set clamps both
    # and the riser cannot turn (a turned riser puts solid plate over a ledge). CHANGED (storage lead and coordinator,
    # 2026-12-09): M3 x 16, not x 18, whose tip left 0.02 of full thread in the web's tap; and (reviewer's delta,
    # 2026-12-09) the web's tap and drill are main's (7.0 and 9.0 deep, FX PadScrewTap), so 15-45 is main's part and its
    # quote stands: the x 16 stops RiserPast() short of the full thread's end
    RiserScrewL=10.0,       # CHANGED (#497): DIN 7984 low heads on the riser's lower layer (were x 16 flat heads); McMaster's
                            # 92855A has M3 x 8 and x 10 but no x 12 (read 2026-12-09)
    InsertL=3.8,            # the printed carriage's M3 heat-set insert (McMaster 94180A331), installed length ASSUMED
    # C's riser cables: L7 (z 142 on C's tube until #475, now under the tube's foot) is tied to a lug on the seat; D2
    # and D3 stay on C's tube (C is not lifted out while CB2's receiver is on it: the storage lead's fallback)
    LugX=(244.5, 249.9), LugY=(178.5, 192.0), LugZ=(135.1, 190.0),
    # service: a tube lifts straight up LiftH (the issue's 285 to clear the front top member, plus margin)
    LiftH=300.0, LowerMargin=1.0,      # LowerMargin: Configuration_adv.h RMR_LOWER_MARGIN
    # a lift-out is by hand and a 1.2 kg magazine tilts as it rises: every fixed part keeps LiftGap (= MinGap) from the
    # tube's path, and the beam hardware (names Beam*) BeamLiftGap, so a scrape cannot move a beam (the coordinator,
    # 2026-12-09); parts under BeamLiftGap are reported by name. The StorageTie (1.06) is a flat smooth face at the
    # tubes' tangent (4.0 between the tubes there), so a tilted lift slides on it; 15-87 keeps 2.22 from D's path
    LiftGap=1.0, BeamLiftGap=2.0,
    # CB2's receiver stays on C's tube (storage lead's fallback, 2026-12-09: no chord with both ends on fixed parts
    # fits tonight), so C is refilled by the handful method and only D lifts out; C's tube keeps the ledges and seat
)
# CHANGED (#475): the ledges' bottoms (v4 140.0 and 133.5). C: 1.9 under the lowest pad (CPMin 149.996) less LedgeT;
# D: HandOff under the riser's top at D's lowest pad (139.496 + 4.76), less LedgeT
# ADDED (reviewer's delta 2026-12-09): how far short of the web's full thread the D riser's x 16 screws end
def PadT3():
    """ADDED (#497, storage lead): the pad's two layers taken as acting separately (screwed, not bonded): the sum of
    their thickness cubed, for its bending stiffness (each layer's stress is 6 M t_i / (b PadT3))."""
    return sum(t_ ** 3 for t_ in PC["PadLayerT"])


def RiserPast():
    return FX["PadScrewTap"] - (MG["RiserScrewL"] - PC["PadT"] - PC["PadLayerT"][0])     # CHANGED (#497): on the riser's lower layer


P["TubeZ0"] = {"C": 145.1, "D": round(SI.Travel["DPadMin"] + PC["PadT"] - MG["HandOff"] - MG["LedgeT"], 3)}


def MagAngle(g, key, a):
    """ADDED (#475): column key's absolute plan angle (deg) of the angle a measured from its web direction."""
    return ArmAngle(g, key) + a


def Wedge(cx, cy, a0, a1, z0, z1, r=90.0):
    """ADDED (#475): a pie wedge round (cx, cy) from plan angle a0 to a1 (deg, counterclockwise), z0 to z1."""
    w = Part.makeCylinder(r, z1 - z0, V(cx, cy, z0), V(0, 0, 1), (a1 - a0) % 360.0)
    w.rotate(V(cx, cy, 0), V(0, 0, 1), a0)
    return w


def RadialBox(cx, cy, a, r0, r1, w, z0, z1):
    """ADDED (#475): a box from r0 to r1 along plan angle a (deg) from (cx, cy), w wide, z0 to z1."""
    b = Part.makeBox(r1 - r0, w, z1 - z0, V(r0, -w / 2, z0))
    b.rotate(V(0, 0, 0), V(0, 0, 1), a)
    b.translate(V(cx, cy, 0))
    return b


def MagTubeFeatures(g, key, tz0, rb):
    """ADDED (#475): (ledges to fuse, cuts) of a tube: the four comb ledges and the key notch in its bottom edge."""
    cx, cy = g["Col"][key]
    ledges = None
    for a in PC["PadNotchA"]:
        lg = RadialBox(cx, cy, MagAngle(g, key, a), MG["LedgeR0"], rb + 0.5, MG["LedgeW"], tz0, tz0 + MG["LedgeT"])
        ledges = lg if ledges is None else ledges.fuse(lg)
    w = MG["KeyW"] + 2 * MG["KeyFit"]
    cuts = RadialBox(cx, cy, MagAngle(g, key, 180.0), rb - 1.0, rb + P["TubeWall"] + 1.0, w, tz0 - 1.0,
                     tz0 + MG["KeyH"] + MG["KeyFit"])
    return ledges, cuts


def MagLegAngle(g, key):
    """ADDED (#475): the plan angle (deg) from column key's axis to its leg's centre."""
    cx, cy = g["Col"][key]
    y0, y1 = MG["LegY"][key]
    return math.degrees(math.atan2((y0 + y1) / 2 - cy, (MG["LegX"][0] + MG["LegX"][1]) / 2 - cx))


def MagFoot(key):
    return P["TubeZ0"][key]


def SwitchFrame(g, key):
    """ADDED (#475, reviewer's delta 2026-12-09): column key's seat switch in its own frame (u radial outward along the
    leg, n tangential, z absolute) at SwitchR: the switch solid, the boss fused to the seat, the cuts (pocket, entry
    opening, terminal slot, lead channel, plunger notch), and a function placing a local box, for the checks."""
    cx, cy = g["Col"][key]
    f = MagFoot(key)
    la = MagLegAngle(g, key)
    rl = math.radians(la)
    pc = V(cx, cy, 0) + V(math.cos(rl), math.sin(rl), 0) * MG["SwitchR"][key]

    def LB(u0, u1, n0, n1, z0, z1):
        b = Part.makeBox(u1 - u0, n1 - n0, z1 - z0, V(u0, n0, z0))
        b.rotate(V(0, 0, 0), V(0, 0, 1), la)
        b.translate(V(pc.x, pc.y, 0))
        return b
    bl, bw, bh = MG["SwitchBody"]
    pl, pw = MG["Plunger"]
    c, e = MG["SwitchFit"], MG["SwitchEntry"]
    zt = f - MG["SwitchDrop"]
    zb = zt - bh
    zf = zb - MG["SwitchShim"]
    tn0, tn1 = MG["SwitchTermN"]
    zT = zb - MG["SwitchTermD"]
    pn = MG["PlungerN"]
    body = LB(-bw / 2, bw / 2, -bl / 2, bl / 2, zb, zt)
    term = LB(-0.5, 0.5, tn0, tn1, zT, zb)
    plunger = LB(-pw / 2, pw / 2, pn - pl / 2, pn + pl / 2, zt, f)
    switch = body.fuse(term).fuse(plunger).removeSplitter()
    chW, chH, chL = MG["LeadCh"]
    zc0 = zT - 0.5
    bu0, bu1, bn = MG["SwitchBoss"]
    boss = LB(bu0, bu1, -bn, bn, zc0 - 3.0, zf)
    cuts = [LB(-bw / 2 - c - e, bw / 2 + c, -bl / 2 - c, bl / 2 + c, zf, zt + c),        # pocket and slide path
            LB(-bw / 2 - c - e, bw / 2 - e + c, -bl / 2 - c, bl / 2 + c, zf, f + 1.0),     # the entry opening
            LB(-0.5 - c - e, 0.5 + c, tn0 - c, tn1 + c, zc0, zf + 0.01),                  # the terminals' slot
            LB(-chW / 2, chL, -chW / 2, chW / 2, zc0, zc0 + chH),                         # the lead channel
            LB(-pw / 2 - 0.3, pw / 2 + 0.3, pn - pl / 2 - 0.3, pn + pl / 2 + 0.3, zt - 0.01,
               zt + MG["PlungerFree"] + 0.3)]                                             # the plunger's notch
    cut = cuts[0]
    for c_ in cuts[1:]:
        cut = cut.fuse(c_)
    return dict(switch=switch, body=body.fuse(term).removeSplitter(), boss=boss, cut=cut, LB=LB, zt=zt, zb=zb, zf=zf,
                f=f, pn=pn)


def MagazineParts(g):
    """ADDED (#475): the magazine seat (15-89 and 15-97: both cups, the bridge on the spine, the two legs on bar M and
    the riser tie's lug) and the two seat switches (bought)."""
    r0, r1 = MG["CupR"]
    seat = None
    switches = []
    for key in ("C", "D"):
        cx, cy = g["Col"][key]
        f = MagFoot(key)
        z0, z1 = f - MG["CupDown"], f + MG["CupUp"]
        cup = Cyl(r1, z0, z1, cx, cy).cut(Cyl(r0, z0 - 1, z1 + 1, cx, cy))
        cup = cup.fuse(Cyl(r1, z0, f, cx, cy).cut(Cyl(MG["FloorR0"], z0 - 1, f + 1, cx, cy)))
        web = ArmAngle(g, key)
        cup = cup.cut(Wedge(cx, cy, web - MG["CupOpen"], web + MG["CupOpen"], z0 - 1, z1 + 1))
        if key == "C":
            cup = cup.cut(Wedge(cx, cy, MG["CupGapC"][0], MG["CupGapC"][1], z0 - 1, z1 + 1))
        # the key tongue
        cup = cup.fuse(RadialBox(cx, cy, MagAngle(g, key, 180.0), MG["KeyR"][0], MG["KeyR"][1], MG["KeyW"], f,
                                 f + MG["KeyH"]))
        # the leg, from bar M's top to LegUp over the foot, kept out of the tube (r0)
        lx0, lx1 = MG["LegX"]
        ly0, ly1 = MG["LegY"][key]
        fy0, fy1 = MG["LegFootY"][key]
        hb = SI.StorageBars["H"]
        leg = Box(lx0, lx1, ly0, ly1, hb, f + MG["LegUp"]).fuse(Box(lx0, lx1, fy0, fy1, hb, hb + MG["LegFootT"]))
        leg = leg.cut(Cyl(r0, z0 - 30, z1 + 1, cx, cy))
        cup = cup.fuse(leg)
        la = math.radians(MagLegAngle(g, key))
        u = V(math.cos(la), math.sin(la), 0)
        # the seat switch: its boss, pocket, entry, terminal slot, lead channel and plunger notch, and the bought
        # switch (body, plunger pressed to the floor's top, terminals) (CHANGED, reviewer's delta 2026-12-09)
        sw = SwitchFrame(g, key)
        cup = cup.fuse(sw["boss"]).cut(sw["cut"])
        switches.append(Item("SeatSwitch" + key, "TowerCD", sw["switch"], "bought", Dark))
        seat = cup if seat is None else seat.fuse(cup)
    # the bridge between the cups, on the spine's -x face, kept out of both tubes
    bx0, bx1 = MG["BridgeX"]
    by0, by1 = MG["BridgeY"]
    bz0, bz1 = MG["BridgeZ"]
    br = Box(bx0, bx1, by0, by1, bz0, bz1)
    for key in ("C", "D"):
        cx, cy = g["Col"][key]
        br = br.cut(Cyl(r0, bz0 - 1, bz1 + 1, cx, cy))
    ym = (by0 + by1) / 2
    for zs in MG["BridgeScrewZ"]:
        br = br.cut(CylX(MG["BridgeCbore"], bx0 - 1.0, MG["BridgeHeadX"], ym, zs))
    # the lug for C's riser tie L7, on C's cup
    cx, cy = g["Col"]["C"]
    lug = Box(MG["LugX"][0], MG["LugX"][1], MG["LugY"][0], MG["LugY"][1], MG["LugZ"][0], MG["LugZ"][1])
    lug = lug.cut(Cyl(r0, MG["LugZ"][0] - 1, MG["LugZ"][1] + 1, cx, cy))
    # kept out of carriage C's web's slab (its half thickness + MinGap either side of the web's plane)
    web = math.radians(ArmAngle(g, "C"))
    hw = PC["WebT"] / 2 + P["MinGap"]
    slab = Part.makeBox(300.0, 2 * hw, 400.0, V(-150.0, -hw, 0.0))
    slab.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(web))
    slab.translate(V(cx, cy, 0))
    lug = lug.cut(slab)
    seat = seat.fuse(br).fuse(lug)
    # nothing rigid past the box's slide plane (the tubes' flats are there too)
    seat = seat.cut(Box(PC["SlideX"], PC["SlideX"] + 50.0, -50.0, 500.0, -1.0, 400.0))
    # and nothing past the cartridge columns' -x boundary (SI.LibColXMax: the library tower's side)
    seat = seat.cut(Box(-50.0, SI.LibColXMax, -50.0, 500.0, -1.0, 400.0)).removeSplitter()
    # C's cup is open over its carriage and over bias bar A, so its back arc (with C's leg, the tongue, C's switch
    # and the riser tie's lug) is a second print, 15-97; the rest (D's cup, the bridge, C's front arc) is 15-89
    sols = sorted(seat.Solids, key=lambda s_: s_.BoundBox.YMax)
    if len(sols) != 2:
        raise ValueError("magazine seat: %d solids, expected 2 (main and C's back arc)" % len(sols))
    main, back = sols[0], sols[1]
    return [Item("MagazineSeat", "TowerCD", main, "printed", TolCyan, None, "MagazineSeat"),
            Item("MagazineSeatCBack", "TowerCD", back, "printed", TolCyan, None, "MagazineSeatCBack")] + switches


MagHolders = ("MagazineSeat", "MagazineSeatCBack", "SeatSwitchC", "SeatSwitchD")


def MagazineFasteners(g):
    """ADDED (#475): the magazine seat's screws: 2 x M4 into the spine, 4 x M5 into T-nuts in bar M."""
    out = []
    ym = (MG["BridgeY"][0] + MG["BridgeY"][1]) / 2
    wall = PC["SpineWall"]
    for zs in MG["BridgeScrewZ"]:
        L = MG["BridgeX"][1] - MG["BridgeHeadX"] + wall
        out.append(F_("magazine seat to the cartridge spine: 2 x M4, tapped through the spine's -x wall", "M4", "SHCS",
                      V(MG["BridgeHeadX"], ym, zs), XP, round(L + 0.5),
                      [("MagazineSeat", "clear"), ("CartSpine", "tap", 0.0)]))
    xm = (MG["LegX"][0] + MG["LegX"][1]) / 2
    for key in ("C", "D"):
        for ys in MG["LegScrewY"][key]:
            out.append(F_("magazine seat legs to bar M: 2 x M5 into a T-nut in the bar's top slot each", "M5", "SHCS",
                          V(xm, ys, SI.StorageBars["H"] + MG["LegFootT"]), ZN, MG["LegFootT"] + 4.0,
                          [("MagazineSeat" if key == "D" else "MagazineSeatCBack", "clear"), ("BarM", "bought")]))
    # CB1's receiver bracket (15-90) is bonded on the spine's -x face, as the saddle it replaces was bonded on C's
    # tube: its web (y 146..151.6, between D's lift column and the StorageTie) leaves no room for an M3's head with the
    # hole rule's walls
    return out


def MagazineChecks(g, fixed, refs):
    """ADDED (#475): the A2 magazines: ledge heights, the ledges in the pad and riser notches, the seat's fit, and the
    lift-out (each tube lifted LiftH straight up against every fixed part and the moving parts at its service state)."""
    out, bad = ["Magazines (#475, design A2): lift-out C and D tubes, comb ledges, the magazine seat 15-89"], 0
    byR = {r.Name: r for r in refs}
    seat = [it for it in fixed if it.Name in ("MagazineSeat", "MagazineSeatCBack")]
    lt = {k: MagFoot(k) + MG["LedgeT"] for k in "CD"}
    lower = SI.TripBelowPick["C"] + SI.BeamHalfBand + SI.ClearRun["Cart"] + MG["LowerMargin"]
    homeLow = SI.Faces["CPick"] - SI.HomeMax["I"] * SI.Item["CartPitch"] - lower
    m1, m2 = g["CPMin"] - lt["C"], homeLow - lt["C"]
    ok = m1 > 0 and m2 > 0
    bad += 0 if ok else 1
    out.append("  C: ledges z %.2f..%.2f (r %.1f..%.1f, %.0f wide); the lowest pad (%.3f) %.2f over their top, and G28 A's "
               "deepest lowering with %d (pad %.3f less %.2f = TripBelowPick + half band + ClearRun + margin, "
               "Configuration_adv.h RMR_LOWER_MAX_I) %.2f over it, so a stack never rests on them in the machine: %s" % (
                   MagFoot("C"), lt["C"], MG["LedgeR0"], P["TubeBore"] / 2, MG["LedgeW"], g["CPMin"], m1,
                   SI.HomeMax["I"], homeLow + lower, lower, m2, "ok" if ok else "FAIL"))
    dLow = g["CartK"] - g["CPMax"]
    hand = dLow + PC["PadT"] - lt["D"]
    ok = 0 < hand <= 1.0 + 1e-6
    bad += 0 if ok else 1
    out.append("  D: ledges z %.2f..%.2f; the riser's top at D's lowest pad (%.3f + %.2f) %.3f over them: a lift of %.2f "
               "hands D's whole stack to the ledges (at most 1.0): %s" % (
                   MagFoot("D"), lt["D"], dLow, PC["PadT"], hand, hand, "ok" if ok else "FAIL"))
    # the ledges in the notches, at each column's lowest pad (C also at G28 A's bound)
    for key, t, pad0 in (("C", 0.0, None), ("D", 1.0, None), ("C", None, homeLow)):
        if pad0 is not None:
            t = (pad0 - g["CPMin"]) / (g["CPMax"] - g["CPMin"])
        mv = Moving(g, "cart", t)[0]
        near = min((Gap(m.Shape, byR["Tube" + key].Shape), m.Name) for m in mv
                   if m.Mover == key and m.Name.startswith(("Pad", "PadRiser")))
        ok = near[0] >= P["MinGap"] - 1e-6 or (pad0 is not None and near[0] > 0.0)
        bad += 0 if ok else 1
        out.append("    %s pad at %.3f%s: least gap from the pad%s to the tube's ledges %.2f (%s): %s" % (
            key, Pads(g, "cart", t)[key], " (G28 A's bound, reported over 0)" if pad0 is not None else "",
            " and riser" if key == "D" else "", near[0], near[1], "ok" if ok else "FAIL"))
    # the seat's fit and the key
    for key in "CD":
        tb = byR["Tube" + key].Shape
        ov = sum(Overlap(x.Shape, tb) for x in seat)
        d = min(Gap(x.Shape, tb) for x in seat)
        ok = ov < 0.01
        bad += 0 if ok else 1
        out.append("  seat %s: cup r %.2f..%.1f from %.1f under the foot to %.1f over it, tongue %.1f wide in a %.1f notch "
                   "(web + 180 deg): the tube rests on the floor (least gap %.2f), overlap %.3f mm^3: %s" % (
                       key, MG["CupR"][0], MG["CupR"][1], MG["CupDown"], MG["CupUp"], MG["KeyW"],
                       MG["KeyW"] + 2 * MG["KeyFit"], d, ov, "ok" if ok else "FAIL"))
    # tilt (storage lead, 2026-12-09): the rim's worst offset in the cup's play, against the pad-to-bore clearance;
    # the ledges sit in the cup, so they move by the play only
    play = MG["CupR"][0] - (P["TubeBore"] / 2 + P["TubeWall"])
    need = max(P["MinGap"], 0.3)
    padBore = P["TubeBore"] / 2 - PC["PadR"]
    notchSide = (PC["PadNotchW"] - MG["LedgeW"]) / 2
    for key in "CD":
        L = byR["Tube" + key].Shape.BoundBox.ZMax - MagFoot(key)
        off = 2 * play / MG["CupUp"] * L + MG["TubeStraight"]
        ok = padBore - off >= need - 1e-6 and notchSide - play >= need - 1e-6
        bad += 0 if ok else 1
        out.append("  tilt %s: cup play %.2f radial (hand-fitted) over %.0f, tube %.1f long, straightness %.1f: the rim at "
                   "most %.2f off axis; pad to bore %.2f - %.2f = %.2f, ledge to notch side %.2f - %.2f = %.2f, against "
                   "max(MinGap, 0.3) = %.1f: %s" % (key, play, MG["CupUp"], L, MG["TubeStraight"], off, padBore, off,
                                                   padBore - off, notchSide, play, notchSide - play, need,
                                                   "ok" if ok else "FAIL"))
    # ADDED (#497, storage lead): every pad screw's head at least 1.0 under the face a cartridge lands on: the web
    # screws' low heads (DIN 7984) stand on the lower layer in the upper's windows
    lowK = FastData["M3"]["Low"][1]
    under = PC["PadLayerT"][1] - lowK
    ok = under >= 1.0 - 1e-9
    bad += 0 if ok else 1
    out.append("  pad heads (#497): the web screws' M3 low heads (k %.1f) on the lower layer, in the upper's %.3f windows: "
               "%.3f under the pad's and the riser's faces (at least 1.0); the P and Q heads hang under a lower layer, "
               "in no contact face: %s" % (lowK, PC["PadLayerT"][1], under, "ok" if ok else "FAIL"))
    # the D riser in rotation: located by its three screws in the pad's clearance holes, its notches over the pad's
    # within the ledges' side clearance less MinGap
    # CHANGED (#497, storage lead): four layers; each joint's float (shift cl and turn 2 cl over its screw span, at the
    # rim) summed along the worst chain: the riser's upper on its lower (Q), the riser's lower and the pad's lower on
    # the web screws (two joints), against the pad's lower; the pad's upper on its lower (P) is the shorter chain
    cl = (PC["PadFineClear"] - 3.0) / 2
    wvD = CartGeom(g)["Web"]["D"]
    ss = [min(s_, wvD["sT"] - 4.0) for s_ in FX["PadScrewS"]]

    def _Span(pts):
        xy = [(r_ * math.cos(math.radians(a_)), r_ * math.sin(math.radians(a_))) for a_, r_ in pts]
        return max(math.hypot(a[0] - b[0], a[1] - b[1]) for a in xy for b in xy)

    jWeb = cl + 2 * cl / (max(ss) - min(ss)) * PC["PadR"]
    jQ = cl + 2 * cl / _Span(PC["PadHoldQ"]) * PC["PadR"]
    jP = cl + 2 * cl / _Span(PC["PadHoldP"]) * PC["PadR"]
    rOff = max(2 * jWeb + jQ, jP)
    room = notchSide - P["MinGap"]
    ok = rOff <= room + 1e-6
    bad += 0 if ok else 1
    eng = MG["RiserScrewL"] - PC["PadT"] - PC["PadLayerT"][0]     # CHANGED (#497): the head on the riser's lower layer
    tip = eng - MG["InsertL"]
    past = FX["PadScrewTap"] - eng
    ok = past >= 0.5 - 1e-6
    bad += 0 if ok else 1
    out.append("  D riser, metal carriage 15-45 (main's part, unchanged): M3 x %.0f, %.2f into the web, whose tap is main's "
               "%.1f deep (%.2f of full thread past the tip, at least 0.5) and drill %.1f: %s. Printed carriage (#409, to "
               "recheck there): the screw takes the heat-set insert's %.1f (McMaster 94180A331, ASSUMED length) and its "
               "tip runs %.2f past the insert, so the printed web's clear hole under the insert must be at least %.2f deep "
               "(0.5 spare); #409 must recheck the insert length and this tip clearance" % (
                   MG["RiserScrewL"], eng, FX["PadScrewTap"], past, FX["PadScrewTap"] + 2.0, "ok" if ok else "FAIL",
                   MG["InsertL"], tip, tip + 0.5))
    # ADDED (reviewer's delta 2026-12-09): each seat switch can be fitted and withdrawn along its path, and its plunger
    # is free to its free position
    for key in "CD":
        sw = SwitchFrame(g, key)
        hold = [it for it in seat if it.Shape.common(sw["body"]).Volume > 1e-6 or
                it.Shape.distToShape(sw["body"])[0] < 1.0]
        minD, worst = 99.0, ""
        steps = [(-MG["SwitchEntry"] * i / 12.0, 0.0) for i in range(13)] + \
                [(-MG["SwitchEntry"], (sw["f"] + 1.0 - sw["zb"]) * i / 16.0) for i in range(1, 17)]
        rl = math.radians(MagLegAngle(g, key))
        uv = V(math.cos(rl), math.sin(rl), 0)
        for du, dz in steps:
            b = sw["body"].copy()
            b.translate(uv * du + V(0, 0, dz))
            for it in hold:
                d = it.Shape.distToShape(b)[0] if it.Shape.common(b).Volume < 1e-6 else 0.0
                if d < minD:
                    minD, worst = d, "%s at slide %.2f, lift %.2f" % (it.Name, -du, dz)
        ok = minD >= 0.1
        bad += 0 if ok else 1
        out.append("  seat switch %s: fitted from inside the cup (tube out, carriage raised): lowered %.2f inward of its "
                   "place through the floor's opening, then slid %.2f outward under the cup wall onto its shim seat; the "
                   "body and terminals keep %.2f from the seat along that path, least %s (at least 0.1): %s" % (
                       key, MG["SwitchEntry"], MG["SwitchEntry"], minD, worst, "ok" if ok else "FAIL"))
        pl, pw = MG["Plunger"]
        free = sw["LB"](-pw / 2, pw / 2, sw["pn"] - pl / 2, sw["pn"] + pl / 2, sw["zt"], sw["zt"] + MG["PlungerFree"])
        d = min(it.Shape.distToShape(free)[0] if it.Shape.common(free).Volume < 1e-6 else 0.0 for it in hold)
        ok = d >= 0.2 - 1e-6
        bad += 0 if ok else 1
        out.append("  seat switch %s: the plunger (%.1f x %.1f, %.2f from the body's middle) free to %.1f over the body "
                   "keeps %.2f from the seat (at least 0.2): %s; its leads leave by a %.1f x %.1f channel out of the "
                   "leg's outer face" % (key, pl, pw, sw["pn"], MG["PlungerFree"], d, "ok" if ok else "FAIL",
                                         MG["LeadCh"][0], MG["LeadCh"][1]))
    out.append("  D riser (#497: four layers, 15-46 under 15-119 under 15-46 under 15-118): screwed with D's pad by three "
               "M3 x %.0f low heads (DIN 7984) into the web (%.2f engaged, the pad alone had %.1f); the location holes (%.1f, "
               "ISO 273 fine) let each joint shift %.2f and turn it at the rim: %.2f on the web screws, %.2f riser layers "
               "(Q), %.2f pad layers (P); the worst layer's notches sit at most %.2f to the side of the pad's lower layer's "
               "(the web joint twice and Q), against the ledges' side clearance %.2f less MinGap = %.2f: %s" % (
                   MG["RiserScrewL"], eng, FX["PadScrewTap"], PC["PadFineClear"], cl, jWeb, jQ, jP, rOff, notchSide,
                   room, "ok" if ok else "FAIL"))
    out.append("  lift-out C: not done while CB2's receiver is on C's tube (no chord with both ends on fixed parts fits: "
               "the spine pocket holds CB1's receiver, the tie line between the tubes has no room outside both lift "
               "columns, and round C's back crosses B's head volume above 339.8); C is refilled by the handful method "
               "(the storage lead's fallback, 2026-12-09)")
    # the lift-out of D: the tube itself lifted in steps at its service state
    others = [it for it in fixed if it.Name not in MagHolders]
    for key, t in (("D", 1.0),):
        cx, cy = g["Col"][key]
        tb = byR["Tube" + key].Shape
        stay = others + [r for r in refs if r.Name.startswith("Tube") and r.Name != "Tube" + key]
        mv = Moving(g, "cart", t)[0]
        best = {}
        for s in [0.5 * i for i in range(0, 41)] + [25.0 * i for i in range(1, int(MG["LiftH"] / 25.0) + 1)]:
            sh = tb.copy()
            sh.translate(V(0, 0, s))
            for m in mv + stay:
                if not Near(m.Shape, sh, MG["BeamLiftGap"] + 0.01):
                    continue
                dd = Gap(m.Shape, sh)
                if m.Name not in best or dd < best[m.Name][0]:
                    best[m.Name] = (dd, s)
        hits = ["%s %.2f at +%.1f" % (n, d_, s_) for n, (d_, s_) in best.items()
                if d_ < (MG["BeamLiftGap"] if n.startswith("Beam") else MG["LiftGap"]) - 1e-6]
        close = ["%s %.2f" % (n, d_) for n, (d_, s_) in sorted(best.items(), key=lambda kv: kv[1][0])
                 if d_ < MG["BeamLiftGap"] - 1e-6 and not n.startswith("Beam")]
        near = min(best.items(), key=lambda kv: kv[1][0]) if best else ("none", (99.0, 0.0))
        ok = not hits
        bad += 0 if ok else 1
        out.append("  lift-out %s by hand, the tube lifted straight up in steps to +%.0f (pad %s at %.3f): nearest "
                   "%.2f (%s at +%.1f); rules LiftGap %.1f, beam hardware %.1f: %s" % (
                       key, MG["LiftH"], key, Pads(g, "cart", t)[key], near[1][0], near[0], near[1][1], MG["LiftGap"],
                       MG["BeamLiftGap"], "ok" if ok else "FAIL: " + "; ".join(sorted(hits)[:8])))
        if close:
            out.append("    under %.1f (flat faces a tilted lift slides on): %s" % (MG["BeamLiftGap"], "; ".join(close)))
    out.append("  not checked here: the head's parked pose for a lift-out (machine X >= 724, Y at its rear end), the X "
               "beam (its front face about 126 behind C's tube at the rear park, the 2026-12-05 scan), the front top "
               "member (h 400..420: the lift clears it at about +285 for C and +290 for D) and the tent's F-STO flap")
    out.append("")
    return out, bad



def SlotOffset(g, key, x, y):
    """ADDED (#460): the plan distance of (x, y) from the centre plane of column key's tube slot (on the web's plane)."""
    cx, cy = g["Col"][key]
    a = math.radians(ArmAngle(g, key))
    return abs((x - cx) * math.sin(a) - (y - cy) * math.cos(a))


def StackZones(g):
    """Where masks and cartridges can be, over every state: frame r 56, three ears to r 66.5 and the label ear's three
    seatings (build_mask_stowage.py LabelEarBoxes) from the lowest pad to S0 for the library columns; the plate
    (r 54.5) from the lowest pad to the top for C and D. Item.Group carries the column key as 'Zone<key>'."""
    items = []
    frameR, earR = CartP["FrameOD"] / 2, CartP["LobeEarOuterR"]
    for key in ("A", "B"):
        cx, cy = g["Col"][key]
        z0, z1 = g["LibPMin"], P["S0"]
        z = Cyl(frameR, z0, z1, cx, cy)
        for a in (0.0, 120.0, 240.0):
            t = math.radians(a)
            z = z.fuse(Bar((cx + (frameR - 2) * math.cos(t), cy + (frameR - 2) * math.sin(t)),
                           (cx + earR * math.cos(t), cy + earR * math.sin(t)), 9.0, z0, z1))
        for b in Sto["LabelEarBoxes"](cx, cy):
            z = z.fuse(Box(b[0], b[1], b[2], b[3], z0, z1))
        items.append(Item("StackZone" + key, "Zone" + key, z.removeSplitter(), "zone", TolCyan))
    plateR = CartP["PlateOD"] / 2
    # CHANGED (#475): D's stack starts on the D riser, one PadT over D's pad
    for key, z0, z1 in (("C", g["CPMin"], P["CPick"]), ("D", g["CartK"] - g["CPMax"] + PC["PadT"],
                                                         g["DPMax"] + g["CartP"])):
        cx, cy = g["Col"][key]
        items.append(Item("StackZone" + key, "Zone" + key, Cyl(plateR, z0, z1, cx, cy), "zone", TolCyan))
    return items


# ---------------------------------------------------------------------------------------------------- assembly
# ADDED (#482, C16 a): the printed spacers carry their number. Embossed digits do not fit them (an annulus 2 wide on a
# 10 or 12 OD, 1.2 to 12.9 long), so each is marked by edge notches on both end faces' outer edges: 15-7n has n notches
# (15-73 three to 15-79 nine), equally spaced, TallyNotch W wide and D deep along the axis and in from the outside
# diameter. The faces stay where they were, so the end play checks are unchanged; a notch takes the outer 0.5 of a face
# at its n places only (on the 12 OD drive spacers the 608's inner ring bears on r 4 to 6).
# CHANGED (#482 review): counts 1 to 7 (15-73 has 1 ... 15-79 has 7; were 3 to 9, too many to count on a 10 OD), 1.0 wide
SpacerTally = {"DriveSpacerFace": 1, "DriveSpacerHub": 2, "DriveSpacerFaceCart": 3, "DriveSpacerHubCart": 4,
               "WormSpacerLeft": 5, "WormSpacerRib": 6, "WormSpacerRibCart": 7}
TallyNotch = dict(W=1.0, D=0.5)


def Tally(shape, n):
    """ADDED (#482): n notches on both end edges of a printed spacer's outside diameter (SpacerTally)."""
    cyl = max((f for f in shape.Faces if f.Surface.__class__.__name__ == "Cylinder"), key=lambda f: f.Surface.Radius)
    d = cyl.Surface.Axis
    c = cyl.Surface.Center
    R = cyl.Surface.Radius
    ss = [(V(*p) - c).dot(d) for p in ((v.X, v.Y, v.Z) for v in shape.Vertexes)]
    s0, s1 = min(ss), max(ss)
    u = d.cross(V(0, 0, 1)) if abs(d.z) < 0.9 else d.cross(V(1, 0, 0))
    u.normalize()
    w = d.cross(u)
    w_, dn = TallyNotch["W"], TallyNotch["D"]
    out = shape
    for k in range(n):
        a = 2 * math.pi * k / n
        r_ = u * math.cos(a) + w * math.sin(a)
        t_ = d.cross(r_)
        for sa, sb in ((s0 - 1.0, s0 + dn), (s1 - dn, s1 + 1.0)):
            p0 = c + r_ * (R - dn) + d * sa - t_ * (w_ / 2)
            box = Part.makeBox(dn + 1.0, w_, sb - sa)
            m = FreeCAD.Matrix(r_.x, t_.x, d.x, p0.x, r_.y, t_.y, d.y, p0.y, r_.z, t_.z, d.z, p0.z, 0, 0, 0, 1)
            box.transformShape(m)
            out = out.cut(box)
    return out.removeSplitter()


def Fixed(g):
    items = []
    # CHANGED (v2): both towers are shared towers, each with ONE loop. The library worm stage is v1's, unchanged, on
    # the 100 mm library shaft; the library tower is LibFixed (lane lib-alt). The cartridge worm stage is turned and
    # built, with its shaft, drive pulley, idlers, spine and bracing, in CartFixed (lane cart-fixed). v1's four loops,
    # eight guide rods with their printed feet and four idler brackets are gone, so no bracket list is returned.
    ws, pin, sx, wy, ang = WormStage(g, "lib")
    items += ws
    items += ShaftAndBlocks(g, "lib", pin, sx, wy, ang)
    libItems, libGeo = LibFixed(g)
    g["LibGeo"] = libGeo
    items += libItems
    items += CartFixed(g)
    brackets = {}
    # ADDED (v3, interface revision B): the stow point for the strip-side motor connector halves at a lift-out: a
    # steel post on a bolted foot plate with a hook at its top, inside x <= RigidX (SP; CHANGED, storage lead: 12 mm
    # square on a foot plate, since the 8 mm post failed S3)
    sp_ = SI.StowPoint
    px, py = (SP["FootX"][0] + SP["FootX"][1]) / 2, (sp_[3] + sp_[4]) / 2
    hw, top = SP["PostW"] / 2, sp_[6]
    foot = Box(SP["FootX"][0], SP["FootX"][1], SP["FootY"][0], SP["FootY"][1], 0.0, SP["FootT"])
    for bx_ in SP["BoltX"]:
        foot = foot.cut(Cyl(SP["BoltD"] / 2, -1.0, SP["FootT"] + 1.0, bx_, py))
    stow = foot.fuse(Box(px - hw, px + hw, py - hw, py + hw, SP["FootT"], top - SP["HookT"])).fuse(
        Box(px - hw, px + hw + SP["HookL"], py - SP["HookW"] / 2, py + SP["HookW"] / 2, top - SP["HookT"],
            top)).removeSplitter()
    items.append(Item("StowPointPost", "StowPoint", stow, "steel", Dark, None, "StowPointPost"))
    items += CableTieParts()
    items += BeamParts(g)          # ADDED (#387)
    items += JunctionParts()       # ADDED (#502): L-J
    items += MagazineParts(g)      # ADDED (#475)
    items += MountParts()          # ADDED (#442)
    items += NewAngles(g)          # ADDED (#427): the angles at the spine foot and under the head plate
    for it in items:               # ADDED (#482, C16 a): the spacers' numbers
        if it.PartKey in SpacerTally:
            it.Shape = Tally(it.Shape, SpacerTally[it.PartKey])
    items += CageParts(g)[1]       # ADDED (#482): the cages' fin sockets
    items += IdlerGuards(g)        # ADDED (#482, C14)
    PickBeamHolderScrews(items)
    ApplyHoles(items, Fasteners(g))     # ADDED (#427): every fixed part's holes, from the fastener table
    refs = References(g) + StackZones(g)
    ApplyHoles(refs, Fasteners(g))      # ADDED (#482): the cages' thumb screw holes
    # CHANGED (lane cart-d): D's tube keeps its whole wall; the notch for D's idler bracket is gone (narrower bracket)
    notch = None
    return items, refs, brackets, notch


def SoleHoles(name):
    """ADDED (#442): every hole of a sole: SI.SoleHoles and the straps' sole screws (M5 from above, tapped in it)."""
    out = list(SI.SoleHoles[name])
    for jn, bar, box, tx, screws in SI.SoleJoints:
        for sx_, sy_ in screws:
            if SI.SoleOf(sx_, sy_) == name:
                out.append((sx_, sy_, "M5tap"))
    return out


def HoleR(kind):
    """ADDED (#442): (radius through the sole, radius at its bottom face) of a sole hole kind."""
    d = SI.ScrewSizes[kind[:2]]
    if kind.endswith("csk"):
        return d["Clear"] / 2, d["HeadD"] / 2
    return d["Tap"] / 2, d["Tap"] / 2


def SolePlate(name):
    """ADDED (#442): a sole plate (SI.Soles): the union of its rectangles less its notches, z 0..SoleT, with its holes
    (countersunk 90 deg from the bottom for DIN 7991 heads flush with it, or tapped through)."""
    s = SI.Soles[name]
    sh = None
    for r in s["Rects"]:
        b = Box(r[0], r[1], r[2], r[3], 0.0, SoleT)
        sh = b if sh is None else sh.fuse(b)
    for r in s["Notches"]:
        sh = sh.cut(Box(r[0], r[1], r[2], r[3], -1.0, SoleT + 1.0))
    # the edge breaks under the U cable (SI.SoleEdgeBreaks): 1.0 x 45 deg on the top edge
    for x0, x1, ye, sgn in SI.SoleEdgeBreaks[name]:
        tri = Part.makePolygon([V(x0, ye - sgn * 0.1, SoleT - 1.1), V(x0, ye - sgn * 0.1, SoleT + 0.1),
                                V(x0, ye + sgn * 1.1, SoleT + 0.1), V(x0, ye - sgn * 0.1, SoleT - 1.1)])
        sh = sh.cut(Part.Face(tri).extrude(V(x1 - x0, 0, 0)))
    for x, y, kind in SoleHoles(name):
        rc, rk = HoleR(kind)
        sh = sh.cut(Cyl(rc, -1.0, SoleT + 1.0, x, y))
        if rk > rc:
            sh = sh.cut(Part.makeCone(rk + 0.5, rc, rk + 0.5 - rc, V(x, y, -0.5), V(0, 0, 1)))
    return sh.removeSplitter()


def MountParts():
    """ADDED (#442): the bars, their end brackets (#498), the straps and their spacers (SI mounts section), group StorageMounts.
    Screws, T-nuts and nylocs are not modelled (BoM)."""
    items = []
    b, a = SI.StorageBars, SI.EndBracket
    H, T, L, gap = b["H"], a["T"], a["Leg"], SI.MemberGap
    zc, rh = b["SlotZ"], SI.ScrewSizes["M5"]["Clear"] / 2
    for k, (x0, x1) in b["X"].items():
        items.append(Item("Bar" + k, "StorageMounts", Box(x0, x1, b["Y"][0], b["Y"][1], 0.0, H), "bought", TolGrey))
        s = a["Side"][k]
        xf = x1 if s > 0 else x0                      # the bar's face the angles stand on
        for end, ym, sy in (("F", 0.0, 1), ("B", gap, -1)):
            yIn = ym + sy * L
            barLeg = Box(min(xf, xf + s * T), max(xf, xf + s * T), min(ym, yIn), max(ym, yIn), a["Z"][0], a["Z"][1])
            memLeg = Box(min(xf, xf + s * L), max(xf, xf + s * L), min(ym, ym + sy * T), max(ym, ym + sy * T), a["Z"][0],
                         a["Z"][1])
            ang = barLeg.fuse(memLeg).removeSplitter()
            # CHANGED (#498, CS6a.3): a cast 2020 corner bracket: its two legs W tall about the slot line and two
            # triangular side walls at its z edges (the hollow between them takes the screw heads)
            za, zb = a["Z"]
            tri = Part.Face(Part.makePolygon([V(xf, ym, 0), V(xf, ym + sy * L, 0), V(xf + s * L, ym, 0), V(xf, ym, 0)]))
            for w0 in (za, zb - a["SideT"]):
                wall = tri.extrude(V(0, 0, a["SideT"]))
                wall.translate(V(0, 0, w0))
                ang = ang.fuse(wall)
            yh = ym + sy * a["HoleFromCorner"]
            ang = ang.cut(CylX(rh, min(xf, xf + s * T) - 1, max(xf, xf + s * T) + 1, yh, zc)).cut(
                CylY(rh, min(ym, ym + sy * T) - 1, max(ym, ym + sy * T) + 1, xf + s * a["HoleFromCorner"], zc))
            items.append(Item("BarBracket%s%s" % (k, end), "StorageMounts", ang.removeSplitter(), "bought", Dark))
    for jn, bar, (x0, x1, y0, y1), tx, screws in SI.SoleJoints:
        # CHANGED (#501): the strap stands on the stock 14.0 spacer and, at its bar end, on shim stock (SI StrapZ0)
        z0s = SI.StrapZ0
        st = Box(x0, x1, y0, y1, z0s, z0s + SI.StrapT)
        yc = (y0 + y1) / 2
        st = st.cut(Cyl(rh, z0s - 1, z0s + SI.StrapT + 1, tx - 1.5, yc)).cut(
            Cyl(rh, z0s - 1, z0s + SI.StrapT + 1, tx + 1.5, yc)).cut(
            Box(tx - 1.5, tx + 1.5, yc - rh, yc + rh, z0s - 1, z0s + SI.StrapT + 1))
        for n_, (sx_, sy_) in enumerate(screws):
            st = st.cut(Cyl(rh, z0s - 1, z0s + SI.StrapT + 1, sx_, sy_))
            items.append(Item("Spacer%s%d" % (jn, n_ + 1), "StorageMounts",
                              Cyl(SI.SpacerOD / 2, SoleT, SoleT + SI.SpacerL, sx_, sy_).cut(
                                  Cyl(rh, SoleT - 1, SoleT + SI.SpacerL + 1, sx_, sy_)), "bought", TolGrey))
        items.append(Item("Strap" + jn, "StorageMounts", st.removeSplitter(), "cut", Dark, None,
                          "StrapBridge" if len(screws) > 1 else (
                              "StrapShortNarrow")))   # CHANGED (#427): two widths; CHANGED (#482): one short strap
    return items


def SoleOutline(name):
    """ADDED (#442): a sole's plan outline as a face at z 0 (its rectangles less its notches; holes left out)."""
    s = SI.Soles[name]
    f = None
    for r in s["Rects"]:
        p = Part.makePlane(r[1] - r[0], r[3] - r[2], V(r[0], r[2], 0))
        f = p if f is None else f.fuse(p)
    for r in s["Notches"]:
        f = f.cut(Part.makePlane(r[1] - r[0], r[3] - r[2], V(r[0], r[2], 0)))
    return f.removeSplitter()


def MountChecks(g, fixed):
    """ADDED (#442): the mounts. Nothing but the mounts stands on the bench; every part that stood on it stands on a
    sole; the soles' holes and webs; the bars' fit between the members and their clearances; the ceiling with the shims
    and the soles' flatness; the drive shafts' bearings under that flatness; the library sole round its carriage hole."""
    out, bad, warn = [], 0, 0

    def Res(txt, ok, why="FAILED"):
        nonlocal bad
        bad += 0 if ok else 1
        out.append(txt + ("  ok" if ok else "  " + why))

    def Warn(txt):
        nonlocal warn
        warn += 1
        out.append(txt + "  WARNING")

    byName = {it.Name: it for it in fixed}
    out.append("Mounts (ADDED #442: nothing screws into the bench; SI mounts section, interface %s)" % SI.Version)
    out.append("  owner 2026-12-07: \"We cannot screw into the bench at this time.\" Two 2020 bars between the gantry's lower "
               "members, two MIC-6 sole plates %.2f thick, straps on the bars' top slots; parts screw onto the soles from "
               "above into SendCutSend's taps (#497; 15-16's two flat heads from below until #496's 15-113)" % SoleT)
    # ---- 1. what stands on the bench
    benchOk = re.compile(r"^(Bar[LM]$|BarBracket|LibBasePlate$|CartSolePlate$|StowPointPost$|RiserTiePost$)")
    benchTies = ["TieBase_" + t for v in SI.CableTies.values() for t, p, s in v if s == "base" and
                 t not in SI.TieBaseOnPlate]
    onBench = sorted(it.Name for it in fixed if it.Role != "zone" and it.Shape.BoundBox.ZMin < 0.01)
    stray = [n for n in onBench if not benchOk.match(n) and n not in benchTies]
    Res("  on the bench (z 0): the bars, the two soles, %d adhesive tie bases and the stow and riser tie posts (not to "
        "be built: #390 removes them); nothing else (the %d end brackets stand %.1f over it, #498)%s" % (
            sum(1 for n in onBench if n in benchTies), sum(1 for it in fixed if it.Name.startswith("BarBracket")),
            SI.EndBracket["Z"][0],
            "" if not stray else ": ALSO " + ", ".join(stray)), not stray)
    # ---- 2. every part that stood on the bench stands on a sole
    tops = {}
    for nm in ("Library", "Cartridge"):
        tops[nm] = SoleOutline(nm).extrude(V(0, 0, 0.1))
        tops[nm].translate(V(0, 0, SoleT))
    worst = (2.0, "")
    nOn = 0
    for it in fixed:
        bb = it.Shape.BoundBox
        if it.Role == "zone" or abs(bb.ZMin - SoleT) > 0.01 or it.Name.startswith("Spacer"):
            continue
        foot = it.Shape.common(Box(bb.XMin - 1, bb.XMax + 1, bb.YMin - 1, bb.YMax + 1, SoleT, SoleT + 0.1))
        if foot.Volume < 1e-6:
            continue
        nOn += 1
        on = sum(foot.common(t).Volume for t in tops.values()) / foot.Volume
        if on < worst[0]:
            worst = (on, it.Name)
    Res("  %d parts stand on a sole (bottom at z %.2f): the least share of a part's footprint over a sole is %.1f %% (%s)"
        % (nOn, SoleT, 100.0 * worst[0], worst[1]) + (" (the idler angle's foot reaches 1.0 over the notch that clears "
        "the idler block's tension travel)" if worst[1] == "IdlerBlockAngleCD" else ""), worst[0] >= 0.90)
    # ---- 3. the soles: outline, holes and webs
    for nm, key in (("Library", "LibBasePlate"), ("Cartridge", "CartSolePlate")):
        fo = SoleOutline(nm)
        bb = fo.BoundBox
        holes = SoleHoles(nm)
        # the outline's edges: the straight edges of the plate's bottom face (its holes are circles)
        bot = [f for f in byName[key].Shape.Faces if abs(f.BoundBox.ZMax) < 1e-6 and abs(f.BoundBox.ZMin) < 1e-6]
        edges = [e for f in bot for e in f.Edges if e.Curve.TypeId == "Part::GeomLine"]
        webs = []
        for i, (x, y, kind) in enumerate(holes):
            rc, rk = HoleR(kind)
            r = max(rk, float(kind[1]) / 2)
            if fo.common(Part.Face(Part.Wire(Part.makeCircle(0.01, V(x, y, 0))))).Area < 1e-9:
                webs.append((-1.0, "%s (%.1f, %.1f) outside the sole" % (kind, x, y)))
                continue
            de = min(Part.Vertex(V(x, y, 0)).distToShape(e)[0] for e in edges) - r
            webs.append((de, "%s (%.1f, %.1f) to the edge" % (kind, x, y)))
            for x2, y2, k2 in holes[i + 1:]:
                r2 = max(HoleR(k2)[1], float(k2[1]) / 2)
                webs.append((math.hypot(x2 - x, y2 - y) - r - r2, "%s (%.1f, %.1f) to %s (%.1f, %.1f)" % (
                    kind, x, y, k2, x2, y2)))
        w = min(webs)
        cnt = {}
        for x, y, kind in holes:
            cnt[kind] = cnt.get(kind, 0) + 1
        Res("  %s sole (%s): %.1f x %.1f outline, %.0f cm^2, %s holes; least web %.2f, %s (rule %.1f: countersinks at "
            "the bottom face)" % (nm.lower(), PartFiles[key], bb.XLength, bb.YLength, fo.Area / 100.0,
                                   ", ".join("%d %s" % (v, k) for k, v in sorted(cnt.items())), w[0], w[1],
                                   SI.SoleWebMin), w[0] >= SI.SoleWebMin - 1e-6)
    # ---- 3b. every hole's centre at least SoleEdgeMin x d from its sole's outline (storage lead)
    for nm, key in (("Library", "LibBasePlate"), ("Cartridge", "CartSolePlate")):
        bot = [f for f in byName[key].Shape.Faces if abs(f.BoundBox.ZMax) < 1e-6 and abs(f.BoundBox.ZMin) < 1e-6]
        ed = [e for f in bot for e in f.Edges if e.Curve.TypeId == "Part::GeomLine"]
        rat = min((min(Part.Vertex(V(x, y, 0)).distToShape(e)[0] for e in ed) / float(k[1]), x, y, k)
                  for x, y, k in SoleHoles(nm))
        Res("  %s sole: every hole's centre at least %.1f d from the outline: least %.2f d (%s at (%.1f, %.1f))" % (
            nm.lower(), SI.SoleEdgeMin, rat[0], rat[3], rat[1], rat[2]), rat[0] >= SI.SoleEdgeMin - 1e-6)
    # ---- 4. the bars between the members
    b, a = SI.StorageBars, SI.EndBracket
    cut = b["Y"][1] - b["Y"][0]
    endMax = a["HoleFromCorner"] - a["Slot"] - a["TNutL"] / 2      # the end gap at which the T-nut leaves the bar
    gLo, gHi = cut, cut + 2 * endMax
    Res("  bars: 2020 cut %.2f (MemberGap %.2f, PROVISIONAL; OWED at the bars, M2), %.1f off each member; the bracket's "
        "bar leg bolts to a T-nut (%.0f long, ASSUMED) in the bar's side slot, which slides along the bar, so a gap at "
        "the bar of %.2f..%.2f takes the cut bar (each end gap 0..%.1f); the box-end reading (about 460.9) and "
        "MemberGap inside" % (cut, SI.MemberGap, b["EndGap"], a["TNutL"], gLo, gHi, endMax),
        gLo <= 460.9 <= gHi and gLo <= SI.MemberGap <= gHi)
    out.append("  bar end brackets (#498, CS6a.3): cast 2020 corner brackets, legs %.0f, %.1f thick, %.0f wide in z (%.1f..%.1f, "
               "about the slot line z %.0f), holes %.0f from the inside corner (ASSUMED until one is measured; the "
               "control box kit's spares, 17 x 20 mm), on the member's inner-face slot and the bar's side slot. The "
               "gantry is 2020 with a 6 mm slot (enclosure interface Member, MEAS, ADR-0015); M1 owed: a bench-level "
               "lower member with its inner slot at z 10 facing the bar is ASSUMED. The screw line is the angle's z %.0f "
               "and the bar's top stays at z %.0f, so the straps and their spacers (%.2f) do not change; bar L's on its "
               "+x face, bar M's on its -x face. OWED (measure the first bracket): with both holes %.0f from the "
               "corner, two M5 socket heads (8.5 x 5) meet near it; the box frame joins its members with the same kit "
               "brackets and the kit's screws in the same two-leg pattern (tools/draw_wiring.py), so the bracket as "
               "bought admits them, and the hole place here is the ASSUMED one" % (a["Leg"], a["T"], a["W"], a["Z"][0], a["Z"][1], b["SlotZ"],
                                                    a["HoleFromCorner"], b["SlotZ"], b["H"], SI.SpacerL,
                                                    a["HoleFromCorner"]))
    mounts = [it for it in fixed if it.Group == "StorageMounts"]
    soles = [byName["LibBasePlate"], byName["CartSolePlate"]]
    gaps = []
    for m in mounts:
        for o in fixed:
            if o.Group == "StorageMounts" or o.Role == "zone":
                continue
            if m.Name.startswith("Spacer") and o in soles:
                continue                                  # a spacer stands on its sole by design
            if m.Name == "BarM" and o.Name in ("MagazineSeat", "MagazineSeatCBack"):
                continue                                  # ADDED (#475): the seat's legs stand on bar M by design
            if m.Name == "StrapJ5" and o.Name == "JunctionTrayLib":
                continue                                  # ADDED (#502): L-J's tray stands on J5 by design (Beam junction)
            bbm, bbo = m.Shape.BoundBox, o.Shape.BoundBox
            bbe = FreeCAD.BoundBox(bbm)
            bbe.enlarge(5.0)
            if not bbe.intersect(bbo):
                continue
            gaps.append((m.Shape.distToShape(o.Shape)[0], m.Name, o.Name))
    gaps.sort()
    bmin = gaps[0] if gaps else (99.0, "-", "-")
    Res("  the bars, end brackets, straps and spacers to every other fixed part: nearest %.2f (%s to %s); next %s" % (
        bmin[0], bmin[1], bmin[2], ", ".join("%.2f %s/%s" % g_ for g_ in gaps[1:5])), bmin[0] >= 1.0 - 1e-6)
    fr = [p for n_, p, ax_ in SI.IMotorRoute if n_ == "floor run"][0]
    frS = Box(*fr[1:7])
    dFr = min(m.Shape.distToShape(frS)[0] for m in mounts + soles)
    Res("  the I motor cable's floor run (x %.1f..%.3f, y %.2f..%.1f, z 0..30) to the mounts and soles: %.2f (at least 1; "
        "control box lead)" % (fr[1], fr[2], fr[3], fr[4], dFr), dFr >= 1.0 - 1e-6)
    dI = min(byName["CartSolePlate"].Shape.distToShape(byName["TieBase_" + t].Shape)[0]
             for t, p, s in SI.CableTies["I"] if s == "base")
    xMax = max(s_.Shape.BoundBox.XMax for s_ in soles + mounts)
    Res("  cartridge sole to the I motor cable's tie bases I1..I4: %.2f (at least 1); the soles and mounts end by x %.2f "
        "(BoxSlideClear line %.3f)" % (dI, xMax, SI.Frame["BoxLeft"] - SI.BoxSlideClear),
        dI >= 1.0 - 1e-6 and xMax <= SI.Frame["BoxLeft"] - SI.BoxSlideClear + 1e-6)
    yBack = SI.UBackY
    dAng = min(it.Shape.BoundBox.YMin for it in mounts if it.Name.startswith("BarBracket") and it.Name.endswith("B")) \
        - (yBack + 3.0)
    Res("  the U cable's back channel at y %.1f (r 3, OD ASSUMED 6) to the back end brackets: %.2f (at least 3, control box "
        "lead)" % (yBack, dAng), dAng >= 3.0 - 1e-6)
    # ---- 5. the straps
    out.append("  straps (%s): %d short (15-85, one width since #482) and %d bridge (15-66), %.3f CRS on the bars' tops; each sole screw an "
               "M5 x 25 socket head from above through two M5 washers (1.0 each, ASSUMED), the strap %.3f and a stock "
               "spacer %.2f (OD %.3f, McMaster 94669A085, uncut since #501), tapped %.2f into the sole: %.2f of thread, "
               "the tip %.3f over the sole's bottom; each strap's other hole an M5 into a T-nut in the bar's top slot, "
               "slotted +-1.5 in x, over shim stock equal to that sole's shim + (its measured thickness + 14.0 - 20), "
               "%.2f as drawn, so the strap stays level to %.2f (#501)" % (
                   ", ".join(j[0] for j in SI.SoleJoints),
                   sum(1 for j in SI.SoleJoints if len(j[4]) == 1), sum(1 for j in SI.SoleJoints if len(j[4]) > 1),
                   SI.StrapT, SI.StrapT, SI.SpacerL, SI.SpacerOD, SoleT, 25.0 - 2.0 - SI.StrapT - SI.SpacerL,
                   SoleT - (25.0 - 2.0 - SI.StrapT - SI.SpacerL), SI.StrapShimNom, SI.StrapShimTol))
    # ADDED (#501): the leftover tilt of a strap over its shortest span (the T-nut to a sole screw) at the shim's step
    # CHANGED (#501, second review): each spacer is measured and its length goes into the shim (ASSEMBLY.md), so the
    # leftover is the shim stock's step alone, not the spacer's +-SI.SpacerLTol
    resid = SI.StrapShimTol
    tilt = math.degrees(math.atan(resid / SI.StrapPitch))
    Res("  strap level (#501): the stock spacer stands %.2f over the bar's top as drawn; the shim stock under the "
        "strap's bar end takes up that sole's shim, its thickness and the spacer's measured length (its +-%.2f), to the "
        "shim's step %.2f: a %.2f deg tilt over the %.0f pitch at most (<= 0.25; no strap is bent flat by its screws)" % (
            SI.StrapShimNom, SI.SpacerLTol, SI.StrapShimTol, tilt, SI.StrapPitch),
        SI.StrapShimNom >= 0 and tilt <= 0.25)
    sx_ = max(it.Shape.BoundBox.XMax for it in mounts if it.Name.startswith("Strap"))
    sz_ = max(it.Shape.BoundBox.ZMax for it in mounts if it.Name.startswith("Strap")) + 2.0 + 5.0
    Res("  the straps and their screws (2 washers and an M5 head, 7.0, ASSUMED) end by x %.1f and z %.2f: none in the "
        "box's slide band (x > %.1f, "
        "under FloorZ1 %.3f)" % (sx_, sz_, SI.SlideBand["RigidX"], SI.SlideBand["FloorZ1"]),
        sx_ <= SI.SlideBand["RigidX"] or sz_ <= SI.SlideBand["FloorZ1"])
    # ADDED (#460, storage lead): with StrapT .135 in (rev H), the straps' tops and their screw heads (two washers and an
    # M5 head over each hole, 7.0 tall, the head's 8.5 diameter, ASSUMED) against every fixed part that is not a mount
    # or a sole (tie bases, beam parts, the towers' lower parts, the box's lift-out band above), the least gap
    hd5 = FastData["M5"]["Shcs"][0] / 2
    tops = []
    headsOnly = {}          # ADDED (#502): L-J's tray stands on J5's top by design, so it is held to the heads alone
    for jn, bar, (bx0, bx1, by0, by1), tx, screws in SI.SoleJoints:
        zt = SI.StrapZ0 + SI.StrapT        # CHANGED (#501)
        env = Box(bx0, bx1, by0, by1, SI.StorageBars["H"], zt)
        hs = None
        for hx, hy in list(screws) + [(tx, (by0 + by1) / 2)]:
            h_ = Cyl(hd5, zt, zt + 7.0, hx, hy)
            env = env.fuse(h_)
            hs = h_ if hs is None else hs.fuse(h_)
        tops.append((jn, env))
        headsOnly[jn] = hs
    nb = []
    skip = set(m.Name for m in mounts + soles)
    for jn, env in tops:
        for it in fixed:
            if it.Name in skip or it.Role == "zone":
                continue
            bbe = FreeCAD.BoundBox(env.BoundBox)
            bbe.enlarge(10.0)
            if bbe.intersect(it.Shape.BoundBox):
                e_ = headsOnly[jn] if it.Group == "BeamJunction" else env
                nb.append((e_.distToShape(it.Shape)[0], jn, it.Name))
    nb.sort()
    nbMin = nb[0] if nb else (99.0, "-", "-")
    Res("  the straps (%.3f, rev H) and their screw heads to every fixed part other than the mounts and soles: nearest "
        "%.2f (strap %s to %s)%s; their tops at z %.2f, the heads to z %.2f" % (
            SI.StrapT, nbMin[0], nbMin[1], nbMin[2], "; next " + ", ".join("%.2f %s/%s" % n_ for n_ in nb[1:4])
            if len(nb) > 1 else "", SI.StrapZ0 + SI.StrapT, SI.StrapZ0 + SI.StrapT + 7.0),
        nbMin[0] >= 1.0 - 1e-6)
    # the mounts and soles against every moving part over the travel (13 states per tower)
    mv_ = []
    for tw in ("lib", "cart"):
        for k_ in range(13):
            for it in Moving(g, tw, k_ / 12.0)[0]:
                for m in mounts + soles:
                    bbe = FreeCAD.BoundBox(m.Shape.BoundBox)
                    bbe.enlarge(3.0)
                    if bbe.intersect(it.Shape.BoundBox):
                        mv_.append((m.Shape.distToShape(it.Shape)[0], m.Name, it.Name, "%s t %.2f" % (tw, k_ / 12.0)))
    mv_.sort()
    mvMin = mv_[0] if mv_ else (99.0, "-", "-", "-")
    Res("  the mounts and soles to every moving part over 13 states per tower: nearest %.2f (%s to %s at %s)%s" % (
        mvMin[0], mvMin[1], mvMin[2], mvMin[3], "; next " + ", ".join("%.2f %s/%s" % m_[:3] for m_ in mv_[1:4])
        if len(mv_) > 1 else ""), mvMin[0] >= 1.0 - 1e-6)
    # the strap as a lever: an uplift F at the sole screw pivots the strap on the bar's edge (half the bar's width from
    # the T-nut), so the T-nut screw takes F (p - w/2) / (w/2) and the strap bends at the bar's edge
    F2s = LA["StallN"]
    hangAs = sum(Weight(it) for it in LibCarriage(g, "A", g["LibPMax"]) if it.Role != "belt") + LA["StackN"]
    m2s = hangAs * 30.0 + F2s * abs(g["Col"]["A"][1] - P["LibPadR1"] - SpineSection()["yc"])
    lsc = [p for j in SI.SoleJoints for p in j[4] if SI.SoleOf(*p) == "Library"]
    lL = min(math.hypot(a_[0] - c_[0], a_[1] - c_[1]) for i_, a_ in enumerate(lsc) for c_ in lsc[i_ + 1:])
    Fs = m2s / lL
    arm = SI.StrapPitch - b["W"] / 2
    Tn = Fs * arm / (b["W"] / 2)
    sig = 6.0 * Fs * arm / (SI.StrapW * SI.StrapT ** 2)
    allowS = Mat["A36Yield"] / Mat["YieldSF"]
    Res("  strap as a lever (the sole screw's %.0f N up, the library sole's worst, Joints): it pivots on the bar's edge "
        "%.1f from the sole screw, %.1f from the T-nut: the T-nut screw takes %.0f N (Joints), the strap bends %.0f MPa at "
        "the bar's edge (mild steel, allowable %.0f, A36 yield ASSUMED); the T-nut's pull-out from the 2020 slot is not "
        "read from a maker's data: OWED" % (Fs, arm, b["W"] / 2, Tn, sig, allowS), sig <= allowS + 1e-6)
    STR["StrapTNut"] = Tn
    # ADDED (#460, storage lead): the sole screw's thread in the 6061 sole since StrapT .135 in (rev H): the M5 x 25
    # keeps its length, so it engages less; its strip strength in the sole (pi d Le / 2 x 0.58 x Mat AlYield, #436's
    # formula) against that worst load
    engS = 25.0 - 2.0 - SI.StrapT - SI.SpacerL
    leS = engS - Mat["LeadIn"]["M5"]
    stripS = math.pi * 5.0 * leS / 2 * 0.58 * Mat["SoleYield"]     # CHANGED (#473): MIC-6
    Res("  sole screws (M5 x 25, rev H): %.2f of thread in the MIC-6 sole (%.2f before rev H), Le %.2f less the lead-in: "
        "strip %.0f N against the %.0f N worst (Joints): SF %.1f (>= 1.5); the soles stand on their spacers and the "
        "bench, never on the straps, so StrapT moves no tower seat or pick" % (
            engS, 25.0 - 2.0 - 3.175 - SI.SpacerL, leS, stripS, Fs, stripS / Fs), stripS / Fs >= 1.5)
    # ---- 6. the ceiling with the shims and the soles' flatness
    tops_ = [(it.Shape.BoundBox.ZMax, it.Name) for it in fixed if it.Role != "zone"]
    for tw in ("lib", "cart"):
        for t in (0.0, 1.0):
            tops_ += [(it.Shape.BoundBox.ZMax, it.Name) for it in Moving(g, tw, t)[0]]
    top = max(tops_)
    zUp = SI.ShimMax + SI.SoleFlatness
    Res("  highest part z %.3f (%s) + the most shim %.2f + the soles' flatness %.2f (ASSUMED, storage lead; OWED on "
        "receipt) = %.3f, StorageCeiling %.1f: %.2f left at the full rise" % (
            top[0], top[1], SI.ShimMax, SI.SoleFlatness, top[0] + zUp, SI.StorageCeiling,
            SI.StorageCeiling - top[0] - zUp), top[0] + zUp <= SI.StorageCeiling + 1e-6)
    out.append("    the soles' rise (at most %.2f) lifts the whole storage frame: with both soles at one height every "
               "storage-internal margin stands (the library hardware under LibCeiling %.1f, C's items under the "
               "transit plane, D's landing); the pick program adds the measured rise to every storage Z, the transit "
               "plane included, and every pick is taught on the machine after assembly (audit #435, review #451)" % (
                   zUp, P["LibCeiling"]))
    Res("    both soles set to one height (tower review #451): their tops within %.2f of each other across bar M, "
        "against the least cross-tower margins 0.10 (the head's legs at C to the library beam holders) and 0.44 (the "
        "transit plane to C's top item)" % SI.SoleLevelTol, SI.SoleLevelTol < 0.10)
    dY = SI.Axes["D"][1] - SI.Machine["ReachFront"]
    clrD = P["TubeBore"] / 2 - SI.Item["PlateR"]
    Res("    y registration %.1f..+%.1f behind the drawn place (a gauge from the front member's face): column D's axis, %.2f "
        "inside the head's front reach as drawn, stays at %.2f or more inside it; a spent cartridge drops at most %.1f "
        "off D's axis against its %.2f radial clearance in the tube" % (
            SI.RegisterY[0], SI.RegisterY[1], dY, dY + SI.RegisterY[0], SI.RegisterY[1], clrD),
        dY + SI.RegisterY[0] >= -1e-6 and SI.RegisterY[1] < clrD)
    # ---- 7. the drive shafts' bearings over a bowed sole
    accept = {}
    for nm, key, axis, names in (("Library", "LibBasePlate", "y", ("LibBearing608WallLow", "LibBearing608WallHigh",
                                                                    "Shaft608Lib_y199")),
                                 ("Cartridge", "CartSolePlate", "x", ("CartBearing608WallLow",
                                                                      "CartBearing608WallHigh"))):
        bbS = byName[key].Shape.BoundBox
        lMax = bbS.YLength if axis == "y" else bbS.XLength       # the sole's extent along the shaft (review)
        kap = 8.0 * SI.SoleFlatness / lMax ** 2
        cs = []
        for n_ in names:
            c_ = byName[n_].Shape.BoundBox.Center
            cs.append(c_.y if axis == "y" else c_.x)
        span = max(cs) - min(cs)
        tilt = kap * span / 2.0
        am = math.degrees(tilt) * 60.0
        acc = SI.SoleFlatness * SI.BearingTiltGuide / am       # the bow at which the tilt reaches the guideline
        Warn("    %s drive shaft: its %d 608s over %.1f along %s on a sole bowed %.2f over %.1f (curvature %.2e /mm): "
             "each bearing tilts up to %.2f mrad (%.1f arcmin) against the shaft's line, %s the %.0f arcmin upper "
             "guideline (SI.BearingTiltGuide: SKF's single row deep groove figure, about 2 to 10, read through a "
             "reseller's copy, not SKF's own catalogue). Acceptance on receipt: this sole bowed at most %.3f over its "
             "%.1f along %s (straightedge along the shaft), else the owner fly-cuts that area flat, the sole at least "
             "%.1f thick (storage lead's rule)%s" % (
                 nm.lower(), len(names), span, axis, SI.SoleFlatness, lMax, kap, 1000.0 * tilt, am,
                 "OVER" if am > SI.BearingTiltGuide else "under", SI.BearingTiltGuide, acc, lMax, axis, SI.SoleMinT,
                 "; the third 608 (y 204) sits past the carriage hole, on the region the two ligaments join, which a "
                 "uniform bow does not model" if nm == "Library" else ""))
        accept[nm] = (acc, lMax, axis)
    # CHANGED (#473, storage lead 2026-12-08): MIC-6 cast plate first, a fly-cut the fallback (the old text reversed)
    Warn("    receipt (storage lead, 2026-12-08): both soles are MIC-6 cast plate (machined both faces; the sole checks "
         "take its yield, Mat SoleYield). On arrival a straightedge and feelers along each drive shaft line: the "
         "library sole within %.3f over %.0f along %s, the cartridge sole within %.3f over %.1f along %s. A sole over "
         "its limit: the owner fly-cuts that area flat on the knee mill (one setup, lightly clamped), the sole still "
         "at least %.1f thick. The top is the parts' datum; the bottom's bow goes into the shims" % (
             accept["Library"] + accept["Cartridge"] + (SI.SoleMinT,)))
    # ---- 8. the library sole round its carriage hole (S1)
    F2 = LA["StallN"]
    hangA = sum(Weight(it) for it in LibCarriage(g, "A", g["LibPMax"]) if it.Role != "belt") + LA["StackN"]
    sp = SpineSection()
    m2 = hangA * 30.0 + F2 * abs(g["Col"]["A"][1] - P["LibPadR1"] - sp["yc"])     # the spine's S2 base moment (Joints)
    allow = Mat["SoleYield"] / Mat["YieldSF"]          # CHANGED (#473): MIC-6
    hx = [r for r in SI.Soles["Library"]["Rects"]]
    wW = hx[1][1] - hx[1][0]                          # the west ligament beside the hole (x 23..94.5)
    wE = hx[3][1] - hx[3][0]                          # the east one (x 148.5..173)
    tS = SI.SoleMinT                                   # after the fly-cut (storage lead)
    sW = 6.0 * m2 / (wW * tS ** 2)
    fC = SI.HousingUplift                              # #441: a crash's separating force on a worm housing, up
    lE = math.hypot(SI.SoleJoints[2][4][0][0] - 125.0, SI.SoleJoints[2][4][0][1] - 139.0)
    sE = 6.0 * fC * lE / (wE * tS ** 2)
    # CHANGED (#473, storage lead 2026-12-08): the crash is a fault load (an unbounded Z stall), checked against MIC-6's
    # yield as the 15-31 crash rows are, and reported; under a margin of 1.5 to yield the region goes on the crash
    # inspection (SI.OperatingRules, ASSEMBLY.md)
    Res("  library sole round its carriage hole (S2, MIC-6, allowable %.0f MPa, at a fly-cut sole's least %.2f): "
        "the spine's S2 base moment %.2f N.m all across the west ligament (%.1f wide): %.0f MPa (conservative: the "
        "sole bears on the bench and its own straps hold each region)" % (allow, tS, m2 / 1000.0, wW, sW),
        sW <= allow + 1e-6)
    Res("  library sole round its carriage hole, a FAULT load (an unbounded Z stall, reported against MIC-6's yield "
        "%.1f): a crash's %.0f N up on the worm housing all into J3 through the east ligament (%.1f wide, lever %.0f): "
        "%.1f MPa, %.2f to yield%s" % (
            Mat["SoleYield"], fC, wE, lE, sE, Mat["SoleYield"] / sE,
            "; under 1.5, so the region is on the crash inspection list" if Mat["SoleYield"] / sE < 1.5 else ""),
        sE <= Mat["SoleYield"] + 1e-6)
    # ---- 9. the beam plug stow over the cartridge sole
    out.append("  beam plug stow (x 240..257.525, y 197..212, z <= 30): the cartridge sole's top (%.2f) is its floor over "
               "y 197..202, the bench beyond; the plugs' stack stays under z 30 (storage lead: two 10 mm plugs on the "
               "sole reach %.2f)" % (SoleT, SoleT + 20.0))
    out.append("")
    return out, bad, warn


def TieRouteOf(it):
    """ADDED (v4): the route keep-in a tie part stands in: motor cables' bases and the riser post in MotorCableRoute, the
    beam cables' bases in SensorCableRoute; None for any other part."""
    if it.Group == "BeamJunction":              # ADDED (#502): L-J's tray, boards and plugs
        return "BeamJunction"
    if it.Group != "CableTies":
        return None
    if it.Name == "RiserTiePost" or it.Name.startswith(("TieBase_U", "TieBase_I")):
        return "MotorCableRoute"
    return "SensorCableRoute"


def CableTieParts():
    """ADDED (v4, interface revision C): the screw-down tie bases and the riser tie post of SI.CableTies (sizes ASSUMED,
    not chosen; in the storage BoM)."""
    items = []
    tb = SI.TieBase
    for path, ties in SI.CableTies.items():
        for name, (x, y, z), sup in ties:
            if sup != "base":
                continue
            z0 = SI.TieBaseOnPlate.get(name, 0.0)
            # CHANGED (#427): printed (SI.TieBase): an M3 hole HoleX off the tie point in +x (the screw's low head
            # stands on its top beside the tie) and a tunnel along y at Tunnel[3] in x for the tie, clear of the shank
            b_ = Box(x - tb["W"] / 2, x + tb["W"] / 2, y - tb["L"] / 2, y + tb["L"] / 2, z0, z0 + tb["H"])
            tw_, tz0_, tz1_, tx_ = tb["Tunnel"]
            b_ = b_.cut(Cyl(tb["Hole"] / 2, z0 - 1, z0 + tb["H"] + 1, x + tb["HoleX"], y)).cut(
                Box(x + tx_ - tw_ / 2, x + tx_ + tw_ / 2, y - tb["L"] / 2 - 1, y + tb["L"] / 2 + 1, z0 + tz0_, z0 + tz1_))
            items.append(Item("TieBase_" + name, "CableTies", b_.removeSplitter(), "printed", TolGreen, None, "TieBase"))
    rp = SI.RiserTiePost
    px, py, fy = rp["PostX"], rp["PostY"], rp["FootY"]
    foot = Box(px[0], px[1], fy[0], fy[1], 0.0, rp["FootT"])
    for by in rp["BoltY"]:
        foot = foot.cut(Cyl(SP["BoltD"] / 2, -1.0, rp["FootT"] + 1.0, (px[0] + px[1]) / 2, by))
    post = foot.fuse(Box(px[0], px[1], py[0], py[1], rp["FootT"], rp["Top"])).removeSplitter()
    for hz in rp["HoleZ"]:
        post = post.cut(CylY(1.75, py[0] - 1, py[1] + 1, px[1] - 3.5, hz))
    items.append(Item("RiserTiePost", "CableTies", post, "steel", Dark, None, "RiserTiePost"))
    return items


def BeamParts(g):
    """ADDED (#387): the beam holders and their mounts, built from the storage interface's own primitives
    (SI.BeamHolderBar, SI.BeamMounts), so the model is exactly what the keep-ins were drawn around. A holder takes one
    Adafruit 2167 element behind its slit; a library end's mount is an arm under the holder with a web up the library
    head plate's edge and a tab screwed onto its top; C's emitters stand on the head plate on standoffs; C's receivers
    sit on arms from saddles bonded on C's tube. Group BeamsLib (library tower) or BeamsCart (cartridge tower), as
    SI.BeamEndsOn says where each end stands."""
    items = []
    onLib = set(SI.BeamEndsOn["LibraryTower"])
    for key in SI.BeamPlaces:
        for end in ("Rx", "Tx"):
            grp = "BeamsLib" if (key, end) in onLib else "BeamsCart"
            items.append(Item("BeamHolder%s%s" % (key, end), grp, IF["PrimShape"](SI.BeamHolderBar(key, end)),
                              "printed", Dark, None, "BeamHolder"))
            sol = None
            for m in SI.BeamMounts[key][end]:
                if m[0] == "arm":
                    piece = IF["Bar"](m[1], m[2], m[3], m[4][0], m[4][1])
                elif m[0] in ("box", "tab"):
                    piece = Box(*m[1:7])
                else:
                    deg, half, (z0, z1) = m[1], m[2], m[3]
                    r0, r1 = SI.BeamSaddle["R"]
                    cx, cy = g["Col"]["C"]
                    ring = Part.makeCylinder(r1, z1 - z0, V(cx, cy, z0), V(0, 0, 1), 2 * half).cut(
                        Cyl(r0, z0 - 1, z1 + 1, cx, cy))
                    ring.rotate(V(cx, cy, 0), V(0, 0, 1), deg - half)
                    piece = ring
                sol = piece if sol is None else sol.fuse(piece)
            kind = "Stand" if all(m[0] == "box" for m in SI.BeamMounts[key][end]) else "Arm"
            items.append(Item("Beam%s%s%s" % (kind, key, end), grp, sol.removeSplitter(), "printed", TolBlue, None,
                              "BeamMount%s%s" % (key, end)))
    return items


def JunctionPlugBox(i, side, grow=0.0):
    """ADDED (#502): the envelope of a mated PH plug at slot i's south ("S") or north ("N") jack of L-J (ASSUMED: the
    board's thickness and height over the plug zone, SI.LibJunction PlugZone)."""
    lj, sz = SI.LibJunction, SI.BeamPigtail["Board"]["Size"]
    x0, x1 = SI.LibJunctionSlotX(i)
    xc = (x0 + x1) / 2
    y0 = lj["Y0"] + lj["TieBarT"] if side == "S" else lj["Y1"] - lj["TieBarT"] - lj["PlugZone"]
    return Box(xc - sz[2] / 2 - grow, xc + sz[2] / 2 + grow, y0 - grow, y0 + lj["PlugZone"] + grow, lj["ZF"] - grow,
               lj["ZF"] + sz[1] + grow)


def JunctionHooks(hx0, hx1):
    """ADDED (#502): one span of L-J's hold (SI.LibJunction Hold): a rigid hook under J5's north edge (hung from the
    floor) and a snap leg under its south edge (hung from the south tie bar's top through a bridge, LegGap off the
    tray's south face), as one solid."""
    lj = SI.LibJunction
    h = lj["Hold"]
    zl = SI.StorageBars["H"] - h["LipGap"] - h["LipT"]        # the lips' bottom, under J5's bottom
    yS, yN = SJ5Y()
    ys1 = yS - h["LegGap"]
    zt = lj["ZF"] + lj["TieBarH"]
    north = Box(hx0, hx1, yN + h["LipGap"], yN + h["LipGap"] + h["LegT"], zl, lj["Z0"]).fuse(
        Box(hx0, hx1, yN - h["Lip"], yN + h["LipGap"] + h["LegT"], zl, zl + h["LipT"]))
    south = Box(hx0, hx1, ys1 - h["LegT"], ys1, zl, zt).fuse(
        Box(hx0, hx1, ys1 - h["LegT"], lj["Y0"] + 0.01, zt - 2.0, zt)).fuse(
        Box(hx0, hx1, ys1 - h["LegT"], yS + h["Lip"], zl, zl + h["LipT"]))
    return north.fuse(south)


def SJ5Y():
    """ADDED (#502): strap J5's south and north edges (y), from SI.SoleJoints."""
    box = [j[2] for j in SI.SoleJoints if j[0] == "J5"][0]
    return box[2], box[3]


def JunctionBoardBox(i, grow=0.0):
    """ADDED (#502): slot i's board standing on L-J's floor (SI.BeamPigtail Board Size: L along y, W up, T along x)."""
    lj, sz = SI.LibJunction, SI.BeamPigtail["Board"]["Size"]
    x0, x1 = SI.LibJunctionSlotX(i)
    xc = (x0 + x1) / 2
    y0 = lj["Y0"] + lj["TieBarT"] + lj["PlugZone"]
    return Box(xc - sz[2] / 2 - grow, xc + sz[2] / 2 + grow, y0 - grow, y0 + sz[0] + grow, lj["ZF"] - grow,
               lj["ZF"] + sz[1] + grow)


def JunctionParts():
    """ADDED (#502): L-J, the library beams' junction tray (15-138, printed PETG on strap J5's top, hooked over its long
    edges: SI.LibJunction Hold) with its five
    Adafruit 5971 boards and the mated PH plugs in their used jacks (bought envelopes; SI.LibJunction,
    SI.JunctionBoards). Square pockets only, so the tray has no round face."""
    lj = SI.LibJunction
    x0, x1, y0, y1, z0, zf = lj["X0"], lj["X1"], lj["Y0"], lj["Y1"], lj["Z0"], lj["ZF"]
    tray = Box(x0, x1, y0, y1, z0, zf)
    for px, py, sx, sy in lj["Pockets"]:
        tray = tray.cut(Box(px - sx / 2, px + sx / 2, py - sy / 2, py + sy / 2, z0 - 1.0, z0 + lj["PocketH"]))
    by0 = y0 + lj["TieBarT"] + lj["PlugZone"]
    by1 = by0 + SI.BeamPigtail["Board"]["Size"][0]
    for i in range(len(lj["Slots"]) + 1):
        xr = x0 + i * (lj["Slot"] + lj["Rib"])
        tray = tray.fuse(Box(xr, xr + lj["Rib"], by0, by1, zf, zf + lj["RibH"]))
    tw, th = lj["TieSlot"]
    for ya, yb in ((y0, y0 + lj["TieBarT"]), (y1 - lj["TieBarT"], y1)):
        bar = Box(x0, x1, ya, yb, zf, zf + lj["TieBarH"])
        for i in range(len(lj["Slots"])):
            sx0, sx1 = SI.LibJunctionSlotX(i)
            xc = (sx0 + sx1) / 2
            bar = bar.cut(Box(xc - tw / 2, xc + tw / 2, ya - 1.0, yb + 1.0, zf + 4.0, zf + 4.0 + th))
        tray = tray.fuse(bar)
    # the hold (storage lead, 2026-12-09: no tape): a rigid hook under J5's north edge, hung from the floor, and a snap
    # leg under its south edge, hung from the south tie bar's top through a bridge, LegGap off the tray's south face
    h = lj["Hold"]
    for hx0, hx1 in h["X"]:
        tray = tray.fuse(JunctionHooks(hx0, hx1))
    items = [Item("JunctionTrayLib", "BeamJunction", tray.removeSplitter(), "printed", TolCyan, None,
                  "JunctionTrayLib")]
    for i, bn in enumerate(lj["Slots"]):
        items.append(Item("JunctionBoard_" + bn, "BeamJunction", JunctionBoardBox(i), "bought", TolGreen))
        for side, jack in zip("SN", SI.JunctionBoards[bn]["Jacks"]):
            if jack is None:
                continue
            kind = "Link" if jack == "link" else "El"
            items.append(Item("JunctionPlug%s_%s_%s" % (kind, bn, side), "BeamJunction", JunctionPlugBox(i, side),
                              "bought", Dark))
    return items


def PigtailReach(g):
    """ADDED (#502): each library-tower element's pigtail path, its element lead (SI.BeamLeads) to the head plate's hole,
    the conduit and the band (SI.CablePaths PigtailLib) and its branch to its jack at L-J, times CableSlack; and the
    826 extensions it needs over the 2167's lead and the 3894: {(key, end): (path mm, need mm, extensions)}."""
    lj = SI.LibJunction
    pp = SI.CablePaths["PigtailLib"]["Points"]
    out = {}
    for i, bn in enumerate(lj["Slots"]):
        x0, x1 = SI.LibJunctionSlotX(i)
        xc = (x0 + x1) / 2
        for side, jack in zip("SN", SI.JunctionBoards[bn]["Jacks"]):
            if jack is None or jack == "link":
                continue
            lead = BomPathLen(SI.BeamLeads[jack[0]][jack[1]])
            if side == "S":       # the emitters' branch (the polyline's): off the band at L2 to the tray's south side
                head = pp[:5]
                tail = [(xc, 205.0, 15.0), (xc, lj["Y0"] - 2.0, lj["ZF"] + lj["TieBarH"] + 1.6),
                        (xc, lj["Y0"] + lj["TieBarT"] / 2, lj["ZF"] + lj["TieBarH"] + 1.6),
                        (xc, lj["Y0"] + lj["TieBarT"] + lj["PlugZone"] / 2, lj["ZF"] + 9.0)]
            else:                 # the receivers' and CB2 Tx's branch: off the band at x 130, up the tray's west side,
                head = pp[:4]     # along its north edge to the north jack
                tail = [(134.0, 197.0, 18.0), (134.0, 268.0, 44.0), (xc, 268.0, 44.0),
                        (xc, lj["Y1"] - lj["TieBarT"] - lj["PlugZone"] / 2, lj["ZF"] + 9.0)]
            path = (lead + BomPathLen(head) + BomPathLen([head[-1]] + tail)) * CableSlack
            base = SI.BeamPart["LeadLength"] + SI.BeamPigtail["Adapter"]["Length"]
            n = max(0, int(math.ceil((path - base) / SI.BeamPigtail["Ext"]["Length"] - 1e-9)))
            out[jack] = (path, base + n * SI.BeamPigtail["Ext"]["Length"], n)
    return out


def JunctionChecks(g, fixed, refs):
    """ADDED (#502): L-J against the storage lead's rules (2026-12-09): MinGap to every fixed part but its seat on strap
    J5, the J5 screw heads under its floor, a 20 mm finger from above to every mated plug and each board's lift out of
    its slot clear at every state of both towers, ties within BeamPigtail TieWithin, and each pigtail's reach."""
    out, bad = ["Beam junction L-J (ADDED #502; storage lead's rules, 2026-12-09)"], 0
    lj, bp = SI.LibJunction, SI.BeamPigtail
    own = [it for it in fixed if it.Group == "BeamJunction"]
    ownN = set(it.Name for it in own)
    others = [it for it in fixed + [r for r in refs if r.Role != "zone"] if it.Name not in ownN]
    tray = [it for it in own if it.Name == "JunctionTrayLib"][0]
    out.append("  %s: tray 15-138 x %.1f..%.1f, y %.1f..%.1f, floor z %.3f..%.3f on strap J5's top (hooked over its edges), "
               "boards %s west to east, each %s (L x W x T), standing in a %.1f slot, terminal block up" % (
                   SI.Version, lj["X0"], lj["X1"], lj["Y0"], lj["Y1"], lj["Z0"], lj["ZF"],
                   ", ".join(lj["Slots"]), " x ".join("%.1f" % v for v in bp["Board"]["Size"]), lj["Slot"]))
    # seat: the floor on J5's top, and J5's M5 heads (ISO 4762, FastData) inside the floor's pockets
    seat = [it for it in fixed if it.Name == "StrapJ5"][0]
    dS = Gap(tray.Shape, seat.Shape)
    # each J5 screw: two M5 washers (OD 10, 1.0 each, ASSUMED as MountChecks) under an ISO 4762 head, 7.0 in all; the
    # T-nut screw anywhere in its +-1.5 slot
    hd, hk = FastData["M5"]["Shcs"]
    heads = []
    for jn_, bar_, (bx0, bx1, by0, by1), tx_, scr_ in SI.SoleJoints:
        if jn_ != "J5":
            continue
        for x, y, sl in [(sx_, sy_, 0.0) for sx_, sy_ in scr_] + [(tx_, (by0 + by1) / 2, 1.5)]:
            for dx in sorted(set((-sl, sl))):
                heads.append(Cyl(5.0, lj["Z0"], lj["Z0"] + 2.0, x + dx, y).fuse(
                    Cyl(hd / 2, lj["Z0"] + 2.0, lj["Z0"] + 2.0 + hk, x + dx, y)))
    dH = min(Gap(tray.Shape, h) for h in heads)
    ok = dS < 0.01 and dH >= P["MinGap"] - 1e-6
    bad += 0 if ok else 1
    out.append("  seated on strap J5 (gap %.2f) with J5's screws (two washers OD 10 and an M5 head d %.1f x %.1f, 7.0 in "
               "all; the T-nut screw at both ends of its slot) %.2f from the floor's pockets (>= %.1f): %s" % (
                   dS, hd, hk, dH, P["MinGap"], "ok" if ok else "FAILED"))
    # the hold (storage lead, 2026-12-09): engagement, the snap leg's strain to fit, the lips under a plug's pull, the
    # snap leg's release room, all out of J5's clamp (bar M, spacer J51) and off J5's heads
    h = lj["Hold"]
    yS, yN = SJ5Y()
    zt = lj["ZF"] + lj["TieBarH"]
    Lleg = (zt - 2.0) - (SI.StorageBars["H"] - h["LipGap"] - h["LipT"])
    # the set-down window (storage lead, 2026-12-09): the north offsets s at which the tray is lowered flat for the
    # slide-on fit. Low end: the north lips' tips (Lip + Tol long) 0.05 outside J5's north face. High end: the pockets
    # (Tol short) 0.25 off J5's screw stacks, and the snap legs (LegT + Tol thick, Lleg - Tol long) held out to clear
    # J5's south edge (Lip + Tol + s + LipGap) within StrainMax. The operator sets down at the middle
    tl = h["Tol"]
    sLo = h["Lip"] + tl + 0.05
    probe = 2.0
    fit = tray.Shape.copy()
    fit.translate(V(0, probe, 0))
    dProbe = min(Gap(fit, s_) for s_ in heads)
    sHi1 = probe + dProbe - (0.25 + tl)
    # the lip's top edge sits up the leg from its foot, so it moves the cantilever's share fLip of the foot's travel
    # (#502 review): the foot is held out (Lip + Tol + s + LipGap) / fLip
    zl_ = SI.StorageBars["H"] - h["LipGap"] - h["LipT"]
    aL = ((zt - 2.0) - (zl_ + h["LipT"])) / Lleg
    fLip = aL ** 2 * (3.0 - aL) / 2.0
    dMax = h["StrainMax"] * (Lleg - tl) ** 2 / (1.5 * (h["LegT"] + tl))
    sHi2 = dMax * fLip - (h["Lip"] + tl) - h["LipGap"]
    sHi = min(sHi1, sHi2)
    sMid = (sLo + sHi) / 2.0
    fit = tray.Shape.copy()
    fit.translate(V(0, sHi1, 0))
    dAtHi = min(Gap(fit, s_) for s_ in heads)
    dFit = (h["Lip"] + sMid + h["LipGap"]) / fLip
    eps = 1.5 * h["LegT"] * dFit / Lleg ** 2
    w = sum(x1 - x0 for x0, x1 in h["X"])
    sig = 6.0 * (h["PlugN"] / 2.0) * h["Lip"] / (w * h["LipT"] ** 2)
    rels = [Box(x0, x1, yS - h["LegGap"] - h["LegT"] - h["Release"], yS - h["LegGap"] - h["LegT"],
                SI.StorageBars["H"] - h["LipGap"] - h["LipT"], zt) for x0, x1 in h["X"]]
    dRel = min([Gap(r_, b.Shape) for r_ in rels for b in others if Near(r_, b.Shape, 2.0)] + [99.0])
    clampN = min(Gap(tray.Shape, b.Shape) for b in fixed if b.Name in ("BarM", "SpacerJ51", "SpacerJ52"))
    # the hooks against J5 itself: no overlap, and each lip LipGap under it (the seat test above only sees contact)
    hooks = [JunctionHooks(x0, x1) for x0, x1 in h["X"]]
    vJ5 = Overlap(tray.Shape, seat.Shape)
    dHook = min(Gap(k_, seat.Shape) for k_ in hooks)

    # a push on the farthest north plug levers the tray about J5's north edge: the south lip takes it alone
    yPlug = lj["Y1"] - lj["TieBarT"] - lj["PlugZone"] / 2
    fPush = h["PlugN"] * (yPlug - yN) / (yN - yS)
    sigL = 6.0 * fPush * h["Lip"] / (w * h["LipT"] ** 2)
    sig = max(sig, sigL)
    ok = (h["Lip"] >= 1.0 - 1e-6 and sHi - sLo >= h["WindowMin"] - 1e-6 and abs(dAtHi - (0.25 + tl)) < 0.05
          and sig <= h["SigmaY"] / 3.0
          and dRel >= 0.5 and clampN >= P["MinGap"] - 1e-6 and vJ5 <= 0.01 and dHook >= h["LipGap"] - 1e-3
          )
    bad += 0 if ok else 1
    out.append("  hold (no tape): rigid hooks under J5's north edge (y %.0f) and snap legs under its south edge (y %.0f), "
               "x %s, each lip %.1f under J5 and %.1f below it; snap legs %.1f long, %.1f thick; set-down window, every "
               "printed feature %.1f against the design (ASSUMED): %.2f (lips' tips 0.05 outside J5's north face) to %.2f "
               "(the pockets 0.25 off J5's screw stacks at %.2f, the legs' feet held out within %.1f %% strain at %.2f; the lip "
               "moves %.2f of the foot's travel), %.2f wide (at least %.1f); set down at %.2f, the feet held out %.1f: "
               "%.2f %% strain at nominal; a %.0f N plug "
               "pull on the lips, or a push on the farthest "
               "north plug levered onto the south lip (%.1f N): %.1f MPa at most (PETG yield %.0f, ASSUMED, a factor of 3 "
               "asked); a push over J5 bears on its top; %.1f free outside each snap foot to hold it out (nearest part "
               "%.2f, at least 0.5); hooks %.2f from bar M and J5's spacers (J5's clamp); the tray against J5: overlap "
               "%.3f mm^3, hooks %.2f from it (at least %.1f): %s" % (
                   yN, yS, " and ".join("%.1f..%.1f" % x_ for x_ in h["X"]), h["Lip"], h["LipGap"], Lleg, h["LegT"],
                   tl, sLo, sHi, sHi1, 100 * h["StrainMax"], sHi2, fLip, sHi - sLo, h["WindowMin"], sMid, dFit,
                   100 * eps,
                   h["PlugN"], fPush, sig, h["SigmaY"], h["Release"], dRel, clampN, vJ5, dHook, h["LipGap"],
                   "ok" if ok else "FAILED"))
    # every used tie slot reachable from outside its bar, and every emitter pigtail's path to the tray's south side clear
    # of the tray's own solid (#502 review: the first hook span walled both in)
    blocked = []
    trayS = tray.Shape
    for i, bn in enumerate(lj["Slots"]):
        x0, x1 = SI.LibJunctionSlotX(i)
        xc = (x0 + x1) / 2
        for side, jack in zip("SN", SI.JunctionBoards[bn]["Jacks"]):
            if jack is None:
                continue
            ya, yb = (lj["Y0"] - 2.5, lj["Y0"]) if side == "S" else (lj["Y1"], lj["Y1"] + 2.5)
            acc = Box(xc - 1.5, xc + 1.5, ya, yb, lj["ZF"] + 3.5, lj["ZF"] + lj["TieBarH"] + 2.0)
            if Overlap(acc, trayS) > 0.01:
                blocked.append("%s's %s tie slot" % (bn, side))
            if side == "S" and jack != "link":
                pts = [V(xc, 205.0, 15.0), V(xc, lj["Y0"] - 2.0, zt + 1.6), V(xc, lj["Y0"] + lj["TieBarT"] / 2,
                                                                          zt + 1.6)]
                for a_, b_ in zip(pts[:-1], pts[1:]):
                    cyl = Part.makeCylinder(1.5, (b_ - a_).Length, a_, b_ - a_)
                    if Overlap(cyl, trayS) > 0.01:
                        blocked.append("%s %s's pigtail path" % jack)
    bad += len(blocked)
    out.append("  every used tie slot reachable outside its bar (a 3 x 2.5 tie path) and every emitter pigtail's path over "
               "the south tie bar clear of the tray's own solid (hooks included): %s" % (
                   "ok" if not blocked else "FAILED: " + ", ".join(sorted(set(blocked)))))
    # MinGap to every other fixed part (the travel sweep checks the moving parts at every state)
    near, close = [], []
    for a in own:
        for b in others:
            if b.Name == "StrapJ5" and a.Name == "JunctionTrayLib":
                continue
            if not Near(a.Shape, b.Shape, P["MinGap"] + 5.0):
                continue
            d = Gap(a.Shape, b.Shape)
            near.append((d, a.Name, b.Name))
            if d < P["MinGap"] - 1e-6:
                close.append("%s/%s %.2f" % (a.Name, b.Name, d))
    bad += len(close)
    near.sort()
    out.append("  to every other fixed part, at least %.1f: %s; nearest %s" % (
        P["MinGap"], "ok" if not close else "TOO CLOSE: " + ", ".join(close),
        ", ".join("%s/%s %.2f" % (an, bn, d) for d, an, bn in near[:4]) or "none within 6"))
    # finger and lift volumes, against fixed parts and every moving part at every state of both towers
    states = [("lib", k / 12.0) for k in range(13)] + [("cart", k / 12.0) for k in range(13)]
    movers = {}
    for tw, t in states:
        movers[(tw, t)] = Moving(g, tw, t)[0]
    zTop = lj["ZF"] + bp["Board"]["Size"][1]
    vols = []
    for i, bn in enumerate(lj["Slots"]):
        x0, x1 = SI.LibJunctionSlotX(i)
        xc = (x0 + x1) / 2
        for side, jack in zip("SN", SI.JunctionBoards[bn]["Jacks"]):
            if jack is None:
                continue
            pb = JunctionPlugBox(i, side).BoundBox
            vols.append(("finger over %s's %s plug (%s)" % (bn, side, "link" if jack == "link" else "%s %s" % jack),
                         Cyl(lj["Finger"] / 2, zTop + 0.01, zTop + lj["FingerH"], xc, (pb.YMin + pb.YMax) / 2)))
        bb = JunctionBoardBox(i).BoundBox
        vols.append(("%s lifted %.0f out of its slot" % (bn, lj["Lift"]),
                     Box(bb.XMin, bb.XMax, bb.YMin, bb.YMax, zTop + 0.01, zTop + lj["Lift"])))
    fails, least = [], (1e9, "")
    for nm, v in vols:
        for b in others + [m for ms in movers.values() for m in ms]:
            if not Near(v, b.Shape, 2.0):
                continue
            d = Gap(v, b.Shape)
            if d < least[0]:
                least = (d, "%s / %s" % (nm, b.Name))
            if d < 1e-6:
                fails.append("%s hits %s" % (nm, b.Name))
    fails = sorted(set(fails))
    bad += len(fails)
    out.append("  a %.0f mm finger from above over every mated plug (%.0f up from the boards' tops) and every board "
               "lifted %.0f out of its slot, at all 13 states of both towers: %d volumes %s; nearest %s" % (
                   lj["Finger"], lj["FingerH"], lj["Lift"], len(vols), "clear" if not fails else
                   "FAILED: " + "; ".join(fails), ("%.2f (%s)" % least) if least[0] < 1e8 else "over 2 mm"))
    # ties within TieWithin of each board: the plugs' wires to their tie bar's slot, the cables to LJS
    tw_ = []
    for i, bn in enumerate(lj["Slots"]):
        x0, x1 = SI.LibJunctionSlotX(i)
        for side, jack in zip("SN", SI.JunctionBoards[bn]["Jacks"]):
            if jack is None:
                continue
            pb = JunctionPlugBox(i, side).BoundBox
            tw_.append((abs((lj["Y0"] + lj["TieBarT"] / 2) - pb.YMin) if side == "S" else
                        abs((lj["Y1"] - lj["TieBarT"] / 2) - pb.YMax), "%s %s plug" % (bn, side)))
    ljs = [p for n_, p, s_ in SI.CableTies["BeamLib"] if n_ == "LJS"][0]
    for i, bn in enumerate(lj["Slots"]):
        if not SI.JunctionBoards[bn]["Block"].startswith("Library"):
            continue
        x0, x1 = SI.LibJunctionSlotX(i)
        bb = JunctionBoardBox(i).BoundBox
        d = math.dist(((x0 + x1) / 2, (bb.YMin + bb.YMax) / 2, bb.ZMax), ljs)
        tw_.append((d, "%s's cable to tie LJS" % bn))
    worst = max(tw_)
    ok = worst[0] <= bp["TieWithin"] + 1e-6
    bad += 0 if ok else 1
    out.append("  every plug's wires and every cable tied within %.0f of its board (control box lead): farthest %.1f (%s)"
               ": %s" % (bp["TieWithin"], worst[0], worst[1], "ok" if ok else "FAILED"))
    # reach of every library-tower element's pigtail
    reach = PigtailReach(g)
    short = [k for k, (pth, need, n) in reach.items() if pth > need + 1e-6]
    bad += len(short)
    out.append("  pigtail reach (element lead %.0f + %d x 826 (%.0f) + 3894 (%.0f) against the path x %.2f): %s" % (
        SI.BeamPart["LeadLength"], max(n for p_, nd_, n in reach.values()), bp["Ext"]["Length"],
        bp["Adapter"]["Length"], CableSlack, "; ".join("%s %s %.0f / %.0f (%d ext.)" % (k[0], k[1], pth, need, n)
                                                       for k, (pth, need, n) in sorted(reach.items()))))
    out.append("  %s" % ("ok" if not short else "FAILED: too short " + ", ".join("%s %s" % k for k in short)))
    out.append("  sense (#483, #504): " + SI.BeamWiring["SenseGap"])
    out.append("  5 V load on the beam rail, worst case (control box lead, #391's 0.2 A hold PTC): 4 emitters x 20 mA "
               "(2167 product page) + 4 receivers x 10 mA (the 2167 datasheet C2916's one 'working current 10MA' line, "
               "charged to each receiver, an upper bound) + 4 x 5 V / 4.7 k pull-ups at a broken beam (RA's, RB's and "
               "C's two) + 2 Sig LEDs on RA and RB (4.7 k, Vf 1.8 ASSUMED) + 5 ON LEDs (47 k, Vf 2.0 ASSUMED) = %.1f "
               "mA, under the 150 mA line" % (80.0 + 40.0 + 4 * 5.0 / 4.7 + 2 * 3.2 / 4.7 + 5 * 3.0 / 47.0))
    out.append("  OWED: the hooks' fit on J5 (a bench print first: the snaps' feel, the lips' 0.1 under J5, and one person "
               "with two hands fits and removes it, else a lead-in on the snap lips; it holds a 20 N plug pull at the shortest-looking lip, "
               "1.0 at the worst print, else tell the storage lead before reprinting); the 5971's screw block wire range (0.34 mm2 ferrules; fallback WAGO 221-413 and a 4046); the "
               "Encore C0763A datasheet; the 4046's gauge")
    out.append("")
    return out, bad


_ItemParts = {}


def ItemParts():
    """The mask and cartridge solids of build_filter_cartridge.py (lobe hold variant, through build_mask_stowage.py),
    built once: the bare mask at the origin, bottom at z 0, and the cartridge seated in it."""
    if not _ItemParts:
        parts, c = Sto["Build"](MaskP)
        _ItemParts.update(parts)
    return _ItemParts


def MaskFrameTop():
    """Height of a bare mask's frame band over its bottom: the top of the mask solid in the annulus r 51..55 (inside
    the frame, outside the ears' bosses and balls), from build_filter_cartridge.py through build_mask_stowage.py."""
    ring = Cyl(55.0, -1.0, 20.0, 0.0, 0.0).cut(Cyl(51.0, -2.0, 21.0, 0.0, 0.0))
    return ItemParts()["Mask"].common(ring).BoundBox.ZMax


def BeamThroughItems(g):
    """ADDED (#387, storage lead): each beam against the real item it must see, not a solid ring. The beam is nine rays
    (three heights over its 0.5 slit, three offsets over 1.0 across it). Library: the printed mask alone (no balls,
    magnets or tag, so a pocket counts as open), its bottom at the pick height (S0 - BarePitch), at its three seatings
    (0, 120, 240 deg). C: the cartridge's collar, body and plate, its top face at the pick face, every 5 deg round a full
    turn (a cartridge can take any angle in the tube). Returns [(key, angles, shortest blocked length, rays that miss)]."""
    parts = ItemParts()
    mask = parts["Mask"]
    cart = parts["Collar"].fuse(parts["Body"]).fuse(parts["Plate"])
    capTop = parts["Plate"].BoundBox.ZMax
    out = []
    for key, b in SI.BeamPlaces.items():
        col = b["Column"]
        cx, cy = g["Col"][col]
        if col in "AB":
            solid, z0, angles = mask, SI.Faces["S0"] - g["LibP"], (0.0, 120.0, 240.0)
        else:
            solid, z0, angles = cart, P["CPick"] - capTop, [5.0 * i for i in range(72)]
        p = (b["RxXY"][0] - cx, b["RxXY"][1] - cy)
        q = (b["TxXY"][0] - cx, b["TxXY"][1] - cy)
        L = math.dist(p, q)
        nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L
        zr = b["Z"] - z0
        h = SI.BeamHolder["Slit"][0] / 2 - 0.05
        shortest, misses = 1e9, []
        for a in angles:
            ca, sa = math.cos(math.radians(-a)), math.sin(math.radians(-a))
            for dz in (-h, 0.0, h):
                for dl in (-0.45, 0.0, 0.45):
                    pa = (p[0] + nx * dl, p[1] + ny * dl)
                    qa = (q[0] + nx * dl, q[1] + ny * dl)
                    pr = (pa[0] * ca - pa[1] * sa, pa[0] * sa + pa[1] * ca)
                    qr = (qa[0] * ca - qa[1] * sa, qa[0] * sa + qa[1] * ca)
                    c = solid.common(Part.makeLine(V(pr[0], pr[1], zr + dz), V(qr[0], qr[1], zr + dz)))
                    length = sum(e.Length for e in c.Edges) if not c.isNull() else 0.0
                    shortest = min(shortest, length)
                    if length < 0.5:
                        misses.append("%.0f deg, dz %+.2f, across %+.2f" % (a, dz, dl))
        out.append((key, len(angles), shortest, misses, zr))
    return out


def LibTripHeights(g):
    """ADDED (#396, storage lead): where a library beam trips. The stack rises into its beam from below, so the beam
    trips when the highest mask-borne material on its rays reaches it. For each library beam and each seating (0, 120,
    240 deg: the label ear at 270, 30 and 150), the highest point of the mask, its balls, its magnets and its tag on the
    beam's three rays across (+-0.45, vertical planes along the chord), over the mask's bottom. Returns
    {key: {seating label angle: height}}."""
    parts = ItemParts()
    names = [n for n in parts if n == "Mask" or n.startswith(("MaskBall", "EarMagnet")) or n == "LabelTag"]
    out = {}
    for key, b in SI.BeamPlaces.items():
        col = b["Column"]
        if col not in "AB":
            continue
        cx, cy = g["Col"][col]
        p = (b["RxXY"][0] - cx, b["RxXY"][1] - cy)
        q = (b["TxXY"][0] - cx, b["TxXY"][1] - cy)
        L = math.dist(p, q)
        nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L
        res = {}
        for a in (0.0, 120.0, 240.0):
            ca, sa = math.cos(math.radians(-a)), math.sin(math.radians(-a))
            top = None
            for dl in (-0.45, 0.0, 0.45):
                pa = (p[0] + nx * dl, p[1] + ny * dl)
                qa = (q[0] + nx * dl, q[1] + ny * dl)
                pr = (pa[0] * ca - pa[1] * sa, pa[0] * sa + pa[1] * ca)
                qr = (qa[0] * ca - qa[1] * sa, qa[0] * sa + qa[1] * ca)
                face = Part.Face(Part.makePolygon([V(pr[0], pr[1], -1.0), V(qr[0], qr[1], -1.0),
                                                   V(qr[0], qr[1], 20.0), V(pr[0], pr[1], 20.0),
                                                   V(pr[0], pr[1], -1.0)]))
                for n in names:
                    c = parts[n].common(face)
                    if not c.isNull() and c.Area > 1e-6:
                        top = c.BoundBox.ZMax if top is None else max(top, c.BoundBox.ZMax)
            res[(SI.Item["LabelAngle"] + a) % 360.0] = top
        out[key] = res
    return out


def ClearRuns(g):
    """ADDED (#396, storage lead): the longest run over which a beam reads clear inside a stacked column. Four items are
    stacked one pitch apart (library: the mask with its balls, magnets and tag; C: the cartridge's collar, body and
    plate) and each of the beam's three rays across (+-0.45) is a vertical plane along the chord. At a height z the
    beam is taken as blocked only where all three rays meet material (each connected section of a plane spans one z
    interval); every other z inside two pitches of the stack counts as clear. Library at its three seatings, C every
    15 deg. Returns {key: (largest clear gap, worst angle)}."""
    parts = ItemParts()
    maskNames = [n for n in parts if n == "Mask" or n.startswith(("MaskBall", "EarMagnet")) or n == "LabelTag"]
    mask = Part.makeCompound([parts[n] for n in maskNames])
    cart = Part.makeCompound([parts["Collar"], parts["Body"], parts["Plate"]])
    out = {}
    for key, b in SI.BeamPlaces.items():
        col = b["Column"]
        lib = col in "AB"
        item, pitch = (mask, g["LibP"]) if lib else (cart, g["CartP"])
        angles = (0.0, 120.0, 240.0) if lib else [15.0 * i for i in range(24)]
        z0 = item.BoundBox.ZMin
        stack = []
        for k in range(4):
            s = item.copy()
            s.translate(V(0, 0, k * pitch - z0))
            stack.append(s)
        stack = Part.makeCompound(stack)
        w0, w1 = pitch, 3.0 * pitch                # two whole pitches inside the stack, clear of its ends
        cx, cy = g["Col"][col]
        p = (b["RxXY"][0] - cx, b["RxXY"][1] - cy)
        q = (b["TxXY"][0] - cx, b["TxXY"][1] - cy)
        L = math.dist(p, q)
        nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L
        worst = (-1.0, None)
        for a in angles:
            ca, sa = math.cos(math.radians(-a)), math.sin(math.radians(-a))
            cover = None
            for dl in (-0.45, 0.0, 0.45):
                pa = (p[0] + nx * dl, p[1] + ny * dl)
                qa = (q[0] + nx * dl, q[1] + ny * dl)
                pr = (pa[0] * ca - pa[1] * sa, pa[0] * sa + pa[1] * ca)
                qr = (qa[0] * ca - qa[1] * sa, qa[0] * sa + qa[1] * ca)
                face = Part.Face(Part.makePolygon([V(pr[0], pr[1], -1.0), V(qr[0], qr[1], -1.0),
                                                   V(qr[0], qr[1], 5.0 * pitch), V(pr[0], pr[1], 5.0 * pitch),
                                                   V(pr[0], pr[1], -1.0)]))
                c = stack.common(face)
                ivs = sorted((f.BoundBox.ZMin, f.BoundBox.ZMax) for f in c.Faces if f.Area > 1e-6)
                merged = []
                for lo, hi in ivs:
                    if merged and lo <= merged[-1][1] + 1e-6:
                        merged[-1][1] = max(merged[-1][1], hi)
                    else:
                        merged.append([lo, hi])
                cover = merged if cover is None else [
                    [max(x0, y0), min(x1, y1)] for x0, x1 in cover for y0, y1 in merged if min(x1, y1) > max(x0, y0)]
            cover = sorted(cover)
            gap, zc = 0.0, w0
            for lo, hi in cover:
                if hi <= w0:
                    continue
                if lo >= w1:
                    break
                gap = max(gap, max(lo, w0) - zc)
                zc = max(zc, hi)
            gap = max(gap, w1 - zc)
            if gap > worst[0]:
                worst = (gap, ((SI.Item["LabelAngle"] + a) % 360.0) if lib else a)
        out[key] = worst
    return out


def BeamChecks(g, fixed, refs):
    """ADDED (#387): the storage beams. Each beam is a 0.5 x 1.0 box (the slit's height, a width for the beam's
    straightness) from slit face to slit face. Checked: what crosses it, fixed and over both towers' travel (only its own
    column's stack, pad or carriage may); the stack-top margins the beam's height gives; the chord's place in the frame
    band or the cartridge body; the holders' height under the head; the leads' tie spacing; the wiring rule."""
    out, bad = [], 0

    def Line(s=""):
        out.append(s)

    bp, bh = SI.BeamPart, SI.BeamHolder
    slitH, beamW = bh["Slit"][0], 1.0
    Line("Storage beams (#387): %s %s %s, $%.2f a pair; holders %s, slit %.1f tall" % (
        bp["Vendor"], bp["PartNumber"], bp["Name"], bp["PriceEach"], bh["Material"], slitH))
    Line("  wiring: %s; output: %s; return: %s" % (SI.BeamWiring["Supply"], SI.BeamWiring["Output"],
                                                    SI.BeamWiring["Return"]))
    Line("  sense: %s" % SI.BeamWiring["Sense"])
    byName = {it.Name: it for it in fixed + refs}
    allBeams = {}
    for key, b in SI.BeamPlaces.items():
        p, q = b["RxXY"], b["TxXY"]
        z = b["Z"]
        allBeams[key] = IF["Bar"](p, q, beamW, z - slitH / 2, z + slitH / 2)
    frameTop = MaskFrameTop()
    lp, cp = g["LibP"], g["CartP"]
    for key, b in SI.BeamPlaces.items():
        col, z = b["Column"], b["Z"]
        cx, cy = g["Col"][col]
        (px, py), (qx, qy) = b["RxXY"], b["TxXY"]
        L = math.hypot(qx - px, qy - py)
        D = abs((px - cx) * (qy - py) - (py - cy) * (qx - px)) / L
        Line("  %s (pin %d, column %s): %s" % (key, SI.BeamPins[key]["Pin"], col, b["Job"]))
        Line("    receiver (%.2f, %.2f) at %.1f deg r %.1f, emitter (%.2f, %.2f) at %.1f deg r %.1f, beam at z %.2f; "
             "chord %.1f long, %.2f from the column axis" % (px, py, b["Rx"][0], b["Rx"][1], qx, qy, b["Tx"][0],
                                                            b["Tx"][1], z, L, D))
        okR = L <= bp["RangeBare"]
        bad += 0 if okR else 1
        Line("    length against the pair's bare range %.0f: %s; the range behind two %.1f mm slits is not rated "
             "(bench step)" % (bp["RangeBare"], "ok" if okR else "FAILED", slitH))
        z0, z1 = z - slitH / 2, z + slitH / 2
        if col in "AB":
            # the frame band: inside the frame wall (r FrameID/2 .. FrameOD/2) or crossing it twice
            fr0, fr1 = CartP["FrameID"] / 2, CartP["FrameOD"] / 2
            okD = D <= fr1 - 2.0
            pick0 = SI.Faces["S0"] - lp
            pickBand = (pick0, pick0 + frameTop)
            placeTop = pick0 - lp + frameTop
            mBlk = min(z0 - pickBand[0], pickBand[1] - z1)
            mClr = z0 - placeTop
            mTop = z0 - pick0                       # one pitch lower the top mask's balls and bosses reach pick0
            okM = mBlk >= 0.3 and mClr >= 0.3 and mTop >= 0.3
            bad += 0 if (okD and okM) else 1
            Line("    chord %.2f from the axis, frame band r %.2f..%.2f: %s (%s)" % (
                D, fr0, fr1, "ok" if okD else "FAILED, under 2 mm inside the frame's edge",
                "inside the frame wall" if D >= fr0 else "crossing the frame twice"))
            Line("    pick state: frame %.3f..%.3f (frame %.2f tall) holds the beam %.2f..%.2f with %.2f to spare; one "
                 "pitch lower its top %.3f is %.2f under it; balls and bosses there reach %.3f, %.2f under it: %s" % (
                     pickBand[0], pickBand[1], frameTop, z0, z1, mBlk, placeTop, mClr, pick0, mTop,
                     "ok" if okM else "FAILED (under 0.3)"))
        else:
            rb = CartP["BodyOD"] / 2 - (P["TubeBore"] - CartP["PlateOD"]) / 2
            okD = D <= rb - 2.0
            stand, after = P["CPick"], P["CPick"] - cp
            mBlk = stand - z1
            mClr = z0 - after
            okM = mBlk >= 0.3 and mClr >= 0.3
            bad += 0 if (okD and okM) else 1
            Line("    chord %.2f from the axis, inside the cartridge body (r %.2f less the stack's %.2f of play = "
                 "%.2f): %s" % (D, CartP["BodyOD"] / 2, (P["TubeBore"] - CartP["PlateOD"]) / 2, rb,
                                "ok" if okD else "FAILED, under 2 mm inside"))
            Line("    stack top %.3f standing: the beam %.2f..%.2f is under it by %.2f (blocked); after a pick the top "
                 "%.3f is %.2f under the beam (clear, which proves the pick): %s" % (
                     stand, z0, z1, mBlk, after, mClr, "ok" if okM else "FAILED (under 0.3)"))
            rim = P["CPick"] - cp - 1.0
            okRim = z0 >= rim + 0.5
            bad += 0 if okRim else 1
            Line("    C's tube rim %.3f, %.2f under the beam: %s" % (rim, z0 - rim, "ok, the tube is not cut" if okRim
                                                                        else "FAILED"))
        # what crosses the beam: fixed parts and references never; moving parts only of its own column
        own = [k for k in "ABCD" if k == col]
        holders = {"BeamHolder%sRx" % key, "BeamHolder%sTx" % key}
        hitsF = sorted(it.Name for it in fixed + refs if it.Role != "zone" and it.Name not in holders and
                       Overlap(allBeams[key], it.Shape) > 1e-4)
        hitsM, ownM = set(), set()
        tw = TowerOf(col)
        other = "cart" if tw == "lib" else "lib"
        for i in range(P["SweepSteps"] + 1):
            t = i / float(P["SweepSteps"])
            for to in (0.0, 1.0):
                for m in Moving(g, tw, t)[0] + Moving(g, other, to)[0]:
                    if Overlap(allBeams[key], m.Shape) > 1e-4:
                        (ownM if m.Mover in own else hitsM).add(m.Name)
        others = sorted(set(n for k2, sh in allBeams.items() if k2 != key for n in
                            ("BeamHolder%sRx" % k2, "BeamHolder%sTx" % k2)
                            if Overlap(allBeams[key], byName[n].Shape) > 1e-4))
        okH = not hitsF and not hitsM and not others
        bad += 0 if okH else 1
        Line("    crossing the beam: %s; over the travel its own column's %s (read as the stack's top, as a mask or "
             "cartridge would)%s" % (
                 "no fixed part, reference or other beam's holder" if okH else "FAILED: " + ", ".join(
                     hitsF + sorted(hitsM) + others), ", ".join(sorted(ownM)) if ownM else "nothing",
                 "" if col in "AB" else "; an empty C (pad top at most %.3f) reads clear" % g["CPMax"]))
    # ADDED (#387, storage lead): the beam through the real mask and cartridge solids at every angle they can take
    Line("  each beam through the real item (build_filter_cartridge.py solids, not a solid ring; nine rays over the 0.5 "
         "slit and 1.0 across, each must cross at least 0.5 of material):")
    for key, nAng, shortest, misses, zr in BeamThroughItems(g):
        okI = not misses
        bad += 0 if okI else 1
        what = ("the printed mask alone (balls, magnets and tag left out, so pockets count as open), %.2f..%.2f over "
                "its bottom, at its 3 seatings" % (zr - SI.BeamHolder["Slit"][0] / 2, zr + SI.BeamHolder["Slit"][0] / 2)
                if key.startswith("Library") else
                "the cartridge's collar, body and plate, %.2f..%.2f under its top face, at %d angles (every 5 deg)" % (
                    P["CPick"] - (SI.BeamPlaces[key]["Z"] + SI.BeamHolder["Slit"][0] / 2),
                    P["CPick"] - (SI.BeamPlaces[key]["Z"] - SI.BeamHolder["Slit"][0] / 2), nAng))
        Line("    %-9s %s: shortest blocked length %.1f mm, %s" % (
            key, what, shortest, "ok" if okI else "FAILED, rays that miss: " + "; ".join(misses[:6])))
    # ADDED (#396, storage lead): the home frame's trip offsets. A library beam trips when the highest mask-borne
    # material on its rays reaches the beam's centre; at the pick height that material stands TripBelowPick over it.
    # The interface carries the value at the ear-to-front seating (270, the owner's loading rule of 2026-12-04, #240)
    # and fails here on a drift over 0.001; CB1's is CPick - BeamZ Cart, computed in the interface.
    Line("  trip offsets (#396; home frame, SI.HomeU): the highest mask, ball, magnet or tag material on each library "
         "beam's three rays, over the mask's bottom, by seating (label ear angle); TripBelowPick = its height at the "
         "pick pose less the beam's centre (+-%.2f, the beam band):" % SI.BeamHalfBand)
    pick0 = SI.Faces["S0"] - g["LibP"]
    for key, res in LibTripHeights(g).items():
        col = SI.BeamPlaces[key]["Column"]
        trips = {s: (None if h is None else pick0 + h - SI.BeamZ["Library"]) for s, h in res.items()}
        front = trips[SI.Item["LabelAngle"]]
        have = SI.TripBelowPick[col]
        ok = front is not None and 0.0 < front < g["LibP"] and abs(front - have) <= 0.001
        bad += 0 if ok else 1
        Line("    %-9s %s; interface TripBelowPick %s %.3f: %s" % (
            key, ", ".join("seating %.0f: %s" % (s, "no material on the rays" if h is None else
                                                  "top %.3f, trip %.3f" % (h, trips[s]))
                           for s, h in sorted(res.items())), col, have,
            "ok (0 < trip < BarePitch, COMPUTED; bench-calibrated)" if ok else
            "FAILED (computed %s; must be 0 < trip < %.3f and match the interface within 0.001)" % (
                "none" if front is None else "%.3f" % front, g["LibP"])))
        spread = [abs(v - front) for v in trips.values() if v is not None and front is not None]
        if spread and max(spread) > 0.001:
            Line("      a mask loaded at another seating than ear to the front (OperatingRules, #240) trips this beam "
                 "up to %.3f away, and shifts the frame by that much" % max(spread))
    Line("    CB1, CB2  TripBelowPick C %.3f (CPick - BeamZ Cart); empty pads: EmptyTripU %.3f (A's pad ring top at the "
         "pad datum, LibCarriage), an empty C clear of CB1 by %.3f; beam B check within %.2f" % (
             SI.TripBelowPick["C"], SI.EmptyTripU, SI.CEmptyClear, SI.BeamBCheckTol))
    # ADDED (#396, storage lead): ClearRun, the run a lowering must read clear before the beam counts as "seen clear"
    # (OperatingRules): the largest clear gap inside a stacked column, plus the beam's height and 0.5 of margin.
    Line("  clear runs (#396; rule: seen clear = clear over a continuous lowering of at least ClearRun): the largest "
         "z gap with not all three rays on material, inside four stacked items, plus the beam's %.1f and %.1f margin:"
         % (SI.BeamHolder["Slit"][0], SI.ClearRunMargin))
    runs = ClearRuns(g)
    for kind, keys, pitch in (("Library", ("LibraryA", "LibraryB"), g["LibP"]), ("Cart", ("CB1", "CB2"), g["CartP"])):
        gapMax = max(runs[k][0] for k in keys)
        need = gapMax + SI.BeamHolder["Slit"][0] + SI.ClearRunMargin
        have = SI.ClearRun[kind]
        ok = need < pitch and abs(need - have) <= 0.001
        bad += 0 if ok else 1
        Line("    %-7s %s; ClearRun %.3f against the interface's %.3f, under the pitch %.3f: %s" % (
            kind, ", ".join("%s gap %.3f (worst at %.0f deg)" % (k, runs[k][0], runs[k][1]) for k in keys), need, have,
            pitch, "ok (COMPUTED)" if ok else "FAILED (must match within 0.001 and stay under a pitch)"))
    # ADDED (#480, C4; storage lead 2026-12-09): the library beam ends' position repeatability after a knock that beats
    # the screws' friction. Each arm sits on the head plate's top (z set by the plate: no change) and is held by its
    # tab's M3 in printed clearance holes; with one screw it can turn freely about it (the 12-09 teardown finding), with
    # two s apart it turns at most 2c / s (c the radial clearance) and its slit moves at most c + L 2c / s (L from the
    # screws' midpoint to the slit). Gated: the turn at most BeamAimMax per end, so an emitter and its receiver stay
    # aimed (ASSUMED: Adafruit publishes no beam angle for the 2167), and the slit's move at most BeamShiftMax
    c_ = (FastData["M3"]["Clear"] - 3.0) / 2
    Line("  library beam ends' repeatability after a knock (#480: 2 x M3 per arm in %.1f printed clearance, c %.2f; z "
         "set by the head plate's top; the arm taken as rigid (the PETG arm and A Tx's strip bend under a knock and "
         "spring back, not counted); gates: turn <= %.1f deg, slit move <= %.1f, both ASSUMED):" % (
             FastData["M3"]["Clear"], c_, BeamAimMax, BeamShiftMax))
    for key in ("LibraryA", "LibraryB"):
        for end in ("Rx", "Tx"):
            pts = [p_ for m in SI.BeamMounts[key][end] if m[0] == "tab"
                   for p_ in (m[7] if len(m) > 7 else (((m[1] + m[2]) / 2, (m[3] + m[4]) / 2),))]
            slit = SI.BeamEnd(key, end)[0]
            if len(pts) < 2:
                bad += 1
                Line("    %-12s one screw: the arm turns freely about it: FAILED" % (key + " " + end))
                continue
            s_ = math.dist(pts[0], pts[1])
            mid = ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
            L_ = math.dist(mid, slit)
            th = math.degrees(2 * c_ / s_)
            sh_ = c_ + L_ * 2 * c_ / s_
            ok = s_ >= 10.0 - 1e-6 and th <= BeamAimMax and sh_ <= BeamShiftMax
            bad += 0 if ok else 1
            Line("    %-12s screws %.1f apart (>= 10), slit %.1f from their midpoint: turn %.2f deg, slit move %.2f "
                 "in plan: %s" % (key + " " + end, s_, L_, th, sh_, "ok" if ok else "FAILED"))
    # the holders' tops under the head's lowest point over them
    head = IF["HeadVolumes"](SI.HeadPassFail)
    Line("  holder tops under the head's swept volume (grown %.1f; the interface section above fails any overlap):" %
         SI.HeadMargin)
    for key, b in SI.BeamPlaces.items():
        for end in ("Rx", "Tx"):
            it = byName["BeamHolder%s%s" % (key, end)]
            gmin = min((it.Shape.distToShape(h)[0], n) for n, h in head.items())
            Line("    %-22s top %.2f, %.2f from %s" % (it.Name, it.Shape.BoundBox.ZMax, gmin[0], gmin[1]))
    # leads: tied every RouteTieMax or less to their supports (within TieSupportReach of a support counts as held)
    Line("  leads (element to splice; library ends and C's emitters to the library head plate hole, C's receivers to "
         "C's riser top): lying on a support where within %.0f of one, free length at most %.0f (the ties are not "
         "placed):" % (SI.BeamLeadReach, SI.RouteTieMax))
    for key in SI.BeamPlaces:
        for end in ("Rx", "Tx"):
            pts = SI.BeamLeads[key][end]
            sup = [byName[n].Shape for n in SI.BeamLeadTies[key][end] if n in byName]
            missing = [n for n in SI.BeamLeadTies[key][end] if n not in byName]
            length, free, worst = 0.0, 0.0, 0.0
            for a, b2 in zip(pts[:-1], pts[1:]):
                seg = math.dist(a, b2)
                n = max(1, int(seg // 2.0))
                for i in range(n):
                    t = (i + 0.5) / n
                    v = V(*[a[k] + t * (b2[k] - a[k]) for k in range(3)])
                    held = any(Part.Vertex(v).distToShape(sh)[0] <= SI.BeamLeadReach for sh in sup)
                    free = 0.0 if held else free + seg / n
                    worst = max(worst, free)
                length += seg
            ok = not missing and worst <= SI.RouteTieMax
            bad += 0 if ok else 1
            Line("    %-12s %5.0f mm along %s, longest free %.0f: %s" % (
                key + " " + end, length, " and ".join(SI.BeamLeadTies[key][end]), worst,
                "ok" if ok else "FAILED" + (" (no part %s)" % ", ".join(missing) if missing else "")))
    Line("  feeds: " + "; ".join("%s's emitter from %s" % (k, b["EmitterFeed"]) for k, b in SI.BeamPlaces.items()))
    Line("  %s; the D beam (pin %d) is not placed (no field rail room, PR #377)" % (
        SI.BeamWiring["Poles"], SI.BeamPins["DOptional"]["Pin"]))
    Line()
    return out, bad


def TieChecks(g, fixed, refs):
    """ADDED (v4): every tie point of SI.CableTies sits on its support: a tie base's top, or the face of a named part
    (within SI.TieSupportReach for C's tube, whose clips stand off it; within 1.0 elsewhere)."""
    out, bad = [], 0
    byName = {it.Name: it for it in fixed + refs}
    out.append("Cable ties (ADDED v4, interface revision C): every tie point on a modelled support")
    worst, tubeOff = [], []
    for path, ties in SI.CableTies.items():
        for name, (x, y, z), sup in ties:
            pn = "TieBase_" + name if sup == "base" else sup
            if pn not in byName:
                bad += 1
                out.append("  %s %s: support %s is not in the model  FAILED" % (path, name, pn))
                continue
            d = Part.Vertex(V(x, y, z)).distToShape(byName[pn].Shape)[0]
            lim = SI.TieSupportReach if pn.startswith("Tube") else 1.0
            ok = d <= lim + 1e-6
            if pn.startswith("Tube"):
                # ADDED (v4, review): a clip on a tube stands on its wall, not in the slot that its carriage's web runs in
                k_ = pn[4]
                cx_, cy_ = g["Col"][k_]
                th_ = CartGeom(g)["Theta"][k_]
                off_ = abs(-(x - cx_) * math.sin(th_) + (y - cy_) * math.cos(th_))
                need_ = P["TubeSlotW"] / 2 + SI.TieTubeSlotMargin
                okSlot = off_ >= need_ - 1e-6
                if not okSlot:
                    ok = False
                    out.append("  %s %s: %.2f mm from %s's web plane, inside its slot (at least %.1f)  FAILED" % (
                        path, name, off_, k_, need_))
                else:
                    tubeOff.append((off_, "%s %s" % (path, name)))
            bad += 0 if ok else 1
            worst.append((d, "%s %s on %s" % (path, name, pn)))
            if not ok:
                out.append("  %s %s at (%.1f, %.1f, %.1f): %.2f mm from %s (limit %.1f)  FAILED" % (
                    path, name, x, y, z, d, pn, lim))
    n = sum(len(v) for v in SI.CableTies.values())
    out.append("  %d tie points, %d tie bases (%.0f x %.0f x %.0f, %s, ASSUMED) and the riser tie post: %s; farthest %s" % (
        n, sum(1 for v in SI.CableTies.values() for t in v if t[2] == "base"), SI.TieBase["W"], SI.TieBase["L"],
        SI.TieBase["H"], SI.TieBase["Screw"], "ok" if not bad else "FAILED", "%.2f mm (%s)" % max(worst)))
    if tubeOff:
        out.append("  clips on C's tube: every one outside the web's slot; nearest %.2f mm from the web's plane (%s), slot "
                   "half-width %.1f, the web %.2f thick" % (min(tubeOff)[0], min(tubeOff)[1], P["TubeSlotW"] / 2,
                                                            PC["WebT"]))
    out.append("  every tie base inside its own cable kind's route keep-in (interface section above); its size SI.TieBase "
               "is ASSUMED until the part is chosen")
    out.append("  the spacing along each cable path is checked by tools/build_stowage_interface.py (section 6)")
    out.append("")
    return out, bad


# ---------------------------------------------------------------------------------------------------- fasteners (#427)
# ADDED (#427, absorbs #416; storage lead and coordinator 2026-12-08): every screw of both towers as one geometric table,
# Fasteners(g, pads). Each entry is one screw: its BoM label (a Joints() row or a BomFasteners() row, so the counts are
# tied to the checks and the BoM), size, kind, the point where its head seats (p0), its axis into the joint (d), its
# length from p0 to the tip (L), and the parts it passes in order, each with what that part gets: "clear" (a clearance
# hole, ISO 273 medium), "csk" (clearance plus a 90 deg countersink for a DIN 7991 head flush with p0 (#497)), "cbore"
# (clearance plus a counterbore), "tap" (the tap drill, ISO 2306, to the tip plus a drill point; the thread is listed in
# the part's notes file), "nut" (ADDED #473: a clearance hole through the part, with an ISO 4032 nut on its far
# face, the entry's extra the nut's seat along the axis from p0; NutChecks), "sqnut" (ADDED #497: a DIN 562 square nut
# captured in a window through the part's thickness, the entry's extra the nut's near face along the axis from p0; an
# axis in the sheet's plane gets a T-slot, a clearance slot from the edge past the tip and the window across it; an axis
# across the sheet gets the window alone; SqNutCut, SqNutChecks), "pilot" (a printed part's pilot for a
# self-tapping screw), "slot" (a slot the part already has), "bought" (a bought part with its own threads or holes: a
# rail, a block, the motor, a tie base). ApplyHoles() cuts
# the holes into the parts from this table, so the checks, the assembly STEP and the part STEPs see the same holes, and
# HoleChecks() checks every screw against every part it joins. A screw whose hole another feature already drew (the
# spigot clamps, the idler head, the soles) is in the table too; its cut is the same, so cutting again changes nothing.
FastData = dict(
    # Clear: ISO 273 medium (M3 3.4, M4 4.5, M5 5.5 as SI.ScrewSizes; M2 2.4); Tap: ISO 2306 tap drill; heads: ISO 4762
    # socket head (dk, k), DIN 7991 flat head dk max (SI.ScrewSizes; CHANGED #497: was ISO 10642), ISO 7380 button head,
    # DIN 7984 low head; all from memory of the standards' tables (ASSUMED until a vendor drawing is read)
    M2=dict(Clear=2.4, Tap=1.6, Pitch=0.4, Shcs=(3.8, 2.0), Fhcs=3.8, Bhcs=(3.5, 1.3), Low=(3.8, 1.6), Pilot=1.6),
    # ADDED (#497): the idler cheeks' draw screws
    **{"M2.5": dict(Clear=2.9, Tap=2.05, Pitch=0.45, Shcs=(4.5, 2.5), Fhcs=5.0, Bhcs=(4.7, 1.5), Low=(4.5, 1.6),
                    Pilot=2.1)},
    M3=dict(Clear=SI.ScrewSizes["M3"]["Clear"], Tap=SI.ScrewSizes["M3"]["Tap"], Pitch=0.5, Shcs=(5.5, 3.0),
            Fhcs=SI.ScrewSizes["M3"]["HeadD"], Bhcs=(5.7, 1.65), Low=(5.5, 2.0), Pilot=2.5),
    M4=dict(Clear=SI.ScrewSizes["M4"]["Clear"], Tap=SI.ScrewSizes["M4"]["Tap"], Pitch=0.7, Shcs=(7.0, 4.0),
            Fhcs=SI.ScrewSizes["M4"]["HeadD"], Bhcs=(7.6, 2.2), Low=(7.0, 2.8), Pilot=3.3),
    M5=dict(Clear=SI.ScrewSizes["M5"]["Clear"], Tap=SI.ScrewSizes["M5"]["Tap"], Pitch=0.8, Shcs=(8.5, 5.0),
            Fhcs=SI.ScrewSizes["M5"]["HeadD"], Bhcs=(9.5, 2.75), Low=(8.5, 3.5), Pilot=4.2),
)
# the least wall from a hole's edge to its part's outer surface or another hole (HoleChecks): an edge-tapped hole in a
# plate, the storage lead's edge-tap rule (LA EdgeWallMin, docs/storage/INTERFACE.md); any other tapped or clearance hole
# in metal HoleWallMetal; in a printed part HoleWallPrint (two 0.4 perimeters)
HoleWallMetal, HoleWallPrint = 1.0, 0.8
# ADDED (#473, owner 2026-12-08: "let's keep the nut replacement for through holes and then keep the SCS taps"): a
# screw whose tapped hole already went through its part, with room for a nut on the far face as drawn, takes a
# clearance hole and an ISO 4032 hex nut there (op "nut"). Nut: (across flats s, height m), ISO 4032 from memory of the
# standard's table (ASSUMED until a vendor drawing is read). The screw stands NutProtrude pitches past the nut and is
# the next length of ScrewLengths (the ISO 4762 / DIN 7991 series, from memory). NutDriverOD: the OD of a nut driver
# or socket over the nut (ASSUMED), NutDriverReach how far it must reach clear along the axis (ASSUMED).
NutData = {"M2": (4.0, 1.6), "M3": (5.5, 2.4), "M4": (7.0, 3.2), "M5": (8.0, 4.7)}


# ADDED (#497; coordinator ruling on #497 CS3.1): the edge taps become DIN 562 square nuts (thin, 5.5 square x 1.8 for
# M3: from memory of the standard's table, ASSUMED until a vendor drawing is read), each in a laser window SqNutWin
# (across x along the screw) through the part's thickness, which keeps the nut inside a 6.35 sheet and stops it
# turning; an edge joint's screw runs in a SqNutSlot-wide slot from the edge to SqNutPast past its tip. Every window
# and slot keeps SqNutWeb to the part's other faces and cuts (the coordinator's gate). Strength: SqNutChecks
# CHANGED (#497): M2.5 for the idler cheeks' draw screws (an 18-8 thin square nut, McMaster 97258A122: 5.0 x 1.6, read
# 2026-12-09; McMaster stocks no steel M2.5 in DIN 562), so their windows keep SqNutWeb beside the beam standoffs' heads
SqNutData = {"M3": (5.5, 1.8), "M2.5": (5.0, 1.6)}
SqNutWin = {"M3": (5.6, 2.0), "M2.5": (5.1, 1.8)}
SqNutSlot = {"M3": 3.4, "M2.5": 2.9}
# the nuts' proof stress, MPa (ASSUMED: DIN 562 class 04 steel 380; an 18-8 thin nut taken at half of A2-70's 700 less
# a margin, 250)
SqNutProof = {"M3": 380.0, "M2.5": 250.0}
SqNutPast, SqNutWeb = 0.5, 2.0
# ADDED (#497, storage lead 2026-12-09): the torque of every square nut joint: its highest preload (Mat TorqueK 0.15)
# stays under the DIN 562 class 04 nut's proof load (380 MPa x the stress area, ASSUMED) / Mat StripSF
SqNutTorque = 0.6


def _OBox(p0, d, w, n, s, a, b):
    """ADDED (#497): a box in the frame (d, w, n) at p0: s along d, a along w, b along n (each a (lo, hi) pair)."""
    c = p0 + d * s[0] + w * a[0] + n * b[0]
    pts = [c, c + d * (s[1] - s[0]), c + d * (s[1] - s[0]) + w * (a[1] - a[0]), c + w * (a[1] - a[0]), c]
    return Part.Face(Part.makePolygon(pts)).extrude(n * (b[1] - b[0]))


def SqNutFrame(f, it):
    """ADDED (#497): (n, w, edge) for a square nut joint in part item it: the sheet's normal, the window's across
    direction (in the sheet's plane, across the screw; for an axis across the sheet, the first global axis in its
    plane), and whether the screw enters the part's edge."""
    n = SheetNormal(it.Shape)
    if _Parallel(f.D, n):
        w = [a for a in (XP, YP, ZP) if abs(a.dot(n)) < 1e-6][0]
        return n, w, False
    w = n.cross(f.D)
    w.normalize()
    return n, w, True


def SqNutCut(f, seat, it, grow=0.0):
    """ADDED (#497): the solid a square nut joint cuts from its part: the window (SqNutWin) at the nut's seat, and for
    an edge joint the clearance slot from the edge to past the tip; 'grow' enlarges it on every side (a web probe)."""
    n, w, edge = SqNutFrame(f, it)
    a_, l_ = SqNutWin[f.Size]
    big = 60.0
    if not edge:
        # the window square across the sheet, through it (the axis is the sheet's normal)
        v = n.cross(w)
        v.normalize()
        return _OBox(f.P0, w, v, f.D, (-a_ / 2 - grow, a_ / 2 + grow), (-a_ / 2 - grow, a_ / 2 + grow), (-big, big))
    win = _OBox(f.P0, f.D, w, n, (seat - grow, seat + l_ + grow), (-a_ / 2 - grow, a_ / 2 + grow), (-big, big))
    hw = SqNutSlot[f.Size] / 2 + grow
    slot = _OBox(f.P0, f.D, w, n, (-1.0, f.L + getattr(f, "SlotPast", SqNutPast) + grow), (-hw, hw), (-big, big))
    return win.fuse(slot)


# ADDED (#497): the M3 button heads McMaster stocks (91239A, read 2026-12-09: no 14 or 22)
BhcsLengths = (6, 8, 10, 12, 16, 18, 20, 25, 30)


def SqNutScrewL(size, seat, lengths=None):
    """ADDED (#497): the screw length for a square nut whose near face is 'seat' from the head: through the nut and
    NutProtrude pitches past it, rounded up to the lengths given (ScrewLengths)."""
    need = seat + SqNutData[size][1] + NutProtrude * FastData[size]["Pitch"]
    fit = [L for L in (lengths or ScrewLengths) if L >= need - 1e-9]
    return float(min(fit)) if fit else float(math.ceil(need))


def CskMouth(size):
    """ADDED (#497; storage lead 2026-12-09, rule 1): a countersink's mouth across, 90 deg: the DIN 7991 head's dk max
    (SI.ScrewSizes HeadD: 6.0 / 8.0 / 10.0, SendCutSend's countersink sizes), so a max head sits flush and a smaller
    one up to (dk max - dk min) / 2 under the face."""
    return SI.ScrewSizes[size]["HeadD"] if size in SI.ScrewSizes else FastData[size]["Fhcs"]
# a nylon-insert lock nut where the joint can back off (the storage lead: the idler axles and the pad arm screws):
# ISO 7040, the regular-height class 8 nylock (the storage lead, 2026-12-08), from memory of the standard's table
# (ASSUMED): (across flats, height)
NylockData = {"M3": (5.5, 4.0), "M4": (7.0, 5.0), "M5": (8.0, 5.0)}
# the hex key or driver on the head (HexKeyOD: a hex driver's shank, ASSUMED), over NutDriverReach along the axis
HexKeyOD = {"M2": 3.0, "M2.5": 3.5, "M3": 4.0, "M4": 5.0, "M5": 6.0}
# a nut's thread strip, taken as its proof load (ISO 898-2, from memory, ASSUMED): proof stress (MPa) x the screw's
# tensile stress area (ISO 898-1). ISO 4032 and ISO 7040 class 8 (800); an ISO 10511 thin nylock (class 05, 500) would
# strip under the pad arm screws' highest preload (2515 N against 2222 x 1.3), so it is not used
NutProof = {"hex": 800.0, "nylock": 800.0, "thin": 500.0}
# ADDED (#473, review): an ISO 7089 washer under every nut (OD, thickness; from memory, ASSUMED): an M3 nut's own face
# (dw about 4.6) on a 3.4 hole would bear about 295 MPa on 6061 at the highest preload, over its yield
NutWasher = {"M2": (5.0, 0.3), "M3": (7.0, 0.5), "M4": (9.0, 0.8), "M5": (10.0, 1.0)}
StressArea = {"M2": 2.07, "M2.5": 3.39, "M3": 5.03, "M4": 8.78, "M5": 14.2}
NutProtrude = 2.0
ScrewLengths = (5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 30, 35, 40)
NutDriverOD = {"M2": 7.0, "M2.5": 8.0, "M3": 9.0, "M4": 11.0, "M5": 12.0}
NutDriverReach = 25.0


def NutScrewL(size, seat, kind="hex"):
    """ADDED (#473): the screw length for a nut seated 'seat' from the head on its washer: through the washer and the
    nut and NutProtrude pitches past it, rounded up to ScrewLengths (past their end, to the next whole mm)."""
    need = seat + NutWasher[size][1] + (NylockData if kind == "nylock" else NutData)[size][1] + \
        NutProtrude * FastData[size]["Pitch"]
    fit = [L for L in ScrewLengths if L >= need - 1e-9]
    return float(min(fit)) if fit else float(math.ceil(need))
# ADDED (#427): the cut and machined parts' bearing seats and other fits, by part key: (kind, axis, centre, radius,
# span along the axis, the open end, the fit). The model and every check keep the finished seat; the part STEP gets the
# pilot, PilotAllow under on diameter and PilotShort short of a blind seat's floor, finished on the mill (coordinator
# 2026-12-08: SendCutSend CNC holds +-0.005 in and reads no drawing); the drawing PDF gives the finish size and fit
PilotAllow, PilotShort = 0.5, 0.2
# ADDED (#481, teardown C9): the 22 H7 seats (15-31, 15-16) are through bores the owner reams once from a 21.75 pilot
# (a 22 mm machine reamer in the knee mill's 3/4 in R8 collet, docs/storage/ASSEMBLY.md); other seats keep PilotAllow
PilotAllowBy = {22.0: 0.25}


def PilotDia(dn):
    """ADDED (#481): the pilot diameter the part STEP gets for a seat of nominal diameter dn."""
    return dn - PilotAllowBy.get(dn, PilotAllow)


class Fast:
    """One screw of the fastener table (see FastData)."""

    def __init__(self, label, size, kind, p0, d, L, stack, mover=None, note=""):
        self.Label, self.Size, self.Kind, self.P0, self.D, self.L = label, size, kind, p0, d, L
        self.Stack, self.Mover, self.Note = stack, mover, note

    def Tip(self):
        return self.P0 + self.D * self.L


def _Ax(p0, d, r, s0, s1):
    """A cylinder of radius r along d from p0 + s0 d to p0 + s1 d."""
    return Part.makeCylinder(r, s1 - s0, p0 + d * s0, d)


def HoleTool(f, op, extra=None, it=None):
    """The solid an entry of a screw's stack cuts from its part (see Fast, FastData)."""
    fd = FastData[f.Size]
    dn = float(f.Size[1:])
    if op in ("bought", "slot"):
        return None
    if op == "clear":
        return _Ax(f.P0, f.D, ClearDia(f, extra, it) / 2, -1.0, f.L + 0.01)
    if op == "nut":          # ADDED (#473): extra is the nut's seat, not a hole size
        return _Ax(f.P0, f.D, ClearDia(f, None, it) / 2, -1.0, f.L + 0.01)
    if op == "sqnut":        # ADDED (#497): extra is the square nut's seat (SqNutCut)
        return SqNutCut(f, extra, it)
    if op == "headwin":      # ADDED (#497): a round window for the head, extra (diameter, depth back from p0)
        return _Ax(f.P0, f.D, extra[0] / 2, -extra[1], 0.01)
    if op == "csk":
        rc, rk = (extra or fd["Clear"]) / 2, CskMouth(f.Size) / 2
        cone = Part.makeCone(rk + 1.0, rc, rk + 1.0 - rc, f.P0 - f.D * 1.0, f.D)
        return cone.fuse(_Ax(f.P0, f.D, rc, -1.0, f.L + 0.01))
    if op == "cbore":          # extra (r, depth + 1): the counterbore from the head seat back out of the part
        rcb, dep = extra
        return _Ax(f.P0, f.D, rcb, -dep, 0.0).fuse(_Ax(f.P0, f.D, fd["Clear"] / 2, -1.0, f.L + 0.01))
    if op in ("tap", "pilot"):
        r = (fd["Tap"] if op == "tap" else fd["Pilot"]) / 2
        return _Ax(f.P0, f.D, r, -1.0, f.L + (extra if extra is not None else 0.5 * dn + 0.5))
    raise ValueError("hole op %s" % op)


_HoleMemo = {}


def ApplyHoles(items, fasts):
    """Cut every hole of 'fasts' into the items it names (memo by item name and place, so the 13 travel states of a
    carriage are cut once each)."""
    byName = {it.Name: it for it in items}
    tools = {}
    for f in fasts:
        for nm, op, extra in f.Stack:
            if nm in byName:
                t_ = HoleTool(f, op, extra, byName[nm])
                if t_ is not None:
                    tools.setdefault(nm, []).append(t_)
    for nm, ts in tools.items():
        it = byName[nm]
        bb = it.Shape.BoundBox
        key = (nm, round(bb.XMin, 4), round(bb.YMin, 4), round(bb.ZMin, 4))
        if key not in _HoleMemo:
            sh = it.Shape
            for t_ in ts:
                sh = sh.cut(t_)
            _HoleMemo[key] = sh.removeSplitter()
        it.Shape = _HoleMemo[key]
    return items


AxleLabel = "cartridge idler axles: M5, tapped through the idler head (2) and the bottom block (1)"   # ADDED (#427)
# ADDED (#497): the head plate's angles: the tube wall M4, the plate M3 (so its hole is lasered)
HeadAngleLabel = ("library head plate to spine top: 2 steel angles, 1 x M4 tapped in the tube's wall and 1 x M3 from "
                  "the plate into the angle each")
# ADDED (#497): the library tabs' two joints (tab A square nuts, tab B printed pilots)
RingLabel = "library pad ring to disc: 3 x M3 from under the disc's two layers, tapped in the ring (SendCutSend)"
CarrierLabel = "%s 608 bearing carriers to the sole: 2 x M4 button head each, from above on the foot, tapped in the sole"
PostLabel = "cartridge base bar and posts to the sole: 1 x M5 each, from the bar's top through the post, tapped in the sole"
PadLabel = "cartridge pad to web: 3 x M3 low head (DIN 7984) in the upper layer's windows, tapped in the web's top edge"
PadHoldLabel = "cartridge pad layers: 3 x M3 x 4 socket head from under the lower layer, tapped in the upper"
ClampLabel = ("library belt clamp plate and rack to the tab: 2 x M3 through both, tab A into DIN 562 square nuts, tab B "
              "thread-forming in printed pilots")
TabLabel = ("library tab to its carriage plate: 3 x M3 along y, tab A into DIN 562 square nuts in its end, tab B "
            "thread-forming in printed pilots")
ShaftPlateLabel = ("library shaft plate 15-113 to the sole: 1 x M4 socket head through its +y tab, on a shim stack, "
                   "tapped in the sole")
ShaftPlateLabelN = ("library shaft plate 15-113 to the sole: 1 x M3 socket head from a step in its top down its -x "
                    "side, on a shim stack, tapped in the sole")      # CHANGED (#497, absorbing #503; was #496's flat heads into square nuts)


def F_(label, size, kind, p0, d, L, stack, mover=None, note=""):
    return Fast(label, size, kind, p0, d, L, [(s[0], s[1], s[2] if len(s) > 2 else None) for s in stack], mover, note)


XP, XN, YP, YN, ZP, ZN = V(1, 0, 0), V(-1, 0, 0), V(0, 1, 0), V(0, -1, 0), V(0, 0, 1), V(0, 0, -1)

# ADDED (#427): positions of the joints this issue designs (each also in Joints() and the BoM)
FX = dict(
    # pad disc to arm: 2 x M3 flat head from the disc's top into the arm's top edge (edge-tapped, walls 1.93 >= the
    # 1.75 edge-tap rule; #451 found 3 x M4 left 1.53), one on each side of the disc's hole, |dy| from the column axis
    # (the near one >= 19 from the plate face, #440's arm screws; the far one 4.6 inside the arm's end)
    # CHANGED (#497): into DIN 562 square nuts in windows in the arm's top edge (DiscNutIn under it); the far one moves
    # in from 36.4 so its window keeps SqNutWeb to the arm's end
    DiscScrewDy=(-35.0, 35.0), DiscScrewL=(16.0, 12.0), DiscScrewThread=8.0, DiscNutIn=2.0,
    # pad ring to disc: 3 x M3 flat head from the ring's top, countersunk, tapped in the disc, at r RingScrewR, at
    # angles (RingScrewDeg) off the arm's line (90 and 270 deg)
    # CHANGED (#497): ring A's screws come up from under disc A's two layers: M3 x 12, the tip 0.93 under the pick face
    RingScrewR=52.5, RingScrewDeg=(0.0, 120.0, 240.0), RingScrewL={"A": 12.0, "B": 8.0},
    # bias bar to carriage plate A: 4 x M4 flat head from the plate's outer face (flush, so the worm housing passes),
    # tapped in the bar, at (x, drop under the pad top) BiasScrews (off the notch and the tab's screws)
    # CHANGED (#497): M3 x 12 button heads, tapped in the outer layer; the +x pair at x
    # 128 (140 before): a head at 140 meets the StorageTie's PE lug at the top of the travel; the -x pair at 100.2
    # (100.0 before), so the inner layer's 3.4 holes keep SendCutSend's .250 web to its end
    # and the upper +x one at x 116, clear of the StorageTie's -x bracket 15-88 at the top of the travel
    # ADDED (#497): the carriers' M4 from above: the foot 5.65 tall, 4.35 into the sole's tap, the tip 2.0 over the bench
    CarrierScrewL=10.0, CarrierTorque=0.55,
    # CHANGED (#497, run 4's head sweep): the lower pair at drop 50 (60 met carrier 2 at the lowest pad, 0.55) and the
    # upper +x one at x 113 (116 met the tie bracket 15-88 at the top, 0.65)
    BiasScrews=((100.2, 20.0), (113.0, 20.0), (100.2, 50.0), (128.0, 50.0)), BiasScrewL=12.0,
    # fin to spine tube: 2 x M4 socket head from the fin's -x face, tapped in the tube's -x wall (z), the tips short of
    # the beam cables in the bore (x >= 63.5)
    FinScrewZ=(180.0, 290.0), FinScrewL=10.0,
    # spine foot to the sole (CHANGED, #500, storage lead 2026-12-09; the angles 15-81 of #427 are gone): two ears
    # machined on the foot 15-11, one on each y face over x FootEarX, FootEarOut out from the face and FootEarH tall on
    # the sole, each with one vertical M5 x FootEarScrewL socket head at FootEarScrewOut out, down through a 5.5 hole
    # into a SendCutSend tap in the sole, at FootEarTorque by the scale method (+-FootEarTorqueTol). FootEarX ends short
    # of 67.4 by more than the CNC tolerance (FootEarTol), so the ear at its largest keeps MinGap to the library blocks and
    # carriage plates at their lowest (x 68.5); FootEarLenTol: ISO 4762's js15 on the screw's length; FootEarHeadK: its
    # head height, the standard's maximum (from memory, ASSUMED). The ear ends 4.0 short of #501's ledge (x 70.0), so
    # the slot between them stays over SendCutSend CNC's least machined cutout (.125 in, sendcutsend.com/guidelines/
    # cnc-machining/, read 2026-12-09) with the ear at its largest. CHANGED (#500, the review of 705bdaf): the screw is
    # the M5 x 16 the frame already stocks (docs/wiring/bom_frame.csv, B0GHN9C98P), so the ear is 10.6 tall; its tip is
    # gated at the sole's least thickness (SI.SoleMinT) and ISO 4762's js15 for 10..18 mm (IT15 0.70, +-0.35)
    FootEarX=(53.4, 66.0), FootEarOut=12.5, FootEarH=10.6, FootEarScrewX=60.4, FootEarScrewOut=7.0, FootEarScrewL=16.0,
    FootEarTorque=1.0, FootEarTorqueTol=0.10, FootEarTol=0.13, FootEarLenTol=0.35, FootEarHeadK=5.0,
    # head plate to spine top: two angles 15-82 (3/4 x 3/4 x 1/8 in) on the tube's y faces over x HeadAngleX, their
    # top legs under the head plate (cut to the narrow part's edge), each with 1 x M4 tapped in the tube's wall (#416:
    # tapped, no rivet nut; HeadAngleWallZ under the plate) and 1 x M4 from the plate's top, tapped in the angle's leg
    # both angles alike (one part): the top leg cut to HeadAngleOut from the face (0.5 inside the narrow part's +y
    # edge), its screw HeadAngleScrewOut from the face
    HeadAngleX=(53.4, 67.4), HeadAngleScrewX=60.4, HeadAngleWallDrop=9.0, HeadAngleOut=8.975, HeadAngleScrewOut=5.975,
    # REMOVED (#501): the rail stops' 2 x M3 into the foot (RailStopScrewX, RailStopTap): the stops are the foot's ledges
    # 15-16 from below (SI.SoleHoles M4csk): tapped depth in its bottom; the carriers' M4 go through their foot
    # (#442: 5.65 of thread), the flat head's length to the foot's top (PC CarrierFoot), so no tip reaches the wheel
    CarrierTap=10.0,
    # MGN12 rail screws: M3 x 8 from the counterbore floor (HIWIN MGN12: hole counterbore depth ASSUMED 4.5, not read),
    # pitch 25, the end distance set so no screw lands on the foot (#436: the rails seat on the tube only).
    # ADDED (#481, teardown C13): Mgn12Skip 2 screws every second rail hole, from the lowest one the foot leaves,
    # and always the highest (both end screws kept); RailScrewChecks gates it (the screw rows and the S1 chain with the
    # rail's span between screws). Mgn12Cbd: the counterbore's diameter (HIWIN MGN12R: 6.0, ASSUMED, not read).
    # RailTorque: the rail screws' torque, N.m (ASSUMED: HIWIN's table not read; ASSEMBLY.md asks for it before the
    # bench), set by RailScrewChecks: M3 into the 6061 tube's 3.175 wall (the highest preload within its strip / 1.3),
    # M2 into the steel spine 15-37 and the 1018 saddle (set within the 8.8 bolt allowable on 2.07 mm^2; the screws
    # are bought in 12.9, Mat RailBoltYield, so the row is checked against 12.9 and keeps margin)
    Mgn12Pitch=25.0, Mgn12Cb=4.5, Mgn12L=8.0, Mgn12Skip=2, Mgn12Cbd=6.0, RailTorque={"M3": 0.6, "M2": 0.25},
    # MGN7 rail screws: M2, pitch 15, first hole MgnE7 over the rail's bottom, so none lands in the saddle's rail relief
    # or on the saddle-to-tube joint (z 92.2..98); 17 per rail
    Mgn7Pitch=15.0, Mgn7E=9.15, Mgn7N=17, Mgn7Cb=2.4, Mgn7L=6.0, Mgn7SaddleTap=4.0,
    # base bar to posts: 2 x M4 per post, x BasePostScrewX (2.0 off post 2's tie holes), y +-5 from the post's centre
    # CHANGED (#497): y +-6.75 (was +-5.0), 2.35 off the M5 through the post; the M5 from the bar's top through the bar
    # and the post into the sole's tap (SI.SoleHoles M5tap at x PostScrewX), on an ISO 7089 washer (PostWasherT),
    # PostScrewL long: the tip PostTipOver over the bench face; PostTorque (the stack row under Joints)
    # (#497) per post (BasePostScrewY, PostScrewY): the M4s 6.1 either side of the M5 (bar web 1.1), each M4 1.25 or
    # more inside the bar's edge at the post's outer end and its tap 1.0 inside the post; post 2's M5 at x PostScrewX,
    # 1.0 off the motor notch (BaseBarMotorNotch), its tie holes 1.0 beyond it
    BasePostScrewX=240.5, BasePostScrewY=((114.1, 126.3), (181.1, 193.3)), BasePostTap=8.0, BasePostBotTap=12.0,
    BasePostScrewL=12.0,      # (#497) DIN 7984 M4 x 12 (McMaster 93070A has no x 14): 5.65 into the post's 8.0 tap
    PostScrewX=240.75, PostScrewY=(120.2, 187.2), PostScrewL=60.0, PostWasherT=1.0, PostTorque=1.1, PostTieX=2.5,
    # the base bar's -x edge notched over the cartridge worm motor's lower screw head (x <= 236.25, at #441's trim):
    # (x to, y from); the base bar to post 2 screws keep 1.25 to it (storage lead 2026-12-08)
    BaseBarMotorNotch=(237.0, 186.5),
    # cartridge pad to web: 3 x M3 flat head from the pad's top into the web's top edge, at s along the web line
    PadScrewS=(-38.0, -10.0, 18.0), PadScrewTap=7.0,
    # beam holders: 1 x M2 from the holder's top, BeamHolderScrewBack from its back end, into the mount (pilot)
    BeamHolderScrewBack=2.6,
    # the C emitters' standoffs: 2 x M3 button heads in each flange (SI.BeamMounts' own comment)
    # CHANGED (#427): CB2's pair moved off its column (SI.BeamMounts CB2 Tx flange widened to x 120, y 180)
    BeamStandScrews={"CB1": [(116.5, 201.5), (123.0, 201.5)], "CB2": [(110.5, 182.5), (117.0, 188.5)]},
)


def FootEarChecks(g, fixed, refs, m2):
    """ADDED (#500, storage lead 2026-12-09): the foot 15-11's ears and their vertical M5 into the sole, at the worst
    corners. (a) The clamp: the S2 base moment on one screw, T = m2 / (2 FootEarScrewOut + SpineH), and the prying of
    the guided model (T + T a / 2 / b, a the screw's distance from the foot's face, b from the screw to the ear's end),
    gated against the least preload (FootEarTorque by the scale method, -FootEarTorqueTol, Mat TorqueK's highest);
    the rigid ear (T alone) reported. (b) Strip: the shortest screw (js15) on the thickest ear (+FootEarTol) engages the
    MIC-6 sole least: its strip / StripSF against the highest preload. (c) The tip: the longest screw on the thinnest
    ear stays at or inside the sole's bottom. (d) The ear's root in bending, the wall from the hole to the ear's end, the
    head's bearing on the ear. (e) Gaps at the worst: the ear grown by FootEarTol and the head at its largest (FastData
    Shcs dia, FootEarHeadK) against every moving part of the library at its lowest, middle and highest pads (MinGap) and
    every fixed part (> 0), and a hex driver (r 3.0, 25 long) above each head. Returns (lines, failures)."""
    fx = FX
    lines, bad = [], 0
    out_, eo, h = fx["FootEarScrewOut"], fx["FootEarOut"], fx["FootEarH"]
    w = fx["FootEarX"][1] - fx["FootEarX"][0]
    T = m2 / (2 * out_ + LA["SpineH"])
    pry = T + T * out_ / 2.0 / (eo - out_)
    kLo, kHi = Mat["TorqueK"]
    tq, tt = fx["FootEarTorque"], fx["FootEarTorqueTol"]
    pLo, pHi = tq * (1 - tt) * 1000.0 / (kHi * 5.0), tq * (1 + tt) * 1000.0 / (kLo * 5.0)
    L, lt, et = fx["FootEarScrewL"], fx["FootEarLenTol"], fx["FootEarTol"]
    engMin = (L - lt) - (h + et) - Mat["LeadIn"]["M5"]
    strip = math.pi * 5.0 * engMin / 2.0 * 0.58 * Mat["SoleYield"] / Mat["StripSF"]
    tipMin = SI.SoleMinT - ((L + lt) - (h - et))     # the sole at its least thickness after a fly-cut
    okC, okS, okT = pLo >= pry - 1e-9, pHi <= strip + 1e-9, tipMin >= -1e-9
    bad += (0 if okC else 1) + (0 if okS else 1) + (0 if okT else 1)
    lines.append("  %-62s S2 %.0f N per screw (the base moment %.0f N.mm over %.2f); prying (guided ear, %.1f out of %.1f) "
                 "%.0f N against the least preload %.0f N (M5 x %.0f at %.2f N.m by the scale method +-%.0f %%, K %.2f..%.2f): "
                 "x%.2f (rigid ear, reported: x%.2f) %s" % (
                     "library foot 15-11's ears: the clamp (#500)", T, m2, 2 * out_ + LA["SpineH"], out_, eo, pry, pLo, L,
                     tq, 100 * tt, kLo, kHi, pLo / pry, pLo / T, "ok" if okC else "FAILED"))
    lines.append("  %-62s the shortest screw (%.2f) on the thickest ear (%.2f) engages %.2f in the MIC-6 sole: strip / %.1f = "
                 "%.0f against the highest preload %.0f %s; the longest (%.2f) on the thinnest ear (%.2f) leaves the tip "
                 "%.2f inside the bottom of the sole at its least thickness, %.1f %s" % (
                     "library foot 15-11's ears: strip and tip (#500)", L - lt, h + et, engMin, Mat["StripSF"], strip, pHi,
                     "ok" if okS else "FAILED", L + lt, h - et, tipMin, SI.SoleMinT, "ok" if okT else "FAILED"))
    aw = Mat["AlYield"] / Mat["YieldSF"]
    sRoot = T * out_ / (w * h ** 2 / 6.0)
    wall = eo - out_ - FastData["M5"]["Clear"] / 2.0
    dk = FastData["M5"]["Shcs"][0]
    sHead = pHi / (math.pi / 4.0 * (dk ** 2 - FastData["M5"]["Clear"] ** 2))
    okR, okW, okH = sRoot <= aw + 1e-9, wall >= 1.0 - 1e-9, sHead <= aw + 1e-9
    bad += (0 if okR else 1) + (0 if okW else 1) + (0 if okH else 1)
    lines.append("  %-62s root %.1f MPa (<= %.0f, 6061, %.1f x %.2f); wall from the hole to the ear's end %.2f (>= 1.0); the "
                 "head (%.1f) bears %.0f MPa on the ear over the %.1f hole at the highest preload (<= %.0f, no washer) %s" % (
                     "library foot 15-11's ears: root, wall, head (#500)", sRoot, aw, w, h, wall, dk, sHead,
                     FastData["M5"]["Clear"], aw, "ok" if (okR and okW and okH) else "FAILED"))
    # gaps at the worst
    x0, x1 = fx["FootEarX"]
    yb = LA["LoopY"]
    fy = (yb - LA["SpineH"] / 2, yb + LA["SpineH"] / 2)
    vols, heads, drivers = [], [], []
    for s_, yf in ((-1, fy[0]), (1, fy[1])):
        ya, yb2 = sorted((yf, yf + s_ * (eo + et)))
        vols.append(Box(x0 - et, x1 + et, ya, yb2, SoleT, SoleT + h + et))
        yc = yf + s_ * out_
        zt = SoleT + h + et
        heads.append(Cyl(dk / 2.0, zt, zt + fx["FootEarHeadK"], fx["FootEarScrewX"], yc))
        drivers.append(Cyl(3.0, zt + fx["FootEarHeadK"], zt + fx["FootEarHeadK"] + 25.0, fx["FootEarScrewX"], yc))
    near = lambda a, b: a.BoundBox.XMin < b.BoundBox.XMax + 8 and b.BoundBox.XMin < a.BoundBox.XMax + 8 and \
        a.BoundBox.YMin < b.BoundBox.YMax + 8 and b.BoundBox.YMin < a.BoundBox.YMax + 8 and \
        a.BoundBox.ZMin < b.BoundBox.ZMax + 8 and b.BoundBox.ZMin < a.BoundBox.ZMax + 8
    fixedOthers = [it for it in fixed + list(refs) if it.Role != "zone" and it.Name not in ("SpineFoot", "LibBasePlate")]
    leastF = (99.0, "")
    for v in vols + heads:
        for it in fixedOthers:
            if near(v, it.Shape):
                d = v.distToShape(it.Shape)[0]
                if d < leastF[0]:
                    leastF = (d, it.Name)
    leastM, leastD = (99.0, ""), (99.0, "")
    # CHANGED (#500, review): every library moving part (Moving: carriages, pads, cages' moving parts) over 13 states,
    # as #501's ledge check does
    for k_ in range(13):
        for it in Moving(g, "lib", k_ / 12.0)[0]:
            for v in vols + heads:
                if near(v, it.Shape):
                    d = v.distToShape(it.Shape)[0]
                    if d < leastM[0]:
                        leastM = (d, "%s at t %.2f" % (it.Name, k_ / 12.0))
            for v in drivers:
                if near(v, it.Shape):
                    d = v.distToShape(it.Shape)[0]
                    if d < leastD[0]:
                        leastD = (d, "%s at t %.2f" % (it.Name, k_ / 12.0))
    for v in drivers:
        for it in fixedOthers:
            if near(v, it.Shape):
                d = v.distToShape(it.Shape)[0]
                if d < leastD[0]:
                    leastD = (d, it.Name)
    okG = leastM[0] >= P["MinGap"] - 1e-9 and leastF[0] > 1e-9 and leastD[0] > 1e-9
    bad += 0 if okG else 1
    lines.append("  %-62s the ear %.2f larger and the heads at their largest (%.1f x %.1f): %.2f to the moving parts (%s; >= %.1f), "
                 "%.2f to the fixed parts (%s; > 0); a hex driver (r 3.0, 25 long) over each head %.2f (%s) %s" % (
                     "library foot 15-11's ears: gaps at the worst (#500)", et, dk, fx["FootEarHeadK"], leastM[0], leastM[1],
                     P["MinGap"], leastF[0], leastF[1], leastD[0], leastD[1], "ok" if okG else "FAILED"))
    return lines, bad


EarLabel_ = "library spine foot to the sole: 2 ears on the foot, 1 x M5 down through each into the sole"


def LibAngle(x0, x1, yFace, s, z0, legDown, legOut, t):
    """A steel angle along x on a library spine y face: its leg on the face (from z0 down legDown), its other leg
    horizontal at z0 out to legOut from the face (s: +1 for the +y face)."""
    a = Box(x0, x1, min(yFace, yFace + s * t), max(yFace, yFace + s * t), z0 - legDown, z0)
    b = Box(x0, x1, min(yFace, yFace + s * legOut), max(yFace, yFace + s * legOut), z0 - t, z0)
    return a.fuse(b).removeSplitter()


BeamHolderScrew = {}     # ADDED (#427): (key, end) -> (x, y) of the holder's M2, picked on the built parts


def PickBeamHolderScrews(items):
    """ADDED (#427): each beam holder's M2 goes down through the holder into its mount where the mount stands under it:
    along the holder's axis from its back end (BeamHolderScrewBack), the first point whose r 1.6 core has 3.0 of mount
    under the holder, else the point with the most (at least 60 %)."""
    byName = {it.Name: it for it in items}
    for key_ in SI.BeamPlaces:
        for end in ("Rx", "Tx"):
            prim = SI.BeamHolderBar(key_, end)
            a_, b_, z0_ = prim[1], prim[2], prim[4]
            ux, uy = a_[0] - b_[0], a_[1] - b_[1]
            ln = math.hypot(ux, uy)
            ms = SI.BeamMounts[key_][end]
            kind = "Stand" if all(m[0] == "box" for m in ms) else "Arm"
            mount = byName["Beam%s%s%s" % (kind, key_, end)].Shape
            # CHANGED (#427, the copies check): on the holder's axis only, so the eight holders stay one part
            tMax = 0.0
            nx, ny = -uy / ln, ux / ln
            # the spot whose largest probe (r 1.6 down to 1.0) stands wholly on the mount: the largest first, then the
            # nearest the holder's axis, then the nearest its back end
            best = None
            s_ = FX["BeamHolderScrewBack"]
            while s_ <= FX["BeamHolderScrewBack"] + 1e-6:
                t_ = -tMax
                while t_ <= tMax + 1e-6:
                    x_, y_ = b_[0] + ux / ln * s_ + nx * t_, b_[1] + uy / ln * s_ + ny * t_
                    for rp in (1.6, 1.4, 1.2, 1.0):
                        probe = Cyl(rp, z0_ - 3.0, z0_, x_, y_)
                        if probe.common(mount).Volume >= probe.Volume * 0.999:
                            cand = (-rp, round(abs(t_), 3), s_, (x_, y_))
                            if best is None or cand < best:
                                best = cand
                            break
                    t_ += 0.25
                s_ += 0.25
            if best is not None:
                BeamHolderScrew[(key_, end)] = (best[3], -best[0])
            else:       # the same place in every holder (one part); no screw where no mount stands under it
                sb = FX["BeamHolderScrewBack"]
                BeamHolderScrew[(key_, end)] = ((b_[0] + ux / ln * sb, b_[1] + uy / ln * sb), 0.0)
            # every holder has the M2's clearance hole, screwed or only bonded, so the eight stay one part
            (hx_, hy_), _r = BeamHolderScrew[(key_, end)]
            hit = byName["BeamHolder%s%s" % (key_, end)]
            hit.Shape = hit.Shape.cut(Cyl(FastData["M2"]["Clear"] / 2, prim[4] - 1.0, prim[5] + 1.0, hx_, hy_)).removeSplitter()


def MotorScrewNote(tw, p_):
    """ADDED (#427): a motor screw whose hole the cartridge housing's service trim (#441) cuts through: reported."""
    if tw == "cart" and p_.x + FastData["M3"]["Clear"] / 2 > CartGeom_SpineX0() - PC["ServiceTrimGap"] - 1e-6:
        return ("reported[material]: the cartridge housing's +x face is trimmed to x %.2f (#441, service), through this screw's "
                "hole at x %.2f; its head bears on what is left of the motor wall's inner face" % (
                    CartGeom_SpineX0() - PC["ServiceTrimGap"], p_.x))
    return ""


def CartGeom_SpineX0():
    return PC["SpineX1"] - PC["SpineBX"]


def NewAngles(g):
    """ADDED (#427): the steel angles this issue designs (FX): 15-81 at the spine foot and 15-82 under the head plate.
    15-82's leg and thickness from SI.EndAngle (3/4 x 3/4 x 1/8 in, ASSUMED); 15-81 is gone since #500 (the
    foot's ears, FX FootEar*)."""
    a = SI.EndAngle
    t, leg = a["T"], a["Leg"]
    items = []
    x0, x1 = LA["SpineX"]
    yb = LA["LoopY"]
    fy = (yb - LA["SpineH"] / 2, yb + LA["SpineH"] / 2)
    # REMOVED (#500): the foot angles 15-81; the foot's ears hold it to the sole (FX FootEar*)
    hz0 = LA["HeadZ0"]
    hx0, hx1 = FX["HeadAngleX"]
    for s, yf, nm in ((-1, fy[0], "N"), (1, fy[1], "P")):
        items.append(Item("HeadAngle" + nm, "LibTower", LibAngle(hx0, hx1, yf, s, hz0, leg, FX["HeadAngleOut"], t),
                          "steel", Dark, None, "LibHeadAngle"))
    return items


TieLabels = dict(   # ADDED (#458): the StorageTie's end joints (Joints, BomFasteners, the fastener table)
    Tie="StorageTie ends to their brackets: 2 x M3 socket head per end, through the tie, tapped in the bracket",
    Spine="StorageTie +x bracket to the cartridge spine: 2 x M4 in counterbores, tapped in the spine's -x wall",
    Arm="StorageTie -x bracket to the head plate arm: 2 x M3 socket head from under the bracket, through it, tapped "
        "in the arm")


def TieFasteners(g):
    """ADDED (#458): the StorageTie's end joints (TieJoint) in the fastener table."""
    n, p = TieJoint["N"], TieJoint["P"]
    yL = CartGeom(g)["yL"]
    out = []
    for z in n["TieScrewZ"]:
        out.append(F_(TieLabels["Tie"], "M3", "SHCS", V(n["TieScrewX"], ST["Y"][0], z), YP, n["TieScrewL"],
                      [("StorageTie", "clear"), ("TieBracketN", "tap")]))
    for z in p["TieScrewZ"]:
        out.append(F_(TieLabels["Tie"], "M3", "SHCS", V(p["TieScrewX"], ST["Y"][0], z), YP, p["TieScrewL"],
                      [("StorageTie", "clear"), ("TieBracketP", "tap")]))
    for x in n["ArmScrewX"]:        # CHANGED (#497): from under the bracket, tapped through the arm (SendCutSend)
        out.append(F_(TieLabels["Arm"], "M3", "SHCS", V(x, n["ArmScrewY"], n["Z"][0]), ZP, n["ArmScrewL"],
                      [("TieBracketN", "clear"), ("LibHeadPlate", "tap", 1.0)]))
    cr, cd = p["Cbore"]
    for z in p["SpineScrewZ"]:
        # through-tapped in the wall (the drill runs 1.5 past the tip, out of the 3.05 wall into the bore)
        out.append(F_(TieLabels["Spine"], "M4", "SHCS", V(p["SpineScrewSeatX"], yL, z), XP, p["SpineScrewL"],
                      [("TieBracketP", "cbore", (cr, cd + 1.0)), ("CartSpine", "tap", 1.5)]))
    return out


def Fasteners(g, pads=None, fixed=True):
    """ADDED (#427): every screw of both towers (see Fast). 'pads': the column pad tops of the moving carriages to
    include ({key: pad}); None gives the fixed screws only; fixed=False leaves the fixed screws out."""
    out = []
    if fixed:
        out += FixedFasteners(g) + MagazineFasteners(g)      # CHANGED (#475): and the magazine seat's
    if pads is None:
        return out
    return out + MovingFasteners(g, pads)


CageLabels = dict(   # ADDED (#482): the library cages' screws (CG)
    Pins="library cage top ring's locating pins: 2 x M3 x 6 set screws, tapped in the head plate, flush with the tab",
    Lock="library cage lock: 1 knurled M3 x 16 thumb screw through the fin socket's boss and -x wall, the base ring's peg "
         "and into the socket's +x wall (double shear)",
    Socket="library cage fin socket to the spine fin: 1 x M3 socket head, tapped through the fin",
    Guard="library idler guard to the head plate: 1 x M3 socket head from below, tapped in the head plate")


def CageFasteners(g):
    """ADDED (#482): the cages' locating pins (set screws in 15-14), the locks (thumb screws through the fin sockets
    into the pegs, finger tight) and the fin sockets' screws."""
    out = []
    tz1 = LA["HeadZ0"] + LA["HeadT"] + CG["TabT"]
    cr, cd = CG["SocketCbore"]
    for key in ("A", "B"):
        for px_, py_ in CG["Pins"][key]:
            out.append(F_(CageLabels["Pins"], "M3", "set", V(px_, py_, tz1), ZN, CG["PinL"],
                          [("CageRing" + key, "clear", CG["PinHole"]), ("LibHeadPlate", "tap", 1.0)]))
        pr, pa = CG["Peg"][key]
        px, py = _Polar(g["Col"][key][0], g["Col"][key][1], pr, pa)
        sx0 = CG["Socket"][key][0]
        if key == "A":         # ADDED (C14): the library idler guard's screw
            gx, gy = GD["LibScrew"]
            out.append(F_(CageLabels["Guard"], "M3", "SHCS", V(gx, gy, GD["LibBlock"][4]), ZP, GD["LibScrewL"],
                          [("IdlerGuardAB", "clear"), ("LibHeadPlate", "tap", 2.5)]))
        out.append(F_(CageLabels["Lock"], "M3", "thumb", V(sx0 - CG["LockBoss"][1], py, CG["LockZ"]), XP, CG["LockL"],
                      [("CageSocket" + key, "pilot"), ("CageBase" + key, "clear", CG["LockHole"])],
                      note="reported[wall]: a cross hole, through the socket's peg hole and the peg by design (#482)"))
        # CHANGED (#482, second review): the screw's head seats at x SocketSeatX whatever the socket's -x face, so its
        # M3 x 16 ends where it did in 15-12 (the counterbore deepens with the socket)
        sx_ = CG["SocketSeatX"]
        out.append(F_(CageLabels["Socket"], "M3", "SHCS", V(sx_, CG["SocketScrew"][key], CG["SocketScrewZ"]), XP,
                      CG["SocketScrewL"], [("CageSocket" + key, "cbore", (cr, sx_ - sx0 + 1.0)), ("SpineFin", "tap", 2.0)]))
    return out


def FixedFasteners(g):
    """ADDED (#427): the screws of the fixed parts (see Fasteners)."""
    out = CageFasteners(g)          # ADDED (#482)
    fd = FastData
    t_ = SI.EndAngle["T"]
    # ---- library, fixed
    x0, x1 = LA["SpineX"]
    yb = LA["LoopY"]
    fy0, fy1 = yb - LA["SpineH"] / 2, yb + LA["SpineH"] / 2
    w = LA["SpineWall"]
    fs = LA["FootSpigot"]
    for zs in fs["ScrewZ"]:
        out.append(F_("library spine tube clamped on the foot's spigot: 2 x M5 along x through the fin", "M5", "SHCS",
                      V(x0 - LA["FinT"], fs["ScrewY"], zs), XP, fs["ScrewL"],
                      [("SpineFin", "clear", 5.5), ("SpineTube", "clear", 5.5),
                       ("SpineFoot", "tap", fs["X1"] - (x0 - LA["FinT"] + fs["ScrewL"]) + 0.5)]))     # through (#436)
    for zf in FX["FinScrewZ"]:
        out.append(F_("library fin to spine tube: 2 x M4, tapped in the tube's -x wall", "M4", "SHCS",
                      V(x0 - LA["FinT"], yb, zf), XP, FX["FinScrewL"],
                      [("SpineFin", "clear"), ("SpineTube", "tap", 0.0)]))
    # CHANGED (#500): the foot's ears, one vertical M5 each, down into a SendCutSend tap in the sole (FX FootEar*)
    for s_, yf in ((-1, fy0), (1, fy1)):
        out.append(F_("library spine foot to the sole: 2 ears on the foot, 1 x M5 down through each into the sole", "M5", "SHCS", V(FX["FootEarScrewX"], yf + s_ * FX["FootEarScrewOut"], SoleT + FX["FootEarH"]),
                      ZN, FX["FootEarScrewL"], [("SpineFoot", "clear"), ("LibBasePlate", "tap", 1.0)]))
    # the head plate angles (#416: the tube's wall tapped M4)
    hz0, hz1 = LA["HeadZ0"], LA["HeadZ0"] + LA["HeadT"]
    hx = FX["HeadAngleScrewX"]
    for s, yf, nm in ((-1, fy0, "N"), (1, fy1, "P")):
        out.append(F_(HeadAngleLabel, "M4", "SHCS",
                      V(hx, yf + s * t_, hz0 - FX["HeadAngleWallDrop"]), V(0, -s, 0), t_ + w + 1.0,
                      [("HeadAngle" + nm, "clear"), ("SpineTube", "tap", 0.0)]))
        edge = LA["HeadNarrowY"][0] if s < 0 else LA["HeadNarrowY"][1]
        # CHANGED (#497): M3 (was M4): its lasered 3.4 hole keeps SendCutSend's .187 web to the plate's +y edge (the
        # M4's 4.8 left 1.10, under 1.42, so it was drilled in house)
        out.append(F_(HeadAngleLabel, "M3", "SHCS", V(hx, yf + s * FX["HeadAngleScrewOut"], hz1), ZN,
                      LA["HeadT"] + t_, [("LibHeadPlate", "clear"), ("HeadAngle" + nm, "tap", 0.5)]))
    # REMOVED (#501): the rail stops' screws into the foot (the stops are the foot's ledges)
    # MGN12 rails into the tube's y walls (transfer-drilled from the cut rail)
    ra, rb = LA["RailZ"]
    n12 = int((rb - ra) // FX["Mgn12Pitch"]) + 1
    e12 = ((rb - ra) - (n12 - 1) * FX["Mgn12Pitch"]) / 2
    zs12 = RailScrewZ12(fd["M3"]["Tap"])
    for key in ("A", "B"):
        c = LibCarriageY(key)
        s = c["sign"]
        for z in zs12:
            out.append(F_("MGN12 rails to the spine tube: M3 in every second rail hole and both end holes (#481), "
                          "transfer-drilled from the cut rail", "M3",
                          "SHCS", V(LA["RailX"], c["railTop"] - s * FX["Mgn12Cb"], z), V(0, -s, 0), FX["Mgn12L"],
                          [("Rail" + key, "bought"), ("SpineTube", "tap", 0.0)]))
    # PE lead on the spine's -y wall (#416: tapped M5, a star washer under the ring lug)
    out.append(F_("PE leads: library spine (tapped M5), StorageTie (5.5 hole and an M5 nut)", "M5", "SHCS",
                  V(LibPe["X"], fy0 - 1.0, LibPe["Z"]), YP, 1.0 + w + 1.0, [("PeLugLib", "bought"),
                                                                            ("SpineTube", "tap", 0.0)]))
    out.append(F_("PE leads: library spine (tapped M5), StorageTie (5.5 hole and an M5 nut)", "M5", "SHCS",
                  V(ST["PeX"], ST["Y"][1] + 1.0, ST["PeZ"]), YN, 2.0 + ST["T"] + 3.0,
                  [("PeLugTie", "bought"), ("StorageTie", "clear", 5.5)]))
    out += TieFasteners(g)          # ADDED (#458)
    # idler cheeks: the draw screws (#439), edge-tapped CheekScrewDepth in the cheek's top
    ch = g["LibGeo"]["cheek"]
    cz0, cz1 = CheekZ("AB")
    for side in ("hub", "plain"):
        ym = sum(ch[side]) / 2
        for xh in LA["CheekScrewX"][side]:
            # CHANGED (#497): into a DIN 562 square nut in a window CheekNutIn under the cheek's top; the model draws
            # the lowest take-up, so the slot runs IdlerTakeUp further past the tip
            seat_ = (hz1 - cz1) + LA["CheekNutIn"]
            f_ = F_("library idler cheeks to the head plate: 4 x M2.5 draw screws into square nuts in the cheeks",
                    LA["CheekScrewSize"], "SHCS", V(xh, ym, hz1), ZN, LA["CheekScrewL"],
                    [("LibHeadPlate", "clear"), ("IdlerCheek_" + side, "sqnut", seat_)])
            f_.SlotPast = LA["IdlerTakeUp"] + SqNutPast
            out.append(f_)
    # the shaft plate 15-113 to the sole. CHANGED (#497, absorbing #503): one M4 socket head from the flange's top at each
    # end, through its x slot and a shim stack, tapped in the sole by SendCutSend (SI.SoleHoles M4tap at y > 190); the
    # model draws the nominal stack ShaftGap and the middle length
    pn_ = "ShaftBlockLib_y%.0f" % P["LibShaftBlocks"][0]
    zTop_ = P["ShaftZ"] + LA["ShaftBoreD"] / 2 + 4        # the plate's top (on the shaft's line, whatever the stack)
    for x_, y_, kind in SI.SoleHoles["Library"]:
        if kind == "M4tap" and y_ > 190.0:
            out.append(F_(ShaftPlateLabel, "M4", "SHCS", V(x_, y_, SoleT + LA["ShaftGap"] + LA["ShaftFlangeT"]), ZN,
                          LA["ShaftScrewLs"][len(LA["ShaftScrewLs"]) // 2],
                          [(pn_, "slot"), ("LibBasePlate", "tap", 0.0)]))
        if kind == "M3tap" and y_ > 200.0:
            out.append(F_(ShaftPlateLabelN, "M3", "SHCS", V(x_, y_, LA["ShaftStep"]), ZN, LA["ShaftScrewN"][2],
                          [(pn_, "clear", LA["ShaftHoleN"]),
                           ("LibBasePlate", "tap", 0.0)]))
    # carriers to the soles (SI.SoleHoles M4tap), library then cartridge
    # CHANGED (#497, storage lead's ruling (d)): reversed: M4 button heads from above on the carrier's foot (a through
    # hole, SendCutSend CNC), tapped in the sole by SendCutSend; no countersink in the sole's bench face (rule 1)
    for x_, y_, kind in SI.SoleHoles["Library"]:
        if kind == "M4tap" and y_ < 170.0:
            nm = "LibBearingCarrier1" if y_ < 140 else "LibBearingCarrier2"
            out.append(F_(CarrierLabel % "library", "M4", "BHCS", V(x_, y_, PC["CarrierFoot"][1]), ZN,
                          FX["CarrierScrewL"], [(nm, "clear"), ("LibBasePlate", "tap", 0.0)]))
    for x_, y_, kind in SI.SoleHoles["Cartridge"]:
        if kind == "M4tap" and 195.0 < x_ < 230.0 and 125.0 < y_ < 160.0:
            nm = "CartBearingCarrier1" if x_ > 215 else "CartBearingCarrier2"
            out.append(F_(CarrierLabel % "cartridge", "M4", "BHCS", V(x_, y_, PC["CarrierFoot"][1]), ZN,
                          FX["CarrierScrewL"], [(nm, "clear"), ("CartSolePlate", "tap", 0.0)]))
    # worm housings: hold-down (low head from above, counterbored in the floor, tapped in the sole), studs, motor screws
    for tw, sole, lower, upper in (("Library", "LibBasePlate", "LibHousingLower", "LibHousingUpper"),
                                   ("Cartridge", "CartSolePlate", "CartHousingLower", "CartHousingUpper")):
        holes = [(x_, y_) for x_, y_, k in SI.SoleHoles[tw] if k == "M3tap"]
        for x_, y_ in holes:
            if tw == "Library" and y_ > 180:            # tie bases L1, L2 (below)
                continue
            if tw == "Cartridge" and (x_ > 235 or y_ > 200):   # the idler angle and tie base L4 (below)
                continue
            stud = (tw == "Library" and abs(x_ - 81.0) < 0.1) or (tw == "Cartridge" and abs(y_ - 111.15) < 0.1)
            if stud:
                out.append(F_("worm housing halves: 2 x M3 studs through both into the sole, nut on top", "M3", "stud",
                              V(x_, y_, P["Hz"][1] - 3.0), ZN, P["Hz"][1] - 3.0,
                              [(upper, "slot"), (lower, "slot"), (sole, "tap", 0.5)]))
            else:
                out.append(F_("worm housing to its sole: 4 x M3 low head from above, tapped in the sole", "M3", "low",
                              V(x_, y_, SoleT + 4.0), ZN, 4.0 + SoleT, [(lower, "slot"), (sole, "tap", 0.5)]))
    # motor screws: from the motor wall's inner face into the motor's own threads; the wall's 3.4 holes are #441's
    zw = P["ShaftZ"] + P["CentreDist"]
    hsm = P["MotorHoleSpacing"] / 2
    for tw in ("lib", "cart"):
        wf = WormFrames[tw]
        ca, sa = math.cos(math.radians(wf["ang"])), math.sin(math.radians(wf["ang"]))
        pre = "Lib" if tw == "lib" else "Cart"
        for dv in (-hsm, hsm):
            for dz in (-hsm, hsm):
                u_, v_ = wf["u1"] - P["HMotorWall"], dv
                p_ = V(wf["sx"] + u_ * ca - v_ * sa, wf["wy"] + u_ * sa + v_ * ca, zw + dz)
                d_ = V(ca, sa, 0)
                half = "HousingLower" if dz < 0 else "HousingUpper"
                out.append(F_("motor to worm housing: 4 x M3 per NEMA 17 face", "M3", "SHCS", p_, d_,
                              P["HMotorWall"] + 4.0, [(pre + half, "slot"), (pre + "Motor17HS08", "bought")],
                              note=MotorScrewNote(tw, p_)))
    # tie bases on a sole (M3 tapped in the sole)
    for path_, ties in SI.CableTies.items():
        for name_, (x_, y_, z_), sup in ties:
            if sup == "base" and name_ in SI.TieBaseOnPlate:
                sole = "CartSolePlate" if x_ > 190 else "LibBasePlate"
                out.append(F_("tie bases on a sole: 1 x M3 each, tapped in the sole", "M3", "low",
                              V(x_ + SI.TieBase["HoleX"], y_, SoleT + SI.TieBase["H"]), ZN, SI.TieBase["H"] + SoleT,
                              [("TieBase_" + name_, "slot"), (sole, "tap", 0.5)]))
    q = CartGeom(g)
    sx0 = q["SpineX"][0]
    # beam mounts on the library head plate: the arms' tabs (1 x M3 button head) and the standoffs (2 x M3 button
    # heads in their flange, SI.BeamMounts), tapped in the plate
    for key_, ends in SI.BeamMounts.items():
        for end in ("Rx", "Tx"):
            ms = ends[end]
            kind = "Stand" if all(m[0] == "box" for m in ms) else "Arm"
            nm = "Beam%s%s%s" % (kind, key_, end)
            for m in ms:
                if m[0] == "tab":
                    # CHANGED (#480, C4): a tab's screws are its 8th field (two per library arm), else one at its centre
                    for px_, py_ in (m[7] if len(m) > 7 else (((m[1] + m[2]) / 2, (m[3] + m[4]) / 2),)):
                        out.append(F_("beam arms' tabs to the library head plate: 2 x M3 each (#480), tapped into the "
                                      "plate", "M3", "BHCS", V(px_, py_, m[6]), ZN, (m[6] - m[5]) + LA["HeadT"],
                                      [(nm, "clear"), ("LibHeadPlate", "tap", 0.0)]))
            if kind == "Stand":
                fl = ms[0]
                for p_ in FX["BeamStandScrews"][key_]:
                    out.append(F_("beam standoffs to the library head plate: 2 x M3 button head (ISO 7380) each, tapped "
                                  "into the plate", "M3", "BHCS", V(p_[0], p_[1], fl[6]), ZN, (fl[6] - fl[5]) +
                                  LA["HeadT"], [(nm, "clear"), ("LibHeadPlate", "tap", 0.0)]))
    # beam holders to their mounts: 1 x M2 from the holder's top, near its back end, into the mount (pilot)
    onLib = set(SI.BeamEndsOn["LibraryTower"])
    for key_ in SI.BeamPlaces:
        for end in ("Rx", "Tx"):
            prim = SI.BeamHolderBar(key_, end)
            z0_, z1_ = prim[4], prim[5]
            if (key_, end) not in BeamHolderScrew:
                continue
            (px_, py_), rp_ = BeamHolderScrew[(key_, end)]
            if rp_ < FastData["M2"]["Pilot"] / 2 + HoleWallPrint - 1e-6:
                continue        # CHANGED (storage lead 2026-12-08): no M2 where the mount gives no wall: bonded only
            ntB = ""
            ms = SI.BeamMounts[key_][end]
            kind = "Stand" if all(m[0] == "box" for m in ms) else "Arm"
            lbl = ("beam holders on the library tower to their mounts: 1 x M2 each" if (key_, end) in onLib else
                   "beam holders on the cartridge tower to their mounts: 1 x M2 each")
            out.append(F_(lbl, "M2", "SHCS", V(px_, py_, z1_), ZN, (z1_ - z0_) + 4.0,
                          [("BeamHolder%s%s" % (key_, end), "clear"), ("Beam%s%s%s" % (kind, key_, end), "pilot",
                                                                         0.0)], note=ntB))
    # ---- cartridge, fixed
    scx, scy = CartSpigotXY(q)
    for zc_ in PC["ClampZ"]:
        out.append(F_("cartridge spine tube clamped on the spigot: 2 x M4 from its -x face", "M4", "SHCS",
                      V(sx0, scy, zc_), XP, PC["ClampL"], [("CartSpine", "clear", 4.5), ("CartSaddleSpigot", "tap",
                                                                                         0.0)],
                      note="reported[wall]: tapped through the spigot into its axial bore by design (#436, PC ClampL)"))
    cr_, cd_ = PC["AxialCbore"]
    zh_ = PC["SaddleZ1"] + PC["SpigotH"] - cd_
    out.append(F_("cartridge spigot and saddle to the base bar: 1 x M5 axial, tapped into the bar", "M5", "SHCS",
                  V(scx, scy, zh_), ZN, PC["AxialL"], [("CartSaddleSpigot", "cbore", (cr_, cd_ + 1.0)),
                                                        ("CartSaddle", "clear"), ("BaseBarCD", "tap", 1.0)],
                  note="reported[wall]: the spigot's clamp screws are tapped through into this bore by design "
                       "(#436); its counterbore (r 4.5) also stands 0.43 from the rail grooves' floors (#443), as on "
                       "main"))
    for zh in PC["HeadScrewZ"]:
        out.append(F_("cartridge idler head tongue in the spine's slot: 2 x M4 flat head across the bore", "M4", "FHCS",
                      V(PC["HeadX"][1], q["yL"], zh), XN, PC["HeadX"][1] - sx0 - 0.8,
                      [("IdlerHeadCD", "csk", 2 * PC["ScrewM4Clear"]), ("CartSpine", "tap", 0.0)]))
    # ADDED (#427): the cartridge idler axles, M5 tapped through the idler head and the bottom block. Kind "axle": no
    # head to seat and no BoM screw (each axle is its own BoM line, AxleM5); listed so each part's notes and template
    # show the tapped hole
    for yi_ in (q["IdlerY"]["D"], q["IdlerY"]["C"]):
        out.append(F_(AxleLabel, "M5", "axle", V(PC["HeadX"][0], yi_, PC["IdlerZ"]), XP, PC["HeadX"][1] - PC["HeadX"][0],
                      [("IdlerHeadCD", "tap", 1.0)]))
    out.append(F_(AxleLabel, "M5", "axle", V(PC["BotBlockX"][0], PC["BotIdlerY"], P["ShaftZ"]), XP,
                  PC["BotBlockX"][1] - PC["BotBlockX"][0], [("IdlerBlockCDBot", "tap", 1.0)]))
    sy_, szs_ = PC["BlockScrewYZ"]
    bb0 = PC["BotBlockX"][0]
    for zh in szs_:
        out.append(F_("cartridge bottom idler block to its angle: 2 x M4 over sleeves in the angle's slot, tapped in the "
                      "block", "M4", "SHCS", V(bb0 - PC["AngleT"] - PC["SleeveFloat"], sy_, zh), XP,
                      PC["AngleT"] + PC["SleeveFloat"] + PC["BotBlockX"][1] - bb0,
                      [("IdlerBlockAngleCD", "slot"), ("IdlerBlockCDBot", "tap", 1.0)]))
    for yh in PC["AngleFootScrewY"]:
        # CHANGED (#497): button heads (were flat heads countersunk in the stock angle by hand)
        out.append(F_("cartridge bottom idler angle to the sole: 2 x M3 button head, tapped in the sole", "M3", "BHCS",
                      V(PC["AngleFootScrewX"], yh, SoleT + PC["AngleT"]), ZN, PC["AngleT"] + SoleT,
                      [("IdlerBlockAngleCD", "clear"), ("CartSolePlate", "tap", 0.5)]))
    # the jack: an M4 cup-point set screw in the base bar
    jx, jy = PC["JackXY"]
    out.append(F_("cartridge bottom idler jack: 1 x M4 cup-point set screw, tapped in the base bar", "M4", "set",
                  V(jx, jy, q["BaseTop"]), ZN, PC["JackL"], [("BaseBarCD", "tap", 0.0)],
                  note="reported[wall]: #430's jack hole (PC JackXY), its wall to the bar's edge as #430 drew it"))
    # PE lead on the spine's -x face (#416: tapped M5)
    out.append(F_("PE lead: cartridge spine (tapped M5)", "M5", "SHCS", V(sx0 - 1.0, q["yL"], PC["PeZ"]), XP,
                  1.0 + PC["SpineWall"] + 1.0, [("PeLugCD", "bought"), ("CartSpine", "tap", 0.0)]))
    # posts: base bar to posts (2 x M4 each, tapped in the post's top) and posts to the sole (1 x M5 flat head from
    # below, tapped in its bottom; SI.SoleHoles M5csk)
    for n, (pya, pyb) in enumerate(PC["BasePostY"]):
        yc = (pya + pyb) / 2
        for ys_ in FX["BasePostScrewY"][n]:
            # CHANGED (#497, storage lead): DIN 7984 low heads (k 2.8), 1.2 more room to carriage C and D at their lowest
            out.append(F_("cartridge base bar to posts: 2 x M4 each", "M4", "low",
                          V(FX["BasePostScrewX"], ys_, q["BaseTop"]), ZN, FX["BasePostScrewL"],
                          [("BaseBarCD", "clear"), ("BasePostCD%d" % (n + 1), "tap")]))
    # CHANGED (#497, storage lead's ruling (d)): one M5 from the bar's top through the bar and the post, tapped in the
    # sole by SendCutSend (was an M5 flat head from below, countersunk in the sole's bench face)
    for x_, y_, kind in SI.SoleHoles["Cartridge"]:
        if kind == "M5tap" and abs(x_ - FX["PostScrewX"]) < 1e-6:
            nm = "BasePostCD1" if y_ < 150 else "BasePostCD2"
            out.append(F_(PostLabel, "M5", "SHCS", V(x_, y_, q["BaseTop"] + FX["PostWasherT"]), ZN, FX["PostScrewL"],
                          [("BaseBarCD", "clear"), (nm, "clear"), ("CartSolePlate", "tap", 0.0)]))
    # MGN7 rails: into the spine's y walls (tapped through, the tips in the spigot's groove) and the saddle's y faces
    zr0 = q["BaseTop"]
    for k in "CD":
        f_, sg = q["Face"][k], q["Sgn"][k]
        for i in range(FX["Mgn7N"]):
            z = zr0 + FX["Mgn7E"] + i * FX["Mgn7Pitch"]
            inSaddle = z < PC["SaddleZ1"]
            out.append(F_("MGN7 rails to the spine and saddle: M2 at a 15 pitch, transfer-drilled from the cut rail",
                          "M2", "SHCS", V(PC["RailX"], f_ + sg * (PC["RailHR"] - FX["Mgn7Cb"]), z), V(0, -sg, 0),
                          FX["Mgn7L"], [("Rail" + k, "bought"),
                                        ("CartSaddle" if inSaddle else "CartSpine", "tap",
                                         (1.0 if inSaddle else 0.0))]))
    # ---- mounts (#442): straps to the soles and the bars, the bar end brackets (#498)
    H = SI.StorageBars["H"]
    for jn, bar, (bx0, bx1, by0, by1), tx, screws in SI.SoleJoints:
        nmS = "Strap" + jn
        for n_, (sx_, sy2) in enumerate(screws):
            sole = "LibBasePlate" if SI.SoleOf(sx_, sy2) == "Library" else "CartSolePlate"
            lbl = ("library sole to the bars: 4 straps, 1 x M5 from above through each, tapped in the sole"
                   if sole == "LibBasePlate" else
                   "cartridge sole to bar M: 2 straps, 1 x M5 from above through each, tapped in the sole")
            out.append(F_(lbl, "M5", "SHCS", V(sx_, sy2, SI.StrapZ0 + SI.StrapT), ZN, SI.StrapT + SI.SpacerL + SoleT,
                          [(nmS, "clear"), ("Spacer%s%d" % (jn, n_ + 1), "bought"), (sole, "tap", 1.0)]))
        out.append(F_("straps to the bars: 1 x M5 into a T-nut in the bar's top slot each", "M5", "SHCS",
                      V(tx, (by0 + by1) / 2, SI.StrapZ0 + SI.StrapT), ZN, SI.StrapT + SI.StrapShimNom + 4.0,
                      [(nmS, "slot"), ("Bar" + bar, "bought")]))
    a_ = SI.EndBracket
    for k_, (bx0, bx1) in SI.StorageBars["X"].items():
        s_ = a_["Side"][k_]
        xf = bx1 if s_ > 0 else bx0
        for end, ym, sy in (("F", 0.0, 1), ("B", SI.MemberGap, -1)):
            nmA = "BarBracket%s%s" % (k_, end)
            yh = ym + sy * a_["HoleFromCorner"]
            out.append(F_("bar ends to the lower members: a cast corner bracket each end, 1 x M5 and a T-nut in each leg",
                          "M5", "SHCS", V(xf + s_ * a_["T"], yh, SI.StorageBars["SlotZ"]), V(-s_, 0, 0), a_["T"] + 4.0,
                          [(nmA, "bought"), ("Bar" + k_, "bought")]))
            out.append(F_("bar ends to the lower members: a cast corner bracket each end, 1 x M5 and a T-nut in each leg", "M5",
                          "SHCS", V(xf + s_ * a_["HoleFromCorner"], ym + sy * a_["T"], SI.StorageBars["SlotZ"]),
                          V(0, -sy, 0), a_["T"] + 4.0, [(nmA, "bought"), ("LowerMember" + end, "bought")]))
    return out


def MovingFasteners(g, pads):
    """ADDED (#427): the screws of the carriages at pad tops 'pads' (see Fasteners)."""
    out = []
    fd = FastData
    q = CartGeom(g)
    # ---- library carriages
    for key in [k for k in ("A", "B") if k in pads]:
        pad = pads[key]
        c = LibCarriageY(key)
        s = c["sign"]
        pl = "CarriagePlate" + key
        for n_, (sx_, sz_) in enumerate(BlockScrews(pad)):
            # plate A's +x column (x 92) flat heads, flush with the plate's outer face: at the lowest pads the library
            # worm housing (x >= 77) stands 2.1 in front of plate A (#440), under a socket head's 3.0; the -x column
            # (x 72, under #440's arm notch) and plate B socket heads (a countersink there would break the plate's edge)
            # CHANGED (#497): plate A is steel, which SendCutSend does not countersink: ISO 7380 button heads there
            # (k 1.65, at least HeadGap from the worm housing over the travel, HeadSweep)
            fl = key == "A" and sx_ > LA["RailX"]
            out.append(F_("library blocks: 4 x M3 per MGN12H into the plate", "M3", "BHCS" if fl else "SHCS",
                          V(sx_, c["plateOut"], sz_), V(0, -s, 0), LA["PlateT"] + 4.0,
                          [(pl, "clear"), ("Block%s%d" % (key, n_ // 4 + 1), "bought")], key))
        # belt clamp plate and rack to the tab (#439): through the plate and the rack, tapped through the tab
        zc = pad - ClampDrop(key)
        cb = ClampPlateBox(g, key, zc).BoundBox
        tx0, tx1 = LibTabX(g, key)
        # CHANGED (#497): tab A: into a DIN 562 square nut in a window through the tab, the nut against the rack's
        # back; tab B (printed): thread-forming into a printed pilot in the pocket's floor, the tip HoleWallPrint inside
        # its back face
        rb_ = RackBox(g, key, zc).BoundBox
        for dz in LA["ClampScrewZ"]:
            if key == "A":
                p0, d_ = V(cb.XMin, LA["ClampScrewY"], zc + dz), XP
                seat_ = rb_.XMax - cb.XMin + LA["TabALayers"][0]
                L_, st_ = SqNutScrewL("M3", seat_), ("CarriageTabA2", "sqnut", seat_)
            else:
                p0, d_ = V(cb.XMax, LA["ClampScrewY"], zc + dz), XN
                L_ = max(x for x in ScrewLengths if x <= cb.XMax - tx0 - HoleWallPrint + 1e-9)
                st_ = ("CarriageTab" + key, "pilot", 0.0)
            out.append(F_(ClampLabel, "M3", "SHCS", p0, d_, L_,
                          [("CarriageTabClamp" + key, "clear"), ("CarriageTabRack" + key, "clear")] +
                          ([("CarriageTabA", "clear")] if key == "A" else []) + [st_], key))
        # tab to its carriage plate (#439): along y from the plate's outer face, edge-tapped in the tab's end
        txm = (tx0 + tx1) / 2
        thick = LA["PlateT"] + (LA["BiasY1"] - c["plateIn"] if key == "A" else 0.0)
        for i in range(LA["TabScrewN"]):
            dz = (i - (LA["TabScrewN"] - 1) / 2.0) * LA["TabScrewPitch"]
            # CHANGED (#497): tab A: into DIN 562 square nuts in T-slots in its end (the middle one deeper,
            # TabNutInMid), button heads on plate A (steel: no SendCutSend countersink); tab B (printed): thread-forming
            # into printed pilots TabBPilotIn deep on an axis TabBPilotX from its back face, socket heads on plate B
            if key == "A":
                seat_ = thick + (LA["TabNutInMid"] if abs(dz) < 1e-6 else LA["TabNutIn"])
                stack = [(pl, "clear"), ("BiasBarA", "clear"), ("BiasBarA2", "clear"),
                         ("CarriageTabA", "sqnut", seat_), ("CarriageTabA2", "sqnut", seat_)]
                out.append(F_(TabLabel, "M3", "BHCS", V(txm, c["plateOut"], zc + dz), V(0, -s, 0),
                              SqNutScrewL("M3", seat_, BhcsLengths), stack, key))
            else:
                stack = [(pl, "clear"), ("CarriageTab" + key, "pilot", 0.5)]
                out.append(F_(TabLabel, "M3", "SHCS", V(tx0 + LA["TabBPilotX"], c["plateOut"], zc + dz), V(0, -s, 0),
                              thick + LA["TabBPilotIn"], stack, key))
        # root block to the plate ear (2 x M4) and the arm to the root block (2 x M3 flat head), #440
        box, screws, pins, armBot = ArmRoot(key, pad)
        bx0, bx1, by0, by1 = box[:4]
        yFree = by1 if s > 0 else by0
        for sx_, sz_ in screws:
            out.append(F_("library pad arm root block to plate ear: 2 x M4 socket head, 8 apart in z", "M4", "SHCS",
                          V(sx_, yFree, sz_), V(0, -s, 0), LA["RootScrewL"][0],
                          [("ArmRoot" + key, "clear"), (pl, "tap", 0.5)], key))
        for py_, pz_ in pins:
            # CHANGED (#473): the arm's tapped hole went through it; now a clearance hole and a nut on its +x face
            seat = LA["RootBlockX"] + LA["ArmX"][1] - LA["ArmX"][0]
            # CHANGED (#497): button heads (were flat heads countersunk in the stock block by hand)
            out.append(F_("library pad arm to root block: 2 x M3 button head, 8.5 apart in y", "M3", "BHCS",
                          V(bx0, py_, pz_), XP, NutScrewL("M3", seat, PadArmNut),
                          [("ArmRoot" + key, "clear"), ("PadArm" + key, "nut", seat)], key))
        # pad disc to arm, ring to disc
        cx, cy = g["Col"][key]
        padT = LA["PadDiscT"][key] + LA["PadRingT"][key]
        dTop = pad - LA["PadRingT"][key]
        axm = sum(LA["ArmX"]) / 2
        towardPlate = 1.0 if (c["plateOut"] - cy) > 0 else -1.0
        # CHANGED (#497): into DIN 562 square nuts in windows in the arm's top edge (DiscNutIn under it). Disc B (6061)
        # takes DIN 7991 flat heads in SendCutSend countersinks; disc A (steel) is two layers, the socket heads in the
        # upper layer's windows on the lower layer
        armTop = pad - padT
        for i, dy in enumerate(FX["DiscScrewDy"]):
            yy = cy + towardPlate * dy
            lt_ = LA["PadDiscLayerT"][key]
            p0z = armTop + lt_
            seat_ = lt_ + FX["DiscNutIn"]
            out.append(F_("library pad disc to arm: 2 x M3 socket head in the upper layer's windows, into square nuts in "
                          "the arm's top edge", "M3", "SHCS", V(axm, yy, p0z), ZN, SqNutScrewL("M3", seat_),
                          [("PadDisc%s2" % key, "headwin", (LA["PadHeadWin"], lt_ + 1.0)),
                           ("PadDisc" + key, "clear"), ("PadArm" + key, "sqnut", seat_)], key))
        for a_deg in FX["RingScrewDeg"]:
            rx = cx + FX["RingScrewR"] * math.cos(math.radians(a_deg))
            ry = cy + FX["RingScrewR"] * math.sin(math.radians(a_deg))
            # CHANGED (#497): both rings from under the disc's two layers, tapped in the ring (SendCutSend)
            out.append(F_(RingLabel, "M3", "SHCS", V(rx, ry, armTop), ZP, FX["RingScrewL"][key],
                          [("PadDisc" + key, "clear"), ("PadDisc%s2" % key, "clear"),
                           ("PadRing" + key, "tap", LA["PadRingT"][key])], key))      # tapped through by SendCutSend
        if key == "A":
            # CHANGED (#497): 4 x M3 button head (was M4 flat head) through plate A and the inner layer, tapped in the
            # outer layer (SendCutSend), so they clamp both layers; the tips stay inside it
            for xb_, dr in FX["BiasScrews"]:
                if True:
                    out.append(F_("library bias bar to carriage plate A: 4 x M3 button head through the inner layer, "
                                  "tapped in the outer", "M3", "BHCS", V(xb_, c["plateOut"], pad - dr), YP,
                                  FX["BiasScrewL"],
                                  [(pl, "clear"), ("BiasBarA", "clear"), ("BiasBarA2", "tap", 1.0)], key))
    # ---- cartridge carriages
    for key in [k for k in ("C", "D") if k in pads]:
        pad = pads[key]
        zc = pad - ClampDrop(key)
        yo, sg = q["PlateOut"][key], q["Sgn"][key]
        for n_, zb in enumerate(BlockZ(zc)):
            for side, xs_ in zip("NP", BlkColumns()):     # CHANGED (#460): both columns
                for dz in (-PC["BlkC"] / 2, PC["BlkC"] / 2):
                    st_, sl_ = ColSeat(side)
                    # ADDED (#460 review): the +x hole enters the plate at its pocket's floor 0.70 from the pocket's
                    # closed end, a ledge on the floor and not a wall; under the floor its wall to the belt groove is
                    # the 1.70 TensionChecks prints
                    nt_ = ("reported[wall]: the +x hole meets its pocket's floor 0.70 from the pocket's closed end (a "
                           "ledge, not a wall); under the floor its wall to the belt groove is 1.70 (#460)"
                           if side == "P" else "")
                    out.append(F_("MGN7H blocks into the carriage plates: 4 x M2 per block", "M2",
                                  "SHCS", V(xs_, ColFace(q, key, side) - sg * st_, zb + dz),
                                  V(0, -sg, 0), sl_,
                                  [("BlkClamp%s%d%s" % (key, n_ + 1, side), "slot"), ("Carriage" + key, "clear"),
                                   ("Block%s%d" % (key, n_ + 1), "bought")], key, note=nt_))
        cx, cy = g["Col"][key]
        th = q["Theta"][key]
        wv = q["Web"][key]
        # CHANGED (#497, storage lead's ruling (c)): socket heads in the upper layer's windows, through the lower
        # layer into the web's tap; on D through all four layers (the riser's and the pad's); each upper held to its
        # lower from below (PC PadHoldP, PadHoldQ)
        lt0, lt1 = PC["PadLayerT"]
        win, fc = LA["PadHeadWin"], PC["PadFineClear"]
        for s_ in FX["PadScrewS"]:
            s2 = min(s_, wv["sT"] - 4.0)
            xy = (cx + s2 * math.cos(th), cy + s2 * math.sin(th))
            if key == "D":
                f_ = F_(PadLabel, "M3", "low", V(xy[0], xy[1], pad + lt0), ZN, MG["RiserScrewL"],
                        [("PadRiserD", "headwin", (win, lt1 + 1.0)), ("PadRiserDL", "clear", fc), ("PadD", "clear", win),
                         ("PadDL", "clear", fc), ("CarriageD", "tap", RiserPast() + 2.0)], key,
                        note="M3 x %.0f through the D riser (#475, #497)" % MG["RiserScrewL"])
                # ADDED (#475; reviewer's delta 2026-12-09): the web's tap and drill are main's (FX PadScrewTap deep
                # and a 2.0 drill point past it), so 15-45 is main's part: the screw ends RiserPast short of the thread
                f_.ThreadExtra = RiserPast()
                out.append(f_)
                continue
            L_ = max(x_ for x_ in ScrewLengths if x_ <= lt0 + FX["PadScrewTap"] + 1e-9)
            out.append(F_(PadLabel, "M3", "low", V(xy[0], xy[1], pad - PC["PadT"] + lt0), ZN, L_,
                          [("Pad" + key, "headwin", (win, lt1 + 1.0)), ("Pad%sL" % key, "clear", fc),
                           ("Carriage" + key, "tap")], key))
        for a_, r_ in PC["PadHoldP"]:
            ang = th + math.radians(a_)
            out.append(F_(PadHoldLabel, "M3", "SHCS", V(cx + r_ * math.cos(ang), cy + r_ * math.sin(ang), pad - PC["PadT"]),
                          ZP, PC["PadHoldL"], [("Pad%sL" % key, "clear", fc), ("Pad" + key, "tap", lt1)], key))
        if key == "D":
            for a_, r_ in PC["PadHoldQ"]:
                ang = th + math.radians(a_)
                out.append(F_(PadHoldLabel, "M3", "SHCS", V(cx + r_ * math.cos(ang), cy + r_ * math.sin(ang), pad), ZP,
                              PC["PadHoldL"], [("PadD", "headwin", (win, lt1 + 1.0)), ("PadRiserDL", "clear", fc),
                                               ("PadRiserD", "tap", lt1)], key))
    return out


def HoleRadius(f, op, extra, it=None):
    """The radius a stack entry's hole has in its part (the countersink and counterbore at their clearance)."""
    fd = FastData[f.Size]
    if op == "clear":
        return ClearDia(f, extra, it) / 2
    if op == "nut":          # ADDED (#473)
        return ClearDia(f, None, it) / 2
    if op == "sqnut":        # ADDED (#497): the slot's half width; a window across the sheet: its half width
        return SqNutSlot[f.Size] / 2 if it is None or SqNutFrame(f, it)[2] else SqNutWin[f.Size][0] / 2
    if op == "headwin":      # ADDED (#497)
        return extra[0] / 2
    if op == "csk":
        return (extra or fd["Clear"]) / 2
    if op in ("cbore", "slot"):
        return fd["Clear"] / 2
    if op == "tap":
        return fd["Tap"] / 2
    if op == "pilot":
        return fd["Pilot"] / 2
    return None


def HoleExt(f, op, extra):
    """How far past the screw's tip a stack entry's hole runs (the drill point of a tapped or pilot hole)."""
    if op in ("tap", "pilot"):
        return extra if extra is not None else 0.5 * float(f.Size[1:]) + 0.5
    return 0.01


def _Parallel(a, b):
    return abs(abs(a.normalize().dot(b.normalize())) - 1.0) < 1e-6


def HoleWall(f, op, extra, sh, it=None):
    """The least wall from a stack entry's hole to the rest of its part: the distance from the hole (a cylinder of its
    radius from p0 to its end) to every face of the part but the hole's own (a cylinder or cone on the same axis) and
    the faces across the axis (its entry, exit or floor). A face of another hole that the hole meets reads 0 (a
    breakout). Faces farther than 6 from the hole's bounding box are skipped."""
    if op == "sqnut":         # ADDED (#497): SqNutWeb
        return SqNutWebOf(f, extra, sh, it)
    r = HoleRadius(f, op, extra, it)
    s1 = f.L + HoleExt(f, op, extra)
    tool = _Ax(f.P0, f.D, r, 0.0, s1) if op != "headwin" else _Ax(f.P0, f.D, r, -extra[1], 0.0)     # CHANGED (#497)
    if op == "csk":           # the countersink's mouth: its full radius over its depth
        rk = CskMouth(f.Size) / 2
        tool = tool.fuse(_Ax(f.P0, f.D, rk, 0.0, max(0.05, rk - r - 0.05)))
    elif op == "cbore":
        tool = tool.fuse(_Ax(f.P0, f.D, extra[0], -(extra[1] - 1.0), 0.0))
    bb = tool.BoundBox
    bb.enlarge(6.0)
    best = (99.0, "")
    for fc in sh.Faces:
        if not bb.intersect(fc.BoundBox):
            continue
        su = fc.Surface
        nm_ = su.__class__.__name__
        if nm_ == "Plane" and _Parallel(su.Axis, f.D):
            continue                    # a face across the axis: the hole's entry, exit or floor
        if nm_ in ("Cylinder", "Cone"):
            a_, c_ = su.Axis, (su.Center if nm_ == "Cylinder" else su.Apex)
            off = (c_ - f.P0) - f.D * (c_ - f.P0).dot(f.D)
            if _Parallel(a_, f.D) and off.Length < 0.05:
                continue
        d_ = tool.distToShape(fc)[0]
        if d_ < best[0]:
            best = (d_, nm_)
    return best


def SqNutWebOf(f, seat, sh, it):
    """ADDED (#497): the least web from a square nut joint's cut (its window and slot) to every other face of the
    part: the cut is filled back, and the faces of the filled part across the screw (its entry) and the sheet's two
    faces are skipped; another window, a hole, a pocket or the outline counts. Returns (web, face kind)."""
    n, w, edge = SqNutFrame(f, it)
    b_ = sh.BoundBox
    probe = SqNutCut(f, seat, it).common(Part.makeBox(b_.XLength, b_.YLength, b_.ZLength, V(b_.XMin, b_.YMin, b_.ZMin)))
    full = sh.fuse(probe).removeSplitter()
    bb = probe.BoundBox
    bb.enlarge(6.0)
    best = (99.0, "")
    for fc in full.Faces:
        if not bb.intersect(fc.BoundBox):
            continue
        su = fc.Surface
        nm_ = su.__class__.__name__
        if nm_ == "Plane" and (_Parallel(su.Axis, f.D) or _Parallel(su.Axis, n)):
            continue
        d_ = probe.distToShape(fc)[0]
        if d_ < best[0]:
            best = (d_, nm_)
    return best


def IsEdgeTap(f, it):
    """A tapped hole in a plate's edge: the part's thinnest box side is at most 12.7 and the axis runs across it."""
    bb = it.Shape.BoundBox
    dims = [(bb.XLength, XP), (bb.YLength, YP), (bb.ZLength, ZP)]
    dims.sort(key=lambda d: d[0])
    (t, n), (t2, n2) = dims[0], dims[1]
    return t <= 12.7 and t2 >= 3.0 * t and abs(f.D.dot(n)) < 1e-6


# BoM fastener rows that the fastener table leaves out on purpose, with the reason (printed in the Holes section)
HoleExempt = {}     # CHANGED (#458): the StorageTie's end joints are designed (TieJoint); nothing is left out


def HoleChecks(g, fixed, refs):
    """ADDED (#427): every screw of the fastener table (Fasteners) against every part it joins, at the snapshot (both
    towers at t 0): the hole is in the part's material (a ring 0.05..0.6 outside it holds metal over at least 1 mm of
    length) and open (a core of 0.7 r holds none); its wall (HoleWall, a countersink or counterbore at its head radius)
    and a blind hole's floor meet the rule for the part; the head's seat clears every other part; and every Joints()
    row has screws in the table (BomFasteners checks the counts). A screw's note reported[kind] excuses only that kind
    of failure (open, material, wall, head), printed apart."""
    out, bad = ["Holes (ADDED #427): every screw of the fastener table against every part it joins (snapshot: both "
                "towers at t 0)"], 0
    pads = dict(Pads(g, "lib", 0.0))
    pads.update(Pads(g, "cart", 0.0))
    mv = Moving(g, "lib", 0.0)[0] + Moving(g, "cart", 0.0)[0]
    allItems = list(fixed) + list(refs) + mv
    byName = {it.Name: it for it in allItems}
    fasts = Fasteners(g, pads)
    fails, walls, heads, reported = [], [], [], []
    nEntries = 0
    for f in fasts:
        nf, nh = len(fails), len(heads)
        kinds = re.match(r"^reported\[([a-z,]+)\]", f.Note)
        kinds = set(kinds.group(1).split(",")) if kinds else set()
        tagged = []          # (kind, text) of this screw's failures
        for nm, op, extra in f.Stack:
            if op == "bought":
                continue
            it = byName.get(nm)
            if it is None:
                fails.append("%s: no part %s" % (f.Label[:40], nm))
                continue
            nEntries += 1
            r = HoleRadius(f, op, extra, it)
            s1 = f.L + HoleExt(f, op, extra)
            sh = it.Shape
            # CHANGED (#497): a head window lies behind p0 (extra[1] deep), so its core and ring are probed there
            sa_, sb_ = (-extra[1], 0.0) if op == "headwin" else (-1.0, s1)
            core = _Ax(f.P0, f.D, 0.7 * r, sa_, sb_).common(sh).Volume
            if core > 0.02:
                tagged.append(("open", "%s in %s: hole not open (%.2f mm^3 of material in its core) at %s" % (
                    f.Size, nm, core, "(%.2f, %.2f, %.2f)" % (f.P0.x, f.P0.y, f.P0.z))))
            if op != "slot":
                ring = _Ax(f.P0, f.D, r + 0.6, sa_, sb_).cut(_Ax(f.P0, f.D, r + 0.05, sa_, sb_))
                vm = ring.common(sh).Volume
                need = math.pi * ((r + 0.6) ** 2 - (r + 0.05) ** 2) * 1.0
                # ADDED (#497): a layer of a nut joint that holds only the nut's window (tab A's front lip: the screw
                # runs in the back layer, the nut spans both) is in its material if the window is
                winOnly = op == "sqnut" and vm < 1e-3 and SqNutCut(f, extra, it, 0.6).common(sh).Volume > 1.0
                if vm < need * 0.999 and not winOnly:
                    tagged.append(("material", "%s in %s: hole not in the part's material (%.2f of %.2f mm^3) at %s" % (
                        f.Size, nm, vm, need, "(%.2f, %.2f, %.2f)" % (f.P0.x, f.P0.y, f.P0.z))))
                wl, wk = HoleWall(f, op, extra, sh, it)
                rule = SqNutWeb if op in ("sqnut", "headwin") else (HoleWallPrint if it.Role == "printed" else (
                    LA["EdgeWallMin"] if op == "tap" and IsEdgeTap(f, it) else HoleWallMetal))     # CHANGED (#497)
                walls.append((wl, rule, nm, f))
                if wl < rule - 1e-6:
                    tagged.append(("wall", "%s %s in %s: wall %.2f to a %s face, under the %.2f rule, at %s" % (
                        f.Size, op, nm, wl, wk, rule, "(%.2f, %.2f, %.2f)" % (f.P0.x, f.P0.y, f.P0.z))))
                # a blind hole's floor: the material past its end along the axis, if any, at least the rule
                if op in ("tap", "pilot"):
                    pr_ = _Ax(f.P0, f.D, min(0.3, r), s1, s1 + 40.0).common(sh)
                    if pr_.Volume > 1e-4:
                        sol = sorted(pr_.Solids, key=lambda x_: (x_.CenterOfMass - f.P0).dot(f.D))[0]
                        bb_ = sol.BoundBox
                        ss_ = [(V(a_, b_, c_) - f.P0).dot(f.D) for a_ in (bb_.XMin, bb_.XMax)
                               for b_ in (bb_.YMin, bb_.YMax) for c_ in (bb_.ZMin, bb_.ZMax)]
                        if min(ss_) <= s1 + 0.01 and max(ss_) - s1 < rule - 1e-6:
                            tagged.append(("wall", "%s %s in %s: floor %.2f past the drill's end, under the %.2f rule, "
                                                   "at %s" % (f.Size, op, nm, max(ss_) - s1, rule,
                                                              "(%.2f, %.2f, %.2f)" % (f.P0.x, f.P0.y, f.P0.z))))
        # the head: a socket, button or low head stands on p0, behind the joint
        kind = {"SHCS": "Shcs", "BHCS": "Bhcs", "low": "Low"}.get(f.Kind)
        if kind:
            dk, k = FastData[f.Size][kind]
            head = _Ax(f.P0, f.D, dk / 2, -k, -0.02)
            own = set(s[0] for s in f.Stack)
            for o in allItems:
                if o.Name in own or o.Role in ("belt", "zone") or not Near(head, o.Shape, 0.5):
                    continue
                v_ = Overlap(head, o.Shape)
                if v_ > 0.01:
                    tagged.append(("head", "%s head at (%.1f, %.1f, %.1f) in %s (%.2f mm^3)" % (
                        f.Size, f.P0.x, f.P0.y, f.P0.z, o.Name, v_)))
        # a note excuses only the kinds it names (reported[wall], [material], [head], [open]); the rest fail
        exc = [t for k, t in tagged if k in kinds]
        for k, t in tagged:
            if k not in kinds:
                (heads if k == "head" else fails).append(t)
        if exc:
            reported.append("%s: %s; %s" % (f.Label, "; ".join(exc), f.Note))
    # every Joints() row has screws in the table (the counts: BomFasteners)
    byLabel = {}
    for f in fasts:
        byLabel.setdefault(f.Label, []).append(f)
    jmiss = []
    for lbl, sz in JointLabels:
        if lbl not in byLabel and lbl not in HoleExempt:
            jmiss.append(lbl)
    bad += len(fails) + len(heads) + len(jmiss)
    out.append("  %d fasteners (screws and the idler axles) in %d joints, %d holes in parts checked (bought parts with "
               "their own threads not counted)" %
               (len(fasts), len(byLabel), nEntries))
    for lbl in sorted(byLabel):
        fs_ = byLabel[lbl]
        out.append("    %3d x %s  %s" % (len(fs_), fs_[0].Size, lbl))
    out.append("  every hole in its part's material and open: %s" % ("ok" if not fails else "FAILED"))
    for x in fails:
        out.append("    " + x + "  FAILED")
    wmin = sorted([w_ for w_ in walls if not w_[3].Note.startswith("reported")], key=lambda w_: w_[0] - w_[1])[:8]
    out.append("  least walls (hole edge to the part's other faces, against its rule: printed %.1f, edge-tapped plate "
               "%.2f, other %.1f; the reported screws below left out):" % (HoleWallPrint, LA["EdgeWallMin"],
                                                                          HoleWallMetal))
    for wl, rule, nm, f in wmin:
        out.append("    %-24s %s %-5s %.2f (>= %.2f) at (%.1f, %.1f, %.1f)  %s" % (
            nm, f.Size, [s[1] for s in f.Stack if s[0] == nm][0], wl, rule, f.P0.x, f.P0.y, f.P0.z,
            "ok" if wl >= rule - 1e-6 else ("reported (below)" if f.Note.startswith("reported") else "FAILED")))
    out.append("  heads seated clear of every other part: %s" % ("ok" if not heads else "FAILED"))
    for x in heads:
        out.append("    " + x + "  FAILED")
    out.append("  every Joints() row has its screws in the table: %s" % (
        "ok" if not jmiss else "FAILED: " + "; ".join(jmiss)))
    for x in reported:
        out.append("  reported, not failed: " + x)
    for lbl, why in sorted(HoleExempt.items()):
        out.append("  left out on purpose: %s (%s)" % (lbl, why))
    out.append("")
    return out, bad


# ADDED (#497): heads under MinGap over the travel in joints #497 does not change (HeadSweep reports them)
HeadSweepKnown = {
    "MGN7 rails to the spine and saddle: M2 at a 15 pitch, transfer-drilled from the cut rail":
        "the rail screws' heads sit in the rail's counterbores (HIWIN MGN7), 0.60 under the blocks that ride over the "
        "rail (#481's joint, first swept by #497; the HIWIN geometry, not a clearance the model can change)",
}


# ADDED (#497, the storage lead's flat-head rules 2 and 3): the torque each remaining flat head is set to (ASSUMED: no
# torque was set for them; at most these), and each material's bearing allowable under a head, MPa (storage lead)
FlatTorque = {"M3": 0.6, "M4": 1.0, "M5": 2.0}
FlatBearing = (("MIC-6", 69.0), ("6061", 184.0), ("mild_steel", 167.0), ("1018", 167.0), ("A36", 167.0),
               ("PET", 15.0))


def FlatHeadChecks(g, fixed, refs):
    """ADDED (#497, storage lead's rules 2 and 3): every flat head left in the towers: the land under its countersink's
    cone (at least 0.5), the cone's contact with the head (the countersink's cone depth over the head's, at least 50 %),
    and its bearing at the highest preload (FlatTorque at K 0.15) on the cone's projected ring, at most the part's
    allowable (FlatBearing). Rule 1 (no SendCutSend countersink in a flush-critical face) is met by design: the soles'
    and pads' joints are reversed or layered (#497), and the list prints where each flat head sits."""
    out, bad = ["Flat heads (ADDED #497, the storage lead's rules 2 and 3): land under the cone >= 0.5, cone contact >= "
                "50 %%, bearing at the highest preload (K %.2f) within the part's allowable" % Mat["TorqueK"][0]], 0
    mv = Moving(g, "lib", 0.0)
    mc = Moving(g, "cart", 0.0)
    pads = dict(mv[1])
    pads.update(mc[1])
    items = {it.Name: it for it in list(fixed) + list(refs) + mv[0] + mc[0]}
    fasts = FixedFasteners(g) + MagazineFasteners(g) + MovingFasteners(g, pads)
    seen = set()
    for f in fasts:
        if f.Kind != "FHCS":
            continue
        for nm, op, extra in f.Stack:
            if op != "csk" or nm not in items:
                continue
            it = items[nm]
            key_ = (f.Label, it.PartKey)
            if key_ in seen:
                continue
            seen.add(key_)
            fd = FastData[f.Size]
            dk, k = SI.ScrewSizes[f.Size]["HeadD"], SI.ScrewSizes[f.Size]["HeadK"]
            d = float(f.Size[1:])
            cl = (extra or fd["Clear"])
            cone = (dk - cl) / 2.0
            headCone = (dk - d) / 2.0
            ax = _Ax(f.P0, f.D, dk / 2.0 + 1.0, -20.0, 40.0).cut(_Ax(f.P0, f.D, dk / 2.0 + 0.2, -20.0, 40.0)).common(
                it.Shape)
            bb = ax.BoundBox
            ss = [(V(x_, y_, z_) - f.P0).dot(f.D) for x_ in (bb.XMin, bb.XMax) for y_ in (bb.YMin, bb.YMax)
                  for z_ in (bb.ZMin, bb.ZMax)]
            thick = max(ss) - min(ss) if ax.Volume > 1e-6 else 0.0
            land = thick - cone
            contact = cone / headCone
            name = PartFiles.get(it.PartKey, it.Name)
            allow = next((a_ for tag, a_ in FlatBearing if tag in name), 167.0)
            pre = (1 + Mat["ScaleTol"]) * FlatTorque[f.Size] * 1000.0 / (Mat["TorqueK"][0] * d)
            area = math.pi / 4.0 * (dk ** 2 - cl ** 2)
            sb = pre / area
            ok = land >= 0.5 - 1e-9 and contact >= 0.5 - 1e-9 and sb <= allow + 1e-9
            bad += 0 if ok else 1
            out.append("  %s in %s: %.2f thick, cone %.2f deep, land %.2f (>= 0.5), contact %.0f %% of the head's %.2f "
                       "cone (>= 50); at %.1f N.m %.0f N on %.1f mm^2: %.1f MPa (<= %.0f) %s" % (
                           f.Label[:70], name.split("_v")[0], thick, cone, land, 100 * contact, headCone,
                           FlatTorque[f.Size], pre, area, sb, allow, "ok" if ok else "FAILED"))
    if len(out) == 1:
        out.append("  none")
    return out, bad


def HeadSweep(g, fixed, refs):
    """ADDED (#497): HoleChecks seats every head at one snapshot; this sweeps them. Every socket, button or low head of
    a carriage's screws at every travel state (both towers, SweepSteps + 1 states, the other tower at both ends)
    against every part but its own joint's and its own carriage's (which move with it and are checked at the
    snapshot), and every such head of a fixed screw against every moving part at every state: at least HeadGap (LA,
    the travel sweep's MinGap, storage lead 2026-12-09). Joints that stood under it before #497 and are not its own
    are listed in HeadSweepKnown with their reason and reported, not failed."""
    out, bad = ["Heads over the travel (ADDED #497): every proud head (socket, button, low) of a moving or fixed screw "
                "against every part that moves past it, %d states per tower, the other tower at both ends, at least "
                "MinGap %.1f" % (P["SweepSteps"] + 1, P["MinGap"])], 0
    kinds = {"SHCS": "Shcs", "BHCS": "Bhcs", "low": "Low"}

    def HeadOf(f):
        dk, k = FastData[f.Size][kinds[f.Kind]]
        return _Ax(f.P0, f.D, dk / 2, -k, -0.02)
    statics = [o for o in list(fixed) + list(refs) if o.Role not in ("belt", "zone")]
    fixedHeads = [(f, HeadOf(f)) for f in FixedFasteners(g) + MagazineFasteners(g) if f.Kind in kinds]
    worst, fails, known = {}, [], []
    for tower, other in (("lib", "cart"), ("cart", "lib")):
        for i in range(P["SweepSteps"] + 1):
            t = i / float(P["SweepSteps"])
            mv, pads = Moving(g, tower, t)
            for to in (0.0, 1.0):
                om, _ = Moving(g, other, to)
                movers = [m for m in mv + om if m.Role not in ("belt", "zone")]
                for f in MovingFasteners(g, pads):
                    if f.Kind not in kinds:
                        continue
                    hd = HeadOf(f)
                    own = set(s_[0] for s_ in f.Stack)
                    for o in statics + [m for m in movers if m.Mover != f.Mover]:
                        if o.Name in own or not Near(hd, o.Shape, LA["HeadGap"] + 3.0):
                            continue
                        d_ = Gap(hd, o.Shape)
                        key = (f.Label[:44], f.Mover, o.Name)
                        if key not in worst or d_ < worst[key][0]:
                            worst[key] = (d_, "%s t %.2f" % (tower, t))
                        if d_ < P["MinGap"] - 1e-6:
                            (known if f.Label in HeadSweepKnown else fails).append(
                                "%s head of '%s' at %s t %.2f / %s %.2f" % (f.Mover, f.Label[:44], tower, t, o.Name, d_))
                for f, hd in fixedHeads:
                    own = set(s_[0] for s_ in f.Stack)
                    for o in movers:
                        if o.Name in own or not Near(hd, o.Shape, LA["HeadGap"] + 3.0):
                            continue
                        d_ = Gap(hd, o.Shape)
                        key = (f.Label[:44], "fixed", o.Name)
                        if key not in worst or d_ < worst[key][0]:
                            worst[key] = (d_, "%s t %.2f" % (tower, t))
                        if d_ < P["MinGap"] - 1e-6:
                            (known if f.Label in HeadSweepKnown else fails).append(
                                "fixed head of '%s' / %s %.2f at %s t %.2f" % (f.Label[:44], o.Name, d_, tower, t))
    fails = sorted(set(fails))
    bad += len(fails)
    out.append("  %s" % ("ok" if not fails else "FAILED: %d" % len(fails)))
    for x in fails[:20]:
        out.append("    " + x)
    for lbl in sorted(set(k_ for k_ in HeadSweepKnown if any(lbl_ in x for x in known for lbl_ in (k_[:44],)))):
        out.append("  reported, not failed (before #497): '%s': %s; least %s" % (
            lbl, HeadSweepKnown[lbl], min((x.split(" / ")[-1] for x in known if lbl[:44] in x), default="-")))
    out.append("  tightest (head of / part, over the travel):")
    for (lbl, who, on), (d_, at) in sorted(worst.items(), key=lambda kv: kv[1][0])[:8]:
        out.append("    %-6s %-46s %-24s %5.2f at %s" % (who, lbl, on, d_, at))
    out.append("")
    return out, bad


def Moving(g, tower, t):
    """CHANGED (v2): the library's moving parts are LibMoving (lane lib-alt), the cartridge tower's CartCarriage and
    CartBelt (lane cart-fixed); v1's Carriage and Belt are gone."""
    if tower == "lib":
        out, pads = LibMoving(g, t)
    else:
        pads = Pads(g, tower, t)
        out = []
        for key, pad in pads.items():
            out += CartCarriage(g, key, pad) + CartBelt(g, key, pad)
    ApplyHoles(out, Fasteners(g, pads, fixed=False))      # ADDED (#427): the carriages' holes
    # CHANGED (#497): the pad layers are two parts each, cut alike: every lower layer (15-46) has the web, P and Q
    # holes, every 15-118 the web windows and the P and Q taps; a layer that has no screw at a place gets its hole
    # here (C's Q; D's lower layer's Q; the riser's P). 15-119 (D's upper) has the web windows, the P taps and the Q
    # screws' head windows
    # (#497) no spare holes: P and Q are mirror images about the web line and D's frame is C's mirrored, so C's pad
    # (P), D's pad (P) and the riser (Q) are each the same two parts turned (the copy check under Part files)
    return out, pads


# ---------------------------------------------------------------------------------------------------- checks
def Near(a, b, gap):
    ba, bb = a.BoundBox, b.BoundBox
    return not (ba.XMax + gap < bb.XMin or bb.XMax + gap < ba.XMin or ba.YMax + gap < bb.YMin or
                bb.YMax + gap < ba.YMin or ba.ZMax + gap < bb.ZMin or bb.ZMax + gap < ba.ZMin)


def Overlap(a, b):
    if not Near(a, b, 0.0):
        return 0.0
    return a.common(b).Volume


def Gap(a, b):
    return a.distToShape(b)[0]


def AllowedStatic(a, b):
    n = {a.Name, b.Name}
    return any(("Worm" in x and "Shaft" not in x) for x in n) and any("Wheel" in x for x in n)


def AllowedContact(m, o):
    """Moving item m may touch o: its own carriage group, the rail its blocks ride, the pulleys its belt wraps.
    CHANGED (v2): v1's LM8UU-on-rod and per-column pulley rules are gone with v1's loops."""
    if o.Mover == m.Mover:
        belt = [x for x in (m, o) if x.Role == "belt"]
        if TowerOf(m.Mover) == "lib":
            # CHANGED (lane lib-alt): only the belt clamp tab may touch the library belt
            return not belt or any(x.Name.startswith("CarriageTab") for x in (m, o))
        return not belt or any(x.Name.startswith("Carriage") for x in (m, o))
    names = {m.Name, o.Name}
    # ADDED (lane lib-alt): the shared belt (mover A) is clamped by carriage B's tab too
    # CHANGED (#439): and carriage B's rack and clamp plate
    if "BeltAB" in names and any(n_.startswith("CarriageTab") for n_ in names):
        return True
    k = m.Mover
    # ADDED (lanes lib-alt and cart-fixed): an MGN block rides its own rail
    if m.Name.startswith("Block" + k) and o.Name == "Rail" + k:
        return True
    if m.Name == "BeltAB" and o.Name in ("PulleyDriveAB", "PulleyIdlerAB"):    # ADDED (lane lib-alt)
        return True
    # CHANGED, new (lane cart-fixed): a run of the shared loop meets the drive pulley, the two idlers and the fixed
    # arcs of the same belt at its tangent points
    if m.Name == "Belt" + k and o.Name in ("PulleyDriveCD", "IdlerPulleyCD1", "IdlerPulleyCD2", "IdlerPulleyCDBot",
                                           "BeltArcsCD"):
        return True
    return False


# ---------------------------------------------------------------------------------------------------- structure
# ADDED (lane lib-alt): v2 brief structural checks S1 (sustained), S2 (stall 110 N), S3 (20 N hand bump) and the printed
# part rules, for the library tower's parts. Beam formulas per member; sections and lengths come from LA and the model.
def Weight(it):
    rho = {"steel": LA["RhoSt"], "cut": LA["RhoAl"], "printed": LA["RhoPetg"], "bought": LA["RhoSt"]}.get(it.Role, 0.0)
    return it.Shape.Volume * rho * 9.81e-3          # N (blocks counted as solid steel: an overestimate)


def CentroidY(s):
    sols = s.Solids
    v = sum(x.Volume for x in sols)
    return sum(x.Volume * x.CenterOfMass.y for x in sols) / v


def PadStrip(F, e, R, rh, t, E):
    """Pad disc (r R, hole r rh, thickness t) as a tapered cantilever from the arm edge (offset e past the axis) to the
    far rim, tip load F; width = net chord at each station (numeric). Returns tip deflection and root stress."""
    n, L, d = 600, R + e, 0.0
    for i in range(n):
        s = (i + 0.5) * L / n
        u = abs(s - e)
        c = 2 * math.sqrt(max(R * R - u * u, 0.0)) - (2 * math.sqrt(rh * rh - u * u) if u < rh else 0.0)
        d += F * (L - s) ** 2 / (E * c * t ** 3 / 12.0) * (L / n)
    c0 = 2 * math.sqrt(R * R - e * e) - 2 * math.sqrt(rh * rh - e * e)
    return d, F * L / (c0 * t ** 2 / 6.0)


def SpineSection():
    """Composite section of the spine tube and its fin (both 6061). Returns a dict of A, Iw (bending with y
    deflection), Is (x deflection), J, Zw, Zs, centroid (xc, yc), Am and wall t for Bredt shear."""
    x0, x1 = LA["SpineX"]
    B, H, t = x1 - x0, LA["SpineH"], LA["SpineWall"]
    At = B * H - (B - 2 * t) * (H - 2 * t)
    Iwt = (B * H ** 3 - (B - 2 * t) * (H - 2 * t) ** 3) / 12.0
    Ist = (H * B ** 3 - (H - 2 * t) * (B - 2 * t) ** 3) / 12.0
    Am, Pm = (B - t) * (H - t), 2 * ((B - t) + (H - t))
    Jt = 4 * Am ** 2 * t / Pm
    Tf, fy0, fy1 = LA["FinT"], LA["FinY"][0], LA["FinY"][1]
    Df = fy1 - fy0
    Af = Tf * Df
    xt, yt = (x0 + x1) / 2, LA["LoopY"]
    xf, yf = x0 - Tf / 2, (fy0 + fy1) / 2
    yc = (At * yt + Af * yf) / (At + Af)
    xc = (At * xt + Af * xf) / (At + Af)
    # CHANGED (v3, #282 review): the fin is screwed to the tube, not shear-connected, so the two bend about their own
    # axes with one curvature (non-composite: the I's add without the parallel-axis terms), and the fin counts only at
    # its narrowest depth (the foot, FinFootY). The composite section of v2 overstated Iw about 2x
    Dmin = min(Df, LA["FinFootY"][1] - LA["FinFootY"][0])
    Iw = Iwt + Tf * Dmin ** 3 / 12.0
    Is = Ist + Dmin * Tf ** 3 / 12.0
    cyMax = max(H / 2, Dmin / 2)
    cxMax = max(B / 2, Tf / 2)
    return dict(A=At + Af, Iw=Iw, Is=Is, J=Jt + Dmin * Tf ** 3 / 3.0, Jt=Jt, Zw=Iw / cyMax, Zs=Is / cxMax, xc=xc, yc=yc,
                Am=Am, t=t, Iwt=Iwt, Ist=Ist, IsTube=Ist, Dmin=Dmin)


def Creep(g):
    """ADDED (v3, #282 review; CHANGED after the adversarial review): sustained (S1) displacement under the belt and the
    stack, added to each S1 chain.
    1. Drive pulley: it is the loop's lowest pulley, so both runs pull it UP, by at most 2 x the preload (the hanging
    weights only reduce it). Its supports (both stages' 608 carriers and the library pillow block) are 6061 and held
    down by screws, so the pull is taken by a 4 mm ligament over each 22 mm bore, in bending, and by the screws; the
    pulley, and with it both pads, rises by at most the supports' lift. The same ligaments in PETG are shown.
    2. Worm thrust: the worm holds the sustained wheel torque (the larger side's surplus weight at the pulley radius),
    which pushes its 626s axially into the printed housing's end walls (8 mm). The wall is taken as a plate clamped on
    three sides with stiffness 16 pi D / b^2 (D at PETG's sustained modulus, b the wall's free width; ASSUMED model).
    The worm's axial shift turns the wheel and moves the belt by the shift times r_pulley / r_wheel.
    Returns {tower: (pad movement, text)}."""
    b = P["B608"]
    Ea, Ep = Mat["AlE"], LA["EPetgS"]
    Ilig = b[2] * 4.0 ** 3 / 12.0

    def Lift(F):
        return F * b[1] ** 3 / (48 * Ea * Ilig)

    rWheel = 50.1 / 2                                   # KHK PG1-50R1 pitch diameter 50.1 (catalog p. 345)
    D = Ep * P["HLeftWall"] ** 3 / (12 * (1 - 0.36 ** 2))
    out = {}
    for tower, t0, hv, sides in (
            ("lib", LA["BeltT0"] + LA["BeltTol"], P["Hv"], [[it for it in LibCarriage(g, k, g["LibPMin"])
                                                             if it.Role != "belt"] for k in "AB"]),
            ("cart", PC["BeltPreload"] + LA["BeltTol"], PC["Hv"], [[it for it in CartCarriage(g, k, PadRange(g, k)[0])
                                                     if it.Role != "belt"] for k in "CD"])):
        F = 2 * t0
        dl = Lift(F)                                    # both supports share it; the larger share is under F
        wS = [sum(Weight(it) for it in s) for s in sides]
        stack = LA["StackN"] if tower == "lib" else Mat["NCart"] * Mat["CartN"]
        surplus = max(wS[0] + stack - wS[1], wS[1] + stack - wS[0])
        thrust = surplus * g["R"] / rWheel
        bw = (hv[1] - hv[0]) - 2 * P["HWallV"]
        kw = 16 * math.pi * D / bw ** 2
        dw = thrust / kw * g["R"] / rWheel
        out[tower] = (dl + dw, "drive supports (6061) lift %.5f under %.0f N up (in PETG %.4f); worm thrust %.1f N into the"
                               " printed end wall (plate k %.0f N/mm, ASSUMED) -> %.4f at the belt" % (
                                   dl, F, dl * Ea / Ep, thrust, kw, dw))
    return out


def LibStructural(g, fixed):
    out, rows = [], []
    nbad = [0]
    E, G, Est, Gst = LA["EAl"], LA["GAl"], LA["ESt"], LA["GSt"]
    S3L = LA["S3Limit"]

    def Row(member, case, load, defl, dlim, sig, slim, note=""):
        ok = (dlim is None or defl <= dlim + 1e-9) and (slim is None or sig <= slim + 1e-9)
        nbad[0] += 0 if ok else 1
        rows.append("%-34s | %-4s | %-22s | %s | %s | %s%s" % (
            member, case, load, ("%.4f mm" % defl).rjust(11) if defl is not None else "          -",
            ("%6.2f MPa" % sig) if sig is not None else "        -",
            ("ok" if ok else "FAIL") + ("" if dlim is None else " (<= %.2f mm)" % dlim) +
            ("" if slim is None else " (<= %.0f MPa)" % slim), ("; " + note) if note else ""))

    sp = SpineSection()
    xs, ySp = P["LibShaftX"], sp["yc"]
    z0 = LA["SpineZ0"]
    R, rh = P["LibPadR1"], LA["PadHoleR"]
    tA, dA = LA["ArmX"][1] - LA["ArmX"][0], LA["ArmD"]
    Ia = tA * dA ** 3 / 12.0
    Za = tA * dA ** 2 / 6.0
    s = LA["BlockPitch"]
    pad = g["LibPMax"]
    hUp = pad - LA["BlockTopDrop"] - LA["BlockL"] / 2 - z0      # upper block centre over the base, highest pad
    Lpad = pad - z0
    whang = {}
    out.append("Structure of the shared library tower (ADDED, lane lib-alt; v2 brief S1/S2/S3 and rules)")
    out.append("  spine: 6061 tube %.1f x %.2f x %.3f plus a %.2f x %.1f fin: A %.0f mm^2, Iw %.0f mm^4 (y deflection;"
               % (LA["SpineX"][1] - LA["SpineX"][0], LA["SpineH"], LA["SpineWall"], LA["FinT"],
                  LA["FinY"][1] - LA["FinY"][0], sp["A"], sp["Iw"]))
    out.append("    tube alone %.0f), Is %.0f (tube alone %.0f), J %.0f (tube, Bredt, %.0f), centroid x %.2f y %.2f;"
               % (sp["Iwt"], sp["Is"], sp["Ist"], sp["J"], sp["Jt"], sp["xc"], sp["yc"]))
    out.append("    non-composite (fin screwed, not shear-connected; fin at its narrowest %.1f), computed from the section."
               " MGN12H C0 %.2f kN, MR %.1f N.m and radial stiffness %.0f N/um" % (
                   sp["Dmin"], LA["BlockC0N"] / 1000, LA["BlockMR"] / 1000, LA["BlockK"] / 1000))
    out.append("    per block (HIWIN G99TE24-2410 pp. 81, 88); roll about the rail stiffness 2 x k x (rail width / 2)^2 "
               "(ASSUMED model); belt preload %.0f + %.0f N per run (#439); allowables 6061 %.0f MPa, steel %.0f MPa"
               % (LA["BeltT0"], LA["BeltTol"], LA["SAl"], LA["SSt"]))
    out.append("    (yield / 2), PETG %.0f sustained / %.0f short term" % (LA["SPetgS"], LA["SPetgST"]))
    out.append("  member                             | case | load                   |  deflection |   stress  | verdict")
    for key in ("A", "B"):
        parts = LibCarriage(g, key, pad)
        cx, cy = g["Col"][key]
        c = LibCarriageY(key)
        wst = LA["StackN"]
        wPad = sum(Weight(it) for it in parts if it.Name.startswith(("PadDisc", "PadRing")))
        wCar = sum(Weight(it) for it in parts)
        wh = wCar + wst
        whang[key] = wh
        M1 = abs(sum(Weight(it) * (CentroidY(it.Shape) - ySp) for it in parts) + wst * (cy - ySp))
        farY = cy - R if key == "A" else cy + R
        Lfar = abs(farY - ySp)
        La = abs(c["plateOut"] - cy)
        e = LA["ArmX"][0] - cx          # arm edge past the axis, toward the far (-x) rim
        steel = key == "A"
        Et, St = (Est, LA["SSt"]) if steel else (E, LA["SAl"])
        Gp = Gst if steel else G
        # CHANGED (v4): A's lower plate is counted at the notch over the shaft (its least height), B's at its tab
        if key == "A":
            Lt = max(LA["LoopY"] + P["BeltW"] / 2 + 1.0, LA["RackY"][1]) - LA["BiasY1"]    # CHANGED (#439)
            hP = LA["NotchTopDrop"] - LA["BiasTopDrop"]
        else:
            Lt = c["plateIn"] - min(LA["LoopY"] - P["BeltW"] / 2 - 1.0, LA["RackY"][0] - 1.0)    # CHANGED (#439)
            hP = LA["TabH"]
        # ADDED (#497, storage lead): two clamped layers taken as acting separately (stiffness)
        tDisc = 2.0 ** (1.0 / 3.0) * LA["PadDiscLayerT"][key]
        discTxt = "%s %.2f, tapered%s" % ("steel" if key == "A" else "6061", tDisc,
                                          ", two %s layers acting separately (#497)" % (".187" if key == "A" else
                                                                                       ".125"))
        armTxt = "%s 6.35 x 30" % ("steel" if key == "A" else "6061")
        Ed, Sd = (Est, LA["SSt"]) if key == "A" else (E, LA["SAl"])
        tT = LA["TabT"] - LA["RackT"]     # CHANGED (#439): the tab's least thickness, at the rack's pocket
        It = tT * LA["TabH"] ** 3 / 12.0
        Zt = tT * LA["TabH"] ** 2 / 6.0
        tx0, tx1 = LibTabX(g, key)
        Lx = abs((tx0 + tx1) / 2 - LA["UpperX"][1])
        yoff = abs(LA["LoopY"] - (c["plateIn"] + c["plateOut"]) / 2)
        Jp = hP * LA["PlateT"] ** 3 / 3.0
        Ip = LA["PlateT"] * hP ** 3 / 12.0
        out.append("  carriage %s: hanging %.2f N (carriage %.2f + stack %.2f), moment on the blocks %.0f N.mm, arm %.1f,"
                   % (key, wh, wCar, wst, M1, La))
        out.append("    far rim %.1f from the spine centroid; tab %.1f long, plate %s %.0f high, tab %.1f from the blocks"
                   % (Lfar, Lt, "steel" if steel else "6061", hP, Lx))
        # ---- S1
        dP, sP = PadStrip(wst / 2, e, R, rh, tDisc, Ed)
        Fa = wst + wPad
        dA_ = Fa * La ** 3 / (3 * E * Ia) + Fa * La ** 2 / (2 * E * Ia) * R
        dT = wh * Lt ** 3 / (3 * Et * It)
        thB = M1 / (LA["BlockK"] * s * s / 2)
        dB = thB * Lfar
        dS = M1 * hUp / (E * sp["Iw"]) * Lfar
        T1 = wh * yoff
        dPl = T1 * Lx / (Gp * Jp) * yoff + wh * Lx ** 3 / (3 * Et * Ip)
        # ADDED (v3, #282 review): the arm twists under the half stack at the -x rim (probe: about 0.009 mm)
        dAT = (wst / 2) * abs(e) * La / (G * RectJ(dA, tA)) * abs(e)
        crp = Creep(g)["lib"][0]
        tot = dP + dA_ + dT + dB + dS + dPl + dAT + crp
        Row("Pad%s disc (%s)" % (key, discTxt), "S1", "%.2f N at the rim" % (wst / 2), dP, None, sP, Sd)
        Row("PadArm%s (%s)" % (key, armTxt), "S1", "%.2f N, L %.1f" % (Fa, La), dA_, None, Fa * La / Za, Sd)
        Row("CarriageTab%s (%s)" % (key, "steel" if steel else "6061"), "S1", "%.2f N, L %.1f" % (wh, Lt), dT, None,
            wh * Lt / Zt, St)
        Row("Blocks%s (2 x MGN12H)" % key, "S1", "%.0f N.mm couple" % M1, dB, None, None, None,
            "%.1f N per block" % (M1 / s))
        Row("Spine (rotation at carriage %s)" % key, "S1", "%.0f N.mm" % M1, dS, None, M1 / sp["Zw"], LA["SAl"])
        Row("CarriagePlate%s (twist + bend)" % key, "S1", "%.2f N, %.0f N.mm" % (wh, T1), dPl, None,
            max(T1 * LA["PlateT"] / Jp, wh * Lx / (LA["PlateT"] * hP ** 2 / 6)), St)
        Row("PadArm%s twist (6061 6.35 x 30)" % key, "S1", "%.2f N at %.1f" % (wst / 2, abs(e)), dAT, None, None, None)
        # ADDED (#440): the arm's root joint is counted rigid (no term in the chain) while it stays closed: the
        # largest separating force on a block-to-ear screw stays under the lowest preload (RootPreload: LA RootTorque
        # over Mat TorqueK)
        rj = ArmRootLoads(key, pad, Fa * La, Fa)
        rjF = Mat["Mu"] * RootPreload(1)[0]
        rjOk1 = rj["screw"] <= RootPreload()[0] and rj["pin"] <= rjF
        Row("ArmRoot%s joint (closed)" % key, "S1", "%.0f N.mm" % (Fa * La), 0.0 if rjOk1 else None, None, None, None,
            "%.0f N per ear screw of %.0f N preload; arm screws %.0f N shear of %.0f N friction%s" % (
                rj["screw"], RootPreload()[0], rj["pin"], rjF, "" if rjOk1 else ": OPENS OR SLIPS"))
        if not rjOk1:
            nbad[0] += 1
        Row("Drive and worm (creep)", "S1", "pad movement", crp, None, None, None, Creep(g)["lib"][1])
        Row("PAD %s TOP, S1 CHAIN TOTAL" % key, "S1", "stack + carriage + creep", tot, LA["PadS1Limit"], None, None)
        # ---- S2: 110 N at the far rim
        F2 = LA["StallN"]
        M2 = M1 + F2 * Lfar
        Row("Pad%s disc" % key, "S2", "110 N at the rim", None, None, PadStrip(F2, e, R, rh, tDisc, Ed)[1], Sd)
        Row("PadArm%s" % key, "S2", "110 N, L %.1f" % (La + R), None, None, F2 * (La + R) / Za, Sd)
        rj = ArmRootLoads(key, pad, F2 * (La + R), F2)      # ADDED (#440)
        Row("ArmRoot%s joint" % key, "S2", "%.0f N.mm" % (F2 * (La + R)), None, None, None, None,
            "%.0f N per ear screw: %s the %.0f N preload; the block bears %.1f MPa on the ear (6061 block, <= %.0f);"
            " arm screws %.0f N shear, %s their %.0f N friction" % (
                rj["screw"], "under" if rj["screw"] <= RootPreload()[0] else "OVER", RootPreload()[0],
                rj["bear"], LA["SAl"], rj["pin"], "within" if rj["pin"] <= Mat["Mu"] * RootPreload(1)[0] else
                "SLIP PAST (reported: they bear; re-teach the pads after a stall)", Mat["Mu"] * RootPreload(1)[0]))
        if rj["bear"] > LA["SAl"]:
            nbad[0] += 1
        if rj["screw"] > RootPreload()[0]:
            nbad[0] += 1
        Row("CarriageTab%s" % key, "S2", "%.1f N belt" % (F2 + wh), None, None, (F2 + wh) * Lt / Zt, St)
        Row("Blocks%s" % key, "S2", "%.0f N.mm couple" % M2, None, None, None, None,
            "%.0f N per block of C0 %.0f %s" % (M2 / s, LA["BlockC0N"], "ok" if M2 / s * 1.5 <= LA["BlockC0N"] else
                                                "UNDER THE 1.5 STATIC FACTOR"))
        if M2 / s * 1.5 > LA["BlockC0N"]:
            nbad[0] += 1
        # ADDED (#481, teardown C13): each block's pull-off (the pitch couple over the block pitch) and its lateral
        # force along x (the yaw couple of the loads' x offset from the rail, the far rim R farther), S1 and S2, the S1
        # chain total and the far rim's lever, for RailScrewChecks
        dxR = abs(cx - LA["RailX"])
        STR["LibRail" + key] = dict(key=key, radS1=M1 / s, latS1=wh * dxR / s, radS2=M2 / s,
                                    latS2=(wh * dxR + F2 * (dxR + R)) / s, tot=tot, Lfar=Lfar, s=s)
        Row("Spine (carriage %s stalled)" % key, "S2", "%.0f N.mm" % M2, None, None, M2 / sp["Zw"], LA["SAl"])
        T2 = (F2 + wh) * yoff
        Row("CarriagePlate%s" % key, "S2", "%.0f N.mm twist" % T2, None, None,
            max(T2 * LA["PlateT"] / Jp, (F2 + wh) * Lx / (LA["PlateT"] * hP ** 2 / 6)), St * 0.577,
            "shear limit 0.577 x allowable")
        # ---- S3 at the pad: vertical at the far rim, horizontal y, horizontal x at the far rim
        F3 = LA["HandN"]
        d3p, s3p = PadStrip(F3, e, R, rh, tDisc, Ed)
        Ma = F3 * R
        d3a = F3 * La ** 3 / (3 * E * Ia) + Ma * La ** 2 / (2 * E * Ia) + \
            (F3 * La ** 2 / (2 * E * Ia) + Ma * La / (E * Ia)) * R
        d3t = F3 * Lt ** 3 / (3 * Et * It)
        d3b = F3 * Lfar / (LA["BlockK"] * s * s / 2) * Lfar
        d3s = F3 * Lfar * hUp / (E * sp["Iw"]) * Lfar
        STR["S3Vert" + key] = d3p + d3a + d3t + d3b + d3s       # ADDED (#439): the belt's stretch adds to it
        Row("Pad%s far rim, vertical chain" % key, "S3", "20 N", d3p + d3a + d3t + d3b + d3s, S3L,
            max(s3p, F3 * (La + R) / Za, F3 * Lfar / sp["Zw"]), LA["SAl"])
        Row("Pad%s, horizontal y (spine)" % key, "S3", "20 N at z %.0f" % pad, F3 * Lpad ** 3 / (3 * E * sp["Iw"]),
            S3L, F3 * Lpad / sp["Zw"], LA["SAl"])
        cxA = (LA["ArmX"][0] + LA["ArmX"][1]) / 2
        Ls = abs(c["plateOut"] - (cy + (1 if key == "A" else -1) * math.sqrt(R * R - (cxA - cx) ** 2)))
        Tx = F3 * Lfar
        # CHANGED (v3, #282 review): a torque about the rail's axis (vertical) rolls each block on its rail; v2 used the
        # pair's pitch stiffness k s^2 / 2 for it, far too stiff. Roll: 2 x k x (rail width / 2)^2 (ASSUMED model)
        kRollL = 2 * LA["BlockK"] * (LA["RailW"] / 2) ** 2
        dRollL = Tx / kRollL * Lfar
        # ADDED (v3, #282 review): the arm's own twist, a 6.35 x 30 strip from the plate to the pad's centre
        dArmTw = Tx * La / (G * RectJ(dA, tA)) * abs(LA["ArmX"][0] - cx + R)
        dx = Tx * hUp / (G * sp["J"]) * Lfar + F3 * Lpad ** 3 / (3 * E * sp["Is"]) + \
            F3 * Ls ** 3 / (3 * E * dA * tA ** 3 / 12) + dRollL + dArmTw
        # ADDED (#440): the root joint under S3, vertical at the far rim and sideways (x) at the far rim, the
        # latter a moment about z that rocks the root on the arm's +x corner or on the block's -x edge
        rj3 = ArmRootLoads(key, pad, F3 * (La + R), F3)
        rjV = rj3["screw"]
        rjX0, rjX1 = ArmRoot(key, pad)[0][:2]
        rjLev = min(LA["ArmX"][1] - (rjX0 + rjX1) / 2, (rjX0 + rjX1) / 2 - rjX0)
        rjH = F3 * (La + R) / (len(LA["RootScrewDrop"]) * rjLev)
        rjOk = max(rjV, rjH) <= RootPreload()[0] and rj3["pin"] <= Mat["Mu"] * RootPreload(1)[0]
        Row("ArmRoot%s joint (closed)" % key, "S3", "20 N vertical, 20 N in x", 0.0 if rjOk else None, None, None,
            None, "%.0f and %.0f N per ear screw of %.0f N preload; arm screws %.0f N of %.0f N friction%s" % (
                rjV, rjH, RootPreload()[0], rj3["pin"], Mat["Mu"] * RootPreload(1)[0], "" if rjOk else
                ": OPENS OR SLIPS"))
        if not rjOk:
            nbad[0] += 1
        Row("Pad%s far rim, horizontal x" % key, "S3", "20 N, %.0f N.mm twist" % Tx, dx, S3L,
            max(Tx / (2 * sp["Am"] * sp["t"]), F3 * Lpad / sp["Zs"]), LA["SAl"] * 0.577,
            "spine torsion, shear limit; block roll %.4f, arm twist %.4f" % (dRollL, dArmTw))
        # plate free corner, 20 N in y (out of plane), and the tab tip 20 N in x
        Lc = (LA["BiasX"][1] if key == "A" else tx1) - LA["UpperX"][1]
        dc = F3 * Lc ** 3 / (3 * Et * hP * LA["PlateT"] ** 3 / 12) + F3 * Lpad ** 3 / (3 * E * sp["Iw"])
        Row("CarriagePlate%s free corner, y" % key, "S3", "20 N, L %.1f" % Lc, dc, S3L,
            F3 * Lc / (hP * LA["PlateT"] ** 2 / 6), St)
        Row("CarriageTab%s tip, x" % key, "S3", "20 N, L %.1f" % Lt, F3 * Lt ** 3 / (3 * Et * LA["TabH"] *
                                                                                    tT ** 3 / 12), S3L,
            F3 * Lt / (LA["TabH"] * tT ** 2 / 6), St)
    # ---- idler head, axle, spine axial; drive shaft and pillow block. CHANGED (v4): the 20T idler on an M5 axle
    # between two 6061 cheeks (v3: an 8 mm axle in printed 608 sliders, whose rows and rule are gone)
    geo = g["LibGeo"]
    wsum = whang["A"] + whang["B"]
    x0, x1 = LA["SpineX"]
    bH = LA["HeadNarrowY"][1] - LA["HeadNarrowY"][0]
    Ih, Zh = bH * LA["HeadT"] ** 3 / 12.0, bH * LA["HeadT"] ** 2 / 6.0
    Lh = xs - x1
    chg = geo["cheek"]
    ySa, ySb = (chg["hub"][0] + chg["hub"][1]) / 2, (chg["plain"][0] + chg["plain"][1]) / 2
    Iax, Zax = math.pi * P["ShaftD"] ** 4 / 64, math.pi * P["ShaftD"] ** 3 / 32
    # CHANGED (#439): the narrower cheek, less its two draw screw holes (edge-tapped through the walls' top)
    # CHANGED (#497): less its two square nut windows (SqNutWin across), the section the windows cut
    cw = min(b - a for a, b in LA["CheekXSide"].values()) - 2 * SqNutWin["M3"][0]
    ecc = LA["CheekT"] / 2
    # CHANGED (#441): the 608 stands out of its carrier's cavity face by the lip (P SeatDepth608)
    yh = P["LibWheelY"] + P["Hv"][1] - (P["B608"][2] - P["SeatDepth608"]) - P["B608"][2] / 2
    yp = P["LibShaftBlocks"][0] + LA["PillowT"] / 2
    a_, b_ = LA["LoopY"] - yh, yp - LA["LoopY"]
    Ls_ = a_ + b_
    tB = LA["BeltT0"] + LA["BeltTol"]          # CHANGED (#439): the preload's upper bound
    for case, F, Sp, Sa in (("S1", 2 * tB + wsum, LA["SPetgS"], LA["SAl"]),
                            ("S2", 2 * (tB + LA["StallN"]) + wsum, LA["SPetgST"], LA["SAl"])):
        dl = LA["PadS1Limit"] if case == "S1" else None
        Row("LibHeadPlate (6061 %.2f)" % LA["HeadT"], case, "%.1f N idler, L %.1f" % (F, Lh), F * Lh ** 3 / (3 * E * Ih),
            dl, F * Lh / Zh, Sa)
        Row("LibIdlerCheek (6061 %.2f, 625 seat)" % LA["CheekT"], case, "%.1f N, the nearer cheek" % (
            F * max(LA["LoopY"] - ySa, ySb - LA["LoopY"]) / (ySb - ySa)), None, None,
            F / ((cw - LA["Brg625"][1]) * LA["CheekT"]) + F * ecc / ((cw - LA["Brg625"][1]) * LA["CheekT"] ** 2 / 6), Sa,
            "the two walls beside the bearing seat")
        STR["LibIdler" + case] = F
        STR["LibCheekF" + case] = F * max(LA["LoopY"] - ySa, ySb - LA["LoopY"]) / (ySb - ySa)     # ADDED (#473)
        # CHANGED (v4): the 5 mm shaft between the two 625s, loaded at the pulley's teeth (off centre: the hub is on +y)
        aS, bS = LA["LoopY"] - ySa, ySb - LA["LoopY"]
        LS = aS + bS
        Is5, Zs5 = math.pi * 5.0 ** 4 / 64, math.pi * 5.0 ** 3 / 32
        Row("IdlerShaftAB (steel 5)", case, "%.1f N, a %.1f b %.1f" % (F, aS, bS),
            F * aS ** 2 * bS ** 2 / (3 * Est * Is5 * LS), dl, F * aS * bS / LS / Zs5, Mat["ShaftYield"] / Mat["YieldSF"])
        rMax = F * max(aS, bS) / LS
        fs625 = LA["Brg625C0"] / rMax
        Row("Idler 625-2Z pair (SKF)", case, "%.1f N on the nearer one" % rMax, None, None, None, None,
            "static factor %.2f against C0 %.0f N (SKF), rule %.1f %s" % (
                fs625, LA["Brg625C0"], LA["BrgSF"], "ok" if fs625 >= LA["BrgSF"] - 1e-9 else "UNDER THE RULE"))
        if fs625 < LA["BrgSF"] - 1e-9:
            nbad[0] += 1
        Row("Spine (idler load, eccentric)", case, "%.1f N at %.1f" % (F, xs - sp["xc"]), None, None,
            F / sp["A"] + F * (xs - sp["xc"]) / sp["Zs"], Sa)
        Row("LibCommonShaft (steel 8)", case, "%.1f N, a %.1f b %.1f" % (F, a_, b_),
            F * a_ ** 2 * b_ ** 2 / (3 * Est * Iax * Ls_), dl, F * a_ * b_ / Ls_ / Zax, LA["SSt"])
        Rp = F * a_ / Ls_
        STR["ShaftBlockRp" + case] = Rp          # ADDED (#473): for LigamentChecks
        Row("ShaftBlockLib (6061)", case, "%.1f N" % Rp, None, None,
            max(Rp / (LA["ShaftBoreD"] * LA["PillowWalkMin"]), Rp / (P["ShaftBlockW"] * LA["PillowT"])), Sa,
            "608 bore and section")
    # S3 at the head plate's corner and the cheek's bottom corner
    F3 = LA["HandN"]
    Lsp = geo["head"][1] - z0
    levX = LA["CheekX"][1] - sp["xc"]
    levY = abs(geo["cheek"]["hub"][0] - sp["yc"])
    Lw = LA["CheekX"][1] - x1
    Row("LibHeadPlate corner, vertical", "S3", "20 N, L %.1f" % Lw, F3 * Lw ** 3 / (3 * E * Ih), S3L, F3 * Lw / Zh,
        LA["SAl"])
    dy = F3 * Lsp ** 3 / (3 * E * sp["Iw"]) + F3 * levX * Lsp / (G * sp["J"]) * levX
    STR["LibTopY"] = dy
    Row("LibHeadPlate corner, y (spine)", "S3", "20 N at z %.1f" % geo["head"][1], dy, S3L,
        max(F3 * Lsp / sp["Zw"], F3 * levX / (2 * sp["Am"] * sp["t"])), LA["SAl"])
    dxh = F3 * Lsp ** 3 / (3 * E * sp["Is"]) + F3 * levY * Lsp / (G * sp["J"]) * levY
    Row("LibHeadPlate corner, x (spine)", "S3", "20 N at z %.1f" % geo["head"][1], dxh, S3L, F3 * Lsp / sp["Zs"],
        LA["SAl"])
    Lc = LA["HeadZ0"] - CheekZ("AB")[0]
    Icw = cw * LA["CheekT"] ** 3 / 12.0
    # CHANGED (#439, review): the cheeks hang on the draw screws, so a bump can slide the yoke by the holes' float
    Row("LibIdlerCheek bottom corner, y", "S3", "20 N, L %.1f, + hole float %.1f" % (Lc, LA["CheekHoleFloat"]),
        F3 * Lc ** 3 / (3 * E * Icw) + dy + LA["CheekHoleFloat"], S3L,
        F3 * Lc / (cw * LA["CheekT"] ** 2 / 6), LA["SAl"])
    out += ["  " + r for r in rows]
    # ---- rules
    out.append("  Rules (v2 brief)")
    b608 = P["B608"]
    rules = []      # CHANGED (v4): the printed 608 sliders are gone; no printed part of this tower carries load
    for nm, wall, ratio in rules:
        ok = wall >= 4.0 - 1e-9 and ratio <= 6.0 + 1e-9
        nbad[0] += 0 if ok else 1
        out.append("    %-24s thinnest load-carrying wall %.2f mm (>= 4), length / smallest section %.1f (<= 6)  %s" % (
            nm, wall, ratio, "ok" if ok else "FAIL"))
    out.append("    the 20T pulley turns on its shaft's two SKF 625-2Z (rated above); the cartridge tower's three 20T idlers")
    out.append("    run on two MR105ZZ each (rated in the cartridge section); the")
    out.append("    printed belt flanges (1.5 mm) guide the belt sideways only and carry no structural load; the worm")
    out.append("    housing is v1's (thinnest wall HRoof %.0f mm); its drive 608s sit in 6061 carriers and the pillow block is"
               " 6061 (v3)" % P["HRoof"])
    out.append("    guides: two MGN12 rails screwed to the spine tube along their whole length (z %.0f..%.1f); no rod"
               % LA["RailZ"])
    out.append("    anchoring: spine tube and fin stand on the 6.35 library sole (held to the bars, #442); the")
    out.append("    fin runs from the base plate to the spine top, so the top is braced to the base plate through it; the")
    out.append("    head plate ties the spine top to the idler cheeks; the StorageTie braces the head plate in x to the")
    out.append("    cartridge spine (v3); in y the spine and fin stand alone and pass S3 (above).")
    out.append("  structural failures in this section: %d" % nbad[0])
    out.append("")
    return out, nbad[0]


def RootPreload(i=0):
    """ADDED (#440): the preload of the root joint's ear screws (i 0) or arm screws (i 1) at their RootTorque,
    (lowest, highest) over Mat TorqueK."""
    kLo, kHi = Mat["TorqueK"]
    d = float(LA["RootScrew"][i][1:])
    return LA["RootTorque"][i] * 1000.0 / (kHi * d), LA["RootTorque"][i] * 1000.0 / (kLo * d)


# ADDED (#473, storage lead 2026-12-08): the pad arm screws' nut: an ISO 4032 class 8 nut with medium threadlocker
# (Loctite 243 or equal), on an ISO 7089 washer. The ISO 7040 regular-height nylock fits (run 9: the same 1.49 gap,
# 1.45 of screw past it) but no M3 part with its class 8 proof load stated was found; McMaster's M3 nylock is DIN 985,
# the thin series, which may carry only the thin nut's rating (NutProof "thin": it strips). Set "nylock" for ISO 7040
PadArmNut = "hex"


def RootStrip(key):
    """ADDED (#440): the strip strength (N) of the root joint's tapped threads, (ear, arm): engaged length less one
    pitch at the tip (Mat LeadIn), shear area pi d Le / 2 at 0.58 x the tapped part's yield (#436's formula)."""
    yld = Mat["StYield"] if key == "A" else Mat["AlYield"]     # plate and arm A mild steel, B 6061
    se, sa = LA["RootScrew"]
    # CHANGED (#473): the arm screws go through the arm into an ISO 4032 class 8 nut on its +x face (PadArmNut): the
    # strip is the nut's proof load (NutProof), the engaged length its height
    le = (min(LA["RootScrewL"][0] - LA["RootBlockY"], LA["PlateT"]) - Mat["LeadIn"][se],
          (NylockData if PadArmNut == "nylock" else NutData)[sa][1])
    return (math.pi * float(se[1:]) * le[0] / 2.0 * 0.58 * yld, NutProof[PadArmNut] * StressArea[sa]), le


def ArmRootLoads(key, pad, M, F):
    """ADDED (#440): forces in the pad arm's root joint for a moment M (N.mm, about x, from a load F down at the pad).
    The arm's end bears on the plate at its bottom edge; the arm screws, near the block's top, carry the root's pull
    T = M / h to the block; the block rocks on its bottom edge on the ear, so its two screws share T in proportion to
    their heights over that edge. Returns the largest screw tension, the shear per arm screw (T and F shared) and the
    block's bearing stress on the ear over a 2 mm strip at its bottom edge (ASSUMED width): the ear pushes
    C = (sum of the screw tensions) - T there."""
    box, screws, pins, armBot = ArmRoot(key, pad)
    zb = box[4]
    h = pins[0][1] - armBot
    T = M / h
    hp = pins[0][1] - zb
    hs = [z - zb for _, z in screws]
    sc = max(T * hp * d / sum(x * x for x in hs) for d in hs)
    C = T * (hp * sum(hs) / sum(x * x for x in hs) - 1.0)   # the ear's push on the block's bottom edge
    return dict(screw=sc, pin=math.hypot(T, F) / len(pins), T=T, bear=C / (2.0 * LA["RootBlockX"]))

def ShaftPlateChecks(g, fixed):
    """ADDED (#496): the floating 608 in the shaft plate 15-113's bore (CNC since #497) (the storage lead's gates): the outer ring
    slides at the smallest bore, and at the largest the shaft rises by the bore's radial play before the 608 bears.
    The shaft on the two F608s (s 0 and Ls from the low one) and the floating 608 (s3), the drive pulley's pull F up at
    sF; the 608's reaction comes in once the overhang has risen the play there (superposition, Euler-Bernoulli, the
    303 shaft at E 193 GPa). Gives the shaft's bending and the carriers' loads; the larger carrier load goes to
    LigamentChecks (STR LibCarrierS1, LibCarrierS2)."""
    out, bad = ["  Library shaft plate %s: the floating 608 in its CNC bore (ADDED, #496; CNC since #497)" % "15-113"], 0

    def Say(s_, ok=None):
        out.append("  " + s_ + ("" if ok is None else ("  ok" if ok else "  FAILED")))
        return 0 if ok is None or ok else 1

    b608 = P["B608"]
    lip8 = b608[2] - P["SeatDepth608"]
    yLo = P["LibWheelY"] + P["Hv"][0] + lip8 + b608[2] / 2
    yHi = P["LibWheelY"] + P["Hv"][1] - lip8 - b608[2] / 2
    yP = P["LibShaftBlocks"][0] + LA["PillowT"] / 2
    Ls, sF, s3 = yHi - yLo, LA["LoopY"] - yLo, yP - yLo
    EI = 193000.0 * math.pi * P["ShaftD"] ** 4 / 64
    Zs = math.pi * P["ShaftD"] ** 3 / 32

    def Defl(loads, at):
        # supports at 0 and Ls; loads [(s, P up)]; the deflection (up) at each s of 'at'
        rL = -sum(f * x for x, f in loads) / Ls
        r0 = -sum(f for _, f in loads) - rL
        fs = [(0.0, r0), (Ls, rL)] + list(loads)
        n = 8000
        h = max([x for x, _ in fs] + list(at)) / n
        ys, sl, y = [0.0], 0.0, 0.0
        for i in range(n):
            x = (i + 0.5) * h
            sl += sum(f * (x - xf) for xf, f in fs if xf <= x) / EI * h
            y += sl * h
            ys.append(y)
        c1 = -ys[int(round(Ls / h))] / Ls
        return [ys[int(round(a / h))] + c1 * a for a in at]

    whang = sum(sum(Weight(it) for it in LibCarriage(g, k, g["LibPMax"])) + LA["StackN"] for k in "AB")
    tB = LA["BeltT0"] + LA["BeltTol"]
    Fd = {"S1": 2 * tB + whang, "S2": 2 * (tB + LA["StallN"]) + whang}       # as LibStructural's drive shaft rows
    c3 = -Defl([(s3, -1.0)], [s3])[0]
    bMin, bMax = LA["ShaftBoreD"], LA["ShaftBoreD"] + H7Up[LA["ShaftBoreD"]]
    odMin, odMax = LA["Brg608OD"]
    res = {}
    for gap in (0.0, (bMax - odMin) / 2):
        for case, F in Fd.items():
            d3 = Defl([(sF, F)], [s3])[0]
            r3 = max(0.0, (d3 - gap) / c3)
            rL = -(F * sF - r3 * s3) / Ls
            r0 = -(F - r3) - rL
            m = max(abs(F * (sF - Ls) - r3 * (s3 - Ls)), abs(r3 * (s3 - sF)))
            res[(gap, case)] = dict(F=F, rise=d3, p608=r3, lo=-r0, hi=-rL, sig=m / Zs)
    gMax = (bMax - odMin) / 2
    w = res[(gMax, "S2")]
    w1 = res[(gMax, "S1")]
    w0 = res[(0.0, "S2")]
    okS = bMin - odMax >= -1e-9
    bad += Say("slide: the seat 22 H7 (%.3f..%.3f, reamed from the CNC part's 21.75 pilot) on the 608's %.3f..%.3f OD is "
               "a clearance fit, %.3f to %.3f, as #481's reamed seats: the outer ring slides" % (
                   bMin, bMax, odMin, odMax, bMin - odMax, bMax - odMin), okS)
    okB = w["sig"] <= LA["SSt"] + 1e-9 and w["p608"] > 0.0
    bad += Say("play: at the loosest fit the 608 has %.4f radial play. The shaft (F608s at y %.1f and %.1f, the 608 at "
               "%.1f, the pulley's pull at %.1f, %.0f N at S1 and %.0f N at S2) rises %.3f there at S1 and %.3f at S2 "
               "without it, so the 608 bears %.0f N at S1 and %.0f N at S2; the shaft's bending is %.0f MPa at S1 and %.0f "
               "MPa at S2 against %.0f allowed (LA SSt; with no play %.0f MPa at S2). Not modelled: the bore's height "
               "against the two F608s (each part's +-0.127), which over-constrains the shaft on three bearings; a "
               "follow-up gates it (the issue named in the PR)" % (
                   gMax, yLo, yHi, yP, LA["LoopY"], w1["F"], w["F"], w1["rise"], w["rise"], w1["p608"], w["p608"],
                   w1["sig"], w["sig"], LA["SSt"], w0["sig"]), okB)
    # the play against the worm mesh and the bearing tilt rows: the shaft's deflection at the wheel and its slope at
    # each F608, under the pull and the 608's reaction, with no play and with the largest play (the F608s hold the
    # shaft, so the play is taken up by the overhang's bending, not by a swing)
    sW = P["LibWheelY"] - yLo
    dd = 0.05
    tilt = {}
    for gap in (0.0, gMax):
        r_ = res[(gap, "S2")]
        lo_ = [(sF, r_["F"]), (s3, -r_["p608"])]
        ys_ = Defl(lo_, [sW, dd, Ls - dd, Ls + dd])
        tilt[gap] = (ys_[0], abs(ys_[1] - 0.0) / dd, abs(ys_[3] - ys_[2]) / (2 * dd))
    dW = tilt[gMax][0]
    okT = abs(dW) <= LA["ShaftMeshAllow"] + 1e-9
    tg = SI.BearingTiltGuide / 60.0 * math.pi / 180.0
    bad += Say("mesh: at S2 the shaft's deflection at the wheel (y %.1f, between the F608s) is %.3f with the largest "
               "play and %.3f with none (+ toward the worm), against %.2f allowed (ASSUMED: KHK lists no centre-distance "
               "tolerance for PG1 on the pages read; the housing is printed at the mounting distance + 0.1)" % (
                   P["LibWheelY"], dW, tilt[0.0][0], LA["ShaftMeshAllow"]), okT)
    tl, th = tilt[gMax][1], tilt[gMax][2]
    Say("bearing tilt: at S2 the shaft's slope at the low and high F608 is %.2f and %.2f mrad with the largest play "
        "(%.2f and %.2f with none), against the %.0f arcmin guideline (%.2f mrad; SI.BearingTiltGuide): %s; it adds to "
        "the bowed sole's tilt below, at a stall only" % (
            1000.0 * tl, 1000.0 * th, 1000.0 * tilt[0.0][1], 1000.0 * tilt[0.0][2], SI.BearingTiltGuide, 1000.0 * tg,
            "under it" if max(tl, th) <= tg else "OVER it, reported"))
    STR["LibCarrierS1"] = max(abs(w1["lo"]), abs(w1["hi"]))
    STR["LibCarrierS2"] = max(abs(w["lo"]), abs(w["hi"]))
    Say("loads: with that play the high F608's carrier takes %.0f N up and the low one's %.0f N down at S2 (%.0f and %.0f "
        "at S1); the larger goes to the carriers' seat ligament rows (LigamentChecks), the seats rigid both ways" % (
            w["hi"], -w["lo"], w1["hi"], -w1["lo"]))
    # ADDED (#497, absorbing #503; storage lead's rulings 2026-12-09): the three bearings' heights. The shaft's line at
    # the 608 follows the two F608 seats (each CNC +-ShaftSeatTol), extrapolated past the high one; 15-113's seat to its
    # flange's bottom is CNC +-ShaftSeatTol; the sole is flat to SI.SoleFlatness. With no float that offset is forced
    # into the shaft on every turn; with the shim fit (the plate hangs on the 608 at the shaft's line, the stack under
    # each end is measured and filled, then the screws are tightened) only the shim step and the feeler's error remain
    aX = s3 / Ls
    eLine = LA["ShaftSeatTol"] * (abs(aX) + abs(1.0 - aX))
    wStack = eLine + LA["ShaftSeatTol"] + SI.SoleFlatness
    gMin, gMax_ = LA["ShaftGap"] - wStack, LA["ShaftGap"] + wStack
    okG = gMin >= 0.1 - 1e-9
    bad += Say("15-113's height (#497, #503): the shaft's line at the 608 (y %.1f, %.2f x the F608s' span past the low "
               "one) moves %.3f with the two F608 seats (+-%.3f each, CNC), plus 15-113's seat to its flange (+-%.3f) and "
               "the sole's flatness (%.2f): worst %.3f either way. The flange stands %.2f over the sole, so the shim stack "
               "runs %.3f to %.3f and the flange's bottom stays %.3f over the sole at the worst (>= 0.1)" % (
                   yP, aX, eLine, LA["ShaftSeatTol"], LA["ShaftSeatTol"], SI.SoleFlatness, wStack, LA["ShaftGap"],
                   gMin, gMax_, gMin), okG)
    # the screws: one length per stack band (caliper-select), the tip at or inside the sole's bottom at js15 on the
    # length, the sole's thread strip / StripSF over the highest preload at the shortest engagement
    T_ = LA["ShaftFlangeT"]
    js = 0.215          # ISO 4762 M4 x 10..14: js15 (+-0.215) on the length
    pHi = (1 + Mat["ScaleTol"]) * LA["ShaftTorque"] * 1000.0 / (Mat["TorqueK"][0] * 4.0)
    pLo = (1 - Mat["ScaleTol"]) * LA["ShaftTorque"] * 1000.0 / (Mat["TorqueK"][1] * 4.0)
    eNeed = Mat["StripSF"] * pHi / (math.pi * 4.0 / 2.0 * 0.58 * Mat["SoleYield"]) + Mat["LeadIn"]["M4"]
    eMax = SoleT - js
    bands, gap_ = [], None
    for L_ in LA["ShaftScrewLs"]:
        lo_, hi_ = L_ + js - T_ - eMax, L_ - js - T_ - eNeed     # the stacks this length serves
        bands.append((L_, lo_, hi_))
    gs = [gMin + i * (gMax_ - gMin) / 200.0 for i in range(201)]
    uncovered = [g_ for g_ in gs if not any(lo_ - 1e-9 <= g_ <= hi_ + 1e-9 for _, lo_, hi_ in bands)]
    okL = not uncovered
    bad += Say("15-113's tab screw: one length, M4 x %s; %s; each keeps its tip at or inside "
               "the sole's bottom (engaged <= %.3f at +js15) and at least %.2f engaged (strip / %.1f over the highest "
               "preload %.0f N at %.1f N.m, MIC-6 %.1f MPa); the stacks %.3f..%.3f are %s" % (
                   "/".join("%.0f" % b_[0] for b_ in bands),
                   "; ".join("x %.0f for stacks %.2f..%.2f" % b_ for b_ in bands) if len(bands) > 1 else
                   "for stacks %.2f..%.2f" % bands[0][1:], eMax, eNeed, Mat["StripSF"], pHi,
                   LA["ShaftTorque"], Mat["SoleYield"], gMin, gMax_,
                   "all covered" if okL else "NOT covered at %.3f..%.3f" % (min(uncovered), max(uncovered))), okL)
    # CHANGED (#497 review): the uplift into the supports is the largest of the compliance model's (with no play and
    # with the largest) and the simple beam's reaction (LibStructural's ShaftBlockLib row: the high F608 and 15-113 as
    # two supports), plus the preload a shim stack left short by the fit's residual forces into the shaft (resid / c3)
    yh_ = P["LibWheelY"] + P["Hv"][1] - (P["B608"][2] - P["SeatDepth608"]) - P["B608"][2] / 2
    yp_ = P["LibShaftBlocks"][0] + LA["PillowT"] / 2
    rpS2 = Fd["S2"] * (LA["LoopY"] - yh_) / (yp_ - yh_)
    residS = LA["ShimStep"] + LA["FlangeFlat"]
    uBase = max(w0["p608"], w["p608"], rpS2)
    upl = uBase + residS / c3
    # ADDED (#497, storage lead): S2's uplift at the bore's centre is shared by the -x M3 (through the body, no
    # lever) and the +x M4 (through the tab) as a beam on two supports, the plate free to turn about the shaft
    # otherwise. The tab cantilevers from the body's +x face to its screw and levers about the shim's outer edge
    # (ShimOD/2 past the screw), so its screw takes its share times (a + b) / b; the prying is the excess
    xN, yN, LN = LA["ShaftScrewN"]
    (_, (tx0, tx1, ty0, ty1), (xP_, yP_)), = LA["ShaftTabs"]
    xc, yc = P["LibShaftX"], P["LibShaftBlocks"][0] + LA["PillowT"] / 2
    xR, yR = LA["ShaftPad"]
    # S2: the uplift U at the bore (up) against the M3 T1 at (xN, yN) and the M4 T2 at (xP_, yP_) (down) and the pad R
    # at (xR, yR) (up, compression only): moments about the M3's axis in x and in y
    U = upl
    m11, m12, r1_ = -(xP_ - xN), (xR - xN), -U * (xc - xN)
    m21, m22, r2_ = -(yP_ - yN), (yR - yN), -U * (yc - yN)
    det = m11 * m22 - m12 * m21
    T2 = (r1_ * m22 - m12 * r2_) / det
    R_ = (m11 * r2_ - r1_ * m21) / det
    T1 = U + R_ - T2
    aP = yP_ - (P["LibShaftBlocks"][0] + LA["PillowT"])     # the tab: body face to screw
    bP = min(LA["ShimOD"] / 2, ty1 - yP_)      # CHANGED (review): the fulcrum at the shim's edge or the tab's end
    boltP = T2 * (aP + bP) / bP
    pLoN = (1 - Mat["ScaleTol"]) * LA["ShaftTorqueN"] * 1000.0 / (Mat["TorqueK"][1] * 3.0)
    pHiN = (1 + Mat["ScaleTol"]) * LA["ShaftTorqueN"] * 1000.0 / (Mat["TorqueK"][0] * 3.0)
    padA = math.pi * LA["ShimOD"] ** 2 / 4
    fx0, fx1, fy0, fy1, fT = LA["ShaftFoot"]
    STR["ShaftPlateM3"], STR["ShaftPlateM4"] = T1, boltP        # ADDED (review): for the Joints rows
    # the foot: a cantilever from the body's +y face, the pad's reaction at its centre, against 6061's allowable
    mFoot = R_ * (yR - (P["LibShaftBlocks"][0] + LA["PillowT"]))
    sFoot = mFoot / ((fx1 - fx0) * fT ** 2 / 6)
    okFt = sFoot <= Mat["AlYield"] / Mat["YieldSF"] + 1e-9
    bad += Say("15-113's pad foot (6061, %.1f thick, x %.2f..%.2f, out to y %.2f): the pad's %.0f N %.2f from the "
               "body's +y face, %.1f MPa at its root (<= %.0f)" % (
                   fT, fx0, fx1, fy1, R_, yR - (P["LibShaftBlocks"][0] + LA["PillowT"]), sFoot,
                   Mat["AlYield"] / Mat["YieldSF"]), okFt)
    sPad = R_ / padA
    okC = R_ >= 0.0 and T2 >= 0.0 and pLo >= boltP - 1e-9 and pLoN >= T1 - 1e-9 and sPad <= Mat["SoleYield"] / 1.5 + 1e-9
    bad += Say("15-113's supports at S2: the bore's uplift %.0f N (the largest of the compliance model's %.0f and %.0f "
               "and the simple beam's %.0f, plus a short stack's %.3f / c3 %.0f) at (%.1f, %.2f) on the -x M3 at (%.1f, "
               "%.2f), the +y tab's M4 at (%.2f, %.2f) and a compression-only shim pad (%.1f across at (%.2f, %.2f), "
               "on the foot): the M3 takes "
               "%.0f N against its least preload %.0f N (%.2f N.m, K %.2f, scale -%.0f %%), the M4 %.0f N, %.0f N with "
               "the tab's prying (body to screw %.2f, screw to shim edge %.1f), against %.0f N; the pad %.0f N, %.1f MPa "
               "on the MIC-6 sole (<= %.0f); x and y carry no S2 component, so the M4's x slot and the M3's %.1f hole "
               "float only across S2" % (
                   U, w0["p608"], w["p608"], rpS2, residS, residS / c3, xc, yc, xN, yN, xP_, yP_, LA["ShimOD"], xR,
                   yR, T1, pLoN, LA["ShaftTorqueN"],
                   Mat["TorqueK"][1], 100 * Mat["ScaleTol"], T2, boltP, aP, bP, pLo, R_, sPad, Mat["SoleYield"] / 1.5,
                   LA["ShaftHoleN"]), okC)
    # S1 or any reversal: a 61 N load down at the bore tips the plate the other way, unloading the pad; the screws'
    # shim washers hold the moment without gapping by the kern rule (M <= P_least x a / 4 each, a the washer's radius)
    dx_, dy_ = xP_ - xN, yP_ - yN
    dist = abs(dx_ * (yc - yN) - dy_ * (xc - xN)) / math.hypot(dx_, dy_)
    # CHANGED (review): S1's 608 load is uplift too; a load down at the bore comes only from a stack left long by the
    # fit's residual, resid / c3
    dn = residS / c3
    mRev = dn * dist
    mKern = pLoN * LA["ShimODN"] / 2 / 4 + pLo * LA["ShimOD"] / 2 / 4
    okK = mRev <= mKern + 1e-9
    bad += Say("15-113 under a load down at the bore (a stack left long by the fit's residual, %.0f N; S1 is uplift "
               "like S2), %.2f off the screws' line, is %.3f N.m; the two "
               "shim washers hold it without gapping by the kern rule, %.3f N.m (each least preload x its washer's "
               "radius / 4: M3 %.1f, M4 %.1f across); the pad unloads, so its shims are held to the plate's pad face "
               "with a dab of adhesive or tape, for location only (no bond is credited in any row)" % (
                   dn, dist, mRev / 1000.0, mKern / 1000.0, LA["ShimODN"], LA["ShimOD"]), okK)
    rP = T2
    # ADDED (storage lead): the M4's head seats on the tab clear of the body's +y face at the worst of CncTol
    hGap = (yP_ - FastData["M4"]["Shcs"][0] / 2) - (P["LibShaftBlocks"][0] + LA["PillowT"])
    yFl = (FastData["M4"]["Clear"] - 4.0) / 2        # CHANGED (review): the plate floats in y on the tab's hole
    okHd = hGap - LA["CncTol"] - yFl >= 0.2 - 1e-9
    bad += Say("15-113's M4 head (d %.1f) on its tab: %.2f off the body's +y face, %.2f at the worst of +-%.3f and the "
               "plate's +-%.2f float in y on the tab's hole (>= 0.2)" % (
        FastData["M4"]["Shcs"][0], hGap, hGap - LA["CncTol"] - yFl, LA["CncTol"], yFl), okHd)
    wRoot = min(tx1, P["LibShaftX"] + P["ShaftBlockW"] / 2) - tx0     # the tab's root along the body's +y face
    zF = wRoot * LA["ShaftFlangeT"] ** 2 / 6
    sFl = max(rP * aP, pLo * aP / 2) / zF
    okFl = sFl <= Mat["AlYield"] / Mat["YieldSF"] + 1e-9
    bad += Say("15-113's +y tab (6061, %.1f thick, %.2f wide): at its root by the body %.1f MPa, the larger of S2's "
               "%.0f N over %.1f and the screw's preload on the shim's inner edge (<= %.0f)" % (
                   LA["ShaftFlangeT"], wRoot, sFl, rP, aP, Mat["AlYield"] / Mat["YieldSF"]), okFl)
    # the M3 through the body: its tip and the sole's strip over the stack range (the head in the counterbore moves
    # with the plate): engaged = L - (the body's height from the head seat to its bottom) - the stack
    zSeat = LA["ShaftStep"] - LA["BaseT"]
    jsN = 0.5           # ISO 4762 M3 x 50: js15 (+-0.5) on the length
    eLoN = LN - jsN - zSeat - (gMax_ - LA["ShaftGap"])
    eHiN = LN + jsN - zSeat - (gMin - LA["ShaftGap"])
    eNeedN = Mat["StripSF"] * pHiN / (math.pi * 3.0 / 2.0 * 0.58 * Mat["SoleYield"]) + Mat["LeadIn"]["M3"]
    okN = eHiN <= SoleT + 1e-9 and eLoN >= eNeedN - 1e-9
    # ADDED (storage lead's gates): the -x face to block B2 at its lowest, and the hole's webs to that face and to
    # the reamed seat, each at the worst of SendCutSend CNC's +-CncTol; the hole's depth from each face in diameters
    ct = LA["CncTol"]
    b2 = [it for it in Moving(g, "lib", 1.0)[0] if it.Name == "BlockB2"]
    gB2 = LA["ShaftBodyX0"] - b2[0].Shape.BoundBox.XMax if b2 else 99.0
    rH = LA["ShaftHoleN"] / 2
    wFace = xN - rH - LA["ShaftBodyX0"]
    wBore = (xc - (LA["ShaftBoreD"] + H7Up[LA["ShaftBoreD"]]) / 2) - (xN + rH)
    zBot = SoleT + LA["ShaftGap"]
    dep = (LA["ShaftStep"] - zBot) / 2 / LA["ShaftHoleN"]
    sideN = (LA["ShaftHoleN"] - 2 * ct - 3.0) / 2      # the shank's room a side through the halves' worst offset
    offOk = sideN >= 0.02 - 1e-9
    okH = gB2 - ct >= P["MinGap"] - 1e-9 and wFace - ct >= HoleWallMetal - 1e-9 and \
        wBore - ct >= HoleWallMetal - 1e-9 and dep <= 8.0 + 1e-9 and offOk
    bad += Say("15-113's -x side: the face %.2f from block B2 at its lowest (%.2f at the worst of +-%.3f, >= MinGap "
               "%.1f); the %.1f hole's web %.2f to the face and %.2f to the reamed seat (%.2f and %.2f at the worst, "
               ">= %.1f); drilled from both faces, %.1f d deep each (SendCutSend's 8 d); the halves may be %.2f apart, "
               "the 3.0 shank keeps %.3f a side (>= 0.02)" % (gB2, gB2 - ct, ct, P["MinGap"], LA["ShaftHoleN"], wFace, wBore,
                                                 wFace - ct, wBore - ct, HoleWallMetal, dep, 2 * ct,
                                                 sideN), okH)
    bad += Say("15-113's -x M3 x %.0f: from the step in its top (z %.1f) down %.2f of body; over the stack %.3f..%.3f "
               "and js15 it engages %.2f..%.2f in the sole (tip at or inside the bottom: <= %.2f; strip / %.1f over the "
               "highest preload %.0f N at %.2f N.m needs %.2f)" % (
                   LN, LA["ShaftStep"], zSeat, gMin, gMax_, eLoN, eHiN, SoleT, Mat["StripSF"], pHiN,
                   LA["ShaftTorqueN"], eNeedN), okN)
    # the flange's room: every other fixed part at least MinGap away (the moving parts are swept with the rest)
    pl_ = [it for it in fixed if it.Name.startswith("ShaftBlockLib_y")]
    nearF = []
    if pl_:
        fb = pl_[0].Shape.common(Box(-1e3, 1e3, -1e3, 1e3, -1e3, SoleT + LA["ShaftGap"] + LA["ShaftFlangeT"] + 0.01))
        for it in fixed:
            if it.Name == pl_[0].Name or it.Name == "LibBasePlate" or it.Role == "zone" or not Near(fb, it.Shape, 5.0):
                continue
            nearF.append((Gap(fb, it.Shape), it.Name))
    nearF.sort()
    okR = not nearF or nearF[0][0] >= P["MinGap"] - 1e-9
    bad += Say("15-113's flange (tabs %s) to every other fixed part within 5: %s (>= MinGap %.1f; the moving parts "
               "and the worm wheel's swap path are in the travel sweep and the service paths)" % (
                   ", ".join("%s x %.1f..%.1f y %.1f..%.1f" % ((n_,) + b_) for n_, b_, _ in LA["ShaftTabs"]),
                   ", ".join("%s %.2f" % (n_, d_) for d_, n_ in nearF[:4]) or "none", P["MinGap"]), okR)
    # the fatigue row: an offset d at the 608 forces P = d / c3 into the shaft there, and the moment P (s3 - Ls) at the
    # high F608, fully reversed as the shaft turns, on top of the running bending (S1, also reversed); against 303's
    # endurance estimate / YieldSF (ASSUMED: Shigley Se' = 0.5 Sut with a ground-surface factor 0.9 and a size factor
    # 0.9 on Sut 515 MPa, ASTM A582 303 condition A, not read)
    Se = 0.5 * 515.0 * 0.9 * 0.9
    allowF = Se / Mat["YieldSF"]
    resid = LA["ShimStep"] + LA["FlangeFlat"]       # CHANGED (storage lead): the shim step plus the flange's flatness

    def SigImp(d_):
        return (d_ / c3) * abs(s3 - Ls) / Zs

    sRun = w1["sig"]
    sFit, sNo = SigImp(resid) + sRun, SigImp(wStack - SI.SoleFlatness) + sRun
    okF = sFit <= allowF + 1e-9
    bad += Say("library drive shaft fatigue (#503): fit, then tighten: the residual %.3f (the %.2f shim step and "
               "the flange's flatness %.3f, ASSUMED) forces %.1f MPa reversed, with the running %.1f MPa (S1) %.1f MPa, against %.0f MPa "
               "(303's endurance estimate %.0f MPa / %.1f, ASSUMED); for information, with no float (the seats' stack "
               "%.3f): %.0f MPa" % (resid, LA["ShimStep"], LA["FlangeFlat"], SigImp(resid), sRun, sFit, allowF, Se,
                                    Mat["YieldSF"], wStack - SI.SoleFlatness, sNo), okF)
    return out, bad


def WormStageChecks(g, fixed, refs, s2):
    """ADDED (#441): the worm stages' wheel pin, hold-down, axial location of both shafts, the crash bound (#446) and
    the service paths. s2 is the S2 torque on the wheel (N.m), from the worm stage section."""
    out, bad = [], 0

    def Say(s, ok=None):
        out.append("  " + s + ("" if ok is None else ("  ok" if ok else "  FAILED")))
        return 0 if ok is None or ok else 1

    byName = {it.Name: it for it in fixed}
    lam = math.atan(1.0 / P["WormPD"])
    rW = P["WheelOD"] / 2 - 1.5                  # wheel pitch radius: module 1, 50 teeth, PD 50 (OD 53)
    out.append("  Worm stage pin, hold-down and location (ADDED, #441)")
    # crash bound: every member's S2 row uses StallN; #446 bounds the Z float over the towers
    fb = SI.TowerLoads["FloatBoundN"]
    okB = LA["StallN"] >= fb - 1e-9 and Mat["StallN"] >= fb - 1e-9
    bad += Say("crash case: the Z float over the towers is bounded at %.0f N at trip + %.1f mm overtravel (%s); every "
               "S2 row is checked at %.0f N (library) and %.0f N (cartridge), at or above it" % (
                   fb, SI.TowerLoads["FloatBoundTravel"], SI.TowerLoads["FloatBoundBasis"], LA["StallN"],
                   Mat["StallN"]), okB)
    # wheel pin: double shear through the shaft
    tPin = P["RollPinShearN"] * P["ShaftD"] / 2 / 1000.0
    okP = tPin / s2 >= 1.5
    bad += Say("wheel pin (McMaster 91611A114, %.0f N double shear): holds %.1f N.m through the %.0f mm shaft against "
               "S2's %.2f N.m, %.1fx (>= 1.5)" % (P["RollPinShearN"], tPin, P["ShaftD"], s2, tPin / s2), okP)
    rh, rs = P["WheelHubD"] / 2, P["ShaftD"] / 2
    Say("    for information: the nylon hub bears on the pin at %.1f MPa mean under S2 (T / (d (R^2 - r^2)), the hub "
        "faced to %.1f long); an unbounded Z stall (%.0f N at a pad, SI.TowerLoads FaultDownN) puts %.1f N.m on the "
        "wheel, past the pin's %.1f: inspect after any crash (OperatingRules)" % (
            s2 * 1000.0 / (P["RollPinD"] * (rh ** 2 - rs ** 2)), P["WheelHubL"] - P["WheelHubFace"],
            SI.TowerLoads["FaultDownN"], SI.TowerLoads["FaultDownN"] * g["R"] / 1000.0, tPin))
    # hold-down: the worm's separating force at S2 (tangential force at the wheel's pitch radius, tan 20 deg / cos of
    # the lead angle), the stage's weight left out (it only helps)
    ft = s2 * 1000.0 / rW
    fr = ft * math.tan(math.radians(20.0)) / math.cos(lam)
    # the worm's uplift splits between its two 626s by lever (the worm's middle at u 0): the left 626's share goes to
    # the 2 joint inserts in the left wall, the rib 626's through the upper half to the motor wall and its 4 screws
    fL = WormFrames["lib"]
    cL, cR = fL["uL626"] + P["B626"][2] / 2, fL["uR626"] + P["B626"][2] / 2
    shL = cR / (cR - cL)
    nH, nJ = 4, 2
    tC = SI.TowerLoads["FaultDownN"] * g["R"] / 1000.0
    frC = tC * 1000.0 / rW * math.tan(math.radians(20.0)) / math.cos(lam)
    # the hold-down screws into M3 tapped in the 6061 sole: the internal thread's shear area pi d Le / 2 at 0.58 x
    # yield (as the spine base joints), Le the sole after its fly-cut less the lead-in, against the crash uplift
    leS = P["SoleTapLen"] - Mat["LeadIn"]["M3"]
    stripS = math.pi * 3.0 * leS / 2.0 * 0.58 * Mat["SoleYield"]     # CHANGED (#473): MIC-6
    # the studs: tapped into the sole down to StudTipUp over its bottom at its least thickness
    leJ = P["SoleMinT"] - P["StudTipUp"] - Mat["LeadIn"]["M3"]
    stripJ = math.pi * 3.0 * leJ / 2.0 * 0.58 * Mat["SoleYield"]
    aW = math.pi / 4 * (P["WasherOD"] ** 2 - (2 * P["JointClearR"]) ** 2)
    okH = frC * shL / nJ <= stripJ / Mat["StripSF"] and frC / nH <= stripS / Mat["StripSF"] and \
        frC * shL / nJ / aW <= Mat["PetgAllow"]
    bad += Say("hold-down: the worm's S2 separating force %.1f N (Ft %.1f N at r %.1f), %.0f N at an unbounded Z stall. "
               "Lower half to sole, 4 x M3 low head from above into M3 tapped in the MIC-6 sole (%.1f engaged after a "
               "fly-cut): strip %.0f N / %.1f = %.0f N per screw against %.0f N at the stall. Upper half: the left 626 takes "
               "%.0f %% of the uplift (by lever) into 2 M3 studs through both halves, tapped %.1f into the sole (tip "
               "%.1f over its bottom at %.1f thick, %d threads, %.1f engaged): strip %.0f N / %.1f = %.0f N against "
               "%.1f N each at S2 and %.0f N at the stall; the washer bears %.2f MPa on the step at the stall (PETG "
               "%.0f). The studs carry the uplift in tension through the nut on the step, so the joint holds without "
               "preload (creep relaxes it); fit the nuts snug, about 0.2 N.m. The rib 626's %.0f %% goes through the "
               "upper half to the split motor wall, whose halves the motor's 4 M3 screws join" % (
                   fr, ft, rW, frC, leS, stripS, Mat["StripSF"], stripS / Mat["StripSF"], frC / nH, 100 * shL,
                   P["SoleMinT"] - P["StudTipUp"], P["StudTipUp"], P["SoleMinT"],
                   int((P["SoleMinT"] - P["StudTipUp"]) / 0.5), leJ, stripJ, Mat["StripSF"], stripJ / Mat["StripSF"],
                   fr * shL / nJ, frC * shL / nJ, frC * shL / nJ / aW, Mat["PetgAllow"], 100 * (1 - shL)), okH)
    # worm thrust into the printed lip and shoulder; none reaches the motor
    a626 = math.pi * ((P["B626"][1] / 2) ** 2 - P["LipR626"] ** 2)
    okT = ft / a626 <= Mat["PetgAllow"]
    bad += Say("worm thrust: S2 %.1f N (the wheel's Ft) on the 626's outer ring, into the printed lip or shoulder "
               "(ring %.1f mm^2): %.2f MPa against PETG %.0f; the motor's bearings take no thrust (before #441 the "
               "worm's %.1f N went through the coupler into them)" % (ft, a626, ft / a626, Mat["PetgAllow"], ft), okT)
    Say("    for information: an unbounded Z stall pushes %.0f N, %.1f MPa on the ring" % (
        tC * 1000.0 / rW, tC * 1000.0 / rW / a626))
    # axial location: the gaps each shaft's spacers leave, read off the built parts
    for tw in ("Lib", "Cart"):
        def G_(a, b):
            return Gap(byName[tw + a].Shape, byName[tw + b].Shape)
        d1 = G_("DriveSpacerFace", "Bearing608WallLow")
        d2 = G_("DriveSpacerHub", "Bearing608WallHigh")
        c1 = G_("DriveSpacerFace", "Wheel")
        c2 = G_("DriveSpacerHub", "Wheel")
        w1 = G_("WormSpacerLeft", "Bearing626Left")
        w2 = G_("WormSpacerRib", "Bearing626Rib")
        k1 = G_("WormSpacerLeft", "Worm")
        k2 = G_("WormSpacerRib", "Worm")
        playD, playW = d1 + d2, w1 + w2
        # CHANGED (#498, CS4.4): as drawn 0.30; at worst (both spacers SpacerLenTol long) still 0.1 or more, so never
        # tight; the most shim rings a shaft takes (both short) to come back to 0.3
        tl = 2 * P["SpacerLenTol"]
        th = P["ShimRings"]["608"][2]
        nD = max(0, math.ceil((playD + tl - 0.3) / th - 1e-6))
        nW = max(0, math.ceil((playW + tl - 0.3) / th - 1e-6))
        okD = playD - tl >= 0.1 - 1e-6 and playD + tl - nD * th <= 0.3 + 1e-6 and c1 < 1e-6 and c2 < 1e-6
        okW = playW - tl >= 0.1 - 1e-6 and playW + tl - nW * th <= 0.3 + 1e-6 and k1 < 1e-6 and k2 < 1e-6
        sw = {n: byName[tw + n].Shape.BoundBox.XLength if tw == "Lib" else byName[tw + n].Shape.BoundBox.YLength
              for n in ("WormSpacerLeft", "WormSpacerRib")}
        tname = "library" if tw == "Lib" else "cartridge"
        bad += Say("%s drive shaft: cross-located at its two F608s (#481: through seats, each flange on its carrier's "
                   "cavity face stops that bearing moving outboard); spacers on the wheel's "
                   "face and hub end touch them, and leave %.2f and %.2f to the inner rings: end play %.2f as drawn, "
                   "%.2f..%.2f with the spacers' print tolerance (+-%.2f each; the carriers' and hub's own tolerances "
                   "add to it: a shaft still under 0.1 gets that spacer printed 0.1 shorter, never sanded); "
                   "over 0.3 (feelers at assembly), up to %d x %.1f shim rings %s (8 x 12, inside the 608's da 10..12) "
                   "bring it to 0.1..0.3 (#498)" % (tname, d1, d2, playD, playD - tl, playD + tl, P["SpacerLenTol"], nD,
                                                   th, P["ShimRings"]["608"][3]), okD)
        bad += Say("%s worm shaft: cross-located at its two 626s (left lip, rib shoulder); spacers %.1f and %.1f long, "
                   "%.2f and %.2f to the inner rings: end play %.2f as drawn, %.2f..%.2f with the print tolerance; "
                   "over 0.3, up to %d x %.1f shim rings %s (6 x 10, inside the 626's da 8.4..11) (#498)" % (
                       tname, sw["WormSpacerLeft"], sw["WormSpacerRib"],
                       w1, w2, playW, playW - tl, playW + tl, nW, th, P["ShimRings"]["626"][3]), okW)
    # CHANGED (#481, teardown C9): the 608 lip is gone; the F608's flange bears on the carrier's cavity face
    fOD, fT = P["F608Flange"]
    sr8, sr6 = P["ShimRings"]["608"], P["ShimRings"]["626"]
    okL = fOD - P["B608"][1] >= 2.0 and 2 * P["Spacer608"][1] <= 12.0 and 16.5 <= 2 * P["LipR626"] <= 16.6 and \
        8.4 <= 2 * P["Spacer626"][1] <= 11.0 and 10.0 <= sr8[1] <= 12.0 and 8.4 <= sr6[1] <= 11.0 and \
        sr8[0] <= 2 * P["Spacer608"][0] and sr6[0] <= 2 * P["Spacer626"][0]
    bad += Say("abutments: F608 flange %.1f x %.1f (McMaster 57155K629) on the carrier's cavity face round the 22 bore, "
               "a %.2f wide ring; its spacers %.1f OD under the 608's da max 12; 626 lip and shoulder holes %.1f "
               "between D2 16.5 and Da max 16.6, its spacers %.1f OD in da 8.4..11; the shim rings (#498) %.0f x %.0f "
               "in the 608's da 10..12 and %.0f x %.0f in the 626's da 8.4..11" % (
                   fOD, fT, (fOD - P["B608"][1]) / 2, 2 * P["Spacer608"][1], 2 * P["LipR626"],
                   2 * P["Spacer626"][1], sr8[0], sr8[1], sr6[0], sr6[1]), okL)
    # ADDED (#481): the flange's thrust on the 6061 carrier face. The wheel's axial force is the worm's tangential
    # force, at most the wheel's tangential force ft (tan(lead + friction) < 1 in a self-locking stage), so ft bounds
    # it; the unbounded crash's the same way. Ring area pi / 4 (OD^2 - 22^2)
    aF = math.pi / 4 * (fOD ** 2 - P["B608"][1] ** 2)
    okF = ft / aF <= Mat["AlYield"] / Mat["YieldSF"]
    bad += Say("F608 flange on the carrier face: S2 axial at most %.1f N (the wheel's Ft bounds it) on %.1f mm^2, "
               "%.2f MPa (<= %.0f, 6061); an unbounded Z crash %.0f N, %.1f MPa" % (
                   ft, aF, ft / aF, Mat["AlYield"] / Mat["YieldSF"], tC * 1000.0 / rW,
                   tC * 1000.0 / rW / aF), okF)
    # ADDED (#481, storage lead): each flange (OD 25 x 1.5, in the cavity) against the worm housing halves, as cut by
    # the carriers, the sole and every other fixed part but its own carrier, the shaft and its spacer
    for tw in ("Lib", "Cart"):
        for side in ("Low", "High"):
            brg = byName[tw + "Bearing608Wall" + side]
            fl_ = [f_ for f_ in brg.Shape.Faces if f_.Surface.__class__.__name__ == "Cylinder" and
                   abs(f_.Surface.Radius - fOD / 2) < 0.01]
            fb_ = fl_[0].BoundBox if fl_ else brg.Shape.BoundBox
            near_ = []
            for it in fixed:
                if it.Name == brg.Name or it.Role in ("belt", "zone") or it.Name.endswith("CommonShaft") or \
                        "DriveSpacer" in it.Name or "BearingCarrier" in it.Name:
                    continue
                if not Near(brg.Shape, it.Shape, 10.0):
                    continue
                near_.append((Gap(brg.Shape, it.Shape), it.Name))
            d_, w_ = min(near_ + [(99.0, "nothing within 10")])
            okN = d_ >= 0.5 - 1e-9
            bad += Say("%s F608 %s: flange (y or x %.2f..%.2f) to the nearest other fixed part %.2f (%s), the housing "
                       "halves and the sole among %d checked (>= 0.5)" % (
                           "library" if tw == "Lib" else "cartridge", side.lower(),
                           fb_.YMin if tw == "Lib" else fb_.XMin, fb_.YMax if tw == "Lib" else fb_.XMax, d_, w_,
                           len(near_)), okN)
    ko_, kb_ = ShaftPlateChecks(g, fixed)        # ADDED (#496)
    out += ko_
    bad += kb_
    # the turning parts on the library shaft beside 15-113 (its plate and its floating 608), less the shaft's end play
    # (storage lead, 2026-12-08: at least 0.5; the collar faces the seat's open 22 bore, so the block is farther)
    blk = [it for it in fixed if it.Name.startswith("ShaftBlockLib_y") or it.Name.startswith("Shaft608Lib_y")]
    playL = Gap(byName["LibDriveSpacerFace"].Shape, byName["LibBearing608WallLow"].Shape) + Gap(
        byName["LibDriveSpacerHub"].Shape, byName["LibBearing608WallHigh"].Shape)
    for nm_ in ("CollarDriveAB", "FlangePlainDriveAB"):
        if nm_ in byName and blk:
            dC, wC = min((Gap(byName[nm_].Shape, b.Shape), b.Name) for b in blk)
            okC = dC - playL >= LA["FloatGapMin"] - 1e-6
            bad += Say("library %s: %.2f from %s, %.2f at the worst end play %.2f (>= %.1f)" % (
                nm_, dC, wC, dC - playL, playL, LA["FloatGapMin"]), okC)
    # printed material round the stud holes (an exception to the 4.0 rule, storage lead) and to the 626 seat at the
    # split face, and under the hold-down heads (at least 4.0 of floor)
    wJ = P["LeftJointIn"] - P["JointClearR"]
    seat_ = min(math.hypot(0.0, v_) - P["JointClearR"] - P["B626"][1] / 2
                for tw_ in ("lib", "cart") for (u_, v_) in WormFrames[tw_]["joint"])
    fl = P["HFloor"] - SoleT - P["HoldPocketD"]
    okI = wJ >= 2.0 and seat_ >= 2.0 - 1e-6 and fl >= PC["MinPrintWall"] - 1e-6 and \
        P["StepW"] - max(P["LeftJointIn"], P["LeftJointInV1"]) >= P["WasherOD"] / 2 + 0.5
    bad += Say("printed: the stud holes leave %.1f to the left wall's faces (an exception to the %.1f rule: a clearance "
               "hole clamped in compression, no insertion pressure or pull-out; storage lead, 2026-12-08) and %.2f to "
               "the 626 seat at the split face (>= 2.0); the washers sit on %.1f x %.1f steps %.1f deep, %.1f inside "
               "their edges; the hold-down heads' pockets %.1f x %.2f deep leave %.2f of floor under each head "
               "(>= %.1f)" % (wJ, PC["MinPrintWall"], seat_, P["StepW"], P["StepW"], P["StepD"],
                              P["StepW"] - max(P["LeftJointIn"], P["LeftJointInV1"]) - P["WasherOD"] / 2,
                              2 * P["HoldPocketR"],
                              P["HoldPocketD"], fl, PC["MinPrintWall"]), okI)
    # the studs' tops (nut and washer on the step) under whatever passes over the housing's corners: the stud cut to
    # StudL stands from its tip to the step's face + washer + nut
    studTop = P["Hz"][1] - P["StepD"] + P["WasherT"] + P["NutH"]
    StudLen[0] = studTop - P["StudTipUp"]
    # ADDED (#501): the bought stud (P StudL) is the length the tip and the nut need
    bad += Say("studs bought to length (#501): Misumi FABS3-%d, %.1f long against the %.1f from the tip to the nut's "
               "top" % (P["StudL"], P["StudL"], StudLen[0]), abs(StudLen[0] - P["StudL"]) < 1e-6)
    nearS = []
    for tw in ("lib", "cart"):
        f_ = WormFrames[tw]
        for (u_, v_) in f_["joint"]:
            nut = Cyl(P["WasherOD"] / 2, P["Hz"][1] - P["StepD"], studTop, u_, v_)
            if f_["ang"]:
                nut.rotate(V(0, 0, 0), V(0, 0, 1), f_["ang"])
            nut.translate(V(f_["sx"], f_["wy"], 0))
            for st_ in (0.0, 0.25, 0.5, 0.75, 1.0):
                for it in Moving(g, "lib", st_)[0] + Moving(g, "cart", st_)[0] + fixed:
                    if it.Name.startswith(("Lib", "Cart")) and "Housing" in it.Name:
                        continue
                    if Near(nut, it.Shape, P["MinGap"] + 0.5):
                        nearS.append((Gap(nut, it.Shape), it.Name))
    dS = min(nearS) if nearS else (99.0, "nothing within 1.5")
    okSt = dS[0] >= P["MinGap"] - 1e-6
    bad += Say("studs: %.1f long (tip %.1f over the sole's bottom, top flush with the nut at z %.1f); the nut and washer "
               "on each step keep %.2f to %s over the towers' travel (>= %.1f)" % (
                   StudLen[0], P["StudTipUp"], studTop, dS[0], dS[1], P["MinGap"]), okSt)
    # service: the cartridge upper half lifts out with C and D run up; the library one needs cage A off
    up = byName["CartHousingUpper"].Shape
    others = [it for it in fixed + list(refs) if it.Group != "WormStageCart" and it.Role != "zone"]
    hits = set()
    for dz in (2.0, 9.5, 20.0, 30.0):
        s_ = up.copy()
        s_.translate(V(0, 0, dz))
        for it in others:
            if Overlap(s_, it.Shape) > 1e-3:
                hits.add(it.Name)
    okS = not hits
    bad += Say("service, cartridge: the upper half (its +x face trimmed to x %.2f, %.1f inside the spine's -x face, over "
               "its length) lifts 30 clear of every fixed part and reference, carriages C and D run up%s" % (
                   CartGeom(g)["SpineX"][0] - PC["ServiceTrimGap"], PC["ServiceTrimGap"],
                   "" if okS else ": blocked by " + ", ".join(sorted(hits))), okS)
    # ADDED (review): after the lift each half leaves sideways under the tubes (cartridge) or the spider's place
    # (library, cage A off): the first direction in which it travels 110 clear
    def Leave(shapes, lift, obst_):
        for nm_, d_ in (("-y", (0, -1, 0)), ("+y", (0, 1, 0)), ("-x", (-1, 0, 0)), ("+x", (1, 0, 0))):
            blk_ = set()
            for L_ in (10.0, 30.0, 50.0, 70.0, 90.0, 110.0):
                for sh_ in shapes:
                    s_ = sh_.copy()
                    s_.translate(V(d_[0] * L_, d_[1] * L_, lift))
                    blk_ |= set(it.Name for it in obst_ if Overlap(s_, it.Shape) > 1e-3)
            if not blk_:
                return nm_
        return None
    # the worm unit (worm, its shaft, 626s, spacers, coupler and motor, the motor's screws out) lifts 12 with the upper
    # half off; then, with the drive shaft drawn out, the wheel lifts 60 out of the cavity. Library: cage A off
    cageA = CageLiftNames("A") + ("CageLegA",)   # CHANGED (#482): the built cage and its loose legs
    unit = ("Worm", "WormShaft", "Bearing626Left", "Bearing626Rib", "WormSpacerLeft", "WormSpacerRib", "Coupler",
            "Motor17HS08")
    for tw in ("Lib", "Cart"):
        gone = set(tw + n for n in unit) | {tw + "HousingUpper"}
        obst = [it for it in fixed + list(refs) if it.Name not in gone and it.Role != "zone" and
                not (tw == "Lib" and it.Name.startswith(cageA))]
        hitsU = set()
        for dz in (5.0, 9.5, 12.0):
            for n in unit:
                s_ = byName[tw + n].Shape.copy()
                s_.translate(V(0, 0, dz))
                hitsU |= set(it.Name for it in obst if Overlap(s_, it.Shape) > 1e-3)
        okU = not hitsU
        bad += Say("service, %s: with the upper half off and the motor's 4 screws out, the worm and motor lift 12 as one "
                   "unit (the motor wall split at the worm axis, its pilot in half-bores)%s%s" % (
                       "library" if tw == "Lib" else "cartridge", " (cage A off)" if tw == "Lib" else "",
                       "" if okU else ": blocked by " + ", ".join(sorted(hitsU))), okU)
        # a hex key (r HoldKeyR) straight down to each hold-down head, the wheel in place
        f_ = WormFrames[tw.lower()]
        zh = P["Hz"][0] + P["HFloor"] - P["HoldPocketD"]
        keyObst = [it for it in obst if it.Name != tw + "HousingLower"]
        near_ = []
        for (u_, v_) in f_["hold"]:
            key = Cyl(P["HoldKeyR"], zh, P["Hz"][1] + 20.0, u_, v_)
            if f_["ang"]:
                key.rotate(V(0, 0, 0), V(0, 0, 1), f_["ang"])
            key.translate(V(f_["sx"], f_["wy"], 0))
            d_ = min((Gap(key, it.Shape), it.Name) for it in keyObst if Near(key, it.Shape, 10.0))
            near_.append(d_)
        okK = min(near_)[0] > 1e-6
        # each head over its tapped sole hole (SI.SoleHoles)
        sh_ = [(x, y) for x, y, k in SI.SoleHoles["Library" if tw == "Lib" else "Cartridge"] if k == "M3tap"]
        for (u_, v_) in f_["hold"] + f_["joint"]:
            a_ = math.radians(f_["ang"])
            xm = f_["sx"] + u_ * math.cos(a_) - v_ * math.sin(a_)
            ym = f_["wy"] + u_ * math.sin(a_) + v_ * math.cos(a_)
            if not any(abs(xm - x) < 0.05 and abs(ym - y) < 0.05 for x, y in sh_):
                okK = False
                near_.append((0.0, "no M3 tapped sole hole at %.2f, %.2f" % (xm, ym)))
        bad += Say("service, %s: a %.1f mm hex key straight down to each lower-half hold-down head, the upper half and "
                   "the worm unit out and the wheel in place: nearest %s%s" % (
                       "library" if tw == "Lib" else "cartridge", 2 * P["HoldKeyR"],
                       ", ".join("%.2f (%s)" % d_ for d_ in near_), " (cage A off)" if tw == "Lib" else ""), okK)
        # with the drive shaft drawn and its spacers out, the 4 screws out, the lower half lifts off its carriers
        # with the wheel inside it until its bottom clears the carriers' tops
        gone |= {tw + "Wheel", tw + "RollPin", tw + "CommonShaft", tw + "DriveSpacerFace", tw + "DriveSpacerHub"}
        carr = set(it.Name for it in fixed if it.Name.startswith(tw + "BearingCarrier"))
        obstL = [it for it in obst if it.Name not in gone and it.Name != tw + "HousingLower"]
        lo_ = byName[tw + "HousingLower"].Shape
        wh_ = byName[tw + "Wheel"].Shape       # CHANGED (review): the wheel rises with the lower half
        top_ = max(it.Shape.BoundBox.ZMax for it in fixed if it.Name in carr)
        rise = top_ - lo_.BoundBox.ZMin + 1.0
        worst = (99.0, "-")
        for dz in (1.0, 5.0, 10.0, 20.0, 30.0, 40.0, rise):
            for sh0 in (lo_, wh_):
                s_ = sh0.copy()
                s_.translate(V(0, 0, dz))
                for it in obstL:
                    if (sh0 is lo_ and it.Name in carr) or not Near(s_, it.Shape, 1.5):
                        continue
                    worst = min(worst, (Gap(s_, it.Shape), it.Name))
        dL = Leave([lo_, wh_], rise, [it for it in obstL if it.Name not in carr] + [byName[n] for n in carr])
        okL_ = worst[0] >= 1.0 - 1e-6 and dL is not None
        bad += Say("service, %s wheel swap: the shaft drawn out%s, the 4 hold-down screws out from above, the lower half "
                   "lifts %.1f off its carriers (their slots open at the bottom) with the wheel inside it: nearest %.2f "
                   "(%s) over the lift, the carriers' slots apart (>= 1.0); then it leaves toward %s%s" % (
                       "library" if tw == "Lib" else "cartridge", " (+y, cage B off too)" if tw == "Lib" else
                       " (+x, the control box lifted out)", rise, worst[0], worst[1], dL or "no side",
                       " (cage A off)" if tw == "Lib" else "", ), okL_)
    for tw in ("Lib", "Cart"):
        # the worm unit stays in place while the upper half comes off: it is an obstacle here
        obU = [it for it in fixed + list(refs) if it.Role != "zone" and it.Name != tw + "HousingUpper" and
               not (tw == "Lib" and it.Name.startswith(cageA))]
        dU = Leave([byName[tw + "HousingUpper"].Shape], 12.0, obU)
        okU_ = dU is not None
        bad += Say("service, %s: the upper half, lifted 12 (over the 626s), leaves toward %s%s" % (
            "library" if tw == "Lib" else "cartridge", dU or "no side", " (cage A off)" if tw == "Lib" else
            " (under the C and D tubes)"), okU_)
    lu = byName["LibHousingUpper"].Shape
    sp_ = [it for it in refs if it.Name == "CageBaseA"]
    if sp_:
        Say("service, library: the upper half sits %.1f under cage A's base ring (it needs 9.5 to clear the 626s): any "
            "library worm stage service lifts cage A off first (OperatingRules; ASSEMBLY.md)" % Gap(lu, sp_[0].Shape))
    # the pin's punch path from the left wall's access hole, outward along the pin, 22 mm of 2 mm tip
    for tw in ("lib", "cart"):
        f_ = WormFrames[tw]
        u0 = P["Hu"][0]
        tipL = P["RollPinL"] + 22.0      # CHANGED (review): the 30 mm pin and the punch's 22, outside the hole
        path = CylX(P["RollPinD"] / 2, u0 - tipL, u0 + 0.5, f_["pinV"], P["ShaftZ"])
        if f_["ang"]:
            path.rotate(V(0, 0, 0), V(0, 0, 1), f_["ang"])
        path.translate(V(f_["sx"], f_["wy"], 0))
        skip = CageLiftNames("A") + ("CageLegA",) if tw == "lib" else ()        # CHANGED (#482)
        blk_ = [it.Name for it in fixed + list(refs) if it.Group != "WormStage" + tw.capitalize()
                and not it.Name.startswith(skip) and it.Role != "zone" and Overlap(path, it.Shape) > 1e-4]
        ok_ = not blk_
        bad += Say("%s pin access: the 2 x 30 pin and a 2 mm punch, %.0f out from the left wall's hole on the pin's "
                   "axis, meet %s%s" % (
            "library" if tw == "lib" else "cartridge", tipL, ", ".join(blk_) if blk_ else "nothing",
            " (cage A off)" if tw == "lib" else ""), ok_)
    out.append("  Shafts bought to length (ADDED, #501): Misumi SSFR, 304 stainless, not hardened, g6, set-screw flats "
               "machined; the roll-pin holes still co-drilled")
    bad += ShaftFlats(fixed, Say, g, s2, fr)
    return out, bad


def ShaftFlats(fixed, Say, g, s2, frW):
    """ADDED (#501): each bought shaft's whole-mm length and its set-screw flats from the model (ShaftFlatPlan): a flat
    covers its hub, keeps FlatClear off every bearing, wheel and roll pin on the shaft, and the Misumi code follows
    (ShaftMisumi). Returns the number of failed checks."""
    byName = {it.Name: it for it in fixed}
    bad = 0
    for sname, hubs in ShaftFlatPlan:
        sh = byName[sname].Shape.BoundBox
        ax = max(range(3), key=lambda i: (sh.XLength, sh.YLength, sh.ZLength)[i])
        lo, hi = (sh.XMin, sh.YMin, sh.ZMin)[ax], (sh.XMax, sh.YMax, sh.ZMax)[ax]
        dia = round(min(sh.XLength, sh.YLength, sh.ZLength), 3)
        L = hi - lo
        whole = abs(L - round(L)) < 1e-6

        def Span(bb):
            return (bb.XMin, bb.YMin, bb.ZMin)[ax] - lo, (bb.XMax, bb.YMax, bb.ZMax)[ax] - lo

        def OnShaft(bb):
            # a part whose bore the shaft passes: its box holds the shaft's axis line in the two other directions
            c_ = [(sh.XMin + sh.XMax) / 2, (sh.YMin + sh.YMax) / 2, (sh.ZMin + sh.ZMax) / 2]
            mins, maxs = (bb.XMin, bb.YMin, bb.ZMin), (bb.XMax, bb.YMax, bb.ZMax)
            return all(mins[i] - 1e-6 <= c_[i] <= maxs[i] + 1e-6 for i in range(3) if i != ax) and \
                Span(bb)[1] > 0 and Span(bb)[0] < L
        keep = []
        for it in fixed:
            if it.Name != sname and re.search(r"(Bearing6|608|626|KFL|RollPin|Wheel$)", it.Name) and \
                    OnShaft(it.Shape.BoundBox):
                keep.append((Span(it.Shape.BoundBox), it.Name))
        flats, okF = [], whole
        for hub, flange, what, widen in hubs:
            hb = Span(byName[hub].Shape.BoundBox)
            if flange and widen != "free":     # the pulley's hub runs from the hub-side flange outward
                fb = Span(byName[flange].Shape.BoundBox)
                hb = (hb[0], fb[1]) if (fb[0] + fb[1]) < (hb[0] + hb[1]) else (fb[0], hb[1])
            hb = (max(hb[0], 0.0), min(hb[1], L))
            # the flat in whole mm: the span widened to whole mm, then up to widen more each way (or to the free
            # stretch's ends) where the keep-offs leave room
            a, b = math.floor(hb[0] + 1e-6), math.ceil(hb[1] - 1e-6)
            for _ in range(int(L) if widen == "free" else widen):
                if widen == "free" and b - a >= FlatMaxG:
                    break
                if all(not (a - 1 < k1 + FlatClear and k0 - FlatClear < a) for (k0, k1), _n in keep) and a - 1 >= 0:
                    a -= 1
                if all(not (b < k1 + FlatClear and k0 - FlatClear < b + 1) for (k0, k1), _n in keep) and b + 1 <= L:
                    b += 1
            clr = min([min(abs(a - k1), abs(k0 - b)) if (b <= k0 or a >= k1) else -1.0 for (k0, k1), _n in keep] or
                      [99.0])
            near = min(keep, key=lambda kk: min(abs(a - kk[0][1]), abs(kk[0][0] - b)))[1] if keep else "-"
            ok1 = a <= hb[0] + 1e-6 and b >= hb[1] - 1e-6 and clr >= FlatClear - 1e-6
            okF = okF and ok1
            flats.append((a, b, what, clr, near, ok1))
        code = "SSFR%d-%d-FC%d-G%d" % (dia, round(L), flats[0][0], flats[0][1] - flats[0][0])
        if len(flats) > 1:
            code += "-AG180-SFC%d-SG%d" % (flats[1][0], flats[1][1] - flats[1][0])
            okF = okF and flats[1][0] >= flats[0][1] + 2
        ShaftMisumi[sname] = (code, round(L), [(f[0], f[1], f[2]) for f in flats])
        # ADDED (#501, storage lead): every set screw lands wholly on its flat, with the end play and FlatPosTol
        play = 2 * P["EndPlayEach"] + 0.1 + FlatPosTol
        land, okLs = [], True
        for (hub, flange, what, widen), (fa, fb_, _w, _c, _n, _o) in zip(hubs, flats):
            hb = Span(byName[hub].Shape.BoundBox)
            kind = "worm" if hub.endswith("Worm") else "coupler" if "Coupler" in hub else "pulley"
            rule, off, d = SetScrew[kind]
            if rule == "ends":
                cs = [hb[0] + off, hb[1] - off]
            elif rule == "body":
                cs = [max(hb[0], 0.0) + P["CouplerSL"]]
            else:
                f_ = Span(byName[flange].Shape.BoundBox)
                h_ = (hb[0], f_[1]) if (f_[0] + f_[1]) < (hb[0] + hb[1]) else (f_[0], hb[1])
                cs = [h_[0] + d / 2, h_[1] - d / 2]          # the hub's two extreme screw places
            need = (min(cs) - d / 2 - play, min(max(cs) + d / 2 + play, L))
            # CHANGED (#501, review): a screw past the shaft's end fails; a flat that runs to the end covers the play
            onShaft = max(cs) + d / 2 <= L + 1e-6
            okL = fa <= need[0] + 1e-6 and fb_ >= need[1] - 1e-6 and onShaft
            extra = ""
            if kind == "coupler":       # the shaft in the hub's bore: past the screw's far edge, short of the jaws
                eng = L - max(hb[0], 0.0)
                okE = P["CouplerSL"] + d / 2 <= eng + 1e-6 and eng <= P["CouplerLTB"] + 1e-6
                okL = okL and okE
                extra = " (the shaft %.2f into the hub's %.2f bore, the screw's far edge at %.2f)" % (
                    eng, P["CouplerLTB"], P["CouplerSL"] + d / 2)
            okLs = okLs and okL
            land.append("%s %.1f..%.1f in %d..%d%s%s" % (kind, need[0], need[1], fa, fb_, extra,
                                                       "" if onShaft else " SCREW PAST THE SHAFT'S END"))
        bad += Say("%s set screws (the screw's width + the end play and the flat's place, %.1f each side): %s" % (
            sname, play, "; ".join(land)), okLs)
        # ADDED (#501, storage lead): strength at the flats and at the roll-pin hole, S2 torque and bending, 304 at
        # Mat CommonShaftYield / YieldSF; the crash torque reported without a gate
        common = sname.endswith("CommonShaft")
        T = s2 * 1000.0 if common else P["MotorTorqueNcm"] * 10.0      # N.mm: the wheel's S2, or the motor's hold
        sups = sorted(((k0 + k1) / 2) for (k0, k1), n_ in keep if re.search(r"(Bearing6|608|626|KFL)", n_))

        def Mom(x, F, pL):
            # the bending moment at x from F at pL on the supports sups, the shaft continuous over them (the
            # redundant interior reactions from zero deflection at each, by the simply supported span's deflection
            # formula; EI cancels). A load past the end supports (overhung) on two supports is statically determinate
            sp = sorted(sups)
            if pL < sp[0] or pL > sp[-1]:
                sA = sp[-1] if pL > sp[-1] else sp[0]
                sB = sp[-2] if pL > sp[-1] else sp[1]
                if len(sp) > 2:
                    raise ValueError("ShaftFlats: an overhung load on more than two supports is not modelled")
                if min(sA, pL) <= x <= max(sA, pL):
                    return F * abs(pL - x)
                if min(sA, sB) <= x <= max(sA, sB):
                    return F * abs(pL - sA) * abs(x - sB) / abs(sA - sB)
                return 0.0
            a0, Lt = sp[0], sp[-1] - sp[0]

            def Dfl(Fp, ap, xx):          # simply supported span Lt, point load Fp at ap from a0, deflection at xx
                bp = Lt - ap
                if xx <= ap:
                    return Fp * bp * xx * (Lt * Lt - bp * bp - xx * xx) / (6 * Lt)
                x2 = Lt - xx
                return Fp * ap * x2 * (Lt * Lt - ap * ap - x2 * x2) / (6 * Lt)
            mid = sp[1:-1]
            n_ = len(mid)
            Amat = [[Dfl(1.0, mj - a0, mi - a0) for mj in mid] for mi in mid]
            bvec = [Dfl(F, pL - a0, mi - a0) for mi in mid]
            for c_ in range(n_):                                 # Gauss-Jordan on the small system
                piv = max(range(c_, n_), key=lambda r_: abs(Amat[r_][c_]))
                Amat[c_], Amat[piv], bvec[c_], bvec[piv] = Amat[piv], Amat[c_], bvec[piv], bvec[c_]
                for r_ in range(n_):
                    if r_ != c_:
                        k_ = Amat[r_][c_] / Amat[c_][c_]
                        Amat[r_] = [u_ - k_ * v_ for u_, v_ in zip(Amat[r_], Amat[c_])]
                        bvec[r_] -= k_ * bvec[c_]
            Rm = [bvec[k] / Amat[k][k] for k in range(n_)]
            RA_ = (F * (sp[-1] - pL) - sum(r_ * (sp[-1] - m_) for r_, m_ in zip(Rm, mid))) / Lt
            m = RA_ * (x - a0) if x >= a0 else 0.0
            for r_, m_ in zip(Rm, mid):
                if x > m_:
                    m += r_ * (x - m_)
            if x > pL:
                m -= F * (x - pL)
            return abs(m) if a0 <= x <= sp[-1] else 0.0
        if common:
            pul = Span(byName[hubs[0][0]].Shape.BoundBox)
            F, pL = 2 * LibRunS2(g), (pul[0] + pul[1]) / 2
        else:
            wm = Span(byName[hubs[0][0]].Shape.BoundBox)
            F, pL = frW, (wm[0] + wm[1]) / 2
        aS = Mat["CommonShaftYield"] / Mat["YieldSF"]
        rows = []
        for (fa, fb_, what, _c, _n, _o) in flats:
            M = max(Mom(x_ * 0.5, F, pL) for x_ in range(int(2 * fa), int(2 * fb_) + 1))
            dR = dia - FlatDepth
            sv = math.sqrt((32 * M / (math.pi * dR ** 3)) ** 2 + 3 * (16 * T / (math.pi * dR ** 3)) ** 2)
            rows.append(("flat %d..%d" % (fa, fb_), M, sv))
        pins = [Span(it.Shape.BoundBox) for it in fixed if it.Name.endswith("RollPin") and OnShaft(it.Shape.BoundBox)]
        crash = ""
        for pn_ in pins:
            xp = (pn_[0] + pn_[1]) / 2
            M = Mom(xp, F, pL)
            sv = PinKt * math.sqrt((32 * M / (math.pi * dia ** 3)) ** 2 + 3 * (16 * T / (math.pi * dia ** 3)) ** 2)
            rows.append(("roll-pin hole at %.1f (x%.0f)" % (xp, PinKt), M, sv))
            tC_ = SI.TowerLoads["FaultDownN"] * g["R"]          # N.mm, the unbounded Z stall (#441)
            crash = "; for information, no gate: the unbounded crash's %.1f N.m gives %.0f MPa at the pin hole" % (
                tC_ / 1000.0, PinKt * math.sqrt(3) * 16 * tC_ / (math.pi * dia ** 3))
        okS = all(r_[2] <= aS + 1e-9 for r_ in rows)
        bad += Say("%s strength at S2 (torque %.0f N.mm %s; bending from %.0f N at %.1f%s): %s; allowable %.0f (304 at %.0f "
                   "/ %.1f)%s" % (sname, T, "on the wheel" if common else "(the motor's holding torque)", F, pL,
                                 ", 2 x the library's S2 run, the larger, for both towers" if common else
                                 ", the worm's S2 separating force",
                                 "; ".join("%s %.0f N.mm, %.1f MPa" % r_ for r_ in rows), aS,
                                 Mat["CommonShaftYield"], Mat["YieldSF"], crash), okS)
        bad += Say("%s: %.1f long (%s), %.0f mm; flats %s; Misumi %s%s" % (
            sname, L, "whole mm" if whole else "NOT whole mm: Misumi SSFR lengths are whole mm", dia,
            "; ".join("%d..%d from the %s end over %s, %.1f off %s (>= %.1f)" % (
                f[0], f[1], "low", f[2], f[3], f[4], FlatClear) for f in flats), code,
            "" if code in ShaftMisumiRead else " (not the code read on 2026-12-09: check at order)"), okF)
    return bad


def CageLiftNames(key):
    """ADDED (#482): the name prefixes of cage 'key''s lift-off unit (top and base rings, rods, the thumb screw)."""
    return ("CageRing" + key, "CageBase" + key, "CageRod" + key, "CageKey" + key, "CageThumb" + key)


# ADDED (#482): a cage's designed seats on the tower (fixed part, cage part): the tab on the head plate, the base
# ring's peg in its fin socket (0.3 a side); the MinGap test skips them and CageLiftChecks reports them
CageSeats = {("LibHeadPlate", "CageRingA"), ("LibHeadPlate", "CageRingB"), ("CageSocketA", "CageBaseA"),
             ("CageSocketB", "CageBaseB"), ("CageSocketA", "CageThumbA"), ("CageSocketB", "CageThumbB")}


def _LiftSweep(sh, z0, z1, L):
    """The volume a prism (plan constant from z0 to z1) sweeps when lifted by L: the same plan from z0 to z1 + L."""
    m = FreeCAD.Matrix()
    m.move(V(0, 0, -z0))
    s = sh.copy()
    s.transformShape(m)
    k = (z1 - z0 + L) / (z1 - z0)
    sc = FreeCAD.Matrix()
    sc.scale(1.0, 1.0, k)
    s = s.transformGeometry(sc)
    s.translate(V(0, 0, z0))
    return s


def CageLiftChecks(g, fixed, refs):
    """ADDED (#482, C10 reviewer fix): each cage (rings and rods as one unit, the thumb screw out) lifted from seated
    to +CG Lift, as a swept volume (each prism of its parts from its bottom to its top + Lift), against every fixed part
    (the beam arms and holders, 15-14, the StorageTie, the fin), the C and D tubes, the other cage and its legs, and
    both towers' moving parts at five library and two cartridge states: no overlap (> 0.01 mm^3) and at least CG LiftGap
    (LiftGapBeam to the beam arms and holders) to every part a prism is not seated on (CHANGED, #482 storage lead: the
    gate was overlap only), so no rod or ring stands under a beam arm, the head plate or a tie in plan. Reported: the nearest part to each sweep and each seat's gap; the rods' place against the pad; the key rods
    against a mask seated 120 deg off."""
    # CHANGED (#482, second review): the cage leaves the machine forward, over the front top member, so it is swept up
    # to the exit lift (its base ring LiftGap over the front top member's top, tools/enclosure_interface.py), at least
    # CG Lift
    import enclosure_interface as E
    # the lift is counted from the cage's lowest point (its peg's tip), not the base ring
    zLow = min(it.Shape.BoundBox.ZMin for it in refs if it.Name.startswith(CageLiftNames("A") + CageLiftNames("B"))
               and getattr(it, "Lift", None))
    lExit = E.MemberBands["front"]["top"][1] + CG["LiftGap"] - zLow
    lUse = max(CG["Lift"], lExit)
    out, bad = ["Library cages (#482): lift-off as one unit, seated to +%.1f (the exit lift)" % lUse], 0
    states = [("lib", t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)] + [("cart", 0.0), ("cart", 1.0)]
    mv = []
    for tw, t in states:
        mv += [(it, "%s t %.2f" % (tw, t)) for it in Moving(g, tw, t)[0]]
    for key in ("A", "B"):
        unit = [it for it in refs if it.Name.startswith(CageLiftNames(key))]
        sweeps = []
        for it in unit:
            for pr_ in getattr(it, "Lift", []):
                sh, z0, z1 = pr_[:3]
                if sh.isNull() or sh.Volume < 1e-6:
                    continue
                # CHANGED (#482, storage lead): each prism names the parts it is seated on (its 4th field), the
                # only parts it may come nearer than LiftGap to
                sweeps.append((it.Name, _LiftSweep(sh, z0, z1, lUse), pr_[3] if len(pr_) > 3 else set()))
        own = set(it.Name for it in unit)
        others = [(it, "fixed") for it in fixed] + [(it, "ref") for it in refs if it.Name not in own and
                                                      it.Role != "zone"] + mv
        hits, near, nearB = [], (1e9, ""), (1e9, "")
        for nm, sw, seats in sweeps:
            for it, st in others:
                # the cage lifts off its own loose legs (they carry the base ring's far side): seated
                if it.Name in seats or it.Name.startswith("CageLeg" + key):
                    continue
                beam = it.Name.startswith("Beam")
                need = CG["LiftGapBeam"] if beam else CG["LiftGap"]
                if not Near(sw, it.Shape, need + 1.0):
                    continue
                v = Overlap(sw, it.Shape)
                if v > 0.01:
                    hits.append("%s/%s %.2f mm^3 (%s)" % (nm, it.Name, v, st))
                    continue
                d = Gap(sw, it.Shape)
                if d < need - 1e-6:
                    hits.append("%s to %s %.2f, under %.1f (%s)" % (nm, it.Name, d, need, st))
                if beam and d < nearB[0]:
                    nearB = (d, "%s to %s, %s" % (nm, it.Name, st))
                if not beam and d < near[0]:
                    near = (d, "%s to %s, %s" % (nm, it.Name, st))
        bad += len(hits)
        top = max(sw.BoundBox.ZMax for nm, sw, seats in sweeps)
        nTxt = ("%.2f (%s)" % near) if near[1] else "none within %.1f" % (CG["LiftGap"] + 1.0)
        bTxt = ("%.2f (%s)" % nearB) if nearB[1] else "none within %.1f" % (CG["LiftGapBeam"] + 1.0)
        out.append("  cage %s (%d parts, %d prisms), swept to z %.1f, gate %.1f (%.1f to the beam arms and holders): "
                   "%s; nearest %s, to a beam part %s" % (
                       key, len(unit), len(sweeps), top, CG["LiftGap"], CG["LiftGapBeam"],
                       "ok" if not hits else "FAILED: " + "; ".join(hits[:12]), nTxt, bTxt))
        out.append("    guidance: only the base ring's peg in its fin socket (0.30 a side) guides the first %.1f of the "
                   "lift; past it nothing guides the cage, so the gate assumes a straight lift" % (
                       CG["SocketZ"][1] - CG["SocketHoleZ0"]))
        for a, b in sorted(CageSeats):
            if b.endswith(key):
                sa = [it for it in fixed if it.Name == a][0].Shape
                sb = [it for it in refs if it.Name == b][0].Shape
                ov = Overlap(sa, sb)       # CHANGED (#482 review): a seat that overlaps fails
                bad += 0 if ov <= 0.01 else 1
                out.append("    seat %s on %s: gap %.2f, overlap %.3f mm^3 (designed contact, at most 0.01): %s" % (
                    b, a, Gap(sa, sb), ov, "ok" if ov <= 0.01 else "FAILED"))
        # ADDED (#482 review): the thumb screw's head (it is out for the lift, so it has no sweep) keeps LiftGap to
        # everything but its socket, seated
        th_ = [it for it in refs if it.Name == "CageThumb" + key][0]
        tn = (1e9, "")
        for it, st in [(it, "fixed") for it in fixed] + [(it, "ref") for it in refs if it.Role != "zone"] + mv:
            if it.Name in ("CageSocket" + key, th_.Name) or not Near(th_.Shape, it.Shape, CG["LiftGap"] + 1.0):
                continue
            d = Gap(th_.Shape, it.Shape)
            if d < tn[0]:
                tn = (d, "%s, %s" % (it.Name, st))
        okT = tn[0] >= CG["LiftGap"] - 1e-6
        bad += 0 if okT else 1
        out.append("    thumb screw head, seated: nearest %s (gate %.1f): %s" % (
            ("%.2f (%s)" % tn) if tn[1] else "none within %.1f" % (CG["LiftGap"] + 1.0), CG["LiftGap"],
            "ok" if okT else "FAILED"))
        # ADDED (#482 review): retention under CG RetainN up on the cage (over the tower stall, LA StallN): the peg
        # hangs on the lock screw in double shear between the socket's walls
        F = CG["RetainN"]
        d3 = CG["M3Minor"]
        tauS = F / (2 * math.pi * d3 ** 2 / 4)
        allS = 0.58 * CG["LockYield"] / Mat["YieldSF"]
        r_, hl = CG["PegR"], CG["LockHole"]
        # CHANGED (#482, second review): the exact net section (the circle less the cross hole's band |y| < hl / 2),
        # and its tension runs across the printed layers: 0.5 x PetgAllow, as the shear-out line
        a_ = hl / 2
        aNet = math.pi * r_ ** 2 - 2 * (a_ * math.sqrt(r_ ** 2 - a_ ** 2) + r_ ** 2 * math.asin(a_ / r_))
        sNet = F / aNet
        e_ = CG["LockZ"] - hl / 2 - CG["PegZ"]
        aOut = 2 * e_ * 2 * math.sqrt(r_ ** 2 - (hl / 2) ** 2)
        tOut = F / aOut
        pr, pa = CG["Peg"][key]
        px_, py_ = _Polar(g["Col"][key][0], g["Col"][key][1], pr, pa)
        sxb = CG["Socket"][key][0] - CG["LockBoss"][1]          # CHANGED (#494): the -x wall counts its boss
        wl = (px_ - r_ - 0.3) - sxb
        wr = (sxb + CG["LockL"]) - (px_ + r_ + 0.3)
        sBr = F / (3.0 * (wl + wr))
        mT = F * abs(py_ - CG["SocketScrew"][key]) / 1000.0
        # CHANGED (#482, second review): the lip bears over the socket's upper part only, from the screw's height to
        # the top (hU), as a triangle: its resultant at 2/3 hU from the screw, its peak twice the mean
        hU = CG["SocketZ"][1] - CG["SocketScrewZ"]
        rLip = mT * 1000.0 / (2.0 / 3.0 * hU)
        sLip = 2 * rLip / (LA["FinT"] * hU)
        allP = Mat["PetgAllow"]
        okR = (F > LA["StallN"] and tauS <= allS and sNet <= 0.5 * allP and tOut <= 0.5 * allP and sBr <= allP and
               sLip <= allP and wl >= 2.0 - 1e-6 and wr >= 2.0 - 1e-6)
        bad += 0 if okR else 1
        out.append("    retention at %.0f N up (over the %.0f N tower stall): the M3 x %.0f lock screw in double shear %.1f "
                   "MPa (<= %.0f, A2-50 ASSUMED); the PETG peg (r %.1f) across its %.1f hole, net %.2f mm^2 (exact), "
                   "%.1f MPa across the layers (<= %.0f, 0.5 x %.0f), its shear-out under the hole (%.2f deep) %.1f MPa "
                   "(<= %.0f); the socket's walls (%.2f and %.2f of thread, at least 2.0) in bearing %.1f MPa; the "
                   "turning moment on the socket %.2f N.m about its screw, taken by the lip on the fin's edge over the "
                   "socket's upper %.1f (a triangle): %.0f N, peak %.1f MPa (<= %.0f): %s" % (
                       F, LA["StallN"], CG["LockL"], tauS, allS, r_, hl, aNet, sNet, 0.5 * allP, allP, e_, tOut,
                       0.5 * allP, wl, wr, sBr, mT, hU, rLip, sLip, allP, "ok" if okR else "FAILED"))
        # the rods against the pad and the mask's passes
        cx, cy = g["Col"][key]
        rods = CageRods(g, key)
        rin = min(math.hypot(x - cx, y - cy) - CG["RodD"] / 2 for nm, x, y, k in rods if k == "guide")
        ok = rin >= 59.5 - 1e-6
        bad += 0 if ok else 1
        out.append("    guide rods' inner faces at r %.2f (>= 59.5, the pad r %.1f): %s" % (
            rin, P["LibPadR1"], "ok" if ok else "FAILED"))
        # C11: a mask seated 120 deg off (label ear at 30 or 150) meets a key rod; seated right (270) it meets none
        res = []
        for a in SI.LabelSeatings:
            ear = Part.Face(Part.makePolygon([V(x, y, 0) for x, y in SI.LabelEarCorners(cx, cy, a)] +
                                             [V(*SI.LabelEarCorners(cx, cy, a)[0], 0)])).extrude(V(0, 0, 1))
            keys = [Cyl(CG["RodD"] / 2, -1.0, 2.0, x, y) for nm, x, y, k in rods if k == "key"]
            guide = [Cyl(CG["RodD"] / 2, -1.0, 2.0, x, y) for nm, x, y, k in rods if k == "guide"]
            onKey = any(Overlap(ear, k_) > 1e-6 for k_ in keys)
            onGuide = min(Gap(ear, r_) for r_ in guide)
            res.append((a, onKey, onGuide))
        okK = all(onKey == (abs(a - SI.Item["LabelAngle"]) > 1e-6) for a, onKey, _ in res) and \
            all(gd > 0.0 for a, _, gd in res if abs(a - SI.Item["LabelAngle"]) < 1e-6)
        bad += 0 if okK else 1
        out.append("    key rods (C11): the label ear at %s: %s" % (
            ", ".join("%.0f %s" % (a, "stops on a key" if k_ else "passes (%.2f to a guide rod)" % gd)
                      for a, k_, gd in res), "ok" if okK else "FAILED"))
    # ADDED (#482 review), CHANGED (second review): the exit path. A cage freed from its column (its base ring LiftGap
    # over the beam parts and a full stack at S0) still stands between the top members (h 400..420) and the side 2040s,
    # with C's legs and StorageCeiling on its +x: it cannot be carried off sideways. Two ways were weighed: (a) lift on
    # until the base ring is LiftGap over the front top member and carry the cage out forward through the tent's F-STO
    # flap (tools/enclosure_interface.py StorageFlap), the gantry at Y_MIN; (b) set it down inside the frame. (b) needs
    # a free floor spot west of the strip that no generator models, measured, plus the same gantry band for the carry to
    # it; (a) needs only the band in front of the cage, which a rear park leaves open, so (a) is the path. Gated: the
    # carry's volume (the cage's plan swept forward past the frame's front outer face, at the exit lift) against the
    # front top member's top, the side 2040s (the cage's X inside the inner plan), the F-STO flap's X span, and every
    # part of both towers; reported OWED: the gantry band (GantryTallTop, ASSUMED) over that volume, with no park set
    # (ParkPosition, owed)
    warnG = 0
    mvT = [it for it, st in mv]
    for key in ("A", "B"):
        cx, cy = g["Col"][key]
        unit = [it for it in refs if it.Name.startswith(CageLiftNames(key)) and getattr(it, "Lift", None)]
        bb = unit[0].Shape.BoundBox
        for it in unit[1:]:
            bb.add(it.Shape.BoundBox)
        inside = [it for it in fixed if it.Name.startswith("Beam") and ("Library" + key) in it.Name]
        topIn = max([it.Shape.BoundBox.ZMax for it in inside] + [P["S0"]])
        lFree = topIn + CG["LiftGap"] - bb.ZMin
        z0c, z1c = bb.ZMin + lExit, bb.ZMax + lExit
        yFront = E.Frame["OuterY"][0] - (bb.YMax - bb.YMin) - CG["LiftGap"]
        carry = Box(bb.XMin, bb.XMax, yFront, bb.YMax, z0c, z1c)
        xs = (E.StripLeftX + bb.XMin, E.StripLeftX + bb.XMax)
        hitC = sorted(set(it.Name for it in fixed + [r for r in refs if r.Role != "zone" and r not in unit] + mvT
                          if not it.Name.startswith(CageLiftNames(key)) and Near(carry, it.Shape, CG["LiftGap"])))
        okM = z0c - E.MemberBands["front"]["top"][1] >= CG["LiftGap"] - 1e-6
        okX = E.Frame["InnerX"][0] <= xs[0] and xs[1] <= E.Frame["InnerX"][1]
        okF = E.StorageFlap["X"][0] <= xs[0] and xs[1] <= E.StorageFlap["X"][1]
        ok = okM and okX and okF and not hitC
        bad += 0 if ok else 1
        out.append("  cage %s exit (tools/enclosure_interface.py): freed at a lift of %.1f (its lowest point, the peg's tip, %.1f over %.1f: the "
                   "beam parts and a full stack at S0 %.1f), but then it stands between the top members and the side "
                   "2040s; it leaves forward: lifted %.1f, its lowest point %.1f over the front top member's top (h %.0f), "
                   "its top at z %.1f, carried out over the front top member through the open F-STO flap (X %.1f..%.1f) "
                   "to y %.1f; its machine X %.1f..%.1f inside the inner plan, clear of the side 2040s (h %.0f..%.0f), "
                   "within F-STO's span; the carry volume %.1f or more off every part of both towers: %s" % (
                       key, lFree, CG["LiftGap"], topIn, P["S0"], lExit, z0c - E.MemberBands["front"]["top"][1],
                       E.MemberBands["front"]["top"][1], z1c, E.StorageFlap["X"][0], E.StorageFlap["X"][1], yFront,
                       xs[0], xs[1], E.SideRailBand[0], E.SideRailBand[1], CG["LiftGap"],
                       "ok" if ok else "FAILED: %s%s%s%s" % ("" if okM else "under the front member; ",
                                                            "" if okX else "outside the inner plan; ",
                                                            "" if okF else "outside F-STO; ",
                                                            ", ".join(hitC))))
        if z1c > E.TopMemberTop and z0c < E.GantryTallTop:
            warnG += 1
            out.append("    OWED: the carry volume (h %.1f..%.1f) crosses the gantry band, h %.0f (TopMemberTop) to %.0f "
                       "(GantryTallTop, ASSUMED), where the X beam, carriages and chains may stand anywhere over the "
                       "inner plan, and no park is set (ParkPosition, owed): the cage leaves only with the gantry at "
                       "Y_MIN (rear), the head moved in X off the library (over the control box side) and at Z0, and "
                       "the X beam's front face behind y %.1f (the cage's back edge + %.1f); that face's y at Y_MIN is "
                       "owed  WARNING" % (z0c, z1c, E.TopMemberTop, E.GantryTallTop, bb.YMax + CG["LiftGap"],
                                          CG["LiftGap"]))
    out.append("  operating rule: lift a cage only with column A unloaded (rule 23; B too, or its stack under the "
               "base ring's lift), its thumb screw out, the gantry parked as above, the F-STO flap open")
    out.append("")
    return out, bad, warnG


def LibRunS2(g):
    """ADDED (#439): the largest library run tension under S2, for the clamp: the preload's upper bound, the stall and
    the heavier side's hanging weight (conservative: all on one end)."""
    w = max(sum(Weight(it) for it in LibCarriage(g, k, g["LibPMin"]) if it.Role != "belt") for k in "AB")
    return LA["BeltT0"] + LA["BeltTol"] + LA["StallN"] + w + LA["StackN"]


def TabJoint(g, key):
    """ADDED (#439): the tab-to-plate joint: the farthest screw's tension (N) from the run's S2 pull at the belt plane,
    the lever (mm) from the tab's joint face to the belt plane, and the screws' z offsets from the tab's centre."""
    c = LibCarriageY(key)
    face = LA["BiasY1"] if key == "A" else c["plateIn"]
    lev = abs(LA["LoopY"] - face)
    n, p = LA["TabScrewN"], LA["TabScrewPitch"]
    zs = [(i - (n - 1) / 2.0) * p for i in range(n)]
    arms = [LA["TabH"] / 2 + z for z in zs]          # from the tab's bottom edge, the pivot
    m = LibRunS2(g) * lev
    return m * max(arms) / sum(a * a for a in arms), lev, zs


def TensionChecks(g, fixed):
    """ADDED (#439): the library take-up at the idler cheeks, the preload's setting, both belt clamps (toothed racks:
    no credit for a bond or friction), the draw screws, the frequency method's targets and the bottom idler's fit with
    the cartridge housing."""
    out, bad, warn = [], 0, 0

    def L(s=""):
        out.append(s)

    L("Belt tension and clamps (ADDED, #439; docs/storage/BELT_TENSION.md)")
    ea0, ea1 = LA["BeltEA"]
    loop = g["LoopLen"]["lib"]
    tu = LA["IdlerTakeUp"]
    dl = 2 * tu
    need = max(LA["TakeUpMin"], LA["BeltPitch"] + LA["CreepReserve"])
    ok = dl >= need - 1e-9
    bad += 0 if ok else 1
    L("  library take-up: the idler yoke rises up to %.2f on its draw screws, %.2f of loop (2 upper spans, vertical); "
      "need %.1f (one tooth %.1f + creep reserve %.1f, and #439's 4.0) %s" % (
          tu, dl, need, LA["BeltPitch"], LA["CreepReserve"], "ok" if ok else "FAILED"))
    for ea in (ea0, ea1):
        k = ea / loop
        L("    EA %.0f N (3682N1's modulus not read, bench step BELT_TENSION.md): %.1f N per mm of loop, %.1f N per tooth; "
          "from slack to %.0f N %.2f mm; reserve after the worst tooth %.1f N" % (
              ea, k, k * LA["BeltPitch"], LA["BeltT0"], LA["BeltT0"] / k, (dl - LA["BeltPitch"]) * k))
    pitchM3 = 0.5
    nS = sum(len(v) for v in LA["CheekScrewX"].values())
    r1 = [ea / loop * 2 * pitchM3 / 12.0 for ea in (ea0, ea1)]
    ok = max(r1) <= LA["BeltTol"] + 1e-9
    bad += 0 if ok else 1
    L("    resolution: 30 deg on all %d screws (M3 x 0.5) moves the loop %.3f: %.2f..%.2f N; on one of them %.2f..%.2f N; "
      "within the +-%.0f N setting %s" % (nS, 2 * pitchM3 / 12.0, r1[0], r1[1], r1[0] / nS, r1[1] / nS, LA["BeltTol"],
                                         "ok" if ok else "FAILED"))
    # the yoke at the top of its travel against the fixed parts; the cheeks stop on the head plate
    yoke = ("IdlerCheek_hub", "IdlerCheek_plain", "Idler625_hub", "Idler625_plain", "IdlerShaftAB", "PulleyIdlerAB")
    up = []
    for it in fixed:
        if it.Name in yoke:
            s_ = it.Shape.copy()
            s_.translate(V(0, 0, tu))
            up.append((it.Name, s_))
    head = [it for it in fixed if it.Name == "LibHeadPlate"][0]
    hits, nearU = [], []
    for nm, s_ in up:
        for it in fixed:
            if it.Name in yoke or it.Role == "zone" or not Near(s_, it.Shape, 3.0):
                continue
            d = Gap(s_, it.Shape)
            if it.Name == "LibHeadPlate":
                if nm.startswith("IdlerCheek"):
                    if Overlap(s_, it.Shape) > 1e-3:
                        hits.append("%s overlaps the head plate" % nm)
                    continue
                nearU.append((d, nm, it.Name))
                if d < P["MinGap"] - 1e-6:
                    hits.append("%s/%s %.2f" % (nm, it.Name, d))
                continue
            nearU.append((d, nm, it.Name))
            if d < P["MinGap"] - 1e-6:
                hits.append("%s/%s %.2f" % (nm, it.Name, d))
    bad += len(hits)
    L("    the yoke at the top of its travel (+%.2f; the cheek tops on the head plate, the stop): %s; nearest %s" % (
        tu, "ok, every gap >= %.1f" % P["MinGap"] if not hits else "FAIL: " + "; ".join(hits),
        ", ".join("%s/%s %.2f" % (a, b, d) for d, a, b in sorted(nearU)[:4])))
    # the draw screws: heads on the plate's top against the fixed parts, thread engagement, edge walls and load
    hd, hk = LA["CheekScrewHead"]
    ch = g["LibGeo"]["cheek"]
    hz1 = LA["HeadZ0"] + LA["HeadT"]
    headHits, headNear = [], []
    for side, xs_ in LA["CheekScrewX"].items():
        yc_ = (ch[side][0] + ch[side][1]) / 2
        for x_ in xs_:
            hs = Cyl(hd / 2, hz1, hz1 + hk, x_, yc_)
            for it in fixed:
                if it.Name == "LibHeadPlate" or it.Role == "zone" or not Near(hs, it.Shape, 3.0):
                    continue
                d = Gap(hs, it.Shape)
                headNear.append((d, it.Name, x_, yc_))
                if d < LA["HeadGap"] - 1e-6:
                    headHits.append("head at (%.2f, %.3f)/%s %.2f" % (x_, yc_, it.Name, d))
    bad += len(headHits)
    L("    draw screw heads (d %.1f x %.1f) on the head plate's top, >= %.1f from every other part: %s; nearest %s" % (
        hd, hk, LA["HeadGap"], "ok" if not headHits else "FAIL: " + "; ".join(headHits),
        ", ".join("%s %.2f at (%.2f, %.3f)" % (n_, d, x_, y_) for d, n_, x_, y_ in sorted(headNear)[:3])))
    # CHANGED (#497): the draw screws go into DIN 562 square nuts in windows CheekNutIn under the cheeks' tops: at the
    # lowest setting the screw stands NutProtrude pitches past its nut, at the top setting its tip stays in the slot
    # (SqNutCut runs it IdlerTakeUp further); the window's web and the nut's strength: Holes and Joints (square nuts)
    seat_ = LA["CheekScrewL"] - LA["HeadT"] - tu       # the screw's reach under the cheek's top at the lowest setting
    csz = LA["CheekScrewSize"]
    pastLow = seat_ - LA["CheekNutIn"] - SqNutData[csz][1]
    slotEnd = LA["CheekScrewL"] - LA["HeadT"] + SqNutPast
    ok = pastLow >= NutProtrude * FastData[csz]["Pitch"] - 1e-9 and slotEnd <= min(
        LA["CheekXSide"]["hub"][1] - LA["CheekXSide"]["hub"][0], 99.0)
    bad += 0 if ok else 1
    L("    draw screws %s x %.0f into square nuts %.1f under the cheeks' tops (#497): %.2f past the nut at the "
      "lowest setting (>= %.2f, %.0f pitches), the tip %.2f under the top at the top setting, inside its slot (to "
      "%.2f) %s" % (csz, LA["CheekScrewL"], LA["CheekNutIn"], pastLow, NutProtrude * FastData[csz]["Pitch"], NutProtrude,
                    LA["CheekScrewL"] - LA["HeadT"], slotEnd, "ok" if ok else "FAILED"))
    aM3 = Mat["BoltYield"] / Mat["YieldSF"] * 5.03
    # the frequency method's targets
    mu = LA["BeltMu"]
    zTop = g["LibPMin"] - ClampDrop("B") + LA["TabH"] / 2
    span = IdlerZ("AB") - zTop
    fr = [1.0 / (2 * span / 1000.0) * math.sqrt(t / mu) for t in (LA["BeltT0"] - LA["BeltTol"], LA["BeltT0"],
                                                                  LA["BeltT0"] + LA["BeltTol"])]
    L("    setting: the upper span on B's side with B at its lowest pad (%.1f from the tab's top to the idler's axle): "
      "%.0f / %.0f / %.0f Hz at %.0f / %.0f / %.0f N (mu %.1f g/m, Seiffert 508C, weighed on the EA rig)" % (
          span, fr[0], fr[1], fr[2], LA["BeltT0"] - LA["BeltTol"], LA["BeltT0"], LA["BeltT0"] + LA["BeltTol"],
          mu * 1000.0))
    q = CartGeom(g)
    zcC = PadRange(g, "C")[0] - ClampDrop("C") + PC["PlateH"] / 2
    spanC = PC["IdlerZ"] - zcC
    frC = [1.0 / (2 * spanC / 1000.0) * math.sqrt(t / mu) for t in (PC["BeltPreload"] - LA["BeltTol"],
                                                                    PC["BeltPreload"], PC["BeltPreload"] + LA["BeltTol"])]
    L("    cartridge: C's run from its carriage's top to its top idler with C at its lowest pad (%.1f): %.0f / %.0f / %.0f "
      "Hz at %.0f / %.0f / %.0f N; the jack (#430) sets it" % (
          spanC, frC[0], frC[1], frC[2], PC["BeltPreload"] - LA["BeltTol"], PC["BeltPreload"],
          PC["BeltPreload"] + LA["BeltTol"]))
    # S3: the belt's own stretch (#451). A vertical push at a pad moves its carriage along the belt, in series with
    # the web, arm and spine of the vertical chain, so it adds to that chain. With the worm locked, the carriage
    # hangs between two belt paths to the drive pulley: the one below it and the rest of the loop (over the top idler,
    # through the other carriage, whose clamp is rigid); the drive's wrap is held by its teeth. Pad at its top (the
    # chain's worst pose). ASSUMED model; EA as BeltEA until the bench step measures it
    L("    S3 vertical with the belt's stretch (20 N at the far rim, pad at its top; belt paths to the locked drive in "
      "parallel, ASSUMED model):")
    dWrap = math.pi * g["R"]
    for k in "ABCD":
        lib = k in "AB"
        pTop = g["LibPMax"] if lib else PadRange(g, k)[1]
        zc = pTop - ClampDrop(k)
        hc = LA["TabH"] / 2 if lib else PC["PlateH"] / 2
        loopK = loop if lib else CartLoopLen(g)
        if lib or k == "D":
            low = zc - hc - P["ShaftZ"]
        else:
            low = zc - hc - P["ShaftZ"] + abs(PC["BotIdlerY"] - PC["DriveY"])
        rest = loopK - low - dWrap - 4 * hc
        inv = 1.0 / low + 1.0 / rest
        chain = STR.get("S3Vert" + k, 0.0)
        tot = [chain + LA["HandN"] / (ea * inv) for ea in (ea0, ea1)]
        need = LA["HandN"] / ((LA["S3Limit"] - chain) * inv)
        okLo = tot[0] <= LA["S3Limit"] + 1e-9
        okHi = tot[1] <= LA["S3Limit"] + 1e-9
        if not okHi:
            bad += 1
        elif not okLo:
            warn += 1
        L("      %s: paths %.0f and %.0f; chain %.4f + belt = %.3f at EA %.0f, %.3f at EA %.0f (limit %.2f); passes for "
          "EA >= %.0f N: %s" % (k, low, rest, chain, tot[0], ea0, tot[1], ea1, LA["S3Limit"], need,
                               "ok" if okLo else ("FAILS at the low EA bound: DEFERRED to the EA bench (#451), a gate "
                                                  "before the towers are built" if okHi else "FAILED at both bounds")))
    # ---- library clamp
    tE = LibRunS2(g)
    nT = int(((LA["TabH"] - 2 * LA["RackEnd"]) / 2) // LA["BeltPitch"])
    sTeeth = tE / (nT * LA["RackToothRoot"] * P["BeltW"])
    sPin = tE / (2 * 3.0 * LA["RackT"])
    sBody = tE / (LA["RackT"] * (LA["RackY"][1] - LA["RackY"][0]))
    sSus = (LA["BeltT0"] + LA["BeltTol"]) / (2 * 3.0 * LA["RackT"])
    lift = LA["PrintTol"]
    ok = max(sTeeth, sPin, sBody) <= LA["SPetgST"] + 1e-9 and sSus <= LA["SPetgS"] + 1e-9 and \
        lift <= 0.75 - LA["LiftMargin"] + 1e-9
    bad += 0 if ok else 1
    L("  library clamp (15-69 rack, 15-72 clamp plate; PET-CF at the PETG limits %.0f short / %.0f sustained, ASSUMED: "
      "the Bambu PET-CF sheets give no usable strength, as COST_STUDY): S2 run %.0f N on %d teeth per end %.1f MPa "
      "(root %.1f x %.0f ASSUMED); the 2 x M3 shanks bearing in the %.1f rack %.1f MPa (sustained %.1f); the rack's "
      "body %.1f MPa; lift room at zero clamp force %.2f (print tolerance) against 0.75 - %.2f %s" % (
          LA["SPetgST"], LA["SPetgS"], tE, nT, sTeeth, LA["RackToothRoot"], P["BeltW"], LA["RackT"], sPin, sSus,
          sBody, lift, LA["LiftMargin"], "ok" if ok else "FAILED"))
    sy_ = LA["ClampScrewY"]
    yb0, yb1 = LA["LoopY"] - P["BeltW"] / 2, LA["LoopY"] + P["BeltW"] / 2
    wS = min(sy_ - 1.7 - yb1 if sy_ > LA["LoopY"] else yb0 - sy_ - 1.7, LA["RackY"][1] - sy_ - 1.7,
             sy_ - 1.7 - LA["RackY"][0])
    okS = wS >= LA["EdgeWallMin"] - 1e-9
    bad += 0 if okS else 1
    L("    clamp screws (2 x M3, 3.4 holes) at y %.1f, z %+.0f/%+.0f: %.2f to the belt and the rack's edges (>= %.2f) %s"
      % (sy_, LA["ClampScrewZ"][0], LA["ClampScrewZ"][1], wS, LA["EdgeWallMin"], "ok" if okS else "FAILED"))
    # CHANGED (#497, coordinator ruling CS3.4): tab B (printed PET-CF) keeps the pocket: the rack's ends bear on its
    # end walls in shear, never in friction under the clamp screws: the whole S2 run on one end wall (RackEnd thick,
    # the pocket's width long, RackT tall), the load at mid-height of the wall, at PET-CF's short-term limit
    wW, sBr, sSh, sBe, alW, okW = RackWall(tE)
    bad += 0 if okW else 1
    L("    tab B: rack ends on the printed pocket's end walls (#497; the #439 path: no friction counted): the S2 run "
      "%.0f N on one wall %.1f thick x %.1f long x %.1f tall: the rack's end bears %.1f MPa (<= %.0f, PET-CF short), the "
      "wall's root shear %.1f MPa (<= %.0f) and bending %.1f MPa (<= %.0f, PET-CF) %s" % (
          tE, LA["RackEnd"], wW, LA["RackT"], sBr, LA["SPetgST"], sSh, 0.58 * alW, sBe, alW,
          "ok" if okW else "FAILED"))
    # ADDED (#497): tab A has no pocket: the rack lies on its face and its pull goes through the two clamp screws'
    # shanks in bearing (in the rack's 3.4 holes, the shank's 3.0 on the rack's RackT) into their square nuts, which
    # bear on their windows' walls (the nut's thickness over its width): bearing, never friction
    sR = tE / (2 * 3.0 * LA["RackT"])
    sRs = (LA["BeltT0"] + LA["BeltTol"]) / (2 * 3.0 * LA["RackT"])
    sW = tE / 2 / (SqNutData["M3"][1] * SqNutData["M3"][0])
    tauS = tE / 2 / StressArea["M3"]
    alA = Mat["StYield"] / Mat["YieldSF"]
    okA = sR <= LA["SPetgST"] + 1e-9 and sRs <= LA["SPetgS"] + 1e-9 and sW <= alA + 1e-9 and \
        tauS <= 0.58 * Mat["BoltYield"] / Mat["YieldSF"] + 1e-9
    bad += 0 if okA else 1
    L("    tab A: the rack on its face (no pocket, #497), its pull through the 2 clamp screws' shanks (pins in bearing, "
      "Manufacturing rule 2): the rack bears %.1f MPa (<= %.0f short; %.1f sustained <= %.0f), each nut on its "
      "window's wall %.1f MPa (<= %.0f, steel), the screw in shear %.1f MPa (<= %.0f) %s" % (
          sR, LA["SPetgST"], sRs, LA["SPetgS"], sW, alA, tauS, 0.58 * Mat["BoltYield"] / Mat["YieldSF"],
          "ok" if okA else "FAILED"))
    # ADDED (#497): tab B's rack also bears on its two clamp screws (pins in bearing, rule 2), threaded into the printed
    # pocket floor (LA RackT under the belt face, TabT - RackT thick, the tip HoleWallPrint + 0.5 inside the back)
    cbB = ClampPlateBox(g, "B", 0.0).BoundBox
    tx0B = LibTabX(g, "B")[0]
    engB = max(x for x in ScrewLengths if x <= cbB.XMax - tx0B - HoleWallPrint + 1e-9) - (cbB.XMax - (
        LibTabX(g, "B")[1] - LA["RackT"]))
    sPB, sPBs = tE / 2 / (3.0 * engB), (LA["BeltT0"] + LA["BeltTol"]) / 2 / (3.0 * engB)
    okPB = sPB <= LA["SPetgST"] + 1e-9 and sPBs <= LA["SPetgS"] + 1e-9 and sR <= LA["SPetgST"] + 1e-9
    bad += 0 if okPB else 1
    L("    tab B: the rack's pull also through its 2 clamp screws' shanks into the printed floor (%.2f engaged): %.1f "
      "MPa on the PET-CF (<= %.0f short; %.1f sustained <= %.0f) %s" % (engB, sPB, LA["SPetgST"], sPBs, LA["SPetgS"],
                                                                         "ok" if okPB else "FAILED"))
    for k in "AB":
        f_, lev, zs = TabJoint(g, k)
        c_ = LibCarriageY(k)
        face = LA["BiasY1"] if k == "A" else c_["plateIn"]
        if k == "B":        # ADDED (#497): printed pilots, checked under Joints (square nuts and pilots)
            L("    tab B to its plate: %d x M3 thread-forming in printed pilots %.1f deep on an axis %.1f from its back "
              "face (#497: no room for a 5.5 nut behind the pocket's floor), %.1f apart; the pull %.1f from the joint "
              "face: %.0f N on the farthest = %.1f %% of %.0f N %s" % (
                  LA["TabScrewN"], LA["TabBPilotIn"], LA["TabBPilotX"], LA["TabScrewPitch"], lev, f_,
                  100 * f_ / aM3, aM3, "ok" if f_ <= LA["EdgeLoadFrac"] * aM3 + 1e-9 else "FAILED"))
            bad += 0 if f_ <= LA["EdgeLoadFrac"] * aM3 + 1e-9 else 1
            continue
        win = max(LA["TabNutIn"], LA["TabNutInMid"]) + SqNutWin["M3"][1]
        tipD = SqNutScrewL("M3", LA["PlateT"] + (LA["BiasY1"] - c_["plateIn"] if k == "A" else 0.0) +
                           LA["TabNutInMid"], BhcsLengths) - LA["PlateT"] - (LA["BiasY1"] - c_["plateIn"] if k == "A" else 0.0) + \
            SqNutPast
        reach = max(win, tipD)
        # CHANGED (#497): tab A has no pocket (the rack lies on its +x face, beside it), so its slots' web is to the
        # tab's far y end, at least TabAY1
        toPocket = (LA["TabAY1"] - (face + reach)) if k == "A" else ((face - reach) - LA["RackY"][1])
        nearZ = min(abs(z - cz) for z in zs for cz in LA["ClampScrewZ"])
        crossOk = (k == "A" and face + reach < sy_ - SqNutWin["M3"][0] / 2) or \
            (k == "B" and face - reach > sy_ + SqNutWin["M3"][0] / 2) or \
            nearZ - (SqNutWin["M3"][0] / 2) * 2 >= SqNutWeb
        okJ = f_ <= LA["EdgeLoadFrac"] * aM3 + 1e-9 and toPocket >= SqNutWeb - 1e-9 and crossOk
        bad += 0 if okJ else 1
        L("    tab %s to its plate: %d x M3 into DIN 562 square nuts in T-slots in the tab's end (#497), %.1f apart; "
          "the pull %.1f from the joint face: %.0f N on the farthest = %.1f %% of %.0f N; the slot and window reach %.2f "
          "into the tab, %.2f to the %s, clear of the clamp screws' windows %s" % (
              k, LA["TabScrewN"], LA["TabScrewPitch"], lev, f_, 100 * f_ / aM3, aM3, reach, toPocket,
              "pocket" if k == "B" else "far end (the tab's)", "ok" if okJ else "FAILED"))
    # ---- cartridge clamp
    tC = STR["CartRunS2"]
    # CHANGED (#439, review): each carriage's backing from its own tooth-tip side (D's tips are RunY[1]); the smaller
    bk = min(abs((q["RunY"][k][0] if q["Sgn"][k] > 0 else q["RunY"][k][1]) - q["BlockTop"][k]) for k in "CD")
    aB = bk * P["BeltW"]
    nC = int(((PC["PlateH"] - 2 * PC["RackEnd"]) / 2) // LA["BeltPitch"])
    sB = tC / aB
    sTc = tC / (nC * LA["RackToothRoot"] * P["BeltW"])
    sSusC = (PC["BeltPreload"] + LA["BeltTol"]) / aB
    hangC = max(sum(Weight(it) for it in CartCarriage(g, k, PadRange(g, k)[0]) if it.Role != "belt") for k in "CD") +         Mat["NCart"] * Mat["CartN"]
    liftC = PC["GrooveLift"] + LA["PrintTol"]
    ok = max(sB, sTc) <= LA["SPetgST"] + 1e-9 and sSusC <= LA["SPetgS"] + 1e-9 and \
        liftC <= 0.75 - LA["LiftMargin"] + 1e-9
    bad += 0 if ok else 1
    L("  cartridge clamp (15-70 rack in the plate's groove; the plate is the cap; no pins: the end walls are the load "
      "path, storage lead 2026-12-08): S2 run %.0f N; %d teeth per end %.1f MPa; lift room %.2f (groove %.2f + "
      "print %.2f) against 0.75 - %.2f %s" % (tC, nC, sTc, liftC, PC["GrooveLift"], LA["PrintTol"], LA["LiftMargin"],
                                              "ok" if ok else "FAILED"))
    L("    the rack's backing, %.2f x %.1f, in tension: %.1f MPa at S2 (SF %.2f, the governing number), %.1f sustained; "
      "the EA-rig pull test is its gate" % (bk, P["BeltW"], sB, LA["SPetgST"] / sB, sSusC))
    L("    the rack's end on the plate's end wall under the belt (the wall the same %.2f x %.1f): %.1f MPa bearing at S2 "
      "(SF %.2f), %.1f sustained (the carriage's hanging weight, %.1f N); the EA-rig pull test gates it too" % (
          bk, P["BeltW"], sB, LA["SPetgST"] / sB, hangC / aB, hangC))
    # ADDED (#439, review): the end wall is a lip RackEnd long in z and the backing tall in y that bridges the recess's
    # width; nothing backs it in y (the belt's groove runs the plate's full height); it is taken as a cantilever from
    # its +x side under the rack's load spread over the width (CHANGED, #460: the -x side is now full plate too, so this
    # bounds it)
    zL = bk * PC["RackEnd"] ** 2 / 6.0
    mL = tC * P["BeltW"] / 2.0
    okL = mL / zL <= LA["SAl"] + 1e-9
    bad += 0 if okL else 1
    L("    the end wall in bending: a lip %.1f long x %.2f tall over the rack's %.1f width, a cantilever from its +x side "
      "(conservative: since #460 its -x side is full plate too), %.0f N spread: %.1f MPa (6061 %.0f; the PET-CF carriage of #409 must recheck "
      "it) %s" % (PC["RackEnd"], bk, P["BeltW"], tC, mL / zL, LA["SAl"], "ok" if okL else "FAILED"))
    gx0 = q["BeltX0"] - (PC["GrooveW"] - P["BeltW"]) / 2
    # CHANGED (#460): both columns; the walls from each screw hole to the groove, and from the -x bar pocket's floor
    # to the groove's floor (the -x pocket lies over the groove's y band), against the 1.0 wall rule
    gx1 = q["BeltX1"] + (PC["GrooveW"] - P["BeltW"]) / 2
    hc_ = FastData[PC["BlkScrew"]]["Clear"] / 2
    xN, xP = BlkColumns()
    wN, wP = gx0 - (xN + hc_), (xP - hc_) - gx1
    bc_ = PC["BlkClamp"]
    wF = []
    for k in "CD":
        sg_ = q["Sgn"][k]
        tip = q["RunY"][k][0] if sg_ > 0 else q["RunY"][k][1]
        floor_ = tip + sg_ * (P["BeltT"] + PC["GrooveLift"])
        wF.append(abs((ColFace(q, k, "N") - sg_ * (bc_["T"] + bc_["SeatN"])) - floor_))
    xPk = [px for side, bx, px in BarPockets() if side == "N"][0]
    over = xPk[1] - gx0
    # CHANGED (#460 review): the +x pocket too: its deep part's closed end and its head step against the groove (the
    # step's floor is Seat under the face, the groove's floor 2.8 over the block's top: their corner distance)
    pPk = [px for side, bx, px in BarPockets() if side == "P"][0]
    wPP = pPk[0] - gx1
    stepY = min(abs((q["PlateOut"][k] - q["Sgn"][k] * bc_["Seat"]) - (
        (q["RunY"][k][0] if q["Sgn"][k] > 0 else q["RunY"][k][1]) + q["Sgn"][k] * (P["BeltT"] + PC["GrooveLift"])))
        for k in "CD")
    wPS = math.hypot(max(0.0, pPk[0] - bc_["HeadStep"] - gx1), stepY)
    okW = min(wN, wP) >= 1.0 - 1e-9 and (over <= 0 or min(wF) >= 1.0 - 1e-9) and wPP >= 1.0 - 1e-9 and \
        wPS >= 1.0 - 1e-9
    bad += 0 if okW else 1
    L("    the block screws, both columns since #460 (x %.1f and %.1f, %.1f holes): walls %.2f and %.2f to the belt groove "
      "(x %.2f..%.2f); the -x bar pocket (x to %.2f) floor %.2f over the groove's floor (C %.2f, D %.2f); the +x bar "
      "pocket (from x %.2f) %.2f past the groove, its head step %.2f from the groove's corner (each >= 1.0) %s" % (
          xN, xP, 2 * hc_, wN, wP, gx0, gx1, xPk[1], min(wF), wF[0], wF[1], pPk[0], wPP, wPS,
          "ok" if okW else "FAILED"))
    # ADDED (#460): the plate's square -x end and the blocks' -x corners in the tube's web slot
    gS = []
    for k in "CD":
        for x_, y_ in ((PlateX0(), q["BlockTop"][k]), (PlateX0(), ColFace(q, k, "N")),
                       (PC["RailX"] - PC["BlkW"] / 2, q["BlockTop"][k])):
            gS.append(P["TubeSlotW"] / 2 - SlotOffset(g, k, x_, y_))
    okS = min(gS) >= P["MinGap"] - 1e-9
    bad += 0 if okS else 1
    L("    the carriage plates' square -x end (x %.2f) and the blocks' -x corners lie in the tubes' web slot (%.0f wide): "
      "%.2f to its walls at the least (>= MinGap %.1f), so the tubes need no flat facing the spine; the travel sweep "
      "checks them against the tubes too %s" % (PlateX0(), P["TubeSlotW"], min(gS), P["MinGap"],
                                                  "ok" if okS else "FAILED"))
    # ADDED (#460, storage lead): the -x bar slid in along +x from wholly outside the plate's -x end to its seat on the
    # pocket's closed end: its swept box against the carriage (web root and plate) on the bar's outer side (the floor
    # it slides on and the closed end it stops on excepted), and against the tube (the tubes go on after the
    # carriages, ASSEMBLY.md, so the tube is reported, not gated); gated at SlideMin
    tubes = {it.Name: it for it in References(g) if it.Name in ("TubeC", "TubeD")}
    sl = []
    for k in "CD":
        pad0 = PadRange(g, k)[0]
        zc = pad0 - ClampDrop(k)
        car = [it for it in CartCarriage(g, k, pad0) if it.Name == "Carriage" + k][0].Shape
        sg_ = q["Sgn"][k]
        (bx0, bx1), (px0, px1) = [(bx, px) for side, bx, px in BarPockets() if side == "N"][0]
        yf = ColFace(q, k, "N")
        ya_, yb_ = sorted((yf - sg_ * bc_["SeatN"], yf - sg_ * (bc_["T"] + bc_["SeatN"])))
        ybot = yf - sg_ * (bc_["T"] + bc_["SeatN"])
        oa, ob = sorted((ybot + sg_ * 0.001, ybot + sg_ * 60.0))
        for zb in BlockZ(zc):
            sw = Box(PlateX0() - bc_["W"] - 2.0, bx1, ya_, yb_, zb - bc_["L"] / 2, zb + bc_["L"] / 2)
            obst = car.common(Box(PlateX0() - 60.0, px1 - 0.01, oa, ob, zb - 40.0, zb + 40.0))
            dW = sw.distToShape(obst)[0] if not obst.isNull() and obst.Volume > 1e-6 else 99.0
            dT = sw.distToShape(tubes["Tube" + k].Shape)[0]
            sl.append((dW, dT, k))
    dW = min(s_[0] for s_ in sl)
    dT = min(s_[1] for s_ in sl)
    okSl = dW >= bc_["SlideMin"] - 1e-9
    bad += 0 if okSl else 1
    L("    the -x clamp bars slide in along +x from outside the plate's -x end to their seats (relief channel %.1f past "
      "the end through the web's root): %.2f to the carriage's web and plate over the path (>= %.1f, printed PET-CF), "
      "%.2f to the tube (reported: the tubes go on after the carriages) %s" % (
          bc_["Lead"], dW, bc_["SlideMin"], dT, "ok" if okSl else "FAILED"))
    # ADDED (#460, storage lead): the M2 head on a notched bar: its annulus (head 3.8, the 2.4 notch's round end) less
    # the part over the notch's open strip, at the highest preload
    rH, rN = FastData[PC["BlkScrew"]]["Shcs"][0] / 2, FastData[PC["BlkScrew"]]["Clear"] / 2
    nI = 400
    aH = 0.0
    for i_ in range(nI):
        for j_ in range(nI):
            x_ = -rH + (i_ + 0.5) * 2 * rH / nI
            z_ = -rH + (j_ + 0.5) * 2 * rH / nI
            rr = math.hypot(x_, z_)
            if rr <= rH and rr > rN and not (x_ < 0 and abs(z_) < rN):
                aH += (2 * rH / nI) ** 2
    pHi_ = PC["BlkScrewTorque"] * 1000.0 / (Mat["TorqueK"][0] * float(PC["BlkScrew"][1:]))
    okH = pHi_ / aH <= Mat["A36Yield"] / Mat["YieldSF"]
    bad += 0 if okH else 1
    L("    the M2 head on a notched bar: %.2f mm^2 of its annulus on the steel (the notch's open strip off), %.0f MPa at "
      "%.0f N (<= %.0f, mild steel) %s" % (aH, pHi_ / aH, pHi_, Mat["A36Yield"] / Mat["YieldSF"],
                                         "ok" if okH else "FAILED"))
    # ---- the lower cartridge housing lowered over the built bottom idler (#451 item 7)
    unit = [it for it in fixed if it.Name in ("IdlerNutCDBot", "IdlerAxleCDBot", "IdlerPulleyCDBot", "IdlerBlockCDBot",
                                             "IdlerBlockAngleCD") or it.Name.startswith(("IdlerShimCDBot",
                                                                                         "SleeveBlockCD"))]
    hsg = [it for it in fixed if it.Name == "CartHousingLower"][0]
    blk_ = set()
    for i in range(0, 61, 2):
        s_ = hsg.Shape.copy()
        s_.translate(V(0, 0, float(i)))
        for it in unit:
            if Overlap(s_, it.Shape) > 1e-3:
                blk_.add("%s at +%d" % (it.Name, i))
    bad += len(blk_)
    L("  the lower cartridge housing lowered over the built bottom idler unit (angle, block, sleeves, axle, idler, "
      "shims, nut), from +60: %s" % ("ok, nothing in its way (the nut passes in #441's full-height relief)" if not blk_
                                     else "BLOCKED: " + "; ".join(sorted(blk_)[:6])))
    L("  belt clamps, both towers: no credit for a bond or friction (docs/storage/INTERFACE.md); the pull test of a "
      "printed rack and belt to 2 x the S2 run (BELT_TENSION.md) gates the racks, the tabs and the carriages")
    L()
    return out, bad, warn


def Checks(g, fixed, refs, brackets, notch):
    out, bad, warn = [], 0, 0

    def Line(s=""):
        out.append(s)

    Line("Belt elevator %s: checks (tools/build_belt_elevator.py)" % Version)
    Line("=" * 100)
    Line()
    Line("Geometry")
    Line("  %dT drive pitch diameter %.2f; belt on the tooth tips r %.3f..%.3f (teeth not modelled); 20T idlers, tips "
         "r %.3f" % (P["PulleyTeeth"], g["PulleyPD"], g["BeltR0"], g["BeltR1"], PC["IdToothR"]))
    # ADDED (v2): the owner's rule is one shared belt tower per elevator pair, so the model must hold exactly two
    # loops; a loop is counted by its drive pulley (each loop has one)
    loops = sorted(it.Name[len("PulleyDrive"):] for it in fixed if it.Name.startswith("PulleyDrive"))
    okLoops = len(loops) == 2
    bad += 0 if okLoops else 1
    Line("  belt loops in the model: %d (%s), one per tower: %s" % (len(loops), ", ".join(loops),
                                                                  "ok" if okLoops else "FAIL (must be 2)"))
    z0, z1 = CheekZ("AB")
    # CHANGED (v4): the library's one loop AB, a 30T drive and a 20T idler on an M5 axle in two 6061 cheeks
    Line("  library (one shared loop AB): plane y %.1f, 30T drive on a shaft along y at x %.1f, z %.1f; 20T idler axle "
         "z %.1f;" % (LA["LoopY"], P["LibShaftX"], P["ShaftZ"], P["IdlerZ"]["lib"]))
    Line("    loop about %.1f mm on the pitch lines (both ends in carriage A's and B's clamp tabs); idler flanges z "
         "%.1f..%.1f (r %.1f," % (g["LoopLen"]["lib"], g["FlangeBotIdler"]["lib"],
                                  P["IdlerZ"]["lib"] + LA["IdPul"]["FlangeR"], LA["IdPul"]["FlangeR"]))
    # CHANGED (#430): the library's own flange r (LA IdPul); this line printed the cartridge idler's (PC IdFlangeR)
    Line("    ASSUMED), idler cheeks z %.1f..%.1f; spine x %.1f..%.1f, y %.2f..%.2f; head plate z %.2f..%.2f" % (
        z0, z1, LA["SpineX"][0], LA["SpineX"][1], LA["LoopY"] - LA["SpineH"] / 2, LA["LoopY"] + LA["SpineH"] / 2,
        LA["HeadZ0"], LA["HeadZ0"] + LA["HeadT"]))
    # ADDED (v4): the runs tilt between the 30T's and the 20T's radii; each clamp holds its run on the mean line, so the
    # run kinks there by up to twice the tilt, and the belt's tension pushes the tab sideways by at most T sin(kink)
    tilt = math.degrees(g["LibTilt"])
    kink, kw = LibKink(g)
    Line("  library runs tilt %.2f deg between the pulleys; clamp faces on the mean line, %.3f from the loop axis; a "
         "run bends at most %.1f deg at its clamp (%s), a side load on the tab of %.1f N at the %.0f N preload and %.1f N"
         " under S2: the clamp's entry edges are rounded (r 2, ASSUMED, not drawn)" % (
             tilt, LibRunFace(g), kink, kw, LA["BeltT0"] * math.sin(math.radians(kink)), LA["BeltT0"],
             (LA["BeltT0"] + LA["StallN"]) * math.sin(math.radians(kink))))
    # CHANGED (lane cart-fixed): the shared cartridge tower
    q = CartGeom(g)
    loop = CartLoopLen(g)     # CHANGED (#376): a function, so the BoM reads the same loop length
    Line("  cartridge (one shared loop): plane x %.1f, 30T drive on D's run at y %.2f and a 20T idler on C's run at y "
         "%.2f, both on axles along x at z %.1f; two 20T top idlers" % (PC["BeltX"], PC["DriveY"], PC["BotIdlerY"],
                                                                      P["ShaftZ"]))
    Line("    at z %.1f (y %.2f and %.2f), runs at y %.2f..%.2f (D) and %.2f..%.2f (C); loop length about %.0f mm"
         % (PC["IdlerZ"], q["IdlerY"]["D"], q["IdlerY"]["C"], q["RunY"]["D"][0], q["RunY"]["D"][1],
            q["RunY"]["C"][0], q["RunY"]["C"][1], loop))
    Line("    spine x %.2f..%.2f, y %.2f..%.2f, z %.2f..%.2f; web planes at %+.2f deg (C) and %+.2f deg (D)" % (
        q["SpineX"][0], q["SpineX"][1], q["SpineY"][0], q["SpineY"][1], q["BaseTop"], PC["SpineTop"],
        math.degrees(q["Theta"]["C"]), math.degrees(q["Theta"]["D"])))
    Line("  drive flange top z %.1f" % g["FlangeTopDrive"])
    Line("  library pad top %.2f..%.2f (PA + PB = %.2f); C %.2f..%.2f, D %.2f..%.2f (PC + PD = %.2f)" % (
        g["LibPMin"], g["LibPMax"], g["LibK"], g["CPMin"], g["CPMax"], g["CartK"] - g["CPMax"], g["DPMax"],
        g["CartK"]))
    Line()
    # CHANGED (lane cart-d): the clamp drop is per column, so each column's drop is checked against its own window
    # (the same carriage limits as before: 2 mm over the drive flanges, 2 mm under the idler flanges and the bracket)
    # CHANGED (lane lib-alt): the library carriage's part in the belt plane is its clamp tab (height TabH), kept 2 mm over
    # the drive flanges and 2 mm under the idler flanges and the cheeks. CHANGED (lane cart-fixed): the cartridge
    # carriage (plate and both clamps) stays 2 mm over the base bar (which stands over the drive pulley) and 2 mm under
    # the idler flanges and the idler head
    cq = CartGeom(g)
    los, his = {}, {}
    for k in "AB":
        los[k] = g["FlangeTopDrive"] + 2.0 + LA["TabH"] / 2
        his[k] = min(g["FlangeBotIdler"]["lib"], CheekZ(k)[0]) - 2.0 - LA["TabH"] / 2
    for k in "CD":
        los[k] = cq["BaseTop"] + 2.0 + cq["CarH"] / 2
        his[k] = min(cq["IdlerBot"], PC["SpineTop"]) - 2.0 - cq["CarH"] / 2
    Line("Clamp window (centre of the clamped part = pad top - clamp drop, set per column)")
    Line("  library (clamp tab %.0f tall): centre at least %.2f (2 mm over the drive flanges) and at most %.2f (2 mm"
         % (LA["TabH"], los["A"], his["A"]))
    Line("  under the idler flanges and the cheeks); cartridge (carriage %.1f tall): at least %.2f (2 mm over the base"
         % (cq["CarH"], los["C"]))
    Line("  bar) and at most %.2f (2 mm under the idler flanges and the idler head)" % his["C"])
    Line("  the study's 66 puts every carriage top into its idler pulley at the top of its travel: CHANGED")
    for k in "ABCD":
        lo = los[k]
        p0, p1 = PadRange(g, k)
        dLo, dHi = p1 - his[k], p0 - los[k]
        okDrop = dLo <= ClampDrop(k) <= dHi
        bad += 0 if okDrop else 1
        c0, c1 = p0 - ClampDrop(k), p1 - ClampDrop(k)
        ok = los[k] <= c0 and c1 <= his[k]
        bad += 0 if ok else 1
        Line("    %s pad %.2f..%.2f, drop window %.2f..%.2f, drop %.1f %s -> carriage centre %.2f..%.2f %s" % (
            k, p0, p1, dLo, dHi, ClampDrop(k), "ok" if okDrop else "OUTSIDE", c0, c1, "inside" if ok else "OUTSIDE"))
    Line()

    # ---- D's landing (CHANGED, new, lane cart-d)
    Line("D's landing (lane cart-d): eject face %.1f, landing top %.2f, so a spent cartridge drops %.1f mm" % (
        P["DEject"], g["DLandTop"], P["DLandGap"]))
    for nm, zb in (("library pick", g["HeadBotLib"]), ("C pick", g["HeadBotC"])):
        m = zb - g["DLandTop"]
        ok = m >= P["MinGap"] - 1e-6
        bad += 0 if ok else 1
        Line("  grown head envelope bottom at a %s %.2f: D's top (landing top = tube rim) %.2f under it %s" % (
            nm, zb, m, "ok" if ok else "FAIL (under %.1f)" % P["MinGap"]))
    tubeD = [r for r in refs if r.Name == "TubeD"][0]
    near = []
    for a in fixed:
        if a.Name in MagHolders:
            continue          # ADDED (#475): the magazine seat holds the tube by design (Magazines below)
        if Near(a.Shape, tubeD.Shape, 5.0):
            near.append((Gap(a.Shape, tubeD.Shape), a.Name))
    near.sort()
    okT = not near or near[0][0] >= P["MinGap"] - 1e-6
    bad += 0 if okT else 1
    Line("  fixed parts to D's whole tube (no notch): nearest %s %s" % (
        ", ".join("%s %.2f" % (n, d) for d, n in near[:4]) if near else "none within 5 mm",
        "ok" if okT else "FAIL (under %.1f)" % P["MinGap"]))
    # ADDED: the drop path. The stack zone ends at D's landing top, so nothing else looks at the 15.5 mm fall: a
    # cylinder of the plate's radius from the release (eject face less one cartridge pitch) down to the landing top,
    # against every part of this design over the cartridge tower's travel, with the library at both ends
    relBot = P["DEject"] - g["CartP"]
    dx, dy = g["Col"]["D"]
    path = Cyl(CartP["PlateOD"] / 2, g["DLandTop"], relBot, dx, dy)
    dropHits, dropNear = [], (1e9, "")
    for i in range(P["SweepSteps"] + 1):
        t = i / float(P["SweepSteps"])
        parts = fixed + Moving(g, "cart", t)[0] + Moving(g, "lib", 0.0)[0] + Moving(g, "lib", 1.0)[0]
        for a in parts:
            if a.Name == "PadRiserD":
                continue          # ADDED (#475): its top is D's first landing (an empty D magazine stands on it)
            if not Near(a.Shape, path, 5.0):
                continue
            gd = Gap(a.Shape, path)
            if gd < dropNear[0]:
                dropNear = (gd, "%s at t %.2f" % (a.Name, t))
            if gd < P["MinGap"] - 1e-6:
                dropHits.append("%s %.2f at t %.2f" % (a.Name, gd, t))
    bad += len(set(dropHits))
    Line("  drop path (r %.1f, z %.2f..%.2f, unguided above the rim): %s" % (
        CartP["PlateOD"] / 2, g["DLandTop"], relBot,
        ("ok; nearest %.2f (%s)" % dropNear if dropNear[0] < 1e8 else "ok; nothing within 5 mm") if not dropHits
        else "FAIL: " + "; ".join(sorted(set(dropHits))[:10])))
    Line()

    # ---- static interference among fixed parts
    Line("Fixed parts against each other (snapshot; overlap volume > 0.01 mm^3)")
    clash = []
    for i, a in enumerate(fixed):
        for b in fixed[i + 1:]:
            v = Overlap(a.Shape, b.Shape)
            if v > 0.01 and not AllowedStatic(a, b):
                clash.append("%s/%s %.2f" % (a.Name, b.Name, v))
    bad += len(clash)
    Line("  %s" % ("ok, no overlaps (the worm and wheel share their tooth depth by design)" if not clash else
                   "OVERLAP: " + "; ".join(clash)))
    Line()
    for title, sel in (("the reference cages and tubes", lambda b: b.Role != "zone"),     # CHANGED (#436)
                       ("the stack zones (where masks and cartridges can be)", lambda b: b.Role == "zone")):
        Line("Fixed parts against %s" % title)
        clash = []
        for a in fixed:
            for b in refs:
                if sel(b) and Overlap(a.Shape, b.Shape) > 0.01:
                    clash.append("%s/%s" % (a.Name, b.Name))
        bad += len(clash)
        Line("  %s" % ("ok" if not clash else "OVERLAP: " + ", ".join(clash)))
    # ADDED (lane lib-rearrange): the overlap test above lets a fixed part touch a stack zone or a cage; for the
    # library tower's fixed parts this also asks for MinGap to every stack zone, cage and tube, and reports the nearest
    # CHANGED (lane lib-alt): the library groups of the shared tower. ADDED (v2): the same MinGap test for the shared
    # cartridge tower's fixed parts (lane cart-fixed checked them by overlap only)
    for tnm, groups in (("library", ("LibTower", "LoopAB", "ShaftLib", "WormStageLib")),
                        ("cartridge", ("TowerCD", "LoopCD", "ShaftCart", "WormStageCart"))):
        near, tooClose = [], []
        for a in fixed:
            if not a.Group.startswith(groups):
                continue
            for b in refs:
                if not Near(a.Shape, b.Shape, 10.0):
                    continue
                if (a.Name, b.Name) in CageSeats:
                    continue         # CHANGED (#482): a cage's designed seats on the tower (CageLiftChecks)
                if a.Name in MagHolders and b.Name in ("TubeC", "TubeD"):
                    continue         # ADDED (#475): the seat holds the tubes (Magazines section)
                dd = Gap(a.Shape, b.Shape)
                near.append((dd, a.Name, b.Name))
                if dd < P["MinGap"] - 1e-6:
                    tooClose.append("%s/%s %.2f" % (a.Name, b.Name, dd))
        bad += len(tooClose)
        Line("  %s fixed parts to every stack zone, cage and tube, at least %.1f: %s" % (
            tnm, P["MinGap"], "ok" if not tooClose else "TOO CLOSE: " + ", ".join(tooClose)))
        for dd, an, bn in sorted(near)[:6]:
            Line("    %-26s %-22s %6.2f mm" % (an, bn, dd))
    if notch:
        Line("  D's tube is cut open in front (y < %.1f, z > %.1f) for D's idler bracket: CHANGED from the study,"
             % notch)
        Line("    a spent cartridge (plate 109) cannot pass that %.0f mm opening" % (
            2 * math.sqrt((P["TubeBore"] / 2) ** 2 - (g["Col"]["D"][1] - notch[0]) ** 2)))
    Line()

    # ---- travel sweep
    Line("Travel sweep: moving parts against everything else, %d states per tower, other tower at both ends" % (
        P["SweepSteps"] + 1))
    worst = {}
    fails = []
    statics = fixed + refs
    for tower, other in (("lib", "cart"), ("cart", "lib")):
        for i in range(P["SweepSteps"] + 1):
            t = i / float(P["SweepSteps"])
            mv, _ = Moving(g, tower, t)
            for to in (0.0, 1.0):
                om, _ = Moving(g, other, to)
                for m in mv:
                    for o in statics + om + [x for x in mv if x.Mover != m.Mover]:
                        if o.Group == "Zone" + m.Mover:
                            continue      # a column's own parts stay under its own pad, so its stack never meets them
                        if not Near(m.Shape, o.Shape, P["MinGap"] + 0.01):
                            continue
                        if AllowedContact(m, o):
                            v = Overlap(m.Shape, o.Shape)
                            if v > 0.01:
                                fails.append("%s/%s overlap %.2f at t %.2f" % (m.Name, o.Name, v, t))
                            continue
                        d = Gap(m.Shape, o.Shape)
                        key = (m.Name, o.Name)
                        if key not in worst or d < worst[key][0]:
                            worst[key] = (d, t)
                        if d < P["MinGap"] - 1e-6:
                            fails.append("%s/%s gap %.2f at t %.2f" % (m.Name, o.Name, d, t))
    fails = sorted(set(fails))
    bad += len(fails)
    if fails:
        Line("  FAIL (gap under %.1f mm):" % P["MinGap"])
        for f in fails[:60]:
            Line("    " + f)
        if len(fails) > 60:
            Line("    ... %d more" % (len(fails) - 60))
    else:
        Line("  ok, every gap >= %.1f mm" % P["MinGap"])
    Line("  tightest gaps (moving part / other, smallest over the travel, t = position of the first column):")
    for (mn, on), (d, t) in sorted(worst.items(), key=lambda kv: kv[1][0])[:14]:
        Line("    %-22s %-30s %6.2f mm at t %.2f" % (mn, on, d, t))
    # CHANGED, new (lane cart-d): the cartridge tower's own tightest gaps, so they are not hidden by the library's
    movers = {}
    for it in Moving(g, "cart", 0.0)[0]:
        movers[it.Name] = it.Mover
    Line("  tightest gaps of the cartridge tower's moving parts (C and D):")
    cart = [(kv[0], kv[1]) for kv in worst.items() if movers.get(kv[0][0]) in ("C", "D")]
    for (mn, on), (d, t) in sorted(cart, key=lambda kv: kv[1][0])[:10]:
        Line("    %-22s %-30s %6.2f mm at t %.2f" % (mn, on, d, t))
    Line()

    # ---- ADDED (integrated, grafted from lane lib-compact): three checks the sweep above does not make
    zones = [o for o in refs if o.Role == "zone"]
    Line("Belts against every stack zone, their own column's included, gap >= %.1f (ADDED: a belt runs the whole"
         % P["MinGap"])
    Line("  height beside its own stack, so the travel sweep's own-zone exemption does not hold for it)")
    bz, nearB = [], (1e9, "")
    for tower in ("lib", "cart"):
        for t in (0.0, 0.5, 1.0):
            for m in Moving(g, tower, t)[0]:
                if m.Role != "belt":
                    continue
                for o in zones:
                    if not Near(m.Shape, o.Shape, P["MinGap"] + 5.0):
                        continue
                    dd = Gap(m.Shape, o.Shape)
                    if dd < nearB[0]:
                        nearB = (dd, "%s/%s at %s t %.1f" % (m.Name, o.Name, tower, t))
                    if dd < P["MinGap"] - 1e-6:
                        bz.append("%s/%s gap %.2f at %s t %.1f" % (m.Name, o.Name, dd, tower, t))
    bz = sorted(set(bz))
    bad += len(bz)
    Line("  %s; nearest %s" % ("ok" if not bz else "FAIL: " + "; ".join(bz),
                              ("%.2f mm (%s)" % nearB) if nearB[0] < 1e8 else "over 6 mm"))
    Line("Free runs against their own carriage's window, over the travel, gap >= %.1f (ADDED: the travel sweep never"
         % P["MinGap"])
    Line("  pairs a belt with its own carriage)")
    fr, frMin = [], {}
    for tower in ("lib", "cart"):
        for i in range(P["SweepSteps"] + 1):
            t = i / float(P["SweepSteps"])
            mv, pads = Moving(g, tower, t)
            if tower == "lib":
                # CHANGED (lane lib-alt): the library loop has no free run (both runs are clamped); instead the belt
                # against every part of carriage A but its tab (the sweep never pairs a mover with its own parts;
                # carriage B's parts are in the sweep, since the belt is mover A)
                belt = [m for m in mv if m.Name == "BeltAB"][0]
                for m in mv:
                    if m.Mover != "A" or m.Role == "belt" or m.Name.startswith("CarriageTab"):
                        continue
                    if not Near(m.Shape, belt.Shape, 5.0):
                        continue
                    dd = Gap(belt.Shape, m.Shape)
                    if "A" not in frMin or dd < frMin["A"][0]:
                        frMin["A"] = (dd, t)
                    if dd < P["MinGap"] - 1e-6:
                        fr.append("BeltAB / %s gap %.2f at t %.2f" % (m.Name, dd, t))
                continue
            for k in pads:
                car = [m for m in mv if m.Name == "Carriage" + k][0]
                dd = Gap(FreeRun(g, k), car.Shape)
                if k not in frMin or dd < frMin[k][0]:
                    frMin[k] = (dd, t)
                if dd < P["MinGap"] - 1e-6:
                    fr.append("free run %s / Carriage%s gap %.2f at t %.2f" % (k, k, dd, t))
    bad += len(fr)
    Line("  %s; tightest %s (library: belt AB to carriage A's parts other than its tab, over 5 mm counts as none)" % (
        "ok" if not fr else "FAIL: " + "; ".join(sorted(set(fr))[:10]),
        ", ".join("%s %.2f" % (k, frMin[k][0]) for k in "ACD" if k in frMin)))
    Line("Library stack zones inside the strip, x 1.0..%.1f, y 0..%.1f (ADDED: build_mask_stowage.py PileX keeps the"
         % (g["d"]["BoxLeft"] - 1.0, SL["StripD"]))
    Line("  ears 1 mm inside the strip's left edge; the same 1 mm holds here for the label ear's seatings: the 150")
    Line("  deg seating starts at x 1.09, so LabelAngle cannot grow past 270 without moving the columns)")
    for o in zones:
        if o.Group not in ("ZoneA", "ZoneB"):
            continue
        bb = o.Shape.BoundBox
        ok = bb.XMin >= 1.0 - 1e-6 and bb.XMax <= g["d"]["BoxLeft"] - 1.0 and bb.YMin >= 0 and bb.YMax <= SL["StripD"]
        bad += 0 if ok else 1
        Line("  %s x %.2f..%.2f, y %.2f..%.2f  %s" % (o.Name, bb.XMin, bb.XMax, bb.YMin, bb.YMax,
                                                     "ok" if ok else "OUTSIDE THE STRIP"))
    Line()

    # ---- head and keep-ins: CHANGED (v3): the storage interface's solids (#279) replace build_mask_stowage.py's
    # HeadEnvelope at 62 hand-picked poses
    d = g["d"]
    il, ib, iw = InterfaceChecks(g, fixed, refs)
    out += il
    bad += ib
    warn += iw

    # ---- bounds and the L-E ceiling
    Line("Bounds")
    xs, ys, zs = [], [], []
    allMv = []
    for tower in ("lib", "cart"):
        for t in (0.0, 1.0):
            allMv += Moving(g, tower, t)[0]
    for it in fixed + allMv:
        bb = it.Shape.BoundBox
        if it.Group == "StorageMounts":
            continue                 # ADDED (#442): the bars reach the members, y 0..MemberGap (Mounts below)
        xs += [bb.XMin, bb.XMax]
        ys += [bb.YMin, bb.YMax]
        zs += [bb.ZMin, bb.ZMax]
    boxLeft = d["BoxLeft"]
    okB = min(xs) >= 0 and max(xs) <= boxLeft - 1.0 and min(ys) >= 0 and max(ys) <= SL["StripD"] and min(zs) >= -1e-6
    bad += 0 if okB else 1
    Line("  all parts but the mounts x %.1f..%.1f (strip 0..%.1f less 1 mm to the box's screw heads), y %.1f..%.1f "
         "(0..%.1f), z %.1f..%.1f  %s" % (min(xs), max(xs), boxLeft, min(ys), max(ys), SL["StripD"], min(zs), max(zs),
                                          "ok" if okB else "OUT OF BOUNDS"))
    mb_ = [it.Shape.BoundBox for it in fixed if it.Group == "StorageMounts"]
    okM = (min(b_.XMin for b_ in mb_) >= 0 and max(b_.XMax for b_ in mb_) <= boxLeft - 1.0 and
           min(b_.YMin for b_ in mb_) >= -1e-6 and max(b_.YMax for b_ in mb_) <= SI.MemberGap + 1e-6)
    bad += 0 if okM else 1
    Line("  the mounts (#442) x %.1f..%.1f, y %.2f..%.2f (between the lower members' inner faces, MemberGap %.2f)  %s" % (
        min(b_.XMin for b_ in mb_), max(b_.XMax for b_ in mb_), min(b_.YMin for b_ in mb_),
        max(b_.YMax for b_ in mb_), SI.MemberGap, "ok" if okM else "OUT OF BOUNDS"))
    legs = P["TransitLib"] - 1.5 - P["HeadMargin"]
    tallLib = max(it.Shape.BoundBox.ZMax for it in fixed if it.Group.startswith(("LibTower", "LoopAB")))  # CHANGED
    Line("  tallest library-side fixed part z %.2f: L-E ceiling %.1f %s; A-B transit legs with margin %.1f" % (
        tallLib, P["LibCeiling"], "met" if tallLib <= P["LibCeiling"] + 1e-6 else "EXCEEDED, WARNING", legs))
    warn += 0 if tallLib <= P["LibCeiling"] + 1e-6 else 1
    Line()

    # ---- drive numbers
    Line("Worm stage")
    lam = math.atan(1.0 / P["WormPD"])     # module 1, single start: lead pi, so tan(lead angle) = 1 / pitch dia
    # CHANGED (v3, #282 review): the stall is judged against KHK's own rating basis. KHK's worm gear section
    # (catalog section 9, "Formula of worm gear's strength (JGMA405-01)" table) computes every allowable torque for
    # 600 min-1, uniform load, 26000 h, and "Starting torque less than 200% of rated torque. Less than 2 starts per
    # hour"; p. 345 gives PG1-50R1 1.96 N.m (Lewis). A stall is a rare peak, so it is held to 200% of the rating with
    # the factor 1.5; running loads are held to the rating itself. Two stall loads: the motor-limited one (the
    # stalled 17HS08 through the worm at the low friction bound) and the brief's S2 110 N at a pad, which is more
    # than the drive can push and so bounds it.
    stallCap = P["WheelStartFactor"] * P["WheelTorqueNm"]
    # CHANGED (v4, #300): with the 30T drives every stall load is held to KHK's rating itself (1.96 N.m) with the factor
    # 1.5 where it can be; the 200% starting-torque basis is printed for comparison. The motor's torque scales with the
    # driver current (P DriverCurrentA, 0.5 A by the owner's decision of 2026-11-28; torque ASSUMED proportional)
    cur = P["DriverCurrentA"]
    tMot = P["MotorTorqueNcm"] * cur / P["MotorRatedA"]
    tMotLow = P["MotorTorqueLowNcm"] * cur / P["MotorRatedA"]
    Line("  driver current %.2f A (%s): 17HS08 holding torque %.1f N.cm (16 N.cm at 1.0 A, ASSUMED proportional; %.1f N.cm "
         "on the lower listing)" % (cur, "owner decision 2026-11-28: the lowest setting on the common TB6600 DIP table; "
                                    "a bench step confirms it on the installed units' printed table"
                                    if P["DriverCurrentConfirmed"] else "ASSUMED, not confirmed", tMot, tMotLow))
    if not P["DriverCurrentConfirmed"]:
        warn += 1
        Line("  WARNING: the U and I driver current is not confirmed; the stall forces below hold only at %.2f A" % cur)
    etas = {}
    for mu in (P["MuDryLow"], 0.4):
        phi = math.atan(mu / math.cos(math.radians(20.0)))
        eta = math.tan(lam) / math.tan(lam + phi)
        etas[mu] = eta
        tq = tMot / 100.0 * 50 * eta
        marg = P["WheelTorqueNm"] / tq
        okW = marg >= 1.5
        bad += 0 if okW else 1
        Line("  mu %.1f: forward efficiency %.3f; a stalled 17HS08 (%.1f N.cm) puts %.2f N.m on the wheel (pad force %.0f N),"
             " against KHK's %.2f N.m (PG1-50R1): margin %.2f %s; against 200%% of it %.2f" % (
                 mu, eta, tMot, tq, tq / (g["R"] / 1000.0), P["WheelTorqueNm"], marg, "ok" if okW else "FAILED",
                 stallCap / tq))
    hangLibStall = sum(Weight(it) for it in LibCarriage(g, "A", g["LibPMin"]) if it.Role != "belt") + LA["StackN"]
    hangCartStall = max(sum(Weight(it) for it in CartCarriage(g, k, PadRange(g, k)[0]) if it.Role != "belt")
                        for k in "CD") + Mat["NCart"] * Mat["CartN"]
    # the motor-limited stall against the brief's S2 and the hand limit: at the low friction bound a stall pushes the
    # pad with this much; it stays under S2's 110 N, which the structure is checked for, and the 140 N hand limit
    fStall = tMot / 100.0 * 50 * etas[P["MuDryLow"]] / (g["R"] / 1000.0)
    okF = fStall <= LA["StallN"] + 1e-6
    bad += 0 if okF else 1
    Line("  motor-limited stall at the pad %.0f N (mu %.1f), under S2's %.0f N that every member is checked for %s; "
         "the hand limit is 140 N (ISO/TS 15066 Table A.2, belt study)" % (fStall, P["MuDryLow"], LA["StallN"],
                                                                          "ok" if okF else "FAILED"))
    fPeak = fStall * P["DriverPeakA"] / cur
    Line("    for information: the common TB6600 table lists 0.5 A with a 0.7 A peak (ASSUMED until the installed units' "
         "label is read); if the 16 N.cm rating follows the peak, a stall pushes the pad with %.0f N, under the 140 N hand "
         "limit, and the wheel sees %.2f N.m with the heavier side, %.2fx under its rating (the members are checked at "
         "S2's 110 N); the bench step reads the label" % (
             fPeak, (fPeak + max(hangLibStall, hangCartStall)) * g["R"] / 1000.0,
             P["WheelTorqueNm"] / ((fPeak + max(hangLibStall, hangCartStall)) * g["R"] / 1000.0)))
    fNext = fStall * P["DriverNextA"] / cur
    Line("    for information: at the table's next step up, %.1f A, a stall would push the pad with %.0f N, over S2's %.0f N "
         "and the 140 N hand limit, so the drivers stay at %.1f A" % (P["DriverNextA"], fNext, LA["StallN"], cur))
    # the run tensions' difference at the drive pulley: 110 N plus the heavier side's whole hanging weight (the preload
    # is on both runs and cancels); the other side is taken as weightless, which bounds it
    hangLib = sum(Weight(it) for it in LibCarriage(g, "A", g["LibPMin"]) if it.Role != "belt") + LA["StackN"]
    hangCart = max(sum(Weight(it) for it in CartCarriage(g, k, PadRange(g, k)[0]) if it.Role != "belt")
                   for k in "CD") + Mat["NCart"] * Mat["CartN"]
    s2N = LA["StallN"] + max(hangLib, hangCart)
    s2 = s2N * g["R"] / 1000.0
    marg = P["WheelTorqueNm"] / s2
    okW = marg >= 1.5
    bad += 0 if okW else 1
    Line("  S2: 110 N at a pad plus the heavier side's hanging weight (library %.1f N, cartridge %.1f N) = %.1f N at the "
         "pulley, %.2f N.m on the wheel, against KHK's %.2f: margin %.2f %s (v3's 60T: 2.48 N.m, over the rating)" % (
             hangLib, hangCart, s2N, s2, P["WheelTorqueNm"], marg, "ok" if okW else "FAILED"))
    for name, hang in (("library", hangLib), ("cartridge", hangCart)):
        s2t = (LA["StallN"] + hang) * g["R"] / 1000.0
        Line("    %s alone: %.2f N.m, %.2fx under the rating" % (name, s2t, P["WheelTorqueNm"] / s2t))
    # ADDED (#441): the stages' pin, hold-down, axial location, crash bound and service
    wl_, wb_ = WormStageChecks(g, fixed, refs, s2)
    out.extend(wl_)
    bad += wb_
    # CHANGED (v4): the owner decision of 2026-11-28 (Accept, inspect after stall) is retired by the 30T drives; its
    # inspection rule stays (stowage_interface.py OperatingRules)
    Line("  v3's owner decision (2026-11-28, Accept, inspect after stall) is retired: the S2 stall is %.2fx the life "
         "rating and the motor-limited stall %.2fx; the rule to inspect the worm wheel's teeth after any elevator stall or "
         "crash stays (operating rule)" % (s2 / P["WheelTorqueNm"], tMot / 100.0 * 50 * etas[P["MuDryLow"]] /
                                           P["WheelTorqueNm"]))
    # ADDED (v4): the running margin. Lifting the larger one-way load at the high friction bound, against the motor's
    # torque on its lower listing at the chosen current
    wA0 = sum(Weight(it) for it in LibCarriage(g, "A", g["LibPMin"]) if it.Role != "belt")
    wB0 = sum(Weight(it) for it in LibCarriage(g, "B", g["LibPMin"]) if it.Role != "belt")
    oneLib = wA0 - wB0 + LA["StackN"]
    wCs = {k: sum(Weight(it) for it in CartCarriage(g, k, PadRange(g, k)[0]) if it.Role != "belt") for k in "CD"}
    oneCart = max(wCs.values()) + Mat["NCart"] * Mat["CartN"] - min(wCs.values())
    for name, one in (("library", oneLib), ("cartridge", oneCart)):
        need = one * g["R"] / 1000.0 / 50 / etas[0.4] * 100.0
        m_ = tMotLow / need
        okR = m_ >= 1.5
        bad += 0 if okR else 1
        Line("  running, %s: the larger one-way load %.1f N needs %.2f N.cm at the motor (mu 0.4), against %.1f N.cm "
             "holding torque: margin %.1f %s" % (name, one, need, tMotLow, m_, "ok" if okR else "FAILED"))
    Line("    the running margins use holding torque; the 17HS08's pull-out torque at the move speed (U at 10 mm/s is 8.3 "
         "motor rev/s) was not read (no torque curve): UNVERIFIED, bench step 2 runs it at the capped feed with A full")
    # ADDED (v3, #282 review): with the worm locked, a hanging side takes up to its whole weight out of one span of
    # its loop, so each loop's preload must exceed the heavier side's hanging weight with the factor 1.25
    # CHANGED (#439): the preload is set within +-BeltTol (frequency method), so its least value must pass; the least
    # whole preload that would is printed, so a weight change shows how far it moved
    for name, t0, w in (("library", LA["BeltT0"], hangLib), ("cartridge", PC["BeltPreload"], hangCart)):
        okT = t0 - LA["BeltTol"] >= 1.25 * w - 1e-6
        bad += 0 if okT else 1
        Line("  %s belt preload %.0f +- %.0f N per run: at its least %.0f against 1.25 x its heavier side %.1f N = %.1f N"
             " (least whole preload that passes: %d N) %s" % (
                 name, t0, LA["BeltTol"], t0 - LA["BeltTol"], w, 1.25 * w,
                 int(math.ceil(1.25 * w + LA["BeltTol"] - 1e-6)), "ok" if okT else "FAILED (a span goes slack)"))
    # sliding speed: KHK lists 1 m/s for PG wheels without lubrication; the fastest storage move is P MaxFeedMmS
    # (CHANGED, v4: 20 mm/s, a cap the firmware issue must set on U and I) through 1.2 mm of belt per motor turn
    rps = P["MaxFeedMmS"] / SI.DriveMmPerMotorRev
    vs = math.pi * P["WormPD"] / 1000.0 * rps / math.cos(lam)
    okV = vs <= P["PgMaxSliding"]
    bad += 0 if okV else 1
    Line("  sliding speed at %.0f mm/s (%.2f motor rev/s): %.2f m/s, KHK's limit for PG dry %.1f m/s %s; the feed that "
         "reaches it is %.1f mm/s, so U and I must be capped under it in the firmware (Configuration.h gives the A (I) "
         "axis 33 mm/s and homes it at 25 mm/s today)" % (P["MaxFeedMmS"], rps, vs, P["PgMaxSliding"],
                                                          "ok" if okV else "FAILED",
                                  P["PgMaxSliding"] * math.cos(lam) / (math.pi * P["WormPD"] / 1000.0) *
                                  SI.DriveMmPerMotorRev))
    run = (P["NCart"] * 0.310 + 5.0 + 0.5) * g["R"] / 1000.0
    Line("  running: worst cartridge load %.1f N at r %.2f = %.2f N.m on the wheel shaft, margin %.1f" % (
        P["NCart"] * 0.310 + 5.5, g["R"], run, P["WheelTorqueNm"] / run))
    Line("  centre distance %.1f modelled (KHK mounting distance); print the housing at %.1f for backlash" % (
        P["CentreDist"], P["CentreDist"] + 0.1))
    # CHANGED (lane lib-alt): the bias is carriage A's steel (plate, bias bar, tab); checked against the study's 612 g
    steel = [it for it in LibCarriage(g, "A", g["LibPMin"]) if it.Role == "steel"]
    vol = sum(it.Shape.Volume for it in steel)
    okBias = vol * P["SteelDensity"] >= P["BiasG"] - 1e-6
    bad += 0 if okBias else 1
    Line("  library bias: %.0f g of steel in carriage A (%s), study 612 g (6 N) %s; lowest point z %.2f" % (
        vol * P["SteelDensity"], ", ".join(it.Name for it in steel), "ok" if okBias else "SHORT",
        min(it.Shape.BoundBox.ZMin for it in steel)))
    # ADDED (v3, #282 review): the bias that keeps the worm loaded one way is the imbalance of the two hanging sides,
    # not carriage A's steel. Over the travel A holds n masks and B NLib - n, so the least one-way load is A's moving
    # parts less B's less a full stack (n = 0). It must reach the study's 6 N for the worm's backlash to stay closed.
    wA = sum(Weight(it) for it in LibCarriage(g, "A", g["LibPMin"]) if it.Role != "belt")
    wB = sum(Weight(it) for it in LibCarriage(g, "B", g["LibPMin"]) if it.Role != "belt")
    net = wA - wB - LA["StackN"]
    okNet = net >= LA["BiasN"] - 1e-6
    bad += 0 if okNet else 1
    Line("  library one-way load: A's moving parts %.2f N less B's %.2f N less a full stack %.2f N = %.2f N at its least,"
         " against %.1f N %s" % (wA, wB, LA["StackN"], net, LA["BiasN"], "ok" if okNet else "FAILED"))
    Line()
    sl, nb = LibStructural(g, fixed)
    out += sl
    bad += nb
    # ADDED (v4, review): the library's 20T idler takes both runs (a 180 deg wrap) on its own two small bearings, whose
    # ratings the part's listing does not give. A typical 5 mm bore bearing that fits a 20T idler (MR105 class, C0 about
    # 0.17 kN each) is NOT READ here; on that assumption S2 would leave a static factor near 1.1. A warning until the
    # part's bearings are read (or a 20T idler with larger bearings is chosen)
    fI = STR.get("LibIdlerS2", 0.0)
    Line("  library top idler: %.0f N under S2 (%.0f N under S1) on a 5 mm shaft in two SKF 625-2Z; checked in the library "
         "structure section (static factor against SKF's C0 0.38 kN, rule 1.5); the 20T idler first chosen, on its own "
         "unrated bearings (MR105 class, C0 about 0.17 kN each), would have left about %.1f" % (
             fI, STR.get("LibIdlerS1", 0.0), 2 * 170.0 / fI if fI else 0.0))
    Line()
    # ---- CHANGED, new (lane cart-fixed): structural checks of the shared cartridge tower
    sl, rows, sb = CartStructure(g)
    out.extend(sl)
    bad += sb
    tl_, tb_ = TieJointChecks(g, fixed)       # ADDED (#458)
    out += tl_
    bad += tb_
    jl, jb = Joints(g, fixed, refs)
    out += jl
    bad += jb
    hl, hb_ = HoleChecks(g, fixed, refs)      # ADDED (#427)
    out += hl
    bad += hb_
    hs_, hsb_ = HeadSweep(g, fixed, refs)    # ADDED (#497): every proud head over the travel
    out += hs_
    bad += hsb_
    fh_, fhb_ = FlatHeadChecks(g, fixed, refs)    # ADDED (#497): flat-head rules 2 and 3
    out += fh_
    bad += fhb_
    gl_, gb_ = LigamentChecks(g, fixed)      # ADDED (#473, from #409's parked branch: the storage lead's gate)
    out += gl_
    bad += gb_
    nl_, nb_ = NutChecks(g, fixed, refs)     # ADDED (#473)
    out += nl_
    bad += nb_
    tl, tb_ = TieChecks(g, fixed, refs)
    out += tl
    bad += tb_
    bl, bb_ = BeamChecks(g, fixed, refs)        # ADDED (#387)
    out += bl
    bad += bb_
    jl2, jb2 = JunctionChecks(g, fixed, refs)   # ADDED (#502)
    out += jl2
    bad += jb2
    gl2, gb2 = MagazineChecks(g, fixed, refs)    # ADDED (#475)
    out += gl2
    bad += gb2
    ml, mb_, mw_ = MountChecks(g, fixed)        # ADDED (#442)
    out += ml
    bad += mb_
    warn += mw_
    xl, xb_, xw_ = TensionChecks(g, fixed)      # ADDED (#439)
    out += xl
    bad += xb_
    warn += xw_
    cl_, cb_, cw_ = CageLiftChecks(g, fixed, refs)    # ADDED (#482)
    out += cl_
    bad += cb_
    warn += cw_
    Line("Not modelled")
    Line("  belt and rack teeth; the screws themselves (CHANGED #427: their holes are cut from the fastener table and")
    Line("  checked under Holes; the screws are BoM lines); threads (drawn at the tap drill); covers over the pulley nips")
    Line("  and the worm mesh other than the two idler guards (#482: 15-105, 15-106); the tubes' supports; D's optional")
    Line("  beam (not placed); the beam elements inside")
    Line("  their holders, their slits and leads (the leads are keep-in channels, checked above); the mounts' T-nuts and")
    Line("  nylocs, the T-slot tie mounts and the shims (#442: BoM); the StorageTie's screws (their heads are checked in")
    Line("  the StorageTie end joints section)")
    return out, bad, warn


def SpineBaseJoints(g, fixed, refs, m2, mB):
    """ADDED (#436, #443, storage lead 2026-12-07): both spines' base joints. Each tube is clamped on its spigot, so
    friction carries the base moment: the screws' preload (T = K F d, at most the thread's strip strength / StripSF,
    from the engaged length: the screw's tip less one pitch, short of any bore by at least 0.5) times Mu times their
    spacing, against S1 (every fill state, with the sign of the moment about each axis), S3 (20 N at the highest pad,
    horizontal or at the far rim) and S2 (a slip at S2 is reported, not failed: the after-stall inspection applies).
    The play tilt a slip would leave, the spigot's bearing stress if it carried the S2 moment alone, the cartridge's
    axial M5, the floating bearing in 15-16, and each clamp screw's head and a 30 mm hex key from it against every
    part over the travel (13 states per tower)."""
    out, bad = [], 0
    kLo, kHi = Mat["TorqueK"]
    out.append("  Spine base joints (#443): each tube clamped on its spigot; friction mu %.2f (ASSUMED); T = K F d with K "
               "%.2f (medium threadlocker) to %.2f (dry), both ASSUMED: the highest preload (K %.2f) at most the "
               "thread's strip strength / %.1f, the lowest (K %.2f) for the clamp and the friction" % (
                   Mat["Mu"], kLo, kHi, kLo, Mat["StripSF"], kHi))

    def Strip(d, le, yld):
        return math.pi * d * le / 2.0 * 0.58 * yld

    def CentroidX(s_):
        sols = s_.Solids
        v_ = sum(x_.Volume for x_ in sols)
        return sum(x_.Volume * x_.CenterOfMass.x for x_ in sols) / v_

    def Sign(vals):
        lo, hi = min(vals), max(vals)
        return lo, hi, ("REVERSES" if lo < 0.0 < hi else "one-sided")

    hand = Mat["HandN"]
    # ---- library: the foot's spigot (LA FootSpigot)
    fs = LA["FootSpigot"]
    x0, w, ft = LA["SpineX"][0], LA["SpineWall"], LA["FinT"]
    spx0 = x0 + w + fs["Gap"]
    hf = x0 - ft
    tip = hf + fs["ScrewL"]
    le = tip - spx0 - Mat["LeadIn"]["M5"]
    tipGap = fs["X1"] - tip
    pre, preHi = fs["Torque"] * 1000.0 / (kHi * 5.0), fs["Torque"] * 1000.0 / (kLo * 5.0)
    stp = Strip(5.0, le, Mat["AlYield"])
    dz = abs(fs["ScrewZ"][1] - fs["ScrewZ"][0])
    cap = Mat["Mu"] * pre * dz
    sp = SpineSection()
    yS, xS = sp["yc"], sp["xc"]
    nMax = SI.Counts["LibMax"]
    wMask = LA["StackN"] / nMax
    mc = {}
    for key in ("A", "B"):
        parts = LibCarriage(g, key, g["LibPMax"])
        cx, cy = g["Col"][key]
        mc[key] = (sum(Weight(it) * (CentroidY(it.Shape) - yS) for it in parts),
                   sum(Weight(it) * (CentroidX(it.Shape) - xS) for it in parts), cx, cy)
    mx_, my_ = [], []
    for nA in range(nMax + 1):
        for nB in range(nMax + 1 - nA):
            mx_.append(mc["A"][0] + mc["B"][0] + wMask * (nA * (mc["A"][3] - yS) + nB * (mc["B"][3] - yS)))
            my_.append(mc["A"][1] + mc["B"][1] + wMask * (nA * (mc["A"][2] - xS) + nB * (mc["B"][2] - xS)))
    sX, sY = Sign(mx_), Sign(my_)
    zJ = LA["FootZ1"]
    farL = max(abs(g["Col"][k][1] - yS) + P["LibPadR1"] for k in "AB")
    m3 = hand * max(g["LibPMax"] - zJ, farL)
    s1 = max(abs(sX[0]), abs(sX[1]), abs(sY[0]), abs(sY[1]))
    tilt = 2 * fs["Gap"] / fs["H"]
    bearing = 6 * m2 / ((fs["X1"] - spx0) * fs["H"] ** 2)
    ok = le > 0 and tipGap >= 0.5 - 1e-9 and stp / preHi >= Mat["StripSF"] - 1e-9 and cap >= max(s1, m3) - 1e-9 and \
        bearing <= LA["SAl"]
    bad += 0 if ok else 1
    out.append("    library (15-11): 2 x M5 x %.0f at z %s, %.1f apart, through the fin from x %.2f: tip %.2f short of the "
               "open bore, %.2f engaged in the 6061 spigot, strip %.0f N; at %.1f N.m a preload of %.0f..%.0f N "
               "(strip / %.2f at the highest); friction at the lowest %.2f N.m  %s" % (
                   fs["ScrewL"], "/".join("%.2f" % z for z in fs["ScrewZ"]), dz, hf, tipGap, le, stp, fs["Torque"],
                   pre, preHi, stp / preHi, cap / 1000.0, "ok" if ok else "FAILED"))
    out.append("      S1 base moment over every fill (A 0..%d, B 0..A's rest, %.2f N a mask; carriages at their parts' "
               "centroids): about x %.2f..%.2f N.m, %s; about y %.2f..%.2f N.m, %s (the StorageTie props y)" % (
                   nMax, wMask, sX[0] / 1000.0, sX[1] / 1000.0, sX[2], sY[0] / 1000.0, sY[1] / 1000.0, sY[2]))
    out.append("      no slip in S1 (%.2f) or S3 (%.2f N.m: %.0f N at the highest pad, %.0f over the joint, or at the far "
               "rim, %.0f out); S2 %.2f N.m %s; a slip would leave the play's tilt, %.4f rad (2 x %.3f over %.0f), "
               "%.3f mm at the far rim; spigot bearing at S2 alone %.1f MPa (<= %.0f)" % (
                   s1 / 1000.0, m3 / 1000.0, hand, g["LibPMax"] - zJ, farL, m2 / 1000.0,
                   "within the friction, no slip" if m2 <= cap else "SLIPS (reported: inspect after a stall, re-teach)",
                   tilt, fs["Gap"], fs["H"], tilt * farL, bearing, LA["SAl"]))
    # ---- cartridge: saddle, spigot, axial M5, the tube's clamp
    q = CartGeom(g)
    scx, scy = CartSpigotXY(q)
    hw = PC["SpigotW"] / 2
    sx0 = q["SpineX"][0]
    tipC = sx0 + PC["ClampL"]
    boreS = scx - 2.75
    leC = tipC - (scx - hw) - Mat["LeadIn"]["M4"]
    tipGapC = boreS - tipC
    preC, preCHi = PC["ClampTorque"] * 1000.0 / (kHi * 4.0), PC["ClampTorque"] * 1000.0 / (kLo * 4.0)
    stpC = Strip(4.0, leC, Mat["StYield"])
    dzC = abs(PC["ClampZ"][1] - PC["ClampZ"][0])
    capC = Mat["Mu"] * preC * dzC
    s1c = STR.get("CartS1Base", [])
    cX = Sign([v[1] for v in s1c])
    cY = Sign([v[2] for v in s1c])
    zJc = PC["SaddleZ1"]
    padTop = max(PadRange(g, k)[1] for k in "CD")
    farC = max(math.hypot(g["Col"][k][0] - scx, g["Col"][k][1] - scy) + PC["PadR"] for k in "CD")
    m3c = hand * max(padTop - zJc, farC)
    s1C = max(abs(cX[0]), abs(cX[1]), abs(cY[0]), abs(cY[1]))
    boreC = PC["SpineBX"] - 2 * PC["SpineWall"]
    gapC = (boreC - PC["SpigotW"]) / 2
    tiltC = 2 * gapC / PC["SpigotH"]
    bearingC = 6 * mB / (PC["SpigotW"] * PC["SpigotH"] ** 2)
    ok = leC > 0 and tipGapC >= 0.5 - 1e-9 and stpC / preCHi >= Mat["StripSF"] - 1e-9 and \
        capC >= max(s1C, m3c) - 1e-9 and bearingC <= Mat["StYield"] / Mat["YieldSF"] and bool(s1c)
    bad += 0 if ok else 1
    out.append("    cartridge (15-60 on 15-38): spigot %.2f square (%.3f a side to the %.2f bore), %.0f long, grooved %.1f "
               "deep under the rails' M2; 2 x M4 x %.0f at z %s, %.1f apart, from x %.2f: tip %.2f short of the axial "
               "bore, %.2f engaged in the 1018 spigot, strip %.0f N; at %.2f N.m a preload of %.0f..%.0f N (strip / %.2f "
               "at the highest); friction at the lowest %.2f N.m  %s" % (
                   PC["SpigotW"], gapC, boreC, PC["SpigotH"], PC["RailGroove"][1], PC["ClampL"],
                   "/".join("%.0f" % z for z in PC["ClampZ"]), dzC, sx0, tipGapC, leC, stpC, PC["ClampTorque"], preC,
                   preCHi, stpC / preCHi, capC / 1000.0, "ok" if ok else "FAILED"))
    out.append("      S1 base moment over every fill (C holds 1..%d, D the rest; CartStructure): bending in y %.2f..%.2f N.m, "
               "%s; bending in x %.2f..%.2f N.m, %s" % (
                   len(s1c), cX[0] / 1000.0, cX[1] / 1000.0, cX[2], cY[0] / 1000.0, cY[1] / 1000.0, cY[2]))
    wMov = sum(Weight(m) for m in Moving(g, "cart", 0.0)[0] if m.Role != "belt") + Mat["NCart"] * Mat["CartN"]
    fAcc = wMov * Mat["TowerAccel"] / 9810.0
    out.append("      I-axis starts and stops: %.3f N (the carriages and %d cartridges at %.0f mm/s^2), %.3f N.m at the far "
               "edge, %.1f %% of the S1 range: no new sign, and within the friction" % (
                   fAcc, Mat["NCart"], Mat["TowerAccel"], fAcc * farC / 1000.0,
                   100.0 * fAcc * farC / max(1e-9, s1C)))
    out.append("      no slip in S1 (%.2f) or S3 (%.2f N.m: %.0f N at the highest pad, %.0f over the joint, or at the far "
               "edge, %.0f out); S2 %.2f N.m %s; a slip would leave the play's tilt, %.4f rad, %.3f mm at the far "
               "edge; spigot bearing at S2 alone %.1f MPa (<= %.0f)" % (
                   s1C / 1000.0, m3c / 1000.0, hand, padTop - zJc, farC, mB / 1000.0,
                   "within the friction, no slip" if mB <= capC else "SLIPS (reported: inspect after a stall, re-teach)",
                   tiltC, tiltC * farC, bearingC, Mat["StYield"] / Mat["YieldSF"]))
    # the axial M5: from the counterbore's floor through the spigot and the saddle, tapped through the base bar
    cr, cd = PC["AxialCbore"]
    zHead = PC["SaddleZ1"] + PC["SpigotH"] - cd
    zTip = zHead - PC["AxialL"]
    barTop, barBot = q["BaseTop"], PC["BasePostZ1"]
    leA = min(barTop, zHead) - max(barBot, zTip + Mat["LeadIn"]["M5"])
    preA, preAHi = PC["AxialTorque"] * 1000.0 / (kHi * 5.0), PC["AxialTorque"] * 1000.0 / (kLo * 5.0)
    stpA = Strip(5.0, leA, Mat["A36Yield"])
    aS = min(PC["SpineX1"] - PC["SaddleX0"], PC["SpineBY"])
    needS, needP = 6 * mB / aS, 6 * mB / PC["SpigotW"]
    tipSolid = Cyl(2.5, zTip, barBot, scx, scy)
    tipNear = min([(Gap(tipSolid, o.Shape), o.Name) for o in fixed if o.Name != "BaseBarCD" and
                   o.Role not in ("belt", "zone") and Near(tipSolid, o.Shape, 10.0)] + [(99.0, "-")])
    ok = stpA / preAHi >= Mat["StripSF"] - 1e-9 and preA >= needS - 1e-9 and tipNear[0] >= P["MinGap"] - 1e-9 and \
        zTip + Mat["LeadIn"]["M5"] <= barBot + 1e-9
    bad += 0 if ok else 1
    out.append("    cartridge axial M5 x %.0f (head at z %.2f in a %.1f x %.1f counterbore): %.2f engaged in the A36 base "
               "bar, strip %.0f N; at %.1f N.m a preload of %.0f..%.0f N (strip / %.2f at the highest); needs %.0f N to "
               "keep the saddle's %.2f contact closed at S2 (reported: %.0f N at the spigot's %.2f base if it took the "
               "whole moment, which the tube's end face shares); tip %.1f under the bar, %.2f from %s  %s" % (
                   PC["AxialL"], zHead, 2 * cr, cd, leA, stpA, PC["AxialTorque"], preA, preAHi, stpA / preAHi, needS,
                   aS, needP, PC["SpigotW"], barBot - zTip, tipNear[0], tipNear[1], "ok" if ok else "FAILED"))
    # the heads and a 30 mm hex key from each, along -x, against every part over the travel but the part it seats on
    envs = []
    for zs_ in fs["ScrewZ"]:
        envs.append(("library M5 at z %.2f" % zs_, "SpineFin",
                     CylX(4.25, hf - 5.0, hf, fs["ScrewY"], zs_).fuse(CylX(2.5, hf - 35.0, hf - 5.0, fs["ScrewY"], zs_))))
    for zc in PC["ClampZ"]:
        envs.append(("cartridge M4 at z %.0f" % zc, "CartSpine",
                     CylX(3.5, sx0 - 4.0, sx0, scy, zc).fuse(CylX(1.8, sx0 - 34.0, sx0 - 4.0, scy, zc))))
    statics = [o for o in list(fixed) + list(refs) if o.Role not in ("belt", "zone")]
    worst = {}
    for i in range(13):
        t = i / 12.0
        mv = [m for m in Moving(g, "lib", t)[0] + Moving(g, "cart", t)[0] if m.Role != "belt"]
        for nm, seat, env in envs:
            for o in (statics if i == 0 else []) + mv:
                if o.Name == seat or not Near(env, o.Shape, 5.0):
                    continue
                d_ = Gap(env, o.Shape)
                if nm not in worst or d_ < worst[nm][0]:
                    worst[nm] = (d_, o.Name)
    for nm, seat, env in envs:
        d_, on = worst.get(nm, (99.0, "nothing within 5"))
        ok = d_ >= P["MinGap"] - 1e-9
        bad += 0 if ok else 1
        out.append("    %s: head and a 30 mm hex key along -x, seated on %s: nearest %.2f (%s) over 13 states per tower "
                   "(>= %.1f)  %s" % (nm, seat, d_, on, P["MinGap"], "ok" if ok else "FAILED"))
    # 15-16: the floating bearing, its inner ring clear of every part on the shaft
    b608 = P["B608"]
    for yb in P["LibShaftBlocks"]:
        b0 = yb + (LA["PillowT"] - b608[2]) / 2
        b1 = b0 + b608[2]
        # the inner ring as a ring r 4..6.05 (608 inner ring OD about 12.1, ASSUMED) against every fixed part but the
        # shaft, this 608 and its block, within 10 mm; the nearest on each side of it in y
        ring = RingY(b608[0] / 2, 6.05, b0, b1, P["LibShaftX"], P["ShaftZ"])
        skip = {"LibCommonShaft", "Shaft608Lib_y%.0f" % yb, "ShaftBlockLib_y%.0f" % yb}
        lo, hi, near = (99.0, "-"), (99.0, "-"), []
        for it in fixed:
            if it.Name in skip or it.Role in ("belt", "zone") or not Near(ring, it.Shape, 10.0):
                continue
            d_ = Gap(ring, it.Shape)
            near.append((d_, it.Name))
            cy_ = (it.Shape.BoundBox.YMin + it.Shape.BoundBox.YMax) / 2
            if cy_ < (b0 + b1) / 2:
                lo = min(lo, (d_, it.Name))
            else:
                hi = min(hi, (d_, it.Name))
        # CHANGED (#481, teardown C9): the seat is a through bore, so nothing stops the outer ring: the bearing walks
        # until its inner ring meets the part beside it (lo, hi), plus the shaft's end play; at either end of that walk
        # at least PillowWalkMin of the outer ring stays in the bore. At a stop the turning neighbour (the printed drive
        # flange 15-33, 25 OD, at -y; the collar at +y) can also touch the outer ring's face: accepted, no spacer
        # (#481 review; ASSEMBLY.md, 15-16): the floating 608 carries no axial load (the F608 pair locates the
        # shaft), so it reaches a stop only by creeping, and the force there is bounded by the outer ring's slip in
        # its bore; the shaft turns at most 20 RPM (20 mm/s over the 30T GT2's 60 mm a turn)
        bn_ = {it_.Name: it_ for it_ in fixed}
        playS = Gap(bn_["LibDriveSpacerFace"].Shape, bn_["LibBearing608WallLow"].Shape) + Gap(
            bn_["LibDriveSpacerHub"].Shape, bn_["LibBearing608WallHigh"].Shape)
        y0b, y1b = yb, yb + LA["PillowT"]
        engLo = min(b1 - lo[0] - playS, y1b) - max(b0 - lo[0] - playS, y0b)
        engHi = min(b1 + hi[0] + playS, y1b) - max(b0 + hi[0] + playS, y0b)
        ok = bool(near) and min(near)[0] >= LA["FloatGapMin"] - 1e-9 and lo[1] != "-" and hi[1] != "-" and \
            min(engLo, engHi) >= LA["PillowWalkMin"] - 1e-9
        bad += 0 if ok else 1
        out.append("    15-113 at y %.0f: the floating 608 (y %.1f..%.1f) in a 22 H7 through seat (#496: reamed from the CNC part's 21.75 pilot), the outer ring "
                   "free to slide; its inner ring %.2f from %s at -y and %.2f from %s at +y, %d parts within 10 checked "
                   "(>= %.1f, nothing locates it); walked to either stop (plus the end play %.2f) %.2f and %.2f of the "
                   "outer ring stay in the bore (>= %.1f); at a stop the turning flange or collar may touch the outer "
                   "ring's face, a light rub at <= 20 RPM bounded by the ring's slip in the bore (accepted, #481 "
                   "review: ASSEMBLY.md, the shaft plate)  %s" % (
                       yb, b0, b1, lo[0], lo[1], hi[0], hi[1], len(near), LA["FloatGapMin"], playS, engLo, engHi,
                       LA["PillowWalkMin"], "ok" if ok else "FAILED"))
    return out, bad


def EdgeTapChecks(g):
    """CHANGED (#497; coordinator ruling on #497 CS3.1, the storage lead's gates of 2026-12-09): the screws that were
    tapped into a plate's edge (#427, the edge-tap rule) now go into DIN 562 square nuts in windows (SqNutCut), which
    stop the nut turning (the window is narrower than the nut's diagonal; no friction credit). For each such joint: at
    S1 and S3 the load under 10 % of the screw's allowable (the rule kept); at S2 and at the highest preload (Mat
    TorqueK 0.15 at SqNutTorque) the nut's bearing on the window's wall (the nut's width beside the slot over the nut
    inside the sheet) and the shear-out of the wall between the window and the edge (two planes at the window's ends,
    the wall's height across the sheet) within the part's allowable (yield / 1.5); the thin nut's strip (its proof load,
    SqNutProof x the stress area, ASSUMED) at least StripSF x the highest of the S2 load and the preload; the windows'
    least web (SqNutWeb) from the Holes section. Tab B's printed pilots: their strip against the highest preload and the
    S2 pull, and the clamp left after half the lowest preload creeps away (Mat PrintCreepLoss) against the S1 pull. The
    pad arm's section at its near window (the slot cuts its top) is checked against the S2 bending there."""
    out, bad = ["  Square nut joints (#497, were edge-tapped (#427)): S1/S3 load under 10 %% of the allowable; at S2 and at "
                "the highest preload the nut's bearing on its window's wall and the wall's shear-out within yield / %.1f; "
                "the thin nut's strip (DIN 562, proof ASSUMED: class 04 steel %.0f MPa, 18-8 %.0f MPa) at least %.1f x "
                "the larger load; the window stops the nut turning (no friction counted); web >= %.1f (Holes)" % (
                    Mat["YieldSF"], SqNutProof["M3"], SqNutProof["M2.5"], Mat["StripSF"], SqNutWeb)], 0
    aBo = Mat["BoltYield"] / Mat["YieldSF"]
    rows = []
    # pad disc to arm: a rim load tips the disc about the arm's top edge on the far side; the two screws on the arm's
    # line hold it over half the arm's width (as #427's edge-tap row)
    for k in "AB":
        cx, cy = g["Col"][k]
        lev = LA["ArmX"][0] - (cx - P["LibPadR1"])
        arm = (LA["ArmX"][1] - LA["ArmX"][0]) / 2
        n = len(FX["DiscScrewDy"])
        f3, f2 = Mat["HandN"] * lev / arm / n, LA["StallN"] * lev / arm / n
        yl = Mat["StYield"] if k == "A" else Mat["AlYield"]
        rows.append(("pad disc %s to arm (%s)" % (k, "mild steel" if k == "A" else "6061"), "M3", SqNutTorque, f3, f2,
                     yl, FX["DiscNutIn"], LA["ArmX"][1] - LA["ArmX"][0],
                     "S3 20 N at the far rim, %.1f from the arm's far edge, over half its width %.3f" % (lev, arm)))
    # library idler cheeks' draw screws (#439): the idler's load shared by four; S1 the belt's preload. They set the
    # take-up and carry the belt's load share: no torque (their tension is the load)
    n4 = sum(len(v) for v in LA["CheekScrewX"].values())
    f1c = 2 * (LA["BeltT0"] + LA["BeltTol"]) / n4
    rows.append(("library idler cheek draw screws (6061)", LA["CheekScrewSize"], None, f1c, STR["LibIdlerS2"] / n4,
                 Mat["AlYield"], LA["CheekNutIn"], LA["CheekT"],
                 "S1 the loop's preload on the idler, S2 the idler's S2 load, shared by %d; set by the take-up, no "
                 "torque" % n4))
    # library tab A to its plate (#439): the farthest screw (tab B: printed pilots, below)
    tj = TabJoint(g, "A")[0]
    s1 = tj * (LA["BeltT0"] + LA["BeltTol"]) / LibRunS2(g)
    rows.append(("library tab A to its plate (mild steel)", "M3", SqNutTorque, s1, tj, Mat["StYield"], LA["TabNutIn"],
                 sum(LA["TabALayers"]), "S1 the run's preload, S2 its S2 pull"))
    for nm, sz, tq, f1, f2, yl, h, t, why in rows:
        s_, m_ = SqNutData[sz]
        slot = SqNutSlot[sz]
        d = float(sz[1:])
        proof = SqNutProof[sz] * StressArea[sz]
        pHi = (1 + Mat["ScaleTol"]) * tq * 1000.0 / (Mat["TorqueK"][0] * d) if tq else 0.0
        # ADDED (#497, storage lead): the least preload (K 0.20; none of these joints holds a printed part, so no creep
        # loss) at least the S1/S3 load
        pLo = (1 - Mat["ScaleTol"]) * tq * 1000.0 / (Mat["TorqueK"][1] * d) if tq else None
        frac = f1 / (aBo * StressArea[sz])
        aBr = (s_ - slot) * min(s_, t)
        aSh = 2 * h * t
        alB, alS = yl / Mat["YieldSF"], 0.58 * yl / Mat["YieldSF"]
        fMax = max(f2, pHi)
        sBr, sSh = fMax / aBr, fMax / aSh
        ok = frac < 0.10 and sBr <= alB + 1e-9 and sSh <= alS + 1e-9 and proof >= Mat["StripSF"] * fMax - 1e-9 and \
            h >= SqNutWeb - 1e-9 and (pLo is None or pLo >= f1 - 1e-9)
        bad += 0 if ok else 1
        out.append("    %-40s %s: S1/S3 %.0f N, %.1f %% (< 10); S2 %.0f N, %s; on the larger %.0f N: bearing %.1f MPa "
                   "on %.1f mm^2 (<= %.0f), shear-out %.1f MPa over 2 x %.2f x %.2f (<= %.0f), nut strip %.0f N >= %.1f x "
                   "%.0f  %s  (%s)" % (
                       nm, sz, f1, 100 * frac, f2,
                       "at %.2f N.m the highest preload %.0f N, the least %.0f N (K %.2f) >= the S1/S3 load" % (
                           tq, pHi, pLo, Mat["TorqueK"][1]) if tq else "no torque (the take-up sets the tension)", fMax,
                       sBr, aBr,
                       alB, sSh, h, t, alS, proof, Mat["StripSF"], fMax, "ok" if ok else "FAILED", why))
    # ADDED (#497): tab B's screws thread-form into printed PET-CF pilots (storage lead's rows): the thread's strip,
    # pi d Le / 2 at 0.58 x the print's short-term limit (Mat PrintBearing, ASSUMED), at least StripSF x the highest
    # preload at TabBTorque and 1.5 x the S2 pull; and the clamp left after half the lowest preload creeps away (Mat
    # PrintCreepLoss) at least the S1 pull per screw
    tjB = TabJoint(g, "B")[0]
    s1B = tjB * (LA["BeltT0"] + LA["BeltTol"]) / LibRunS2(g)
    le = LA["TabBPilotIn"] - Mat["LeadIn"]["M3"]
    stS = math.pi * 3.0 * le / 2.0 * 0.58 * Mat["PrintBearing"][0]
    pHiB = (1 + Mat["ScaleTol"]) * LA["TabBTorque"] * 1000.0 / (Mat["TorqueK"][0] * 3.0)
    pLoB = (1 - Mat["ScaleTol"]) * LA["TabBTorque"] * 1000.0 / (Mat["TorqueK"][1] * 3.0)
    left = pLoB * (1.0 - Mat["PrintCreepLoss"])
    okB = stS >= Mat["StripSF"] * pHiB - 1e-9 and stS >= 1.5 * tjB - 1e-9 and left >= s1B - 1e-9
    bad += 0 if okB else 1
    out.append("    library tab B to its plate (PET-CF, printed pilots): the printed thread's strip %.0f N (%.1f engaged) "
               "against %.1f x the highest preload %.0f N at %.2f N.m and 1.5 x the S2 pull %.0f N; after creep %.0f N of "
               "clamp (half the lowest %.0f N) against the S1 pull %.0f N  %s  (Mat PrintBearing, PrintCreepLoss "
               "ASSUMED)" % (stS, le, Mat["StripSF"], pHiB, LA["TabBTorque"], tjB, left, pLoB, s1B,
                             "ok" if okB else "FAILED"))
    # ADDED (#497): tab B's two clamp screws thread-form into printed pilots in the pocket's floor at the same torque:
    # their strip at the highest preload; the rack's pull goes through their shanks in bearing (Tension, tab B)
    cbB = ClampPlateBox(g, "B", 0.0).BoundBox
    tx0B, tx1B = LibTabX(g, "B")
    leC = max(x_ for x_ in ScrewLengths if x_ <= cbB.XMax - tx0B - HoleWallPrint + 1e-9) - (cbB.XMax - (tx1B - LA["RackT"]))
    leC -= Mat["LeadIn"]["M3"]
    stC = math.pi * 3.0 * leC / 2.0 * 0.58 * Mat["PrintBearing"][0]
    # CHANGED (#497): their own torque ClampBTorque: the floor's thread is short; they only hold the rack and the belt
    # ends down against the teeth's separating force (Joints: the run's S2 pull x tan 20 deg, shared), which the clamp
    # left after half the lowest preload creeps away must still hold
    pHiC = (1 + Mat["ScaleTol"]) * LA["ClampBTorque"] * 1000.0 / (Mat["TorqueK"][0] * 3.0)
    pLoC = (1 - Mat["ScaleTol"]) * LA["ClampBTorque"] * 1000.0 / (Mat["TorqueK"][1] * 3.0) * (1.0 - Mat["PrintCreepLoss"])
    sep = LibRunS2(g) * math.tan(math.radians(20.0)) / 2
    okC = stC >= Mat["StripSF"] * pHiC - 1e-9 and pLoC >= sep - 1e-9
    bad += 0 if okC else 1
    out.append("    library clamp B screws (PET-CF, printed pilots in the pocket's floor): the printed thread's strip %.0f N "
               "(%.1f engaged) against %.1f x the highest preload %.0f N at %.2f N.m; after creep %.0f N of clamp "
               "against the teeth's separating force at S2 %.0f N per screw  %s" % (
                   stC, leC, Mat["StripSF"], pHiC, LA["ClampBTorque"], pLoC, sep, "ok" if okC else "FAILED"))
    # ADDED (#497, storage lead's ruling (a)): the pad rings' screws come up from under the disc into SendCutSend's
    # taps in the ring (no countersink in the pick face): the ring's thread at RingTorque, its strip at least StripSF x
    # the highest preload, and the tip under the ring's top (the pick face stays flush)
    for k in "AB":
        eng = FX["RingScrewL"][k] - LA["PadDiscT"][k]
        le = eng - Mat["LeadIn"]["M3"]
        yl = Mat["StYield"] if k == "A" else Mat["AlYield"]
        stR = math.pi * 3.0 * le / 2.0 * 0.58 * yl
        pHiR = (1 + Mat["ScaleTol"]) * LA["RingTorque"] * 1000.0 / (Mat["TorqueK"][0] * 3.0)
        below = LA["PadRingT"][k] - eng
        okR = stR >= Mat["StripSF"] * pHiR - 1e-9 and below >= 0.0 and Mat["HandN"] / 3 <= stR / Mat["StripSF"]
        bad += 0 if okR else 1
        out.append("    pad ring %s screws (%s, SendCutSend taps, from under the disc): M3 x %.0f, %.2f engaged (%.2f past the "
                   "lead-in), the ring's thread strip %.0f N against %.1f x the highest preload %.0f N at %.2f N.m; the "
                   "tip %.2f under the pick face  %s" % (
                       k, "mild steel" if k == "A" else "6061", FX["RingScrewL"][k], eng, le, stR, Mat["StripSF"], pHiR,
                       LA["RingTorque"], below, "ok" if okR else "FAILED"))
    # ADDED (#497, storage lead's ruling (d)): the reversed sole joints, tapped in the MIC-6 sole by SendCutSend: the
    # sole's thread at the joint's torque, its strip at least StripSF x the highest preload; the tip over the bench face
    q_ = CartGeom(g)
    for nm, sz, L_, above, tq in (
            ("608 carriers to the soles, M4 button head from above on the foot", "M4", FX["CarrierScrewL"],
             PC["CarrierFoot"][1] - SoleT, FX["CarrierTorque"]),
            ("base bar and posts to the cartridge sole, M5 from the bar's top on a washer", "M5", FX["PostScrewL"],
             q_["BaseTop"] + FX["PostWasherT"] - SoleT, FX["PostTorque"])):
        d = float(sz[1:])
        eng = L_ - above
        tip = SoleT - eng
        le = eng - Mat["LeadIn"][sz]
        stS = math.pi * d * le / 2.0 * 0.58 * Mat["SoleYield"]
        pHiS = (1 + Mat["ScaleTol"]) * tq * 1000.0 / (Mat["TorqueK"][0] * d)
        okS = stS >= Mat["StripSF"] * pHiS - 1e-9 and tip >= 0.5 - 1e-9
        bad += 0 if okS else 1
        out.append("    %s (#497): %s x %.0f, %.2f in the sole's thread (%.2f past the lead-in), its strip %.0f N (MIC-6 "
                   "%.1f MPa) against %.1f x the highest preload %.0f N at %.2f N.m; the tip %.2f over the bench face  "
                   "%s" % (nm, sz, L_, eng, le, stS, Mat["SoleYield"], Mat["StripSF"], pHiS, tq, tip,
                           "ok" if okS else "FAILED"))
    # the pad arm's section where its near window's slot cuts the top edge: the S2 rim load's moment there
    for k in "AB":
        c = LibCarriageY(k)
        cx, cy = g["Col"][k]
        towardPlate = 1.0 if (c["plateOut"] - cy) > 0 else -1.0
        dys = [cy + towardPlate * dy for dy in FX["DiscScrewDy"]]
        ys = max(dys, key=lambda y_: -abs(y_ - c["plateOut"]))      # the screw nearest the plate
        yFar = cy - towardPlate * P["LibPadR1"]
        lev = abs(yFar - ys)
        seat = LA["PadDiscLayerT"][k] + FX["DiscNutIn"]
        cut = SqNutScrewL("M3", seat) - LA["PadDiscLayerT"][k] + SqNutPast
        hEff = LA["ArmD"] - max(cut, FX["DiscNutIn"] + SqNutWin["M3"][1])
        t = LA["ArmX"][1] - LA["ArmX"][0]
        sig = LA["StallN"] * lev / (t * hEff ** 2 / 6.0)
        yl = (Mat["StYield"] if k == "A" else Mat["AlYield"]) / Mat["YieldSF"]
        ok = sig <= yl + 1e-9
        bad += 0 if ok else 1
        out.append("    pad arm %s at its near window (y %.1f): the slot and window cut its top %.2f deep, %.2f of its %.0f "
                   "left; the S2 110 N at the far rim %.1f away: %.1f MPa (<= %.0f) %s" % (
                       k, ys, LA["ArmD"] - hEff, hEff, LA["ArmD"], lev, sig, yl, "ok" if ok else "FAILED"))
    return out, bad


def RailScrewZ12(tap=2.5):
    """ADDED (#481, teardown C13): the MGN12 rail screws' heights: the rail's holes at Mgn12Pitch, centred on the rail
    (#427), none into the foot (#436), then every Mgn12Skip-th from the lowest and always the highest (both end screws
    kept). tap: the M3 tap drill (FastData)."""
    ra, rb = LA["RailZ"]
    n12 = int((rb - ra) // FX["Mgn12Pitch"]) + 1
    e12 = ((rb - ra) - (n12 - 1) * FX["Mgn12Pitch"]) / 2
    zs = [ra + e12 + i * FX["Mgn12Pitch"] for i in range(n12)]
    zs = [z for z in zs if z - tap / 2 >= LA["FootZ1"] + 1.0]
    return [z for i, z in enumerate(zs) if i % FX["Mgn12Skip"] == 0 or i == len(zs) - 1]


def RailScrewChecks(g):
    """ADDED (#481, teardown C13; coordinator ruling: a rail-screw row before any hole is skipped). Each rail screw's
    tension from a block's pull-off and its lateral force, the rail prying about its edge (lateral force x rail height
    over half the rail's width), all on ONE screw: a block can stand over a single screw at any pitch, so this bound
    does not change with the pitch. The pitch enters through the rail's span: a block pulling off between two screws
    bends the rail (simply supported over the span, the section less its counterbore: (W - Cbd) H^3 / 12, ASSUMED), and
    the lifted block tilts the carriage over the block pitch to the far rim; that is added to the S1 chain. Gates: S1,
    the joint stays closed (load <= the lowest preload / 1.5); the preload within strip / StripSF; S2, the load within
    strip / 1.5 and the bolt allowable; a joint that opens at S2 is reported (check the rail's straightness after a
    stall). Library pitch: FX Mgn12Pitch x Mgn12Skip; MGN7 keeps every hole (ruling). HIWIN gives no rail-screw load
    guidance in the catalog read (G99TE24-2410); the model is this generator's, ASSUMED. The bolt allowable is class
    12.9's (Mat RailBoltYield / YieldSF, #481 review): the rail screws are bought in 12.9, not the 304 kits."""
    out, bad = ["  Rail screws (ADDED #481, teardown C13): a block's pull-off and lateral force on one screw (any pitch); "
                "the span between screws in the S1 chain; class 12.9 screws (McMaster 91290A113 M3 x 8, 91290A013 M2 x 6)"], 0
    kLo, kHi = Mat["TorqueK"]
    aBo = Mat["RailBoltYield"] / Mat["YieldSF"]
    As = {"M2": 2.07, "M3": 5.03}
    pitch12 = FX["Mgn12Pitch"] * FX["Mgn12Skip"]
    # (label, size, d, tapped wall, its yield, rail W, H, Cbd, loads per block, pitch now, pitch before)
    rows = [("library MGN12 into the 6061 tube", "M3", 3.0, LA["SpineWall"], Mat["AlYield"], LA["RailW"], LA["RailH"],
             FX["Mgn12Cbd"], [STR["LibRail" + k] for k in "AB" if "LibRail" + k in STR], pitch12, FX["Mgn12Pitch"]),
            ("cartridge MGN7 into the steel spine 15-37", "M2", 2.0, PC["SpineWall"], Mat["StYield"], PC["RailWR"],
             PC["RailHR"], 4.2, [STR["CartRail" + k] for k in "CD" if "CartRail" + k in STR], FX["Mgn7Pitch"],
             FX["Mgn7Pitch"])]
    for lab, sz, d, wall, yld, W, H, cbd, loads, pNow, pWas in rows:
        if not loads:
            out.append("    %s: no block loads recorded  FAILED" % lab)
            bad += 1
            continue
        tq = FX["RailTorque"][sz]
        pLo, pHi = tq * 1000.0 / (kHi * d), tq * 1000.0 / (kLo * d)
        le = wall - Mat["LeadIn"][sz]
        strip = math.pi * d * le / 2.0 * 0.58 * yld
        t1 = max(L["radS1"] + L["latS1"] * H / (W / 2) for L in loads)
        t2 = max(L["radS2"] + L["latS2"] * H / (W / 2) for L in loads)
        ok1 = t1 <= pLo / 1.5 + 1e-9
        okP = pHi <= strip / Mat["StripSF"] + 1e-9
        ok2 = t2 <= strip / 1.5 + 1e-9 and max(t2, pHi) / As[sz] <= aBo + 1e-9
        ok = ok1 and okP and ok2
        bad += 0 if ok else 1
        out.append("    %s: %s at %.2f N.m (ASSUMED), preload %.0f..%.0f N; %.2f engaged, strip %.0f N. Per screw S1 %.0f N "
                   "(closed: <= %.0f, SF %.1f), S2 %.0f N (strip / 1.5 %.0f; bolt %.0f MPa <= %.0f, 12.9); preload <= strip "
                   "/ %.1f: %s; S2 %s  %s" % (
                       lab, sz, tq, pLo, pHi, le, strip, t1, pLo / 1.5, pLo / max(t1, 1e-9), t2, strip / 1.5,
                       max(t2, pHi) / As[sz], aBo, Mat["StripSF"], "yes" if okP else "NO",
                       "keeps the joint closed" if t2 <= pLo else "opens the joint (reported: check the rail's "
                       "straightness after a stall)", "ok" if ok else "FAILED"))
        # the span: a block pulling off mid-span between two screws (S1), the carriage's tilt to the far rim
        I_ = (W - cbd) * H ** 3 / 12.0
        for L in loads:
            if "tot" not in L:
                continue
            dNow = L["radS1"] * pNow ** 3 / (48 * Mat["StE"] * I_)
            dWas = L["radS1"] * pWas ** 3 / (48 * Mat["StE"] * I_)
            rim = dNow / L["s"] * L["Lfar"]
            totN = L["tot"] + rim
            okS = totN <= LA["PadS1Limit"] + 1e-9
            bad += 0 if okS else 1
            out.append("      carriage %s, S1 span %.0f (was %.0f): the rail lifts %.5f (was %.5f) under %.1f N mid-span (I %.0f mm^4), "
                       "%.4f at the far rim over the block pitch %.1f: the S1 chain %.4f + %.4f = %.4f (<= %.2f)  %s" % (
                           L["key"], pNow, pWas, dNow, dWas, L["radS1"], I_, rim, L["s"], L["tot"], rim, totN,
                           LA["PadS1Limit"], "ok" if okS else "FAILED"))
    out.append("    MGN12: %d screws per rail at a %.0f pitch with both end screws (#481; %s 25); MGN7: every hole, %d per "
               "rail at %.0f (ruling: the thin steel spine keeps them all)" % (
                   len(RailScrewZ12(FastData["M3"]["Tap"])), pitch12, "Mgn12Skip %d over" % FX["Mgn12Skip"], FX["Mgn7N"],
                   FX["Mgn7Pitch"]))
    return out, bad


def Joints(g, fixed, refs=()):
    """ADDED (v3, #282 review): every load-carrying joint, its fasteners (ASSUMED sizes where no part is chosen) and
    its worst S2 load, by hand formulas, plus whether each carriage's block screws can be reached. Bolt allowable:
    8.8 yield / 1.5. Stress areas ISO 898-1: M2 2.07, M3 5.03, M4 8.78, M5 14.2 mm^2."""
    out, bad = [], 0
    aBo = Mat["BoltYield"] / Mat["YieldSF"]
    As = {"M2": 2.07, "M2.5": 3.39, "M3": 5.03, "M4": 8.78, "M5": 14.2}
    out.append("Joints (ADDED v3): fasteners and their worst S2 load (bolt allowable %.0f MPa)" % aBo)
    F2 = LA["StallN"]
    hangA = sum(Weight(it) for it in LibCarriage(g, "A", g["LibPMax"]) if it.Role != "belt") + LA["StackN"]
    sp = SpineSection()
    rows = []
    # library
    lfar = abs(g["Col"]["A"][1] - P["LibPadR1"] - sp["yc"])
    m2 = hangA * 30.0 + F2 * lfar
    rows.append(("library blocks: 4 x M3 per MGN12H into the plate", "M3", m2 / LA["BlockPitch"] / 2,
                 "the S2 couple over the block pitch, on two screws"))
    # CHANGED (#439): the clamp plate's 2 x M3 pin the rack (bearing) and hold the teeth in mesh; the tab joins its
    # plate with 3 x M3 edge-tapped in its end; the idler's cheeks hang on 4 x M3 draw screws
    tEnd = LibRunS2(g)
    # CHANGED (#480, review; storage lead 2026-12-09): the rack bears on the tab pocket's end walls (the row after
    # the bolt rows); the clamp screws only hold the rack and the belt ends down, against the teeth's separating force,
    # taken as the run's pull x tan 20 deg (ASSUMED, the GT2 flank), shared, in tension
    rows.append((ClampLabel, "M3",
                 tEnd * math.tan(math.radians(20.0)) / 2,
                 "hold-down only (#480): the teeth's separating force at the run's S2 pull %.0f N x tan 20 deg "
                 "(ASSUMED), shared; the pull itself bears on the pocket's end walls (below)" % tEnd))
    tj = max(TabJoint(g, k)[0] for k in "AB")
    rows.append((TabLabel, "M3", tj,
                 "the run's S2 pull %.0f N at the belt, on the tab's end face: the farthest screw in tension (the "
                 "worse tab)" % tEnd))
    rows.append(("library idler cheeks to the head plate: 4 x M2.5 draw screws into square nuts in the cheeks", "M2.5",
                 STR["LibIdlerS2"] / len([0 for s in LA["CheekScrewX"].values() for _ in s]),
                 "the idler's S2 load %.0f N, shared, in tension" % STR["LibIdlerS2"]))
    # CHANGED (#440): the arm's root joint (LA RootBlockX): the worse carriage
    jr = []
    for k_ in "AB":
        la = abs(LibCarriageY(k_)["plateOut"] - g["Col"][k_][1]) + P["LibPadR1"]
        jr.append((ArmRootLoads(k_, g["LibPMax"], F2 * la, F2), la, k_))
    rs = max(jr, key=lambda r: r[0]["screw"])
    rp = max(jr, key=lambda r: r[0]["pin"])
    rows.append(("library pad arm root block to plate ear: 2 x M4 socket head, 8 apart in z", "M4", rs[0]["screw"],
                 "110 N at pad %s's far rim, %.0f out; the block rocks on its bottom edge" % (rs[2], rs[1])))
    for k_ in "AB":
        st, le = RootStrip(k_)
        for i, nm in ((0, "ear"), (1, "arm")):
            pLo, pHi = RootPreload(i)
            okS = pHi <= st[i] / Mat["StripSF"] + 1e-9
            bad += 0 if okS else 1
            out.append("  library pad arm root %s, %s screws %s at %.1f N.m: preload %.0f..%.0f N; %s, %.2f "
                       "engaged, strip %.0f N / %.1f = %.0f %s" % (
                           k_, nm, LA["RootScrew"][i], LA["RootTorque"][i], pLo, pHi,
                           ("tapped in mild steel" if k_ == "A" else "tapped in 6061") if i == 0 else
                           ("into an ISO 7040 class 8 nylock" if PadArmNut == "nylock" else
                            "into an ISO 4032 class 8 nut, medium threadlocker") +
                           " (#473; strip = its proof load)", le[i],
                           st[i], Mat["StripSF"], st[i] / Mat["StripSF"],
                           "ok" if okS else "FAILED (preload over it)"))
    # ADDED (#473, storage lead): the thin nylock, against the same preload (why ISO 7040)
    pLo1, pHi1 = RootPreload(1)
    nyl = NutProof["thin"] * StressArea[LA["RootScrew"][1]]
    out.append("  library pad arm screws' nut (#473): %s on an ISO 7089 washer (the arm screws can slip at S2). An "
               "ISO 10511 thin nylock (class 05) would strip at %.0f N (proof load, ASSUMED): %.0f / %.1f = %.0f, under "
               "the highest preload %.0f: never use it here" % (
                   "an ISO 7040 class 8 nylock" if PadArmNut == "nylock" else
                   "an ISO 4032 class 8 nut with medium threadlocker", nyl, nyl, Mat["StripSF"], nyl / Mat["StripSF"],
                   pHi1))
    # CHANGED (#473): through the arm, a nut on its +x face; the screw's length (NutScrewL) and its end past the nut
    seat = LA["RootBlockX"] + LA["ArmX"][1] - LA["ArmX"][0]
    sa = LA["RootScrew"][1]
    Lsa = NutScrewL(sa, seat, PadArmNut)
    past = Lsa - seat - NutWasher[sa][1] - (NylockData if PadArmNut == "nylock" else NutData)[sa][1]
    out.append("  library pad arm screws: %s x %.0f flat head through the arm (#473), an ISO 7089 washer and %s on its "
               "+x face at x %.2f; the end stands %.2f past the nut, %.1f pitches (at least 1) %s; "
               "the nut, washer and drivers are checked under Nuts on the through holes" % (
                   sa, Lsa, "an ISO 7040 nylock" if PadArmNut == "nylock" else "an ISO 4032 nut", LA["ArmX"][1], past,
                   past / FastData[sa]["Pitch"], "ok" if past >= FastData[sa]["Pitch"] - 1e-9 else "FAILED"))
    bad += 0 if past >= FastData[sa]["Pitch"] - 1e-9 else 1
    # ADDED (#473, review): the washer's bearing on the arm at the highest preload, against the arm's yield
    wd, wt = NutWasher[sa]
    aw = math.pi / 4 * (wd ** 2 - FastData[sa]["Clear"] ** 2)
    for k_ in "AB":
        yb = Mat["StYield"] if k_ == "A" else Mat["AlYield"]
        okB = pHi1 / aw <= yb + 1e-9
        bad += 0 if okB else 1
        out.append("  library pad arm %s's nut washer (%.0f x %.1f on the %.1f hole, %.1f mm^2): %.0f N, %.0f MPa on the "
                   "arm (%s yield %.0f) %s" % (k_, wd, wt, FastData[sa]["Clear"], aw, pHi1, pHi1 / aw,
                                               "mild steel" if k_ == "A" else "6061", yb, "ok" if okB else "FAILED"))
    # the two countersunk heads on the block's -x face: apart, and inside the face (RootHeadWall)
    hR = LA["RootHeadD"] / 2
    py0, py1 = sorted(LA["RootPinY"])
    walls = (py1 - py0 - 2 * hR, py0 - hR, LA["RootBlockY"] - py1 - hR, LA["RootPinDrop"] - hR)
    okW = min(walls) >= LA["RootHeadWall"] - 1e-9
    bad += 0 if okW else 1
    out.append("  library pad arm screws' heads (d %.2f) on the block's -x face: %.2f apart, %.2f and %.2f to the y "
               "faces, %.2f to the top %s" % ((LA["RootHeadD"],) + walls +
                                             ("ok (>= %.1f)" % LA["RootHeadWall"] if okW else
                                              "FAILED (under %.1f)" % LA["RootHeadWall"],)))
    rows.append(("library pad arm to root block: 2 x M3 button head, 8.5 apart in y", "M3", rp[0]["pin"],
                 "the root's pull %.0f N and 110 N shared, at pad %s, as if slipped (friction %.0f N per screw)" % (
                     rp[0]["T"], rp[2], Mat["Mu"] * RootPreload(1)[0]), "s"))
    # CHANGED (#427, review #451): 2 x M3 flat head in the arm's top edge (3 x M4 left 1.53 walls in the 6.35 arm)
    rows.append(("library pad disc to arm: 2 x M3 socket head in the upper layer's windows, into square nuts in the arm's top edge", "M3", F2 / 2, "shear", "s"))
    rows.append((RingLabel, "M3", Mat["HandN"] / 3,
                 "the S3 hand pull on the ring, shared (the stack bears on it, the screws only locate it)"))
    # CHANGED (#500): the foot's ears (FX FootEar*), one vertical M5 each into the sole; the base moment on one over
    # their spacing (the clamp, the strip and the tip: FootEarChecks)
    lFa = 2 * FX["FootEarScrewOut"] + LA["SpineH"]
    rows.append(("%s" % EarLabel_, "M5", m2 / lFa, "the spine's S2 base moment over the ears' screws, %.1f apart, on one, in "
                 "tension" % lFa))
    rows.append(("library fin to spine tube: 2 x M4, tapped in the tube's -x wall", "M4", Mat["HandN"] / 2,
                 "the S3 hand push on the fin, shared (the spigot clamp's 2 x M5 hold it at the foot)", "s"))
    biasW = sum(Weight(it) for it in LibCarriage(g, "A", g["LibPMax"]) if it.Name == "BiasBarA")
    rows.append(("library bias bar to carriage plate A: 4 x M3 button head through the inner layer, tapped in the outer", "M3",
                 biasW * Mat["TowerAccel"] / 9810.0 + biasW / 4, "the bar's weight %.1f N and its start and stop, "
                 "shared, in shear (the tab's screws also clamp it)" % biasW, "s"))
    # CHANGED (#497 review): each screw's own load from 15-113's three-support statics at S2 (ShaftPlateChecks: the
    # largest uplift plus a short stack's preload; the M4's with the tab's prying)
    rows.append((ShaftPlateLabelN, "M3", STR["ShaftPlateM3"],
                 "the M3's share of the 608's S2 uplift, from 15-113's three-support statics, in tension"))
    rows.append((ShaftPlateLabel, "M4", STR["ShaftPlateM4"],
                 "the M4's share of the 608's S2 uplift with the tab's prying, from 15-113's statics, in tension"))
    # CHANGED (#442): the library sole is held to the bars by straps J1, J2, J3, J5, not screwed to the bench; the whole
    # base moment on one screw over the least spacing between them (conservative: the sole bears on the bench)
    lsc = [p for j in SI.SoleJoints for p in j[4] if SI.SoleOf(*p) == "Library"]
    lL = min(math.hypot(a[0] - c[0], a[1] - c[1]) for i, a in enumerate(lsc) for c in lsc[i + 1:])
    rows.append(("library sole to the bars: 4 straps, 1 x M5 from above through each, tapped in the sole", "M5", m2 / lL,
                 "the spine's S2 base moment over %.0f, the least spacing of the sole's strap screws, on one" % lL))
    # CHANGED (#417, storage lead): the StorageTie's prop reaches the spine top through the head plate's arm and
    # bridge, so this joint also takes the prop force along x and its moment about z (lever: the tie line to the spine
    # tube's centroid in y). The angles are not designed, so the four bolts are taken at the tube's plan corners
    # (ASSUMED); the moment loads them as a torque on a 4-bolt group. The worst bolt adds the x shear and its torque
    # share as if aligned (conservative) to the idler's shear in z, at right angles
    tieF = STR["TieS2"]
    tieM = tieF * abs(sp["yc"] - (ST["Y"][0] + ST["Y"][1]) / 2)
    rBolt = math.hypot((LA["SpineX"][1] - LA["SpineX"][0]) / 2, LA["SpineH"] / 2)
    fzB = (2 * (LA["BeltT0"] + LA["BeltTol"] + F2)) / 4
    fxB = tieF / 4 + tieM / (4 * rBolt)
    # CHANGED (#436, #443): the idler hangs at x LibShaftX, past the spine's +x face, so its S2 load pries the head
    # plate about that face; the angles can stand only at x 53..68 (audit #435), taken at HeadAngleX. The prying is
    # tension, taken on one bolt (the angles are not designed); the StorageTie's prop stays in shear (fxB)
    headAngleX = FX["HeadAngleScrewX"]   # CHANGED (#427): the angles 15-82 (FX HeadAngleX)
    fzT = 2 * (LA["BeltT0"] + LA["BeltTol"] + F2)
    pry = fzT * (P["LibShaftX"] - LA["SpineX"][1]) / (LA["SpineX"][1] - headAngleX)
    rows.append((HeadAngleLabel, "M3", pry,
                 "the idler's S2 load %.0f N at x %.0f pries the plate about the spine's +x face (lever %.1f) against "
                 "the angles at x %.1f (lever %.1f), all on one plate screw in tension; the StorageTie's prop %.1f N and "
                 "%.2f N.m about z add %.1f N per wall screw in shear (taken at the tube's corners, r %.1f)" % (
                     fzT, P["LibShaftX"], P["LibShaftX"] - LA["SpineX"][1], headAngleX,
                     LA["SpineX"][1] - headAngleX, tieF, tieM / 1000.0, fxB, rBolt)))
    # cartridge
    q = CartGeom(g)
    f2c = Mat["StallN"] + Mat["NCart"] * Mat["CartN"] + 5.0
    # ADDED (#497): the pad layers' screws only hold the upper layer flat on the lower (the stack bears on it): the
    # S3 hand pull on the upper layer's rim, shared
    rows.append((PadHoldLabel, "M3", Mat["HandN"] / 3,
                 "the S3 hand pull on the upper layer's rim, shared (the stack bears on the layers)"))
    rows.append((PadLabel, "M3", f2c / 3, "shear", "s"))
    mB = max(STR["CartBaseMx"], STR["CartBaseMy"])
    # CHANGED (#436, #443): one axial M5 clamps the spigot, the saddle and the base bar; its load is the clamp that keeps
    # the saddle's narrower side (aS) closed under the S2 base moment (a contact opens at F a / 6); the tube is clamped
    # on the spigot by 2 x M4 (their preload; the spine base joints below)
    aS = min(PC["SpineX1"] - PC["SaddleX0"], PC["SpineBY"])
    rows.append(("cartridge spigot and saddle to the base bar: 1 x M5 axial, tapped into the bar", "M5",
                 6 * mB / aS, "the clamp that keeps the saddle's %.2f contact closed under the S2 base moment "
                 "(%.2f N.m)" % (aS, mB / 1000.0)))
    pC_ = PC["ClampTorque"] * 1000.0 / (Mat["TorqueK"][1] * 4.0)
    rows.append(("cartridge spine tube clamped on the spigot: 2 x M4 from its -x face", "M4", pC_,
                 "the least preload at %.2f N.m (K %.2f); friction carries the base moment (spine base joints "
                 "below)" % (PC["ClampTorque"], Mat["TorqueK"][1])))
    # CHANGED (#442): the posts screw onto the cartridge sole from below (M5 flat head), not into the bench
    rows.append(("cartridge base bar to posts: 2 x M4 each", "M4",
                 mB / (PC["BasePostY"][1][0] - PC["BasePostY"][0][1]) / 2, "the base moment over the post spacing"))
    rows.append((PostLabel, "M5",
                 mB / (PC["BasePostY"][1][0] - PC["BasePostY"][0][1]),
                 "the base moment over the post spacing, on the one screw (the base bar keeps the post from turning)"))
    csc = [p for j in SI.SoleJoints for p in j[4] if SI.SoleOf(*p) == "Cartridge"]
    cL = min(math.hypot(a[0] - c[0], a[1] - c[1]) for i, a in enumerate(csc) for c in csc[i + 1:])
    rows.append(("cartridge sole to bar M: 2 straps, 1 x M5 from above through each, tapped in the sole", "M5", mB / cL,
                 "the tower's S2 base moment over %.0f, the spacing of the sole's strap screws, on one" % cL))
    rows.append(("straps to the bars: 1 x M5 into a T-nut in the bar's top slot each", "M5",
                 max(m2 / lL, mB / cL) * (SI.StrapPitch - SI.StorageBars["W"] / 2) / (SI.StorageBars["W"] / 2),
                 "the larger sole screw's load through the strap as a lever on the bar's edge (Mounts), in tension"))
    # ADDED (#475): the magazine seat and CB1's receiver bracket: the S3 hand push on a seated tube, all on one screw
    rows.append(("magazine seat to the cartridge spine: 2 x M4, tapped through the spine's -x wall", "M4", Mat["HandN"],
                 "the S3 hand push on a seated magazine all on one screw, in tension (ASSUMED path)"))
    rows.append(("magazine seat legs to bar M: 2 x M5 into a T-nut in the bar's top slot each", "M5", Mat["HandN"],
                 "the S3 hand push on a seated magazine all on one leg screw, in tension (ASSUMED path)"))
    rows.append(("bar ends to the lower members: a cast corner bracket each end, 1 x M5 and a T-nut in each leg", "M5",
                 Mat["HandN"], "the S3 hand push on a tower's top all on one bracket's screw (ASSUMED path: the bars "
                 "carry it to the members)", "s"))
    # CHANGED (#430): the head's tongue in the spine's +x slot. The idlers' S2 load (down) bears on the spine's y walls
    # (the slot runs under the tongue); the head tips about its -x bottom edge, so the two screws take the moment in tension, shared
    # in proportion to their depth under that edge (the farther one written)
    fH = 2 * (PC["BeltPreload"] + LA["BeltTol"] + f2c)
    mH = fH * (PC["HeadX"][0] - (PC["IdX"][0] + PC["IdX"][1]) / 2)
    dH = [PC["SpineTop"] - z for z in PC["HeadScrewZ"]]
    rows.append(("cartridge idler head tongue in the spine's slot: 2 x M4 flat head across the bore", "M4",
                 mH * max(dH) / sum(d * d for d in dH),
                 "the idlers' S2 load %.0f N bears on the spine's y walls; its moment %.2f N.m about the "
                 "head's -x bottom edge, on screws %.1f and %.1f under it, in tension" % (
                     fH, mH / 1000.0, dH[0], dH[1])))
    # CHANGED (#430): the bottom block guided in its angle's slot (the tensioner, #439). The idler's S2 force acts at the
    # axle: up (STR BotIdlerUp), taken by the jack screw over the axle in compression, and toward the drive
    # (STR BotIdlerFy), taken by the two sleeved screws in bearing on the slot's sides: half each plus the couple of its
    # moment about their centre, over their spacing in z. The idler's offset from the block's mid-plane adds pitch and
    # yaw, which press the block on the leg and load the screws in tension (written beside)
    fzB, fyB = STR["BotIdlerUp"], STR["BotIdlerFy"]
    sy_, szs_ = PC["BlockScrewYZ"]
    zcB, dzB = sum(szs_) / 2, abs(szs_[1] - szs_[0])
    mB_ = fyB * (P["ShaftZ"] - zcB)
    offB = sum(PC["BotBlockX"]) / 2 - sum(PC["IdX"]) / 2
    dP_ = [z - PC["BotBlockZ"][0] for z in szs_]       # the block tips about its bottom edge on the leg
    tPitch = fzB * offB * max(dP_) / sum(d * d for d in dP_)
    tYaw = fyB * offB / ((PC["AngleY"][1] - PC["AngleY"][0]) / 2)
    rows.append(("cartridge bottom idler block to its angle: 2 x M4 over sleeves in the angle's slot, tapped in the "
                 "block", "M4", mB_ / dzB + fyB / 2,
                 "the strand's S2 pull %.0f N and its %.2f N.m about the screws' centre, in shear (the sleeves bear on "
                 "the slot); the jack takes the %.0f N up; pitch and yaw %.0f N in tension, shared" % (
                     fyB, mB_ / 1000.0, fzB, tPitch + tYaw), "s"))
    # the angle on the table: the strand's pull at the axle's height tips the foot about its -y edge (the jack's
    # reaction goes into the base bar and its posts, not through the angle)
    lFoot = PC["AngleFootScrewY"][1] - PC["AngleY"][0]
    mT_ = fyB * (P["ShaftZ"] - SoleT)          # CHANGED (#442): the foot on the sole
    rows.append(("cartridge bottom idler angle to the sole: 2 x M3 button head, tapped in the sole", "M3", mT_ / lFoot,
                 "the strand's %.0f N at z %.0f, %.2f N.m about the foot's -y edge, on the far screw %.1f from it, in "
                 "tension" % (fyB, P["ShaftZ"], mT_ / 1000.0, lFoot)))
    # CHANGED (#458): the end joints (TieJoint, TieJointLoads); friction carries the prop (TieJointChecks), the rows
    # take the screws without it: the tie screws in shear, the bracket screws in tension from the brackets' prying
    tjl = TieJointLoads(g, STR["TieS2"])
    rows.append((TieLabels["Tie"], "M3", STR["TieS2"] / 2,
                 "the S2 prop force %.1f N on the two screws of one end, in shear (no friction counted)" % STR["TieS2"],
                 "s"))
    rows.append((TieLabels["Spine"], "M4", tjl["P"]["t"],
                 "the prop %.1f N at the tie screws, %.1f over the block's bottom edge, pries it about that edge: the "
                 "upper screw in tension" % (STR["TieS2"], tjl["P"]["lever"])))
    rows.append((TieLabels["Arm"], "M3", tjl["N"]["t"] + STR["TieS2"] / 2,
                 "the prop %.1f N at the tie screws, %.1f under the arm, pries the bar about its end edge: the far "
                 "screw in tension %.1f, plus the shear half %.1f added" % (STR["TieS2"], tjl["N"]["lever"],
                                                                            tjl["N"]["t"], STR["TieS2"] / 2)))
    # CHANGED (#436, #443): the tube is clamped on the foot's spigot by 2 x M5 along x through the fin
    pL_ = LA["FootSpigot"]["Torque"] * 1000.0 / (Mat["TorqueK"][1] * 5.0)
    rows.append(("library spine tube clamped on the foot's spigot: 2 x M5 along x through the fin", "M5", pL_,
                 "the least preload at %.1f N.m (K %.2f); friction carries the base moment (spine base joints "
                 "below)" % (LA["FootSpigot"]["Torque"], Mat["TorqueK"][1])))
    # ADDED (#441): the worm housing to its sole (tapped in the sole) and its upper half to its lower half (into
    # heat-set inserts in the left wall; the motor's screws join the motor wall's halves)
    # (the insert's own pull-out is in the worm stage checks); the worm's S2 separating force, the library's
    lamJ = math.atan(1.0 / P["WormPD"])
    frJ = (F2 + hangA) * g["R"] / (P["WheelOD"] / 2 - 1.5) * math.tan(math.radians(20.0)) / math.cos(lamJ)
    rows.append(("worm housing to its sole: 4 x M3 low head from above, tapped in the sole", "M3", frJ / 4,
                 "the worm's S2 separating force %.1f N shared" % frJ))
    rows.append(("worm housing halves: 2 x M3 studs through both into the sole, nut on top", "M3", frJ / 2,
                 "the worm's S2 separating force %.1f N shared" % frJ))
    JointLabels[:] = [(row[0], row[1]) for row in rows]    # ADDED (#376): the BoM needs fasteners for every joint
    aSh = aBo * 0.577
    for row in rows:
        name, sz, force, why = row[:4]
        shear = len(row) > 4 and row[4] == "s"
        sig = force / As[sz]
        lim = aSh if shear else aBo
        ok = sig <= lim
        bad += 0 if ok else 1
        out.append("  %-62s %6.0f N per bolt  %6.1f MPa (<= %.0f, %s) %s  (%s)" % (
            name, force, sig, lim, "shear" if shear else "tension", "ok" if ok else "FAILED", why))
    rl_, rb_ = RailScrewChecks(g)      # ADDED (#481, teardown C13): the rail screws, their pitch gated
    out += rl_
    bad += rb_
    # ADDED (#480, review): the library rack's load path, rack end to the tab pocket's end wall. CHANGED (#497): tab B
    # only, printed PET-CF; tab A's rack bears on its clamp screws (Belt tension and clamps)
    wW_, sBr_, sSh_, sBe_, alW_, okW_ = RackWall(tEnd)
    bad += 0 if okW_ else 1
    out.append("  %-62s %6.0f N on one wall %.1f x %.1f x %.1f: bearing %.1f MPa (<= %.0f, PET-CF), shear %.1f MPa "
               "(<= %.0f), bending %.1f MPa (<= %.0f, PET-CF) %s  (the run's S2 pull, no friction counted; #439, #497)" % (
                   "library rack end to tab B's printed pocket end wall", tEnd, LA["RackEnd"], wW_,
                   LA["RackT"], sBr_, LA["SPetgST"], sSh_, 0.58 * alW_, sBe_, alW_, "ok" if okW_ else "FAILED"))
    el, eb = EdgeTapChecks(g)          # ADDED (#427): the edge-tap rule, the storage lead's wording of 2026-12-08
    out += el
    bad += eb
    sl, sb = SpineBaseJoints(g, fixed, refs, m2, mB)       # ADDED (#436, #443)
    out += sl
    bad += sb
    # ADDED (#500, storage lead 2026-12-09): the foot's ears and their screws (FootEarChecks)
    fl_, fb_ = FootEarChecks(g, fixed, refs, m2)
    out += fl_
    bad += fb_
    # reach of the block screws: a screw axis from the plate's outer face outward, head clearance r 3 (M3) or r 2 (M2),
    # 20 mm long for the key; blocked if another part of the same carriage is in it
    for key in ("A", "B"):
        parts = LibCarriage(g, key, g["LibPMin"])
        c = LibCarriageY(key)
        s_ = c["sign"]
        top = g["LibPMin"] - LA["BlockTopDrop"]
        blocked = []
        for n in range(2):
            zc = top - n * LA["BlockPitch"] - LA["BlockL"] / 2
            for dx in (-10.0, 10.0):
                for dz in (-10.0, 10.0):
                    y0 = c["plateOut"]
                    ax = CylY(3.0, min(y0, y0 + s_ * 20.0), max(y0, y0 + s_ * 20.0), LA["RailX"] + dx, zc + dz)
                    for it in parts:
                        if it.Name.startswith(("Block", "CarriagePlate", "Belt")):
                            continue
                        if Overlap(ax, it.Shape) > 1e-3:
                            blocked.append("%s at x %.0f z %+.0f" % (it.Name, LA["RailX"] + dx, dz + zc - top))
        txt = "  carriage %s block screws (8 x M3): %s" % (key, "all reachable from the plate's outer face" if not blocked
                                                           else "under " + "; ".join(sorted(set(blocked))))
        out.append(txt + ("" if not blocked else " -> the arm is fitted after the block screws (it is a separate part"
                                                  " screwed to the root block) and its root is notched over their"
                                                  " heads (drawn)"))
        # ADDED (#440): the M3 heads against the arm and the root block, and the root joint's screws reachable
        hd, hk = LA["BlockScrewHead"]
        y0 = c["plateOut"]
        gaps = []
        for sx, sz in BlockScrews(g["LibPMin"]):
            head = CylY(hd / 2, min(y0, y0 + s_ * hk), max(y0, y0 + s_ * hk), sx, sz)
            for it in parts:
                if it.Name.startswith(("PadArm", "ArmRoot")) and Near(it.Shape, head, 3.0):
                    gaps.append((Gap(it.Shape, head), it.Name, sx, sz - top))
        gmin = min(gaps) if gaps else None
        okH = gmin is None or gmin[0] >= LA["HeadGap"] - 1e-6
        bad += 0 if okH else 1
        out.append("    M3 heads (d %.1f x %.1f, the ISO 4762 maximum) to the arm and the root block: %s %s" % (
            hd, hk, "nearest %.2f (%s, head at x %.0f z %+.0f)" % gmin if gmin else "none within 3 mm",
            "ok (>= %.1f)" % LA["HeadGap"] if okH else "FAILED (under %.1f)" % LA["HeadGap"]))
        box, screws, pins, _ = ArmRoot(key, g["LibPMin"])
        reach = []
        for sx, sz in screws:          # from the block's free y face, outward
            yf = box[2] if s_ < 0 else box[3]
            reach.append(("ear screw x %.1f" % sx, CylY(3.5, min(yf, yf + s_ * 20.0), max(yf, yf + s_ * 20.0), sx, sz)))
        for py, pz in pins:            # from the block's -x face, outward
            reach.append(("arm screw y %.1f" % py, Part.makeCylinder(3.5, 20.0, V(box[0] - 20.0, py, pz), V(1, 0, 0))))
        hit = ["%s under %s" % (nm, it.Name) for nm, ax in reach for it in parts
               if not it.Name.startswith("ArmRoot") and Overlap(ax, it.Shape) > 1e-3]
        bad += len(hit)
        out.append("    root joint (2 ear screws from the block's free y face, 2 arm screws from its -x face): %s" % (
            "all reachable with the arm, pad disc and ring fitted" if not hit else "BLOCKED: " + "; ".join(hit)))
    for k in "CD":
        parts = CartCarriage(g, k, PadRange(g, k)[0])
        f, sg = q["Face"][k], q["Sgn"][k]
        zc = PadRange(g, k)[0] - ClampDrop(k)
        blocked = []
        # CHANGED (#460): both columns; the path is the M2 head's own diameter (FastData Shcs), 20 out from the plate's
        # outer face, so the head passes the web's 4.5 access hole and the 1.5 key reaches it on the hole's axis
        hr_ = FastData["M2"]["Shcs"][0] / 2
        for zb in BlockZ(zc):
            for side, x_ in zip("NP", BlkColumns()):
                for dz in (-PC["BlkC"] / 2, PC["BlkC"] / 2):
                    y0 = ColFace(q, k, side) - sg * ColSeat(side)[0]     # from the head's seat on its bar
                    ax = CylY(hr_, min(y0, y0 + sg * 20.0), max(y0, y0 + sg * 20.0), x_, zb + dz)
                    for it in parts:
                        if it.Name.startswith(("Block", "Belt")):
                            continue
                        sh_ = it.Shape
                        if it.Name.startswith("Carriage"):
                            sh_ = sh_.cut(PlateSolid(g, q, k, zc - PC["PlateH"] / 2 - 1, zc + PC["PlateH"] / 2 + 1))
                        if Overlap(ax, sh_) > 1e-3:
                            blocked.append("x %.0f z %+.1f" % (x_, zb + dz - zc))
        ok = not blocked and hr_ < PC["ScrewAccessR"]
        bad += 0 if ok else 1
        out.append("  carriage %s block screws (8 x M2, both columns, #460): %s" % (
            k, "every head (%.1f across) has a clear path %.0f out from the plate's outer face, on the axis of a %.1f "
               "access hole where the web covers it (the -x column), so the head passes and the 1.5 hex key reaches it"
               % (2 * hr_, 20.0, 2 * PC["ScrewAccessR"]) if ok else
            "BLOCKED at " + "; ".join(sorted(set(blocked))) + "  FAILED"))
    # stops: the gap from each block's extreme position to its stop, which must be at least MinGap and leave the block on
    # its rail when it lands
    libLow = g["LibPMin"] - LA["BlockTopDrop"] - LA["BlockPitch"] - LA["BlockL"]
    libHigh = g["LibPMax"] - LA["BlockTopDrop"]
    stopTop = LA["RailZ"][0]       # CHANGED (#501): the ledge drawn RailStopTol under the rail, cut at most that tall
    stopLow = LA["RailZ"][0] - 2 * LA["RailStopTol"]                     # ADDED (#501): the ledge cut shortest
    headBot = LA["HeadZ0"]
    q_ = CartGeom(g)
    cLow = min(PadRange(g, k)[0] - ClampDrop(k) for k in "CD") - PC["BlkL"] - PC["BlkGap"] / 2
    cHigh = max(PadRange(g, k)[1] - ClampDrop(k) for k in "CD") + PC["BlkL"] + PC["BlkGap"] / 2
    for name, gapLow, gapHigh, onRail in (
            ("library blocks", libLow - stopTop, headBot - libHigh,
             stopTop <= LA["RailZ"][0] + 1e-6 and LA["RailZ"][0] - stopLow <= LA["BlockEndCap"]),
            ("cartridge blocks", cLow - q_["BaseTop"], PC["SpineTop"] - cHigh, True)):
        ok = gapLow >= P["MinGap"] - 1e-6 and gapHigh >= P["MinGap"] - 1e-6 and onRail
        bad += 0 if ok else 1
        out.append("  %s: bottom stop %.2f below the lowest block, top stop %.2f over the highest, on the rail when "
                   "stopped: %s  %s" % (name, gapLow, gapHigh, onRail, "ok" if ok else "FAILED"))
    out.append("  stops: library, a ledge of the 6061 foot 15-11 under each rail's end (#501) and the head plate; "
               "cartridge, the base plate and the idler head")
    # ADDED (#501, review on #501): the library ledge stop takes the run's S2 pull with the Z crash's bounded force on
    # top (a carriage driven into its stop while the head lands on that column): bearing where the block's end overlaps
    # the ledge (the block's under-clearance BlockH1 to RailStopT, over the ledge's x length) and the ledge's root in
    # bending (the load at the band's middle, a cantilever from the foot's y face), 6061 at yield / YieldSF
    # CHANGED (#501, review): the block lands with its legs only, either side of the rail (x RailX +- RailW / 2)
    Fst = LibRunS2(g) + SI.TowerLoads["FloatBoundN"]
    x1_ = LA["SpineX"][1]
    lx_ = x1_ - LA["RailStopX0"]
    legs = max(0.0, min(x1_, LA["RailX"] - LA["RailW"] / 2) - LA["RailStopX0"]) + \
        max(0.0, x1_ - (LA["RailX"] + LA["RailW"] / 2))
    band = LA["RailStopT"] - LA["BlockH1"]
    hS = LA["RailStopH"] - 2 * LA["RailStopTol"]          # the ledge cut shortest
    sB = Fst / (legs * band)
    sR = Fst * (LA["BlockH1"] + LA["RailStopT"]) / 2 / (lx_ * hS ** 2 / 6)
    alS = Mat["AlYield"] / Mat["YieldSF"]
    # CHANGED (#500, review): the foot's ear is part of the same solid, so the limit is the slot between them, which
    # SendCutSend's least machined cutout must pass with the ear at its largest (15-81's separate-part gap is gone)
    angGap = LA["RailStopX0"] - FX["FootEarX"][1] - FX["FootEarTol"]
    okSt = band > 0 and legs > 0 and sB <= alS + 1e-9 and sR <= alS + 1e-9 and \
        angGap >= 0.125 * 25.4 - 1e-9 and LA["RailStopRTop"] < LA["BlockH1"] and \
        LA["RailStopRTop"] <= LA["RailStopTol"] + 0.1 + 1e-9 and \
        LA["RailStopX0"] >= LA["RailX"] - LA["BlockW"] / 2 - 1e-9
    bad += 0 if okSt else 1
    out.append("  library ledge stops (#501): the run's S2 pull %.0f N + the bounded Z crash %.0f N = %.0f N on one "
               "ledge: bearing %.1f MPa on the ledge over the block's legs (%.1f in all, either side of the rail, x "
               "%.2f; the block's plastic end cap and rubber seal meet it first and take that contact, as on the old "
               "bar stop: no strength published for them), root bending %.1f MPa (%.1f x %.2f section, cut short), "
               "allowable %.0f (6061); the vertical inside edge at x %.1f R%.1f at most; the slot to the foot's ear "
               "%.2f with the ear at its largest (#500; >= %.3f, SendCutSend CNC's least cutout); the edge under the "
               "rail's end sharp, R%.1f at most  %s" % (
                   LibRunS2(g), SI.TowerLoads["FloatBoundN"], Fst, sB, legs, band, sR, lx_, hS, alS,
                   LA["RailStopX0"], LA["RailStopR"], angGap, 0.125 * 25.4, LA["RailStopRTop"],
                   "ok" if okSt else "FAILED"))
    # ADDED (#501, storage lead): the ledges' clearances, drawn and cut tallest (+RailStopTol): to the fin, the rails'
    # ends (the rail's end stands RailStopTol over a ledge drawn, so a ledge cut tallest just meets it), cage B and
    # every library moving part over 13 states (CHANGED, #500: the foot angles are gone) (carriage B's blocks are the nearest by design: the bottom
    # gap above)
    ledges = []
    for key in ("A", "B"):
        c = LibCarriageY(key)
        sa, sb_ = YR(c["face"], c["face"] + c["sign"] * LA["RailStopT"])
        ledges.append(Box(LA["RailStopX0"], x1_, sa, sb_, LA["RailZ"][0] - LA["RailStopH"], LA["RailZ"][0]))
    byN = {it.Name: it for it in list(fixed) + list(refs)}
    rows_ = []
    for nm_ in ["SpineFin", "RailA", "RailB"] +             sorted(n for n in byN if n.startswith(CageLiftNames("B"))):
        if nm_ in byN:
            rows_.append((min(l_.distToShape(byN[nm_].Shape)[0] for l_ in ledges), nm_))
    mv_ = []
    for k_ in range(13):
        for it in Moving(g, "lib", k_ / 12.0)[0]:
            bb_ = FreeCAD.BoundBox(it.Shape.BoundBox)
            bb_.enlarge(3.0)
            if any(bb_.intersect(l_.BoundBox) for l_ in ledges):
                mv_.append((min(l_.distToShape(it.Shape)[0] for l_ in ledges), it.Name, k_ / 12.0))
    mv_.sort()
    rows_.sort()
    rails_ = [r for r in rows_ if r[1].startswith("Rail")]
    others_ = [r for r in rows_ if not r[1].startswith("Rail")]
    okC = all(r[0] >= 0.0 - 1e-6 for r in rails_) and all(r[0] >= P["MinGap"] - 1e-6 for r in others_) and         (not mv_ or mv_[0][0] >= P["MinGap"] - 1e-6)
    bad += 0 if okC else 1
    out.append("  library ledge stops cut tallest (#501): to the rails' ends %s (they may meet: the rail's end is the "
               "ledge's top at worst); %s (on the ledge's square box: less the R at x 70, above); to "
               "the library's moving parts over 13 states nearest %.2f (%s at t %.2f) "
               "(all >= %.1f)  %s" % (
                   ", ".join("%.2f %s" % r for r in rails_),
                   ", ".join("%.2f %s" % r for r in others_[:6]) if others_ else "nothing else near",
                   mv_[0][0] if mv_ else 99.0, mv_[0][1] if mv_ else "-", mv_[0][2] if mv_ else 0.0, P["MinGap"],
                   "ok" if okC else "FAILED"))
    # MGN7H roll at S3: 20 N across the web at the pad's far edge, shared by two blocks, against MR
    for k in "CD":
        cx, cy = g["Col"][k]
        th = q_["Theta"][k]
        far = (cx - PC["PadR"] * math.cos(th), cy - PC["PadR"] * math.sin(th))
        rpx, rpy = q_["RailPt"][k]
        mz = 20.0 * math.hypot(far[0] - rpx, far[1] - rpy)
        fs = PC["BlkMR"] / (mz / PC["BlkN"])
        ok = fs >= Mat["BlkSF"]
        bad += 0 if ok else 1
        out.append("  MGN7H roll, carriage %s: S3 20 N at the pad's far edge, %.0f N.mm per block against MR %.0f: static "
                   "fs %.1f %s" % (k, mz / PC["BlkN"], PC["BlkMR"], fs, "ok" if ok else "FAILED"))
    # the StorageTie's 1.0 mm to each tube at x 196: under S3 the tie's ends move with the spines' tops in y and its
    # middle bends by its own S3 deflection
    # S2: the stalled carriage's moment bends each spine in y; at the tie's height (cantilever, the base moment held
    # over the whole length: an upper bound)
    hTie = (ST["Z"][0] + ST["Z"][1]) / 2
    dLibS2 = m2 * (hTie - LA["SpineZ0"]) ** 2 / (2 * LA["EAl"] * sp["Iw"])
    bx_, sw_ = PC["SpineBX"], PC["SpineWall"]
    iCart = (bx_ ** 4 - (bx_ - 2 * sw_) ** 4) / 12
    dCartS2 = STR["CartBaseMx"] * (hTie - q_["BaseTop"]) ** 2 / (2 * Mat["StE"] * iCart)
    ok = max(dLibS2, dCartS2) < 1.0
    bad += 0 if ok else 1
    out.append("  StorageTie to the tubes at x 196 under S2: the spines' tops move at most %.3f in y (library %.3f, "
               "cartridge %.3f) against 1.0  %s" % (max(dLibS2, dCartS2), dLibS2, dCartS2, "ok" if ok else "FAILED"))
    dTie = max(STR["CartTopY"], STR["LibTopY"]) + STR["TieMidY"]
    ok = dTie < 1.0
    bad += 0 if ok else 1
    out.append("  StorageTie to the tubes at x 196: %.2f mm static; under S3 it moves at most %.3f (spine top %.3f, "
               "its own bending %.3f)  %s" % (
                   min(ST["Y"][0] - ST["TubeFaceY"][0], ST["TubeFaceY"][1] - ST["Y"][1]), dTie,
                   max(STR["CartTopY"], STR["LibTopY"]), STR["TieMidY"], "ok" if ok else "FAILED"))
    # ADDED (v3, storage lead): the cartridge housing's +x wall where it is trimmed for the blocks, measured on the
    # built halves: a ray along x at the trim's mid height and on the loop centre from the cavity side; the wall is
    # the housing's solid length along it, against the printed-wall rule (at least 4 mm)
    wq = CartGeom(g)
    wz = (PC["HousingTrimZ0"] + PC["HousingTop"]) / 2
    walls = []
    # probes inside the cavity's y and z range (the left wall ends at y yL - 29, the roof starts at z 91), so each ray
    # crosses the +x wall alone
    yc0, yc1 = wq["yL"] + P["Hu"][0] + P["HLeftWall"] + 1.0, wq["yL"] + PC["HousingTrimHalfY"] - 1.0
    zc1 = P["Hz"][1] - P["HRoof"] - 1.0
    for it in fixed:
        if it.Name in ("CartHousingUpper", "CartHousingLower"):
            for yw in (yc0, wq["yL"], yc1):
                for zw_ in (PC["HousingTrimZ0"] + 1.0, wz, zc1):
                    ray = Box(wq["HousingX1"] - 12.0, wq["HousingX1"] + 2.0, yw - 0.05, yw + 0.05, zw_ - 0.05, zw_ + 0.05)
                    c_ = ray.common(it.Shape)
                    if c_.Volume > 1e-6:
                        walls.append((c_.Volume / 0.01, it.Name, yw, zw_))
    wmin = min(walls) if walls else (0.0, "-", 0.0, 0.0)
    ok = bool(walls) and wmin[0] >= PC["MinPrintWall"] - 1e-6
    bad += 0 if ok else 1
    out.append("  cartridge housing +x wall at the block trim (x face %.2f): thinnest %.2f mm (%s at y %.1f, z %.1f), "
               "printed-wall rule %.1f  %s" % (wq["HousingX1"] - PC["HousingTrim"], wmin[0], wmin[1], wmin[2], wmin[3],
                                                PC["MinPrintWall"], "ok" if ok else "FAILED"))
    # ADDED (#430): the lower housing's wall behind the bottom idler axle's nut relief (a ray along x on the axle), the
    # nut's room to the relief floor, and each cartridge idler's axial float between its nut and its plate (the storage
    # lead's #410 rule: at most 1.0)
    rr_, rd_ = PC["NutRelief"]
    yN, zN = PC["BotIdlerY"], P["ShaftZ"]
    ray = Box(wq["HousingX1"] - 12.0, wq["HousingX1"] + 2.0, yN - 0.05, yN + 0.05, zN - 0.05, zN + 0.05)
    wR = sum(ray.common(it.Shape).Volume for it in fixed if it.Name == "CartHousingLower") / 0.01
    nR = PC["AxleNutX"][0] - (wq["HousingX1"] - rd_)
    ok = wR >= PC["MinPrintWall"] - 1e-6 and nR >= P["MinGap"] - 1e-6
    bad += 0 if ok else 1
    out.append("  lower cartridge housing behind the bottom axle's nut relief (r %.1f, %.1f deep): wall %.2f mm (printed-"
               "wall rule %.1f), nut %.2f off the relief floor (>= %.1f)  %s" % (
                   rr_, rd_, wR, PC["MinPrintWall"], nR, P["MinGap"], "ok" if ok else "FAILED"))
    fT = (PC["IdX"][0] - PC["AxleNutX"][1]) + (PC["HeadX"][0] - PC["IdX"][1]) - 2 * PC["ShimT"]
    fB_ = (PC["IdX"][0] - PC["AxleNutX"][1]) + (PC["BotBlockX"][0] - PC["IdX"][1]) - 2 * PC["ShimT"]
    ok = abs(fT) < 1e-6 and abs(fB_) < 1e-6
    bad += 0 if ok else 1
    out.append("  cartridge idlers clamped by their inner races: nut, shim %.1f, idler %.1f, shim %.1f, plate; left over: "
               "top %.2f, bottom %.2f (0)  %s" % (PC["ShimT"], PC["IdX"][1] - PC["IdX"][0], PC["ShimT"], fT, fB_,
                                                 "ok" if ok else "FAILED"))
    # ADDED (#430, #439's cartridge side): the tensioner. The block, axle, nut and idler moved +-TensionTravel in z
    # against every fixed part but themselves, the angle (the block slides on it) and the belt (drawn at mid travel):
    # no overlap; the jack screw at its highest against both carriages at their lowest; the loop length it sets
    tt = PC["TensionTravel"]
    grpB = ("IdlerBlockCDBot", "IdlerAxleCDBot", "IdlerNutCDBot", "IdlerPulleyCDBot", "IdlerShimCDBotP",
            "IdlerShimCDBotN", "SleeveBlockCD1", "SleeveBlockCD2")
    skipB = set(grpB) | {"IdlerBlockAngleCD", "JackScrewCD"}
    near_, hits_ = (1e9, ""), []
    for dz in (-tt, tt):
        for it in fixed:
            if it.Name not in grpB:
                continue
            s_ = it.Shape.copy()
            s_.translate(V(0, 0, dz))
            for o in fixed:
                if o.Name in skipB or o.Role in ("belt", "ref", "zone") or not Near(s_, o.Shape, 3.0):
                    continue
                v_ = Overlap(s_, o.Shape)
                if v_ > 0.01:
                    hits_.append("%s/%s %.2f mm^3 at %+.1f" % (it.Name, o.Name, v_, dz))
                d_ = Gap(s_, o.Shape)
                if d_ < near_[0]:
                    near_ = (d_, "%s/%s at %+.1f" % (it.Name, o.Name, dz))
    jx, jy = PC["JackXY"]
    jTop = PC["BotBlockZ"][1] + tt + PC["JackL"]
    barTop = PC["BasePostZ1"] + PC["BaseBarT"]
    jProud = jTop - barTop
    jack = Cyl(PC["JackR"], barTop, jTop, jx, jy) if jProud > 1e-6 else None
    # the jack at its highest against every fixed part but the base bar and the block, and both carriages at their
    # lowest; then the key's path: a 2 mm hex key down to it from JackKeyZ, its short arm out to +x past the slide band
    # (the control box lifted out), with carriage C at its highest
    others_ = [o for o in fixed if o.Name not in ("BaseBarCD", "IdlerBlockCDBot", "JackScrewCD") and
               o.Role not in ("belt", "ref", "zone")]
    jGap = 99.0 if jack is None else min(
        [Gap(jack, o.Shape) for o in others_ if Near(jack, o.Shape, 20.0)] +
        [Gap(jack, m.Shape) for to in (0.0, 1.0) for m in Moving(g, "cart", to)[0]
         if m.Role != "belt" and Near(jack, m.Shape, 20.0)] + [99.0])
    kr, kz = PC["JackKeyR"], PC["JackKeyZ"]
    kArm = PC["SlideX"] + 10.0 - jx
    keyV = Cyl(kr, PC["BasePostZ1"] + PC["BaseBarT"], kz, jx, jy)
    kGap = []
    for to in (0.0, 1.0):
        mv_ = [m for m in Moving(g, "cart", to)[0] if m.Role != "belt"]
        worst_ = 99.0
        for ang in (-15.0, 0.0, 15.0, 30.0, 45.0):
            arm_ = Part.makeCylinder(kr, kArm, V(jx, jy, kz), V(math.cos(math.radians(ang)), math.sin(math.radians(ang)),
                                                                  0))
            key = keyV.fuse(arm_)
            worst_ = min([worst_] + [Gap(key, o.Shape) for o in others_ + mv_ if Near(key, o.Shape, 10.0)])
        kGap.append(worst_)
    kBest = max(kGap)
    jEng = PC["BotBlockZ"][1] - tt + PC["JackL"] - PC["BasePostZ1"]
    kL = 1.0 - (g["BeltR0"] - PC["IdToothR"]) / (PC["BotIdlerY"] - PC["DriveY"])
    # the reserve: the toothed slot sets the loop in 2 mm steps, so the best tooth leaves the set point within 1.0 of
    # loop length of mid travel and at least kL tt - 1.0 of take-up for creep (EA 5..20 kN, not read: #439)
    resL = kL * tt - 1.0
    ok = not hits_ and jGap >= P["MinGap"] - 1e-6 and jEng >= 2.0 and resL > 0.0 and kBest > 0.0
    bad += 0 if ok else 1
    lC = CartLoopLen(g)
    out.append("  cartridge belt tensioner (#439): bottom idler block +-%.1f in z, loop length +-%.2f (%.3f per mm) "
               "against a 2 mm tooth step, so at least %.2f of take-up for creep (%.1f..%.1f N at EA 5..20 kN over %.0f); "
               "an M4 set screw, 1/8 turn %.3f of idler (%.1f..%.1f N); no overlap over the travel%s, nearest %.2f (%s); "
               "jack screw %.2f over the base bar's top at the highest (%s), %.2f of thread in the bar at the lowest; "
               "a 2 mm hex key from z %.0f, its %.1f short arm swung -15..+45 deg from +x (one 60 deg regrip): %.2f clear "
               "with C at its highest end of travel (control box lifted out)  %s" % (
                   tt, kL * tt, kL, resL, 5000.0 * resL / lC, 20000.0 * resL / lC, lC, 0.7 / 8,
                   5000.0 * kL * 0.7 / 8 / lC, 20000.0 * kL * 0.7 / 8 / lC,
                   "" if not hits_ else " FAILED: " + "; ".join(hits_), near_[0], near_[1], max(0.0, jProud),
                   "flush" if jack is None else "%.2f to every other part, both carriages at their lowest, >= %.1f" % (
                       jGap, P["MinGap"]), jEng, kz, kArm, kBest, "ok" if ok else "FAILED"))
    # ADDED (#430, for #439's gauge): the free span to read the tension on by its frequency (T = 4 mu L^2 f^2): C's run
    # from carriage C's plate top to its top idler, with C at its lowest pad
    zPl = PadRange(g, "C")[0] - ClampDrop("C") + wq["CarH"] / 2
    out.append("  tension gauge span: C's run from carriage C's plate top (z %.2f, C at its lowest pad) to its top "
               "idler (z %.1f): %.1f mm free (the frequency method needs about 150)" % (
                   zPl, PC["IdlerZ"], PC["IdlerZ"] - zPl))
    # ADDED (v3, storage lead): the stow point post under S3, 20 N at its top in x or y. The post is a cantilever from
    # the foot plate's top; the foot tips about its edge on the bolts' stretch (bolt k = E As / grip). Worst direction:
    # y, where both bolts sit on the post's line, 9.5 from the edge
    hP = SI.StowPoint[6] - SP["FootT"]
    iP = SP["PostW"] ** 4 / 12.0
    dPost = Mat["HandN"] * hP ** 3 / (3 * Mat["StE"] * iP)
    mP = Mat["HandN"] * SI.StowPoint[6]
    pyc = (SI.StowPoint[3] + SI.StowPoint[4]) / 2
    leverY = pyc - SP["FootY"][0]
    fBy = mP / leverY / 2
    lv = [abs(b - SP["FootX"][0]) for b in SP["BoltX"]]
    fBx = mP * max(lv) / sum(v * v for v in lv)
    aB = As[SP["Bolt"]]
    kB = Mat["StE"] * aB / SP["BoltGrip"]
    dTip = max(fBy / kB / leverY, fBx / kB / max(lv)) * SI.StowPoint[6]
    sigP = mP / (SP["PostW"] ** 3 / 6.0)
    # welds: two fillets on the post's y faces, throat 0.7 x leg, length PostW. A y bump: a couple over PostW in
    # shear; an x bump: the two weld lines in bending about y (S = 2 t L^2 / 6)
    tW = 0.7 * SP["WeldLeg"]
    tauY = mP / SP["PostW"] / (tW * SP["PostW"])
    tauX = mP / (2 * tW * SP["PostW"] ** 2 / 6.0)
    tauW = max(tauX, tauY)
    # room for the screw heads: to the post faces and the plate's x edges
    px0 = (SP["FootX"][0] + SP["FootX"][1]) / 2 - SP["PostW"] / 2
    roomPost = min(px0 - (SP["BoltX"][0] + SP["BoltHeadD"] / 2), (SP["BoltX"][1] - SP["BoltHeadD"] / 2) -
                   (px0 + SP["PostW"]))
    roomEdge = min(SP["BoltX"][0] - SP["BoltHeadD"] / 2 - SP["FootX"][0],
                   SP["FootX"][1] - SP["BoltX"][1] - SP["BoltHeadD"] / 2)
    dP = dPost + dTip
    ok = (dP <= LA["S3Limit"] + 1e-9 and sigP <= Mat["StYield"] / Mat["YieldSF"] and max(fBx, fBy) / aB <= aBo
          and tauW <= SP["WeldAllow"] and roomPost >= 1.0 - 1e-9 and roomEdge >= 0.0)
    bad += 0 if ok else 1
    out.append("  StowPointPost under S3 (%.0f N at its top, z %.0f): %.0f mm square steel post %.3f mm plus the foot "
               "tipping on its 2 x %s %.3f = %.3f against %.1f; post %.1f MPa (<= %.0f), bolt %.0f N, %.1f MPa (<= %.0f);"
               " welds (2 x %.0f mm fillet on the y faces) %.1f MPa (<= %.0f); screw heads %.2f from the post, %.2f inside "
               "the plate's edge  %s" % (
                   Mat["HandN"], SI.StowPoint[6], SP["PostW"], dPost, SP["Bolt"], dTip, dP, LA["S3Limit"], sigP,
                   Mat["StYield"] / Mat["YieldSF"], max(fBx, fBy), max(fBx, fBy) / aB, aBo, SP["WeldLeg"], tauW,
                   SP["WeldAllow"], roomPost, roomEdge, "ok" if ok else "FAILED"))
    out.append("")
    return out, bad



# ---------------------------------------------------------------------------------------------------- interface
# ADDED (v3): the storage interface's checks (#279), with the interface's own solids.
LibGroups = ("LibTower", "LoopAB", "ShaftLib", "WormStageLib", "RefA", "RefB", "MovingA", "MovingB", "StorageTie",
             "BeamsLib")       # ADDED (#387): the beam ends on the library tower
CartGroups = ("TowerCD", "LoopCD", "ShaftCart", "WormStageCart", "RefC", "RefD", "MovingC", "MovingD",
              "BeamsCart")     # ADDED (#387): C's beam receivers on C's tube


def OwnerOf(it):
    """The interface keep-in group that owns a part: LibraryTower, CartridgeTower, or None (stack zones)."""
    if it.Role == "zone":
        return None
    if it.Mover in ("A", "B") or it.Group in LibGroups:
        return "LibraryTower"
    if it.Mover in ("C", "D") or it.Group in CartGroups:
        return "CartridgeTower"
    if it.Group in ("StowPoint", "CableTies"):
        return "CableRoutes"
    if it.Group == "StorageMounts":             # ADDED (#442)
        return "StorageMounts"
    if it.Group == "BeamJunction":              # ADDED (#502): L-J, in the CableRoutes group's BeamJunction keep-in
        return "CableRoutes"
    raise ValueError("part %s (group %s) has no keep-in owner" % (it.Name, it.Group))


def InterfaceStates(g):
    """(tower, t) states for the interface checks: 13 per tower over the travel, plus the two library states at the
    LibraryPadRise rule's limit (pad A at it, then pad B at it)."""
    states = [("lib", k / 12.0) for k in range(13)] + [("cart", k / 12.0) for k in range(13)]
    lim = SI.Faces["S0"] - SI.Item["BarePitch"]
    span = g["LibPMax"] - g["LibPMin"]
    states += [("lib", (lim - g["LibPMin"]) / span), ("lib", (g["LibK"] - lim - g["LibPMin"]) / span)]
    return states


def InterfaceChecks(g, fixed, refs):
    """Every part inside its owner's keep-in at every state, and no part in the head's swept volume (the interface's
    pass/fail mode, SI.HeadPassFail, with the ring-floor rule), except where the interface allows it: the head's
    inner work volume at stack K with K's owner inside K's payload column, and the head's work volume at a library
    column K while pad K is above S0 - BarePitch (the LibraryPadRise state rule excludes that state)."""
    out, bad, warn = [], 0, 0

    def Line(s=""):
        out.append(s)

    tol = IF["Tol"]
    keep, _ = IF["KeepInSolids"]()
    groupSolid = {}
    for n, s in keep.items():
        grp = IF["GroupOf"][n]
        groupSolid[grp] = s if grp not in groupSolid else groupSolid[grp].fuse(s)
    others = {n: s for n, s in keep.items() if IF["GroupOf"][n] not in ("LibraryTower", "CartridgeTower")}
    sb = SI.SlideBand
    band = Box(sb["RigidX"], sb["RigidX"] + 50.0, -50.0, 600.0, sb["FloorZ1"], sb["Z1"])
    slideHits = {}
    head = IF["HeadVolumes"](SI.HeadPassFail)
    column = {k: IF["PayloadColumn"](k) for k in SI.PayloadZones}
    ownerOfStack = {k: SI.PayloadZones[k]["Owner"] for k in SI.PayloadZones}
    padLimit = SI.Faces["S0"] - SI.Item["BarePitch"] + 1e-6
    items = [(it, "fixed", None) for it in fixed] + [(it, "ref", None) for it in refs if it.Role != "zone"]
    for tower, t in InterfaceStates(g):
        mv, pads = Moving(g, tower, t)
        items += [(it, "%s t %.3f" % (tower, t), pads) for it in mv]
    outside, intoOther, headHits, skipped = {}, {}, {}, 0
    for it, state, pads in items:
        own = OwnerOf(it)
        sh = it.Shape
        rest = sh.cut(groupSolid[own])
        v = 0.0 if rest.isNull() else rest.Volume
        if v > tol and (it.Name not in outside or v > outside[it.Name][0]):
            outside[it.Name] = (v, state, own, rest.BoundBox)
        if it.Role != "belt":
            v = IF["Shared"](sh, band)
            if v > tol:
                xm = sh.common(band).BoundBox.XMax
                if it.Name not in slideHits or xm > slideHits[it.Name][0]:
                    slideHits[it.Name] = (xm, state)
        for n, ks in others.items():
            # CHANGED (v4): tie hardware (CableTies) stands inside its own cable kind's route keep-in by design, and
            # nowhere else: a motor cable's tie base inside the sensor route (or a beam cable's inside the motor route,
            # the park or the stow point) fails
            if IF["GroupOf"][n] == own and (own != "CableRoutes" or n == "StowPoint" or n == TieRouteOf(it)):
                continue
            v = IF["Shared"](sh, ks)
            if v > tol:
                intoOther.setdefault(it.Name, {})[n] = max(v, intoOther.get(it.Name, {}).get(n, 0.0))
        for hn, hs in head.items():
            k = hn.split("_")[1] if "_" in hn else None
            if k in ("A", "B") and pads is not None and k in pads and pads[k] > padLimit:
                skipped += 1
                continue
            probe = hs
            if hn.startswith("HeadWorkInner") and ownerOfStack.get(k) == own:
                probe = hs.cut(column[k])
            v = IF["Shared"](probe, sh)
            if v > tol:
                headHits.setdefault(it.Name, {})[hn] = (max(v, headHits.get(it.Name, {}).get(hn, (0.0, ""))[0]), state)
    Line("Storage interface (#279, tools/stowage_interface.py %s): keep-ins and the head's swept volume" % SI.Version)
    Line("  %d part states (13 per tower and the two at the LibraryPadRise rule's limit); head mode %s (ring floor at %s);"
         % (len(items), SI.HeadPassFail, ", ".join(SI.RingFloorAt)))
    Line("  %d head checks skipped at library states the state rule excludes (pad K above %.3f while the head is at K)"
         % (skipped, padLimit))
    if outside:
        for n in sorted(outside):
            v, state, own, bb = outside[n]
            bad += 1
            Line("  %-24s %10.2f mm^3 outside %s (%s), x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f  FAILED" % (
                n, v, own, state, bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
    else:
        Line("  every part inside its owner's keep-in at every state: ok")
    if intoOther:
        for n in sorted(intoOther):
            bad += 1
            Line("  %-24s enters %s  FAILED" % (n, ", ".join("%s %.2f mm^3" % kv for kv in sorted(intoOther[n].items()))))
    else:
        Line("  no part enters a cable route, a connector park, the prep towers or the camera keep-in: ok")
    if headHits:
        for n in sorted(headHits):
            bad += 1
            Line("  %-24s meets %s  FAILED" % (n, ", ".join("%s %.2f mm^3 (%s)" % (hn, v, st) for hn, (v, st) in
                                                            sorted(headHits[n].items()))))
    else:
        Line("  no part meets the head's swept volume (the inner work volume at its own stack's column excepted): ok")
    # ADDED (v3, interface revision B): rigid parts at x <= RigidX inside the box's slide band
    if slideHits:
        for n in sorted(slideHits):
            bad += 1
            Line("  %-24s reaches x %.2f inside the slide band z %.3f..%.3f (rigid parts x <= %.1f), %s  FAILED" % (
                n, slideHits[n][0], sb["FloorZ1"], sb["Z1"], sb["RigidX"], slideHits[n][1]))
    else:
        Line("  every rigid part at x <= %.1f inside the slide band z %.3f..%.3f: ok" % (sb["RigidX"], sb["FloorZ1"],
                                                                                          sb["Z1"]))
    # ADDED (#460, storage lead): the carriage plates' boss (PC PlateBoss) and the -x column's M2 x 8 heads on it (not
    # modelled as parts: a cylinder of the head's diameter and height from the bar's top), at the 13 cartridge states,
    # against the tube's slot walls, the beam and cable tie points, the worm housing, the sensor cable route and the
    # cartridge tower's keep-in; the least gap of each
    q_ = CartGeom(g)
    hd_, hh_ = FastData["M2"]["Shcs"]
    least = {}
    outKeep = 0.0
    sens = [s for n, s in keep.items() if n == "SensorCableRoute"]
    for k_ in range(13):
        mv, pads = Moving(g, "cart", k_ / 12.0)
        for key in "CD":
            zc = pads[key] - ClampDrop(key)
            hp = PC["PlateH"] / 2
            sg_ = q_["Sgn"][key]
            ya_, yb_ = sorted((q_["PlateOut"][key], ColFace(q_, key, "N")))
            probe = Box(PlateX0(), PC["PlateBoss"]["X1"], ya_, yb_, zc - hp, zc + hp)
            yh = ColFace(q_, key, "N") - sg_ * PC["BlkClamp"]["SeatN"]
            for zb in BlockZ(zc):
                for dz in (-PC["BlkC"] / 2, PC["BlkC"] / 2):
                    probe = probe.fuse(CylY(hd_ / 2, min(yh, yh + sg_ * hh_), max(yh, yh + sg_ * hh_),
                                            BlkColumns()[0], zb + dz))
            rest = probe.cut(groupSolid["CartridgeTower"])
            outKeep = max(outKeep, 0.0 if rest.isNull() else rest.Volume)
            targets = [("tube " + key + " (its slot walls)", [it for it in refs if it.Name == "Tube" + key]),
                       ("worm housing", [it for it in fixed if it.Name.startswith("CartHousing")]),
                       ("beam and cable tie points", [it for it in fixed + list(refs)
                                                      if it.Name.startswith(("TieBase", "RiserTie", "Beam"))])]
            for lab, its in targets:
                for it in its:
                    d = Gap(probe, it.Shape)
                    if lab not in least or d < least[lab][0]:
                        least[lab] = (d, it.Name, k_ / 12.0)
            for s in sens:
                d = Gap(probe, s)
                if "sensor cable route" not in least or d < least["sensor cable route"][0]:
                    least["sensor cable route"] = (d, "SensorCableRoute", k_ / 12.0)
    okB = outKeep <= tol and all(v[0] >= P["MinGap"] - 1e-6 for v in least.values())
    bad += 0 if okB else 1
    Line("  carriage plates' boss (x %.1f..%.1f, %.2f proud) and the -x column's M2 x %.0f heads, 13 cartridge states: "
         "%.2f mm^3 outside the CartridgeTower keep-in; least gaps (>= MinGap %.1f): %s  %s" % (
             PlateX0(), PC["PlateBoss"]["X1"], PC["PlateBoss"]["T"], PC["BlkScrewLN"], outKeep, P["MinGap"],
             "; ".join("%s %.2f (%s, t %.2f)" % (lab, d, nm, t) for lab, (d, nm, t) in sorted(least.items())),
             "ok" if okB else "FAILED"))
    slide = SI.Frame["BoxLeft"] - SI.BoxSlideClear
    xm = max((it.Shape.BoundBox.XMax, it.Name) for it, _, _ in items)
    okSlide = xm[0] <= slide + 1e-6
    bad += 0 if okSlide else 1
    Line("  box slide path: parts end by x %.2f (%s), against %.3f  %s" % (xm[0], xm[1], slide,
                                                                         "ok" if okSlide else "FAILED"))
    top = max(it.Shape.BoundBox.ZMax for it, _, _ in items)
    okTop = top <= SI.StorageCeiling + 1e-6
    bad += 0 if okTop else 1
    Line("  highest part z %.2f, StorageCeiling %.1f  %s" % (top, SI.StorageCeiling, "ok" if okTop else "FAILED"))
    Line()
    return out, bad, warn


# ---------------------------------------------------------------------------------------------------- structure
# CHANGED, new (lane cart-fixed): the v2 brief's structural checks (S1 to S3 and its rules) for the shared cartridge
# tower. Beam formulas per member, sections and lengths from the model (PC, CartGeom). Sign convention: a vertical
# deflection is reported as its magnitude; every contribution at a point is added with its sign.
def RectJ(a, b):
    """Saint-Venant torsion constant of an a x b rectangle (a >= b), Roark's series form."""
    a, b = max(a, b), min(a, b)
    return a * b ** 3 * (1.0 / 3 - 0.21 * (b / a) * (1 - b ** 4 / (12.0 * a ** 4)))


def SpineSolve(couples, forces, ei, ls, lp, cb, kp, top=None):
    """Cantilever spine fixed through a base of rotational compliance cb (rad per N.mm), EI = ei up to ls, rigid
    above ls (the idler head), and an elastic prop kp (N/mm, 0 = none) at lp. couples: [(a, m)], forces: [(a, F)] in
    the bending plane at height a over the base top. Returns (slope(a), v(a), M at the base, R).
    CHANGED (v3, review): it integrates up to the highest of lp, ls and every load (or top), so a load or a read-out
    above the prop is not clamped to it (v2's prop was the spine's top; v3's StorageTie sits below the idler head)."""
    top = max([lp, ls] + [a for a, _ in couples] + [a for a, _ in forces] + ([top] if top else []))
    n = 1600
    dz = top / n
    zs = [i * dz for i in range(n + 1)]
    iP = int(round(lp / dz))

    def Run(cp, fs, rUnit):
        m0 = [sum(m for a, m in cp if a > z) + sum(f * (a - z) for a, f in fs if a > z) - rUnit * max(lp - z, 0.0)
              for z in zs]
        th = [cb * m0[0]]
        for i in range(1, n + 1):
            e1 = ei if zs[i - 1] < ls else ei * 1e6
            th.append(th[-1] + 0.5 * (m0[i - 1] + m0[i]) / e1 * dz)
        v = [0.0]
        for i in range(1, n + 1):
            v.append(v[-1] + 0.5 * (th[i - 1] + th[i]) * dz)
        return m0, th, v

    m0, th0, v0 = Run(couples, forces, 0.0)
    r = 0.0
    if kp > 0:
        m1, th1, v1 = Run([], [], 1.0)
        r = kp * v0[iP] / (1 - kp * v1[iP])
        m0 = [a - r * max(lp - z, 0.0) for a, z in zip(m0, zs)]
        th0 = [a + r * b for a, b in zip(th0, th1)]
        v0 = [a + r * b for a, b in zip(v0, v1)]

    def At(arr, a):
        i = max(0, min(n, int(round(a / dz))))
        return arr[i]
    return (lambda a: At(th0, a)), (lambda a: At(v0, a)), m0[0], r


STR = {}     # ADDED (v3, review): worst structural values the Joints section reuses


def MotorStallN(g, amps):
    """ADDED (#460): the pad force of a stalled tower motor at driver current amps, at the low friction bound (the
    Worm stage section's own formula: 17HS08 torque proportional to current, the 50:1 worm, the drive pulley)."""
    tMot = P["MotorTorqueNcm"] * amps / P["MotorRatedA"]
    lam = math.atan(1.0 / P["WormPD"])
    phi = math.atan(P["MuDryLow"] / math.cos(math.radians(20.0)))
    return tMot / 100.0 * 50 * math.tan(lam) / math.tan(lam + phi) / (g["R"] / 1000.0)


def BlkScrewCheck(pb, roll=0.0):
    """ADDED (#427, storage lead 2026-12-08): an MGN7H block held to its carriage plate by its M2 through steel clamp
    bars (PC BlkClamp, BlkScrewL). pb: the force pulling the block off the plate at the rail's centre (N); roll: a
    moment about the rail of either sign (N.mm). CHANGED (#460): both screw columns, two screws each. The block pivots
    about whichever edge the load presses (+x or -x, both tried with the roll of either sign); the screws' tensions
    grow with their distance from that edge (lever: the near column, leverX: the far one), and t2 is the far screw's,
    the largest over the cases. Returns those, the preload (lowest, highest) at PC BlkScrewTorque over Mat TorqueK,
    the engaged length and the strip strength in the block's thread (pi d Le / 2 x 0.58 x Mat StYield, #436's
    formula)."""
    xs = BlkColumns()
    t2, lever, leverX = 0.0, None, None
    for e in (PC["RailX"] - PC["BlkW"] / 2, PC["RailX"] + PC["BlkW"] / 2):
        ds = [abs(x - e) for x in xs]
        s2 = 2 * sum(d * d for d in ds)
        lever, leverX = min(ds), max(ds)
        for m in (roll, -roll):
            mt = pb * abs(PC["RailX"] - e) + m
            if mt > 0:
                t2 = max(t2, mt * max(ds) / s2)
    kLo, kHi = Mat["TorqueK"]
    d = float(PC["BlkScrew"][1:])
    pre = (PC["BlkScrewTorque"] * 1000.0 / (kHi * d), PC["BlkScrewTorque"] * 1000.0 / (kLo * d))
    eng = min(PC["BlkScrewL"] - (PC["PlateT"] - PC["BlkClamp"]["Seat"]),          # CHANGED (#460): both columns
              PC["BlkScrewLN"] - (PC["PlateT"] + PC["PlateBoss"]["T"] - PC["BlkClamp"]["SeatN"]))
    le = eng - Mat["LeadIn"][PC["BlkScrew"]]
    strip = math.pi * d * le / 2 * 0.58 * Mat["StYield"]
    return dict(lever=lever, leverX=leverX, t2=t2, pre=pre, eng=eng, le=le, strip=strip)


_WebCh = {}


def WebChannelSections(g, k):
    """ADDED (#460, storage lead): the carriage's web root sliced across the web (planes normal to its axis u) every
    WebChStep from WebChS0 to the web's end, with the -x bar's pocket and relief channel and without them (the -x
    pocket left out), from the model: [(s, (Iz, In, cz) with, (Iz, In, cz) without)]. Iz bends the web across its
    plane, In in its plane; cz is the farthest fibre from the centroid in z. The analytic web model (WebDepth, tw)
    does not see the channel."""
    if k in _WebCh:
        return _WebCh[k]
    q = CartGeom(g)
    th = q["Theta"][k]
    u, nv = V(math.cos(th), math.sin(th), 0), V(-math.sin(th), math.cos(th), 0)
    cx, cy = g["Col"][k]
    pad = PadRange(g, k)[0]
    real = globals()["BarPockets"]
    shapes = []
    for pk in (real, lambda: [x for x in real() if x[0] == "P"]):
        globals()["BarPockets"] = pk
        try:
            shapes.append([i for i in CartCarriage(g, k, pad) if i.Name == "Carriage" + k][0].Shape)
        finally:
            globals()["BarPockets"] = real

    def Sec(sh, s):
        ws = sh.slice(u, u.dot(V(cx, cy, 0) + u * s))
        fs = []
        for w_ in ws:
            try:
                fs.append(Part.Face(w_))
            except Exception:
                pass
        if not fs:
            return None
        fs.sort(key=lambda f_: -f_.Area)
        face = fs[0]
        for f_ in fs[1:]:
            face = face.cut(f_) if face.common(f_).Area > 1e-6 else face.fuse(f_)
        subs = face.Faces
        at = sum(f_.Area for f_ in subs)
        c = V(0, 0, 0)
        for f_ in subs:
            c = c + f_.CenterOfMass * (f_.Area / at)

        def Iax(a):
            tot = 0.0
            for f_ in subs:
                M = f_.MatrixOfInertia
                tot += a.x * (M.A11 * a.x + M.A12 * a.y + M.A13 * a.z) + a.y * (M.A21 * a.x + M.A22 * a.y + M.A23 * a.z)
                tot += a.z * (M.A31 * a.x + M.A32 * a.y + M.A33 * a.z)
                d_ = f_.CenterOfMass - c
                tot += f_.Area * (d_.cross(a)).Length ** 2
            return tot
        bb = face.BoundBox
        return Iax(V(0, 0, 1)), Iax(nv), max(bb.ZMax - c.z, c.z - bb.ZMin)
    out = []
    s = PC["WebChS0"]
    while s <= q["Web"][k]["sEnd"] + 1e-6:
        a_, b_ = Sec(shapes[0], s), Sec(shapes[1], s)
        if a_ and b_:
            out.append((s, a_, b_))
        s += PC["WebChStep"]
    _WebCh[k] = out
    return out


def TieJointLoads(g, f):
    """ADDED (#458): the bracket screws' tension from prop force f (N) along x at the tie screws. P: the block pries about
    its bottom edge on the spine's face, its screws at d from that edge, the far one taking f lever d_max / sum d^2. N:
    the bar pries about an end edge on the arm's underside, the prop's lever its depth under the arm."""
    n, p = TieJoint["N"], TieJoint["P"]
    zt = sum(p["TieScrewZ"]) / 2
    dP = [z - p["Z"][0] for z in p["SpineScrewZ"]]
    levP = zt - p["Z"][0]
    tP = f * levP * max(dP) / sum(d * d for d in dP)
    levN = n["Z"][1] - sum(n["TieScrewZ"]) / 2
    tN = 0.0
    for edge in n["X"]:
        dN = [abs(x - edge) for x in n["ArmScrewX"]]
        tN = max(tN, f * levN * max(dN) / sum(d * d for d in dN))
    return dict(N=dict(t=tN, lever=levN), P=dict(t=tP, lever=levP, d=dP))


# ADDED (#473; the storage lead's group (a), owner 2026-12-08): the joints whose tapped hole went through its part with
# room for a nut on the far face as drawn (no geometry changed to make room): (the label's start, the part the nut
# seats on (name start), the holes, converted to a nut). NutChecks checks every one at every state, converted or not; a
# converted joint that fails is a FAIL, and a joint that fails stays tapped (its reason is in the report).
NutJoints = [
    # CHANGED (#497): the library clamp screws go into DIN 562 square nuts (tab A) or printed pilots (tab B): SqNutChecks
    ("library pad arm to root block", "PadArm", "15-23 and 15-24 H1, H2", True),
    ("library head plate to spine top", "HeadAngle", "15-82 H2", False),
    ("cartridge idler axles", "IdlerHeadCD", "15-43 H3, H4", False),
]
NutToolSkip = ("CageRod", "CageRing", "CageBase", "CageKey", "CageThumb")     # the library cages: off to assemble
                                                                                # (CHANGED, #482: the built cages)
NutKind = {"cartridge idler axles": "nylock",    # the storage lead: a nylock where the joint can back off
           "library pad arm to root block": None}    # PadArmNut (set below RootStrip's comment)


def NutBody(f, seat, kind="hex"):
    """ADDED (#473): the nut (its circumscribed cylinder, so any turn of the hex is covered) and the screw's end past
    it, for a nut seated 'seat' along the screw from p0."""
    s_, m_ = (NylockData if kind == "nylock" else NutData)[f.Size]
    wd, wt = NutWasher[f.Size]
    washer = _Ax(f.P0, f.D, wd / 2, seat + 0.01, seat + wt)
    nut = _Ax(f.P0, f.D, s_ / math.sqrt(3.0), seat + wt, seat + wt + m_)
    tail = NutScrewL(f.Size, seat, kind)
    return washer.fuse(nut).fuse(_Ax(f.P0, f.D, float(f.Size[1:]) / 2, seat + wt + m_,
                                     max(tail, seat + wt + m_ + 0.01)))


def NutChecks(g, fixed, refs):
    """ADDED (#473): every NutJoints screw at every interface state (13 per tower and the two LibraryPadRise states;
    the other tower at t 0): its nut's seat on the part's far face (read from the model, against the table's), the nut
    and the screw's end past it (NutBody) at least MinGap from every part but the joint's own and the screw itself,
    inside its owner's keep-in, out of the slide band and the head's swept volume (as InterfaceChecks); and a nut
    driver (NutDriverOD over NutDriverReach along the axis) clear of every part at one state at least, to tighten it."""
    out, bad = ["Nuts on the through holes (ADDED #473, the storage lead's group (a); owner 2026-12-08: a nut where the "
                "tapped hole already went through and a nut fits as drawn, else the hole stays tapped)"], 0
    out.append("  nut ISO 4032, or ISO 7040 nylock (the pad arms and the idler axles; each taken as its circumscribed "
               "cylinder) and the "
               "screw's end %.0f pitches past it, at least %.1f from every other part and payload zone at every state; "
               "a nut driver (%s) over the nut and a hex driver (%s) on the head, %.0f along the axis, both clear at "
               "one state at least, to assemble (ASSUMED sizes). Thread strip: in the nut (the joint rows)" % (
                   NutProtrude, P["MinGap"], ", ".join("%s OD %.0f" % kv for kv in sorted(NutDriverOD.items())),
                   ", ".join("%s OD %.0f" % kv for kv in sorted(HexKeyOD.items())), NutDriverReach))
    tol = IF["Tol"]
    keep, _ = IF["KeepInSolids"]()
    groupSolid = {}
    for n_, s_ in keep.items():
        grp = IF["GroupOf"][n_]
        groupSolid[grp] = s_ if grp not in groupSolid else groupSolid[grp].fuse(s_)
    sb = SI.SlideBand
    band = Box(sb["RigidX"], sb["RigidX"] + 50.0, -50.0, 600.0, sb["FloorZ1"], sb["Z1"])
    head = IF["HeadVolumes"](SI.HeadPassFail)
    padLimit = SI.Faces["S0"] - SI.Item["BarePitch"] + 1e-6
    stat = {}       # (joint index, screw key) -> dict
    for tower, t in InterfaceStates(g):
        other = "cart" if tower == "lib" else "lib"
        mv, pads = Moving(g, tower, t)
        mvO, padsO = Moving(g, other, 0.0)
        allPads = dict(pads)
        allPads.update(padsO)
        # CHANGED (storage lead): the payload too. A stack zone is the column's whole height; at a state its payload
        # stands on the pad, so the zone is taken from the column's pad top up (a nut under its own pad is in the
        # zone's envelope, never in the payload)
        items = []
        for it in list(fixed) + list(refs) + mv + mvO:
            k_ = it.Name[len("StackZone"):] if it.Role == "zone" and it.Name.startswith("StackZone") else None
            if k_ in allPads:
                bz = it.Shape.BoundBox
                it = Item(it.Name, it.Group, it.Shape.common(Box(bz.XMin - 1, bz.XMax + 1, bz.YMin - 1, bz.YMax + 1,
                                                                 allPads[k_], bz.ZMax + 1)), "zone", it.Color)
                if it.Shape.isNull() or not it.Shape.Solids or it.Shape.Volume < 1e-6:
                    continue        # the pad at the zone's top: no payload
            items.append(it)
        byName = {it.Name: it for it in items}
        for f in Fasteners(g, allPads):
            for j, (lbl, pfx, holes, conv) in enumerate(NutJoints):
                if not f.Label.startswith(lbl):
                    continue
                ent = [e for e in f.Stack if e[0].startswith(pfx) and e[1] in ("tap", "nut")]
                if not ent or ent[0][0] not in byName:
                    continue
                part = byName[ent[0][0]]
                off_ = f.P0 - part.Shape.BoundBox.Center
                key = (j, ent[0][0], round(off_.x, 2), round(off_.y, 2), round(off_.z, 2))
                st = stat.setdefault(key, dict(j=j, nm=ent[0][0], size=f.Size, near=(99.0, ""), hits=set(),
                                               toolOk=[], toolHit={}, seat=None, seatTab=None, n=0,
                                               kind=NutKind.get(lbl, "hex") or PadArmNut))
                st["n"] += 1
                r_ = FastData[f.Size]["Clear"] / 2
                ring = _Ax(f.P0, f.D, r_ + 0.3, -2.0, f.L + 40.0).cut(_Ax(f.P0, f.D, r_ + 0.05, -2.0, f.L + 40.0))
                c_ = ring.common(part.Shape).BoundBox
                seat = max((V(x, y, z) - f.P0).dot(f.D) for x in (c_.XMin, c_.XMax) for y in (c_.YMin, c_.YMax)
                           for z in (c_.ZMin, c_.ZMax))
                st["seat"] = seat
                st["seatTab"] = ent[0][2] if ent[0][1] == "nut" else None
                body = NutBody(f, seat, st["kind"])
                line = Part.LineSegment(f.P0 - f.D * 2.0, f.P0 + f.D * (seat - 0.05)).toShape()
                own = set(e[0] for e in f.Stack)
                # the nut driver over the nut, and the hex key on the head (axles: the axle's own end) at once
                drv = _Ax(f.P0, f.D, NutDriverOD[f.Size] / 2, seat + NutWasher[f.Size][1] + 0.01,
                          seat + NutDriverReach).fuse(
                    _Ax(f.P0, f.D, HexKeyOD[f.Size] / 2, -NutDriverReach, -0.01))
                tHit = []
                for o in items:
                    if o.Name in own:
                        # the joint's own parts: the nut stands on the seat part's face, so no gap, but no overlap
                        for sol_, w_ in ((body, "nut"), (drv, "driver")):
                            if Near(sol_, o.Shape, 0.0) and sol_.common(o.Shape).Volume > 0.01:
                                (st["hits"].add("overlaps %s" % o.Name) if w_ == "nut" else tHit.append(o.Name))
                        continue
                    if o.Role == "bought" and Near(line, o.Shape, 0.0) and line.common(o.Shape).Edges:
                        continue        # the screw's own axle (a bought part on the hole's axis)
                    if Near(body, o.Shape, P["MinGap"] + 0.5):
                        d_ = body.distToShape(o.Shape)[0]
                        if d_ < st["near"][0]:
                            st["near"] = (d_, "%s (%s t %.3f)" % (o.Name, tower, t))
                    # the drivers: not through the payload (empty to assemble) nor the cage, which lifts off as one
                    # unit for assembly and service (ASSEMBLY.md, the cages)
                    if o.Role != "zone" and not o.Name.startswith(NutToolSkip) and Near(drv, o.Shape, 0.0):
                        v_ = drv.common(o.Shape).Volume
                        if v_ > 0.01:
                            tHit.append(o.Name)
                if tHit:
                    st["toolHit"]["%s t %.3f" % (tower, t)] = tHit
                else:
                    st["toolOk"].append("%s t %.3f%s" % (tower, t, " pad %s %.1f" % (f.Mover, allPads[f.Mover])
                                                          if f.Mover in allPads else ""))
                own_ = OwnerOf(part)
                rest = body.cut(groupSolid[own_])
                if not rest.isNull() and rest.Volume > tol:
                    st["hits"].add("%.2f mm^3 outside %s's keep-in" % (rest.Volume, own_))
                if IF["Shared"](body, band) > tol:
                    st["hits"].add("in the box's slide band (x > %.1f)" % sb["RigidX"])
                for hn, hs in head.items():
                    k = hn.split("_")[1] if "_" in hn else None
                    if k in ("A", "B") and k in allPads and allPads[k] > padLimit:
                        continue
                    if IF["Shared"](hs, body) > tol:
                        st["hits"].add("in the head's volume %s" % hn)
    for j, (lbl, pfx, holes, conv) in enumerate(NutJoints):
        sts = [v for k, v in sorted(stat.items()) if v["j"] == j]
        if not sts:
            out.append("  %s (%s): no screw found  FAILED" % (holes, lbl))
            bad += 1
            continue
        why = []
        for st in sts:
            if st["near"][0] < P["MinGap"] - 1e-6:
                why.append("%s's nut %.2f from %s" % (st["nm"], st["near"][0], st["near"][1]))
            why += ["%s's nut %s" % (st["nm"], h) for h in sorted(st["hits"])]
            if not st["toolOk"]:
                why.append("%s: no state where both drivers reach (%s)" % (
                    st["nm"], "; ".join("%s: %s" % (k, ", ".join(v)) for k, v in sorted(st["toolHit"].items())[:2])))
            if conv and (st["seatTab"] is None or abs(st["seatTab"] - st["seat"]) > 0.05):
                why.append("%s: the table's seat %s, the model's %.2f" % (st["nm"], st["seatTab"], st["seat"]))
        fits = not why
        st0 = sts[0]
        near = min(sts, key=lambda x: x["near"][0])["near"]
        nTool = min(len(x["toolOk"]) for x in sts)
        okStates = {}
        for x in sts:
            okStates[x["nm"]] = set(x["toolOk"]) if x["nm"] not in okStates else okStates[x["nm"]] & set(x["toolOk"])
        if conv:
            bad += 0 if fits else 1
            out.append("  %s, %s: NUT, %d screws, %s x %.0f (the nut's seat %.2f from the head); nearest %.2f (%s); "
                       "both drivers reach at %d of %d states%s  %s" % (
                           holes, lbl, len(sts), st0["size"], NutScrewL(st0["size"], st0["seat"], st0["kind"]),
                           st0["seat"],
                           near[0], near[1], nTool, st0["n"], "" if fits else ": " + "; ".join(why),
                           "ok" if fits else "FAILED"))
            for nm_, ss_ in sorted(okStates.items()):
                out.append("    %s: both drivers reach all its screws at %s" % (nm_, "; ".join(sorted(ss_)) or "none"))
        else:
            out.append("  %s, %s: stays TAPPED, a nut does not fit as drawn: %s%s" % (
                holes, lbl, "; ".join(sorted(set(why))[:4]) if why else "it fits now (could take a nut)",
                "" if why else "  NOTE"))
    out.append("")
    return out, bad


def LigamentChecks(g, fixed):
    """ADDED (#473; the gate from #409's parked branch 4400318, storage lead 2026-12-08): a hard gate for every part
    with a bearing seat (SeatFits): the ligament between the seat and the part's face in the direction the bearing
    pushes, bent over the seat's diameter as a simply supported beam, sigma = 3 F D / (2 b t^2) with b the seat's length
    (the generator's Creep model of the same ligament). The gate is on that model. A ring model, M = P R / pi at the
    load with R the ligament's mean radius (D + t) / 2 (Roark, thin ring under diametral load), sigma = 6 M / (b t^2),
    is reported beside it; it reads about 0.7..0.8 of the beam. Both at S1 and S2 against the 6061 allowable (yield /
    YieldSF); an unbounded Z crash on a 608 carrier is reported against yield, not gated (inspect after any
    crash). Loads,
    each all on one seat (conservative, as Creep): the 608 carriers the drive shaft's uplift, S1 both runs at their
    preload's upper bound, S2 one run at its S2 tension and the other at that preload, the crash SI.TowerLoads
    FaultDownN plus a preload (CHANGED, #496: the library carriers at least ShaftPlateChecks' loads); the library shaft
    plate 15-113 its share of the shaft's load (LibStructural); the idler
    cheeks' 625s the nearer cheek's share of the idler's load, which pulls down (LibStructural)."""
    out, bad = ["Bearing seat ligaments (ADDED #473, the gate from #409, storage lead: every part with a bearing seat; "
                "gate on the simply supported beam, the ring model beside it)"], 0
    tLib, tCart = LA["BeltT0"] + LA["BeltTol"], PC["BeltPreload"] + LA["BeltTol"]
    runS2 = {"Lib": LibRunS2(g), "Cart": STR["CartRunS2"]}
    t0 = {"Lib": tLib, "Cart": tCart}
    crash = SI.TowerLoads["FaultDownN"]
    aAl = Mat["AlYield"] / Mat["YieldSF"]
    for it in fixed:
        key = it.PartKey
        if key not in SeatFits or (key == "BearingCarrier" and not it.Name.endswith("1")):
            continue                         # one carrier per tower stands for its two (alike, #427)
        dn = SeatFits[key][0]
        if key == "BearingCarrier":
            tw = "Lib" if it.Name.startswith("Lib") else "Cart"
            loads = {"S1": 2 * t0[tw], "S2": runS2[tw] + t0[tw], "crash": crash + t0[tw]}
            if tw == "Lib":     # ADDED (#496): with the shaft plate's play open the carriers can take more
                loads["S1"] = max(loads["S1"], STR["LibCarrierS1"])
                loads["S2"] = max(loads["S2"], STR["LibCarrierS2"])
            dirn = V(0, 0, 1)
        elif key == "ShaftBlockLib":
            loads = {"S1": STR["ShaftBlockRpS1"], "S2": STR["ShaftBlockRpS2"]}
            dirn = V(0, 0, 1)
        else:
            loads = {"S1": STR["LibCheekFS1"], "S2": STR["LibCheekFS2"]}
            dirn = V(0, 0, -1)
        grp = [g_ for g_ in HoleGroups(it.Shape).values()
               if any(f_[0] == "Cylinder" and abs(2 * f_[1] - dn) < 0.02 for f_ in g_["faces"])]
        if not grp:
            out.append("  %s: no %g seat found  FAILED" % (it.Name, dn))
            bad += 1
            continue
        g_ = grp[0]
        seat = [f_ for f_ in g_["faces"] if f_[0] == "Cylinder" and abs(2 * f_[1] - dn) < 0.02]
        s0, s1 = min(f_[2] for f_ in seat), max(f_[3] for f_ in seat)
        b = s1 - s0
        # CHANGED (#481, storage lead): a through seat bears only over the outer ring's length in it: an F608's body
        # (SeatDepth608, the flange is outside) in a carrier, the floating 608's least length in 15-16 over its walk
        # (at least PillowWalkMin, the 15-16 float check)
        bLen = {"BearingCarrier": P["SeatDepth608"], "ShaftBlockLib": LA["PillowWalkMin"]}.get(key)
        if bLen is not None:
            b = min(b, bLen)
        c = g_["p"] + g_["d"] * ((s0 + s1) / 2)
        seg = Part.LineSegment(c, c + dirn * 60.0).toShape().common(it.Shape)
        ts = sorted(tuple(sorted(((e.Vertexes[0].Point - c).Length, (e.Vertexes[-1].Point - c).Length)))
                    for e in seg.Edges)
        if not ts:
            out.append("  %s: no ligament over its seat  FAILED" % it.Name)
            bad += 1
            continue
        t = ts[0][1] - ts[0][0]
        sig = {k: 3 * f * dn / (2 * b * t ** 2) for k, f in loads.items()}
        ring = {k: 6 * (f * (dn + t) / 2 / math.pi) / (b * t ** 2) for k, f in loads.items()}
        ok = all(sig[k] <= aAl + 1e-9 for k in ("S1", "S2"))
        bad += 0 if ok else 1
        out.append("  %-22s 6061, %g seat, %.2f of it bearing, ligament %.2f %s it: S1 %.0f N %.1f MPa, S2 %.0f N %.1f MPa "
                   "(<= %.0f; ring model S1 %.1f, S2 %.1f)%s  %s" % (
                       it.Name, dn, b, t, "over" if dirn.z > 0 else "under", loads["S1"], sig["S1"], loads["S2"],
                       sig["S2"], aAl, ring["S1"], ring["S2"],
                       "; an unbounded Z crash, %.0f N, %.0f MPa (ring %.0f) against the yield %.0f: %s" % (
                           loads["crash"], sig["crash"], ring["crash"], Mat["AlYield"],
                           "holds" if sig["crash"] <= Mat["AlYield"] else
                           "yields, reported, not gated (inspect the 15-31 seats after any crash)")
                       if "crash" in loads else "", "ok" if ok else "FAILED"))
    out.append("")
    return out, bad


def TieJointStiffness(g):
    """ADDED (#458): each end joint's stiffness along x at the tie screws (N/mm), friction holding (no slip).
    N: the head plate's bridge twists under the prop's moment about y (lever: the tie screws to the arm's mid-plane;
    the bridge as kHead takes it, hb x HeadT, hL long, Saint-Venant), in series with the arm screws' stretch as the bar
    rocks on its end edge, and the bar's own bending (stiff). P: the block rocks on its bottom edge against the two M4,
    each the screw's stretch in series with the spine wall's local bending (a fixed-fixed strip across the bore, 10
    wide), and the upper part bends as a cantilever from the step."""
    Ea, Ga, Es = Mat["AlE"], Mat["AlG"], Mat["StE"]
    n, p = TieJoint["N"], TieJoint["P"]
    As = {"M3": 5.03, "M4": 8.78}
    hw = HeadWeb(g["LibGeo"]["cheek"])
    hb, hL, hT = hw[2][0] - hw[0][0], g["LibGeo"]["cheek"]["hub"][0] - (ST["Y"][0] + ST["Y"][1]) / 2, LA["HeadT"]
    zt = sum(n["TieScrewZ"]) / 2
    e = LA["HeadZ0"] + hT / 2 - zt
    kTw = Ga * RectJ(hb, hT) / (e * e * hL)
    lN = n["Z"][1] - zt
    kS = Es * As["M3"] / (n["ArmScrewL"])
    kRock = 1e18
    for edge in n["X"]:
        kRock = min(kRock, kS * sum((x - edge) ** 2 for x in n["ArmScrewX"]) / lN ** 2)
    xLen, yTh, zH = n["X"][1] - n["X"][0], n["Y"][1] - n["Y"][0], lN
    kBarN = 3 * Ea * (yTh * xLen ** 3 / 12) / zH ** 3
    kN = 1.0 / (1.0 / kTw + 1.0 / kRock + 1.0 / kBarN)
    w, span, t = 10.0, PC["SpineBY"] - 2 * PC["SpineWall"], PC["SpineWall"]
    kWall = 192 * Es * (w * t ** 3 / 12) / span ** 3
    kSP = 1.0 / (1.0 / (Es * As["M4"] / p["SpineScrewL"]) + 1.0 / kWall)
    lev = sum(p["TieScrewZ"]) / 2 - p["Z"][0]
    kRockP = kSP * sum((z - p["Z"][0]) ** 2 for z in p["SpineScrewZ"]) / lev ** 2
    xP, yP, lU = p["X"][1] - p["X"][0], p["Y"][1] - ST["Y"][1], sum(p["TieScrewZ"]) / 2 - p["StepZ"]
    kLeg = 3 * Ea * (yP * xP ** 3 / 12) / lU ** 3
    kP = 1.0 / (1.0 / kRockP + 1.0 / kLeg)
    return dict(N=dict(k=kN, twist=kTw, rock=kRock, bar=kBarN, e=e, J=RectJ(hb, hT), hb=hb, hL=hL),
                P=dict(k=kP, rock=kRockP, leg=kLeg, wall=kWall, lever=lev, lU=lU, xP=xP, yP=yP))


def TieShapeEdge(x, z):
    """ADDED (#458): the least distance from a point of the tie's plane (x, z) to the tie's outline (TieShape), in 2D."""
    x0, x1, xs = ST["X"][0], ST["X"][1], ST["ArmStepX"]
    z0, z1, za = ST["Z"][0], ST["Z"][1], ST["ArmTopZ"]
    poly = [(x0, z0), (x1, z0), (x1, z1), (xs, z1), (xs, za), (x0, za)]
    best = 1e9
    for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
        dx, dz = bx - ax, bz - az
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - (ax + t * dx), z - (az + t * dz)))
    return best


def TieJointChecks(g, fixed):
    """ADDED (#458): the StorageTie's end joints (TieJoint) under S1, S2 and S3: friction (slip), stiffness (the joints'
    share of the prop's travel), stresses; the threads' engagement and strip; the tie's hole edge distances (1.5 d);
    the M4 tips short of the spine's bore; every screw head clear of every moving part over 13 states per tower."""
    out, bad = ["StorageTie end joints (ADDED #458; storage lead 2026-12-08): flat tie, side brackets 15-88 (-x) and "
                "15-87 (+x), friction joints"], 0
    Ea, Ga = Mat["AlE"], Mat["AlG"]
    aAl = Mat["AlYield"] / Mat["YieldSF"]
    kLo, kHi = Mat["TorqueK"]
    n, p = TieJoint["N"], TieJoint["P"]
    tjk = TieJointStiffness(g)
    fs = {"S1": STR["TieS1"], "S2": STR["TieS2"], "S3": STR["TieS3"]}
    dmax = {"S1": Mat["S1Max"], "S2": None, "S3": Mat["S3Max"]}
    preLo = TieJoint["TorqueM3"] * 1000.0 / (kHi * 3.0)
    fric = Mat["Mu"] * 2 * preLo
    preLoM4 = TieJoint["TorqueM4"] * 1000.0 / (kHi * 4.0)      # ADDED (storage lead): 15-87 on the spine
    fricM4 = Mat["Mu"] * 2 * preLoM4
    out.append("  prop force: S1 %.1f N (every fill), S2 %.1f N (stall), S3 %.1f N (20 N on the idler head); friction per "
               "end %.0f N (2 x M3 at %.1f N.m, the lowest preload %.0f N, Mu %.2f); 15-87 on the spine %.0f N (2 x M4 at "
               "%.1f N.m, the lowest preload %.0f N)" % (
                   fs["S1"], fs["S2"], fs["S3"], fric, TieJoint["TorqueM3"], preLo, Mat["Mu"], fricM4,
                   TieJoint["TorqueM4"], preLoM4))
    out.append("  member                   | case | load                                     | deflection            | "
               "stress               | verdict")

    def Row(member, case, load, defl, dlim, sig, slim, note="", extraOk=True):
        nonlocal bad
        ok = (defl is None or dlim is None or abs(defl) <= dlim + 1e-9) and (sig is None or sig <= slim + 1e-9) and extraOk
        bad += 0 if ok else 1
        dtx = "-" if defl is None else ("%.4f mm" % abs(defl) + ("" if dlim is None else " (<= %.2f)" % dlim))
        stx = "-" if sig is None else "%.1f MPa (<= %.0f)" % (sig, slim)
        out.append("  %-24s | %-4s | %-40s | %-21s | %-20s | %s" % (member, case, load, dtx, stx, "ok" if ok else "FAIL"))
        if note:
            out.append("      " + note)

    tw = tjk["N"]
    for case in ("S1", "S2", "S3"):
        f = fs[case]
        slipOk = f <= fric / 1.5
        # N: the arm's twist (shear tau = M t / J), the bar's bending at the arm (section y x, depth x)
        m = f * tw["e"]
        tau = m * LA["HeadT"] / tw["J"]
        Row("-x joint (15-88, arm)", case, "prop %.1f N, %.1f under the arm" % (f, tw["e"]), f / tw["k"], dmax[case],
            math.sqrt(3) * tau, aAl, "the bridge's twist %.0f, the screws' rocking %.0f, the bar %.0f N/mm; no slip "
            "(%.1f N on %.0f N of friction, >= 1.5): %s" % (tw["twist"], tw["rock"], tw["bar"], f, fric,
                                                          "ok" if slipOk else "FAILED"), slipOk)
        # ADDED (storage lead 2026-12-08): the bracket 15-87 on the spine's face, its own slip on the 2 x M4's preload
        slipM4 = f <= fricM4 / 1.5
        Row("+x bracket on the spine", case, "prop %.1f N in the M4 joint's face" % f, None, None, None, 0.0,
            "no slip on the spine's face: %.1f N on %.0f N of friction (2 x M4 at %.1f N.m, the lowest preload %.0f N "
            "each, Mu %.2f), >= 1.5: %s" % (f, fricM4, TieJoint["TorqueM4"], preLoM4, Mat["Mu"],
                                            "ok" if slipM4 else "FAILED"), slipM4)
        pp = tjk["P"]
        sigLeg = f * pp["lU"] / (pp["yP"] * pp["xP"] ** 2 / 6)
        Row("+x joint (15-87, spine)", case, "prop %.1f N, %.1f over its bottom edge" % (f, pp["lever"]),
            f / pp["k"], dmax[case], sigLeg, aAl, "the block rocking on the M4 and the wall %.0f, its upper part %.0f "
            "N/mm (wall %.0f per screw); no slip (%.1f N on %.0f N): %s" % (pp["rock"], pp["leg"], pp["wall"], f, fric,
                                                                            "ok" if slipOk else "FAILED"), slipOk)
    # threads: engagement and strip (the preload at its highest under strip / StripSF, Mat)
    tjl = TieJointLoads(g, fs["S2"])
    out.append("  threads (engaged length less one pitch's lead-in; strip pi d Le / 2 x 0.58 x yield of the tapped part; "
               "the highest preload plus the S2 tension at most strip / %.1f; M3 in a bracket engaged >= 4.5, storage "
               "lead):" % Mat["StripSF"])
    # the tie screws carry the prop in shear (no tension); the bracket screws the prying tension (TieJointLoads)
    thr = [("tie screws in 15-88", "M3", TieJoint["TorqueM3"], n["TieScrewL"] - ST["T"], Mat["AlYield"], 4.5, 0.0),
           ("tie screws in 15-87", "M3", TieJoint["TorqueM3"], p["TieScrewL"] - ST["T"], Mat["AlYield"], 4.5, 0.0),
           ("arm screws in 15-14 (#497)", "M3", TieJoint["TorqueM3"], n["Z"][0] + n["ArmScrewL"] - LA["HeadZ0"],
            Mat["AlYield"], 4.5, tjl["N"]["t"]),
           ("15-87 to the spine wall", "M4", TieJoint["TorqueM4"], p["SpineScrewSeatX"] + p["SpineScrewL"] - p["X"][1],
            Mat["A36Yield"], None, tjl["P"]["t"])]
    for nm, sz, tq, eng, yld, need, tS2 in thr:
        d = float(sz[1:])
        le = eng - Mat["LeadIn"][sz]
        strip = math.pi * d * le / 2 * 0.58 * yld
        pHi = tq * 1000.0 / (kLo * d)
        ok = pHi + tS2 <= strip / Mat["StripSF"] + 1e-9 and (need is None or eng >= need - 1e-9)
        bad += 0 if ok else 1
        out.append("    %-24s %s at %.1f N.m: engaged %.2f%s, preload up to %.0f N + S2 %.0f N, strip %.0f / %.1f = %.0f"
                   "  %s" % (nm, sz, tq, eng, "" if need is None else " (>= %.1f)" % need, pHi, tS2, strip,
                             Mat["StripSF"], strip / Mat["StripSF"], "ok" if ok else "FAILED"))
    # the M4 tips: at or short of the bore's face (D's beam cable runs in the bore)
    tip = p["SpineScrewSeatX"] + p["SpineScrewL"]
    bore = CartGeom_SpineX0() + PC["SpineWall"]
    ok = tip <= bore + 1e-9
    bad += 0 if ok else 1
    out.append("  15-87's M4 x %.0f tips at x %.2f, %.2f short of the spine's bore face (x %.2f; nothing may stand in the "
               "bore)  %s" % (p["SpineScrewL"], tip, bore - tip, bore, "ok" if ok else "FAILED"))
    # the tie's holes: edge distance at least 1.5 d to the tie's outline
    holes = [(x_, z_, 3.0) for z_ in n["TieScrewZ"] for x_ in (n["TieScrewX"],)] + \
            [(x_, z_, 3.0) for z_ in p["TieScrewZ"] for x_ in (p["TieScrewX"],)] + [(ST["PeX"], ST["PeZ"], 5.0)]
    worst = None
    for x_, z_, d in holes:
        e_ = TieShapeEdge(x_, z_)
        r_ = e_ / d
        if worst is None or r_ < worst[0]:
            worst = (r_, e_, d, x_, z_)
        if e_ < 1.5 * d - 1e-6:
            bad += 1
            out.append("    tie hole at (%.2f, %.2f): edge %.2f under 1.5 d = %.2f  FAILED" % (x_, z_, e_, 1.5 * d))
    out.append("  the tie's %d holes (laser, 3.4 and 5.5, over its %.2f): edge distance >= 1.5 d; least %.2f d (%.2f at "
               "(%.2f, %.2f))  %s" % (len(holes), ST["T"], worst[0], worst[1], worst[3], worst[4],
                                      "ok" if worst[0] >= 1.5 - 1e-6 else "FAILED"))
    # every socket head clear of every moving part over 13 states per tower (the arm's two sit in its counterbores)
    heads = []
    for f_ in TieFasteners(g):
        if f_.Kind == "SHCS":
            dk, k_ = FastData[f_.Size]["Shcs"]
            heads.append((f_, _Ax(f_.P0, f_.D, dk / 2, -k_, 0.0)))
    near = None
    for tower in ("lib", "cart"):
        for i in range(13):
            for it in Moving(g, tower, i / 12.0)[0]:
                for f_, hs in heads:
                    if not Near(hs, it.Shape, 3.0):
                        continue
                    dd = Gap(hs, it.Shape)
                    if near is None or dd < near[0]:
                        near = (dd, it.Name, tower, i)
    okH = near is None or near[0] >= 1.0 - 1e-6
    bad += 0 if okH else 1
    out.append("  the joints' %d socket heads to every moving part over 13 states per tower: %s  %s" % (
        len(heads), "none within 3 mm" if near is None else "nearest %.2f (%s, %s state %d)" % near,
        "ok (>= 1.0)" if okH else "FAILED (under 1.0)"))
    out.append("")
    return out, bad


def CartStructure(g):
    """S1 working (sustained), S2 stall, S3 handling, and the brief's rules, for the parts of the shared tower."""
    q = CartGeom(g)
    out, bad = [], [0]
    rows = []
    Ea, Ga, Es, Gs = Mat["AlE"], Mat["AlG"], Mat["StE"], Mat["StG"]
    aAl, aSt = Mat["AlYield"] / Mat["YieldSF"], Mat["StYield"] / Mat["YieldSF"]
    aSh, aBo = Mat["CommonShaftYield"] / Mat["YieldSF"], Mat["BoltYield"] / Mat["YieldSF"]
    s1Max, s3Max = Mat["S1Max"], Mat["S3Max"]

    def Row(member, case, load, defl, dmax, stress, smax, note=""):
        ok = (defl is None or abs(defl) <= dmax + 1e-9) and (stress is None or stress <= smax + 1e-9)
        bad[0] += 0 if ok else 1
        dtx = "-" if defl is None else "%.4f mm (<= %.2f)" % (abs(defl), dmax)
        stx = "-" if stress is None else "%.1f MPa (<= %.0f)" % (stress, smax)
        line = "%-24s | %-2s | %-40s | %-21s | %-20s | %s" % (member, case, load, dtx, stx, "ok" if ok else "FAIL")
        rows.append(line + (" (%s)" % note if note else ""))
        out.append("  " + line)
        if note:
            out.append("      " + note)

    # ---- sections
    # CHANGED (v3): the spine is a hollow square steel tube (closed section, Bredt torsion); the StorageTie props its
    # top in x (through the library tower), nothing props it in y; the base is a slotted plate on two rectangular posts
    bx, by, sw = PC["SpineBX"], PC["SpineBY"], PC["SpineWall"]
    spIx = (bx * by ** 3 - (bx - 2 * sw) * (by - 2 * sw) ** 3) / 12     # bending in y
    spIy = (by * bx ** 3 - (by - 2 * sw) * (bx - 2 * sw) ** 3) / 12     # bending in x
    spZx, spZy = spIx / (by / 2), spIy / (bx / 2)
    spAm, spPm = (bx - sw) * (by - sw), 2 * ((bx - sw) + (by - sw))
    spJ = 4 * spAm ** 2 * sw / spPm
    ls = PC["SpineTop"] - q["BaseTop"]
    lp = (ST["Z"][0] + ST["Z"][1]) / 2 - q["BaseTop"]            # the tie's line over the base top
    t = PC["BaseBarT"]
    lb = PC["BasePostY"][1][0] - PC["BasePostY"][0][1]
    bw = PC["SpineX1"] - PC["SaddleX0"]                          # base plate width in x where the slots are
    barI, barJ = bw * t ** 3 / 12, RectJ(bw, t)
    lig = ((q["BeltX0"] - PC["SlotMargin"]) - PC["SaddleX0"], PC["SpineX1"] - (q["BeltX1"] + PC["SlotMarginX1"]))
    barZs = sum(lig) * t ** 2 / 6                                # bar section through a belt slot: two ligaments
    barJs = sum(RectJ(l_, t) for l_ in lig)                      # ADDED (v3, #282 review): torsion through a slot
    pX, pY = PC["BasePostX"][1] - PC["BasePostX"][0], PC["BasePostY"][0][1] - PC["BasePostY"][0][0]
    postI = pY * pX ** 3 / 12                                    # posts bend about y (depth along x)
    postZ = pY * pX ** 2 / 6
    hPost = PC["BasePostZ1"]
    cbx = lb / (12 * Es * barI)                               # central couple on a simply supported bar
    cby = 1.0 / (4 * Gs * barJs / lb) + hPost / (2 * Ea * postI)    # CHANGED (#497): 6061 posts  # CHANGED (v3): twisting through the slotted section
    # StorageTie prop in x at the tie line: the tie's axial stiffness in series with the library spine tube's x
    # bending at the head plate (6061 tube alone; the fin adds nothing in x). CHANGED (#417): and with the head
    # plate's arm and bridge in their own plane, a cantilever from the wide part (the hub cheek's -y face) to the tie
    # line at the bridge's width over its whole length (conservative: the arm is wider), in bending and shear (k 5/6).
    # CHANGED (#458): the tie spans between its brackets' screws (TieJoint), its least height under the arm; the two
    # end joints are in series (TieJointStiffness: the arm's twist and the screws at -x, the block at +x)
    tieL, tieT = TieJoint["P"]["TieScrewX"] - TieJoint["N"]["TieScrewX"], ST["T"]
    tieH = min(ST["ArmTopZ"], ST["Z"][1]) - ST["Z"][0]
    tieA = tieT * tieH
    kTie = Es * tieA / tieL
    lsx = SpineSection()
    kLibX = 3 * Ea * lsx["IsTube"] / (LA["HeadZ0"] - LA["SpineZ0"]) ** 3
    hw = HeadWeb(g["LibGeo"]["cheek"])
    hb, hL, hT = hw[2][0] - hw[0][0], g["LibGeo"]["cheek"]["hub"][0] - (ST["Y"][0] + ST["Y"][1]) / 2, LA["HeadT"]
    kHead = 1.0 / (hL ** 3 / (3 * Ea * hT * hb ** 3 / 12) + hL / (5.0 / 6.0 * Ga * hb * hT))
    tjk = TieJointStiffness(g)
    kPropX = 1.0 / (1.0 / kTie + 1.0 / kLibX + 1.0 / kHead + 1.0 / tjk["N"]["k"] + 1.0 / tjk["P"]["k"])
    STR["TieK"] = dict(prop=kPropX, tie=kTie, lib=kLibX, head=kHead, N=tjk["N"]["k"], P=tjk["P"]["k"])
    nb, sb = PC["BlkN"], PC["BlkL"] + PC["BlkGap"]
    zb = BlockZ(0.0)
    # pitch and yaw: the blocks as springs k at their centres plus each block's own tilt (k L1^2 / 12); roll: k
    # (WR/2)^2 per block. Both models ASSUMED (HIWIN gives no moment stiffness)
    kBlk = PC["BlkK"] * sum(z * z for z in zb) + nb * PC["BlkK"] * PC["BlkL1"] ** 2 / 12
    kRoll = nb * PC["BlkK"] * (PC["RailWR"] / 2) ** 2
    tw = PC["WebT"]

    # ---- moving mass per carriage (6061 parts from the model, the block from the catalog)
    wt = {}
    for k in "CD":
        p0, p1 = PadRange(g, k)
        vol = sum(it.Shape.Volume for it in CartCarriage(g, k, (p0 + p1) / 2) if it.Role == "cut")
        wt[k] = (vol * Mat["AlRho"] + PC["BlkN"] * PC["BlkG"]) * 9.81e-3

    def Web(k):
        return q["Web"][k]

    def WebEI(k, s):
        return Ea * tw * WebDepth(Web(k), s) ** 3 / 12

    # ADDED (#478): the pad's comb notches (PC PadNotchA). The notched area comes from the model (PadSolid, holes not
    # cut); the stack's pressure is spread over what is left (S1), and the side-edge strip (S2, S3) is no wider than
    # the land the two notches next to it leave (sharp inner corners: their r 1 only widens it)
    padT = PC["PadT"]
    notchA = math.pi * PC["PadR"] ** 2 - PadSolid(g, "C", padT).Volume / padT
    ringA = math.pi * (PC["PadR"] ** 2 - PC["PadNotchR0"] ** 2)

    def NotchLand(phi):
        """Width of the pad left along the ray at phi (deg from the web) between the notches either side of it."""
        half = PC["PadR"]
        for a_ in PC["PadNotchA"]:
            d_ = math.radians(abs((phi - a_ + 180.0) % 360.0 - 180.0))
            if d_ < math.pi / 2:
                half = min(half, PC["PadNotchR0"] * math.sin(d_) - PC["PadNotchW"] / 2 * math.cos(d_))
        return 2 * half
    sideLand = min(NotchLand(90.0), NotchLand(-90.0))
    beffSide = min(30.0, sideLand)
    padPA = math.pi * PC["PadR"] ** 2 / (math.pi * PC["PadR"] ** 2 - notchA)     # pressure factor on the lands

    def WebInt(k, sF, sP, fn):
        """Integral over the web from max(sF, sP, WebFar) to its root sH of (s - sF)(s - sP) / fn(s)."""
        w = Web(k)
        a, b = max(sF, sP, PC["WebFar"]), w["sH"]
        n = 400
        tot = 0.0
        for i in range(n):
            s = a + (b - a) * (i + 0.5) / n
            tot += (s - sF) * (s - sP) / fn(s) * (b - a) / n
        return tot

    def WebTwist(k, s0, torque):
        w = Web(k)
        a, b = max(s0, PC["WebFar"]), w["sH"]
        n = 200
        tot = 0.0
        for i in range(n):
            s = a + (b - a) * (i + 0.5) / n
            dpt = WebDepth(w, s)
            tot += torque / (Ga * RectJ(dpt, tw)) * (b - a) / n
        return tot

    def Pts(k):
        """Pad points: name, plan point, s along the arm, side offset (0 on the web line)."""
        cx, cy = g["Col"][k]
        th = q["Theta"][k]
        u, n = (math.cos(th), math.sin(th)), (-math.sin(th), math.cos(th))
        r = PC["PadR"]
        return [("far edge", (cx - r * u[0], cy - r * u[1]), -r, 0.0),
                ("near edge", (cx + r * u[0], cy + r * u[1]), r, 0.0),
                ("side edge +", (cx + r * n[0], cy + r * n[1]), 0.0, r),
                ("side edge -", (cx - r * n[0], cy - r * n[1]), 0.0, -r),
                ("centre", (cx, cy), 0.0, 0.0)]

    def Rot(loads, kOwn):
        """Spine rotation (about x, about y) at each loaded carriage, plus the own block's tilt. loads: {k: (F down at
        plan point (x, y), carriage height a over the base top)}. Returns {k: (wx, wy)}, base moments, prop force."""
        cy_, cx_ = [], []
        for k, (f, (px, py), a) in loads.items():
            bxp, byp = q["BeltPt"][k]
            dx, dy = px - bxp, py - byp
            cy_.append((a, f * dy))      # bending in y: 2D couple = -m_x = F dy
            cx_.append((a, f * dx))      # bending in x: 2D couple = m_y = F dx
        sy, vy, my0, ry = SpineSolve(cy_, [], Es * spIx, ls, lp, cbx, 0.0)
        sx, vx, mx0, rx = SpineSolve(cx_, [], Es * spIy, ls, lp, cby, kPropX)
        res = {}
        for k, (f, (px, py), a) in loads.items():
            bxp, byp = q["BeltPt"][k]
            dx, dy = px - bxp, py - byp
            wx, wy = -sy(a), sx(a)
            if k == kOwn:
                wx += (-f * dy) / kBlk
                wy += (f * dx) / kBlk
            res[k] = (wx, wy)
        return res, my0, mx0, rx

    def VertAt(k, wv, pt):
        bxp, byp = q["BeltPt"][k]
        rx_, ry_ = pt[0] - bxp, pt[1] - byp
        return wv[0] * ry_ - wv[1] * rx_

    def CarA(k, pad):
        return pad - ClampDrop(k) - q["BaseTop"]

    out.append("Structure of the shared cartridge tower (lane cart-fixed; v2 brief S1 to S3 and rules)")
    out.append("  materials: 6061-T6 E %.0f GPa, allowable %.0f MPa (yield %.0f / %.1f); 1018 steel E %.0f GPa, "
               "allowable %.0f MPa" % (Ea / 1000, aAl, Mat["AlYield"], Mat["YieldSF"], Es / 1000, aSt))
    out.append("  (yield 370 and the factor 1.5 ASSUMED); the drive shaft's 608s sit in 6061 carriers (v3), so the "
               "printed housing carries only the worm's bearings; the supports' creep is in S1;")
    out.append("  S1 is the structure's share at the pad (the belt's stretch is in the drive's own 0.05 of the budget)")
    out.append("  spine steel tube %.2f x %.2f x %.3f (I %.0f mm^4, J %.0f, Bredt), %.1f long over the base top, on a"
               " solid saddle to z %.0f; base plate %.2f x %.2f spanning %.2f between posts %.1f x %.2f" % (
                   bx, by, sw, spIx, spJ, ls, PC["SaddleZ1"], bw, t, lb, pX, pY))
    out.append("  StorageTie steel %.2f x %.1f, %.1f long, props the top in x at z %.1f: %.0f N/mm (tie %.0f, library "
               "spine in x %.0f, head plate arm and bridge %.0f, -x joint %.0f, +x joint %.0f); nothing props it in y" % (
                   tieT, tieH, tieL, lp + q["BaseTop"], kPropX, kTie, kLibX, kHead, tjk["N"]["k"], tjk["P"]["k"]))
    out.append("  guide: %d MGN7H %.1f apart on MGN7, radial stiffness %.0f N/um each (HIWIN, Z0); pitch and yaw %.2e"
               " N.mm/rad," % (nb, sb, PC["BlkK"] / 1000, kBlk))
    out.append("  roll %.2e (moment stiffness models ASSUMED: HIWIN gives none); moving mass C %.0f g, D %.0f g"
               % (kRoll, wt["C"] / 9.81e-3, wt["D"] / 9.81e-3))
    # ADDED (#478): the pad's comb notches against the pad screws' heads and the web under the pad, and what they cost
    hd3 = LA["PadHeadWin"] / 2       # CHANGED (#497): the pad screws' low heads sit in the upper layer's windows
    w_ = PC["PadNotchW"] / 2
    for k in "CD":
        wv = Web(k)
        gS, gW = [], []
        for a_ in PC["PadNotchA"]:
            t_ = math.radians(a_)
            for s_ in FX["PadScrewS"]:
                s2 = min(s_, wv["sT"] - 4.0)
                al, lat = s2 * math.cos(t_), abs(s2 * math.sin(t_))
                dx_, dy_ = max(0.0, PC["PadNotchR0"] - al), max(0.0, lat - w_)
                gS.append(math.hypot(dx_, dy_) - hd3)
            # the web under the pad (|lateral| <= WebT/2 along the web's line): the notch's inner corner nearest it
            th_ = math.radians(min(abs(a_), 180.0 - abs(a_)))
            gW.append(PC["PadNotchR0"] * math.sin(th_) - w_ * math.cos(th_) - PC["WebT"] / 2)
        ok = min(gS) >= 2.0 and min(gW) >= 2.0
        bad[0] += 0 if ok else 1
        out.append("  pad %s comb notches (#478): 4 x %.1f wide at +-%.0f and +-%.0f deg from the web, r %.1f out through "
                   "the rim, corners r %.1f; the least web from a notch to a pad screw's head window (d %.2f) %.1f, "
                   "to the web under the pad %.1f (>= 2.0)  %s" % (
                       k, PC["PadNotchW"], PC["PadNotchA"][0], PC["PadNotchA"][1], PC["PadNotchR0"], PC["PadNotchCr"],
                       2 * hd3, min(gS), min(gW), "ok" if ok else "FAILED"))
    out.append("  pad comb notches (#478): %.0f mm^2 of the %.0f mm^2 disc (%.1f %%) and %.1f %% of the ring r %.0f..%.0f "
               "under the bottom cartridge; S1 spreads the stack over what is left (x %.3f); the side-edge strip is "
               "%.2f wide (the land between the notches %.2f, 30 ASSUMED before)" % (
                   notchA, math.pi * PC["PadR"] ** 2, 100 * notchA / (math.pi * PC["PadR"] ** 2), 100 * notchA / ringA,
                   PC["PadNotchR0"], PC["PadR"], padPA, beffSide, sideLand))
    for k in "CD":
        w = Web(k)
        out.append("  web %s: 6061 %.2f thick, inner depth %.1f (s %.1f..%.1f), neck %.1f deep (s %.1f..%.1f), root %.0f "
                   "deep to s %.1f" % (k, tw, w["Din"] - PC["PadT"], PC["WebFar"], w["sT"], w["Top2"] + w["Din"],
                                       w["sT"], w["sH"], PC["PlateH"], w["sEnd"]))
    out.append("  member                   | case | load                                     | deflection            | "
               "stress               | verdict")

    # ---- S1: every fill state of the coupled pair (C holds n, D 40 - n), every pad point
    worst = {}
    for n in range(1, Mat["NCart"] + 1):
        tt = (P["CPick"] - n * g["CartP"] - g["CPMin"]) / (g["CPMax"] - g["CPMin"])
        pads = Pads(g, "cart", tt)
        cnt = {"C": n, "D": Mat["NCart"] - n}
        for k in "CD":
            f = {kk: cnt[kk] * Mat["CartN"] + wt[kk] for kk in "CD"}
            loads = {kk: (f[kk], g["Col"][kk], CarA(kk, pads[kk])) for kk in "CD"}
            rot, my0, mx0, ry = Rot(loads, k)
            STR["TieS1"] = max(STR.get("TieS1", 0.0), abs(ry))     # ADDED (#458): the joints' S1 rows
            if k == "C":                # ADDED (#436): the spine's S1 base moments per fill state (spigot joint)
                STR.setdefault("CartS1Base", []).append((n, my0, mx0))
            sStack = cnt[k] * Mat["CartN"]
            for nm, pt, s, side in Pts(k):
                dRot = VertAt(k, rot[k], pt)
                dWeb = -f[k] * WebInt(k, 0.0, s, lambda ss: WebEI(k, ss))
                dPad = 0.0
                if side:
                    pr = sStack / (math.pi * PC["PadR"] ** 2) * padPA      # CHANGED (#478): on the lands only
                    dPad = -pr * PC["PadR"] ** 4 / (8 * Ea * PadT3() / 12)      # CHANGED (#497): two layers
                dd = dRot + dWeb + dPad
                if k not in worst or abs(dd) > abs(worst[k][0]):
                    worst[k] = (dd, n, nm, dRot, dWeb, dPad, f[k])
    crp, crpTxt = Creep(g)["cart"]
    for k in "CD":
        dd, n, nm, dRot, dWeb, dPad, fk = worst[k]
        Row("pad %s top (whole chain)" % k, "S1", "%.1f N stack+parts, C holds %d" % (fk, n), abs(dd) + crp, s1Max,
            None, 0, "worst point %s: spine, base and block %.4f, web %.4f, pad plate %.4f, creep %.4f" % (
                nm, dRot, dWeb, dPad, crp))
    out.append("      creep: " + crpTxt)
    # S1 stresses at the heaviest stack
    for k in "CD":
        w = Web(k)
        fk = Mat["NCart"] * Mat["CartN"] + wt[k]
        neck = w["Top2"] + w["Din"]
        sig = fk * w["sH"] / (tw * neck ** 2 / 6)
        Row("web %s neck" % k, "S1", "%.1f N at the column axis" % fk, None, 0, sig, aAl)

    # ---- S2: 110 N at the worst pad point, plus the full stack and the parts, the other column at S1
    f2 = {k: Mat["StallN"] + Mat["NCart"] * Mat["CartN"] + wt[k] for k in "CD"}
    for k in "CD":
        other = "D" if k == "C" else "C"
        w = Web(k)
        neck = w["Top2"] + w["Din"]
        zN = tw * neck ** 2 / 6
        jN = RectJ(neck, tw)
        pts = Pts(k)
        far, side = pts[0], pts[2]
        sB = f2[k] * (w["sH"] - far[2]) / zN
        Row("web %s neck" % k, "S2", "%.0f N at the pad's far edge" % f2[k], None, 0, sB, aAl)
        tq = f2[k] * PC["PadR"]
        sBs = f2[k] * w["sH"] / zN
        tau = tq * tw / jN
        # ADDED (#460, storage lead): the web's root, sliced from the model with the -x bar's relief channel: the
        # largest bending stress over the sliced length at S2 (the far edge's lever to each section), and the least
        # share of the section's stiffness the channel leaves
        secs = WebChannelSections(g, k)
        sR = max(f2[k] * (s_ - far[2]) * a_[2] / a_[1] for s_, a_, b_ in secs)
        sR0 = max(f2[k] * (s_ - far[2]) * b_[2] / b_[1] for s_, a_, b_ in secs)
        rz = min((a_[0] / b_[0], a_[1] / b_[1], s_) for s_, a_, b_ in secs)
        Row("web %s root (channel)" % k, "S2", "%.0f N at the pad's far edge" % f2[k], None, 0, sR, aAl,
            "sliced from the model every %.2f from s %.0f to the web's end: %.1f MPa without the -x pocket; the "
            "channel leaves %.0f %% of Iz and %.0f %% of In at s %.2f at the least (#460)" % (
                PC["WebChStep"], PC["WebChS0"], sR0, 100 * rz[0], 100 * rz[1], rz[2]))
        Row("web %s neck" % k, "S2", "%.0f N at the pad's side edge" % f2[k], None, 0,
            math.sqrt(sBs ** 2 + 3 * tau ** 2), aAl, "bending %.1f, torsion %.1f MPa (von Mises)" % (sBs, tau))
        beff = beffSide          # CHANGED (#478): 30 (ASSUMED), or the land between the notches if narrower
        Row("pad %s plate" % k, "S2", "%.0f N at the side edge" % f2[k], None, 0,
            f2[k] * PC["PadR"] * 6 * max(PC["PadLayerT"]) / (beff * PadT3()), aAl,      # CHANGED (#497): the thicker layer
            "cantilever strip %.2f wide (30 ASSUMED, at most the %.2f land between the comb notches, #478)" % (
                beff, sideLand))
        bxp, byp = q["BeltPt"][k]
        mxb, myb = f2[k] * abs(far[1][1] - byp), f2[k] * abs(far[1][0] - bxp)
        # the couple's forces on the outer blocks (radial from pitch, lateral from yaw), summed as one load against C0
        arm = max(zb) - min(zb)
        pb = (mxb + myb) / arm
        # ADDED (#481, teardown C13): the per-block pull-off and lateral force, S2 and (scaled to the S1 pad load) S1
        f1_ = Mat["NCart"] * Mat["CartN"] + wt[k]
        STR["CartRail" + k] = dict(radS2=mxb / arm, latS2=myb / arm, radS1=mxb / arm * f1_ / f2[k],
                                   latS1=myb / arm * f1_ / f2[k])
        fs = PC["BlkC0"] / pb
        ok = fs >= Mat["BlkSF"]
        bad[0] += 0 if ok else 1
        line = "%-24s | %-2s | %-40s | %-21s | %-20s | %s" % (
            "MGN7H blocks %s" % k, "S2", "MP %.2f, MY %.2f N.m -> %.0f N/block" % (mxb / 1000, myb / 1000, pb), "-",
            "static fs %.2f (>= %.1f)" % (fs, Mat["BlkSF"]), "ok" if ok else "FAIL")
        rows.append(line)
        out.append("  " + line)
        # CHANGED (#460): the block joint is checked below at the motor's peak stall (BlkScrewCheck)
        # spine, base and tie: the stalled column at its highest carriage, the other one at S1 (full)
        worstSp = None
        for tt in (0.0, 0.5, 1.0):
            pads = Pads(g, "cart", tt)
            loads = {k: (f2[k], far[1], CarA(k, pads[k])),
                     other: (Mat["NCart"] * Mat["CartN"] + wt[other], g["Col"][other], CarA(other, pads[other]))}
            rot, my0, mx0, ry = Rot(loads, k)
            STR["TieS2"] = max(STR.get("TieS2", 0.0), abs(ry))      # CHANGED (#458): every S2 state sizes the joints
            sSp = abs(my0) / spZx + abs(mx0) / spZy
            if worstSp is None or sSp > worstSp[0]:
                worstSp = (sSp, my0, mx0, ry, tt)
        sSp, my0, mx0, ry, tt = worstSp
        STR["CartBaseMx"] = max(STR.get("CartBaseMx", 0.0), abs(my0))
        STR["CartBaseMy"] = max(STR.get("CartBaseMy", 0.0), abs(mx0))
        STR["TieS2"] = max(STR.get("TieS2", 0.0), abs(ry))
        Row("spine at its base (%s)" % k, "S2", "%.0f N at %s's far edge, t %.1f" % (f2[k], k, tt), None, 0, sSp, aSt,
            "Mx %.2f, My %.2f N.m" % (my0 / 1000, mx0 / 1000))
        sBar = abs(my0) / 2 / barZs
        tauBar = abs(mx0) / 2 * t / barJs
        Row("base plate (%s)" % k, "S2", "the spine's base moments", None, 0, math.sqrt(sBar ** 2 + 3 * tauBar ** 2), aSt,
            "bending %.1f and torsion %.1f MPa, both through a belt slot (ligaments %.2f and %.2f)" % (
                sBar, tauBar, lig[0], lig[1]))
        Row("base posts (%s, 6061 since #497)" % k, "S2", "half the twisting moment each", None, 0,
            abs(mx0) / 2 / postZ, aAl)
        pcr = math.pi ** 2 * Es * (tieH * tieT ** 3 / 12) / tieL ** 2
        Row("StorageTie (%s)" % k, "S2", "prop force %.1f N (Euler %.0f N)" % (ry, pcr), None, 0, abs(ry) / tieA, aSt)
        # ADDED (#417): the head plate's bridge carries the prop force from the arm into the wide part. The force runs
        # along x on the tie's centre line; the bridge's section where it meets the wide part (width hb, lever hL from
        # the tie line) takes it in shear and in-plane bending. The arm's sections are wider at shorter levers
        Row("LibHeadPlate bridge (%s)" % k, "S2", "prop force %.1f N, lever %.1f" % (ry, hL), None, 0,
            abs(ry) * hL / (hT * hb ** 2 / 6) + abs(ry) / (hb * hT), LA["SAl"],
            "section %.1f x %.2f at y %.2f: in-plane bending plus shear, added" % (hb, hT, hw[3][1] - ST["WebLap"]))
        if abs(ry) * 3 > pcr:
            bad[0] += 1
            out.append("      FAIL: the tie's Euler load is under 3 x its force")
    # ADDED (#427, storage lead 2026-12-08): the MGN7H block screws (BlkScrewCheck). CHANGED (#460, storage lead
    # 2026-12-08): both columns, 4 x M2 per block. (1) S1 and S3: the joint does not open, the screw tension at the
    # lowest preload (printed: after creep; machined: as torqued); (2) S2: SF >= 1.5 on the screws' tension and on
    # strip in the block's thread; (3) S2: the joint's slip, reported (the plate bears on the block's top, no shear
    # check on the screws). S2 here is the motor's peak stall when it exceeds StallN (the driver's 0.5 A setting is
    # RMS, its phase peak P DriverPeakA), plus S1. The gate is the summed pull: the pitch and yaw couples' forces on a
    # block added as one pull at the rail's centre (as the guide row above); the split (the pitch force as the pull,
    # the yaw force times BlkLatH as a moment about the rail) is printed beside it
    bs0 = BlkScrewCheck(0.0)
    fPk = MotorStallN(g, P["DriverPeakA"])
    fJ = max(Mat["StallN"], fPk)
    out.append("  MGN7H block screws (#460): 4 x %s per block, both columns (x %.1f and %.1f, %.0f apart in z): x %.0f "
               "at -x (on the boss), x %.0f at +x, each on a steel clamp bar seated %.2f and %.2f into the plate's "
               "face, engaging %.2f of the block's %.1f thread (Le %.2f "
               "less the lead-in); %.2f N.m (ASSUMED): preload %.0f..%.0f N (K %.2f..%.2f); strip %.0f N in the block "
               "(yield %.0f ASSUMED), highest preload %.0f <= strip / %.1f = %.0f  %s" % (
                   PC["BlkScrew"], BlkColumns()[0], BlkColumns()[1], PC["BlkC"], PC["BlkScrewLN"], PC["BlkScrewL"],
                   PC["BlkClamp"]["SeatN"], PC["BlkClamp"]["Seat"], bs0["eng"], PC["BlkScrewDepth"], bs0["le"], PC["BlkScrewTorque"],
                   bs0["pre"][0], bs0["pre"][1], Mat["TorqueK"][0], Mat["TorqueK"][1], bs0["strip"], Mat["StYield"],
                   bs0["pre"][1], Mat["StripSF"], bs0["strip"] / Mat["StripSF"],
                   "ok" if bs0["pre"][1] <= bs0["strip"] / Mat["StripSF"] else "FAILED"))
    engMax = max(PC["BlkScrewL"] - (PC["PlateT"] - PC["BlkClamp"]["Seat"]),
                 PC["BlkScrewLN"] - (PC["PlateT"] + PC["PlateBoss"]["T"] - PC["BlkClamp"]["SeatN"]))
    # ADDED (#460, storage lead): neither length may make a working joint in the other's column: an M2 x 8 in a +x
    # hole must reach past the block thread's floor (it bottoms: a false torque and no clamp, its head about 1.7 over
    # its neighbours'; ASSEMBLY.md has the count and the look), an M2 x 6 in a -x hole must engage under one pitch past
    # the lead-in. The check proves a swap never holds, not that anyone sees it
    swapP = PC["BlkScrewLN"] - (PC["PlateT"] - PC["BlkClamp"]["Seat"])
    swapN = PC["BlkScrewL"] - (PC["PlateT"] + PC["PlateBoss"]["T"] - PC["BlkClamp"]["SeatN"])
    okSw = PC["BlkScrewLN"] != PC["BlkScrewL"] and swapP > PC["BlkScrewDepth"] and \
        swapN < Mat["LeadIn"][PC["BlkScrew"]] + float(FastData[PC["BlkScrew"]]["Pitch"])
    bad[0] += 0 if okSw else 1
    out.append("    a swap of the two lengths never makes a working joint: an M2 x %.0f in a +x hole would reach %.2f into "
               "the block's %.1f thread (bottoms: a false torque with no clamp, its head %.1f over its neighbours'); an "
               "M2 x %.0f in a -x hole would engage %.2f (under the lead-in and one pitch, %.1f: it does not hold); the "
               "BoM lists them as two lines  %s" % (
                   PC["BlkScrewLN"], swapP, PC["BlkScrewDepth"], swapP - PC["BlkScrewDepth"],
                   PC["BlkScrewL"], swapN,
                   Mat["LeadIn"][PC["BlkScrew"]] + float(FastData[PC["BlkScrew"]]["Pitch"]),
                   "ok" if okSw else "FAILED"))
    if bs0["pre"][1] > bs0["strip"] / Mat["StripSF"] or engMax > PC["BlkScrewDepth"] - 0.2:
        bad[0] += 1
        if engMax > PC["BlkScrewDepth"] - 0.2:
            out.append("      FAIL: the screw reaches within 0.2 of the block thread's floor")
    # ADDED (#427, storage lead): the clamp bar. The print's bearing under the bar at the highest preload of both screws
    # against the sustained limit; the bar's bending as a beam on the print's uniform reaction, loaded by the two screws
    # (the larger of the moment between them and over each end), against mild steel (Mat A36Yield / YieldSF)
    bc = PC["BlkClamp"]
    barW = bc["W"]
    hd = FastData[PC["BlkScrew"]]["Clear"]
    # CHANGED (#460 review): the notches (Edge long, hd wide, round-ended) take the holes' place
    aBar = barW * bc["L"] - 2 * (bc["Edge"] * hd + math.pi * hd ** 2 / 8)
    hd = bc["Edge"] + hd / 2       # the net section's loss at a notch
    aMs = Mat["A36Yield"] / Mat["YieldSF"]

    def BarStress(p):
        """The bar's bending at a screw load p each: a beam on the print's uniform reaction, the moment between the
        screws on the full section and over the ends at the notches on the net section (#427, #460 review)."""
        wq_ = 2 * p / bc["L"]
        ov = (bc["L"] - PC["BlkC"]) / 2
        mMid = abs(wq_ * (bc["L"] / 2) ** 2 / 2 - p * PC["BlkC"] / 2)
        mHole = wq_ * ov ** 2 / 2
        return max(mMid / (barW * bc["T"] ** 2 / 6), mHole / ((barW - hd) * bc["T"] ** 2 / 6))

    pHi = bs0["pre"][1]
    sBear = 2 * pHi / aBar
    sBar = BarStress(pHi)
    ok = sBear <= Mat["PrintBearing"][1] and sBar <= aMs
    bad[0] += 0 if ok else 1
    out.append("    clamp bars (15-86, one per screw column, two notches %.1f deep on one edge, %.3f mild steel, %.1f x %.1f, "
               "ASSUMED stock): the print under it %.1f mm^2, %.1f MPa at "
               "2 x %.0f N (<= %.0f sustained, PET-CF ASSUMED); the bar bends %.0f MPa (<= %.0f; net section at the "
               "holes)  %s" % (hd, bc["T"], barW, bc["L"], aBar, sBear, pHi, Mat["PrintBearing"][1], sBar, aMs,
                               "ok" if ok else "FAILED"))
    for k in "CD":
        bxp, byp = q["BeltPt"][k]
        far = Pts(k)[0]
        arm = max(zb) - min(zb)
        f1 = Mat["NCart"] * Mat["CartN"] + wt[k]
        dy_, dx_ = abs(far[1][1] - byp), abs(far[1][0] - bxp)
        cx, cy = g["Col"][k]
        th = q["Theta"][k]
        fe = (cx - PC["PadR"] * math.cos(th), cy - PC["PadR"] * math.sin(th))
        rpx, rpy = q["RailPt"][k]
        mr3 = Mat["HandN"] * math.hypot(fe[0] - rpx, fe[1] - rpy) / PC["BlkN"]
        crept = bs0["pre"][0] * (1 - Mat["PrintCreepLoss"])
        res = {}
        for case, f_, roll_ in (("S1", f1, 0.0), ("S3", Mat["HandN"], mr3), ("S2", fJ + f1, 0.0)):
            tSum = BlkScrewCheck(f_ * (dy_ + dx_) / arm, roll_)["t2"]
            tSplit = BlkScrewCheck(f_ * dy_ / arm, roll_ + f_ * dx_ / arm * PC["BlkLatH"])["t2"]
            res[case] = (f_, max(tSum, tSplit), tSum, tSplit)
        for case in ("S1", "S3"):
            f_, t_, tSum, tSplit = res[case]
            ok = t_ <= crept
            okM = t_ <= bs0["pre"][0]
            bad[0] += 0 if ok and okM else 1
            out.append("    carriage %s (1) %s: %.1f N at the pad%s -> %.1f N per screw (summed pull %.1f, split %.1f; "
                       "pivot on either edge, screws %.1f and %.1f from it); printed PET-CF (#409): the lowest preload "
                       "after creep %.0f N (%.0f %% lost, ASSUMED): %s; machined 6061 fallback, %.0f N: %s  %s" % (
                           k, case, f_, " and a roll of %.0f N.mm either way" % mr3 if case == "S3" else "", t_, tSum,
                           tSplit, bs0["lever"], bs0["leverX"], crept, 100 * Mat["PrintCreepLoss"],
                           "closed" if ok else "OPENS", bs0["pre"][0], "closed" if okM else "OPENS",
                           "ok" if ok and okM else "FAILED"))
        f_, t_, tSum, tSplit = res["S2"]
        sfT = Mat["BoltYield"] * PC["BlkScrewAs"] / tSum
        sfS = bs0["strip"] / tSum
        sB2 = BarStress(tSum)
        ok = sfT >= 1.5 and sfS >= 1.5 and 2 * tSum / aBar <= Mat["PrintBearing"][0] and sB2 <= aMs
        bad[0] += 0 if ok else 1
        out.append("    carriage %s (2) S2: max(StallN %.0f, the motor's stall at the driver's %.1f A peak %.0f) + S1 %.1f "
                   "= %.1f N at the pad's far edge -> %.0f N per screw by the summed pull (the split gives %.0f); tension "
                   "SF %.2f (8.8, As %.2f), strip SF %.2f (>= 1.5); the print between bar and block %.1f MPa (<= %.0f "
                   "short-term); the bar %.0f MPa (<= %.0f)  %s" % (
                       k, Mat["StallN"], P["DriverPeakA"], fPk, f1, f_, tSum, tSplit, sfT, PC["BlkScrewAs"], sfS,
                       2 * tSum / aBar, Mat["PrintBearing"][0], sB2, aMs, "ok" if ok else "FAILED"))
        lat = f_ * dx_ / arm
        fr = Mat["Mu"] * 4 * bs0["pre"][0]
        out.append("    carriage %s (3) S2: lateral force on a block %.0f N against friction %.0f N (Mu %.2f, four screws "
                   "at the lowest preload): %s" % (k, lat, fr, Mat["Mu"], "holds" if lat <= fr else
                                                   "SLIPS (reported: the screws then bear in their holes; re-teach "
                                                   "the pads after a stall)"))
    t2 = max(f2.values()) + PC["BeltPreload"] + LA["BeltTol"]
    STR["CartRunS2"] = t2          # ADDED (#439): the rack's load (TensionChecks)
    lev = PC["HeadX"][0] - (PC["IdX"][0] + PC["IdX"][1]) / 2
    Row("idler axles M5", "S2", "%.0f N belt over a 90 deg wrap, lever %.2f" % (t2, lev), None, 0,
        math.sqrt(2) * t2 * lev / (math.pi * 4.019 ** 3 / 32), aBo, "minor diameter 4.019 (ISO 724 d3)")
    # ADDED (v4, review): the bottom idler (20T on C's run at z 40). Its axle is an M5 cantilevered from the 6061 block;
    # the belt pulls it up (C's run) and along the strand toward the drive, which falls ph under the horizontal, so the
    # resultant is T sqrt(2 - 2 sin ph) and its upward part T (1 - sin ph). CHANGED (#430): the jack screw in the base
    # bar over the block takes the uplift; the block's two screws take the rest (Joints)
    ph = math.asin((g["BeltR0"] - PC["IdToothR"]) / (PC["BotIdlerY"] - PC["DriveY"]))
    fB = t2 * math.sqrt(2 - 2 * math.sin(ph))
    levB = PC["BotBlockX"][0] - (PC["IdX"][0] + PC["IdX"][1]) / 2
    lB = PC["BotBlockX"][1] - PC["BotBlockX"][0]
    STR["BotIdlerUp"] = t2 * (1 - math.sin(ph))
    STR["BotIdlerFy"] = t2 * math.cos(ph)       # ADDED (#430): toward the drive, for the block's joints
    Row("bottom idler axle M5", "S2", "%.0f N (wraps %.0f and %.0f deg), lever %.2f" % (
        fB, 90 + math.degrees(ph), 90 - math.degrees(ph), levB), None, 0,
        fB * levB / (math.pi * 4.019 ** 3 / 32), aBo, "minor diameter 4.019 (ISO 724 d3)")
    Row("bottom idler block bore", "S2", "the axle's moment over the %.2f thick block" % lB, None, 0,
        6 * fB * levB / (5.0 * lB ** 2) + fB / (5.0 * lB), aAl, "bearing on the M5 shank (6 M / d L^2 + F / d L)")
    # ADDED (v4, storage lead): the idlers' own bearings (two MR105ZZ each, C0r 168 N, NSK), static factor under S2
    for nm_, f_ in (("top idlers' bearings (2 x MR105ZZ each)", math.sqrt(2) * t2),
                    ("bottom idler's bearings (2 x MR105ZZ)", fB)):
        per_ = f_ / PC["IdBrgN"]
        fs_ = PC["IdBrgC0"] / per_
        ok_ = fs_ >= PC["IdBrgSF"] - 1e-9
        bad[0] += 0 if ok_ else 1
        line_ = "%-24s | %-2s | %-40s | %-21s | %-20s | %s" % (
            nm_[:24], "S2", "%.0f N on the idler, %.0f N per bearing" % (f_, per_), "-",
            "static fs %.2f (>= %.1f)" % (fs_, PC["IdBrgSF"]), "ok" if ok_ else "FAIL")
        rows.append(line_)
        out.append("  " + line_)
        out.append("      %s: ASSUMED NSK MR105ZZMC3 class, C0r %.0f N (the 3693N11 lists none; read the marking on "
                   "arrival); assumes the belt runs centred, so the two share the load (a belt "
                   "riding one flange loads one bearing more; the belt tension and tracking check at assembly protects "
                   "the margin)" % (nm_, PC["IdBrgC0"]))
    # CHANGED (#441): the 608 stands out of its carrier's cavity face by the lip (P SeatDepth608)
    lev2 = (PC["DriveTeethX"][0] + PC["DriveTeethX"][1]) / 2 - (
        q["HousingX1"] - (P["B608"][2] - P["SeatDepth608"]) - P["B608"][2] / 2)
    Row("drive shaft overhang", "S2", "%.0f N (both runs) at %.1f from the 608" % (2 * t2, lev2), None, 0,
        2 * t2 * lev2 / (math.pi * P["ShaftD"] ** 3 / 32), aSh)
    out.append("  belt clamp: the S2 run tension is %.0f N; the toothed rack in the plate's groove carries it (#439, "
               "checked under Belt tension and clamps)" % t2)

    # ---- S3: 20 N in any direction at the free ends
    fh = Mat["HandN"]
    for k in "CD":
        w = Web(k)
        pts = Pts(k)
        cx, cy = g["Col"][k]
        th = q["Theta"][k]
        u, nrm = (math.cos(th), math.sin(th)), (-math.sin(th), math.cos(th))
        p0, p1 = PadRange(g, k)
        padTop = p1                                   # the highest pad: the longest spine lever
        a = CarA(k, padTop)
        # vertical at the far and the side edge
        for idx in (0, 2):
            nm, pt, s, side = pts[idx]
            rot, my0, mx0, ry = Rot({k: (fh, pt, a)}, k)
            dd = VertAt(k, rot[k], pt) - fh * WebInt(k, s, s, lambda ss: WebEI(k, ss))
            note = ""
            if side:
                beff = beffSide      # CHANGED (#478): as S2's strip
                dPl = fh * PC["PadR"] ** 3 / (3 * Ea * beff * PadT3() / 12)      # CHANGED (#497): two layers
                dTw = WebTwist(k, 0.0, fh * PC["PadR"]) * PC["PadR"]
                dd = dd - dPl - dTw
                note = "pad strip %.4f, web twist %.4f" % (dPl, dTw)
            sig = fh * (w["sH"] - s) / (tw * (w["Top2"] + w["Din"]) ** 2 / 6)
            Row("pad %s %s" % (k, nm), "S3", "20 N vertical, pad at its top", dd, s3Max, sig, aAl, note)
            STR["S3Vert" + k] = max(STR.get("S3Vert" + k, 0.0), abs(dd))     # ADDED (#439)
        # horizontal, tangential (across the web) at the far edge
        nm, pt, s, side = pts[0]
        ft = (fh * nrm[0], fh * nrm[1])
        dLat = fh * WebInt(k, s, s, lambda ss: Ea * WebDepth(w, ss) * tw ** 3 / 12)
        dTw = WebTwist(k, s, fh * (w["Din"] - PC["PadT"]) / 2) * (w["Din"] - PC["PadT"]) / 2
        rpx, rpy = q["RailPt"][k]
        mz = (pt[0] - rpx) * ft[1] - (pt[1] - rpy) * ft[0]
        dRoll = abs(mz) / kRoll * abs(mz) / fh
        spx = (q["SpineX"][0] + q["SpineX"][1]) / 2
        mzs = (pt[0] - spx) * ft[1] - (pt[1] - q["yL"]) * ft[0]
        # CHANGED (v3, review): the spine's walls have no cable hole (only the PE rivet nut's 4.2 mm hole), so the
        # closed section (Bredt) holds up to the idler head's slot. CHANGED (#430): above SpineSlotZ0 the slot opens the
        # +x wall (the tongue is not bonded to it), so that length twists as an open section (sum b t^3 / 3 of the walls
        # left). With the pad at its top the upper block reaches into it; half the torque (one block of two) is taken to
        # enter at that block's centre, so the open length it crosses is counted at the open J
        zUp = q["BaseTop"] + a + (PC["BlkL"] + PC["BlkGap"]) / 2
        lOpen = max(0.0, zUp - PC["SpineSlotZ0"])
        jOpen = (spPm - 2 * PC["SpineSlotHalfY"]) * sw ** 3 / 3.0
        dTorO = 0.5 * abs(mzs) * lOpen * (1.0 / (Gs * jOpen) - 1.0 / (Gs * spJ)) * abs(mzs) / fh
        dTor = abs(mzs) * a / (Gs * spJ) * abs(mzs) / fh + dTorO
        d = ClampDrop(k)
        syy, vyy, _, _ = SpineSolve([(a, ft[1] * d)], [(a, ft[1])], Es * spIx, ls, lp, cbx, 0.0)
        sxx, vxx, _, _ = SpineSolve([(a, ft[0] * d)], [(a, ft[0])], Es * spIy, ls, lp, cby, kPropX)
        dBend = abs((vxx(a) + sxx(a) * d) * nrm[0] + (vyy(a) + syy(a) * d) * nrm[1])
        # ADDED (#460, storage lead): the -x bar's relief channel through the web's root, from the model's sections
        secs = WebChannelSections(g, k)
        dCh = sum(fh * (s_ - s) ** 2 / Ea * (1.0 / a_[0] - 1.0 / b_[0]) * PC["WebChStep"] for s_, a_, b_ in secs)
        dd = dLat + dTw + dRoll + dTor + dBend + dCh
        sig = fh * (w["sH"] - s) / ((w["Top2"] + w["Din"]) * tw ** 2 / 6)
        Row("pad %s far edge" % k, "S3", "20 N across the web, pad at its top", dd, s3Max, sig, aAl,
            "web bending %.4f, web twist %.4f, block roll %.4f, spine twist %.4f (%.4f of it over %.1f of the head's "
            "slot, open J %.0f), spine bending %.4f, the -x bar's relief channel in the web's root %.4f (#460)" % (
                dLat, dTw, dRoll, dTor, dTorO, lOpen, jOpen, dBend, dCh))
        # horizontal, along the web
        syy, vyy, _, _ = SpineSolve([(a, fh * u[1] * d)], [(a, fh * u[1])], Es * spIx, ls, lp, cbx, 0.0)
        sxx, vxx, _, _ = SpineSolve([(a, fh * u[0] * d)], [(a, fh * u[0])], Es * spIy, ls, lp, cby, kPropX)
        dBend = abs((vxx(a) + sxx(a) * d) * u[0] + (vyy(a) + syy(a) * d) * u[1])
        dPitch = fh * d / kBlk * d
        Row("pad %s far edge" % k, "S3", "20 N along the web, pad at its top", dBend + dPitch, s3Max, None, 0,
            "spine bending %.4f, block pitch %.4f" % (dBend, dPitch))
    # spine top (idler head corner)
    hz = PC["HeadZ1"] - q["BaseTop"]
    syy, vyy, myb, ryy = SpineSolve([], [(hz, fh)], Es * spIx, ls, lp, cbx, 0.0)
    Row("idler head corner", "S3", "20 N in y (the spine alone)", vyy(hz), s3Max, abs(myb) / spZx, aSt)
    STR["CartTopY"] = abs(SpineSolve([], [(lp, fh)], Es * spIx, ls, lp, cbx, 0.0)[1](lp))
    sxx, vxx, mxb, rxx = SpineSolve([], [(hz, fh)], Es * spIy, ls, lp, cby, kPropX)
    STR["TieS3"] = abs(rxx)          # ADDED (#458): the joints' S3 rows
    Row("idler head corner", "S3", "20 N in x (StorageTie)", vxx(hz), s3Max, abs(mxb) / spZy, aSt,
        "tie force %.1f N; free, without the tie: %.4f" % (
            rxx, SpineSolve([], [(hz, fh)], Es * spIy, ls, lp, cby, 0.0)[1](hz)))
    ovL = q["SpineY"][0] - PC["HeadY"][0]
    hI = (PC["HeadX"][1] - PC["HeadX"][0]) * (PC["HeadZ1"] - PC["SpineTop"]) ** 3 / 12
    Row("idler head overhang", "S3", "20 N down at its -y corner, %.1f out" % ovL, fh * ovL ** 3 / (3 * Ea * hI),
        s3Max, fh * ovL / (hI / ((PC["HeadZ1"] - PC["SpineTop"]) / 2)), aAl)
    STR["TieMidY"] = fh * tieL ** 3 / (48 * Es * tieH * tieT ** 3 / 12)
    Row("StorageTie mid-span", "S3", "20 N in y (across its %.2f)" % tieT,
        fh * tieL ** 3 / (48 * Es * tieH * tieT ** 3 / 12), s3Max, fh * tieL / 4 / (tieH * tieT ** 2 / 6), aSt,
        "simply supported, %.1f span" % tieL)
    Row("StorageTie mid-span", "S3", "20 N in z", fh * tieL ** 3 / (48 * Es * tieT * tieH ** 3 / 12), s3Max,
        fh * tieL / 4 / (tieT * tieH ** 2 / 6), aSt)
    Row("carriage plate corner", "S3", "20 N at its +x corner", None, 0, None, 0,
        "the plate is screwed to its block over the block's whole width (x %.1f..%.1f): no free end"
        % (PC["RailX"] - PC["BlkW"] / 2, PC["RailX"] + PC["BlkW"] / 2))

    # ---- rules
    out.append("  rules (v2 brief):")
    out.append("    printed load-carrying walls >= 4 mm: no printed part of this tower carries load (the drive pulley's"
               " two 1.5 mm printed")
    out.append("      flanges only guide the belt's edges); ok")
    out.append("    printed members over 6 x their smallest section: none; ok")
    out.append("    guides: two MGN7 rails screwed to the spine and saddle along their whole %.1f length (M2 at pitch "
               "15); no rods; ok" % ls)
    out.append("    anchored and braced: the base posts stand on the cartridge sole (#442); the spine's top is "
               "braced in x by the StorageTie")
    out.append("      to the library tower (prop %.0f N/mm); in y the tube stands alone and passes S3 (above); ok" % kPropX)
    out.append("  structural checks: %d failed" % bad[0])
    out.append("")
    return out, rows, bad[0]


# ---------------------------------------------------------------------------------------------------- BoM
# ADDED (#376): the towers' bill of materials, CAD/15_storage_towers/15-10_Belt_elevator_v04_bom.csv, written from the
# same snapshot the checks run on, so it cannot drift from the CAD (it is written even when a check fails, as the other
# outputs are: read the check report first). Every solid of the snapshot is counted:
#   - a made part (role printed, steel or cut) by its PartFiles row; the row's count token (Npcs) must equal the number
#     of solids in the model, and its material and process come from the row's name;
#   - a bought part or a belt by BomBoughtMatch; a solid that no pattern claims stops the run.
# Joints() records each joint it checks as (label, size) in JointLabels. Every label needs a row in BomFasteners() whose
# kinds include that size; a joint's fastener count is in its label's text, so a changed count changes the label and
# trips the check. Parts the model does not draw (fasteners, cable ties, the electrics of the storage interface) are
# listed from the values that set them, read from stowage_interface.py (SI) and the dicts above where they exist; the
# few counts with no value anywhere (the steel angles, the PE screws and rivet nuts) are typed in BomFasteners() from
# the comments that state them.
# Status: CHOSEN (the source names the part, or the size of a standard part, and v4 fixes it), ASSUMED (the source gives a
# size or a stand-in but no part is chosen), OPEN (no part is chosen at all). "Decide in" names the issue or ADR that
# settles an ASSUMED or OPEN line, or a TBD process (#326). No prices: none are read from vendor pages here.
JointLabels = []          # filled by Joints()
BomFile = ModelStem + "_bom.csv"
BomCols = ("Line", "Group", "Part", "Library", "Cartridge", "Cables", "Qty", "Unit", "Size or length", "Material",
           "Process", "Vendor", "Part number", "Status", "Decide in", "Notes")
BeltClampAllow = 60.0     # mm of belt per clamp: two ends of about 30 mm each held in it and trimmed (ASSUMED, #376)
CableSlack = 1.15         # strip-side cable length over its CablePaths polyline, for bends and service loops (ASSUMED)
BeamBoxSide = 500.0       # ADDED (#387): a beam cable's length inside the box, UL's grommet to P-UL (ASSUMED)
# CHANGED (#410, owner 2026-12-07: "move Phidgets to McMaster", then "make the switch to unhardened"): was McMaster
# 4143N18, 303 stainless rotary shaft, 8 mm -0.005/0 (precision ground, Rockwell B83), 200 mm, so the wheels' 2 mm
# roll-pin cross holes drill with an HSS bit (was Phidgets TRM4000_0, 0.5 m)
# REMOVED (#501): ShaftStockL: the shafts are bought to length, still unhardened (ShaftMisumi)

# bought solids: (name pattern, BomBought key); the first match wins
BomBoughtMatch = [
    (r"^(Lib|Cart)Motor17HS08$", "Motor"), (r"^(Lib|Cart)Worm$", "Worm"), (r"^(Lib|Cart)Wheel$", "Wheel"),
    (r"^(Lib|Cart)WormShaft$", "WormShaft"), (r"^(Lib|Cart)Coupler$", "Coupler"), (r"^(Lib|Cart)RollPin$", "RollPin"),
    (r"^(Lib|Cart)Bearing626", "B626"), (r"^(Lib|Cart)Bearing608", "F608"), (r"^Shaft608", "B608"), (r"^Idler625_", "B625"),
    (r"^(Lib|Cart)CommonShaft$", "Shaft8"), (r"^PulleyDrive", "Pulley30T"), (r"^CollarDrive", "Collar8"),
    (r"^PulleyIdlerAB$", "Idler20TLib"), (r"^IdlerShaftAB$", "Shaft5"), (r"^IdlerPulleyCD", "Idler20TCart"),
    (r"^IdlerAxleCD", "AxleM5"), (r"^IdlerNutCD", "NutM5Thin"), (r"^SpacerHeadCD", "SpacerM4"),
    (r"^JackScrewCD$", "SetScrewM4"), (r"^IdlerShimCD", "ShimM5"), (r"^SleeveBlockCD", "SleeveM4"),
    (r"^Rail[AB]$", "RailMGN12"), (r"^Block[AB]\d$", "BlockMGN12H"), (r"^Rail[CD]$", "RailMGN7"),
    (r"^Block[CD]\d$", "BlockMGN7H"), (r"^PeLug", "PeLug"), 
    (r"^SeatSwitch[CD]$", "SeatSwitch"),     # ADDED (#475)
    (r"^JunctionBoard_", "JunctionBoard"), (r"^JunctionPlugEl_", "PigtailAdapter"),     # ADDED (#502)
    (r"^JunctionPlugLink_", "BoardLink"),
    (r"^Bar[LM]$", "Bar2020"), (r"^SpacerJ\d", "SpacerStrap"),       # ADDED (#442)
    (r"^BarBracket", "Bracket2020"),     # ADDED (#498, CS6a.3)
    (r"^Cage(Rod|Key)[AB]_", "CageRod"), (r"^CageThumb[AB]$", "CageThumb"),      # ADDED (#482)
]
# BomBought: group, part, unit, length ("cut": the solids' lengths are the size), material, process, vendor, part
# number, status, decide in, notes. Sources are the P, LA and PC comments named in each note.
BomBought = {
    "Motor": ("Drive", "Stepper motor, NEMA 17 pancake, 1.0 A", "pcs", False, "-", "bought", "StepperOnline",
              "17HS08-1004S", "CHOSEN", "-",
              "42 x 42 x 21.5 body, 5 mm shaft 20 long (listing read 2026-11-28; the model draws 42.3); U and I drivers "
              "at 0.5 A (P)"),
    "Worm": ("Drive", "Worm, steel, 16 mm pitch diameter, 6 mm bore", "pcs", False, "steel", "bought", "McMaster-Carr",
             "57545K633", "CHOSEN", "-", "OD 18, length 32 (P); runs dry against the nylon wheel"),
    "Wheel": ("Drive", "Worm wheel, nylon, 50:1 with the worm, 8 mm bore", "pcs", False, "nylon", "bought",
              "McMaster-Carr", "4037N133", "CHOSEN", "-",
              "= KHK PG1-50R1, mounting distance 33 (P); OD 53, hub 30 x 10 faced to 8 (#441), pinned to the shaft with a 2 mm roll "
              "pin; one spare under Spares (owner, 2026-12-07)"),
    # CHANGED (#501): bought to length with the set-screw flats (ShaftMisumi; the part numbers come from the model)
    "WormShaft": ("Drive", "Worm shaft, 6 mm 304 stainless rotary shaft, to length, two set-screw flats", "pcs", "length",
                  "304 stainless", "bought, to length", "Misumi", "SSFR6 (see notes)", "CHOSEN", "#501",
                  "6 mm g6, not hardened (the owner's 2026-12-07 rule); through the worm, both 626 and half the "
                  "coupler (P WormBore); flats under the worm's set screw and the coupler hub's"),
    "Coupler": ("Drive", "Shaft coupler, 5 mm to 6 mm, 14 x 20", "pcs", False, "-", "bought", "-", "-", "ASSUMED",
                "#282", "size ASSUMED in P (CouplerD, CouplerL); motor 5 mm to worm shaft 6 mm"),
    "RollPin": ("Drive", "Slotted spring pin, spring steel, 2 x 30 (ISO 8752), wheel hub to common shaft", "pcs",
                "length", "spring steel", "bought", "McMaster-Carr", "91611A114", "CHOSEN", "#441",
                "'Double Shear Breaking Strength 600 lbf' (McMaster, read 2026-12-08): 10.7 N.m through the 8 mm "
                "shaft against S2's 1.27; pack of 100, $16.47; replaces 91610A212 (not rated); co-drilled 2.0 through "
                "hub and shaft in a jig (docs/storage/ASSEMBLY.md); order when the freeze lifts"),
    "B626": ("Drive", "Ball bearing 626, 6 x 19 x 6", "pcs", False, "steel", "bought", "-", "626", "CHOSEN", "-",
             "worm shaft, in the housing's left wall and rib (P B626); standard size, no brand named"),
    "B608": ("Drive", "Ball bearing 608, 8 x 22 x 7", "pcs", False, "steel", "bought", "-", "608", "CHOSEN", "-",
             "the library shaft plate 15-113, the floating bearing in its 22 H7 seat, reamed from the CNC part's 21.75 pilot (P B608, #496); standard "
             "size, no brand named"),
    # ADDED (#481, teardown C9): the carriers' flanged bearings
    "F608": ("Drive", "Flanged ball bearing F608-2Z, 8 x 22 x 7, flange 25 x 1.5", "pcs", False, "steel", "bought",
             "McMaster-Carr", "57155K629", "CHOSEN", "#481",
             "common shafts: two per stage in the 6061 carriers 15-31, the flange on the carrier's cavity face, so each "
             "takes the thrust toward its own side (P F608Flange; McMaster drawing read 2026-12-09: width 7.00 over the "
             "flange, flange 25 x 1.5, ABEC 3, shielded)"),
    "B625": ("Drive", "Ball bearing 625-2Z, 5 x 16 x 5", "pcs", False, "steel", "bought", "SKF", "625-2Z", "CHOSEN",
             "-", "library top idler shaft, one per 6061 cheek; C0 0.38 kN (SKF table read through RS Components, "
             "2026-11-28, LA Brg625)"),
    "Shaft8": ("Drive", "Common shaft, 8 mm 304 stainless rotary shaft, to length, a set-screw flat", "pcs", "length",
               "304 stainless", "bought, to length", "Misumi", "SSFR8 (see notes)", "CHOSEN", "#501", None),
    "Pulley30T": ("Drive", "GT2 30T drive pulley, 8 mm bore, set screws", "pcs", False, "-", "bought", "-", "-",
                  "ASSUMED", "#282",
                  "part not chosen (P PulleyTeeth): toothed width 11 as v3's Phidgets TRM4105_0, hub 16 x 5 ASSUMED"),
    "Collar8": ("Drive", "Shaft collar, 8 mm, set screw", "pcs", False, "steel", "bought", "-", "-", "ASSUMED", "#282",
                "16 OD x 8 ASSUMED, not read (P CollarOD); library drive shaft, past the pillow block"),
    "Idler20TLib": ("Drive", "GT2 20T pulley, 5 mm bore, flanged, set screws", "pcs", False, "-", "bought", "-", "-",
                    "ASSUMED", "#282", "library top turn, set-screwed to its 5 mm shaft; a common GT2 20T, not read "
                    "(LA IdPul: toothed width 7, flange r 8, hub r 6.5 x 6.5); flange OD 16.0 or less: measure on "
                    "receipt, reject over 16.0 (the yoke's top clearance to the head plate rests on it, #439; Adafruit "
                    "1251 states a 16 mm outer edge diameter, no longer stocked)"),
    "Shaft5": ("Drive", "Idler shaft, 5 mm steel", "cut piece", "cut", "steel", "bought, cut to length", "-", "-",
               "ASSUMED", "#282", "library top idler, in two SKF 625-2Z (LA); no part named"),
    # CHANGED (#430, owner 2026-12-07): McMaster 3693N11 (was the Ooznest idler)
    "Idler20TCart": ("Drive", "GT2 20T toothed idler, 5 mm bore, 6 mm belt, two bearings", "pcs", False, "aluminum",
                     "bought", "McMaster-Carr", "3693N11", "CHOSEN", "-",
                     "width 10, 7 between the flanges, flange OD 15 (drawing read 2026-12-07); bearings not listed: "
                     "the check needs C0r >= 168 N each (two MR105ZZ class, PC IdBrgC0), read the marking on arrival; "
                     "two top idlers and the bottom idler"),
    "AxleM5": ("Drive", "Idler axle, M5", "pcs", "length", "steel", "bought", "-", "-", "ASSUMED", "#282",
               "cartridge idlers, cantilevered from the idler head and the bottom idler block; an M5 screw or a 5 mm axle "
               "threaded at its free end, not chosen"),
    "NutM5Thin": ("Drive", "Thin nut, M5", "pcs", False, "steel", "bought", "-", "-", "ASSUMED", "#282",
                  "on the free end of each cartridge idler axle (PC AxleNutX)"),
    # ADDED (#430): the bottom idler's jack screw (#439, cartridge side)
    "SetScrewM4": ("Drive", "Set screw, M4 x 8, cup point, nylon patch", "pcs", False, "steel", "bought", "-", "-", "ASSUMED", "#430",
                   "the cartridge belt's tensioner: tapped in the base bar, holds the bottom idler block down against "
                   "the belt; the nylon patch holds it without thread locker (PC JackXY, TensionTravel)"),
    "ShimM5": ("Drive", "Shim washer, 5 x 7 x 0.5", "pcs", False, "steel", "bought", "-", "-", "ASSUMED", "#430",
               "two per cartridge idler, on its inner races (OD under the inner race, read on the 3693N11 on arrival): "
               "one at its plate, one under its nut (PC ShimT)"),
    "SleeveM4": ("Structure", "Sleeve, steel, 5 OD x 4.2 ID, cut to 3.3", "pcs", False, "steel", "bought, cut to length",
                 "-", "-", "ASSUMED", "#430",
                 "two, on the bottom idler block's guide screws in the angle's slot: 0.125 longer than the leg, so "
                 "the block slides with the screws tight (PC SleeveR, SleeveFloat)"),
    # ADDED (#430): the idler head's spacers across the spine's bore
    "SpacerM4": ("Structure", "Round spacer, aluminum, 7 OD, for M4, cut to 11.0", "pcs", False, "aluminum",
                 "bought, cut to length", "-", "-", "ASSUMED", "#430",
                 "two in the cartridge spine's bore, between the idler head's tongue and the -x wall (PC SpacerR)"),
    "RailMGN12": ("Guides", "Linear rail, MGN12, cut to length", "cut piece", "cut", "steel", "bought, cut to length",
                  "HIWIN", "-", "CHOSEN", "-",
                  "the rail of the MGN12H blocks, on the library spine tube's y faces; its section (12 x 8) and hole "
                  "pitch are ASSUMED from memory of the HIWIN table, not read (LA): read them and the order code in "
                  "HIWIN G99TE24-2410 before ordering; buy each rail with its two blocks as one set"),
    "BlockMGN12H": ("Guides", "Linear block, MGN12H", "pcs", False, "steel", "bought", "HIWIN", "MGN12H", "CHOSEN", "-",
                    "two per library carriage; C0 5.88 kN, MR 38.22 N.m (HIWIN G99TE24-2410 p. 88, read 2026-11-28); "
                    "preload Z0"),
    "RailMGN7": ("Guides", "Linear rail, MGN7, cut to length", "cut piece", "cut", "steel", "bought, cut to length",
                 "HIWIN", "-", "CHOSEN", "-",
                 "the rail of the MGN7H blocks, on the cartridge spine's y faces, WR 7 x HR 4.8, M2 at pitch 15 (PC, "
                 "HIWIN G99TE24-2410 p. 88); order code not read; buy each rail with its two blocks as one set"),
    "BlockMGN7H": ("Guides", "Linear block, MGN7H", "pcs", False, "steel", "bought", "HIWIN", "MGN7H", "CHOSEN", "-",
                   "two per cartridge carriage; C0 1.96 kN, MR 7.64 N.m (HIWIN G99TE24-2410 p. 88, read 2026-11-28); "
                   "preload Z0"),
    "PeLug": ("Cable hardware", "Ring lug, M5, for a PE home-run lead", "pcs", False, "copper", "bought", "-", "-",
              "ASSUMED", "#282", "one per PE point (SI.PeRule, ADR-0009): library spine, StorageTie, cartridge spine; "
              "OD 9.5 on the spines, 8 on the StorageTie (PC PeLugR, ST PeR), ASSUMED"),
    # ADDED (#442): the bars and the straps' spacers
    # ADDED (#475): the magazine seat switches
    "SeatSwitch": ("Cable hardware", "Snap-action switch, pin plunger, SPDT, solder terminals, 30 VDC 0.1 A micro "
                   "load", "pcs", False, "-", "bought", "Digi-Key", "Omron D2F-01F-D3", "CHOSEN", "#475",
                   "one under each magazine seat's floor, pressed by the tube's bottom edge (OF max 0.74 N, PT max 0.5, "
                   "OT min 0.25, OP 5.5 +-0.3: Omron D2F datasheet), shimmed to operate in the last 0.2 of a seat; wired "
                   "C to NO (closed = seated) by #476"),
    # ADDED (#502): L-J's boards and the plugs in their used jacks (SI.BeamPigtail, SI.JunctionBoards)
    "JunctionBoard": ("Cable hardware", "Junction board, two JST PH 3-pin jacks and a 3-pole screw block, 4.7 k "
                      "pull-up (L-J)", "pcs", False, "-", "bought",
                      "Adafruit (Digi-Key %s)" % SI.BeamPigtail["Board"]["DigiKey"], SI.BeamPigtail["Board"]["PartNumber"],
                      "CHOSEN", "control box lead, 2026-12-09 (#502)",
                      SI.BeamPigtail["Board"]["Note"] + "; in tray 15-138 (SI.LibJunction); the screw block's wire range "
                      "is OWED (fallback: WAGO 221-413 and a 4046)"),
    "PigtailAdapter": ("Cable hardware", "Pigtail adapter, 0.1 in female sockets to JST PH 3-pin plug, 200 mm", "pcs",
                       False, "-", "bought", "Adafruit (Digi-Key %s)" % SI.BeamPigtail["Adapter"]["DigiKey"],
                       SI.BeamPigtail["Adapter"]["PartNumber"], "CHOSEN", "#502",
                       "one per library-tower element, its plug in the element's jack at L-J (SI.JunctionBoards); " +
                       SI.BeamPigtail["Adapter"]["Note"]),
    "BoardLink": ("Cable hardware", "Board link, JST PH 3-pin plug to tinned leads, 200 mm", "pcs", False, "-",
                  "bought", "Adafruit (Digi-Key %s)" % SI.BeamPigtail["Link"]["DigiKey"],
                  SI.BeamPigtail["Link"]["PartNumber"], "CHOSEN", "#502",
                  "E1 to E2 and E2 to E3: on a 4336 from one board's north jack (its own line), the three leads in the "
                  "next board's screw block, one per screw; " + SI.BeamPigtail["Link"]["Note"]),
    # ADDED (#498, CS6a.3): the bars' end brackets, in place of the cut and drilled angles 15-67
    "Bracket2020": ("Structure", "Corner bracket, cast, 2020 series, 17 x 20 mm", "pcs", False, "aluminum", "bought",
                    "on hand (the control box frame's kit)", "Amazon B0FK9W8KGW", "CHOSEN", "#498",
                    "two at each bar's ends, a leg on the member's inner-face slot and one on the bar's side slot, an M5 "
                    "and a T-nut in each leg (the kit's); from the box kit's spares (docs/wiring/bom_frame.csv: 38 after "
                    "the box and the operator panel, 2 to the tip cap); leg 3.5 and hole 10 from the corner ASSUMED "
                    "(SI.EndBracket), measure the first"),
    # CHANGED (#501): bought cut to length from Misumi, ordered once the gap at each bar is read (M2)
    "Bar2020": ("Structure", "Aluminum extrusion 2020, 6 mm slot, to length", "cut piece", "cut", "aluminum",
                "bought, to length", "Misumi", "HFS5-2020-<L>", "ASSUMED", "#442, #501",
                "two bars between the gantry's lower members' inner faces, L = MemberGap - 2 (SI.StorageBars), ordered "
                "to length once the gap at each bar is read (M2, owed); $7.59 each at 460 (read 2026-12-09)"),
    # CHANGED (#501): a stock 14 mm spacer, bought finished (SI.SpacerL, SpacerOD)
    "SpacerStrap": ("Structure", "Round spacer, aluminum, 10 mm OD x %.0f, for M5" % SI.SpacerL, "pcs", False,
                    "aluminum", "bought", "McMaster-Carr", "94669A085", "CHOSEN", "#442, #501",
                    "one per strap sole screw, between the sole's top and the strap (SI.SpacerOD, SpacerL), uncut: "
                    "14 +-0.13, ID 5.3, $2.64 (read 2026-12-09); the strap's bar end takes shim stock to stay level "
                    "(SI.StrapShimNom)"),
}
# ADDED (#482): the cages' rods and thumb screws (prices read 2026-12-09 on mcmaster.com and us.misumi-ec.com)
# CHANGED (#501, coordinator ruling: non-magnetic, bought to length): Misumi PSSFG6-240, read 2026-12-09
BomBought["CageRod"] = (
    "Library cages", "Cage rod, 6 mm 304 stainless, hard chrome, 240 long, ends chamfered", "pcs", "length",
    "304 stainless, hard chrome", "bought, to length", "Misumi", "PSSFG6-240", "CHOSEN", "#482, #501",
    "16 rods of 240 (6 guide and 2 key rods a cage, CG RodZ) and one spare, 17 in all: $18.84 each at 10-19, ships "
    "Dec 11 (read 2026-12-09); 6 mm f8 (-0.010/-0.028), not hardened and non-magnetic (austenitic 304, the masks carry "
    "magnets), epoxied in the printed rings' 6.2 holes. Was McMaster 1274T45 303 bar cut to 240 in house ($95.22)")
BomBought["CageThumb"] = (
    "Library cages", "Knurled-head thumb screw, flared collar, M3 x 16, head 7.5 x 3 on a 6 x 3.5 collar",
    "pcs", False, "18-8 stainless", "bought", "McMaster-Carr", "99607A273", "CHOSEN", "#482, #494",
    "CHANGED (#494, owner 2026-12-09): a generic lock, McMaster 99607A273 (M3 x 16 under the collar, in stock, $8.09 "
    "each, read 2026-12-09), used uncut on the socket's 2.0 boss: no stocked knurled M3 x 14 was found, and DIN 464's "
    "12 knurl (92558A340) fails the cage's LiftGap; was 92545A123 (M3 x 13, 5 to 7 weeks), and before that M3 x 14 "
    "(#482 review) and M3 x 9: one per cage, the lock, through the fin socket's boss and -x wall, the base ring's peg "
    "and into the +x wall (double shear), its tip about 3.6 to 4.1 off the fin with about 3.0 to 3.5 of thread there; "
    "the first fit forms the thread in the printed pilots (pliers on the collar for that fit only), finger tight after "
    "(CG Lock)")
BomBoughtOrder = list(BomBought)
BomMadeVendor = {"LibSpineFin": "SendCutSend", "LibBasePlate": "SendCutSend", "LibCarriagePlateA": "SendCutSend",
                 "LibCarriagePlateB": "SendCutSend"}    # LA FinT, BaseT and PlateT name SendCutSend
# ADDED (#410): every part whose file name says laser is cut by SendCutSend at one of its stock thicknesses
BomMadeVendor.update({k: "SendCutSend" for k, v in PartFiles.items() if v.endswith("_laser")})
# REMOVED (#501): BomMadeVendor["RailStopLib"] (15-17, cut by hand from bar): the stops are ledges of 15-11
# (#440, #427: the root blocks were cut by hand from McMaster bar; SendCutSend CNC since #500, by the _machined rule)
BomMadeVendor["TieBracketN"] = "McMaster-Carr"     # ADDED (#458): sawn and drilled by hand from 6061 bar
BomMadeVendor["TieBracketP"] = "SendCutSend (CNC)"  # ADDED (#458): machined (the owner picks SendCutSend CNC)
# ADDED (#473; owner 2026-12-08, #472: every machined tower part SendCutSend CNC): its taps are SendCutSend's roll taps
BomMadeVendor.update({k: "SendCutSend (CNC)" for k, v in PartFiles.items() if v.endswith("_machined")})
BomMadeVendor["BaseBar"] = "Xometry"     # ADDED (#497): machined in 1018 (SendCutSend CNC is 6061 only)
# ADDED (#436): the spine foot is SendCutSend CNC; the saddle and its spigot are McMaster bar, cut in house
BomMadeVendor.update({"LibSpineFoot": "SendCutSend (CNC)", "CartSaddle": "McMaster-Carr",
                      "CartSaddleSpigot": "McMaster-Carr"})
# made parts whose status is not CHOSEN: (status, decide in, note)
BomMadeStatusAdd = {     # ADDED (#442)
    "StowPointPost": ("OPEN", "#390", "NOT TO BE BUILT: #390 removes it (the right-angle back-panel sockets); if #390 is "
                                      "dropped it needs a mount with no bench screw (#442's notes)"),
    "RiserTiePost": ("OPEN", "#390", "NOT TO BE BUILT: #390 removes it; if #390 is dropped, a steel tongue on the bench to "
                                     "the back member's inner slot (#442's notes)"),
    "LibBasePlate": ("ASSUMED", "#442", "the library sole plate, MIC-6 cast plate (#473); "
                                        "on receipt a straightedge along y (the drive shaft) within the checks' receipt "
                                        "limit (the 608s at 10 arcmin, SI.BearingTiltGuide), else the owner fly-cuts "
                                        "that area flat, at least 6.0 thick (storage lead); the worm housing's 4 x "
                                        "M3 holes are cut here, "
                                        "their screws and inserts are #441's; file its top edge 1 x 45 deg where the U "
                                        "cable crosses it (x 23..34 at y 113 and 222, SI.SoleEdgeBreaks)"),
    "CartSolePlate": ("ASSUMED", "#442", "the cartridge sole plate, MIC-6 cast plate (#473); "
                                         "on receipt a straightedge along x (the drive shaft) within the checks' "
                                         "receipt limit, else the owner fly-cuts that area flat, at least 6.0 thick "
                                         "(storage lead); the worm housing's 4 x M3 holes are cut here, their screws "
                                         "and inserts are #441's"),
    "StrapShortNarrow": ("ASSUMED", "#442", "SI.SoleJoints J1 to J4: 40 x 18, a slot (+-1.5) and a hole 24 apart "
                                            "(#427: its own part, 18 wide; #482: J1 and J2 too, 15-65 dropped)"),
    "CartBlockClamp": ("ASSUMED", "#427", "0.075 in mild steel bar 6.0 x 21 (stock ASSUMED, confirm at the requote), two "
                                          "notches 13 apart on one long edge (2.4 wide, 1.8 + 1.2 deep, round-ended) "
                                          "for an MGN7H block's M2, one per screw column, 6.3 x 21 (#460); "
                                          "it spreads their preload over the printed carriage plate (PC BlkClamp)"),
    "StrapBridge": ("ASSUMED", "#442", "SI.SoleJoints J5, over bar M to both soles: 64 x 20, a hole 24 either side of "
                                       "the slot"),
}
BomMadeStatus = {"CartSpine": ("ASSUMED", "#282", "3/4 in square low-carbon steel tube, 0.120 in wall: stock size "
                                                  "ASSUMED, not read (PC SpineWall); the idler head's 12.0 slot down "
                                                  "its +x wall on the mill (a straight, square edge for the tongue), "
                                                  "2 x M4 drilled and tapped in its -x wall (#430); 2 x 4.5 in its "
                                                  "-x wall for the spigot clamp (#436); 2 x M4 drilled and tapped "
                                                  "through its -x wall for the StorageTie's bracket 15-87; the PE "
                                                  "lug's M5 at z 262 (#458)"),
                 # ADDED (#430): the cartridge idler mounts
                 # CHANGED (#497): SendCutSend CNC, every hole the vendor's
                 "IdlerHeadCD": ("CHOSEN", "-", "SendCutSend CNC (#497): two M5 roll-tapped for the idler axles and "
                                                "two 4.8 holes countersunk 90 deg to 8.0 (DIN 7991 M4), as the STEP"),
                 "IdlerBlockCD": ("CHOSEN", "-", "SendCutSend CNC (#497): one M5 for the idler axle and two M4 for its "
                                                 "guide screws, roll-tapped, as the STEP"),
                 "IdlerBlockAngleCD": ("ASSUMED", "#430", "steel angle 1 x 1 x 1/8 in, stock size ASSUMED, not "
                                                          "read; foot cut to 11.5, one 5.2 slot open at the leg's top "
                                                          "(two saw cuts and a file), 2 x 3.4 holes in the foot "
                                                          "countersunk 90 deg to 6.8"),
                 "BaseBar": ("CHOSEN", "-", "Xometry, machined from 1018 (#497): the jack screw's M4 (#430) and the "
                                            "saddle spigot's axial M5 (#436) tapped and the post screws' holes "
                                            "drilled by the vendor, per the drawing"),
                 # CHANGED (#410): the StorageTie is laser cut from .074 mild steel (no 37 mm flat bar question); the
                 # four 608 carriers are machined (storage lead, 2026-12-07)
                 # REMOVED (#501): "RailStopLib" (15-17): the rail stops are ledges of the foot 15-11
                 # ADDED (#440)
                 "LibArmRoot": ("ASSUMED", "#500", "SendCutSend CNC from 6061 (#500): the 12.7 x 19.05 x 26.9 block "
                                                   "with its holes machined (2 x M4 clearance along y at the x centre, "
                                                   "2 x M3 countersunk along x); A (15-64) and B (15-84) are mirror "
                                                   "images; 12.7 is SendCutSend's CNC least size (0.5 in, its CNC "
                                                   "guideline; its FAQ says 1 in): ASSUMED until #461's quote accepts "
                                                   "it"),
                 "LibArmRootB": ("ASSUMED", "#500", "as 15-64, mirrored: B's root block (SendCutSend CNC, #500)"),
                 # ADDED (#458): the StorageTie's end brackets (TieJoint)
                 "TieBracketN": ("ASSUMED", "#458", "6061 flat bar 1/4 x 1 in (stock size ASSUMED, part number not "
                                                    "read), sawn 13.5 long, square ends; 2 x M3 tapped down from its "
                                                    "top (the arm's screws) and 2 x M3 tapped through along y (the "
                                                    "tie's screws), drilled by hand from its notes file"),
                 "TieBracketP": ("CHOSEN", "-", "SendCutSend CNC from 6061: an L block (the lower part across the "
                                                "spine's face, the upper part on the tie's +y face), 2 x M4 counterbored "
                                                "along x, 2 x M3 tapped along y"),
                 "BearingCarrier": ("CHOSEN", "-", "machined: the carriers locate the drive shafts' F608s and so set "
                                                   "the worm-to-wheel mesh, which a laser-cut seat (+-0.127, kerf "
                                                   "taper) does not hold; the library's two and the cartridge's two are "
                                                   "one part (#427, checked identical); SendCutSend CNC (#472), the 22 "
                                                   "H7 seat a through bore reamed by the owner from the STEP's 21.75 "
                                                   "pilot (#481); 2 x M4 in the foot from below, roll-tapped by "
                                                   "SendCutSend (#473)"),
                 # ADDED (#436, #443)
                 "LibSpineFoot": ("CHOSEN", "-", "SendCutSend CNC from 6061: the foot with its integral spigot (LA "
                                                 "FootSpigot), the 2 x M5 tapped through the spigot, the 0.3 relief "
                                                 "under each rail; the rail stops as two ledges, 4.75 out of its y "
                                                 "faces from x 70 to the +x end, drawn 5.87 tall over its bottom "
                                                 "(0.13 under the rails' ends, so SendCutSend's +-0.13 never puts a "
                                                 "ledge over a rail's end); the vertical inside edge at x 70 R1.5 at "
                                                 "most, the edge along the ledge's top and the foot's face sharp (R0.2 "
                                                 "at most: the rail's end sits over it) (#501); holes for the base per "
                                                 "#427"),
                 "ShaftBlockLib": ("CHOSEN", "-", "laser 6061 .375 (#496; 15-16, machined, is retired): the floating "
                                                  "608's seat lasered as the 21.75 pilot, which the owner reams to 22 "
                                                  "H7 in the 15-31 set-up; 2 T-slots in its bottom edge for M4 square "
                                                  "nuts; no tap"),
                 "CartSaddle": ("CHOSEN", "-", "McMaster 9143K19 (1018, 3/4 x 3/4 in, 1/2 ft): cut to length, the -x "
                                               "face ground to the drawn width, a 5.5 hole along its axis, the 0.3 x 3 "
                                               "relief band under each rail at its top"),
                 "CartSaddleSpigot": ("ASSUMED", "the bore, on arrival", "McMaster 9143K17 (1018, 1/2 x 1/2 in, 1 ft): cut to "
                                                               "length, long edges chamfered 1, a 5.5 axial hole with "
                                                               "the counterbore, 2 x M4 tapped through into it, a "
                                                               "1.5 groove under each rail's M2; fitted to the tube's "
                                                               "bore as measured, at most 0.05 a side: shim the +x face "
                                                               "and one y face (never -x, the clamp face; keep the "
                                                               "shim off the groove), or mill a larger bar"),
                 "TubeC": ("CHOSEN", "-", "printed PETG, axis vertical, the seam on the slot side; pass pad C "
                                          "through it both ways over its full height before assembly"),
                 "TubeD": ("CHOSEN", "-", "printed PETG, axis vertical, the seam on the slot side; pass pad D "
                                          "through it both ways over its full height before assembly")}


def BomMm(v):
    """A length in mm to one decimal, without a trailing .0."""
    s = "%.1f" % (round(v, 6) + 1e-9)
    return s[:-2] if s.endswith(".0") else s


def BomDims(it):
    bb = it.Shape.BoundBox
    return sorted((bb.XLength, bb.YLength, bb.ZLength), reverse=True)


def BomPathLen(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def BomTower(it):
    """The BoM column a solid counts in: Library, Cartridge or Cables (stow point, riser post, tie bases)."""
    own = OwnerOf(it)
    if own == "StorageMounts":
        # ADDED (#442): bar L and its straps count with the library, bar M and its straps with the cartridge
        bar = {j[0]: j[1] for j in SI.SoleJoints}
        m = re.match(r"^(?:Strap|Spacer)(J\d)", it.Name)
        k = bar[m.group(1)] if m else ("L" if it.Name == "BarL" or it.Name.startswith("BarBracketL") else "M")
        return 0 if k == "L" else 1
    return {"LibraryTower": 0, "CartridgeTower": 1, "CableRoutes": 2}[own]


BomMadeStatus.update(BomMadeStatusAdd)       # ADDED (#442)
_st, _dec, _note = BomMadeStatus["IdlerBlockAngleCD"]
BomMadeStatus["IdlerBlockAngleCD"] = (_st, _dec, _note + "; #442: its foot on the cartridge sole, its leg cut to 19.05 "
                                                       "(the top stays at z 25.4)")
# ADDED (#439): the take-up and the belt clamps; the holes are drawn by #427, the notes say how they are made
_gate = ("the EA-rig pull test (a printed rack with belt ends to 2 x the S2 run, docs/storage/BELT_TENSION.md) gates "
         "the order: ASSUMED until it passes")
BomMadeStatus.update({
    "LibIdlerCheek": ("CHOSEN", "-", "the 625 seat lasered undersize, then reamed 16 H7 on the mill; 2 x M3 edge-tapped "
                                     "10 deep (tap drill 2.5 x 11.5) in the top edge on the mill at x 99.5 and 127.0 "
                                     "(LA CheekScrewX, the edge-tap rule)"),
    "LibIdlerCheekPlain": ("CHOSEN", "-", "as 15-15, its draw screws at x 101.25 and 129.75"),
    "LibHeadPlate": ("CHOSEN", "-", "4 x 3.4 holes for the cheeks' M3 x 14 draw screws (LA CheekScrewX); 2 x 3.4 "
                                    "counterbored 6.0 x 3.2 deep in the arm for the StorageTie bracket's M3 socket "
                                    "heads (#458), drilled in house from the template"),
    "LibTabA": ("ASSUMED", "#439 pull test", "the rack's 1.5 pocket milled in the belt face; 2 x M3 tapped through the face for "
                                  "the clamp plate; 3 x M3 edge-tapped 6 deep (drill 7.25) in the -y end on the mill "
                                  "(the plate joint); "
                                  + _gate),
    "LibTabB": ("ASSUMED", "#439 pull test", "as 15-21, its plate joint in the +y end; " + _gate),
    "LibBeltRack": ("ASSUMED", "#439 pull test", "PET-CF, GT2 2 mm teeth along its length (not modelled), printed teeth up, two "
                                      "3.4 holes for the clamp plate's M3; " + _gate),
    "CartBeltRack": ("ASSUMED", "#439 pull test", "PET-CF, GT2 2 mm teeth along its length (not modelled), printed teeth up; it "
                                       "bears on the plate's end walls; " + _gate),
    "LibBeltClamp": ("CHOSEN", "#439", "two 3.4 holes for its M3 at y 197.5, z +-6 from its centre (LA ClampScrewY, "
                                       "ClampScrewZ)"),
    "CarriageArmC": ("ASSUMED", "#439 pull test", "machined from 1/4 in 6061 plate, the plate's +x part (x from 244.5) "
                                       "milled to 3/16 in, the boss left over its -x part (#460, PC PlateBoss); a machined "
                                       "part, not a laser part; "
                                       "the belt groove and the rack's recess milled in the plate's inner face (PC "
                                       "GrooveW, GrooveLift, RackEnd); " + _gate),
    "CarriageArmD": ("ASSUMED", "#439 pull test", "as 15-44; " + _gate),
})


def BomFasteners(g, n, items):
    """Fasteners by joint: (label, column, [(kind, count)]). The labels of the Joints() rows are copied exactly (each
    must be here); the rest come from the parts' comments. Counts per joint are the Joints rows' own counts times the
    model's part counts; sizes are the Joints sizes (ASSUMED where no part is chosen); lengths are not designed."""
    railLen = {k[-1]: max(BomDims(it)) for k, it in items.items() if re.match(r"^Rail[A-D]$", k)}
    rows = [
        # CHANGED (#427): plate A's +x column flat heads (the worm housing), the rest socket heads
        # CHANGED (#497): button heads on plate A (steel, no SendCutSend countersink)
        ("library blocks: 4 x M3 per MGN12H into the plate", 0,
         [("M3 button head screw (ISO 7380)", 4), ("M3 screw", 4 * n["BlockMGN12H"] - 4)]),
        (ClampLabel, 0,
         [("M3 screw", 2 * n["LibTab"]), ("M3 square nut (DIN 562)", 2 * n["LibTabA"])]),
        (TabLabel, 0,
         [("M3 button head screw (ISO 7380)", LA["TabScrewN"]), ("M3 screw", LA["TabScrewN"] * (n["LibTab"] - 1)),
          ("M3 square nut (DIN 562)", LA["TabScrewN"] * n["LibTabA"])]),
        ("library idler cheeks to the head plate: 4 x M2.5 draw screws into square nuts in the cheeks", 0,
         [("M2.5 screw", 4), ("M2.5 square nut (thin, 18-8)", 4)]),
        ("library pad arm root block to plate ear: 2 x M4 socket head, 8 apart in z", 0,
         [("M4 screw", 2 * n["LibPadArm"])]),
        ("library pad arm to root block: 2 x M3 button head, 8.5 apart in y", 0,
         [("M3 button head screw (ISO 7380)", 2 * n["LibPadArm"]),
          ("M3 lock nut (ISO 7040)" if PadArmNut == "nylock" else "M3 nut", 2 * n["LibPadArm"]),
          ("M3 washer", 2 * n["LibPadArm"])]),     # nuts and washers: #473
        # CHANGED (#497): disc A's socket heads in its upper layer's windows, disc B's flat heads; square nuts in the
        # arms; ring A's socket heads from under the disc
        ("library pad disc to arm: 2 x M3 socket head in the upper layer's windows, into square nuts in the arm's top "
         "edge", 0, [("M3 screw", 2 * n["LibPadDisc"]), ("M3 square nut (DIN 562)", 2 * n["LibPadDisc"])]),
        (RingLabel, 0, [("M3 screw", 3 * n["LibPadDisc"])]),
        ("library spine foot to the sole: 2 ears on the foot, 1 x M5 down through each into the sole", 0,
         [("M5 screw", 2)]),     # CHANGED (#500): the foot's ears, M5 x 16
        ("library fin to spine tube: 2 x M4, tapped in the tube's -x wall", 0, [("M4 screw", 2)]),
        ("library bias bar to carriage plate A: 4 x M3 button head through the inner layer, tapped in the outer", 0,
         [("M3 button head screw (ISO 7380)", 4)]),
        (ShaftPlateLabel, 0, [("M4 screw", 1)]),      # CHANGED (#497): the shims are a purchase BoM line
        (ShaftPlateLabelN, 0, [("M3 screw", 1)]),
        ("library sole to the bars: 4 straps, 1 x M5 from above through each, tapped in the sole", 0,
         [("M5 screw", 4), ("M5 washer", 8)]),
        (HeadAngleLabel, 0, [("M4 screw", 2), ("M3 screw", 2)]),
        # CHANGED (#475): C's three and D's three (M3 x 16 through the D riser): the third pad has no screws of its own
        (PadLabel, 1, [("M3 low head screw (DIN 7984)", 3 * (n["PadCart"] - 1))]),
        (PadHoldLabel, 1, [("M3 screw", 3 * n["PadCart"])]),
        ("cartridge spigot and saddle to the base bar: 1 x M5 axial, tapped into the bar", 1, [("M5 screw", 1)]),
        ("cartridge spine tube clamped on the spigot: 2 x M4 from its -x face", 1, [("M4 screw", 2)]),
        ("cartridge base bar to posts: 2 x M4 each", 1, [("M4 low head screw (DIN 7984)", 2 * n["BasePost"])]),
        (PostLabel, 1, [("M5 screw", n["BasePost"]), ("M5 washer", n["BasePost"])]),
        ("cartridge sole to bar M: 2 straps, 1 x M5 from above through each, tapped in the sole", 1,
         [("M5 screw", 2), ("M5 washer", 4)]),
        ("straps to the bars: 1 x M5 into a T-nut in the bar's top slot each", 0,
         [("M5 screw", len(SI.SoleJoints)), ("M5 T-nut for 2020", len(SI.SoleJoints))]),
        ("bar ends to the lower members: a cast corner bracket each end, 1 x M5 and a T-nut in each leg", 0,
         [("M5 screw", 8), ("M5 T-nut for 2020", 8)]),
        # ADDED (#475)
        ("magazine seat to the cartridge spine: 2 x M4, tapped through the spine's -x wall", 1, [("M4 screw", 2)]),
        ("magazine seat legs to bar M: 2 x M5 into a T-nut in the bar's top slot each", 1,
         [("M5 screw", 4), ("M5 T-nut for 2020", 4)]),
        ("cartridge idler head tongue in the spine's slot: 2 x M4 flat head across the bore", 1,
         [("M4 flat head screw (DIN 7991)", 2)]),
        ("cartridge bottom idler block to its angle: 2 x M4 over sleeves in the angle's slot, tapped in the block", 1,
         [("M4 screw", 2)]),
        ("cartridge bottom idler angle to the sole: 2 x M3 button head, tapped in the sole", 1,
         [("M3 button head screw (ISO 7380)", 2)]),
        # CHANGED (#458): the end joints (TieJoint); the brackets are parts 15-87 and 15-88
        (TieLabels["Tie"], 0, [("M3 screw", 4)]),
        (TieLabels["Spine"], 1, [("M4 screw", 2)]),
        (TieLabels["Arm"], 0, [("M3 screw", 2)]),
        ("library spine tube clamped on the foot's spigot: 2 x M5 along x through the fin", 0, [("M5 screw", 2)]),
        # ADDED (#441)
        ("worm housing to its sole: 4 x M3 low head from above, tapped in the sole", None,
         [("M3 low head screw (DIN 7984)", 4)]),
        ("worm housing halves: 2 x M3 studs through both into the sole, nut on top", None,
         [("M3 stud (DIN 976 threaded rod)", 2), ("M3 nut", 2), ("M3 washer", 2)]),
    ]
    labels = dict(JointLabels)
    missing = sorted(set(labels) - set(r[0] for r in rows))
    stale = sorted(set(r[0] for r in rows) - set(labels))
    assert not missing and not stale, "BoM fasteners and Joints() disagree: no BoM row for %s, no joint for %s" % (
        missing, stale)
    for label, col, kinds in rows:
        assert any(k.startswith(labels[label] + " ") for k, c in kinds), "BoM: joint %r is %s, its BoM row is %s" % (
            label, labels[label], kinds)
    # ADDED (#427): the fastener table at the snapshot (both towers at t 0); its counts by label
    pads = dict(Pads(g, "lib", 0.0))
    pads.update(Pads(g, "cart", 0.0))
    tableN = {}
    for f in Fasteners(g, pads):
        if f.Kind in ("axle", "thumb"):     # the idler axles and (#482) the cage locks: their own BoM lines
            continue
        tableN[f.Label] = tableN.get(f.Label, 0) + 1
    rows += [
        ("motor to worm housing: 4 x M3 per NEMA 17 face", None, [("M3 screw", 4)]),
        # CHANGED (#427): the rail screws are the fastener table's (none on the library foot; 17 per MGN7 rail)
        ("MGN12 rails to the spine tube: M3 in every second rail hole and both end holes (#481), transfer-drilled "
         "from the cut rail", 0,
         [("M3 screw", tableN["MGN12 rails to the spine tube: M3 in every second rail hole and both end holes "
                              "(#481), transfer-drilled from the cut rail"])]),
        ("MGN7 rails to the spine and saddle: M2 at a 15 pitch, transfer-drilled from the cut rail", 1,
         [("M2 screw", tableN["MGN7 rails to the spine and saddle: M2 at a 15 pitch, transfer-drilled from the cut "
                              "rail"])]),
        # CHANGED (#460): two lengths, never swapped (an M2 x 8 in a +x hole bottoms in the block; the swap check in CartStructure)
        ("MGN7H blocks into the carriage plates: 4 x M2 per block", 1,
         [("M2 x 6 screw, the block screws' +x column only", 2 * n["BlockMGN7H"]),
          ("M2 x 8 screw, the block screws' -x column only", 2 * n["BlockMGN7H"])]),
        (CarrierLabel % "library", 0,
         [("M4 button head screw (ISO 7380)", 2 * (n["BearingCarrier"] // 2))]),      # 2 a carrier, 2 a tower
        (CarrierLabel % "cartridge", 1,
         [("M4 button head screw (ISO 7380)", 2 * (n["BearingCarrier"] // 2))]),
        # CHANGED (#442): the stow and riser tie posts are not to be built (#390 removes them); no screws
        ("tie bases on a sole: 1 x M3 each, tapped in the sole", 2,
         [("M3 low head screw (DIN 7984)", len(SI.TieBaseOnPlate))]),
        # CHANGED (#427, #416): tapped M5 in both spines with a star washer under the ring lug; the StorageTie's 5.5 hole
        # takes an M5 nut
        ("PE leads: library spine (tapped M5), StorageTie (5.5 hole and an M5 nut)", 0,
         [("M5 screw", 2), ("M5 nut", 1), ("M5 star washer", 1)]),
        ("PE lead: cartridge spine (tapped M5)", 1, [("M5 screw", 1), ("M5 star washer", 1)]),
        (CageLabels["Socket"], 0, [("M3 screw", 2)]),        # ADDED (#482)
        (CageLabels["Guard"], 0, [("M3 screw", 1)]),         # ADDED (#482, C14)
        (CageLabels["Pins"], 0, [("M3 set screw", 4)]),       # ADDED (#482); the locks are the CageThumb line
        ("cartridge bottom idler jack: 1 x M4 cup-point set screw, tapped in the base bar", 1,
         [("M4 cup-point set screw, nylon patch", 1)]),
        # ADDED (#387): the beam mounts (holes in the head plate tapped M3, not modelled)
        # CHANGED (#427): button heads (the fastener table's kind; a socket head stands too tall under the head's path)
        ("beam arms' tabs to the library head plate: 2 x M3 each (#480), tapped into the plate", 0,
         [("M3 button head screw (ISO 7380)", sum(len(m[7]) if len(m) > 7 else 1 for k in SI.BeamMounts
                                                for e in ("Rx", "Tx") for m in SI.BeamMounts[k][e] if m[0] == "tab"))]),
        ("beam standoffs to the library head plate: 2 x M3 button head (ISO 7380) each, tapped into the plate", 0,
         [("M3 button head screw (ISO 7380)", 2 * sum(1 for k in SI.BeamMounts for e in ("Rx", "Tx")
                                                    if all(m[0] == "box" for m in SI.BeamMounts[k][e])))]),
        # CHANGED (#427, storage lead 2026-12-08): an M2 only where the mount under the holder gives its pilot a wall
        # (the fastener table's count); every holder is bonded to its mount as well (no load path)
        ("beam holders on the library tower to their mounts: 1 x M2 each", 0,
         [("M2 screw", tableN.get("beam holders on the library tower to their mounts: 1 x M2 each", 0))]),
        ("beam holders on the cartridge tower to their mounts: 1 x M2 each", 1,
         [("M2 screw", tableN.get("beam holders on the cartridge tower to their mounts: 1 x M2 each", 0))]),
    ]
    # ADDED (#427): every BoM screw is in the fastener table and every table screw in the BoM, by label and count
    bomN = {lbl: sum(c for k, c in kinds if "screw" in k or "stud" in k) * (2 if col is None else 1)
            for lbl, col, kinds in rows}
    diff = sorted("%s: BoM %d, table %d" % (lbl, bomN.get(lbl, 0), tableN.get(lbl, 0))
                  for lbl in set(bomN) | set(tableN) if bomN.get(lbl, 0) != tableN.get(lbl, 0) and lbl not in HoleExempt)
    assert not diff, "BoM screws and the fastener table disagree: %s" % "; ".join(diff)
    return rows


def BomRows(g, fixed, moving):
    """Every BoM line as a list of the BomCols values after Line."""
    rows = []
    snap = fixed + moving
    byName = {it.Name: it for it in snap}

    def Cols(q):
        return ["" if not v else v for v in q] + [sum(q)]

    # ---- made parts: one line per PartFiles row
    made = {}
    for it in snap:
        if it.Role in ("printed", "steel", "cut"):
            assert it.PartKey, "BoM: made part %s has no PartKey" % it.Name
            made.setdefault(it.PartKey, []).append(it)
    madeRows = []
    for key, stem in sorted(PartFiles.items(), key=lambda kv: kv[1]):
        its = made[key]
        m = re.match(r"^(\d+-\d+)_(.+?)_v(\d+)_(?:(.*)_)?(\d+)pcs_(.+)$", stem)
        assert m, "BoM: PartFiles name %s does not parse" % stem
        cid, part, ver, mat, npcs, proc = m.groups()
        assert int(npcs) == len(its), "BoM: %s says %s pcs, the model has %d" % (stem, npcs, len(its))
        q = [0, 0, 0]
        for it in its:
            q[BomTower(it)] += 1
        d = BomDims(its[0])
        if proc.startswith("N0.4_"):
            mat, proc = proc[len("N0.4_"):], "printed (FFF, 0.4 mm nozzle)"
            vendor = "in house"
        else:
            mat = mat.replace("_", " ").replace("6061", "6061-T6").replace("MIC-6", "MIC-6 cast plate")
            vendor = BomMadeVendor.get(key, "-")
            proc = {"laser": "laser cut", "stock": "stock, cut to length"}.get(proc, proc)
        size = ("cut length %s mm (section %s x %s)" % (BomMm(d[0]), BomMm(d[1]), BomMm(d[2])) if "stock" in proc
                else "%s x %s x %s mm (bounding box)" % tuple(BomMm(v) for v in d))
        st, dec, note = BomMadeStatus.get(key, ("CHOSEN", "-", ""))
        if proc == "TBD":
            dec = "#326" if dec == "-" else dec + ", #326"
        note = ("; ".join(x for x in (note, "STEP: %s.step" % stem) if x))
        madeRows.append(["Made", part.replace("_", " ")] + Cols(q) +
                        ["pcs", size, mat, proc, vendor, "CAD %s v%s" % (cid, ver), st, dec, note])

    # ---- bought parts and belts
    got = {}
    belts = {0: [], 1: []}
    for it in snap:
        if it.Role == "belt":
            belts[BomTower(it)].append(it)
            continue
        if it.Role in ("printed", "steel", "cut"):
            continue
        assert it.Role == "bought", "BoM: %s has role %s" % (it.Name, it.Role)
        key = next((k for pat, k in BomBoughtMatch if re.search(pat, it.Name)), None)
        assert key, "BoM: no BomBought line claims %s" % it.Name
        got.setdefault(key, []).append(it)
    assert set(got) == set(BomBought), "BoM: BomBought lines without a part: %s" % sorted(set(BomBought) - set(got))
    boughtRows = {}
    for key in BomBoughtOrder:
        grp, part, unit, cut, mat, proc, vendor, pn, st, dec, note = BomBought[key]
        its = sorted(got[key], key=lambda it: (BomTower(it), it.Name))
        q = [0, 0, 0]
        for it in its:
            q[BomTower(it)] += 1
        if cut:
            size = cut + " " + " + ".join(BomMm(BomDims(it)[0]) for it in its) + " mm"
        else:
            size = "-"
        if key in ("Shaft8", "WormShaft"):     # CHANGED (#501): bought to length, the Misumi codes from the model
            pn = "; ".join("%s (%s)" % (ShaftMisumi[it.Name][0], ("library", "cartridge")[BomTower(it)]) for it in its)
            note = "; ".join("%s: %d mm, flats %s%s" % (
                ("library", "cartridge")[BomTower(it)], ShaftMisumi[it.Name][1],
                ", ".join("%d..%d over %s" % f for f in ShaftMisumi[it.Name][2]),
                "" if ShaftMisumi[it.Name][0] in ShaftMisumiRead else " (code not read: check at order)")
                for it in its) + ("; " + note if note else "") + \
                "; Misumi SSFR: FC/G a flat from the end nearer the wheel (common) or the left 626 (worm), SFC/SG a " \
                "second flat AG deg round; flats at Misumi's standard depth (#501)"
        boughtRows[key] = [grp, part] + Cols(q) + [unit, size, mat, proc, vendor, pn, st, dec, note]

    # CHANGED (#436, owner 2026-12-07: "Add spare back"; and "Add both"): one spare worm wheel (a Z crash puts 14.6 N.m
    # on a wheel, 7.5x its rating, #435, #441) and one spare length of 8 mm shaft (the stock left after both cuts is too
    # short for either); the wheel is still inspected after any stall or crash (worm stage check)
    # ADDED (#387): beam spares, and the 5 mm pair in case the 3 mm one is too weak behind its slits
    bp_ = SI.BeamPart
    wb_ = BomBought["Wheel"]
    sb_ = BomBought["Shaft8"]
    spares = [
              ["Spares", "Worm wheel, spare", "", "", "", 1, "pcs", "-", wb_[4], "bought", wb_[6], wb_[7], "CHOSEN",
               "-", "owner 2026-12-07: a Z crash into a stack loads a wheel far over its rating (#435, #441)"],
              # CHANGED (#501): one bought spare of each common shaft (no stock left to cut a spare from)
              ["Spares", "Common shaft, spare, one of each", "", "", "", 2, "pcs", "-", sb_[4], "bought", sb_[6],
               "; ".join(v_[0] for k_, v_ in sorted(ShaftMisumi.items()) if k_.endswith("CommonShaft")), "CHOSEN", "#501",
               "owner 2026-12-07: a spare wheel is co-drilled with a spare shaft; one of each length, bought with the "
               "flats"],
              ["Spares", "Beam sensor pair, spare", "", "", "", 2, "pairs", "-", "-", "bought", bp_["Vendor"],
               bp_["PartNumber"], "CHOSEN", "-", "one is opened and checked against SI.BeamHolder at assembly (no gate before printing: owner, 2026-12-05)"],
              ["Spares", "Beam sensor pair, 5 mm LEDs, range fallback", "", "", "", 2, "pairs", "-", "-", "bought",
               bp_["Vendor"], "2168", "ASSUMED", "#387 bench", bp_["Fallback"]]]

    # belts: one GT2 loop per tower, bought as open belt by length
    lib = g["LoopLen"]["lib"]
    cart = CartLoopLen(g)
    assert len(belts[0]) and len(belts[1]), "BoM: a tower has no belt"
    beltRows = []
    allLen = 0.0
    for col, name, loop, pre in ((0, "library loop AB", lib, LA["BeltT0"]), (1, "cartridge loop CD", cart,
                                                                        PC["BeltPreload"])):
        cutL = loop + 2 * BeltClampAllow
        allLen += cutL
        q = [0, 0, 0]
        q[col] = 1
        beltRows.append(["Belts", "GT2 belt, 2 mm pitch, 6 mm wide, open, " + name] + Cols(q) +
                        ["length", "%s mm in all (loop %s on the pitch line + 2 clamps x %s = %s, rounded up to 10 mm)"
                         % (BomMm(math.ceil(cutL / 10.0) * 10.0), BomMm(loop), BomMm(BeltClampAllow), BomMm(cutL)),
                         "-", "bought, cut to length", "-", "GT2 6 mm", "CHOSEN", "-",
                         "cut in two pieces, both ends of each run meshed with the toothed rack at its carriage "
                         "(#439; %s mm per clamp covers two ends in it); set to %.0f +- %.0f N per run with the "
                         "tension gauge (docs/storage/BELT_TENSION.md)" % (BomMm(BeltClampAllow), pre, LA["BeltTol"])])
    beltRows[-1][-1] += "; both loops: %s m of belt in all" % BomMm(allLen / 1000.0)

    # ---- counts for the fastener table
    n = {k: len(v) for k, v in got.items()}
    n.update({k: len(v) for k, v in made.items()})
    n["BasePost"] = n["BasePost1"] + n["BasePost2"]
    n["CartCarriage"] = n["CarriageArmC"] + n["CarriageArmD"]
    n["LibTab"] = n["LibTabA"] + n["LibTabB"]
    n["LibPadArm"] = n["LibPadArmA"] + n["LibPadArmB"]
    n["LibPadDisc"] = n["LibPadDiscA"] + n["LibPadDiscB"]
    fast = {}
    uses = {}
    for label, col, kinds in BomFasteners(g, n, byName):
        for kind, cnt in kinds:
            q = fast.setdefault(kind, [0, 0, 0])
            cols = (0, 1) if col is None else (col,)
            for c in cols:
                q[c] += cnt
            uses.setdefault(kind, []).append("%d %s" % (cnt * len(cols), label))
    fastRows = []
    order = ("M2 screw", "M2 x 6 screw, the block screws' +x column only",
             "M2 x 8 screw, the block screws' -x column only", "M2.5 screw", "M2.5 square nut (thin, 18-8)", "M3 screw", "M3 flat head screw (DIN 7991)", "M3 low head screw (DIN 7984)",
             "M3 button head screw (ISO 7380)", "M3 stud (DIN 976 threaded rod)", "M3 nut", "M3 square nut (DIN 562)",
             "M3 lock nut (ISO 7040)", "M3 washer", "M3 set screw", "M4 screw",
             "M4 flat head screw (DIN 7991)", "M4 button head screw (ISO 7380)", "M4 low head screw (DIN 7984)", "M4 cup-point set screw, nylon patch",
             "M4 square nut (DIN 562)",
             "M5 screw", "M5 flat head screw (DIN 7991)", "M5 nut", "M5 washer", "M5 star washer", "M5 T-nut for 2020",
             "steel angle")     # CHANGED (#430): the flat head M4s; CHANGED (#427, #416): no rivet nuts
    assert set(fast) <= set(order), "BoM: fastener kind not ordered: %s" % sorted(set(fast) - set(order))
    for kind in order:
        if kind not in fast:
            continue
        if kind == "steel angle":
            fastRows.append(["Fasteners", "Steel angle bracket, bolted"] + Cols(fast[kind]) +
                             ["pcs", "not designed", "steel", "bought", "-", "-", "ASSUMED", "#282",
                              "; ".join(uses[kind])])
            continue
        if "stud" in kind:      # ADDED (#441): threaded rod, cut to the studs' length
            # CHANGED (#501): bought to length, no rod cut in house
            fastRows.append(["Fasteners", kind[0].upper() + kind[1:] + ", %.0f long" % StudLen[0]] + Cols(fast[kind]) +
                            ["pcs", "%.1f" % StudLen[0], "304 stainless (A2)", "bought, to length", "Misumi",
                             "FABS3-%d" % round(StudLen[0]), "CHOSEN", "#441, #501",
                             "fully threaded M3 rod, class 2 fit, length configurable in 1 mm (read 2026-12-09); "
                             "threadlocked into the sole; used in: " + "; ".join(uses[kind])])
            continue
        if kind.startswith("M2 x "):        # ADDED (#460): the block screws, one line per length
            fastRows.append(["Fasteners", kind.replace(" screw,", " screw, socket head,")] + Cols(fast[kind]) +
                            ["pcs", kind.split()[2], "steel 8.8", "bought", "-", "-", "ASSUMED", "#460",
                             "the two lengths are not interchangeable (the swap check under Structure): an M2 x 8 in a +x hole "
                             "bottoms in the block's 2.5 thread with no clamp, an M2 x 6 in a -x hole engages too little; "
                             "keep them apart; used in: " + "; ".join(uses[kind])])
            continue
        fastRows.append(["Fasteners", kind[0].upper() + kind[1:] + ("" if "nut" in kind or "head" in kind or "washer" in kind
                                                                     or "set screw" in kind else ", socket head")] +
                        Cols(fast[kind]) + ["pcs", "length not designed" if "screw" in kind else "-",
                                            "steel 8.8" if "screw" in kind else "steel", "bought", "-", "-", "ASSUMED",
                                            "#282", "sizes from Joints and the parts' comments, ASSUMED where no part is "
                                                    "chosen; used in: " + "; ".join(uses[kind])])
    # ADDED (#436, storage lead): medium-strength threadlocker on the spine base joints' clamp screws
    fastRows.append(["Fasteners", "Threadlocker, medium strength", "", "", "", 1, "bottle", "-", "-", "bought", "-", "-",
                     "ASSUMED", "-", "on the spine base joints' screws: library 2 x M5 at %.1f N.m; cartridge 2 x M4 at "
                     "%.2f N.m and the axial M5 at %.1f N.m (docs/storage/ASSEMBLY.md); one bottle serves both "
                     "towers (UNREAD)" % (LA["FootSpigot"]["Torque"], PC["ClampTorque"], PC["AxialTorque"])])
    fastRows.append(["Fasteners", "Fasteners the model does not count", "", "", "", 0, "-", "-", "-", "-", "-", "-",
                     "OPEN", "#282", "the set screws of the bought pulleys, worm and shaft collar (they come with "
                     "them); every other screw is in the fastener table (#427)"])

    # ---- parts the model does not draw
    notDrawn = [
        # ADDED (#427): the printed tie bases (15-83) stand on the bench on double-sided acrylic foam tape (VHB class,
        # coordinator 2026-12-08); the ones on a sole are screwed
        ["Cable hardware", "Double-sided acrylic foam tape (VHB class), 12 mm wide, under the printed tie bases on the "
         "bench", 1, 1, "", 1, "roll", "-", "acrylic foam", "bought", "-", "-", "ASSUMED", "#427",
         "%d bases on the bench, one 12 x 12 piece each; clean the bench with alcohol first; part not chosen" % (
             sum(1 for v in SI.CableTies.values() for t in v if t[2] == "base") - len(SI.TieBaseOnPlate))],
        # ADDED (#439): the tension gauge (docs/storage/BELT_TENSION.md)
        ["Tools", "Belt tension gauge: phone app (sonic, microphone), frequency method", 1, 1, "", 1, "-", "-", "-",
         "free app", "Gates", "Design Power Mobile (sonic tension meter) or Carbon Drive", "CHOSEN", "#439",
         "T = 4 mu L^2 f^2, mu weighed on the EA rig (Seiffert 508C constants: 2M 1.4 g/m per mm of width, 8.4 g/m "
         "for 6 mm), calibrated against hanging weights on that rig; the bought fallback is McMaster 1455T103 "
         "(noncontact, keypad, 10 to 900 Hz; price not read)"],
        ["Not modelled", "Guards over the drive pulley nips, the cartridge's D-side top idler and the worm mesh", "", "",
         "", 0, "-", "not designed", "-", "-", "-", "-", "OPEN", "#282",
         "listed under Not modelled in the checks; a pinch point at each of them. The library idler's cover and the "
         "cartridge C-side idler's shield are printed parts (15-105, 15-106, #482)"],
        # ADDED (#442): the mounts' hardware the model does not draw
        ["Not modelled", "Cable tie mount for a 2020 slot (6 mm), T-slot", sum(1 for t in SI.CableTies["U"] if
                                                                            t[2] == "BarL"),
         sum(1 for v in SI.CableTies.values() for t in v if t[2] == "BarM"), "",
         sum(1 for v in SI.CableTies.values() for t in v if t[2] in ("BarL", "BarM")), "pcs", "-", "nylon or steel",
         "bought", "-", "-", "ASSUMED", "#442", "SI.CableTies support BarL (side slot) and BarM (top slot): a tie at "
         "every place a cable crosses or follows a bar (control box lead); size and part not chosen"],
        # ADDED (#498, CS4.4): the end-play shim rings (P ShimRings), not drawn: 0 to 2 a shaft, chosen by feelers
        ["Drive", "Shim ring, 304 stainless, %.0f x %.0f x %.1f, pack of 10 (drive shafts, beside a 608)" %
         P["ShimRings"]["608"][:3], "", "", "", 1, "pack of 10", "%.0f x %.0f x %.1f mm" % P["ShimRings"]["608"][:3],
         "304 stainless", "bought", "Misumi", P["ShimRings"]["608"][3], "CHOSEN", "#498",
         "on a drive spacer when the shaft's end play reads over 0.3: up to 2 a shaft, 2 shafts; OD 12 inside the "
         "608's inner-ring abutment da 10..12 (an 8 x 14 DIN 988 ring rubs the shield)"],
        ["Drive", "Shim ring, 304 stainless, %.0f x %.0f x %.1f, pack of 10 (worm shafts, beside a 626)" %
         P["ShimRings"]["626"][:3], "", "", "", 1, "pack of 10", "%.0f x %.0f x %.1f mm" % P["ShimRings"]["626"][:3],
         "304 stainless", "bought", "Misumi", P["ShimRings"]["626"][3], "CHOSEN", "#498",
         "on a worm spacer when the worm shaft's end play reads over 0.3: up to 2 a shaft, 2 shafts; OD 10 inside the "
         "626's inner-ring abutment da 8.4..11 (a 6 x 12 DIN 988 ring rubs the shield)"],
        ["Not modelled", "Shim pack, steel or brass, 0.05 to 0.5", 1, 1, "", 2, "packs", "-", "steel or brass", "bought",
         "-", "-", "ASSUMED", "#442", "under the soles' corners (at most SI.ShimMax %.1f) and as washers under each "
         "strap's bar end, equal to that sole's shim (storage lead)" % SI.ShimMax],
    ]
    # CHANGED (#436): the C and D tubes are printed parts (15-61, 15-62) with their flats, slot and lead-in built in,
    # so the "ground flats" line is gone

    # ---- cable hardware and electrics, from the storage interface
    nTies = sum(len(v) for v in SI.CableTies.values())
    nClips = sum(1 for v in SI.CableTies.values() for t in v if t[2].startswith("Tube"))
    peQ = [0, 0, 0]
    for it in got["PeLug"]:
        peQ[BomTower(it)] += 1
    hh, fx = LA["HeadHole"], LA["FootChanX"]
    cableHw = [
        ["Cable hardware", "Cable tie, nylon, 4.8 mm", "", "", nTies, nTies, "pcs", "-", "nylon", "bought", "-", "-",
         "ASSUMED", "#282", "one per tie point of SI.CableTies (bases, posts, the idler head and C's tube)"],
        ["Cable hardware", "Cable clip with a standoff, on C's tube", "", "", nClips, nClips, "pcs",
         "standoff up to %s mm" % BomMm(SI.TieSupportReach), "-", "bought", "-", "-", "ASSUMED", "#282",
         "SI.TieSupportReach; on the tube's wall, clear of the web's slot"],
        ["Cable hardware", "PE home-run lead, green-yellow"] + Cols(peQ) + ["pcs", "length not designed", "copper",
                                                                           "bought", "-", "-", "ASSUMED", "#282",
                                                                           SI.PeRule],
        ["Cable hardware", "Edge trim for cable holes", 2, "", "", 2, "pieces",
         "about %s mm (library head plate's hole) + %s mm (the foot's channel exit)" % (
             BomMm(2 * (hh[1] - hh[0] + hh[3] - hh[2])), BomMm(2 * (fx[2] - fx[1] + fx[4] - fx[3]))),
         "-", "bought", "-", "-", "ASSUMED", "#282",
         "SI.EdgeTrim: a %s mm trim or grommet wherever a cable passes a hole or a tube end; the hole perimeters are LA "
         "HeadHole and FootChanX" % BomMm(SI.EdgeTrim)],
    ]
    assert "TB6600" in SI.AxisMap["U"]["Driver"] and "0.5 A" in SI.AxisMap["U"]["Driver"]
    lib_beams = [k for k in SI.BeamPins if k.startswith("Library")]
    cart_beams = [k for k in SI.BeamPins if not k.startswith("Library") and "Optional" not in k]
    opt_beams = [k for k in SI.BeamPins if "Optional" in k]
    pins = ", ".join("%s pin %d" % (k, v["Pin"]) for k, v in SI.BeamPins.items())
    mLen = {k: BomPathLen(SI.CablePaths[k]["Points"]) * CableSlack for k in ("U", "I")}
    bLen = {k: BomPathLen(SI.CablePaths[k]["Points"]) * CableSlack for k in ("BeamLib", "BeamCD")}
    # ADDED (#387): C's beam cables start at the top of C's riser (BeamCD from its third point), where the receivers'
    # leads splice to them. CHANGED (#502): the library cables start at the junction boards L-J (BeamLib), where the
    # library elements' pigtails plug in
    bLen["C"] = BomPathLen(SI.CablePaths["BeamCD"]["Points"][2:]) * CableSlack
    leadLen = {(k, e): BomPathLen(SI.BeamLeads[k][e]) * CableSlack for k in SI.BeamLeads for e in ("Rx", "Tx")}
    longLead = max(leadLen.items(), key=lambda kv: kv[1])
    assert longLead[1] <= SI.BeamPart["LeadLength"], "BoM: beam lead %s %s needs %.0f mm, the element has %.0f" % (
        longLead[0] + (longLead[1], SI.BeamPart["LeadLength"]))
    nb = len(lib_beams) + len(cart_beams)
    reach = PigtailReach(g)           # ADDED (#502): the 826 extensions each library-tower element's pigtail needs
    nExt = sum((3 if k[1] == "Rx" else 2) * v[2] for k, v in reach.items())
    bp = SI.BeamPart
    electrics = [
        ["Electrics", "Stepper driver TB6600, U axis", 1, "", "", 1, "pcs", "96 x 68 x 28 mm (measured)", "-", "bought",
         "same model as the seven on hand", "TB6600", "CHOSEN", "ADR-0022",
         "eighth driver on the drivers' rail, fuse F2-12, set to 0.5 A (SI.AxisMap); also a line of "
         "docs/wiring/bom_frame.csv: order it once. The I axis reuses today's A (I) TB6600"],
        ["Electrics", "Motor cable, shielded, 4 conductors and drain", 1, 1, "", 2, "cut piece",
         "U %s mm, I %s mm (path x %.2f)" % (BomMm(mLen["U"]), BomMm(mLen["I"]), CableSlack), "-", "bought", "-", "-",
         "ASSUMED", "no issue yet (control box lead)",
         "motor to the GX16-5 at the ULM grommet (SI.CablePaths); " + SI.ShieldRule],
        ["Electrics", "Inline connector pair GX16-5, motor pigtail", 1, 1, "", 2, "mated pairs",
         "about %s across, %s mated (ASSUMED)" % tuple(BomMm(v) for v in SI.Pigtail["MotorConnectorEnvelope"]), "-",
         "bought", "-", SI.Pigtail["MotorConnector"], "ASSUMED", "ADR-0029: the owner confirms GX16-5",
         "pin 5 the shield drain; the box side is a %s mm pigtail from ULM; mated pair parks at P-ULM" %
         BomMm(SI.Pigtail["Length"])],
        # CHANGED (#387): chosen and placed (SI.BeamPart, SI.BeamPlaces)
        ["Electrics", "Beam sensor, %s" % bp["Name"], len(lib_beams), len(cart_beams), "", nb, "pairs",
         "elements moved into printed holders (CAD 15-50), leads %s mm" % BomMm(bp["LeadLength"]), "-", "bought",
         bp["Vendor"], bp["PartNumber"], "CHOSEN", "-",
         "$%.2f a pair (adafruit.com, read 2026-12-05); %s to %s V, %s, response under %.0f ms, about %.0f mm bare; %s "
         "(SI.BeamPins); each beam is a chord across its own column with both ends on the column's near side "
         "(SI.BeamPlaces); %s; %s" % (bp["PriceEach"], bp["Supply"][0], bp["Supply"][1], bp["Output"],
                                      bp["ResponseMs"], bp["RangeBare"], pins, SI.BeamWiring["Supply"],
                                      SI.BeamWiring["Sense"])],
        # ADDED (#376, coordinator 2026-12-05): D's optional beam, from SI.BeamPins, is not to be ordered: PR #377 (the
        # control box DIN nest) leaves 4.3 mm on the field rail where its 3-pole block needs 10.5 mm
        ["Electrics", "Beam sensor for D, optional (with its cable, pull-up and block)", "", "", "", 0, "pcs",
         "not chosen", "-", "-", "-", "-", "OPEN", "a new issue to the control box lead, if D's beam is required",
         "%s; not ordered: per PR #377 (control box DIN nest, open) its 3-pole terminal block (10.5 mm) no longer fits the "
         "field rail, which has 4.3 mm left; the control box lead keeps D's beam optional with no block" % ", ".join(
             "%s pin %d" % (k, SI.BeamPins[k]["Pin"]) for k in opt_beams)],
        # CHANGED (#502): LibraryB's and C's beam cables stay Belden 8771; LibraryA's is the 6-conductor cable that also
        # carries the emitters' switched feed (SI.BeamCables)
        ["Electrics", "Beam cable, shielded, 3 x 22 AWG and drain, 5.06 mm OD", 1, len(cart_beams), "",
         1 + len(cart_beams), "cut piece", "B %s mm from L-J, B1 and B2 %s mm each from the top of C's riser, to UL "
         "(paths x %.2f); order %d ft by the foot" % (
             BomMm(bLen["BeamLib"]), BomMm(bLen["C"]), CableSlack,
             int(math.ceil((bLen["BeamLib"] + 2 * bLen["C"] + (1 + len(cart_beams)) * BeamBoxSide) / 304.8)) + 1) +
         " (with %s mm each inside the box to P-UL, ASSUMED, and 1 ft spare)" % BomMm(BeamBoxSide),
         "copper, foil shield", "bought",
         "Belden (Digi-Key 135-877106010000-DS-ND, by the foot)", "8771", "CHOSEN", "-",
         "LibraryB, CB1 and CB2 into UL (SI.CableEntries, 4 at most), plus the box side to P-UL; the strip side has no "
         "inline connector. LibraryB's lands in its junction board's screw block at L-J (SI.JunctionBoards RB, a "
         "0.34 mm2 ferrule on each conductor); C's receivers' own leads (%s mm) splice to theirs at the top of C's "
         "riser (longest lead %s mm, %s %s); " % (
             BomMm(bp["LeadLength"]), BomMm(longLead[1]), longLead[0][0], longLead[0][1]) + SI.ShieldRule],
        ["Electrics", "Beam cable A, shielded, 6 x 22 AWG and drain, %s mm OD" % BomMm(SI.BeamCables["LibraryA"]["OD"]),
         1, "", "", 1, "cut piece", "%s mm from L-J to UL (path x %.2f); order %d ft by the foot (with %s mm inside the "
         "box to P-UL, ASSUMED, and 1 ft spare)" % (
             BomMm(bLen["BeamLib"]), CableSlack, int(math.ceil((bLen["BeamLib"] + BeamBoxSide) / 304.8)) + 1,
             BomMm(BeamBoxSide)),
         "copper, foil shield", "bought", "Encore Wire (Digi-Key %s, by the foot)" % SI.BeamCables["LibraryA"]["DigiKey"],
         "C0763A.41.10", "CHOSEN", "control box lead, 2026-12-09 (#502, #504)",
         "LibraryA's cable: %s; signal A and its 0 V on adjacent conductors; a 0.34 mm2 ferrule on each landed "
         "conductor; the Encore datasheet is OWED (Digi-Key attributes read 2026-12-09); " % (
             SI.BeamCables["LibraryA"]["Conductors"]) + SI.ShieldRule],
        # CHANGED (#502): the library beams' pull-ups are on their junction boards (SI.BeamPigtail Board); C's two
        # keep today's scheme
        ["Electrics", "Pull-up resistor 4.7 k, beam input", "", len(cart_beams), "", len(cart_beams), "pcs", "-", "-",
         "bought", "-", "-", "CHOSEN", "#483 (control box lead, 2026-12-09)",
         "C's two receivers: each 4.7 k from the receiver's output to its 5 V at the receiver end, soldered into C's "
         "splice at the top of C's riser, so an open line reads broken against #483's 47 k pull-down at the Mega (without "
         "it B1 and B2 read broken always and every G28 A is refused); the library beams' 4.7 k is on their junction "
         "boards (#502); none for D's optional beam (its own line)"],
        ["Electrics", "Pluggable terminal block, beam cables at P-UL", len(lib_beams), len(cart_beams), "", nb,
         "3-pole sets", "plug about %s x %s mm" % tuple(BomMm(v) for v in SI.Pigtail["BeamPlug"]), "-", "bought", "WAGO",
         "2020-1201", "CHOSEN", "ADR-0031",
         "inside the box behind UL, one pole per conductor: %s (so LibraryA needs 2 more poles than its 3-pole set: the "
         "control box lead carries them into #391 and #504, with the field rail's room); chosen by the control box lead "
         "(ADR-0031: fit one on the "
         "field rail before buying, its height is not checked) and ordered on the control box's list, not this one" %
         SI.BeamWiring["Poles"]],
        # ADDED (#387): what the beams need beside the pairs and the cable
        # CHANGED (#502): only C's two receivers keep a solder splice (3 joints each, at the top of C's riser); the
        # library side is plugged (SI.BeamPigtail): no solder
        ["Electrics", "Splices, C's receiver leads to their beam cables: solder and heat-shrink", "",
         3 * len(cart_beams), "", 3 * len(cart_beams), "joints", "-", "-", "in house", "-", "-", "ASSUMED", "-",
         "3 per C receiver at the top of C's riser, as today; they move to a junction on the spine's -x face in the C "
         "lift-out issue (storage lead, 2026-12-09, #502). Every emitter is on the switched emitter bus at L-J (%s)" % (
             "; ".join("%s from %s" % (k, b["EmitterFeed"]) for k, b in SI.BeamPlaces.items()))],
        # ADDED (#502): the library side's plugged pigtails and junction boards (SI.BeamPigtail, SI.JunctionBoards)
        ["Electrics", "Extension jumper wire, 0.1 in female to male, 150 mm, 28 AWG", nExt, "", "", nExt, "wires",
         "150 mm", "-", "bought",
         "Adafruit (Digi-Key %s, a pack of %d)" % (SI.BeamPigtail["Ext"]["DigiKey"], SI.BeamPigtail["Ext"]["Pack"]),
         SI.BeamPigtail["Ext"]["PartNumber"], "CHOSEN", "#502",
         "between each library-tower element's pins and its 3894, one per conductor (3 a receiver, 2 an emitter) and "
         "per extension its path needs (Beam junction check: %s); %s" % (
             ", ".join("%s %s %d" % (k[0], k[1], v[2]) for k, v in sorted(reach.items())),
             SI.BeamPigtail["Ext"]["Note"])],
        ["Electrics", "Board link plug, JST PH 3-pin plug-to-plug, 100 mm, 22 AWG", 2, "", "", 2, "pcs", "100 mm", "-",
         "bought", "Adafruit (Digi-Key %s)" % SI.BeamPigtail["LinkPlug"]["DigiKey"],
         SI.BeamPigtail["LinkPlug"]["PartNumber"], "CHOSEN", "#502 review",
         "E1 to E2 and E2 to E3: one plug in the board's north jack, the other in the link's 4046 (whose socket is a "
         "cable plug's mate, not a board jack's); " + SI.BeamPigtail["LinkPlug"]["Note"]],
        ["Electrics", "Wire ferrule 0.34 mm2 (22 AWG), insulated", 8, "", "", 8, "pcs", "-", "-", "bought", "-", "-",
         "ASSUMED", "control box lead, 2026-12-09 (#502)",
         "on each cable conductor landed at L-J: LibraryA's 5 and LibraryB's 3; their fit in the 2.54 mm screw block is "
         "OWED until a board is in hand"],
        ["Electrics", "Cable tie, nylon, 2.5 mm, beam leads to their mounts, the head plate and C's tube",
         2 * len(SI.BeamEndsOn["LibraryTower"]), 2 * len(SI.BeamEndsOn["CartridgeTower"]), "",
         2 * (len(SI.BeamEndsOn["LibraryTower"]) + len(SI.BeamEndsOn["CartridgeTower"])), "pcs", "-", "nylon", "bought",
         "-", "-", "ASSUMED", "-", "two per lead, not placed (SI.BeamLeadTies names the supports)"],
        ["Electrics", "Black vinyl tape, beam slits", 1, "", "", 1, "roll", "-", "vinyl", "bought", "-", "-", "ASSUMED",
         "-", SI.BeamHolder["SlitMaking"]],
        ["Electrics", "Two-part epoxy, beam saddles on C's tube", "", 1, "", 1, "pack", "-", "-", "bought", "-", "-",
         "ASSUMED", "-", SI.BeamSaddle["Bond"] + "; may also fill the cartridge spigot's gap (#436: an extra, not a "
                                                  "load path)"],
    ]

    rows += [boughtRows[k] for k in BomBoughtOrder if BomBought[k][0] == "Drive"]
    rows += beltRows
    rows += [boughtRows[k] for k in BomBoughtOrder if BomBought[k][0] == "Guides"]
    rows += [boughtRows[k] for k in BomBoughtOrder if BomBought[k][0] == "Structure"]
    rows += [boughtRows[k] for k in BomBoughtOrder if BomBought[k][0] == "Library cages"]     # ADDED (#482, review)
    rows += madeRows + notDrawn + fastRows
    rows += [boughtRows[k] for k in BomBoughtOrder if BomBought[k][0] == "Cable hardware"] + cableHw
    rows += electrics + spares
    # ADDED (#482, review): every BomBought line is emitted once (a group no rows[] line names drops its parts)
    emitted = [r for r in rows if any(r is boughtRows[k] for k in boughtRows)]
    assert len(emitted) == len(boughtRows), "BoM: BomBought groups not emitted: %s" % sorted(
        set(BomBought[k][0] for k in boughtRows if not any(r is boughtRows[k] for r in rows)))
    for r in rows:
        assert len(r) == len(BomCols) - 1, "BoM: row %s has %d values" % (r[1], len(r))
        for v in r:
            str(v).encode("ascii")
    return rows


# ---------------------------------------------------------------------------------------------------- part files (#427)
# ADDED (#427): what a shop needs beside each part's solid, so every tower part can be quoted and made from the repo:
#   - the part STEP as the shop gets it (ShopShape): a laser part keeps only the holes SendCutSend's laser can cut (round,
#     across the sheet, at least the sheet's thickness: the coordinator's reading of its rule, 2026-12-08); every other
#     hole is left out of the file and drilled in house from the part's template; a bearing seat is an undersize pilot
#     (PilotAllow on diameter, PilotShort short of a blind seat's floor) that the owner finishes on the mill; a part for
#     SendCutSend CNC (15-11) has its tapped holes at the thread's major diameter, as SendCutSend's billet tapping asks;
#   - a notes file, <stem>_holes.txt: every hole with its place in the STEP's frame, its size, depth, thread, the screw it
#     takes and what makes it (laser, drill, tap, countersink, mill), and the part's fits;
#   - a drawing, <stem>_drawing.pdf (a machined, stock or welded part: three views, the hole table, the fits), or a 1:1
#     template, <stem>_template.pdf (a laser part with holes made in house: the sheet's face with a centre cross on
#     each, to print at 100 % and centre-punch).
# The seats (ISO 286-2 H7: 22 is +0.021/0, 16 is +0.018/0) and their depths come from the model; the fits are the
# storage lead's (#427: outer ring stationary, light radial load).
SeatFits = {"BearingCarrier": (22.0, "F608-2Z outer ring (flanged, McMaster 57155K629)",
                               "through, the flange on the cavity face (#481)"),
            # CHANGED (#496): the laser shaft plate 15-113 in 15-16's place, the seat lasered as the 21.75 pilot
            "ShaftBlockLib": (22.0, "608-2Z outer ring (the floating bearing: it slides in the seat)",
                              "through; ream 22 H7 from the 21.75 pilot, in the 15-31 set-up (#496)"),
            "LibIdlerCheek": (16.0, "625-2Z outer ring", "through"),
            "LibIdlerCheekPlain": (16.0, "625-2Z outer ring", "through")}
H7Up = {22.0: 0.021, 16.0: 0.018}      # ISO 286-2, H7 upper deviation for 18..30 and 10..18 (lower deviation 0)
# ADDED (#480, C1; coordinator and storage lead 2026-12-09): a laser STEP has two face levels along the sheet's normal
# (its two faces), so a laser-only vendor cuts what it gets. A laser part with a feature that stops inside the sheet
# (the library tabs' rack pocket, #439) ships as its through profile (ThroughProfile) and the feature is an in-house
# mill step in its notes, its template and docs/storage/ASSEMBLY.md. The pocket stays in the model and in every check:
# the rack bears in shear on the pocket's end walls (the #439 load path, the Joints rows), never in friction under the
# clamp screws. Main() fails any laser STEP with a third face level (LaserLevels)
# CHANGED (#497, coordinator ruling CS3.4): none. Tab A has no pocket (LA TabAShift) and tab B is printed with its
# pocket (15-22, PET-CF)
MillSteps = {}


def RackWall(t):
    """ADDED (#480, C1): the library rack's ends on the tab pocket's end walls under the run pull t (N): the whole pull
    on one wall, RackEnd thick, the pocket's width long, RackT tall, the load at its mid-height; returns (width, the
    rack end's bearing, the wall's root shear, its bending, the 6061 allowable, ok). Tab B (6061) is the weaker."""
    wW = LA["RackY"][1] - LA["RackY"][0]
    sBr = t / (LA["RackT"] * wW)
    sSh = t / (LA["RackEnd"] * wW)
    sBe = t * LA["RackT"] / 2 / (wW * LA["RackEnd"] ** 2 / 6)
    alW = LA["SPetgST"]         # CHANGED (#497): tab B is printed PET-CF (6061 before)
    return wW, sBr, sSh, sBe, alW, sBr <= LA["SPetgST"] and sSh <= 0.58 * alW and sBe <= alW


def MillStepText(key, it):
    """ADDED (#480, C1): the mill step of a MillSteps part in its STEP's frame (the model's pocket, LA RackT, RackY,
    RackEnd, TabH)."""
    bb = it.Shape.BoundBox
    zc = (bb.ZMin + bb.ZMax) / 2
    if key == "LibTabA":
        x0, x1, face = 0.0, LA["RackT"], "-x"
    else:
        x0, x1, face = bb.XLength - LA["RackT"], bb.XLength, "+x"
    y0, y1 = LA["RackY"][0] - bb.YMin, LA["RackY"][1] - bb.YMin
    z0, z1 = zc - LA["TabH"] / 2 + LA["RackEnd"] - bb.ZMin, zc + LA["TabH"] / 2 - LA["RackEnd"] - bb.ZMin
    wy = lambda w: "open" if w < 0.01 else "a %.2f wall" % w     # noqa: E731
    return ("%s: mill a pocket %.1f (y) x %.1f (z), %.2f deep from the %s face (x %.2f..%.2f), over y %.2f..%.2f "
            "(at -y %s, at +y %s) and z %.2f..%.2f: end walls %.1f thick at both z ends, "
            "square-cornered or relieved at the floor corners; +0.1/0 on the 22.0 length so the rack seats on both end "
            "walls (the load path, #439). The 15-69 rack bears on these walls in shear; the clamp screws only hold it "
            "down. Mill the pocket first, then drill and tap the clamp screws' holes (H1, H2) from the pocket's floor. "
            "About 30 min on the knee mill with a 6 mm end mill (from the 12-09 tower teardown)." % (
                MillSteps[key], y1 - y0, z1 - z0, LA["RackT"], face, x0, x1, y0, y1, wy(y0), wy(bb.YLength - y1),
                z0, z1, LA["RackEnd"]))


def ThroughProfile(sh):
    """ADDED (#480, C1): a sheet part's through profile: the larger of its two sections just inside its faces along
    the sheet's normal, extruded over the full thickness."""
    n = SheetNormal(sh)
    sa, sb = _SheetSpan(sh, n)
    best = None
    for d_ in (sa + 0.05, sb - 0.05):
        ws = sh.slice(n, d_)
        fc = Part.makeFace(ws, "Part::FaceMakerBullseye")
        if best is None or fc.Area > best[0].Area:
            best = (fc, d_)
    fc = best[0].copy()
    fc.translate(n * (sa - best[1]))
    return fc.extrude(n * (sb - sa))


def LaserLevels(sh):
    """ADDED (#480, C1; reviewer fix): the face levels of a laser STEP along its sheet's normal only (planes normal to
    it), so the cylinder and cone faces of lasered holes cannot trip the gate."""
    n = SheetNormal(sh)
    lv = set()
    for fc in sh.Faces:
        if fc.Surface.__class__.__name__ != "Plane" or not _Parallel(fc.normalAt(0, 0), n):
            continue
        lv.add(round(fc.CenterOfMass.dot(n), 2))
    return sorted(lv)
ClearCoarse = {"M2": 2.6, "M2.5": 3.1, "M3": 3.6, "M4": 4.8, "M5": 5.8}      # ISO 273 coarse (from memory of the standard)
LaserVendorTap = {"M2": 1.66, "M3": 2.60, "M4": 3.41, "M5": 4.32}   # SendCutSend sheet tapping (services/tapping, 2026-12-08)
BilletTap = {"M3": 3.0, "M4": 4.0, "M5": 5.0}                   # SendCutSend billet (CNC) tapping: draw the major diameter
# ADDED (#473; owner 2026-12-08: "keep the SCS taps"): which tapped holes SendCutSend taps. Read 2026-12-08:
# - sendcutsend.com/services/tapping, sheet: "Model your hole at the size listed below for the tap you want" (M2 1.66,
#   M3 2.60, M4 3.41, M5 4.32: LaserVendorTap), which it resizes to its drill; "Tapping direction is perpendicular to
#   the main surface only" (no edge taps); thread depth at most 3 x the tap diameter (ScsTapDepthD).
# - the material pages' TAPPING SPECIFICATIONS, per thickness (sendcutsend.com/materials/6061-aluminum and
#   /materials/mild-steel, A36/1008): the smallest tap, "Tapping Min Hole to Edge" (the hole's centre stands at least
#   "Tap hole size/2 +" it from the material's edge) and "Min Flat Part Size Tapping" 0.949 x 1.5 in for every thickness
#   (ScsSheetTap, ScsTapMinPart). Keyed by the nominal thickness in inches: (the smallest metric tap's diameter, the
#   tap hole to edge in inches). 6061 .125's smallest is 1-64 (under M2).
# - billet (CNC), the same tapping page and sendcutsend.com/guidelines/cnc-machining: holes drawn at the listed size,
#   M3 3.000, M4 4.000, M5 5.000 (BilletTap: the major diameter, "simple holes"); "Keep tapped hole centers at least
#   1.5x the tap diameter from any part edge or shoulder" (ScsTapEdgeD; reported, not gated: SendCutSend's CNC tapping
#   panel accepted 15-11's, 15-16's and 15-31's tapped holes, some under it, in #461's quote); thread at most 3 x d.
# - nothing on stock tube, bar or angle: those are in-house parts (the spine tubes' rail holes among them).
# A laser hole SendCutSend taps also goes through the sheet's blank (a laser cuts through): a blind one is in house.
# The tap hole's distance to the edge is taken to every other face of the part, holes included (CentreDist).
ScsSheetTap = {"6061": {0.125: (2.0, 0.038), 0.187: (2.0, 0.056), 0.250: (2.5, 0.075)},
               "steel": {0.074: (2.0, 0.022), 0.135: (2.0, 0.041), 0.187: (2.0, 0.056), 0.250: (2.5, 0.075),
                         0.375: (6.0, 0.113)}}
ScsTapMinPart = (0.949 * 25.4, 1.5 * 25.4)
# ADDED (#473, review; storage lead 2026-12-08: MIC-6 primary): the two soles are MIC-6 cast plate; its page
# (sendcutsend.com/materials/mic-6-cast-aluminum, read 2026-12-08) gives at .250 in: smallest tap 4-40 (M3 is larger),
# tap hole to edge .075 in, the same least part, "Min hole size" .060 in
ScsSheetTap["mic6"] = {0.250: (3.0, 0.075)}
# ADDED (#496): 6061 .375 (sendcutsend.com/materials/6061-aluminum, .375 selected, read by builder #461 on 2026-12-09):
# least hole-to-edge .113 in; its smallest tap was not read (15-113 has no tapped hole), 6.0 as steel .375's, ASSUMED
ScsSheetTap["6061"][0.375] = (6.0, 0.113)
# ADDED (#473, storage lead: the nut's clearance hole one SendCutSend's laser can cut): the material pages' "Min hole
# size" (in), per nominal thickness, read 2026-12-08 (sendcutsend.com/materials/6061-aluminum, /materials/mild-steel);
# ASSUMED until #461's quote confirms. Used for the nut joints' holes only (the other clearance holes keep ClearDia's
# rule: lasered at the sheet's thickness or more)
# ADDED (#497): 6061 .063 (Recommended Min hole size .025 in) and mild steel .059 (Min hole size .023 in), read
# 2026-12-09 from the same pages; SendCutSend stocks no .060 mild steel, so tab A's lip is .059 (1.50)
ScsMinHole = {"6061": {0.063: 0.025, 0.125: 0.050, 0.187: 0.075, 0.250: 0.088, 0.375: 0.085}, "mic6": {0.250: 0.060},
              "steel": {0.059: 0.023, 0.074: 0.028, 0.135: 0.051, 0.187: 0.070, 0.250: 0.095, 0.375: 0.188}}


def ScsLaserHole(key, sh, dia):
    """ADDED (#473): True if SendCutSend's laser cuts a hole this size in this sheet part (ScsMinHole)."""
    mat = ScsMaterial(key)
    if mat is None or BomMadeVendor.get(key, "") != "SendCutSend" or PartProcess(key) != "laser":
        return False
    t = PartThick(key, sh) / 25.4
    tin = min(ScsMinHole[mat], key=lambda x: abs(x - t))
    return abs(tin - t) <= 0.006 and dia >= ScsMinHole[mat][tin] * 25.4 - 1e-6


def LaserBore(key, sh, rec):
    """ADDED (#480, C3; coordinator ruling 2026-12-09): True if the laser cuts this hole's round bore. Gated per hole: a
    clearance hole (clear, nut) or the through pilot of a countersink or counterbore (its clearance), along the sheet's
    normal, at least SendCutSend's least hole for the part's material and thickness (ScsMinHole; it replaces the rule
    "at least the sheet's thickness", which stays for a laser part SendCutSend does not cut). Never a tapped hole, a
    pilot for a self-tapping screw or a hole with a fit (a bearing seat): those keep their own rules. The 9.53 steel
    parts' 3.4 holes stay in house by this rule (.375 steel's least hole is .188 in = 4.78). A countersink or
    counterbore on a lasered pilot is made in house (90 deg countersink bit), never ordered from SendCutSend."""
    if rec["op"] == "sqnut":        # ADDED (#497): a window and slot in the profile, gated by Main()'s web check
        return PartProcess(key) == "laser"
    if PartProcess(key) != "laser" or rec["op"] not in ("clear", "nut", "headwin", "csk", "cbore") or not rec["thru"]:
        return False
    if not _Parallel(rec["f"].D, SheetNormal(sh)):
        return False
    mk = (key, rec["f"].Label, rec["f"].Size, tuple(round(x, 2) for x in rec["entry"]), AxisName(rec["f"].D))
    if mk not in _LaserBoreMemo:
        _LaserBoreMemo[mk] = _LaserBore(key, sh, rec)
    return _LaserBoreMemo[mk]


_LaserBoreMemo = {}


def _LaserBore(key, sh, rec):
    dia = 2 * rec["r"]
    if key in SeatFits and abs(dia - SeatFits[key][0]) < 0.01:
        return False
    if BomMadeVendor.get(key, "") == "SendCutSend" and ScsMaterial(key) is not None:
        # CHANGED (#480, #461's requote of 12-09): and the hole keeps SendCutSend's instant-quote web (ScsWebMin)
        return ScsLaserHole(key, sh, dia) and \
            CentreDist(rec["f"], sh, rec["s0"], rec["s0"] + rec["depth"]) - rec["r"] >= ScsWebMin(key, sh) - 1e-6
    return dia >= PartThick(key, sh) - 1e-6


def ScsWebMin(key, sh):
    """ADDED (#480; coordinator 2026-12-09, from #461's requote): the least web SendCutSend's instant quote takes
    from a laser cut (a hole or an inner cut) to the outline or to another cut, in mm: its material page's "Tapping
    Min Hole to Edge" per thickness (ScsSheetTap), 0.056 in up to .187 and 0.075 in at .250 in 6061 and steel. A
    file under it goes to SendCutSend's manual review ("Hole-to-Edge Bridging"), which can delay the order. 0 for a
    part SendCutSend does not cut."""
    mat = ScsMaterial(key)
    if mat is None or BomMadeVendor.get(key, "") != "SendCutSend" or PartProcess(key) != "laser":
        return 0.0
    t = PartThick(key, sh) / 25.4
    tin = min(ScsSheetTap[mat], key=lambda x: abs(x - t))
    return ScsSheetTap[mat][tin][1] * 25.4


class _AxisLine:
    """ADDED (#480): an axis line in CentreDist's form (P0, D) for a round face group of HoleGroups."""
    def __init__(self, g_):
        self.P0, self.D = g_["p"], g_["d"]


def GroupWeb(sh, g_, r, s0, s1):
    """ADDED (#480): the web from a round face group's cut at radius r (s0..s1 along its axis) to the part's nearest
    other face (CentreDist from its axis, less r)."""
    return CentreDist(_AxisLine(g_), sh, s0, s1) - r


SeatPilot = {}      # ADDED (#480): the pilot diameter each SeatFits part's STEP has (ShopShape)


def _SheetSpan(sh, d):
    """ADDED (#480): the part's extent along the unit axis d (absolute, as _Plug's positions)."""
    bb = sh.BoundBox
    ss = [V(x, y, z).dot(d) for x in (bb.XMin, bb.XMax) for y in (bb.YMin, bb.YMax) for z in (bb.ZMin, bb.ZMax)]
    return min(ss), max(ss)
ScsTapEdgeD = 1.5
ScsTapDepthD = 3.0
_ScsMemo = {}


def ScsMaterial(key):
    """ADDED (#473): the tapping list's material of a part, from its file name: 6061, mic6, steel (mild steel, 1018)
    or None."""
    stem = PartFiles[key]
    if "_MIC-6_" in stem:
        return "mic6"
    if "_6061_" in stem:
        return "6061"
    if "_mild_steel_" in stem or "_steel_" in stem or "_1018_" in stem:
        return "steel"
    return None


def CentreDist(f, sh, s0, s1):
    """ADDED (#473): the least distance from a hole's axis (s0..s1 along it) to any face of the part but the hole's own
    (a cylinder or cone on its axis) and the faces across the axis (HoleWall's rule, from the centre)."""
    seg = Part.LineSegment(f.P0 + f.D * s0, f.P0 + f.D * s1).toShape()
    bb = seg.BoundBox
    bb.enlarge(30.0)
    best = 99.0
    for fc in sh.Faces:
        if not bb.intersect(fc.BoundBox):
            continue
        su = fc.Surface
        nm_ = su.__class__.__name__
        if nm_ == "Plane" and _Parallel(su.Axis, f.D):
            continue
        if nm_ in ("Cylinder", "Cone"):
            a_, c_ = su.Axis, (su.Center if nm_ == "Cylinder" else su.Apex)
            off = (c_ - f.P0) - f.D * (c_ - f.P0).dot(f.D)
            if _Parallel(a_, f.D) and off.Length < 0.05:
                continue
        best = min(best, seg.distToShape(fc)[0])
    return best


def ScsTap(key, sh, rec):
    """ADDED (#473): (True, why) if SendCutSend taps this tapped hole of part 'key' (shape sh, record rec of
    HoleRecords), else (False, why not). See ScsSheetTap."""
    f = rec["f"]
    mk = (key, f.Label, f.Size, round(rec["s0"], 2), tuple(round(x, 2) for x in (rec["entry"] - V(
        sh.BoundBox.XMin, sh.BoundBox.YMin, sh.BoundBox.ZMin))), AxisName(f.D))
    if mk in _ScsMemo:
        return _ScsMemo[mk]
    d = float(f.Size[1:])
    vendor, proc = BomMadeVendor.get(key, ""), PartProcess(key)
    res = None
    cd = CentreDist(f, sh, rec["s0"], rec["s0"] + rec["depth"])
    if rec["op"] != "tap":
        res = (False, "not a tapped hole")
    elif proc == "machined" and vendor.startswith("SendCutSend (CNC)"):
        th = rec["depth"] if rec["thru"] else rec["thread"]
        if f.Size not in BilletTap:
            res = (False, "SendCutSend's billet tapping has no %s here" % f.Size)
        elif th > ScsTapDepthD * d + 1e-6:
            res = (False, "thread %.1f over SendCutSend's %.0f x d" % (th, ScsTapDepthD))
        else:
            res = (True, "billet: thread %.1f (<= %.0f); centre %.2f from the nearest edge or shoulder%s" % (
                th, ScsTapDepthD * d, cd, " (>= %.2f)" % (ScsTapEdgeD * d) if cd >= ScsTapEdgeD * d - 1e-6 else
                ", under SendCutSend's %.1f x d guideline (%.2f): its tapping panel must accept it at the quote" % (
                    ScsTapEdgeD, ScsTapEdgeD * d)))
    elif proc == "laser" and vendor == "SendCutSend":
        mat = ScsMaterial(key)
        t = PartThick(key, sh)
        tin = min(ScsSheetTap.get(mat, {0.0: None}), key=lambda x: abs(x - t / 25.4))
        bb_ = sorted((sh.BoundBox.XLength, sh.BoundBox.YLength, sh.BoundBox.ZLength))
        if mat is None:
            res = (False, "material not on SendCutSend's tapping list")
        elif abs(tin - t / 25.4) > 0.006:
            res = (False, "%.2f %s: no SendCutSend tapping spec read for it" % (t, mat))
        elif bb_[1] < ScsTapMinPart[0] - 1e-6 or bb_[2] < ScsTapMinPart[1] - 1e-6:
            res = (False, "the part, %.1f x %.1f, is under SendCutSend's least part for tapping, %.1f x %.1f" % (
                bb_[1], bb_[2], ScsTapMinPart[0], ScsTapMinPart[1]))
        elif d < ScsSheetTap[mat][tin][0] - 1e-6:
            res = (False, "%s is under SendCutSend's smallest tap in %.3f in %s (%.1f)" % (
                f.Size, tin, mat, ScsSheetTap[mat][tin][0]))
        elif not _Parallel(f.D, SheetNormal(sh)):
            res = (False, "an edge tap (SendCutSend taps perpendicular to the sheet's face only)")
        elif not rec["thru"]:
            res = (False, "blind (a laser cuts through: SendCutSend taps a sheet's through holes)")
        elif t > ScsTapDepthD * d + 1e-6:
            res = (False, "thread %.2f over SendCutSend's %.0f x d" % (t, ScsTapDepthD))
        elif cd < LaserVendorTap[f.Size] / 2 + ScsSheetTap[mat][tin][1] * 25.4 - 1e-6:
            res = (False, "centre %.2f from the nearest edge or hole, under SendCutSend's tap hole / 2 + %.3f in = %.2f"
                   % (cd, ScsSheetTap[mat][tin][1], LaserVendorTap[f.Size] / 2 + ScsSheetTap[mat][tin][1] * 25.4))
        else:
            res = (True, "sheet: drawn at %.2f, centre %.2f from the nearest edge or hole (>= %.2f), %.2f thick" % (
                LaserVendorTap[f.Size], cd, LaserVendorTap[f.Size] / 2 + ScsSheetTap[mat][tin][1] * 25.4, t))
    else:
        res = (False, {"stock": "a stock part (SendCutSend does not cut or tap stock bar, tube or angle)",
                       "printed": "a printed part", "TBD": "a welded part, made in house"}.get(
            proc, "not a SendCutSend part (%s)" % (vendor or "made in house")))
    _ScsMemo[mk] = res
    return res


# ADDED (#497; coordinator ruling on #497 CS3.3, SendCutSend's countersinking page read 2026-12-09 (sendcutsend.com/
# services/countersinking)): SendCutSend countersinks aluminum only, no steel: 6061 .125 to .750 in and MIC-6 .250 to
# .500 in (ScsCskSpec); the part at least 1 x 4 in (ScsCskMinPart); +-0.015 in; 1 to 2 days more. Its metric sizes are
# 6 / 8 / 10 mm across for M3 / M4 / M5 (DIN 7991, CskMouth). A countersink it makes stays in the part's STEP as drawn
ScsCskSpec = {"6061": (0.125, 0.750), "mic6": (0.250, 0.500)}
ScsCskMinPart = (1.0 * 25.4, 4.0 * 25.4)
ScsCskTol = 0.015 * 25.4


def ScsCsk(key, sh, rec):
    """ADDED (#497): (True, why) if SendCutSend countersinks this countersunk hole of laser part 'key', else (False,
    why not). See ScsCskSpec."""
    f = rec["f"]
    if rec["op"] != "csk":
        return False, "not a countersink"
    if PartProcess(key) != "laser" or BomMadeVendor.get(key, "") != "SendCutSend":
        return False, "not a SendCutSend laser part"
    mat = ScsMaterial(key)
    if mat not in ScsCskSpec:
        return False, "SendCutSend countersinks aluminum only (this part is %s)" % (mat or "not on its list")
    t = PartThick(key, sh) / 25.4
    lo, hi = ScsCskSpec[mat]
    if t < lo - 0.006 or t > hi + 0.006:
        return False, "%.3f in %s is outside SendCutSend's countersinking range %.3f..%.3f in" % (t, mat, lo, hi)
    bb_ = sorted((sh.BoundBox.XLength, sh.BoundBox.YLength, sh.BoundBox.ZLength))
    if bb_[1] < ScsCskMinPart[0] - 1e-6 or bb_[2] < ScsCskMinPart[1] - 1e-6:
        return False, "the part, %.1f x %.1f, is under SendCutSend's least part for countersinking, %.1f x %.1f" % (
            bb_[1], bb_[2], ScsCskMinPart[0], ScsCskMinPart[1])
    if not _Parallel(f.D, SheetNormal(sh)):
        return False, "not across the sheet"
    if f.Size not in SI.ScrewSizes:
        return False, "no SendCutSend countersink size for %s" % f.Size
    return True, "SendCutSend countersink 90 deg, %.1f across (%s DIN 7991)" % (CskMouth(f.Size), f.Size)


def OwnerOps(key, sh, recs):
    """ADDED (#497, owner 2026-12-09: the owner's work is assembly only): every hole operation the owner would make
    in laser part 'key': a hole the laser does not cut, a tap SendCutSend does not make, a countersink SendCutSend does
    not make, a counterbore, a mill step. Returns a list of (hole, why)."""
    out = []
    if PartProcess(key) != "laser":
        return out
    for n, rec in enumerate(recs):
        op = rec["op"]
        hid = "H%d" % (n + 1)
        if op == "tap":
            ok_, why_ = ScsTap(key, sh, rec)
            if not ok_:
                out.append((hid, "%s tapped in house (%s)" % (rec["f"].Size, why_)))
        elif op in ("clear", "nut", "headwin", "csk", "cbore"):
            if not LaserBore(key, sh, rec):
                out.append((hid, "%.1f drilled in house" % (2 * rec["r"])))
            if op == "csk":
                ok_, why_ = ScsCsk(key, sh, rec)
                if not ok_:
                    out.append((hid, "countersunk in house (%s)" % why_))
            if op == "cbore":
                out.append((hid, "counterbored in house (SendCutSend makes no counterbore)"))
        elif op == "pilot":
            out.append((hid, "%.1f pilot drilled in house" % (2 * rec["r"])))
    if key in MillSteps:
        out.append(("mill", MillSteps[key] + " milled in house"))
    return out


# ADDED (#497): laser parts that may keep owner hole work, with the reason (an empty table is the goal; Main() fails
# every OwnerOps entry of a part not listed here)
OwnerHoleAllow = {}


def PartProcess(key):
    """The process token of a part's file name: laser, machined, stock, TBD or printed."""
    stem = PartFiles[key]
    for tok in ("laser", "machined", "stock", "TBD"):
        if stem.endswith("_" + tok):
            return tok
    return "printed"


def PartThick(key, sh):
    """A sheet part's thickness: its name's mm tag, else its thinnest box side."""
    m = re.search(r"_(\d+(?:\.\d+)?)mm_", PartFiles[key])
    if m:
        return float(m.group(1))
    bb = sh.BoundBox
    return min(bb.XLength, bb.YLength, bb.ZLength)


def SheetNormal(sh):
    bb = sh.BoundBox
    return min(((bb.XLength, XP), (bb.YLength, YP), (bb.ZLength, ZP)), key=lambda d: d[0])[1]


def ClearDia(f, extra, it):
    """The clearance hole an entry cuts: the given size, else ISO 273 medium; in a laser part, opened to the sheet's
    thickness where ISO 273 coarse allows it, so the laser cuts it (the rule SendCutSend's laser asks, #430's 4.8).
    CHANGED (#473): the 6061 page's design advice ("Design holes no smaller than material thickness"); its spec table
    lists a smaller "Min hole size" (ScsMinHole), which only the nut joints' holes use (storage lead, ASSUMED until a
    quote confirms; ScsLaserHole). The other clearance holes keep this rule."""
    d = extra or FastData[f.Size]["Clear"]
    if it is not None and it.PartKey and PartProcess(it.PartKey) == "laser" and not extra:
        t = PartThick(it.PartKey, it.Shape)
        if _Parallel(SheetNormal(it.Shape), f.D) and d < t <= ClearCoarse[f.Size]:
            d = math.ceil(t * 10.0) / 10.0
    return d


def AxisName(d):
    for nm, v in (("+x", XP), ("-x", XN), ("+y", YP), ("-y", YN), ("+z", ZP), ("-z", ZN)):
        if (d - v).Length < 1e-6:
            return nm
    return "(%.3f, %.3f, %.3f)" % (d.x, d.y, d.z)


def HoleRecords(it, fasts):
    """ADDED (#427): every hole of the fastener table in one part item: where it enters (model frame), its axis, size,
    the material it runs through (depth), and what it is for."""
    recs = []
    for f in fasts:
        for nm, op, extra in f.Stack:
            if nm != it.Name or op in ("bought",):
                continue
            r = HoleRadius(f, op, extra, it)
            s1 = f.L + HoleExt(f, op, extra)
            sa_ = -extra[1] if op == "headwin" else -1.0      # ADDED (#497): a head window lies behind p0
            ring = _Ax(f.P0, f.D, r + 0.6, sa_, s1).cut(_Ax(f.P0, f.D, r + 0.05, sa_, s1))
            c = ring.common(it.Shape)
            if c.Volume < 1e-3:
                continue
            bb = c.BoundBox
            ss = [(V(x, y, z) - f.P0).dot(f.D) for x in (bb.XMin, bb.XMax) for y in (bb.YMin, bb.YMax)
                  for z in (bb.ZMin, bb.ZMax)]
            s0, s2 = max(-1.0, min(ss)), max(ss)
            if op == "csk":
                s0 = 0.0                    # the flush head's face: the hole starts at p0
            elif op == "cbore":
                s0 = -(extra[1] - 1.0)      # the counterbore's mouth
            rec = dict(f=f, op=op, extra=extra, r=r, entry=f.P0 + f.D * s0, s0=s0, depth=s2 - s0,
                       thru=(op in ("clear", "nut", "sqnut", "headwin", "csk", "cbore", "slot") or s1 > s2 + 0.05),
                       s1=s1)
            if op == "tap":
                rec["thread"] = min(f.L + getattr(f, "ThreadExtra", 0.0), s2) - s0     # CHANGED (#475): ThreadExtra
                # ADDED (#480, C2): a tapped hole of a laser part across the sheet is through when the sheet's material
                # spans it at the hole, whatever the screw's length (SheetThruTap)
                if not rec["thru"]:
                    st_ = SheetThruTap(it, f, r, s0)
                    if st_ is not None:
                        # CHANGED (#480, review): C2's scope is the holes SendCutSend taps; an in-house tap keeps its
                        # blind depth
                        tr_ = dict(rec, thru=True, depth=st_[0] - s0, sheetThru=st_[0] - f.L, exitOnto=st_[1])
                        if ScsTap(it.PartKey, it.Shape, tr_)[0]:
                            rec = tr_
            recs.append(rec)
    return recs


# ADDED (#480, C2): every solid part of the snapshot, (name, shape), set by Main() before the hole records, so a tapped
# hole made through by SheetThruTap reports what its far face opens onto
_ExitParts = []
ExitClear = 1.0     # a through tapped hole's far face: the parts within this past it are named in its notes line
# ADDED (#480, C4): the library beam ends' repeatability gates (the beams check). BeamAimMax: the most one end may turn
# after a knock, deg (ASSUMED: the 2167's beam angle is not published; both ends turning the most still leave the
# receiver well inside a 6 deg cone at the 140 to 150 beam lengths). BeamShiftMax: the most its slit may move in plan,
# mm (ASSUMED: the trip height is set by the plate and does not move; a plan shift only moves the beam's line across a
# 110 mm stack)
BeamAimMax, BeamShiftMax = 3.0, 3.0


def SheetThruTap(it, f, r, s0):
    """ADDED (#480, C2; coordinator and storage lead 2026-12-09): a tapped hole in a laser part, along the sheet's
    normal, whose screw stops inside the sheet, is through when the sheet's material spans the whole thickness round it
    (a ring just outside the hole, from the hole's entry to the far face, is all material), whatever the screw's length.
    Returns (the far face's distance along the axis from p0, the parts within ExitClear past the far face over the
    hole), else None. The screw's tip stays inside the sheet (a tip past the far face was through already), so it lands
    on no part under it (the reviewer's check for 15-26 over the pad arm); a part named here is only where the drill
    comes out."""
    key = it.PartKey
    if not key or PartProcess(key) != "laser" or not _Parallel(f.D, SheetNormal(it.Shape)):
        return None
    bb = it.Shape.BoundBox
    far = max((V(x, y, z) - f.P0).dot(f.D) for x in (bb.XMin, bb.XMax) for y in (bb.YMin, bb.YMax)
              for z in (bb.ZMin, bb.ZMax))
    t = PartThick(key, it.Shape)
    if abs((far - s0) - t) > 0.05 or f.L > far + 0.01:
        return None
    ring = _Ax(f.P0, f.D, r + 0.6, s0 + 0.01, far - 0.01).cut(_Ax(f.P0, f.D, r + 0.05, s0, far))
    if ring.common(it.Shape).Volume < 0.995 * ring.Volume:
        return None
    probe = _Ax(f.P0, f.D, r + 0.5, far + 0.01, far + ExitClear)
    pb = probe.BoundBox
    onto = []
    for nm, sh in _ExitParts:
        if nm == it.Name or not pb.intersect(sh.BoundBox):
            continue
        if probe.common(sh).Volume > 1e-4:
            onto.append(nm)
    return far, onto


def HoleGroups(sh):
    """The part's round holes, grouped by axis line: {key: dict(d=axis, p=point on it, faces=[(kind, r, s0, s1)])}."""
    groups = {}
    for fc in sh.Faces:
        su = fc.Surface
        nm_ = su.__class__.__name__
        if nm_ not in ("Cylinder", "Cone"):
            continue
        u0, u1, v0, v1 = fc.ParameterRange
        p = fc.valueAt((u0 + u1) / 2, (v0 + v1) / 2)
        n = fc.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        a = V(su.Axis).normalize()
        c = V(su.Center if nm_ == "Cylinder" else su.Apex)
        dv = p - c
        dv = dv - a * dv.dot(a)
        if dv.dot(n) >= 0:
            continue                            # a boss, not a hole
        for v_ in (XP, YP, ZP):
            if _Parallel(a, v_):
                a = v_
        off = c - a * c.dot(a)
        key = (round(a.x, 3), round(a.y, 3), round(a.z, 3), round(off.x, 2), round(off.y, 2), round(off.z, 2))
        bb = fc.BoundBox
        ss = [V(x, y, z).dot(a) for x in (bb.XMin, bb.XMax) for y in (bb.YMin, bb.YMax) for z in (bb.ZMin, bb.ZMax)]
        r = dv.Length
        if nm_ == "Cone":           # a cone's largest radius: its farthest vertex from the axis
            rr = []
            for vx in fc.Vertexes:
                w = vx.Point - off
                w = w - a * w.dot(a)
                rr.append(w.Length)
            r = max(rr) if rr else 0.0
        g_ = groups.setdefault(key, dict(d=a, p=off, faces=[], span=0.0, concave=True))
        # ADDED (#480, review of #478): a concave face by the solid itself, not the face's orientation: a point just
        # inside its radius (toward the axis) lies outside the material
        if dv.Length > 1e-6 and sh.isInside(p - V(dv).normalize() * 0.05, 1e-4, False):
            g_["concave"] = False
        g_["faces"].append((nm_, r, min(ss), max(ss)))
        g_["span"] += abs(u1 - u0) if nm_ == "Cylinder" else 2 * math.pi     # ADDED (#478): its arc, OutlineCorner
    return groups


def OutlineCorner(g_):
    """ADDED (#478): whether a round face group is a rounded inner corner of a part's outline (one cylinder arc of a
    quarter turn at most, as the pad's comb notches have), not a hole: a laser cuts it with the outline. CHANGED (#480,
    review of #478): every arc of the group must be concave, tested on the solid (HoleGroups' concave flag), so a
    convex arc (a rounded outer corner or boss) never passes as an inner corner."""
    return g_.get("concave", False) and all(f_[0] == "Cylinder" for f_ in g_["faces"]) and \
        g_["span"] <= math.pi / 2 + 1e-3


def _Plug(g_, r, s0, s1):
    return Part.makeCylinder(r, s1 - s0, g_["p"] + g_["d"] * s0, g_["d"])


def ShopShape(key, sh, recs):
    """ADDED (#427): the part's solid as the shop gets it (see the section's head): (shape, notes)."""
    proc = PartProcess(key)
    notes = []
    out = sh
    groups = HoleGroups(sh)
    if proc == "laser":
        t = PartThick(key, sh)
        n_ = SheetNormal(sh)
        for g_ in groups.values():
            rmin = min(f_[1] for f_ in g_["faces"])
            rmax = max(f_[1] for f_ in g_["faces"])
            s0 = min(f_[2] for f_ in g_["faces"])
            s1 = max(f_[3] for f_ in g_["faces"])
            seat = key in SeatFits and abs(2 * rmin - SeatFits[key][0]) < 0.01
            if seat:
                continue
            if OutlineCorner(g_) and _Parallel(g_["d"], n_):      # ADDED (#478): cut with the outline
                notes.append((g_, "laser"))
                continue
            cone = any(f_[0] == "Cone" for f_ in g_["faces"])
            # ADDED (#473): a hole SendCutSend taps: drawn through at its sheet tap size (LaserVendorTap)
            scs = [rec for rec in recs if rec["op"] == "tap" and _Parallel(rec["f"].D, g_["d"]) and (
                (rec["f"].P0 - g_["p"]) - g_["d"] * (rec["f"].P0 - g_["p"]).dot(g_["d"])).Length < 0.05 and
                   ScsTap(key, sh, rec)[0]]
            # CHANGED (#480): the fastener-table holes on this axis line
            onAx = [rec for rec in recs if _Parallel(rec["f"].D, g_["d"]) and (
                (rec["f"].P0 - g_["p"]) - g_["d"] * (rec["f"].P0 - g_["p"]).dot(g_["d"])).Length < 0.05]
            lb = [rec for rec in onAx if LaserBore(key, sh, rec)]
            if scs:
                f = scs[0]["f"]
                # CHANGED (#480, C2): through the whole sheet (a hole SheetThruTap made through is blind in the model)
                sa_, sb_ = _SheetSpan(sh, g_["d"])
                out = out.fuse(_Plug(g_, rmax + 0.001, s0, s1)).cut(
                    _Plug(g_, LaserVendorTap[f.Size] / 2, min(s0, sa_) - 0.01, max(s1, sb_) + 0.01))
                notes.append((g_, "SendCutSend tap"))
            elif lb and _Parallel(g_["d"], n_):
                # CHANGED (#480, C3): a clearance hole, or the pilot of a countersink or counterbore, at least
                # SendCutSend's least hole (LaserBore): the laser cuts the bore; a countersink or counterbore is filled
                # in the STEP and made in house on the lasered pilot (coordinator 2026-12-09: no SendCutSend
                # countersinking)
                # CHANGED (#497, coordinator ruling CS3.3): a countersink SendCutSend makes (ScsCsk) stays in the STEP
                # as drawn; order the part with countersinking
                scsK = [r_ for r_ in onAx if r_["op"] == "csk" and ScsCsk(key, sh, r_)[0]]
                if scsK and not any(r_["op"] == "cbore" for r_ in onAx):
                    notes.append((g_, "SendCutSend countersink"))
                elif cone or rmax > rmin + 0.01:
                    out = out.fuse(_Plug(g_, rmax + 0.001, s0, s1)).cut(_Plug(g_, rmin, s0 - 0.01, s1 + 0.01))
                    notes.append((g_, "laser pilot"))
                else:
                    notes.append((g_, "laser"))
            elif 2 * rmin < t - 1e-6 or not _Parallel(g_["d"], n_) or cone or any(
                    r_["op"] in ("clear", "nut", "csk", "cbore") for r_ in onAx) or \
                    (g_["span"] >= 2 * math.pi - 1e-3 and GroupWeb(sh, g_, rmin, s0, s1) < ScsWebMin(key, sh) - 1e-6):
                # (the web test is for a full round hole; a slot's round end is part of the profile's cut, which the
                # section gate in Main() checks)
                # CHANGED (#480): a fastener-table hole LaserBore refuses (its web under SendCutSend's), or any other
                # hole under that web, is drilled in house
                out = out.fuse(_Plug(g_, rmax + 0.001, s0, s1))
                notes.append((g_, "in house"))
            else:
                notes.append((g_, "laser"))
        if key in MillSteps:        # ADDED (#480, C1): the through profile; the pocket is an in-house mill step
            out = ThroughProfile(out)
            notes.append((None, "mill step"))
    if key in SeatFits:
        dn = SeatFits[key][0]
        for g_ in groups.values():
            seatF = [f_ for f_ in g_["faces"] if f_[0] == "Cylinder" and abs(2 * f_[1] - dn) < 0.01]
            if not seatF:
                continue
            s0 = min(f_[2] for f_ in seatF)
            s1 = max(f_[3] for f_ in seatF)
            lip = [f_ for f_ in g_["faces"] if f_[0] == "Cylinder" and 2 * f_[1] < dn - 0.01]
            out = out.fuse(_Plug(g_, dn / 2, s0, s1))
            a0, a1 = s0, s1
            if lip:
                if abs(lip[0][3] - s0) < 0.05 or abs(lip[0][2] - s0) < 0.05:
                    a0 = s0 + PilotShort            # the floor (the lip) at s0
                else:
                    a1 = s1 - PilotShort
            # CHANGED (#480): a laser part's pilot stays SendCutSend's web off the outline (the idler cheeks' 625
            # seats: 15.5 left 1.84, under .250's 1.905), so it is drawn smaller, in 0.05 steps. CHANGED (#481): the
            # pilot starts at PilotDia (21.75 for the reamed 22 H7 through seats)
            rp = PilotDia(dn) / 2
            wm = ScsWebMin(key, sh)
            if wm > 0:
                rp = min(rp, math.floor((GroupWeb(sh, g_, 0.0, s0, s1) - wm) * 20.0) / 20.0)
            SeatPilot[key] = 2 * rp
            out = out.cut(_Plug(g_, rp, a0 - (0.01 if not lip else 0.0), a1 + (0.01 if not lip else 0.0)))
            notes.append((g_, "pilot"))
    if BomMadeVendor.get(key, "").startswith("SendCutSend (CNC)"):
        for rec in recs:
            if rec["op"] == "tap" and ScsTap(key, sh, rec)[0]:      # CHANGED (#473): only where SendCutSend taps
                f = rec["f"]
                out = out.cut(_Ax(f.P0, f.D, BilletTap[f.Size] / 2, rec["s0"] - 0.01, rec["s1"]))
                notes.append((None, "billet tap"))
    return out.removeSplitter(), notes


def RecLine(n, rec, bbMin, it, key):
    """One line of a part's hole table: id, entry point in the STEP's frame, axis, what it is, how it is made."""
    f, op = rec["f"], rec["op"]
    e = rec["entry"] - bbMin
    proc = PartProcess(key)
    fd = FastData[f.Size]
    dia = 2 * rec["r"]
    scs = ScsTap(key, it.Shape, rec) if op == "tap" else (False, "")      # ADDED (#473)
    if op == "clear":
        what = "%.1f clearance%s" % (dia, ", through" if rec["thru"] else "")
    elif op == "nut":           # ADDED (#473)
        what = "%.1f clearance, through; an ISO 4032 %s nut on the far face, %.1f from the head" % (
            dia, f.Size, rec["extra"])
    elif op == "headwin":       # ADDED (#497)
        what = "%.1f window for the %s head, through" % (dia, f.Size)
    elif op == "sqnut":         # ADDED (#497)
        a_, l_ = SqNutWin[f.Size]
        what = ("%s window %.1f x %.1f through the part for a DIN 562 %s square nut, its near face %.1f from the head"
                % ("a %.1f slot from the edge past the screw's tip and a" % SqNutSlot[f.Size]
                   if SqNutFrame(f, it)[2] else "a", a_, l_ if SqNutFrame(f, it)[2] else a_, f.Size, rec["extra"]))
    elif op == "csk":
        what = "%.1f clearance, 90 deg countersink to %.2f (%s DIN 7991 flat head flush)" % (dia, CskMouth(f.Size),
                                                                                             f.Size)
    elif op == "cbore":
        what = "%.1f clearance, counterbore %.1f x %.1f deep" % (dia, 2 * rec["extra"][0], rec["extra"][1] - 1.0)
    elif op == "tap" and proc == "machined" and scs[0]:
        # CHANGED (#460, coordinator 2026-12-08, #461's requote): SendCutSend's billet tapping is roll-tapped (form
        # tap): the STEP draws the hole at the major diameter (BilletTap), and the vendor drills it to its own size
        what = "%s x %.1f tapped %s, drawn at the %.1f major diameter, roll-tapped (form tap) by SendCutSend at its own "                "drill%s" % (f.Size, fd["Pitch"], "through" if rec["thru"] else "%.1f deep (full thread)" % rec["thread"],
                            BilletTap[f.Size], "" if rec["thru"] else ", %.1f deep" % (rec["s1"] - rec["s0"]))
    elif op == "tap" and proc == "laser" and scs[0]:       # ADDED (#473)
        what = "%s x %.1f tapped through, drawn at %.2f in the STEP (SendCutSend's sheet tap size; it drills to its " \
               "own size)" % (f.Size, fd["Pitch"], LaserVendorTap[f.Size])
        if rec.get("sheetThru") is not None:      # ADDED (#480, C2)
            what += "; through the sheet (#480), the screw's tip %s, which %s" % (
                "%.2f short of the far face" % rec["sheetThru"] if rec["sheetThru"] > 0.005 else
                "at the far face (the model's length; the bought screw is shorter)", "opens onto %s (assembled; the screw cannot reach it)" % ", ".join(rec["exitOnto"])
                if rec["exitOnto"] else "opens into air")
    elif op == "tap":
        what = "%s x %.1f tapped %s, tap drill %.1f%s" % (
            f.Size, fd["Pitch"], "through" if rec["thru"] else "%.1f deep (full thread)" % rec["thread"], dia,
            "" if rec["thru"] else " x %.1f deep" % (rec["s1"] - rec["s0"]))
    elif op == "pilot":
        what = "%.1f pilot for a self-tapping %s, %.1f deep" % (dia, f.Size, rec["s1"] - rec["s0"])
    else:
        what = "slot (in the part's profile)"
    if proc == "laser":
        # CHANGED (#480, C3): the laser cuts every clearance hole and countersink or counterbore pilot LaserBore allows
        lb = LaserBore(key, it.Shape, rec)
        lz = (op in ("clear", "nut", "sqnut", "headwin") and lb) or (op == "slot")
        how = "laser" if lz else ("in house: drill and tap" if op == "tap" else "in house: drill" + (
            " and countersink" if op == "csk" else (" and counterbore (not on SendCutSend's part)" if op == "cbore"
                                                    else "")))
        if lb and op == "csk" and ScsCsk(key, it.Shape, rec)[0]:      # ADDED (#497)
            how = "laser (the %.1f pilot) and SendCutSend countersink 90 deg to %.1f (order the part with " \
                  "countersinking, #497)" % (dia, CskMouth(f.Size))
        elif lb and op == "csk":
            how = "laser (the %.1f pilot); in house: countersink 90 deg to %.2f (SendCutSend cannot: %s)" % (
                dia, CskMouth(f.Size), ScsCsk(key, it.Shape, rec)[1])
        elif lb and op == "cbore":
            how = "laser (the %.1f pilot); in house: counterbore %.1f x %.1f deep (#480)" % (
                dia, 2 * rec["extra"][0], rec["extra"][1] - 1.0)
        if op == "tap" and IsEdgeTap(f, it):
            how = "in house, on the mill: drill and tap the edge (the edge-tap rule)"
        # CHANGED (#473): who taps each hole
        if op == "tap" and scs[0]:
            how = "SendCutSend tap (sheet tapping; the rule ASSUMED until #461 confirms)"
        elif op == "tap":
            how += " (SendCutSend cannot: %s)" % scs[1]
    elif proc == "printed":
        how = "printed" if op != "tap" else "printed at the tap drill, tapped by hand"
    elif proc == "machined" and op == "tap" and BomMadeVendor.get(key, "").startswith("Xometry"):     # ADDED (#497)
        how = "Xometry: drill and tap per the drawing (%s, %s)" % (f.Size, "through" if rec["thru"] else
                                                                   "%.1f deep" % rec["thread"])
    elif proc == "machined" and op == "tap" and scs[0]:
        how = "SendCutSend tap (CNC roll tap; the rule ASSUMED until #461 confirms): %s, %s" % (
            f.Size, "through" if rec["thru"] else "%.1f deep" % rec["thread"])
    else:
        how = ("in house: " if proc in ("stock", "TBD") or op == "tap" else "") + "drill" + (
            " and tap" if op == "tap" else "") + (" and countersink" if op == "csk" else "") + (
            " (SendCutSend cannot: %s)" % scs[1] if op == "tap" else "")
    return "  H%-3d %8.2f %8.2f %8.2f  %-3s  %s; %s (%s x %.0f %s: %s)" % (
        n, e.x, e.y, e.z, AxisName(f.D), what, how, f.Size, f.L, f.Kind, f.Label)


# ADDED (#458; coordinator and storage lead 2026-12-08, the #461 requote found 15-44 and 15-45's screw access holes in no
# notes file): every round face (cylinder or cone, a hole, bore or arc) of a part's model gets a line in its _holes.txt.
# A face on a fastener-table hole's axis at that hole's own radius (its counterbore's, its countersink's cone) is the
# H line already; a bearing seat is an S line (the Fits section); a carriage's screw access hole is an A line, named
# with the block screw it serves; anything else is a P line with its position, axis, diameter and depth. HoleCoverage()
# assigns the tags; Main() checks that every face of every exported part has one and that every part with a round face
# has a notes file
PartNotesExtra = {
    # ADDED (#458, storage lead): the torques the drawings and notes carry
    "TieBracketP": "Assembly: 2 x M4 x 8 socket head into the cartridge spine's 3.05 wall at 0.4 N.m at most (2.45 of "
                   "thread: a hand over-torque strips it with no warning); the tie's 2 x M3 x 8 at 0.6 N.m.",
    "CartSpine": "Assembly: the StorageTie bracket 15-87's 2 x M4 x 8 into this wall at 0.4 N.m at most (2.45 of thread).",
    "TieBracketN": "Assembly: 2 x M3 x 8 from the head plate's counterbores and the tie's 2 x M3 x 8, each 0.6 N.m.",
}


def _AxisLabel(d):
    for v_, nm in ((XP, "+x"), (YP, "+y"), (ZP, "+z"), (XN, "-x"), (YN, "-y"), (ZN, "-z")):
        if (d - v_).Length < 1e-6:
            return nm
    return "(%.3f, %.3f, %.3f)" % (d.x, d.y, d.z)


def HoleCoverage(key, it, recs):
    """ADDED (#458): every round face of a part's model with its tag (see PartNotesExtra's head). Returns a list of dicts:
    tag (H, S, A, P), n (the H line's number for H and the coaxial H for A), kind, d (axis), p (point on it), r, s0,
    s1."""
    out = []
    groups = HoleGroups(it.Shape)
    for g_ in groups.values():
        coax = []
        for i, rec in enumerate(recs):
            f = rec["f"]
            w = f.P0 - g_["p"]
            if _Parallel(f.D, g_["d"]) and (w - g_["d"] * w.dot(g_["d"])).Length < 0.05:
                coax.append((i, rec))
        merged = {}
        for kind, r, s0, s1 in g_["faces"]:
            k_ = (kind, round(r, 3))
            m = merged.setdefault(k_, [s0, s1])
            m[0], m[1] = min(m[0], s0), max(m[1], s1)
        for (kind, r), (s0, s1) in sorted(merged.items(), key=lambda kv: (kv[1][0], kv[0][1])):
            tag, n = "P", None
            for i, rec in coax:
                rr = [rec["r"]] + ([rec["extra"][0]] if rec["op"] == "cbore" else [])
                if (kind == "Cylinder" and any(abs(r - x) < 0.02 for x in rr)) or (kind == "Cone" and rec["op"] == "csk"):
                    tag, n = "H", i + 1
                    break
            if tag == "P" and key in SeatFits and kind == "Cylinder" and abs(2 * r - SeatFits[key][0]) < 0.02:
                tag = "S"
            if tag == "P" and key in ("CarriageArmC", "CarriageArmD") and abs(r - PC["ScrewAccessR"]) < 0.02 and coax:
                tag, n = "A", coax[0][0] + 1
            out.append(dict(tag=tag, n=n, kind=kind, d=g_["d"], p=g_["p"], r=r, s0=s0, s1=s1,
                            corner=OutlineCorner(g_)))      # ADDED (#478)
    return out


def CoverLines(key, it, cov, bbMin):
    """ADDED (#458): the A, S and P lines of a part's notes (HoleCoverage)."""
    lines, na, np_ = [], 0, 0
    proc = PartProcess(key)
    t = PartThick(key, it.Shape) if proc == "laser" else None
    n_ = SheetNormal(it.Shape) if proc == "laser" else None
    for c in cov:
        if c["tag"] == "H":
            continue
        e = c["p"] + c["d"] * c["s0"] - bbMin
        dia, dep = 2 * c["r"], c["s1"] - c["s0"]
        where = "%7.2f  %7.2f  %7.2f  %s" % (e.x, e.y, e.z, _AxisLabel(c["d"]))
        if c["tag"] == "A":
            na += 1
            lines.append("  A%-3d %s   %.1f screw access hole, %.1f deep: through the web's root, coaxial with H%d "
                         "(drive its screw through it); drill from the plate's outer face" % (na, where, dia, dep, c["n"]))
        elif c["tag"] == "S":
            # CHANGED (#481 review): a seat open at both ends (no material just past either end, between its bore
            # and a lip's hole) is a through bore and says so
            pr_ = c["d"].cross(ZP) if abs(c["d"].z) < 0.9 else c["d"].cross(XP)
            pr_.normalize()
            pq_ = c["d"].cross(pr_)
            thru = True
            for s_ in (c["s0"] - 0.2, c["s1"] + 0.2):
                for u_ in (pr_, -pr_, pq_, -pq_):
                    if it.Shape.isInside(c["p"] + c["d"] * s_ + u_ * (c["r"] - 0.6), 1e-6, True):
                        thru = False
            if thru:
                lines.append("  S    %s   %.1f H7 seat, through (%.1f long) (Fits below)" % (where, dia, dep))
            else:
                lines.append("  S    %s   %.1f H7 seat, %.1f deep (Fits below)" % (where, dia, dep))
        else:
            np_ += 1
            if c["kind"] == "Cone":
                what = "%.2f cone (a chamfer or countersink's widest), %.1f long" % (dia, dep)
            elif c.get("corner") and proc == "laser":        # ADDED (#478)
                what = "%.2f arc: a round inner corner of the outline (r %.2f), %.1f long" % (dia, c["r"], dep)
            else:
                what = "%.2f round hole, bore or arc, %.1f long" % (dia, dep)
            if proc == "laser":
                lz = c["kind"] == "Cylinder" and _Parallel(c["d"], n_) and (dia >= t - 1e-6 or c.get("corner"))
                how = "laser (in the STEP)" if lz else "in house (from the template)"
            elif proc == "printed":
                how = "printed (in the STEP)"
            else:
                how = "made as the STEP draws it"
            lines.append("  P%-3d %s   %s; %s" % (np_, where, what, how))
    return lines


def NotesCoverCheck(key, it, lines, cov):
    """ADDED (#458): read a part's notes text back: every round face (HoleCoverage) has its line: an H face the H line of
    its number; an A, S or P face a line of that tag at its entry point (the STEP's frame, 0.01), axis and diameter
    (0.06). Returns the faces with no line."""
    bb = it.Shape.BoundBox
    bbMin = V(bb.XMin, bb.YMin, bb.ZMin)
    hs = set(int(m.group(1)) for m in (re.match(r"^\s+H(\d+)\s", l_) for l_ in lines) if m)
    rows = []
    for l_ in lines:
        m = re.match(r"^\s+([ASP])\d*\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\S+)\s+(\d+\.\d+)", l_)
        if m:
            rows.append((m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5),
                         float(m.group(6))))
    miss = []
    for c in cov:
        if c["tag"] == "H":
            if c["n"] not in hs:
                miss.append(c)
            continue
        e = c["p"] + c["d"] * c["s0"] - bbMin
        if not any(t_ == c["tag"] and abs(x_ - e.x) < 0.011 and abs(y_ - e.y) < 0.011 and abs(z_ - e.z) < 0.011 and
                   ax_ == _AxisLabel(c["d"]) and abs(d_ - 2 * c["r"]) < 0.06 for t_, x_, y_, z_, ax_, d_ in rows):
            miss.append(c)
    return miss


def WritePartNotes(outDir, key, it, shopNotes, fasts, textOnly=False):
    """ADDED (#427): <stem>_holes.txt. Returns the hole records (for the drawing)."""
    stem = PartFiles[key]
    bb = it.Shape.BoundBox
    bbMin = V(bb.XMin, bb.YMin, bb.ZMin)
    recs = HoleRecords(it, fasts)
    proc = PartProcess(key)
    lines = ["%s: holes and fits (tools/build_belt_elevator.py, #427)" % stem, "",
             "Frame: millimetres from the corner of the part's bounding box, as in %s.step (the part placed in the "
             "model's orientation, its lowest x, y and z at 0). Axis: the direction the screw goes in." % stem,
             "Process: %s. Size %.2f x %.2f x %.2f." % (proc, bb.XLength, bb.YLength, bb.ZLength), ""]
    if proc == "laser":
        # CHANGED (#473): the holes SendCutSend taps are in the STEP at its tap size
        # CHANGED (#480, C3): clearance holes and countersink or counterbore pilots down to SendCutSend's least hole
        lines.append("Laser holes are in the STEP, and so are the holes SendCutSend taps (at its sheet tap size: order "
                     "the part with tapping). Every clearance hole and every countersink or counterbore pilot at least "
                     "SendCutSend's least hole for this material and thickness is lasered (#480). No laser part has a "
                     "countersunk or counterbored hole since #497: order no countersinking. " + (
                         "Other holes (under that least hole or SendCutSend's web to the outline, across the sheet's "
                         "edge, or tapped in house) are not in the STEP: drill them in house from %s_template.pdf "
                         "(print it at 100 %%), as this table says." % stem if TemplateHoles(key, it, recs) else
                         "Every hole of this part is in the STEP (no template)."))
        lines.append("")
    lines.append("Holes of the fastener table (screw size x length, head kind: joint):")
    if not recs:
        lines.append("  none")
    for n, rec in enumerate(recs):
        lines.append(RecLine(n + 1, rec, bbMin, it, key))
    # ADDED (#480, C3; storage lead 2026-12-09: the in-house countersinks get their own lines)
    sinks = [(n, rec) for n, rec in enumerate(recs) if rec["op"] in ("csk", "cbore") and LaserBore(key, it.Shape, rec)
             and not (rec["op"] == "csk" and ScsCsk(key, it.Shape, rec)[0])]      # CHANGED (#497)
    scsSinks = [(n, rec) for n, rec in enumerate(recs) if rec["op"] == "csk" and ScsCsk(key, it.Shape, rec)[0]]
    if scsSinks:      # ADDED (#497)
        lines += ["", "SendCutSend countersinks (#497: order this part with countersinking; 90 deg, the mouth's "
                      "diameter below, +-%.2f; a DIN 7991 head then sits flush or up to %.2f under the face):" % (
                          ScsCskTol, ScsCskTol / 2 + 0.15)]
        for n, rec in scsSinks:
            e = rec["entry"] - bbMin
            lines.append("  H%-3d %8.2f %8.2f %8.2f  %-3s  countersink 90 deg to %.1f across on the %.1f hole (%s)" % (
                n + 1, e.x, e.y, e.z, AxisName(rec["f"].D), CskMouth(rec["f"].Size), 2 * rec["r"], rec["f"].Size))
    if sinks:
        ops_ = set(rec["op"] for n, rec in sinks)
        lines += ["", "In-house %s on lasered pilots (#480; %s):" % (
            " and ".join(w_ for o_, w_ in (("csk", "countersinks"), ("cbore", "counterbores")) if o_ in ops_),
            "; ".join(w_ for o_, w_ in (
                ("csk", "countersink with a 90 deg countersink bit, about 30 s a hole, centred on the pilot, until a "
                        "flat head sits flush or just under the face"),
                ("cbore", "counterbore with a piloted counterbore or an end mill on the pilot, to the depth given, so "
                          "the socket head sits under the face")) if o_ in ops_))]
        for n, rec in sinks:
            e = rec["entry"] - bbMin
            fd_ = FastData[rec["f"].Size]
            lines.append("  H%-3d %8.2f %8.2f %8.2f  %-3s  %s" % (
                n + 1, e.x, e.y, e.z, AxisName(rec["f"].D),
                "countersink 90 deg to %.2f across on the %.1f pilot (%s flat head flush)" % (
                    CskMouth(rec["f"].Size), 2 * rec["r"], rec["f"].Size) if rec["op"] == "csk" else
                "counterbore %.1f x %.1f deep on the %.1f pilot" % (2 * rec["extra"][0], rec["extra"][1] - 1.0,
                                                                   2 * rec["r"])))
    # ADDED (#480, C1): a laser part's in-house mill step (the STEP is the through profile only)
    if key in MillSteps:
        lines += ["", "In-house mill step (#480: not in the STEP, which is the sheet's through profile only):",
                  "  " + MillStepText(key, it)]
    if key in SeatFits:
        dn, what, where = SeatFits[key]
        pd_ = SeatPilot.get(key, PilotDia(dn))
        if "through" in where:      # CHANGED (#481, storage lead; #481 review: the cheeks' seats are through too)
            lines += ["", "Fits:",
                      "  %.0f H7 seat (%.3f..%.3f) for the %s, %s; outer ring stationary, light radial load (#427). "
                      "Ream %.0f H7 through from the STEP's %.2f pilot (a through bore, no floor to face)%s." % (
                          dn, dn, dn + H7Up[dn], what, where, dn, pd_,
                          "; open it to about %.2f first, more stock than a reamer takes" % (dn - 0.25)
                          if dn - pd_ > 0.3 + 1e-9 else "")]
        else:
            lines += ["", "Fits:",
                      "  %.0f H7 seat (%.3f..%.3f) for the %s, %s; outer ring stationary, light radial load (#427). The "
                      "STEP has a %.1f pilot, %.1f short of a blind seat's floor: bore it to size on the mill and face "
                      "the floor to its depth, +0.05/0." % (dn, dn, dn + H7Up[dn], what, where, pd_, PilotShort)]
    # CHANGED (#458): every other round face listed (HoleCoverage), not only counted
    cov = CoverLines(key, it, HoleCoverage(key, it, recs), bbMin)
    lines += ["", "Other round holes, bores and arcs of the part's shape (A access, S seat, P other; position, axis, "
                  "what, how): %d" % len(cov)] + (cov or ["  none"])
    if key in PartNotesExtra:
        lines += ["", PartNotesExtra[key]]
    if textOnly:
        return lines
    lines.append("General tolerances ISO 2768-m; break sharp edges 0.2 to 0.5.")
    path = os.path.join(outDir, stem + "_holes.txt")
    open(path, "w", encoding="ascii", newline="\n").write("\n".join(lines) + "\n")
    return recs


SheetW, SheetH = 279.4, 215.9      # US Letter landscape, mm
# the three views of a drawing: (name, rotations applied so the view looks down -z' with x' right and y' up)
ViewRots = (("top (from +z)", ()), ("front (from -y)", ((XP, -90.0),)), ("right (from +x)", ((YP, -90.0), (ZP, -90.0))))


def _ViewShape(sh, rots):
    s_ = sh.copy()
    for ax, ang in rots:
        s_.rotate(V(0, 0, 0), ax, ang)
    return s_


def _ViewPoint(p, rots):
    q = V(p)
    for ax, ang in rots:
        q = FreeCAD.Rotation(ax, ang).multVec(q)
    return q


def _Edges2D(sh):
    """Visible and hidden edges of sh looked at from +z, as 2D polylines (TechDraw.projectEx keeps x and y)."""
    import TechDraw
    res = TechDraw.projectEx(sh, V(0, 0, 1))
    vis, hid = [], []
    for i, c in enumerate(res):
        if c is None or c.isNull():
            continue
        for e in c.Edges:
            pts = e.discretize(Deflection=0.05) if e.Curve.__class__.__name__ != "Line" else [e.Vertexes[0].Point,
                                                                                          e.Vertexes[-1].Point]
            (vis if i < 5 else hid).append([(p.x, p.y) for p in pts])
    return vis, hid


def _SheetFigure():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(SheetW / 25.4, SheetH / 25.4))
    return plt, fig


def _MmAxes(fig, x0, y0, w, h, scale):
    """Axes at (x0, y0, w, h) in mm on the sheet whose data unit is 1 mm of the part at 'scale' (1.0 = 1:1)."""
    ax = fig.add_axes([x0 / SheetW, y0 / SheetH, w / SheetW, h / SheetH])
    ax.set_xlim(0, w / scale)
    ax.set_ylim(0, h / scale)
    ax.set_aspect("equal")
    ax.axis("off")
    return ax


def _Save(plt, fig, path):
    fig.savefig(path, format="pdf", metadata={"CreationDate": None, "ModDate": None, "Producer": None,
                                              "Creator": "tools/build_belt_elevator.py"})
    plt.close(fig)


def _TextBlock(fig, x, y, lines, size=6.0):
    for i, ln in enumerate(lines):
        fig.text(x / SheetW, (y - i * size * 0.42) / SheetH, ln, fontsize=size, family="monospace", va="top")


def TemplateHoles(key, it, recs):
    """ADDED (#480): the holes a laser part's template shows (made in house: none of LaserBore's, SendCutSend's taps or
    the profile's slots)."""
    return [r for r in recs if r["op"] != "slot" and not LaserBore(key, it.Shape, r) and
            not (r["op"] == "tap" and ScsTap(key, it.Shape, r)[0])]


def WriteTemplate(outDir, key, it, recs):
    """ADDED (#427): a laser part's 1:1 drilling template, looking at the sheet's face from the screws' side: the part's
    outline, a centre cross and an id on each hole made in house, a 50 mm check bar, the hole table."""
    stem = PartFiles[key]
    n_ = SheetNormal(it.Shape)
    # CHANGED (#480, C3): a hole whose bore the laser cuts (LaserBore) needs no punching; its countersink or counterbore
    # is listed in the notes' own section
    inh = [r for r in recs if r["op"] != "slot" and not LaserBore(key, it.Shape, r) and
           not (r["op"] == "tap" and ScsTap(key, it.Shape, r)[0])]      # CHANGED (#473): the nut op; SendCutSend's taps
    if not inh:
        return None
    # look along the sheet's normal from the side most screws enter
    sgn = 1.0 if sum(r["f"].D.dot(n_) for r in inh) <= 0 else -1.0
    rots = {(1.0, "z"): (), (-1.0, "z"): ((XP, 180.0),), (1.0, "y"): ((XP, -90.0),), (-1.0, "y"): ((XP, 90.0),),
            (1.0, "x"): ((YP, -90.0), (ZP, -90.0)), (-1.0, "x"): ((YP, 90.0), (ZP, 90.0))}[
        (sgn, "x" if _Parallel(n_, XP) else ("y" if _Parallel(n_, YP) else "z"))]
    vs = _ViewShape(it.Shape, rots)
    bb = vs.BoundBox
    vis, hid = _Edges2D(vs)
    scale = 1.0
    w, h = bb.XLength, bb.YLength
    room = (SheetW - 20.0, SheetH - 75.0)
    if w > room[0] or h > room[1]:
        scale = 0.5
    plt, fig = _SheetFigure()
    ax = _MmAxes(fig, 10.0, 62.0, room[0], room[1], scale)
    ox, oy = bb.XMin - 2.0, bb.YMin - 8.0         # room for the check bar under the part
    for pl in vis:
        ax.plot([p[0] - ox for p in pl], [p[1] - oy for p in pl], color="black", lw=0.4)
    for n, r in enumerate(recs):
        if r not in inh:
            continue
        q = _ViewPoint(r["entry"], rots)
        cx, cy = q.x - ox, q.y - oy
        rr = r["r"]
        ax.plot([cx - rr - 2, cx + rr + 2], [cy, cy], color="#4477AA", lw=0.3)
        ax.plot([cx, cx], [cy - rr - 2, cy + rr + 2], color="#4477AA", lw=0.3)
        circ = __import__("matplotlib").patches.Circle((cx, cy), rr, fill=False, color="#EE6677", lw=0.3)
        ax.add_patch(circ)
        ax.text(cx + rr + 1.0, cy + rr + 0.5, "H%d" % (n + 1), fontsize=5, color="#AA3377")
    ax.plot([2, 52], [1, 1], color="black", lw=0.8)
    ax.text(2, 2, "50 mm at %s: check before punching" % ("1:1" if scale == 1.0 else "1:2 (use the table)"), fontsize=5)
    bbI = it.Shape.BoundBox
    bbMin = V(bbI.XMin, bbI.YMin, bbI.ZMin)
    lines = ["%s  drilling template, %s, print at 100 %% (no fit to page)" % (stem, "1:1" if scale == 1.0 else "1:2"),
             "Looking at the face the screws enter, from %s%s. Holes made in house only; the laser cuts the rest. Table: "
             "frame of %s.step." % ("+" if sgn > 0 else "-", "x" if _Parallel(n_, XP) else ("y" if _Parallel(n_, YP)
                                                                                         else "z"), stem)]
    for n, r in enumerate(recs):
        if r in inh:
            lines.append(RecLine(n + 1, r, bbMin, it, key)[:200])
    if key in MillSteps:        # ADDED (#480, C1): the in-house mill step, in two lines
        ms_ = "Mill step (not in the STEP): " + MillStepText(key, it)
        lines += [("  " if i else "") + ms_[i:i + 190] for i in range(0, len(ms_), 190)]
    _TextBlock(fig, 8.0, 58.0, lines, 6.0)
    path = os.path.join(outDir, stem + "_template.pdf")
    _Save(plt, fig, path)
    return path


def WriteDrawing(outDir, key, it, shop, recs):
    """ADDED (#427): a machined, stock or welded part's drawing: three views (hidden lines dashed) at one scale, an id
    at each hole, the hole table in the STEP's frame, the fits and the notes."""
    stem = PartFiles[key]
    views = []
    for nm, rots in ViewRots:
        vs = _ViewShape(it.Shape, rots)
        views.append((nm, rots, vs, vs.BoundBox) + _Edges2D(vs))
    # one scale for all three views, placed top, front, right in a row over the table
    room = (SheetW - 20.0, SheetH - 95.0)
    tw = sum(v[3].XLength for v in views) + 2 * 12.0
    th = max(v[3].YLength for v in views)
    scale = min(1.0, (room[0] - 24.0) / max(1e-6, sum(v[3].XLength for v in views)), room[1] / max(1e-6, th))
    for s_ in (1.0, 0.5, 0.25, 0.2, 0.1):
        if s_ <= scale + 1e-9:
            scale = s_
            break
    plt, fig = _SheetFigure()
    x = 10.0
    bbI = it.Shape.BoundBox
    bbMin = V(bbI.XMin, bbI.YMin, bbI.ZMin)
    for nm, rots, vs, bb, vis, hid in views:
        w, h = bb.XLength * scale + 6.0, bb.YLength * scale + 6.0
        ax = _MmAxes(fig, x, 85.0, w, h, scale)
        ox, oy = bb.XMin - 3.0 / scale, bb.YMin - 3.0 / scale
        for pl in hid:
            ax.plot([p[0] - ox for p in pl], [p[1] - oy for p in pl], color="#BBBBBB", lw=0.3, ls=(0, (2, 1)))
        for pl in vis:
            ax.plot([p[0] - ox for p in pl], [p[1] - oy for p in pl], color="black", lw=0.4)
        for n, r in enumerate(recs):
            q = _ViewPoint(r["entry"], rots)
            ax.text(q.x - ox, q.y - oy, "H%d" % (n + 1), fontsize=4, color="#AA3377")
        fig.text((x + 1.0) / SheetW, (85.0 + h + 2.0) / SheetH, nm, fontsize=6)
        x += w + 12.0
    lines = ["%s  drawing (generated, %s); views at %s; dimensions in mm" % (
        stem, PartProcess(key), "1:1" if scale == 1.0 else "1:%d" % round(1 / scale)),
             "Size %.2f x %.2f x %.2f. Holes in the frame of %s.step (its bounding box's corner at 0)." % (
                 bbI.XLength, bbI.YLength, bbI.ZLength, stem)]
    for n, r in enumerate(recs):
        lines.append(RecLine(n + 1, r, bbMin, it, key)[:215])
    lines += [x_[:215] for x_ in CoverLines(key, it, HoleCoverage(key, it, recs), bbMin)]     # ADDED (#458)
    if key in PartNotesExtra:
        lines.append(PartNotesExtra[key][:215])
    if key in SeatFits:
        dn, what, where = SeatFits[key]
        pd_ = SeatPilot.get(key, PilotDia(dn))
        if "through" in where:      # CHANGED (#481): a through seat, reamed
            lines.append("FIT: %.0f H7 (%.3f..%.3f) for the %s, %s. REAM %.0f H7 THROUGH FROM A %.2f PILOT." % (
                dn, dn, dn + H7Up[dn], what, where, dn, pd_))
        else:
            lines.append("FIT: %.0f H7 (%.3f..%.3f) for the %s, %s; depth +0.05/0. The STEP has a %.1f pilot." % (
                dn, dn, dn + H7Up[dn], what, where, pd_))
    lines.append("General tolerances ISO 2768-m. Break sharp edges 0.2 to 0.5. Material and stock: the file name; "
                 "BoM 15-10_Belt_elevator_v04_bom.csv.")
    _TextBlock(fig, 8.0, 80.0, lines[:40], 5.6)
    path = os.path.join(outDir, stem + "_drawing.pdf")
    _Save(plt, fig, path)
    return path


_Rots24 = []


RotCopies = ("PadCart", "PadCartUpper", "BeamHolder", "CageLeg")    # ADDED (#427): copies turned about z through any angle, built alike


def Inertia3(s_):
    """The sorted principal moments of a solid about its centre of mass (a turn leaves them alone)."""
    m = (s_.Solids[0] if s_.ShapeType == "Compound" else s_).MatrixOfInertia
    import numpy
    a = numpy.array([[m.A11, m.A12, m.A13], [m.A21, m.A22, m.A23], [m.A31, m.A32, m.A33]])
    return sorted(numpy.linalg.eigvalsh(a))


def SameSolid(a, b, tol=0.5, turned=False, dimTol=0.01):
    """ADDED (#427): whether solid b is solid a turned by one of the 24 rotations that map the axes onto the axes (the
    copies of one part file): their common volume at the origin within tol mm^3 of a's volume."""
    if not _Rots24:
        for ax1 in (XP, XN, YP, YN, ZP, ZN):
            for ax2 in (XP, XN, YP, YN, ZP, ZN):
                if abs(ax1.dot(ax2)) > 1e-9:
                    continue
                ax3 = ax1.cross(ax2)
                _Rots24.append(FreeCAD.Matrix(ax1.x, ax2.x, ax3.x, 0, ax1.y, ax2.y, ax3.y, 0, ax1.z, ax2.z, ax3.z, 0))
    if abs(a.Volume - b.Volume) > tol:
        return False
    if turned:      # a turn through any angle: align b's principal frame on a's (proper turns only, so a mirror
        # image fails), then compare the common volume
        import numpy
        ia, ib = Inertia3(a), Inertia3(b)
        if not all(abs(x - y) <= 1e-4 * max(abs(x), 1.0) for x, y in zip(ia, ib)):
            return False

        def Frame(s_):
            sol = s_.Solids[0] if s_.ShapeType == "Compound" else s_
            m = sol.MatrixOfInertia
            w, e = numpy.linalg.eigh(numpy.array([[m.A11, m.A12, m.A13], [m.A21, m.A22, m.A23],
                                                  [m.A31, m.A32, m.A33]]))
            if numpy.linalg.det(e) < 0:
                e[:, 2] = -e[:, 2]
            return sol.CenterOfMass, e
        ca, ea = Frame(a)
        cb, eb = Frame(b)
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            f = numpy.diag([sx, sy, sx * sy])
            r = ea @ f @ eb.T
            mtx = FreeCAD.Matrix(r[0, 0], r[0, 1], r[0, 2], 0, r[1, 0], r[1, 1], r[1, 2], 0, r[2, 0], r[2, 1], r[2, 2], 0)
            b0 = b.copy()
            b0.translate(V(-cb.x, -cb.y, -cb.z))
            b0.transformShape(mtx)
            a0 = a.copy()
            a0.translate(V(-ca.x, -ca.y, -ca.z))
            if abs(a0.common(b0).Volume - a.Volume) < tol:
                return True
        return False
    a0 = a.copy()
    a0.translate(V(-a.BoundBox.XMin, -a.BoundBox.YMin, -a.BoundBox.ZMin))
    for m in _Rots24:
        b0 = b.copy()
        b0.transformShape(m)
        bb = b0.BoundBox
        b0.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
        if max(abs(b0.BoundBox.XLength - a0.BoundBox.XLength), abs(b0.BoundBox.YLength - a0.BoundBox.YLength),
               abs(b0.BoundBox.ZLength - a0.BoundBox.ZLength)) > dimTol:
            continue
        if abs(a0.common(b0).Volume - a.Volume) < tol:
            return True
    return False


def WriteBom(path, rows):
    with open(path, "w", encoding="ascii", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(BomCols)
        for i, r in enumerate(rows, 1):
            w.writerow([i] + r)


# ---------------------------------------------------------------------------------------------------- output
def Main():
    import time
    t0 = time.time() - 1.0        # ADDED (#482, review): the orphan-file check below
    g = Layout()
    fixed, refs, brackets, notch = Fixed(g)
    checks, bad, warn = Checks(g, fixed, refs, brackets, notch)
    print("\n".join(checks))
    # snapshot: library columns level (16 and 16), C full and D empty
    half = P["NLib"] // 2
    libT = ((P["S0"] - half * g["LibP"]) - g["LibPMin"]) / (g["LibPMax"] - g["LibPMin"])
    moving = Moving(g, "lib", libT)[0] + Moving(g, "cart", 0.0)[0]
    # every exported part needs a PartFiles row and every row a part, checked before any file is written
    # CHANGED (#436): the C and D tubes are printed parts in the reference set
    madeRefs = [r for r in refs if r.PartKey]
    keys = set(it.PartKey for it in fixed + moving + madeRefs if it.Role in ("printed", "steel", "cut") and it.PartKey)
    assert keys == set(PartFiles), "PartFiles mismatch: no row for %s, no part for %s" % (
        sorted(keys - set(PartFiles)), sorted(set(PartFiles) - keys))
    # ADDED (#417): every part STEP holds exactly one solid. A vendor reads two as an assembly (SendCutSend refused
    # 15-14 so, 2026-12-07), and two solids in one part mean a feature that does not touch it. Checked before any file
    # is written: every part item (a part made twice on each copy) is one valid solid in one shell, and the first copy,
    # which is the one exported, is written to a scratch folder and read back as one solid
    # CHANGED (#427): the STEP of a part is its shop shape (ShopShape: laser holes only, bearing seats as pilots, billet
    # taps at the major diameter), placed at the model shape's bounding-box corner, so the notes file's frame is the
    # STEP's; every copy of a part must be the first copy turned (SameSolid), or one file would make wrong parts
    pads = dict(Moving(g, "lib", libT)[1])
    pads.update(Moving(g, "cart", 0.0)[1])
    fasts = Fasteners(g, pads)
    # ADDED (#480, C2): what a through tapped hole's far face may open onto (SheetThruTap)
    _ExitParts[:] = [(it.Name, it.Shape) for it in fixed + moving + refs if it.Role != "zone"]
    first, copies = {}, {}
    for it in fixed + moving + madeRefs:
        if it.Role in ("printed", "steel", "cut") and it.PartKey:
            first.setdefault(it.PartKey, it)
            copies.setdefault(it.PartKey, []).append(it)
    parts, recsOf, shopNotes = {}, {}, {}
    for key, it in first.items():
        recsOf[key] = HoleRecords(it, fasts)
        sh, nts = ShopShape(key, it.Shape, recsOf[key])
        if key in ("CageTopRingA", "CageTopRingB"):     # ADDED (#482 review): the breakaway tie, print STEP only
            sh = sh.fuse(CageTie(key[-1], g)).removeSplitter()
        bb = it.Shape.BoundBox
        sh.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
        parts[key] = sh
        shopNotes[key] = nts
    unlike = []
    for key, its in sorted(copies.items()):
        for it in its[1:]:
            # a printed part: 1 % of its volume and 0.05 on its size (under the printer's tolerance)
            pr = its[0].Role == "printed"
            tol = max(0.5, 0.01 * its[0].Shape.Volume) if pr else 0.5
            if not SameSolid(its[0].Shape, it.Shape, tol, key in RotCopies, 0.05 if pr else 0.01):
                unlike.append("%s: %s is not %s turned" % (PartFiles[key], it.Name, its[0].Name))
    bad += len(unlike)
    multi = sorted(set("%s (%d solids, %d shells%s)" % (
        PartFiles[it.PartKey], len(it.Shape.Solids), len(it.Shape.Shells), "" if it.Shape.isValid() else ", invalid")
        for it in fixed + moving + madeRefs if it.Role in ("printed", "steel", "cut") and it.PartKey and not (
            len(it.Shape.Solids) == 1 and len(it.Shape.Shells) == 1 and it.Shape.isValid())))
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        for key, sh in sorted(parts.items()):
            fn = os.path.join(tmp, key + ".step")
            sh.exportStep(fn)
            n = len(Part.read(fn).Solids)
            if n != 1:
                multi.append("%s (%d solids as written)" % (PartFiles[key], n))
    assert not multi, "part STEP not one solid, nothing written: %s" % ", ".join(multi)
    # ADDED (#480, C1): every laser STEP has exactly two face levels along its sheet's normal
    lvBad = []
    for key, sh in sorted(parts.items()):
        if PartProcess(key) == "laser":
            lv = LaserLevels(sh)
            if len(lv) != 2:
                lvBad.append("%s (%d levels: %s)" % (PartFiles[key], len(lv), ", ".join("%.2f" % (x - lv[0]) for x in lv)))
    bad += len(lvBad)
    # ADDED (#480, #461's requote of 12-09): every cut of a SendCutSend laser STEP (hole or inner cut) keeps
    # SendCutSend's instant-quote web (ScsWebMin) to the outline and to every other cut, measured on the section at
    # mid-thickness; a part under it goes to SendCutSend's manual review
    webBad, webLeast = [], 99.0
    for key, sh in sorted(parts.items()):
        wm = ScsWebMin(key, sh)
        if wm <= 0:
            continue
        n_ = SheetNormal(sh)
        sa_, sb_ = _SheetSpan(sh, n_)
        ws = sh.slice(n_, (sa_ + sb_) / 2)
        outer = max(ws, key=lambda w: Part.Face(w).Area)
        inner = [w for w in ws if not w.isSame(outer)]
        for i, w in enumerate(inner):
            d_ = min([w.distToShape(outer)[0]] + [w.distToShape(o)[0] for j, o in enumerate(inner) if j != i])
            webLeast = min(webLeast, d_ - wm)
            if d_ < wm - 1e-6:
                c_ = w.BoundBox.Center - V(sh.BoundBox.XMin, sh.BoundBox.YMin, sh.BoundBox.ZMin)
                webBad.append("%s cut at (%.1f, %.1f, %.1f): web %.2f < %.2f" % (PartFiles[key], c_.x, c_.y, c_.z,
                                                                                 d_, wm))
    bad += len(webBad)
    nLaser = sum(1 for k in parts if PartProcess(k) == "laser")
    nLp = sum(1 for k in shopNotes for g_, why in shopNotes[k] if why == "laser pilot")
    nScsK = sum(1 for k in shopNotes for g_, why in shopNotes[k] if why == "SendCutSend countersink")    # ADDED (#497)
    # ADDED (#497, owner 2026-12-09: assembly only): every laser part's owner hole work (OwnerOps) against OwnerHoleAllow
    ownerBad, ownerAllowed = [], []
    for k in sorted(recsOf):
        ops_ = OwnerOps(k, first[k].Shape, recsOf[k])
        if not ops_:
            continue
        txt_ = "%s: %s" % (PartFiles[k], "; ".join("%s %s" % o_ for o_ in ops_))
        (ownerAllowed if k in OwnerHoleAllow else ownerBad).append(txt_ + (
            " (allowed: %s)" % OwnerHoleAllow[k] if k in OwnerHoleAllow else ""))
    bad += len(ownerBad)
    nIn = sum(1 for k in shopNotes for g_, why in shopNotes[k] if why == "in house")
    orphan = []
    for k, nts in shopNotes.items():
        for g_, why in nts:
            if why != "in house":
                continue
            hit = False
            for rec in recsOf[k]:
                f = rec["f"]
                w = f.P0 - g_["p"]
                if _Parallel(f.D, g_["d"]) and (w - g_["d"] * w.dot(g_["d"])).Length < 0.05:
                    hit = True
                    break
            if not hit:
                orphan.append("%s at (%.1f, %.1f, %.1f)" % (PartFiles[k], g_["p"].x, g_["p"].y, g_["p"].z))
    bad += len(orphan)
    nPil = sum(1 for k in shopNotes for g_, why in shopNotes[k] if why == "pilot")
    # ADDED (#458): every round face of every part has a notes line (HoleCoverage)
    coverOf = {k: HoleCoverage(k, first[k], recsOf[k]) for k in first}
    untagged = []
    for k, cv in sorted(coverOf.items()):
        if not cv:
            continue
        txt = WritePartNotes(None, k, first[k], shopNotes[k], fasts, textOnly=True)
        untagged += ["%s (%s %s d %.2f)" % (PartFiles[k], c["tag"], c["kind"], 2 * c["r"])
                     for c in NotesCoverCheck(k, first[k], txt, cv)]
    bad += len(untagged)
    nTag = {t_: sum(1 for cv in coverOf.values() for c in cv if c["tag"] == t_) for t_ in "HSAP"}
    # ADDED (#473): who taps each tapped hole of a laser or machined part
    scsBy, inBy = {}, {}
    for k, rs in sorted(recsOf.items()):
        if PartProcess(k) not in ("laser", "machined"):
            continue
        for rec in rs:
            if rec["op"] != "tap":
                continue
            ok_, why_ = ScsTap(k, first[k].Shape, rec)
            (scsBy if ok_ else inBy).setdefault(k, []).append(why_)
    scsLines = ["  (#473) tapped holes of laser and machined parts: %d tapped by SendCutSend in %d parts (each STEP has "
                "them at its tap size: order those parts with tapping), %d tapped in house:" % (
                    sum(len(v) for v in scsBy.values()), len(scsBy), sum(len(v) for v in inBy.values()))]
    scsLines += ["    SendCutSend taps: %s %d" % (PartFiles[k], len(v)) for k, v in sorted(scsBy.items())]
    scsLines += ["    in house: %s %d (%s)" % (PartFiles[k], len(v), "; ".join(sorted(set(v))))
                 for k, v in sorted(inBy.items())]
    lines = ["Part files", "  every part STEP holds exactly one valid solid, also as written and read back (a vendor "
             "reads more as an assembly): %d parts ok" % len(parts),
             "  (#427) every copy of a part is its first copy turned, so one file makes them all: %s" % (
                 "ok" if not unlike else "FAILED: " + "; ".join(unlike)),
             "  (#427) the STEPs as the shop gets them: %d round holes of laser parts left for in-house drilling (each "
             "on its part's template), %d bearing seats as pilots %.2f under (22 H7 through seats %.2f under, #481; "
             "a laser seat smaller for the web), finished on the mill or reamed" % (nIn, nPil, PilotAllow,
                                                                     PilotAllowBy[22.0]),
             "  (#480, C1) every laser STEP has exactly two face levels along its sheet's normal (planes only), so a "
             "laser-only vendor cuts what it gets; a pocket is an in-house mill step (%s): %d laser parts: %s" % (
                 ", ".join(PartFiles[k][:5] for k in sorted(MillSteps)), nLaser,
                 "ok" if not lvBad else "FAILED: " + "; ".join(lvBad)),
             "  (#480, #461's requote) every cut of a SendCutSend laser STEP keeps SendCutSend's instant-quote web to "
             "the outline and every other cut (0.056 in up to .187, 0.075 in at .250; a hole under it is drilled in house, "
             "a seat's pilot drawn smaller): %s" % ("ok, least margin %.2f" % webLeast if not webBad else
                                                    "FAILED: " + "; ".join(webBad)),
             "  (#480, C3) %d countersink or counterbore pilots lasered at SendCutSend's least hole or more with the "
             "countersink or counterbore in house; (#497) %d countersinks made by SendCutSend (aluminum, each on its "
             "notes file's own line)" % (nLp, nScsK),
             "  (#497, owner 2026-12-09: the owner's work is assembly only) laser parts with owner hole work (a hole "
             "drilled, tapped, countersunk or counterbored in house, or a mill step): %s" % (
                 "none: ok" if not ownerBad and not ownerAllowed else
                 ("ok, only those allowed" if not ownerBad else "FAILED") + ": " + "; ".join(ownerBad + ownerAllowed)),
             "  (#427) every hole a laser part's STEP leaves out is a hole of the fastener table, so its template shows "
             "it: %s" % ("ok" if not orphan else "FAILED: " + "; ".join(orphan)),
             "  (#458) every round face (cylinder or cone) of every part's model has a line in its _holes.txt, and "
             "every part with one has the file: %d faces in %d parts: %d fastener holes (H), %d seats (S), %d screw "
             "access holes (A), %d other (P): %s" % (
                 sum(nTag.values()), sum(1 for cv in coverOf.values() if cv), nTag["H"], nTag["S"], nTag["A"],
                 nTag["P"], "ok" if not untagged else "FAILED: " + "; ".join(untagged))] + scsLines + [""]
    at = checks.index("Not modelled") if "Not modelled" in checks else len(checks)
    checks[at:at] = lines
    outDir = os.path.join(Root, *OutDir)
    os.makedirs(outDir, exist_ok=True)
    base = os.path.join(outDir, ModelStem)
    open(base + "_checks.txt", "w", encoding="ascii", newline="\n").write(
        "\n".join(checks) + "\n\n%d check(s) failed, %d warning(s)\n" % (bad, warn))
    # ADDED (#376): the BoM, from the same snapshot (docs/storage/BOM.md)
    bom = BomRows(g, fixed + madeRefs + [r for r in refs if r.Name.startswith(("CageRod", "CageKey", "CageThumb"))],
                  moving)       # CHANGED (#482): the cages' rods and thumb screws
    WriteBom(os.path.join(outDir, BomFile), bom)
    print("BoM: %d lines -> %s" % (len(bom), BomFile))

    doc = FreeCAD.newDocument("BeltElevator")
    groups, objs = {}, []

    def Add(it):
        if it.Group not in groups:
            groups[it.Group] = doc.addObject("App::DocumentObjectGroup", it.Group)
        o = doc.addObject("Part::Feature", it.Name)
        o.Shape = it.Shape
        groups[it.Group].addObject(o)
        if FreeCAD.GuiUp:
            o.ViewObject.ShapeColor = tuple(c / 255.0 for c in it.Color)
        if it.Role != "zone":
            objs.append(o)
        return o

    for it in fixed + moving + refs:
        Add(it)
    # CHANGED (v3): the reference is the interface's head work volume at A (outer tiers, grown, ring floor)
    head = IF["HeadVolumes"](SI.HeadPassFail)["HeadWorkOuter_A"]
    h = doc.addObject("Part::Feature", "HeadWorkOuterAtA")
    h.Shape = head
    doc.recompute()
    doc.saveAs(base + ".FCStd")
    import Import
    Import.export(objs, base + "_assembly.step")
    # one STEP per printed or cut part, at the origin (CHANGED, #417: the shapes checked above)
    for key, sh in parts.items():
        sh.exportStep(os.path.join(outDir, PartFiles[key] + ".step"))
    # ADDED (#427): the notes file of every part with holes or fits, the template of every laser part with holes made
    # in house, the drawing of every machined, stock or welded part that is built (15-48 and 15-49 are not: #390)
    nNotes = nTpl = nDrw = 0
    for key, it in sorted(first.items()):
        recs = recsOf[key]
        if recs or key in SeatFits or shopNotes[key] or coverOf[key]:      # CHANGED (#458): any round face
            WritePartNotes(outDir, key, it, shopNotes[key], fasts)
            nNotes += 1
        proc = PartProcess(key)
        if proc == "laser" and WriteTemplate(outDir, key, it, recs):
            nTpl += 1
        if proc in ("machined", "stock", "TBD") and key not in ("StowPointPost", "RiserTiePost"):
            WriteDrawing(outDir, key, it, parts[key], recs)
            nDrw += 1
    print("part files: %d notes, %d templates, %d drawings" % (nNotes, nTpl, nDrw))
    FreeCAD.closeDocument(doc.Name)
    # ADDED (#482, review): no orphan shop files. Every file of this generator's IDs in the output folder (15-NN, not
    # 15-00 and 15-01, which build_mask_stowage.py and build_stowage_interface.py write; FreeCAD's .FCBak backups aside)
    # must have been written by this run, so a renamed or retired part leaves no stale STEP, notes, template or drawing
    orphan = sorted(f for f in os.listdir(outDir) if re.match(r"15-\d+_", f) and not f.startswith(("15-00_", "15-01_"))
                    and not f.endswith(".FCBak") and os.path.getmtime(os.path.join(outDir, f)) < t0)
    tail = ["", "Orphan files (#482)",
            "  every file of this generator's IDs in %s was written by this run: %s" % (
                "/".join(OutDir), "ok" if not orphan else "FAILED: %d stale: %s" % (len(orphan), ", ".join(orphan)))]
    bad += len(orphan)
    print("\n".join(tail))
    open(base + "_checks.txt", "w", encoding="ascii", newline="\n").write(
        "\n".join(checks + tail) + "\n\n%d check(s) failed, %d warning(s)\n" % (bad, warn))
    print("\n%d check(s) failed, %d warning(s); wrote %s" % (bad, warn, outDir))


Main()
