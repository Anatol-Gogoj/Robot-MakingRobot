/**
 * rmr_guards.cpp - RMR guards for the spin coater's chuck, its lid and the UV lamp (issues #567, #576)
 *
 * check() is the shared rule: Z homed and trusted, no Z crash, head at or above RMR_LID_CLEAR_Z.
 * It says nothing about X, Y or B, and it knows only what the firmware was told: a head pushed
 * down by hand with the drivers off is not seen, except that M18/M84 and a motor-power loss make
 * Z untrusted or unhomed. A motor-power loss needs the contactor's aux contact on pin 43 (gotcha
 * 16): unwired, a raise that the E-stop cut short still counts to Z0 here, and so does a Z that
 * stalled. After every E-stop reset the board, look at the head, and only then send G28 (gotchas 33, 34).
 *
 * M280 P1 also waits for a turning chuck before it opens the lid (#576). G28 has its own chuck check
 * (Spincoater::lidMayOpenForHoming(), #362), which keeps the lid when the speed cannot be read.
 *
 * The lamp's state is read from its pin, not taken from M42, so a lamp turned on by any path is
 * timed. See Configuration_adv.h (RMR_GUARDS) and claude.md gotcha 33.
 */
#include "../inc/MarlinConfig.h"
#include "../HAL/shared/Delay.h"

#if ENABLED(RMR_GUARDS)

#if !(HAS_SERVOS && NUM_SERVOS > 1)
  #error "RMR_GUARDS needs the lid servo (NUM_SERVOS >= 2)."
#endif
#if !PIN_EXISTS(UV_LAMP)
  #error "RMR_GUARDS needs UV_LAMP_PIN (Configuration_adv.h)."
#endif
#if ENABLED(NO_WORKSPACE_OFFSETS)
  #error "RMR_GUARDS reads the native Z; with NO_WORKSPACE_OFFSETS a G92 would shift it."
#endif
static_assert((RMR_LID_CLEAR_Z) >= 0 && (RMR_LID_CLEAR_Z) < (Z_MAX_POS), "RMR_LID_CLEAR_Z must lie inside Z travel.");
static_assert((UV_LAMP_MAX_ON_S) > 0, "UV_LAMP_MAX_ON_S must be above 0.");

#include "rmr_guards.h"
#include "rmr_relays.h"
#include "../module/motion.h"
#include "../module/planner.h"
#include "../module/servo.h"
#if ENABLED(Z_CRASH_SENSE)
  #include "z_crash.h"
#endif
#if ENABLED(RMR_MOTOR_POWER_REQUIRED)
  #include "motor_power.h"
#endif
#if ENABLED(SPINCOATER)
  #include "spincoater.h"
#endif
#if BOTH(SPINCOATER, EMERGENCY_PARSER)
  #define RMR_GUARDS_STOP   // M410 sets Spincoater::abortRequested
#endif

namespace rmr_guards {

  // The planned Z and the Z the steppers stand at. After synchronize() they agree; taking the
  // lower head (the larger number) keeps a stale one from passing.
  static float headZ() {
    return _MAX(float(current_position.z), planner.get_axis_position_mm(Z_AXIS));
  }

  Block check() {
    // M280, M750 and M752 act when parsed, and moves sent before them may still run (gotcha 10):
    // judge the head where it ends up. While moves run, idle() runs in here, so M112, M410, a
    // motor-power loss and a Z crash are handled before the state is read.
    // A Stop (M410) during the wait must also stop the command that waits. A request from before
    // is dropped, as M750 always did. The commands queued behind this one are skipped by
    // GcodeSuite::process_next_command() (#594).
    TERN_(RMR_GUARDS_STOP, Spincoater::abortRequested = false);
    planner.synchronize();
    #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
      // First: without motor power Z is unhomed too, and "home first" would name the wrong cause (#569).
      if (!motor_power::ok()) {
        TERN_(RMR_GUARDS_STOP, Spincoater::abortRequested = false);
        return Block::NoPower;
      }
    #endif
    #if ENABLED(RMR_GUARDS_STOP)
      if (Spincoater::abortRequested) { Spincoater::abortRequested = false; return Block::Stopped; }
    #endif
    #if ENABLED(Z_CRASH_SENSE)
      // A trip unhomes Z in task(). 'pending' is a trip task() has not seen yet. A lock with Z
      // homed again is a G28 past its Z home, which clears the lock only at its end.
      if (z_crash::pending || (z_crash::locked() && !axis_was_homed(Z_AXIS))) return Block::ZCrash;
    #endif
    if (!axis_was_homed(Z_AXIS) || !axis_is_trusted(Z_AXIS)) return Block::ZNotHomed;
    if (headZ() > float(RMR_LID_CLEAR_Z)) return Block::HeadLow;
    return Block::None;
  }

