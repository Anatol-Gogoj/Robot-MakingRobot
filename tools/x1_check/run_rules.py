# One known-bad case for every rule of x1_check_lib.py, and a proof that none is missing.
# Run: freecadcmd run_rules.py   (from this folder; about a minute). Writes fixture_reports/rules.txt.
#
# Base() is a small correct joint and Lift() a small correct drive: both must pass with 0 FAIL. Each case changes one thing
# and must produce that rule's own message. Then the checker's source is read: every message it can file (self.R.Fail,
# bad.append, Conflicts.append, Errors.append) must have been produced and asserted by a case here. A new rule without a
# case, or a rule that was switched off, fails this test.
import os, sys, re, ast, math, time, traceback
Here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, Here)
sys.dont_write_bytecode = True
import FreeCAD as App
import Part
import x1_check_lib as CL
import x1_fixtures as FX

V = App.Vector
Box = FX.Box
Tap = {s: CL.FastData[s]["Tap"] for s in ("M3", "M5")}


# ---------------------------------------------------------------------------------------------- the two correct models
def Base(**k):
    """A 5052 sheet (.125 in, 60 x 40) on a tapped 6061 block, one M3 x 12. Every keyword changes one thing."""
    g = dict(stock=".125 in", t=3.175, size=(60.0, 40.0), at=(20.0, 20.0), dia=3.4, op="clear", hsize="M3", hk={}, cut=True,
             proc="laser", mat="5052-H32", pn="X1-sheet", pk={}, bmat="6061-T6", bz=-20.0, tap=Tap["M3"], depth=15.0, thr=None,
             bop="tap", bk={}, bcut=True, bproc="machined", bpn="X1-block", L=12.0, kind="shcs", end=None, load=None, dx=0.0,
             extra=None, stack=None, fsize="M3", washers=(), z=None, fm="R/m", bm="R/m", note="", blk=None)
    g.update(k)
    S = CL.Sub("R")
    S.mover("R/m")
    S.mover("R/n", joint=("prismatic", (0, 0, 1)))
    t, (w, d), (x, y) = g["t"], g["size"], g["at"]
    S.hole("R/h", "R/sheet", (x, y, t), (0, 0, -1), g["dia"], op=g["op"], size=g["hsize"], **g["hk"])
    sheet = Box(0, w, 0, d, 0, t)
    S.part("R/sheet", "Sheet", "plate", g["proc"], g["mat"], CL.CutHoles(sheet, S.holes_of("R/sheet")) if g["cut"] else sheet,
           "R/m", stock=g["stock"], vendor="SendCutSend", pn=g["pn"], **g["pk"])
    S.hole("R/t", "R/block", (x, y, 0), (0, 0, -1), g["tap"], depth=g["depth"], op=g["bop"], size="M3", thread_len=g["thr"], **g["bk"])
    block = g["blk"] or Box(0, 60, 0, 40, g["bz"], 0)
    S.part("R/block", "Block", "block", g["bproc"], g["bmat"], CL.CutHoles(block, S.holes_of("R/block")) if g["bcut"] else block,
           g["bm"], vendor="SendCutSend", pn=g["bpn"])
    S.fastener("R/s", g["fsize"], g["kind"], g["L"], (x + g["dx"], y, t if g["z"] is None else g["z"]), (0, 0, -1), g["fm"],
               [("R/sheet", "R/h")] if g["stack"] is None else g["stack"], g["end"] or (g["bop"], "R/block", "R/t"),
               washers=g["washers"], load_N=g["load"], note=g["note"])
    S.contact("R/sheet", "R/block", "sheet on the block", 0.05)
    S.state("S0", "assembled")
    S.sequence("static", ["S0"])
    if g["extra"]:
        g["extra"](S)
    return S


def Insert(**k):
    """Base with the block printed and a heat-set insert 94180A331 (5.7 long, hole 4.0) in it."""
    g = dict(bop="insert", tap=4.0, depth=9.0, bk=dict(insert=("94180A331", 5.7)), bmat="PETG", bproc="print", L=11.0)
    g.update(k)
    return Base(**g)


def Nut(**k):
    """Base clamping the block too (hole clear, 10 thick), an M3 x 20 into an ISO 4032 nut."""
    blk = k.pop("blk", None) or Box(0, 60, 0, 40, -10, 0)
    g = dict(bop="clear", tap=3.4, depth=None, L=20.0, blk=blk, stack=[("R/sheet", "R/h"), ("R/block", "R/t")], end=("nut", "ISO4032"))
    g.update(k)
    S = Base(**g)
    S.contact("R/s#nut", "R/block", "nut on the block", 0.05)
    return S


def Lift(extra=None, drive=None, joint=("prismatic", (0, 0, 1)), top=25.0, **k):
    """FX.Misc(True): a driven lift with home, ends and motor margin."""
    S = FX.Misc(True)
    S.Movers["M/lift"].Joint = joint if joint[0] == "fixed" else (joint[0], V(*joint[1]))
    S.Movers["M/lift"].Drive.update(drive or {})
    S.States["T"].Joints["M/lift"] = top
    if extra:
        extra(S)
    return S


