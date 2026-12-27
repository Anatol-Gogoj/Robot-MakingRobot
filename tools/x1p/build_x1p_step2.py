# X1P step 2: checks the hand-moved prototype and writes its assembly (issue 623, ADR-0046). Run headless:
#   freecadcmd tools/x1p/build_x1p_step2.py
# It writes CAD/19_x1p_tower/19-61_X1P_step2_v04_checks.txt and 19-61_X1P_step2_v04_assembly.step. When a check fails it
# writes nothing and ends with exit code 1. The geometry is in x1p_step2_model.py. ASCII, mm.
#
# The checks are gaps and overlaps of the drawn shapes. They do not show that a printed part fits or that the prototype
# works: the tests in docs/storage/X1P_STEP2_ASSEMBLY.md do that, and none has been run.
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App
import Part

import x1p_fasteners as Fasteners
import x1p_geom as G
import x1p_step2_model as M

V, P = App.Vector, G.P
Box, Cyl, Gap, Shared = G.Box, G.Cyl, G.Gap, G.Shared
Stem = os.path.join(G.OutDir, "19-61_X1P_step2_v04")


class Report:
    def __init__(self):
        self.Lines, self.Bad = [], []

    def __call__(self, text):
        self.Lines.append(text)

    def Row(self, name, value, need):
        ok = value >= need - 1e-6
        # + 0.0 turns -0.0 into 0.0
        shown = (name, round(value, 2) + 0.0, need, "ok" if ok else "SHORT")
        self.Lines.append("%-98s %8.2f  (want %.2f)  %s" % shown)
        if not ok:
            self.Bad.append(name)

    def NoOverlap(self, name, volume):
        """An overlap in mm3 that must be zero."""
        ok = volume <= 1e-6
        self.Lines.append("%-98s %8.2f  (want 0)     %s" % (name, volume + 0.0, "ok" if ok else "SHORT"))
        if not ok:
            self.Bad.append(name)


def Sizes(rep):
    low = M.ZfIn(1) + P["laneBot"]
    rep(
        "heights: slot 1 tooth top %.2f; fork underside going in %.2f, lifted %.2f; deck underside at its lowest %.2f"
        % (M.Z0, M.ZfIn(1), M.ZfUp(1), low)
    )
    rep("rings on each rod: base %.2f, then %.1f rings and a %.1f ring" % (M.RingBase, M.RingStep, M.RingLift))
    rep(
        "deck lift: thread %.1f major, %.1f pitch, 45 deg flanks, nut %.2f radial clearance, %.1f long; nut %.1f long"
        % (2 * M.ThreadR, M.Pitch, M.ThreadPlay, M.ThreadL, M.WheelTop - M.PedTop)
    )
    rep(
        "deck lift: platform top %.2f to %.2f (travel %.1f); wheel %.2f to %.2f; bench %.1f under the plate"
        % (M.PlatStop, M.PlatHigh, M.PlatHigh - M.PlatStop, M.PedTop, M.WheelTop, M.FeetH)
    )
    short, long = M.BeltLength(-6.0), M.BeltLength(6.0)
    rep(
        "belt around both 32 tooth pinions and the smooth idler: %.1f long at X %.1f; the slot gives %.1f to %.1f"
        % (M.BeltLength(), M.IdlerX, short, long)
    )
    rep.Row("belt: a closed loop of 280 in the idler slot's range, to the nearer end", min(280 - short, long - 280), 3.0)


def ForkAndMask(rep):
    rep("\n1. Fork and carried mask against everything that stands still, least gap")
    z0, up = M.Z0, M.Lift
    states = [
        ("B, slot 1, fork going in", M.SeatB, M.ZfIn(1), None),
        ("B, slot 1, mask lifted", M.SeatB, M.ZfUp(1), (M.SeatB, z0 + up)),
        ("home, deck at slot 2 lifted, mask on the B seat", M.SeatHome, M.ZfUp(2), (M.SeatHome, z0 + 16.0 + up)),
        ("A, slot 3, fork going in", 311.4, M.ZfIn(3), None),
        ("A, slot 3, mask lifted", 311.4, M.ZfUp(3), (M.SeatA, z0 + 32.0 + up)),
    ]
    still = dict(M.Fixed)
    still.update(M.StoredMasks())
    for n, sb, zf, carried in states:
        fork = Part.makeCompound(M.Fork(sb, zf))
        gap, what = min((Gap(fork, s), k) for k, s in still.items())
        rep.Row("%s: fork to %s" % (n, what), gap, 1.0)
        if not carried:
            continue
        mask = M.MaskAt(*carried)
        own = "comb B" if carried[0] < 150 else "comb A" if carried[0] > 260 else "none"
        gap, what = min((Gap(mask, s), k) for k, s in still.items() if not k.startswith(own))
        rep.Row("%s: carried mask to %s" % (n, what), gap, 2.0)
        if own != "none":
            gap = min(Gap(mask, s) for k, s in still.items() if k.startswith(own))
            rep.Row("%s: carried mask over its own comb's pins (lift %.1f, pins 1.2)" % (n, up), gap, 1.5)
        rep.NoOverlap("%s: carried mask on the fork, nubs in its holes" % n, sum(Shared(mask, s) for s in fork.Solids))
    plain = M.MaskAt(M.SeatHome, z0 + 16.0 + up, holes=False)
    v = sum(Shared(plain, s) for s in M.Fork(M.SeatHome, M.ZfUp(2)))
    rep("   a mask without the four holes would overlap the nubs by %.1f mm3 and lie 1.0 too high" % v)
    link = z0 + 16.0 + up - (M.ZfUp(2) + P["linkZ"][1])
    rep("   KNOWN, not solved: a carried mask passes %.1f over the link bars; the rule for moving parts is 2.0" % link)


