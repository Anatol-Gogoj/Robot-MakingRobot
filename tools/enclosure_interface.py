# The enclosure interface (issue 332): every number the enclosure part generators share, in one place.
#
# Numbers only: this module imports nothing from FreeCAD, so any script, test or notebook can read it.
# tools/build_enclosure_interface.py builds the envelope STEP and the check report from it, and checks the head
# numbers read here against tools/build_head_interface.py itself.
#
# Concept (owner, 2026-12-02; docs/adr/0032): rigid panels on the gantry's 2020 frame (front, rear, left, right)
# from the bench to the top members, a softwall tent on 2020 posts above them for the tall parts, a fan through an
# EN 1822 H13 HEPA filter as the only air supply (house compressed air is not used), displacement outflow of at
# least 0.2 m/s through every opening, and the control box downstream with its PSU vent collared to the room.
#
# Frame (the storage interface's, extended): X = machine X (mm, + to the right), Y = mm from the front lower
# member's inner face toward the back (the storage interface's strip y), h = mm above the table, where the table
# is the plane of the gantry's lower members' undersides (the head and storage interfaces use the same h). The gantry
# stands on the bench (GantryFootH 0), so h 0 is the bench; the skin's bottom edge and the bench seal follow it. The
# control box stands on its own rubber feet (BoxFootH, owner 2026-12-07, #350), so every box height here is a box z
# (from its base plate's underside) plus BoxFootH.
#
# Every value carries a tag:
#   MEAS       measured on the machine or the part (who and when in the source)
#   CAD        read from another generator or interface module in tools/
#   PHOTO      a photo estimate
#   ASSUMED    an estimate or placeholder nobody has measured; OwedMeasurements lists what replaces it
#   PROVISIONAL agreed with another lead, not final
#   INTERFACE  chosen here; the reason is in the source
#   DERIV      derived here from the others (the arithmetic is in the source)
#
# Change rule: a value changes only through the enclosure lead, by a PR that edits this file and reruns
# tools/build_enclosure_interface.py. Part generators read these values; they never redefine them. The head numbers
# are read from tools/build_head_interface.py, the storage numbers from tools/stowage_interface.py and the control
# box numbers from tools/draw_wiring.py; none is retyped here.

import ast
import math
import os
import sys

Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
if Here not in sys.path:
    sys.path.insert(0, Here)

import stowage_interface as Sto  # noqa: E402  (FreeCAD-free, revision C)

IN = 25.4
CFM = 0.3048 ** 3 / 60.0         # m^3/s per CFM
Version = "v20261207-A"

Inputs = []                       # (name, value, tag, source), in order, for the report
Basis = {}                        # name: the inputs a DERIV or INTERFACE value is computed from
Strength = ["MEAS", "CAD", "INTERFACE", "DERIV", "PROVISIONAL", "PHOTO", "ASSUMED"]   # strongest first
Soft = ("PROVISIONAL", "PHOTO", "ASSUMED")    # a failed check resting on one of these is OWED, not FAIL


def V(name, value, tag, source, basis=()):
    """Record one interface value with its tag and source and return it. basis names the inputs it is computed
    from: its effective tag is the weakest of its own and theirs (TagOf)."""
    Inputs.append((name, value, tag, source))
    if basis:
        Basis[name] = tuple(basis)
    return value


def TagOf(name):
    """The effective tag of an input: its own, or the weakest tag of its basis if that is weaker."""
    tag = None
    for n, _, t, _ in Inputs:
        if n == name:
            tag = t
    if tag is None:
        raise KeyError(name)
    for b in Basis.get(name, ()):
        bt = TagOf(b)
        if Strength.index(bt) > Strength.index(tag):
            tag = bt
    return tag


# ------------------------------------------------------------------------------------------- head numbers
# Read from tools/build_head_interface.py without FreeCAD: its inputs are lines of the form
#   G["Name"] = N("Name", <expression>, "TAG", <note>)
# and every expression built from numbers, tuples and arithmetic is evaluated here; the rest (those that read other
# generators) are left to tools/build_enclosure_interface.py, which loads the head generator and checks every value
# read here against it.
def _SafeEval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float, bool)):
        return node.value
    if isinstance(node, ast.Tuple):
        return tuple(_SafeEval(e) for e in node.elts)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _SafeEval(node.operand)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
        a, b = _SafeEval(node.left), _SafeEval(node.right)
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        return a / b
    raise ValueError("not a plain number expression")


def ReadHeadInputs(path=None):
    """{name: (value, tag)} of every plain-number input of tools/build_head_interface.py."""
    path = path or os.path.join(Here, "build_head_interface.py")
    tree = ast.parse(open(path, encoding="utf-8").read())
    out = {}
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "N"):
            continue
        if len(node.args) < 3 or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[2], ast.Constant):
            continue
        try:
            out[node.args[0].value] = (_SafeEval(node.args[1]), node.args[2].value)
        except (ValueError, TypeError, ZeroDivisionError):
            pass
    return out


HeadIn = ReadHeadInputs()
# The head interface's tags map onto these: MEAS, CAD and PHOTO stay; UNMEAS is ASSUMED here; DERIV stays.
_HeadTagMap = {"MEAS": "MEAS", "CAD": "CAD", "PHOTO": "PHOTO", "UNMEAS": "ASSUMED", "DERIV": "DERIV"}
# Head inputs measured since the head interface last tagged them: {name: (measured value, source)}. The value is still
# read from tools/build_head_interface.py and must equal the measured one; the tag here is MEAS.
HeadMeasured = {
    "YZeroAtBack": (True, "owner, 2026-12-03, #295: seen from the front by the operator, X_MIN is at the left (+X runs "
                          "right) and Y_MIN at the rear (+Y runs toward the front)"),
}


def H(name):
    """A head interface input, recorded with its head tag (UNMEAS becomes ASSUMED), or MEAS when HeadMeasured has it."""
    value, tag = HeadIn[name]
    if name in HeadMeasured:
        measured, source = HeadMeasured[name]
        if value != measured:
            raise ValueError("head input %s is %r in tools/build_head_interface.py, measured %r" % (name, value, measured))
        return V("Head." + name, value, "MEAS",
                 "%s; tools/build_head_interface.py G[%r] (%s there)" % (source, name, tag))
    return V("Head." + name, value, _HeadTagMap.get(tag, "ASSUMED"),
             "tools/build_head_interface.py G[%r] (%s there)" % (name, tag))


Head = dict(
    HeadTopAtZ0=H("HeadTopAtZ0"),         # 508.0: Gripper-A's C-collar at Z0
    ZTravel=H("ZTravel"),                 # 254.0
    XMax=H("XMax"),                       # 770
    YMax=H("YMax"),                       # 200 (150 unless X >= 350)
    BMax=H("BMax"),                       # 295
    BRBody=H("BRBody"),                   # 87.7: the widest Gripper-B tier (body and extended racks)
    ChuckTop=H("ChuckTop"),               # 140, ASSUMED
    ChuckR=H("ChuckR"),
    ChuckX=H("ChuckX"),                   # 111, ASSUMED (the Stamp block's press pose)
    ChuckY=H("ChuckY"),                   # 23, ASSUMED
    RimR=H("RimR"),                       # 126.5: the planned catch basin's wall outer radius
    TipAboveChuckB0=H("TipAboveChuckB0"),  # 281, PHOTO
    BlockTopAboveTip=H("BlockTopAboveTip"),  # 507, PHOTO: tip to the C motor's top
    CapBelowTip=H("CapBelowTip"),
    ShelfU=H("ShelfU"), ShelfV=H("ShelfV"), CapReach=H("CapReach"),
    YZeroAtBack=H("YZeroAtBack"),         # True, MEAS (owner, 2026-12-03, #295)
    USign=H("USign"),                     # +1: the B post toward machine +Y from the syringe axis, ASSUMED
    AR=H("AR"),                           # 65: Gripper-A above its pad, placeholder radius, ASSUMED
)
# The head's mast: the highest point that moves with Z, from the storage interface (which the head interface also
# uses, build_mask_stowage.py MastTop and HeadMastR): h 560 at Z0, r 50 about the head axis.
Head["MastTop"] = V("Head.MastTop", Sto.HeadMast["Top"], "ASSUMED",
                    "tools/stowage_interface.py HeadMast Top (508 MEAS + 52 not measured)")
Head["MastR"] = V("Head.MastR", Sto.HeadMast["R"], "ASSUMED", "tools/stowage_interface.py HeadMast R")
# Syringe block top (the C motor) at B0: chuck top + tip above the chuck + tip to the motor top
Head["SyringeTopB0"] = V("Head.SyringeTopB0", Head["ChuckTop"] + Head["TipAboveChuckB0"] + Head["BlockTopAboveTip"],
                         "PHOTO", "DERIV: ChuckTop + TipAboveChuckB0 + BlockTopAboveTip = 140 + 281 + 507 = 928; "
                         "a photo chain of low confidence (head lead, 2026-12-02): a direct tape reading is owed")
Head["SyringeX"] = (Head["ChuckX"] - Head["ShelfV"], Head["ChuckX"] + Head["ShelfV"])   # 68.5 .. 153.5

# Head axis Y range in this frame: the storage interface's reach band (the head axis at the rearmost Y is 6.5 in from
# the inner back wall, owner 2026-11-16, and Y travels 200), whichever end Y0 is
ReachFront, ReachBack = Sto.Machine["ReachFront"], Sto.Machine["ReachBack"]          # 93.6875, 293.6875


def MachineYToFrameY(y):
    """This frame's Y of a machine Y, with the head interface's YZeroAtBack (True, measured: Y_MIN at the rear)."""
    return ReachBack - y if Head["YZeroAtBack"] else y + ReachFront


Head["ChuckFrameY"] = MachineYToFrameY(Head["ChuckY"])                                 # 270.69 with Y0 at the back

# ------------------------------------------------------------------------------------------ the gantry frame
Member = V("Member", 20.0, "MEAS", "owner, 2026-10-19 (ADR-0015): the gantry is 2020 with a 6 mm slot")
InnerDepth = V("InnerDepth", Sto.Frame["StripD"], "PROVISIONAL",
               "owner, 2026-11-16: 18 1/16 in between the front and back members (tools/stowage_interface.py StripD); "
               "the box needs 463.35 there, an open owner measurement (ADR-0015)")
StripLeftX = V("StripLeftX", Sto.StripLeftMachineX, "ASSUMED",
               "tools/stowage_interface.py StripLeftMachineX: machine X of the storage strip's left edge, the owner's "
               "belief (2026-11-19), not measured; with the box against the right members it would be about 256 (the "
               "storage lead sets it in the storage interface's revision D, #281)")

# The owner's tape readings of 2026-12-03 (issue #348): the head homed at X0 (owner-confirmed), tape in inches at 25.4.
Tape = "owner, 2026-12-03 (#348), tape with the head homed at X0"
XZeroShift = V("XZeroShift", 0.0, "INTERFACE",
               "how far machine X0 has moved toward -X since the 2026-12-03 readings: 0, the X_MIN endstop is where it "
               "was. The owner says it could probably move a few cm toward -X (not measured, not decided). If it moves "
               "by s, set s here: the frame, the side plane, the skin's and tent's side faces and the posts move with "
               "it. The positions chosen here in machine X (inlet, outlet, pass-throughs, sensing ports, the panel "
               "zones' edges) and the head and storage numbers do not: their owners re-place them")