def Edge(at=12.0, hi=40.0, **k):
    """A mover that homes in mid travel: its flag presses a switch from joint 12 up."""
    S = CL.Sub("E")
    S.mover("E/b")
    dr = dict(motor="E/mot", kind="rack", home_edges=[("E/sw", "E/flag", at)], ends=("E/lo", "E/hi"), travel=(0.0, 24.0))
    dr.update(k)
    S.mover("E/y", parent="E/b", joint=("prismatic", (0, 1, 0)), drive=dr)
    S.part("E/flag", "Fork flag", "flag", "print", "PETG", Box(0, 10, 0, 10, 0, 5), "E/y", vendor="in house", pn="X1-flag")
    S.part("E/sw", "Switch", "switch", "bought", "mixed", Box(2, 8, 22, 60, 5, 10), "E/b", vendor="Mouser", pn="X1-sw")
    S.part("E/mot", "Motor", "motor", "bought", "mixed", Box(40, 60, 0, 20, 0, 20), "E/b", vendor="StepperOnline", pn="X1-m")
    S.part("E/lo", "Low stop", "stop", "print", "PETG", Box(0, 10, -11, -1, 0, 5), "E/b", vendor="in house", pn="X1-lo")
    S.part("E/hi", "High stop", "stop", "print", "PETG", Box(0, 10, hi, hi + 10, 0, 4), "E/b", vendor="in house", pn="X1-hi")
    S.contact("E/flag", "E/sw", "flag slides under the switch", 0.05)
    S.state("A", "low", joints={"E/y": 0.0})
    S.state("B", "high", joints={"E/y": 24.0})
    S.sequence("run", ["A", "B"])
    return S


def Turn(gap, kind="mask"):
    """A disc on a turning arm passes a fixed post at 'gap' (payload rule 2.0)."""
    S = CL.Sub("T")
    S.mover("T/b")
    S.mover("T/arm", parent="T/b", joint=("revolute", (0, 0, 0), (0, 0, 1)))
    S.payload("T/p", kind, solid=Part.makeCylinder(5, 4, V(30, 0, 0)), tol=0.0)
    r = 35.0 + gap
    S.part("T/post", "Post", "post", "print", "PETG", Box(r / math.sqrt(2), r / math.sqrt(2) + 5, r / math.sqrt(2), r / math.sqrt(2) + 5,
                                                         0, 4), "T/b", vendor="in house", pn="X1-post", tol=0.0)
    for key, a in (("A0", 0.0), ("A1", 90.0)):
        S.state(key, key, joints={"T/arm": a}, payloads={"T/p": ("T/arm", App.Placement())})
    S.sequence("turn", ["A0", "A1"])
    return S


def Pay(gap, tol=0.2, seq=None, jump=0.0):
    """A payload 'gap' over a fixed shelf; tolerance chain: shelf 0.2, payload tol."""
    S = CL.Sub("P")
    S.mover("P/b", pos_tol=0.0)
    S.mover("P/z", joint=("prismatic", (0, 0, 1)), pos_tol=0.0)
    S.part("P/shelf", "Shelf", "shelf", "print", "PETG", Box(-20, 20, -20, 20, -5, 0), "P/b", vendor="in house", pn="X1-shelf")
    S.payload("P/m", "mask", solid=Part.makeCylinder(10, 3), tol=tol)
    S.state("S0", "hold", payloads={"P/m": ("P/b", App.Placement(V(0, 0, gap), App.Rotation()))})
    S.state("S1", "lift", joints={"P/z": 0.0 if not seq else 5.0}, payloads={
        "P/m": ("P/z", App.Placement(V(0, 0, gap + jump), App.Rotation()))})
    S.sequence("run", ["S0", "S1"])
    return S


def Profile(change=None):
    """A stand-in that holds every cover of X1Profile; 'change' spoils one."""
    S = CL.Sub("Q")
    S.mover("Q/b")
    dr = dict(motor="Q/mot", kind="rack", home_edges=[], ends=("Q/a", "Q/c"))
    S.mover("Q/deck", joint=("prismatic", (0, 0, 1)))
    S.mover("Q/fork", parent="Q/deck", joint=("prismatic", (0, 1, 0)))
    S.mover("Q/head", joint=("prismatic", (1, 0, 0)))
    S.part("Q/ring", "Head", "head", "ref", "mixed", Box(900, 910, 0, 10, 0, 10), "Q/head")
    f = [S.payload("Q/f%02d" % i, "cartridge", solid=Part.makeBox(1, 1, 1)) for i in range(41)]
    s = [S.payload("Q/s%02d" % i, "cartridge", solid=Part.makeBox(1, 1, 1)) for i in range(41)]
    S.payload("Q/mask", "mask", solid=Part.makeBox(1, 1, 1))
    full = {k: ("Q/b", App.Placement(V(0, 0, 5.0 * i), App.Rotation())) for i, k in enumerate(f)}
    full.update({k: ("Q/b", App.Placement(V(100, 0, 5.0 * i), App.Rotation())) for i, k in enumerate(s)})
    on = dict(full)
    on["Q/mask"] = ("Q/fork", App.Placement(V(400, 0, 0), App.Rotation()))
    for d in (0, 100, 200):
        for y in (0, 100):
            S.state("D%dF%d" % (d, y), "deck %d, fork %d" % (d, y), joints={"Q/deck": float(d), "Q/fork": float(y)}, payloads=on)
        S.sequence("fork%d" % d, ["D%dF0" % d, "D%dF100" % d])
    for y in (0, 100):
        S.sequence("deck%d" % y, ["D0F%d" % y, "D100F%d" % y, "D200F%d" % y])
    C = {}
    for nm, rq in CL.X1Profile.items():
        base = {}
        if rq.get("carrier"):
            base = dict(payloads=["Q/mask"], carrier="Q/fork")
        elif rq.get("count"):
            base = dict(payloads={"fresh_stack_full": ["Q/f*"], "spent_stack_full": ["Q/s*"]}.get(nm, ["Q/f*", "Q/s*"]), count=rq["count"])
        forks = rq.get("swept") and (nm.endswith(("_empty", "_mask")) and nm.startswith("slot") or nm.startswith("fork"))
        if rq.get("swept"):
            base["swept"] = ("Q/fork", 0.0, 100.0) if forks else ("Q/deck", 0.0, 200.0)
        C[nm] = []
        for v in (0.0, 100.0, 200.0)[:rq.get("times", 1)]:
            jn = {"Q/deck": v} if forks or not rq.get("swept") else {"Q/fork": 100.0}
            C[nm].append(dict(base, joints=dict(jn, **{"Q/head": 0.0})) if rq.get("joints") else dict(base))
    if change:
        change(S, C)
    for n, cs in C.items():
        for c in cs:
            S.cover(n, **c)
    return S


