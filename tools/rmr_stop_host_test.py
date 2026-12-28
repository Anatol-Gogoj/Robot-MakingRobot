# Host test of the Stop (M410) and the commands sent before it (issue 594): compiles rmr_stop_core.h and, cut out of the
# firmware as they stand, the emergency parser (e_parser.h), GcodeSuite::process_next_command(), startsSomething(),
# skippedAfterStop() and dwell() (gcode.cpp), the lost-line rule of GCodeQueue::advance() (queue.cpp) and the wait of G0/G1,
# with a host C++ compiler, and runs them on a simulated serial port: 128 bytes of buffer, a queue of 4 lines, bytes that
# arrive while a command runs.
#
#   python tools/rmr_stop_host_test.py [--cxx g++] [-v]
#
# The stubs stand in for the parser, the planner and the handlers, so this proves which lines run, which are skipped, and
# that each line gets its ok, not the motion. Exits non-zero on a failure or without a compiler.

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

Here = os.path.dirname(os.path.abspath(__file__))
Src = os.path.join(os.path.dirname(Here), "firmware", "Marlin-2.1.2.7", "Marlin", "src")
Skip = "echo:Skipped after Stop: "

# name, [(time in ms, bytes)], what the machine must write (a line that runs is written as "run <line>"), time in ms at which
# the last line must be done at the latest. Each full line that reaches the queue must also get one ok.
Spin = "M750 S500 D20 A3 C3 H0"
Cases = [
    ("a move, a spin and a lamp-off behind a running spin",
     [(0, Spin + "\n"), (1000, "G1 X50\n" + Spin + "\nM42 P4 S0\n"), (2000, "M410\n"), (3000, "G1 X60\n")],
     ["run " + Spin, "aborted", Skip + "G1 X50", Skip + Spin, "run M42 P4 S0", "run M410", "run G1 X60"], 3100),
    ("two Stops with a move between them",
     [(0, Spin + "\n"), (1000, "G1 X1\nM410\nG1 X2\nM410\nG1 X3\n")],
     ["run " + Spin, "aborted", Skip + "G1 X1", "run M410", Skip + "G1 X2", "run M410", "run G1 X3"], 1100),
    ("the lamp-off, argon-close and idle timer that a page sends behind its Stop",
     [(0, Spin + "\n"), (1000, "M410\nM42 P4 S0\nM42 P42 S0\nM84 S120\nG90\n")],
     ["run " + Spin, "aborted", "run M410", "run M42 P4 S0", "run M42 P42 S0", "run M84 S120", "run G90"], 1100),
    ("a running dwell ends, and the lamp-off behind it runs",
     [(0, "G4 S60\nM42 P4 S0\n"), (1000, "M410\n")], ["run G4 S60", "run M42 P4 S0", "run M410"], 1100),
    ("an M0 that waits for M108 ends too, and the lamp-off behind it runs",
     [(0, "M0\nM42 P4 S0\nG1 X1\n"), (1000, "M410\n")], ["run M0", "run M42 P4 S0", Skip + "G1 X1", "run M410"], 1100),
    ("an M0 behind a dwell is skipped, so the lamp-off is not kept waiting", [(0, "G4 S60\nM0\nM42 P4 S0\n"), (1000, "M410\n")],
     ["run G4 S60", Skip + "M0", "run M42 P4 S0", "run M410"], 1100),
    ("a dwell that waits is skipped", [(0, Spin + "\n"), (500, "G4 S480\nM42 P4 S0\n"), (1000, "M410\n")],
     ["run " + Spin, "aborted", Skip + "G4 S480", "run M42 P4 S0", "run M410"], 1100),
    ("a move that waits for a planner block", [(0, "PLAN 16\nG1 X9\nG1 X10\n"), (1000, "M410\n"), (1500, "G1 X11\n")],
     ["run PLAN 16", "run G1 X9", Skip + "G1 X9", Skip + "G1 X10", "run M410", "run G1 X11"], 1600),
    ("a home and the lid: the angle comes back",
     [(0, Spin + "\n"), (1000, "G28\nM280 P1 S30\nM280 P0 S90\nM410\n")],
     ["run " + Spin, "aborted", Skip + "G28; lid left at 115 deg", Skip + "M280 P1 S30; lid left at 115 deg",
      Skip + "M280 P0 S90", "run M410"], 1100),
    ("nothing waits: the next move runs", [(0, "M410\n"), (100, "G1 X1\n")], ["run M410", "run G1 X1"], 200),
    ("the M410 line is lost: the serial buffer is full",   # M752 does not react to a Stop; 4 lines queued, 128 bytes waiting
     [(0, "M752\n"), (500, "G1 X1\nG1 X2\nG1 X3\n"), (600, "G1 X444\n" + "G1 X44\n" * 17), (1000, "M410\n"), (9000, "G1 X5\n")],
     ["run M752"] + [Skip + "G1 X%d" % i for i in (1, 2, 3, 444)] + [Skip + "G1 X44"] * 17 + ["run G1 X5"], 9100),
    ("only the M of the M410 line fits: the next line is garbled, the one after it runs",
     [(0, "M752\n"), (500, "G1 X1\nG1 X2\nG1 X3\n"), (600, "G1 X44\n" * 18), (1000, "M410\n"), (9000, "G1 X5\n"), (9100, "G1 X6\n")],
     ["run M752"] + [Skip + "G1 X%d" % i for i in (1, 2, 3)] + [Skip + "G1 X44"] * 18 + ["run MG1 X5", "run G1 X6"], 9200),
    ("the queue is cleared with the M410 line in it", [(0, "CLEAR\nG1 X1\nM410\n"), (9000, "G1 X5\n")],
     ["run CLEAR", "run G1 X5"], 9100),
    ("seen as a Stop, but another command", [(0, Spin + "\n"), (1000, "G1 X1\nM4105\n"), (2000, "G1 X2\n")],
     ["run " + Spin, "aborted", Skip + "G1 X1", "run M4105", "run G1 X2"], 2100),
    ("with a line number", [(0, Spin + "\n"), (1000, "N7 G1 X1\nN8 M410\nN9 G1 X2\n")],
     ["run " + Spin, "aborted", Skip + "G1 X1", "run M410", "run G1 X2"], 1100),
    ("a half line waits while the M410 is lost", [(0, "CLEAR\nM410\n"), (100, "G1 "), (9000, "X5\nG1 X6\n")],
     ["run CLEAR", "run G1 X5", "run G1 X6"], 9100),
    # Run()'s main loop takes 2 ms: the port is read at the odd ones, and the bytes of an even one arrive just after that.
    ("a move and its Stop arrive between the look at the port and the look at the queue", [(100, "G1 X1\nM410\nG1 X2\n")],
     [Skip + "G1 X1", "run M410", "run G1 X2"], 110),
    ("the same, just before the look at the port", [(101, "G1 X1\nM410\nG1 X2\n")],
     [Skip + "G1 X1", "run M410", "run G1 X2"], 110),
    ("300 Stops, one after the other", [(20 * i, "M410\n") for i in range(300)] + [(7000, "G1 X1\n")],
     ["run M410"] * 300 + ["run G1 X1"], 7100),
]

