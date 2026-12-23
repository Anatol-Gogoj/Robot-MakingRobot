# Checks the cable and hose routes of the planned machine (issue #585, tools/machine_routes.py) over the whole travel of
# X, Y, Z, B, C and the lid, and writes their table, their report and their CAD reference.
#
# For every route part and every part of the planned model (18-01) it looks for the smallest gap over all allowed poses. That is
# a search with a bound, not a list of sampled poses: a box of poses is split until its lower bound is over the smallest gap
# found. The bound comes from two facts: a part cannot come closer than its bounding box, swept over the pose box, allows; and
# from the exact distance at the box's middle the gap can fall by no more than the parts can move inside the box. The result is
# the gap to 0.5 and the pose where it happens. Cases with known answers, and cases that must fail, run first; the checks stop
# when one of them is wrong.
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
Version = "v20261223-A"
OutDir = os.environ.get("RMR_ROUTES_OUT", os.path.join(Root, "CAD", "18_machine_assembly"))
TmpDir = os.environ.get("RMR_ROUTES_TMP", "")
Share = os.environ.get("RMR_SHARE", "")
SceneDir = os.environ.pop("RMR_SCENE", "")
os.environ["RMR_STATES"], os.environ["RMR_CHECKS"] = "planned", "0"
if Here not in sys.path:
    sys.path.insert(0, Here)

Cap = 25.0                      # a gap over this is reported as "over 25"
Tol = 0.5                       # the search stops within this of the smallest gap
MaxEvals = 6000
Letters = dict(GantryX="X", GantryY="Y", HeadZ="Z", SyringeB="B", PlungerC="C", Lid="T", Deck="deck", Fork="fork")
AxisGroup = {v: k for k, v in Letters.items()}

HeadUp = 10.0                   # Z down to here counts as "head up"
Around = 5.0                    # the head comes down at a working place, and this far around it


def AllowedPoses(st, Parts):
    """The poses the machine may take, as boxes; an axis left out has its whole travel. The rules are those of issues #568 and
    #583 (the planned firmware guard), today's firmware limit of Y at X below 350, and the way the machine works: the lid swings
    and the gantry travels with the head up, and the head comes down only at a working place, over the chuck with the lid parked.
    A new working place has to be added here (or to machine_parts.TowerHeadPlaces) and the check run again."""
    up, syr, lid = (0.0, HeadUp), (0.0, 20.0), (Parts.LidSwingDeg, Parts.LidSwingDeg)
    out = [dict(Name="head up, syringe up, X 350 and more", GantryX=(350.0, 770.0), GantryY=(0.0, 200.0), SyringeB=syr, HeadZ=up),
           dict(Name="head up, syringe up, X 300 to 350", GantryX=(300.0, 350.0), GantryY=(0.0, 150.0), SyringeB=syr, HeadZ=up),
           dict(Name="head up, syringe up, X below 300", GantryX=(None, 300.0), GantryY=(0.0, 50.0), SyringeB=syr, HeadZ=up),
           dict(Name="syringe down, head up, lid parked", GantryX=(300.0, 770.0), GantryY=(0.0, 110.0), SyringeB=(20.0, 295.0),
                HeadZ=up, Lid=lid)]
    chuck = [i for i in st.Items if i.Name == "Spin_chuck_220"][0].Shape.BoundBox
    cx, cy = chuck.Center.x, chuck.Center.y

    def Carriage(x, y):
        return x + Parts.HeadLeft, Parts.HeadAxisY0 - y
    (x0, y0), (x1, y1) = Carriage(cx, cy), Carriage(cx + 50.1, cy + 42.2)       # the two presses of machine_checks.py
    out.append(dict(Name="head down over the chuck, from the center to the right-rear press", GantryX=(x0 - Around, x1 + Around),
                    GantryY=(max(0.0, y1 - Around), y0 + Around), SyringeB=syr, Lid=lid))
    for name, x, y, h, _ in st.HeadPlaces:
        gx, gy = Carriage(x, y)
        out.append(dict(Name="head down, " + name, GantryX=(gx - Around, gx + Around), GantryY=(max(0.0, gy - Around), gy + Around),
                        HeadZ=(0.0, Parts.RingFaceZ0 - h), SyringeB=syr))
    return out


