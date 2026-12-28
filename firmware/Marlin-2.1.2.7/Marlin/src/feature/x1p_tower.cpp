/**
 * x1p_tower.cpp - RMR: the X1P storage tower on I (letter A) and U (issue #638)
 *
 * The rules are in x1p_tower_core.h. This file is the machine under them: pins, planner, Marlin's homed
 * flags, and the lines that are printed.
 *
 * - Every tower move is made here, one axis at a time, and has ended before the command answers ok. So
 *   no tower move ever waits in the planner behind another one, and a Stop finds at most one.
 * - The moves go straight to the planner. Soft endstops, G92 shifts and the feedrate override do not
 *   touch them; the core checks the limits. Marlin's endstop code is off meanwhile: an M120 would let
 *   the home switches stop a move.
 * - A Stop is known from quickstop_stepper(), and before it acts from the emergency parser's counter
 *   (rmr_stop_core.h). A motor-power loss is known from motor_power's counter and from pin 43 itself.
 */

#include "../inc/MarlinConfig.h"

#if ENABLED(RMR_X1P_TOWER)

#include "x1p_tower.h"
#include "x1p_tower_core.h"
#include "motor_power.h"

#include "../MarlinCore.h"
#include "../gcode/parser.h"
#include "../module/endstops.h"
#include "../module/motion.h"
#include "../module/planner.h"
#include "../module/stepper.h"

#if ENABLED(EMERGENCY_PARSER)
  #include "e_parser.h"
#endif

#if ENABLED(RMR_STORAGE_TOWERS)
  #error "RMR_X1P_TOWER uses the belt towers' axes and pins. RMR_STORAGE_TOWERS must be off."
#endif
#if !HAS_U_AXIS || !HAS_I_AXIS
  #error "RMR_X1P_TOWER needs the I axis (elevator) and the U axis (fork)."
#endif
#if DISABLED(MOTOR_POWER_SENSE)
  #error "RMR_X1P_TOWER needs MOTOR_POWER_SENSE: no tower move without motor power seen."
#endif
#if DISABLED(EMERGENCY_PARSER)
  #error "RMR_X1P_TOWER needs EMERGENCY_PARSER, or an M410 waits until the tower's move is over."
#endif
#if ANY(ARC_SUPPORT, BEZIER_CURVE_SUPPORT) || defined(G38_PROBE_TARGET) || SAVED_POSITIONS
  #error "RMR_X1P_TOWER tests only G0/G1: G2, G3, G5, G38 and G61 would bypass it."
#endif
#if ENABLED(NO_WORKSPACE_OFFSETS)
  #error "RMR_X1P_TOWER works in native coordinates; with NO_WORKSPACE_OFFSETS a G92 would shift them."
#endif
#if DISABLED(RMR_SYRINGE_GUARD)
  #error "RMR_X1P_TOWER needs RMR_SYRINGE_GUARD: its wait for a free planner block, and the way out of #404, in G0_G1.cpp."
#endif
#if I_MIN_PIN != 15 || U_MIN_PIN != 57
  #error "RMR_X1P_TOWER: the elevator's home switch is on pin 15 and fork switch A on pin 57."
#endif

namespace x1p_tower {

  using namespace x1p_core;

  // A Z home lowers the head by this again, also over the tower and with a set on the head (Configuration_adv.h).
  static constexpr float homeBump[] = HOMING_BUMP_MM;
  static_assert(homeBump[Z_AXIS] <= 2, "RMR_X1P_TOWER: HOMING_BUMP_MM for Z must be 2 or less, or a Z home presses a held set into the tower.");

  static constexpr AxisEnum marlinAxis(const Axis ax) { return ax == ELEVATOR ? I_AXIS : U_AXIS; }

  static bool stopFlag,         // a Stop acted since the last forget()
              halting;          // quickstop_stepper() is called from here
  static uint16_t lossesKnown,  // counted by forget()
                  lossesSynced; // counted by nextCommand()
  static bool xKnown,           // X was homed once, and no home of it was cut off by a power loss
              xHoming;          // the command that runs homes X

  struct Machine {

