"""Host test of the X1P storage tower's rules (src/feature/x1p_tower_core.h, issue #638).

Compiles the firmware's own rules with the numbers of the RMR_X1P_TOWER block in Configuration.h and runs
them against a simulated tower: a rack with 16 slots, a fork that carries a set, switches, a light beam, a
head. The simulation knows where everything really is, and complains when the rules move the fork into
something, move two axes at once, or move at all with the head down or the motors dead.

- take and put must be exactly the steps written down below, for all 16 slots.
- Every input stuck at either level, the light dead, each motor stalled, a Stop and a power loss, each
  starting at every single step of take, put and home. Then the tower must be locked, or the end must be
  what the command promised. A dead light that hides an empty fork must lock at the next M762 E1.
- The edges of every rule, the head rule against a second opinion, and numbers that must not compile.

No Mega is needed, only a C++ compiler. Usage: python tools/x1p_tower_host_test.py [--cxx g++]
"""

import argparse
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile

Root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Marlin = os.path.join(Root, "firmware", "Marlin-2.1.2.7", "Marlin")
Feature = os.path.join(Marlin, "src", "feature")

# What the brief of #638 says a take and a put are. A height is a word here, a number in the simulation.
Take = ["deck empty", "A in", "U 134.1", "A up", "U 0", "deck set", "A handover", "deck set"]
Put = ["deck set", "A up", "deck set", "U 134.1", "A in", "U 0", "deck empty", "A park"]


def Read(*path):
    with open(os.path.join(Marlin, *path), encoding="utf-8") as f:
        return f.read()


def Block():
    text = Read("Configuration.h")
    a, b = "  #define RMR_X1P_SENSOR ", "  // Marlin's settings of the two axes"
    if text.count(a) != 1 or text.count(b) != 1:
        sys.exit("the RMR_X1P_TOWER block of Configuration.h is not as expected")
    return text[text.index(a):text.index(b)]


def With(block, **values):
    for name, value in values.items():
        block, n = re.subn(r"(?m)^(  #define %s +)\S+" % name, lambda m: m.group(1) + str(value), block)
        if n != 1:
            sys.exit("%s is in the block %d times" % (name, n))
    return block