ZToLeftOuter = V("ZToLeftOuter", 4.0 * IN, "MEAS", Tape + ": Z mast center to the frame's left outer edge, 4 in")
ZToRightOuter = V("ZToRightOuter", (35.0 + 6.0 / 32.0) * IN, "MEAS",
                  Tape + ": Z mast center to the frame's right outer edge, 35 6/32 in")
TopMemberAboveTable = V("TopMemberAboveTable", 16.5 * IN, "MEAS",
                        Tape + ": table to the top edge of the front top member, 16.5 in; a cross-check of the h 420 "
                        "design frame (the members sit on the bench, no feet)")
SideRailH = V("SideRailH", 40.0, "MEAS", Tape + ": two horizontal 2040s sit on the front and back top members at the "
              "left and right; their top is 40 above the top member's top. The Y end plates run on them on V-wheels")
SyringeAboveTopMember = V("SyringeAboveTopMember", 26.0 * IN, "MEAS",
                          Tape + ": about 26 in from the front top member's top to the top of the syringe-height (B) "
                          "block, Motor 2, at B0 (fully raised): its highest point (owner via the head lead)")
SyringeFromLeftOuter = V("SyringeFromLeftOuter", 8.5 * IN, "MEAS",
                         Tape + ": the syringe axis center 8.5 in from the frame's left outer edge")
YStepperOverhang = V("YStepperOverhang", 3.0 * IN, "MEAS",
                     Tape + ": the Y steppers stand exactly 3 in outside the frame's left and right outer faces; each "
                     "sits on the outer face of a gantry end plate that rides the side 2040 over the Y travel (owner's "
                     "photos of 2026-12-03). The side walls are derived from it, so they move back in by themselves if "
                     "the motors are ever mounted inboard")
OuterDepthTape = V("OuterDepthTape", 19.75 * IN, "MEAS",
                   Tape + ": outer depth about 19 3/4 in; a cross-check of InnerDepth + 2 members, which stays")
OuterWidthX = V("OuterWidthX", ZToLeftOuter + ZToRightOuter, "DERIV",
                "ZToLeftOuter + ZToRightOuter = 101.6 + 893.7625 = 995.3625 (was 1000, ASSUMED from photos)",
                basis=("ZToLeftOuter", "ZToRightOuter"))
TentTopClear = V("TentTopClear", 50.0, "INTERFACE", "tent roof at least this far over the highest fixed or moving part")
TentWallClear = V("TentWallClear", 25.0, "INTERFACE", "tent film at least this far from anything inside it: the film "
                  "hangs free and moves in drafts; a reach-in hand moves it too")
HeadSkinClear = V("HeadSkinClear", 10.0, "INTERFACE", "rigid skin and frame at least this far from the head's swept "
                  "volume (the head interface's margin of 2 plus room for the X and Y homing overrun, not measured)")

# Members, h bands (bottom, top). tools/draw_wiring.py GantryMembers (owner's tape readings 2026-10-19, the front
# middle member raised to 335 by ADR-0015): front lower 0, middle 335, top 400; back lower 0, center 342, top 400.
# The sides are ASSUMED like the front's lower and top members (owner, 2026-11-28: "like the front"); a side middle
# member is not known.


import draw_wiring as Dw  # noqa: E402  (FreeCAD-free; the cable entries of #330, ADR-0031)

BoxSource = "tools/draw_wiring.py"
if not {"UB", "LB", "UF", "LF"} <= {k for _, _, _, k in Dw.CableEntries}:
    raise RuntimeError("tools/draw_wiring.py predates #330 (ADR-0031): no UB, LB, UF, LF cable entries")
# The gantry stands on the bench with no feet (owner, 2026-12-03), so h 0 is the bench: GantryFootH is the one constant
# the skin's bottom edge, the bench seal and its leak follow. The control box stands on its own rubber feet (owner,
# 2026-12-07, control box issue #350, ADR-0036): tools/draw_wiring.py FootH is the height of its base plate's underside
# over the bench, read here as BoxFootH, and every box height below is its box z plus BoxFootH.
GantryFootH = V("GantryFootH", 0.0, "MEAS", "owner, 2026-12-03 and 2026-12-07 (#350): the gantry's lower members "
                "stand on the bench, no feet")
BoxFootH = V("BoxFootH", Dw.FootH, "CAD", "tools/draw_wiring.py FootH: the control box's rubber feet, its base "
             "plate's underside over the bench (owner 2026-12-07, #350, ADR-0036)")

MemberBands = dict(
    front={n: (z, z + Member) for f, n, z in Dw.GantryMembers if f == "front"},
    back={n: (z, z + Member) for f, n, z in Dw.GantryMembers if f == "back"},
)
MemberBands["left"] = dict(lower=(0.0, Member), top=MemberBands["front"]["top"])
# The right side: tools/draw_wiring.py's right members (#350: the lower one and the middle one, the box's mount, two
# brackets, owner 2026-12-07), and a top member like the front's
MemberBands["right"] = {n: (z, z + Member) for f, n, z in Dw.GantryMembers if f == "right"}
if "lower" not in MemberBands["right"]:
    raise RuntimeError("tools/draw_wiring.py predates #350: no right members in GantryMembers")
MemberBands["right"]["top"] = MemberBands["front"]["top"]
V("MemberBands.front/back", "front %s; back %s" % (MemberBands["front"], MemberBands["back"]), "MEAS",
  "tools/draw_wiring.py GantryMembers (tape readings, owner 2026-10-19; middle raised by ADR-0015)")
V("MemberBands.left/right", "left: lower (0, 20), top %s, no middle member; right: %s"
  % (MemberBands["front"]["top"], ", ".join("%s (%.2f, %.2f)" % (n, b[0], b[1]) for n, b in MemberBands["right"].items())),
  "ASSUMED", "owner, 2026-11-28: the side members like the front's; the left is taken the same. The right middle "
  "member is tools/draw_wiring.py's (#350): the owner sets it to that height, and its inner face stands about "
  "MountPlay off the box's right panels, PROVISIONAL until taped")
TopMemberTop = MemberBands["front"]["top"][1]                                           # 420
# The side 2040s: on the front and back top members at the left and right, 40 tall (MEAS). Their plan (over the side
# members, along the frame's outer depth) is ASSUMED.
SideRailBand = (TopMemberTop, TopMemberTop + SideRailH)                                 # h 420 .. 460
V("SideRails", "h %.0f..%.0f over the side members, along the outer depth" % SideRailBand, "ASSUMED",
  "height MEAS (SideRailH); plan read from the owner's photos of 2026-12-03, not measured", basis=("SideRailH",))
# The syringe tower's top: the B block (Motor 2) at B0, measured from the front top member's top. It rides on the
# gantry, so it moves with the feet. The tent roof uses it; the head interface's SyringeTopB0 chain is not overridden
# here (the head lead adopts this value in #349; read it from there once #349 is on main)
SyringeTowerTop = V("SyringeTowerTop", TopMemberTop + SyringeAboveTopMember, "MEAS",
                    "TopMemberTop + SyringeAboveTopMember = 420 + 660.4 = 1080.4: the tallest syringe part at B0, its "
                    "highest point (owner via the head lead, 2026-12-03); as B lowers the block drops by up to 295",
                    basis=("SyringeAboveTopMember",))

# The control box in this frame (tools/stowage_interface.py Frame: the box is BoxW wide at the right of the strip,
# its frame's front face PanelT behind the front lower member's inner face)
PanelT = Sto.Frame["PanelT"]                       # 3.175, the box's panels
HeadM5H = Sto.Frame["HeadM5H"]                     # 5, its panel screw heads
Box = dict(
    X=(StripLeftX + Sto.Frame["StripW"], StripLeftX + Sto.Frame["StripW"] + Dw.BoxW),   # 616.7 .. 959.6 (frame)
    Y=(Dw.BoxFrontGap, Dw.BoxFrontGap + Dw.BoxD),                                       # 1.94 .. 458.94
    H=(BoxFootH, BoxFootH + Dw.BoxH),                                                   # 12.954 .. 292.354
    TopHeads=BoxFootH + Dw.BoxH + Dw.PanelT + Dw.HeadM5H,                               # 300.529
    Lift=Dw.LiftL,                                                                      # 25.0 (#350)
    LiftMax=Dw.GantryChecks()["lift band"][1],                                          # 34.471, ADR-0015, ADR-0036
    MiddleMemberH=Sto.Frame["MiddleMemberZ"],                                           # 335
)
Box["OuterX"] = (Box["X"][0] - PanelT - HeadM5H, Box["X"][1] + PanelT + HeadM5H)        # with panels and screw heads
Box["BackFace"] = Box["Y"][1] + PanelT                                                  # 463.35: the back panel's face
Box["RightFace"] = Box["X"][1] + PanelT                                                 # 962.775
# In the right middle member's band the box's right panels carry only button-head screws, ButtonM5H proud (the
# brackets and their spacers at the two right lower posts aside): control box lead, 2026-12-07, #350
Box["RightHeadsInBand"] = V("BoxRightHeadsInBand", Dw.ButtonM5H, "CAD", "tools/draw_wiring.py ButtonM5H (#350): within "
                            "the right middle member's band nothing on the box's right panels stands more than this proud "
                            "(button-head screws), except the mount brackets and spacers at the two posts; every right-face "
                            "protrusion is read from FaceProtrusions('right') and checked against P-PSU")
StorageFeet = V("StorageFeet", Sto.Frame.get("FootH"), "CAD" if "FootH" in Sto.Frame else "PROVISIONAL",
                  "tools/stowage_interface.py Frame FootH: its heights are from the bench with the box on its feet "
                  "after the storage lead's feet revision (#421, PR #422); before it (None) its box top, lift, lid band "
                  "and the keep-ins on the box's lid are box z, BoxFootH under the box here")
V("BoxY0", Dw.BoxFrontGap, "CAD", "tools/draw_wiring.py BoxFrontGap (#350): the box frame's front face behind the front "
  "lower member's inner face, centred in the measured gap (residuals 3.85..3.90, owner 2026-12-07). "
  "tools/stowage_interface.py BoxY0 still reads %.3f until the storage lead's revision" % Sto.Frame["BoxY0"])
V("Box", "X %.3f..%.3f, Y %.3f..%.3f, h %.3f..%.3f" % (Box["X"] + Box["Y"] + Box["H"]), "CAD",
  "tools/stowage_interface.py Frame (StripW, BoxW) and tools/draw_wiring.py BoxD, BoxH, BoxFrontGap and FootH; the "
  "strip's machine X is ASSUMED (StripLeftX)", basis=("StripLeftX", "BoxY0", "BoxFootH"))
V("BoxLift", Box["Lift"], "CAD", "tools/draw_wiring.py LiftL (#350): the lift-out lift, inside the lift band %.2f..%.2f "
  "(the feet over the lower members' top faces, the top heads under the front middle member); it keeps the lifted "
  "box's top heads at h %.3f" % (Dw.GantryChecks()["lift band"] + (Box["TopHeads"] + Box["Lift"],)))

# The gantry's side members, at machine X from the 2026-12-03 readings (head at X0, plus XZeroShift). The right inner
# face is measured now, no longer derived from the box (it was 967.775 = the box's right face + panel + screw heads).
LeftOuterX = -ZToLeftOuter + XZeroShift                                                 # -101.6
RightOuterX = ZToRightOuter + XZeroShift                                                # 893.7625
RightInnerX = V("RightInnerX", RightOuterX - Member, "DERIV",
                "ZToRightOuter + XZeroShift - Member = 893.7625 - 20 = 873.7625 (was 967.775, ASSUMED against the box)",
                basis=("ZToRightOuter", "XZeroShift", "Member"))
