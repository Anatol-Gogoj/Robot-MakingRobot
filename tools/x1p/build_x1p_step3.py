# X1P step 3: checks the motor tower and writes its assembly and its motion page (issue 637, ADR-0046). Run headless:
#   freecadcmd tools/x1p/build_x1p_step3.py
# It writes CAD/19_x1p_tower/19-20_X1P_step3_v01_checks.txt, 19-20_X1P_step3_v01_assembly.step and
# docs/storage/X1P_STEP3_MOTION.md. When a check fails it writes nothing and ends with exit code 1. ASCII, mm.
#
# The whole run takes several minutes. It can be split:
#   X1P_ONLY=rest,own   runs only these sections and keeps their rows in the folder X1P_ROWS
#   X1P_ONLY=join       puts the kept rows together, checks that all come from these same scripts, and writes the files
#
# The checks are gaps and overlaps of the drawn shapes, at sampled places. They do not show that a printed part fits or
# that the tower works. Nothing of it was built.
import hashlib
import itertools
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App
import numpy as np
import Part

import x1p_geom as G
import x1p_step3_inputs as I
import x1p_step3_model as M
import x1p_step3_motion as Motion
import x1p_step3_screws as Screws

V, P = App.Vector, G.P
Stem = os.path.join(G.OutDir, "19-20_X1P_step3_v01")
Page = os.path.join(os.path.dirname(os.path.dirname(G.OutDir)), "docs", "storage", "X1P_STEP3_MOTION.md")
Head = os.path.join(os.path.dirname(G.OutDir), "20_gripper_b", "20-00_Gripper_B_head_v01_assembly.step")
Sources = ("x1p_geom", "x1p_cassette_b", "x1p_step3_inputs", "x1p_step3_model", "x1p_step3_screws", "build_x1p_step3")
Shown = 1.5  # a gap this much over its rule or less gets a row


class Report:
    def __init__(self):
        self.Lines, self.Bad = [], []

    def __call__(self, text):
        self.Lines.append(text)

    def Row(self, name, value, need, note=""):
        ok = value >= need - 1e-6
        shown = (name, round(value, 2) + 0.0, need, "ok" if ok else "SHORT", note)
        self.Lines.append(("%-98s %8.2f  (want %.2f)  %s  %s" % shown).rstrip())
        if not ok:
            self.Bad.append(name)

    def Zero(self, name, volume):
        """An overlap in mm3 that must be zero."""
        ok = volume <= 1e-3
        self.Lines.append("%-98s %8.2f  (want 0)     %s" % (name, volume + 0.0, "ok" if ok else "SHORT"))
        if not ok:
            self.Bad.append(name)

    def True_(self, name, ok, note=""):
        self.Lines.append(("%-98s %-8s %s" % (name, "ok" if ok else "SHORT", note)).rstrip())
        if not ok:
            self.Bad.append(name)


# ---------------------------------------------------------------- gaps
class Body:
    """A shape with the boxes of its faces, so that a gap is measured only between faces that can be the nearest."""

    def __init__(self, shape):
        self.Shape, self.Faces = shape, shape.Faces
        bb = [f.BoundBox for f in self.Faces]
        self.Lo = np.array([[b.XMin, b.YMin, b.ZMin] for b in bb])
        self.Hi = np.array([[b.XMax, b.YMax, b.ZMax] for b in bb])
        self.Min, self.Max = self.Lo.min(axis=0), self.Hi.max(axis=0)


def Apart(aLo, aHi, bLo, bHi):
    """Gap of boxes along the axis that separates them most; negative when they overlap."""
    return np.maximum(aLo - bHi, bLo - aHi).max(axis=-1)


def Near(a, moveA, b, moveB, limit):
    """The least gap of two bodies, each moved by its vector, or limit when it is not smaller."""
    d = np.array(moveA, float) - np.array(moveB, float)
    if Apart(a.Min + d, a.Max + d, b.Min, b.Max) >= limit:
        return limit
    ia = np.nonzero(Apart(a.Lo + d, a.Hi + d, b.Min, b.Max) < limit)[0]
    ib = np.nonzero(Apart(b.Lo, b.Hi, a.Min + d, a.Max + d) < limit)[0]
    if not len(ia) or not len(ib):
        return limit
    pairs = Apart((a.Lo[ia] + d)[:, None], (a.Hi[ia] + d)[:, None], b.Lo[ib][None], b.Hi[ib][None]) < limit
    ia, ib = ia[pairs.any(axis=1)], ib[pairs.any(axis=0)]
    if not len(ia) or not len(ib):
        return limit
    ca = Part.makeCompound([a.Faces[i] for i in ia])
    ca.Placement = App.Placement(V(*d), App.Rotation())
    return min(limit, ca.distToShape(Part.makeCompound([b.Faces[i] for i in ib]))[0])


class Gaps:
    """The least gap of each pair over all places of a motion. Rule(a, b) gives the gap a pair needs, or None when the two
    touch or fit into each other on purpose."""

    def __init__(self, rule):
        self.Rule, self.Best = rule, {}

    def Try(self, nameA, a, moveA, nameB, b, moveB, where):
        need = self.Rule(nameA, nameB)
        if need is None:
            return
        old = self.Best.get((nameA, nameB))
        limit = old[0] if old else need + Shown
        g = Near(a, moveA, b, moveB, limit)
        if g < limit:
            self.Best[(nameA, nameB)] = (g, need, where)

    def Rows(self, rep, title):
        rows = {}
        for (a, b), (g, need, where) in self.Best.items():
            key = (Plain(a), Plain(b))  # sixteen slots of the same kind get one row
            if key not in rows or g < rows[key][0]:
                rows[key] = (g, need, where)
        rep("   %d pairs came nearer than their rule + %.1f" % (len(rows), Shown))
        for (a, b), (g, need, where) in sorted(rows.items(), key=lambda t: t[1][0] - t[1][1]):
            rep.Row("%s: %s to %s" % (title, a, b), g, need, where)


def Plain(name):
    return "stored set" if name.startswith("stored set") else name


Home, Full = M.SeatHome, M.SeatB
Off = dict(
    fixed=lambda zf, sb: (0, 0, 0),
    elevator=lambda zf, sb: (0, 0, zf),
    fork=lambda zf, sb: (0, sb, zf),
    pinion=lambda zf, sb: (0, 0, zf),
)


def Bodies(sb=Home):
    """{name: (group, body)}; the pinions stand as they do with the fork at sb."""
    out = {}
    for n, p in M.Parts().items():
        out[n] = (p["group"], Body(M.Place(p, 0.0, sb) if p["group"] == "pinion" else p["shape"]))
    return out


def Has(name, *words):
    return any(w in name for w in words)


LeverMost = 3.0  # mm3: more than this is not a pressed lever any more


def IsSet(name):
    return name in ("carried set", "own set over it") or name.startswith("stored set")


# pairs that touch or slide on each other by design; their overlap is checked at rest and at the ends of the motions
Mates = {
    ("elevator rail block", "elevator rail"),
    ("elevator nut", "elevator screw"),
    ("bushing LM8UU", "far rod"),
}
# parts that pass each other nearer than 1.0 on purpose, each with its own least gap
Close = {
    ("nut yoke", "drive top"): (0.0, "the lower hard stop"),
    ("elevator rail block", "elevator post cap"): (
        0.5,
        "side by side at the upper stop, and both stay in place along X",
    ),
    ("deck", "elevator post cap"): (0.0, "the upper hard stop"),
}


def RuleTravel(a, b):
    if (a, b) in Mates or (a, b) in Close or (a, b) == ("nut yoke", "home switch"):  # section 6 has the switch
        return None
    return 2.0 if IsSet(a) or IsSet(b) else 1.0


