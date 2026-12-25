/**
 * spincoater.h — ODrive S1 raw ASCII communication layer
 *
 * Talks to an ODrive S1 over SPINCOATER_SERIAL (Serial2 on Mega 2560)
 * using the ODrive ASCII protocol. No ODriveUART library dependency.
 *
 * Ported from archive/spincoater-nano/SpincoaterStage/src/main.cpp v2.6 (Nano RP2040 test firmware).
 * Serial1 → SPINCOATER_SERIAL, Serial.print → Marlin SERIAL_ECHO macros.
 */

#pragma once

#include "../inc/MarlinConfig.h"

#if ENABLED(SPINCOATER)

// ODrive axis states (stable across firmware versions)
#define ODRIVE_STATE_UNDEFINED                  0
#define ODRIVE_STATE_IDLE                       1
#define ODRIVE_STATE_FULL_CALIBRATION_SEQUENCE  3
#define ODRIVE_STATE_ENCODER_INDEX_SEARCH       6
#define ODRIVE_STATE_CLOSED_LOOP_CONTROL        8

// Longest G28 and M280 P1 wait for a turning chuck to stop before the lid moves
// (issues #362, #576). PROVISIONAL: the coast-down from speed has never been
// measured (gotcha 21, #80). The bound only trades a held lid against a longer
// wait: a chuck that still turns at the bound keeps the lid where it is (safe).
// The sequencer's G28 step allows 240 s; a full X Y Z A B home from the far ends
// takes about 63 s (travel over homing feedrate, 57 s, plus bumps and servo
// delays), so about 94 s with this wait and a dead-link read. Its M280 step
// allows 90 s, against this wait plus the 2 s servo move.
#ifndef SPINCOATER_G28_STOP_WAIT_MS
  #define SPINCOATER_G28_STOP_WAIT_MS 30000UL
#endif

namespace Spincoater {

  /**
   * Initialize Serial2 at SPINCOATER_BAUD.
   * Called once on first M750/M751/M752 invocation.
   */
  void init();

  /**
   * Bring the link up: flush, probe the ODrive UART (strict Vbus read, 15 s
   * timeout), leave the axis IDLE in VELOCITY control / VEL_RAMP input mode,
   * print OK: READY. Runs no index search and no settle, never moves the
   * chuck, and never writes the datum or the frame flag (docs/adr/0026 D1,
   * issue #45). Returns true if the ODrive answered.
   */
  bool boot();

  /** True after a successful boot(): the link is up. Says nothing about the frame or a datum. */
  bool isReady();

  /**
   * True while the encoder frame is index-referenced (docs/adr/0026 D1):
   * set by a completed index search, cleared on reset, when a search starts,
   * and by a motor-power loss. DEG means a fixed chuck angle only while true.
   */
  bool isFrameValid();

  /**
   * Motor-power loss (issue #132): the ODrive behind the motor contactor has
   * power-cycled. Clears the frame flag and the link flag, so the next
   * M750/M751/M752 re-probes the link through boot(); bumps the loss counter
   * that voids an index search in progress; prints
   * WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG
   * if the frame was valid. Keeps the datum (_homePos, _datumSet).
   * Called from motor_power::task(), so from idle(): flags and one print
   * only, no ODrive traffic, no idle()/safe_delay().
   */
  void invalidateFrame();

  /**
   * Read an ODrive property: sends "r <property>\n", returns response string.
   * Timeout 500ms. Returns empty string on failure.
   */
  String readRaw(const char* property);

  /**
   * Write an ODrive property: sends "w <property> <value>\n".
   */
  void writeRaw(const char* property, float value);

  /**
   * Read position + velocity via "f 0\n" → "<pos> <vel>\n".
   * Returns true on success, fills pos (turns) and vel (turns/s).
   *
   * Requires a complete newline-terminated reply and strictly numeric tokens:
   * a truncated or corrupted line is a FAILED read, never a pos=0/vel=0
   * reading. Issue #44.
   */
  bool feedback(float &pos, float &vel);

  /**
   * feedback() twice, requiring the two reads to be CONSISTENT with each
   * other and with the measured velocity. A pure corruption filter — it works
   * at any rotor speed, including a freewheeling coast-down, because the
   * position window is predicted from the velocity rather than fixed.
   *
   * For one-shot decisions that move the datum or judge whether the rotor has
   * stopped; too slow for telemetry loops (up to 6 UART round trips). Retries
   * three times and calls idle(). Returns false only when no consistent pair
   * could be obtained, which callers must treat as "refuse to act". Issue #44.
   */
  bool feedbackStable(float &pos, float &vel);