Frame = dict(
    InnerX=(LeftOuterX + Member, RightInnerX),                                          # -81.6 .. 873.7625
    OuterX=(LeftOuterX, RightOuterX),                                                   # -101.6 .. 893.7625
    InnerY=(0.0, InnerDepth),
    OuterY=(-Member, InnerDepth + Member),                                              # -20 .. 478.7875
    TopH=TopMemberTop,
)
V("Frame", "outer X %.4f..%.4f, inner X %.4f..%.4f" % (Frame["OuterX"] + Frame["InnerX"]), "DERIV",
  "from ZToLeftOuter, ZToRightOuter, XZeroShift and Member (was outer -12.225..987.775, ASSUMED)",
  basis=("ZToLeftOuter", "ZToRightOuter", "XZeroShift"))
# The syringe axis at machine X, against the head interface's ChuckX (111, ASSUMED there); the head lead adopts the
# measured value in #349
SyringeAxisX = V("SyringeAxisX", LeftOuterX + SyringeFromLeftOuter, "DERIV",
                 "-ZToLeftOuter + XZeroShift + SyringeFromLeftOuter = -101.6 + 215.9 = 114.3",
                 basis=("ZToLeftOuter", "SyringeFromLeftOuter", "XZeroShift"))
# With the box against the right members (its right panel's screw heads at the right inner face), where the box and the
# strip would stand (the storage lead's StripLeftMachineX, revision D)
BoxAtRight = (RightInnerX - HeadM5H - PanelT - Dw.BoxW, RightInnerX - HeadM5H - PanelT)  # 522.69 .. 865.59
StripLeftAtRight = BoxAtRight[0] - Sto.Frame["StripW"]                                  # about 256
# The Y steppers: on the outer faces of the gantry's end plates, which ride the side 2040s over the Y travel. Only the
# overhang is measured: the Y sweep and the height band of the plate and motor are owed (ASSUMED here: the inner depth,
# which keeps them between the corner posts, and h 360 to 520, below and above the side 2040s).
YStepperZone = V("YStepperZone", dict(Y=(0.0, InnerDepth), H=(360.0, 520.0)), "ASSUMED",
                 "Y sweep and h band of each Y end plate and motor, not measured (owner's photos of 2026-12-03: the "
                 "plate reaches below the 2040)")
YSteppers = dict(Left=(LeftOuterX - YStepperOverhang, LeftOuterX), Right=(RightOuterX, RightOuterX + YStepperOverhang))
# The side walls: the left and right skin panels and the tent's side walls stand in one plane SideOut outside the frame's
# outer faces, so the film clears the Y steppers by TentWallClear and meets the skin with no ledge, and the rigid
# corner posts inside the film stand HeadSkinClear from the motor face in X without relying on Y, since the plate's Y
# extent at the travel ends is not known (enclosure lead's decisions, #348)
SideOut = V("SideOut", max(YStepperOverhang + TentWallClear, YStepperOverhang + HeadSkinClear + Member), "DERIV",
            "max(YStepperOverhang + TentWallClear, YStepperOverhang + HeadSkinClear + Member) = max(101.2, 106.2) = "
            "106.2: the side plane outside the frame's outer faces; the film stands 30 from the motor face, the posts' "
            "inner faces 10", basis=("YStepperOverhang", "TentWallClear", "HeadSkinClear", "Member"))
SidePlane = (Frame["OuterX"][0] - SideOut, Frame["OuterX"][1] + SideOut)                # -207.8 .. 999.9625

# ------------------------------------------------------------------------------------------ the rigid lower skin
# Panels: 1/8 in clear cast acrylic (the owner's stock material for the box; McMaster 24 x 24 in sheets, laser bed
# 18 x 32 in) screwed to the members' outer faces with M5 into roll-in T-nuts, on a closed-cell foam gasket tape.
# The rear skin stands off on spacers to leave a cable chase behind the box; the left and right skins stand in the side
# plane (SideOut), which leaves a chase beside the box and one on the left.
SkinT = V("SkinT", 3.175, "INTERFACE", "1/8 in cast acrylic (3.18 nominal, up to 3.56: McMaster 8560K259)")
GasketT = V("GasketT", 3.0, "ASSUMED", "closed-cell foam gasket tape between a panel and a member face or spacer, "
            "compressed; the part is not chosen")
ChaseClear = V("ChaseClear", 50.0, "PROVISIONAL",
               "control box lead, 2026-12-02: clear depth from the box's back panel to the rear skin for UB and LB and "
               "their inline connectors (grommet flange 2 + 6 x OD bend at 6 mm OD + cable); used for the right too")
# The spin coater lid, at its open bump stop, reaches about 50.8 behind the back members' outer face (owner, 2026-12-04):
# it sweeps through the space the rear spacers make, so the rear skin stands HeadSkinClear behind it (enclosure lead)
LidBehindRear = V("LidBehindRear", 2.0 * IN, "MEAS", "owner, 2026-12-04 (via the coordinator): at its open bump stop "
                  "the lid reaches about 2 in behind the rear exterior extrusion face ('about')")
RearSpacer = V("RearSpacer", max(math.ceil(Box["BackFace"] + ChaseClear - Frame["OuterY"][1]), LidBehindRear + HeadSkinClear),
               "DERIV", "max(box back face 463.35 + chase 50 - back members' outer face 478.79 = 34.56 rounded up to 35, "
               "LidBehindRear 50.8 + HeadSkinClear 10 = 60.8) = 60.8: the rear skin's spacers (standoffs from the back "
               "members' outer faces); the lid at its open stop sets it (enclosure lead, 2026-12-04; it was 35). Driven "
               "by the as-built lid; returns to 35 once the C2 bracket is built (#365), a one-line change (drop the "
               "LidBehindRear term)",
               basis=(("LidBehindRear", "HeadSkinClear")
                      if LidBehindRear + HeadSkinClear >= math.ceil(Box["BackFace"] + ChaseClear - Frame["OuterY"][1])
                      else ("ChaseClear", "InnerDepth", "BoxY0")))
# The left and right skins stand in the side plane (SideOut), on the outboard corner posts and on spacers from the
# side members like the rear's (#348). The side chases between them and the frame are not capped: skin and film share
# one plane, so the film needs no ledge to seal on, the chases are open to the work area between the side members anyway,
# and the Y end plates sweep through them (enclosure lead, 2026-12-03). The corner baffles at both ends of the rear
# chase and the rear cap keep the HEPA air low. The right chase beside the box is now SideOut deep (it was 25).
# The skin's inner faces (the air side) and outer faces
Skin = dict(
    Front=(Frame["OuterY"][0] - GasketT, Frame["OuterY"][0] - GasketT - SkinT),          # inner, outer (Y)
    Rear=(Frame["OuterY"][1] + RearSpacer, Frame["OuterY"][1] + RearSpacer + SkinT),
    Left=(SidePlane[0], SidePlane[0] - SkinT),
    Right=(SidePlane[1], SidePlane[1] + SkinT),
    H=(0.0 - GantryFootH, TopMemberTop),  # from the bench (GantryFootH under h 0: 0, no feet) to the top members' top faces
)
Skin["PlanX"] = (Skin["Left"][1], Skin["Right"][1])      # outer footprint
Skin["PlanY"] = (Skin["Front"][1], Skin["Rear"][1])
Skin["InX"] = (Skin["Left"][0], Skin["Right"][0])        # inner faces
Skin["InY"] = (Skin["Front"][0], Skin["Rear"][0])
BottomSeal = V("BottomSeal", "foam or brush strip under each panel's bottom edge, on the bench", "INTERFACE",
               "the panels run down to the bench at h -GantryFootH (0: the gantry has no feet, so no gap under the "
               "members). The control box stands on its feet (BoxFootH), which leaves a pocket under it, open to the "
               "work area on every side no lower member backs: BoxBrushSeal closes it")
# The pocket under the control box (#350): its front and back stand over the front and back lower members (the
# frame BoxFrontGap from the front one's inner face; its lower front and back panels are trimmed to start above the
# members' top faces) and its right panels' screw heads at the right lower member's inner face, so only the left side
# is open. A nylon brush or pile strip in a thin holder on the box's left panel, bristles straight down to the bench,
# closes it. In the lower members' band only the box's 2020 frame stands between them, so the strip runs the frame's
# depth and must fit between the members' inner faces. The holder stays inside the panel's screw-head envelope
# (HeadM5H out from its outer face), since the storage floor routes (h 30 or lower) run up to 1 mm from that envelope.
# The right side gets one too only if the box ends up more than a few mm from the right lower member.
BoxBrushSeal = V("BoxBrushSeal", dict(Side="left", Out=4.0, Y=(Dw.BoxFrontGap, Dw.BoxFrontGap + Dw.BoxD),
                                      H=(0.0, BoxFootH + 15.0), Gap=1.0), "INTERFACE",
                 "enclosure lead, 2026-12-07 (#419): a nylon brush or pile strip (strip brush, about 4 deep with its "
                 "holder) screwed to the left lower panel's outer face along the box frame's depth (between the lower "
                 "members), its holder from the panel's bottom edge to 15 above it, the bristles hanging straight down "
                 "to the bench (h 0), at most 1 short of it once worn. Outward it stays inside the screw-head envelope "
                 "(HeadM5H). Operating rule: vacuum under the box at every lift-out")
SideSpacerBand = V("SideSpacerBand", (0.0, Member), "INTERFACE", "the side skins' spacers stand on the lower side "
                   "members only (h 0..20), and the skins on the corner posts: at the top members' height the Y end "
                   "plates and steppers sweep through the side chases (review finding, #348)")
# The tent's side seal (issue #344, the tent builder and the enclosure lead, 2026-12-05): the side film runs on below
# h 420 as a skirt inside the side skin, on a hook strip on the skin's inner face, so inside pressure presses it shut and
# film and skin stay in one plane. The skin builder keeps this band of the L and R skins' inner faces free.
SideSealBand = V("SideSealBand", dict(Y=(0.0, InnerDepth), H=(TopMemberTop - 30.0, TopMemberTop)), "INTERFACE",
                 "the L and R skins' inner faces between the outboard corner posts, h 390..420: the tent film's skirt "
                 "and its hook strip; kept free of fasteners, spacers and labels (tent builder and enclosure lead, "
                 "2026-12-05, #344)", basis=("InnerDepth",))
SkinPerimeter = 2.0 * ((Skin["Right"][1] - Skin["Left"][1]) + (Skin["Rear"][1] - Skin["Front"][1]))   # mm

# Panel zones per face: (name, kind, X or Y range along the face, h range). kind "fixed" is screwed; "hand" comes off
# by hand (knurled M5 thumb screws into the same T-nuts, no tools). Each zone fits one panel (PanelMax), so a builder
# need not split it; a builder may split a zone but never moves its edges.
LaserBed = V("LaserBed", (18 * IN, 32 * IN), "MEAS", "owner: the laser bed is 18 x 32 in")
Sheet = V("Sheet", (24 * IN, 24 * IN), "MEAS", "owner: McMaster 1/8 in clear acrylic, 24 x 24 in sheets, trimmed to "
          "24 x 18 for the laser")
