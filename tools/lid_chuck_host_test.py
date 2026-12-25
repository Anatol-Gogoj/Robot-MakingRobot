# Host test of M280 P1's chuck check (issues 576 and 598): compiles Spincoater::waitForChuckStop() and lidMayOpenForHoming()
# (spincoater.cpp) and rmr_guards::refusesLid() (rmr_guards.cpp), cut out of the firmware as they stand, with a host C++
# compiler, and runs them against a chuck whose speed follows a script. Time is simulated: a good speed read takes
# 8 ms, a failed one 750 ms. The memory of the last good reading (noteChuckSpeed()) and invalidateFrame() are the
# firmware's own; the Before cases give it a reading first, then a link that is lost before the command comes.
#
#   python tools/lid_chuck_host_test.py [--cxx g++] [-v]
#
# The stubs stand in for the UART read (readChuckMotion), the head check (check) and the clock, so this proves the wait,
# the order of the checks and the printed lines, not the ODrive link. Exits non-zero on a failure or without a compiler.

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

Here = os.path.dirname(os.path.abspath(__file__))
Marlin = os.path.join(os.path.dirname(Here), "firmware", "Marlin-2.1.2.7", "Marlin")
Wait = "echo:Lid: chuck turning at %s RPM; waiting up to 30 s for it to stop before the lid opens"
LostWait = "echo:Lid: chuck speed lost, last read %s RPM; waiting up to 30 s for it to stop before the lid opens"
Left = "; lid left at 115 deg"
Lamp = "[lamp off]"
Unknown = "echo:SPIN WARN: LID_CHUCK_UNKNOWN: chuck speed unreadable; the lid opens anyway. Look at the chuck"
Lost = "echo:Lid refused: chuck speed lost while it was turning; look at the chuck, then send it again" + Left
Stop = "echo:Lid refused: stopped while waiting for the chuck (M410)" + Left
NotHomed = "echo:Lid refused: Z not homed, home first (G28)" + Left
G28Wait = "echo:G28: chuck turning at %s RPM; waiting up to 30 s for it to stop before the lid moves"
G28Held = "echo:SPIN WARN: G28_LID_HELD: "
G28Unread = G28Held + "chuck speed unreadable; lid left at 115 deg. Open it with M280 P1 S30 once the chuck is seen stopped"
G28Turns = G28Held + ("chuck still turning at %s RPM after 30 s; lid left at 115 deg. Open it with M280 P1 S30 once the chuck "
                      "has stopped")

# name, speed over t in s (NAN = unreadable), time of a Stop, time Z is lost, (M280: opens, earliest, latest s, lines),
# (G28: opens, earliest, latest s, lines). -1 = never.
Cases = [
    ("stopped", "0", -1, -1, (1, 0, .1, [Lamp]), (1, 0, .1, [])),
    ("6 RPM counts as stopped", "6", -1, -1, (1, 0, .1, [Lamp]), (1, 0, .1, [])),
    ("unreadable from the start", "NAN", -1, -1, (1, .7, .8, [Unknown, Lamp]), (0, .7, .8, [G28Unread])),
    ("coasts down in 10 s", "Coast(t)", -1, -1, (1, 9.9, 10.5, [Wait % 800, Lamp]), (1, 9.9, 10.5, [G28Wait % 800])),
    ("coasts down, reverse", "-Coast(t)", -1, -1, (1, 9.9, 10.5, [Wait % -800, Lamp]), (1, 9.9, 10.5, [G28Wait % -800])),
    ("never stops", "500", -1, -1,
     (0, 30, 30.5, [Wait % 500, "echo:Lid refused: chuck still turning at 500 RPM after 30 s" + Left]),
     (0, 30, 30.5, [G28Wait % 500, G28Turns % 500])),
    ("speed lost at 3 s", "t < 3 ? 800 : NAN", -1, -1, (0, 30, 31, [Wait % 800, Lost]), (0, 3, 4.5, [G28Wait % 800, G28Unread])),
    ("speed lost at 3 s, back as stopped at 12 s", "t < 3 ? 800 : t < 12 ? NAN : 0", -1, -1,
     (1, 12, 13.5, [Wait % 800, Lamp]), (0, 3, 4.5, [G28Wait % 800, G28Unread])),
    ("speed lost at the end of the wait", "t < 29.6 ? 500 : NAN", -1, -1,
     (0, 30, 31, [Wait % 500, Lost]), (0, 29, 31, [G28Wait % 500, G28Unread])),
    ("Stop at 4 s", "Coast(t)", 4, -1, (0, 4, 4.5, [Wait % 800, Stop]), (0, 4, 4.5, [G28Wait % 800])),
    ("Stop during the first read", "NAN", .5, -1, (0, .7, .8, [Stop]), (0, .7, .8, [])),
    ("Stop during the first read, chuck turning", "800", .001, -1, (0, 0, .1, [Stop]), None),
    ("Z lost during the first read", "NAN", -1, .5, (0, .7, .8, [NotHomed]), None),
    ("Z lost in the wait", "Coast(t)", -1, 4, (0, 9.9, 10.5, [Wait % 800, NotHomed]), None),
    ("Z lost in the first read, chuck stopped", "0", -1, .001, (0, 0, .1, [NotHomed]), None),
]

