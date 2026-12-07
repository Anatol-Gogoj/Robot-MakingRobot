/**
 * Robot-Making Robot: storage towers on U and I (issue #393). See rmr_towers.h and the
 * RMR_STORAGE_TOWERS block in Configuration_adv.h.
 *
 * Home (G28 U, G28 A), the owner's rule of 2026-12-05 and ADR-0034:
 *   1. Lower the tower (-U lowers column A and raises column B; -A lowers column C) at
 *      RMR_TOWER_CLEAR_FEED, at most RMR_LOWER_MAX_U (6.35) or RMR_LOWER_MAX_I (6.15), until the
 *      stack-top beam has read clear over a continuous lowering of at least the clear run
 *      (RMR_CLEAR_RUN_U 2.600, RMR_CLEAR_RUN_I 1.000). A shorter clear reading is the gap between two
 *      stacked items, not the stack's top. The bound is TripBelowPick + the beam's half band +
 *      ClearRun + 1.0: a stack top never stands above its pick face (storage operating rule), so from
 *      there the beam is clear after TripBelowPick + the half band. The beam pin is polled from this
 *      loop, which calls idle(); a poll gap over RMR_TOWER_SAMPLE_GAP_MS restarts the run, so the run
 *      is only ever counted over dense samples. The endstops are on during G28, so while U lowers a
 *      beam B (U_MIN) trip stops it at once in the stepper ISR. The lowering is a planner move that
 *      does not touch the soft endstops (the axis is not referenced, so they mean nothing yet).
 *   2. homeaxis(): one approach toward the beam (HOMING_BUMP_MM 0 for U and I, so no back-off and no
 *      re-approach), bounded to one stroke (the motion.cpp patch). A tower accepts a trip only in this
 *      approach, after the clear run.
 * Failures (firmware lead, 2026-12-07): kill() only where the hardware may have hit something.
 *   - "echo:Home refused: <U|A> <reason> (<what to do>)", the axis left unhomed, G28 going on with the
 *     other axes it names: beam B broken before the U lowering, beam B tripping during it, no clear run
 *     within the bound, a lowering the planner did not take.
 *   - kill(): an approach with no trip in a stroke (ends at the top stop: an empty C, a cut receiver
 *     lead that reads clear), through VALIDATE_HOMING_ENDSTOPS; a motor-power loss during the lowering
 *     ("echo:Tower home failed: <U|A> motor power lost", gotcha 2 and 16); a lowering stopped short by
 *     M410 ("... lowering stopped early (M410)"), as stock Marlin kills an M410 in any homing move.
 */

#include "../inc/MarlinConfig.h"

#if ENABLED(RMR_STORAGE_TOWERS)

#include "rmr_towers.h"

#include "../MarlinCore.h"
#include "../gcode/parser.h"
#include "../module/endstops.h"
#include "../module/motion.h"
#include "../module/planner.h"
#include "../module/stepper.h"
#include "../lcd/marlinui.h"

#if ENABLED(MOTOR_POWER_SENSE)
  #include "motor_power.h"
#endif

#if !HAS_U_AXIS || !HAS_I_AXIS
  #error "RMR_STORAGE_TOWERS needs the U axis (library tower) and the I axis (cartridge tower)."
#endif
#if !(defined(U_MAX_PIN) && U_MAX_PIN == 57 && defined(U_MIN_PIN) && U_MIN_PIN == 58 && I_MAX_PIN == 15)
  #error "RMR_STORAGE_TOWERS: the beams are A on pin 57 (U_MAX), B on pin 58 (U_MIN), CB1 on pin 15 (I_MAX)."
#endif
#if !ALL(USE_UMAX_PLUG, USE_UMIN_PLUG, USE_IMAX_PLUG)
  #error "RMR_STORAGE_TOWERS needs USE_UMAX_PLUG, USE_UMIN_PLUG and USE_IMAX_PLUG."
#endif
#if U_HOME_DIR != 1 || I_HOME_DIR != 1
  #error "RMR_STORAGE_TOWERS: both towers home to MAX (beam A, CB1)."
