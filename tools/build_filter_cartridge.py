# Builds the concept model of the filter cartridge, a mask with a thin stencil,
# and the head's floating-ring interface, checks fits, and exports print-ready
# STEP files for a 0.4 mm nozzle.
#
# Run with FreeCAD's console:  freecadcmd tools/build_filter_cartridge.py
# Writes the cartridge's print set and the steel plate's DXF to CAD/06_filter_cartridge/,
# the models (<variant>.FCStd and one STEP per part) to its model/ folder, and the lobe hold
# mask with its model to CAD/07_mask/. The file names and their versions are in FileNames.
#
# Frame: z = 0 is the mask bottom (the elastomer surface), z up, axis = Z.
# All dimensions in mm. Every value below is a design proposal except where a
# comment names its source. Heights that a slicer must resolve are kept on a
# 0.1 mm grid so the collar and body print true at 0.1 mm layers.

import math
import os

import FreeCAD
import Part

V = FreeCAD.Vector

# File names, without the extension. This is the only place with the version numbers: when a part's shape changes, give
# it the next vNN here and move the old file to CAD/90_superseded/. The models keep v01 and show the current state.
FileNames = dict(
    Body="6-01_Cartridge_body_v02_3pcs_N0.4",
    Collar="6-02_Collar_gap%+.2f_printed_jaw_v01_3pcs_N0.4",       # % the locked gap
    Spanner="6-03_Collar_spanner_v01_1pcs_N0.4",
    PlateDxf="6-04_Plate_v02_G90_galvanized_0.030in_4pcs_laser",
    PlateStandIn="6-05_Plate_standin_printed_fit_only_v02_1pcs_N0.4",
    Mask="7-02_Mask_ThinMask20261016_LobeHold_v06_1pcs_N0.4",
    ModelShim="6-00_Cartridge_model_v01",
    ModelPrintedFlange="6-00_Cartridge_model_printed_flange_v01",
    ModelMask="7-00_Mask_LobeHold_model_v01",
)

# ---------------------------------------------------------------- parameters
P = dict(
    # Filter and CNT film (owner, 2026-11-04: 90 mm PTFE, some shrink to ~89 mm,
    # 75 mm CNT area, 80 um membrane)
    FilterD=90.0,
    FilterT=0.08,
    CntD=75.0,
    CntT=0.02,             # drawn only so the film is visible
    # Mask stencil thickness: ThinMask_20261016/20261030 STEP are 0.5 mm
    StencilT=0.5,
    # Gap between cartridge bottom and stencil face when the balls are seated
    SeatGap=0.2,
    # Lower jaw, option A: laser-cut 0.1 mm stainless shim bonded to the collar
    ShimT=0.1,
    ShimID=78.0,           # owner, 2026-11-04: 3 mm more radial support than 84;
                           # matches the sleeve bore, 1.5 mm clear of the CNT edge
    # Lower jaw, option B: flange printed on the collar
    PrintedFlange=False,
    FlangeT=0.3,           # 0.2 mm first layer + one 0.1 mm layer, printed flange-down
    FlangeID=78.0,         # as ShimID; 6.3 mm cantilever from the collar bore
    # Spanner notches in the collar's outer rim (recessed: no effect on the seat gap)
    NotchCount=6,
    NotchWidth=18.0,       # owner, 2026-11-05: 3x the 6 mm arc after misaligned teeth tore off
    NotchDepth=1.5,        # leaves 1.1 mm of collar wall above each notch
    NotchMouthFlare=0.8,   # per side, over the bottom 0.3 mm: funnels a misaligned tooth in
    ToothTipNarrow=0.8,    # per side, over the top 0.5 mm of each tooth: lead-in
    ToothRadialClear=0.15,  # per side, tooth to notch
    ToothSideClear=0.2,     # per side, tooth to notch
    SpannerT=4.0,           # spanner ring thickness
    # Knurl on the body's outer face, for the hand that holds the body
    KnurlCount=24,
    KnurlWidth=1.2,
    KnurlDepth=0.4,
    # Gap between the lower jaw and the sleeve face once locked (membrane 0.08);
    # at bayonet entry the gap is ClampGap + RampRise
    ClampGap=0.0,
    Squeeze=0.0,           # lowers the collar lugs: locked gap = ClampGap - Squeeze
                           # (0 in the assembly model, so the checks see nominal parts)
    PrintSqueezes=(0.1,),  # collars in the print set: locked gap -0.10 (owner, 2026-11-05)
    # Bayonet: owner, 2026-11-04: six lugs, groove floor flat then ramped
    LugCount=6,
    RampRise=0.2,          # floor climbs this much from entry to lock
    RampDeg=8.0,           # twist over which the floor rises
    DwellMargin=0.5,       # flat floor past the ramp before the locked lug, deg
    # Bottom collar (printed)
    CollarID=90.6,         # 0.3 mm radial clearance to a 90 mm filter
    CollarOD=93.3,         # 1.35 mm wall = 3 lines at 0.45 mm
    CollarTop=2.6,         # above the cartridge bottom
    LugOD=95.7,
    LugZ0=1.0,
    LugZ1=2.2,
    LugWidth=5.0,          # arc length at the lug mid radius
    # Body (printed): clamp sleeve + bridge + outer wall
    SleeveID=78.0,         # proven bore: CAD/90_superseded/90_filter_sandwich/90-00_Filter_sandwich_v02, 78.0 mm
    SleeveOD=90.1,         # covers the band to the 90 mm filter edge; 0.25 mm to the collar
    WallID=94.1,           # 0.4 mm radial clearance to the collar
    BodyOD=100.4,
    BodyTop=4.0,           # above the cartridge bottom
    CavityTop=3.0,         # collar pocket height: 0.3 mm over the collar at Squeeze +0.1
    # Roof notches (issue 257): the assembly knob's pegs turn the body through these, so nobody twists the body by
    # its bonded steel plate. They sit in the roof face left free inside the plate (r 39..46), in the solid sleeve:
    # at their corners 1.0 mm to the bore, 0.78 mm to the collar pocket (for the 0.2 mm the notch floor sits below
    # the pocket top) and 1.73 mm inside the plate's inner edge. Straight-sided pockets, open on the face the body
    # prints on: the notch floor prints as a 4.2 mm bridge, which needs no support.
    RoofNotchCount=6,
    RoofNotchR=(40.0, 44.2),
    RoofNotchWidth=5.0,
    RoofNotchDepth=1.2,
    RoofNotchAngle0=19.0,  # deg, body frame. With the body locked, a knob peg here points at the jig's LOCK mark;
                           # TwistDeg further anticlockwise is the OPEN mark, where the body's legs are over the lugs
    BodyChamfer=0.8,       # 45 deg lead-in on the body's bottom outer edge
    GrooveOD=96.3,         # 0.3 mm radial clearance to the lugs
    GrooveClear=0.8,       # extra arc length of the vertical leg over the lug
    GrooveTopClear=0.3,    # groove ceiling above the lug top
    TwistDeg=22.0,         # bayonet twist to lock
    # Clamp band check: the ring of filter between the sleeve face and the lower jaw
    FilterDMin=89.0,       # owner, 2026-11-04: some 90 mm filters shrink to about 89
    PrintDiaTol=0.15,      # ASSUMED: +-0.15 on a printed diameter (as tools/build_plate_jig.py)
    ClampBandMin=6.0,      # today's nominal band, r 39..45: a floor against a change of bore, not a tested limit
    # Gripper-B's soft pad, for the pad check. r 37 is the planned pad, which is not cast yet; today's r 40 pad does not
    # enter the r 39 bore. The gauge is the check's stand-in for the pad, not a part to print
    PadR=37.0,
    PadBoreMin=0.5,        # least radial clearance, as PadBore in tools/stowage_interface.py
    PadBelowRing=3.8,      # pad bottom under the ring face with the ring seated
    GaugeFlangeR=52.0,     # the gauge's flange rests on the steel plate (r 46..54.5)
    GaugeFlangeT=2.0,
    GaugeHoleR=20.0,
    # Steel target plate, bonded once: G90 galvanized steel 0.030 in (0.762 mm), the magnetic sheet
    # SendCutSend stocks near 0.8 mm (its 304 is not magnetic; 430 is not offered), 2026-11-16
    PlateID=92.0,
    PlateOD=109.0,
    PlateT=0.762,
    # Mask frame (printed together with the stencil)
    FrameID=101.4,         # 0.5 mm radial clearance to the body
    FrameOD=112.0,         # widened so each magnet pocket has printable walls
    FrameBoreChamfer=0.5,  # 45 deg lead-in on the frame bore for the cartridge
    EarOuterR=62.0,
    EarWidth=9.0,
    # owner, 2026-11-05: flipped Maxwell coupling. Each mask ear carries one steel
    # ball pressed into a printed pocket; the head's floating ring carries a
    # tangential pair of balls above each ear. Two contacts per ear, six in all,
    # and each pair leaves only the radial direction free, like a radial V-groove.
    MaskBallD=4.0,
    ContactDeg=45.0,       # contact normal from vertical: a 90 deg "V"
    MaskBallPocketClear=0.2,  # pocket radius over the ball radius, as the magnet pockets. At 0.075 (a press fit) the
                           # CA had nowhere to go: the balls stood proud and the mask frame top hung about 3 mm under
                           # the ring face instead of 1.93 (bench, 2026-11-23)
    BallSeatDeg=120.0,     # included angle of the conical seat at the bottom of every mask ball pocket. The cone, not
                           # the floor, sets the ball's height and centres it in the looser bore. Seat the ball first,
                           # then glue at the rim. The head proposal's ring pockets (CAD/20_gripper_b/R210_redesign/
                           # 09_head_proposal/tools/build_head_proposal.py) use the same shape with a 90 deg seat; 90 here would leave only 0.31 mm
                           # of floor under the cone tip
    MaskBallSink=0.4,      # mask ball centre below the ear top
    WeakMagD=3.0,
    WeakMagT=2.0,
    WeakMagR=53.0,         # pocket r 51.3..54.7: 0.6 mm to the bore (0.1 under the bore's top chamfer, as
                           # before); the magnet (r 51.5..54.5) sits under the plate
    MagPocketClear=0.2,    # pocket radius over the magnet radius: printed holes come out small, and at
                           # 0.1 the magnets had to be hammered in (bench, 2026-11-19); they are glued
    # How the head holds the mask (issue 230). "plate": the three weak magnets pull the mask up to the
    # cartridge's steel plate across a 1.17 mm gap, at most about 1 N in all. "lobe": a magnet in each
    # ear sits on a boss under a magnet flush in the head's ball lobe, LobeGap apart, so the mask is
    # held by the head itself (about 2.4 N per lobe with 3 x 2 N52 pairs). Stepped pushers on the head
    # (agreed with the head's designer, 2026-11-19; two 30-deg arc feet 180 deg apart in the current
    # proposal) push it off: each foot's lower step lands on the push flange and pushes the mask down by
    # the stage 1 travel before its upper step reaches the cartridge plate and pushes it off. The flange
    # runs all the way round, so the feet can sit at any angle clear of the ears; it is cut away around
    # +Y, where the pile seat's slide scale has to stay visible, and its underside is lifted so it never
    # touches the layer. The lobe variant drops the weak magnets.
    MaskHold="plate",
    LobeMagD=3.0,
    LobeMagT=2.0,
    LobeMagR=63.5,         # outside the head ball pair (r 56.5..60.5) and the plate ring (r 54.5)
    LobeGap=0.33,          # ear magnet top to the head lobe magnet face
    LobeBossWall=1.2,      # boss wall around the ear magnet pocket
    LobeEarOuterR=66.5,    # ears grow from EarOuterR to carry the magnet
    PushFlangeR=58.8,      # flange at the frame top out to here; a pusher's lower step lands at r 55..58.3, outside the plate (r 54.5)
    PushFlangeGap=(78.0, 102.0),   # cut away around +Y for the pile seat's slide scale (r 56..66, x 2.5..9.5)
    PushFlangeLift=0.3,    # the flange's underside starts this high at the frame wall and rises at 45 deg: it never
                           # touches the layer and prints stencil-down without support
    # Room for the head's legs (issue 573). In a crash the ring floats up and carries the mask toward three legs that are
    # fixed to the head's body. Without these recesses in the mask's top the legs meet the push flange after 3.38 mm of
    # lift, short of the 3.6 the crash rule asks for; with them, after 4.58. Lobe hold only: the plate hold masks have no
    # push flange. Each recess runs from the frame wall (r 56) outward through everything, the X1 tower's tabs included
    # (tools/x1_tower_model.py cuts LegRecess() again after it adds them). 0 leaves the recesses out, for the control
    LegRecessDepth=1.2,    # from the frame top
    # azimuths of the mask as mounted, label ear in front: they follow the head's legs, not the frame's handedness, so
    # they do not go through Handed(). The third starts at 228.0 and not 227.5: a pusher foot ends at about 231
    LegRecessAz=((-12.5, 12.5), (107.5, 132.5), (228.0, 252.5)),
    LegRecessFlangeR=57.6, # the flange ends here inside a recess: 0.42 thick at its edge, as the rim is elsewhere;
                           # untrimmed, its 45 deg underside would run out to a knife edge at r 58.0
    LegRecessFloorMin=2.0, # least height left under a recess (2.33 today) and least thickness of the flange's edge there
    LegRecessEdgeMin=0.4,  # (0.42 today): floors against a change, not strength limits
    # Label ear (issue 240): the mask's lab ID on a code-only tag (12 mm TZe tape cut 12 mm long, a 16x16 Data
    # Matrix at 4 dots per module, 9.03 mm), pressed into a pocket on a fourth ear and read by a camera over the
    # prep towers. Lobe hold only. The pocket starts outside the push flange, so the pushers' lower step
    # (r 55..58.3) lands on plain frame and never on the tag. The ear points at -y, toward the front wall in
    # build_mask_stowage.py's frame, where the layout has room; that script checks its footprint.
    LabelEar=False,
    LabelAngle=270.0,
    LabelTag=12.0,         # tag side
    LabelTagT=0.15,        # laminated TZe tag thickness: ASSUMED, not measured
    LabelPocketClear=0.25, # per side
    LabelPocketDepth=0.3,
    LabelPocketR0=59.0,    # pocket inner edge, 0.2 outside PushFlangeR
    LabelWall=1.0,         # around the pocket
    LabelFillet=1.0,       # the ear's outer corners, in plan; equal to LabelWall so the wall stays 1.0 round the corners
    # Head floating ring (reference only, not a design of the head)
    BallD=4.0,
    BallR=58.5,
    BallProtrusion=1.5,
    RingID=91.0,
    RingOD=124.0,
    RingT=4.0,
    StrongMagD=6.0,
    StrongMagT=3.0,
    StrongMagR=50.0,
    # Stencil pattern, relative to the repo root: the owner's ThinMask_20261016 (0.5 mm rim, thinned
    # to 0.1 mm over the Ø75 CNT area, two L-shaped electrode openings), used as drawn and centred
    # on the mask axis. None falls back to a solid stencil with the OpenW x OpenH placeholder.
    StencilPattern="CAD/07_mask/7-90_Stencil_ThinMask20261016_v01_ref.STEP",
    OpenW=45.0,
    OpenH=40.0,
)

