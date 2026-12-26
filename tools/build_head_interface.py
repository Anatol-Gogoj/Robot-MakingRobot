# Builds the gantry head and dispense interface of issue 274: the Gripper-A and Gripper-B envelopes as radius by
# height, the obstacles the head must never touch, the keep-out zones a firmware move gate in G0_G1.cpp and both UIs
# enforce, and a reference implementation of that gate with test vectors. docs/head/INTERFACE.md is the prose; every
# number it quotes comes from here, and every number here carries a source tag:
#   MEAS    measured on the machine or the part (who and when in the note)
#   CAD     taken from a CAD model or another generator in tools/
#   PHOTO   photo estimate (2026-11-20 flip study, dims.md, or build_tip_cap.py's machine values)
#   UNMEAS  not measured: a placeholder that lets the geometry build. Checks that depend on one say so and only warn
#   DERIV   derived here from the others (the arithmetic is in the note or the check report)
#   LIST    taken from a vendor listing or data sheet (the head camera's parts)
#
# Run with FreeCAD's console:  "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_head_interface.py
# Writes CAD/16_head_interface/: 16-00_Head_interface_v01.FCStd, 16-01_Envelope_GripperA_v01_ref.step and
# 16-02_Envelope_GripperB_v01_ref.step (each envelope in the head frame), 16-00_Head_interface_v01_assembly.step
# (obstacles at B0, the Gripper-B envelope and the head camera at a tower pick, machine frame),
# 16-03_Head_camera_v01_ref.step (the head camera of issue 295 as three boxes and the light as a prism, head frame, designer's azimuths) and
# 16-00_Head_interface_v01_checks.txt (inputs, envelopes, soft limits, the zone table, the gate tests, the checks). Through tools/keepout_table.py it also
# writes the zone table where the firmware gate and the UIs read it (issue 285): the PROGMEM header
# firmware/Marlin-2.1.2.7/Marlin/src/feature/keepout_zones.h, the RMR-KEEPOUT block of ui/RMR_Controller.html and
# ui/RMR_Touch.html, and ui/tests/keepout-vectors.json (the reference gate's answers, for the ports' tests).
# Exits non-zero if a check fails.
#
# Frames.
#   Machine (native) X, Y, Z, B in mm as Marlin keeps them after homing; G92 and M206 offsets do not apply. X and Y are
#   the head axis. Z0 is the top of travel and Z grows downward. B0 is the syringe block up and B grows downward.
#   Heights h are mm above the table. The head top stands HeadTopAtZ0 above the table at Z0, so at Z it is at
#   HeadTopAtZ0 - Z, and everything on the head moves with it.
#   Head frame (the envelope STEPs): head axis on z, z = 0 at the head top, z negative below it.
#   Stowage frame: build_mask_stowage.py's x (from the strip's left edge, machine +X to the right), y (from the inner
#   front wall toward the back) and z (= h). Machine X = x + StripX0; machine Y depends on YZeroAtBack.
#   Tip frame: build_tip_cap.py's, origin at the syringe tip end at B0, u along the dispenser shelf toward the B post,
#   v across it (machine X), z up. Machine Y = ChuckY + USign * u.

import math
import os
import sys

import FreeCAD
import Part

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keepout_table  # noqa: E402  (FreeCAD-free writer of the firmware and UI tables)

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
OutDir = os.path.join(Root, "CAD", "16_head_interface")
Stem = "HeadInterface"  # FreeCAD document name
ModelName = "16-00_Head_interface_v01"  # the FCStd, _assembly.step and _checks.txt
EnvAName = "16-01_Envelope_GripperA_v01_ref.step"
EnvBName = "16-02_Envelope_GripperB_v01_ref.step"
CamName = "16-03_Head_camera_v01_ref.step"


def LoadGenerator(name):
    """Run a tools/ generator up to its final Main() call and return its namespace."""
    path = os.path.join(Here, name)
    src = open(path, encoding="utf-8").read()
    ns = {"__file__": path}
    exec(compile(src[:src.rindex("\nMain()")], name, "exec"), ns)
    return ns


# build_mask_stowage.py brings build_filter_cartridge.py with it
Sto = LoadGenerator("build_mask_stowage.py")
SL = Sto["L"]
Tip = LoadGenerator("build_tip_cap.py")
TP = Tip["P"]

Inputs = []     # (name, value, tag, note) for the report
Vectors = []    # gate test vectors for the firmware and UI ports (keepout_table.py writes them)


def Vector(name, head, zones, p0, p1, homed, got):
    """Record a reference answer. zones: a list of zone names, or None for the head's whole table."""
    Vectors.append({"name": name, "head": head, "zones": zones, "p0": list(p0), "p1": list(p1), "homed": homed,
                    "want": got})


def N(name, value, tag, note):
    Inputs.append((name, value, tag, note))
    return value


# ---------------------------------------------------------------- inputs
G = {}
G["HeadTopAtZ0"] = N("HeadTopAtZ0", 20.0 * 25.4, "MEAS",
                     "owner 2026-11-16: Gripper-A's C-collar on the Z extrusion, 20.0 in above the table at Z0; "
                     "Gripper-B's top is assumed in the same place")
G["ZTravel"] = N("ZTravel", 10.0 * 25.4, "MEAS", "owner 2026-11-16: about 10 in of mechanical Z travel, not exact")
G["ZMaxA"] = N("ZMaxA", 186.0, "MEAS", "Configuration.h Z_MAX_POS: Gripper-A's fingers bottom out in the spin coater")
G["BMax"] = N("BMax", 295.0, "CAD", "Configuration.h J_MAX_POS")
G["XMax"] = N("XMax", 770.0, "MEAS", "Configuration.h X_BED_SIZE")
G["YMax"] = N("YMax", 200.0, "MEAS", "Configuration.h Y_BED_SIZE (150 unless X >= 350, claude.md)")
G["Margin"] = N("Margin", SL["HeadMargin"], "CAD", "build_mask_stowage.py HeadMargin: zones grow by this, "
                "radially and vertically")
# Gripper-B (the size the owner will build). Gripper-B envelope measured from the designer's assembly model
# (2026-11-16), published with the designer's OK (2026-11-28), per solid: each solid's largest radius
# about the head axis applied over its whole height, so the steps are conservative. Heights below the head top, which
# is the top of the servo jig. These radii are what the zones use. The head's CAD is in the repo too, with the designer's
# agreement: CAD/20_gripper_b/R210_redesign (#519); these numbers stay as measured until the head lead re-measures them from it.
G["BTopToRingSeated"] = N("BTopToRingSeated", 113.4, "CAD", "assembly model: ring underside 113.4 below the head top, "
                          "ring seated on the legs")
G["BRingFloat"] = N("BRingFloat", 2.1, "CAD", "the ring sits 2.1 higher on the head in the designer's stacking "
                    "preview (pad 5.9 below the ring face there, 3.8 in the assembly model; legs 0.675 below it there, "
                    "1.4 above it in the assembly model); 396.7 = 508.0 - 111.3 is that raised state")
G["BPadDepth"] = N("BPadDepth", 117.2, "CAD", "Ecoflex pad bottom below the head top: 113.4 + 3.8 (assembly) = "
                   "111.3 + 5.9 (preview); the same in both, so it is the number the Z limit uses")
# Head-fixed tiers: (name, r, top of tier below the head top, bottom of tier below the head top)
G["BRTop"] = N("BRTop", 60.1, "CAD", "carriages, spring tubes, chord pins, servo jig: r 60.05")
G["BRBody"] = N("BRBody", 87.7, "CAD", "body r 86.89 over z 30.2..71.7 of the assembly; racks r 83.74 retracted, "
                "+4.0 extended (as modelled) = 87.7")
G["BRLegs"] = N("BRLegs", 74.2, "CAD", "three legs r 74.18 (sectors about +-8 deg), ring r 65.27 elsewhere; they ride "
                "on the ring, from the ring face up 21.9 (113.4 - 91.5)")
G["BLegsH"] = N("BLegsH", 21.9, "CAD", "legs band above the ring face (seated: ring underside 113.4 to the body's "
                "bottom 91.5 below the head top)")
G["BRPad"] = N("BRPad", 40.0, "CAD", "Ecoflex pad, r 40.0, head-fixed, up to the ring face")
# The ring's ball pairs (the lobe hold, build_filter_cartridge.py's head floating ring: BallR 58.5, BallD 4.0, so
# r 56.5..60.5) hang BallProtrusion below the ring face and ride with it. They are not in the designer's model, which
# has nothing but the pad below the ring face; they are the head-side half of the lobe hold coupling.
G["BBallsBelowRing"] = N("BBallsBelowRing", Sto["CartP"]["BallProtrusion"], "CAD", "build_filter_cartridge.py "
                         "BallProtrusion: the ring's ball pairs hang this far below the ring face")
G["BRBalls"] = N("BRBalls", Sto["CartP"]["BallR"] + Sto["CartP"]["BallD"] / 2, "CAD", "build_filter_cartridge.py "
                 "BallR + BallD / 2: the ball pairs' outer radius")
G["MastAbove"] = N("MastAbove", SL["MastTop"] - 20.0 * 25.4, "UNMEAS",
                   "how far anything moving with Z (the Z extrusion, carriage) stands above the head top; placeholder "
                   "build_mask_stowage.py MastTop 560 - 508; radius 50 from its HeadMastR")
# The head sensor zone (issue 295, docs/head/INTERFACE.md section 13): every sensor, bracket and cable exit on the head
# stays inside SensorR about the head axis and above P + SensorAboveP. The gate is axisymmetric, so the envelope covers
# the zone as a full circle, whatever the camera's azimuth (issue 341): the body tier (r BRBody = SensorR) covers it up
# to the body's top, 50 below the head top, and the sensor tier covers it from there to the head top. The sensor tier
# replaces the carriages tier (BRTop, r 60.1, the same heights), which lies inside it. It starts at the body's top, not
# at the zone's floor, so the tiers stay disjoint and a refusal is named after the tier that causes it. SensorZoneCheck
# checks the union. The zone runs on up to the Z carriage; above the head top the mast tier stands for that until the
# Z carriage and X beam are measured (#349), so the sensor tier's top is provisional.
G["SensorR"] = N("SensorR", G["BRBody"], "DERIV", "head sensor zone radius: the body tier's radius (issue 295)")
G["SensorAboveP"] = N("SensorAboveP", G["BPadDepth"] - G["BTopToRingSeated"] + 25.0, "DERIV",
                      "head sensor zone floor above the pad bottom P: F + 25, F the seated ring underside = P + 3.8 "
                      "(issue 295); storage lead: the lowest storage pick has P = 302.14, so the zone stays above about "
                      "h 330.9, and nothing in storage stands there inside r 89.7")