def With(S, fn):
    fn(S)
    return S


def Two(f):
    """Two copies of one sub, the second changed by f."""
    a, b = Base(), Base()
    f(b)
    return [a, b]


def Broken(*a, **k):
    return None, "forced by the test"


def BendSheet(**k):
    """Base's sheet as a bent part: a 20 flange down at x 60."""
    solid = Box(0, 60, 0, 40, 0, 3.175).fuse(Box(56.825, 60, 0, 40, -20, 3.175)).removeSplitter()
    g = dict(proc="bend", pk=dict(bends=1, flange_max=20.0, flanges=[("f", 20.0)], bend_lines=[((58, 0, 0), (58, 40, 0))]))
    g.update(k.pop("g", {}))
    S = Base(blk=Box(0, 54, 0, 40, -20, 0), **g)
    hs = S.holes_of("R/sheet")
    S.Parts["R/sheet"].Solid = CL.CutHoles(k.get("solid", solid), hs)
    return S


def Pem(**k):
    """An M3 x 12 through a 5 thick printed cover into an F-M3-1 in the .080 sheet."""
    g = dict(size=(60.0, 40.0), at=(20.0, 20.0), L=10.0, stock=".080 in", note="", pem=("F-M3-1", 2.032), dia=0.172 * 25.4)
    g.update(k)
    t = CL.Gauge[g["stock"]]
    S = CL.Sub("R")
    S.mover("R/m")
    w, d = g["size"]
    x, y = g["at"]
    S.hole("R/p", "R/sheet", (x, y, 0), (0, 0, -1), g["dia"], op="pem", size="M3", pem=g["pem"])
    S.part("R/sheet", "Sheet", "plate", "laser", "5052-H32", CL.CutHoles(Box(0, w, 0, d, -t, 0), S.holes_of("R/sheet")), "R/m",
           stock=g["stock"], vendor="SendCutSend", pn="X1-sheet")
    S.hole("R/c", "R/cover", (x, y, 5), (0, 0, -1), 3.4, op="clear", size="M3")
    S.part("R/cover", "Cover", "cover", "print", "PETG", CL.CutHoles(Box(x - 8, x + 8, y - 8, y + 8, 0, 5), S.holes_of("R/cover")),
           "R/m", vendor="in house", pn="X1-cover")
    S.fastener("R/s", "M3", "shcs", g["L"], (x, y, 5), (0, 0, -1), "R/m", [("R/cover", "R/c")], ("pem", "R/sheet", "R/p"), note=g["note"])
    S.contact("R/cover", "R/sheet", "cover on the sheet", 0.05)
    S.state("S0", "assembled")
    S.sequence("static", ["S0"])
    return S


def Set(obj, **k):
    for a, b in k.items():
        setattr(obj, a, b)


def Big(x, y, z, at=0.0):
    """A printed part of the given size on its own."""
    S = CL.Sub("B")
    S.mover("B/m")
    S.part("B/p", "Print", "print", "print", "PETG", Part.makeBox(x, y, z, V(at, 0, 0)), "B/m", vendor="in house", pn="X1-big")
    S.state("S0", "there")
    S.sequence("static", ["S0"])
    return S


# ---------------------------------------------------------------------------------------------- must pass
Good = [("joint", lambda: Base()), ("insert joint", lambda: Insert()), ("nut joint", lambda: Nut()), ("pem joint", lambda: Pem()),
        ("bent sheet", lambda: BendSheet()), ("lift", lambda: Lift()), ("home edge in mid travel", lambda: Edge()),
        ("payload at 2.0", lambda: Pay(2.0, tol=0.2)), ("payload at 1.0 worst case", lambda: Pay(2.0, tol=0.8)),
        ("turning payload at 2.1", lambda: Turn(2.1)), ("print 256 long", lambda: Big(256, 20, 20)), ("hole just 2 t from an edge", lambda: Base(at=(20.0, 8.06))),
        ("hole just 8 from a bend", lambda: BendSheet(g=dict(at=(48.25, 20.0)))), ("pem just 2 t from an edge", lambda: Pem(at=(20.0, 6.26))),
        ("two subs", lambda: [Base(), Big(20, 20, 20, at=500.0)])]