#endif
static_assert(U_MAX_ENDSTOP_INVERTING && U_MIN_ENDSTOP_INVERTING && I_MAX_ENDSTOP_INVERTING,
              "RMR_STORAGE_TOWERS: a broken beam pulls its pin LOW, so its endstop must be inverting (ADR-0033).");
static_assert(U_MIN_POS == 0 && I_MIN_POS == 0, "RMR_STORAGE_TOWERS: the pad frame starts at 0.");
static_assert((U_MAX_POS) - (RMR_TRAVEL_U) < 0.0005 && (RMR_TRAVEL_U) - (U_MAX_POS) < 0.0005,
              "RMR_STORAGE_TOWERS: U_MAX_POS must be RMR_TRAVEL_U (Travel U).");
static_assert((I_MAX_POS) - (RMR_TRAVEL_I) < 0.0005 && (RMR_TRAVEL_I) - (I_MAX_POS) < 0.0005,
              "RMR_STORAGE_TOWERS: I_MAX_POS must be RMR_TRAVEL_I (Travel I).");
static_assert(RMR_CLEAR_RUN_U > 0 && RMR_CLEAR_RUN_I > 0 && RMR_TOWER_CLEAR_FEED > 0 && RMR_TOWER_SAMPLE_GAP_MS > 0,
              "RMR_STORAGE_TOWERS: the clear-run settings must be positive.");

namespace rmr_towers {

  struct Tower {
    bool homeValid;     // a G28 of this axis completed (with the homed bit: since the last reset or loss)
    bool ref;           // an M758 was accepted after that home
    bool moved;         // a G0/G1 with this tower's word was accepted since the home
    int32_t count;      // stepper count at the end of the home or the last accepted M758
  };
  static Tower towers[2];   // [0] = U (library), [1] = I (cartridge); zeroed at reset

  static Tower &of(const AxisEnum axis) { return towers[axis == U_AXIS ? 0 : 1]; }
  static char letter(const AxisEnum axis) { return axis == U_AXIS ? AXIS7_NAME : AXIS4_NAME; }

  // The stack-top beam each tower homes on: LOW = broken (open-collector receiver, ADR-0033).
  static bool topBeamBroken(const AxisEnum axis) {
    return axis == U_AXIS ? (READ(U_MAX_PIN) == LOW) : (READ(I_MAX_PIN) == LOW);
  }

  // A failure where the hardware may have hit something: one line, then kill(), as a failed home does.
  static void failHome(const AxisEnum axis, FSTR_P const why) {
    endstops.hit_on_purpose();
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Tower home failed: ");
    SERIAL_CHAR(letter(axis));
    SERIAL_CHAR(' ');
    SERIAL_ECHOLNF(why);
    kill(GET_TEXT_F(MSG_KILL_HOMING_FAILED));
  }

  // A controlled stop that cannot have hit anything (firmware lead, 2026-12-07): the axis is left
  // unhomed, so M758 and every U (A) move stay refused, and G28 goes on with the other axes it names,
  // as G28_LID_HELD does. One line: "echo:Home refused: <U|A> <reason> (<what to do>)".
  // within: the lowering bound, printed as " within <mm> mm" after the reason when given.
  static void refuseHome(const AxisEnum axis, FSTR_P const why, FSTR_P const todo, const float within=NAN) {
    endstops.hit_on_purpose();
    set_axis_never_homed(axis);
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Home refused: ");
    SERIAL_CHAR(letter(axis));
    SERIAL_CHAR(' ');
    SERIAL_ECHOF(why);
    if (!isnan(within)) { SERIAL_ECHOPGM(" within "); SERIAL_ECHO_F(within, 2); SERIAL_ECHOPGM(" mm"); }
    SERIAL_ECHOPGM(" (");
    SERIAL_ECHOF(todo);
    SERIAL_ECHOLNPGM(")");
  }

