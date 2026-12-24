/**
 * M750.cpp — Spincoater spin cycle
 *
 * Blocking M-code that runs a full spin cycle on the ODrive S1 via Serial2.
 * Ported from archive/spincoater-nano/SpincoaterStage/src/main.cpp v2.6 runCycle() + measureSpeed().
 *
 * Syntax:
 *   M750 [S<rpm>] [D<seconds>] [A<rise_seconds>] [C<sink_seconds>] [H<0|1>]
 *
 *   S = target RPM              (default: SPINCOATER_DEFAULT_RPM)
 *   D = hold/measure duration   (default: SPINCOATER_DEFAULT_DURATION)
 *   A = ramp-up time in seconds (default: SPINCOATER_DEFAULT_RISE)
 *   C = ramp-down time in sec   (default: SPINCOATER_DEFAULT_SINK)
 *   H = auto-home after spin    (default: SPINCOATER_DEFAULT_HOME)
 *
 * Rise/Sink times are converted to ODrive vel_ramp_rate (rev/s²) internally:
 *   accel = (rpm/60) / rise_s
 *   decel = (rpm/60) / sink_s
 *
 * Calls idle() in every blocking loop to maintain watchdog, keepalive, and M112.
 * Returns ok to host when cycle completes (or on abort).
 */

#include "../../inc/MarlinConfig.h"

#if ENABLED(SPINCOATER)

#include "../gcode.h"
#include "../../feature/spincoater.h"
#include "../../MarlinCore.h"  // idle()
#if ENABLED(RMR_GUARDS)
  #include "../../feature/rmr_guards.h"  // low-head guard (#567)
#endif
#include <math.h>

// ── Lid gate (issue #192, docs/adr/0017) ──
// Owner rule: the lid is closed before the spin coater spins above about
// 120 RPM. M750 refuses a target S above SPINCOATER_LID_MAX_OPEN_RPM unless
// servo 1 (the lid) was last commanded to LID_CLOSED_MIN_ANGLE or past it.
// The lid closes at 115 deg and opens at 30 deg; 110 leaves margin below 115
// without counting any open position as closed.
//
// This is a commanded-state check, not a sensor. servo[1].read() returns the
// angle last written to the lid servo (HAL/shared/servo.cpp, read() maps the
// stored ticks back to degrees), and that survives the 2 s detach of
// DEACTIVATE_SERVOS_AFTER_MOVE. After a reset it reads the constructor's
// DEFAULT_PULSE_WIDTH (1500 us, 93 deg), so the gate refuses until a close
// command is sent. A lid pushed open by hand while the servo is limp still
// reads closed; only the pin-39 lid switch (UV_LID_INTERLOCK) closes that gap.
// Index searches (M752, H1's search; boot() runs none since #45) are not gated: the
// owner allows them with the lid open.
#ifndef SPINCOATER_LID_MAX_OPEN_RPM
  #define SPINCOATER_LID_MAX_OPEN_RPM 120   // highest target S allowed with the lid not commanded closed
#endif
// LID_CLOSED_MIN_ANGLE (Configuration_adv.h) is the closed threshold, shared with M280 since #567.

// The gate needs a lid servo. With fewer than two servos there is no servo 1
// to read, so the build has no gate (and no lid to close).
#if HAS_SERVOS && NUM_SERVOS > 1
  #define SPINCOATER_LID_GATE 1
  #include "../../module/servo.h"
#endif

// Telemetry rate limiting
#define SPIN_TELEM_INTERVAL 200  // ms

/**
 * Emit a telemetry line: echo:SPIN TELEM: RPM=<val> POS=<val> DEG=<val>
 * Rate-limited to SPIN_TELEM_INTERVAL. Updates lastTelemRPM.
 * Returns the RPM read (or previous cached value if rate-limited).
 */
static float lastTelemRPM = 0.0f;
static millis_t lastTelemTime = 0;
// Timestamp of the last SUCCESSFUL feedback(). lastTelemTime above is only a
// rate-limit marker and is updated even when the read fails, so it cannot be
// used to detect a dead link. Loops whose exit condition depends on the
// lastTelemRPM cache must check this instead. Issue #42.
static millis_t lastTelemOkTime = 0;

