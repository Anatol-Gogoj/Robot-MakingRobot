/**
 * pins_RAMPS_14_RMR.h — Robot-Making Robot
 *
 * Based on RAMPS 1.4 with no heaters/fans and custom pin assignments.
 *
 * Architecture (v2 — axis conversion):
 *   Gantry X:        X axis   (PUL=A0, DIR=A1, ENA=38)    endstop: pin 3  (X_MIN)
 *   Gantry Y:        Y axis   (PUL=A6, DIR=A7, ENA=A2)    endstop: pin 14 (Y_MIN)
 *   Gantry Y2:       Y2 clone (PUL=36, DIR=34, ENA=30)    (follows Y)
 *   Gantry Z:        Z axis   (PUL=46, DIR=48, ENA=A8)    endstop: pin 40 (Z_MIN)
 *   Filter Feed:     I axis   (PUL=2,  DIR=9,  ENA=12)    endstop: pin 15 (I_MIN)
 *   Syringe:         E0       (PUL=13, DIR=19, ENA=20)    no endstop
 *   Syringe Height:  J axis   (PUL=21, DIR=22, ENA=31)    endstop: pin 17 (J_MIN)
 *   Gripper:         Servo 0 on GPIO 5
 *   Lid:             Servo 1 on GPIO 6 (TBD — placeholder)
 *   Solenoid:        Use M42 at runtime on your chosen pin
 *
 * G-code quick-ref (AXIS4_NAME='A', AXIS5_NAME='B'):
 *   G1 X_ Y_ F_      gantry XY
 *   G1 Z_ F_          gantry Z
 *   G1 A_ F_          filter feed      (was: T0, G1 E_)
 *   G1 E_ F_          syringe          (was: T1, G1 E_)
 *   G1 B_ F_          syringe height   (was: T2, G1 E_)
 *   G28 X Y Z A B     home all axes with endstops
 *
 * Install path:  Marlin/src/pins/ramps/pins_RAMPS_14_RMR.h
 */

// ==========================================================
//  Disable all MOSFET outputs before RAMPS include
//  (no heaters, no fans on this machine)
// ==========================================================
#define MOSFET_A_PIN   -1   // No hotend heater
#define MOSFET_B_PIN   -1   // No fan  (pin 9 reused for I-axis DIR)
#define MOSFET_C_PIN   -1   // No heated bed

// Pull in base RAMPS 1.4 pin definitions
#include "pins_RAMPS.h"

// No HEATER_0_PIN override needed: with EXTRUDERS 0 there is no hotend
// (HOTENDS 0), so Marlin never requires or drives a heater pin. The old
// dummy assignment to pin 7 was only there to satisfy the EXTRUDERS>0
// sanity check, which no longer applies after the syringe→K conversion.

// ==========================================================
//  Y2 dual-stepper pins (explicit — prevent auto-assignment
//  from E slots in pins_postprocess.h)
// ==========================================================
#undef  Y2_STEP_PIN
#undef  Y2_DIR_PIN
#undef  Y2_ENABLE_PIN
#define Y2_STEP_PIN    36   // Stock RAMPS E1 STEP slot
#define Y2_DIR_PIN     34   // Stock RAMPS E1 DIR slot
#define Y2_ENABLE_PIN  30   // Stock RAMPS E1 ENABLE slot

// ==========================================================
//  I-axis: Filter Feed (Motor 1)
//  Formerly E0 — now a homeable linear axis
// ==========================================================
#define I_STEP_PIN      2    // PUL  (stock RAMPS: X_MAX — conflict resolved below)
#define I_DIR_PIN       9    // DIR  (stock RAMPS: FAN — disabled via MOSFET_B above)
#define I_ENABLE_PIN   12    // ENA  (stock RAMPS: PS_ON — conflict resolved below)

// ==========================================================
//  K-axis: Syringe (Motor 2)
//  Formerly E0 extruder — now a homeable linear axis (G-code letter 'C')
// ==========================================================
// Disable the (now unused) E0 extruder pins
#undef  E0_STEP_PIN
#undef  E0_DIR_PIN
#undef  E0_ENABLE_PIN
#define E0_STEP_PIN    -1
#define E0_DIR_PIN     -1
#define E0_ENABLE_PIN  -1
// Syringe now drives the K axis on the same physical pins (13/19/20).
// #undef guards prevent pins_RAMPS.h / pins_postprocess.h auto-assignment from winning.
#undef  K_STEP_PIN
#undef  K_DIR_PIN
#undef  K_ENABLE_PIN
#define K_STEP_PIN     13    // PUL  (also Mega onboard LED — will flicker during moves)
#define K_DIR_PIN      19    // DIR  (Mega RX1 — OK if Serial1 unused)
#define K_ENABLE_PIN   20    // ENA  (Mega SDA — OK if I2C unused)

// ==========================================================
//  J-axis: Syringe Height (Motor 3)
//  Formerly E2 — now a homeable linear axis
// ==========================================================
#define J_STEP_PIN     21    // PUL  (Mega SCL — OK if I2C unused)
#define J_DIR_PIN      22    // DIR
#define J_ENABLE_PIN   31    // ENA

// ==========================================================
//  Pin conflict resolution
// ==========================================================

// Pin 2 is X_MAX_PIN on stock RAMPS — repurposed for I-axis STEP
#undef  X_MAX_PIN
#define X_MAX_PIN      -1

// Pin 19 is Z_MAX_PIN on stock RAMPS — repurposed for E0 DIR
#undef  Z_MAX_PIN
#define Z_MAX_PIN      -1

// Pin 12 is PS_ON_PIN on stock RAMPS — repurposed for I-axis ENABLE
#undef  PS_ON_PIN
#define PS_ON_PIN      -1