# Azimuths, deg, in this frame: x to the right, y toward the back of the machine, so the front is -y = 270.
# The head as mounted (owner, 2026-12-03): Gripper-B's CAD +x points to machine -X and its +y to the front, so its CAD
# frame is this one turned HeadMountDeg about z. Its ball lobes and ring legs are read from CAD/20_gripper_b/R210_redesign
# (09_head_proposal/tools/build_head_proposal.py EarAngles; Leg_0 to Leg_2 in 09_head_proposal/HeadProposal_LobeHold.FCStd).
HeadMountDeg = 180.0
FrontDeg = 270.0           # the label ear's side (owner, 2026-12-04)
HeadLobeCadDeg = (0.0, 120.0, 240.0)
HeadLegCadDeg = (60.0, 180.0, 300.0)
HeadLegHalfDeg = 9.9
# the legs' toes, the lowest part of each leg (same file; CAD, not measured on parts)
HeadLegToeR = (57.5, 74.15)
HeadLegToeAboveRing = 1.45  # the toes' underside above the ring face with the ring seated
# what the lifted ring, and the mask with it, can move before its own foot slots stop it (head lead's calculation, 2026-12-22)
HeadRingShift = 0.5
HeadRingTurnDeg = 0.55
# ring lift, mm: the crash rule needs 3.6 before anything goes solid (issue 573). The recesses are held to more, so that a
# print a little too tall still meets it: free at 4.4 with the play, and first contact at 4.5 or later
HeadLiftRule = 3.6
HeadLiftFree = 4.4
HeadLiftContact = 4.5
HeadLobeAngles = tuple(sorted((a + HeadMountDeg) % 360.0 for a in HeadLobeCadDeg))      # 60, 180, 300
HeadLegAngles = tuple(sorted((a + HeadMountDeg) % 360.0 for a in HeadLegCadDeg))        # 0, 120, 240


# The frame's handedness (issue 530): True mirrors its three ears, and what sits at them or between them, left to right
# (x -> -x). Not in P: every angle below is set from it once
MaskMirrorX = True


def Handed(a):
    """An azimuth of the frame as first drawn (ears at 0, 120, 240), in the handedness MaskMirrorX picks."""
    return (180.0 - a) % 360.0 if MaskMirrorX else a % 360.0


# issue 530 (owner, 2026-12-11): a mask is loaded with its label ear to the front (270; owner, 2026-12-04), and as first
# drawn its ears then stood 180 deg off the head's lobes. The frame is mirrored, so the ears meet the lobes with the
# label still in front. The label ear and the push flange gap lie on the mirror line and stay where they were. The
# stencil is neither mirrored nor turned. Turning the whole mask instead would put the label at the back.
EarAngles = tuple(sorted(Handed(a) for a in (0.0, 120.0, 240.0)))                       # 60, 180, 300
MagAngles = tuple(sorted(Handed(a) for a in (60.0, 180.0, 300.0)))                      # 0, 120, 240: between the ears
# the lobe hold variant as Main() builds it; build_mask_stowage.py uses the same set
LobeVariant = dict(PrintedFlange=True, MaskHold="lobe", LabelEar=True)


def LugAngles(p):
    """Locked lug angles; 30 deg off the spanner notches (0, 60, ...)."""
    n = p["LugCount"]
    return [30.0 + i * 360.0 / n for i in range(n)]


def RampCut(ri, ro, a0, a1, z0, z1, zTop):
    """Groove segment whose floor rises from z0 at angle a0 to z1 at a1.

    The floor is a tilted plane through the mid-radius points at a0 and a1 and
    level across the radius. Against a true helical ramp it differs by
    (ro - ri) * sin(span / 2) * slope, about 5 um here. A plane cut through the
    cylinders is exact geometry, so the STEP round-trips cleanly; the lofted
    B-spline version it replaced failed the self-check after re-import.
    """
    rm = (ri + ro) / 2
    t0, t1, tm = math.radians(a0), math.radians(a1), math.radians((a0 + a1) / 2)
    p0 = V(rm * math.cos(t0), rm * math.sin(t0), z0)
    p1 = V(rm * math.cos(t1), rm * math.sin(t1), z1)
    radial = V(math.cos(tm), math.sin(tm), 0)
    n = (p1 - p0).cross(radial)
    if n.z < 0:
        n = n * -1
    below = Part.makeBox(300, 300, 30, V(-150, -150, -30))      # top face at z = 0
    below.Placement = FreeCAD.Placement(p0, FreeCAD.Rotation(V(0, 0, 1), n))
    return Sector(ri, ro, z0, zTop, a0, a1).cut(below)