def DeckAndStands(rep):
    rep("\n2. Deck, wires, pinions and idler against the stands (combs, feet, cassette)")
    stands = {k: s for k, s in M.Fixed.items() if not k.startswith("rod ")}

    def Loaded(zf):
        return Part.makeCompound([M.Deck(zf), M.Idler(zf)] + M.Wires(zf) + [M.PinionAt(y, zf) for y in M.PinY])

    for n, zf in (("deck lowest, B slot 1 going in", M.ZfIn(1)), ("deck highest, slot 3 lifted", M.ZfUp(3))):
        deck = Loaded(zf)
        gap, what = min((Gap(deck, s), k) for k, s in stands.items())
        rep.Row("%s: to %s" % (n, what), gap, 2.0)
        rods = min(Gap(M.Deck(zf), r) for r in M.Rods.values())
        rep.Row("%s: rods through the tabs (5.4 holes, rods 4.96)" % n, rods, 0.15)
        rep("   %s: rings %s" % (n, " + ".join("%.2f" % h for h in M.Rings(zf)[1])))
    rep("\n2b. Deck against the outline of the stored masks: the deck climbs past them")
    deck = Loaded(M.ZfIn(2))
    for rack, y in (("B", M.SeatB), ("A", M.SeatA)):
        tall = None
        for k in range(13):
            q = G.Moved(M.MaskLocal().Solids[0], M.Xc, y, 30.0 + 4.0 * k)
            tall = q if tall is None else tall.fuse(q)
        rep.Row("deck v03: to the outline of rack %s's masks" % rack, Gap(deck, tall.removeSplitter()), 2.0)
    rep("\n2c. Hold-down wires")
    wires = [G.Wire(s, True) for s in M.Springs]
    rep.NoOverlap("wires 1 to 4 in the deck: overlap (mm3)", sum(Shared(w, M.DeckLocal) for w in wires))
    gap = min(Gap(wires[i], wires[j]) for i in range(4) for j in range(i + 1, 4))
    rep.Row("least gap between two wires", gap, 0.5)


def ForkOnDeck(rep):
    rep("\n3. Fork on the deck at home: overlaps (mm3)")
    zf = M.ZfIn(2)
    left, right = M.Fork(M.SeatHome, zf)[:2]
    deck = M.Deck(zf)
    rep.NoOverlap("left rail on its lane, groove over the rib", Shared(left, deck))
    rep.NoOverlap("right rail on its lane", Shared(right, deck))
    for y in M.PinY:
        rep.NoOverlap("pinion at y %.1f in the rack" % y, Shared(M.PinionAt(y, zf), left))


