"""Host test of the X1P storage tower's rules (src/feature/x1p_tower_core.h, issue #638).

Compiles the firmware's own rules with the numbers of the RMR_X1P_TOWER block in Configuration.h and runs
them against a simulated tower: a rack with 16 slots, a fork that carries a set, switches, a light beam, a
head. The simulation knows where everything really is, and complains when the rules move the fork into
something, move two axes at once, or move at all with the head down or the motors dead.

- take and put must be exactly the steps written down below, with the tests of the deck, for all 16 slots.
- Every input stuck at either level, the light dead, each motor stalled or slipping once, a Stop, power
  losses, the head coming down, and the set falling off the fork, each starting at every single step of
  take, put and the homes, and something that comes to lie on the deck at every step of the fork's way in.
  Then the tower must be locked, for the right reason and with its motors at rest, or the end must be what
  the command promised. What no sensor can see is counted and named.
- Lost steps: a fork and an elevator that lose some way at every single step, a slow loop that must not be
  taken for lost steps, two crossed wires, a set for a slot that the last take did not empty,
  and a take while a set is still out.
- The edges of every rule, the head rule against a second opinion, and numbers that must not compile.
- All expectations come from the numbers in Configuration.h, so the test also holds after the teaching.
  It runs a second time with other numbers.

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
Take = ["deck empty", "A in", "U depth", "deck empty", "A up", "U 0", "deck set", "A handover", "deck set"]
Put = ["deck set", "A up", "deck set", "U depth", "deck empty", "A in", "U 0", "deck empty", "A park", "A check", "A park"]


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
             LIGHT_DEAD, FLICKER_A_HOME, FLICKER_FORK_A, STALL_A, STALL_U, SLIP_A, SLIP_U, STOP_NOW, POWER_CUT, POWER_BLINK, POWER_SLOW,
             POWER_FLICK, MOVE_ENDS, HEAD_FALLS, SET_FALLS, ON_DECK, FAULTS };
static const char *FaultName[] = { "none", "home switch reads HIGH", "switch A reads HIGH", "switch B reads HIGH", "receiver reads HIGH",
  "home switch reads LOW", "switch A reads LOW", "switch B reads LOW", "receiver reads LOW", "light dead", "home switch flickers", "switch A flickers",
  "elevator stalls", "fork stalls", "elevator slips", "fork slips", "Stop", "power cut", "power blinks", "power cut, counted later",
  "power flicker, only counted", "the move ends early",
  "the head comes down", "the set falls off the fork", "something lies on the deck" };
// An input that reads "there" or "not there" from now on, whatever the levels are
static constexpr bool ClosedLevel(const Input in) { return in == IN_A_HOME ? X1P_A_HOME_CLOSED : in == IN_FORK_A ? X1P_FORK_A_CLOSED : in == IN_FORK_B ? X1P_FORK_B_CLOSED : X1P_BEAM_CUT; }
static constexpr Fault Reads(const Input in, const bool there) { return Fault((ClosedLevel(in) == there ? HIGH_A_HOME : LOW_A_HOME) + int(in)); }

// The numbers of Configuration.h, by short names
static const float Home = X1P_A_HOME, Slot1 = X1P_SLOT_1, Slot16 = X1P_SLOT_16, Lift = X1P_LIFT, Handover = X1P_HANDOVER, Park = X1P_A_PARK,
                   Depth = X1P_U_DEPTH, Back = X1P_U_EDGE_BACK, AtB = X1P_U_B_CLOSES, AtA = X1P_U_A_CLOSES, CloseTol = X1P_U_CLOSE_TOL,
                   HeadX = X1P_HEAD_X, HeadUp = X1P_HEAD_UP_Z, WinX = X1P_WINDOW_X, WinY = X1P_WINDOW_Y, WinTol = X1P_WINDOW_TOL,
                   CheckTol = X1P_A_CHECK_TOL;
// The beam, by the drawing. A set on the fork cuts it fully up to 2.5 from home, one that lies flat on the deck up to 11, and from 20 on
// hardly or not at all. The fork itself cuts it between 10 and 70
static const float SetSeen = 2.5f, LieSeen = 11, BeamFree = 70, DeckEnd = 100,     // up to there a set can come to lie on the deck
                   Nowhere = -99;
static float Height(const int n) { return Slot1 + (Slot16 - Slot1) / 15 * (n - 1); }     // the test's own line through the two taught slots

struct Machine {
  // What is true
  float h = 200, f = 0;             // the fork's underside over the bench; the fork's way into rack B
  bool aHome = false;               // the home switch, with its own hysteresis
  bool slot[17] = {}, onFork = false, light = false, crash = false;
  float lies = Nowhere;             // so far from home a set, or something else, lies on the deck. The fork that comes home hits it
  float headZ = 0, headNext = -1; bool zHomed = true;   // headNext: a gantry move that is still queued
  // What the firmware believes
  float count[2] = { 0, 0 };
  bool flag[2] = {}, power = true, stop = false, loss = false, scale = true;
  bool stopWaits = false;           // the M410 is seen, its line has not come up yet: this outlives forget()
  // The move under way
  int axis = -1; float target = 0, feed = 0;
  // The fault, and from which event on
  Fault fault = NONE; long at = -1, events = 0;
  bool active() const { return fault != NONE && events >= at; }
  std::vector<std::string> log; long moves = 0; std::string crashWhy;
  float slip[2] = { 0, 0 }, slipBy = 2;   // way that the motor still turns without its axis. It ends with the move
  float slipFrom = -1;              // or: it slips once when it gets here
  float slipAt = 0; bool slipIn = false;  // the fork's place and direction when it began to slip
  // The fork's switches. A lever opens 0.5 later than it closes, so what a switch reads depends on the way it came
  int swA = -1, swB = -1;           // 1 closed, 0 open, -1 not known yet
  float shiftA = 0, shiftB = 0;     // where A closes on the way home and B on the way in, beside the numbers
  float bAfter = 1;                 // behind home B opens this much after A
  bool crossed = false;             // the wires of A and B touch: either switch closes both
  float bounce = 0;                 // in the home A closes once more for 0.02, so far behind its edge
  // The loop: way per look at the switches (0: big steps far from an end), and way while a pin is read
  float loop = 0, creep = 0;
  float slowStep = 0.05f;           // the same at home speed: 0.02 is 20 ms
  uint32_t litFor = 0;              // ms since the light was switched. The receiver answers after 2

  void Crash(const char *why) { if (!crash) { crash = true; crashWhy = why; } }
  void Tick() {
    events++;
    if (events == at) {
      if (fault == STOP_NOW) { stop = stopWaits = true; axis = -1; }
      if (fault == POWER_CUT || fault == POWER_BLINK) { loss = true; axis = -1; flag[0] = flag[1] = false; zHomed = false; power = false; }
      if (fault == POWER_FLICK) { loss = true; axis = -1; flag[0] = flag[1] = false; zHomed = false; }  // back before the next look: only the counter knows
      if (fault == MOVE_ENDS) axis = -1;            // short of its target, and nobody says why
      if (fault == POWER_SLOW) power = false;       // the motors are dead at once, Marlin's task looks 20 times a second
      if (fault == HEAD_FALLS) headZ = HeadUp + 0.1f;
      if (fault == SET_FALLS && onFork) { onFork = false; if (axis == 1 && f < DeckEnd) lies = f; }  // onto the deck, or out of sight
      if (fault == ON_DECK && axis == 1 && target > DeckEnd && f < DeckEnd) { lies = f; onFork = false; }   // only on the way into the rack
      if (fault == SLIP_A) slip[0] = slipBy;
      if (fault == SLIP_U) slip[1] = slipBy;
    }
    if (fault == POWER_BLINK && events == at + 3) power = true;
    if (fault == POWER_SLOW && events == at + 8) { loss = true; axis = -1; flag[0] = flag[1] = false; zHomed = false; }
  }
  int SlotNear() const { for (int n = 1; n <= 16; n++) if (h > Height(n) - 0.2f && h < Height(n) + Lift + 0.2f) return n; return 0; }
  void Physics(const int moved, const float before) {
    if (h <= Home) aHome = true;
    if (h > Home + 0.6f) aHome = false;
    if (h < float(X1P_A_STOP_LOW)) h = X1P_A_STOP_LOW;
    if (h > float(X1P_A_STOP_HIGH)) h = X1P_A_STOP_HIGH;
    if (f > float(X1P_U_STOP)) f = X1P_U_STOP;
    const bool inRack = f > 4.0f;                   // "fully in" is what switch B calls so: up to 3.9 short
    const int n = SlotNear();
    const float rel = n ? h - Height(n) : 0;
    if (moved == 1 && lies > Nowhere && before > lies && f <= lies) Crash("the fork comes home into what lies on the deck");
    if (moved == 1 && inRack && !teachRun) {
      if (!n) Crash("the fork moves in the rack beside a slot");
      else if (onFork && slot[n]) Crash("the fork pushes a set into a set");
      else if (onFork && fabsf(rel - Lift) > 0.3f) Crash("the fork drags a set through the rack");
      else if (!onFork && slot[n] && fabsf(rel) > 0.3f) Crash("the fork runs into a set");
    }
    if (moved == 0 && inRack) {
      if (!n) Crash("the elevator moves with the fork in the rack");
      else if (f < Depth - 4) Crash("the elevator moves with the fork half in");
      else if (rel > 2 && slot[n] && !onFork) { slot[n] = false; onFork = true; }
      else if (rel < 2 && onFork) { onFork = false; if (slot[n]) Crash("two sets in one slot"); slot[n] = true; }
    }
  }
  bool teachRun = false;

  // The interface of x1p_tower_core.h
  // Each fork switch also closes for a stretch in the middle, never both. The places are those of the drawing
  static void Cam(int &sw, const float at, const float (&zone)[3][4]) {   // open below, closed from, closed to, open beyond
    bool in = false, near_ = false;
    for (const auto &z : zone) { in |= at >= z[1] && at <= z[2]; near_ |= at >= z[0] && at <= z[3]; }
    if (in) sw = 1; else if (!near_) sw = 0; else if (sw < 0) sw = 1;
  }
  void Cams() {
    const float a = AtA + shiftA, b = AtB + shiftB, no = 1e6f;
    const float za[3][4] = { { -Back, 0.5f - Back, a, a + 0.5f }, { 27.6f, 28.1f, 32.9f, 33.4f }, { no, no, no, no } },
                zb[3][4] = { { -Back - bAfter, 0.5f - Back - bAfter, AtA, AtA + 0.5f }, { AtB - 30, AtB - 29.5f, AtB - 26.4f, AtB - 25.9f }, { b - 0.4f, b, no, no } };
    Cam(swA, f, za); Cam(swB, f, zb);
  }
  bool forkA() { Cams(); return swA == 1; }
  bool forkB() { Cams(); return swB == 1; }
  bool truth(const Input in) {
    Tick();
    if (active()) {
      if (fault == HIGH_A_HOME + int(in)) return true;
      if (fault == LOW_A_HOME + int(in)) return false;
    }
    switch (in) {
      case IN_A_HOME: return aHome == ClosedLevel(in);
      case IN_FORK_A: { const bool a = forkA() || (bounce > 0 && f < -Back - bounce && f > -Back - bounce - 0.02f), b = forkB(); return (a || (crossed && b)) == ClosedLevel(in); }
      case IN_FORK_B: { const bool a = forkA(), b = forkB(); return (b || (crossed && a)) == ClosedLevel(in); }
      default: return (inBeam() || !lit() || (active() && fault == LIGHT_DEAD)) == ClosedLevel(in);
    }
  }
  // On the way the fork itself cuts the beam: a reading there means nothing. Fully in, the beam is free, with a set on the fork too
  bool inBeam() const { return (lies > Nowhere && lies < LieSeen) || (f < SetSeen ? onFork : f < BeamFree); }
  bool lit() const { return litFor >= 2 ? light : !light; }
  // The same input, wrong for 3 events only
  bool flicker(const Input in) const { return events >= at && events < at + 3 && ((fault == FLICKER_A_HOME && in == IN_A_HOME) || (fault == FLICKER_FORK_A && in == IN_FORK_A)); }
  bool level(const Input in) {
    if (axis == 1 && creep > 0) Go(creep);
    const bool v = truth(in), out = flicker(in) ? !v : v;
    if (axis == 1 && creep > 0) Go(creep);
    if (in == IN_DECK && light) log.push_back(out == ClosedLevel(in) ? "deck set" : "deck empty");
    return out;
  }
  void emitter(const bool on) { Tick(); if (on != light) litFor = 0; light = on; }
  void wait(const uint16_t ms) { Tick(); litFor += ms; }
  void settle() { Tick(); if (headNext >= 0) { headZ = headNext; headNext = -1; } }
  bool start(const Axis ax, const float to, const float fd) {
    Tick();
    if (axis >= 0) Crash("a second move while one runs");
    if ((headZ > HeadUp && !(fault == HEAD_FALLS && events == at)) || headNext >= 0) Crash("a tower move with the head down");
    if (!scale) Crash("a tower move with the wrong steps per mm");
    // The power may go in the few readings between the last look at it and this. Then the next look stops the move.
    if (!power && events > at + 7) Crash("a move without motor power");
    if (stop || loss) return false;                  // the planner refuses for a second
    axis = ax; target = to; feed = fd; slip[ax] = 0;
    char s[60]; snprintf(s, sizeof s, "%c %.2f @%.1f", ax ? 'U' : 'A', to, fd); log.push_back(s); moves++;
    return true;
  }
  bool moving() {
    Tick();
    if (axis < 0) return false;
    const float c = count[axis], left = fabsf(target - c), done = fabsf(c - from());
    const float step = axis && loop > 0 ? loop : feed <= 2 && !(feed == float(X1P_A_LIFT_FEED) && f > 40) ? (left > 20 ? 5.0f : slowStep) : (left > 4 && done > 4 ? 3.0f : 0.5f);
    // A long way down to the home switch goes in big steps here: it must not jump over the edge.
    if (axis == 0 && feed == float(X1P_A_HOME_FEED) && target < c && step > 1 && h - step < Home + 1) slow = true;
    Go(slow && step > slowStep ? slowStep : step);
    if (fabsf(target - count[axis]) < 1e-4f) { axis = -1; slow = false; return false; }
    return true;
  }
  // The axis moves on by so much, or to its target
  void Go(const float most) {
    float &c = count[axis], &real = axis ? f : h;
    const float left = fabsf(target - c), d = (target > c ? 1 : -1) * (left < most ? left : most);
    const float before = real;
    float way = active() && fault == (axis ? STALL_U : STALL_A) ? 0 : d;
    if (axis && slipFrom >= 0 && f >= slipFrom) { slip[1] = slipBy; slipFrom = -1; }
    if (slip[axis] > 0 && way) {
      if (slip[axis] == slipBy && axis) { slipAt = f; slipIn = d > 0; }
      const float s = fabsf(way) < slip[axis] ? fabsf(way) : slip[axis]; slip[axis] -= s; way -= way > 0 ? s : -s;
    }
    c = left < most ? target : c + d;
    // In small steps past the fork's switches: they must not miss a stretch
    if (axis) for (float gone = 0; fabsf(way) - gone > 0.2f; gone += 0.2f) { f = before + (way > 0 ? gone : -gone); Cams(); }
    real = before + way;
    if (axis) Cams();
    Physics(axis, before);
  }
  bool slow = false;
  float from() const { return start_; }
  float start_ = 0;
  void halt() { axis = -1; slow = false; for (int i = 0; i < 5; i++) Tick(); }   // about a second
  float pos(const Axis ax) { return count[ax]; }
  void place(const Axis ax, const float at_) { Tick(); if (axis >= 0) Crash("the count is set in a move"); count[ax] = at_; start_ = at_; }
  bool headUp() { return zHomed && headZ <= HeadUp + 0.01f; }
  bool scaled() { return scale; }
  bool powered() { return power; }
  bool trusted(const Axis ax) { return flag[ax]; }
  void setHomed(const Axis ax) { flag[ax] = true; }
  void unhome() { flag[0] = flag[1] = false; }
  bool stopSeen() { return stop || stopWaits; }
  bool lossSeen() { return loss; }
  void forget() { stop = loss = false; }
};

typedef Tower<Machine> T;

static void Clear(T &t) { t.hw.log.clear(); t.hw.moves = t.hw.events = 0; }

static T Fresh() {                                  // a homed tower, sets in all slots but 5
  T t = T();
  for (int n = 1; n <= 16; n++) t.hw.slot[n] = n != 5;
  t.hw.f = 0.7f; t.hw.count[1] = 55; t.hw.count[0] = -3;
  const Why w = t.home(true, true);
  if (w != FINE || t.hw.crash) { printf("  FAIL  the first home: %d %s\n", w, t.hw.crashWhy.c_str()); bad++; }
  Clear(t);
  return t;
}
static T AfterTake(const int n) { T t = Fresh(); t.take(n); Clear(t); return t; }
static T AfterPick(const int n) {                    // the head took the set, M762 E1, gave it back, M762 E0
  T t = AfterTake(n);
  t.hw.onFork = false; Expect(t.expect(true) == FINE, "E1 after a pick");
  t.hw.onFork = true;  Expect(t.expect(false) == FINE, "E0 after a put-back");
  Clear(t);
  return t;
}
static std::string S(const char *f, double a=0, double b=0, double c=0) { char s[200]; snprintf(s, sizeof s, f, a, b, c); return s; }

// The locked state: nothing moves, no G0/G1, only G28 U A helps
static void ExpectLocked(T &t, const std::string &what) {
  t.refresh();
  Expect(t.locked >= FirstFault, what + ": not locked");
  Expect(!t.homedA && !t.homedU && !t.hw.flag[0] && !t.hw.flag[1] && !t.teach && !t.pickSeen && !t.out && !t.ready(), what + ": homed in the lock");
  const long moves = t.hw.moves;
  t.hw.power = true; t.hw.zHomed = true; t.hw.headZ = 0;
  Expect(t.take(2) == LOCKED && t.put(2, true) == LOCKED && t.expect(true) == LOCKED && t.expect(false) == LOCKED
         && t.setTeach(true) == LOCKED && t.jog(ELEVATOR, Home + 20, 1) == LOCKED && t.jog(FORK, 1, 1) == LOCKED
         && t.home(true, false) == NAME_BOTH && t.home(false, true) == NAME_BOTH, what + ": something runs in the lock");
  Expect(t.locked && t.hw.moves == moves, what + ": something moved in the lock");
}
// A person repairs the fault, pushes the fork home, takes the set off, and sends G28 U A
static void Recover(T &t, const std::string &what) {
  t.hw.fault = NONE; t.hw.crossed = t.hw.onFork = false; t.hw.lies = Nowhere; t.hw.f = 0.3f; t.hw.slip[0] = t.hw.slip[1] = 0;
  t.hw.power = t.hw.zHomed = true; t.hw.headZ = 0;
  t.hw.crash = false; Expect(t.home(true, true) == FINE && !t.locked && t.homed() && !t.hw.crash, what + ": G28 U A does not free it");
}

enum Job { TAKE, PUT, HOME, HOME_U, HOME_A };
static Why Do(T &t, const Job job, const int n) {
  const Why w = job == TAKE ? t.take(n) : job == PUT ? t.put(n, false) : t.home(job != HOME_A, job != HOME_U);
  // Now the line of an M410 that came meanwhile comes up: Marlin stops once more
  if (t.hw.stopWaits) { t.hw.stopWaits = false; t.hw.stop = true; }
  return w;
}

static void Sweep(const Job job, const int n) {
  const char *jobs[] = { "take", "put", "home U A", "home U", "home A" };
  T base = job == PUT ? AfterPick(n) : Fresh();
  if (job >= HOME && n) { base.jog(ELEVATOR, Home + 23.4f, 10); Clear(base); }     // from higher up
  long total; { T t = base; Expect(Do(t, job, n) == FINE && !t.hw.crash, "the plain run " + t.hw.crashWhy); total = t.hw.events; }
  long locked = 0, harmless = 0, wrongHeight = 0, collided = 0, lost = 0, inTime = 0, tooFar = 0, slid = 0;
  for (int k = HIGH_A_HOME; k < FAULTS; k++) for (long at = 1; at <= total; at++) {
    T t = base; t.hw.fault = Fault(k); t.hw.at = at;
    const Why w = Do(t, job, n);
    const std::string what = S("", 0) + jobs[job] + S(" %.0f, event %.0f of %.0f: ", n, at, total) + FaultName[k];
    const bool power = k == POWER_CUT || k == POWER_BLINK || k == POWER_SLOW || k == POWER_FLICK, elevator = k == STALL_A || k == SLIP_A;
    Expect(t.hw.axis < 0, what + ": the answer comes while an axis still moves");
    t.refresh();
    if (k == STOP_NOW) Expect(t.locked == STOP, what + S(": the lock says %.0f and not a Stop", t.locked));
    if (power && (t.locked || k != POWER_SLOW)) Expect(t.locked == POWER_LOST, what + S(": the lock says %.0f and not the power", t.locked));
    // An elevator that lost steps far from its home switch: nothing sees it, and the fork can hit the rack.
    // At the end of a put its home switch tells.
    if (t.hw.crash && elevator && job < HOME) { collided++; if (job == PUT) Expect(t.locked >= FirstFault, what + ": a collision and no lock"); continue; }
    // What lies on the deck in the beam is found before the elevator moves. Farther in nothing sees it
    if (job == TAKE && k == SET_FALLS && t.hw.lies > Nowhere) {      // on the way home with it: near its place it still cuts the beam
      if (t.hw.lies < LieSeen) { slid++; Expect(w == FINE && !t.locked, what + S(": answer %.0f", w)); continue; }
      Expect(w == NO_SET && t.locked == w, what + S(": answer %.0f", w));
    }
    else if (t.hw.lies > Nowhere) {
      if (t.hw.lies >= LieSeen) { tooFar++; Expect(t.hw.crash, what + ": the fork came home past it"); continue; }
      inTime++; Expect(w == LEFT_ON_DECK && t.locked == w && fabsf(t.hw.h - Height(n) - (job == PUT ? Lift : 0)) < 0.01f && t.hw.f > Depth - 0.1f, what + S(": answer %.0f, the elevator at %.2f", w, t.hw.h));
    }
    Expect(!t.hw.crash, what + ": " + t.hw.crashWhy);
    if (t.locked) {
      Expect(w >= FirstFault || w == FINE || w == LOCKED || w == NAME_BOTH || w == DECK_FULL || w == PUSH_FORK || w == FORK_FIRST || w == HEAD_LOW || w == NO_POWER, what + S(": odd answer %.0f", w));
      locked++; ExpectLocked(t, what); Recover(t, what); continue;
    }
    if (w != FINE) {                                 // refused: then nothing moved
      Expect(w < FirstFault && t.hw.moves == 0, what + S(": answer %.0f without a lock", w)); harmless++; continue;
    }
    // It said it worked. Then it did, or it is one of the things that nothing can see.
    // Steps that the fork loses after switch A has closed stay unseen: both switches are closed there already.
    const bool fork = t.hw.forkA() && t.hw.forkB() && fabsf(t.hw.f) < (k == STALL_U || k == SLIP_U ? AtA + 0.1f : 0.21f);
    const bool set = job == TAKE ? t.hw.onFork && !t.hw.slot[n] : job == PUT ? !t.hw.onFork && t.hw.slot[n] : !t.hw.onFork;
    const float end = job == TAKE ? Handover : job == PUT ? Park : Home, tol = job >= HOME ? float(X1P_A_EDGE_TOL) + 0.06f : 0.1f;
    const bool height = job == HOME_U || fabsf(t.hw.h - end) < tol, flags = job == HOME_U ? t.homedU : t.homed();
    if (fork && set && height && flags) { harmless++; continue; }
    // In a put only the last way up from the home switch is left for it.
    if (elevator && fork && set && (job == TAKE || (job == PUT && fabsf(t.hw.h - end) < Park - Home + CheckTol))) { wrongHeight++; continue; }
    if (k == SET_FALLS && job == PUT && fork && height && !t.hw.onFork) { lost++; continue; }
    Expect(false, what + S(": it says it worked, and it did not: fork at %.2f, elevator at %.2f", t.hw.f, t.hw.h));
  }
  printf("%s %d: %ld steps, %d faults at each: %ld locked, %ld harmless\n", jobs[job], n, total, FAULTS - 1, locked, harmless);
  Expect((job == TAKE) == (slid > 0) && (job >= HOME ? !inTime && !tooFar : inTime > 0 && tooFar > 0), "things on the deck, in the beam and beside it");
  if (inTime) printf("  something on the deck while the fork goes in: %ld times found before the elevator moved, %ld times too far in for the beam\n", inTime, tooFar);
  if (slid) printf("  the set slid off just before home and still cuts the beam: %ld times\n", slid);
  if (wrongHeight + collided + lost)
    printf("  what nothing can see: lost steps of the elevator, %ld ended at a wrong height and %ld in a collision; %ld times the set fell off in the rack\n", wrongHeight, collided, lost);
}

static void Order(const Job job, const char *want[], const int count) {
  for (int n = 1; n <= 16; n++) {
    T t = job == PUT ? AfterPick(n == 5 ? 4 : n) : Fresh();
    if (job == PUT && n == 5) { t.hw.slot[4] = true; t.out = 5; }    // the set of 4 goes into the empty 5
    if (job == TAKE && n == 5) t.hw.slot[5] = true;
    std::string w, got;
    const auto move = [](const char axis, const float to, const float feed) { return std::string(1, axis) + S(" %.2f @%.1f|", to, feed); };
    for (int i = 0; i < count; i++) {
      const std::string m = want[i];
      if (m == "A in") w += move('A', Height(n), job == TAKE ? X1P_A_FEED : X1P_A_LIFT_FEED);
      else if (m == "A up") w += move('A', Height(n) + Lift, job == TAKE ? X1P_A_LIFT_FEED : X1P_A_FEED);
      else if (m == "A handover") w += move('A', Handover, X1P_A_FEED);
      else if (m == "A park") w += move('A', Park, X1P_A_FEED);
      else if (m == "A check") w += move('A', Home - CheckTol, X1P_A_HOME_FEED);
      else if (m == "U 0") w += move('U', 0, X1P_U_FEED);
      else if (m == "U depth") w += move('U', Depth, X1P_U_FEED);
      else w += m + "|";
    }
    const Why a = Do(t, job, n);
    for (const std::string &m : t.hw.log) got += m + "|";
    Expect(a == FINE && got == w, S("the order, slot %.0f, answer %.0f: ", n, a) + "\n        want " + w + "\n        got  " + got);
    Expect(!t.hw.crash, t.hw.crashWhy);
  }
}

// The head rule's second opinion: walk the line and look at every point
static Why Walked(const float *a, const float *b, const bool xHomed, const bool zHomed, const bool wayOut, const bool onlyZ, const bool ready) {
  const bool down = b[2] > a[2] + 0.001f, same = a[0] == b[0] && a[1] == b[1];
  if (down && (!xHomed || !zHomed)) return DOWN_UNHOMED;
  if (b[0] > a[0] && !zHomed && (!wayOut || b[0] > HeadX + 0.01f)) return RIGHT_UNHOMED;
  if (same && !down && onlyZ) return FINE;
  bool enters = false;
  for (int i = 0; i <= 2000 && !enters; i++) {
    const double t = i / 2000.0, x = a[0] + t * (double(b[0]) - a[0]), z = a[2] + t * (double(b[2]) - a[2]);
    enters = x > HeadX + 0.0101 && z > HeadUp + 0.0101;
  }
  if (!enters) return FINE;
  const auto in = [](const float *p) { return fabs(p[0] - WinX) <= WinTol + 0.0101 && fabs(p[1] - WinY) <= WinTol + 0.0101; };
  if (!in(a) || !in(b)) return OVER_TOWER;
  if (!same || !onlyZ) return ONLY_Z;
  return ready ? FINE : NOT_READY;
}

static void HeadRule() {
  const float Xs[] = { 0, HeadX - 41, HeadX - 0.1f, HeadX, HeadX + 0.2f, HeadX + 79, WinX - WinTol - 0.2f, WinX - WinTol, WinX, WinX + WinTol, WinX + WinTol + 0.2f, 600, 770 },
              Ys[] = { 0, 60, WinY - WinTol - 0.2f, WinY - WinTol, WinY, WinY + WinTol, WinY + WinTol + 0.2f, 200 }, Zs[] = { 0, HeadUp, HeadUp + 0.1f, 40, 150 };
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
  const float X = HeadX + 79, over[3] = { X, WinY, 0 }, low[3] = { X, WinY, HeadUp + 5 }, win[3] = { WinX, WinY, 0 }, dn[3] = { WinX, WinY, 60 }, side[3] = { WinX - WinTol / 2, WinY, 60 }, left[3] = { 100, WinY, 60 };
  const auto rule = [](const float *a, const float *b, bool homed, bool onlyZ, bool ready_) { return headRule(a, b, homed, homed, false, onlyZ, ready_); };
  Expect(rule(over, low, 1, 1, 1) == OVER_TOWER, "down over the tower");
  Expect(rule(low, over, 1, 1, 0) == FINE, "up over the tower");
  Expect(rule(win, dn, 1, 1, 1) == FINE, "down at the handover");
  Expect(rule(win, dn, 1, 1, 0) == NOT_READY, "down at the handover with the tower elsewhere");
  Expect(rule(win, dn, 0, 1, 1) == DOWN_UNHOMED, "down before the home");
  Expect(rule(dn, side, 1, 1, 1) == ONLY_Z, "sideways in the window");
  const float slant[3] = { WinX + 0.05f, WinY, 60 }, slantY[3] = { WinX, WinY + 0.05f, 60 };
  Expect(rule(win, slant, 1, 1, 1) == ONLY_Z && rule(win, slantY, 1, 1, 1) == ONLY_Z, "a little sideways on the way down");
  Expect(rule(dn, dn, 1, 0, 1) == ONLY_Z, "the syringe while the head is down in the window");
  Expect(rule(dn, win, 1, 0, 1) == ONLY_Z, "up together with another axis");
  Expect(rule(left, dn, 1, 1, 1) == OVER_TOWER, "in from the left with the head down");
  for (int i = 0; i < 4; i++) for (float d : { 0.0f, 0.08f }) { const float e = (WinTol + d) * (i & 1 ? 1 : -1), x = WinX + (i < 2 ? e : 0), y = WinY + (i < 2 ? 0 : e), p[3] = { x, y, 0 }, q[3] = { x, y, 60 };
    Expect(rule(p, q, 1, 1, 1) == (d ? OVER_TOWER : FINE), S("down %.2f beside the handover, side %.0f", WinTol + d, i)); }
  // Before Z is homed: X to the left, Y and straight up only; to the right only as the way out, up to X 341
  const float x0[3] = { 0, 60, 0 }, x9[3] = { HeadX - 0.1f, 60, 0 }, xb[3] = { HeadX + 0.2f, 60, 0 }, yb[3] = { 0, 0, 0 }, z4[3] = { 0, 60, HeadUp - 0.1f };
  Expect(headRule(x0, x9, 1, 0, 0, 0, 0) == RIGHT_UNHOMED && headRule(x0, x9, 1, 0, 1, 0, 0) == FINE && headRule(x0, xb, 1, 0, 1, 0, 0) == RIGHT_UNHOMED, "X right before Z is homed");
  Expect(headRule(x9, x0, 0, 0, 0, 0, 0) == FINE && headRule(x0, yb, 0, 0, 0, 0, 0) == FINE && headRule(z4, x0, 0, 0, 0, 1, 0) == FINE && headRule(x0, x9, 0, 1, 0, 0, 0) == FINE, "what stays free");
  Expect(headRule(x0, z4, 0, 1, 0, 1, 0) == DOWN_UNHOMED && headRule(x0, z4, 1, 0, 1, 1, 0) == DOWN_UNHOMED, "down before X and Z are homed, a little too");
  printf("head rule: %ld lines, %ld refused, %ld refused that the walk's steps missed\n", n, refused, near_);
}

// t moves ax to target while the fault is there. It must say why, lock, and stop within way.
static void Caught(T t, const Fault fault, const long at, const Axis ax, const float target, const Why why, const float way, const std::string &what) {
  t.hw.fault = fault; t.hw.at = t.hw.events + at;
  const float from = t.hw.count[ax];
  const Why w = t.jog(ax, target, ax ? X1P_U_FEED : X1P_A_FEED);
  Expect(w == why && t.locked == why && t.hw.axis < 0, what + S(": answer %.0f, want %.0f", w, why));
  Expect(fabsf(t.hw.count[ax] - from) <= way, what + S(": it stops only after %.2f", fabsf(t.hw.count[ax] - from)));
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
    // The same at the chuck: the head's way back, up and out is free, and no lock is in it
    const float chuck[3] = { 117, 60, 90 }, back[3] = { 117, 0, 90 }, up[3] = { 117, 0, 0 };
    Expect(t.gantry(chuck, back, true, true, false, false) == FINE && t.gantry(back, up, true, true, false, true) == FINE, "the way out from the chuck after a Stop");
    Expect(t.expect(true) == HEAD_LOW && t.expect(false) == HEAD_LOW && t.setTeach(true) == HEAD_LOW && !t.locked && t.homed(), "M762 E1, E0, T1 with the head down");
    // Teach mode and a fork that is out: a Stop locks then, so the head must not be low, wherever it is
    t.hw.headZ = 0; t.hw.onFork = false; Expect(t.gantry(up, back, true, true, false, true) == FINE, "down at the chuck");
    Expect(t.setTeach(true) == FINE && t.gantry(up, back, true, true, false, true) == DOWN_IN_TEACH && t.gantry(up, chuck, true, true, false, false) == DOWN_IN_TEACH
           && t.gantry(back, up, true, true, false, true) == FINE, "down at the chuck in teach mode");
    t.hw.stop = true; t.refresh(); Expect(t.locked == STOP, "a Stop in teach mode"); ExpectLocked(t, "after a Stop in teach mode");
    // In the lock no gantry line runs, but for the way out after a power loss, left of the tower
    const float x0[3] = { 10, 0, 90 }, x1[3] = { 60, 0, 90 }, at[3] = { WinX, WinY, 60 }, far[3] = { HeadX + 1, 0, 90 };
    Expect(t.gantry(x1, x0, true, true, false, false) == LOCKED && t.gantry(back, up, true, true, false, true) == LOCKED, "the gantry in the lock");
    t.hw.loss = true; t.refresh(); Expect(t.locked == POWER_LOST, "a power loss in a lock names the power loss");
    Expect(t.gantry(x0, x1, false, false, true, false) == FINE && t.gantry(x0, far, false, false, true, false) == LOCKED
           && t.gantry(at, x1, false, false, true, false) == LOCKED && t.gantry(x0, x1, false, false, false, false) == LOCKED, "the way out after a power loss");
    Recover(t, "after a power loss in a lock"); }
  // The fork's home: where it may start, and what the edge says
  const float back = X1P_U_EDGE_BACK, edgeMax = X1P_U_EDGE_MAX;
  for (float f0 : { 0.1f - back, -back / 2, 0.0f, 1.5f, 2.1f }) { T t = T(); t.hw.f = f0;
    const Why w = t.home(true, false); Expect(w == FINE && fabsf(t.hw.f) < 0.11f, S("the fork's home from %.1f ends at %.3f", f0, t.hw.f)); }
  for (float f0 : { -back - 0.5f, AtA + 0.7f, 20.0f, 30.0f, Depth - 31, Depth }) { T t = T(); t.hw.f = f0;       // 20: both switches open
    Expect(t.home(true, true) == PUSH_FORK && t.hw.moves == 0 && !t.locked, S("the fork's home from %.1f", f0)); }
  // Switch A stays closed: B opens first, 1 later. The fork does not move at all: A is still closed at the end
  { T t = T(); t.hw.f = 0.5f; t.hw.fault = Reads(IN_FORK_A, true); t.hw.at = 0; const Why w = t.home(true, true);
    Expect(w == FORK_B_FIRST && t.locked && t.hw.moves == 1 && fabsf(t.hw.f + back + 1) < 0.2f, S("switch A stuck: answer %.0f, the fork stops at %.2f", w, t.hw.f)); }
  { T t = T(); t.hw.f = 0.5f; t.hw.fault = Reads(IN_FORK_B, false); t.hw.at = 20; const Why w = t.home(true, true);
    Expect(w == FORK_B_FIRST && t.locked && t.hw.moves == 1 && t.hw.f > 0.1f - back, S("switch B opens first: answer %.0f, the fork stops at %.2f", w, t.hw.f)); }
  { T t = T(); t.hw.f = 0.5f; t.hw.fault = STALL_U; t.hw.at = 0; const Why w = t.home(true, true);
    Expect(w == FORK_NO_EDGE && t.locked && t.hw.moves == 1 && fabsf(t.hw.count[1] + edgeMax) < 0.11f, S("switch A never opens: answer %.0f, the count stops at %.2f", w, t.hw.count[1])); }
  // The elevator's home: high up, on the switch, at the lower stop
  for (float h0 : { float(X1P_A_STOP_HIGH), 200.0f, Home + 1.4f, Home + 0.2f, Home, float(X1P_A_STOP_LOW) }) { T t = T(); t.hw.h = h0; t.hw.aHome = h0 < Home + 0.5f;
    const Why w = t.home(true, true); Expect(w == FINE && fabsf(t.hw.h - Home) < 0.11f && t.hw.count[0] == Home, S("the elevator's home from %.1f ends at %.3f", h0, t.hw.h)); }
  // Every search has its end
  { T t = T(); t.hw.h = 200; Expect(t.home(true, true) == FINE && t.hw.moves == 5, S("a home has %.0f moves", t.hw.moves));
    const float want[4] = { -edgeMax - float(X1P_U_B_AFTER_MAX), 0, float(X1P_A_STOP_LOW) - float(X1P_A_STOP_HIGH), X1P_A_RELEASE_MAX }, feed[4] = { X1P_U_HOME_FEED, X1P_U_HOME_FEED, X1P_A_HOME_FEED, X1P_A_HOME_FEED };
    std::vector<std::string> m; for (const std::string &s : t.hw.log) if (s[0] != 'd') m.push_back(s);
    for (int i = 0; i < 4 && m.size() == 5; i++) Expect(m[i] == std::string(i < 2 ? "U" : "A") + S(" %.2f @%.1f", want[i], feed[i]), "a home's move is " + m[i]);
    Expect(m.size() == 5 && atof(m[4].c_str() + 2) < 0 && atof(m[4].c_str() + 2) > -float(X1P_A_RELEASE_MAX) - float(X1P_A_EDGE_TOL) - 0.01, "the last move of a home"); }
  // Rule 2: head, power, steps. A gantry move that is still queued counts too
  { T t = Fresh(); t.hw.headZ = HeadUp; Expect(t.take(1) == FINE, "the head at its limit is up"); }
  { T t = Fresh(); t.hw.headZ = HeadUp + 0.1f;
    Expect(t.take(1) == HEAD_LOW && t.jog(ELEVATOR, Home + 5, 1) == HEAD_LOW && t.home(true, true) == HEAD_LOW && !t.locked && t.homed(), "the head 0.1 lower is not"); }
  for (int i = 0; i < 6; i++) { T t = Fresh(); t.hw.headNext = 90;
    const Why w = i == 0 ? t.take(1) : i == 1 ? t.put(1, true) : i == 2 ? t.jog(ELEVATOR, Home + 5, 1) : i == 3 ? t.home(true, true) : i == 4 ? t.expect(true) : t.setTeach(true);
    Expect(w == HEAD_LOW && t.hw.moves == 0 && !t.hw.crash, S("command %.0f with the head on its way down", i)); }
  { T t = Fresh(); t.hw.zHomed = false; Expect(t.take(1) == HEAD_LOW, "Z not homed"); }
  { T t = Fresh(); t.hw.power = false; Expect(t.take(1) == NO_POWER && t.home(true, true) == NO_POWER && t.hw.moves == 0, "pin 43 not seen"); }
  { T t = Fresh(); t.hw.scale = false; Expect(t.take(1) == WRONG_SCALE && t.jog(ELEVATOR, Home + 5, 1) == WRONG_SCALE && t.home(true, true) == WRONG_SCALE && t.hw.moves == 0, "after an M92"); }
  { T t = Fresh(); t.hw.loss = true; t.refresh(); Expect(t.locked == POWER_LOST, "a power loss with the tower idle"); }
  // A set on the deck keeps the tower from homing
  { T t = Fresh(); t.hw.onFork = true; Expect(t.home(true, true) == DECK_FULL && t.homed() && t.hw.moves == 0, "home with a set on the deck");
    Expect(t.setTeach(true) == DECK_FULL && !t.teach, "teach mode with a set on the deck");
    Expect(t.take(3) == DECK_NOT_EMPTY && t.locked, "take with a set on the deck"); }
  // A cut receiver wire reads "light", also with a set on the deck and with the light off. It is never "empty"
  for (int i = 0; i < 6; i++) { T t = i == 5 ? AfterTake(3) : Fresh(); t.hw.slot[2] = false; t.jog(ELEVATOR, Height(2), X1P_A_FEED); if (i == 5) t.jog(ELEVATOR, Handover, X1P_A_FEED);
    t.hw.onFork = true; t.hw.moves = 0; t.hw.fault = Reads(IN_DECK, false); t.hw.at = 0;
    const Why w = i == 0 ? t.expect(true) : i == 1 ? t.expect(false) : i == 2 ? t.setTeach(true) : i == 3 ? t.jog(FORK, 9, 1) : i == 4 ? t.home(true, true) : t.put(3, true);
    Expect(w == RECEIVER_BROKEN && t.locked == RECEIVER_BROKEN && t.hw.moves == 0, S("a cut receiver wire, command %.0f: answer %.0f", i, w)); }
  // An empty slot, a wrong number
  { T t = Fresh(); Expect(t.take(5) == NO_SET && t.locked, "take from an empty slot"); ExpectLocked(t, "after an empty slot"); }
  { T t = Fresh(); Expect(t.take(0) == BAD_SLOT && t.take(17) == BAD_SLOT && t.take(-1) == BAD_SLOT && t.take(257) == BAD_SLOT && !t.locked, "slot numbers"); }
  // M761 needs an M762 E1 after the last M760
  { T t = AfterTake(3); Expect(t.put(3, false) == NO_PICK_SEEN && !t.locked && t.put(3, true) == FINE, "put without E1, then with L1"); }
  { T t = AfterPick(3); Expect(t.put(3, false) == FINE && t.take(4) == FINE && t.put(4, false) == NO_PICK_SEEN, "the E1 before the last take does not count"); }
  { T t = AfterPick(3); t.hw.onFork = false; Expect(t.home(true, true) == FINE && !t.pickSeen, "a home forgets the E1"); }
  { T t = AfterTake(3); Expect(t.expect(true) == DECK_NOT_EMPTY && t.locked, "E1 while the set is still there"); }
  { T t = AfterTake(3); t.hw.onFork = false; Expect(t.expect(false) == NO_SET && t.locked, "E0 while the deck is empty"); }
  { T t = AfterTake(3); t.hw.onFork = false; t.hw.fault = LIGHT_DEAD; t.hw.at = 0; Expect(t.expect(true) == DECK_NOT_EMPTY && t.locked, "E1 with a dead light"); }
  { T t = AfterTake(3); t.hw.onFork = false; t.hw.fault = Reads(IN_FORK_A, false); t.hw.at = 0; Expect(t.expect(true) == FORK_NOT_HOME && t.locked, "E1 with a fork switch open"); }
  // The head comes down only at the handover
  { T t = Fresh(); Expect(!t.ready(), "ready at home"); t.take(3); Expect(t.ready(), "not ready at the handover");
    t.hw.fault = Reads(IN_FORK_A, false); t.hw.at = 0; Expect(!t.ready(), "ready with a fork switch open"); }
  for (float d : { -0.35f, 0.35f }) { T t = Fresh(); Expect(t.jog(ELEVATOR, Handover + d, 10) == FINE && !t.ready(), S("ready %.2f beside the handover", d)); }
  for (float d : { -0.7f, 0.7f }) { T t = Fresh(); t.take(3); t.hw.count[1] += d; Expect(!t.ready(), S("ready with the fork's count at %.1f", d)); }
  // Plain moves
  { T t = Fresh(); const float lo = X1P_A_MIN, hi = X1P_A_MAX;
    Expect(t.jog(ELEVATOR, lo - 0.1f, 1) == OUT_OF_RANGE && t.jog(ELEVATOR, hi + 0.1f, 1) == OUT_OF_RANGE && t.jog(ELEVATOR, hi, 3) == FINE, "the elevator's limits");
    Expect(t.hw.log.back() == "A " + S("%.2f @3.0", hi), "a plain move keeps its feed: " + t.hw.log.back());
    Expect(t.jog(FORK, 5, 1) == NO_SLOT_HEIGHT, "the fork at no slot");
    Expect(t.setTeach(true) == FINE && t.jog(FORK, Depth + 0.1f, 1) == OUT_OF_RANGE && t.jog(FORK, -0.1f, 1) == OUT_OF_RANGE, "the fork's limits");
    t.hw.teachRun = true;
    Expect(t.jog(FORK, 20, 5) == FINE && t.jog(ELEVATOR, 300, 1) == FORK_IS_OUT && t.setTeach(false) == FORK_IS_OUT && t.take(1) == FORK_IS_OUT && t.expect(true) == FORK_IS_OUT, "the fork out in teach mode");
    const long moves = t.hw.moves; Expect(t.home(false, true) == FORK_FIRST && t.hw.moves == moves && !t.locked, "G28 A with the fork out");
    Expect(t.jog(FORK, Depth, 5) == FINE && t.jog(FORK, 0, 5) == FINE && t.setTeach(false) == FINE && t.jog(FORK, 5, 1) == NO_SLOT_HEIGHT && !t.locked, "in, out, teach off"); }
  { T t = Fresh(); t.hw.slot[2] = false; const float h = Height(2);
    Expect(t.jog(ELEVATOR, h, 10) == FINE && t.jog(FORK, Depth, 50) == FINE && t.jog(FORK, 0, 50) == FINE, "the fork at slot 2");
    const float chuck[3] = { 117, 0, 0 }, low[3] = { 117, 0, 60 };
    Expect(t.jog(FORK, 20, 50) == FINE && t.gantry(chuck, low, true, true, false, true) == DOWN_IN_TEACH && t.jog(FORK, 0, 50) == FINE && t.gantry(chuck, low, true, true, false, true) == FINE, "the head down with the fork out");
    Expect(t.jog(ELEVATOR, h + Lift, 10) == FINE && t.jog(FORK, Depth, 50) == NO_SLOT_HEIGHT, "the empty fork at slot 2 plus the lift: a set in the slot stands there");
    Expect(t.jog(ELEVATOR, h + 0.2f, 10) == FINE && t.jog(FORK, 1, 50) == NO_SLOT_HEIGHT, "the fork 0.2 beside slot 2");
    t.jog(ELEVATOR, h, 10); t.jog(FORK, Depth, 50); t.hw.stop = true; t.refresh(); Expect(t.locked == STOP, "a Stop with the fork in the rack"); }
  { T t = Fresh(); t.jog(ELEVATOR, Height(2), 10); t.hw.onFork = true; Expect(t.jog(FORK, 9, 50) == DECK_FULL && !t.locked, "a plain fork move with a set"); }
  { T t = Fresh(); t.setTeach(true); Expect(t.home(true, true) == FINE && !t.teach, "a home ends the teach mode"); }
  // Tiny moves: the planner drops them. Nothing is wrong then
  { T t = Fresh(); t.setTeach(true); Expect(t.jog(FORK, 0.1f, 5) == FINE && t.jog(ELEVATOR, Home + 0.01f, 1) == FINE && !t.locked, "tiny moves"); }
  // A wrong switch stops an axis at once, in the middle of its way too
  { T t = Fresh(); const float far = Home + 200;
    Caught(t, Reads(IN_FORK_A, false), 0, ELEVATOR, far, FORK_NOT_HOME, 0, "switch A open, then the elevator");
    Caught(t, Reads(IN_FORK_B, false), 0, ELEVATOR, far, FORK_NOT_HOME, 0, "switch B open, then the elevator");
    Caught(t, Reads(IN_FORK_A, false), 60, ELEVATOR, far, FORK_NOT_HOME, 60, "switch A opens while the elevator moves");
    Caught(t, Reads(IN_FORK_B, false), 60, ELEVATOR, far, FORK_NOT_HOME, 60, "switch B opens while the elevator moves");
    Caught(t, Reads(IN_A_HOME, true), 0, ELEVATOR, far, ELEVATOR_SWITCH_EARLY, float(X1P_A_SWITCH_MAX) + 4, "the home switch stuck");
    Caught(t, STOP_NOW, 60, ELEVATOR, far, STOP, 60, "a Stop while the elevator moves");
    Caught(t, POWER_SLOW, 60, ELEVATOR, far, POWER_LOST, 60, "the power goes while the elevator moves");
    Caught(t, POWER_FLICK, 60, ELEVATOR, far, POWER_LOST, 60, "the power flickers while the elevator moves");
    t.jog(ELEVATOR, Height(5), 10);                    // slot 5 is empty
    Caught(t, STALL_U, 0, FORK, Depth, FORK_DID_NOT_LEAVE, float(X1P_U_LEAVE) + 3.1f, "the fork stands still");
    Caught(t, Reads(IN_FORK_B, true), 60, FORK, Depth, FORK_LOST, Depth - float(X1P_U_B_OPEN), "switch B stuck on the way in"); }
  // The end of a plain move: the count, and the switches there
  { T t = Fresh(); t.jog(ELEVATOR, Height(5), 10);
    Caught(t, Reads(IN_FORK_B, false), 60, FORK, Depth, FORK_NOT_IN, Depth, "switch B open at the full depth");
    Caught(t, MOVE_ENDS, 60, FORK, Depth, MOVED_SHORT, Depth - 1, "a fork move that ends early");
    Caught(t, MOVE_ENDS, 60, ELEVATOR, Handover, MOVED_SHORT, Handover - Height(5) - 1, "an elevator move that ends early");
    t.jog(FORK, Depth, 50);
    Caught(t, Reads(IN_FORK_A, false), 60, FORK, 0, FORK_NOT_BACK, Depth, "switch A open at the fork's home");
    Caught(t, Reads(IN_FORK_B, false), 60, FORK, 0, FORK_NOT_BACK, Depth, "switch B open at the fork's home"); }
  // The elevator's home stops at once when the fork leaves its own
  for (const Fault k : { Reads(IN_FORK_A, false), Reads(IN_FORK_B, false) }) { T t = Fresh(); t.jog(ELEVATOR, Home + 200, 10);
    t.hw.fault = k; t.hw.at = t.hw.events + 40; const Why w = t.home(false, true);
    Expect(w == FORK_NOT_HOME && t.locked == w && t.hw.h > Home + 100, S("a fork switch opens while the elevator homes: answer %.0f at %.1f", w, t.hw.h)); }
  // In the rack: both fork switches are watched before the lift, and the lift stops on its way when one goes wrong
  for (const Fault k : { Reads(IN_FORK_A, true), Reads(IN_FORK_B, false) }) {
    long before = 0, within = 0, other = 0;
    for (long at = 1; at < 700; at++) { T t = Fresh(); t.hw.fault = k; t.hw.at = at; t.take(3);
      if (!t.locked || t.hw.f < Depth - 0.05f) continue;
      if (t.locked != FORK_NOT_IN) other++;
      else if (t.hw.h < Height(3) + 0.01f) before++;
      else if (t.hw.h < Height(3) + Lift - 0.1f) within++; }
    Expect(before && within && !other, S("a fork switch goes wrong in the rack: %.0f times before the lift, %.0f in it, %.0f for another reason", before, within, other)); }
  // The deck sensor with the fork fully in: what is wrong with it locks before the elevator moves
  for (const Job job : { TAKE, PUT }) for (const Fault k : { LIGHT_DEAD, Reads(IN_DECK, true), Reads(IN_DECK, false) }) {
    const T base = job == PUT ? AfterPick(3) : Fresh(); const float lifted = job == PUT ? Lift : 0;
    T run = base; Do(run, job, 3); long there = 0;
    for (long at = 1; at <= run.hw.events; at++) { T t = base; t.hw.fault = k; t.hw.at = at; const Why w = Do(t, job, 3);
      if (t.hw.f < Depth - 0.05f || fabsf(t.hw.h - Height(3) - lifted) > 0.01f) continue;     // found earlier or later
      there++; Expect(w == (k == Reads(IN_DECK, false) ? RECEIVER_BROKEN : LEFT_ON_DECK) && t.locked == w, FaultName[k] + S(" in the rack, event %.0f: answer %.0f", at, w)); }
    Expect(there > 5, S("the deck sensor fails in the rack, job %.0f: %.0f times", job, there)); }
  // L1 and teach mode do not leave the check out
  for (int c = 0; c < 3; c++) { T base = c == 0 ? AfterPick(3) : Fresh(); long there = 0;
    if (c) { Expect(base.setTeach(true) == FINE, "teach mode"); if (c == 2) { base.hw.slot[3] = false; base.hw.onFork = true; } }
    const auto go = [c](T &t) { return c == 1 ? t.take(3) : t.put(3, true); };
    Clear(base); T run = base; Expect(go(run) == FINE, S("the plain run, case %.0f", c));
    for (long at = 1; at <= run.hw.events; at++) { T t = base; t.hw.fault = ON_DECK; t.hw.at = at; const Why w = go(t);
      if (t.hw.lies > Nowhere && t.hw.lies < LieSeen) { there++; Expect(w == LEFT_ON_DECK && t.locked == w, S("something on the deck, case %.0f, event %.0f: answer %.0f", c, at, w)); } }
    Expect(there > 1, S("something on the deck, case %.0f: %.0f times", c, there)); }
  // Healthy, and no false lock there: an empty slot locks only at the end of its take, after the lift
  for (int n = 1; n <= 16; n++) { T t = Fresh(); const Why w = t.take(n);
    Expect(w == (n == 5 ? NO_SET : FINE) && fabsf(t.hw.h - (n == 5 ? Height(5) + Lift : Handover)) < 0.01f, S("a take from slot %.0f: answer %.0f at %.2f", n, w, t.hw.h)); }
  // Another command changed a count, or let the motors go
  { T t = Fresh(); t.hw.count[0] += 0.2f; Expect(t.take(3) == COUNT_CHANGED && t.locked, "the elevator's count changed"); }
  { T t = Fresh(); t.hw.count[1] += 0.2f; Expect(t.take(3) == COUNT_CHANGED && t.locked, "the fork's count changed"); }
  { T t = Fresh(); t.hw.count[1] += 0.2f; Expect(t.home(false, true) == COUNT_CHANGED && t.locked, "the fork's count changed before G28 A"); }
  for (int i = 0; i < 2; i++) { T t = Fresh(); t.hw.flag[i] = false; Expect(t.take(3) == NOT_HOMED && !t.locked && !t.homedU && !t.homedA && !t.ready(), S("after an M84 of axis %.0f", i)); }
  // Slot heights: the line between the two taught ones
  for (int n = 1; n <= 16; n++) Expect(fabsf(slotHeight(n) - Height(n)) < 0.001f, S("slot %.0f is at %.4f", n, slotHeight(n)));
}

// Lost steps, slow loops, crossed wires, and a set for the wrong slot
static float Lift_(const T &t, const int n) { return t.hw.h - Height(n); }
static void Lost() {
  // Healthy: whatever the loop takes (1.0 mm at full speed is 20 ms), and with the switches up to 0.9 beside their numbers
  long good = 0, off = 0;
  for (float loop : { 0.02f, 0.15f, 0.36f, 1.0f }) for (float creep : { 0.0f, 0.03f, 0.1f, 0.25f }) for (float a : { -0.9f, 0.0f, 0.9f }) for (float b : { -0.9f, 0.0f, 0.9f }) {
    T t = Fresh(); t.hw.loop = loop; t.hw.creep = creep; t.hw.shiftA = a; t.hw.shiftB = b;
    Why w = t.take(8);
    if (!w) { t.hw.onFork = false; w = t.expect(true); }
    if (!w) { t.hw.onFork = true; w = t.expect(false); }
    if (!w) w = t.put(8, false);
    Expect(w == FINE && !t.locked && !t.hw.crash, S("a healthy tower, %.2f a loop and %.2f a pin, the switches %.1f beside: ", loop, creep, a) + S("answer %.0f, B %.1f", w, b));
    const float play = loop + 7 * creep + 0.11f;           // to the next look, which reads four times. 0.1 is the home's own step here
    Expect(t.shutAt[0] > AtB + b - 0.11f && t.shutAt[0] < AtB + b + play && t.shutAt[1] < AtA + a + 0.11f && t.shutAt[1] > AtA + a - play,
           S("the report's places: %.2f and %.2f", t.shutAt[0], t.shutAt[1]));
    good++;
  }
  // Farther off than the tolerance and one loop: locked, before the elevator moves
  for (float loop : { 0.02f, 0.15f, 0.36f, 1.0f }) for (float d : { -1.0f, 1.0f }) {
    const float way = d * (CloseTol + loop + 0.06f);
    T t = Fresh(); t.hw.loop = loop; t.hw.shiftB = way; const Why w = t.take(8);
    Expect(w == FORK_STEPS_IN && t.locked == w && fabsf(Lift_(t, 8)) < 0.01f, S("B closes %.2f beside its place: answer %.0f, lifted %.2f", way, w, Lift_(t, 8)));
    T u = Fresh(); u.hw.loop = loop; u.hw.shiftA = d > 0 ? way : -AtA - 0.1f; const Why v = u.take(8);    // toward 0 it closes too late or never
    Expect(v == (d > 0 ? FORK_STEPS_BACK : FORK_NOT_BACK) && u.locked == v, S("A closes %.2f beside its place: answer %.0f", u.hw.shiftA, v));
    T p = AfterPick(8); p.hw.loop = loop; p.hw.shiftB = way; const Why x = p.put(8, false);
    Expect(x == FORK_STEPS_IN && p.locked == x && fabsf(Lift_(p, 8) - Lift) < 0.01f, S("put, B closes %.2f beside its place: answer %.0f, %.2f over the slot", way, x, Lift_(p, 8)));
    T q = AfterPick(8); q.hw.loop = loop; q.hw.shiftA = d > 0 ? way : -AtA - 0.1f; const Why y = q.put(8, false);
    Expect(y == (d > 0 ? FORK_STEPS_BACK : FORK_NOT_BACK) && q.locked == y, S("put, A closes %.2f beside its place: answer %.0f", q.hw.shiftA, y));
    off += 4;
  }
  // The fork loses way at every event of a take and of a put
  long before = 0, after = 0, back = 0, small = 0;
  for (const Job job : { TAKE, PUT }) for (float by : { 2.0f, 3.0f, 6.0f, 20.0f }) {
    const T base = job == PUT ? AfterPick(8) : Fresh();
    T run = base; run.hw.loop = 0.36f; Do(run, job, 8); const long total = run.hw.events;
    for (long at = 1; at <= total; at++) {
      T t = base; t.hw.loop = 0.36f; t.hw.fault = SLIP_U; t.hw.slipBy = by; t.hw.at = at; t.hw.slipAt = -99;
      const Why w = Do(t, job, 8);
      if (t.hw.slipAt < -50) { Expect(w == FINE, "a slip that did not come"); continue; }
      const std::string what = S("%.0f: the fork loses %.0f at %.1f", job, by, t.hw.slipAt) + (t.hw.slipIn ? " on the way in" : " on the way home");
      Expect(!t.hw.crash, what + ": " + t.hw.crashWhy);
      const float lift = Lift_(t, 8) - (job == PUT ? Lift : 0);
      if (t.hw.slipIn && t.hw.slipAt < AtB - 0.01f) {      // it must not lift, and not lower
        before++; Expect(t.locked && (w == FORK_STEPS_IN || w == FORK_NOT_IN || w == FORK_DID_NOT_LEAVE || w == FORK_LOST) && fabsf(lift) < 0.01f, what + S(": answer %.0f, moved %.2f", w, lift));
      }
      else if (t.hw.slipIn) {                              // B has closed. The rest is seen on the way home
        const float lost = Depth - t.hw.slipAt < by ? Depth - t.hw.slipAt : by;
        if (lost > CloseTol + 0.4f) { after++; Expect(w == FORK_STEPS_BACK && t.locked == w && fabsf(fabsf(lift) - Lift) < 0.01f, what + S(": answer %.0f, moved %.2f", w, lift)); }
        else { small++; Expect((w == FINE && !t.locked) || (w == FORK_STEPS_BACK && lost > CloseTol - 0.06f), what + S(": %.2f lost, answer %.0f", lost, w)); }
      }
      else if (w) { back++; Expect(t.locked && (w == FORK_STEPS_BACK || w == FORK_NOT_BACK || w == FORK_NOT_IN || w == FORK_LOST), what + S(": answer %.0f", w)); }
      else { small++; Expect(t.hw.slipAt < AtA + 0.01f && fabsf(t.hw.f) < AtA + 0.1f, what + S(", and it says it worked. The fork is at %.2f", t.hw.f)); }
    }
  }
  Expect(before > 1000 && after > 5 && back > 1000 && small > 0, "each kind of a loss came");
  printf("the fork: %ld healthy cycles, %ld with a switch too far off; it lost way before B closed %ld times, after it %ld times, on the way home %ld times; %ld times too little to see\n", good, off, before, after, back, small);
  // The elevator loses 2 or 5 at every event of a take or a put. At the latest the end of the put finds it
  long low = 0, high = 0, atEnd = 0, late = 0;
  for (float by : { 1.0f, 2.0f, 5.0f }) for (int in = 0; in < 2; in++) {
    const T base = in ? AfterPick(8) : Fresh();
    T run = base; Do(run, in ? PUT : TAKE, 8); const long total = run.hw.events;
    for (long at = 1; at <= total; at++) {
      T t = base; t.hw.fault = SLIP_A; t.hw.slipBy = by; t.hw.at = at;
      Why w = Do(t, in ? PUT : TAKE, 8);
      const float gone = t.hw.h - t.hw.count[0];
      if (!in) { if (w || fabsf(gone) < 0.1f) continue;
        t.hw.fault = NONE; t.hw.onFork = false; w = t.expect(true); t.hw.onFork = true; if (!w) w = t.expect(false); if (!w) w = Do(t, PUT, 8); }
      const std::string what = S("%.0f: the elevator loses %.0f and stands %.2f beside its count", in, by, gone);
      if (w == FINE) {                                     // only on the last way up, after the check. The next put finds it
        Expect(fabsf(gone) <= (in ? Park - Home + CheckTol : CheckTol + 0.06f), what + ", and the put says it worked");
        if (gone < -CheckTol - 0.1f) { late++; t.hw.fault = NONE; w = t.take(3); t.hw.onFork = false; if (!w) w = t.expect(true); t.hw.onFork = true; if (!w) w = t.expect(false); if (!w) w = t.put(3, false);
          Expect(w >= FirstFault && t.locked == w, what + S(": the next cycle ends with %.0f", w)); }
        continue;
      }
      Expect(w >= FirstFault && t.locked == w, what + S(": answer %.0f and no lock", w));
      if (w == ELEVATOR_STEPS || w == ELEVATOR_NOT_DOWN) atEnd++;
      if (gone < 0) low++; else if (gone > 0) high++;
    }
  }
  Expect(low > 100 && high > 100 && atEnd > 100 && late > 0, "the elevator lost way in both directions");
  printf("the elevator: too low %ld times, too high %ld times, found at the end of the put %ld times, only in the next cycle %ld times\n", low, high, atEnd, late);
  { T t = AfterTake(3); t.hw.h -= 2; t.hw.onFork = false; t.expect(true); t.hw.onFork = true; t.expect(false);
    Expect(t.put(3, false) == ELEVATOR_STEPS && t.locked == ELEVATOR_STEPS && t.hw.moves == 6, "2 lost on the way up to the handover"); }
  // The check itself: how far the switch may be off, and that it never sets the count
  for (float step : { 0.005f, 0.02f, 0.05f }) for (float d : { -0.6f, -0.3f, -0.1f, 0.0f, 0.1f, 0.3f, 0.6f }) { T t = AfterPick(3); t.hw.h += d; t.hw.slowStep = step; const Why w = t.put(3, false);
    Expect(w == (fabsf(d) < CheckTol ? FINE : d < 0 ? ELEVATOR_STEPS : ELEVATOR_NOT_DOWN) && fabsf(t.hw.h - t.hw.count[0] - d) < 0.01f, S("the elevator %.2f beside its count: answer %.0f, then %.2f", d, w, t.hw.h - t.hw.count[0])); }
  { T t = AfterPick(3); t.hw.fault = Reads(IN_A_HOME, false); t.hw.at = 0; Expect(t.put(3, false) == ELEVATOR_NOT_DOWN && t.locked && t.hw.h > Home - CheckTol - 0.1f, "the home switch's wire broken before the check"); }
  // A home switch that is stuck closed: the first way up ends 4.0 over the start
  for (float from : { float(X1P_A_STOP_LOW), Home, 200.0f }) { T t = T(); t.hw.f = 0.5f; t.hw.h = from; t.hw.fault = Reads(IN_A_HOME, true); t.hw.at = 0; const Why w = t.home(true, true);
    Expect(w == ELEVATOR_SWITCH_STUCK && t.locked == w && fabsf(t.hw.h - from - (Home - float(X1P_A_STOP_LOW) + float(X1P_A_RELEASE_MAX))) < 0.06f, S("the home switch stuck closed at %.1f: answer %.0f, %.2f up", from, w, t.hw.h - from)); }
  // From the handover the upper hard stop ends it: the motor stalls there, and the home locks
  { T t = T(); t.hw.f = 0.5f; t.hw.h = Handover; t.hw.fault = Reads(IN_A_HOME, true); t.hw.at = 0; const Why w = t.home(true, true);
    Expect(w == ELEVATOR_SWITCH_STUCK && t.locked == w && t.hw.h == float(X1P_A_STOP_HIGH), S("the home switch stuck closed at the handover: answer %.0f, at %.2f", w, t.hw.h)); }
  // From the lower stop, at every loop: no lock
  for (float step : { 0.005f, 0.02f, 0.05f }) { T t = T(); t.hw.f = 0.5f; t.hw.h = X1P_A_STOP_LOW; t.hw.aHome = true; t.hw.slowStep = step; const Why w = t.home(true, true);
    Expect(w == FINE && !t.locked && fabsf(t.hw.h - Home) < 0.06f, S("home from the lower stop, %.3f a look: answer %.0f, at %.2f", step, w, t.hw.h)); }
  // The head still holds a set when the board is reset: the elevator goes up by itself, the head gives the set back, L1 puts it away
  { T t = Fresh(); Expect(t.jog(ELEVATOR, Handover, X1P_A_FEED) == FINE && t.ready(), "the handover after a reset"); t.hw.onFork = true;
    Expect(t.expect(false) == FINE && t.put(5, false) == NOT_TAKEN && t.put(5, true) == FINE && t.hw.slot[5] && !t.out && !t.hw.crash, "the first put after a reset"); }
  // The places in the report are those of the last way, also when it ended in a lock, and 0 when the switch did not close
  { T t = Fresh(); t.take(3); t.hw.onFork = false; t.expect(true); t.hw.onFork = true; t.expect(false); t.hw.loop = 0.02f; t.hw.shiftB = -2.5f;
    const Why w = t.put(3, false); Expect(w == FORK_STEPS_IN && near(t.shutAt[0], AtB - 2.5f, 0.08f) && near(t.shutAt[1], AtA, 0.6f), S("the report after a lock: %.2f and %.2f, answer %.0f", t.shutAt[0], t.shutAt[1], w)); }
  { T t = Fresh(); t.jog(ELEVATOR, Height(3), 10); t.setTeach(true); t.jog(FORK, Depth, 5); t.jog(FORK, 0, 5); const bool both = t.shutAt[0] > 100 && t.shutAt[1] > 1;
    t.jog(FORK, 10, 5); Expect(both && t.shutAt[0] == 0 && t.shutAt[1] > 1, "a way in on which B did not close"); }
  // Switch A opens or closes for a moment beside its edge: home is right, or the tower locks
  for (const Fault k : { FLICKER_FORK_A, NONE }) { long right = 0, lock = 0;
    for (long at = 1; at < 400; at++) { T t = T(); t.hw.f = 0.5f; t.hw.fault = k; t.hw.at = at; const Why w = t.home(true, false);
      if (w) lock++; else { right++; Expect(fabsf(t.hw.f) < 0.21f, S("a flicker at event %.0f puts home at %.2f", at, t.hw.f)); } }
    Expect(right > 100 && (lock > 0) == (k != NONE), S("a flicker of switch A in the home: %.0f right, %.0f locked", right, lock)); }
  // The contact of A bounces when it opens: within 0.1 that is healthy, later it is a loose one
  for (float d : { 0.02f, 0.04f, 0.07f, 0.13f, 0.5f }) { T t = T(); t.hw.f = 0.5f; t.hw.loop = 0.005f; t.hw.bounce = d; const Why w = t.home(true, false);
    Expect(w == (d < 0.1f ? FINE : FORK_NO_EDGE) && (w || fabsf(t.hw.f) < 0.11f), S("A bounces %.2f behind its edge: answer %.0f, the fork at %.2f", d, w, t.hw.f)); }
  // Two crossed wires, a stuck switch B, and where B may open behind home
  { T t = T(); t.hw.f = 0.5f; t.hw.crossed = true; const Why w = t.home(true, true);
    Expect(w == FORK_B_TOGETHER && t.locked == w && t.hw.moves == 1 && t.hw.f > -Back - 1.2f, S("crossed wires: answer %.0f at %.2f", w, t.hw.f)); ExpectLocked(t, "crossed wires"); Recover(t, "crossed wires"); }
  { T t = T(); t.hw.f = 0.5f; t.hw.fault = Reads(IN_FORK_B, true); t.hw.at = 0; const Why w = t.home(true, true);
    Expect(w == FORK_B_STUCK && t.locked == w && t.hw.moves == 1 && t.hw.f > -Back - float(X1P_U_B_AFTER_MAX) - 0.2f, S("switch B stuck: answer %.0f at %.2f", w, t.hw.f)); }
  for (float d : { 0.2f, 0.4f, 1.0f, 2.4f, 2.7f }) { T t = T(); t.hw.f = 0.5f; t.hw.bAfter = d; const Why w = t.home(true, true);
    const Why want = d < float(X1P_U_B_AFTER_MIN) ? FORK_B_TOGETHER : d > float(X1P_U_B_AFTER_MAX) ? FORK_B_STUCK : FINE;
    Expect(w == want && (w || fabsf(t.hw.f) < 0.11f), S("B opens %.1f after A: answer %.0f, the fork at %.2f", d, w, t.hw.f)); }
  { T t = Fresh(); t.hw.crossed = true; Expect(t.take(3) == FORK_DID_NOT_LEAVE && t.locked && fabsf(Lift_(t, 3)) < 0.01f, "wires that cross later"); }
  // The slots: a set goes back only to the slot of the last take, and only one set is out at a time
  { T t = AfterPick(3); const long moves = t.hw.moves;
    for (int n = 1; n <= 16; n++) if (n != 3) Expect(t.put(n, false) == NOT_TAKEN && !t.locked && t.homed(), S("put into slot %.0f after a take from 3", n));
    Expect(t.hw.moves == moves && t.out == 3 && t.put(3, false) == FINE && t.out == 0, "put into the slot that the set came from");
    t.hw.onFork = true; Expect(t.put(3, false) == NOT_TAKEN && !t.locked, "put into it once more"); }
  { T t = AfterTake(3); Expect(t.put(4, false) == NOT_TAKEN && t.put(3, false) == NO_PICK_SEEN && !t.locked, "a wrong slot is named before the missing E1"); }
  { T t = AfterPick(3); Expect(t.put(5, true) == FINE && t.out == 0 && t.hw.slot[5] && t.take(5) == FINE && t.out == 5, "L1 into a slot that a person has looked at: no set is out then"); }
  // The second take: with the set on the deck, on the head, and back on the deck. It moves nothing, tests no light and locks nothing
  for (int where = 0; where < 3; where++) for (int n = 1; n <= 16; n++) { T t = AfterTake(8); if (where) { t.hw.onFork = false; t.expect(true); } if (where == 2) t.hw.onFork = true;
    const bool seen = t.pickSeen; t.hw.moves = 0; t.hw.log.clear();
    Expect(t.take(n) == SET_OUT && !t.locked && t.homed() && t.out == 8 && t.pickSeen == seen && !t.hw.moves && t.hw.log.empty(), S("take %.0f while the set of 8 is out, place %.0f", n, where)); }
  { T t = AfterPick(1); t.hw.slot[16] = true; Expect(t.take(16) == SET_OUT, "a second take"); t.hw.onFork = true;
    Expect(t.put(1, false) == FINE && t.out == 0 && t.take(16) == FINE && t.out == 16, "after the put the next take is free"); }
  { T t = AfterTake(3); Expect(t.home(true, true) == DECK_FULL && t.out == 3 && t.setTeach(true) == DECK_FULL && t.out == 3 && !t.locked, "a refused home, or teach mode, forgets nothing"); }
  { T t = AfterTake(3); t.hw.headZ = HeadUp + 1; Expect(t.take(4) == HEAD_LOW && t.put(3, true) == HEAD_LOW && t.out == 3, "a refused put forgets nothing"); }
  // What stays unseen: a home in the middle of a cycle, while the head holds the set
  { T t = AfterPick(3); t.hw.onFork = false; const Why h = t.home(true, true), w = t.take(4); Expect(h == FINE && w == FINE && t.out == 4, S("after a home the next take is free: %.0f, %.0f, out %.0f", h, w, t.out)); }
  { T t = Fresh(); Expect(t.take(5) == NO_SET && t.out == 0, "a take that failed leaves no set out"); }
  { T t = AfterPick(3); t.hw.onFork = false; Expect(t.home(true, true) == FINE && t.out == 0, "a home forgets the slot"); }
  { T t = AfterPick(3); t.hw.onFork = false; Expect(t.home(false, true) == FINE && t.out == 0, "G28 A forgets the slot"); }
  { T t = AfterPick(3); t.hw.onFork = false; Expect(t.home(true, false) == FINE && t.out == 0, "G28 U forgets the slot"); }
  // A set that came up and that the head never took: L1 is the way out, and nothing before it locks
  { T t = AfterTake(3); Expect(t.take(4) == SET_OUT && t.put(3, false) == NO_PICK_SEEN && !t.locked && t.put(3, true) == FINE && t.out == 0 && t.hw.slot[3] && t.take(4) == FINE, "a set that was never picked up"); }
  // A set that the head still holds after a lock: home, back to the deck, L1
  { T t = AfterPick(3); t.hw.onFork = false; Expect(t.expect(false) == NO_SET && t.locked && t.home(true, true) == FINE && t.jog(ELEVATOR, Handover, X1P_A_FEED) == FINE && t.ready(), "a set that the head does not let go");
    t.hw.onFork = true; Expect(t.expect(false) == FINE && t.put(3, false) == NOT_TAKEN && t.put(3, true) == FINE && t.hw.slot[3], "it goes away with L1"); }
  { T t = AfterPick(3); t.hw.onFork = false; Expect(t.setTeach(false) == FINE && t.out == 3 && t.setTeach(true) == FINE && t.out == 0, "teach mode forgets the slot"); }
  { T t = Fresh(); t.setTeach(true); t.hw.teachRun = true; Expect(t.take(3) == FINE && t.out == 3, "a take in teach mode"); t.hw.onFork = false; Expect(t.setTeach(false) == FINE && t.out == 0, "its end forgets the slot too"); }
  { T t = AfterPick(3); t.hw.loss = true; t.refresh(); Expect(t.locked && t.out == 0, "a lock forgets the slot"); }
}

// Way of any size, lost at any place on the way in: what is not found before the lift
static void Any() {
  float lo = 1e6f, hi = 0; long n = 0, missed = 0;
  T base = Fresh(); base.jog(ELEVATOR, Height(8), X1P_A_FEED);
  for (float loop : { 0.1f, 0.36f, 1.0f }) for (float by = 1.5f; by < Depth; by += by > 27.9f && by < 33 ? 0.1f : 0.5f) for (float from = 1; from < AtB; from += loop == 0.36f ? 2 : 9) {
    T t = base; t.hw.slot[8] = false; t.hw.loop = loop; t.hw.slipBy = by; t.hw.slipFrom = from;
    const Why w = t.take(8); n++;
    Expect(w >= FirstFault && t.locked == w, S("the fork loses %.1f at %.0f: answer %.0f", by, from, w));
    if (fabsf(t.hw.h - Height(8)) > 0.01f && by > CloseTol + loop + 0.05f) { missed++; if (by < lo) lo = by; if (by > hi) hi = by; }
  }
  printf("the fork loses 1.5 to %.0f on the way in, %ld cases: %ld found only after the lift, all between %.1f and %.1f\n", Depth, n, missed, lo, hi);
  Expect(missed > 0 && lo > 28.9f && hi < 31.2f, "a loss that is found only after the lift");
}

// RMR_X1P_TAUGHT false, as in the repo
static void Untaught() {
  T t = Fresh();
  Expect(t.take(3) == NOT_TAUGHT && t.put(3, true) == NOT_TAUGHT && !t.locked, "take and put before the teaching");
  Expect(t.jog(ELEVATOR, Height(5), 1) == FINE && t.jog(FORK, 5, 1) == NO_SLOT_HEIGHT, "the fork at slot 5 before the teaching");
  Expect(t.setTeach(true) == FINE && t.jog(FORK, Depth, 5) == FINE && t.jog(FORK, 0, 5) == FINE && t.expect(true) == FINE && !t.locked && !t.hw.crash, "the teaching itself");
}

// RMR_X1P_SENSOR false
static void Blind() {
  T t = Fresh();
  Expect(t.take(3) == NO_SENSOR && t.put(3, true) == NO_SENSOR && t.expect(true) == NO_SENSOR && t.expect(false) == NO_SENSOR && !t.locked, "without a sensor");
  Expect(t.setTeach(true) == FINE && t.jog(ELEVATOR, Height(5), 1) == FINE && t.jog(FORK, Depth, 5) == FINE && t.jog(FORK, 0, 5) == FINE && t.home(true, true) == FINE && !t.hw.crash, "plain moves without a sensor");
}

int main() {
  static const char *TakeWant[] = { @TAKE@ }, *PutWant[] = { @PUT@ };
  const std::string part = PART;
  if (part == "edges") {
    Order(TAKE, TakeWant, sizeof TakeWant / sizeof *TakeWant);
    Order(PUT, PutWant, sizeof PutWant / sizeof *PutWant);
    Edges(); HeadRule();
  }
  else if (part == "lost") { Lost(); Any(); }
  else if (part == "untaught") Untaught();
  else if (part == "blind") Blind();
  else if (part == "home") { Sweep(HOME, 0); Sweep(HOME, 1); Sweep(HOME_U, 0); Sweep(HOME_A, 1); }
  else for (int n : { 1, 8, 16 }) Sweep(part == "take" ? TAKE : PUT, n);
  printf("%s: %d checks, %d failed\n", part.c_str(), checks, bad);
  return bad != 0;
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
    quoted = [", ".join('"%s"' % s for s in steps) for steps in (Take, Put)]
    block = With(Block(), RMR_X1P_SENSOR="true", RMR_X1P_TAUGHT="true")

    def Value(name):
        return re.search(r"(?m)^  #define %s +(\S+)" % name, block)[1]

    def Text(**values):
        return Sim.replace("@BLOCK@", With(block, **values)).replace("@TAKE@", quoted[0]).replace("@PUT@", quoted[1])

    num = {name: float(Value("X1P_" + name)) for name in ("SLOT_1", "SLOT_16", "LIFT", "HANDOVER", "A_HOME", "A_PARK", "A_MAX", "A_STOP_LOW",
                                                          "A_STOP_HIGH", "U_DEPTH", "U_STOP", "U_EDGE_MAX", "U_EDGE_BACK", "U_B_CLOSES", "U_A_CLOSES", "U_B_OPEN",
                                                          "U_B_AFTER_MAX", "U_CLOSE_TOL", "A_CHECK_TOL", "HEAD_X", "WINDOW_X")}
    flipped = {name: "false" if Value(name) == "true" else "true" for name in ("X1P_A_HOME_CLOSED", "X1P_FORK_A_CLOSED", "X1P_FORK_B_CLOSED", "X1P_BEAM_CUT")}
    # As after a teaching and a measurement: every place a little elsewhere, and the slots not 16.0 apart
    taught = dict(X1P_SLOT_1=num["SLOT_1"] + 0.3, X1P_SLOT_16=num["SLOT_1"] + 0.3 + 239.4, X1P_LIFT=num["LIFT"] - 0.2, X1P_HANDOVER=num["HANDOVER"] - 0.35,
                  X1P_A_PARK=num["A_PARK"] + 0.5, X1P_U_DEPTH=num["U_DEPTH"] - 0.4, X1P_U_EDGE_BACK=num["U_EDGE_BACK"] - 0.3, X1P_U_B_CLOSES=num["U_B_CLOSES"] - 0.5, X1P_U_A_CLOSES=num["U_A_CLOSES"] + 0.2,
                  X1P_HEAD_X=num["HEAD_X"] - 3, X1P_WINDOW_X=num["WINDOW_X"] + 1.5)
    taught = {name: round(value, 3) for name, value in taught.items()}
    jobs = []
    bad = Lists()
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(6) as pool:
        for part in ("edges", "lost", "take", "put", "home"):
            jobs.append(pool.submit(Part, cxx, tmp, part, Text(), part))
        jobs.append(pool.submit(Part, cxx, tmp, "edges, every level the other way round", Text(**flipped), "edges"))
        jobs.append(pool.submit(Part, cxx, tmp, "edges, with other numbers", Text(**taught), "edges"))
        jobs.append(pool.submit(Part, cxx, tmp, "lost, with other numbers", Text(**taught), "lost"))
        jobs.append(pool.submit(Part, cxx, tmp, "home, with other numbers", Text(**taught), "home"))
        jobs.append(pool.submit(Part, cxx, tmp, "not taught, as in the repo", Text(RMR_X1P_TAUGHT="false"), "untaught"))
        jobs.append(pool.submit(Part, cxx, tmp, "without a sensor", Text(RMR_X1P_SENSOR="false"), "blind"))
        for name, value, why in (("X1P_SLOT_16", num["SLOT_1"] + 241.1, "240 +- 1"), ("X1P_SLOT_16", num["SLOT_1"] + 238.9, "240 +- 1"),
                                 ("X1P_A_MAX", num["A_STOP_HIGH"] + 0.1, "inside its hard stops"), ("X1P_A_MIN", num["A_STOP_LOW"] - 0.1, "inside its hard stops"),
                                 ("X1P_U_DEPTH", num["U_STOP"] + 0.1, "before its hard stop"), ("X1P_HANDOVER", num["A_MAX"] + 0.5, "under the elevator's upper limit"),
                                 ("X1P_LIFT", 16.0, "shorter than the slot pitch"), ("X1P_U_B_OPEN", num["U_DEPTH"] / 2, "check X1P_U_B_OPEN"), ("X1P_U_EDGE_BACK", num["U_EDGE_MAX"] + 0.5, "fork's home edge"),
                                 ("X1P_U_B_AFTER_MIN", num["U_B_AFTER_MAX"], "where switch B opens"), ("X1P_U_B_CLOSES", num["U_DEPTH"] - num["U_CLOSE_TOL"], "check X1P_U_B_CLOSES"),
                                 ("X1P_U_B_CLOSES", num["U_DEPTH"] - num["U_B_OPEN"] + num["U_CLOSE_TOL"], "check X1P_U_B_CLOSES"),
                                 ("X1P_U_A_CLOSES", num["U_CLOSE_TOL"], "check X1P_U_A_CLOSES"), ("X1P_U_LEAVE", num["U_A_CLOSES"] + 0.8, "too close to X1P_U_LEAVE"), ("X1P_U_A_LAST", num["U_A_CLOSES"] + num["U_CLOSE_TOL"], "check X1P_U_A_CLOSES"),
                                 ("X1P_A_CHECK_TOL", num["A_HOME"] - num["A_STOP_LOW"], "end of M761 needs room"),
                                 ("X1P_A_CHECK_TOL", 0.25, "0.2 off at most"), ("X1P_A_EDGE_TOL", 0.25, "0.2 off at most"), ("X1P_A_PARK", num["A_HOME"] + num["A_CHECK_TOL"], "end of M761 needs room"),
                                 ("X1P_HEAD_X", 299.9, "Build the rule for the head beside the tower first"), ("X1P_HEAD_X", num["HEAD_X"] - 175, "Build the rule for the head beside the tower first"),
                                 ("X1P_WINDOW_X", num["WINDOW_X"] - 175, "the handover must lie right of X1P_HEAD_X")):
            value = round(value, 3)
            jobs.append(pool.submit(Refused, cxx, tmp, "%s %s" % (name, value), Text(**{name: value}), why))
        for job in jobs:
            ok, log = job.result()
            bad += not ok
            print(log, end="")
    print("PASS" if not bad else "FAIL: %d" % bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    Main()