FL = lambda S: S.Movers["M/lift"].Drive
E1 = "94180A331"
# (name, build, regexes that must be found[, profile[, {lib name: replacement}]])
Cases = [
    # ids, references, merges
    ("id prefix", lambda: With(Base(), lambda S: S.mover("Z/x")), [r"mover id 'Z/x' does not start with 'R/'"]),
    ("process", lambda: With(Base(), lambda S: S.part("R/q", "q", "q", "carved", "PETG", Box(80, 85, 0, 5, 0, 5), "R/m", pn="X1-q")),
     [r"part R/q: process 'carved' is not one of"]),
    ("contact pattern", lambda: With(Base(), lambda S: S.contact("R/*", "R/block", "x", 1)), [r"contact R/\* - R/block: patterns are not allowed"]),
    ("engage pattern", lambda: With(Pay(2.0), lambda S: S.engage("P/*", "P/m", "x", 1, ["S0"], 0.1)), [r"engage P/\* - P/m: patterns are not allowed"]),
    ("engage without allowance", lambda: With(Pay(2.0), lambda S: S.engage("P/shelf", "P/m", "x", 1, ["S0"], None)),
     [r"engage P/shelf - P/m: approach_min must be given"]),
    ("id in two subs", lambda: Two(lambda S: None), [r"part id 'R/sheet' given twice"]),
    ("sequence differs", lambda: Two(lambda S: S.sequence("static", ["S0", "S0"])), [r"sequence 'static' differs between subs"]),
    ("rest state missing", lambda: With(Base(), lambda S: S.rest("NOPE")), [r"sub R: its rest state 'NOPE' is not defined"]),
    ("no rest state", lambda: FX.Rest("norest"), [r"sub P has no rest state, so state 'LO' of another sub was checked without its"]),
    ("id taken twice", lambda: FX.SameId(), [r"id 'M/lip' is both a part and a fastener: parts, fasteners and payloads share one"]),
    ("part on no mover", lambda: With(Base(), lambda S: Set(S.Parts["R/block"], Mover="R/none")), [r"part R/block: mover 'R/none' not defined"]),
    ("contact twice", lambda: With(Base(), lambda S: S.contact("R/block", "R/sheet", "again", 1)), [r"contact R/sheet - R/block listed twice|contact R/block - R/sheet listed twice"]),
    ("contact names nothing", lambda: With(Base(), lambda S: S.contact("R/block", "R/none", "x", 1)), [r"contact names 'R/none', which is no part, screw or payload"]),
    ("engage without payload", lambda: With(Base(), lambda S: S.engage("R/s", "R/sheet", "x", 1, ["S0"], 0.1)), [r"engage R/s - R/sheet: neither is a payload"]),
    ("engage state missing", lambda: With(Pay(2.0), lambda S: S.engage("P/shelf", "P/m", "x", 1, ["NOPE"], 0.1)), [r"engage P/shelf - P/m names state 'NOPE', not defined"]),
    ("sequence state missing", lambda: With(Base(), lambda S: S.sequence("static", ["S0", "NOPE"])), [r"sequence static names state 'NOPE', which is not defined"]),
    ("state in no sequence", lambda: With(Base(), lambda S: S.state("S9", "never")), [r"state S9 is in no sequence: the motion into and out of it is never swept"]),
    ("own param twice", lambda: With(Base(), lambda S: (S.param("pitch", 1.0, "mm", "a"), S.param("pitch", 2.0, "mm", "b"))),
     [r"param pitch: 1\.0 mm \(R, a\) vs 2\.0 \(R, b\)"]),
    ("shared param", lambda: FX.TNutRules("param"), [r"param Slot2020Lip: F gives 2\.0, the shared value is 1\.8"]),
    ("declared conflict", lambda: With(Base(), lambda S: S.conflict("two parts want one place", "#1")), [r"^CONFLICT R: two parts want one place \(#1\)"]),
    ("owed of kind design", lambda: FX.Misc(False), [r"filed as OWED with kind 'design', which is a design clash, not a missing"]),
    ("owed hides a fail", lambda: FX.Misc(False), [r"OWED item hides 1 failing check\(s\), so it is a FAIL"]),
    # pairs
    ("geometry error", lambda: Two(lambda S: None)[0:1], [r"state S0: .* geometry error, nothing proved \(forced by the test\)"], None, {"SafeCommonVol": Broken}),
    ("screw bites its hole", lambda: Base(dx=0.5), [r"R/s overlap [\d.]+ mm3 over its joint allowance|overlap [\d.]+ mm3 over its joint allowance"]),
    ("listed contact too deep", lambda: With(Base(), lambda S: Set(S.Parts["R/block"], Solid=Box(0, 60, 0, 40, -20, 0.5))),
     [r"listed contact R/(sheet - R/block|block - R/sheet) at [\d.]+ mm3, over its 0\.050"]),
    ("engagement strikes", lambda: FX.Engage(-0.3), [r"E/(tine strikes E/mask|mask strikes E/tine) outside its engaged states"]),
    ("engagement too near", lambda: FX.Engage(0.85), [r"approach gap E/(mask - E/tine|tine - E/mask) 0\.850 nominal, 0\.050 worst case"]),
    ("payload overlap", lambda: Pay(-0.5), [r"state S0: payload overlap P/(shelf - P/m|m - P/shelf)"]),
    ("payload under 2.0", lambda: Pay(1.999), [r"payload gap P/(shelf - P/m|m - P/shelf) 1\.9990, under 2\.0 nominal"]),
    ("payload under 1.0 worst case", lambda: Pay(2.0, tol=0.81), [r"payload gap P/(shelf - P/m|m - P/shelf) 2\.000 nominal, 0\.990 worst case, under 1\.0"]),
    ("parts overlap", lambda: With(Base(), lambda S: S.part("R/q", "q", "q", "print", "PETG", Box(50, 55, 30, 35, -5, 1), "R/m", pn="X1-q")),
     [r"state S0: R/(sheet x R/q|block x R/q) overlap [\d.]+ mm3 \(no listed contact\)"]),
    ("payload jumps", lambda: Pay(2.0, jump=0.02), [r"payload P/m jumps 0\.020 at its hand-off"]),
    ("turning payload too near", lambda: Turn(1.9), [r"T/(p - T/post|post - T/p) gap bound [\d.]+ between samples"]),
    ("sweep not proven", lambda: Turn(2.001), [r"UNPROVEN after \d+ samples: gap bound"], None, {"MaxEvalsPerPair": 4}),
    # holes
    ("hole in no part", lambda: With(Base(), lambda S: S.hole("R/x", "R/none", (0, 0, 0), (0, 0, 1), 3.4, purpose="p")), [r"hole R/x: part 'R/none' not defined"]),
    ("clearance dia", lambda: Base(dia=3.7), [r"hole R/h .*: clear 3\.70 outside ISO 273 3\.2\.\.3\.6 for M3"]),
    ("tap dia", lambda: Base(tap=Tap["M3"] + 0.13), [r"hole R/t .*: tap hole 2\.63, M3 tap drill 2\.50"]),
    ("pem unknown", lambda: Pem(pem=("X-1", 2.032)), [r"hole R/p .*: pem hole without a known nut"]),
    ("pem dia", lambda: Pem(dia=4.5), [r"hole R/p .*: pem hole 4\.50, F-M3-1 needs 4\.37"]),
    ("insert unknown", lambda: Insert(bk=dict(insert=("X-1", 5.7))), [r"hole R/t .*: insert hole without a known insert"]),
    ("insert dia", lambda: Insert(tap=4.2), [r"hole R/t .*: insert hole 4\.20, 94180A331 needs 4\.00"]),
    ("hole in the air", lambda: With(Base(), lambda S: S.hole("R/x", "R/block", (200, 200, 0), (0, 0, -1), 3.4, purpose="p")), [r"hole R/x .*: no material round the hole"]),
    ("bore probe fails", lambda: Base(), [r"hole R/h .*: bore probe failed \(forced by the test\)"], None, {"SafeCommonVol": Broken}),
    ("hole not cut", lambda: Base(bcut=False), [r"hole R/t .*: the bore is not cut: [\d.]+ mm3 of material"]),
    ("thin wall", lambda: With(Base(), lambda S: (S.hole("R/x", "R/block", (60 - 1.7 - 0.9, 20, 0), (0, 0, -1), 3.4, depth=10, purpose="p"),
                                                Set(S.Parts["R/block"], Solid=CL.CutHoles(S.Parts["R/block"].Solid, [S.Holes["R/x"]])))),
     [r"hole R/x .*: wall under 1\.0 round the hole"]),
    ("blind depth", lambda: Base(bz=-14.0), [r"hole R/t .*: blind depth 15\.00 but the material ends at 14\.00"]),
    ("unused hole", lambda: With(Base(), lambda S: (S.hole("R/x", "R/block", (45, 20, 0), (0, 0, -1), 3.4, depth=10),
                                                  Set(S.Parts["R/block"], Solid=CL.CutHoles(S.Parts["R/block"].Solid, [S.Holes["R/x"]])))),
     [r"hole R/x .*: no fastener uses it and it has no purpose"]),
    # fasteners
    ("stack part missing", lambda: Base(stack=[("R/none", "R/h")]), [r"fastener R/s .*: stack part 'R/none' not defined"]),
    ("two movers", lambda: Base(bm="R/n"), [r"fastener R/s .*: joins R/block on mover R/n, the screw is on R/m"]),
    ("hole of another part", lambda: Base(stack=[("R/sheet", "R/t")]), [r"fastener R/s .*: stack hole 'R/t' is not a hole of R/sheet"]),
    ("hole of another size", lambda: Base(hsize="M4", dia=4.5), [r"fastener R/s .*: hole R/h is M4, the screw M3"]),
    ("off its hole", lambda: Base(dx=0.06), [r"fastener R/s .*: off its hole R/h: 0\.060 off the axis"]),
    ("no face for the nut", lambda: Nut(blk=Box(100, 110, 100, 110, -10, 0)), [r"fastener R/s .*: no far face found for the nut"]),
    ("too short for the nut", lambda: Nut(L=16.0), [r"fastener R/s .*: 16\.00 long, the nut needs 16\.\d+"]),
    ("nut proof", lambda: Nut(load=4000.0), [r"fastener R/s .*: nut proof \d+ N under 1\.3 x 4000 N"]),
    ("no end", lambda: Base(end=("glue",)), [r"fastener R/s .*: no valid end \(CONTRACT 3\)"]),
    ("washer under a flat head", lambda: With(FX.Heads("flat"), lambda S: Set(S.Fasts["H/scr"], Washers=[("head", "M5")])), [r"fastener H/scr .*: a flat head takes no head washer"]),
    ("washer not seated", lambda: FX.Heads("washer_p0"), [r"fastener H/scr .*: head washer not seated on H/plate"]),
    ("flat head not sunk", lambda: FX.Heads("flat_uncut"), [r"fastener H/scr .*: flat head not sunk: [\d.]+ mm3 of H/plate"]),
    ("flat head not seated", lambda: FX.Heads("flat_deep"), [r"fastener H/scr .*: flat head not seated: the countersink of H/plate"]),
    ("flat head proud", lambda: FX.Heads("flat_proud"), [r"fastener H/scr .*: flat head stands 0\.50 proud of H/plate"]),
    ("head not seated", lambda: Base(z=4.0), [r"fastener R/s .*: head not seated on R/sheet"]),
    # thread engagement
    ("tap end in a clear hole", lambda: Base(bop="clear", tap=3.4, end=("tap", "R/block", "R/t")), [r"fastener R/s .*: ends in tap but hole R/t is 'clear'"]),
    ("too little thread", lambda: Base(L=8.0), [r"fastener R/s .*: Le 4\.3\d in R/block's thread \(4\.8\d engaged less 0\.5 lead-in\), needs 4\.50"]),
    ("on the floor of a tapped hole", lambda: Base(L=18.0), [r"fastener R/s .*: tip 18\.00 past the blind hole's floor 18\.1\d less 0\.5"]),
    ("insert end in a tap hole", lambda: Base(end=("insert", "R/block", "R/t")), [r"fastener R/s .*: ends in insert but hole R/t is 'tap'"]),
    ("insert length", lambda: Insert(bk=dict(insert=(E1, 5.0))), [r"fastener R/s .*: insert length 5\.00 differs from 94180A331's 5\.70"]),
    ("insert hole too shallow", lambda: Insert(depth=5.0, L=7.0), [r"fastener R/s .*: insert hole 5\.00 deep for a 5\.70 insert"]),
    ("too little thread in the insert", lambda: Insert(L=7.0), [r"fastener R/s .*: Le 3\.3\d in the insert \(3\.8\d engaged less 0\.5 lead-in\), needs 4\.50"]),
    ("on the floor of an insert hole", lambda: Insert(L=12.0), [r"fastener R/s .*: tip 12\.00 past the insert hole's floor less 0\.5"]),
    ("pem sheet too thin", lambda: Pem(stock=".040 in", pem=("F-M3-1", 1.016)), [r"fastener R/s .*: F-M3-1 needs 1\.50 sheet, R/sheet is \.040 in"]),
    ("short of the pem", lambda: Pem(L=8.0), [r"fastener R/s .*: tip 8\.00 past the PEM's far face 7\.03: needs 8\.03"]),
    ("t-nut with its own slot", lambda: FX.TNutRules("old"), [r"F/scr_a: T-nut joint gives its own slot numbers"]),
    ("t-nut roll-in", lambda: FX.TNutRules("rollin"), [r"fastener F/scr_a .*: T-nut B0DX7B5ZNN is a roll-in spring T-nut: loose in this rail"]),
    ("t-nut unknown", lambda: FX.CornerBracket(12.5, nut="HN-X"), [r"fastener F/scr_a .*: T-nut 'HN-X' is not a known hammer-head nut"]),
    ("t-nut of another size", lambda: With(FX.CornerBracket(12.5), lambda S: Set(S.Fasts["F/scr_a"], Size="M4")), [r"fastener F/scr_a .*: T-nut HNTAP5-5 is M5, the screw M4"]),
    ("slot of another width", lambda: With(FX.CornerBracket(12.5), lambda S: Set(S.Holes["F/rail_slot"], Dia=8.2)), [r"F/scr_a: slot hole F/rail_slot is 8\.20 wide; the shared slot opening is 6\.2"]),
    ("short of the t-nut", lambda: With(FX.CornerBracket(12.5), lambda S: Set(S.Fasts["F/scr_a"], L=7.5)), [r"fastener F/scr_a .*: tip 7\.50 short of the end of HNTAP5-5's thread 8\.00"]),
    ("bottoms in the slot", lambda: With(FX.CornerBracket(12.5), lambda S: Set(S.Fasts["F/scr_a"], L=8.95)), [r"fastener F/scr_a .*: tip 8\.95 past the profile core 9\.10 less 0\.2"]),
    ("no yield", lambda: Base(bmat="nylon", load=10.0), [r"fastener R/s .*: no yield for nylon: strip not checked"]),
    ("thread strips", lambda: Base(load=6000.0), [r"fastener R/s .*: strip \d+ N under 1\.3 x 6000 N"]),
    # process and DFM
    ("unknown material", lambda: Base(bmat="unobtainium"), [r"R/block \(machined\): material 'unobtainium' not in the density table"]),
    ("unknown gauge", lambda: Base(stock=".100 in"), [r"R/sheet \(laser\): stock '\.100 in' is not a SendCutSend gauge"]),
    ("not flat", lambda: Base(t=3.3), [r"R/sheet \(laser\): thicker than its gauge but filed as flat laser"]),
    ("bend without flanges", lambda: BendSheet(g=dict(pk=dict(bends=1))), [r"R/sheet \(bend\): bent part with no flanges given"]),
    ("over 30 in", lambda: Base(size=(764.0, 40.0)), [r"R/sheet \(laser\): over 30 in"]),
    ("under the minimum part", lambda: Base(size=(60.0, 9.5), at=(20.0, 4.75)), [r"R/sheet \(laser\): under SendCutSend's minimum part"]),
    ("flange too short", lambda: BendSheet(g=dict(pk=dict(bends=1, flanges=[("f", 12.0)]))), [r"R/sheet \(bend\): flange f 12\.00 under SendCutSend's 12\.09"]),
    ("hole under the gauge", lambda: With(Base(), lambda S: (S.hole("R/x", "R/sheet", (45, 20, 3.175), (0, 0, -1), 3.1, purpose="p"),
                                                           Set(S.Parts["R/sheet"], Solid=CL.CutHoles(S.Parts["R/sheet"].Solid, [S.Holes["R/x"]])))),
     [r"R/sheet \(laser\): hole R/x 3\.10 under the sheet thickness"]),
    ("2 t to an edge", lambda: Base(at=(20.0, 7.9)), [r"R/sheet \(laser\): hole R/h under 2 t of sheet to an edge or another cut"]),
    ("tap not offered", lambda: With(Base(stock=".040 in", t=1.016), lambda S: (S.hole("R/x", "R/sheet", (45, 20, 1.016), (0, 0, -1), Tap["M3"], op="tap", purpose="p"),
                                                                             Set(S.Parts["R/sheet"], Solid=CL.CutHoles(S.Parts["R/sheet"].Solid, [S.Holes["R/x"]])))),
     [r"R/sheet \(laser\): hole R/x: M3 tap not offered in \.040 in"]),
    ("tap into an edge", lambda: With(Base(stock=".250 in", t=6.35), lambda S: (S.hole("R/x", "R/sheet", (60, 20, 3.175), (-1, 0, 0), Tap["M3"], op="tap", purpose="p"),
                                                                            Set(S.Parts["R/sheet"], Solid=CL.CutHoles(S.Parts["R/sheet"].Solid, [S.Holes["R/x"]])))),
     [r"R/sheet \(laser\): hole R/x: tap runs [\d.]+ through the part: an edge, not a face"]),
    ("pem near an edge", lambda: Pem(at=(20.0, 5.8)), [r"R/sheet \(laser\): hole R/p: F-M3-1 under 5\.99 from an edge"]),
    ("hole near a bend", lambda: BendSheet(g=dict(at=(48.5, 20.0))), [r"R/sheet \(bend\): hole R/h: its edge is 7\.8 from a bend's centre line \(min 8\.0\)"]),
    ("print too big", lambda: Big(257, 257, 20), [r"B/p \(print\): over the P1S 256 bed in every orientation"]),
    ("print too long", lambda: Big(257, 20, 20), [r"B/p \(print\): over the P1S 256 bed \(lay it down"]),
    ("no part number", lambda: Base(bpn=""), [r"R/block \(machined\): no part number and no NO_PN flag"]),
    ("NO_PN without a reason", lambda: Base(bpn="NO_PN"), [r"R/block \(machined\): NO_PN without a reason in its note"]),
    # drives
    ("no home", lambda: FX.Misc(False), [r"drive M/lift: drive has no 'home': it cannot home", r"drive M/lift: drive has no 'ends': nothing stops it"]),
    ("fixed joint driven", lambda: Lift(joint=("fixed",)), [r"drive M/lift: a driven mover with a fixed joint"]),
    ("home names nothing", lambda: Lift(drive=dict(home=("M/none", "M/lip", "M/flag", "H"))), [r"drive M/lift: drive names part 'M/none', which is not defined"]),
    ("home state missing", lambda: Lift(drive=dict(home=("M/sw", "M/lip", "M/flag", "NOPE"))), [r"drive M/lift: home state 'NOPE' not defined"]),
    ("off its stop at home", lambda: Lift(lambda S: S.States["H"].Joints.update({"M/lift": 0.03})), [r"drive M/lift: at home \(H\) the flag M/flag is 0\.030 off its home stop M/lip"]),
    ("switch not pressed", lambda: Lift(lambda S: Set(S.Parts["M/sw"], Solid=Box(-9, -6, -5, 5, -6, -1))), [r"drive M/lift: at home \(H\) the flag M/flag is 1\.000 off its switch M/sw: it never presses it"]),
    ("too near its end stop", lambda: Lift(lambda S: Set(S.Parts["M/stopHi"], Solid=Box(-10, 10, -10, 10, 35.2, 40))), [r"drive M/lift: at T \(joint 25\.00, an extreme\) the flag is 0\.200 from end stop M/stopHi"]),
    ("home in mid travel", lambda: Lift(lambda S: (S.state("L", "below", joints={"M/lift": -6.0}), S.sequence("more", ["H", "L"]))), [r"drive M/lift: the home state's joint 0\.00 is neither the lowest nor the highest"]),
    ("motor margin", lambda: Lift(drive=dict(extra_mass_g=2600.0)), [r"drive M/lift: motor margin 1\.[0-4]\d at mu 0\.20, under 1\.5"]),
    ("no self-locking", lambda: Lift(drive=dict(lead=4.0)), [r"drive M/lift: not self-locking with margin: needs mu over 0\.1\d\d"]),
    ("edge names nothing", lambda: Edge(home_edges=[("E/none", "E/flag", 12.0)]), [r"drive E/y: home edge at 12\.00 names part 'E/none' or 'E/flag', which is not defined"]),
    ("no edge there", lambda: Edge(at=5.0), [r"drive E/y: no switch edge at 5\.00: the flag E/flag is off the switch E/sw on both sides"]),
    ("edge drive end stop missing", lambda: Edge(ends=("E/lo", "E/none")), [r"drive E/y: drive names end stop 'E/none', which is not defined"]),
    ("edge drive near its stop", lambda: Edge(hi=34.2), [r"drive E/y: at B \(joint 24\.00, an end of its travel\) it is 0\.200 from end stop E/hi"]),
    ("margin", lambda: With(Base(), lambda S: S.margin("R/mg", 1.49, 1.5, "x")), [r"margin R/mg 1\.49 x under its required 1\.5"]),
    # covers
    ("cover payload missing", lambda: With(Base(), lambda S: S.cover("c", payloads=["R/none"])), [r"cover c \(R\): payload 'R/none' matches nothing"]),
    ("cover without a count", lambda: With(Pay(2.0), lambda S: S.cover("c", payloads=["P/*"])), [r"cover c \(P\): 'P/\*' needs a count"]),
    ("cover mover missing", lambda: With(Base(), lambda S: S.cover("c", joints={"R/none": 1})), [r"cover c \(R\): mover 'R/none' not defined"]),
    ("cover state missing", lambda: With(Base(), lambda S: S.cover("c", states=["NOPE"])), [r"cover c \(R\): state 'NOPE' not defined"]),
    ("cover state does not hold", lambda: With(Base(), lambda S: S.cover("c", states=["S0"], joints={"R/n": 5.0})), [r"cover c \(R\): state S0 does not hold it"]),
    ("cover not swept", lambda: FX.Press("still"), [r"cover deck_travel_during_press \(H\): the motions cover H/deck only to 0\.00"]),
    ("cover held by no state", lambda: FX.Stack("short"), [r"cover stack_full \(P\): no state holds it \(the most payloads any state holds is 4 of the 10 needed"]),
    ("profile cover missing", lambda: Profile(lambda S, C: C.pop("spent_stack_full")), [r"required cover spent_stack_full is missing"], "X1"),
    ("profile count", lambda: Profile(lambda S, C: C["fresh_stack_full"][0].update(count=40)), [r"cover fresh_stack_full asks for 40 payloads, the X1 profile needs 41"], "X1"),
    ("profile swept", lambda: Profile(lambda S, C: C["deck_travel_during_press"][0].pop("swept")), [r"cover deck_travel_during_press must be swept="], "X1"),
    ("profile carrier", lambda: Profile(lambda S, C: C["fork_travel_during_press"][0].pop("carrier")), [r"cover fork_travel_during_press must name its carrier"], "X1"),
    ("profile joints", lambda: Profile(lambda S, C: C["head_press_path"][0].pop("joints")), [r"cover head_press_path must name its joint values"], "X1"),
    ("profile poses", lambda: Profile(), [r"cover head_press_path has \d different poses, the X1 profile needs 9"], "X1",
     {"X1Profile": dict(CL.X1Profile, head_press_path=dict(joints=True, states=9, why="test"))}),
    ("profile times", lambda: Profile(lambda S, C: C["slot_A_top_mask"].pop()), [r"cover slot_A_top_mask is given for 2 different conditions, the X1 profile needs 3"], "X1"),
    ("profile times, same twice", lambda: Profile(lambda S, C: C["slot_A_top_mask"].__setitem__(2, C["slot_A_top_mask"][1])),
     [r"cover slot_A_top_mask is given for 2 different conditions, the X1 profile needs 3"], "X1"),
    ("profile travel", lambda: Lift(), [r"drive M/lift gives no travel=\(low, high\), so nothing shows that its lowest"], "X1"),
    ("travel not reached", lambda: FX.Travel(40.0), [r"the states move M/lift over 0\.00\.\.25\.00 only, its travel is 0\.00\.\.40\.00"]),
]

