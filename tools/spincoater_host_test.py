# Host test of the spin coater's return to its zero angle (issue 616). Two halves:
#  1. src/feature/spincoater_core.h as it stands: the float step, the settle rule and the rest rule. 3000 random motions
#     go through the old rule and the new one, and both must pass at the same reading.
#  2. The settle part of Spincoater::doIndexHome(), from the "t 0 <target>" command to the end, cut out of spincoater.cpp
#     and run against a simulated chuck. The motor must stay on until the chuck stands or the time is up.
#
#   python tools/spincoater_host_test.py [--cxx g++] [--source spincoater.cpp] [-v]
#
# --source runs the second half on another copy of spincoater.cpp, for example one with the old loop. Time is simulated:
# a good reading takes 5 ms, a lost one 200 ms. The stubs stand in for the UART, the ODrive and the chuck, so this proves
# the rule, the times and the printed lines, not what the real drive does. Exits non-zero on a failure or without a compiler.

import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

Here = os.path.dirname(os.path.abspath(__file__))
Marlin = os.path.join(os.path.dirname(Here), "firmware", "Marlin-2.1.2.7", "Marlin")
Constants = ["SPINCOATER_STILL_READS", "SPINCOATER_STILL_TURNS", "SPINCOATER_STILL_MAX_MS", "SPINCOATER_REST_MAX_MS"]


def F32(v):
    return struct.unpack("f", struct.pack("f", v))[0]


def Telem(home, err):
    pos = F32(home + err)
    return "echo:SPIN TELEM: RPM=0.00 POS=%.2f DEG=%.2f" % (pos, (pos - F32(home)) * 360 % 360)


Complete = "echo:SPIN OK: INDEX_COMPLETE"
Incomplete = "echo:SPIN ERR: INDEX_INCOMPLETE -- datum not reached"
Timeout = "echo:SPIN DATA: HomeSettle timeout (8s)"
Unreadable = "echo:SPIN WARN: Angle at rest not readable"
NoIdle = "echo:SPIN ERR: Could not confirm ODrive IDLE -- axis may still be executing"   # forceIdle(), after 3 s
Lost = "echo:SPIN WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG"


def Err(deg):
    return "echo:SPIN DATA: HomeSettleErr=%.2f deg" % deg


def Rests(deg):
    return "echo:SPIN WARN: Chuck rests %.2f deg from the zero angle (goal 0.18)" % deg


def NotYet(deg):
    return "echo:SPIN WARN: Chuck not at rest yet, last read %.2f deg from the zero angle" % deg


def Preserved(home, away):
    return "echo:SPIN WARN: Settle failed \u2014 datum PRESERVED at %.2f turns; rotor stopped %.2f deg away" % (home, away)


PreservedBlind = "echo:SPIN WARN: Settle failed \u2014 datum PRESERVED (rotor position unreadable)"

# Motions, error in turns. Motor on: t in s since the move was sent. Motor off: u in s since IDLE, e0 the error at IDLE.
Ramp = "Ramp(t, 0)"
Stay = "e0"
Never = "false"
StillWait = (0.25, 0.6)   # s from the first passing reading to IDLE, when the chuck comes to rest on the target
GaveUp = (2.0, 2.3)       # the same when it never does

