# Checks the gaps of the X1 forklift storage tower's concept along whole movements, not only at the fixed positions of
# tools/build_x1_tower.py (issue 534, ADR-0040). Same model: tools/x1_tower_model.py.
#
# Method. One part moves along a straight line past another. A gap changes by at most the distance moved, so between two
# positions L apart with gaps d0 and d1 it never drops below (d0 + d1 - L) / 2. The travel is split until that bound
# proves the needed gap, less Slack, over the whole line. No swept solid is built, so the shape of the parts does not
# matter. Parts are first cropped to what lies near the other part's path; nothing cropped away can come closer.
# Thirteen cases with known answers test the method first.
#
# Every part is at its nominal size and place. Not covered: the fork sliding in its own shoes and on its pinions, and
# the deck on its own rail, rod and screw.
#
# Run with FreeCAD's console:  freecadcmd tools/check_x1_tower_motion.py     (about 20 minutes)
# It writes CAD/19_x1_tower/19-00_X1_tower_v01_motion_checks.txt when every movement passes, and nothing otherwise.

import heapq
import math
import os
import sys

import FreeCAD
import Part

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)
import x1_tower_interface as I
import x1_tower_model as M

V = FreeCAD.Vector
X = I.X1
OutPath = os.path.join(os.path.dirname(Here), "CAD", "19_x1_tower", "19-00_X1_tower_v01_motion_checks.txt")
Tol, Slack, MostSteps = 0.01, 0.05, 20000
Lines, Fails, Count = [], [], [0]


def Say(text=""):
    Lines.append(text)
    print(text)
    sys.stdout.flush()


def LeastGap(a, b, path, enough=None):
    """(least gap found, proven lower bound, where on the path 0..1) of a moving along path past b."""
    length = path.Length
    Gap = lambda t: M.At(a, *(path * t)).distToShape(b)[0]
    g0, g1 = Gap(0.0), Gap(1.0)
    best, where = min((g0, 0.0), (g1, 1.0))
    heap, proven, steps = [((g0 + g1 - length) / 2, 0.0, 1.0, g0, g1)], math.inf, 2
    while heap:
        bound, t0, t1, d0, d1 = heap[0]
        if best <= 1e-6 or bound >= best - Tol:
            break
        if enough is not None and bound >= enough and best >= enough:
            break                              # the heap is ordered: every other stretch is at least this far
        heapq.heappop(heap)
        tm = (t0 + t1) / 2
        dm = Gap(tm)
        steps += 1
        if dm < best:
            best, where = dm, tm
        half = length * (tm - t0)
        heapq.heappush(heap, ((d0 + dm - half) / 2, t0, tm, d0, dm))
        heapq.heappush(heap, ((dm + d1 - half) / 2, tm, t1, dm, d1))
        if steps > MostSteps:
            break
    if heap:
        proven = heap[0][0]
    return best, max(0.0, min(best, proven)), where


def Overlap(a, b, path, where):
    """Largest common volume at 61 positions along the path and at 21 about the place given."""
    places = [k / 60.0 for k in range(61)] + [min(1.0, max(0.0, where + 0.002 * k)) for k in range(-10, 11)]
    moved = (M.At(a, *(path * t)) for t in places)
    return max([abs(m.common(b).Volume) for m in moved if m.BoundBox.intersect(b.BoundBox)] or [0.0])


