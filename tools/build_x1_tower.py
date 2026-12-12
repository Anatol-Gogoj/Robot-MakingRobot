# Builds the concept model of the X1 forklift storage tower (issue 534, ADR-0040) and checks it. CONCEPT: approved as
# the plan for the storage towers, not built, not ordered, and not for cutting or printing: the model has no fasteners,
# no bearings' mounts, no cables, and its parts carry no shop file names. The detailed design follows in its own PR.
#
# What it shows: masks lie in two racks, cassette B in front and rack A behind. A fork of two thin blades slides from
# the elevator's deck into either rack, the deck rises a few millimeters and lifts the mask off its pins, the fork
# draws it out, and the deck carries it up to the head.
#
#   tools/x1_tower_interface.py    every number, with its source
#   tools/x1_tower_model.py        the geometry
#   tools/check_x1_tower_motion.py the gaps along each whole movement (this script checks positions)
#   tools/x1_tower_stiffness.py    sag and crash movement of the deck with and without its far side guide
#   docs/storage/X1_TOWER.md       the concept in prose
#
# Run with FreeCAD's console:  freecadcmd tools/build_x1_tower.py
# It writes CAD/19_x1_tower/19-00_X1_tower_v01.FCStd, _assembly.step, _mask_ref.step, _blade_carrier_ref.step and
# _checks.txt, and refuses to write anything when a check fails. Run in the FreeCAD GUI (freecad.exe with a macro that
# runs this file) it also writes the views: _storyboard_B.png, _storyboard_A.png, _details.png, _mask.png, _deck.png.

import itertools
import math
import os
import sys
import tempfile

import FreeCAD
import Part

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)
for Name in ("x1_tower_model", "x1_tower_interface"):
    sys.modules.pop(Name, None)                # a second run in one FreeCAD session reads the files again
import x1_tower_interface as I
import x1_tower_model as M

V = FreeCAD.Vector
X = I.X1
OutDir = os.path.join(os.path.dirname(Here), "CAD", "19_x1_tower")
Stem = "19-00_X1_tower_v01"
ContactTol = 0.02
Poses = list(itertools.product((-1.0, 0.0, 1.0), (-1.0, 0.0, 1.0), (-2.0, 0.0, 2.0)))    # head misplaced: x, y, turn


def Joined(shapes):
    return Part.makeCompound(list(shapes.values()) if isinstance(shapes, dict) else list(shapes))


def Gap(a, b):
    return Joined(a).distToShape(Joined(b))[0]


class Report:
    def __init__(self):
        self.Lines, self.Checks, self.Fails = [], 0, 0

    def __call__(self, text=""):
        self.Lines.append(text)

    def Check(self, ok, text):
        self.Checks += 1
        self.Fails += 0 if ok else 1
        self("  %-4s %s" % ("ok" if ok else "FAIL", text))

    def AtLeast(self, what, gap, need):
        self.Check(gap >= need - 1e-6, "%-72s %7.3f, needs %.2f" % (what, gap, need))

    def Touching(self, what, gap):
        self.Check(gap <= ContactTol, "%-72s %7.3f, must touch" % (what, gap))


# ---------------------------------------------------------------- checks
def CheckSources(rep):
    """The numbers repeated in x1_tower_interface.py against the files of this repo that own them."""
    import enclosure_interface as E
    rep("Numbers shared with the rest of the repo")
    frame = (E.LeftOuterX, E.RightOuterX, E.Frame["OuterY"][0], E.Frame["OuterY"][1])
    mine = (I.Members["FrontLower"][0], I.Members["FrontLower"][1], I.Members["FrontLower"][2],
            I.Members["BackLower"][3])
    rep.Check(all(abs(a - b) < 0.02 for a, b in zip(frame, mine)),
              "gantry members: X %.2f..%.2f, y %.2f..%.2f, as in enclosure_interface.py" % mine)
    lid = (E.LidStowed["XMax"], E.LidStowed["Y"] - E.LidD / 2)
    rep.Check(I.LidSlab[1] >= lid[0] and I.LidSlab[2] <= lid[1],
              "parked lid: right edge X %.2f and front edge y %.2f in enclosure_interface.py lie inside the keep-out" % lid)
    same = ((I.LidSlab[4], E.LidSlabH[0]), (I.LidSlab[5], E.LidSlabH[1]),
            (I.Members["FrontMiddle"][4], E.MemberBands["front"]["middle"][0]),
            (I.Members["BackCenter"][4], E.MemberBands["back"]["center"][0]))
    rep.Check(all(abs(a - b) < 0.02 for a, b in same),
              "heights of the parked lid and of the front middle and back center members, as in enclosure_interface.py")
    rep.Check(abs(M._P["PlateOD"] / 2 - I.Lifts["CartR"]) < 1e-6, "cartridge radius %.2f" % I.Lifts["CartR"])
    rep("")


