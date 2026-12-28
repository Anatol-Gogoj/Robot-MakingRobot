/**
 * M760_M762.cpp - RMR: the X1P storage tower's commands (issue #638)
 *
 *   M760 S<slot>        take the set out of slot 1..16 and bring it to the handover. Refused while another set is out
 *   M761 S<slot> [L1]   put the set on the deck into that slot. Refused until an M762 E1 has passed since
 *                       the last M760, and for any slot but the one of the last M760. L1 skips only these two:
 *                       a person has looked at the deck and at the slot
 *   A Stop skips M762 E and T that were sent before it, as it skips M760 and M761.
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

// An on/off word: 0 or 1, -1 without the word, -2 for anything else.
static int8_t bitWord(const char c) {
  if (!parser.seen(c)) return -1;
  if (!parser.has_value()) return -2;
  const float v = parser.value_float();
  return v == 0 ? 0 : v == 1 ? 1 : -2;
}

void GcodeSuite::M760() { x1p_tower::take(slotWord()); }

void GcodeSuite::M761() {
  const int8_t looked = bitWord('L');
  if (looked == -2) x1p_tower::badWord(); else x1p_tower::put(slotWord(), looked == 1);
}

void GcodeSuite::M762() {
  const int8_t teach = bitWord('T'), empty = bitWord('E');
  if (teach == -2 || empty == -2) return x1p_tower::badWord();
  // The moves before them were skipped, so what they ask is no longer true.
  if ((teach >= 0 || empty >= 0) && skippedAfterStop()) return;
  if (teach >= 0) x1p_tower::teach(teach);
  if (empty >= 0) x1p_tower::expect(empty);
  x1p_tower::report();
}

#endif // RMR_X1P_TOWER
