# Shared geometry of X1P, the printable forklift storage tower (issue 623, ADR-0045): the numbers and shapes of the fork
# rail, deck lane, pinion, hold-down wires and mask comb that the step 1 test pieces and the step 2 prototype share, plus
# the laser file writer. It reads nothing, and writes only what its callers ask for. ASCII, mm.
#
# Frame: x and y from the center line of the carried mask (machine X = 330.78 + x), z = 0 at the fork's underside.
#
# P holds the values the step 1 test pieces were drawn with. x1p_step2_model.py replaces the ones those pieces settled.
import math
import os
import sys
import traceback

import FreeCAD as App
import Part

Here = os.path.dirname(os.path.abspath(__file__))
OutDir = os.path.join(os.path.dirname(os.path.dirname(Here)), "CAD", "19_x1p_tower")
PartsDir = os.path.join(OutDir, "parts")
V = App.Vector
P = dict(
    xc=330.78,
    pitch=16.0,
    hT=5.2,
    # left fork rail
    railX=(-68.5, -57.05),
    ledgeX=-70.0,
    ledgeH=1.5,
    toothH=2.4,
    rampL=8.0,
    rampZ=0.4,
    # center x, width, depth or height: 0.2 play each side
    groove=(-66.0, 3.0, 1.6),
    rib=(-66.0, 2.6, 1.2),
    # rack and pinion, module 1, 20 deg
    m=1.0,
    N=20,
    alpha=20.0,
    pitchX=-55.8,
    ded=1.25,
    pinX=-45.8,
    pinY=(156.5, 244.5),
    pinZ=(-0.3, 2.0),
    wireX=-72.4,
    footX=-69.0,
    tailX=-75.0,
    beltZ=(-7.6, -0.8),
    botZ=-8.6,
    hubZ=-12.2,
    shoulderZ=-2.2,
    brgOD=13.0,
    brgW=5.0,
    headBore=10.0,
    flank=0.10,  # taken off each flank; step 1 tried 0.05, 0.10 and 0.15
    pulN=32,
    # link plate
    linkZ=(2.6, 4.2),
    nutAF=4.2,
    nutH=1.7,
    m2hole=2.3,
    m2head=4.2,
    # lane
    laneX=(-74.0, -57.3),
    wallX=-70.4,
    wallTop=3.0,
    laneBot=-20.2,
    bayTop=-12.9,
    bossD=6.4,
    insD=5.6,
    insTop=-13.2,
    insL=6.0,
    m4hole=4.3,
    lipZ=1.9,
    lipIn=1.2,
    # comb, laser-cut acrylic 1/8 in: u along the stroke, v up
    dm=2.8,  # a mask rises this far over its teeth: the 1.2 pins need 2.74
    combT=3.0,
    toothT=6.0,
    spineU=26.0,
    toothU=101.0,
    pinU=(48.5, 96.5),
    pinB=1.8,
    pinTp=1.2,
    pinH=1.2,
)


# ---------------------------------------------------------------- helpers
def Run(main):
    """Runs a script's main() and ends FreeCAD with its exit code: freecadcmd itself ends with 0 after an error."""
    try:
        code = main()
    except Exception:
        traceback.print_exc()
        code = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


def Moved(shape, dx=0.0, dy=0.0, dz=0.0):
    s = shape.copy()
    s.translate(V(dx, dy, dz))
    return s


def Gap(a, b):
    return a.distToShape(b)[0]


def Shared(a, b):
    """The volume two shapes have in common, mm3."""
    return a.common(b).Volume


def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def Cyl(r, x, y, z0, z1):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def Cone(r0, r1, x, y, z0, z1):
    return Part.makeCone(r0, r1, z1 - z0, V(x, y, z0))


def PolyXY(pts, z0, z1):
    q = [V(a, b, z0) for a, b in pts]
    return Part.Face(Part.makePolygon(q + [q[0]])).extrude(V(0, 0, z1 - z0))


def PolyYZ(pts, x0, x1):
    q = [V(x0, a, b) for a, b in pts]
    return Part.Face(Part.makePolygon(q + [q[0]])).extrude(V(x1 - x0, 0, 0))


def PolyXZ(pts, y0, y1):
    q = [V(a, y0, b) for a, b in pts]
    return Part.Face(Part.makePolygon(q + [q[0]])).extrude(V(0, y1 - y0, 0))


