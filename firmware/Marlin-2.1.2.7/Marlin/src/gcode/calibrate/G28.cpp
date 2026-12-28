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

#include "../../inc/MarlinConfig.h"

#include "../gcode.h"

#include "../../module/endstops.h"
#include "../../module/planner.h"
#include "../../module/stepper.h" // for various

#if HAS_SERVOS
  #include "../../module/servo.h"  // RMR: open the lid after Z (#364), close the gripper before X
#endif

#if ENABLED(MOTOR_POWER_SENSE)
  #include "../../feature/motor_power.h"
#endif

#if ENABLED(Z_CRASH_SENSE)
  #include "../../feature/z_crash.h"
#endif

#if ENABLED(SPINCOATER)
  #include "../../feature/spincoater.h"  // RMR (#362): chuck-stopped check before the lid moves
#endif

#if ENABLED(RMR_GUARDS)
  #include "../../feature/rmr_guards.h"  // RMR (#567): no lid move into a low head, UV lamp off first
#endif

#if ENABLED(RMR_SYRINGE_GUARD)
  #include "../../feature/syringe_guard.h"  // RMR (#568): no X home into the syringe
#endif

#if ENABLED(RMR_STORAGE_TOWERS)
  #include "../../feature/rmr_towers.h"  // RMR (#393): tower homes (clear run, then one approach)
#endif

#if ENABLED(RMR_X1P_TOWER)
  #include "../../feature/x1p_tower.h"   // RMR (#638): the X1P tower homes itself
#endif

#if HAS_HOMING_CURRENT
  #include "../../module/motion.h" // for set/restore_homing_current
#endif

#if HAS_MULTI_HOTEND
  #include "../../module/tool_change.h"
#endif

#if HAS_LEVELING
  #include "../../feature/bedlevel/bedlevel.h"
#endif

#if ENABLED(BD_SENSOR)
  #include "../../feature/bedlevel/bdl/bdl.h"
#endif

#if ENABLED(SENSORLESS_HOMING)
  #include "../../feature/tmc_util.h"
#endif

#if HAS_BED_PROBE
  #include "../../module/probe.h"
#endif

#if ENABLED(BLTOUCH)
  #include "../../feature/bltouch.h"
#endif

#include "../../lcd/marlinui.h"

#if ENABLED(EXTENSIBLE_UI)
  #include "../../lcd/extui/ui_api.h"
#elif ENABLED(DWIN_CREALITY_LCD)
  #include "../../lcd/e3v2/creality/dwin.h"
#elif ENABLED(DWIN_LCD_PROUI)
  #include "../../lcd/e3v2/proui/dwin.h"
#endif

#if ENABLED(LASER_FEATURE)
  #include "../../feature/spindle_laser.h"
#endif

#define DEBUG_OUT ENABLED(DEBUG_LEVELING_FEATURE)
#include "../../core/debug_out.h"

#if ENABLED(QUICK_HOME)

  static void quick_home_xy() {

    // Pretend the current position is 0,0
    current_position.set(0.0, 0.0);
    sync_plan_position();

    const int x_axis_home_dir = TOOL_X_HOME_DIR(active_extruder);

    // Use a higher diagonal feedrate so axes move at homing speed
    const float minfr = _MIN(homing_feedrate(X_AXIS), homing_feedrate(Y_AXIS)),
                fr_mm_s = HYPOT(minfr, minfr);

    #if ENABLED(SENSORLESS_HOMING)
      sensorless_t stealth_states {
        NUM_AXIS_LIST(
          TERN0(X_SENSORLESS, tmc_enable_stallguard(stepperX)),
          TERN0(Y_SENSORLESS, tmc_enable_stallguard(stepperY)),
          false, false, false, false, false, false, false
        )
        , TERN0(X2_SENSORLESS, tmc_enable_stallguard(stepperX2))
        , TERN0(Y2_SENSORLESS, tmc_enable_stallguard(stepperY2))
      };
    #endif

    do_blocking_move_to_xy(1.5 * max_length(X_AXIS) * x_axis_home_dir, 1.5 * max_length(Y_AXIS) * Y_HOME_DIR, fr_mm_s);

    endstops.validate_homing_move();

    current_position.set(0.0, 0.0);

    #if ENABLED(SENSORLESS_HOMING) && DISABLED(ENDSTOPS_ALWAYS_ON_DEFAULT)
      TERN_(X_SENSORLESS, tmc_disable_stallguard(stepperX, stealth_states.x));
      TERN_(X2_SENSORLESS, tmc_disable_stallguard(stepperX2, stealth_states.x2));
      TERN_(Y_SENSORLESS, tmc_disable_stallguard(stepperY, stealth_states.y));
      TERN_(Y2_SENSORLESS, tmc_disable_stallguard(stepperY2, stealth_states.y2));
    #endif
  }

#endif // QUICK_HOME

