# X1P step 3: every screw of the motor tower, once (issue 637, ADR-0046). Table() lists them, Check() asks whether each
# can be seated, driven and holds, Solids() draws them for the gap checks, Counts() is the hardware list. The parts come
# from x1p_step3_model.py. It writes nothing. ASCII, mm.
#
# Screws of the fork and of the deck are in those parts' own frames, as the parts are. For each screw:
#   seat   the point under the head (or under its washer), on the axis; d points from the head to the tip
#   thru   what it passes. The first one carries the head
#   end    ("insert", part, mouth)   a heat-set M4 insert 6 long, its mouth this far from the seat
#          ("nut", distance)         a nut, its near face this far from the seat
#          ("slot", part, distance)  a slide-in nut in a 2020 slot, whose face is this far from the seat
#          ("tapped", part, distance, depth)  a thread in the part itself
#   there  the parts that are in place when it is driven
import functools

import FreeCAD as App
import Part

import x1p_cassette_b as B
import x1p_geom as G
import x1p_step3_inputs as I
import x1p_step3_model as M

V, P = App.Vector, G.P
# head radius and height, socket head ISO 4762, button head ISO 7380, countersunk ISO 10642 (M2: 7046)
Heads = {
    ("socket", 2): (1.9, 2.0),
    ("socket", 3): (2.75, 3.0),
    ("socket", 4): (3.5, 4.0),
    ("button", 4): (3.8, 2.2),
    ("flat", 2): (2.0, 1.2),
    ("flat", 3): (2.75, 1.7),
    ("flat", 5): (5.0, 2.8),
}
Washers = {3: (3.5, 0.5), 4: (4.5, 0.8)}  # radius, thickness, ISO 7089
Nuts = {2: (4.0, 1.6), 3: (5.5, 2.4), 4: (7.0, 3.2)}  # across flats, height, ISO 4032
Key = {2: 0.8, 3: 1.25, 4: 1.5, 5: 1.5}  # radius of the hex key
InsertL = 6.0
MinThread = {2: 1.4, 3: 2.4, 4: 3.9, 5: 5.0}
SheetThread = 2.8  # tapped through the acrylic: it only carries the comb's and its sets' weight, across the screw
SlotTip = {3: (2.8, 5.6), 4: (3.9, 5.6)}  # tip past the rail's face: through the nut, short of the slot's floor
Up, Down, Left, Right, Front, Rear = (0, 0, 1), (0, 0, -1), (-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0)


@functools.lru_cache(None)
def Shapes():
    return {n: p["shape"] for n, p in M.Parts().items()}


