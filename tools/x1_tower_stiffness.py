# Sag, tilt and crash movement of the X1 forklift storage tower's deck, with and without the guide rod at its far side
# (issue 534, ADR-0040). Plain Python with numpy:  python tools/x1_tower_stiffness.py
# It writes CAD/19_x1_tower/19-00_X1_tower_v01_stiffness.txt. Positions come from tools/x1_tower_interface.py.
#
# Model: a plane frame in x and z: the elevator's post and rail, the rail block's pitch stiffness, the lead screw's nut,
# the deck plate with its ribs, and the rod with its bushing. Each node moves in x and z and turns. Not modelled: twist
# about x (the crash sits 22 behind the screw in y), slip in the screwed joints, and flex of the base frame. Two values
# are given for each result: with the rail and the post slipping on each other, and acting as one piece.
#
# The crash load is the most the head presses down with before its drive stalls: 110 N, ASSUMED by the concept.

import math
import os

import numpy as np

import x1_tower_interface as I

X = I.X1
OutPath = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "CAD", "19_x1_tower",
                       "19-00_X1_tower_v01_stiffness.txt")
EAluminum, ESteel, EStainless = 69000.0, 200000.0, 193000.0      # N/mm2; 304 stainless for the tie
PostI, PostA = 2800.0, 126.0                 # VENDOR: MISUMI HFS3-1515
RailI, RailA = 420.0, 78.0                   # ESTIMATE: MGN12 rail, 12 x 8 less its groove and holes
BlockK, BlockL = 63000.0, 32.4               # VENDOR: HIWIN MGN12H, N/mm and mm
NutK = 15000.0                               # ESTIMATE: Tr8 core as a steel column with its nut and bearing, N/mm
BushingK, BushingL = 30000.0, 45.0           # ESTIMATE: ball bushing and housing, N/mm; VENDOR: LM8LUU's length
PlateW, PlateT = 125.0, 3.175
CrashN, MaskG = 110.0, 27.0
Rigid = 1e12

BlockTurnK = BlockK * BlockL ** 2 / 12       # a stiffness spread evenly along the block
PostSlip = EAluminum * PostI + ESteel * RailI
_A, _S = EAluminum * PostA, ESteel * RailA
PostOne = PostSlip + _A * _S / (_A + _S) * (7.5 + 4.0) ** 2


def TieStiffness():
    """The tie's arm as a cantilever bending in its plane, from the foot on the front member to the rod."""
    b, h = X["TieT"], X["TieArmX"][1] - X["TieArmX"][0]
    length = X["RodAxis"][1] + 1.0 + 1.0
    return 3 * EStainless * b * h ** 3 / 12 / length ** 3


class Frame:
    def __init__(self):
        self.Nodes, self.Terms = [], []

    def Node(self, x, z):
        self.Nodes.append((x, z))
        return len(self.Nodes) - 1

    def Beam(self, a, b, bend, axial=1e7):
        (x1, z1), (x2, z2) = self.Nodes[a], self.Nodes[b]
        n = math.hypot(x2 - x1, z2 - z1)
        c, s = (x2 - x1) / n, (z2 - z1) / n
        k = np.zeros((6, 6))
        k[0, 0] = k[3, 3] = axial / n
        k[0, 3] = k[3, 0] = -axial / n
        k[np.ix_([1, 2, 4, 5], [1, 2, 4, 5])] += bend / n ** 3 * np.array(
            [[12, 6 * n, -12, 6 * n], [6 * n, 4 * n * n, -6 * n, 2 * n * n],
             [-12, -6 * n, 12, -6 * n], [6 * n, 2 * n * n, -6 * n, 4 * n * n]])
        r = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        t = np.zeros((6, 6))
        t[:3, :3] = t[3:, 3:] = r
        self.Terms.append(([3 * a, 3 * a + 1, 3 * a + 2, 3 * b, 3 * b + 1, 3 * b + 2], t.T @ k @ t))

    def Spring(self, a, b, dof, k):
        """A spring on one motion (0 x, 1 z, 2 turn) between node a and node b, or the ground (None)."""
        if b is None:
            self.Terms.append(([3 * a + dof], np.array([[k]])))
        else:
            self.Terms.append(([3 * a + dof, 3 * b + dof], k * np.array([[1, -1], [-1, 1]])))

    def Solve(self, loads):
        n = 3 * len(self.Nodes)
        k, f = np.zeros((n, n)), np.zeros(n)
        for at, part in self.Terms:
            k[np.ix_(at, at)] += part
        for node, dof, value in loads:
            f[3 * node + dof] += value
        return np.linalg.solve(k, f)


def PlateI(rib):
    """Second moment of the deck plate's section with its two ribs under it."""
    a1, a2 = PlateW * PlateT, 2 * X["RibT"] * rib
    own = PlateW * PlateT ** 3 / 12
    if not a2:
        return own
    d = (PlateT + rib) / 2
    return own + 2 * X["RibT"] * rib ** 3 / 12 + a1 * a2 / (a1 + a2) * d * d


