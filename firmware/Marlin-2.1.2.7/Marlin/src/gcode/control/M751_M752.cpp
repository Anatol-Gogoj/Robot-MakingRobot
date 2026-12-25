/**
 * M751_M752.cpp — Spincoater datum and homing commands
 *
 * Both boot the link on first use and again after a motor-power loss
 * (boot(): Vbus probe and mode writes only, no search and no motion,
 * docs/adr/0026 D1, issue #132).
 *
 * M751: Set current encoder position as 0° datum (Set Home)
 *   - Refused until an index search has referenced the frame:
 *     ERR: Frame not referenced; run M752, then M751 (issue #45)
 *   - Reads current ODrive position, stores as homePos
 *   - Emits TELEM with DEG=0.00
 *   - Ends OK: HOME_SET, or ERR: HOME_SET_FAILED
 *
 * M752: Encoder index search (Index Home), rotates the chuck
 *   - Runs ODrive ENCODER_INDEX_SEARCH, which references the frame
 *   - With a datum: trapezoidal settle back to it, ends OK: INDEX_COMPLETE
 *   - With no datum: settle skipped, ends OK: FRAME_REFERENCED (never adopts
 *     a datum, docs/adr/0026 D2)
 *   - Any failure ends ERR: INDEX_HOME_FAILED
 *   - Refused before the boot, with ERR: SPIN_HEAD_LOW and no terminal marker,
 *     while the head is low or Z is not homed (issue #567)
 *   - Never sets or clears the datum
 */

#include "../../inc/MarlinConfig.h"

#if ENABLED(SPINCOATER)

#include "../gcode.h"
#include "../../feature/spincoater.h"
#if ENABLED(RMR_GUARDS)
  #include "../../feature/rmr_guards.h"
#endif

void GcodeSuite::M751() {
  // Boot ODrive if not already initialized
  if (!Spincoater::isReady()) {
    SERIAL_ECHOLNPGM("echo:SPIN STATE:BOOTING");
    if (!Spincoater::boot()) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: ODrive boot failed");
      return;
    }
  }

  // doSetHome() emits its own DATA/TELEM/ERR detail; add a terminal marker so
  // a failed M751 is visible to the UIs and to program runners. Issue #41.
  if (!Spincoater::doSetHome())
    SERIAL_ECHOLNPGM("echo:SPIN ERR: HOME_SET_FAILED");
}

void GcodeSuite::M752() {
  // The search and the settle turn the chuck: not under a low head (issue #567)
  TERN_(RMR_GUARDS, if (rmr_guards::refusesChuck()) return);

  // Boot ODrive if not already initialized
  if (!Spincoater::isReady()) {
    SERIAL_ECHOLNPGM("echo:SPIN STATE:BOOTING");
    if (!Spincoater::boot()) {
      SERIAL_ECHOLNPGM("echo:SPIN ERR: ODrive boot failed");
      return;
    }
  }

  // doIndexHome() emits its own STATE/DATA/TELEM detail and, when it
  // settled, OK: INDEX_COMPLETE. The other two outcomes need a terminal
  // marker here. A failure must not be silently discarded (issues #41/#43):
  // a program that runs M752 before M751 would otherwise coat every layer
  // against a datum that was never index-referenced. A completed search with
  // no datum is a success: the frame is referenced and M751 may now set the
  // zero (docs/adr/0026 D2, issue #45).
  switch (Spincoater::doIndexHome()) {
    case Spincoater::IndexHomeResult::Settled:
      break;
    case Spincoater::IndexHomeResult::ReferencedNoDatum:
      SERIAL_ECHOLNPGM("echo:SPIN OK: FRAME_REFERENCED");
      break;
    case Spincoater::IndexHomeResult::Failed:
      SERIAL_ECHOLNPGM("echo:SPIN ERR: INDEX_HOME_FAILED");
      break;
  }
}

#endif // SPINCOATER
