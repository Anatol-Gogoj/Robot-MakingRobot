# Proposed change to Wonjin's head ring 2-05 for the "lobe hold" mask (RMR issue 230).
#
# The mask is held by the head itself: three lobes on the ring at 0/120/240 deg carry the tangential
# Ø4 ball pairs of the kinematic coupling and a magnet flush with the ring face, 0.33 mm above a
# magnet on a boss in each mask ear. The cartridge stays held by the ring's six pick magnets on its
# steel plate. Stepped pushers release them in order (agreed with Wonjin, 2026-11-19): each pusher's
# lower step lands on the mask's push flange and pushes the mask FootStage1 down before its upper step
# reaches the cartridge plate and pushes the cartridge off. The pushers are Wonjin's two push rods, 180 deg
# apart, and each foot is an arc (FootArc wide) centred on its rod, so the load is spread and the push is
# not off-centre (owner, 2026-11-19).
#
# Each foot (2-11P) is its own part, so the head can be assembled as today: the rod goes down through the
# carriage, then the foot slides onto the rod's lower end from below, in place of the tip spacer 2-11 and
# the ball transfer. A Ø5.0 socket takes the rod's Ø4.8 shaft, a Ø3.0 hole its Ø2.8 stud; glue it. There is
# no set screw: the M2 pilot printed too small in SLA, the glued feet hold, and the rod may turn in its
# carriage (bench, 2026-11-23). The upper step has to reach the plate, which lies under the ring, so the
# ring gets an arc slot, open to its outside edge, for each foot. A pick magnet whose pocket the slot would
# cut into moves along the ring, away from the foot. The lobe at 240 deg limits the arc to about 20 deg.
#
# Lead-in saddles (2-13P, 2026-11-23). The ball pairs alone capture a mask ear only within about +-1 mm
# tangentially (a mask ball slides into its V only while the contact normal is steeper than the friction
# angle: d < 2.83 - 4 sin(atan mu), 1.0 mm at mu 0.5). Outside that a mask ball lands on a head ball, the mask
# hangs 1.17 mm low and rotated, and the lobe magnets are too far apart to pull it in (bench, 2026-11-23). A
# saddle glued over each lobe carries two fingers that hang beside the mask ear with chamfered inner faces:
# they steer the ear to within GuideClear of its seat before any ball touches, and keep that clearance once
# the balls are seated, so the kinematic coupling alone still sets the pose. A dry fit of the glued-on saddles worked (bench, 2026-11-23),
# so now the fingers are part of the ring (LeadInIntegrated). Each lobe then runs the full ring height and
# widens to the fingers' outer faces: the ring's back (z 9.75) is one flat plane and nothing in the head sits over
# the lobes, so the ring prints face up, back on the bed, fingers on top. Face up, the 0.6 mm floors of Wonjin's
# magnet pockets (pick and kc1) print as bridges; each gets a 0.2 mm membrane over its Ø2 knock-out hole so the
# first bridge layer is a full disc (poke it out to use the hole). With LeadInIntegrated False the script builds
# the face-down ring without fingers and the separate saddles 2-13P that fit such a ring already printed.
#
# Run with FreeCAD's console from this folder's parent repo root:
#   freecadcmd filter_mask/tools/build_head_proposal.py
# Needs the RMR repo (for tools/build_filter_cartridge.py); set RMR_REPO if it is not a sibling
# folder named Robot-MakingRobot. Reads Wonjin's assembly from assembly/RMR210_full_assembly_STEP.zip.
# Writes filter_mask/print/9_head_proposal/ and filter_mask/assembly/HeadProposal_LobeHold.FCStd.
# Frame: head axis at the origin, z = 0 at the ring face, angles from machine +X. Units mm.

import math
import os
import tempfile
import zipfile

import FreeCAD
import Import
import Mesh
import MeshPart
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
ShareRoot = os.path.dirname(os.path.dirname(Here))
RmrRepo = os.environ.get("RMR_REPO", os.path.join(os.path.dirname(ShareRoot), "Robot-MakingRobot"))

# ---- the mask, cartridge and coupling from the RMR generator (lobe hold variant)
GenPath = os.path.join(RmrRepo, "tools", "build_filter_cartridge.py")
Src = open(GenPath, encoding="utf-8").read()
Gen = {"__file__": GenPath}
exec(compile(Src[:Src.rindex("\nMain()")], "build_filter_cartridge.py", "exec"), Gen)
P, Build, Rotated, GeometryErrors = (Gen[n] for n in ("P", "Build", "Rotated", "GeometryErrors"))
if "BallPocket" not in Gen:
    raise SystemExit("%s has no BallPocket: point RMR_REPO at an RMR checkout with the seated ball pockets" % GenPath)
BallPocket = Gen["BallPocket"]
if "PushFlangeR" not in P:
    raise SystemExit("%s has no lobe hold push flange: point RMR_REPO at an RMR checkout that has it "
                     "(RMR issue 230)" % GenPath)