# numbers that a report must give, not only its FAILs: (name, build, regexes on the report's text)
Reports = [
    ("least gap of a contact that never touches", lambda: FX.Guide(), [r"M/flag - M/rod: .*UNUSED: never within 0\.01 in any state; least gap 0\.500 in state H",
                                                                     r"contact M/flag - M/rod is listed but never touches: least gap 0\.500"]),
    ("payload gap with its chain", lambda: Pay(2.0, tol=0.3), [r"2\.000 nom\s+1\.500 worst\s+P/m - P/shelf .*chain .*P/(m|shelf) 0\.[23]0"]),
    ("engagement's least gap", lambda: FX.Engage(1.0), [r"E/tine - E/mask: engaged in T, S, O .*least gap 1\.000 nominal, 0\.200 worst case \(allowance 0\.10"]),
    ("motor margin", lambda: Lift(), [r"M/lift: \d+ g, F [\d.]+ N, mu 0\.15, needs .* margin [\d.]+", r"self-locking needs thread mu over 0\.088 \(1 start\)"]),
    ("switch at home", lambda: Lift(), [r"M/lift home H: flag M/flag to stop 0\.000, on switch M/sw 15\.000 mm3"]),
    ("assumed inputs are OWED", lambda: FX.Misc(True), [r"margin M/tab rests on ASSUMED yield", r"process tolerance print 0\.20", r"payload masses|first print of the stop lips"]),
    ("t-nut thread is OWED", lambda: FX.CornerBracket(12.5), [r"HNTAP5-5 \(kit hammer nut\): thread length 5\.0 .* ASSUMED: measure the kit nut"]),
]