Sim = r'''
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <string>
#include <vector>
@BLOCK@
#include "x1p_tower_core.h"
using namespace x1p_core;

static int bad = 0, checks = 0;
static void Expect(const bool ok, const std::string &what) {
  checks++;
  if (!ok) { bad++; if (bad < 40) printf("  FAIL  %s\n", what.c_str()); }
}

enum Fault { NONE, HIGH_A_HOME, HIGH_FORK_A, HIGH_FORK_B, HIGH_DECK, LOW_A_HOME, LOW_FORK_A, LOW_FORK_B, LOW_DECK,
             LIGHT_DEAD, FLICKER_A_HOME, FLICKER_FORK_A, STALL_A, STALL_U, STOP_NOW, POWER_CUT, POWER_BLINK, FAULTS };
static const char *FaultName[] = { "none", "home switch reads HIGH", "switch A reads HIGH", "switch B reads HIGH", "receiver reads HIGH",
  "home switch reads LOW", "switch A reads LOW", "switch B reads LOW", "receiver reads LOW", "light dead", "home switch flickers", "switch A flickers", "elevator stalls", "fork stalls",
  "Stop", "power cut", "power blinks" };

struct Machine {
  // What is true
  float h = 200, f = 0;             // the fork's underside over the bench; the fork's way into rack B
  bool aHome = false;               // the home switch, with its own hysteresis
  bool slot[17] = {}, onFork = false, light = false, crash = false;
  float headZ = 0; bool zHomed = true;
  // What the firmware believes
  float count[2] = { 0, 0 };
  bool flag[2] = {}, power = true, stop = false, loss = false;
  // The move under way
  int axis = -1; float target = 0, feed = 0;
  // The fault, and from which event on
  Fault fault = NONE; long at = -1, events = 0;
  bool active() const { return fault != NONE && events >= at; }
  std::vector<std::string> log; std::string crashWhy;

  void Crash(const char *why) { if (!crash) { crash = true; crashWhy = why; } }
  void Tick() {
    events++;
    if (events == at) {
      if (fault == STOP_NOW) { stop = true; axis = -1; }
      if (fault == POWER_CUT || fault == POWER_BLINK) { loss = true; axis = -1; flag[0] = flag[1] = false; zHomed = false; power = false; }
    }
    if (fault == POWER_BLINK && events == at + 3) power = true;
  }
  int SlotNear() const { for (int n = 1; n <= 16; n++) if (h > slotHeight(n) - 0.2f && h < slotHeight(n) + float(X1P_LIFT) + 0.2f) return n; return 0; }
  void Physics(const int moved, const float before) {
    if (h <= float(X1P_A_HOME)) aHome = true;
    if (h > float(X1P_A_HOME) + 0.6f) aHome = false;
    if (h < float(X1P_A_STOP_LOW)) h = X1P_A_STOP_LOW;
    if (h > float(X1P_A_STOP_HIGH)) h = X1P_A_STOP_HIGH;
    if (f > float(X1P_U_STOP)) f = X1P_U_STOP;
    const bool inRack = f > 4.0f;
    const int n = SlotNear();
    const float rel = n ? h - slotHeight(n) : 0;
    if (moved == 1 && inRack && !teachRun) {
      if (!n) Crash("the fork moves in the rack beside a slot");
      else if (onFork && slot[n]) Crash("the fork pushes a set into a set");
      else if (onFork && fabsf(rel - float(X1P_LIFT)) > 0.3f) Crash("the fork drags a set through the rack");
      else if (!onFork && slot[n] && fabsf(rel) > 0.3f) Crash("the fork runs into a set");
    }
    if (moved == 0 && inRack) {
      if (!n) Crash("the elevator moves with the fork in the rack");
      else if (f < 133) Crash("the elevator moves with the fork half in");
      else if (rel > 2 && slot[n] && !onFork) { slot[n] = false; onFork = true; }
      else if (rel < 2 && onFork) { onFork = false; if (slot[n]) Crash("two sets in one slot"); slot[n] = true; }
    }
    (void)before;
  }
  bool teachRun = false;

  // The interface of x1p_tower_core.h
  bool truth(const Input in) {
    Tick();
    if (active()) {
      if (fault == HIGH_A_HOME + int(in)) return true;
      if (fault == LOW_A_HOME + int(in)) return false;
    }
    const auto within = [&](float a, float b) { return f >= a && f <= b; };
    switch (in) {
      case IN_A_HOME: return aHome == bool(X1P_A_HOME_CLOSED);
      // Each fork switch also closes for short stretches on the way, never both
      case IN_FORK_A: return (within(-2.0f, 2.2f) || within(40, 44) || within(90, 93)) == bool(X1P_FORK_A_CLOSED);
      case IN_FORK_B: return (within(-3.0f, 2.4f) || within(60, 64) || within(132.5f, 136)) == bool(X1P_FORK_B_CLOSED);
      default: return (onFork || !light || (active() && fault == LIGHT_DEAD)) == bool(X1P_BEAM_CUT);
    }
  }
  // The same input, wrong for 3 events only
  bool flicker(const Input in) const { return events >= at && events < at + 3 && ((fault == FLICKER_A_HOME && in == IN_A_HOME) || (fault == FLICKER_FORK_A && in == IN_FORK_A)); }
  bool level(const Input in) { const bool v = truth(in); return flicker(in) ? !v : v; }
  void emitter(const bool on) { Tick(); light = on; }
  void wait(uint16_t) { Tick(); }
  void settle() { Tick(); }
  bool start(const Axis ax, const float to, const float fd) {
    Tick();
    if (axis >= 0) Crash("a second move while one runs");
    if (headZ > float(X1P_HEAD_UP_Z)) Crash("a tower move with the head down");
    // The power may go in the few readings between the last look at it and this. Then the next look stops the move.
    if (!power && events > at + 6) Crash("a move without motor power");
    if (stop || loss) return false;                 // the planner refuses for a second
    axis = ax; target = to; feed = fd;
    char s[60]; snprintf(s, sizeof s, "%c %.3f @%.2f", ax ? 'U' : 'A', to, fd); log.push_back(s);
    return true;
  }
  bool moving() {
    Tick();
    if (axis < 0) return false;
    float &c = count[axis];
    const float left = fabsf(target - c), done = fabsf(c - from());
    const float step = feed <= 2 && !(feed == float(X1P_A_LIFT_FEED) && f > 100) ? (left > 20 ? 5.0f : 0.05f) : (left > 4 && done > 4 ? 3.0f : 0.5f);
    const float d = (target > c ? 1 : -1) * (left < step ? left : step);
    const bool stalled = active() && fault == (axis ? STALL_U : STALL_A);
    float &real = axis ? f : h;
    const float before = real;
    // A long way down to the home switch goes in big steps here: it must not jump over the edge.
    if (axis == 0 && feed == float(X1P_A_HOME_FEED) && d < -1 && real + d < float(X1P_A_HOME) + 1) { slow = true; }
    const float dd = slow && d < -0.05f ? -0.05f : d;
    c += dd; if (!stalled) real += dd;
    Physics(axis, before);
    if (fabsf(target - c) < 1e-4f) { axis = -1; slow = false; return false; }
    return true;
  }
  bool slow = false;
  float from() const { return start_; }
  float start_ = 0;
  void halt() { axis = -1; slow = false; for (int i = 0; i < 5; i++) Tick(); }   // about a second
  float pos(const Axis ax) { return count[ax]; }
  void place(const Axis ax, const float at_) { Tick(); if (axis >= 0) Crash("the count is set in a move"); count[ax] = at_; start_ = at_; }
  bool headUp() { return zHomed && headZ <= float(X1P_HEAD_UP_Z) + 0.01f; }
  bool powered() { return power; }
  bool trusted(const Axis ax) { return flag[ax]; }
  void setHomed(const Axis ax) { flag[ax] = true; }
  void unhome() { flag[0] = flag[1] = false; }
  bool stopSeen() { return stop; }
  bool lossSeen() { return loss; }
  void forget() { stop = loss = false; }
};

typedef Tower<Machine> T;

static T Fresh(const bool set3=true) {              // a homed tower, sets in all slots but 5
  T t = T();
  for (int n = 1; n <= 16; n++) t.hw.slot[n] = n != 5;
  if (!set3) t.hw.slot[3] = false;
  t.hw.f = 0.7f; t.hw.count[1] = 55; t.hw.count[0] = -3;
  const Why w = t.home(true, true);
  if (w != FINE || t.hw.crash) { printf("  FAIL  the first home: %d %s\n", w, t.hw.crashWhy.c_str()); bad++; }
  t.hw.log.clear(); t.hw.events = 0;
  return t;
}
static T AfterTake(const int n) { T t = Fresh(); t.take(n); t.hw.log.clear(); t.hw.events = 0; return t; }
static T AfterPick(const int n) {                    // the head took the set, M762 E1, gave it back, M762 E0
  T t = AfterTake(n);
  t.hw.onFork = false; Expect(t.expect(true) == FINE, "E1 after a pick");
  t.hw.onFork = true;  Expect(t.expect(false) == FINE, "E0 after a put-back");
  t.hw.log.clear(); t.hw.events = 0;
  return t;
}
static std::string S(const char *f, double a=0, double b=0, double c=0) { char s[200]; snprintf(s, sizeof s, f, a, b, c); return s; }

// The locked state: nothing moves, no G0/G1, only G28 U A helps
static void ExpectLocked(T &t, const std::string &what) {
  t.refresh();
  Expect(t.locked >= FirstFault, what + ": not locked");
  Expect(!t.homedA && !t.homedU && !t.hw.flag[0] && !t.hw.flag[1] && !t.teach && !t.pickSeen && !t.ready(), what + ": homed in the lock");
  const size_t moves = t.hw.log.size();
  t.hw.power = true; t.hw.zHomed = true; t.hw.headZ = 0;
  Expect(t.take(2) == LOCKED && t.put(2, true) == LOCKED && t.expect(true) == LOCKED && t.expect(false) == LOCKED
         && t.setTeach(true) == LOCKED && t.jog(ELEVATOR, 100, 1) == LOCKED && t.jog(FORK, 1, 1) == LOCKED
         && t.home(true, false) == NAME_BOTH && t.home(false, true) == NAME_BOTH, what + ": something runs in the lock");
  Expect(t.locked && t.hw.log.size() == moves, what + ": something moved in the lock");
}
// A person repairs the fault, pushes the fork home, takes the set off, and sends G28 U A
static void Recover(T &t, const std::string &what) {
  t.hw.fault = NONE; t.hw.onFork = false; t.hw.f = 0.3f; t.hw.axis = -1;
  t.hw.crash = false; Expect(t.home(true, true) == FINE && !t.locked && t.homed() && !t.hw.crash, what + ": G28 U A does not free it");
}

enum Job { TAKE, PUT, HOME };
static Why Do(T &t, const Job job, const int n) { return job == TAKE ? t.take(n) : job == PUT ? t.put(n, false) : t.home(true, true); }

static void Sweep(const Job job, const int n) {
  const char *jobs[] = { "take", "put", "home" };
  T base = job == PUT ? AfterPick(n) : Fresh();
  if (job == HOME && n) { base.jog(ELEVATOR, 100, 10); base.hw.log.clear(); base.hw.events = 0; }   // from higher up
  long total; { T t = base; Expect(Do(t, job, n) == FINE && !t.hw.crash, "the plain run " + t.hw.crashWhy); total = t.hw.events; }
  long locked = 0, harmless = 0, hidden = 0;
  for (int k = HIGH_A_HOME; k < FAULTS; k++) for (long at = 1; at <= total; at++) {
    T t = base; t.hw.fault = Fault(k); t.hw.at = at;
    const Why w = Do(t, job, n);
    const std::string what = S("", 0) + jobs[job] + S(" %.0f, event %.0f of %.0f: ", n, at, total) + FaultName[k];
    // A stalled motor only ends short; a switch that lies cannot make the fork hit anything either
    if (k != STALL_A && k != STALL_U) Expect(!t.hw.crash, what + ": " + t.hw.crashWhy);
    t.refresh();
    if (t.locked) {
      Expect(w >= FirstFault || w == FINE || w == LOCKED || w == DECK_FULL || w == PUSH_FORK || w == HEAD_LOW || w == NO_POWER, what + S(": odd answer %.0f", w));
      locked++; ExpectLocked(t, what); Recover(t, what); continue;
    }
    if (w != FINE) {                                 // refused: then nothing moved
      Expect(w < FirstFault && t.hw.log.empty(), what + S(": answer %.0f without a lock", w)); harmless++; continue;
    }
    // It said it worked. Then it did, or the only lie is the dead light, which the next M762 E1 finds
    // Steps that the fork loses in its last 2 mm stay unseen: both switches are closed there already.
    const float u = k == STALL_U ? 2.3f : 0.2f;
    const bool ok = fabsf(t.hw.f) < u
                  && (job == TAKE ? fabsf(t.hw.h - float(X1P_HANDOVER)) < 0.1f && t.hw.onFork && !t.hw.slot[n]
                    : job == PUT ? fabsf(t.hw.h - float(X1P_A_PARK)) < 0.1f && !t.hw.onFork && t.hw.slot[n]
                    : fabsf(t.hw.h - float(X1P_A_HOME)) < float(X1P_A_EDGE_TOL) + 0.06f && t.homed());
    if (ok) { harmless++; continue; }
    // A motor that stalls on the last way: no switch sees the elevator up there. Named in the document.
    Expect(k == STALL_A && (job != HOME), what + ": it says it worked, and it did not");
    hidden++;
  }
  printf("%s %d: %ld events, %d faults at each: %ld locked, %ld harmless, %ld an elevator that lost steps far from its switch\n",
         jobs[job], n, total, FAULTS - 1, locked, harmless, hidden);
}

static std::string Walk(T &t, const Job job, const int n) {   // the run as the words of the specification
  const Why w = Do(t, job, n);
  std::string s = w == FINE ? "" : S("answer %.0f ", w);
  for (const std::string &m : t.hw.log) s += m + "|";
  return s;
}
static void Order(const Job job, const char *want[], const int count) {
  for (int n = 1; n <= 16; n++) {
    T t = job == PUT ? AfterPick(n == 5 ? 4 : n) : Fresh();
    if (job == PUT && n == 5) t.hw.slot[4] = true;    // the set of 4 goes into the empty 5
    if (job == TAKE && n == 5) t.hw.slot[5] = true;
    std::string w;
    const float in = 78.1f + (n - 1) * 16.0f;         // the untaught numbers: 78.1 to 318.1
    for (int i = 0; i < count; i++) {
      const std::string m = want[i];
      if (m == "A in") w += S("A %.3f @%.2f|", in, job == TAKE ? 10 : 2);
      else if (m == "A up") w += S("A %.3f @%.2f|", in + 5.7f, job == TAKE ? 2 : 10);
      else if (m == "A handover") w += "A 327.850 @10.00|";
      else if (m == "A park") w += "A 78.100 @10.00|";
      else if (m == "U 0") w += "U 0.000 @50.00|";
      else if (m == "U 134.1") w += "U 134.100 @50.00|";
      else w += m + "|";
    }
    const std::string got = Walk(t, job, n);
    Expect(got == w, S("the order, slot %.0f: ", n) + "\n        want " + w + "\n        got  " + got);
    Expect(!t.hw.crash, t.hw.crashWhy);
  }
}

// The head rule's second opinion: walk the line and look at every point
static Why Walked(const float *a, const float *b, const bool xHomed, const bool zHomed, const bool wayOut, const bool onlyZ, const bool ready) {
  const bool down = b[2] > a[2] + 0.001f, same = a[0] == b[0] && a[1] == b[1];
  if (down && (!xHomed || !zHomed)) return DOWN_UNHOMED;
  if (b[0] > a[0] && !zHomed && (!wayOut || b[0] > 341.01f)) return RIGHT_UNHOMED;
  if (same && !down && onlyZ) return FINE;
  bool enters = false;
  for (int i = 0; i <= 2000 && !enters; i++) {
    const double t = i / 2000.0, x = a[0] + t * (double(b[0]) - a[0]), z = a[2] + t * (double(b[2]) - a[2]);
    enters = x > 341.0101 && z > 0.5101;
  }
  if (!enters) return FINE;
  const auto in = [](const float *p) { return fabs(p[0] - 506.0) <= 1.0101 && fabs(p[1] - 85.0) <= 1.0101; };
  if (!in(a) || !in(b)) return OVER_TOWER;
  if (!same || !onlyZ) return ONLY_Z;
  return ready ? FINE : NOT_READY;
}

static void HeadRule() {
  const float Xs[] = { 0, 300, 340.9f, 341, 341.2f, 420, 504.8f, 505, 506, 507, 507.2f, 600, 770 }, Ys[] = { 0, 60, 83.8f, 84, 85, 86, 86.2f, 200 }, Zs[] = { 0, 0.5f, 0.6f, 40, 150 };
  long n = 0, refused = 0, near_ = 0;
  for (float x0 : Xs) for (float y0 : Ys) for (float z0 : Zs) for (float x1 : Xs) for (float y1 : Ys) for (float z1 : Zs) for (int m = 0; m < 32; m++) {
    const float a[3] = { x0, y0, z0 }, b[3] = { x1, y1, z1 };
    const Why got = headRule(a, b, m & 1, m & 2, m & 4, m & 8, m & 16), want = Walked(a, b, m & 1, m & 2, m & 4, m & 8, m & 16);
    n++; refused += got != FINE;
    if (got == want) continue;
    if (want == FINE && got != FINE) { near_++; continue; }   // a corner cut shorter than one step of the walk
    Expect(false, S("head %.1f %.1f %.1f -> ", x0, y0, z0) + S("%.1f %.1f %.1f: ", x1, y1, z1) + S("%.0f, want %.0f", got, want));
  }
  Expect(near_ < n / 500, S("%.0f lines refused that the walk calls free", near_));
  const float over[3] = { 420, 85, 0 }, low[3] = { 420, 85, 5 }, win[3] = { 506, 85, 0 }, dn[3] = { 506, 85, 60 }, side[3] = { 505.5f, 85, 60 }, left[3] = { 100, 85, 60 };
  const auto rule = [](const float *a, const float *b, bool homed, bool onlyZ, bool ready_) { return headRule(a, b, homed, homed, false, onlyZ, ready_); };
  Expect(rule(over, low, 1, 1, 1) == OVER_TOWER, "down over the tower");
  Expect(rule(low, over, 1, 1, 0) == FINE, "up over the tower");
  Expect(rule(win, dn, 1, 1, 1) == FINE, "down at the handover");
  Expect(rule(win, dn, 1, 1, 0) == NOT_READY, "down at the handover with the tower elsewhere");
  Expect(rule(win, dn, 0, 1, 1) == DOWN_UNHOMED, "down before the home");
  Expect(rule(dn, side, 1, 1, 1) == ONLY_Z, "sideways in the window");
  Expect(rule(dn, dn, 1, 0, 1) == ONLY_Z, "the syringe while the head is down in the window");
  Expect(rule(dn, win, 1, 0, 1) == ONLY_Z, "up together with another axis");
  Expect(rule(left, dn, 1, 1, 1) == OVER_TOWER, "in from the left with the head down");
  // Before Z is homed: X to the left, Y and straight up only; to the right only as the way out, up to X 341
  const float x0[3] = { 0, 60, 0 }, x9[3] = { 340.9f, 60, 0 }, xb[3] = { 341.2f, 60, 0 }, yb[3] = { 0, 0, 0 }, z4[3] = { 0, 60, 0.4f };
  Expect(headRule(x0, x9, 1, 0, 0, 0, 0) == RIGHT_UNHOMED && headRule(x0, x9, 1, 0, 1, 0, 0) == FINE && headRule(x0, xb, 1, 0, 1, 0, 0) == RIGHT_UNHOMED, "X right before Z is homed");
  Expect(headRule(x9, x0, 0, 0, 0, 0, 0) == FINE && headRule(x0, yb, 0, 0, 0, 0, 0) == FINE && headRule(z4, x0, 0, 0, 0, 1, 0) == FINE && headRule(x0, x9, 0, 1, 0, 0, 0) == FINE, "what stays free");
  Expect(headRule(x0, z4, 0, 1, 0, 1, 0) == DOWN_UNHOMED && headRule(x0, z4, 1, 0, 1, 1, 0) == DOWN_UNHOMED, "down before X and Z are homed, a little too");
  printf("head rule: %ld lines, %ld refused, %ld refused that the walk's steps missed\n", n, refused, near_);
}

static void Edges() {
  // Before any home
  { T t = T(); t.hw.f = 0.5f;
    Expect(t.take(1) == NOT_HOMED && t.put(1, true) == NOT_HOMED && t.expect(true) == NOT_HOMED && t.setTeach(true) == NOT_HOMED
           && t.jog(ELEVATOR, 100, 1) == NOT_HOMED && t.jog(FORK, 0, 1) == NOT_HOMED && t.home(false, true) == FORK_FIRST, "before a home");
    t.hw.stop = true; t.refresh(); Expect(!t.locked, "a Stop with nothing homed locks");
    t.hw.loss = true; t.refresh(); Expect(!t.locked, "a power loss with nothing homed locks");
    Expect(t.home(true, false) == FINE && t.homedU && !t.homedA && t.home(false, true) == FINE && t.homed(), "G28 U, then G28 A");
    t.hw.slot[1] = true;
    t.hw.stop = true; t.refresh(); Expect(!t.locked && t.homed() && t.take(1) == FINE, "a Stop with the tower idle and the fork home");
    t.hw.headZ = 90; t.hw.stop = true; t.refresh(); Expect(!t.locked && t.ready(), "a Stop while the head is down at the handover");
    Expect(t.expect(true) == HEAD_LOW && t.expect(false) == HEAD_LOW && t.setTeach(true) == HEAD_LOW && !t.locked && t.homed(), "M762 E1, E0, T1 with the head down");
    t.hw.headZ = 0; t.hw.onFork = false; t.setTeach(true); t.hw.stop = true; t.refresh(); Expect(t.locked == STOP, "a Stop in teach mode"); ExpectLocked(t, "after a Stop in teach mode");
    t.hw.loss = true; t.refresh(); Expect(t.locked == POWER_LOST, "a power loss in a lock names the power loss");
    Recover(t, "after a power loss in a lock"); }
  // The fork's home: where it may start, and what the edge says
  for (float f0 : { -1.9f, -1.0f, 0.0f, 1.5f, 2.1f }) { T t = T(); t.hw.f = f0;
    Expect(t.home(true, false) == FINE && fabsf(t.hw.f) < 0.11f, S("the fork's home from %.1f ends at %.3f", f0, t.hw.f)); }
  for (float f0 : { -2.5f, 2.3f, 42.0f, 62.0f, 134.0f }) { T t = T(); t.hw.f = f0;
    Expect(t.home(true, true) == PUSH_FORK && t.hw.log.empty() && !t.locked, S("the fork's home from %.1f", f0)); }
  // The elevator's home: high up, on the switch, at the lower stop
  for (float h0 : { 330.3f, 200.0f, 78.0f, 76.8f, 76.6f, 75.6f }) { T t = T(); t.hw.h = h0; t.hw.aHome = h0 < 77.1f;
    Expect(t.home(true, true) == FINE && fabsf(t.hw.h - 76.6f) < 0.11f && t.hw.count[0] == float(X1P_A_HOME), S("the elevator's home from %.1f ends at %.3f", h0, t.hw.h)); }
  // Rule 2: head, power
  { T t = Fresh(); t.hw.headZ = 0.5f; Expect(t.take(1) == FINE, "Z 0.5 is up"); }
  { T t = Fresh(); t.hw.headZ = 0.6f;
    Expect(t.take(1) == HEAD_LOW && t.jog(ELEVATOR, 90, 1) == HEAD_LOW && t.home(true, true) == HEAD_LOW && !t.locked && t.homed(), "Z 0.6 is not"); }
  { T t = Fresh(); t.hw.zHomed = false; Expect(t.take(1) == HEAD_LOW, "Z not homed"); }
  { T t = Fresh(); t.hw.power = false; Expect(t.take(1) == NO_POWER && t.home(true, true) == NO_POWER && t.hw.log.empty(), "pin 43 not seen"); }
  { T t = Fresh(); t.hw.loss = true; t.refresh(); Expect(t.locked == POWER_LOST, "a power loss with the tower idle"); }
  // A set on the deck keeps the tower from homing
  { T t = Fresh(); t.hw.onFork = true; Expect(t.home(true, true) == DECK_FULL && t.homed() && t.hw.log.empty(), "home with a set on the deck");
    Expect(t.setTeach(true) == DECK_FULL && !t.teach, "teach mode with a set on the deck");
    Expect(t.take(3) == DECK_NOT_EMPTY && t.locked, "take with a set on the deck"); }
  // An empty slot, a wrong number
  { T t = Fresh(); Expect(t.take(5) == NO_SET && t.locked, "take from an empty slot"); ExpectLocked(t, "after an empty slot"); }
  { T t = Fresh(); Expect(t.take(0) == BAD_SLOT && t.take(17) == BAD_SLOT && t.take(-1) == BAD_SLOT && t.take(257) == BAD_SLOT && !t.locked, "slot numbers"); }
  // M761 needs an M762 E1 after the last M760
  { T t = AfterTake(3); Expect(t.put(3, false) == NO_PICK_SEEN && !t.locked && t.put(3, true) == FINE, "put without E1, then with L1"); }
  { T t = AfterPick(3); Expect(t.put(3, false) == FINE && t.take(4) == FINE && t.put(4, false) == NO_PICK_SEEN, "the E1 before the last take does not count"); }
  { T t = AfterTake(3); Expect(t.expect(true) == DECK_NOT_EMPTY && t.locked, "E1 while the set is still there"); }
  { T t = AfterTake(3); t.hw.onFork = false; Expect(t.expect(false) == NO_SET && t.locked, "E0 while the deck is empty"); }
  { T t = AfterTake(3); t.hw.onFork = false; t.hw.fault = LIGHT_DEAD; t.hw.at = 0; Expect(t.expect(true) == DECK_NOT_EMPTY && t.locked, "E1 with a dead light"); }
  // The head comes down only at the handover
  { T t = Fresh(); Expect(!t.ready(), "ready at home"); t.take(3); Expect(t.ready(), "not ready at the handover");
    t.hw.fault = X1P_FORK_A_CLOSED ? LOW_FORK_A : HIGH_FORK_A; t.hw.at = 0; Expect(!t.ready(), "ready with a fork switch open"); }
  // Plain moves
  { T t = Fresh();
    Expect(t.jog(ELEVATOR, 76.5f, 1) == OUT_OF_RANGE && t.jog(ELEVATOR, 329.1f, 1) == OUT_OF_RANGE && t.jog(ELEVATOR, 329, 1) == FINE, "the elevator's limits");
    Expect(t.jog(FORK, 5, 1) == NO_SLOT_HEIGHT, "the fork at no slot");
    Expect(t.setTeach(true) == FINE && t.jog(FORK, 134.2f, 1) == OUT_OF_RANGE && t.jog(FORK, -0.1f, 1) == OUT_OF_RANGE, "the fork's limits");
    t.hw.teachRun = true;
    Expect(t.jog(FORK, 20, 5) == FINE && t.jog(ELEVATOR, 300, 1) == FORK_IS_OUT && t.setTeach(false) == FORK_IS_OUT && t.take(1) == FORK_IS_OUT, "the fork out in teach mode");
    Expect(t.jog(FORK, 134.1f, 5) == FINE && t.jog(FORK, 0, 5) == FINE && t.setTeach(false) == FINE && t.jog(FORK, 5, 1) == NO_SLOT_HEIGHT && !t.locked, "in, out, teach off"); }
  { T t = Fresh(); t.hw.slot[2] = false;
    Expect(t.jog(ELEVATOR, 94.1f, 10) == FINE && t.jog(FORK, 134.1f, 50) == FINE && t.jog(FORK, 0, 50) == FINE, "the fork at slot 2");
    Expect(t.jog(ELEVATOR, 99.8f, 10) == FINE && t.jog(FORK, 134.1f, 50) == FINE && t.jog(FORK, 0, 50) == FINE, "the fork at slot 2 plus the lift");
    Expect(t.jog(ELEVATOR, 94.3f, 10) == FINE && t.jog(FORK, 1, 50) == NO_SLOT_HEIGHT, "the fork 0.2 beside slot 2");
    t.jog(ELEVATOR, 94.1f, 10); t.jog(FORK, 134.1f, 50); t.hw.stop = true; t.refresh(); Expect(t.locked == STOP, "a Stop with the fork in the rack"); }
  { T t = Fresh(); t.jog(ELEVATOR, 94.1f, 10); t.hw.onFork = true; Expect(t.jog(FORK, 9, 50) == DECK_FULL && !t.locked, "a plain fork move with a set"); }
  { T t = Fresh(); t.setTeach(true); Expect(t.home(true, true) == FINE && !t.teach, "a home ends the teach mode"); }
  // Tiny moves: the planner drops them. Nothing is wrong then
  { T t = Fresh(); t.setTeach(true); Expect(t.jog(FORK, 0.1f, 5) == FINE && t.jog(ELEVATOR, 76.61f, 1) == FINE && !t.locked, "tiny moves"); }
  // Another command changed a count, or let the motors go
  { T t = Fresh(); t.hw.count[0] += 0.2f; Expect(t.take(3) == COUNT_CHANGED && t.locked, "the elevator's count changed"); }
  { T t = Fresh(); t.hw.count[1] += 0.2f; Expect(t.take(3) == COUNT_CHANGED && t.locked, "the fork's count changed"); }
  { T t = Fresh(); t.hw.flag[0] = false; Expect(t.take(3) == NOT_HOMED && !t.locked && !t.homedU && !t.ready(), "after an M84"); }
  // Slot heights
  for (int n = 1; n <= 16; n++) Expect(fabsf(slotHeight(n) - (78.1f + 16.0f * (n - 1))) < 0.001f, S("slot %.0f is at %.4f", n, slotHeight(n)));
}

int main() {
  static const char *TakeWant[] = { @TAKE@ }, *PutWant[] = { @PUT@ };
  const std::string part = PART;
  if (part == "edges") {
    Order(TAKE, TakeWant, sizeof TakeWant / sizeof *TakeWant);
    Order(PUT, PutWant, sizeof PutWant / sizeof *PutWant);
    Edges(); HeadRule();
  }
  else if (part == "home") { Sweep(HOME, 0); Sweep(HOME, 1); }
  else for (int n : { 1, 8, 16 }) Sweep(part == "take" ? TAKE : PUT, n);
  printf("%s: %d checks, %d failed\n", part.c_str(), checks, bad);
  return bad != 0;
}
'''