def Mounts(rep):
    rep("\n3b. Mounts")
    heads = [Cyl(4.5, x, y, M.Sheet, M.Sheet + 4.8) for x, y in M.RearRailXY]
    near = [s for group in (M.Seat, M.FeetA, M.RodFoot) for s in group.values()]
    gap = min(Gap(h, s) for h in heads for s in near)
    rep.Row("rear rail screw heads to the nearest part on the plate", gap, 0.5)
    for k, b in M.Bars.items():
        comb = M.Combs["comb B " + ("left" if k.endswith("L") else "right")]
        rep.NoOverlap("%s: overlap with the B foot (mm3)" % k, Shared(b, M.BFoot))
        rep.NoOverlap("%s: overlap with its comb (mm3)" % k, Shared(b, comb))
    rep.NoOverlap("stubs and rear seat: overlap with the B foot (mm3)", max(Shared(s, M.BFoot) for s in M.Seat.values()))
    rep.NoOverlap("rear seat: overlap with the latch keeper (mm3)", Shared(M.Seat["rear seat"], M.Steel["latch keeper"]))
    rep.NoOverlap("B foot: overlap with the latch (mm3)", Shared(M.BFoot, M.LatchB))
    under = [(M.StubHoleX(s)[1], M.Y0 + 10.0) for s in "LR"] + M.FootAHoles
    x0, x1 = M.RailX[0] + 10.1, M.RailX[1] - 10.1
    for k, b in M.Bridges.items():
        rep.Row("%s: one valid solid (count)" % k, 1.0 if len(b.Solids) == 1 and b.isValid() else 0.0, 1.0)
        others = list(M.Rails.values()) + [M.Plate] + list(M.PlateFeet.values())
        rep.NoOverlap("%s: overlap with the rails, plate and plate feet (mm3)" % k, sum(Shared(b, s) for s in others))
        body = b.common(Box(x0, x1, -100, 500, -19.9, 0))
        rep.Row("%s: body to the rails' inner faces" % k, min(Gap(body, r) for r in M.Rails.values()), 0.15)
        rep.Row("%s: its tongue screws' heads (4.0) over the bench" % k, b.BoundBox.ZMin + M.FeetH - 4.0, 3.0)
        gap = min(Gap(Cyl(4.5, x, y, -4.0, 0.0), b) for x, y in under)
        rep.Row("%s: to the other screws and nuts under the plate" % k, gap, 0.5)
    ped = M.Bridges["bridge pedestal"]
    gap = min(Gap(Cyl(3.5, x, y, -4.0, 0.0), ped) for x, y in M.PedHoles)
    rep.Row("bridge pedestal: the pedestal's three screw heads in its pockets", gap, 0.4)
    for n, top in (("lower stop", M.PlatStop), ("upper stop", M.PlatHigh)):
        rep.Row("bridge pedestal: the lift screw at the %s in its 19 hole" % n, Gap(M.LiftScrew(top), ped), 1.0)
    span = M.RailX[1] - M.RailX[0] - 20.4
    for k, w in (("bridge rear seat", 20.0), ("bridge pedestal", 36.0 - 19.0)):
        give = span**3 / (48 * 2500.0 * w * (-M.BridgeZ) ** 3 / 12.0)
        rep("   %s: gives %.4f mm per N at mid-span (calculated, PLA E 2500 MPa ASSUMED)" % (k, give))
    gap = min(abs(x - rx) - 10.0 - 4.5 for x, _ in under + M.PedHoles for rx in M.RailX)
    rep.Row("rails: nuts and heads under the plate to the rails' sides", gap, 0.5)
    rep.Row("rails: the lift screw's 19 hole to the rails' sides", min(abs(M.LiftXY[0] - r) - 19.5 for r in M.RailX), 2.0)
    onRail = [x for x, _ in M.RodFootHoles + M.RearRailXY] + [M.StubHoleX(s)[0] for s in "LR"]
    off = max(min(abs(x - r) for r in M.RailX) for x in onRail)
    rep.Row("rails: the screws into the rails, off the slot's center line (limit 0.01)", 0.01 - off, 0.0)


