/**
 * syringe_guard.cpp - RMR syringe guard (issue #568)
 *
 * See syringe_guard.h. The path test is syringe_guard_core.h; this file reads the position and
 * the homed flags and prints the refusals.
 *
 * Homed, not trusted: X and Y are released after 120 s of idle (DISABLE_IDLE_X/Y), which untrusts
 * them, and every long cure would otherwise lock the sequences. So a gantry pushed by hand with
 * its drivers off is not seen, nor is a syringe turned down by hand after M18/M84, nor a move
 * that an E-stop cut short while pin 43 is unwired (gotcha 16). Send G28 after each of them.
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

  // Where the next move starts. That is current_position, except where a planner stop (a Z crash, a
  // motor-power loss) left it at a target that was never reached, or never queued. The next move is
  // planned from planner.position, so beyond a rounding to one step the planner is right.
  static float startPos(const AxisEnum axis) {
    const float cur = current_position[axis],
                planned = planner.position[axis] * planner.mm_per_step[axis];
    return ABS(planned - cur) > 0.05f ? planned : cur;
  }

  bool refusesMove(const xyze_pos_t &dest) {
    // The planner moves to the clamped destination, so test that.
    xyz_pos_t target = dest;
    apply_motion_limits(target);

    const float p0[3] = { startPos(X_AXIS), startPos(Y_AXIS), startPos(J_AXIS) },
                p1[3] = { target.x, target.y, target.j };
    const bool homed = axis_was_homed(X_AXIS) && axis_was_homed(Y_AXIS) && axis_was_homed(J_AXIS);

    #if ENABLED(RMR_SYRINGE_GUARD_TIMING)
      const uint32_t us0 = micros();
    #endif
    const syringe_core::Result r = syringe_core::test(p0, p1, homed);
    #if ENABLED(RMR_SYRINGE_GUARD_TIMING)
      SERIAL_ECHO_MSG("syringe guard us: ", micros() - us0);
    #endif

    if (r == syringe_core::ALLOWED) return false;

    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Move refused: syringe guard, ");
    if (r == syringe_core::NOT_HOMED)
      SERIAL_ECHOLNPGM("X, Y or B not homed (G28; until then no X-, Y+ or B+)");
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
    xyz_pos_t target = dest;
    apply_motion_limits(target);
    LOOP_NUM_AXES(i)
      if (i != X_AXIS && i != Y_AXIS && i != J_AXIS && ABS(target[i] - startPos(AxisEnum(i))) > 0.001f) return false;
    const float p0[3] = { startPos(X_AXIS), startPos(Y_AXIS), startPos(J_AXIS) },
                p1[3] = { target.x, target.y, target.j };
    return syringe_core::test(p0, p1, false) == syringe_core::ALLOWED;   // false: the rule before X, Y and B are homed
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

} // namespace syringe_guard

#endif // RMR_SYRINGE_GUARD
