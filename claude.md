# Robot-Making Robot — Marlin Firmware Project

## What This Project Is

A custom gantry-based robot driven by Marlin firmware on an Arduino Mega 2560. It is NOT a 3D printer — it's a pick-and-place / dispensing system with a 3-axis gantry, three auxiliary linear actuators, two servos, and a solenoid valve. Marlin is used as the motion controller because it provides production-grade G-code parsing, trapezoidal motion planning, and multi-axis stepper coordination out of the box.

## Session state

Session state is kept outside the repo: no handoff docs, session logs or status banners, in this file or anywhere else. The August and September handoffs were moved out in issue #129. Their still-valid decisions are `docs/adr/0001` to `0006` (each ADR names the handoff decision number it came from), and their durable bench findings are under **Bench findings** below. `RUN_SHEET.md` keeps its dated bench results.

## Hardware

### Stepper Drivers
All drivers are TB6600 (external, optoisolated PUL/DIR/ENA inputs). They are driven directly from Mega GPIO pins — there is no RAMPS shield, but the pin mapping mirrors RAMPS 1.4 for the gantry axes.

**Wiring convention (sheets 1 and 2B):** PUL+, DIR+ and ENA+ connect to Mega digital outputs. PUL-, DIR- and ENA- are jumpered at the driver (COM), and one COM wire per driver runs to 0V-S, the Mega's 0 V. ENA is active-low (LOW = motor enabled).

### Axis Map

| Marlin Axis | G-Code Letter | Function | PUL Pin | DIR Pin | ENA Pin | Steps/mm | Notes |
|---|---|---|---|---|---|---|---|
| X | X | Gantry X | A0 (54) | A1 (55) | 38 | 57.14 | GT2-14 pulley (28 mm/rev), 1600 steps/rev (1/8 µstep) |
| Y | Y | Gantry Y1 | A6 (60) | A7 (61) | A2 (56) | 57.14 | GT2-14 pulley — drives the first Y motor via its own TB6600 |
| Y2 | — | Gantry Y2 | 36 | 34 | 30 | (follows Y) | Second Y motor on its own TB6600; `Y2_DRIVER_TYPE` makes Marlin pulse this pin set in lockstep with Y |
| Z | Z | Gantry Z | 46 | 48 | A8 (62) | 320 | 5 mm/rev lead screw, 1600 steps/rev (1/8 µstep) |
| I | A | Filter Feed | 2 | 9 | 12 | 320 | 5 mm/rev lead screw — homeable linear axis (AXIS4_NAME='A') |
| K | C | Syringe | 13 | 19 | 20 | 1600 | 1 mm/rev lead screw — homeable linear axis (AXIS6_NAME='C', was E0 extruder). Homes to MIN, `INVERT_K_DIR true` |
| J | B | Syringe Height | 21 | 22 | 31 | 320 | 5 mm/rev lead screw — homeable linear axis (AXIS5_NAME='B') |
| — | — | Spincoater | — | — | — | — | ODrive S1 on Serial2 (pins 16/17) — M750/M751/M752/M753 |

**Steps/mm formula:** (motor_steps_per_rev × microstepping) ÷ linear_travel_per_rev
- Belt axes: 200 × 8 ÷ 28mm (GT2 × 14 teeth) = 57.14 steps/mm
- 5 mm lead screw axes: 200 × 8 ÷ 5mm = 320 steps/mm
- 1 mm lead screw (syringe): 200 × 8 ÷ 1mm = 1600 steps/mm

