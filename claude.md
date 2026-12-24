# Robot-Making Robot

A gantry robot for pick and place and dispensing, driven by Marlin 2.1.2.7 on an Arduino Mega 2560. It is not a 3D printer. Three gantry axes, four more linear axes (syringe height, syringe, two storage towers), a gripper servo, a lid servo, a spin coater on an ODrive S1, a UV lamp and a gas valve.

This file holds what you must know before you touch anything. Details are one link away: read the linked file before you change that subsystem.

## Before you act

1. **Never move the machine, or open its serial port, without the owner's word and a person in the room.** Opening the port resets the Mega and loses the spin coater's zero.
2. **`ok` does not mean success.** Refused moves, homes, lid moves and spins also answer `ok` (gotchas 1, 25, 30 to 34).
3. **`M112` is final.** Only a board reset recovers it, never `M999` (6). The spin panel's Stop button sends `M112` (27).
4. **The software guards are not the safety layer.** The hardware E-stop is. The lid switch is not fitted, and pin 43 is not wired yet, so the firmware does not see an E-stop. After every one, look where the head is, then send `G28` (15, 16, 33).
5. **Homing moves more than the axes.** `G28` opens the lid and, with Gripper-A, closes the gripper. `G28 C` retracts the plunger fully: syringe swap only (1, 2, 3). `M752` turns the chuck, and so does the index search after a spin (`H1`, the default) (26).
6. **After a reset, look at the head, then home.** `G28` lifts the head first. Left of about X 300 it can hit the syringe or its shelf, so clear it first: rule 13 in section 5 of the [run sheet](docs/bench/RUN_SHEET.md). Until a `G28`, X moves only to the right, Y only to the rear and the syringe only up (X+, Y-, B-), and every spin, index search and lid move is refused (33, 34).
7. **Do not run the Stamp block or `DemoProgram.gcode`.** At the syringe's place today the Z column hits it, and the press heights go below the chuck (34, issues #572 and #583).
8. **Do not edit generated files.** Most of `CAD/`, `docs/wiring/interface.md`, `keepout_zones.h` and the RMR-KEEPOUT blocks come from scripts in `tools/`.
9. **This repository is public.** No hosts, addresses, credentials, order numbers or names of lab people.
10. **No session state in the repo**: no handoffs, session logs or status banners.

## Axes

| Marlin | G-code | What it moves | Steps/mm | Travel (mm) | Max feed (mm/min) | Homes to |
|---|---|---|---|---|---|---|
| X | X | gantry | 57.14 | 770 | 24000 | min |
| Y, Y2 | Y | gantry, two motors in step | 57.14 | 200, but 150 left of X 350, and less near the syringe (34) | 20000 | min |
| Z | Z | head; **+Z is down**, 0 is the top | 320 | 186 | 3000 | min (top) |
| I | A | cartridge tower | 666.667 | 195.242 | 1200 | max, only `G28 A` |
| J | B | syringe height; 0 is up | 320 | 295 | 3000 | min |
| K | C | syringe; **+C dispenses**, 0 is open | 1600 | 125 | 480 | min, only `G28 C` |
| U | U | library tower | 666.667 | 225.877 | 1200 | max, only `G28 U` |

X 0 is at the left and Y 0 at the rear, seen from the operator.

A bare `G28` homes Z, opens the lid, homes Y and B, closes the gripper, then homes X. `A` and `U` move only after `G28 A` and `M758 A<n>` (`G28 U` and `M758 U<n>`). They are for the belt towers, which are parked and not on the machine. `E` words are ignored without an error.

UV lamp: `M42 P4 S1` on, `S0` off, and off by itself after 600 s. Gas valve: `M42 P42 S1` open, `S0` closed. Gripper-A: `M280 P0 S90` closed, `S170` open. Lid: `M280 P1 S115` closed, `S30` open. Send `M400` before every `M280` (10). Spin: `M750 S<rpm> D<s>`, 1000 RPM without `S`, 1500 at most.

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
| storage: the X1 plan, and the parked belt towers | [docs/storage/README.md](docs/storage/README.md) |
| why something was decided | [docs/adr/README.md](docs/adr/README.md) |
| all other documents | [docs/README.md](docs/README.md) |
| open work | GitHub issues |

## Build and test