def Known():
    """Parts lifting 240 past a box, a pin or a ball, with the gap and the clash worked out by hand."""
    up = V(0, 0, 240)
    cup = Part.makeBox(20, 20, 10, V(-10, -10, 0)).cut(Part.makeCylinder(4.15, 5))
    drilled = Part.makeBox(20, 20, 10, V(-10, -10, 0)).cut(Part.makeCylinder(2, 20, V(-10, 0, 5), V(1, 0, 0)))
    ball = Part.makeSphere(4)
    Cube = lambda a, b, c, *p: Part.makeBox(a, b, c, V(*p))

    def Lying(deg=0):
        c = Part.makeCylinder(3, 20, V(-10, 0, 0), V(1, 0, 0))
        c.rotate(V(0, 0, 0), V(1, 0, 0), deg)
        return c

    rows = (("a cup lifting off the pin it sits on", cup, Part.makeCylinder(4, 100, V(0, 0, -95)), 0.0, False),
            ("a box in the way of a block", cup, Cube(5, 5, 5, 0, 0, 100), 0.0, True),
            ("a box in the way of a lying cylinder", Lying(), Cube(5, 5, 5, 0, -2.5, 100), 0.0, True),
            ("a box 2 beside a lying cylinder", Lying(), Cube(5, 5, 5, 0, 5, 100), 2.0, False),
            ("a box half in the way of it", Lying(), Cube(5, 5, 5, 0, 0.5, 100), 0.0, True),
            ("a box 2 off its other side", Lying(), Cube(5, 5, 5, 0, -10, 100), 2.0, False),
            ("a wide box over it", Lying(), Cube(60, 60, 5, -30, -30, 100), 0.0, True),
            ("a box 1.5 beside a ball", ball, Cube(2, 2, 2, 5.5, -1, 100), 1.5, False),
            ("a box 2 off, the cylinder's seam at 90 deg", Lying(90), Cube(5, 5, 5, 0, 5, 100), 2.0, False),
            ("a box 2 off, its seam at 37 deg", Lying(37), Cube(5, 5, 5, 0, 5, 100), 2.0, False),
            ("a box 2 off the other side, seam at 90 deg", Lying(90), Cube(5, 5, 5, 0, -10, 100), 2.0, False),
            ("a box in the way of a ball", ball, Cube(2, 2, 2, -1, -1, 100), 0.0, True),
            ("a box in the way of a drilled block", drilled, Cube(2, 2, 2, -1, -1, 100), 0.0, True))
    for what, a, b, gap, clash in rows:
        found, proven, where = LeastGap(a, b, up)
        volume = Overlap(a, b, up, where) if found < 1e-6 else 0.0
        ok = abs(found - gap) <= Tol and proven >= gap - 2 * Tol and (volume > 0.01) == clash
        if not ok:
            Fails.append(what)
        Say("  %-4s %-46s gap %.2f%s" % ("ok" if ok else "FAIL", what, found, ", clash" if volume > 0.01 else ""))


def Swept(box, path):
    b = FreeCAD.BoundBox(box)
    b.add(box.XMin + path.x, box.YMin + path.y, box.ZMin + path.z)
    b.add(box.XMax + path.x, box.YMax + path.y, box.ZMax + path.z)
    return b


def Apart(a, b):
    """Distance between two boxes."""
    return math.sqrt(sum(max(0.0, lo2 - hi1, lo1 - hi2) ** 2 for lo1, hi1, lo2, hi2 in (
        (a.XMin, a.XMax, b.XMin, b.XMax), (a.YMin, a.YMax, b.YMin, b.YMax), (a.ZMin, a.ZMax, b.ZMin, b.ZMax))))


def Cropped(shape, box, margin):
    return shape.common(M.Box(box.XMin - margin, box.XMax + margin, box.YMin - margin, box.YMax + margin,
                              box.ZMin - margin, box.ZMax + margin))


def Move(what, movers, fixed, path, need):
    """Every mover along the path past every fixed part must keep the need."""
    Count[0] += 1
    results = []
    for nameA, a in movers.items():
        sweep = Swept(a.BoundBox, path)
        for nameB, b in fixed.items():
            if Apart(sweep, b.BoundBox) >= need + 1.0:
                continue                       # the boxes alone prove it
            nearB = Cropped(b, sweep, need + 1.0)
            nearA = Cropped(a, Swept(b.BoundBox, path * -1.0), need + 1.0)
            if not nearA.Solids or not nearB.Solids:
                continue
            found, proven, where = LeastGap(nearA, nearB, path, need - Slack)
            results.append((found, proven, nameA, nameB, where))
    if not results:
        Say("  ok   %-62s needs %.2f: more than %.2f everywhere" % (what, need, need + 1.0))
        return
    found, _, nameA, nameB, where = min(results)
    proven = min(r[1] for r in results)
    ok = found >= need - 1e-4 and proven >= need - Slack - 1e-6
    if not ok:
        Fails.append(what)
    Say("  %-4s %-62s needs %.2f: least found %.3f (%s to %s at %.0f %%), nowhere under %.3f" % (
        "ok" if ok else "FAIL", what, need, found, nameA, nameB, 100 * where, proven))


def Named(prefix, shapes):
    return {"%s%d" % (prefix, k + 1): s for k, s in enumerate(shapes)}


def Blades(fork, deck):
    return dict(zip(("LobeBlade", "PlainBlade"), M.BladesAt(fork, deck)))