H = dict(
    LobeW=14.0,            # tangential width, as on the RMR pull tool
    LobeH=6.0,             # lobe height above the ring face (the ring is 9.76 thick)
    LobeOuterR=66.5,       # over the mask ear magnet at r 63.5
    LobeOverlap=0.6,       # lobe starts this far inside the ring's outer wall (r 56)
    PocketClear=0.2,       # magnet pocket radius over the magnet radius (0.1 needed a hammer on the bench)
    HeadBallSeatDeg=90.0,  # conical seat of the ring's ball pockets (the mask's are 120 deg, in the RMR generator)
    # stepped arc feet (reference)
    FootAngles=None,       # set from the push rods (41.14 / 221.14 deg in v33): each foot is centred on its rod
    FootArc=20.0,          # angular width of each foot; the lobe at 240 deg leaves about 20.6 next to rod B
    PickPocketR=3.2,       # pick magnet pocket radius in the ring (Ø6 magnet, Ø5.8 spacer), for moving one
    RodSocketClear=0.1,    # radial clearance of the foot's socket over the rod's Ø4.8 shaft and Ø2.8 stud
    TipNotch=(1.8, 57.2),  # foot cut back to r 57.2 over its last 1.8 deg (counter-clockwise end), full height: clears
                           # the leg at 60 deg, which reaches down to 1.45 above the face from r 57.5 and 50.2 deg
    TipR=(55.0, 58.3),     # lower step: on the mask's push flange, 0.5 outside the plate (r 54.5), 0.5 inside the flange edge
    ShoulderR=(52.5, 58.3),  # upper step: 2.0 mm onto the plate
    FootStage1=4.0,        # mask pushed this far before the upper step meets the plate (0.26 N left with 3 x 2)
    TipRetract=0.5,        # lower step above the ring face when retracted: nothing sticks out below the face
    SlotClear=0.3,         # ring slot clearance around the foot, radial and at each end
    SlotWallMin=0.8,       # ring material that must stay between a slot and a pick magnet pocket
    # lead-in saddles 2-13P, one per lobe (lobe frame: x radial, y tangential, z = 0 at the ring face)
    GuideClear=0.4,        # finger inner face to the mask ear side (ear 9 wide) once the balls are seated
    GuideOuterY=8.4,       # finger outer face; next to rod B's foot slot (ends near 231.5 deg) this leaves about 0.7 deg
    GuideR=(61.0, 66.5),   # fingers run beside the ear to its tip (and on under the back plate). They start 2.2 outside the
                           # push flange (r 58.8), which runs all the way round: a mask off radially by more than that at
                           # one ear would land its flange on that ear's finger tips
    GuideRadialChamfer=1.5,  # 45 deg on each finger's bottom inner (small r) edge: pushes such a flange inward instead
    GuideTipAboveMask=1.0,  # finger tips stay this far above the mask's bottom face: never below the mask they hold
    GuideAngle=30.0,       # chamfer face from vertical. When the head comes down on a mask lying on a pile, friction acts
                           # at the finger and under the mask (raised by the latch or stacked ear magnets). With the same
                           # mu at both, the face steers only while atan(mu) < (90 - GuideAngle) / 2: mu < 0.58 at 30 deg
                           # (it was 0.32 at 55 deg). Only the floating-mask case (mu < tan(90 - angle)) ignores the support
    BallCapture=1.0,       # tangential error the ball pairs still pull in (mu 0.5, from the formula above)
    MisSeat=1.17,          # how far a mask hangs low when a mask ball sits on a head ball: 4.0 - 2.83
    SaddleFit=0.15,        # glue gap to the lobe's sides and outer end (a printed lobe is not exact)
    SaddleRootGap=0.15,    # gap between the finger roots and the lobe's underside: the lip, not the fingers, sets the height
    SaddleRelief=0.6,      # 45 deg relief in each cheek's inner bottom corner for the lobe's elephant's foot (face-down print)
    SaddleBackT=1.5,       # back plate on the lobe's outer end (r 66.5); the fingers run on under it
    SaddleLipT=1.0,        # lip that rests on the lobe top (z 6): sets the finger height
    SaddleLipR0=62.0,      # lip from here out to the back plate
    LeadInIntegrated=True,  # fingers part of the ring (prints face up); False: face-down ring plus separate saddles 2-13P
    KnockOutMembrane=0.2,  # face up: membrane over each Ø2 knock-out hole at its pocket floor (one 0.2 layer)
    LeadInBackT=1.5,       # integrated: the lobe's outer end runs on this far past r 66.5 (the saddle's back plate)
)
EarAngles = (0.0, 120.0, 240.0)
Out = os.path.join(ShareRoot, "filter_mask", "print", "9_head_proposal")
RingNames = ("2-05P_Ring_v27_lobes_lead-in_balls_3x2mag_arc_slots_proposal_1pcs_N0.2_PETG_face-up",
             "2-05P_Ring_v27_lobes_balls_3x2mag_arc_slots_proposal_1pcs_N0.2_PETG")
RingName = RingNames[0] if H["LeadInIntegrated"] else RingNames[1]
FootName = "2-11P_Foot_20deg_arc_on_rod_2-12_LM4.0_proposal_2pcs_SLA_ClearV5"
SaddleName = "2-13P_LobeSaddle_ear_lead-in_30deg_proposal_3pcs_SLA_ClearV5"


def LoadAssembly():
    """Wonjin's v33 machine assembly; returns {label: shape} for solids."""
    z = os.path.join(ShareRoot, "assembly", "RMR210_full_assembly_STEP.zip")
    tmp = tempfile.mkdtemp(prefix="rmr210_")
    with zipfile.ZipFile(z) as f:
        name = [n for n in f.namelist() if n.lower().endswith(".step")][0]
        f.extract(name, tmp)
    doc = FreeCAD.newDocument("Asm")
    Import.insert(os.path.join(tmp, name), doc.Name)
    shapes = {}
    for o in doc.Objects:
        if hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.Solids and o.TypeId == "Part::Feature":
            shapes[o.Label] = o.Shape.copy()
    FreeCAD.closeDocument(doc.Name)
    return shapes


def HeadFrame(ring):
    """Origin on the ring axis at the ring face, from the ring's Ø86 bore and its lowest face."""
    cyl = [f for f in ring.Faces if f.Surface.TypeId == "Part::GeomCylinder" and abs(f.Surface.Radius - 43.0) < 0.05]
    if not cyl:
        raise RuntimeError("ring bore (r 43) not found")
    c = cyl[0].Surface.Center
    return V(c.x, c.y, ring.BoundBox.ZMin)


def Ang(shape):
    c = shape.BoundBox.Center
    return math.degrees(math.atan2(c.y, c.x)) % 360


def PickMoves(static):
    """Pick magnet sets (Magnet_hold_k_*, Spacer_hold_k) whose ring pocket a foot slot would cut into, and the
    angle each moves by: to the near side of the slot plus a wall of SlotWallMin."""
    c = H["SlotClear"]
    da = math.degrees(c / (H["ShoulderR"][0] - c))
    moves = {}
    for k in range(6):
        n = "Magnet_hold_%d_1" % k
        if n not in static:
            continue
        a = Ang(static[n])
        r = math.hypot(static[n].BoundBox.Center.x, static[n].BoundBox.Center.y)
        need = math.degrees((H["PickPocketR"] + H["SlotWallMin"]) / r)
        for f in H["FootAngles"]:
            d = (a - f + 180) % 360 - 180                 # signed angle from the foot's centre
            edge = H["FootArc"] / 2 + da
            if abs(d) < edge + need:
                target = (edge + need + 0.2) * (1 if d >= 0 else -1)
                moves[k] = target - d
    return moves


