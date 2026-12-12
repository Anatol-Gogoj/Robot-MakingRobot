# X1 storage tower: the checker library.
# Data contract: CONTRACT.md next to this file. Run under freecadcmd (FreeCAD 1.1). ASCII only.
#
# Its rules, each there because an earlier checker passed something it should not have:
#   - no exclusion by kind: every pair of items is measured; only explicit (a, b) contacts with a volume cap pass
#   - screws are items: screw against screw, screw against every part, nuts and washers included
#   - the converse check: every screw reaches full thread in its tap, thread, insert, PEM, nut or T-nut
#     (rules from tools/build_belt_elevator.py: LeadIn, NutProtrude, StripSF, the storage lead's 1.5 d)
#   - holes come from the sub's own hole table, already cut into its solids; the checker probes each record
#     against the solid and checks each screw against the holes, never cutting a hole from a screw
#   - the 2.0 payload rule with no slack, plus a stated tolerance chain: nominal and worst case
#   - margins below their requirement FAIL whatever their basis; the drive margins are computed here
#   - an OWED item that hides a failing check is that FAIL; a design clash is a CONFLICT, never OWED
#   - every state is checked; every motion between consecutive states of a sequence is swept with an
#     adaptive sampler that bounds the gap between samples (half the largest point travel)
import os, sys, json, math, re, time, fnmatch
from collections import OrderedDict

import FreeCAD as App
import Part

V = App.Vector
Here = os.path.dirname(os.path.abspath(__file__))


def FindRepo(start=Here):
    """The repository root: the first folder above 'start' that holds tools/build_belt_elevator.py."""
    d = start
    while not os.path.exists(os.path.join(d, "tools", "build_belt_elevator.py")):
        up = os.path.dirname(d)
        if up == d:
            raise RuntimeError("no tools/build_belt_elevator.py above %s: keep this folder inside the repository" % start)
        d = up
    return d


Repo = FindRepo()
PayloadDir = os.path.join(Here, "payloads")

# ====================================================================== rules and data
RingFull = 0.9995           # a wall or edge ring counts as whole from this share of its volume (numerical noise only)
Eps = 0.01                  # mm3: an overlap below this is numerical noise (touching faces)
PayRule = 2.0               # every payload keeps 2.000 nominal to everything but its listed contacts
PayWorstMin = 1.0           # and 1.0 after the tolerance chains
PayReport = 3.0             # payload pairs under this nominal gap are listed
SweepSlack = 0.025          # a swept gap may dip this far between two samples at the finest step
MinTravel = 0.05            # finest sampling step (largest point travel between samples), mm
MaxEvalsPerPair = 600       # past this, the interval is UNPROVEN (a FAIL, with the least bound)
RevStepDeg = 10.0           # revolute joints are pre-split into steps of at most this
ArcFactor = 1.02            # arc over chord for a 10 deg step (theta / (2 sin(theta/2)) = 1.0013), rounded up
ContactStep = 1.0           # listed contacts in a sweep: volume sampled at this point travel
StopGapEnd = 0.3            # a driven mover's flag keeps this to its end stops at its extreme states
HomeTouch = 0.02            # and touches its home stop within this at its home state
MotorMarginMin = 1.5        # motor torque at speed over the load torque
SelfLockMuMin = 0.15        # dry brass on stainless, low end; a vertical screw must lock below it


def _BeSrc():
    return open(os.path.join(Repo, "tools", "build_belt_elevator.py"), encoding="utf-8").read()


def _BeSlice(src, start, stop):
    a = src.index(start)
    return src[a:src.index(stop, a)]


_src = _BeSrc()
sys.path.insert(0, os.path.join(Repo, "tools"))
sys.dont_write_bytecode = True                                    # never write a .pyc into the repo's tools/ (tracked)
import stowage_interface as SI                                    # noqa: E402  (BE reads SI.ScrewSizes)
_ns = {"SI": SI, "math": math}
exec(_BeSlice(_src, "FastData = dict(", "def NutScrewL("), _ns)
FastData, NutData, NutWasher, NylockData = _ns["FastData"], _ns["NutData"], _ns["NutWasher"], _ns["NylockData"]
HoleWallMetal, HoleWallPrint, NutProtrude = _ns["HoleWallMetal"], _ns["HoleWallPrint"], _ns["NutProtrude"]
StressArea = _ns["StressArea"]
_m = re.search(r"LeadIn=(\{[^}]*\})", _src)
LeadIn = {k: float(v) for k, v in eval(_m.group(1)).items()}
StripSF = float(re.search(r"StripSF=([\d.]+)", _src).group(1))
BeRules = dict(source="tools/build_belt_elevator.py (FastData, NutData, NutWasher, NylockData, HoleWallMetal, "
                      "HoleWallPrint, NutProtrude, Mat LeadIn, Mat StripSF)",
               LeadIn=LeadIn, StripSF=StripSF, NutProtrude=NutProtrude)

# ---------------------------------------------------------------------------------------------- SHARED (single source)
# Shared parameters of the contract (CONTRACT.md section 10). A sub that gives one of these names a different value,
# by S.param() or in a T-nut joint, is a CONFLICT. Source of the 2020 numbers: a measured drawing of the 2020 rail
# on hand (IXGNIJ, 6 mm slot), 2026-12-11; measured, not assumed.
Src2020 = "measured drawing of the 2020 rail on hand (IXGNIJ, 6 mm slot), 2026-12-11"
Shared = OrderedDict([
    ("Slot2020Opening", (6.2, "mm", Src2020)),
    ("Slot2020Lip", (1.8, "mm", Src2020)),
    ("Slot2020Depth", (6.1, "mm", Src2020 + ": outer face to the core")),
    ("Slot2020UnderLip", (4.3, "mm", Src2020 + ": chamber under the lips")),
    ("Profile2020Core", (7.8, "mm", Src2020)),
    ("Slot2020Chamber", (11.0, "mm", Src2020 + ": chamber width")),
    ("Slot2020WallDeg", (45.0, "deg", Src2020 + ": chamber walls")),
    ("Profile2020Bore", (5.0, "mm", Src2020)),
    ("Profile2020Side", (20.0, "mm", "2020 profile")),
])
# T-nuts for that rail: M5 hammer-head only (tried 2026-12-11: roll-in and ball-spring nuts are loose in it).
# thread: the nut's thread length; start: depth of the thread's start under the slot face. HNTAP5-5 is the candidate:
# thread 5, body 8 x 15, neck 5.8; the thread length is OWED (measure the kit nut); start 0.0 (the neck flush with the
# face) is ASSUMED and OWED with it.
TNuts = {"HNTAP5-5": dict(size="M5", kind="hammer", thread=5.0, start=0.0, body=(8.0, 15.0), neck=5.8,
                          src="candidate, 2026-12-11",
                          owed="HNTAP5-5 (kit hammer nut): thread length 5.0 and thread start 0.0 under the slot face "
                               "(neck flush) are ASSUMED: measure the kit nut")}
LooseTNuts = {"B0DX7B5ZNN": "roll-in spring T-nut", "roll-in": "roll-in T-nut", "ball-spring": "ball-spring T-nut"}
TNutCoreGap = 0.2           # a T-nut screw's tip keeps this to the profile's core (it must not bottom)


# What a combined X1 check must contain (Check(..., profile="X1")). An overlap can only be found in a state that holds both
# parts where they meet, so these states are required, and each is verified against the model, not taken on its name.
#   count: payloads at least; swept: a motion over the whole given range; states: at least this many separate states
X1Profile = OrderedDict([
    ("fresh_stack_full", dict(count=41, why="every standing part near F meets the whole stack, not only its top")),
    ("spent_stack_full", dict(count=41, why="the same for S")),
    ("deck_travel_past_full_stacks", dict(count=82, swept=True, why="the deck, its nut, yoke, block and bracket pass both "
                                          "full stacks at every height")),
    ("deck_travel_with_B_mask", dict(count=1, carrier=True, joints=True, swept=True, why="a cassette B mask on the fork at its "
                                     "own home, at every height")),
    ("deck_travel_with_A_mask", dict(count=1, carrier=True, joints=True, swept=True, why="the same for a rack A mask")),
    ("head_press_path", dict(joints=True, why="the head over its whole press path, against every standing part")),
    ("deck_travel_during_press", dict(joints=True, swept=True, why="the deck may stand at any height when the head comes down")),
    ("fork_travel_during_press", dict(joints=True, swept=True, count=1, carrier=True, why="so may a mask, anywhere on its way "
                                      "to the deck")),
    ("head_at_fresh_pick", dict(joints=True, times=2, why="the head down at F with the deck as high as the rule allows, empty "
                                "and with a mask waiting")),
    ("head_at_spent_release", dict(joints=True, times=2, why="the same at S")),
])
# and in the lowest, a middle and the top slot of each rack (the slots between repeat at the same pitch)
for _r in "BA":
    for _s in ("lowest", "middle", "top"):
        X1Profile["slot_%s_%s_lift" % (_r, _s)] = dict(joints=True, swept=True, why="the deck's lift with the fork at full depth")
        X1Profile["slot_%s_%s_empty" % (_r, _s)] = dict(joints=True, swept=True, times=3, why="the empty fork's way at the "
                                                        "insertion height and at both ends of the lower recovery band")
        X1Profile["slot_%s_%s_mask" % (_r, _s)] = dict(joints=True, swept=True, times=3, count=1, carrier=True, why="the loaded "
                                                       "fork's way at the raised height and at both ends of the upper recovery band")


def Profile2020(axis, a0, a1, c1, c2):
    """A 2020 profile from the shared numbers: along 'axis' ('x', 'y' or 'z') from a0 to a1, its section's low corner
    at (c1, c2) in the other two axes (x-y order). One slot per face: opening 6.2 through the 1.8 lips, an 11 wide
    chamber under them, its walls at 45 deg down to the 7.8 core at 6.1 under the face, a 5 bore. The 45 deg walls are
    placed where the chamber meets the core (the drawing gives the width and the angle, not the corner); the corner
    voids of the real profile are not modeled (solid: conservative for clashes)."""
    side = Shared["Profile2020Side"][0]
    h = side / 2.0
    op, lip = Shared["Slot2020Opening"][0] / 2.0, Shared["Slot2020Lip"][0]
    ch, core = Shared["Slot2020Chamber"][0] / 2.0, Shared["Profile2020Core"][0] / 2.0
    L = a1 - a0
    sec = Part.makeBox(side, side, L, V(-h, -h, 0))
    cuts = []
    for k in range(4):
        rot = App.Rotation(V(0, 0, 1), 90.0 * k)
        y_lip = h - lip
        o = [V(-op, y_lip - 0.01, 0), V(op, y_lip - 0.01, 0), V(op, h + 0.01, 0), V(-op, h + 0.01, 0)]
        w = ch - core
        c = [V(-ch, y_lip, 0), V(ch, y_lip, 0), V(ch, core + w, 0), V(core, core, 0), V(-core, core, 0),
             V(-ch, core + w, 0)]
        for pts in (o, c):
            pts = [rot.multVec(q) for q in pts]
            cuts.append(Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, L)))
    cuts.append(Part.makeCylinder(Shared["Profile2020Bore"][0] / 2.0, L, V(0, 0, 0)))
    for c_ in cuts:
        sec = sec.cut(c_)
    sec = sec.removeSplitter()
    sec.translate(V(c1 + h, c2 + h, a0))
    if axis == "z":
        return sec
    if axis == "x":                                  # section in (y, z): the profile along +x
        sec.translate(V(-(c1 + h), -(c2 + h), -a0))
        sec.Placement = App.Placement(V(a0, c1 + h, c2 + h), App.Rotation(V(0, 0, 1), V(1, 0, 0))).multiply(sec.Placement)
        return Part.Shape(sec)
    sec.translate(V(-(c1 + h), -(c2 + h), -a0))      # 'y': section in (x, z)
    sec.Placement = App.Placement(V(c1 + h, a0, c2 + h), App.Rotation(V(0, 0, 1), V(0, 1, 0))).multiply(sec.Placement)
    return Part.Shape(sec)


# ISO 273 clearance holes, fine and coarse series (the hole table's 'clear' diameter must fall between them)
ClearRange = {"M2": (2.2, 2.6), "M3": (3.2, 3.6), "M4": (4.3, 4.8), "M5": (5.3, 5.8)}
TapTol = 0.12               # a tap hole is FastData Tap +- this (SendCutSend's sheet tap drills: M3 2.60, M5 4.32)
# self-clinching nuts (PemUrl): hole in sheet, min sheet, min hole C/L to edge, mm
PemUrl = "https://sendcutsend.com/guidelines/hardware/catalog/ (read 2026-12-11)"
PemData = {"F-M3-1": dict(hole=0.172 * 25.4, min_sheet=0.059 * 25.4, edge=0.236 * 25.4, src=PemUrl),
           "F-M3-2": dict(hole=0.172 * 25.4, min_sheet=0.090 * 25.4, edge=0.236 * 25.4, src=PemUrl),
           "S-M3-0": dict(hole=0.168 * 25.4, min_sheet=0.031 * 25.4, edge=0.250 * 25.4, src=PemUrl)}
# heat-set inserts: (size, installed length, hole dia, source)
InsertData = {"94180A331": ("M3", 5.7, 4.0, "length from BE's note (McMaster); hole 4.0 ASSUMED"),
              "94180A307": ("M2", 2.9, 3.0, "https://www.mcmaster.com/94180A307/ (installed length 2.9, hole 3.0; read 2026-12-11)"),
              "94180A312": ("M2", 4.8, 2.7, "https://www.mcmaster.com/94180A312/ (installed length 4.8, hole 2.7; read 2026-12-11)")}
# yield strengths for the strip check, MPa (ASSUMED handbook values unless noted)
Yield = {"5052-H32": 193.0, "6061-T6": 276.0, "brass": 124.0, "PETG": 50.0, "PETG-CF": 45.0, "304 SS": 215.0,
         "303 SS": 240.0, "alloy steel": 640.0, "CRS 1008": 285.0, "A36": 250.0, "steel": 250.0}
SteelMats = ("304 SS", "303 SS", "316 SS", "18-8 SS", "alloy steel", "CRS 1008", "A36", "steel", "52100", "SUJ2")
# densities, g/mm3 (handbook; printed parts at full density, so masses are high)
Rho = {"PETG": 1.27e-3, "PETG-CF": 1.30e-3, "PLA": 1.24e-3, "ASA": 1.07e-3, "5052-H32": 2.68e-3, "6061-T6": 2.70e-3,
       "6063-T5": 2.70e-3, "cast Al": 2.70e-3, "304 SS": 8.0e-3, "303 SS": 8.0e-3, "316 SS": 8.0e-3, "18-8 SS": 8.0e-3,
       "CRS 1008": 7.85e-3, "A36": 7.85e-3, "steel": 7.85e-3, "alloy steel": 7.85e-3, "52100": 7.85e-3,
       "SUJ2": 7.85e-3, "brass": 8.5e-3, "NdFeB": 7.5e-3, "POM": 1.41e-3, "nylon": 1.14e-3, "rubber": 1.2e-3,
       "mixed": 3.0e-3, "ref": 0.0}

# SendCutSend sheet rules: https://sendcutsend.com/materials/processing-min-max/, .../guidelines/bending/ and
# .../guidelines/tapping/ (read 2026-12-11)
Gauge = {".040 in": 1.016, ".063 in": 1.600, ".060 in": 1.524, ".080 in": 2.032, ".090 in": 2.286, ".125 in": 3.175,
         ".187 in": 4.750, ".250 in": 6.350}
MinFlangeIn = {".040 in": .286, ".063 in": .303, ".080 in": .313, ".090 in": .326, ".125 in": .476, ".060 in": .314}
BendKeep = {".040 in": 6.0, ".063 in": 6.0, ".060 in": 6.0, ".080 in": 6.0, ".090 in": 6.0, ".125 in": 8.0}
TapSizes = {".040 in": (), ".063 in": ("M2", "M3", "M4"), ".060 in": ("M2", "M3", "M4", "M5"),
            ".080 in": ("M2", "M3", "M4", "M5"), ".090 in": ("M2", "M3", "M4", "M5"),
            ".125 in": ("M2", "M3", "M4", "M5"), ".187 in": ("M3", "M4", "M5"), ".250 in": ("M3", "M4", "M5")}