PanelMax = V("PanelMax", (min(LaserBed[0], Sheet[0]), min(LaserBed[1], Sheet[1])), "DERIV",
             "the largest one-piece panel: 457.2 x 609.6 (the bed's 18 in by the sheet's 24 in)")
SyringeHand = V("SyringeHand", Sto.HandSection, "ASSUMED", "a hand and forearm, 100 x 100 mm, as the storage interface's "
                "HandSection; from the front at any B, from both sides of the C carriage (head lead, 2026-12-02)")
FrontSyringeX1 = V("FrontSyringeX1", Head["SyringeX"][1] + SyringeHand, "DERIV",
                   "the syringe block's right side 153.5 + a hand 100 = 253.5: the front-left hand panel's right edge",
                   basis=("Head.ShelfV", "Head.ChuckX", "SyringeHand"))
FrontBoxX0 = V("FrontBoxX0", Box["OuterX"][0] - 18.525, "INTERFACE",
               "the front-right hand panel's left edge, 18.525 left of the box's left panel screw heads (590 at today's "
               "StripLeftX), so the whole box section comes off for the lift-out (ADR-0015); it follows the box",
               basis=("StripLeftX",))
RearBoxX0 = V("RearBoxX0", Box["OuterX"][0] - 20.525, "INTERFACE", "the rear skin's hand panel over the chase starts "
               "20.525 left of the box's left screw heads (588 at today's StripLeftX); it follows the box",
               basis=("StripLeftX",))
RearSplitX = V("RearSplitX", 50.0, "INTERFACE", "the rear skin's fixed part is split here into RL0 and RL, since it "
               "grew by the left chase (#348): each fits one sheet, and the HEPA inlet (X 100..400) stays inside RL")
PanelKerf = V("PanelKerf", 2.0, "INTERFACE", "laser kerf and edge trim: a zone plus this fits one sheet")
PanelZones = dict(
    Front=[("FL", "hand", (Skin["PlanX"][0], FrontSyringeX1), Skin["H"], "syringe swap: the C carriage from the front"),
           ("FC", "fixed", (FrontSyringeX1, FrontBoxX0), Skin["H"], "the storage strip's front, loaded from above; S-IN inside"),
           ("FR", "hand", (FrontBoxX0, Skin["PlanX"][1]), Skin["H"], "the box's lift-out (ADR-0015); carries UF and LF")],
    Rear=[("RL0", "fixed", (Skin["PlanX"][0], RearSplitX), Skin["H"], "behind the left chase and the spin coater"),
          ("RL", "fixed", (RearSplitX, RearBoxX0), Skin["H"], "carries the HEPA inlet, P-SENS, P-DP-PLEN and S-OUT"),
          ("RR", "hand", (RearBoxX0, Skin["PlanX"][1]), Skin["H"], "the chase behind the box: UB's and LB's inline "
           "pairs and two of the box's four bracket screws; carries the mains collar and P-DP-IN inside; off for a "
           "lift-out (control box lead, 2026-12-02)")],
    Left=[("L", "fixed", Skin["PlanY"], Skin["H"], "carries P-AR, P-VALVE and P-EXT")],
    Right=[("R", "hand", Skin["PlanY"], Skin["H"], "the chase beside the box: UR's six GX16 motor pairs and the "
            "gantry PE trunk (h about 184), out of reach through P-PSU; carries the PSU vent collar; off for a lift-out "
            "(control box lead, 2026-12-02)")],
)

# ------------------------------------------------------------------------------------------ the tent
# Four outboard 2020 corner posts from the bench up to the roof ring, in the side plane at the frame's front and back
# outer faces, each tied to the gantry's corner post by two tie struts (TieStruts, below), a 2020 ring at the top, and
# clear anti-static film (part not chosen: its 365 to 405 nm transmission is owed) hung outside the posts: the side
# walls in the side plane (SideOut outside the frame, clear of the Y steppers), the front wall in the frame's front
# outer face, the rear wall over the rear chase cap. The film's bottom edge seals on a hook-and-loop strip along the
# front top member's top face, the rear chase cap at h 420 and, on the sides, the side skins' top edges in the same
# plane (#348: these posts replace the posts on the gantry's corners; no post stands on the side 2040s, where the
# plates' wheels run).
GantryTallTop = V("GantryTallTop", 600.0, "ASSUMED", "the XY rails, X beam, carriages and the X and Y cable chains "
                  "stay inside the frame's inner plan below this height (photos of 2026-11-08; not in the head "
                  "interface: owed measurements)")
TentTopH = V("TentTopH", SyringeTowerTop + TentTopClear, "DERIV",
             "SyringeTowerTop + TentTopClear = 1080.4 + 50 = 1130.4: the roof ring's top (was 1000, ASSUMED over the "
             "photo value 928); the overhead shelf above the syringe tower must clear it (owner: farther than it looks)",
             basis=("SyringeTowerTop", "TentTopClear"))
PostSection = V("PostSection", "2020, 6 mm slot", "INTERFACE", "the gantry's own extrusion and corner bracket kit")
TentPlan = dict(X=SidePlane, Y=Frame["OuterY"])            # the film hangs in the side plane and the frame's front face
# the outboard corner posts stand on the bench in the side plane at the frame's front and back outer corners (between
# them the Y steppers sweep, YStepperZone) and are tied to the frame
Posts = [(x, y) for x in (TentPlan["X"][0], TentPlan["X"][1] - Member)
         for y in (Frame["OuterY"][0], Frame["OuterY"][1] - Member)]
# The tent's tie struts (issue #344, choice 3): one 2020 strut from each outboard post's inner face to the gantry's
# corner post (the frame's outer X face) in the post's front or back plane, a low one on the bench and an upper one
# HeadSkinClear under the Y steppers' band, so the struts and their brackets never meet the steppers' sweep. Boxes
# (x0, x1, y0, y1, h0, h1), post by post in Posts order, the low tie first. The tent builds them; the skin keeps clear.
TieBands = ((Skin["H"][0], Skin["H"][0] + Member),
            (YStepperZone["H"][0] - HeadSkinClear - Member, YStepperZone["H"][0] - HeadSkinClear))
TieStruts = V("TieStruts", [((px + Member, Frame["OuterX"][0]) if px < Frame["OuterX"][0] else (Frame["OuterX"][1], px))
                            + (py, py + Member) + hb for (px, py) in Posts for hb in TieBands], "DERIV",
              "issue #344 choice 3 (tent builder and enclosure lead, 2026-12-05): 2020 tie struts in the front and back "
              "planes between each outboard post and the gantry's corner post, the low tie on the bench (h 0..20) and "
              "the upper one HeadSkinClear under the Y stepper band (h 330..350); the low front-left one backs FL",
              basis=("Member", "SideOut", "Frame", "InnerDepth", "GantryFootH", "YStepperZone",
                     "HeadSkinClear"))
# Chase caps: a strip closing each chase's top at h 420, from the members' outer face to the skin (the film's seal
# lies on it). Rear baffle: a strip at the back center member's height (h 342..362) from its outer face to the rear
# skin, and a corner baffle closing the rear chase's right end from the bench to h 420, so the HEPA air in the rear
# chase enters the work area only between the back lower and center members, below h 342, and cannot rise straight
# to the roof (review finding: the open chase would short-circuit the supply).
ChaseCapT = V("ChaseCapT", 3.175, "INTERFACE", "1/8 in acrylic strip, as the skin")
RearBaffleH = V("RearBaffleH", (MemberBands["back"]["center"][1] - 3.175, MemberBands["back"]["center"][1]), "INTERFACE",
                "a 1/8 in strip at the top of the back center member's h band (342..362, draw_wiring), its underside at "
                "h 358.8: the spin coater lid swings under the member behind the rear face at its open stop, and a baffle "
                "at h 342 would leave it 3.8 (enclosure lead, 2026-12-04)")
TentRingH = (TentTopH - Member, TentTopH)
OverheadShelfH = V("OverheadShelfH", None, "ASSUMED", "the shelf over the syringe tower: height above h 0 not measured")
# The rails and carriages that ride on the top members are guided along them: they may come to the frame's outer faces,
# where the film hangs, but not past them (TallGuidedClear 0, instead of TentWallClear for free-moving parts). How far
# the Y carriages stand out from the side members is owed.
TallGuidedClear = V("TallGuidedClear", 0.0, "INTERFACE", "fixed frame parts and the rails and carriages guided on "
                    "the top members may reach the tent's faces but not pass them; free-moving parts keep TentWallClear. "
                    "The Y end plates and steppers stand outside the frame and are checked on their own (YStepperZone)")
ParkPosition = V("ParkPosition", None, "ASSUMED", "where the gantry parks (X, Y, Z) for the P-ULM lift-out hand path, "
                 "a box lift-out and a syringe swap. The storage interface's rule covers the head only: 'While the "
                 "connectors in P-ULM are unplugged, the head is parked outside y < 382.6 above z 352' "
                 "(tools/stowage_interface.py). The X beam, rails and carriages (h 420..500) also need a Y clear of "
                 "the P-ULM hand path and of the prep towers' plan: not set, owed jointly with the head lead")

# Tent openings, (name, face, along range, h range or Y range on the roof, closure, use)
StorageOpen = V("StorageOpen", (StripLeftX, StripLeftX + Sto.Frame["BoxLeft"], 0.0, Sto.AccessPaths["P-ULM"][4]),
                "CAD", "storage lead, 2026-12-02: loading and service from above only, over the strip from x 0 to the "
                "box's left screw heads (BoxLeft 258.525) and y 0 to the P-ULM hand path's back edge (440)",
                basis=("StripLeftX",))
_PrepTowers = [k for k in Sto.KeepIns if k["Name"] == "PrepTowers"][0]
StorageFlap = V("StorageFlap", dict(X=(StorageOpen[0], Box["X"][1]),
                                    RoofY1=max(StorageOpen[3], max(a[4] for a in _PrepTowers["Adds"]))), "INTERFACE",
                "storage and control box leads, 2026-12-02: F-STO spans the strip and the box's top (its frame face, "
                "959.6 at today's StripLeftX), so the two prep towers (seats h 302.6, pick faces 308) leave upward through "
                "it before the box rises under the front middle member (underside h 335): the lift leaves only 9.4 over "
                "the top panel's screw heads. The front part stays clear of the gantry's right front post (from "
                "RightInnerX); the roof part runs back to the P-ULM hand path's back edge or the towers' back, whichever "
                "is farther", basis=("StripLeftX",))
TentOpenings = [
    dict(Name="F-STO", Face="front+roof", X=StorageFlap["X"], H=(TopMemberTop, TentTopH),
         RoofY=(TentPlan["Y"][0], StorageFlap["RoofY1"]), Closure="two-way zip, L-shaped flap rolled up to the roof ring",
         Use="storage loading over the front top member, the lift-out hand path to P-ULM, and the prep towers out "
             "upward before a box lift-out"),
    dict(Name="F-SYR", Face="front", X=(Frame["InnerX"][0], FrontSyringeX1), H=(TopMemberTop, TentTopH), RoofY=None,
         Closure="two-way zip, flap rolled up", Use="syringe swap above the rigid skin, with panel FL below it"),
]

# ------------------------------------------------------------------------------------------ air
DesignFlowCfm = V("DesignFlowCfm", 40.0, "INTERFACE",
                  "HEPA supply at the design point (enclosure lead's numbers, 2026-12-02): about 120 air changes per "
                  "hour in about 0.55 m3 and 944 cm2 of openings at 0.2 m/s")
