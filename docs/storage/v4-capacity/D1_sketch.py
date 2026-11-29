# Storage towers v4, layout D1: sketch sheet (plan, front view, side view, change list), drawn from D1_geom.py like the
# 2026-11-27 belt elevator study's sheet. Run:  python D1_sketch.py   (writes D1_sketch.png). Paul Tol colors.
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

import D1_geom as G

Here = os.path.dirname(os.path.abspath(__file__))
Parts = G.Model()


def Alpha(p):
    if p["Kind"] == "stack":
        return 0.25
    if p["Kind"] == "ref":
        return 0.18
    return 0.85


def OboxCorners(p):
    _, cx, cy, deg, s0, s1, w, z0, z1 = p
    a = math.radians(deg)
    u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    return [(cx + s * u[0] + t * v[0], cy + s * u[1] + t * v[1]) for s, t in ((s0, -w / 2), (s1, -w / 2), (s1, w / 2),
                                                                               (s0, w / 2))]


def Extent(p):
    """(x0, x1, y0, y1, z0, z1) of a primitive."""
    k = p[0]
    if k in ("box", "hollow"):
        return p[1:7]
    if k == "cyl":
        _, ax, c1, c2, r, a0, a1, _ = p
        if ax == "z":
            return (c1 - r, c1 + r, c2 - r, c2 + r, a0, a1)
        if ax == "y":
            return (c1 - r, c1 + r, a0, a1, c2 - r, c2 + r)
        return (a0, a1, c1 - r, c1 + r, c2 - r, c2 + r)
    if k == "arc":
        _, cx, cy, rin, rout, z0, z1, d0, d1 = p
        return (cx - rout, cx + rout, cy - rout, cy + rout, z0, z1)
    if k == "obox":
        pts = OboxCorners(p)
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        return (min(xs), max(xs), min(ys), max(ys), p[7], p[8])
    if k == "half":
        _, ax, c, z, rin, rout, a0, a1, side = p
        zz = (z, z + rout) if side == "up" else (z - rout, z)
        return (c - rout, c + rout, a0, a1, *zz) if ax == "y" else (a0, a1, c - rout, c + rout, *zz)
    raise ValueError(k)


def Draw(ax, view):
    order = sorted(Parts, key=lambda p: {"ref": 0, "stack": 1}.get(p["Kind"], 2))
    for part in order:
        if view == "side" and part["Name"].startswith("ControlBoxRef"):
            continue
        col, al = part["Color"], Alpha(part)
        if view == "plan" and part["Name"].startswith(("LibPad", "CartPad")):
            al = 0.4
        for p in part["Prims"]:
            x0, x1, y0, y1, z0, z1 = Extent(p)
            if view == "plan":
                if p[0] == "cyl" and p[1] == "z":
                    ax.add_patch(Circle((p[2], p[3]), p[4], fc=col, ec="#333333", lw=0.4, alpha=al))
                elif p[0] == "obox":
                    ax.add_patch(Polygon(OboxCorners(p), closed=True, fc=col, ec="#333333", lw=0.4, alpha=al))
                elif p[0] == "arc":
                    _, cx, cy, rin, rout, _, _, d0, d1 = p
                    th = [math.radians(d0 + (d1 - d0) * i / 40) for i in range(41)]
                    pts = [(cx + rout * math.cos(t), cy + rout * math.sin(t)) for t in th] + \
                          [(cx + rin * math.cos(t), cy + rin * math.sin(t)) for t in reversed(th)]
                    ax.add_patch(Polygon(pts, closed=True, fc=col, ec="#333333", lw=0.3, alpha=al))
                else:
                    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=col, ec="#333333", lw=0.4, alpha=al))
            else:
                a0, a1 = (x0, x1) if view == "front" else (y0, y1)
                circ = p[0] in ("cyl", "half") and ((view == "front" and p[1] == "y") or (view == "side" and p[1] == "x"))
                if circ and p[0] == "cyl":
                    ax.add_patch(Circle((p[2] if view == "front" else p[2], p[3]), p[4], fc=col, ec="#333333", lw=0.4,
                                        alpha=al))
                else:
                    ax.add_patch(Rectangle((a0, z0), a1 - a0, z1 - z0, fc=col, ec="#333333", lw=0.3, alpha=al))