def Heights(z0, z1, step):
    n = max(1, int(math.ceil((z1 - z0) / step - 1e-9)))
    return [z0 + (z1 - z0) * i / n for i in range(n + 1)]


# ---------------------------------------------------------------- sections
Ceiling = 351.4  # nothing of the tower may reach higher, at any height of the deck: the head can pass over with a set


def HighPoints():
    """(h, name) of the highest fixed and the highest moving point, screws and cables included, the deck at its upper
    hard stop."""
    parts, groups = M.Parts(), ("elevator", "fork", "pinion")
    fixed = [(p["shape"].BoundBox.ZMax, n) for n, p in parts.items() if p["group"] == "fixed"]
    fixed += [(s.BoundBox.ZMax, "screw: " + n) for n, s in Screws.Solids("fixed")]
    move = [(M.Place(p, M.ZHigh, Home).BoundBox.ZMax, n) for n, p in parts.items() if p["group"] in groups]
    move += [(s.BoundBox.ZMax + M.ZHigh, "screw: " + n) for g in groups for n, s in Screws.Solids(g)]
    move += [(M.CarriedSet(Home, M.ZHigh).BoundBox.ZMax, "a set on the fork")]
    move += [(M.Loop(M.ZHigh, k).BoundBox.ZMax, "moving cable") for k in (0, 1)]
    return max(fixed), max(move)


def RingAtZ0():
    """The lowest that the head's ring face can hang at Z 0: by calculation, or lower if the taped value is lower."""
    return min(I.RingFaceAtZ0Range[0], I.Get("RingFaceAtZ0"))


def Highest(rep):
    points = HighPoints()
    lowest, highest = I.RingFaceAtZ0Range
    text = "the head's ring face at Z 0 (%.0f) lies in its calculated range, %.0f to %.0f"
    rep.True_(text % (I.Get("RingFaceAtZ0"), lowest, highest), lowest <= I.Get("RingFaceAtZ0") <= highest)
    for title, what in zip(("fixed", "moving, deck at its upper hard stop"), points):
        rep("   highest point, %s: %s, %.2f" % (title, what[1], what[0]))
        rep.Row("%.1f over the highest point, %s" % (Ceiling, title), Ceiling - what[0], 0.0)
    under = RingAtZ0() - (M.RingOverFork - P["hT"])
    text = "a set held by the head at Z 0 (underside %.1f or higher) over the highest point" % under
    rep.Row(text, under - max(points)[0], 10.0)


def Sizes(rep):
    rep("1. Heights and strokes")
    rep("   slot 1: a mask's underside rests at %.2f; %d slots, pitch %.1f" % (M.Z0, M.Slots, M.Pitch))
    rep("   fork underside: slot n going in %.2f + %.1f (n - 1), lifted %.1f higher" % (M.ZIn(1), M.Pitch, M.Lift))
    rep("   handover %.2f, head's ring face %.2f; home %.2f" % (M.ZHand, I.Get("RingFace"), M.ZHome))
    rep("   hard stops %.2f and %.2f; the fork's at y %.1f and %.1f" % (M.ZLow, M.ZHigh, M.StopB, M.StopRear))
    rep.Row("lower hard stop under the elevator's home", M.ZHome - M.ZLow, 2.0)
    rep.Row("home under slot 1's height", M.ZIn(1) - M.ZHome, 1.0)
    rep.Row("upper hard stop over the handover", M.ZHigh - M.ZHand, 2.0)
    rep.Row("handover over the last slot, lifted", M.ZHand - M.ZUp(M.Slots), 2.0)
    Highest(rep)
    a, d = M.Along()
    belt = 2 * d + M.PulT * 2
    rep.Row(
        "elevator belt: length %.1f, a closed loop of 158 within the motor's slots" % belt,
        1.5 - abs(158 - belt) / 2,
        0.0,
    )
    rep("   straight parts of the drive: %.2f between the axes" % d)
    now, teeth = M.ForkBeltLength()
    rep("   fork belt: %.1f long as drawn, %.1f teeth of the motor's pulley in the belt" % (now, teeth))
    room = min(280 - M.ForkBeltLength(-4.0)[0], M.ForkBeltLength(4.0)[0] - 280)
    rep.Row("fork belt: a closed loop of 280 within the motor's slots, to the nearer end", room, 3.0)
    short = M.BlockZ[1] - (M.BlockZ[0])
    low, high = M.ZLow + M.BlockZ[0], M.ZHigh + M.BlockZ[1]
    rep.Row("rail block (%.1f long) on the rail at the lower stop" % short, low - M.RailZ[0], 0.0)
    rep.Row("rail block on the rail at the upper stop", M.RailZ[1] - high, 0.0)
    rep.Row("screw's end over the nut at the upper stop", M.ScrewZ[1] - (M.ZHigh + M.NutLow + I.Get("NutLen")), 5.0)
    end = M.MotorFace - I.Get("ShaftLen")
    rep.Row("elevator motor's shaft, 1 too short: past its pulley's set screw", 5.3 - 1.25 - end - 1.0, 0.5)
    rep.Row("elevator motor's shaft, 1 too long: over the tray's floor", end - 1.0 - 1.2, 0.1)
    pocket, plan = M.DrivePocket(1.2, 10.0), M.DrivePlan(0.0, 10.0)
    wall = min(f.distToShape(pocket)[0] for f in plan.Faces if f.BoundBox.ZLength > 5.0)
    rep.Row("drive tray: thinnest wall between the belt's pocket and the outside", wall, 1.2)
    rep.Row("bushing on the rod at the upper stop", M.RodZ[1] - (M.ZHigh + M.BushZ[1]), 5.0)


def Rest(rep):
    rep("\n2. Overlaps at rest, mm3. Only the pressed levers of the three switches may overlap")
    parts = M.Parts()
    poses = [("elevator home", M.ZHome, Home, True), ("handover", M.ZHand, Home, True)]
    poses += [("slot 1, lifted", M.ZUp(1), Full, True), ("lower stop", M.ZLow, Home, False)]
    poses += [("upper stop", M.ZHigh, Home, False)]
    done = set()
    for title, zf, sb, carried in poses:
        world = {n: (p["group"], M.Place(p, zf, sb)) for n, p in parts.items()}
        if carried:
            world["carried set"] = ("fork", M.CarriedSet(sb, zf))
        boxes = {n: s.BoundBox for n, (g, s) in world.items()}
        total, found = 0, 0
        for a, b in itertools.combinations(world, 2):
            still = {world[a][0], world[b][0]} in ({"fixed"}, {"elevator"}, {"fork"})
            if still and (a, b) in done:
                continue
            done.add((a, b))
            if not boxes[a].intersect(boxes[b]):
                continue
            total += 1
            v = world[a][1].common(world[b][1]).Volume
            if v < 1e-3:
                continue
            lever = a == "fork right rail" and b.startswith("fork switch") or (a, b) == ("nut yoke", "home switch")
            if lever and v < LeverMost:
                rep("   %s: %s presses %s by %.2f mm3, as it must" % (title, a, b, v))
            else:
                found += 1
                rep.Zero("%s: %s and %s" % (title, a, b), v)
        rep.True_("%s: %d pairs with touching boxes, %d overlaps" % (title, total, found), found == 0)
    # the stored sets: they rest on the combs and touch nothing else
    rack = {n: p["shape"] for n, p in parts.items() if n.startswith(("cassette", "base", "far rod"))}
    for k in (1, 8, M.Slots):
        s = M.StoredSet(k)
        for n, r in rack.items():
            v = s.common(r).Volume if s.BoundBox.intersect(r.BoundBox) else 0.0
            if n.startswith("cassette comb"):
                rep.Zero("set in slot %d and %s" % (k, n), v)
                rep.Row("   it rests on it", 0.05 - s.distToShape(r)[0], 0.0)
            elif v > 1e-3 or s.distToShape(r)[0] < 1.0:
                rep.Row("set in slot %d to %s" % (k, n), s.distToShape(r)[0], 1.0)
    for side in ("left", "right"):
        low = G.Moved(parts["cassette top tie"]["shape"], 0, 0, -0.1).common(parts["cassette comb " + side]["shape"])
        rep.True_("the rack's top tie stands on the %s comb" % side, low.Volume > 1.0, "%.1f mm3 at 0.1" % low.Volume)