def CheckMask(rep):
    rep("Mask: four tabs, one hole, one slot and four notches added to the mask of tools/build_filter_cartridge.py")
    rep("  %s" % ("the generator's mask already has its lobe ear at the left (#530)" if M.MirroredBySource else
                  "the generator's mask is mirrored left-right here, stencil openings included, until #530 is on main"))
    old, new = M.MaskBefore, M.MaskBody
    rep.Check(new.isValid() and len(new.Solids) == 1, "the new mask body is one valid solid")
    added, removed = new.cut(old), old.cut(new)
    bb = added.BoundBox
    rep.Check(bb.ZMin > -1e-6 and bb.ZMax < M.Levels["FrameTop"] + 1e-6,
              "added %.0f mm3 between the print bed (z 0) and the frame's top (z %.3f); removed %.1f mm3" % (
                  added.Volume, M.Levels["FrameTop"], removed.Volume))

    def Same(what, zone):
        a, b = old.common(zone).Volume, new.common(zone).Volume
        rep.Check(abs(a - b) < 1e-3, "unchanged: %s (%.3f mm3)" % (what, b))

    Same("the stencil and the frame's bore, r < %.1f" % M.BoreR, Part.makeCylinder(M.BoreR, 20, V(0, 0, -5)))
    for deg in (180, 60, 300):
        a = math.radians(deg)
        for what, r in (("ball", M.BallR), ("ear magnet and its boss", M.EarMagnetR)):
            Same("%s at %d deg" % (what, deg), Part.makeCylinder(3.0, 20, V(r * math.cos(a), r * math.sin(a), -5)))
    ring = Part.makeCylinder(M.LandingR[1], 4, V(0, 0, 3)).cut(Part.makeCylinder(M.LandingR[0], 4, V(0, 0, 3)))
    g0, g1 = M.LandingGap
    wedge = Part.makeCylinder(70, 6, V(0, 0, 2), V(0, 0, 1), g1 - g0)
    wedge.rotate(V(0, 0, 0), V(0, 0, 1), g0)
    Same("the face the ejector feet land on, r %.1f to %.1f" % M.LandingR, ring.cut(wedge))

    # every face that looks down must stand on the bed or rise at 45 deg or steeper
    free = [f for f in new.Faces if f.BoundBox.ZMax > 1e-3 and f.BoundBox.YLength < 25 and
            max(abs(f.BoundBox.XMin), abs(f.BoundBox.XMax)) > X["TabRin"] and
            5.5 < abs(f.CenterOfMass.y) < 28.5 and NormalZ(f) < -0.72]
    rep.Check(not free, "no face among the tabs, holes and notches needs a support (%d found)" % len(free))
    far = max(math.hypot(v.X, v.Y) for f in new.Faces if f.BoundBox.ZMax < 1e-3 for v in f.Vertexes)
    farOld = max(math.hypot(v.X, v.Y) for f in old.Faces if f.BoundBox.ZMax < 1e-3 for v in f.Vertexes)
    outside = Part.makeCylinder(120, 20, V(0, 0, -5)).cut(Part.makeCylinder(M.BoreR, 20, V(0, 0, -5)))
    bed = [sum(f.Area for f in s.common(outside).Faces if f.BoundBox.ZMax < 1e-3) for s in (old, new)]
    rep("  contact with the layer at z 0 outside the stencil: %.0f mm2, out to r %.2f (today %.0f mm2, r %.2f)" % (
        bed[1], far, bed[0], farOld))
    b = new.BoundBox
    rep("  the mask in the strip: X %.2f..%.2f, %.2f wide" % (X["MaskX"] + b.XMin, X["MaskX"] + b.XMax, b.XLength))
    rep.Check(X["MaskX"] + b.XMin >= I.Strip["X0"], "the mask stays inside the strip's left edge, X %.2f" % I.Strip["X0"])
    rep("")


def NormalZ(face):
    u0, u1, v0, v1 = face.ParameterRange
    return face.normalAt((u0 + u1) / 2, (v0 + v1) / 2).z


