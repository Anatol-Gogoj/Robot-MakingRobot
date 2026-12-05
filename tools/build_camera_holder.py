# Builds the head camera holder and its amber light (issue 346) for Gripper-B, from the camera pose of the head
# interface (tools/build_head_interface.py, section 13 of docs/head/INTERFACE.md).
#
#   Holder (one FFF ASA print): a spine whose inner face stands at r 61 along the camera's azimuth, hung from our
#   adapter on the Z carriage above the head top; a foot over the Arducam B0262 sensor board, which hangs below it on
#   four posts, lens down; bosses on the spine's outer face for the B0278 CSI-to-USB bridge standing on edge; an arm
#   that carries the LED beside the lens; tie bars for the LED cable and its connector.
#   Light: a 16 mm metal-core star with one direct-emission amber LED (AlInGaP, about 590 nm), taped to a small
#   5052 heat plate (one bent flange) screwed to the arm, tilted in toward the camera's target point, under a printed diffuser cap.
#   At the head: the star, its pigtail and a 2-pin inline connector. The constant-current driver and its SSR sit in
#   the control box (Pi GPIO BCM 12); a two-conductor cable of about 4 mm runs through the Y and X chains.
#
# Run with FreeCAD's console:  freecadcmd tools/build_camera_holder.py
# The camera pose is read from tools/build_head_interface.py (loaded up to its Main(), never retyped); set
# RMR_HEAD_INTERFACE to run against another copy of that file. The head interface's light envelope (LedPlan,
# LedAboveP) is this generator's light rounded outward: a check here keeps the light inside it.
#
# Writes CAD/16_head_interface/ (stem 16-10_Camera_holder_v01): the FCStd, _assembly.step (holder, light, camera
# boards, cables and the Gripper-B envelope as reference, head frame), _checks.txt, _sketch.png, one STEP per part in
# print or cut orientation (16-11 holder, 16-13 diffuser cap) and the heat plate's DXF and STEP (16-12). It refuses to
# write anything when a check fails.
#
# Frames. Head frame: the head interface's (head axis at the origin, z from the head top, up +, designer azimuths;
# designer +x = machine -X, designer +y = machine +Y). Local frame: u along the camera's azimuth, v across it (+ toward
# the higher azimuth), w above the pad bottom P. F = P + 3.8 (the seated ring underside). Units mm.

import math
import os
import sys

import FreeCAD
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
OutDir = os.path.join(Root, "CAD", "16_head_interface")
Stem = "16-10_Camera_holder_v01"
PartFiles = {"Holder": "16-11_Camera_holder_v01_1pcs_N0.4_ASA.step",
             "HeatPlate": "16-12_LED_heat_plate_v01_5052_1.5mm_1pcs_laser",   # .step (bent) and .dxf (flat)
             "Cap": "16-13_LED_diffuser_cap_v01_1pcs_N0.4_ASA.step"}


def LoadGenerator(name, override=None):
    """Run a tools/ generator up to its final Main() call and return its namespace. override reads the source from
    another file (a branch's copy) while the generator still resolves its own imports from tools/."""
    path = os.path.join(Here, name)
    src = open(override or path, encoding="utf-8").read()
    ns = {"__file__": path}
    exec(compile(src[:src.rindex("\nMain()")], name, "exec"), ns)
    return ns


HeadSource = os.environ.get("RMR_HEAD_INTERFACE") or os.path.join(Here, "build_head_interface.py")
Hd = LoadGenerator("build_head_interface.py", os.environ.get("RMR_HEAD_INTERFACE"))
G, Cam = Hd["G"], Hd["Cam"]


def C(name):
    return Cam[name][0]


Inputs = []   # (name, value, tag, note)
H = {}


def N(name, value, tag, note):
    Inputs.append((name, value, tag, note))
    H[name] = value
    return value


# ---------------------------------------------------------------- inputs
# From the head interface (DERIV here: read, not retyped)
A = C("AxisAz")
P0 = -G["BPadDepth"]                                    # the pad bottom P in the head frame
FOff = G["BPadDepth"] - G["BTopToRingSeated"]           # F - P = 3.8
HeadTopW = G["BPadDepth"]                               # the head top above P: 117.2
LensBottomW = C("LensFront")                            # lens front above P
PcbW = C("LensFront") + C("LensH")                      # the board's lens face above P (board to lens front LensH)

# Head profile (docs/head/INTERFACE.md section 13 and #346, head lead's 0.5 mm voxel fit of the Gripper-B v33 model).
# build_head_interface.py does not hold these numbers, so they are written here from the document. The sectors are
# designer azimuths in deg; F heights above the ring underside.
Prof = dict(
    RingR=57.8, LegR=74.1, LegSectors=((52, 68), (172, 188), (292, 308)),
    RackR=83.5, RackSectors=((18, 22), (198, 202)),
    BodyF=(50.0, 63.4), BarR=86.6, BarSectors=((16, 22), (196, 202)), BodyLegR=75.0,
    NotchR=33.0, NotchSectors=((78, 110), (248, 282)),
    AboveBodyR=59.8,                     # 59.6 to F + 70, 59.8 above
    StripHalf=12.5, StripReach=43.9, StripF=(50.0, 65.0),   # #369: material within 12.5 of the 121 deg line
    LensLineHalf=10.0, LensLineR=44.0, LensLineF=(25.0, 40.0), LensLineAz=(108.0, 135.0),  # #346 sensors lead
    # head lead's voxel profile by sector, 2026-12-04 (#346): (F band, ((az0, az1, largest radius), ...)); used first
    Sectors=(((25.0, 45.0), ((70, 150, 40.0),)),
             ((45.0, 50.0), ((70, 112, 26.1), (112, 122, 28.4), (122, 128, 30.7), (128, 132, 32.6), (132, 136, 34.7),
                            (136, 140, 37.6))),
             ((50.0, 65.0), ((78, 110, 33.2), (110, 118, 35.2), (118, 124, 37.5), (124, 128, 39.6), (128, 132, 41.8),
                            (132, 136, 44.9), (136, 140, 48.2))),
             ((65.0, 75.0), ((70, 110, 28.9), (110, 120, 31.2), (120, 126, 33.7), (126, 132, 36.5), (132, 136, 38.9),
                            (136, 140, 42.2)))),
)
ProfNote = ("docs/head/INTERFACE.md section 13 (Gripper-B's real profile; the 121 deg strip from #369) and #346 "
            "(sensors lead, 2026-12-04: material on the 108 and 135 deg lines, 10 either side, below r 44 at lens "
            "height); head lead's voxel profile by sector for F+25..F+75 at 70..150 deg (#346, 2026-12-04)")

N("LedOffsetDeg", -13.0, "MEAS", "owner 2026-12-04 (#346): the light 13 deg to one side of the camera; -13 puts it at "
  "CAD 108 deg, the deepest part of the body's notch, which the LED arm crosses beside the board (head lead's "
  "choice, 2026-12-04). The arm, wing, tie bars and connector are laid out for this side only")
N("LedR", C("LedR"), "DERIV", "the LED centre radius of the head interface (r 74, owner 2026-12-04)")
N("Standoff", 80.0, "DERIV", "image distance from the optical centre (section 13: field about 41 mm at 80 mm)")
N("FieldHalf", 20.5, "DERIV", "half the field at the standoff (section 13)")
N("ReadOffset", 10.0, "MEAS", "owner 2026-12-04 (#346): the tag sits about 10 from the image centre, on the far side "
  "from the glare")
N("TagHalf", 4.5, "DERIV", "half the 12 mm TZe tag's Data Matrix, 16 modules of 0.564 (#240)")
N("GlareFrac", 0.5, "MEAS", "owner 2026-12-04 (#346): the diffuser spreads the glare to a soft patch about half the "
  "diffuser's width")
N("ZoneMargin", 0.5, "INTERFACE", "kept inside r SensorR and above the zone floor")
N("HeadGap", 1.0, "INTERFACE", "least clearance to head material for a printed part")
# Light
N("StarD", 16.0, "MEAS", "head lead 2026-12-04 (#346): a 16 mm metal-core star (a 20 mm one overlaps the lens)")
N("StarT", 1.6, "ASSUMED", "aluminum MCPCB thickness of a typical 16 mm star")
N("LedPkg", (3.5, 3.5, 1.4), "ASSUMED", "LED package on the star (a 3535 size)")
N("TapeT", 0.25, "ASSUMED", "thermal adhesive tape between the star and the plate (3M 8810 class)")
N("TapeK", 0.6, "ASSUMED", "its conductivity, W/m K")
N("PlateT", 1.5, "INTERFACE", "5052-H32 heat plate, 0.063 in sheet (5052 for the bend)")
N("PlateA", (-16.0, 8.0), "INTERFACE", "plate extent along the camera direction from the star centre (- away from "
  "the lens; +8 keeps the plate inside the star's edge on the lens side)")
