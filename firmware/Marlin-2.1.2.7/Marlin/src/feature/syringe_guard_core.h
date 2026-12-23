/**
 * syringe_guard_core.h - RMR syringe guard: the path test and the X home rule (issue #568)
 *
 * Plain C++ with no Marlin includes, so the same code builds for the Mega and on a host
 * (tools/syringe_guard_host_test.py runs it against ui/tests/syringe-guard-vectors.json, which
 * the UI pages' mirror must answer the same way). The RMR_SYRINGE_* limits come from
 * Configuration_adv.h.
 *
 * Three regions in (X, Y, B), native coordinates, Z not looked at:
 *   beam     Y above RMR_SYRINGE_BEAM_Y and B above RMR_SYRINGE_B_UP, any X
 *   column   X below RMR_SYRINGE_SIDE_X and Y above RMR_SYRINGE_COLUMN_Y, any B
 *            (only with RMR_SYRINGE_COLUMN, the syringe at its new place)
 *   head     X below RMR_SYRINGE_SIDE_X and B above RMR_SYRINGE_B_UP, any Y
 * Each is an open box that runs on forever toward low X, high Y or high B. So a move that does
 * not lower X, raise Y or raise B can never enter one or go deeper into one: that is the one way
 * out of all three, and also the one kind of move allowed before X, Y and B are homed.
 *
 * Float only: on the AVR a double is a float, and the host test uses float as well. The regions
 * are arguments of an inline call, not a table, so they take no static RAM.
 */
#pragma once

#include "keepout_core.h"   // makeSegment(), segmentEntry(), CoordEps

namespace syringe_core {

  enum Result : uint8_t { ALLOWED = 0, BEAM, COLUMN, HEAD, NOT_HOMED };

  constexpr float Far = 1e5f;   // mm, beyond every axis

  // A limit is passed only beyond this (mm). 200 jogs of 0.1 add up to 20.00004 in float, and M114
  // shows two decimals: a position shown as exactly on a limit is allowed.
  constexpr float Tol = 0.01f;

  // The move does not lower X, raise Y or raise B. p is (X, Y, B).
  inline bool wayOut(const float p0[3], const float p1[3]) {
    constexpr float e = keepout_core::CoordEps;
    return p1[0] >= p0[0] - e && p1[1] <= p0[1] + e && p1[2] <= p0[2] + e;
  }

  // The segment has a stretch with X below xTop, Y above yLow and B above bLow, its start included.
  inline bool enters(const keepout_core::Segment &s, const float xTop, const float yLow, const float bLow) {
    const float lo[3] = { -Far, yLow + Tol, bLow + Tol }, hi[3] = { xTop - Tol, Far, Far };
    float t;
    return keepout_core::segmentEntry(s, lo, hi, t);
  }

  // p0 is where the move starts, p1 the clamped destination. homed: X, Y and B have all homed.
  // Where several regions are hit, the first of beam, column, head is named.
  inline Result test(const float p0[3], const float p1[3], const bool homed) {
    if (wayOut(p0, p1)) return ALLOWED;
    if (!homed) return NOT_HOMED;
    const float a[4] = { p0[0], p0[1], p0[2], 0 }, b[4] = { p1[0], p1[1], p1[2], 0 };
    keepout_core::Segment s;
    keepout_core::makeSegment(a, b, 0, s);   // kb 0: the third coordinate is taken as it is, here B
    if (enters(s, Far, RMR_SYRINGE_BEAM_Y, RMR_SYRINGE_B_UP)) return BEAM;
    #ifdef RMR_SYRINGE_COLUMN
      if (enters(s, RMR_SYRINGE_SIDE_X, RMR_SYRINGE_COLUMN_Y, -Far)) return COLUMN;
    #endif
    if (enters(s, RMR_SYRINGE_SIDE_X, -Far, RMR_SYRINGE_B_UP)) return HEAD;
    return ALLOWED;
  }

  // The X home runs X down to its switch and never passes the test above. It needs Y at its rear
  // stop (yRear, where Y homes) and the syringe up, both homed. The first thing missing is named.
  enum XHome : uint8_t { X_MAY_HOME = 0, Y_NOT_HOMED, Y_NOT_REAR, B_NOT_HOMED, B_DOWN };

  inline XHome xHome(const float y, const float yRear, const bool yHomed, const float b, const bool bHomed) {
    if (!yHomed) return Y_NOT_HOMED;
    if (y > yRear + float(RMR_SYRINGE_REAR_TOL)) return Y_NOT_REAR;
    if (!bHomed) return B_NOT_HOMED;
    if (b > float(RMR_SYRINGE_B_UP) + Tol) return B_DOWN;
    return X_MAY_HOME;
  }

} // namespace syringe_core