def CheckSlot(rep, rack, i):
    m, n = M.Motion, M.Motion.Counts[rack]
    need = M.Design["Need"]
    z, yRack, lift = m.SlotZ(rack, i), m.MaskY[rack], M.Design["Lift"]
    rep(" %s, slot %d of %d (mask bottom %.1f)" % ("cassette B" if rack == "B" else "rack A", i + 1, n, z))
    rest, up = M.MaskAt(yRack, z), M.MaskAt(yRack, z + lift)
    below = M.SlotMask(rack, i - 1) if i > 0 else None
    above = M.SlotMask(rack, i + 1) if i + 1 < n else None
    own, others = M.CombTeeth(rack, [i]), M.CombTeeth(rack, [i - 1, i + 1])
    fork = m.ForkAt(yRack, rack)
    low, high = m.Insert(z), m.Lifted(z)
    rep.Touching("at rest: the mask on its own comb teeth", Gap([rest], own))
    blades = M.BladesAt(fork, low)
    rep.AtLeast("fork in: blades to the mask they will lift", Gap(blades, [rest]), need["Approach"])
    rep.AtLeast("fork in: blades to the combs", Gap(blades, own + others), 1.0)
    deck = M.DeckAt(low)
    near = [M.SlotMask(rack, j) for j in range(n) if -40.0 < m.SlotZ(rack, j) - z < 12.0]
    teeth = M.CombTeeth(rack, [j for j in range(n) if -40.0 < m.SlotZ(rack, j) - z < 12.0])
    rep.AtLeast("fork in: deck to this rack's masks", Gap(deck, near), I.PayNominal)
    rep.AtLeast("fork in: deck to this rack's combs", Gap(deck, teeth), 1.0)
    raised = M.BladesAt(fork, high)
    rep.Touching("lifted: the tabs on both blades", Gap([M.At(s, 0, fork, high) for s in M.BladeBodies.values()], [up]))
    rep.AtLeast("lifted: nubs to the walls of the hole and the slot", Gap([M.At(M.Nubs, 0, fork, high + 0.001)], [up]),
                X["Fit"] - 0.01)
    inside = sum(b.common(up).Volume for b in raised)
    rep.Check(inside < 1e-3, "lifted: no blade cuts the mask (%.4f mm3)" % inside)
    rep.AtLeast("lifted: mask to its own teeth and pins", Gap([up], own), need["OwnPins"])
    rep.AtLeast("lifted: mask to the next slots' teeth", Gap([up], others), need["LiftedToComb"])
    half = M.MaskAt(yRack + (45.0 if rack == "B" else -45.0), z + lift)
    rep.AtLeast("half way out: mask to its own teeth and pins", Gap([half], own), need["OwnPins"])
    if above:
        rep.AtLeast("at rest: mask to the mask above", Gap([rest], [above]), I.PayNominal)
        rep.AtLeast("lifted: mask to the mask above", Gap([up], [above]), need["LiftedToMaskAbove"])
        rep.AtLeast("half way out: mask to the mask above", Gap([half], [above]), need["LiftedToMaskAbove"])
        rep.AtLeast("lifted: blades to the mask above", Gap(raised, [above]), need["BladeToMaskBelow"])
    if below:
        rep.AtLeast("fork in: blades to the mask below", Gap(blades, [below]), need["BladeToMaskBelow"])
        rep.AtLeast("half way out: mask to the mask below", Gap([half], [below]), need["LiftedToMaskAbove"])
    carried, deckUp = M.MaskAt(X["PassY"], z + lift), M.DeckAt(high)
    for r in "BA":
        stack = [M.SlotMask(r, j) for j in range(m.Counts[r]) if abs(m.SlotZ(r, j) - z) < 12.0]
        if stack:
            rep.AtLeast("over the deck: mask to the masks in %s" % ("cassette B" if r == "B" else "rack A"),
                        Gap([carried], stack), need["LiftedToMaskAbove"])
    rep.AtLeast("over the deck: mask to the deck", Gap([carried], deckUp), I.PayNominal)
    for y in (X["CassetteY"] + 30.0, X["RackY"] - 30.0):
        rep.AtLeast("passing the deck's end at y %.1f: mask to the deck" % y, Gap([M.MaskAt(y, z + lift)], deckUp),
                    I.PayNominal)
    rod = [M.Lift("S", 160)]
    rep.AtLeast("over the deck: mask to the spent stack's near rod", Gap([carried], rod), I.PayNominal)
    rep.AtLeast("over the deck: mask to the elevator's screw", Gap([carried], [M.Fixed["ElevatorScrew"]]), I.PayNominal)
    rep.AtLeast("deck to the spent stack's near rod", Gap(deckUp, rod), 2.0)


def CheckDeck(rep):
    rep("Deck: limits and overlaps inside it")
    lanes = {n: M.Deck[n] for n in M.FreeDeck}
    xs = [s.BoundBox for s in lanes.values()]
    rep.Check(min(b.XMin for b in xs) >= I.Strip["X0"], "left limit X %.2f, strip edge %.2f" % (
        min(b.XMin for b in xs), I.Strip["X0"]))
    rep.Check(max(b.XMax for b in xs) <= X["DeckLimitX"], "right limit X %.2f, at most %.1f beside the spent stack" % (
        max(b.XMax for b in xs), X["DeckLimitX"]))
    joined = (("Shaft", "Pinion"), ("NutYoke", "ScrewNut"), ("FarBushing", "FarHousing"))
    clashes = []
    for (a, s), (b, t) in itertools.combinations(M.Deck.items(), 2):
        if I.OpenItem(joined, a, b):
            continue                           # one part is mounted on the other
        if s.BoundBox.intersect(t.BoundBox) and s.common(t).Volume > 0.01:
            clashes.append("%s x %s" % (a, b))
    rep.Check(not clashes, "no two deck parts overlap %s" % ", ".join(clashes))
    hits = []
    yPass, yRack = X["PassY"], M.Motion.ForkAt(X["RackY"], "A")
    for fork in (X["CassetteY"], yPass, M.Motion.ForkAt(yPass, "A"), yRack):
        for n, s in M.Deck.items():
            if n.startswith("Pinion"):
                continue                       # a pinion is drawn as its pitch cylinder: it meshes with the blade's rack
            if sum(b.common(s).Volume for b in M.BladesAt(fork, 0.0)) > 1e-3:
                hits.append("%s at fork %.1f" % (n, fork))
    rep.Check(not hits, "the blades pass every deck part %s" % ", ".join(hits))
    third = M.DeckAt(M.Motion.Insert(M.Motion.SlotZ("B", 2)))
    rep.AtLeast("from slot 3 up: every deck part to the lead screw's coupling", Gap(third, [M.Fixed["ElevatorCoupling"]]),
                2.0)
    rep("")