BHeadFixed = [("mast", SL["HeadMastR"], -G["MastAbove"], 0.0),
              ("sensor", G["SensorR"], 0.0, 50.0),
              ("body", G["BRBody"], 50.0, 91.5)]
# Issue 274's radii (from the same assembly, F = ring underside): the envelope must cover each of them
Issue274 = [(40.0, -3.8, 0.0), (74.2, 0.0, 24.0), (83.7, 25.0, 50.0), (86.9, 50.0, 63.4), (60.0, 63.4, 113.4)]
# Gripper-A: CAD/14_gripper_a/ holds parts only, each in its own frame, and no assembly STEP; the base, mount, knuckle,
# finger back and servo have no STEP at all. Measured: the rubber pad overmold (14-21 v08) r 58.7 over 51.6 of height
# at the bottom, the top plate (v18) r 53.6 about its bore.
G["APadR"] = N("APadR", 58.7, "CAD", "14-21_Pad_overmold_v08_1pcs_cast_Ecoflex-00-10.STEP: disc r 46.6, tabs to r 58.7")
G["APadH"] = N("APadH", 51.6, "CAD", "same file, y -1.6..50.0")
G["ATopR"] = N("ATopR", 53.6, "CAD", "14-02_Top_v18_1pcs_N0.6_PET-CF.STEP: 100 x 37 plate, corners r 53.6 from its bore")
G["AR"] = N("AR", 65.0, "UNMEAS", "placeholder radius for the whole of Gripper-A above the pad: fingers, knuckles and "
            "servo have no STEP; 58.7 measured, rounded up with an allowance for the open fingers")
# Spin coater and chuck
G["ChuckTop"] = N("ChuckTop", 140.0, "UNMEAS", "chuck top above the table; placeholder: the lowest height at which "
                  "Gripper-B's pad reaches it within the Z travel less the margin, 508.0 - 117.2 - (254.0 - 2.0) = "
                  "138.8, rounded up")
G["ChuckR"] = N("ChuckR", 110.0, "UNMEAS", "planned magnet chuck for a substrate up to about 220 (owner 2026-11-24, "
                "issue 251; the owner is unsure of the figure)")
G["ChuckX"] = N("ChuckX", 111.0, "UNMEAS", "chuck axis X; placeholder: the Stamp block's press pose stSX in "
                "RMR_Controller.html; whether it matches the spin coater as placed now is not known")
G["ChuckY"] = N("ChuckY", 23.0, "UNMEAS", "chuck axis Y; placeholder: the Stamp block's stSY")
G["RimR"] = N("RimR", 126.5, "CAD", "planned catch basin "
              "CAD/11_spin_coater/11-01_Catch_basin_242mm_v01_1pcs_N0.6_PET-CF.STEP: wall outer r 126.5 from z 35 "
              "to its top (probed); today's bowl is r %.0f +-%.1f (PHOTO, build_tip_cap.py BowlRimR)"
              % (TP["BowlRimR"], TP["BowlRimUnc"]))
G["RimIn"] = N("RimIn", 121.0, "CAD", "same file: wall inner r 121.0 (the 242 mm bore)")
G["RimAboveChuck"] = N("RimAboveChuck", TP["RimAboveChuck"], "PHOTO", "build_tip_cap.py RimAboveChuck, today's bowl; "
                       "for the planned basin it depends on the chuck's height on its post (UNMEAS)")
G["PressOver"] = N("PressOver", 0.0, "UNMEAS", "pad overtravel allowed at a bare chuck: 0 until the press force is "
                   "characterised; anything on the chuck makes the press shallower")
# Syringe block (tip frame; build_tip_cap.py and the flip study's dims.md, photo)
G["TipAboveChuckB0"] = N("TipAboveChuckB0", 281.0, "PHOTO", "tip end above the chuck at B0, dims.md (+-56)")
G["DoseAboveChuck"] = N("DoseAboveChuck", TP["DispenseAboveChuck"], "PHOTO", "build_tip_cap.py DispenseAboveChuck: "
                        "tip end above the chuck top during a dose")
G["UncapAboveChuck"] = N("UncapAboveChuck", 63.0, "CAD", "CAD/10_dispense/10-10_Tip_cap_v03_checks.txt: uncap and "
                         "recap with the tip at least 63 above the chuck top")
G["CapBelowTip"] = N("CapBelowTip", 39.2, "CAD", "10-10_Tip_cap_v03_checks.txt: the cap's swing reaches 39.2 below "
                     "the tip end")
G["CapReach"] = N("CapReach", 76.2, "CAD", "10-10_Tip_cap_v03_checks.txt: parked open, at most 76.2 from the "
                  "syringe axis")
G["ShelfU"] = N("ShelfU", (-48.5, 178.0), "PHOTO", "dims.md: shelf free end 48.5 past the barrel axis; the post "
                "(2 x 2020, centre u 188) starts at 178")
G["ShelfV"] = N("ShelfV", 42.5, "PHOTO", "dims.md: shelf rails 65 c-c, 2020: +-42.5 across")
G["BlockTopAboveTip"] = N("BlockTopAboveTip", 507.0, "PHOTO", "dims.md: tip to Motor 2 top")
G["PostU"] = N("PostU", (178.0, 198.0), "PHOTO", "dims.md: B post centre u 188, 20 deep along u")
G["PostV"] = N("PostV", 20.0, "PHOTO", "2 x 2020 post, +-20 across")
G["PostZ"] = N("PostZ", (-159.0, 342.0), "PHOTO", "dims.md: B nut block -330 and post top +171 against the tip "
               "at -171 (shelf frame)")
G["ColumnU"] = N("ColumnU", (140.0, 236.0), "UNMEAS", "fixed B column around the post; placeholder 96 square")
G["ColumnV"] = N("ColumnV", 48.0, "UNMEAS", "its half width")
G["ColumnZ"] = N("ColumnZ", (-159.0, -99.0), "PHOTO", "dims.md: frame top front rail -330 to B column top plate "
                 "-270, against the tip at -171")
G["USign"] = N("USign", 1, "UNMEAS", "+1 if the B post lies toward machine +Y from the syringe axis")
# B chain: the cables that ride the B carriage (C motor, C_MIN, C_MAX, P2 servo, barrel probe), from the control box
# lead through the head lead, 2026-11-28
G["BChainR"] = N("BChainR", 75.0, "DERIV", "B chain bend radius: at least 10 x the motor cable OD (rule of thumb)")
G["BChainH"] = N("BChainH", 15.0, "DERIV", "B chain link height (15 tall)")
G["BChainW"] = N("BChainW", 32.0, "DERIV", "B chain inner width with a divider: 1.15 x 23.5 laid flat, plus the divider")
G["BChainWall"] = N("BChainWall", 6.0, "UNMEAS", "B chain side plates, both sides together")
G["BChainLen"] = N("BChainLen", G["BMax"] / 2 + math.pi * 75.0, "DERIV", "fixed end at mid-stroke: 295 / 2 + pi x 75 "
                   "= 383 (rule of thumb)")
G["BChainU"] = N("BChainU", 198.0, "UNMEAS", "near face of the chain's loop along u: placeholder, just past the B post")
G["BChainTopAboveTip"] = N("BChainTopAboveTip", 200.0, "UNMEAS", "the chain's moving end above the tip end, on the "
                           "carriage; placeholder")
# Stowage frame to machine
G["StripX0"] = N("StripX0", 350.0, "UNMEAS", "machine X of the strip's left edge, owner's belief 2026-11-19; "
                 "#275 publishes this constant: import it from there once it lands")
G["YZeroAtBack"] = N("YZeroAtBack", True, "MEAS", "owner 2026-12-03: seen from the operator's front, Y_MIN is at "
                     "the machine's rear (X_MIN at its left), so Y_MIN is the head's rearmost reach")
G["MemberY"] = N("MemberY", (-20.0, 0.0), "UNMEAS", "front middle member in the stowage frame: a 2020 just in front "
                 "of the inner front wall")
G["MemberZ"] = N("MemberZ", (SL["MiddleMemberZ"], SL["MiddleMemberZ"] + 20.0), "CAD",
                 "ADR-0015: front middle member z 335 to 355")


# ---------------------------------------------------------------- head sensor zone and camera (issue 295)
# The head sensor zone (docs/head/INTERFACE.md section 13): sensors, their brackets and cable exits stay inside
# SensorR about the head axis and above P + SensorAboveP (P = Gripper-B's pad bottom), fixed to the head through our
# adapter on the Z carriage. The camera is the sensors lead's split camera (owner OK 2026-12-02) at the head lead's
# pose, in the designer's frame (owner 2026-12-03: designer +x = machine -X, designer +y = machine +Y). Its numbers
# live in Cam, not in Inputs: Inputs feeds the placeholder list of the generated firmware header, and the camera
# changes nothing in the zone table. The zone's own bounds (SensorR, SensorAboveP) are in Inputs since issue 341,
# because the gate's sensor tier is built from them. Heights are above the pad bottom P.
WithCamera = True   # False leaves the camera out of the checks and the CAD
Cam = {}


def CI(name, value, tag, note):
    Cam[name] = (value, tag, note)
    return value


CI("SensorR", G["SensorR"], "DERIV", "Inputs SensorR: the checked body tier's radius (section 3)")
CI("SensorAboveP", G["SensorAboveP"], "DERIV", "Inputs SensorAboveP: F + 25, F the seated ring underside = P + 3.8")
CI("AxisR", 74.0, "DERIV", "head lead's fit to the Gripper-B v33 assembly model: optical axis radius")
CI("AxisAz", 121.0, "DERIV", "designer-frame azimuth, the middle of the free sector 80..162 (owner 2026-12-04, "
   "#369; was 338, where the bridge hit the C2-parked UV lid while stamping, #365)")
CI("FreeSector", (80.0, 162.0), "DERIV", "free sector at r 75 in the designer's frame (#369), clear of the legs (52..68, "
   "172..188, 292..308), racks (18..22, 198..202) and body bar ends (16..22, 196..202). The held mask's label ear "
   "(LabelEarAz) lies inside it in plan, and the camera clears the ear in height (HeldEarCheck, #530)")