# Link lost before the command (issue 598): name, what happened before it, speed over t in s from the command on, time of a
# Stop, then M280 as above, and what M280 sent again must do on a dead link (None: not asked).
Again = (1, .7, .8, [Unknown, Lamp])
Before = [
    ("fresh boot, no link", "", "NAN", -1, Again, None),
    ("link lost, last read 800 RPM", "Read(800);", "NAN", -1, (0, 30, 31, [LostWait % 800, Lost]), Again),
    ("link lost, last read in reverse", "Read(-800);", "NAN", -1, (0, 30, 31, [LostWait % -800, Lost]), Again),
    ("link lost, last read 6.1 RPM", "Read(6.1f);", "NAN", -1, (0, 30, 31, [LostWait % 6.1, Lost]), Again),
    ("link lost, last read as stopped", "Read(800); Read(6);", "NAN", -1, Again, None),
    ("failed readings after 800 RPM", "Read(800); Read(NAN); Read(NAN);", "NAN", -1, (0, 30, 31, [LostWait % 800, Lost]), Again),
    ("motor power lost after 800 RPM", "Read(800); Spincoater::invalidateFrame(); Out.clear();", "NAN", -1,
     (0, 30, 31, [LostWait % 800, Lost]), Again),
    ("link back at 12 s, stopped", "Read(800);", "t < 12 ? NAN : 0", -1, (1, 12, 13.5, [LostWait % 800, Lamp]), Again),
    ("link back at 12 s, still turning", "Read(800);", "t < 12 ? NAN : 500", -1,
     (0, 30, 31, [LostWait % 800, "echo:Lid refused: chuck still turning at 500 RPM after 30 s" + Left]),
     (0, 30, 31, [LostWait % 500, Lost])),
    ("Stop in the wait keeps the memory", "Read(800);", "NAN", 4, (0, 4, 5, [LostWait % 800, Stop]),
     (0, 30, 31, [LostWait % 800, Lost])),
    ("Stop during the first read keeps it too", "Read(800);", "NAN", .5, (0, .7, .8, [Stop]), (0, 30, 31, [LostWait % 800, Lost])),
    ("G28 keeps the lid and the memory", "Read(800); Spincoater::lidMayOpenForHoming(115); Out.clear();", "NAN", -1,
     (0, 30, 31, [LostWait % 800, Lost]), Again),
]

Head = r"""
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <sstream>
#include <string>
#define ENABLED(x) 1   // only SPINCOATER is asked in the cut code
#define fabs std::fabs
typedef uint32_t millis_t;
#define TERN0(v, a) (a)
static struct { struct { bool sent; bool pending() { return sent; } } stops; } emergency_parser;
static std::string Out; static uint32_t Start, Now;
static millis_t millis() { return Now; }
inline void Echo() {}
template<class T, class... A> void Echo(T v, A... r) { std::ostringstream o; o << v; Out += o.str(); Echo(r...); }
#define SERIAL_ECHOPGM(...) Echo(__VA_ARGS__)
#define SERIAL_ECHOLNPGM(...) do { Echo(__VA_ARGS__); Out += "\n"; } while (0)
#define SERIAL_ECHO_START() Echo("echo:")
#define SERIAL_ECHO_MSG(...) do { Echo("echo:"); Echo(__VA_ARGS__); Out += "\n"; } while (0)
namespace Spincoater {
  enum class ChuckMotion : uint8_t { Stopped, Turning, Unreadable };
  @ENUMS@
  volatile bool abortRequested;
  ChuckMotion readChuckMotion(float &);
  ChuckWait waitForChuckStop(const LidWaiter, float &);
  bool lidMayOpenForHoming(const int);
  void invalidateFrame();
}
static uint16_t _frameLossCount; static bool _ready = true, _frameValid = true;
@MEMORY@
static float Coast(float t) { const float r = 800 - 80 * t; return r < 0 ? 0 : r; }
static float (*Speed)(float); static float StopAt, LostAt; static bool StopSent, ZHomed;
static float T() { return (Now - Start) * 0.001f; }
static void Tick(uint32_t ms) {
  Now += ms;
  if (!StopSent && StopAt >= 0 && T() >= StopAt) { StopSent = true; Spincoater::abortRequested = emergency_parser.stops.sent = true; }
  if (LostAt >= 0 && T() >= LostAt) ZHomed = false;
}
static void safe_delay(uint32_t ms) { Tick(ms); }
Spincoater::ChuckMotion Spincoater::readChuckMotion(float &rpm) {
  const float r = Speed(T());
  if (std::isnan(r)) { Tick(750); return ChuckMotion::Unreadable; }
  Tick(8); rpm = r; noteChuckSpeed(r / 60);   // feedback() does this for every good reading
  return fabs(rpm) <= SPINCOATER_STOPPED_RPM ? ChuckMotion::Stopped : ChuckMotion::Turning;
}
static void Read(float r) { Speed = [](float) { return NAN; }; if (!std::isnan(r)) noteChuckSpeed(r / 60); float x; if (std::isnan(r)) Spincoater::readChuckMotion(x); }
static struct { int read() { return 115; } } servo[2];
"""

