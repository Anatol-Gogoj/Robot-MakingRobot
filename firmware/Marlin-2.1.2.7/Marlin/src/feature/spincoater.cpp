/**
 * spincoater.cpp — ODrive S1 raw ASCII communication layer
 *
 * Direct port of archive/spincoater-nano/SpincoaterStage/src/main.cpp v2.6 ODrive wrappers.
 * All Serial1 calls → SPINCOATER_SERIAL, all Serial.print → Marlin serial macros.
 *
 * IMPORTANT: Every cycle-level blocking loop calls idle()/safe_delay() to
 * feed the watchdog, dispatch M112, and emit HOST_KEEPALIVE busy messages.
 * The short reply-wait loops (<= 500 ms) instead poll
 * emergency_parser.killed_by_M112 directly and bail out early so the
 * caller's next idle() can dispatch the kill.
 */

#include "../inc/MarlinConfig.h"

#if ENABLED(SPINCOATER)

#include "spincoater.h"
#include "spincoater_core.h"
#include "../MarlinCore.h"       // idle()

#if ENABLED(EMERGENCY_PARSER)
  #include "e_parser.h"          // emergency_parser.killed_by_M112
#endif

#include <limits.h>              // INT_MAX / INT_MIN for strict int parsing

// Shorthand for the ODrive serial port
#define ODRIVE_SERIAL SPINCOATER_SERIAL

// AVR println() sends \r\n but ODrive ASCII protocol expects bare \n.
// This helper sends just \n after a print().
#define ODRIVE_NEWLINE() ODRIVE_SERIAL.write('\n')

// Longest wait for the chuck to coast below 0.05 turns/s after an index
// search that found no datum (docs/adr/0026, #80 step 1, brought forward by
// #45 for the no-datum path only). PROVISIONAL: the coast-down time after the
// search has never been measured (#201, gotcha 21); #80 measures it, replaces
// this value and moves the define to Configuration_adv.h.
#ifndef SPINCOATER_COAST_TIMEOUT_MS
  #define SPINCOATER_COAST_TIMEOUT_MS 10000
#endif

// The chuck-stopped check of G28 (issue #362, ADR-0017) and M280 P1 (#576)
// before they move the lid. The longest wait is SPINCOATER_G28_STOP_WAIT_MS
// (spincoater.h).
// The stop threshold is M750's ramp-down exit, |RPM| <= 6 (0.1 rev/s), the
// speed below which the UIs already reopen the lid after a spin (#191).
#ifndef SPINCOATER_STOPPED_RPM
  #define SPINCOATER_STOPPED_RPM 6.0f
#endif
// Pause between speed checks during that wait.
#define SPINCOATER_G28_POLL_MS 250

// Module state
static bool     _initialized = false;
static bool     _ready       = false;
static float    _homePos     = 0.0f;   // encoder position (turns) at last home datum
// True once a real datum has been established: by M751 (doSetHome()), or by
// M750 H1's fallback doSetHome() after a completed index search found no
// datum. boot() never sets it (docs/adr/0026, issue #45). While false,
// _homePos is its 0.0f initial value or a stale leftover and is not a
// meaningful reference. An existing operator-set datum must never be silently
// overwritten by whatever position a failed home happened to stop at.
// Issue #41, docs/adr/0002.
static bool     _datumSet    = false;
// True while the encoder frame is index-referenced, so that pos_estimate
// modulo one turn means a fixed chuck angle (docs/adr/0026 D1). False after a
// reset: the ODrive does not index-search on power-up. Set only by an index
// search that completed (procedure_result 0, or unreadable per
// docs/adr/0003); cleared when doIndexHome() starts, so a search that fails
// leaves it false. Neither changes _homePos or _datumSet. doSetHome() (M751)
// is refused while it is false. Issue #45. A motor-power loss also clears it
// (invalidateFrame(), issue #132): the ODrive sits behind the motor
// contactor, so the loss power-cycles it and its frame restarts unreferenced.
static bool     _frameValid  = false;
// Counts motor-power losses (invalidateFrame()). doIndexHome() snapshots it
// when the search starts and references the frame only if it is unchanged
// when the search completes: a loss during the search may have restarted the
// ODrive, which then reports IDLE and a fresh procedure_result for a search it
// never finished. docs/adr/0026 D1, issue #132. 16 bits: motor_power::task()
// polls at 20 Hz, so even a chattering contact cannot wrap it back to the
// snapshot within one search (under 45 s, 900 polls, 450 losses).
static uint16_t _frameLossCount = 0;
// The chuck speed of the last good reading, whoever asked for it, and whether it
// was above SPINCOATER_STOPPED_RPM. If the link is lost while it turns, the chuck
// may still coast although no speed can be read, so M280 P1 then waits and
// refuses once (issue #598). Written only by noteChuckSpeed() and by that
// refusal: a failed reading and a motor-power loss (invalidateFrame()) leave it
// alone, since neither stops the chuck.
static float    _lastRpm     = 0.0f;
static bool     _lastTurning = false;

static void noteChuckSpeed(const float vel) {
  _lastRpm = vel * 60.0f;
  _lastTurning = fabs(_lastRpm) > SPINCOATER_STOPPED_RPM;
}

// ═══════════════════════════════════════════════════════════════════════════
//  Strict numeric parsing  (issue #44)
//
//  Arduino's String::toFloat()/toInt() silently return 0 for non-numeric
//  text, and the only gate on an "f 0" reply used to be "contains a space".
//  One corrupted byte therefore produced a perfectly plausible pos=0/vel=0
//  reading — and this machine has documented stepper-EMI history while the
//  ODrive ASCII protocol carries no checksum, so application-level validation
//  is the only defence. Reject anything that is not a complete, well-formed
//  number rather than laundering it into a zero.
// ═══════════════════════════════════════════════════════════════════════════

static bool parseStrictFloat(const String &s, float &out) {
  const unsigned int len = s.length();
  if (len == 0) return false;
  unsigned int i = (s[0] == '+' || s[0] == '-') ? 1 : 0;
  bool digits = false, dot = false, expSeen = false;
  for (; i < len; ++i) {
    const char c = s[i];
    if (c >= '0' && c <= '9') { digits = true; continue; }
    if (c == '.' && !dot && !expSeen) { dot = true; continue; }
    if ((c == 'e' || c == 'E') && digits && !expSeen) {
      expSeen = true;
      digits  = false;                      // exponent needs its own digits
      if (i + 1 < len && (s[i + 1] == '+' || s[i + 1] == '-')) ++i;
      continue;
    }
    return false;                           // any other character invalidates
  }
  if (!digits) return false;
  out = s.toFloat();
  return true;
}