    // One reading that five samples in a row agree on: about 0.4 ms. Motor noise is shorter.
    template<typename Read> static bool steady(Read read) {
      bool v = read();
      for (uint8_t same = 1, tries = 0; same < 5 && tries < 50; ++tries) {
        delayMicroseconds(100);
        const bool now = read();
        if (now == v) ++same; else { v = now; same = 1; }
      }
      return v;
    }

    static bool level(const Input in) {
      static bool ready = false;                    // pins 15 and 57 get their pull-ups from endstops.init()
      if (!ready) {
        ready = true;
        SET_INPUT_PULLUP(RMR_X1P_FORK_B_PIN);
        SET_INPUT_PULLUP(RMR_X1P_DECK_PIN);
        delay(1);
      }
      switch (in) {
        case IN_A_HOME: return steady([]{ return bool(READ(I_MIN_PIN)); });
        case IN_FORK_A: return steady([]{ return bool(READ(U_MIN_PIN)); });
        case IN_FORK_B: return steady([]{ return bool(READ(RMR_X1P_FORK_B_PIN)); });
        default:        return steady([]{ return bool(READ(RMR_X1P_DECK_PIN)); });
      }
    }

    static void emitter(const bool on) { OUT_WRITE(RMR_X1P_EMITTER_PIN, on == bool(X1P_EMITTER_ON)); }
    static void wait(const uint16_t ms) { safe_delay(ms); }
    static void settle() { planner.synchronize(); }

    static float pos(const Axis ax) { return planner.get_axis_position_mm(marlinAxis(ax)); }

    static bool start(const Axis ax, const float target, const float feed) {
      planner.synchronize();                        // the start position is final, and a quick stop is over
      abce_pos_t to = planner.get_axis_positions_mm();
      to[marlinAxis(ax)] = target;
      #if HAS_DIST_MM_ARG
        const xyze_float_t cart_dist_mm{0};
      #endif
      return planner.buffer_segment(to OPTARG(HAS_DIST_MM_ARG, cart_dist_mm), feed, active_extruder);
    }

    static bool moving() {
      if (planner.busy()) idle();
      if (planner.busy()) return true;
      LOOP_NUM_AXES(i) if (i == I_AXIS || i == U_AXIS) current_position[i] = planner.get_axis_position_mm(AxisEnum(i));
      return false;
    }

    static void halt() {
      halting = true;
      quickstop_stepper();                          // also waits until the planner takes moves again (1 s)
      halting = false;
    }

    static void place(const Axis ax, const float at) {
      planner.synchronize();
      const AxisEnum axis = marlinAxis(ax);
      abce_pos_t now = planner.get_axis_positions_mm();
      now[axis] = at;
      planner.set_machine_position_mm(now);
      current_position[axis] = at;
      #if HAS_POSITION_SHIFT
        position_shift[axis] = 0;                   // drop a G92 shift, as a home does
        update_workspace_offset(axis);
      #endif
    }

    // Where the head really is, not where the last line wanted it to go
    static bool headUp() {
      return axis_was_homed(Z_AXIS) && axis_is_trusted(Z_AXIS)
          && planner.get_axis_position_mm(Z_AXIS) <= float(X1P_HEAD_UP_Z) + Tol;
    }

    static bool powered() { return steady([]{ return motor_power::ok(); }); }
    static bool scaled() {
      constexpr float want[] = DEFAULT_AXIS_STEPS_PER_UNIT;
      return near(planner.settings.axis_steps_per_mm[I_AXIS], want[I_AXIS], 0.005f)
          && near(planner.settings.axis_steps_per_mm[U_AXIS], want[U_AXIS], 0.005f);
    }
    static bool trusted(const Axis ax) { return axis_was_homed(marlinAxis(ax)) && axis_is_trusted(marlinAxis(ax)); }
    static void setHomed(const Axis ax) { set_axis_homed(marlinAxis(ax)); set_axis_trusted(marlinAxis(ax)); }
    static void unhome() { set_axis_never_homed(I_AXIS); set_axis_never_homed(U_AXIS); }

    static bool stopSeen() { return stopFlag || emergency_parser.stops.pending(); }
    static bool lossSeen() { return motor_power::loss_count() != lossesKnown; }
    static void forget()   { stopFlag = false; lossesKnown = motor_power::loss_count(); }
  };

  static Tower<Machine> tower;                      // zeroed at reset: not homed, not locked

