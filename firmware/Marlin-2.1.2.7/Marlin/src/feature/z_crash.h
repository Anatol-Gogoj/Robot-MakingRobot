/**
 * z_crash.h - RMR always-on Z crash input (issue #447, the firmware half of #446)
 *
 * An NC switch in Gripper-B's ring float opens when the head is pushed up against something
 * on a Z descent (a storage stack, a tower column). The input is sampled in the ~1 kHz
 * temperature ISR with its own debounce (never the shared endstop noise filter). Its debounced
 * closed -> open edge (a trip) stops all motion, clears the command queue, unhomes Z and locks
 * G0/G1 until a G28 homes Z with the switch closed again. While it reads open, G0/G1 is refused
 * except a Z-only move up. See Configuration_adv.h (Z_CRASH_SENSE) and claude.md gotcha 32.
 */
#pragma once

#include "../inc/MarlinConfig.h"

#if ENABLED(Z_CRASH_SENSE)

namespace z_crash {
  // Set by poll() on a trip, cleared by task() once the planner is empty. While it is set the
  // stepper ISR takes no new block (Stepper::block_phase_isr()), so queued moves never start.
  extern volatile bool pending;
  FORCE_INLINE bool holdSteppers() { return pending; }

  void poll();           // ~1 kHz, from Temperature::isr(): sample, debounce, abort the block on a trip
  void task();           // idle(): the main-context part of a trip (planner, queue, Z unhomed, one line)
  void resync();         // G28 start (planner idle): position from the stepper counts, if a trip left it stale
  bool isOpen();         // true = the input reads open (tripped, broken lead, unwired), debounced
  bool locked();         // true = a trip happened; G0/G1 refused until G28 clears it
  uint8_t tripCount();   // trips since reset, wraps; G28 compares it across itself
  void homed();          // G28 end: clears the lock if Z is homed and the input reads closed
  void setHoming(bool on); // G28, after its Z home until its end: a trip handled meanwhile calls kill()
  void killIfTrippedSince(uint8_t before); // G28: kill() if a trip came since 'before', after its line
}

#endif // Z_CRASH_SENSE