def LugGeometry(p):
    """Angular sizes shared by the collar, the body grooves and the checks."""
    lugMidR = (p["CollarOD"] + p["LugOD"]) / 4
    lugDeg = ArcDeg(p["LugWidth"], lugMidR)
    grooveMidR = (p["WallID"] + p["GrooveOD"]) / 4
    legDeg = ArcDeg(p["LugWidth"] + p["GrooveClear"], grooveMidR)
    rampEnd = -lugDeg / 2 - p["DwellMargin"]          # relative to the locked lug
    rampStart = rampEnd - p["RampDeg"]
    return lugDeg, legDeg, rampStart, rampEnd


def LiftAt(p, phi):
    """Collar lift when the lug centre is phi deg from its locked angle (phi <= 0)."""
    lugDeg, _, rs, re = LugGeometry(p)
    lead = phi + lugDeg / 2                           # leading edge rides highest
    if lead <= rs:
        return 0.0
    if lead >= re:
        return p["RampRise"]
    return p["RampRise"] * (lead - rs) / (re - rs)


def Annulus(ri, ro, z0, z1):
    h = z1 - z0
    outer = Part.makeCylinder(ro, h, V(0, 0, z0))
    if ri <= 0:
        return outer
    return outer.cut(Part.makeCylinder(ri, h, V(0, 0, z0)))


def Sector(ri, ro, z0, z1, a0, a1):
    """Annular sector from angle a0 to a1 (degrees, a1 > a0)."""
    h = z1 - z0
    span = a1 - a0
    outer = Part.makeCylinder(ro, h, V(0, 0, z0), V(0, 0, 1), span)
    inner = Part.makeCylinder(ri, h, V(0, 0, z0), V(0, 0, 1), span)
    s = outer.cut(inner)
    s.rotate(V(0, 0, 0), V(0, 0, 1), a0)
    return s


def ArcDeg(length, r):
    return math.degrees(length / r)


def BallPocket(p, cx, cy, cz, opensUp, openZ):
    """Pocket for a ball of radius MaskBallD/2 centred at (cx, cy, cz): a bore MaskBallPocketClear over the ball
    radius, ending in a conical seat of BallSeatDeg that the ball rests on. opensUp: the bore runs up from the seat to
    openZ (a mask pocket); otherwise it runs down from the seat to openZ (a head ring pocket, open at its face)."""
    r = p["MaskBallD"] / 2
    rp = r + p["MaskBallPocketClear"]
    half = math.radians(p["BallSeatDeg"] / 2)
    s = 1.0 if opensUp else -1.0                       # from the seat towards the opening
    apex = cz - s * r / math.sin(half)                 # cone tip; the ball touches the cone on a circle r cos(half)
                                                       # from the axis and r sin(half) from cz along it
    coneH = rp / math.tan(half)
    cone = Part.makeCone(0.0, rp, coneH, V(cx, cy, apex), V(0, 0, s))
    zBase = apex + s * coneH                           # where the cone meets the bore
    z0, z1 = sorted((zBase - s * 0.01, openZ))
    return cone.fuse(Part.makeCylinder(rp, z1 - z0, V(cx, cy, z0))).removeSplitter()


def Rotated(shape, deg):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(0, 0, 1), deg)
    return s


def StencilPattern(p):
    """The pattern solid and its openings (planar faces in its bottom plane), or None."""
    if not p.get("StencilPattern"):
        return None, []
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pat = Part.read(os.path.join(root, p["StencilPattern"]))
    bb = pat.BoundBox
    if len(pat.Solids) != 1 or abs(bb.ZMin) > 1e-6 or abs(bb.ZMax - p["StencilT"]) > 1e-6:
        raise ValueError("%s: need one solid from z 0 to StencilT (%.2f), got %d solids, z %.3f..%.3f"
                         % (p["StencilPattern"], p["StencilT"], len(pat.Solids), bb.ZMin, bb.ZMax))
    if max(bb.XMax, -bb.XMin, bb.YMax, -bb.YMin) > p["FrameID"] / 2 - 0.5:
        raise ValueError("%s is wider than the frame bore" % p["StencilPattern"])
    bottom = max((f for f in pat.Faces if abs(f.BoundBox.ZMax) < 1e-6), key=lambda f: f.Area)
    holes = [Part.Face(w) for w in bottom.Wires if not w.isSame(bottom.OuterWire)]
    return pat.Solids[0], holes


def Stencil(p):
    """Stencil inside the frame bore, flat bottom at z = 0. With a pattern, the pattern disc as
    drawn plus a ring that fills from its rim to the frame bore (overlapping the rim by 0.3 so the
    fuse is not tangent); without one, a solid disc with the placeholder opening."""
    zS = p["StencilT"]
    pat, _ = StencilPattern(p)
    if pat is not None:
        bb = pat.BoundBox
        rim = max(bb.XMax, -bb.XMin, bb.YMax, -bb.YMin)
        return pat.fuse(Annulus(rim - 0.3, p["FrameID"] / 2, 0, zS)).removeSplitter()
    s = Part.makeCylinder(p["FrameID"] / 2, zS, V(0, 0, 0))
    return s.cut(Part.makeBox(p["OpenW"], p["OpenH"], zS + 1, V(-p["OpenW"] / 2, -p["OpenH"] / 2, -0.5)))


def LabelEarDims(p):
    """Plan dimensions of the label ear, in its own frame (radial from the mask axis, width across)."""
    side = p["LabelTag"] + 2 * p["LabelPocketClear"]
    r0 = p["LabelPocketR0"]
    return dict(Side=side, PocketR0=r0, PocketR1=r0 + side, EarR0=p["FrameID"] / 2 + 1.0,
                EarR1=r0 + side + p["LabelWall"], Width=side + 2 * p["LabelWall"])


def LabelEarParts(p, zFrameTop):
    """The ear solid (to fuse), its pocket (to cut) and the tag in the pocket, rotated to LabelAngle."""
    e = LabelEarDims(p)
    # like the other ears it starts inside the frame wall and runs the full frame height, so it prints
    # stencil-down without support
    ear = Part.makeBox(e["EarR1"] - e["EarR0"], e["Width"], zFrameTop, V(e["EarR0"], -e["Width"] / 2, 0))
    outer = [g for g in ear.Edges if abs(g.Vertexes[0].Point.x - e["EarR1"]) < 1e-6
             and abs(g.Vertexes[1].Point.x - e["EarR1"]) < 1e-6
             and abs(g.Vertexes[0].Point.z - g.Vertexes[1].Point.z) > 1e-6]
    ear = ear.makeFillet(p["LabelFillet"], outer)
    z0 = zFrameTop - p["LabelPocketDepth"]
    pocket = Part.makeBox(e["Side"], e["Side"], p["LabelPocketDepth"] + 1.0, V(e["PocketR0"], -e["Side"] / 2, z0))
    rMid = (e["PocketR0"] + e["PocketR1"]) / 2
    t = p["LabelTag"]
    tag = Part.makeBox(t, t, p["LabelTagT"], V(rMid - t / 2, -t / 2, z0))
    a = p["LabelAngle"]
    return Rotated(ear, a), Rotated(pocket, a), Rotated(tag, a)


def LegRecess(p, zFrameTop):
    """The solid that cuts the recesses under the head's legs into the mask's top, or None. It reaches past every part of
    a mask, so a script that adds material outside the frame wall cuts it again (tools/x1_tower_model.py)."""
    if p["MaskHold"] != "lobe" or p["LegRecessDepth"] <= 0:
        return None
    z0 = zFrameTop - p["LegRecessDepth"]
    return Part.makeCompound([Sector(p["FrameOD"] / 2, 90.0, z0, zFrameTop + 10.0, a0, a1)
                              for a0, a1 in p["LegRecessAz"]])


def LegFlangeTrim(p, zFrameTop):
    """What the push flange loses at its edge inside the recesses. For the flange alone: a tab keeps its outline."""
    return Part.makeCompound([Sector(p["LegRecessFlangeR"], p["PushFlangeR"] + 1.0, -1.0, zFrameTop + 1.0, a0, a1)
                              for a0, a1 in p["LegRecessAz"]])


