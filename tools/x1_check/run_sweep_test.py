# Proves x1_check_lib's swept check (SweptSolids, SweptGap) on cases with known answers and against brute force.
# Run: freecadcmd run_sweep_test.py   (from this folder)
# Writes fixture_reports/sweep_test.txt. Exits non-zero on any miss.
#   Part 1: 13 cases with known answers (set B, from the author of the cartridge lifts, who found the fault), then
#           set C: a ball, a horizontal shaft, a bored roller, a tilted cylinder, touching faces and near
#           misses at 0.1.
#   Regression: the old routine (contract v1.1 to v1.4, kept here as OldRoutine) runs the same cases and must miss.
#   Set the environment variable SWEEP_QUICK=1 to stop there (a few seconds). The random part takes about 11 min.
#   Part 2: random pairs. Brute force steps the mover along the travel and measures each step. The swept gap must never
#           be over the least stepped gap, and never under it by more than the step can hide.
import os, sys, math, random, time
Here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, Here)
sys.dont_write_bytecode = True
import FreeCAD as App
import Part
import x1_check_lib as CL

V = App.Vector
Out, Bad = [], []
os.makedirs(os.path.join(Here, "fixture_reports"), exist_ok=True)


def Say(ok, text):
    Out.append("%-4s %s" % ("ok" if ok else "BAD", text))
    with open(os.path.join(Here, "fixture_reports", "sweep_test.log"), "a") as fh:
        fh.write(Out[-1] + "\n")
    if not ok:
        Bad.append(text)


def OldRoutine(a, rel, b):
    """SweptPair's geometry as it was in contract v1.1 to v1.4. Wrong: kept only so that this test can show it fails."""
    sw = Part.makeCompound([a] + [f.extrude(rel) for f in a.Faces])
    d = sw.distToShape(b)[0]
    try:
        return d, (sum(x.common(b).Volume for x in sw.Solids) if d < 1e-6 else 0.0)
    except Exception:                                        # a null common(): the old checker filed a geometry error
        return d, None


