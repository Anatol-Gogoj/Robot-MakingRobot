"""Cable and hose routes of the planned machine (issue #585), in the frame of tools/build_asbuilt_assembly.py (18-01).

What is here: the cable types with their sources, the two drag chains, the free loops, every stretch of route with its path,
bend radius and tie points, the brackets that carry them, and the runs (from, to, cable, connectors) that use the stretches.
Every place is read from the parts that tools/machine_parts.py and the generator draw (At below) or from their constants; this
module holds only the distances of a route from such a part.

A stretch is one bundle on one route: "fixed" (tied to parts that do not move against each other), "chain" (a drag chain) or
"loop" (a free loop whose two ends move against each other). It belongs to the motion group that carries it, and its shape can
depend on one axis. tools/check_machine_routes.py sweeps them all.

FOR PLANNING. The machine stands at the place of issue #583 only on paper, the scan is good to about 5 mm, and nothing here is
cut or ordered before the places are taped. A bracket drawn here is a stand-in, not a part to make.

Frame: X = machine X, Y from the front lower member's inner face toward the back, h above the bench; mm. Machine +Y goes to
the front, so to a smaller frame Y.
"""

import math

import numpy as np

try:                                   # the curve solver below also runs in plain Python
    import FreeCAD
    import Part

    import machine_parts as Parts
    V = FreeCAD.Vector
except ImportError:
    FreeCAD = Part = Parts = V = None

# ------------------------------------------------------------------------------------------ cables and hoses
# OD, the smallest bend radius where it moves and where it is fixed, kg/m. Web pages read 2026-12-23
Cables = {
    "FLEX5": dict(Name="5 x 22 AWG, shielded, continuous flex", OD=7.5, Move=7.5 * 7.5, Loop=6 * 7.5, Fixed=4 * 7.5, Kg=0.072,
                  Tag="DATASHEET", Source="igus CF140.03.05.UL data sheet: OD 7.5 at most; 7.5 x d in a chain, 6 x d "
                  "flexing, 4 x d fixed; 72 kg/km (static.chipdip.ru/lib/119/DOC021119813.pdf). An example, not an order"),
    "SENS4": dict(Name="4 x 26 AWG, shielded, continuous flex", OD=5.0, Move=50.0, Loop=40.0, Fixed=25.0, Kg=0.032,
                  Tag="DATASHEET", Source="igus CF240.01.04 data sheet: OD 5.0; 10 x d in a chain, 8 x d flexing, 5 x d "
                  "fixed; 32 kg/km (mm.digikey.com CF240.pdf). An example, not an order"),
    "USB": dict(Name="USB 2.0, continuous flex, A plug to A socket", OD=5.6, Move=70.0, Loop=70.0, Fixed=42.0, Kg=0.05,
                Tag="ASSUMED", Source="igus USB9040060: OD 0.22 in in a distributor's listing (nassaunationalcable.com), "
                "12.5 x d for the family (igus.eu, readycable USB); fixed radius 7.5 x d and weight ASSUMED"),
    "PE12": dict(Name="12 AWG green silicone wire", OD=4.5, Move=45.0, Loop=36.0, Fixed=18.0, Kg=0.05,
                 Tag="ASSUMED", Source="docs/BOM_ORDER.md, green silicone jumper along each moving run; OD and radii ASSUMED"),
    "SLOT4": dict(Name="4 x 22 AWG motor lead that lies in a 2020 slot", OD=5.5, Move=None, Loop=None, Fixed=22.0, Kg=0.05,
                  Tag="ASSUMED", Source="no part chosen: at most 5.5 OD, to lie in the beam's 6.2 slot"),
    "FEED14": dict(Name="2 x 14 AWG twisted pair, 24 V", OD=6.0, Move=None, Loop=None, Fixed=24.0, Kg=0.07,
                   Tag="ASSUMED", Source="docs/BOM_ORDER.md, red and blue 14 AWG THHN; OD of the twisted pair ASSUMED"),
    "PTFE": dict(Name="PTFE tube 4 x 2 mm", OD=4.0, Move=32.0, Loop=32.0, Fixed=32.0, Kg=0.02,
                 Tag="DATASHEET", Source="Festo PTFEN 4 x 0.5: 32 mm at least, a thinner wall than 4 x 2 and so on the "
                 "safe side; Parker's 2 x 4 tube is listed at 12.7 (zoro.com 201-0400100-NT-25)"),
}
Motor, Signal, Hose = "motor", "signal", "hose"

# One chain size for both chains. igus E2 mini series 10 stands for the size; Murrplastik, Kabelschlepp and others make close
# ones, whose outer width must be compared before one is bought
Chain = dict(Bi=63.0, Hi=18.0, Ba=76.0, Ha=23.0, R=75.0, Pitch=30.5, Divider=1.5,
             Source="igus E2 mini series 10, width 63, radius 75: inner 63 x 18, outer 76 x 23, pitch 30.5, cable at most 16 "
                    "(assets.rs-online.com, series 10 catalog page)")
ChainZ = dict(Chain, Bi=50.0, Ba=63.0, Source="the same series, width 50: inner 50 x 18, outer 63 x 23")
FillRule = 1.15                         # docs/head/INTERFACE.md section 10: inner width / sum of the ODs, plus a divider
HeightRule = 1.2                        # the same section: inner height / the largest OD
BundleK = 1.2                           # a round bundle's diameter over the root of the sum of the squared ODs
EndTail = 150.0                         # each end of a run: strip, connector, slack
FixedAllow = 0.05                       # on the fixed length, for the scan's +-5 and the ties
UsbLimit = 5000.0                       # igus: CFBUS.065 carries USB 2.0 up to 5 m

Notes = {
    "Routes.Bracket": ("ASSUMED", "issue #585: a stand-in for a cable bracket, NOT DESIGNED"),
    "Routes.Path": ("PROVISIONAL", "issue #585: a planned route; its places rest on issue #583 and the scan (+-5)"),
}


# ------------------------------------------------------------------------------------------ curves (no FreeCAD needed)
def Round(points, radii, step=6.0):
    """A polyline with its corners rounded: (sampled points, length, smallest radius used, problems)."""
    P = [np.array(p, float) for p in points]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * (len(P) - 2)
    assert len(radii) == len(P) - 2, "one radius per corner: %d for %d points" % (len(radii), len(P))
    out, bad, cut, least = [P[0]], [], [0.0] * len(P), float("inf")
    arcs = {}
    for i in range(1, len(P) - 1):
        a, b = P[i - 1] - P[i], P[i + 1] - P[i]
        ua, ub = a / np.linalg.norm(a), b / np.linalg.norm(b)
        turn = math.pi - math.acos(max(-1.0, min(1.0, float(ua @ ub))))
        if turn < 1e-3:
            continue
        t = radii[i - 1] * math.tan(turn / 2.0)
        cut[i], least = t, min(least, radii[i - 1])
        mid = (ua + ub) / np.linalg.norm(ua + ub)
        center = P[i] + mid * radii[i - 1] / math.cos(turn / 2.0)
        arcs[i] = (center, P[i] + ua * t, P[i] + ub * t, turn, radii[i - 1])
    for i in range(len(P) - 1):
        room = np.linalg.norm(P[i + 1] - P[i]) - cut[i] - cut[i + 1]
        if room < -0.05:
            bad.append("corner radii overlap by %.1f between points %d and %d" % (-room, i, i + 1))
    length, last = 0.0, P[0]

    def Line(q):
        nonlocal last, length
        d = np.linalg.norm(q - last)
        for k in range(1, max(1, int(math.ceil(d / step))) + 1):
            out.append(last + (q - last) * k / max(1, int(math.ceil(d / step))))
        length += d
        last = q

    for i in range(1, len(P)):
        if i in arcs:
            c, p, q, turn, r = arcs[i]
            Line(p)
            n = max(4, int(math.ceil(r * turn / step)))
            e1 = (p - c) / r
            e2 = (q - c) / r - e1 * float((q - c) @ e1) / r
            e2 /= np.linalg.norm(e2)
            for k in range(1, n + 1):
                out.append(c + r * (e1 * math.cos(turn * k / n) + e2 * math.sin(turn * k / n)))
            length += r * turn
            last = q
        elif i < len(P) - 1 or np.linalg.norm(P[i] - last) > 1e-9:
            Line(P[i])
    return np.array(out), length, least, bad