# ------------------------------------------------------------------------------------------ bodies
class Body:
    """Something with a shape and a motion group. Chunks(u, t) gives [(bounding box as two corners, shape, inflate)] at the
    drawn pose of its carrier, at shape value u and lid angle t."""

    def __init__(self, name, group, pieces, need=0.0, on=(), route=None, inflate=0.0, axis=None, span=None, rate=0.0, make=None,
                 us=None, pivot=None, soft=()):
        self.Name, self.Group, self.Pieces, self.Need, self.On = name, group, pieces, need, on
        self.Route, self.Inflate, self.Axis, self.Span, self.Rate = route, inflate, axis, span, rate
        self.Make, self.Us, self.Pivot, self.Soft = make, us, pivot, soft
        self.Cache, self.Turned = {}, {}
        self.Reach = None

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
            pieces = self.Pieces if self.Make is None else self.Make(k)
            box = np.array([[s.BoundBox.XMin, s.BoundBox.YMin, s.BoundBox.ZMin, s.BoundBox.XMax, s.BoundBox.YMax, s.BoundBox.ZMax]
                            for s in pieces])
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
            out = []
            for s in pieces:
                c = s.copy()
                c.rotate(V(self.Pivot[0], self.Pivot[1], 0), V(0, 0, 1), -k)
                out.append(c)
            box = np.array([[s.BoundBox.XMin, s.BoundBox.YMin, s.BoundBox.ZMin, s.BoundBox.XMax, s.BoundBox.YMax, s.BoundBox.ZMax]
                            for s in out])
            box[:, :3] -= self.Inflate
            box[:, 3:] += self.Inflate
            self.Turned[k] = (box, out)
        return self.Turned[k]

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
    return Part.makePolygon([V(*map(float, p)) for p in pts])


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
            if cell not in out:
                out.append(cell)
        return [c for c in out if not any(o is not c and all(o[g][0] <= c[g][0] and o[g][1] >= c[g][1] for g in names) for o in out)]

    def Run(self, a, b, cap=Cap):
        """(gap, pose, evaluations, closed): gap is None when it is over cap everywhere."""
        coef, shape, turns, lidIsA = self.Vars(a, b)
        names = sorted(set(coef) | set(shape) | ({"Lid"} if turns else set()))
        best, where, n, tick = cap, None, 0, 0
        heap = []

        def Bound(cell):
            mid = {g: (v[0] + v[1]) / 2 for g, v in cell.items()}
            half = {g: (v[1] - v[0]) / 2 for g, v in cell.items()}
            grow, turnGrow = 0.0, 0.0
            ga = a.At(mid.get(AxisGroup.get(a.Axis), 0.0)) if a.Axis else a.At(0.0)
            gb = b.At(mid.get(AxisGroup.get(b.Axis), 0.0)) if b.Axis else b.At(0.0)
            for body in (a, b):
                if body.Axis:
                    g = AxisGroup[body.Axis]
                    grow += body.Spread(mid[g], half[g])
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
            e = spread + grow + turnGrow
            lo = B[None, :, :3] - (A[:, None, 3:] + shift + e)
            hi = (A[:, None, :3] + shift - e) - B[None, :, 3:]
            gap = np.linalg.norm(np.maximum(0.0, np.maximum(lo, hi)), axis=2)
            return gap, mid, half, shift, ga, gb, grow + turnGrow + float(np.linalg.norm(spread))

        def Exact(info):
            """The distance at the middle of the cell, over the pairs of pieces that can beat the best one so far."""
            gap, mid, half, shift, ga, gb, radius = info
            e = np.linalg.norm
            lo = np.maximum(gb[0][None, :, :3] - (ga[0][:, None, 3:] + shift), (ga[0][:, None, :3] + shift) - gb[0][None, :, 3:])
            now = e(np.maximum(0.0, lo), axis=2)
            order = np.dstack(np.unravel_index(np.argsort(now, axis=None), now.shape))[0]
            least, moved = max(best + radius, cap) + 1e-6, {}
            inf = a.Inflate + b.Inflate
            for i, j in order:
                if now[i, j] >= least:
                    break
                if i not in moved:
                    s = ga[1][i].copy()
                    s.translate(V(*map(float, shift)))
                    moved[i] = s
                d = moved[i].distToShape(gb[1][j])[0] - inf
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
            if low >= best - (Tol if names else 0.0):
                break
            n += 1
            if n > MaxEvals:
                return best, where, n, False
            d = Exact(info)
            if d < best:
                best, where = d, info[1]
                if d <= -(a.Inflate + b.Inflate) + 1e-6:       # the middle lines meet, or solids share volume: no need to go on
                    break
            lower = max(low, d - info[6])
            if not names or info[6] < 1e-6 or lower >= best - Tol:
                continue
            half = info[2]
            # split the variable that moves the parts most
            def Weight(g):
                w = float(np.linalg.norm(coef[g])) * half[g] if g in coef else 0.0
                w += sum(body.Rate * half[g] for body in shape.get(g, ()))
                return w + ((a if lidIsA else b).FarFromPivot() * math.radians(half[g]) if g == "Lid" and turns else 0.0)
            g = max(cell, key=Weight)
            lo, hi = cell[g]
            for part in ((lo, (lo + hi) / 2), ((lo + hi) / 2, hi)):
                c = dict(cell)
                c[g] = part
                i2 = Bound(c)
                l2 = max(float(i2[0].min()), lower - 0.0)
                if l2 < best - Tol:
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