def Run(post, deck, rib=X["RibH"], rodD=2 * X["RodR"], tie=None, postTie=0.0, slides=False, rodX=X["RodAxis"][0],
        bushingL=BushingL):
    """Results per load: far edge's drop, tilt, the rail block's moment, the bushing's moment and side force."""
    tie = TieStiffness() if tie is None else tie
    mirror = lambda x: X["BuildX"] + X["MaskX"] - x
    left = mirror(X["BuildX"] + X["BladeXLobe"] + X["BladeT"] / 2)
    right = mirror(X["BuildX"] + X["BladeXPlain"] - X["BladeT"] / 2)
    edge = 257.5
    f = Frame()
    zPlate, zBlock, zBushing = deck - 35.0, deck + sum(X["BlockRelZ"]) / 2, deck + sum(X["BushingRelZ"]) / 2
    xPost = sum(X["PostX"]) / 2
    xBlock = sum(X["BlockX"]) / 2
    foot, beside, top = f.Node(xPost, 20.0), f.Node(xPost, zBlock), f.Node(xPost, X["PostTop"])
    for dof in range(3):
        f.Spring(foot, None, dof, Rigid)
    f.Beam(foot, beside, post)
    f.Beam(beside, top, post)
    if postTie:
        f.Spring(top, None, 0, postTie)
    arm, block = f.Node(xBlock, zBlock), f.Node(xBlock, zBlock)
    f.Beam(beside, arm, Rigid, 1e9)
    f.Spring(block, arm, 0, BlockK)
    f.Spring(block, arm, 2, BlockTurnK)
    nut = f.Node(X["ScrewAxis"][0], zPlate)
    f.Beam(block, nut, Rigid, 1e9)
    f.Spring(nut, None, 1, NutK)
    last, at = nut, {}
    for x in (right, 382.0, 350.0, 320.0, 290.0, 270.0, left, edge):
        n = f.Node(x, zPlate)
        stiff = x > 381 or x < 269             # the side frames and the bracket, far stiffer than the plate
        f.Beam(last, n, EAluminum * (9000.0 if stiff else PlateI(rib)), 1e7)
        at[x], last = n, n
    if rodD:
        bend = ESteel * math.pi * rodD ** 4 / 64
        a, b, c = f.Node(rodX, X["FootTop"]), f.Node(rodX, zBushing), f.Node(rodX, 349.0)
        for dof in range(3):
            f.Spring(a, None, dof, Rigid)
        f.Beam(a, b, bend)
        f.Beam(b, c, bend)
        if tie:
            f.Spring(c, None, 0, tie)
        e = f.Node(rodX, zBushing)
        f.Beam(at[edge], e, EAluminum * 9000.0)
        if not slides:
            f.Spring(e, b, 0, BushingK)
        f.Spring(e, b, 2, BushingK * bushingL ** 2 / 12)
    g = 9.81e-3                                # N per gram
    share = (right - X["MaskX"]) / (right - left)
    OnBlades = lambda force: [(at[left], 1, -force * share), (at[right], 1, -force * (1 - share))]
    own = [(at[320.0], 1, -291 * g), (at[left], 1, -105 * g), (at[right], 1, -105 * g), (nut, 1, -80 * g),
           (at[edge], 1, -(60 if rodD else 0) * g)]
    out = {}
    for name, loads in (("own weight", own), ("one mask", OnBlades(MaskG * g)), ("crash", OnBlades(CrashN))):
        u = f.Solve(loads)
        far, near = u[3 * at[edge] + 1], u[3 * at[right] + 1]
        out[name] = (-far, math.degrees((near - far) / (right - edge)),
                     abs(u[3 * block + 2] - u[3 * arm + 2]) * BlockTurnK / 1000,
                     BushingK * bushingL ** 2 / 12 * abs(u[3 * e + 2] - u[3 * b + 2]) / 1000 if rodD else 0.0,
                     BushingK * abs(u[3 * e] - u[3 * b]) if rodD and not slides else 0.0)
    return out


def Main():
    high = X["PresentZ"] - X["BladeH"] + X["TabBottom"]
    cases = (("no rod, flat plate", dict(rodD=0.0, rib=0.0)), ("ribs only", dict(rodD=0.0)),
             ("rod only, flat plate", dict(rib=0.0)), ("the concept: rod and ribs", {}),
             ("the concept at mid travel", dict(deck=210.0)), ("the concept at the lowest slot", dict(deck=80.6)),
             ("the concept, tie half as stiff", dict(tie=TieStiffness() / 2)),
             ("the concept, rod's top not tied", dict(tie=0.0)),
             ("the concept, bushing free to slide in x", dict(slides=True)),
             ("the concept, the post's top tied as well", dict(postTie=3000.0)),
             ("a 12 mm rod with an LM12LUU", dict(rodD=12.0, bushingL=57.0, rodX=249.18)),
             ("the 12 mm rod, its top not tied", dict(rodD=12.0, bushingL=57.0, rodX=249.18, tie=0.0)))
    lines = ["X1 forklift storage tower, stiffness of the deck (%s)" % I.Version,
             "CONCEPT, approved 2026-12-11 (ADR-0040): not built, not ordered. ESTIMATES from the plane frame model in",
             "tools/x1_tower_stiffness.py, which lists what it leaves out.", "",
             "Deck at the presentation unless noted. Each result: rail and post slipping .. acting as one piece.",
             "Far edge: X 257.5. Crash: %.0f N from the head, shared by the two blades." % CrashN,
             "The tie's arm holds the rod's top with %.0f N/mm." % TieStiffness()]
    for name, change in cases:
        change = dict(dict(deck=high), **change)
        low, one = Run(PostSlip, **change), Run(PostOne, **change)
        lines += ["", name]
        for load in low:
            a, b = low[load], one[load]
            lines.append("  %-10s  far edge down %.3f .. %.3f mm, tilt %.3f .. %.3f deg, rail block %.2f .. %.2f N m, "
                         "bushing %.2f .. %.2f N m and %.0f .. %.0f N" % (
                             load, a[0], b[0], a[1], b[1], a[2], b[2], a[3], b[3], a[4], b[4]))
    text = "\n".join(lines) + "\n"
    print(text)
    os.makedirs(os.path.dirname(OutPath), exist_ok=True)
    with open(OutPath, "w", encoding="utf-8", newline="\n") as out:
        out.write(text)


if __name__ == "__main__":
    Main()