def Rod(p0, a0, p1, a1, L, EI=1.0, w=0.0, N=48, guess=None):
    """A slender rod of length L in a plane, clamped at both ends: (points, smallest radius, residual, angles). a0 and a1 are
    the tangent angles, a1 unwrapped so that a1 - a0 is the whole turn; w is its weight per length along -y. Newton's method on
    the bending and weight energy with the end point held by two Lagrange multipliers."""
    ds, k = L / N, EI * N / L
    d = np.array(p1, float) - np.array(p0, float)
    t = np.linspace(a0, a1, N) if guess is None else np.array(guess, float)
    t[0], t[-1] = a0, a1
    lam = np.zeros(2)
    c = w * ds * ds * (N - np.arange(N) - 0.5)
    A = np.zeros((N, N))
    for i in range(N - 1):
        A[i, i] += k
        A[i + 1, i + 1] += k
        A[i, i + 1] -= k
        A[i + 1, i] -= k
    nr = 1.0
    for _ in range(300):
        g = (A @ t + c * np.cos(t) - lam[0] * ds * np.sin(t) + lam[1] * ds * np.cos(t))[1:-1]
        con = np.array([ds * np.cos(t).sum() - d[0], ds * np.sin(t).sum() - d[1]])
        nr = np.abs(g).max() / k + np.abs(con).max()
        if nr < 1e-7:
            break
        H = A[1:-1, 1:-1] + np.diag((-c * np.sin(t) - lam[0] * ds * np.cos(t) - lam[1] * ds * np.sin(t))[1:-1])
        J = np.vstack([-ds * np.sin(t[1:-1]), ds * np.cos(t[1:-1])])
        K = np.block([[H, J.T], [J, np.zeros((2, 2))]])
        try:
            s = np.linalg.solve(K, -np.concatenate([g, con]))
        except np.linalg.LinAlgError:
            s = np.linalg.lstsq(K, -np.concatenate([g, con]), rcond=None)[0]
        m = min(1.0, 0.3 / max(1e-9, np.abs(s[:-2]).max()))
        t[1:-1] += m * s[:-2]
        lam += m * s[-2:]
    pts = np.vstack([[p0], np.array(p0) + np.cumsum(ds * np.c_[np.cos(t), np.sin(t)], axis=0)])
    return pts, ds / max(1e-12, np.abs(np.diff(t)).max()), nr, t


def ChainState(fixed, moving, L, R):
    """A chain with parallel runs 2R apart: (center of its bend along the travel, straight length left on the fixed and on the
    moving run). Lengths along the travel, the bend on the plus side."""
    c = (fixed + moving + L - math.pi * R) / 2.0
    return c, c - fixed, c - moving


def BundleD(kinds):
    return max(Cables[k]["OD"] for k in kinds) if len(kinds) == 1 else BundleK * math.sqrt(
        sum(Cables[k]["OD"] ** 2 for k in kinds))


# ------------------------------------------------------------------------------------------ stretches
class Stretch:
    """One bundle on one route. Shape(u) gives its points in the assembly's frame at the drawn pose of its carrier."""

    def __init__(self, key, group, kind, cls, need, on=(), axis=None, span=None, note="", ties=(), through=()):
        self.Key, self.Group, self.Kind, self.Class, self.Need = key, group, kind, cls, need
        self.On, self.Axis, self.Span, self.Note, self.Ties = tuple(on), axis, span, note, list(ties)
        self.Through = tuple(through)       # walls and grommets it passes through: named in the report, not a clash
        self.Cables = []                    # run names that pass here, filled by Runs
        self.Bad, self.Length, self.Least, self.Rate = [], 0.0, float("inf"), 0.0
        self.Shape, self.Half = None, None  # Half: a chain's (half thickness, half width along Y or X)
        self.States = {}

    @property
    def R(self):
        return BundleD(self.Cables) / 2.0 if self.Cables else 2.5