def Build(p):
    zc = p["StencilT"] + p["SeatGap"]           # cartridge bottom
    zb = p["FlangeT"] if p["PrintedFlange"] else p["ShimT"]   # lower jaw thickness
    parts = {}

    # ---- cartridge
    jaw = p["FlangeID"] if p["PrintedFlange"] else p["ShimID"]
    lowerJaw = Annulus(jaw / 2, p["CollarOD"] / 2, zc, zc + zb)
    collar = Annulus(p["CollarID"] / 2, p["CollarOD"] / 2, zc + zb, zc + p["CollarTop"])
    if p["PrintedFlange"]:
        collar = collar.fuse(lowerJaw)
    else:
        parts["Shim"] = lowerJaw
    lugDeg, legDeg, rampStart, rampEnd = LugGeometry(p)
    for a in LugAngles(p):
        collar = collar.fuse(Sector(p["CollarOD"] / 2 - 0.2, p["LugOD"] / 2,
                                    zc + p["LugZ0"] - p["Squeeze"],
                                    zc + p["LugZ1"] - p["Squeeze"],
                                    a - lugDeg / 2, a + lugDeg / 2))
    # notches are annular sectors: a flat box face tangent to the collar bore
    # leaves self-intersecting faces that break later booleans
    notchMidR = (p["CollarID"] + p["CollarOD"]) / 4
    notchDeg = ArcDeg(p["NotchWidth"], notchMidR)
    mouthDeg = ArcDeg(p["NotchWidth"] + 2 * p["NotchMouthFlare"], notchMidR)
    for i in range(p["NotchCount"]):
        a = i * 360.0 / p["NotchCount"]
        collar = collar.cut(Sector(p["CollarID"] / 2, p["CollarOD"] / 2 + 0.5,
                                   zc - 0.1, zc + p["NotchDepth"],
                                   a - notchDeg / 2, a + notchDeg / 2))
        # flared mouth through the flange layer (outside the filter edge)
        collar = collar.cut(Sector(p["CollarID"] / 2, p["CollarOD"] / 2 + 0.5,
                                   zc - 0.1, zc + 0.3, a - mouthDeg / 2, a + mouthDeg / 2))
    parts["Collar"] = collar.removeSplitter()

    body = Annulus(p["SleeveID"] / 2, p["BodyOD"] / 2, zc + zb, zc + p["BodyTop"])
    # collar pocket, open at the bottom
    body = body.cut(Annulus(p["SleeveOD"] / 2, p["WallID"] / 2, zc, zc + p["CavityTop"]))
    # sleeve face sits ClampGap above the lower jaw: it clamps the band
    body = body.cut(Annulus(p["SleeveID"] / 2 - 0.01, p["SleeveOD"] / 2,
                            zc, zc + zb + p["ClampGap"]))
    # the model shows the locked state: the dwell floor is at LugZ0 and the entry
    # floor RampRise lower, so the locked band height does not change with the ramp
    zTop = zc + p["LugZ1"] + p["GrooveTopClear"]
    ri, ro = p["WallID"] / 2 - 0.1, p["GrooveOD"] / 2
    zFloor = zc + p["LugZ0"] - p["RampRise"]
    for a in LugAngles(p):
        entry = a - p["TwistDeg"]
        # vertical leg: from the body bottom up past the lug top
        body = body.cut(Sector(ri, ro, zc, zTop, entry - legDeg / 2, entry + legDeg / 2))
        # horizontal leg in three parts: flat floor, ramp up, flat dwell under the
        # locked lug. The band compression pushes the lug down onto the floor, so a
        # rising floor pulls the flange up against the sleeve as the collar turns.
        rs, re = a + rampStart, a + rampEnd
        body = body.cut(Sector(ri, ro, zFloor, zTop, entry - legDeg / 2, rs + 0.01))
        body = body.cut(RampCut(ri, ro, rs, re, zFloor, zFloor + p["RampRise"], zTop))
        body = body.cut(Sector(ri, ro, zFloor + p["RampRise"], zTop, re - 0.01, a + legDeg / 2))
    for i in range(p["KnurlCount"]):
        k = Part.makeBox(p["KnurlDepth"] + 1.0, p["KnurlWidth"], p["BodyTop"] + 1.0,
                         V(p["BodyOD"] / 2 - p["KnurlDepth"], -p["KnurlWidth"] / 2, zc - 0.5))
        body = body.cut(Rotated(k, (i + 0.5) * 360.0 / p["KnurlCount"]))
    # roof notches for the assembly knob
    nr0, nr1 = p["RoofNotchR"]
    for i in range(p["RoofNotchCount"]):
        k = Part.makeBox(nr1 - nr0, p["RoofNotchWidth"], p["RoofNotchDepth"] + 1.0,
                         V(nr0, -p["RoofNotchWidth"] / 2, zc + p["BodyTop"] - p["RoofNotchDepth"]))
        body = body.cut(Rotated(k, p["RoofNotchAngle0"] + i * 360.0 / p["RoofNotchCount"]))
    # 45 deg lead-in on the bottom outer edge (into the magazine and the mask bore)
    R, c, z0 = p["BodyOD"] / 2, p["BodyChamfer"], zc + zb
    chamfer = Part.makeCylinder(R + 1.0, c, V(0, 0, z0)).cut(Part.makeCone(R - c, R, c, V(0, 0, z0)))
    body = body.cut(chamfer)
    parts["Body"] = body.removeSplitter()

    zPlate0 = zc + p["BodyTop"]
    parts["Plate"] = Annulus(p["PlateID"] / 2, p["PlateOD"] / 2, zPlate0, zPlate0 + p["PlateT"])
    zFace = zPlate0 + p["PlateT"]               # floating-ring face

    zFilter0 = zc + zb
    parts["Filter"] = Part.makeCylinder(p["FilterD"] / 2, p["FilterT"], V(0, 0, zFilter0))
    parts["CntFilm"] = Part.makeCylinder(p["CntD"] / 2, p["CntT"], V(0, 0, zFilter0 - p["CntT"]))

    # ---- mask
    zStencil = p["StencilT"]
    rb, rs = p["BallD"] / 2, p["MaskBallD"] / 2
    zBall = zFace - p["BallProtrusion"] + rb      # head ball pair centres
    # mask ball under a tangential pair of head balls, contact normals at
    # ContactDeg from vertical
    k = math.radians(p["ContactDeg"])
    halfSpacing = (rb + rs) * math.sin(k)
    zMaskBall = zBall - (rb + rs) * math.cos(k)
    zFrameTop = zMaskBall + p["MaskBallSink"]
    stencil = Stencil(p)
    frame = Annulus(p["FrameID"] / 2, p["FrameOD"] / 2, 0, zFrameTop)
    lobe = p["MaskHold"] == "lobe"
    earOuter = p["LobeEarOuterR"] if lobe else p["EarOuterR"]
    for a in EarAngles:
        # start the ear inside the frame wall, not tangent to its bore
        earR0 = p["FrameID"] / 2 + 1.0
        ear = Part.makeBox(earOuter - earR0, p["EarWidth"], zFrameTop,
                           V(earR0, -p["EarWidth"] / 2, 0))
        frame = frame.fuse(Rotated(ear, a))
    zBossTop = zFace - p["LobeGap"]
    rBoss = p["LobeMagD"] / 2 + p["MagPocketClear"] + p["LobeBossWall"]
    if lobe:
        for a in EarAngles:
            boss = Part.makeCylinder(rBoss, zBossTop - zFrameTop + 0.01, V(p["LobeMagR"], 0, zFrameTop - 0.01))
            frame = frame.fuse(Rotated(boss, a))
        g0, g1 = p["PushFlangeGap"]
        r0 = p["FrameOD"] / 2 - 0.01            # fused to the frame wall, lifted off the layer
        r1, z0 = p["PushFlangeR"], p["PushFlangeLift"]
        prof = Part.Face(Part.makePolygon([V(r0, 0, z0), V(r1, 0, z0 + (r1 - r0)), V(r1, 0, zFrameTop),
                                           V(r0, 0, zFrameTop), V(r0, 0, z0)]))
        flange = prof.revolve(V(0, 0, 0), V(0, 0, 1), 360.0 - (g1 - g0))
        flange.rotate(V(0, 0, 0), V(0, 0, 1), g1)
        recess = LegRecess(p, zFrameTop)
        if recess:
            flange = flange.cut(LegFlangeTrim(p, zFrameTop))
        frame = frame.fuse(flange)
        if recess:
            frame = frame.cut(recess)
    labelEar = lobe and p["LabelEar"]
    if labelEar:
        labelSolid, labelPocket, labelTag = LabelEarParts(p, zFrameTop)
        frame = frame.fuse(labelSolid)
    mask = stencil.fuse(frame)
    # 45 deg lead-in on the frame bore, where the cartridge drops in
    rb0, cb = p["FrameID"] / 2, p["FrameBoreChamfer"]
    mask = mask.cut(Part.makeCone(rb0, rb0 + cb, cb, V(0, 0, zFrameTop - cb)))
    if labelEar:
        mask = mask.cut(labelPocket)
        parts["LabelTag"] = labelTag
    maskBalls = []
    # the bore runs up through everything above the ear: in the lobe hold the ear magnet's boss (r from
    # LobeMagR - 2.9 = 60.6) overhangs the 4.4 bore (to r 60.7) by 0.1, so the bore notches the boss wall
    # (1.2 -> 1.1 at the notch) instead of leaving a lip over the ball's drop path
    zPocketOpen = (zBossTop if lobe else zFrameTop) + 0.01
    for a in EarAngles:
        # the ball drops in from the top and rests on the pocket's conical seat
        pocket = BallPocket(p, p["BallR"], 0.0, zMaskBall, True, zPocketOpen)
        mask = mask.cut(Rotated(pocket, a))
        maskBalls.append(Rotated(Part.makeSphere(rs, V(p["BallR"], 0, zMaskBall)), a))
    weak, earMags = [], []
    for a in (EarAngles if lobe else ()):
        rp = p["LobeMagD"] / 2 + p["MagPocketClear"]
        pocket = Part.makeCylinder(rp, p["LobeMagT"] + 0.01, V(p["LobeMagR"], 0, zBossTop - p["LobeMagT"]))
        mask = mask.cut(Rotated(pocket, a))
        earMags.append(Rotated(Part.makeCylinder(p["LobeMagD"] / 2, p["LobeMagT"],
                                                 V(p["LobeMagR"], 0, zBossTop - p["LobeMagT"])), a))
    for a in (() if lobe else MagAngles):
        m = Part.makeCylinder(p["WeakMagD"] / 2, p["WeakMagT"],
                              V(p["WeakMagR"], 0, zFrameTop - p["WeakMagT"]))
        m = Rotated(m, a)
        pocket = Part.makeCylinder(p["WeakMagD"] / 2 + p["MagPocketClear"], p["WeakMagT"] + 0.01,
                                   V(p["WeakMagR"], 0, zFrameTop - p["WeakMagT"]))
        mask = mask.cut(Rotated(pocket, a))
        weak.append(m)
    parts["Mask"] = mask.removeSplitter()
    for i, s in enumerate(maskBalls):
        parts["MaskBall%d" % (i + 1)] = s
    for i, s in enumerate(weak):
        parts["WeakMagnet%d" % (i + 1)] = s
    for i, s in enumerate(earMags):
        parts["EarMagnet%d" % (i + 1)] = s

    # ---- head floating ring (reference)
    ringOD = max(p["RingOD"], 2 * (p["LobeMagR"] + p["LobeMagD"] / 2 + 1.5)) if lobe else p["RingOD"]
    ring = Annulus(p["RingID"] / 2, ringOD / 2, zFace, zFace + p["RingT"])
    balls, strong = [], []
    for a in HeadLobeAngles:                           # the head's own angles, so a wrong mask misses them
        for off in (-halfSpacing, halfSpacing):        # tangential pair per ear
            b = Rotated(Part.makeSphere(rb, V(p["BallR"], off, zBall)), a)
            ring = ring.cut(b)
            balls.append(b)
    for a in MagAngles:
        m = Rotated(Part.makeCylinder(p["StrongMagD"] / 2, p["StrongMagT"],
                                      V(p["StrongMagR"], 0, zFace)), a)
        ring = ring.cut(m)
        strong.append(m)
    lobeMags = []
    for a in (HeadLobeAngles if lobe else ()):
        m = Rotated(Part.makeCylinder(p["LobeMagD"] / 2, p["LobeMagT"], V(p["LobeMagR"], 0, zFace)), a)
        ring = ring.cut(m)
        lobeMags.append(m)
    parts["HeadRingRef"] = ring.removeSplitter()
    for i, s in enumerate(lobeMags):
        parts["HeadLobeMagnet%d" % (i + 1)] = s
    for i, s in enumerate(balls):
        parts["Ball%d" % (i + 1)] = s
    for i, s in enumerate(strong):
        parts["StrongMagnet%d" % (i + 1)] = s

    levels = dict(CartridgeBottom=zc, FilterBottom=zFilter0,
                  BandAboveStencil=zFilter0 - p["StencilT"], RingFace=zFace,
                  HeadBallCentre=zBall, MaskBallCentre=zMaskBall, FrameTop=zFrameTop,
                  StackPitch=zFace - zc)
    return parts, levels


