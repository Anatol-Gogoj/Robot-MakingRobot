/**
 * M760_M762.cpp - RMR: the X1P storage tower's commands (issue #638)
 *
 *   M760 S<slot>        take the set out of slot 1..16 and bring it to the handover
 *   M761 S<slot> [L1]   put the set on the deck into that slot. Refused until an M762 E1 has passed since
 *                       the last M760. L1 skips only that, for runs without the head after a person looked
 *   M762                report. It waits for queued moves first, and blinks the deck's light once
 *   M762 E1             the deck must be empty now, or the tower locks: the head took the set
 *   M762 E0             a set must lie on the deck now, or the tower locks: the head gave it back
 *   M762 T1, T0         teach mode on, off: G1 U may go in at any height, with an empty deck
 *
 * A refused command moves nothing, prints "echo:Move refused: A not referenced (X1P ...)" and answers ok.
 * The rules are in src/feature/x1p_tower_core.h.
 */

#include "../../inc/MarlinConfig.h"

#if ENABLED(RMR_X1P_TOWER)

#include "../gcode.h"
#include "../../feature/x1p_tower.h"

// The S word as a whole number, or -1: no slot has it.
static long slotWord() {
  if (!parser.seenval('S')) return -1;
  const float v = parser.value_float();
  const long n = lroundf(v);
  return ABS(v - float(n)) > 0.0001f ? -1 : n;
}

void GcodeSuite::M760() { x1p_tower::take(slotWord()); }

void GcodeSuite::M761() { x1p_tower::put(slotWord(), parser.boolval('L')); }

void GcodeSuite::M762() {
  if (parser.seenval('T')) x1p_tower::teach(parser.value_bool());
  if (parser.seenval('E')) x1p_tower::expect(parser.value_bool());
  x1p_tower::report();
}

#endif // RMR_X1P_TOWER