# Which commands start something: line, skipped.
Table = [
    ("G0 X1", 1), ("G1 Z5", 1), ("G28", 1), ("G28 C", 1), ("G4 S1", 1), ("G92 X0", 1), ("G90", 0), ("G91", 0), ("G21", 0),
    ("M0", 1), ("M1 S5", 1), ("M226 P5", 1), ("M428", 1), ("M750", 1), ("M751", 1), ("M752", 1), ("M753", 0), ("M754", 0), ("M756", 0), ("M757", 0), ("M758 U3", 1),
    ("M280 P1 S30", 1), ("M280 P0 S0", 1), ("M280 P0 S-1", 0), ("M280 P0", 0), ("M280 P1 S115 T800", 1),
    ("M42 P4 S1", 1), ("M42 P4 S0", 0), ("M42 P4 S128", 1), ("M42 P4 T2", 1), ("M42 P4 T2 S0", 1), ("M42 P4 T1 S0", 0),
    ("M42 P4 T1", 1), ("M42 P42 S1", 1), ("M42 P42 S0", 0), ("M42 P7 S1", 1), ("M42 P7 S0", 0), ("M42 P7 T0", 1),
    ("M84", 0), ("M84 S0", 0), ("M84 S120", 0), ("M18", 0), ("M17", 0), ("M114", 0), ("M118 RMR:HOMED_ALL", 0), ("M400", 0),
    ("M760 S3", 1), ("M761 S3", 1), ("M762 E1", 0),    # with RMR_X1P_TOWER, which is off in the repo
    ("M999", 0), ("M108", 0), ("M201 X100", 0), ("T0", 0), ("hello", 0),
]