def CheckClashes(rep):
    """Every solid against every other, with both cartridge stacks full and the deck at every slot and at the
    presentation. Masks in their slots are covered by the slot and movement checks."""
    m = M.Motion
    rep("Clashes between solids, both cartridge stacks full, the deck at every slot and at the presentation")
    still = dict(M.Fixed, StackF=M.Stack("F", I.Lifts["FStackTop"]), StackS=M.Stack("S", I.Lifts["SStackTop"]))
    still.update(M.RackTies())
    for rack in "BA":
        still.update({"Comb%s%s" % (rack, side): M.Comb(rack, side) for side in ("Lobe", "Plain")})
    mounted = (("DeckScrewNut", "ElevatorScrew"), ("DeckNutYoke", "ElevatorScrew"),     # drawn solid, they ride on it
               ("LiftFRod", "LiftFCollar"))                                             # the collar sits on its rods
    worst = {}

    def Try(a, s, b, t, where):
        if not s.BoundBox.intersect(t.BoundBox) or I.OpenItem(mounted, a, b):
            return
        v = s.common(t).Volume
        if v > 0.01 and v > worst.get((a, b), (0.0,))[0]:
            worst[(a, b)] = (v, where)

    for (a, s), (b, t) in itertools.combinations(still.items(), 2):
        Try(a, s, b, t, "fixed parts")
    heights = sorted({m.Insert(m.SlotZ(r, i)) for r in "BA" for i in range(m.Counts[r])} | {m.Present})
    for d in heights:
        for n, s in M.DeckAt(d).items():
            for b, t in still.items():
                Try("Deck" + n, s, b, t, "deck at %.1f" % d)
    seen, new = set(), []
    for (a, b), (v, where) in sorted(worst.items()):
        key = I.OpenItem(I.OpenClashes, a, b)
        if key and v <= I.OpenClashes[key][1]:
            seen.add(key)
            rep("  OPEN %s: %.0f mm3 (%s)" % (I.OpenClashes[key][0], v, where))
        else:
            new.append("%s and %s share %.2f mm3 (%s)" % (a, b, v, where))
    rep.Check(not new, "no other solids clash %s" % "; ".join(new))
    gone = [w[0] for k, w in I.OpenClashes.items() if k not in seen]
    rep.Check(not gone, "every open clash listed in x1_tower_interface.py still shows %s" % "; ".join(gone))
    rep("")


def CheckPresentation(rep):
    m, need = M.Motion, I.PayNominal
    rep("Presentation: deck at %.2f, mask bottom at h %.2f" % (m.Present, X["PresentZ"]))
    lid, deck = [M.Fixed["LidSlab"]], M.DeckAt(m.Present)
    n = m.Counts["B"]
    top = [M.SlotMask("B", j) for j in range(n - 3, n)]
    rep.AtLeast("deck to the parked lid", Gap(deck, lid), need)
    for seat in "BA":
        blades = M.BladesAt(m.ForkAt(X["PassY"], seat), m.Present)
        rep.AtLeast("blades to the parked lid, mask on seat %s" % seat, Gap(blades, lid), need)
        rep.AtLeast("blades to cassette B's top masks, mask on seat %s" % seat, Gap(blades, top), need)
    head = M.HeadEnvelope()
    above = [s for k, s in head.items() if k not in ("FootR", "BallPairs")]
    rep.AtLeast("head's envelope (with its 2 of margin) to cassette B's top masks", Gap(above, top), 0.0)
    rep.AtLeast("head's envelope (with its 2 of margin) to cassette B's top tie", Gap(above, [M.RackTies()["CassetteTieTop"]]),
                0.0)
    rep("")


def CheckHead(rep):
    """The head's own low parts. A mask keeps 2.0 nominal and 1.0 with the head 1 mm and 2 deg off; the seated fit of
    the tabs between the fingers keeps 0.2 at its worst."""
    m = M.Motion
    rep("Head's low parts over the presented mask, nominal and at the worst of +-1 mm and +-2 deg")
    rep("  They count on one change to the head proposal: on the lobe beside the fork, the fingers and the saddle are cut "
        "back to r %.0f from %.1f under the ring face down" % (M.LobeTrim["R"], M.LobeTrim["Below"]))
    tabs = M.At(M.MaskBody.cut(M.MaskBefore), X["MaskX"], X["PassY"], X["PresentZ"])
    targets = [("the mask's tabs", tabs, True), ("the parked lid", M.Fixed["LidSlab"], False),
               ("the deck", Joined(M.DeckAt(m.Present)), False),
               ("the elevator", Joined(M.FixedParts("ElevatorRail", "ElevatorPost", "ElevatorScrew")), False)]
    for seat in "BA":
        for side, b in zip(("left", "right"), M.BladesAt(m.ForkAt(X["PassY"], seat), m.Present)):
            targets.append(("the %s blade, seat %s" % (side, seat), b, False))
    groups = ("Finger", "Saddle", "Legs", "Feet", "Ring")
    pick = lambda parts: {g: Joined([s for n, s in parts.items() if n.startswith(g)]) for g in groups}
    nominal = pick(M.HeadLow())
    moved = [pick(M.HeadLow(dx=dx, dy=dy, turn=t)) for dx, dy, t in Poses]
    for what, shape, seated in targets:
        for g in groups:
            d = nominal[g].distToShape(shape)[0]
            if d >= 6.0:
                continue
            worst = min(p[g].distToShape(shape)[0] for p in moved)
            ok = worst > 0.2 if seated else (d >= I.PayNominal - 1e-6 and worst >= I.PayWorst - 1e-6)
            rep.Check(ok, "%-7s to %-24s nominal %6.3f, worst %6.3f" % (g.lower(), what, d, worst))
    stack = M.Stack("S", I.Lifts["SStackTop"])
    d = Gap(M.HeadLow(), [stack])
    worst = min(Gap(p, [stack]) for p in moved)
    rep.Check(d >= I.PayNominal and worst >= I.PayWorst, "every low part to a full spent stack: nominal %.2f, worst %.2f" % (
        d, worst))
    plain = pick(M.HeadLow(trim=False))
    blades = [t[1] for t in targets if "blade" in t[0]]
    rep("  without that change: fingers %.2f and saddle %.2f from the nearer blade" % tuple(
        min(plain[g].distToShape(b)[0] for b in blades) for g in ("Finger", "Saddle")))
    rep("")


