"""Check the firmware's storage tower numbers against tools/stowage_interface.py (issue #393).

The tower firmware (RMR_STORAGE_TOWERS) carries the storage interface's numbers as #defines:
the travels, pitches, trip offsets, the empty trip, the count limits and the clear runs in
Configuration_adv.h, and the travels, steps/mm and feed caps in Configuration.h. This script
reads both headers as text and compares each value with tools/stowage_interface.py within 0.001.
It also recomputes M758's position for every count from the firmware's numbers and compares it
with HomeU() and HomeI(). Exits non-zero on any drift. Needs no FreeCAD and no compiler.

Usage: python tools/check_tower_constants.py
"""

import os
import re
import sys

Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
sys.path.insert(0, Here)
import stowage_interface as si  # noqa: E402

MarlinDir = os.path.join(Root, "firmware", "Marlin-2.1.2.7", "Marlin")
Tol = 0.001


def Defines(path):
    """Every numeric '#define NAME value' of a header, first one wins."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^\s*#define\s+(\w+)\s+(-?\d+(?:\.\d+)?)(?![\w.])", line)
            if m and m.group(1) not in out:
                out[m.group(1)] = float(m.group(2))
    return out


def ListValues(text):
    """{ a, (b*60), c } -> floats, evaluating a*b products."""
    vals = []
    for item in text.strip("{} ").split(","):
        item = item.strip().replace("(", "").replace(")", "")
        prod = 1.0
        for factor in item.split("*"):
            prod *= float(factor)
        vals.append(prod)
    return vals


def RawList(path, name):
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^\s*#define\s+%s\s+(\{[^}]*\})" % name, line)
            if m:
                return ListValues(m.group(1))
    raise KeyError(name)


def Main():
    cfg = Defines(os.path.join(MarlinDir, "Configuration.h"))
    adv = Defines(os.path.join(MarlinDir, "Configuration_adv.h"))
    cfgPath = os.path.join(MarlinDir, "Configuration.h")
    bad = 0

    def Check(what, have, want, tol=Tol, cmp="eq"):
        nonlocal bad
        ok = abs(have - want) <= tol if cmp == "eq" else have <= want + tol
        bad += not ok
        print("%-4s %-46s firmware %-12.6g interface %-12.6g%s"
              % ("ok" if ok else "FAIL", what, have, want, "" if cmp == "eq" else " (at most)"))

    Check("RMR_TRAVEL_U = Travel U", adv["RMR_TRAVEL_U"], si.Travel["U"])
    Check("RMR_TRAVEL_I = Travel I", adv["RMR_TRAVEL_I"], si.Travel["I"])
    Check("RMR_BARE_PITCH = Item BarePitch", adv["RMR_BARE_PITCH"], si.Item["BarePitch"])
    Check("RMR_CART_PITCH = Item CartPitch", adv["RMR_CART_PITCH"], si.Item["CartPitch"])
    Check("RMR_TRIP_BELOW_PICK_A = TripBelowPick A", adv["RMR_TRIP_BELOW_PICK_A"], si.TripBelowPick["A"])
    Check("RMR_TRIP_BELOW_PICK_C = TripBelowPick C", adv["RMR_TRIP_BELOW_PICK_C"], si.TripBelowPick["C"])
    Check("RMR_EMPTY_TRIP_U = EmptyTripU", adv["RMR_EMPTY_TRIP_U"], si.EmptyTripU)
    Check("RMR_HOME_MAX_U = HomeMax U", adv["RMR_HOME_MAX_U"], si.HomeMax["U"], 0)
    Check("RMR_HOME_MAX_I = HomeMax I", adv["RMR_HOME_MAX_I"], si.HomeMax["I"], 0)
    Check("RMR_CLEAR_RUN_U = ClearRun Library", adv["RMR_CLEAR_RUN_U"], si.ClearRun["Library"])
    Check("RMR_CLEAR_RUN_I = ClearRun Cart", adv["RMR_CLEAR_RUN_I"], si.ClearRun["Cart"])
    Check("RMR_BEAM_HALF_BAND = BeamHalfBand", adv["RMR_BEAM_HALF_BAND"], si.BeamHalfBand)
    # The lowering bound of a tower home (storage lead, 2026-12-07): TripBelowPick + BeamHalfBand +
    # ClearRun + the margin, as Configuration_adv.h derives RMR_LOWER_MAX_U and RMR_LOWER_MAX_I.
    for ax, trip, run, want in (("U", "A", "Library", 6.35), ("I", "C", "Cart", 6.15)):
        fw = (adv["RMR_TRIP_BELOW_PICK_" + trip] + adv["RMR_BEAM_HALF_BAND"]
              + adv["RMR_CLEAR_RUN_" + ax] + adv["RMR_LOWER_MARGIN"])
        Check("RMR_LOWER_MAX_%s = %.2f (from the interface)" % (ax, want), fw,
              si.TripBelowPick[trip] + si.BeamHalfBand + si.ClearRun[run] + 1.0)
    Check("U_MAX_POS = Travel U", cfg["U_MAX_POS"], si.Travel["U"])
    Check("I_MAX_POS = Travel I", cfg["I_MAX_POS"], si.Travel["I"])
    Check("U_MIN_POS = 0", cfg["U_MIN_POS"], 0.0)
    Check("I_MIN_POS = 0", cfg["I_MIN_POS"], 0.0)

    # Per-axis lists, in Marlin's order X Y Z I J K U.
    idx = {"I": 3, "U": 6}
    steps = RawList(cfgPath, "DEFAULT_AXIS_STEPS_PER_UNIT")
    feed = RawList(cfgPath, "DEFAULT_MAX_FEEDRATE")
    home = RawList(cfgPath, "HOMING_FEEDRATE_MM_M")
    for ax, i in idx.items():
        Check("steps/mm %s = StepsPerMm" % ax, steps[i], si.StepsPerMm)
        Check("max feed %s <= MaxTowerFeed (mm/s)" % ax, feed[i], si.MaxTowerFeed, cmp="le")
        Check("homing feed %s <= MaxTowerFeed (mm/s)" % ax, home[i] / 60.0, si.MaxTowerFeed, cmp="le")
        Check("step rate %s at max feed <= MaxTowerStepRate" % ax, feed[i] * steps[i], si.MaxTowerStepRate, 1.0, cmp="le")

    # M758's arithmetic, from the firmware's numbers, against HomeU and HomeI for every count.
    worst = 0.0
    for n in range(0, si.HomeMax["U"] + 1):
        fw = adv["RMR_EMPTY_TRIP_U"] if n == 0 else (adv["RMR_TRAVEL_U"] - n * adv["RMR_BARE_PITCH"]
                                                     - adv["RMR_TRIP_BELOW_PICK_A"])
        worst = max(worst, abs(fw - si.HomeU(n)))
    for n in range(1, si.HomeMax["I"] + 1):
        fw = adv["RMR_TRAVEL_I"] - (n - 1) * adv["RMR_CART_PITCH"] - adv["RMR_TRIP_BELOW_PICK_C"]
        worst = max(worst, abs(fw - si.HomeI(n)))
    Check("M758 position, worst count (HomeU, HomeI)", worst, 0.0)

    print("PASS" if not bad else "FAIL: %d problem(s)" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(Main())
