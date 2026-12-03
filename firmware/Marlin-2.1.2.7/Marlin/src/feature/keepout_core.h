/**
 * keepout_core.h - RMR keep-out gate: the segment test itself (ADR-0023, issue #285)
 *
 * Plain C++ with no Marlin includes, so the same code builds for the Mega and on a host
 * (tools/keepout_host_test.py runs it against the generator's test vectors).
 *
 * A zone is an open box in (X, Y, w), w = Z - kB * B, in native machine coordinates.
 * The port follows tools/build_head_interface.py SegmentEntry(), Inside(), ExitOk() and
 * Gate(), and must give the same answers as that reference on its test vectors. Two numbers differ
 * on purpose: "no move" is a delta under CoordEps (1e-4 mm, below one microstep) and "no entry" a
 * t window under TEps (1e-6), where the reference, in doubles, uses 1e-9 for both.
 *
 * Float only: on the AVR a double is a float, and the host test uses float as well, so
 * both see the same rounding.
 */
#pragma once

#include <stdint.h>

namespace keepout_core {

  struct Zone {
    float x0, x1, y0, y1, w0, w1;
    uint8_t kb;   // 1: the zone rides with B (w = Z - B); 0: fixed (w = Z)
  };

  // Gate results
  enum Result : uint8_t {
    ALLOWED      = 0,
    ENTERS       = 1,   // the segment enters zone 'idx' (the one entered first)
    START_INSIDE = 2,   // the start lies inside zone 'idx' and the move does not leave it the short way
    NOT_HOMED    = 3    // X, Y, Z or B was never homed, and the move is not a single-axis Z or B move toward 0
  };

  // Coordinate deltas below this are "no move" (mm); t windows below TEps are "no entry".
  constexpr float CoordEps = 1e-4f;
  constexpr float TEps = 1e-6f;

  // p is (X, Y, Z, B). c gets (X, Y, w) for the zone's kB.
  inline void zoneCoords(const float p[4], const uint8_t kb, float c[3]) {
    c[0] = p[0];
    c[1] = p[1];
    c[2] = kb ? p[2] - p[3] : p[2];
  }

  inline void zoneBounds(const Zone &z, float lo[3], float hi[3]) {
    lo[0] = z.x0; hi[0] = z.x1;
    lo[1] = z.y0; hi[1] = z.y1;
    lo[2] = z.w0; hi[2] = z.w1;
  }

  // True if the start point lies strictly inside the open zone.
  inline bool inside(const float a[3], const float lo[3], const float hi[3]) {
    for (uint8_t k = 0; k < 3; k++)
      if (!(lo[k] < a[k] && a[k] < hi[k])) return false;
    return true;
  }

  // The segment a -> b in one zone frame (kB 0 or 1), with the reciprocals of its deltas taken once
  // per move, so a zone costs multiplies, not divides.
  struct Segment {
    float a[3], b[3], inv[3];
    bool still[3];   // no move along this coordinate
  };

  inline void makeSegment(const float p0[4], const float p1[4], const uint8_t kb, Segment &s) {
    zoneCoords(p0, kb, s.a);
    zoneCoords(p1, kb, s.b);
    for (uint8_t k = 0; k < 3; k++) {
      const float d = s.b[k] - s.a[k];
      s.still[k] = d > -CoordEps && d < CoordEps;
      s.inv[k] = s.still[k] ? 0.0f : 1.0f / d;
    }
  }

  // Parameter t in [0, 1) at which the segment enters the open zone; false if it never does.
  inline bool segmentEntry(const Segment &s, const float lo[3], const float hi[3], float &tEntry) {
    float t0 = 0.0f, t1 = 1.0f;
    for (uint8_t k = 0; k < 3; k++) {
      if (s.still[k]) {
        if (s.a[k] <= lo[k] || s.a[k] >= hi[k]) return false;
        continue;
      }
      float ta = (lo[k] - s.a[k]) * s.inv[k], tb = (hi[k] - s.a[k]) * s.inv[k];
      if (ta > tb) { const float x = ta; ta = tb; tb = x; }
      if (ta > t0) t0 = ta;
      if (tb < t1) t1 = tb;
      if (t1 - t0 <= TEps) return false;
    }
    tEntry = t0;
    return true;
  }

  // From inside a zone: the move leaves it the shortest way along one of its coordinates, through
  // the face nearer the start, or does not move in the zone's coordinates at all.
  inline bool exitOk(const float a[3], const float b[3], const float lo[3], const float hi[3]) {
    int8_t moved = -1;
    for (uint8_t k = 0; k < 3; k++) {
      const float d = b[k] - a[k];
      if (d > CoordEps || d < -CoordEps) {
        if (moved >= 0) return false;   // more than one coordinate moves
        moved = k;
      }
    }
    if (moved < 0) return true;
    const uint8_t k = moved;
    const bool nearLo = (a[k] - lo[k]) <= (hi[k] - a[k]);
    return nearLo ? (b[k] <= lo[k]) : (b[k] >= hi[k]);
  }

  // The not-homed rule: only a single-axis move of Z or B toward 0 passes.
  inline bool unhomedMoveOk(const float p0[4], const float p1[4]) {
    int8_t moved = -1;
    for (uint8_t k = 0; k < 4; k++) {
      if (p1[k] != p0[k]) {
        if (moved >= 0) return false;
        moved = k;
      }
    }
    return (moved == 2 || moved == 3) && p1[moved] < p0[moved];
  }

  // The gate. p0 is the current position, p1 the clamped destination, both (X, Y, Z, B) native.
  // getZone(i, z) fills zone i (from PROGMEM on the AVR). idx gets the zone the result names.
  // Zones are walked in table order. A start-inside failure is reported at once, for the first
  // such zone; otherwise the zone with the smallest entry t is named, the earlier one on a tie.
  template<typename GetZone>
  Result gate(const float p0[4], const float p1[4], const uint8_t nZones, GetZone getZone, const bool homed, uint8_t &idx) {
    idx = 0;
    // A move that changes none of X, Y, Z and B (only A or C) skips the gate, homed or not.
    if (p0[0] == p1[0] && p0[1] == p1[1] && p0[2] == p1[2] && p0[3] == p1[3]) return ALLOWED;
    if (!homed) return unhomedMoveOk(p0, p1) ? ALLOWED : NOT_HOMED;
    Segment seg[2];
    makeSegment(p0, p1, 0, seg[0]);
    makeSegment(p0, p1, 1, seg[1]);
    bool found = false;
    float best = 2.0f;
    for (uint8_t i = 0; i < nZones; i++) {
      Zone z;
      getZone(i, z);
      const Segment &s = seg[z.kb ? 1 : 0];
      float lo[3], hi[3];
      zoneBounds(z, lo, hi);
      if (inside(s.a, lo, hi)) {
        if (!exitOk(s.a, s.b, lo, hi)) { idx = i; return START_INSIDE; }
        continue;
      }
      float t;
      if (segmentEntry(s, lo, hi, t) && (!found || t < best)) { found = true; best = t; idx = i; }
    }
    return found ? ENTERS : ALLOWED;
  }

} // namespace keepout_core