def Table():
    T = []

    def S(name, group, d, length, seat, way, thru, end, there=(), head="socket", washer=False):
        T.append(
            dict(name=name, group=group, d=d, L=length, seat=seat, way=way, thru=thru, end=end, there=there, head=head)
        )
        T[-1]["washer"] = washer

    Xc = M.Xc
    # ---- fork
    fork = ("fork left rail", "fork right rail", "fork link bar front", "fork link bar rear")
    for n, u in zip(("front", "rear"), M.BarU):
        bar = "fork link bar " + n
        for side, x in (("left", -60.6), ("right", 53.0)):
            for dy in (-5.0, 5.0):
                at = (Xc + x, u + dy, P["linkZ"][1])
                end = ("nut", P["linkZ"][1] - P["nutH"])
                S(
                    "link bar %s, %s rail" % (n, side),
                    "fork",
                    2,
                    4,
                    at,
                    Down,
                    [bar, "fork %s rail" % side],
                    end,
                    fork,
                    "flat",
                )
    # ---- deck
    dk = ("deck", "deck flat 1", "deck flat 2")
    for k, y in enumerate(M.PinY):
        end = ("insert", "deck", P["shoulderZ"] - P["insTop"])
        S(
            "pinion %d" % (k + 1),
            "elevator",
            4,
            16,
            (Xc + P["pinX"], y, P["shoulderZ"]),
            Down,
            ["pinion bearings"],
            end,
            dk,
            "button",
        )
    for k, way in enumerate((Rear, Front)):  # each from the rib's outer side, its nut on the flat
        rib = (137.0, 266.0)[k]
        for x in M.FlatHoles:
            end = ("nut", 4.0 + M.FlatY[k][1] - M.FlatY[k][0])
            thru, head = ["deck", "deck flat %d" % (k + 1)], ("flat", "socket")[k]
            S("deck flat", "elevator", 3, 10, (Xc + x, rib, -9.0), way, thru, end, dk, head)
    for sx in (-15.5, 15.5):
        for sy in (-15.5, 15.5):
            at = (Xc + M.Mot[0] + sx, M.Mot[1] + sy, M.FT + 0.5)
            end = ("tapped", "fork motor", 0.5 + M.FT - M.LB + M.ShimT, 4.5)
            thru, length = ["deck"] + (["fork motor shim"] if M.ShimT else []), 12 if M.ShimT > 2.9 else 8
            belt = ("fork motor pulley", "fork belt")
            S("fork motor", "elevator", 3, length, at, Down, thru, end, dk + belt, washer=True)
    for n in M.SwitchY:
        x, y = M.BracketHole(n)
        end = ("nut", 3.0 + (M.FT - M.LB) - 2.2)
        S(
            "switch bracket " + n,
            "elevator",
            3,
            8,
            (Xc + x, y, M.FT + 3.0),
            Down,
            ["switch bracket " + n, "deck"],
            end,
            dk,
        )
        sg = M.SwSide[n]
        for hy in M.SwitchHoles:
            at = (Xc + M.LaneX + 2.9, M.SwitchY[n] + sg * hy, M.SwZ)
            pair = ("switch bracket " + n, "fork switch " + n)
            S("fork switch " + n, "elevator", 2, 12, at, Left, [pair[1], pair[0]], ("nut", 5.8 + 0.05 + 3.0), pair)
    for x, y in M.EmitterHoles:
        end = ("nut", M.FT - M.LB + 3.6)
        S(
            "emitter holder",
            "elevator",
            3,
            12,
            (Xc + x, y, M.LB),
            Up,
            ["deck", "emitter holder"],
            end,
            dk + ("fork motor",),
        )
    for y, z in M.ReceiverHoles:
        end = ("nut", 68.7 - 53.5)
        S("receiver holder", "elevator", 3, 20, (Xc + 68.7, y, z), Left, ["receiver holder", "deck"], end, dk)
    # ---- under the deck
    lift = dk + ("nut yoke", "elevator rail block", "fork motor", "fork motor shim", "bushing housing")
    for y in M.BlockHoles:
        at = (Xc + M.BossSeat, y, -15.0)
        S(
            "deck to the rail block",
            "elevator",
            3,
            12,
            at,
            Right,
            ["deck"],
            ("tapped", "elevator rail block", 398.0 - at[0], 3.6),
            ("deck",),
        )
        end = ("tapped", "elevator rail block", 4.5, 3.6)
        S("yoke to the rail block", "elevator", 3, 8, (393.5, y, -35.0), Right, ["nut yoke"], end, lift)
    for x, y in M.KneeHoles:
        end = ("nut", M.KneeNutZ - (M.LB - 4.2))
        S("yoke to the deck", "elevator", 3, 20, (Xc + x, y, M.LB - 4.2), Up, ["nut yoke", "deck"], end, lift)
    for x, y in M.NutScrews:
        end = ("nut", M.TongZ[1] - M.NutLow)
        S(
            "elevator nut",
            "elevator",
            3,
            10,
            (x, y, M.TongZ[1]),
            Down,
            ["nut yoke", "elevator nut"],
            end,
            ("nut yoke", "elevator nut"),
        )
    for x, y in M.HousHoles:
        S(
            "bushing housing",
            "elevator",
            4,
            8,
            (Xc + x, y, M.LB - 3.0),
            Up,
            ["bushing housing"],
            ("insert", "deck", 3.0),
            lift,
        )
    # ---- elevator post
    F = "fixed"
    post = ("elevator post", "elevator rail", "elevator post foot", "base front cross member", "base stub")
    for z in M.RailHoles:
        S(
            "elevator rail",
            F,
            3,
            8,
            (407.5, 158.8, z),
            Right,
            ["elevator rail"],
            ("slot", "elevator post", 3.5),
            ("elevator post",),
        )
    for z in (29.0, 42.0):
        S(
            "post foot to the post",
            F,
            4,
            20,
            (421.0, 133.8, z),
            Rear,
            ["elevator post foot"],
            ("slot", "elevator post", 15.0),
            post,
        )
    for x in (373.0, 389.0):
        S(
            "post foot to the base",
            F,
            4,
            10,
            (x, 138.8, 26.0),
            Down,
            ["elevator post foot"],
            ("slot", "base front cross member", 6.0),
            post,
        )
    end = ("tapped", "elevator post", M.CapT, 20.0)
    S("post cap", F, 5, 20, (421.0, 158.8, M.PostTop + M.CapT), Down, ["elevator post cap"], end, post, "flat")
    # ---- drive, put together on the bench
    drive = ("drive top", "elevator motor", "screw bearing F608")
    pulleys = ("elevator screw pulley", "elevator motor pulley", "elevator belt", "thrust washer M4")
    mx, my = M.MotorXY
    for a in (-15.5, 15.5):
        for b in (-15.5, 15.5):
            end = ("tapped", "elevator motor", 0.5 + M.MotorFace - M.MotorSeat, 4.5)
            S(
                "elevator motor",
                F,
                3,
                10,
                (mx + a, my + b, M.MotorSeat - 0.5),
                Up,
                ["drive top"],
                end,
                drive,
                washer=True,
            )
    for x, y in M.TrayBolts:
        S("drive tray", F, 4, 12, (x, y, 4.4), Up, ["drive tray"], ("insert", "drive top", 5.6), drive + pulleys)
    base = tuple(M.Members) + ("elevator post", "elevator post foot", "cassette seat")
    for x, y in M.LipHoles:
        S(
            "drive to the base",
            F,
            4,
            10,
            (x, y, 25.3),
            Down,
            ["drive top"],
            ("slot", "base", 5.3),
            base + drive,
            washer=True,
        )
    S(
        "home switch bracket",
        F,
        3,
        8,
        (*M.HomeHole, 19.3),
        Down,
        ["home switch bracket"],
        ("tapped", "drive top", 3.0, 6.3),
        drive,
    )
    for z in M.HomeSwitchHoles:
        pair = ("home switch", "home switch bracket")
        S("home switch", F, 2, 12, (M.HomeX, 182.1, z), Rear, list(pair), ("nut", 9.0), pair)
    # ---- far rod
    x, y = M.RodXY
    for dy in (-13.0, 13.0):
        S(
            "far rod foot",
            F,
            4,
            10,
            (254.8, y + dy, 10.0),
            Right,
            ["far rod foot"],
            ("slot", "base left rail", 5.2),
            ("far rod foot", "base left rail"),
        )
    top = I.Get("GantryMidTop") + M.TieSeat + 0.8
    for a, b in M.TieHoles:
        S(
            "far rod top tie",
            F,
            4,
            8,
            (a, b, top),
            Down,
            ["far rod top tie"],
            ("slot", "gantry", M.TieSeat + 0.8),
            ("far rod top tie",),
            "button",
            True,
        )
    for n, s in M.Straps.items():
        for a, b in s[4]:
            S(
                "straps",
                F,
                4,
                10,
                (a, b, I.Get("GantryLowTop") + 5.8),
                Down,
                [n],
                ("slot", ("gantry", "base"), 5.8),
                tuple(M.Straps) + tuple(M.Members),
                washer=True,
            )
    # ---- cassette
    cas = ("cassette foot", "cassette comb left", "cassette comb right", "cassette bar left", "cassette bar right")
    for s, side, way in (("L", "left", Right), ("R", "right", Left)):
        x0, x1 = M.BarX[s]
        seat = x0 if s == "L" else x1
        out = -0.8 if s == "L" else 0.8
        end = ("insert", "cassette foot", B.BarT + 0.8)
        for y in M.BarScrewY:
            at = (seat + out, y, 69.0)
            S("cassette bar, below", F, 4, 10, at, way, ["cassette bar " + side], end, cas, washer=True)
        end = ("tapped", "cassette comb " + side, B.BarT, B.CombX[s][1] - B.CombX[s][0])
        S(
            "comb on its bar",
            F,
            4,
            6,
            (seat, M.HangY, M.Z0 + M.HangV),
            way,
            ["cassette bar " + side],
            end,
            cas,
            "button",
        )
    for x, y in M.FootScrews:
        zs = B.FootTopIn - 5.0
        S(
            "cassette hold-down",
            F,
            4,
            16,
            (x, y, zs),
            Down,
            ["cassette foot"],
            ("insert", "cassette seat", zs - B.StubZ[1]),
            cas + ("cassette seat",),
        )
    for x, y in M.SeatScrews:
        at = (x, y, B.StubZ[0] + M.SeatT + 0.8)
        S(
            "cassette seat",
            F,
            4,
            12,
            at,
            Down,
            ["cassette seat"],
            ("slot", "base cassette member", M.SeatT + 0.8),
            ("cassette seat",),
            washer=True,
        )
    # ---- cable post
    for z in (195.0, 205.0):
        S(
            "cable clamp",
            F,
            4,
            12,
            (498.0, 283.2, z),
            Rear,
            ["cable clamp"],
            ("slot", "cable post", 6.8),
            ("cable clamp", "cable post"),
            washer=True,
        )
    for z in (M.SocketZ[0], M.SocketZ[2]):
        S(
            "socket holder",
            F,
            4,
            10,
            (498.0, 285.2, z),
            Rear,
            ["socket holder"],
            ("slot", "cable post", 4.8),
            ("socket holder", "cable post"),
            washer=True,
        )
    return T