def CheckNeighbors(rep):
    m = M.Motion
    rep("Cassette B and its masks beside the cartridge lifts")
    combs = [M.Comb("B", s) for s in ("Lobe", "Plain")]
    right = X["MaskX"] + M.MaskBody.BoundBox.XMax
    rep("  masks end at X %.2f, %.2f short of the lifts' leftmost plate (X %.1f), which must stay below them: h %.1f" % (
        right, I.Lifts["WestX"] - right, I.Lifts["WestX"], M.CombZ("B")[0] - 5.0))
    rep.AtLeast("masks to the fresh lift's leg boss at X %.1f" % I.Lifts["LegBossX"], I.Lifts["LegBossX"] - right,
                I.PayNominal)
    out = [M.MaskAt(y, 200.0) for y in (X["CassetteY"], X["CassetteY"] + 30, X["CassetteY"] + 60, X["CassetteY"] + 90,
                                         X["PassY"])]
    for s in "FS":
        rods = [M.Lift(s, a) for a in I.Lifts["RodAngles"][s]]
        rep.AtLeast("masks on their way out of cassette B to the rods of stack %s" % s, Gap(out, rods), I.PayNominal)
    collar = [M.Fixed["LiftFCollar"]]
    high = [M.MaskAt(X["CassetteY"] + dy, 332.0) for dy in (0, 15, 30, 45, 60)]
    rep.AtLeast("masks at the height of the fresh stack's collar, to it", Gap(high, collar), I.PayNominal)
    rep.AtLeast("cassette B's combs to the fresh stack's collar", Gap(combs, collar), 2.0)
    rep("")


def CheckFarSide(rep):
    m = M.Motion
    rep("Guide rod at the deck's far side (8 mm at X %.2f, y %.1f) and the elevator's top" % X["RodAxis"])
    far = {n: M.Fixed[n] for n in M.FarSide}
    ends = [M.Fixed[n] for n in M.FarSide if n != "FarRod"]
    over = [M.MaskAt(y, z) for y in (X["CassetteY"], 110.0, 151.5, 180.0, X["PassY"], X["RackY"])
            for z in (X["FirstSlotZ"], 200.0, X["PresentZ"])]
    rep.AtLeast("rod, foot and tie to masks over the whole bay", Gap(far, over), I.PayNominal)
    low = m.Insert(m.SlotZ("B", 0))
    base = M.FixedParts("Base")
    for what, d in (("lowest", low), ("highest", m.Present)):
        deck = M.DeckAt(d)
        rep.AtLeast("deck at its %s to the rod's foot and tie" % what, Gap(deck, ends), 2.0)
        rep.AtLeast("deck without its guide at its %s to the rod" % what,
                    Gap({n: s for n, s in deck.items() if not n.startswith("Far")}, [far["FarRod"]]), 2.0)
        rep.AtLeast("deck at its %s to the base frame" % what, Gap(deck, base), 2.0)
    guide = [M.Deck["FarBushing"], M.Deck["FarHousing"]]
    rep.AtLeast("bushing and housing to the carried mask", Gap([M.At(g, 0, 0, m.Present) for g in guide],
                                                               [M.MaskAt(X["PassY"], X["PresentZ"])]), I.PayNominal)
    rep.AtLeast("bushing and housing to the blades", min(
        Gap(guide, M.BladesAt(f, 0.0)) for f in (X["CassetteY"], X["PassY"], m.ForkAt(X["PassY"], "A"),
                                                 m.ForkAt(X["RackY"], "A"))), 0.5)
    rep.AtLeast("rod and tie to the head's envelope at the presentation", Gap(far, M.HeadEnvelope()), 0.0)
    c = I.SpinCoater
    rx, ry = X["RodAxis"]
    sweep = M.Box(240.0, 255.18, ry - 11.0, ry + 11.0, 20.0, 330.0)
    rep.AtLeast("rod, foot and housing to the spin coater (its place is assumed)",
                Gap([far["FarRod"], far["FarFoot"], sweep], [M.CylZ(c["R"], c["X"], c["Y"], 0.0, c["Top"])]), 5.0)
    tie = far["FarTie"].BoundBox
    rep.AtLeast("tie right of the syringe block", tie.XMin - I.SyringeRight, 2.0)
    rep.AtLeast("tie under the lowest armed mask in transit", I.ArmedTransitZ - tie.ZMax, 2.0)
    tops = M.FixedParts("ElevatorPost", "ElevatorRail", "ElevatorScrew")
    for what, s, face in (("fresh pick", "F", I.Lifts["FPickFace"]), ("spent release", "S", I.Lifts["SReleaseFace"])):
        x, y = I.Lifts["Axis"][s]
        rep.AtLeast("elevator's post, rail and screw to the head's ring at the %s" % what,
                    Gap(tops, [M.CylZ(I.RingPickR, x, y, face - 0.7, face + 60.0)]), 2.0)
    z0, z1 = X["BlockRelZ"]
    rep.AtLeast("rail block inside its rail at the deck's highest", X["RailZ"][1] - (m.Present + z1), 0.5)
    rep.AtLeast("rail block inside its rail at the deck's lowest", low + z0 - X["RailZ"][0], 0.5)
    rep("")


