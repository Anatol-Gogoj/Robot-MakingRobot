# Checks the cable and hose routes of the planned machine (issue #585, tools/machine_routes.py) over all allowed poses of
# X, Y, Z, B, C and the lid (AllowedPoses below), and writes their table, their report and their CAD reference.
#
# For every route part and every part of the planned model (18-01) it looks for the smallest gap over all allowed poses. That is
# a search with a bound, not a list of sampled poses: a box of poses is split until its lower bound is over the smallest gap
# found. The bound comes from two facts: a part cannot come closer than its bounding box, swept over the pose box, allows; and
# from the exact distance at the box's middle the gap can fall by no more than the parts can move inside the box. The result is
# the gap and the pose where it happens. The true gap may be lower by 0.5, or by half of what the gap has to spare over its
# need, whichever is more: never below the need. A gap that is close to its need is searched on until it is proven to 0.05. Cases
# with known answers, and cases that must fail, run first; the checks stop when one of them is wrong.
#
# Parts that are tied together may touch. A route may sink 1.5 into a frame part it is tied to (soft tie, round drawing), and is
# free of its own bracket only in the last 40 at each end, where the clamp is. Chains and brackets may touch their carrier but
# share no volume with it. Stretches that meet are checked against each other from 70 after the place where they meet.
#
# Run (headless, about a minute per share):
#   "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/check_machine_routes.py
# Environment:
#   RMR_SHARE   "1/3": this process takes the first of three shares of the pairs and writes them to RMR_ROUTES_TMP;
#               the last share to finish also writes the outputs
#   RMR_ROUTES_TMP   folder for the shares; without RMR_SHARE, every share found there is read instead of computed
#   RMR_ROUTES_OUT   folder for the outputs instead of CAD/18_machine_assembly
#   RMR_SCENE        folder for the meshes of model and routes, for tools/render_meshes.py shots
#   RMR_ASSEMBLY_IN  newer input files, as for 18-01
#
# Outputs, in CAD/18_machine_assembly/: 18-02_Cable_routes_v01_checks.txt, _table.csv and _ref.step (routes and brackets);
# without RMR_ROUTES_OUT also the table in docs/wiring/ROUTES.md.

import csv
import glob
import heapq
import itertools
import json
import math
import os
import re
import sys
import time
import traceback

import numpy as np

import FreeCAD
import Import
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
Stem = "18-02_Cable_routes_v01"
Version = "v20261224-A"
OutDir = os.environ.get("RMR_ROUTES_OUT", os.path.join(Root, "CAD", "18_machine_assembly"))
TmpDir = os.environ.get("RMR_ROUTES_TMP", "")
Share = os.environ.get("RMR_SHARE", "")
SceneDir = os.environ.pop("RMR_SCENE", "")
os.environ["RMR_STATES"], os.environ["RMR_CHECKS"] = "planned", "0"
if Here not in sys.path:
    sys.path.insert(0, Here)

Cap = 20.0                      # gaps over this are not looked for
Tol, Spare = 0.5, 0.5           # the search stops within Tol of the smallest gap, or within half of what the gap has to spare
Proof = 0.05                    # a gap that passes is proven to this
AtClamp, AtJoint = 40.0, 70.0   # length of a route left out at its clamps, and after a place where two stretches meet
MaxEvals = 6000
Letters = dict(GantryX="X", GantryY="Y", HeadZ="Z", SyringeB="B", PlungerC="C", Lid="T", Deck="deck", Fork="fork", RingFloat="ring float")
AxisGroup = {v: k for k, v in Letters.items()}

HeadUp = 10.0                   # Z down to here counts as "head up"
Around = 5.0                    # the head comes down at a working place, and this far around it


def AllowedPoses(st, Parts):
    """The poses the machine may take, as boxes; an axis left out has its whole travel. They hold every X, Y and B that
    the firmware's syringe guard allows with the syringe at its new place (issues #568 and #583), up to Y 110 with the syringe down.
    Y is the carriage's, and its limits are Gripper-B's (issue #542). The rest is the way the machine works: the lid swings and
    the gantry travels with the head up, and the head comes down only at a working place, over the chuck with the lid parked.
    A new working place has to be added here (or to machine_parts.TowerHeadPlaces) and the check run again."""
    up, syr, lid = (0.0, HeadUp), (0.0, 20.0), (Parts.LidSwingDeg, Parts.LidSwingDeg)
    hangs = dict(HeadZ=up, RingFloat=(0.0, 0.0))        # with the head up nothing pushes the magnet ring up in its float
    out = [dict(Name="head up, syringe up, X 300 and more", GantryX=(300.0, 770.0), GantryY=(0.0, Parts.HeadYMax), SyringeB=syr, **hangs),
           dict(Name="head up, syringe up, X below 300", GantryX=(None, 300.0), GantryY=(0.0, 50.0), SyringeB=syr, **hangs),
           dict(Name="syringe down, head up, lid parked", GantryX=(300.0, 770.0), GantryY=(0.0, 110.0), SyringeB=(20.0, 295.0),
                Lid=lid, **hangs)]
    chuck = [i for i in st.Items if i.Name == "Spin_chuck_220"][0].Shape.BoundBox
    cx, cy = chuck.Center.x, chuck.Center.y

    def Carriage(x, y):
        return x + Parts.HeadLeft, Parts.HeadAxisY0 - y
    (x0, y0), (x1, y1) = Carriage(cx, cy), Carriage(cx + 50.1, cy + 42.2)       # the two presses of machine_checks.py
    out.append(dict(Name="head down over the chuck, from the center to the right-rear press", GantryX=(x0 - Around, x1 + Around),
                    GantryY=(max(0.0, y1 - Around), y0 + Around), SyringeB=syr, Lid=lid))
    for name, x, y, h, _ in st.HeadPlaces:
        gx, gy = Carriage(x, y)
        out.append(dict(Name="head down, " + name, GantryX=(gx - Around, gx + Around), GantryY=(max(0.0, gy - Around), min(Parts.HeadYMax, gy + Around)),
                        HeadZ=(0.0, Parts.RingFaceZ0 - h), SyringeB=syr))
    return out


# ------------------------------------------------------------------------------------------ bodies
def PolyBox(P, lo, hi):
    """The distance from a path to a box square to the axes. Along a segment the distance to a box is convex, so a narrowing
    search over all segments at once finds it, here to better than 0.001."""
    a, d = P[:-1], P[1:] - P[:-1]
    f = lambda t: np.linalg.norm(np.maximum(0.0, np.maximum(lo - (a + t[:, None] * d), a + t[:, None] * d - hi)), axis=1)
    x, y = np.zeros(len(a)), np.ones(len(a))
    for _ in range(int(np.ceil(np.log(max(2.0, np.abs(d).max() * 2000.0)) / np.log(1.5)))):
        p, q = x + (y - x) / 3.0, y - (y - x) / 3.0
        left = f(p) <= f(q)
        x, y = np.where(left, x, p), np.where(left, q, y)
    return float(min(f((x + y) / 2.0).min(), f(np.zeros(len(a))).min(), f(np.ones(len(a))).min()))


def PolyPoly(P, Q):
    """The distance between two paths: every segment of one against every segment of the other, in closed form."""
    p, d1 = P[:-1, None], (P[1:] - P[:-1])[:, None]
    q, d2 = Q[None, :-1], (Q[1:] - Q[:-1])[None]
    r = p - q
    a, e, f = (d1 * d1).sum(2), (d2 * d2).sum(2), (d2 * r).sum(2)
    b, c = (d1 * d2).sum(2), (d1 * r).sum(2)
    a, e = np.maximum(a, 1e-12), np.maximum(e, 1e-12)
    den = a * e - b * b
    s = np.where(den > 1e-9 * a * e, np.clip((b * f - c * e) / np.maximum(den, 1e-12), 0.0, 1.0), 0.0)
    t = (b * s + f) / e
    s = np.where(t < 0.0, np.clip(-c / a, 0.0, 1.0), np.where(t > 1.0, np.clip((b - c) / a, 0.0, 1.0), s))
    t = np.clip((b * s + f) / e, 0.0, 1.0)
    return float(np.linalg.norm(r + s[..., None] * d1 - t[..., None] * d2, axis=2).min())


