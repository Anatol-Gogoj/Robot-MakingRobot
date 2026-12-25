/**
 * spincoater_core.h - the spin coater's arithmetic without Marlin (issue #616)
 *
 * Plain C++: no Marlin include, no clock, no serial port, and only float, so that
 * tools/spincoater_host_test.py can compile it on a PC. The caller reads the ODrive,
 * passes each good reading in, and passes the time in ms.
 *
 * Errors are in turns: position minus the angle the chuck should have.
 */
#pragma once

#include <math.h>
#include <stdint.h>

namespace SpincoaterCore {

  /**
   * The distance between two neighboring 32-bit floats at this position. pos_estimate
   * counts whole turns up without end (gotcha 20), so the step grows: 0.00049 turns
   * from 4096 turns on, 0.002 from 16384 on.
   */
  inline float floatStep(const float pos) {
    int exponent;
    (void)frexp(pos, &exponent);
    return ldexp(1.0f, exponent - 24);
  }

  /** A tolerance in turns, but never finer than two float steps. */
  inline float readableTol(const float tol, const float step) {
    return tol > 2.0f * step ? tol : 2.0f * step;
  }

  /** The last N good readings. N positions close together over their time show a still chuck. */
  template<uint8_t N>
  class LastErrors {
    float _err[N];
    uint8_t _count = 0, _next = 0;
  public:
    void add(const float err) {
      _err[_next] = err;
      _next = (_next + 1) % N;
      if (_count < N) ++_count;
    }
    /** N readings are there, and they differ by at most tol among themselves. */
    bool still(const float tol) const {
      if (_count < N) return false;
      float low = _err[0], high = _err[0];
      for (uint8_t i = 1; i < N; ++i) {
        if (_err[i] < low) low = _err[i];
        if (_err[i] > high) high = _err[i];
      }
      return high - low <= tol;
    }
    /** Every reading held is within tol of the target angle. */
    bool onTarget(const float tol) const {
      for (uint8_t i = 0; i < _count; ++i) if (fabs(_err[i]) > tol) return false;
      return true;
    }
  };

  enum class Settle : uint8_t {
    Wait,     // take another reading
    Done,     // passed, and the chuck stands on the target
    GiveUp,   // passed, but it does not stand there in time: go on all the same
    Failed    // never passed
  };

  /**
   * The settle with the motor on. It passes at the first reading within 0.003 turns (1.08 deg)
   * and below 0.05 turns/s. That is the rule from before #616, and nothing takes a pass back.
   * Then it waits until the chuck stands: the last N good readings all within stillTol of the
   * target and of each other. The drive's speed is not asked for that, since its noise at
   * standstill has never been measured.
   *
   * A lost reading is not passed in: it neither counts nor clears the run.
   */
  template<uint8_t N>
  class SettleRule {
    const uint32_t _start, _limitMs, _stillMaxMs;
    const float _stillTol;
    uint32_t _passedAt = 0;
    bool _passed = false;
    LastErrors<N> _last;
  public:
    SettleRule(const uint32_t startMs, const uint32_t limitMs, const float stillTol, const uint32_t stillMaxMs)
      : _start(startMs), _limitMs(limitMs), _stillMaxMs(stillMaxMs), _stillTol(stillTol) {}

    bool passed() const { return _passed; }

    /** Ask before each reading. Never Done. */
    Settle timeCheck(const uint32_t ms) const {
      if (ms - _start >= _limitMs) return _passed ? Settle::GiveUp : Settle::Failed;
      return _passed && ms - _passedAt >= _stillMaxMs ? Settle::GiveUp : Settle::Wait;
    }

    /** A good reading: error in turns, the drive's speed in turns/s, floatStep() of the position. */
    Settle reading(const float err, const float vel, const float step, const uint32_t ms) {
      if (!_passed) {
        if (!(fabs(err) < 0.003f && fabs(vel) < 0.05f)) return Settle::Wait;
        _passed = true;
        _passedAt = ms;
      }
      _last.add(err);
      const float tol = readableTol(_stillTol, step);
      return _last.still(tol) && _last.onTarget(tol) ? Settle::Done : Settle::Wait;
    }
  };

  enum class Rest : uint8_t {
    OnTarget,     // still, and within the goal
    OffTarget,    // still, but further away than the goal
    Moving,       // readings came, but the chuck never stood still, whatever the last angle
    Unreadable    // no good reading
  };

  /** The angle at rest, read after the motor is off: ends once N good readings are within stillTol of each other. */
  template<uint8_t N>
  class RestRule {
    const float _stillTol;
    float _err = 0;
    bool _any = false, _still = false;
    LastErrors<N> _last;
  public:
    explicit RestRule(const float stillTol) : _stillTol(stillTol) {}

    /** A good reading. True once the chuck stands still. */
    bool reading(const float err, const float step) {
      _any = true;
      _err = err;
      _last.add(err);
      _still = _last.still(readableTol(_stillTol, step));
      return _still;
    }

    /** What the readings show. The goal stays as given: it does not grow with the float step. */
    Rest result(const float goal) const {
      if (!_any) return Rest::Unreadable;
      if (!_still) return Rest::Moving;
      return fabs(_err) > goal ? Rest::OffTarget : Rest::OnTarget;
    }
  };

}