# The mask generator's azimuths (strip frame: front = 270) turned into the designer's by the head's mounting, so the ear
# at the front, machine +Y, is at 90 here. It stood at 270, the rear, until #530.
CI("LabelEarAz", (Sto["CartP"]["LabelAngle"] - Sto["Gen"]["HeadMountDeg"]) % 360.0, "DERIV",
   "the held mask's label ear, toward the front, machine +Y (#240, #530)")
CI("LensFront", 32.0, "DERIV", "lens front above P (F + 28.2)")
CI("OpticalCentre", 35.0, "DERIV", "optical centre above P (head lead)")
CI("LensW", 14.0, "LIST", "M12 lens barrel, 14 x 14 bounding square")
CI("LensH", 25.0, "UNMEAS", "board to lens front, 20 to 25 (12 mm M12 lens, not chosen): the upper end")
CI("BoardRad", 24.0, "LIST", "Arducam B0262 board, 24 along the radius (B0452 discontinued, #295 2026-12-03)")
CI("BoardTan", 25.0, "LIST", "the same board, 25 across the radius")
CI("BoardT", 10.0, "UNMEAS", "board thickness with its parts, about 10: ASSUMED until the mount drawing is in hand")
CI("BridgeR", 74.3, "DERIV", "Arducam B0278 CSI-to-USB bridge on edge above the sensor board: centre radius")
CI("BridgeBottom", 68.8, "DERIV", "bridge bottom above P (F + 65)")
CI("BridgeSize", (16.0, 38.0, 38.0), "LIST", "B0278 38 x 38 x 16: 16 along the radius, 38 across it, 38 tall")
CI("LedR", 74.0, "DERIV", "amber light centre radius (owner 2026-12-04, #346); 13 deg from the axis, at CAD 108")
CI("LedPlan", ((60.3, -34.1), (80.2, -34.1), (83.0, -10.3), (83.0, -8.1), (60.3, -8.1)), "CAD",
   "the light's plan outline, (along, across) the radius: star, heat plate with its flange, diffuser cap and screw "
   "heads of tools/build_camera_holder.py, rounded outward (#346); that generator checks its light stays inside")
CI("LedAboveP", (29.3, 51.5), "CAD", "the light's height range above P: diffuser cap bottom to flange top (#346)")


def CameraParts(az, tanSign=1.0):
    """The camera as boxes, and the light as a prism, in the head frame (z from the head top, up +), head axis at the origin. Each box is built
    with the radius along +x and turned to azimuth az. tanSign -1 mirrors the across-radius offsets, for a frame
    mirrored in x (the machine frame: designer azimuth t becomes 180 - t)."""
    p = -G["BPadDepth"]

    def Box(r0, r1, t0, t1, z0, z1):
        t0, t1 = sorted((tanSign * t0, tanSign * t1))
        s = Part.makeBox(r1 - r0, t1 - t0, z1 - z0, V(r0, t0, p + z0))
        s.rotate(V(0, 0, 0), V(0, 0, 1), az)
        return s

    a = Cam["AxisR"][0]
    lw, lh = Cam["LensW"][0], Cam["LensH"][0]
    lf = Cam["LensFront"][0]
    br, bt = Cam["BoardRad"][0], Cam["BoardTan"][0]
    bR = Cam["BridgeR"][0]
    bRad, bTan, bH = Cam["BridgeSize"][0]
    def Prism(plan, z0, z1):
        pts = [V(r, tanSign * t, p + z0) for r, t in plan]
        s = Part.Face(Part.makePolygon(pts + pts[:1])).extrude(V(0, 0, z1 - z0))
        s.rotate(V(0, 0, 0), V(0, 0, 1), az)
        return s

    return [("CamLens", Box(a - lw / 2, a + lw / 2, -lw / 2, lw / 2, lf, lf + lh)),
            ("CamBoard", Box(a - br / 2, a + br / 2, -bt / 2, bt / 2, lf + lh, lf + lh + Cam["BoardT"][0])),
            ("CamBridge", Box(bR - bRad / 2, bR + bRad / 2, -bTan / 2, bTan / 2, Cam["BridgeBottom"][0],
                              Cam["BridgeBottom"][0] + bH)),
            ("CamLed", Prism(Cam["LedPlan"][0], *Cam["LedAboveP"][0]))]


def HeldEarCheck(rep, parts):
    """The camera and its light over a held mask (issue 530): the label ear points to the front, inside the camera's free
    sector, and a ball-lobe ear stands at designer azimuth 120, under the camera. So each camera part must stand over the
    mask in height. The label ear's top is the mask's frame top, RingFace - FrameTop under the ring face; the lobe ears'
    magnet bosses are the mask's highest part, LobeGap under it. With the ring raised both are at their highest."""
    levels = Sto["Build"](Sto["MaskP"])[1]
    ring = G["BPadDepth"] - G["BTopToRingSeated"]                       # the seated ring face over P
    label = ring - (levels["RingFace"] - levels["FrameTop"])
    boss = ring - Sto["MaskP"]["LobeGap"]
    raised = boss + G["BRingFloat"]
    rep("  held mask's label ear at designer azimuth %.0f (machine +Y, the front): its top at P%+.2f with the ring seated, "
        "P%+.2f raised; the lobe ears' bosses, its highest part, at P%+.2f and P%+.2f" % (
            Cam["LabelEarAz"][0], label, label + G["BRingFloat"], boss, raised))
    for name, s in parts:
        z0 = s.BoundBox.ZMin + G["BPadDepth"]
        rep.Check(z0 >= raised + G["Margin"], "%-9s bottom P%+.1f, %.2f over the held mask's highest part (ring "
                  "raised; at least %.1f)" % (name, z0, z0 - raised, G["Margin"]))


def CameraChecks(rep, tiers):
    """The camera inside the sensor zone, its parts apart, each part inside the free sector, and each part inside the
    gate's checked envelope (issue 341: the sensor tier covers the zone, so a part outside the envelope is outside the
    zone table). The zone checks are hard checks although some camera sizes are UNMEAS (an exception to the rule at
    the top of this file): the assumed sizes are the head lead's upper bounds, and a part that leaves the zone with
    them is a real conflict to resolve."""
    rep("Head sensor zone and camera (issue 295; heights above the pad bottom P, designer-frame azimuths). Hard checks "
        "although LensH and BoardT are UNMEAS: a part that leaves the zone with the assumed sizes fails")
    for name, (value, tag, note) in Cam.items():
        rep("  %-14s %-18s %-6s %s" % (name, value if not isinstance(value, float) else "%.2f" % value, tag, note))
    p = -G["BPadDepth"]
    rMax, zMin = Cam["SensorR"][0], Cam["SensorAboveP"][0]
    parts = CameraParts(Cam["AxisAz"][0])
    lo, hi = Cam["FreeSector"][0]
    for name, s in parts:
        r = max(math.hypot(v.X, v.Y) for v in s.Vertexes)
        z0, z1 = s.BoundBox.ZMin - p, s.BoundBox.ZMax - p
        rep.Check(r <= rMax + 1e-6 and z0 >= zMin - 1e-6, "%-9s r %.2f (margin %.2f to r %.1f), P%+.1f..P%+.1f "
                  "(floor P%+.1f)" % (name, r, rMax - r, rMax, z0, z1, zMin))
        azs = [math.degrees(math.atan2(v.Y, v.X)) % 360.0 for v in s.Vertexes]
        rep.Check(lo <= min(azs) and max(azs) <= hi, "%-9s azimuth %.1f..%.1f inside the free sector %.0f..%.0f"
                  % (name, min(azs), max(azs), lo, hi))
        env = LeastRadius(tiers, s.BoundBox.ZMin, s.BoundBox.ZMax)
        rep.Check(env >= r - 1e-6, "%-9s inside the gate's checked envelope: least r %.2f over P%+.1f..P%+.1f, "
                  "margin %.2f" % (name, env, z0, z1, env - r))
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            v = parts[i][1].common(parts[j][1]).Volume
            rep.Check(v < 1e-6, "%s and %s do not overlap (common volume %.3f)" % (parts[i][0], parts[j][0], v))
    HeldEarCheck(rep, parts)
    a, t = Cam["AxisR"][0], math.radians(Cam["AxisAz"][0])
    rep("  optical axis: designer (%.2f, %.2f), machine X %+.2f Y %+.2f from the head axis; %.0f deg from the "
        "label ear; lens front P%+.1f, optical centre P%+.1f" % (
            a * math.cos(t), a * math.sin(t), -a * math.cos(t), a * math.sin(t),
            abs(Cam["AxisAz"][0] - Cam["LabelEarAz"][0]), Cam["LensFront"][0], Cam["OpticalCentre"][0]))


def SensorZoneCheck(rep, tiers):
    """The gate's Gripper-B envelope covers the head sensor zone (issue 341): at least SensorR from P + SensorAboveP to
    the head top, and the carriages (BRTop) that the sensor tier replaced lie inside it. The zone's top is
    provisional: it runs on to the Z carriage, whose place above the head top is not measured (#349)."""
    p = -G["BPadDepth"]
    za = p + G["SensorAboveP"]
    worst = LeastRadius(tiers, za, 0.0)
    rep.Check(worst >= G["SensorR"] - 1e-6, "head sensor zone r %.1f from P%+.1f to the head top P%+.1f inside the "
              "gate's envelope (least r %.2f there; issue 341)" % (G["SensorR"], G["SensorAboveP"], -p, worst))
    worst = LeastRadius(tiers, -50.0, 0.0)
    rep.Check(worst >= G["BRTop"] - 1e-6, "carriages r %.1f at P%+.1f..P%+.1f inside the envelope (least r %.2f)" % (
        G["BRTop"], -p - 50.0, -p, worst))
    rep.Warning("the sensor tier's top is PROVISIONAL: it stops at the head top P%+.1f, and the zone runs on to the Z "
                "carriage, which the mast tier (r %.1f, UNMEAS) stands for until the Z carriage and X beam positions "
                "above the head top are measured (#349)" % (-p, SL["HeadMastR"]))


# ---------------------------------------------------------------- envelopes
def RingBelowTop(raised):
    """The ring face below the head top: 113.4 seated, 111.3 raised."""
    return G["BTopToRingSeated"] - (G["BRingFloat"] if raised else 0.0)


