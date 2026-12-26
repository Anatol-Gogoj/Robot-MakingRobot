# X1P step 2: can every insert and every screw be reached and seated? (issue 623, ADR-0045). It works on the same solids
# the print files come from. build_x1p_step2.py runs Check() and prints its rows, build_x1p_step2_files.py takes the
# hardware counts from Counts(). It writes nothing. ASCII, mm.
#
# Table() has one entry per screw: seat (the point under the head or its washer, on the axis), d (unit vector, head to
# tip), what the screw passes, what it ends in, and which parts are there at the step of
# docs/storage/X1P_STEP2_ASSEMBLY.md where it is driven. Check() asks for each:
#   head   its ring, or its washer's, lies on the part (the idler's sits across a slot, so 40 percent is enough), and
#          head and washer overlap nothing
#   shank  a rod of r 2.0 passes everything on its way, and 0.5 beyond the tip is still free
#   end    insert: at least 4.0 of thread. Rail nut: tip 3.9 to 5.6 past the rail's face (1.8 lip, 3 threads, 6.1 slot).
#          Nut: the tip passes it
#   tool   a straight hex key (r 2.0, 45 long) reaches the head past everything mounted by that step
# and for each insert: a hole of the right size, 6 long, with a wall round it, and a straight way in for the insert and
# the soldering iron's tip.

import functools

import FreeCAD as App
import Part

import x1p_cassette_b as B
import x1p_geom as G
import x1p_step2_model as M

V, P = App.Vector, G.P
# M4 socket head (ISO 4762), washer (ISO 7089), insert 6 long
HeadR, HeadH, WashR, WashT, ShR, InsL = 3.5, 4.0, 4.5, 0.8, 2.0, 6.0
NutH, Lip, SlotDeep, Lead = 3.2, 1.8, 6.1, 0.7  # M4 nut; lip and depth of the 2020 rail used (6 slot); M4 pitch
MinThread, RailLo, RailHi, ToolR, ToolL, IronR = 4.0, Lip + 3 * Lead, SlotDeep - 0.5, 2.0, 45.0, 3.5
MinOK = 1e-3  # overlap (mm3) read as none


def Rod(p, d, r, a, b):
    d = V(*d)
    return Part.makeCylinder(r, b - a, V(*p).add(V(d.x * a, d.y * a, d.z * a)), d)


def Ring(p, d, r0, r1, a, b):
    return Rod(p, d, r1, a, b).cut(Rod(p, d, r0, a - 1, b + 1))


def Vol(a, b):
    return a.common(b).Volume if a.BoundBox.intersect(b.BoundBox) else 0.0


@functools.lru_cache(None)
def World():
    """Every part by name, with the assembly step at which it is in place. The deck rests on its base rings."""
    zf = M.ZfIn(1)
    pt = zf + P["laneBot"]
    w = {}

    def Add(step, name, s):
        w[name] = (step, s)

    for k, s in M.Rails.items():
        Add(1, k, s)
    for k, s in M.Bridges.items():
        Add(1, k, s)
    for k, s in M.PlateFeet.items():
        Add(1, k, s)
    Add(2, "base plate", M.Plate)
    Add(2, "pedestal", M.Pedestal)
    for k, s in M.FeetA.items():
        Add(2, k, s)
    for k in ("stub L", "stub R"):
        Add(2, k, M.Seat[k])
    for k in ("pin 1", "pin 2"):
        Add(2, k, M.Steel[k])
    Add(3, "rear seat", M.Seat["rear seat"])
    for k, s in M.RodFoot.items():
        Add(4, k, s)
    for k, s in M.Rods.items():
        Add(4.5, k, s)
    for k in ("comb A left", "comb A right"):
        Add(5, k, M.Combs[k])
    Add(6, "latch keeper", M.Steel["latch keeper"])
    Add(6.1, "B foot", M.BFoot)
    for k in ("comb B left", "comb B right"):
        Add(6.1, k, M.Combs[k])
    for k, s in M.Bars.items():
        Add(6.1, k, s)
    Add(7, "platform", M.Platform(pt))
    Add(7, "wheel", M.Wheel(pt))
    Add(7, "lift screw", M.LiftScrew(pt))
    Add(8, "deck", M.Deck(zf))
    Add(8, "idler", M.Idler(zf))
    for i, y in enumerate(M.PinY):
        Add(8, "pinion %d" % (i + 1), M.PinionAt(y, zf))
    return w


