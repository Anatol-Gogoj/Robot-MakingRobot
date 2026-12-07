/**
 * M757.cpp - storage beam report for the RMR UIs (issue #393, serial contract item 2)
 *
 *   echo:RMR_BEAMS: A=0 B=0 C1=0 C2=0
 *
 * One value per stack-top beam (ADR-0033), keys always in this order:
 *   A   library beam A, pin 57 (U_MAX_PIN)
 *   B   library beam B, pin 58 (U_MIN_PIN)
 *   C1  C's beam B1, pin 15 (I_MAX_PIN)
 *   C2  C's beam B2, pin 47 (RMR_BEAM_C2_PIN), set to INPUT_PULLUP here; no endstop uses it
 * 1 = broken (the open-collector receiver sinks, the pin reads LOW), 0 = clear. A dark emitter or an
 * unplugged emitter feed also reads 1; a cut or unplugged receiver lead reads 0 (ADR-0033). The
 * page shows the values and decides nothing on them.
 *
 * SAFETY
 *   Read-only. It reads four pins and prints; it moves nothing and sets no flag. The only write is
 *   the pull-up on pin 47, an input no other code uses. M755 stays reserved for #340.
 *
 * The token RMR_BEAMS is no prefix or substring of a token the UIs match (gotcha 17).
 */

#include "../../inc/MarlinConfig.h"

#if ENABLED(RMR_STORAGE_TOWERS)

#include "../gcode.h"

#ifndef RMR_BEAM_C2_PIN
  #error "RMR_STORAGE_TOWERS needs RMR_BEAM_C2_PIN (pins_RAMPS_14_RMR.h)."
#endif

void GcodeSuite::M757() {
  SET_INPUT_PULLUP(RMR_BEAM_C2_PIN);   // idempotent; a few us is enough with the 4.7 k external pull-up
  delayMicroseconds(20);
  char line[] = "A=0 B=0 C1=0 C2=0";
  if (READ(U_MAX_PIN) == LOW)       line[2]  = '1';
  if (READ(U_MIN_PIN) == LOW)       line[6]  = '1';
  if (READ(I_MAX_PIN) == LOW)       line[11] = '1';
  if (READ(RMR_BEAM_C2_PIN) == LOW) line[16] = '1';
  SERIAL_ECHO_START();
  SERIAL_ECHOPGM("RMR_BEAMS: ");
  SERIAL_ECHO(line);
  SERIAL_EOL();
}

#endif // RMR_STORAGE_TOWERS
