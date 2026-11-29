/**
 * M754.cpp — Spincoater ODrive configuration dump
 *
 * Reads a fixed list of ODrive properties over Serial2 and prints them in one
 * block, one "echo:SPIN CFG: <property> = <raw reply>" line per property.
 *
 * WHY THIS EXISTS
 *   Run sheet Task 2 answers the question the spin coater's homing bug hangs
 *   on: after an index search, does pos_estimate return to ~0, or hold its
 *   pre-search value? Answering it normally means odrivetool over the ODrive's
 *   native USB.
 *
 *   On 2026-08-13 that USB link failed with "can't set config #1, error -71"
 *   and no software reset would recover it, while the Serial2 UART link stayed
 *   healthy (M753 returned 24.118456 V in 5 ms). The ODrive's processor was
 *   fine; only its USB peripheral was broken.
 *
 *   This command reads the same properties over the link that still works, so
 *   a dead USB port cannot block the investigation. It is also simply more
 *   convenient: the answer arrives in the same serial session already open.
 *
 *   Issue #201 added three groups:
 *   - the index search's speed. ENCODER_INDEX_SEARCH turns the motor open loop
 *     with axis0.config.calibration_lockin (ODrive 0.6.11 API: "Open-loop
 *     lock-in parameters used for encoder offset calibration, hall
 *     calibration, and index search"). Its vel is in erev/s (electrical), so
 *     the chuck's RPM is |vel| * 60 / 7 for the D5312s's 7 pole pairs. This is
 *     what ADR-0017's 120 RPM lid rule needs.
 *   - the DC bus and regen limits. M750 brakes actively in its ramp-down, the
 *     ODrive shares the 24 V supply with the steppers and the DIN converters,
 *     and no brake resistor is known to be fitted. Board-level regen trips
 *     DC_BUS_OVER_REGEN_CURRENT when ibus is more negative than
 *     config.dc_max_negative_current; motor-level when the axis bus current
 *     is more negative than axis0.config.I_bus_hard_min.
 *   - the axis watchdog, for issue #81.
 *
 * SAFETY
 *   Read-only, by construction. It calls Spincoater::init() — which only opens
 *   the port — never boot(), and issues only 'r' queries. Nothing is armed,
 *   nothing is written, and the motor does not turn.
 *
 *   A general write passthrough was deliberately NOT built (docs/adr/0004). It
 *   would let anyone type 'w axis0.requested_state 8' into the UI's raw G-code
 *   box and spin the chuck.
 *
 * BLOCKING TIME
 *   Each query waits up to 500 ms in readRaw(). On a healthy link one query
 *   takes a few ms, so the whole dump takes well under a second. If the first
 *   three queries (the firmware version) all give no reply, the link is taken
 *   as down and the dump stops there, so a dead link costs 1.5 s, not the
 *   whole list. An intermittent link can still cost up to 500 ms per property.
 *
 * READING THE OUTPUT
 *   index_offset_valid is the one that matters for homing. If it is False, the
 *   encoder was never position-referenced, 't 0 <x>' drives to the power-on
 *   shaft angle rather than to a fixed datum, and the two-phase homing design
 *   rests on a false premise — see issues #45, #52, #54 and #55.
 *
 *   gpio10_mode must be 0 (DIGITAL). 17 (AUTO) means the Z pulse is never
 *   sampled at all, a documented S1 + AMT-10x failure mode.
 *
 *   A property the firmware does not have answers "invalid property", which
 *   is printed as-is. vbus_voltage and ibus are one snapshot at rest: a peak
 *   during a ramp-down needs a scope or a min/max meter.
 */

#include "../../inc/MarlinConfig.h"

#if ENABLED(SPINCOATER)

#include "../gcode.h"
#include "../../feature/spincoater.h"
#include "../../MarlinCore.h"       // idle()

// Property names live in PROGMEM: RAM is the tighter constraint on this board
// and these strings total over a kilobyte. An entry that starts with '-' is a
// section heading: it is printed, not queried.
//
// Encoder reference (PR #70)
static const char P00[] PROGMEM = "fw_version_major";
static const char P01[] PROGMEM = "fw_version_minor";
static const char P02[] PROGMEM = "fw_version_revision";
static const char P03[] PROGMEM = "config.gpio10_mode";
static const char P04[] PROGMEM = "axis0.commutation_mapper.config.use_index_gpio";
static const char P05[] PROGMEM = "axis0.commutation_mapper.config.index_gpio";
static const char P06[] PROGMEM = "axis0.pos_vel_mapper.config.use_index_gpio";
static const char P07[] PROGMEM = "axis0.pos_vel_mapper.config.index_gpio";
static const char P08[] PROGMEM = "axis0.pos_vel_mapper.config.index_offset";
static const char P09[] PROGMEM = "axis0.pos_vel_mapper.config.index_offset_valid";
static const char P10[] PROGMEM = "axis0.config.startup_encoder_index_search";
static const char P11[] PROGMEM = "inc_encoder0.config.cpr";
static const char P12[] PROGMEM = "axis0.pos_estimate";
static const char P13[] PROGMEM = "axis0.vel_estimate";
static const char P14[] PROGMEM = "axis0.current_state";

// Index search speed (issue #201). vel in erev/s, accel in erev/s^2,
// current in A; ramp_time and ramp_distance are documented as UNUSED.
static const char H20[] PROGMEM = "--- index search lock-in (vel erev/s, chuck RPM = |vel|*60/7) ---";
static const char P20[] PROGMEM = "axis0.config.calibration_lockin.vel";
static const char P21[] PROGMEM = "axis0.config.calibration_lockin.accel";
static const char P22[] PROGMEM = "axis0.config.calibration_lockin.current";
static const char P23[] PROGMEM = "axis0.config.calibration_lockin.ramp_time";
static const char P24[] PROGMEM = "axis0.config.calibration_lockin.ramp_distance";
static const char P25[] PROGMEM = "axis0.config.index_search_at_target_vel_only";