N("PlateB", (-10.0, 10.0), "INTERFACE", "plate extent across that direction (+ outward)")
N("PlateScrews", ((-11.5, -6.0), (-11.5, 4.0)), "INTERFACE", "M3 x 6 button head screws through the plate into "
  "heat-set inserts in the arm's land block, clear of the star and of the pigtail between their heads")
N("ScrewHead", (5.7, 1.65), "LIST", "ISO 7380 M3 button head diameter and height")
N("InsertWall", 1.5, "INTERFACE", "least wall around a heat-set insert hole")
N("ScrewHole", 3.4, "INTERFACE", "M3 clearance hole in the plate")
N("InsertHole", (4.0, 5.0), "ASSUMED", "M3 heat-set insert hole diameter and depth")
N("Flange", ((-12.0, 0.0), 16.0), "INTERFACE", "the plate's bent flange on its outer edge: extent along a, and "
  "outside height from the plate's underside (a 90 deg bend, so it leans 12 deg off vertical, away from the lens)")
N("BendDeduction", 2.6, "ASSUMED", "90 deg bend in 1.5 mm 5052, inside radius 1.5, K 0.42 (flat pattern only; "
  "the cutter recomputes from the bent STEP)")
N("Relief", (1.5, 3.0), "INTERFACE", "bend relief notches at the flange's ends: width along a, depth into the plate")
N("CapOD", 9.0, "INTERFACE", "diffuser cap outer diameter, inside the star's pad circle")
N("CapID", 6.5, "INTERFACE", "its bore around the LED package")
N("CapGap", 3.0, "INTERFACE", "star face to the diffuser window")
N("CapWindow", 0.8, "INTERFACE", "diffuser window thickness (natural ASA)")
N("StarW", 34.0, "INTERFACE", "the star's emitting face above P at its centre: the diffuser's lowest point stays "
  "above the zone floor and the LED die sits at about lens-front height")
N("ArmA", (-16.0, -6.0), "INTERFACE", "the arm's land on the plate, along the camera direction")
N("ArmB", (-10.0, 7.5), "INTERFACE", "the land across, 1 inside the flange")
N("ArmBlock", 7.0, "INTERFACE", "the land block's height along the plate normal: the 5 deep insert holes sit in it "
  "before the arm tapers to the wing")
N("ArmTop", ((61.0, 65.0), (-28.0, -20.0), 72.0), "INTERFACE", "the arm's top section (u, v, w) where it joins the "
  "spine's wing; v <= -20 keeps it 1 off the bridge (v >= -19)")
# Camera boards
N("PcbT", 1.6, "ASSUMED", "B0262 board thickness")
N("BackClear", 4.0, "ASSUMED", "height of the B0262's back parts (its 22-pin FFC connector, about 2.5): the "
  "head interface's 10 mm board envelope is an upper bound; the foot sits inside its top")
N("BackParts", ((66.0, 82.0), (-8.0, 8.0)), "ASSUMED", "plan of the B0262's back parts (u, v): kept in the foot's "
  "window")
N("BoardHoles", (12.5, 21.0, 2.2), "LIST", "Pi camera V2 hole pattern (12.5 along the radius x 21 across, M2), which "
  "the B0262 listing names; centred on the lens: ASSUMED until the B0262 drawing is in hand")
N("PostR", 2.0, "INTERFACE", "post radius under the foot (M2 thread-forming screws from below, pilot 1.7)")
N("Pilot", 1.7, "INTERFACE", "pilot hole for M2 thread-forming screws")
N("BridgeHoles", 32.0, "ASSUMED", "B0278 hole square, M2, 3 from the 38 mm board's edges")
N("BridgeBossR", 2.25, "INTERFACE", "bridge boss radius")
# Holder
N("SpineU", (61.0, 65.0), "MEAS", "issue 346: the spine's inner face at r 61 or more; 4 thick")
N("FootT", 3.0, "INTERFACE", "foot plate thickness")
N("FootU1", 85.5, "INTERFACE", "the foot's outer edge (the board reaches 86)")
N("Window", ((65.5, 82.5), (-8.5, 8.5)), "INTERFACE", "the foot's window over the back parts, for the FFC")
N("RibH", 2.7, "INTERFACE", "ribs on the foot's top edges, stopping 0.5 below the bridge")
N("WingV", (-30.0, 21.0), "INTERFACE", "the spine's width above the body (the bridge needs +-19 and +-16 bosses; "
  "the -v side carries the cable)")
N("AdapterH", 25.0, "ASSUMED", "how far the spine rises above the head top to bolt to our adapter on the Z "
  "carriage: owner measurement owed")
N("AdapterHoles", ((-12.0, 133.0), (12.0, 133.0), 4.5), "ASSUMED", "two M4 clearance holes (v, w) through the spine "
  "into the adapter's face at r 61: owner measurement owed")
N("TieBars", (77.0, 112.0, 136.0), "INTERFACE", "tie bar heights on the wing (w): below and above the connector and "
  "at the cable exit, for 2.5 to 3.6 mm ties")
N("TieV", (-29.0, -22.0), "INTERFACE", "tie bars across v")
N("Connector", ((66.0, 74.0), (-29.5, -21.5), (86.0, 106.0)), "ASSUMED", "2-pin inline connector, mated (a "
  "Micro-Fit 3.0 class pair)")
N("CableD", 4.0, "MEAS", "two-conductor LED cable OD (#346, control box and sensors leads)")
N("PigtailD", 2.4, "ASSUMED", "the star's pigtail, two 24 AWG wires")
# Thermal
N("LedPower", (0.3, 0.5, 0.9), "MEAS", "heat at the head, W: 0.5 W continuous is the design point (control box "
  "lead 2026-12-04, #373 caps the driver there; no auto-off, so the light may be left on); 0.9 W is 350 mA, for "
  "exposures only")
N("DesignPower", 0.5, "MEAS", "continuous design point (#373)")
N("ArmLimit", 80.0, "INTERFACE", "highest plate temperature under the ASA arm (ASA heat deflection about 95 C)")
N("Ambient", 30.0, "ASSUMED", "air around the head inside the enclosure, deg C")
N("RjSp", 10.0, "ASSUMED", "LED junction to solder point, K/W (check the chosen LED's datasheet)")
N("RDiel", 2.0, "ASSUMED", "the star's MCPCB dielectric, K/W")
N("Emissivity", (0.85, 0.09), "ASSUMED", "heat plate: black anodized or painted, and bare mill finish")
N("PrintBed", 256.0, "MEAS", "Bambu P1S bed (tools/build_operator_panel.py)")


# ---------------------------------------------------------------- geometry helpers
def Rot(shape, az=None):
    """A local-frame shape (x = u, y = v, z = P + w) turned to the camera's azimuth (head frame)."""
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, 0, 1), A if az is None else az)
    return s


def BoxL(u0, u1, v0, v1, w0, w1):
    return Part.makeBox(u1 - u0, v1 - v0, w1 - w0, V(u0, v0, P0 + w0))


def CylL(u, v, w0, w1, r, axis="w"):
    if axis == "w":
        return Part.makeCylinder(r, w1 - w0, V(u, v, P0 + w0), V(0, 0, 1))
    return Part.makeCylinder(r, w1 - w0, V(w0, v, P0 + u), V(1, 0, 0))   # unused form


def CylU(u0, u1, v, w, r):
    """A cylinder along u from u0 to u1 at (v, w)."""
    return Part.makeCylinder(r, u1 - u0, V(u0, v, P0 + w), V(1, 0, 0))


def LocalOf(x, y, z):
    """(u, v, w) of a head-frame point."""
    t = math.radians(A)
    return (x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t), z - P0)