### Limit Switches
- X endstop: pin 3 (X_MIN, hardware interrupt capable)
- Y endstop: pin 14 (Y_MIN)
- Z endstop: pin 40 (Z_MIN — moved from pin 18/TX1 due to EMI sensitivity)
- I endstop (Filter Feed): pin 15 (I_MAX, RAMPS Y+ header) — homes to MAX (far end)
- J endstop (Syringe Height): pin 23 (J_MIN, moved from pin 17/TX2 to free Serial2 for ODrive)
- K endstop (Syringe): pin 63 (A9, AUX-2 header) — homes to MIN (fully-open / retracted end). Converted from E0 extruder; NO switch, `K_MIN_ENDSTOP_INVERTING true`, `INVERT_K_DIR true`.
- K max endstop (Syringe, C_MAX): pin 64 (A10, AUX-2 header) at the fully-pushed end (ADR-0023, #284, pin table #276). Same switch logic as K_MIN: NO switch, `USE_KMAX_PLUG`, `K_MAX_ENDSTOP_INVERTING true`. K homes to MIN and `ENDSTOPS_ALWAYS_ON_DEFAULT` is off, so C_MAX is reported by `M119` and stops nothing: it is no hard limit on a +C dispense, the soft endstop `K_MAX_POS` is. Making it stop an over-push needs `M120` around the dispense or always-on endstops (every axis, the EMI-prone Z switch too, gotcha #9), a decision not taken in #284.

Switch type: normally-open, wired common→GND, NO→signal pin. Internal pullups enabled via `ENDSTOPPULLUPS`. Logic: untriggered=HIGH, triggered=LOW, `*_ENDSTOP_INVERTING true`.

### Servos
- Servo 0 (gripper): GPIO 5 — `M280 P0 S<angle>`, soft limits 90°–170° in HTML slider, full 0–180° via override textbox
- Servo 1 (lid): GPIO 6 — `M280 P1 S<angle>`, full 0–180° range, no firmware clamp
- `DEACTIVATE_SERVOS_AFTER_MOVE` enabled — PWM signal cuts after 2 seconds to prevent jitter
- `SERVO_DELAY { 2000, 2000 }` — hold time before deactivation

### Relay Outputs (UV Lamp + Solenoid Valve)
Two opto-isolated relay modules control the UV cure lamp and the dispense solenoid valve. Both modules are powered from a dedicated 3.3 V buck converter rail sharing ground with the Mega. Triggered via `M42` from G-code (`DIRECT_PIN_CONTROL` enabled in `Configuration_adv.h`).

- **UV lamp:** pin 4 (RAMPS SERVO3 slot, AVR OC0B / Timer0)
- **Solenoid valve:** pin 42 (AUX2_08 header, AVR PL7, pure GPIO — no timer compare unit)
- **Current modules (active-HIGH):** `M42 Pxx S1` = energize (ON), `M42 Pxx S0` = de-energize (OFF).
  - `M42 P4 S1` = UV ON, `M42 P4 S0` = UV OFF
  - `M42 P42 S1` = valve OPEN, `M42 P42 S0` = valve CLOSED
- **Original modules (Bestep JQC3F-03VDC-C, active-LOW, replaced):** The opto LED cathode tied to the IN pin, so pulling IN to GND energized the coil. `M42 Pxx S0` = ON, `M42 Pxx S1` = OFF. Boot-time floating inputs were pulled HIGH by the module's internal pullup (safe de-energized state).
- **HTML UI:** Uses explicit ON/OFF button pairs (not a stateful toggle) that send hardcoded S values: ON/OPEN = `S1`, OFF/SHUT = `S0`. That matches the current active-HIGH modules; with active-LOW modules every button would do the opposite of its label.
- **Firmware off-drive (issue #131):** the firmware drives both relays to their OFF level early in `setup()`, first thing in `kill()` (M112) and again in `minkill()`, and when `MOTOR_POWER_SENSE` sees motor power drop (`RmrRelays::allOff()`, `src/feature/rmr_relays.h`). It prints nothing. Pins and OFF levels are `UV_LAMP_PIN` / `UV_LAMP_OFF_LEVEL` and `SOLENOID_VALVE_PIN` / `SOLENOID_VALVE_OFF_LEVEL` in `Configuration_adv.h`, both `LOW` for the current active-HIGH modules. A module swap must change them, or the firmware turns the relays ON at every boot and E-stop. **Not covered: the bootloader window** between a reset and `setup()`, when both pins float as inputs. If a module pulls in on a floating IN, only a pull-down on IN (a pull-up for an active-LOW module) fixes that.

**Why pin 42 and not pin 11 or pin 28:** pin 11 = OC1A collides with Marlin's stepper ISR (Timer1); `analogWrite(11, ...)` fights the stepper timer continuously. Pin 28 is `E0_DIR_PIN` and is actively driven by the stepper subsystem on every syringe move. Pin 42 (PL7) has no hardware timer compare unit and no stepper/endstop/servo claim. See gotcha #12 for the underlying M42.cpp bug that caused the initial pin-11 failure and the patch that fixes it.

### Dual-Y Configuration
The two Y-axis motors are each on their own TB6600 driver, with independent PUL/DIR/ENA signal sets coming from the Mega. Pin set Y (A6/A7/A2) drives the first Y motor and pin set Y2 (36/34/30) drives the second. `Y2_DRIVER_TYPE` is defined in `Configuration.h`, which is what tells Marlin to pulse both pin sets in lockstep so the motors stay synchronized — the synchronization happens in firmware, not by splicing the Mega outputs together externally. Because each motor has its own driver, auto-squaring (`Y_DUAL_ENDSTOPS`) is possible in principle, but only if a second Y endstop is added (currently only pin 14 / Y_MIN is populated).

## Firmware Architecture

### Board Definition
Custom board `BOARD_RAMPS_14_RMR` (ID **1025**) inherits from stock RAMPS 1.4 and overrides pin assignments for I/J linear axes and E0 extruder, plus resolves conflicts.

> **Do not use 1020.** That ID is stock `BOARD_RAMPS_14_EFB` (`boards.h:45`). Registering RMR as 1020 is *not* a compile error — the macro names differ — so it fails silently: `pins.h` reaches its `RAMPS_14_EFB` branch before `#elif MB(RAMPS_14_RMR)`, and the board is flashed with stock RAMPS pin assignments instead of `pins_RAMPS_14_RMR.h`. The J endstop lands back on pin 17 (Serial2 TX to the ODrive) and heater/fan MOSFETs are driven where steppers should be.

**Files that define the board** (under `firmware/Marlin-2.1.2.7/`):
- `Marlin/src/pins/ramps/pins_RAMPS_14_RMR.h` — pin overrides and conflict resolution
- `Marlin/src/core/boards.h` — board ID registration (`boards.h:50`, `#define BOARD_RAMPS_14_RMR 1025`)
- `Marlin/src/pins/pins.h` — routing `MB(RAMPS_14_RMR)` to the pins file

### Pin Conflicts Resolved in pins_RAMPS_14_RMR.h
| Pin | Stock RAMPS Function | Our Use | Resolution |
|-----|---------------------|---------|------------|
| 2 | X_MAX_PIN | I STEP (Filter Feed) | X_MAX_PIN → -1 |
| 9 | FAN (MOSFET_B) | I DIR (Filter Feed) | MOSFET_B_PIN → -1 |
| 12 | PS_ON_PIN | I ENABLE (Filter Feed) | PS_ON_PIN → -1 |
| 13 | LED_PIN | E0 STEP (Syringe) | LED_PIN → -1 |
| 15 | Y_MAX_PIN | I_MAX endstop (Filter Feed) | Y_MAX_PIN → -1 |
| 19 | Serial1 RX / Z_MAX | E0 DIR (Syringe) | Z_MAX_PIN → -1, OK if Serial1 unused |
| 20 | I2C SDA | E0 ENABLE (Syringe) | OK if I2C unused |
| 21 | I2C SCL | J STEP (Syringe Height) | OK if I2C unused |
| 16 | Serial2 TX | ODrive S1 UART TX | J endstop moved from pin 17 to pin 23 |
| 17 | Serial2 RX | ODrive S1 UART RX | Was J_MIN_PIN, now Serial2 RX for spincoater |

**Warning:** Pins 19/20/21 conflict with Serial1 and I2C. Pin 18 (Serial1 TX) is now free after Z endstop moved to pin 40, but pin 19 (Serial1 RX) is still occupied by E0 DIR. If an I2C device (LCD, sensor) or a second serial device is ever added, those motors must be rewired to free GPIOs. Pins 16/17 are now occupied by Serial2 (ODrive S1 link).

### Key Configuration.h Settings
```
MOTHERBOARD              BOARD_RAMPS_14_RMR
EXTRUDERS                0           (no extruder — syringe is now the K linear axis)
AXIS4_NAME               'A'         (G-code letter for I axis — Filter Feed)
AXIS5_NAME               'B'         (G-code letter for J axis — Syringe Height)
AXIS6_NAME               'C'         (G-code letter for K axis — Syringe; AXIS6_ROTATES OFF = linear)
I_DRIVER_TYPE            A4988       (Filter Feed — linear axis)
J_DRIVER_TYPE            A4988       (Syringe Height — linear axis)
K_DRIVER_TYPE            A4988       (Syringe — linear axis, was E0 extruder)
TEMP_SENSOR_0            0           (disabled — no heaters)
EXTRUDE_MINTEMP          0           (moot with EXTRUDERS 0 — auto-undef'd, no E axis)
NUM_SERVOS               2
DEACTIVATE_SERVOS_AFTER_MOVE  enabled (anti-jitter, 2s hold)
SERVO_DELAY              { 2000, 2000 }
X_HOME_DIR / Y_HOME_DIR  -1          (home to min endstop)
Z_HOME_DIR               -1          (home to Z_MIN endstop, pin 40)
I_HOME_DIR                1          (home to I_MAX endstop, pin 15 — far end)
J_HOME_DIR               -1          (home to J_MIN endstop, pin 23 — moved from 17 to free Serial2)
K_HOME_DIR               -1          (Syringe homes to K_MIN endstop, pin 63 — fully-open end)
K_MIN_POS / K_MAX_POS    0 / 125     (travel capped at 125 mm; screw measures ~135 mm full stroke; 1 mm/rev lead screw)
Z_SAFE_HOMING            disabled    (Z homes first via HOME_Z_FIRST)
Z_HOMING_HEIGHT          0           (no Z clearance move in G28: +Z is down here, #367; Z_AFTER_HOMING undefined)
HOME_Z_FIRST             enabled     (in Configuration_adv.h)
Homing order             Z → [lid open] → Y → J → [gripper close] → X → I; K(Syringe) last, only when the G28 names C  (G28.cpp patched, ADR-0023, #364)
INVERT_Z_DIR             true        (verified by physical test)
INVERT_I_DIR             true        (verified by physical test)
INVERT_J_DIR             true        (verified by physical test)
INVERT_K_DIR             true        (Syringe — flipped vs old E0 so -C homes toward open; VERIFY on first test)
```

### Motion Parameters
```
Max Feedrate (mm/s):     X=400  Y=333  Z=50  I(A)=33  J(B)=50  K(C)=8
  (mm/min equivalents):  X=24000 Y=20000 Z=3000 A=2000 B=3000 C=480 (UI slider cap)
Max Acceleration (mm/s²): X=500  Y=200  Z=100  I(A)=150  J(B)=50  K(C)=500
Steps/mm:                X=57.14 Y=57.14 Z=320 I=320 J=320 K=1600
Travel limits (mm):      X=770  Y=200  Z=186  I=343  J=295  K=125   (Y max 200 only at X>=350, else 150)
Homing feedrates (mm/s): X=50  Y=50  Z=15  I(A)=25  J(B)=25
Homing bump (mm):        X=5   Y=5   Z=10  I=2     J=2
Homing bump divisor:     X=2   Y=2   Z=4   I=4     J=4
ENDSTOP_NOISE_THRESHOLD  7     (max — required for EMI rejection on Z)
```

### Patched Marlin Source Files

| File | Modification |
|------|-------------|
| `src/gcode/calibrate/G28.cpp` | Custom homing order: Z→lid open→Y→J→gripper close→X→I, then K only when the `G28` names C (`doK = homeK`, ADR-0023: a bare `G28` skips it). Clears the motor-power move lock (`motor_power::clear_rehome()`). Z homes before the lid opens (#364); a `G28` that does not home Z opens the lid before any axis moves. Servo 0 closes to 90° before X homing to prevent collision. SECONDARY_AXIS_CODE I/J entries replaced with NOOP. |
| `src/gcode/control/M42.cpp` | Added `if (pin_status <= 1) return;` early exit so digital-only writes never fall through to `hal.set_pwm_duty()`. Stock Marlin's AVR path unconditionally calls `analogWrite()` on every M42, which hijacks the pin's timer compare unit (catastrophic on pin 11 = OC1A / stepper ISR). See gotcha #12. Also carries the UV lid interlock gate (gotcha #15). |
| `src/gcode/motion/G0_G1.cpp` | Refuses `G0`/`G1` after a motor-power loss until re-homed (`Move refused: re-home (G28) after motor power loss`), gotcha #16. Refuses a `G0`/`G1` with a C word while C was never homed (`axis_was_homed(K_AXIS)`), with `Move refused: C not homed (G28 C)`, before the line's feedrate or destination is read (ADR-0023, gotcha #1). With `KEEPOUT_GATE` (off by default) it calls `keepout::refuses()` after `get_destination_from_command()` and, on a refusal (`Move refused: keep-out ...`), restores the line's feedrate and queues nothing (ADR-0023, #285, gotcha 30). |
| `src/module/temperature.cpp` | The `M410` path also calls `Spincoater::requestAbort()`, which a running `M750` polls (`abortRequested`) to stop the rotor without a kill. |
| `src/gcode/control/M280.cpp` | Firmware-side servo clamp removed — soft limits enforced in HTML slider only. Override textbox allows full 0–180°. POLARGRAPH gate on T parameter removed — any servo can now use `M280 Px S<angle> T<ms>` for timed linear interpolation. Uses `servo[i].write()` (not `move()`) in the interpolation loop to avoid per-step 2s SERVO_DELAY blocks; explicit `attach(0)` before the loop and `write()+safe_delay(250)+detach` after. |
| `src/MarlinCore.cpp` | `kill()` drives the UV lamp and valve relays off first (`RmrRelays::allOff()`, issue #131), then stops and disarms the spincoater before `minkill()`'s `cli()` (gotcha 21); `minkill()` repeats the relay write; `setup()` drives the relays off before anything else and later disarms the ODrive (`Spincoater::startupSafetyDisarm()`); `idle()` runs the UV-lid and motor-power tasks. |
| `src/inc/SanityCheck.h` | Sanity check for DEACTIVATE_SERVOS_AFTER_MOVE commented out — stock Marlin requires Z_PROBE_SERVO_NR or switching toolhead, which don't apply here. |

### Critical Gotchas
1. **Syringe is the K axis (G-code 'C'), not an extruder:** Converted from the E0 extruder to a homeable linear axis (`EXTRUDERS 0`, `K_DRIVER_TYPE A4988`, `AXIS6_NAME 'C'`, `AXIS6_ROTATES` off). Dispense with `G1 C<mm>` (**+C = push/dispense**, since `INVERT_K_DIR true`); zero = fully open (plunger retracted). **The old `G1 E…` / `G92 E0` idioms are now SILENTLY IGNORED** (no E axis, no error) — all syringe G-code must use `C`. Home with `G28 C`, and only at a syringe swap: it retracts the plunger fully. **A bare `G28` does not home the syringe** (since #284, ADR-0023; before that it homed C last and retracted the plunger); a `G28` naming all six axes does. **A `G0`/`G1` with a C word is refused while C was never homed** (after every reset and every motor-power loss): the firmware prints `Move refused: C not homed (G28 C)` and still answers `ok` (gotcha 25), so the page that sent the refused move shows it as an error and halts its running sequencer or program on it, every other page on the Pi bridge only warns (gotcha 30), and every page marks C not homed. The pin-63 switch must be wired before any `G28 C`. Cold-extrusion checks (`EXTRUDE_MINTEMP`, `M302`) no longer apply. `K_MAX_POS` is 125 mm (travel capped below the ~135 mm measured stroke; 1 mm/rev screw → 1600 steps/mm), soft-endstop-enforced. On first bring-up, VERIFY `INVERT_K_DIR` (jog `G1 C-5` must move toward fully-open) before trusting `G28 C`.
2. **Custom homing order (G28.cpp patched):** A bare `G28` homes in order: Z → [lid servo opens to 30°] → Y → J(Syr.Ht) → [gripper servo closes to 90°] → X → I(Filter Feed). K(Syringe) homes last, and only when the `G28` names C (ADR-0023, #284); on 2026-11-28 the owner kept the order of the day, which opened the lid first (B, Z, Y, X, A was proposed and not adopted). **Z homes before the lid opens** since #364 (owner 2026-12-04): the lid swings flat about a vertical axis at about the spin coater rim's height (#361), and Z0 is the top of travel, so homing Z first lifts a head left low over the chuck toward the top, away from the lid (the clearance at Z0 is not measured for Gripper-A, #361). A `G28` that does not home Z (`G28 X Y`, `G28 C`) opens the lid before any axis moves, as before. A `G28 O` with nothing to home returns before both and leaves the lid where it is; one that homes runs as the same `G28` without the `O`. Every `G28` that completes still ends with the lid at 30°, so the UIs' lid tracking and the `M750` lid gate (gotcha 26) are unchanged. A Z home that fails (`VALIDATE_HOMING_ENDSTOPS`, or a motor-power loss mid-home) now calls `kill()` before the lid moves, so the lid stays where it was. A completed `G28` also clears the motor-power move lock (gotcha #16). HOME_Z_FIRST is enabled, Z_SAFE_HOMING is disabled. **`G28` never moves Z except to home it** (#367): `Z_HOMING_HEIGHT` is 0 in `Configuration.h`, so the stock pre-homing Z clearance move (`do_z_clearance()`, a move to Z = `Z_HOMING_HEIGHT`, which is DOWN here since +Z points down) is skipped, and `Z_AFTER_HOMING` stays undefined. Left undefined, `Z_HOMING_HEIGHT` came from the unused probe setting `Z_CLEARANCE_BETWEEN_PROBES` (5), and every `G28` that homed any axis other than Z (X, Y, A, B or C) first moved the head down to Z 5 if it was above it: always in a full `G28`, right after Z homed and after a reset (Z reads 0), where it was a blind 5 mm drop. A `G28 R<mm>` still requests that move explicitly, to Z = `<mm>`.
3. **Gripper closes before X homing:** Servo 0 is commanded to 90° with a 300ms delay before X homing begins, to prevent the gripper from colliding with the frame.
4. **Filter Feed homes to MAX:** I_HOME_DIR=1, endstop is on the far end (I_MAX, pin 15). All other axes home to MIN.
5. **Servo jitter prevention:** `DEACTIVATE_SERVOS_AFTER_MOVE` cuts PWM signal 2 seconds after `M280` command. Servo goes limp after that — fine if grip is mechanically self-holding. SanityCheck.h patched to allow this without a Z probe defined.
6. **E-Stop recovery:** `M112` fully kills the firmware (`kill()` → interrupts off, terminal loop) — it **cannot** be recovered with `M999`. Recover by resetting the board: reconnect USB (DTR toggles a reset) or power-cycle. On reboot the firmware automatically disarms the spincoater ODrive (startup safety disarm). `M999` only recovers from the softer "stopped" state (after `stop()`-class errors). Note: with `EMERGENCY_PARSER` enabled, `M108`/`M112`/`M410` act immediately from the serial RX path (bypassing the queue), and `M0`/`M1` are now compiled in — they pause awaiting `M108`.
7. **Pin 17 freed for Serial2:** J endstop moved from pin 17 (TX2) to pin 23. Serial2 (pins 16/17) now connects to the ODrive S1 for spincoater control. Pin 16 = TX2 → ODrive RX, Pin 17 = RX2 → ODrive TX.
8. **Axis name mapping:** G-code uses A/B for the I/J axes (set via AXIS4_NAME/AXIS5_NAME). Marlin restricts these names to A,B,C,U,V,W — 'I' and 'J' are not valid axis names. This affects ALL G-code commands: M201, M203, G28, G1, etc. must use A/B, not I/J.
9. **Z endstop EMI history:** Pin 18 (Mega TX1) suffered severe false triggers from stepper EMI during homing. Noise threshold, 100nF cap on signal→GND, and external pullup resistor were insufficient. Moved to pin 40 (plain GPIO, no alternate function) using `Z_STOP_PIN` in pins file (not `Z_MIN_PIN`) because `pins_postprocess.h` can override `Z_MIN_PIN`. The `Z_STOP_PIN` approach lets postprocess derive `Z_MIN_PIN` automatically. Hardware: 100nF ceramic cap from pin 40 to GND recommended. Pin 18 is now free.
10. **M400 before servos in G-code programs:** M280 (servo) executes immediately when parsed, not when the motion planner finishes preceding G1 moves. Always place `M400` before `M280` in G-code sequences to drain the planner queue first. G4 (dwell) alone is NOT a reliable substitute. When using `M280 Px S<angle> T<ms>`, the ramp itself takes T ms plus a 250ms settle, so `M400` is still needed before the `M280` but a `G4` after it may not be necessary since the ramp is inherently blocking.
11. **AVR Serial.println() sends `\r\n`, ODrive expects bare `\n`:** On AVR (Mega 2560), `Serial.println()` appends `\r\n` (0x0D 0x0A). The ODrive S1 ASCII protocol expects only `\n` as the command terminator — the stray `\r` makes commands fail with "unknown command." All ODrive UART writes in spincoater.cpp use `print()` + `write('\n')` instead of `println()`. The Nano RP2040 (mbed/ARM) `println()` sends only `\n`, which is why the standalone spincoater firmware worked without this issue.
12. **Stock M42.cpp calls analogWrite on AVR, even for S0/S1:** The stock implementation calls `extDigitalWrite(pin, pin_status)` and then unconditionally falls through to `hal.set_pwm_duty(pin, pin_status)`. On AVR that maps to `analogWrite()`, which attaches the pin to its hardware timer compare unit — so `M42 P11 S1` ends up configuring Timer1 OC1A at 1/255 duty, fighting Marlin's stepper ISR (Timer1) continuously. Symptom: relay fires once, then M42 "stops working" until the Mega resets via DTR. The STM32 path already had a `pin_status <= 1 && !PWM_PIN(pin)` guard; we extended it to all architectures as `if (pin_status <= 1) return;` so digital-only writes always take the pure `digitalWrite` path. When choosing pins for `M42` relay triggers, prefer pads with no hardware timer compare unit at all (pin 42 = PL7 is clean; pin 4 = OC0B is only safe because of this patch).
13. **Relay module polarity — original vs current:** The original Bestep JQC3F-03VDC-C modules were active-LOW (`M42 Pxx S0` = ON, `M42 Pxx S1` = OFF). The opto LED cathode tied to the IN pin, so GND energized the coil; boot-time floating inputs were pulled HIGH by the module's internal pullup (safe de-energized state). **The current relay modules are active-HIGH** (`M42 Pxx S1` = energize, `M42 Pxx S0` = de-energize). The HTML UI now uses explicit ON/OFF button pairs that send hardcoded S values (ON = `S1`), which match the current active-HIGH modules. When writing production G-code, always comment the intent (e.g. `M42 P4 S1 ; UV_ON`) because the S-value meaning depends on which relay module is installed. The firmware's own relay off-drive (issue #131) does not go through S-values: it takes the level from `UV_LAMP_OFF_LEVEL` / `SOLENOID_VALVE_OFF_LEVEL` in `Configuration_adv.h`, so a module swap must change those too.
14. **`Servo::move()` vs `Servo::write()` in interpolation loops:** `move()` calls `attach + safe_delay(SERVO_DELAY) + detach` per invocation. With `SERVO_DELAY=2000`, that would be 2 seconds per step — unusable for smooth ramps. For tight interpolation loops, use `write()` with a manual `attach(0)` before the loop and `write(final_angle) + safe_delay(250) + detach` after. The M280 T parameter (timed servo ramp) uses this approach. Default lid move time in the HTML UIs is 800ms.
15. **UV lamp lid interlock (`UV_LID_INTERLOCK`) — DISABLED 2026-09-17 (`//#define` in `Configuration_adv.h`): no lid switch is installed, so the fail-safe refused every `M42 P4 S1` with `echo:UV inhibited: lid open (interlock)` and the lamp never energized (looked like a dead relay on the DMM). Re-enable only once the pin-39 microswitch is wired and actuated by the lid at its 115° closed angle; the feature code and the UIs' handling of the `UV inhibited` / `UV cut` lines stay in place.** When enabled: firmware refuses to energize the UV lamp (`M42 P4 S1`) unless the lid-closed switch on **pin 39** reads closed, and cuts UV if the lid opens while it is on. Enforced in the patched `M42.cpp` (so a raw `M42` can't bypass it) plus an `idle()` auto-off — both in `src/feature/uv_interlock.*`. Lid switch: NO microswitch, COM→GND, NO→pin 39, internal pullup, positioned so a *closed* lid actuates it (pin LOW = closed). Fail-safe: a broken/unplugged switch floats HIGH → reads "open" → UV inhibited. **This is defense-in-depth, not the primary safeguard — a HARDWARE interlock (switch in series with the UV relay coil / lamp supply) is the real safety layer.** Config/pins in `Configuration_adv.h`: the lid switch is inside the `UV_LID_INTERLOCK` block, while `UV_LAMP_PIN` and the UV polarity come from the relay block outside it (the interlock derives `UV_LAMP_ON_LEVEL` and `UV_LAMP_ON_VALUE` from `UV_LAMP_OFF_LEVEL`). Source registered in `ini/features.ini`. Independently of the interlock, the firmware turns the UV relay off at boot, on M112 and on a motor-power loss (issue #131).
16. **Motor-power (E-stop) sense (`MOTOR_POWER_SENSE`):** For the layered E-stop (a second contactor drops the motor 24V bus while logic + Pi stay live), the firmware reads the motor-contactor aux contact on **pin 43**. On loss it drives the UV lamp and valve relays to their OFF level (`RmrRelays::allOff()`, issue #131, so neither relights when the contactor is reset), does `planner.quick_stop()` + `queue.clear()` + `set_all_unhomed()`, and then **refuses `G0/G1` moves until re-homed** (`G28` clears the lock); it prints `MOTOR POWER LOST` / `Motor power restored`. **Spin coater (#132, `docs/adr/0026` D1):** the ODrive sits behind the motor contactor, so a loss power-cycles it, and its encoder frame restarts unreferenced. With `SPINCOATER` the loss then calls `Spincoater::invalidateFrame()`, which clears `_frameValid` and `_ready` and bumps a loss counter. So `M751` is refused until an `M752` completes, the next M750/M751/M752 prints `STATE:BOOTING` and re-probes the link (since #45 `boot()` writes no datum, so this re-datums nothing), and an index search that was running when the loss came is voided. If the frame was referenced it prints `echo:SPIN WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG` after the `MOTOR POWER LOST` line. It keeps the datum (`_homePos`, `_datumSet`) until #132's bench step 1 shows whether the index's fraction of a turn survives an ODrive power cycle. It runs inside `idle()`, which the blocking M750 and M752 loops call, so it does no ODrive I/O and calls no `idle()` or `safe_delay()`: a running `M750` or `M752` still ends through its own bounded exits. **Boot-safe:** the watcher only arms after it first sees motor power present, so an unwired pin 43 never false-faults on boot. The same rule means an unwired pin 43 never drops the relays or invalidates the spin coater's frame either: both need the aux contact wired. `motor_power::task()` runs only from `idle()`, and `safe_delay()` does not call `idle()`, so the whole loss reaction (relays included) waits out a handler blocked in `safe_delay()`: a servo move holds it up to `SERVO_DELAY` (2 s), an `M280 ... T` ramp up to the ramp time + 250 ms. `M112` is not affected (it runs from the RX path). Aux wiring: the contact is closed when the motor contactor is energized (motors powered) → pin 43 to GND (internal pullup), so powered = LOW. Code in `src/feature/motor_power.*`, move-gate in `G0_G1.cpp`, clear in `G28.cpp`, idle task in `MarlinCore.cpp`. The Pi bridge (`rmr_bridge.py`) separately latches the status tower red on the `MOTOR POWER LOST` serial line.
17. **UI token matching: name new firmware tokens so no existing token is a prefix or substring of them.** Both UIs now dispatch the spincoater verdict by message class: `ERR:` lines go through an `errMap` and always set the error phase (the Touch UI also toasts), and `OK:` lines are checked separately (`RMR_Controller.html` ~`:1882-1903`, `RMR_Touch.html` ~`:1773-1790`). `STATE:` tokens go through `stateMap` by **longest matching key** (`state.startsWith(k)`, sorted by length), and an unmapped state is shown as `State: <token>` (`Controller` ~`:1826-1870`, `Touch` ~`:1730-1760`). That closed the three false positives this gotcha used to describe (`ERR: CYCLE_COMPLETE_NO_HOME` shown green, `ERR: HOME_SET_FAILED` read as success, `STATE:HOME_SETTLE` declaring the datum set), which came from `includes()` matching in insertion order with a `break` on the first hit (#84's commit, merged with #106; issue #47). Since 2026-10-20 (issue #47) `WARN:` lines never touch the phase: they go to a warning row under the phase bar (`spinWarnTrack()`; the Touch UI also toasts each one), which holds the WARNs of the command whose verdict is on screen and is cleared by the next command's first line. The terminal markers that close a command are matched with a trailing `\b`, so `HOME_SET` cannot claim `HOME_SETTLE` there either. `OK: ABORTED` has its own warn phase, "Aborted by operator", which replaces the "Motor stopped" that `STATE:STOPPED` shows just before it. Never judge a cycle by the phase indicator alone; read it with the warning row and the `ERR:` lines.
18. **Datum rules — an existing datum is never silently moved.** `_homePos` (`spincoater.cpp:46`) is only a meaningful reference when `_datumSet` (`:54`) is true. It becomes true only through `doSetHome()` (`:881-882`): by M751, or by `M750 H1`'s fallback when the cycle's index search completed and found no datum (`M750.cpp`). `boot()` never writes it since #45 (`docs/adr/0026`). `doSetHome()` is refused until an index search has referenced the encoder frame (`_frameValid`, `:64`): before that, the AMT102 frame is anchored to wherever the rotor sat at ODrive power-up and the position is an arbitrary shaft angle. So after every reset the order is `M752`, then `M751`. A **failed** index home never overwrites an existing operator datum — that was the original VanVersion behavior and it destroyed layer-to-layer registration on the most common failure path (issue #41). A datum is never captured from a moving axis: `doSetHome()` (`:865`) refuses above `|vel| > 0.05` rev/s (~3 RPM). Every datum-writing read goes through `feedbackStable()` (two consistent reads), never a single `feedback()`.
19. **The spincoater datum is RAM-only and does not survive a reset.** `_homePos`/`_datumSet` are plain file-scope statics; `settings.cpp` contains no spincoater state (grep-verified: zero hits). Every board reset — including the DTR reset a browser triggers on connect, and the reset that is the only way to recover from M112 — loses the operator's zero. The next M750/M751/M752 re-runs `boot()`, which since #45 only brings the link up and leaves the datum unset (`docs/adr/0026`). Run `M752` (which ends `OK: FRAME_REFERENCED`), then `M751`, after every reconnect if layer registration matters. Tracked as issue #54.
20. **The datum is normalized into the current encoder frame before every return-to-datum move.** The index search corrects only the fractional turn (see **Bench findings**), so `doIndexHome()` drops whole turns from `_homePos` (`_homePos -= roundf(_homePos - pos)`, printed as `DATA: DatumNormalised turns=`). The angle is unchanged, the settle is always a sub-turn move, and this is not the re-datuming that #41 removed (`docs/adr/0002`). It replaced the old latching >1-turn guard, which refused every post-spin home on a healthy machine (#55). With no valid datum there is nothing to settle to: since #45 the settle is skipped with `WARN: Frame referenced, no datum; settle skipped, run M751 to set the zero`, and `M752` ends `OK: FRAME_REFERENCED` (`docs/adr/0026` D2).
21. **EMERGENCY_PARSER side effects.** (a) `kill()` drives the UV lamp and valve relays off (`RmrRelays::allOff()`, `MarlinCore.cpp:914`, issue #131), then calls `Spincoater::safeStop()` (`:916`) and `Spincoater::emergencyStop()` (`:922`), all **before** `minkill()`'s `cli()` (`:950`). (b) IDLE means **disarm/freewheel, not brake** — chosen deliberately: no confirmed brake resistor, and regen from a high-RPM chuck could overvolt the DC bus (`spincoater.h:150-151`, issue #40). Coast-down time from full speed has never been measured — **UNVERIFIED**. (c) `emergencyStop()` must never call `idle()`/`safe_delay()` — `kill()` is reached from `idle()`, so it would recurse. (d) Every short ODrive reply-wait (`readRaw` 500 ms `:296`, `feedback` 200 ms `:331`) polls `emergency_parser.killed_by_M112` and bails, so **after M112 every ODrive read fails**: `readRaw()` returns `""` and `getState()` returns `ODRIVE_STATE_UNDEFINED`. That is intentional — it unwinds the blocking M750 so the caller's next `idle()` can dispatch the kill. (e) `M0`/`M1` are compiled in as a side effect (`HAS_RESUME_CONTINUE`, `Conditionals_adv.h:882-884`) and, with no display on this machine, **pause until an `M108` arrives** where they previously returned "Unknown command" — a real regression risk for existing production G-code, **not yet bench-checked**.
22. **ODrive ASCII writes are unacknowledged — a lost write is invisible.** The protocol returns nothing for `w`, `v`, `t` or `sc`; there is no checksum and no ack. The firmware compensates by *verifying the effect* rather than the write: `forceIdle()` re-issues `w axis0.requested_state 1` each poll round until `getState()` confirms IDLE (`spincoater.cpp:489-500`), `emergencyStop()` sends IDLE **twice** (`:120-127`), M750's ramp-down re-issues `setVelocity(0)` every 1000 ms (`M750.cpp:326-329`), and the index-search request is re-sent if the axis is still IDLE after 500 ms (`:591-601`). When adding any new ODrive command, assume the write may be dropped and poll for the resulting state — never assume "I sent it, so it happened."
23. **`clearErrors()` (`sc`) destroys the evidence.** It wipes `active_errors` and `disarm_reason`, so `reportFault()` must always run first (`spincoater.h:114-117`). `doIndexHome()` does this and credits the snapshot time back to its own transition window (`extraWindow`, `spincoater.cpp:624,641`) so fault reporting cannot itself cause the timeout it is reporting on. Issue #43.
24. **A corrupted ODrive reply is now a failed read, not a zero.** `String::toFloat()/toInt()` silently return 0 for garbage, and the old `f 0` gate was merely "contains a space" — one bad byte produced a plausible `pos=0/vel=0`. At the stack tip: `readRaw()` returns `""` on a timeout mid-line (a truncated reply is a failed read, never a truncated value, `:306`); `feedback()` returns false unless both tokens are strictly numeric (`:338-349`); `getState()` returns `ODRIVE_STATE_UNDEFINED` rather than laundering garbage into a state (`:402-409`); `getProcedureResult()` returns **-1 for unreadable, which callers must treat as UNVERIFIED, not as failure** (`:434`) so an older ODrive firmware lacking the property cannot brick a working machine; `parseStrictInt()` range-checks before narrowing because `int` is 16-bit on AVR and a corrupted all-digit reply could otherwise wrap into `procedure_result == 0` (SUCCESS) (`:79-93`). Operator-visible effect: occasional *missing* telemetry lines where you previously got wrong ones, and hard refusals where you previously got a silently wrong datum. Issue #44.
25. **`ok` does not mean the spincoater command succeeded.** Every M750/M751/M752 failure path returns from the handler normally, so Marlin emits a bare `ok` regardless of outcome. Since #48 (2026-10-20) both UIs' Program Runners advance only on their own line's `ok` (see the Program Runner bullet), and since #180 every Process Sequencer step does too, but that `ok` still says nothing about success, so a production program or a sequencer Run All will run every subsequent layer after a `CYCLE_COMPLETE_NO_HOME`, `INDEX_HOME_FAILED` or `HOME_SET_FAILED` without pausing. Judge success only by the terminal marker (see the serial-protocol table below). No firmware token gates the runner on it.
26. **M752 and `M750 ... H1` physically rotate the chuck.** After the index search, `doIndexHome()` switches to POSITION/TRAP_TRAJ with `vel_limit 0.25` turns/s (~15 RPM) and commands `t 0 <_homePos>` (`spincoater.cpp:726-778`) — the chuck turns for up to 8 s. **Owner rule (2026-10-21, issue #191, `docs/adr/0017`): homing and index searches (`M752`, `M750 H1`'s search, the settle after it; `boot()` runs none since #45) may run with the lid open, so the operator can check the chuck alignment, but the lid must be closed before the spin coater spins above about 120 RPM.** Both UIs enforce it for the Spin Coater block and Start Spin (see the Spin Coater block bullet); since #192 `M750` refuses too, for every sender (console, Program Runner, Pronterface, buttons): a target `S` above 120 RPM (the default 5000 when `S` is omitted) is refused with `echo:SPIN ERR: SPIN_LID_OPEN -- ...` and no terminal marker, before any `boot()` or ODrive traffic, unless servo 1 was last commanded to 110 deg (`LID_CLOSED_MIN_ANGLE`) or past it. The threshold is on the target; the chuck holds `S + 10`, so `S120` passes and holds about 130 RPM. The gate reads `servo[1].read()`, the angle last written to the lid servo: it is a commanded-state check, not a lid sensor, the same limit as the UIs' `lidTrackTx`. After a reset it reads 93 deg (the `Servo` constructor's 1500 us), so a lid closed by hand before the reset still refuses until a close command is sent. With `DEACTIVATE_SERVOS_AFTER_MOVE` the lid servo is limp 2 s after each move, so a lid pushed open by hand still reads closed and the spin goes ahead; only the pin-39 switch (gotcha 15) closes that gap. `M752` and `H1`'s index search are not gated. Whether the ODrive's index search itself stays below 120 RPM is an open bench question, since `ODRIVE_CONFIG.md` does not record its speed; the settle is capped at 15 RPM. Do not run M752 with anything resting on the chuck. On every exit path the control mode is restored to VELOCITY/VEL_RAMP via `idleAndRestoreVelocityMode()`.
27. **The spincoater panel's "Stop" button sends M112.** `RMR_Controller.html:1085` and `RMR_Touch.html:1005` are both `onclick="emergencyStop()"` → `sendCmd('M112')`. Pressing it kills the whole firmware, freewheels the chuck, requires a board reset, and destroys the datum (gotcha #19). The soft stop is the Process Sequencer's **Stop**, which sends `M410`: the firmware sets `Spincoater::abortRequested`, a running `M750` stops the rotor cooperatively and prints `STATE:STOPPED` + `OK: ABORTED`, and the board stays alive. That path has never run on hardware.
28. **Sequencer homing gate marker (`M118 RMR:HOMED_ALL`):** the browser UIs decide "all axes homed" themselves; since #290 they ask the firmware (`M756`, below) and keep the inference that follows as the instant update and as the fallback for older firmware. A manual bare `G28` from any UI is followed by `M118 RMR:HOMED_ALL`; Marlin runs the M118 only after the blocking G28, so the echoed `RMR:HOMED_ALL` line means "full home finished" and unlocks Syringe / UV / Stamp in every connected client. The sequencer's own Homing block awaits the `G28` ok and then sends the same marker. A full home means X Y Z A B since #284 (ADR-0023): a bare `G28`, or a `G28` naming those five (`isFullHomeCmd`). C has its own three-valued state, `seqCHome` (#284): `homed` on the `ok` of a `G28` that names C, from any source (`okLedgerOk`); `no` only on firmware evidence that K is unhomed (the `start` banner, a Web Serial connect, `echo:MOTOR POWER LOST`, the kill() line, `Move refused: C not homed`); `unknown` on page load, a bridge connect, an `M112` and the physical E-stop event. `M18`/`M84`, `M999`, a disconnect, the re-home refusal and a keep-out refusal leave it alone, since none of them unhomes K in the firmware. Only `no` blocks the Syringe block's dispense, purge, prime and plunger jog; `unknown` lets the firmware decide, because a wrong `homed` costs a refused move while a wrong `no` would force a `G28 C`, which retracts the plunger mid-device. Anything that can invalidate position (M112/M18/M84, `start`, `MOTOR POWER LOST`, `Move refused: re-home`, physical E-stop, connect/disconnect, and M999 on firmware without `M756`) re-locks; a keep-out refusal (gotcha 30) does not, since it unhomes nothing. **Firmware report (#290, `RMR_HOME_REPORT`):** `M756` prints `echo:RMR_HOMEBITS: homed=XYZABC trusted=XYZABC idle=XY----`, one character per axis in the order X Y Z A B C, `-` for a clear bit (`M756.cpp`). `homed` is `axis_was_homed()`: set by homing, cleared only by `set_all_unhomed()` (a reset, a motor-power loss). `trusted` is `axis_is_trusted()`: cleared as well when the axis's driver is disabled, by `M18`/`M84` and by the idle release. `idle` lists the axes the build releases by itself after `DEFAULT_STEPPER_TIMEOUT_SEC` (120 s) with no move planned: X and Y today (`DISABLE_IDLE_X`/`Y`), none with `KEEPOUT_GATE`. Each page sets the full-home flag from X Y Z A B **homed, and trusted unless the axis is in `idle`**: `M18`/`M84` untrust every axis and lock, while the idle release, which falls in every UV cure longer than 120 s, does not, so a report asked for by an unrelated event (a second page joining, a `G28 C` at a syringe swap) cannot fail a running sequence that the inference lets go on. The gap: after `M18 X` or `M18 Y` alone the report unlocks again. With `KEEPOUT_GATE` (`idle=------`) the rule is the gate's own, homed and trusted (`keepout.cpp`); the flag also enables the UIs' keep-out mirror (gotcha 30). The page sets `seqCHome` from C's **homed** bit alone, the bit the firmware's C refusal reads (`G0_G1.cpp`), so the report gives `homed` or `no`, never `unknown`. So `M18` and the idle release leave C homed, as in the firmware. The page sends `M756` on a bridge connect (once the greeting says the port is open; a page reload is a bridge connect), on the firmware's `start` (handled after the ledger clears), and on the `ok` of any `G28`, `M18` or `M84` from any sender; never on a Web Serial connect, where the board is resetting. Every page applies every report it sees. A page that joins the bridge while another sender's command runs starts with an empty ledger (the Program Runner bullet), so its greeting `M756` takes that command's `ok` and its own `ok` lands one entry early until the ledger drains, as the auto-report poll's `M114` already did. A report written before a `G28`, `M18` or `M84` that is still owed its `ok` is stale and ignored (`homeReportRx`); that command's own report follows. With the report, `M999` no longer clears the full-home flag, since the firmware keeps its homing through it; no query follows `M999`, because its `Resend:` is followed by two `ok`s that the ledger cannot attribute, and an `M756` sent there would lose its own `ok` to a later command. Firmware without `M756` answers `echo:Unknown command: "M756"`: the page sets `homeReport` to `no`, sends no more queries until the next connect or `start`, and keeps the inferred rules above. `ui/tests/home-report.test.mjs` covers the parsing and these rules.
29. **Run Log module is shared code — edit the Controller's copy only.** The block between `<!-- RMR-RUNLOG:BEGIN/END -->` must be byte-identical in both pages (`python tools/sync_runlog.py` copies Controller → Touch; `--check` is a test). The tool writes the block in the target page's own line-ending convention and both `--check` and the test ignore CRLF/LF differences, so a Windows checkout (`core.autocrlf=true`: CRLF working copies over LF blobs) syncs and tests cleanly. The module never sends G-code and its hooks are wrapped in try/catch, but a hold is implemented as `await rlHoldPoint()` **between** sequencer commands in `seqRunAll` / `seqRunBlock` — never move that call inside a block runner, and never add a page-level `let`/`const` named `rmrLog`. A new Process Sequencer input must be added to the module's `SEQ_IDS` list (and to the presets' `sequencer` snapshots if it defines the process), or presets will silently stop carrying it. Spin statistics are trusted only inside the `spin.start` → `spin.done` window: reading `#spinValMean` after the fact would resurrect the previous layer's number on a `Samples=0` measure.
30. **Keep-out gate (`KEEPOUT_GATE`, ADR-0023, #285): compiled in, DISABLED.** `G0_G1.cpp` calls `keepout::refuses()` right after `get_destination_from_command()`: a G0/G1 that changes X, Y, Z or B is refused when the straight segment from the current position to the soft-endstop-clamped destination enters a keep-out zone, an open box in (X, Y, w = Z - kB * B), native coordinates. It prints `echo:Move refused: keep-out <zone>`, `... <zone> (start inside)` or `... not homed (G28)` (X, Y, Z or B never homed, or untrusted since `M18`/`M84`, owner 2026-12-02; and the move is not a single Z or B move toward 0), restores the line's feedrate, queues nothing, and still answers `ok` (gotcha 25). The zones are generated: `tools/build_head_interface.py` writes them, through `tools/keepout_table.py`, to `src/feature/keepout_zones.h` (one set per `RMR_HEAD`, Gripper-A today), to the RMR-KEEPOUT block of both UIs and to `ui/tests/keepout-vectors.json`; never edit those by hand. The define stays commented until the table is regenerated from the measured machine (`docs/head/INTERFACE.md` section 12): with today's placeholders Gripper-A's filter picks and press pose lie inside zones, so an enabled gate would refuse the process that runs today, and an enabled build prints a `#warning` while the table lists unmeasured inputs. Enabling it undefines `DISABLE_IDLE_X`/`Y` (so nothing but `M18`/`M84` untrusts an axis), and `keepout.cpp` refuses to build with `ARC_SUPPORT` on (off since 2026-12-02, owner: G2/G3 would bypass the gate and now answer `echo:Unknown command`, which halts no runner, so a program with an arc skips it) or with `NO_WORKSPACE_OFFSETS` (G92 would move the native frame). Once enabled there is no runtime off switch; `M211` does not touch it. Both UIs mirror it: `sendCmd()` runs `keepoutCheck()` on every write, and each page's `KEEPOUT` object (`enabled`, `head`, `limits`) must match `KEEPOUT_GATE`, `RMR_HEAD` and the soft endstops (`ui/tests/keepout.test.mjs`). The mirror refuses only where it knows the position: a model of X, Y, Z, B and G90/G91 that takes the page's own writes as they are sent (so an unawaited jog burst is checked in order), other senders' through the bridge echo, and resets from each `M114`; gotcha 28's full-home flag set; no `G92` shift on an axis since it homed, no `M206` since the reset, soft endstops on, upper-case lines. Everywhere else the move goes out and the firmware decides. The firmware's line and the page's own refusal are both logged as errors with a toast, fail a running sequencer step (`seqFault`) and halt the Program Runner before the refused line's `ok`, and leave the full-home flag and the C state alone. Only the page that sent the refused move does that (owner, 2026-12-02): the refused move is the oldest entry in the `ok` ledger when the line arrives (`refusedIsOwn()`), and on the Pi bridge each entry is tagged from its echo as this page's or another sender's (`wsOwnPending`). Every other page logs the line, shows a warn toast and keeps running; on Web Serial the page is the only sender. The C refusal (gotcha 1) is handled the same way, except that every page sets `seqCHome` to `no`. The C-not-homed refusal is checked first, before the destination is read. `python tools/keepout_host_test.py` runs the vectors through `keepout_core.h` with a host compiler.

### Bench findings

Moved here from the August and September handoffs (issue #129) so they are not re-derived. **[bench]** = observed on this machine, **[source]** = read from code.

- **The index reference is modulo one turn.** The index search corrects the fractional position within a revolution and leaves the turn count accumulating, so the encoder *is* index-referenced, which answers #46 (closed 2026-10-11); the turn count is what moves. Two searches several hand-turns apart landed at 0.38 and 10.3757 turns. Details and the ODrive settings in `ODRIVE_CONFIG.md`. **[bench, 2026-08-13]**
- **`pos_estimate` is a continuous multi-turn float** (`circular: False`) and never returns to zero; it reached 1281 turns in one afternoon at about 217 turns per cycle. A Mega DTR reset leaves it alone because it lives in the ODrive; powering the ODrive zeroes it. **[bench]** The float step grows with magnitude: at 32 768 turns it is 0.0039 turns (1.41°), larger than the 0.003-turn settle tolerance, so above that the settle passes only on a bit-identical match and otherwise times out on a healthy machine (#80). At ~833 turns per run of the archived `fullcode.gcode` (`archive/e-axis-programs/`) that is about 39 runs per ODrive power cycle; powering the ODrive down between sessions resets it. **[source]**
- **The ODrive does not index-search on power-up**, so the frame is undefined after every ODrive power cycle until something crosses the index; `index_offset_valid: True` means it knows where the index is, not where the rotor is (`ODRIVE_CONFIG.md`). The configuration lives only in the ODrive's NVM: run `odrivetool backup-config` before touching ODrive firmware. **[bench]**
- **A floating thermistor input disarmed index searches** intermittently (`THERMISTOR_DISCONNECTED`, `procedure_result = 3`); the D5312s has no thermistor, and the input was disabled on 2026-08-13 (`ODRIVE_CONFIG.md`). If `procedure_result = 3` returns, check that setting first. **[bench]**
- **Read `axis0.pos_estimate`,** not `axis0.pos_vel_mapper.pos_estimate`. A bad property path answers `invalid property` and an unknown command answers `unknown command`, so a wrong path never looks like a dead link. If *every* command answers `unknown command`, the page is connected to the ODrive's port instead of the Mega's. **[bench]**
- **A cold ODrive emits garbage.** `M753` straight after power-up returned binary and stale bytes; wait about 30 s and retry before concluding anything. **[bench]**
- **A Mega reset loses the datum,** so an `M752` right after a reset cannot exercise the datum normalization of gotcha 20: it ends `OK: FRAME_REFERENCED` with no settle. Until #45 `boot()` re-datumed to wherever its own search and settle left the rotor, with the same effect. To test the normalization, set the datum, accumulate turns, and do not reset in between. **[source]**
- **`M750`'s `D` is the hold time and excludes the ramps,** and `M750 S<rpm>` holds `rpm + 10` for the whole measure phase (the overshoot that makes the 98 % ramp-up threshold reachable). The first statistics block read `MeanRPM=1009.88` for `S1000` and the first clean `H1` cycle read 1010.02: within 0.12 RPM of the commanded 1010, so the loop is tracking, not 1 % off. **[bench, 2026-08-19]** **[source]**
- **The settle tolerance is 1.08°** (0.003 turns); a reported `HomeSettleErr` is bounded by it, not by the machine. **[source]**
- **`idle()` does not read serial commands.** During a blocking handler (`M750`, `G28`, `G4 S50`) nothing is consumed from the port; bytes pile up in the 128-byte RX ring and the overflow is dropped silently (`SERIAL_STATS_DROPPED_RX` is off). Anything sent during a blocking command is answered in a burst when it returns, and past about 128 bytes it was never received. This is the root of #48. **[source]**
- **After an incremental build, `M115` and the boot banner show the previous build's timestamp,** because `__DATE__`/`__TIME__` sit in translation units PlatformIO did not recompile. A correctly flashed board then reads like a failed upload. avrdude's post-write verify is the honest check; a clean rebuild refreshes the strings. **[bench, 2026-08-19]**
- **A new source file must be registered in `ini/features.ini`** under its feature's `build_src_filter`, or the build fails at link time with `undefined reference`. The AVR toolchain also fails on paths over 260 characters (`common-dependencies.h: No such file`), so build from a short path. **[source]** **[build]**
- **Pulling the USB cable mid-spin does not stop the chuck.** `M750` has no host-presence check, so on run-sheet Step 6.4 the cycle ran to the end and homed (#81). The cable went back in only after the cycle had finished, so the reset path was not tested on the bench. In source, a reconnect toggles DTR, the Mega resets, and `startupSafetyDisarm()` in `setup()` requests IDLE; #81's text says startup leaves the ODrive alone, which misses that call (it came with #51, the firmware that was on the board). Until #81 is resolved, the master power switch within reach is the stated mitigation. **[bench, 2026-08-19]** **[source]**
- **Any threshold on a position delta is a speed limit.** The first `feedbackStable()` used a flat 0.01-turn window, which at the measured ~4 ms round trip is a ~150 RPM ceiling and would have failed `M752` on a healthy, freewheeling chuck; the shipped window scales with the measured velocity. Compute the implied speed before picking such a number. **[bench]** **[source]**
- **`direction: rtl` on a vertical `<input type=range>` flips which end is the minimum.** #107 removed it from the Touch syringe slider so both UIs put B = 0 (nozzle up) at the top. **[source]**

### Before committing a firmware fix

Review before commit caught a self-inflicted regression in #56, #57 and #58, three of the four spincoater fix PRs (#51's review found stale docs instead). Each was a change that was correct in isolation and harmful in context. Ask:

1. What was silently succeeding that will now loudly fail, and who handles that failure?
2. Does a threshold I introduced imply a physical limit (speed, time, distance) I have not calculated?
3. Does this make any doc, comment, PR body or UI string elsewhere in the repo false?
4. Would a mechanically healthy machine, under a plausible non-fault condition, now be reported as broken?

## G-Code Reference for This Machine

### Homing & Positioning
```gcode
G28              # home X Y Z A B (Z → lid open → Y → J → X → I); does NOT home the syringe (ADR-0023)
G28 X Y Z A B    # the same five axes, named
G28 X Y          # home gantry XY only
G28 Z            # home Z only
G28 A            # home Filter Feed only (homes to MAX end)
G28 B            # home Syringe Height only
G28 C            # home Syringe only (K axis) — to fully-open (C0); syringe swap only, retracts the plunger
                 #   Until C is homed, any G0/G1 with a C word is refused: Move refused: C not homed (G28 C)
G1 X_ Y_ F_     # move gantry (F in mm/min: F3000 = 50mm/s)
G1 Z_ F_         # move Z
```

### Aux Motors (I/J/K linear axes)
```gcode
G1 A_ F_         # move Filter Feed
G1 C_ F_         # move Syringe (K axis) — +C = push/dispense, homed at C0 = fully open
G1 B_ F_         # move Syringe Height
# NOTE: syringe is now an absolute homed axis — do NOT use G92 C0. For a relative
#       "dispense N mm" nudge, use:  G91 / G1 C<N> F300 / G90
```

### Servos
```gcode
M280 P0 S_       # gripper servo (angle 0-180, soft limits 90-170 in HTML)
M280 P1 S_       # lid servo (angle 0-180)
M280 P1 S30 T800 # lid servo open over 800ms (timed linear interpolation)
```
T parameter: optional ramp time in milliseconds. When T>0, the servo interpolates linearly from its current angle to the target over T ms plus a 250ms settle. When T=0 or omitted, falls through to normal `move()` with full SERVO_DELAY. Available on all servos (POLARGRAPH gate removed).

### Relays (UV lamp + solenoid valve — current modules ACTIVE-HIGH)
```gcode
M42 P4  S1       # UV lamp ON       (pin 4,  active-high)
M42 P4  S0       # UV lamp OFF
M42 P42 S1       # solenoid valve OPEN  (pin 42, active-high)
M42 P42 S0       # solenoid valve CLOSED
```
Current modules are active-HIGH: S1 = energize, S0 = de-energize. Requires `DIRECT_PIN_CONTROL` (enabled in `Configuration_adv.h`). Note: the original Bestep JQC3F-03VDC-C modules were active-LOW (S0 = ON, S1 = OFF) — see gotcha #13 for history.

### Spincoater (ODrive S1 via Serial2)
```gcode
M750 S5000 D30 A5 C1 H1   # spin cycle: 5000 RPM, 30s, 5s ramp-up, 1s ramp-down, home after
M750                       # spin with defaults (S5000 D30 A5 C1 H1)
M751                       # set current position as 0° home datum (can fail — ERR: HOME_SET_FAILED)
M752                       # index search, then MOVES the chuck back to the datum (can fail — ERR: INDEX_HOME_FAILED)
M753                       # UART diagnostic — probes ODrive Serial2 link, reports raw response
```
**A/C are TIMES IN SECONDS, not rates.** `A5 C1` = 5 s ramp-up, 1 s ramp-down; the firmware derives `accel = (rpm/60)/rise_s` internally (`M750.cpp:183-184`). All four numeric params must be > 0 or M750 aborts with `echo:SPIN ERR: All values must be > 0`.

M753 is the only one of the four that neither boots the ODrive nor moves anything — it calls `Spincoater::init()` only (`M753.cpp:24`), so it is the correct first command on a cold bench. See the Spin Coater Subsystem section below for every failure mode and terminal marker.

### Motion Tuning (runtime, no rebuild needed)
```gcode
M201 X500 Y200 Z100 A150 B50 C500   # set max acceleration (mm/s²) — C = Syringe
M203 X400 Y333 Z50 A33 B50 C8       # set max feedrate (mm/s) — C = Syringe
M500             # NOT AVAILABLE — EEPROM_SETTINGS is disabled (Configuration.h:2220).
                 #   settings.cpp:2970 compiles the stub: reports "EEPROM disabled", saves nothing.
M501             # DESTRUCTIVE — does NOT load from EEPROM. settings.h:90 compiles
                 #   load() { reset(); report(); }, which discards all runtime M201/M203/M92
                 #   tuning and reverts to the compiled-in Configuration.h defaults.
M503             # report all active settings (this one works)
```

### Diagnostics
```gcode
M119             # report endstop states (use to verify wiring)
M756             # homed-state report (#290): echo:RMR_HOMEBITS: homed=XYZAB- trusted=XYZAB- idle=XY----
                 #   one char per axis X Y Z A B C, '-' = clear; homed = axis_was_homed(),
                 #   trusted = axis_is_trusted() (cleared by M18/M84 and the X/Y idle release),
                 #   idle = axes this build releases when idle (DISABLE_IDLE_*). Read-only
M503             # report all active firmware settings
M92              # report steps/mm (M92 X57.14 Y57.14 Z320 A320 B320 C1600 to override — C = Syringe)
M999             # recover from "stopped" state (NOT from M112 — after M112, reset/reconnect the board)
```

## Build & Upload

### Toolchain
- PlatformIO in VS Code
- Build target: `mega2560` (set `default_envs = mega2560` in platformio.ini)
- Baud rate: 250000 (Marlin default)

### Build Steps
1. The patched Marlin 2.1.2.7 tree is vendored in `firmware/Marlin-2.1.2.7/`, the PlatformIO project (`platformio.ini`): open that folder in VS Code, or `cd` into it. Nothing is cloned or copied
2. The RMR configuration is `Marlin/Configuration.h` and `Marlin/Configuration_adv.h`. Firmware paths in this file that start with `Marlin/` are relative to `firmware/Marlin-2.1.2.7/`
3. The RMR pin map is `Marlin/src/pins/ramps/pins_RAMPS_14_RMR.h`
4. Its board ID is registered in `Marlin/src/core/boards.h`
5. Its routing is in `Marlin/src/pins/pins.h`
6. Build with PlatformIO (checkmark button or `pio run -e mega2560`), from a short path: the AVR toolchain fails on paths over 260 characters (**Bench findings**)
7. Upload (arrow button or `pio run -e mega2560 -t upload`)

### Serial Interface
Connect via the included `RMR_Controller.html` or `RMR_Touch.html` web UI, Pronterface, or any serial terminal at 250000 baud. Port is typically `/dev/ttyACM0` (Linux) or `COM3` (Windows).

## Web Controller (RMR_Controller.html)

Browser-based unified control interface over Web Serial (Chrome/Edge) or the Pi bridge (any browser; see **Transport** below). Controls both the gantry and spincoater over a single serial connection. Organized into two top-level tabs — **Manual Control** (all the direct jog/servo/relay/spincoater/console panels below) and **Process Sequencer** (block-based recipe runner, see below).

### Manual Control tab — Features
- **XY jog pad** with configurable step sizes (0.1–50 mm) and feed slider (max 24000 mm/min)
- **Z jog** with feed slider (max 3000 mm/min), arrows inverted to match physical reality (up arrow = platform down)
- **Y axis arrows** swapped to match physical motion direction
- **Per-axis auxiliary feed sliders:** A (max 2000), B (max 3000), C (max 480 mm/min)
- **Acceleration tuning panel** (collapsible) — per-axis M201 sliders with Set/Set All/Report (M503). No EEPROM buttons in either UI (#59): values are RAM-only and lost on every reset, including the DTR reset on connect
- **Gripper servo** — slider (90°-170°), Open/Close quick buttons, override textbox (0-180°)
- **Lid servo** — slider (30°-115°; 115° = closed over the relocated spincoater, 30° = open) with Open/Close quick buttons, override textbox (0-180°), T<ms> timed ramp (default 800ms). The Touch page's Lid OPEN/CLOSE buttons and long-press servo sheet use the same 30/115 presets (`servoConfig`); `ui/tests/lid-angle.test.mjs` keeps every lid-close path on the same angle as the UV block
- **Relay controls** — explicit ON/OFF button pairs for solenoid valve (OPEN/SHUT) and UV lamp (ON/OFF), with configurable pin numbers. Each button sends a hardcoded S value. The highlight (`relayMark`) is not a readback, since nothing reports the pins: it marks the last button pressed, and a pair drops to OFF (`relaysOffByFirmware`) on the firmware's own lines for the events on which the #131 firmware turns both relays off by itself without printing anything for it: `start`, `echo:MOTOR POWER LOST` and `Error:Printer halted. kill() called!`. It drops only if that pair's last press went to the firmware's relay pin (4 for UV, 42 for the valve), and a sent `M112` alone changes nothing, because the Pi bridge echoes a command even when its serial write failed (#141, `ui/tests/relay-off-by-firmware.test.mjs`). That is correct only with the #131 firmware on the board; older builds keep both relays energized through `M112` and a motor-power loss. If the firmware answers with `UV inhibited: lid open` or prints `UV cut: lid opened` (the `UV_LID_INTERLOCK` lines), both UIs raise an error toast, log it, and put the UV pair in the OFF state (`uvRefusedRx`), so a refused ON never stays highlighted as if the lamp were lit; `ui/tests/uv-refusal-feedback.test.mjs` covers it.
- **Position readout** with auto-report (1s polling via M114)
- **E-Stop** button (M112) — recovery requires a board reset (disconnect/reconnect USB). There is deliberately no Reset (M999) button (#133): `M999` cannot recover from `M112` (gotcha #6). Type `M999` in the console for the softer "stopped" state
- **Raw G-code** input with command history
- **Spincoater panel** (collapsible, starts open) — M750/M751/M752 controls:
  - Parameter inputs: RPM, Duration, Rise Time, Sink Time, Encoder homing toggle
  - Start Spin (above 120 RPM it first sends `M400` and the lid close, and sends the `M750` only on the lid move's own `ok`; it never reopens the lid, which is the operator's job once the chuck has stopped; #191) / **Stop (sends M112 — this KILLS the firmware; recovery needs a board reset and the spincoater datum is lost — see gotchas #19 and #27 — the Process Sequencer's Stop is the soft one: it sends `M410`, which a running M750 polls via `Spincoater::abortRequested` and honors by zeroing the rotor, printing `STATE:STOPPED` + `OK: ABORTED`)** / Set Home (M751) / Index Home (M752 — rotates the chuck)
  - Live RPM gauge with progress bar, SVG circular position dial with shortest-path needle rotation
  - Stats cards: mean, std dev, min, max, range, samples, bus voltage, home position
  - Phase indicator with color-coded status dot
  - Parses `echo:SPIN TELEM:`, `echo:SPIN DATA:`, `echo:SPIN STATE:` prefixes plus `OK:`/`ERR:` lines, dispatched by message class (`OK:` handles `CYCLE_COMPLETE` / `INDEX_COMPLETE` / `FRAME_REFERENCED` / `HOME_SET` / `READY` / `ABORTED`; every `ERR:` sets the error phase and is logged as an error). `OK: FRAME_REFERENCED`, M752's marker when no datum exists (#45, ADR-0026), is a warn phase, "Frame referenced, no datum: run M751", and a terminal marker (`SPIN_TERMINAL`). The firmware's lid gate refusal `ERR: SPIN_LID_OPEN` (#192) shows "Spin refused: lid not closed" and logs that the spin was refused before it started, the chuck did not turn and M750 moved nothing, for every sender (Start Spin, a typed `M750`, the Program Runner); it is no terminal marker (#286). `echo:SPIN WARN:` lines, which carry every datum-integrity message, go to a warning row under the phase bar and never change the phase; the Touch UI also toasts them, and the Run Log journals them while logging is on (gotcha #17, issue #47). `echo:SPIN DIAG:` (M753) is console-log only.
- **Program Runner** — textarea for G-code programs, Load .gcode button, Run/Pause/Stop controls, line counter, Wait-for-ok checkbox. Sends lines sequentially; with Wait-for-ok, the next line goes out only on the `ok` of the line before it (#48, 2026-10-20, both pages):
  - **`ok` ledger** (`okLedger`): every command still owed an `ok`, oldest first, whoever sent it. Marlin answers in arrival order, so each `ok` goes to the oldest entry, and only a program line's own entry advances the run. On Web Serial `sendCmd()` adds the entry just before the write. On the Pi bridge entries come from the bridge's TX echo, which `rmr_bridge.py` queues under its serial lock before the write, so other clients' commands and multi-line button commands count too; this page's sends are matched to their echoes in order (`wsOwnPending`). If another source sends the exact text of a program line in the same instant, the two can swap tags.
  - **Which lines earn an `ok`** (from source): every queued line, unknown commands included, and `M108` / `M410`, which still reach the queue under `EMERGENCY_PARSER`. A line that is empty once its `;` comment is stripped is dropped unanswered (`queue.cpp`), and `M112` gets no entry.
  - **Cleared, with a running program halted and a sequencer step in flight failed (#180):** on connect and disconnect, E-STOP or any `M112` sent, the firmware's `start`, `Error:Printer halted. kill() called!`, `echo:MOTOR POWER LOST` (it clears its queue unanswered) and `Resend:` (`M999` flushes the RX ring) lines, the bridge reporting the port closed or a write dropped, and more than 64 unanswered (`OK_LEDGER_MAX`).
  - **Auto-report** is suspended for a run and restored at its end, and the poll sends `M114` only while nothing is unanswered, so it no longer piles up in the RX ring behind a blocking command. **Pause** lets the current line finish; **Resume** (the Pause button, or Run) sends the next line only once that line's `ok` has come.
  - **Limits:** a command whose bytes the Mega's RX ring dropped is never answered, so the run then stalls at a visible line instead of firing early, and the auto-report poll stays silent; Disconnect / Connect clears it (on Web Serial that also resets the board). A page that joins the bridge while another client's command runs starts with an empty ledger. The Touch page's homing indicator also clears on its G28's own `ok`. The Process Sequencer uses the same ledger since #180 (its Engine bullet below).
- **Keyboard shortcuts:** Arrow keys = XY, PgUp/PgDn = Z, Esc = E-Stop (disabled when textarea focused)

### Process Sequencer tab
A recipe-style runner that breaks the workflow into five collapsible `<details>` blocks, each with its own settings, a bottom-row **Run** button (runs that block alone), and an **Enabled** checkbox (governs inclusion in Run All only — per-block Run always works, subject to the homing gate below). The toolbar has **Run All** (executes enabled blocks top-to-bottom), **Stop** (soft-aborts the JS command chain and sends `M410`; use E-Stop for a hardware halt), a **Repeat + cycles** control (0 cycles = loop until Stop), and a **homed / not homed** chip. A live status line shows the current cycle/block.

- **Homing gate:** Syringe, UV and Stamp are **locked until the machine has done a full home** (a bare `G28`, which homes X Y Z A B and not the syringe, or a `G28` naming those five). **The Syringe block's dispense, purge, prime and plunger jog also check C** (#284, ADR-0023): while `seqCHome` is `no` (gotcha 28 has its three states and what sets each) they refuse with nothing sent, the block's badge reads "🔒 home C", and Run All refuses to start with the Syringe block enabled; `unknown` does not block. The chip shows C as ✓, 🔒 or ?. No sequencer block homes C: send `G28 C` from the console at a syringe swap. The firmware's `Move refused: C not homed (G28 C)` is logged as an error with an error toast, fails a running sequence (`seqFault`) and halts the Program Runner before the refused line's `ok` on the page that sent the refused move (the others warn, gotcha 30), sets `seqCHome` to `no` on every page and leaves the full-home flag set. Homing and Spin Coater are never gated. Locked blocks show a "🔒 home first" badge, their Run (and jog helper) buttons are disabled, and a banner with a **Home all axes** button sits under the toolbar. Run All refuses to start when a gated block is enabled unless the machine is homed or the run begins with the Homing block set to "All axes". The flag is browser-side: it is set when the sequencer's own `G28` gets its `ok`, or when the firmware prints back `RMR:HOMED_ALL` — the UI appends `M118 RMR:HOMED_ALL` to every *manual* bare `G28` (Home All buttons, console), and Marlin executes the M118 only after the G28 finishes, so every client on the Pi bridge unlocks together (the example `home_all` physical button sends the same two lines). It is cleared on connect/disconnect, `M112`, `M999` (only on firmware without `M756`), `M18`/`M84`, a firmware restart (`start` banner), a physical E-stop event, and the firmware's `MOTOR POWER LOST` and `Move refused: re-home` lines. Since #290 the firmware's `M756` report then sets both flags to the board's own bits (gotcha 28): after a page reload on the bridge, after the `ok` of every `G28`, `M18` and `M84`, and after a `start`. A partial home (`G28 X Z`) does not unlock by itself; the report after its `ok` does, if the firmware then has X Y Z A B all homed and trusted. There is deliberately no "mark as homed" override.
- **Fault handling:** a `MOTOR POWER LOST` / `Move refused: re-home` / `Move refused: keep-out` (gotcha 30, which also halts the Program Runner and, unlike the re-home line, keeps the full-home flag; it and the C refusal fault only the page that sent the refused move) / `UV inhibited: lid open` / `UV cut: lid opened` / `Error:` line from the firmware fails the running sequence immediately (`seqFault`) instead of sitting out the 90 s ok-timeout, and so does a cleared `ok` ledger while a step is in flight (#180). Since #182 a board reset or a lost link fails the run even with no step in flight, during a UV cure, a dwell or a Run Log hold: the firmware's `start`, the bridge reporting the port closed or a write failed or dropped, a disconnect, `Resend:` and a ledger overflow (the `runFault` argument of `okLedgerLost`). `seqSleep` wakes on the fault within 100 ms and a Run Log hold within 500 ms (`RunLogAbort`). With no run going none of these faults anything, and a connect never does. The fault names its cause and claims no relay state the UI cannot know: after a `start` it says the #131 firmware turns the relays off at boot, and after a lost link that a lamp or valve the run switched on may still be on, since a lamp-off may not reach the board then. A step in flight gets the cause followed by "the `ok` of the step in flight is lost". The UV block's `finally` still turns the lamp off and closes the argon solenoid where the link allows, and the Run Log records the cure as cut short (`uv.off` with `aborted`).

- **Engine:** async command chain built on a wait-for-`ok` promise (`seqCmd`/`seqAwaitOk`/`seqOnOk`). One command in flight at a time; blocking G-code (`G28`, `M750`, `M280` with SERVO_DELAY) naturally serializes because Marlin withholds `ok` until done. **Each step waits for its own `ok`** (#180, both pages): `seqCmd` arms the wait, then sends the command with that wait as its `okLedger` entry's `onOk` (`sendCmd(cmd, { tracked: true, onOk })`), as the Program Runner does since #48. An `ok` earned by anything else goes to its own entry and never advances the sequence: an earlier console command, another bridge client, a physical button, the auto-report poll, a stopped run's last step, or one of the sequencer's own fire-and-forget sends (Stop's `M410`, `syrRelative`'s recovery `G90`, and the lamp-off / argon-close `M42`s in the UV block's `finally`), which still wait for nothing. Earlier unanswered commands are answered first, so a step's wait, and its timeout (90 s, 240 s for `G28`, computed for `M750`), covers them too; `seqBegin` logs how many there are. When the ledger is cleared (`okLedgerLost`, the list under the Program Runner bullet), a step in flight fails the run at once (`seqOkLost` → `seqFault`, "the `ok` of the step in flight is lost") instead of at its timeout; with no step in flight (a cure, a dwell, a Run Log hold) the run carries on, unless the board reset or the link is gone (#182, see **Fault handling** above). Browser-side timed waits (`seqSleep`) are used for UV cure and stamp dwells, and are abortable. Auto-report (M114) is paused during a run and restored when it ends, but only while connected and with no poll already running (#188); a connect also restores it while the Auto box is still ticked, except mid-run. `M400` is emitted before servo commands / dwells that depend on physical move completion (`ok` on a `G1` only means "queued", not "arrived").
- **Homing block:** "All axes" → `G28` (240 s ok-timeout — a full home of X Y Z A B takes a while) then `M118 RMR:HOMED_ALL`; otherwise ticked axes → `G28 X Z …` (does not unlock the gate). Optional "Spincoater index" (`homeSpin`; only the Controller has it) runs `M752` afterwards, through the same step as the UV block's (`seqIndexHome()`, #187): it waits for its own `ok` within the shared `SPIN_INDEX_TIMEOUT_MS` bound (150 s; it was 40 s until #187, below the ~130 s worst case of the first `M752` after a reset before #45; #45 dropped the boot index search and settle, about 50 s of it, and #80's coast wait and re-zero add about 16 s back, about 95 s) and passes on `OK: INDEX_COMPLETE` or `OK: FRAME_REFERENCED`, so `ERR: INDEX_HOME_FAILED`, a failed ODrive boot or no marker at all fails the run. `OK: FRAME_REFERENCED` is what the first `M752` after every connect prints since #45 (ADR-0026: the frame is referenced, no datum exists, the settle is skipped); the step passes on it with a console line and a warn toast saying that no datum is set, so chuck angles are not registered until `M751` (#286). Without that, the box, ticked by default, would fail every first Run All after a connect, which is why #286 merges before #45. The index search runs with the lid open, by design: every `G28`, partial or bare, opens the lid to 30° (`G28.cpp`: before any axis, or right after Z when it homes Z, #364), the block does not close it, and the open lid lets the operator see whether the chuck is aligned (owner's decision, #187). The console says so before the `M752`.
- **Syringe block** (identical in `RMR_Controller.html` and `RMR_Touch.html`): vertical sliders set Syringe-Height (B, 0–295 mm, 0 = up/home, Lower/Raise) and the plunger (C, 0–125 mm, 0 = fully open, absolute jog); the dispense/pullback amounts (mL, via a hand-measured mm-per-mL calibration) are sent as **relative C moves** — never `G92` on the homed C axis, so the soft endstops keep applying. **The Dispense and Purge sequences move the gantry to mid-X (`G1 X385`) before B lowers, so the syringe descends clear of the end fixtures.** Run does the full cycle: `G90` → `G1 B<height>` → `M400` → `G91` → `G1 C<mm>` (+C = dispense) → `M400` → optional `G1 C-<pullback mm>` → `M400` → `G90` → `G1 B0` → `M400`. The old `G92 E0` / `G1 E<mm>` form is silently ignored by the firmware (gotcha #1). **Retuned 2026-09-14 for the 150 mL catheter-tip syringe** (`DISPENSE_150ML.md`): the cycle is now `M114` (fresh plunger position for the stroke guard, see **Guards**) → `G90` → `G1 B<height>` → `M400` → `G91` → `G1 C<dose mm> F<dose feed>` → `M400` → **dwell** (browser-side, default 2 s — stored pressure bleeds off *before* the retract) → `G1 C-<retract mm> F<retract feed>` → `M400` → `G90` → `G1 B0` → `M400`. New fields: dwell, retract feed, barrel ID (→ **Calibrate from ID**: mm per mL = 4000/(π·ID²)), barrel stroke, max dose, max retract (a sanity cap on the pullback, default **2 mm** since 2026-09-17 — the original 0.05 mm "air ingestion" rule left the tip dripping between doses; 0 = no cap), purge volume/feed, idle limit, purge-on-run. **Guards** (`syrGuard`) refuse a dose: retract > max retract and dose > max dose with nothing sent; the stroke check (stroke > 0) then sends `M114` through `seqCmd` (its `ok` consumed) and compares the firmware's **fresh** C position + dose against the stroke — the readout alone was stale (auto-report is off by default and paused during a run, so repeated primes were checked against the `C0.00` printed by the last `G28`, with only the firmware's silent clamp at `K_MAX_POS` = 125 mm, 5 mm past the barrel, behind it) — and it refuses outright if the reply carries no C field. **Lid guard (#191, `docs/adr/0017`):** dispense, purge (Run All's purge-on-run too) and the Lower helper refuse with nothing sent, ahead of the stroke check's `M114`, while the lid was last commanded closed (`syrLidBlock`: above the larger of `uvLidOpen` and 30 deg, or at `uvLidClose` and past it), and say to open it with the Lid button once the chuck has stopped; an unknown lid state does not block, prime never moves B and is not refused, and the block never moves the lid itself. Every relative-mode section (`G91` … `G90`) runs inside `syrRelative()`, whose `finally` fires a fire-and-forget `G90` when a Stop, `seqFault` or the ok-timeout ends the run mid-section, so the next console or Program Runner `G1` is not silently relative (both 2026-09-15). **Purge** (`runSyringePurge`, button or before the first dose of a Run All when ticked) pushes the purge volume into a waste cup with the same dwell / retract. A dose after more than the idle limit only warns (`syrIdleCheck`, journaled by the Run Log). Feeds accept decimals (`fmtFeed`); the firmware never steps C slower than 120 steps/s (`MINIMAL_STEP_RATE`) = 4.5 mm/min, so a 1 mm/min retract runs at ~4.5 mm/min. There is no lateral shear or wiper: the syringe is fixed over the chuck (only B and C move). The fast B "snap lift" after the retract (`G1 B-4 F3000`) was removed on 2026-09-17 — it did nothing for the strand on the bench — so the raise to B0 at the positioning feed is the only lift. **The page defaults are the 150 mL syringe** (0.7958 mm/mL from the 40 mm barrel, 5 mL at 15.9 mm/min, 0.0227 mL retract at 1 mm/min, 120 mm stroke, 4.18 mm max dose, 2 mm max retract). **Initial purge +** (`runSyringePrime`, increment `syrPrimeVol`, default 0.5 mL) pushes the plunger by the increment at the purge feed with the tip where it is — no dwell / retract, stroke guard only — for priming a fresh barrel. All five sequencer cards are `open` by default.
- **Spin Coater block:** RPM / spin time / rise / sink → `M750 S… D… A… C… H…` (live preview shown); named **presets** saved to `localStorage` (`rmr.spinPresets`) with Save/Load/Delete. **Lid (#191, `docs/adr/0017`):** above `SPIN_LID_RPM` (120; an `M750` with no number after `S` counts as the 5000 RPM default) the block sends `M400` and `M280 P1 S<uvLidClose> T<ms>` before the `M750`, and reopens to `uvLidOpen` only after its own `M750` printed `OK: CYCLE_COMPLETE` or `ERR: CYCLE_COMPLETE_NO_HOME` (`spinLidRx`). `M750.cpp` prints either only after its ramp-down has read `|RPM| <= 6`, as its last line; `STATE:STOPPED` is no proof, since the `M410` abort path prints it right after `setVelocity(0)`. On every other ending (a Stop, a fault, a timeout, no marker, `OK: ABORTED`, `RAMP_TIMEOUT`, `RAMP_STALL`, `MEASURE_LINK_LOST`, `DECEL_LINK_LOST`, `DECEL_STALL`, a failed boot) the lid stays closed and the console says why, and the block fails, so a Run All stops there and the UV block cannot reopen the lid after its cure. At or below 120 RPM the block is unchanged and still passes on the bare `ok` (gotcha 25). **Firmware lid gate (#192, #286):** an `M750` that prints `ERR: SPIN_LID_OPEN` (`spinLidVerdict` `'lid refused'`, checked before the lid test, so at any RPM) fails the block with a message that the firmware refused the spin before it started: the chuck did not turn, the lid stays where it is and is not reopened, and when the block closed it below `LID_CLOSED_MIN_DEG` the message names the angle and says to set the UV block's lid closed angle to 110 deg or more. `LID_CLOSED_MIN_DEG` (110) is named once per page and must equal `LID_CLOSED_MIN_ANGLE` in `M750.cpp`, which `ui/tests/spin-lid-gate-frame.test.mjs` reads. Before closing the lid above 120 RPM, the block and Start Spin log an error when `uvLidClose` is below it, since the firmware would refuse the spin. Each page tracks the last lid angle commanded on the port from any path (`lidTrackTx`: its own writes on Web Serial, the bridge's TX echo otherwise; every `G28` but `G28 O` sets 30 deg, from `G28.cpp`), and a connect, a disconnect or the firmware's `start` makes it unknown.
- **UV block:** cure time + relay pin → optional lid close (`M280 P1`), `M42 P<pin> S1`, browser-timed cure, `M42 P<pin> S0` (fired even on abort/fault), optional lid reopen. **The block's `finally` turns a relay off once its ON was sent, not once the ON was answered** (#186): `uvMayBeOn` / `arMayBeOpen` are set before the `M42 ... S1` goes out, so a Stop, a fault or the step timeout that lands between the write and its `ok` (a few ms on Web Serial, a network round trip on the Pi bridge, the whole 90 s when the `ok` never comes) still gets its `S0`, and so does a lamp-on the lid interlock refused. An `S0` to a relay that never turned on is harmless. They clear only on the OFF's own `ok`, so a Stop between the OFF's write and its `ok` sends it again. The Run Log's `uv.on` still comes from the lamp-on's own `ok` (`uvIsOn`), and the `finally` records `uv.off` with `aborted` only after a `uv.on`: the module's `uv.off` handler applies to the open layer, so one without a `uv.on` would rewrite that layer's last finished cure or journal "UV off without a recorded UV on". The UV block's lamp-on and argon-open are the only relay ONs the sequencer sends; the manual relay buttons and the Program Runner send theirs without this rule. **Argon purge (optional):** with the checkbox on, the argon solenoid (`M42 P<argon pin>`, default 42) opens **lead** seconds before UV-on and closes **lag** seconds after UV-off; both may be negative (open after UV-on / close before UV-off). All four events run on one clock (UV-on = 0) sorted chronologically, the timeline is previewed live in the block, and an argon window that would close before it opens is rejected before anything is sent. The lid (if managed) closes before the first event and reopens after the last. **Lid closed angle** (`uvLidClose`) is also the angle the Spin Coater block and Start Spin close the lid to, so a value below 110 deg (`LID_CLOSED_MIN_DEG`) shows a warning under the field (`uvLidCloseCheck()`, run on input, at page load and after a preset apply), because the firmware's lid gate would refuse every spin above 120 RPM (#286). **Spincoater index (optional, `uvSpinHome`; only the Controller has the checkbox):** `M752` runs **after** the last UV / argon event (lamp off, argon closed) and before the lid reopens, so the lid is still closed while it turns the chuck (gotcha #26). It is a step that waits for its own `ok`, with a 150 s timeout: the worst case summed from the bounded waits in `spincoater.cpp`, a first-use `boot()` after a reset included, is about 80 s since #45 and about 95 s once #80 adds its coast wait and re-zero (about 130 s before #45). The block passes on `OK: INDEX_COMPLETE` or `OK: FRAME_REFERENCED` (the latter with the no-datum warning, see the Homing block); `ERR: INDEX_HOME_FAILED`, a failed ODrive boot or no marker at all fails it and leaves the lid closed. Until #183 the `M752` went out fire-and-forget at UV-on, and since `M752` holds Marlin's serial input until it returns (`M410` does not interrupt it), the lamp-off, the argon-close and a Stop's lamp-off all waited behind it. A Stop or fault during the cure now skips the `M752`; a Stop during the `M752` leaves the lid closed while the index search runs to its end on the machine. The progress **canvas** shows the whole step (argon / UV / argon segments) with the UV-elapsed readout and a phase label; **click/tap the bar** to cycle its style — classic bar → wave → hungry snake (easter egg, saved as `rmr.uvSkin`, static under `prefers-reduced-motion`).
- **Stamp block:** full pick→transit→press→dispose cycle (defaults from `DemoProgram.gcode`, exposed under "Advanced positions & feeds"). Tunables: stack height (relative A advance per cycle), grab→move delay, press hold time, and press force (final Z press depth — deeper = more force). Feeder side selectable Left / Right / Alternating (alternating flips each cycle; "next pick" indicator shows which side is next). The feeder is the I axis (letter A) and homes to MAX, so the advance is a relative `G1 A-<stack>` — an `A+` is clamped at the max soft endstop and never moves; it is sent once per pick, or once per L+R pair when alternating, because one shared carriage lifts both stacks (`stampAltPick`). The gripper opens only after an `M400` with the arm over the pick (gotcha #10). `stampGuard` refuses the run before anything is sent unless the post-press lift Z is above (numerically less than) both the approach Z and the press Z — `numv()` ignores the input's `max`, so a typo such as 175 for 75 would otherwise drive the filter deeper at the fast feed. Both UIs also carry a **Filter feeder jog** in the Stamp block (`feederJog`): Advance sends a relative `G1 A-<mm>` (stack rises toward the gripper), Retract `G1 A<mm>`; locked until homed and refused while a sequence runs — for registering the stack height by hand before a run (Controller since PR #105, Touch since #118). Both UIs are identical here (`ui/tests/stamp-block.test.mjs`).

### Run Log tab (DEA per-layer manufacturing log) — added 2026-09-14
A per-device log that mirrors the operator's *MLDEA Reference Sheet* (`Z:\Anatol Gogoj\Alex White CuttleBot Fins\MLDEA Reference Sheet.xlsx`): one row per dielectric layer (dispense → spin → cure) and one row per electrode (P/N, filter pressed), plus hold/break and note rows. The Controller has a **Run Log** top-level tab, the Touch UI a **Log** tab, and both show a one-line progress strip in the sequencer toolbar (device · layer n / target · next step · last spin · last cure · elapsed · ETA · Hold / Break).

- **Code:** one shared module between `<!-- RMR-RUNLOG:BEGIN -->` / `<!-- RMR-RUNLOG:END -->` at the end of each page (a `<style>` + `<script>` defining `rmrLog`). **The Controller's copy is canonical**; `python tools/sync_runlog.py` copies it into the Touch page and `--check` (run by `ui/tests/runlog-sync.test.mjs`) fails on drift. Page-specific glue lives outside the markers: the tab button/page, `#rlRoot`, `#rlStrip`, `window.rmrLogHost` (status/log/toast/isRunning/abortReason/switchTab/settings), the shims `rlEvent` / `rlRx` / `rlHoldPoint` (inert without the module — e.g. in the tests) and the hooks below.
- **Auto-fill hooks (both UIs):** `runSyringeBlock` → `dispense` at the `M400` after the `G1 C` push; `runSpinBlock` → `spin.start` before `M750`, `spin.done` in a `finally`; `runUvBlock` → `uv.on` / `uv.off` (also from the `finally` that turns the lamp off on abort, flagged `aborted`); `runStampBlock` → `stamp.pick` / `stamp.press` at the `M400` after the slow press; `seqRunAll` → `run.begin`/`cycle.begin`/`block.begin`/`block.end`/`cycle.end`/`run.end`/`run.fail`; `seqRunBlock` → `block.*`; `seqStop` → `seq.stop`; `seqFault` → `seq.fault`; `emergencyStop` → `estop`; `processLine` → `rlRx(line)` right after `homedTrackRx`.
- **Spin numbers:** `rmrLog.rx()` captures `echo:SPIN DATA: MeanRPM / StdDevRPM / Samples / MinRPM / MaxRPM / Vbus / HomeSettleErr` **only inside the window between `spin.start` and `spin.done`** (or the `OK: CYCLE_COMPLETE` / `ERR: CYCLE_COMPLETE_NO_HOME` / `OK: ABORTED` marker). A `Samples=0` measure leaves the RPM cell blank with a "no samples" result — never the previous layer's number from the spin card. A spin started outside the sequencer (Spin tab, console) is captured opportunistically into the open layer when `STATE:RAMP_UP` arrives. A spin the firmware refuses before it starts (`ERR: SPIN_LID_OPEN`, #192) closes the window at once and records nothing: the layer row goes back to what it was before `spin.start` (no spin time, result or RPM numbers, no `re-spun` flag), a layer row that the spin itself opened is removed again, the Spin Coater block's `block.fail` / `run.fail` for the refusal flag no layer as a fault (`refusedSpin`), and the journal says why (#286).
- **Layer rules:** one Run All cycle = one layer; a dispense or spin after a cured layer opens the next layer; the electrode row (created by the Stamp block or the **Filter pressed** button — all pressing is by hand today) closes the layer. Polarity: odd layer → P, even → N (device setting "electrode after layer 1"); optional "feeder side sets the polarity" (L = P or N) with a `polarity mismatch` flag when it disagrees with the rule. Nominal height = layer × thickness.
- **Pause:** **Hold** / **Break** request a pause at a selectable point — end of layer (default), after the next UV cure, or after the current block; `seqRunAll` / `seqRunBlock` call `rlHoldPoint()` **between** commands and the sequencer simply waits (nothing is sent to the Mega). Every screen shows the banner; **Resume** continues; Stop / E-STOP / a fault end the hold and abort the run (`RunLogAbort`). A hold requested while idle starts at once (lunch break). **Log on/off** mutes recording without stopping the machine; re-arming adds a note with the number of dispenses missed.
- **Editing:** any cell (Edit lock defaults locked on Touch, unlocked in the Controller); the recorded value is kept under the ✎ mark with a revert button; auto-fill never overwrites an edited cell. Rows can be added by hand (layer / electrode / hold / note) and deleted. Re-runs of a block update the open row and are journaled (collapsible Journal under the table) without adding rows.
- **Presets set up the whole process:** a device preset carries the device specs *and* a snapshot of every Process Sequencer input (`sequencer`, keyed by element id — the same ids in both pages). New device → choose a preset → Apply → Create writes every sequencer field (Homing / Syringe / Spin / UV / Stamp values, feeder side, which blocks are enabled) and saves them into the device; the device card's **Set up sequencer** re-applies them any time (a device without a snapshot maps RPM / hold / cure / dispense from its specs) and **Capture sequencer** saves the current set-up into the device; **Save as preset** always captures the current sequencer. Two built-in presets: `CN9018 7.5% HDDA` (current syringe) and `CN9018 7.5% HDDA · 150 mL syringe` (`DISPENSE_150ML.md`). The page's `rmrLogHost.seqRefresh()` re-runs every derived display after an apply.
- **Persistence:** `localStorage` keys `rmr.runlog.index` (device list + active id), `rmr.runlog.dev.<id>` (the device JSON: `kind:'rmr-runlog'`), `rmr.runlog.prefs`, `rmr.runlog.presets` (device presets; the built-in **CN9018 7.5% HDDA** preset seeds 70 ± 10 µm, 31 layers, 1000 RPM, 50 s, 480 s cure, hand-press note). Survives restarts and power cycles on the same browser profile. **Pick save folder…** (File System Access API, Chrome/Edge; the handle is kept in IndexedDB and asks for permission again after a restart) mirrors `<id>.json` / `.csv` / `.xlsx` into a folder on every change. Export… downloads the same three; Import… reads a JSON.
- **XLSX** is built in the page with no library (stored ZIP + minimal OOXML, `fullCalcOnLoad`): sheet `Template` reproduces the reference sheet — `B2:F2` headers, layers top-down with the P/N rows between them, `Nominal Height` as the same `=E(n+1)+$I$3` formulas, Specs at `H2:J7` (+ device/operator/started rows below) — with `G = Time of Filter` and the measured columns from `L` rightward; sheets `Log` (flat, every field) and `Journal`.
- **Never sends G-code**; every entry point is wrapped in try/catch; the Touch `readLoop` now isolates each line in try/catch (a throwing hook used to kill the reader); the Touch `seqCmd` / `seqAwaitOk` gained the Controller's timeouts (90 s default, 240 s for `G28`, computed for `M750`).
- Design notes and the owner's decisions: `ui/RUN_LOG_PLAN.md`. Tests: `ui/tests/runlog.test.mjs`, `ui/tests/runlog-sync.test.mjs` (Node 18+, or VS Code's bundled Electron on Windows; see `ui/tests/README.md`).

### Touch UI Layout
The Touch GUI variant (`RMR_Touch.html`) organizes controls into tabs — Jog, **Recipe**, **Log**, Spin, Console, Program, Advanced (`tabNames` is index-coupled to the buttons: insert new tabs in both places):
- **Jog tab:** XY pad, Z controls, auxiliary axis controls. Single Home All (G28) button in XY center; per-axis home buttons removed from this tab.
- **Recipe tab:** the Process Sequencer (same block set/engine/IDs as `RMR_Controller.html`, touch-sized) — Homing / Syringe / Spin Coater / UV / Stamp blocks with per-block Run, Enabled checkboxes, Run All, and Repeat.
- **Log tab:** the Run Log (see the Controller section above — identical shared module, Edit locked by default for gloved hands).
- **Advanced tab** (formerly "Config"): color **Theme** selector (first section), individual axis homing (Home XY, Home Z, Home A, Home B), acceleration tuning, servo override (M280) with raw angle inputs for Gripper (P0) and Lid (P1) that bypass slider limits and T ramp.
- **Connect/Disconnect** button in always-visible header ribbon (not inside a drawer).
- Same swappable Web Serial / Pi-bridge transport as the controller (see below).

### Transport: Web Serial or Pi bridge
Both `RMR_Controller.html` and `RMR_Touch.html` support two transports behind one UI, auto-selected by how the page is loaded:
- **Web Serial** (default when opened as a `file://` on a dev laptop) — the browser opens the USB port directly. Requires Chrome/Edge.
- **WebSocket bridge** (default when served over `http(s)://`, i.e. from the Pi panel) — a Raspberry Pi backend (`pi-panel/rmr_bridge.py`) owns the serial port and the browser is just a display, so **any browser works** (Firefox, `cog`). Override with `?transport=serial|ws` or `?ws=ws://host:port`.
- In bridge mode the page auto-connects and auto-reconnects; the baud selector is hidden (the bridge sets baud). TX is logged from the bridge's echo so multiple clients (panel + phone/laptop on the LAN) and physical-button presses stay mirrored across every console. `sendCmd()`/`processLine()` are transport-agnostic — only connect/disconnect and the send path branch on transport.

### Themes & accessibility
Both UIs draw every color from CSS custom properties (`--bg`, `--surface`, `--text`, `--green`, `--on-green`, `--danger`, `--control`, `--focus`, …) — nothing is hard-coded outside the theme blocks at the top of each `<style>`. A theme is one `html[data-theme="…"]` token block; the accents come from **Paul Tol's colorblind-safe schemes** (Bright / Light / Muted / High-contrast, plus PRGn for the light purple), with surfaces neutral and a few text shades darkened/lightened so every text role passes WCAG 2.1 AA on every surface it is drawn on:
- `auto` — follows the OS: `prefers-contrast: more` → `tol-hc`, else `prefers-color-scheme` light → `tol-light`, dark → the file's default (Controller `midnight`, Touch `tol-dark`).
- `midnight` — the original Controller look (dim text, red and accent nudged slightly to pass AA).
- `tol-dark` — Tol Bright controls (#4477AA) + Tol Light accents on dark surfaces (Touch default).
- `tol-light` — Tol Bright / Muted / High-contrast accents on light surfaces.
- `tol-hc` — Tol High-contrast palette, black on white, 2 px outlines, AAA text where possible.

The choice is saved as `localStorage.rmr.theme` (shared by both UIs in the same browser) and applied to `<html data-theme>` by a tiny script in `<head>` before first paint. `tools/contrast_check.py` parses the token blocks straight out of the HTML and checks 43 role/surface pairs per theme (4.5:1 text, 3:1 UI) — run it after editing any color; it exits non-zero on a failure. Other a11y measures: a two-tone `:focus-visible` ring (`--focus` + `--focus-halo`) visible on any background, `--border-strong` (≥3:1) on inputs/buttons, `prefers-reduced-motion` disables the pulse/transitions and the progress-bar animation, `color-scheme` per theme for native controls, `aria-pressed` on the relay ON/OFF and console-filter toggles, `aria-label`s for icon-only jog/home buttons, and the UV progress wrapper is a `role="progressbar"` with text readouts. Known trade-off: the Touch page keeps `user-scalable=no` (kiosk pinch-zoom prevention), which WCAG 1.4.4 discourages.

## Integrated Touch Panel (Raspberry Pi)
A Pi + generic 10″ HDMI/USB-touch screen builds the web UI into the machine (see `pi-panel/README.md`). The Pi runs `rmr_bridge.py` (serial↔WebSocket + optional static file server), the ODrive stays Mega-mediated (its USB is only for `odrivetool` tuning), and the browser connects over WebSocket — no Chromium requirement. `rmr_bridge.py` holds the port open (Mega DTR-resets once at bridge start, not per UI connect), auto-reconnects serial on USB drop, broadcasts serial RX to all clients, and echoes every TX. Optional Pi-GPIO I/O is configured in `pi-panel/rmr_io.json` (`--io`, copy from `rmr_io.example.json`), all off by default:
- **Physical buttons** (gloves/dirty hands) → G-code, same write path as the UI. A `cmd` may contain several lines (`\n`); the example `home_all` button sends `G28` + `M118 RMR:HOMED_ALL` so the browser UIs' sequencer homing gate unlocks from the button too.
- **Operator panel Start / Stop** (issue #218): a button may carry an `action`. S7 (red, GPIO 25, `cmd` `M410`, `action` `stop`): every page is told after the `M410`'s TX echo and before its bytes are written, and stops its sequencer run (`seqStop(true)`, no second `M410`; the UV block's `finally` still turns the lamp off) and its Program Runner. S6 (green, GPIO 16, `action` `start`): `panelButton()` resumes an open Run Log hold or break, else calls `seqRunAll()` when nothing runs, else does nothing. A second Start within 1.5 s is ignored (`PANEL_START_GAP_MS`), so a double tap cannot end a break and start a run. The bridge sends `start` only to the single loopback client (the Pi's own kiosk page) and refuses the press with an `error` line (a toast on every page) when there is none, more than one, or another page reports a run, program or Run Log hold open: pages send `{"_rmr":"state","busy":...}` (`panelStateSync()`), only to a bridge whose greeting lists `caps: ["state"]`, and the bridge never writes a `{` line to Marlin. Both are software (category 2) stops and starts; the E-stop stays the only safety function. Tests: `ui/tests/panel-buttons.test.mjs`, `pi-panel/test_rmr_bridge.py`.
- **Status tower + buzzer** (red/amber/green) driven from state the bridge infers off the serial stream: green = idle/ready, amber = active (command in the last ~1.5 s), red+buzzer = Marlin error / E-stop, red = serial down. `active_high:false` for active-low boards; switch 12/24 V lamps via a transistor/relay, not directly off GPIO.
- **E-stop sense** input (aux contact of the hardware E-stop) → tower red+buzzer + `{"_rmr":"estop"}` to the UI, and optionally sends `M112`.

**Safety:** the GPIO E-stop (button *or* sense) sends/echoes `M112` in software and is a convenience only — fit a separate hardware E-stop that physically cuts stepper/ODrive motor power, and wire its aux contact to the sense input so the panel annunciates it.

### Touch UI file
The touchscreen variant is `RMR_Touch.html` in `ui/`. Its spincoater parsing is **functionally equivalent but not byte-identical** to `RMR_Controller.html` (`Controller` ~`:1826-1925` vs `Touch` ~`:1730-1815`): the same `stateMap` keys with longest-key matching, the same message-class `OK:`/`ERR:` dispatch, the same DATA regex and card mapping, and the same Program Runner ok-advance rule, but reflowed onto fewer lines with different local identifiers (`rpmM`/`degM`/`dataM` vs `rpmMatch`/`degMatch`/`dataMatch`). The Touch UI also toasts every `ERR:` and `WARN:` line, fires `showToast('Spin cycle complete','success')` on `OK: CYCLE_COMPLETE` and a warn toast on `OK: ABORTED`, where the Controller does none of these. **Patch each file separately**: pasting one over the other silently deletes the Touch UI's toasts. Every serial-contract defect in gotchas #17 and #25 applies to both. `RMR_Controller.html` and `RMR_Touch.html` **are** the machine's UI; never start a new one.

> The single authoritative file list is the **File Inventory** near the end of this document. (A second, stale copy used to live here; it was a strict subset and has been removed.)

## Spin Coater Subsystem

> **Note:** the six-PR stack described below, plus #70 (M754) and #76 (measure liveness), was merged into `main` on 2026-09-14 as the consolidation PR #106; the September UI work followed as #107. Line citations in this section were taken at the stack tip and have drifted with every merge since; trust the function names and re-grep the numbers.

### Status: merged 2026-09-14 (PR #106)

Everything in this section was written against branch `fix/44-feedback-numeric-validation`, the tip of the six-PR stack below. That stack is now in `main` (PR #106, 2026-09-14), and the individual PRs were closed on 2026-10-01. The merge changed three things the stack did not have: `measureSpeed()` returns a three-way `MeasureResult`, `kill()` runs `safeStop()` before `emergencyStop()`, and `DispenseCureDemo1.gcode` was deleted.

The PRs were a strict stack of bases, not six independent branches off `main`. The consolidation merged the tip (`fix/69-boot-honest-index-search`, which carried the whole chain), then #76 and #70:

| Order | PR | Commits | What it does |
|---|---|---|---|
| 1 | #38 | `ac20bc5` | Merge VanVersion spincoater updates: settle to saved home datum |
| 2 | #39 | `c7940fe`, `33c8f45` | VanVersion follow-ups: fallback DEG, >1-turn settle guard, UV relay S-value; delete stale `DispenseCureDemo1.gcode` |
| 3 | #51 (issue #40) | `b81c8a1`, `f85257c` | Spincoater e-stop: `EMERGENCY_PARSER` + ODrive IDLE disarm in `kill()` and `setup()`; M112/M999 doc correction |
| 4 | #56 (issues #41, #43) | `092baf8`, `d9dc4f4` | `doIndexHome()` honest failure exits, fault introspection, datum preservation |
| 5 | #57 (issue #42) | `bd3058c` | Bound every blocking wait in the spin cycle; detect a dead link directly |
| 6 | #58 (issue #44) | `757fdad` | Reject corrupted ODrive replies instead of laundering them into zeros |

Aggregate `main..HEAD`: 12 files, +811/−480. Firmware surface is `spincoater.{h,cpp}`, `M750.cpp`, `M751_M752.cpp`, `Configuration_adv.h`, `MarlinCore.cpp`. `M753.cpp` is **unchanged across the whole stack**. The two HTML UIs were touched only for the M112/M999 recovery wording at the time; #84's message-class verdict parsing was cherry-picked into `main` with the consolidation (see the UI table below).

### Overview

The spin coater uses an ODrive S1 motor controller driving a D5312s-330kV motor with an AMT102 encoder. The Mega 2560 running Marlin drives the ODrive S1 directly over Serial2 — there is no second Arduino. `archive/spincoater-nano/` holds the retired Nano RP2040 bring-up firmware and its standalone dashboard; they are historical reference and are not part of the machine.

### Architecture

```
Machine:          Mega (Marlin + M750/M751/M752/M753) ──Serial2──► ODrive S1 ──► Motor
Retired reference: PC (SpincoaterDashboard.html) ──USB──► Nano RP2040 ──Serial1──► ODrive S1 ──► Motor
                   (hardware no longer wired — kept for rationale only)
```

### Hardware

- **Motor:** D5312s-330kV brushless outrunner
- **Controller:** ODrive S1
- **Encoder:** AMT102 (incremental with index pulse)
- **ODrive control mode:** Ramped Velocity Control (vel_ramp_rate for accel/decel)
- **UART baud:** 115200

### Benchtop Test Setup (Nano RP2040 Connect) — RETIRED REFERENCE

> **RETIRED REFERENCE — none of the commands, prefixes or phases in the next four subsections exist in the Marlin firmware.** The machine's spincoater interface is exactly `M750`/`M751`/`M752`/`M753` (`gcode.cpp:972-975`). In particular there is no `STOP` command on this machine — see gotcha #27. For the machine's actual contract see "Marlin/Mega Integration" below.

#### Wiring
- Nano pin 0 (TX1) → ODrive J11 pin 4 (RX / GPIO7)
- Nano pin 1 (RX1) → ODrive J11 pin 3 (TX / GPIO6)
- ODrive J11 ISOVDD → Nano 3.3V
- ODrive J11 ISOGND → Nano GND

#### PlatformIO Config
```ini
[env:nanorp2040connect]
platform = raspberrypi
board = nanorp2040connect
framework = arduino
monitor_speed = 115200
lib_deps =
    https://github.com/odriverobotics/ODriveArduino.git#master
```

The ODriveUART library must be pulled from GitHub — the PlatformIO registry name `odriverobotics/ODriveArduino @ ^0.1.0` does not resolve. The full firmware repo URL (`odriverobotics/ODrive.git`) is the wrong repo (that's the ODrive firmware, not the Arduino library).

#### Upload Method
The Nano RP2040 uses UF2 drag-and-drop: double-tap the reset button, a `RPI-RP2` USB drive appears, drag `firmware.uf2` onto it. PlatformIO's `picotool` upload protocol is unreliable.

### Reference firmware (archive/spincoater-nano/SpincoaterStage/src/main.cpp — v2.6, retired)

#### Serial Protocol (115200 baud, newline-terminated) — Nano only, NOT this machine

| Command | Description |
|---------|-------------|
| `SPIN <rpm> <dur_s> <accel> <decel> <home 0\|1>` | Run a full spin cycle with specified parameters |
| `START` | Run with current default parameters |
| `SET <param> <value>` | Set default: RPM, DUR, ACCEL, DECEL, HOME |
| `STATUS` | Report params + ODrive state + bus voltage + position |
| `STOP` | Emergency velocity zero — works mid-cycle (checked in all blocking loops) |
| `HOME` | Encoder index search — does NOT reset degree datum |
| `SETHOME` | Set current position as 0° datum — dial snaps to 0° |

#### Output Prefixes (Nano)

The Nano prefixes output as `OK:` / `ERR:` / `STATE:` / `DATA:` / `TELEM:` with no envelope. **On this machine every line is wrapped as `echo:SPIN <PREFIX>` and there are two additional prefixes (`WARN:`, `DIAG:`)** — see "Serial Protocol Reference" below, which is the authoritative contract.

#### Telemetry (Nano)

Emitted every 200ms during active phases via the ODrive `f 0` command (returns pos and vel in a single round-trip):
```
TELEM: RPM=<val> POS=<val> DEG=<val>
```
- `RPM` — current motor speed (vel × 60)
- `POS` — raw encoder position in turns
- `DEG` — absolute degrees from last SETHOME datum, normalized to [0, 360)

The Marlin form is identical apart from the `echo:SPIN ` envelope.

#### Spin Cycle Phases (Nano)

The Nano's seven phases were CONNECTING → CALIBRATING → RAMP_UP → MEASURING → RAMP_DOWN → SETTLING → HOMING. **The Marlin phase list is longer and includes five failure states the Nano never had** — see "Spin Cycle Phases (Marlin)" below. Do not use this list to write a UI.

#### Homing vs Set Home (Nano)

On the Nano, `HOME` ran a bare index search and `SETHOME` captured the datum. **The Marlin semantics are materially different — M752 physically moves the chuck back to the saved datum and can fail in nine distinct ways.** See "Datum Model" and "M752" below. Do not carry the Nano's "HOME does not overwrite the datum, full stop" model over; the Marlin rule is conditional on `_datumSet`.

#### Key Implementation Details
- **E-stop works mid-cycle:** `checkStop()` polls USB serial for STOP commands inside every blocking loop (ramp-up, measure, ramp-down, settling, calibration). Previously STOP was ignored until cycle completion.
- **No `sscanf` with `%f`:** The RP2040 mbed platform's C library doesn't link float support for scanf/sscanf. All parsing uses Arduino `String.toFloat()` / `String.toInt()`.
- **No `getParameterAsFloat()`:** The ODriveUART library's getter uses `sscanf` internally — broken on RP2040. All ODrive reads use raw ASCII commands (`r <property>`, `f 0`) with manual String parsing.
- **Serial bus contention avoidance:** `lastTelemRPM` is cached from telemetry reads and used for ramp-up/ramp-down exit conditions, eliminating separate `odrive.getVelocity()` calls that would conflict with telemetry's `f 0` reads on the same UART.
- **ODrive state machine:** Cannot go directly from CLOSED_LOOP_CONTROL to ENCODER_INDEX_SEARCH. `doHome()` explicitly transitions to IDLE first, waits for the transition, then commands the index search.

### Dashboard (SpincoaterDashboard.html — v2.5, retired)

Web Serial dashboard (Chrome/Edge only, 115200 baud). Dark theme matching RMR_Controller.html. Speaks the Nano protocol above, not Marlin's — it cannot drive this machine.

#### Features
- **Connection management** — connect/disconnect with status indicator
- **Parameter inputs** — RPM, Duration, Accel, Decel, Encoder homing toggle
- **Buttons:** Start, Stop, Set Home (yellow — sets 0° datum), Index Home (blue — encoder search, preserves datum), Status
- **Live RPM gauge** — progress bar scaled to target RPM, zeroes on stale (2s no telemetry)
- **SVG circular position dial** — needle rotates to show degrees from home, tick marks at 30° intervals, cardinal labels at 0/90/180/270. Needle dims to gray during high-speed spinning (> 60 RPM) where angular position is aliased. Shortest-path rotation logic prevents wraparound animation glitches (350°→10° doesn't animate 340° backwards).
- **Stats cards** — mean, std dev, min, max, range, samples, bus voltage, home position (displayed in degrees)
- **Serial console** — color-coded log levels, telemetry display toggle (default OFF), auto-scroll toggle
- **Raw command input** — send arbitrary commands to firmware

### Marlin/Mega Integration (IMPLEMENTED — merged 2026-09-14; bench-verified only as far as the August sessions went)

The spincoater is integrated into the Mega/Marlin firmware; the Nano RP2040 is eliminated. `archive/spincoater-nano/SpincoaterStage/INTEGRATION_PLAN.md` holds the original design rationale, but **its parameter semantics are out of date and its M750 `A`/`C` table is wrong** (it documents them as rev/s² rates; they are seconds). Everything below is authoritative; that document is not.

#### Serial Port: Serial2 freed by relocating J endstop
J endstop moved from pin 17 (TX2) to pin 23. Serial2 (pins 16/17) now connects to the ODrive S1 at 115200 baud.

**Wiring: Mega ↔ ODrive S1 J11:**
- Mega pin 16 (TX2) → ODrive J11 pin 4 (RX / GPIO7)
- Mega pin 17 (RX2) → ODrive J11 pin 3 (TX / GPIO6)
- Mega GND → ODrive J11 ISOGND
- Mega 5V → ODrive J11 ISOVDD

> **UNVERIFIED — the docs disagree on J11 logic power.** This section and `INTEGRATION_PLAN.md:36-37` say the Mega feeds `ISOVDD`/`ISOGND`; `PIN_MAP.md:95` says "ODrive provides its own 5V logic supply". J11 is the *isolated* connector, so these are mutually exclusive wirings, and getting it wrong leaves the isolator unpowered — which presents exactly as the dead-link symptom class in issue #46. **Confirm on the bench before rewiring.** No firmware source can settle a wiring question.

#### Custom M-Codes: M750, M751, M752, M753, M754

##### M750 — spin cycle

```gcode
M750 [S<rpm>] [D<seconds>] [A<rise_seconds>] [C<sink_seconds>] [H<0|1>]
```
Blocking spin cycle. Defaults from `Configuration_adv.h:3511-3515`: `S=5000`, `D=30`, `A=5.0`, `C=1.0`, `H=true`.

**A and C are TIMES IN SECONDS, not rates.** `M750.cpp:183-184` derives `accel = (rpm/60)/rise_s` and `decel = (rpm/60)/sink_s` in rev/s² and writes them to `axis0.controller.config.vel_ramp_rate`. Every blocking loop calls `idle()`/`safe_delay()`.

Phase order (`M750.cpp:158-422`): parse+validate → lid gate (#192) → deferred `boot()` (first use, and the first after a motor-power loss, #132) → echo params → `H0` frame warning (#132: `WARN: Frame not referenced; DEG is unreferenced until M752` while the frame is unreferenced; `H1` is not warned) → CONNECTING → Vbus read → CALIBRATING/CLOSED_LOOP → RAMP_UP → MEASURING → RAMP_DOWN → SETTLING → STOPPED → optional index home (H1) → terminal line.

Ramp-up detail: the commanded velocity is `(rpm+10)/60` rev/s (deliberate overshoot, `:234`) and the exit threshold is `rpm × 0.98` (`:235`). The loop condition is a **signed** compare on `lastTelemRPM` (`:246`), so reverse rotation never satisfies it and exits via the hard timeout instead. There is **no telemetry-liveness check in ramp-up** — a link that dies at the start of ramp-up leaves `lastTelemRPM` at 0 and exits as `RAMP_TIMEOUT`, not as a link-lost token. The stall detector is gated on `lastTelemRPM > 100` (`:270`) so it cannot fire on a dead link.

Statistics (success path only, `:149-154`): `Samples`, `MeanRPM`, `StdDevRPM`, `MinRPM`, `MaxRPM`, `Range`. Variance is **population** (`/n`, `:146`), not sample.

**Every way M750 can fail:**

| Exit | Terminal marker | Source | Side effects |
|---|---|---|---|
| Bad params (`rpm/dur/rise/sink <= 0`) | **none** | `:167-170` | none |
| Lid not commanded closed (#192): target `S` above 120 RPM (`SPINCOATER_LID_MAX_OPEN_RPM`; the default 5000 when `S` is omitted) and `servo[1].read()` below 110 deg (`LID_CLOSED_MIN_ANGLE`). Not compiled with fewer than two servos | **none** (`ERR: SPIN_LID_OPEN -- ...`) | `:220-232` | none: returns before `boot()`, ODrive traffic or motion. Commanded state only, not a sensor (gotcha 26) |
| `boot()` failed | **none** | `:175-178` | `_ready` stays false |
| ODrive silent 5 s at CONNECTING | **none** | `:204-207` | none — **no forceIdle** |
| Closed loop refused | **none** | `:223-226` | `forceIdle()` already done inside `ensureClosedLoop()` |
| Ramp-up timeout | `STATE:RAMP_TIMEOUT` | `:251-266` | `setVelocity(0)`; no forceIdle, no wait for stop |
| RPM stall | `STATE:RAMP_STALL` | `:269-278` | `setVelocity(0)`; no forceIdle, no wait for stop |
| Link dead ≥3 s during measure | `STATE:MEASURE_LINK_LOST` | `:97-101`, `:289` | `setVelocity(0)` |
| Zero samples over the whole dwell | *none* (`DATA: Samples=0`) | `:140-143`, `:289` | `setVelocity(0)` |
| Link dead ≥3 s during ramp-down | `STATE:DECEL_LINK_LOST` | `:332-341` | `setVelocity(0)` re-issued; **deliberately does NOT forceIdle** — with the link down neither command reaches the drive, and a standing zero-velocity command is the better thing to leave |
| No RPM progress during ramp-down | `STATE:DECEL_STALL` | `:350-361` | `setVelocity(0)` **and** `forceIdle()` → freewheel |
| H1 and the home did not settle (#45, `docs/adr/0026`) | `ERR: CYCLE_COMPLETE_NO_HOME` | `:460-516` | one of three branches first: the search completed with no datum → `WARN: Index search done, no datum; adopting a first datum at the rotor, ...` and the fallback `doSetHome()` (`WARN: Fallback home set OK` or `ERR: Fallback home failed ...`); it failed with a datum → `WARN: Index homing failed — datum PRESERVED ...`; it failed with no datum → `ERR: Frame not referenced; run M752, then M751`. A motor-power loss after the search makes the home a failure (#132), so no fallback datum is taken in a dead frame; a loss during the fallback's own stable read makes `doSetHome()` refuse (`ERR: Frame not referenced; ...`) and the block print `ERR: Fallback home failed ...` |
| Success | `OK: CYCLE_COMPLETE` | `:518` | — |
| Operator abort — `M410` (Process Sequencer Stop) sets `Spincoater::abortRequested`, polled in ramp-up and in the measure loop (`measureSpeed()` returns `MEASURE_ABORTED`) | `STATE:STOPPED` + `OK: ABORTED` | `M750.cpp` ramp-up loop; `MeasureResult` switch after `measureSpeed()` | `setVelocity(0)`; flag cleared; returns with **no** `CYCLE_COMPLETE`-family token. Added 2026-09-14 — never run on hardware |

**Critical:** on **all eleven abort rows** (every row above `H1 and the home did not settle`) **M750 emits no `CYCLE_COMPLETE`-family token at all** — there is no machine-readable "the cycle ended" signal on those paths. The only emitters are `M750.cpp:516` (`ERR: CYCLE_COMPLETE_NO_HOME`) and `:518` (`OK: CYCLE_COMPLETE`); every earlier failure returns before that block. Marlin still returns a bare `ok` in every case (gotcha #25).

**Known weakness (unfixed):** the Vbus read at `:215-218` prints raw `readRaw("vbus_voltage")` with **no strict parse**. Since `readRaw()` now returns `""` on a dead link, that path prints the literal line `echo:SPIN DATA: Vbus=V` and the cycle **continues**. Only `boot()` strict-parses Vbus (`spincoater.cpp:153`). Both UIs render that as a Vbus card reading `NaN`.

##### M751 — set datum

Boots the ODrive if needed (`M751_M752.cpp:32-39`; the link only, no motion), then `doSetHome()` (`spincoater.cpp:839-896`):
0. Frame gate (#45, `docs/adr/0026` D1): refused while `_frameValid` is false, that is after every reset, after a failed index search and after a motor-power loss (#132), with `ERR: Frame not referenced; run M752, then M751`. Run `M752` first. The flag is checked again after steps 1 and 2, just before the write, because `feedbackStable()` calls `idle()`, where a loss can clear it (#132).
1. `feedbackStable()` — up to 3 attempts, each two `f 0` round trips that must agree. Failure → `ERR: Could not obtain a stable ODrive position -- home NOT set`.
2. Velocity gate: `fabs(vel) > 0.05` rev/s (~3 RPM) → `ERR: Refusing to set home, axis moving at <n> RPM`. **M751 now refuses a spinning rotor.**
3. Success: writes `_homePos = pos`, `_datumSet = true`; emits `DATA: HomePos=`, `TELEM: ... DEG=0.00`, `OK: HOME_SET`.

**Terminal markers:** `OK: HOME_SET` / `ERR: HOME_SET_FAILED` (`M751_M752.cpp:44`) / **none** if the boot failed.

##### M752 — encoder index search + return to datum

**M752 physically rotates the chuck** (gotcha #26). `M751_M752.cpp:47-74` wraps `doIndexHome()` (`spincoater.cpp:509-833`), which ends one of three ways (`IndexHomeResult`, #45): settled to the datum, referenced with no datum, or failed.

1. `_frameValid = false`, then `STATE:HOMING`. Any exit before step 6 passes leaves the frame unreferenced. The motor-power loss counter is snapshotted here: a loss from now on voids the search (#132).
2. Liveness: poll `getState()` until != UNDEFINED, ≤5000 ms.
3. If not IDLE: `STATE:ENTERING_IDLE`, `forceIdle(3000)`, then `safe_delay(200)`.
4. Request `ENCODER_INDEX_SEARCH`; poll ≤3000 ms (plus credited fault-report time) for state 6. After 500 ms, if still IDLE, `reportFault()` once, then `clearErrors()` + re-request. On entry: `STATE:INDEX_SEARCH_ACTIVE`.
5. Wait for return to IDLE, ≤30000 ms. **The axis returns to IDLE after both a successful and a failed procedure, so reaching IDLE proves nothing** (`:582-584`).
6. **Verify `axis0.procedure_result`**: `>0` = failure; `<0` = unreadable → WARN only, continue (`docs/adr/0003`). If the loss counter changed since step 1, return failed with the frame unreferenced (exit 9): the ODrive restarted and reports IDLE and a fresh `procedure_result` for a search it never finished. The comparison and the write run with no `idle()` between them. Otherwise `_frameValid = true` (`:628`): the search completed. From here only a motor-power loss clears it (`invalidateFrame()`, #132), and exit 10 checks for that.
7. `safe_delay(300)` encoder settle.
8. **No datum:** `WARN: Frame referenced, no datum; settle skipped, run M751 to set the zero`, then wait for the freewheeling chuck to coast below 0.05 turns/s, at most `SPINCOATER_COAST_TIMEOUT_MS` (10 s, provisional until #80 measures the coast-down; a failed read counts as still turning, and a timeout carries on, so `OK: FRAME_REFERENCED` can arrive with the chuck still turning). Return "referenced with no datum" (or failed, exit 10, if a motor-power loss cleared the frame meanwhile): no settle, no `TELEM:`, and `M752` prints `OK: FRAME_REFERENCED` (`docs/adr/0026` D2). `M752` never adopts a datum.
9. **Frame normalization:** `feedbackStable()` must succeed; whole turns are then dropped from `_homePos` so the settle is a sub-turn move (gotcha 20).
10. `STATE:HOME_SETTLE`; switch to POSITION/TRAP_TRAJ, `vel_limit 0.25` rev/s (~15 RPM), accel/decel 0.5.
11. Arm closed loop, poll ≤2000 ms.
12. `t 0 <_homePos>` — trapezoidal move **to the saved datum**, poll ≤8000 ms for `|pos-_homePos| < 0.003` turns (1.08°) and `|vel| < 0.05`. Success → `DATA: HomeSettleErr=<deg> deg`.
13. Unwind: `idleAndRestoreVelocityMode()`.
14. Position report `TELEM: RPM= POS= DEG=`.
15. `OK: INDEX_COMPLETE` or `ERR: INDEX_INCOMPLETE -- datum not reached`.

**Every failure exit of `doIndexHome()`:**

| # | Condition | Emitted | Source | Unwind | Frame after |
|---|---|---|---|---|---|
| 1 | ODrive silent 5 s | `ERR: ODrive not responding` | `:524-531` | **none** | unreferenced |
| 2 | Cannot reach IDLE in 3 s | `ERR: Could not confirm ODrive IDLE...` + `ERR: Could not enter IDLE before index search` | `:424`, `:536-538` | forceIdle already attempted | unreferenced |
| 3 | Never entered state 6 | `ERR: Index search never started, state=<n>` + fault dump | `:571-581` | `forceIdle()` | unreferenced |
| 4 | Search ran >30 s | `ERR: Index search timeout (30s)` + fault dump | `:587-595` | `forceIdle()` | unreferenced |
| 5 | `procedure_result > 0` | `ERR: Index search failed, procedure_result=<n>` + fault dump | `:602-608` | `forceIdle()` | unreferenced |
| 6 | No stable position read before settle (a datum exists) | `ERR: No stable position read before settle -- refusing to move` | `:674-677` | `forceIdle()` | referenced |
| 7 | Arm refused in 2 s | `ERR: Could not enter closed loop -- return to datum skipped` + fault dump | `:748-752` | `idleAndRestoreVelocityMode()` | referenced |
| 8 | Settle timeout 8 s | `DATA: HomeSettle timeout (8s)` + one of two `datum PRESERVED` lines + `TELEM:` + `ERR: INDEX_INCOMPLETE -- datum not reached` | `:780-805`, `:831` | `idleAndRestoreVelocityMode()` | referenced |
| 9 | Motor-power loss while the search ran (the loss counter changed, #132) | nothing of its own: the firmware's `MOTOR POWER LOST` line came first, and the frame was already cleared at entry, so no frame `WARN:` | `:622` | **none** (the ODrive was seen IDLE) | unreferenced |
| 10 | Motor-power loss after the search completed (#132): checked at the no-datum return, before the settle starts, and after the settle | `WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG` (printed by the loss); after the settle also `TELEM:` + `ERR: INDEX_INCOMPLETE -- datum not reached`, even if the settle loop saw the datum | `:665`, `:723`, `:828` | **none** before the settle, `idleAndRestoreVelocityMode()` after it | unreferenced |

"Referenced with no datum" (step 8) is not a failure: it returns before exit 6 and ends `M752` with `OK: FRAME_REFERENCED` (`M751_M752.cpp:68`). Until #45 it was an exit, `ERR: No valid home datum -- refusing settle. Run M751 (Set Home).`, which failed every cold `M752`.

**Only exit 8 and exit 10's after-settle check emit `INDEX_INCOMPLETE`**; the other exits return before it. A loss that kills the link usually shows first as exit 1, 3, 4, 6, 7 or 8, since an unpowered ODrive answers nothing. M752 supplies the universal terminal marker `ERR: INDEX_HOME_FAILED` on all ten (`M751_M752.cpp:71`). **Ordering trap:** on exit 8 the operator sees `ERR: INDEX_INCOMPLETE` immediately followed by `ERR: INDEX_HOME_FAILED` — two error lines for one failure.

**Terminal markers:** `OK: INDEX_COMPLETE` (settled) / `OK: FRAME_REFERENCED` (referenced, no datum, #45) / `ERR: INDEX_HOME_FAILED` (always, on any failure) / additionally `ERR: INDEX_INCOMPLETE` on exit 8 only / **none** if the boot failed.

##### M753 — UART diagnostic

`M753.cpp` — **untouched by the entire PR stack.** Sends `r vbus_voltage\n` on Serial2 and dumps every byte for up to 2000 ms, printing `DIAG:` lines only. It uses raw `SPINCOATER_SERIAL` directly, does **not** go through the strict parsers, and emits no `STATE:`/`OK:`/`ERR:` tokens — so neither UI's spincoater panel reacts to it beyond logging. It calls `Spincoater::init()` only; it never boots, never touches the datum, never moves the chuck. **This makes it the correct first command on a cold bench.**

##### M754 — ODrive configuration dump (read-only)

Merged with PR #70. Reads a fixed list of ODrive properties and prints them in one block, one `echo:SPIN CFG: <property> = <raw reply>` line each (`M754.cpp`). The list covers the encoder reference (whether the encoder is index-referenced for *position*), and since issue #201 also the index search lock-in (`axis0.config.calibration_lockin.*`; `vel` is in erev/s, so the chuck turns at `|vel| * 60 / 7` RPM, which is what ADR-0017's 120 RPM rule needs), the DC bus and regen limits (`config.dc_max_negative_current`, `config.max_regen_current`, the bus trip levels, `config.brake_resistor0.*`, `axis0.config.I_bus_hard_min`/`_max`, `axis0.config.motor.current_soft_max`, `vbus_voltage`, `ibus`), the last fault (`axis0.active_errors`, `axis0.disarm_reason`, never cleared) and the axis watchdog (`axis0.config.enable_watchdog`, `watchdog_timeout`, for #81). Lines starting `---` are section headings. Each query can wait 500 ms; on a healthy link the dump takes well under a second, and if the three firmware-version reads all go unanswered it stops there (1.5 s on a dead link); an intermittent link can cost up to 500 ms per property, about 18 s for all 37. It exists because the ODrive's native USB link failed on 2026-08-13 (`error -71`) while the Serial2 link stayed healthy, so run-sheet Task 2 — and with it issue #46 — can be answered over UART. It is read-only: it moves nothing, writes no datum and sends only `r` queries (`docs/adr/0004`). Neither UI parses `CFG:`; read the console. The values are recorded in `ODRIVE_CONFIG.md`.

#### `reportFault()` output shape

`spincoater.cpp:395-413`. Always four lines, read **before** any `clearErrors()` (gotcha #23):
```
echo:SPIN ERR: fault @ <context>
echo:SPIN DATA: procedure_result=<raw or <no reply>>
echo:SPIN DATA: active_errors=<raw or <no reply>>
echo:SPIN DATA: disarm_reason=<raw or <no reply>>
```
Contexts in use: `closed-loop entry timeout`, `full calibration timeout`, `closed-loop refused after full calibration`, `index search request refused (axis stayed IDLE)`, `index search never entered state 6`, `index search timeout`, `index search procedure_result != 0`, `closed-loop arm refused before settle`.

#### Datum Model

| Symbol | Where | Meaning |
|---|---|---|
| `_homePos` | `spincoater.cpp:37` | Absolute ODrive encoder position in **turns** at which the operator's 0° is defined |
| `_datumSet` | `spincoater.cpp:54` | True once a *meaningful* reference exists. While false, `_homePos` is its 0.0f initial value or a stale leftover and `getHomePos()` must not be trusted |
| `_frameValid` | `spincoater.cpp:64` | True while the encoder frame is index-referenced, so `pos_estimate` modulo one turn means a fixed chuck angle (#45, `docs/adr/0026` D1). False after a reset: the ODrive does not index-search on power-up. Also cleared by a motor-power loss, which power-cycles the ODrive (`invalidateFrame()`, #132). Tracked apart from `_datumSet`: a datum can exist in an unreferenced frame (after a failed search) and the frame can be referenced with no datum (after a cold `M752`) |

All three are file-scope statics in RAM (gotcha #19). Accessors: `getHomePos()` (`:912`), `isDatumValid()` (`:914`), `getDegreesFromHome()` (`:902` — **defined but never called anywhere in the firmware**; grep-verified dead code). `isFrameValid()` (`:216`, #132) reads `_frameValid`; `M750` uses it for the `H0` warning.

**Every write site — exhaustive (grep-verified):**

| Line | Write | Guard |
|---|---|---|
| `:229` | `_frameValid = false` | `invalidateFrame()`, from `motor_power::task()` on a motor-power loss (#132). Also clears `_ready` and bumps the loss counter `_frameLossCount`; leaves `_homePos` and `_datumSet` alone |
| `:516` | `_frameValid = false` | `doIndexHome()` entry. Every exit before the search is confirmed complete leaves it false: a failed search clears the frame (lead, 2026-11-28) |
| `:628` | `_frameValid = true` | `doIndexHome()`, after the search returned to IDLE, `procedure_result` read 0 or was unreadable (`docs/adr/0003`), and the loss counter still equals its snapshot from the search's start (#132) |
| `:709` | `_homePos -= whole_turns` | `doIndexHome()` datum normalization (gotcha 20): drops whole turns only, so the angle is unchanged and `_datumSet` is not touched. Reached only with a valid datum (the no-datum case returns at `:666`) |
| `:881-882` | `_homePos = pos; _datumSet = true` | `doSetHome()` (M751, and `M750 H1`'s fallback), after the frame gate, `feedbackStable()`, the velocity gate and a second frame check with no `idle()` before the write (#132) |

`boot()` writes none of them since #45. Until then it wrote `_homePos = initPos` and `_datumSet = bootHomed && bootSettled` after its own index search and settle, so a cold `M751` turned the chuck to the index mark before capturing the operator's zero and a cold `M752` searched twice.

**ESTABLISHES a datum:** M751 on a stationary axis with a stable read, once the frame is referenced; `M750 H1`'s fallback `doSetHome()` **only if the cycle's index search completed and no datum existed** (`WARN: Index search done, no datum; adopting a first datum at the rotor, ...`). Since #45 no datum is ever adopted after a failed home: a failed search clears the frame, and `doSetHome()` is refused.

**PRESERVES an existing datum (never moves it):** a motor-power loss, which clears only the frame (`invalidateFrame()`, #132, until its bench step 1 says otherwise); `doIndexHome()` normal operation — the routine moves the *rotor* to `_homePos`, never `_homePos` to the rotor; every failure exit of `doIndexHome()`, the settle timeout included; M750's H1 block, which reads `isDatumValid()` after a failed home and prints `datum PRESERVED` (`M750.cpp:483-500`). Until #45 that block compared the `_homePos` value before and after and printed "a first datum was established" over a datum that had only been normalised; the comparison and the line are gone.

**REFUSES to datum:** M751 while the frame is not referenced, after a reset, a failed search or a motor-power loss (`ERR: Frame not referenced; run M752, then M751`); `M750 H1`'s fallback once a motor-power loss voided its search (#132); M751 on a moving axis; M751 on an unstable/unreadable position; `M752` with no datum (it references the frame, skips the settle and ends `OK: FRAME_REFERENCED`, never adopting one).

**What the frame flag does not see:** an ODrive power cycle that pin 43 does not report. Since #132 a motor-power loss clears `_frameValid` (gotcha 16), but only with the contactor's aux contact wired to pin 43: unwired, the watcher never arms, so on today's bench nothing changes. An ODrive power cycle that leaves the motor contactor alone (its own supply, a loose plug) is invisible as well. After any such event run `M752` by hand. Whether the datum survives a motor-power loss is #132's bench step 1; until it is run the firmware keeps the datum, and a failed step 1 would add the second `WARN:` variant of `docs/adr/0026`, which clears `_datumSet` too. `docs/adr/0026` has the rest of the design (#80, #54).

#### Spin Cycle Phases (Marlin)

Every `STATE:` token M750 and the spincoater layer can emit, in rough order of appearance. Failure states are marked.

| STATE token | Emitted by | Meaning / exit condition |
|---|---|---|
| `BOOTING` | `M750.cpp:238`, `M751_M752.cpp:34,50` | About to run the deferred `boot()` (first use, and the first M75x after a motor-power loss, #132): the link only, no motion |
| `WAITING_ODRIVE` | `spincoater.cpp:167` | Probing `r vbus_voltage`, 15 s budget |
| `INDEX_SEARCH_ACTIVE` | `spincoater.cpp:554` | Axis confirmed in state 6 |
| `CONNECTING` | `M750.cpp:271` | Polling `getState()`, 5 s budget |
| `ODRIVE_FOUND` | `M750.cpp:283` | A non-UNDEFINED state was read |
| `CALIBRATING` | `M750.cpp:294` | `ensureClosedLoop()` running (50 attempts / 90 s wall clock) |
| `FULL_CALIBRATION` | `spincoater.cpp:479` | Full motor+encoder calibration, ≤60 s, max 2 attempts |
| `CLOSED_LOOP` | `M750.cpp:299` | Armed |
| `RAMP_UP` | `M750.cpp:302` | Exits at `rpm × 0.98`; hard timeout `max(3×rise_s, 10 s)` |
| `RAMP_TIMEOUT` | `M750.cpp:336` | **FAILURE** — never reached 98% within the hard timeout |
| `RAMP_STALL` | `M750.cpp:348` | **FAILURE** — <50 RPM gain in 3 s while above 100 RPM |
| `MEASURING` | `M750.cpp:360` | Welford sampling at 100 ms for D seconds |
| `MEASURE_LINK_LOST` | `M750.cpp:137` | **FAILURE** — no successful `feedback()` for 3 s |
| `RAMP_DOWN` | `M750.cpp:376` | Exits at `|RPM| <= 6.0`; stop re-issued every 1000 ms |
| `DECEL_LINK_LOST` | `M750.cpp:417` | **FAILURE** — no successful `feedback()` for 3 s. Rotor may still be spinning |
| `DECEL_STALL` | `M750.cpp:435` | **FAILURE** — no 0.5 RPM of progress within `max(3×sink_s, 10 s)`. Disarms → freewheel |
| `SETTLING` | `M750.cpp:448` | 1 s active telemetry dwell |
| `STOPPED` | `M750.cpp:457` | Ramp-down complete |
| `HOMING` | `spincoater.cpp:520` | `doIndexHome()` entered |
| `ENTERING_IDLE` | `spincoater.cpp:535` | Axis was not IDLE; `forceIdle(3000)` running |
| `HOME_SETTLE` | `spincoater.cpp:726` | **The chuck is moving** — trap-traj back to `_homePos`, 8 s watchdog. Not printed when there is no datum (#45) |

Removed by this stack and no longer emitted anywhere: `STATE:INDEX_SETTLE` (renamed `HOME_SETTLE`) and `STATE:INDEX_FOUND_INSTANT` (deleted in `092baf8` — it used to report a refused index search as success). Both keys were dropped from both UIs' `stateMap` in #178 (2026-10-20). `STATE:INDEX_SEARCH_BOOT`, `STATE:INDEX_SETTLE_BOOT` and `DATA: InitialPos` went with the boot search in #45 (`docs/adr/0026`); #351 removed them from both UIs, which show a board on older firmware printing them as `State: <token>`.

#### Serial Protocol Reference (authoritative)

Every line the Marlin spincoater layer emits is wrapped as `echo:SPIN <PREFIX>`. This is the contract both UIs parse — line numbers re-grepped against `spincoater.cpp`, `M750.cpp`, `M751_M752.cpp`, `M753.cpp` at main `5647e2d` (2026-10-21).

**Prefixes:** `STATE:` phase transitions · `OK:` success · `ERR:` failure · `WARN:` non-fatal but registration-relevant (new in this stack; both UIs show each one in a warning row under the phase bar and never let it change the phase, and the Touch UI also toasts it, gotcha #17) · `DATA:` key=value results · `TELEM:` live telemetry · `DIAG:` M753 only.

**`OK:` lines**

| Line | Emitted by | Meaning |
|---|---|---|
| `OK: READY` | `spincoater.cpp:209` | `boot()` completed: the Vbus probe passed and VELOCITY/VEL_RAMP mode was written. Since #45 it implies no index search, no settle and no datum |
| `OK: Cycle — RPM=… DUR=…s RISE=…s SINK=…s HOME=ON/OFF` | `M750.cpp:206-210` | Parameter echo, not a result |
| `OK: HOME_SET` | `spincoater.cpp:894` | **Terminal, M751 success** |
| `OK: INDEX_COMPLETE` | `spincoater.cpp:830` | **Terminal, M752 success** — rotor reached the datum |
| `OK: FRAME_REFERENCED` | `M751_M752.cpp:68` | **Terminal, M752 success with no datum** (#45, `docs/adr/0026` D2): the search completed, the frame is referenced, the settle was skipped. Run `M751` to set the zero. Both UIs handle it since #286 |
| `OK: CYCLE_COMPLETE` | `M750.cpp:518` | **Terminal, M750 success** |

**`ERR:` lines — terminal markers first**

| Line | Emitted by | Meaning |
|---|---|---|
| `ERR: HOME_SET_FAILED` | `M751_M752.cpp:44` | **Terminal** — M751 failed |
| `ERR: INDEX_HOME_FAILED` | `M751_M752.cpp:71` | **Terminal** — M752 failed (any of ten exits). Not printed when the search completed with no datum (`OK: FRAME_REFERENCED`, #45) |
| `ERR: INDEX_INCOMPLETE -- datum not reached` | `spincoater.cpp:831` | Settle-timeout exit only; always followed by `INDEX_HOME_FAILED` |
| `ERR: CYCLE_COMPLETE_NO_HOME — rotor parked off datum, angular registration unverified` | `M750.cpp:516` | **Terminal** — cycle ran, H1 home did not settle (failed, or no datum to settle to) |

**`ERR:` lines — diagnostic**

| Line | Emitted by |
|---|---|
| `ERR: All values must be > 0` | `M750.cpp:186` |
| `ERR: SPIN_LID_OPEN -- lid not commanded closed (servo 1 at <n> deg); send M280 P1 S115 first` | `M750.cpp:226-228` (#192; no terminal marker follows, gotcha 26) |
| `ERR: ODrive boot failed — check wiring and power` | `M750.cpp:196` |
| `ERR: ODrive boot failed` | `M751_M752.cpp:29,45` |
| `ERR: ODrive not detected (15s timeout)` | `spincoater.cpp:187` |
| `ERR: Index search timeout (30s)` | `spincoater.cpp:590` (M752 and M750 H1; its boot emitter went with #45) |
| `ERR: ODrive not responding (5s)` | `M750.cpp:225` |
| `ERR: ODrive not responding` | `spincoater.cpp:527` |
| `ERR: Could not enter closed loop (50 attempts)` | `spincoater.cpp:452` |
| `ERR: Closed-loop entry timeout (90s)` | `spincoater.cpp:457` |
| `ERR: Axis will not arm after 2 full calibrations` | `spincoater.cpp:473` |
| `ERR: Full calibration timeout (60s)` | `spincoater.cpp:491` |
| `ERR: Failed to enter closed-loop` | `M750.cpp:244` |
| `ERR: Ramp-up timeout — reached <n> of <n> RPM` | `M750.cpp:289-291` |
| `ERR: RPM stalled at <n> — target <n> unreachable` | `M750.cpp:300-303` |
| `ERR: No ODrive telemetry for 3s during measure -- link lost` | `M750.cpp:106` |
| `ERR: No telemetry samples during measure -- statistics unavailable` | `M750.cpp:159` |
| `ERR: Measure phase aborted -- stopping spin` | `M750.cpp:326` |
| `ERR: Ramp-down aborted, no ODrive telemetry for 3s -- last seen <n> RPM; rotor may still be spinning` | `M750.cpp:370-372` |
| `ERR: Ramp-down stalled at <n> RPM -- not decelerating` | `M750.cpp:388-390` |
| `ERR: Could not confirm ODrive IDLE -- axis may still be executing` | `spincoater.cpp:424` |
| `ERR: Could not enter IDLE before index search` | `spincoater.cpp:537` |
| `ERR: Index search never started, state=<n>` | `spincoater.cpp:576-577` |
| `ERR: Index search failed, procedure_result=<n>` | `spincoater.cpp:604-605` |
| `ERR: No stable position read before settle -- refusing to move` | `spincoater.cpp:675` |
| `ERR: Could not enter closed loop -- return to datum skipped` | `spincoater.cpp:749` |
| `ERR: Frame not referenced; run M752, then M751` | `spincoater.cpp:847` (`doSetHome()`, then `M751` prints `ERR: HOME_SET_FAILED`); `M750.cpp:506` (H1 failed with no datum, then `ERR: CYCLE_COMPLETE_NO_HOME`). #45 |
| `ERR: Could not obtain a stable ODrive position -- home NOT set` | `spincoater.cpp:858` |
| `ERR: Refusing to set home, axis moving at <n> RPM` | `spincoater.cpp:866-868` |
| `ERR: Fallback home failed — manual intervention required` | `M750.cpp:487` |
| `ERR: fault @ <context>` | `spincoater.cpp:397-398` |

**`WARN:` lines: 9 in total since #132; both UIs show them in the spincoater panel's warning row (gotcha #17)**

| Line | Emitted by | Meaning |
|---|---|---|
| `WARN: Could not read axis0.procedure_result -- index result unverified` | `spincoater.cpp:611` | `getProcedureResult()` returned -1 → unverified, **not** failed (`docs/adr/0003`); the frame is still marked referenced |
| `WARN: Frame referenced, no datum; settle skipped, run M751 to set the zero` | `spincoater.cpp:639` | The search completed and no datum exists (#45). Followed by `OK: FRAME_REFERENCED` in `M752`, or by the H1 block's lines in `M750` |
| `WARN: Settle failed — datum PRESERVED at <n> turns; rotor stopped <n> deg away` | `spincoater.cpp:797-801` | Operator datum intact |
| `WARN: Settle failed — datum PRESERVED (rotor position unreadable)` | `spincoater.cpp:804` | Operator datum intact |
| `WARN: Index search done, no datum; adopting a first datum at the rotor, run M751 to set your intended zero` | `M750.cpp:483` | H1 path: the search completed with no datum; precedes the fallback `doSetHome()` (#45) |
| `WARN: Index homing failed — datum PRESERVED at <n> turns (not re-datuming)` | `M750.cpp:498-500` | H1 path, the home failed, datum intact |
| `WARN: Fallback home set OK` | `M750.cpp:485` | H1 fallback succeeded |
| `WARN: Frame not referenced; DEG is unreferenced until M752` | `M750.cpp:264` | `H0` cycle while the frame is not referenced (after a reset, a failed search or a motor-power loss), after the parameter echo. `H1` is not warned: its search references the frame before the cycle ends (#132) |
| `WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG` | `spincoater.cpp:230` | `invalidateFrame()`, from `motor_power::task()`, after the `MOTOR POWER LOST` line, only if the frame was referenced. Needs `SPINCOATER` and `MOTOR_POWER_SENSE`. The datum is kept. Its text cannot match the UIs' `/MOTOR POWER LOST/` (#132) |

Removed by #45 (`docs/adr/0026`, Removed lines): the four boot `WARN:` lines (`datum established at the index mark on boot`, `boot settle did not reach the index mark`, `boot index search did not complete`, `could not read a consistent initial position`) and `procedure_result unreadable -- boot index search UNVERIFIED`; the unreachable `Settle failed and no datum existed — establishing one at pos=<n>` and its `run M751 to set your intended zero`; `Index homing failed; a first datum was established at <n> turns ...`, which the value comparison could print over a normalised operator datum; and `Index homing failed and no datum set — attempting fallback set-home`, since a failed search now clears the frame and leaves no fallback to attempt. The boot `ERR:` lines went too (`Could not start index search`, `Boot index search failed`, `Could not arm for boot settle`, `Boot settle did not converge in 8s`), as did `ERR: No valid home datum -- refusing settle. Run M751 (Set Home).` and the two unreachable settle-timeout `ERR:` lines (`Could not read ODrive position after settle failure`, `Refusing to establish datum, axis still moving at <n> RPM`).

**`DATA:` keys**

| Key | Emitted by | Units / meaning | UI card |
|---|---|---|---|
| `Vbus` | `spincoater.cpp:177` (strict-parsed at `:176`), `M750.cpp:288` (**unvalidated**) | Volts | Bus voltage |
| `Samples` | `M750.cpp:167`, `:160` | count | Samples |
| `MeanRPM` | `M750.cpp:168` | RPM | Mean |
| `StdDevRPM` | `M750.cpp:169` | RPM (population σ) | Std dev |
| `MinRPM` / `MaxRPM` / `Range` | `M750.cpp:170-172` | RPM | Min / Max / Range |
| `accel` / `decel` | `M750.cpp:211-212` | rev/s² — one line, two keys | — |
| `HomePos` | `spincoater.cpp:884` | turns | Home position (angle within one turn) |
| `HomeSettleErr` | `spincoater.cpp:771` | degrees | — |
| `procedure_result` / `active_errors` / `disarm_reason` | `spincoater.cpp:404-411` | raw ODrive strings, or `<no reply>` | — |

**Irregularities a UI author must know:**
- `echo:SPIN DATA: HomeSettle timeout (8s)` (`spincoater.cpp:781`) is `DATA:`-prefixed but has **no `key=value`**, so it does not match the UIs' `/DATA:\s*(\w+)=(.*)/` regex. It is semantically an error, not data.
- `DATA: accel=… decel=…` is a single line carrying two keys; the regex captures only the first.
- On a dead link the M750 Vbus line degenerates to `echo:SPIN DATA: Vbus=V`, which both UIs render as the literal string `NaN`.
- `DegFromHome` is a **key the firmware never emits**. Both UIs used to key their Home card on it; since 2026-10-20 (issue #47) the card is driven by `DATA: HomePos=` (M751; until #45 also `DATA: InitialPos=` from the boot settle, which the UIs stopped reading in #351), the datum in absolute multi-turn turns, and shows the angle within one turn, `((x % 1) + 1) % 1 * 360`. The firmware prints a float to 2 decimals (`serial_base.h:181,198`), so the card is good to ±1.8°, and its unit says so. The firmware's `start` banner and a Web Serial connect blank the card, since a reset loses the RAM datum (gotcha 19), and so do `WARN: Frame referenced, no datum` and `OK: FRAME_REFERENCED`, which catch a reset the page missed (a bridge restart); a bridge connect, which resets nothing, and `STATE:BOOTING` do not, since after #132 a motor-power loss re-probes the link through `boot()` with the datum kept (#351).
- On the zero-sample measure path only `Samples=0` is emitted, and on the `MEASURE_LINK_LOST` path not even `Samples`. The stat cards used to keep the **previous** cycle's numbers on both paths; since 2026-10-20 both UIs blank the six RPM cards on `STATE:CONNECTING` (issue #47), so those paths show dashes.

**`TELEM:`**
```
echo:SPIN TELEM: RPM=<val> POS=<val> DEG=<val>
```
Rate-limited to 200 ms during RAMP_UP / RAMP_DOWN / SETTLING (`M750.cpp:34,51`), emitted per sample (100 ms) during MEASURING, and once each at the end of `doIndexHome()` and `doSetHome()`. `RPM` = `vel × 60`; `POS` = raw encoder turns; `DEG` = `fmod((pos − _homePos) × 360, 360)` normalized to [0, 360). **`DEG` is only meaningful when `isDatumValid()` is true** — nothing in the telemetry line says whether it is.

**`DIAG:`** — M753 only. Not a `STATE:`/`OK:`/`ERR:` producer; neither UI's spincoater panel reacts to it beyond logging.

#### Every bounded wait and its timeout

Nothing in the subsystem can hang forever at the stack tip — that was the point of PR #57.

`spincoater.cpp`: stale-flush dwell 50 ms (`:163`) · boot Vbus probe **15000 ms** (`:170`) · boot post-IDLE dwell 100 ms (`:204`) · `readRaw()` reply **500 ms** (`:251`) · `feedback()` reply **200 ms** (`:286`) · `feedbackStable()` **3 attempts** ≈1.35 s worst case (`:328-347`) · `clearErrors()` drain 50 ms (`:379`) · `forceIdle()` **3000 ms** default (`:415`, `spincoater.h:141`) · `ensureClosedLoop()` **50 attempts** (`:451`) and **90000 ms** wall clock (`:456`) · full-calibration cap **2 calibrations** (`:472`) · full-calibration completion **60000 ms** (`:490`) · `doIndexHome()` liveness **5000 ms** (`:526`) · enter IDLE **3000 ms** (`:536`) · index search enters state 6 **3000 ms + extraWindow** (`:549`) · index search completes **30000 ms** (`:589`) · encoder settle 300 ms (`:630`) · no-datum coast wait **`SPINCOATER_COAST_TIMEOUT_MS` 10000 ms, provisional** until #80 measures the coast-down (`:651`; `feedback()` every 50 ms until `|vel| < 0.05` turns/s) · closed-loop arm **2000 ms** (`:742`) · trap-traj settle **8000 ms** (`:765`), success window `<0.003` turns and `<0.05` rev/s (`:769`). Since #45 `boot()` has no index search, arm or settle wait.

`M750.cpp`: telemetry rate limit 200 ms (`:34`) · measure sample interval 100 ms (`:84`) · **measure telemetry liveness 3000 ms** (`:105`) · CONNECTING **5000 ms** (`:224`) · ramp-up hard timeout `rise_s × 3000`, **floor 10000 ms** (`:271-272`) · ramp-up stall window **3000 ms** with <50 RPM gain, gated on `>100` RPM (`:298-299`) · ramp-down no-progress timeout `sink_s × 3000`, **floor 10000 ms** (`:350-351`) · ramp-down exit threshold `|RPM| <= 6.0` (`:358`) · stop re-issue every **1000 ms** (`:363`) · **ramp-down telemetry liveness 3000 ms** (`:369`) · progress increment 0.5 RPM (`:383`) · SETTLING dwell 1000 ms (`:407`).

`M753.cpp`: diagnostic byte collection **2000 ms** (`:49`) — unchanged.

**Worst-case blocking time for one M750** is roughly boot (15 s, the Vbus probe; until #45 it also held a 5 + 30 + 2 + 8 s index search and settle) + closed-loop 90 s + ramp-up `max(10 s, 3×rise)` + measure `D` s + ramp-down `max(10 s, 3×sink)` + settle 1 s + index home (5+3+3+30+2+8 s with a datum, or 5+3+3+30+10 s with the no-datum coast wait). All bounded.

#### Implementation Files
- `Marlin/src/gcode/control/M750.cpp` — spin cycle handler
- `Marlin/src/gcode/control/M751_M752.cpp` — datum set + index home handlers
- `Marlin/src/gcode/control/M753.cpp` — UART diagnostic (probes ODrive Serial2 link)
- `Marlin/src/feature/spincoater.h` — ODrive communication namespace declaration (22 exported functions)
- `Marlin/src/feature/spincoater.cpp` — ODrive Serial2 raw ASCII communication layer
- Modified: `pins_RAMPS_14_RMR.h` (J_MIN_PIN 17→23), `gcode.cpp` (`:972-975`, four cases), `gcode.h` (`:1132-1135`), `Configuration_adv.h` (`SPINCOATER` flag `:3506` **and** `EMERGENCY_PARSER` `:2454`, enabled *for* the spincoater), `MarlinCore.cpp` (`kill()` `safeStop()` `:916` and disarm `:922`, `setup()` `startupSafetyDisarm()` `:1308`), `ini/features.ini:255` (build-src-filter registration for all four source files)

#### Feature Flag
`#define SPINCOATER` in Configuration_adv.h. All spincoater code is conditional — removing this define removes all spincoater functionality from the build. Note that `EMERGENCY_PARSER` is a **separate** define and does not disappear with it.

#### ODrive Boot Sequence (`spincoater.cpp:157-212`)

`boot()` runs on the first M750/M751/M752 call, and again on the first after a motor-power loss, which clears `_ready` (`invalidateFrame()`, #132). **M753 does not boot** — it calls `Spincoater::init()` only. Since #45 (`docs/adr/0026` D1) it brings the link up and nothing else: no index search, no settle, no chuck motion, and no write to `_homePos`, `_datumSet` or `_frameValid`.

0. **`init()`** — `Serial2.begin(115200)` if not already open, then a stale-buffer flush: send a bare newline, `flush()`, `safe_delay(50)`, drain everything waiting (`:151-154`).
1. **`STATE:WAITING_ODRIVE`** — probe `r vbus_voltage` in a 15 s loop. The reply is **strict-parsed and must be > 1.0 V** (`:166`); a garbled reply no longer counts as "found". Success emits `DATA: Vbus=<raw>V`. Failure → `ERR: ODrive not detected (15s timeout)`, `boot()` returns **false** and the calling M-code aborts.
2. Request IDLE, `safe_delay(100)`, then write VELOCITY control mode and VEL_RAMP input mode (`:193-197`). `M750` never sets the input mode and its `v` command sets only the control mode, so the spin ramp depends on this write.
3. **`OK: READY`**, `_ready = true` (`:199-200`). It means the link is up, nothing more: the frame is not referenced and no datum exists until `M752` and `M751` run.

Until #45, `boot()` also ran an index search (`STATE:INDEX_SEARCH_BOOT`) and a settle to the nearest whole turn (`STATE:INDEX_SETTLE_BOOT`, `DATA: BootSettleErr=`), then wrote `_homePos` and `_datumSet` from a stable read (`DATA: InitialPos=`) with one of four boot `WARN:` lines. A cold `M751` therefore turned the chuck before capturing the datum, and a cold `M752` searched twice.

**The ODrive *probe* is deferred; Serial2 itself is not.** `MarlinCore.cpp:1308` runs `Spincoater::startupSafetyDisarm()` during Marlin `setup()` — positioned **before** `SETUP_RUN(hal.init_board())` (`:1311`) — which calls `emergencyStop()` → `init()` → `Serial2.begin()` and transmits two `w axis0.requested_state 1` lines. **Pin 16 is therefore driven on every Mega power-on or reset**, including the DTR reset a browser triggers on connect. Issue #40.

#### E-Stop Path, End to End

1. `EMERGENCY_PARSER` is enabled (`Configuration_adv.h:2454`). The serial RX ISR pattern-matches `M112` and sets `EmergencyParser::killed_by_M112` **without the command entering the 4-slot queue** (`BUFSIZE 4`). That is the whole point: a blocking M750 never drains the queue.
2. Dispatch happens in `Temperature::task()`, reached from `idle()` and from `safe_delay()` (which calls it every ≤50 ms slice). Every cycle-level loop in `spincoater.cpp` and `M750.cpp` calls one or both. The two short reply-wait loops that do not call `idle()` poll the flag directly and break early (`spincoater.cpp:253`, `:288`), so worst-case added latency is one truncated reply wait, not a full 500 ms.
3. `kill()` (`MarlinCore.cpp:913`) runs, in order: `RmrRelays::allOff()` (`:914`, UV lamp and valve relays off, issue #131) → `disable_all_heaters()` → `Spincoater::safeStop()` (`:916` — September's cooperative-abort helper: zero velocity, a no-op until a boot succeeds, and again after a motor-power loss until the next boot, #132) → `cutter.kill()` → **`Spincoater::emergencyStop()` (`:922`)** → `Error:Printer halted. kill() called!` → `minkill(true)`.
4. `emergencyStop()` writes `w axis0.requested_state 1` **twice** with a `flush()` after each (~2.3 ms per write) and reads no reply. **The ODrive is DISARMED, not braked — the rotor freewheels** (gotcha #21). Coast-down time from full speed has **never been measured**.
5. `minkill(true)` (`MarlinCore.cpp:945`): ~600 ms message drain → `cli()` → ~250 ms → heaters off again → relays off again → `stepper.disable_all_steppers()` → **`for (;;) hal.watchdog_refresh();`**. The watchdog is deliberately *petted*, so the board **never self-resets**. The `hal.reboot()` branch is compiled out — it needs `HAS_KILL` or `SOFT_RESET_ON_KILL`, and neither is defined (no kill button is wired).

**Recovery is a hardware reset, never M999** (gotcha #6): reconnect the serial port in the UI (the ATmega16U2 bridge pulses RESET on DTR), press the board's RESET button, or power-cycle. On reboot, `setup()` drives the UV lamp and valve relays off before anything else, and `startupSafetyDisarm()` disarms the ODrive as early as the UART can transmit. **Recovery destroys the datum** — re-run M751 before any layer that depends on angular registration.

With `EMERGENCY_PARSER` enabled there is **no queued M112 handler at all** — `M108_M112_M410.cpp` is entirely `#if DISABLED(EMERGENCY_PARSER)`, and `gcode.cpp:607-608` compiles `case 108: case 112: case 410:` to a bare `break;`. An M112 reaching the queue would be silently discarded. The RX-path flag checked in `Temperature::task()` (`temperature.cpp:1880`) is the only path to `kill()`. That is fine in practice — the parser scans the RX stream, so M112 cannot actually arrive via the queue — but there is no second, redundant handler.

#### Where the firmware's tokens and the two HTML UIs currently DISAGREE

Both UIs carry functionally equivalent — not byte-identical — spincoater parsing. The consolidation (#106, 2026-09-14) cherry-picked #84's verdict-by-message-class commit into both: `spinMsg.startsWith('ERR:')` and `('OK:')` are now separate branches with an `errMap` (`RMR_Controller.html` ~`:1884`, `RMR_Touch.html` ~`:1775`), so a failure token can no longer be claimed by a success test, and **any** `ERR:` line sets the error phase (the Touch UI also toasts it). What is still open is tracked in issue #47 (UI) and #48 (Program Runner). Status per defect:

| # | Defect | Status 2026-10-20 |
|---|---|---|
| A | `HOME_SETTLE` has no `stateMap` key | **Fixed**: mapped to "Settling to datum..."; `STATE:` keys now match by longest key, so no shorter token can claim it |
| B | `ERR: HOME_SET_FAILED` contains `HOME_SET` | **Fixed** — renders as error phase "Could not set home datum" |
| C | `ERR: CYCLE_COMPLETE_NO_HOME` contains `CYCLE_COMPLETE` | **Fixed** — error phase "Cycle finished WITHOUT homing"; the Touch success toast fires only on `OK: CYCLE_COMPLETE` |
| D | `MEASURE_LINK_LOST`, `DECEL_LINK_LOST`, `DECEL_STALL` match nothing | **Fixed**: all three are mapped as error phases, and an unmapped state is shown as `State: <token>` instead of leaving the old phase on screen |
| E | `INDEX_INCOMPLETE` and `INDEX_HOME_FAILED` match nothing | **Fixed** — both mapped in `errMap` |
| F | Dead `stateMap` keys | **Fixed** 2026-10-20: `INDEX_SETTLE` and `INDEX_FOUND_INSTANT` are gone from both maps. `INDEX_SEARCH_BOOT` and `INDEX_SETTLE_BOOT`, which the firmware stopped emitting with #45 (ADR-0026), went in #351; a board on older firmware shows them as `State: <token>` |
| G | `WARN:` is entirely unhandled | **Fixed** 2026-10-20: each `WARN:` goes to a warning row under the phase bar and never to the phase; the Touch UI also toasts it. The row holds the WARNs of the command whose verdict is on screen: a terminal marker closes the command and the next command's first line clears the row, so the WARNs stay up through the M75x that printed them (since #45 `boot()` prints none). The console line is still plain RX text, and the Run Log journals it while logging is on |
| H | `ERR:` lines route to `logRx()`, not `logErr()` | **Fixed** 2026-10-20: a spincoater `ERR:` line goes through `logErr()`; `STATE:`, `OK:` and `WARN:` lines stay on `logRx()` |
| I | Stat cards go stale rather than clearing on an aborted measure | **Fixed** 2026-10-20: `STATE:CONNECTING`, which M750 emits once per cycle after the returns that run no cycle and before the measure, blanks the six RPM cards. Vbus and the Home card are left alone |
| J | `procedure_result`, `active_errors`, `disarm_reason`, `HomeSettleErr`, `accel` parse but hit no branch | **Open** — console log only; `CFG:` (M754) likewise |
| K | Both Program Runners advance on any bare `ok` | **Fixed 2026-10-20 (#48)**: an `ok` ledger in both pages gives each `ok` to the command that earned it, from any source including other bridge clients and buttons, and the runner advances only on its own line's (see the Program Runner bullet). It is no success check: gotcha #25 still applies. Since #180 the Process Sequencer does the same: each step waits for its own `ok` (see its Engine bullet) |
| L | After M112 the firmware never sends another `ok` | **Fixed** 2026-10-20 (#48, PR #179): the firmware itself still never answers again after `M112`, but neither UI waits for it. The E-STOP button faults a running Process Sequencer (`seqFault`) and halts a running program with "Program halted: emergency stop (M112)" (`okLedgerLost`); an `M112` sent any other way halts it as "Program halted: M112 sent" |
| M | `STATE:STOPPED` / `OK: ABORTED` (the M410 cooperative abort, new 2026-09-14) are unmapped | **Fixed** 2026-10-20: `OK: ABORTED` has its own warn phase, "Aborted by operator" (the Touch UI also toasts it). It arrives after `STATE:STOPPED`, so it replaces the "Motor stopped" label. The Run Log still uses it to close its spin window |
| N | `ERR: SPIN_LID_OPEN` (#192, new 2026-11-28) shows only as the catch-all error phase, cut at 57 characters, and the Spin Coater block blamed a missing `CYCLE_COMPLETE` marker ("nothing shows the chuck stopped") although the chuck never started | **Fixed** 2026-11-28 (#286): `errMap` maps it to "Spin refused: lid not closed" (the Touch UI toasts it), a console line says the spin was refused before it started, and the Spin Coater block fails with that, without reopening the lid. A `uvLidClose` below 110 deg is warned under the field and before a spin above 120 RPM |
| O | `OK: FRAME_REFERENCED` (ADR-0026, printed once #45 lands) is unmapped: the phase stays at "Index search active...", the warning row is not closed, and `seqIndexHome()` fails the Homing block's default index step on every first Run All after a connect | **Fixed** 2026-11-28 (#286), before the firmware: a warn phase "Frame referenced, no datum: run M751", a `SPIN_TERMINAL` marker, and `seqIndexHome()` passes on it with a no-datum warning. The firmware prints it since #45. The boot keys and `DATA: InitialPos`, dead since #45, went in #351 (row F) |

## File Inventory

Firmware locations that start with `Marlin/` are relative to `firmware/Marlin-2.1.2.7/`.

| File | Location | Purpose |
|------|----------|---------|
| Configuration.h | `Marlin/` | Main firmware config |
| Configuration_adv.h | `Marlin/` | Advanced config + `SPINCOATER` flag and its five defaults (`:3506-3516`) + the relay pins and OFF levels (`UV_LAMP_PIN`, `SOLENOID_VALVE_PIN`, `*_OFF_LEVEL`, issue #131) + `EMERGENCY_PARSER` (`:2454`) + DIRECT_PIN_CONTROL (relays) + `RMR_HEAD` (the head on Z) and the keep-out gate block (`//#define KEEPOUT_GATE`, gotcha 30) + `ARC_SUPPORT` off (#285) + `RMR_HOME_REPORT` (M756, #290) |
| pins_RAMPS_14_RMR.h | `Marlin/src/pins/ramps/` | Custom pin mapping (J_MIN_PIN=23, K_MIN_PIN=63, K_MAX_PIN=64, relay pin reservations D4/D42) |
| boards.h | `Marlin/src/core/boards.h` | Board ID registration — needs 1 line added |
| pins.h | `Marlin/src/pins/pins.h` | Board routing — needs 2 lines added |
| G28.cpp | `Marlin/src/gcode/calibrate/` | Patched for custom homing order + gripper close; clears the motor-power move lock |
| G0_G1.cpp | `Marlin/src/gcode/motion/` | Patched: refuses moves after a motor-power loss until re-homed, C moves until C is homed, and (with `KEEPOUT_GATE`) moves into a keep-out zone (ADR-0023, #285) |
| keepout.h/.cpp, keepout_core.h | `Marlin/src/feature/` | Keep-out gate (`KEEPOUT_GATE`, off by default), gotcha 30: `keepout.cpp` reads the position, homed flags and PROGMEM table and prints the refusal; `keepout_core.h` is the segment test in plain C++, also built on a host by `tools/keepout_host_test.py` |
| keepout_zones.h | `Marlin/src/feature/` | GENERATED by `tools/build_head_interface.py`: the keep-out zones per `RMR_HEAD`, in PROGMEM. Never edit by hand |
| temperature.cpp | `Marlin/src/module/` | Patched: the `M410` path also calls `Spincoater::requestAbort()` |
| uv_interlock.h/.cpp | `Marlin/src/feature/` | UV lamp lid interlock (`UV_LID_INTERLOCK`, disabled since 2026-09-17), gotcha #15 |
| motor_power.h/.cpp | `Marlin/src/feature/` | Motor-power (E-stop contactor) sense (`MOTOR_POWER_SENSE`, enabled), gotcha #16 |
| rmr_relays.h | `Marlin/src/feature/` | Header-only `RmrRelays::allOff()`: UV lamp and valve relays to their OFF level. Called from `setup()`, `kill()`, `minkill()` and `motor_power::task()`; needs no `features.ini` entry. Issue #131 |
| M42.cpp | `Marlin/src/gcode/control/` | Patched — early return on S<=1 to skip hal.set_pwm_duty (AVR timer hijack fix) |
| M280.cpp | `Marlin/src/gcode/control/` | Patched — firmware servo clamp removed, POLARGRAPH gate on T<ms> removed |
| M750.cpp | `Marlin/src/gcode/control/` | Spincoater spin cycle handler |
| M751_M752.cpp | `Marlin/src/gcode/control/` | Spincoater datum set + index home |
| M753.cpp | `Marlin/src/gcode/control/` | ODrive UART diagnostic (Serial2 probe) |
| M756.cpp | `Marlin/src/gcode/control/` | Homed-state report for the UIs (`RMR_HOME_REPORT`, issue #290): one `echo:RMR_HOMEBITS: homed=... trusted=... idle=...` line with `axis_was_homed()`, `axis_is_trusted()` and the build's `DISABLE_IDLE_*` axes of X Y Z A B C. Read-only. Gotcha 28 has how the UIs use it |
| M754.cpp | `Marlin/src/gcode/control/` | ODrive configuration dump over UART, read-only (`echo:SPIN CFG:` lines): the encoder reference (run-sheet Task 2 / issue #46 without the ODrive USB link), the index search lock-in, the DC bus and regen limits, the last fault and the axis watchdog (issue #201) |
| spincoater.h | `Marlin/src/feature/` | ODrive raw ASCII communication namespace |
| spincoater.cpp | `Marlin/src/feature/` | ODrive Serial2 communication implementation |
| gcode.cpp | `Marlin/src/gcode/` | M-code dispatch (M750–M754 cases added, `:972-976`; M756 under `RMR_HOME_REPORT`, `:979-981`) |
| gcode.h | `Marlin/src/gcode/` | M-code declarations (M750–M754 added, `:1133-1137`; M756, `:1141-1143`) |
| MarlinCore.cpp | `Marlin/src/` | Patched — `RmrRelays::allOff()` (`:914`), `Spincoater::safeStop()` (`:916`) then `Spincoater::emergencyStop()` (`:922`) in `kill()`; `RmrRelays::allOff()` again in `minkill()`; `RmrRelays::allOff()` at the top of `setup()` and `Spincoater::startupSafetyDisarm()` later in it (`:1308`); UV-lid and motor-power idle tasks. Issues #40, #98, #131 |
| features.ini | `firmware/Marlin-2.1.2.7/ini/` | Build-src-filter registration: `SPINCOATER` (`:255`, spincoater.cpp + M750/M751_M752/M753/M754.cpp), `UV_LID_INTERLOCK` and `MOTOR_POWER_SENSE` (`:256-257`), `KEEPOUT_GATE` (`:258`, keepout.cpp), `RMR_HOME_REPORT` (`:259`, M756.cpp) |
| SanityCheck.h | `Marlin/src/inc/` | Patched — DEACTIVATE_SERVOS_AFTER_MOVE check bypassed |
| PIN_MAP.md | `docs/wiring/` | Consolidated pin map + wiring reference (authoritative bench doc). **Not updated by this stack** — it does not yet reflect the e-stop / homing / bounded-wait / strict-parsing changes, and it contradicts this file on J11 logic power (see the UNVERIFIED note above) |
| RMR_Controller.html | `ui/` | Unified Web Serial controller (gantry + spincoater) — click-optimized, full control, for debugging/tuning |
| RMR_Touch.html | `ui/` | Touchscreen-optimized Web Serial UI — for operation. Functionally equivalent (not byte-identical) spincoater parsing to the Controller — patch both files separately. Carries a byte-identical copy of the Run Log module (synced, never hand-edited) |
| tools/sync_runlog.py | `tools/` | Copies the shared Run Log block from `ui/RMR_Controller.html` into `ui/RMR_Touch.html`; `--check` fails on drift (used by the tests) |
| RUN_LOG_PLAN.md | `ui/` | Run Log design: what the reference sheet dictates, event sources, hold semantics, persistence/export, the owner's 2026-09-14 decisions, what was built |
| DISPENSE_150ML.md | `docs/head/` | The 150 mL catheter-tip syringe retune: measured constants, derivation summary, how each item maps onto this machine's C/B axes, the sequencer fields it became, test plan |
| archive/e-axis-programs/ | `archive/e-axis-programs/` | Reference only, not maintained and not run by `ui/tests/run.mjs`. The retired programs that dispense through the E axis, which the firmware silently ignores (gotcha #1): `fullcode.gcode`, `LayerCycle.gcode`, `LayerCycle.segments.gcode`, `SpinCoatUVCure.gcode`, `RMR_SegmentRunner.html` and its two tests (`archive/e-axis-programs/tests/segment-runner.test.mjs`, `archive/e-axis-programs/tests/layercycle-equivalence.test.mjs`). Archived in #173 (2026-10-20); its `README.md` says why and what replaced them (the Process Sequencer and the Run Log device presets) |
| DemoProgram.gcode | `firmware/programs/` | Demo pick-and-place cycle |
| ui/tests/ | `ui/tests/` | Stub-DOM harness for the browser pages (PR #87): `run.mjs`, `harness.mjs`, `syntax-check.mjs`, twenty-one `*.test.mjs` and `keepout-vectors.json` (generated by `tools/build_head_interface.py`), described in `ui/tests/README.md`. Runs under Node 18+, or on Windows under VS Code's bundled Electron (`ELECTRON_RUN_AS_NODE=1`). On this branch (2026-12-04, with the #290 homed-state report check added): **31 passed, 0 failed, 0 skipped**, and any failure is a regression. `harness.mjs` runs **every** inline script of a page in one vm scope (it used to pick the first one, the pre-paint theme script, so nothing worked) |
| CAD/ | `CAD/` | Printed-part CAD: FreeCAD sources and STEP exports (endstops, 150 mL syringe adapter, filter sandwich, power-switch mount) and the SolidWorks Gripper-A assembly (#136). `CAD/14_gripper_a/` (CAD group 14, issue #323) holds Gripper-A: its two SolidWorks assemblies (`14-00_Gripper_A_assembly`, `14-10_Finger_assembly`), their parts and print STEPs, and the Gripper-B pad overmold and its mold (`14-20`, `14-21`). An SLDASM finds its parts by file name, so renaming one of its parts means repointing the assembly (`docs/layout/CAD_NAMING.md`, rule 6). `CAD/12_frame/` holds the frame parts (CAD group 12, issue #317): the endstop bumpers and mounts (`12-01` to `12-05`), the power switch mount for 2020 extrusion (`12-06`) and the PSU DIN mount (`12-07`). `CAD/13_control_box/` (CAD group 13, issue #335) holds the control box's 3D block model (`13-00_Control_box_blocks_v01`), built by `tools/build_box_model.py`, and the operator panel model (`13-10_Operator_panel_v01`: display, front plate, cradle, bracket) with its print STEPs (`13-11` to `13-13`), built by `tools/build_operator_panel.py` (issue #219); never edit them by hand. The raw display scan stays local in `CAD/DisplayScan/` (gitignored). `CAD/Filter Cartridge/` (the filter cartridge, mask and head coupling, its 0.4 mm-nozzle print set, `Latch test/` for the combo-pile mask library, and `Lobe hold/` in both for the mask held by magnets in the head's ball lobes, issue #230) is generated by `tools/build_filter_cartridge.py` and `tools/build_latch_test.py`; never edit it by hand. `CAD/15_storage_towers/` (CAD group 15, `docs/layout/CAD_NAMING.md`) holds `15-00_Mask_stowage_v01` (the layout of the device-agnostic mask library in two piles, the two prep towers on the control box lid, the fresh-cartridge column C on the reused I axis and the spent bin D, with its sketch sheet, check report and mask search simulation, issue #232), generated by `tools/build_mask_stowage.py`, the storage interface's `15-01_Stowage_interface_v01_checks.txt` and `_envelope_ref.step`, generated by `tools/build_stowage_interface.py`; never edit them by hand either. `CAD/10_dispense/` holds the dispense group (issue #313, named by the #271 convention). Its `10-00_Syringe_adapter_150mL_v06` files and the `10-03`/`10-04` prints (a screwless plunger clamp: a frame screwed to the C carriage and a hand-pushed wedge slider under the thumb pad, issue #241, with a one-hand ratchet release, issue #246) are generated by `tools/build_plunger_wedge.py`; the older `10-00` to `10-02` versions are hand-made. The `10-10_Tip_cap_v03` files and the `10-11` to `10-17` prints (the servo-driven bistable tip cap with a size 00 silicone stopper, issue #243) are generated by `tools/build_tip_cap.py`; never edit them by hand. `CAD/11_spin_coater/` (CAD group 11) holds the catch basin and the UV lid's argon diffuser (issue #251). The basin's SLDPRT is the SolidWorks source and still carries the floor argon channel; its print STEP (`11-01_Catch_basin_242mm_v01_1pcs_N0.6_PET-CF.STEP`, the channel removed) and companions are written by `tools/build_basin_no_argon.py`. The diffuser (`11-10_Lid_diffuser_v02` and its prints `11-11` and `11-12`) is generated by `tools/build_lid_diffuser.py`. Never edit the generated files by hand. The belt elevator in `CAD/15_storage_towers/` (`15-10_Belt_elevator_v04` and its parts `15-11` to `15-49`: the worm-and-belt drive of both storage towers, issue #267: the library columns A and B on a new U axis and the cartridge tower C and D on the I axis) is generated by `tools/build_belt_elevator.py`; never edit it by hand. `CAD/17_enclosure/` (CAD group 17, issue #332) holds the enclosure interface's `17-00_Enclosure_interface_v01_envelope_ref.step` and `_checks.txt`, generated by `tools/build_enclosure_interface.py`; never edit them by hand. The tent (issue #344, stems 17-30 to 17-49) is generated by `tools/build_enclosure_tent.py`: `17-30_Tent_v01` (FCStd, `_assembly.step` with the flaps closed, `_assembly_open.step` with them rolled, `_checks.txt`, `_patterns.pdf` with the cut sheets, the 2020 cut list and the assembly), the outlet's grille frame and clamp ring prints `17-41` and `17-42`, and the film panels `17-43_Tent_film_panels_v01_9pcs_stock.dxf` (1:1, hand-cut, never on the laser: PVC); the 2020 cuts 17-31 to 17-35 and the brackets 17-36 are in the cut list only; never edit them by hand |
| docs/adr/ | `docs/adr/` | Architecture decision records, one per durable decision, indexed in `docs/adr/README.md`. 0001 to 0006 came from the August handoffs (issue #129) |
| docs/layout/ | `docs/layout/` | Plan for the repository layout and the CAD file names (issue #271), with the owner's decisions of 2026-11-28 and 2026-11-29: `README.md` (where each file goes, `docs/` split by subsystem, what each move breaks, the step order) and `CAD_NAMING.md` (the naming convention, CAD groups 6 to 16 and 90, process tokens, the per-file mapping with counts and processes). Step 1a (#307) moved the root docs to `docs/spincoater/`, `docs/head/` and `docs/bench/` and the Nano code to `archive/spincoater-nano/`; every later move PR branches from the plan, and the last step's PR moves `CAD_NAMING.md`'s rules and group table into a new `CAD/README.md` and deletes the folder |
| docs/storage/INTERFACE.md | `docs/storage/` | The storage towers interface in prose and tables (issue #275, ADR-0024, revision C for #300): owners and keep-ins, column axes, faces and travels, the head envelope, moves, cable routes, axes and pins, the box lid mounts, operating rules and the mismatch report. Its numbers live in `tools/stowage_interface.py`, which wins where the two differ. Moved from `CAD/Mask Stowage/StowageInterface.md` (issue #312) |
| docs/enclosure/INTERFACE.md | `docs/enclosure/` | The enclosure interface in prose and tables (issue #332, ADR-0032): owners, the frame (measured in X on 2026-12-03, #348), the rigid skin and its panel zones, the side plane 106.2 outside the frame that clears the Y steppers, the chases, the tent and its flaps, the keep-ins and what the generator checks against them, access and service paths, pass-throughs, the argon line, air (inlet, outlet, the 0.2 m/s outflow budget), heat, sensing ports, a rough bill of materials with the rejected options, operating rules, owed measurements and the later ISO 14644-1 test. Its numbers live in `tools/enclosure_interface.py`, which wins where the two differ |
| docs/storage/v4-capacity/ | `docs/storage/v4-capacity/` | Storage towers v4 capacity study (issue #304): `STUDY_BRIEF.md` and `v4_calc.py` compare drive layouts D0 to D3, and a FreeCAD study model of the owner-approved layout D1 (2026-11-28: 44 masks, 42 cartridges, worm stages kept under the pads) with its sketch, renders and clash check (`D1_geom.py`, `D1_model.py`, `D1_render.FCMacro`). Built from v3's positions, not by `tools/build_belt_elevator.py`; the generator supersedes it once #300 lands |
| docs/sensors/SENSOR_HUB.md | `docs/sensors/` | The USB sensor hub that takes every logged sensor (ADR-0027, issue #234): hub hardware and pin map, the `RMRSENS` protocol v1, channels and the ADC plan, host paths (Web Serial now, `/dev/rmr-sens` on the bridge later), Run Log fields and checks, and ownership. Nothing in it is built yet |
| RUN_SHEET.md | `docs/bench/` | Bench run sheet (four lanes, Tasks 1–15) with dated results |
| ODRIVE_CONFIG.md | `docs/spincoater/` | The ODrive S1 configuration as recorded 2026-08-13 |
| AI_ATTRIBUTION.md | repo root | AI contribution record |
| archive/spincoater-nano/ | `archive/spincoater-nano/` | Reference only, not maintained. The retired Nano RP2040 spincoater bring-up: the PlatformIO project `SpincoaterStage/` (rows below) and the Arduino IDE sketch. Its `README.md` says why it was retired and what replaced it (M750 to M754). Archived in #307 |
| SpincoaterStage/platformio.ini | `archive/spincoater-nano/SpincoaterStage/` | PlatformIO config for Nano RP2040 Connect (retired reference) |
| SpincoaterStage/src/main.cpp | `archive/spincoater-nano/SpincoaterStage/src/` | Spincoater test firmware v2.6 (Nano — retired reference) |
| SpincoaterStage/SpincoaterDashboard.html | `archive/spincoater-nano/SpincoaterStage/` | Standalone spincoater dashboard v2.5 (retired reference — speaks the Nano protocol, not Marlin's) |
| SpincoaterStage/INTEGRATION_PLAN.md | `archive/spincoater-nano/SpincoaterStage/` | Historical Marlin/Mega integration design doc. **Its §3 M750 parameter table is WRONG** — it documents A/C as rev/s² rates; they are seconds. Use this file, not that one |
| SpincoaterStage.ino | `archive/spincoater-nano/` | Original Arduino IDE sketch (reference only, superseded) |
| SpincoaterPinMap.jfif | `docs/spincoater/` | ODrive S1 J11 connector pinout image (restored to the repo by #77, with a `.gitignore` exception) |
| pi-panel/rmr_bridge.py | `pi-panel/` | Pi touch-panel serial↔WebSocket bridge (+ optional static server, GPIO buttons, status tower, e-stop sense) |
| pi-panel/test_rmr_bridge.py | `pi-panel/` | Unit tests for the bridge's operator panel button rules (issue #218): which client gets `start` / `stop`, loopback detection, config validation. Stubs pyserial and websockets: `python -m unittest pi-panel/test_rmr_bridge.py` |
| pi-panel/rmr_io.example.json | `pi-panel/` | Example GPIO config: buttons + status tower/buzzer + e-stop sense (copy to `rmr_io.json`) |
| pi-panel/rmr-bridge.service | `pi-panel/` | systemd unit to run the bridge on boot |
| pi-panel/99-rmr-serial.rules | `pi-panel/` | udev rules for stable `/dev/rmr-mega`, `/dev/rmr-odrive` and `/dev/rmr-sens` (sensor hub) names, each matched on VID:PID and the board's USB serial; the serials are placeholders the installer fills in (issue #65) |
| pi-panel/requirements.txt | `pi-panel/` | Bridge Python deps (pyserial, websockets) |
| pi-panel/README.md | `pi-panel/` | Pi panel setup guide (OS, venv, udev, kiosk, systemd, buttons, safety) |
| tools/contrast_check.py | `tools/` | WCAG contrast checker for the UI color themes (parses the theme blocks out of both HTML files) |
| tools/build_operator_panel.py | `tools/` | Builds the operator panel in FreeCAD from the layout in `tools/draw_wiring.py` (`OpDisplay`, `OpWindow`, `OpPlate`, `OpControls`, the same numbers sheet 2D draws): the display as a fit-check envelope from the owner's 3D scan of 2026-11-11, the laser-cut front plate (window, 22.3 mm control holes, cradle and frame screw holes), the printed cradle ring that locates the display and the printed bracket that bears on the rear housing and presses the display against the plate (a trapezoid seen from the side: angled struts from the pad plate down past the display's back to feet on the ring, screwed with M3 x 10 into the fitted cradle's inserts at x = +-8, printed to exact contact; no screw in the VESA holes), a 2020 ring on the plate's back edge with two 2020 spines behind the display for a monitor spring arm (VESA 100; joints tapped M5 and drilled, from the box frame's stock; `OpFrameCuts()` is the cut list), and the controls at assumed sizes. Checks the bezel overlap, the acrylic webs, the frame's clearance to the controls, cradle and bracket, that the display's two fans (vents in the rear housing's back face, `OpFans`) stay open with at least 20 mm of free air behind them, and that no two solids overlap, and refuses to save otherwise; writes `CAD/13_control_box/13-10_Operator_panel_v01.FCStd` and `.step`. It also writes each 3D-printed part on its own in print orientation, STEP AP214, and refuses one that does not fit the 256 mm bed of the owner's Bambu P1S (`OpPrintBed`): `13-12_Operator_panel_cradle_left_v01_1pcs_N0.4_PLA.step` and `13-13_Operator_panel_cradle_right_v01_1pcs_N0.4_PLA.step` (PETG, the cradle in two pieces joined by 24 mm half laps on its top and bottom sides, `OpCradleLap`) and `13-11_Operator_panel_bracket_v01_1pcs_N0.4_PLA.step` (PETG). The plate's laser file is `docs/wiring/operator_plate.dxf`, written by `draw_wiring.py` (`OpPlateDxf()`) from the same layout. Run it in the FreeCAD GUI (a headless run writes no colors). Issue #219 |
| tools/build_box_model.py | `tools/` | Builds the control box's 3D block model in FreeCAD from `tools/draw_wiring.py` (frame, plates, panels, `DeckSolids()`), refuses overlapping solids, and writes `CAD/13_control_box/13-00_Control_box_blocks_v01.FCStd` and `.step`. Run it inside FreeCAD; see `docs/wiring/README.md` |
| tools/check_dxf.py | `tools/` | Reads back one or more single-part R12 DXFs, the format `tools/draw_wiring.py`, `tools/build_filter_cartridge.py` and `tools/build_latch_test.py` write (closed polylines for the outline and the slots, circles for the holes, all on layer `CUT`; the reader takes every polyline and circle whatever its layer). The largest polyline is the outline. Checks a web of at least 2 mm from each hole and slot to the outline's bounding box, between two holes exactly, and between a slot and any other cut by their bounding boxes, so it is optimistic at a rounded corner of the outline. Prints one line per file and exits non-zero on a failure. Pass the DXFs as arguments: `python tools/check_dxf.py docs/wiring/deck_upper_plate.dxf`. With no arguments it checks nothing and exits 0 |
| tools/check_nest.py | `tools/` | Reads back a nest DXF, several parts on one sheet (`panels_acrylic_*.dxf` from `tools/draw_wiring.py`), independently of the generator, with `check_dxf.py`'s reader: each outermost closed polyline is a part, a circle outside every part with a smaller concentric circle is a ring and its bore (a loose circle without one is not checked), and each cut belongs to the part whose bounding box holds it. Checks a web of at least 2 mm from each cut to its part's bounding box and to the other cuts of that part, 2 mm between parts, and everything inside the 24 x 18 in sheet (609.6 x 457.2 mm) and the 813 x 457 mm laser bed. Exits non-zero on a failure. Pass the DXFs as arguments; with none it checks nothing and exits 0 |
| tools/check_wiring_pins.py | `tools/` | Checks the Mega pins of `tools/draw_wiring.py` (`DriverPins`, `EndstopPins`, `OtherPins`) against `pins_RAMPS_14_RMR.h`, `pins_RAMPS.h` and `Configuration_adv.h` under `firmware/Marlin-2.1.2.7/Marlin/`, that each pin label is on sheet 1, and that each pin is a wired terminal of the Mega on sheet 2B. Then checks the interface table (issue #276, ADR-0029): no pin in `ReservedPins` collides with a firmware pin, a drawn pin or another reservation, each reservation's state matches the headers, `PiGpio` matches `pi-panel/rmr_io.example.json`, and `docs/wiring/interface.md` is what the generator writes now. Exits non-zero on any mismatch. `python tools/check_wiring_pins.py`, no arguments; `docs/wiring/README.md` says what each check reads |
| tools/layout_study/ | `tools/layout_study/` | The control box packing study of ADR-0010 (2026-10-17). `layout_study.py` places the box's rigid blocks (DIN-rail groups and loose parts, at sizes copied from `tools/draw_wiring.py` into its `Blocks` table) on one or two decks with CP-SAT and scores each layout by wire length (conductors x Manhattan distance between block centers, plus the deck-to-deck rise): `python tools/layout_study/layout_study.py <out_dir>`; only the solver needs OR-Tools, and `Score()` runs without it. `render_study.py` draws each case as deck plans in Tol colors (matplotlib). `results_2026-10-17.json` holds the study's four runs as of that date, on the 13 in box before ADR-0018, so a rerun today does not reproduce it; `layout3b_build.json` holds the build target, layout 3b, kept current, with its rescoring history in its `about` field. `tools/draw_wiring.py` reads `layout3b_build.json` and refuses a block center more than 1 mm from it |
| tools/build_filter_cartridge.py | `tools/` | Builds the filter cartridge (bayonet collar, body, galvanized steel plate), the mask with its ball coupling, and the head-ring reference; checks every part, the fits, the bayonet twist path and the stacking, and writes `CAD/Filter Cartridge/` plus the 0.4 mm-nozzle print set. `MaskHold` picks how the head holds the mask: `plate` (weak magnets to the cartridge plate) or `lobe` (ear magnets under magnets in the head's lobes, a push flange for the head's stepped pushers), written to `Lobe hold/` (issue #230). The body has six roof notches inside the plate's inner edge for the assembly knob (issue #257). The lobe hold mask (`LobeVariant`) has a fourth ear at 270 deg with a pocket for its lab ID tag, a 12 mm TZe tag with a 16x16 Data Matrix read by a camera over the prep towers; the pocket starts outside the push flange, so the pushers never land on the tag (issue #240). Run with `freecadcmd` |
| tools/build_plunger_wedge.py | `tools/` | Builds the screwless plunger clamp for the 150 mL syringe adapter (issues #241, #246): a frame that stays screwed to the acrylic C carriage, keeping today's 29 mm rod channel and 65 mm hole spacing, and a 6 deg wedge slider pushed in by hand that lifts the thumb pad against the carriage and pulls back to free it, locked by a ratchet (a flexure arm on the slider with a tooth in a notched rebate of the frame's guide wall). One hand releases it: pinch the thumb trigger at the slider's back toward the finger ear opposite, and pull back; a curved stop wall in the slider keeps the tooth in the rebate, so the slider stays captive at the open position. Checks the slider against the frame over its stroke, the pad gap when open, the pad thickness range it locks, the rod and pad clearances, the self-locking margin, the ratchet's seat, lock, release and captive margins with the slider's guide float, and the arm's squeeze force, travel and strain (a tapered beam); writes the `10-00_Syringe_adapter_150mL_v06` FCStd, check report and sketch and the `10-03`/`10-04` print STEPs to `CAD/10_dispense/`. Run with `freecadcmd` |
| tools/build_tip_cap.py | `tools/` | Builds the tip cap for the 150 mL syringe (issue #243): an arm that presses a size 00 solid silicone stopper (big end on the tip, small end in a tapered cup) onto the tip end between doses, a yoke with the pivot dowel, a micro servo driving the arm through a lost-motion slot and an over-centre coilover strut (a compression spring from the owner's spring kit on a guide rod in a printed eye and body) that holds it closed and open with the servo limp (every pin, the guide rod included, is a stock dowel pin from the owner's 1.5 to 6 mm pin kit, and the printed parts turn on them directly: no sleeves or bushings), and a bracket that hangs it from the +v shelf rail: a 2020 aluminium post on two corner brackets, the yoke's plate bolted flat to the post's slot with M5 washers between them that set y (x slides along the rail, z along the post; the post's cut length sets the height once, since every run uses the same syringe type). Checks the stopper fit, the seal force and face coverage over tip tolerances, the strut spring (solid length, preload, shear, rod engagement), servo margin and lost motion, the chuck clearance during a dose, clearances over the whole swing (arm, cup, stopper, spring, horn stack, yoke, syringe), the open envelope against the bowl, and that no two solids of the assembled cap share volume beyond the press fits and threads it lists (fasteners modelled except the corner brackets' and the servo's screws); writes the FCStd (the closed and the open assembly as group trees), STEP files in print orientation, the whole assembly with hardware, bracket and machine references as `_assembly.step` (closed) and `_assembly_open.step` (open, the bowl at the dispense pose), check report and sketch to `CAD/10_dispense/` (`10-10_Tip_cap_v03`, prints `10-11` to `10-17`). The syringe is measured (2026-11-24); the machine dimensions are photo estimates. Run it in the FreeCAD GUI (`freecad.exe` with a macro that runs it) for the colours and group tree in the assembly STEPs; `freecadcmd` writes them flat and grey |
| tools/build_belt_elevator.py | `tools/` | Builds the belt drive of both storage towers (issues #267, #282, #300; ADR-0024, ADR-0028) on the storage interface (`tools/stowage_interface.py`, revision C): one rigid belt tower per elevator pair, each a 17HS08 on a home-built 50:1 dry worm stage (McMaster 57545K633 steel worm, 4037N133 nylon wheel = KHK PG1-50R1, its drive 608s in 6061 carriers) turning one GT2 loop on a 30T drive pulley, one column on the rising run and the other on the falling run. v4 (layout D1, #300): the library holds 44 masks and the cartridge tower 42. Library (A, B, U axis): a 6061 tube spine with a fin and a solid foot between the columns, a 20T top idler on an M5 axle in two 6061 cheeks, two MGN12H blocks per carriage, steel pad parts and a bias bar on carriage A, the library beam cables inside the tube and out of the foot's +x face. Cartridge (C, D, I axis): a 3/4 in steel tube spine on a saddle in the wedge between the tubes, the 30T drive on D's run and a 20T idler on C's run at the bottom, MGN7H blocks, everything rigid inside x 253.5 (the control box's slide band). A 2 x 37 steel StorageTie through the C-D gap braces both tops in x. Checks every part at 13 states per tower against the interface's keep-ins, cable routes and the head's swept volume (#278 tiers, ring-floor union, loaded from `tools/build_stowage_interface.py`), plus the travel sweep, stack zones, D's drop path, the worm stage (the S2 stall under KHK's rating itself with the 30T drives; the wheel is still inspected after any stall or crash; the U and I drivers at 0.5 A, the owner's decision of 2026-11-28), belt preload, bias, S1/S2/S3 per member with creep, a Joints section, and that every cable tie point sits on a modelled support (the screw-down tie bases and the riser tie post are modelled; `tools/build_stowage_interface.py` checks the tie spacing). Writes `15-10_Belt_elevator_v04.FCStd`, `_assembly.step` and `_checks.txt` and one STEP per printed, cut or steel part (`15-11` to `15-49`, named by `PartFiles` with count and process, as in `docs/layout/CAD_NAMING.md` group 15) to `CAD/15_storage_towers/` (design revision v20261128-E). Run with `freecadcmd` |
| tools/build_head_interface.py, tools/keepout_table.py, tools/keepout_host_test.py | `tools/` | The gantry head and dispense interface (issue #274, ADR-0023; prose in `docs/head/INTERFACE.md`): `build_head_interface.py` builds the Gripper-A and Gripper-B envelopes, the obstacles and the keep-out zones, runs the reference gate's test vectors and the checks, and writes `CAD/16_head_interface/` (run with `freecadcmd`). Through `keepout_table.py`, which needs no FreeCAD, it also writes the zone table to `keepout_zones.h`, to the RMR-KEEPOUT block of both UIs and to `ui/tests/keepout-vectors.json` (#285, gotcha 30). `keepout_host_test.py` compiles the firmware's `keepout_core.h` with a host C++ compiler and runs those vectors |
| tools/build_lid_diffuser.py | `tools/` | Builds the UV lid's argon diffuser (issue #251) as two ASA parts printed by FFF without supports, sized for the free centre of the lid's 3 x 3 LED grid (30 mm pitch, 1/16 in acrylic plate, 22.8 mm centre hole, measured 2026-11-24): a cup above the plate (29 mm across, inside the square the heatsinks leave free) with a PC4-M10 push-in fitting for 4 x 2 mm PTFE in its flat top, and a face part below it, a 1.5 mm knurled disc with 30 holes of 1 mm and a 45 deg mushroom baffle, whose threaded spigot rises through the existing centre hole and screws into the cup, clamping the plate (a printed 90 deg thread, pitch 2, built as a ruled loft because FreeCAD's helix sweep failed). Checks the room on the plate, the fits and walls, that the thread meshes, holds and unscrews (with a control), the gas path from the tap to every hole, the baffle cover, the flow numbers, the LED shading on a 220 mm substrate and every down-facing surface in print pose against 45 deg (with a control); writes the print STEPs (`11-11`, `11-12`), `_assembly.step`, the FCStd, `_checks.txt` and `_section.png` (stem `11-10_Lid_diffuser_v02`) to `CAD/11_spin_coater/`. The LED cutout size and the gap to the substrate are assumed. `tools/draw_lid_diffuser.py` draws the earlier concept sheet in `docs/spincoater/`, which predates the measurements |
| tools/build_basin_no_argon.py | `tools/` | Removes the floor-fed argon channel from the spin coater's catch basin (issue #251), which the lid diffuser replaces: it cuts the basin's source STEP with a half-plane through its axis clear of the argon path, revolves that profile 360 deg and cuts the four underside pockets again, so the wall and floor where the rib was match the rest of the bowl. The source is the STEP as committed at `SourceCommit`, read through git, so a rerun gives the same result whatever is in the working tree; the SolidWorks part `11-01_Catch_basin_242mm_v01.SLDPRT` is not touched and still carries the channel. Writes `CAD/11_spin_coater/11-01_Catch_basin_242mm_v01_1pcs_N0.6_PET-CF.STEP` with `_checks.txt` and `_sections.png`, and refuses to write anything when a check fails. Run with `freecadcmd` |
| tools/build_mask_stowage.py | `tools/` | Lays out the mask stowage: a library of bare masks in two piles in the strip left of the control box, searched layer by layer in any order, two prep towers on the control box lid where a mask is armed with a cartridge, stamped from and stripped, the fresh-cartridge column C raised by the I axis (formerly the filter feeder) and the spent bin D, with the lobe hold mask and cartridge from `tools/build_filter_cartridge.py`. Checks a coarse head envelope at every pick pose, the elevator sweep, fixture overlaps, the transit height, the footprints (the masks' label ears included, issue #240), the X and Y reach, the Z range and D's capacity; simulates the search (moves per layer) for a few device recipes; writes `CAD/15_storage_towers/15-00_Mask_stowage_v01` (`.FCStd`, `_checks.txt`, `_sketch.png`). Run with `freecadcmd` |
| tools/stowage_interface.py, tools/build_stowage_interface.py | `tools/` | The storage towers interface (issue #275, ADR-0024; revision C for belt elevator v4, #300, ADR-0030): `stowage_interface.py` holds every number the storage generators share (frame and machine transform, column axes, faces, travels, provisional pitches, mask and cartridge geometry, transit faces, keep-ins per owner, state rules, the Gripper-B envelope from #274, cable routes and pigtails, pins, the box lid rule), each with its source, and imports nothing from FreeCAD; part generators read it and never redefine its values, which change only through the storage lead. `build_stowage_interface.py` builds `CAD/15_storage_towers/15-01_Stowage_interface_v01_envelope_ref.step` (one solid per keep-in and payload zone and the head's swept volume) and `15-01_Stowage_interface_v01_checks.txt`: the mask and cartridge numbers against `build_filter_cartridge.py`, overlaps, the strip and lid bounds, the head against every keep-in, the driver vents, the cable routes (revision C: every cable's path and tie points, `CablePaths` and `CableTies`, with the tie spacing, each tie base's clearance to the other kind of route and the plan crossings checked), and today's `build_belt_elevator.py` and `build_mask_stowage.py` against the interface (the mismatch report). `docs/storage/INTERFACE.md` is the interface in prose and tables. `tools/draw_wiring.py` (`StorageCrossCheck()`) reads UL's and ULM's place and the motor connector from `stowage_interface.py` and fails on a difference (issue #277, ADR-0031). Run with `freecadcmd` |
| tools/enclosure_interface.py, tools/build_enclosure_interface.py | `tools/` | The enclosure interface (issue #332, ADR-0032): `enclosure_interface.py` holds every enclosure number with its source and a tag (MEAS, CAD, PHOTO, ASSUMED, PROVISIONAL, INTERFACE, DERIV) and imports nothing from FreeCAD, the owner's gantry tape readings of 2026-12-03 among them (#348: frame X and width, `XZeroShift`, the side 2040s, `SyringeTowerTop`, `YStepperOverhang`; `FootH` 0: no feet, owner 2026-12-03); it reads the head numbers from `build_head_interface.py` (parsed), the storage numbers from `stowage_interface.py` and the control box's from `draw_wiring.py`, never retyping them. `build_enclosure_interface.py` loads the head generator, builds `CAD/17_enclosure/17-00_Enclosure_interface_v01_envelope_ref.step` (skin zones, chases, collars, tent, openings, pass-throughs, the sensor and valve envelopes, the gantry members and side 2040s as reference and every keep-in, the Y steppers included) and `17-00_Enclosure_interface_v01_checks.txt`; a failed check that rests on an ASSUMED, PHOTO or PROVISIONAL value is reported OWED with the measurement that settles it, a clash no pending measurement can remove is a CONFLICT that names its issue and is listed at the top of the report, and only a FAIL exits non-zero. `docs/enclosure/INTERFACE.md` is the interface in prose and tables. Run with `freecadcmd` |
| tools/build_enclosure_tent.py | `tools/` | The enclosure's softwall tent (issue #344, ADR-0032), from `tools/enclosure_interface.py` with no number redefined; it loads `tools/build_enclosure_interface.py` for its keep-ins and air model. Builds the four outboard 2020 posts from the bench, each tied to the gantry's corner post at the bench and 10 under the Y steppers' band; the 2020 roof ring and a roof cross bar right of the outlet that carries its grille frame and backs F-STO's left zip; 30 cast corner brackets; the film cover as one sealed bag of nine taped panels (four walls, the roof, the F-SYR flap and the L-shaped F-STO flap) with flanges onto the front top member, the front and rear chase caps, skirts inside the side skins, two-way zips and hook-and-loop strips; and the outlet's printed grille frame and clamp ring. Checks the flat patterns against the cover in place, the openings against the interface, every part against the head, syringe block, lids, storage, Y steppers, box and frame (free film 25, rigid parts and held film 10), the roof's sag, the open flaps against the prep towers and the P-ULM hand path, the outlet's free area through the interface's stack model, the 2020 nest and the film nest, and reads the DXF back. Writes `CAD/17_enclosure/17-30` to `17-43` (see `CAD/`). Run with `freecadcmd` |
| tools/build_latch_test.py | `tools/` | Builds the combo-pile latch test (three test masks with latch-magnet pockets, a pull tool standing in for the Gripper-B ring face, a pile seat, the acrylic base DXFs) from `tools/build_filter_cartridge.py`'s geometry, checks it, and writes `CAD/Filter Cartridge/Latch test/`; the test procedure is that folder's `README.md`. Run with `freecadcmd` |
| tools/build_cartridge_jig.py | `tools/` | Builds the filter cartridge assembly jig (issue #253) and the knob that turns the body (issue #257) from `tools/build_filter_cartridge.py`'s geometry. The jig is a bench base that holds the collar by its six rim notches (the spanner's teeth), with a bore open under the CNT area. Black OPEN and LOCK marks, 22 deg apart, sit on it outside the knob, one pair per bayonet lug, with CNT DOWN and PLATE UP reminders. The knob's six pegs go into the body's roof notches, and its lip shields the steel plate's edge. It has a dished top and a tapered grip rib whose ends are the pointer, and it prints upright without supports. Marks and text are flush black inlays, written as `_White` and `_Black` STEP pairs for a two-color Bambu P1S with an AMS. Checks the collar fit, the body and knob along the twist and on the lug tops, that OPEN is the only drop position, the pegs driving the body, the knob's clearance to the plate and filter, the bed plane, the screw heads, and the inlays. Writes `CAD/Filter Cartridge/Assembly jig/`; the assembly steps are that folder's `README.md`. Run with `freecadcmd` |

## What's Left To Do

### Gantry / Marlin
- [ ] Confirm DIP switch settings on ALL TB6600 drivers (verify 1600 steps/rev = 1/8 µstep on all drivers)
- [x] ~~Wire and assign lid servo GPIO~~ (pin 6, SERVO1_PIN enabled, 0–180° no clamp)
- [x] ~~Choose and wire solenoid valve pin~~ (pin 42, current active-HIGH module on the 3.3 V buck rail — the original Bestep active-LOW part was replaced, see gotcha #13)
- [x] ~~Wire UV lamp relay~~ (pin 4, current active-HIGH module on the 3.3 V buck rail — see gotcha #13)
- [x] ~~Enable DIRECT_PIN_CONTROL for M42~~ (Configuration_adv.h, plus M42.cpp patch for timer-hijack bug)
- [ ] Write production G-code sequences for the actual robot workflow (use UV_ON/UV_OFF labeled macros — see gotcha #13)
- [ ] Bench-verify the solenoid valve relay with actual gas connection (UV lamp already visibly confirmed)
- [ ] **Bench (issue #131), UV lamp unplugged:** after `M42 P4 S1` + `M42 P42 S1`, both relays must drop on `M112`, drop on an opened E-stop (`MOTOR POWER LOST`) and stay off when it closes again, and stay off through a board reset. Then the #61 check: does the Mega stay powered over USB with the main switch off? If so, the fix covers #61 only if pin 43 also sees the main switch. If a module pulls in during the bootloader window, fit a pull-down on its IN
- [ ] Wire the lid-closed microswitch (pin 39, COM→GND, NO→39, actuated at the 115° closed angle) and re-enable `UV_LID_INTERLOCK` — disabled 2026-09-17 because without the switch it refused every UV-on (gotcha #15)
- [x] ~~Test each axis individually after first flash (direction, distance, endstop logic)~~ — all axes verified, directions corrected
- [x] ~~Determine if `DISABLE_OTHER_EXTRUDERS` needs to be commented out~~ (N/A — only 1 extruder now)
- [x] ~~Calibrate servo angles for gripper open/close positions~~ (90° closed, 170° open)
- [x] ~~Set actual travel limits~~ (X=770, Y=200, Z=186, I=343, J=295, K=125 — matching `Configuration.h:1741,1743,1745`)
- [x] ~~Add Z endstop if repeatable Z homing is needed~~ (Z endstop on pin 40 via Z_STOP_PIN)
- [x] ~~Tune feedrates and accelerations~~ (tested, production values set)

### Spincoater — Benchtop Testing (Nano RP2040) — RETIRED, hardware no longer in the machine
The two open items at the bottom of this list have been re-issued against the Marlin path in the section below; they still matter there.
- [x] ~~PlatformIO project setup~~ — targeting nanorp2040connect
- [x] ~~Parameterized spin commands~~ — SPIN, START, SET, STATUS, STOP, HOME, SETHOME
- [x] ~~Real-time telemetry~~ — RPM + position via ODrive `f 0` command
- [x] ~~Absolute degree display~~ — degrees from SETHOME datum on circular dial
- [x] ~~E-stop works mid-cycle~~ — checkStop() in all blocking loops
- [x] ~~Homing vs Set Home separation~~ — HOME preserves datum, SETHOME resets it
- [x] ~~Web Serial dashboard~~ — SpincoaterDashboard.html v2.5
- [x] ~~Welford's online algorithm~~ — replaced float array with O(1) streaming stats
- [ ] Verify dial behavior after multiple consecutive spin cycles
- [ ] Long-duration stability test (>60s cycles)

### Spincoater — Marlin/Mega Integration
- [x] ~~**Hardware:** Move J endstop from pin 17 to pin 23~~ — `J_MIN_PIN` updated in pins file
- [x] ~~**Firmware:** SPINCOATER feature flag, spincoater.h/.cpp, M750/M751/M752/M753~~ — all implemented
- [x] ~~**Dashboard:** Merge spincoater panel into RMR_Controller.html~~ — RPM gauge, dial, stats, params all integrated
- [x] ~~**Hardware:** Wire Serial2 (pins 16/17) to ODrive J11~~ — TX2→J11 pin 4, RX2→J11 pin 3, GND, 5V
- [x] ~~**Test:** Flash updated Marlin, verify `G28 B` with J endstop on pin 23~~ — pass
- [x] ~~**Test:** Verify `M119` shows J endstop correctly on new pin~~ — pass
- [x] ~~**Test:** M753 UART diagnostic~~ — ODrive responds with Vbus voltage (24.07V), 11 bytes in 4ms
- [x] ~~**Test:** `M750 S3000 D10 A5 C1 H1` — first integrated spin cycle~~ — pass
- [x] ~~**Debug:** AVR `println()` sends `\r\n`, ODrive expects bare `\n`~~ — fixed with `print()` + `write('\n')`
- [ ] **Test:** M751 (set home) and M752 (index home) standalone — note M752 now **rotates the chuck** back to the datum (gotcha #26)
- [ ] **Test (bench, issue #40):** M112 during M750 at ≥3000 RPM. The mechanism changed in `b81c8a1` — it is no longer "via idle() processing". Confirm (a) the kill is dispatched within one poll interval from the RX path, (b) the ODrive receives IDLE and the chuck **FREEWHEELS** to a stop (no braking — no confirmed brake resistor), (c) the board is dead afterwards and only a reset/reconnect recovers it, (d) on reboot `startupSafetyDisarm()` fires. The datum is LOST across this reset (issue #54)
- [ ] **Test:** Spincoater telemetry, phase indicator and stat cards in **both** `RMR_Controller.html` and `RMR_Touch.html` — including the failure tokens (see gotcha #17 and issue #47)
- [ ] **Test:** dial behavior after multiple consecutive spin cycles — re-issued from the retired Nano list; it exercises the whole-turn datum normalization (gotcha 20) over many cycles, and the accumulator ceiling in **Bench findings** sets how many
- [ ] **Test:** long-duration stability (>60 s cycles) — re-issued from the retired Nano list
- [ ] Write production G-code sequences with spin coating steps

### Spincoater — merged 2026-09-14 (PR #106); bench verification outstanding
The stack (#38 → #58), #70 and #76 are in `main`. The August bench sessions verified #71, #72 and #76 on hardware, #51's Task 6 (except Step 6.4) and #57's Task 8 (results in `RUN_SHEET.md`), and T3; #56's honest-failure test (T5) is held by the owner. T3 is the physical-mark check: mark the chuck, `M752`, `M751` (photograph the mark), `M750 S1000 D10 A3 C3 H0`, `M752`, with no Mega reset in between; the mark must return within the 1.08° settle tolerance. It passed on 2026-08-19 with `HomeSettleErr=0.22 deg`. **The merged firmware was first flashed on 2026-09-17**, as the #123 build with `UV_LID_INTERLOCK` disabled (`M115` read `Sep 17 2026 20:48:52`); the only firmware change since is a comment. No run-sheet task has been repeated on it yet.
- [ ] **Repeat run-sheet Tasks 5, 6 and 8 on the merged firmware** — the consolidation re-plumbed the measure-phase result (`MeasureResult`) and added `safeStop()` ahead of `emergencyStop()` in `kill()`; then one `M750 S1000 D10 A3 C3 H1` and one T3 physical-mark check
- [ ] **Bench: a Process Sequencer Stop during the measure phase** must print `STATE:STOPPED` + `OK: ABORTED` and leave the board alive — the `M410` abort path has never run on hardware
- [x] ~~**Port the E-axis syringe moves** in `fullcode.gcode`, `LayerCycle.gcode`, `LayerCycle.segments.gcode`, `RMR_SegmentRunner.html` and `SpinCoatUVCure.gcode` to `G91` / `G1 C…` / `G90`~~ — archived instead, #173, 2026-10-20: the five files and their two tests are in `archive/e-axis-programs/`, reference only (gotcha #1 is why)
- [ ] Decide #73 / #78 / #83 / #84 (superseded — redo on the current UI, see below). The 19 August PRs merged via #106 were closed on 2026-10-01
- [ ] T5 / run-sheet Task 7.4–7.7 — **held by the owner**, deliberately
- [x] **#46 answered and closed (2026-10-11).** The 2026-08-13 bench session showed the encoder is index-referenced modulo one turn (**Bench findings**), and PR #71's whole-turn normalization is built on that. `M754` dumps the encoder configuration over Serial2 if it ever needs re-checking
- [ ] #45 boot runs the link only; `_frameValid`; `M751` refused until `M752`; `M752` with no datum ends `OK: FRAME_REFERENCED` (`docs/adr/0026`): merged 2026-12-02 (PR #328), **bench steps outstanding** (that PR's Testing section)
- [ ] #132 a motor-power loss clears the frame and the link, voids an index search in progress, and `M750 H0` warns while the frame is unreferenced (`docs/adr/0026`): firmware built, **bench steps outstanding** (`docs/bench/RUN_SHEET.md` Task 17; its step 17.1 decides whether a loss must clear the datum too). Needs the pin-43 aux contact wired. Then #80, #54 in that order
- [x] ~~#47 UI serial contract~~: fixed 2026-10-20, PR #178. `ERR:`/`OK:` by message class (from #84), the `STATE:` keys for `HOME_SETTLE` / `MEASURE_LINK_LOST` / `DECEL_LINK_LOST` / `DECEL_STALL`, `WARN:` lines in a warning row, an `OK: ABORTED` phase, stat cards blanked per cycle, the Home card driven by `HomePos`, and the dead `INDEX_SETTLE` / `INDEX_FOUND_INSTANT` keys removed, in both UIs. Still open: DISAGREE row J (the diagnostic `DATA:` keys reach only the console), which no issue tracks now that #47 is closed
- [x] ~~#48 Program Runner wait-for-ok is defeated by auto-report `M114` `ok`s~~: fixed 2026-10-20 (PR #179): an ok ledger gives each ok to the command that earned it. It was redone on the current files, since PR #83's ledger had been excluded from the consolidation for rebuilding the connection layer September rebuilt differently. Still open: #78's M115 identity check, then a decision on whether #73's reconnect logic adds anything to the September device-lost handling
- [x] **Reset (M999)** button in both UIs: the owner decided on 2026-10-11 to remove it, since it cannot recover from M112 (gotcha #6). The removal is #133
- [x] `DispenseCureDemo1.gcode` stays deleted (owner decision 2026-10-11). It went in #106 because of its stale active-LOW UV polarity; `4ef31d7` has the last copy
- [ ] #54 datum is RAM-only, lost on every reset — no EEPROM persistence (gotcha #19)
- [x] #55 the latching >1-turn guard — replaced by whole-turn normalization (PR #71, gotcha 20); issue closed. **Never fix a datum problem by restoring automatic re-datuming** — that self-healing *was* bug #41 (`docs/adr/0002`)
- [ ] #52 post-spin homing design review — #46's answer is in, so it is no longer blocked
- [ ] #53 gripper servo shudder — bench diagnosis first
- [x] ~~#49 elastomer-dependent dispense volume and UV cure time in the touchscreen GUI — extend `RMR_Touch.html`; **no new GUI**~~ — closed 2026-10-20: the Process Sequencer and the Run Log device presets carry these per material. Note #88's named recipes lived in `RMR_SegmentRunner.html`, now archived in `archive/e-axis-programs/`, so they are not in the two UIs
- [ ] **Run Log (merged as PR #109, 2026-09-14):** verified only in a browser against a fake Marlin (Controller + Touch) and by `ui/tests/runlog*.test.mjs` — run one real layer with logging armed and check the dispense/spin/cure times against the console; open an exported `.xlsx` in Excel (formulas recalc on load); pick a save folder on the bench laptop (e.g. the Z: share) and confirm the three files update. Pi-bridge persistence (a shared log across screens) is designed in `ui/RUN_LOG_PLAN.md` §4 but not built — the Pi is not in service

**Open questions only the bench or the owner can answer:** is a braking resistor fitted on the S1 (determines whether active braking on e-stop is ever viable)? Which end supplies J11 logic power (this file vs `PIN_MAP.md` disagree)? (Answered since: the datum is in effect a fractional offset from the index mark. `_homePos` is stored in absolute turns, but whole turns are dropped before every settle (gotcha 20), which matches the `DEG` maths, `fmod((pos − _homePos) × 360, 360)`.)