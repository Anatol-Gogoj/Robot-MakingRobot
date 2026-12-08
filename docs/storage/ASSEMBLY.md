# Storage towers: assembly notes

How the two belt towers go together, in an order the geometry allows. The parts and their numbers are in [`BOM.md`](BOM.md) and the generated BoM; the interface they must stay inside is [`INTERFACE.md`](INTERFACE.md). Started by #436 (spine base joints, #443) from the tower audit of #435. #441 (worm stage hold-down and shaft location), #442 (mounts to the gantry instead of the bench) and #439 (belt tension) add their own steps here when they land.

Torques are for 8.8 steel screws with medium-strength threadlocker on the threads, and come from `tools/build_belt_elevator.py` (LA `FootSpigot`, `RootTorque`, PC `ClampTorque`, `AxialTorque`). The model takes the torque factor K as 0.15 (with threadlocker) to 0.20 (dry), both ASSUMED: the highest preload stays under the thread's strip strength / 1.3, and the lowest still clamps. Its check report prints both preloads, the strip strength and the friction each joint carries. Do not exceed these torques.

## On arrival

- Measure each 22 H7 seat with a bore gauge: 22.000 to 22.021 over its whole depth. The owner mills these seats: the two library carriers 15-31, the two cartridge carriers 15-36 and the library shaft block 15-16.
- Measure the cartridge spine tube's bore (15-37, nominal 12.95 square). The saddle spigot 15-60 is fitted to it at most 0.05 a side. Either mill a larger bar to size, or shim the 1/2 in bar with steel shim stock on its +x face and one y face. Never shim the -x face: the clamp screws go through it. Keep the shim off the 1.5 mm groove down each y face. Slide the spigot into the tube before anything is fastened: it must enter over its full 50 mm without force.
- Pass each cartridge pad through its printed tube (15-61, 15-62), both ways, over the tube's full height, before assembly. Print the tubes with the axis vertical and the seam on the slot side, away from the pad's path.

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

From the tower audit (#435), with the spine base joints above. #441 and #442 change the first steps (the hold-downs and the mounts).

Library:
1. The bearing carriers, then the shaft block 15-16 (with its 608) and the base plate.
2. The lower housing half over the carriers, then the wheel into the cavity.
3. The shaft from +y through the shaft block's 608, the pulley and its flanges, carrier 2, the wheel and carrier 1. Then the collar and the wheel's roll pin.
4. The worm, its 626 bearings, the coupler and the motor, then the upper housing half. The library motor goes on before the cartridge housing: it needs about 12 mm of +x travel to leave its coupler, and the cartridge housing sits 0.5 from it.
5. The spine: foot, tube and fin as above. Then the rails with their blocks, the rail stops, the carriage plates (all 8 M3 block screws first), the bias bar and tabs. Then each pad arm (#440): its root block onto the plate's ear (2 x M4 x 25 socket head, from the block's free face), then the arm against the block with its notched root pressed onto the plate (2 x M3 x 18 flat head, from the block's -x face), then the disc and ring. The arm covers block screw heads (two on A, one on B), so take the arm off before those screws.
6. The head plate with its cheeks, the 625 bearings, the pulley and its shaft; the angles; then the belt.
7. The StorageTie, then the cages and the stacks.

Cartridge (the control box out: the cartridge shaft goes in or out only with the box lifted out):
1. The bearing carriers, the lower housing half and the wheel.
2. The posts, the bottom idler block and its angle, and the base bar.
3. The shaft from +x, then the pulley under the base bar, the roll pin, the worm, the motor and the upper half.
4. The saddle, the spigot and the axial M5, then the tube and its 2 x M4 (above). Then the rails and blocks, and carriages C and D.
5. The idler head, the belt, the StorageTie.
6. The C and D tubes last: they sit 38 over the housing and lock it in.

Other limits found by the audit:
- The library shaft needs about 92 mm of room at +y to go in, and spider leg B1 is 87.5 away: fit the shaft before cage B.
- A carriage leaves its rail only with the head plate (library) or the idler head (cartridge) off.
- To change a wheel after a stall, the shaft comes out through its bearings.

## After a stall

A stall (S2, 110 N at a pad) can slip two clamped joints that hold position by friction. After one:
- Inspect the worm wheel of the tower that stalled.
- Cartridge: re-teach the C and D picks (the spine tube's clamp on its spigot can slip, #436).
- Library: re-teach the A and B picks (each pad arm's two M3 flat head screws into its root block can slip into bearing, #440).

## Threadlocker and torques

| Joint | Screws | Torque | Threadlocker |
|---|---|---|---|
| Library tube on the foot's spigot | 2 x M5 x 16, through the fin | 4.5 N.m | medium strength |
| Cartridge spigot and saddle to the base bar | 1 x M5 x 90, axial | 4.0 N.m | medium strength |
| Cartridge tube on the spigot | 2 x M4 x 6, from the -x face | 1.35 N.m | medium strength |
| Library pad arm root block to the plate's ear (#440) | 2 x M4 x 25 socket head, from the block's free face | 2.0 N.m | medium strength |
| Library pad arm to its root block (#440) | 2 x M3 x 18 flat head, from the block's -x face | 1.0 N.m | medium strength |