def Cases():
    """(whose, name, mover, travel, other, gap, overlap volume)"""
    up = V(0, 0, 240)
    A = Part.makeBox(20, 20, 10, V(-10, -10, 0)).cut(Part.makeCylinder(4.15, 5, V(0, 0, 0)))
    H = Part.makeBox(20, 20, 10, V(-10, -10, 0)).cut(Part.makeCylinder(2, 20, V(-10, 0, 5), V(1, 0, 0)))
    S = Part.makeSphere(4, V(0, 0, 0))

    def C(a=0):
        c = Part.makeCylinder(3, 20, V(-10, 0, 0), V(1, 0, 0))
        c.rotate(V(0, 0, 0), V(1, 0, 0), a)
        return c

    def B(x, y, z, p):
        return Part.makeBox(x, y, z, V(*p))
    # (name, mover, other, gap, overlap volume)
    rows = [("a sleeve lifting off a leg it touches", A, Part.makeCylinder(4, 100, V(0, 0, -95)), 0.0, 0.0),
            ("box in the path of a block", A, B(5, 5, 5, (0, 0, 100)), 0.0, 125.0),
            ("box in the path of a cross cylinder", C(), B(5, 5, 5, (0, -2.5, 100)), 0.0, 125.0),
            ("box 2 beside a cross cylinder", C(), B(5, 5, 5, (0, 5, 100)), 2.0, 0.0),
            ("box half in the path of a cross cylinder", C(), B(5, 5, 5, (0, 0.5, 100)), 0.0, 62.5),
            ("box 2 beside it, other side", C(), B(5, 5, 5, (0, -10, 100)), 2.0, 0.0),
            ("wide box over a cross cylinder", C(), B(60, 60, 5, (-30, -30, 100)), 0.0, 600.0),
            ("box 1.5 beside a sphere", S, B(2, 2, 2, (5.5, -1, 100)), 1.5, 0.0),
            ("box 2 off, seam on the silhouette", C(90), B(5, 5, 5, (0, 5, 100)), 2.0, 0.0),
            ("box 2 off, seam turned 37 deg", C(37), B(5, 5, 5, (0, 5, 100)), 2.0, 0.0),
            ("box 2 off the other side, seam 90", C(90), B(5, 5, 5, (0, -10, 100)), 2.0, 0.0),
            ("box in the path of a sphere", S, B(2, 2, 2, (-1, -1, 100)), 0.0, 8.0),
            ("box in the path of a cross-drilled block", H, B(2, 2, 2, (-1, -1, 100)), 0.0, 8.0)]
    out = [("B", nm, a, up, b, gap, vol) for nm, a, b, gap, vol in rows]
    X, Y = V(100, 0, 0), V(0, 100, 0)
    ball = Part.makeSphere(2, V(0, 0, 0))
    seg = 4.0 * math.acos(1.9 / 2.0) - 1.9 * math.sqrt(4.0 - 1.9 ** 2)      # a circle of r 2 cut 0.1 deep
    shaft = Part.makeCylinder(4, 60, V(-30, 0, 0), V(1, 0, 0))
    roller = Part.makeCylinder(8, 10, V(-5, 0, 0), V(1, 0, 0)).cut(Part.makeCylinder(2.5, 12, V(-6, 0, 0), V(1, 0, 0)))
    tilt = Part.makeCylinder(3, 40, V(-20 * math.sqrt(0.5), 0, -20 * math.sqrt(0.5)), V(1, 0, 1))
    block = B(10, 10, 5, (-5, -5, 0))
    out += [("C", "ball: plate 0.1 above its path", ball, X, B(20, 10, 3, (40, -5, 2.1)), 0.1, 0.0),
            ("C", "ball: plate 0.1 into its path", ball, X, B(20, 10, 3, (40, -5, 1.9)), 0.0, seg * 20),
            ("C", "ball: plate just touching its path", ball, X, B(20, 10, 3, (40, -5, 2.0)), 0.0, 0.0),
            ("C", "horizontal shaft: box 0.1 beside", shaft, up, B(5, 5, 5, (0, 4.1, 100)), 0.1, 0.0),
            ("C", "horizontal shaft: box 0.1 into it", shaft, up, B(5, 5, 5, (0, 3.9, 100)), 0.0, 2.5),
            ("C", "horizontal shaft: box just touching", shaft, up, B(5, 5, 5, (0, 4.0, 100)), 0.0, 0.0),
            ("C", "bored roller: bar 0.1 above its path", roller, Y, B(4, 6, 5, (-2, 50, 8.1)), 0.1, 0.0),
            ("C", "bored roller: bar 0.1 into its path", roller, Y, B(4, 6, 5, (-2, 50, 7.9)), 0.0, 2.4),
            ("C", "bored roller: pin in its path, bore size", roller, Y, B(4, 2, 2, (-2, 50, -1)), 0.0, 16.0),
            ("C", "tilted cylinder: box 0.1 beside", tilt, up, B(5, 5, 5, (-2, 3.1, 100)), 0.1, 0.0),
            ("C", "tilted cylinder: box in its path", tilt, up, B(2, 2, 2, (-1, -1, 100)), 0.0, 8.0),
            ("C", "touching faces: block slides on a plate", block, X, B(140, 40, 5, (-20, -20, -5)), 0.0, 0.0),
            ("C", "flat near miss: block 0.1 over a plate", block, X, B(140, 40, 5, (-20, -20, -5.1)), 0.1, 0.0)]
    return out


def Right(d, v, gap, vol):
    return abs(d - gap) < 1e-4 and abs(v - vol) < 0.01


def Known():
    miss = {}
    for who, nm, a, rel, b, gap, vol in Cases():
        sw = CL.SweptSolids(a, rel)
        d, v = CL.SweptGap(sw, b)
        Say(Right(d, v, gap, vol) and not sw.Free,
            "%s %-42s gap %.4f (want %.4f), overlap %.2f (want %.2f)" % (who, nm, d, gap, v, vol))
        do, vo = OldRoutine(a, rel, b)
        # the verdict: clash or not, and the gap when there is none. A wrong volume alone still finds the clash.
        bad = vo is None or (vo > CL.Eps) != (vol > CL.Eps) or abs(do - gap) > 1e-4
        fat = not bad and abs(vo - vol) > 0.01
        miss.setdefault(who, []).append((bad, fat))
        Out.append("       old routine: gap %.4f, overlap %s: %s" % (
            do, "error" if vo is None else "%.2f" % vo, "WRONG VERDICT" if bad else "volume wrong" if fat else "right"))
    for who, need in (("B", 11), ("C", 12)):
        n = sum(1 for b_, _ in miss[who] if b_)
        Say(n >= need, "regression: the old routine gives the wrong verdict on %d of set %s's %d cases (at least %d must "
                       "fail), and a wrong volume on %d more" % (n, who, len(miss[who]), need, sum(1 for _, f in miss[who] if f)))