P1SBed = 256.0

# process tolerance defaults (surface position, mm). ALL ASSUMED: each appears in the report's OWED list.
ProcTol = {"laser": (0.13, "SendCutSend laser cut, +-0.005 in on its 304, 1008 and 5052 material pages (read 2026-12-11)"),
           "bend": (0.13, "SendCutSend bent part: cut 0.13 + 0.25 per bend + flange x tan(1 deg), ASSUMED"),
           "print": (0.20, "P1S print, +-0.20 ASSUMED (first prints to measure)"),
           "cut": (0.50, "stock cut in house, +-0.5 ASSUMED"),
           "machined": (0.05, "machined, +-0.05 ASSUMED"),
           "bought": (0.10, "bought part, +-0.10 ASSUMED unless its drawing says"),
           "ref": (0.0, "reference")}

# motor pull-out curves: (rpm, N.cm) at the curve's test current
MotorCurves = {"17HS08-1004S": dict(
    pts=[(45, 6.4), (75, 11.8), (150, 11.8), (300, 11.3), (375, 11.3), (450, 10.8), (525, 10.8), (600, 9.8),
         (675, 9.8), (750, 7.8)],
    test_A=1.0, src="https://www.oyostepper.com/images/upload/File/17HS08-1004S_Torque_Curve.pdf: a copy of the 17HS08-1004S pull-out curve, 1.0 A, 24 V, half step; "
                    "scaling to the set current ASSUMED linear; 1/4 step not tested")}
g = 9.81


# ====================================================================== small helpers
def Vec(v):
    return v if isinstance(v, App.Vector) else V(*[float(x) for x in v])


def PlOut(p):
    q = p.Rotation.Q
    return [p.Base.x, p.Base.y, p.Base.z, q[0], q[1], q[2], q[3]]


def PlIn(a):
    if a is None:
        return App.Placement()
    if isinstance(a, App.Placement):
        return a
    if len(a) == 3:
        return App.Placement(V(*a), App.Rotation())
    return App.Placement(V(a[0], a[1], a[2]), App.Rotation(a[3], a[4], a[5], a[6]))