MinOutflow = V("MinOutflow", 0.2, "INTERFACE",
               "m/s through every opening: ISO 14644-4 Annex A displacement concept (> 0.2 m/s); the clause is not "
               "checked against the standard yet")
Rho = V("Rho", 1.2, "INTERFACE", "air density, kg/m3")
Cp = V("Cp", 1005.0, "INTERFACE", "air specific heat, J/(kg K)")
Cd = V("Cd", 0.61, "INTERFACE", "sharp-edged orifice discharge coefficient")
PsuFanCfm = V("PsuFanCfm", 10.0, "ASSUMED", "the box's 24 V PSU fan's free-air flow, drawn from the work area and "
              "blown to the room through the vent collar; not read (owner owes the fan's size, flow and direction)")
PsuFanOut = V("PsuFanOut", True, "ASSUMED", "the PSU fan blows toward the right wall (ADR-0010 lays the fan face "
              "toward it); if it blows in, the collar feeds room air into the box and the work area")
InsideHeatW = V("InsideHeatW", 150.0, "ASSUMED", "heat released into the work area (motors, UV lamp, lid LEDs); the "
                "box's own losses leave with its air through the PSU vent collar (#331)")
StokesD = V("StokesD", 5e-6, "INTERFACE", "particle size for the settling estimate (ISO 14644-1 >= 5 um)")
SubstrateD = V("SubstrateD", 0.220, "MEAS", "owner, 2026-11-24 (#251): substrates up to about 220 mm")

# Inlet: the HEPA fan-filter unit stands outside the rear skin, low on the left half, and blows into the rear
# chase, which spreads the air along the back between the back members (lower 0..20, center 342..362) as a low,
# diffused inlet. Clean air rises past the spin coater and the storage first, then past the gantry's rails and
# chains, and leaves at the roof: the gantry's own particles are carried away from the film, and the heat rises
# with the flow. Top-down supply was rejected: it would carry the rails' and chains' particles down onto the film.
Inlet = V("Inlet", dict(Face="Rear", X=(100.0, 400.0), H=(60.0, 300.0)), "INTERFACE",
          "rear skin opening for the FFU's outlet, 300 x 240 mm: behind the spin coater and left of the box, between "
          "the back lower and center members")
FfuDepth = V("FfuDepth", 200.0, "ASSUMED", "the fan-filter unit's depth behind the rear skin; part not chosen")
# Outlet: an open grille in a rigid frame in the roof film left of the storage flap, no flap (see Flap below). Its size is
# set by the stack effect, not by the mean outflow: the warm air inside is lighter, so the inside-minus-room pressure
# grows by g (rho_room - rho_in) per meter of height, and a large roof outlet would leave the low leaks drawing room
# air in at film height (review finding). The generator solves the pressure by height and checks every opening.
Outlet = V("Outlet", dict(Face="Roof", X=(255.0, 330.0), Y=(183.0, 317.0)), "INTERFACE",
           "75 x 134 mm grille (100.5 cm2) in the roof left of the storage flap F-STO (moved out of it when F-STO grew "
           "over the box, control box lead, 2026-12-02), 20 clear of the flap and a hand's width right of the syringe "
           "tower; "
           "sized by the stack effect and by the FFU's flow margin: at 100 cm2 every opening keeps 0.2 m/s out down to "
           "about 27 CFM from the FFU (a third under nominal, a loading filter), at about 1 Pa")
RoomK = V("RoomK", 293.0, "ASSUMED", "room air temperature, K (20 C), for the stack effect")
FlapFilmPa = V("FlapFilmPa", 1390.0 * 25e-6 * 9.81, "DERIV",
               "a 0.025 mm PET flap lying on a level grille opens only above m g / A = 1390 x 25e-6 x 9.81 = 0.34 Pa")
# Leaks, cm2, each ASSUMED until the skin is built and smoke-tested
# Leaks: name: (area cm2, height h of its center), each ASSUMED until the skin is built and smoke-tested
TentPerimeter = 2.0 * ((TentPlan["X"][1] - TentPlan["X"][0]) + (TentPlan["Y"][1] - TentPlan["Y"][0]))   # mm
Leaks = V("Leaks", dict(BottomSeal=(round(0.05 * SkinPerimeter / 10.0, 1), 0.0 - GantryFootH),
                        PassThroughSeals=(18.0, 120.0),
                        PanelSeams=(5.0, 200.0), TentSeal=(round(0.1 * TentPerimeter / 10.0, 1), 420.0),
                        Zips=(10.0, 700.0), PsuCollarMember=(2.0, 100.0)), "ASSUMED",
          "bottom seal 0.5 mm over the skin's perimeter (%.2f m) at the bench; 3 split seals 5 each and 3 bulkheads and "
          "glands 1 each, about h 120; gasketed panel seams 5; the film's seal 1 mm over its bottom edge (%.2f m) at "
          "h 420; zips 10; where P-PSU passes under the right middle member: its foam strip on the member's bottom "
          "face over a slot cover and the foam strip closing the gap from the member to the box, 0.5 mm over about "
          "0.25 m (1.2), and the member's T-slot ends past the foam, 4 of 0.2 (0.8), about h 100"
          % (SkinPerimeter / 1000.0, TentPerimeter / 1000.0))

# ------------------------------------------------------------------------------------------ pass-throughs
# Box entries from tools/draw_wiring.py (CableEntries, GrommetAt(), PanelWall, MainsSpan, PsuVentSpan, DoorGland,
# BackPeStud). Face u runs from the box's left face on the front and back walls and from its front face on the side
# walls (tools/draw_wiring.py, the comment above PanelWall); v is up from the panel's bottom.
def BoxEntry(key):
    for (panel, u, v, cables), (_, _, _, k) in zip(Dw.GrommetAt(), Dw.CableEntries):
        if k == key:
            wall, z0 = Dw.PanelWall[panel]
            return dict(Key=key, Wall=wall, U=u, H=BoxFootH + z0 + v, Cables=cables)
    raise KeyError(key)


Entries = {k: BoxEntry(k) for k in ("UF", "LF", "UB", "LB", "UR", "UL", "ULM")}
for _k, _e in Entries.items():
    _e["At"] = ((Box["X"][0] + _e["U"], _e["H"]) if _e["Wall"] in ("front", "back")
                else (Box["Y"][0] + _e["U"], _e["H"]))
V("Entries", ", ".join("%s %s u %.1f h %.2f" % (k, e["Wall"], e["U"], e["H"]) for k, e in Entries.items()), "CAD",
  BoxSource)
# A panel window's v runs up from the panel's bottom edge, which stands PanelWall's box z over the base plate's
# underside (the lower front and back panels are trimmed to start at box z LowerTrim, #350): h = BoxFootH + z0 + v
_wLo = Dw.PanelWindow(Dw.BackPanel)                                   # (u0, v0, u1, v1) of the lower back window
_wRt = Dw.PanelWindow(Dw.PsuVentPanel)                                # the lower right panel's window
_zLo, _zRt = BoxFootH + Dw.PanelWall[Dw.BackPanel][1], BoxFootH + Dw.PanelWall[Dw.PsuVentPanel][1]
MainsCollar = dict(U=tuple(Dw.MainsSpan), H=(_zLo + _wLo[1], _zLo + _wLo[3]))         # u 183.9..322.9, h 34.54..100.54
PsuVentCollar = dict(U=tuple(Dw.PsuVentSpan), H=(_zRt + _wRt[1], _zRt + _wRt[3]))     # box x 23..263, h 34.54..100.54
CollarWall = V("CollarWall", 1.2, "INTERFACE", "collar sleeve wall (printed or thin sheet), a closed tube from the skin "
               "to the box. Where a member can come closer to the sleeve's top or bottom edge than a wall plus "
               "CollarWallClear, over its setting band and the box's foot settle (P-PSU under the right middle member: "
               "1.59 from the window's top to the member's bottom face at least, #350), the sleeve has no wall there, "
               "from the box's panel out to the member's outer face: the member's face, with a foam strip over a slot "
               "cover (CollarEdgeFoam), closes it, so no wall can reach the member, and the sleeve still slides out "
               "outward past it. A foam strip on the member's inner face (CollarFoam) closes "
               "the gap from the member to the box. P-MAINS no longer sits on the back lower member (its bottom is "
               "BoxFootH + 21.59 over it, the member's top at 20), so it has a bottom wall. A sleeve crossing a "
               "member's band in the middle of its window is not built: the notched design for that case is parked "
               "(enclosure lead, 2026-12-07)")
CollarWallClear = V("CollarWallClear", 1.0, "INTERFACE", "least clearance from a collar sleeve's wall to a member, "
                     "for print tolerance and a seal: closer than a wall plus this, the member closes the edge instead "
                     "(a closed top wall under the right middle member would leave 0.39: enclosure lead, 2026-12-07)")
CollarEdgeFoam = V("CollarEdgeFoam", 6.0, "ASSUMED", "6 mm metric closed-cell sponge tape (no part chosen) on a member's "
                   "face over a slot cover, where the member closes a collar's edge: it fills the gap from the sleeve's "
                   "side walls to the member over the member's setting band and the box's foot settle, 1.59..4.09 at "
                   "P-PSU, inside the sponge's working compression (CollarEdgeFoamWork): it must be 4.09 / 0.80 = 5.11 "
                   "or thicker and 1.59 / 0.25 = 6.36 or thinner. Enclosure lead, 2026-12-07: 6 mm runs 32..74 %; "
                   "1/4 in (6.35) sits on the 75 % limit, 3/16 in (4.76) falls to 14 %")
CollarFoam = V("CollarFoam", 8.0, "INTERFACE", "uncompressed thickness of the soft foam strip that closes the gap from "
               "the right middle member's inner face to the box's right panel over P-PSU's width; it wipes the panel "
               "during a lift-out (enclosure lead, 2026-12-07)")
RightMemberMount = V("RightMemberMount", tuple(Dw.RightMidTopTol), "CAD",
                     "tools/draw_wiring.py RightMidTopTol, agreed by the control box and enclosure leads, 2026-12-07 "
                     "(#350's assembly sheets 5 and 7): the right middle member is what floats in the mount brackets' "
                     "slots, so it is set 0 to 1.5 above its drawn height, never lower")
BoxFootSettle = V("BoxFootSettle", Dw.FootSettle, "CAD",
                  "tools/draw_wiring.py FootSettle (#350): the box may sit up to this much lower than drawn as its "
                  "rubber feet settle; the gantry's members stand on the bench and do not move with it")
CollarEdgeFoamWork = V("CollarEdgeFoamWork", (0.20, 0.75), "ASSUMED", "working compression of a soft PU or EPDM sponge "
                       "strip (no part chosen); 75 % stands for its compression-set limit until a part's datasheet "
                       "gives one")
MountPlayRange = V("MountPlayRange", (5.4, 6.09), "PROVISIONAL", "control box lead, 2026-12-07: the right middle "
                   "member's inner face 5.9 out from the box's right panels (tools/draw_wiring.py MountPlay), low end "
                   "5.4, until the owner's tape; the 2026-12-05 scan reads 5.95 to 6.09")
