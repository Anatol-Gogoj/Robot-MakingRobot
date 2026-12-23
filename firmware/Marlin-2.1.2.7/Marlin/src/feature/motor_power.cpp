/**
 * motor_power.cpp — RMR motor-power (E-stop) sense
 *
 * On the layered E-stop, the second contactor removes 24V from the drivers + ODrive
 * while logic (Mega, Pi, tower) stays live. This feature reads the contactor aux so the
 * firmware reacts in software: drive the UV lamp and valve relays OFF, abort motion, drop
 * the queue, mark axes unhomed, and block further moves until re-homed. With SPINCOATER it
 * also invalidates the spin coater's encoder frame (issue #132). See Configuration_adv.h (MOTOR_POWER_SENSE).
 *
 * With RMR_MOTOR_POWER_REQUIRED (issue #569) the pin is read in two halves, like the Z crash input:
 *   poll()  runs in Temperature::isr() (~977 Hz on AVR). It debounces the pin and, on a change from
 *           present to lost, sets `pending`. Nothing else: no print, no planner call, no relay.
 *   task()  runs from idle() and does the reaction. A loss that came and went inside a servo move,
 *           where idle() does not run, is still handled.
 */
#include "../inc/MarlinConfig.h"

#if ENABLED(MOTOR_POWER_SENSE)

#if ENABLED(RMR_MOTOR_POWER_REQUIRED)
  #if DISABLED(RMR_GUARDS)
    #error "RMR_MOTOR_POWER_REQUIRED needs RMR_GUARDS: M750, M752 and the lid are refused there (issue #569)."
  #endif
  #if !(MOTOR_POWER_LOST_SAMPLES >= 1 && MOTOR_POWER_LOST_SAMPLES <= 255)
    #error "MOTOR_POWER_LOST_SAMPLES must be 1..255 samples (Configuration_adv.h)."
  #endif
  #if !(MOTOR_POWER_OK_SAMPLES >= 1 && MOTOR_POWER_OK_SAMPLES <= 255)
    #error "MOTOR_POWER_OK_SAMPLES must be 1..255 samples (Configuration_adv.h)."
  #endif
#endif

#include "motor_power.h"
#include "rmr_relays.h"
#include "../module/planner.h"
#include "../module/motion.h"
#include "../gcode/queue.h"
#if ENABLED(SPINCOATER)
  #include "spincoater.h"
#endif

namespace motor_power {

  static bool ready  = false;   // input configured yet?
  static bool armed  = false;   // have we confirmed motor power present at least once?
  static bool rehome = false;   // a loss happened → re-home required before moving
  static uint16_t losses = 0;   // losses since reset (#362); wraps after 65535, compared for change only

  #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
    static volatile bool sampling = false;  // pin configured, poll() may read it
    static volatile bool present_ = false;  // debounced state; no motor power until it is seen
    static volatile bool pending  = false;  // a loss the ISR saw and task() has not handled yet
    static uint8_t run = 0;                 // consecutive samples of the other level (ISR only)
  #endif

  static void init() {
    // From the main context: on AVR the pull-up of a pin on a high port is a read-modify-write
    // that an ISR must not interleave with.
    SET_INPUT_PULLUP(MOTOR_POWER_SENSE_PIN);
    ready = true;
    TERN_(RMR_MOTOR_POWER_REQUIRED, sampling = true);
  }

  #if ENABLED(RMR_MOTOR_POWER_REQUIRED)

    void poll() {
      if (!sampling) return;
      const bool now = READ(MOTOR_POWER_SENSE_PIN) == MOTOR_POWER_OK_STATE;
      if (now == present_) { run = 0; return; }
      if (++run < (now ? MOTOR_POWER_OK_SAMPLES : MOTOR_POWER_LOST_SAMPLES)) return;
      run = 0;
      if (!now) pending = true;    // before present_, so that ok() never reads true in between
      present_ = now;
    }

    // A loss that task() has not handled yet counts as no power, even if the power is back.
    bool ok() { return present_ && !pending; }

  #else

  bool ok() {
    if (!ready) init();
    return READ(MOTOR_POWER_SENSE_PIN) == MOTOR_POWER_OK_STATE;
  }

  #endif

  bool needs_rehome() { return rehome; }
  void clear_rehome() { rehome = false; }
  uint16_t loss_count() { return losses; }

  void task() {
    #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
      static millis_t bootLineMs = 0;       // when the "not seen" line is due
      static bool bootLineDue = true,       // motor power not seen since the reset, and not said yet
                  bootLineSaid = false;     // said: tell the operator when it comes
      if (!ready) { init(); bootLineMs = millis() + MOTOR_POWER_BOOT_LINE_MS; }

      const bool present = !pending;        // no loss waits to be handled
      if (present) {
        if (ok()) {
          if (!armed) {
            armed = true;
            bootLineDue = false;
            if (rehome || bootLineSaid) SERIAL_ECHO_MSG("Motor power restored — re-home (G28) before moving");
            bootLineSaid = false;
          }
        }
        else if (bootLineDue && ELAPSED(millis(), bootLineMs)) {
          bootLineDue = false;
          bootLineSaid = true;
          SERIAL_ECHO_MSG("Motor power not seen on pin " STRINGIFY(MOTOR_POWER_SENSE_PIN) ": moves, G28, spins and the UV lamp are refused until it is");
        }
      }
    #else
    if (!ready) init();

    static millis_t next_ms = 0;
    const millis_t now = millis();
    if (PENDING(now, next_ms)) return;
    next_ms = now + 50;   // ~20 Hz

    const bool present = ok();

    if (!armed) {
      // Only start watching once we've actually seen motor power (boot-safe: an
      // unwired pin reads "lost" forever and never arms, so it can't false-fault).
      if (present) {
        armed = true;
        if (rehome) SERIAL_ECHO_MSG("Motor power restored — re-home (G28) before moving");
      }
      return;
    }
    #endif

    if (!present) {
      // Motor power just dropped (E-stop). Steppers are already de-energized; stop the
      // firmware from stepping into dead drivers and invalidate the now-unknown position.
      // Drop the UV lamp and valve relays too, so neither stays commanded ON through the
      // E-stop or relights when the contactor is reset (issue #131).
      RmrRelays::allOff();
      planner.quick_stop();
      queue.clear();
      set_all_unhomed();
      rehome = true;
      armed  = false;
      ++losses;
      SERIAL_ECHO_MSG("MOTOR POWER LOST — motion halted; re-home (G28) required");
      // The ODrive sits behind the motor contactor, so the loss power-cycled
      // it and its encoder frame restarted unreferenced. Flags and one WARN
      // line only, printed after the line above (issue #132, docs/adr/0026).
      TERN_(SPINCOATER, Spincoater::invalidateFrame());
      TERN_(RMR_MOTOR_POWER_REQUIRED, pending = false);   // last: ok() stays false until every axis is unhomed
    }
  }

} // namespace motor_power

#endif // MOTOR_POWER_SENSE