def DeckAt(deck, names=None):
    return {"Deck" + n: s for n, s in M.DeckAt(deck, names).items()}


def Surroundings():
    """Everything fixed beside the masks and combs: the lifts' real solids, both cartridge stacks full."""
    return dict(M.Fixed, **M.RackTies())


def PickFrom(rack, i):
    """One pick: the empty fork in, the deck's step up, and the mask out over the deck."""
    m, need, n = M.Motion, M.Design["Need"], M.Motion.Counts[rack]
    z, yRack, yPass, lift = m.SlotZ(rack, i), m.MaskY[rack], X["PassY"], M.Design["Lift"]
    low, high, home, reach = m.Insert(z), m.Lifted(z), m.ForkAt(yPass, rack), m.ForkAt(yRack, rack)
    Say(" %s, slot %d of %d (mask bottom %.1f)" % ("cassette B" if rack == "B" else "rack A", i + 1, n, z))
    other = "A" if rack == "B" else "B"
    near = {"Mask%s%02d" % (rack, j + 1): M.SlotMask(rack, j) for j in (i - 1, i + 1) if 0 <= j < n}
    above = {k: s for k, s in near.items() if s.BoundBox.ZMin > z}
    far = {"Mask%s%02d" % (other, j + 1): M.SlotMask(other, j) for j in range(m.Counts[other])
           if abs(m.SlotZ(other, j) - z) < 14.0}
    own, nextTeeth = Named("OwnTooth", M.CombTeeth(rack, [i])), Named("NextTooth", M.CombTeeth(rack, [i - 1, i + 1]))
    around, combs = Surroundings(), {"Comb" + s: M.Comb(rack, s) for s in ("Lobe", "Plain")}
    fork, reachIn = Blades(home, low), V(0, reach - home, 0)
    Move("empty fork in, to the mask it will lift", fork, {"Mask": M.MaskAt(yRack, z)}, reachIn, need["Approach"])
    Move("empty fork in, to the other masks", fork, dict(near, **far), reachIn, need["BladeToMaskBelow"])
    Move("empty fork in, to the combs", fork, combs, reachIn, 1.0)
    Move("empty fork in, to everything fixed", fork, around, reachIn, 1.0)
    step = V(0, 0, high - low)
    Move("deck step, blades to the masks below and above", Blades(reach, low), near, step, need["BladeToMaskBelow"])
    Move("deck step, blades to the combs", Blades(reach, low), combs, step, 1.0)
    Move("loaded fork out, to the combs", Blades(reach, high), combs, reachIn * -1.0, 1.0)
    rackMasks = {"Mask%s%02d" % (rack, j + 1): M.SlotMask(rack, j) for j in range(max(0, i - 6), min(n, i + 2)) if j != i}
    Move("deck step, deck to this rack's masks", DeckAt(low, M.FreeDeck), rackMasks, step, I.PayNominal)
    rise = V(0, 0, lift)
    Move("mask rising off its pins, to the next teeth", {"Mask": M.MaskAt(yRack, z)}, nextTeeth, rise, need["LiftedToComb"])
    if above:
        Move("mask rising off its pins, to the mask above", {"Mask": M.MaskAt(yRack, z)}, above, rise,
             need["LiftedToMaskAbove"])
    mask, out = {"Mask": M.MaskAt(yRack, z + lift)}, V(0, yPass - yRack, 0)
    Move("mask out, to its own teeth and pins", mask, own, out, need["OwnPins"])
    Move("mask out, to the next teeth", mask, nextTeeth, out, need["LiftedToComb"])
    Move("mask out, to all other masks", mask, dict(near, **far), out, need["LiftedToMaskAbove"])
    Move("mask out, to the deck", mask, DeckAt(high), out, I.PayNominal)
    Move("mask out, to everything fixed", mask, around, out, I.PayNominal)