# name, zero angle (turns), motion with the motor on, motion with the motor off, lost readings as a condition on t (and off),
# time of a power loss or -1, s from the pass to IDLE (None: no pass, IDLE after 8 s), the lines.
Cases = [
    ("braking ramp from half a turn", 3.25, Ramp, Stay, Never, -1, StillWait, [Err(0), Telem(3.25, 0), Complete]),
    ("the same, one count of jitter", 3.25, "Ramp(t, 0) + Jitter()", "0", Never, -1, StillWait, [Err(0), Telem(3.25, 0), Complete]),
    ("stands at once", 3.25, "0.0001", Stay, Never, -1, (.25, .35), [Err(.036), Telem(3.25, .0001), Complete]),
    ("sticks 0.43 deg short", 3.25, "Ramp(t, -0.0012)", Stay, Never, -1, GaveUp,
     [Err(.432), Rests(.432), Telem(3.25, -.0012), Complete]),
    ("sticks 1.26 deg short", 3.25, "Ramp(t, -0.0035)", Stay, Never, -1, None,
     [Timeout, Preserved(3.25, 358.74), Telem(3.25, -.0035), Incomplete]),
    ("hunts by 0.7 deg", 3.25, "0.002 * sin(19 * t)", "0.0001", Never, -1, GaveUp, [Err(.036), Telem(3.25, .0001), Complete]),
    ("creeps through the target", 3.25, "-0.0020 + 0.0024 * t", "0.0004", Never, -1, GaveUp, [Err(.144), Telem(3.25, .0004), Complete]),
    ("arrives at 7.9 s", 3.25, "t < 7.9 ? -0.3 : 0", Stay, Never, -1, (0, .3), [Err(0), Telem(3.25, 0), Complete]),
    ("arrives at 8.1 s", 3.25, "t < 8.1 ? -0.3 : 0", Stay, Never, -1, None,
     [Timeout, Preserved(3.25, 252), Telem(3.25, -.3), Incomplete]),
    ("every third reading lost", 3.25, Ramp, Stay, "++Asked % 3 == 0", -1, (.25, 1.2),
     [Err(0), NotYet(0), Telem(3.25, 0), Complete]),   # each lost one costs 0.25 s, so 1 s is too short for six
    ("link dead after the pass", 3.25, Ramp, Stay, "t > 2.5", -1, (2.0, 2.4), [NoIdle, Unreadable, Complete]),
    ("link dead from the start", 3.25, Ramp, Stay, "true", -1, None, [Timeout, PreservedBlind, NoIdle, Incomplete]),
    ("link dead once the motor is off", 3.25, Ramp, Stay, "off", -1, StillWait, [NoIdle, Unreadable, Complete]),
    ("link dead once IDLE is confirmed", 3.25, Ramp, Stay, "off && ++Asked > 1", -1, StillWait, [Unreadable, Complete]),
    ("at 5000 turns", 5000.25, "Ramp(t, 0) + Jitter()", "0", Never, -1, StillWait, [Err(0), Telem(5000.25, 0), Complete]),
    ("at 12000 turns", 12000.25, "Ramp(t, 0) + Jitter()", "0", Never, -1, StillWait, [Err(0), Telem(12000.25, 0), Complete]),
    ("at 12000 turns, one float step short", 12000.25, "Ramp(t, -0.0009765625)", Stay, Never, -1, StillWait,
     [Err(.3516), Rests(.3516), Telem(12000.25, -.0009765625), Complete]),
    ("at 20000 turns", 20000.25, "Ramp(t, 0) + Jitter()", "0", Never, -1, StillWait, [Err(0), Telem(20000.25, 0), Complete]),
    ("at -3 turns", -3.25, Ramp, Stay, Never, -1, StillWait, [Err(0), Telem(-3.25, 0), Complete]),
    # After the motor is off
    ("magnets pull it 0.9 deg away", 3.25, Ramp, "0.0025 * Pull(u)", Never, -1, StillWait,
     [Err(.9), Rests(.9), Telem(3.25, .0025), Complete]),
    ("magnets pull it 2.16 deg away", 3.25, Ramp, "-0.006 * Pull(u)", Never, -1, StillWait,
     [Err(2.16), Rests(2.16), Telem(3.25, -.006), Complete]),
    ("still swings, last reading near", 3.25, Ramp, "u < 0.95 ? 0.003 * sin(20 * u) : 0.0002", Never, -1, StillWait,
     [Err(.072), NotYet(.072), Telem(3.25, .0002), Complete]),
    ("still swings, last reading far", 3.25, Ramp, "u < 0.95 ? 0.003 * sin(20 * u) : 0.002", Never, -1, StillWait,
     [Err(.72), NotYet(.72), Telem(3.25, .002), Complete]),
    ("too few readings after the motor is off", 3.25, Ramp, Stay, "off && ++Asked > 4", -1, StillWait,   # the first answer is the state
     [Err(0), NotYet(0), Telem(3.25, 0), Complete]),
    # Motor-power loss: the home fails and no angle at rest is reported
    ("power lost before the pass", 3.25, Ramp, Stay, "t > 1", 1, None, [Lost, Timeout, PreservedBlind, NoIdle, Incomplete]),
    ("power lost while it waits for a still chuck", 3.25, Ramp, Stay, "t > 2.5", 2.5, (2.0, 2.4), [Lost, NoIdle, Incomplete]),
    ("the same, readings go on", 3.25, Ramp, Stay, Never, 2.5, StillWait, [Lost, Telem(3.25, 0), Incomplete]),
    ("power lost after the motor is off", 3.25, Ramp, Stay, Never, -2, StillWait, [Lost, Telem(3.25, 0), Incomplete]),
    ("the same, chuck off the zero", 3.25, Ramp, "0.0025 * Pull(u)", Never, -2, StillWait, [Lost, Telem(3.25, .0025), Incomplete]),
]