def Lobes(p, ring, moves, static, leadIn=None):
    """leadIn: the integrated lead-in (fingers and the widened lobe end) in the lobe frame, or None. With it the
    lobes run the ring's full height, so the ring prints face up with nothing overhanging."""
    rb = p["BallD"] / 2
    k = math.radians(p["ContactDeg"])
    half = (rb + p["MaskBallD"] / 2) * math.sin(k)
    zBallC = rb - p["BallProtrusion"]             # ball centre above the face (0.5)
    r0 = 56.0 - H["LobeOverlap"]
    lobeH = ring.BoundBox.ZMax if leadIn is not None else H["LobeH"]
    out = ring
    for a in EarAngles:
        lobe = Part.makeBox(H["LobeOuterR"] - r0, H["LobeW"], lobeH, V(r0, -H["LobeW"] / 2, 0))
        if leadIn is not None:
            lobe = lobe.fuse(leadIn)              # before the pockets: the lobe magnet pocket lies in the widened end
        out = out.fuse(Rotated(lobe, a))
    added = out.cut(ring)
    balls, mags = [], []
    for a in EarAngles:
        for off in (-half, half):
            # bore from the face, conical seat on top: 90 deg, so its contact normals match the coupling's 45 deg load
            # (and, if the ring prints face down, the seat is a self-supporting 45 deg overhang)
            pk = BallPocket(dict(p, BallSeatDeg=H["HeadBallSeatDeg"]), p["BallR"], off, zBallC, False, -0.01)
            out = out.cut(Rotated(pk, a))
            balls.append(Rotated(Part.makeSphere(rb, V(p["BallR"], off, zBallC)), a))
        pk = Part.makeCylinder(p["LobeMagD"] / 2 + H["PocketClear"], p["LobeMagT"] + 0.01, V(p["LobeMagR"], 0, -0.01))
        out = out.cut(Rotated(pk, a))
        mags.append(Rotated(Part.makeCylinder(p["LobeMagD"] / 2, p["LobeMagT"], V(p["LobeMagR"], 0, 0)), a))
    # pick magnet pockets that a slot would cut into move along the ring: fill the old pocket, cut a copy
    for k, d in moves.items():
        m = static["Magnet_hold_%d_1" % k].BoundBox.Center
        r = math.hypot(m.x, m.y)
        a = math.degrees(math.atan2(m.y, m.x))
        cyl = Rotated(Part.makeCylinder(H["PickPocketR"] + 0.4, 12, V(r, 0, -1)), a)
        void = cyl.cut(ring)
        fill = cyl.common(Part.makeCylinder(80, ring.BoundBox.ZMax, V(0, 0, 0)))
        out = out.fuse(fill)
        out = out.cut(Rotated(void, d))
    # an arc slot for each foot, open to the outside edge, through the full height
    slots = [Slot(a) for a in H["FootAngles"]]
    for s in slots:
        out = out.cut(s)
    out = out.removeSplitter()
    if leadIn is not None:
        out = out.fuse(Part.makeCompound(KnockOutMembranes(out))).removeSplitter()
    return out, added, balls, mags, slots


def PocketFloors(ring):
    """The magnet pocket floors that face the ring's back (+z) below its top: they print as bridges face up."""
    top = ring.BoundBox.ZMax
    return [f for f in ring.Faces if f.Surface.TypeId == "Part::GeomPlane" and f.normalAt(0, 0).z > 0.99
            and f.BoundBox.ZMax < top - 0.01]


def KnockOutMembranes(ring):
    """A KnockOutMembrane thick disc in each Ø2 hole through a pocket floor, flush with the floor."""
    t = H["KnockOutMembrane"]
    out = []
    for f in PocketFloors(ring):
        for e in f.Edges:
            if e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - 1.0) < 0.05 and e.isClosed():
                c = e.Curve.Center
                out.append(Part.makeCylinder(1.0 + 0.01, t, V(c.x, c.y, f.BoundBox.ZMin - t)))
    return out


def Sector(ri, ro, z0, z1, a0, a1):
    s = Part.makeCylinder(ro, z1 - z0, V(0, 0, z0), V(0, 0, 1), a1 - a0).cut(
        Part.makeCylinder(ri, z1 - z0, V(0, 0, z0), V(0, 0, 1), a1 - a0))
    s.rotate(V(0, 0, 0), V(0, 0, 1), a0)
    return s


def Slot(a):
    c = H["SlotClear"]
    r0 = H["ShoulderR"][0] - c
    da = math.degrees(c / r0)
    return Sector(r0, 80.0, -5.0, 40.0, a - H["FootArc"] / 2 - da, a + H["FootArc"] / 2 + da)


def Feet(depth, head):
    """Stepped arc feet, one per push rod, centred on it, retracted.

    Each foot replaces the rod's ball transfer and tip spacer (2-11): its upper step rises to the spacer's top,
    with a Ø8 boss (the spacer's diameter, so it runs in the ring's existing tip notch) round the rod. The foot is
    a separate part with a socket for the rod's lower end. Returns [(angle, lower step, upper step, foot, rod,
    side)]."""
    zTip = H["TipRetract"]
    zStep = zTip + depth + H["FootStage1"]
    out = []
    for a in H["FootAngles"]:
        side = min(("A", "B"), key=lambda s: abs((Ang(head["Spacer_" + s]) - a + 180) % 360 - 180))
        sp = head["Spacer_" + side].BoundBox
        rod = head["Rod_" + side]
        zTop = sp.ZMax                                  # the spacer's top: where the rod's collar sits today
        if zTop - zStep < 2.0:
            raise RuntimeError("the foot's upper step does not reach the rod")
        cx, cy = sp.Center.x, sp.Center.y
        # the rod's lower end: a stud, then the shaft; find where the stud ends
        z, z0 = rod.BoundBox.ZMin, rod.BoundBox.ZMin
        while not rod.isInside(V(cx + 2.0, cy, z), 1e-3, True) and z < zTop:
            z += 0.02
        studTop = z
        a0 = a - H["FootArc"] / 2
        tip = Sector(H["TipR"][0], H["TipR"][1], zTip, zStep, a0, a0 + H["FootArc"])
        sh = Sector(H["ShoulderR"][0], H["ShoulderR"][1], zStep, zTop, a0, a0 + H["FootArc"])
        boss = Part.makeCylinder(sp.XLength / 2, zTop - zStep, V(cx, cy, zStep))
        foot = tip.fuse(sh).fuse(boss)
        c = H["RodSocketClear"]
        shaft = Part.makeCylinder(2.4 + c, zTop - studTop + 1.0, V(cx, cy, studTop))
        stud = Part.makeCylinder(1.4 + c, studTop - z0 + 0.4, V(cx, cy, z0 - 0.3))
        nd, nr = H["TipNotch"]
        notch = Sector(nr, 80.0, zTip - 1.0, zTop + 1.0, a0 + H["FootArc"] - nd, a0 + H["FootArc"] + 1.0)
        foot = foot.cut(shaft).cut(stud).cut(notch).removeSplitter()
        out.append((a, tip, sh, foot, rod, side))
    return out


