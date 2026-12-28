# Robot-Making Robot

A gantry robot for pick and place and dispensing, driven by Marlin 2.1.2.7 on an Arduino Mega 2560. It is not a 3D printer. Three gantry axes, four more linear axes (syringe height, syringe, two storage towers), a gripper servo, a lid servo, a spin coater on an ODrive S1, a UV lamp and a gas valve.

This file holds what you must know before you touch anything. Details are one link away: read the linked file before you change that subsystem.

## Before you act

1. **Never move the machine, or open its serial port, without the owner's word and a person in the room.** Opening the port resets the Mega and loses the spin coater's zero.
2. **`ok` does not mean success.** Refused moves, homes, lid moves and spins also answer `ok` (gotchas 1, 25, 30 to 34).
3. **`M112` is final.** Only a board reset recovers it, never `M999` (6). The spin panel's Stop button sends `M112` (27).
4. **The software guards are not the safety layer.** The hardware E-stop is. The lid switch is not fitted, and pin 43 is not wired yet, so the firmware does not see an E-stop: it leaves the UV lamp and the gas valve as they were. After every one, keep it pressed: send `M42 P4 S0` and `M42 P42 S0`, then reset the board (6), look that lamp and valve are off, and only then release it and do as in 7. Without the reset the firmware goes on with its old position: moves start again when the power returns, and `G28 B` can open the lid into a low head (15, 16, 33).
5. **Homing moves more than the axes.** A `G28` that leaves X, Y, Z and B homed opens the lid, and in a Gripper-A build an X home closes the gripper. With Gripper-B mounted that drives its pushers: never run a Gripper-A build then. `G28 C` retracts the plunger fully: syringe swap only (1, 2, 3). After a reset in the middle of a device, ask the owner before you send it. `M752` turns the chuck, and so does the index search after a spin (`H1`, the default) (26).
6. **The board may run older firmware than this file describes.** Find out first: Steps 1.8 to 1.10 of the [run sheet](docs/bench/RUN_SHEET.md). The last recorded flash is of 2026-09-17. That firmware has none of the guards 31 to 34. Its bare `G28` opens the lid first and pulls the syringe plunger fully back, `M750` without `S` runs at 5000 RPM and does not check the lid, and the lamp has no time limit. `M112` leaves the lamp and the gas valve as they are, and after it `M42` no longer works: cut their power or reset the board.
7. **After a reset, look at the head, then home.** A bare `G28` lifts the head first. Left of about X 300 it can hit the syringe or its rails. With Gripper-B, take the motor power off and push Y back by hand to 8 or less first; both pages ask before they send a `G28`, but the operator panel's home button does not. Rule 13 in section 5 of the run sheet has the steps, also for Gripper-A. Until a bare `G28`, only Y to the rear and the syringe up (Y-, B-) pass, once Z is homed X to the right and Z too, and every spin, index search and lid move is refused. A Gripper-A build also takes X+ and Z before the first home, and no limit stops that Z (32, 33, 34).
8. **Do not run the Stamp block or `DemoProgram.gcode`.** Their path and heights are Gripper-A's: at the syringe's place today the Z column hits it (34, issues #572 and #583). The pages refuse both for Gripper-B.
9. **Do not edit generated files.** Most of `CAD/`, everything in `docs/wiring/` except `README.md` and `PIN_MAP.md`, `docs/BOM_PURCHASE_*`, `keepout_zones.h`, `ui/tests/keepout-vectors.json`, the RMR-KEEPOUT blocks and the Touch page's Run Log block come from scripts in `tools/`.
10. **This repository is public.** No hosts, addresses, credentials, order numbers or names of lab people, except the author credits that are there.
11. **No session state in the repo**: no handoffs, session logs or status banners.

## Axes

| Marlin | G-code | What it moves | Steps/mm | Travel (mm) | Max feed (mm/min) | Homes to |
|---|---|---|---|---|---|---|
| X | X | gantry | 57.14 | 16 to 770 | 24000 | min |
| Y, Y2 | Y | gantry, two motors in step | 57.14 | 0 to 170; left of X 300 only to 8, unless Z is 100 or deeper (34). Keep to 150 left of X 350: nothing stops you there | 20000 | min |
| Z | Z | head; **+Z is down**, 0 is the top | 320 | 0 to 40, until the heights over the chuck are measured | 3000 | min (top) |
| I | A | cartridge tower | 666.667 | 195.242 | 1200 | max, only `G28 A` |
| J | B | syringe height; 0 is up | 320 | 295 | 3000 | min |
| K | C | syringe; **+C dispenses**, 0 is open | 1600 | 125 | 480 | min, only `G28 C` |
| U | U | library tower | 666.667 | 225.877 | 1200 | max, only `G28 U` |

X 0 is at the left and Y 0 at the rear, seen from the operator. X, Y and Z travel here are the default build's, for Gripper-B, the head on the machine; the numbers are assumed until measured. It homes to X 16. A Gripper-A build has other limits: [REFERENCE.md](docs/firmware/REFERENCE.md), "Limits per head".

A bare `G28` homes Z, opens the lid, homes Y and B, then homes X. A Gripper-A build closes the gripper before X; a Gripper-B build refuses the X home until its switch is checked (2). `A` and `U` are for the belt towers, which are parked and not on the machine. **Do not send `G28 A` or `G28 U` without a tower:** the home finds no beam, the firmware stops, and the board needs a reset. With a tower they move only after `G28 A` and `M758 A<n>` (`G28 U` and `M758 U<n>`). `E` words are ignored without an error.

UV lamp: `M42 P4 S1` on, `S0` off, and off by itself after 600 s. It also lights with the lid open, and UV hurts eyes and skin: close the lid and wear UV eye protection. Gas valve: `M42 P42 S1` open, `S0` closed. Gripper-A only: `M280 P0 S90` closed, `S170` open; on Gripper-B servo 0 drives the pushers. Lid: `M280 P1 S115` closed, `S30` open. Send `M400` before every `M280` (10). Spin: `M750 S<rpm> D<s>`, 1000 RPM without `S`, 1500 at most.

## Where to look

| Before you change or need | Read |
|---|---|
| pins, configuration, patched Marlin files, G-code, motion limits | [docs/firmware/REFERENCE.md](docs/firmware/REFERENCE.md); wiring in [docs/wiring/PIN_MAP.md](docs/wiring/PIN_MAP.md) |
| anything with a gotcha number below | [docs/firmware/GOTCHAS.md](docs/firmware/GOTCHAS.md), heading "Gotcha N" |
| "Bench findings": what was measured on the machine | [docs/firmware/BENCH_FINDINGS.md](docs/firmware/BENCH_FINDINGS.md) |
| work at the machine, and what is still to test there | [docs/bench/RUN_SHEET.md](docs/bench/RUN_SHEET.md) |
| M750 to M754, the ODrive, the datum, any `echo:SPIN` line | [docs/spincoater/CONTRACT.md](docs/spincoater/CONTRACT.md) |
| the two control pages, Process Sequencer, Stamp block, Run Log | [ui/UI_REFERENCE.md](ui/UI_REFERENCE.md) |
| the Pi panel, its buttons and lights, the mask library and the device presets | [pi-panel/README.md](pi-panel/README.md) |
| the head camera's reader | [docs/sensors/HEAD_CAMERA.md](docs/sensors/HEAD_CAMERA.md) |
| masks from P and N drawings | [tools/mask_generator/README.md](tools/mask_generator/README.md) |
| CAD: which file is current, how files are named | [CAD/README.md](CAD/README.md) |
| which script makes which file | [tools/README.md](tools/README.md), then the script's header |
| the head and its keep-out zones | [docs/head/INTERFACE.md](docs/head/INTERFACE.md) |
| storage: the X1P plan and its firmware, the earlier concept X1, and the parked belt towers | [docs/storage/README.md](docs/storage/README.md) |
| why something was decided | [docs/adr/README.md](docs/adr/README.md) |
| all other documents | [docs/README.md](docs/README.md) |
| open work | GitHub issues |

## Build and test

```bash
pio run -d firmware/Marlin-2.1.2.7 -e mega2560
node ui/tests/run.mjs
python tools/check_wiring_pins.py
python tools/check_tower_constants.py
python tools/contrast_check.py
python tools/sync_runlog.py --check
python -m unittest pi-panel/test_rmr_bridge.py pi-panel/test_mask_service.py pi-panel/test_preset_service.py pi-panel/test_head_camera.py
python -m reuse lint
```

These seven need a C++ compiler on the PC. Run the one whose code you changed: `python tools/keepout_host_test.py`, `python tools/syringe_guard_host_test.py`, `python tools/lid_chuck_host_test.py`, `python tools/spincoater_host_test.py`, `python tools/rmr_stop_host_test.py`, `python tools/g28_rules_host_test.py`, `python tools/x1p_tower_host_test.py`.

- Build from a short path. The AVR toolchain fails above 260 characters.
- The board is `BOARD_RAMPS_14_RMR`, ID **1025**. ID 1020 compiles too, but it is a stock board with the wrong pins.
- A new firmware source file needs an entry in `ini/features.ini`. A new hardware pin needs a row in `PIN_MAP.md`.
- FreeCAD runs headless only: `freecadcmd tools/<script>.py`. Four scripts need another command, see [tools/README.md](tools/README.md). It can exit 0 after an error, so read its output.
- `RMR_Controller.html` and `RMR_Touch.html` are the machine's pages. Patch each one separately. Colors come only from the theme tokens. Never start a third page.
- The serial speed is 250000 baud.

**Before you commit a firmware fix, ask:**

1. What was silently succeeding that will now loudly fail, and who handles that failure?
2. Does a threshold I introduced imply a physical limit (speed, time, distance) I have not calculated?
3. Does this make any document, comment, PR body or UI string elsewhere in the repo false?
4. Would a healthy machine, under a plausible non-fault condition, now be reported as broken?

## Gotchas, one line each

The full text is in [docs/firmware/GOTCHAS.md](docs/firmware/GOTCHAS.md). Numbers never change. A new gotcha gets the next number there and one line here.

1. The syringe is the C axis, not an extruder. C moves are refused until `G28 C`.
2. `G28` order is patched: Z, lid, Y, B, gripper, X, then U, A, C if named. The lid moves only if X, Y, Z and B are then all homed, over a stopped chuck and with the head up. X and Y home only with the head up, and X only with Y at the rear and the syringe up. A Gripper-B build refuses every `G28` while it knows that the head is under the syringe's rails; after a reset it does not know (34).
3. With Gripper-A the gripper closes before X homes, or it hits the frame. A Gripper-B build leaves servo 0 alone and does not home X until its switch is checked.
4. The storage towers home to max. All other axes home to min.
5. Servos go limp 2 s after a move, on purpose.
6. After `M112`, reset the board. `M999` does not help.
7. Serial2 (pins 16, 17) belongs to the ODrive.
8. The axis letters in G-code are X, Y, Z, A, B, C, U. Marlin's names `I`, `J` and `K` are not valid axis letters. `G28 I`, `G28 J` and `G28 K` run a full `G28`, because the letter is ignored.
9. The Z endstop is on pin 40 because pin 18 picked up motor noise. Keep it off TX and RX pins.
10. `M280` runs at once, not after queued moves. Send `M400` first.
11. ODrive commands must end in `\n` alone. Never use `println()` for them.
12. `M42` is patched so that S0 and S1 never start a timer. Do not undo it. For a new relay prefer a pin without one.
13. Relays are active-high now. A module swap must also change the `*_OFF_LEVEL` defines.
14. In a servo ramp use `write()`, not `move()`: `move()` blocks 2 s per step.
15. The UV lid interlock is compiled out, because no lid switch is fitted. Turning it on without the switch blocks the lamp.
16. After a motor-power loss, moves are refused until a `G28` leaves X, Y, Z and B homed. With the power back, `G28 B` opens the way out: X right, Y back and B up. With Gripper-B push Y back by hand before that, while the power is off; there X right waits for the Z home. This works only with pin 43 wired. Leave `RMR_MOTOR_POWER_REQUIRED` off until then, or nothing homes.
17. A new firmware message must not contain, or start with, an existing one. The pages match text.
18. Nothing silently moves an existing spin datum. After a reset: `G28`, `M752`, then `M751`.
19. The spin datum is lost on every board reset.
20. The datum is brought into the current turn before each return move. Never go back to setting it again automatically.
21. `M112` frees the chuck to coast; it does not brake it. `M0` and `M1` wait for `M108`.
22. The ODrive never acknowledges a write. Check the effect.
23. `clearErrors()` erases the fault. Call `reportFault()` first.
24. An unreadable ODrive reply is a failed read, never zero.
25. A spin command that failed still answers `ok`. Only `OK: CYCLE_COMPLETE` (M750), `OK: HOME_SET` (M751), and `OK: INDEX_COMPLETE` or `OK: FRAME_REFERENCED` (M752; after the second one no zero is set yet) mean success. Some failures print no closing line at all.
26. `M752` and `M750 H1` turn the chuck: take everything off it first. Above 120 RPM the lid must have been commanded closed.
27. Stop in the spin panel sends `M112`. The soft stop is the Process Sequencer's Stop (`M410`). It also skips the moves, homes and spins that were sent before it. It has never been tried on the machine, and it does not interrupt `M752`.
28. How the pages know what is homed: `M118 RMR:HOMED_ALL` and `M756`. A full home is X, Y, Z and B. X and Y let go after 120 s without a move, except during a sequencer run (`M84 S0`).
29. The Run Log block is shared. Edit the Controller's copy, then run `tools/sync_runlog.py`.
30. The keep-out gate is written but off (`KEEPOUT_GATE`), until its zones come from the measured machine. The zones are generated.
31. Storage towers: read `M757` before a tower home, and give the count with `M758` after it.
32. No crash switch is fitted, so nothing stops a move down. The Z crash input exists only in a Gripper-B build with `RMR_Z_CRASH_FITTED`. There, open means a crash or a broken wire: then only a Z-only move up and the Z home pass. After a crash stop every move is refused until a `G28` that homes Z. It lifts the head straight up, so look above the head first.
33. A spin, an index search or a lid move needs Z homed, with no plain `M18` or `M84` since, and the head up (Gripper-A: Z 0). `M750` refuses more than 1500 RPM. The lamp goes off before the lid opens and after 600 s. Before it opens the lid, `M280 P1` waits up to 30 s for a turning chuck. If it cannot read the speed at all, it opens, but refuses once if the chuck was last read as turning: look at the chuck first.
34. Syringe guard: moves that would drive the X beam or the head into the syringe are refused. With Gripper-B so is a move that brings the Z column up against the syringe's rails, as long as the board knows the place: left of X 300 and in front of Y 8 the head must be at Z 100 or deeper. Way in: Y 8, Z 100, forward, down. Way out: Z 100, Y back, up. In a Gripper-A build the column is not covered until the syringe stands at its new place (#583).
35. X1P storage tower: its firmware (`M760` to `M762`, `G28 U A`) is written but off (`RMR_X1P_TOWER`), and never ran on a board. On, it replaces the belt towers'. After any doubt it refuses every `G0` and `G1` until a full `G28 U A`.