static bool parseStrictInt(const String &s, int &out) {
  const unsigned int len = s.length();
  if (len == 0 || len > 11) return false;      // 11 = sign + 10 digits (long)
  unsigned int i = (s[0] == '+' || s[0] == '-') ? 1 : 0;
  if (i >= len) return false;
  for (; i < len; ++i) if (s[i] < '0' || s[i] > '9') return false;

  // Range-check before narrowing. int is 16-bit on AVR, so without this a
  // corrupted all-digit reply could wrap into a valid-looking axis state, or
  // into procedure_result == 0 (SUCCESS). Issue #44.
  const long v = s.toInt();
  if (v > (long)INT_MAX || v < (long)INT_MIN) return false;
  out = (int)v;
  return true;
}

// ═══════════════════════════════════════════════════════════════════════════
//  Init / Boot
// ═══════════════════════════════════════════════════════════════════════════

volatile bool Spincoater::abortRequested = false;
void Spincoater::requestAbort() { abortRequested = true; }
void Spincoater::safeStop() { if (isReady()) setVelocity(0); }  // no-op before a boot, and after a motor-power loss until the next boot (#132); kill() still runs emergencyStop()

void Spincoater::init() {
  if (_initialized) return;
  ODRIVE_SERIAL.begin(SPINCOATER_BAUD);
  _initialized = true;
}

void Spincoater::emergencyStop() {
  init();
  // Request IDLE twice — the ASCII link has no acknowledgements, so a single
  // write can be lost. No replies are read and no idle()/safe_delay is called:
  // this must be safe from inside kill() (see spincoater.h).
  for (uint8_t i = 0; i < 2; ++i) {
    ODRIVE_SERIAL.print("w axis0.requested_state ");
    ODRIVE_SERIAL.print(ODRIVE_STATE_IDLE);
    ODRIVE_NEWLINE();
    ODRIVE_SERIAL.flush();  // Blocks (~2.3 ms) until TX complete. The AVR core
                            // self-polls if interrupts are off, but run this
                            // before minkill()'s cli() so TX drains promptly.
  }
}

void Spincoater::startupSafetyDisarm() {
  emergencyStop();
}

bool Spincoater::boot() {
  init();

  // Flush any stale data from previous session / brown-out
  ODRIVE_SERIAL.print(""); ODRIVE_NEWLINE();
  ODRIVE_SERIAL.flush();
  safe_delay(50);
  while (ODRIVE_SERIAL.available()) ODRIVE_SERIAL.read();

  // ── Probe ODrive UART (15s timeout) ──
  SERIAL_ECHOLNPGM("echo:SPIN STATE:WAITING_ODRIVE");
  const millis_t bootStart = millis();
  bool odriveFound = false;
  while (millis() - bootStart < 15000) {
    idle();
    String vb = readRaw("vbus_voltage");
    float vbv;
    // Strict parse: a garbled reply must not be accepted as a live ODrive.
    // Issue #44.
    if (parseStrictFloat(vb, vbv) && vbv > 1.0f) {
      SERIAL_ECHOPGM("echo:SPIN DATA: Vbus=");
      SERIAL_ECHO(vb.c_str());
      SERIAL_ECHOLNPGM("V");
      odriveFound = true;
      break;
    }
    safe_delay(500);
  }

  if (!odriveFound) {
    SERIAL_ECHOLNPGM("echo:SPIN ERR: ODrive not detected (15s timeout)");
    _ready = false;
    return false;
  }

  // Link only (docs/adr/0026 D1, issue #45). boot() used to run an index
  // search and a settle here and then write the datum from wherever the
  // rotor stopped: a cold M751 turned the chuck to the index mark before it
  // captured the operator's zero, and a cold M752 searched twice. It now
  // runs no search and no settle, never moves the chuck, and never writes
  // _homePos, _datumSet or _frameValid. Only doIndexHome() (M752, M750 H1)
  // references the frame.
  //
  // Leave the axis IDLE in velocity mode. M750 never sets the input mode,
  // and its "v" command sets only the control mode, so the VEL_RAMP write
  // here is what makes the spin ramp.
  setState(ODRIVE_STATE_IDLE);
  safe_delay(100);
  writeRaw("axis0.controller.config.control_mode", 2.0f);  // VELOCITY
  writeRaw("axis0.controller.config.input_mode", 2.0f);    // VEL_RAMP
  safe_delay(10);

  SERIAL_ECHOLNPGM("echo:SPIN OK: READY");
  _ready = true;
  return true;
}

bool Spincoater::isReady() { return _ready; }

bool Spincoater::isFrameValid() { return _frameValid; }

// Called from motor_power::task(), that is from idle(), which the blocking
// M750/M752 loops call. So: flags and one print only. No ODrive traffic (the
// ODrive has just lost power, and an exchange here would nest inside the
// caller's own), and no idle()/safe_delay(), which would re-enter
// motor_power::task(). docs/adr/0026 D1, issue #132.
void Spincoater::invalidateFrame() {
  ++_frameLossCount;
  // The next M750/M751/M752 re-probes the link through boot(), which since
  // #45 writes no datum, so this re-datums nothing.
  _ready = false;
  if (_frameValid) {
    _frameValid = false;
    SERIAL_ECHOLNPGM("echo:SPIN WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG");
  }
  // The last chuck speed is kept too: the chuck coasts on without power (#598).
  // _homePos and _datumSet are kept: whether the datum's fraction of a turn
  // survives an ODrive power cycle is #132's bench step 1. Only if it does
  // not does a loss clear the datum too (the second WARN in the ADR).
}

// ═══════════════════════════════════════════════════════════════════════════
//  Raw ASCII ODrive communication
// ═══════════════════════════════════════════════════════════════════════════