class Piece:
    """One piece of a body: a path (P: its points), a box square to the axes (Lo, Hi), or any other solid. Gaps of the first two
    kinds are worked out here, much faster than FreeCAD does it; everything else goes to FreeCAD."""

    def __init__(self, shape=None, P=None):
        self.P, self.Solid, self.Lo = P, shape, None
        if P is not None:
            self.Bounds = np.r_[P.min(0), P.max(0)]
            return
        b = shape.BoundBox
        self.Bounds = np.array([b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax])
        size = self.Bounds[3:] - self.Bounds[:3]
        if len(shape.Solids) == 1 and len(shape.Faces) == 6 and abs(shape.Volume - size.prod()) < 1e-6 * size.prod():
            self.Lo, self.Hi = self.Bounds[:3], self.Bounds[3:]

    @property
    def Shape(self):
        if self.Solid is None:
            self.Solid = Part.makePolygon([V(*map(float, q)) for q in self.P])
        return self.Solid

    def Moved(self, shift):
        """[path], [box] or [solid], moved."""
        if self.P is not None:
            return Piece(P=self.P + shift)
        s = self.Solid.copy()
        s.translate(V(*map(float, shift)))
        return Piece(s)

    def Turned(self, pivot, k):
        if self.P is not None:
            a = math.radians(-k)
            q, d = self.P.copy(), self.P[:, :2] - np.array(pivot[:2])
            q[:, 0] = pivot[0] + math.cos(a) * d[:, 0] - math.sin(a) * d[:, 1]
            q[:, 1] = pivot[1] + math.sin(a) * d[:, 0] + math.cos(a) * d[:, 1]
            return Piece(P=q)
        s = self.Solid.copy()
        s.rotate(V(pivot[0], pivot[1], 0), V(0, 0, 1), -k)
        return Piece(s)

    def Gap(self, o):
        if self.P is not None and o.P is not None:
            return PolyPoly(self.P, o.P)
        if self.P is not None and o.Lo is not None:
            return PolyBox(self.P, o.Lo, o.Hi)
        if o.P is not None and self.Lo is not None:
            return PolyBox(o.P, self.Lo, self.Hi)
        if self.Lo is not None and o.Lo is not None:
            return float(np.linalg.norm(np.maximum(0.0, np.maximum(self.Lo - o.Hi, o.Lo - self.Hi))))
        return self.Shape.distToShape(o.Shape)[0]


class Body:
    """Something with a shape and a motion group. Chunks(u, t) gives [(bounding box as two corners, shape, inflate)] at the
    drawn pose of its carrier, at shape value u and lid angle t."""

    def __init__(self, name, group, pieces, need=0.0, on=(), route=None, inflate=0.0, axis=None, span=None, rate=0.0, make=None,
                 us=None, pivot=None, soft=()):
        self.Name, self.Group, self.Pieces, self.Need, self.On = name, group, pieces, need, on
        self.Route, self.Inflate, self.Axis, self.Span, self.Rate = route, inflate, axis, span, rate
        self.Make, self.Us, self.Pivot, self.Soft = make, us, pivot, soft
        self.Cache, self.Turned = {}, {}
        self.Reach, self.Fine = None, 1e9
        # a loop or a chain changes shape only in its own plane: no change along an axis on which all its points agree at all times
        self.InPlane = np.ones(3)
        if make is not None:
            ends = us if us else [span[0] + (span[1] - span[0]) * k / 8.0 for k in range(9)] if span else []
            box = [np.array([q.Bounds for q in (p if isinstance(p, Piece) else Piece(p) for p in make(u))]) for u in ends]
            for k in range(3):
                lo, hi = [b[:, k].min() for b in box], [b[:, k + 3].max() for b in box]
                if box and max(lo) - min(lo) < 1e-6 and max(hi) - min(hi) < 1e-6 and all(
                        np.ptp(b[:, k]) < 1e-6 and np.ptp(b[:, k + 3]) < 1e-6 for b in box):
                    self.InPlane[k] = 0.0

    def Grid(self, u):
        """The axis value whose shape stands for u: the nearest of the loop's table, or u to 0.1 for a chain. The error this
        makes is in the body's Inflate (GridError)."""
        return min(self.Us, key=lambda v: abs(v - u)) if self.Us else round(u, 1)

    def At(self, u):
        return self.Prep(None if self.Make is None else self.Grid(u))

    def Spread(self, mid, half):
        """How far any point of the shape used can move between the middle of a cell and anywhere in it."""
        q = self.Grid(mid)
        return self.Rate * max(abs(self.Grid(mid - half) - q), abs(self.Grid(mid + half) - q))

    def Prep(self, k):
        if k not in self.Cache:
            pieces = [q if isinstance(q, Piece) else Piece(q) for q in (self.Pieces if self.Make is None else self.Make(k))]
            box = np.array([q.Bounds for q in pieces])
            box[:, :3] -= self.Inflate
            box[:, 3:] += self.Inflate
            if len(self.Cache) > 400:
                self.Cache.clear()
            self.Cache[k] = (box, pieces)
        return self.Cache[k]

    def Rotated(self, t):
        """The body turned with the lid by t degrees about the pivot (minus: toward -X)."""
        k = round(t, 3)
        if k not in self.Turned:
            _, pieces = self.At(0.0)
            out = [q.Turned(self.Pivot, k) for q in pieces]
            box = np.array([q.Bounds for q in out])
            box[:, :3] -= self.Inflate
            box[:, 3:] += self.Inflate
            self.Turned[k] = (box, out)
        return self.Turned[k]

    def Refine(self, over):
        """Cut large solids that do not fill their box into parts with tighter boxes; together they are the same solid. The search
        asks for it at once for parts over 300 (the tent's film is one solid), and for all over 60 when a pair takes long."""
        if self.Make is not None or self.Fine <= over:
            return
        self.Fine, out = over, []
        for q in (q if isinstance(q, Piece) else Piece(q) for q in self.Pieces):
            size = q.Bounds[3:] - q.Bounds[:3]
            if q.P is not None or q.Lo is not None or size.max() < over:
                out.append(q)
                continue
            parts, n = [], [int(min(6, max(1, round(v / 25.0)))) for v in size]
            for i, j, k in np.ndindex(*n):
                step = size / n
                at = q.Bounds[:3] + step * (i, j, k)
                part = q.Solid.common(Part.makeBox(*map(float, step), V(*map(float, at))))
                parts += [Piece(s) for s in part.Solids]
            whole = sum(p.Solid.Volume for p in parts)
            out += parts if abs(whole - q.Solid.Volume) < 1.0 else [q]       # mm3
        self.Pieces = out
        self.Cache, self.Turned = {}, {}

    def FarFromPivot(self):
        if self.Reach is None:
            box, _ = self.At(0.0)
            dx = np.maximum(np.abs(box[:, 0] - self.Pivot[0]), np.abs(box[:, 3] - self.Pivot[0]))
            dy = np.maximum(np.abs(box[:, 1] - self.Pivot[1]), np.abs(box[:, 4] - self.Pivot[1]))
            self.Reach = float(np.hypot(dx, dy).max())
        return self.Reach


def Wire(P):
    pts = [P[0]]
    for q in P[1:]:
        if np.linalg.norm(q - pts[-1]) > 0.05:
            pts.append(q)
    return Piece(P=np.array(pts, float))


def Pieces(P, chunk=45.0):
    """A path cut into wires of about chunk length, so that each has a tight bounding box."""
    out, cur, run = [], [P[0]], 0.0
    for a, b in zip(P, P[1:]):
        d = float(np.linalg.norm(b - a))
        turn = len(cur) > 1 and np.linalg.norm(np.cross(b - a, cur[-1] - cur[-2])) > 1e-3 * d
        if run + d > chunk and run > 0 and turn or run + d > 4 * chunk and run > 0:
            out.append(Wire(cur))
            cur, run = [a], 0.0
        cur.append(b)
        run += d
    out.append(Wire(cur))
    return out


# ------------------------------------------------------------------------------------------ motion
class Motion:
    def __init__(self, motions, pose):
        self.Rows, self.Chains = motions, {}
        self.Drawn = {g: r.get("drawn", 0.0) or 0.0 for g, r in motions.items()}

    def Chain(self, group):
        """{motion group: axis} of every linear motion that carries this group, and whether the lid carries it."""
        if group in self.Chains:
            return self.Chains[group]
        out, lid, g = {}, False, group
        while g:
            row = self.Rows.get(g)
            if row is None:
                break
            if row["kind"] == "linear":
                out[g] = np.array(row["axis"], float)
            elif g == "Lid":
                lid = True
            g = row.get("parent", "")
        self.Chains[group] = (out, lid)
        return self.Chains[group]

    def Range(self, g):
        return tuple(self.Rows[g]["range"])


