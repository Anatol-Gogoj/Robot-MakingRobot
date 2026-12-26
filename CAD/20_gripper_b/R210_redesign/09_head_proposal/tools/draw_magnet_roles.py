# Sketch of which magnet does what in the lobe hold head proposal: a radial section through a lobe,
# a top view, and a table of the jobs and forces.
#
# Run with any Python 3 that has matplotlib:  python filter_mask/tools/draw_magnet_roles.py
# Writes filter_mask/print/9_head_proposal/HeadProposal_MagnetRoles.png.
# Frame: head axis at r = 0, z = 0 at the ring face, z up; angles from machine +X. Units mm.
# Dimensions come from INTERFACE.md and tools/build_head_proposal.py (2026-11-23). Forces are upper bounds
# from a surface-charge model of axially magnetized discs: N52 (Br 1.45 T), ideal steel (image magnet),
# no saturation of the 0.762 mm plate.

import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge

Here = os.path.dirname(os.path.abspath(__file__))
OutPath = os.path.join(os.path.dirname(Here), "print", "9_head_proposal", "HeadProposal_MagnetRoles.png")

# Paul Tol bright scheme
TolBlue, TolCyan, TolGreen, TolYellow = "#4477AA", "#66CCEE", "#228833", "#CCBB44"
TolRed, TolPurple, TolGrey = "#EE6677", "#AA3377", "#BBBBBB"
Ink, PartGrey, SteelGrey = "#222222", "#DDDDDD", "#777777"

# job colours
PickC = TolBlue      # pick magnets: hold the cartridge by its steel plate
HoldC = TolRed       # lobe and ear magnet pairs: hold the mask
Kc1C = TolPurple     # Wonjin's ring-to-leg magnets
LatchC = TolGreen    # latch magnets: hold a stored mask on its pile
GuideC = TolCyan     # lead-in fingers, part of ring 2-05P (not a magnet)
FootC = TolYellow    # stepped feet (not a magnet)

# levels, head frame (z = 0 at the ring face)
MaskBottom = -5.462
FrameTop = -1.928
BossTop = -0.33
CartBottom = MaskBottom + 0.7
PlateBottom = -0.762


def Box(ax, r0, r1, z0, z1, fc, ec=Ink, lw=0.8, ls="-", alpha=1.0, z=2, hatch=None):
    ax.add_patch(Rectangle((r0, z0), r1 - r0, z1 - z0, facecolor=fc, edgecolor=ec, lw=lw, ls=ls,
                           alpha=alpha, zorder=z, hatch=hatch))


def Magnet(ax, rc, d, z0, t, color, ls="-", label=None):
    # a magnet in section, with an arrow for its north pole
    Box(ax, rc - d / 2, rc + d / 2, z0, z0 + t, color, ls=ls, z=4)
    if label:
        ax.text(rc, z0 + t / 2, label, ha="center", va="center", fontsize=6.5, color="white", zorder=5,
                fontweight="bold")