def GeometryErrors(shape):
    """Boolean-algorithm self-check. isValid() alone misses self-intersecting
    faces, and booleans on such a shape can return empty without an error."""
    try:
        shape.check(True)
        return ""
    except Exception as e:
        return str(e).replace("\n", "; ")


def AngleOff(a, b):
    """Unsigned angle between two azimuths, deg."""
    return abs((a - b + 180.0) % 360.0 - 180.0)


def CheckMount(p):
    """The mask on the head as mounted (issue 530), label ear in front: every ear under a lobe of the head, every lobe
    over an ear, no ear under a leg of the ring, the label ear at the front and the push flange gap on the mirror line.
    The generators that build masks from this one (build_latch_test.py, build_mask_stowage.py) call it too."""
    # an ear is widest, in angle, where it leaves the frame
    half = math.degrees(math.asin(p["EarWidth"] / 2 / (p["FrameOD"] / 2)))
    old = (0.0, 120.0, 240.0)                          # the control: the frame as first drawn must fail

    def Misfit(ears):
        lobeOff = max([min(AngleOff(e, l) for l in HeadLobeAngles) for e in ears] +
                      [min(AngleOff(e, l) for e in ears) for l in HeadLobeAngles])
        legRoom = min(AngleOff(e, l) for e in ears for l in HeadLegAngles) - half - HeadLegHalfDeg
        return lobeOff, legRoom

    lobeOff, legRoom = Misfit(EarAngles)
    oldOff, oldRoom = Misfit(old)
    print("Mounted orientation (label ear at %.0f, the front):" % p["LabelAngle"])
    print("  ears at %s, head lobes at %s: %.1f deg apart at most; %.1f deg from an ear's side to a ring leg's" % (
        "/".join("%.0f" % a for a in EarAngles), "/".join("%.0f" % a for a in HeadLobeAngles), lobeOff, legRoom))
    print("  control: ears at 0/120/240 are %.1f deg off the lobes, leg room %.1f (both must fail)" % (oldOff, oldRoom))
    if lobeOff > 1e-6:
        raise ValueError("the mask's ears are %.1f deg off the head's lobes as the head is mounted" % lobeOff)
    if legRoom < 5.0:
        raise ValueError("a mask ear is only %.1f deg from a leg of the head's ring" % legRoom)
    if oldOff <= 1e-6 or oldRoom >= 5.0:
        raise ValueError("the mounted orientation check does not reject ears at 0/120/240")
    # the ears alone cannot tell the mirrored frame from the first one turned 180 deg; the label ear's side can
    if AngleOff(p["LabelAngle"], FrontDeg) > 1e-6:
        raise ValueError("the label ear is at %.0f deg, not at the front (%.0f)" % (p["LabelAngle"], FrontDeg))
    g0, g1 = p["PushFlangeGap"]
    if AngleOff(Handed((g0 + g1) / 2), (g0 + g1) / 2) > 1e-6:
        raise ValueError("the push flange gap is not on the mirror line")


def LegToes(levels, lift, dx=0.0, dy=0.0, turn=0.0):
    """The toes of the head's three legs over a held mask, in the mask's frame, with the ring lifted by lift and moved by
    its play."""
    z = levels["RingFace"] + HeadLegToeAboveRing - lift
    toes = Part.makeCompound([Sector(HeadLegToeR[0], HeadLegToeR[1], z, z + 5.0, a - HeadLegHalfDeg, a + HeadLegHalfDeg)
                              for a in HeadLegAngles])
    toes.rotate(V(0, 0, 0), V(0, 0, 1), turn)
    toes.translate(V(dx, dy, 0))
    return toes


def LegContact(mask, levels):
    """The ring lift at which the toes first touch the mask, to 0.002; None if they are free up to 6."""
    lo, hi = 0.0, 6.0
    if mask.common(LegToes(levels, hi)).Volume <= 1e-3:
        return None
    while hi - lo > 0.002:
        mid = (lo + hi) / 2
        if mask.common(LegToes(levels, mid)).Volume > 1e-3:
            hi = mid
        else:
            lo = mid
    return hi


def LegRoom(mask, levels, p):
    """Issue 573 on one mask: what the recesses leave, and what is wrong with it (a list of texts, empty when all is well).
    tools/build_x1_tower.py runs it on its own mask, whose tabs also lie under a leg."""
    moves = [(0.0, 0.0)] + [(HeadRingShift * math.cos(math.radians(45.0 * i)), HeadRingShift * math.sin(math.radians(45.0 * i)))
                            for i in range(8)]
    turns = (-HeadRingTurnDeg, 0.0, HeadRingTurnDeg)
    played = max(mask.common(LegToes(levels, HeadLiftFree, dx, dy, t)).Volume for dx, dy in moves for t in turns)
    first = LegContact(mask, levels)
    floor, edge = 99.0, 99.0
    for a0, a1 in p["LegRecessAz"]:
        # in the middle of each recess, just inside the flange's edge: the recess floor's height and the flange under it
        a, r = math.radians((a0 + a1) / 2), p["LegRecessFlangeR"] - 0.002
        x, y = r * math.cos(a), r * math.sin(a)
        c = mask.common(Part.makeLine(V(x, y, -1.0), V(x, y, 20.0)))
        floor = min(floor, c.BoundBox.ZMax if c.Edges else 0.0)
        edge = min(edge, sum(e.Length for e in c.Edges))
        # nothing thinner than that may be left outside the edge
        out = mask.common(Sector(p["LegRecessFlangeR"] + 0.01, p["PushFlangeR"] + 0.1, -1.0, 20.0,
                                 math.degrees(a) - 1.0, math.degrees(a) + 1.0))
        edge = 0.0 if out.Volume > 1e-3 else edge
    wrong = []
    if played > 1e-3:
        wrong.append("lifted %.1f, with the ring's play, a leg cuts %.4f mm^3 of the mask" % (HeadLiftFree, played))
    if first is None:
        wrong.append("the legs touch nothing up to 6 of lift: a recess is cut through")
    elif first < HeadLiftContact:
        wrong.append("the legs land after %.2f of ring lift, under %.2f" % (first, HeadLiftContact))
    if floor < p["LegRecessFloorMin"]:
        wrong.append("a recess leaves %.2f above the mask's bottom, under %.2f" % (floor, p["LegRecessFloorMin"]))
    if edge < p["LegRecessEdgeMin"]:
        wrong.append("the flange's edge in a recess is %.2f thick, under %.2f" % (edge, p["LegRecessEdgeMin"]))
    return dict(Played=played, First=first, Floor=floor, Edge=edge), wrong