class Search:
    """The smallest gap between two bodies over the allowed poses."""

    def __init__(self, motion, regions):
        self.M, self.Regions = motion, regions
        self.Evals = 0

    def Vars(self, a, b):
        ca, la = self.M.Chain(a.Group)
        cb, lb = self.M.Chain(b.Group)
        coef = {}
        for g in set(ca) | set(cb):
            d = ca.get(g, np.zeros(3)) - cb.get(g, np.zeros(3))
            if np.abs(d).max() > 1e-9:
                coef[g] = d
        shape = {}
        for body in (a, b):
            if body.Axis:
                shape.setdefault(AxisGroup[body.Axis], []).append(body)
        return coef, shape, la != lb, la

    def Cells(self, names):
        """The allowed regions cut down to the variables that matter, doubles left out."""
        out = []
        for r in self.Regions:
            cell = {}
            for g in names:
                lo, hi = self.M.Range(g)
                a, b = r.get(g, (None, None))
                cell[g] = (lo if a is None else max(lo, a), hi if b is None else min(hi, b))
                if cell[g][0] > cell[g][1]:
                    raise RuntimeError("the allowed region %s has no %s" % (r["Name"], g))
            if cell not in out:
                out.append(cell)
        return [c for c in out if not any(o is not c and all(o[g][0] <= c[g][0] and o[g][1] >= c[g][1] for g in names) for o in out)]

    def Run(self, a, b, cap=Cap, need=None):
        """(gap, pose, evaluations, closed): gap is None when it is over cap everywhere. The gap may be negative: how far the
        round of a route sinks into the other part. With need, a gap that passes is proven to Proof."""
        coef, shape, turns, lidIsA = self.Vars(a, b)
        names = sorted(set(coef) | set(shape) | ({"Lid"} if turns else set()))
        best, where, n, tick = cap, None, 0, 0
        heap = []
        inf = a.Inflate + b.Inflate

        def Done(low):
            if low < best - (Tol if need is None else max(Tol, Spare * (best - need))):
                return False
            return need is None or best < need or low >= need - Proof

        def Bound(cell):
            mid = {g: (v[0] + v[1]) / 2 for g, v in cell.items()}
            half = {g: (v[1] - v[0]) / 2 for g, v in cell.items()}
            grow, turnGrow, bend = 0.0, 0.0, np.zeros(3)
            ga = a.At(mid.get(AxisGroup.get(a.Axis), 0.0)) if a.Axis else a.At(0.0)
            gb = b.At(mid.get(AxisGroup.get(b.Axis), 0.0)) if b.Axis else b.At(0.0)
            for body in (a, b):
                if body.Axis:
                    g = AxisGroup[body.Axis]
                    s = body.Spread(mid[g], half[g])
                    grow += s
                    bend += s * (np.ones(3) if turns else body.InPlane)
            if turns:
                lid = a if lidIsA else b
                turnGrow = lid.FarFromPivot() * math.radians(half["Lid"])
                if lidIsA:
                    ga = a.Rotated(mid["Lid"])
                else:
                    gb = b.Rotated(mid["Lid"])
            shift, spread = np.zeros(3), np.zeros(3)
            for g, c in coef.items():
                shift += c * (mid[g] - self.M.Drawn[g])
                spread += np.abs(c) * half[g]
            A, B = ga[0], gb[0]
            e = spread + bend + turnGrow
            lo = B[None, :, :3] - (A[:, None, 3:] + shift + e)
            hi = (A[:, None, :3] + shift - e) - B[None, :, 3:]
            gap = np.linalg.norm(np.maximum(0.0, np.maximum(lo, hi) + inf), axis=2) - inf   # the boxes hold the round already
            # where a path is involved its own line gives a better bound than the box around it: refine the smallest until it stays
            known = {}
            while True:
                i, j = np.unravel_index(gap.argmin(), gap.shape)
                if (i, j) in known or gap[i, j] >= best + Tol:
                    break
                p, o, move = (ga[1][i].P, B[j], shift) if ga[1][i].P is not None else (gb[1][j].P, A[i], -shift)
                known[i, j] = True
                if p is not None:
                    r = (b if p is ga[1][i].P else a).Inflate - e       # the other part's box without its round, grown by the motion
                    gap[i, j] = max(gap[i, j], PolyBox(p + move, o[:3] + r, o[3:] - r) - inf)
            return gap, mid, half, shift, ga, gb, grow + turnGrow + float(np.linalg.norm(spread))

        def Exact(info):
            """The distance at the middle of the cell, over the pairs of pieces that can beat the best one so far."""
            gap, mid, half, shift, ga, gb, radius = info
            e = np.linalg.norm
            lo = np.maximum(gb[0][None, :, :3] - (ga[0][:, None, 3:] + shift), (ga[0][:, None, :3] + shift) - gb[0][None, :, 3:])
            now = e(np.maximum(0.0, lo + inf), axis=2) - inf
            order = np.dstack(np.unravel_index(np.argsort(now, axis=None), now.shape))[0]
            least, moved = max(best + radius, cap) + 1e-6, {}
            for i, j in order:
                if now[i, j] >= least:
                    break
                if i not in moved:
                    moved[i] = ga[1][i].Moved(shift)
                d = moved[i].Gap(gb[1][j]) - inf
                if d < least:
                    least = d
                    if d <= -inf + 1e-9:
                        break
            return least

        for cell in self.Cells(names) if names else [{}]:
            info = Bound(cell)
            low = float(info[0].min())
            if low < best:
                heapq.heappush(heap, (low, tick, cell, info))
                tick += 1
        while heap:
            low, _, cell, info = heapq.heappop(heap)
            if Done(low) if names else low >= best:
                break
            n += 1
            if n in (1, 100):
                a.Refine(300.0 if n == 1 else 60.0)
                b.Refine(300.0 if n == 1 else 60.0)
                info = Bound(cell)
            if n > MaxEvals:
                self.Evals += n
                return best, where, n, False
            d = Exact(info)
            if d < best:
                best, where = d, info[1]
                if d <= -inf + 1e-6:       # the middle lines meet, or solids share volume: no need to go on
                    break
            lower = max(low, d - info[6])
            if not names or info[6] < 1e-6 or Done(lower):
                continue
            # split the variable that lifts the bound most: the sum of its two halves' bounds, as far as they are still of use
            aim, choice = best + Tol, None
            for g, (lo, hi) in cell.items():
                if hi - lo < 1e-3:
                    continue
                halves = []
                for part in ((lo, (lo + hi) / 2), ((lo + hi) / 2, hi)):
                    c = dict(cell)
                    c[g] = part
                    i2 = Bound(c)
                    halves.append((max(float(i2[0].min()), lower), c, i2))
                spread = (float(np.linalg.norm(coef[g])) if g in coef else 0.0) + sum(q.Rate for q in shape.get(g, ()))
                if g == "Lid" and turns:
                    spread += (a if lidIsA else b).FarFromPivot() * math.radians(1.0)
                worth = (round(sum(min(h[0], aim) for h in halves), 3), spread * (hi - lo))
                if choice is None or worth > choice[0]:
                    choice = (worth, halves)
            for l2, c, i2 in choice[1] if choice else ():
                if not Done(l2):
                    heapq.heappush(heap, (l2, tick, c, i2))
                    tick += 1
        self.Evals += n
        return (best if where is not None or not names and best < cap else None), where or {}, n, True


# ------------------------------------------------------------------------------------------ the model and its routes
def LoadModel():
    path = os.path.join(Here, "build_asbuilt_assembly.py")
    src = open(path, encoding="utf-8").read()
    ns = {"__file__": path, "__name__": "build_asbuilt_assembly"}
    exec(compile(src[:src.rindex("\nMain()")], path, "exec"), ns)
    st = ns["State"]("planned", "planned machine")
    Enc, Hd, d = ns["Setup"]()
    os.environ.pop("RMR_ROUTES", None)
    ns["BuildState"](st, Enc, Hd, d)
    return ns, st