def ModelBodies(st, pivot):
    out = []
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


def Ends(s):
    """The two end points of a stretch, one row per shape at each end of its axis."""
    shapes = [s.Shape(0.0)] if not s.Axis else [q for u in s.Span for q in ([s.Shape(u)] if s.Kind == "chain" else s.Shape(u))]
    return [p for q in shapes for p in (q[0], q[-1])]


def Joined(R):
    """Pairs of stretches that share an end, and that end: they meet there by design. {pair: point at the drawn pose}."""
    out, items = {}, list(R.Stretches.values())
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            hit = [(p + q) / 2 for p in Ends(a) for q in Ends(b) if np.linalg.norm(p - q) < 21.0]
            if hit:
                out[frozenset((a.Key, b.Key))] = hit
    return out


def JoinedAway(R, joined, reach=70.0):
    """Two fixed stretches of one carrier that share an end: their gap further than reach from it, where they are apart again.
    A bundle that splits runs together for a while, so a gap of 0 is allowed and an overlap over 2 is not."""
    out = []
    for pair, points in joined.items():
        a, b = (R.Stretches[k] for k in sorted(pair))
        if a.Kind != "fixed" or b.Kind != "fixed" or a.Group != b.Group:
            continue
        P, Q = Dense(a.Shape(0.0)), Dense(b.Shape(0.0))
        for c in points:
            P = P[np.linalg.norm(P - c, axis=1) > reach]
            Q = Q[np.linalg.norm(Q - c, axis=1) > reach]
        if len(P) and len(Q):
            gap = float(np.sqrt(((P[:, None] - Q[None]) ** 2).sum(2)).min()) - a.R - b.R
            out.append(dict(a=a.Key, b=b.Key, gap=round(gap, 2), need=-2.0, ok=gap >= -2.0, closed=True, tied=True, pose={}, evals=1,
                            soft=[]))
    return out


def Dense(P, n=4):
    return np.vstack([p + (q - p) * k / n for p, q in zip(P, P[1:]) for k in range(n)] + [P[-1:]])


def Need(a, b, search):
    """The gap a pair needs: a's rule where the two move against each other or a is free, less where both stand still."""
    coef, shape, turns, _ = search.Vars(a, b)
    if not coef and not shape and not turns:
        return min(a.Need, 1.0)
    return a.Need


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
            if frozenset((a.Name, b.Name)) in joined:
                continue
            tied = any(re.match(p, b.Name) for p in a.On) or any(re.match(p, a.Name) for p in b.On)
            first, second = (a, b) if a.Route or not b.Route else (b, a)
            out.append((first, second, tied))
    assert names
    return out