Core = r"""
#include "@CORE@"
#include <cmath>
#include <cstdio>
#include <random>
#include <string>
@CONSTANTS@
using namespace SpincoaterCore;
static int Bad, Runs; static bool Verbose;
static void Check(bool ok, const char *name, const std::string &got) {
  Runs++; if (!ok) Bad++;
  if (!ok || Verbose) printf("  %s  %s%s%s\n", ok ? "PASS" : "FAIL", name, got.empty() ? "" : ": ", got.c_str());
}
// The brake of the return move: 0.5 turns/s2, at most 0.25 turns/s, from half a turn below, ending at off.
static double Ramp(double t, double off) {
  const double a = 0.5, v = 0.25, tb = v / a, T = 0.5 / v + tb;
  if (t >= T) return off;
  if (t >= T - tb) return off - 0.5 * a * (T - t) * (T - t);
  if (t < tb) return off - 0.5 + 0.5 * a * t * t;
  return off - 0.5 + 0.5 * a * tb * tb + v * (t - tb);
}
static double Pull(double u) { return u > 0.3 ? 1 : 1 - (0.3 - u) * (0.3 - u) / 0.09; }

static void TestFloatStep() {
  bool ok = true;
  for (float p : { 1e-3f, 0.38f, 1.0f, 1.5f, 1281.38f, 4095.9f, 4096.0f, 5000.25f, 12000.0f, 16384.0f, 32768.38f })
    for (float s : { p, -p }) ok = ok && floatStep(s) == std::nextafterf(p, INFINITY) - p;
  Check(ok, "float step equals the distance to the next float", "");
  Check(floatStep(0) < 1e-6f, "float step at zero is tiny", "");
  Check(readableTol(0.0005f, floatStep(4095.0f)) == 0.0005f, "tolerance stays 0.0005 below 4096 turns", "");
  Check(readableTol(0.0005f, floatStep(4097.0f)) == 0.0009765625f, "tolerance is two steps above 4096 turns", "");
}

// The rule from before issue 616, on the reading times of the new one: when does it pass?
template<class P, class V, class L> static long OldPass(P pos, V vel, L lost, float home) {
  for (uint32_t ms = 0, n = 0; ms < 8000; ms += 50) {
    const bool gone = lost(n++);
    ms += gone ? 200 : 5;
    const float p = float(home + pos(ms * 1e-3)), v = vel(ms * 1e-3);
    if (!gone && fabs(p - home) < 0.003f && fabs(v) < 0.05f) return long(ms);
  }
  return -1;
}
template<class P, class V, class L> static long NewPass(P pos, V vel, L lost, float home, uint32_t base, bool &early) {
  SettleRule<SPINCOATER_STILL_READS> rule(base, 8000, SPINCOATER_STILL_TURNS, SPINCOATER_STILL_MAX_MS);
  uint32_t ms = 0, n = 0; long passed = -1; Settle s;
  while ((s = rule.timeCheck(base + ms)) == Settle::Wait) {
    const bool gone = lost(n++);
    ms += gone ? 200 : 5;
    if (!gone) {
      const float p = float(home + pos(ms * 1e-3)), v = vel(ms * 1e-3);
      s = rule.reading(p - home, v, floatStep(p), base + ms);
      if (rule.passed() && passed < 0) passed = long(ms);
      if (s == Settle::Done) break;
    }
    ms += 50;
  }
  early = s != Settle::Done && s != (rule.passed() ? Settle::GiveUp : Settle::Failed);
  if (s == Settle::GiveUp && ms < 8000 && ms - passed < SPINCOATER_STILL_MAX_MS) early = true;
  if (ms > 8300 || (passed >= 0 && ms - passed > SPINCOATER_STILL_MAX_MS + 300)) early = true;
  return passed;
}
static void TestSameVerdict() {
  std::mt19937 rng(616);
  auto uni = [&](double a, double b) { return a + (b - a) * (rng() / 4294967296.0); };
  int differ = 0, wrongEnd = 0, passes = 0, fails = 0;
  for (int i = 0; i < 3000; i++) {
    const double off = uni(-.005, .005), amp = uni(0, .004), w = uni(1, 40), phase = uni(0, .055), start = i % 5 ? 0 : uni(4.5, 6.5), noise = i % 3 ? 0 : .06;
    const uint32_t every = i % 4 ? 0 : 2 + rng() % 4, seed = rng();
    const float home = i % 7 ? 3.25f : float(uni(-20000, 20000));
    auto pos = [&](double t) { t += phase - start; return Ramp(t < 0 ? 0 : t, off) + (t > 1 ? amp * std::sin(w * t) : 0); };
    auto vel = [&](double t) { return (pos(t + 1e-4) - pos(t - 1e-4)) / 2e-4 + noise * std::sin(seed % 1000 + 977 * t); };
    auto lost = [&](uint32_t n) { return every && n % every == 0; };
    bool early;
    const long a = OldPass(pos, vel, lost, home), b = NewPass(pos, vel, lost, home, i % 2 ? 1000u : 0xFFFFFFFFu - 3000u, early);
    differ += a != b; wrongEnd += early; (a < 0 ? fails : passes)++;
  }
  Check(differ == 0, "3000 random motions pass at the same reading as before", std::to_string(passes) + " pass, " + std::to_string(fails) + " fail, " + std::to_string(differ) + " differ");
  Check(wrongEnd == 0, "each one ends on Done, or on its time limit", std::to_string(wrongEnd) + " do not");
  Check(passes > 500 && fails > 500, "the random motions hold both kinds", "");
}
static void TestRest() {
  RestRule<SPINCOATER_STILL_READS> none(0.0005f), few(0.0005f), glitch(0.0005f);
  Check(none.result(0.0005f) == Rest::Unreadable, "rest: no reading", "");
  bool still = false;
  for (int i = 0; i < SPINCOATER_STILL_READS - 1; i++) still = still || few.reading(0, 1e-7f);
  Check(!still && few.result(0.0005f) == Rest::Moving, "rest: one reading too few is not at rest", "");
  Check(few.reading(0, 1e-7f) && few.result(0.0005f) == Rest::OnTarget, "rest: the last one completes it", "");
  for (int i = 0; i < SPINCOATER_STILL_READS - 1; i++) glitch.reading(0.001f, 1e-7f);
  Check(!glitch.reading(0.3f, 1e-7f), "rest: one wild reading breaks the run", "");
  for (int i = 0; i < SPINCOATER_STILL_READS - 1; i++) still = still || glitch.reading(0.001f, 1e-7f);
  Check(!still && glitch.reading(0.001f, 1e-7f) && glitch.result(0.0005f) == Rest::OffTarget, "rest: still again after it, off the target", "");
  // At 12000 turns the position flickers between two neighboring floats, 0.00098 turns apart: that chuck is at rest.
  const float step = floatStep(12000.0f); RestRule<SPINCOATER_STILL_READS> coarse(0.0005f), fine(0.0005f);
  for (int i = 0; i < SPINCOATER_STILL_READS; i++) { coarse.reading(i % 2 ? step : 0, step); fine.reading(i % 2 ? step : 0, 1e-7f); }
  Check(coarse.result(0.0005f) == Rest::OffTarget && fine.result(0.0005f) == Rest::Moving, "rest: one float step of flicker is still at 12000 turns, not at 3", "");
}
"""