fig = plt.figure(figsize=(18, 12.5))
gs = fig.add_gridspec(2, 3, width_ratios=[1.05, 1.0, 1.25], height_ratios=[1, 1], wspace=0.22, hspace=0.18)
ap = fig.add_subplot(gs[:, 0])
af = fig.add_subplot(gs[0, 1])
asd = fig.add_subplot(gs[1, 1])
at = fig.add_subplot(gs[:, 2])

# plan
Draw(ap, "plan")
ap.add_patch(Rectangle((0, 0), G.Strip["W"], G.Strip["D"], fill=False, ec="#333333", lw=1.2))
for k, (x, y) in G.Ax.items():
    ap.text(x, y, k, ha="center", va="center", fontsize=15, weight="bold")
ap.axhline(93.69, color=G.Tol["blue"], ls="--", lw=0.8)
ap.axhline(293.69, color=G.Tol["blue"], ls="--", lw=0.8)
ap.text(2, 296, "head axis reach (y 93.69..293.69)", fontsize=7, color=G.Tol["blue"])
ap.annotate("U worm stage (stays), z 0..95", xy=(125, 139), xytext=(20, 20), fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.6))
ap.annotate("I worm stage (stays), wheel axis moved\nto y 144.15 for the 30T drive", xy=(215, 160), xytext=(120, 420),
            fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.6))
ap.annotate("U motor band, proposed y 100..117", xy=(60, 108), xytext=(3, 60), fontsize=7, color=G.Tol["red"],
            arrowprops=dict(arrowstyle="->", lw=0.6, color=G.Tol["red"]))
ap.annotate("library spine, rails on -y (A) and +y (B)", xy=(72, 191), xytext=(3, 250), fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.6))
ap.annotate("loop plane y 191: 30T drive z 40,\n20T idler z 320", xy=(114, 191), xytext=(140, 330), fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.6))
ap.annotate("cartridge spine; loop plane x 243:\n30T drive + 20T idler at z 40,\ntwo 20T idlers at z 336.5",
            xy=(244, 154), xytext=(150, 20), fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.6))
ap.set_xlim(-5, 270)
ap.set_ylim(-5, 465)
ap.set_aspect("equal")
ap.set_title("Plan (A full, B empty; C full, D empty)", loc="left", fontsize=10)
ap.set_xlabel("x, mm from the strip's left edge")
ap.set_ylabel("y, mm from the inner front wall")
ap.grid(alpha=0.2)

# front (looking +y) and side (from the left, looking +x)
for ax, view, lab in ((af, "front", "x, mm"), (asd, "side", "y, mm from the inner front wall")):
    Draw(ax, view)
    for z, t, c in ((360, "transit plane 360", "#333333"), (350, "StorageCeiling 350", "#333333"),
                    (344, "S0 344 / C pick 350 / D land 339.5", G.Tol["blue"]), (97, "LowFloorTop 97", G.Tol["yellow"]),
                    (30, "floor bands 0..30", G.Tol["red"])):
        ax.axhline(z, color=c, ls=":", lw=0.8)
        ax.text(ax.get_xlim()[0] if False else (0 if view == "front" else 0), z + 2, t, fontsize=6.5, color=c)
    ax.axhline(0, color="#333333", lw=1.2)
    ax.set_ylim(-10, 375)
    ax.set_aspect("equal")
    ax.set_xlabel(lab)
    ax.set_ylabel("z, mm above the table")
    ax.grid(alpha=0.2)