# The same rules with parts switched off
Off = r'''
#include <stdio.h>
#include <math.h>
@BLOCK@
#include "x1p_tower_core.h"
using namespace x1p_core;
struct Machine {
  float c[2]; bool flag[2];
  bool level(Input) { return false; }                    // both fork switches closed, home closed, deck "set"
  void emitter(bool) {} void wait(uint16_t) {} void settle() {}
  bool start(Axis, float, float) { return false; } bool moving() { return false; } void halt() {}
  float pos(Axis a) { return c[a]; } void place(Axis a, float p) { c[a] = p; }
  bool headUp() { return true; } bool powered() { return true; } bool trusted(Axis a) { return flag[a]; }
  void setHomed(Axis a) { flag[a] = true; } void unhome() { flag[0] = flag[1] = false; }
  bool stopSeen() { return false; } bool lossSeen() { return false; } void forget() {}
};
int main() {
  Tower<Machine> t = Tower<Machine>();
  t.homedA = t.homedU = t.hw.flag[0] = t.hw.flag[1] = true;
  const Why a = t.take(3), b = t.put(3, true), c = t.expect(true);
  printf("%d %d %d %d\n", a, b, c, t.locked);
  return !(a == @WANT@ && b == @WANT@ && c == @WANT762@);
}
'''


