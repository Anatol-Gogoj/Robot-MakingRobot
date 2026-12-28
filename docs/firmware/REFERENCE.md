# Firmware reference

Hardware, pins, configuration, patched files, G-code and build.

Until #590 this text was part of `claude.md`. Gotchas are in [`GOTCHAS.md`](GOTCHAS.md). Paths that start with `src/` are relative to `firmware/Marlin-2.1.2.7/Marlin/`.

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
| I | A | Cartridge tower | 2 | 9 | 12 | 666.667 | Columns C (up) and D (down) on one GT2 30T belt on a 50:1 worm, 1.2 mm per motor turn, 800 steps/rev (1/4 µstep, #393). Homes to I_MAX on beam CB1, only on a G28 naming A; moves only after `G28 A` and `M758 A` (gotcha 31). Was the Filter Feed |
| K | C | Syringe | 13 | 19 | 20 | 1600 | 1 mm/rev lead screw — homeable linear axis (AXIS6_NAME='C', was E0 extruder). Homes to MIN, `INVERT_K_DIR true` |
| J | B | Syringe Height | 21 | 22 | 31 | 320 | 5 mm/rev lead screw — homeable linear axis (AXIS5_NAME='B') |
| U | U | Library tower | 37 | 41 | 49 | 666.667 | Columns A (up) and B (down) on one GT2 30T belt on a 50:1 worm, 1.2 mm per motor turn, 800 steps/rev (1/4 µstep, #393). Homes to U_MAX on beam A, only on a G28 naming U; moves only after `G28 U` and `M758 U` (gotcha 31). `INVERT_U_DIR` UNCONFIRMED |
| — | — | Spincoater | — | — | — | — | ODrive S1 on Serial2 (pins 16/17) — M750/M751/M752/M753 |

**Steps/mm formula:** (motor_steps_per_rev × microstepping) ÷ linear_travel_per_rev
- Belt axes: 200 × 8 ÷ 28mm (GT2 × 14 teeth) = 57.14 steps/mm
- 5 mm lead screw axes: 200 × 8 ÷ 5mm = 320 steps/mm
- 1 mm lead screw (syringe): 200 × 8 ÷ 1mm = 1600 steps/mm
- Storage towers (I, U) at 1/4 step: 200 × 4 ÷ 1.2 mm = 666.667 steps/mm (owner 2026-12-05, ADR-0034; the 7-axis AVR stepper ISR budget is about 23.3 kHz, and 1/8 step at 20 mm/s would need 26.7 kHz)

### Limit Switches
- X endstop: pin 3 (X_MIN, hardware interrupt capable)
- Y endstop: pin 14 (Y_MIN)
- Z endstop: pin 40 (Z_MIN — moved from pin 18/TX1 due to EMI sensitivity)
- I endstop (cartridge tower): pin 15 (I_MAX, RAMPS Y+ header), C's stack-top beam CB1 (ADR-0033), an IR break-beam: broken = LOW = triggered, `I_MAX_ENDSTOP_INVERTING true`. Homes to MAX. C's second beam CB2 is on pin 47 (`RMR_BEAM_C2_PIN`): no endstop, read only by `M757`.
- U endstops (library tower, #393): beam A on pin 57 (A3, U_MAX, column A's stack top) and beam B on pin 58 (A4, U_MIN, column B's stack top), break-beams like CB1 (`U_MAX_ENDSTOP_INVERTING`, `U_MIN_ENDSTOP_INVERTING` true). U homes to MAX; beam B stops a -U move only while the endstops are on, that is during `G28` (gotcha 31).
- J endstop (Syringe Height): pin 23 (J_MIN, moved from pin 17/TX2 to free Serial2 for ODrive)
- K endstop (Syringe): pin 63 (A9, AUX-2 header) — homes to MIN (fully-open / retracted end). Converted from E0 extruder; NO switch, `K_MIN_ENDSTOP_INVERTING true`, `INVERT_K_DIR true`.
- K max endstop (Syringe, C_MAX): pin 64 (A10, AUX-2 header) at the fully-pushed end (ADR-0023, #284, pin table #276). Same switch logic as K_MIN: NO switch, `USE_KMAX_PLUG`, `K_MAX_ENDSTOP_INVERTING true`. K homes to MIN and `ENDSTOPS_ALWAYS_ON_DEFAULT` is off, so C_MAX is reported by `M119` and stops nothing: it is no hard limit on a +C dispense, the soft endstop `K_MAX_POS` is. Making it stop an over-push needs `M120` around the dispense or always-on endstops (every axis, the EMI-prone Z switch too, gotcha #9), a decision not taken in #284.
- Z crash switch (Gripper-B ring float, #446, #447): pin 66 (A12, AUX2_09, `RMR_Z_CRASH_PIN`). Not an endstop: an NC switch, A12 to 0V-S with the internal pull-up, closed = LOW = no crash, open or a broken lead = HIGH = crash. `Z_CRASH_SENSE` reads it in the 1 kHz temperature ISR with its own debounce, compiled only with `RMR_HEAD_GRIPPER_B` and `RMR_Z_CRASH_FITTED` (#636, off: no switch is fitted, and A12 is not read) (gotcha 32). Input network at the Mega (control box lead): A12: 4.7 k to +5 V, 10 nF to 0V-S at the pin, 470 ohm in series from the field terminal; open-to-HIGH about 0.04 ms (worst case 0.46 ms with the internal pull-up alone, if the 4.7 k is missing). Shielded twisted pair with the drain at the box end only (gotcha 9). Not yet drawn on the wiring sheets.

Switch type (the switches; the four storage beams are open-collector receivers with the same logic): normally-open, wired common→GND, NO→signal pin. Internal pullups enabled via `ENDSTOPPULLUPS`. Logic: untriggered=HIGH, triggered=LOW, `*_ENDSTOP_INVERTING true`.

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
- **UV lamp time limit and lid (issue #567):** the firmware turns the lamp off after `UV_LAMP_MAX_ON_S` (600 s) on, whoever turned it on, and before the lid opens (gotcha 33).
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
| 2 | X_MAX_PIN | I STEP (cartridge tower) | X_MAX_PIN → -1 |
| 9 | FAN (MOSFET_B) | I DIR (cartridge tower) | MOSFET_B_PIN → -1 |
| 12 | PS_ON_PIN | I ENABLE (cartridge tower) | PS_ON_PIN → -1 |
| 13 | LED_PIN | E0 STEP (Syringe) | LED_PIN → -1 |
| 15 | Y_MAX_PIN | I_MAX endstop (beam CB1, cartridge tower) | Y_MAX_PIN → -1 |
| 19 | Serial1 RX / Z_MAX | E0 DIR (Syringe) | Z_MAX_PIN → -1, OK if Serial1 unused |
| 20 | I2C SDA | E0 ENABLE (Syringe) | OK if I2C unused |
| 21 | I2C SCL | J STEP (Syringe Height) | OK if I2C unused |
| 16 | Serial2 TX | ODrive S1 UART TX | J endstop moved from pin 17 to pin 23 |
| 17 | Serial2 RX | ODrive S1 UART RX | Was J_MIN_PIN, now Serial2 RX for spincoater |
| 37, 41, 49 | LCD beeper, encoder, SD detect (AUX-4, AUX-3) | U STEP, DIR, ENABLE (library tower, #393) | OK while no LCD or SD card is fitted |
| 57, 58 | AUX-1 (A3, A4) | U_MAX beam A, U_MIN beam B (#393) | plain GPIO on this build |
| 47 | AUX-4 | C's beam CB2, read by `M757` (`RMR_BEAM_C2_PIN`, #393) | plain GPIO on this build |
| 15, 57, 58, 67, 69 | Y+ header, AUX-1 (A3, A4), thermistor inputs (A13, A15) | only with `RMR_X1P_TOWER` (#638, off): elevator home, fork switch A, deck sensor's receiver, deck sensor's light (an output), fork switch B | plain GPIO on this build |

**Warning:** Pins 19/20/21 conflict with Serial1 and I2C. Pin 18 (Serial1 TX) is now free after Z endstop moved to pin 40, but pin 19 (Serial1 RX) is still occupied by E0 DIR. If an I2C device (LCD, sensor) or a second serial device is ever added, those motors must be rewired to free GPIOs. Pins 16/17 are now occupied by Serial2 (ODrive S1 link).

### Key Configuration.h Settings
```
MOTHERBOARD              BOARD_RAMPS_14_RMR
EXTRUDERS                0           (no extruder — syringe is now the K linear axis)
AXIS4_NAME               'A'         (G-code letter for I axis — cartridge tower, #393)
AXIS5_NAME               'B'         (G-code letter for J axis — Syringe Height)
AXIS6_NAME               'C'         (G-code letter for K axis — Syringe; AXIS6_ROTATES OFF = linear)
AXIS7_NAME               'U'         (G-code letter for U axis — library tower, #393)
I_DRIVER_TYPE            A4988       (cartridge tower — linear axis; the hardware is a TB6600 at 1/4 step)
J_DRIVER_TYPE            A4988       (Syringe Height — linear axis)
K_DRIVER_TYPE            A4988       (Syringe — linear axis, was E0 extruder)
U_DRIVER_TYPE            A4988       (library tower — linear axis; the hardware is a TB6600 at 1/4 step, #393)
TEMP_SENSOR_0            0           (disabled — no heaters)
EXTRUDE_MINTEMP          0           (moot with EXTRUDERS 0 — auto-undef'd, no E axis)
NUM_SERVOS               2
DEACTIVATE_SERVOS_AFTER_MOVE  enabled (anti-jitter, 2s hold)
SERVO_DELAY              { 2000, 2000 }
X_HOME_DIR / Y_HOME_DIR  -1          (home to min endstop)
Z_HOME_DIR               -1          (home to Z_MIN endstop, pin 40)
I_HOME_DIR                1          (home to I_MAX, beam CB1 on pin 15; only on a G28 naming A, #393)
U_HOME_DIR                1          (home to U_MAX, beam A on pin 57; only on a G28 naming U, #393)
J_HOME_DIR               -1          (home to J_MIN endstop, pin 23 — moved from 17 to free Serial2)
K_HOME_DIR               -1          (Syringe homes to K_MIN endstop, pin 63 — fully-open end)
K_MIN_POS / K_MAX_POS    0 / 125     (travel capped at 125 mm; screw measures ~135 mm full stroke; 1 mm/rev lead screw)
I_MAX_POS / U_MAX_POS    195.242 / 225.877 (pad C's and pad A's travel, Travel I and U of tools/stowage_interface.py; MIN 0)
Z_SAFE_HOMING            disabled    (Z homes first via HOME_Z_FIRST)
Z_HOMING_HEIGHT          0           (no Z clearance move in G28: +Z is down here, #367; Z_AFTER_HOMING undefined)
HOME_Z_FIRST             enabled     (in Configuration_adv.h)
Homing order             Z → [lid open] → Y → J → [gripper close] → X → U → I → K; U, I (A) and K (C) only when the G28 names them  (G28.cpp patched, ADR-0023, #364, #393)
INVERT_Z_DIR             true        (verified by physical test)
INVERT_I_DIR             true        (UNCONFIRMED for the cartridge tower: verified only for the retired Filter Feed, #393)
INVERT_J_DIR             true        (verified by physical test)
INVERT_K_DIR             true        (Syringe — flipped vs old E0 so -C homes toward open; VERIFY on first test)
INVERT_U_DIR             false       (UNCONFIRMED, #393: +U must raise column A)
```

### Motion Parameters
```
Max Feedrate (mm/s):     X=400  Y=333  Z=50  I(A)=20  J(B)=50  K(C)=8  U=20
  (mm/min equivalents):  X=24000 Y=20000 Z=3000 A=1200 B=3000 C=480 U=1200 (UI slider caps)
Max Acceleration (mm/s²): X=500  Y=200  Z=100  I(A)=50  J(B)=50  K(C)=500  U=50   (towers: the storage lead's layer-time model, provisional)
Steps/mm:                X=57.14 Y=57.14 Z=320 I=666.667 J=320 K=1600 U=666.667
Travel limits (mm):      X=770  Y=200  Z=186  I=195.242  J=295  K=125  U=225.877   (Gripper-A; Y max 200 only at X>=350, else 150)
Homing feedrates (mm/s): X=50  Y=50  Z=15  I(A)=10  J(B)=25  K(C)=5  U=10
Homing bump (mm):        X=5   Y=5   Z=10  I=0     J=2   K=2   U=0   (towers: one approach, no bump, gotcha 31)
Homing bump divisor:     X=2   Y=2   Z=4   I=4     J=4   K=4   U=4
ENDSTOP_NOISE_THRESHOLD  7     (max — required for EMI rejection on Z)
```

**Limits per head (#542).** `RMR_HEAD` in `Configuration_adv.h` selects them. G-code X and Y mean the head's vertical axis; the carriage is where Gripper-A's axis reads today.

| | Gripper-A | Gripper-B (selected, #636) |
|---|---|---|
| X (mm) | 0 to 770 | 16 to 770 |
| Y (mm) | 0 to 200 | 0 to 170 |
| Z (mm) | 0 to 186 | 0 to 40, first day only (#222) |
| G-code less carriage (`RMR_HEAD_X_OFFSET`, `RMR_HEAD_Y_OFFSET`) | X 0, Y 0 | X 0, Y 0 |
| X and Y after `G28` | 0, 0 | 16, 0 |
| Lid, spin and index search need Z at most (`RMR_LID_CLEAR_Z`) | 0.5 | 0.5, first day only (#222) |

- Gripper-A's limits stand in `Configuration.h`. Gripper-B's stand in the block after `RMR_HEAD` in `Configuration_adv.h`, which replaces them: `Configuration.h` is read before `RMR_HEAD` exists.
- Gripper-B's numbers are for the head on its own collar, as it hangs now. They are assumed until they are measured on the machine: the place of the head against the column (0 and 0, good to about 2 mm), the X switch, and the Z limit.
- With the syringe at today's place Gripper-B has one more limit, which is no soft endstop: left of X 300 and in front of Y 8 the head must be at Z 100 or deeper (`RMR_RAILS_Y`, `RMR_RAILS_Z`, gotcha 34).
- The adapter of #542 would hang Gripper-B 10 mm further left and 30 mm further forward. `keepout_zones.h` still has Gripper-B's zones for that mount. The gate is off (`KEEPOUT_GATE`); generate the zones again before it goes on.
- With Gripper-B mounted, never run a Gripper-A build: its `G28` drives servo 0, which moves Gripper-B's pushers.
- A move beyond a limit is cut to the limit with no message. Before an axis has homed, no limit works on it.
- Both control pages have the same table and one setting, `HEAD`, that must match `RMR_HEAD` ([UI reference](../../ui/UI_REFERENCE.md), "Which head").
- `M211` prints the limits of the firmware on the board. It does not show which head is mounted ([run sheet](../bench/RUN_SHEET.md), Task 24).

### Patched Marlin Source Files

| File | Modification |
|------|-------------|
| `src/gcode/calibrate/G28.cpp` | Custom homing order: Z→lid open→Y→J→gripper close→X→U→I→K; U, I and K only when the `G28` names them (`doU = homeU`, `doI = homeI`, #393; `doK = homeK`, ADR-0023: a bare `G28` skips them), U and I through `rmr_towers::home()` (gotcha 31). Clears the motor-power move lock (`motor_power::clear_rehome()`) only with X, Y, Z and B homed (#404). Z homes before the lid opens (#364); a `G28` that does not home Z opens the lid before any axis moves. The lid moves only if X, Y, Z and B are homed already or home in this `G28`, which must name or imply one of them, else `echo:G28: lid left at <n> deg` (#404). With `SPINCOATER`, it moves only once the chuck reads stopped, at or below 6 RPM, at once or within a bounded wait (`Spincoater::lidMayOpenForHoming()`, #362); otherwise the lid stays where it is with `echo:SPIN WARN: G28_LID_HELD: ...` and the other axes still home; a motor-power loss during that check calls `kill()` (gotcha 2). Servo 0 closes to 90° before X homing to prevent collision. SECONDARY_AXIS_CODE I/J/U entries replaced with NOOP. With `Z_CRASH_SENSE` (#447, gotcha 32): resyncs the position after a crash stop, refuses everything after the Z home while the crash input reads open (`Home refused: Z crash switch open ...`, Z left unhomed, no lock cleared) or, after a trip, when it does not home Z (`Home refused: Z crash stop ...`), kills on a trip during the `G28`, and clears the crash lock only with Z homed and the input closed. With `RMR_GUARDS` (#567, gotcha 33): keeps the lid, with a `G28_LID_HELD` line, while Z is not homed or the head is low (only a `G28` that does not home Z can meet that), refuses X and Y for the same reasons (`Home refused: X and Y need the head up: ...`, #593), and turns the UV lamp off before the lid opens. With `RMR_SYRINGE_GUARD` (#568, gotcha 34): refuses the whole `G28`, before anything moves, while the head is known to stand under the syringe's rails (Gripper-B, #636); homes X only with Y homed and at its rear stop and B homed and up; otherwise prints `Home refused: X ...`, leaves X and the gripper still. A Stop skips what is left of it, except during a homing move, where it kills (#594, gotcha 27). With Gripper-B: no servo 0 move, and no X home until its switch is checked (`RMR_X_SWITCH_MOVED`, #545, gotcha 2). With `RMR_MOTOR_POWER_REQUIRED` (#569, off, gotcha 16): refuses the whole `G28` without motor power, and kills on a loss during it. |
| `src/gcode/control/M42.cpp` | Added `if (pin_status <= 1) return;` early exit so digital-only writes never fall through to `hal.set_pwm_duty()`. Stock Marlin's AVR path unconditionally calls `analogWrite()` on every M42, which hijacks the pin's timer compare unit (catastrophic on pin 11 = OC1A / stepper ISR). See gotcha #12. Also carries the UV lid interlock gate (gotcha #15) and, with `RMR_MOTOR_POWER_REQUIRED`, the refusal of the lamp without motor power (#569, gotcha 16). |
| `src/gcode/motion/G0_G1.cpp` | Refuses `G0`/`G1` after a motor-power loss until re-homed (`Move refused: re-home (G28) after motor power loss`), but for the way out from under the syringe with the power back and B homed again (#404), gotcha #16; ahead of that, with `RMR_MOTOR_POWER_REQUIRED` (off, #569), any move while there is no motor power (`Move refused: no motor power ...`). Refuses a `G0`/`G1` with a C word while C was never homed (`axis_was_homed(K_AXIS)`), with `Move refused: C not homed (G28 C)`, before the line's feedrate or destination is read (ADR-0023, gotcha #1). Then refuses a U or A word for a storage tower that is not referenced (`rmr_towers::refusesMove()`, `Move refused: U not referenced (G28 U, then M758 U<n>)`, #393, gotcha 31). With `KEEPOUT_GATE` (off by default) it calls `keepout::refuses()` after `get_destination_from_command()` and, on a refusal (`Move refused: keep-out ...`), restores the line's feedrate and queues nothing (ADR-0023, #285, gotcha 30). With `Z_CRASH_SENSE` (#447, gotcha 32) it refuses every move after a Z crash stop until `G28` (`Move refused: re-home (G28) after Z crash stop`), and, while the crash input reads open, every move but a Z-only move up (`Move refused: Z crash input open ...`, the feedrate restored). With `RMR_SYRINGE_GUARD` (#568, gotcha 34) it waits for a free planner block before all the checks, skips the line if a Stop came in that wait (#594, gotcha 27), then calls `syringe_guard::refusesMove()`, before the keep-out gate, and refuses in the same way (`Move refused: syringe guard, ...`). |
| `src/feature/e_parser.h`, `e_parser.cpp`, `src/gcode/gcode.cpp`, `src/gcode/queue.cpp` | The Stop counter (#594, gotcha 27): the emergency parser counts each `M410` it sees, `process_next_command()` counts the `M410` line that leaves the queue and skips what was sent before it, `dwell()` ends on a pending Stop, and `advance()` forgets a lost `M410` line once nothing waits. |
| `src/module/motion.cpp` | `homeaxis()`: with `RMR_STORAGE_TOWERS` the approach of U and I is bounded to one stroke (`max_length`), not 1.5x (#393, gotcha 31). |
| `src/gcode/calibrate/G28.cpp`, `src/gcode/motion/G0_G1.cpp`, `src/module/motion.cpp`, `src/feature/rmr_stop_core.h` | With `RMR_X1P_TOWER` (off, #638): `G28 U` and `G28 A` run the tower's own home after the other axes; `G0`/`G1` are refused while the tower is locked and where the head would go down over it, and `G1 A` and `G1 U` are done there; `quickstop_stepper()` tells the tower of a Stop; a Stop skips a waiting `M760` and `M761` (gotcha 35). |
| `src/module/temperature.cpp` | The `M410` path also calls `Spincoater::requestAbort()`, which a running `M750` polls (`abortRequested`) to stop the rotor without a kill. With `Z_CRASH_SENSE`, `Temperature::isr()` calls `z_crash::poll()` right after `endstops.poll()` (#447, gotcha 32), and with `RMR_MOTOR_POWER_REQUIRED` `motor_power::poll()` after it (#569, gotcha 16). |
| `src/module/stepper.cpp` | With `Z_CRASH_SENSE`, `block_phase_isr()` takes no new block while a Z crash trip is pending (`z_crash::holdSteppers()`, #447, gotcha 32). |
| `src/gcode/control/M280.cpp` | Firmware-side servo clamp removed — soft limits enforced in HTML slider only. Override textbox allows full 0–180°. POLARGRAPH gate on T parameter removed — any servo can now use `M280 Px S<angle> T<ms>` for timed linear interpolation. Uses `servo[i].write()` (not `move()`) in the interpolation loop to avoid per-step 2s SERVO_DELAY blocks; explicit `attach(0)` before the loop and `write()+safe_delay(250)+detach` after. With `RMR_GUARDS` (#567, gotcha 33) a servo 1 (lid) move is refused while the head is low or Z is not homed, and the UV lamp goes off before a move to any angle below 110. Such a move also waits up to 30 s for a turning chuck to stop, and is refused if it does not (#576). |
| `src/MarlinCore.cpp` | `kill()` drives the UV lamp and valve relays off first (`RmrRelays::allOff()`, issue #131), then stops and disarms the spincoater before `minkill()`'s `cli()` (gotcha 21); `minkill()` repeats the relay write; `setup()` drives the relays off before anything else and later disarms the ODrive (`Spincoater::startupSafetyDisarm()`); `idle()` runs the UV-lid, motor-power, Z crash (`z_crash::task()`, #447) and UV lamp time limit (`rmr_guards::task()`, #567) tasks; `wait_for_user_response()` ends a waiting `M0` or `M1` on a Stop (#594); `setup()` prints a line at the start for a Gripper-B build without a crash switch and for a spin test build (#636). |
| `src/inc/SanityCheck.h` | Sanity check for DEACTIVATE_SERVOS_AFTER_MOVE commented out — stock Marlin requires Z_PROBE_SERVO_NR or switching toolhead, which don't apply here. |

## G-Code Reference for This Machine

### Homing & Positioning
```gcode
G28              # home X Y Z B (Z → lid open → Y → J → X); not the towers (U, A) or the syringe (C) (#393, ADR-0023)
G28 X Y Z B      # the same four axes, named
G28 X Y B        # home the gantry XY with the syringe up. X and Y home only with Z homed and the head up (#593):
                 #   Home refused: X and Y need the head up: ... . X also needs Y at its rear stop and B up
                 #   (gotcha 34): Home refused: X needs Y at its rear stop and B up (...)
                 #   The lid opens only if X, Y, Z and B are then all homed, else G28: lid left at <n> deg (#404)
G28 Z            # home Z only
G28 U            # home the library tower only: lower to a clear run on beam A, then one approach (gotcha 31)
G28 A            # home the cartridge tower only: the same on beam CB1
                 #   Then M758 U<nA> / M758 A<nC> with the column count, before any U or A move:
                 #   until both ran, Move refused: U not referenced (G28 U, then M758 U<n>)
G28 B            # home Syringe Height only
G28 C            # home Syringe only (K axis) — to fully-open (C0); syringe swap only, retracts the plunger
                 #   Until C is homed, any G0/G1 with a C word is refused: Move refused: C not homed (G28 C)
G1 X_ Y_ F_     # move gantry (F in mm/min: F3000 = 50mm/s). Before the first G28 only X+, Y- and B- pass;
                 #   after it, never into the syringe: Move refused: syringe guard, ... (gotcha 34)
G1 Z_ F_         # move Z
```

### Aux Motors (I/J/K/U linear axes)
```gcode
G1 A_ F_         # move the cartridge tower (after G28 A and M758 A<nC>; F at most 1200)
G1 U_ F_         # move the library tower (after G28 U and M758 U<nA>; F at most 1200)
G1 C_ F_         # move Syringe (K axis) — +C = push/dispense, homed at C0 = fully open
G1 B_ F_         # move Syringe Height
# NOTE: syringe is now an absolute homed axis — do NOT use G92 C0. For a relative
#       "dispense N mm" nudge, use:  G91 / G1 C<N> F300 / G90
```

### Servos
```gcode
M280 P0 S_       # gripper servo (angle 0-180, soft limits 90-170 in HTML)
M280 P1 S_       # lid servo (angle 0-180); refused while the head is low or Z is not homed (gotcha 33);
                 #   below 110 it first waits up to 30 s for a turning chuck to stop (#576)
M280 P1 S30 T800 # lid servo open over 800ms (timed linear interpolation)
```
T parameter: optional ramp time in milliseconds. When T>0, the servo interpolates linearly from its current angle to the target over T ms plus a 250ms settle. When T=0 or omitted, falls through to normal `move()` with full SERVO_DELAY. Available on all servos (POLARGRAPH gate removed).

### Relays (UV lamp + solenoid valve — current modules ACTIVE-HIGH)
```gcode
M42 P4  S1       # UV lamp ON       (pin 4,  active-high); the firmware turns it off after 600 s (gotcha 33)
M42 P4  S0       # UV lamp OFF
M42 P42 S1       # solenoid valve OPEN  (pin 42, active-high)
M42 P42 S0       # solenoid valve CLOSED
```
Current modules are active-HIGH: S1 = energize, S0 = de-energize. Requires `DIRECT_PIN_CONTROL` (enabled in `Configuration_adv.h`). Note: the original Bestep JQC3F-03VDC-C modules were active-LOW (S0 = ON, S1 = OFF) — see gotcha #13 for history.

### Spincoater (ODrive S1 via Serial2)
```gcode
M750 S1000 D30 A5 C1 H1   # spin cycle: 1000 RPM, 30s, 5s ramp-up, 1s ramp-down, home after (S at most 1500)
M750                       # spin with defaults (S1000 D30 A5 C1 H1)
M751                       # set current position as 0° home datum (can fail — ERR: HOME_SET_FAILED)
M752                       # index search, then MOVES the chuck back to the datum (can fail — ERR: INDEX_HOME_FAILED)
M753                       # UART diagnostic — probes ODrive Serial2 link, reports raw response
```
**`M750` and `M752` need Z homed and the head high** (`G28` first after every reset; gotcha 33). `M751` and `M753` do not.

**A/C are TIMES IN SECONDS, not rates.** `A5 C1` = 5 s ramp-up, 1 s ramp-down; the firmware derives `accel = (rpm/60)/rise_s` internally (`M750.cpp:183-184`). All four numeric params must be > 0 or M750 aborts with `echo:SPIN ERR: All values must be > 0`.

M753 is the only one of the four that neither boots the ODrive nor moves anything — it calls `Spincoater::init()` only (`M753.cpp:24`), so it is the correct first command on a cold bench. See [`docs/spincoater/CONTRACT.md`](../spincoater/CONTRACT.md) for every failure mode and terminal marker.

### Motion Tuning (runtime, no rebuild needed)
```gcode
M201 X500 Y200 Z100 A50 B50 C500 U50  # set max acceleration (mm/s²) — C = Syringe, A and U = towers
M203 X400 Y333 Z50 A20 B50 C8 U20     # set max feedrate (mm/s) — C = Syringe, A and U = towers
M500             # NOT AVAILABLE — EEPROM_SETTINGS is disabled (Configuration.h:2220).
                 #   settings.cpp:2970 compiles the stub: reports "EEPROM disabled", saves nothing.
M501             # DESTRUCTIVE — does NOT load from EEPROM. settings.h:90 compiles
                 #   load() { reset(); report(); }, which discards all runtime M201/M203/M92
                 #   tuning and reverts to the compiled-in Configuration.h defaults.
M503             # report all active settings (this one works)
```

### Diagnostics
```gcode
M119             # report endstop states (use to verify wiring); the Z crash input is not an endstop and is not shown
M756             # homed-state report (#290): echo:RMR_HOMEBITS: homed=XYZ-B-- trusted=XYZ-B-- idle=XY-----
                 #   one char per axis X Y Z A B C U, '-' = clear; homed = axis_was_homed(),
                 #   trusted = axis_is_trusted() (cleared by M18/M84 and the X/Y idle release),
                 #   idle = axes this build releases when idle (DISABLE_IDLE_*). Read-only
M757             # storage beam report (#393): echo:RMR_BEAMS: A=0 B=0 C1=0 C2=0 (1 = broken). Read-only
M758 U<nA>       # library stack count after G28 U (0..43): echo:RMR_STACK: axis=U n=<nA> pos=<mm>
M758 A<nC>       # cartridge stack count after G28 A (1..41); refusals: echo:Stack refused: <reason>
M760 S<1-16>     # X1P tower (#638, only with RMR_X1P_TOWER, off): take the set of that slot to the handover. Refused while another set is out
M761 S<1-16> [L1] # X1P tower: put the set on the deck into that slot. Refused until an M762 E1 since the last M760, and for any slot but the one of the last M760; L1 skips both
M762 [E1|E0] [T1|T0] # X1P tower: report; E1 = the deck must be empty, E0 = a set must lie on it, else lock; T = teach mode
M503             # report all active firmware settings
M92              # report steps/mm (M92 X57.14 Y57.14 Z320 A666.667 B320 C1600 U666.667 to override — C = Syringe)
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
6. Build with PlatformIO (checkmark button or `pio run -e mega2560`), from a short path: the AVR toolchain fails on paths over 260 characters ([Bench findings](BENCH_FINDINGS.md))
7. Upload (arrow button or `pio run -e mega2560 -t upload`)

### Serial Interface
Connect via the included `RMR_Controller.html` or `RMR_Touch.html` web UI, Pronterface, or any serial terminal at 250000 baud. Port is typically `/dev/ttyACM0` (Linux) or `COM3` (Windows).

## Firmware files

The files that RMR added or changed. Locations that start with `Marlin/` are relative to `firmware/Marlin-2.1.2.7/`.

| File | Location | Purpose |
|------|----------|---------|
| Configuration.h | `Marlin/` | Main firmware config |
| Configuration_adv.h | `Marlin/` | Advanced config + `SPINCOATER` flag and its five defaults (`:3506-3516`) + the relay pins and OFF levels (`UV_LAMP_PIN`, `SOLENOID_VALVE_PIN`, `*_OFF_LEVEL`, issue #131) + `EMERGENCY_PARSER` (`:2454`) + DIRECT_PIN_CONTROL (relays) + `RMR_HEAD` (the head on Z) and the keep-out gate block (`//#define KEEPOUT_GATE`, gotcha 30) + `ARC_SUPPORT` off (#285) + `RMR_HOME_REPORT` (M756, #290) + `RMR_STORAGE_TOWERS` and the storage numbers (M757, M758, #393) + `Z_CRASH_SENSE` under `RMR_HEAD` and `RMR_Z_CRASH_FITTED` (#447, #636, off) + `LID_CLOSED_MIN_ANGLE`, `SPINCOATER_MAX_RPM` (`RMR_SPIN_TEST_RPM` replaces it in a test build, #636, off) and the `RMR_GUARDS` block (`RMR_LID_CLEAR_Z` per head, `UV_LAMP_MAX_ON_S`, #567) + `RMR_SYRINGE_PLACE` and the `RMR_SYRINGE_GUARD` block (#568) + `RMR_MOTOR_POWER_REQUIRED` with its debounce values in the `MOTOR_POWER_SENSE` block (#569, off) + `RMR_X_SWITCH_MOVED` under `RMR_HEAD` (#545, off) + the head's offsets, and Gripper-B's X, Y and Z limits, `RMR_LID_CLEAR_Z`, `RMR_RAILS_Y` and `RMR_RAILS_Z`, in the block after it (#542, #636) |
| pins_RAMPS_14_RMR.h | `Marlin/src/pins/ramps/` | Custom pin mapping (J_MIN_PIN=23, K_MIN_PIN=63, K_MAX_PIN=64, U pins 37/41/49, U_MAX_PIN=57, U_MIN_PIN=58, RMR_BEAM_C2_PIN=47, RMR_Z_CRASH_PIN=66 (A12), relay pin reservations D4/D42) |
| boards.h | `Marlin/src/core/boards.h` | Board ID registration — needs 1 line added |
| pins.h | `Marlin/src/pins/pins.h` | Board routing — needs 2 lines added |
| G28.cpp | `Marlin/src/gcode/calibrate/` | Patched for custom homing order + gripper close; moves the lid and clears the motor-power move lock only with X Y Z B homed (#404); homes X and Y only with the head up (#593); homes the storage towers U and A only when named, through `rmr_towers::home()` (#393); the Z crash refusal, kill and lock clear (#447); keeps the lid under a low head and turns the UV lamp off before it opens (#567); homes X only with Y at the rear and the syringe up (#568), and with Gripper-B only once its switch is checked (#545), and refuses as a whole under the syringe's rails (#636); refuses without motor power (#569, off) |
| G0_G1.cpp | `Marlin/src/gcode/motion/` | Patched: refuses moves after a motor-power loss until re-homed, but for the way out from under the syringe (#404), C moves until C is homed, U and A moves until the tower is referenced (#393), and (with `KEEPOUT_GATE`) moves into a keep-out zone (ADR-0023, #285), and moves after a Z crash stop or while the crash input reads open (#447), and moves into the syringe (#568), and moves without motor power (#569, off) |
| rmr_stop_core.h | `Marlin/src/feature/` | The Stop counter and the list of commands that a Stop skips (#594, gotcha 27), in plain C++, also built on a host by `tools/rmr_stop_host_test.py` |
| e_parser.h, e_parser.cpp, queue.cpp | `Marlin/src/feature/`, `Marlin/src/gcode/` | Patched (#594): count the `M410` lines seen by the serial interrupt, and forget one whose line was lost |
| keepout.h/.cpp, keepout_core.h | `Marlin/src/feature/` | Keep-out gate (`KEEPOUT_GATE`, off by default), gotcha 30: `keepout.cpp` reads the position, homed flags and PROGMEM table and prints the refusal; `keepout_core.h` is the segment test in plain C++, also built on a host by `tools/keepout_host_test.py` |
| keepout_zones.h | `Marlin/src/feature/` | GENERATED by `tools/build_head_interface.py`: the keep-out zones per `RMR_HEAD`, in PROGMEM. Never edit by hand |
| temperature.cpp | `Marlin/src/module/` | Patched: the `M410` path also calls `Spincoater::requestAbort()`; `Temperature::isr()` calls `z_crash::poll()` (#447) and `motor_power::poll()` (#569, off) |
| stepper.cpp | `Marlin/src/module/` | Patched (#447): `block_phase_isr()` takes no new block while a Z crash trip is pending |
| uv_interlock.h/.cpp | `Marlin/src/feature/` | UV lamp lid interlock (`UV_LID_INTERLOCK`, disabled since 2026-09-17), gotcha #15 |
| motor_power.h/.cpp | `Marlin/src/feature/` | Motor-power (E-stop contactor) sense (`MOTOR_POWER_SENSE`, enabled) and the refusals without motor power (`RMR_MOTOR_POWER_REQUIRED`, off, #569), gotcha #16 |
| z_crash.h/.cpp | `Marlin/src/feature/` | Z crash input (`Z_CRASH_SENSE`, compiled with `RMR_HEAD_GRIPPER_B` and `RMR_Z_CRASH_FITTED`, #447, #636), gotcha 32: `poll()` in the temperature ISR, `task()` in `idle()`, the move lock and the open-input state |
| rmr_guards.h/.cpp | `Marlin/src/feature/` | Low-head guard for the chuck and the lid, lamp off before the lid opens, the UV lamp's time limit (`RMR_GUARDS`, #567), and the chuck check before `M280 P1` opens the lid (#576), gotcha 33 |
| syringe_guard.h/.cpp, syringe_guard_core.h | `Marlin/src/feature/` | Syringe guard (`RMR_SYRINGE_GUARD`, on, #568), gotcha 34: `syringe_guard.cpp` reads the position and the homed flags and prints the refusals of `G0`/`G1`, of the X home and, under the syringe's rails, of the whole `G28` (#636); `syringe_guard_core.h` is the path test in plain C++, also built on a host by `tools/syringe_guard_host_test.py` |
| rmr_towers.h/.cpp | `Marlin/src/feature/` | Storage towers (`RMR_STORAGE_TOWERS`, #393), gotcha 31: the tower home (clear-run lowering, then `homeaxis()`), the move refusal, and `M758`'s position and refusals |
| x1p_tower.h/.cpp, x1p_tower_core.h | `Marlin/src/feature/` | X1P storage tower (`RMR_X1P_TOWER`, off, #638), gotcha 35: every rule in `x1p_tower_core.h`, in plain C++, also built on a host by `tools/x1p_tower_host_test.py`; pins, planner and texts in `x1p_tower.cpp` |
| motion.cpp | `Marlin/src/module/` | Patched (#393): `homeaxis()` bounds a storage tower's approach to one stroke |
| rmr_relays.h | `Marlin/src/feature/` | Header-only `RmrRelays::allOff()`: UV lamp and valve relays to their OFF level. Called from `setup()`, `kill()`, `minkill()` and `motor_power::task()`; needs no `features.ini` entry. Issue #131. `RmrRelays::lampOff()` is its lamp half alone, for `rmr_guards` (#567) |
| M42.cpp | `Marlin/src/gcode/control/` | Patched — early return on S<=1 to skip hal.set_pwm_duty (AVR timer hijack fix); refuses the lamp without motor power (#569, off) |
| M280.cpp | `Marlin/src/gcode/control/` | Patched — firmware servo clamp removed, POLARGRAPH gate on T<ms> removed; the lid (servo 1) goes through `rmr_guards::refusesLid()` (#567, #576) |
| M750.cpp | `Marlin/src/gcode/control/` | Spincoater spin cycle handler |
| M751_M752.cpp | `Marlin/src/gcode/control/` | Spincoater datum set + index home |
| M753.cpp | `Marlin/src/gcode/control/` | ODrive UART diagnostic (Serial2 probe) |
| M756.cpp | `Marlin/src/gcode/control/` | Homed-state report for the UIs (`RMR_HOME_REPORT`, issue #290): one `echo:RMR_HOMEBITS: homed=... trusted=... idle=...` line with `axis_was_homed()`, `axis_is_trusted()` and the build's `DISABLE_IDLE_*` axes of X Y Z A B C. Read-only. Gotcha 28 has how the UIs use it |
| M757.cpp | `Marlin/src/gcode/control/` | Storage beam report (`RMR_STORAGE_TOWERS`, #393): `echo:RMR_BEAMS: A= B= C1= C2=` from pins 57, 58, 15 and 47, 1 = broken. Read-only |
| M758.cpp | `Marlin/src/gcode/control/` | Storage stack count (`RMR_STORAGE_TOWERS`, #393): `M758 U<nA>` / `M758 A<nC>` after `G28 U` / `G28 A` sets the pad-frame position (gotcha 31) |
| M760_M762.cpp | `Marlin/src/gcode/control/` | X1P storage tower (`RMR_X1P_TOWER`, off, #638): take, put, report and checks (gotcha 35) |
| M754.cpp | `Marlin/src/gcode/control/` | ODrive configuration dump over UART, read-only (`echo:SPIN CFG:` lines): the encoder reference (run-sheet Task 2 / issue #46 without the ODrive USB link), the index search lock-in, the DC bus and regen limits, the last fault and the axis watchdog (issue #201) |
| spincoater.h | `Marlin/src/feature/` | ODrive raw ASCII communication namespace |
| spincoater.cpp | `Marlin/src/feature/` | ODrive Serial2 communication implementation |
| spincoater_core.h | `Marlin/src/feature/` | When the return to the zero angle passes, when the chuck stands, and its angle at rest (#616), in plain C++, also built on a host by `tools/spincoater_host_test.py`. Its four limits are `SPINCOATER_STILL_*` and `SPINCOATER_REST_MAX_MS` in `Configuration_adv.h` |
| gcode.cpp | `Marlin/src/gcode/` | M-code dispatch (M750–M754 cases added, `:972-976`; M756 under `RMR_HOME_REPORT`, `:979-981`; M757 and M758 under `RMR_STORAGE_TOWERS`). Skips what was sent before a Stop (`skippedAfterStop()`, #594) |
| gcode.h | `Marlin/src/gcode/` | M-code declarations (M750–M754 added, `:1133-1137`; M756, `:1141-1143`; M757 and M758 under `RMR_STORAGE_TOWERS`) |
| MarlinCore.cpp | `Marlin/src/` | Patched — `RmrRelays::allOff()` (`:914`), `Spincoater::safeStop()` (`:916`) then `Spincoater::emergencyStop()` (`:922`) in `kill()`; `RmrRelays::allOff()` again in `minkill()`; `RmrRelays::allOff()` at the top of `setup()` and `Spincoater::startupSafetyDisarm()` later in it (`:1308`); UV-lid, motor-power, Z crash (#447) and UV lamp time limit (#567) idle tasks; two start lines (#636). Issues #40, #98, #131 |
| features.ini | `firmware/Marlin-2.1.2.7/ini/` | Build-src-filter registration: `SPINCOATER` (`:255`, spincoater.cpp + M750/M751_M752/M753/M754.cpp), `UV_LID_INTERLOCK` and `MOTOR_POWER_SENSE` (`:256-257`), `Z_CRASH_SENSE` (`:258`, z_crash.cpp), `RMR_GUARDS` (`:259`, rmr_guards.cpp), `RMR_SYRINGE_GUARD` (`:260`, syringe_guard.cpp), `KEEPOUT_GATE` (`:261`, keepout.cpp), `RMR_HOME_REPORT` (`:262`, M756.cpp), `RMR_STORAGE_TOWERS` (`:263`, rmr_towers.cpp, M757.cpp, M758.cpp) |
| SanityCheck.h | `Marlin/src/inc/` | Patched — DEACTIVATE_SERVOS_AFTER_MOVE check bypassed |