V("MainsCollar", "u %.1f..%.1f, h %.2f..%.2f" % (MainsCollar["U"] + MainsCollar["H"]), "CAD",
  BoxSource + ": MainsSpan and the lower back window; control box lead's recommendation, 2026-12-02")
V("PsuVentCollar", "box x %.1f..%.1f, h %.2f..%.2f" % (PsuVentCollar["U"] + PsuVentCollar["H"]), "CAD",
  BoxSource + ": PsuVentSpan on the lower right panel window")
SplitSeal = V("SplitSeal", 50.0, "ASSUMED", "split cable-entry seal (a grommet plate that closes around cables with "
              "connectors on), hole size; part not chosen")
ArgonTube = V("ArgonTube", 4.0, "PROVISIONAL", "spin coater lead, 2026-12-02: one push-in bulkhead for 4 mm OD tube "
              "on the -X side near the spin coater; 4 x 2 mm PTFE to the #251 diffuser; it crosses the lid's vertical pivot as a "
              "twist about that axis, with a service loop along it (PU allowed there)")
ArgonFlowLpm = V("ArgonFlowLpm", (2.0, 5.0), "PROVISIONAL", "spin coater lead, 2026-12-02: 2 to 5 L/min")
ArgonDeadVolMl = V("ArgonDeadVolMl", math.pi * 1.0 ** 2 * 2000.0 / 1000.0, "DERIV",
                   "2 m of 4 x 2 mm PTFE: pi x 1^2 x 2000 = 6.28 mL, about 0.19 s at 2 L/min")
# The argon solenoid (normally closed) has no mount today and sits loose on the table (owner via the enclosure lead,
# 2026-12-02). It goes OUTSIDE the enclosure on the -X side, after the regulator, next to the bulkhead: line order
# cylinder, regulator, valve, bulkhead, with room for the 4 mm push-in and a short tube. Its bracket is a later part
# issue; its body size and port threads are owed (#251 asks for the outlet thread). Proposed by the spin coater lead;
# the owner has not confirmed the valve outside.
ValveZone = V("ValveZone", dict(Face="Left", Out=100.0, Y=(320.0, 440.0), H=(60.0, 200.0)), "ASSUMED",
              "reserved volume outside the left skin for the valve and its fittings: 100 out from the skin, Y 320..440, "
              "h 60..200 (body size not measured)")
ValveGland = V("ValveGland", 16.0, "ASSUMED", "cable gland for the valve's coil cable (M16 hole), strain relief at the "
               "skin; the cable runs from the pin 42 relay in the box out by UB, along the rear chase and out here")
SensorBox = V("SensorBox", (41.0, 41.0, 12.0), "PROVISIONAL", "sensors lead, 2026-12-02: SPS30 about 41 x 41 x 12 from "
              "its datasheet's mechanical drawing; the hub builder confirms; parts not bought")
ExtractD = V("ExtractD", 50.0, "ASSUMED", "reserved extraction port, capped (2 in); connecting it to any exhaust is "
             "not in this interface")

PassThroughs = [
    dict(Name="P-MAINS", Face="Rear", Kind="collar",
         X=(Box["X"][0] + MainsCollar["U"][0], Box["X"][0] + MainsCollar["U"][1]), H=MainsCollar["H"],
         Seal="gasketed collar from the rear skin to the box's lower back panel; room air inside it",
         Carries="IEC inlet cord and Q0 (a hand reaches the switch), M20 door cable gland, the HEPA fan's feed "
                 "(a new gland inside the span: control box lead), the back PE stud"),
    dict(Name="P-PSU", Face="Right", Kind="collar",
         Y=(Box["Y"][0] + PsuVentCollar["U"][0], Box["Y"][0] + PsuVentCollar["U"][1]), H=PsuVentCollar["H"],
         Seal="gasketed collar from the right skin to the box's lower right panel; comes off from outside by hand",
         Carries="the PSU fan's exhaust to the room (the box's heat)"),
    dict(Name="P-UF", Face="Front", Kind="hole", X=Entries["UF"]["At"][0], H=Entries["UF"]["At"][1], D=SplitSeal,
         Seal="split cable-entry seal in hand panel FR", Carries=Entries["UF"]["Cables"] + "; the bench laptop's USB"),
    dict(Name="P-LF", Face="Front", Kind="hole", X=Entries["LF"]["At"][0], H=Entries["LF"]["At"][1], D=SplitSeal,
         Seal="split cable-entry seal in hand panel FR", Carries=Entries["LF"]["Cables"]),
    dict(Name="P-AR", Face="Left", Kind="hole", Y=340.0, H=120.0, D=10.0,
         Seal="push-in bulkhead union for 4 mm OD tube (hole ASSUMED 10)",
         Carries="argon from the valve outside to the #251 lid diffuser"),
    dict(Name="P-VALVE", Face="Left", Kind="hole", Y=390.0, H=120.0, D=ValveGland,
         Seal="cable gland with strain relief", Carries="the argon valve's coil cable from the pin 42 relay"),
    dict(Name="P-SENS", Face="Rear", Kind="hole", X=500.0, H=120.0, D=SplitSeal,
         Seal="split cable-entry seal", Carries="the outside SPS30 and T/RH cable (sensors issue #333)"),
    dict(Name="P-DP-PLEN", Face="Rear", Kind="hole", X=430.0, H=260.0, D=10.0,
         Seal="sealed bulkhead fitting for the dP tube",
         Carries="the tube from the FFU's plenum tap (between its fan and its filter) to the SDP810 (#333)"),
    dict(Name="P-EXT", Face="Left", Kind="hole", Y=Head["ChuckFrameY"], H=200.0, D=ExtractD,
         Seal="capped duct stub", Carries="reserved: local extraction at the spin bowl; its inlet is low in the trough "
                                          "wall, below the substrate plane, outside the 220 mm disk, tangential in the "
                                          "spin direction (spin coater lead; ASSUMED until #302). It draws less than "
                                          "MaxExtraction, and is off, or below the argon flow, whenever the argon "
                                          "valve is open or the chuck spins (the argon window spans the UV cure, not "
                                          "only the spin)"),
]
V("PassThroughs", ", ".join(p["Name"] for p in PassThroughs), "ASSUMED",
  "positions of P-AR, P-VALVE, P-SENS, P-DP-PLEN and P-EXT are ASSUMED; P-MAINS, P-PSU, P-UF and P-LF follow the "
  "box entries")

# Sensing ports (sensors lead, 2026-12-02; issue #333): PROVISIONAL envelopes, parts not bought. Requirements:
#   S-IN (inside SPS30): near the spin coater at about bowl-rim height, its nearest point 200 to 300 mm from the bowl's
#     edge, out of the head's swept volume and the FFU's supply, its inlet not facing the bowl nor in line of sight of
#     the open lid (resin spray), inlet and outlet unblocked. Cable to the hub (UART).
#   S-OUT (outside SPS30): room air outside, near the FFU's intake, away from the outlet and the PSU collar's exhaust.
#   dpfilt (sensors lead, 2026-12-02): the pressure across the HEPA filter, the FFU's plenum (between its fan and its
#     filter) minus the work area, on an SDP810 on the hub; the -125Pa or -500Pa variant chosen, with margin, from the
#     plenum pressure at 26.7 CFM on the FFU's fan curve (dpFiltMax), so a loaded filter cannot saturate it. It
#     replaces an enclosure-to-room dP, which at about 1 Pa (computed) is near the SDP810 0.08 Pa zero-point accuracy
#     plus drafts. The same drop can mean a loaded filter or a weak fan, so filt low (dpFiltMin, the clean filter's
#     drop at 26.7 CFM: a stopped or slowed fan) and filt high (dpFiltMax: a loaded filter) bound the flow together
#     (#333). A weak fan on a partly loaded filter is caught only by the commissioning anemometer reading.
#   P-DP-IN (the work-area tap): any still spot inside reachable from the rear chase, its opening across the local
#     flow.
#   Routing (control box lead via the sensors lead, 2026-12-02): UF and LF leave the box toward the operator panel
#     outside the envelope, so every sensor cable and tube that starts inside enters the box through UB, by way of the
#     rear chase.
#   P-DP-PLEN: a tap in the FFU's plenum (the FFU part provides it), its tube through a sealed bulkhead in the rear
#     skin. Both tubes run to the SDP810 in the box, about the same length (coil the shorter), no kinks.
# Placement here: with the ASSUMED chuck (X 111, frame Y 270.7) the head's swept volume covers the whole interior plan
# from Y 6 to 381 at rim height, and the 200 to 300 mm band misses the left skin, so the inside sensor and port go on
# the inside face of the fixed front panel FC, in the 29 mm between the head's reach and the skin. Its cable stays out
# of the box's lift-out sweep (h up to 335 over the box's width): along the front middle member's top face (h 355 to
# 400), down the right chase (outside the sweep) and along the rear chase to UB. P-DP-IN sits in the rear chase behind
# the box, still air away from the inlet, so its tube to UB is short.
_Sb = SensorBox
TrhBox = V("TrhBox", (20.0, 20.0, 10.0), "ASSUMED", "sensors lead, 2026-12-02: the inside T/RH sensor (#239), about "
           "20 x 20 x 10 (X, h, depth); part not chosen")
SensingPorts = [
    dict(Name="S-IN", Box=(280.0, 280.0 + _Sb[0], Skin["Front"][0], Skin["Front"][0] + _Sb[2], 170.0, 170.0 + _Sb[1]),
         Facing="+X (away from the bowl)", Mount="on the inside face of panel FC",
         Cable="UART to UB, about 1.9 m: up FC's inside face to the front middle member's top (h 355..400) and along "
               "it, down the right chase, through a split seal in the corner baffle, along the rear chase to UB; out of "
               "the lift-out sweep"),
    dict(Name="S-TRH", Box=(325.0, 325.0 + TrhBox[0], Skin["Front"][0], Skin["Front"][0] + TrhBox[2], 170.0,
                            170.0 + TrhBox[1]),
         Facing="+X (away from the bowl)", Mount="on the inside face of panel FC, beside S-IN",
         Cable="the inside T/RH (#239 tenc and rh), bundled with S-IN's cable on the same route to UB, about 1.9 m "
               "(too long for plain I2C0)"),
    dict(Name="P-DP-IN", Box=(Box["X"][1] - 19.6, Box["X"][1] + 0.4, Skin["Rear"][0] - 10.0, Skin["Rear"][0], 300.0,
                              320.0),
         Facing="-X, along the skin and across the flow", Mount="tube end on a clip on panel RR's inside face, in the "
                                                               "rear chase behind the box, above the box's top",
         Cable="the dpfilt downstream tube to UB: about 0.45 m"),
    dict(Name="S-OUT", Box=(440.0, 440.0 + _Sb[0], Skin["Rear"][1], Skin["Rear"][1] + _Sb[2], 160.0, 160.0 + _Sb[1]),
         Facing="down", Mount="on the outside face of panel RL, beside the FFU",
         Cable="UART through P-SENS and the rear chase to UB: about 0.4 m"),

]
SensorClear = V("SensorClear", dict(BowlMin=200.0, BowlMax=300.0, Inlet=300.0, Outlet=300.0), "PROVISIONAL",
                "sensors lead, 2026-12-02: S-IN 200 to 300 from the bowl's edge; ports and S-IN at least 300 (INTERFACE) "
                "from the HEPA inlet and the outlet")
DpPlenTube = V("DpPlenTube", "about 0.35 m: the FFU's tap to P-DP-PLEN, then the rear chase to UB; coil it to match "
               "the 0.45 m work-area tube", "ASSUMED", "the tap's place on the FFU waits on the part")