def Compile(cxx, tmp, name, text, *flags):
    src, exe = os.path.join(tmp, name + ".cpp"), os.path.join(tmp, name + ".exe")
    with open(src, "w", encoding="utf-8") as f:
        f.write(text)
    r = subprocess.run([cxx, "-std=c++17", "-O1", "-Wall", "-Wextra", "-I", Feature, *flags, src, "-o", exe], capture_output=True, text=True)
    return exe, r.returncode, r.stdout + r.stderr


def Part(cxx, tmp, name, text, part):
    exe, rc, log = Compile(cxx, tmp, name, text, '-DPART="%s"' % part)
    if rc or "warning" in log:
        return False, "%s: does not compile cleanly\n%s" % (name, log)
    r = subprocess.run([exe], capture_output=True, text=True)
    return r.returncode == 0, "%s\n%s" % (name, "".join("  %s\n" % s for s in r.stdout.splitlines()))


def Refused(cxx, tmp, name, text, why):
    _, rc, log = Compile(cxx, tmp, name, text, '-DPART="edges"')
    ok = rc != 0 and why in log
    return ok, "%s: %s\n" % (name, "refused by the compiler, as it must be" if ok else "FAIL, not refused with '%s'" % why)


def Lists():
    """The two lists of Configuration.h that the block repeats: only I and U may differ. And one text for each reason."""
    bad, text = 0, Read("Configuration.h")
    for name in ("DEFAULT_AXIS_STEPS_PER_UNIT", "DEFAULT_MAX_FEEDRATE"):
        found = [[v.strip() for v in m.split(",")] for m in re.findall(r"(?m)^ *#define %s +\{([^}]*)\}" % name, text)]
        ok = len(found) == 2 and all(len(v) == 7 for v in found) and all(found[0][i] == found[1][i] for i in range(7) if i not in (3, 6))
        bad += not ok
        print("%s: %s" % (name, "X, Y, Z, B and C agree" if ok else "FAIL %s" % found))
    core, cpp = Read("src", "feature", "x1p_tower_core.h"), Read("src", "feature", "x1p_tower.cpp")
    enum = re.search(r"enum Why : uint8_t \{(.*?)WHY_COUNT", core, re.S)[1]
    whys = re.findall(r"\b[A-Z][A-Z_]+\b", re.sub(r"//.*", "", enum))
    missing = [w for w in whys if not re.search(r"case %s: *return F\(\"" % w, cpp)]
    bad += bool(missing) or len(whys) < 30
    print("%d reasons, %s" % (len(whys), "FAIL, no text for " + ", ".join(missing) if missing else "each with a text"))
    return bad


