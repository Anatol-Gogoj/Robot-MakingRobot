/**
 * Robot-Making Robot: storage towers on U and I (issue #393; ADR-0023, ADR-0033, ADR-0034)
 *
 * The library tower is the U axis (columns A and B, beam A on U_MAX, beam B on U_MIN); the
 * cartridge tower is the I axis, G-code letter A (columns C and D, beam CB1 on I_MAX). Each beam
 * is a stack-top beam, so a home finds the top of a stack, never a pad, and the host must send
 * the column count (M758) before the axis may move (G0_G1.cpp).
 *
 * State per tower, all in RAM:
 *   homed       axis_was_homed(): set by a completed G28 U / G28 A, cleared by set_all_unhomed()
 *               (a reset, a motor-power loss). M18/M84 leave it (they clear only "trusted").
 *   moved       set by every G0/G1 with the tower's word that passes the reference check, cleared by
 *               the next G28 of that axis. M758 refuses while it is set ("moved since home"): a tower
 *               moved away and back has still moved, since picks change the stack.
 *   home count  the stepper count at the end of the home, updated by every accepted M758. M758 also
 *               refuses when the count differs, which catches any other path that changes it.
 *   referenced  set by an accepted M758; cleared when the next G28 of that axis starts. Read
 *               together with the homed bit, so a reset or a motor-power loss clears it too.
 */
#pragma once

#include "../inc/MarlinConfig.h"

#if ENABLED(RMR_STORAGE_TOWERS)

#include "../core/types.h"

namespace rmr_towers {

  // G28 (G28.cpp), for U_AXIS or I_AXIS: lower the tower (at most RMR_LOWER_MAX_U / _I) until its
  // beam reads clear over the clear run, then home with homeaxis() (one approach, bounded to one
  // stroke). A controlled stop refuses ("echo:Home refused: ...", the axis left unhomed, G28 goes
  // on); an approach with no trip, or a motor-power loss, calls kill().
  void home(const AxisEnum axis);

  // G0/G1 (G0_G1.cpp), before the destination is read: true, after printing the refusal, when the
  // line carries a U or A word for a tower that is not referenced.
  bool refusesMove();

  // M758: set the native position from the column count. value is the U or A word (NAN if none).
  void setStack(const AxisEnum axis, const float value);

  // True after G28 and an accepted M758 of that axis, with no reset or motor-power loss since.
  bool referenced(const AxisEnum axis);

} // namespace rmr_towers

#endif // RMR_STORAGE_TOWERS