def Solids(shape):
    return shape.Solids if len(shape.Solids) > 1 else [shape]


def ModelBodies(st, pivot, extras=()):
    out = []
    for e in extras:
        h0, h1 = e["H"]
        x0, x1, y0, y1 = e["Box"]
        shape = Part.makeBox(x1 - x0, y1 - y0, h1 - h0, V(x0, y0, h0))
        out.append(Body(e["Name"], e["Group"], Solids(shape), pivot=pivot))
    for it in st.Items:
        if not it.Physical or it.Group in ("LidParked", "GantryXChain") or it.Name == "Gantry_X_chain_bracket":
            continue
        soft = [d for d in it.Deps] + (["Shape." + it.Geo] if it.Geo in ("PHOTO", "PROVISIONAL", "ASSUMED") else [])
        out.append(Body(it.Name, it.Group, Solids(it.Shape), pivot=pivot, soft=soft))
    return out


def RouteBodies(R, Parts, Mr, pivot):
    out = []
    for s in R.Stretches.values():
        if s.Kind == "chain":
            make = lambda u, s=s: Solids(Mr.ChainSolid(s.Shape(u), s.Half))
            out.append(Body(s.Key, s.Group, None, s.Need, s.On, s, 0.05 * s.Rate, s.Axis, s.Span, s.Rate, make, None, pivot))
        elif s.Kind == "loop":
            make = lambda u, s=s: [w for P in s.Table[u] for w in Pieces(P)]
            out.append(Body(s.Key, s.Group, None, s.Need, s.On, s, s.R + s.GridError, s.Axis, s.Span, s.Rate, make, s.Us, pivot))
        else:
            out.append(Body(s.Key, s.Group, Pieces(s.Shape(0.0)), s.Need, s.On, s, s.R, pivot=pivot))
    for b in R.Brackets:
        out.append(Body(b["Name"], b["Group"], [Parts.Box(*q) for q in b["Boxes"]], 2.0, b["On"], pivot=pivot))
    return out


def Cut(P, first, last):
    """A path without its first and last bit of these lengths, or None."""
    at = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    lo, hi = first, at[-1] - last
    if hi - lo < 2.0:
        return None
    ends = [np.array([np.interp(v, at, P[:, k]) for k in range(3)]) for v in (lo, hi)]
    return np.vstack([ends[:1], P[(at > lo + 1e-6) & (at < hi - 1e-6)], ends[1:]])


def Trimmed(body, first, last):
    """The body of a fixed stretch or a loop without its ends, or None when nothing is left. A chain stays whole."""
    s = body.Route
    if s.Kind == "chain":
        return body
    if s.Kind == "loop":
        make = lambda u: [w for P in s.Table[u] for w in Pieces(Cut(P, first, last))]
        return Body(s.Key, s.Group, None, s.Need, s.On, s, body.Inflate, s.Axis, s.Span, s.Rate, make, s.Us, body.Pivot)
    P = Cut(np.array(s.Shape(0.0)), first, last)
    return None if P is None else Body(s.Key, s.Group, Pieces(P), s.Need, s.On, s, s.R, pivot=body.Pivot)


def Joined(R):
    """Stretches that meet at one place: {pair of keys: {key: its end, 0 or -1}}. They meet where a cable goes on from one to the
    other, and at a box entry that they leave together."""
    home = {}

    def Root(x):
        while home.setdefault(x, x) != x:
            x = home[x]
        return x

    for run in R.Runs:
        for a, b in zip(run["Path"], run["Path"][1:]):
            i, j, _, _ = R.Meet(a, b)
            home[Root((a, i))] = Root((b, j))
        home[Root((run["Path"][0], 0))] = Root(run["From"][:6] if run["From"].startswith("box ") else run["From"])
        if run["To"] in {r["From"] for r in R.Runs}:           # the next run goes on from the same connector or ground bar
            q, far = run["Path"][-1], [r["Path"][0] for r in R.Runs if r["From"] == run["To"]][0]
            home[Root((q, R.Meet(q, far)[0]))] = Root(run["To"])
    groups = {}
    for x in list(home):
        if not isinstance(x, str):
            groups.setdefault(Root(x), []).append(x)
    out = {}
    for g in groups.values():
        for i, (a, ea) in enumerate(g):
            for b, eb in g[i + 1:]:
                if a != b:
                    out[frozenset((a, b))] = {a: ea, b: eb}
    return out


def Dense(P, n=4):
    return np.vstack([p + (q - p) * k / n for p, q in zip(P, P[1:]) for k in range(n)] + [P[-1:]])


def Need(a, b, search):
    """The gap a pair needs: the stricter of two routes' rules where they move against each other, less where both stand still."""
    coef, shape, turns, _ = search.Vars(a, b)
    if not coef and not shape and not turns:
        return min(a.Need, 1.0)
    return max(a.Need, b.Need) if a.Route and b.Route else a.Need


def PairList(bodies, routes, joined):
    """[(route body, other, tied)]: tied parts may touch."""
    out = []
    names = {r.Name for r in routes}
    for i, a in enumerate(routes):
        for b in bodies:
            if a.Route and any(re.match(p, b.Name) for p in a.Route.Through):
                continue                                       # it passes through this wall or grommet: the report names it
            out.append((a, b, any(re.match(p, b.Name) for p in a.On)))
        for b in routes[i + 1:]:
            tied = any(re.match(p, b.Name) for p in a.On) or any(re.match(p, a.Name) for p in b.On)
            first, second = (a, b) if a.Route or not b.Route else (b, a)
            out.append((first, second, tied))
    assert names
    return out


def Shared(search, a, b):
    """The volume two bodies share, at 9 places of the one motion between them (they are clamped together at one of them)."""
    coef, shape, turns, _ = search.Vars(a, b)
    names = set(coef) | set(shape)
    if turns or len(names) > 1:
        raise RuntimeError("%s and %s are tied but have %d motions between them" % (a.Name, b.Name, len(names) + turns))
    worst = (0.0, {})
    for g, u in [(g, u) for g in names for u in np.linspace(*search.M.Range(g), 9).round(1)] or [("", 0.0)]:
        shift = coef[g] * (u - search.M.Drawn[g]) if g in coef else np.zeros(3)
        for p in a.At(u)[1]:
            q, v = p.Moved(shift), 0.0
            for o in b.At(u)[1]:
                if (np.minimum(q.Bounds[3:], o.Bounds[3:]) > np.maximum(q.Bounds[:3], o.Bounds[:3])).all():
                    v += q.Shape.common(o.Shape).Volume
            if v > worst[0]:
                worst = (v, {g: u} if g else {})
    return worst


NotCompared = []                # pairs clamped or joined over their whole length, which CheckPair leaves out


def CheckPair(search, a, b, tied, joined):
    """One row, or None when the pair is over the cap."""
    coef, shape, turns, _ = search.Vars(a, b)
    still = not coef and not shape and not turns
    meet = joined.get(frozenset((a.Name, b.Name))) if a.Route and b.Route else None
    chain = any(q.Route and q.Route.Kind == "chain" for q in (a, b))
    solid = not a.Route and (still or tied) or tied and chain and not b.Route
    if solid:
        if not still and len(set(coef) | set(shape)) + turns > 1:
            raise RuntimeError("%s and %s are tied over two motions" % (a.Name, b.Name))
        volume, pose = Shared(search, a, b)
        gap, need, n, closed = (-1.0 if volume > 1.0 else 0.0), 0.0, 1, True
    else:
        need, cap, both = Need(a, b, search), Cap if a.Route else 10.0, "%s / %s" % (a.Name, b.Name)
        if meet:
            a, b = (Trimmed(q, *((AtJoint, 0.0) if meet[q.Name] == 0 else (0.0, AtJoint))) for q in (a, b))
            opposite = {a.Route.Class, b.Route.Class} == {"motor", "signal"} if a and b else False
            need = (1.0 if opposite else -2.0) if still else min(need, 5.0)
        elif tied and b.Route:
            if {a.Route.Kind, b.Route.Kind} == {"loop"}:
                NotCompared.append("%s / %s" % (a.Name, b.Name))
                return None                                    # the lid's lamp cable and hose lie in one wrap, side by side
            need = -2.0
        elif tied and b.Name.startswith("Route_"):
            a, need = Trimmed(a, AtClamp, AtClamp), -1.5 if a.Route.Kind == "fixed" else 1.0
        elif tied:
            need = -1.5 - (a.Route.GridError if a.Route.Kind == "loop" else 0.0)
        if a is None or b is None:
            NotCompared.append(both)
            return None
        gap, pose, n, closed = search.Run(a, b, cap, need)
        if gap is None:
            return None
        pose = pose or {}
    return dict(a=a.Name, b=b.Name, gap=round(float(gap), 2), need=round(need, 2), ok=bool(gap >= need - 1e-6 and closed),
                closed=bool(closed), tied=bool(tied or meet), pose={Letters.get(g, g): round(float(v), 1) for g, v in pose.items()},
                evals=n, soft=b.Soft)


