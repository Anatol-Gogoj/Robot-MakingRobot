/**
 * x1p_tower_core.h - RMR: the rules of the X1P storage tower (issue #638, ADR-0046)
 *
 * Plain C++ with no Marlin includes, so the same code builds for the Mega and on a host
 * (tools/x1p_tower_host_test.py runs it against a simulated tower). The X1P_* numbers come from the
 * RMR_X1P_TOWER block in Configuration.h. docs/storage/X1P_FIRMWARE.md explains the rules.
 *
 * Tower<Hw> holds every decision. Hw is the machine: pins, clock and planner. The Mega's is in
 * x1p_tower.cpp, the simulated one in the host test.
 *
 *   elevator   axis A (Marlin's I). Its count is the height of the fork's underside over the bench.
 *   fork       axis U. 0 is home, X1P_U_DEPTH is fully inside rack B.
 *   set        a mask with its cartridge in it. One set lies on the fork at a time.
 *
 * A fault locks: both axes stop, both count as not homed, and every G0/G1 is refused until a full
 * G28 U A. A refusal changes nothing. Whatever is not certain is a fault or a refusal, never a guess.
 */
#pragma once

#include <stdint.h>

namespace x1p_core {

  enum Axis  : uint8_t { ELEVATOR = 0, FORK = 1 };
  enum Input : uint8_t { IN_A_HOME = 0, IN_FORK_A, IN_FORK_B, IN_DECK };
  enum Deck  : uint8_t { DECK_EMPTY = 0, DECK_SET, DECK_BROKEN };

  // Why a command was refused, or what locked the tower. x1p_tower.cpp has a text for each.
  enum Why : uint8_t {
    FINE = 0,
    // Refusals: nothing moved and nothing changed
    LOCKED, NOT_HOMED, HEAD_LOW, NO_POWER, WRONG_SCALE, BAD_WORD, NAME_BOTH, FORK_FIRST, PUSH_FORK, DECK_FULL,
    ONE_AXIS, OUT_OF_RANGE, FORK_IS_OUT, NO_SLOT_HEIGHT, BAD_SLOT, NOT_TAUGHT, NO_SENSOR, NO_PICK_SEEN, NOT_TAKEN, SET_OUT,
    DOWN_UNHOMED, RIGHT_UNHOMED, DOWN_IN_TEACH, OVER_TOWER, NOT_READY, ONLY_Z,
    // Faults: they lock
    STOP, POWER_LOST, MOVED_SHORT, COUNT_CHANGED, HEAD_CAME_DOWN,
    FORK_NOT_HOME, FORK_DID_NOT_LEAVE, FORK_LOST, FORK_NOT_BACK, FORK_NOT_IN, FORK_STEPS_IN, FORK_STEPS_BACK,
    FORK_NO_EDGE, FORK_B_FIRST, FORK_B_TOGETHER, FORK_B_STUCK,
    ELEVATOR_NO_SWITCH, ELEVATOR_SWITCH_STUCK, ELEVATOR_TWO_EDGES, ELEVATOR_SWITCH_EARLY, ELEVATOR_STEPS, ELEVATOR_NOT_DOWN,
    RECEIVER_BROKEN, DECK_NOT_EMPTY, NO_SET, SET_STAYED, LEFT_ON_DECK,
    WHY_COUNT
  };
  constexpr Why FirstFault = STOP;

  // Tolerances (mm). The planner drops a move under 6 steps: 0.015 of the elevator, 0.118 of the fork.
  constexpr float Tol     = 0.01f,    // a limit is passed only beyond this
                  AtTol   = 0.5f,     // "at home" and "at full depth"
                  Bounce  = 0.1f,     // a contact that opens may bounce this long. After that it is a loose one
                  CountTol[2] = { 0.05f, 0.13f };   // a count that nobody moved, and the end of a move