def Saddle(p, depth, frameTopDepth):
    """One lead-in saddle in the lobe frame of the lobe at 0 deg; returns (shape, numbers).

    Below the ring face: two fingers, one each side of the mask ear, GuideClear from it, with a straight inner face to
    zS and a GuideAngle chamfer to the tip, plus a 45 deg radial chamfer on the inner bottom edge. Above the face: a
    cheek on each side of the lobe, a back plate on its outer end and a lip on its top. The fingers hang from the
    cheeks and run on under the back plate, so each finger root is L-shaped."""
    t = math.tan(math.radians(H["GuideAngle"]))
    yIn = p["EarWidth"] / 2 + H["GuideClear"]
    zTip = -(depth - H["GuideTipAboveMask"])
    zEarTop = -frameTopDepth                         # ear top when the mask is seated
    zMis = zEarTop - H["MisSeat"]                    # ear top when a mask ball sits on a head ball
    # straight inner face down to zS, then the chamfer: half-width at zMis must be ear/2 + BallCapture
    zS = min(zMis + (p["EarWidth"] / 2 + H["BallCapture"] - yIn) / t, -H["SaddleRootGap"] - 0.2)
    yMouth = yIn + (zS - zTip) * t
    r0, r1 = H["GuideR"]
    y0 = H["LobeW"] / 2 + H["SaddleFit"]             # cheek inner face
    yo, g = H["GuideOuterY"], H["SaddleRootGap"]
    xB0 = r1 + H["SaddleFit"]                        # back plate inner face
    xB1 = xB0 + H["SaddleBackT"]
    zLip = H["LobeH"]                                # the lip rests on the lobe top
    if yMouth > yo - 0.5:
        raise RuntimeError("saddle finger tip land under 0.5 mm: mouth %.2f, outer %.2f" % (yMouth, yo))
    parts = []
    for s in (1, -1):
        prof = Part.Face(Part.makePolygon([V(0, s * yIn, -g), V(0, s * yo, -g), V(0, s * yo, zTip),
                                           V(0, s * yMouth, zTip), V(0, s * yIn, zS), V(0, s * yIn, -g)]))
        parts.append(prof.extrude(V(xB1 - r0, 0, 0)).translated(V(r0, 0, 0)))
        parts.append(Part.makeBox(xB0 - r0, yo - y0, zLip + g, V(r0, y0 if s > 0 else -yo, -g)))
    back = Part.makeBox(xB1 - xB0, 2 * yo, zLip + g + H["SaddleLipT"], V(xB0, -yo, -g))
    lip = Part.makeBox(xB0 - H["SaddleLipR0"], 2 * yo, H["SaddleLipT"], V(H["SaddleLipR0"], -yo, zLip))
    shape = parts[0]
    for x in parts[1:] + [back, lip]:
        shape = shape.fuse(x)
    c, e = H["GuideRadialChamfer"], H["SaddleRelief"]
    wedge = Part.Face(Part.makePolygon([V(r0 - 1, -10, zTip + c + 1), V(r0 + c + 1, -10, zTip - 1),
                                        V(r0 - 1, -10, zTip - 1), V(r0 - 1, -10, zTip + c + 1)]))
    shape = shape.cut(wedge.extrude(V(0, 20, 0)))
    for s in (1, -1):
        relief = Part.Face(Part.makePolygon([V(0, s * (y0 - 0.01), -g), V(0, s * (y0 + e), -g),
                                             V(0, s * (y0 - 0.01), -g + e + 0.01), V(0, s * (y0 - 0.01), -g)]))
        shape = shape.cut(relief.extrude(V(xB0 - r0 + 0.01, 0, 0)).translated(V(r0 - 0.01, 0, 0)))
    shape = shape.removeSplitter()
    nums = dict(zTip=zTip, zS=zS, yIn=yIn, yMouth=yMouth, zMis=zMis, zEarTop=zEarTop,
                radial=r0 + c - p["PushFlangeR"])
    return shape, nums


def LeadIn(p, depth, frameTopDepth, zTop):
    """The lead-in as part of the ring, in the lobe frame of the lobe at 0 deg; returns (shape, numbers).

    The saddle's fingers with the same faces, chamfers and clearances, hung straight from the ring face, under a block
    that widens the lobe's outer end to the fingers' outer faces (GuideR[0] to LobeOuterR + LeadInBackT, the ring's full
    height). No fit gaps, lip or relief: those only located a glued part."""
    t = math.tan(math.radians(H["GuideAngle"]))
    yIn = p["EarWidth"] / 2 + H["GuideClear"]
    zTip = -(depth - H["GuideTipAboveMask"])
    zEarTop = -frameTopDepth
    zMis = zEarTop - H["MisSeat"]
    zS = min(zMis + (p["EarWidth"] / 2 + H["BallCapture"] - yIn) / t, -0.2)
    yMouth = yIn + (zS - zTip) * t
    r0 = H["GuideR"][0]
    yo = H["GuideOuterY"]
    x1 = H["LobeOuterR"] + H["LeadInBackT"]
    if yMouth > yo - 0.5:
        raise RuntimeError("lead-in finger tip land under 0.5 mm: mouth %.2f, outer %.2f" % (yMouth, yo))
    shape = Part.makeBox(x1 - r0, 2 * yo, zTop, V(r0, -yo, 0))
    for s in (1, -1):                                  # each finger reaches 0.3 into the block: a solid fuse
        prof = Part.Face(Part.makePolygon([V(0, s * yIn, 0.3), V(0, s * yo, 0.3), V(0, s * yo, zTip),
                                           V(0, s * yMouth, zTip), V(0, s * yIn, zS), V(0, s * yIn, 0.3)]))
        shape = shape.fuse(prof.extrude(V(x1 - r0, 0, 0)).translated(V(r0, 0, 0)))
    c = H["GuideRadialChamfer"]
    wedge = Part.Face(Part.makePolygon([V(r0 - 1, -10, zTip + c + 1), V(r0 + c + 1, -10, zTip - 1),
                                        V(r0 - 1, -10, zTip - 1), V(r0 - 1, -10, zTip + c + 1)]))
    shape = shape.cut(wedge.extrude(V(0, 20, 0))).removeSplitter()
    nums = dict(zTip=zTip, zS=zS, yIn=yIn, yMouth=yMouth, zMis=zMis, zEarTop=zEarTop,
                radial=r0 + c - p["PushFlangeR"])
    return shape, nums