# ------------------------------------------------------------------------------------------ cases with known answers
def SelfTest(st, R, Mr, Parts, regions):
    """[(name, passed, text)]. Each case has an answer worked out by hand, or must fail."""
    out = []
    m = Motion(st.Motions, None)
    free = Search(m, [dict(Name="all")])
    ruled = Search(m, regions)
    d = m.Drawn
    pin = Part.makeBox(2.0, 2.0, 2.0, V(500.0, 100.0, 700.0))

    def Say(name, ok, text):
        out.append((name, bool(ok), text))

    # a search without a need stops within Tol: a case that must find a clash states one, as every real pair does
    # 1: a 2 mm pin meets a small cube of the head at one pose only (X 433, Y 77, Z 31)
    x, y, z = 433.0, 77.0, 31.0
    cube = Part.makeBox(2.0, 2.0, 2.0, V(500.0 - (x - d["GantryX"]), 100.0 + (y - d["GantryY"]), 700.0 + (z - d["HeadZ"])))
    a, b = Body("pin", "", [pin]), Body("cube", "HeadZ", [cube])
    g, p, n, _ = free.Run(a, b, need=0.1)
    Say("finds a clash at one pose", g is not None and g < 0.1 and abs(p["GantryX"] - x) < 2.1 and abs(p["HeadZ"] - z) < 2.1,
        "gap %s at %s, %d steps" % (g, {k: round(v, 1) for k, v in p.items()}, n))
    # 2: a grid of 9 x 9 x 9 poses misses it
    miss = min(max(abs(gx - x), abs(gy - y), abs(gz - z)) for gx in np.linspace(*m.Range("GantryX"), 9)
               for gy in np.linspace(*m.Range("GantryY"), 9) for gz in np.linspace(*m.Range("HeadZ"), 9))
    Say("the same clash is missed by 9 x 9 x 9 sampled poses", miss > 2.0, "nearest sampled pose is %.1f away" % miss)
    # 3: a known smallest gap: the same cube passes 7 over the pin
    c7 = cube.copy()
    c7.translate(V(0, 0, 9.0 + (m.Range("HeadZ")[1] - z)))
    g, p, n, _ = free.Run(a, Body("cube7", "HeadZ", [c7]))
    Say("gives a known gap of 7", g is not None and abs(g - 7.0) < 0.6, "gap %s" % g)
    c2 = cube.copy()
    c2.translate(V(0, 0, 3.64 + (m.Range("HeadZ")[1] - z)))
    g, p, n, done = free.Run(a, Body("cube2", "HeadZ", [c2]), need=2.0)
    Say("a gap of 1.64 fails a need of 2", g is not None and 1.6 < g < 2.0 and done, "gap %s, %d steps" % (g, n))
    # the stricter rule of two routes counts, whichever comes first
    r1, r2 = (Body(n, g, [], need=v, route=True) for n, g, v in (("bundle", "", 2.0), ("loop", "HeadZ", 12.0)))
    Say("a moving pair takes the stricter rule", Need(r1, r2, free) == Need(r2, r1, free) == 12.0, "%s" % Need(r1, r2, free))
    # a tied route: the first piece rests 0.3 in a member, the second runs through it
    member = Part.makeBox(100.0, 20.0, 20.0, V(0.0, 0.0, 0.0))
    rest = [Wire(np.array(q, float)) for q in ([(-10, 10, 24.4), (40, 10, 24.4)], [(60, 10, 40), (60, 10, 10)])]
    g, _, _, _ = free.Run(Body("route", "", rest, inflate=4.7), Body("member", "", [member]), need=-1.5)
    Say("a tied route through a member fails", g is not None and g < -4.0, "gap %s" % g)
    v, _ = Shared(free, Body("bracket", "", [Part.makeBox(10, 10, 10)]), Body("plate", "", [Part.makeBox(10, 10, 10, V(9.0, 0, 0))]))
    Say("two solids that share 100 mm3 are found", abs(v - 100.0) < 0.1, "%.1f mm3" % v)
    c = Cut(np.array([(0.0, 0, 0), (100.0, 0, 0), (100.0, 100.0, 0)]), 40.0, 70.0)
    Say("a path is cut at both ends", np.allclose(c, [(40, 0, 0), (100, 0, 0), (100, 30, 0)]), "%s" % c.round(1).tolist())
    # the fast distances against FreeCAD's own, on paths and boxes that lie in all directions
    rng, worst = np.random.default_rng(3), 0.0
    for _ in range(60):
        P, Q = rng.uniform(-50, 50, (6, 3)), rng.uniform(-50, 50, (5, 3)) + rng.uniform(-60, 60, 3)
        lo, size = rng.uniform(-40, 40, 3), rng.uniform(1, 60, 3)
        these = [Piece(P=P), Piece(P=Q), Piece(Part.makeBox(*map(float, size), V(*map(float, lo))))]
        assert these[2].Lo is not None
        for i, j in ((0, 1), (0, 2), (2, 1)):
            worst = max(worst, abs(these[i].Gap(these[j]) - these[i].Shape.distToShape(these[j].Shape)[0]))
    Say("fast distances agree with FreeCAD's", worst < 0.002, "180 pairs, largest difference %.4f" % worst)
    # 4: a clash that only a forbidden pose reaches: X 100 with Y 120
    x, y = 100.0, 120.0
    c2 = Part.makeBox(2.0, 2.0, 300.0, V(500.0 - (x - d["GantryX"]), 100.0 + (y - d["GantryY"]), 550.0))
    e = Body("bar", "GantryX", [c2])
    g1, _, _, _ = free.Run(a, e, need=0.1)
    g2, _, _, _ = ruled.Run(a, e, need=0.1)
    Say("keeps to the allowed poses", g1 is not None and g1 < 0.1 and g2 is None, "free %s, with the rules %s" % (g1, g2))
    # 5: a pin the lid's edge passes at half its swing
    piv = R.Lid["Pivot"]
    arm = Part.makeBox(2.0, 2.0, 2.0, V(piv[0] - 1.0, piv[1] - 201.0, 300.0))
    t = math.radians(-90.0 - 36.0)
    post = Part.makeCylinder(1.0, 20.0, V(piv[0] + 200.0 * math.cos(t), piv[1] + 200.0 * math.sin(t), 290.0))
    g, p, n, _ = free.Run(Body("post", "", [post]), Body("tip", "Lid", [arm], pivot=piv), need=0.1)
    Say("finds a clash in mid swing of the lid", g is not None and g < 0.1 and abs(p["Lid"] - 36.0) < 1.5, "gap %s at %s" % (g, p))
    # 6: a pin inside the Z chain's arch that the arch reaches only near one Z
    s = R.Stretches["Z chain"]
    body = [q for q in RouteBodies(R, Parts, Mr, piv) if q.Name == "Z chain"][0]
    c = s.State(120.0)[0]
    mid = Parts.Pose["X"] + (R.ZChain["Mov"] + R.ZChain["Fix"]) / 2
    top = c + Mr.Chain["R"] + Mr.Chain["Ha"] / 2
    pin2 = Part.makeCylinder(0.5, 10.0, V(mid, R.ZChain["Y"], top - 1.0))
    g, p, n, _ = free.Run(body, Body("pin in the arch", "GantryX", [pin2]), need=0.1)
    Say("finds a chain's bend against a pin", g is not None and g < 0.1, "gap %s at %s" % (g, p))
    # 7: must fail: a chain too short, a bend too tight, a loop too short, a chain overfull
    short = Mr.ChainState(R.XChain["Fix"], Parts.GantryXMin + R.XChain["End"], 500.0, Mr.Chain["R"])
    Say("a chain of 500 is too short", min(short[1:]) < 0.0, "straight ends %.1f and %.1f" % short[1:])
    _, _, least, bad = Mr.Round([(0, 0, 0), (30, 0, 0), (30, 30, 0)], [40.0])
    Say("a corner with no room is reported", bool(bad), "; ".join(bad))
    _, r, nr, _ = Mr.Rod((20.0, 440.0), -math.pi / 2, (372.0, 490.0), math.pi / 2, 430.0)
    Say("a Y loop of 430 is too short", nr > 1e-4 or r < Mr.Cables["USB"]["Loop"], "radius %.1f, residual %.1e" % (r, nr))
    over = Mr.FillRule * (R.Fill["X chain"]["Sum"] + 7.5) + Mr.Chain["Divider"]
    Say("one more motor cable overfills the X chain", over > Mr.Chain["Bi"], "%.1f into %.1f" % (over, Mr.Chain["Bi"]))
    # 8: the curve solver against a half circle
    pts, r, nr, _ = Mr.Rod((0.0, 0.0), -math.pi / 2, (200.0, 0.0), math.pi / 2, math.pi * 100.0, N=60)
    Say("a half circle of 100 comes out as one", abs(r - 100.0) < 2.5 and abs(pts[:, 1].min() + 100.0) < 1.5, "radius %.1f, depth %.1f"
        % (r, -pts[:, 1].min()))
    return out


