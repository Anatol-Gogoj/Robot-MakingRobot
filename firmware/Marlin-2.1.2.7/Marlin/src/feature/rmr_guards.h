/**
 * rmr_guards.h - RMR guards for the spin coater's chuck, its lid and the UV lamp (issues #567, #576)
 *
 * One place for "may the chuck turn" and "may the lid move", so M750, M752, M280 P1 and G28 apply
 * the same rule. A new condition goes into check(); every caller then refuses with its reason.
 * Also the UV lamp's time limit and its off-drive before the lid opens.
 * Limits and the printed lines: Configuration_adv.h (RMR_GUARDS). See claude.md gotcha 33.
 */
#pragma once

#include "../inc/MarlinConfig.h"

#if ENABLED(RMR_GUARDS)

namespace rmr_guards {

  // Why the lid and the chuck may not move, in the order they are tested. With
  // RMR_MOTOR_POWER_REQUIRED (#569) NoPower is tested ahead of them all.
  enum class Block : uint8_t { None, Stopped, ZCrash, ZNotHomed, HeadLow OPTARG(RMR_MOTOR_POWER_REQUIRED, NoPower) };

  Block check();               // waits for the queued moves to end, then tests the state; prints nothing

  bool refusesChuck();         // M750, M752: true = refused, after one "echo:SPIN ERR: SPIN_HEAD_LOW" line
                               //   (SPIN_NO_POWER without motor power, #569), or after STATE:STOPPED and
                               //   OK: ABORTED if a Stop ended the wait
  bool refusesLid(int deg);    // M280 P1: true = refused, after one "echo:Lid refused:" line.
                               //   false = move it; the lamp is off already if deg opens the lid.
                               //   An angle that opens it first waits, up to 30 s, for a turning
                               //   chuck to stop (#576)
  bool lidMayOpenForHoming();  // G28: false = keep the lid, after one "G28_LID_HELD" line
  bool refusesXYHome();        // G28 that homes X or Y: true = leave both alone, after one
                               //   "echo:Home refused: X and Y need the head up" line (#593)

  void lampOffForLid();        // UV lamp off before the lid opens; one line only if it was on
  void task();                 // idle(): the UV lamp's time limit
}

#endif // RMR_GUARDS
