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

# ------------------------------------------------------------------------------------------ the head's load, from its lead
HeadYMax = 170.0                       # machine Y at most with Gripper-B (issue 542): its camera meets the front top rail at about 176
MaskOnRing = (72.5, 5.46)              # a seated mask: radius with its label ear, and how far it reaches below the ring face (CAD)
CameraFront = (40.0, 88.0, (417.0, 510.0))      # camera and light (issue 346): in front of the head axis from, to; h at Z 0. ASSUMED
CameraSide = (-20.0, 60.0)             # the same in X from the head axis. ASSUMED: holds the drawn and the corrected place

# ------------------------------------------------------------------------------------------ cables and hoses
# OD, the smallest bend radius where it moves and where it is fixed, kg/m. Web pages read 2026-12-23
Cables = {
    "FLEX5": dict(Name="5 x 22 AWG, shielded, continuous flex", OD=7.5, Move=7.5 * 7.5, Loop=6 * 7.5, Fixed=4 * 7.5, Kg=0.072,
                  Tag="DATASHEET", Source="igus CF140.03.05.UL data sheet: OD 7.5 at most; 7.5 x d in a chain, 6 x d "
                  "flexing, 4 x d fixed; 72 kg/km (static.chipdip.ru/lib/119/DOC021119813.pdf). An example, not an order"),
    "SENS4": dict(Name="4 x 26 AWG, shielded, continuous flex", OD=5.0, Move=50.0, Loop=40.0, Fixed=25.0, Kg=0.032,
                  Tag="DATASHEET", Source="igus CF240.01.04 data sheet: OD 5.0; 10 x d in a chain, 8 x d flexing, 5 x d "
                  "fixed; 32 kg/km (mm.digikey.com CF240.pdf). An example, not an order"),
    "PAIR1": dict(Name="1 shielded twisted pair, 24 AWG, continuous flex", OD=5.0, Move=37.5, Loop=30.0, Fixed=20.0, Kg=0.033,
                  Tag="DATASHEET", Source="igus CF211-02-01-02 data sheet: OD 5.0 at most; 7.5 x d in a chain, 6 x d flexing, "
                  "4 x d fixed; 33 kg/km (cableorganizer.com chainflex_CF211_USen.pdf). An example, not an order"),
    "PAIR2": dict(Name="2 shielded twisted pairs, 24 AWG, continuous flex", OD=6.5, Move=48.8, Loop=39.0, Fixed=26.0, Kg=0.051,
                  Tag="DATASHEET", Source="igus CF211-02-02-02, the same sheet: OD 6.5 at most, 51 kg/km"),
    "USB": dict(Name="USB 2.0, continuous flex, A plug to A socket", OD=5.6, Move=70.0, Loop=70.0, Fixed=42.0, Kg=0.05,
                Tag="ASSUMED", Source="igus USB9040060: OD 0.22 in in a distributor's listing (nassaunationalcable.com), "
                "12.5 x d for the family (igus.eu, readycable USB); fixed radius 7.5 x d and weight ASSUMED"),
    "PE12": dict(Name="12 AWG green silicone wire", OD=4.5, Move=45.0, Loop=36.0, Fixed=18.0, Kg=0.05,
                 Tag="ASSUMED", Source="docs/BOM_ORDER.md, green silicone jumper along each moving run; OD and radii ASSUMED"),
    "PE12F": dict(Name="12 AWG green THHN wire", OD=3.3, Move=None, Loop=None, Fixed=13.0, Kg=0.04,
                  Tag="ASSUMED", Source="the control box's green 12 AWG THHN; OD 3.3, fixed radius 4 x d ASSUMED"),
    "SLOT4": dict(Name="4 x 24 AWG, shielded, thin enough for a 2020 slot", OD=5.5, Move=55.0, Loop=44.0, Fixed=27.5, Kg=0.045,
                  Tag="DATASHEET", Source="igus CF240.02.04 (4 x 0.25), the sheet of SENS4: OD 5.5 at most; 10, 8 and 5 x d; 45 kg/km. An "
                  "example, not an order. It lies in the beam's 6.2 slot; Belden 8723 is thinner, but its bends of 41 to 44 do not fit here"),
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
    t = a0 + (a1 - a0) * (np.arange(N) + 0.5) / N if guess is None else np.array(guess, float)
    lam = np.zeros(2)
    c = w * ds * ds * (N - np.arange(N) - 0.5)
    A, hold = np.zeros((N, N)), np.zeros(N)
    for i in range(N - 1):
        A[i, i] += k
        A[i + 1, i + 1] += k
        A[i, i + 1] -= k
        A[i + 1, i] -= k
    A[0, 0] += 2 * k
    A[-1, -1] += 2 * k
    hold[0], hold[-1] = 2 * k * a0, 2 * k * a1
    nr = 1.0
    for _ in range(300):
        g = A @ t - hold + c * np.cos(t) - lam[0] * ds * np.sin(t) + lam[1] * ds * np.cos(t)
        con = np.array([ds * np.cos(t).sum() - d[0], ds * np.sin(t).sum() - d[1]])
        nr = np.abs(g).max() / k + np.abs(con).max()
        if nr < 1e-7:
            break
        H = A + np.diag(-c * np.sin(t) - lam[0] * ds * np.cos(t) - lam[1] * ds * np.sin(t))
        J = np.vstack([-ds * np.sin(t), ds * np.cos(t)])
        K = np.block([[H, J.T], [J, np.zeros((2, 2))]])
        try:
            s = np.linalg.solve(K, -np.concatenate([g, con]))
        except np.linalg.LinAlgError:
            s = np.linalg.lstsq(K, -np.concatenate([g, con]), rcond=None)[0]
        m = min(1.0, 0.3 / max(1e-9, np.abs(s[:-2]).max()))
        t += m * s[:-2]
        lam += m * s[-2:]
    pts = np.vstack([[p0], np.array(p0) + np.cumsum(ds * np.c_[np.cos(t), np.sin(t)], axis=0)])
    turn = max(np.abs(np.diff(t)).max(), 2 * abs(t[0] - a0), 2 * abs(t[-1] - a1))
    return pts, ds / max(1e-12, turn), nr, t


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
            g, was = None, 0.0
            for u in us:
                a0, b0, t0 = fixed(u)
                a1, b1, t1 = moving(u)
                if g is not None:
                    g = g + np.linspace(0.0, t1 - was, len(g))
                was = t1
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
        self.XMin = Parts.GantryXMin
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
                                (upX, upX + 20.0, beam["Y1"], beam["Y1"] + 20.0, beam["H1"] - 16.0, tray - 23.0)], "GantryY",
                     "tray of the X chain: a 76 wide strip on a 2020 bar, on a 2020 upright behind the Y arm and the beam, over the Y plate's wheel",
                     (r"Gantry_X_beam", r"Route_y_arm"))
        # the lane under the tray: signals over, motors under a thin aluminum shelf, which screens them
        laneY = cy + 23.0
        sigH, motH = low - 2 * 46.0, low - 2 * 56.0
        shelfH = (sigH + motH) / 2 - 0.5
        self.Bracket("lane_shelf", [(425.0, 800.0, laneY - 10.0, laneY + 10.0, shelfH - 1.0, shelfH + 1.0)]
                     + [(x, x + 3.0, cy + 10.0, laneY - 9.5, shelfH - 1.0, tray - 3.0) for x in (450.0, 620.0, 790.0)], "GantryY",
                     "aluminum shelf between the motor and the signal lane, hung from the tray's bar", (r"Route_x_tray",))

        # the carriage bracket: one 5 mm plate on the front plate's face, with a riser for the X chain's end and an arm for the
        # Z chain's fixed end
        pf0, pf1 = plateF["Y0"] - 9.0, plateF["Y0"] - 4.0       # on 4 mm spacers, to stand clear of the X chain
        zMov, zFix = 47.0, 47.0 + 2 * C["R"]                 # the Z chain's legs, right of machine X
        zBase = 680.0
        hz = ChainZ["Ba"] / 2
        zy = pf0 - 5.5 - hz                                   # the Z chain's middle, in front of that plate
        turnH = up - 109.0
        self.Bracket("carriage", [(hx - 25.0, hx + 60.0, cy - 0.75, cy + 0.75, turnH - 12.0, up + ha + 4.0),
                                  (hx + 60.0, hx + 78.0, cy - 0.75, cy + 0.75, turnH - 12.0, up - ha - 6.0),
                                  (hx + 118.0, hx + zFix - 12.0, zy - 5.0, zy - 3.5, turnH - 12.0, zBase - 4.0),
                                  (hx - 45.0, hx + 98.0, pf0, pf1, 536.0, 590.0), (hx + 60.0, hx + 84.0, pf0, pf1, 590.0, 655.0),
                                  (hx + 60.0, hx + 98.0, pf0, pf1, 655.0, up + ha + 4.0),
                                  (hx + 98.0, hx + zFix + 12.0, pf0, pf1, 655.0, 695.0),
                                  (hx + 60.0, hx + 98.0, pf1, cy + hb, up + ha, up + ha + 4.0),
                                  (hx + zFix - 12.0, hx + zFix + 12.0, zy - hz, pf0, zBase - 4.0, zBase)], "GantryX",
                     "cable plate on the X carriage: the X chain's moving end, the Z chain's fixed end, and two aluminum screens "
                     "between the motor and the signal cables",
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
        self.Bracket("z_clamp", (hx + zMov - ha - 2.0, hx + zMov + ha, zy - hz, zy + hz, zClamp - 4.0, zClamp), "HeadZ",
                     "angle at the Z module's top plate for the Z chain's moving end", (r"Head_Z_",))

        # ============================================================ frame to beam: two hanging loops at the right side
        # The clamps hang free of each other by 150 or more over the whole travel, so no Y chain is needed
        motX, sigX = endR["X1"] + 28.2, endR["X1"] + 72.0         # as far out as the enclosure's side panel allows
        # the motors' loop hangs in front of the right Y motor; the signals' loop hangs outside of it and may go further back
        yMovM, yMovS = y1["Y0"] - 32.5, beam["Y0"] - 10.0
        yFix, yFixS = 34.0, 40.0
        hFix, hMov = railR["H1"] - 20.0, railR["H1"] - 20.0
        LyM, LyS = 560.0, 650.0
        for key, x, cls, yF, yMov, L in (("Y loop, motors", motX, Motor, yFix, yMovM, LyM),
                                         ("Y loop, signals", sigX, Signal, yFixS, yMovS, LyS)):
            self.Loop(key, "", cls, lambda a, b, x=x: (x, a, b), lambda u, y=yF: (y, hFix, -math.pi / 2),
                      lambda u, y=yMov: (y - u, hMov, math.pi / 2), True, L, "Y", ySpan, None,
                      (r"Route_y_fixed_clamps", r"Route_y_arm"),
                      "hangs between the right rail's front end and an arm on the beam")
        self.Bracket("y_fixed_clamps", [(railR["X1"], sigX + 12.0, yFix - 10.0, yFixS + 10.0, hFix, hFix + 20.0)], "",
                     "2020 on the right rail's outer face, with the loops' fixed clamps", (r"Frame_right_rail",))
        self.Bracket("y_arm", [(850.0, sigX + 12.0, beam["Y0"], beam["Y1"], beam["H1"] + 3.0, beam["H1"] + 23.0),
                               (motX - 10.0, motX + 8.0, yMovM + 10.0, beam["Y0"], beam["H1"] + 3.0, beam["H1"] + 7.0),
                               (motX - 17.0, motX + 8.0, yMovM + 10.0, yMovM + 13.0, hMov, beam["H1"] + 3.0),
                               (sigX - 10.0, sigX + 10.0, yMovS + 8.5, yMovS + 11.5, hMov, beam["H1"] + 3.0)], "GantryY",
                     "2020 across the beam's right end, on a 3 mm shim that clears the Y plate, with the loops' moving clamps", (r"Gantry_X_beam", r"Gantry_Y_"))
        self.YLoop = dict(Motor=motX, Signal=sigX, Fixed=yFix, MovingM=yMovM, MovingS=yMovS)

        # ============================================================ box to the loops
        rx, ry, rh = box["RightFace"], ent["UR"][0], ent["UR"][1]
        faceR = midR["X1"]
        rise = faceR + 9.8
        apex = hFix + 45.0
        frame, boxOn = r"Frame_", r"Box_"
        wallR, wallB, wallL = ((r"Box_grommet.*" + n, "Box_" + n.split(" at ")[0]) for n in ("Upper side, right at 120", "Upper back at 70",
                                                                                          "Lower back"))
        self.Entry = {"Box to Y loop, motors": "UR", "Ground trunk": "UR", "Box to syringe, motors": "UR", "Box to Y loop, signals": "UB",
                      "Left trunk": "UB", "ODrive feed": "LB", "J11 serial link": "LB"}
        self.EntryAt = {k: ("X", box["RightFace"]) + ent[k] if k == "UR" else ("Y", box["BackFace"]) + ent[k] for k in ("UR", "UB", "LB")}
        self.Add(Stretch("Box to Y loop, motors", "", "fixed", Motor, 2.0, (frame, boxOn, r"Route_y_fixed"), through=wallR, note="out under "
                 "the right middle member, up its outer face in front of the Y plate's travel",
                 ties=["right middle member", "right top member", "right rail"]),
                 [(rx - 30.0, ry + 1.0, rh), (rise, ry + 1.0, rh), (rise, 87.5, rh + 70.0), (rise, 87.5, apex), (motX, yFix, apex),
                  (motX, yFix, hFix)], [30.0, 31.0, 30.0, 30.0])
        # the gantry's ground bar: a bar kit on bare metal on top of the right middle member, close to entry UR (control box lead)
        bar = (midR["X0"], midR["X1"], 106.0, 162.0, midR["H1"], midR["H1"] + 12.0)
        self.Bracket("ground_bar", bar, "", "the gantry's ground bar, on bare metal on the right middle member; its wires come off here "
                     "when the box is lifted out", (r"Frame_right_middle",))
        bx, by0, bh0 = midR["X"], 118.0, bar[5] + 3.0
        yTrunk = ry + 14.0                                   # behind the motors in the 50 hole
        onBar = (frame, boxOn, r"Route_ground_bar", r"Route_y_fixed")
        self.Add(Stretch("Ground trunk", "", "fixed", Motor, 1.0, onBar, through=wallR, note="with the motors to the member, then to the "
                 "ground bar on it", ties=["right middle member"]),
                 [(rx - 30.0, yTrunk, rh), (rise - 4.0, yTrunk, rh), (rise - 4.0, yTrunk, bh0), (bx, yTrunk, bh0)], [13.0, 13.0])
        self.Add(Stretch("Ground bar to Y loop", "", "fixed", Motor, 1.0, onBar, note="forward on the member, up its outer face beside the "
                 "motors", ties=["right middle member", "right rail"]),
                 [(bx, by0, bh0), (bx, 72.0, bh0), (rise, 72.0, bh0 + 24.0), (rise, 72.0, hFix + 28.0), (motX, yFix, hFix + 28.0),
                  (motX, yFix, hFix)], 18.0)
        self.Add(Stretch("Ground bar to frame", "", "fixed", Motor, 1.0, onBar, note="a short lug wire", ties=["right middle member"]),
                 [(bx, 153.0, bh0), (bx, 198.0, bh0)])
        ux, uh = ent["UB"][0], ent["UB"][1]
        by = rear["Y1"] + 15.0
        bh = rear["H0"] - 1.0 + 4.0
        self.Add(Stretch("Box to Y loop, signals", "", "fixed", Signal, 2.0, (frame, boxOn, r"Route_y_fixed"), through=wallB + (r"Enc_ChaseBaffle_CornerRight",),
                 note="rear chase to the right rear corner, through a notch the enclosure's corner baffle needs, along the right "
                 "middle member's outer face", ties=["back center member, rear face", "right middle member, outer face",
                                                     "right rail"]),
                 [(ux, box["BackFace"] - 25.0, uh), (ux, by, uh), (ux + 60.0, by, bh), (810.0, by, bh), (850.0, by + 9.0, bh),
                  (rise, by + 9.0, bh), (rise, 400.0, midR["H"] + 6.0), (rise, 146.0, midR["H"] + 6.0), (rise, 146.0, apex + 12.0), (sigX, yFixS, apex + 12.0), (sigX, yFixS, hFix)],
                 [30.0, 42.0, 42.0, 42.0, 34.0, 60.0, 42.0, 42.0, 42.0])

        # ============================================================ on the beam
        overM = beam["H1"] + 32.0                               # over the arm: motors, then signals, then the single leads
        over, over3 = overM + 17.0, overM + 29.0
        self.Add(Stretch("Beam lane, signals", "GantryY", "fixed", Signal, 4.0, (r"Route_lane_shelf", r"Route_y_arm", r"Route_x_tray"),
                 note="over the arm, along the shelf, and a U turn into the X chain's fixed end",
                 ties=["Y arm", "lane shelf", "X tray"]),
                 [(sigX, yMovS, hMov), (sigX, yMovS, over), (sigX - 75.0, laneY, over), (870.0, laneY, over), (800.0, laneY, sigH),
                  (xFix - 60.0, laneY, sigH), (xFix - 60.0, cy + 15.0, low), (xFix, cy + 15.0, low)], [42.0, 42.0, 42.0, 42.0, 42.0, 42.0])
        self.Add(Stretch("Beam lane, motors", "GantryY", "fixed", Motor, 4.0, (r"Route_lane_shelf", r"Route_y_arm", r"Route_x_tray"),
                 note="under the shelf, a U turn into the X chain's fixed end", ties=["Y arm", "lane shelf", "X tray"]),
                 [(motX, yMovM, hMov), (motX, yMovM, overM), (motX, laneY, overM), (878.0, laneY, overM), (825.0, laneY, motH),
                  (xFix - 150.0, laneY, motH), (xFix - 150.0, laneY, low), (xFix - 92.0, laneY, low), (xFix - 40.0, cy - 20.0, low),
                  (xFix, cy - 20.0, low)], [42.0, 42.0, 30.0, 45.0, 42.0, 42.0, 30.0, 30.0])
        slotF, slotB = beam["Y0"] + 2.75, beam["Y1"] - 2.75
        self.Add(Stretch("X switch lead", "GantryY", "fixed", Signal, 1.5, (r"Gantry_X_beam", r"Route_y_arm"),
                 note="in the front upper slot of the beam", ties=["beam slot, slot cover"]),
                 [(beam["X0"] + 27.0, slotF, beam["H1"] - 10.0), (850.0, slotF, beam["H1"] - 10.0),
                  (878.0, beam["Y0"] - 14.0, beam["H1"] - 6.0), (888.0, beam["Y0"] - 14.0, overM + 11.0),
                  (sigX - 13.0, beam["Y0"] - 14.0, overM + 11.0), (sigX - 13.0, yMovS, hMov)], [25.0, 25.0, 25.0, 25.0])
        self.Add(Stretch("Y2 motor lead", "GantryY", "fixed", Motor, 1.5, (r"Gantry_X_beam", r"Gantry_Y_", r"Route_y_arm"),
                 note="behind the left Y plate, in the rear lower slot of the beam up to X 840, then up behind the beam and over the arm",
                 ties=["left Y plate", "beam slot, slot cover"]),
                 [(y2["X"], y2["Y1"] + 5.0, y2["H"]), (y2["X"], beam["Y1"] + 43.0, beam["H0"] + 6.0),
                  (beam["X0"] + 8.0, beam["Y1"] + 43.0, beam["H0"] + 10.0), (beam["X0"] + 60.0, slotB, beam["H0"] + 10.0),
                  (846.0, slotB, beam["H0"] + 10.0), (862.0, cy + 37.0, beam["H0"] + 4.0), (864.0, cy + 37.0, over3),
                  (motX - 11.0, cy + 37.0, over3), (motX - 11.0, yMovM, over3), (motX - 11.0, yMovM, hMov)], 27.5)
        self.Add(Stretch("Y1 motor lead", "GantryY", "fixed", Motor, 1.5, (r"Gantry_Y_", r"Route_y_arm"),
                 note="up behind the right Y motor and over it, under the arm", ties=["Y arm"]),
                 [(motX + 14.0, y1["Y1"] + 5.0, y1["H"]), (motX + 14.0, y1["Y1"] + 5.0, hMov + 34.0), (motX + 14.0, yMovM, hMov + 34.0),
                  (motX + 14.0, yMovM, hMov)], 30.0)

        # ============================================================ on the X carriage
        self.Add(Stretch("X to Z, motors", "GantryX", "fixed", Motor, 4.0, (r"Route_carriage",),
                 note="turns back between the X chain's runs in front of the screen, then forward into the Z chain's foot", ties=["carriage plate"]),
                 [(hx + xEnd, cy - 13.0, up), (hx - 5.0, cy - 13.0, up), (hx - 5.0, cy - 13.0, turnH), (hx + 81.0, cy - 13.0, turnH),
                  (hx + 111.0, zy - 16.0, turnH), (hx + zFix, zy - 16.0, turnH), (hx + zFix, zy - 16.0, zBase)], [53.0, 53.0, 30.0, 30.0, 30.0])
        self.Add(Stretch("X to Z, signals", "GantryX", "fixed", Signal, 4.0, (r"Route_carriage",),
                 note="the same way behind the screen", ties=["carriage plate"]),
                 [(hx + xEnd, cy + 15.0, up), (hx - 5.0, cy + 15.0, up), (hx - 5.0, cy + 15.0, turnH), (hx + 90.0, cy + 15.0, turnH),
                  (hx + 123.0, zy + 9.0, turnH), (hx + zFix, zy + 9.0, turnH), (hx + zFix, zy + 9.0, zBase)], [54.0, 54.0, 42.0, 42.0, 42.0])
        xc = plateB["X0"] - hx - 10.0
        self.Add(Stretch("X motor lead", "GantryX", "fixed", Motor, 2.5, (r"Route_carriage", r"Gantry_X_motor"),
                 note="left of the back plate, between the plates over the wheels, up inside the Z chain's arch and back into the "
                 "X chain", ties=["back plate", "front plate", "carriage plate"]),
                 [(xMotor["X0"] - 3.0, xMotor["Y1"] - 36.0, xMotor["H"]), (hx + xc, xMotor["Y1"] - 36.0, xMotor["H"]),
                  (hx + xc, xMotor["Y1"] - 36.0, 512.0), (hx + xc, 414.0, 548.0), (hx + 105.0, 414.0, 548.0),
                  (hx + 105.0, 349.0, 566.0), (hx + 105.0, 349.0, turnH - 18.5), (hx + 105.0, cy - 26.0, turnH - 18.5),
                  (hx - 5.0, cy - 26.0, turnH - 18.5), (hx - 5.0, cy - 26.0, up), (hx + xEnd, cy - 26.0, up)],
                 [30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 54.0, 54.0])

        # ============================================================ on the Z module
        zx = hx + zMov
        # the head lead's place for the head's connectors (2026-12-23, ASSUMED: the adapter of #542 is a draft): X from the head's
        # axis 43 to 73, 38 to 58 behind it, h 521 to 561 at Z0. Right of the adapter, in front of the column's face
        ax = hx - Parts.HeadLeft
        # what the head carries and 18-01 does not show: for the search only
        axis = Parts.Pose["X"] - Parts.HeadLeft
        self.Extras = [dict(Name="Ref_mask_on_ring", Group="RingFloat", Disc=(axis, Parts.HeadAxisY0, MaskOnRing[0]),
                            H=(Parts.RingFaceZ0 - MaskOnRing[1], Parts.RingFaceZ0)),
                       dict(Name="Ref_head_camera_and_light", Group="HeadZ", H=CameraFront[2],
                            Box=(axis + CameraSide[0], axis + CameraSide[1], Parts.HeadAxisY0 - CameraFront[1], Parts.HeadAxisY0 - CameraFront[0]))]
        place = (ax + 43.0, ax + 73.0, Parts.HeadAxisY0 + 38.0, Parts.HeadAxisY0 + 58.0, 521.0, 561.0)
        self.Add(Stretch("Z chain to head", "HeadZ", "fixed", Signal, 4.0, (r"Route_z_clamp", r"Route_head_connectors"),
                 note="down right of the column and forward to the head's connectors", ties=["Z top plate", "Z bottom plate"]),
                 [(zx, zy + 9.0, zClamp), (zx, zy + 9.0, 672.0), ((place[0] + place[1]) / 2, (place[2] + place[3]) / 2, 610.0),
                  ((place[0] + place[1]) / 2, (place[2] + place[3]) / 2, place[5])], 42.0)
        self.Bracket("head_connectors", place, "HeadZ", "place for the head's connectors (camera USB, light, pusher servo, crash switch), "
                     "ASSUMED by the head lead: the adapter of issue #542 is a draft")
        self.Add(Stretch("Z motor lead", "HeadZ", "fixed", Motor, 2.0, (r"Route_z_clamp", r"Head_Z_"),
                 note="ends in an inline connector right of the column; the motor's own lead goes on to its plug",
                 ties=["Z top plate"]), [(zx, zy - 16.0, zClamp), (zx, zy - 16.0, zClamp - 60.0)], 30.0)
        self.Add(Stretch("Z switch lead", "HeadZ", "fixed", Signal, 1.0, (r"Head_Z_", r"Route_z_clamp"),
                 note="to the switch on the column's right face; its height is not measured", ties=["column"]),
                 [(zx - 12.0, zy + 6.0, zClamp - 6.0), (zx - 12.0, zy + 6.0, 640.0), (column["X1"] + 9.0, column["Y"], 590.0), (column["X1"] + 9.0, column["Y"], 520.0)], 25.0)

        # ============================================================ the syringe tower: motors by the front, signals by the left
        bMotor, bSwitch, post = A("Syringe_B_motor"), A("Syringe_B_switch"), A("Syringe_post_2040")
        cMotor, cSwitch = A("Syringe_C_motor"), A("Syringe_C_switch")
        leftIn = midL["X1"]
        mast = (leftIn, leftIn + 20.0, 0.0, 20.0)
        mastTop = 600.0
        self.Bracket("mast", mast + (420.0, mastTop), "", "2020 mast on the left rail's front end for the syringe's loops",
                     (r"Frame_",))
        loopF, loopM = -44.5, cSwitch["X0"]
        cMov = post["H1"] - 255.0
        cFix = cMov - bSpan[1] / 2 + 10.0                    # the loop hangs even at both ends of B
        Lb = 327.0
        # the motor loop hangs 12 and its own error in front of the head's camera at Y 50, the furthest Y left of X 300
        mY = Parts.HeadAxisY0 - 50.0 - CameraFront[1] - 17.2
        sY = mY - 42.0 - 6.5 - 4.0                           # 42 clear between the two loops
        legY = mY + 22.0                                     # the signals climb behind the mast's arm, far from the motor cables
        for key, y, cls, r in (("B loop, motor", mY, Motor, None), ("B loop, signals", sY, Signal, None)):
            self.Loop(key, "", cls, lambda a, b, y=y: (a, y, b), lambda u: (loopF, cFix, -math.pi / 2),
                      lambda u: (loopM, cMov - u, math.pi / 2), True, Lb, "B", bSpan, None,
                      (r"Route_mast", r"Route_b_"), "hangs between the mast and the syringe's post, left of the post")
        self.Bracket("mast_screen", [(leftIn + 20.0, leftIn + 42.0, 18.8, 20.0, 385.0, 580.0), (leftIn, leftIn + 42.0, 18.8, 20.0, 225.0, 385.0)],
                     "", "aluminum strip on the mast and on the left front post, between the motor cables in front of it and the "
                     "syringe's switch lead and signal loop behind it", (r"Route_mast", r"Frame_left"))
        self.Bracket("mast_arm", [(leftIn, leftIn + 20.0, 20.0, mY + 8.0, cFix, cFix + 20.0),
                                  (leftIn + 20.0, loopF + 8.0, sY - 8.0, mY + 8.0, cFix, cFix + 4.0)], "", "2020 arm on the mast with the "
                     "loops' fixed clamps", (r"Route_mast",))
        self.Bracket("b_clamps", [(loopM - 8.0, post["X0"], post["Y0"], post["Y1"], cMov, cMov + 14.0),
                                  (loopM - 8.0, loopM + 8.0, sY - 8.0, mY + 8.0, cMov, cMov + 14.0)], "SyringeB",
                     "bracket on the syringe's post with the loops' moving clamps", (r"Syringe_",))
        self.BLoop = dict(L=Lb, Width=loopM - loopF)
        fh = A("Storage_X1_FarTie")["H1"] + 10.0                 # on standoffs, over the storage tower's two front ties
        self.Add(Stretch("Box to syringe, motors", "", "fixed", Motor, 2.0, (frame, boxOn), through=wallR, note="up beside the right front post, in "
                 "over the box, along the top of the front middle member", ties=["right middle member", "front middle member, top"]),
                 [(rx - 30.0, ry - 15.0, rh), (rise, ry - 15.0, rh), (rise, 50.0, rh + 40.0), (rise, 50.0, fh + 5.0), (rx - 32.0, 50.0, fh + 5.0),
                  (rx - 74.0, -8.0, fh), (15.0, -8.0, fh)],
                 [30.0, 30.0, 34.0, 34.0, 34.0])
        fx, fy = leftIn + 27.0, 14.0
        over2 = mastTop + 8.0
        self.Add(Stretch("Mast, C motor", "", "fixed", Motor, 1.0, (frame, r"Route_mast"), note="up the mast and over into its loop",
                 ties=["mast"]), [(15.0, -8.0, fh), (-5.0, -8.0, fh), (fx, fy, fh), (fx, fy, over2 + 22.0), (loopF, mY, over2 + 22.0), (loopF, mY, cFix)], 30.0)
        self.Add(Stretch("B motor lead", "", "fixed", Motor, 1.0, (frame, r"Syringe_B_motor"), note="down the left front post, along the "
                 "front lower member", ties=["left front post", "front lower member"]),
                 [(15.0, -8.0, fh), (-5.0, -8.0, fh), (fx, fy, fh), (fx, fy, 30.0), (bMotor["X0"] - 3.0, fy + 16.0, 30.0)], 30.0)
        self.Add(Stretch("B loop to C motor", "SyringeB", "fixed", Motor, 1.0, (r"Syringe_", r"Route_b_"), note="up left of the post and "
                 "the plunger drive's column", ties=["syringe post", "plunger drive's column"]),
                 [(loopM, mY, cMov), (loopM, mY, cMov + 30.0), (loopM - 30.0, mY, cMov + 100.0), (loopM - 30.0, mY, cSwitch["H1"] + 60.0),
                  (cMotor["X"], cMotor["Y0"] - 8.0, cMotor["H"])], 40.0)
        # signals: the left trunk behind the back center member, then forward on the left middle member under the parked lid
        tx, xT, xL = leftIn + 9.5, 40.0, 330.0
        self.Add(Stretch("Left trunk", "", "fixed", Signal, 2.0, (frame, boxOn), through=wallB, note="rear chase, tied to the back center member's rear "
                 "face, to the left rear corner", ties=["back center member, rear face"]),
                 [(ux, box["BackFace"] - 25.0, uh), (ux, by, uh), (ux - 60.0, by, bh), (xL, by, bh)], [30.0, 42.0])
        self.Add(Stretch("Left trunk, end", "", "fixed", Signal, 2.0, (frame,), note="on behind the back center member after the lamp cable "
                 "has left", ties=["back center member, rear face"]), [(xL, by, bh), (xT, by, bh)])
        self.Add(Stretch("Left side", "", "fixed", Signal, 2.0, (frame,), note="down to the left middle member and forward on its inner "
                 "face, under the parked lid", ties=["left middle member, inner face"]),
                 [(xT, by, bh), (tx, by, bh), (tx, by, midL["H"]), (tx, legY + 40.0, midL["H"])], [30.0, 30.0])
        railL, postBack = A("Frame_left_rail2040"), A("Frame_post_left_back")
        yx, yy = railL["X0"] - 8.4, postBack["Y0"] + 7.0         # on the left rail's outer face, behind the Y plate's place at Y0
        self.Add(Stretch("Y switch lead", "", "fixed", Signal, 1.0, (frame,), note="down past the corner plate, out between the left rear "
                 "post and the parked lid, up to the left rail's outer face", ties=["back center member, rear face", "left rear post"]),
                 [(xT, by, bh), (xT - 20.0, by, bh), (xT - 55.0, by + 10.0, bh), (-58.0, by + 10.0, bh), (-58.0, by + 10.0, 295.0), (-58.0, postBack["Y0"] - 5.5, 295.0), (yx, postBack["Y0"] - 5.5, 295.0),
                  (yx, yy, 345.0), (yx, yy, railL["H0"] + 8.0)], 25.0)
        gland = next(p for p in self.E.PassThroughs if p["Name"] == "P-VALVE")
        self.Add(Stretch("Argon valve lead", "", "fixed", Signal, 1.0, (frame,), through=(r"Enc_Skin_L",), note="down in the rear chase and "
                 "forward to the gland P-VALVE in the left skin", ties=["back center member, rear face", "left lower member"]),
                 [(xT, by, bh), (xT - 20.0, by, bh), (xT - 50.0, by + 17.0, bh), (-64.0, by + 17.0, bh), (-64.0, by + 17.0, 190.0), (-64.0, gland["Y"], gland["H"] + 4.0),
                  (A("Enc_Skin_L_fixed")["X1"], gland["Y"], gland["H"])], 30.0)
        self.Add(Stretch("Mast, C signals", "", "fixed", Signal, 1.0, (frame, r"Route_mast"), note="up on the left rail's inner face to the "
                 "end of the mast's arm and over into its loop", ties=["left rail, inner face", "end of the mast's arm"]),
                 [(tx, legY + 40.0, midL["H"]), (tx, legY, midL["H"]), (tx, legY, over2 - 18.0),
                  (loopF, sY, over2 - 18.0), (loopF, sY, cFix)], 30.0)
        self.Add(Stretch("B switch lead", "", "fixed", Signal, 1.0, (frame, r"Syringe_B_switch"), note="behind the screen strip to the right of the motor lead, then along the front middle member's "
                 "inner face", ties=["front middle member, inner face"]),
                 [(tx, legY + 40.0, midL["H"]), (tx, 44.0, midL["H"]), (tx + 40.0, 36.0, midL["H"] + 44.0), (tx + 52.0, 4.0, midF["H"]), (bSwitch["X0"] - 28.0, 4.0, midF["H"]),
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
        self.Bracket("lid_post", (f[0] - 5.0, f[0] + 10.0, f[1] - 6.0, f[1] + 6.0, lidTop, lh - 4.0),
                     "Lid", "tie pad on the lid's top plate that holds the loop's moving end", (r"Spin_lid_(plate|standoffs)",))
        ux1, uy1 = math.cos(turn), math.sin(turn)
        self.Add(Stretch("Lamp lead", "", "fixed", Signal, 2.0, (frame, r"Argon "), note="from the trunk behind the back center member, forward and down under it to the loop",
                 ties=["back center member, rear face and underside"]),
                 [(xL, by, bh), (xL - 15.0, by, bh), (xL - 45.0, by, bh - 14.0), (x - 75.0 * ux1, by, bh - 14.0), (x - 40.0 * ux1, y - 40.0 * uy1, lh + 3.0), (x, y, lh)], [30.0, 30.0, 40.0, 40.0])
        self.Add(Stretch("S5 lead", "", "fixed", Signal, 1.0, (frame, r"Argon ", r"Lamp lead"), note="beside the lamp cable, flat under the "
                 "member", ties=["back center member, rear face and underside"]),
                 [(xL, by, bh), (xL - 15.0, by, bh), (xL - 45.0, by + 7.0, bh - 14.0), (x - 75.0 * ux1 + 12.0, by + 7.0, bh - 14.0)], 30.0)
        f0 = f
        self.Add(Stretch("Lamp on the lid", "Lid", "fixed", Signal, 0.5, (r"Spin_lid_", r"Route_lid_", r"Argon hose on"), note="along the arm to the lid's "
                 "edge; the LED drivers' terminals are not measured", ties=["lid top plate"]),
                 [(f0[0], f0[1], lh), (f0[0] + 34.0 * math.cos(f0[2]), f0[1] + 34.0 * math.sin(f0[2]), lh), (f0[0] - 45.0, f0[1] - 38.0, lh)], 30.0)
        skin = A("Enc_Skin_L_fixed")["X1"]
        ar = next(p for p in self.E.PassThroughs if p["Name"] == "P-AR")
        back, hh = min(h0[1] + 66.0, A("Enc_Skin_RL_fixed")["Y0"] - 3.0) if "Enc_Skin_RL_fixed" in self.Items else h0[1] + 66.0, lh - 6.0                    # room for the hose's U turn in the rear chase
        self.Add(Stretch("Argon hose, left side", "", "fixed", Hose, 1.0, (frame,), through=(r"Enc_Skin_L",), note="from the bulkhead "
                 "P-AR in the left skin over the left lower member, up in the rear chase, a U turn under the back center member",
                 ties=["left lower member", "back lower member", "back center member, rear face and underside"]),
                 [(skin, ar["Y"], ar["H"]), (-55.0, ar["Y"], ar["H"]), (-55.0, back, ar["H"] + 70.0), (-55.0, back, hh),
                  (h0[0] - 36.0 * ux1, back, hh), (h0[0] - 36.0 * ux1, h0[1] - 36.0 * uy1, lh - 3.6), (h0[0], h0[1], lh)], [32.0, 32.0, 32.0, 32.0, 32.0])
        fit = A("Spin_lid_diffuser_FittingPC4M10")
        self.Add(Stretch("Argon hose on the lid", "Lid", "fixed", Hose, 0.5, (r"Spin_lid_", r"Route_lid_"), note="over the lid to the "
                 "center hole and down into the diffuser's fitting", ties=["lid top plate"]),
                 [(g0[0], g0[1], lh), (g0[0] + 10.0 * math.cos(f0[2]), g0[1] + 10.0 * math.sin(f0[2]), lh),
                  (fit["X"], fit["Y"], lh + 26.0), (fit["X"], fit["Y"], fit["H1"] + 0.6)], 32.0)

        # ============================================================ the spin coater module
        module = A("Spin_module")
        lx, lbh = ent["LB"][0], ent["LB"][1]
        k = 1.0 / math.sqrt(2.0)
        gate = (module["X"] - 100.0 * k - 4.0, module["Y"] + 100.0 * k + 4.0)
        low1, low2 = rearLow["Y1"] + 4.0, rearLow["Y"]
        self.Add(Stretch("ODrive feed", "", "fixed", Motor, 1.0, (frame, boxOn, r"Spin_base"), through=wallL + (r"Spin_module$",), note="on the back lower "
                 "member's rear face, then forward on the bench", ties=["back lower member, rear face", "module bar"]),
                 [(lx + 17.0, box["BackFace"] - 25.0, lbh), (lx + 17.0, low1 + 24.0, lbh), (lx - 45.0, low1, 14.0), (gate[0] + 110.0, low1, 14.0), (gate[0] + 60.0, low1, 33.0),
                  (gate[0] + 6.0, low1 - 50.0, 33.0), (gate[0], gate[1] + 40.0, 26.0), (gate[0], gate[1], 50.0)],
                 [24.0, 40.0, 40.0, 40.0, 24.0, 24.0])
        self.Add(Stretch("J11 serial link", "", "fixed", Signal, 1.0, (frame, boxOn, r"Spin_base"), through=wallL + (r"Spin_module$",), note="on the back lower "
                 "member's top face, the aluminum between it and the feed", ties=["back lower member, top face", "module bar"]),
                 [(lx + 7.0, box["BackFace"] - 25.0, lbh), (lx + 7.0, low2 + 4.0, lbh - 6.0), (lx - 65.0, low2, rearLow["H1"] + 4.0),
                  (gate[0] - 6.0, low2, rearLow["H1"] + 4.0), (gate[0] - 32.0, gate[1] + 40.0, 24.0),
                  (gate[0] - 12.0, gate[1] + 2.0, 50.0)], [26.0, 26.0, 26.0, 26.0])

        # connector place for the storage tower: a mark on the box's left wall, no route (issue #585)
        for name in ("UL", "ULM"):
            y, h = ent[name]
            h = 106.0 if name == "UL" else h                 # under the cartridge stack beside the box, which hangs over the entry
            self.Bracket("storage_connector_" + name, (box["LeftFace"] - 28.5, box["LeftFace"] - 9.0, y - 12.0, y + 12.0, h - 12.0, h + 12.0), "",
                         "place of the storage tower's connector at box entry " + name, (r"Box_",))
        self.DefineRuns()

    # ---- runs
    def DefineRuns(self):
        gx, m12 = "GX16-5 inline pair at the box pigtail", "GX12 inline pair at the box pigtail"
        toHead = ["X chain", "X to Z, signals", "Z chain", "Z chain to head"]
        sig = ["Box to Y loop, signals", "Y loop, signals", "Beam lane, signals"]
        mot = ["Box to Y loop, motors", "Y loop, motors", "Beam lane, motors"]
        trunk = ["Left trunk", "Left trunk, end", "Left side"]
        SP = "round 13 mm plug at the head's connector place"
        R = self.Runs.append

        def Run(name, cable, src, dst, path, box="", end="", open_=(), cls=None, limit=""):
            R(dict(Limit=limit, Name=name, Cable=cable, From=src, To=dst, Path=path, Box=box, End=end, Open=list(open_), Class=cls))

        Run("X motor", "FLEX5", "box UR", "X motor on the carriage", mot + ["X chain", "X motor lead"], gx, "motor plug",
            ["which way the motor's plug faces (photo)"])
        Run("Y1 motor (right)", "FLEX5", "box UR", "right Y motor", mot[:2] + ["Y1 motor lead"], gx, "motor plug")
        Run("Y2 motor (left), moving part", "FLEX5", "box UR", "inline connector on the Y arm", mot[:2], gx, "GX16-5 inline pair")
        Run("Y2 motor (left), beam part", "SLOT4", "inline connector on the Y arm", "left Y motor", ["Y2 motor lead"],
            "GX16-5 inline pair, shield on pin 5", "motor plug, shield cut back", [],
            limit="24 AWG: at most 2 A peak (ASSUMED), so its driver at 1.5 A before the motor gets power")
        Run("Z motor", "FLEX5", "box UR", "Z motor's lead, right of the column",
            mot + ["X chain", "X to Z, motors", "Z chain", "Z motor lead"], gx, "inline connector",
            ["which way the Z motor's plug faces (photo): the lead passes a gap of 11 beside the motor"])
        Run("Ground trunk", "PE12F", "box UR, bar GB3", "gantry's ground bar", ["Ground trunk"], "ring lug at the ground bar: taken off "
            "there for the lift-out", "ring lug, bolted")
        Run("Ground wire, gantry", "PE12", "gantry's ground bar", "carriage and Z module", ["Ground bar to Y loop"] + mot[1:]
            + ["X chain", "X to Z, motors", "Z chain"], "ring lug, bolted", "ring lug on the Z top plate", ["ring lugs on the beam, the carriage and the Z module: spots to scrape bare"])
        Run("Ground wire, frame", "PE12F", "gantry's ground bar", "right middle member", ["Ground bar to frame"], "ring lug, bolted",
            "ring lug on bare metal")
        Run("X limit switch", "SENS4", "box UB", "switch at the beam's left end", sig[:2] + ["X switch lead"], m12, "switch plug",
            ["the switch's place along the beam (photo, +-4)"])
        Run("Y limit switch", "SENS4", "box UB", "left rail, outer face at the rear", ["Left trunk", "Left trunk, end", "Y switch lead"], m12,
            "switch plug", ["the switch's place on the rail (photo, +-4)"])
        Run("Z limit switch", "PAIR1", "box UB", "switch on the column's right face",
            sig + ["X chain", "X to Z, signals", "Z chain", "Z switch lead"], m12, "switch plug",
            ["the switch's size on the column (photo of issue #583): its board's top is at about h 517 at Z0, and h 480 to 520 is kept free for 20 to the right"])
        for name, cable in (("Gripper servo", "FLEX5"), ("Head light", "SENS4"), ("Crash switch", "PAIR1")):
            Run(name, cable, "box UB", "head connector place", sig + toHead, m12, SP,
                ["the head's adapter (issue #542) is not designed, so its connector place is ASSUMED"])
        Run("Camera USB, moving part", "USB", "right rail's front end", "camera on the head", sig[1:] + toHead,
            "USB A pair at the Y loop's fixed clamp", "USB plug",
            ["the fixed part to the Pi: the operator panel has no place on the machine yet"])
        Run("B motor (syringe height)", "FLEX5", "box UR", "B motor", ["Box to syringe, motors", "B motor lead"], gx, "motor plug")
        Run("C motor (plunger)", "FLEX5", "box UR", "C motor",
            ["Box to syringe, motors", "Mast, C motor", "B loop, motor", "B loop to C motor"], gx, "motor plug")
        Run("B limit switch", "SENS4", "box UB", "switch left of the B column", trunk + ["B switch lead"], m12, "switch plug")
        for name, cable, op in (("C_MIN switch", "SENS4", []), ("C_MAX switch", "SENS4", ["the switch is not fitted; drawn to C_MIN's place"]),
                                ("Tip cap servo", "FLEX5", ["the box has no terminal for it yet", "its lead's length down to the cap; "
                                                            "drawn to C_MIN's place"])):
            Run(name, cable, "box UB", "plunger drive", trunk + ["Mast, C signals", "B loop, signals", "B loop to C switches"], m12,
                "plug", op)
        Run("Lamp supply", "FLEX5", "box UB", "lid", ["Left trunk", "Lamp lead", "Lid loop, lamp", "Lamp on the lid"], m12, "terminals on the lid",
            ["the place of lid switch S4, which this cable passes first: drawn at the lid loop's fixed end", "where the LED "
             "drivers' terminals are on the lid", "what carries the loop between the lid's plate and the member: its sag is not checked"])
        Run("Lid servo", "FLEX5", "box UB", "back center member at the pivot", ["Left trunk", "Left trunk, end"], m12, "servo plug",
            ["the lid's servo has no place yet (issue #540): cut length to the left rear corner, longer than to the pivot"])
        Run("Lid switch S5", "SENS4", "box UB", "beside S4, at the lid loop's fixed end", ["Left trunk", "S5 lead"], m12, "switch plug",
            ["the two lid switches (S4 in the lamp's 24 V, S5 to pin 39) are not fitted and have no place"])
        Run("Argon valve", "FLEX5", "box UB", "gland P-VALVE in the left skin", ["Left trunk", "Left trunk, end", "Argon valve lead"], m12,
            "valve plug", ["the valve's place outside the left skin: add the length from the gland to it", "the coil's current (its fuse is 2 A)"])
        Run("ODrive feed, 24 V", "FEED14", "box LB", "spin coater module, left rear", ["ODrive feed"], "inline pair, open type", "module plug",
            ["the module's cable entry (photo): left rear is ASSUMED"])
        Run("ODrive serial link, J11", "PAIR2", "box LB", "spin coater module, left rear", ["J11 serial link"], m12, "module plug",
            ["the module's cable entry (photo): left rear is ASSUMED"])
        Run("Argon hose", "PTFE", "bulkhead P-AR in the left skin", "diffuser fitting on the lid",
            ["Argon hose, left side", "Lid loop, hose", "Argon hose on the lid"], "push-in bulkhead", "PC4-M10 push-in fitting",
            ["the valve's place outside the left skin and its thread (issue #251)"])
        # motor and signal cables less than 42 apart need a bonded aluminum part between them (control box lead)
        self.Screens = {("Beam lane, motors", "Beam lane, signals"): "the lane shelf", ("Beam lane, motors", "X switch lead"): "the beam's top wall",
                        ("Y2 motor lead", "X switch lead"): "the beam itself, where each is in its own slot",
                        ("Y2 motor lead", "Beam lane, signals"): "the beam's slot up to X 840; nothing beyond it, both are shielded",
                        ("X to Z, motors", "X to Z, signals"): "the carriage's two screens",
                        ("X motor lead", "X to Z, signals"): "the carriage's first screen",
                        ("ODrive feed", "J11 serial link"): "the back lower member; nothing at the box and over the last 100 at the module",
                        ("Mast, C motor", "B loop, signals"): "the mast's screen strip",
                        ("B motor lead", "B switch lead"): "the mast's screen strip down to h 225"}
        # room that must stay free: (name, box, why). Box places are the box's own, from its faces
        right, left, back = (self.At(n) for n in ("Box_Lower side, right", "Box_Upper side, left", "Box_Upper back"))
        x0, y0, h0b = right["X1"], back["Y0"] - 457.0, right["H0"]
        self.Free = [("outlet fan", (x0, x0 + 40.0, y0 + 190.0, y0 + 270.0, h0b + 165.0, h0b + 245.0), "its air leaves here"),
                     ("supply fans", (x0, x0 + 40.0, y0 + 44.0, y0 + 165.0, h0b + 23.0, h0b + 83.0), "their air leaves here"),
                     ("box lift-out", (left["X0"], x0 - 1.0, y0 - 500.0, y0 - 6.0, h0b, h0b + 307.6),
                      "the box rises 25 and slides out to the front")]
        # cables that leave the box and have no route: (name, cable, entry, why)
        self.NotRouted = [("Status tower", "5 cores, 22 AWG", "UB", "its place on the machine is OPEN"),
                          ("Sensor hub's 5 cables", "not chosen", "LB", "issue #336"),
                          ("SDP810 tubes, 2", "tube", "LB", "issue #333"),
                          ("Storage tower's cables", "docs/storage/INTERFACE.md", "UL and ULM", "one connector place each, no route"),
                          ("Operator panel's cables", "docs/wiring/interface.md", "LF and UF", "the panel has no place on the machine")]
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
        self.Joints()
        self.Holes = {}
        for key, name in self.Entry.items():
            axis, plane, a, h = self.EntryAt[name]
            k = "XY".index(axis)
            P = self.Stretches[key].Shape(0.0)
            i = next((i for i in range(len(P) - 1) if (P[i][k] - plane) * (P[i + 1][k] - plane) <= 0), None)
            if i is None:
                self.Stretches[key].Bad.append("does not cross the wall at entry %s" % name)
                continue
            f = (plane - P[i][k]) / ((P[i + 1][k] - P[i][k]) or 1.0)
            q = P[i] + f * (P[i + 1] - P[i])
            off = math.hypot(q[1 - k] - a, q[2] - h) + self.Stretches[key].R
            if off > 25.0:
                self.Stretches[key].Bad.append("reaches %.1f from the middle of entry %s, whose hole has 25" % (off, name))
        for run in self.Runs:                                  # fill of the box's 50 mm holes, cable areas over the hole's
            if run["From"].startswith("box "):
                self.Holes[run["From"][4:6]] = self.Holes.get(run["From"][4:6], 0.0) + (run["OD"] / 50.0) ** 2
        for name, fill in self.Holes.items():
            if fill > 0.4:
                raise RuntimeError("entry %s is %.0f %% full" % (name, 100 * fill))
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

    def ShapeAt(self, key):
        """The curves of a stretch in the drawn pose."""
        s = self.Stretches[key]
        q = s.Shape(Parts.Pose.get(s.Axis, 0.0) if s.Axis else 0.0)
        return q if isinstance(q, list) else [q]

    def Meet(self, a, b):
        """Which ends of two stretches meet in the drawn pose: (end of a, end of b, distance, angle of the kink); 0 or -1."""
        best = None
        for p in self.ShapeAt(a):
            for q in self.ShapeAt(b):
                for i in (0, -1):
                    for j in (0, -1):
                        d = float(np.linalg.norm(p[i] - q[j]))
                        if best is None or d < best[2] - 1e-9:
                            out = p[0] - p[1] if i == 0 else p[-1] - p[-2]
                            on = q[1] - q[0] if j == 0 else q[-2] - q[-1]
                            c = float(out @ on / np.linalg.norm(out) / np.linalg.norm(on))
                            best = (i, j, d, math.degrees(math.acos(max(-1.0, min(1.0, c)))))
        return best

    def Joints(self):
        """Every cable must leave a stretch in the direction the next one starts; a chain spreads its cables over its width."""
        seen = set()
        for run in self.Runs:
            for a, b in zip(run["Path"], run["Path"][1:]):
                if (a, b) in seen:
                    continue
                seen.add((a, b))
                _, _, d, kink = self.Meet(a, b)
                wide = max([x.Half[1] - 5.0 for x in (self.Stretches[a], self.Stretches[b]) if x.Kind == "chain"] or [16.0])
                if d > wide:
                    self.Stretches[b].Bad.append("starts %.1f from the end of %s" % (d, a))
                if kink > 6.0:
                    self.Stretches[b].Bad.append("a kink of %.0f deg where it leaves %s" % (kink, a))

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
LidLoop = dict(Fixed=(185.0, 464.0, 195.0), Moving=(100.0, 10.0), L=248.0, Turns=360.0)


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
    tools/build_machine_assembly.py; st: the state whose parts are already built. Their kind is "route": drawn, but not among the
    parts 18-01 checks, since tools/check_machine_routes.py checks them."""
    M["Extra"].update(Notes)
    items, E = list(M["Items"]), M["E"]
    for it in items:                                        # the routes replace the first X chain's stand-in
        if it.Group == "GantryXChain" or it.Name == "Gantry_X_chain_bracket":
            it.Kind, it.Show = "volume", False
    pose = pose or dict(Parts.Pose, T=0.0)
    r = Routes(items, E)
    for s in r.Stretches.values():
        it = put("Route_" + s.Key, "Frame", r.Solid(s, pose.get(s.Axis, 0.0) if s.Axis else 0.0), "route", "ASSUMED",
                 ["Routes.Path"], s.Group, 0, s.Note)
        it.Route = s.Class
    for b in r.Brackets:
        it = put(b["Name"], "Frame", r.BracketShape(b), "route", "ASSUMED", ["Routes.Bracket"], b["Group"], 0, b["Note"])
        it.Route = "bracket"
    return r