def Lines(build, profile=None, patch=None):
    old = {k: getattr(CL, k) for k in (patch or {})}
    subs = build()                                           # built with the real library; only the check is patched
    for k, v in (patch or {}).items():
        setattr(CL, k, v)
    try:
        out = os.path.join(Here, "fixture_reports", "rules_last.txt")
        r = CL.Check(subs if isinstance(subs, list) else [subs], out_txt=out, profile=profile)
        return [t for _, t in r["fails"]] + ["CONFLICT " + c for c in r["conflicts"]], open(out).read()
    except Exception:                                        # a bad input must be reported, never crash the check
        return ["CRASH " + " / ".join(x.strip() for x in traceback.format_exc().strip().split("\n")[-3:])], ""
    finally:
        for k, v in old.items():
            setattr(CL, k, v)


def Messages():
    """Every message the checker can file, as (line, regex), read from its source."""
    src = open(os.path.join(Here, "x1_check_lib.py"), encoding="utf-8").read()
    out = []
    for n in ast.walk(ast.parse(src)):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.args):
            continue
        tgt = ast.unparse(n.func)
        if not (tgt.endswith("R.Fail") or tgt in ("bad.append",) or tgt.endswith("Conflicts.append") or tgt.endswith("Errors.append")):
            continue
        a = n.args[-1]
        while isinstance(a, ast.BinOp):
            a = a.left
        if not (isinstance(a, ast.Constant) and isinstance(a.value, str)):
            continue                                         # passes a message on: its own site is counted
        parts = re.split(r"%%|%[-+0# ]*\d*(?:\.\d+)?[a-zA-Z]", a.value)
        out.append((n.lineno, a.value, ".*?".join(re.escape(p) for p in parts)))
    return out