// Pin 13 is LED_PIN on many Mega configs — repurposed for E0 STEP
#ifdef LED_PIN
  #undef  LED_PIN
#endif
#define LED_PIN        -1

// Stock RAMPS E1 pins (36/34/30) are physically wired to Y2.
// Undef them so they don't collide with Y2 definitions above.
#undef  E1_STEP_PIN
#undef  E1_DIR_PIN
#undef  E1_ENABLE_PIN
#define E1_STEP_PIN    -1
#define E1_DIR_PIN     -1
#define E1_ENABLE_PIN  -1

// Stock RAMPS E2 pins — no longer used (J-axis has its own defines)
#undef  E2_STEP_PIN
#undef  E2_DIR_PIN
#undef  E2_ENABLE_PIN
#define E2_STEP_PIN    -1
#define E2_DIR_PIN     -1
#define E2_ENABLE_PIN  -1

// ==========================================================
//  Endstops
// ==========================================================

// Z endstop: pin 40 — moved from pin 18 (TX1) due to EMI false triggers
// Using Z_STOP_PIN instead of Z_MIN_PIN so pins_postprocess.h can't override it.
// postprocess.h will derive Z_MIN_PIN from Z_STOP_PIN when Z_HOME_TO_MIN is true.
#undef  Z_MIN_PIN
#undef  Z_MAX_PIN
#define Z_STOP_PIN     40    // Gantry Z endstop
#define Z_MAX_PIN      -1

// Disable Y_MAX (pin 15 repurposed for I-axis endstop)
#undef  Y_MAX_PIN
#define Y_MAX_PIN      -1

// I-axis (Filter Feed) endstop: pin 15 on RAMPS Y+ header — endstop at far end
#define I_MAX_PIN      15

// J-axis (Syringe Height) endstop: moved from pin 17 (TX2) to free Serial2 for ODrive
// Pin 17 is now Serial2 RX for spincoater ODrive S1 UART link
#define J_MIN_PIN      23

// K-axis (Syringe) endstop: NO limit switch at the fully-open (retracted) end.
// Pin 63 (A9, AUX-2 header) — plain GPIO, no timer unit, PCINT-capable (port K).
// Wire COM -> Mega GND, NO -> pin 63, NC unused; internal pullup via ENDSTOPPULLUPS.
// Logic: untriggered = HIGH, triggered = LOW (K_MIN_ENDSTOP_INVERTING true).
#undef  K_MIN_PIN
#define K_MIN_PIN      63

// K-axis (Syringe) C_MAX endstop: NO limit switch at the fully-pushed end (#284, #276).
// Pin 64 (A10, AUX-2 header): plain GPIO, no timer unit, PCINT-capable (port K). Stock RAMPS
// uses AUX2_05 (64) only for LCD/encoder/kill/TMC-SPI options, none of which this machine has.
// Wire COM -> Mega GND, NO -> pin 64, NC unused; internal pullup via ENDSTOPPULLUPS.
// Logic: untriggered = HIGH, triggered = LOW (K_MAX_ENDSTOP_INVERTING true).
// K homes to MIN and ENDSTOPS_ALWAYS_ON_DEFAULT is off, so only M119 reports it: it is no hard
// limit on a +C move (the soft endstop K_MAX_POS is). Stopping an over-push needs M120 or
// always-on endstops, which would cover every axis, the EMI-prone Z switch too (#284).
#undef  K_MAX_PIN
#define K_MAX_PIN      64

// ==========================================================
//  Servo pins
// ==========================================================

// Stock RAMPS assigns SERVO2 to pin 5 — undef to avoid duplicate claim
#undef  SERVO2_PIN

// Gripper on GPIO 5 (RAMPS SERVO2 slot — remapped to SERVO0)
#undef  SERVO0_PIN
#define SERVO0_PIN      5    // M280 P0 S<angle>

// Lid on GPIO 6 (standard RAMPS SERVO1 slot)
#undef  SERVO1_PIN
#define SERVO1_PIN   6    // M280 P1 S<angle>

// ==========================================================
//  Relay outputs (M42 DIRECT_PIN_CONTROL)
// ==========================================================
//
// Opto-isolated relay modules powered from a dedicated 3.3V buck rail that
// shares ground with the Mega. The current modules are ACTIVE-HIGH:
// M42 Pxx S1 energizes the relay, M42 Pxx S0 de-energizes it. (The original
// Bestep JQC3F-03VDC-C modules were active-LOW, S0 = ON; see claude.md
// gotcha 13.) The pin numbers and each relay's OFF level are set in
// Configuration_adv.h (UV_LAMP_PIN / SOLENOID_VALVE_PIN and their
// *_OFF_LEVEL); change the OFF level there if the module type changes.
//
// The firmware drives both pins to their OFF level early in setup(), in
// kill() (M112) and on a motor-power loss (issue #131). Between reset and
// setup() (the bootloader window) the pins are floating inputs; only a
// pull resistor on the module's IN pin holds the relay off there.
//
//   D4  = UV lamp relay        (RAMPS SERVO3 slot, OC0B / Timer0)
//   D42 = Solenoid valve relay (AUX2_08 header, PL7, pure GPIO)
//
// D42 was chosen over D11 (OC1A / stepper ISR Timer1) and D28 (E0_DIR_PIN).
// Both of those caused silent pin-fighting and M42 would appear to stop
// working after the first toggle. See Configuration_adv.h comment on
// DIRECT_PIN_CONTROL and the patch in src/gcode/control/M42.cpp that
// skips set_pwm_duty() for S<=1 so digital-only writes stay clean.
//
// Do NOT reclaim D4 or D42 for servos, fans, endstops, or other outputs
// without also updating the relay wiring, Configuration_adv.h, and any
// G-code that references them. No #define is emitted here because M42 uses
// raw pin numbers.