def CheckLegRoom(mask, levels, p):
    """Issue 573: the mask leaves the head's legs their room, wherever the ring's play puts it."""
    room, wrong = LegRoom(mask, levels, p)
    bare = Build(dict(p, LegRecessDepth=0.0))[0]["Mask"]
    was, control = LegContact(bare, levels), bare.common(LegToes(levels, HeadLiftRule)).Volume
    print("  %-24s first contact at %s of ring lift (%.2f without the recesses), needs %.2f" % (
        "legs over the mask", "%.2f" % room["First"] if room["First"] else "more than 6", was or 0.0, HeadLiftContact))
    print("    lifted %.1f, shifted %.1f in eight directions and turned %.2f deg either way: overlap %.4f (must be 0)" % (
        HeadLiftFree, HeadRingShift, HeadRingTurnDeg, room["Played"]))
    print("    recess floor %.2f above the mask's bottom (at least %.2f), flange edge there %.2f thick (at least %.2f)" % (
        room["Floor"], p["LegRecessFloorMin"], room["Edge"], p["LegRecessEdgeMin"]))
    print("    control: without the recesses, lifted %.1f: overlap %.4f (must be > 0)" % (HeadLiftRule, control))
    if wrong:
        raise ValueError("room for the head's legs: " + "; ".join(wrong))
    if control <= 1e-3 or not LegRoom(bare, levels, p)[1]:
        raise ValueError("the leg check does not see a mask without recesses")


def Check(parts, levels, p):
    CheckMount(p)
    print("Geometry self-check:")
    badGeo = 0
    for name, shape in parts.items():
        err = GeometryErrors(shape)
        if err:
            badGeo += 1
            print("  BAD %s: %s" % (name, err))
    print("  parts failing: %d" % badGeo)
    print("Levels (z, mm):")
    for k, v in levels.items():
        print("  %-16s %.3f" % (k, v))
    names = list(parts)
    bad = 0
    # the membrane is drawn uncompressed: its overlap with the jaws is the squeeze
    squeezed = {("Filter", "Body"), ("Body", "Filter"), ("Filter", "Collar"), ("Collar", "Filter")}
    print("Membrane squeeze when locked: %.2f mm" %
          (p["FilterT"] - (p["ClampGap"] - p["Squeeze"])))
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            if (names[i], names[j]) in squeezed:
                continue
            a, b = parts[names[i]], parts[names[j]]
            if not a.BoundBox.intersect(b.BoundBox):
                continue
            vol = a.common(b).Volume
            if vol > 1e-3:
                bad += 1
                print("  OVERLAP %s / %s: %.4f mm^3" % (names[i], names[j], vol))
    print("Overlaps above 0.001 mm^3: %d" % bad)
    print("Clearances (min distance, mm):")
    cartNames = [n for n in ("Shim", "Collar", "Body", "Plate") if n in parts]
    # a compound, not a fuse: parts that touch face to face make the fuse fail
    cart = Part.makeCompound([parts[n] for n in cartNames])
    pairs = [
        ("cartridge to mask", cart, parts["Mask"]),
        ("ball to plate", parts["Ball1"], parts["Plate"]),
        ("head ball A to mask ball", parts["Ball1"], parts["MaskBall1"]),
        ("head ball B to mask ball", parts["Ball2"], parts["MaskBall1"]),
        ("head pair apart", parts["Ball1"], parts["Ball2"]),
        ("head ball to ear top", parts["Ball1"], parts["Mask"]),
        ("head ring to mask", parts["HeadRingRef"], parts["Mask"]),
        ("CNT film to cartridge", parts["CntFilm"], cart),
        ("filter to body sleeve", parts["Filter"], parts["Body"]),
    ]
    if "WeakMagnet1" in parts:
        pairs.insert(1, ("plate to weak magnet", parts["Plate"], parts["WeakMagnet1"]))
    boss = None
    if "EarMagnet1" in parts:
        # the boss alone: the mask material inside the boss cylinder above the frame top
        rBoss = p["LobeMagD"] / 2 + p["MagPocketClear"] + p["LobeBossWall"]
        zTop = levels["RingFace"] - p["LobeGap"]
        cyl = Part.makeCylinder(rBoss + 0.01, zTop - levels["FrameTop"] + 0.01, V(p["LobeMagR"], 0, levels["FrameTop"] + 0.001))
        boss = parts["Mask"].common(Rotated(cyl, EarAngles[0]))
        pairs += [("ear magnet to head magnet", parts["EarMagnet1"], parts["HeadLobeMagnet1"]),
                  ("ear magnet to plate", parts["EarMagnet1"], parts["Plate"]),
                  ("head ball to ear boss", parts["Ball1"], boss),
                  ("head ring to ear boss", parts["HeadRingRef"], boss)]
    for label, a, b in pairs:
        print("  %-24s %.3f" % (label, a.distToShape(b)[0]))
    if p["MaskHold"] == "lobe":
        CheckLegRoom(parts["Mask"], levels, p)
    if "EarMagnet1" in parts:
        # combo pile: the next combo's mask rests on this combo's plate, one ring-face height up
        pitch = levels["RingFace"]
        up = parts["Mask"].copy()
        up.translate(V(0, 0, pitch))
        low = Part.makeCompound([parts[n] for n in cartNames + ["Mask"]])
        upMag = parts["EarMagnet1"].copy()
        upMag.translate(V(0, 0, pitch))
        ov = up.common(low).Volume
        bossGap = up.distToShape(boss)[0]
        print("  %-24s %.4f (the next mask rests on this plate)" % ("pile: mask overlap", ov))
        print("  %-24s %.3f" % ("pile: boss to next mask", bossGap))
        print("  %-24s %.3f" % ("pile: ear magnet to next", parts["EarMagnet1"].distToShape(upMag)[0]))
        if ov > 1e-3 or bossGap < 0.2:
            raise ValueError("lobe hold: the next mask in a pile collides with this one (overlap %.4f, boss gap %.3f)"
                             % (ov, bossGap))
    # stencil pattern: openings must lie inside the CNT area; report the film's clearance to the stencil
    pat, holes = StencilPattern(p)
    if pat is not None:
        rmax = max(math.hypot(v.X, v.Y) for h in holes for v in h.Vertexes)
        area = sum(h.Area for h in holes)
        print("  stencil pattern          %s: %d openings, %.1f mm^2, reach r %.2f (CNT r %.1f)" %
              (os.path.basename(p["StencilPattern"]), len(holes), area, rmax, p["CntD"] / 2))
        if rmax > p["CntD"] / 2:
            raise ValueError("stencil openings reach r %.2f, outside the CNT area r %.1f" % (rmax, p["CntD"] / 2))
    print("  %-24s %.3f" % ("CNT film to stencil", parts["CntFilm"].distToShape(parts["Mask"])[0]))
    # the mask ball rests on its seat: it touches the cone, overlaps nothing, and the bore clears it
    seatGap = parts["MaskBall1"].distToShape(parts["Mask"])[0]
    seatOv = parts["MaskBall1"].common(parts["Mask"]).Volume
    dropped = parts["MaskBall1"].copy()
    dropped.translate(V(0, 0, -0.05))
    print("  %-24s gap %.3f, overlap %.4f; 0.05 lower: overlap %.4f (must be > 0)" % (
        "mask ball on its seat", seatGap, seatOv, dropped.common(parts["Mask"]).Volume))
    if seatGap > 0.01 or seatOv > 1e-3 or dropped.common(parts["Mask"]).Volume <= 0:
        raise ValueError("mask ball is not resting on its conical seat")
    # control: the seat is a cone, not a flat floor. A ball moved 0.05 sideways (radially or tangentially) rides up
    # the cone and cuts into it; on a flat floor in the 0.2 clearance bore it would cut nothing
    side = []
    ear0 = math.radians(EarAngles[0])
    for d in (V(0.05 * math.cos(ear0), 0.05 * math.sin(ear0), 0), V(-0.05 * math.sin(ear0), 0.05 * math.cos(ear0), 0)):
        s = parts["MaskBall1"].copy()
        s.translate(d)
        side.append(s.common(parts["Mask"]).Volume)
    print("  %-24s radial %.4f, tangential %.4f (both must be > 0)" % ("control: ball 0.05 aside", side[0], side[1]))
    if min(side) <= 0:
        raise ValueError("mask ball pocket has no conical seat: a ball 0.05 aside cuts nothing")
    # drop path: the ball goes in from the top, so a ball-sized cylinder from its centre up past the mask must keep
    # the bore's full clearance to everything (frame, ear boss, label ear)
    c = parts["MaskBall1"].BoundBox.Center
    top = parts["Mask"].BoundBox.ZMax + 1.0
    drop = Part.makeCylinder(p["MaskBallD"] / 2, top - c.z, V(c.x, c.y, c.z))
    dropGap = drop.distToShape(parts["Mask"])[0]
    print("  %-24s %.3f (bore clearance %.3f)" % ("mask ball drop path", dropGap, p["MaskBallPocketClear"]))
    if dropGap < p["MaskBallPocketClear"] - 1e-3:
        raise ValueError("something overhangs the mask ball pocket: drop path clears it by only %.3f" % dropGap)
    if "LabelTag" in parts:
        e = LabelEarDims(p)
        a = p["LabelAngle"] % 360.0
        # angular room to the nearest ball-lobe ear, both measured where they leave the frame (r = FrameOD / 2)
        rf = p["FrameOD"] / 2
        half = math.degrees(math.asin(e["Width"] / 2 / rf)) + math.degrees(math.asin(p["EarWidth"] / 2 / rf))
        room = min(abs((a - b + 180.0) % 360.0 - 180.0) for b in EarAngles) - half
        g0, g1 = p["PushFlangeGap"]
        # signed angle from the gap's centre, so a gap that straddles 0 deg works too
        off = abs((a - (g0 + g1) / 2 + 180.0) % 360.0 - 180.0)
        inGap = off < (g1 - g0) / 2 + math.degrees(math.asin(e["Width"] / 2 / rf))
        ringGap = parts["HeadRingRef"].distToShape(parts["LabelTag"])[0]
        flangeClear = e["PocketR0"] - p["PushFlangeR"]
        tagTop = levels["FrameTop"] - p["LabelPocketDepth"] + p["LabelTagT"]
        reach = math.hypot(e["EarR1"], e["Width"] / 2)
        print("  label ear                at %.0f deg: r %.1f..%.1f x %.1f wide (plan corner r %.1f), pocket %.1f x %.1f x "
              "%.1f from r %.1f (%.2f outside the push flange); %.1f deg to the nearest ball-lobe ear; tag top %.2f below "
              "the frame top" % (a, e["EarR0"], e["EarR1"], e["Width"], reach, e["Side"], e["Side"],
                                 p["LabelPocketDepth"], e["PocketR0"], flangeClear, room, levels["FrameTop"] - tagTop))
        print("  %-24s %.3f" % ("head ring to label tag", ringGap))
        if flangeClear < 0.2 - 1e-9:
            raise ValueError("label pocket starts %.2f outside the push flange: the pushers would land on the tag"
                             % flangeClear)
        # a floor, not a measured limit: 5 deg is 4.9 mm of bare frame between the ears at r 56
        if room < 5.0:
            raise ValueError("label ear is only %.1f deg from a ball-lobe ear" % room)
        if ringGap < 0.2:
            raise ValueError("label tag is only %.3f from the head ring" % ringGap)
        if inGap:
            raise ValueError("label ear sits in the push flange gap, over the pile seat's slide scale")
        if tagTop > levels["FrameTop"]:
            raise ValueError("label tag stands %.2f proud of the frame top" % (tagTop - levels["FrameTop"]))
    # control: a mask ball 0.05 mm too high must run into both head balls
    mb = parts["MaskBall1"].copy()
    mb.translate(V(0, 0, 0.05))
    print("  %-24s %.4f / %.4f (both must be > 0)" % (
        "control: mask ball +0.05", mb.common(parts["Ball1"]).Volume, mb.common(parts["Ball2"]).Volume))
    # collar along the whole twist, at the height the ramp holds it: must not hit
    worst = 0.0
    phi = -p["TwistDeg"]
    while phi <= 1e-9:
        c = parts["Collar"].copy()
        c.rotate(V(0, 0, 0), V(0, 0, 1), phi)
        c.translate(V(0, 0, -(p["RampRise"] - LiftAt(p, phi))))
        worst = max(worst, c.common(parts["Body"]).Volume)
        phi += 0.5
    print("  %-24s %.4f" % ("twist path max overlap", worst))
    # controls: at lock, a collar 0.1 mm lower must sit in the dwell floor; at
    # entry, a collar 0.1 mm lower must still be free (the floor is low there)
    c = parts["Collar"].copy()
    c.translate(V(0, 0, -0.1))
    print("  %-24s %.4f (must be > 0)" % ("control: locked, -0.1", c.common(parts["Body"]).Volume))
    c = parts["Collar"].copy()
    c.rotate(V(0, 0, 0), V(0, 0, 1), -p["TwistDeg"])
    c.translate(V(0, 0, -p["RampRise"] + 0.0))
    print("  %-24s %.4f (must be 0)" % ("control: entry, on floor", c.common(parts["Body"]).Volume))
    CheckClampBand(p)
    CheckPadBore(parts, levels, p)
    # roof notches: walls left around them and sleeve left under them
    # (walls measured at the notch corners, the outermost point of a straight-sided notch)
    nr0, nr1 = p["RoofNotchR"]
    rc = math.hypot(nr1, p["RoofNotchWidth"] / 2)
    under = p["BodyTop"] - p["RoofNotchDepth"] - ((p["FlangeT"] if p["PrintedFlange"] else p["ShimT"]) + p["ClampGap"])
    print("  %-24s r %.1f..%.1f x %.1f deep: %.2f to the bore, %.2f to the collar pocket and %.2f to the plate ID at "
          "the corners, %.2f of sleeve under them" % ("roof notches", nr0, nr1, p["RoofNotchDepth"],
                                                       nr0 - p["SleeveID"] / 2, p["SleeveOD"] / 2 - rc,
                                                       p["PlateID"] / 2 - rc, under))
    if nr0 - p["SleeveID"] / 2 < 0.8 or p["SleeveOD"] / 2 - rc < 0.7 or p["PlateID"] / 2 - rc < 1.0 or under < 2.0:
        raise ValueError("roof notches leave too little wall or sleeve")
    # two cartridges stacked in the magazine
    pitch = levels["StackPitch"]
    upper = [parts[n].copy() for n in cartNames + ["CntFilm"]]
    for s in upper:
        s.translate(V(0, 0, pitch))
    lowerAll = Part.makeCompound([parts[n] for n in cartNames + ["Filter"]])
    stackBad = sum(1 for s in upper[:-1] for n in cartNames + ["Filter"]
                   if s.common(parts[n]).Volume > 1e-3)
    print("  %-24s %d" % ("stack overlaps", stackBad))
    print("  %-24s %.3f" % ("stacked CNT to lower", upper[-1].distToShape(lowerAll)[0]))