class Routes:
    """Everything this issue adds to the planned machine, built from its parts."""

    def __init__(self, items, E):
        self.Items, self.E = {it.Name: it for it in items}, E
        self.Stretches, self.Brackets, self.Runs, self.Loops = {}, [], [], {}
        self.Build()

    # ---- places
    def At(self, name):
        b = self.Items[name].Shape.BoundBox
        return dict(X0=b.XMin, X1=b.XMax, Y0=b.YMin, Y1=b.YMax, H0=b.ZMin, H1=b.ZMax, X=(b.XMin + b.XMax) / 2,
                    Y=(b.YMin + b.YMax) / 2, H=(b.ZMin + b.ZMax) / 2)

    def Add(self, s, pts=None, radii=30.0):
        if pts is not None:
            P, s.Length, s.Least, s.Bad = Round(pts, radii)
            s.Shape = lambda u, P=P: P
            s.Corners = [tuple(p) for p in pts]
        self.Stretches[s.Key] = s
        return s

    def Bracket(self, name, box, group, note, on=()):
        """A stand-in bracket: box = (x0, x1, y0, y1, h0, h1) or a list of them."""
        boxes = box if isinstance(box, list) else [box]
        self.Brackets.append(dict(Name="Route_" + name, Boxes=boxes, Group=group, Note=note, On=tuple(on)))

    def Loop(self, key, group, cls, plane, fixed, moving, down, L, axis, span, rmin, on=(), note=""):
        """A free loop. plane(a, b) maps the solver's plane to the frame; fixed and moving are functions of the axis value
        that give (a, b, tangent angle); down: whether weight acts along -b."""
        s = Stretch(key, group, "loop", cls, 12.0, on, axis, span, note)
        s.Length, s.Rmin = L, rmin
        table = {}
        n = max(2, int(math.ceil((span[1] - span[0]) / (0.5 if axis == "T" else 2.0))))
        us = [span[0] + (span[1] - span[0]) * k / n for k in range(n + 1)]
        # the bundle's stiffness is not known: solve it limp and stiff, and keep both shapes (N mm2 and N/mm)
        cases = ((2.0e3, 2.0e-3), (6.0e4, 2.0e-3)) if down else ((1.0, 0.0),)
        worst = 0.0
        for c, (EI, w) in enumerate(cases):
            g = None
            for u in us:
                a0, b0, t0 = fixed(u)
                a1, b1, t1 = moving(u)
                if g is not None:
                    g = g + np.linspace(0.0, t1 - g[-1], len(g))
                pts, R, nr, g = Rod((a0, b0), t0, (a1, b1), t1, L, EI, w, 60, g)
                worst = max(worst, nr)
                s.Least = min(s.Least, R)
                table.setdefault(u, []).append(np.array([plane(a, b) for a, b in pts]))
        if worst > 1e-4:
            s.Bad.append("the loop's shape did not converge (%.1e)" % worst)
        # how fast any point of the shape moves with the axis, for the check's bound
        for u, v in zip(us, us[1:]):
            for p, q in zip(table[u], table[v]):
                far = max(np.sqrt(((p[:, None] - q[None]) ** 2).sum(2)).min(1).max(),
                          np.sqrt(((q[:, None] - p[None]) ** 2).sum(2)).min(1).max())
                s.Rate = max(s.Rate, far / (v - u))
        s.Table, s.Us, s.GridError = table, us, s.Rate * (us[1] - us[0]) / 2.0
        s.Shape = lambda u: table[min(us, key=lambda x: abs(x - u))]
        self.Stretches[key] = s
        self.Loops[key] = s
        return s

    # ---- the machine
    def Build(self):
        A = self.At
        P = Parts.Pose
        hx = P["X"]                                          # places on the carriage are given from machine X
        beam, plateF, plateB = A("Gantry_X_beam"), A("Gantry_X_plate_front"), A("Gantry_X_plate_back")
        zTop, column = A("Head_Z_plate_top"), A("Head_Z_column")
        xMotor, endR = A("Gantry_X_motor"), A("Gantry_Y_plate_right")
        y1, y2 = A("Gantry_Y_motor_right"), A("Gantry_Y_motor_left")
        railR, midR = A("Frame_right_rail2040"), A("Frame_right_middle")
        rear, rearLow = A("Frame_back_center"), A("Frame_back_lower")
        midL, midF = A("Frame_left_middle"), A("Frame_front_middle")
        # the box's entries are read from its grommets where 18-01 places them, not from the enclosure's older box position
        side, top0 = A("Box_Upper side, right"), A("Box_Upper back")
        box = dict(RightFace=side["X1"], BackFace=top0["Y1"], LeftFace=A("Box_Upper side, left")["X0"])
        grommet = {}
        for key, start in (("UR", "Box_grommet, Upper side, right"), ("UB", "Box_grommet, Upper back"),
                           ("LB", "Box_grommet, Lower back"), ("UL", "Box_grommet, Upper side, left at 182"),
                           ("ULM", "Box_grommet, Upper side, left at 390")):
            hit = [n for n in self.Items if n.startswith(start)]
            if len(hit) != 1:
                raise RuntimeError("box entry %s: %d grommets named %s" % (key, len(hit), start))
            grommet[key] = A(hit[0])
        ent = {k: (g["X"] if k in ("UB", "LB") else g["Y"], g["H"]) for k, g in grommet.items()}
        C = Chain
        ha, hb = C["Ha"] / 2, C["Ba"] / 2
        xSpan = (Parts.GantryXMin, 770.0)
        ySpan, zSpan, bSpan = (0.0, 200.0), (0.0, Parts.HeadZMax), (0.0, 295.0)

        # ============================================================ the X chain, upright over the beam's back half
        # It stands with its open side up: the tent's rear film leaves no room for a loop lying behind the beam
        cy = plateF["Y1"] - 4.0 + hb                          # the chain's middle: just behind the carriage plate's face
        tray = plateF["H1"] + 9.0                             # the chain's underside, over the front plate
        low, up = tray + ha, tray + ha + 2 * C["R"]
        xFix, xEnd = 440.0, 60.0                              # fixed end; the moving end right of machine X
        links = int(math.ceil((max(xSpan[1] + xEnd - xFix, xFix - xSpan[0] - xEnd) + 300.0) / C["Pitch"]))
        Lx = links * C["Pitch"]
        s = Stretch("X chain", "GantryY", "chain", "mixed", 5.0, (r"Route_x_tray", r"Route_carriage", r"Route_lane_shelf"), "X", xSpan,
                    "fixed end at X %.0f on the beam's tray, moving end %.0f right of machine X, bend to the right" % (xFix, xEnd))
        s.Length, s.Links, s.Least, s.Rate, s.Half = Lx, links, C["R"], 1.0, (ha, hb)

        def XShape(u, n=14):
            m = u + xEnd
            c, _, _ = ChainState(xFix, m, Lx, C["R"])
            arc = [(c + C["R"] * math.sin(math.pi * k / n), cy, low + C["R"] - C["R"] * math.cos(math.pi * k / n))
                   for k in range(n + 1)]
            return np.array([(xFix, cy, low)] + arc + [(m, cy, up)])

        s.Shape = XShape
        s.Mounts = ("tray on the beam, X %.0f" % xFix, "carriage, %.0f right of machine X, %.0f over the bench" % (xEnd, up))
        s.State = lambda u: ChainState(xFix, u + xEnd, Lx, C["R"])
        self.Add(s)
        self.XChain = dict(Fix=xFix, End=xEnd, Low=low, Up=up, Y=cy, L=Lx, Links=links)
        # its tray: a strip on a 2020 bar that a 2020 upright holds at the beam's right end, right of the carriage's travel
        upX = plateB["X1"] - hx + xSpan[1] + 41.0
        self.Bracket("x_tray", [(425.0, 880.0, cy - 38.0, cy + 38.0, tray - 3.0, tray),
                                (425.0, upX + 20.0, cy - 10.0, cy + 10.0, tray - 23.0, tray - 3.0),
                                (upX, upX + 20.0, beam["Y1"], beam["Y1"] + 20.0, beam["H0"], tray - 23.0)], "GantryY",
                     "tray of the X chain: a 76 wide strip on a 2020 bar, 2020 upright on the beam's back at its right end",
                     (r"Gantry_X_beam", r"Gantry_Y_"))
        # the lane under the tray: signals over, motors under a thin aluminum shelf, which screens them
        laneY = cy + 23.0
        sigH, motH = low - 2 * 46.0, low - 2 * 56.0
        shelfH = (sigH + motH) / 2 - 0.5
        self.Bracket("lane_shelf", [(425.0, 840.0, laneY - 10.0, laneY + 10.0, shelfH - 1.0, shelfH + 1.0)]
                     + [(x, x + 3.0, cy + 10.0, laneY - 9.5, shelfH - 1.0, tray - 3.0) for x in (450.0, 640.0, 830.0)], "GantryY",
                     "aluminum shelf between the motor and the signal lane, hung from the tray's bar", (r"Route_x_tray",))

        # the carriage bracket: one 5 mm plate on the front plate's face, with a riser for the X chain's end and an arm for the
        # Z chain's fixed end
        pf0, pf1 = plateF["Y0"] - 5.0, plateF["Y0"]
        zMov, zFix = 47.0, 47.0 + 2 * C["R"]                 # the Z chain's legs, right of machine X
        zBase = 680.0
        hz = ChainZ["Ba"] / 2
        zy = pf0 - 4.0 - hz                                   # the Z chain's middle, in front of that plate
        self.Bracket("carriage", [(hx - 45.0, hx + 98.0, pf0, pf1, 536.0, 590.0), (hx + 60.0, hx + 98.0, pf0, pf1, 590.0, 695.0),
                                  (hx + 60.0, hx + 98.0, pf0, pf1, 695.0, up + ha + 4.0),
                                  (hx + 98.0, hx + zFix + 12.0, pf0, pf1, 655.0, 695.0),
                                  (hx + 60.0, hx + 98.0, pf1, cy + hb, up + ha, up + ha + 4.0),
                                  (hx + zFix - 12.0, hx + zFix + 12.0, zy - hz, pf0, zBase - 4.0, zBase)], "GantryX",
                     "cable plate on the X carriage: the X chain's moving end and the Z chain's fixed end",
                     (r"Gantry_X_plate_front",))

        # ============================================================ the Z chain, an arch right of the column
        zClamp = zTop["H1"] - 6.0
        zl = int(math.ceil((zSpan[1] / 2.0 + 300.0) / C["Pitch"]))
        Lz = zl * C["Pitch"]
        s = Stretch("Z chain", "GantryX", "chain", "mixed", 5.0, (r"Route_carriage", r"Route_z_clamp", r"Head_Z_plate_top"), "Z", zSpan,
                    "an arch: fixed end on the carriage, moving end at the Z module's top plate")
        s.Length, s.Links, s.Least, s.Rate, s.Half = Lz, zl, C["R"], 1.0, (ha, hz)

        def ZShape(u, n=14):
            c, _, _ = ChainState(zBase, zClamp - u, Lz, C["R"])
            mid = hx + (zMov + zFix) / 2
            arc = [(mid + C["R"] * math.cos(math.pi * k / n), zy, c + C["R"] * math.sin(math.pi * k / n)) for k in range(n + 1)]
            return np.array([(hx + zFix, zy, zBase)] + arc + [(hx + zMov, zy, zClamp - u)])

        s.Shape = ZShape
        s.Mounts = ("carriage, %.0f right of machine X, %.0f over the bench" % (zFix, zBase),
                    "Z module's top plate, %.0f right of machine X" % zMov)
        s.State = lambda u: ChainState(zBase, zClamp - u, Lz, C["R"])
        self.Add(s)
        self.ZChain = dict(L=Lz, Links=zl, Base=zBase, Clamp=zClamp, Y=zy, Fix=zFix, Mov=zMov)
        self.Bracket("z_clamp", (hx + zMov - ha - 2.0, hx + zMov + ha, zy - hz, zy + hz, zClamp, zClamp + 4.0), "HeadZ",
                     "angle at the Z module's top plate for the Z chain's moving end", (r"Head_Z_",))

        # ============================================================ frame to beam: two hanging loops at the right side
        # The clamps hang free of each other by 150 or more over the whole travel, so no Y chain is needed
        motX, sigX = endR["X1"] + 27.4, endR["X1"] + 71.4
        # the motors' loop hangs in front of the right Y motor; the signals' loop hangs outside of it and may go further back
        yMovM, yMovS = y1["Y0"] - 29.0, beam["Y0"] - 10.0
        yFix = 34.0
        hFix, hMov = railR["H1"] - 20.0, railR["H1"] - 20.0
        LyM, LyS = 560.0, 620.0
        for key, x, cls, yMov, L in (("Y loop, motors", motX, Motor, yMovM, LyM), ("Y loop, signals", sigX, Signal, yMovS, LyS)):
            self.Loop(key, "", cls, lambda a, b, x=x: (x, a, b), lambda u: (yFix, hFix, -math.pi / 2),
                      lambda u, y=yMov: (y - u, hMov, math.pi / 2), True, L, "Y", ySpan, None,
                      (r"Route_y_fixed_clamps", r"Route_y_arm"),
                      "hangs between the right rail's front end and an arm on the beam")
        self.Bracket("y_fixed_clamps", [(railR["X1"], sigX + 12.0, yFix - 10.0, yFix + 10.0, hFix, hFix + 20.0)], "",
                     "2020 on the right rail's outer face, with the loops' fixed clamps", (r"Frame_right_rail",))
        self.Bracket("y_arm", [(850.0, sigX + 12.0, beam["Y0"], beam["Y1"], beam["H1"], beam["H1"] + 20.0),
                               (motX - 10.0, motX + 10.0, yMovM - 10.0, beam["Y0"], beam["H1"], beam["H1"] + 4.0),
                               (motX - 10.0, motX + 10.0, yMovM - 10.0, yMovM + 10.0, hMov, beam["H1"]),
                               (sigX - 10.0, sigX + 10.0, yMovS - 10.0, yMovS + 10.0, hMov, beam["H1"] + 4.0)], "GantryY",
                     "2020 across the beam's right end with the loops' moving clamps", (r"Gantry_X_beam", r"Gantry_Y_"))
        self.YLoop = dict(Motor=motX, Signal=sigX, Fixed=yFix, MovingM=yMovM, MovingS=yMovS)

        # ============================================================ box to the loops
        rx, ry, rh = box["RightFace"], ent["UR"][0], ent["UR"][1]
        faceR = midR["X1"]
        rise = faceR + 9.8
        apex = hFix + 45.0
        frame, boxOn, wall = r"Frame_", r"Box_", (r"Box_grommet", r"Box_(Upper|Lower) (side|front|back)")
        self.Add(Stretch("Box to Y loop, motors", "", "fixed", Motor, 2.0, (frame, boxOn, r"Route_y_fixed"), through=wall, note="under the right "
                 "middle member, up its outer face in front of the Y plate's travel",
                 ties=["right middle member", "right top member", "right rail"]),
                 [(rx - 30.0, ry, rh), (rise, ry, rh), (rise, 92.0, rh + 70.0), (rise, 92.0, apex), (motX, yFix, apex),
                  (motX, yFix, hFix)], [30.0, 31.0, 31.0, 31.0])
        ux, uh = ent["UB"][0], ent["UB"][1]
        by = rear["Y1"] + 15.0
        bh = rear["H0"] - 1.0 + 4.0
        self.Add(Stretch("Box to Y loop, signals", "", "fixed", Signal, 2.0, (frame, boxOn, r"Route_y_fixed"), through=wall + (r"Enc_ChaseBaffle_CornerRight",),
                 note="rear chase to the right rear corner, through a notch the enclosure's corner baffle needs, along the right "
                 "middle member's outer face", ties=["back center member, rear face", "right middle member, outer face",
                                                     "right rail"]),
                 [(ux, box["BackFace"] - 25.0, uh), (ux, by, uh), (ux + 60.0, by, bh), (810.0, by, bh), (850.0, by + 9.0, bh),
                  (rise, by + 9.0, bh), (rise, 400.0, midR["H"]), (rise, 120.0, midR["H"]), (rise, 120.0, apex + 12.0), (sigX, yFix, apex + 12.0), (sigX, yFix, hFix)],
                 [30.0, 42.0, 42.0, 42.0, 34.0, 60.0, 42.0, 42.0, 42.0])

        # ============================================================ on the beam
        overM = beam["H1"] + 29.0                               # over the arm: motors, then signals, then the single leads
        over, over3 = overM + 17.0, overM + 29.0
        self.Add(Stretch("Beam lane, signals", "GantryY", "fixed", Signal, 4.0, (r"Route_lane_shelf", r"Route_y_arm", r"Route_x_tray"),
                 note="over the arm, along the shelf, and a U turn into the X chain's fixed end",
                 ties=["Y arm", "lane shelf", "X tray"]),
                 [(sigX, yMovS, hMov), (sigX, yMovS, over), (sigX - 75.0, laneY, over), (846.0, laneY, sigH),
                  (xFix - 60.0, laneY, sigH), (xFix - 60.0, cy, low), (xFix, cy, low)], [42.0, 42.0, 60.0, 42.0, 42.0])
        self.Add(Stretch("Beam lane, motors", "GantryY", "fixed", Motor, 4.0, (r"Route_lane_shelf", r"Route_y_arm", r"Route_x_tray"),
                 note="under the shelf, a U turn into the X chain's fixed end", ties=["Y arm", "lane shelf", "X tray"]),
                 [(motX, yMovM, hMov), (motX, yMovM, overM), (motX, laneY, overM), (868.0, laneY, overM), (812.0, laneY, motH),
                  (xFix - 74.0, laneY, motH), (xFix - 74.0, cy, low), (xFix, cy, low)], [42.0, 42.0, 34.0, 45.0, 44.0, 44.0])
        slotF, slotB = beam["Y0"] + 2.75, beam["Y1"] - 2.75
        self.Add(Stretch("X switch lead", "GantryY", "fixed", Signal, 1.5, (r"Gantry_X_beam", r"Route_y_arm"),
                 note="in the front upper slot of the beam", ties=["beam slot, slot cover"]),
                 [(beam["X0"] + 27.0, slotF, beam["H1"] - 10.0), (850.0, slotF, beam["H1"] - 10.0),
                  (878.0, beam["Y0"] - 14.0, beam["H1"] - 6.0), (888.0, beam["Y0"] - 14.0, overM + 11.0),
                  (sigX - 2.0, beam["Y0"] - 14.0, overM + 11.0), (sigX, yMovS, hMov)], [25.0, 25.0, 25.0, 25.0])
        self.Add(Stretch("Y2 motor lead", "GantryY", "fixed", Motor, 1.5, (r"Gantry_X_beam", r"Gantry_Y_", r"Route_y_arm"),
                 note="over the left Y plate, in the rear lower slot of the beam, inline connector at its right end",
                 ties=["left Y plate", "beam slot, slot cover"]),
                 [(y2["X"], y2["Y1"] + 5.0, y2["H"]), (y2["X"], y2["Y1"] + 5.0, beam["H1"] + 14.0),
                  (beam["X0"] + 14.0, y2["Y1"] + 5.0, beam["H1"] + 14.0), (beam["X0"] + 40.0, slotB, beam["H0"] + 10.0),
                  (846.0, slotB, beam["H0"] + 10.0), (862.0, cy + 37.0, beam["H0"] + 4.0), (864.0, cy + 37.0, over3),
                  (motX, cy + 37.0, over3), (motX, yMovM + 14.0, over3), (motX, yMovM, hMov)], 22.0)
        self.Add(Stretch("Y1 motor lead", "GantryY", "fixed", Motor, 1.5, (r"Gantry_Y_", r"Route_y_arm"),
                 note="up behind the right Y motor and over it, under the arm", ties=["Y arm"]),
                 [(motX + 13.0, y1["Y1"] + 5.0, y1["H"]), (motX + 13.0, y1["Y1"] + 5.0, y1["H1"] + 32.0),
                  (motX + 13.0, yMovM, y1["H1"] + 32.0)], 30.0)

        # ============================================================ on the X carriage
        turnH = up - 110.0
        self.Add(Stretch("X chain to Z chain", "GantryX", "fixed", "mixed", 4.0, (r"Route_carriage",),
                 note="turns back between the X chain's runs, then forward into the Z chain's foot", ties=["carriage plate"]),
                 [(hx + xEnd, cy, up), (hx - 5.0, cy, up), (hx - 5.0, cy, turnH), (hx + 94.0, cy, turnH), (hx + 125.0, zy, turnH),
                  (hx + zFix, zy, turnH), (hx + zFix, zy, zBase)], [54.9, 54.9, 42.0, 42.0, 42.0])
        xc = plateB["X0"] - hx - 10.0
        self.Add(Stretch("X motor lead", "GantryX", "fixed", Motor, 2.5, (r"Route_carriage", r"Gantry_X_motor"),
                 note="left of the back plate, between the plates over the wheels, up inside the Z chain's arch and back into the "
                 "X chain", ties=["back plate", "front plate", "carriage plate"]),
                 [(xMotor["X0"] - 3.0, xMotor["Y1"] - 36.0, xMotor["H"]), (hx + xc, xMotor["Y1"] - 36.0, xMotor["H"]),
                  (hx + xc, xMotor["Y1"] - 36.0, 512.0), (hx + xc, 414.0, 548.0), (hx + 135.0, 414.0, 548.0),
                  (hx + 135.0, 362.0, 580.0), (hx + 135.0, 362.0, turnH), (hx + 135.0, cy + 20.0, turnH),
                  (hx - 5.0, cy + 20.0, turnH), (hx - 5.0, cy + 20.0, up), (hx + xEnd, cy + 20.0, up)],
                 [30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 54.9, 54.9])

        # ============================================================ on the Z module
        zx = hx + zMov
        top = Parts.HeadTopZ0 + 12.0
        self.Add(Stretch("Z chain to head", "HeadZ", "fixed", Signal, 4.0, (r"Route_z_clamp", r"Route_head_connectors"),
                 note="straight down right of the column, tied at both end plates", ties=["Z top plate", "Z bottom plate"]),
                 [(zx, zy, zClamp), (zx, zy, top)], 42.0)
        self.Bracket("head_connectors", (zx - 17.0, zx + 17.0, zy - 14.0, zy + 14.0, Parts.HeadTopZ0 + 2.0, top - 1.0), "HeadZ",
                     "place for the head's three connectors, right of the column over the head's top; it belongs on the adapter of "
                     "issue #542")
        self.Add(Stretch("Z motor lead", "HeadZ", "fixed", Motor, 2.0, (r"Route_z_clamp", r"Head_Z_"),
                 note="ends in an inline connector right of the column; the motor's own lead goes on to its plug",
                 ties=["Z top plate"]), [(zx, zy + 14.0, zClamp), (zx, zy + 14.0, zClamp - 70.0)], 30.0)
        self.Add(Stretch("Z switch lead", "HeadZ", "fixed", Signal, 1.0, (r"Head_Z_", r"Route_z_clamp"),
                 note="to the switch on the column's right face; its height is not measured", ties=["column"]),
                 [(zx - 12.0, zy - 6.0, zClamp - 6.0), (zx - 12.0, zy - 6.0, 640.0), (column["X1"] + 5.0, column["Y"], 590.0)], 25.0)

        # ============================================================ the syringe tower: motors by the front, signals by the left
        bMotor, bSwitch, post = A("Syringe_B_motor"), A("Syringe_B_switch"), A("Syringe_post_2040")
        cMotor, cSwitch = A("Syringe_C_motor"), A("Syringe_C_switch")
        leftIn = midL["X1"]
        mast = (leftIn, leftIn + 20.0, 0.0, 20.0)
        mastTop = 600.0
        self.Bracket("mast", mast + (420.0, mastTop), "", "2020 mast on the left rail's front end for the syringe's loops",
                     (r"Frame_",))
        loopF, loopM = -47.0, cSwitch["X0"] + 3.0
        cMov = post["H1"] - 255.0
        cFix = cMov - bSpan[1] / 2 + 10.0                    # the loop hangs even at both ends of B
        Lb = 343.0
        sY, mY = post["Y"] + 4.0, post["Y1"] + 18.0
        for key, y, cls, r in (("B loop, motor", mY, Motor, None), ("B loop, signals", sY, Signal, None)):
            self.Loop(key, "", cls, lambda a, b, y=y: (a, y, b), lambda u: (loopF, cFix, -math.pi / 2),
                      lambda u: (loopM, cMov - u, math.pi / 2), True, Lb, "B", bSpan, None,
                      (r"Route_mast", r"Route_b_"), "hangs between the mast and the syringe's post, left of the post")
        self.Bracket("mast_arm", [(leftIn, leftIn + 20.0, 20.0, mY + 12.0, cFix, cFix + 20.0),
                                  (leftIn + 20.0, loopF + 8.0, sY - 8.0, mY + 12.0, cFix, cFix + 4.0)], "", "2020 arm on the mast with the "
                     "loops' fixed clamps", (r"Route_mast",))
        self.Bracket("b_clamps", [(loopM - 8.0, post["X0"], post["Y0"], post["Y1"], cMov, cMov + 14.0),
                                  (loopM - 8.0, loopM + 8.0, post["Y1"], mY + 8.0, cMov, cMov + 14.0)], "SyringeB",
                     "bracket on the syringe's post with the loops' moving clamps", (r"Syringe_",))
        self.BLoop = dict(L=Lb, Width=loopM - loopF)
        fh = A("Storage_X1_FarTie")["H1"] + 10.0                 # on standoffs, over the storage tower's two front ties
        self.Add(Stretch("Box to syringe, motors", "", "fixed", Motor, 2.0, (frame, boxOn), through=wall, note="up beside the right front post, in "
                 "over the box, along the top of the front middle member", ties=["right middle member", "front middle member, top"]),
                 [(rx - 30.0, ry, rh), (rise, ry, rh), (rise, 56.0, rh + 40.0), (rise, 56.0, fh + 15.0), (rx - 32.0, 56.0, fh + 15.0),
                  (rx - 74.0, -8.0, fh), (-20.0, -8.0, fh), (leftIn + 27.0, 14.0, fh)],
                 [30.0, 30.0, 34.0, 34.0, 34.0, 42.0])
        fx, fy = leftIn + 27.0, 14.0
        over2 = mastTop + 8.0
        self.Add(Stretch("Mast, C motor", "", "fixed", Motor, 1.0, (frame, r"Route_mast"), note="up the mast and over into its loop",
                 ties=["mast"]), [(fx, fy, fh), (fx, fy, over2), (loopF, mY, over2), (loopF, mY, cFix)], [30.0, 30.0])
        self.Add(Stretch("B motor lead", "", "fixed", Motor, 1.0, (frame, r"Syringe_B_motor"), note="down the left front post, along the "
                 "front lower member", ties=["left front post", "front lower member"]),
                 [(fx, fy, fh), (fx, fy, 30.0), (bMotor["X0"] - 3.0, fy + 16.0, 30.0)], [30.0])
        self.Add(Stretch("B loop to C motor", "SyringeB", "fixed", Motor, 1.0, (r"Syringe_", r"Route_b_"), note="up left of the post and "
                 "the plunger drive's column", ties=["syringe post", "plunger drive's column"]),
                 [(loopM, mY, cMov), (loopM - 16.0, mY, cMov + 60.0), (loopM - 16.0, mY, cSwitch["H1"] + 60.0),
                  (cMotor["X"], cMotor["Y0"] - 8.0, cMotor["H"])], 40.0)
        # signals: the left trunk behind the back center member, then forward on the left middle member under the parked lid
        tx, xT, xL = leftIn + 9.5, 40.0, 330.0
        self.Add(Stretch("Left trunk", "", "fixed", Signal, 2.0, (frame, boxOn), through=wall, note="rear chase, tied to the back center member's rear "
                 "face, to the left rear corner", ties=["back center member, rear face"]),
                 [(ux, box["BackFace"] - 25.0, uh), (ux, by, uh), (ux - 60.0, by, bh), (xL, by, bh)], [30.0, 42.0])
        self.Add(Stretch("Left trunk, end", "", "fixed", Signal, 2.0, (frame,), note="on behind the back center member after the lamp cable "
                 "has left", ties=["back center member, rear face"]), [(xL, by, bh), (xT, by, bh)])
        self.Add(Stretch("Left side", "", "fixed", Signal, 2.0, (frame,), note="down to the left middle member and forward on its inner "
                 "face, under the parked lid", ties=["left middle member, inner face"]),
                 [(xT, by, bh), (tx, by, bh), (tx, by, midL["H"]), (tx, 22.0, midL["H"])], [30.0, 30.0])
        railL, postBack = A("Frame_left_rail2040"), A("Frame_post_left_back")
        yx, yy = railL["X0"] - 8.4, postBack["Y0"] + 7.0         # on the left rail's outer face, behind the Y plate's place at Y0
        self.Add(Stretch("Y switch lead", "", "fixed", Signal, 1.0, (frame,), note="down past the corner plate, out between the left rear "
                 "post and the parked lid, up to the left rail's outer face", ties=["back center member, rear face", "left rear post"]),
                 [(xT, by, bh), (xT - 40.0, by + 10.0, bh), (-58.0, by + 10.0, bh), (-58.0, by + 10.0, 295.0), (-58.0, postBack["Y0"] - 5.5, 295.0), (yx, postBack["Y0"] - 5.5, 295.0),
                  (yx, yy, 345.0), (yx, yy, railL["H0"] + 8.0)], 25.0)
        gland = next(p for p in self.E.PassThroughs if p["Name"] == "P-VALVE")
        self.Add(Stretch("Argon valve lead", "", "fixed", Signal, 1.0, (frame,), through=(r"Enc_Skin_L",), note="down in the rear chase and "
                 "forward to the gland P-VALVE in the left skin", ties=["back center member, rear face", "left lower member"]),
                 [(xT, by, bh), (xT - 40.0, by + 12.0, bh), (-64.0, by + 12.0, bh), (-64.0, by + 12.0, 190.0), (-64.0, gland["Y"], gland["H"] + 4.0),
                  (A("Enc_Skin_L_fixed")["X1"], gland["Y"], gland["H"])], 25.0)
        self.Add(Stretch("Frame ground", "", "fixed", Motor, 1.0, (frame, boxOn), through=wall, note="to a lug under the right middle "
                 "member, on bare metal", ties=["right middle member"]),
                 [(rx - 30.0, ry, rh), (midR["X"], ry, rh), (midR["X"], ry, midR["H0"] - 3.0)], 18.0)
        self.Add(Stretch("Mast, C signals", "", "fixed", Signal, 1.0, (frame, r"Route_mast"), note="up beside the mast and over into its "
                 "loop", ties=["left front post", "mast"]),
                 [(tx, 22.0, midL["H"]), (tx + 19.0, 27.0, midL["H"] + 40.0), (tx + 19.0, 27.0, over2 - 18.0),
                  (loopF, sY, over2 - 18.0), (loopF, sY, cFix)], [25.0, 25.0, 25.0])
        self.Add(Stretch("B switch lead", "", "fixed", Signal, 1.0, (frame, r"Syringe_B_switch"), note="along the front middle member's "
                 "inner face", ties=["front middle member, inner face"]),
                 [(tx, 22.0, midL["H"]), (tx, 4.0, midL["H"] + 42.0), (tx + 36.0, 4.0, midF["H"]), (bSwitch["X0"] - 28.0, 4.0, midF["H"]),
                  (bSwitch["X0"] - 3.0, bSwitch["Y0"] + 6.0, bSwitch["H"])], 25.0)
        self.Add(Stretch("B loop to C switches", "SyringeB", "fixed", Signal, 1.0, (r"Syringe_", r"Route_b_"), note="up beside the post; "
                 "C_MIN at the top, C_MAX and the tip cap's servo lower down", ties=["syringe post", "plunger drive's column"]),
                 [(loopM, sY, cMov), (loopM, sY, cSwitch["H0"] - 60.0), (cSwitch["X0"] + 4.0, cSwitch["Y0"] - 7.0, cSwitch["H"])],
                 [40.0])
        cap = A("Syringe_cap_Servo") if "Syringe_cap_Servo" in self.Items else None
        self.CapServo = cap

        # ============================================================ the lid: lamp cable and argon hose, each with a flat loop
        pivot = np.array([Parts.LidPivotX, Parts.LidPivotY])
        shaft, hubTop = A("Spin_lid_pivot_shaft"), A("Spin_lid_collar")["H1"]
        lidTop = A("Spin_lid_plate_upper")["H1"]
        chuck = np.array([A("Spin_chuck_220")["X"], A("Spin_chuck_220")["Y"]])
        aim = math.atan2(*(chuck - pivot)[::-1])
        lh = lidTop + 1.5 + Cables["FLEX5"]["OD"] / 2           # it may rest on the lid's plate
        self.Lid = dict(Pivot=tuple(pivot), H=lh)

        def LidTie(r, side):
            """The moving tie on the arm at distance r from the pivot, side to the left of the arm's direction."""
            def f(u):
                a = aim - math.radians(u)
                q = pivot + r * np.array([math.cos(a), math.sin(a)]) + side * np.array([-math.sin(a), math.cos(a)])
                return q[0], q[1], a
            return f

        flat = (r"Route_lid_", r"Spin_lid_", r"Frame_back_center", r"Lid loop", r"Lamp ", r"Argon ")       # it slides on the lid's plate, under the member
        (x, y, turn), (r, side), L, whole = LidLoop["Fixed"], LidLoop["Moving"], LidLoop["L"], LidLoop["Turns"]
        turn, arm = math.radians(turn), LidTie(r, side)
        beside = (Cables["FLEX5"]["OD"] + Cables["PTFE"]["OD"]) / 2
        lamp = self.Loop("Lid loop, lamp", "", Signal, lambda a, b: (a, b, lh), lambda u: (x, y, turn),
                         lambda u: (*arm(u)[:2], arm(u)[2] + math.radians(whole)), False, L, "T", (0.0, Parts.LidSwingDeg), None, flat,
                         "a flat loop beside the lid's pivot, under the back center member; lamp cable and hose side by side in a wrap")
        hose = Stretch("Lid loop, hose", "", "loop", Hose, lamp.Need, flat, "T", lamp.Span, "in the wrap with the lamp cable")
        hose.Us, hose.Rate, hose.Bad, hose.GridError = lamp.Us, lamp.Rate * 1.2, list(lamp.Bad), lamp.GridError * 1.2
        hose.Table = {u: [Beside(q, -beside) for q in lamp.Table[u]] for u in lamp.Us}
        curves = [q for t in hose.Table.values() for q in t]
        hose.Length = max(float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum()) for q in curves)
        hose.Least = min(Curvature(q) for q in curves)
        hose.Shape = lambda u: hose.Table[min(hose.Us, key=lambda v: abs(v - u))]
        self.Stretches[hose.Key] = self.Loops[hose.Key] = hose
        f = arm(0.0)
        h0, g0 = hose.Table[0.0][0][0], hose.Table[0.0][0][-1]
        self.Bracket("lid_post", (f[0] - 5.0, f[0] + 10.0, f[1] - 6.0, f[1] + 6.0, A("Spin_lid_arm")["H1"], lh - 4.0),
                     "Lid", "post on the lid's arm that holds the loop's moving end", (r"Spin_lid_",))
        ux1, uy1 = math.cos(turn), math.sin(turn)
        self.Add(Stretch("Lamp lead", "", "fixed", Signal, 2.0, (frame, r"Argon "), note="from the trunk behind the back center member, forward and down under it to the loop",
                 ties=["back center member, rear face and underside"]),
                 [(xL, by, bh), (x - 75.0 * ux1, by, bh - 4.0), (x - 22.0 * ux1, y - 22.0 * uy1, lh), (x, y, lh)], [40.0, 40.0])
        f0 = f
        self.Add(Stretch("Lamp on the lid", "Lid", "fixed", Signal, 0.5, (r"Spin_lid_", r"Route_lid_", r"Argon hose on"), note="along the arm to the lid's "
                 "edge; the LED drivers' terminals are not measured", ties=["lid arm"]),
                 [(f0[0], f0[1], lh), (f0[0] - 2.0, f0[1] - 32.0, lh), (f0[0] - 45.0, f0[1] - 36.0, lh)], 30.0)
        skin = A("Enc_Skin_L_fixed")["X1"]
        ar = next(p for p in self.E.PassThroughs if p["Name"] == "P-AR")
        back, hh = min(h0[1] + 66.0, A("Enc_Skin_RL_fixed")["Y0"] - 3.0) if "Enc_Skin_RL_fixed" in self.Items else h0[1] + 66.0, lh - 7.0                    # room for the hose's U turn in the rear chase
        self.Add(Stretch("Argon hose, left side", "", "fixed", Hose, 1.0, (frame,), through=(r"Enc_Skin_L",), note="from the bulkhead "
                 "P-AR in the left skin over the left lower member, up in the rear chase, a U turn under the back center member",
                 ties=["left lower member", "back lower member", "back center member, rear face and underside"]),
                 [(skin, ar["Y"], ar["H"]), (-55.0, ar["Y"], ar["H"]), (-55.0, back, ar["H"] + 70.0), (-55.0, back, hh),
                  (h0[0] + 75.0, back, hh), (h0[0] + 75.0, h0[1] - 0.5, hh), (h0[0], h0[1], lh)], [32.0, 32.0, 32.0, 32.0, 32.0])
        fit = A("Spin_lid_diffuser_FittingPC4M10")
        self.Add(Stretch("Argon hose on the lid", "Lid", "fixed", Hose, 0.5, (r"Spin_lid_", r"Route_lid_"), note="over the lid to the "
                 "center hole and down into the diffuser's fitting", ties=["lid arm", "lid top plate"]),
                 [(g0[0], g0[1], lh), (fit["X"] + 14.0, fit["Y"] + 60.0, lh),
                  (fit["X"], fit["Y"], lh + 26.0), (fit["X"], fit["Y"], fit["H1"] - 4.0)], [32.0, 32.0])

        # ============================================================ the spin coater module
        module = A("Spin_module")
        lx, lbh = ent["LB"][0], ent["LB"][1]
        k = 1.0 / math.sqrt(2.0)
        gate = (module["X"] - 100.0 * k - 4.0, module["Y"] + 100.0 * k + 4.0)
        low1, low2 = rearLow["Y1"] + 4.0, rearLow["Y"]
        self.Add(Stretch("ODrive feed", "", "fixed", Motor, 1.0, (frame, boxOn, r"Spin_base"), through=wall + (r"Spin_module$",), note="on the back lower "
                 "member's rear face, then forward on the bench", ties=["back lower member, rear face", "module bar"]),
                 [(lx, box["BackFace"] - 25.0, lbh), (lx, low1 + 24.0, lbh), (lx - 60.0, low1, 14.0), (gate[0] + 110.0, low1, 14.0), (gate[0] + 60.0, low1, 33.0),
                  (gate[0] + 6.0, low1 - 50.0, 33.0), (gate[0], gate[1] + 40.0, 26.0), (gate[0], gate[1], 50.0)],
                 [24.0, 40.0, 40.0, 40.0, 24.0, 24.0])
        self.Add(Stretch("J11 serial link", "", "fixed", Signal, 1.0, (frame, boxOn, r"Spin_base"), through=wall + (r"Spin_module$",), note="on the back lower "
                 "member's top face, the aluminum between it and the feed", ties=["back lower member, top face", "module bar"]),
                 [(lx - 20.0, box["BackFace"] - 25.0, lbh), (lx - 20.0, low2 + 4.0, lbh - 6.0), (lx - 90.0, low2, rearLow["H1"] + 3.0),
                  (gate[0] - 6.0, low2, rearLow["H1"] + 3.0), (gate[0] - 32.0, gate[1] + 40.0, 24.0),
                  (gate[0] - 12.0, gate[1] + 2.0, 50.0)], [25.0, 25.0, 25.0, 25.0])

        # connector place for the storage tower: a mark on the box's left wall, no route (issue #585)
        for name in ("UL", "ULM"):
            y, h = ent[name]
            self.Bracket("storage_connector_" + name, (box["LeftFace"] - 20.0, box["LeftFace"] - 0.5, y - 12.0, y + 12.0, h - 12.0, h + 12.0), "",
                         "place of the storage tower's connector at box entry " + name, (r"Box_", r"Storage_"))
        self.DefineRuns()

    # ---- runs
    def DefineRuns(self):
        gx, m12 = "GX16-5 inline pair at the box pigtail", "GX12 inline pair at the box pigtail"
        toHead = ["X chain", "X chain to Z chain", "Z chain", "Z chain to head"]
        sig = ["Box to Y loop, signals", "Y loop, signals", "Beam lane, signals"]
        mot = ["Box to Y loop, motors", "Y loop, motors", "Beam lane, motors"]
        trunk = ["Left trunk", "Left trunk, end", "Left side"]
        SP = "round 13 mm plug at the head's connector place"
        R = self.Runs.append

        def Run(name, cable, src, dst, path, box="", end="", open_=(), cls=None):
            R(dict(Name=name, Cable=cable, From=src, To=dst, Path=path, Box=box, End=end, Open=list(open_), Class=cls))

        Run("X motor", "FLEX5", "box UR", "X motor on the carriage", mot + ["X chain", "X motor lead"], gx, "motor plug",
            ["which way the motor's plug faces (photo)"])
        Run("Y1 motor (right)", "FLEX5", "box UR", "right Y motor", mot[:2] + ["Y1 motor lead"], gx, "motor plug")
        Run("Y2 motor (left), moving part", "FLEX5", "box UR", "inline connector on the Y arm", mot[:2], gx, "GX16-5 inline pair")
        Run("Y2 motor (left), beam part", "SLOT4", "inline connector on the Y arm", "left Y motor", ["Y2 motor lead"],
            "GX16-5 inline pair", "motor plug", ["a 4 x 22 AWG lead of at most 5.5 OD is not chosen"])
        Run("Z motor", "FLEX5", "box UR", "Z motor's lead, right of the column",
            mot + ["X chain", "X chain to Z chain", "Z chain", "Z motor lead"], gx, "inline connector",
            ["which way the Z motor's plug faces (photo): the lead passes a gap of 11 beside the motor"])
        Run("Ground wire, gantry", "PE12", "box UR, PE stud", "carriage and Z module", mot + ["X chain", "X chain to Z chain", "Z chain"],
            "ring lug, bolted", "ring lug on the Z top plate", ["ring lugs on the beam, the carriage and the Z module: spots to scrape bare"])
        Run("Ground wire, frame", "PE12", "box UR, PE stud", "right middle member", ["Frame ground"], "ring lug, bolted",
            "ring lug on bare metal", ["how the box's own bond to the frame is made (PE bonding, docs/wiring/bom_frame.csv)"])
        Run("X limit switch", "SENS4", "box UB", "switch at the beam's left end", sig[:2] + ["X switch lead"], m12, "switch plug",
            ["the switch's place along the beam (photo, +-4)"])
        Run("Y limit switch", "SENS4", "box UB", "left rail, outer face at the rear", ["Left trunk", "Left trunk, end", "Y switch lead"], m12,
            "switch plug", ["the switch's place on the rail (photo, +-4)"])
        Run("Z limit switch", "SENS4", "box UB", "switch on the column's right face",
            sig + ["X chain", "X chain to Z chain", "Z chain", "Z switch lead"], m12, "switch plug",
            ["the switch's height on the column (issue #542's photo)"])
        for name, cable in (("Gripper servo", "FLEX5"), ("Head light", "SENS4"), ("Crash switch", "SENS4")):
            Run(name, cable, "box UB", "head connector place", sig + toHead, m12, SP,
                ["the head's adapter (issue #542) is not designed, so its connector place is ASSUMED"])
        Run("Camera USB, moving part", "USB", "right rail's front end", "camera on the head", sig[1:] + toHead,
            "USB A pair at the Y loop's fixed clamp", "USB plug",
            ["the fixed part to the Pi: the operator panel has no place on the machine yet"])
        Run("B motor (syringe height)", "FLEX5", "box UR", "B motor", ["Box to syringe, motors", "B motor lead"], gx, "motor plug")
        Run("C motor (plunger)", "FLEX5", "box UR", "C motor",
            ["Box to syringe, motors", "Mast, C motor", "B loop, motor", "B loop to C motor"], gx, "motor plug")
        Run("B limit switch", "SENS4", "box UB", "switch left of the B column", trunk + ["B switch lead"], m12, "switch plug")
        for name, op in (("C_MIN switch", []), ("C_MAX switch", ["the switch is not fitted; drawn to C_MIN's place"]),
                         ("Tip cap servo", ["the servo's lead length down to the cap; drawn to C_MIN's place"])):
            Run(name, "SENS4", "box UB", "plunger drive", trunk + ["Mast, C signals", "B loop, signals", "B loop to C switches"], m12,
                "plug", op)
        Run("Lamp supply", "FLEX5", "box UB", "lid", ["Left trunk", "Lamp lead", "Lid loop, lamp", "Lamp on the lid"], m12, "terminals on the lid",
            ["where the LED drivers' terminals are on the lid"])
        Run("Lid servo", "SENS4", "box UB", "back center member at the pivot", ["Left trunk", "Left trunk, end"], m12, "servo plug",
            ["the lid's servo has no place yet (issue #540): cut length to the left rear corner, longer than to the pivot"])
        Run("Lid switch", "SENS4", "box UB", "left middle member under the lid", trunk, m12, "switch plug",
            ["the lid switch (pin 39) is not fitted and has no place"])
        Run("Argon valve", "SENS4", "box UB", "gland P-VALVE in the left skin", ["Left trunk", "Left trunk, end", "Argon valve lead"], m12,
            "valve plug", ["the valve's place outside the left skin: add the length from the gland to it", "the coil's current"])
        Run("ODrive feed, 24 V", "FEED14", "box LB", "spin coater module, left rear", ["ODrive feed"], "inline pair, open type", "module plug",
            ["the module's cable entry (photo): left rear is ASSUMED"])
        Run("ODrive serial link, J11", "SENS4", "box LB", "spin coater module, left rear", ["J11 serial link"], m12, "module plug",
            ["the module's cable entry (photo): left rear is ASSUMED"])
        Run("Argon hose", "PTFE", "bulkhead P-AR in the left skin", "diffuser fitting on the lid",
            ["Argon hose, left side", "Lid loop, hose", "Argon hose on the lid"], "push-in bulkhead", "PC4-M10 push-in fitting",
            ["the valve's place outside the left skin and its thread (issue #251)"])
        for run in self.Runs:
            od = Cables[run["Cable"]]
            for key in run["Path"]:
                self.Stretches[key].Cables.append(run["Cable"])
            run["Class"] = Hose if run["Cable"] == "PTFE" else (
                Motor if any(self.Stretches[k].Class == Motor for k in run["Path"]) else Signal)
            run["Length"] = sum(self.Stretches[k].Length for k in run["Path"])
            free = sum(self.Stretches[k].Length for k in run["Path"] if self.Stretches[k].Kind == "fixed")
            run["Allow"] = FixedAllow * free + 2 * EndTail
            run["Cut"] = math.ceil((run["Length"] + run["Allow"]) / 50.0) * 50.0
            run["OD"] = od["OD"]
        for s in self.Stretches.values():
            for k in set(s.Cables):
                c = Cables[k]
                rule = c["Fixed"] if s.Kind == "fixed" else c["Move"] if s.Kind == "chain" else c["Loop"]
                if rule is None:
                    s.Bad.append("%s may not move" % c["Name"])
                elif s.Least < rule - 0.05:
                    s.Bad.append("bend radius %.1f, %s needs %.1f" % (s.Least, k, rule))
        self.Fill = {}
        for key in ("X chain", "Z chain"):
            ods = [Cables[k]["OD"] for k in self.Stretches[key].Cables]
            size = Chain if key == "X chain" else ChainZ
            need = FillRule * sum(ods) + Chain["Divider"]
            self.Fill[key] = dict(Sum=sum(ods), Need=need, Height=HeightRule * max(ods),
                                  Kg=sum(Cables[k]["Kg"] for k in self.Stretches[key].Cables))
            self.Fill[key]["Size"] = size
            if need > size["Bi"] + 1e-6:
                self.Stretches[key].Bad.append("needs %.1f inside, the chain has %.1f" % (need, size["Bi"]))
            if HeightRule * max(ods) > Chain["Hi"]:
                self.Stretches[key].Bad.append("too low for a cable of %.1f" % max(ods))

    # ---- solids
    def Solid(self, s, u):
        """The stretch as one shape at axis value u, for drawing."""
        P = s.Shape(u)
        if s.Kind == "chain":
            return ChainSolid(P, s.Half)
        P = P[-1] if isinstance(P, list) else P             # a loop is drawn stiff
        return Tube(P, s.R)

    def BracketShape(self, b):
        boxes = [Parts.Box(*q) for q in b["Boxes"]]
        return boxes[0] if len(boxes) == 1 else Part.makeCompound(boxes)