  bool referenced(const AxisEnum axis) {
    const Tower &t = of(axis);
    return t.homeValid && t.ref && axis_was_homed(axis);
  }

  void home(const AxisEnum axis) {
    Tower &t = of(axis);
    t.homeValid = t.ref = t.moved = false;   // a new home voids the count until the next M758

    const bool isU = axis == U_AXIS;
    const float bound = isU ? float(RMR_LOWER_MAX_U) : float(RMR_LOWER_MAX_I),
                clearRun = isU ? float(RMR_CLEAR_RUN_U) : float(RMR_CLEAR_RUN_I);

    #if ENABLED(MOTOR_POWER_SENSE)
      const uint16_t lossesBefore = motor_power::loss_count();
    #endif

    planner.synchronize();                      // a quick stop just before would drop the segment
    endstops.hit_on_purpose();

    // Beam B broken before the lowering: -U would raise column B's top further. Nothing has moved, and
    // the state is normal (column B left at its pick height before a reset).
    if (isU && READ(U_MIN_PIN) == LOW)
      return refuseHome(axis, F("beam B broken"), F("lift column B's top mask, then G28 U"));

    // 1. One lowering move of RMR_LOWER_MAX_U (_I), in the frame do_homing_move() uses (axis set to 0).
    //    The bound holds because a stack top never stands above its pick face (storage operating rule):
    //    from there the beam reads clear after TripBelowPick + the half band, and the run needs ClearRun.
    abce_pos_t target = planner.get_axis_positions_mm();
    target[axis] = 0;
    planner.set_machine_position_mm(target);
    target[axis] = -bound;
    #if HAS_DIST_MM_ARG
      const xyze_float_t cart_dist_mm{0};
    #endif
    if (!planner.buffer_segment(target OPTARG(HAS_DIST_MM_ARG, cart_dist_mm), RMR_TOWER_CLEAR_FEED, active_extruder))
      return refuseHome(axis, F("lowering not queued"), isU ? F("send G28 U again") : F("send G28 A again"));

    bool found = false;
    float runStart = NAN;                       // where the current clear run began (axis frame, mm)
    millis_t lastSample = millis();
    auto sample = [&]{
      const millis_t now = millis();
      const float pos = planner.get_axis_position_mm(axis);
      const bool broken = topBeamBroken(axis);
      if (broken || now - lastSample > millis_t(RMR_TOWER_SAMPLE_GAP_MS)) runStart = NAN;
      lastSample = now;
      if (!broken) {
        if (isnan(runStart)) runStart = pos;
        else if (runStart - pos >= clearRun) found = true;
      }
    };
    while (!found && planner.busy()) { idle(); sample(); }
    if (found) quickstop_stepper();             // stop the lowering here; current_position from the steppers
    else {
      planner.synchronize();
      sample();                                 // one last sample at the end of the bound
      set_current_from_steppers_for_axis(axis); // keep current_position true for the rest of G28
      sync_plan_position();
    }
    const float lowered = -planner.get_axis_position_mm(axis);

    #if ENABLED(MOTOR_POWER_SENSE)
      // A loss has already unhomed every axis and stopped the planner; homing on would end in
      // clear_rehome() with the other axes unhomed. Kill, as G28 does across its lid check (gotcha 2, 16).
      if (motor_power::loss_count() != lossesBefore) failHome(axis, F("motor power lost"));
    #endif

    if (!found) {
      if (isU && (TEST(endstops.trigger_state(), U_MIN) || READ(U_MIN_PIN) == LOW))
        return refuseHome(axis, F("beam B tripped while lowering"), F("lift column B's top mask, then G28 U"));
      // Stopped short by something else: M410 (the sequencer's Stop). Kill, as stock Marlin does for an
      // M410 in any homing move (VALIDATE_HOMING_ENDSTOPS): refusing would let G28 go on homing the
      // other axes it names after the operator asked for a stop.
      if (lowered < bound - 0.05f) failHome(axis, F("lowering stopped early (M410)"));
      return refuseHome(axis, isU ? F("beam A never read clear") : F("beam CB1 never read clear"),
                        F("dark emitter, or a stack above its pick face: check M757, recount"), bound);
    }
    endstops.hit_on_purpose();                  // a stale hit would pass the approach's validation

    // 2. One approach to the trip (no bump), bounded to one stroke. A tower accepts a trip only here,
    //    after the clear run. No trip in a stroke (an empty C, a cut receiver lead that reads clear)
    //    ends at the top stop: VALIDATE_HOMING_ENDSTOPS kills it, as every failed home.
    homeaxis(axis);

    t.count = stepper.position(axis);           // homeaxis() synced the planner: no block is queued
    t.homeValid = true;
  }