def Hex(af, x, y, z0, z1):
    r = af / math.sqrt(3)
    return PolyXY(
        [(x + r * math.cos(math.radians(60 * i)), y + r * math.sin(math.radians(60 * i))) for i in range(6)], z0, z1
    )


# ---------------------------------------------------------------- rack, pinion, fork rail
def RackTeeth(y0, y1):
    """Teeth on the rail's +x side; a gap is centered on y = 0, so a pinion at angle 0 and y 0 meshes."""
    m, t = P["m"], math.tan(math.radians(P["alpha"]))
    out = []
    xr, xt, xp = P["railX"][1], P["pitchX"] + m, P["pitchX"]
    k0, k1 = math.ceil((y0 - math.pi / 2) / math.pi), math.floor((y1 - math.pi / 2) / math.pi)
    for k in range(k0, k1 + 1):
        yc = math.pi / 2 + k * math.pi
        h = lambda x: math.pi / 4 - (x - xp) * t
        if yc - h(xr) < y0 or yc + h(xr) > y1:
            continue
        out.append(
            PolyXY(
                [
                    (xr - 0.4, yc - h(xr)),
                    (xr, yc - h(xr)),
                    (xt, yc - h(xt)),
                    (xt, yc + h(xt)),
                    (xr, yc + h(xr)),
                    (xr - 0.4, yc + h(xr)),
                ],
                0,
                P["toothH"],
            )
        )
    return out


def GearOutline(flank):
    """Involute outline, tooth 0 on -x, as a polygon."""
    m, N, a = P["m"], P["N"], math.radians(P["alpha"])
    r, rb, ra, rf = m * N / 2, m * N / 2 * math.cos(a), m * N / 2 + m, m * N / 2 - 1.25 * m
    inv = lambda x: math.tan(x) - x
    half = lambda R: math.pi / (2 * N) + inv(a) - inv(math.acos(min(1.0, rb / R))) - flank / r
    Rs = [rf] + [max(rb, rf + 0.05) + (ra - max(rb, rf + 0.05)) * i / 8 for i in range(9)]
    pts = []
    for i in range(N):
        c = math.pi + 2 * math.pi * i / N
        for R in Rs:
            w = half(max(R, rb))
            pts.append((R * math.cos(c - w), R * math.sin(c - w)))
        for R in reversed(Rs):
            w = half(max(R, rb))
            pts.append((R * math.cos(c + w), R * math.sin(c + w)))
    return pts


def Pinion(flank=None):
    """Pinion and 32 tooth GT2 pulley in one print, axis at x = y = 0. Two 624ZZ sit in its bore from below."""
    g = PolyXY(GearOutline(P["flank"] if flank is None else flank), P["pinZ"][0], P["pinZ"][1])
    ro = P["pulN"] * 2 / math.pi / 2 - 0.254
    z0, z1 = P["beltZ"]
    s = g.fuse(Cyl(11.0, 0, 0, z1, P["pinZ"][0])).fuse(Cyl(ro, 0, 0, z0, z1))
    cut = [
        Cyl(
            0.58,
            (ro - 0.2) * math.cos(2 * math.pi * i / P["pulN"]),
            (ro - 0.2) * math.sin(2 * math.pi * i / P["pulN"]),
            z0,
            z1,
        )
        for i in range(P["pulN"])
    ]
    s = (
        s.cut(Part.makeCompound(cut))
        .fuse(Cone(11.0, ro, 0, 0, z0 - 0.2, z0 + 1.05).fuse(Cyl(11.0, 0, 0, P["botZ"], z0 - 0.2)))
        .fuse(Cyl(9.5, 0, 0, P["hubZ"] + 0.4, P["botZ"]))
    )
    s = s.cut(Cyl(P["brgOD"] / 2 + 0.05, 0, 0, P["hubZ"] - 1, P["shoulderZ"])).cut(
        Cyl(P["headBore"] / 2, 0, 0, P["shoulderZ"] - 1, 3)
    )
    return s.cut(Cone(5.0, 5.0 + 0.6, 0, 0, P["pinZ"][1] - 0.6, P["pinZ"][1] + 1e-3)).removeSplitter()