# ---------------------------------------------------------------- light frame
class LedFrame:
    """The star's frame. O: centre of the star's emitting face. d: unit plan vector from the LED toward the camera
    axis. Basis: along a (toward the camera, rising by the tilt), along b (horizontal, outward), along c (up, away
    from the emitting face). The tilt aims the diffuser's centre at the target point under the optical axis."""

    def __init__(self):
        off = math.radians(H["LedOffsetDeg"])
        self.Plan = (H["LedR"] * math.cos(off), H["LedR"] * math.sin(off))
        ax = (C("AxisR"), 0.0)
        dx, dy = ax[0] - self.Plan[0], ax[1] - self.Plan[1]
        n = math.hypot(dx, dy)
        self.d = (dx / n, dy / n)
        self.e = (self.d[1], -self.d[0])          # outward (+u mostly) for a light on the -v side
        if self.e[0] < 0:
            self.e = (-self.e[0], -self.e[1])
        self.Target = (C("AxisR"), 0.0, C("OpticalCentre") - H["Standoff"])
        self.cE = -(H["CapGap"] + H["CapWindow"])   # the diffuser's outer face: the effective source
        self.t = 0.0
        for _ in range(20):
            e = self.Point(0.0, 0.0, self.cE)
            hor = math.hypot(self.Target[0] - e[0], self.Target[1] - e[1])
            self.t = math.atan2(hor, e[2] - self.Target[2])

    def Point(self, a, b, c):
        """Local (u, v, w) of a point given in the star frame."""
        st, ct = math.sin(self.t), math.cos(self.t)
        u = self.Plan[0] + a * ct * self.d[0] + b * self.e[0] - c * st * self.d[0]
        v = self.Plan[1] + a * ct * self.d[1] + b * self.e[1] - c * st * self.d[1]
        w = H["StarW"] + a * st + c * ct
        return (u, v, w)

    def Vec(self, a, b, c):
        p = self.Point(a, b, c)
        return V(p[0], p[1], P0 + p[2])

    def Axis(self, which):
        o, p = self.Point(0, 0, 0), self.Point(*which)
        return V(p[0] - o[0], p[1] - o[1], p[2] - o[2])

    def Prism(self, pts, c0, c1):
        """Extrude a closed polygon given in (a, b) from c0 to c1."""
        wire = Part.makePolygon([self.Vec(a, b, c0) for a, b in pts] + [self.Vec(pts[0][0], pts[0][1], c0)])
        return Part.Face(wire).extrude(self.Axis((0, 0, c1 - c0)))

    def Disc(self, r, c0, c1, a=0.0, b=0.0):
        return Part.makeCylinder(r, c1 - c0, self.Vec(a, b, c0), self.Axis((0, 0, 1)))


LF = LedFrame()


def Rect(a0, a1, b0, b1):
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


# ---------------------------------------------------------------- parts (local frame)
def LightParts():
    """The star, LED, tape, heat plate and diffuser cap, in the local frame."""
    r = H["StarD"] / 2
    st = LF.Disc(r, 0.0, H["StarT"])
    pk = H["LedPkg"]
    led = LF.Prism(Rect(-pk[0] / 2, pk[0] / 2, -pk[1] / 2, pk[1] / 2), -pk[2], 0.0)
    c1 = H["StarT"]
    tape = LF.Disc(r - 0.5, c1, c1 + H["TapeT"])
    c2 = c1 + H["TapeT"]
    a0, a1 = H["PlateA"]
    b0, b1 = H["PlateB"]
    t = H["PlateT"]
    (fa0, fa1), fh = H["Flange"]
    rw, rd = H["Relief"]
    plate = LF.Prism(Rect(a0, a1, b0, b1), c2, c2 + t)
    plate = plate.fuse(LF.Prism(Rect(fa0, fa1, b1 - t, b1), c2, c2 + fh)).removeSplitter()
    for ra in ((fa0 - rw, fa0), (fa1, fa1 + rw)):
        plate = plate.cut(LF.Prism(Rect(ra[0], ra[1], b1 - rd, b1 + 1), c2 - 1, c2 + t + 1))
    heads = []
    for a, b in H["PlateScrews"]:
        plate = plate.cut(LF.Disc(H["ScrewHole"] / 2, c2 - 1, c2 + t + 1, a, b))
        heads.append(LF.Disc(H["ScrewHead"][0] / 2, c2 - H["ScrewHead"][1], c2, a, b))
    cap = LF.Disc(H["CapOD"] / 2, LF.cE, 0.0).cut(LF.Disc(H["CapID"] / 2, -H["CapGap"], 0.5))
    return {"Star": st, "LedChip": led, "Tape": tape, "HeatPlate": plate, "Cap": cap,
            "ScrewHeads": heads[0].fuse(heads[1:])}


def Polyhedron(bot, top):
    """A solid between two quads joined by planar triangles (a ruled loft's twisted faces broke the booleans)."""
    def F(*pts):
        return Part.Face(Part.makePolygon(list(pts) + [pts[0]]))
    faces = [F(*bot), F(*top)]
    for i in range(4):
        j = (i + 1) % 4
        faces += [F(bot[i], bot[j], top[j]), F(bot[i], top[j], top[i])]
    solid = Part.Solid(Part.Shell(faces))
    probe = Part.makeBox(1e3, 1e3, 1e3, V(-500, -500, -500))
    if solid.common(probe).Volume < 1e-6:
        solid.reverse()
    return solid


def Arm(holes=True):
    """The LED arm: a land block on the heat plate (it holds the insert holes), then a taper of planar faces up to
    the spine's wing."""
    c = H["StarT"] + H["TapeT"] + H["PlateT"]
    a0, a1 = H["ArmA"]
    b0, b1 = H["ArmB"]
    hb = H["ArmBlock"]
    block = LF.Prism(Rect(a0, a1, b0, b1), c, c + hb)
    bot = [LF.Vec(a, b, c + hb) for a, b in Rect(a0, a1, b0, b1)]
    (u0, u1), (v0, v1), wt = H["ArmTop"]
    # same corner order: far-inner, near-inner, near-outer, far-outer
    top = [V(u0, v0, P0 + wt), V(u0, v1, P0 + wt), V(u1, v1, P0 + wt), V(u1, v0, P0 + wt)]
    arm = block.fuse(Polyhedron(bot, top)).removeSplitter()
    if holes:
        d, depth = H["InsertHole"]
        for a, b in H["PlateScrews"]:
            arm = arm.cut(LF.Disc(d / 2, c - 0.1, c + depth, a, b))
    return arm


def Holder(contacts=True):
    """The printed holder, local frame. contacts=False leaves out the posts and bosses that touch the boards, for the
    distance checks."""
    su0, su1 = H["SpineU"]
    footW0 = PcbW + H["PcbT"] + H["BackClear"]
    footW1 = footW0 + H["FootT"]
    bodyTopW = Prof["BodyF"][1] + FOff
    wideW0 = bodyTopW + 0.5
    topW = HeadTopW + H["AdapterH"]
    sh = Prof["StripHalf"]
    parts = []
    # foot, its window and the ribs on its top edges
    foot = BoxL(su0, H["FootU1"], -sh, sh, footW0, footW1)
    (wu0, wu1), (wv0, wv1) = H["Window"]
    foot = foot.cut(BoxL(wu0, wu1, wv0, wv1, footW0 - 1, footW1 + 1))
    parts.append(foot)
    ribTop = C("BridgeBottom") - 0.5
    for v0, v1 in ((-sh, -sh + 2.0), (sh - 2.0, sh)):
        parts.append(BoxL(su1, H["FootU1"], v0, v1, footW1, min(ribTop, footW1 + H["RibH"])))
    # posts down to the board's back face
    hr, ht, _ = H["BoardHoles"]
    posts = []
    for du in (-hr / 2, hr / 2):
        for dv in (-ht / 2, ht / 2):
            posts.append((C("AxisR") + du, dv))
            if contacts:
                parts.append(CylL(C("AxisR") + du, dv, PcbW + H["PcbT"], footW0 + 0.01, H["PostR"]))
    # spine: narrow inside the head lead's strip up to the body top, then the wide wing
    parts.append(BoxL(su0, su1, -sh, sh, footW0, wideW0 + 0.01))
    wv0, wv1 = H["WingV"]
    parts.append(BoxL(su0, su1, wv0, wv1, wideW0, topW))
    # bridge bosses
    bIn = C("BridgeR") - C("BridgeSize")[0] / 2
    bMid = C("BridgeBottom") + C("BridgeSize")[2] / 2
    bh = H["BridgeHoles"] / 2
    bosses = [(dv, bMid + dw) for dv in (-bh, bh) for dw in (-bh, bh)]
    for dv, w in bosses:
        if contacts:
            parts.append(CylU(su1 - 0.01, bIn, dv, w, H["BridgeBossR"]))
    # tie bars on the wing's front face
    tv0, tv1 = H["TieV"]
    bars = []
    for wt in H["TieBars"]:
        bar = BoxL(su1 - 0.01, su1 + 2.5, tv0, tv1, wt - 3.5, wt + 3.5)
        bar = bar.cut(BoxL(su1 - 0.5, su1 + 1.4, tv0 - 1, tv1 + 1, wt - 2.0, wt + 2.0))
        bars.append(bar)
    parts += bars
    parts.append(Arm())
    holder = parts[0].fuse(parts[1:]).removeSplitter()
    # nothing below the spine's inner face, so the part lies flat on it to print
    holder = holder.common(BoxL(su0, su0 + 200.0, -200.0, 200.0, -50.0, 300.0)).removeSplitter()
    # holes: board post pilots through the foot, bridge boss pilots, adapter holes
    for u, v in posts:
        holder = holder.cut(CylL(u, v, PcbW + H["PcbT"] - 1, footW1 + 1, H["Pilot"] / 2))
    for dv, w in bosses:
        holder = holder.cut(CylU(su0 + 1.0, bIn + 1, dv, w, H["Pilot"] / 2))
    (av0, aw0), (av1, aw1), ad = H["AdapterHoles"]
    for v, w in ((av0, aw0), (av1, aw1)):
        holder = holder.cut(CylU(su0 - 1, su1 + 1, v, w, ad / 2))
    info = dict(FootW=(footW0, footW1), TopW=topW, WideW0=wideW0, Posts=posts, Bosses=bosses, BridgeIn=bIn)
    return holder, info


