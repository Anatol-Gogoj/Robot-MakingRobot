/**
 * M756.cpp - homed-state report for the RMR UIs (issue #290)
 *
 * Prints one line with Marlin's own homed and trusted bits of the seven axes, and
 * which axes the firmware releases by itself when idle:
 *
 *   echo:RMR_HOMEBITS: homed=XYZABCU trusted=XYZABCU idle=XY-----
 *
 * Each field has one character per axis, always in the order X Y Z A B C U (the
 * Marlin axes X Y Z I J K U, printed with their G-code letters). An axis whose bit
 * is set shows its letter, an axis whose bit is clear shows '-'. U, the library
 * tower, is the seventh character since #393 (serial contract item 1); the first
 * six keep their meaning. Example: after a bare G28 (X Y Z B; not A, C or U since
 * #393) and an idle release of X and Y:
 *
 *   echo:RMR_HOMEBITS: homed=XYZ-B-- trusted=--Z-B-- idle=XY-----
 *
 * The towers' "referenced" state (G28 U / G28 A, then M758) is not in this line:
 * the UIs take it from echo:RMR_STACK and the move refusals (gotcha 28).
 *
 * WHAT THE BITS ARE (module/motion.h)
 *   homed   axis_was_homed(): set when the axis homes (set_axis_is_at_home), and
 *           cleared only by set_all_unhomed(): a reset, a motor-power loss
 *           (motor_power.cpp). M18/M84 and the idle release leave it set.
 *   trusted axis_is_trusted(): set together with homed, and cleared as well
 *           whenever the axis's driver is disabled (DISABLE_AXIS_* in
 *           stepper/indirection.h): M18/M84, and the idle release.
 *   idle    the axes built with DISABLE_IDLE_<axis>: the firmware disables them,
 *           and so untrusts them, after DEFAULT_STEPPER_TIMEOUT_SEC with no move
 *           planned (MarlinCore.cpp). A compile-time fact, not a state. With
 *           KEEPOUT_GATE it is empty: the gate needs DISABLE_IDLE_X/Y off.
 *
 * How the UIs read it (claude.md gotcha 28):
 *   - C homed: G0_G1.cpp refuses a C move on !axis_was_homed(K_AXIS), so the
 *     UIs' C state follows the homed bit, never the trusted bit. A wrong "not
 *     homed" there would force a G28 C, which retracts the plunger (ADR-0023).
 *   - Full home: X Y Z B homed (since #393; X Y Z A B before), and trusted unless the firmware releases the
 *     axis by itself when idle. M18/M84 untrust every axis, so they still lock;
 *     the idle release, which falls in every UV cure longer than the timeout,
 *     does not, so a report asked for by an unrelated event cannot fail a run.
 *     With KEEPOUT_GATE (idle empty) the rule is the gate's own: homed and
 *     trusted (keepout.cpp).
 *
 * The token RMR_HOMEBITS shares no prefix or substring with any token the UIs
 * match (gotcha 17): RMR:HOMED_ALL has a colon after RMR, and neither page
 * matches a bare "HOME" in a non-SPIN line.
 *
 * SAFETY
 *   Read-only. It reads two bit fields and the build's configuration and
 *   prints; it moves nothing, sets no flag and touches no pin. Older firmware
 *   answers "echo:Unknown command: "M756"", which the UIs take as "no report":
 *   they keep their inferred rules.
 */

#include "../../inc/MarlinConfig.h"

#if ENABLED(RMR_HOME_REPORT)

#include "../gcode.h"
#include "../../module/motion.h"

#if NUM_AXES != 7
  #error "RMR_HOME_REPORT prints seven axes (X Y Z A B C U); NUM_AXES differs."
#endif

// The axes the firmware disables, and so untrusts, by itself after the idle timeout.
static constexpr bool idleReleased[NUM_AXES] = {
  ENABLED(DISABLE_IDLE_X), ENABLED(DISABLE_IDLE_Y), ENABLED(DISABLE_IDLE_Z),
  ENABLED(DISABLE_IDLE_I), ENABLED(DISABLE_IDLE_J), ENABLED(DISABLE_IDLE_K),
  ENABLED(DISABLE_IDLE_U)
};

void GcodeSuite::M756() {
  // One fixed-width field per bit set, in axis order, letters from the configured names.
  char homed[NUM_AXES + 1], trusted[NUM_AXES + 1], idle[NUM_AXES + 1];
  LOOP_NUM_AXES(a) {
    const AxisEnum ax = AxisEnum(a);
    homed[a]   = axis_was_homed(ax)  ? AXIS_CHAR(ax) : '-';
    trusted[a] = axis_is_trusted(ax) ? AXIS_CHAR(ax) : '-';
    idle[a]    = idleReleased[a]     ? AXIS_CHAR(ax) : '-';
  }
  homed[NUM_AXES] = trusted[NUM_AXES] = idle[NUM_AXES] = '\0';
  SERIAL_ECHO_START();
  SERIAL_ECHOPGM("RMR_HOMEBITS: homed=");
  SERIAL_ECHO(homed);
  SERIAL_ECHOPGM(" trusted=");
  SERIAL_ECHO(trusted);
  SERIAL_ECHOPGM(" idle=");
  SERIAL_ECHO(idle);
  SERIAL_EOL();
}

#endif // RMR_HOME_REPORT
