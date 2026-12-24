/**
 * syringe_guard.h - RMR syringe guard (issue #568)
 *
 * Refuses a G0/G1 that would drive the X beam, the Z column or the head into the syringe, and the
 * X home of a G28 unless Y stands at its rear stop and the syringe is up. On by itself, without
 * KEEPOUT_GATE. The regions, the limits and the printed lines: Configuration_adv.h
 * (RMR_SYRINGE_GUARD); the test: syringe_guard_core.h. See claude.md gotcha 34.
 */
#pragma once

#include "../inc/MarlinConfig.h"

#if ENABLED(RMR_SYRINGE_GUARD)

namespace syringe_guard {

  bool refusesMove(const xyze_pos_t &dest);  // G0/G1, after get_destination_from_command(): true = do not
                                             //   queue it, after one "echo:Move refused: syringe guard" line
  bool isWayOut(const xyze_pos_t &dest);     // the same dest: the move only raises X, lowers Y or lowers B, and no other
                                             //   axis moves. For the lock after a motor-power loss (#404)
  bool refusesXHome();                       // G28, just before the X home: true = leave X alone, after one
                                             //   "echo:Home refused: X" line
}

#endif // RMR_SYRINGE_GUARD