static void spinTelemetry() {
  const millis_t now = millis();
  if (now - lastTelemTime < SPIN_TELEM_INTERVAL) return;
  lastTelemTime = now;

  float pos, vel;
  if (Spincoater::feedback(pos, vel)) {
    const float rpm = vel * 60.0f;
    lastTelemRPM = rpm;
    lastTelemOkTime = now;

    const float relTurns = pos - Spincoater::getHomePos();
    float deg = fmod(relTurns * 360.0f, 360.0f);
    if (deg < 0) deg += 360.0f;

    SERIAL_ECHOPGM("echo:SPIN TELEM: RPM=");
    SERIAL_ECHO(rpm);
    SERIAL_ECHOPGM(" POS=");
    SERIAL_ECHO(pos);
    SERIAL_ECHOPGM(" DEG=");
    SERIAL_ECHOLN(deg);
  }
}

// Outcome of the measure phase. Two abnormal exits need two different reports:
// an operator abort (M410 / sequencer Stop) is an orderly STOPPED, while a dead
// ODrive link or an empty sample set is an error (issue #42).
enum MeasureResult : uint8_t { MEASURE_OK, MEASURE_ABORTED, MEASURE_FAILED };

/**
 * Welford's online mean/variance with integrated telemetry.
 * Samples at 100ms intervals for dur_s seconds.
 * Reports stats via echo:SPIN DATA: lines.
 */
static MeasureResult measureSpeed(const int dur_s) {
  const millis_t sampleInterval = 100;
  const millis_t duration = (millis_t)dur_s * 1000UL;

  const millis_t startTime = millis();
  lastTelemOkTime = startTime;      // start the liveness window fresh
  millis_t lastSample = startTime;
  long   n      = 0;
  float  mean   = 0.0f;
  float  m2     = 0.0f;
  float  minRPM = 1e9f;
  float  maxRPM = -1e9f;

  while (millis() - startTime < duration) {
    #if ENABLED(EMERGENCY_PARSER)
      if (Spincoater::abortRequested) return MEASURE_ABORTED;   // RMR: aborted from the UI (M410 / seq Stop)
    #endif
    idle();  // CRITICAL: feed watchdog, process M112, send keepalive

    // Report a dead link when it happens rather than after the full dwell.
    // Without this, a mid-measure comms loss produced D seconds of silence and
    // then a statistics block built from zero samples. Issue #42.
    if (millis() - lastTelemOkTime > 3000) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: No ODrive telemetry for 3s during measure -- link lost");
      SERIAL_ECHOLNPGM("echo:SPIN STATE:MEASURE_LINK_LOST");
      return MEASURE_FAILED;
    }

    const millis_t now = millis();
    if (now - lastSample >= sampleInterval) {
      lastSample = now;

      float pos, vel;
      if (Spincoater::feedback(pos, vel)) {
        const float rpm = vel * 60.0f;
        lastTelemRPM = rpm;
        // Refresh the liveness window on every GOOD read. Without this the
        // window was armed once at :83 and never touched again, because this
        // loop does its own feedback() calls and never reaches spinTelemetry()
        // -- the only other place that refreshes it. The watchdog above then
        // fired exactly 3000 ms into MEASURING on a perfectly healthy link,
        // so no spin with D > 3 could ever complete. Observed on the bench
        // 2026-08-17: three consecutive aborts at the 3 s mark, at both
        // D10/1000 RPM and D30/5000 RPM, while the same UART carried a clean
        // M752 seconds later. Regression introduced with the watchdog itself.
        lastTelemOkTime = now;

        n++;
        const float delta  = rpm - mean;
        mean              += delta / (float)n;
        const float delta2 = rpm - mean;
        m2                += delta * delta2;

        if (rpm < minRPM) minRPM = rpm;
        if (rpm > maxRPM) maxRPM = rpm;

        // Emit telemetry from same read (no second UART round-trip)
        const float relTurns = pos - Spincoater::getHomePos();
        float deg = fmod(relTurns * 360.0f, 360.0f);
        if (deg < 0) deg += 360.0f;

        SERIAL_ECHOPGM("echo:SPIN TELEM: RPM=");
        SERIAL_ECHO(rpm);
        SERIAL_ECHOPGM(" POS=");
        SERIAL_ECHO(pos);
        SERIAL_ECHOPGM(" DEG=");
        SERIAL_ECHOLN(deg);

        lastTelemTime = millis();
      }
    }
  }

  // With no samples, minRPM/maxRPM are still their 1e9/-1e9 sentinels. Printing
  // them fed the UI stat cards a "measurement" with a 2-billion-RPM range.
  if (n == 0) {
    SERIAL_ECHOLNPGM("echo:SPIN ERR: No telemetry samples during measure -- statistics unavailable");
    SERIAL_ECHOLNPGM("echo:SPIN DATA: Samples=0");
    return MEASURE_FAILED;
  }

  const float variance = (n > 1) ? m2 / (float)n : 0.0f;
  const float stddev   = sqrt(variance);

  SERIAL_ECHOPGM("echo:SPIN DATA: Samples=");    SERIAL_ECHOLN(n);
  SERIAL_ECHOPGM("echo:SPIN DATA: MeanRPM=");    SERIAL_ECHOLN(mean);
  SERIAL_ECHOPGM("echo:SPIN DATA: StdDevRPM=");  SERIAL_ECHOLN(stddev);
  SERIAL_ECHOPGM("echo:SPIN DATA: MinRPM=");     SERIAL_ECHOLN(minRPM);
  SERIAL_ECHOPGM("echo:SPIN DATA: MaxRPM=");     SERIAL_ECHOLN(maxRPM);
  SERIAL_ECHOPGM("echo:SPIN DATA: Range=");       SERIAL_ECHOLN(maxRPM - minRPM);
  return MEASURE_OK;
}