def Rail(y0, y1, pocket=()):
    """The left fork rail between y0 and y1: body, ledge with ramps, groove, rack; pocket = y centers
    of the link plate."""
    x0, x1 = P["railX"]
    xl, hl, rl, rz = P["ledgeX"], P["ledgeH"], P["rampL"], P["rampZ"]
    s = PolyXY([(x0, y0), (x1 - 1.5, y0), (x1, y0 + 1.5), (x1, y1 - 1.5), (x1 - 1.5, y1), (x0, y1)], 0, P["hT"])
    s = s.fuse(PolyYZ([(y0, 0), (y1, 0), (y1, rz), (y1 - rl, hl), (y0 + rl, hl), (y0, rz)], xl, x0 + 0.5))
    s = s.fuse(Part.makeCompound(RackTeeth(y0 + 1.6, y1 - 1.6)))
    gx, gw, gd = P["groove"]
    a, b = gx - gw / 2, gx + gw / 2
    f = 0.9
    s = s.cut(
        PolyXY(
            [
                (a - f, y0 - 1),
                (a, y0 + 7),
                (a, y1 - 7),
                (a - f, y1 + 1),
                (b + f, y1 + 1),
                (b, y1 - 7),
                (b, y0 + 7),
                (b + f, y0 - 1),
            ],
            -1,
            gd,
        )
    )
    for yc in pocket:
        s = s.cut(Box(-63.5, x1 + 5, yc - 9.1, yc + 9.1, P["linkZ"][0], 10))
        for dy in (-5, 5):
            s = s.cut(Cyl(P["m2hole"] / 2, -60.6, yc + dy, -1, 10)).cut(
                Hex(P["nutAF"], -60.6, yc + dy, -1, P["nutH"])
            )
    return s.removeSplitter()


# ---------------------------------------------------------------- hold-down wires, deck lane
def WireHole(d, y0, y1, z):
    """A square hole on its corner along y (prints without supports), inscribed circle d, at height z."""
    h = d / 2 * math.sqrt(2)
    x = P["wireX"]
    return PolyXZ([(x - h, z), (x, z - h), (x + h, z), (x, z + h)], min(y0, y1), max(y0, y1))


def Spring(yRoot, sgn, d, L, press=0.8, root=12.0):
    """Hold-down wire, two bends in one plane: the foot (+x) lies across the ledge, the tail (-x) on a pad keeps the
    wire from turning. Its E of 187 GPa is ASSUMED."""
    I, z = math.pi * d**4 / 64, P["ledgeH"] + d / 2 - press
    F = 3 * 187000 * I / L**3 * press
    return dict(
        d=d,
        z=z,
        sg=sgn,
        root=yRoot,
        back=yRoot - sgn * root,
        contact=yRoot + sgn * L,
        press=press,
        L=L,
        force=F,
        stress=F * L / (math.pi * d**3 / 32),
        cut=root + L + (P["footX"] - P["wireX"]) + (P["wireX"] - P["tailX"]) + 2,
    )


def Wire(s, loaded=False):
    d, z, sg, x = s["d"], s["z"], s["sg"], P["wireX"]
    dz = s["press"] if loaded else 0.0
    w = lambda p, q: Part.makeCylinder(d / 2, V(*p).distanceToPoint(V(*q)), V(*p), V(*q).sub(V(*p)))
    yb = s["back"] - sg * (d / 2 + 0.2)
    out = (
        w((P["tailX"], yb, z), (x, yb, z))
        .fuse(w((x, yb, z), (x, s["root"], z)))
        .fuse(Part.makeSphere(d / 2, V(x, yb, z)))
    )
    n = 10
    prev = (x, s["root"], z)
    for i in range(1, n + 1):
        u = s["L"] * i / n
        q = (x, s["root"] + sg * u, z + dz * u * u * (3 * s["L"] - u) / (2 * s["L"] ** 3))
        out = out.fuse(w(prev, q)).fuse(Part.makeSphere(d / 2, V(*q)))
        prev = q
    return out.fuse(w(prev, (P["footX"], prev[1], prev[2])))


