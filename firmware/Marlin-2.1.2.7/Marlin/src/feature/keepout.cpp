/**
 * keepout.cpp - RMR keep-out gate for G0/G1 (ADR-0023, issue #285)
 *
 * See keepout.h. The segment test is keepout_core.h; this file reads the position, the
 * homed flags and the PROGMEM zone table, and prints the refusal.
 */
#include "../inc/MarlinConfig.h"

#if ENABLED(KEEPOUT_GATE)

#include "keepout.h"
#include "keepout_core.h"
#include "keepout_zones.h"
#include "../module/motion.h"

#if KEEPOUT_TABLE_PLACEHOLDERS > 0
  // keepout_zones.h lists the inputs. Fine for a bench test with a test table; never for a run.
  #warning "KEEPOUT_GATE: the zone table was generated from inputs not measured (docs/head/INTERFACE.md section 12)."
#endif

#if ANY(DISABLE_IDLE_X, DISABLE_IDLE_Y)
  // The gate trusts axis_was_homed(); a head pushed by hand while its driver idled off would
  // keep a position the gate believes (docs/head/INTERFACE.md section 8).
  #error "KEEPOUT_GATE requires DISABLE_IDLE_X and DISABLE_IDLE_Y off."
#endif
#if ENABLED(ARC_SUPPORT)
  // G2/G3 do not pass through G0_G1(), so the gate would not see them (ADR-0023).
  #error "KEEPOUT_GATE requires ARC_SUPPORT off."
#endif
#if ENABLED(NO_WORKSPACE_OFFSETS)
  // The zones are in native coordinates. With workspace offsets G92 and M206 shift only the
  // logical frame; without them G92 rewrites current_position and would move the zones.
  #error "KEEPOUT_GATE requires workspace offsets (NO_WORKSPACE_OFFSETS off)."
#endif
#if !HAS_J_AXIS
  #error "KEEPOUT_GATE needs the J axis (B, syringe height)."
#endif

namespace keepout {

  static void readZone(const uint8_t i, keepout_core::Zone &z) {
    memcpy_P(&z, &KeepoutZones[i], sizeof(keepout_core::Zone));
  }

  bool refuses(const xyze_pos_t &dest) {
    // The planner moves to the clamped destination, so the gate tests that.
    xyz_pos_t target = dest;
    apply_motion_limits(target);

    const float p0[4] = { current_position.x, current_position.y, current_position.z, current_position.j },
                p1[4] = { target.x, target.y, target.z, target.j };

    // A move of only A or C skips the gate: no zone depends on them.
    if (p0[0] == p1[0] && p0[1] == p1[1] && p0[2] == p1[2] && p0[3] == p1[3]) return false;

    // Homed and trusted (owner, 2026-12-02): with DISABLE_IDLE_X/Y off nothing untrusts an axis but
    // M18/M84 and a stepper release, after which the head can be pushed by hand, so the position the
    // gate would test is no longer known. axis_was_homed() alone stays set through M18.
    #define _KO_KNOWN(A) (axis_was_homed(A) && axis_is_trusted(A))
    const bool homed = _KO_KNOWN(X_AXIS) && _KO_KNOWN(Y_AXIS) && _KO_KNOWN(Z_AXIS) && _KO_KNOWN(J_AXIS);
    #undef _KO_KNOWN

    #if ENABLED(KEEPOUT_GATE_TIMING)
      const uint32_t us0 = micros();
    #endif
    uint8_t idx = 0;
    const keepout_core::Result r = keepout_core::gate(p0, p1, KEEPOUT_ZONE_COUNT, readZone, homed, idx);
    #if ENABLED(KEEPOUT_GATE_TIMING)
      SERIAL_ECHO_MSG("keep-out gate us: ", micros() - us0, " zones: ", KEEPOUT_ZONE_COUNT);
    #endif

    if (r == keepout_core::ALLOWED) return false;

    SERIAL_ECHO_START();
    SERIAL_ECHOPGM("Move refused: keep-out ");
    if (r == keepout_core::NOT_HOMED)
      SERIAL_ECHOPGM("not homed (G28)");
    else {
      serial_print_P((PGM_P)pgm_read_ptr(&KeepoutNames[idx]));
      if (r == keepout_core::START_INSIDE) SERIAL_ECHOPGM(" (start inside)");
    }
    SERIAL_EOL();
    return true;
  }

}

#endif // KEEPOUT_GATE