  /**
   * Command velocity: "v 0 <rps> 0\n"
   */
  void setVelocity(float rps);

  /**
   * Read axis state: "r axis0.current_state\n" → int.
   * Returns ODRIVE_STATE_UNDEFINED on timeout.
   */
  int getState();

  /**
   * Set axis state: "w axis0.requested_state <state>\n"
   */
  void setState(int state);

  /**
   * Clear ODrive errors: "sc\n"
   * NOTE: this wipes active_errors and disarm_reason — always call
   * reportFault() BEFORE this if you need to know why something failed.
   */
  void clearErrors();

  /**
   * Read axis0.procedure_result (ODrive 0.6.x). 0 == SUCCESS.
   * Returns -1 if the value could not be read or was not numeric — callers
   * must treat -1 as "unverified", NOT as failure, so an older firmware that
   * lacks the property cannot brick a working machine. Issue #43.
   */
  int getProcedureResult();

  /**
   * Dump axis0.procedure_result / active_errors / disarm_reason to serial.
   * MUST be called before any clearErrors(). Issue #43.
   */
  void reportFault(const char* context);

  /**
   * Command IDLE and verify the axis actually reached it, re-issuing the
   * request (ASCII writes are unacknowledged). Called on every failure exit
   * so a bailing routine never leaves the ODrive executing a procedure —
   * e.g. still rotating in ENCODER_INDEX_SEARCH. Issue #41.
   * Returns true if IDLE was confirmed within timeout_ms.
   */
  bool forceIdle(uint16_t timeout_ms = 3000);

  /**
   * Emergency stop: request ODrive IDLE (disarm → freewheel).
   * Fire-and-forget by design — callable from kill(), where blocking on a
   * reply is not allowed. Never calls idle()/safe_delay: kill() is reached
   * from idle(), so re-entering idle() here would recurse. Run before
   * minkill()'s cli() so TX drains promptly (the AVR core self-polls if
   * interrupts are off, so even a late call completes).
   * Freewheel was chosen over commanded decel: no confirmed brake resistor,
   * so regen from a high-RPM chuck could overvolt the DC bus (issue #40).
   */
  void emergencyStop();

  /**
   * Startup safety disarm, called once from setup(): if the Mega was reset
   * mid-spin (host reconnect DTR, watchdog, power blip), the ODrive keeps
   * spinning at the last commanded velocity. Request IDLE so a reboot never
   * leaves the rotor running unattended (issue #40).
   */
  void startupSafetyDisarm();

  /**
   * Enter closed-loop control, running full calibration if needed.
   * Calls idle() internally. Returns true on success.
   */
  bool ensureClosedLoop();

  /** The three ways doIndexHome() can end (docs/adr/0026, issue #45). */
  enum class IndexHomeResult : uint8_t {
    Settled,             // search completed, rotor reached the datum (within 1.08 deg; the angle at rest is in HomeSettleErr)
    ReferencedNoDatum,   // search completed, no datum, settle skipped
    Failed               // search failed, or the settle to the datum failed
  };

  /**
   * Encoder index search, then a trapezoidal settle back to the saved datum.
   * Clears the frame flag on entry and sets it once the search completes
   * (procedure_result 0, or unreadable per docs/adr/0003), so a failed
   * search leaves the frame unreferenced. A motor-power loss while it runs
   * (invalidateFrame(), issue #132) fails it: before the search completes
   * the frame is never set, after it no success is reported, no settle
   * starts, and M750 H1's fallback doSetHome() is refused. Never sets or clears the datum
   * (docs/adr/0002 rule 1): with no datum it skips the settle and returns
   * ReferencedNoDatum. With a datum it drops whole turns from it before the
   * settle (gotcha 20), which keeps its angle. The motor stays on until the
   * chuck stands, and HomeSettleErr is the angle after it is off (issue #616).
   * Physically rotates the chuck. Calls idle() internally.
   */
  IndexHomeResult doIndexHome();

  /**
   * Set the current encoder position as the 0 deg datum (M751, and M750 H1's
   * fallback). Refused while the frame is not index-referenced
   * (ERR: Frame not referenced; run M752, then M751), on an unstable read,
   * and on a moving axis. Returns true on success.
   */
  bool doSetHome();

  /**
   * Get current absolute degrees from home datum, normalized to [0, 360).
   */
  float getDegreesFromHome();

  /**
   * Get the home position reference (turns).
   */
  float getHomePos();

  /**
   * Cooperative abort flag: set by the M410/quickstop path (temperature.cpp) and
   * polled by M750 so a running spin cycle can be stopped from the UI (sequencer
   * Stop) without a full machine kill. M750 zeroes the rotor and returns.
   */
  extern volatile bool abortRequested;
  void requestAbort();