#if ENABLED(Z_SAFE_HOMING)

  inline void home_z_safely() {
    DEBUG_SECTION(log_G28, "home_z_safely", DEBUGGING(LEVELING));

    // Disallow Z homing if X or Y homing is needed
    if (homing_needed_error(_BV(X_AXIS) | _BV(Y_AXIS))) return;

    sync_plan_position();

    /**
     * Move the Z probe (or just the nozzle) to the safe homing point
     * (Z is already at the right height)
     */
    constexpr xy_float_t safe_homing_xy = { Z_SAFE_HOMING_X_POINT, Z_SAFE_HOMING_Y_POINT };
    destination.set(safe_homing_xy, current_position.z);

    TERN_(HOMING_Z_WITH_PROBE, destination -= probe.offset_xy);

    if (position_is_reachable(destination)) {

      if (DEBUGGING(LEVELING)) DEBUG_POS("home_z_safely", destination);

      // Free the active extruder for movement
      TERN_(DUAL_X_CARRIAGE, idex_set_parked(false));

      TERN_(SENSORLESS_HOMING, safe_delay(500)); // Short delay needed to settle

      do_blocking_move_to_xy(destination);
      homeaxis(Z_AXIS);
    }
    else {
      LCD_MESSAGE(MSG_ZPROBE_OUT);
      SERIAL_ECHO_MSG(STR_ZPROBE_OUT_SER);
    }
  }

#endif // Z_SAFE_HOMING

#if ENABLED(IMPROVE_HOMING_RELIABILITY)

  motion_state_t begin_slow_homing() {
    motion_state_t motion_state{0};
    motion_state.acceleration.set(planner.settings.max_acceleration_mm_per_s2[X_AXIS],
                                 planner.settings.max_acceleration_mm_per_s2[Y_AXIS]
                                 OPTARG(DELTA, planner.settings.max_acceleration_mm_per_s2[Z_AXIS])
                               );
    planner.settings.max_acceleration_mm_per_s2[X_AXIS] = 100;
    planner.settings.max_acceleration_mm_per_s2[Y_AXIS] = 100;
    TERN_(DELTA, planner.settings.max_acceleration_mm_per_s2[Z_AXIS] = 100);
    #if HAS_CLASSIC_JERK
      motion_state.jerk_state = planner.max_jerk;
      planner.max_jerk.set(0, 0 OPTARG(DELTA, 0));
    #endif
    planner.refresh_acceleration_rates();
    return motion_state;
  }

  void end_slow_homing(const motion_state_t &motion_state) {
    planner.settings.max_acceleration_mm_per_s2[X_AXIS] = motion_state.acceleration.x;
    planner.settings.max_acceleration_mm_per_s2[Y_AXIS] = motion_state.acceleration.y;
    TERN_(DELTA, planner.settings.max_acceleration_mm_per_s2[Z_AXIS] = motion_state.acceleration.z);
    TERN_(HAS_CLASSIC_JERK, planner.max_jerk = motion_state.jerk_state);
    planner.refresh_acceleration_rates();
  }

#endif // IMPROVE_HOMING_RELIABILITY

/**
 * G28: Home all axes according to settings
 *
 * Parameters
 *
 *  None  Home to all axes with no parameters.
 *        With QUICK_HOME enabled XY will home together, then Z.
 *
 *  L<bool>   Force leveling state ON (if possible) or OFF after homing (Requires RESTORE_LEVELING_AFTER_G28 or ENABLE_LEVELING_AFTER_G28)
 *  O         Home only if the position is not known and trusted
 *  R<linear> Raise by n mm/inches before homing
 *
 * Cartesian/SCARA parameters
 *
 *  X   Home to the X endstop
 *  Y   Home to the Y endstop
 *  Z   Home to the Z endstop
 */