Drive = r"""
// ---- the simulated drive and chuck, and the code cut from spincoater.cpp
#define fabs std::fabs
typedef uint32_t millis_t;
static std::string Out; static uint32_t Now;
static millis_t millis() { return Now; }
static std::string Str(const char *s) { return s; }
static std::string Str(double v) { char b[40]; snprintf(b, sizeof b, "%.2f", v == 0 ? 0.0 : v); return b; }   // Marlin prints floats so
#define SERIAL_ECHOPGM(s) (Out += Str(s))
#define SERIAL_ECHO(v) (Out += Str(v))
#define SERIAL_ECHOLN(v) (Out += Str(v) + "\n")
#define SERIAL_ECHOLNPGM(s) (Out += Str(s) + "\n")
#define ODRIVE_STATE_IDLE 1
namespace Spincoater {
  enum class IndexHomeResult : uint8_t { Settled, ReferencedNoDatum, Failed };
  bool feedback(float &, float &); bool feedbackStable(float &, float &); bool forceIdle(uint16_t = 3000); int getState();
  void writeRaw(const char *, float); void setState(int); void invalidateFrame(); IndexHomeResult Settle();
}
static uint16_t _frameLossCount; static bool _ready, _frameValid; static float _homePos;
static double (*MotionOn)(double), (*MotionOff)(double, double); static bool (*LostWhen)(double, bool);
static double LossAt, ErrAtIdle, PassT, IdleT, SpeedAtIdle, LastRead; static bool Off; static uint32_t MoveMs, OffMs, RestMs, Asked, Reads; static std::string Move, Broken;
static std::mt19937 Rng(1);
static double Jitter() { return (int(Rng() % 3) - 1) / 8192.0; }
static double T() { return (Now - MoveMs) * 1e-3; }
static double Error() { return Off ? MotionOff((Now - OffMs) * 1e-3, ErrAtIdle) : MotionOn(T()); }
static double SpeedNow() {
  if (Off) { const double u = (Now - OffMs) * 1e-3; return (MotionOff(u + 1e-4, ErrAtIdle) - MotionOff(u > 1e-4 ? u - 1e-4 : 0, ErrAtIdle)) / (u > 1e-4 ? 2e-4 : 1e-4 + u); }
  const std::mt19937 keep = Rng; const double a = MotionOn(T() + 1e-4); Rng = keep; const double b = MotionOn(T() - 1e-4); return (a - b) / 2e-4;
}
static void safe_delay(uint32_t ms) { Now += ms; }
// The motor-power watcher runs in idle(). LossAt -2: 0.2 s after the motor is off.
static void idle() {
  Reads = 0;
  if (_frameValid && (LossAt >= 0 ? T() >= LossAt : LossAt == -2 && Off && Now - OffMs >= 200)) Spincoater::invalidateFrame();
}
struct Serial { int available() { return 0; } int read() { return 0; } void flush() {} void write(char c) { Move += c; }
  void print(const char *s) { Move += s; } void print(float v, int d) { char b[40]; snprintf(b, sizeof b, "%.*f", d, v); Move += b; MoveMs = Now; } } ODRIVE_SERIAL;
#define ODRIVE_NEWLINE() ODRIVE_SERIAL.write('\n')
void Spincoater::setState(int s) {
  if (s != ODRIVE_STATE_IDLE) Broken += "asks for another state; ";
  if (Off) return;
  SpeedAtIdle = SpeedNow(); ErrAtIdle = Error(); IdleT = T(); OffMs = Now; Off = true; LastRead = -1;
}
int Spincoater::getState() { const bool gone = LostWhen(T(), Off); Now += gone ? 200 : 5; return gone ? 0 : Off ? ODRIVE_STATE_IDLE : 8; }
// Called last by idleAndRestoreVelocityMode(): the readings of the chuck at rest start here.
void Spincoater::writeRaw(const char *p, float) { if (!Off) Broken += "leaves position control before IDLE; "; (void)p; RestMs = Now; }
bool Spincoater::feedback(float &pos, float &vel) {
  if (++Reads > 2) Broken += "reads without idle(); ";
  if (LastRead >= 0 && T() - LastRead < 0.0499) Broken += "less than 50 ms between two readings; ";
  const bool gone = LostWhen(T(), Off);
  Now += gone ? 200 : 5; LastRead = T();
  if (gone) return false;
  vel = float(SpeedNow()); pos = float(_homePos + Error());
  if (!Off && PassT < 0 && T() < 8.21 && fabs(pos - _homePos) < 0.003f && fabs(vel) < 0.05f) PassT = T();
  return true;
}
bool Spincoater::feedbackStable(float &pos, float &vel) {
  if (LostWhen(T(), Off)) { Now += 750; return false; }
  Now += 10; vel = float(SpeedNow()); pos = float(_homePos + Error()); return true;
}
@CUT@
static void Want(const char *name, float home, double lossAt, double (*on)(double), double (*off)(double, double), bool (*lost)(double, bool),
                 bool passes, double lo, double hi, const char *lines) {
  for (uint32_t base : { 1000u, 0xFFFFFFFFu - 2500u }) {   // the second wraps millis() in the settle
    Now = MoveMs = base; _homePos = home; _frameValid = _ready = true; _frameLossCount = 0;
    MotionOn = on; MotionOff = off; LostWhen = lost; LossAt = lossAt; Off = false; PassT = IdleT = LastRead = -1; Asked = Reads = 0;
    Out = Move = Broken = ""; Rng.seed(616);
    const bool settled = Spincoater::Settle() == Spincoater::IndexHomeResult::Settled;
    char target[40]; snprintf(target, sizeof target, "t 0 %.4f\n", home);
    std::string why = Broken;
    if (Move != target) why += "wrong move command; ";
    if (Out != lines) why += "wrong lines; ";
    if (settled != (Out.find("OK: INDEX_COMPLETE") != std::string::npos)) why += "result and marker disagree; ";
    if (!Off) why += "motor left on; ";
    if ((PassT >= 0) != passes) why += "the case itself is wrong: pass expected or not; ";
    const double wait = IdleT - PassT;
    if (passes ? wait < lo || wait > hi : IdleT < 8.0 || IdleT > 9.0) why += "IDLE at the wrong time; ";
    // The point of the issue: no IDLE over a turning chuck before the time is up. 0.002 turns/s is 0.7 deg/s.
    if (passes && wait < SPINCOATER_STILL_MAX_MS * 1e-3 && IdleT < 7.99 && fabs(SpeedAtIdle) > 0.002) why += "motor off while the chuck turns; ";
    // The readings after forceIdle() end within 1 s (and one lost reading). A failed home takes one reading, as before.
    if (Now - RestMs > (passes ? SPINCOATER_REST_MAX_MS + 300u : 300u)) why += "too long after IDLE; ";
    // Once the chuck stands, they end without waiting for that limit. The slowest case stands 0.3 s after IDLE.
    const std::string all = lines;
    if (all.find("HomeSettleErr=") != std::string::npos && all.find("not at rest yet") == std::string::npos && Now - RestMs > 800) why += "reads on after the chuck stands; ";
    char got[160]; snprintf(got, sizeof got, "IDLE %.2f s after the pass, at %.2f deg and %.2f deg/s", wait, ErrAtIdle * 360, SpeedAtIdle * 360);
    Check(why.empty(), name, passes ? got : "no pass");
    if (!why.empty()) printf("        %s\n%s        want:\n%s", why.c_str(), Out.c_str(), lines);
  }
}
int main(int argc, char **) {
  Verbose = argc > 1;
  TestFloatStep(); TestSameVerdict(); TestRest();
@CASES@
  printf("%d of %d checks passed\n", Runs - Bad, Runs);
  return Bad != 0;
}
"""