def DeckTravel():
    """The loaded deck over its whole height. A rack's masks and teeth pass it at every height, so one of each is run
    past the deck."""
    m, need = M.Motion, M.Design["Need"]
    low, high, yPass = m.Lowest, m.Present, X["PassY"]
    Say(" deck travel, datum %.2f to %.2f, a mask on either seat" % (low, high))
    up, down, zMask = V(0, 0, high - low), V(0, 0, -130.0), 25.0
    around = Surroundings()
    Move("carried mask to everything fixed", {"Mask": M.MaskAt(yPass, low + m.Seat())}, around, up, I.PayNominal)
    Move("deck, its guides left out, to everything fixed", DeckAt(low, M.FreeDeck), around, up, 2.0)
    Move("bushing and housing to everything but their rod", DeckAt(low, ("FarBushing", "FarHousing")),
         {k: s for k, s in around.items() if k != "FarRod"}, up, 2.0)
    Move("rail block, bracket, nut and yoke to everything but the elevator", DeckAt(low, ("RailBlock", "Bracket", "ScrewNut",
         "NutYoke")), {k: s for k, s in around.items() if not k.startswith("Elevator")}, up, 2.0)
    Move("rail block and bracket to the elevator's screw and pulley", DeckAt(low, ("RailBlock", "Bracket")),
         M.FixedParts("ElevatorScrew", "ElevatorPulley"), up, 1.0)
    Move("nut and its yoke to the elevator's post, rail and pulley", DeckAt(low, ("ScrewNut", "NutYoke")),
         M.FixedParts("ElevatorPost", "ElevatorRail", "ElevatorPulley"), up, 1.0)
    top = I.Lifts["CarriageTop"]
    carriages = {n: M.At(s, 0, 0, top) for n, s in M.Carriages.items()}
    level = dict(DeckAt(0.0), Carried=M.MaskAt(yPass, m.Seat()))
    Move("the lifts' carriages past the deck and its mask, any heights", carriages,
         {n: M.At(s, 0, 0, 200.0) for n, s in level.items()}, V(0, 0, -top), 2.0)
    Move("the lifts' carriages to the elevator, any height", carriages, M.FixedParts("Elevator"), V(0, 0, -top), 2.0)
    onDeck = {"Carried": M.MaskAt(yPass, m.Seat())}
    for rack in "BA":
        name, y = "cassette B" if rack == "B" else "rack A", m.MaskY[rack]
        one = {"Mask": M.MaskAt(y, zMask)}
        teeth = Named("Tooth", [M.At(t, 0, 0, zMask - m.SlotZ(rack, 0)) for t in M.CombTeeth(rack, [0])])
        Move("any mask of %s to the deck" % name, one, DeckAt(0.0), down, I.PayNominal)
        Move("any mask of %s to the carried mask" % name, one, onDeck, down, need["LiftedToMaskAbove"])
        Move("any tooth of %s to the deck" % name, teeth, DeckAt(0.0), down, 1.0)
        Move("any tooth of %s to the carried mask" % name, teeth, onDeck, down, I.PayNominal)
        for seat in "BA":
            Move("any mask of %s to the blades, seat %s" % (name, seat), one, Blades(m.ForkAt(yPass, seat), 0.0),
                 V(0, 0, -60.0), need["BladeToMaskBelow"])
    for seat in "BA":
        Move("blades to everything fixed, mask on seat %s" % seat, Blades(m.ForkAt(yPass, seat), low), around, up, 2.0)


def HeadDown():
    m = M.Motion
    Say(" the head coming down 40 on the presented mask (its lobe beside the fork cut back, as in the position checks)")
    head, down = M.HeadLow(dz=40.0), V(0, 0, -40.0)
    tabs = M.At(M.MaskBody.cut(M.MaskBefore), X["MaskX"], X["PassY"], X["PresentZ"])
    Move("head's low parts to the tabs (a fit)", head, {"Tabs": tabs}, down, 1.0)
    for seat in "BA":
        Move("head's low parts to the blades, seat %s" % seat, head, Blades(m.ForkAt(X["PassY"], seat), m.Present), down, 2.0)
    rest = dict(DeckAt(m.Present), **Surroundings())
    Move("head's low parts to the deck and everything fixed", head, rest, down, 2.0)


def FrontTop():
    """The gantry's front top member, which a magazine or cassette B goes over on its way to the operator."""
    x0, x1, y0, y1 = I.Members["FrontMiddle"][:4]
    return M.Box(max(x0, I.MemberDrawX[0]), min(x1, I.MemberDrawX[1]), y0, y1, *I.FrontTopMember)