def Run():
    t0 = time.time()
    os.makedirs(os.path.join(Here, "fixture_reports"), exist_ok=True)
    log, bad, seen = [], 0, []

    def Say(ok, text, more=()):
        log.append("%-4s %s" % ("ok" if ok else "BAD", text))
        log.extend("       " + m[:230] for m in more)
        return 0 if ok else 1

    for nm, build in Good:
        ls, _ = Lines(build)
        bad += Say(not ls, "passes: %s" % nm, ls[:4])
    ls, _ = Lines(lambda: Profile(), "X1")
    bad += Say(not ls, "passes: every X1 cover", ls[:4])
    for c in Cases:
        nm, build, want = c[:3]
        ls, _ = Lines(build, c[3] if len(c) > 3 else None, c[4] if len(c) > 4 else None)
        hit = [[x for x in ls if re.search(p, x)] for p in want]
        seen += [x for h in hit for x in h]
        bad += Say(all(hit), "caught: %s" % nm, [] if all(hit) else ["wanted " + p for p, h in zip(want, hit) if not h] + ls[:5])
    for nm, build, want in Reports:
        _, txt = Lines(build)
        miss = [p for p in want if not re.search(p, txt)]
        bad += Say(not miss, "reported: %s" % nm, ["wanted " + p for p in miss])
    msgs = Messages()
    none = [(ln, m) for ln, m, rx in msgs if not any(re.search(rx, x, re.S) for x in seen)]
    bad += Say(not none, "%d of %d rules have a case that triggers them" % (len(msgs) - len(none), len(msgs)),
               ["x1_check_lib.py:%d  %s" % (ln, m) for ln, m in none])
    log.append("%d good models, %d known-bad cases, %d report checks, %.0f s" % (len(Good) + 1, len(Cases), len(Reports), time.time() - t0))
    open(os.path.join(Here, "fixture_reports", "rules.txt"), "w", encoding="ascii", errors="replace").write("\n".join(log) + "\n")
    show = [x for i, x in enumerate(log) if x.startswith("BAD") or (x.startswith("       "))]
    print("\n".join(show + log[-2:]))
    print("RULES: %s" % ("all as expected" if not bad else "%d BAD" % bad))
    return 1 if bad else 0


CL.Main(Run)
