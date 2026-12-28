/**
 * syringe_guard.cpp - RMR syringe guard (issues #568, #636)
 *
 * See syringe_guard.h. The path test is syringe_guard_core.h; this file reads the position and
 * the homed flags and prints the refusals.
 *
 * Homed, not trusted: X and Y are released after 120 s of idle (DISABLE_IDLE_X/Y), which untrusts
 * them, and every long cure would otherwise lock the sequences. So a gantry pushed by hand with
 * its drivers off is not seen, nor is a syringe turned down by hand after M18/M84, nor a move
 * that an E-stop cut short while pin 43 is unwired (gotcha 16). After each of them reset the board, so
 * that it knows that it does not know the place, and look at the head before the G28, which lifts it:
 * with Gripper-B and the syringe at today's place Y must stand at RMR_RAILS_Y or less by then, pushed
 * back by hand if need be (#636).
 */
#include "../inc/MarlinConfig.h"

#if ENABLED(RMR_SYRINGE_GUARD)

#if !HAS_J_AXIS
  #error "RMR_SYRINGE_GUARD needs the J axis (B, syringe height)."
#endif
#if X_HOME_DIR > 0 || Y_HOME_DIR > 0 || J_HOME_DIR > 0
  #error "RMR_SYRINGE_GUARD expects X, Y and J (B) to home to their minimum."
#endif
#if DISABLED(HOME_Y_BEFORE_X) || ENABLED(QUICK_HOME)
  #error "RMR_SYRINGE_GUARD needs G28 to home Y before X (HOME_Y_BEFORE_X on, QUICK_HOME off)."
#endif
#if ANY(ARC_SUPPORT, BEZIER_CURVE_SUPPORT) || defined(G38_PROBE_TARGET) || SAVED_POSITIONS
  #error "RMR_SYRINGE_GUARD tests only G0/G1: G2, G3, G5, G38 and G61 would bypass it."
#endif
#if ENABLED(NO_WORKSPACE_OFFSETS)
  #error "RMR_SYRINGE_GUARD works in native coordinates; with NO_WORKSPACE_OFFSETS a G92 would shift them."
#endif

#include "syringe_guard.h"
#include "syringe_guard_core.h"
#include "../module/motion.h"
#include "../module/planner.h"

namespace syringe_guard {

  #if ENABLED(RMR_SYRINGE_RAILS)
    static_assert(float(RMR_RAILS_Y) >= float(Y_MIN_POS) + float(RMR_SYRINGE_REAR_TOL),
      "RMR_RAILS_Y must lie in front of the place where Y homes, or the head could never leave the rails region (the adapter of issue #542 needs the syringe at its new place).");
  #endif

  // Where the next move starts. That is current_position, except where a planner stop (a Z crash, a
  // motor-power loss) left it at a target that was never reached, or never queued. The next move is
  // planned from planner.position, so beyond a rounding to one step the planner is right.
  static float startPos(const AxisEnum axis) {
    const float cur = current_position[axis],
                planned = planner.position[axis] * planner.mm_per_step[axis];
    return ABS(planned - cur) > 0.05f ? planned : cur;
  }

  // The start and the end of a move, as the path test takes them: (X, Y, B, Z).
  // The planner moves to the clamped destination, so that is the end. A Stop (M410) counts the position in
  // whole motor steps, so an axis at its limit can then read up to a step outside it: Y 29.995 with a
  // minimum of 30. The clamp would lift the target of every next move to 30, and a move to the right would
  // read as one of Y to the front too. So the start goes through the same limits (#636), but only where
  // that moves it by a rounding. A start further outside stays as it is: that is a real move.
  static void ends(const xyze_pos_t &dest, xyz_pos_t &start, xyz_pos_t &target, float p0[4], float p1[4]) {
    target = dest;
    apply_motion_limits(target);
    LOOP_NUM_AXES(i) start[i] = startPos(AxisEnum(i));
    xyz_pos_t inside = start;
    apply_motion_limits(inside);
    LOOP_NUM_AXES(i) if (ABS(inside[i] - start[i]) <= 0.05f) start[i] = inside[i];
    p0[0] = start.x;  p0[1] = start.y;  p0[2] = start.j;  p0[3] = start.z;
    p1[0] = target.x; p1[1] = target.y; p1[2] = target.j; p1[3] = target.z;
  }