  // Marlin's endstop code must not stop a tower move. G28 needs it on again for the axes after the tower.
  struct EndstopsOff {
    const bool inG28;
    EndstopsOff(const bool g28=false) : inG28(g28) { endstops.enable(false); }
    ~EndstopsOff() { endstops.hit_on_purpose(); if (inG28) endstops.enable(true); else endstops.not_homing(); }
  };

  // The texts. None may hold a word that another rule of the pages looks for (gotcha 17): ui/tests/x1p-lock.test.mjs.
  static FSTR_P text(const Why w) {
    switch (w) {
      case FINE:                 return F("none");
      case LOCKED:               return F("the tower is locked");
      case NOT_HOMED:            return F("the tower is not homed: G28 U A");
      case HEAD_LOW:             return F("Z is not homed, or the head is down");
      case NO_POWER:             return F("pin 43 sees no contactor");
      case WRONG_SCALE:          return F("M92 changed the steps of A or U: reset the board");
      case BAD_WORD:             return F("give 0 or 1: M762 E, M762 T, M761 L");
      case NAME_BOTH:            return F("locked: name both, G28 U A");
      case FORK_FIRST:           return F("the fork is not home: G28 U A");
      case PUSH_FORK:            return F("the fork is not home: press the E-stop button on the machine, clear the deck, then push it until both switches close");
      case DECK_FULL:            return F("the deck is not empty, or its light is out: press the E-stop button on the machine, then look");
      case ONE_AXIS:             return F("A or U alone on its line");
      case OUT_OF_RANGE:         return F("outside the tower's limits");
      case FORK_IS_OUT:          return F("the fork is not home: G1 U0");
      case NO_SLOT_HEIGHT:       return F("the elevator stands at no slot: M762 T1 lets the fork in anywhere");
      case BAD_SLOT:             return F("S1 to S16");
      case NOT_TAUGHT:           return F("slots 1 and 16 are not taught: RMR_X1P_TAUGHT");
      case NO_SENSOR:            return F("no deck sensor: RMR_X1P_SENSOR");
      case NO_PICK_SEEN:         return F("no M762 E1 since the last M760; a set that was never picked up: look, then M761 S<n> L1");
      case NOT_TAKEN:            return F("no set from this slot is out: look at the deck and at it, then M761 S<n> L1");
      case SET_OUT:              return F("a set is still out: put it back, or if the head and the deck hold none, G28 U A");
      case DOWN_UNHOMED:         return F("no way down before X and Z are homed");
      case RIGHT_UNHOMED:        return F("no way right before Z is homed; near the syringe look first: run sheet, rule 13");
      case DOWN_IN_TEACH:        return F("no way down in teach mode or with the fork out");
      case OVER_TOWER:           return F("head over the tower: keep Z up");
      case NOT_READY:            return F("no way down: the tower is not at the handover");
      case ONLY_Z:               return F("head down at the handover: only Z may move");
      case STOP:                 return F("a Stop");
      case POWER_LOST:           return F("the motors lost their power");
      case MOVED_SHORT:          return F("a move ended short");
      case COUNT_CHANGED:        return F("the position changed between two moves");
      case HEAD_CAME_DOWN:       return F("Z is no longer up");
      case FORK_NOT_HOME:        return F("fork switches: not at home");
      case FORK_DID_NOT_LEAVE:   return F("fork switches: it did not leave home");
      case FORK_LOST:            return F("fork switches: B is closed where it must be open");
      case FORK_NOT_BACK:        return F("fork switches: it did not come home");
      case FORK_NOT_IN:          return F("fork switches: not fully in the rack");
      case FORK_STEPS_IN:        return F("fork lost steps: B did not close at its place on the way in");
      case FORK_STEPS_BACK:      return F("fork lost steps: A did not close at its place on the way back");
      case FORK_NO_EDGE:         return F("fork home: switch A did not open for good");
      case FORK_B_FIRST:         return F("fork home: switch B opened before switch A");
      case FORK_B_TOGETHER:      return F("fork home: A and B opened together, a short between their wires");
      case FORK_B_STUCK:         return F("fork home: switch B did not open after switch A");
      case ELEVATOR_NO_SWITCH:   return F("elevator home: its switch never closed");
      case ELEVATOR_SWITCH_STUCK:return F("elevator home: its switch never opened");
      case ELEVATOR_TWO_EDGES:   return F("elevator home: its switch closed at two heights");
      case ELEVATOR_SWITCH_EARLY:return F("elevator: its home switch is closed too high up");
      case ELEVATOR_STEPS:       return F("elevator lost steps: its home switch closed at a wrong height");
      case ELEVATOR_NOT_DOWN:    return F("elevator check: no home switch at home: lost steps, or its wire is broken");
      case RECEIVER_BROKEN:      return F("deck sensor: it sees light with the light off");
      case DECK_NOT_EMPTY:       return F("the deck is not empty, or its light is out");
      case NO_SET:               return F("no set on the deck");
      case SET_STAYED:           return F("the set is still on the deck, or its light is out");
      case LEFT_ON_DECK:         return F("something is on the deck with the fork in the rack, or its light is out");
      default:                   return F("?");
    }
  }