def Travel(rep, lo, hi, part):
    rep("\n3%s. Elevator from %.2f to %.2f, fork home with a set, a set in every slot of rack B" % (part, lo, hi))
    world = Bodies()
    riders = {n: (g, b) for n, (g, b) in world.items() if g != "fixed"}
    still = {n: b for n, (g, b) in world.items() if g == "fixed"}
    one = Body(M.Set())
    riders["carried set"] = ("fork", one)
    gaps = Gaps(RuleTravel)
    for zf in Heights(lo, hi, 2.0):
        for n, (g, a) in riders.items():
            at = (M.Xc, Home, zf + P["hT"]) if n == "carried set" else Off[g](zf, Home)
            for m, b in still.items():
                gaps.Try(n, a, at, m, b, (0, 0, 0), "h %.1f" % zf)
            for k in range(1, M.Slots + 1):
                gaps.Try(n, a, at, "stored set %d" % k, one, (M.Xc, Full, M.Z0 + M.Pitch * (k - 1)), "h %.1f" % zf)
    gaps.Rows(rep, "elevator")
    for (a, b), (need, why) in Close.items():
        z = [zf for zf in (M.ZLow, M.ZHome, M.ZHand, M.ZHigh) if lo - 0.01 <= zf <= hi + 0.01]
        g = min(Near(world[a][1], (0, 0, zf), world[b][1], (0, 0, 0), 9.0) for zf in z)
        rep.Row("elevator: %s to %s" % (a, b), g, need, why)


def RuleRack(a, b):
    if IsSet(a):
        return 1.5 if Has(b, "cassette comb") else 2.0  # its tabs rise 2.8 over their rests, past pins 1.2 high
    if b == "own set over it":
        return 1.9  # the pegs; the height chain has it
    return 2.0 if IsSet(b) else 1.0


def Rack(rep, slots, part):
    rep(
        "\n4%s. Fork into rack B, slots %d to %d, empty going in and with the set coming out"
        % (part, slots[0], slots[-1])
    )
    world = Bodies()
    fork = {n: b for n, (g, b) in world.items() if g == "fork"}
    still = {n: b for n, (g, b) in world.items() if g == "fixed"}
    one = Body(M.Set())
    gaps = Gaps(RuleRack)
    for k in slots:
        ys = Heights(Full, Home + 5.0, 4.0 if k in (1, M.Slots) else 17.0)
        for state, zf in (("empty", M.ZIn(k)), ("lifted", M.ZUp(k))):
            for sb in ys:
                where = "slot %d %s, y %.1f" % (k, state, sb)
                movers = [(n, a, (0, sb, zf)) for n, a in fork.items()]
                if state == "lifted":
                    movers.append(("carried set", one, (M.Xc, sb, zf + P["hT"])))
                for n, a, at in movers:
                    for m, b in still.items():
                        gaps.Try(n, a, at, m, b, (0, 0, 0), where)
                    for j in range(max(1, k - 1), min(M.Slots, k + 1) + 1):
                        if j == k and state == "lifted":
                            continue
                        name = "stored set" if j != k else "own set over it"
                        gaps.Try(n, a, at, name, one, (M.Xc, Full, M.Z0 + M.Pitch * (j - 1)), where)
        for zf in Heights(M.ZIn(k), M.ZUp(k), 1.5):
            for n, a in fork.items():
                for m, b in still.items():
                    gaps.Try(n, a, (0, Full, zf), m, b, (0, 0, 0), "slot %d, lifting" % k)
    gaps.Rows(rep, "rack B")


def RuleOwn(a, b):
    if a == "carried set":
        if b in ("fork left rail", "fork right rail", "mask sensor beam"):
            return None
        return 1.0 if Has(b, "link bar") else 2.0
    if Has(a, "rail") and (b == "deck" or Has(b, "wire", "pinion 1", "pinion 2")):
        return None
    if a == "fork right rail" and Has(b, "fork switch"):
        return None
    if b == "mask sensor emitter":
        return 0.9  # so that a housing 0.5 higher than drawn still stays 0.4 below the link bars
    return 0.4


def Own(rep):
    rep(
        "\n5. Fork and carried set over their own deck, from the front hard stop to 5 behind home, and the rear hard stop"
    )
    world = Bodies()
    fork = {n: b for n, (g, b) in world.items() if g == "fork"}
    deck = {n: b for n, (g, b) in world.items() if g in ("elevator", "pinion")}
    gaps = Gaps(RuleOwn)
    one = Body(M.Set())
    for sb in Heights(M.StopB, Home + 5.0, 2.5):
        for m, b in deck.items():
            for n, a in fork.items():
                gaps.Try(n, a, (0, sb, 0), m, b, (0, 0, 0), "y %.1f" % sb)
            gaps.Try("carried set", one, (M.Xc, sb, P["hT"]), m, b, (0, 0, 0), "y %.1f" % sb)
    for m, b in fork.items():
        gaps.Try("carried set", one, (M.Xc, 0, P["hT"]), m, b, (0, 0, 0), "")
    gaps.Rows(rep, "own deck")
    rep(
        "   a set lies 1.0 over the link bars' ends, in the rails' pockets, where they are screwed: accepted, they never"
    )
    rep("   move against it. Over the rest of the bars it is 2.0.")
    parts = M.Parts()

    def RuleBelt(a, b):
        if Has(b, "pinion 1", "pinion 2", "fork motor pulley"):
            return None
        return 0.8 if b == "deck" else 1.0  # the lane beside the pinions, where the belt lies on their wheels

    belt = Gaps(RuleBelt)
    for m, b in deck.items():
        if m != "fork belt":
            belt.Try("fork belt", deck["fork belt"], (0, 0, 0), m, b, (0, 0, 0), "")
    belt.Rows(rep, "deck")
    worst = {}
    for sb in Heights(M.StopB, Home + 5.0, 9.0):
        for n in ("fork left rail", "fork right rail"):
            s = M.Place(parts[n], 0.0, sb)
            for m in ("deck", "pinion 1", "pinion 2") + tuple(k for k in parts if k.startswith("deck wire")):
                v = s.common(M.Place(parts[m], 0.0, sb)).Volume
                worst[(n, Plain(m))] = max(worst.get((n, Plain(m)), 0.0), v)
    for (n, m), v in worst.items():
        rep.Zero("over that way: %s in %s" % (n, m), v)
    v = M.CarriedSet(0.0, 0.0).common(
        Part.makeCompound([parts["fork left rail"]["shape"], parts["fork right rail"]["shape"]])
    )
    rep.Zero("a set on the fork, the pegs in its holes", v.Volume)
    StopCheck(rep, parts)


def StopCheck(rep, parts):
    rail, deck = parts["fork right rail"], parts["deck"]["shape"]
    for title, y, d in (("full depth", M.StopB, -1), ("rear", M.StopRear, 1)):
        free = M.Place(rail, 0.0, y - 0.02 * d).common(deck).Volume
        hit = M.Place(rail, 0.0, y + 0.3 * d).common(deck).Volume
        rep.True_(
            "fork's hard stop, %s: free at y %.2f, hits 0.3 later" % (title, y),
            free < 1e-3 < 0.2 < hit,
            "%.2f mm3" % hit,
        )


