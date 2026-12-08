/**
 * z_crash.cpp - RMR always-on Z crash input (issue #447, the firmware half of #446)
 *
 * The switch is normally closed, wired from RMR_Z_CRASH_PIN to 0 V with the internal pull-up:
 * closed = Z_CRASH_CLOSED_STATE (LOW) = no crash; open, a broken lead or no switch = HIGH = crash.
 *
 * Two halves, because a trip must act within milliseconds but the planner and the command queue
 * may only be emptied from the main context:
 *   poll()  runs in Temperature::isr() (~977 Hz on AVR), next to endstops.poll(). It keeps its own
 *           run counter, so chatter on any endstop (the shared noise filter, gotcha 9) cannot delay
 *           it. The debounce is asymmetric: open after Z_CRASH_DEBOUNCE consecutive open samples,
 *           closed (armed) only after Z_CRASH_ARM_SAMPLES consecutive closed samples. The state
 *           starts as open at boot. The slow arm keeps two things from becoming trips: the input
 *           cap, which reads LOW at power-up until the pull-up has charged it (up to 0.46 ms with
 *           10 nF and no external pull-up), and switch bounce when the float releases. The closed -> open edge is a trip: it sets
 *           `pending` and calls stepper.quick_stop(), which only sets the stepper's abort flag
 *           (ISR-safe), so the running block stops at the next stepper ISR. While `pending` is set
 *           the stepper ISR takes no new block (holdSteppers()), so nothing queued starts.
 *           Planner::quick_stop() is not called here: from an ISR it would race the main context's
 *           buffer_line() writing block_buffer_head (the reason EMERGENCY_PARSER defers M410 to
 *           Temperature::task() too). A state that merely stays open aborts nothing, so the Z-up
 *           recovery move and G28's Z home can run.
 *   task()  runs from idle(): empties the planner and the command queue, then clears `pending`,
 *           unhomes Z and prints one echo: line. Once the planner is idle again (about 1 s) it
 *           resyncs the position from the stepper counts, and G28 does the same right after its
 *           first synchronize().
 *
 * See Configuration_adv.h (Z_CRASH_SENSE) and claude.md gotcha 32.
 */
#include "../inc/MarlinConfig.h"

#if ENABLED(Z_CRASH_SENSE)

#if !PIN_EXISTS(RMR_Z_CRASH)
  #error "Z_CRASH_SENSE needs RMR_Z_CRASH_PIN (pins_RAMPS_14_RMR.h, the control box lead's pin table)."
#endif
#if !defined(Z_CRASH_DEBOUNCE) || Z_CRASH_DEBOUNCE < 1 || Z_CRASH_DEBOUNCE > 255
  #error "Z_CRASH_DEBOUNCE must be 1..255 samples (Configuration_adv.h)."
#endif
#if !defined(Z_CRASH_ARM_SAMPLES) || Z_CRASH_ARM_SAMPLES < Z_CRASH_DEBOUNCE || Z_CRASH_ARM_SAMPLES > 255
  #error "Z_CRASH_ARM_SAMPLES must be Z_CRASH_DEBOUNCE..255 samples (Configuration_adv.h)."
#endif

#include "z_crash.h"
#include "../module/planner.h"
#include "../module/stepper.h"
#include "../module/motion.h"
#include "../gcode/queue.h"
#include "../lcd/marlinui.h"   // GET_TEXT_F(MSG_KILL_HOMING_FAILED)
#include "../MarlinCore.h"     // kill()

namespace z_crash {

  static volatile bool ready   = false;  // pin configured (main context, first idle())
  static volatile bool closed  = false;  // debounced state; open until the switch is seen closed
  volatile bool pending = false;         // tripped in the ISR, task() has not emptied the planner yet
  static volatile bool lock    = false;  // tripped; G0/G1 refused until homed() clears it
  static volatile uint8_t trips = 0;     // trips since reset (8 bits: one atomic read on AVR)
  static uint8_t run = 0;                // consecutive samples of the other level (ISR only)
  static bool resync_due = false;        // main context only: see resync()
  static bool in_homing  = false;        // main context only: G28 past its Z home (setHoming())

  static void init() {
    // Configured from the main context: on AVR a pull-up write on a high port is a
    // read-modify-write that the ISR must not interleave with.
    SET_INPUT_PULLUP(RMR_Z_CRASH_PIN);
    ready = true;
  }

  void poll() {
    if (!ready) return;

    const bool nowClosed = READ(RMR_Z_CRASH_PIN) == Z_CRASH_CLOSED_STATE;
    if (nowClosed == closed) { run = 0; return; }
    if (++run < (nowClosed ? Z_CRASH_ARM_SAMPLES : Z_CRASH_DEBOUNCE)) return;

    run = 0;
    closed = nowClosed;
    if (nowClosed) return;               // open -> closed: armed again, nothing else to do

    // closed -> open: a trip.
    lock    = true;
    pending = true;                      // the stepper ISR takes no new block from here on
    ++trips;
    stepper.quick_stop();                // and drops the one it is running at its next run
  }

  bool isOpen() { return !closed; }
  bool locked() { return lock; }
  uint8_t tripCount() { return trips; }
  void setHoming(const bool on) { in_homing = on; }

  // G28's own checks: before a servo move (safe_delay() does not run idle(), so task() may not
  // have run yet) and at its end. task() first prints the trip line if idle() has not, so the
  // console shows the cause above the kill.
  void killIfTrippedSince(const uint8_t before) {
    if (trips == before) return;
    in_homing = false;
    task();
    kill(GET_TEXT_F(MSG_KILL_HOMING_FAILED));
  }

  void homed() {
    // End of G28. A trip unhomes Z, so Z homed here means it homed since the last trip.
    if (lock && !pending && closed && axis_was_homed(Z_AXIS)) lock = false;
  }

  void resync() {
    // Take the position the steppers actually reached, so the axes that stay homed plan their
    // next move from where they stopped (what quickstop_stepper() does for M410). Done only
    // once the planner is idle: task() may run inside idle() while an outer G0/G1 waits for a
    // free planner block; that call returns false while cleaning_buffer_counter runs (about
    // 1 s after planner.quick_stop()) and then sets current_position to its own target, so a
    // resync made inside the same idle() would be overwritten.
    if (!resync_due || planner.busy()) return;
    resync_due = false;
    set_current_from_steppers_for_axis(ALL_AXES_ENUM);
    sync_plan_position();
  }

  void task() {
    if (!ready) init();
    if (pending) {
      planner.quick_stop();           // drop every queued block, abort the current one, refuse new ones ~1 s
      pending = false;                // the planner is empty: the stepper ISR may take blocks again
      queue.clear();
      set_axis_never_homed(Z_AXIS);   // the head stopped against something: Z is not trusted
      resync_due = true;
      SERIAL_ECHO_MSG("Z CRASH STOP -- motion halted; re-home (G28) required");
      // A trip inside G28, after its Z home: kill now, with the cause on the console above. G28
      // would otherwise carry on once the planner clears: the lid wait (up to 30 s), the servo
      // moves and the later homes (Y, B, X, the towers) would run with the head at crash height.
      // kill() from idle() has a precedent in the thermal kill through manage_heater().
      if (in_homing) { in_homing = false; kill(GET_TEXT_F(MSG_KILL_HOMING_FAILED)); }
    }
    resync();
  }

} // namespace z_crash

#endif // Z_CRASH_SENSE
