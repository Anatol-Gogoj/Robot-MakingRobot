/**
 * Marlin 3D Printer Firmware
 * Copyright (c) 2020 MarlinFirmware [https://github.com/MarlinFirmware/Marlin]
 *
 * Based on Sprinter and grbl.
 * Copyright (c) 2011 Camiel Gubbels / Erik van der Zalm
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 *
 */

#include "../gcode.h"
#include "../../module/motion.h"

#if ENABLED(MOTOR_POWER_SENSE)
  #include "../../feature/motor_power.h"
#endif

#if ENABLED(Z_CRASH_SENSE)
  #include "../../feature/z_crash.h"
#endif

#if ENABLED(KEEPOUT_GATE)
  #include "../../feature/keepout.h"
#endif

#if ENABLED(RMR_SYRINGE_GUARD)
  #include "../../feature/syringe_guard.h"
  #include "../../module/planner.h"
#endif

#if ENABLED(RMR_STORAGE_TOWERS)
  #include "../../feature/rmr_towers.h"
#endif

#if ENABLED(RMR_X1P_TOWER)
  #include "../../feature/x1p_tower.h"
#endif

#include "../../MarlinCore.h"

#if ALL(FWRETRACT, FWRETRACT_AUTORETRACT)
  #include "../../feature/fwretract.h"
#endif

#include "../../sd/cardreader.h"

#if ENABLED(NANODLP_Z_SYNC)
  #include "../../module/planner.h"
#endif

extern xyze_pos_t destination;

#if ENABLED(VARIABLE_G0_FEEDRATE)
  feedRate_t fast_move_feedrate = MMM_TO_MMS(G0_FEEDRATE);
#endif

/**
 * G0, G1: Coordinated movement of X Y Z E axes
 */