# Air volume (DERIV in the generator from the solids) and the commissioning test
IsoClass = V("IsoClass", 7, "INTERFACE", "target: about ISO 14644-1 class 7 inside (issue #332)")
CounterLpm = V("CounterLpm", 0.1 * CFM * 60000.0, "INTERFACE",
               "a borrowed 0.1 CFM particle counter: 0.1 x 28.317 = 2.83 L/min")

# ------------------------------------------------------------------------------------------ neighbors
NeighborRoom = V("NeighborRoom", None, "ASSUMED", "free room left, right and behind the skin's footprint: not "
                  "measured (a dict Left, Rear, Right in mm once it is). The nearest neighbors (owner's photos of "
                  "2026-12-03): an instrument cabinet on the left (Y2) side, the operator display's arm pole on the "
                  "right (Y1) side")
NeighborNeed = V("NeighborNeed", dict(Left=ValveZone["Out"] + 50.0, Rear=FfuDepth + 100.0, Right=100.0, Front=None),
                  "DERIV",
                  "room each side needs: left the valve zone and its fittings (the cylinder and regulator stand beyond); "
                  "rear the FFU and a hand to Q0 in the mains collar; "
                  "right the PSU collar's exhaust and a hand to free it; front the operator", basis=("ValveZone", "FfuDepth"))

# ------------------------------------------------------------------------------------------ owed measurements
OwedMeasurements = [
    ("storage strip X", "StripLeftX", "not a reading: the storage lead sets StripLeftMachineX to about 256 in the "
     "storage interface's revision D (#281), which puts the box against the right members"),
    ("box X in the gantry", "StripLeftX", "once the box is built: the gap from its right panel's screw heads to the "
     "right members' inner face (reading 4)"),
    ("member heights on all four faces", "MemberBands", "every member's bottom and top face, left and right sides too"),
    ("side 2040s' plan", "SideRails", "their X over the side members and their Y ends"),
    ("Y steppers", "YStepperZone", "the bottom of each Y end plate and of its motor, and the plate's top, as heights; "
     "the Y range the motor sweeps (whether it reaches the corner posts' Y)"),
    ("syringe block in the head interface", "Head.SyringeTopB0, Head.ShelfU, Head.ShelfV",
     "not a reading: the head lead adopts the measured top (SyringeTowerTop, 1080.4) and X (114.3) in #349; until "
     "then the head's syringe obstacle stays the photo chain (928, X 111)"),
    ("X beam, carriages, rails", "GantryTallTop", "their highest points and plan extents"),
    ("X and Y chains", "GantryTallTop", "position, loop radius and highest point of each chain"),
    ("Z above the head top", "Head.MastTop", "what moves with Z above the head top (the 52 over the C-collar is a "
     "placeholder; a Z extrusion sliding through its carriage rises above the head at Z0): a roof-height driver"),
    ("neighbor clearance", "NeighborRoom", "free bench width beyond the left and right side planes (to the instrument "
     "cabinet on the left, the display's arm pole on the right) and behind the bench"),
    ("overhead shelf height", "OverheadShelfH", "the shelf over the syringe tower, above h 0, against the roof at "
     "h 1130.4"),
    ("barrel removal path", "PanelZones FL, F-SYR", "how the barrel leaves the adapter; the owner shows it once"),
    ("PSU fan", "PsuFanCfm, PsuFanOut", "direction (arrow), diameter and rated flow"),
    ("IEC inlet part", "MainsCollar", "the inlet's flange and cut-out (draw_wiring MainsCuts is None)"),
    ("right middle member", "MemberBands.left/right, BoxRightHeadsInBand", "its inner face from the box's right "
     "panels (MountPlay, 5.9 PROVISIONAL) and its height as set, once the owner has moved it (#350)"),
    ("side 2040 inner face", "SideRails", "the left side 2040's inner face, measured from the Z center at X0, to confirm "
     "that the post and the rail are flush (the Gripper-B warning rests on it)"),
    ("X beam left end", "GantryTallTop", "the inboard X and the heights of the X beam's left-end hardware: its corner "
     "brackets and the X endstop, above the side 2040 (Gripper-B's camera bridge band, h 461.7..499.7)"),
    ("lid top plate", "LidModel", "the top plate's thickness (taken as 1/8 in) and the PC4-M10 push-in fitting's "
     "height on the #251 diffuser cup, from #302"),
    ("C2 stops", "LidC2", "C2 stops at both ends, rigid at the chuck end (#236): the design sweep runs from cure to "
     "park with no over-swing; the park stop at 65 deg is provisional (#302)"),
    ("left side members (low priority)", "LeftSideBandClear", "confirm with the owner's full machine scan that no "
     "left side member stands between h 295 and 338 (the rule moves any found out of the band)"),
    ("as-built lid", "LidOverSwingDeg", "until the C2 bracket is built, the as-built lid (pivot X 127, parking toward +X) "
     "has its light bump stop at the open end and no known stop at the cure end (32 deg reserved)"),
    ("parts above the lid", "LidModel", "parts above the lid's top plate must stay under h 342 where the lid passes "
     "under the back center member (3.8 left over the plates)"),
    ("basin rim height", "BasinRimH", "the basin's rim above the table (276.2 taken from the module's 176.2 plus the "
     "basin, stacked), for the basin envelope"),
    ("spin coater module", "SpinModule", "the module's lift height for its lift-out service path (straight up, then "
     "out through a hand zone or F-SYR; its 203.2 diameter and 176.2 height are measured), from #302"),
    ("chuck place and height", "Head.ChuckX, Head.ChuckY, Head.ChuckTop", "the head interface's owed values; the owner "
     "read the chuck top at about h 235 (9 1/4 in) on 2026-12-04, which the head lead adopts in #349. The bowl envelope's "
     "base moves with the head interface's ChuckTop (140 there today) once #349 lands"),
    ("B post side", "Head.USign", "which side of the barrel the B post stands on, seen from the "
     "front; the syringe swap from the front holds only with the post behind the barrel"),
    ("spin coater lid", "LidModel", "the #236 UV sensor arm's swept volume, from #302"),
    ("lid swing per servo degree", "LidOverSwingDeg", "the lid's plan angle per servo degree (the horn-to-lid "
     "linkage, about 1.06), from #302"),
    ("argon valve", "ValveZone, ValveGland", "body size and port threads; the regulator outlet's tube size"),
    ("Y carriages", "TallGuidedClear", "how far the Y carriages and rail ends stand out from the side top members"),
    ("service park position", "ParkPosition", "the head per the storage rule (outside y < 382.6 above z 352 while "
     "P-ULM is unplugged); the X beam, rails and carriages at a Y clear of the P-ULM hand path and of the prep towers' "
     "plan (owed jointly with the head lead)"),
    ("J_MAX_POS", "Head B sweep", "an action, not a reading: lower J_MAX_POS to the measured B at a dose (the head "
     "interface's warning); until then B 295 drives the B post 24 mm lower than the swept volume here"),
    ("tent film UV", "TentFilm", "transmission at 365 to 405 nm of the chosen film"),
]

# The spin coater lid (owner, 2026-12-04, corrected the same day via the spin coater lead, then measured parked the same
# day; earlier values: spin coater lead, 2026-12-02 and 2026-12-03, PHOTO grade from the lab's arXiv preprint 2608.00369,
# fig. 2). The lid does not hinge up: it swings flat, at one height, about a vertical axis on a rear vertical member.
# Servo 30 (M280 P1) parks it toward +X, the storage side, and servo 115 puts it over the chuck; the owner calls the swing
# "just about 90" deg, and from the measured pivot and stowed centre it is about 76 deg to the head interface's chuck. At
# the open end a light bump stop holds it (MEAS). The cure end has no known stop: M280 has no clamp (0 to 180), so at
# about 1.06 lid deg per servo deg a typed S above 115 can swing it past cure, and 32 deg is reserved there (ASSUMED).
# The #236 cure overtravel (servo 115 to about 130) is lost motion for the lid: only the UV sensor arm moves, while a cam
# lowers it into the bowl.
# The lid is two acrylic plates on standoffs 38.1 apart (MEAS) with the relay boards, terminal blocks and heatsinks
# between them: the 1/16 in LED plate (MEAS, #251) below and a 1/8 in top plate (ASSUMED), 42.86 in all (LidStackT).
# The parked lid passes under the back center member (h 342), so the swept slab is the plates alone, and anything
# standing above the top plate must stay under h 342 there (3.8 left, owed). The #251 diffuser (cup 20.4 above the LED
# plate, CAD/11_spin_coater/11-10_Lid_diffuser_v02_checks.txt, about 33 to 36 with its PC4-M10 fitting) sits between the
# plates. The argon line and the lid cables cross the pivot as a twist about the vertical axis, with a service loop along
# it, not as a hinge bend.
# Swept volume: a horizontal slab from the measured lid bottom up by LidStackT, its centre on an arc of the measured arm
# about the measured pivot, from 32 deg past the cure position (the arm pointing at the head interface's chuck) to the
# open bump stop. Parked toward +X its swing crosses the library: an open design conflict, issue #365.
LidPlateGap = V("LidPlateGap", 1.5 * IN, "MEAS", "owner, 2026-12-04 (via the coordinator): the gap between the lid's "
                 "two plates, 1.5 in; the #251 diffuser cup with its fitting (about 33 to 36) fits in it")
LidLedPlateT = V("LidLedPlateT", IN / 16.0, "MEAS", "the lid's LED plate, 1/16 in acrylic (#251, measured 2026-11-24)")
LidTopPlateT = V("LidTopPlateT", IN / 8.0, "ASSUMED", "the lid's top plate, taken as 1/8 in acrylic; not measured")
LidStackT = V("LidStackT", LidPlateGap + LidLedPlateT + LidTopPlateT, "DERIV",
              "LidPlateGap 38.1 + LidLedPlateT 1.5875 + LidTopPlateT 3.175 = 42.8625: the plates alone",
              basis=("LidPlateGap", "LidLedPlateT", "LidTopPlateT"))
LidD = V("LidD", 9.5 * IN, "MEAS", "owner, 2026-12-04: the lid is 9.5 in across")
LidModel = V("LidModel", dict(Thick=LidStackT, ServoDeg=(0.0, 180.0), ArmServoDeg=130.0), "ASSUMED",
             "lid thickness = LidStackT 42.86, the plates alone, since the parked lid passes under the back center "
             "member (enclosure lead, 2026-12-04; it was 60, the plates plus what stands on them); the servo's full "
             "range (M280 P1 has no clamp) and the #236 UV arm's overtravel; to be replaced from #302",
             basis=("LidStackT",))
LidNormalOpenDeg = V("LidNormalOpenDeg", 90.0, "MEAS", "owner, 2026-12-04: 'just about 90' deg in plan between park "
                     "(servo 30) and cure (servo 115), about the lid's vertical pivot axis; LidSwingDeg is the swing "
                     "derived from the measured pivot and stowed centre")
LidOverSwingDeg = V("LidOverSwingDeg", 32.0, "ASSUMED", "reserved past the cure end only (the open end has a bump stop, "
                    "MEAS): a typed S above 115 at about 1.06 lid deg per servo deg (spin coater lead, 2026-12-04), "
                    "unless a stop exists there")
