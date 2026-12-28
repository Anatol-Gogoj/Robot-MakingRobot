/**
 * x1p_tower.h - RMR: the X1P storage tower, an elevator on I (letter A) and a fork on U (issue #638)
 *
 * The rules are in x1p_tower_core.h, the numbers in the RMR_X1P_TOWER block of Configuration.h, and
 * docs/storage/X1P_FIRMWARE.md is the operator's text. Every refusal and every fault prints one line that
 * starts "echo:Move refused: A not referenced (X1P". Its command still answers ok; both control pages
 * halt a program on these words.
 */
#pragma once

#include "../inc/MarlinConfig.h"

#if ENABLED(RMR_X1P_TOWER)

#include "../core/types.h"

namespace x1p_tower {

  // quickstop_stepper() (motion.cpp): a Stop. It locks the tower if it was moving, in teach mode, or with the fork out.
  void stopped();

  // Before every command (gcode.cpp): after a motor-power loss, take the position from the steppers.
  void nextCommand();

  // G0/G1, before any other refusal: true, after the refusal is printed, while the tower is locked. After a
  // motor-power loss the lines that may be a way out from beside the syringe (#404) pass on to the next test.
  bool refusesLine();

  // G0/G1, where the test of #404 refuses such a line after all: true when the tower is locked and has said so.
  bool saysLocked();

  // G0/G1, with the destination read: true when the line ends here. That is a refusal (the head over the
  // tower), or a move of the elevator or the fork, which is done here and has ended.
  bool endsLine();

  // G28, after the other axes
  void home(const bool doU, const bool doA);

  void take(const long slot);                       // M760 S
  void put(const long slot, const bool looked);     // M761 S [L1]
  void expect(const bool empty);                    // M762 E1, E0
  void teach(const bool on);                        // M762 T1, T0
  void badWord();                                   // a word that is neither 0 nor 1
  void report();                                    // M762

} // namespace x1p_tower

#endif // RMR_X1P_TOWER