def Section(ax):
    ax.set_title("A. Section through a lobe (r is distance from the head axis)", fontsize=10, loc="left")
    # head ring and lobe
    Box(ax, 43.0, 56.0, 0.0, 9.76, PartGrey)
    Box(ax, 55.4, 68.0, 0.0, 9.75, PartGrey)
    ax.text(47.0, 8.4, "head ring 2-05P", fontsize=7.5)
    ax.text(60.5, 6.6, "lobe (full height)", fontsize=7.5)
    # cartridge body and steel plate
    Box(ax, 39.0, 50.2, CartBottom, PlateBottom, "#EEEEEE")
    ax.text(40.0, -3.4, "cartridge\nbody", fontsize=7)
    Box(ax, 46.0, 54.5, PlateBottom, 0.0, SteelGrey, hatch="////")
    ax.annotate("steel plate 6-04\n(G90, 0.762)", xy=(47.0, -0.38), xytext=(36.2, 1.9), fontsize=7,
                arrowprops=dict(arrowstyle="-", lw=0.6))
    # mask: stencil, frame, ear, push flange, boss
    Box(ax, 36.0, 50.7, MaskBottom, MaskBottom + 0.5, TolYellow, alpha=0.55)
    Box(ax, 50.7, 66.5, MaskBottom, FrameTop, TolYellow, alpha=0.55)
    Box(ax, 60.6, 66.4, FrameTop, BossTop, TolYellow, alpha=0.55)
    ax.text(37.0, MaskBottom + 0.65, "stencil", fontsize=7)
    ax.annotate("mask 7-02: frame, ear,\nboss (yellow)", xy=(57.5, -4.9), xytext=(55.0, -8.9), fontsize=7,
                arrowprops=dict(arrowstyle="-", lw=0.6))
    # balls: the mask ball is in this plane, the head pair sits 2.83 mm either side of it
    ax.add_patch(Circle((58.5, -2.328), 2.0, facecolor="white", edgecolor=Ink, lw=0.8, zorder=3))
    ax.add_patch(Circle((58.5, 0.5), 2.0, facecolor="none", edgecolor=Ink, lw=0.8, ls="--", zorder=3))
    ax.text(58.5, -2.4, "mask\nball", ha="center", va="center", fontsize=6.5, zorder=4)
    ax.annotate("head ball pair\n(2.83 either side\nof this plane)", xy=(59.6, 1.9), xytext=(68.6, 8.2),
                fontsize=6.5, arrowprops=dict(arrowstyle="-", lw=0.6))
    # pick magnet (at 56/70/170/190/290/310 deg, drawn here in projection)
    Magnet(ax, 51.5, 6.0, 1.375, 3.5, PickC, ls="--", label="pick")
    # lobe magnet and ear magnet, 0.33 apart
    Magnet(ax, 63.5, 3.0, 0.0, 2.0, HoldC, label="lobe")
    Magnet(ax, 63.5, 3.0, BossTop - 2.0, 2.0, HoldC, label="ear")
    # latch magnet in the mask bottom (8-08..8-10 test masks, at 90/270 deg) and the combo below
    Magnet(ax, 53.0, 3.0, MaskBottom, 2.0, LatchC, ls="--", label="latch")
    Box(ax, 46.0, 54.5, MaskBottom - 0.762, MaskBottom, SteelGrey, ls="--", alpha=0.6, hatch="////")
    ax.annotate("plate of the combo below\n(only on a pile)", xy=(46.5, MaskBottom - 0.5), xytext=(35.5, -8.2),
                fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.6))
    # lead-in fingers, part of the ring: 4.9..8.4 either side of this plane, so drawn dashed
    tipZ = MaskBottom + 1.0
    ax.add_patch(Polygon([(61.0, 0.0), (68.0, 0.0), (68.0, tipZ), (62.5, tipZ), (61.0, tipZ + 1.5)], closed=True,
                         facecolor=GuideC,
                         alpha=0.25, edgecolor=GuideC, lw=1.0, ls="--", zorder=1))
    ax.annotate("lead-in fingers, part of the ring:\nthey hang from the lobe\n4.9 mm either side of the ear",
                xy=(66.0, -3.6), xytext=(68.6, -6.9), fontsize=7, color=Ink,
                arrowprops=dict(arrowstyle="-", lw=0.6))
    # pull arrows: what each magnet pulls on
    Arrow = dict(arrowstyle="-|>", lw=1.4, mutation_scale=10)
    ax.annotate("", xy=(51.5, 0.05), xytext=(51.5, 1.3), arrowprops=dict(color=PickC, **Arrow), zorder=6)
    ax.annotate("", xy=(53.0, MaskBottom - 0.4), xytext=(53.0, MaskBottom + 0.05),
                arrowprops=dict(color=LatchC, **Arrow), zorder=6)
    ax.annotate("", xy=(65.6, BossTop + 0.33), xytext=(65.6, BossTop - 1.6),
                arrowprops=dict(color=HoldC, **Arrow), zorder=6)
    # dimensions the bench measures
    ax.annotate("", xy=(69.6, 0.0), xytext=(69.6, FrameTop), arrowprops=dict(arrowstyle="<->", lw=0.7))
    ax.text(69.9, FrameTop / 2, "1.93 seated\n(3.10 if a ball\nsits on a ball)", fontsize=6.5, va="center")
    ax.axhline(0.0, color=Ink, lw=0.5, ls=":")
    ax.text(30.4, 0.15, "ring face, z = 0", fontsize=6.5)
    ax.set_xlim(30, 75)
    ax.set_ylim(-9.5, 10.5)
    ax.set_aspect("equal")
    ax.set_xlabel("r (mm)", fontsize=8)
    ax.set_ylabel("z (mm)", fontsize=8)
    ax.tick_params(labelsize=7)


def Polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def RotRect(cx, a, r0, r1, w):
    pts = [(r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)]
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [(x * ca - y * sa, x * sa + y * ca) for x, y in pts]


def Top(ax):
    ax.set_title("B. Top view (magnets at their real angles)", fontsize=10, loc="left")
    ax.add_patch(Wedge((0, 0), 56.0, 0, 360, width=13.0, facecolor=PartGrey, edgecolor=Ink, lw=0.6, alpha=0.6))
    ax.add_patch(Wedge((0, 0), 54.5, 0, 360, width=8.5, facecolor=SteelGrey, edgecolor="none", alpha=0.35))
    for a in (0.0, 120.0, 240.0):
        ax.add_patch(Polygon(RotRect(0, a, 55.4, 66.5, 14.0), closed=True, facecolor=PartGrey, edgecolor=Ink, lw=0.6))
        ax.add_patch(Polygon(RotRect(0, a, 61.0, 68.0, 16.8), closed=True, facecolor=PartGrey, edgecolor=Ink, lw=0.6))
        for s in (1, -1):
            pts = [(61.0, s * 4.9), (68.0, s * 4.9), (68.0, s * 8.4), (61.0, s * 8.4)]
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            ax.add_patch(Polygon([(x * ca - y * sa, x * sa + y * ca) for x, y in pts], closed=True,
                                 facecolor=GuideC, edgecolor=GuideC, alpha=0.8))
        for off in (-2.83, 2.83):
            x, y = Polar(58.5, a)
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            ax.add_patch(Circle((x - off * sa, y + off * ca), 2.0, facecolor="white", edgecolor=Ink, lw=0.6))
        x, y = Polar(63.5, a)
        ax.add_patch(Circle((x, y), 1.5, facecolor=HoldC, edgecolor=Ink, lw=0.6, zorder=4))
    for a in (56.1, 70.0, 170.0, 190.0, 290.0, 310.0):
        x, y = Polar(51.5, a)
        ax.add_patch(Circle((x, y), 3.0, facecolor=PickC, edgecolor=Ink, lw=0.6, zorder=4))
    for a in (65.6, 185.6, 305.6):
        x, y = Polar(61.3, a)
        ax.add_patch(Circle((x, y), 1.5, facecolor=Kc1C, edgecolor=Ink, lw=0.6, zorder=4))
    for a in (90.0, 270.0):
        x, y = Polar(53.0, a)
        ax.add_patch(Circle((x, y), 1.5, facecolor=LatchC, edgecolor=Ink, lw=0.6, ls="--", zorder=4))
    for a in (41.14, 221.14):
        ax.add_patch(Wedge((0, 0), 58.3, a - 10.0, a + 10.0, width=5.8, facecolor=FootC, edgecolor=Ink, lw=0.6,
                           alpha=0.9))
    ax.text(0, 0, "head axis", ha="center", va="center", fontsize=7)
    ax.text(*Polar(76.0, 0.0), "lobe\n0 deg", ha="center", va="center", fontsize=7)
    ax.text(*Polar(76.0, 41.0), "foot A", ha="center", va="center", fontsize=7)
    ax.text(*Polar(76.0, 221.0), "foot B", ha="center", va="center", fontsize=7)
    ax.text(*Polar(30.0, 60.0), "steel plate\nr 46..54.5", ha="center", va="center", fontsize=6.5)
    ax.set_xlim(-82, 82)
    ax.set_ylim(-82, 82)
    ax.set_aspect("equal")
    ax.axis("off")