def CheckPair(search, a, b, tied, bracketShare):
    """One row, or None when the pair is clear of its need."""
    if tied and (b.Name.startswith("Route_") or a.Name.startswith("Route_") or b.Route):
        return None
    need = -1.5 if tied else Need(a, b, search)
    if not a.Route and need >= 0:
        coef, shape, turns, _ = search.Vars(a, b)
        if not coef and not shape and not turns:              # a bracket on its own carrier: only shared volume counts
            need = -0.01
    if tied and not a.Route:
        return None
    gap, pose, n, closed = search.Run(a, b, Cap if a.Route else 10.0)
    if gap is None:
        return None
    if need == -0.01 and gap <= 0.0:                         # touching is fine, sharing volume is not
        for p in a.At(0.0)[1]:
            for q in b.At(0.0)[1]:
                if p.BoundBox.intersect(q.BoundBox) and p.common(q).Volume > 1.0:
                    gap = -1.0
    ok = gap >= need - 1e-6 and closed
    return dict(a=a.Name, b=b.Name, gap=round(float(gap), 2), need=need, ok=bool(ok), closed=bool(closed), tied=bool(tied),
                pose={Letters.get(g, g): round(float(v), 1) for g, v in pose.items()}, evals=n, soft=b.Soft)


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

    # 1: a 2 mm pin meets a small cube of the head at one pose only (X 433, Y 77, Z 31)
    x, y, z = 433.0, 77.0, 31.0
    cube = Part.makeBox(2.0, 2.0, 2.0, V(500.0 - (x - d["GantryX"]), 100.0 + (y - d["GantryY"]), 700.0 + (z - d["HeadZ"])))
    a, b = Body("pin", "", [pin]), Body("cube", "HeadZ", [cube])
    g, p, n, _ = free.Run(a, b)
    Say("finds a clash at one pose", g is not None and g <= 0.0 and abs(p["GantryX"] - x) < 2.1 and abs(p["HeadZ"] - z) < 2.1,
        "gap %s at %s, %d steps" % (g, {k: round(v, 1) for k, v in p.items()}, n))
    # 2: a grid of 9 x 9 x 9 poses misses it
    miss = min(max(abs(gx - x), abs(gy - y), abs(gz - z)) for gx in np.linspace(*m.Range("GantryX"), 9)
               for gy in np.linspace(0, 200, 9) for gz in np.linspace(*m.Range("HeadZ"), 9))
    Say("the same clash is missed by 9 x 9 x 9 sampled poses", miss > 2.0, "nearest sampled pose is %.1f away" % miss)
    # 3: a known smallest gap: the same cube passes 7 over the pin
    c7 = cube.copy()
    c7.translate(V(0, 0, 9.0 + (m.Range("HeadZ")[1] - z)))
    g, p, n, _ = free.Run(a, Body("cube7", "HeadZ", [c7]))
    Say("gives a known gap of 7", g is not None and abs(g - 7.0) < 0.6, "gap %s" % g)
    # 4: a clash that only a forbidden pose reaches: X 100 with Y 120
    x, y = 100.0, 120.0
    c2 = Part.makeBox(2.0, 2.0, 300.0, V(500.0 - (x - d["GantryX"]), 100.0 + (y - d["GantryY"]), 550.0))
    e = Body("bar", "GantryX", [c2])
    g1, _, _, _ = free.Run(a, e)
    g2, _, _, _ = ruled.Run(a, e)
    Say("keeps to the allowed poses", g1 is not None and g1 <= 0.0 and g2 is None, "free %s, with the rules %s" % (g1, g2))
    # 5: a pin the lid's edge passes at half its swing
    piv = R.Lid["Pivot"]
    arm = Part.makeBox(2.0, 2.0, 2.0, V(piv[0] - 1.0, piv[1] - 201.0, 300.0))
    t = math.radians(-90.0 - 36.0)
    post = Part.makeCylinder(1.0, 20.0, V(piv[0] + 200.0 * math.cos(t), piv[1] + 200.0 * math.sin(t), 290.0))
    g, p, n, _ = free.Run(Body("post", "", [post]), Body("tip", "Lid", [arm], pivot=piv))
    Say("finds a clash in mid swing of the lid", g is not None and g <= 0.0 and abs(p["Lid"] - 36.0) < 1.5, "gap %s at %s" % (g, p))
    # 6: a pin inside the Z chain's arch that the arch reaches only near one Z
    s = R.Stretches["Z chain"]
    body = [q for q in RouteBodies(R, Parts, Mr, piv) if q.Name == "Z chain"][0]
    c = s.State(120.0)[0]
    mid = Parts.Pose["X"] + (R.ZChain["Mov"] + R.ZChain["Fix"]) / 2
    top = c + Mr.Chain["R"] + Mr.Chain["Ha"] / 2
    pin2 = Part.makeCylinder(0.5, 10.0, V(mid, R.ZChain["Y"], top - 1.0))
    g, p, n, _ = free.Run(body, Body("pin in the arch", "GantryX", [pin2]))
    Say("finds a chain's bend against a pin", g is not None and g <= 0.0, "gap %s at %s" % (g, p))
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
def SideBySide(R):
    """Fixed and loop stretches of motors and signals on the same carrier: length that runs closer than 30, and the least gap."""
    out = []
    its = [s for s in R.Stretches.values() if s.Kind != "chain" and s.Class in ("motor", "signal")]
    for a in its:
        for b in its:
            if a.Class != "motor" or b.Class != "signal" or a.Group != b.Group or (a.Axis or b.Axis) and a.Axis != b.Axis:
                continue
            P, Q = (s.Shape(0.0) if s.Kind == "fixed" else s.Shape(s.Us[0])[-1] for s in (a, b))
            P, Q = Dense(P, 6), Dense(Q, 6)
            d = np.sqrt(((P[:, None] - Q[None]) ** 2).sum(2)).min(1) - a.R - b.R
            step = np.r_[np.linalg.norm(np.diff(P, axis=0), axis=1), 0.0]
            near = float(step[d < 30.0].sum())
            if near > 60.0:
                out.append((a.Key, b.Key, near, float(d.min())))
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
          "over %g everywhere" % Cap if w is None else "%.1f (needs %.1f) to %s %s" % (w["gap"], w["need"], other, Pose(w["pose"]))))
        for b in s.Bad:
            P("       FAIL %s" % b)
    P("")
    P("Moving routes against the basin and the lid, smallest gap over all allowed poses")
    for name, a, b, gap, pose in near["rows"]:
        P("  %-20s to the %-6s %s" % (name, b, "over 150" if gap is None else "%.1f %s %s" % (gap, a, Pose(pose))))
    P("")
    fails = [r for r in rows if not r["ok"]]
    P("Walls and grommets the routes pass through")
    for s in R.Stretches.values():
        if s.Through:
            P("  %-24s %s" % (s.Key, ", ".join(t.replace("$", "").replace("(Upper|Lower) (side|front|back)", "wall") for t in s.Through)))
    P("  The notch in the enclosure's right rear corner baffle and the bulkhead P-AR are requests to the enclosure (issue 332)")
    P("")
    P("Pairs that miss their gap: %d" % len(fails))
    for r in sorted(fails, key=lambda r: r["gap"] - r["need"]):
        P("  FAIL %s to %s: %.1f, needs %.1f %s%s" % (r["a"], r["b"], r["gap"], r["need"], Pose(r["pose"]),
          "" if r["closed"] else " (search not finished)"))
    P("")
    P("Motor and signal bundles outside the chains, closer than 30 for more than 60")
    side = SideBySide(R)
    for a, b, length, gap in side:
        P("  %s along %s: %.0f long, %.1f apart at least" % (a, b, length, gap))
    if not side:
        P("  none")
    P("  Inside both chains they lie side by side with a divider between them, for the whole chain")
    P("")
    P("Runs")
    bad = {r[k] for r in fails for k in ("a", "b")} | {s.Key for s in R.Stretches.values() if s.Bad}
    verdicts = {}
    for run in R.Runs:
        hit = [k for k in run["Path"] if k in bad]
        v = "FAIL" if hit else "OPEN" if run["Open"] else "PASS"
        verdicts[run["Name"]] = v
        P("  %-4s %-28s %s, cut %.0f%s" % (v, run["Name"], Mr.Cables[run["Cable"]]["Name"], run["Cut"],
          (": " + "; ".join(hit)) if hit else (": " + "; ".join(run["Open"])) if run["Open"] else ""))
    P("")
    usb = sum(R.Stretches[k].Length for r in R.Runs if r["Cable"] == "USB" for k in r["Path"])
    P("Camera USB: %.0f of its %.0f limit used on the moving part" % (usb, Mr.UsbLimit))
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
            key = w.Mesh("p%04d" % k, it.Shape)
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
    model, routes = ModelBodies(st, pivot), RouteBodies(R, Parts, Mr, pivot)
    joined = Joined(R)
    pairs = PairList(model, routes, joined)
    def Written():
        return sorted(glob.glob(os.path.join(TmpDir, "share_*.json"))) if TmpDir else []

    shares = [] if Share else Written()
    k, n = (int(v) for v in Share.split("/")) if Share else (1, 1)
    if not shares:
        t1 = time.time()
        rows, basin = [], []
        for i, (a, b, tied) in enumerate(pairs):
            if i % n == k - 1:
                r = CheckPair(search, a, b, tied, None)
                if r:
                    rows.append(r)
        if k == 1:
            rows += JoinedAway(R, joined)
        for i, a in enumerate(q for q in routes if q.Route and (q.Route.Kind != "fixed" or q.Group)):
            if i % n != k - 1:
                continue
            for word, prefix in (("basin", "Spin_catch_basin"), ("lid", "Spin_lid_")):
                best = None
                for b in model:
                    if not b.Name.startswith(prefix) or b.Name.startswith("Spin_lid_bracket") or (a.Group == "Lid" and prefix == "Spin_lid_"):
                        continue
                    gap, pose, _, _ = search.Run(a, b, 150.0 if best is None else best[2])
                    if gap is not None and (best is None or gap < best[2]):
                        best = (b.Name, word, gap, {Letters.get(g, g): round(float(v), 1) for g, v in pose.items()})
                basin.append([a.Name] + (list(best) if best else ["", word, None, {}]))
        seconds, evals = time.time() - t1, search.Evals
        slow = sorted(rows, key=lambda r: -r["evals"])[:5]
        print("share %d/%d: %.0f s, %d steps; slowest %s" % (k, n, seconds, evals, [(r["a"], r["b"], r["evals"]) for r in slow]))
        if Share:
            os.makedirs(TmpDir, exist_ok=True)
            with open(os.path.join(TmpDir, "share_%d.json" % k), "w") as f:
                json.dump(dict(share=k, of=n, key=Key(R, pairs, regions), rows=rows, basin=basin, seconds=seconds, evals=evals), f)
            for r in sorted((r for r in rows if not r["ok"]), key=lambda r: r["gap"] - r["need"]):
                print("  FAIL %s to %s: %.1f, needs %.1f %s" % (r["a"], r["b"], r["gap"], r["need"], Pose(r["pose"])))
            done = [json.load(open(p)) for p in Written()]
            if sorted(d["share"] for d in done if d["of"] == n and d["key"] == Key(R, pairs, regions)) != list(range(1, n + 1)):
                return
            shares = Written()                             # the last share to finish goes on and writes the outputs
    if shares:
        data = [json.load(open(p)) for p in shares]
        want = {d["of"] for d in data}
        if len(want) != 1 or sorted(d["share"] for d in data) != list(range(1, want.pop() + 1)):
            raise SystemExit("the shares in %s are not a whole set" % TmpDir)
        if {d["key"] for d in data} != {Key(R, pairs, regions)}:
            raise SystemExit("the shares in %s belong to other routes: run them again" % TmpDir)
        rows = [r for d in data for r in d["rows"]]
        basin = [r for d in data for r in d["basin"]]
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


def Key(R, pairs, regions):
    """What the shares were computed for: a change in any route, bracket or part makes it another key."""
    import hashlib
    h = hashlib.sha1(repr(regions).encode())
    for s in R.Stretches.values():
        h.update(repr((s.Key, round(s.Length, 3), s.R, s.Need, s.On)).encode())
        P = s.Shape(s.Span[0]) if s.Axis else s.Shape(0.0)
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
