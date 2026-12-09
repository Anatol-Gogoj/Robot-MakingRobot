# Storage towers: assembly notes

How the two belt towers go together, in an order the geometry allows. The parts and their numbers are in [`BOM.md`](BOM.md) and the generated BoM; the interface they must stay inside is [`INTERFACE.md`](INTERFACE.md). Started by #436 (spine base joints, #443) from the tower audit of #435. #441 (worm stage hold-down and shaft location), #442 (mounts to the gantry instead of the bench) and #439 (belt tension) add their own steps here when they land.

Torques are for 8.8 steel screws with medium-strength threadlocker on the threads, and come from `tools/build_belt_elevator.py` (LA `FootSpigot`, `RootTorque`, PC `ClampTorque`, `AxialTorque`). The model takes the torque factor K as 0.15 (with threadlocker) to 0.20 (dry), both ASSUMED: the highest preload stays under the thread's strip strength / 1.3, and the lowest still clamps. Its check report prints both preloads, the strip strength and the friction each joint carries. Do not exceed these torques.

## On arrival

- Each 22 H7 seat arrives as a 21.5 pilot, 0.2 short of a blind seat's floor (#427): the owner bores it to 22.000..22.021 and faces the floor to its depth (+0.05/0), as the part's drawing PDF says. These are the four carriers 15-31 (the library's two and the cartridge's two are one part since #427) and the library shaft block 15-16. The idler cheeks' 625 seats (15-15, 15-68) arrive lasered at 15.5: ream them to 16 H7 (16.000..16.018). Check each with a bore gauge over its whole depth.
- Holes the laser cannot cut (under the sheet's thickness, in its edge, tapped or countersunk) are not in the laser files (#427). Each such part has a `_template.pdf`: print it at 100 %, check its 50 mm bar, centre-punch through it, and drill and tap as its `_holes.txt` says. Tap edge holes on the mill in a vise (INTERFACE.md, the edge-tap rule).
- Drill the spines' rail holes through the cut rails, not to the model's coordinates (#435): M3 tapped in the library tube (15-80) at the MGN12's 25 pitch, none on the foot; M2 tapped in the cartridge tube and the saddle at the MGN7's 15 pitch, 17 per rail, none within 2 of the saddle-to-tube joint or in the saddle's rail relief.
- Measure the cartridge spine tube's bore (15-37, nominal 12.95 square). The saddle spigot 15-60 is fitted to it at most 0.05 a side. Either mill a larger bar to size, or shim the 1/2 in bar with steel shim stock on its +x face and one y face. Never shim the -x face: the clamp screws go through it. Keep the shim off the 1.5 mm groove down each y face. Slide the spigot into the tube before anything is fastened: it must enter over its full 50 mm without force.
- Pass each cartridge pad through its printed tube (15-61, 15-62), both ways, over the tube's full height, before assembly. Print the tubes with the axis vertical and the seam on the slot side, away from the pad's path.

## Printed parts (#409)

The owner decided on 2026-12-08 to print the machined tower parts in PET-CF for now, and to make the metal parts only
if testing shows the need. Printed: the carriages 15-44 and 15-45 and the StorageTie's +x bracket 15-87. Each metal
part's STEP, notes and drawing stay beside the print as the fallback, and the purchase BoM lists them as Tier 2
alternates, not ordered. Three parts stay 6061 because their PET-CF versions failed a strength check (#409): the
library spine foot 15-11 (its insert walls; the owner mills it from 3/4 x 1-1/2 in bar), and the bearing carriers 15-31
and the shaft block 15-16 (the ligament over the 608 seat; their checks are under "Bearing seat ligaments"). The check
report's "Printed parts" section has the poses, the supports, the inserts and the PET-CF they need. The checks the
prints do not pass are listed at the report's top, each with the bench sign that calls for the metal part.

Printing:
- PET-CF on the hardened 0.6 mm nozzle, solid (100 % infill). Print each part in its STEP's pose: the part as the file
  stands is the part on the bed. No part needs support on itself.
- The carriages print upright, the pad seat up (storage lead): the web's length then lies in the layers. They need
  removable supports under the inner part's flat underside only (about 1400 mm^2 of flat ceilings in the report). Put none in the bar pockets, the
  belt groove or the block lands.
  The carriage stands on about 100 mm^2 of its own bottom, 80 tall: print it with a brim (5 mm or more), tree
  supports and slow first layers, so it cannot tip or lift.
- The carriages' 8 x M2 holes are printed at 2.6. An M2 must pass through each freely. If one is tight, open it with a
  2.5 drill by hand, square to the face.

Heat-set inserts (McMaster 94180A331, M3):
- Each insert's hole is printed at the size its notes line gives. Open it with the drill the line names, to the depth
  it gives.
- Set each insert with a soldering iron, square to the face, 0.2 under the face it enters, so the clamped face is the
  print's. Let it cool before any screw goes in.
- Torque into an insert, dry: 0.3 N.m. Do not exceed it: the preload at a higher torque can pull the
  insert out of the print (the report's estimate, ASSUMED).
- Pull check, once: set one insert in a scrap print of the same settings and torque a screw into it to
  twice the torque above. The insert must not turn or lift. If it does, stop and tell the storage lead.
- Where the inserts go: 3 x M3 in each carriage web's top edge (the pad), 2 x M3 in 15-87 (the tie's screws).

15-87, printed: the 2 x M4 into the spine sit on ISO 7089 (DIN 125) M4 steel washers, 9 OD, in its 9.4 counterbores, at
0.4 N.m. The washers keep the print's bearing under 15 MPa. Its metal fallback is sawn and milled in house from 3/8 in
6061 bar, like 15-88 (its notes file gives the M3 edge taps, the edge-tap rule), or made by SendCutSend CNC from the v01
STEP (quoted $63.59; the file is in git history at 0358a4b). SendCutSend cannot laser it: it is under their 0.748 in least width.

Bearing carriers 15-31 (6061): since #409 (interface rev J) each takes 2 x M3 x 10 flat head from below, tapped in
its foot (M4 before), 0.5 toward its plate. The countersunk heads centre the carrier on the sole's holes.

Carriages 15-44 and 15-45, before they go on the rail:
1. Lay the carriage's block face on a surface plate (the lands are a printed wall, not a bed face). A 0.05 feeler
   must not enter under either block's land. If it does, face the lands flat with a sanding block on the plate, or
   fall back to the machined carriage.
2. Belt clamp (Belt, step 3): with the rack and both belt ends laid on the blocks, the carriage must sit on both blocks
   with no rock before its screws go in. A printed groove ceiling that sagged pinches the belt and holds the plate
   off. If it rocks, scrape the groove's ceiling.
3. After the blocks' 8 x M2 are in at 0.12 N.m (Cartridge, step 4), run the carriage by hand over its full travel and
   feel for binding. If it binds, take it off, face the lands flat (step 1) and try again, or fall back to the
   machined carriage.
4. Recheck the M2 torque the next day (#427: a printed joint creeps).

## Library shaft block 15-16 (the floating bearing)

- 15-16 holds the library shaft's third 608 as the floating bearing. #441 locates the shaft at the two carriers, so nothing pushes this bearing along the shaft.
- Press the 608 into the block from its +y face (the open side of the blind seat) until its outer ring meets the 1.5 lip on the -y face. Push on the outer ring only.
- The outer ring slides in the H7 seat. The model keeps at least 0.5 between the inner ring and every part on the shaft on both sides (the check report prints the gaps: 2.5 to the drive pulley's flange, 2.0 to the collar).
- The lip's 19.6 hole clears the turning inner ring. Do not fit a washer between the lip and the bearing.

## Library spine foot 15-11 and tube

1. Stand the foot on its base. The foot's integral spigot fills the -x end of the tube's bore. The bore's +x part stays open for the two beam cables.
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

Library (on its sole, 15-13, upside down on a clean bench first: every screw from below goes in before the sole goes
down; the spine foot's angles and the shaft block 15-16 screw in from above, tapped in the sole, as on the old base
plate):
1. The bearing carriers (2 x M3 x 10 flat head each since #409, through the sole into its foot), then the shaft block 15-16 (with its 608).
2. The lower housing half over the carriers (its slots are open at the bottom), with its 4 x M3 x 10 low head from
   above through the cavity floor's corners into the sole's tapped holes. Then the wheel and its two drive spacers into
   the cavity.
3. The shaft from +y through the shaft block's 608, the pulley and its flanges, carrier 2, the hub-side spacer, the
   wheel, the face-side spacer and carrier 1. Then the collar, the wheel's roll pin and the end play check (Worm stage).
4. The worm unit (Worm stage), then the upper housing half, its 2 studs and the motor's 4 screws, which join the
   motor wall's two halves. The motor wall splits at the worm axis, so the motor goes in and
   comes out from above with the worm (#441); it no longer needs +x room past the cartridge housing.
5. The spine: foot, tube and fin as above; the foot's two angles 15-81 (1 x M5 into the foot's y face and 1 x M5 into
   the sole each) and the fin's 2 x M4 into the tube's -x wall (#427). Then the rails with their blocks (screw the rails to the tube on the bench
   first: rail A's lower screws are 13.46 from the lower housing, against about 18 for a 2.5 key; review #451), the rail stops (2 x M3 each into the foot), the carriage plates (all 8 M3 block screws first; plate A's +x column flat heads, flush with its outer face, because at the lowest pads the worm housing stands 2.1 in front of plate A; the rest socket heads, #427), the bias bar (4 x M4 flat head from plate A's outer face) and tabs (3 x M3 each from the plate's outer face: flat heads on A, socket heads on B). Then each pad arm (#440): its root block onto the plate's ear (2 x M4 x 25 socket head, from the block's free face), then the arm against the block with its notched root pressed onto the plate (2 x M3 x 18 flat head, from the block's -x face), then the disc (2 x M3 flat head into the arm's top edge) and the ring (3 x M3 flat head into the disc, #427). The arm covers block screw heads (two on A, one on B), so take the arm off before those screws.
6. The head plate with its cheeks on their 4 draw screws (M3 x 14, backed off: the cheek tops 2.5 under the plate),
   the 625 bearings, the pulley and its shaft; the two angles 15-82 (each 1 x M4 into the tube's wall, tapped, #416,
   and 1 x M4 from the plate's top into the angle). Then the belt, the racks and clamp plates (Belt, below).
7. The StorageTie, then the cages and the stacks (#458). First the -x bracket 15-88 under the head plate's arm: 2 x
   M3 x 8 socket head in the arm's counterbores, from its top, into the bar. The +x bracket 15-87 goes on with the cartridge spine
   (Cartridge, step 5). Then the tie: its end under the arm against the bar's -y face and its +x end against 15-87's
   upper part, 0.5 off the spine; 2 x M3 x 8 socket head at each end from the tie's -y side, tapped in the bracket.
   Tighten the bracket screws before the tie's, so the tie takes no bend. Its PE lead goes on a 5.5 hole with an M5
   nut.

Cartridge (the control box out: the cartridge shaft goes in or out only with the box lifted out; on its sole, 15-63):
1. The bearing carriers (2 x M3 x 10 flat head each since #409, from below into its foot), the lower housing half (4 x M3 x 10 low
   head from above through its floor's corners, tapped in the sole) and the wheel with its two drive spacers.
2. The posts (1 x M5 flat head each, from below, and 2 x M4 each from the base bar into their tops, #427), the bottom idler block and its angle (2 x M3 flat head from above,
   tapped into the sole), and the base bar. Build the bottom idler on its block before the lower housing goes on: the
   axle, the shims, the idler and its thin nut, torqued with threadlocker from -x while that side is open. The lower
   housing is lowered over the nut afterwards (its full-height relief passes it; the check report tests it, #439);
   with the housing on, the nut can no longer be held (#451).
3. The shaft from +x, then the pulley under the base bar, the roll pin and the end play check, the worm unit and the
   upper half and its 2 studs (Worm stage).
4. The saddle, the spigot and the axial M5, then the tube and its 2 x M4 (above). Then the rails and blocks, and
   carriages C and D: per block, two steel clamp bars (15-86), one per screw column, and 4 x M2 socket head, two
   through each bar's notches, 0.12 N.m with a torque driver: the printed plate keeps the preload low (#427). A bar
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
   counterbores, tapped through the spine's wall, 0.4 N.m at most with a torque driver; the tips stop 0.6 short of the bore, where D's beam cable runs, so
   use no longer screw. That margin rests on the tube's nominal 0.120 in wall: measure the wall at the -x face before
   drilling, and after fitting check with a probe through the bore that no tip stands in it. The spine's PE lead is now at z 262, under the bracket (#458). Then the idler head, the belt,
   the StorageTie (Library, step 7).
6. The C and D tubes last. They sit 38 over the housing; for service the housing's halves lift under them and leave
   toward -y (Worm stage, Service).

Other limits found by the audit:
- The library shaft needs about 92 mm of room at +y to go in, and spider leg B1 is 87.5 away: fit the shaft before cage B.
- A carriage leaves its rail only with the head plate (library) or the idler head (cartridge) off.
- To change a wheel after a stall, the shaft comes out through its bearings.

## Mounts (#442)

On receipt of the soles, file the library sole's top edge 1 x 45 deg where the U cable crosses it (x 23..34 at its
front edge y 113 and its back edge y 222; control box lead), and deburr both ends of every strap spacer.

On receipt of the soles (storage lead, 2026-12-08):
1. Measure each sole's bow and thickness.
2. Fly-cut its top face flat on the knee mill, in one setup, lightly clamped, taking off at most the measured bow;
   the sole stays at least 6.0 thick. The machined top is the datum for every part on it; the bottom's bow goes into
   the shims.
3. A straightedge and feelers on the top along its drive shaft: the library sole within 0.133 over its 123 along y,
   the cartridge sole within 0.074 over its 58.5 along x (the bows that tilt the 608s to 10 arcmin; the 15-10 checks,
   Mounts, "receipt").
4. A sole that still fails is re-cut in MIC-6, and its S1 ligament check is rerun with a yield read from the supplier.
5. Write each sole's final thickness on it: each strap spacer is cut to 20 less that thickness.

Nothing screws into the bench. In this order:
1. Read the owed measurements first: the lower members' section and inner slot height (M1), the gap at each bar
   (M2: cut each bar to that gap less 2), the bench under the footprints (M3) and what is already in the strip (M4).
2. The end angles (15-67) on the front and back members' inner-face slots, an M5 and a T-nut each, loose. Bar L's on
   its +x side, bar M's on its -x side.
3. The bars into the angles (an M5 and a T-nut in each angle's slotted leg), 1.0 off each member, then tighten.
4. Each sole with its tower's lower parts on it (above) goes onto the bench beside its bars.
5. The straps (15-65, 15-66) onto the bars' tops: an M5 and a T-nut in each bar's top slot (the strap's slot takes
   +-1.5 in x), and at each sole screw an M5 x 25 socket head with two washers through the strap and a 13.65 spacer,
   (cut to 20 less the sole's measured thickness) into the sole's tapped hole. Snug only.
6. Register the towers in y with a gauge from the front member's inner face: at their drawn place to 0.5 behind it,
   never in front (column D's axis is at the head's front reach). Shim under the soles' corners (at most 1.6) until
   each spine stands plumb to the square in x and y, and both soles' tops are within 0.05 of each other across bar M
   (a straightedge across it). Put shim washers equal to each sole's shim under the strap's bar end, so the strap
   stays level, then tighten the straps. Record the soles' rise: the pick program adds it to every storage Z.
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
  end), clamped in a V-block jig on the drill press, 2.0 HSS through the hub and the shaft at the hub's middle, 4.0
  from the tooth band. Use cutting oil, a sharp bit and a steady feed: 303 work-hardens if the bit rubs. Deburr and
  mark the wheel's clocking on the shaft.
- Press each 608 into its carrier from the carrier's cavity face, against the lip. The seat is a 22 H7 counterbore
  5.5 deep, so the bearing stands 1.5 out of the face.
- No heat-set inserts in the worm housings. The lower half's 4 hold-down screws thread into the sole; at the left wall 2 M3 studs (threaded
  rod, cut to the BoM's length) run down through both halves into the sole; at the motor end the motor's 4 screws join
  the halves.
- Fit each worm's 626s into the left wall's blind seat (against its lip) and against the rib's shoulder only when the
  worm unit goes in.

Pinning and end play:
- With the shaft through both carriers and the wheel, and the spacers on either side of the wheel, turn the shaft
  until the holes line up. Sight through the 3 mm hole in the housing's left wall, and gauge with a 1.9 mm drill
  shank.
- Push the 2 x 30 spring pin (McMaster 91611A114) in through that hole with a 2 mm pin punch, 22 mm of reach, until it
  sits centred in the hub. To take it out, drive it toward the motor end with a 2 mm drift at least 55 mm long (a
  long-series pin punch or a 2 mm drill blank): it frees the shaft at 41 mm of reach and drops into the cavity at
  about 52.
- Check the shaft's end play with feelers: 0.1 to 0.3. Sand a printed spacer if it is tight. Do the same for the worm
  shaft once the worm unit is in.

The worm unit: the worm on its shaft (set screw on the flat), the left spacer (15-77) and the rib spacer, the two
626s, the coupler and the motor. Lay it into the lower half's half-bores, the motor's pilot in the motor wall's lower
half-bore. Push the worm to the middle of its end play (0.1 each way) before you clamp the coupler, so the motor's
bearings take no thrust. Then the upper half and the motor's 4 x M3. Turn each stud into the sole through both
halves with two nuts locked together, threadlocker on its lower end, until its tip stops 0.5 over the sole's bottom;
then a washer and a nut on the step in the housing's top corner, snug (about 0.2 N.m). The studs hold the upper half
by tension, not by preload.

Service (the inspection after a crash, or a wheel swap):
- Library: unload column A and lift cage A off as one unit first. The upper half sits 2.0 under the spider and needs
  9.5 to clear its 626s.
- Cartridge: run carriages C and D up. The housing's +x face is trimmed 1.0 inside the spine, so its halves lift out and leave toward -y.
- Take the 2 studs' nuts off, unscrew the studs (two nuts locked together), take the motor's 4 screws out and lift the
  upper half 12 off its 626s, then take it out
  sideways (cartridge: toward -y, under the tubes). The worm unit then lifts 12 out as one piece, with the motor. The
  wheel's teeth, the pin and the left wall and rib are then in view.
- A wheel swap: the rib's lower half-bore sits over the wheel's rim, so the wheel comes out inside the lower half.
  The 2 studs are already out (with the upper half): the lower half cannot rise over a stud's 94.4. Draw the shaft
  out through its bearings and take its two spacers out (library: from +y, with cage B off too, as
  above; cartridge: from +x, only with the control box lifted out). Take the lower half's 4 low head screws out from
  above with a 2 mm hex key (their heads overlap the wheel's rim in plan, so they stay loose in their pockets and come
  out with the lower half), then lift the lower half straight up off its carriers (their slots are open at the bottom)
  with the wheel inside it, and take it out sideways (cartridge: toward -y, under the tubes). The sole, its straps,
  shims and plumb are never touched; re-teach the picks after. Drill
  the spare's hub through the shaft's own hole in the jig, or co-drill it with the spare shaft.

## Belt (#439)

`BELT_TENSION.md` has the gauge, the targets and the bench steps.
1. Cut each loop in two pieces. Library: the lower piece runs from tab A's lower end round the drive to tab B's lower
   end, and the upper piece from tab B's upper end over the idler to tab A's upper end. The lower piece's length sets
   PA + PB (K), one tooth at a time.
2. Library clamp: set each rack (15-69) in its tab's pocket, lay both belt ends on it, teeth in its teeth, the ends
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
- `<part>_template.pdf` (laser parts with holes made in house): a 1:1 drilling template;
- `<part>_drawing.pdf` (machined, stock and welded parts): three views, the hole table and the fits.
Bond all eight beam holders (15-50) to their mounts with epoxy (storage lead 2026-12-08: the holders carry no load, so a bond is allowed). The holder's M2 goes in only where its mount gives the pilot a wall (the check report's Holes section counts them); the other holders are bonded only.

Tap drills are ISO 2306 (M2 1.6, M3 2.5, M4 3.3, M5 4.2), clearance holes ISO 273 medium (M2 2.4, M3 3.4, M4 4.5,
M5 5.5), opened to the sheet's thickness in a laser part where ISO 273 coarse allows it, so the laser cuts them.

## After a stall

A stall (S2, 110 N at a pad) can slip two clamped joints that hold position by friction. After one:
- Inspect the worm wheel of the tower that stalled.
- After any Z crash at a tower (INTERFACE.md rule 22): support carriage A by hand or lower it to its stop first (a
  sheared wheel pin frees the shaft), then open the worm stage (Worm stage, Service) and check the pin, the shaft at
  the pin (twist, an oval hole), the teeth, and the housing's left wall and rib.
- Cartridge: re-teach the C and D picks (the spine tube's clamp on its spigot can slip, #436).
- Library: re-teach the A and B picks (each pad arm's two M3 flat head screws into its root block can slip into bearing, #440).
- Edge-tapped joints (INTERFACE.md, Manufacturing rules 1, #427): check the pad disc to arm screws (2 x M3 in each
  arm's top edge), the library tabs' screws into their plates and the idler cheeks' draw screws for a split edge or a
  pulled thread; replace the part if either shows.

## Threadlocker and torques

| Joint | Screws | Torque | Threadlocker |
|---|---|---|---|
| Library tube on the foot's spigot | 2 x M5 x 16, through the fin | 4.5 N.m | medium strength |
| Cartridge spigot and saddle to the base bar | 1 x M5 x 90, axial | 4.0 N.m | medium strength |
| Cartridge tube on the spigot | 2 x M4 x 6, from the -x face | 1.35 N.m | medium strength |
| Library pad arm root block to the plate's ear (#440) | 2 x M4 x 25 socket head, from the block's free face | 2.0 N.m | medium strength |
| Library pad arm to its root block (#440) | 2 x M3 x 18 flat head, from the block's -x face | 1.0 N.m | medium strength |
| StorageTie -x bracket 15-88 to the head plate's arm (#458) | 2 x M3 x 8 socket head, in the arm's counterbores | 0.6 N.m | medium strength |
| StorageTie to its bracket 15-88 (#458) | 2 x M3 x 8 socket head, from the tie's -y side | 0.6 N.m | medium strength |
| StorageTie to its bracket 15-87, printed (#409) | 2 x M3 x 8 socket head, from the tie's -y side, into heat-set inserts | 0.3 N.m | none |
| Cartridge pads to the printed carriages' webs (#409) | 3 x M3 x 12 flat head each, into heat-set inserts | 0.3 N.m | none |
| StorageTie +x bracket 15-87 to the cartridge spine (#458) | 2 x M4 x 8 socket head on ISO 7089 washers (#409: the print and the sawn fallback; the v01 CNC part has an 8.0 counterbore and no washer), in its counterbores | 0.4 N.m at most (2.45 of thread in the tube's wall: an over-torque strips it with no warning) | medium strength |