def CassetteOut():
    m = M.Motion
    Say(" cassette B lifting out, %.0f up: its lowest and top masks, combs and ties" % I.CassetteLiftOut)
    parts = {"LowMask": M.SlotMask("B", 0), "TopMask": M.SlotMask("B", m.Counts["B"] - 1)}
    parts.update({"Comb" + s: M.Comb("B", s) for s in ("Lobe", "Plain")})
    parts.update({k: s for k, s in M.RackTies().items() if k.startswith("Cassette")})
    beside = {k: s for k, s in Surroundings().items() if k.startswith(("Lift", "Elevator", "Far", "GantryFront", "Stack"))}
    beside["GantryFrontTop"] = FrontTop()
    up = V(0, 0, I.CassetteLiftOut)
    Move("cassette B to the lifts, elevator, rod and front members", parts, beside, up, 2.0)
    low = dict(DeckAt(m.Lowest), **Blades(m.ForkAt(X["PassY"], "B"), m.Lowest))
    Move("cassette B to the deck parked at its lowest", parts, low, up, 2.0)


def MagazinesOut():
    """Each cartridge magazine, its sleeve with a full stack inside, straight up off its legs by hand."""
    m, lifts = M.Motion, I.Lifts
    Say(" cartridge magazines lifting out by hand, %.0f up, each with its full stack: the deck parked at its lowest, both"
        % I.MagazineLiftOut)
    Say("   followers at their homes, the head away from over the tower")
    up, names = V(0, 0, I.MagazineLiftOut), dict(F="fresh", S="spent")
    parts = M.LiftParts
    others = {k: s for k, s in M.Fixed.items() if not k.startswith(("Lift", "Stack"))}
    others.update(M.RackTies(), GantryFrontTop=FrontTop(), **DeckAt(m.Lowest))
    others.update(Blades(m.ForkAt(X["PassY"], "B"), m.Lowest))
    for rack in "BA":
        others.update({"Comb%s%s" % (rack, side): M.Comb(rack, side) for side in ("Lobe", "Plain")})
        others.update({"Mask%s%02d" % (rack, i + 1): M.SlotMask(rack, i) for i in (0, m.Counts[rack] - 1)})
    for s, other in ("FS", "SF"):
        Sleeve = lambda k: {n: p for n, p in parts.items() if n.startswith("Lift%sSleeve" % k)}
        x, y = lifts["Axis"][s]
        z = lifts["StackZ"][s][0]
        magazine = dict(Sleeve(s), Stack=M.CylZ(lifts["CartR"], x, y, z, z + lifts["Count"] * M.Levels["StackPitch"]))
        legs = {n: p for n, p in parts.items() if n.startswith("Lift%sLeg" % s)}
        home = {n: M.At(p, 0, 0, lifts["FollowerHome"]) for n, p in M.Carriages.items()}
        rest = {n: p for n, p in dict(parts, **home).items() if "Sleeve" not in n and n not in legs}
        Move("%s magazine up off its own legs (it stands on them)" % names[s], magazine, legs, up, 0.0)
        Move("%s magazine to both lifts' other parts" % names[s], magazine, rest, up, 0.9)
        Move("%s magazine to the %s one in its place" % (names[s], names[other]), magazine,
             dict(Sleeve(other), Stack=M.Stack(other)), up, 1.0)
        Move("%s magazine to the racks, elevator, deck and front members" % names[s], magazine, others, up, 2.0)


def Main():
    Say("X1 forklift storage tower, gaps along whole movements (%s)" % I.Version)
    Say("CONCEPT, approved 2026-12-11 (ADR-0040): not built, not ordered. Every part at its nominal size and place.")
    Say("'Nowhere under' is proven over the whole movement; it may lie up to %.2f under the need." % Slack)
    Say()
    Say("The method on 13 cases with known answers")
    Known()
    Say()
    Say("Movements")
    nB, nA = M.Motion.Counts["B"], M.Motion.Counts["A"]
    for rack, i in (("B", 0), ("B", nB // 2), ("B", nB - 1), ("A", 0), ("A", nA // 2), ("A", nA - 1)):
        PickFrom(rack, i)
    DeckTravel()
    HeadDown()
    CassetteOut()
    MagazinesOut()
    Say()
    Say("%d movements and 13 known cases, %d FAIL" % (Count[0], len(Fails)))
    if Fails:
        print("checks failed: nothing written")
        sys.stdout.flush()
        os._exit(1)                            # freecadcmd exits 0 after sys.exit in a script
    with open(OutPath, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(Lines) + "\n")
    print("wrote %s" % OutPath)


Main()