def PressTiers():
    """What a pressing head fills from each height up: (radius with margin, lowest height)."""
    pad = I.Press["ChuckTop"] + I.Press["MaskBelowPad"]
    tier = {t[0]: t for t in I.HeadTiers}
    return [(I.Press["MaskR"], I.Press["ChuckTop"]), (I.RingPickR, pad + I.RingOverPad),
            (tier["Body"][1] + I.HeadMargin, pad + tier["Body"][3])]


def PressReach(parts, deg):
    """How far from the chuck's axis the head can press in one direction before it meets a part. The head comes straight
    down, so each tier reaches up without end, and a vertical line's distance to the parts in its height range is the
    distance in plan. A gap shrinks by no more than the distance moved, so stepping by the gap never jumps a part."""
    ux, uy, t = math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0.0
    slabs = []
    for r, z in PressTiers():
        cut = [c for c in (p.common(M.Box(200.0, 520.0, -30.0, 480.0, z, 420.0)) for p in parts) if c.Solids]
        if cut:
            slabs.append((r, Joined(cut)))
    while slabs and t < I.Press["MostReach"]:
        x, y = I.Press["X"] + ux * t, I.Press["Y"] + uy * t
        line = Part.makeLine(V(x, y, 200.0), V(x, y, 420.0))
        gap = min(line.distToShape(s)[0] - r for r, s in slabs)
        if gap < 0.05:
            return max(t + min(gap, 0.0), 0.0)
        t += gap
    return I.Press["MostReach"]


def RackCut(slots):
    """Rack A with only its lowest slots, full."""
    m, n = M.Motion, M.Motion.Counts["A"]
    drop = m.SlotZ("A", slots - 1) - m.SlotZ("A", n - 1)
    ties, top = M.RackTies(), M.CombZ("A")[1] + drop
    above = M.Box(0, 600, 0, 600, top, 600)
    combs = [M.Comb("A", s).cut(above) for s in ("Lobe", "Plain")]
    back = ties["RackBack"].cut(M.Box(0, 600, 0, 600, top + 4.0, 600))
    return combs + [M.At(ties["RackTieTop"], 0, 0, drop), back, M.SlotMask("A", slots - 1)]


def CheckPress(rep):
    m, want = M.Motion, I.Press["Reach"]
    (rMask, zMask), (rRing, zRing), (rBody, zBody) = PressTiers()
    rep("Press sites: how far from the chuck's axis (X %.1f, y %.1f) the head can press beside the tower" % (
        I.Press["X"], I.Press["Y"]))
    rep("  The owner wants a 210 mm substrate stamped: sites up to %.1f off the axis" % want)
    rep("  with 2 of margin: held mask r %.1f from h %.1f up, ring r %.1f from h %.1f, body r %.1f from h %.1f; the deck "
        "parked at its lowest" % (rMask, zMask, rRing, zRing, rBody, zBody))
    n = m.Counts["A"]
    cassette = [M.Comb("B", s) for s in ("Lobe", "Plain")] + [M.RackTies()["CassetteTieTop"], M.SlotMask("B", m.Counts["B"] - 1)]
    groups = (("rod and tie", [M.Fixed[p] for p in M.FarSide]), ("cassette B", cassette),
              ("elevator's post, rail and screw", list(M.FixedParts("ElevatorPost", "ElevatorRail", "ElevatorScrew").values())),
              ("parked deck", list(M.DeckAt(m.Insert(m.SlotZ("B", 0))).values())))

    def Least(parts):
        """(least reach, its direction, the directions under the wanted reach)."""
        reach = {a: PressReach(parts, a) for a in range(-90, 91, 3)}
        worst = min(reach, key=reach.get)
        return reach[worst], worst, [a for a in reach if reach[a] < want]

    for name, parts in groups:
        least, deg, _ = Least(parts)
        rep.Check(least >= want, "%-32s least reach %s, needs %.1f" % (
            name, "over %.0f everywhere" % least if least >= I.Press["MostReach"] else "%.1f at %d deg" % (least, deg), want))
    for slots in range(n, 0, -1):
        least, deg, near = Least(RackCut(slots))
        text = "rack A with %d slots, %d masks in all: least reach %.1f at %d deg" % (slots, m.Counts["B"] + slots, least, deg)
        if least >= want:
            rep.Check(True, "%s, needs %.1f" % (text, want))
            break
        rep("  %s %s; under %.1f from %d to %d deg" % ("OPEN" if slots == n else "    ", text, want, near[0], near[-1]))
    rep("  0 deg is +X (right), 90 the rear, -90 the front. X1 sets no limit on the side away from it.")
    top, t = I.Members["FrontMiddle"][5], X["TieT"]
    rep("  the front middle member's top face may stand at h %.1f to %.1f for this tie (now %.1f)" % (
        m.Present + X["BushingRelZ"][1] + 2.0, I.ArmedTransitZ - 2.0 - t, top))
    rep("")