  bool refusesMove() {
    const bool u = parser.seen_test(AXIS7_NAME), a = parser.seen_test(AXIS4_NAME);
    if (u && !referenced(U_AXIS)) {
      SERIAL_ECHO_MSG("Move refused: U not referenced (G28 U, then M758 U<n>)");
      return true;
    }
    if (a && !referenced(I_AXIS)) {
      SERIAL_ECHO_MSG("Move refused: A not referenced (G28 A, then M758 A<n>)");
      return true;
    }
    // The line goes on (a later gate may still refuse it). Count it as a move of the tower either way:
    // a tower moved away and back to the same step count has still moved (picks change the stack), so
    // M758 must refuse until the next home.
    if (u) of(U_AXIS).moved = true;
    if (a) of(I_AXIS).moved = true;
    return false;
  }

  static void refuse(const AxisEnum axis, FSTR_P const why) {
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Stack refused: ");
    SERIAL_ECHOF(why);
    SERIAL_EOL();
    UNUSED(axis);
  }

  void setStack(const AxisEnum axis, const float value) {
    const bool isU = axis == U_AXIS;
    Tower &t = of(axis);

    planner.synchronize();                      // the stepper count is final only with nothing queued

    if (!t.homeValid || !axis_was_homed(axis))
      return refuse(axis, isU ? F("not homed (G28 U)") : F("not homed (G28 A)"));
    // Moved: a G0/G1 with the tower's word since the home (refusesMove()), or any change of its stepper
    // count by another path (M92 rescales the count without motion: a safe, false refusal).
    if (t.moved || stepper.position(axis) != t.count)
      return refuse(axis, isU ? F("moved since home (G28 U)") : F("moved since home (G28 A)"));

    const int16_t lo = isU ? 0 : 1, hi = isU ? RMR_HOME_MAX_U : RMR_HOME_MAX_I;
    const long n = isnan(value) ? -1 : lroundf(value);
    if (isnan(value) || ABS(value - float(n)) > 0.0001f || n < lo || n > hi)
      return refuse(axis, isU ? F("count out of range 0..43") : F("count out of range 1..41"));

    const float pos = isU
      ? (n == 0 ? float(RMR_EMPTY_TRIP_U) : float(RMR_TRAVEL_U) - n * float(RMR_BARE_PITCH) - float(RMR_TRIP_BELOW_PICK_A))
      : float(RMR_TRAVEL_I) - (n - 1) * float(RMR_CART_PITCH) - float(RMR_TRIP_BELOW_PICK_C);

    current_position[axis] = pos;               // the native (pad) frame; never G92
    #if HAS_POSITION_SHIFT
      position_shift[axis] = 0;                 // drop a G92 shift on this axis, as a home does
      update_workspace_offset(axis);
    #endif
    sync_plan_position();                       // nothing queued: the stepper count is set at once
    t.count = stepper.position(axis);
    t.ref = true;

    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("RMR_STACK: axis=");
    SERIAL_CHAR(letter(axis));
    SERIAL_ECHOPGM(" n=");
    SERIAL_ECHO(int(n));
    SERIAL_ECHOPGM(" pos=");
    SERIAL_ECHO_F(pos, 3);
    SERIAL_EOL();
  }

} // namespace rmr_towers

#endif // RMR_STORAGE_TOWERS