Head = r"""
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <sstream>
#include <string>
#include <vector>
#define EMERGENCY_PARSER 1
#define _P_1 ~, 1
#define _E3(a, b, ...) b
#define _E2(...) _E3(__VA_ARGS__)
#define _E1(v) _E2(_P_##v, 0, 0)
#define ENABLED(v) _E1(v)
#define TERN0(v, a) (ENABLED(v) ? (a) : false)
#define TERN_(v, a)
#define FORCE_INLINE inline
#define ISEOL(c) ((c) == '\n' || (c) == '\r')
#define PIN_EXISTS(p) 1
#define HAS_SERVOS 1
#define NUM_SERVOS 2
#define NUM_SERIAL 1
#define PENDING(now, when) (int32_t((now) - (when)) < 0)
#define PORT_REDIRECT(x)
#define DEBUGGING(x) false
#define SERIAL_ECHO_START() Echo("echo:")
#define SERIAL_ECHOPGM(...) Echo(__VA_ARGS__)
#define SERIAL_ECHOLN(x) Echo(x, "\n")
#define SERIAL_EOL() Echo("\n")
@PINS@
typedef uint32_t millis_t;
static std::string Out; static uint32_t Now; static int Oks, Taken;
inline void Echo() {}
template<class T, class... A> void Echo(T v, A... r) { std::ostringstream o; o << v; Out += o.str(); Echo(r...); }
static millis_t millis() { return Now; }
static void idle();
bool wait_for_user, wait_for_heatup;
#include "rmr_stop_core.h"
"""

Middle = r"""
bool EmergencyParser::killed_by_M112, EmergencyParser::quickstop_by_M410, EmergencyParser::enabled;
rmr_stop_core::Counter EmergencyParser::stops;
EmergencyParser emergency_parser;
static struct { int read() { return 115; } } servo[2];
static struct { void msgDone() {} } SERIAL_IMPL;

static struct Parser {   // the few calls the cut code makes; a word's value must follow its letter
  char command_letter; uint16_t codenum; const char *command_ptr; const char *value;
  void parse(const char *p) {
    while (*p == ' ') ++p;
    if (*p == 'N') { ++p; while (*p >= '0' && *p <= '9') ++p; while (*p == ' ') ++p; }
    command_ptr = p; command_letter = '?'; codenum = 0;
    if ((*p == 'G' || *p == 'M' || *p == 'T') && p[1] >= '0' && p[1] <= '9') { command_letter = *p; codenum = atoi(p + 1); }
  }
  bool is_command(char l, uint16_t n) { return command_letter == l && codenum == n; }
  bool seenval(char c) {
    const char *p = strchr(command_ptr + 1, c);
    if (!p || !(p[1] == '-' || (p[1] >= '0' && p[1] <= '9'))) return false;
    value = p + 1; return true;
  }
  int16_t value_int() { return int16_t(atol(value)); }
  uint8_t value_byte() { const long v = atol(value); return v < 0 ? 0 : v > 255 ? 255 : v; }
  int intval(char c, int dflt) { return seenval(c) ? value_int() : dflt; }
} parser;

// The serial port and the queue, as in MarlinSerial.cpp and queue.cpp: a ring of 128 (127 used), 4 lines, no line numbers checked.
struct Arrival { uint32_t t; std::string bytes; };
static std::vector<Arrival> Script; static size_t Next;
static std::string Rx; static EmergencyParser::State EpState;
static struct GCodeQueue {
  struct CommandLine { char buffer[96]; };
  struct Ring {
    int length, r; CommandLine lines[4];
    bool empty() { return !length; }
    CommandLine &peek_next_command() { return lines[r]; }
    void advance_r() { if (length) { r = (r + 1) % 4; --length; } }
    void clear() { length = r = 0; }
    void add(const char *s) { strcpy(lines[(r + length) % 4].buffer, s); ++length; ++Taken; }
  } ring_buffer;
  struct { char line_buffer[96]; int count; } serial_state[1];
  void ok_to_send() { ++Oks; }
  void read() {
    auto &s = serial_state[0];
    while (ring_buffer.length < 4 && Rx.size()) {
      const char c = Rx[0]; Rx.erase(0, 1);
      if (c != '\n') { if (s.count < 95) s.line_buffer[s.count++] = c; continue; }
      if (!s.count) continue;
      s.line_buffer[s.count] = 0; s.count = 0; ring_buffer.add(s.line_buffer);
    }
  }
} queue;
static bool serial_data_available(uint8_t) { return !Rx.empty(); }
static auto &ring_buffer = queue.ring_buffer; static auto &serial_state = queue.serial_state;
static void Deliver() {
  while (Next < Script.size() && Script[Next].t <= Now) {
    for (char c : Script[Next].bytes) { emergency_parser.update(EpState, c); if (Rx.size() < 127) Rx += c; }
    ++Next;
  }
}
static struct { int blocks; bool is_full() { return blocks >= 15; } } planner;
static bool Abort;
static void idle() {   // reads the port first, then acts on a Stop, as manage_inactivity() and Temperature::task() do
  if (++Now > 60000) { printf("  FAIL  no end after 60 s\n%s", Out.c_str()); fflush(stdout); _Exit(1); }
  Deliver(); queue.read();
  if (emergency_parser.quickstop_by_M410) { emergency_parser.quickstop_by_M410 = false; planner.blocks = 0; Abort = true; }
}
struct GcodeSuite {
  static void dwell(millis_t); static bool skippedAfterStop(); static void process_next_command(); static void process_parsed_command();
  static void G0_G1();
};
"""