LidPivotSide = V("LidPivotSide", "rear", "MEAS", "owner, 2026-12-04: the lid swings about a vertical axis on a rear "
                 "vertical member, at the RMR's rear, which is machine -Y (Head.YZeroAtBack, measured 2026-12-03)",
                 basis=("Head.YZeroAtBack",))
BasinD = V("BasinD", 252.0, "CAD", "spin coater lead, 2026-12-05: tight bounding box of "
           "CAD/11_spin_coater/11-01_Catch_basin_242mm_v01_1pcs_N0.6_PET-CF.STEP, 252.0 x 252.0 x 100.0, max radius "
           "126.0 at basin z 31.3; the prototype has the same footprint (owner). Was 261.9 PROVISIONAL, the loose box")
BasinRimH = V("BasinRimH", 276.2, "ASSUMED", "spin coater lead, 2026-12-04: the basin's rim at h 276.2 = the module's "
              "176.2 to the basin (MEAS, SpinModule) + the basin's height, taking the basin on the module and the module "
              "on the table")
# The parked lid, measured (owner, 2026-12-04, via the coordinator): X from the frame's left outer face (so it moves with
# XZeroShift), Y inward from the rear exterior extrusion face (the back members' outer face)
_LeftX = lambda d: LeftOuterX + d
_RearY = lambda d: Frame["OuterY"][1] - d
LidPivot = dict(X=_LeftX(9.0 * IN), Y=_RearY(31.8))                         # X 127.0, Y 446.99
LidStowed = dict(X=_LeftX(400.0), Y=_RearY(3.5 * IN), XMax=_LeftX(521.5))    # X 298.4, Y 389.89, max X 419.9
V("LidPivot", "X %.1f, Y %.2f" % (LidPivot["X"], LidPivot["Y"]), "MEAS",
  "owner, 2026-12-04: the lid's vertical pivot axis at X 127.0 (9 in from the left outer face) and 31.8 in from the "
  "rear exterior face", basis=("ZToLeftOuter", "XZeroShift", "InnerDepth"))
V("LidStowed", "centre X %.1f, Y %.2f; max X %.1f" % (LidStowed["X"], LidStowed["Y"], LidStowed["XMax"]), "MEAS",
  "owner, 2026-12-04: the stowed lid's centre at X 298.4 and 88.9 in from the rear exterior face; its max X 419.9, which "
  "agrees with the centre + LidD / 2 = 419.05", basis=("ZToLeftOuter", "XZeroShift", "InnerDepth"))
LidPivot["Arm"] = math.hypot(LidStowed["X"] - LidPivot["X"], LidStowed["Y"] - LidPivot["Y"])     # 180.7
V("LidArm", LidPivot["Arm"], "DERIV", "pivot to the stowed lid's centre: hypot(171.4, 57.1) = 180.7",
  basis=("LidPivot", "LidStowed"))
# angles of the arm in plan, from the -Y direction (pivot toward the front), positive toward +X
_Ang = lambda x, y: math.degrees(math.atan2(x - LidPivot["X"], LidPivot["Y"] - y))
LidCureDeg = _Ang(Head["ChuckX"], Head["ChuckFrameY"])              # -5.2: the arm pointing at the head interface's chuck
LidStowDeg = _Ang(LidStowed["X"], LidStowed["Y"])                   # 71.6
LidStopDeg = math.degrees(math.acos((LidPivot["Y"] - (Frame["OuterY"][1] + LidBehindRear - LidD / 2.0)) / LidPivot["Arm"]))
LidSwingDeg = V("LidSwingDeg", LidStowDeg - LidCureDeg, "DERIV",
                "the swing from cure (the arm pointing at the head interface's chuck, X 111, Y 270.7) to the stowed "
                "centre: about 76.8 deg; 75.6 with the chuck under the measured syringe X 114.3; the owner says 'just "
                "about 90'. The open bump stop is at %.1f deg, where the lid reaches LidBehindRear" % LidStopDeg,
                basis=("LidPivot", "LidStowed", "Head.ChuckX", "Head.ChuckY"))
ChuckTopOwner = V("ChuckTopOwner", 9.25 * IN, "MEAS", "owner, 2026-12-04: the chuck top about h 235 (9 1/4 in); used "
                  "here only for the lid's bottom (the head interface's ChuckTop, 140, changes in #349)")
LidAboveChuck = V("LidAboveChuck", 60.3, "MEAS", "owner, 2026-12-04: the lid's bottom 60.3 above the chuck top")
LidBottomH = V("LidBottomH", ChuckTopOwner + LidAboveChuck, "DERIV", "ChuckTopOwner 234.95 + LidAboveChuck 60.3 = "
               "295.25: the lid's bottom (it replaces BasinRimH + a running clearance)",
               basis=("ChuckTopOwner", "LidAboveChuck"))
LidSlabH = (LidBottomH, LidBottomH + LidModel["Thick"])                       # h 295.3 .. 338.1
V("LidSlabH", "h %.1f..%.1f" % LidSlabH, "DERIV", "LidBottomH, plus LidModel Thick (LidStackT)",
  basis=("LidBottomH", "LidModel"))
LidAsBuiltParkSide = V("LidAsBuiltParkSide", "+X" if LidStowed["X"] > LidPivot["X"] else "-X", "MEAS",
                       "owner, 2026-12-04 (via the storage lead): the lid as built parks toward +X, the storage side; it "
                       "follows the measured stowed centre against the pivot")
LidLibraryIssue = "#365"    # the as-built lid's swing against the library (enclosure lead, 2026-12-04)
# The design lid, C2 (owner decision, 2026-12-04, #365): the as-built lid above (pivot X 127, parking toward +X over the
# library) is what the machine has until the C2 hinge bracket is built (on the rear mid-height member, designed under
# #302). C2 moves the vertical pivot to X 64.5, 38.3 in from the rear exterior face, keeps the lid and its 180.7 arm,
# and swings it 65 to 67.5 deg toward -X from over the chuck to park at the rear left (65 here, the spin coater lead's
# provisional park stop for #302). It
# needs a stop at both ends, rigid at the chuck end (#236), so the design sweep runs from cure to park with no
# over-swing. Its lid band is the as-built one, h 295.25..338.11.
LidC2 = dict(X=64.5 + XZeroShift, Y=_RearY(38.3), Arm=LidPivot["Arm"], SwingDeg=65.0)
LidC2["CureDeg"] = math.degrees(math.atan2(Head["ChuckX"] - LidC2["X"], LidC2["Y"] - Head["ChuckFrameY"]))
LidC2["ParkDeg"] = LidC2["CureDeg"] - LidC2["SwingDeg"]
LidC2["Park"] = (LidC2["X"] + LidC2["Arm"] * math.sin(math.radians(LidC2["ParkDeg"])),
                 LidC2["Y"] - LidC2["Arm"] * math.cos(math.radians(LidC2["ParkDeg"])))
V("LidC2", "pivot X %.1f, Y %.2f; arm %.1f; swing %.1f deg toward -X, cure %.1f deg, park %.1f deg, parked centre X "
  "%.1f, Y %.1f" % (LidC2["X"], LidC2["Y"], LidC2["Arm"], LidC2["SwingDeg"], LidC2["CureDeg"], LidC2["ParkDeg"],
                    LidC2["Park"][0], LidC2["Park"][1]), "INTERFACE",
  "owner decision C2, 2026-12-04, #365: pivot X 64.5, 38.3 in from the rear exterior face (Y 440.49 here, from the rear "
  "face as this interface defines it, InnerDepth + 2 members; the spin coater lead uses 439.7, 0.8 nearer the front); "
  "the measured arm; 65 to 67.5 deg toward -X from over the chuck (the head interface's chuck here); stops at both ends, "
  "so no over-swing. The park swing is 65 deg: spin coater lead, #302, provisional, 2026-12-04 (it keeps at least 10 to "
  "the back-left post and the left skin with either chuck position, for about 4 points of stamping area; the bracket "
  "design re-checks it against the owner's scan)", basis=("LidStowed", "Head.ChuckX", "Head.ChuckY", "InnerDepth"))
LeftSideBandClear = V("LeftSideBandClear", (295.0, 338.0), "INTERFACE", "owner 2026-12-04, #365: no left side member "
                      "recalled; any found is moved out of the lid band (h 295..338), where the C2 lid parks through the "
                      "frame's left face")
LidParkSide = V("LidParkSide", "+X" if LidC2["ParkDeg"] > LidC2["CureDeg"] else "-X", "INTERFACE",
                "the design lid's park side, derived from C2's park angle against its cure angle (owner decision C2, "
                "2026-12-04, #365); the lid as built parks toward +X (LidAsBuiltParkSide)", basis=("LidC2",))
# The spin coater module (owner, 2026-12-04): it lifts out whole for service, straight up, then out through a hand zone
# or F-SYR. Its lift height is owed.
SpinModule = V("SpinModule", dict(D=8.0 * IN, H=(6.0 + 15.0 / 16.0) * IN), "MEAS",
               "owner, 2026-12-04: the spin coater module is 8 in across and 6 15/16 in tall from its base up to the "
               "basin (the newest basin is 11-01_Catch_basin_242mm_v01)")
# Open item (spin coater lead): argon is 1.38 times as dense as air and pools low if the fan stops. The fan-fail
# signal (filt low, #333) closes the argon valve or at least annunciates: software only, category 2 at most. The firmware
# drops the valve relay on boot and on kill() (M112) always, and on a motor-power loss only when the contactor's aux
# contact is wired to pin 43 (gotcha 16, #131). Not designed in this interface.
ArgonFanFail = "filt low (#333) closes the argon valve or annunciates; software, category 2 at most; not designed here"
# Storage keep-ins left out of the checks here, with why
StaleStorageKeepIns = V("StaleStorageKeepIns", dict(
    CameraKeepIn="stale storage placeholder, to be removed (#240: the camera is on the head). Owner direction of "
                 "2026-11-28, relayed by the sensors lead on 2026-11-29: 'The camera goes on the gantry head, not over "
                 "the prep towers. The head lead mounts it.' It stays a host-side USB device; its cable runs in the X "
                 "and Y chains to UB (#277), and the head lead's mounting rule keeps camera, bracket and cable exit "
                 "inside the head envelope"), "INTERFACE", "enclosure lead, 2026-12-02")
DoorCable = ("the 110 VAC door cable leaves through the M20 gland in P-MAINS and its collar, then runs outside the skin "
             "from the rear around to the operator panel (S1, H1) at the front, clear of the FFU intake and the P-PSU "
             "exhaust; its length and sheets are the control box lead's change")
TentFilm = V("TentFilm", "clear anti-static PVC, about 0.3 mm (part not chosen)", "ASSUMED",
             "its UV transmission is owed before buying (issue #332)")
MaxExtractionNote = "MaxExtraction: HEPA flow less the PSU fan's draw less what 0.2 m/s through the openings needs"


def Summary():
    """Plain-text table of every recorded input, for the report and the doc."""
    rows = []
    for name, value, tag, src in Inputs:
        if isinstance(value, float):
            value = "%.3f" % value
        eff = TagOf(name)
        shown = tag if eff == tag else "%s>%s" % (tag, eff)
        rows.append("  %-26s %-28s %-11s %s" % (name, str(value)[:28], shown, src))
    return "\n".join(rows)


if __name__ == "__main__":
    print("Enclosure interface %s, box numbers from %s" % (Version, BoxSource))
    print(Summary())