def Nose():
    """What presses a fork switch's lever: the height of its nose under the right rail's channel, for the place u."""
    web, r = M.WebZ, 1.3  # nose radius, D2F data sheet
    u0, u1 = M.StripU

    def Under(u):
        if u < u0 or u > u1:
            return 9.0
        z = web
        z = max(z, M.RampTop - (u - u0)) if u < u0 + M.RampTop - web else z
        z = max(z, M.RampTop - (u1 - u)) if u > u1 - M.RampTop + web else z
        for a, b in M.Pads:
            z = min(z, max(0.0, a - u, u - b))
        return z

    us = np.arange(u0 - 25.0, u1 + 25.0, 0.02)
    under = np.array([Under(u) for u in us])
    k = int(round(r / 0.02))
    xs = np.arange(-k, k + 1) * 0.02
    lift = r - np.sqrt(np.maximum(0.0, r * r - xs * xs))
    nose = np.min([np.roll(under, -int(i)) + li for i, li in zip(range(-k, k + 1), lift)], axis=0)
    return lambda u: nose[np.clip(np.round((u - us[0]) / 0.02).astype(int), 0, len(us) - 1)]


def Closed(at, n, err, way):
    """Fork places and whether switch n is closed there, for a move to the rear (way 1) or to the front (-1). err is how
    much too high the switch is set. The lever opens 0.45 later than it closes, D2F data sheet."""
    sb = np.arange(M.StopB, M.StopRear, 0.02)
    z, on, state = at(M.SwitchY[n] - sb), np.zeros(len(sb), bool), False
    for i in range(len(sb)) if way > 0 else range(len(sb) - 1, -1, -1):
        state = True if z[i] <= M.SetZ + err else False if z[i] >= M.SetZ + err + 0.45 else state
        on[i] = state
    return sb, on


def Spans(sb, on):
    edge = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    return [(float(sb[a]), float(sb[b - 1])) for a, b in zip(edge[::2], edge[1::2])]


def HomePlaces(err=0.0):
    """Heights of the fork at which the home switch closes on the way down and opens on the way up, and whether the tongue
    still holds it at the lower hard stop. err is how much too far to the right the switch is set. The lever's nose lies
    against the left side of the yoke, whose outline is cut from the model."""
    yoke, r = M.Yoke(), M.NoseR
    zs = np.arange(-56.0, -40.0, 0.05)
    left = np.full(len(zs), 1e3)
    for i, z in enumerate(zs):
        hit = Part.makeLine(V(370.0, 185.0, z), V(420.0, 185.0, z)).common(yoke)
        if hit.Length > 0:
            left[i] = hit.BoundBox.XMin
    ds = np.arange(-26, 27) * 0.05
    bow = np.sqrt(np.maximum(0.0, r * r - ds * ds))

    def Tip(zf):
        """How far to the right the nose's tip can stand."""
        at = np.interp(M.HomeNoseZ + ds - zf, zs, left)
        return float(np.min(at - bow)) + r

    point = M.TongX + M.SetZ + err  # the tip's place at which the switch operates; it lets go 0.45 farther out
    way = np.arange(M.ZLow, M.ZHome + 6.0, 0.01)
    tips = np.array([Tip(zf) for zf in way])
    shut, open_ = np.flatnonzero(tips <= point), np.flatnonzero(tips >= point + 0.45)
    return (
        float(way[shut[-1]]),
        float(way[open_[open_ > shut[-1]][0]]),
        bool(shut[0] == 0 and len(shut) == shut[-1] + 1),
    )


def HomeSwitchTrack(rep):
    for err in (0.0, 0.2, -0.2):
        shut, open_, held = HomePlaces(err)
        rep.True_(
            "elevator's home switch set %+.1f: it closes on the way down at h %.2f and opens on the way up at %.2f"
            % (err, shut, open_),
            held and abs(shut - M.ZHome) < 0.3 and open_ < M.ZIn(1) - 0.5,
            "closed down to the hard stop at %.2f" % M.ZLow,
        )
    case = Body(G.Box(M.HomeX - 1.5, M.HomeX + 5.0, 182.1, 187.9, M.HomeNoseZ - 2.5, M.HomeNoseZ + 10.2))
    yoke, room = Body(M.Yoke()), 9.0
    for zf in Heights(M.ZLow, M.ZHome + 40.0, 0.5):
        room = min(room, Near(yoke, (0, 0, zf), case, (0, 0, 0), room))
    rep.Row("the home switch's case to the yoke that passes it", room, 1.0)


def SwitchPlaces():
    """The switches as drawn, for a move to the rear: what the motion page says."""
    at = Nose()
    sb, a = Closed(at, "A", 0.0, 1)
    _, b = Closed(at, "B", 0.0, 1)
    there = lambda on: next(s for s in Spans(sb, on) if s[0] <= Home <= s[1])
    home = HomePlaces()
    _, into = Closed(at, "B", 0.0, -1)
    out = dict(A=Spans(sb, a), B=Spans(sb, b), both=there(a & b), aOpen=there(a)[1], bOpen=there(b)[1])
    out.update(bInto=next(s for s in Spans(sb, into) if s[0] <= Full <= s[1])[1], aBack=there(a)[0])
    return dict(out, homeShut=home[0], homeOpen=home[1])


def SwitchTrack(rep):
    rep("\n6. The three switches. The noses of the fork's two follow the channel under the right rail")
    at = Nose()
    text = lambda spans: ", ".join("%.1f to %.1f" % s for s in spans) or "never"
    limit = Home + 5.0  # rack A is off: the fork never goes farther to the rear
    for eB, eA in ((0.0, 0.0), (0.2, 0.2), (-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2)):
        for way in (1, -1):
            sb, b = Closed(at, "B", eB, way)
            _, a = Closed(at, "A", eA, way)
            both = [s for s in Spans(sb, a & b) if s[0] < limit]
            title = "B set %+.1f, A %+.1f, moving %s" % (eB, eA, "to the rear" if way > 0 else "to the front")
            ok = len(both) == 1 and both[0][0] < Home < both[0][1] and both[0][0] > Home - 4.0
            full = np.argmin(abs(sb - Full))
            ok = ok and b[full] and not a[full]
            if way > 0:
                openA = [s for s in Spans(sb, a) if s[0] <= Home <= s[1]]
                openB = [s for s in Spans(sb, b) if s[0] <= Home <= s[1]]
                ok = ok and openA and openB and openA[0][1] < openB[0][1] - 0.2
            rep.True_("%s: both closed %s; at full depth only B" % (title, text(both)), bool(ok))
    HomeSwitchTrack(rep)
    p = SwitchPlaces()
    rep("   as drawn, moving to the rear: A closed %s; B closed %s" % (text(p["A"]), text(p["B"])))
    rep(
        "   the exact point is where A opens on a slow move to the rear: y %.2f; B opens at %.2f"
        % (p["aOpen"], p["bOpen"])
    )