```bash
cd firmware/Marlin-2.1.2.7 && pio run -e mega2560
node ui/tests/run.mjs
python tools/check_wiring_pins.py
python tools/check_tower_constants.py
python tools/contrast_check.py
python tools/sync_runlog.py --check
python -m unittest pi-panel/test_rmr_bridge.py pi-panel/test_mask_service.py pi-panel/test_preset_service.py pi-panel/test_head_camera.py
python -m reuse lint
```

These three need a C++ compiler on the PC. Run the one whose code you changed: `python tools/keepout_host_test.py`, `python tools/syringe_guard_host_test.py`, `python tools/lid_chuck_host_test.py`.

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
2. `G28` order is patched: Z, lid, Y, B, gripper, X, then U, A, C if named. The lid opens only over a stopped chuck with the head up. X homes only with Y at the rear and the syringe up.
3. With Gripper-A the gripper closes before X homes, or it hits the frame. A Gripper-B build leaves servo 0 alone and does not home X until its switch has moved.
4. The storage towers home to max. All other axes home to min.
5. Servos go limp 2 s after a move, on purpose.
6. After `M112`, reset the board. `M999` does not help.
7. Serial2 (pins 16, 17) belongs to the ODrive.
8. The axis letters in G-code are X, Y, Z, A, B, C, U. Marlin's names `I`, `J` and `K` are not valid axis letters in any command.
9. The Z endstop is on pin 40 because pin 18 picked up motor noise. Keep it off TX and RX pins.
10. `M280` runs at once, not after queued moves. Send `M400` first.
11. ODrive commands must end in `\n` alone. Never use `println()` for them.
12. `M42` is patched so that S0 and S1 never start a timer. Do not undo it. For a new relay prefer a pin without one.
13. Relays are active-high now. A module swap must also change the `*_OFF_LEVEL` defines.
14. In a servo ramp use `write()`, not `move()`: `move()` blocks 2 s per step.
15. The UV lid interlock is compiled out, because no lid switch is fitted. Turning it on without the switch blocks the lamp.
16. After a motor-power loss, every move is refused until `G28`. This works only with pin 43 wired. Leave `RMR_MOTOR_POWER_REQUIRED` off until then, or nothing homes.
17. A new firmware message must not contain, or start with, an existing one. The pages match text.
18. Nothing silently moves an existing spin datum. After a reset: `G28`, `M752`, then `M751`.
19. The spin datum is lost on every board reset.
20. The datum is brought into the current turn before each return move. Never go back to setting it again automatically.
21. `M112` frees the chuck to coast; it does not brake it. `M0` and `M1` wait for `M108`.
22. The ODrive never acknowledges a write. Check the effect.
23. `clearErrors()` erases the fault. Call `reportFault()` first.
24. An unreadable ODrive reply is a failed read, never zero.
25. A spin command that failed still answers `ok`. Only `OK: CYCLE_COMPLETE` (M750), `OK: HOME_SET` (M751), and `OK: INDEX_COMPLETE` or `OK: FRAME_REFERENCED` (M752) mean success. Some failures print no closing line at all.
26. `M752` and `M750 H1` turn the chuck. Above 120 RPM the lid must have been commanded closed.
27. Stop in the spin panel sends `M112`. The soft stop is the Process Sequencer's Stop (`M410`).
28. How the pages know what is homed: `M118 RMR:HOMED_ALL` and `M756`. A full home is X, Y, Z and B. X and Y let go after 120 s without a move, except during a sequencer run (`M84 S0`).
29. The Run Log block is shared. Edit the Controller's copy, then run `tools/sync_runlog.py`.
30. The keep-out gate is written but off (`KEEPOUT_GATE`), until its zones come from the measured machine. The zones are generated.
31. Storage towers: read `M757` before a tower home, and give the count with `M758` after it.
32. The Z crash input exists only in a Gripper-B build. With the input open, only a Z-only move up and the Z home pass. After a crash stop, send `G28`.
33. A spin, an index search or a lid move needs Z homed and the head up. `M750` refuses more than 1500 RPM. The lamp goes off before the lid opens and after 600 s. Before it opens the lid, `M280 P1` waits up to 30 s for a turning chuck. If it cannot read the speed at all, it opens: look at the chuck first.
34. Syringe guard: moves that would drive the X beam or the head into the syringe are refused. The Z column is covered only once the syringe stands at its new place (#583), so today it is not.