String Spincoater::readRaw(const char* property) {
  while (ODRIVE_SERIAL.available()) ODRIVE_SERIAL.read();  // drain stale

  ODRIVE_SERIAL.print("r ");
  ODRIVE_SERIAL.print(property); ODRIVE_NEWLINE();
  ODRIVE_SERIAL.flush();

  const millis_t t0 = millis();
  String response = "";
  bool gotLine = false;
  while (millis() - t0 < 500) {
    // Bail on M112 so the caller's next idle() can dispatch kill() (issue #40)
    if (TERN0(EMERGENCY_PARSER, emergency_parser.killed_by_M112)) break;
    if (ODRIVE_SERIAL.available()) {
      char c = ODRIVE_SERIAL.read();
      if (c == '\n') { gotLine = true; break; }
      if (c != '\r') response += c;
    }
  }
  // A timeout part-way through a line is a FAILED read, not a short one. The
  // old code returned whatever bytes had arrived, so a truncated reply became
  // a truncated *value*. Issue #44.
  if (!gotLine) return "";

  response.trim();
  return response;
}

void Spincoater::writeRaw(const char* property, float value) {
  while (ODRIVE_SERIAL.available()) ODRIVE_SERIAL.read();
  ODRIVE_SERIAL.print("w ");
  ODRIVE_SERIAL.print(property);
  ODRIVE_SERIAL.print(" ");
  ODRIVE_SERIAL.print(value, 4); ODRIVE_NEWLINE();
  ODRIVE_SERIAL.flush();
}

bool Spincoater::feedback(float &pos, float &vel) {
  while (ODRIVE_SERIAL.available()) ODRIVE_SERIAL.read();
  ODRIVE_SERIAL.print("f 0"); ODRIVE_NEWLINE();
  ODRIVE_SERIAL.flush();

  const millis_t t0 = millis();
  String resp = "";
  bool gotLine = false;
  while (millis() - t0 < 200) {
    // Bail on M112 so the caller's next idle() can dispatch kill() (issue #40)
    if (TERN0(EMERGENCY_PARSER, emergency_parser.killed_by_M112)) break;
    if (ODRIVE_SERIAL.available()) {
      char c = ODRIVE_SERIAL.read();
      if (c == '\n') { gotLine = true; break; }
      if (c != '\r') resp += c;
    }
  }
  if (!gotLine) return false;          // truncated reply is a failed read

  resp.trim();
  const int sp = resp.indexOf(' ');
  if (sp <= 0) return false;

  String tokPos = resp.substring(0, sp);   tokPos.trim();
  String tokVel = resp.substring(sp + 1);  tokVel.trim();

  float p, v;
  if (!parseStrictFloat(tokPos, p)) return false;
  if (!parseStrictFloat(tokVel, v)) return false;

  pos = p;
  vel = v;
  noteChuckSpeed(v);
  return true;
}

bool Spincoater::feedbackStable(float &pos, float &vel) {
  // Two consecutive CONSISTENT reads. Strict parsing rejects malformed lines,
  // but a corrupted line can still be well-formed by chance; requiring two
  // reads to agree makes a one-off corruption harmless for decisions that move
  // the datum or judge whether the rotor has stopped.
  //
  // The agreement window is derived from the MEASURED velocity rather than
  // being a fixed position tolerance. A fixed window is really a stationarity
  // test — at a ~4 ms round trip, 0.01 turns is a hard ~150 RPM ceiling — and
  // these calls happen right after an index search, when the ODrive has
  // disarmed and the chuck is freewheeling well above that. Predicting the
  // expected travel keeps this a pure corruption check that works at any
  // speed: a chance-well-formed corrupt sample disagrees by orders of
  // magnitude, while a smoothly coasting rotor agrees. Issue #44.
  float p1, v1, p2, v2;
  for (uint8_t attempt = 0; attempt < 3; ++attempt) {
    idle();
    const millis_t t1 = millis();
    if (feedback(p1, v1)) {
      const millis_t t2 = millis();
      if (feedback(p2, v2)) {
        const millis_t t3 = millis();
        // Generous span: both round trips, plus a floor for millis() coarseness.
        const float dt     = (float)(t3 - t1) * 0.001f + 0.002f;
        const float posTol = 0.01f + fabs(v1) * dt * 3.0f;   // 3x slack
        const float velTol = 0.05f + fabs(v1) * 0.2f;        // allows decel
        if (fabs(p2 - p1) < posTol && fabs(v2 - v1) < velTol) {
          pos = p2;
          vel = v2;
          return true;
        }
      }
    }
    safe_delay(50);
  }
  return false;
}

void Spincoater::setVelocity(float rps) {
  while (ODRIVE_SERIAL.available()) ODRIVE_SERIAL.read();
  ODRIVE_SERIAL.print("v 0 ");
  ODRIVE_SERIAL.print(rps, 4);
  ODRIVE_SERIAL.print(" 0"); ODRIVE_NEWLINE();
  ODRIVE_SERIAL.flush();
}

int Spincoater::getState() {
  String resp = readRaw("axis0.current_state");
  int st;
  // Strict parse: a garbled reply must land on UNDEFINED explicitly rather
  // than via toInt()'s silent 0-for-garbage. Issue #44.
  if (parseStrictInt(resp, st) && st >= 0 && st <= 20) return st;
  return ODRIVE_STATE_UNDEFINED;
}

void Spincoater::setState(int state) {
  while (ODRIVE_SERIAL.available()) ODRIVE_SERIAL.read();
  ODRIVE_SERIAL.print("w axis0.requested_state ");
  ODRIVE_SERIAL.print(state); ODRIVE_NEWLINE();
  ODRIVE_SERIAL.flush();
}

void Spincoater::clearErrors() {
  while (ODRIVE_SERIAL.available()) ODRIVE_SERIAL.read();
  ODRIVE_SERIAL.print("sc"); ODRIVE_NEWLINE();
  ODRIVE_SERIAL.flush();
  safe_delay(50);
  while (ODRIVE_SERIAL.available()) ODRIVE_SERIAL.read();  // drain response
}

// ═══════════════════════════════════════════════════════════════════════════
//  Fault introspection and safe shutdown  (issues #41, #43)
// ═══════════════════════════════════════════════════════════════════════════

int Spincoater::getProcedureResult() {
  String r = readRaw("axis0.procedure_result");
  r.trim();
  int v;
  if (!parseStrictInt(r, v)) return -1;   // unreadable/non-numeric → unverified
  return v;
}