def Shape(r, kind):
    if kind == "box":
        s = Part.makeBox(r.uniform(3, 12), r.uniform(3, 12), r.uniform(3, 12))
    elif kind == "cylinder":
        s = Part.makeCylinder(r.uniform(1, 5), r.uniform(4, 20))
    elif kind == "cone":
        s = Part.makeCone(r.uniform(3, 6), r.uniform(0.5, 2.5), r.uniform(4, 12))
    elif kind == "sphere":
        s = Part.makeSphere(r.uniform(1.5, 5))
    elif kind == "torus":
        s = Part.makeTorus(r.uniform(5, 8), r.uniform(1, 2))
    elif kind == "drilled":
        s = Part.makeBox(12, 10, 8).cut(Part.makeCylinder(r.uniform(1, 3), 30, V(-5, 5, 4), V(1, 0, 0)))
    elif kind == "filleted":
        s = Part.makeBox(12, 10, 8)
        s = s.makeFillet(r.uniform(1, 3), s.Edges)
    else:                                                    # a socket head screw lying across
        s = Part.makeCylinder(2.5, 16).fuse(Part.makeCylinder(4.25, 5, V(0, 0, -5)))
    s = s.copy()
    s.rotate(V(0, 0, 0), V(r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)), r.uniform(0, 360))
    c = s.BoundBox.Center
    s.translate(c * -1.0)
    return s


def Random(n):
    r = random.Random(20261211)
    kinds = ["box", "cylinder", "cone", "sphere", "drilled", "filleted", "screw"]
    nclash = nmesh = 0
    for i in range(n):
        ka, kb = kinds[i % len(kinds)], kinds[(i // len(kinds) + r.randrange(len(kinds))) % len(kinds)]
        if i >= n - 8:
            ka = "torus"                                     # the free-form path: slow, so a few only
        a, b = Shape(r, ka), Shape(r, kb)
        u = V(r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))
        u.normalize()
        rel = u * r.uniform(20, 60)
        side = u.cross(V(r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))
        side.normalize()
        b.translate(rel * r.uniform(0.2, 0.8) + side * r.uniform(0, 16))
        sw = CL.SweptSolids(a, rel)
        nmesh += 1 if sw.Free else 0
        d, v = CL.SweptGap(sw, b, 1e9)
        # brute force: coarse steps, then fine steps round the least ones
        def G(t):
            m = a.copy()
            m.translate(rel * t)
            return m.distToShape(b)[0], m
        N = 60
        g = [(G(k / float(N))[0], k / float(N)) for k in range(N + 1)]
        for half in (1.0 / N, 1.0 / N / 10, 1.0 / N / 100):
            t0 = min(g)[1]
            g += [(G(min(1.0, max(0.0, t0 + half * k / 10.0)))[0], min(1.0, max(0.0, t0 + half * k / 10.0)))
                  for k in range(-10, 11)]
        least, tl = min(g)
        hide = rel.Length / N / 2.0                          # what a coarse step can miss at another dip
        vb = max(abs(G(min(1.0, max(0.0, tl + k * 0.01)))[1].common(b).Volume) for k in range(-12, 13)) if least < 1e-6 else 0.0
        ok = d <= least + 2e-4 and d >= least - hide - CL.SweepChord - 1e-6
        if abs(d - least) > 0.02 and d < least:              # check the claim: some position must come that close
            fine = min(G(k / 600.0)[0] for k in range(601))
            ok = ok and abs(fine - d) < 0.02
        if vb > 0.01:
            nclash += 1
            ok = ok and d < 1e-6 and v >= vb - 0.02 - 0.002 * vb
        Say(ok, "%3d %-9s past %-9s gap %.4f, stepped %.4f; overlap %.2f, largest stepped %.2f%s" % (
            i, ka, kb, d, least, v, vb, "  (free-form)" if sw.Free else ""))
    Out.append("random pairs: %d, %d clash, %d with a free-form face" % (n, nclash, nmesh))


def Run():
    t0 = time.time()
    open(os.path.join(Here, "fixture_reports", "sweep_test.log"), "w").close()
    Known()
    if not os.environ.get("SWEEP_QUICK"):
        Random(211)
    Out.append("%d of %d as expected, %.0f s" % (sum(1 for x in Out if x.startswith("ok")),
                                                sum(1 for x in Out if x[:3] in ("ok ", "BAD")), time.time() - t0))
    open(os.path.join(Here, "fixture_reports", "sweep_test_quick.txt" if os.environ.get("SWEEP_QUICK") else "sweep_test.txt"), "w").write("\n".join(Out) + "\n")
    print("\n".join(Out[:54] + [x for x in Out[54:] if x.startswith("BAD")] + Out[-1:]))
    print("SWEEP TEST: %s" % ("all as expected" if not Bad else "%d BAD" % len(Bad)))
    return 1 if Bad else 0


CL.Main(Run)