def Main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cxx", default=os.environ.get("CXX", "g++"))
    cxx = shutil.which(ap.parse_args().cxx)
    if not cxx:
        sys.exit("no host C++ compiler found (g++ or clang++); pass --cxx")
    quoted = [", ".join('"%s"' % s for s in steps if not s.startswith("deck")) for steps in (Take, Put)]

    def Text(**values):
        return Sim.replace("@BLOCK@", With(Block(), RMR_X1P_TAUGHT="true", **values)).replace("@TAKE@", quoted[0]).replace("@PUT@", quoted[1])

    def OffText(want, want762, **values):
        return Off.replace("@BLOCK@", With(Block(), **values)).replace("@WANT@", want).replace("@WANT762@", want762)

    flipped = dict(X1P_A_HOME_CLOSED="true", X1P_FORK_A_CLOSED="true", X1P_FORK_B_CLOSED="true", X1P_BEAM_CUT="true")
    jobs = []
    bad = Lists()
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(4) as pool:
        for part in ("edges", "take", "put", "home"):
            jobs.append(pool.submit(Part, cxx, tmp, part, Text(), part))
        jobs.append(pool.submit(Part, cxx, tmp, "edges, every level the other way round", Text(**flipped), "edges"))
        jobs.append(pool.submit(Part, cxx, tmp, "as committed (not taught)", OffText("NOT_TAUGHT", "DECK_NOT_EMPTY"), ""))
        jobs.append(pool.submit(Part, cxx, tmp, "without a sensor", OffText("NO_SENSOR", "NO_SENSOR", RMR_X1P_TAUGHT="true", RMR_X1P_SENSOR="false"), ""))
        for name, value, why in (("X1P_SLOT_16", 319.2, "240 +- 1"), ("X1P_SLOT_16", 317.0, "240 +- 1"), ("X1P_A_MAX", 330.4, "inside its hard stops"),
                                 ("X1P_A_MIN", 75.5, "inside its hard stops"), ("X1P_U_DEPTH", 134.7, "before its hard stop"),
                                 ("X1P_HANDOVER", 329.5, "under the elevator's upper limit"), ("X1P_LIFT", 16.0, "shorter than the slot pitch"),
                                 ("X1P_U_EDGE_BACK", 5.5, "fork's home edge")):
            jobs.append(pool.submit(Refused, cxx, tmp, "%s %s" % (name, value), Text(**{name: value}), why))
        for job in jobs:
            ok, log = job.result()
            bad += not ok
            print(log, end="")
    print("PASS" if not bad else "FAIL: %d" % bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    Main()