def DeckLift(rep):
    rep("\n3c. Deck lift")
    stands = [s for k, s in M.Fixed.items() if not k.startswith(("rod ", "base plate"))] + list(M.PlateFeet.values())
    feet = list(M.RodFoot.values())
    for n, top in (("lower stop", M.PlatStop), ("deck resting low", M.DeckLow), ("upper stop", M.PlatHigh)):
        screw, plat, wheel = M.LiftScrew(top), M.Platform(top), M.Wheel(top)
        rep.Row("%s: platform to the stands" % n, min(Gap(plat, s) for s in stands), 2.0)
        rep.NoOverlap("%s: platform in the deck (mm3)" % n, Shared(plat, M.Deck(top - P["laneBot"])))
        rep.NoOverlap("%s: screw in the wheel (mm3)" % n, Shared(screw, wheel))
        rep.Row("%s: screw in the plate's 19 hole" % n, Gap(screw, M.Plate), 0.5)
        # the stops limit the travel, so 1.0 is enough for the feet's print tolerance
        rep.Row("%s: the screw's collar over the bench" % n, screw.optimalBoundingBox().ZMin + M.FeetH, 1.0)
        rep.Row("%s: wheel to the stands and rod feet" % n, min(Gap(wheel, s) for s in stands + feet), 2.0)
    screw = M.LiftScrew(M.PlatLow)
    parts = [("lift screw", screw), ("platform", M.Platform(M.PlatLow)), ("thumb wheel", M.Wheel(M.PlatLow))]
    for n, s in parts + [("pedestal", M.Pedestal)]:
        rep.Row("%s: one valid solid (count)" % n, 1.0 if len(s.Solids) == 1 and s.isValid() else 0.0, 1.0)
    rep.Row("lift screw: its volume (cm3), which shows that the thread is there", screw.Volume / 1000, 7.0)
    rep.Row("lower hard stop under the deck's rest on the base rings", M.DeckLow - M.PlatStop, 1.99)
    bore = 2 * (M.CoreR + M.ThreadPlay)
    rep.Row("the spigot and shoulder pass the nut's bore (margin)", bore - max(7.0 * math.sqrt(2), 10.6), 0.5)
    for x in (327.3, 339.3):
        gap = Gap(Cyl(3.6, x, M.IdlerY, M.DeckLow - 4.0, M.DeckLow), M.Platform(M.DeckLow))
        rep.Row("platform's window to the idler's screw head, idler at X %.1f" % x, gap, 0.5)
    load, d2 = 2.7, 2 * M.ThreadR - M.ThreadH
    lead = M.Pitch / (math.pi * d2)
    for mu in (0.15, 0.20, 0.35):
        ratio = mu / math.cos(math.radians(45)) / lead
        rep.Row("self-locking at friction %.2f: thread friction / lead (calculated)" % mu, ratio, 1.5)
    f = 0.35 / math.cos(math.radians(45))
    torque = load * d2 / 2 * (f + lead) / (1 - f * lead) + load * 0.35 * 12.0
    rep("   torque to raise %.1f N at friction 0.35: %.0f N mm, %.2f N at the rim (calculated)" % (load, torque, torque / 50))
    free, tilt = (5.4 - M.RodD) / 8.0 * 1000, 2 * M.ThreadPlay / (M.WheelTop - M.PedTop) * 1000
    rep("   the rods let the deck tilt %.0f mrad, the nut lets the screw tilt %.0f mrad" % (free, tilt))
    rep.Row("tilt: what the rods allow / what the nut allows", free / tilt, 2.0)
    edge = min(M.MassY[0] - M.PlatY[0], M.PlatY[1] - M.MassY[1])
    rep.Row("the deck's center of mass (estimated) inside the platform's edge along y", edge, 10.0)


def Screws(rep):
    rep("\n3d. Every insert and screw: can it be reached and seated? (x1p_fasteners.py)")
    for n, ok, text in Fasteners.Check():
        rep("   %-60s %-5s  %s" % (n, "ok" if ok else "SHORT", text))
        if not ok:
            rep.Bad.append(n)
    rep("   controls, each must be found:")
    for what, kw, want in (
        ("a deck with its insert pockets closed", dict(deck=M.BuildDeck(openPockets=False)), "for pinion"),
        ("the pedestal with M4 x 10", dict(pedestal=10), "pedestal 1"),
        ("the bridge tongues with M4 x 10", dict(tongue=10), "tongue"),
        ("the rear seat with washers", dict(rearWasher=True), "rear seat 1"),
    ):
        hits = [(n, t) for n, ok, t in Fasteners.Check(**kw) if not ok]
        found = [h for h in hits if want in h[0]]
        first = "%s: %s" % found[0] if found else "none"
        rep("   %-60s %-6s %d rows SHORT, first: %s" % (what, "found" if found else "MISSED", len(hits), first))
        if not found:
            rep.Bad.append("control: " + what)


def PrintSizes(rep):
    rep("\n4. Print sizes (bed 256 x 256)")
    b, rail = M.DeckLocal.BoundBox, M.ForkLocal(0.0)[0].BoundBox
    rep("   deck %.0f x %.0f x %.0f, fork rails %.0f long" % (b.XLength, b.YLength, b.ZLength, rail.YLength))
    rep.Row("deck on the bed (margin)", 256.0 - max(b.XLength, b.YLength), 5.0)


def ExportAssembly(path):
    """The prototype at home as named parts. The latch is nine plain boxes, the masks carry the stand-in stencil."""
    import Import

    doc = App.newDocument("X1P_step2")
    out = []
    for name, shape, _ in M.AtHome():
        o = doc.addObject("Part::Feature", "Part")
        o.Label = name
        o.Shape = shape
        out.append(o)
    doc.recompute()
    Import.export(out, path)


def Main():
    rep = Report()
    for part in (Sizes, ForkAndMask, DeckAndStands, ForkOnDeck, Mounts, DeckLift, Screws, PrintSizes):
        part(rep)
    rep("\n" + ("ALL OK" if not rep.Bad else "SHORT: " + "; ".join(rep.Bad)))
    text = "\n".join(rep.Lines) + "\n"
    print(text)
    if rep.Bad:
        print("checks failed: nothing written")
        return 1
    os.makedirs(G.OutDir, exist_ok=True)
    with open(Stem + "_checks.txt", "w", encoding="ascii", newline="\n") as f:
        f.write(text)
    ExportAssembly(Stem + "_assembly.step")
    return 0


G.Run(Main)