def Checks():
    rep, d = Report(), M.Design
    rep("X1 forklift storage tower, concept checks (%s)" % I.Version)
    rep("CONCEPT, approved 2026-12-11 (ADR-0040): not built, not ordered, not for cutting or printing.")
    rep("Distances in mm between the model's solids at fixed positions. Movements: 19-00_X1_tower_v01_motion_checks.txt.")
    rep("")
    rep("Pitch and capacity")
    for case in I.TolCases:
        c = I.Design(case, M.Levels)
        rep("  %s tolerances: pitch %.1f, cassette B %d + rack A %d = %d masks; insertion gap %.2f, lift %.2f, deck step "
            "%.2f" % (case.lower(), c["Pitch"], c["Cassette"], c["Rack"], c["Cassette"] + c["Rack"], c["Gap"], c["Lift"],
                      c["Step"]))
    rep("  the model uses the %s ones; what sets its pitch: %s" % (I.ActiveCase.lower(), ", ".join(
        "%s %.2f" % kv for kv in sorted(d["Terms"].items(), key=lambda kv: -kv[1]))))
    rep("  other fork blades, with the same nubs:")
    for what, h in (("1.5 x 4 bar stock", 4.0), ("1/16 x 3/16 in key stock", 3.0 / 16 * I.IN), ("laser cut, 4.70 over the nubs",
                    4.70 - X["NubH"]), ("laser cut, 6.35 over the nubs", 6.35 - X["NubH"])):
        c = I.Design(I.ActiveCase, M.Levels, dict(X, BladeH=h))
        rep("    %-31s pitch %.1f, %d masks" % (what, c["Pitch"], c["Cassette"] + c["Rack"]))
    rep("")
    CheckSources(rep)
    CheckMask(rep)
    rep("Slots: one in the middle and the top one of each rack")
    nB, nA = d["Cassette"], d["Rack"]
    for rack, i in (("B", nB - 5), ("B", nB - 1), ("A", nA - 3), ("A", nA - 1)):
        CheckSlot(rep, rack, i)
    rep("")
    CheckDeck(rep)
    CheckClashes(rep)
    CheckPresentation(rep)
    CheckHead(rep)
    CheckNeighbors(rep)
    CheckFarSide(rep)
    CheckPress(rep)
    rep("%d checks, %d FAIL, %d OPEN" % (rep.Checks, rep.Fails, sum("OPEN" in t for t in rep.Lines)))
    return rep


# ---------------------------------------------------------------- output
Colors = dict(Frame="#BBBBBB", Member="#BBBBBB", Comb="#4477AA", Tie="#77AADD", Mask="#AA3377", Moving="#EE6677",
              Fork="#228833", Deck="#CCBB44", Steel="#DDDDDD", Motor="#555555", Belt="#332288", Shoe="#FFFFFF",
              Lid="#FFAABB", Head="#66CCEE", Cartridge="#CCBB44")           # Paul Tol: bright, light, muted


def ColorOf(name):
    for key, c in (("Base", "Frame"), ("Gantry", "Member"), ("ElevatorPost", "Frame"), ("Elevator", "Steel"),
                   ("FarRod", "Steel"), ("FarBushing", "Steel"), ("Far", "Deck"), ("Lift", "Steel"), ("Lid", "Lid"),
                   ("Pinion", "Steel"), ("Shaft", "Steel"), ("CrossShaft", "Steel"), ("RailBlock", "Steel"), ("ScrewNut", "Steel"),
                   ("ForkMotor", "Motor"), ("Belt", "Belt"), ("Shoe", "Shoe")):
        if name.startswith(key):
            return c
    return "Deck"


def Rgb(name):
    h = Colors[name]
    return tuple(int(h[k:k + 2], 16) / 255.0 for k in (1, 3, 5))


