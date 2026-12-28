# Robot-Making Robot (RMR)

Associated with https://arxiv.org/abs/2608.00369

This gantry robot makes multilayer dielectric elastomer actuators (DEAs), which are soft actuators built from many thin rubber layers. For each layer it dispenses liquid elastomer, spins it flat, cures it with UV light and stamps an electrode on it. Some of these steps are still done by hand.

![The machine as scanned in December 2026, as a block model](CAD/18_machine_assembly/18-01_Asbuilt_assembly_v01_asscanned_view_iso.png)

It is **not** a 3D printer. An Arduino Mega 2560 runs Marlin firmware, but only as the motion controller: Marlin already provides G-code parsing, trapezoidal motion planning and multi-axis stepper coordination. The machine has a gantry (X, Y, Z), a syringe on two motors of its own, two servos, a UV lamp, a solenoid valve and a spin coater.

On-site operator: the bench checklist is [`docs/bench/RUN_SHEET.md`](docs/bench/RUN_SHEET.md).
Start there. It holds only the open tasks.

## Find It Fast

| You want | Open |
|---|---|
| the head on the machine today (Gripper-B), as one assembly | [`CAD/20_gripper_b/`](CAD/20_gripper_b/) |
| the earlier head (Gripper-A) | [`CAD/14_gripper_a/`](CAD/14_gripper_a/) |
| Gripper-B's press pad, its base and its mold | [`CAD/20_gripper_b/`](CAD/20_gripper_b/) |
| the stamping mask (do not print for devices yet) | [`CAD/07_mask/`](CAD/07_mask/) |
| to make a mask from your own drawings (trial, not for printing yet) | [`tools/mask_generator/`](tools/mask_generator/README.md) |
| the filter cartridge to print | [`CAD/06_filter_cartridge/`](CAD/06_filter_cartridge/) |
| any other part | [`CAD/README.md`](CAD/README.md), one line per folder |
| an old CAD file, by its old name | [`CAD/90_superseded/README.md`](CAD/90_superseded/README.md) |
| to control the machine | [`ui/RMR_Touch.html`](ui/RMR_Touch.html) (operation) or [`ui/RMR_Controller.html`](ui/RMR_Controller.html) (tuning), in Chrome or Edge. See [Using the Machine](#using-the-machine) |
| the wiring diagram | [`docs/wiring/wiring_schematic_legal.pdf`](docs/wiring/wiring_schematic_legal.pdf). It shows the planned control box. The pins are in [`PIN_MAP.md`](docs/wiring/PIN_MAP.md) |
| how masks and cartridges will be stored | [`docs/storage/X1P_TOWER.md`](docs/storage/X1P_TOWER.md) |
| to build and flash the firmware | [Building and Uploading](#building-and-uploading) |
| what to buy | [`docs/BOM_PURCHASE_2026-12-08.xlsx`](docs/BOM_PURCHASE_2026-12-08.xlsx). Order only the lines with the status `to buy`. [`docs/README.md`](docs/README.md) explains the others |
| any other document | [`docs/README.md`](docs/README.md), one line per document |
| the script that makes a file | [`tools/README.md`](tools/README.md) |

## What Is Built and What Is Not

| State | Parts |
|---|---|
| **On the machine** | gantry, Gripper-B, syringe with its adapter, spin coater, UV lamp, solenoid valve |
| **Built, not in service** | operator panel |
| **Being built or tested** | control box, filter cartridge and stamping mask, hand-moved prototype of the X1P storage tower (not put together yet) |
| **Designed, not built** | new catch basin and lid argon diffuser, syringe tip cap, head camera |
| **Concept** | powered X1P forklift tower, which will store the masks and cartridges |
| **Earlier concept** | X1 forklift tower. Do not print or cut it |
| **Paused** | enclosure |
| **Parked** | the two belt storage towers, the fallback for X1P. Do not print or order them |

## Repository Structure

```
Robot-MakingRobot/
├── firmware/
│   ├── Marlin-2.1.2.7/              # Patched Marlin 2.1.2.7, the PlatformIO project (platformio.ini)
│   │   └── Marlin/
│   │       ├── Configuration.h          # Main firmware config (heavily customized)
│   │       ├── Configuration_adv.h      # Advanced config: SPINCOATER, relays, UV_LID_INTERLOCK, MOTOR_POWER_SENSE
│   │       └── src/                     # Patched Marlin files and the RMR features (list in docs/firmware/REFERENCE.md)
│   │           └── pins/ramps/pins_RAMPS_14_RMR.h  # RMR pin map (board ID 1025)
│   └── programs/DemoProgram.gcode   # Demo pick-and-place cycle
├── ui/                           # The machine's two browser pages (see the note below)
│   ├── RMR_Controller.html          # Web controller (click-optimized, for debugging and tuning)
│   ├── RMR_Touch.html               # Touchscreen web UI (for operation)
│   ├── UI_REFERENCE.md              # The two pages in detail
│   ├── RUN_LOG_PLAN.md              # Design notes for the Run Log tab
│   ├── src/run_plan.js              # Device presets and the run plan
│   └── tests/                       # Node checks for the two pages (see ui/tests/README.md)
├── pi-panel/                     # Raspberry Pi touch-panel bridge, GPIO config, systemd unit, udev rules, README, head camera reader
├── CAD/                          # CAD files, one folder per part of the machine. Start with CAD/README.md
│   ├── 06_filter_cartridge/         # Filter cartridge, and the jigs to glue and assemble it
│   ├── 07_mask/                     # Stamping mask, and the stencil pattern in it
│   ├── 08_latch_test/               # Test masks and a test pile, not machine parts
│   ├── 10_dispense/                 # Syringe adapter, plunger clamp, tip cap
│   ├── 11_spin_coater/              # Catch basin and the lid argon diffuser
│   ├── 12_frame/                    # Endstop, power switch and power supply mounts
│   ├── 13_control_box/              # Control box and operator panel
│   ├── 14_gripper_a/                # Gripper-A, the earlier head
│   ├── 15_storage_towers/           # PARKED: belt storage towers, the fallback
│   ├── 16_head_interface/           # The space each head needs, and the head camera holder
│   ├── 17_enclosure/                # Acrylic skin and tent around the machine
│   ├── 18_machine_assembly/         # The whole machine
│   ├── 19_x1p_tower/                # X1P, the printable forklift tower, the plan for storage (prototype)
│   ├── 19_x1_tower/                 # X1 forklift tower, the earlier concept
│   ├── 20_gripper_b/                # Gripper-B, the head on the machine today
│   │   └── R210_redesign/           # Gripper-B's source files, by Wonjin Kim
│   └── 90_superseded/               # Old versions, do not use
├── tools/                        # Scripts that make and check the CAD files, drawings and lists. See tools/README.md
├── docs/                         # Documents, one folder per subject. Start with docs/README.md
│   ├── adr/                         # Decision records (index in docs/adr/README.md)
│   ├── bench/                       # Bench checklist (RUN_SHEET.md) and the results of August
│   ├── enclosure/                   # Enclosure interface
│   ├── firmware/                    # Firmware reference, gotchas, bench findings
│   ├── head/                        # Head interface, and the 150 mL syringe settings
│   ├── layout/                      # Plan for the folders of this repository, and the CAD naming rules
│   ├── sensors/                     # USB sensor hub and head camera (not built)
│   ├── spincoater/                  # Spin coater contract, ODrive settings, connector pinout
│   ├── storage/                     # X1P tower (the plan), X1 (earlier concept) and the belt towers (parked)
│   ├── wiring/                      # Wiring diagrams, cut files, parts list, PIN_MAP.md
│   └── BOM_*                        # Purchase lists
├── archive/
│   ├── e-axis-programs/             # Retired E-axis syringe programs and segment runner (reference only, see its README)
│   └── spincoater-nano/             # Retired Nano RP2040 spincoater bring-up (reference only, see its README)
├── LICENSE, LICENSES/, REUSE.toml  # Which license covers which file
├── AI_ATTRIBUTION.md             # AI assistance disclosure
├── claude.md                     # Short rules for work on this repository, and where the details are
└── README.md                     # This file
```

`RMR_Controller.html` and `RMR_Touch.html` **are** the machine's UI: the Controller for
debugging and tuning, the Touch UI for operation. Do not start a third one.

`archive/spincoater-nano/SpincoaterStage/INTEGRATION_PLAN.md` is a historical design record, not a plan. Its M750
parameter table is wrong: it documents `A`/`C` as accelerations in rev/s², but the firmware
parses them as ramp *times* in seconds. Treat [`docs/spincoater/CONTRACT.md`](docs/spincoater/CONTRACT.md) as authoritative.

## Current State

This repository records one flash of the current firmware line, on 2026-09-17. `main` has changed
since then: the homing order, the storage tower axes, the lid checks, and what the spin coater does
after a reset or a power loss. **So the board can run an older firmware than this README describes.**
`M115` shows the build date of the firmware on the board, but only a clean build sets that date right.

With the firmware of 2026-09-17, a bare `G28` also homes `A` (then the filter feeder) and `C`, and
homing `C` pulls the syringe plunger all the way back.

The run sheet's spin coater tasks last ran on the machine on 2026-08-19. None of them has been
repeated since. [`docs/bench/RUN_SHEET.md`](docs/bench/RUN_SHEET.md) lists what to repeat.

Session state is not kept in the repo; the August and September handoffs were moved out in
issue #129. Durable decisions are in `docs/adr/`, and durable bench findings are in
[`docs/firmware/BENCH_FINDINGS.md`](docs/firmware/BENCH_FINDINGS.md).

## Hardware Overview

### Motion System

The gantry has three Cartesian axes (X, Y, Z). The firmware also drives four auxiliary linear axes: the syringe height (`B`), the syringe plunger (`C`) and two storage towers (`A` and `U`). There is no extruder (`EXTRUDERS 0`). All stepper drivers are external TB6600 units (optoisolated PUL/DIR/ENA inputs) driven directly from Mega GPIO pins. There is no RAMPS shield, though the pin mapping inherits from RAMPS 1.4 for the gantry axes.

**The two storage towers are not built.** The firmware has their axes ready, for the belt towers that are now parked. It refuses every `A` or `U` move until that tower is homed and its stack is counted (`G28 A`, then `M758 A<n>`; the same for `U`). **Do not send `G28 A` or `G28 U` while no tower is fitted:** the home finds no switch, stops the firmware, and the board needs a reset. In older firmware, `A` is the filter feeder that the machine had before.

| Marlin Axis | G-Code | Function       | Drive           | Steps/mm |
|-------------|--------|----------------|-----------------|----------|
| X           | X      | Gantry X       | GT2-14 belt     | 57.14    |
| Y + Y2      | Y      | Gantry Y       | GT2-14 belt (2 motors, 2 drivers, firmware-synchronized via `Y2_DRIVER_TYPE`) | 57.14 |
| Z           | Z      | Gantry Z       | 5 mm lead screw | 320      |
| I           | A      | Cartridge tower (not built) | GT2 belt on a 50:1 worm | 666.667 |
| J           | B      | Syringe height | 5 mm lead screw | 320      |
| K           | C      | Syringe plunger | 1 mm lead screw | 1600     |
| U           | U      | Mask tower (not built) | GT2 belt on a 50:1 worm | 666.667 |

Steps/mm formula: `(motor_steps_per_rev × microstepping) ÷ linear_travel_per_rev`. The drivers must be set to 1/8 microstepping (1600 steps/rev with 200-step motors). The two storage towers need 1/4 microstepping (800 steps/rev).

### Tuned Motion Parameters

| Parameter | X | Y | Z | A | B | C | U |
|-----------|---|---|---|---|---|---|---|
| Max feedrate (mm/s) | 400 | 333 | 50 | 20 | 50 | 8 | 20 |
| Max feedrate (mm/min) | 24000 | 20000 | 3000 | 1200 | 3000 | 480 | 1200 |
| Max acceleration (mm/s²) | 500 | 200 | 100 | 50 | 50 | 500 | 50 |
| Travel limit (mm) | 770 | 200 | 186 | 195.242 | 295 | 125 | 225.877 |

> Y travel reaches 200 mm only on the right half (X ≥ 350); on the left half keep Y ≤ 150 mm to clear the syringe tower. The firmware does not enforce this: its Y limit is 200 mm everywhere.
>
> These limits are for Gripper-A. The default build is for Gripper-B, the head on the machine, and has its own: [docs/firmware/REFERENCE.md](docs/firmware/REFERENCE.md#motion-parameters).

### End Effectors and Peripherals

- **Gripper servo:** GPIO 5, `M280 P0 S<angle>`, 90° (closed) to 170° (open)
- **Lid servo:** GPIO 6, `M280 P1 S<angle>`, 0 to 180° in firmware; the UIs use 30° (open) and 115° (closed over the spincoater)
- **UV lamp relay:** GPIO 4, `M42 P4 S1` = ON, `M42 P4 S0` = OFF (current active-HIGH modules)
- **Solenoid valve relay:** GPIO 42, `M42 P42 S1` = OPEN, `M42 P42 S0` = CLOSED (current active-HIGH modules)

Both relays are opto-isolated modules powered from a dedicated 3.3 V buck converter rail (shared ground with the Mega). The current modules are active-HIGH (S1 = energize). The original Bestep JQC3F-03VDC-C modules were active-LOW (S0 = energize). The web UIs use explicit ON/OFF button pairs with hardcoded S values (ON = `S1`), which match the current active-HIGH modules. The firmware also drives both relays to their OFF level at boot, on `M112` and on a motor-power loss (issue #131), using `UV_LAMP_OFF_LEVEL` / `SOLENOID_VALVE_OFF_LEVEL` in `Configuration_adv.h`, so a module swap must change those levels too.

Servos deactivate 2 seconds after positioning (`DEACTIVATE_SERVOS_AFTER_MOVE`) to prevent PWM jitter.

### Safety Inputs

- **Motor-power sense (`MOTOR_POWER_SENSE`, enabled):** pin 43 reads the aux contact of the motor contactor (LOW = motors powered). When motor power drops, the firmware stops the planner, clears the queue, marks every axis unhomed, prints `MOTOR POWER LOST`, and refuses `G0`/`G1` moves until a `G28`. It arms only after it first sees motor power, so an unwired pin 43 does not fault at boot.
- **Motor power required (`RMR_MOTOR_POWER_REQUIRED`, disabled):** the firmware would refuse moves, `G28`, spins, lid moves and the UV lamp while pin 43 shows no motor power, from the boot on. **Leave it off until pin 43 is wired and checked with a meter:** with nothing on the pin the board refuses all homing. Details are in [`docs/firmware/GOTCHAS.md`](docs/firmware/GOTCHAS.md), gotcha 16.
- **UV lid interlock (`UV_LID_INTERLOCK`, disabled):** with a lid-closed microswitch on pin 39, the firmware would refuse `M42 P4 S1` while the lid is open and cut the lamp if the lid opens. It was disabled on 2026-09-17 because no switch is fitted, so it refused every UV-on. Re-enable it only once the switch is wired. Either way it is defense in depth; a hardware interlock in series with the lamp supply is the real safety layer.

### Limit Switches

Every homing axis has an endstop:
- X endstop on pin 3 (X_MIN, interrupt-capable)
- Y endstop on pin 14 (Y_MIN)
- Z endstop on pin 40 (Z_MIN, moved from pin 18/TX1 because of EMI)
- J (syringe height, `B`) endstop on pin 23 (J_MIN, moved from pin 17/TX2 to free Serial2 for the ODrive)
- K (syringe plunger, `C`) endstop on pin 63 / A9 (K_MIN, the fully-open plunger end)
- K (syringe plunger, `C`) C_MAX switch on pin 64 / A10 (K_MAX, the fully-pushed end; #284). Only `M119` reports it: it is no hard limit on a dispense
- I (cartridge tower, `A`) light beam on pin 15 (I_MAX), and U (mask tower) light beams on pins 57 and 58 (U_MAX, U_MIN). The towers are not built

All switches (not the light beams) are normally-open, wired common→GND and NO→signal, with internal pullups enabled.

A bare `G28` homes X, Y, Z and B. It does not home the storage towers (#393) or the syringe plunger (#284). `G28 C` homes the plunger, so the pin-63 switch must be wired before you send it, and `INVERT_K_DIR` must be checked on first use (a `G1 C-5` jog must move toward fully open).

## Firmware Details

### Custom Board Definition

A custom board `BOARD_RAMPS_14_RMR` (ID **1025**) inherits from stock RAMPS 1.4 and overrides pin assignments for the I, J, K and U linear axes. **ID 1020 is stock `BOARD_RAMPS_14_EFB`; using it silently selects the wrong pin file.** The following Marlin source files are modified (paths relative to `firmware/Marlin-2.1.2.7/`):

| File | Change |
|------|--------|
| `Marlin/src/pins/ramps/pins_RAMPS_14_RMR.h` | Custom pin map, conflict resolution, J endstop on pin 23, K (syringe) pins and endstop on pin 63, U pins and the storage beams |
| `Marlin/src/core/boards.h` | Board ID `1025` registration (`boards.h:50`) |
| `Marlin/src/pins/pins.h` | Routing `MB(RAMPS_14_RMR)` → pins file |
| `Marlin/src/gcode/calibrate/G28.cpp` | Custom homing order: Z, lid open, Y, J, gripper close (Gripper-A only), X. Then U, I and K, each only when the `G28` names it (`U`, `A`, `C`). With Gripper-B, X homes only once its switch is checked (`RMR_X_SWITCH_MOVED`), and it refuses a `G28` while it knows that the head is under the syringe's rails. A `G28` that leaves X, Y, Z and B homed also clears the motor-power move lock; the lid moves only in such a `G28`. Refuses X and Y while the head is low. Keeps the lid while the head is low or Z is not homed, and turns the UV lamp off before it opens |
| `Marlin/src/gcode/motion/G0_G1.cpp` | Refuses moves after a motor-power loss until re-homed (`Move refused: re-home (G28) after motor power loss`), but for X right (with Gripper-B only once Z has homed), Y back and B up once the power is back and B has homed again, and any move with a C word until C is homed (`Move refused: C not homed (G28 C)`), and any move with a U or A word until that storage tower is homed and counted (`Move refused: U not referenced (G28 U, then M758 U<n>)`). Calls the syringe guard, and the keep-out gate and the Z crash check in the builds that have them |
| `Marlin/src/gcode/control/M42.cpp` | Added a `pin_status <= 1` early return so digital-only writes skip `hal.set_pwm_duty()` on AVR (prevents Timer0/Timer1 conflicts); UV lid interlock hook |
| `Marlin/src/gcode/control/M280.cpp` | Servo clamp removed (soft limits in the HTML only). POLARGRAPH gate on the T parameter removed, so `M280 Px S<angle> T<ms>` does timed linear interpolation on any servo |
| `Marlin/src/gcode/control/M750.cpp` | Spincoater spin cycle handler |
| `Marlin/src/gcode/control/M751_M752.cpp` | Spincoater home datum / index search |
| `Marlin/src/gcode/control/M753.cpp` | ODrive UART diagnostic |
| `Marlin/src/gcode/control/M754.cpp` | ODrive configuration dump (read-only): encoder, index search, bus and regen, watchdog |
| `Marlin/src/gcode/control/M756.cpp` | Homed-state report for the web pages (`RMR_HOME_REPORT`, read-only) |
| `Marlin/src/gcode/control/M757.cpp` | Storage beam report (`RMR_STORAGE_TOWERS`, read-only) |
| `Marlin/src/gcode/control/M758.cpp` | Sets a storage tower's position from its stack count, after `G28 U` or `G28 A` |
| `Marlin/src/gcode/gcode.cpp`, `gcode.h` | Dispatch and declarations for M750 to M754 and M756 to M758. Skips what was sent before a Stop (`M410`): moves, homes, spins, servo moves, dwells, relays on |
| `Marlin/src/feature/rmr_stop_core.h`, `e_parser.h/.cpp`, `Marlin/src/gcode/queue.cpp` | The counter behind that: `M410` lines seen by the serial interrupt against those that left the queue |
| `Marlin/src/feature/spincoater.h/.cpp` | ODrive S1 Serial2 raw ASCII communication layer |
| `Marlin/src/feature/uv_interlock.h/.cpp` | UV lid interlock (`UV_LID_INTERLOCK`) |
| `Marlin/src/feature/rmr_guards.h/.cpp` | Low-head guard for the chuck and the lid, the chuck check before `M280 P1` opens the lid, and the UV lamp's time limit (`RMR_GUARDS`) |
| `Marlin/src/feature/motor_power.h/.cpp` | Motor-power sense (`MOTOR_POWER_SENSE`) |
| `Marlin/src/feature/rmr_relays.h` | Drives the UV lamp and valve relays to OFF at boot, on `M112` and on a motor-power loss |
| `Marlin/src/feature/syringe_guard.h/.cpp`, `syringe_guard_core.h` | Refuses moves that would drive the X beam or the head into the syringe (`RMR_SYRINGE_GUARD`) |
| `Marlin/src/feature/rmr_towers.h/.cpp` | Homing and move refusals of the storage towers U and A (`RMR_STORAGE_TOWERS`) |
| `Marlin/src/feature/z_crash.h/.cpp` | Z crash input, compiled only for Gripper-B with a crash switch (`Z_CRASH_SENSE`) |
| `Marlin/src/feature/keepout.h/.cpp`, `keepout_core.h`, `keepout_zones.h` | Keep-out gate (`KEEPOUT_GATE`, off). The zones are generated: never edit them by hand |
| `Marlin/src/module/motion.cpp` | Limits the homing move of a storage tower to one stroke |
| `Marlin/src/module/stepper.cpp` | Takes no new move while a Z crash stop is pending |
| `Marlin/src/module/temperature.cpp` | An `M410` also asks a running `M750` to stop the rotor (`Spincoater::requestAbort()`). Polls the Z crash input in a Gripper-B build with a crash switch |
| `Marlin/src/MarlinCore.cpp` | Spincoater `safeStop()` and `emergencyStop()` in `kill()`, startup safety disarm in `setup()`, UV interlock and motor-power idle tasks |
| `Marlin/src/inc/SanityCheck.h` | DEACTIVATE_SERVOS_AFTER_MOVE check bypassed |
| `Marlin/Configuration_adv.h` | `SPINCOATER` flag + defaults; `DIRECT_PIN_CONTROL` for M42 relays; `EMERGENCY_PARSER` so M112 bypasses the queue during a blocking M750; `UV_LID_INTERLOCK` (disabled), `MOTOR_POWER_SENSE` (enabled), the head on the machine (`RMR_HEAD`) with its offsets and axis limits, and the limits of the guards and the storage towers |
| `ini/features.ini` | Build registration for these source files |

Several stock RAMPS pins are reassigned to free GPIOs for the auxiliary motors (for example, pin 2 is repurposed from X_MAX to I_STEP and pin 9 from FAN to I_DIR). Pins 16/17 are occupied by Serial2 (the ODrive link). Pins 19/20/21 conflict with Serial1 and I2C, so those peripherals cannot be used without rewiring.

### Key Configuration Choices

- `EXTRUDERS 0`: no extruder. The syringe is the homeable K axis (G-code `C`), Syringe Height is J (`B`), and the storage towers are I (`A`, cartridges) and U (`U`, masks). The towers are in the firmware only: none is built, and the firmware refuses to move them until they are homed and counted
- `AXIS4_NAME 'A'`, `AXIS5_NAME 'B'`, `AXIS6_NAME 'C'`, `AXIS7_NAME 'U'`: G-code letters for the I/J/K/U axes
- All temperature sensors disabled (`TEMP_SENSOR_* 0`): there are no heaters on this machine
- `EXTRUDE_MINTEMP 0`: moot with `EXTRUDERS 0`, since there is no E axis and no cold-extrusion check
- `INVERT_Z_DIR`, `INVERT_I_DIR`, `INVERT_J_DIR` and `INVERT_K_DIR` all `true`. Z and J were verified by physical testing. K (syringe) is flipped so that `-C` homes toward the open end, which still needs checking on first use. I was verified only on the retired filter feeder: for the cartridge tower it is not confirmed, and neither is `INVERT_U_DIR false`
- Custom homing order: Z → lid open (30°) → Y → J (Syr.Ht) → gripper close (90°, Gripper-A only) → X. The towers U and I and the syringe K follow, each only when the `G28` names it (`U`, `A`, `C`)
- `DEACTIVATE_SERVOS_AFTER_MOVE` with a 2-second hold, to prevent servo jitter
- `EEPROM_SETTINGS` disabled: runtime tuning is lost on every reset (see Runtime Tuning below)

## Spin Coater Subsystem

The spin coater uses an ODrive S1 motor controller driving a D5312s-330kV brushless motor with an AMT102 incremental encoder. The Mega 2560 controls the ODrive directly over Serial2 (pins 16/17) at 115200 baud using the ODrive raw ASCII protocol. There is no second Arduino.

```
Mega 2560 (Marlin + M750/M751/M752/M753/M754)  ──Serial2 (115200)──►  ODrive S1  ──►  Motor
```

### Spincoater G-Codes

```gcode
M750 S1000 D30 A5 C1 H1   ; spin cycle: 1000 RPM (1500 at most), 30 s dwell, 5 s ramp-up, 1 s ramp-down, home after
M751                       ; set current position as the 0° home datum (after an M752)
M752                       ; encoder index search, then move back to the saved datum if one exists
M753                       ; UART diagnostic: probes the ODrive link, reports the raw response
M754                       ; ODrive configuration dump (read-only): encoder reference, index search speed, bus and regen limits
```

**M750** is a blocking spin cycle. `S` = RPM, `D` = dwell seconds, `A` = ramp-up **time in
seconds**, `C` = ramp-down **time in seconds**, `H` = home after (0/1). Defaults are
S1000 D30 A5 C1 H1. `S` above 1500 is refused (`ERR: SPIN_RPM_MAX`). All four numeric values must be > 0 or the command aborts with
`ERR: All values must be > 0`. `A`/`C` are converted internally to ODrive ramp rates
(`accel = (rpm/60)/A` rev/s²); they are *not* accelerations.

`M750`, `M752` and lid moves (`M280 P1`) are refused until Z is homed and the head is at the top:
send `G28` after every reset, and raise the head first (`G1 Z0`). The refusals are
`ERR: SPIN_HEAD_LOW` and `Lid refused: ...`. `M280 P1` that opens the lid also waits up to 30 s for a
turning chuck to stop, then refuses. Details are in
[`docs/firmware/GOTCHAS.md`](docs/firmware/GOTCHAS.md), gotcha 33.

The phase order is: boot (first call only), CONNECTING, Vbus read, CALIBRATING/CLOSED_LOOP,
RAMP_UP, MEASURING, RAMP_DOWN, SETTLING, STOPPED, then the optional index home. The cycle emits
real-time telemetry and Welford's online statistics (mean, std dev, min and max RPM) over serial.
It can abort at several points, and every abort still returns a bare `ok` to the host
(see gotcha 13). Judge success only by the terminal line:
`OK: CYCLE_COMPLETE` vs `ERR: CYCLE_COMPLETE_NO_HOME`. An `M410` (the Process Sequencer's Stop)
asks a running M750 to stop the rotor; it then prints `STATE:STOPPED` and `OK: ABORTED`. That
path has not been run on hardware.

**M751** sets the current encoder position as the 0° datum. It can fail: it refuses until an
index search (`M752`, or `M750 ... H1`) has referenced the encoder frame
(`ERR: Frame not referenced; run M752, then M751`), so after every board reset and every
motor-power loss (the ODrive behind the motor contactor restarts, #132) the order is `M752`, then
`M751`. It also refuses without two consistent position reads, and refuses if the
axis is turning faster than about 3 RPM. Success prints `OK: HOME_SET`; a failure *after the ODrive boots* prints a reason plus
`ERR: HOME_SET_FAILED`. If the deferred `boot()` itself fails, M751 prints only
`ERR: ODrive boot failed` and emits **no terminal marker at all**.

**M752** runs the ODrive encoder index search and verifies `axis0.procedure_result`. A completed
search references the encoder frame. With a datum, M752 then re-arms closed loop and commands a
slow trapezoidal move **back to the saved datum** (vel_limit 0.25 turns/s ≈ 15 RPM, 8 s watchdog)
and prints `OK: INDEX_COMPLETE`. With no datum, which is the case after every board reset, it
skips the move and prints `WARN: Frame referenced, no datum; settle skipped, run M751 to set the
zero` and then `OK: FRAME_REFERENCED`. **The search itself physically rotates the chuck.** M752
never moves or adopts a datum. Any failure *after the ODrive boots* prints
`ERR: INDEX_HOME_FAILED` (and, if the settle timed out,
`ERR: INDEX_INCOMPLETE -- datum not reached` immediately before it). If the deferred `boot()`
itself fails (a dead link is the most likely bench failure), M752 prints only
`ERR: ODrive boot failed` and emits **no terminal marker at all**.

The index search references position modulo one turn: it corrects the fractional turn and leaves
the turn count accumulating. So before the move, M752 drops whole turns from the datum
(`DATA: DatumNormalised turns=…`), which keeps the angle and makes the settle a sub-turn move.
This replaced the old `>1 turn from home datum` refusal, which fired on every post-spin home.

**M753** is a UART diagnostic only. It calls `Spincoater::init()`, sends `r vbus_voltage`, and
dumps raw bytes as `DIAG:` lines for up to 2 s. It does not boot the ODrive, does not touch
the datum, and does not move anything, so it is the correct first command on a cold bench.

**M754** reads the ODrive's encoder, index search, bus and regen, and watchdog settings and prints
them as `CFG:` lines. Like M753 it only
calls `Spincoater::init()`, and it moves nothing.

The ODrive *probe and boot* sequence is deferred to the first M750/M751/M752, and runs again on
the first one after a motor-power loss (#132). It only brings the
link up (the Vbus probe and the velocity-mode writes, then `OK: READY`): it runs no index search,
moves nothing and sets no datum (ADR-0026). Serial2 itself is
opened during Marlin `setup()`, which transmits two ODrive IDLE requests on **every** board
reset (startup safety disarm), so pin 16 is not idle at power-on.

The `archive/spincoater-nano/` directory contains the original standalone firmware (Nano RP2040 Connect) and dashboard used for benchtop testing. They are reference files only. The machine uses the integrated Marlin M-codes, and none of the Nano's `SPIN`/`STOP`/`HOME` text commands exist in Marlin.

## Building and Uploading

### Prerequisites

- [VS Code](https://code.visualstudio.com/) with the [PlatformIO](https://platformio.org/) extension
- USB cable to the Arduino Mega 2560

### Build Steps

1. Open the `firmware/Marlin-2.1.2.7/` directory in VS Code with PlatformIO, or `cd` into it: it holds `platformio.ini`.
2. Check that `platformio.ini` has `default_envs = mega2560`.
3. Build: click the PlatformIO checkmark button, or run:
   ```
   pio run -e mega2560
   ```
4. Upload: click the PlatformIO arrow button, or run:
   ```
   pio run -e mega2560 -t upload
   ```

Build from a short path: the AVR toolchain fails on paths over 260 characters. After an
incremental build, `M115` and the boot banner can still show the previous build's timestamp;
avrdude's post-write verify is the reliable check that the upload worked.

### Serial Connection

Connect with the included `RMR_Controller.html` or `RMR_Touch.html` web UI, Pronterface, or any serial terminal at **250000 baud**. The port is typically `/dev/ttyACM0` on Linux or `COM3` on Windows. Opening the port resets the Mega (DTR).

## Using the Machine

### Startup Sequence

```gcode
G28              ; home X Y Z B: Z → lid open → Y → B → gripper close (Gripper-A) → X (not the syringe, not A or U)
G28 C            ; home the syringe only: retracts the plunger fully (syringe swap only)
```

`G28 C` homes the syringe (Marlin K axis, G-code letter `C`) and leaves the plunger fully open at `C0`, so no `G92` reset is needed: the syringe is a homed absolute axis. A bare `G28` no longer homes it (#284), and until it is homed the firmware refuses any `G0`/`G1` with a C word (`Move refused: C not homed (G28 C)`), after every reset and every motor-power loss.

### Moving the Gantry

```gcode
G1 X100 Y50 F3000    ; move to (100, 50) at 50 mm/s
G1 Z10 F600          ; lower Z 10 mm at 10 mm/s
```

Feedrates are in mm/min. Maximums: X 24000, Y 20000, Z 3000.

The firmware refuses a move that would drive the X beam or the head into the lowered syringe (`Move refused:
syringe guard, ...`), and before the first `G28` any move that lowers X, raises Y or raises B. To get out: B to 0,
then Y back, then X right. Before the first `G28`, raise the syringe with
`G28 B`, then move Y and X with the jog buttons or relative moves (`G91`): after a reset the firmware takes X, Y and B
as 0, so `G1 B0` moves nothing. X and Y home only with the head up, and X only with Y at the rear and the syringe up, so use a bare `G28`. Details
are in [`docs/firmware/GOTCHAS.md`](docs/firmware/GOTCHAS.md), gotcha 34.

### Driving Auxiliary Motors

Each auxiliary motor has its own G-code axis letter, so no tool switching is needed:

```gcode
G1 B20 F600      ; move Syringe Height to 20 mm
G1 C5 F300       ; push the syringe plunger to 5 mm from home (+C = dispense; C0 = fully open)

G91              ; relative mode
G1 C5 F300       ; dispense a further 5 mm from the current plunger position
G90              ; back to absolute mode
```

`A` and `U` are the storage towers. No tower is built, so do not send `G28 A` or `G28 U`: the home finds no stack, turns the motor for the full length of a tower (195 mm for `A`, 226 mm for `U`), and then stops the firmware. Anything still connected to that driver would hit its end. A move of `A` or `U` is refused until its tower is homed and counted (`G28 A`, then `M758 A<n>`; `G28 U`, then `M758 U<n>`).

The syringe is a homed absolute axis (Marlin K axis, G-code letter `C`; `C0` = plunger fully open, soft-endstop limit 125 mm). Do **not** use `G92 C0` to re-zero it, because that defeats the soft endstops. For a relative "dispense N mm" nudge, wrap the move in `G91` / `G90` as shown. The old extruder idioms `G1 E…` / `G92 E0` are silently ignored by the current firmware (there is no E axis).

### Servos, UV Lamp, and Solenoid

```gcode
M280 P0 S90      ; close gripper (90°)
M280 P0 S170     ; open gripper (170°)
M280 P1 S115     ; close lid over the spincoater (115°)
M280 P1 S30 T800 ; open lid over 800 ms (timed linear interpolation)

; Relays (current modules are ACTIVE-HIGH):
M42 P4  S1       ; UV lamp ON        (active-high)
M42 P4  S0       ; UV lamp OFF
M42 P42 S1       ; solenoid valve OPEN  (active-high)
M42 P42 S0       ; solenoid valve CLOSED
```

The current relay modules are active-HIGH (S1 = energize, S0 = de-energize). The original Bestep JQC3F-03VDC-C modules were active-LOW (S0 = ON, S1 = OFF). Always comment the intent in production G-code (for example `M42 P4 S1 ; UV_ON`), because the meaning of the S value depends on which relay module is installed.

The firmware turns the UV lamp off by itself after 600 s on, and before it opens the lid.

### Spin Coating

```gcode
M753                       ; UART diagnostic: safe first command, does not boot or move
G28                        ; home X, Y, Z and B; opens the lid. The commands below that turn the chuck need it
M752                       ; index search (+ return to datum, if set): THE CHUCK ROTATES
M751                       ; set current position as 0° datum (needs the M752 first; refuses if the rotor is moving)
M280 P1 S115               ; close the lid (needed above 120 RPM)
M750 S1000 D10 A5 C1 H1    ; 1000 RPM, 10 s dwell, 5 s ramp-up, 1 s ramp-down, home after
```

`A` and `C` are ramp **times in seconds**, not accelerations. `A5 C1` means a 5-second
ramp-up and a 1-second ramp-down.

M750 is blocking: Marlin processes no further commands until the cycle completes, except
`M112`/`M108`/`M410`, which `EMERGENCY_PARSER` dispatches straight from the serial RX path.
Anything else sent during the cycle waits in the 128-byte serial buffer, and bytes past that
are dropped silently. To sequence spin coating after gantry positioning, use the Process
Sequencer in `RMR_Controller.html` or `RMR_Touch.html`; its Spin Coater block sends `M750`.

Watch the serial log, not the phase indicator. Success and failure are distinguished only by
the terminal line:

| Command | Success | Failure |
|---------|---------|---------|
| M750 | `OK: CYCLE_COMPLETE` | `ERR: CYCLE_COMPLETE_NO_HOME` (H1 home failed), or no terminal line at all on an earlier abort or a refusal (`ERR: SPIN_LID_OPEN`, `ERR: SPIN_HEAD_LOW`, `ERR: SPIN_RPM_MAX`) |
| M751 | `OK: HOME_SET` | `ERR: HOME_SET_FAILED` |
| M752 | `OK: INDEX_COMPLETE`, or `OK: FRAME_REFERENCED` when no datum exists | `ERR: INDEX_HOME_FAILED`, or no terminal line on a refusal (`ERR: SPIN_HEAD_LOW`) |

`WARN:` lines carry every datum-integrity message (datum preserved, frame referenced with no
datum, a first datum adopted by `M750 ... H1`, "run M751"). Both UIs show them in a warning row under the
spin phase, and the console keeps them.

### Runtime Tuning (no rebuild needed)

```gcode
M201 X500 Y200 Z100 A50 B50 C500 U50  ; set max acceleration (mm/s²); C = Syringe, A and U = towers
M203 X400 Y333 Z50 A20 B50 C8 U20     ; set max feedrate (mm/s); C = Syringe, A and U = towers
M500             ; NOT AVAILABLE: EEPROM_SETTINGS is disabled in Configuration.h.
                 ;   Reports "EEPROM disabled" and saves nothing.
M501             ; DESTRUCTIVE: does NOT load from EEPROM. It resets every setting to the
                 ;   compiled-in Configuration.h defaults, discarding all runtime tuning.
M503             ; report all active settings (works)
```

Runtime changes last only until the next reset, and opening the serial port resets the Mega.

### Diagnostics

```gcode
M119             ; report endstop states
M114             ; report current position
M756             ; report which axes are homed (read-only)
M757             ; report the storage beams (read-only)
M999             ; recover from "stopped" errors (NOT from M112; after M112, reset/reconnect the board)
```

## Web Controller

There are two UIs, both standalone browser pages in `ui/`: `RMR_Controller.html` (click-optimized, full
control, for debugging and tuning) and `RMR_Touch.html` (touchscreen-optimized, tabbed layout,
for operation). Both speak the same serial contract, and their spincoater parsing is functionally
equivalent but not identical (the Touch UI also raises toasts), so patch each file separately.

Each page reaches the Mega in one of two ways, chosen by how the page is loaded:

- **Web Serial** (opened as a local `file://`): the browser opens the USB port directly. Chrome or Edge required.
- **Pi bridge** (served over `http(s)://`, for example from the Raspberry Pi panel): the page talks WebSocket to `pi-panel/rmr_bridge.py`, which owns the port, so any browser works. See `pi-panel/README.md`.

Override with `?transport=serial|ws` or `?ws=ws://host:port`. The Controller also has a Web Serial / Pi Bridge selector in its header.

`RMR_Controller.html` features:

- XY/Z jog pads with configurable step sizes and per-axis feed sliders
- Per-axis auxiliary motor controls with individual feed sliders (A = cartridge tower, B = syringe height, C = syringe)
- Collapsible acceleration tuning panel (M201) with per-axis sliders. Tuning is RAM-only: EEPROM is disabled, so there are no save or load buttons, and every reset (including connecting) restores the compiled defaults (#59)
- Gripper servo slider (90° to 170°) and lid servo slider (30° open to 115° closed), each with Open/Close buttons and a full-range override textbox; the lid also takes a T<ms> ramp time (default 800 ms)
- UV lamp and solenoid valve ON/OFF button pairs. If the firmware refuses or cuts the UV lamp (`UV inhibited: lid open`, `UV cut: lid opened`), the page raises an error and shows the lamp OFF
- Spincoater panel: RPM/Duration/Rise/Sink inputs, live RPM gauge, SVG circular position dial, Welford stats cards, phase indicator, and four buttons:
  - **Start** (M750), **Set Home** (M751), **Index Home** (M752, which rotates the chuck)
  - **Stop** sends **M112**. This is not a soft stop: it kills the firmware, freewheels the chuck, needs a board reset to recover, and loses the datum. The Process Sequencer's Stop is the soft one: it sends `M410`, which a running `M750` polls and honors by zeroing the rotor (`STATE:STOPPED` + `OK: ABORTED`, untested on hardware).
- E-Stop (M112): recover with a board reset (disconnect and reconnect USB). There is no Reset (M999) button (#133), because `M999` cannot recover from `M112`; type it in the console for the softer "stopped" state
- Position readout with auto-report polling
- G-code Program Runner with Load .gcode, Run/Pause/Stop, and wait-for-ok sequencing: the next line goes out only on the `ok` of the line before it. That `ok` does not mean success (gotcha 13)
- Raw G-code input with command history
- Keyboard shortcuts (both UIs): Esc = E-Stop, except while you type in a field. Arrow keys = XY and PgUp/PgDn = Z, only on the Manual Control (Touch: Jog) tab while nothing runs and no dialog is open
- **Process Sequencer** tab: Homing / Syringe / Spin Coater / UV / Stamp recipe blocks with per-block Run, Run All and Repeat. A `MOTOR POWER LOST`, `Move refused: re-home`, UV refusal or `Error:` line from the firmware fails the running sequence at once.
  - **Syringe block:** doses with a post-dose dwell (2 s default) before a pullback at its own feed (sized on the bench to stop the drip; the max-retract cap defaults to 2 mm), with dose, retract and barrel-stroke guards, a purge routine and an idle warning. The numbers for the 150 mL catheter-tip syringe are in `DISPENSE_150ML.md`.
  - **Homing gate:** Syringe, UV and Stamp stay locked until a full home (a bare `G28`, which homes X Y Z B, or one naming those four) has completed. Dispense, purge and prime also need the syringe homed (`G28 C`). Spin Coater and Homing are always available. See gotcha 17 for what re-locks it.
  - **Argon purge:** the UV block can open the argon solenoid a set number of seconds before UV-on and close it a set number of seconds after UV-off (negative values allowed). The lamp and solenoid always end off and closed, even on Stop.
  - UV progress is drawn on a canvas showing the argon / UV / argon segments. Click it to cycle bar → wave → snake.
- **Run Log** tab: a per-device manufacturing log for multilayer DEAs that mirrors the MLDEA reference sheet. It has one row per dielectric layer (dispense time, volume, RPM set and settled, UV on, cure set and actual, nominal height) and one per electrode (P/N, filter pressed, hold, feeder side). The sequencer fills it in automatically, and every cell can be edited (the recorded value is kept underneath). **Hold** / **Break** buttons pause a run between commands at the end of the layer (or after the next cure or the current block) and record the pause as a row. It also has a **Log on/off** switch, manual "mark now" buttons (all filter pressing is by hand today), a journal of every event including re-runs, and Excel / CSV / JSON export; the `.xlsx` reproduces the reference sheet's layout and formulas. The log is saved in the browser and can also be auto-saved to a folder you pick. Design notes: `ui/RUN_LOG_PLAN.md`
- **Color themes** (header selector; Touch UI: Advanced tab): Auto, Midnight, Tol dark, Tol light and Tol high-contrast. They use Paul Tol's colorblind-safe palettes, and `tools/contrast_check.py` checks every text/surface pair against WCAG AA. Keyboard focus rings and reduced-motion support are included.

`RMR_Touch.html` is the touch-panel variant of the same UI (large controls; Jog, Plan, Masks, Recipe, Log, Spin, Console, Program and Advanced tabs), with the same sequencer, Run Log, themes and Pi-bridge transport.

## Important Gotchas

1. **Axis naming:** G-code uses `A`, `B`, `C` and `U` for the cartridge tower, Syringe Height, Syringe and library tower axes (not `I`/`J`/`K`). This applies to all commands: `G1`, `M201`, `M203`, `G28` and the rest.
2. **The syringe is the C axis, not an extruder:** `EXTRUDERS 0`; the plunger is Marlin's K axis with G-code letter `C` (`+C` = dispense, `C0` = fully open, homed, soft-endstop 0 to 125 mm). `G92 E0` / `G1 E…` are silently ignored with no error, so any program still using them dispenses nothing. The retired programs in `archive/e-axis-programs/` still do.
3. **The storage towers home to MAX:** every other axis homes to MIN, but `A` and `U` home upward until the top of a stack breaks a light beam. They home only when the `G28` names them, and they need a stack count (`M758`) before they move. No tower is built (ADR-0040 parks this design).
4. **Servo deactivation:** servos go limp 2 seconds after positioning. If the gripper needs to hold force actively, `DEACTIVATE_SERVOS_AFTER_MOVE` must be disabled (requires a rebuild) or an external servo controller used.
5. **E-Stop recovery:** `M112` fully kills the firmware and **cannot** be recovered with `M999`. Reset the board (disconnect and reconnect USB, or power-cycle). On reboot the firmware automatically disarms the spincoater. `M999` only recovers from the softer "stopped" state. `EMERGENCY_PARSER` is enabled, so `M112`/`M108`/`M410` act immediately from the serial RX path instead of queueing behind a blocking M750. Side effect: `M0`/`M1` are now compiled in and **pause until an `M108` arrives**, where they previously returned "Unknown command". Any production G-code containing `M0`/`M1` will stall. **This side effect has not been bench-checked.**
6. **Pins 16/17 (Serial2)** are occupied by the ODrive S1 link. **Pins 19/20/21** conflict with Serial1 and I2C. Adding an I2C LCD or another serial device requires rewiring motors.
7. **Direction inversions:** Y, Z, I, J and K all have `INVERT_*_DIR true`, and U has `false`. The directions of I and U are not confirmed. If an axis is added or a motor is rewired, verify its direction on the first test.
8. **AVR `println()` and ODrive:** on AVR, `Serial.println()` sends `\r\n`. The ODrive ASCII protocol expects a bare `\n`, and the stray `\r` causes "unknown command" errors. All ODrive UART writes use `print()` + `write('\n')` instead.
9. **M42 hijacks hardware timers on AVR:** stock Marlin's `M42.cpp` always falls through to `hal.set_pwm_duty(pin, pin_status)` on AVR, which maps to `analogWrite()` and takes over the pin's hardware timer compare unit, even for `S0` and `S1`. On pins tied to Timer1 (for example pin 11 = OC1A, used by Marlin's stepper ISR) this causes intermittent pin-fighting where `M42` appears to work once and then stops. The patched `M42.cpp` adds a `pin_status <= 1` early return so digital-only writes always take the plain `digitalWrite` path. For relay pins, prefer GPIO pads with no timer compare unit (pin 42 = PL7 is used for the solenoid valve; pin 4 = OC0B is tolerable only because of the patch).
10. **Relay module polarity:** the current relay modules are active-HIGH (`M42 Pxx S1` = energize, `M42 Pxx S0` = de-energize). The original Bestep JQC3F-03VDC-C modules were active-LOW (reversed polarity). The web UIs use explicit ON/OFF button pairs with hardcoded S values (ON = `S1`), which match the current active-HIGH modules. The firmware also drives both relays to their OFF level at boot, on `M112` and on a motor-power loss (issue #131), using `UV_LAMP_OFF_LEVEL` / `SOLENOID_VALVE_OFF_LEVEL` in `Configuration_adv.h`, so a module swap must change those levels too.
11. **`Servo::move()` vs `Servo::write()` in interpolation loops:** `move()` calls `attach + safe_delay(SERVO_DELAY) + detach` on every call. With SERVO_DELAY=2000, that is 2 s per step. For tight ramp loops, use `write()` with a manual `attach(0)` before and `write(final)+safe_delay(250)+detach` after. The M280 T parameter uses this approach. The default lid ramp time in the web UIs is 800 ms.
12. **M752 and `M750 ... H1` physically rotate the chuck.** After the index search the firmware re-arms closed loop and, when a datum exists, commands a slow trapezoidal move back to it, at up to about 15 RPM for up to 8 seconds. The owner allows the index search and the settle with the lid open, so the chuck alignment can be checked, but the lid must be closed before a spin above about 120 RPM (ADR-0017). Do not run either with anything resting on the chuck.
13. **`ok` does not mean a spincoater command succeeded.** Every M750/M751/M752 failure path returns normally, so Marlin still emits `ok`. The Program Runner's wait-for-ok continues to the next layer after a failed home. Judge success only by the terminal marker (`OK: CYCLE_COMPLETE` / `OK: INDEX_COMPLETE` / `OK: FRAME_REFERENCED` / `OK: HOME_SET`).
14. **Read the terminal line, not only the phase label.** The pages show every `ERR:` as an error, every `WARN:` in a warning row, and `OK: ABORTED` as "Aborted by operator". Some failures print no terminal line at all (see gotcha 13 and the table under Spin Coating), so a missing line is a failure too.
15. **The spincoater datum is RAM-only.** `_homePos` is not stored in EEPROM, so it is lost on every board reset, including the DTR reset the browser triggers when it connects and the reset that is the only recovery from `M112`. After any reconnect or E-stop, run `G28`, `M752` and then `M751` before any layer that depends on angular registration.
16. **`M112` disarms the spincoater; it does not brake it.** `kill()` requests ODrive IDLE, so the rotor **freewheels** to a stop. This is deliberate: there is no confirmed brake resistor, and regen from a high-RPM chuck could overvolt the DC bus. Coast-down time from full speed has never been measured on this machine.
17. **Sequencer homing gate:** the web UIs track "all axes homed" in the browser. A manual bare `G28` is followed by `M118 RMR:HOMED_ALL`, which Marlin prints back only after the homing finishes; that line unlocks the Syringe, UV and Stamp blocks on every client of the Pi bridge. A `G28` naming X Y Z B counts as a full home too, and C has its own state: homed after the `ok` of a `G28` naming C, not homed after a reset, a Web Serial connect, `MOTOR POWER LOST`, a kill or the firmware's C refusal, and unknown otherwise (only not homed blocks the syringe; #284); partial homing (`G28 X Z`) does not unlock. The firmware's `M756` report then corrects the pages. E-stop (software or the physical one reported by the Pi bridge), `M18`/`M84` without a number after `S`, connect or disconnect, a firmware restart, `MOTOR POWER LOST` or `Move refused: re-home` re-locks.
18. **Pulling the USB cable mid-spin does not stop the chuck.** `M750` has no host-presence check, so the cycle runs to the end. Keep the master power switch within reach (issue #81).

## AI Attribution

Portions of this project's documentation, firmware configuration, and supporting code were written or edited with the help of Claude (Anthropic), and one April 2026 contribution came from the GitHub Copilot coding agent. The project author reviewed all AI-assisted work before it was merged; some merged changes have not yet run on hardware. See [AI_ATTRIBUTION.md](AI_ATTRIBUTION.md) for details.

## License

The repository uses three licenses, one per type of content. `REUSE.toml` maps every file to its license ([REUSE](https://reuse.software)), and the texts are in `LICENSES/`. The root `LICENSE` file explains the split.

- **Software**, GPL-3.0-or-later: the firmware changes and additions, `ui/`, `pi-panel/`, `tools/` and `archive/`.
- **Hardware**, CERN-OHL-S-2.0: `CAD/` (except most of Gripper-A, below) and the drawings, wiring sheets, laser files and bills of materials under `docs/`. The scripts that generate them are software.
- **Documentation**, CC-BY-SA-4.0: the Markdown files, `docs/adr/` included.

The vendored Marlin tree (`firmware/Marlin-2.1.2.7/`) stays under Marlin's GPL-3.0-or-later, and its files with other licenses keep them. Gripper-A's rack-and-pinion gripper (`CAD/14_gripper_a/`, all but the pad overmold `14-20` and `14-21`, and its old versions in `CAD/90_superseded/14_gripper_a/`) was modified from OpenBuilds designs and stays CC-BY-SA-4.0, as their license requires: this design incorporates OpenBuilds, LLC design work(s) shared Open Source under the CC BY-SA 4.0 License. The ODrive pinout photo (`docs/spincoater/SpincoaterPinMap.jfif`) is ODrive Robotics' work and is not licensed by this project.