def EnvBState(raised):
    """Gripper-B tiers (name, r, z0, z1) for one ring state, in the head frame (z up from the head top). Head-fixed:
    mast, sensor (the head sensor zone, issue 341), body, and the pad from its bottom up to the ring face.
    Ring-borne (they move with the ring face zR): legs zR..zR + 21.9 and the ball pairs zR - 1.5..zR. The pad comes
    last (the chuck zone's top margin keys on it)."""
    zR = -RingBelowTop(raised)
    out = [(n, r, -b, -a) for n, r, a, b in BHeadFixed]
    out.append(("legs", G["BRLegs"], zR, zR + G["BLegsH"]))
    out.append(("balls", G["BRBalls"], zR - G["BBallsBelowRing"], zR))
    out.append(("pad", G["BRPad"], -G["BPadDepth"], zR))
    return out


def EnvB():
    """The checked envelope the gate uses: per tier, the union over the two ring states, because the firmware cannot
    know the ring state."""
    a, b = EnvBState(False), EnvBState(True)
    return [(ta[0], ta[1], min(ta[2], tb[2]), max(ta[3], tb[3])) for ta, tb in zip(a, b)]


def Covered(tiers):
    """True if the tiers leave no vertical gap from the lowest bottom to the highest top."""
    spans = sorted((t[2], t[3]) for t in tiers)
    reach = spans[0][1]
    for z0, z1 in spans[1:]:
        if z0 > reach + 1e-6:
            return False
        reach = max(reach, z1)
    return True


def EnvA(chuckTop):
    """Gripper-A tiers in the head frame. Its bottom follows from the measured Z limit: at Z 186 its lowest point
    reaches the chuck, so it stands HeadTopAtZ0 - 186 - chuckTop below the head top."""
    depth = G["HeadTopAtZ0"] - G["ZMaxA"] - chuckTop
    return [("mast", SL["HeadMastR"], 0.0, G["MastAbove"]),
            ("body", G["AR"], -(depth - G["APadH"]), 0.0),
            ("pad", G["APadR"], -depth, -(depth - G["APadH"]))]


def EnvSolid(tiers, x=0.0, y=0.0, z=0.0):
    shape = None
    for _, r, z0, z1 in tiers:
        if z1 - z0 < 1e-6:
            continue
        s = Part.makeCylinder(r, z1 - z0, V(x, y, z + z0))
        shape = s if shape is None else shape.fuse(s)
    return shape.removeSplitter()


# ---------------------------------------------------------------- obstacles
# An obstacle is a plan box (x0, x1, y0, y1) in machine X, Y and a height band (h0, h1) above the table; kB = 1 when
# it rides with B (its heights drop by B). A keep-in window (cx, cy, rIn) marks a bowl: a tier may stand below its rim
# only inside the rim.
class Obstacle:
    def __init__(self, name, protects, x0, x1, y0, y1, h0, h1, kB, src, window=None, topMargin=None):
        self.Name, self.Protects, self.Src = name, protects, src
        self.X, self.Y, self.H, self.KB = (x0, x1), (y0, y1), (h0, h1), kB
        self.Window, self.TopMargin = window, topMargin


def StowToMachine(x0, x1, y0, y1, d):
    X = (x0 + G["StripX0"], x1 + G["StripX0"])
    if G["YZeroAtBack"]:
        Y = (d["ReachBack"] - y1, d["ReachBack"] - y0)
    else:
        Y = (y0 - d["ReachFront"], y1 - d["ReachFront"])
    return X + Y


def Obstacles(d, chuckTop):
    obs = []
    # control box with its top panel's screw heads (the towers on its lid are pick targets, not obstacles)
    bx = [it for it in Sto["Fixtures"](d) if it.Name == "ControlBox"][0].Geo
    obs.append(Obstacle("box", "control box top panel, screw heads, driver vents (ADR-0022)",
                        *StowToMachine(bx[0], bx[1], bx[2], bx[3], d), 0.0, d["BoxTopHeads"], 0, "CAD (stowage)"))
    obs.append(Obstacle("member", "front middle member (box lift-out path, ADR-0015)",
                        *StowToMachine(-200.0, SL["StripW"] + SL["BoxW"] + 200.0, G["MemberY"][0], G["MemberY"][1], d),
                        G["MemberZ"][0], G["MemberZ"][1], 0, "CAD z, UNMEAS y"))
    cx, cy = G["ChuckX"], G["ChuckY"]
    rim = chuckTop + G["RimAboveChuck"]
    obs.append(Obstacle("chuck", "spin coater chuck top (a bare chuck: pad contact allowed, nothing deeper)",
                        cx - G["ChuckR"], cx + G["ChuckR"], cy - G["ChuckR"], cy + G["ChuckR"], 0.0, chuckTop, 0,
                        "MEAS r, UNMEAS place and height", topMargin=G["PressOver"]))
    obs.append(Obstacle("bowl", "spin coater bowl rim and lid seat",
                        cx - G["RimR"], cx + G["RimR"], cy - G["RimR"], cy + G["RimR"], 0.0, rim, 0,
                        "CAD r (planned basin), PHOTO height", window=(cx, cy, G["RimIn"])))
    # syringe block: tip end at B0 above the table, then the tip frame; u along machine Y, v along machine X
    tip0 = chuckTop + G["TipAboveChuckB0"]
    s = G["USign"]

    def UV(u0, u1, v):
        ys = sorted((cy + s * u0, cy + s * u1))
        return cx - v, cx + v, ys[0], ys[1]

    u0, u1 = G["ShelfU"]
    # the cap swings in the u-z plane on the post's side (+u) and reaches u 76.2 at most, inside the shelf
    obs.append(Obstacle("syringe", "syringe, shelf, C module and tip cap (ride with B)",
                        *UV(u0, max(u1, G["CapReach"]), G["ShelfV"]), tip0 - G["CapBelowTip"], tip0 + G["BlockTopAboveTip"], 1,
                        "PHOTO, CAD cap"))
    obs.append(Obstacle("bpost", "B post and nut block (ride with B)", *UV(*G["PostU"], G["PostV"]),
                        tip0 + G["PostZ"][0], tip0 + G["PostZ"][1], 1, "PHOTO"))
    obs.append(Obstacle("bcolumn", "fixed B column", *UV(*G["ColumnU"], G["ColumnV"]),
                        tip0 + G["ColumnZ"][0], tip0 + G["ColumnZ"][1], 0, "PHOTO z, UNMEAS plan"))
    # B chain: its fixed end sits at mid-stroke, so the moving end ranges half the stroke either side of it and the
    # loop reaches the bend radius below the lower run. The whole sweep is one fixed box (kB 0): from the moving end
    # at B0 down to the loop's bottom at B max, 2R + the link height deep along u
    hTop = tip0 + G["BChainTopAboveTip"]
    hLow = hTop - G["BMax"] - G["BChainR"]
    depth = 2 * G["BChainR"] + G["BChainH"]
    obs.append(Obstacle("bchain", "B chain loop on the syringe block (its whole sweep)",
                        *UV(G["BChainU"], G["BChainU"] + depth, (G["BChainW"] + G["BChainWall"]) / 2), hLow, hTop, 0,
                        "DERIV size, UNMEAS place"))
    return obs


# ---------------------------------------------------------------- zones
# A zone is what the gate tests: a box in (X, Y, w) with w = Z - kB * B. The head's tier (r, z0, z1) at (X, Y, Z) meets
# an obstacle when the plan circle overlaps its box grown by r (taken as the square, so conservative at the corners)
# and HeadTop - Z + z1 > h0 - kB * B and HeadTop - Z + z0 < h1 - kB * B, both grown by the margin:
#   Z - kB * B < HeadTop + z1 - h0 + m   and   Z - kB * B > HeadTop + z0 - h1 - m
def RoundOut(lo, hi):
    """A zone's bounds rounded outward to 0.01 mm, so the report, the firmware table and the UIs hold the same
    numbers and the rounding only grows the zone."""
    return math.floor(round(lo * 100.0, 6)) / 100.0, math.ceil(round(hi * 100.0, 6)) / 100.0


class Zone:
    def __init__(self, name, x0, x1, y0, y1, w0, w1, kB):
        self.Name, self.X, self.Y, self.W, self.KB = name, RoundOut(x0, x1), RoundOut(y0, y1), RoundOut(w0, w1), kB


def Zones(obs, tiers):
    m = G["Margin"]
    zones = []
    for o in obs:
        for tname, r, z0, z1 in tiers:
            mTop = m if o.TopMargin is None or tname != tiers[-1][0] else o.TopMargin
            w0 = G["HeadTopAtZ0"] + z0 - o.H[1] - mTop
            w1 = G["HeadTopAtZ0"] + z1 - o.H[0] + m
            g = r + m
            name = "%s/%s" % (o.Name, tname)
            if o.Window is None:
                zones.append(Zone(name, o.X[0] - g, o.X[1] + g, o.Y[0] - g, o.Y[1] + g, w0, w1, o.KB))
                continue
            cx, cy, rIn = o.Window
            hw = (rIn - r - m) / math.sqrt(2.0)        # inscribed square of the free circle
            ex0, ex1, ey0, ey1 = o.X[0] - g, o.X[1] + g, o.Y[0] - g, o.Y[1] + g
            if hw <= 0:
                zones.append(Zone(name, ex0, ex1, ey0, ey1, w0, w1, o.KB))
                continue
            zones.append(Zone(name + "-n", ex0, ex1, cy + hw, ey1, w0, w1, o.KB))
            zones.append(Zone(name + "-s", ex0, ex1, ey0, cy - hw, w0, w1, o.KB))
            # -e and -w span the full depth, overlapping -n and -s, so no seam plane belongs to no zone
            zones.append(Zone(name + "-e", cx + hw, ex1, ey0, ey1, w0, w1, o.KB))
            zones.append(Zone(name + "-w", ex0, cx - hw, ey0, ey1, w0, w1, o.KB))
    return zones


# ---------------------------------------------------------------- reference gate
# Ported to G0_G1.cpp by the firmware builder. p0 and p1 are (X, Y, Z, B) in native machine coordinates: the current
# position and the destination after the soft endstops clamped it. A zone's interior is open, so touching a face is
# allowed.
def ZoneCoords(p, z):
    return (p[0], p[1], p[2] - z.KB * p[3])