def Lane(y0, y1, springs, pins, lips=()):
    """Left deck lane: floor at z 0 with the rib, wall blocks that hold the wires, lips, and a bay under each pinion."""
    x0, x1 = P["laneX"]
    s = Box(x0, x1, y0, y1, P["laneBot"], 0.0)
    rx, rw, rh = P["rib"]
    s = s.fuse(
        PolyXY(
            [
                (rx - 0.4, y0),
                (rx + 0.4, y0),
                (rx + rw / 2, y0 + 5),
                (rx + rw / 2, y1 - 5),
                (rx + 0.4, y1),
                (rx - 0.4, y1),
                (rx - rw / 2, y1 - 5),
                (rx - rw / 2, y0 + 5),
            ],
            -1,
            rh,
        )
    )

    def Wall(a, b, lip=True):
        a, b = min(a, b), max(a, b)
        w = P["wallX"]
        t = P["wallTop"]
        q = (
            [(x0, -1), (w, -1), (w, P["lipZ"])]
            + ([(w + min(P["lipIn"], t - P["lipZ"]), t)] if lip else [(w, t)])
            + [(x0, t)]
        )
        return PolyXZ(q, a, b)

    for sp in springs:
        s = s.fuse(Wall(sp["back"], sp["root"]))
    for a, b in lips:
        s = s.fuse(Wall(a, b))
    for sp in springs:
        sg = sp["sg"]
        yb = sp["back"]
        s = s.cut(WireHole(sp["d"] + 0.2, yb - sg * 1, sp["root"] + sg * 1, sp["z"])).fuse(
            Box(x0, P["wallX"] - 1.0, *sorted((yb, yb - sg * 3)), -1, sp["z"] - sp["d"] / 2)
        )
    for yp in pins:
        s = s.fuse(Box(x1 - 1, -30.0, yp - 16, yp + 16, P["laneBot"], P["bayTop"])).fuse(
            Cone(5.0, P["bossD"] / 2, P["pinX"], yp, P["bayTop"] - 0.1, P["hubZ"])
        )
        s = s.cut(Cyl(P["m4hole"] / 2, P["pinX"], yp, P["laneBot"] - 1, 0)).cut(
            Cyl(P["insD"] / 2, P["pinX"], yp, P["laneBot"] - 1, P["insTop"])
        )
        s = s.cut(
            Cyl(11.8, P["pinX"], yp, P["bayTop"], 1.0).cut(
                Cyl(5.2, P["pinX"], yp, P["bayTop"] - 1, P["hubZ"] + 0.01)
            )
        )
    return s.removeSplitter()


def Bearings(y):
    ring = lambda z0: Cyl(6.5, P["pinX"], y, z0, z0 + 5).cut(Cyl(2.0, P["pinX"], y, z0 - 1, z0 + 6))
    return [ring(P["hubZ"]), ring(P["hubZ"] + 5)]


def ScrewM4(y, L=16):
    return Cyl(3.5, P["pinX"], y, P["shoulderZ"], P["shoulderZ"] + 4).fuse(
        Cyl(2.0, P["pinX"], y, P["shoulderZ"] - L, P["shoulderZ"] + 0.1)
    )


# ---------------------------------------------------------------- mask comb, laser file
def CombOutline(n):
    """A comb with n teeth: (u, v) points; v = 0 is the top of the lowest tooth, where a mask rests."""
    p, t, su, tu = P["pitch"], P["toothT"], P["spineU"], P["toothU"]
    f = 2.0

    def arc(cu, cv, r, a0, a1):
        return [
            (
                cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / 5)),
                cv + r * math.sin(math.radians(a0 + (a1 - a0) * i / 5)),
            )
            for i in range(6)
        ]

    pts = [(0.0, -t - 4), (su, -t - 4)] + arc(su + f, -t - f, f, 180, 90)
    for k in range(n):
        v = k * p
        pts += [(tu - 2.0, v - t), (tu, v - t + 2.0), (tu, v - 1.0), (tu - 1.0, v)]
        for u in reversed(P["pinU"]):
            pts += [
                (u + P["pinB"] / 2, v),
                (u + P["pinTp"] / 2, v + P["pinH"]),
                (u - P["pinTp"] / 2, v + P["pinH"]),
                (u - P["pinB"] / 2, v),
            ]
        pts += arc(su + f, v + f, f, 270, 180)
        if k < n - 1:
            pts += arc(su + f, v + p - t - f, f, 180, 90)
    return pts + [(su, (n - 1) * p + 8), (0.0, (n - 1) * p + 8)]


def Dxf(path, polys, circles=()):
    """R12, millimeters, closed polylines and circles on layer CUT, as the repository's other laser files."""
    o = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for q in polys:
        o += ["0", "POLYLINE", "8", "CUT", "66", "1", "70", "1"]
        for a, b in q:
            o += ["0", "VERTEX", "8", "CUT", "10", "%.4f" % a, "20", "%.4f" % b]
        o += ["0", "SEQEND", "8", "CUT"]
    for a, b, r in circles:
        o += ["0", "CIRCLE", "8", "CUT", "10", "%.4f" % a, "20", "%.4f" % b, "40", "%.4f" % r]
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(o + ["0", "ENDSEC", "0", "EOF"]) + "\n")