def Sensor(rep):
    rep("\n7. The mask sensor's beam")
    parts = M.Parts()
    a, b = V(M.Xc + M.BeamFrom[0], M.BeamY, M.BeamFrom[1]), V(M.Xc + M.BeamTo[0], M.BeamY, M.BeamTo[1])
    ys, zs = (-1.0, -0.5, 0.0, 0.5, 1.0), (-0.8, -0.4, 0.0, 0.4, 0.8)
    moving = [p for n, p in parts.items() if p["group"] != "fixed" and not n.startswith("mask sensor")]
    atHome = [M.Place(p, 0.0, Home) for p in moving]
    atFull = [M.Place(p, 0.0, Full) for p in moving]
    # title, what stands in the beam, its least way through it, and whether the beam must be cut
    cases = (
        ("fork home, empty", atHome, 0.05, False),
        ("fork at full depth in rack B, empty", atFull, 0.05, False),
        ("fork at full depth with a set, so there it always says free", [M.CarriedSet(Full, 0.0)], 0.05, False),
        ("fork home with a bare mask", [M.CarriedSet(Home, 0.0, M.Mask())], 1.0, True),
        ("fork home with a set", [M.CarriedSet(Home, 0.0, M.Set())], 1.0, True),
    )

    def Ways(rays, shapes):
        """The length of each ray inside the shapes."""
        out = []
        for ray in rays:
            near = [s for s in shapes if s.BoundBox.intersect(ray.BoundBox)]
            out.append(sum(ray.common(s).Length for s in near))
        return out

    def Rays(da, db):
        """The beam as 25 rays, its emitter da and its receiver db higher than drawn."""
        return [Part.makeLine(a.add(V(0, y, z + da)), b.add(V(0, y, z + db))) for y in ys for z in zs]

    rays = Rays(0.0, 0.0)
    for title, shapes, least, cut in cases:
        ways = Ways(rays, shapes)
        n = sum(w > least for w in ways)
        note = "thinnest %.1f" % min(ways) if cut else ""
        rep.True_("%s: %d of %d rays blocked" % (title, n, len(rays)), n == (len(rays) if cut else 0), note)
    wrong = []
    for da, db in itertools.product((-0.5, 0.0, 0.5), repeat=2):
        rays = Rays(da, db)
        for title, shapes, least, cut in cases:
            n = sum(w > least for w in Ways(rays, shapes))
            if n != (len(rays) if cut else 0):
                wrong.append("emitter %+.1f, receiver %+.1f: %s" % (da, db, title))
    text = "the same five with the emitter and the receiver each 0.5 lower, as drawn or 0.5 higher, all nine ways"
    rep.True_(text, not wrong, "; ".join(wrong))
    crossing = a.add(b.sub(a).multiply((P["hT"] - M.BeamFrom[1]) / (M.BeamTo[1] - M.BeamFrom[1])))
    far = math.hypot(crossing.x - M.Xc, crossing.y - Home)
    rep.Row("the beam meets the mask's underside this far from its center, outside every opening", far, 38.0)
    Foil(rep, a, b)


def Foil(rep, a, b):
    """The place of a piece of foil on top of the mask's right rear tab, for a print that lets infrared through."""
    (x0, x1), (y0, y1) = M.FoilX, M.FoilY
    tab = M.Mask().common(G.Box(x0, x1, y0, y1, -1.0, 9.0)).BoundBox
    size = "%.1f to %.1f to the right, %.1f to %.1f to the rear of its center" % (x0, x1, y0, y1)
    rep("   foil on top of the mask's right rear tab, %s, %.1f over its underside" % (size, tab.ZMax))
    rep.True_("the tab is there under all of the foil", tab.XLength > x1 - x0 - 0.01 and tab.YLength > y1 - y0 - 0.01)

    def Piece(y, under):
        z = under + tab.ZMax
        return Body(G.Box(M.Xc + x0, M.Xc + x1, y + y0, y + y1, z, z + M.FoilT))

    at = a.add(b.sub(a).multiply((P["hT"] + tab.ZMax - a.z) / (b.z - a.z)))  # here the beam leaves the tab
    spread = 0.8 / M.BeamSlope
    rep.Row("beam inside the foil, along X", min(at.x - M.Xc - x0, x1 - at.x + M.Xc) - spread, 0.5)
    rep.Row("beam inside the foil, along y", min(at.y - Home - y0, y1 - at.y + Home) - 1.0, 0.5)
    world = {n: (g, s) for n, (g, s) in Bodies().items() if g != "fixed" or n.startswith("cassette")}
    own = Body(G.Moved(M.Cartridge(), M.Xc, 0, P["hT"]))
    for title, y in (("at home", Home), ("at full depth", Full)):
        piece = Piece(y, P["hT"])
        gaps = [(Near(piece, (0, 0, 0), s, Off[g](0.0, y), 6.0), n) for n, (g, s) in world.items() if g != "fixed"]
        gaps += [(Near(piece, (0, 0, 0), own, (0, y, 0), 6.0), "its own cartridge")]
        rep.Row("foil on the fork's mask %s to the nearest part" % title, min(gaps)[0], 1.0, min(gaps)[1])
    rest = Piece(Full, M.Z0 + M.Pitch)
    gaps = [(Near(rest, (0, 0, 0), s, (0, 0, 0), 6.0), n) for n, (g, s) in world.items() if g == "fixed"]
    gaps += [(Near(rest, (0, 0, 0), Body(M.StoredSet(3)), (0, 0, 0), 6.0), "the set over it")]
    for y in Heights(Full, Home, 6.0):  # the fork passes over this mask on its way to the next slot
        gaps += [(Near(rest, (0, 0, 0), s, Off[g](M.ZIn(3), y), 6.0), n) for n, (g, s) in world.items() if g == "fork"]
    rep.Row("foil on a stored mask to the comb, the set over it and the fork over it", min(gaps)[0], 1.0, min(gaps)[1])


def HeadParts():
    """The public Gripper-B head, turned into the tower's frame: its axis at 0, 0 and its ring face at 0."""
    import Import

    doc = App.newDocument("Head")
    Import.insert(Head, doc.Name)
    out = {}
    for o in doc.Objects:
        if o.TypeId != "Part::Feature" or not o.Shape.Solids or o.Label.startswith("M3"):
            continue
        s = o.Shape.copy()
        if s.BoundBox.ZMin > 60.0:
            continue
        s.rotate(V(0, 0, 0), V(0, 0, 1), 180.0)  # the designer's +x is machine -X, +y is toward the front
        out[o.Label] = Body(s)
    App.closeDocument(doc.Name)
    return out


def FeetTo(head, what, drop):
    """How far the head's feet go down until they meet a body, in steps of 0.1."""
    for k in range(int(drop * 10) + 1):
        for n in ("Foot_A", "Foot_B"):
            if Near(head[n], (0, 0, -0.1 * k), what, (0, 0, 0), 0.02) < 0.01:
                return 0.1 * k
    return drop