def Read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def Cut(text, start, end):
    if text.count(start) != 1:
        sys.exit("%r is in the source %d times, not once" % (start, text.count(start)))
    a = text.index(start)
    return text[a:text.index(end, a) + len(end)]


def Define(text, name):
    m = re.search(r"(?m)^\s*#define\s+%s\s+(\S+)" % name, text)
    if not m:
        sys.exit("%s is not defined where this test looks for it" % name)
    return "#define %s %s\n" % (name, m.group(1))


def Settle(cpp):
    """doIndexHome() from the armed check on, as a function of its own."""
    body = Cut(cpp, "Spincoater::IndexHomeResult Spincoater::doIndexHome() {", "\n}\n")
    armed = Cut(body, "  if (!armed) {", "\n  }\n")
    return "Spincoater::IndexHomeResult Spincoater::Settle() {\n" + body[body.index(armed) + len(armed):]


def Lit(lines):
    return "".join(l + "\\n" for l in lines).replace('"', '\\"')


def Program(source):
    cpp = Read(source)
    adv = Read(os.path.join(Marlin, "Configuration_adv.h"))
    cut = Cut(cpp, "void Spincoater::invalidateFrame(", "\n}\n")
    cut += Cut(cpp, "bool Spincoater::forceIdle(uint16_t timeout_ms/*=3000*/) {", "\n}\n")
    cut += Cut(cpp, "static void idleAndRestoreVelocityMode() {", "\n}\n") + Settle(cpp)
    cases = ""
    for name, home, on, off, lost, loss, wait, lines in Cases:
        lo, hi = wait or (0, 0)
        cases += ('  Want("%s", %rf, %g, [](double t) -> double { (void)t; return %s; }, [](double u, double e0) -> double '
                  '{ (void)u; (void)e0; return %s; }, [](double t, bool off) -> bool { (void)t; (void)off; return %s; }, %d, %g, %g, "%s");\n'
                  % (name, home, loss, on, off, lost, wait is not None, lo, hi, Lit(lines)))
    core = os.path.join(Marlin, "src", "feature", "spincoater_core.h").replace("\\", "/")
    head = Core.replace("@CORE@", core).replace("@CONSTANTS@", "".join(Define(adv, c) for c in Constants))
    return head + Drive.replace("@CUT@", cut).replace("@CASES@", cases)


def Run():
    p = argparse.ArgumentParser()
    p.add_argument("--cxx", default=None)
    p.add_argument("--source", default=os.path.join(Marlin, "src", "feature", "spincoater.cpp"))
    p.add_argument("-v", action="store_true", help="print every check")
    a = p.parse_args()
    cxx = a.cxx or next((c for c in ("g++", "clang++") if shutil.which(c)), None)
    if not cxx:
        sys.exit("no host C++ compiler found (g++ or clang++); pass --cxx")
    with tempfile.TemporaryDirectory() as d:
        src, exe = os.path.join(d, "spincoater.cpp"), os.path.join(d, "spincoater.exe")
        with open(src, "w", encoding="utf-8") as f:
            f.write(Program(a.source))
        r = subprocess.run([cxx, "-std=c++17", "-Wall", "-Wno-unused-function", "-o", exe, src], capture_output=True, text=True)
        if r.returncode:
            sys.exit("the firmware code does not compile on the host:\n" + r.stderr)
        if r.stderr:
            print(r.stderr)
        sys.exit(subprocess.run([exe] + (["-v"] if a.v else [])).returncode)


if __name__ == "__main__":
    Run()
