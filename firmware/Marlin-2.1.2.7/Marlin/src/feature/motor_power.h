/**
 * motor_power.h — RMR motor-power (E-stop) sense
 *
 * Watches the motor-contactor aux contact. When the layered E-stop removes motor
 * power (logic stays live), the firmware drives the UV lamp and valve relays OFF, aborts
 * motion, marks all axes unhomed, and refuses moves until re-homed. See Configuration_adv.h (MOTOR_POWER_SENSE) for wiring.
 *
 * With RMR_MOTOR_POWER_REQUIRED (issue #569, off until pin 43 is wired) the pin is sampled in the
 * ~1 kHz temperature ISR and G0/G1, G28, M750, M752, M280 P1 and UV lamp on are refused while
 * ok() is false.
 */
#pragma once

#include "../inc/MarlinConfig.h"

#if ENABLED(MOTOR_POWER_SENSE)

namespace motor_power {
  void task();           // periodic (idle): detect a motor-power drop
  bool ok();             // true = motor power present (the pin itself; debounced and latched with RMR_MOTOR_POWER_REQUIRED)
  bool needs_rehome();   // true = a loss occurred; re-home (G28) required before moving
  void clear_rehome();   // cleared by G28 once X, Y, Z and B are all homed (#404)
  uint16_t loss_count(); // losses seen since reset; G28 compares it across its lid check (#362)
  #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
    void poll();         // ~1 kHz, from Temperature::isr(): sample, debounce, latch a loss
  #endif
}

#if ENABLED(RMR_MOTOR_POWER_REQUIRED)
  // The reason every refusal prints (#569). The pages match "no motor power".
  #define RMR_NO_POWER_WHY "no motor power (E-stop, contactor or the wire to pin " STRINGIFY(MOTOR_POWER_SENSE_PIN) ")"
#endif

#endif // MOTOR_POWER_SENSE