def HeadCheck(rep):
    rep("\n8. Gripper-B at the handover, from its public assembly (ring with fingers, feet, legs, pad, body)")
    head = HeadParts()
    world = Bodies()
    ring = I.Get("RingFace")
    drop = 14.25  # the feet's whole way down

    def Rule(a, b):
        return 1.5 if Has(b, "fork") and not Has(b, "motor", "switch") else 2.0

    onSet = FeetTo(head, Body(G.Moved(M.Set(), 0, 0, P["hT"] - M.RingOverFork)), drop)
    fork = [p["shape"] for n, p in M.Parts().items() if p["group"] == "fork"]
    empty = FeetTo(head, Body(G.Moved(Part.makeCompound(fork), -M.Xc, 0, -M.RingOverFork)), drop)
    rep("   the feet meet a set on the fork after %.1f of their way of %.2f" % (onSet, drop))
    rep("   without a set they would meet the fork after %.1f: they may go down only on a set" % empty)
    for title, feet in (("feet up", 0.0), ("feet down on the set", onSet)):
        gaps = Gaps(Rule)
        for up in [0.0] if feet else Heights(0.0, 40.0, 4.0):
            for n, a in head.items():
                down = feet if Has(n, "Foot", "Rod_", "Piston") else 0.0
                for m, (g, b) in world.items():
                    where = "ring face %.1f" % (ring + up)
                    gaps.Try(n, a, (M.Xc, Home, ring + up - down), m, b, Off[g](M.ZHand, Home), where)
        gaps.Rows(rep, "head, " + title)
    # the ring gives way by up to 2.1: then the rest of the head hangs that much lower over the same mask
    gaps = Gaps(Rule)
    for n, a in head.items():
        for m, (g, b) in world.items():
            if not Has(n, "Ring", "Finger"):
                gaps.Try(n, a, (M.Xc, Home, ring - 2.1), m, b, Off[g](M.ZHand, Home), "ring raised 2.1")
    gaps.Rows(rep, "head, ring raised")
    # the head lifts a set straight up from the fork
    gaps, one = Gaps(lambda a, b: 2.0), Body(M.Set())
    for up in Heights(0.0, 40.0, 2.0):
        for m, (g, b) in world.items():
            if g != "fork" or up > 9.0:
                gaps.Try(
                    "set on the head",
                    one,
                    (M.Xc, Home, M.ZHand + P["hT"] + up),
                    m,
                    b,
                    Off[g](M.ZHand, Home),
                    "%.0f up" % up,
                )
    gaps.Rows(rep, "the head takes a set")
    top = M.Mask().common(G.Box(*M.FoilX, *M.FoilY, -1.0, 9.0)).BoundBox.ZMax + P["hT"] - M.RingOverFork
    foil = Body(G.Box(*M.FoilX, *M.FoilY, top, top + M.FoilT))
    gaps = [
        (Near(foil, (0, 0, 0), s, (0, 0, -onSet if Has(n, "Foot", "Rod_", "Piston") else 0.0), 6.0), n)
        for n, s in head.items()
    ]
    rep.Row("foil on the mask's right rear tab to the head on the set, feet down", min(gaps)[0], 1.0, min(gaps)[1])
    low = min(b.Min[2] for b in head.values())
    ring0 = RingAtZ0()
    for title, (top, _) in zip(("fixed", "moving"), HighPoints()):
        text = "head at Z 0 (ring face %.0f or higher): its lowest part over the highest %s point" % (ring0, title)
        rep.Row(text, ring0 + low - top, 10.0)
        rep.Row("the same with the feet down, %s" % title, ring0 + min(low, 0.5 - drop) - top, 2.0)


def Cables(rep):
    rep("\n9. The two moving cables, %.1f thick, bent at %.1f" % (I.Get("CableD"), (M.CableX[1] - M.CableX[0]) / 2))
    rep.Row("bend radius of the loop", (M.CableX[1] - M.CableX[0]) / 2, I.Get("CableR"))
    world = Bodies()
    gaps = Gaps(lambda a, b: None if b == "cable clamp" else 1.0)
    low = 999.0
    for zf in Heights(M.ZLow, M.ZHigh, 16.0):
        low = min(low, M.LoopPath(zf)[0] - M.LoopPath(zf)[2] - I.Get("CableD") / 2)
        for k in (0, 1):
            loop, top = Body(M.Loop(zf, k)), M.LoopPath(zf)[1]
            free = Body(
                M.Loop(zf, k).cut(G.Box(0, M.CableX[0] + 9, 0, 500, top - 8.0, 999))
            )  # below its tie on the deck
            for m, (g, b) in world.items():
                if m == "deck":
                    gaps.Try("moving cable", free, (0, 0, 0), m, b, Off[g](zf, Home), "h %.1f" % zf)
                    continue
                gaps.Try("moving cable", loop, (0, 0, 0), m, b, Off[g](zf, Home), "h %.1f" % zf)
    gaps.Rows(rep, "loop")
    rep.Row("lowest point of the loop over the bench", low, 1.0)
    rep("   each moving cable hangs %.0f long between its two ties" % M.LoopPath(M.ZLow)[3])
    rep.Row("between the two cables", M.CableY[1] - M.CableY[0] - I.Get("CableD"), 2.0)
    x0, x1, y0, y1, high = M.PlugRoom
    room = G.Box(M.Xc + x0, M.Xc + x1, y0, y1, M.FT, M.FT + high)
    still = [p["shape"] for p in M.Parts().values() if p["group"] in ("elevator", "pinion")]
    still += [s for _, s in Screws.Solids("elevator")]
    title = "room for the cables' plugs on the deck, %.0f x %.0f x %.0f high: overlap" % (x1 - x0, y1 - y0, high)
    rep.Zero(title, sum(room.common(s).Volume for s in still if s.BoundBox.intersect(room.BoundBox)))
    fork, plug = [b for g, b in world.values() if g == "fork"], Body(room)
    strokes = Heights(M.StopB, M.StopRear, 4.0)
    least = min(Near(plug, (0, 0, 0), b, Off["fork"](0.0, y), 6.0) for b in fork for y in strokes)
    rep.Row("the fork over these plugs, whole stroke (6 or more counts as 6)", least, 1.0)
    # the way of the cores, 6 thick, from the plugs through the window and along the deck to the arm
    way = [V(M.Xc + x, y, (M.Window[2] + M.Window[3]) / 2) for x, y in M.CoreWay]
    cores = [Part.makeCylinder(3.0, b.sub(a).Length, a, b.sub(a)) for a, b in zip(way, way[1:])]
    cores = Part.makeCompound(cores + [Part.makeSphere(3.0, p) for p in way[1:-1]])
    rep.Zero(
        "the cores' way from the plugs to the arm: overlap with the deck and its parts",
        sum(cores.common(s).Volume for s in still),
    )
    tall = cores.BoundBox
    sweep = Body(G.Box(M.Xc + 62.7, tall.XMax, tall.YMin, tall.YMax, tall.ZMin + M.ZLow, tall.ZMax + M.ZHigh))
    least = min(Near(sweep, (0, 0, 0), b, (0, 0, 0), 6.0) for g, b in world.values() if g == "fixed")
    rep.Row("the cores beside the deck to everything fixed, whole travel (6 or more counts as 6)", least, 1.0)
    legs = M.CableLegs()
    rep("   finished length from these plugs to the lowest socket: %.0f" % sum(legs))
    rep(
        "      deck %.0f, loop %.0f, clamp %.0f, bend and way down to the socket %.0f; only the loop is drawn as a cable"
        % legs
    )


# what stands beside the tower, in the machine's own X: x0, x1, y0, y1, h0, h1
Lid = (177.0, 418.0, 277.0, 519.0, 284.0, 337.0)
RightEdge = 697.0
RearLine = 330.0


def LiftOut(rep):
    """The loaded rack goes straight up and out, its two hold-down screws removed, with the deck at the handover."""
    world, down = Bodies(), ("cassette pin", "cassette seat", "cassette stub")
    out = {n: b for n, (g, b) in world.items() if n.startswith("cassette") and not n.startswith(down)}
    out.update({"stored set %d" % k: Body(M.StoredSet(k)) for k in range(1, M.Slots + 1)})
    rest = {n: (b, Off[g](M.ZHand, Home)) for n, (g, b) in world.items() if n not in out}
    rest.update({n: (Body(G.Box(*b)), (0, 0, 0)) for n, b in M.Gantry.items()})
    gaps = Gaps(lambda a, b: None if a == "cassette foot" and b.startswith(down) else 1.0)
    for up in [0.0, 1.0, 2.0] + Heights(3.0, 360.0, 3.0):
        for a, s in out.items():
            for b, (t, at) in rest.items():
                gaps.Try(a, s, (0, 0, up), b, t, at, "%.0f up" % up)
    gaps.Rows(rep, "the rack lifts out")
    parts, most = M.Parts(), 0.0
    for up in Heights(0.0, 12.0, 1.0):
        foot = G.Moved(parts["cassette foot"]["shape"], 0, 0, up)
        most = max([most] + [foot.common(p["shape"]).Volume for n, p in parts.items() if n.startswith(down)])
    rep.Zero("the rack's foot leaves its pins, seat and stubs without a catch", most)