def Rod(t, r, a, b):
    d = V(*t["way"])
    return Part.makeCylinder(r, b - a, V(*t["seat"]).add(V(d).multiply(a)), d)


def Solid(t):
    """The screw with its washer and nut."""
    r, h = Heads[(t["head"], t["d"])]
    if t["head"] == "flat":
        d = V(*t["way"])
        s = Part.makeCone(r, t["d"] / 2, r - t["d"] / 2, V(*t["seat"]), d).fuse(Rod(t, t["d"] / 2, 0.0, t["L"]))
    else:
        s = Rod(t, r, -h, 0.0).fuse(Rod(t, t["d"] / 2, 0.0, t["L"]))
    if t["washer"]:
        wr, wt = Washers[t["d"]]
        s = s.fuse(Rod(t, wr, 0.0, wt))
    if t["end"][0] == "nut":
        af, nh = Nuts[t["d"]]
        s = s.fuse(Rod(t, af / 2 / 0.866, t["end"][1], t["end"][1] + nh))
    return s


def Solids(group):
    return [(t["name"], Solid(t)) for t in Table() if t["group"] == group]


def Vol(a, b):
    return a.common(b).Volume if a.BoundBox.intersect(b.BoundBox) else 0.0


def Check():
    """Rows (name, ok, text) for every screw. The seat of a washer is its top, so its thickness counts to the length."""
    parts = Shapes()
    rows = []
    for t in Table():
        d, L, bad = t["d"], t["L"], []
        r, h = Heads[(t["head"], d)]
        wr, wt = Washers[d] if t["washer"] else (r, 0.0)
        flat = t["head"] == "flat"
        there = {n: s for n, s in parts.items() if n in t["there"] or n in t["thru"]}
        carrier = parts.get(t["thru"][0])
        if carrier is not None and not flat:
            ring = Rod(t, wr - 0.05, wt, wt + 0.1).cut(Rod(t, d / 2 + 0.7, wt - 1, wt + 1))
            got = Vol(ring, carrier) / ring.Volume
            if got < 0.45:
                bad.append("its head rests on %.0f %% of its ring" % (100 * got))
        over = Rod(t, r, -h, -0.02) if not flat else Rod(t, 0.2, -1.0, -0.02)
        if t["washer"]:
            over = over.fuse(Rod(t, wr, 0.0, wt - 0.02))
        shank = Rod(t, d / 2, 0.02, L + (0.0 if t["end"][0] == "nut" else 0.3))
        key = Rod(t, Key[d], -h - 25.0, -h if not flat else -0.1)
        kind = t["end"][0]
        holds = () if kind == "nut" else t["end"][1] if isinstance(t["end"][1], tuple) else (t["end"][1],)
        for n, s in there.items():
            v = Vol(over, s)
            if v > 0.01:
                bad.append("its head overlaps %s by %.2f" % (n, v))
            v = Vol(key, s)
            if v > 0.01:
                bad.append("no straight way for the key: %s" % n)
            if kind in ("tapped", "slot") and n.startswith(holds):
                continue
            v = Vol(shank, s)
            if v > 0.01:
                bad.append("its shank overlaps %s by %.2f" % (n, v))
        if kind == "insert":
            mouth = t["end"][2]
            thread = min(L, mouth + InsertL) - mouth
            hole = Rod(t, P["insD"] / 2 - 0.02, mouth + 0.02, mouth + InsertL)
            wall = Rod(t, P["insD"] / 2 + 0.8, mouth + 0.2, mouth + InsertL - 0.2).cut(
                Rod(t, P["insD"] / 2 + 0.02, mouth - 1, mouth + InsertL + 1)
            )
            if Vol(hole, parts[t["end"][1]]) > 0.01:
                bad.append("no room for its insert")
            have = Vol(wall, parts[t["end"][1]]) / wall.Volume
            if have < 0.95:
                bad.append("the insert's wall is there on %.0f %%" % (100 * have))
            text = "%.1f of thread in its insert" % thread
        elif kind == "nut":
            thread = L - t["end"][1]
            nh = Nuts[d][1]
            if thread < nh - 1e-6:
                bad.append("its nut is not full: %.2f short" % (nh - thread))
            nut = Rod(t, Nuts[d][0] / 2, t["end"][1] + 0.02, t["end"][1] + nh)
            for n, s in there.items():
                v = Vol(nut, s)
                if v > 0.01:
                    bad.append("its nut overlaps %s by %.2f" % (n, v))
            text = "tip %.1f past its nut" % (thread - nh)
        elif kind == "slot":
            thread = L - t["end"][2]
            lo, hi = SlotTip[d]
            if not lo - 1e-6 <= thread <= hi + 1e-6:
                bad.append("tip %.2f past the rail's face, wanted %.1f to %.1f" % (thread, lo, hi))
            text = "tip %.1f past the rail's face" % thread
        else:
            thread = L - t["end"][2]
            if thread > t["end"][3] + 0.15:
                bad.append("%.2f of thread, only %.2f deep" % (thread, t["end"][3]))
            text = "%.1f of thread in the %s" % (min(thread, t["end"][3]), t["end"][1])
        need = SheetThread if holds and holds[0].startswith("cassette comb") else MinThread[d]
        if kind != "slot" and thread < need - 1e-6:
            bad.append("only %.2f of thread" % thread)
        name = "%s, M%d x %d %s%s" % (t["name"], d, L, t["head"], " and washer" if t["washer"] else "")
        rows.append((name, not bad, "; ".join(bad) if bad else text))
    return rows


def Counts():
    """{what: (count, used for)}"""
    out = {}

    def Add(what, name, n=1):
        c, use = out.get(what, (0, []))
        out[what] = (c + n, use + ([name] if name not in use else []))

    kinds = dict(socket="socket head", button="button head", flat="countersunk")
    for t in Table():
        Add("M%d x %d %s" % (t["d"], t["L"], kinds[t["head"]]), t["name"])
        if t["washer"]:
            Add("M%d washer" % t["d"], t["name"])
        if t["end"][0] == "nut":
            Add("M%d nut" % t["d"], t["name"])
        if t["end"][0] == "slot":
            Add("M%d slide-in nut, 6 slot" % t["d"], t["name"])
        if t["end"][0] == "insert":
            Add("M4 heat-set insert, 6 long", t["name"])
    return out