def SegmentEntry(p0, p1, z):
    """Parameter t in [0, 1) at which the straight segment enters the open zone, or None if it never does."""
    a, b = ZoneCoords(p0, z), ZoneCoords(p1, z)
    t0, t1 = 0.0, 1.0
    for k, (lo, hi) in enumerate((z.X, z.Y, z.W)):
        d = b[k] - a[k]
        if abs(d) < 1e-9:
            if a[k] <= lo or a[k] >= hi:
                return None
            continue
        ta, tb = (lo - a[k]) / d, (hi - a[k]) / d
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t1 - t0 <= 1e-9:
            return None
    return t0


def Inside(p, z):
    c = ZoneCoords(p, z)
    return all(lo < v < hi for v, (lo, hi) in zip(c, (z.X, z.Y, z.W)))


def ExitOk(p0, p1, z):
    """From inside zone z: the move leaves z the shortest way along one of its coordinates (X, Y or w), or does not
    move in z's coordinates at all (a B move against a fixed zone). Leaving through the far face would carry the head
    through the obstacle, so it is refused."""
    a, b = ZoneCoords(p0, z), ZoneCoords(p1, z)
    moved = [k for k in range(3) if abs(b[k] - a[k]) > 1e-9]
    if not moved:
        return True
    if len(moved) > 1:
        return False
    k = moved[0]
    lo, hi = (z.X, z.Y, z.W)[k]
    near = lo if a[k] - lo <= hi - a[k] else hi
    return (near == lo and b[k] <= lo) or (near == hi and b[k] >= hi)


def Gate(p0, p1, zones, homed=True):
    """Returns None (move allowed) or the refusal line the firmware prints.
    - No change of X, Y, Z or B (a move of only A or C): allowed, homed or not.
    - Not homed (X, Y, Z or B; the firmware also counts an axis untrusted since M18/M84 as not homed): only a single-axis move of B or Z toward 0 passes. Raising B only gains clearance
      below the block; raising Z can still meet the block overhead, which the gate cannot know before homing.
    - Start inside a zone: the move must leave every zone it starts in by ExitOk(), and enter no other zone.
    - Otherwise: refused if the segment enters a zone, naming the one it enters first."""
    if tuple(p1[:4]) == tuple(p0[:4]):
        return None     # only A or C moves (or nothing): no zone depends on them, so the gate is skipped
    if not homed:
        moved = [k for k in range(4) if p1[k] != p0[k]]
        if len(moved) == 1 and moved[0] in (2, 3) and p1[moved[0]] < p0[moved[0]]:
            return None
        return "Move refused: keep-out not homed (G28)"
    first = None
    for z in zones:
        if Inside(p0, z):
            if not ExitOk(p0, p1, z):
                return "Move refused: keep-out %s (start inside)" % z.Name
            continue
        t = SegmentEntry(p0, p1, z)
        if t is not None and (first is None or t < first[0]):
            first = (t, z.Name)
    return None if first is None else "Move refused: keep-out %s" % first[1]


# ---------------------------------------------------------------- checks
class Report:
    def __init__(self):
        self.Lines, self.Bad, self.Warn = [], 0, 0

    def __call__(self, text=""):
        self.Lines.append(text)

    def Check(self, ok, text):
        self.Bad += 0 if ok else 1
        self.Lines.append("  %s  %s" % ("ok  " if ok else "FAIL", text))

    def Warning(self, text):
        self.Warn += 1
        self.Lines.append("  WARN  %s" % text)


def RadiusAt(tiers, z):
    """The envelope's radius at height z of the head frame: the widest tier there (tiers may overlap)."""
    rs = [t[1] for t in tiers if t[2] - 1e-6 <= z <= t[3] + 1e-6]
    return max(rs) if rs else 0.0


def LeastRadius(tiers, za, zb):
    n = max(2, int((zb - za) / 0.05))
    return min(RadiusAt(tiers, za + (zb - za) * k / n) for k in range(1, n))


def CoverCheck(rep, tiers):
    """Every radius of issue 274 lies inside the Gripper-B envelope at its heights (F = ring underside, seated), and
    the ring and legs band does so raised too."""
    f = -G["BTopToRingSeated"]
    for r, a, b in Issue274:
        worst = LeastRadius(tiers, f + a, f + b)
        rep.Check(worst >= r - 0.05, "issue 274 radius %.1f at F%+.1f..F%+.1f inside the envelope (least %.1f there)"
                  % (r, a, b, worst))
    r, a, b = Issue274[1]
    za, zb = f + a + G["BRingFloat"], f + b + G["BRingFloat"]
    worst = LeastRadius(tiers, za, zb)
    rep.Check(worst >= r - 0.05, "issue 274 ring and legs band raised 2.1 (pad %+.1f..pad %+.1f) inside the envelope "
              "(least %.1f there)" % (za + G["BPadDepth"], zb + G["BPadDepth"], worst))


# Storage (storage lead, issue 275, 2026-11-28), stowage frame. Work faces are ring face heights, in the frame of
# RingFaceAtZ0 396.7 (machine Z = 396.7 - face; the transit plane 360.0 is Z 36.7). (name, x, y, face, Y slides,
# footprint radius for the floor zone and its source)
# #421: the prep towers' work face follows the control box on its feet (stowage interface TowerPick, 320.991; it
# was 308.04 here with the box on the bench). 15-01's mismatch report checks build_mask_stowage.py against it.
import stowage_interface as _Si  # noqa: E402
_TowerPick = _Si.Faces["TowerPick"]
StoragePoses = [("A", 67.5, 103.7, 344.33, (0.0, 10.0, -10.0), Sto["CartP"]["LobeEarOuterR"], "mask frame r"),
                ("B", 67.5, 283.7, 344.33, (0.0, 10.0, -10.0), Sto["CartP"]["LobeEarOuterR"], "mask frame r"),
                ("C", 196.0, 213.7, 350.0, (0.0,), SL["ColClear"] + SL["ColWall"] + Sto["CartP"]["PlateOD"] / 2,
                 "column tube r"),
                ("D", 196.0, 93.7, 355.0, (0.0,), SL["SpentClear"] + SL["SpentWall"] + Sto["CartP"]["PlateOD"] / 2,
                 "spent bin r"),
                ("T1", 345.0, 283.7, _TowerPick, (0.0, 10.0, -10.0), SL["TowerSeatOD"] / 2, "tower seat r"),
                ("T2", 345.0, 103.7, _TowerPick, (0.0, 10.0, -10.0), SL["TowerSeatOD"] / 2, "tower seat r")]
G["TransitPlane"] = N("TransitPlane", 360.0, "CAD", "issue 275: one transit plane, ring face 360.0, for every storage "
                      "move")
G["StorageCeiling"] = N("StorageCeiling", 350.0, "CAD", "issue 275: nothing in the strip rises above 350.0")
G["FloorOver"] = N("FloorOver", 2.0, "DERIV", "proposed overtravel below a storage work face before a floor zone "
                   "refuses: the storage lead's starting figure; the ring's 2.1 float is of the same size, so settle "
                   "the ring state first")


def PadAtZ0():
    """Gripper-B's datum: the pad bottom's height above the table at Z0."""
    return G["HeadTopAtZ0"] - G["BPadDepth"]


def FloorZones(d):
    """Floor zones over the storage stacks: with the head axis over a stack's footprint, the ring face may not go more
    than FloorOver below that stack's work face. A box of the gate's own kind: plan = the footprint's square, w from the
    floor down past the Z travel. Gripper-B only."""
    zones = []
    for name, x, y, face, slides, r, src in StoragePoses:
        m = StowToMachine(x - r, x + r, y - r, y + r, d)
        zFloor = SL["RingFaceAtZ0"] - (face - G["FloorOver"])
        zones.append(Zone("floor/%s" % name, m[0], m[1], m[2], m[3], zFloor, G["ZTravel"] + 100.0, 0))
    return zones


def PosesOpen(rep, d, zones):
    """Every storage pose (with its Y slides), the vertical approach from it to the transit plane, and the straight
    transits between stacks on that plane pass the gate. The ring face of a pose is converted with the head top 111.3
    above it (raised ring, the frame of RingFaceAtZ0 396.7) and again with 113.4 (seated), so either ring state is
    covered. Machine X and Y of the stowage frame use the placeholders StripX0 and YZeroAtBack."""
    rep("Storage poses (issue 275) left open by the Gripper-B zones, ring seated and raised")
    bad = []
    n = 0
    tp = G["TransitPlane"]
    for topAboveRing in (G["BTopToRingSeated"] - G["BRingFloat"], G["BTopToRingSeated"]):
        def P(x, y, face):
            m = StowToMachine(x, x, y, y, d)
            return (m[0], m[2], G["HeadTopAtZ0"] - face - topAboveRing, 0.0)

        pts = []
        for name, x, y, face, slides, r, src in StoragePoses:
            for dy in slides:
                p = P(x, y + dy, face)
                up = P(x, y + dy, tp)
                for a, b, what in ((p, p, "pose"), (p, up, "approach to %.0f" % tp)):
                    n += 1
                    got = Gate(a, b, zones)
                    if what != "pose":
                        Vector("%s slide %+.0f %s, top %.1f above the ring" % (name, dy, what, topAboveRing), "B", None,
                               a, b, True, got)
                    if got is not None or any(Inside(a, z) for z in zones):
                        bad.append("%s slide %+.0f %s: %s" % (name, dy, what, got or "inside a zone"))
            pts.append((name, P(x, y, tp)))
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                n += 1
                got = Gate(pts[i][1], pts[j][1], zones)
                Vector("transit %s to %s, top %.1f above the ring" % (pts[i][0], pts[j][0], topAboveRing), "B", None,
                       pts[i][1], pts[j][1], True, got)
                if got is not None:
                    bad.append("transit %s to %s at %.0f: %s" % (pts[i][0], pts[j][0], tp, got))
        padAtTransit = tp + topAboveRing - G["BPadDepth"]
        rep.Check(padAtTransit - G["StorageCeiling"] >= G["Margin"],
                  "ring %s: pad bottom at the transit plane %.1f clears the storage ceiling %.1f by %.1f" % (
                      "raised" if topAboveRing < G["BTopToRingSeated"] else "seated", padAtTransit,
                      G["StorageCeiling"], padAtTransit - G["StorageCeiling"]))
    rep.Check(not bad, "%d poses, approaches and transits pass the gate%s" % (n, "" if not bad else ": " + "; ".join(bad)))
    rep("Floor zones (Gripper-B): pad bottom no lower than at the work face less %.1f with the axis over the "
        "footprint (pad bottom = raised ring face - %.1f)" % (G["FloorOver"], SL["RingFaceAtZ0"] - PadAtZ0()))
    for name, x, y, face, slides, r, src in StoragePoses:
        zf = SL["RingFaceAtZ0"] - face + G["FloorOver"]
        rep("  floor/%-3s work face: pad %.2f (ring %.2f); floor: pad %.2f (ring %.2f), machine Z %.2f; footprint %s "
            "%.1f" % (name, PadAtZ0() - SL["RingFaceAtZ0"] + face, face, PadAtZ0() - zf, face - G["FloorOver"], zf,
                      src, r))
    # a descent at T1 to 1 below the work face passes, to 3 below is refused (raised-ring conversion, as the floor)
    x, y = StoragePoses[4][1], StoragePoses[4][2]
    m = StowToMachine(x, x, y, y, d)
    zf = SL["RingFaceAtZ0"] - StoragePoses[4][3]
    for under, want in ((1.0, None), (3.0, "floor/T1")):
        got = Gate((m[0], m[2], zf - 20.0, 0.0), (m[0], m[2], zf + under, 0.0), zones)
        Vector("descent at T1 to %.0f below its work face" % under, "B", None, (m[0], m[2], zf - 20.0, 0.0),
               (m[0], m[2], zf + under, 0.0), True, got)
        ok = (got is None and want is None) or (got is not None and want is not None and want in got)
        rep.Check(ok, "descent at T1 to %.0f below its work face: %s" % (under, got or "allowed"))