Guards = r"""
namespace rmr_guards {
  enum class Block : uint8_t { None, ZNotHomed };
  Block check() { Spincoater::abortRequested = false; return ZHomed ? Block::None : Block::ZNotHomed; }   // clears the Stop, as the real one
  void printWhy(const Block) { Echo("Z not homed, home first (G28)"); }
  void lampOffForLid() { Echo("[lamp off]\n"); }
"""

Main = r"""
}
static int Bad, Runs; static bool Verbose;
static void Reset(uint32_t base, float (*speed)(float), float stopAt, float lostAt) {
  Start = Now = base; Speed = speed; StopAt = stopAt; LostAt = lostAt; StopSent = false; ZHomed = true;
  Spincoater::abortRequested = emergency_parser.stops.sent = false; Out = "";
  _lastTurning = false; _lastRpm = 0;   // as after a reset
}
// The command comes now: the clock of the script and of the test starts.
static void From(float (*speed)(float), float stopAt) { Start = Now; Speed = speed; StopAt = stopAt; StopSent = emergency_parser.stops.sent = false; Out = ""; }
static void Want(const char *who, const char *name, bool got, bool want, float lo, float hi, const char *lines) {
  const bool ok = got == want && T() >= lo && T() <= hi && Out == lines && !Spincoater::abortRequested;
  Runs++; if (!ok) Bad++;
  if (!ok || Verbose) printf("  %s  %s, %s: %s after %.2f s\n%s", ok ? "PASS" : "FAIL", who, name, got ? "opens" : "keeps the lid", T(), Out.c_str());
  if (!ok) printf("        want %s in %.1f to %.1f s and:\n%s", want ? "opens" : "keeps the lid", lo, hi, lines);
}
int main(int argc, char **) {
  Verbose = argc > 1;
  const uint32_t bases[] = { 1000u, 0xFFFFFFFFu - 5000u };   // the second wraps millis() in the wait
  for (uint32_t base : bases) {
@CASES@
    Reset(base, [](float) { return 800.0f; }, -1, -1);
    Want("M280 S115", "closing over a turning chuck", !rmr_guards::refusesLid(115), true, 0, 0, "");
    Reset(base, [](float) { return 0.0f; }, -1, -1);
    Want("M280 S900", "angle above 180", !rmr_guards::refusesLid(900), false, 0, 0, "echo:Lid refused: angle above 180 deg; lid left at 115 deg\n");
    // G28 does not use the memory (issue 598): an unreadable speed keeps its lid at once, as before.
    Reset(base, [](float) { return NAN; }, -1, -1); Read(800); From([](float) { return NAN; }, -1);
    const bool homes = Spincoater::lidMayOpenForHoming(115);
    Want("G28", "link lost, last read 800 RPM", homes, false, 0.7, 0.8, "@G28@");
    // The flag of a Stop that came long before the G28 does not end the G28's wait (issue 594).
    Reset(base, [](float t) { return Coast(t); }, -1, -1); Spincoater::abortRequested = true;
    const bool stale = Spincoater::lidMayOpenForHoming(115); Spincoater::abortRequested = false;
    Want("G28", "an old Stop flag", stale, true, 9.9, 10.5, "@G28WAIT@");
    // Speed lost, refused; the same command again is judged by its own first read.
    Reset(base, [](float t) { return t < 3 ? 800.0f : NAN; }, -1, -1);
    rmr_guards::refusesLid(30); Start = Now - 40000; Out = "";
    const uint32_t before = Now; const bool opens = !rmr_guards::refusesLid(30); Start = before;
    Want("M280 S30", "sent again after a lost speed", opens, true, 0.7, 0.8, "@AGAIN@");
  }
  printf("%d of %d runs passed\n", Runs - Bad, Runs);
  return Bad != 0;
}
"""