def FirstContact(piece, guide, maxLift=6.0, tol=0.01):
    """Lower the piece by maxLift, raise it, and return (lift, point on guide) at its first touch, or None."""
    def Dist(d):
        s = piece.copy()
        s.translate(V(0, 0, -d))
        return s.distToShape(guide)
    if Dist(0.0)[0] > tol:
        return None
    if Dist(maxLift)[0] <= tol:
        return (maxLift, None)
    lo, hi = 0.0, maxLift                            # touching at lo, clear at hi
    for _ in range(14):
        mid = (lo + hi) / 2
        if Dist(mid)[0] <= tol:
            lo = mid
        else:
            hi = mid
    return (lo, Dist(hi)[1][0][1])


def LeadInSweep(sn, maskPart, saddle0, p):
    """Offset the seated mask's ear region (tangential shift, radial shift, turn about the head axis), raise it from
    6 mm below its seat, and classify the first contact with the saddle: none (inside the clearance), on a sloped face
    (steered), or on the flat tip land or a vertical face below it (blocked). A first-contact check, not a slide
    simulation: once a sloped face is touched the steer is taken to continue. Returns the largest steered offsets."""
    region = Part.makeBox(16.0, 30.0, 12.0, V(55.0, -15.0, -11.0))
    piece = maskPart.common(region)
    t = math.tan(math.radians(H["GuideAngle"]))
    c = H["GuideRadialChamfer"]
    r0 = H["GuideR"][0]

    def Classify(hit):
        if hit is None:
            return "clear"
        lift, pt = hit
        if pt is None:
            return "blocked (touches when 6 mm low)"
        y, z = abs(pt.y), pt.z
        onTangential = z < sn["zS"] - 0.02 and z > sn["zTip"] + 0.02 and \
            abs(y - (sn["yIn"] + (sn["zS"] - z) * t)) < 0.05
        onRadial = pt.x < r0 + c - 0.02 and z < sn["zTip"] + c - 0.02 and \
            abs((pt.x - r0) - (c - (z - sn["zTip"]))) < 0.05
        if onTangential or onRadial:
            return "steered (%s face at z %.2f, %.2f mm before the seat)" % (
                "tangential" if onTangential else "radial", z, lift)
        return "blocked at (%.2f, %.2f, %.2f), %.2f mm before the seat" % (pt.x, pt.y, z, lift)

    results = {}
    for kind, values in (("tangential mm", (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5)),
                         ("turn deg", (1.0, 2.0, 3.0, 3.5, 4.0)),
                         ("radial mm", (1.0, 2.0, 3.0, 3.5, 4.0))):
        best = 0.0
        for v in values:
            s = piece.copy()
            if kind.startswith("tangential"):
                s.translate(V(0, v, 0))
            elif kind.startswith("turn"):
                s.rotate(V(0, 0, 0), V(0, 0, 1), v)
            else:
                s.translate(V(v, 0, 0))
            verdict = Classify(FirstContact(s, saddle0))
            print("      %-13s %4.1f: %s" % (kind, v, verdict), flush=True)
            if not verdict.startswith(("clear", "steered")):
                break
            best = v
        results[kind] = best
    return results