def BBGap(A, B):
    dx = max(A.XMin - B.XMax, B.XMin - A.XMax, 0)
    dy = max(A.YMin - B.YMax, B.YMin - A.YMax, 0)
    dz = max(A.ZMin - B.ZMax, B.ZMin - A.ZMax, 0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def BBUnion(A, B):
    c = App.BoundBox(A)
    c.add(B)
    return c


def BBOf(points):
    return App.BoundBox(min(p.x for p in points), min(p.y for p in points), min(p.z for p in points),
                        max(p.x for p in points), max(p.y for p in points), max(p.z for p in points))


def BBGrow(A, d):
    c = App.BoundBox(A)
    c.enlarge(d)
    return c


def Corners(bb):
    return [V(x, y, z) for x in (bb.XMin, bb.XMax) for y in (bb.YMin, bb.YMax) for z in (bb.ZMin, bb.ZMax)]


def Placed(sh, pl):
    c = sh.copy()
    c.Placement = pl.multiply(c.Placement)
    return c


def Cyl(r, p, d, s0, s1):
    return Part.makeCylinder(r, s1 - s0, p + d * s0, d)


def Tube(r0, r1, p, d, s0, s1):
    return Cyl(r1, p, d, s0, s1).cut(Cyl(r0, p, d, s0 - 0.1, s1 + 0.1))


def SafeCommonVol(a, b):
    try:
        return a.common(b).Volume, None
    except Exception as e:                                       # a failed boolean proves nothing: reported
        return None, str(e)[:80]


# ---------------------------------------------------------------------- the swept volume of a pure translation
SweepChord = 0.01       # chord of the mesh whose silhouette bounds a free-form face that turns over along the travel
FreeVolChord = 0.05     # chord of the mesh that gives such a face's overlap volume, once something touches its walls


def _Facing(f, u):
    """Which way a face of a solid looks along u: (faces along it, faces against it), over the face's own area."""
    if isinstance(f.Surface, Part.Plane):
        c = f.normalAt(*f.Surface.parameter(f.Vertexes[0].Point if f.Vertexes else f.CenterOfMass)).dot(u)
        return c > 1e-7, c < -1e-7
    pts, tris = f.copy(True, False).tessellate(0.02)
    up = dn = False
    for a, b, c in tris:
        q = (pts[a] + pts[b] + pts[c]) * (1.0 / 3.0)
        n = f.normalAt(*f.Surface.parameter(q)).dot(u)
        up, dn = up or n > 1e-6, dn or n < -1e-6
    return up, dn


def _Silhouette(f, u):
    """The exact curves on which a cylinder, cone or sphere face turns over along u; None for any other surface."""
    s = f.Surface
    reach = f.BoundBox.DiagonalLength + 10.0
    if isinstance(s, Part.Sphere):
        return [Part.makeCircle(s.Radius, s.Center, u)]
    if not isinstance(s, (Part.Cylinder, Part.Cone)):
        return None
    ax = V(s.Axis)
    ax.normalize()
    up = u - ax * u.dot(ax)                                  # the travel square to the axis
    if up.Length < 1e-9:
        return []                                            # along the axis: no turning over
    k = 0.0
    if isinstance(s, Part.Cone):
        sa = s.SemiAngle                                     # the outward normal is cos(sa) e_r - sin(sa) axis
        k = math.tan(sa) * u.dot(ax) / up.Length
        if abs(k) >= 1.0:
            return []
    e1 = V(up)
    e1.normalize()
    e2 = ax.cross(e1)
    mid = (f.BoundBox.Center - s.Center).dot(ax)
    out = []
    for sg in (1.0, -1.0):
        er = e1 * k + e2 * (sg * math.sqrt(1.0 - k * k))
        if isinstance(s, Part.Cylinder):
            o = s.Center + er * s.Radius + ax * mid
            out.append(Part.makeLine(o - ax * reach, o + ax * reach))
        else:
            o, d = s.Center + er * s.Radius, ax * math.cos(s.SemiAngle) + er * math.sin(s.SemiAngle)
            t = mid / max(math.cos(s.SemiAngle), 1e-6)
            out.append(Part.makeLine(o + d * (t - reach), o + d * (t + reach)))
    return out


def _FacingOf(p, f, u):
    """_Facing of a piece p split off face f, judged by the solid's own face there (the split may flip a piece)."""
    pts, tris = p.copy(True, False).tessellate(0.02)
    up = dn = False
    for a, b, c in tris:
        q = (pts[a] + pts[b] + pts[c]) * (1.0 / 3.0)
        n = f.normalAt(*f.Surface.parameter(q)).dot(u)
        up, dn = up or n > 1e-4, dn or n < -1e-4
    return up, dn


def _FreeWalls(f, u, rel):
    """For a free-form face that turns over along the travel: the face at both ends, its edges swept, and the silhouette
    of its SweepChord mesh swept. These bound what the face sweeps."""
    end = f.copy()
    end.translate(rel)
    out = [f, end]
    for e in f.Edges:
        try:
            w = e.extrude(rel)
            if w.Area > 1e-6:
                out.append(w)
        except Exception:
            pass
    pts, tris = f.copy(True, False).tessellate(SweepChord)
    side = {}
    for tr in tris:
        n = (pts[tr[1]] - pts[tr[0]]).cross(pts[tr[2]] - pts[tr[0]])
        if n.Length < 1e-12:
            continue
        sg = n.dot(u) > 0
        for k in range(3):
            side.setdefault((min(tr[k], tr[(k + 1) % 3]), max(tr[k], tr[(k + 1) % 3])), []).append(sg)
    for (a, b), sg in side.items():
        if len(sg) == 2 and sg[0] != sg[1]:
            e = pts[b] - pts[a]
            if e.Length > 1e-7 and e.cross(u).Length > 1e-7:
                out.append(Part.makeLine(pts[a], pts[b]).extrude(rel))
    return out


def _Prism(f, rel):
    """f extruded along rel, outside out: a face split off by generalFuse can come back reversed, and OCC's booleans with
    an inside-out solid are wrong."""
    p = f.extrude(rel)
    if p.Volume < 0:
        p.reverse()
    return p


def SweptSolids(A0, rel):
    """A0 moved along rel fills A0 and the prisms of its leading faces, nothing else. A prism is a valid solid only when
    its whole face leads, so a curved face that turns over along the travel is split there first: exactly for cylinders,
    cones and spheres. Other surfaces are bounded by _FreeWalls instead. Returns Rec(A0, Rel, Exact, Free, Walls)."""
    u = V(rel)
    u.normalize()
    exact, free, walls = [A0], [], []
    for f in A0.Faces:
        up, dn = _Facing(f, u)
        if not up:                                           # trailing and parallel faces sweep no new volume
            continue
        if not dn:
            exact.append(_Prism(f, rel))
            continue
        curves, pieces = _Silhouette(f, u), None
        if curves:
            try:
                parts = [q for q in f.generalFuse(curves)[0].Faces if q.Area > 1e-9]
                if abs(sum(q.Area for q in parts) - f.Area) < 1e-5 * max(f.Area, 1.0):
                    look = [(q, _FacingOf(q, f, u)) for q in parts]
                    if not any(a and b for _, (a, b) in look):
                        pieces = [q for q, (a, b) in look if a]
            except Exception:
                pieces = None
        if pieces is not None:
            exact += [_Prism(q, rel) for q in pieces]
        else:
            free.append(f)
            walls += _FreeWalls(f, u, rel)
    return Rec(A0=A0, Rel=V(rel), Exact=exact, Free=free, Walls=walls)


def _Polish(sw, B0, p):
    """The gap of the moving part itself at the position where the swept gap was found (p: the nearest point of B0). OCC's
    distance to a circle swept at an angle can be 0.001 too large; the part's own faces do not have that error."""
    def H(t):
        return sw.A0.distToShape(Part.Vertex(p - sw.Rel * t))[0]

    def G(t):
        m = sw.A0.copy()
        m.translate(sw.Rel * t)
        return m.distToShape(B0)[0]

    t = min((H(k / 40.0), k / 40.0) for k in range(41))[1]
    best, step = (G(t), t), 1.0 / 40.0
    while step * sw.Rel.Length > 0.005:
        step /= 3.0
        best = min([best] + [(G(min(1.0, max(0.0, best[1] + k * step))), min(1.0, max(0.0, best[1] + k * step)))
                             for k in (-2, -1, 1, 2)])
    return best[0]


def SweptGap(sw, B0, near=0.0):
    """(least gap, overlap volume) of B0 against SweptSolids' result. A gap to a free-form wall is given less SweepChord,
    so it is never overstated. The volume is that of the fused overlaps, or an upper bound where OCC cannot fuse them.
    A gap under 'near' is measured again on the moving part itself (_Polish), and the smaller value counts."""
    bbB = B0.BoundBox
    r = Part.makeCompound(sw.Exact).distToShape(B0)
    d, pB = r[0], r[1][0][1]
    if sw.Walls and d > 1e-6:
        for g, k in sorted((BBGap(m.BoundBox, bbB), k) for k, m in enumerate(sw.Walls)):
            if g >= d or d <= 1e-6:
                break
            d = min(d, max(sw.Walls[k].distToShape(B0)[0] - SweepChord, 0.0))
    if d > 1e-6:
        # OCC measures between boundaries, so a body wholly inside another reads as clear. B0 crosses no boundary of the
        # swept volume here: each of its solids is all inside or all outside, and so is A0 against B0.
        for b in (B0.Solids or [B0]):
            q = b.Vertexes[0].Point
            if BBGap(BBOf([q, q - sw.Rel]), sw.A0.BoundBox) <= 0:
                ray = Part.makeLine(q - sw.Rel, q)
                if ray.distToShape(sw.A0)[0] < 1e-7 or any(s.isInside(q, 1e-7, True) or s.isInside(q - sw.Rel, 1e-7, True)
                                                          for s in sw.A0.Solids):
                    return 0.0, abs(b.Volume)
        for s in sw.A0.Solids:
            q = s.Vertexes[0].Point
            if any(b.isInside(q, 1e-7, True) for b in B0.Solids):
                return 0.0, abs(s.Volume)
        if d < near:
            d = min(d, _Polish(sw, B0, pB))
        return d, 0.0
    prisms = list(sw.Exact)
    u = V(sw.Rel)
    u.normalize()
    for f in sw.Free:                                        # only the mesh prisms that can reach B0
        pts, tris = f.copy(True, False).tessellate(FreeVolChord)
        for tr in tris:
            t3 = [pts[k] for k in tr]
            n = (t3[1] - t3[0]).cross(t3[2] - t3[0])
            if n.Length < 1e-12 or n.dot(u) <= 1e-7 * n.Length:
                continue
            bb = BBOf(t3 + [x + sw.Rel for x in t3])
            if BBGap(bb, bbB) <= 0:
                prisms.append(_Prism(Part.Face(Part.makePolygon(t3 + [t3[0]])), sw.Rel))
    bits = []
    for x in prisms:
        if BBGap(x.BoundBox, bbB) > 0:
            continue
        c = x.common(B0)
        if abs(c.Volume) > 1e-9:
            bits.append(c)
    if not bits:
        return d, 0.0
    most, vol = max(abs(c.Volume) for c in bits), None
    if len(bits) == 1:
        vol = most
    elif len(bits) <= 60:
        try:
            fu = bits[0].multiFuse(bits[1:])
            if fu.isValid() and abs(fu.Volume) >= most * 0.999:
                vol = abs(fu.Volume)
        except Exception:
            pass
    if vol is None:                                          # no sound fuse: the sum, which can count a place twice
        vol = sum(abs(c.Volume) for c in bits)
    return 0.0, min(vol, abs(B0.Volume))


def AxisSpan(shape, p, d, r0, r1, s0=-200.0, s1=400.0):
    """(first, last) distance along the axis (p, d) of the material of 'shape' inside the tube r0..r1, or None."""
    try:
        c = Tube(r0, r1, p, d, s0, s1).common(shape)
    except Exception:
        return None
    if c.Volume < 1e-6:
        return None
    ss = []
    for e in c.Edges:
        for q in e.discretize(16):
            ss.append((q - p).dot(d))
    return (min(ss), max(ss)) if ss else None


# ====================================================================== hole cutting for the subs (their own table)
def HoleTool(h, extra=0.5, through=600.0):
    """The solid one hole record removes from its part: a cylinder from 'extra' outside the entry to its depth (or
    'through'), plus a counterbore or a 90 deg countersink for an ISO 10642 head. Slots: the cylinder swept along
    slot_dir over slot_len."""
    r = h.Dia / 2.0
    s1 = float(h.Depth) if h.Depth is not None else through
    t = Cyl(r, h.P, h.Axis, -extra, s1)
    if h.Op == "cbore" and h.Cbore:
        t = t.fuse(Cyl(h.Cbore[0] / 2.0, h.P, h.Axis, -extra, float(h.Cbore[1])))
    elif h.Op == "csk":
        rk = FastData[h.Size]["Fhcs"] / 2.0 + 0.1
        t = t.fuse(Part.makeCone(rk + extra, r, rk + extra - r, h.P - h.Axis * extra, h.Axis))
    if h.Op == "slot" and h.SlotDir is not None and h.SlotLen:
        t = t.fuse(Cyl(r, h.P + h.SlotDir * h.SlotLen, h.Axis, -extra, s1))
        n = h.SlotDir.cross(h.Axis)
        n.normalize()
        o = h.P - n * r - h.Axis * extra
        f = Part.Face(Part.makePolygon([o, o + h.SlotDir * h.SlotLen, o + h.SlotDir * h.SlotLen + n * 2 * r,
                                        o + n * 2 * r, o]))
        t = t.fuse(f.extrude(h.Axis * (s1 + extra)))
    return t


def CutHoles(solid, holes):
    """Cut a list of hole records (Sub.holes_of(part_id)) into a solid. The sub calls this; the checker never does."""
    sh = solid
    for h in holes:
        sh = sh.cut(HoleTool(h))
    try:
        sh = sh.removeSplitter()
    except Exception:
        pass
    return sh


# ====================================================================== the contract's records
class Rec(object):
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Sub(object):
    """One subassembly's hand-over (CONTRACT.md). Ids start with '<prefix>/'."""

    def __init__(self, prefix):
        assert re.match(r"^[A-Za-z0-9_]+$", prefix), prefix
        self.Prefix = prefix
        self.Parts, self.Holes, self.Fasts, self.Movers = OrderedDict(), OrderedDict(), OrderedDict(), OrderedDict()
        self.States, self.Seqs, self.Pays = OrderedDict(), OrderedDict(), OrderedDict()
        self.Contacts, self.Margins, self.Params, self.Conflicts, self.Owed, self.BomExtra = [], [], [], [], [], []
        self.Covers, self.Rest = [], None
        self.Errors = []

    def _id(self, i, what):
        if not i.startswith(self.Prefix + "/"):
            self.Errors.append("%s id '%s' does not start with '%s/'" % (what, i, self.Prefix))
        return i

    def part(self, id, label, kind, proc, mat, solid, mover, stock="", vendor="", pn="", located_by=None, tol=None,
             bends=0, flange_max=0.0, flanges=(), bend_lines=(), qty=1, note=""):
        self._id(id, "part")
        assert id not in self.Parts, id
        if proc not in ProcTol and proc != "bend":
            self.Errors.append("part %s: process '%s' is not one of %s" % (id, proc, sorted(ProcTol)))
        self.Parts[id] = Rec(Id=id, Label=label, Kind=kind, Proc=proc, Mat=mat, Solid=solid, Mover=mover, Stock=stock,
                             Vendor=vendor, Pn=pn, LocatedBy=located_by, Tol=tol, Bends=bends, FlangeMax=flange_max,
                             Flanges=list(flanges), BendLines=[(Vec(a), Vec(b)) for a, b in bend_lines], Qty=qty,
                             Note=note, Sub=self.Prefix)
        return id

    def hole(self, id, part, p, axis, dia, depth=None, op="clear", size="M3", purpose="", cbore=None, thread_len=None,
             insert=None, pem=None, slot_len=0.0, slot_dir=None):
        self._id(id, "hole")
        assert id not in self.Holes, id
        a = Vec(axis)
        self.Holes[id] = Rec(Id=id, Part=part, P=Vec(p), Axis=a.normalize() if a.Length > 0 else a, Dia=float(dia),
                             Depth=depth, Op=op, Size=size, Purpose=purpose, Cbore=cbore, ThreadLen=thread_len,
                             Insert=insert, Pem=pem, SlotLen=slot_len, SlotDir=Vec(slot_dir) if slot_dir else None)
        return id

    def holes_of(self, part):
        return [h for h in self.Holes.values() if h.Part == part]

    def fastener(self, id, size, kind, L, p0, d, mover, stack, end, washers=(), load_N=None, pn="", note=""):
        self._id(id, "fastener")
        assert id not in self.Fasts, id
        dd = Vec(d)
        self.Fasts[id] = Rec(Id=id, Size=size, Kind=kind, L=float(L), P0=Vec(p0), D=dd.normalize(), Mover=mover,
                             Stack=list(stack), End=tuple(end), Washers=list(washers), Load=load_N, Pn=pn, Note=note)
        return id

    def mover(self, id, parent=None, joint=("fixed",), pos_tol=0.2, drive=None, note=""):
        self._id(id, "mover")
        j = list(joint)
        if j[0] == "prismatic":
            j[1] = Vec(j[1]).normalize()
        elif j[0] == "revolute":
            j[1], j[2] = Vec(j[1]), Vec(j[2]).normalize()
        self.Movers[id] = Rec(Id=id, Parent=parent, Joint=tuple(j), PosTol=pos_tol, Drive=drive, Note=note)
        return id

    def state(self, key, title, joints=None, payloads=None, note=""):
        self.States[key] = Rec(Key=key, Title=title, Joints=dict(joints or {}),
                               Pays={k: (v[0], PlIn(v[1])) for k, v in (payloads or {}).items()}, Note=note)
        return key

    def rest(self, key):
        """The state this sub stands in while another sub moves (CONTRACT 5a): give the fullest one. In a combined run its
        joints and payloads are added to every state that only other subs define."""
        self.Rest = key
        return key

    def cover(self, name, states=(), payloads=(), count=None, joints=None, swept=None, carrier=None, why=""):
        """A condition the check must have looked at (CONTRACT 5a). At least one state (each of 'states', when named) must
        hold 'joints' {mover: value} within 0.01 and at least 'count' (default all) of 'payloads', given as exact ids, or
        as 'prefix*' with a count. carrier: only payloads riding that mover count. swept=(mover, low, high): motions
        between such states must cover the whole range, together."""
        self.Covers.append(Rec(Name=name, States=list(states), Payloads=list(payloads), Count=count,
                               Joints=dict(joints or {}), Swept=list(swept) if swept else None, Carrier=carrier, Why=why, Sub=self.Prefix))

    def sequence(self, name, keys):
        self.Seqs[name] = list(keys)

    def payload(self, id, kind, solid=None, tol=0.2, located_by=None):
        self._id(id, "payload")
        self.Pays[id] = Rec(Id=id, Kind=kind, Solid=solid if solid is not None else PayloadSolid(kind), Tol=tol,
                            LocatedBy=located_by)
        return id

    def contact(self, a, b, reason, max_mm3, states=None):
        for x in (a, b):
            if any(c in x for c in "*?[]"):
                self.Errors.append("contact %s - %s: patterns are not allowed (CONTRACT 7)" % (a, b))
        self.Contacts.append(Rec(A=a, B=b, Reason=reason, Max=float(max_mm3), States=states, Sub=self.Prefix,
                                 Kind="contact", Approach=None))

    def engage(self, carrier, payload, reason, max_mm3, engaged_states, approach_min):
        """An intended engagement of a carrier part (a fork tine, a comb, a lift follower) with its own payload
        (CONTRACT 7a). In the states named in engaged_states it is a listed contact (overlap at most max_mm3). In every
        other state, and in every motion whose two end states are both outside them, the pair needs a positive gap: the
        nominal gap less both tolerance chains (the worst case) must stay over approach_min, the stated allowance, or it
        is a FAIL. The 2.0 payload rule does not apply to this one pair; it applies to everything else."""
        for x in (carrier, payload):
            if any(c in x for c in "*?[]"):
                self.Errors.append("engage %s - %s: patterns are not allowed" % (carrier, payload))
        if approach_min is None or float(approach_min) < 0:
            self.Errors.append("engage %s - %s: approach_min must be given, 0 or more" % (carrier, payload))
        self.Contacts.append(Rec(A=carrier, B=payload, Reason=reason, Max=float(max_mm3), States=list(engaged_states),
                                 Sub=self.Prefix, Kind="engage", Approach=float(approach_min or 0.0)))

    def margin(self, id, value, required, unit, inputs=(), note=""):
        self.Margins.append(Rec(Id=id, Value=float(value), Required=float(required), Unit=unit, Inputs=list(inputs),
                                Note=note, Sub=self.Prefix))

    def param(self, name, value, unit, source):
        self.Params.append(Rec(Name=name, Value=value, Unit=unit, Source=source, Sub=self.Prefix))

    def conflict(self, text, issue=""):
        self.Conflicts.append(Rec(Text=text, Issue=issue, Sub=self.Prefix))

    def owed(self, text, kind, blocks=()):
        self.Owed.append(Rec(Text=text, Kind=kind, Blocks=list(blocks), Sub=self.Prefix))

    def bom_extra(self, group, part, pn, vendor, qty, unit, note=""):
        self.BomExtra.append(Rec(Group=group, Part=part, Pn=pn, Vendor=vendor, Qty=qty, Unit=unit, Note=note,
                                 Sub=self.Prefix))

    # ------------------------------------------------------------------ export and load
    def export(self, folder):
        os.makedirs(os.path.join(folder, "solids"), exist_ok=True)

        def SolidFile(i, sh):
            fn = re.sub(r"[^A-Za-z0-9_.-]", "_", i) + ".brep"
            sh.exportBrep(os.path.join(folder, "solids", fn))
            return fn

        def Vo(v):
            return None if v is None else [v.x, v.y, v.z]

        M = dict(prefix=self.Prefix, contract=1)
        M["parts"] = [dict(r.__dict__, Solid=SolidFile(r.Id, r.Solid),
                           BendLines=[[Vo(a), Vo(b)] for a, b in r.BendLines]) for r in self.Parts.values()]
        M["holes"] = [dict(r.__dict__, P=Vo(r.P), Axis=Vo(r.Axis), SlotDir=Vo(r.SlotDir)) for r in self.Holes.values()]
        M["fasts"] = [dict(r.__dict__, P0=Vo(r.P0), D=Vo(r.D)) for r in self.Fasts.values()]
        mv = []
        for r in self.Movers.values():
            j = [x if not isinstance(x, App.Vector) else Vo(x) for x in r.Joint]
            mv.append(dict(r.__dict__, Joint=j))
        M["movers"] = mv
        M["states"] = [dict(Key=r.Key, Title=r.Title, Joints=r.Joints, Note=r.Note,
                            Pays={k: [c, PlOut(p)] for k, (c, p) in r.Pays.items()}) for r in self.States.values()]
        M["seqs"] = self.Seqs
        M["pays"] = [dict(Id=r.Id, Kind=r.Kind, Tol=r.Tol, LocatedBy=r.LocatedBy,
                          Solid=SolidFile(r.Id, r.Solid)) for r in self.Pays.values()]
        for k in ("Contacts", "Margins", "Params", "Conflicts", "Owed", "BomExtra", "Covers"):
            M[k.lower()] = [r.__dict__ for r in getattr(self, k)]
        M["rest"] = self.Rest
        json.dump(M, open(os.path.join(folder, "manifest.json"), "w"), indent=1, default=str)
        return folder


def Load(folder):
    M = json.load(open(os.path.join(folder, "manifest.json")))
    S = Sub(M["prefix"])

    def Sh(fn):
        s = Part.Shape()
        s.read(os.path.join(folder, "solids", fn))
        return s

    for r in M["parts"]:
        r = dict(r)
        r["Solid"] = Sh(r["Solid"])
        r["BendLines"] = [(Vec(a), Vec(b)) for a, b in r["BendLines"]]
        S.Parts[r["Id"]] = Rec(**r)
    for r in M["holes"]:
        r = dict(r)
        r["P"], r["Axis"] = Vec(r["P"]), Vec(r["Axis"])
        r["SlotDir"] = Vec(r["SlotDir"]) if r["SlotDir"] else None
        S.Holes[r["Id"]] = Rec(**r)
    for r in M["fasts"]:
        r = dict(r)
        r["P0"], r["D"] = Vec(r["P0"]), Vec(r["D"])
        r["Stack"] = [tuple(x) for x in r["Stack"]]
        r["End"] = tuple(r["End"])
        S.Fasts[r["Id"]] = Rec(**r)
    for r in M["movers"]:
        r = dict(r)
        j = r["Joint"]
        if j[0] == "prismatic":
            j = (j[0], Vec(j[1]))
        elif j[0] == "revolute":
            j = (j[0], Vec(j[1]), Vec(j[2]))
        r["Joint"] = tuple(j)
        S.Movers[r["Id"]] = Rec(**r)
    for r in M["states"]:
        S.States[r["Key"]] = Rec(Key=r["Key"], Title=r["Title"], Joints=r["Joints"], Note=r.get("Note", ""),
                                 Pays={k: (c, PlIn(p)) for k, (c, p) in r["Pays"].items()})
    S.Seqs = OrderedDict(M["seqs"])
    for r in M["pays"]:
        S.Pays[r["Id"]] = Rec(Id=r["Id"], Kind=r["Kind"], Tol=r["Tol"], LocatedBy=r["LocatedBy"], Solid=Sh(r["Solid"]))
    for k in ("Contacts", "Margins", "Params", "Conflicts", "Owed", "BomExtra"):
        setattr(S, k, [Rec(**r) for r in M[k.lower()]])
    S.Covers = [Rec(**r) for r in M.get("covers", [])]
    S.Rest = M.get("rest")
    for c in S.Contacts:
        if not hasattr(c, "Kind"):
            c.Kind, c.Approach = "contact", None
    return S


_PayCache = {}


def PayloadSolid(kind):
    """The real payload solids (make_payloads.py builds them from tools/build_filter_cartridge.py when missing):
    'mask': the lobe-hold mask with a solid stencil disc (gaps to it are never larger than to the real stencil), axis
    at the origin, bottom z 0, label ear at 270 deg; 'cartridge': one cartridge, axis at the origin, bottom z 0."""
    fn = {"mask": "Mask.brep", "cartridge": "Cartridge.brep"}[kind]
    if fn not in _PayCache:
        import make_payloads
        if not make_payloads.Fresh(PayloadDir):              # missing, or the generator changed since
            make_payloads.Make(PayloadDir)
        s = Part.Shape()
        s.read(os.path.join(PayloadDir, fn))
        _PayCache[fn] = s
    return _PayCache[fn].copy()


def Mask():
    return PayloadSolid("mask")


def Cartridge():
    return PayloadSolid("cartridge")


# ====================================================================== margin helpers
def ScrewTorque(F_N, lead, dm, mu, starts=1, half_angle=15.0):
    """N.m to lift F_N on a trapezoidal screw (lead mm, mean dia dm mm, thread friction mu)."""
    lam = math.atan(lead / (math.pi * dm))
    mu_ = mu / math.cos(math.radians(half_angle))
    return F_N * dm / 2.0 * (math.tan(lam) + mu_) / (1 - mu_ * math.tan(lam)) / 1000.0


def SelfLockMu(lead, dm, half_angle=15.0):
    return math.tan(math.atan(lead / (math.pi * dm))) * math.cos(math.radians(half_angle))


def MotorTorqueAt(curve, rpm, current_A):
    c = MotorCurves[curve]
    pts = c["pts"]
    lo = min(t for r, t in pts if r <= max(rpm, pts[0][0]))        # the lowest point of the curve up to the speed
    return lo / 100.0 * current_A / c["test_A"]


def MotorMargin(curve, current_A, F_N=None, T_load=None, rpm=0.0):
    T = MotorTorqueAt(curve, rpm, current_A)
    return T / T_load, T


def EulerMargin(F_N, E_MPa, I_mm4, L_mm, K=2.0):
    """Euler buckling load over F (K: 2 for a cantilever, 1 pinned-pinned, 0.7 fixed-pinned, 0.5 fixed-fixed)."""
    Pcr = math.pi ** 2 * E_MPa * I_mm4 / (K * L_mm) ** 2
    return Pcr / F_N, Pcr


def TabMargin(F_N, e_mm, b_mm, t_mm, yield_MPa):
    sig = 6.0 * F_N * e_mm / (b_mm * t_mm ** 2)
    return yield_MPa / sig, sig


# ====================================================================== the world
class Item(object):
    def __init__(self, id, kind, local, mover, ref=False, pay=False, owner=None):
        self.Id, self.Kind, self.Local, self.Mover, self.Ref, self.Pay, self.Owner = id, kind, local, mover, ref, pay, owner
        self.LBB = local.BoundBox


def FastenerShapes(f, nutSeat=None):
    """Local shapes (axis +z from the head's seat, p0) of the screw (head + shank), its head washer and, for nut ends,
    the nut's washer and the nut. With a head washer the head sits on the washer: the washer fills 0 to its thickness
    and the first stack part starts under it."""
    fd = FastData[f.Size]
    dn = float(f.Size[1:])
    O, Z = V(0, 0, 0), V(0, 0, 1)
    sh = Cyl(dn / 2, O, Z, 0.0, f.L)
    if f.Kind in ("shcs", "bhcs", "lowhead"):
        dk, k = fd[{"shcs": "Shcs", "bhcs": "Bhcs", "lowhead": "Low"}[f.Kind]]
        sh = sh.fuse(Cyl(dk / 2, O, Z, -k, 0.0))
    elif f.Kind == "fhcs":
        dk = fd["Fhcs"]
        sh = sh.fuse(Part.makeCone(dk / 2, dn / 2, (dk - dn) / 2, O, Z))
    out = [("screw", sh)]
    for where, size in f.Washers:
        if where == "head":
            wd, wt = NutWasher[size]
            out.append(("washer_head", Cyl(wd / 2, O, Z, 0.0, wt).cut(Cyl(dn / 2, O, Z, -1.0, wt + 1.0))))
    if f.End[0] in ("nut", "nylock") and nutSeat is not None:
        s, m = (NylockData if f.End[0] == "nylock" else NutData)[f.Size]
        s0 = nutSeat
        if any(w[0] == "nut" for w in f.Washers):
            wd, wt = NutWasher[f.Size]
            out.append(("washer_nut", Cyl(wd / 2, O, Z, s0, s0 + wt).cut(Cyl(dn / 2, O, Z, s0 - 1, s0 + wt + 1))))
            s0 += wt
        rc = s / math.sqrt(3.0)
        pts = [V(rc * math.cos(math.radians(30 + 60 * i)), rc * math.sin(math.radians(30 + 60 * i)), s0) for i in range(6)]
        hexf = Part.Face(Part.makePolygon(pts + [pts[0]]))
        out.append(("nut", hexf.extrude(V(0, 0, m)).cut(Cyl(dn / 2, O, Z, s0 - 1, s0 + m + 1))))
    pl = App.Placement(f.P0, App.Rotation(V(0, 0, 1), f.D))
    return [(n, Placed(s_, pl)) for n, s_ in out]


class World(object):
    """All subs merged: parts, holes, fasteners, movers, payloads; kinematics and placed shapes."""

    def __init__(self, subs):
        self.Subs = subs
        self.Parts, self.Holes, self.Fasts, self.Movers, self.Pays = OrderedDict(), OrderedDict(), OrderedDict(), \
            OrderedDict(), OrderedDict()
        self.States, self.Seqs = OrderedDict(), OrderedDict()
        self.Contacts, self.Margins, self.Params, self.Conflicts, self.Owed, self.Errors = [], [], [], [], [], []
        self.Covers = []
        for S in subs:
            for nm in ("Parts", "Holes", "Fasts", "Movers", "Pays"):
                d = getattr(self, nm)
                for k, r in getattr(S, nm).items():
                    if k in d:
                        self.Errors.append("%s id '%s' given twice" % (nm[:-1].lower(), k))
                    d[k] = r
            for k, r in S.States.items():
                if k in self.States:                         # merged state: joints and payloads of both subs
                    self.States[k].Joints.update(r.Joints)
                    self.States[k].Pays.update(r.Pays)
                else:
                    self.States[k] = Rec(Key=r.Key, Title=r.Title, Joints=dict(r.Joints), Pays=dict(r.Pays), Note=r.Note)
            for k, s in S.Seqs.items():
                if k in self.Seqs and self.Seqs[k] != s:
                    self.Errors.append("sequence '%s' differs between subs" % k)
                self.Seqs[k] = s
            self.Contacts += S.Contacts
            self.Margins += S.Margins
            self.Params += S.Params
            self.Conflicts += S.Conflicts
            self.Owed += S.Owed
            self.Covers += S.Covers
            self.Errors += S.Errors
        # a state that only some subs define: the others stand in their rest state there, stacks included
        for S in subs:
            if S.Rest is not None and S.Rest not in S.States:
                self.Errors.append("sub %s: its rest state '%s' is not defined" % (S.Prefix, S.Rest))
                continue
            for k in self.States:
                if k in S.States:
                    continue
                if S.Rest is None:
                    if S.Pays or any(float(v) for r in S.States.values() for v in r.Joints.values()):
                        self.Errors.append("sub %s has no rest state, so state '%s' of another sub was checked without its "
                                           "payloads and with its movers at 0: give S.rest()" % (S.Prefix, k))
                        break
                    continue
                r = S.States[S.Rest]
                for m, v in r.Joints.items():
                    self.States[k].Joints.setdefault(m, v)
                for q, v in r.Pays.items():
                    self.States[k].Pays.setdefault(q, v)
        what = OrderedDict()                                 # one namespace: a screw named like a part hid the part
        for nm, d in (("part", self.Parts), ("fastener", self.Fasts), ("payload", self.Pays)):
            for k in d:
                if k in what:
                    self.Errors.append("id '%s' is both a %s and a %s: parts, fasteners and payloads share one "
                                       "namespace; rename one" % (k, what[k], nm))
                what.setdefault(k, nm)
        self.Movers.setdefault("fixed", Rec(Id="fixed", Parent=None, Joint=("fixed",), PosTol=0.0, Drive=None, Note=""))
        self._pl = {}
        self.Items = OrderedDict()
        self._Build()

    # ------------------------------------------------------------------ kinematics
    def MoverPl(self, m, J):
        r = self.Movers[m]
        par = self.MoverPl(r.Parent, J) if r.Parent else App.Placement()
        v = float(J.get(m, 0.0))
        j = r.Joint
        if j[0] == "prismatic":
            loc = App.Placement(j[1] * v, App.Rotation())
        elif j[0] == "revolute":
            loc = App.Placement(V(0, 0, 0), App.Rotation(j[2], v), j[1])
        else:
            loc = App.Placement()
        return par.multiply(loc)

    def Chain(self, m):
        out = []
        while m:
            out.append(m)
            m = self.Movers[m].Parent if m in self.Movers else None
        return out

    # ------------------------------------------------------------------ items
    def _Build(self):
        for k, p in self.Parts.items():
            if p.Mover not in self.Movers:
                self.Errors.append("part %s: mover '%s' not defined" % (k, p.Mover))
                p.Mover = "fixed"                            # reported; the rest of the check still runs
            self.Items[k] = Item(k, "part", p.Solid, p.Mover, ref=(p.Proc == "ref"))
        self.NutSeat = {}
        for k, f in self.Fasts.items():
            seat = self._NutSeat(f) if f.End[0] in ("nut", "nylock") else None
            self.NutSeat[k] = seat
            for n, s_ in FastenerShapes(f, seat):
                iid = k if n == "screw" else k + "#" + n
                if iid in self.Items:                        # a FAIL already (World.Errors); keep both items checked
                    iid = k + "#screw"
                self.Items[iid] = Item(iid, "fastener", s_, f.Mover, owner=k)

    def _NutSeat(self, f):
        """The far face of the last stack part along the screw (the nut's seat), from the part's geometry."""
        if not f.Stack:
            return None
        pk, hk = f.Stack[-1]
        if pk not in self.Parts:
            return None
        sp = AxisSpan(self.Parts[pk].Solid, f.P0, f.D, float(f.Size[1:]) / 2 + 0.6, float(f.Size[1:]) / 2 + 1.5)
        return sp[1] if sp else None

    def PayItems(self, St):
        out = []
        for pid, (car, loc) in St.Pays.items():
            if pid not in self.Pays or car not in self.Movers:
                continue
            out.append((pid, car, loc))
        return out

    def ItemWorld(self, it, J, payloc=None):
        pl = self.MoverPl(it.Mover, J)
        if payloc is not None:
            pl = pl.multiply(payloc)
        key = (it.Id, tuple(round(x, 6) for x in PlOut(pl)))
        if key not in self._pl:
            if len(self._pl) > 20000:
                self._pl.clear()
            self._pl[key] = Placed(it.Local, pl)
        return self._pl[key]

    # ------------------------------------------------------------------ tolerance chains
    def PartTol(self, pid, seen=None):
        """(tolerance, [(what, value, basis)]) of a part: its own, then every part it is located on."""
        seen = seen or set()
        if pid in seen or pid not in self.Parts:
            return 0.0, []
        seen.add(pid)
        p = self.Parts[pid]
        if p.Tol is not None:
            t, why = float(p.Tol), "given by the sub"
        elif p.Proc == "bend":
            t = ProcTol["laser"][0] + 0.25 * p.Bends + p.FlangeMax * math.tan(math.radians(1.0))
            why = ProcTol["bend"][1]
        else:
            t, why = ProcTol.get(p.Proc, (0.1, "unknown process"))[0], ProcTol.get(p.Proc, (0, "unknown"))[1]
        out = [(pid, t, why)]
        if p.LocatedBy:
            t2, o2 = self.PartTol(p.LocatedBy, seen)
            t += t2
            out += o2
        return t, out

    def ItemTol(self, iid):
        if iid in self.Pays:
            r = self.Pays[iid]
            t, ch = r.Tol, [(iid, r.Tol, "payload")]
            if r.LocatedBy:
                t2, c2 = self.PartTol(r.LocatedBy)
                t, ch = t + t2, ch + c2
            return t, ch
        it = self.Items.get(iid)
        if it is not None and it.Kind == "fastener":
            f = self.Fasts[it.Owner]
            t, ch = 0.1, [(iid, 0.1, "screw position in its clearance hole, ASSUMED")]
            if f.Stack:
                t2, c2 = self.PartTol(f.Stack[0][0])
                t, ch = t + t2, ch + c2
            return t, ch
        return self.PartTol(iid)

    def MoverTol(self, ma, mb):
        ca, cb = self.Chain(ma), self.Chain(mb)
        return sum(self.Movers[m].PosTol for m in ca if m not in cb) + sum(self.Movers[m].PosTol for m in cb if m not in ca)


# ====================================================================== the checker
class Result(object):
    def __init__(self):
        self.Fails, self.Conflicts, self.Owed, self.Warns, self.Notes = [], [], [], [], []
        self.Sec = OrderedDict()

    def Fail(self, cid, text):
        self.Fails.append((cid, text))

    def Out(self, sec, line):
        self.Sec.setdefault(sec, []).append(line)


class Checker(object):
    def __init__(self, subs, log=None):
        self.W = World(subs)
        self.R = Result()
        self.T0 = time.time()
        self.LogF = log
        self.Cache = {}
        self.ContactMax = OrderedDict()
        self.PayRows = {}
        self.Joint = {}                            # (fastener id, part id) -> allowed overlap, reason
        self.Swept = {}
        self.ContactTouch = set()
        self.ContactGap = {}                       # listed contact -> (least gap measured, where)
        cs = {}
        for c in self.W.Contacts:
            k = frozenset((c.A, c.B))
            if k in cs:
                self.R.Fail("contact:%s|%s" % (c.A, c.B), "contact %s - %s listed twice" % (c.A, c.B))
            cs[k] = c
            for x in (c.A, c.B):
                if x not in self.W.Items and x not in self.W.Pays:
                    self.R.Fail("contact:%s|%s" % (c.A, c.B), "contact names '%s', which is no part, screw or payload" % x)
            self.ContactMax[k] = 0.0
            if getattr(c, "Kind", "contact") == "engage":
                if c.B not in self.W.Pays and c.A not in self.W.Pays:
                    self.R.Fail("engage:%s|%s" % (c.A, c.B), "engage %s - %s: neither is a payload; use contact()" % (c.A, c.B))
                for sk in c.States:
                    if sk not in self.W.States:
                        self.R.Fail("engage:%s|%s" % (c.A, c.B), "engage %s - %s names state '%s', not defined" % (
                            c.A, c.B, sk))
        self.CS = cs
        self.EngRows = {}

    def Log(self, s):
        if self.LogF:
            self.LogF.write("%7.0f s  %s\n" % (time.time() - self.T0, s))
            self.LogF.flush()

    # ------------------------------------------------------------------ pair measurement
    def Measure(self, a, A, b, B, need_dist):
        """(overlap volume, distance or None, error)."""
        # the whole placement: a part turned in place can keep its bounding box
        key = (a, tuple(round(x, 6) for x in PlOut(A.Placement)), b, tuple(round(x, 6) for x in PlOut(B.Placement)),
               need_dist)
        if key in self.Cache:
            return self.Cache[key]
        gbb = BBGap(A.BoundBox, B.BoundBox)
        vol, err = 0.0, None
        if gbb == 0:
            vol, err = SafeCommonVol(A, B)
            if vol is None:
                vol = 0.0
        d = None
        if need_dist and vol <= Eps and err is None:
            try:
                d = A.distToShape(B)[0]
            except Exception as e:
                err = "distToShape: " + str(e)[:60]
        r = (vol, d, err)
        if len(self.Cache) > 50000:
            self.Cache.clear()
        self.Cache[key] = r
        return r

    def PairRule(self, a, b, keys=()):
        """The rule of a pair: ('skip'), ('joint', max, why), ('contact', rec), ('engage', rec), ('pay',), ('none',).
        keys: the state (or the two end states of a motion) being checked; an engagement is a contact when one of them
        is an engaged state, else it needs its approach gap."""
        ia, ib = self.W.Items.get(a), self.W.Items.get(b)
        ra = ia.Ref if ia else False
        rb = ib.Ref if ib else False
        if ra and rb:
            return ("skip",)
        for x, y in ((a, b), (b, a)):
            ix = self.W.Items.get(x)
            if ix is not None and ix.Kind == "fastener":
                k = (ix.Owner, y)
                if k in self.Joint:
                    return ("joint",) + self.Joint[k]
                iy = self.W.Items.get(y)
                if iy is not None and iy.Kind == "fastener" and iy.Owner == ix.Owner:
                    return ("joint", 0.05, "the screw and its own washer or nut")
        c = self.CS.get(frozenset((a, b)))
        if c is not None:
            if getattr(c, "Kind", "contact") == "engage" and not any(k in c.States for k in keys):
                return ("engage", c)
            return ("contact", c)
        if a in self.W.Pays or b in self.W.Pays:
            return ("pay",)
        return ("none",)

    def Judge(self, cid, a, b, vol, dist, err, rule, where, ma, mb):
        """Apply a pair's rule to one measurement; returns a signed gap for the sweep (negative: fails)."""
        if err:
            self.R.Fail(cid, "%s: %s - %s: geometry error, nothing proved (%s)" % (where, a, b, err))
            return -1.0
        kind = rule[0]
        if kind == "joint":
            if vol > rule[1] + 1e-9:
                self.R.Fail(cid, "%s: %s - %s overlap %.3f mm3 over its joint allowance %.3f (%s)" % (
                    where, a, b, vol, rule[1], rule[2]))
                return -1.0
            return 1e9
        if kind == "contact":
            c = rule[1]
            k = frozenset((a, b))
            self.ContactMax[k] = max(self.ContactMax[k], vol)
            if vol > Eps or (dist is not None and dist < 0.01):
                self.ContactTouch.add(k)
            if dist is not None and dist < self.ContactGap.get(k, (1e9, ""))[0]:
                self.ContactGap[k] = (dist, where)
            if vol > c.Max + 1e-9:
                self.R.Fail(cid, "%s: listed contact %s - %s at %.3f mm3, over its %.3f (%s)" % (
                    where, a, b, vol, c.Max, c.Reason))
                return -1.0
            return 1e9
        if kind == "engage":
            c = rule[1]
            k = tuple(sorted((a, b)))
            if vol > Eps:
                self.R.Fail(cid, "%s: %s strikes %s outside its engaged states: %.3f mm3 (%s)" % (where, a, b, vol, c.Reason))
                self.EngRows[k] = min(self.EngRows.get(k, (1e9, 1e9, "")), (-vol, -vol, where))
                return -vol
            nom = dist if dist is not None else 1e9
            tol = self.PairTol(a, b, ma, mb)[0]
            worst = nom - tol
            if nom < self.EngRows.get(k, (1e9,))[0]:
                self.EngRows[k] = (nom, worst, where)
            if worst <= c.Approach + 1e-9:
                self.R.Fail(cid, "%s: approach gap %s - %s %.3f nominal, %.3f worst case (tolerances %.2f), at or under "
                                 "its allowance %.2f (%s)" % (where, a, b, nom, worst, tol, c.Approach, c.Reason))
            return nom
        if kind == "pay":
            if vol > Eps:
                self.R.Fail(cid, "%s: payload overlap %s - %s %.3f mm3" % (where, a, b, vol))
                self.PayRow(a, b, -vol, where, ma, mb)
                return -vol
            nom = dist if dist is not None else 1e9
            worst = nom - self.PairTol(a, b, ma, mb)[0]
            self.PayRow(a, b, nom, where, ma, mb)
            if nom < PayRule - 1e-9:
                self.R.Fail(cid, "%s: payload gap %s - %s %.4f, under %.1f nominal" % (where, a, b, nom, PayRule))
            elif worst < PayWorstMin - 1e-9:
                self.R.Fail(cid, "%s: payload gap %s - %s %.3f nominal, %.3f worst case, under %.1f" % (
                    where, a, b, nom, worst, PayWorstMin))
            return nom
        if vol > Eps:
            self.R.Fail(cid, "%s: %s x %s overlap %.3f mm3 (no listed contact)" % (where, a, b, vol))
            return -vol
        return dist if dist is not None else 1e9

    def PairTol(self, a, b, ma, mb):
        ta, ca = self.W.ItemTol(a)
        tb, cb = self.W.ItemTol(b)
        tm = self.W.MoverTol(ma, mb)
        return ta + tb + tm, ca + cb + [("movers %s / %s" % (ma, mb), tm, "pos_tol")]

    def PayRow(self, a, b, nom, where, ma, mb):
        k = tuple(sorted((a, b)))
        if nom >= PayReport and k not in self.PayRows:
            return
        if k not in self.PayRows or nom < self.PayRows[k][0]:
            t, chain = self.PairTol(a, b, ma, mb)
            self.PayRows[k] = (nom, nom - t if nom > 0 else nom, where, chain)

    # ------------------------------------------------------------------ one state
    def StateItems(self, St):
        J = St.Joints
        out = []
        for iid, it in self.W.Items.items():
            out.append((iid, self.W.ItemWorld(it, J), it.Mover))
        for pid, car, loc in self.W.PayItems(St):
            pit = Item(pid, "payload", self.W.Pays[pid].Solid, car, pay=True)
            out.append((pid, self.W.ItemWorld(pit, J, loc), car))
        return out

    def CheckState(self, St):
        It = self.StateItems(St)
        n = 0
        for i in range(len(It)):
            a, A, ma = It[i]
            for j in range(i + 1, len(It)):
                b, B, mb = It[j]
                rule = self.PairRule(a, b, (St.Key,))
                if rule[0] == "skip":
                    continue
                pay = rule[0] in ("pay", "engage")
                if BBGap(A.BoundBox, B.BoundBox) >= (PayReport if pay or rule[0] == "contact" else 1e-9):
                    continue
                n += 1
                vol, d, err = self.Measure(a, A, b, B, pay or rule[0] == "contact")
                self.Judge("state:%s:%s|%s" % (St.Key, a, b), a, b, vol, d, err, rule, "state " + St.Key, ma, mb)
        self.R.Out("states", "  [%s] %s: %d items, %d pairs measured" % (St.Key, St.Title, len(It), n))

    # ------------------------------------------------------------------ sweeps
    def Interp(self, J0, J1, t):
        keys = set(J0) | set(J1)
        return {k: float(J0.get(k, 0.0)) + (float(J1.get(k, 0.0)) - float(J0.get(k, 0.0))) * t for k in keys}

    def Travel(self, it, J0, J1, payloc=None):
        """Largest point travel of an item between two joint sets (corners of its local box; arc factor if a revolute
        joint in its chain moves)."""
        p0 = self.W.MoverPl(it.Mover, J0)
        p1 = self.W.MoverPl(it.Mover, J1)
        if payloc is not None:
            p0, p1 = p0.multiply(payloc), p1.multiply(payloc)
        cs = Corners(it.LBB)
        d = max((p1.multVec(c) - p0.multVec(c)).Length for c in cs)
        rev = any(self.W.Movers[m].Joint[0] == "revolute" and abs(J0.get(m, 0.0) - J1.get(m, 0.0)) > 1e-9
                  for m in self.W.Chain(it.Mover))
        return d * (ArcFactor if rev else 1.0)

    def CheckSequence(self, name, keys):
        for k in keys:
            if k not in self.W.States:
                self.R.Fail("seq:%s" % name, "sequence %s names state '%s', which is not defined" % (name, k))
                return
        for s0, s1 in zip(keys, keys[1:]):
            self.CheckSegment(name, self.W.States[s0], self.W.States[s1])

    def CheckSegment(self, seq, S0, S1):
        J0, J1 = S0.Joints, S1.Joints
        # payloads ride the carrier of the later state; at the earlier state they must already sit where it puts them
        pays = []
        for pid, car, loc in self.W.PayItems(S1):
            pit = Item(pid, "payload", self.W.Pays[pid].Solid, car, pay=True)
            if pid in S0.Pays:
                c0, l0 = S0.Pays[pid]
                w0 = self.W.MoverPl(c0, J0).multiply(l0)
                w1 = self.W.MoverPl(car, J0).multiply(loc)
                jump = max((w1.multVec(c) - w0.multVec(c)).Length for c in Corners(pit.LBB))
                if jump > 0.01:
                    self.R.Fail("sweep:%s:%s>%s:%s" % (seq, S0.Key, S1.Key, pid),
                                "sweep %s %s -> %s: payload %s jumps %.3f at its hand-off (the later state's carrier "
                                "does not hold it where the earlier state has it)" % (seq, S0.Key, S1.Key, pid, jump))
            pays.append((pit, loc))
        movers = [m for m in self.W.Movers if abs(float(J0.get(m, 0.0)) - float(J1.get(m, 0.0))) > 1e-9]
        if not movers:
            self.R.Out("sweeps", "  %s %s -> %s: nothing moves" % (seq, S0.Key, S1.Key))
            return
        # pre-split so no revolute joint turns more than RevStepDeg per piece
        nrev = 1
        for m in movers:
            if self.W.Movers[m].Joint[0] == "revolute":
                nrev = max(nrev, int(math.ceil(abs(float(J1.get(m, 0)) - float(J0.get(m, 0))) / RevStepDeg)))
        cuts = [i / float(nrev) for i in range(nrev + 1)]
        items = [(it, None) for it in self.W.Items.values()] + pays
        moving = set()
        for it, loc in items:
            if self.Travel(it, J0, J1, loc) > 1e-9:
                moving.add(it.Id)
        evals, worst = 0, None
        npairs = 0
        for i in range(len(items)):
            A, la = items[i]
            for j in range(i + 1, len(items)):
                B, lb = items[j]
                if A.Id not in moving and B.Id not in moving:
                    continue
                if A.Mover == B.Mover and (la is None) == (lb is None) and la is None:
                    continue                                       # one rigid body: no relative motion
                rule = self.PairRule(A.Id, B.Id, (S0.Key, S1.Key))
                if rule[0] in ("skip", "joint"):
                    continue
                pay = rule[0] == "pay"
                T = PayRule if pay else 0.0
                if rule[0] == "engage":                            # the nominal gap that leaves the worst case over it
                    T = rule[1].Approach + self.PairTol(A.Id, B.Id, A.Mover, B.Mover)[0]
                tr = self.Travel(A, J0, J1, la) + self.Travel(B, J0, J1, lb)
                bb0a = self.W.ItemWorld(A, J0, la).BoundBox
                bb1a = self.W.ItemWorld(A, J1, la).BoundBox
                bb0b = self.W.ItemWorld(B, J0, lb).BoundBox
                bb1b = self.W.ItemWorld(B, J1, lb).BoundBox
                if BBGap(BBGrow(BBUnion(bb0a, bb1a), tr), BBGrow(BBUnion(bb0b, bb1b), tr)) > T + 1e-6:
                    continue
                npairs += 1
                for c0, c1 in zip(cuts, cuts[1:]):
                    e, w = self.ProvePair(seq, S0, S1, A, la, B, lb, rule, T, c0, c1, J0, J1)
                    evals += e
                    if w is not None and (worst is None or w[0] < worst[0]):
                        worst = w
        self.R.Out("sweeps", "  %s %s -> %s: movers %s; %d moving items, %d pairs near, %d samples%s" % (
            seq, S0.Key, S1.Key, ", ".join(movers), len(moving), npairs, evals,
            ("; least payload bound %.3f (%s - %s)" % worst) if worst else ""))
        self.Log("sweep %s %s -> %s: %d pairs, %d samples" % (seq, S0.Key, S1.Key, npairs, evals))

    def ProvePair(self, seq, S0, S1, A, la, B, lb, rule, T, t0, t1, J0, J1):
        """Adaptive sampling of one pair over [t0, t1]: split until the lower bound (least sampled gap less half the
        travel) clears T less SweepSlack, or a sample fails, or the travel is under MinTravel."""
        cidp = "sweep:%s:%s>%s:%s|%s" % (seq, S0.Key, S1.Key, A.Id, B.Id)
        where = "sweep %s %s -> %s" % (seq, S0.Key, S1.Key)
        evals = [0]
        memo = {}
        contact = rule[0] == "contact"
        pay = rule[0] == "pay"

        def G(t):
            if t in memo:
                return memo[t]
            J = self.Interp(J0, J1, t)
            Aw, Bw = self.W.ItemWorld(A, J, la), self.W.ItemWorld(B, J, lb)
            bbg = BBGap(Aw.BoundBox, Bw.BoundBox)
            if bbg > T + 1e-6 and not contact:
                memo[t] = bbg
                return bbg
            evals[0] += 1
            vol, d, err = self.Measure(A.Id, Aw, B.Id, Bw, need_dist=not contact)
            gap = self.Judge(cidp + "@%.4f" % t, A.Id, B.Id, vol, d, err, rule, where + " at t %.4f" % t, A.Mover, B.Mover)
            memo[t] = gap
            return gap

        if not contact and self.PureTrans(A, la, J0, J1, t0, t1) and self.PureTrans(B, lb, J0, J1, t0, t1):
            return self.SweptPair(cidp, where, A, la, B, lb, rule, J0, J1, t0, t1)
        if contact:                                     # listed contacts: volume sampled at a fixed point travel
            tr = self.Travel(A, self.Interp(J0, J1, t0), self.Interp(J0, J1, t1), la) + \
                self.Travel(B, self.Interp(J0, J1, t0), self.Interp(J0, J1, t1), lb)
            n = max(1, int(math.ceil(tr / ContactStep)))
            for k in range(n + 1):
                if G(t0 + (t1 - t0) * k / float(n)) < 0:
                    break                                   # one FAIL per pair and piece; Judge has filed it
            return evals[0], None
        stack = [(t0, t1)]
        least = None
        while stack:
            a, b = stack.pop()
            ga, gb = G(a), G(b)
            if ga < 0 or gb < 0:
                return evals[0], None                     # a sample failed; Judge has filed it
            tr = self.Travel(A, self.Interp(J0, J1, a), self.Interp(J0, J1, b), la) + \
                self.Travel(B, self.Interp(J0, J1, a), self.Interp(J0, J1, b), lb)
            lbnd = min(ga, gb) - tr / 2.0
            if lbnd >= T - 1e-9:
                continue
            if tr <= MinTravel:
                if lbnd < T - SweepSlack - 1e-9:
                    self.R.Fail(cidp, "%s: %s - %s gap bound %.3f between samples %.4f..%.4f (rule %.1f less the "
                                      "stated slack %.3f)" % (where, A.Id, B.Id, lbnd, a, b, T, SweepSlack))
                    return evals[0], None
                if pay:
                    least = lbnd if least is None else min(least, lbnd)
                continue
            if evals[0] >= MaxEvalsPerPair:
                self.R.Fail(cidp, "%s: %s - %s UNPROVEN after %d samples: gap bound %.3f in %.4f..%.4f" % (
                    where, A.Id, B.Id, evals[0], lbnd, a, b))
                return evals[0], None
            m = 0.5 * (a + b)
            stack.append((a, m))
            stack.append((m, b))
        if pay:
            gmin = min(v for v in memo.values())
            lb_ = least if least is not None else gmin
            return evals[0], (min(lb_, gmin), A.Id, B.Id)
        return evals[0], None

    def PureTrans(self, it, loc, J0, J1, t0, t1):
        if any(self.W.Movers[m].Joint[0] == "revolute" and abs(float(J0.get(m, 0.0)) - float(J1.get(m, 0.0))) > 1e-9
               for m in self.W.Chain(it.Mover)):
            return False
        return True

    def SweptPair(self, cidp, where, A, la, B, lb, rule, J0, J1, t0, t1):
        """Pure relative translation: B against A swept along the relative travel (SweptSolids), so the least gap over
        the interval is one distance with no sampling slack. Exact, unless the nearest swept face is a free-form one that
        turns over along the travel: that gap is given less SweepChord. If A has such faces and B has none, B is swept."""
        Ja, Jb = self.Interp(J0, J1, t0), self.Interp(J0, J1, t1)
        pa0 = self.W.MoverPl(A.Mover, Ja).multiply(la) if la is not None else self.W.MoverPl(A.Mover, Ja)
        pa1 = self.W.MoverPl(A.Mover, Jb).multiply(la) if la is not None else self.W.MoverPl(A.Mover, Jb)
        pb0 = self.W.MoverPl(B.Mover, Ja).multiply(lb) if lb is not None else self.W.MoverPl(B.Mover, Ja)
        pb1 = self.W.MoverPl(B.Mover, Jb).multiply(lb) if lb is not None else self.W.MoverPl(B.Mover, Jb)
        rel = (pa1.Base - pa0.Base) - (pb1.Base - pb0.Base)
        A0, B0 = self.W.ItemWorld(A, Ja, la), self.W.ItemWorld(B, Ja, lb)
        w = where + " (swept, exact)"
        if rel.Length < 1e-9:
            vol, d, err = self.Measure(A.Id, A0, B.Id, B0, True)
            g_ = self.Judge(cidp, A.Id, B.Id, vol, d, err, rule, w, A.Mover, B.Mover)
            return 1, ((g_, A.Id, B.Id) if rule[0] == "pay" else None)

        def Swp(it, pl, shape, r):
            key = (it.Id, tuple(round(x, 5) for x in PlOut(pl)), round(r.x, 5), round(r.y, 5), round(r.z, 5))
            if key not in self.Swept:
                if len(self.Swept) > 200:
                    self.Swept.clear()
                self.Swept[key] = SweptSolids(shape, r)
            return self.Swept[key]

        err, vol, d = None, 0.0, None
        try:
            sw, other = Swp(A, pa0, A0, rel), B0
            if sw.Free:
                sb = Swp(B, pb0, B0, rel * -1.0)
                if not sb.Free:
                    sw, other = sb, A0
            lim = PayRule if rule[0] == "pay" else \
                rule[1].Approach + self.PairTol(A.Id, B.Id, A.Mover, B.Mover)[0] if rule[0] == "engage" else -1.0
            d, vol = SweptGap(sw, other, lim + 0.1)
        except Exception as e:
            err = "swept volume: " + str(e)[:60]
        if rule[0] != "pay" and d is not None and d < 1e-6 and vol <= Eps:
            vol = 0.0                                       # touching only
        g_ = self.Judge(cidp, A.Id, B.Id, vol, d, err, rule, w, A.Mover, B.Mover)
        return 1, ((g_, A.Id, B.Id) if rule[0] == "pay" and g_ is not None else None)

    # ------------------------------------------------------------------ holes
    def CheckHoles(self):
        used = set()
        for f in self.W.Fasts.values():
            for pk, hk in f.Stack:
                used.add(hk)
            if len(f.End) >= 3 and f.End[0] in ("tap", "thread", "insert", "pem", "tnut"):
                used.add(f.End[2])
        for hid, h in self.W.Holes.items():
            cid = "hole:" + hid
            if h.Part not in self.W.Parts:
                self.R.Fail(cid, "hole %s: part '%s' not defined" % (hid, h.Part))
                continue
            p = self.W.Parts[h.Part]
            sol = p.Solid
            r = h.Dia / 2.0
            bad = []
            # diameter against its op and size
            if h.Op == "clear":
                lo, hi = ClearRange[h.Size]
                if not lo - 1e-6 <= h.Dia <= hi + 1e-6:
                    bad.append("clear %.2f outside ISO 273 %.1f..%.1f for %s" % (h.Dia, lo, hi, h.Size))
            elif h.Op in ("tap", "thread"):
                if abs(h.Dia - FastData[h.Size]["Tap"]) > TapTol:
                    bad.append("tap hole %.2f, %s tap drill %.2f +- %.2f" % (h.Dia, h.Size, FastData[h.Size]["Tap"], TapTol))
            elif h.Op == "pem":
                pd = PemData.get(h.Pem[0] if h.Pem else "")
                if pd is None:
                    bad.append("pem hole without a known nut (give pem=(pn, thread_len), pn in %s)" % sorted(PemData))
                elif abs(h.Dia - pd["hole"]) > 0.08:
                    bad.append("pem hole %.2f, %s needs %.2f (%s)" % (h.Dia, h.Pem[0], pd["hole"], pd["src"]))
            elif h.Op == "insert":
                idt = InsertData.get(h.Insert[0] if h.Insert else "")
                if idt is None:
                    bad.append("insert hole without a known insert (insert=(pn, length), pn in %s)" % sorted(InsertData))
                elif abs(h.Dia - idt[2]) > 0.1:
                    bad.append("insert hole %.2f, %s needs %.2f (%s)" % (h.Dia, h.Insert[0], idt[2], idt[3]))
            # the bore is empty and lies in material, walled
            sp = AxisSpan(sol, h.P, h.Axis, r + 0.02, r + 0.3, -1.0, 600.0)
            if sp is None:
                bad.append("no material round the hole: it is not in its part where the table says")
            else:
                s1 = sp[1] if h.Depth is None else min(sp[1], float(h.Depth))
                v, err = SafeCommonVol(Cyl(max(r - 0.03, 0.05), h.P, h.Axis, max(sp[0], 0.0) + 0.02, s1 - 0.02), sol)
                if err or v is None:
                    bad.append("bore probe failed (%s)" % err)
                elif v > Eps and h.Op != "slot":
                    bad.append("the bore is not cut: %.2f mm3 of material inside %.2f dia over %.2f..%.2f" % (
                        v, h.Dia, sp[0], s1))
                if h.Op not in ("slot",):
                    w = HoleWallPrint if p.Proc == "print" else HoleWallMetal
                    w0 = sp[0]                                   # the ring starts under a counterbore or countersink
                    if h.Op == "cbore" and h.Cbore:
                        w0 = max(w0, float(h.Cbore[1]))
                    elif h.Op == "csk":
                        w0 = max(w0, (FastData[h.Size]["Fhcs"] - h.Dia) / 2.0 + 0.1)
                    full = math.pi * ((r + w) ** 2 - (r + 0.01) ** 2) * max(s1 - w0 - 0.04, 0.0)
                    if full > 1e-6:
                        vr, err = SafeCommonVol(Tube(r + 0.01, r + w, h.P, h.Axis, w0 + 0.02, s1 - 0.02), sol)
                        if vr is None or vr < RingFull * full:
                            vr = vr or 0.0
                            bad.append("wall under %.1f round the hole (%.0f%% of the ring)" % (w, 100.0 * vr / full))
                if h.Depth is not None and sp[1] < float(h.Depth) - 0.05:
                    bad.append("blind depth %.2f but the material ends at %.2f" % (float(h.Depth), sp[1]))
            if hid not in used and not h.Purpose:
                bad.append("no fastener uses it and it has no purpose")
            for b in bad:
                self.R.Fail(cid, "hole %s (%s %s %.2f in %s): %s" % (hid, h.Op, h.Size, h.Dia, h.Part, b))
            self.R.Out("holes", "  %-4s %-34s %-6s %-3s %.2f in %s" % ("BAD" if bad else "ok", hid, h.Op, h.Size, h.Dia,
                                                                     h.Part))

    # ------------------------------------------------------------------ fasteners: alignment and engagement
    def EngageNeed(self, size, mat):
        d = float(size[1:])
        return (1.0 if mat in SteelMats else 1.5) * d

    def CheckFasteners(self):
        St0 = list(self.W.States.values())[0] if self.W.States else None
        J = St0.Joints if St0 else {}
        for fid, f in self.W.Fasts.items():
            cid = "fast:" + fid
            bad, notes = [], []
            dn = float(f.Size[1:])
            pitch = FastData[f.Size]["Pitch"]
            li = LeadIn.get(f.Size, pitch)
            fpl = self.W.MoverPl(f.Mover, J)
            P0w, Dw = fpl.multVec(f.P0), fpl.Rotation.multVec(f.D)
            entries = [(pk, hk, "stack") for pk, hk in f.Stack]
            if len(f.End) >= 3 and f.End[0] in ("tap", "thread", "insert", "pem", "tnut"):
                entries.append((f.End[1], f.End[2], f.End[0]))
            for pk, hk, role in entries:
                if pk not in self.W.Parts:
                    bad.append("%s part '%s' not defined" % (role, pk))
                    continue
                p = self.W.Parts[pk]
                if p.Mover != f.Mover:
                    bad.append("joins %s on mover %s, the screw is on %s" % (pk, p.Mover, f.Mover))
                h = self.W.Holes.get(hk)
                if h is None or h.Part != pk:
                    bad.append("%s hole '%s' is not a hole of %s" % (role, hk, pk))
                    continue
                if h.Size != f.Size and h.Op not in ("slot",):
                    bad.append("hole %s is %s, the screw %s" % (hk, h.Size, f.Size))
                ppl = self.W.MoverPl(p.Mover, J)
                Hp, Ha = ppl.multVec(h.P), ppl.Rotation.multVec(h.Axis)
                ang = math.degrees(Ha.getAngle(Dw)) if Ha.Length > 0 else 180.0
                off = ((Hp - P0w) - Dw * (Hp - P0w).dot(Dw)).Length
                if ang > 0.5 or (off > 0.05 and h.Op != "slot"):
                    bad.append("off its hole %s: %.3f off the axis, %.2f deg" % (hk, off, ang))
                sEntry = (Hp - P0w).dot(Dw)
                # allowance for the pair (screw, part): the thread annulus in a tapped member, else numerical
                if h.Op in ("tap", "thread"):
                    sp = AxisSpan(self.W.ItemWorld(self.W.Items[pk], J), P0w, Dw, h.Dia / 2 + 0.01, h.Dia / 2 + 0.3)
                    s_end = sp[1] if sp else sEntry
                    if h.Depth is not None:
                        s_end = min(s_end, sEntry + float(h.Depth))
                    inside = max(0.0, min(f.L, s_end) - max(0.0, sEntry))
                    ann = math.pi * ((dn / 2) ** 2 - (h.Dia / 2) ** 2)
                    self.Joint[(fid, pk)] = (ann * inside * 1.05 + 0.05, "%s's own thread annulus over %.2f" % (pk, inside))
                elif h.Op == "csk":
                    self.Joint[(fid, pk)] = (0.3, "flat head in its countersink")
                else:
                    self.Joint[(fid, pk)] = (0.05, "clearance hole: numerical only")
                if role != "stack":
                    self.EndCheck(f, h, p, sEntry, s_end if h.Op in ("tap", "thread") else None, bad, notes)
            if f.End and f.End[0] in ("nut", "nylock"):
                seat = self.W.NutSeat.get(fid)
                if seat is None:
                    bad.append("no far face found for the nut")
                else:
                    wt = NutWasher[f.Size][1] if any(w[0] == "nut" for w in f.Washers) else 0.0
                    m = (NylockData if f.End[0] == "nylock" else NutData)[f.Size][1]
                    need = seat + wt + m + NutProtrude * pitch
                    notes.append("nut seat %.2f, tip %.2f, needs %.2f" % (seat, f.L, need))
                    if f.L < need - 1e-6:
                        bad.append("%.2f long, the nut needs %.2f (washer %.1f, nut %.1f, %d pitches past it: NutScrewL)" % (
                            f.L, need, wt, m, NutProtrude))
                    if f.Load:
                        strip = 800.0 * StressArea[f.Size]          # ISO 898-2 class 8 proof (BE NutProof, ASSUMED)
                        if strip < StripSF * f.Load:
                            bad.append("nut proof %.0f N under %.1f x %.0f N" % (strip, StripSF, f.Load))
            elif not f.End or f.End[0] not in ("tap", "thread", "insert", "pem", "tnut"):
                bad.append("no valid end (CONTRACT 3): %r" % (f.End,))
            # head seated on the first stack part
            if f.Stack and f.Kind not in ("setscrew", "stud") and f.Stack[0][0] in self.W.Parts:
                fd = FastData[f.Size]
                dk = fd["Fhcs"] if f.Kind == "fhcs" else fd[{"shcs": "Shcs", "bhcs": "Bhcs", "lowhead": "Low"}[f.Kind]][0]
                h0 = self.W.Holes.get(f.Stack[0][1])
                rin = (h0.Dia / 2 + 0.05) if h0 else dn / 2 + 0.3
                first = self.W.ItemWorld(self.W.Items[f.Stack[0][0]], J)
                hw = [w[1] for w in f.Washers if w[0] == "head"]
                if hw and f.Kind == "fhcs":
                    bad.append("a flat head takes no head washer")
                elif hw:
                    wd, wt = NutWasher[hw[0]]
                    v, _ = SafeCommonVol(Tube(rin, wd / 2 - 0.3, P0w, Dw, wt, wt + 0.1), first)
                    vin, _ = SafeCommonVol(Tube(rin, wd / 2 - 0.3, P0w, Dw, 0.05, wt - 0.05), first)
                    if v is None or v < 1e-3 or vin is None or vin > Eps:
                        bad.append("head washer not seated on %s: p0 is the head's seat, so the part starts %.1f (the "
                                   "washer) under it" % (f.Stack[0][0], wt))
                elif f.Kind == "fhcs":
                    hc = (dk - dn) / 2
                    v, _ = SafeCommonVol(Part.makeCone(dk / 2 - 0.02, dn / 2, hc - 0.02, P0w, Dw), first)
                    if v is None or v > 0.05:
                        bad.append("flat head not sunk: %s mm3 of %s inside the head's cone" % (
                            "?" if v is None else "%.2f" % v, f.Stack[0][0]))
                    # the cone bears: material just outside it, over its middle half (HoleTool cuts 0.1 clearance)
                    ring = Part.makeCone(dk / 2 - hc / 4 + 0.4, dn / 2 + hc / 4 + 0.4, hc / 2, P0w + Dw * (hc / 4), Dw)
                    ring = ring.cut(Part.makeCone(dk / 2 - hc / 4 + 0.15, dn / 2 + hc / 4 + 0.15, hc / 2,
                                                  P0w + Dw * (hc / 4), Dw))
                    v, _ = SafeCommonVol(ring, first)
                    if v is None or v < 0.5 * ring.Volume:
                        bad.append("flat head not seated: the countersink of %s does not bear on its cone" % f.Stack[0][0])
                    if h0 is not None:
                        ppl = self.W.MoverPl(self.W.Parts[f.Stack[0][0]].Mover, J)
                        proud = (ppl.multVec(h0.P) - P0w).dot(Dw)
                        if proud > 0.05:
                            bad.append("flat head stands %.2f proud of %s" % (proud, f.Stack[0][0]))
                else:
                    v, _ = SafeCommonVol(Tube(rin, dk / 2 - 0.3, P0w, Dw, 0.0, 0.1), first)
                    if v is None or v < 1e-3:
                        bad.append("head not seated on %s" % f.Stack[0][0])
            for b in bad:
                self.R.Fail(cid, "fastener %s (%s %s x %.1f): %s" % (fid, f.Size, f.Kind, f.L, b))
            self.R.Out("fasteners", "  %-4s %-30s %s %s x %-5.1f end %-7s %s%s" % (
                "BAD" if bad else "ok", fid, f.Size, f.Kind, f.L, f.End[0] if f.End else "-",
                " / ".join("%s:%s" % (a, b) for a, b in f.Stack), ("  [" + "; ".join(notes) + "]") if notes else ""))

    def EndCheck(self, f, h, p, sEntry, sEnd, bad, notes):
        """The converse check: the screw reaches full thread in its threaded member."""
        dn = float(f.Size[1:])
        pitch = FastData[f.Size]["Pitch"]
        li = LeadIn.get(f.Size, pitch)
        op = f.End[0]
        tip = f.L
        Le = None
        if op in ("tap", "thread"):
            if h.Op not in ("tap", "thread"):
                bad.append("ends in %s but hole %s is '%s'" % (op, h.Id, h.Op))
                return
            tl = h.ThreadLen
            z1 = sEnd if sEnd is not None else sEntry
            if tl is not None:
                z1 = min(z1, sEntry + float(tl))
            eng = max(0.0, min(tip, z1) - max(0.0, sEntry))
            Le = eng - li
            need = self.EngageNeed(f.Size, p.Mat)
            notes.append("%.2f in the thread of %s, Le %.2f, needs %.2f" % (eng, p.Id, Le, need))
            if Le < need - 1e-6:
                bad.append("Le %.2f in %s's thread (%.2f engaged less %.1f lead-in), needs %.2f (%.1f d, %s)" % (
                    Le, p.Id, eng, li, need, need / dn, p.Mat))
            if h.Depth is not None:
                floor = sEntry + float(h.Depth)
                if tip > floor - 0.5 + 1e-6:
                    bad.append("tip %.2f past the blind hole's floor %.2f less 0.5" % (tip, floor))
        elif op in ("insert", "pem"):
            if h.Op != op:
                bad.append("ends in %s but hole %s is '%s'" % (op, h.Id, h.Op))
                return
            if op == "insert":
                idt = InsertData.get(h.Insert[0] if h.Insert else "")
                tl = float(h.Insert[1]) if h.Insert else 0.0
                if idt and abs(tl - idt[1]) > 1e-6:
                    bad.append("insert length %.2f differs from %s's %.2f" % (tl, h.Insert[0], idt[1]))
                if h.Depth is not None and float(h.Depth) < tl - 1e-6:
                    bad.append("insert hole %.2f deep for a %.2f insert" % (float(h.Depth), tl))
                eng = max(0.0, min(tip, sEntry + tl) - max(0.0, sEntry))
                Le = eng - li
                need = min(self.EngageNeed(f.Size, "brass"), tl - pitch)
                notes.append("insert %.2f, %.2f engaged, Le %.2f, needs %.2f" % (tl, eng, Le, need))
                if Le < need - 1e-6:
                    bad.append("Le %.2f in the insert (%.2f engaged less %.1f lead-in), needs %.2f" % (Le, eng, li, need))
                if h.Depth is not None and tip > sEntry + float(h.Depth) - 0.5 + 1e-6:
                    bad.append("tip %.2f past the insert hole's floor less 0.5" % tip)
            else:
                pd = PemData.get(h.Pem[0] if h.Pem else "")
                tl = float(h.Pem[1]) if h.Pem else 0.0
                t = Gauge.get(p.Stock)
                if pd and t is not None and t < pd["min_sheet"] - 1e-6:
                    bad.append("%s needs %.2f sheet, %s is %s" % (h.Pem[0], pd["min_sheet"], p.Id, p.Stock))
                far = sEntry + tl
                blocked = "protrude blocked" in (f.Note or "")
                need = far + (1 if blocked else NutProtrude) * pitch
                eng = max(0.0, min(tip, far) - max(0.0, sEntry))
                Le = eng
                notes.append("PEM thread %.2f..%.2f, tip %.2f, needs %.2f" % (sEntry, far, tip, need))
                if tip < need - 1e-6:
                    bad.append("tip %.2f %s the PEM's far face %.2f: needs %.2f (%d pitch%s past it)%s" % (
                        tip, "short of" if tip < far else "past", far, need, 1 if blocked else NutProtrude,
                        "" if blocked else "es", "; it never enters the nut" if tip <= sEntry + 1e-6 else ""))
        elif op == "tnut":
            # ("tnut", part, slot hole, nut pn): the nut from TNuts, the slot from Shared (CONTRACT 10)
            nut = f.End[3] if len(f.End) >= 4 else ""
            if len(f.End) > 4:
                vals = [float(x) for x in f.End[3:6]]
                self.R.Conflicts.append("%s: T-nut joint gives its own slot numbers (lip %.2f, nut %.2f, depth %.2f); "
                                        "the shared values are lip %.1f and depth %.1f (CONTRACT 10), with a named "
                                        "hammer nut" % (f.Id, vals[0], vals[1], vals[2], Shared["Slot2020Lip"][0],
                                                        Shared["Slot2020Depth"][0]))
                nut = ""
            if str(nut) in LooseTNuts or any(k in str(nut).lower() for k in ("roll", "ball")):
                bad.append("T-nut %s is a %s: loose in this rail; M5 hammer-head only (CONTRACT 10)" % (
                    nut, LooseTNuts.get(str(nut), "roll-in or ball-spring nut")))
                return
            tn = TNuts.get(str(nut))
            if tn is None:
                bad.append("T-nut '%s' is not a known hammer-head nut (%s)" % (nut, ", ".join(sorted(TNuts))))
                return
            if tn["size"] != f.Size:
                bad.append("T-nut %s is %s, the screw %s" % (nut, tn["size"], f.Size))
            if abs(h.Dia - Shared["Slot2020Opening"][0]) > 1e-6:
                self.R.Conflicts.append("%s: slot hole %s is %.2f wide; the shared slot opening is %.1f" % (
                    f.Id, h.Id, h.Dia, Shared["Slot2020Opening"][0]))
            self.R.Owed.append(("fast:" + f.Id, "measure", tn["owed"]))
            sd = Shared["Slot2020Depth"][0]
            z0, z1 = sEntry + tn["start"], sEntry + tn["start"] + tn["thread"]
            eng = max(0.0, min(tip, z1) - max(0.0, z0))
            Le = eng - li
            floor = sEntry + sd - TNutCoreGap
            notes.append("hammer nut %s thread %.2f..%.2f, tip %.2f, core at %.2f" % (nut, z0, z1, tip, sEntry + sd))
            if tip < z1 - 1e-6:
                bad.append("tip %.2f short of the end of %s's thread %.2f: not full thread" % (tip, nut, z1))
            if tip > floor + 1e-6:
                bad.append("tip %.2f past the profile core %.2f less %.1f: the screw bottoms" % (tip, sEntry + sd, TNutCoreGap))
        if f.Load and Le is not None:
            y = Yield.get(p.Mat)
            if y is None:
                bad.append("no yield for %s: strip not checked" % p.Mat)
            else:
                strip = math.pi * dn * max(Le, 0.0) / 2.0 * 0.58 * y
                notes.append("strip %.0f N vs %.1f x %.0f" % (strip, StripSF, f.Load))
                if strip < StripSF * f.Load:
                    bad.append("strip %.0f N under %.1f x %.0f N" % (strip, StripSF, f.Load))

    # ------------------------------------------------------------------ process and DFM
    def CheckProcess(self):
        for k, p in self.W.Parts.items():
            cid = "dfm:" + k
            bad, msg = [], ""
            if p.Proc == "ref":
                continue
            if p.Mat not in Rho:
                bad.append("material '%s' not in the density table" % p.Mat)
            bb = p.Solid.BoundBox
            dims = sorted((bb.XLength, bb.YLength, bb.ZLength))
            if p.Proc in ("laser", "bend"):
                t = Gauge.get(p.Stock)
                if t is None:
                    bad.append("stock '%s' is not a SendCutSend gauge here (%s)" % (p.Stock, ", ".join(Gauge)))
                else:
                    flat = abs(dims[0] - t) < 0.05
                    msg = "gauge %.3f, %s, %.0f x %.0f x %.0f" % (t, "flat" if flat else "bent", dims[2], dims[1], dims[0])
                    if p.Proc == "laser" and not flat:
                        bad.append("thicker than its gauge but filed as flat laser")
                    if p.Proc == "bend" and (flat or not p.Flanges):
                        bad.append("bent part with no flanges given")
                    if dims[2] > 30 * 25.4 + 1:
                        bad.append("over 30 in")
                    if dims[1] < 0.375 * 25.4 or dims[2] < 1.5 * 25.4:
                        bad.append("under SendCutSend's minimum part .375 x 1.5 in")
                    for nm, L in p.Flanges:
                        mf = MinFlangeIn.get(p.Stock, 1.0) * 25.4
                        if L < mf - 1e-6:
                            bad.append("flange %s %.2f under SendCutSend's %.2f (%s)" % (nm, L, mf, p.Stock))
                    for hid, h in self.W.Holes.items():
                        if h.Part != k:
                            continue
                        if h.Dia < t - 1e-6:
                            bad.append("hole %s %.2f under the sheet thickness" % (hid, h.Dia))
                        ring = Tube(h.Dia / 2 + 0.01, 2 * t + h.Dia / 2, h.P, h.Axis, -0.5, t + 0.5)
                        vr, _ = SafeCommonVol(ring, p.Solid)
                        full = math.pi * ((2 * t + h.Dia / 2) ** 2 - (h.Dia / 2 + 0.01) ** 2) * t
                        if h.Op != "slot" and (vr is None or vr < RingFull * full):
                            bad.append("hole %s under 2 t of sheet to an edge or another cut (%.1f%% of the ring)" % (
                                hid, 100 * (vr or 0.0) / full))
                        if h.Op == "tap":
                            if h.Size not in TapSizes.get(p.Stock, ()):
                                bad.append("hole %s: %s tap not offered in %s" % (hid, h.Size, p.Stock))
                            sp = AxisSpan(p.Solid, h.P, h.Axis, h.Dia / 2 + 0.02, h.Dia / 2 + 0.3)
                            if sp and sp[1] - sp[0] > t + 0.2:
                                bad.append("hole %s: tap runs %.1f through the part: an edge, not a face" % (hid, sp[1] - sp[0]))
                        if h.Op == "pem" and h.Pem and h.Pem[0] in PemData:
                            e = PemData[h.Pem[0]]["edge"]
                            ve, _ = SafeCommonVol(Cyl(e, h.P, h.Axis, -0.5, t + 0.5), p.Solid)
                            if ve is None or ve < RingFull * (math.pi * e * e * t - math.pi * (h.Dia / 2) ** 2 * t):
                                bad.append("hole %s: %s under %.2f from an edge" % (hid, h.Pem[0], e))
                        for a, b in p.BendLines:
                            dmin = Part.LineSegment(a, b).toShape().distToShape(
                                Part.LineSegment(h.P - h.Axis, h.P + h.Axis * (t + 1)).toShape())[0] - h.Dia / 2.0
                            if dmin < BendKeep.get(p.Stock, 6.0) - 0.05:
                                bad.append("hole %s: its edge is %.1f from a bend's centre line (min %.1f)" % (hid, dmin, BendKeep.get(p.Stock, 6.0)))
            elif p.Proc == "print":
                msg = "%.0f x %.0f x %.0f" % (dims[2], dims[1], dims[0])
                if dims[1] > P1SBed or dims[0] > P1SBed:
                    bad.append("over the P1S 256 bed in every orientation")
                elif dims[2] > P1SBed:
                    bad.append("over the P1S 256 bed (lay it down if its longest side can)")
            elif p.Proc in ("bought", "cut", "machined"):
                msg = "%s %s" % (p.Vendor, p.Pn)
                if not p.Pn:
                    bad.append("no part number and no NO_PN flag")
                elif p.Pn == "NO_PN" and not p.Note:
                    bad.append("NO_PN without a reason in its note")
            for b in bad:
                self.R.Fail(cid, "%s (%s): %s" % (k, p.Proc, b))
            self.R.Out("process", "  %-4s %-8s %-30s %s" % ("BAD" if bad else "ok", p.Proc, k, msg))

    # ------------------------------------------------------------------ drives, margins
    def Mass(self, pid):
        p = self.W.Parts[pid]
        return p.Solid.Volume * Rho.get(p.Mat, 0.0)

    def HomeEdges(self, mid, dr, bad):
        """A mover that homes in mid travel on switch edges: home_edges=[(switch, flag, joint value), ...]. 0.5 to one side
        of each edge the flag must press the switch, 0.5 to the other side it must not; its ends keep the StopGapEnd rule."""
        states = list(self.W.States.values())
        for sw, flag, at in dr["home_edges"]:
            if sw not in self.W.Parts or flag not in self.W.Parts:
                bad.append("home edge at %.2f names part '%s' or '%s', which is not defined" % (float(at), sw, flag))
                continue
            on = []
            for v in (float(at) - 0.5, float(at) + 0.5):
                J = dict(states[0].Joints)
                J[mid] = v
                on.append(self.W.ItemWorld(self.W.Items[flag], J).distToShape(self.W.ItemWorld(self.W.Items[sw], J))[0] <= HomeTouch)
            self.R.Out("drives", "  %s home edge at %.2f: flag %s on switch %s %s 0.5 below, %s 0.5 above" % (
                mid, float(at), flag, sw, "pressed" if on[0] else "free", "pressed" if on[1] else "free"))
            if on[0] == on[1]:
                bad.append("no switch edge at %.2f: the flag %s is %s the switch %s on both sides of it" % (
                    float(at), flag, "on" if on[0] else "off", sw))
        vs = [(float(s.Joints.get(mid, 0.0)), s) for s in states]
        lo, hi = dr["ends"][0], dr["ends"][1]
        for x in (lo, hi):
            if x not in self.W.Parts:
                bad.append("drive names end stop '%s', which is not defined" % x)
                return
        kids = [k for k, p in self.W.Parts.items() if mid in self.W.Chain(p.Mover)]
        for v, s in (min(vs, key=lambda t: t[0]), max(vs, key=lambda t: t[0])):
            for st in (lo, hi):
                gg = min([self.W.ItemWorld(self.W.Items[k], s.Joints).distToShape(self.W.ItemWorld(self.W.Items[st], s.Joints))[0]
                          for k in kids] or [1e9])
                if gg < StopGapEnd - 1e-9:
                    bad.append("at %s (joint %.2f, an end of its travel) it is %.3f from end stop %s (min %.1f)" % (
                        s.Key, v, gg, st, StopGapEnd))

    def CheckDrives(self):
        states = list(self.W.States.values())
        for mid, m in self.W.Movers.items():
            dr = m.Drive
            if not dr:
                continue
            cid = "drive:" + mid
            bad = []
            for k in ("motor", "kind", "home", "ends"):
                if k == "home" and dr.get("home_edges"):
                    continue                                 # a home in mid travel: switch edges, no stop
                if k not in dr or not dr[k]:
                    bad.append("drive has no '%s'%s" % (k, ": it cannot home" if k == "home" else
                                                        (": nothing stops it at its ends" if k == "ends" else "")))
            if m.Joint[0] == "fixed":
                bad.append("a driven mover with a fixed joint")
            vals = [(float(s.Joints.get(mid, 0.0)), s) for s in states]
            if not bad and dr.get("home_edges"):
                self.HomeEdges(mid, dr, bad)
            elif not bad:
                sw, stop, flag, hs = dr["home"]
                lo, hi = dr["ends"][0], dr["ends"][1]
                for x in (sw, stop, flag, lo, hi):
                    if x not in self.W.Parts:
                        bad.append("drive names part '%s', which is not defined" % x)
                if hs not in self.W.States:
                    bad.append("home state '%s' not defined" % hs)
            if not bad and not dr.get("home_edges"):
                Sh = self.W.States[hs]
                hv = float(Sh.Joints.get(mid, 0.0))
                fw = self.W.ItemWorld(self.W.Items[flag], Sh.Joints)
                gs = fw.distToShape(self.W.ItemWorld(self.W.Items[stop], Sh.Joints))[0]
                if gs > HomeTouch:
                    bad.append("at home (%s) the flag %s is %.3f off its home stop %s (max %.2f)" % (hs, flag, gs, stop, HomeTouch))
                Ws = self.W.ItemWorld(self.W.Items[sw], Sh.Joints)
                swv, gw = fw.common(Ws).Volume, fw.distToShape(Ws)[0]
                if gw > HomeTouch:
                    bad.append("at home (%s) the flag %s is %.3f off its switch %s: it never presses it" % (hs, flag, gw, sw))
                self.R.Out("drives", "  %s home %s: flag %s to stop %.3f, on switch %s %.3f mm3 (list it as a contact)" % (
                    mid, hs, flag, gs, sw, swv))
                vmin, vmax = min(v for v, s in vals), max(v for v, s in vals)
                for v, s in vals:
                    if s.Key == hs or abs(v - hv) < 1e-9:
                        continue
                    if abs(v - vmin) < 1e-9 or abs(v - vmax) < 1e-9:
                        fw2 = self.W.ItemWorld(self.W.Items[flag], s.Joints)
                        for st in (lo, hi):
                            gg = fw2.distToShape(self.W.ItemWorld(self.W.Items[st], s.Joints))[0]
                            if gg < StopGapEnd - 1e-9:
                                bad.append("at %s (joint %.2f, an extreme) the flag is %.3f from end stop %s (min %.1f)" % (
                                    s.Key, v, gg, st, StopGapEnd))
                if abs(hv - vmin) > 1e-9 and abs(hv - vmax) > 1e-9:
                    bad.append("the home state's joint %.2f is neither the lowest nor the highest of the states" % hv)
            # motor margin, computed here
            if not bad and dr.get("kind") == "leadscrew":
                mass = 0.0
                kids = [x for x in self.W.Movers if mid in self.W.Chain(x)]
                for pid, p in self.W.Parts.items():
                    if p.Mover in kids:
                        mass += self.Mass(pid)
                pm = 0.0
                for s in states:
                    pm = max(pm, sum(self.W.Pays[pid].Solid.Volume * {"mask": 1.25e-3, "cartridge": 2.0e-3}.get(
                        self.W.Pays[pid].Kind, 2e-3) for pid, (c, l) in s.Pays.items() if c in kids and pid in self.W.Pays))
                mass += pm + float(dr.get("extra_mass_g", 0.0))
                ax = m.Joint[1]
                vert = abs(ax.z) > 0.7
                acc = float(dr.get("accel", 200.0))
                F = mass / 1000.0 * ((g if vert else 0.0) + acc / 1000.0) + float(dr.get("friction_N", 0.0))
                rpm = float(dr.get("speed", 5.0)) / float(dr.get("lead", 2.0)) * 60.0
                for mu in (0.15, 0.20):
                    T = ScrewTorque(F, float(dr.get("lead", 2.0)), float(dr.get("dm", 7.0)), mu)
                    mg, Tm = MotorMargin(dr.get("curve", "17HS08-1004S"), float(dr.get("current_A", 0.5)), T_load=T, rpm=rpm)
                    self.R.Out("drives", "  %s: %.0f g, F %.1f N, mu %.2f, needs %.4f N.m at %.0f rpm, has %.4f: margin %.2f" % (
                        mid, mass, F, mu, T, rpm, Tm, mg))
                    if mg < MotorMarginMin:
                        bad.append("motor margin %.2f at mu %.2f, under %.1f" % (mg, mu, MotorMarginMin))
                if vert:
                    ml = SelfLockMu(float(dr.get("lead", 2.0)), float(dr.get("dm", 7.0)))
                    starts = int(dr.get("starts", 1))
                    self.R.Out("drives", "  %s: self-locking needs thread mu over %.3f (%d start)" % (mid, ml, starts))
                    if ml > SelfLockMuMin / 1.5 and not dr.get("brake"):
                        bad.append("not self-locking with margin: needs mu over %.3f, dry brass %.2f / 1.5" % (ml, SelfLockMuMin))
            for b in bad:
                self.R.Fail(cid, "drive %s: %s" % (mid, b))

    def CheckMargins(self):
        for mg in self.W.Margins:
            cid = "margin:" + mg.Id
            basis = sorted(set(i[3] for i in mg.Inputs)) if mg.Inputs else ["none given"]
            st = "ok" if mg.Value >= mg.Required - 1e-12 else "FAIL"
            self.R.Out("margins", "  %-4s %-40s %.3g %s (required %.3g; inputs %s)" % (
                st, mg.Id, mg.Value, mg.Unit, mg.Required, ", ".join(basis)))
            if st == "FAIL":
                self.R.Fail(cid, "margin %s %.3g %s under its required %.3g (basis %s)" % (
                    mg.Id, mg.Value, mg.Unit, mg.Required, ", ".join(basis)))
            for nm, v, src, b in mg.Inputs:
                if b == "ASSUMED":
                    self.R.Owed.append(("margin:" + mg.Id, "measure", "margin %s rests on ASSUMED %s = %s (%s)" % (
                        mg.Id, nm, v, src)))

    # ------------------------------------------------------------------ params, conflicts, owed, coverage
    def CheckCover(self, profile):
        """Each declared cover holds in the merged states, and the profile's required ones are all there."""
        St = self.W.States

        def Ids(c):
            out = []
            for p in c.Payloads:
                hit = [k for k in self.W.Pays if k.startswith(p[:-1])] if p.endswith("*") else \
                    [p] if p in self.W.Pays else []
                if not hit:
                    bad.append("payload '%s' matches nothing" % p)
                if p.endswith("*") and c.Count is None:
                    bad.append("'%s' needs a count" % p)
                out += hit
            return set(out)

        def Count(S, c, ids):
            car = getattr(c, "Carrier", None)
            return sum(1 for k in ids if k in S.Pays and (car is None or S.Pays[k][0] == car))

        def Holds(S, c, ids, need, skip=None):
            return all(abs(float(S.Joints.get(m, 0.0)) - float(v)) <= 0.01 for m, v in c.Joints.items() if m != skip) and \
                Count(S, c, ids) >= need

        done = {}
        for c in self.W.Covers:
            bad = []
            ids = Ids(c)
            need = len(ids) if c.Count is None else int(c.Count)
            for m in list(c.Joints) + ([c.Swept[0]] if c.Swept else []) + ([c.Carrier] if getattr(c, "Carrier", None) else []):
                if m not in self.W.Movers:
                    bad.append("mover '%s' not defined" % m)
            most = max([Count(S, c, ids) for S in St.values()] or [0])
            found = [k for k, S in St.items() if Holds(S, c, ids, need)]
            for k in c.States:
                if k not in St:
                    bad.append("state '%s' not defined" % k)
                elif k not in found:
                    bad.append("state %s does not hold it" % k)
            if c.Swept:
                m, lo, hi = c.Swept[0], float(c.Swept[1]), float(c.Swept[2])
                iv = []
                for ks in self.W.Seqs.values():
                    for a, b in zip(ks, ks[1:]):
                        if a in St and b in St and Holds(St[a], c, ids, need, m) and Holds(St[b], c, ids, need, m):
                            iv.append(sorted((float(St[a].Joints.get(m, 0.0)), float(St[b].Joints.get(m, 0.0)))))
                at = lo
                for a, b in sorted(iv):
                    if a <= at + 0.01:
                        at = max(at, b)
                if at < hi - 0.01:
                    bad.append("the motions cover %s only to %.2f of %.2f..%.2f%s" % (
                        m, at, lo, hi, "" if iv else ": no motion runs with those payloads (the most any state holds is %d "
                                                    "of the %d needed)" % (most, need)))
            elif not c.States and not found:
                bad.append("no state holds it (the most payloads any state holds is %d of the %d needed)" % (most, need))
            for t in bad:
                self.R.Fail("cover:" + c.Name, "cover %s (%s): %s" % (c.Name, c.Sub, t))
            done.setdefault(c.Name, []).append((c, need, [k for k in (c.States or found) if k in found], not bad))
            self.R.Out("cover", "  %-4s %-30s %s%s" % ("BAD" if bad else "ok", c.Name, "swept %s %.2f..%.2f, " % tuple(c.Swept)
                                                      if c.Swept else "states %s, " % ", ".join((c.States or found)[:6]),
                                                      "%d payloads" % need))
        for nm, rq in (X1Profile if profile == "X1" else {}).items():
            have = done.get(nm, [])
            if not have:
                self.R.Fail("cover:" + nm, "required cover %s is missing: %s" % (nm, rq["why"]))
                continue
            # 'times': that many covers of this name, each at other joint values or with other payloads
            kinds = set((tuple(sorted((m, round(float(v), 3)) for m, v in h[0].Joints.items())), tuple(h[0].Payloads)) for h in have)
            if len(kinds) < rq.get("times", 1):
                self.R.Fail("cover:" + nm, "cover %s is given for %d different conditions, the X1 profile needs %d: %s" % (
                    nm, len(kinds), rq["times"], rq["why"]))
            for c, need, keys, _ in have:
                self.ProfileCover(nm, rq, c, need, keys)
        self.CheckTravel(profile)

    def ProfileCover(self, nm, rq, c, need, keys):
        St = self.W.States
        if need < rq.get("count", 0):
            self.R.Fail("cover:" + nm, "cover %s asks for %d payloads, the X1 profile needs %d" % (nm, need, rq["count"]))
        if rq.get("swept") and not c.Swept:
            self.R.Fail("cover:" + nm, "cover %s must be swept=(mover, low, high)" % nm)
        if rq.get("carrier") and not getattr(c, "Carrier", None):
            self.R.Fail("cover:" + nm, "cover %s must name its carrier: a mask in a rack is not a mask on the fork" % nm)
        if rq.get("joints") and not c.Joints:
            self.R.Fail("cover:" + nm, "cover %s must name its joint values" % nm)
        # states count once per pose: the same pose under two names is one state
        poses = set(tuple(sorted((m, round(float(v), 3)) for m, v in St[k].Joints.items() if float(v))) for k in keys)
        if len(poses) < rq.get("states", 0):
            self.R.Fail("cover:" + nm, "cover %s has %d different poses, the X1 profile needs %d" % (
                nm, len(poses), rq["states"]))

    def CheckTravel(self, profile):
        St = self.W.States
        # a driven mover is checked over its whole travel only if the states reach both ends of it
        for m, r in self.W.Movers.items():
            if not r.Drive:
                continue
            tv = r.Drive.get("travel")
            if not tv:
                if profile == "X1":
                    self.R.Fail("cover:travel:" + m, "drive %s gives no travel=(low, high), so nothing shows that its lowest "
                                                     "and highest positions were checked" % m)
                continue
            js = [float(S.Joints.get(m, 0.0)) for S in St.values()] or [0.0]
            if min(js) > float(tv[0]) + 0.01 or max(js) < float(tv[1]) - 0.01:
                self.R.Fail("cover:travel:" + m, "the states move %s over %.2f..%.2f only, its travel is %.2f..%.2f" % (
                    m, min(js), max(js), float(tv[0]), float(tv[1])))

    def CheckBook(self):
        seen = {}
        for p in self.W.Params:
            if p.Name in Shared and abs(float(p.Value) - Shared[p.Name][0]) > 1e-9:
                self.R.Conflicts.append("param %s: %s gives %s, the shared value is %s %s (%s)" % (
                    p.Name, p.Sub, p.Value, Shared[p.Name][0], Shared[p.Name][1], Shared[p.Name][2]))
            if p.Name in seen and seen[p.Name].Value != p.Value:
                q = seen[p.Name]
                self.R.Conflicts.append("param %s: %s %s (%s, %s) vs %s (%s, %s)" % (
                    p.Name, q.Value, q.Unit, q.Sub, q.Source, p.Value, p.Sub, p.Source))
            seen.setdefault(p.Name, p)
        for c in self.W.Conflicts:
            self.R.Conflicts.append("%s: %s%s" % (c.Sub, c.Text, (" (%s)" % c.Issue) if c.Issue else ""))
        kinds = ("measure", "vendor", "drawing", "print_test", "bench_test")
        for o in self.W.Owed:
            if o.Kind not in kinds:
                self.R.Conflicts.append("%s: filed as OWED with kind '%s', which is a design clash, not a missing "
                                        "number: %s" % (o.Sub, o.Kind, o.Text))
                continue
            hit = [f for f in self.R.Fails if any(f[0].startswith(b) for b in o.Blocks)]
            if hit:
                self.R.Fail("owed:" + o.Text[:40], "OWED item hides %d failing check(s), so it is a FAIL: %s (first: %s)" % (
                    len(hit), o.Text, hit[0][1]))
            else:
                self.R.Owed.append(("owed", o.Kind, "%s: %s" % (o.Sub, o.Text)))
        for k, (t, why) in ProcTol.items():
            if k != "ref" and any(p.Proc == k for p in self.W.Parts.values()):
                self.R.Owed.append(("tolerance", "measure", "process tolerance %s %.2f: %s" % (k, t, why)))
        if self.W.Pays:
            self.R.Owed.append(("mass", "measure", "payload masses for the drive margins: mask 1.25 g/cm3, cartridge "
                                                   "2.0 g/cm3 over their solids, ASSUMED"))
        inseq = set(k for s in self.W.Seqs.values() for k in s)
        for k in self.W.States:
            if k not in inseq:
                self.R.Fail("state:" + k, "state %s is in no sequence: the motion into and out of it is never swept" % k)
        for e in self.W.Errors:
            self.R.Fail("contract", e)

    # ------------------------------------------------------------------ run
    def Run(self, out_txt=None, out_json=None, title="X1 check", profile=None):
        R = self.R
        self.Log("start: %d parts, %d holes, %d fasteners, %d movers, %d payloads, %d states" % (
            len(self.W.Parts), len(self.W.Holes), len(self.W.Fasts), len(self.W.Movers), len(self.W.Pays),
            len(self.W.States)))
        self.CheckHoles()
        self.Log("holes done")
        self.CheckFasteners()
        self.Log("fasteners done")
        self.CheckProcess()
        for St in self.W.States.values():
            self.CheckState(St)
            self.Log("state %s done" % St.Key)
        for nm, ks in self.W.Seqs.items():
            self.CheckSequence(nm, ks)
        self.CheckDrives()
        self.CheckMargins()
        for k, v in self.ContactMax.items():
            a, b = sorted(k)
            c = self.CS[k]
            used = k in self.ContactTouch
            g = self.ContactGap.get(k)
            gap = "its box is never near" if g is None else "least gap %.3f in %s" % g
            R.Out("contacts", "  %8.3f / %-8.3f %s - %s: %s%s" % (v, c.Max, a, b, c.Reason, "" if used else
                                                                  "  (UNUSED: never within 0.01 in any state; %s)" % gap))
            if not used:
                R.Warns.append("contact %s - %s is listed but never touches: %s" % (a, b, gap))
        for c in self.W.Contacts:
            if getattr(c, "Kind", "contact") != "engage":
                continue
            k = tuple(sorted((c.A, c.B)))
            nom, worst, where = self.EngRows.get(k, (None, None, "never near outside its engaged states"))
            R.Out("engage", "  %s - %s: engaged in %s (overlap cap %.2f); outside them least gap %s nominal, %s worst "
                            "case (allowance %.2f; %s): %s" % (
                                c.A, c.B, ", ".join(c.States), c.Max, "-" if nom is None else "%.3f" % nom,
                                "-" if worst is None else "%.3f" % worst, c.Approach, where, c.Reason))
        for k, (nom, worst, where, chain) in sorted(self.PayRows.items(), key=lambda t: t[1][0]):
            R.Out("payloads", "  %7.3f nom %7.3f worst  %s - %s  (%s; chain %s)" % (
                nom, worst, k[0], k[1], where, ", ".join("%s %.2f" % (c[0], c[1]) for c in chain if c[1] > 0)))
        self.CheckCover(profile)
        self.CheckBook()
        self.Log("done")
        return self.Report(out_txt, out_json, title)

    def Report(self, out_txt, out_json, title):
        R = self.R
        L = []
        L.append(title)
        L.append("%s, FreeCAD %s, x1_check_lib (CONTRACT v1)" % (time.strftime("%Y-%m-%d %H:%M"), ".".join(App.Version()[:2])))
        L.append("SUMMARY: %d FAIL, %d CONFLICT, %d OWED, %d WARN; %d parts, %d holes, %d fasteners, %d movers, "
                 "%d payloads, %d states, %d sequences" % (
                     len(R.Fails), len(R.Conflicts), len(R.Owed), len(R.Warns), len(self.W.Parts), len(self.W.Holes),
                     len(self.W.Fasts), len(self.W.Movers), len(self.W.Pays), len(self.W.States), len(self.W.Seqs)))
        L.append("RULES: no exclusion by kind; listed contacts only, each capped; payloads %.3f nominal (no slack) and "
                 "%.1f worst case; sweeps adaptive to %.2f of point travel, slack %.3f, cap %d samples per pair and "
                 "piece; thread rules from %s." % (PayRule, PayWorstMin, MinTravel, SweepSlack, MaxEvalsPerPair,
                                                   BeRules["source"]))
        L.append("")
        for cid, t in R.Fails:
            L.append("  FAIL %s" % t)
        for t in R.Conflicts:
            L.append("  CONFLICT %s" % t)
        L.append("")
        names = OrderedDict([("holes", "HOLES (the sub's hole table against its solids)"),
                             ("fasteners", "FASTENERS (alignment to the holes, thread engagement, heads)"),
                             ("process", "PROCESS AND DFM"), ("states", "STATES"), ("sweeps", "SWEEPS"),
                             ("cover", "COVERAGE (conditions the check had to look at, CONTRACT 5a)"),
                             ("payloads", "PAYLOAD GAPS UNDER %.1f (nominal, worst case, tolerance chain)" % PayReport),
                             ("contacts", "LISTED CONTACTS (largest volume measured / allowed, mm3)"),
                             ("engage", "ENGAGEMENTS (carrier and its own payload: contact when engaged, approach gap "
                                        "otherwise, CONTRACT 7a)"),
                             ("drives", "DRIVES (home, end stops, motor margin, self-locking)"),
                             ("margins", "MARGINS")])
        for k, nm in names.items():
            L.append("=" * 100)
            L.append(nm)
            L += R.Sec.get(k, ["  (none)"])
            L.append("")
        L.append("=" * 100)
        L.append("OWED (unmeasured or assumed; none of these hides a failing check)")
        seen = set()
        for cid, kind, t in R.Owed:
            if t not in seen:
                seen.add(t)
                L.append("  - [%s] %s" % (kind, t))
        L.append("")
        L.append("WARN")
        for t in R.Warns:
            L.append("  - " + t)
        L.append("")
        L.append("Run time %.0f s" % (time.time() - self.T0))
        txt = "\n".join(L) + "\n"
        if out_txt:
            open(out_txt, "w", encoding="ascii", errors="replace").write(txt)
        data = dict(fails=R.Fails, conflicts=R.Conflicts, owed=R.Owed, warns=R.Warns,
                    counts=dict(fail=len(R.Fails), conflict=len(R.Conflicts), owed=len(R.Owed)))
        if out_json:
            json.dump(data, open(out_json, "w"), indent=1, default=str)
        return data


def Check(subs, out_txt=None, out_json=None, log=None, title="X1 check", profile=None):
    """Check one or more subs together. Returns the result dict (fails, conflicts, owed, warns, counts).
    profile="X1": the whole tower; every cover of X1Profile and every drive's travel are then required."""
    lf = open(log, "w") if log else None
    try:
        return Checker(subs, lf).Run(out_txt, out_json, title, profile)
    finally:
        if lf:
            lf.close()


def Main(fn):
    """Run fn() under freecadcmd so that a traceback is printed and the exit code is kept: freecadcmd swallows an
    exception's traceback and a SystemExit. fn returns 0 (pass) or 1. Output appears above FreeCAD's banner."""
    import traceback
    code = 1
    try:
        code = int(fn() or 0)
    except Exception:
        traceback.print_exc(file=sys.stdout)
    sys.stdout.flush()
    os._exit(code)

