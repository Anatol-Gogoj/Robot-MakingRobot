/**
 * M758.cpp - storage stack count (issue #393, serial contract item 3 as corrected after #396)
 *
 *   M758 U<nA>     nA = 0 .. 43 masks in library column A
 *   M758 A<nC>     nC = 1 .. 41 cartridges in column C
 *
 * The host sends it right after G28 U or G28 A. The beams find a stack's top, never a pad
 * (ADR-0033), so the home alone cannot set the pad frame; M758 sets the native position from the
 * count (ADR-0034, tools/stowage_interface.py HomeU and HomeI), never through G92:
 *   u = RMR_TRAVEL_U - nA * RMR_BARE_PITCH - RMR_TRIP_BELOW_PICK_A, or RMR_EMPTY_TRIP_U for nA = 0
 *   a = RMR_TRAVEL_I - (nC - 1) * RMR_CART_PITCH - RMR_TRIP_BELOW_PICK_C
 * Success:  echo:RMR_STACK: axis=U n=<n> pos=<mm>           (pos to 3 decimals)
 * Refusal:  echo:Stack refused: not homed (G28 U)            no G28 U since the last reset or motor-power loss
 *           echo:Stack refused: moved since home (G28 U)     the axis moved since that home
 *           echo:Stack refused: count out of range 0..43     (A: 1..41); also a count that is not whole
 *           echo:Stack refused: one axis per line (M758 U<n> or M758 A<n>)   no axis word, or both
 * Every refusal still answers ok (gotcha 25). It moves nothing. An accepted M758 makes the axis
 * referenced, which G0/G1 needs for a U (A) word; a second M758 before any move may correct the
 * count. M758 waits for the planner to empty first (as M400), since the stepper count is final only
 * then.
 */

#include "../../inc/MarlinConfig.h"

#if ENABLED(RMR_STORAGE_TOWERS)

#include "../gcode.h"
#include "../../feature/rmr_towers.h"

void GcodeSuite::M758() {
  const bool u = parser.seen_test(AXIS7_NAME), a = parser.seen_test(AXIS4_NAME);
  if (u == a) {
    SERIAL_ECHO_MSG("Stack refused: one axis per line (M758 U<n> or M758 A<n>)");
    return;
  }
  const char letter = u ? AXIS7_NAME : AXIS4_NAME;
  rmr_towers::setStack(u ? U_AXIS : I_AXIS, parser.seenval(letter) ? parser.value_float() : NAN);
}

#endif // RMR_STORAGE_TOWERS