def Main():
    q = dict(P)
    q.update(PrintedFlange=True, MaskHold="lobe")
    parts, lv = Build(q)
    ours = {}
    for n in ("Mask", "Body", "Collar", "Plate", "Filter", "CntFilm", "EarMagnet1", "EarMagnet2", "EarMagnet3",
              "MaskBall1", "MaskBall2", "MaskBall3"):
        s = parts[n].copy()
        s.translate(V(0, 0, -lv["RingFace"]))
        ours[n] = s

    asm = LoadAssembly()
    o = HeadFrame(asm["Ring"])
    head, headAll = {}, {}
    for n, s in asm.items():
        s.translate(V(-o.x, -o.y, -o.z))
        bb = s.BoundBox
        # the whole head for the saved model: near the axis, not the cassettes, not the stamping plate
        if n.startswith("Cassette") or n.startswith("Plate_") or math.hypot(bb.Center.x, bb.Center.y) > 100 \
                or bb.ZMax < -10 or bb.ZMin > 150:
            continue
        headAll[n] = s
        # parts of the head near the ring, for the checks: within r 90 and from 3 mm below the face to 70 above
        if bb.ZMax < -6 or bb.ZMin > 70 or math.hypot(bb.Center.x, bb.Center.y) > 90:   # fingers reach z -4.46
            continue
        head[n] = s
    ring0 = head.pop("Ring")
    print("head frame origin in the assembly: (%.2f, %.2f, %.3f); %d head parts near the ring" % (o.x, o.y, o.z, len(head)))
    # today's release tips are replaced by the pushers: leave them out of the checks
    oldTips = ("Rod", "Spacer_A", "Spacer_B", "BallTransfer", "Carriage", "Cap", "Tube", "Piston", "Spring", "Rack", "Pinion")
    replaced = ("Spacer_A", "Spacer_B", "BallTransfer")   # the feet take their place on the rods
    static = {n: s for n, s in head.items() if not n.startswith(oldTips)}

    # centre each foot on its push rod
    H["FootAngles"] = tuple(Ang(head["Spacer_" + s]) for s in ("A", "B"))
    print("feet centred on the push rods: %s deg, %.0f deg arcs" %
          (" / ".join("%.2f" % x for x in H["FootAngles"]), H["FootArc"]))
    moves = PickMoves(static)
    holdsOrig = dict(static)
    for k, d in moves.items():
        print("  pick magnet set %d moves %+.1f deg, from %.1f to %.1f deg" %
              (k, d, Ang(static["Magnet_hold_%d_1" % k]), Ang(static["Magnet_hold_%d_1" % k]) + d))
        for n in ("Magnet_hold_%d_1" % k, "Magnet_hold_%d_2" % k, "Spacer_hold_%d" % k):
            for dct in (static, head, headAll):
                if n in dct:
                    s = dct[n].copy()
                    s.rotate(V(0, 0, 0), V(0, 0, 1), d)
                    dct[n] = s
    integ = H["LeadInIntegrated"]
    if integ:
        lead0, sn = LeadIn(q, lv["RingFace"], lv["RingFace"] - lv["FrameTop"], ring0.BoundBox.ZMax)
        ring, added, balls, mags, slots = Lobes(q, ring0, moves, holdsOrig, lead0)
    else:
        ring, added, balls, mags, slots = Lobes(q, ring0, moves, holdsOrig)
    bad = 0
    # Wonjin's ring as imported already reports BOPAlgo_InvalidCurveOnSurface on 42 edges/faces. The
    # check names no faces, so the added lobes are checked on their own (they must be clean) and the
    # finished ring must not report more findings than the original.
    n0 = GeometryErrors(ring0).count("Error in")
    n1 = GeometryErrors(ring).count("Error in")
    errAdded = GeometryErrors(added)
    print("ring self-check: %d findings, the original ring has %d; the added lobes alone: %s" %
          (n1, n0, "clean" if not errAdded else errAdded[:120]))
    bad += n1 > n0 or bool(errAdded)
    print("ring volume %.1f -> %.1f mm^3" % (ring0.Volume, ring.Volume))
    # 1. the new ring touches nothing the original ring did not already touch
    for n, s in sorted(static.items()):
        if not s.BoundBox.intersect(ring.BoundBox):
            continue
        v0 = ring0.common(s).Volume
        v1 = ring.common(s).Volume
        if v1 - v0 > 1e-3:
            bad += 1
            print("  NEW OVERLAP ring / %s: %.4f mm^3" % (n, v1 - v0))
    near = sorted((ring.distToShape(s)[0], n) for n, s in static.items()
                  if n.startswith(("Leg", "Magnet_kc1", "Magnet_hold")))
    print("  nearest head parts to the new ring:", ", ".join("%s %.2f" % (n, d) for d, n in near[:6]))
    # 2. the lobe hold mask and the cartridge in the held position
    for n in ("Mask", "Body", "Collar", "Plate"):
        v = ring.common(ours[n]).Volume
        print("  ring vs our %-6s overlap %.4f, gap %.3f" % (n, v, ring.distToShape(ours[n])[0]))
        bad += v > 1e-3
    g = mags[0].distToShape(ours["EarMagnet1"])[0]
    print("  lobe magnet to ear magnet %.3f (LobeGap %.2f)" % (g, q["LobeGap"]))
    bad += abs(g - q["LobeGap"]) > 0.01
    for i in (0, 1):
        d = balls[i].distToShape(ours["MaskBall1"])[0]
        print("  ring ball %d to mask ball %.3f (contact expected)" % (i + 1, d))
        bad += d > 0.02
    fit = sum(ring.common(m).Volume for m in mags) + sum(ring.common(b).Volume for b in balls)
    seat = max(ring.distToShape(b)[0] for b in balls)
    sunk = []
    for b in balls:                                    # control: a ball 0.05 deeper must cut into its seat
        s = b.copy()
        s.translate(V(0, 0, 0.05))
        sunk.append(ring.common(s).Volume)
    print("  magnets and balls in their pockets: overlap %.4f; every ball to its conical seat <= %.3f; 0.05 deeper: "
          "smallest overlap %.4f (must be > 0)" % (fit, seat, min(sunk)))
    bad += seat > 0.01 or min(sunk) <= 0
    bad += fit > 0.01
    # 3. the ring slots keep a wall to the pick magnets and their spacers
    holds = [(n, s) for n, s in static.items() if n.startswith(("Magnet_hold", "Spacer_hold", "Magnet_kc1"))]
    for i, s in enumerate(slots):
        d, n = min((s.distToShape(h)[0], n) for n, h in holds)
        print("  ring slot at %3.0f deg: nearest pick/kc1 magnet or spacer %.2f mm (%s)" % (H["FootAngles"][i], d, n))
        bad += d < H["SlotWallMin"]
    # 4. the lead-in (integrated, or the saddles 2-13P): clear of the head and of a seated mask, capture range
    if integ:
        saddle0 = lead0                                # the checks below run on the lead-in's own region
    else:
        saddle0, sn = Saddle(q, lv["RingFace"], lv["RingFace"] - lv["FrameTop"])
    saddles = [Rotated(saddle0, a) for a in EarAngles]
    if integ:
        lobes = ring.common(Part.makeCompound([Rotated(Part.makeBox(16.0, 20.0, 20.0, V(55.0, -10.0, -10.0)), a)
                                               for a in EarAngles]))
        print("  integrated lead-in: the ring is %d solid; the lobe regions span z %.2f..%.2f" %
              (len(ring.Solids), lobes.BoundBox.ZMin, lobes.BoundBox.ZMax))
        bad += len(ring.Solids) != 1
        # face up, the pocket floors are the only faces that print over air; each must be a full disc (no hole edge)
        floors = PocketFloors(ring)
        holed = [f for f in floors if len(f.Wires) > 1]
        print("  face-up print: %d pocket floors bridge (expect 9: six pick, three kc1), %d with an open hole, "
              "%d knock-out membranes %.1f thick" % (len(floors), len(holed), len(KnockOutMembranes(ring0)),
                                                     H["KnockOutMembrane"]))
        bad += len(floors) != 9 or bool(holed)
    print("  %s: fingers y %.2f..%.2f, straight to z %.2f, %.0f deg chamfer to the tip at z %.2f "
          "(%.2f above the mask bottom), mouth half-width %.2f; a mis-seated ear (top at z %.2f) faces a half-width "
          "of %.2f" % ("lead-in (in the ring)" if integ else "saddle 2-13P", sn["yIn"], H["GuideOuterY"], sn["zS"], H["GuideAngle"], sn["zTip"], H["GuideTipAboveMask"],
                       sn["yMouth"], sn["zMis"],
                       sn["yIn"] + max(0.0, sn["zS"] - sn["zMis"]) * math.tan(math.radians(H["GuideAngle"]))))
    bad += len(saddle0.Solids) != 1 or not saddle0.isValid()
    for i, sd in enumerate(saddles if not integ else []):
        v = sd.common(ring).Volume
        g = sd.distToShape(ring)[0]
        print("    saddle %d: %d solid, overlap with ring %.4f, gap %.3f (the lip rests on the lobe top)" %
              (i + 1, len(sd.Solids), v, g))
        bad += v > 1e-3
        worst = max(((sd.common(s).Volume, n) for n, s in static.items() if sd.BoundBox.intersect(s.BoundBox)),
                    default=(0.0, "-"))
        box = sd.BoundBox
        box.enlarge(5.0)
        near = min(((sd.distToShape(s)[0], n) for n, s in static.items() if box.intersect(s.BoundBox)),
                   default=(99.0, "nothing within 5 mm"))
        print("    saddle %d against the head: worst overlap %.4f (%s); nearest %.2f %s" %
              (i + 1, worst[0], worst[1], near[0], near[1]))
        bad += worst[0] > 1e-3
        for b in balls:
            bad += sd.distToShape(b)[0] < 0.1
    if integ:
        # part of the ring now: the ring as a whole was checked against the head in step 1; here the balls
        for i, sd in enumerate(saddles):
            db = min(sd.distToShape(b)[0] for b in balls)
            print("    lead-in %d: nearest head ball %.2f (ball to the finger region)" % (i + 1, db))
            bad += db < 0.1
    else:
        # the fit on the lobe: the lip rests on the lobe top; sides, outer end and underside have their gaps
        lobeBox = Part.makeBox(H["LobeOuterR"] - 55.4, H["LobeW"], H["LobeH"], V(55.4, -H["LobeW"] / 2, 0))
        print("    fit on the lobe: overlap %.4f; gaps sides %.2f, outer end %.2f, underside %.2f; relief %.1f at the "
              "base" % (saddle0.common(lobeBox).Volume, H["SaddleFit"], H["SaddleFit"], H["SaddleRootGap"],
                        H["SaddleRelief"]))
        bad += saddle0.common(lobeBox).Volume > 1e-3
    # fingers to the ear sides must be GuideClear; the nearest point overall may be the back plate's lower inner
    # edge against the ear boss's top outer edge, diagonally: the boss never rises above its seat (z -0.33)
    ear = ours["Mask"].common(Part.makeBox(20.0, 20.0, 20.0, V(H["GuideR"][0] - 1.0, -10.0, -10.0)))
    fingers = saddle0.common(Part.makeBox(20.0, 40.0, 20.0, V(55.0, -20.0, -20.0 - (0.0 if integ else
                                                                                   H["SaddleRootGap"]))))
    df = fingers.distToShape(ear)[0]
    dm = min(sd.distToShape(ours["Mask"])[0] for sd in saddles)
    dmb = min(sd.distToShape(ours[n])[0] for sd in saddles for n in ("MaskBall1", "EarMagnet1", "Plate", "Body"))
    print("    seated: fingers to the ear %.3f (GuideClear %.2f); whole saddle to the mask %.3f; mask ball, ear "
          "magnet, plate, body %.3f" % (df, H["GuideClear"], dm, dmb))
    bad += abs(df - H["GuideClear"]) > 0.02 or dm < 0.25 or dmb < 0.3
    # piles: the next mask down sits one combo pitch (mask on a plate) or one bare pitch (mask on the balls and ear
    # bosses of the one below) lower; a slide carries it sideways but not up, so the vertical gap is what counts
    maskTop = max(ours["Mask"].BoundBox.ZMax, ours["MaskBall1"].BoundBox.ZMax)
    bare = maskTop - ours["Mask"].BoundBox.ZMin
    for name, pitch in (("combo", lv["RingFace"]), ("bare library", bare)):
        below = ours["Mask"].copy()
        below.translate(V(0, 0, -pitch))
        dp = min(sd.distToShape(below)[0] for sd in saddles)
        dz = sn["zTip"] - (maskTop - pitch)
        print("    next mask down, %s pile (pitch %.3f): %.2f to the saddles, its top %.2f below the finger tips" %
              (name, pitch, dp, dz))
        bad += dp < 0.9 or dz < 0.9
    # the lead-in, measured: offset the mask, raise it, see what it touches first
    print("    lead-in sweep (ear region of the mask at 0 deg, raised from 6 mm below its seat):")
    sweep = LeadInSweep(sn, ours["Mask"], saddle0, q)
    print("    steered or clear up to: tangential %.1f mm, turn %.1f deg, radial %.1f mm (the ball pairs alone: "
          "%.1f mm tangential)" % (sweep["tangential mm"], sweep["turn deg"], sweep["radial mm"], H["BallCapture"]))
    bad += sweep["tangential mm"] < 1.5 or sweep["radial mm"] < 3.0   # 1.5 measured at 30 deg (2026-11-23): the ear has only zMis - zTip = 1.36 mm of rise to be steered in
    # 5. the stepped feet, swept down
    depth = lv["RingFace"] - lv["FrameTop"]            # push flange top below the ring face
    pins = Feet(depth, head)
    cart = Part.makeCompound([ours[n] for n in ("Body", "Collar", "Plate")])
    plateR = q["PlateOD"] / 2
    for a, tip, sh, foot, rod, side in pins:
        rIn, rOut = H["TipR"]
        g0, g1 = q["PushFlangeGap"]
        lo, hi = a % 360 - H["FootArc"] / 2, a % 360 + H["FootArc"] / 2
        inGap = not (hi < g0 or lo > g1)                 # the foot's arc overlaps the flange's gap
        onFlange = rIn >= plateR + 0.5 and rOut <= q["PushFlangeR"] - 0.5 and not inGap
        overlap = plateR - H["ShoulderR"][0]
        area = math.radians(H["FootArc"]) / 2 * (rOut ** 2 - rIn ** 2)
        # the tip measured against the flange alone (outside the frame wall), not the whole mask
        zone = Part.makeCylinder(q["PushFlangeR"] + 0.1, 30, V(0, 0, -15)).cut(
            Part.makeCylinder(q["FrameOD"] / 2 + 0.05, 30, V(0, 0, -15)))
        t1 = tip.distToShape(ours["Mask"].common(zone))[0]
        t2 = sh.distToShape(ours["Plate"])[0]
        print("  foot at %3.0f deg (%.0f deg arc): lower step r %.1f..%.1f on the flange %s, %.0f mm^2 on the mask; "
              "upper step %.1f mm onto the plate; lower step meets the mask after %.2f, upper step meets the plate "
              "after %.2f: stage 1 = %.2f" % (a, H["FootArc"], rIn, rOut, onFlange, area, overlap, t1, t2, t2 - t1))
        bad += (not onFlange) or overlap < 1.0 or abs((t2 - t1) - H["FootStage1"]) > 0.05
        fit = foot.common(rod).Volume
        print("    foot %s on rod %s (%.2f deg, centred): %d solid, foot/rod overlap %.4f (socket fit)" %
              (side, "Rod_" + side, Ang(rod), len(foot.Solids), fit))
        bad += len(foot.Solids) != 1 or fit > 1e-3 or abs((Ang(rod) - a + 180) % 360 - 180) > 0.05
        pin = Part.makeCompound([foot, rod])
        worst, e = (0.0, ""), 0.0
        while e <= t2 + 4.0 + 1e-9:
            g = pin.copy()
            g.translate(V(0, 0, -e))
            items = list(static.items()) + [("Ring_proposal", ring)] + \
                ([] if integ else [("Saddle%d" % (i + 1), s) for i, s in enumerate(saddles)])
            if e < t2 - 0.05:
                items.append(("our cartridge", cart))      # before stage 2 the pin must not touch it
            for n, s in items:
                if g.BoundBox.intersect(s.BoundBox):
                    v = g.common(s).Volume
                    if v > worst[0]:
                        worst = (v, "%s at %.2f" % (n, e))
            e += 0.25
        print("    sweep of foot and rod 0..%.1f mm: worst overlap %.4f mm^3 %s" % (t2 + 4.0, worst[0], worst[1]))
        bad += worst[0] > 1e-3
    print("Checks failing: %d" % bad)
    if bad:
        raise SystemExit("head proposal checks failed: %d" % bad)

    # ---- export, head axis kept at the origin
    os.makedirs(Out, exist_ok=True)
    for old in os.listdir(Out):             # drop earlier ring and finger files; both variants' files stay
        keep = RingNames + (FootName, SaddleName)
        if old.startswith(("2-05P_", "2-11P_", "2-12P_", "2-13P_")) and not old.startswith(keep):
            os.remove(os.path.join(Out, old))
    # without the lead-in the ring prints face down (face on the bed, as modelled); with it face up: turned over,
    # the flat back on the bed
    pr = ring.copy()
    if integ:
        pr.rotate(V(0, 0, 0), V(1, 0, 0), 180)
        pr.translate(V(0, 0, -pr.BoundBox.ZMin))
    step = os.path.join(Out, RingName + ".step")
    pr.exportStep(step)
    print("  wrote", os.path.basename(step), flush=True)
    back = Part.read(step)
    # (the BOP self-check on the read-back ring crashed FreeCAD 1.1 after the assembly import; the ring
    # was checked above, so the round trip checks validity, solid count and volume)
    if not back.isValid() or len(back.Solids) != 1 or abs(back.Volume - ring.Volume) > 1e-3 * ring.Volume:
        raise RuntimeError("ring fails after STEP round trip")
    mesh = Mesh.Mesh(MeshPart.meshFromShape(Shape=pr, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False))
    mesh.write(os.path.join(Out, RingName + ".stl"))
    print("  %s .step/.stl: %.1f x %.1f x %.2f mm, STL closed %s" %
          (RingName, pr.BoundBox.XLength, pr.BoundBox.YLength, pr.BoundBox.ZLength,
           Mesh.Mesh(os.path.join(Out, RingName + ".stl")).isSolid()), flush=True)
    # print orientation: the foot's flat top (under the rod's collar) on the bed, steps up
    foot = pins[0][3].copy()
    foot.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    foot.translate(V(0, 0, -foot.BoundBox.ZMin))
    fs = os.path.join(Out, FootName + ".step")
    foot.exportStep(fs)
    if len(Part.read(fs).Solids) != 1:
        raise RuntimeError("foot fails after STEP round trip")
    Mesh.Mesh(MeshPart.meshFromShape(Shape=foot, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False)).write(
        os.path.join(Out, FootName + ".stl"))
    print("  %s .step/.stl: %.1f x %.1f x %.1f mm, STL closed %s" %
          (FootName, foot.BoundBox.XLength, foot.BoundBox.YLength, foot.BoundBox.ZLength,
           Mesh.Mesh(os.path.join(Out, FootName + ".stl")).isSolid()), flush=True)
    if not integ:
        # print orientation: the lip's top on the bed, fingers up
        sd = saddle0.copy()
        sd.rotate(V(0, 0, 0), V(1, 0, 0), 180)
        sd.translate(V(-sd.BoundBox.XMin, -sd.BoundBox.Center.y, -sd.BoundBox.ZMin))
        ss = os.path.join(Out, SaddleName + ".step")
        sd.exportStep(ss)
        if len(Part.read(ss).Solids) != 1:
            raise RuntimeError("saddle fails after STEP round trip")
        Mesh.Mesh(MeshPart.meshFromShape(Shape=sd, LinearDeflection=0.02, AngularDeflection=0.2,
                                         Relative=False)).write(os.path.join(Out, SaddleName + ".stl"))
        print("  %s .step/.stl: %.1f x %.1f x %.1f mm, STL closed %s" %
              (SaddleName, sd.BoundBox.XLength, sd.BoundBox.YLength, sd.BoundBox.ZLength,
               Mesh.Mesh(os.path.join(Out, SaddleName + ".stl")).isSolid()), flush=True)
    # the model, in groups; tools/style_head_proposal.py colours them in the FreeCAD GUI
    doc = FreeCAD.newDocument("HeadProposal")
    groups = [
        ("Proposal_ring_and_feet", [("Ring_proposal", ring)] +
         [("Foot_%s" % side, foot) for a, tip, sh, foot, rod, side in pins] +
         ([] if integ else [("Saddle%d" % (i + 1), s) for i, s in enumerate(saddles)]) +
         [("Ball%d" % (i + 1), b) for i, b in enumerate(balls)] +
         [("LobeMagnet%d" % (i + 1), m) for i, m in enumerate(mags)]),
        ("RMR_mask_and_cartridge", [("RMR_" + n, s) for n, s in ours.items()]),
        ("Wonjin_v33_head", sorted((n, s) for n, s in headAll.items() if n != "Ring" and not n.startswith(oldTips))),
        ("Wonjin_v33_pusher_drive", sorted((n, s) for n, s in headAll.items()
                                           if n.startswith(oldTips) and not n.startswith(replaced))),
        ("Wonjin_v33_replaced_by_the_feet", sorted((n, s) for n, s in headAll.items() if n.startswith(replaced))),
        ("Wonjin_v33_ring_original", [("Ring_v27_original", ring0)]),
    ]
    for gname, items in groups:
        g = doc.addObject("App::DocumentObjectGroup", gname)
        for n, s in items:
            obj = doc.addObject("Part::Feature", n)
            obj.Shape = s
            g.addObject(obj)
        print("  group %-42s %d parts" % (gname, len(items)))
    fc = os.path.join(ShareRoot, "filter_mask", "assembly", "HeadProposal_LobeHold.FCStd")
    os.makedirs(os.path.dirname(fc), exist_ok=True)
    doc.saveAs(fc)
    FreeCAD.closeDocument(doc.Name)
    print("Saved", fc)


Main()