void Spincoater::reportFault(const char* context) {
  // Read BEFORE any clearErrors(): "sc" wipes active_errors and disarm_reason.
  SERIAL_ECHOPGM("echo:SPIN ERR: fault @ ");
  SERIAL_ECHOLN(context);

  String pr = readRaw("axis0.procedure_result");
  String ae = readRaw("axis0.active_errors");
  String dr = readRaw("axis0.disarm_reason");

  SERIAL_ECHOPGM("echo:SPIN DATA: procedure_result=");
  if (pr.length()) SERIAL_ECHO(pr.c_str()); else SERIAL_ECHOPGM("<no reply>");
  SERIAL_EOL();
  SERIAL_ECHOPGM("echo:SPIN DATA: active_errors=");
  if (ae.length()) SERIAL_ECHO(ae.c_str()); else SERIAL_ECHOPGM("<no reply>");
  SERIAL_EOL();
  SERIAL_ECHOPGM("echo:SPIN DATA: disarm_reason=");
  if (dr.length()) SERIAL_ECHO(dr.c_str()); else SERIAL_ECHOPGM("<no reply>");
  SERIAL_EOL();
}

bool Spincoater::forceIdle(uint16_t timeout_ms/*=3000*/) {
  setState(ODRIVE_STATE_IDLE);
  const millis_t t0 = millis();
  while (millis() - t0 < timeout_ms) {
    idle();
    if (getState() == ODRIVE_STATE_IDLE) return true;
    setState(ODRIVE_STATE_IDLE);   // re-issue; ASCII writes are unacknowledged
    safe_delay(100);
  }
  SERIAL_ECHOLNPGM("echo:SPIN ERR: Could not confirm ODrive IDLE -- axis may still be executing");
  return false;
}

// Best-effort unwind used by every exit of doIndexHome() after the control
// mode may have been switched to POSITION/TRAP_TRAJ: stop the axis and put
// it back in the velocity mode the rest of the firmware expects.
static void idleAndRestoreVelocityMode() {
  Spincoater::forceIdle();
  Spincoater::writeRaw("axis0.controller.config.control_mode", 2.0f);  // VELOCITY
  Spincoater::writeRaw("axis0.controller.config.input_mode", 2.0f);    // VEL_RAMP
  safe_delay(10);
}

// ═══════════════════════════════════════════════════════════════════════════
//  Enter closed-loop control, calibrating if needed
// ═══════════════════════════════════════════════════════════════════════════

bool Spincoater::ensureClosedLoop() {
  int attempts = 0, calAttempts = 0;
  // Wall-clock bound on the OUTER retry loop. The attempt counter alone was
  // not a real bound once the inner calibration wait could take ~60 s: 50
  // attempts x ~60 s is ~50 minutes of blocked Marlin, indistinguishable from
  // the hang #42 describes. Issue #42.
  const millis_t clStart = millis();
  while (getState() != ODRIVE_STATE_CLOSED_LOOP_CONTROL) {
    idle();
    if (++attempts > 50) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: Could not enter closed loop (50 attempts)");
      forceIdle();
      return false;
    }
    if (millis() - clStart > 90000) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: Closed-loop entry timeout (90s)");
      reportFault("closed-loop entry timeout");
      forceIdle();
      return false;
    }

    clearErrors();
    setState(ODRIVE_STATE_CLOSED_LOOP_CONTROL);
    safe_delay(100);

    if (getState() == ODRIVE_STATE_IDLE) {
      // A full calibration physically energises and rotates the motor. If one
      // completes and the axis still refuses to arm, that is a hard fault --
      // do not re-run it up to 50 times (the clearErrors() above also wipes
      // the evidence each round). Issue #42.
      if (calAttempts >= 2) {
        SERIAL_ECHOLNPGM("echo:SPIN ERR: Axis will not arm after 2 full calibrations");
        reportFault("closed-loop refused after full calibration");
        forceIdle();
        return false;
      }
      calAttempts++;
      SERIAL_ECHOLNPGM("echo:SPIN STATE:FULL_CALIBRATION");
      setState(ODRIVE_STATE_FULL_CALIBRATION_SEQUENCE);

      // Bounded wait. This was unbounded: after a comms loss getState()
      // returns ODRIVE_STATE_UNDEFINED forever, which never equals IDLE, so
      // Marlin hung here indefinitely with the watchdog fed by idle() and no
      // error emitted. Motor + encoder calibration takes tens of seconds;
      // 60 s is generous. Issue #42.
      const millis_t calStart = millis();
      while (getState() != ODRIVE_STATE_IDLE) {
        idle();
        if (millis() - calStart > 60000) {
          SERIAL_ECHOLNPGM("echo:SPIN ERR: Full calibration timeout (60s)");
          reportFault("full calibration timeout");
          forceIdle();
          return false;
        }
        safe_delay(100);
      }
    }
  }
  return true;
}

// ═══════════════════════════════════════════════════════════════════════════
//  Encoder index search with trapezoidal settle
//  References the frame (_frameValid); never sets or clears the datum.
//  It only drops whole turns from _homePos, which keeps its angle.
// ═══════════════════════════════════════════════════════════════════════════