  /** Stop the rotor, but ONLY if the ODrive was initialised — safe to call from
   * kill(): if no spin ran this session the ODrive serial isn't begun and a
   * setVelocity() would block forever in Serial.flush(). Also a no-op after a
   * motor-power loss until the next boot() (invalidateFrame(), issue #132); the
   * ODrive has no power then, and kill() still runs emergencyStop(). */
  void safeStop();

  /**
   * True once a real 0 deg datum has been established (M751, or M750 H1's
   * fallback doSetHome() after a completed search found none; never boot()).
   * False means getHomePos() is its 0.0f initial value or a stale leftover.
   *
   * doIndexHome() leaves any EXISTING datum untouched, and since #45 nothing
   * re-datums after a failed home. A caller that adopts a first datum (M750
   * H1, after a completed search) must first check that this returns false:
   * otherwise it would re-zero the machine on wherever the rotor stopped, up
   * to a full turn from the operator's datum. Issue #41.
   */
  bool isDatumValid();

  /** What readChuckMotion() found (issue #362). */
  enum class ChuckMotion : uint8_t {
    Stopped,     // two consistent reads, |speed| at or below SPINCOATER_STOPPED_RPM
    Turning,     // two consistent reads, |speed| above it
    Unreadable   // no consistent pair: link down, ODrive unpowered or booting. Never "stopped"
  };

  /**
   * One chuck speed check: init(), then feedbackStable() (up to three tries of
   * two feedback() reads, each bounded at 200 ms and bailing on M112, about
   * 0.75 s on a dead link). Never runs boot(), so it adds no 15 s probe and
   * writes nothing to the ODrive. Fills rpm (signed) only when the result is
   * not Unreadable. Calls idle(), so a motor-power loss is handled during it
   * (relays off, issue #131); G28 kills on a loss seen across its check.
   * Issue #362.
   */
  ChuckMotion readChuckMotion(float &rpm);

  /** How waitForChuckStop() ended (issue #576). */
  enum class ChuckWait : uint8_t {
    Stopped,      // the chuck reads stopped
    Turning,      // still turning at the end of the wait
    Unreadable,   // no usable speed at the first check
    Lost,         // seen turning, here or in the last good reading before (M280 P1, #598), then
                  // no usable speed at the end of the wait
    Aborted       // a Stop (M410) came during the check; only for LidWaiter::M280
  };

  /** Who waits: it picks the line that announces the wait, and the rules below. */
  enum class LidWaiter : uint8_t { G28, M280 };

  /**
   * Read the chuck speed, and while it turns wait up to SPINCOATER_G28_STOP_WAIT_MS
   * for it to stop, polling with idle()/safe_delay(), so M112 still kills. Prints
   * one line when a wait begins, and nothing else. Fills rpm with the last speed read.
   * The two callers differ in three points:
   *  - G28 ends the wait at the first unreadable speed: it keeps its lid on
   *    Unreadable and Lost alike. M280 P1 opens the lid on Unreadable but not
   *    on Lost, so it polls on to the end of the wait: a chuck whose ODrive lost
   *    power may still coast, and a short glitch must not end the wait.
   *  - A speed that is unreadable at the first check counts for M280 P1 as lost while
   *    turning if the last good reading, from any command, was above
   *    SPINCOATER_STOPPED_RPM (issue #598). Lost clears that memory, so the same
   *    command sent again gets Unreadable. A Stop during the wait keeps it.
   *  - A Stop (M410) ends the check for M280 P1 only. The caller must have
   *    cleared abortRequested before; it is cleared again here when reported.
   */
  ChuckWait waitForChuckStop(const LidWaiter who, float &rpm);

  /**
   * G28's check before it moves the lid (issue #362, ADR-0017): returns true
   * when the chuck reads stopped, at once or within SPINCOATER_G28_STOP_WAIT_MS
   * (polled with idle()/safe_delay(), so M112 still kills). Returns false, after
   * printing one
   *   echo:SPIN WARN: G28_LID_HELD: ...
   * line, when the chuck still turns at the bound or its speed cannot be read
   * (owner decision recorded in the #362 PR). The caller then leaves the lid
   * where it is. lidDeg is servo 1's last commanded angle (servo[1].read()),
   * printed as "lid left at <n> deg" so the UIs' lid tracking (lidTrackTx,
   * which sets 30 deg on every G28 TX) can take the real angle from the line.
   */
  bool lidMayOpenForHoming(const int lidDeg);

} // namespace Spincoater

#endif // SPINCOATER