  static void printWhy(const Block why) {
    switch (why) {
      case Block::Stopped:   SERIAL_ECHOPGM("stopped while waiting for a move (M410)"); break;
      case Block::ZCrash:    SERIAL_ECHOPGM("Z crash stop, home Z first (G28)"); break;
      case Block::ZNotHomed: SERIAL_ECHOPGM("Z not homed, home first (G28)"); break;
      case Block::HeadLow:
        SERIAL_ECHOPGM("head low (Z ");
        SERIAL_ECHO(headZ());
        SERIAL_ECHOPGM(", limit ");
        SERIAL_ECHO(float(RMR_LID_CLEAR_Z));
        SERIAL_ECHOPGM("), raise it first (G1 Z0)");
        break;
      #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
        case Block::NoPower: SERIAL_ECHOPGM(RMR_NO_POWER_WHY); break;
      #endif
      case Block::None: break;
    }
  }

  bool refusesChuck() {
    const Block why = check();
    if (why == Block::None) return false;
    if (why == Block::Stopped) {        // the same ending as a Stop during a spin
      SERIAL_ECHOLNPGM("echo:SPIN STATE:STOPPED");
      SERIAL_ECHOLNPGM("echo:SPIN OK: ABORTED");
      return true;
    }
    #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
      if (why == Block::NoPower) SERIAL_ECHOPGM("echo:SPIN ERR: SPIN_NO_POWER -- ");
      else
    #endif
    SERIAL_ECHOPGM("echo:SPIN ERR: SPIN_HEAD_LOW -- ");
    printWhy(why);
    SERIAL_EOL();
    return true;
  }

  // One "echo:Lid refused:" line for a reason of check().
  static bool refuseLidFor(const Block why) {
    if (why == Block::None) return false;
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Lid refused: ");
    printWhy(why);
    SERIAL_ECHOLNPGM("; lid left at ", servo[1].read(), " deg");
    return true;
  }

  bool refusesLid(const int deg) {
    // Servo::write() takes 544 and up as a pulse in microseconds: S900 is about 34 deg, open, but
    // would pass the closed threshold below with the lamp lit.
    if (deg > 180) {
      SERIAL_ECHO_MSG("Lid refused: angle above 180 deg; lid left at ", servo[1].read(), " deg");
      return true;
    }
    if (refuseLidFor(check())) return true;
    if (deg >= LID_CLOSED_MIN_ANGLE) return false;    // closing: nothing more to test

    #if ENABLED(SPINCOATER)
      // The lid opens: not over a turning chuck (#576). After a Stop (M410) M750 has already
      // ended with STATE:STOPPED while the chuck still slows down.
      float rpm;
      const Spincoater::ChuckWait chuck = Spincoater::waitForChuckStop(Spincoater::LidWaiter::M280, rpm);
      if (chuck == Spincoater::ChuckWait::Aborted) {
        SERIAL_ECHO_MSG("Lid refused: stopped while waiting for the chuck (M410); lid left at ", servo[1].read(), " deg");
        return true;
      }
      if (chuck == Spincoater::ChuckWait::Turning) {
        SERIAL_ECHO_MSG("Lid refused: chuck still turning at ", rpm, " RPM after ",
                        (SPINCOATER_G28_STOP_WAIT_MS) / 1000UL, " s; lid left at ", servo[1].read(), " deg");
        return true;
      }
      if (chuck == Spincoater::ChuckWait::Lost) {
        // It may still coast (the coast-down has never been measured). The speed was lost during this
        // check, or before it with the chuck last read as turning (#598). Refused once: sent again, the
        // command is judged by its own first read, so the lid can still be opened with the ODrive off.
        SERIAL_ECHO_MSG("Lid refused: chuck speed lost while it was turning; look at the chuck, then send it again; lid left at ", servo[1].read(), " deg");
        return true;
      }
      // The speed check calls idle(), so a motor-power loss or a Z crash can have unhomed Z since the
      // first check(). This one also clears abortRequested, which is why the Stop is read above.
      if (refuseLidFor(check())) return true;
      // A speed that was unreadable from the start, with the chuck not last read as turning, does not
      // refuse: with the ODrive off, G28 keeps the lid and sends the operator to this command, so a
      // refusal here would leave no way to open it.
      if (chuck == Spincoater::ChuckWait::Unreadable)
        SERIAL_ECHOLNPGM("echo:SPIN WARN: LID_CHUCK_UNKNOWN: chuck speed unreadable; the lid opens anyway. Look at the chuck");
    #endif

    lampOffForLid();
    return false;
  }