Tail = r"""
#define KEEPALIVE_STATE(x)
#define UNUSED(x) (void)x
#define ELAPSED(now, when) (!PENDING(now, when))
#define idle(...) idle()
static struct { bool button_pressed() { return false; } } ui; static void safe_delay(int) {}
void wait_for_user_response(millis_t ms = 0, const bool no_sleep = false) {
@USERWAIT@
#undef idle
void GcodeSuite::G0_G1() {
@G1WAIT@
  ++planner.blocks;
}
void GcodeSuite::process_parsed_command() {
  Echo("run ", parser.command_ptr, "\n");
  if (parser.command_letter == 'G' && parser.codenum <= 1) G0_G1();
  else if (parser.is_command('G', 4)) dwell(parser.seenval('S') ? millis_t(parser.value_int()) * 1000 : 0);
  else if (parser.is_command('M', 750)) { Abort = false; for (int i = 0; i < 26000 && !Abort; i++) idle(); if (Abort) Echo("aborted\n"); }
  else if (parser.is_command('M', 0)) wait_for_user_response();
  else if (parser.is_command('M', 752)) for (int i = 0; i < 3000; i++) idle();
  else if (!strncmp(parser.command_ptr, "PLAN", 4)) planner.blocks = 15;
  else if (!strcmp(parser.command_ptr, "CLEAR")) { for (int i = 0; i < 5; i++) idle(); Taken -= queue.ring_buffer.length - 1; queue.ring_buffer.clear(); }
  queue.ok_to_send();
}
static void Advance() {   // GCodeQueue::advance()
  if (ring_buffer.empty()) {
@FORGET@
    return;
  }
  GcodeSuite::process_next_command();
  ring_buffer.advance_r();
}
static int Bad, Runs;
static void Check(const char *name, bool ok, const std::string &why, bool verbose) {
  Runs++; if (!ok) Bad++;
  if (!ok || verbose) printf("  %s  %s\n", ok ? "PASS" : "FAIL", name);
  if (!ok) printf("%s", why.c_str());
}
static void Run(const char *name, std::vector<Arrival> script, const char *want, uint32_t last, bool verbose) {
  Script = script; Next = 0; Rx.clear(); Out.clear(); Now = 0; Oks = Taken = 0; queue.ring_buffer.clear(); serial_state[0].count = 0;
  planner.blocks = 0; EpState = EmergencyParser::EP_RESET; Abort = false;
  uint32_t done = 0;
  while (Now < last + 5000) { idle(); ++Now; Deliver(); const int before = Oks; Advance(); if (Oks != before) done = Now; }
  std::ostringstream why;
  why << "    got:\n" << Out << "    want:\n" << want << "    last line done at " << done << " ms, limit " << last << "; " << Taken << " lines, "
      << Oks << " ok; Stop still pending: " << emergency_parser.stops.pending() << "\n";
  Check(name, Out == want && done <= last && Oks == Taken && !emergency_parser.stops.pending(), why.str(), verbose);
}
static bool Starts(const char *line) { parser.parse(line); return startsSomething(); }
int main(int argc, char **) {
  const bool v = argc > 1;
@CASES@
  { // An M410 arrives while the queue is being looked at: it must stay pending.
    rmr_stop_core::Counter c = { 5, 4 };
    c.forgetLost([&]{ c.received(); return true; });
    Check("an M410 that arrives during the look at the queue", c.pending() && c.done == 5, "    it was thrown away\n", v);
    c.dispatched();
    Check("its own line then ends it", !c.pending(), "    still pending\n", v);
    c.seen = 5; c.done = 4; c.forgetLost([]{ return false; });
    Check("something still waits: nothing is forgotten", c.pending(), "    forgotten\n", v);
    c.seen = c.done = 7; c.dispatched();
    Check("an M410 line that the interrupt did not see", !c.pending(), "    pending\n", v);
    c.seen = 255; c.done = 255; c.received();
    Check("the counters wrap", c.seen == 0 && c.pending() && (c.dispatched(), !c.pending()), "    lost count\n", v);
  }
  printf("%d of %d checks passed\n", Runs - Bad, Runs);
  return Bad != 0;
}
"""