void GcodeSuite::G0_G1(TERN_(HAS_FAST_MOVES, const bool fast_move/*=false*/)) {
  if (!MOTION_CONDITIONS) return;

  #if ENABLED(RMR_SYRINGE_GUARD)
    // RMR (#568): wait for a free planner block here, not in buffer_line(). A Stop (M410) taken in
    // that wait moves the start of this line to where the axes stopped, and the line would then run a
    // path that the checks below never saw. From here to the queueing nothing calls idle(). First of
    // all the checks, since a motor-power loss or a Z crash can also come during the wait.
    while (planner.is_full()) idle();
  #endif

  // RMR (#594): a Stop (M410) came during that wait, so this line was sent before it.
  if (skippedAfterStop()) return;

  #if ENABLED(RMR_X1P_TOWER)
    // RMR (#638): a locked storage tower refuses every line, the gantry's too. Ahead of the refusals below, because
    // a program halts on this text and not on "Move refused: re-home".
    if (x1p_tower::refusesLine()) return;
  #endif

  #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
    // RMR (#569): no motor power. Ahead of the re-home refusal, so the operator reads the cause first.
    if (!motor_power::ok()) { SERIAL_ECHO_MSG("Move refused: " RMR_NO_POWER_WHY); return; }
  #endif

  #if ENABLED(MOTOR_POWER_SENSE)
    // Refuse moves after a motor-power loss until the machine is re-homed (position was lost).
    // RMR (#404): X, Y, Z and B must all home before this lock clears, and a bare G28 raises Z first. A head
    // that stands under the syringe or beside its shelf must get out before that. So with the power back, a
    // line without Z, A, C or U goes on to the way-out test below, once its destination is known. No power,
    // no move: it would start by itself when the E-stop is reset.
    #define REHOME_WHY "Move refused: re-home (G28) after motor power loss"
    const bool rehomeLock = motor_power::needs_rehome();
    if (rehomeLock && !(ENABLED(RMR_SYRINGE_GUARD) && motor_power::ok()
        && !parser.seen_test('Z') && !parser.seen_test(AXIS4_NAME) && !parser.seen_test(AXIS6_NAME) && !parser.seen_test(AXIS7_NAME))
    ) { SERIAL_ECHO_MSG(REHOME_WHY); return; }
  #endif

  #if ENABLED(Z_CRASH_SENSE)
    // RMR (#447): refuse every move after a Z crash trip until a G28 homes Z with the crash switch
    // closed again. The text starts with "Move refused: re-home", which the UIs already handle.
    // Checked before get_destination_from_command(): a refused line changes nothing (not F).
    if (z_crash::locked()) { SERIAL_ECHO_MSG("Move refused: re-home (G28) after Z crash stop"); return; }
    // get_destination_from_command() takes the line's F word; a refused open-input line restores it.
    const feedRate_t zcrash_entry_feedrate = feedrate_mm_s;
  #endif

  #if HAS_K_AXIS
    // RMR (#284): the syringe (K, letter C) homes only on a G28 that names C, and the
    // soft endstops constrain only homed axes, so an unhomed C would move unconstrained. Refuse
    // the whole line if it carries a C word while K was never homed (boot, motor-power loss).
    // Checked before get_destination_from_command(), so a refused line changes nothing (not F).
    if (parser.seen_test(AXIS6_NAME) && !axis_was_homed(K_AXIS)) { SERIAL_ECHO_MSG("Move refused: C not homed (G28 C)"); return; }
  #endif

  #if ENABLED(RMR_STORAGE_TOWERS)
    // RMR (#393, ADR-0034): a storage tower moves only once it is referenced: G28 U (A) found its stack
    // top and M758 U (A) set the pad frame from the column count, with no reset or motor-power loss
    // since. Before that the soft endstops are off by the count times the pitch. Refuse the whole line
    // if it carries a U (A) word for a tower that is not referenced; checked, like the C refusal,
    // before get_destination_from_command(), so a refused line changes nothing (not F).
    if (rmr_towers::refusesMove()) return;
  #endif

  #if ENABLED(KEEPOUT_GATE)
    // get_destination_from_command() takes the line's F word; a refused line restores it.
    const feedRate_t keepout_entry_feedrate = feedrate_mm_s;
  #endif

  // RMR (#568): the same for the syringe guard.
  TERN_(RMR_SYRINGE_GUARD, const feedRate_t syringe_entry_feedrate = feedrate_mm_s);

  TERN_(FULL_REPORT_TO_HOST_FEATURE, set_and_report_grblstate(M_RUNNING));

  #ifdef G0_FEEDRATE
    feedRate_t old_feedrate;
    #if ENABLED(VARIABLE_G0_FEEDRATE)
      if (fast_move) {
        old_feedrate = feedrate_mm_s;             // Back up the (old) motion mode feedrate
        feedrate_mm_s = fast_move_feedrate;       // Get G0 feedrate from last usage
      }
    #endif
  #endif

  get_destination_from_command();                 // Get X Y [Z[I[J[K]]]] [E] F (and set cutter power)

  #if ENABLED(Z_CRASH_SENSE)
    // RMR (#447): while the crash input reads open with no trip latched (a lead broken before
    // boot, an unwired input, a float still pressed after an M999), the only move allowed is one
    // that changes Z alone, toward 0 (up), which frees a compressed float. Any other axis whose
    // destination differs from where it is counts as moving. Refused like the keep-out gate:
    // the feedrate goes back to its value at entry and nothing is queued. Marlin still sends 'ok'.
    if (z_crash::isOpen()) {
      bool upOnly = destination.z <= current_position.z;
      LOOP_NUM_AXES(i) if (i != Z_AXIS && destination[i] != current_position[i]) upOnly = false;
      if (!upOnly) {
        feedrate_mm_s = zcrash_entry_feedrate;
        SERIAL_ECHO_MSG("Move refused: Z crash input open (lift Z, check the float switch)");
        return;
      }
    }
  #endif

  #if BOTH(MOTOR_POWER_SENSE, RMR_SYRINGE_GUARD)
    // RMR (#404): the rest of the lock above: once G28 B has raised the syringe, only a move that raises X,
    // lowers Y or lowers B.
    if (rehomeLock && !syringe_guard::isWayOut(destination)) {
      feedrate_mm_s = syringe_entry_feedrate;
      // RMR (#638): with the storage tower locked, its own text: a program halts on that one
      #if ENABLED(RMR_X1P_TOWER)
        if (!x1p_tower::saysLocked())
      #endif
      SERIAL_ECHO_MSG(REHOME_WHY);
      TERN_(FULL_REPORT_TO_HOST_FEATURE, report_current_grblstate_moving());
      return;
    }
  #endif

  #if ENABLED(RMR_X1P_TOWER)
    // RMR (#638): the head over the storage tower, and the tower's own G1 A and G1 U, which are done in there.
    if (x1p_tower::endsLine()) {
      feedrate_mm_s = syringe_entry_feedrate;
      TERN_(FULL_REPORT_TO_HOST_FEATURE, report_current_grblstate_moving());
      return;
    }
  #endif

  #if ENABLED(RMR_SYRINGE_GUARD)
    // RMR (#568): refuse a move that drives the X beam, the Z column or the head into the syringe,
    // or that could before X, Y and B are homed. Refused like the keep-out gate below: the feedrate
    // goes back to its value at entry and nothing is queued. Marlin still sends 'ok'.
    if (syringe_guard::refusesMove(destination)) {
      feedrate_mm_s = syringe_entry_feedrate;
      TERN_(FULL_REPORT_TO_HOST_FEATURE, report_current_grblstate_moving());
      return;
    }
  #endif

  #if ENABLED(KEEPOUT_GATE)
    // RMR (#285, ADR-0023): refuse a move whose straight segment enters a keep-out zone. Checked
    // here, before the G0 feedrate bookkeeping below, so a refused line changes nothing: the
    // feedrate goes back to its value at entry and nothing is queued. Marlin still sends 'ok'.
    if (keepout::refuses(destination)) {
      feedrate_mm_s = keepout_entry_feedrate;
      TERN_(FULL_REPORT_TO_HOST_FEATURE, report_current_grblstate_moving());
      return;
    }
  #endif

  #ifdef G0_FEEDRATE
    if (fast_move) {
      #if ENABLED(VARIABLE_G0_FEEDRATE)
        fast_move_feedrate = feedrate_mm_s;       // Save feedrate for the next G0
      #else
        old_feedrate = feedrate_mm_s;             // Back up the (new) motion mode feedrate
        feedrate_mm_s = MMM_TO_MMS(G0_FEEDRATE);  // Get the fixed G0 feedrate
      #endif
    }
  #endif

  #if BOTH(FWRETRACT, FWRETRACT_AUTORETRACT)

    if (MIN_AUTORETRACT <= MAX_AUTORETRACT) {
      // When M209 Autoretract is enabled, convert E-only moves to firmware retract/recover moves
      if (fwretract.autoretract_enabled && parser.seen_test('E')
        && !parser.seen(STR_AXES_MAIN)
      ) {
        const float echange = destination.e - current_position.e;
        // Is this a retract or recover move?
        if (WITHIN(ABS(echange), MIN_AUTORETRACT, MAX_AUTORETRACT) && fwretract.retracted[active_extruder] == (echange > 0.0)) {
          current_position.e = destination.e;       // Hide a G1-based retract/recover from calculations
          sync_plan_position_e();                   // AND from the planner
          return fwretract.retract(echange < 0.0);  // Firmware-based retract/recover (double-retract ignored)
        }
      }
    }

  #endif // FWRETRACT

  #if IS_SCARA
    fast_move ? prepare_fast_move_to_destination() : prepare_line_to_destination();
  #else
    prepare_line_to_destination();
  #endif

  #ifdef G0_FEEDRATE
    // Restore the motion mode feedrate
    if (fast_move) feedrate_mm_s = old_feedrate;
  #endif

  #if ENABLED(NANODLP_Z_SYNC)
    #if ENABLED(NANODLP_ALL_AXIS)
      #define _MOVE_SYNC parser.seenval('X') || parser.seenval('Y') || parser.seenval('Z')  // For any move wait and output sync message
    #else
      #define _MOVE_SYNC parser.seenval('Z')  // Only for Z move
    #endif
    if (_MOVE_SYNC) {
      planner.synchronize();
      SERIAL_ECHOLNPGM(STR_Z_MOVE_COMP);
    }
    TERN_(FULL_REPORT_TO_HOST_FEATURE, set_and_report_grblstate(M_IDLE));
  #else
    TERN_(FULL_REPORT_TO_HOST_FEATURE, report_current_grblstate_moving());
  #endif
}