  bool lidMayOpenForHoming() {
    const Block why = check();
    if (why == Block::None) return true;
    SERIAL_ECHOPGM("echo:SPIN WARN: G28_LID_HELD: ");
    printWhy(why);
    SERIAL_ECHOLNPGM("; lid left at ", servo[1].read(), " deg");
    return false;
  }

  bool refusesXYHome() {
    const Block why = check();
    if (why == Block::None) return false;
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Home refused: X and Y need the head up: ");   // the pages match "Home refused: X "
    printWhy(why);
    SERIAL_EOL();
    return true;
  }

  // ---- UV lamp ----

  static bool     lampOn     = false;   // seen on, time limit running
  static millis_t lampOnMs   = 0;       // when it was first seen on
  static bool     offSeen    = false;   // every reading since offMs was OFF, while lampOn
  static millis_t offMs      = 0;

  // The lamp counts as off only once the pin has read OFF for this long. A PWM duty from
  // M42 S2..254 makes single readings go either way, and an S0/S1 pair sent back to back would
  // otherwise restart the time limit without the lamp going dark for a moment that matters.
  // Time, not a number of idle() passes: safe_delay() makes few of them during a servo move.
  #define UV_LAMP_OFF_MS 100

  static bool lampPinOn() { return READ(UV_LAMP_PIN) != UV_LAMP_OFF_LEVEL; }

  void lampOffForLid() {
    // Read the pin now: lampOn lags an M42 S0 by UV_LAMP_OFF_MS, and a cure that ended
    // just before the lid opens must not be reported. 2 ms covers two PWM periods of pin 4.
    bool wasOn = false;
    for (uint8_t i = 0; i < 20 && !wasOn; ++i) { wasOn = lampPinOn(); if (!wasOn) DELAY_US(100); }
    RmrRelays::lampOff();               // always: it costs nothing and needs no reading to be right
    lampOn = false;
    if (!wasOn) return;
    SERIAL_ECHO_MSG("UV LAMP OFF: lid opening");
  }

  void task() {
    if (lampPinOn()) {
      offSeen = false;
      if (!lampOn) { lampOn = true; lampOnMs = millis(); }
      else if (ELAPSED(millis(), lampOnMs + (UV_LAMP_MAX_ON_S) * 1000UL)) {
        RmrRelays::lampOff();
        lampOn = false;
        SERIAL_ECHO_MSG("UV LAMP OFF: time limit (", UV_LAMP_MAX_ON_S, " s)");
      }
    }
    else if (lampOn) {
      if (!offSeen) { offSeen = true; offMs = millis(); }
      else if (ELAPSED(millis(), offMs + UV_LAMP_OFF_MS)) lampOn = false;
    }
  }

} // namespace rmr_guards

#endif // RMR_GUARDS
