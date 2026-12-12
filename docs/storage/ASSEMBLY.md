# Storage towers: assembly notes

**Parked (owner, 2026-12-11): the belt towers are the fallback to the X1 forklift tower (#534). Do not order or print any belt tower part.**

How the two belt towers go together, in an order the geometry allows. The parts and their numbers are in [`BOM.md`](BOM.md) and the generated BoM; the interface they must stay inside is [`INTERFACE.md`](INTERFACE.md). Started by #436 (spine base joints, #443) from the tower audit of #435. #441 (worm stage hold-down and shaft location), #442 (mounts to the gantry instead of the bench) and #439 (belt tension) add their own steps here when they land.

Torques are for 8.8 steel screws with medium-strength threadlocker on the threads, and come from `tools/build_belt_elevator.py` (LA `FootSpigot`, `RootTorque`, PC `ClampTorque`, `AxialTorque`). The model takes the torque factor K as 0.15 (with threadlocker) to 0.20 (dry), both ASSUMED: the highest preload stays under the thread's strip strength / 1.3, and the lowest still clamps. Its check report prints both preloads, the strip strength and the friction each joint carries. Do not exceed these torques.

## On arrival

- Each 22 H7 seat is a through bore that arrives as a 21.75 pilot (#481): ream it once to 22.000..22.021 with the 22 mm machine reamer (McMaster 8851A76, 19.03 straight shank) in the knee mill's 3/4 in R8 collet. The reamer is 254 long overall: before the first part, check the spindle-to-vise daylight with the knee fully down, which must take the reamer out of the collet, the part standing in the vise, and the reamer's run out of the far face; if it does not, clamp the part on the table or on parallels without the vise. Then ream with the part clamped square in the vise with its seat axis on the spindle (indicate the pilot first), slow speed, cutting fluid, a steady feed through and out the far side, and the spindle stopped before the reamer is withdrawn. No boring head and no floor to face. These are the four carriers 15-31 (the library's two and the cartridge's two are one part since #427) and the library shaft plate 15-113 (#496 in place of the machined block 15-16; SendCutSend CNC since #497, its seat machined as the same 21.75 pilot): five seats in one set-up. The idler cheeks' 625 seats (15-15, 15-68) arrive lasered at 15.3 (#480: 15.5 left the outline under SendCutSend's 1.9 web): open them to about 15.75, then ream to 16 H7 (16.000..16.018). Check each with a bore gauge over its whole depth.
- Every hole of a laser part arrives finished (#497): no laser part has a hole to drill, tap, countersink or counterbore in house, and none has a pocket to mill or a template. SendCutSend lasers every clearance hole, slot and window, taps every tapped hole (order those parts with tapping, #473) and and no laser part has a countersunk hole: order none with countersinking (#497; the only flat heads left are on the machined 15-43, whose countersinks SendCutSend CNC machines). Each `_holes.txt` says who makes each hole, and the check report's Part files section lists the parts and gates it: a laser part with owner hole work fails the build. A tapped hole across a laser part's sheet counts as through when the sheet's material spans it, whatever the screw's length (#480).
- Every flat head of the towers is DIN 7991 (#497: was ISO 10642, whose heads stood 0.4 to 0.6 proud in SendCutSend's 6 / 8 / 10 mm countersinks). A head sits flush or up to about 0.3 under the face.
- The screws that were tapped into a plate's edge go into DIN 562 M3 square nuts (5.5 square x 1.8) in laser windows (#497): the idler cheeks' draw screws (15-15, 15-68; M2.5 thin square nuts, 5.0 x 1.6, 18-8), the pad disc screws in the pad arms' top edges (15-23, 15-24), tab A's three screws in its end and its two clamp screws (15-21). Drop each nut into its window before its screw; a dab of grease holds it there. The nut cannot turn in its window.
- Tab A (15-21) has no pocket (#497): the rack (15-69) lies on its face, and its two clamp screws go through the clamp plate, the belt and the rack into square nuts in tab A's windows, which carry the belt's pull in bearing. Tab B (15-22) is printed in PET-CF with the rack's pocket in it, and its five M3 screws thread-form into its printed pilots: drive each in once, straight, by hand, and do not over-tighten (no heat-set inserts). Tighten them to 0.22 N.m. A printed thread takes about three reassemblies; after that, or when a screw turns without tightening, reprint tab B.
- Before carriages C and D go on (#480): thread an M2 into one hole of each MGN7H block and measure how deep it runs to the floor. The model takes HIWIN's 2.5 thread depth (ASSUMED for these blocks): the M2 x 6 (+x column) and the M2 x 8 (-x column) each engage 2.24 and stop 0.26 short of the floor. If a block's depth is under 2.5, tell the storage lead before assembly: the screw lengths are then set from the measured depth, so no screw bottoms.
- Library rails' height (#501): stand each MGN12 rail's lower end on its ledge of the foot 15-11 (or up to 0.2 over
  it, a feeler under the end) while you mark and drill its holes, so the ledge top never stands over the rail's end. The
  edge along the ledge's top is sharp; if it is not, check the rail still lies flat on the tube there.
- Drill the spines' rail holes through the cut rails, not to the model's coordinates (#435): M3 tapped in the library tube (15-80) in every second MGN12 rail hole (a 50 pitch) and both end holes, 7 per rail, none on the foot (#481; the skipped holes can be added later); M2 tapped in the cartridge tube and the saddle at the MGN7's 15 pitch, 17 per rail, none within 2 of the saddle-to-tube joint or in the saddle's rail relief.
- The rail screws are the black class 12.9 socket heads (McMaster 91290A113 M3 x 8 for the MGN12 rails, 91290A013 M2 x 6 for the MGN7 rails, #481), not the 304 stainless kits: the check report's Rail screws rows are rated at 12.9.
- Before the bench (#481 review): read HIWIN's rail-bolt torque table (its MGN catalog) for the M2 and M3 rail screws, and compare it with the ASSUMED 0.6 N.m (M3) and 0.25 N.m (M2) in the torque table below. If HIWIN's value is lower, use it; if it is higher, ask the storage lead first: the M3 is limited by the thread strip of the 6061 tube's 3.175 wall, not by the screw.
- Measure the cartridge spine tube's bore (15-37, nominal 12.95 square). The saddle spigot 15-60 is fitted to it at most 0.05 a side. Either mill a larger bar to size, or shim the 1/2 in bar with steel shim stock on its +x face and one y face. Never shim the -x face: the clamp screws go through it. Keep the shim off the 1.5 mm groove down each y face. Slide the spigot into the tube before anything is fastened: it must enter over its full 50 mm without force.
- Pass each cartridge pad through its printed tube (15-61, 15-62), both ways, over the tube's full height, before assembly. Print the tubes with the axis vertical and the seam on the slot side, away from the pad's path.
- Look down the cartridge spine tube 15-37 (6527K97) with a light for an internal weld seam before anything is fitted (#482; no seam is in the model). If there is one, turn the tube so the seam lies on a y wall, over the spigot's 1.5 groove, or file a relief over it where it meets the spigot 15-60. Fit the spigot (above) before you drill any rail hole.
- The printed spacers carry their number as edge notches on both end faces (#482): 15-73 has 1, 15-74 2, 15-75 3, 15-76 4, 15-77 5, 15-78 6 and 15-79 7 (1.0 wide). Count them before each spacer goes on its shaft.
- Break the StorageTie's (15-47) top edge to about R0.5 with a file over its whole length: a hand reaching over the cartridge tower meets it (#482).

## Library shaft plate 15-113 (the floating bearing)

- 15-113 (#496, replaces the machined block 15-16) holds the library shaft's third 608 (a plain 608, not flanged) as the floating bearing. #441 locates the shaft at the two carriers, so nothing pushes this bearing along the shaft.
- The plate is SendCutSend CNC 6061 with a base flange (v02, #497, absorbing #503). Its seat arrives as the 21.75 pilot: ream it to 22 H7 with the carriers (On arrival, above), then check it with the bore gauge over its whole depth. On 15-113 the M3's hole runs 1.4 beside the seat's -x side: ream with a light feed and cutting fluid, and gauge the bore there over its depth; if it reads undersize beside the hole, the web has sprung: stop and ask the storage lead. The 608 (22 OD) slides in the reamed seat, as in 15-16's. A 22.2 bore cut to size was tried first and refused (#496 review): at its largest it left the shaft's stall bending 9 um from the rule. Slide the 608 into the middle of the plate. Push on the outer ring only.
- It stands on three shim stacks and is held by two screws (#497, absorbing #503): one M3 x 50 socket head from a step in its top's -x corner, down its -x side into the sole's tapped hole (its shims 7 across, round the screw); one M4 x 12 socket head through the tab on its +y face into the sole's tapped hole (its shims 9 across); and, with no screw, a pad of shims (9 across, the M4's washers) under a thin foot that runs from the body's -x end out to the tab's y, which takes the plate's tipping in compression (the M3 then carries about the uplift alone). One screw each side of the shaft keeps the plate from turning about it. Nothing stands under the sole. The stacks set its height so its seat takes the shaft's line: fit, then tighten.
  1. With the two carriers screwed down, slide the shaft through both F608s, the pulley and 15-113's 608, the plate's two screws in but loose, and no shims.
  2. Turn the shaft by hand: the plate hangs on the 608 at the shaft's line. Read the gap under each screw's support (the -x end and the tab), beside its screw, with feelers (to 0.025). Expect 0.1 to 1.9; outside that, stop and check the carriers' seats.
  3. Lift the plate off its screws, lay a shim stack equal to each gap (to the nearest 0.05, from the shim assortments: 7 OD at the M3, 9 OD at the M4) round each screw hole, and refit the plate on the stacks; run the screws in snug, not tight.
  4. Read the gap under the foot's end (the 2.5 thick foot under the body's -x end) with feelers and build the pad's stack of 9 OD washers to light contact: it slides in with a light drag, no preload. Fix the pad's shims to the foot's bottom face with a dab of adhesive or a piece of tape: this only keeps them in place when the pad unloads; no load is carried by it.
  5. Turn the shaft again: it must turn as freely as before, with no tight spot. Then tighten the M4 to 0.4 N.m and the M3 to 0.25 N.m (Threadlocker and torques).

  | Measured stack under a support | Screws |
  |---|---|
  | 0.1 to 1.9 | M4 x 12 socket head through the tab (McMaster 91290A148) and M3 x 50 socket head down the -x side (McMaster 91290A137): one length each keeps the tip inside the sole's bottom and enough thread for the strip gate over the whole range (the check report's 15-113 lines) |

  A stack outside 0.1 to 1.9 means a seat is out of tolerance: stop and measure the carriers' and 15-113's seats.
- The outer ring slides in the bore. Its inner ring sits between the drive pulley's flange (-y) and the collar (+y), at least 0.5 from both (the check report prints the gaps), and those bound its walk: at either end at least 5.0 of the outer ring stays in the bore (the check report's 15-113 line).
- At the -y end of that walk the printed drive flange 15-33 (25 OD, 1.5 PETG) can touch the outer ring's face, and at the +y end the collar can. This is accepted, with no spacer (#481 review): the floating 608 carries no axial load (the carriers' F608 pair locates the shaft, end play 0.1 to 0.3 after the shim rings of #498), so it reaches a stop only by creeping along its bore; there the force on it is only what slides the outer ring in its bore, and the shaft turns at most 20 RPM (20 mm/s over the 30T GT2 pulley's 60 mm a turn). The rub wears the PETG flange, not the bearing. At service, look for a polished ring on 15-33's face; if one shows, fit a printed 8 x 12 ring between the flange and the inner ring to close the gap.

## Library spine foot 15-11 and tube

1. Stand the foot on its base. The foot's integral spigot fills the -x end of the tube's bore. The bore's +x part stays open for the library beam pigtails (#502; the two beam cables before).
2. Lower the tube over the spigot onto the foot's top.
3. Put the fin on the tube's -x face.
4. Fit 2 x M5 x 16 socket head screws from the fin's -x face, through the fin and the tube's -x wall, into the spigot's tapped holes. Use medium-strength threadlocker and tighten to 4.5 N.m. Each tip stops 1.86 short of the open bore, so the cables are not touched.
5. The foot's y faces are relieved 0.3 under each rail. Each rail seats on the tube only. Do not put a rail screw into the foot.
6. The PE lead's hole is at z 72 in the tube's -y wall, above the spigot.

## Cartridge saddle 15-38, spigot 15-60 and spine 15-37

The joint is made from the top, before the tube goes on. Nothing can be reached from below the base bar (a probe of the model on 2026-12-07 put every head position there under 1 mm from the drive pulley's hub flange), from the -x side of the saddle (0.25 to the worm housing), from its y faces (the rails) or from +x (the box's slide line).

1. Stand the saddle on the base bar 15-41 with its ground face toward -x, over the bar's tapped M5 hole.
2. Put the spigot on the saddle, its counterbore up.
3. Fit one M5 x 90 socket head screw through the spigot and the saddle into the base bar. Use medium-strength threadlocker and tighten to 4.0 N.m. This one screw clamps the spigot, the saddle and the base bar together. Its tip stands 3 under the bar, 2.45 from the pulley's hub flange: do not use a longer screw.
4. Lower the tube over the spigot onto the saddle's top. Epoxy in the spigot's gap is allowed as an extra; the joint does not rely on it.
5. Fit 2 x M4 x 6 socket head screws from the tube's -x face (z 101 and 129) into the spigot's tapped holes. Use medium-strength threadlocker and tighten to 1.35 N.m: no more, since only about 2.2 of thread engages before the spigot's axial bore. These screws clamp the tube's -x wall onto the spigot, so friction holds the spine. The spine's base moment changes sign as C fills and D empties, so a loose fit would move the pads at every refill. The clamp holds in normal running and under a hand bump; a stall (S2) can slip it, so re-teach the cartridge picks after a stall, with the wheel inspection.
6. The MGN7 rails' M2 screws go through the tube's y walls at x 245. Their tips may stand at most 1.5 inside the wall: the spigot has a 1.5 groove under each rail, and a longer screw bears on the spigot.
7. The saddle's y faces have a 0.3 x 3 relief band at the joint under each rail. Below the band the rail seats on the saddle, above it on the tube. Check the two faces flush under each rail with a straightedge across the joint. Where the tube is low, shim under the rail.

## Order of assembly

From the tower audit (#435), with the spine base joints above. #442 puts every tower on a sole plate held to two 2020
bars (Mounts, below); #441 adds the worm housings' hold-down and the worm stage steps (Worm stage, below).

Library (on its sole, 15-13, on the bench: since #497 every screw comes from above into SendCutSend's taps, and
nothing stands under a sole; the spine foot's two ears screw in from above, #500):
1. The bearing carriers (2 x M4 x 10 button head each, from above through the foot into the sole's tapped holes, 0.55 N.m, #497), and 15-113's 608 in its seat. 15-113 goes on its shim stacks once the shaft is in (step 3; Library shaft plate 15-113 above: fit, then tighten).
2. The lower housing half over the carriers (its slots are open at the bottom), with its 4 x M3 x 10 low head from
   above through the cavity floor's corners into the sole's tapped holes. Then the wheel and its two drive spacers into
   the cavity.
3. The shaft from +y through the shaft plate's 608, the pulley and its flanges, carrier 2, the hub-side spacer, the
   wheel, the face-side spacer and carrier 1. Then the collar, the wheel's roll pin and the end play check (Worm stage).
4. The worm unit (Worm stage), then the upper housing half, its 2 studs and the motor's 4 screws, which join the
   motor wall's two halves. The motor wall splits at the worm axis, so the motor goes in and
   comes out from above with the worm (#441); it no longer needs +x room past the cartridge housing.
5. The spine: foot, tube and fin as above; the foot's two ears (#500) with 1 x M5 x 16 each, vertical, from the ear's top into the sole's tap, at 1.0 N.m (the torque table) and the fin's 2 x M4 into the tube's -x wall (#427). Then the rails with their blocks (screw the rails to the tube on the bench
   first: rail A's lower screws are 13.46 from the lower housing, against about 18 for a 2.5 key; review #451; the rail stops are ledges of the foot 15-11 since #501, nothing to fit), the carriage plates (all 8 M3 block screws first; plate A's +x column button heads (ISO 7380), at least 1.0 from the worm housing at the lowest pads, whose halves 15-29 and 15-30 are trimmed for them: plate A is steel, and SendCutSend countersinks no steel; the rest socket heads, #427, #497), the bias bar's two layers (4 x M3 x 12 button head from plate A's outer face through the inner layer 15-20 (.074) into the outer layer 15-116's (.250) tapped holes, #497) and the tabs (3 x M3 each from the plate's outer face: button heads into tab A's square nuts, socket heads into tab B's printed pilots, #497). Then each pad arm (#440): its root block onto the plate's ear (2 x M4 x 25 socket head, from the block's free face), then the arm against the block with its notched root pressed onto the plate (2 x M3 x 25 button head (#497), from the block's -x face through the arm, a washer and an M3 nut on the arm's +x face, #473; reach the nuts with the cages off and pad A (B) parked at 231.1, After a stall), then the disc and the ring (#497). Both pads alike (#497): first the ring onto the disc's two layers (A: 15-25 under 15-117, mild steel .187 each; B: 15-26 under 15-120, 6061 .125 each) with 3 x M3 socket head from under the lower layer into the ring's tapped holes (A x 12, B x 8; 0.2 N.m), then the disc with 2 x M3 socket head through the upper layer's windows and the lower layer into square nuts in the arm's top edge (0.6 N.m). No screw head stands in a ring's pick face. The arm covers block screw heads (two on A, one on B), so take the arm off before those screws.
6. The head plate with its cheeks on their 4 draw screws (M2.5 x 12 socket head, backed off: the cheek tops 2.5 under the plate),
   the 625 bearings, the pulley and its shaft; the two angles 15-82 (each 1 x M4 into the tube's wall, tapped, #416,
   and 1 x M3 from the plate's top into the angle, #497). Each draw screw goes into an M2.5 thin square nut (18-8, 5.0 x 1.6) in its
   cheek's window (#497). Then the belt, the racks and clamp plates (Belt, below).
7. The StorageTie, then the cages (Library cages, below) and the stacks (#458). First the -x bracket 15-88 under the head plate's arm: 2 x
   M3 x 30 socket head from under the bar, through it, into the arm's holes (tapped by SendCutSend, #497). The +x bracket 15-87 goes on with the cartridge spine
   (Cartridge, step 5). Then the tie: its end under the arm against the bar's -y face and its +x end against 15-87's
   upper part, 0.5 off the spine; 2 x M3 x 8 socket head at each end from the tie's -y side, tapped in the bracket.
   Tighten the bracket screws before the tie's, so the tie takes no bend. Its PE lead goes on a 5.5 hole with an M5
   nut.

Cartridge (the control box out: the cartridge shaft goes in or out only with the box lifted out; on its sole, 15-63):
1. The bearing carriers (2 x M4 x 10 button head each, from above through the foot into the sole's tapped holes, 0.55 N.m, #497), the lower housing half (4 x M3 x 10 low
   head from above through its floor's corners, tapped in the sole) and the wheel with its two drive spacers.
2. The posts (standing on the sole; 2 x M4 each from the base bar into their tops, #427), the bottom idler block and its angle (2 x M3 button head from above, #497,
   tapped into the sole), and the base bar. Then one M5 x 60 socket head per post on an ISO 7089 washer, from the bar's top
   through the bar and the post into the sole's tapped hole, 1.1 N.m (#497: no countersink in the sole's bench face). Build the bottom idler on its block before the lower housing goes on: the
   axle, the shims, the idler and its thin nut, torqued with threadlocker from -x while that side is open. The lower
   housing is lowered over the nut afterwards (its full-height relief passes it; the check report tests it, #439);
   with the housing on, the nut can no longer be held (#451).
3. The shaft from +x, then the pulley under the base bar, the roll pin and the end play check, the worm unit and the
   upper half and its 2 studs (Worm stage).
4. The saddle, the spigot and the axial M5, then the tube and its 2 x M4 (above). Then the rails and blocks, and
   carriages C and D: per block, two steel clamp bars (15-86), one per screw column, and 4 x M2 socket head, two
   through each bar's notches, 0.12 N.m, measured with the scale (Threadlocker and torques): the printed plate keeps the preload low (#427). A bar
   has no holes: two notches open on one long edge take the screws. Put both bars in with the notches toward the
   plate's -x end, each pushed home against its pocket's closed end; then the notches sit on the screw holes. Seen
   from the plate's outer face (#460):

       plate -x end |>  [<-x bar  ]|   ...web root, groove...   |[<+x bar     ]  <| plate +x end
                         ^ notched edge     closed ends |...|         ^ notched edge

   A +x bar turned round covers its screw holes. A -x bar turned round only lines up when it stands 2 mm out past
   the plate's -x end: it must end flush inside the plate.

   - The -x bar slides into its pocket in the boss (the 1/16 in step on the plate's -x part) from the plate's -x
     end, under the web's root. It takes 2 x M2 x 8, driven through the web's 4.5 access holes with a 1.5 hex key.
   - WARNING, the +x column: the +x bar slides into its pocket from the plate's +x end and takes 2 x M2 x 6 only.
     An M2 x 8 there bottoms in the block's 2.5 thread: the driver reaches its torque and nothing is clamped. Its
     head then stands about 1.7 above the others, the only sign. Keep the two lengths in separate trays, count the
     x 6 into the +x column before you start, and check that every +x head sits on its bar.

   Recheck the torque after a day; a printed joint creeps.
5. The StorageTie's +x bracket 15-87 on the spine's -x face under the tie's line: 2 x M4 x 8 socket head in its
   counterbores, tapped through the spine's wall, 0.4 N.m at most, measured with the scale (Threadlocker and torques); the tips stop 0.6 short of the bore, where D's beam cable runs, so
   use no longer screw. That margin rests on the tube's nominal 0.120 in wall: measure the wall at the -x face before
   drilling, and after fitting check with a probe through the bore that no tip stands in it. The spine's PE lead is now at z 262, under the bracket (#458). Then the idler head, the belt,
   the StorageTie (Library, step 7).
6. The C and D tubes last. They sit 38 over the housing; for service the housing's halves lift under them and leave
   toward -y (Worm stage, Service).

Other limits found by the audit:
- The library shaft needs about 92 mm of room at +y to go in, and cage B's loose leg at 30 deg (15-104, where the
  spider leg B1 stood) is 87.5 away: fit the shaft before cage B, or lift cage B and take that leg away first.
- A carriage leaves its rail only with the head plate (library) or the idler head (cartridge) off.
- To change a wheel after a stall, the shaft comes out through its bearings.

## Mounts (#442)

On receipt of the soles, file the library sole's top edge 1 x 45 deg where the U cable crosses it (x 23..34 at its
front edge y 113 and its back edge y 222; control box lead). The strap spacers come finished (McMaster 94669A085,
14 mm, #501): nothing to cut or deburr.

On receipt of the soles (storage lead, 2026-12-08; MIC-6 cast plate first since #473):
1. Measure each sole's thickness.
2. A straightedge and feelers on the top along its drive shaft line: the library sole within 0.136 over its 123 along
   y, the cartridge sole within 0.082 over its 58.5 along x (the bows that tilt the 608s to 10 arcmin; the 15-10
   checks, Mounts, "receipt").
3. A sole over its limit: fly-cut that area flat on the knee mill, in one setup, lightly clamped; the sole stays at
   least 6.0 thick. The top is the datum for every part on it; the bottom's bow goes into the shims.
4. Write each sole's final thickness on it: the shim under each strap's bar end follows from it (Mounts step 6).

Nothing screws into the bench. In this order:
1. Read the owed measurements first: the lower members' section and inner slot height (M1), the gap at each bar
   (M2: order each bar from Misumi as HFS5-2020-L, L that gap less 2, #501), the bench under the footprints (M3) and
   what is already in the strip (M4).
2. Four cast 2020 corner brackets from the control box frame kit's spares (#498; they replace the end angles 15-67)
   on the front and back members' inner-face slots, an M5 and a T-nut (the kit's) each, loose. Bar L's on its +x
   side, bar M's on its -x side, each bracket centred on the slot line (z 10).
3. The bars against the brackets (an M5 and a T-nut in each bar's side slot, which slides along the bar), 1.0 off
   each member, then tighten.
4. Each sole with its tower's lower parts on it (above) goes onto the bench beside its bars.
5. The straps (15-85, four alike since #482, and the bridge 15-66) onto the bars' tops: an M5 and a T-nut in each bar's top slot (the strap's slot takes
   +-1.5 in x), and at each sole screw an M5 x 25 socket head with two washers through the strap and a stock 14 mm
   spacer (McMaster 94669A085, uncut, #501) into the sole's tapped hole. Snug only.
6. Register the towers in y with a gauge from the front member's inner face: at their drawn place to 0.5 behind it,
   never in front (column D's axis is at the head's front reach). Shim under the soles' corners (at most 1.6) until
   each spine stands plumb to the square in x and y, and both soles' tops are within 0.05 of each other across bar M
   (a straightedge across it). Measure each strap spacer's length (14 +-0.13). Put shim stock (9301K5) under the
   strap's bar end equal to that sole's shim plus (its measured thickness + that spacer's measured length - 20), about
   0.35 on a 6.35 sole (#501: the spacer is the stock 14, not cut to 20 less the sole), to the nearest 0.05, so the
   strap stays level, then tighten the straps. Record the soles' rise: the pick program adds it to every storage Z.
7. The rest of each tower, then the T-slot tie mounts, the adhesive tie bases (bench cleaned with alcohol) and the
   cables (`CableTies`). The U cable runs on the sole beside bar L's +x face, under the straps J1 and J2, tied to bar
   L's side slot; it never goes over a strap's screw, and its ties hold it against bar L, never onto a spacer.
8. Teach every pick (XY and Z) on the machine: the shims move the faces up by as much.

## Worm stage (#441)

Both towers' worm stages are built the same way. The parts are in the BoM; the checks are under "Worm stage pin,
hold-down and location" in `15-10_Belt_elevator_v04_checks.txt`.

Before assembly:
- Face each worm wheel's hub 2.0 shorter (10 to 8), on a lathe or on the knee mill in soft jaws with an end mill.
  Do the spare the same way before it goes on the shelf. The hub then leaves room for the 608 that stands out of its
  carrier.
- Co-drill each wheel and its shaft together: the wheel on the shaft at its place (a gauge block from the shaft's
  end), clamped in a V-block jig on the drill press, the 2.0 cobalt drill (McMaster 2771N43, #501) through the hub and the shaft at the hub's middle, 4.0
  from the tooth band. Use cutting oil, a sharp bit, a low speed and a steady peck feed: the shafts are 304 since #501
  (Misumi SSFR8, not hardened), which work-hardens if the bit rubs and drills harder than 303. Keep the hole off the shaft's
  set-screw flat (it is under the pulley's hub, at the other end). Deburr and mark the wheel's clocking on the shaft.
- Push each flanged F608 (McMaster 57155K629) into its carrier's reamed through bore from the carrier's cavity face,
  until its flange (25 x 1.5) sits on that face (#481). The flange is the 1.5 that #441's 608 stood out of the face, so
  the bearing's place and the spacers do not change (the spacers are 0.15 short each since #498: end play 0.30 as
  drawn). Each flange stops its bearing moving outboard:
  the shaft's thrust either way goes from a spacer into one bearing's inner ring and out through its flange.
- No heat-set inserts. The lower half's 4 hold-down screws thread into the sole; at the left wall 2 M3 studs (threaded
  rod bought to length, Misumi FABS3-94, #501) run down through both halves into the sole; at the motor end the motor's 4 screws join
  the halves.
- Fit each worm's 626s into the left wall's blind seat (against its lip) and against the rib's shoulder only when the
  worm unit goes in.

Pinning and end play:
- With the shaft through both carriers and the wheel, and the spacers on either side of the wheel, turn the shaft
  until the holes line up. Sight through the 3 mm hole in the housing's left wall, and gauge with a 1.9 mm drill
  shank.
- The one tool for the wheel pin is the 2 mm hardened rod drift (McMaster 2900A118, 2 mm -0.005/0, 85.7 long): no pin
  punch is bought (owner 2026-12-09, #494). Mark it at 22 and at 55 from one end. Push the 2 x 30 spring pin (McMaster
  91611A114) in through that hole with the drift, to the 22 mark, until it sits centred in the hub. To take it out,
  drive it toward the motor end with the drift guided in the housing's 3.0 hole: grind the rod's end square first,
  wear eye protection (a hardened 2 mm rod can snap), support the housing under the pin, and use light taps; start it
  with the drift held short (no more than about 10 of it standing out of the hole, so the thin rod cannot bow), then
  go on to the 55 mark (#481 review; the storage lead's notes, 2026-12-09, #494): the pin frees the shaft at 41 mm of
  reach and drops into the cavity at about 52.
- Check the shaft's end play with feelers: 0.1 to 0.3. The printed spacers are 0.15 short each (#498), so it is
  not under 0.1 from the spacers' print tolerance; if a shaft still reads under 0.1 (the carriers and the hub add
  their own tolerances), print that spacer again 0.1 shorter, never sand it. Over 0.3, slip shim rings onto one spacer, 0.1 each: 8 x 12 x 0.1 on a drive
  shaft (Misumi PACK10-CIMRS8-12-0.1), 6 x 10 x 0.1 on a worm shaft (PACK10-CIMRS6-10-0.1), at most 2 a shaft. Never
  use an 8 x 14 or 6 x 12 ring: its OD reaches past the inner ring onto the shield. The 8 x 12 ring's OD equals the
  608's da max, so caliper the rings on arrival and use none over 12.0. Do the same for the worm shaft
  once the worm unit is in.

The worm unit: the worm on its shaft (set screw on the flat), the left spacer (15-77) and the rib spacer, the two
626s, the coupler and the motor. Lay it into the lower half's half-bores, the motor's pilot in the motor wall's lower
half-bore. Push the worm to the middle of its end play (0.15 each way as drawn) before you clamp the coupler, so the motor's
bearings take no thrust. Then the upper half and the motor's 4 x M3. Turn each stud into the sole through both
halves with two nuts locked together, threadlocker on its lower end, until its tip stops 0.5 over the sole's bottom;
then a washer and a nut on the step in the housing's top corner, snug (about 0.2 N.m). The studs hold the upper half
by tension, not by preload.

Service (the inspection after a crash, or a wheel swap):
- Library: unload column A and lift cage A off as one unit first (Library cages, below). The upper half sits 2.0 under
  cage A's base ring and needs 9.5 to clear its 626s.
- Cartridge: run carriages C and D up. The housing's +x face is trimmed 1.0 inside the spine, so its halves lift out and leave toward -y.
- Take the 2 studs' nuts off, unscrew the studs (two nuts locked together), take the motor's 4 screws out and lift the
  upper half 12 off its 626s, then take it out
  sideways (cartridge: toward -y, under the tubes). The worm unit then lifts 12 out as one piece, with the motor. The
  wheel's teeth, the pin and the left wall and rib are then in view.
- A wheel swap: the rib's lower half-bore sits over the wheel's rim, so the wheel comes out inside the lower half.
  The 2 studs are already out (with the upper half): the lower half cannot rise over a stud's 94. Draw the shaft
  out through its bearings and take its two spacers out (library: from +y, with cage B off too, as
  above; cartridge: from +x, only with the control box lifted out). Take the lower half's 4 low head screws out from
  above with a 2 mm hex key (their heads overlap the wheel's rim in plan, so they stay loose in their pockets and come
  out with the lower half), then lift the lower half straight up off its carriers (their slots are open at the bottom)
  with the wheel inside it, and take it out sideways (cartridge: toward -y, under the tubes). The sole, its straps,
  shims and plumb are never touched; re-teach the picks after. Drill
  the spare's hub through the shaft's own hole in the jig, or co-drill it with the spare shaft.

## Library cages (#482)

**Do not print 15-98 to 15-101: they do not fit the mirrored mask (#530). Their redesign, #531, is parked.**

Each cage (A, B) is one unit: a printed top ring (15-98 A, 15-99 B), a printed base ring (15-100 A, 15-101 B) and
eight 6 mm stainless rods, 240 long, epoxied into both: six guide rods, two on each side of each lobe ear, and two key
rods at 30 and 150 deg. The cage stands on two loose printed legs (15-104) on the bench and on a printed socket
(15-102 A, 15-103 B) on the spine fin's -x face, and lies with a tab on the head plate 15-14. The checks are under
"Library cages" in `15-10_Belt_elevator_v04_checks.txt`.

Print notes: print each top ring flat, its top face up; its tab (onto 15-14) stands 1.5 over the plate's top on a
bridge and needs supports under it. Each top ring's print STEP carries a breakaway tie across its front (label) gap:
it holds the C shape true while the rods are epoxied; cut it off flush after the epoxy cures (a mask's label ear
passes there). The 1 x 45 deg lead-in on the top ring's inner top edge runs into the rod holes' inner edges by up to
0.6: the epoxy fills it.

Build (once):
1. The 16 rods come to length, 240, with chamfered ends (Misumi PSSFG6-240, 304 with hard chrome, non-magnetic,
   #501): nothing to cut. Abrade each rod's two bonded ends with 120 grit (the epoxy holds poorly on bare chrome).
   Check each rod
   slides through a 6.2 hole of a ring.
2. Lay the top ring upside down on a flat plate, push the eight rods into its holes until they stand on the plate (the
   rods' tops are flush with the ring's top face), then lower the base ring over their other ends until the rods' ends
   are flush with the base ring's bottom face, the face the peg stands on. Check the rings parallel at
   240 apart with a square at three places, then fill each hole with epoxy (the beam holders' epoxy) from the outer side. Let it cure on the
   plate.
3. Screw the two M3 x 6 set screws into 15-14's two tapped holes at each cage's tab until their tops stand 1.5 over
   15-14's top face (a 1.5 feeler as a gauge), flush with the tab's top. They are the cage's top locating pins.
4. Screw each socket to the fin's -x face: 1 x M3 x 16 socket head through its counterbore, tapped through the fin,
   with the socket's lip pressed against the fin's edge (A: its -y edge, B: its +y edge), which keeps the socket
   from turning about its one screw.
5. Stand the two loose legs where they go (15-10's model: A at 240 and 330 deg, B at 30 and 120 deg, under the base
   ring's outer edge).

Fit (seat) a cage:
1. Park the head off the library, and the cage's pad anywhere (the rings pass the pad, the pad arm and a loaded stack).
2. Hold the cage over its column with its tab over 15-14 and its front arrows (the two debossed arrows on the top ring,
   either side of the gap) toward the front, lower it straight down: the base ring's peg goes into the socket, the tab's
   two holes over the set screws. Cage A's tab cannot reach 15-14 on column B, so each cage fits one way only.
3. Slide each loose leg under the base ring's outer edge and add M5 washers under it until it just carries the ring
   with the tab lying on 15-14 (the legs stand on the bench, the tab on the tower).
4. Lock: the knurled M3 x 16 thumb screw (McMaster 99607A273, flared collar, the owner's generic lock of 2026-12-09,
   #494), as bought, uncut, into the boss on the socket's -x face, through the peg and into the socket's +x wall,
   finger tight: the peg then hangs on the screw in double shear (the checks hold it at 150 N up, over the tower's 94
   to 110 N stall). The first fit forms the thread in the printed walls: pliers on the collar are allowed for that
   first fit only, finger tight after. Its collar seats on the printed 2.0 boss round the hole, so it gets about 3.0
   to 3.5 of thread in the +x wall and its tip stops about 3.6 to 4.1 short of the fin.

Lift a cage off: open the tent's F-STO flap and park the gantry: Y_MIN (rear), the head moved in X off the
library (over the control box side) and at Z0, so the X beam stands behind the cage. Undo the thumb screw,
lift the cage straight up about 336, until its lowest point, the peg's tip, is 1.0 over the front top member (h 421), then carry
it out forward over that member. Before you carry it out, clear the floor path in front of F-STO: the operator panel's arm is
not in the model (#489). A cage only freed from its column (about 260 up) cannot go sideways: the top
members, the side 2040s and C's legs box it in. The check sweeps the lift to the exit height, 1.0 off every
part and 2.0 off the beam parts, and the carry out forward. The X beam's front face at Y_MIN is not measured
yet (owed): check it clears the cage before the first lift. Take the legs away only if you need their room.
Column B is lifted with its stack under the base ring's lift, or unloaded.

Rules:
- Load masks only through column A, each with its label ear to the front, toward the gap in the top ring between the
  arrows (owner, #240). A mask loaded 120 deg off puts its label ear on a key rod and stops at the top: take it off and
  turn it. The ears pass between the guide rods with 0.25 a side; never force a mask down.
- The top ring's top face is 7.0 under S0: a full column's top mask stands one and a third masks over it, at the
  debossed MAX tick (at 300 deg). Do not load past it.
- Load at most 42 masks into the library, A and B together (nA + nB <= 42: the host's fill limit, interface revision N,
  owner 2026-12-09, #494), and enter the counts after every hand load. The columns are sized for 44; the two spare
  slots keep a free slot at every `G28 U` and let the beam B check run, so the full-column and recount hand procedures
  are gone. A home can still be refused when column B was left at its pick height (beam B broken before the lowering:
  the clear-run lowering ends about 2.85 below the home pose); then lift B's top mask and home again. If a column holds
  more than the limit, lift the extra masks off before any home.
- Keep D cleared to its rim (empty it by hand at the end of a run); never type a count for D (nD): the host counts it.

## Belt (#439)

`BELT_TENSION.md` has the gauge, the targets and the bench steps.
1. Cut each loop in two pieces. Library: the lower piece runs from tab A's lower end round the drive to tab B's lower
   end, and the upper piece from tab B's upper end over the idler to tab A's upper end. The lower piece's length sets
   PA + PB (K), one tooth at a time.
2. Library clamp: set rack B (15-69) in tab B's pocket and rack A on tab A's face (tab A has no pocket, #497), lay both belt ends on it, teeth in its teeth, the ends
   short of each other. Fit the clamp plate (15-72) and its 2 x M3 (at the rack's +y side) through the plate and the
   rack into the tab.
3. Cartridge clamp: with the carriage off its blocks, lay the rack (15-70) on the blocks, mesh both belt ends on it,
   and screw the carriage down onto the blocks (its groove is the cap).
4. Library tension: with B at its lowest pad, turn the cheeks' 4 draw screws in turn, at most a quarter turn each,
   cheeks level, until B's upper span rings at the set frequency (131 Hz at 33 N on 239 mm, recomputed for the span
   measured). If the screws reach the stop first, move the upper piece's end one tooth at a clamp and start again.
5. Cartridge tension: with C at its lowest pad, the bottom idler's jack screw (#430), the control box out, until C's
   run rings at its set frequency (130 Hz at 25 N on 210 mm).
6. Commissioning: home U, run the beam B check at a known nB and record the u where beam B trips. The host's beam B
   check reads this calibrated trip (`BeamBTripU`, #396), which absorbs K.
7. Service: any cartridge idler or belt work needs the control box out (the ADR-0015 lift-out), for the jack screw and
   the bottom idler's +x side. The bottom idler's nut is reached only with the lower housing lifted (Worm stage,
   Service).

## Part files (#427)

Every tower part's screws come from one table in `tools/build_belt_elevator.py` (`Fasteners`), the same one its
checks use (Holes in the check report: each screw against every part it joins, its walls and its head). Beside each
part's STEP in `CAD/15_storage_towers/`:
- `<part>_holes.txt`: every hole in the STEP's frame (the corner of the part's bounding box at 0), its size, depth,
  thread, the screw it takes and what makes it;
- `<part>_template.pdf` (a laser part with holes made in house): none since #497, which gates it;
- `<part>_drawing.pdf` (machined, stock and welded parts): three views, the hole table and the fits.
Each library beam arm (15-51 to 15-54) takes 2 x M3 button head into the head plate 15-14, at least 10 apart (#480), so a knock cannot turn the arm about one screw; the check report's beams section gives the worst turn and slit move after a knock. Fit both screws before the holder's bond cures.
Bond all eight beam holders (15-50) to their mounts with epoxy (storage lead 2026-12-08: the holders carry no load, so a bond is allowed). The holder's M2 goes in only where its mount gives the pilot a wall (the check report's Holes section counts them); the other holders are bonded only.

Tap drills are ISO 2306 (M2 1.6, M3 2.5, M4 3.3, M5 4.2), clearance holes ISO 273 medium (M2 2.4, M3 3.4, M4 4.5,
M5 5.5), opened to the sheet's thickness in a laser part where ISO 273 coarse allows it (a rule from before #480, when
the laser cut only holes at least the sheet's thickness; #480 lasers every clearance hole at SendCutSend's least hole).
A hole SendCutSend taps is drawn at its size instead (#473): sheet M2 1.66, M3 2.60, M4 3.41, M5 4.32, which it
resizes to its drill; CNC at the major diameter (M3 3.0, M4 4.0, M5 5.0) for its roll taps.

## Cartridge magazines (#475)

D is a lift-out magazine; C has the same ledges and seat but stays seated until CB2's receiver has fixed ends
(INTERFACE.md, revision L). Build:
- Print two D tubes (15-62 v03; one in the machine, one at the bench) and one C tube (15-61 v03). Print the seat
  (15-89, 15-97) and CB1's receiver bracket (15-90), bonded on the spine's -x face over 15-87 (the bond carries only
  the receiver's weight).
- Pads (#497): each pad is two 6061 layers, a lower 15-46 (.063) and an upper (.125): 15-118 on C and on the D riser,
  15-119 on D's pad. Join each pair first, notches over notches: 3 x M3 x 4 socket head from under the lower layer into
  the upper's tapped holes, snug. On C, fit the pad with its three M3 x 8 low head screws (DIN 7984) in the upper's windows, through
  the lower layer into the web's taps.
- D riser: lay the riser pair on D's pad pair, notches over notches; the riser's three M3 x 4 heads drop into 15-119's
  windows. Fit D's three pad screws as M3 x 10 low head screws (DIN 7984) in the riser's upper windows, through all four layers into
  the web's taps (3.66 engaged; the taps are 15-45's own, 7.0 deep, so the tip stops 3.35 short of the thread's end and
  cannot bottom); snug. One set clamps both, so the riser cannot turn (a turned riser puts solid plate over a ledge). A
  printed carriage (#409) must recheck the heat-set insert's length and the tip's clearance under it before using
  this set.
- Fit each cup to its tube by hand: sand or ream until the tube drops in with 0.05 radial play at most and no rock.
- Fit the seat before the tubes: 15-89 with 2 x M4 x 12 into the spine's -x wall (drill and tap from 15-37 v09's
  drawing; 0.4 N.m at most, 2.45 of thread in the 3.05 wall, as for 15-87) and its leg on bar M (2 x M5 into
  T-nuts); 15-97 with its leg on bar M (2 x M5 into T-nuts). Tie C's riser at z 140 to 15-97's lug.
- Seat switches (D2F-01F-D3), one per cup, fitted with the tube out and the carriage raised:
  - Solder two leads (NO and COM) to the switch and feed them, from inside the cup, down the terminal slot and out
    through the lead channel in the leg's outer face.
  - Hold the switch plunger up and terminals down, its long side along the cup. Lower it through the opening in the
    floor beside the leg, about 3.6 inward of the pocket, to the pocket's floor, then slide it 3.6 outward under the
    cup wall until it stops. The plunger then stands under the tube's bottom edge, in the notch in the wall's foot.
  - Shim it on the pocket's floor (0.2 nominal) so it operates in the last 0.2 of a tube's seat (OT min 0.25).
    Check with a meter: a seated tube closes NO; lifted 0.5, it opens.
  - Fix it with a dab of RTV at its inner end, so it cannot slide back into the opening. Cut the RTV to remove it.
  - Replacing C's switch means lifting C's tube, which carries CB2's receiver. Afterward, seat C on its witness
    line and recheck CB2 with `M757` before the next A move: C2 must read 0 with the beam clear and 1 with a card
    held in it (#489).
- Break the tongue's top edges with a file (a lead-in), and mark each tube's rim and the seat beside it with one
  witness line, notch to tongue.
- Bench check: set each tube in its cup and turn it; it drops 5 onto the floor only with its notch on the tongue. On
  C, check that the tongue's angle puts C's ledges in C's pad notches (look down the bore at the lowest pad).

Swap D (C empty, so D's pad is at its lowest; A referenced; the head parked at the back right, machine X >= 724, Y at
its rear end). No latch holds a tube: never move A with a tube lifted (until #476's seat-switch refusal exists).
1. Lock motion: one sender only (round one's one-sender rule); no other page or button sends while D is out. (A UI
   lock comes with #477; until then this rule is the lock.)
2. Open the tent's F-STO flap.
3. Lift D straight up by its rim, about 290, clear of the front top member, and out. Its stack rides the ledges.
4. Seat an empty D magazine: lower it into the cup and turn it until it drops about 5 onto the floor. It must not turn
   any more, and its witness line must meet the seat's. If it does not drop, it is on the tongue: turn, never force.
5. Hands out of the tower. Then refill C by the handful method (at most 41), with round one's rules for every A move:
   hands off during a move, a move only on a confirm given with hands clear, Stop (`M410`) and not the E-stop to free
   a pinch (`M410` keeps the reference).
6. Close the F-STO flap. Run `G28 A`, `M758 A<nC>` and `M757`.
Empty a D magazine at the bench by tipping it rim down over a tray; the cartridges slide out of the rim.

## Beam wiring at L-J (#502)

The library side of the beams plugs together; nothing is soldered there. Parts: the six library-tower 2167 elements
(their leads end in factory-crimped 0.1 in male pins), Adafruit 826 extension jumpers (how many each element needs:
the check report's Beam junction section), six Adafruit 3894 pigtails, five Adafruit 5971 boards, two board links
(each an Adafruit 4336 plug-to-plug and an Adafruit 4046), the tray 15-138, 0.34 mm2 ferrules and 2.5 mm cable ties. INTERFACE.md, revision R, has the layout.

**Precondition (storage lead, 2026-12-09):** L-J's library beam wiring is not connected to the Mega until #504's
firmware (the emitter-off self-test in `rmr_towers::home()`) is flashed. On this wiring a broken element lead or a
pulled PH plug reads clear, and a home on it drives the column into its top stop and loads its worm wheel. Until #504 is
flashed, the library beams stay on #483's wiring, or the U tower is not homed.

1. Torque strap J5's three screws first (Mounts). The tray covers two of them; it comes off by hand to reach them.
2. Tray: no tape and no tools. Set the tray on J5 about 1.8 north of its place (the middle of the set-down window
   in the check report's hold line), so its two north hooks pass outside J5's north edge. Pull the two snap legs'
   feet out (south) about 3.4, lower the tray flat with its pockets
   over J5's screw heads, slide it south until the north hooks are under J5, and let the snap legs go: their lips
   click under J5's south edge. To remove it, do the same in reverse. Print one tray and fit it before printing the
   final one: the snaps should click, and the tray should not rock. One person with two hands must fit and remove it:
   one hand holds both snap feet out (they sit within about 15 mm of each other), the other moves the tray. If it needs
   a third hand, the snap lips get a lead-in so the tray clicks home when lowered (tell the storage lead). With the
   test print seated, pull one plug's wires straight up with 20 N (about 2 kg on a luggage scale): the tray must stay
   on J5 at the lip that looks shortest (1.0 at the worst print). If it slips, tell the storage lead before reprinting.
   Hold the tray while plugging.
3. At the bench, for each library-tower element: plug its pins into the 826 extensions and those into a 3894,
   colour to colour (red to red, black to black, white to white). An emitter has no white lead, so the 3894's white
   socket stays empty in its own housing. Label each 3894's plug with its element (A Rx, A Tx, B Rx, B Tx, B1 Tx,
   B2 Tx).
4. Feed each pigtail, plug first, through the library head plate's hole, down the spine's conduit and out of the
   foot's +x channel, then along the band (ties L1 and L2). The emitters' plugs go to the tray's south jacks: A Tx
   to E1, B Tx to E2, B1 Tx to E3. The receivers' plugs and B2 Tx's go up the tray's west side and along its north
   edge to the north jacks: A Rx to RA, B Rx to RB, B2 Tx to E3.
5. Land the cables at the bench, one conductor per screw, a 0.34 mm2 ferrule on each:
   - LibraryA's cable (Encore C0763A, 6 conductors): RA takes 5 V, signal A and 0 V (signal A and its 0 V on
     neighbouring conductors); E1 takes 5 V Sw on VIN and 0 V Sw on GND, its SIGNAL screw empty. Fold the sixth
     conductor and the drain back and insulate them.
   - LibraryB's Belden 8771: RB takes 5 V, signal B and 0 V. Fold the drain back and insulate it.
   - The links: a 4336's one plug into E1's north jack, its other plug into a 4046's socket, and the 4046's leads
     into E2's screw block (red VIN, white SIGNAL, black GND); a second link from E2's north jack into E3's block. The
     4046's socket mates a cable's plug, not a board's jack, so it never goes into a board.
   If a ferrule does not fit the board's 2.54 mm block, stop: the fallback is a WAGO 221-413 joining the conductor to
   a 4046's tinned lead, with the 4046 on a 4336 in the jack (control box lead).
6. Seat the boards in their slots, west to east E3, E2, E1, RA, RB, terminal block up, and plug each pigtail into
   its jack. Tie each plug's wires through its tie bar's slot, and the two cables at LJS on the south tie bar, then
   at L3 on bar M. No plug or cable hangs on a board.
7. Commissioning check after any plug work at L-J or P-UL (INTERFACE.md, operating rule 25), not the safeguard:
   block each beam by hand in turn and read `M757`: that beam's key (A, B, C1, C2) reads 1 and every other key 0;
   unblock it and all read 0. A swapped A Rx and B Rx plug (the same plug at RA's and RB's north jacks) fails this. The safeguard is #504's self-test, which
   must be flashed before this wiring is connected (the precondition above).

C's two receivers keep their solder splice at the top of C's riser (3 joints each) until the C lift-out issue moves
them to a junction on the spine's -x face. Each splice also takes a 4.7 k from the receiver's output (white) to its
5 V (red), at the receiver end (#483, control box lead): without it B1 and B2 read broken always and `G28 A` is
refused. Slide heat-shrink over each resistor and each splice joint before soldering, and shrink it after.
After wiring, read `M757`: C1=0 and C2=0 with the beams clear, and 1 with each beam blocked by hand in turn. The magazine seat switches' solder joints are #476's.

## Pulley set screws and witness marks (#482)

- Each common shaft comes with a set-screw flat under its drive pulley's hub, and each worm shaft with flats under the
  worm's and the coupler hub's set screws (Misumi, #501; the 15-10 BoM gives where): no spot-drilling or filing. Turn
  the pulley so one of its two set screws lands on the flat (the other bears on the round shaft), then fit the set
  screws with medium-strength threadlocker.
- Paint a torque-seal stripe across every friction joint after torquing it: the pulley set screws, the shaft collar,
  the spine clamps, the pad arm screws and the StorageTie's screws. A stripe is only a loosening witness: a broken
  stripe means that joint moved. It does not replace the re-teach below: re-teach after ANY stall, stripes intact or
  not (storage lead, #482).

## Bench steps (#482)

- Tooth-jump check at the cartridge drive: with C at its lowest pad, mark the belt and the 30T drive pulley with a
  witness line across both. Push 110 N down on carriage C (a hanging scale), then the same on D at its lowest pad. The
  lines must still meet. Repeat at the highest pads. A line that moved is a tooth jump: retension (Belt, step 5) and
  repeat.
- Jam: if a mask or a cartridge jams in a column, stop the tower with M410 (the sequencer's Stop), then lift the part
  out with a magnetic pickup tool (the masks' and cartridges' steel parts). Never reach in with fingers while the
  tower can move.

## After a stall

A stall (S2, 110 N at a pad) can slip two clamped joints that hold position by friction. After one:
- Inspect the worm wheel of the tower that stalled.
- After any Z crash at a tower (INTERFACE.md rule 22): support carriage A by hand or lower it to its stop first (a
  sheared wheel pin frees the shaft), then open the worm stage (Worm stage, Service) and check the pin, the shaft at
  the pin (twist, an oval hole), the teeth, and the housing's left wall and rib. Then the 15-31 seats (#473): an
  unbounded Z stall bends the 4.0 ligament over each 608 past yield (the check report's Bearing seat ligaments), so
  look for a seat that is no longer round or a crack at its top; replace the carrier if either shows. And the
  library sole around its carriage hole (#473): a crack at its east ligament (a crash's load reaches 1.48 to MIC-6's
  yield there); replace the sole if one shows.
- Shaft twist after a crash (#501): the common shafts are 304 since #501, and the unbounded crash's 14.6 N.m on a
  wheel puts about 755 MPa on the shaft at the roll-pin hole (the 15-10 checks, stress factor 3, ASSUMED), far past
  304's yield (172 MPa as the checks take it), so a crash can twist the shaft there even when the pin survives. With
  the shaft out, sight along it: the wheel's clocking mark on the shaft (Worm stage, Build) must still line up with
  the pin hole, the hole must be round with the pin going in straight, and the shaft must roll straight on a flat plate
  over its length. If any of these fails, replace the shaft with the spare of its length (bought with its flats, the
  15-10 BoM's Spares) and the pin, and co-drill the new shaft with the wheel as in Build.
- Cartridge: re-teach the C and D picks (the spine tube's clamp on its spigot can slip, #436).
- Cartridge: check rail straightness on the cartridge spine: the MGN7 rail joint opens at S2 (#481, the check report's Rail screws), so run a straightedge or an indicator along both MGN7 rails and check each carriage's play; re-torque any loose M2 to 0.25 N.m.
- Library: re-teach the A and B picks (each pad arm's two M3 button head screws into its root block can slip into bearing, #440, #497).
- Library pad arm nuts (#473): to reach them, lift cages A and B off (as for the worm stage service) and park pad A (B)
  at 231.1, mid travel, where both pads stand level: jog U, or turn the U motor's shaft by hand (1.2 mm of pad per turn;
  the worm stage holds the carriage when you let go). A nut driver reaches each arm's two nuts from +x and a hex driver
  their button heads from -x (the check report's Nuts on the through holes: with the cages off both reach at every state,
  so any park height serves). Re-torque them (1.0 N.m) at the same state whenever they are re-torqued (after a stall,
  or for creep in the 6061 arm B).
- Square nut joints (#497, were edge-tapped): check the pad disc to arm screws (2 x M3 into square nuts in each arm's
  top edge), tab A's screws and the idler cheeks' draw screws for a nut that has pulled into its window's wall, and
  tab B's screws for a stripped printed pilot; replace the part if either shows.

## Threadlocker and torques

No torque screwdriver is bought (owner 2026-12-09, #494). The torques below stay the targets. Feel cannot tell 4.5
from 7 N.m, so every joint whose check counts friction or a least preload (the Joints, Spine base joints and Rail
screws rows of `15-10_Belt_elevator_v04_checks.txt`), and the StorageTie's screws, gets a measured torque with no
purchase: a hex key with a mark on its long arm at the length below, measured from the screw's axis, and the lab's
luggage scale or spring balance hooked at the mark (a loop of cord) and pulled square to the arm, in the plane the key
turns in. Torque = force x arm. Pull slowly and stop when the scale reads the value in the table; with threadlocker,
read it while the screw still turns, not the break-away jump. If the arm cannot swing at that length, mark a shorter
one and pull F = T / L. Wear eye protection with the small keys. (Storage lead's rule, 2026-12-09, #494.)

| Joint (Threadlocker and torques row) | Key | Torque | Arm | Scale reading |
|---|---|---|---|---|
| Library tube on the foot's spigot, 2 x M5 x 16 | 4 mm | 4.5 N.m | 60 mm | 75.0 N, 7.65 kg |
| Library foot to the sole through its ears, 2 x M5 x 16 (#500) | 4 mm | 1.0 N.m | 60 mm | 16.7 N, 1.70 kg |
| Cartridge spigot and saddle to the base bar, M5 x 90 | 4 mm | 4.0 N.m | 60 mm | 66.7 N, 6.80 kg |
| Library pad arm root block to the plate's ear, 2 x M4 x 25 | 3 mm | 2.0 N.m | 60 mm | 33.3 N, 3.40 kg |
| Cartridge tube on the spigot, 2 x M4 x 6 | 3 mm | 1.35 N.m | 60 mm | 22.5 N, 2.29 kg |
| Library pad arm to its root block, 2 x M3 x 25 button head | 2 mm | 1.0 N.m | 50 mm | 20.0 N, 2.04 kg |
| Cartridge base bar and posts to the sole, M5 x 60 on a washer (#497) | 4 mm | 1.1 N.m | 60 mm | 18.3 N, 1.87 kg |
| Bearing carriers to the soles, M4 x 10 button head (#497) | 2.5 mm | 0.55 N.m | 50 mm | 11.0 N, 1.12 kg |
| Library shaft plate 15-113 to the sole, M4 x 12 through its tab (#497) | 3 mm | 0.4 N.m | 75 mm | 5.3 N, 0.54 kg |
| Library shaft plate 15-113 to the sole, M3 x 50 down its -x side (#497) | 2.5 mm | 0.25 N.m | 20 mm | 12.5 N, 1.27 kg |
| Square nut joints, M3: the pad discs to their arms, tab A to its plate, clamp A (#497) | 2.5 mm (2 mm for tab A's button heads) | 0.6 N.m | 50 mm | 12.0 N, 1.22 kg |
| Tab B to its plate, 3 x M3 into its printed pilots (#497) | 2.5 mm | 0.22 N.m | 20 mm | 11.0 N, 1.12 kg |
| Clamp B, 2 x M3 into tab B's printed pocket floor (#497: a short thread, hold-down only) | 2.5 mm | 0.08 N.m | 15 mm | 5.3 N, 0.54 kg |
| Pad rings from under the disc, M3 x 12 (A) and x 8 (B) (#497) | 2.5 mm | 0.2 N.m | 20 mm | 10.0 N, 1.02 kg |
| MGN12 rails to the library tube, M3 x 8 (ASSUMED torque: read HIWIN's table first, On arrival) | 2.5 mm | 0.6 N.m | 50 mm | 12.0 N, 1.22 kg |
| StorageTie: the -x bracket to the arm, and the tie to its brackets, M3 x 8 | 2.5 mm | 0.6 N.m | 50 mm | 12.0 N, 1.22 kg |
| StorageTie +x bracket 15-87 to the cartridge spine, 2 x M4 x 8 (at most: an over-torque strips the tube's wall with no warning) | 3 mm | 0.4 N.m | 40 mm | 10.0 N, 1.02 kg |
| MGN7 rails to the cartridge spine and the saddle, M2 x 6 (ASSUMED torque, as the MGN12 row) | 1.5 mm | 0.25 N.m | 25 mm | 10.0 N, 1.02 kg |
| MGN7H blocks to the carriage plates, M2 through the clamp bars 15-86 (Order of assembly, step 4; at most: above about 0.25 N.m the bar bends past its limit, #480 C5) | 1.5 mm, a short key held square | 0.12 N.m | 20 mm | 6.0 N, 0.61 kg |

The arms fit standard hex keys' long arms (about 60 mm on a 4 mm key, 40 mm on a 2 mm key). The luggage scale
must read to 0.05 kg or finer for the M2 and M3 rows. Any screw the steps above call snug and that has no row here:
hold the key's short arm between finger and thumb and stop at the first firm resistance, never a turn past it. If
the lab has no luggage scale or spring balance, or none that reads to 0.05 kg, tell the storage lead before assembly:
no single adjustable torque screwdriver spans the table (0.12 to 4.5 N.m), and none is on the purchase BoM (#494).

| Joint | Screws | Torque | Threadlocker |
|---|---|---|---|
| Library tube on the foot's spigot | 2 x M5 x 16, through the fin | 4.5 N.m | medium strength |
| Library foot to the sole through its ears (#500) | 2 x M5 x 16, vertical, into the sole's taps | 1.0 N.m (no more: the sole's MIC-6 thread; the clamp gate in the check report) | none |
| Cartridge spigot and saddle to the base bar | 1 x M5 x 90, axial | 4.0 N.m | medium strength |
| Cartridge tube on the spigot | 2 x M4 x 6, from the -x face | 1.35 N.m | medium strength |
| Library pad arm root block to the plate's ear (#440) | 2 x M4 x 25 socket head, from the block's free face | 2.0 N.m | medium strength |
| Library pad arm to its root block (#440, #473) | 2 x M3 x 25 button head (#497), from the block's -x face through the arm, an ISO 7089 washer and an ISO 4032 class 8 M3 nut on the arm's +x face | 1.0 N.m | medium strength (Loctite 243 or equal) |
| MGN12 rails to the library tube 15-80 (#481) | M3 x 8 socket head, class 12.9 black oxide (McMaster 91290A113), every second rail hole and both end holes, 7 per rail, tapped in the tube's 3.175 wall | 0.6 N.m (ASSUMED: the highest preload within the wall's thread strip / 1.3; read HIWIN's rail torque table before the bench) | none |
| MGN7 rails to the cartridge spine 15-37 and the saddle 15-38 (#481) | M2 x 6 socket head, class 12.9 black oxide (McMaster 91290A013), every hole, 17 per rail | 0.25 N.m (ASSUMED: set within the 8.8 bolt allowable, so the 12.9 screw keeps margin; read HIWIN's rail torque table before the bench) | none |
| StorageTie -x bracket 15-88 to the head plate's arm (#458, #497) | 2 x M3 x 30 socket head from under the bar, tapped in the arm | 0.6 N.m | medium strength |
| StorageTie to its brackets 15-88 and 15-87 (#458) | 2 x M3 x 8 socket head per end, from the tie's -y side | 0.6 N.m | medium strength |
| StorageTie +x bracket 15-87 to the cartridge spine (#458) | 2 x M4 x 8 socket head, in its counterbores | 0.4 N.m at most (2.45 of thread in the tube's wall: an over-torque strips it with no warning) | medium strength |