class Model:
    """The document: fixed parts, racks, every mask as a link, the deck and the fork as movable groups, the head."""

    def __init__(self):
        self.Doc = FreeCAD.newDocument("X1Tower")
        fixed = self.Fixed = self.Group("FixedParts")
        for n, s in M.Fixed.items():
            self.Feature(n, s, ColorOf(n), fixed, 75 if n == "LidSlab" else 0)
        for s, top in (("F", I.Lifts["FStackTop"]), ("S", 200.0)):
            self.Feature("Stack%s" % s, M.Stack(s, top), "Cartridge", fixed, 60)
        self.Racks = self.Group("Racks")
        for rack in "BA":
            for side in ("Lobe", "Plain"):
                self.Feature("Comb%s%s" % (rack, side), M.Comb(rack, side), "Comb", self.Racks)
        for n, s in M.RackTies().items():
            self.Feature(n, s, "Tie", self.Racks)
        self.Proto = self.Feature("MaskShape", M.Mask, "Mask")
        self.MaskGroup, self.Masks = self.Group("Masks"), {}
        for rack in "BA":
            for i in range(M.Motion.Counts[rack]):
                link = self.Link("Mask%s%02d" % (rack, i + 1), M.Motion.MaskY[rack], M.Motion.SlotZ(rack, i))
                self.MaskGroup.addObject(link)
                self.Masks[(rack, i)] = link
        self.Deck = self.Doc.addObject("App::Part", "Deck")
        for n, s in M.Deck.items():
            self.Feature("Deck" + n, s, ColorOf(n), self.Deck)
        self.Fork = self.Doc.addObject("App::Part", "Fork")
        for n, s in M.Blades.items():
            self.Feature("Blade" + n, s, "Fork", self.Fork)
        self.Carried = self.Feature("CarriedMask", M.Mask, "Moving")       # a copy of its own, for its color
        self.Head = self.Group("HeadEnvelope")
        for n, s in M.HeadEnvelope().items():
            self.Feature("Head" + n, s, "Head", self.Head, 70)
        self.Doc.recompute()

    def Group(self, name):
        return self.Doc.addObject("App::DocumentObjectGroup", name)

    def Feature(self, name, shape, color, parent=None, transparency=0):
        o = self.Doc.addObject("Part::Feature", name)
        o.Shape = shape
        if parent is not None:
            parent.addObject(o)
        if FreeCAD.GuiUp:
            o.ViewObject.ShapeColor = Rgb(color)
            o.ViewObject.LineColor = (0.2, 0.2, 0.2)
            o.ViewObject.LineWidth = 1.0
            o.ViewObject.Transparency = transparency
        return o

    def Link(self, name, y, z):
        o = self.Doc.addObject("App::Link", name)
        o.LinkedObject = self.Proto
        o.Placement = FreeCAD.Placement(V(X["MaskX"], y, z), FreeCAD.Rotation())
        return o

    def Set(self, state):
        self.Picked = state["Picked"]
        self.Deck.Placement = FreeCAD.Placement(V(0, 0, state["Deck"]), FreeCAD.Rotation())
        self.Fork.Placement = FreeCAD.Placement(V(0, state["Fork"], state["Deck"]), FreeCAD.Rotation())
        if state["Carried"]:
            y, z = state["Carried"]
            self.Carried.Placement = FreeCAD.Placement(V(X["MaskX"], y, z), FreeCAD.Rotation())
        if FreeCAD.GuiUp:
            self.Proto.ViewObject.Visibility = False
            for key, link in self.Masks.items():
                link.ViewObject.Visibility = not (state["Carried"] and key == state["Picked"])
            self.Carried.ViewObject.Visibility = bool(state["Carried"])
            for o in [self.Head] + list(self.Head.Group):
                o.ViewObject.Visibility = state["Head"]
        self.Doc.recompute()


def ExportAssembly(model, path):
    """The tower with the mask at the presentation, as named parts; the masks are instances of one shape."""
    if FreeCAD.GuiUp:
        import ImportGui as Writer             # with the colors
    else:
        import Import as Writer
    gone = model.Masks[model.Picked]
    Writer.export([o for o in [model.Fixed, model.Racks, model.Deck, model.Fork, model.Carried] +
                   [l for l in model.Masks.values() if l is not gone]], path)


def PathOf(suffix):
    return os.path.join(OutDir, Stem + suffix)


def Main():
    rep = Checks()
    text = "\n".join(rep.Lines) + "\n"
    print(text)
    if rep.Fails:
        print("checks failed: nothing written")
        sys.stdout.flush()
        if not FreeCAD.GuiUp:
            os._exit(1)                        # freecadcmd exits 0 after sys.exit in a script
        return
    os.makedirs(OutDir, exist_ok=True)
    with open(PathOf("_checks.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    states = M.Motion.States()
    shown = next(s for s in states if s["Key"] == "B5")
    M.MaskBody.exportStep(PathOf("_mask_ref.step"))
    M.BladeCarrier().exportStep(PathOf("_blade_carrier_ref.step"))
    model = Model()
    if FreeCAD.GuiUp:
        import x1_tower_views
        with tempfile.TemporaryDirectory(prefix="x1_tower_") as tmp:
            x1_tower_views.Render(model, states, OutDir, Stem, tmp)
    model.Set(shown)
    ExportAssembly(model, PathOf("_assembly.step"))
    model.Doc.saveAs(PathOf(".FCStd"))
    print("wrote %s" % OutDir)


Main()