  bool refusesMove(const xyze_pos_t &dest) {
    xyz_pos_t start, target;
    float p0[4], p1[4];
    ends(dest, start, target, p0, p1);
    const bool homed = axis_was_homed(X_AXIS) && axis_was_homed(Y_AXIS) && axis_was_homed(J_AXIS);

    #if ENABLED(RMR_SYRINGE_GUARD_TIMING)
      const uint32_t us0 = micros();
    #endif
    const syringe_core::Result r = syringe_core::test(p0, p1, homed, axis_was_homed(Z_AXIS));
    #if ENABLED(RMR_SYRINGE_GUARD_TIMING)
      SERIAL_ECHO_MSG("syringe guard us: ", micros() - us0);
    #endif

    if (r == syringe_core::ALLOWED) return false;

    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Move refused: syringe guard, ");
    if (r == syringe_core::NOT_HOMED)
      SERIAL_ECHOLNPGM("X, Y or B not homed (G28; until then no X-, Y+ or B+)");
    #if ENABLED(RMR_SYRINGE_RAILS)
      else if (r == syringe_core::Z_NOT_HOMED)
        SERIAL_ECHOLNPGM("Z not homed (look first; until then only Y back and B up)");
      else if (r == syringe_core::RAILS)
        SERIAL_ECHOLNPGM("rails (left of X " STRINGIFY(RMR_SYRINGE_SIDE_X) " and in front of Y " STRINGIFY(RMR_RAILS_Y) " Z must be " STRINGIFY(RMR_RAILS_Z) " or more; way out: Z to " STRINGIFY(RMR_RAILS_Z) ", Y back to " STRINGIFY(RMR_RAILS_Y) ", then up)");
    #endif
    else {
      if (r == syringe_core::BEAM)        SERIAL_ECHOPGM("beam");
      else if (r == syringe_core::COLUMN) SERIAL_ECHOPGM("column");
      else                                SERIAL_ECHOPGM("head");
      // No side is known here, so the order is only the one to try: up, back, right.
      SERIAL_ECHOLNPGM(" (look first; then B to 0, Y back, X right)");
    }
    return true;
  }

  bool isWayOut(const xyze_pos_t &dest) {
    // The syringe goes up to its switch first (G28 B). That is also what tells an operator who looked from
    // a line sent before the E-stop: the serial buffer keeps up to 127 bytes across a power loss.
    if (!axis_was_homed(J_AXIS)) return false;
    xyz_pos_t start, target;
    float p0[4], p1[4];
    ends(dest, start, target, p0, p1);
    LOOP_NUM_AXES(i)
      if (i != X_AXIS && i != Y_AXIS && i != J_AXIS && ABS(target[i] - start[i]) > 0.001f) return false;
    // false: the rule before X, Y and B are homed. With the syringe's rails above the chuck X to the right
    // passes only once Z has homed too (#636).
    return syringe_core::test(p0, p1, false, axis_was_homed(Z_AXIS)) == syringe_core::ALLOWED;
  }

  bool refusesXHome() {
    const syringe_core::XHome r = syringe_core::xHome(
      startPos(Y_AXIS), base_home_pos(Y_AXIS), axis_was_homed(Y_AXIS),
      startPos(J_AXIS), axis_was_homed(J_AXIS)
    );
    if (r == syringe_core::X_MAY_HOME) return false;
    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Home refused: X needs Y at its rear stop and B up (");
    switch (r) {
      case syringe_core::Y_NOT_HOMED: SERIAL_ECHOPGM("Y not homed"); break;
      case syringe_core::Y_NOT_REAR:  SERIAL_ECHOPGM("Y not at the rear"); break;
      case syringe_core::B_NOT_HOMED: SERIAL_ECHOPGM("B not homed"); break;
      default:                        SERIAL_ECHOPGM("B down"); break;
    }
    SERIAL_ECHOLNPGM("; look first, then G28 X Y B)");
    return true;
  }

  bool refusesHome() {
    #if ENABLED(RMR_SYRINGE_RAILS)
      // Only a position the board knows. After a reset or a motor-power loss it cannot tell, and the pages ask.
      if (axis_was_homed(X_AXIS) && axis_was_homed(Y_AXIS) && syringe_core::underRails(startPos(X_AXIS), startPos(Y_AXIS))) {
        SERIAL_ECHO_START();
        SERIAL_ECHOPGM("Home refused: head under the syringe rails");
        if (axis_was_homed(Z_AXIS))
          SERIAL_ECHOLNPGM(" (way out: Z to " STRINGIFY(RMR_RAILS_Z) ", then Y back to " STRINGIFY(RMR_RAILS_Y) " or less, then G28)");
        else   // a Z crash stop unhomed Z: every move is refused until a G28, and that would lift the head
          SERIAL_ECHOLNPGM(", Z unknown (motor power off, push Y back by hand to " STRINGIFY(RMR_RAILS_Y) " or less, then reset the board)");
        return true;
      }
    #endif
    return false;
  }

} // namespace syringe_guard

#endif // RMR_SYRINGE_GUARD