# ------------------------------------------------------------------------------------------ report
def SideBySide(R, search):
    """Motors and signals outside the chains that run along each other (within 45 deg) less than 42 apart for more than 20:
    [(motor, signal, length, least gap, what stands between them or "", pose)]. Bundles that move against each other are taken at
    sampled allowed poses, 5 on each axis and allowed region: the longest length and the least gap over them."""
    out, move = [], search.M
    its = [s for s in R.Stretches.values() if s.Kind != "chain" and s.Class in ("motor", "signal")]
    body = {s.Key: Body(s.Key, s.Group, [], axis=s.Axis) for s in its}
    pivot, made = np.array(R.Lid["Pivot"][:2]), {}

    def At(s, pose):
        u = min(s.Us, key=lambda v: abs(v - pose.get(AxisGroup.get(s.Axis), s.Us[0]))) if s.Kind != "fixed" else 0.0
        if (s.Key, u) not in made:
            made[s.Key, u] = Dense(np.array(s.Shape(0.0) if s.Kind == "fixed" else s.Table[u][-1], float), 6)
        P = made[s.Key, u]
        axes, lid = move.Chain(s.Group)
        P = P + sum((c * (pose[g] - move.Drawn[g]) for g, c in axes.items() if g in pose), np.zeros(3))
        return Piece(P=P).Turned(pivot, pose["Lid"]).P if lid and "Lid" in pose else P

    for a in its:
        for b in its:
            if a.Class != "motor" or b.Class != "signal":
                continue
            coef, shape, turns, _ = search.Vars(body[a.Key], body[b.Key])
            names = sorted(set(coef) | set(shape) | ({"Lid"} if turns else set()))
            poses = {tuple(v) for c in (search.Cells(names) if names else [{}])
                     for v in itertools.product(*(np.linspace(*c[g], 5).round(1) if c[g][1] > c[g][0] else [c[g][0]] for g in names))}
            length, least, where = 0.0, 42.0, {}
            for v in sorted(poses):
                pose = dict(zip(names, v))
                P, Q = At(a, pose), At(b, pose)
                if (np.maximum(P.min(0) - Q.max(0), Q.min(0) - P.max(0)) > 42.0 + a.R + b.R).any():
                    continue
                dist = np.sqrt(((P[:, None] - Q[None]) ** 2).sum(2))
                k, d = dist.argmin(1), dist.min(1) - a.R - b.R
                p, q = np.gradient(P, axis=0), np.gradient(Q, axis=0)[k]
                along = np.abs((p * q).sum(1)) > 0.707 * np.linalg.norm(p, axis=1) * np.linalg.norm(q, axis=1)
                step = np.r_[np.linalg.norm(np.diff(P, axis=0), axis=1), 0.0]
                near = (d < 42.0) & along
                if step[near].sum() > 20.0:
                    length = max(length, float(step[near].sum()))
                    if d[near].min() < least:
                        least, where = float(d[near].min()), {Letters.get(g, g): float(u) for g, u in pose.items()}
            if length:
                out.append((a.Key, b.Key, length, least, R.Screens.get((a.Key, b.Key), ""), where))
    return out


def InFree(R):
    """[(free room, stretch, gap)] for the fixed stretches that stand in room that must stay free (R.Free). The 40 of a cable next to
    the box's own faces are its pigtail, which is unplugged first."""
    out = []
    for name, (x0, x1, y0, y1, h0, h1), why in R.Free:
        lo, hi = np.array([x0, y0, h0]), np.array([x1, y1, h1])
        for s in R.Stretches.values():
            if s.Kind != "fixed" or s.Group:
                continue
            Q = Dense(s.Shape(0.0), 6)
            gap = float(np.linalg.norm(np.maximum(0.0, np.maximum(lo - Q, Q - hi)), axis=1).min()) - s.R
            if gap < 0.0 and not (name == "box lift-out" and any(w.startswith("Box_grommet") for w in s.Through)):
                out.append((name, s.Key, gap, why))
        for b in R.Brackets:
            if not b["Group"] and any(min(x1, q[1]) > max(x0, q[0]) and min(y1, q[3]) > max(y0, q[2]) and min(h1, q[5]) > max(h0, q[4])
                                      for q in b["Boxes"]):
                out.append((name, "bracket " + b["Name"], -1.0, why))
    return out