def CameraBodies():
    """The camera's lens, board and bridge (local frame), from the head interface's numbers. The board is modelled
    as its PCB plus the back parts, not as the head interface's 10 mm envelope."""
    a = C("AxisR")
    lw = C("LensW")
    out = {"Lens": BoxL(a - lw / 2, a + lw / 2, -lw / 2, lw / 2, LensBottomW, PcbW)}
    br, bt = C("BoardRad"), C("BoardTan")
    out["Board"] = BoxL(a - br / 2, a + br / 2, -bt / 2, bt / 2, PcbW, PcbW + H["PcbT"])
    (u0, u1), (v0, v1) = H["BackParts"]
    out["BoardBackParts"] = BoxL(u0, u1, v0, v1, PcbW + H["PcbT"], PcbW + H["PcbT"] + H["BackClear"])
    bR = C("BridgeR")
    bRad, bTan, bH = C("BridgeSize")
    out["Bridge"] = BoxL(bR - bRad / 2, bR + bRad / 2, -bTan / 2, bTan / 2, C("BridgeBottom"), C("BridgeBottom") + bH)
    return out


def Path(points, r):
    """A tube through local (u, v, w) points: cylinders and spheres."""
    vs = [V(u, v, P0 + w) for u, v, w in points]
    s = Part.makeSphere(r, vs[0])
    for p, q in zip(vs, vs[1:]):
        s = s.fuse([Part.makeCylinder(r, (q - p).Length, p, q - p), Part.makeSphere(r, q)])
    return s.removeSplitter()


def Cables():
    """The star's pigtail to the connector, the connector, and the 4 mm cable from it up past the cable exit."""
    (cu0, cu1), (cv0, cv1), (cw0, cw1) = H["Connector"]
    cv = (cv0 + cv1) / 2
    su1 = H["SpineU"][1]
    p0 = LF.Point(-6.5, -1.0, -1.5)      # between the two screw heads
    pe = LF.Point(-16.8, -1.0, 0.3)      # under the plate's far edge, above the zone floor
    p1 = LF.Point(-20.5, -1.0, 4.0)
    tieU = su1 + 2.5 + H["PigtailD"] / 2 + 0.1
    pig = [p0, pe, p1, (p1[0] - 1.0, p1[1], 50.0), (tieU + 0.5, -31.5, 68.0),
           (tieU, cv, H["TieBars"][0] - 3.5), (tieU, cv, H["TieBars"][0] + 3.5), ((cu0 + cu1) / 2, cv, cw0)]
    cr = H["CableD"] / 2
    cab = [((cu0 + cu1) / 2, cv, cw1), (su1 + 2.5 + cr, cv, H["TieBars"][1]),
           (su1 + 2.5 + cr, cv, H["TieBars"][2]), (su1 + 2.5 + cr, cv, H["TieBars"][2] + 20.0)]
    return {"Pigtail": Path(pig, H["PigtailD"] / 2), "Connector": BoxL(cu0, cu1, cv0, cv1, cw0, cw1),
            "LedCable": Path(cab, cr)}


# ---------------------------------------------------------------- report
class Report:
    def __init__(self):
        self.Lines, self.Bad, self.Warn = [], 0, 0

    def __call__(self, text=""):
        self.Lines.append(text)

    def Check(self, ok, text):
        self.Lines.append(("  PASS  " if ok else "  FAIL  ") + text)
        if not ok:
            self.Bad += 1
        return ok

    def Owed(self, text):
        self.Lines.append("  OWED  " + text)

    def Warning(self, text):
        self.Lines.append("  WARN  " + text)
        self.Warn += 1


def InSectors(az, sectors):
    return any(lo <= az <= hi for lo, hi in sectors)


def HeadBound(x, y, z):
    """What the published Gripper-B profile says about head material near a head-frame point: ("r", R) if material
    there stays inside radius R, ("u", D) if it stays within D along the camera's azimuth (the strip), or
    ("?", band) if the published numbers do not cover the point."""
    f = z - P0 - FOff
    az = math.degrees(math.atan2(y, x)) % 360.0
    u, v, _ = LocalOf(x, y, z)
    if f > G["BTopToRingSeated"]:
        return ("?", "above the head top (the Z carriage and our adapter)")
    for (f0, f1), sectors in Prof["Sectors"]:
        if f0 <= f <= f1:
            for a0, a1, r in sectors:
                if a0 <= az <= a1:
                    return ("r", r)
    if f >= Prof["BodyF"][1]:
        if Prof["StripF"][0] <= f <= Prof["StripF"][1] and abs(v) <= Prof["StripHalf"] + 1e-6 and u > 0:
            return ("u", Prof["StripReach"])
        return ("r", Prof["AboveBodyR"])
    if f >= Prof["BodyF"][0]:
        if abs(v) <= Prof["StripHalf"] + 1e-6 and u > 0:
            return ("u", Prof["StripReach"])
        if InSectors(az, Prof["NotchSectors"]):
            return ("r", Prof["NotchR"])
        if InSectors(az, Prof["BarSectors"]):
            return ("r", Prof["BarR"])
        if InSectors(az, Prof["LegSectors"]):
            return ("r", Prof["BodyLegR"])
        return ("?", "body band F+50..F+63.4 at %.0f deg" % az)
    if f >= 25.0:
        if InSectors(az, Prof["RackSectors"]):
            return ("r", Prof["RackR"])
        if InSectors(az, Prof["LegSectors"]):
            return ("r", Prof["LegR"])
        if Prof["LensLineF"][0] <= f <= Prof["LensLineF"][1]:
            for la in Prof["LensLineAz"]:
                t = math.radians(la)
                along = x * math.cos(t) + y * math.sin(t)
                across = -x * math.sin(t) + y * math.cos(t)
                if along > 0 and abs(across) <= Prof["LensLineHalf"]:
                    return ("r", Prof["LensLineR"])
        return ("?", "F+25..F+50 at %.0f deg" % az)
    if f >= 0.0:
        return ("r", Prof["LegR"] if InSectors(az, Prof["LegSectors"]) else Prof["RingR"])
    return ("r", 40.0)


def SurfacePoints(shape, step=0.8):
    """Points on a shape's surface, no two triangle samples farther apart than about step."""
    import numpy as np
    pts, tris = shape.tessellate(0.05)
    P = np.array([(p.x, p.y, p.z) for p in pts])
    out = [P]
    for i, j, k in tris:
        a, b, c = P[i], P[j], P[k]
        n = int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)) / step))
        if n <= 1:
            continue
        for s in range(n + 1):
            for t in range(n + 1 - s):
                out.append((a + (b - a) * s / n + (c - a) * t / n)[None, :])
    return np.concatenate(out)


def ProfileCheck(rep, name, shape, gap):
    """Clearance of a part to the published Gripper-B profile, sampled on its surface."""
    worst, unknown = None, {}
    for x, y, z in SurfacePoints(shape):
        kind, val = HeadBound(x, y, z)
        if kind == "?":
            unknown[val] = unknown.get(val, 0) + 1
            continue
        clr = (math.hypot(x, y) - val) if kind == "r" else (LocalOf(x, y, z)[0] - val)
        if worst is None or clr < worst[0]:
            worst = (clr, kind, val, LocalOf(x, y, z))
    if worst is not None:
        c, kind, val, (u, v, w) = worst
        rep.Check(c >= gap, "%-10s least clearance to the published head profile %.1f (>= %.1f) at u %.1f v %.1f "
                  "F%+.1f, against %s %.1f" % (name, c, gap, u, v, w - FOff,
                                               "radius" if kind == "r" else "the 121 deg strip's reach", val))
    groups = {}
    for band, n in unknown.items():
        key, _, az = band.partition(" at ")
        g = groups.setdefault(key, [0, [], 0])
        g[0] += n
        if az:
            g[1].append(float(az.split()[0]))
    for key, (n, azs, _) in sorted(groups.items()):
        rep.Owed("%-10s %d surface samples where the published profile gives no radius: %s%s (see Owed "
                 "below)" % (name, n, key, " at %.0f..%.0f deg" % (min(azs), max(azs)) if azs else ""))
    return worst, unknown