def BehindHome(rep):
    """A hand can push the fork behind home, up to its rear hard stop: nothing may stand in that way, at any height."""
    world = Bodies()
    fork = {n: b for n, (g, b) in world.items() if g == "fork"}
    fork["carried set"] = Body(M.CarriedSet(0.0, 0.0))
    for place, dx in M.Places.items():
        still = {n: b for n, (g, b) in world.items() if g == "fixed"}
        still.update({n: Body(G.Box(*b).translated(V(-dx, 0, 0))) for n, b in M.Gantry.items()})
        if dx:
            still["parked lid"] = Body(G.Box(*Lid).translated(V(-dx, 0, 0)))
        gaps = Gaps(lambda a, b: 2.0 if a == "carried set" else 1.0)
        for zf in Heights(M.ZLow, M.ZHigh, 4.0):
            for sb in Heights(Home, M.StopRear, 8.0):
                for a, s in fork.items():
                    for b, t in still.items():
                        gaps.Try(a, s, (0, sb, zf), b, t, (0, 0, 0), "h %.0f, y %.0f" % (zf, sb))
        gaps.Rows(rep, "%s place, fork behind home" % place)


def Ways(rep):
    rep("\n10b. The rack straight up and out, and the fork behind home")
    LiftOut(rep)
    BehindHome(rep)


def PlacesCheck(rep):
    rep("\n10. The two places: the same parts, only the base slides")
    parts = M.Parts()
    lid = Body(G.Box(*Lid))
    frame = {n: Body(G.Box(*b)) for n, b in M.Gantry.items()}
    tight = {}
    for place, dx in M.Places.items():
        rep("   %s place: tower X %.1f to %.1f, handover X %.2f" % (place, 253.1 + dx, 508.0 + dx, M.Xc + dx))
        near = 60.0
        for n, p in parts.items():
            b = Body(p["shape"])
            for zf, sb in ((M.ZHand, Home), (M.ZHigh, Home), (M.ZLow, Home)) if p["group"] != "fixed" else ((0, 0),):
                at = np.array(Off[p["group"]](zf, sb), float)
                if p["group"] == "pinion":
                    at = np.array((M.Xc + P["pinX"], p["y"], zf), float)
                if dx:
                    near = min(near, Near(b, at + (dx, 0, 0), lid, (0, 0, 0), near))
                for m, f in frame.items():
                    if m == "gantry rear lower member" and n.startswith("strap") or n.startswith("strap front"):
                        continue
                    g = Near(b, at + (dx, 0, 0), f, (0, 0, 0), 3.0)
                    if g < tight.get((n, m), 3.0):
                        tight[(n, m)] = g
        if dx:
            rep.Row("%s place: to the parked lid" % place, near, 10.0)
    rest = {("far rod top tie", "gantry front middle bar")}
    for (n, m), g in sorted(tight.items(), key=lambda t: t[1]):
        if (n, m) in rest:
            rep("   %s stands on the %s" % (n, m))
        else:
            rep.Row("%s to the %s" % (n, m), g, 1.0)
    right = max((p["shape"].BoundBox.XMax, n) for n, p in parts.items() if p["group"] != "pinion")
    rep("   farthest right: %s, X %.1f at the first place" % (right[1], right[0] + M.Places["first"]))
    rep.Row("first place: inside the right edge at X %.0f" % RightEdge, RightEdge - right[0] - M.Places["first"], 0.0)
    world = Bodies()
    room = 99.0
    for z in M.SocketZ:
        plug = Body(M.CylY(10.0, 198.0, 258.0, 500.0, z))
        for zf in Heights(M.ZLow, M.ZHigh, 16.0):
            for n, (g, b) in world.items():
                if n != "socket holder":
                    room = min(room, Near(plug, (0, 0, 0), b, Off[g](zf, Home), room))
    rep.Row("a plug on each socket (20 thick, 60 long toward the front): room around it", room, 2.0)
    behind = [n for n, p in parts.items() if p["shape"].BoundBox.YMax > RearLine + 1e-6 and p["group"] == "fixed"]
    allowed = {"base left rail", "base right rail", "strap rear left", "strap rear right"}
    rep.True_(
        "behind y %.0f only the base's side rails and their straps" % RearLine,
        set(behind) <= allowed,
        ", ".join(behind),
    )


def Chain(rep):
    """Worst case: every error at its bound and all in the bad direction. The terms are X1P's, their sources in the text."""
    rep("\n11. Worst-case height chain for a fork with a set between two stored sets")
    for rh in (10.0, 20.0):
        perHumid = 0.001 / 10.0 * rh  # cast acrylic: 0.1 % per 10 % of relative humidity (Acrylite GP 1235E sheet)
        up, alu, printed = 326.2 - 205.2, 205.2 - 62.0, 42.0  # comb over its screw, aluminum bar, printed foot and seat
        heat = 10.0 * (up * 60e-6 + alu * 11e-6 + printed * 68e-6)  # 10 degC, each against the steel screw
        both = dict(
            find_height=0.10,
            home_switch=0.10,
            park_check=M.ParkCheck,
            fork=0.23 + I.Get("TiltRight"),
            tooth=I.Get("CombLine"),
        )
        both.update(
            left_right_combs=0.10, heat=heat, humidity=(up + printed) * perHumid, put_back=I.Get("PutBack"), screw=0.05
        )
        low = sum(both.values()) + 0.20 + 0.10  # a mask below printed high, a fork printed thick
        own = sum(both.values()) + 0.05 + 0.05  # a tab's underside, a tooth's sag
        gap = SetBelow()
        rep("   %d %% change of humidity: errors %.2f to the set below, %.2f under the own mask" % (rh, low, own))
        rep.Row("   the fork's underside over the set below: %.2f drawn, left" % gap, gap - low, 0.0)
        rep(
            "      the rule for bare masks wants 1.00 left here%s"
            % ("; with a set it is not met" if gap - low < 1.0 else "")
        )
        rep.Row(
            "   pegs under the own mask when the fork goes in: %.2f drawn, left" % (M.Clear - P["hT"] - 1.0),
            M.Clear - P["hT"] - 1.0 - own,
            0.0,
        )


def SetBelow():
    """Least height between the fork's underside and the set in the slot below, over the plan they share."""
    parts = M.Parts()
    fork = [Body(p["shape"]) for n, p in parts.items() if p["group"] == "fork"]
    one = Body(M.Set())
    return min(Near(f, (0, Full, M.ZIn(2)), one, (M.Xc, Full, M.Z0), 9.0) for f in fork)


def Control(rep):
    rep("\n12. Counter-test: a clash made on purpose must be found")
    parts = M.Parts()
    deck, foot = parts["deck"]["shape"], parts["elevator post"]["shape"]
    v = G.Moved(deck, 20.0, 0, M.ZHand).common(foot).Volume
    rep.True_("deck moved 20 to the right: overlap with the elevator post", v > 1.0, "%.0f mm3 found" % v)
    a, b = Body(deck), Body(foot)
    free, hit = Near(a, (0, 0, 200.0), b, (0, 0, 0), 30.0), Near(a, (20.0, 0, 200.0), b, (0, 0, 0), 30.0)
    rep.True_("the gap measure sees it: %.2f as drawn, %.2f moved" % (free, hit), free > 0.5 and hit < 1e-6)
    one = Body(M.Set())
    comb = Body(parts["cassette comb left"]["shape"])
    g = Near(one, (M.Xc, Full, M.ZIn(8) + P["hT"]), comb, (0, 0, 0), 9.0)
    rep.True_("a set carried in at the empty fork's height hits the comb", g < 1e-6, "%.2f" % g)