Spincoater::IndexHomeResult Spincoater::doIndexHome() {
  init();  // ensure serial is up

  // Fail closed (docs/adr/0026 D1): from here until the search is confirmed
  // complete the frame is not trusted. Any exit before that point leaves it
  // invalid, so M751 is refused until a search completes. A failed search
  // may be an encoder fault or an ODrive reset that pin 43 did not see.
  _frameValid = false;
  // A motor-power loss from here on voids this search (issue #132).
  const uint16_t lossSnapshot = _frameLossCount;

  SERIAL_ECHOLNPGM("echo:SPIN STATE:HOMING");

  // Verify ODrive responding
  const millis_t t0 = millis();
  while (getState() == ODRIVE_STATE_UNDEFINED) {
    idle();
    if (millis() - t0 > 5000) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: ODrive not responding");
      return IndexHomeResult::Failed;
    }
    safe_delay(100);
  }

  // Step 1: Ensure IDLE (can't go CL → INDEX_SEARCH directly)
  if (getState() != ODRIVE_STATE_IDLE) {
    SERIAL_ECHOLNPGM("echo:SPIN STATE:ENTERING_IDLE");
    if (!forceIdle(3000)) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: Could not enter IDLE before index search");
      return IndexHomeResult::Failed;
    }
    safe_delay(200);
  }

  // Step 2: Command encoder index search
  setState(ODRIVE_STATE_ENCODER_INDEX_SEARCH);

  const millis_t transitionStart = millis();
  millis_t extraWindow = 0;         // credit back time spent reporting a fault
  bool enteredSearch = false, faultReported = false;
  while (millis() - transitionStart < 3000 + extraWindow) {
    idle();
    int st = getState();
    if (st == ODRIVE_STATE_ENCODER_INDEX_SEARCH) {
      enteredSearch = true;
      SERIAL_ECHOLNPGM("echo:SPIN STATE:INDEX_SEARCH_ACTIVE");
      break;
    }
    if (millis() - transitionStart > 500 && st == ODRIVE_STATE_IDLE) {
      // Capture why it was refused BEFORE clearErrors() wipes the evidence.
      if (!faultReported) {
        faultReported = true;
        const millis_t snapStart = millis();
        reportFault("index search request refused (axis stayed IDLE)");
        extraWindow += millis() - snapStart;
      }
      clearErrors();
      setState(ODRIVE_STATE_ENCODER_INDEX_SEARCH);
    }
    safe_delay(50);
  }

  if (!enteredSearch) {
    // A real index search is a multi-second physical rotation, so this is
    // never "the search completed between polls" — the request was refused.
    // Previously reported as STATE:INDEX_FOUND_INSTANT and treated as
    // success, which is what let a failed home look like a good one. #43.
    SERIAL_ECHOPGM("echo:SPIN ERR: Index search never started, state=");
    SERIAL_ECHOLN(getState());
    if (!faultReported) reportFault("index search never entered state 6");
    forceIdle();
    return IndexHomeResult::Failed;
  }

  // Wait for completion. The axis returns to IDLE after BOTH a successful and
  // a failed procedure, so reaching IDLE proves nothing on its own —
  // procedure_result is the discriminator, checked immediately below. #43.
  const millis_t homeStart = millis();
  while (getState() != ODRIVE_STATE_IDLE) {
    idle();
    if (millis() - homeStart > 30000) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: Index search timeout (30s)");
      reportFault("index search timeout");
      // The axis is STILL executing the search. Stop it before returning, or
      // the caller's fallback will take a datum from a rotating axis. #41.
      forceIdle();
      return IndexHomeResult::Failed;
    }
    safe_delay(100);
  }

  // Verify the procedure actually succeeded.
  {
    const int pr = getProcedureResult();
    if (pr > 0) {                    // read successfully, and not SUCCESS
      SERIAL_ECHOPGM("echo:SPIN ERR: Index search failed, procedure_result=");
      SERIAL_ECHOLN(pr);
      reportFault("index search procedure_result != 0");
      forceIdle();
      return IndexHomeResult::Failed;
    }
    if (pr < 0)                      // unreadable → unverified, NOT failed
      SERIAL_ECHOLNPGM("echo:SPIN WARN: Could not read axis0.procedure_result -- index result unverified");
  }

  // A motor-power loss while the search ran restarted the ODrive, which then
  // reports IDLE and a procedure_result for a search that did not reference
  // this frame. Treat the search as failed and leave the frame unreferenced.
  // The comparison and the write below run with no idle() between them:
  // getProcedureResult() reads with readRaw(), which polls the UART only, so
  // motor_power::task() cannot run in between (docs/adr/0026 D1, #132). The
  // firmware's MOTOR POWER LOST line has already said why; the ODrive is
  // IDLE (the loop above saw it), so there is nothing to stop.
  if (_frameLossCount != lossSnapshot) return IndexHomeResult::Failed;

  // The search completed (or is unverified, docs/adr/0003): the frame is
  // index-referenced. From here on only a motor-power loss clears it again
  // (invalidateFrame(), issue #132), and the exits below check for that, so
  // a loss after this point cannot end in a success marker. Issue #45.
  _frameValid = true;

  safe_delay(300);  // encoder settle

  // No datum: the frame is referenced and there is nothing to settle to.
  // Skip the settle and say so; never invent a datum from wherever the rotor
  // sits (issue #41, docs/adr/0002 rule 1). M752 ends with
  // OK: FRAME_REFERENCED, and M750 H1 adopts a first datum through
  // doSetHome(). This replaced "ERR: No valid home datum -- refusing settle",
  // which failed every cold M752 (docs/adr/0026 D2).
  if (!isDatumValid()) {
    SERIAL_ECHOLNPGM("echo:SPIN WARN: Frame referenced, no datum; settle skipped, run M751 to set the zero");

    // The axis is IDLE after the search, so the chuck freewheels. With a
    // datum the closed-loop settle below brakes it; here nothing does. Wait
    // for it to coast below 0.05 turns/s (docs/adr/0002 rule 2), so that
    // M750 H1's fallback doSetHome() meets a stopped chuck and M752 does not
    // report success while it still turns. A failed read counts as "not yet
    // stopped". On a timeout carry on: doSetHome() refuses a moving axis
    // with its own ERR:, and M752 then ends OK: FRAME_REFERENCED with the
    // chuck still turning. safe_delay()/idle() keep M112 dispatching.
    // docs/adr/0026 #80 step 1, brought forward for this path by #45.
    const millis_t coastStart = millis();
    while (millis() - coastStart < SPINCOATER_COAST_TIMEOUT_MS) {
      idle();
      float coastPos, coastVel;
      if (feedback(coastPos, coastVel) && fabs(coastVel) < 0.05f) break;
      safe_delay(50);
    }
    // The search loop above already confirmed IDLE. A forceIdle() here could
    // only add an ERR: line ahead of the OK: FRAME_REFERENCED success marker.
    //
    // A motor-power loss during the settle delay or the coast wait cleared
    // the frame and printed its WARN (invalidateFrame()). The frame this
    // search referenced is gone, so this is no longer a success: M752 must
    // not print OK: FRAME_REFERENCED, and M750 H1 must not adopt a datum.
    // Issue #132.
    if (!_frameValid) return IndexHomeResult::Failed;
    return IndexHomeResult::ReferencedNoDatum;
  }

  // Bring the datum into the current encoder frame before settling to it.
  {
    float guard_pos, guard_vel;
    // Fail closed: the old form short-circuited, so a failed read SKIPPED the
    // guard entirely and let the doomed move proceed. Issue #44.
    if (!feedbackStable(guard_pos, guard_vel)) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: No stable position read before settle -- refusing to move");
      forceIdle();
      return IndexHomeResult::Failed;
    }

    // The index search references position MODULO ONE TURN. It corrects the
    // fractional position within a revolution and leaves the integer turn
    // count accumulating, because pos_estimate is a continuous multi-turn
    // value (pos_vel_mapper.config.circular == false).
    //
    // Measured on the bench 2026-08-13: two index searches, several hand
    // turns apart, both landed at fractional position 0.38 -- 0.38 and
    // 0.3757, agreeing within 1.8 deg against a measured settle error of
    // 0.86 deg (read as the motor went off, not at rest: issue #616).
    //
    // So an ABSOLUTE multi-turn comparison against the datum is meaningless.
    // fullcode.gcode:36 spins ~833 turns, after which the datum is always
    // hundreds of turns away in absolute terms and a fraction of a turn away
    // in the only sense that matters. The old >1-turn guard therefore refused
    // every post-spin home on a completely healthy machine. Issue #55.
    //
    // Normalise the datum into the current frame by dropping whole turns.
    // This is NOT the destructive auto-re-datuming that #41 removed: the
    // angular meaning is preserved EXACTLY. Only the accumulated turn count
    // changes, and fmod((pos - _homePos) * 360, 360) -- what DEG reports --
    // is invariant under it.
    //
    // Relaxing only the COMPARISON would have been wrong. 't 0 <_homePos>'
    // would still command a trapezoidal move to a position hundreds of turns
    // away at vel_limit 0.25 turns/s: the doomed multi-thousand-turn crawl
    // the original guard existed to prevent. Normalising fixes the comparison
    // AND the target.
    const float whole_turns = roundf(_homePos - guard_pos);
    if (whole_turns != 0.0f) {
      _homePos -= whole_turns;
      SERIAL_ECHOPGM("echo:SPIN DATA: DatumNormalised turns=");
      SERIAL_ECHO((int)whole_turns);
      SERIAL_ECHOPGM(" newHomePos=");
      SERIAL_ECHOLN(_homePos);
    }
    // After this, |_homePos - guard_pos| <= 0.5 by construction, so the
    // settle below is always a sub-turn move.
  }

  // A motor-power loss since the search (the settle delay, the stable read)
  // restarted the ODrive in an unreferenced frame: a settle to _homePos would
  // turn the chuck to an arbitrary angle. Skip it. The ODrive is IDLE (it has
  // just powered up, or the search left it there). Issue #132.
  if (!_frameValid) return IndexHomeResult::Failed;

  // Step 3: Re-enter position mode and return to the saved home datum.
  SERIAL_ECHOLNPGM("echo:SPIN STATE:HOME_SETTLE");

  writeRaw("axis0.controller.config.control_mode", 3.0f);   // POSITION
  writeRaw("axis0.controller.config.input_mode", 5.0f);     // TRAP_TRAJ
  writeRaw("axis0.trap_traj.config.vel_limit", 0.25f);
  writeRaw("axis0.trap_traj.config.accel_limit", 0.5f);
  writeRaw("axis0.trap_traj.config.decel_limit", 0.5f);
  safe_delay(10);

  setState(ODRIVE_STATE_CLOSED_LOOP_CONTROL);

  // Bounded poll for arming. This was a single getState() sample taken 100 ms
  // after the request with no else branch: a slow or refused arm silently
  // skipped the entire return-to-datum move and still reported success. #43.
  bool armed = false;
  const millis_t armStart = millis();
  while (millis() - armStart < 2000) {
    idle();
    if (getState() == ODRIVE_STATE_CLOSED_LOOP_CONTROL) { armed = true; break; }
    safe_delay(50);
  }

  if (!armed) {
    SERIAL_ECHOLNPGM("echo:SPIN ERR: Could not enter closed loop -- return to datum skipped");
    reportFault("closed-loop arm refused before settle");
    idleAndRestoreVelocityMode();
    return IndexHomeResult::Failed;
  }

  while (ODRIVE_SERIAL.available()) ODRIVE_SERIAL.read();
  ODRIVE_SERIAL.print("t 0 ");
  ODRIVE_SERIAL.print(_homePos, 4);
  ODRIVE_NEWLINE();
  ODRIVE_SERIAL.flush();

  // The first reading within 0.003 turns and below 0.05 turns/s passes the home.
  // On the braking ramp that reading can come 0.9 deg early with the chuck still
  // turning, so the motor stays on until the chuck stands (issue #616). A chuck
  // that hunts or sticks short leaves this wait after SPINCOATER_STILL_MAX_MS
  // and has passed all the same.
  float pos = 0, vel = 0;
  SpincoaterCore::SettleRule<SPINCOATER_STILL_READS> settle(millis(), 8000, SPINCOATER_STILL_TURNS, SPINCOATER_STILL_MAX_MS);
  while (settle.timeCheck(millis()) == SpincoaterCore::Settle::Wait) {
    idle();
    if (feedback(pos, vel)
        && settle.reading(pos - _homePos, vel, SpincoaterCore::floatStep(pos), millis()) == SpincoaterCore::Settle::Done) break;
    safe_delay(50);
  }

  bool homed = settle.passed();   // gates OK: INDEX_COMPLETE and the return value

  if (!homed) {
    SERIAL_ECHOLNPGM("echo:SPIN DATA: HomeSettle timeout (8s)");   // the axis did not reach the datum: say so

    // The datum is never moved by a failed settle. The original VanVersion
    // fallback adopted the stop position unconditionally, which silently
    // re-zeroed the machine on whatever angle the rotor happened to reach,
    // destroying layer-to-layer registration on the most common failure
    // path (issue #41). A datum always exists here (the no-datum case
    // returned before the settle), so this branch only reports the miss.
    // Stable read: a bench operator will use the reported offset to
    // diagnose the settle, so a single corrupted line must not decide it.
    // Issue #44.
    float fallback_pos, fallback_vel;
    if (feedbackStable(fallback_pos, fallback_vel)) {
      float off = fmod((fallback_pos - _homePos) * 360.0f, 360.0f);
      if (off < 0) off += 360.0f;
      SERIAL_ECHOPGM("echo:SPIN WARN: Settle failed — datum PRESERVED at ");
      SERIAL_ECHO(_homePos);
      SERIAL_ECHOPGM(" turns; rotor stopped ");
      SERIAL_ECHO(off);
      SERIAL_ECHOLNPGM(" deg away");
    }
    else {
      SERIAL_ECHOLNPGM("echo:SPIN WARN: Settle failed — datum PRESERVED (rotor position unreadable)");
    }
  }

  // Return to IDLE, restore velocity mode
  idleAndRestoreVelocityMode();

  // The motor is off (forceIdle() has printed an ERR: if it could not confirm that),
  // and its magnets may still pull the chuck a little. Read the angle until the chuck
  // rests: this is the angle that the next layer gets (#616).
  SpincoaterCore::RestRule<SPINCOATER_STILL_READS> rest(SPINCOATER_STILL_TURNS);
  bool posRead = false;
  if (homed) {
    const millis_t restStart = millis();
    while (millis() - restStart < SPINCOATER_REST_MAX_MS) {
      idle();
      float p, v;
      if (feedback(p, v)) {
        pos = p; vel = v; posRead = true;
        if (rest.reading(pos - _homePos, SpincoaterCore::floatStep(pos))) break;
      }
      safe_delay(50);
    }
  }
  else
    posRead = feedback(pos, vel);

  // A motor-power loss during the arm, the settle or the readings above
  // (invalidateFrame() has printed its WARN): whatever they saw was measured in
  // a frame that no longer holds, so the datum was not reached in any sense that
  // matters, and no angle at rest is reported. Issue #132. Nothing below calls idle().
  if (!_frameValid) homed = false;

  // Report the angle at rest, then the position. A chuck that rests off the zero
  // is a warning and not a failure, until the bench shows what it can hold (#616).
  if (homed) {
    const float restDeg = fabs(pos - _homePos) * 360.0f;
    const SpincoaterCore::Rest at = rest.result(SPINCOATER_STILL_TURNS);
    if (at != SpincoaterCore::Rest::Unreadable) {
      SERIAL_ECHOPGM("echo:SPIN DATA: HomeSettleErr=");
      SERIAL_ECHO(restDeg);
      SERIAL_ECHOLNPGM(" deg");
    }
    switch (at) {
      case SpincoaterCore::Rest::OnTarget: break;
      case SpincoaterCore::Rest::OffTarget:
        SERIAL_ECHOPGM("echo:SPIN WARN: Chuck rests ");
        SERIAL_ECHO(restDeg);
        SERIAL_ECHOPGM(" deg from the zero angle (goal ");
        SERIAL_ECHO((SPINCOATER_STILL_TURNS) * 360.0f);
        SERIAL_ECHOLNPGM(")");
        break;
      case SpincoaterCore::Rest::Moving:
        SERIAL_ECHOPGM("echo:SPIN WARN: Chuck not at rest yet, last read ");
        SERIAL_ECHO(restDeg);
        SERIAL_ECHOLNPGM(" deg from the zero angle");
        break;
      case SpincoaterCore::Rest::Unreadable:
        SERIAL_ECHOLNPGM("echo:SPIN WARN: Angle at rest not readable");
        break;
    }
  }

  if (posRead) {
    float deg = fmod((pos - _homePos) * 360.0f, 360.0f);
    if (deg < 0) deg += 360.0f;
    SERIAL_ECHOPGM("echo:SPIN TELEM: RPM=");
    SERIAL_ECHO(vel * 60.0f);
    SERIAL_ECHOPGM(" POS=");
    SERIAL_ECHO(pos);
    SERIAL_ECHOPGM(" DEG=");
    SERIAL_ECHOLN(deg);
  }

  if (homed) SERIAL_ECHOLNPGM("echo:SPIN OK: INDEX_COMPLETE");
  else       SERIAL_ECHOLNPGM("echo:SPIN ERR: INDEX_INCOMPLETE -- datum not reached");
  return homed ? IndexHomeResult::Settled : IndexHomeResult::Failed;
}