def Read(*path):
    with open(os.path.join(Src, *path), encoding="utf-8") as f:
        return f.read()


def Cut(text, start, end):
    if text.count(start) != 1:
        sys.exit("%r is in the source %d times, not once" % (start, text.count(start)))
    a = text.index(start)
    return text[a:text.index(end, a) + len(end)]


def Lit(s):
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def Program():
    ep, gcode, queue, g1 = (Read(*p) for p in (("feature", "e_parser.h"), ("gcode", "gcode.cpp"), ("gcode", "queue.cpp"),
                                                ("gcode", "motion", "G0_G1.cpp")))
    adv = Read("..", "Configuration_adv.h")
    pins = "".join(Cut(adv, "#define %s " % n, "\n").replace("LOW", "0").replace("HIGH", "1") for n in
                   ("UV_LAMP_PIN", "UV_LAMP_OFF_LEVEL", "SOLENOID_VALVE_PIN", "SOLENOID_VALVE_OFF_LEVEL"))
    out = Head.replace("@PINS@", pins) + Cut(ep, "class EmergencyParser {", "\n};\n").replace("#if HAS_MEDIA", "#if 0") + Middle
    out += Cut(gcode, "void GcodeSuite::dwell(", "\n}\n") + Cut(gcode, "bool GcodeSuite::skippedAfterStop(", "\n}\n")
    out += Cut(gcode, "  static bool startsSomething(", "\n  }\n") + Cut(gcode, "void GcodeSuite::process_next_command(", "\n}\n")
    wait = Cut(g1, "    while (planner.is_full()) idle();", "if (skippedAfterStop()) return;").replace("#endif", "")
    userwait = Cut(Read("MarlinCore.cpp"), "    UNUSED(no_sleep);\n    KEEPALIVE_STATE(PAUSED_FOR_USER);", "\n  }\n")
    forget = Cut(queue, "      emergency_parser.stops.forgetLost(", "});")
    cases = []
    for name, script, want, last in Cases:
        cases.append("  Run(%s, { %s }, %s, %d, v);\n" % (Lit(name), ", ".join("{ %d, %s }" % (t, Lit(b)) for t, b in script),
                                                        Lit("".join(w + "\n" for w in want)), last))
    for line, skipped in Table:
        cases.append('  Check(%s, Starts(%s) == %s, "    want %s\\n", v);\n'
                     % (Lit(line), Lit(line), ("false", "true")[skipped], ("runs", "skipped")[skipped]))
    return out + Tail.replace("@G1WAIT@", wait).replace("@USERWAIT@", userwait).replace("@FORGET@", forget).replace("@CASES@", "".join(cases))


def Run():
    p = argparse.ArgumentParser()
    p.add_argument("--cxx", default=None)
    p.add_argument("-v", action="store_true", help="print every check")
    a = p.parse_args()
    cxx = a.cxx or next((c for c in ("g++", "clang++") if shutil.which(c)), None)
    if not cxx:
        sys.exit("no host C++ compiler found (g++ or clang++); pass --cxx")
    with tempfile.TemporaryDirectory() as d:
        src, exe = os.path.join(d, "rmr_stop.cpp"), os.path.join(d, "rmr_stop.exe")
        with open(src, "w", encoding="utf-8") as f:
            f.write(Program())
        r = subprocess.run([cxx, "-std=c++17", "-Wall", "-DRMR_X1P_TOWER", "-I", os.path.join(Src, "feature"), "-o", exe, src], capture_output=True, text=True)
        if r.returncode:
            sys.exit("the cut firmware code does not compile:\n" + r.stderr)
        if r.stderr:
            print(r.stderr)
        sys.exit(subprocess.run([exe] + (["-v"] if a.v else [])).returncode)


if __name__ == "__main__":
    Run()