def Report(R, Mr, rows, tests, st, seconds, near, regions):
    L = []
    P = L.append
    P("Cable and hose routes of the planned machine (issue 585): %s, tools/machine_routes.py and tools/check_machine_routes.py" % Version)
    P("FOR PLANNING: places rest on issue 583 and the scan (+-5). Nothing is cut or ordered before the places are taped.")
    P("")
    P("Cases with known answers and cases that must fail")
    for name, ok, text in tests:
        P("  %-4s %-55s %s" % ("ok" if ok else "BAD", name, text))
    P("")
    P("Allowed poses searched")
    P("  Every other axis has its whole travel; deck and fork of the storage tower too")
    for r in regions:
        P("  %s: %s" % (r["Name"], ", ".join("%s %s to %.4g" % (Letters[g].replace("T", "lid"), "min" if v[0] is None else "%.4g" % v[0],
          v[1]) for g, v in r.items() if g != "Name")))
    P("  Pairs of parts: %d, steps of the search: %d" % tuple(near["count"]))
    P("  A gap below may be smaller than shown by up to %.1f, or by half of what it has to spare, but not more than %.2f under its need" % (Tol, Proof))
    P("")
    P("Chains")
    P("  %s" % Mr.Chain["Source"])
    for key in ("X chain", "Z chain"):
        s, f = R.Stretches[key], R.Fill[key]
        ends = [s.State(u) for u in s.Span]
        kg = f["Kg"] + 0.8
        P("  %s: inner width %.0f, outer %.0f, %d links = %.1f long, radius %.0f; %s" % (key, f["Size"]["Bi"], f["Size"]["Ba"], s.Links,
          s.Length, Mr.Chain["R"], s.Note))
        P("     straight left at the two ends of the travel: fixed run %.1f and %.1f, moving run %.1f and %.1f"
          % (ends[0][1], ends[1][1], ends[0][2], ends[1][2]))
        P("     cables: %d, sum of the ODs %.1f; needs %.1f of %.0f inside with the divider, height %.1f of %.0f; about %.2f kg/m with its chain"
          % (len(s.Cables), f["Sum"], f["Need"], f["Size"]["Bi"], f["Height"], Mr.Chain["Hi"], kg))
    P("")
    P("Loops")
    for s in R.Loops.values():
        P("  %-16s %.0f long, axis %s %g to %g, smallest radius %.1f; its shape is good to %.1f, which the gaps below include"
          % (s.Key, s.Length, s.Axis, *s.Span, s.Least, s.GridError))
    P("")
    P("Stretches: bundle diameter, length, smallest corner radius, smallest gap to a part it is not tied to, and where")
    worst = {}
    for r in rows:
        for k in (r["a"], r["b"]):
            if k in R.Stretches and not r["tied"]:
                if k not in worst or r["gap"] - r["need"] < worst[k]["gap"] - worst[k]["need"]:
                    worst[k] = r
    for s in R.Stretches.values():
        w = worst.get(s.Key)
        other = (w["b"] if w["a"] == s.Key else w["a"]) if w else ""
        P("  %-24s D %4.1f  L %6.1f  R %5.1f  %s" % (s.Key, 2 * s.R if s.Kind != "chain" else 2 * s.Half[1], s.Length, s.Least,
          "nothing within %.0f" % math.floor(Cap / 2) if w is None or w["gap"] > (Cap + w["need"]) / 2 else "%.1f (needs %.1f) to %s %s" % (w["gap"], w["need"], other, Pose(w["pose"]))))
        for b in s.Bad:
            P("       FAIL %s" % b)
    P("")
    P("Moving routes against the basin and the lid, smallest gap over all allowed poses")
    for name, a, b, gap, pose in near["rows"]:
        P("  %-20s to the %-6s %s" % (name, b, "over 80" if gap is None or gap > 80.0 else "%.1f %s %s" % (gap, a, Pose(pose))))
    P("")
    fails = [r for r in rows if not r["ok"]]
    P("Walls and grommets the routes pass through")
    for s in R.Stretches.values():
        if s.Through:
            P("  %-24s %s" % (s.Key, ", ".join(t.replace("$", "").replace(".*", ", ") for t in s.Through)))
    P("  The notch in the enclosure's right rear corner baffle and the bulkhead P-AR are requests to the enclosure (issue 332)")
    P("")
    P("Pairs that miss their gap: %d" % len(fails))
    for r in sorted(fails, key=lambda r: r["gap"] - r["need"]):
        P("  FAIL %s to %s: %.1f, needs %.1f %s%s" % (r["a"], r["b"], r["gap"], r["need"], Pose(r["pose"]),
          "" if r["closed"] else " (search not finished)"))
    P("")
    P("Motor and signal bundles outside the chains that run along each other less than 42 apart; right-angle crossings are left out")
    P("  Where they move against each other: the worst of sampled poses, 5 on each axis in each allowed region")
    side = SideBySide(R, Search(Motion(st.Motions, None), regions))
    for a, b, length, gap, screen, pose in side:
        P("  %s along %s: %.0f long, %.1f apart at least %s; between them: %s" % (a, b, length, gap, Pose(pose), screen or "NOTHING"))
    if not side:
        P("  none")
    P("  Inside both chains they lie side by side with a divider between them, for the whole chain")
    P("")
    P("Fill of the box's 50 holes by cable area, 40 % allowed; the cables with no route here are not in it")
    for name, fill in sorted(R.Holes.items()):
        P("  %s %2.0f %%: %s" % (name, 100 * fill, ", ".join("%s %.1f" % (r["Name"], r["OD"]) for r in R.Runs if r["From"][:6] == "box " + name)))
    P("")
    P("The head carries a mask on its ring, and the camera with its light as 16-10 draws them. Ref_camera_room is the room that")
    P("also holds the camera's corrected place (issue 346), which is not drawn yet: X %.0f to %.0f from the head's axis, %.0f to %.0f in" % (
        *Mr.CameraSide, *Mr.CameraFront[:2]))
    P("front of it, h %.0f to %.0f at Z 0. ASSUMED" % Mr.CameraFront[2])
    P("Left out: the tip cap's arm and the head's pinion stand still here; loops do not sway or sag sideways; the lid loop's own")
    P("weight; the tower's cables. An allowed pose rests on the syringe guard of issue 568, on the lid being parked before the")
    P("syringe goes down, and on X staying over %.0f (issue 545)" % R.XMin)
    P("Not compared, since they are clamped or joined over their whole length: %s" % ("; ".join(NotCompared) or "none"))
    P("")
    P("Room that must stay free: %s" % ", ".join(name for name, _, _ in R.Free))
    taken = InFree(R)
    for name, key, gap, why in taken:
        P("  FAIL %s is in the way of the %s: %s" % (key, name, why))
    if not taken:
        P("  nothing stands in it")
    P("")
    P("Cables of the box with no route here")
    for name, cable, entry, why in R.NotRouted:
        P("  %-26s %s, entry %s: %s" % (name, cable, entry, why))
    P("")
    P("Runs")
    bad = {key for _, key, _, _ in taken} | {r[k] for r in fails for k in ("a", "b")} | {s.Key for s in R.Stretches.values() if s.Bad}
    verdicts = {}
    for run in R.Runs:
        hit = [k for k in run["Path"] if k in bad]
        v = "FAIL" if hit else "OPEN" if run["Open"] else "PASS"
        verdicts[run["Name"]] = v
        P("  %-4s %-28s %s, cut %.0f%s" % (v, run["Name"], Mr.Cables[run["Cable"]]["Name"], run["Cut"],
          (": " + "; ".join(hit)) if hit else (": " + "; ".join(run["Open"])) if run["Open"] else (": " + run["Limit"]) if run["Limit"] else ""))
    P("")
    usb = sum(R.Stretches[k].Length for r in R.Runs if r["Cable"] == "USB" for k in r["Path"])
    usbCut = sum(r["Cut"] for r in R.Runs if r["Cable"] == "USB")
    P("Camera USB: route %.0f, cut to %.0f; %.0f of its %.0f limit are left for the fixed part to the Pi" % (
        usb, usbCut, Mr.UsbLimit - usbCut, Mr.UsbLimit))
    n = {v: sum(1 for x in verdicts.values() if x == v) for v in ("PASS", "OPEN", "FAIL")}
    P("%d runs: %d pass, %d open, %d fail. Search time %.0f s over all shares" % (len(R.Runs), n["PASS"], n["OPEN"], n["FAIL"], seconds))
    P("Every length also rests on the tape readings of issue 583")
    for key in ("X chain", "Z chain"):
        verdicts[key] = "FAIL" if key in bad else "PASS"
    return L, verdicts, n


def Pose(p):
    return ("at " + ", ".join("%s %g" % kv for kv in sorted(p.items()))) if p else ""


def WriteTable(R, Mr, verdicts):
    path = os.path.join(OutDir, Stem + "_table.csv")
    with open(path, "w", encoding="ascii", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(["Run", "State", "From", "To", "Cable or hose", "OD mm", "Moves", "Route length mm", "Allowance mm", "Cut length mm",
                    "Box or start connector", "Far connector", "Route", "Tie points", "Open"])
        for r in R.Runs:
            ss = [R.Stretches[k] for k in r["Path"]]
            ties = list(dict.fromkeys(t for s in ss for t in s.Ties))
            w.writerow([r["Name"], verdicts[r["Name"]], r["From"], r["To"], Mr.Cables[r["Cable"]]["Name"], r["OD"],
                        ", ".join(dict.fromkeys(s.Key for s in ss if s.Kind != "fixed")) or "no", round(r["Length"]), round(r["Allow"]),
                        int(r["Cut"]), r["Box"], r["End"], " > ".join(r["Path"]), "; ".join(ties), "; ".join(r["Open"])])
    return path


def WriteDoc(R, Mr, verdicts):
    """The cut length table of docs/wiring/ROUTES.md, between its markers."""
    path = os.path.join(Root, "docs", "wiring", "ROUTES.md")
    text = open(path, encoding="utf-8", newline="").read()
    eol = "\r\n" if "\r\n" in text else "\n"
    head, tail = "(written by tools/check_machine_routes.py) -->", "<!-- ROUTES-TABLE:END -->"
    a, b = text.index(head) + len(head), text.index(tail)
    L = ["", "| Run | Cable or hose | Cut, mm | From | To | State |", "|---|---|---|---|---|---|"]
    for r in R.Runs:
        L.append("| %s | %s | %d | %s | %s | %s |" % (r["Name"], Mr.Cables[r["Cable"]]["Name"], r["Cut"], r["From"], r["To"],
                                                      verdicts[r["Name"]] + (": " + "; ".join(r["Open"]) if r["Open"] else "")))
    for key in ("X chain", "Z chain"):
        s = R.Stretches[key]
        L.append("| %s | %d links | %.0f | %s | %s | %s |" % (key, s.Links, s.Length, *s.Mounts, verdicts[key]))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text[:a] + eol.join(L) + eol + text[b:])