def ScrewCheck(rep):
    rep("\n13. Every screw: seat, way in, thread")
    rows = {}
    for n, ok, text in Screws.Check():
        rows.setdefault((n, ok, text), [0])[0] += 1
    for (n, ok, text), (k,) in rows.items():
        rep.True_("%d x %s" % (k, n), ok, text)
    rep("   hardware:")
    for what, (n, use) in sorted(Screws.Counts().items()):
        rep("   %3d  %-28s %s" % (n, what, ", ".join(use)))


def ScrewBodies():
    out = {g: [(n, Body(s)) for n, s in Screws.Solids(g)] for g in ("elevator", "fork", "fixed")}
    return Bodies(), out


def ScrewsElevator(rep):
    rep("\n14a. Heads, tips and nuts along the elevator's way")

    def Rule(a, b):
        if (a, b) == ("screw: elevator nut", "elevator screw"):
            return 0.8  # both turn about the same axis: a corner of an M3 nut, the flat is farther
        return 2.0 if IsSet(a) or IsSet(b) else 1.0

    world, mine = ScrewBodies()
    one, gaps = Body(M.Set()), Gaps(Rule)
    fixed = [(m, b) for m, (g, b) in world.items() if g == "fixed"] + [("screw: " + m, b) for m, b in mine["fixed"]]
    fixed = [(m, b, (0, 0, 0)) for m, b in fixed]
    fixed += [("stored set %d" % k, one, (M.Xc, Full, M.Z0 + M.Pitch * (k - 1))) for k in range(1, M.Slots + 1)]
    moving = [("screw: " + n, a, g) for g in ("elevator", "fork") for n, a in mine[g]]
    for zf in Heights(M.ZLow, M.ZHigh, 8.0):
        where = "h %.1f" % zf
        for n, a, g in moving:
            for m, b, at in fixed:
                gaps.Try(n, a, Off[g](zf, Home), m, b, at, where)
        for m, (g, a) in world.items():
            if g != "fixed":
                for n, b in mine["fixed"]:
                    gaps.Try(m, a, Off[g](zf, Home), "screw: " + n, b, (0, 0, 0), where)
    gaps.Rows(rep, "elevator")


def ScrewsDeck(rep):
    rep("\n14b. Heads, tips and nuts along the fork's way over its deck")

    def Rule(a, b):
        if a.startswith("screw: link bar") and b == "deck":
            return 0.15  # they are sunk in the rails, which glide on the deck
        return 2.0 if IsSet(a) else 0.4

    world, mine = ScrewBodies()
    one, gaps = Body(M.Set()), Gaps(Rule)
    fork = [(m, b) for m, (g, b) in world.items() if g == "fork"]
    deck = [(m, b) for m, (g, b) in world.items() if g in ("elevator", "pinion")]
    for sb in Heights(M.StopB, Home + 5.0, 4.0):
        where = "y %.1f" % sb
        for n, b in mine["elevator"]:
            for m, a in fork:
                gaps.Try(m, a, (0, sb, 0), "screw: " + n, b, (0, 0, 0), where)
            gaps.Try("carried set", one, (M.Xc, sb, P["hT"]), "screw: " + n, b, (0, 0, 0), where)
        for n, a in mine["fork"]:
            for m, b in deck:
                gaps.Try("screw: " + n, a, (0, sb, 0), m, b, (0, 0, 0), where)
    gaps.Rows(rep, "own deck")


def ScrewsRack(rep):
    rep("\n14c. The fork's screws in rack B, slots 1, 2 and %d" % M.Slots)
    world, mine = ScrewBodies()
    gaps = Gaps(lambda a, b: 1.0)
    fixed = [(m, b) for m, (g, b) in world.items() if g == "fixed"] + [("screw: " + m, b) for m, b in mine["fixed"]]
    for k in (1, 2, M.Slots):
        for zf in (M.ZIn(k), M.ZUp(k)):
            for sb in Heights(Full, Home, 8.0):
                for n, a in mine["fork"]:
                    for m, b in fixed:
                        gaps.Try("screw: " + n, a, (0, sb, zf), m, b, (0, 0, 0), "slot %d, y %.1f" % (k, sb))
    gaps.Rows(rep, "rack B")


Middle = 200.0
Sections = {
    "sizes": Sizes,
    "rest": Rest,
    "travel1": lambda rep: Travel(rep, M.ZLow, Middle, "a"),
    "travel2": lambda rep: Travel(rep, Middle, M.ZHigh, "b"),
    "rack1": lambda rep: Rack(rep, range(1, 9), "a"),
    "rack2": lambda rep: Rack(rep, range(9, 17), "b"),
    "own": Own,
    "switches": SwitchTrack,
    "sensor": Sensor,
    "head": HeadCheck,
    "cables": Cables,
    "places": PlacesCheck,
    "ways": Ways,
    "chain": Chain,
    "control": Control,
    "screws": ScrewCheck,
    "screws1": ScrewsElevator,
    "screws2": ScrewsDeck,
    "screws3": ScrewsRack,
}


def Stamp():
    h = hashlib.sha256()
    for n in Sources:
        with open(os.path.join(G.Here, n + ".py"), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def ExportAssembly(path):
    """The tower at its final place, at the handover with a set on the fork. Sets stand only in slots 1, 2 and 16: with all
    16 the file is three times as large."""
    import Import

    doc = App.newDocument("X1P_step3")
    out = []

    def Add(name, shape):
        o = doc.addObject("Part::Feature", "Part")
        o.Label, o.Shape = name, shape
        out.append(o)

    for n, p in M.Parts().items():
        Add(n, M.Place(p, M.ZHand, Home))
    Add("set on the fork", M.CarriedSet(Home, M.ZHand))
    for k in (1, 2, M.Slots):
        Add("set in slot %d" % k, M.StoredSet(k))
    doc.recompute()
    Import.export(out, path)


def Main():
    only = [n for n in os.environ.get("X1P_ONLY", "").split(",") if n]
    rows = os.environ.get("X1P_ROWS", "")
    mark = Stamp()
    lines, bad = [], []
    if only == ["join"]:
        for n in Sections:
            with open(os.path.join(rows, n + ".txt"), encoding="ascii") as f:
                first, count, *body = f.read().split("\n")
            if first != mark:
                print("the rows of '%s' come from other scripts: run it again" % n)
                return 1
            k = int(count)
            bad += body[:k]
            lines += body[k:-1]
    else:
        for n in only or Sections:
            rep = Report()
            Sections[n](rep)
            lines += rep.Lines
            bad += rep.Bad
            if rows:
                os.makedirs(rows, exist_ok=True)
                with open(os.path.join(rows, n + ".txt"), "w", encoding="ascii", newline="\n") as f:
                    f.write("\n".join([mark, str(len(rep.Bad))] + rep.Bad + rep.Lines) + "\n")
    lines.append("\n" + ("ALL OK" if not bad else "SHORT: " + "; ".join(bad)))
    text = "\n".join(lines) + "\n"
    print(text)
    if bad:
        print("checks failed: nothing written")
        return 1
    if only and only != ["join"]:
        return 0
    os.makedirs(G.OutDir, exist_ok=True)
    with open(Stem + "_checks.txt", "w", encoding="ascii", newline="\n") as f:
        f.write(text)
    with open(Page, "w", encoding="ascii", newline="\n") as f:
        f.write(Motion.Page(SwitchPlaces()))
    ExportAssembly(Stem + "_assembly.step")
    return 0


G.Run(Main)