// ═══════════════════════════════════════════════════════════════════════════
//  Set current position as 0° datum
// ═══════════════════════════════════════════════════════════════════════════

bool Spincoater::doSetHome() {
  init();

  // A datum is an angle in the index-referenced frame. Before a completed
  // index search the frame is anchored to wherever the rotor sat at ODrive
  // power-up, so a datum taken there means nothing after the next search.
  // Refuse; M751() then prints ERR: HOME_SET_FAILED. docs/adr/0026 D1, #45.
  if (!_frameValid) {
    SERIAL_ECHOLNPGM("echo:SPIN ERR: Frame not referenced; run M752, then M751");
    return false;
  }

  // Setting the datum is the single most consequential read in the subsystem:
  // one bad value silently redefines zero for every layer that follows. Use a
  // stable double-read rather than the bespoke single-shot parse this used to
  // carry (which had the same "space means valid" weakness as feedback()).
  // Issue #44.
  float pos, vel;
  if (!feedbackStable(pos, vel)) {
    SERIAL_ECHOLNPGM("echo:SPIN ERR: Could not obtain a stable ODrive position -- home NOT set");
    return false;
  }

  // Refuse to datum a moving axis. M750's H1 fallback calls this right
  // after an index search, where the rotor may still be coasting; a datum
  // captured mid-rotation is meaningless. Issue #41.
  if (fabs(vel) > 0.05f) {
    SERIAL_ECHOPGM("echo:SPIN ERR: Refusing to set home, axis moving at ");
    SERIAL_ECHO(vel * 60.0f);
    SERIAL_ECHOLNPGM(" RPM");
    return false;
  }

  // feedbackStable() calls idle(), so a motor-power loss may have cleared the
  // frame since the check at the top (invalidateFrame(), issue #132). Check
  // again: from here to the write below nothing calls idle(). Same refusal
  // as a cold M751.
  if (!_frameValid) {
    SERIAL_ECHOLNPGM("echo:SPIN ERR: Frame not referenced; run M752, then M751");
    return false;
  }

  _homePos = pos;
  _datumSet = true;

  SERIAL_ECHOPGM("echo:SPIN DATA: HomePos=");
  SERIAL_ECHOLN(pos);

  // Emit telemetry with DEG=0.00
  SERIAL_ECHOPGM("echo:SPIN TELEM: RPM=");
  SERIAL_ECHO(vel * 60.0f);
  SERIAL_ECHOPGM(" POS=");
  SERIAL_ECHO(pos);
  SERIAL_ECHOLNPGM(" DEG=0.00");

  SERIAL_ECHOLNPGM("echo:SPIN OK: HOME_SET");
  return true;
}