// DC bus and regen (issue #201): currents in A, voltages in V.
static const char H30[] PROGMEM = "--- DC bus and regen (A, V) ---";
static const char P30[] PROGMEM = "config.dc_max_positive_current";
static const char P31[] PROGMEM = "config.dc_max_negative_current";
static const char P32[] PROGMEM = "config.max_regen_current";
static const char P33[] PROGMEM = "config.dc_bus_overvoltage_trip_level";
static const char P34[] PROGMEM = "config.dc_bus_undervoltage_trip_level";
static const char P35[] PROGMEM = "config.brake_resistor0.enable";
static const char P36[] PROGMEM = "config.brake_resistor0.resistance";
static const char P37[] PROGMEM = "axis0.config.I_bus_hard_min";
static const char P38[] PROGMEM = "axis0.config.I_bus_hard_max";
static const char P39[] PROGMEM = "axis0.config.motor.current_soft_max";
static const char P40[] PROGMEM = "vbus_voltage";
static const char P41[] PROGMEM = "ibus";

// Faults: what the last disarm was, without clearing it (gotcha 23).
static const char H50[] PROGMEM = "--- faults (not cleared) ---";
static const char P50[] PROGMEM = "axis0.active_errors";
static const char P51[] PROGMEM = "axis0.disarm_reason";

// Watchdog (issue #81): timeout in s.
static const char H60[] PROGMEM = "--- axis watchdog (s) ---";
static const char P60[] PROGMEM = "axis0.config.enable_watchdog";
static const char P61[] PROGMEM = "axis0.config.watchdog_timeout";

static const char* const SPIN_CFG_PROPS[] PROGMEM = {
  P00, P01, P02, P03, P04, P05, P06, P07, P08, P09, P10, P11, P12, P13, P14,
  H20, P20, P21, P22, P23, P24, P25,
  H30, P30, P31, P32, P33, P34, P35, P36, P37, P38, P39, P40, P41,
  H50, P50, P51,
  H60, P60, P61
};

// Longest property name above is 46 characters; headings are longer but are
// printed straight from flash and never copied here. 64 leaves headroom
// without being careless with a stack buffer on a board with 8 KB of RAM.
#define SPIN_PROP_BUFLEN 64

// The first three entries are the firmware version. If none of them answers,
// the link is down and the rest of the list would only add 500 ms per entry.
#define SPIN_CFG_LINK_PROBES 3

static_assert(sizeof(P04) <= SPIN_PROP_BUFLEN, "M754 property name too long");
static_assert(sizeof(P09) <= SPIN_PROP_BUFLEN, "M754 property name too long");
static_assert(sizeof(P24) <= SPIN_PROP_BUFLEN, "M754 property name too long");
static_assert(sizeof(P25) <= SPIN_PROP_BUFLEN, "M754 property name too long");

void GcodeSuite::M754() {

  // init() only opens the port. It does NOT boot(), so no index search and
  // no motion. This is what makes the command safe to run unattended.
  Spincoater::init();

  SERIAL_ECHOLNPGM("echo:SPIN CFG: === ODRIVE CONFIGURATION ===");

  const uint8_t count = sizeof(SPIN_CFG_PROPS) / sizeof(SPIN_CFG_PROPS[0]);
  uint8_t queried = 0, failures = 0;

  for (uint8_t i = 0; i < count; ++i) {
    // Each readRaw can wait up to its own timeout. Pet the watchdog between
    // queries rather than relying on the short reply loops to do it.
    idle();

    const char* const pname = (const char*)pgm_read_ptr(&SPIN_CFG_PROPS[i]);

    if (pgm_read_byte(pname) == '-') {
      SERIAL_ECHOPGM("echo:SPIN CFG: ");
      SERIAL_ECHOLNPGM_P(pname);
      continue;
    }

    char prop[SPIN_PROP_BUFLEN];
    strncpy_P(prop, pname, SPIN_PROP_BUFLEN - 1);
    prop[SPIN_PROP_BUFLEN - 1] = '\0';

    String value = Spincoater::readRaw(prop);
    queried++;

    SERIAL_ECHOPGM("echo:SPIN CFG: ");
    SERIAL_ECHO(prop);
    SERIAL_ECHOPGM(" = ");
    if (value.length() == 0) {
      // An empty reply means no answer within the read timeout. A property
      // this firmware version does not have answers "invalid property" and
      // lands in the branch below, so a missing property is not confused with
      // a dead link.
      SERIAL_ECHOLNPGM("<no reply>");
      failures++;
    }
    else {
      SERIAL_ECHOLN(value.c_str());
    }

    if (queried == SPIN_CFG_LINK_PROBES && failures == queried) break;
  }

  if (failures == queried) {
    SERIAL_ECHOLNPGM("echo:SPIN CFG: >>> NO REPLIES AT ALL <<<");
    SERIAL_ECHOLNPGM("echo:SPIN CFG: The UART link is down. Run M753 first.");
  }
  else if (failures) {
    SERIAL_ECHOPGM("echo:SPIN CFG: ");
    SERIAL_ECHO(failures);
    SERIAL_ECHOLNPGM(" propertie(s) gave no reply -- the link dropped replies; run M754 again.");
  }

  SERIAL_ECHOLNPGM("echo:SPIN CFG: === END ===");
}

#endif // SPINCOATER