void GcodeSuite::G28() {
  DEBUG_SECTION(log_G28, "G28", DEBUGGING(LEVELING));
  if (DEBUGGING(LEVELING)) log_machine_info();

  TERN_(BD_SENSOR, bdl.config_state = 0);

  /**
   * Set the laser power to false to stop the planner from processing the current power setting.
   */
  #if ENABLED(LASER_FEATURE)
    planner.laser_inline.status.isPowered = false;
  #endif

  #if ENABLED(DUAL_X_CARRIAGE)
    bool IDEX_saved_duplication_state = extruder_duplication_enabled;
    DualXMode IDEX_saved_mode = dual_x_carriage_mode;
  #endif

  #if ENABLED(MARLIN_DEV_MODE)
    if (parser.seen_test('S')) {
      LOOP_NUM_AXES(a) set_axis_is_at_home((AxisEnum)a);
      sync_plan_position();
      SERIAL_ECHOLNPGM("Simulated Homing");
      report_current_position();
      return;
    }
  #endif

  // Home (O)nly if position is unknown
  // RMR (#284): a G28 that does not name C never homes K, so judge 'needed' without K there;
  // otherwise an unhomed syringe would make every G28 O run a full X Y Z B home (and open
  // the lid). A G28 O naming C still counts K. RMR (#393): the same for the storage towers,
  // U and I (letter A), which home only when named.
  main_axes_bits_t oMask = main_axes_mask;
  #if HAS_K_AXIS
    if (!parser.seen_test(AXIS6_NAME)) oMask &= ~_BV(K_AXIS);
  #endif
  #if ANY(RMR_STORAGE_TOWERS, RMR_X1P_TOWER)
    if (!parser.seen_test(AXIS7_NAME)) oMask &= ~_BV(U_AXIS);
    if (!parser.seen_test(AXIS4_NAME)) oMask &= ~_BV(I_AXIS);
  #endif
  if (!axes_should_home(oMask) && parser.seen_test('O')) {
    if (DEBUGGING(LEVELING)) DEBUG_ECHOLNPGM("> homing not needed, skip");
    return;
  }

  // RMR (#569): no motor power, no home. Before the wait below, the lid and the lamp, so nothing
  // moves and no lock clears. Checked again right after the wait: a loss that comes while a queued
  // move ends must not leave a G28 that homes by itself once the E-stop is reset.
  #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
    const uint16_t lossesAtStart = motor_power::loss_count();
    auto noMotorPower = [&]{
      if (motor_power::ok() && motor_power::loss_count() == lossesAtStart) return false;
      SERIAL_ECHO_MSG("Home refused: " RMR_NO_POWER_WHY);
      return true;
    };
    if (noMotorPower()) return;
  #endif

  #if ENABLED(FULL_REPORT_TO_HOST_FEATURE)
    const M_StateEnum old_grblstate = M_State_grbl;
    set_and_report_grblstate(M_HOMING);
  #endif

  TERN_(HAS_DWIN_E3V2_BASIC, DWIN_HomingStart());
  TERN_(EXTENSIBLE_UI, ExtUI::onHomingStart());

  // RMR (#447): a trip anywhere in this G28 kills, as a motor-power loss does (gotcha 2), counted
  // from before the wait below (a G1 queued ahead of this G28 can still crash in it). A refusal
  // after the Z home (crash input still open) skips every other axis and clears no lock.
  #if ENABLED(Z_CRASH_SENSE)
    const uint8_t zcrashTripsBefore = z_crash::tripCount();
    bool zcrashRefused = false;
  #endif

  // RMR (#568): set when the X home is refused. X then stays where it is.
  bool xHomeRefused = false;
  // RMR (#545): Gripper-B with its X switch where it was for Gripper-A: no X home in this build.
  #define G28_NO_X_HOME (RMR_HEAD == RMR_HEAD_GRIPPER_B && DISABLED(RMR_X_SWITCH_MOVED))
  // RMR (#404): X, Y, Z and B have all homed since the last reset or motor-power loss. The lid moves and
  // the motor-power lock clears only then. In a build with no X home X does not count: it can never home.
  #define G28_HAS_HOMED(A, D) ((D) || axis_was_homed(A##_AXIS))

  planner.synchronize();          // Wait for planner moves to finish!

  // RMR (#447): after a Z crash trip, take the position the steppers reached before homing
  // (the axes this G28 does not home keep it).
  TERN_(Z_CRASH_SENSE, z_crash::resync());

  #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
    if (noMotorPower()) {   // RMR (#569): lost during the wait
      TERN_(FULL_REPORT_TO_HOST_FEATURE, set_and_report_grblstate(old_grblstate));
      return;
    }
  #endif

  // RMR (#594): a Stop (M410) came while this G28 waited for the queued moves. Nothing has moved yet.
  if (skippedAfterStop()) {
    TERN_(FULL_REPORT_TO_HOST_FEATURE, set_and_report_grblstate(old_grblstate));
    return;
  }

  // RMR (#636): Z homes first and lifts the head. Under the syringe's rails it must not rise, so a G28 of any
  // axis is refused there before the lid, the lamp or an axis moves.
  #if ENABLED(RMR_SYRINGE_GUARD)
    if (syringe_guard::refusesHome()) {
      TERN_(FULL_REPORT_TO_HOST_FEATURE, set_and_report_grblstate(old_grblstate));
      return;
    }
  #endif

  SET_SOFT_ENDSTOP_LOOSE(false);  // Reset a leftover 'loose' motion state

  // Disable the leveling matrix before homing
  #if CAN_SET_LEVELING_AFTER_G28
    const bool leveling_restore_state = parser.boolval('L', TERN1(RESTORE_LEVELING_AFTER_G28, planner.leveling_active));
  #endif

  // Cancel any prior G29 session
  TERN_(PROBE_MANUALLY, g29_in_progress = false);

  // Disable leveling before homing
  TERN_(HAS_LEVELING, set_bed_leveling_enabled(false));

  // Reset to the XY plane
  TERN_(CNC_WORKSPACE_PLANES, workspace_plane = PLANE_XY);

  // Count this command as movement / activity
  reset_stepper_timeout();

  #define HAS_CURRENT_HOME(N) (defined(N##_CURRENT_HOME) && N##_CURRENT_HOME != N##_CURRENT)
  #if HAS_CURRENT_HOME(X) || HAS_CURRENT_HOME(X2) || HAS_CURRENT_HOME(Y) || HAS_CURRENT_HOME(Y2) || (ENABLED(DELTA) && HAS_CURRENT_HOME(Z)) || HAS_CURRENT_HOME(I) || HAS_CURRENT_HOME(J) || HAS_CURRENT_HOME(K) || HAS_CURRENT_HOME(U) || HAS_CURRENT_HOME(V) || HAS_CURRENT_HOME(W)
    #define HAS_HOMING_CURRENT 1
  #endif

  #if HAS_HOMING_CURRENT
    auto debug_current = [](FSTR_P const s, const int16_t a, const int16_t b) {
      DEBUG_ECHOF(s); DEBUG_ECHOLNPGM(" current: ", a, " -> ", b);
    };
    #if HAS_CURRENT_HOME(X)
      const int16_t tmc_save_current_X = stepperX.getMilliamps();
      stepperX.rms_current(X_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_X), tmc_save_current_X, X_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(X2)
      const int16_t tmc_save_current_X2 = stepperX2.getMilliamps();
      stepperX2.rms_current(X2_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_X2), tmc_save_current_X2, X2_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(Y)
      const int16_t tmc_save_current_Y = stepperY.getMilliamps();
      stepperY.rms_current(Y_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_Y), tmc_save_current_Y, Y_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(Y2)
      const int16_t tmc_save_current_Y2 = stepperY2.getMilliamps();
      stepperY2.rms_current(Y2_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_Y2), tmc_save_current_Y2, Y2_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(Z) && ENABLED(DELTA)
      const int16_t tmc_save_current_Z = stepperZ.getMilliamps();
      stepperZ.rms_current(Z_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_Z), tmc_save_current_Z, Z_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(I)
      const int16_t tmc_save_current_I = stepperI.getMilliamps();
      stepperI.rms_current(I_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_I), tmc_save_current_I, I_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(J)
      const int16_t tmc_save_current_J = stepperJ.getMilliamps();
      stepperJ.rms_current(J_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_J), tmc_save_current_J, J_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(K)
      const int16_t tmc_save_current_K = stepperK.getMilliamps();
      stepperK.rms_current(K_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_K), tmc_save_current_K, K_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(U)
      const int16_t tmc_save_current_U = stepperU.getMilliamps();
      stepperU.rms_current(U_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_U), tmc_save_current_U, U_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(V)
      const int16_t tmc_save_current_V = stepperV.getMilliamps();
      stepperV.rms_current(V_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_V), tmc_save_current_V, V_CURRENT_HOME);
    #endif
    #if HAS_CURRENT_HOME(W)
      const int16_t tmc_save_current_W = stepperW.getMilliamps();
      stepperW.rms_current(W_CURRENT_HOME);
      if (DEBUGGING(LEVELING)) debug_current(F(STR_W), tmc_save_current_W, W_CURRENT_HOME);
    #endif
    #if SENSORLESS_STALLGUARD_DELAY
      safe_delay(SENSORLESS_STALLGUARD_DELAY); // Short delay needed to settle
    #endif
  #endif

  #if ENABLED(IMPROVE_HOMING_RELIABILITY)
    motion_state_t saved_motion_state = begin_slow_homing();
  #endif

  // Always home with tool 0 active
  #if HAS_MULTI_HOTEND
    #if DISABLED(DELTA) || ENABLED(DELTA_HOME_TO_SAFE_ZONE)
      const uint8_t old_tool_index = active_extruder;
    #endif
    // PARKING_EXTRUDER homing requires different handling of movement / solenoid activation, depending on the side of homing
    #if ENABLED(PARKING_EXTRUDER)
      const bool pe_final_change_must_unpark = parking_extruder_unpark_after_homing(old_tool_index, X_HOME_DIR + 1 == old_tool_index * 2);
    #endif
    tool_change(0, true);
  #endif

  TERN_(HAS_DUPLICATION_MODE, set_duplication_enabled(false));

  remember_feedrate_scaling_off();

  endstops.enable(true); // Enable endstops for next homing move

  #if ENABLED(DELTA)

    constexpr bool doZ = true; // for NANODLP_Z_SYNC if your DLP is on a DELTA

    home_delta();

    TERN_(IMPROVE_HOMING_RELIABILITY, end_slow_homing(saved_motion_state));

  #elif ENABLED(AXEL_TPARA)

    constexpr bool doZ = true; // for NANODLP_Z_SYNC if your DLP is on a TPARA

    home_TPARA();

  #else

    #define _UNSAFE(A) (homeZ && TERN0(Z_SAFE_HOMING, axes_should_home(_BV(A##_AXIS))))

    const bool homeZ = TERN0(HAS_Z_AXIS, parser.seen_test('Z')),
               NUM_AXIS_LIST(              // Other axes should be homed before Z safe-homing
                 needX = _UNSAFE(X), needY = _UNSAFE(Y), needZ = false, // UNUSED
                 needI = _UNSAFE(I), needJ = _UNSAFE(J), needK = _UNSAFE(K),
                 needU = _UNSAFE(U), needV = _UNSAFE(V), needW = _UNSAFE(W)
               ),
               NUM_AXIS_LIST(              // Home each axis if needed or flagged
                 homeX = needX || parser.seen_test('X'),
                 homeY = needY || parser.seen_test('Y'),
                 homeZZ = homeZ,
                 homeI = needI || parser.seen_test(AXIS4_NAME), homeJ = needJ || parser.seen_test(AXIS5_NAME),
                 homeK = needK || parser.seen_test(AXIS6_NAME), homeU = needU || parser.seen_test(AXIS7_NAME),
                 homeV = needV || parser.seen_test(AXIS8_NAME), homeW = needW || parser.seen_test(AXIS9_NAME)
               ),
               home_all = NUM_AXIS_GANG(   // Home-all if all or none are flagged
                    homeX == homeX, && homeY == homeX, && homeZ == homeX,
                 && homeI == homeX, && homeJ == homeX, && homeK == homeX,
                 && homeU == homeX, && homeV == homeX, && homeW == homeX
               ),
               NUM_AXIS_LIST(
                 doX = home_all || homeX, doY = home_all || homeY, doZ = home_all || homeZ,
                 // RMR (#284): K (syringe, letter C) homes only when the G28 names it.
                 // A bare G28 must not retract the plunger. A G28 naming all six axes sets homeK.
                 // RMR (#393, owner 2026-12-05): the storage towers I (letter A) and U home only when
                 // the G28 names them, so a bare G28 homes X Y Z B. A G28 naming every axis sets them.
                 doI = homeI, doJ = home_all || homeJ, doK = homeK,
                 doU = homeU, doV = home_all || homeV, doW = home_all || homeW
               );

    #if HAS_Z_AXIS
      UNUSED(needZ); UNUSED(homeZZ);
    #else
      constexpr bool doZ = false;
      #if !HAS_Y_AXIS
        constexpr bool doY = false;
      #endif
    #endif

    // Z may home first, e.g., when homing away from the bed
    // RMR (#364): Z homes before the lid opens. Z0 is the top of travel, so homing Z lifts a
    // head left low over the chuck toward the top, away from the lid, which swings flat about a
    // vertical axis at about the spin coater rim's height (#361). The head's clearance over the
    // lid at Z0 is not measured for Gripper-A (#361).
    TERN_(HOME_Z_FIRST, if (doZ) homeaxis(Z_AXIS));

    // RMR (#447): Z homes first and upward, which frees a compressed float, so it runs with the
    // crash input open. Nothing touches the head on the way up, so a trip during it is a fault.
    // If the input still reads open once Z has homed (or this G28 does not home Z), refuse the
    // rest before the lid or any other axis moves, and leave Z unhomed. After a trip, a G28 that
    // does not home Z is refused too: the head would stay at crash height while X, Y or a tower moves.
    #if ENABLED(Z_CRASH_SENSE)
      #if DISABLED(HOME_Z_FIRST)
        #error "RMR (#447): Z_CRASH_SENSE needs HOME_Z_FIRST (Z frees the float before anything else moves)."
      #endif
      z_crash::killIfTrippedSince(zcrashTripsBefore);   // a trip before or during the Z home
      if (z_crash::isOpen()) {
        zcrashRefused = true;
        set_axis_never_homed(Z_AXIS);
        SERIAL_ECHO_MSG("Home refused: Z crash switch open (lift the head off the obstruction, check the float switch, then G28)");
      }
      else if (!doZ && z_crash::locked()) {
        // After a trip the head is still at crash height: no other axis homes before Z.
        zcrashRefused = true;
        SERIAL_ECHO_MSG("Home refused: Z crash stop (home Z first: G28 or G28 Z)");
      }
      // From here to the end of this G28, a trip kills as soon as idle() handles it (z_crash::task()).
      if (!zcrashRefused) z_crash::setHoming(true);
    #endif

    #if ENABLED(Z_CRASH_SENSE)
      if (!zcrashRefused) {   // RMR (#447): closed just before sync_plan_position() below
    #endif

    // RMR (#594): a Stop (M410) while no axis homes, in the chuck wait or a servo move, skips the rest of
    // this G28 with one "Skipped after Stop" line. A Stop during a homing move kills, as in stock Marlin.
    // The locks below read the homed flags, so a part of a G28 clears none it should not.
    bool stopSeen = false;
    const auto stopped = [&stopSeen]() { return stopSeen || (stopSeen = skippedAfterStop()); };

    // RMR (#593): X and Y do not home under a low head: it would drag sideways through the basin or a
    // stack. Only a G28 that does not home Z can meet that. The other named axes still home. The head
    // is not raised here: under the raised syringe it must not rise (#568).
    const bool xyHomeRefused = TERN0(RMR_GUARDS, (doX || doY) && rmr_guards::refusesXYHome());

    // RMR (#364): Open the lid (servo 1 -> 30 deg) right after Z and before any other axis moves.
    // RMR (#404): only in a G28 that names or implies X, Y, Z or B, and only if all four are homed
    // already or home in it. Else one "echo:G28: lid left at <n> deg" line: the pages assume an open
    // lid behind every G28, and this puts their angle back.
    // A G28 that does not home Z opens it before any axis moves, as before #364. A G28 O with
    // nothing to home returned above and does not move the lid. A Z home that fails
    // (VALIDATE_HOMING_ENDSTOPS) calls kill() before this point, so the lid stays where it was.
    // RMR (#362): with SPINCOATER, the lid moves only once the chuck reads stopped (<= 6 RPM),
    // at once or within a bounded wait (Spincoater::lidMayOpenForHoming(), ADR-0017). A chuck
    // still turning at the bound, or a speed that cannot be read, leaves the lid where it is
    // with one "echo:SPIN WARN: G28_LID_HELD: ... lid left at <n> deg ..." line (n = servo 1's
    // last commanded angle), and the other axes still home.
    // RMR (#567): the same line, with its own reason, when Z is not homed or the head is low, which
    // only a G28 that does not home Z can meet. Checked first, so no chuck wait for a lid that
    // stays. The UV lamp goes off before the lid opens.
    #if HAS_SERVOS && NUM_SERVOS > 1
      #if DISABLED(HOME_Z_FIRST)
        #error "RMR (#364): G28 opens the lid after Z only with HOME_Z_FIRST enabled."
      #endif
      #if ENABLED(SPINCOATER)
        // The checks below call idle(), so the motor-power watcher runs during them. A loss there has
        // already unhomed every axis (set_all_unhomed()); homing on would end in clear_rehome()
        // with Z unhomed if the E-stop were reset within a check. Kill instead, as a loss
        // during a homing move does (#364, #362).
        TERN_(MOTOR_POWER_SENSE, const uint16_t lossesBefore = motor_power::loss_count());
      #endif
      bool lidMayOpen = (doX || doY || doZ || doJ)
        && (G28_NO_X_HOME || G28_HAS_HOMED(X, doX && !xyHomeRefused)) && G28_HAS_HOMED(Y, doY && !xyHomeRefused)
        && G28_HAS_HOMED(Z, doZ) && G28_HAS_HOMED(J, doJ);
      if (stopped()) lidMayOpen = false;
      else if (!lidMayOpen) SERIAL_ECHO_MSG("G28: lid left at ", servo[1].read(), " deg");
      if (lidMayOpen) lidMayOpen = TERN1(RMR_GUARDS, rmr_guards::lidMayOpenForHoming());
      #if ENABLED(SPINCOATER)
        if (lidMayOpen) lidMayOpen = Spincoater::lidMayOpenForHoming(servo[1].read());
        #if ENABLED(MOTOR_POWER_SENSE)
          if (motor_power::loss_count() != lossesBefore) kill(GET_TEXT_F(MSG_KILL_HOMING_FAILED));
        #endif
      #endif
      // stopped() first: its line gives the pages the lid's angle, also when nothing is left to home
      if (!stopped() && lidMayOpen) {
        TERN_(Z_CRASH_SENSE, z_crash::killIfTrippedSince(zcrashTripsBefore));   // #447: servo moves bypass the stepper hold
        TERN_(RMR_GUARDS, rmr_guards::lampOffForLid());
        servo[1].move(30);
        safe_delay(300);  // Wait for the lid to open before any other axis moves
      }
    #endif

    // 'R' to specify a specific raise. 'R0' indicates no raise, e.g., for recovery.resume
    // When 'R0' is used, there should already be adequate clearance, e.g., from homing Z to max.
    const bool seenR = DISABLED(RMR_X1P_TOWER) && parser.seenval('R');   // RMR (#638): +Z is down, so R would lower the head on the tower

    // Use raise given by 'R' or Z_HOMING_HEIGHT (above the probe trigger point)
    float z_homing_height = seenR ? parser.value_linear_units() : Z_HOMING_HEIGHT;

    // Check for any lateral motion that might require clearance
    const bool may_skate = seenR || NUM_AXIS_GANG(doX, || doY, || TERN0(Z_SAFE_HOMING, doZ), || doI, || doJ, || doK, || doU, || doV, || doW);

    if (seenR && z_homing_height == 0) {
      if (DEBUGGING(LEVELING)) DEBUG_ECHOLNPGM("R0 = No Z raise");
    }
    else if (z_homing_height && may_skate) {
      // Raise Z before homing any other axes and z is not already high enough (never lower z)
      if (DEBUGGING(LEVELING)) DEBUG_ECHOLNPGM("Raise Z before homing:");
      do_z_clearance(z_homing_height);
    }

    // Init BLTouch ahead of any lateral motion, even if not homing with the probe
    TERN_(BLTOUCH, if (may_skate) bltouch.init());

    // Diagonal move first if both are homing
    TERN_(QUICK_HOME, if (doX && doY) quick_home_xy());

    // ============================================================
    //  RMR custom homing order (owner 2026-12-05, #393): Z, lid open, Y, J(B, Syr.Ht),
    //  gripper close, X, U (library tower), I (A, cartridge tower), then K (C, syringe).
    //  U, I and K home only when the G28 names them (#393, #284).
    //  Z, then the lid open (servo 1 -> 30 deg), are handled above (#364).
    //  Below we do: Y -> J -> gripper close -> X -> U -> I
    // ============================================================

    #if HAS_Y_AXIS
      // Home Y (before X)
      if (ENABLED(HOME_Y_BEFORE_X) && !xyHomeRefused && (doY || TERN0(CODEPENDENT_XY_HOMING, doX)) && !stopped())
        homeaxis(Y_AXIS);
    #endif

    // Home J (Syringe Height) — after Y, before X
    #if HAS_J_AXIS
      if (doJ && !stopped()) homeaxis(J_AXIS);
    #endif

    // RMR (#568): the X home runs X down to its switch and never passes the G0/G1 syringe guard, so
    // it needs Y at its rear stop and the syringe up. A bare G28 has just homed both. Checked before
    // the gripper moves, so a refused X home moves nothing.
    // RMR (#545): the X switch first, since homing again does not cure it. The head would reach the
    // frame's left members before the switch (RMR_X_SWITCH_MOVED, Configuration_adv.h).
    #if G28_NO_X_HOME
      if (doX && !xyHomeRefused && !stopped()) {
        xHomeRefused = true;
        SERIAL_ECHO_MSG("Home refused: X switch not checked for Gripper-B (it must click with 5 mm or more between head and frame, then set RMR_X_SWITCH_MOVED)");
      }
    #else
    TERN_(RMR_SYRINGE_GUARD, if (doX && !xyHomeRefused && !stopped()) xHomeRefused = syringe_guard::refusesXHome());
    #endif

    // RMR: Close gripper (servo 0 → 90°) before X homing to prevent collision
    // RMR (#545): Gripper-A only. On Gripper-B servo 0 is planned for the pushers that release a mask
    // or a cartridge, and a G28 must not push one off the head. Their retracted angle is not known
    // yet; until it is, G28 leaves the servo alone.
    #if HAS_SERVOS && RMR_HEAD == RMR_HEAD_GRIPPER_A
      if (doX && !xyHomeRefused && !xHomeRefused && !stopped()) {
        TERN_(Z_CRASH_SENSE, z_crash::killIfTrippedSince(zcrashTripsBefore));   // #447: servo moves bypass the stepper hold
        servo[0].move(90);
        safe_delay(300);  // SERVO_DELAY — wait for gripper to close
      }
    #endif

    // Home X
    if (!xyHomeRefused && !xHomeRefused && (doX || (doY && ENABLED(CODEPENDENT_XY_HOMING) && DISABLED(HOME_Y_BEFORE_X))) && !stopped()) {

      #if ENABLED(DUAL_X_CARRIAGE)

        // Always home the 2nd (right) extruder first
        active_extruder = 1;
        homeaxis(X_AXIS);

        // Remember this extruder's position for later tool change
        inactive_extruder_x = current_position.x;

        // Home the 1st (left) extruder
        active_extruder = 0;
        homeaxis(X_AXIS);

        // Consider the active extruder to be in its "parked" position
        idex_set_parked();

      #else

        homeaxis(X_AXIS);

      #endif
    }

    // Home U (library tower), then I (letter A, cartridge tower): after X, only when named (#393).
    // Each lowers to a clear run of its stack-top beam, then makes one approach (rmr_towers.cpp).
    #if ENABLED(RMR_STORAGE_TOWERS)
      if (doU && !stopped()) rmr_towers::home(U_AXIS);
      if (doI && !stopped()) rmr_towers::home(I_AXIS);
    #elif ENABLED(RMR_X1P_TOWER)
      if ((doU || doI) && !stopped()) x1p_tower::home(doU, doI);   // RMR (#638): fork, then elevator, only when named
    #elif HAS_I_AXIS
      if (doI) homeaxis(I_AXIS);
    #endif

    #if HAS_Y_AXIS
      // Home Y (after X) — only if HOME_Y_BEFORE_X is disabled
      if (DISABLED(HOME_Y_BEFORE_X) && doY && !xyHomeRefused)
        homeaxis(Y_AXIS);
    #endif

    TERN_(IMPROVE_HOMING_RELIABILITY, end_slow_homing(saved_motion_state));

    #if ENABLED(FOAMCUTTER_XYUV)
      // skip homing of unused Z axis for foamcutters
      if (doZ) set_axis_is_at_home(Z_AXIS);
    #else
      // Home Z last if homing towards the bed
      #if HAS_Z_AXIS && DISABLED(HOME_Z_FIRST)
        if (doZ) {
          #if ANY(Z_MULTI_ENDSTOPS, Z_STEPPER_AUTO_ALIGN)
            stepper.set_all_z_lock(false);
            stepper.set_separate_multi_axis(false);
          #endif

          #if ENABLED(Z_SAFE_HOMING)
            if (TERN1(POWER_LOSS_RECOVERY, !parser.seen_test('H'))) home_z_safely(); else homeaxis(Z_AXIS);
          #else
            homeaxis(Z_AXIS);
          #endif
          TERN_(HAS_BED_PROBE, probe.move_z_after_homing());
        }
      #endif

      // I, J and (with RMR_STORAGE_TOWERS) U already homed above in RMR custom order
      SECONDARY_AXIS_CODE(
        NOOP, /* I — already homed */
        NOOP, /* J — already homed */
        if (doK && !stopped()) homeaxis(K_AXIS),   // only when the G28 named C (see doK above)
        if (NONE(RMR_STORAGE_TOWERS, RMR_X1P_TOWER) && doU) homeaxis(U_AXIS),   // U homed above (#393)
        if (doV) homeaxis(V_AXIS),
        if (doW) homeaxis(W_AXIS)
      );
    #endif

    #if ENABLED(Z_CRASH_SENSE)
      }   // RMR (#447): end of the axes skipped by a crash-input refusal
    #endif

    sync_plan_position();

  #endif

  /**
   * Preserve DXC mode across a G28 for IDEX printers in DXC_DUPLICATION_MODE.
   * This is important because it lets a user use the LCD Panel to set an IDEX Duplication mode, and
   * then print a standard GCode file that contains a single print that does a G28 and has no other
   * IDEX specific commands in it.
   */
  #if ENABLED(DUAL_X_CARRIAGE)

    if (idex_is_duplicating()) {

      TERN_(IMPROVE_HOMING_RELIABILITY, saved_motion_state = begin_slow_homing());

      // Always home the 2nd (right) extruder first
      active_extruder = 1;
      homeaxis(X_AXIS);

      // Remember this extruder's position for later tool change
      inactive_extruder_x = current_position.x;

      // Home the 1st (left) extruder
      active_extruder = 0;
      homeaxis(X_AXIS);

      // Consider the active extruder to be parked
      idex_set_parked();

      dual_x_carriage_mode = IDEX_saved_mode;
      set_duplication_enabled(IDEX_saved_duplication_state);

      TERN_(IMPROVE_HOMING_RELIABILITY, end_slow_homing(saved_motion_state));
    }

  #endif // DUAL_X_CARRIAGE

  endstops.not_homing();

  // Clear endstop state for polled stallGuard endstops
  TERN_(SPI_ENDSTOPS, endstops.clear_endstop_state());

  // Move to a height where we can use the full xy-area
  TERN_(DELTA_HOME_TO_SAFE_ZONE, do_blocking_move_to_z(delta_clip_start_height));

  TERN_(CAN_SET_LEVELING_AFTER_G28, if (leveling_restore_state) set_bed_leveling_enabled());

  restore_feedrate_and_scaling();

  // Restore the active tool after homing
  #if HAS_MULTI_HOTEND && (DISABLED(DELTA) || ENABLED(DELTA_HOME_TO_SAFE_ZONE))
    tool_change(old_tool_index, TERN(PARKING_EXTRUDER, !pe_final_change_must_unpark, DISABLED(DUAL_X_CARRIAGE)));   // Do move if one of these
  #endif

  #if HAS_HOMING_CURRENT
    if (DEBUGGING(LEVELING)) DEBUG_ECHOLNPGM("Restore driver current...");
    #if HAS_CURRENT_HOME(X)
      stepperX.rms_current(tmc_save_current_X);
    #endif
    #if HAS_CURRENT_HOME(X2)
      stepperX2.rms_current(tmc_save_current_X2);
    #endif
    #if HAS_CURRENT_HOME(Y)
      stepperY.rms_current(tmc_save_current_Y);
    #endif
    #if HAS_CURRENT_HOME(Y2)
      stepperY2.rms_current(tmc_save_current_Y2);
    #endif
    #if HAS_CURRENT_HOME(Z) && ENABLED(DELTA)
      stepperZ.rms_current(tmc_save_current_Z);
    #endif
    #if HAS_CURRENT_HOME(I)
      stepperI.rms_current(tmc_save_current_I);
    #endif
    #if HAS_CURRENT_HOME(J)
      stepperJ.rms_current(tmc_save_current_J);
    #endif
    #if HAS_CURRENT_HOME(K)
      stepperK.rms_current(tmc_save_current_K);
    #endif
    #if HAS_CURRENT_HOME(U)
      stepperU.rms_current(tmc_save_current_U);
    #endif
    #if HAS_CURRENT_HOME(V)
      stepperV.rms_current(tmc_save_current_V);
    #endif
    #if HAS_CURRENT_HOME(W)
      stepperW.rms_current(tmc_save_current_W);
    #endif
    #if SENSORLESS_STALLGUARD_DELAY
      safe_delay(SENSORLESS_STALLGUARD_DELAY); // Short delay needed to settle
    #endif
  #endif // HAS_HOMING_CURRENT

  ui.refresh();

  TERN_(HAS_DWIN_E3V2_BASIC, DWIN_HomingDone());
  TERN_(EXTENSIBLE_UI, ExtUI::onHomingDone());

  #if ENABLED(Z_CRASH_SENSE)
    // RMR (#447): z_crash::task() kills on a trip after the Z home as soon as idle() runs; this
    // check is the backstop for a trip that idle() has not handled yet.
    z_crash::setHoming(false);
    z_crash::killIfTrippedSince(zcrashTripsBefore);
  #endif

  // RMR (#569): a motor-power loss during this G28 that idle() has not handled yet, or that no homing
  // move ran into. Handle it, then kill, as after the lid check (gotcha 2): the lock below must not clear.
  #if ENABLED(RMR_MOTOR_POWER_REQUIRED)
    motor_power::task();
    if (motor_power::loss_count() != lossesAtStart) kill(GET_TEXT_F(MSG_KILL_HOMING_FAILED));
  #endif

  // RMR (#447): a G28 refused for an open crash input homed nothing but Z, so it clears no lock.
  // RMR (#404): the motor-power lock clears only with X, Y, Z and B all homed. Until then G0/G1 lets only
  // the way out from under the syringe pass (G0_G1.cpp).
  // RMR (#545): one that asked for X in a build with no X home keeps the Z crash lock too.
  if (TERN1(Z_CRASH_SENSE, !zcrashRefused) && !(G28_NO_X_HOME && xHomeRefused)) {
    #if ENABLED(MOTOR_POWER_SENSE)
      if ((G28_NO_X_HOME || G28_HAS_HOMED(X, false)) && G28_HAS_HOMED(Y, false) && G28_HAS_HOMED(Z, false) && G28_HAS_HOMED(J, false))
        motor_power::clear_rehome();                     // homing restored position after a motor-power fault
    #endif
    TERN_(Z_CRASH_SENSE, z_crash::homed());                // clears the Z crash lock if Z is homed and the switch is closed (#447)
  }

  report_current_position();

  if (ENABLED(NANODLP_Z_SYNC) && (doZ || ENABLED(NANODLP_ALL_AXIS)))
    SERIAL_ECHOLNPGM(STR_Z_MOVE_COMP);

  TERN_(FULL_REPORT_TO_HOST_FEATURE, set_and_report_grblstate(old_grblstate));

}