# The lid's flat loop: fixed tie (X, Y, tangent in degrees), moving tie (distance from the pivot, offset to the left of the
# arm), length, whole turn added to the arm's angle. Found by a search over these numbers for the largest bend radius with the
# loop off the pivot's shaft and under the back center member
LidLoop = dict(Fixed=(185.0, 464.0, 195.0), Moving=(100.0, 10.0), L=260.0, Turns=360.0)


def Beside(P, d):
    """A flat curve d to the right of P (its height kept)."""
    t = np.gradient(P[:, :2], axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    out = P.copy()
    out[:, 0] += d * t[:, 1]
    out[:, 1] -= d * t[:, 0]
    return out


def Curvature(P):
    """The smallest radius of a sampled curve: the circle through each three neighbors."""
    a, b, c = P[:-2], P[1:-1], P[2:]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    sides = np.linalg.norm(b - a, axis=1) * np.linalg.norm(c - b, axis=1) * np.linalg.norm(c - a, axis=1)
    return float((sides / np.maximum(4 * area, 1e-9)).min())


def Tube(P, r):
    """Round segments and joints along a polyline, one compound."""
    pts = [P[0]]
    for q in P[1:]:
        if np.linalg.norm(q - pts[-1]) > 0.5:
            pts.append(q)
    # leave out points on a straight line
    keep = [pts[0]]
    for a, b in zip(pts[1:], pts[2:]):
        d, e = b - a, a - keep[-1]
        if np.linalg.norm(np.cross(d, e)) > 1e-4 * np.linalg.norm(d) * np.linalg.norm(e):
            keep.append(a)
    keep.append(pts[-1])
    out = []
    for a, b in zip(keep, keep[1:]):
        out.append(Part.makeCylinder(r, float(np.linalg.norm(b - a)), V(*map(float, a)), V(*map(float, b - a))))
    out += [Part.makeSphere(r, V(*map(float, p))) for p in keep]
    return Part.makeCompound(out)


def ChainSolid(P, half):
    """Boxes along the chain's path (its plane is X-h), half thickness and half width along Y."""
    t, w = half
    out = []
    for a, b in zip(P, P[1:]):
        L = float(np.linalg.norm(b - a))
        if L < 0.2:
            continue
        box = Part.makeBox(L, 2 * w, 2 * t, V(0.0, -w, -t))
        box.Placement = FreeCAD.Placement(V(*map(float, a)), FreeCAD.Rotation(V(1, 0, 0), V(*map(float, (b - a) / L))))
        if abs((b - a)[0]) < 1e-6:                          # a vertical link: keep its width along Y
            box.Placement = FreeCAD.Placement(V(*map(float, a)), FreeCAD.Rotation(V(0, 1, 0), -90.0 if b[2] > a[2] else 90.0))
        out.append(box)
    return Part.makeCompound(out)


Colors = {Motor: "#EE7733", Signal: "#0077BB", Hose: "#009988", "mixed": "#AA3377", "bracket": "#332288"}


def AddTo(put, M, st, pose=None):
    """Draw the routes into a planned state: one item per stretch and bracket, in its motion group. M: the namespace of
    tools/build_machine_assembly.py; st: the state whose parts are already built."""
    M["Extra"].update(Notes)
    items, E = list(st.Items), M["E"]
    pose = pose or dict(Parts.Pose, T=0.0)
    r = Routes(items, E)
    for s in r.Stretches.values():
        it = put("Route_" + s.Key, "Frame", r.Solid(s, pose.get(s.Axis, 0.0) if s.Axis else 0.0), "placeholder", "ASSUMED",
                 ["Routes.Path"], s.Group, 0, s.Note)
        it.Route = s.Class
    for b in r.Brackets:
        it = put(b["Name"], "Frame", r.BracketShape(b), "placeholder", "ASSUMED", ["Routes.Bracket"], b["Group"], 0, b["Note"])
        it.Route = "bracket"
    return r
