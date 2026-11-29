# Storage towers v4 capacity study (2026-11-28): sketch sheet, plan and elevation of the recommended v4 (D1)
# against v3. Run:  python v4_sketch.py   (reads v4_calc.json, writes v4_sketch.png). Paul Tol bright colors.
# Geometry is schematic: positions from tools/stowage_interface.py and build_belt_elevator.py v20261128-D, heights
# from v4_calc.py. Plan outlines of the worm stages and spines are read from BE's parameters, rounded.

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

Here = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(Here, "v4_calc.json"), encoding="utf-8"))
V = J["Variants"]

Blue, Cyan, Green, Yellow = "#4477AA", "#66CCEE", "#228833", "#CCBB44"
Red, Purple, Grey, Dark = "#EE6677", "#AA3377", "#BBBBBB", "#333333"

fig = plt.figure(figsize=(17, 11))
gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.85], wspace=0.12)
ap = fig.add_subplot(gs[0, 0])
ae = fig.add_subplot(gs[0, 1])

# ------------------------------------------------------------------------------------------- plan (v4 D1)
ap.set_title("Plan, v4 (D1): columns unchanged, drives stay under the pads", fontsize=11, loc="left")
ap.add_patch(Rectangle((0, 0), 266.7, 458.79, fill=False, ec=Dark, lw=1.2))
ap.add_patch(Rectangle((258.525, 0), 8.2, 458.79, fc=Grey, ec="none", alpha=0.5))
ap.text(262, 230, "control box wall (slide margin)", rotation=90, ha="center", va="center", fontsize=7)
Ax = dict(A=(67.5, 103.69), B=(67.5, 283.69), C=(196.0, 213.69), D=(196.0, 93.69))
for k, (x, y) in Ax.items():
    if k in "AB":
        ap.add_patch(Circle((x, y), 80, fill=False, ec=Blue, lw=0.8, ls="--"))
        ap.add_patch(Circle((x, y), 66.5, fc=Blue, ec=Blue, alpha=0.18))
    else:
        ap.add_patch(Circle((x, y), 58.5, fill=False, ec=Green, lw=0.8, ls="--"))
        ap.add_patch(Circle((x, y), 54.5, fc=Green, ec=Green, alpha=0.18))
    ap.text(x, y, k, ha="center", va="center", fontsize=14, weight="bold")
# worm stages (BE: library housing x 77..173, y 118..160 with the motor toward +x; cartridge x 195..235.5,
# y 150..211 with the motor toward +y, to y 211)
ap.add_patch(Rectangle((77, 118), 96, 42, fc=Yellow, ec=Dark, alpha=0.7))
ap.add_patch(Rectangle((173, 118), 21.5, 42, fc=Yellow, ec=Dark, alpha=0.9))
ap.text(125, 139, "U worm stage\nz 0..95 (stays)", ha="center", va="center", fontsize=7)
ap.add_patch(Rectangle((195, 116.7), 40.5, 94.3, fc=Yellow, ec=Dark, alpha=0.7))
ap.text(215, 165, "I worm\nstage\nz 0..95\n(stays)", ha="center", va="center", fontsize=6.5)
# spines
ap.add_patch(Rectangle((52.9, 181.47), 38.1, 19.05, fc=Purple, ec=Dark))
ap.add_patch(Rectangle((234.45, 144.16), 19.05, 19.05, fc=Purple, ec=Dark))
ap.text(30, 191, "library\nspine", ha="center", va="center", fontsize=7, color=Purple)
# library carriage sweep, now down to z 12
ap.add_patch(Rectangle((52, 160), 102, 62, fill=False, ec=Red, lw=1.6))
ap.text(54, 226, "library carriages sweep to z 12", fontsize=7, color=Red)
# floor bands today (SI) and the proposed moves
ap.add_patch(Rectangle((32, 162), 157, 8, fc=Red, ec="none", alpha=0.35, hatch="////"))
ap.add_patch(Rectangle((80, 212), 177.5, 10, fc=Red, ec="none", alpha=0.35, hatch="////"))
ap.add_patch(Rectangle((80, 176), 16, 124, fc=Red, ec="none", alpha=0.20, hatch="////"))
ap.text(40, 156, "U motor band y 162..170: move", fontsize=6.5, color=Red)
ap.text(150, 205, "beam band y 212..222: move", fontsize=6.5, color=Red)
ap.add_patch(Rectangle((32, 100), 141, 8, fc=Cyan, ec=Dark, alpha=0.6))
ap.text(40, 92, "proposed U motor band y 100..108, south of the stage", fontsize=6.5)
ap.annotate("beam cables down the hollow spine\n(builder #282's proposal)", xy=(72, 191), xytext=(4, 250),
            fontsize=6.5, arrowprops=dict(arrowstyle="->", lw=0.7))
ap.set_xlim(-10, 275)
ap.set_ylim(-10, 470)
ap.set_aspect("equal")
ap.set_xlabel("x, mm from the strip's left edge")
ap.set_ylabel("y, mm from the inner front wall")
ap.grid(alpha=0.25)

# ------------------------------------------------------------------------------------------- elevation
ae.set_title("Elevation, unrolled per column: v3 (left of each pair) against v4 D1 (right); D3 through the "
             "tabletop dashed", fontsize=11, loc="left")