def Read(*path):
    with open(os.path.join(Marlin, *path), encoding="utf-8") as f:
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


def Lit(lines):
    return "".join(l + "\\n" for l in lines).replace('"', '\\"')


def Program():
    cpp, h, guards = Read("src", "feature", "spincoater.cpp"), Read("src", "feature", "spincoater.h"), Read("src", "feature", "rmr_guards.cpp")
    out = Define(cpp, "SPINCOATER_STOPPED_RPM") + Define(cpp, "SPINCOATER_G28_POLL_MS")
    out += Define(h, "SPINCOATER_G28_STOP_WAIT_MS") + Define(Read("Configuration_adv.h"), "LID_CLOSED_MIN_ANGLE")
    enums = Cut(h, "enum class ChuckWait", "};") + "\n  " + Cut(h, "enum class LidWaiter", "};")
    out += Head.replace("@ENUMS@", enums)
    memory = Cut(cpp, "static float    _lastRpm", "\n}\n")
    if Cut(cpp, "bool Spincoater::feedback(", "\n}\n").count("noteChuckSpeed(v);\n  return true;") != 1:
        sys.exit("feedback() does not note each good reading right before it returns true")
    out = out.replace("@MEMORY@", memory)
    out += Cut(cpp, "void Spincoater::invalidateFrame(", "\n}\n")
    out += Cut(cpp, "Spincoater::ChuckWait Spincoater::waitForChuckStop(", "\n}\n")
    out += Cut(cpp, "bool Spincoater::lidMayOpenForHoming(", "\n}\n")
    out += Guards + Cut(guards, "  static bool refuseLidFor(", "\n  }\n") + Cut(guards, "  bool refusesLid(", "\n  }\n")
    cases = []
    for name, speed, stop, lost, m280, g28 in Cases:
        reset = "    Reset(base, [](float t) -> float { (void)t; return %s; }, %g, %g);\n" % (speed, stop, lost)
        for who, call, w in (("M280 S30", "!rmr_guards::refusesLid(30)", m280), ("G28", "Spincoater::lidMayOpenForHoming(115)", g28)):
            if w:
                # G28 leaves a Stop request alone; the check for a leftover request is for M280 only.
                clear = "Spincoater::abortRequested = false; " if who == "G28" else ""
                cases.append(reset + '    { const bool r = %s; %sWant("%s", "%s", r, %d, %g, %g, "%s"); }\n'
                             % (call, clear, who, name, w[0], w[1], w[2], Lit(w[3])))
    for name, before, speed, stop, first, again in Before:
        cases.append("    Reset(base, [](float) { return 0.0f; }, -1, -1); %s\n" % before)
        for who, sp, st, w in (("M280 S30", speed, stop, first), ("M280 S30 again", "NAN", -1, again)):
            if w:
                cases.append("    From([](float t) -> float { (void)t; return %s; }, %g);\n" % (sp, st)
                             + '    { const bool r = !rmr_guards::refusesLid(30); Want("%s", "%s", r, %d, %g, %g, "%s"); }\n'
                             % (who, name, w[0], w[1], w[2], Lit(w[3])))
    return out + Main.replace("@CASES@", "".join(cases)).replace("@AGAIN@", Lit([Unknown, Lamp])).replace("@G28@", Lit([G28Unread])).replace("@G28WAIT@", Lit([G28Wait % 800]))


def Run():
    p = argparse.ArgumentParser()
    p.add_argument("--cxx", default=None)
    p.add_argument("-v", action="store_true", help="print every run")
    a = p.parse_args()
    cxx = a.cxx or next((c for c in ("g++", "clang++") if shutil.which(c)), None)
    if not cxx:
        sys.exit("no host C++ compiler found (g++ or clang++); pass --cxx")
    with tempfile.TemporaryDirectory() as d:
        src, exe = os.path.join(d, "lid_chuck.cpp"), os.path.join(d, "lid_chuck.exe")
        with open(src, "w", encoding="utf-8") as f:
            f.write(Program())
        r = subprocess.run([cxx, "-std=c++17", "-Wall", "-Wno-unused-function", "-o", exe, src], capture_output=True, text=True)
        if r.returncode:
            sys.exit("the cut firmware code does not compile:\n" + r.stderr)
        sys.exit(subprocess.run([exe] + (["-v"] if a.v else [])).returncode)


if __name__ == "__main__":
    Run()
