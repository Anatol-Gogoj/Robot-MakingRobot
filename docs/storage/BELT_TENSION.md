# Storage towers: belt tension, clamps and the belt's EA

**Parked (owner, 2026-12-11): the belt towers are the fallback to the X1 forklift tower (#534). Do not order or print any belt tower part.**

How each tower's GT2 loop is clamped, set to its preload and checked (#439, from the tower audit #435 and review
#451). The numbers come from `tools/build_belt_elevator.py` (LA `BeltT0`, `BeltTol`, `IdlerTakeUp`, `Rack*`; PC
`BeltPreload`, `Groove*`, `TensionTravel`) and its check report, section "Belt tension and clamps". Where this page
and the generator differ, the generator wins.

## Preload

| Loop | Preload | Least | Rule | Set at |
|---|---|---|---|---|
| Library (A, B) | 33 N +- 3 N | 30 N | at least 1.25 x the heavier side's hanging weight (23.4 N): 29.3 N | the idler cheeks' 4 draw screws |
| Cartridge (C, D) | 25 N +- 3 N | 22 N | 1.25 x 16.0 N = 20.0 N | the bottom idler's jack screw (#430) |

With the worm locked, a carriage hangs from its run: its lower span carries the preload less its weight, so the
preload's least value must exceed the heavier side by the factor 1.25, or a span goes slack. The structural checks
take the preload's upper bound (T0 + 3 N).

## Take-up