def ClampBand(p, sleeveID, jaw):
    """(nominal, worst corner) width of the filter band under a sleeve of bore sleeveID on a lower jaw of radius jaw. The
    worst corner adds up, with no RSS: the smallest filter pushed to one side of the largest collar bore, and the sleeve
    pushed to the other. The jaw is part of the collar (or bonded to it), so its bore never goes further out than the
    sleeve's does there."""
    r, t = p["FilterD"] / 2, p["PrintDiaTol"] / 2
    nominal = min(r, p["SleeveOD"] / 2) - max(sleeveID / 2, jaw)
    collar = p["CollarID"] / 2 + t
    edge = p["FilterDMin"] / 2 - (collar - p["FilterDMin"] / 2)
    bore = sleeveID / 2 + t + (collar - (p["SleeveOD"] / 2 - t))
    return nominal, edge - bore


def CheckClampBand(p):
    """The band of filter the sleeve presses onto the lower jaw. It is a geometry check: no clamp or pull-out test is on
    record, so it cannot say that the band holds the filter."""
    jaw = (p["FlangeID"] if p["PrintedFlange"] else p["ShimID"]) / 2
    nominal, worst = ClampBand(p, p["SleeveID"], jaw)
    area = math.pi * ((p["FilterD"] / 2) ** 2 - max(p["SleeveID"] / 2, jaw) ** 2)
    print("  %-24s r %.1f..%.1f, %.2f wide, %.0f mm^2" % ("clamp band", p["SleeveID"] / 2, p["FilterD"] / 2, nominal, area))
    print("    worst corner %.2f: a %.0f mm filter and the sleeve pushed apart in the collar, printed diameters +-%.2f "
          "(ASSUMED)" % (worst, p["FilterDMin"], p["PrintDiaTol"]))
    print("    whether this band holds the filter: NOT PROVEN, no clamp test is on record")
    if p["SleeveID"] / 2 - jaw < -1e-9:
        raise ValueError("the lower jaw (r %.1f) ends outside the sleeve bore: part of the sleeve presses on nothing" % jaw)
    if nominal < p["ClampBandMin"] - 1e-9 or worst <= 0:
        raise ValueError("clamp band %.2f (worst corner %.2f) is under %.2f" % (nominal, worst, p["ClampBandMin"]))


def BuildPadGauge(p, levels):
    """The pad check's stand-in for the pad, in place on a cartridge: a plug of the pad's radius, whose bottom sits where
    the pad's does with the ring seated, under a flange that rests on the steel plate as the head's ring does."""
    z = levels["RingFace"]
    g = Annulus(p["GaugeHoleR"], p["GaugeFlangeR"], z, z + p["GaugeFlangeT"])
    return g.fuse(Annulus(p["GaugeHoleR"], p["PadR"], z - p["PadBelowRing"], z)).removeSplitter()


def CheckPadBore(parts, levels, p):
    """The planned pad goes into the body's bore and inside the stencil's thick rim."""
    clear = p["SleeveID"] / 2 - p["PadR"]
    gauge = BuildPadGauge(p, levels)
    names = [n for n in ("Shim", "Collar", "Body", "Plate", "Filter") if n in parts]
    ov = sum(gauge.common(parts[n]).Volume for n in names)
    off = []
    for d in (clear - 0.05, clear + 0.05):
        g = gauge.copy()
        g.translate(V(d, 0, 0))
        off.append(g.common(parts["Body"]).Volume)
    print("  %-24s r %.1f (planned, not cast) in the bore r %.1f: %.2f radial, %.2f with a bore printed %.2f small" % (
        "pad", p["PadR"], p["SleeveID"] / 2, clear, clear - p["PrintDiaTol"] / 2, p["PrintDiaTol"]))
    print("    in place: overlap %.4f, %.2f above the filter; moved %.2f aside: %.4f (must be 0), %.2f aside: %.4f (must "
          "be > 0)" % (ov, gauge.distToShape(parts["Filter"])[0], clear - 0.05, off[0], clear + 0.05, off[1]))
    pat, _ = StencilPattern(p)
    if pat is not None:
        # the pattern's thick rim starts where its thinned floor ends: the lowest flat face above the bottom
        flat = [f for f in pat.Faces if f.BoundBox.ZLength < 1e-6 and f.BoundBox.ZMin > 1e-3]
        foot = min(flat, key=lambda f: f.BoundBox.ZMin).BoundBox.XMax
        print("    to the foot of the stencil's thick rim (r %.2f): %.2f radial" % (foot, foot - p["PadR"]))
    if clear < p["PadBoreMin"] or ov > 1e-3 or off[0] > 1e-6 or off[1] <= 0:
        raise ValueError("the pad (r %.1f) does not go into the body's bore (r %.1f)" % (p["PadR"], p["SleeveID"] / 2))


