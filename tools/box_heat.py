"""Heat of the control box's two bays (issue #571, ADR-0044). Prints a report; writes nothing.

    python tools/box_heat.py

The openings come from tools/draw_wiring.py (vent slots, fan opening, cable slots and the wires in them). Every load
and flow number below carries its source: DS = read in a data sheet, ASSUMED = not measured on this box. The results
are mean air temperatures of a bay (CALC). A driver's own heatsink is hotter than the air round it, and nothing here
has been measured.

Limits: 45 C for the air at the TB6600s (DFRobot TB6600 User Guide V1.2: "Temperature -10~45 C"); 55 C for the lower
bay, because two Finder 22 series contactors may stand side by side without a gap only up to there (S22EN, XII-2026,
p. 9).

The fan works against its own slots: its straight-line curve is met with the slots' loss, q = Cd A sqrt(2 dp / rho).
With the fan stopped, warm air leaves by the high slots and room air enters by the low ones (stack flow), and some heat
goes through the walls."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw_wiring as W                                                             # noqa: E402

Rho, Cp, Gravity = 1.2, 1005.0, 9.81          # air at about 20 C: kg/m3, J/(kg K); m/s2
SlotCd = 0.6                                  # ASSUMED: sharp-edged slots in 3 mm acrylic
LimitDrivers, LimitLower = 45.0, 55.0         # C, see above
Rooms = (25.0, 30.0)                          # ASSUMED room temperatures, C
EnclosedRise = 6.6                            # ASSUMED: how much warmer the work area is if the machine is enclosed, K:
SupplyAir = 22.8                              # 150 W over the HEPA supply's 40 CFM, 22.8 W/K (docs/enclosure/INTERFACE.md,
                                              # section 10). The box's outlet is not in it: unless the outlet's air is
                                              # ducted out of the enclosure, the upper bay's heat comes on top

# TB6600HG (Toshiba data sheet, 2014-01-30, p. 27): on resistance upper + lower 0.4 ohm typical, 0.6 most; supply
# current 7 mA most; output edges 50 and 500 ns.
RonTypical, RonMost, IccMost, EdgeTime = 0.4, 0.6, 0.007, 550e-9                    # DS
HotFactor, ChopFrequency, BoardLoss = 1.4, 40e3, 0.5                                # ASSUMED: Ron hot over cold, Hz, W
Supply = 24.0
# DIP current per driver, A peak. ASSUMED: none is set or measured (issue #331). Six gantry and syringe drivers and
# four tower drivers (the two on the rail and the two places kept).
Gantry, Tower = 6, 4
Loads = {"nominal": dict(gantry=2.0, tower=1.0, ron=RonTypical, sense=0.1),
         "heavy": dict(gantry=3.5, tower=1.0, ron=RonMost, sense=0.2)}              # sense resistor ohms ASSUMED
# The other parts, W: (nominal, heavy). ASSUMED unless marked DS.
UpperOthers = {"Mega 2560": (2.0, 2.5), "12 V DC-DC's loss": (3.0, 5.0), "six SSRs": (3.0, 8.0),
               "outlet fan (75 mA at 24 V, DS)": (1.8, 1.8)}
LowerOthers = {"K1's coil": (3.0, 3.0), "K2's and K3's coils, 6 W each (DS)": (12.0, 12.0),
               "KS's coil, 10.4 mA (DS)": (0.3, 0.3), "K2's and K3's contacts": (0.5, 6.0),
               "two DDR-30G-5's loss": (3.0, 6.0), "fuses, bars, wire": (3.0, 8.0), "sensor hub": (1.0, 1.0)}
PsuEfficiency, PsuIdle = 0.85, 10.0           # ASSUMED; the supply is a no-name 1200 W unit
PsuOut = {"nominal": 120.0, "heavy": 500.0}   # W it delivers, ASSUMED
# Sunon MF80252V1-1000U-A99, an example of an 80 x 80 x 25 fan (distributor's listing, read 2026-12-22): 41 CFM free,
# 0.18 in of water shut off, 75 mA at 24 V.
FanFree, FanShut = 41 / 2118.88, 0.18 * 249.09                                      # m3/s, Pa
FanSpeeds = {"at its catalog curve": 1.0, "at 60 % speed (guard, dust, wires)": 0.6}
PsuFan = {"10 CFM": 10 / 2118.88, "30 CFM": 30 / 2118.88}                           # ASSUMED: nothing is known of it
WallUpper, WallLower = 2.5, 3.0               # W/(m2 K) through acrylic and through the deck's bare edges, ASSUMED


def DriverHeat(peak, ron, sense):
    """W in one TB6600: both phases sinusoidal, so 2 (peak / sqrt 2)^2 in all."""
    square = 2 * (peak / math.sqrt(2)) ** 2
    return (square * ron * HotFactor + square * sense + 2 * 0.5 * Supply * peak * EdgeTime * ChopFrequency
            + Supply * IccMost + BoardLoss)


def UpperHeat(case):
    c, k = Loads[case], list(Loads).index(case)
    return (Gantry * DriverHeat(c["gantry"], c["ron"], c["sense"]) + Tower * DriverHeat(c["tower"], c["ron"], c["sense"])
            + sum(v[k] for v in UpperOthers.values()))


def LowerHeat(case):
    """(W of the lower bay's parts, W the supply loses)."""
    k = list(Loads).index(case)
    return sum(v[k] for v in LowerOthers.values()), PsuIdle + PsuOut[case] * (1 / PsuEfficiency - 1)


def Openings():
    """{name: m2} from the generator."""
    cable, wires = [(x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in W.CableSlots], [0.0] * len(W.CableSlots)
    for slot, cls, _, _, _ in W.SlotWires():
        wires[slot - 1] += math.pi * W.WireOD[cls] ** 2 / 4
    free = [max(0.0, a - w / 0.785) for a, w in zip(cable, wires)]     # round wires laid square fill 78.5 % at most
    out = {"top": W.SlotArea(W.TopVents()), "upper left": W.SlotArea(W.SideVents("Upper side, left")),
           "lower left": W.SlotArea(W.SideVents("Lower side, left")), "supply": W.SlotArea(W.PsuVent()[1]),
           "fan": math.pi * W.FanHole ** 2 / 4, "cable slots, free": sum(free)}
    return {k: v * 1e-6 for k, v in out.items()}, [w / a for w, a in zip(wires, cable)]


def FanFlow(speed, area):
    """(m3/s, Pa) where the fan's straight-line curve meets the loss of the openings."""
    q0, p0 = FanFree * speed, FanShut * speed ** 2
    lo, hi = 0.0, q0
    for _ in range(80):
        q = (lo + hi) / 2
        lo, hi = (q, hi) if p0 * (1 - q / q0) > 0.5 * Rho * (q / (SlotCd * area)) ** 2 else (lo, q)
    return lo, 0.5 * Rho * (lo / (SlotCd * area)) ** 2


def StackRise(watts, low, high, rise, wall):
    """K over the room with no fan: air in by the low openings and out by the high ones, rise m apart, wall W/K lost."""
    area = 1 / math.sqrt(1 / low ** 2 + 1 / high ** 2)
    lo, hi = 0.0, 400.0
    for _ in range(80):
        t = (lo + hi) / 2
        q = SlotCd * area * math.sqrt(2 * Gravity * rise * t / 300.0)
        lo, hi = (t, hi) if (Rho * Cp * q + wall) * t < watts else (lo, t)
    return lo


def Report():
    a, fill = Openings()
    print("Openings, cm2: " + ", ".join("%s %.0f" % (k, v * 1e4) for k, v in a.items()))
    print("Wire copper and insulation in cable slots 1, 2, 3: " + ", ".join("%.0f %%" % (100 * f) for f in fill))
    for case, c in Loads.items():
        low, psu = LowerHeat(case)
        print("%s: gantry drivers at %.1f A %.1f W each, tower drivers at %.1f A %.1f W; upper bay %.0f W; lower bay %.0f W "
              "and the supply's own %.0f W" % (case, c["gantry"], DriverHeat(c["gantry"], c["ron"], c["sense"]), c["tower"],
                                              DriverHeat(c["tower"], c["ron"], c["sense"]), UpperHeat(case), low, psu))
    worst = {}
    print("\nUpper bay, fan running (limit %.0f C at the drivers)" % LimitDrivers)
    inlet = a["top"] + a["upper left"] + a["cable slots, free"]
    for name, speed in FanSpeeds.items():
        q, dp = FanFlow(speed, inlet)
        print("  fan %s: %.1f L/s (%.0f CFM), the bay %.1f Pa under the room" % (name, q * 1e3, q * 2118.88, dp))
        for case in Loads:
            t = UpperHeat(case) / (Rho * Cp * q)
            temps = [room + t + e for e in (0.0, EnclosedRise) for room in Rooms]
            worst[case] = max(worst.get(case, 0.0), temps[-1])
            print("    %-8s +%.1f K: %s; machine enclosed: %s" % (
                case, t, ", ".join("%.0f C" % v for v in temps[:2]), ", ".join("%.0f C" % v for v in temps[2:])))
    for case, t in worst.items():
        back = UpperHeat(case) / SupplyAir
        print("  worst corner, %s: %.1f C, %s; %.1f C if the enclosure keeps the outlet's air (+%.1f K)" % (
            case, t, "inside the limit" if t <= LimitDrivers else "%.1f over the limit" % (t - LimitDrivers), t + back, back))
    x, y = W.BoxD / 1e3, W.BoxW / 1e3
    wall = WallUpper * (x * y + 2 * (x + y) * 0.15)
    print("Upper bay, fan stopped")
    for case in Loads:
        t = StackRise(UpperHeat(case), a["upper left"], a["top"], 0.15, wall)
        print("  %-8s +%.0f K: %s" % (case, t, ", ".join("%.0f C" % (r + t) for r in Rooms)))
    old = W.SlotArea([v for v in W.TopVents()[:-3 * len(W.HungDrivers)]]) * 1e-6
    before = UpperHeat("nominal") - 2 * DriverHeat(1.0, RonTypical, 0.1) - UpperOthers["outlet fan (75 mA at 24 V, DS)"][0]
    print("  before issue #571 (top slots only, eight drivers, %.0f W): +%.0f K"
          % (before, StackRise(before, a["cable slots, free"], old, 0.15, wall)))
    print("\nLower bay (limit %.0f C); the supply's fan is unknown, so both ways and a stopped one" % LimitLower)
    hot = 0.0
    for name, q in PsuFan.items():
        for case in Loads:
            low, psu = LowerHeat(case)
            out, into = low / (Rho * Cp * q), (low + psu) / (Rho * Cp * q)
            if case == "heavy" and name == "10 CFM":
                note = "; left out of the worst case below, see the last line"
                slow = into
            else:
                note = ""
                hot = max(hot, into)
            print("  %s, %-8s blowing out +%.1f K; blowing in, its own heat with it, +%.1f K%s" % (name, case, out, into, note))
    low, _ = LowerHeat("nominal")
    wall = WallLower * (x * y + 0.12)
    up = FanFlow(min(FanSpeeds.values()), inlet)[0] * a["cable slots, free"] / inlet
    both = StackRise(low + PsuIdle, a["lower left"] / 2, a["supply"] / 2, 0.03, wall)
    still = StackRise(low + PsuIdle, a["lower left"] / 2, a["supply"] / 2, 0.03, wall + Rho * Cp * up)
    hot = max(hot, still)
    print("  its fan stopped at light load: +%.0f K with the outlet fan drawing %.1f L/s up through the cable slots, +%.0f K "
          "with that one stopped too" % (still, up * 1e3, both))
    print("  worst of these with the outlet fan running: +%.0f K, so %s; machine enclosed: %s" % (
        hot, ", ".join("%.0f C" % (r + hot) for r in Rooms), ", ".join("%.0f C" % (r + EnclosedRise + hot) for r in Rooms)))
    print("  the last one if the enclosure keeps the outlet's air: %.0f C" % (
        Rooms[-1] + EnclosedRise + hot + UpperHeat("nominal") / SupplyAir))
    print("  with the outlet fan stopped too: +%.0f K, so %s; machine enclosed: %s" % (
        both, ", ".join("%.0f C" % (r + both) for r in Rooms), ", ".join("%.0f C" % (r + EnclosedRise + both) for r in Rooms)))
    print("  a supply that gives 500 W with a fan of only 10 CFM blowing in: %.0f C in a %.0f C room, %.0f C enclosed, %.0f C if "
          "the enclosure keeps the outlet's air" % (Rooms[-1] + slow, Rooms[-1], Rooms[-1] + EnclosedRise + slow,
                                                    Rooms[-1] + EnclosedRise + slow + UpperHeat("heavy") / SupplyAir))


if __name__ == "__main__":
    Report()
