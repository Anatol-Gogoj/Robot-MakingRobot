# Robot-Making Robot — Pin Map and Wiring Reference

**Platform:** Arduino Mega 2560 running Marlin 2.1.2.7, custom board `BOARD_RAMPS_14_RMR` (ID 1025, `boards.h`). ID 1020 is stock `BOARD_RAMPS_14_EFB`; registering RMR as 1020 compiles, but `pins.h` then flashes the stock RAMPS pins.

**Authoritative source:** `firmware/Marlin-2.1.2.7/Marlin/src/pins/ramps/pins_RAMPS_14_RMR.h` (plus inherited assignments from stock `pins_RAMPS.h`). This document consolidates and mirrors those headers for bench/wiring use. If the two disagree, the `.h` file wins — update this document.

**Control box interface:** `docs/wiring/interface.md` holds every Mega pin (used, drawn, reserved, free, avoid), the Pi GPIO table, the driver and fuse slots and the cable entries. `tools/draw_wiring.py` writes it from `DriverPins`, `EndstopPins`, `OtherPins`, `ReservedPins` and `PiGpio`, and `tools/check_wiring_pins.py` checks those against the headers. Pin requests go through the control box lead (ADR-0029); add a reservation there, not here.

**Last updated:** 2026-12-23 (issue #590: the storage towers' pins and the homing order as they are in the firmware)

---

## Quick physical summary

- 8 external stepper drivers (TB6600 in the control box drawings, ADR-0022): X, Y1 and Y2 (one driver per motor), Z, cartridge tower (I), Syringe Height (J), Syringe (K), and library tower (U). The two towers are drawn and in the firmware, but they are not built, and the design is parked (ADR-0040)
- 9 endstop inputs: X, Y, Z, I, J, K at the fully-open end (pin 63), K max at the fully-pushed end (pin 64, reported by `M119`, no hard stop), and U max and U min (pins 57 and 58, light beams). Pin 47 is a light beam too, but no endstop: only `M757` reads it
- 2 servos: gripper (pin 5), lid (pin 6); a third, the tip cap, is reserved on pin 44
- 2 relays: UV lamp, solenoid valve (current modules: active-HIGH; original Bestep JQC3F-03VDC-C were active-LOW; 3.3 V buck rail)
- 1 spincoater: ODrive S1 on Serial2 (115200 baud raw ASCII)

---

## Stepper drivers (1/8 microstepping, 1600 steps/rev; the storage towers I and U at 1/4, 800 steps/rev)

Pin columns show the Mega GPIO number in decimal. For analog pins, the `Ax` alias is shown first with the digital-equivalent number in parentheses (e.g. `A0 (54)`). The slot is the driver's place on the control box's drivers' rail (`docs/wiring/interface.md`).

| Marlin Axis | G-code Letter | Function        | Slot | PUL       | DIR       | ENA       | Steps/mm | Travel (mm) | Notes |
|-------------|---------------|-----------------|------|-----------|-----------|-----------|----------|-------------|-------|
| X           | X             | Gantry X        | 0    | A0 (54)   | A1 (55)   | 38        | 57.14    | 770         | GT2-14 pulley (28 mm/rev) |
| Y           | Y             | Gantry Y1       | 1    | A6 (60)   | A7 (61)   | A2 (56)   | 57.14    | 200         | GT2-14 pulley. Drives the first Y motor. `Y_BED_SIZE 200`. |
| Y2          | —             | Gantry Y2       | 2    | 36        | 34        | 30        | (follows Y) | —        | Second Y motor on its **own** driver with its own PUL/DIR/ENA signal set. `Y2_DRIVER_TYPE` is defined in `Configuration.h` so Marlin pulses this pin set in lockstep with the Y pin set — step/direction signals are synchronized by the firmware, not by a splicing the Mega outputs together. Auto-squaring (`Y_DUAL_ENDSTOPS`) needs a second Y endstop; pin 65 (A11) is reserved for it as `Y2_MIN_PIN`. |
| Z           | Z             | Gantry Z        | 3    | 46        | 48        | A8 (62)   | 320      | 186         | 5 mm/rev lead screw. `INVERT_Z_DIR true`. |
| I           | A             | Cartridge tower | 4    | 2         | 9         | 12        | 666.667  | 195.242     | 1.2 mm of belt per motor turn. `AXIS4_NAME='A'`. Homes to MAX, only on a `G28` that names A. `INVERT_I_DIR true`, not confirmed for the tower. Not built. The retired filter feeder used these pins. |
| J           | B             | Syringe Height  | 5    | 21        | 22        | 31        | 320      | 295         | 5 mm/rev lead screw. `AXIS5_NAME='B'`. `INVERT_J_DIR true`. |
| K           | C             | Syringe         | 6    | 13        | 19        | 20        | 1600     | 125         | 1 mm/rev lead screw (→ 1600 steps/mm). `AXIS6_NAME='C'`, `EXTRUDERS 0`. Homeable linear axis (was E0 extruder). `INVERT_K_DIR true`, homes to MIN. Stroke ~135 mm, travel limit capped at 125 mm. Pins unchanged (13/19/20). |
| U           | U             | Library tower   | 7    | 37        | 41        | 49        | 666.667  | 225.877     | 1.2 mm of belt per motor turn (#393). `AXIS7_NAME='U'`. Homes to MAX, only on a `G28` that names U. `INVERT_U_DIR false`, not confirmed. Not built. |

Steps/mm derivation: `(motor_steps_per_rev × microstepping) ÷ linear_travel_per_rev` = `(200 × 8) ÷ travel_per_rev`. The storage towers' TB6600s (I, G-code A, and U) run at 1/4 step (owner 2026-12-05, #393, ADR-0034): `(200 × 4) ÷ 1.2` = 666.667 steps/mm, 1.2 mm of belt per motor turn (GT2 30T on a 50:1 worm, `tools/stowage_interface.py` `StepsPerMm`).

The old E0 pins of stock RAMPS (STEP 26, DIR 28, ENABLE 24) are set to -1 in `pins_RAMPS_14_RMR.h`, so nothing drives them; they are free but not verified on the board.

---

## Homing endstops

All endstops are NO (normally-open), wired **COM → Mega GND, NO → signal pin**. Internal pullups via `ENDSTOPPULLUPS`. Logic: untriggered = HIGH, triggered = LOW, `*_ENDSTOP_INVERTING true`. The storage beams (I, U) are light-beam receivers with the same logic: a broken beam = LOW.

| Axis | G-code | Pin | Marlin Define   | Home Direction | Notes |
|------|--------|-----|-----------------|----------------|-------|
| X    | X      | 3   | `X_MIN_PIN`     | MIN (-1)       | Hardware-interrupt capable |
| Y    | Y      | 14  | `Y_MIN_PIN`     | MIN (-1)       | — |
| Z    | Z      | 40  | `Z_STOP_PIN`    | MIN (-1)       | **Moved from pin 18 (TX1) due to EMI false triggers.** Uses `Z_STOP_PIN` (not `Z_MIN_PIN`) so `pins_postprocess.h` can't override. 100 nF cap from pin 40 to GND recommended. `ENDSTOP_NOISE_THRESHOLD 7`. |
| I    | A      | 15  | `I_MAX_PIN`     | **MAX (+1)**   | Cartridge tower: the light beam CB1 at the top of column C (ADR-0033). RAMPS Y+ header. The filter feeder's switch used this pin. |
| U    | U      | 57  | `U_MAX_PIN`     | **MAX (+1)**   | Library tower: light beam A (A3, AUX-1 header). Not built. |
| U    | U      | 58  | `U_MIN_PIN`     | — (U homes to MAX) | Library tower: light beam B (A4, AUX-1 header). It stops a -U move only during a `G28`. Not built. |
| J    | B      | 23  | `J_MIN_PIN`     | MIN (-1)       | **Moved from pin 17 (TX2) to free Serial2 for ODrive.** |
| K    | C      | 63  | `K_MIN_PIN`     | MIN (-1)       | **Syringe fully-open (retracted) switch.** Pin 63 (A9, AUX-2 header). Converted from E0 extruder. `INVERT_K_DIR true` (flipped vs old E0 so `-C` homes toward the switch). |
| K    | C      | 64  | `K_MAX_PIN`     | — (K homes to MIN) | **Syringe fully-pushed switch, C_MAX** (#284, ADR-0023). Pin 64 (A10, AUX-2 header), `USE_KMAX_PLUG`, `K_MAX_ENDSTOP_INVERTING true`. With `ENDSTOPS_ALWAYS_ON_DEFAULT` off it is reported by `M119` and stops nothing; the soft endstop `K_MAX_POS` limits a +C push. Not yet drawn on the wiring sheets. |

Homing order (`G28`, via patched `G28.cpp`): **Z → lid open (servo 1 → 30°) → Y → J → gripper close (servo 0 → 90°) → X**. Then U, I (A) and K (C), each only when the `G28` names it (#393, #284). `HOME_Z_FIRST` enabled, `Z_SAFE_HOMING` disabled. A Gripper-B build does not close the gripper, and does not home X until its switch is checked (`RMR_X_SWITCH_MOVED`, #545).

**Motor-power sense:** pin 43, LOW = motors powered, open = no power (`MOTOR_POWER_SENSE`). The firmware can also refuse to home, move, spin or light the UV lamp without it (`RMR_MOTOR_POWER_REQUIRED`, #569). That is off: **do not enable it until pin 43 is wired** and a meter has shown it at 0 V with motor power on and open with the E-stop pressed (claude.md gotcha 16).

**Z crash input (#446, #447):** pin 66 (A12, AUX2_09, PK4: no timer compare, not serial), `RMR_Z_CRASH_PIN`. An NC switch in Gripper-B's ring float, wired from A12 to 0V-S with `INPUT_PULLUP`: closed = LOW = no crash; open or a broken lead = HIGH = trip. It is not an endstop: `Z_CRASH_SENSE` samples it in the 1 kHz temperature ISR with its own debounce (3 samples to trip, 50 to arm), and is compiled only with `RMR_HEAD_GRIPPER_B` and `RMR_Z_CRASH_FITTED` (claude.md gotcha 32). **No switch is fitted now, so `RMR_Z_CRASH_FITTED` is off and the firmware does not read A12 (#636).** Turn it on only once the switch is wired and reads closed: with the pin open every move but Z up is refused. Input network at the Mega, on its side of the field terminal: A12: 4.7 k to +5 V, 10 nF to 0V-S at the pin, 470 ohm in series from the field terminal; open-to-HIGH about 0.04 ms (worst case 0.46 ms with the internal pull-up alone, if the 4.7 k is missing). The 4.7 k also gives the switch about 1 mA of wetting current (the internal pull-up alone gives 0.1 to 0.25 mA): specify gold or bifurcated contacts if the part allows. Closed, A12 sits at about 0.50 V through the 470 ohm, under VIL 1.5 V. Run it in a shielded twisted pair with the drain at the box end only: the cable runs beside the Z stepper cable (gotcha 9). The field terminal, the box entry and the wire on sheets 1 and 2B are not drawn yet (control box lead's follow-up).

**Note:** since #284 a bare `G28` does not home the syringe (K); `G28 C` does, retracting the plunger fully open, at a syringe swap only. Until C is homed the firmware refuses any `G0`/`G1` with a C word. The pin-63 switch must be wired before any `G28 C`, or K homing runs to its full soft-travel and halts.

---

## Servos

| Servo | Slot     | Pin | Command         | Range                                 | Notes |
|-------|----------|-----|-----------------|---------------------------------------|-------|
| 0     | Gripper  | 5   | `M280 P0 S<angle>` | 90° closed, 170° open (soft limits in HTML; firmware clamp removed) | Remapped from stock RAMPS SERVO2 slot to SERVO0 index. `M280.cpp` patched to allow full 0–180° via override textbox. |
| 1     | Lid      | 6   | `M280 P1 S<angle>` | 0–180° (no soft limits)               | Stock RAMPS SERVO1 slot. Full 0–180° range; no firmware clamp. Refused while the head is low or Z is not homed (#567); opening also waits for a turning chuck, then refuses (#576). |
| 2     | Tip cap  | 44  | `M280 P2 S<angle>` | —                                     | **Reserved, not in the firmware** (#243). Needs `NUM_SERVOS 3`, `SERVO2_PIN 44` and a third `SERVO_DELAY` entry, about 1000 ms provisional (head lead, `docs/head/INTERFACE.md`; `HAL/shared/servo.cpp` asserts the array is `NUM_SERVOS` long); the RMR file `#undef`s `SERVO2_PIN` today. |

`NUM_SERVOS 2`, `DEACTIVATE_SERVOS_AFTER_MOVE` enabled with 2-second hold (`SERVO_DELAY { 2000, 2000 }`) to prevent PWM jitter. Servo goes limp 2 s after each `M280` — gripper must be mechanically self-holding.

**Servo timer:** on the Mega 2560 Marlin's servo ISR runs on **Timer4** (`HAL/AVR/ServoTimers.h`: `_useTimer4`; Timer3 is added only above 12 servos). The ISR drives each servo pin with `digitalWrite`, so a servo works on any pad, pin 44 included. Never `analogWrite` pins 6, 7 or 8 (OC4A, OC4B, OC4C): that reprograms Timer4 under the servo ISR. The same holds for pins 4 and 13 (OC0B, OC0A: Timer0 runs `millis()` and the temperature ISR (compare A), which runs with no heaters too, `HAL/AVR/timers.h`) and pin 11 (OC1A, Timer1 runs the stepper ISR). Pin 13 is K STEP and sees only `digitalWrite`, but an `M42 P13 S2` to `S254` would be an `analogWrite`.

**T parameter (timed ramp):** `M280 Px S<angle> T<ms>` performs a linear interpolation from the current angle to the target over T milliseconds (plus 250ms settle). Available on all servos (POLARGRAPH gate removed). When T=0 or omitted, falls through to normal `move()` with full SERVO_DELAY. Default lid ramp in the HTML UIs is 800ms.

**Important:** In G-code programs, place `M400` before `M280` to drain the motion planner queue first. `G4` (dwell) alone is not a reliable substitute. When using `T<ms>`, the ramp itself is blocking (T + 250ms), so a `G4` after `M280` may not be necessary.

---

## Relay outputs

Both modules share a dedicated 3.3 V buck converter rail (grounded to the Mega). `DIRECT_PIN_CONTROL` enabled in `Configuration_adv.h`. `M42.cpp` patched with `pin_status <= 1` early return to prevent AVR timer hijack — see gotcha #12 in `claude.md`.

| Function    | Pin | AVR Port | Timer Unit | Command (ON)    | Command (OFF)   | Notes |
|-------------|-----|----------|------------|-----------------|-----------------|-------|
| UV lamp     | 4   | PG5      | OC0B (Timer0) | `M42 P4 S1`  | `M42 P4 S0`  | RAMPS SERVO3 slot. Only safe with the M42.cpp patch because OC0B shares Timer0 with `millis()` and the temperature ISR (compare A). `UV_LAMP_PIN`. |
| Solenoid valve | 42 | PL7      | **none**      | `M42 P42 S1` | `M42 P42 S0` | AUX2_08 header. Pure GPIO — no timer compare unit. Preferred for future relay expansion. `SOLENOID_VALVE_PIN`. |

**Current modules (active-HIGH):** `S1` = energize (ON), `S0` = de-energize (OFF). The HTML UI uses explicit ON/OFF button pairs with hardcoded S values — no internal state tracking. The firmware also drives both relays to their OFF level at boot, on `M112` and on a motor-power loss (issue #131), using `UV_LAMP_OFF_LEVEL` / `SOLENOID_VALVE_OFF_LEVEL` in `Configuration_adv.h`, so a module swap must change those levels too.

**Original modules (Bestep JQC3F-03VDC-C, active-LOW, replaced):** The opto LED cathode tied to the IN pin with anode on VCC, so pulling IN to GND lit the opto and energized the coil. `S0` = energized, `S1` = de-energized. Boot-time floating inputs were pulled HIGH by the module's internal pullup (safe de-energized state, no chatter on Mega reset).

**Why not pin 11 or pin 28:** Pin 11 = OC1A, used by Marlin's stepper ISR (Timer1) — continuous fighting. Pin 28 was `E0_DIR_PIN` when the relays were placed, driven on every syringe move; the E0 pins are -1 now, so 28 is free but not verified.

---

## Spincoater (ODrive S1 via Serial2)

| Signal          | Mega Pin | ODrive Pin            | Notes |
|-----------------|----------|-----------------------|-------|
| UART TX (Mega → ODrive RX) | 16 (TX2) | J11 pin 8 (GPIO7 / UART RX) | 115200 baud raw ASCII protocol |
| UART RX (Mega ← ODrive TX) | 17 (RX2) | J11 pin 7 (GPIO6 / UART TX) | — |
| GND             | GND      | J11 pin 10 (ISO GND)  | Common ground required |
| 5 V             | 5 V      | J11 pin 9 (ISO VDD)   | Feeds J11's isolated side, which "requires external power" (pinout picture) |

The J11 pins are from ODrive's pinout picture (issue #596). Pins 3 and 4, named here before, carry CAN. The link works on the machine, so its wires are probably on the right pins already: compare them with this table first (`docs/bench/RUN_SHEET.md` Task 1), and do not move a wire because of it.

Motor: D5312s-330kV BLDC with AMT102 incremental encoder. G-codes: `M750` (spin cycle), `M751` (set home datum), `M752` (index search), `M753` (UART diagnostic). See `docs/spincoater/SpincoaterPinMap.jfif` for the J11 connector pinout image.

**ODrive protocol note:** On AVR, `Serial.println()` sends `\r\n` — the ODrive rejects the stray `\r`. All ODrive UART writes in `spincoater.cpp` use `print()` + `write('\n')` instead of `println()`. See gotcha #11 in `claude.md`.

---

## Mega / RAMPS pin reassignments (conflicts resolved in pins_RAMPS_14_RMR.h)

Several stock RAMPS 1.4 pin assignments had to be freed for our auxiliary axes and spincoater UART. These are the overrides applied in the custom pins file:

| Pin | Stock RAMPS Function | Reassigned To            | Resolution                                 |
|-----|---------------------|--------------------------|--------------------------------------------|
| 2   | X_MAX_PIN           | I STEP (cartridge tower) | `X_MAX_PIN → -1`                           |
| 9   | FAN (MOSFET_B)      | I DIR (cartridge tower)  | `MOSFET_B_PIN → -1`                        |
| 12  | PS_ON_PIN           | I ENABLE (cartridge tower) | `PS_ON_PIN → -1`                           |
| 13  | LED_PIN             | K STEP (Syringe)         | `LED_PIN → -1`                             |
| 15  | Y_MAX_PIN           | I_MAX endstop (beam CB1) | `Y_MAX_PIN → -1`                        |
| 16  | Serial2 TX          | ODrive S1 UART TX        | Repurposed for spincoater link             |
| 17  | Serial2 RX / J_MIN  | ODrive S1 UART RX        | J endstop relocated from pin 17 → pin 23   |
| 19  | Serial1 RX / Z_MAX  | K DIR (Syringe)          | `Z_MAX_PIN → -1`, OK if Serial1 unused     |
| 20  | I2C SDA             | K ENABLE (Syringe)       | OK if I2C unused                           |
| 21  | I2C SCL             | J STEP (Syringe Height)  | OK if I2C unused                           |
| 23  | (free)              | J endstop (Syringe Height) | New assignment, ex-pin-17                |
| 24, 26, 28 | E0 ENABLE, STEP, DIR | nothing          | `E0_*_PIN → -1`; free, not verified        |
| 40  | (free)              | Z endstop                | Moved from pin 18 (TX1) due to EMI         |
| 37, 41, 49 | LCD options | U STEP, DIR, ENABLE (library tower) | OK while no LCD or SD card is fitted |
| 47  | (free / AUX-4)     | Storage beam CB2         | Read only by `M757`                        |
| 57, 58 | (free / AUX-1)  | U_MAX, U_MIN endstops (library beams A and B) | Plain GPIO on this build |
| 15, 57, 58, 67, 69 | Y+ header, AUX-1, thermistor inputs | only with `RMR_X1P_TOWER` (#638, off): elevator home switch, fork switch A, deck sensor's receiver, deck sensor's light (output), fork switch B | Assumed pins, see `docs/storage/X1P_FIRMWARE.md`. 67 and 69 must have no thermistor circuit on them |
| 63  | (free / AUX2_04)    | K_MIN endstop (Syringe)  | Syringe fully-open switch                  |
| 64  | (free / AUX2_05)    | K_MAX endstop (Syringe)  | Syringe fully-pushed switch, C_MAX (#284)  |

---

## Reserved / known-unusable pins

Pins to avoid reclaiming without careful review:

| Pin | Why avoid | Consequence of using anyway |
|-----|-----------|-----------------------------|
| 0, 1 | USB Serial0 (`Serial`) | Host communication at 250000 baud — breaks Marlin console if used |
| 6, 7, 8 | Timer4 OC4A/B/C — **Marlin's servo ISR timer** | `analogWrite` reprograms Timer4 under the servo ISR. Pin 6 is the lid servo; 7 is the stock SERVO0 alternate; 8 (old heater MOSFET C) is free for digital output only |
| 11  | **Timer1 OC1A — Marlin stepper ISR** | `analogWrite(11)` or timer PWM fights the stepper ISR continuously. Digital writes also unreliable. |
| 16, 17 | Serial2 / ODrive | Breaks spincoater link |
| 18  | Formerly Z endstop (TX1 / Serial1 TX) | Historically EMI-sensitive during stepper motion — not recommended for any input |
| 19, 20, 21 | K driver DIR/ENA and J STEP, on the former Serial1 RX / I2C pins | Breaks the syringe and syringe-height drives; blocks adding I2C or Serial1 devices |
| 32  | Stock `Z_MIN_PROBE_PIN` | Reclaimed if a probe option is enabled |
| 44, 45, 46 | Timer5 (OC5C/B/A). Pin 46 = Z STEP; 44 is reserved for servo P2; 45 is free for a servo or digital use | Marlin's servo ISR does not use Timer5 (it is Timer4, see Servos); this file used to say it did. Use 44 only as servo P2 |
| 50–53 | SPI (MISO, MOSI, SCK, SS) | Keep SPI whole for a future SPI device |

---

## Pin reservations (issue #276)

Granted by the control box lead; the source is `ReservedPins` in `tools/draw_wiring.py`, printed in `docs/wiring/interface.md` and checked by `tools/check_wiring_pins.py` (no reserved pin may collide with a firmware pin, a drawn pin or another reservation).

| Pin | Use | Lead | State |
|-----|-----|------|-------|
| 44 | Servo P2, the tip cap (#243) | head and dispense | reserved (`SERVO2_PIN`) |
| 64 (A10) | C_MAX (K max) endstop (#284) | head and dispense | in the firmware (`K_MAX_PIN`), not drawn |
| 65 (A11) | Y2_MIN endstop for `Y_DUAL_ENDSTOPS` (#7) | head and dispense | reserved (`Y2_MIN_PIN`) |
| 57 (A3) | U_MAX, library beam A (#275) | mask library | in the firmware (`U_MAX_PIN`), not drawn |
| 58 (A4) | U_MIN, library beam B (#275) | mask library | in the firmware (`U_MIN_PIN`), not drawn |
| 47 | C column top beam B2 (CB2, #275) | mask library | in the firmware (`RMR_BEAM_C2_PIN`), not drawn |
| 66 (A12) | Z crash switch in Gripper-B's ring float (#446, #447) | head and dispense | in the firmware (`RMR_Z_CRASH_PIN`, compiled with `RMR_HEAD_GRIPPER_B` and `RMR_Z_CRASH_FITTED`; off, #636), not drawn |
| 59 (A5) | Optional D check beam (#275) | mask library | reserved |
| 15 | I endstop, kept as the C column's top beam B1 (#275) | mask library | in the firmware (`I_MAX_PIN`) |
| 37, 41, 49 | U STEP, DIR, ENABLE (#264) | mask library | drawn and in the firmware |

Withdrawn: #250's argon pressure transducer on 57 (A3); it goes to the sensor hub (#234), or asks again when #250 is unparked. **Do not connect a storage beam to 24 V.** The beams of ADR-0033 take 3.3 to 5.5 V. The control box drawings still feed them 24 V from FB1 F1-1, until #391 changes the drawings.

---

## Known-free GPIO for future expansion

Pins below are free in the current build (`pins_RAMPS.h` + custom `pins_RAMPS_14_RMR.h` + `Configuration.h` with no LCD, no `SDSUPPORT`, every `TEMP_SENSOR_x 0`). None is checked on the board.

| Pin | AVR Port | Timer?        | Header / Label | Status in this build | Would become claimed if… |
|-----|----------|---------------|----------------|----------------------|--------------------------|
| 8   | PH5      | OC4C (Timer4) | heater MOSFET C | Free for digital output only (`MOSFET_C_PIN -1`); never `analogWrite` | A heater is defined |
| 10  | PB4      | OC2A (Timer2) | heater MOSFET A | Free for output (`MOSFET_A_PIN -1`), not verified | A heater is defined |
| 24  | PA2      | none          | old E0 ENABLE  | Free (`E0_ENABLE_PIN -1`), not verified | An extruder is defined |
| 26  | PA4      | none          | old E0 STEP    | Free (`E0_STEP_PIN -1`), not verified | An extruder is defined |
| 28  | PA6      | none          | old E0 DIR     | Free (`E0_DIR_PIN -1`), not verified | An extruder is defined |
| 45  | PL4      | OC5B (Timer5) | AUX4_05        | Free for a servo or digital use | — |
| 67–69 | PK5–PK7 (A13–A15) | none | thermistor inputs | Free while every `TEMP_SENSOR_x` is 0; analog. 67 and 69 are planned for the X1P tower (#638, off) | A temperature sensor or `RMR_X1P_TOWER` is enabled |

Used since this table was first written: 37, 41 and 49 (U axis), 47, 57 and 58 (storage beams), 39 (UV lid interlock switch, `UV_LID_INTERLOCK` disabled 2026-09-17 until the switch is wired), 42 (valve relay), 43 (motor-power sense), 63 and 64 (K endstops), 66 (A12, Z crash switch, #447); reserved: 44, 59, 65 (table above). Pins 25, 27, 29, 33 and 35 (AUX-4) are not assigned; stock RAMPS uses them only for LCD options, all off; not verified.

**Recommendation for new relay / output channels:** Prefer pins with no timer compare unit at all (the "Timer? = none" rows above). Avoid any pin labeled `OCxY` in the Mega2560 datasheet (Timer compare outputs) unless you've verified the M42.cpp patch is present *and* that specific timer is not used by Marlin (Timer0 = `millis()` and the temperature ISR (compare A), Timer1 = stepper ISR, Timer4 = servo ISR, Timer3 too above 12 servos).

**Before wiring to any "conditional" pin above:** verify the relevant `#define` is still off in `Configuration.h` — LCD displays, SDSUPPORT, and thermocouple temperature sensors are the three config changes that would reclaim pins in this table. Then ask the control box lead for the pin.

---

## Cross-references

- Firmware pin overrides: `firmware/Marlin-2.1.2.7/Marlin/src/pins/ramps/pins_RAMPS_14_RMR.h`
- Board registration: `firmware/Marlin-2.1.2.7/Marlin/src/core/boards.h` (ID 1025)
- Board routing: `firmware/Marlin-2.1.2.7/Marlin/src/pins/pins.h`
- Servo timers: `firmware/Marlin-2.1.2.7/Marlin/src/HAL/AVR/ServoTimers.h`
- Main config: `firmware/Marlin-2.1.2.7/Marlin/Configuration.h`
- Advanced config (SPINCOATER, DIRECT_PIN_CONTROL): `firmware/Marlin-2.1.2.7/Marlin/Configuration_adv.h`
- Control box interface table (pins, Pi GPIO, entries, slots): `docs/wiring/interface.md`
- Gotchas and bring-up notes: `docs/firmware/GOTCHAS.md` and `docs/firmware/BENCH_FINDINGS.md`
- User-facing usage: the root `README.md`
- ODrive J11 connector pinout image: `docs/spincoater/SpincoaterPinMap.jfif`