def Save(parts, outDir, docName, stepNames=("Body", "Collar", "Plate", "Mask")):   # the shim is not used (6-06)
    os.makedirs(outDir, exist_ok=True)
    doc = FreeCAD.newDocument(docName)
    for name, shape in parts.items():
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shape
    doc.recompute()
    fcstd = os.path.join(outDir, docName + ".FCStd")
    doc.saveAs(fcstd)
    for name in stepNames:
        if doc.getObject(name):
            Part.export([doc.getObject(name)], os.path.join(outDir, "%s_%s.step" % (docName, name)))
    print("Saved", fcstd)
    FreeCAD.closeDocument(doc.Name)


def BuildSpanner(p):
    """Hand tool that turns the collar through its rim notches.

    Built in place, below the cartridge, as it engages during assembly: ring face
    on the flange underside, teeth up in the notches, wings 1 mm clear of the body.
    """
    zc = p["StencilT"] + p["SeatGap"]
    ringID, ringOD, t = 80.0, p["CollarOD"] - 0.5, p["SpannerT"]
    s = Annulus(ringID / 2, ringOD / 2, zc - t, zc)
    rc, sc = p["ToothRadialClear"], p["ToothSideClear"]
    notchMidR = (p["CollarID"] + p["CollarOD"]) / 4
    toothDeg = ArcDeg(p["NotchWidth"] - 2 * sc, notchMidR)
    tipDeg = ArcDeg(p["NotchWidth"] - 2 * sc - 2 * p["ToothTipNarrow"], notchMidR)
    zTip = zc + p["NotchDepth"] - 0.2              # tooth top, 0.2 mm short of the notch roof
    for i in range(p["NotchCount"]):
        a = i * 360.0 / p["NotchCount"]
        s = s.fuse(Sector(p["CollarID"] / 2 + rc, p["CollarOD"] / 2 - rc,
                          zc - 0.5, zTip - 0.5, a - toothDeg / 2, a + toothDeg / 2))
        s = s.fuse(Sector(p["CollarID"] / 2 + rc, p["CollarOD"] / 2 - rc,
                          zTip - 0.6, zTip, a - tipDeg / 2, a + tipDeg / 2))
    for a in (30.0, 210.0):        # between notches
        wing = Part.makeBox(66.0 - 44.0, 22.0, t - 1.0, V(44.0, -11.0, zc - t))
        s = s.fuse(Rotated(wing, a))
    return s.removeSplitter()


def ToBed(shape, flip=False):
    s = shape.copy()
    if flip:
        s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    s.translate(V(0, 0, -s.BoundBox.ZMin))
    return s


def ExportPrintSet(p, outDir):
    """Print-oriented STEP files: each part sits on z = 0 as it should be printed."""
    os.makedirs(outDir, exist_ok=True)
    parts, _ = Build(p)
    spanner = BuildSpanner(p)
    print("  spanner/collar overlap %.4f, spanner/body overlap %.4f, spanner to body %.3f, "
          "spanner to CNT %.3f" % (spanner.common(parts["Collar"]).Volume,
                                   spanner.common(parts["Body"]).Volume,
                                   spanner.distToShape(parts["Body"])[0],
                                   spanner.distToShape(parts["CntFilm"])[0]))
    files = {
        FileNames["Body"] + ".step": ToBed(parts["Body"], flip=True),       # plate face on the bed
        FileNames["PlateStandIn"] + ".step": ToBed(parts["Plate"]),         # printed fit-test stand-in
        FileNames["Spanner"] + ".step": ToBed(spanner),                     # back on the bed, teeth up
    }
    # remove collars from earlier exports so a stale gap value cannot be printed
    for old in os.listdir(outDir):
        if old.startswith("6-02_Collar_gap") and old.endswith(".step"):
            os.remove(os.path.join(outDir, old))
    # owner, 2026-11-05: the six-lug ramped collar at locked gap -0.10 has the right
    # feel, so it is the one collar exported (Squeeze 0.1 against ClampGap 0.0).
    # Add values here to print a bracket again.
    for s in p["PrintSqueezes"]:
        q = dict(p)
        q["Squeeze"] = s
        collar = Build(q)[0]["Collar"]
        gap = p["ClampGap"] - s
        files[FileNames["Collar"] % gap + ".step"] = ToBed(collar)  # flange on the bed
    for name, shape in files.items():
        err = GeometryErrors(shape)
        if err:
            raise RuntimeError("%s fails the geometry self-check: %s" % (name, err))
        target = os.path.join(outDir, name)
        shape.exportStep(target)
        # read the file back: a shape can pass in memory and fail after STEP export
        back = Part.read(target)
        err = GeometryErrors(back)
        if err or len(back.Solids) != 1 or abs(back.Volume - shape.Volume) > 1e-3 * shape.Volume:
            raise RuntimeError("%s fails after STEP round trip: solids=%d vol %.1f vs %.1f; %s" %
                               (name, len(back.Solids), back.Volume, shape.Volume, err[:200]))
        bb = shape.BoundBox
        print("  %-56s %6.1f x %6.1f x %5.2f mm  self-check ok, re-import ok" %
              (name, bb.XLength, bb.YLength, bb.ZLength))


def ExportLobeMask(p, outDir):
    """The lobe hold mask in print orientation (stencil on the bed, 0.4 mm nozzle, 0.1 mm first layer)."""
    parts, _ = Build(p)
    name = FileNames["Mask"] + ".step"
    shape = ToBed(parts["Mask"])
    err = GeometryErrors(shape)
    if err:
        raise RuntimeError("%s fails the geometry self-check: %s" % (name, err))
    target = os.path.join(outDir, name)
    shape.exportStep(target)
    back = Part.read(target)
    if GeometryErrors(back) or len(back.Solids) != 1 or abs(back.Volume - shape.Volume) > 1e-3 * shape.Volume:
        raise RuntimeError("%s fails after STEP round trip" % name)
    bb = shape.BoundBox
    print("  %-56s %6.1f x %6.1f x %5.2f mm  self-check ok, re-import ok" % (name, bb.XLength, bb.YLength, bb.ZLength))


def PlateDxf(p, path):
    """Flat pattern of the steel plate for a metal laser-cutting service: an ASCII R12 DXF
    in mm on layer CUT, the format tools/check_dxf.py reads back. The bore is a circle; the outline
    is a closed 360-segment polygon (chord error under 0.002 mm), because check_dxf.py reads bulged
    polylines as obrounds and cannot size a full-circle outline. Cut from PlateT sheet: G90
    galvanized steel 0.030 in (any magnetic steel of that thickness works)."""
    ro, d = p["PlateOD"] / 2, p["PlateID"]
    n = 360
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4",
           "9", "$EXTMIN", "10", "0.0", "20", "0.0", "30", "0.0",
           "9", "$EXTMAX", "10", "%.4f" % (2 * ro), "20", "%.4f" % (2 * ro), "30", "0.0",
           "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES",
           "0", "POLYLINE", "8", "CUT", "66", "1", "10", "0.0", "20", "0.0", "30", "0.0", "70", "1"]
    for i in range(n):
        a = 2 * math.pi * i / n
        out += ["0", "VERTEX", "8", "CUT", "10", "%.4f" % (ro + ro * math.cos(a)),
                "20", "%.4f" % (ro + ro * math.sin(a)), "30", "0.0"]
    out += ["0", "SEQEND", "8", "CUT",
            "0", "CIRCLE", "8", "CUT", "10", "%.4f" % ro, "20", "%.4f" % ro, "30", "0.0", "40", "%.4f" % (d / 2),
            "0", "ENDSEC", "0", "EOF"]
    open(path, "w", encoding="ascii", newline="\n").write("\n".join(out) + "\n")
    print("  %s: OD %.1f, ID %.1f, %.3f mm magnetic steel" % (os.path.basename(path), 2 * ro, d, p["PlateT"]))


Variants = (
    (FileNames["ModelShim"], {}),                                    # bonded stainless shim
    (FileNames["ModelPrintedFlange"], {"PrintedFlange": True}),      # collar with printed jaw
)


def Main():
    here = os.path.dirname(os.path.abspath(__file__))
    cad = os.path.join(os.path.dirname(here), "CAD")
    outDir = os.path.join(cad, "06_filter_cartridge")
    for docName, override in Variants:
        p = dict(P)
        p.update(override)
        print("==== %s" % docName)
        parts, levels = Build(p)
        Check(parts, levels, p)
        Save(parts, os.path.join(outDir, "model"), docName)
    print("==== print set (printed flange, 0.4 mm nozzle)")
    p = dict(P)
    p["PrintedFlange"] = True
    ExportPrintSet(p, outDir)
    print("==== plate flat pattern (laser-cut steel)")
    for old in os.listdir(outDir):          # a renamed or re-thicknessed plate must not linger
        if old.startswith("6-04_Plate_") and old.endswith(".dxf"):
            os.remove(os.path.join(outDir, old))
    PlateDxf(p, os.path.join(outDir, FileNames["PlateDxf"] + ".dxf"))
    print("==== lobe hold variant (issue 230)")
    q = dict(P)
    q.update(LobeVariant)
    parts, levels = Build(q)
    Check(parts, levels, q)
    maskDir = os.path.join(cad, "07_mask")
    Save(parts, maskDir, FileNames["ModelMask"], stepNames=())   # the cartridge is unchanged; mask STEP below
    ExportLobeMask(q, maskDir)


Main()