def Table(tongue=12, pedestal=8, rearWasher=False):
    """One dict per screw. end is ("insert", part, mouth point, way in), ("rail", distance from the seat to the rail's face)
    or ("nut", distance from the seat to the nut's near face). The arguments are for the controls."""
    Xc, Sh = M.Xc, M.Sheet
    up, dn = (0, 0, 1), (0, 0, -1)
    T = []
    wt = lambda w: WashT if w else 0.0

    def S(name, L, w, seat, d, thru, end, there):
        T.append(dict(name=name, L=L, w=w, seat=seat, d=d, thru=thru, end=end, there=there))

    sub1 = ("rail", "bridge", "plate foot")
    onplate = ("base plate", "pedestal", "comb foot A", "stub", "pin")
    # step 1, frame upside down on the bench: everything from what is then the top
    for i, (x, y) in enumerate(M.PlateFeetXY):
        S(
            "plate foot %d" % (i + 1),
            10,
            False,
            (x, y, -M.FeetH + 10.0),
            up,
            ["plate foot %d" % (i + 1)],
            ("rail", 5.0),
            sub1,
        )
    for k, y in zip(("bridge rear seat", "bridge pedestal"), M.BridgeNutY):
        for s, x in zip("LR", M.RailX):
            S("%s tongue %s" % (k, s), tongue, True, (x, y, M.BridgeZ), up, [k], ("rail", M.TongueT), sub1)
    # step 2, the bare plate on the bench on its own, worked from below
    zf = M.ZfIn(1)
    for i, (x, y) in enumerate(M.PedHoles):
        S(
            "pedestal %d" % (i + 1),
            pedestal,
            False,
            (x, y, 0.0),
            up,
            ["base plate"],
            ("insert", "pedestal", (x, y, Sh), up),
            onplate,
        )
    for i, (x, y) in enumerate(M.FootAHoles):
        p = "comb foot A left" if i < 2 else "comb foot A right"
        S(
            "%s from below %d" % (p, i % 2 + 1),
            10,
            True,
            (x, y, 0.0),
            up,
            ["base plate"],
            ("insert", p, (x, y, Sh), up),
            onplate,
        )
    for s in "LR":
        S(
            "stub %s with a nut" % s,
            16,
            False,
            (M.StubHoleX(s)[1], M.Y0 + 10.0, Sh + 5.0),
            dn,
            ["stub " + s, "base plate"],
            ("nut", 5.0 + Sh + WashT),
            onplate,
        )
    # step 3, the plate on the frame, from above
    S3 = sub1 + onplate + ("rear seat",)
    for i, (x, y) in enumerate(M.RearRailXY):
        S("plate's back screw %d" % (i + 1), 8, True, (x, y, Sh), dn, ["base plate"], ("rail", Sh), S3)
    for s in "LR":
        S(
            "stub %s into the rail" % s,
            12,
            False,
            (M.StubHoleX(s)[0], M.Y0 + 10.0, Sh + 5.0),
            dn,
            ["stub " + s, "base plate"],
            ("rail", 5.0 + Sh),
            S3,
        )
    for i, (x, y) in enumerate(M.RearSeatHoles):
        S(
            "rear seat %d" % (i + 1),
            12,
            rearWasher,
            (x, y, Sh + 5.0),
            dn,
            ["rear seat", "base plate"],
            ("insert", "bridge rear seat", (x, y, 0.0), dn),
            S3,
        )
    # step 4, rod feet, before the rods go in
    for i, (x, y) in enumerate(M.RodFootHoles):
        S(
            "rod foot %d screw %d" % (i // 2 + 1, i % 2 + 1),
            16,
            False,
            (x, y, Sh + 9.0),
            dn,
            ["rod foot %d" % (i // 2 + 1), "base plate"],
            ("rail", 9.0 + Sh),
            S3 + ("rod foot",),
        )
    # step 5, comb clamps A: head on the outboard face, nut in the inboard pocket
    for s, p in (("L", "left"), ("R", "right")):
        x0, x1 = B.CombX[s]
        yc = 413.5 - M.ClampU
        q = ((x0 - 9.0, yc, M.ClampZ), (1, 0, 0)) if s == "L" else ((x1 + 9.0, yc, M.ClampZ), (-1, 0, 0))
        S(
            "comb foot A clamp %s" % p,
            20,
            False,
            q[0],
            q[1],
            ["comb foot A " + p, "comb A " + p],
            ("nut", 9.0 + (x1 - x0) + 4.8),
            S3 + ("rod", "comb A"),
        )
    # step 6, on rack B's foot, on the bench
    for s in "LR":
        x0, x1 = B.CombX[s]
        o, d = (x0 - 4.0, (1, 0, 0)) if s == "L" else (x1 + 4.0, (-1, 0, 0))
        c = x0 if s == "L" else x1
        e = x1 + 0.15 if s == "L" else x0 - 0.15
        S(
            "clamp bar %s, lower" % s,
            10,
            True,
            (o, 34.0, 69.0 + M.Dz),
            d,
            ["clamp bar " + s],
            ("insert", "B foot", (c, 34.0, 69.0 + M.Dz), d),
            ("B foot", "comb B", "clamp bar"),
        )
        S(
            "clamp bar %s, comb" % s,
            12,
            True,
            (o, M.Y0 + M.ClampU, M.ClampZ),
            d,
            ["clamp bar " + s, "comb B " + ("left" if s == "L" else "right")],
            ("insert", "B foot", (e, M.Y0 + M.ClampU, M.ClampZ), d),
            ("B foot", "comb B", "clamp bar"),
        )
    # step 8, on the deck, on the bench
    dk = ("deck", "idler", "pinion")
    for i, y in enumerate(M.PinY):
        S(
            "pinion %d" % (i + 1),
            16,
            False,
            (Xc + P["pinX"], y, zf + P["shoulderZ"]),
            dn,
            ["deck"],
            ("insert", "deck", (Xc + P["pinX"], y, zf + P["insTop"]), up),
            dk,
        )
    # block 10.8, washer 0.8, bearing 5.0
    S("idler", 20, False, (M.IdlerX, 200.5, zf + P["laneBot"]), up, ["deck", "idler"], ("nut", 16.6), dk)
    return T


def Check(deck=None, **kw):
    """Rows (name, ok, text) for every insert and screw."""
    w = dict(World())
    if deck is not None:
        w["deck"] = (w["deck"][0], M.Moved(deck, M.Xc, 0, M.ZfIn(1)))
    rows = []
    seen = set()
    for t in Table(**kw):
        p, d, L = t["seat"], t["d"], t["L"]
        D3 = V(*d)
        there = {k: s for k, (st, s) in w.items() if k.startswith(t["there"])}
        rail = {k for k in there if k.startswith("rail")}
        bad = []
        wt = WashT if t["w"] else 0.0
        tip = L - wt
        at = lambda a: V(*p).add(V(D3.x * a, D3.y * a, D3.z * a))
        r1 = WashR if t["w"] else HeadR
        # a pinion's head sits on its upper bearing
        on = (
            there[t["thru"][0]]
            if not t["name"].startswith("pinion")
            else M.Moved(
                Part.makeCompound(G.Bearings(M.PinY[int(t["name"][-1]) - 1])), M.Xc, 0, M.ZfIn(1)
            )
        )
        # the head's ring on its part
        face = Ring(p, d, 2.25, r1 - 0.05, 0.0, 0.1)
        got = Vol(face, on) / face.Volume
        if got < (0.40 if t["name"] == "idler" else 0.95):
            bad.append("the head sits on %.0f %% of its ring" % (100 * got))
        head = (
            Rod(p, d, r1, -wt, -0.02).fuse(Rod(p, d, HeadR, -wt - HeadH, -wt))
            if t["w"]
            else Rod(p, d, HeadR, -HeadH, -0.02)
        )
        for k, s in there.items():
            # the bridge comes later: its pockets are in 3b
            if k.startswith("bridge") and t["name"].startswith("pedestal"):
                continue
            v = Vol(head, s)
            if v > MinOK and k != "wheel":
                bad.append("head in %s (%.1f mm3)" % (k, v))
        end = t["end"]
        free = Rod(p, d, ShR, 0.0, tip + (0.5 if end[0] != "nut" else 0.0))
        for k, s in there.items():
            if k in rail or (k.startswith("pinion") and t["name"].startswith("pinion")):
                continue
            v = Vol(free, s)
            if v > MinOK:
                bad.append("shank or 0.5 past its tip in %s (%.1f mm3)" % (k, v))
        if end[0] == "insert":
            part = w[end[1]][1]
            m, way = V(*end[2]), V(*end[3])
            # the insert lies between its mouth end m and 6 further along `way`; for the pinions m is the ledge and
            # the insert hangs below it
            if t["name"].startswith("pinion"):
                m = m.sub(V(0, 0, InsL))
                way = V(0, 0, 1)
            a0 = m.sub(V(*p)).dot(D3)
            a1 = m.add(V(way.x * InsL, way.y * InsL, way.z * InsL)).sub(V(*p)).dot(D3)
            a0, a1 = min(a0, a1), max(a0, a1)
            th = max(0.0, min(tip, a1) - a0)
            txt = "%.2f of thread in its insert, tip %.2f %s" % (
                th,
                abs(a1 - tip),
                "short of its end" if tip < a1 else "past its end",
            )
            if th < MinThread:
                bad.append("only %.2f of thread" % th)
            q = (m.x, m.y, m.z)
            wv = (way.x, way.y, way.z)
            if (end[1], q) not in seen:
                seen.add((end[1], q))
                ib = []
                v = Vol(Rod(q, wv, P["insD"] / 2 - 0.02, 0.0, InsL), part)
                if v > MinOK:
                    ib.append("no room: %.0f mm3 of material where the insert goes" % v)
                wall = Ring(q, wv, P["insD"] / 2 + 0.02, P["insD"] / 2 + 0.8, 0.2, InsL - 0.2)
                have = Vol(wall, part) / wall.Volume
                if have < 0.98:
                    ib.append("wall round it %.0f %%" % (100 * have))
                deep = 1.0 if t["name"].startswith("pinion") else 0.0
                v = Vol(Rod(q, wv, P["insD"] / 2 - 0.02, -40.0, 0.0), part) + Vol(
                    Rod(q, wv, IronR, -40.0, -deep - 0.02), part
                )
                if v > MinOK:
                    ib.append("way in blocked (%.0f mm3)" % v)
                rows.append(
                    (
                        "insert in %s for %s" % (end[1], t["name"]),
                        not ib,
                        "; ".join(ib) if ib else "room, wall %.0f %%, open way in" % (100 * have),
                    )
                )
        elif end[0] == "rail":
            out = tip - end[1]
            txt = "tip %.2f past the rail's face, %.2f under the lip" % (out, out - Lip)
            if not RailLo - 1e-6 <= out <= RailHi + 1e-6:
                bad.append("tip %.2f past the rail's face, wanted %.1f to %.1f" % (out, RailLo, RailHi))
        else:
            out = tip - end[1] - NutH
            txt = "tip %.2f past its nut" % out
            if out < 0.0:
                bad.append("nut not full: %.2f" % out)
        key = Rod(p, d, ToolR, -wt - HeadH - ToolL, -wt - HeadH)
        for k, s in there.items():
            if t["name"].startswith("pinion") and k == t["name"]:
                continue
            v = Vol(key, s)
            if v > MinOK:
                bad.append("no straight way for the hex key: %s" % k)
        if t["name"].startswith("pinion"):  # the head goes down through the pinion's 10.0 head bore
            v = Vol(Rod(p, d, HeadR, -30.0, 0.0), w[t["name"]][1])
            if v > MinOK:
                bad.append("head does not pass its pinion")
        rows.append(
            (
                "%s, M4 x %d%s" % (t["name"], L, " and washer" if t["w"] else ""),
                not bad,
                "; ".join(bad) if bad else txt,
            )
        )
    return rows


def Counts():
    T = Table()
    c = {}
    for t in T:
        c[t["L"]] = c.get(t["L"], 0) + 1
    ins = len({(t["end"][1], t["end"][2]) for t in T if t["end"][0] == "insert"})
    return dict(
        screws=c,
        inserts=ins,
        railNuts=sum(t["end"][0] == "rail" for t in T),
        nuts=sum(t["end"][0] == "nut" for t in T),
        # three more lie at the far end: under the stubs' two nuts, and between deck and idler
        washers=sum(t["w"] for t in T) + 3,
    )