  // The numbers in Configuration.h must fit together. A new number that does not is a compile error.
  static_assert((X1P_SLOT_16) - (X1P_SLOT_1) >= 239 && (X1P_SLOT_16) - (X1P_SLOT_1) <= 241,
                "RMR_X1P_TOWER: the taught slots 1 and 16 must lie 240 +- 1 mm apart.");
  static_assert((X1P_A_MIN) > (X1P_A_STOP_LOW) && (X1P_A_MAX) < (X1P_A_STOP_HIGH),
                "RMR_X1P_TOWER: the elevator's soft limits must lie inside its hard stops.");
  static_assert((X1P_U_DEPTH) < (X1P_U_STOP), "RMR_X1P_TOWER: the fork's full depth must lie before its hard stop.");
  static_assert((X1P_A_HOME) >= (X1P_A_MIN) && (X1P_SLOT_1) >= (X1P_A_MIN) && (X1P_A_PARK) >= (X1P_A_MIN),
                "RMR_X1P_TOWER: home, park and slot 1 must lie over the elevator's lower limit.");
  static_assert((X1P_SLOT_16) + (X1P_LIFT) <= (X1P_A_MAX) && (X1P_HANDOVER) <= (X1P_A_MAX) && (X1P_A_PARK) <= (X1P_A_MAX),
                "RMR_X1P_TOWER: slot 16 with its lift, park and the handover must lie under the elevator's upper limit.");
  static_assert((X1P_LIFT) > 0 && (X1P_LIFT) < 15, "RMR_X1P_TOWER: the lift must be shorter than the slot pitch of 16.");
  static_assert((X1P_U_EDGE_BACK) > 0 && (X1P_U_EDGE_BACK) < (X1P_U_EDGE_MAX) && (X1P_U_LEAVE) > 0,
                "RMR_X1P_TOWER: check the fork's home edge.");
  static_assert((X1P_U_B_OPEN) > 0 && (X1P_U_DEPTH) - 2 * (X1P_U_B_OPEN) > (X1P_U_LEAVE), "RMR_X1P_TOWER: check X1P_U_B_OPEN.");
  static_assert((X1P_U_B_AFTER_MIN) > 0 && (X1P_U_B_AFTER_MIN) < (X1P_U_B_AFTER_MAX),
                "RMR_X1P_TOWER: check where switch B opens in the fork's home.");
  // Beyond the tolerance there must be way left, or a fork that lost more would never reach the switch.
  static_assert((X1P_U_CLOSE_TOL) > 0 && (X1P_U_B_CLOSES) + (X1P_U_CLOSE_TOL) < (X1P_U_DEPTH)
                && (X1P_U_B_CLOSES) - (X1P_U_CLOSE_TOL) > (X1P_U_DEPTH) - (X1P_U_B_OPEN), "RMR_X1P_TOWER: check X1P_U_B_CLOSES.");
  static_assert((X1P_U_A_CLOSES) - (X1P_U_CLOSE_TOL) > 0 && (X1P_U_A_CLOSES) + (X1P_U_CLOSE_TOL) < (X1P_U_A_LAST),
                "RMR_X1P_TOWER: check X1P_U_A_CLOSES.");
  // On the way in switch A opens about 0.5 after that place. A healthy fork must have left by X1P_U_LEAVE.
  static_assert((X1P_U_A_CLOSES) + 0.8 < (X1P_U_LEAVE), "RMR_X1P_TOWER: X1P_U_A_CLOSES is too close to X1P_U_LEAVE.");
  static_assert((X1P_A_CHECK_TOL) > 0 && (X1P_A_HOME) - (X1P_A_CHECK_TOL) > (X1P_A_STOP_LOW)
                && (X1P_A_HOME) + (X1P_A_CHECK_TOL) < (X1P_A_PARK),
                "RMR_X1P_TOWER: the check at the end of M761 needs room under home and between home and park.");
  // With more than that unseen, the fork's pegs can touch the mask above. A switch that needs more gets fixed.
  static_assert((X1P_A_CHECK_TOL) <= 0.2 && (X1P_A_EDGE_TOL) <= 0.2, "RMR_X1P_TOWER: the elevator may be 0.2 off at most.");

  // Farther left the head presses beside the tower, and nothing keeps the elevator low there: docs/storage/X1P_FIRMWARE.md,
  // "The tower's final place".
  static_assert((X1P_HEAD_X) >= 300,
                "RMR_X1P_TOWER: X1P_HEAD_X under 300 is the tower's final place. Build the rule for the head beside the tower first.");
  static_assert((X1P_WINDOW_X) - (X1P_WINDOW_TOL) > (X1P_HEAD_X), "RMR_X1P_TOWER: the handover must lie right of X1P_HEAD_X.");

  constexpr uint8_t Slots = 16;

  // The height at which the empty fork goes under a set in slot 1..16. The two taught slots set the line.
  // Never slot 1 plus a fixed pitch: the laser cuts the combs a little short.
  inline float slotHeight(const uint8_t slot) {
    return float(X1P_SLOT_1) + (float(X1P_SLOT_16) - float(X1P_SLOT_1)) * float(slot - 1) / float(Slots - 1);
  }

  inline bool near(const float a, const float b, const float tol) { return a - b <= tol && b - a <= tol; }

  // a is a height at which the empty fork may go into the rack. Not that height plus the lift: there
  // the fork would run into a set that stands in the slot. Only M761 goes in there, with a set on it.
  inline bool atSlotHeight(const float a) {
    for (uint8_t n = 1; n <= Slots; ++n) if (near(a, slotHeight(n), CountTol[ELEVATOR])) return true;
    return false;
  }