- **Library.** Each idler cheek (15-15 hub, 15-68 plain) hangs from the head plate 15-14 on two M2.5 x 12 socket head
  draw screws, their heads on the plate's top. Each goes into an M2.5 thin square nut (18-8, 5.0 x 1.6) in a laser
  window 2.0 under the cheek's top, through a slot that leaves the screw room for the whole take-up (#497: no tapped
  edge, no owner hole work). Tightening them lifts the cheeks, the 625s, the shaft and the 20T pulley by up to
  2.5 mm, which is 5.0 mm of loop. The cheek tops meeting the head plate are the stop. 30 deg on one screw (M2.5, 0.45 pitch) moves the
  tension 0.15 to 0.61 N (EA 5 to 20 kN), so turn the four in turn, a quarter turn at most each time, and keep the
  cheeks level (a feeler under each cheek's top).
- **Cartridge.** The bottom idler block 15-42 slides +-2.0 mm in z on its angle 15-59; an M4 set screw in the base bar
  pushes it down (#430). 1/8 turn is 0.66 to 2.6 N.
- Either take-up covers one 2 mm tooth step and a creep reserve. Choose the tooth at the clamp that leaves the take-up
  near its slack end at the preload; when the take-up runs out after creep, move the belt end one tooth.

## Belt clamps

Rule (storage lead, 2026-12-08; `INTERFACE.md`, Manufacturing rules): no credit for a bond or for friction in any
tower belt clamp. Each belt end meshes, teeth to teeth, with a printed PET-CF GT2 rack, and the rack is held by
bearing on metal.

- **Library (15-69 rack, 15-72 clamp plate).** The run's tooth tips stay on the clamp line: on tab B (15-22, printed
  PET-CF since #497) the rack sits 1.5 deep in a printed pocket of its belt face, with 1.5 end walls (the rack is
  21.0 long); tab A (15-21) has no pocket since #497 and stands 1.5 back from the clamp line, the rack on its face.
  Both belt ends of the run mesh with the rack, 5 teeth each. The clamp plate on the run's back holds the teeth in
  mesh; its 2 x M3 (both on the rack's +y side, at y 197.5, z +-6 from the tab's centre) go through the plate and the
  rack, so their shanks pin the rack: on tab A into DIN 562 square nuts in windows through the tab, on tab B into
  printed pilots in its pocket's floor (#497). Each tab is joined to its carriage plate by 3 x M3 along y: tab A into
  square nuts in T-slots in its end, tab B thread-forming in printed pilots (#497; they were edge-tapped on the mill).
- **Cartridge (15-70 rack).** The run's teeth face the MGN7H blocks, 1.32 off their top. The rack lies on the blocks
  in a recess of the carriage's inner face (15-44, 15-45), at the belt's 6.0 width, and bears on the plate's own end
  walls, each 6.0 long so it carries the rack's pull in bending (58.8 MPa against 6061's 138, as a cantilever from its
  +x side); the groove over it keeps the teeth in mesh, its floor 0.1 off the belt's back. 12 teeth per end. The plate is the cap: lay the rack and both belt ends on
  the blocks, then screw the carriage down. The 1.38 slot and the wedges are gone (#451).
- The governing number is the cartridge rack's 1.31 x 6.0 backing at the S2 run tension (154 N): 19.6 MPa, a factor
  1.53 under the 30 MPa short-term limit; its end bears on the plate's end wall at the same 19.6 MPa. PET-CF is taken at the PETG limits (30 short term, 15 sustained), ASSUMED: the
  Bambu PET-CF sheets read give a modulus but no usable strength (`COST_STUDY_2026-12-07.md`). The pull test below is
  its gate.

## Measuring the tension: the frequency method

A plucked span rings at f = (1 / 2L) sqrt(T / mu), so T = 4 mu L^2 f^2 (the taut string), with mu the belt's mass per
metre in kg/m, L the free span in metres and f in Hz.

- **Gauge.** A phone app that reads the pluck's frequency through the microphone: Gates' Design Power Mobile (its
  sonic tension meter) or Gates' Carbon Drive app. Nothing is bought. The bought fallback is McMaster 1455T103 (a
  noncontact gauge with a keypad, 10 to 900 Hz; price not read).
- **mu.** Seiffert's table of mass constants for Gates' sonic tension meter gives the 2M profile 1.4 g/m per mm of
  width, 8.4 g/m for 6 mm. Weigh the EA rig's cut piece (below) and use the weighed value if it differs by more than
  10 %.
- **Spans and targets** (check report):

| Loop | Span | Pose | Targets at least / set / most |
|---|---|---|---|
| Library | B's upper span, from tab B's top to the idler's axle, about 239 mm | B at its lowest pad | 125 / 131 / 137 Hz at 30 / 33 / 36 N |
| Cartridge | C's run, from carriage C's top to its top idler, about 210 mm | C at its lowest pad | 122 / 130 / 138 Hz at 22 / 25 / 28 N |

Measure the real span with a rule before computing. Error budget: mu +-0.25 % (weighed), L +-1 mm on 239 (x 2), f +-1
Hz on 131 (x 2): about 3.5 %, +-1.2 N, inside the +-3 N setting. Calibrate the app against the EA rig's hanging
weights (step 9 below) before the first setting.

## Bench: the belt's EA (McMaster 3682N1)

The belt's modulus is not published. The checks carry EA from 5 to 20 kN (#435) until this step measures it.

1. Cut about 1.2 m from the reel before the tower lengths are cut. Weigh it on a 0.01 g scale and measure its
   length: mu in g/m.
2. Hang it from a fixed clamp on a rigid 2020 frame: a printed GT2 rack and a clamp plate, as the towers' clamps, at
   least 6 teeth. Hang a second clamp with a hook from its lower end.
3. Mark two fine lines about 500 mm apart, a few mm from each clamp, and measure their spacing L0 under the preload.
4. Measure the lower clamp's position against a fixed stop on the frame with the caliper's depth rod (+-0.02 mm).
   40 N over 500 mm stretches it 1.0 to 4.0 mm.
5. Loads: water bottles weighed on a kitchen scale (+-1 g). Preload 0.5 kg (4.9 N), then 1.5, 2.5, 3.5 and 4.5 kg (14.7
   to 44.1 N), then back down. Three cycles; read each step after 60 s.
6. EA is the slope of force against strain (stretch / L0), fitted on the loading legs from 14.7 to 44.1 N. Report the
   unloading legs and the hysteresis.
7. Creep: hold 3.5 kg (34 N) for 30 min and read at 1, 5, 10 and 30 min. This sizes the creep reserve (LA
   `CreepReserve`, 2.0 mm of loop).
8. Slip: the lines at each clamp's edge must not move.
9. At each load step, pluck the span between the clamps and read f with the app. Compare 4 mu L^2 f^2 with m g.
10. On the built tower, record the tension change per turn of the take-up: it gives EA / L directly, a check on step 6.
11. Put the measured EA in LA `BeltEA` (both bounds) and rerun the generator. The belt's own stretch adds to each
    pad's S3 vertical chain: at the assumed low bound (5 kN) every pad fails the 0.5 mm limit (0.59 to 0.62), and each
    passes with EA at least 6.0 to 6.5 kN (check report). The measurement is a gate before the towers are built: an
    EA under 6.5 kN means a stiffer belt or a shorter loop path before anything is ordered.

## Bench: the clamp pull test (gate before ordering)

Before the racks, the tabs or the carriages are ordered: print one rack of each kind, clamp two belt ends in a
mock-up of each clamp as drawn (the library pocket with its clamp plate and 2 x M3; the cartridge recess under a
groove at its 0.1 lift), and pull each end to 2 x its S2 run tension (library 2 x 169 N, cartridge 2 x 154 N) with a
spring balance or a luggage scale. Pass: no tooth jumps, the rack does not crack, and the belt end does not move
against marks on it. A fail means a thicker rack backing or a stronger print before any order.

## Commissioning: column B's height (K)

The take-up is in the upper (idler) piece of the library loop, so tensioning moves the carriages only by the lower
spans' stretch, and PA + PB = K is set by the lower piece's cut length, one tooth (2 mm) at a time. Column B's pick
face can then sit about 1 to 2 mm off S0. After tensioning: home U, run the beam B check at a known nB, and record
the u where beam B trips. That is the per-beam bench calibration of #396 (`BeamBTripU`), and it absorbs K: the host's
beam B check (`BeamBCheckTol` 1.0) must read the calibrated trip, not the nominal one.

## Sources

- Seiffert Industrial, 508C belt mass constants (2M: 1.4 g/m per mm of width), read 2026-12-07.
- Gates sonic tension meter manual and the Design Power Mobile sell sheet (the meter needs mass, width and span).
- McMaster-Carr, timing belt tension testers category page (1455T103: noncontact, keypad, 10 to 900 Hz), read
  2026-12-07; the product page itself came back blank.
- Adafruit 1251 (GT2 20T, 5 mm bore, 6 mm belt: a 16 mm outer edge diameter), read 2026-12-08; the library pulley's
  flange must be 16.0 or less (measure on receipt).