def ZoneChecks(rep, name, shape, isHeadMounted=True):
    rMax, floor = C("SensorR") - H["ZoneMargin"], C("SensorAboveP") + H["ZoneMargin"]
    r = max(math.hypot(p[0], p[1]) for p in SurfacePoints(shape, 2.0))
    w0 = shape.BoundBox.ZMin - P0
    rep.Check(r <= rMax and w0 >= floor, "%-10s r %.2f (<= %.2f), lowest P%+.2f (floor P%+.2f, F%+.2f)" % (
        name, r, rMax, w0, floor, floor - FOff))
    azs = [math.degrees(math.atan2(p[1], p[0])) % 360.0 for p in SurfacePoints(shape, 2.0) if p[2] <= 0.0]
    if azs:
        lo, hi = C("FreeSector")
        rep.Check(lo <= min(azs) and max(azs) <= hi, "%-10s azimuth %.1f..%.1f inside the free sector %.0f..%.0f "
                  "(below the head top)" % (name, min(azs), max(azs), lo, hi))
    return r


def GateWarning(rep, named):
    tiers = Hd["EnvB"]()
    out = []
    for name, s in named:
        top = min(s.BoundBox.ZMax, 0.0)
        bot = s.BoundBox.ZMin
        if bot >= 0.0:
            out.append("%s (above the head top)" % name)
            continue
        r = max(math.hypot(p[0], p[1]) for p in SurfacePoints(s, 2.0) if p[2] <= 0.0)
        if Hd["LeastRadius"](tiers, bot, top) < r - 1e-6:
            out.append("%s (r %.1f)" % (name, r))
        if s.BoundBox.ZMax > 0.0:
            out.append("%s above the head top (mast tier r %.0f)" % (name, Hd["SL"]["HeadMastR"]))
    if out:
        rep.Warning("outside the gate's checked envelope (below the head top it covers the sensor zone since #341; "
                    "above it the mast tier is a placeholder until #385): " + ", ".join(out))


# ---------------------------------------------------------------- optics and heat
def Glint():
    """Specular spot of the diffuser's centre on a flat glossy target at the standoff, and the reading offset."""
    e = LF.Point(0, 0, LF.cE)
    oc = (C("AxisR"), 0.0, C("OpticalCentre"))
    zt = LF.Target[2]
    hc, he = oc[2] - zt, e[2] - zt
    k = hc / (hc + he)
    g = (oc[0] + (e[0] - oc[0]) * k, oc[1] + (e[1] - oc[1]) * k)
    off = math.hypot(g[0] - oc[0], g[1] - oc[1])
    return dict(E=e, Spot=g, Offset=off, Dir=((g[0] - oc[0]) / off, (g[1] - oc[1]) / off), Hc=hc, He=he)


def ToMachine(du, dv):
    """A local plan offset as a machine (dX, dY) offset."""
    t = math.radians(A)
    x, y = du * math.cos(t) - dv * math.sin(t), du * math.sin(t) + dv * math.cos(t)
    return -x, y


def Irradiance():
    """Relative irradiance over the field from a Lambertian source at the diffuser, aimed by the tilt."""
    e = LF.Point(0, 0, LF.cE)
    n0, n1 = LF.Point(0, 0, 0), LF.Point(0, 0, -1)
    n = (n1[0] - n0[0], n1[1] - n0[1], n1[2] - n0[2])
    zt, f = LF.Target[2], H["FieldHalf"]
    vals = {}
    for i in range(-10, 11):
        for j in range(-10, 11):
            p = (C("AxisR") + f * i / 10, f * j / 10, zt)
            d = (p[0] - e[0], p[1] - e[1], p[2] - e[2])
            L = math.sqrt(sum(c * c for c in d))
            ce = sum(a * b for a, b in zip(d, n)) / L
            ci = -d[2] / L
            vals[(i, j)] = max(ce, 0) * ci / (L * L)
    m = max(vals.values())
    return {k: v / m for k, v in vals.items()}


def Thermal(plate, star):
    """Steady plate temperature with natural convection and radiation from the exposed plate and star, no credit for
    conduction into the printed arm; the time constant from the plate's and star's heat capacity."""
    sigma = 5.67e-8
    a0, a1 = H["PlateA"]
    b0, b1 = H["PlateB"]
    t = H["PlateT"]
    (fa0, fa1), fh = H["Flange"]
    land = (H["ArmA"][1] - H["ArmA"][0]) * (H["ArmB"][1] - H["ArmB"][0])
    plateA = (a1 - a0) * (b1 - b0)
    # underside (the star covers part of it but exposes its own face), the top less the arm's land, the flange's
    # outer face, its inner face beside the land and above the land block, the edges and the star's rim
    split = max(fa0, H["ArmA"][1])
    flangeIn = (fa1 - split) * (fh - t) + (split - fa0) * max(fh - t - H["ArmBlock"], 0.0)
    exposed = plateA + (plateA - land) + (fa1 - fa0) * fh + flangeIn + 2 * (a1 - a0 + b1 - b0 + 2 * fh) * t \
        + math.pi * H["StarD"] * H["StarT"]
    starA = math.pi * (H["StarD"] / 2) ** 2
    exposed *= 1e-6
    L = 0.020
    rows = []
    for eps in H["Emissivity"]:
        for q in H["LedPower"]:
            dT = 30.0
            for _ in range(50):
                hc = 1.32 * (dT / L) ** 0.25 * 0.8          # small plate, mixed orientations: 0.8 x the vertical-plate
                tm = H["Ambient"] + 273.15 + dT / 2         # laminar value 1.32 (dT / L)^0.25
                hr = 4 * eps * sigma * tm ** 3
                dT = q / ((hc + hr) * exposed)
            tape = H["TapeT"] * 1e-3 / (H["TapeK"] * starA * 1e-6)
            rows.append((eps, q, hc, hr, 1 / ((hc + hr) * exposed), H["Ambient"] + dT,
                         H["Ambient"] + dT + q * (tape + H["RDiel"] + H["RjSp"])))
    cap = (plate.Volume + star.Volume) * 1e-9 * 2700 * 896
    return dict(Exposed=exposed * 1e6, Rows=rows, Heat=cap, Tape=H["TapeT"] * 1e-3 / (H["TapeK"] * starA * 1e-6))


def RayClear(p, q, solids):
    """True if the segment p..q (local points) misses every solid."""
    a, b = V(p[0], p[1], P0 + p[2]), V(q[0], q[1], P0 + q[2])
    line = Part.makeLine(a, b)
    for s in solids:
        if line.common(s).Length > 1e-6:
            return False
    return True


# ---------------------------------------------------------------- sketch
Tol = dict(blue="#4477AA", cyan="#66CCEE", green="#228833", yellow="#CCBB44", red="#EE6677", purple="#AA3377",
           grey="#BBBBBB", black="#000000")