  // Rule 9: the head over the tower. A move is a straight line from p0 to p1 (X, Y, Z; +Z is down).
  // Right of X1P_HEAD_X the head stays up. The one way down is the handover: straight down in the
  // window, with the fork home and the elevator at the handover (ready). Straight up is always free.
  // onlyZ: no other axis changes. zHomed: homed, and not released since. Before X and Z are homed the
  // numbers mean little: until then nothing may lower the head, and until Z is homed nothing may move X
  // right, because a low head would run into the tower. wayOut: G0_G1.cpp let the line through as the
  // way out after a power loss (#404).
  inline bool inWindow(const float p[3]) {
    return near(p[0], float(X1P_WINDOW_X), float(X1P_WINDOW_TOL) + Tol) && near(p[1], float(X1P_WINDOW_Y), float(X1P_WINDOW_TOL) + Tol);
  }

  inline Why headRule(const float p0[3], const float p1[3], const bool xHomed, const bool zHomed, const bool wayOut,
                      const bool onlyZ, const bool ready) {
    constexpr float zUp = float(X1P_HEAD_UP_Z) + Tol, xLeft = float(X1P_HEAD_X) + Tol, e = 0.001f;
    const bool sameXY = near(p0[0], p1[0], e) && near(p0[1], p1[1], e), down = p1[2] > p0[2] + e;
    if (down && !(xHomed && zHomed)) return DOWN_UNHOMED;
    if (!zHomed && p1[0] > p0[0] + e && !(wayOut && p0[0] <= xLeft && p1[0] <= xLeft)) return RIGHT_UNHOMED;
    if (p0[2] <= zUp && p1[2] <= zUp) return FINE;          // up all the way
    if (sameXY && !down && onlyZ) return FINE;              // straight up
    // The stretch [t0, t1] of the line with X right of the edge and the head low
    float t0 = 0, t1 = 1;
    for (uint8_t i = 0; i < 2; ++i) {
      const float a = (i ? p0[2] - zUp : p0[0] - xLeft), b = (i ? p1[2] - zUp : p1[0] - xLeft);
      if (a <= 0 && b <= 0) return FINE;
      if (a < 0) { const float t = a / (a - b); if (t > t0) t0 = t; }
      if (b < 0) { const float t = a / (a - b); if (t < t1) t1 = t; }
    }
    if (t0 > t1) return FINE;
    if (!inWindow(p0) || !inWindow(p1)) return OVER_TOWER;
    if (!sameXY || !onlyZ) return ONLY_Z;
    return ready ? FINE : NOT_READY;
  }