void GcodeSuite::M750() {

  // ── Parse parameters ──
  // S is read as a long and checked against the limit first: an int is 16 bits here, so S66000
  // would wrap to 464 and pass (#567).
  const int32_t rpmAsked = parser.longval('S', SPINCOATER_DEFAULT_RPM);
  const int   dur_s  = parser.intval('D', SPINCOATER_DEFAULT_DURATION);
  const float rise_s = parser.floatval('A', SPINCOATER_DEFAULT_RISE);
  const float sink_s = parser.floatval('C', SPINCOATER_DEFAULT_SINK);
  const bool  home   = parser.boolval('H', SPINCOATER_DEFAULT_HOME);

  if (rpmAsked <= 0 || dur_s <= 0 || rise_s <= 0 || sink_s <= 0) {
    SERIAL_ECHOLNPGM("echo:SPIN ERR: All values must be > 0");
    return;
  }

  // ── Speed limit (issue #567) ──
  if (rpmAsked > SPINCOATER_MAX_RPM) {
    SERIAL_ECHOPGM("echo:SPIN ERR: SPIN_RPM_MAX -- target ");
    SERIAL_ECHO(rpmAsked);
    SERIAL_ECHOLNPGM(" RPM is above the limit of ", SPINCOATER_MAX_RPM, " RPM");
    return;
  }
  const int rpm = int(rpmAsked);

  // Clear a stale abort request. The guard below also does, then honours a Stop (M410) that comes
  // while it waits for queued moves.
  TERN_(EMERGENCY_PARSER, Spincoater::abortRequested = false);

  // ── Low-head guard (issue #567): waits for queued moves, then reads Z ──
  #if ENABLED(RMR_GUARDS)
    if (rmr_guards::refusesChuck()) return;
  #endif

  // ── Lid gate (issue #192): before any boot(), ODrive traffic or motion ──
  // rpm is the target S, or SPINCOATER_DEFAULT_RPM when S is omitted.
  #ifdef SPINCOATER_LID_GATE
    if (rpm > SPINCOATER_LID_MAX_OPEN_RPM) {
      const int lidDeg = servo[1].read();
      if (lidDeg < LID_CLOSED_MIN_ANGLE) {
        SERIAL_ECHOPGM("echo:SPIN ERR: SPIN_LID_OPEN -- lid not commanded closed (servo 1 at ");
        SERIAL_ECHO(lidDeg);
        SERIAL_ECHOLNPGM(" deg); send M280 P1 S115 first");
        return;
      }
    }
  #endif

  // ── Boot ODrive on first call ──
  if (!Spincoater::isReady()) {
    SERIAL_ECHOLNPGM("echo:SPIN STATE:BOOTING");
    if (!Spincoater::boot()) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: ODrive boot failed — check wiring and power");
      return;
    }
  }

  // ── Compute ramp rates ──
  const float targetRPS = (float)rpm / 60.0f;
  const float accel = targetRPS / rise_s;   // rev/s² for ramp-up
  const float decel = targetRPS / sink_s;   // rev/s² for ramp-down

  SERIAL_ECHOPGM("echo:SPIN OK: Cycle — RPM="); SERIAL_ECHO(rpm);
  SERIAL_ECHOPGM(" DUR=");  SERIAL_ECHO(dur_s);
  SERIAL_ECHOPGM("s RISE="); SERIAL_ECHO(rise_s);
  SERIAL_ECHOPGM("s SINK="); SERIAL_ECHO(sink_s);
  SERIAL_ECHOPGM("s HOME="); SERIAL_ECHOLN(home ? "ON" : "OFF");
  SERIAL_ECHOPGM("echo:SPIN DATA: accel="); SERIAL_ECHO(accel);
  SERIAL_ECHOPGM(" decel="); SERIAL_ECHO(decel); SERIAL_ECHOLNPGM(" rev/s2");

  // An H0 cycle runs no index search, so its TELEM: DEG is measured in
  // whatever frame the ODrive has: after a reset or a motor-power loss, one
  // anchored to where the rotor sat at ODrive power-up. H1 is not warned: its
  // search references the frame before the cycle ends, and DEG is aliased
  // while the chuck spins anyway (docs/adr/0026, issue #132).
  if (!home && !Spincoater::isFrameValid())
    SERIAL_ECHOLNPGM("echo:SPIN WARN: Frame not referenced; DEG is unreferenced until M752");

  // Reset telemetry state
  lastTelemRPM  = 0.0f;
  lastTelemTime = 0;

  // ── Connect to ODrive ──
  SERIAL_ECHOLNPGM("echo:SPIN STATE:CONNECTING");
  {
    const millis_t t0 = millis();
    while (Spincoater::getState() == ODRIVE_STATE_UNDEFINED) {
      idle();
      if (millis() - t0 > 5000) {
        SERIAL_ECHOLNPGM("echo:SPIN ERR: ODrive not responding (5s)");
        return;
      }
      safe_delay(100);
    }
  }
  SERIAL_ECHOLNPGM("echo:SPIN STATE:ODRIVE_FOUND");

  // Read Vbus
  {
    String vbus = Spincoater::readRaw("vbus_voltage");
    SERIAL_ECHOPGM("echo:SPIN DATA: Vbus=");
    SERIAL_ECHO(vbus.c_str());
    SERIAL_ECHOLNPGM("V");
  }

  // ── Enter closed-loop ──
  SERIAL_ECHOLNPGM("echo:SPIN STATE:CALIBRATING");
  if (!Spincoater::ensureClosedLoop()) {
    SERIAL_ECHOLNPGM("echo:SPIN ERR: Failed to enter closed-loop");
    return;
  }
  SERIAL_ECHOLNPGM("echo:SPIN STATE:CLOSED_LOOP");

  // ── Ramp up ──
  SERIAL_ECHOLNPGM("echo:SPIN STATE:RAMP_UP");
  Spincoater::writeRaw("axis0.controller.config.vel_ramp_rate", accel);
  safe_delay(10);

  const float cmdRPS    = (float)(rpm + 10) / 60.0f;  // slight overshoot
  const float threshRPM = (float)rpm * 0.98f;
  Spincoater::setVelocity(cmdRPS);

  // Ramp-up polling with stall detection
  lastTelemRPM = 0;
  float stallRPM = 0;
  millis_t stallCheck = millis();
  const millis_t rampStart = millis();
  millis_t rampTimeout = (millis_t)(rise_s * 3000.0f);
  if (rampTimeout < 10000) rampTimeout = 10000;

  while (lastTelemRPM < threshRPM) {
    #if ENABLED(EMERGENCY_PARSER)
      if (Spincoater::abortRequested) {
        Spincoater::abortRequested = false;
        Spincoater::setVelocity(0);
        SERIAL_ECHOLNPGM("echo:SPIN STATE:STOPPED");
        SERIAL_ECHOLNPGM("echo:SPIN OK: ABORTED");
        return;
      }
    #endif
    idle();
    spinTelemetry();

    // Hard timeout
    if (millis() - rampStart > rampTimeout) {
      SERIAL_ECHOPGM("echo:SPIN ERR: Ramp-up timeout — reached ");
      SERIAL_ECHO(lastTelemRPM);
      SERIAL_ECHOPGM(" of "); SERIAL_ECHO(threshRPM); SERIAL_ECHOLNPGM(" RPM");
      SERIAL_ECHOLNPGM("echo:SPIN STATE:RAMP_TIMEOUT");
      Spincoater::setVelocity(0);
      return;
    }

    // Stall detection: RPM hasn't increased by >50 in 3s
    if (millis() - stallCheck > 3000) {
      if (lastTelemRPM > 100 && (lastTelemRPM - stallRPM) < 50.0f) {
        SERIAL_ECHOPGM("echo:SPIN ERR: RPM stalled at ");
        SERIAL_ECHO(lastTelemRPM);
        SERIAL_ECHOPGM(" — target "); SERIAL_ECHO(threshRPM);
        SERIAL_ECHOLNPGM(" unreachable");
        SERIAL_ECHOLNPGM("echo:SPIN STATE:RAMP_STALL");
        Spincoater::setVelocity(0);
        return;
      }
      stallRPM = lastTelemRPM;
      stallCheck = millis();
    }

    safe_delay(20);
  }

  // ── Measure ──
  SERIAL_ECHOLNPGM("echo:SPIN STATE:MEASURING");
  const MeasureResult mr = measureSpeed(dur_s);
  if (mr == MEASURE_ABORTED) {   // RMR: aborted from the UI during the hold (M410 / sequencer Stop)
    Spincoater::abortRequested = false;
    Spincoater::setVelocity(0);
    SERIAL_ECHOLNPGM("echo:SPIN STATE:STOPPED");
    SERIAL_ECHOLNPGM("echo:SPIN OK: ABORTED");
    return;
  }
  if (mr == MEASURE_FAILED) {    // link lost or no samples (issue #42): an error, not a stop
    SERIAL_ECHOLNPGM("echo:SPIN ERR: Measure phase aborted -- stopping spin");
    Spincoater::setVelocity(0);
    return;
  }

  // ── Ramp down ──
  SERIAL_ECHOLNPGM("echo:SPIN STATE:RAMP_DOWN");
  Spincoater::writeRaw("axis0.controller.config.vel_ramp_rate", decel);
  Spincoater::setVelocity(0);

  // Bounded ramp-down. Two distinct failure modes need two distinct
  // discriminators, and a plain wall-clock cap conflates them:
  //
  //  * COMMS LOSS — the actual #42 bug. lastTelemRPM is a cache that only
  //    updates on a successful feedback(), so it freezes at ~target RPM and
  //    the old loop never exited. Detected by telemetry liveness.
  //  * ROTOR NOT DECELERATING — e.g. the drive self-disarmed on regen
  //    overvoltage (spincoater.h documents that risk) and the chuck is
  //    coasting. Detected by lack of RPM progress.
  //
  // A slow-but-progressing coast-down must NOT abort: comms are alive and the
  // machine is healthy, it just takes longer than any fixed wall-clock guess.
  // The ramp-up loop above has both a timeout and a progress check for exactly
  // this reason; the ramp-down needs the same pair. Issue #42.
  millis_t noProgressTimeout = (millis_t)(sink_s * 3000.0f);
  if (noProgressTimeout < 10000) noProgressTimeout = 10000;

  lastTelemOkTime      = millis();               // fresh liveness window
  millis_t progressMark = millis();              // last meaningful RPM drop
  float    progressRPM  = fabs(lastTelemRPM);
  millis_t lastReissue  = millis();

  while (fabs(lastTelemRPM) > 6.0f) {
    idle();
    spinTelemetry();

    // ASCII writes are unacknowledged; re-assert the stop in case it was lost.
    if (millis() - lastReissue > 1000) {
      Spincoater::setVelocity(0);
      lastReissue = millis();
    }

    // (1) Link liveness — the frozen-cache condition #42 is actually about.
    if (millis() - lastTelemOkTime > 3000) {
      SERIAL_ECHOPGM("echo:SPIN ERR: Ramp-down aborted, no ODrive telemetry for 3s -- last seen ");
      SERIAL_ECHO(lastTelemRPM);
      SERIAL_ECHOLNPGM(" RPM; rotor may still be spinning");
      SERIAL_ECHOLNPGM("echo:SPIN STATE:DECEL_LINK_LOST");
      // Do not disarm: with the link down neither command reaches the drive,
      // and the standing zero-velocity command is the better thing to leave.
      Spincoater::setVelocity(0);
      return;
    }

    // (2) Progress — a decelerating rotor keeps refreshing the deadline, so a
    //     long but healthy coast-down never trips this.
    const float nowRPM = fabs(lastTelemRPM);
    if (progressRPM - nowRPM > 0.5f) {
      progressRPM  = nowRPM;
      progressMark = millis();
    }
    if (millis() - progressMark > noProgressTimeout) {
      SERIAL_ECHOPGM("echo:SPIN ERR: Ramp-down stalled at ");
      SERIAL_ECHO(lastTelemRPM);
      SERIAL_ECHOLNPGM(" RPM -- not decelerating");
      SERIAL_ECHOLNPGM("echo:SPIN STATE:DECEL_STALL");
      // Telemetry is alive on this branch, so the link demonstrably works and
      // the drive is not responding to the zero-velocity command. Disarm to
      // freewheel rather than keep commanding it.
      Spincoater::setVelocity(0);
      Spincoater::forceIdle();
      return;
    }

    safe_delay(50);
  }

  // Settling
  SERIAL_ECHOLNPGM("echo:SPIN STATE:SETTLING");
  {
    const millis_t settleStart = millis();
    while (millis() - settleStart < 1000) {
      idle();
      spinTelemetry();
      safe_delay(50);
    }
  }
  SERIAL_ECHOLNPGM("echo:SPIN STATE:STOPPED");

  // ── Homing (optional) ──
  // Three outcomes (docs/adr/0026, issue #45). Every case but "settled"
  // ends ERR: CYCLE_COMPLETE_NO_HOME, so the UIs keep the lid closed
  // (docs/adr/0017).
  //
  // Whether a datum exists is read with isDatumValid(), never by comparing
  // _homePos before and after: doIndexHome() drops whole turns from the
  // datum (gotcha 20) before a settle that can still fail, so the value
  // changes while the datum stays the operator's. The old value comparison
  // printed "a first datum was established" over a datum that was only
  // normalised. doIndexHome() never sets or clears the datum, so that line
  // is gone.
  bool homeFailed = false;
  if (home) {
    switch (Spincoater::doIndexHome()) {
      case Spincoater::IndexHomeResult::Settled:
        break;

      case Spincoater::IndexHomeResult::ReferencedNoDatum:
        // The search referenced the frame and found no datum to settle to.
        // This is the only path that adopts a first datum, and only when
        // none exists (docs/adr/0002 rule 1). The rotor is not on any
        // operator mark, so the run still ends NO_HOME.
        homeFailed = true;
        SERIAL_ECHOLNPGM("echo:SPIN WARN: Index search done, no datum; adopting a first datum at the rotor, run M751 to set your intended zero");
        if (Spincoater::doSetHome()) {
          SERIAL_ECHOLNPGM("echo:SPIN WARN: Fallback home set OK");
        } else {
          SERIAL_ECHOLNPGM("echo:SPIN ERR: Fallback home failed — manual intervention required");
        }
        break;

      case Spincoater::IndexHomeResult::Failed:
        homeFailed = true;
        if (Spincoater::isDatumValid()) {
          // Re-datuming here would silently re-zero the machine on wherever
          // the rotor stopped, typically the index mark, up to a full turn
          // from the operator's M751 datum, destroying layer registration.
          // Issue #41.
          SERIAL_ECHOPGM("echo:SPIN WARN: Index homing failed — datum PRESERVED at ");
          SERIAL_ECHO(Spincoater::getHomePos());
          SERIAL_ECHOLNPGM(" turns (not re-datuming)");
        }
        else {
          // No datum, and the frame is unreferenced: the search failed before
          // it completed, or a motor-power loss voided it (issue #132). There
          // is no fallback to attempt, since doSetHome() would refuse.
          SERIAL_ECHOLNPGM("echo:SPIN ERR: Frame not referenced; run M752, then M751");
        }
        break;
    }
  }

  // Terminal line must not claim success when the rotor never reached the
  // datum. The token still contains CYCLE_COMPLETE so existing UI handlers
  // still close out the phase; rendering it as an error is tracked in #47.
  if (homeFailed)
    SERIAL_ECHOLNPGM("echo:SPIN ERR: CYCLE_COMPLETE_NO_HOME — rotor parked off datum, angular registration unverified");
  else
    SERIAL_ECHOLNPGM("echo:SPIN OK: CYCLE_COMPLETE");
}

#endif // SPINCOATER