def Sketch(path, local, gl, irr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Circle

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 8), gridspec_kw=dict(width_ratios=(1.05, 1)))
    # plan, local frame (u right, v up)
    colors = {"Holder": Tol["blue"], "HeatPlate": Tol["grey"], "Star": Tol["yellow"], "Cap": Tol["yellow"],
              "Lens": Tol["purple"], "Board": Tol["green"], "Bridge": Tol["cyan"], "Connector": Tol["red"]}
    for name in ("Bridge", "Holder", "Board", "Lens", "HeatPlate", "Star", "Cap", "Connector"):
        s = local[name]
        pts, tris = s.tessellate(0.2)
        for i, j, k in tris:
            ax1.add_patch(Polygon([(pts[m].x, pts[m].y) for m in (i, j, k)], closed=True, fc=colors[name],
                                  ec="none", alpha=0.25))
    labels = {"Bridge": (66, 24, "B0278 bridge"), "Holder": (52, -4, "holder spine"), "Board": (88, 8, "B0262 board"),
              "Lens": (88, 1, "M12 lens"), "HeatPlate": (88, -33, "heat plate"), "Star": (88, -26, "16 mm star"),
              "Cap": (88, -19, "diffuser cap"), "Connector": (52, -40, "connector")}
    for name, (lx, ly, text) in labels.items():
        bb = local[name].BoundBox
        at = (H["SpineU"][0] + 1.5, -5.0) if name == "Holder" else ((bb.XMin + bb.XMax) / 2, (bb.YMin + bb.YMax) / 2)
        ax1.annotate(text, at, (lx, ly), fontsize=7,
                     color=colors[name], arrowprops=dict(arrowstyle="-", color=colors[name], lw=0.5))
    th = [math.radians(t) for t in range(-40, 41)]
    R = C("SensorR")
    ax1.plot([R * math.cos(t) for t in th], [R * math.sin(t) for t in th], color=Tol["red"], lw=1)
    ax1.text(R * math.cos(math.radians(14)) - 9, R * math.sin(math.radians(14)), "zone r %.1f" % R,
             color=Tol["red"], fontsize=8)
    for a in C("FreeSector"):
        t = math.radians(a - A)
        ax1.plot([0, 92 * math.cos(t)], [0, 92 * math.sin(t)], color=Tol["grey"], lw=0.8, ls="--")
    sh = Prof["StripHalf"]
    ax1.plot([40, 92], [sh, sh], color=Tol["grey"], lw=0.6, ls=":")
    ax1.plot([40, 92], [-sh, -sh], color=Tol["grey"], lw=0.6, ls=":")
    ax1.add_patch(Circle((C("AxisR"), 0), H["FieldHalf"], fill=False, ec=Tol["black"], lw=0.5, ls=":"))
    ax1.plot(*gl["Spot"], marker="x", color=Tol["red"], ms=9)
    ax1.annotate("glint %.1f from centre" % gl["Offset"], gl["Spot"], (gl["Spot"][0] + 6, gl["Spot"][1] - 14),
                 fontsize=8, color=Tol["red"], arrowprops=dict(arrowstyle="-", color=Tol["red"], lw=0.6))
    tag = (C("AxisR") - gl["Dir"][0] * H["ReadOffset"], -gl["Dir"][1] * H["ReadOffset"])
    tl = H["TagHalf"]
    ax1.add_patch(Polygon([(tag[0] - tl, tag[1] - tl), (tag[0] + tl, tag[1] - tl), (tag[0] + tl, tag[1] + tl),
                           (tag[0] - tl, tag[1] + tl)], closed=True, fill=False, ec=Tol["green"], lw=1.2))
    ax1.text(tag[0] + tl + 1, tag[1] + tl, "tag at the reading offset", fontsize=8, color=Tol["green"])
    ax1.set_xlim(40, 100)
    ax1.set_ylim(-46, 30)
    ax1.set_aspect("equal")
    ax1.set_xlabel("u, along CAD %.0f deg from the head axis (mm)" % A)
    ax1.set_ylabel("v, across (+ toward higher azimuth) (mm)")
    ax1.set_title("Plan (looking down). Field circle: +-%.1f at %.0f below the optical centre" % (
        H["FieldHalf"], H["Standoff"]), fontsize=10)
    # section through the optical axis and the LED, s along the LED -> camera direction
    o = (LF.Plan[0], LF.Plan[1])

    def S(u, v):
        return (u - o[0]) * LF.d[0] + (v - o[1]) * LF.d[1]

    for name in ("Holder", "HeatPlate", "Star", "Cap", "Lens", "Board"):
        sec = local[name].slice(V(LF.e[0], LF.e[1], 0), o[0] * LF.e[0] + o[1] * LF.e[1])
        for wire in sec:
            pts = [p for p in wire.discretize(Deflection=0.05)]
            ax2.fill([S(p.x, p.y) for p in pts], [p.z - P0 for p in pts], color=colors[name], alpha=0.5, lw=0)
    e, zt = gl["E"], LF.Target[2]
    oc = (C("AxisR"), 0.0, C("OpticalCentre"))
    sx = S(*gl["Spot"])
    ax2.plot([S(e[0], e[1]), sx, S(oc[0], oc[1])], [e[2], zt, oc[2]], color=Tol["red"], lw=1)
    ax2.plot([S(e[0], e[1]), S(LF.Target[0], LF.Target[1])], [e[2], zt], color=Tol["yellow"], lw=1, ls="--")
    sc = S(oc[0], oc[1])
    ax2.plot([sc - H["FieldHalf"], sc + H["FieldHalf"]], [zt, zt], color=Tol["black"], lw=2)
    ax2.plot([sc, sc - H["FieldHalf"]], [oc[2], zt], color=Tol["purple"], lw=0.6, ls=":")
    ax2.plot([sc, sc + H["FieldHalf"]], [oc[2], zt], color=Tol["purple"], lw=0.6, ls=":")
    ax2.axhline(C("SensorAboveP"), color=Tol["red"], lw=0.8, ls="--")
    ax2.text(-30, C("SensorAboveP") + 1, "zone floor P+%.1f" % C("SensorAboveP"), color=Tol["red"], fontsize=8)
    ax2.axhline(0.0, color=Tol["grey"], lw=0.8)
    ax2.text(-30, 1, "pad bottom P", color=Tol["grey"], fontsize=8)
    ax2.text(sx + 1, zt + 2, "glint %.1f off centre" % gl["Offset"], color=Tol["red"], fontsize=8)
    ax2.text(S(e[0], e[1]) - 14, e[2] - 9, "tilt %.1f deg\naim at the target" % math.degrees(LF.t),
             color=Tol["black"], fontsize=8)
    lo = min(irr.values())
    ax2.text(sc - H["FieldHalf"], zt - 6, "irradiance over the field: %.0f%% to 100%%" % (100 * lo), fontsize=8)
    ax2.set_xlim(-32, 45)
    ax2.set_ylim(zt - 10, 75)
    ax2.set_aspect("equal")
    ax2.set_xlabel("along the LED -> camera line (mm, 0 at the star centre)")
    ax2.set_ylabel("height above the pad bottom P (mm)")
    ax2.set_title("Section through the LED and the optical axis", fontsize=10)
    fig.suptitle("%s: camera holder and amber light, CAD %.0f deg (camera) and %.0f deg (light)" % (
        Stem, A, A + H["LedOffsetDeg"]), fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------- DXF
def PlateDxf(path):
    """Flat pattern of the heat plate: the plate, the flange's tab beyond its outer edge (outside height less the
    bend deduction) and the two bend reliefs, as an R12 DXF on layer CUT (tools/check_dxf.py reads it back)."""
    a0, a1 = H["PlateA"]
    b0, b1 = H["PlateB"]
    (fa0, fa1), fh = H["Flange"]
    rw, rd = H["Relief"]
    tab = fh - H["BendDeduction"]
    w, h = a1 - a0, b1 - b0 + tab
    pts = [(a0, b0), (a1, b0), (a1, b1), (fa1 + rw, b1), (fa1 + rw, b1 - rd), (fa1, b1 - rd), (fa1, b1 + tab),
           (fa0, b1 + tab), (fa0, b1 - rd), (fa0 - rw, b1 - rd), (fa0 - rw, b1), (a0, b1)]
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4",
           "9", "$EXTMIN", "10", "0.0", "20", "0.0", "30", "0.0",
           "9", "$EXTMAX", "10", "%.4f" % w, "20", "%.4f" % h, "30", "0.0",
           "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES",
           "0", "POLYLINE", "8", "CUT", "66", "1", "10", "0.0", "20", "0.0", "30", "0.0", "70", "1"]
    for x, y in pts:
        out += ["0", "VERTEX", "8", "CUT", "10", "%.4f" % (x - a0), "20", "%.4f" % (y - b0), "30", "0.0"]
    out += ["0", "SEQEND", "8", "CUT"]
    for a, b in H["PlateScrews"]:
        out += ["0", "CIRCLE", "8", "CUT", "10", "%.4f" % (a - a0), "20", "%.4f" % (b - b0), "30", "0.0",
                "40", "%.4f" % (H["ScrewHole"] / 2)]
    out += ["0", "ENDSEC", "0", "EOF"]
    open(path, "w", encoding="ascii", newline="\n").write("\n".join(out) + "\n")