  /**
   * Hw provides (pos and targets in mm, feed in mm/s):
   *   bool level(Input)            the pin reads HIGH
   *   void emitter(bool)           the sensor's light on or off
   *   void wait(uint16_t ms)       lets the machine's tasks run
   *   void settle()                waits until no move is queued
   *   bool start(Axis, target, feed)  queues one move; false when the planner refuses it
   *   bool moving()                lets the tasks run once; false when the move has ended
   *   void halt()                  stops at once; the counts then say where the axes stand
   *   float pos(Axis)              the live count
   *   void place(Axis, pos)        sets the count without a move
   *   bool headUp()                Z is homed, trusted and at X1P_HEAD_UP_Z or higher
   *   bool powered()               motor power is seen now
   *   bool scaled()                both axes have the steps per mm of Configuration.h (no M92 changed them)
   *   bool trusted(Axis)           nobody has released or unhomed the axis since setHomed()
   *   void setHomed(Axis), void unhome()   Marlin's own flags; unhome() clears both axes
   *   bool stopSeen()              a Stop since forget(), or one that still waits for its M410 line to come up
   *   bool lossSeen()              a motor-power loss since forget()
   *   void forget()                clears what is over. A waiting Stop stays seen, so the command that runs still ends
   */
  template<class Hw> class Tower {
  public:
    Hw hw;
    Why  locked;      // FINE: not locked. Else the fault that locked it
    bool homedA, homedU,
         teach,       // the fork may go in at any height
         pickSeen,    // the deck was seen empty after the head took a set: the sensor's light lives
         running;     // a tower command moves the axes
    uint8_t out;      // the slot of the last take that worked, until a put. 0: no set is out
    float shutAt[2];  // for the report: where switch B closed on the last way in, and switch A on the last way home

    // A Stop, a power loss or an M84 that came while no tower command ran. Called first by everything here.
    // Such a Stop loses no position. It locks only in teach mode and with the fork away from home: the head
    // may be down at the chuck then, and a lock would keep it there.
    void refresh() {
      const bool stop = hw.stopSeen(), loss = hw.lossSeen();
      hw.forget();
      // A power loss also replaces an older reason: it alone opens the way out from beside the syringe.
      if (loss && (live() || locked)) lock(POWER_LOST);
      else if (stop && (running || teach || forkOut())) lock(STOP);
      if ((homedA && !hw.trusted(ELEVATOR)) || (homedU && !hw.trusted(FORK))) {
        homedA = homedU = teach = false;
        hw.unhome();
      }
    }

    bool homed() const { return homedA && homedU; }

    // The head may come down at the handover.
    bool ready() {
      return !locked && homed() && !running && near(hw.pos(ELEVATOR), float(X1P_HANDOVER), 2 * CountTol[ELEVATOR]) && forkHome();
    }

    // Rules 8 and 9: a gantry line from p0 to p1 (X, Y, Z). In the lock only the way out of #404 comes this far.
    // Teach mode, and a fork that is out, keep the head up wherever it is: a Stop locks then.
    Why gantry(const float p0[3], const float p1[3], const bool xHomed, const bool zHomed, const bool wayOut, const bool onlyZ) {
      if (locked && !(wayOut && p0[0] <= float(X1P_HEAD_X) + Tol && p1[0] <= float(X1P_HEAD_X) + Tol)) return LOCKED;
      if (p1[2] > p0[2] + 0.001f && p1[2] > float(X1P_HEAD_UP_Z) + Tol && (teach || forkOut())) return DOWN_IN_TEACH;
      return headRule(p0, p1, xHomed, zHomed, wayOut, onlyZ, ready());
    }

    // G28 U, G28 A, G28 U A. Marlin homes the other axes of the line first.
    Why home(const bool doU, const bool doA) {
      hw.settle();
      refresh();
      if (locked && !(doU && doA)) return NAME_BOTH;
      if (const Why w = mayMove()) return w;
      if (doU ? !bothClosed() : !(homedU && forkHome())) return doU ? PUSH_FORK : FORK_FIRST;
      if (RMR_X1P_SENSOR) switch (deck()) {
        case DECK_SET:    return DECK_FULL;
        case DECK_BROKEN: return done(RECEIVER_BROKEN);
        default: break;
      }
      running = true;
      teach = pickSeen = false;
      out = 0;
      Why w = FINE;
      if (doU) { homedU = false; w = homeFork(); }
      if (!w && doA) { homedA = false; w = homeElevator(); }
      w = done(w);
      if (!w && doU && doA) locked = FINE;
      return w;
    }

    // M760 S<slot>: the set in that slot goes to the handover. One set out at a time: the head may still hold
    // the last one, and it would come down with it on the next. Asked before the deck test, which would lock.
    Why take(const long slot) {
      if (const Why w = mayWork(slot)) return w;
      if (out) return SET_OUT;
      running = true;
      const Why w = done(takeSteps(uint8_t(slot)));
      if (!w) out = uint8_t(slot);
      return w;
    }

    // M761 S<slot>: the set on the deck goes into that slot. Nothing sees whether a slot is full, so only the
    // one that the last take has emptied is good. looked (L1): a person has seen the deck and the slot, both tests
    // are left out.
    Why put(const long slot, const bool looked) {
      if (const Why w = mayWork(slot)) return w;
      if (!looked) {
        if (slot != long(out)) return NOT_TAKEN;             // first: a wrong slot must not hide behind the other reason
        if (!pickSeen) return NO_PICK_SEEN;
      }
      running = true;
      const Why w = done(putSteps(uint8_t(slot)));
      if (!w) out = 0;
      return w;
    }

    // M762 E1: the deck must be empty now. M762 E0: a set must lie on it now.
    Why expect(const bool empty) {
      hw.settle();
      refresh();
      if (locked) return LOCKED;
      if (!RMR_X1P_SENSOR) return NO_SENSOR;
      if (!homed()) return NOT_HOMED;
      if (!hw.headUp()) return HEAD_LOW;                     // a lock now would keep the head down
      if (!near(rest[FORK], 0, AtTol)) return FORK_IS_OUT;
      if (!forkHome()) return done(FORK_NOT_HOME);
      if (empty) {
        const Why w = needEmpty(DECK_NOT_EMPTY);
        if (!w) pickSeen = true;
        return done(w);
      }
      return done(needSet());
    }

    // M762 T1, T0
    Why setTeach(const bool on) {
      hw.settle();
      refresh();
      if (locked) return LOCKED;
      if (!homed()) return NOT_HOMED;
      if (!hw.headUp()) return HEAD_LOW;
      // Off with the fork in the rack at an untaught height: it could not come out again.
      if (!near(rest[FORK], 0, AtTol)) return on == teach ? FINE : FORK_IS_OUT;
      if (on && RMR_X1P_SENSOR) switch (deck()) {
        case DECK_SET:    return DECK_FULL;
        case DECK_BROKEN: return done(RECEIVER_BROKEN);
        default: break;
      }
      if (on || teach) out = 0;
      teach = on;
      return FINE;
    }

    // A plain G1 A or G1 U, alone on its line
    Why jog(const Axis ax, const float target, const float feed) {
      if (const Why w = may()) return w;
      if (!homed()) return NOT_HOMED;
      if (ax == ELEVATOR ? (target < float(X1P_A_MIN) - Tol || target > float(X1P_A_MAX) + Tol)
                         : (target < -Tol || target > float(X1P_U_DEPTH) + Tol)) return OUT_OF_RANGE;
      if (ax == ELEVATOR) { if (!near(rest[FORK], 0, AtTol)) return FORK_IS_OUT; }
      else {
        if (!teach && !(RMR_X1P_TAUGHT && atSlotHeight(rest[ELEVATOR]))) return NO_SLOT_HEIGHT;
        // Only M760 and M761 know at which height a set may go in.
        if (RMR_X1P_SENSOR && near(rest[FORK], 0, AtTol)) if (const Why w = needEmpty(DECK_NOT_EMPTY))
          return w == DECK_NOT_EMPTY ? DECK_FULL : done(w);
      }
      running = true;
      return done(go(ax, target, feed));
    }

    // The deck, for the report. The light goes off and on for it.
    Deck deck() {
      hw.emitter(false); hw.wait(X1P_BEAM_MS);
      const bool dark = beamCut();
      hw.emitter(true);  hw.wait(X1P_BEAM_MS);
      if (!dark) return DECK_BROKEN;            // light off, and the receiver still says "light"
      return beamCut() ? DECK_SET : DECK_EMPTY;
    }

    bool closed(const Input in) {
      const bool high = hw.level(in);
      switch (in) {
        case IN_A_HOME: return high == bool(X1P_A_HOME_CLOSED);
        case IN_FORK_A: return high == bool(X1P_FORK_A_CLOSED);
        default:        return high == bool(X1P_FORK_B_CLOSED);
      }
    }

  private:
    float rest[2];    // where each axis stood when its last move here ended

    bool forkOut() const { return homedU && !near(rest[FORK], 0, AtTol); }
    bool live() const { return homedA || homedU || teach || running; }
    bool movedByOthers(const Axis ax) { return !near(hw.pos(ax), rest[ax], CountTol[ax]); }
    bool beamCut() { return hw.level(IN_DECK) == bool(X1P_BEAM_CUT); }
    bool bothClosed() { return closed(IN_FORK_A) && closed(IN_FORK_B); }
    bool forkHome() { return near(hw.pos(FORK), 0, AtTol) && bothClosed(); }
    bool forkIn()   { return near(hw.pos(FORK), float(X1P_U_DEPTH), AtTol) && !closed(IN_FORK_A) && closed(IN_FORK_B); }

    // Every caller has stopped the axes before.
    void lock(const Why why) {
      locked = why;
      homedA = homedU = teach = pickSeen = false;
      out = 0;
      hw.unhome();
    }

    // The end of every command: a fault locks, a refusal does not. A Stop in the last moment of a motion
    // still counts as one in it.
    Why done(Why w) {
      if (!w && running) w = interrupted();
      if (w >= FirstFault) lock(w);
      running = false;
      return w;
    }

    // Rule 2, without the lock
    Why mayMove() {
      if (!hw.headUp()) return HEAD_LOW;
      if (!hw.powered()) return NO_POWER;
      return hw.scaled() ? FINE : WRONG_SCALE;
    }

    Why may() {
      hw.settle();
      refresh();
      return locked ? LOCKED : mayMove();
    }

    // Before M760 and M761
    Why mayWork(const long slot) {
      if (const Why w = may()) return w;
      if (!RMR_X1P_SENSOR) return NO_SENSOR;
      if (!RMR_X1P_TAUGHT) return NOT_TAUGHT;
      if (slot < 1 || slot > Slots) return BAD_SLOT;
      if (!homed()) return NOT_HOMED;
      return near(rest[FORK], 0, AtTol) ? FINE : FORK_IS_OUT;
    }

    Why needEmpty(const Why ifSet) {
      const Deck d = deck();
      return d == DECK_EMPTY ? FINE : d == DECK_SET ? ifSet : RECEIVER_BROKEN;
    }

    // A dead light looks like a set. The next test for an empty deck finds it.
    Why needSet() {
      const Deck d = deck();
      return d == DECK_SET ? FINE : d == DECK_EMPTY ? NO_SET : RECEIVER_BROKEN;
    }

    // LEFT_ON_DECK, here and in putSteps: with the fork fully in, the beam is free, also with a set on the fork.
    // What still lies in it, a set that slid off for example, is in the way of the fork that comes home.
    Why takeSteps(const uint8_t slot) {
      const float in = slotHeight(slot), up = in + float(X1P_LIFT);
      Why w;
      pickSeen = false;
      if ((w = needEmpty(DECK_NOT_EMPTY)))                               return w;
      if ((w = go(ELEVATOR, in, X1P_A_FEED)))                            return w;
      if ((w = go(FORK, X1P_U_DEPTH, X1P_U_FEED, true)))                 return w;
      if ((w = needEmpty(LEFT_ON_DECK)))                                 return w;
      if ((w = go(ELEVATOR, up, X1P_A_LIFT_FEED)))                       return w;   // the lift, with the fork in
      if ((w = go(FORK, 0, X1P_U_FEED, true)))                           return w;
      if ((w = needSet()))                                               return w;
      if ((w = go(ELEVATOR, X1P_HANDOVER, X1P_A_FEED)))                  return w;
      return needSet();
    }

    Why putSteps(const uint8_t slot) {
      const float in = slotHeight(slot), up = in + float(X1P_LIFT);
      Why w;
      if ((w = needSet()))                                               return w;
      if ((w = go(ELEVATOR, up, X1P_A_FEED)))                            return w;
      if ((w = needSet()))                                               return w;
      if ((w = go(FORK, X1P_U_DEPTH, X1P_U_FEED, true)))                 return w;
      if ((w = needEmpty(LEFT_ON_DECK)))                                 return w;
      if ((w = go(ELEVATOR, in, X1P_A_LIFT_FEED)))                       return w;   // down, with the fork in
      if ((w = go(FORK, 0, X1P_U_FEED, true)))                           return w;
      if ((w = needEmpty(SET_STAYED)))                                   return w;
      if ((w = go(ELEVATOR, X1P_A_PARK, X1P_A_FEED)))                    return w;
      return checkElevator();
    }

    Why interrupted() {
      if (hw.stopSeen()) return STOP;
      if (hw.lossSeen() || !hw.powered()) return POWER_LOST;
      return FINE;
    }

    // What must hold while the elevator moves or stands. lifting: the fork is fully in the rack.
    Why elevatorWatch(const bool lifting) {
      if (lifting ? !forkIn() : !forkHome()) return lifting ? FORK_NOT_IN : FORK_NOT_HOME;
      // Closed high up: the switch is stuck, or the elevator has lost steps on its way up.
      if (homedA && hw.pos(ELEVATOR) > float(X1P_A_HOME) + float(X1P_A_SWITCH_MAX) && closed(IN_A_HOME)) return ELEVATOR_SWITCH_EARLY;
      return FINE;
    }

    // One closing of a switch while the fork moves. It lies between the last count at which the switch read open
    // and the first at which it read closed. The fork goes on while the pins are read, so the first of the two is
    // taken before its reading and the second after it: the true place is always in between.
    struct Closing {
      float open, shut;
      bool wasOpen, seen;
      void look(const bool closedNow, const float before, const float after, const bool counts) {
        if (seen) return;
        if (!closedNow) { open = before; wasOpen = true; }
        else {
          if (wasOpen && counts) { shut = after; seen = true; }
          wasOpen = false;
        }
      }
      // It may have been at place, +- X1P_U_CLOSE_TOL
      bool fits(const float place) const {
        const float lo = open < shut ? open : shut, hi = open < shut ? shut : open;
        return seen && lo <= place + float(X1P_U_CLOSE_TOL) && hi >= place - float(X1P_U_CLOSE_TOL);
      }
    };

    // Each switch also closes once in the middle of the way. That one does not count.
    static bool closingCounts(const float at, const bool in) {
      return in ? at > float(X1P_U_DEPTH) - float(X1P_U_B_OPEN) : at < float(X1P_U_A_LAST);
    }

    // The report gets the place at once, so it is there after a lock too
    void look(Closing &c, const bool closedNow, const float before, const float after, const bool in) {
      c.look(closedNow, before, after, closingCounts(after, in));
      if (c.seen) shutAt[in ? 0 : 1] = c.shut;
    }

    // The switches are closed over several mm, so "closed" at the end does not show that no step was lost.
    // Where they close does: switch B on the way in, switch A on the way home.
    static Why stepsLost(const Closing &c, const bool in) {
      if (in) return c.fits(X1P_U_B_CLOSES) ? FINE : FORK_STEPS_IN;
      return c.fits(X1P_U_A_CLOSES) ? FINE : FORK_STEPS_BACK;
    }

    // Both switches closed is true only close to home. Beyond X1P_U_LEAVE it means that the fork
    // does not move, that it is home too early, or that a switch is stuck. Switch B also closes for a
    // stretch on the way. A fork that stands there would pass for one at full depth, so B must be open
    // for a while before that depth.
    // c takes up the one closing that counts on this way.
    Why forkWatch(Closing &c, const bool in) {
      constexpr float far = float(X1P_U_DEPTH) - float(X1P_U_B_OPEN);
      const float before = hw.pos(FORK);
      const bool b = closed(IN_FORK_B), a = closed(IN_FORK_A);
      const float after = hw.pos(FORK);
      look(c, in ? b : a, before, after, in);
      const auto inside = [&](const float lo, const float hi) { return before > lo && after > lo && before < hi && after < hi; };
      if (a && b && inside(X1P_U_LEAVE, X1P_U_STOP)) return in ? FORK_DID_NOT_LEAVE : FORK_STEPS_BACK;
      return b && inside(far - float(X1P_U_B_OPEN), far) ? FORK_LOST : FINE;
    }

    // The switches at the two ends of the fork's way. Between them they say nothing.
    Why forkEnd() {
      if (near(rest[FORK], 0, AtTol)) return forkHome() ? FINE : FORK_NOT_BACK;
      if (near(rest[FORK], float(X1P_U_DEPTH), AtTol)) return forkIn() ? FINE : FORK_NOT_IN;
      return FINE;
    }

    // The start of every move here. Nothing may have come in between, and the head must still be up.
    Why begin(const Axis ax, const float target, const float feed) {
      Why w = interrupted();
      if (w) return w;
      if (!hw.headUp()) return HEAD_CAME_DOWN;
      if (hw.start(ax, target, feed)) return FINE;
      w = interrupted();
      return w ? w : MOVED_SHORT;
    }

    // One move of one axis, checked before, during and after. The other axis must stand still.
    // stroke: the fork's full way in M760 and M761. Its switch must close at its place.
    Why go(const Axis ax, const float target, const float feed, const bool stroke=false) {
      Why w = interrupted();                                 // first: it is the cause of what else may be wrong
      if (w) return w;
      if (movedByOthers(ELEVATOR) || movedByOthers(FORK)) return COUNT_CHANGED;
      const bool lifting = ax == ELEVATOR && !near(rest[FORK], 0, AtTol);
      if ((w = ax == ELEVATOR ? elevatorWatch(lifting) : forkEnd())) return w;

      const bool in = target > rest[ax];
      Closing c = {};
      if (ax == FORK) shutAt[in ? 0 : 1] = 0;
      if ((w = begin(ax, target, feed))) return w;
      while (hw.moving()) {
        if ((w = interrupted()) || (w = ax == ELEVATOR ? elevatorWatch(lifting) : forkWatch(c, in))
            || (stroke && c.seen && (w = stepsLost(c, in)))) {
          hw.halt();
          return w;
        }
      }
      if ((w = interrupted())) { hw.halt(); return w; }
      hw.settle();
      rest[ax] = hw.pos(ax);
      if (!near(rest[ax], target, CountTol[ax])) return MOVED_SHORT;
      if (ax == ELEVATOR) return elevatorWatch(lifting);
      if ((w = forkEnd())) return w;
      look(c, closed(in ? IN_FORK_B : IN_FORK_A), rest[ax], rest[ax], in);   // it may have come after the last look
      return stroke ? stepsLost(c, in) : FINE;
    }

    // The fork stands near home, both switches closed. It goes slowly away from rack B until switch A
    // opens, and on until switch B opens. B's edge is only a test: it finds a short between the two wires
    // and a stuck switch, which would put home at a wrong place. U 0 is X1P_U_EDGE_BACK before A's edge.
    Why homeFork() {
      hw.place(FORK, 0);
      Why w = begin(FORK, -float(X1P_U_EDGE_MAX) - float(X1P_U_B_AFTER_MAX), X1P_U_HOME_FEED);
      if (w) return w;
      bool open = false, bothOpen = false;
      float edge = 0, after = 0;              // the count where A opened, and the way since
      while (!bothOpen && !w && hw.moving()) {
        if ((w = interrupted())) break;
        const bool b = closed(IN_FORK_B),     // B first: if it reads open while A is still closed, B was the first
                   a = closed(IN_FORK_A);
        const float at = hw.pos(FORK);
        if (a) {
          if (!b) w = FORK_B_FIRST;
          else if (at < -float(X1P_U_EDGE_MAX) || (open && edge - at > Bounce)) w = FORK_NO_EDGE;
          open = false;
        }
        else {
          if (!open) { open = true; edge = at; }
          after = edge - at;
          bothOpen = !b;
          if (b && after > float(X1P_U_B_AFTER_MAX)) w = FORK_B_STUCK;
        }
      }
      hw.halt();
      if (w || (w = interrupted())) return w;                // a Stop or a power loss also ends the move
      if (closed(IN_FORK_A)) return FORK_NO_EDGE;            // a loose contact
      if (!bothOpen || closed(IN_FORK_B)) return FORK_B_STUCK;
      if (after < float(X1P_U_B_AFTER_MIN)) return FORK_B_TOGETHER;
      hw.place(FORK, hw.pos(FORK) - edge - float(X1P_U_EDGE_BACK));
      if ((w = begin(FORK, 0, X1P_U_HOME_FEED))) return w;   // the halt took a second
      while (hw.moving()) if ((w = interrupted())) { hw.halt(); return w; }
      if ((w = interrupted())) { hw.halt(); return w; }
      hw.settle();
      rest[FORK] = hw.pos(FORK);
      if (!near(rest[FORK], 0, CountTol[FORK])) return MOVED_SHORT;
      if (!forkHome()) return FORK_NOT_BACK;
      homedU = true;
      hw.setHomed(FORK);
      return FINE;
    }

    // One slow move of the elevator until its switch is closed (or open), at the latest to that count.
    // FINE when the switch got there. The count stays what it was.
    Why until(const bool wantClosed, const float target, const Why ifNot) {
      Why w = begin(ELEVATOR, target, X1P_A_HOME_FEED);
      if (w) return w;
      bool found = false;
      while (!found && !w && hw.moving()) {
        w = interrupted();
        if (!w && !forkHome()) w = FORK_NOT_HOME;
        if (!w) found = closed(IN_A_HOME) == wantClosed;
      }
      hw.halt();
      if (w || (w = interrupted())) return w;
      return found || closed(IN_A_HOME) == wantClosed ? FINE : ifNot;
    }

    // The same from a count of 0, at most this way (+ is up). moved is the way it took.
    Why seek(const bool wantClosed, const float way, float &moved, const Why ifNot) {
      hw.place(ELEVATOR, 0);
      const Why w = until(wantClosed, way, ifNot);
      moved = hw.pos(ELEVATOR);
      return w;
    }

    // The elevator stands at its parking height. Nothing up there shows whether it has lost steps, but its home
    // switch must still close where the home found it: that is the count X1P_A_HOME, read in the same way as in
    // the home, slowly and after the halt. Closed at once: the elevator is too low. The count is never set from
    // this: a slow drift would go on unseen.
    Why checkElevator() {
      Why w = until(true, float(X1P_A_HOME) - float(X1P_A_CHECK_TOL), ELEVATOR_NOT_DOWN);
      if (w) return w;
      rest[ELEVATOR] = hw.pos(ELEVATOR);
      if (!near(rest[ELEVATOR], float(X1P_A_HOME), float(X1P_A_CHECK_TOL) + Tol)) return ELEVATOR_STEPS;
      return go(ELEVATOR, X1P_A_PARK, X1P_A_FEED);
    }

    // The fork is home. Down slowly to the switch, wherever the elevator stands. That closing may have
    // been a short in the wire or a touch by hand, so the switch must open again just above it, and
    // close again at the same height.
    Why homeElevator() {
      if (movedByOthers(FORK)) return COUNT_CHANGED;
      Why w;
      float up = 0, down = 0;
      // It may stand anywhere down to its lower stop.
      if (closed(IN_A_HOME) && (w = seek(false, float(X1P_A_HOME) - float(X1P_A_STOP_LOW) + float(X1P_A_RELEASE_MAX), up, ELEVATOR_SWITCH_STUCK))) return w;
      if ((w = seek(true, float(X1P_A_STOP_LOW) - float(X1P_A_STOP_HIGH), down, ELEVATOR_NO_SWITCH))) return w;
      if ((w = seek(false, X1P_A_RELEASE_MAX, up, ELEVATOR_SWITCH_STUCK))) return w;
      if ((w = seek(true, -up - float(X1P_A_EDGE_TOL), down, ELEVATOR_NO_SWITCH))) return w;
      if (!near(up, -down, float(X1P_A_EDGE_TOL))) return ELEVATOR_TWO_EDGES;
      hw.place(ELEVATOR, X1P_A_HOME);
      rest[ELEVATOR] = hw.pos(ELEVATOR);
      homedA = true;
      hw.setHomed(ELEVATOR);
      return FINE;
    }
  };

} // namespace x1p_core