nL, nC = V["D1 lib (rec.)"]["N"], V["D1 cart (rec.)"]["N"]
LibLow = dict(v3=179.726, v4=V["D1 lib (rec.)"]["PadLow"], d3=V["D3 lib"]["PadLow"])
CLow = dict(v3=159.52, v4=V["D1 cart (rec.)"]["CPadLow"], d3=V["D3 cart"]["CPadLow"])
DLow = dict(v3=149.02, v4=V["D1 cart (rec.)"]["DPadLow"], d3=V["D3 cart"]["DPadLow"])
cols = [("A", 0, Blue, LibLow, 344.0), ("B", 1, Blue, LibLow, 344.0),
        ("C", 2.6, Green, CLow, 350.0), ("D", 3.6, Green, DLow, 339.5)]
W = 0.32
for name, x0, col, low, top in cols:
    for j, ver in enumerate(("v3", "v4")):
        x = x0 + j * (W + 0.06)
        ae.add_patch(Rectangle((x, low[ver]), W, top - low[ver], fc=col, ec=Dark, alpha=0.35 if ver == "v3" else 0.75))
        ae.text(x + W / 2, low[ver] - 7, "%.1f" % low[ver], ha="center", va="top", fontsize=7)
        ae.text(x + W / 2, top + 3, ver, ha="center", va="bottom", fontsize=7)
    xd = x0 + 2 * (W + 0.06) - 0.03
    ae.plot([xd, xd], [low["d3"], top], ls="--", color=col, lw=1.5)
    ae.text(xd + 0.03, low["d3"], "D3 %.0f" % low["d3"], fontsize=6.5, va="center")
    ae.text(x0 + W, top + 14, name, ha="center", fontsize=13, weight="bold")
# counts
ae.text(0.85, 395, "library %d -> %d masks (D3: %d)" % (32, nL, V["D3 lib"]["N"]), ha="center", fontsize=10,
        color=Blue, weight="bold")
ae.text(3.45, 395, "cartridges %d -> %d (46 with MGN7C; D3: %d)" % (40, nC, V["D3 cart"]["N"]), ha="center",
        fontsize=10, color=Green, weight="bold")
# shared levels
for z, lab, c in ((360, "transit plane 360 (ring face)", Dark), (350, "StorageCeiling 350", Dark),
                  (337, "library ceiling 337", Blue), (97, "LowFloorTop 97", Yellow),
                  (30, "floor cable bands 0..30", Red), (0, "tabletop", Dark)):
    ae.axhline(z, color=c, lw=0.8, ls=":")
    ae.text(-0.45, z + 1.5, lab, fontsize=7, color=c, ha="right")
ae.add_patch(Rectangle((-1.75, 0), 6.6, 95, fc=Yellow, alpha=0.12, ec="none"))
ae.add_patch(Rectangle((-1.75, -130), 6.6, 130, fc=Grey, alpha=0.25, ec="none", hatch=".."))
ae.text(2.0, -65, "below the tabletop: only D3 goes here (turnarounds about 53 and 74 down, inverted worm stages\n"
        "to about 108 and 129 down); table construction and what is under it are UNMEASURED", ha="center",
        va="center", fontsize=7.5)

# library tower windows (drawn beside B, x 1.9..2.3)
xt = 1.85
def Win(x, lo, hi, c, lab, w=0.09):
    ae.add_patch(Rectangle((x, lo), w, hi - lo, fc=c, ec=Dark, alpha=0.55))
    ae.text(x + w / 2, hi + 2, lab, ha="center", va="bottom", fontsize=6, rotation=90)

Win(xt, 63.5, 273.5, Grey, "v3 tab 63.5..273.5")
Win(xt + 0.11, 45.0, 320.5, Grey, "v3 rail 45..320.5")
Win(xt + 0.25, 54.5, 309.0, Red, "v4 tab 54.5..309")
Win(xt + 0.36, 12.35, 332.09, Red, "v4 rail 12.35..332.1")
for x, r, z, c, lab in ((xt + 0.05, 21.5, 40, Grey, "v3 60T drive"), (xt + 0.30, 12.5, 40, Red, "v4 30T drive"),
                        (xt + 0.05, 21.5, 299.5, Grey, "v3 608 idler"), (xt + 0.30, 9.0, 320, Red, "v4 20T idler")):
    ae.add_patch(Rectangle((x - 0.04, z - r), 0.08, 2 * r, fc="none", ec=c, lw=1.4))
# cartridge windows (between C and D pairs region, drawn at x 4.45..)
xc = 4.45
Win(xc, 70.85, 324.5, Grey, "v3 carriage 70.85..324.5")
Win(xc + 0.13, 61.85, 324.5, Red, "v4 carriage 61.85..324.5")
for z0, z1, c in ((62.5, 68.85, Grey), (53.5, 59.85, Red)):
    ae.add_patch(Rectangle((xc - 0.02, z0), 0.24, z1 - z0, fc=c, ec=Dark))
ae.text(xc + 0.1, 48, "base bar\nv3 / v4", ha="center", fontsize=6)
ae.text(xc + 0.1, -30, "v3 60T drive ->\nv4 30T drive +\n20T idler, z 40", ha="center", fontsize=6)
ae.set_xlim(-1.75, 4.85)
ae.set_ylim(-135, 410)
ae.set_xticks([])
ae.set_ylabel("z, mm above the table")
ae.grid(axis="y", alpha=0.25)

fig.text(0.01, 0.01,
         "Study sketch, not a design. v4 D1: 30T drive pulleys on the existing shafts (z 40), a 20T top idler on the "
         "library, two MGN12H per library carriage at 46.4 pitch, the cartridge base bar 9 mm lower; the stacks stop "
         "over the worm stages, which stay. Source: v4_calc.py.", fontsize=8)
fig.savefig(os.path.join(Here, "v4_sketch.png"), dpi=130, bbox_inches="tight")
print("wrote v4_sketch.png")