Rows = [
    (PickC, "Pick magnets", "head ring, r 51.5;\n6 pockets, two 6 x 1.75 discs each",
     "cartridge steel plate\n(gap 1.375)", "Hold the cartridge.\nStage 2 of the feet pushes it off.",
     "17 N total\n(2.9 N each)"),
    (HoldC, "Lobe + ear pairs", "3 x (3 x 2) in the head lobes, r 63.5;\n3 x (3 x 2) on the mask ear bosses",
     "each other\n(gap 0.33)", "Hold the mask. Lift it off the layer\nat the chuck. Stage 1 pushes it off.",
     "7.4 N total at 0.33\n2.1 N at 1.50"),
    (LatchC, "Latch magnets", "2 x (3 x 2) in the mask bottom,\nr 53, 90/270 deg (8-08..8-10 only)",
     "plate of the combo\nbelow, on a pile", "Keep a stored mask on its pile while\nthe head lifts the spent cartridge.",
     "6.9 N flush\n(two)"),
    (Kc1C, "kc1 magnets", "Wonjin's ring tabs, r 61.3,\n65.6/185.6/305.6 deg",
     "the head's legs", "Hold the floating ring to the legs.\nHead side, not part of this interface.",
     "not computed"),
    (TolGrey, "Weak magnets", "3 x (3 x 2) in mask 7-01 only,\nr 53 (dropped from 7-02)",
     "cartridge steel plate\n(gap 1.17)", "Old mask hold. Too weak to lift\na mask off a pressed layer.",
     "1.0 N total"),
]


def Table(ax):
    ax.set_title("C. Jobs (forces: N52, ideal steel, upper bounds)", fontsize=10, loc="left")
    ax.axis("off")
    heads = ("", "Magnet", "Where", "Pulls on", "Job", "Force")
    xs = (0.0, 0.03, 0.17, 0.44, 0.60, 0.88)
    y = 0.95
    for x, h in zip(xs, heads):
        ax.text(x, y, h, fontsize=8, fontweight="bold", va="top", transform=ax.transAxes)
    y -= 0.08
    for color, name, where, pulls, job, force in Rows:
        ax.add_patch(Rectangle((0.0, y - 0.075), 0.02, 0.07, facecolor=color, edgecolor=Ink, lw=0.5,
                               transform=ax.transAxes))
        for x, t in zip(xs[1:], (name, where, pulls, job, force)):
            ax.text(x, y, t, fontsize=7, va="top", transform=ax.transAxes)
        y -= 0.135
    notes = ("Not magnets: the ball pairs locate the mask (three radial V's). The lead-in fingers (cyan, part of the ring) steer\n"
             "a misaligned ear in from 1.5 mm off (the balls alone: about 1.0), before any ball touches; seated, they clear it by 0.4.\n"
             "The stepped feet (yellow) push the mask off first, then the cartridge.\n"
             "The steel plates matter only to the pick and latch magnets; the mask hold is magnet to magnet.")
    ax.text(0.0, y - 0.01, notes, fontsize=7, va="top", transform=ax.transAxes, color=Ink)


def Main():
    fig = plt.figure(figsize=(13.0, 8.6), dpi=160)
    grid = fig.add_gridspec(2, 2, height_ratios=(1.0, 0.82), width_ratios=(1.45, 1.0), hspace=0.08, wspace=0.04)
    Section(fig.add_subplot(grid[0, 0]))
    Top(fig.add_subplot(grid[0, 1]))
    Table(fig.add_subplot(grid[1, :]))
    fig.suptitle("Lobe hold head proposal: which magnet does what (2026-11-23)", fontsize=12, x=0.02, ha="left")
    os.makedirs(os.path.dirname(OutPath), exist_ok=True)
    fig.savefig(OutPath, bbox_inches="tight", facecolor="white")
    print("wrote", OutPath)


Main()