  // One line, on which both pages halt a program. Always the letter A, also for the fork: one text to know.
  static bool refuse(const Why w) {
    if (w == FINE) return false;
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Move refused: A not referenced (X1P ");
    if (w == LOCKED || w >= FirstFault) {
      SERIAL_ECHOPGM("locked: ");
      SERIAL_ECHOF(text(tower.locked));
      SERIAL_ECHOPGM("; look, then G28 U A");
    }
    else {
      SERIAL_ECHOF(text(w));
      if (w == NOT_TAKEN || w == SET_OUT) SERIAL_ECHOPGM("; out=", int(tower.out));
    }
    SERIAL_ECHOLNPGM(")");
    return true;
  }

  static void said(FSTR_P const what, const long slot) {
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("RMR_X1P_OK: ");
    SERIAL_ECHOF(what);
    SERIAL_ECHOLNPGM(" S", slot);
  }

  void stopped() { if (!halting) stopFlag = true; }

  // Where the next move starts: see syringe_guard.cpp
  static float startPos(const AxisEnum axis) {
    const float cur = current_position[axis], planned = planner.position[axis] * planner.mm_per_step[axis];
    return ABS(planned - cur) > 0.05f ? planned : cur;
  }

  // After a motor-power loss, until the home that ends it: the way out of #404 may still be needed, or the
  // head could only be freed by hand. G0_G1.cpp tests the way itself. X must be known: the tower stands
  // right of X1P_HEAD_X, and a low head must not be driven in there.
  static bool wayOutOpen() {
    return motor_power::needs_rehome() && motor_power::ok() && xKnown && lossesSynced == motor_power::loss_count();
  }

  // The loss dropped the queue, and Marlin still believes in the last target it had queued. Where the axes
  // stopped is in the steppers' counts. Taken before the next command, because a G28 of any axis would
  // overwrite them.
  void nextCommand() {
    if (lossesSynced != motor_power::loss_count()) {
      planner.synchronize();                        // about 1 s, until the planner takes moves again
      lossesSynced = motor_power::loss_count();
      set_current_from_steppers_for_axis(ALL_AXES_ENUM);
      sync_plan_position();
      if (xHoming) xKnown = false;
    }
    else if (axis_was_homed(X_AXIS)) xKnown = true;
    xHoming = parser.is_command('G', 28) && (parser.seen_test('X') || !parser.seen_axis());
  }

  bool refusesLine() {
    tower.refresh();
    if (!tower.locked) return false;
    if (tower.locked == POWER_LOST && wayOutOpen() && !parser.seen_test('Z') && !parser.seen_test(AXIS4_NAME) && !parser.seen_test(AXIS6_NAME)
        && !parser.seen_test(AXIS7_NAME)) return false;
    return refuse(LOCKED);
  }

  bool saysLocked() { return tower.locked && refuse(LOCKED); }
  void badWord() { refuse(BAD_WORD); }

  bool endsLine() {
    const bool a = parser.seen_test(AXIS4_NAME), u = parser.seen_test(AXIS7_NAME);
    if (a || u) {
      if ((a && u) || parser.seen_test('X') || parser.seen_test('Y') || parser.seen_test('Z')
          || parser.seen_test(AXIS5_NAME) || parser.seen_test(AXIS6_NAME)) return refuse(ONE_AXIS);
      const Axis ax = a ? ELEVATOR : FORK;
      const float target = destination[marlinAxis(ax)];
      float feed = a ? float(X1P_A_FEED) : float(X1P_U_FEED);
      if (!RMR_X1P_TAUGHT || tower.teach) feed *= 0.1f;
      NOMORE(feed, feedrate_mm_s);
      EndstopsOff off;
      refuse(tower.jog(ax, target, feed));
      return true;                                  // done here, or refused
    }

    xyz_pos_t to = destination, from;
    apply_motion_limits(to);                        // what the planner will get
    // A Stop counts in whole motor steps, so an axis at its limit can read up to a step outside it. The start
    // then counts as on the limit, or a plain Z line would read as a move of that axis too (as in syringe_guard.cpp).
    LOOP_NUM_AXES(i) from[i] = startPos(AxisEnum(i));
    xyz_pos_t inside = from;
    apply_motion_limits(inside);
    LOOP_NUM_AXES(i) if (ABS(inside[i] - from[i]) <= 0.05f) from[i] = inside[i];
    const float p0[3] = { from.x, from.y, from.z }, p1[3] = { to.x, to.y, to.z };
    bool onlyZ = true;
    LOOP_NUM_AXES(i) if (i != Z_AXIS && ABS(to[i] - from[i]) > 0.001f) onlyZ = false;
    // While needs_rehome() holds, G0_G1.cpp has let only the way out of #404 come this far.
    // X lets go by itself after a while without a move, so "homed" must do for it.
    return refuse(tower.gantry(p0, p1, axis_was_homed(X_AXIS), axis_was_homed(Z_AXIS) && axis_is_trusted(Z_AXIS), wayOutOpen(), onlyZ));
  }

  void home(const bool doU, const bool doA) {
    EndstopsOff off(true);
    refuse(tower.home(doU, doA));
  }

  void take(const long slot) {
    EndstopsOff off;
    if (!refuse(tower.take(slot))) said(F("take"), slot);
  }

  void put(const long slot, const bool looked) {
    EndstopsOff off;
    if (!refuse(tower.put(slot, looked))) said(F("put"), slot);
  }

  void expect(const bool empty) { refuse(tower.expect(empty)); }

  void teach(const bool on) { refuse(tower.setTeach(on)); }

  // echo:RMR_X1P: A=327.850 U=0.000 homed=1 up=1 power=1 home=0 forkA=1 forkB=1 inB=130.80 backA=1.60 deck=set seen=0 out=3 teach=0 lock=none
  void report() {
    Machine::settle();
    tower.refresh();
    const auto flag = [](FSTR_P const name, const bool v) { SERIAL_ECHOF(name); SERIAL_CHAR(v ? '1' : '0'); };
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("RMR_X1P: A=");
    SERIAL_ECHO_F(Machine::pos(ELEVATOR), 3);
    SERIAL_ECHOPGM(" U=");
    SERIAL_ECHO_F(Machine::pos(FORK), 3);
    flag(F(" homed="), tower.homed());
    flag(F(" up="), Machine::headUp());
    flag(F(" power="), Machine::powered());
    flag(F(" home="), tower.closed(IN_A_HOME));
    flag(F(" forkA="), tower.closed(IN_FORK_A));
    flag(F(" forkB="), tower.closed(IN_FORK_B));
    SERIAL_ECHOPGM(" inB=");
    SERIAL_ECHO_F(tower.shutAt[0], 2);
    SERIAL_ECHOPGM(" backA=");
    SERIAL_ECHO_F(tower.shutAt[1], 2);
    SERIAL_ECHOPGM(" deck=");
    switch (tower.deck()) {
      case DECK_EMPTY: SERIAL_ECHOPGM("empty"); break;
      case DECK_SET:   SERIAL_ECHOPGM("set"); break;
      default:         SERIAL_ECHOPGM("broken"); break;
    }
    flag(F(" seen="), tower.pickSeen);
    SERIAL_ECHOPGM(" out=", int(tower.out));
    flag(F(" teach="), tower.teach);
    SERIAL_ECHOPGM(" lock=");
    SERIAL_ECHOF(text(tower.locked));
    SERIAL_EOL();
  }

} // namespace x1p_tower

#endif // RMR_X1P_TOWER