def GrownSolid(tiers, m):
    """The envelope grown by m: every tier r + m and m lower (the Minkowski sum with a box of half size m, as the
    zones), at the origin, head top at z = 0."""
    return EnvSolid([(n, r + m, z0 - m, z1) for n, r, z0, z1 in tiers])


def StorageMargins(rep):
    """Part-to-part clearance from the grown Gripper-B envelope to the belt elevator's parts (build_belt_elevator.py,
    as merged) at the library A picks and the C picks. #279 holds the authoritative interface clearances.
    Ring-floor rule (offline checks at work poses): the ring rests on the worked item, so the ring-borne tiers sit at
    R = max(P + 3.8, W) = W for either planned pad height P = W - 3.8 (seated) or W - 5.9 (raised); the head-fixed
    tiers follow P. That is each state's tiers at its own pose, so the ring-floor union is the worse of the two.
    The literal union (the gate's tiers, used for every move because the firmware does not know where the items are)
    puts the ring 2.1 inside the item; it is reported too, and fails only if it overlaps."""
    Bel = LoadGenerator("build_belt_elevator.py")
    BP = Bel["P"]
    g = Bel["Layout"]()
    fixed = Bel["Fixed"](g)[0]
    m = G["Margin"]
    inner = ("pad", "balls")     # they work inside the stack, against its contents; reported apart, not grown

    def Outer(tt):
        return [t for t in tt if t[0] not in inner]

    def Inner(tt):
        return EnvSolid([t for t in tt if t[0] in inner])

    variants = [("seated", GrownSolid(Outer(EnvBState(False)), m), (False,)),
                ("raised", GrownSolid(Outer(EnvBState(True)), m), (True,)),
                ("literal union (the gate's)", GrownSolid(Outer(EnvB()), m), (False, True)),
                ("pad and balls, seated", Inner(EnvBState(False)), (False,)),
                ("pad and balls, raised", Inner(EnvBState(True)), (True,))]
    poses = []
    cx, cy = g["Col"]["A"]
    nLib, nCart = BP["NLib"], BP["NCart"]   # v4 (#300): 44 and 42; the counts follow the elevator's capacity
    for n in (1, 2, nLib // 2, nLib - 1, nLib):
        pad = BP["S0"] - n * g["LibP"]
        t = (pad - g["LibPMin"]) / (g["LibPMax"] - g["LibPMin"])
        for dy in (0.0, SL["SlideY"], -SL["SlideY"]):
            poses.append(("A", "A pick, %d mask%s, slide %+.0f" % (n, "s" if n > 1 else "", dy), cx, cy + dy,
                          g["LibFace"], "lib", t))
    cx, cy = g["Col"]["C"]
    for n in (1, 2, nCart // 2, nCart - 1, nCart):
        pc = BP["CPick"] - n * g["CartP"]
        t = (pc - g["CPMin"]) / (g["CPMax"] - g["CPMin"])
        poses.append(("C", "C pick, %d cartridge%s" % (n, "s" if n > 1 else ""), cx, cy, BP["CPick"], "cart", t))
    rep("Storage pick margins: the head's outer tiers grown by %.1f, to the belt elevator's parts, ring face at the "
        "work face; the pad and balls (inner, they work inside the stack) ungrown and reported apart" % m)
    best = {}
    for key, name, x, y, face, tower, t in poses:
        parts = fixed + Bel["Moving"](g, tower, t)[0] + Bel["Moving"](g, "cart" if tower == "lib" else "lib", 0.5)[0]
        for label, shape, states in variants:
            for raised in states:
                env = shape.copy()
                env.translate(V(x, y, face + RingBelowTop(raised)))
                for o in parts:
                    if not Bel["Near"](env, o.Shape, 10.0):
                        continue
                    gap = -1.0 if Bel["Overlap"](env, o.Shape) > 1e-3 else Bel["Gap"](env, o.Shape)
                    k = (key, label)
                    if k not in best or gap < best[k][0]:
                        best[k] = (gap, "%s, %s, planned %s" % (name, o.Name, "raised" if raised else "seated"))
    raisedPadHits = []
    for key in ("A", "C"):
        for label in ("seated", "raised", "literal union (the gate's)"):
            gap, where = best.get((key, label), (99.0, "no part within 10"))
            ok = gap >= 0.0
            text = "%s picks, %s: %s beyond the margin (%s)" % (key, label, "%.2f" % gap if gap >= 0 else "OVERLAP",
                                                                where)
            if label.startswith("literal") and ok and gap < m:
                text += ", tight but passing"
            rep.Check(ok, text)
        floor = min(best.get((key, "seated"), (99.0,))[0], best.get((key, "raised"), (99.0,))[0])
        rep("  %s picks, union under the ring-floor rule (the worse state): %.2f beyond the margin" % (key, floor))
        for label in ("pad and balls, seated", "pad and balls, raised"):
            gap, where = best.get((key, label), (99.0, "no part within 10"))
            rep("  %s picks, %s, to the elevator's parts: %s (%s)" % (key, label, "%.2f" % gap if gap >= 0 else
                                                                      "OVERLAP", where))
            if gap < 0:
                raisedPadHits.append(key)
    return raisedPadHits


def StowageChecks(rep, d, tiers):
    """Gripper-B at the prep tower picks against the box lid, the towers and the front middle member, in the stowage
    frame (no machine placement needed). The ring face at a pick is the stowage's TowerPick, in its raised-ring frame
    (RingFaceAtZ0 396.7), so the head top stands 111.3 above it."""
    m = G["Margin"]
    fixtures = {it.Name: it for it in Sto["Fixtures"](d)}
    for raised in (True, False):
        StowageTowerState(rep, d, fixtures, raised, m)
    StowageMember(rep, d, tiers, m)


def StowageTowerState(rep, d, fixtures, raised, m):
    """One ring state: the ring face at the pick is TowerPick in both states, so the head top stands the state's
    ring height above it, and the tiers are the state's."""
    tiers = EnvBState(raised)
    top = d["TowerPick"] + RingBelowTop(raised)
    rep("Gripper-B at the prep tower picks, ring %s (head top %.2f, ring face %.2f, pad bottom %.2f)" % (
        "raised" if raised else "seated", top, d["TowerPick"], top - G["BPadDepth"]))
    for key in ("T1", "T2"):
        x, y = d[key]
        for dy in (0.0, SL["SlideY"], -SL["SlideY"]):
            low = [t for t in tiers if t[0] != "pad"]
            lowest = min(low, key=lambda t: t[2])
            bottom = top + lowest[2]
            gapLid = bottom - d["BoxTopHeads"]
            rep.Check(gapLid >= m, "%s slide %+.0f: lowest tier but the pad (%s) %.2f over the lid's screw heads "
                      "%.2f: %.2f" % (key, dy, lowest[0], bottom, d["BoxTopHeads"], gapLid))
            seat = fixtures[key + "Seat"].Geo
            for t in low:
                plan = math.hypot(x - seat[0], y + dy - seat[1]) - t[1] - seat[3]
                vert = top + t[2] - seat[5]
                ok = plan >= m or vert >= m
                if not ok or t is lowest:
                    rep.Check(ok, "%s slide %+.0f: %s tier %.2f over the tower seat top %.2f" % (
                        key, dy, t[0], vert, seat[5]))
            # the pad is inside the mask bore and meant to reach the filter; compare it with the seat without margin
            padGap = top - G["BPadDepth"] - seat[5]
            if dy == 0.0:
                if padGap >= 0:
                    rep.Check(True, "%s: pad bottom %.2f above the tower seat top (no margin: the pad works inside the "
                              "mask bore)" % (key, padGap))
                else:
                    rep("  %s: pad bottom %.2f under the tower seat top with the ring raised (the seated-only "
                        "picks open item)" % (key, padGap))


def StowageMember(rep, d, tiers, m):
    # front middle member: the head at its front-most reach
    yFront = d["ReachFront"]
    gap = yFront - max(t[1] for t in tiers) - G["MemberY"][1]
    rep.Check(gap >= m, "front middle member: widest tier at the front-most reach clears its plan by %.2f "
              "(member y %.0f..%.0f in the stowage frame, UNMEAS)" % (gap, *G["MemberY"]))
    lift = d["TowerCombo"] + SL["BoxLift"]
    rep("  box lift-out (ADR-0015): an armed tower would reach %.1f against the member's underside %.0f, so the "
        "towers come off the lid first (as build_mask_stowage.py reports)" % (lift, G["MemberZ"][0]))


def SoftLimits(rep, chuckTop):
    rep("Z soft limits (native Z, down)")
    padZ0 = G["HeadTopAtZ0"] - G["BPadDepth"]
    zChuck = padZ0 - (chuckTop - G["PressOver"])
    zMech = G["ZTravel"] - G["Margin"]
    zB = min(zChuck, zMech)
    rep("  Gripper-A: Z_MAX_POS = %.0f (MEAS: fingers bottom out in the spin coater); unchanged" % G["ZMaxA"])
    rep("  Gripper-B: pad bottom at Z0 = %.1f - %.1f = %.1f above the table" % (
        G["HeadTopAtZ0"], G["BPadDepth"], padZ0))
    rep("    Z_MAX_POS = min(%.1f - (H_chuck - PressOver), ZTravel - Margin)" % padZ0)
    rep("             = min(%.1f - %.1f, %.1f - %.1f) = %.1f with the placeholder H_chuck %.1f" % (
        padZ0, chuckTop - G["PressOver"], G["ZTravel"], G["Margin"], zB, chuckTop))
    need = padZ0 - zMech
    if zChuck > zMech:
        rep.Warning("Gripper-B: the pad reaches the chuck only if H_chuck >= %.1f; below that the Z travel ends first"
                    % need)
    rep.Warning("Gripper-B's Z_MAX_POS depends on H_chuck, which is UNMEAS; #222 waits for it")
    return zB


def BLimits(rep, chuckTop):
    rep("B soft limit (native B, down)")
    bDose = G["TipAboveChuckB0"] - G["DoseAboveChuck"]
    bUncap = G["TipAboveChuckB0"] - G["UncapAboveChuck"]
    rep("  B at a dose (tip %.0f above the chuck) = %.0f - %.0f = %.0f (PHOTO, +-56)" % (
        G["DoseAboveChuck"], G["TipAboveChuckB0"], G["DoseAboveChuck"], bDose))
    rep("  B at uncap / recap (tip %.0f above the chuck) = %.0f" % (G["UncapAboveChuck"], bUncap))
    rep("  rule: J_MAX_POS = B_dose (tip 10 above the chuck); today J_MAX_POS = %.0f" % G["BMax"])
    if G["BMax"] > bDose:
        rep.Warning("J_MAX_POS %.0f is %.0f past the photo B_dose %.0f: with the photo chain the tip can be driven %.0f "
                    "into the chuck. Measure B at contact (dims.md item 11) and lower J_MAX_POS" % (
                        G["BMax"], G["BMax"] - bDose, bDose, G["BMax"] - bDose - G["DoseAboveChuck"]))
    return bDose


def ZoneChecks(rep, zones):
    rep("Zones (non-degenerate)")
    for z in zones:
        ok = z.X[1] - z.X[0] > 1 and z.Y[1] - z.Y[0] > 1 and z.W[1] - z.W[0] > 1
        if not ok:
            rep.Check(False, "%s degenerate: X %.1f..%.1f Y %.1f..%.1f w %.1f..%.1f" % (z.Name, *z.X, *z.Y, *z.W))
    rep.Check(all(z.X[1] - z.X[0] > 1 and z.Y[1] - z.Y[0] > 1 and z.W[1] - z.W[0] > 1 for z in zones),
              "%d zones, each wider than 1 mm on X, Y and w" % len(zones))


def SyringeChecks(rep, obs, tiers, chuckTop, bDose):
    rep("Syringe block (rides with B)")
    syr = [o for o in obs if o.Name == "syringe"][0]
    for label, b in (("B0", 0.0), ("B dose %.0f" % bDose, bDose), ("B max %.0f" % G["BMax"], G["BMax"])):
        bottom = syr.H[0] - b
        rep("  at %s the zone's bottom (the cap's whole swing, conservative) is %.1f above the table, %.1f above "
            "the chuck top" % (label, bottom, bottom - chuckTop))
        rep.Check(syr.H[1] - b > bottom + 1, "syringe zone non-degenerate at %s" % label)
    rep("  during a dose the cap is parked and nothing comes closer than 15.1 to the chuck top "
        "(10-10_Tip_cap_v03_checks.txt)")
    headTop = G["HeadTopAtZ0"] + max(t[3] for t in tiers)
    clear = syr.H[0] - headTop
    if clear < G["Margin"]:
        rep.Warning("with the placeholders the head at Z0 (top %.1f with the mast) stands %.1f into the syringe "
                    "block's band at B0 (bottom %.1f): the head can reach the chuck only by moving in sideways below "
                    "the block, at Z > %.1f. Measure the block's bottom at B0 and what moves with Z above the head" % (
                        headTop, -clear, syr.H[0], headTop - syr.H[0] + G["Margin"]))


def GateTests(rep, obs, tiers):
    """Test vectors for the firmware port. Each case runs against the zones of one or two obstacles, so the cases test
    the gate's logic and not the placeholder layout."""
    rep("Gate test vectors (X, Y, Z, B) -> expected, Gripper-B; the firmware port must give the same answers")
    byObs = {o.Name: Zones([o], tiers) for o in obs}
    byName = {z.Name: z for zs in byObs.values() for z in zs}
    box, syrSet, bowlSet = byObs["box"], byObs["syringe"], byObs["bowl"] + byObs["chuck"]
    syr = byName["syringe/legs"]
    pad = byName["box/pad"]
    xs, ys = 0.5 * (syr.X[0] + syr.X[1]), 0.5 * (syr.Y[0] + syr.Y[1])
    zIn = 0.5 * (max(syr.W[0], 0.0) + syr.W[1])  # a Z inside the syringe band with B = 0
    xb, yb = 0.5 * (pad.X[0] + pad.X[1]), 0.5 * (pad.Y[0] + pad.Y[1])
    zOut = pad.W[0] - 5.0                        # the pad 5 above the box band
    zBox = pad.W[0] + 20.0                       # the pad 20 into it
    zPark = max(z.W[1] for z in syrSet) + 10.0   # 10 under every syringe band at B0
    mast = byName["syringe/mast"]
    zUnder = mast.W[1] - 5.0                     # the mast 5 into the block from below
    far = (xs, syr.Y[0] - 300.0)                 # from the side away from the B post
    cx, cy = G["ChuckX"], G["ChuckY"]
    bn = byName["bowl/pad-n"]
    seamY = bn.Y[0]                              # the plane between bowl/pad-n and the window
    zRim = bn.W[0] + 1.0                         # the pad 1 below the rim's top (with margin)
    zTouch = byName["chuck/pad"].W[0]            # the pad face on the bare chuck top
    cases = [
        ("descend onto the box", box, (xb, yb, zOut, 0.0), (xb, yb, zBox, 0.0), "box/pad"),
        ("slide over the box above its band", box, (xb - 50, yb, zOut, 0.0), (xb + 50, yb, zOut, 0.0), None),
        ("inside the box zones, Z up the short way out", box, (xb, yb, zBox, 0.0), (xb, yb, zOut, 0.0), None),
        ("inside the box zones, X move", box, (xb, yb, zBox, 0.0), (xb + 1.0, yb, zBox, 0.0), "box/"),
        ("inside the box zones, Z deeper", box, (xb, yb, zBox, 0.0), (xb, yb, zBox + 5.0, 0.0), "box/"),
        ("inside the box zones, X and Z together", box, (xb, yb, zBox, 0.0), (xb + 1.0, yb, zOut, 0.0), "box/"),
        ("pass into the syringe band sideways", syrSet, (far[0], far[1], zIn, 0.0), (xs, ys, zIn, 0.0), "syringe/"),
        ("B lowers the block onto a parked head", syrSet, (xs, ys, zPark, 0.0), (xs, ys, zPark, 30.0), "syringe/"),
        ("B lowers 5 onto a head parked 10 under it", syrSet, (xs, ys, zPark, 0.0), (xs, ys, zPark, 5.0), None),
        ("head 5 into the block from below, Z down out", syrSet, (xs, ys, zUnder, 0.0), (xs, ys, zUnder + 6.0, 0.0),
         None),
        ("head 5 into the block from below, Z up", syrSet, (xs, ys, zUnder, 0.0), (xs, ys, zUnder - 10.0, 0.0),
         "syringe/"),
        ("pad along the bowl seam plane into the rim", bowlSet, (cx + 200.0, seamY, zRim, 0.0), (cx, seamY, zRim, 0.0),
         "bowl/pad"),
        ("press straight down to the bare chuck top", bowlSet, (cx, cy, 0.0, 0.0), (cx, cy, zTouch, 0.0), None),
        ("press 1 past the bare chuck top", bowlSet, (cx, cy, 0.0, 0.0), (cx, cy, zTouch + 1.0, 0.0), "chuck/pad"),
    ]
    for name, zs, a, b, want in cases:
        got = Gate(a, b, zs)
        Vector(name, "B", [z.Name for z in zs], a, b, True, got)
        ok = (got is None and want is None) or (got is not None and want is not None and
                                                 got.split("keep-out ")[1].startswith(want))
        rep.Check(ok, "%-46s (%.1f, %.1f, %.1f, %.1f) -> (%.1f, %.1f, %.1f, %.1f): %s" % (
            name, *a, *b, got or "allowed"))
    allZones = [z for zs in byObs.values() for z in zs]
    for name, a, b, want in (("not homed, Z only, toward 0", (0, 0, 10, 0), (0, 0, 5, 0), None),
                             ("not homed, B only, toward 0", (0, 0, 10, 20), (0, 0, 10, 5), None),
                             ("not homed, Z and B together", (0, 0, 10, 20), (0, 0, 5, 5), "not homed"),
                             ("not homed, Z away from 0", (0, 0, 10, 0), (0, 0, 15, 0), "not homed"),
                             ("not homed, X move", (0, 0, 10, 0), (5, 0, 10, 0), "not homed"),
                             ("not homed, no move of X, Y, Z or B (A or C only)", (0, 0, 10, 0), (0, 0, 10, 0), None)):
        got = Gate(a, b, allZones, homed=False)
        Vector(name, "B", None, a, b, False, got)
        ok = (got is None and want is None) or (got is not None and want is not None and want in got)
        rep.Check(ok, "%-46s %s" % (name, got or "allowed"))


def LegacyPoses(rep, zonesA):
    """Today's Gripper-A process (DemoProgram.gcode, the Stamp block's defaults in RMR_Controller.html) against the
    Gripper-A zones. The table describes the planned layout (control box and storage on the strip), so a pose that
    falls in a zone is a warning: the gate must not be enabled with a table that does not match the machine as it
    stands."""
    rep("Today's Gripper-A poses against the Gripper-A zones (planned layout, placeholders)")
    poses = [("left filter pick", (607.0, 143.0, 41.0, 0.0)), ("right filter pick", (747.0, 143.0, 43.0, 0.0)),
             ("dispose", (674.0, 0.0, 15.0, 0.0)), ("press", (111.0, 23.0, 167.0, 0.0))]
    for name, p in poses:
        # the descent onto the pose from Z0, for the ports' tests of the Gripper-A table
        Vector("Gripper-A %s, descent from Z0" % name, "A", None, (p[0], p[1], 0.0, p[3]), p, True,
               Gate((p[0], p[1], 0.0, p[3]), p, zonesA))
        hits = [z.Name for z in zonesA if Inside(p, z)]
        if hits:
            rep.Warning("%s (X %.0f Y %.0f Z %.0f) lies in %s" % (name, p[0], p[1], p[2], ", ".join(hits[:4]) +
                                                                     (" and %d more" % (len(hits) - 4) if len(hits) > 4
                                                                      else "")))
        else:
            rep("  %s (X %.0f Y %.0f Z %.0f): in no zone" % (name, p[0], p[1], p[2]))


def TokenCheck(rep):
    """claude.md gotcha 17: no token the UIs match today may be a prefix or substring of the new lines, and the new
    lines must not be prefixes of each other's meaning."""
    existing = ["Move refused: re-home", "MOTOR POWER LOST", "UV inhibited: lid open", "UV cut: lid opened",
                "Error:", "RMR:HOMED_ALL"]
    new = ["Move refused: keep-out <zone>", "Move refused: keep-out not homed (G28)",
           "Move refused: keep-out <zone> (start inside)", "Move refused: C not homed (G28 C)"]
    for n in new:
        hits = [e for e in existing if e in n]
        rep.Check(not hits, "token %r contains no existing UI token%s" % (n, (" (contains %s)" % hits) if hits else ""))


# ---------------------------------------------------------------- output
def Main():
    rep = Report()
    parts, c = Sto["Build"](Sto["MaskP"])
    bare = max(parts[n].BoundBox.ZMax for n in ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1",
                                                 "EarMagnet2", "EarMagnet3") if n in parts)
    d = Sto["Layout"](c, bare)
    chuckTop = G["ChuckTop"]
    tiersB, tiersA = EnvB(), EnvA(chuckTop)
    obs = Obstacles(d, chuckTop)
    zonesB, zonesA = Zones(obs, tiersB) + FloorZones(d), Zones(obs, tiersA)

    rep("Head and dispense interface (issue 274): checks")
    rep("Source tags: MEAS measured, CAD model or generator, PHOTO photo estimate, UNMEAS placeholder, DERIV derived, "
        "LIST vendor listing")
    rep("")
    rep("Inputs")
    for name, value, tag, note in Inputs:
        rep("  %-18s %-16s %-6s %s" % (name, value if not isinstance(value, float) else "%.2f" % value, tag, note))
    rep("")
    for label, tiers in (("Gripper-B", tiersB), ("Gripper-A", tiersA)):
        rep("%s envelope, radius by height (head frame: z from the head top, up +; height above the table at Z0 = "
            "%.1f + z)" % (label, G["HeadTopAtZ0"]))
        for name, r, z0, z1 in tiers:
            rep("  %-10s r %6.1f   z %7.1f .. %7.1f   at Z0 h %6.1f .. %6.1f" % (
                name, r, z0, z1, G["HeadTopAtZ0"] + z0, G["HeadTopAtZ0"] + z1))
    rep("  Gripper-A above its pad is a placeholder (r %.0f, UNMEAS): its STEP files hold no assembly" % G["AR"])
    rep.Warning("Gripper-A envelope is UNMEAS above the pad: export the gripper assembly as one STEP from SolidWorks")
    rep("")
    rep("Envelope checks")
    CoverCheck(rep, tiersB)
    SensorZoneCheck(rep, tiersB)
    for label, tt in (("seated", EnvBState(False)), ("raised", EnvBState(True)), ("union (the gate's)", tiersB)):
        rep.Check(Covered(tt), "Gripper-B tiers, %s, leave no gap from the pad bottom (%.1f) to the mast top (%.1f)" % (
            label, min(t[2] for t in tt), max(t[3] for t in tt)))
    rep.Check(EnvA(chuckTop)[-1][2] < -G["APadH"], "Gripper-A is taller than its measured pad")
    StowageChecks(rep, d, tiersB)
    rep("")
    if WithCamera:
        CameraChecks(rep, tiersB)
        rep("")
    SoftLimits(rep, chuckTop)
    bDose = BLimits(rep, chuckTop)
    rep("")
    SyringeChecks(rep, obs, tiersB, chuckTop, bDose)
    rep("")
    rep.Check(G["ChuckR"] < G["RimIn"], "chuck r %.1f inside the basin's wall r %.1f" % (G["ChuckR"], G["RimIn"]))
    ZoneChecks(rep, zonesB + zonesA)
    rep("")
    rep("Obstacles (machine X, Y; heights above the table at B0; kB 1 = rides with B)")
    for o in obs:
        rep("  %-8s X %7.1f..%7.1f  Y %7.1f..%7.1f  h %6.1f..%6.1f  kB %d  %-28s %s" % (
            o.Name, *o.X, *o.Y, *o.H, o.KB, o.Src, o.Protects))
    rep("")
    for label, zones in (("Gripper-B", zonesB), ("Gripper-A", zonesA)):
        rep("Zone table, %s (refuse a segment that enters X x Y x w, w = Z - kB * B; open boxes)" % label)
        rep("  ZONE name, X0, X1, Y0, Y1, w0, w1, kB")
        for z in zones:
            rep("  ZONE %s, %.2f, %.2f, %.2f, %.2f, %.2f, %.2f, %d" % (z.Name, *z.X, *z.Y, *z.W, z.KB))
        rep("")
    GateTests(rep, obs, tiersB)
    PosesOpen(rep, d, zonesB)
    hits = StorageMargins(rep)
    rep.Warning("picks appear seated-only (the head stops at ring contact, P = W - 3.8): with the ring raised the pad "
                "reaches 2.1 lower, under the tower seat top and into the elevator's arm with one item left at %s "
                "here (and at B and D, #279). Open item for the Gripper-B designer: does the coupling need the 2.1 "
                "ring overtravel to engage?" % ", ".join(hits or ["none"]))
    LegacyPoses(rep, zonesA)
    TokenCheck(rep)
    rep("")
    rep("Not covered by the gate: G28 travel (today Y homes before B), G2/G3 (ARC_SUPPORT off since #285, owner 2026-12-02),")
    rep("  servo moves (M280), the spin coater (M750 to M752), and stacks the head picks from (the pick program's job)")
    rep("")
    placeholders = sorted(name for name, value, tag, note in Inputs if tag in ("UNMEAS", "PHOTO"))
    changed = keepout_table.Write(zonesA, zonesB, Vectors, "CAD/16_head_interface/%s_checks.txt" % ModelName,
                                  placeholders)
    rep("Keep-out table (issue 285): %d Gripper-A zones, %d Gripper-B zones, %d test vectors; %d inputs not measured"
        % (len(zonesA), len(zonesB), len(Vectors), len(placeholders)))
    rep("")
    rep("%d check(s) failed, %d warning(s)" % (rep.Bad, rep.Warn))
    for p in changed:
        print("wrote %s" % p)

    os.makedirs(OutDir, exist_ok=True)
    text = "\n".join(rep.Lines) + "\n"
    open(os.path.join(OutDir, ModelName + "_checks.txt"), "w", encoding="ascii", newline="\n").write(text)
    print(text)

    # geometry
    envB, envA = EnvSolid(tiersB), EnvSolid(tiersA)
    envB.exportStep(os.path.join(OutDir, EnvBName))
    envA.exportStep(os.path.join(OutDir, EnvAName))
    if WithCamera:
        Part.makeCompound([s for _, s in CameraParts(Cam["AxisAz"][0])]).exportStep(os.path.join(OutDir, CamName))
    doc = FreeCAD.newDocument(Stem)
    groups = {}

    def Add(name, group, shape):
        if group not in groups:
            groups[group] = doc.addObject("App::DocumentObjectGroup", group)
        o = doc.addObject("Part::Feature", name)
        o.Shape = shape
        groups[group].addObject(o)
        return o

    Add("GripperB", "HeadFrame", envB)
    Add("GripperA", "HeadFrame", envA.translated(V(250, 0, 0)))
    objs = []
    for o in obs:
        if o.Window is not None:
            cx, cy, rIn = o.Window
            s = Part.makeCylinder(o.X[1] - cx, o.H[1] - o.H[0], V(cx, cy, o.H[0])).cut(
                Part.makeCylinder(rIn, o.H[1] - o.H[0] + 2, V(cx, cy, o.H[0] - 1)))
        elif o.Name == "chuck":
            s = Part.makeCylinder(G["ChuckR"], o.H[1] - o.H[0], V(G["ChuckX"], G["ChuckY"], o.H[0]))
        else:
            s = Part.makeBox(o.X[1] - o.X[0], o.Y[1] - o.Y[0], o.H[1] - o.H[0], V(o.X[0], o.Y[0], o.H[0]))
        objs.append(Add("Obstacle_" + o.Name, "MachineFrameB0", s))
    # Gripper-B at the T1 pick, in the machine frame
    x, y = d["T1"]
    mx = StowToMachine(x, x, y, y, d)
    top = d["TowerPick"] + (G["BTopToRingSeated"] - G["BRingFloat"])
    objs.append(Add("GripperB_AtT1Pick", "MachineFrameB0", EnvSolid(tiersB, mx[0], mx[2], top)))
    if WithCamera:
        # the machine frame is the designer's mirrored in x: designer azimuth t is machine azimuth 180 - t
        cam = Part.makeCompound([s for _, s in CameraParts(180.0 - Cam["AxisAz"][0], -1.0)])
        Add("HeadCamera", "HeadFrame", Part.makeCompound([s for _, s in CameraParts(Cam["AxisAz"][0])]))
        objs.append(Add("HeadCamera_AtT1Pick", "MachineFrameB0", cam.translated(V(mx[0], mx[2], top))))
    doc.recompute()
    doc.saveAs(os.path.join(OutDir, ModelName + ".FCStd"))
    for f in os.listdir(OutDir):
        if f.endswith(".FCBak"):
            os.remove(os.path.join(OutDir, f))
    import Import
    Import.export(objs, os.path.join(OutDir, ModelName + "_assembly.step"))
    FreeCAD.closeDocument(doc.Name)
    print("wrote %s" % OutDir)
    if rep.Bad:
        sys.exit(1)


Main()