# ---------------------------------------------------------------- main
def Main():
    rep = Report()
    rep("Head camera holder and amber light (issue 346): checks")
    rep("Tags: MEAS measured or decided by the owner or a lead, LIST vendor listing, DERIV derived, ASSUMED not "
        "measured, INTERFACE chosen here. OWED: needs a measurement or a check this generator cannot make")
    rep("Head interface read from %s: camera at CAD %.1f deg, r %.1f, lens front P%+.1f (F%+.1f), board to lens "
        "front %.1f (%s)" % (os.path.relpath(HeadSource, Root).replace(os.sep, "/") if HeadSource.startswith(Root) else
                             HeadSource, A, C("AxisR"), C("LensFront"),
                             C("LensFront") - FOff, C("LensH"), Cam["LensH"][1]))
    rep("")
    if not rep.Check(abs(A - 121.0) < 1e-6, "the head interface puts the camera at CAD 121 deg (#369, PR #371)") or \
            not rep.Check(H["LedOffsetDeg"] < 0, "the light is on the -v side (CAD %.0f deg), the side the arm, wing, tie "
                          "bars and connector are laid out for" % (A + H["LedOffsetDeg"])):
        print("\n".join(rep.Lines))
        sys.exit(1)
    rep("Inputs")
    for name, value, tag, note in Inputs:
        rep("  %-13s %-22s %-9s %s" % (name, value if not isinstance(value, float) else "%.2f" % value, tag, note))
    rep("  Head profile (%s): %s" % (ProfNote, ", ".join("%s %s" % kv for kv in Prof.items())))
    rep("")

    holder, info = Holder()
    lights = LightParts()
    cams = CameraBodies()
    cables = Cables()
    local = dict(Holder=holder, **lights, **cams, **cables)
    head = {k: Rot(s) for k, s in local.items()}

    rep("Pose")
    lazm = A + H["LedOffsetDeg"]
    rep("  light at CAD %.1f deg, r %.1f: local u %.2f v %.2f, %.2f from the optical axis in plan; machine X %+.1f Y "
        "%+.1f from the head axis" % (lazm, H["LedR"], LF.Plan[0], LF.Plan[1],
                                       math.hypot(LF.Plan[0] - C("AxisR"), LF.Plan[1]),
                                       -H["LedR"] * math.cos(math.radians(lazm)),
                                       H["LedR"] * math.sin(math.radians(lazm))))
    gl = Glint()
    e = gl["E"]
    rep("  star's emitting face P%+.1f at its centre; diffuser face (the effective source) P%+.2f; tilt %.2f deg, "
        "aimed at the target %.0f below the optical centre (P%+.1f)" % (H["StarW"], e[2], math.degrees(LF.t),
                                                                      H["Standoff"], LF.Target[2]))
    rep("  foot P%+.1f..P%+.1f (F%+.1f..F%+.1f); board's lens face P%+.1f; spine u %.0f..%.0f up to P%+.1f "
        "(%.0f above the head top)" % (info["FootW"][0], info["FootW"][1], info["FootW"][0] - FOff,
                                       info["FootW"][1] - FOff, PcbW, H["SpineU"][0], H["SpineU"][1],
                                       info["TopW"], H["AdapterH"]))
    rep("")

    rep("Sensor zone (r %.1f, above P%+.1f; docs/head/INTERFACE.md section 13) and free sector" % (
        C("SensorR"), C("SensorAboveP")))
    for name in ("Holder", "HeatPlate", "ScrewHeads", "Star", "LedChip", "Cap", "Pigtail", "Connector", "Lens",
                 "Board", "BoardBackParts", "Bridge"):
        ZoneChecks(rep, name, head[name])
    rep.Check(max(math.hypot(p[0], p[1]) for p in SurfacePoints(head["LedCable"], 2.0)) <= C("SensorR")
              - H["ZoneMargin"], "LedCable inside the zone radius up to its exit above the head top")
    camLed = dict(Hd["CameraParts"](A))["CamLed"]
    for name in ("HeatPlate", "ScrewHeads", "Star", "LedChip", "Tape", "Cap"):
        out = head[name].cut(camLed).Volume
        rep.Check(out < 1e-3, "%-10s inside the head interface's light envelope CamLed (LedPlan, LedAboveP; volume "
                              "outside %.4f)" % (name, out))
    rep("")

    rep("Head clearance against the published Gripper-B profile and the head lead's sector profile (sampled every "
        "0.8 on the surfaces)")
    for name in ("Holder", "HeatPlate", "ScrewHeads", "Star", "Cap", "Pigtail", "Connector", "LedCable"):
        ProfileCheck(rep, name, head[name], 0.5 if name in ("Pigtail", "LedCable") else H["HeadGap"])
    GateWarning(rep, [(n, head[n]) for n in ("Holder", "HeatPlate", "Cap", "Bridge", "Connector")])
    rep("")

    rep("Parts apart (least distance; 0 where they touch by design)")
    # Pairs that touch by design get an overlap check here and a distance check below on the parts that should not
    # touch (the holder without its posts and bosses, the plate away from the arm's land)
    touching = {("Holder", "Board"), ("Holder", "Bridge"), ("Holder", "HeatPlate"), ("Star", "Tape"),
                ("Tape", "HeatPlate"), ("Star", "Cap"), ("Star", "LedChip"), ("Board", "Lens"),
                ("Board", "BoardBackParts"), ("Holder", "Pigtail"), ("Holder", "LedCable"),
                ("Star", "Pigtail"), ("HeatPlate", "Pigtail"), ("LedChip", "Cap"), ("Cap", "Pigtail"),
                ("HeatPlate", "Star"), ("HeatPlate", "ScrewHeads"), ("Holder", "ScrewHeads")}
    joined = {("Connector", "Pigtail"), ("Connector", "LedCable")}   # the wires end in the connector
    names = ["Holder", "HeatPlate", "ScrewHeads", "Tape", "Star", "LedChip", "Cap", "Lens", "Board",
             "BoardBackParts", "Bridge", "Connector", "Pigtail", "LedCable"]
    gaps = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (a, b) in joined or (b, a) in joined:
                continue
            ov = local[a].common(local[b]).Volume
            touch = (a, b) in touching or (b, a) in touching
            if touch:
                rep.Check(ov < 0.05, "%s and %s touch without overlap (common volume %.3f)" % (a, b, ov))
                continue
            d = local[a].distToShape(local[b])[0]
            gaps[(a, b)] = d
            need = 0.5 if "Pigtail" not in (a, b) and "LedCable" not in (a, b) else 0.0
            if d < 15.0:
                rep.Check(ov < 1e-6 and d >= need - 1e-6, "%s to %s: %.2f (>= %.1f)" % (a, b, d, need))
    body, _ = Holder(contacts=False)
    for b in ("Board", "BoardBackParts", "Bridge", "Lens"):
        d = body.distToShape(local[b])[0]
        rep.Check(d >= 0.5 - 1e-6, "holder without its posts and bosses to %s: %.2f (>= 0.5)" % (b, d))
    a0, a1 = H["ArmA"]
    b0, b1 = H["ArmB"]
    c2 = H["StarT"] + H["TapeT"]
    landCut = LF.Prism(Rect(a0 - 1, a1 + 1, b0 - 1, b1 + 0.7), c2 - 1, c2 + H["PlateT"] + 0.01)
    free = local["HeatPlate"].cut(landCut)
    d = free.distToShape(holder)[0]
    rep.Check(d >= 0.5 - 1e-6, "heat plate away from the arm's land (its flange included) to the holder: %.2f "
              "(>= 0.5)" % d)
    armUncut = Arm(holes=False).common(BoxL(H["SpineU"][0], 300, -300, 300, -50, 300))
    dI, depth = H["InsertHole"]
    cTop = H["StarT"] + H["TapeT"] + H["PlateT"]
    for a, b in H["PlateScrews"]:
        grown = LF.Disc(dI / 2 + H["InsertWall"], cTop + 0.01, cTop + depth, a, b)
        out = grown.cut(armUncut).Volume
        rep.Check(out < 1e-3, "insert hole at a %.1f b %.1f keeps %.1f of wall in the arm (volume outside %.4f)" % (
            a, b, H["InsertWall"], out))
    star2lens = local["Star"].distToShape(local["Lens"])[0]
    rep("  the 16 mm star clears the lens by %.2f (head lead's estimate 1.75 untilted; a 20 mm star would leave "
        "%.2f)" % (star2lens, star2lens - 2.0))
    rep("")

    rep("Light")
    rep("  glint on a flat glossy target: %.2f from the image centre toward the light (camera %.1f and source %.1f "
        "above the target); machine dX %+.1f dY %+.1f" % (gl["Offset"], gl["Hc"], gl["He"],
                                                        *ToMachine(gl["Spot"][0] - C("AxisR"), gl["Spot"][1])))
    tagc = (-gl["Dir"][0] * H["ReadOffset"], -gl["Dir"][1] * H["ReadOffset"])
    near = H["ReadOffset"] - H["TagHalf"]
    patch = H["GlareFrac"] * H["CapOD"] / 2
    rep.Check(H["ReadOffset"] + H["TagHalf"] <= H["FieldHalf"] and near + gl["Offset"] - patch > 0,
              "reading offset: tag centre %.1f off centre on the far side spans %.1f..%.1f from the centre, inside "
              "the +-%.1f field; its near edge is %.1f from the glint's centre and %.1f clear of the glare patch "
              "(radius %.2f, half the diffuser's width)" % (H["ReadOffset"], near, H["ReadOffset"] + H["TagHalf"],
                                                           H["FieldHalf"], near + gl["Offset"],
                                                           near + gl["Offset"] - patch, patch))
    rep("  the tag's offset from the image centre in machine axes: dX %+.1f dY %+.1f (a constant of the reading "
        "poses, #240)" % ToMachine(*tagc))
    irr = Irradiance()
    lo = min(irr.values())
    rep("  irradiance over the +-%.1f field (Lambertian source at the diffuser, cos at the target, 1/d^2): least "
        "%.0f%% of the brightest, corners %s" % (H["FieldHalf"], 100 * lo,
                                                 ", ".join("%.0f%%" % (100 * irr[k]) for k in
                                                           ((-10, -10), (10, -10), (10, 10), (-10, 10)))))
    blockers = [local[n] for n in ("Holder", "Lens", "Board", "HeatPlate", "Star", "ScrewHeads")]
    f = H["FieldHalf"]
    fieldPts = [(C("AxisR") + f * i, f * j, LF.Target[2]) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    rep.Check(all(RayClear(e, p, blockers) for p in fieldPts), "light reaches the field's corners, edges and centre "
              "past the lens, board, holder and plate")
    lw = C("LensW") / 2
    lensPts = [(C("AxisR") + du, dv, C("LensFront") - 0.01) for du in (-lw, 0, lw) for dv in (-lw, 0, lw)]
    view = [local[n] for n in ("Cap", "Star", "HeatPlate", "Holder", "LedChip", "ScrewHeads", "Pigtail")]
    rep.Check(all(RayClear(p, q, view) for p in lensPts for q in fieldPts), "the camera sees the whole field past the "
              "light, its plate and the holder (rays from the lens front's corners to the field's)")
    rep("")

    rep("Heat path: star on thermal tape on the 5052 plate and its flange, plate screwed to the printed arm")
    th = Thermal(local["HeatPlate"], local["Star"])
    rep("  exposed area %.0f mm^2 (plate underside and star face, plate top less the arm's land, flange, edges, star "
        "rim); tape %.1f K/W, MCPCB dielectric %.1f K/W, junction to solder point %.1f K/W; heat capacity %.2f J/K" % (
            th["Exposed"], th["Tape"], H["RDiel"], H["RjSp"], th["Heat"]))
    rep("  steady state, no credit for conduction into the arm (h_conv = 0.8 x 1.32 (dT/L)^0.25, L 20 mm; "
        "h_rad = 4 eps sigma T^3):")
    for eps, q, hc, hr, Rt, tp, tj in th["Rows"]:
        rep("    eps %.2f, %.1f W: h %.1f + %.1f W/m^2K, %.0f K/W, plate %.0f C, junction %.0f C" % (
            eps, q, hc, hr, Rt, tp, tj))
    taus = [r[4] * th["Heat"] for r in th["Rows"]]
    rep("  time constant %.0f to %.0f s; a 10 s exposure at %.1f W warms the plate about %.1f K" % (
        min(taus), max(taus), max(H["LedPower"]), max(H["LedPower"]) * 10 / th["Heat"]))
    for eps, label in zip(H["Emissivity"], ("black", "bare (mill finish)")):
        row = [r for r in th["Rows"] if r[0] == eps and abs(r[1] - H["DesignPower"]) < 1e-9][0]
        rep.Check(row[5] <= H["ArmLimit"], "%s plate at the %.1f W continuous design point (light left on, no "
                  "auto-off, #373) stays at or below %.0f C under the ASA arm: %.0f C, junction %.0f C" % (
                      label, H["DesignPower"], H["ArmLimit"], row[5], row[6]))
    hot = [r for r in th["Rows"] if r[1] > H["DesignPower"]]
    for eps, q, hc, hr, Rt, tp, tj in hot:
        if tp > H["ArmLimit"]:
            tau = Rt * th["Heat"]
            ton = -tau * math.log(1 - (H["ArmLimit"] - H["Ambient"]) / (tp - H["Ambient"]))
            rep("  note: at %.1f W (eps %.2f) the plate passes %.0f C after %.0f s on; above the design point, for "
                "exposures only, and nothing enforces on-time" % (q, eps, H["ArmLimit"], ton))
    rep("")

    rep("Print and cut")
    pose = Rot(holder, 0.0)   # local frame as built
    pr = pose.copy()
    pr.translate(V(-H["SpineU"][0], 0, -P0))
    # print pose: spine's inner face on the bed: z = u - 61, x = v, y = w
    pm = FreeCAD.Matrix(0, 1, 0, 0,
                        0, 0, 1, 0,
                        1, 0, 0, 0,
                        0, 0, 0, 1)
    printed = pr.transformGeometry(pm)
    bb = printed.optimalBoundingBox()
    printed.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
    bb = printed.optimalBoundingBox()
    zmin = min(v.Z for v in printed.Vertexes)
    bedFace = max((f for f in printed.Faces if f.Surface.isPlanar() and
                   all(abs(v.Z) < 1e-4 for v in f.Vertexes)), key=lambda f: f.Area, default=None)
    rep.Check(bedFace is not None and bedFace.Area > 2000.0 and zmin > -1e-4,
              "holder lies on the spine's inner face (%.0f mm^2 on the bed, nothing below it)" % (
                  bedFace.Area if bedFace is not None else 0.0))
    rep.Check(max(bb.XLength, bb.YLength) <= H["PrintBed"] and bb.ZLength <= H["PrintBed"],
              "holder prints in %.1f x %.1f x %.1f on the %.0f bed (supports under the foot's posts and the arm)" % (
                  bb.XLength, bb.YLength, bb.ZLength, H["PrintBed"]))
    rep.Check(holder.isValid() and len(holder.Solids) == 1, "holder is one valid solid (volume %.1f cm^3)" % (
        holder.Volume / 1000))
    a0, a1 = H["PlateA"]
    b0, b1 = H["PlateB"]
    t = H["PlateT"]
    (fa0, fa1), fh = H["Flange"]
    rw, rd = H["Relief"]
    plateFlat = Part.makeBox(a1 - a0, b1 - b0, t)
    plateFlat = plateFlat.fuse(Part.makeBox(fa1 - fa0, t, fh, V(fa0 - a0, b1 - b0 - t, 0))).removeSplitter()
    for r0 in (fa0 - rw, fa1):
        plateFlat = plateFlat.cut(Part.makeBox(rw, rd + 1, t + 2, V(r0 - a0, b1 - b0 - rd, -1)))
    for a, b in H["PlateScrews"]:
        plateFlat = plateFlat.cut(Part.makeCylinder(H["ScrewHole"] / 2, t + 2, V(a - a0, b - b0, -1)))
    rep.Check(plateFlat.isValid() and len(plateFlat.Solids) == 1, "heat plate is one valid solid")
    rep("  heat plate %.0f x %.0f x %.1f 5052-H32, a %.0f x %.0f flange bent up 90 deg on its outer edge, two %.1f "
        "holes; anodize or paint black. DXF flat pattern with a %.1f bend deduction (ASSUMED)" % (
            a1 - a0, b1 - b0, t, fa1 - fa0, fh, H["ScrewHole"], H["BendDeduction"]))
    capFlat = Part.makeCylinder(H["CapOD"] / 2, H["CapGap"] + H["CapWindow"]).cut(
        Part.makeCylinder(H["CapID"] / 2, H["CapGap"] + 1, V(0, 0, H["CapWindow"])))
    rep("  diffuser cap: window down on the bed, natural ASA, bonded to the star around the LED; its window is "
        "%.1f thick" % H["CapWindow"])
    rep("")

    rep("Owed")
    for t in ("our adapter on the Z carriage: the face the spine bolts to (here a vertical face at r %.0f, two M4 at "
              "v +-12, P%+.0f) and how far it lets the spine rise above the head top (%.0f): owner measurement" % (
                  H["SpineU"][0], H["AdapterHoles"][0][1], H["AdapterH"]),
              "B0262 drawing: hole pattern and its place relative to the lens, lens holder footprint, back parts "
              "height (4.0 here), board to lens front (%.0f here, %s in the head interface)" % (
                  C("LensH"), Cam["LensH"][1]),
              "B0278: hole pattern (32 square here) and which face carries its parts and USB socket",
              "the LED part: 16 mm star's pad positions (the cap must clear them), junction to solder point "
              "resistance, the current for about 10 lm (#373 caps it at %.1f W)" % H["DesignPower"],
              "the fit above the head top, where neither the published profile nor the head lead's voxel model "
              "reaches (the Z carriage and our adapter are not modelled). Below it the head lead's voxel fit of "
              "%s_assembly.step against the Gripper-B v33 model passed on this geometry (2026-12-05: no head "
              "material inside 10.2 of the holder or 12 of the other parts); repeat it after any geometry change"
              % Stem,
              "bench: glint, uniformity and the reading offset with a real tag (#240); the shadow at the library "
              "pile"):
        rep.Owed(t)
    rep("")
    rep("%d FAIL, %d WARN" % (rep.Bad, rep.Warn))

    text = "\n".join(rep.Lines) + "\n"
    print(text)
    if rep.Bad:
        print("checks failed: nothing written")
        sys.exit(1)

    os.makedirs(OutDir, exist_ok=True)
    open(os.path.join(OutDir, Stem + "_checks.txt"), "w", encoding="utf-8", newline="\n").write(text)
    printed.exportStep(os.path.join(OutDir, PartFiles["Holder"]))
    plateFlat.exportStep(os.path.join(OutDir, PartFiles["HeatPlate"] + ".step"))
    PlateDxf(os.path.join(OutDir, PartFiles["HeatPlate"] + ".dxf"))
    capFlat.exportStep(os.path.join(OutDir, PartFiles["Cap"]))
    env = Hd["EnvSolid"](Hd["EnvB"]())
    asm = dict(head)
    asm["GripperB_envelope_ref"] = env
    Part.makeCompound(list(asm.values())).exportStep(os.path.join(OutDir, Stem + "_assembly.step"))
    doc = FreeCAD.newDocument("CameraHolder")
    for name, s in asm.items():
        doc.addObject("Part::Feature", name).Shape = s
    doc.recompute()
    doc.saveAs(os.path.join(OutDir, Stem + ".FCStd"))
    Sketch(os.path.join(OutDir, Stem + "_sketch.png"), local, gl, irr)
    print("wrote %s" % OutDir)


Main()