def Main():
    t0 = time.time()
    ns, st = LoadModel()
    import machine_parts as Parts
    import machine_routes as Mr
    before = len(st.Items)
    R = Mr.AddTo(ns["Put"], ns["M"], st)
    added = st.Items[before:]
    del st.Items[before:]
    print("routes built %.0f s: %d stretches, %d brackets, %d runs" % (time.time() - t0, len(R.Stretches), len(R.Brackets), len(R.Runs)))
    for s in R.Stretches.values():
        for b in s.Bad:
            print("  BAD %s: %s" % (s.Key, b))
    if SceneDir:
        import cad_mesh
        color = {k: c for k, _, c, _ in ns["M"]["Subsystems"]}
        w = cad_mesh.MeshWriter(SceneDir)
        for k, it in enumerate(st.Items + added):
            if it.Kind == "volume":
                continue
            old = it.Group == "GantryXChain" or it.Name == "Gantry_X_chain_bracket"
            route = getattr(it, "Route", None)
            key = w.Mesh("p%04d" % k, it.Shape.copy())      # a copy: a mesh changes a shape's bounding box
            if key:
                w.Add(it.Name, key, Mr.Colors[route] if route else color[it.Sub], it.Look, it.Show and not old, not route and it.Look < 80,
                      matrix=cad_mesh.MatrixOf(it.Shape.Placement), props=dict(Subsystem="Route" if route else it.Sub, Class=route or ""))
        print("scene", w.Save())
        if os.environ.get("RMR_SCENE_ONLY"):
            return
    pivot = R.Lid["Pivot"]
    regions = AllowedPoses(st, Parts)
    tests = SelfTest(st, R, Mr, Parts, regions)
    for name, ok, text in tests:
        print("  %-4s %-55s %s" % ("ok" if ok else "BAD", name, text))
    if not all(ok for _, ok, _ in tests):
        raise SystemExit("a case with a known answer is wrong: no check can be trusted")
    motion = Motion(st.Motions, None)
    search = Search(motion, regions)
    model, routes = ModelBodies(st, pivot, R.Extras), RouteBodies(R, Parts, Mr, pivot)
    joined = Joined(R)
    pairs = PairList(model, routes, joined)
    key = Key(st, R, pairs, regions)                            # before the search, which cuts large solids into parts
    def Written():
        return sorted(glob.glob(os.path.join(TmpDir, "share_*.json"))) if TmpDir else []

    shares = [] if Share else Written()
    k, n = (int(v) for v in Share.split("/")) if Share else (1, 1)
    if not shares:
        t1 = time.time()
        rows, basin, cost = [], [], []
        for i, (a, b, tied) in enumerate(pairs):
            if i % n == k - 1:
                t2 = time.time()
                r = CheckPair(search, a, b, tied, joined)
                cost.append((time.time() - t2, a.Name, b.Name))
                if cost[-1][0] > 20.0:
                    print("  slow: %.0f s %s, %s" % cost[-1])
                    sys.stdout.flush()
                if r:
                    rows.append(r)
        for i, a in enumerate(q for q in routes if q.Route and (q.Route.Kind != "fixed" or q.Group)):
            if i % n != k - 1:
                continue
            for word, prefix in (("basin", "Spin_catch_basin"), ("lid", "Spin_lid_")):
                best = None
                for b in model:
                    if not b.Name.startswith(prefix) or b.Name.startswith("Spin_lid_bracket") or (a.Group == "Lid" and prefix == "Spin_lid_"):
                        continue
                    gap, pose, _, _ = search.Run(a, b, 150.0 if best is None else best[2], 12.0)
                    if gap is not None and (best is None or gap < best[2]):
                        best = (b.Name, word, gap, {Letters.get(g, g): round(float(v), 1) for g, v in pose.items()})
                basin.append([a.Name] + (list(best) if best else ["", word, None, {}]))
        seconds, evals = time.time() - t1, search.Evals
        print("share %d/%d: %.0f s, %d steps, pairs %.0f s; slowest:" % (k, n, seconds, evals, sum(c[0] for c in cost)))
        for c in sorted(cost, reverse=True)[:12]:
            print("  %.1f s %s, %s" % c)
        if Share:
            os.makedirs(TmpDir, exist_ok=True)
            with open(os.path.join(TmpDir, "share_%d.json" % k), "w") as f:
                json.dump(dict(share=k, of=n, key=key, rows=rows, basin=basin, left=NotCompared, seconds=seconds, evals=evals), f)
            for r in sorted((r for r in rows if not r["ok"]), key=lambda r: r["gap"] - r["need"]):
                print("  FAIL %s to %s: %.1f, needs %.1f %s" % (r["a"], r["b"], r["gap"], r["need"], Pose(r["pose"])))
            done = [json.load(open(p)) for p in Written()]
            if sorted(d["share"] for d in done if d["of"] == n and d["key"] == key) != list(range(1, n + 1)):
                return
            shares = Written()                             # the last share to finish goes on and writes the outputs
    if shares:
        data = [json.load(open(p)) for p in shares]
        want = {d["of"] for d in data}
        if len(want) != 1 or sorted(d["share"] for d in data) != list(range(1, want.pop() + 1)):
            raise SystemExit("the shares in %s are not a whole set" % TmpDir)
        if {d["key"] for d in data} != {key}:
            raise SystemExit("the shares in %s belong to other routes: run them again" % TmpDir)
        rows = [r for d in data for r in d["rows"]]
        basin = [r for d in data for r in d["basin"]]
        NotCompared[:] = [r for d in data for r in d["left"]]
        seconds, evals = sum(d["seconds"] for d in data), sum(d["evals"] for d in data)
    lines, verdicts, count = Report(R, Mr, rows, tests, st, seconds, dict(count=(len(pairs), evals), rows=basin), regions)
    os.makedirs(OutDir, exist_ok=True)
    with open(os.path.join(OutDir, Stem + "_checks.txt"), "w", encoding="ascii", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")
    WriteTable(R, Mr, verdicts)
    if "RMR_ROUTES_OUT" not in os.environ:
        WriteDoc(R, Mr, verdicts)
    doc = FreeCAD.newDocument("Routes")
    objs = []
    for it in added:
        o = doc.addObject("Part::Feature", "Obj")
        o.Label, o.Shape = it.Name, it.Shape
        objs.append(o)
    Import.export(objs, os.path.join(OutDir, Stem + "_ref.step"))
    FreeCAD.closeDocument(doc.Name)
    print("\n".join(lines))
    if count["FAIL"] or any(not r["ok"] for r in rows):
        raise SystemExit(1)


def Key(st, R, pairs, regions):
    """What the shares were computed for: a change in any route, bracket or part makes it another key."""
    import hashlib
    h = hashlib.sha1(repr((regions, sorted(st.Motions.items()))).encode())
    for name in ("check_machine_routes.py", "machine_routes.py", "machine_parts.py", "build_asbuilt_assembly.py"):
        with open(os.path.join(Here, name), "rb") as f:
            h.update(f.read())
    for b in {id(b): b for pair in pairs for b in pair[:2]}.values():
        h.update(repr((b.Name, b.Group, b.Need, b.Span, round(b.Rate, 6), round(b.Inflate, 6))).encode())
    for s in R.Stretches.values():
        h.update(repr((s.Key, round(s.Length, 3), s.R, s.Need, s.On)).encode())
        for u in (s.Us if s.Kind == "loop" else np.linspace(*s.Span, 5) if s.Axis else [0.0]):
            P = s.Table[u] if s.Kind == "loop" else s.Shape(u)
            h.update(np.round(np.vstack(P) if isinstance(P, list) else P, 2).tobytes())
    h.update(repr([(b["Name"], b["Boxes"]) for b in R.Brackets]).encode())
    h.update(repr([(a.Name, b.Name, t) for a, b, t in pairs]).encode())
    for b in {id(b): b for _, b, _ in pairs}.values():
        h.update(np.round(b.At(b.Span[0] if b.Span else 0.0)[0], 2).tobytes())
    return h.hexdigest()


try:
    Main()
    code = 0
except SystemExit as e:
    print("STOP", e)
    code = 1
except BaseException:
    traceback.print_exc()
    code = 2
print("EXIT %d" % code)
sys.stdout.flush()
sys.stderr.flush()
os._exit(code)