// ═══════════════════════════════════════════════════════════════════════════
//  Utility getters
// ═══════════════════════════════════════════════════════════════════════════

float Spincoater::getDegreesFromHome() {
  float pos, vel;
  if (feedback(pos, vel)) {
    float deg = fmod((pos - _homePos) * 360.0f, 360.0f);
    if (deg < 0) deg += 360.0f;
    return deg;
  }
  return -1.0f;
}

float Spincoater::getHomePos() { return _homePos; }

bool Spincoater::isDatumValid() { return _datumSet; }

// ═══════════════════════════════════════════════════════════════════════════
//  Lid checks of G28 and M280 P1  (issues #362 and #576, ADR-0017)
// ═══════════════════════════════════════════════════════════════════════════

Spincoater::ChuckMotion Spincoater::readChuckMotion(float &rpm) {
  // No boot(): its 15 s Vbus probe would land on every G28, and "f 0" needs no
  // boot. Serial2 is normally open already (startupSafetyDisarm() in setup()).
  init();
  float pos, vel;
  // Two consistent reads, so one corrupted but well-formed line cannot pass
  // as a stopped chuck (issue #44). A failed read is never a zero (gotcha 24).
  // feedbackStable() calls idle(), so motor_power::task() runs here: a
  // motor-power loss during the read drops the relays at once (#131). G28
  // compares motor_power::loss_count() across its check and kills on a loss,
  // so a loss and a quick E-stop reset cannot leave Z unhomed under a
  // cleared move lock.
  if (!feedbackStable(pos, vel)) return ChuckMotion::Unreadable;
  rpm = vel * 60.0f;
  return fabs(rpm) <= SPINCOATER_STOPPED_RPM ? ChuckMotion::Stopped : ChuckMotion::Turning;
}