af.set_xlim(-5, 270)
asd.set_xlim(-5, 465)
af.set_title("Front view, looking +y (everything overlaid)", loc="left", fontsize=10)
asd.set_title("Side view from the left, looking +x", loc="left", fontsize=10)
asd.text(103.69, 120, "A 44\npad 118.1", ha="center", fontsize=7)
asd.text(283.69, 352, "B 0, pad 344", ha="center", fontsize=7)
af.text(196, 152, "C 42, pad 150.0", ha="center", fontsize=7)
af.text(67.5, 120, "A pad 118.1", ha="center", fontsize=7)

# change list and numbers
at.axis("off")
txt = [
    ("v4 layout D1: the drives stay under the pads", True),
    ("", False),
    ("Capacity (v4_calc.py)", True),
    ("  library A+B: 32 -> 44 masks; pads 118.12..344.0, U travel 225.88", False),
    ("  cartridges C+D: 40 -> 42; C 150.0..345.24, D 139.50..334.74", False),
    ("  (46 cartridges with 2 x MGN7C, catalog values to read)", False),
    ("", False),
    ("What binds", True),
    ("  above the table the carriage window binds, not the floor:", False),
    ("  stroke + carriage height must fit between the turnarounds", False),
    ("  library: blocks 12.35..332.09 (2 x MGN12H, 91.8), tab 54.5..309", False),
    ("  cartridge: carriage 61.85..324.5 (2 x MGN7H, 62.6)", False),
    ("", False),
    ("Changes against v3 (v20261128-D)", True),
    ("  library: GT2 60T drive -> 30T (z 40, same shaft)", False),
    ("    608 idler with 43 mm flanges -> 20T toothed idler at z 320", False),
    ("    head plate 6.35 -> 4.76 mm, at 332.09..336.85", False),
    ("    rails 45..320.5 -> 12.35..332.09; spine to 332.09", False),
    ("    MGN12H blocks at 46.4 pitch (was 55); tab beside the blocks", False),
    ("    outboard 608 block after the drive pulley; +148 g bias on A", False),
    ("    cage spiders z 125..130 -> 97..102, gapped at the pad arms", False),
    ("  cartridge: 60T drive -> 30T drive + 20T idler, both at z 40", False),
    ("    base bar 62.5..68.85 -> 53.5..59.85; spine and rails 9 mm lower", False),
    ("    webs sized from the new lowest pads, 1.5 over the I housing", False),
    ("    (BE CartGeom: inner depth 53.5 for C, 43.0 for D, from the pad top)", False),
    ("    D's tube from z 133.5 (was 140)", False),
    ("  both: drivers at 0.5 A; 1.2 mm per motor turn, 1333.3 steps/mm", False),
    ("    S2 on the worm wheel 1.27 / 1.20 N.m, under KHK's 1.96", False),
    ("", False),
    ("Interface proposals (storage lead)", True),
    ("  move the U motor band (y 162..170) to y 100..117 and the library", False),
    ("  beam band and beam A's drop into the hollow spine; kept: 40 masks", False),
    ("", False),
    ("Study model checks (D1_Checks.txt)", True),
    ("  no clash at 5 states per tower (designed contacts excepted)", False),
    ("  tightest: pad arm A to the U housing 0.15 mm (as in v3), C/D webs", False),
    ("  to the I housing 1.50, blocks to rail stops / head plate 1.03,", False),
    ("  carriage plates to the base bar 4.45", False),
    ("  not modelled: joints, fasteners, clamps, bias steel, head checks", False),
]
y = 0.99
for t, b in txt:
    at.text(0.0, y, t, fontsize=9.5 if b else 8.5, weight="bold" if b else "normal", va="top", family="monospace" if not b
            else None, transform=at.transAxes)
    y -= 0.026

fig.suptitle("Storage towers v4, layout D1: both belt towers with their stacks brought down to the worm stages "
             "(study model, not the generator)", fontsize=13, x=0.01, ha="left")
fig.savefig(os.path.join(Here, "D1_sketch.png"), dpi=120, bbox_inches="tight")
print("wrote D1_sketch.png")
