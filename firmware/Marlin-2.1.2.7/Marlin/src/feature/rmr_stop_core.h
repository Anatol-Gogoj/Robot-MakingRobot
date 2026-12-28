/**
 * rmr_stop_core.h - RMR: what a Stop (M410) does to the commands sent before it (issue #594)
 *
 * Plain C++ with no Marlin includes, so the same code builds for the Mega and on a host
 * (tools/rmr_stop_host_test.py).
 *
 * A Stop acts as soon as its last byte arrives: the emergency parser sees it in the serial
 * interrupt. The M410 line itself also goes through the serial buffer and the command queue, in
 * order. So the lines still waiting in front of it are exactly the ones sent before the Stop.
 * Counter counts both ends: +1 when the interrupt sees an M410, +1 when a queued M410 line comes up.
 * While the two differ, a Stop is pending, and starts() says which commands are skipped. It does
 * not matter when Temperature::task() acts on the Stop, and two Stops in a row work.
 */
#pragma once

#include <stdint.h>

namespace rmr_stop_core {

  // One byte each, so the main code reads 'seen' in one step while the interrupt writes it. They
  // wrap together. 255 M410 lines cannot wait at once: the serial buffer holds 128 bytes. No
  // constructor: this lives in zeroed static memory.
  struct Counter {
    volatile uint8_t seen;    // M410 lines the serial interrupt saw. Written there only
    uint8_t done;             // M410 lines that left the queue, or were lost. Main code only

    void received()      { seen = seen + 1; }
    bool pending() const { return seen != done; }
    void dispatched()    { if (pending()) ++done; }

    // An M410 line can be lost on its way to the queue: the serial buffer overflowed, the line was
    // rejected, or the queue was cleared. Then no line will ever come up for it. Called with a test
    // that says whether nothing at all waits any more. 'seen' is read before that test: an M410
    // that arrives during it counts as not yet handled, and stays pending.
    template<typename Test> void forgetLost(Test nothingWaits) {
      const uint8_t s = seen;
      if (s != done && nothingWaits()) done = s;
    }
  };

  // A parsed command, as far as starts() needs it.
  struct Line {
    char letter;
    uint16_t code;
    bool hasS;        // an S word with a value
    int16_t angle;    // M280: that value
    uint8_t level;    // M42: that value, clamped to 0..255 as M42 does
    bool hasT;        // M42: a T word with a value
    uint8_t mode;     //      and that value
    bool relay;       // M42: P is the pin of the UV lamp or of the solenoid valve
    uint8_t offLevel; //      and the level that turns it off
  };

  // The command starts something, or records a position that a skipped move or home never reached,
  // or only waits. Everything else (a lamp-off, G90, G91, M84, reports, M118) runs after a Stop.
  inline bool starts(const Line &l) {
    if (l.letter == 'G') switch (l.code) {
      case 0: case 1: case 28:      // moves and homes
      case 92:                      // records a position
      case 4:                       // a dwell: a lamp-off behind it would wait for its end
        return true;
      default: return false;
    }
    if (l.letter == 'M') switch (l.code) {
      case 0: case 1: case 226:     // waits, as G4: for M108, for a pin
      case 428:                     // records a position
      case 750: case 752:           // the chuck turns
      case 751: case 758:           // record a position
      #ifdef RMR_X1P_TOWER
        case 760: case 761:         // the storage tower moves (#638)
      #endif
        return true;
      case 280: return l.hasS && l.angle >= 0;                  // below 0 only releases the servo
      case 42:
        if (!l.relay) return (l.hasS && l.level > 0) || l.hasT;
        return !(l.hasS && l.level == l.offLevel && (!l.hasT || l.mode == 1));   // T1 is an output, as without T
      default: return false;
    }
    return false;
  }

} // namespace rmr_stop_core