Spincoater::ChuckWait Spincoater::waitForChuckStop(const LidWaiter who, float &rpm) {
  const bool forM280 = who == LidWaiter::M280;
  // A Stop (M410) ends the wait. For M280 P1 it is the flag that rmr_guards::refusesLid() cleared before.
  // G28 clears no flag, so it asks whether a Stop is newer than itself (#594), and G28.cpp skips the rest.
  #define _CHUCK_STOP() (forM280 ? abortRequested : TERN0(EMERGENCY_PARSER, emergency_parser.stops.pending()))
  rpm = 0;
  ChuckMotion m = readChuckMotion(rpm);

  // Unreadable, but the last good reading was a turning chuck (#598): the link
  // was lost before this command, and the chuck may still coast. M280 P1 treats
  // it as a speed lost during its own wait.
  const bool lostBefore = forM280 && m == ChuckMotion::Unreadable && _lastTurning,
             seenTurning = m == ChuckMotion::Turning || lostBefore;
  if (seenTurning && !_CHUCK_STOP()) {
    if (forM280) SERIAL_ECHOPGM("echo:Lid"); else SERIAL_ECHOPGM("echo:G28");
    if (lostBefore) SERIAL_ECHOPGM(": chuck speed lost, last read ", _lastRpm, " RPM");
    else            SERIAL_ECHOPGM(": chuck turning at ", rpm, " RPM");
    SERIAL_ECHOPGM("; waiting up to ",
                   (SPINCOATER_G28_STOP_WAIT_MS) / 1000UL, " s for it to stop before the lid ");
    if (forM280) SERIAL_ECHOLNPGM("opens"); else SERIAL_ECHOLNPGM("moves");
    const millis_t start = millis();
    // Ends on Stopped, at the bound, on a Stop, and for G28 on
    // Unreadable (feedbackStable() has already retried three times, and an
    // unreadable speed keeps G28's lid, so waiting on gains nothing).
    // safe_delay() runs thermalManager.task() every 50 ms, which dispatches an
    // M112 to kill() and an M410 to requestAbort(); feedback() also bails on
    // M112 at once. The idle() inside feedbackStable() sends host keepalive and
    // runs the motor-power watcher and the Z crash task; safe_delay() does not.
    while (m != ChuckMotion::Stopped && (forM280 || m == ChuckMotion::Turning)
           && !_CHUCK_STOP() && millis() - start < (SPINCOATER_G28_STOP_WAIT_MS)) {
      safe_delay(SPINCOATER_G28_POLL_MS);
      m = readChuckMotion(rpm);
    }
  }

  if (_CHUCK_STOP()) { if (forM280) abortRequested = false; return ChuckWait::Aborted; }
  #undef _CHUCK_STOP
  switch (m) {
    case ChuckMotion::Stopped: return ChuckWait::Stopped;
    case ChuckMotion::Turning: return ChuckWait::Turning;
    default:
      if (!seenTurning) return ChuckWait::Unreadable;
      // Refused once. Sent again, M280 P1 opens the lid with its warning, so it can always be opened
      // with the ODrive off (#598). G28 opens nothing on Lost and leaves the next M280 P1 its wait.
      if (forM280) _lastTurning = false;
      return ChuckWait::Lost;
  }
}

bool Spincoater::lidMayOpenForHoming(const int lidDeg) {
  float rpm;
  switch (waitForChuckStop(LidWaiter::G28, rpm)) {
    case ChuckWait::Stopped:
      return true;
    case ChuckWait::Turning:
      SERIAL_ECHOLNPGM("echo:SPIN WARN: G28_LID_HELD: chuck still turning at ", rpm, " RPM after ",
                       (SPINCOATER_G28_STOP_WAIT_MS) / 1000UL, " s; lid left at ", lidDeg,
                       " deg. Open it with M280 P1 S30 once the chuck has stopped");
      return false;
    case ChuckWait::Aborted:
      return false;   // G28 says it, with its "Skipped after Stop" line
    case ChuckWait::Unreadable:
    case ChuckWait::Lost:
    default:
      // Owner decision (issue #362 PR): unreadable is not proof of a stopped
      // chuck, so the lid stays where it is.
      SERIAL_ECHOLNPGM("echo:SPIN WARN: G28_LID_HELD: chuck speed unreadable; lid left at ", lidDeg,
                       " deg. Open it with M280 P1 S30 once the chuck is seen stopped");
      return false;
  }
}

#endif // SPINCOATER
