# Master machine assembly (issue 352): every subsystem of the RMR in one model, with a clash report.
#
# This generator writes no number of its own. It reads every placement from the interfaces and generators that own
# them, places the generated STEP files, draws a tagged placeholder where a part has no CAD, and checks every pair of
# subsystems for overlap, the head's swept volume against everything else, and every part against the enclosure.
#
# Frame: the interfaces' shared frame (tools/enclosure_interface.py, tools/stowage_interface.py):
#   X = machine X (mm; X_MIN at the operator's left, + to the right),
#   Y = mm from the front lower member's inner face toward the back (the storage interface's strip y),
#   h = mm above the table, the plane of the gantry's lower members' undersides.
# Machine Y runs the other way (Y_MIN at the rear, measured 2026-12-03, YZeroAtBack): machine Y = ReachBack - Y.
# The assembly keeps the shared frame instead of machine Y, because a frame with +Y toward the operator, X to the right
# and h up is left-handed: every STEP part would have to be mirrored.
# No feet (owner, 2026-12-03, #350): the gantry and the control box stand on the bench, so the bench top is h 0. Until
# #350 lands, tools/draw_wiring.py still has feet: the box model's feet reach below h 0, and the checks report lists
# that.
#
# Sources, read and never retyped (the checks report names the commit of each):
#   tools/enclosure_interface.py (E) and tools/build_enclosure_interface.py (its builders: skin, collars, tent, frame
#     members, head sweep, head obstacles, storage keep-ins, lid swing, box lift-out),
#   tools/stowage_interface.py (Sto), tools/build_head_interface.py (envelopes, obstacles, tiers, its tagged inputs) and
#     through it tools/build_mask_stowage.py (the prep tower stands),
#   tools/build_lid_diffuser.py (the plate's gap to the substrate, compared with the measured lid),
#   the generated STEP files named in InputFiles below. The operator panel's STEP is read, but no source places it.
# Gripper-B is drawn only as the envelope the head interface publishes (its tiers); never from the designer's CAD.
#
# Provenance: every solid carries the tag of its shape (Geo) and the weakest tag of the values that place it (its
# dependency list, Deps), in the enclosure interface's tags: MEAS, CAD, INTERFACE, DERIV, PROVISIONAL, PHOTO, ASSUMED.
# A clash between two solids rests on the values that place one and not the other (the symmetric difference of their
# Deps): a value both move with does not change whether they meet. It reads FAIL when none of those is PROVISIONAL,
# PHOTO or ASSUMED, and OWED otherwise, naming them. A missing input file is a FAIL. The script exits non-zero only on a
# FAIL.
#
# Run (headless: model, STEP and checks, no colors or views):
#   "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_machine_assembly.py
# In the FreeCAD GUI (colors, transparency and the PNG views), with a macro that runs this file:
#   "C:\Program Files\FreeCAD 1.1\bin\freecad.exe" <macro>.FCMacro
#
# Outputs: CAD/18_machine_assembly/18-00_Machine_assembly_v01.FCStd, _assembly.step, _checks.txt and, in the GUI,
# _view_iso.png, _view_front.png, _view_top.png, _view_right.png and _view_iso_provenance.png.

import math
import os
import subprocess
import sys

import FreeCAD
import Import
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
OutDir = os.path.join(Root, "CAD", "18_machine_assembly")
Stem = "18-00_Machine_assembly_v01"
DocName = "MachineAssembly"
Version = "v20261203-A"
if Here not in sys.path:
    sys.path.insert(0, Here)

# Every generated file this assembly reads, by its path on main (relative to the repo root). Each entry lists the
# paths tried in order. The control box and operator panel are in CAD/13_control_box/ since #335.
InputFiles = dict(
    TipCap=["CAD/10_dispense/10-10_Tip_cap_v03_assembly.step"],
    Basin=["CAD/11_spin_coater/11-01_Catch_basin_242mm_v01_1pcs_N0.6_PET-CF.STEP"],
    Diffuser=["CAD/11_spin_coater/11-10_Lid_diffuser_v02_assembly.step"],
    Elevator=["CAD/15_storage_towers/15-10_Belt_elevator_v04_assembly.step"],
    ControlBox=["CAD/13_control_box/13-00_Control_box_blocks_v01.step"],
    OperatorPanel=["CAD/13_control_box/13-10_Operator_panel_v01.step"],
)

import enclosure_interface as E  # noqa: E402
import stowage_interface as Sto  # noqa: E402


def LoadGenerator(name):
    """Run a tools/ generator up to its final Main() call and return its namespace (as the head and enclosure
    interfaces do)."""
    path = os.path.join(Here, name)
    src = open(path, encoding="utf-8").read()
    ns = {"__file__": path}
    exec(compile(src[:src.rindex("\nMain()")], name, "exec"), ns)
    return ns


# Paul Tol bright, one color per subsystem; the enclosure is drawn transparent
Subsystems = [
    ("Frame", "gantry frame", "#BBBBBB", 0),
    ("Head", "gantry head (Gripper-B envelope, Z carriage placeholder)", "#4477AA", 0),
    ("Syringe", "syringe tower and tip cap", "#66CCEE", 0),
    ("Storage", "storage towers and prep towers", "#228833", 0),
    ("SpinCoater", "spin coater: chuck, basin, lid, diffuser", "#CCBB44", 0),
    ("ControlBox", "control box and operator panel", "#AA3377", 0),
    ("Enclosure", "enclosure skin, collars, tent", "#EE6677", 88),
]
SubColor = {k: c for k, _, c, _ in Subsystems}
SubTransp = {k: t for k, _, _, t in Subsystems}
# Provenance colors (Paul Tol bright), strongest first, for the alternate view
ProvColor = dict(MEAS="#228833", CAD="#4477AA", INTERFACE="#66CCEE", DERIV="#66CCEE", PROVISIONAL="#AA3377",
                 PHOTO="#CCBB44", ASSUMED="#EE6677")
VolTransp = 85            # keep-in and swept volumes, FCStd only
VolTol = 1.0              # mm^3: a smaller common volume is a touch (STEP round trips leave slivers)
GapNear = 25.0            # mm: pairs closer than this are measured for the gap list
GapList = 5.0             # mm: every solid pair closer than this is listed

Firm = ("MEAS", "CAD", "INTERFACE", "DERIV")
# Values this assembly rests on that tools/enclosure_interface.py does not record: the head interface's other inputs
# ("Head.<name>", filled in Main from its own tagged Inputs) and the few placements no source states
Extra = {
    "Lid.PlateAtLidBottom": ("ASSUMED", "the 11-10 diffuser's plate (the LED plate) taken as the lid's lowest face, "
                                        "at LidBottomH: nothing of the lid is known to hang below the LED plate"),
}
_HeadTagMap = {"MEAS": "MEAS", "CAD": "CAD", "PHOTO": "PHOTO", "UNMEAS": "ASSUMED", "DERIV": "DERIV"}


def TagOf(dep):
    if dep in Extra:
        return Extra[dep][0]
    return E.TagOf(dep)


def Weakest(tags):
    return max(tags, key=lambda t: E.Strength.index(t)) if tags else "CAD"


# What places each kind of part (see the header: a clash rests on the values that place one part and not the other)
ChuckD = ["Head.ChuckX", "Head.ChuckY", "Head.ChuckTop", "Head.YZeroAtBack"]
# the frame: placed in machine X by the 2026-12-03 tape readings (the enclosure generator's FramePlace, checked in Main),
# 2020 members, its depth InnerDepth
FrameD = ["ZToLeftOuter", "ZToRightOuter", "XZeroShift", "Member", "InnerDepth"]
BoxD = ["StripLeftX", "BoxY0", "BoxFootH"]
StorageD = ["StripLeftX"]
HeadPoseD = ["StripLeftX", "Head.HeadTopAtZ0"]     # the drawn pose is over T1, a strip position
SweptD = ["Head.HeadTopAtZ0"]                      # the sweep is in machine X: X 0..XMax, the reach band, the Z travel
SyringeD = ChuckD + ["Head.TipAboveChuckB0", "Head.USign"]
ObstacleD = dict(syringe=["Head.BlockTopAboveTip", "Head.ShelfU", "Head.ShelfV", "Head.CapBelowTip", "Head.CapReach"],
                 bpost=["Head.PostU", "Head.PostV", "Head.PostZ"],
                 bcolumn=["Head.ColumnU", "Head.ColumnV", "Head.ColumnZ"],
                 bchain=["Head.BChainU", "Head.BChainTopAboveTip", "Head.BChainR"])
EnclosureD = FrameD + ["GasketT", "RearSpacer", "SideOut", "GantryFootH", "TentTopH"]


class Item:
    """One solid of the assembly. Kind: part (CAD), placeholder (drawn here from interface numbers), enclosure, or
    volume (a keep-in or swept volume: FCStd only, never in a clash check)."""

    def __init__(self, name, sub, shape, kind, geo, deps, note=""):
        self.Name, self.Sub, self.Shape, self.Kind = name, sub, shape, kind
        self.Geo, self.Deps, self.Note = geo, list(dict.fromkeys(deps)), note
        self.PlaceTag = Weakest([TagOf(d) for d in self.Deps])     # where it stands
        self.Tag = Weakest([geo, self.PlaceTag])                    # the weaker of its shape and its place
        self.Step = kind != "volume"
        self.Show = kind != "volume"
        self.Bb = shape.BoundBox

    @property
    def Physical(self):
        return self.Kind in ("part", "placeholder", "enclosure")


Items = []
Unplaced = []             # (name, sub, shape, note): no source gives a machine position
Missing = []              # (key, paths tried): an input file not found


def Add(name, sub, shape, kind, geo, deps, note=""):
    it = Item(name, sub, shape, kind, geo, deps, note)
    Items.append(it)
    return it


def Relative(a, b):
    """The values that place one of two parts and not the other: what a clash between them rests on."""
    return [d for d in a if d not in b] + [d for d in b if d not in a]


def Box3(x0, x1, y0, y1, h0, h1):
    return Part.makeBox(x1 - x0, y1 - y0, h1 - h0, V(x0, y0, h0))


def ReadStep(path):
    """[(label, shape)] of every solid-bearing feature of a STEP file, in the file's own frame."""
    doc = FreeCAD.newDocument("StepRead")
    Import.insert(path, doc.Name)
    out = [(o.Label, o.Shape.copy()) for o in doc.Objects
           if o.TypeId == "Part::Feature" and not o.Shape.isNull() and o.Shape.Solids]
    FreeCAD.closeDocument(doc.Name)
    return out


def Moved(shape, dx=0.0, dy=0.0, dz=0.0, rotDeg=0.0):
    """shape turned by rotDeg about z, then moved by (dx, dy, dz)."""
    s = shape.copy()
    s.transformShape(FreeCAD.Placement(V(dx, dy, dz), FreeCAD.Rotation(V(0, 0, 1), rotDeg)).toMatrix())
    return s


def Input(key):
    """(absolute path, repo path) of an input file and its solids, or (None, None, []) with the file recorded as
    missing (a FAIL in the report)."""
    for r in InputFiles[key]:
        p = os.path.join(Root, *r.split("/"))
        if os.path.exists(p):
            solids = ReadStep(p)
            if not solids:
                Missing.append((key, "%s holds no solid" % r))
            return p, r, solids
    Missing.append((key, "none of " + ", ".join(InputFiles[key])))
    return None, None, []


def ReadVersion(name):
    """The module-level Version string of a tools/ generator, read without running it."""
    import ast
    for node in ast.parse(open(os.path.join(Here, name), encoding="utf-8").read()).body:
        if (isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "Version" for t in node.targets)
                and isinstance(node.value, ast.Constant)):
            return node.value.value
    return "none"


def Git(*args):
    try:
        return subprocess.run(["git"] + list(args), cwd=Root, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as e:
        return "git failed: %s" % e


class Report:
    """The enclosure interface's report rules: a failed check is OWED when a value it rests on is ASSUMED, PHOTO or
    PROVISIONAL, FAIL otherwise. DIFF: two sources disagree. RULE: a clash an operating rule avoids, not a
    measurement."""

    def __init__(self):
        self.Lines, self.Bad, self.Owed, self.Diffs, self.Rules, self.OwedList = [], 0, 0, 0, 0, []

    def __call__(self, text=""):
        self.Lines.append(text)

    def Check(self, ok, text, deps=()):
        if ok:
            self.Lines.append("  PASS  " + text)
            return True
        soft = ["%s (%s)" % (d, TagOf(d)) for d in dict.fromkeys(deps) if TagOf(d) not in Firm]
        if soft:
            self.Owed += 1
            self.OwedList.append((text, soft))
            self.Lines.append("  OWED  " + text)
            self.Lines.append("        rests on " + ", ".join(soft))
        else:
            self.Bad += 1
            self.Lines.append("  FAIL  " + text)
        return False

    def Info(self, text):
        self.Lines.append("  info  " + text)

    def Diff(self, text):
        self.Diffs += 1
        self.Lines.append("  DIFF  " + text)

    def Rule(self, text):
        self.Rules += 1
        self.Lines.append("  RULE  " + text)


def Fmt(b):
    return "X %.1f..%.1f, Y %.1f..%.1f, h %.1f..%.1f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)


def Common(a, b):
    """Shared volume (mm^3) and the shared shape, or (0, None)."""
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0, None
    try:
        c = a.common(b)
        return (c.Volume, c) if c.Volume > VolTol else (0.0, None)
    except Exception:
        return 0.0, None


# ------------------------------------------------------------------------------------------ the subsystems
def BuildFrame(Enc):
    """The gantry's members, from the enclosure interface (front and back heights MEAS, the side members and the
    frame's X ASSUMED), and the tall parts' keep-in (rails, X beam, carriages, chains: not modelled)."""
    for n, s in Enc["FrameMembers"]():
        band = "MemberBands.left/right" if n.startswith(("left", "right")) else "MemberBands.front/back"
        Add("Frame_" + n, "Frame", s, "placeholder", "MEAS", FrameD + [band], "2020 member, tools/enclosure_interface.py")
    gt = Box3(E.Frame["InnerX"][0], E.Frame["InnerX"][1], 0.0, E.Frame["InnerY"][1], E.TopMemberTop, E.GantryTallTop)
    Add("Keep_Gantry_TallParts", "Frame", gt, "volume", "ASSUMED", FrameD + ["GantryTallTop"],
        "rails, X beam, carriages and chains stay in here (not modelled)")


def HeadPose(Hd):
    """Gripper-B's drawn pose: over prep tower T1 with its ring face (raised) at the storage transit plane, the head
    interface's reference plane for storage moves. Returns (X, Y, head top h, pad bottom h)."""
    G = Hd["G"]
    x, y = E.StripLeftX + Sto.Axes["T1"][0], Sto.Axes["T1"][1]
    pad = Sto.PadForRing(G["TransitPlane"], "Raised")
    return x, y, pad + Sto.HeadDatum["HeadTopAbovePad"], pad


def BuildHead(Hd):
    G = Hd["G"]
    x, y, top, pad = HeadPose(Hd)
    tiers = Hd["EnvBState"](True)
    body = [t for t in tiers if t[0] != "mast"]
    mast = [t for t in tiers if t[0] == "mast"]
    Add("Head_GripperB_envelope", "Head", Hd["EnvSolid"](body, x, y, top), "placeholder", "CAD", HeadPoseD,
        "Gripper-B checked envelope, ring raised, from the head interface's tiers (the designer's radii, published "
        "with his OK); pad bottom h %.2f, machine Z %.2f" % (pad, Sto.MachineZ(pad)))
    Add("Head_Z_carriage_mast_placeholder", "Head", Hd["EnvSolid"](mast, x, y, top), "placeholder", "ASSUMED",
        HeadPoseD + ["Head.MastTop"], "whatever moves with Z above the head top: the mast tier r %.0f (UNMEAS)"
        % mast[0][1])
    Add("Head_GripperA_envelope_alternative", "Head", Hd["EnvSolid"](Hd["EnvA"](G["ChuckTop"]), x, y, top), "volume",
        "ASSUMED", HeadPoseD + ["Head.AR", "Head.ChuckTop"],
        "the head on the machine today, at the same head top; hidden, not checked (one head at a time)")
    for n, (s, _) in Hd["HeadSweptByEnc"].items():
        Add("Keep_Head_swept_%s" % n, "Head", s, "volume", "CAD", SweptD,
            "Gripper-B tier %s swept over X 0..XMax, the reach band and the whole Z travel (union of ring states)" % n)


def BuildSyringe(Enc, Hd, obs):
    """The syringe tower at B0 from the head interface's obstacles (placeholders: photo estimates), and the tip cap
    assembly STEP placed on the tip end."""
    G = Hd["G"]
    for name in ("syringe", "bpost", "bcolumn", "bchain"):
        s, b, src = obs[name]
        Add("Syringe_%s_placeholder" % name, "Syringe", s, "placeholder", "PHOTO", SyringeD + ObstacleD[name],
            "head interface obstacle '%s' at B0 (%s)" % (name, src))
    path, rel, solids = Input("TipCap")
    if not solids:
        return None
    # cap frame: x toward the B post (= +u), y toward the shelf rail, z up, origin at the tip end. Machine Y =
    # ChuckY + USign * u, and Y here = ReachBack - machine Y, so +u is -Y here when USign is +1: the cap turns by
    # -90 deg about z (its y then runs along +X; the rail's side of the barrel is not measured, so a proper rotation
    # is taken rather than a mirror).
    rot = -90.0 if (G["USign"] > 0) == bool(G["YZeroAtBack"]) else 90.0
    tip0 = G["ChuckTop"] + G["TipAboveChuckB0"]
    for label, s in solids:
        m = Moved(s, G["ChuckX"], E.Head["ChuckFrameY"], tip0, rot)
        # the cap generator's "Machine" group: the syringe is measured (owner, calipers, 2026-11-24), the shelf rail
        # is a photo-estimate display stub (tools/build_tip_cap.py AssemblyParts)
        geo = {"Syringe_150mL": "MEAS", "ShelfRail_2020": "PHOTO"}.get(label, "CAD")
        Add("Syringe_cap_" + label, "Syringe", m, "part", geo, SyringeD, rel)
    return rel, rot, tip0


def BuildStorage(Hd, d):
    """The belt elevator assembly (both towers) and the prep tower stands, all in the strip frame: X = x + StripLeftX."""
    path, rel, solids = Input("Elevator")
    out = dict(Elevator=rel)
    for label, s in solids:
        Add("Storage_" + label, "Storage", Moved(s, E.StripLeftX), "part", "CAD", StorageD, rel)
    stands = [it for it in Hd["Sto"]["Fixtures"](d) if it.Group in ("StandT1", "StandT2")]
    for it in stands:
        Add("Storage_PrepTower_" + it.Name, "Storage", Moved(it.Shape, E.StripLeftX), "part", "CAD", StorageD,
            "tools/build_mask_stowage.py Fixtures() stand %s on the box top" % it.Group)
    out["Stands"] = stands
    for key, z in Sto.PayloadZones.items():
        x, y = Sto.Axes[key]
        r = Sto.Item["MaskMaxR"] if z["Kind"] == "mask" else Sto.Item["PlateR"]
        Add("Keep_Storage_payload_" + key, "Storage", Part.makeCylinder(r, z["Z"][1] - z["Z"][0],
                                                                         V(x + E.StripLeftX, y, z["Z"][0])),
            "volume", "CAD", StorageD, "payload zone %s over every state" % key)
    for n, (s, _) in Hd["StoKeep"].items():
        Add("Keep_" + n, "Storage", s, "volume", "CAD", StorageD, "storage interface keep-in (bounding box)")
    return out


def BuildSpinCoater(Enc, Hd):
    """The chuck's top plane at the head interface's ChuckTop (placeholder), the measured spin coater module (a drum of
    SpinModule D and H on the bench, placeholder), the 11-01 catch basin standing on the module (the enclosure
    interface's BasinRimH stacking), the closed lid over the chuck (LidD, LidSlabH: the plates alone), the 11-10 diffuser
    with its plate as the lid's bottom face, and the lid's C2 swing with the bowl (the enclosure generator's LidSwing)."""
    G = Hd["G"]
    cx, cy = G["ChuckX"], E.Head["ChuckFrameY"]
    top = G["ChuckTop"]
    xyD = ["Head.ChuckX", "Head.ChuckY", "Head.YZeroAtBack"]
    Add("Spin_chuck_top_plane_placeholder", "SpinCoater", Part.makeCylinder(G["ChuckR"], 2.0, V(cx, cy, top - 2.0)),
        "placeholder", "ASSUMED", ChuckD + ["Head.ChuckR"], "only the chuck's top plane is placed (r ChuckR at h "
        "ChuckTop of the head interface, 2 mm drawn)")
    sm = E.SpinModule
    modH = sm["H"]
    Add("Spin_module_placeholder", "SpinCoater", Part.makeCylinder(sm["D"] / 2.0, modH, V(cx, cy, 0.0)),
        "placeholder", "MEAS", xyD + ["SpinModule"], "the spin coater module (motor, ODrive, chuck) as a drum of the "
        "measured SpinModule D %.1f and H %.1f on the bench, centred on the chuck" % (sm["D"], modH))
    out = dict(ModuleTop=modH)
    path, rel, solids = Input("Basin")
    if solids:
        basinShape = Part.makeCompound([s for _, s in solids])
        bb0 = basinShape.optimalBoundingBox()    # the plain BoundBox of its spline faces is loose
        dz = modH - bb0.ZMin
        basin = Add("Spin_catch_basin_11-01", "SpinCoater", Moved(basinShape, cx, cy, dz), "part", "CAD",
                    xyD + ["SpinModule", "BasinRimH"], "%s; standing on the module (SpinModule H, MEAS), the stacking "
                    "the enclosure interface's BasinRimH takes (ASSUMED)" % rel)
        out.update(Basin=basin, BasinRel=rel, BasinDz=dz, BasinSolids=len(solids), Rim=bb0.ZMax + dz,
                   BasinR=max(bb0.XLength, bb0.YLength) / 2.0)
    h0, h1 = E.LidSlabH
    lidD = xyD + ["LidD", "LidModel", "LidBottomH"]
    Add("Spin_lid_closed_placeholder", "SpinCoater", Part.makeCylinder(E.LidD / 2.0, h1 - h0, V(cx, cy, h0)),
        "placeholder", "ASSUMED", lidD, "the closed lid over the chuck: LidD %.1f across, its plates from LidBottomH to "
        "LidBottomH + LidModel Thick (h %.1f..%.1f, the plates alone; parts above the top plate are owed)"
        % (E.LidD, h0, h1))
    path, rel, solids = Input("Diffuser")
    if solids:
        plate = h0      # the 11-10 frame's z 0 is the LED plate's underside, here the lid's bottom face
        for label, s in solids:
            Add("Spin_diffuser_" + label, "SpinCoater", Moved(s, cx, cy, plate), "part", "CAD",
                xyD + ["LidBottomH", "Lid.PlateAtLidBottom"], "%s; its plate underside at LidBottomH" % rel)
        out.update(Plate=plate, DiffRel=rel)
    swing, parts, info = Enc["LidSwing"](Hd)
    Add("Keep_Spin_lid_swing", "SpinCoater", swing, "volume", "ASSUMED",
        sorted(set(Enc["LidBowlDeps"]) | set(Enc["LidC2Deps"])),
        "bowl, UV arm and the design lid's C2 swing, %.1f..%.1f deg (tools/build_enclosure_interface.py LidSwing, "
        "#365)" % (info["Lo"], info["Hi"]))
    return out


def BuildControlBox(Enc):
    """The control box blocks STEP (box frame: X across from the box's left face, Y from its front face, z from the
    base plate's underside) moved by the box's place in the frame (E.Box: the strip's right edge in X, BoxY0 in Y, its
    base plate's underside at h BoxFootH on its feet, #350).
    Its own gantry member solids are left out (the frame comes from the enclosure interface) and compared instead.
    The operator panel has no position in any source: it is kept in the FCStd, unplaced."""
    out = dict(Members=[])
    path, rel, solids = Input("ControlBox")
    out["BoxRel"] = rel
    for label, s in solids:
        m = Moved(s, E.Box["X"][0], E.Box["Y"][0], E.Box["H"][0])
        if label.startswith("gantry member"):
            out["Members"].append((label, m))
            continue
        if label.startswith("rubber foot"):
            out.setdefault("Feet", []).append((label, m))
        Add("Box_" + label, "ControlBox", m, "part", "CAD", BoxD, rel)
    path, rel, solids = Input("OperatorPanel")
    out["PanelRel"] = rel
    for label, s in solids:
        Unplaced.append(("Panel_" + label, "ControlBox", s, "%s in its own frame (display front face centre at the "
                         "origin): no source gives its machine position" % rel))
    lift = Enc["BoxAndSlide"]()[1][0]
    Add("Keep_ControlBox_liftout", "ControlBox", lift, "volume", "ASSUMED", BoxD, "ADR-0015 lift-out sweep")
    return out


def BuildEnclosure(Enc):
    """The enclosure's physical parts from its own generator's builders: skin zones with their holes, collars, tent
    posts, ring, film, chase caps and baffles; the sensor envelopes as placeholders; chases and openings as volumes."""
    skin = Enc["SkinFaces"]()
    for n in list(skin):
        for p in E.PassThroughs:
            skin[n] = skin[n].cut(Enc["Hole"](p))
        skin[n] = skin[n].cut(Enc["InletCutter"]())
    for n, s in skin.items():
        Add("Enc_" + n, "Enclosure", s, "enclosure", "INTERFACE", EnclosureD)
    for n, s in Enc["Collars"]().items():
        Add("Enc_" + n, "Enclosure", s, "enclosure", "INTERFACE", EnclosureD + BoxD + ["ChaseClear"])
    for n, s in Enc["Tent"]().items():
        Add("Enc_" + n, "Enclosure", s, "enclosure", "INTERFACE", EnclosureD)
    for sp in E.SensingPorts:
        Add("Enc_Sensor_" + sp["Name"], "Enclosure", Box3(*sp["Box"]), "placeholder", "PROVISIONAL",
            EnclosureD + ["SensorBox"], "sensor envelope, #333")
    for n, s in list(Enc["Chases"]().items()) + list(Enc["Openings"]().items()):
        Add("Keep_Enc_" + n, "Enclosure", s, "volume", "INTERFACE", EnclosureD, "chase, opening or outside zone")


# ------------------------------------------------------------------------------------------ checks
def Sources(rep, rels):
    rep("Sources")
    rep("  repo HEAD %s" % Git("log", "-1", "--format=%h %cs %s"))
    dirty = Git("status", "--porcelain", "--", "tools", "CAD", "claude.md", "docs", ":(exclude)tools/__pycache__",
                ":(exclude)CAD/18_machine_assembly")      # this run's own outputs
    rep("  working tree: %s" % ("clean" if not dirty else "uncommitted changes, so a file's last commit below may not "
                                                           "be what was read: " + "; ".join(dirty.splitlines())))
    for r in rels:
        if r:
            rep("  %-70s last commit %s" % (r, Git("log", "-1", "--format=%h %cs", "--", r) or "none (untracked)"))
    rep("  interface versions: enclosure %s, storage %s, belt elevator generator %s" % (
        E.Version, Sto.Version, ReadVersion("build_belt_elevator.py")))
    rep("  pending upstream, picked up on a rerun with no edit here: #349 "
        "(head readings: syringe tower X and top), #281 (storage revision D, cartridge bore; its BoxTop, SlideBand and "
        "tower seat with the box's feet)")
    for key, what in Missing:
        rep.Check(False, "input %s missing: %s" % (key, what))


def CrossSource(rep, Hd, obs, sto, spin, box, cap, Lid):
    rep("")
    rep("Where two sources disagree (DIFF lines: reported, nothing picked silently)")
    G = Hd["G"]
    rep.Check(abs(E.GantryFootH) < 1e-9, "the gantry stands on the bench: GantryFootH %.2f, so the bench is h 0 "
              "(owner, 2026-12-03 and 2026-12-07, #350)" % E.GantryFootH)
    feet = box.get("Feet", [])
    low = [f.BoundBox.ZMin for _, f in feet]
    rep.Check(bool(feet) and abs(E.BoxFootH - E.Dw.FootH) < 1e-9 and all(abs(z - (0.0 - E.GantryFootH)) < 1e-3 for z in low),
              "the control box stands on its feet: BoxFootH %.3f (tools/draw_wiring.py FootH %.3f), and the box model's "
              "%d rubber feet, moved up by it, reach the bench (h %s)"
              % (E.BoxFootH, E.Dw.FootH, len(feet), ", ".join(sorted(set("%.3f" % z for z in low))) or "none"))
    rep.Check(abs(G["StripX0"] - E.StripLeftX) < 1e-9, "the head interface's StripX0 (%.1f) equals the storage "
              "interface's StripLeftMachineX (%.1f): one machine X for the head and the storage" % (G["StripX0"],
                                                                                                     E.StripLeftX))
    # the control box in the head interface (build_mask_stowage.py, centred front to back) against the box here
    hb = [o for o in Hd["Obstacles"](Hd["Layout"], G["ChuckTop"]) if o.Name == "box"][0]
    hy = sorted((E.MachineYToFrameY(hb.Y[0]), E.MachineYToFrameY(hb.Y[1])))
    ey = (E.Box["Y"][0] - E.PanelT - E.HeadM5H, E.Box["BackFace"] + E.HeadM5H)
    if abs(hy[0] - ey[0]) > 0.01 or abs(hy[1] - ey[1]) > 0.01:
        rep.Diff("control box front to back: the head interface's box obstacle (tools/build_mask_stowage.py, centred "
                 "in the strip) spans Y %.2f..%.2f; the enclosure interface's box (BoxY0 %.3f, tools/draw_wiring.py "
                 "BoxFrontGap; the storage interface still has %.3f) with panels and screw heads spans Y %.2f..%.2f"
                 % (hy[0], hy[1], E.Box["Y"][0], Sto.Frame["BoxY0"], ey[0], ey[1]))
    # the box model's own gantry members against the frame here, and its back panel against the enclosure interface's
    fm = {n: s.BoundBox for n, s in Hd["EncFrame"]}
    backs = []
    for label, s in box["Members"]:
        b = s.BoundBox
        named = [f for f in ("front", "back", "right") if f in label]
        face = named[0] if named else ("front" if b.YMax < E.Box["Y"][0] else "back")
        same = [f for n, f in fm.items() if n.startswith(face) and abs(f.ZMin - b.ZMin) < 0.5 and abs(f.ZMax - b.ZMax) < 0.5]
        if not same:
            rep.Diff("%s (box model, h %.1f..%.1f) has no member at that height in the enclosure interface's frame"
                     % (label, b.ZMin, b.ZMax))
            continue
        f = same[0]
        if face == "right":
            if abs(f.XMin - b.XMin) > 0.01:
                rep.Diff("%s: the box model puts its inner face at X %.2f, MountPlay or the screw heads off the box's "
                         "right panel (#350); the enclosure interface's frame at X %.2f (the measured RightInnerX). The "
                         "box's X rests on StripLeftX (ASSUMED, storage revision D, #281)" % (label, b.XMin, f.XMin))
            continue
        if abs(f.YMin - b.YMin) > 0.01 or abs(f.YMax - b.YMax) > 0.01:
            backs.append(label)
            gapBox, gapEnc = b.YMin, f.YMin
    if backs:
        rep.Diff("gantry back members (%s): the box model puts their inner face at Y %.2f, against its own back panel; "
                 "the enclosure interface at Y %.2f (InnerDepth, PROVISIONAL, the owner's 18 1/16 in), %.2f closer, "
                 "so the box overlaps them (ADR-0015's open measurement). The enclosure interface also puts the box's "
                 "back face at Y %.2f (a PanelT %.3f back panel), %.2f behind the box model's"
                 % (", ".join(backs), gapBox, gapEnc, gapBox - gapEnc, E.Box["BackFace"], E.PanelT,
                    E.Box["BackFace"] - gapBox))
    # prep tower stands against the storage interface's tower axes
    for key in ("T1", "T2"):
        seat = [it for it in sto["Stands"] if it.Group == "Stand" + key and it.Name.endswith("Seat")]
        if seat:
            sx, sy = seat[0].Geo[0], seat[0].Geo[1]
            ax, ay = Sto.Axes[key]
            rep.Check(abs(sx - ax) < 0.01 and abs(sy - ay) < 0.01, "prep tower %s seat at strip (%.2f, %.2f) in "
                      "tools/build_mask_stowage.py, at (%.2f, %.2f) in the storage interface" % (key, sx, sy, ax, ay))
            rep.Check(abs(seat[0].Geo[5] - Sto.Faces["TowerSeat"]) < 0.01, "prep tower %s seat top h %.3f, storage "
                      "interface TowerSeat %.3f" % (key, seat[0].Geo[5], Sto.Faces["TowerSeat"]))
    # basin radius against the head interface's bowl obstacle
    if spin.get("Basin"):
        bs = spin["Basin"].Shape
        cx, cy = G["ChuckX"], E.Head["ChuckFrameY"]
        bb = bs.optimalBoundingBox()
        ring = Part.makeCylinder(500.0, bb.ZLength + 2, V(cx, cy, bb.ZMin - 1)).cut(
            Part.makeCylinder(G["RimR"] + G["Margin"], bb.ZLength + 4, V(cx, cy, bb.ZMin - 2)))
        v, c = Common(bs, ring)
        rep.Check(not v, "catch basin 11-01 within the radius of the head interface's bowl obstacle (wall r %.1f + "
                  "margin %.1f): basin r %.2f (its tight bounding box)%s" % (G["RimR"], G["Margin"], bb.XLength / 2,
                                                                          "; outside: %.0f mm3 at %s"
                                                                          % (v, Fmt(c.BoundBox)) if v else ""))
        hr = G["ChuckTop"] + G["RimAboveChuck"]
        if bb.ZMax > hr + 0.5:
            rep.Diff("catch basin 11-01 on the module reaches h %.1f..%.1f, above the head interface's rim at h %.1f "
                     "(ChuckTop + RimAboveChuck): its bowl obstacle does not cover the basin's upper %.1f"
                     % (bb.ZMin, bb.ZMax, hr, bb.ZMax - max(hr, bb.ZMin)))
        if spin.get("BasinSolids", 1) != 1:
            rep.Diff("catch basin STEP holds %d solids; the head interface probes one" % spin["BasinSolids"])
        rim = spin["Rim"]
        if abs(rim - E.BasinRimH) > 0.5:
            rep.Diff("catch basin rim: on the module (SpinModule H %.1f, MEAS) the 11-01 STEP's top is at h %.1f; the "
                     "enclosure interface's BasinRimH is %.1f (ASSUMED)" % (spin["ModuleTop"], rim, E.BasinRimH))
        if abs(2.0 * spin["BasinR"] - E.BasinD) > 0.5:
            rep.Diff("catch basin diameter: the 11-01 STEP is %.1f across (tight bounding box); the enclosure "
                     "interface's BasinD is %.1f (PROVISIONAL)" % (2.0 * spin["BasinR"], E.BasinD))
        hr = G["ChuckTop"] + G["RimAboveChuck"]
        if abs(G["ChuckTop"] - E.ChuckTopOwner) > 0.5 or abs(hr - rim) > 0.5:
            rep.Diff("chuck and rim height: the head interface has ChuckTop %.1f (ASSUMED) and its rim at %.1f "
                     "(+ RimAboveChuck, PHOTO); the owner read the chuck top at h %.1f (ChuckTopOwner, MEAS, the "
                     "lid's datum) and the basin on the module puts the rim at h %.1f. #349 moves the head interface"
                     % (G["ChuckTop"], hr, E.ChuckTopOwner, rim))
    if spin.get("Plate") is not None:
        P = Lid["P"]
        gen = P["GapToSubstrate"] + P["DiscT"]
        rep.Diff("lid diffuser 11-10: tools/build_lid_diffuser.py puts its LED plate %.1f over the substrate "
                 "(GapToSubstrate ASSUMED + DiscT); the measured lid's bottom is %.1f over the chuck top "
                 "(LidAboveChuck, MEAS)" % (gen, E.LidAboveChuck))
    # the tip cap against the head interface's syringe obstacle
    if cap:
        sb = obs["syringe"][1]
        outside = []
        for it in Items:
            if not it.Name.startswith("Syringe_cap_"):
                continue
            b = it.Bb
            if (b.XMin < sb[0] - 0.01 or b.XMax > sb[1] + 0.01 or b.YMin < sb[2] - 0.01 or b.YMax > sb[3] + 0.01 or
                    b.ZMin < sb[4] - 0.01 or b.ZMax > sb[5] + 0.01):
                outside.append("%s (%s, %s)" % (it.Name[12:], it.Geo, Fmt(b)))
        if outside:
            rep.Diff("tip cap 10-10 at B0 (turned %.0f deg, tip end h %.1f) reaches outside the head interface's "
                     "syringe obstacle (%s): %s" % (cap[1], cap[2], "X %.1f..%.1f, Y %.1f..%.1f, h %.1f..%.1f" % sb,
                                                    "; ".join(outside)))
        else:
            rep.Info("the tip cap 10-10 lies inside the head interface's syringe obstacle")
    # storage hardware under the storage ceiling
    st = [it for it in Items if it.Sub == "Storage" and it.Physical]
    if st:
        topIt = max(st, key=lambda it: it.Bb.ZMax)
        rep.Check(topIt.Bb.ZMax <= Sto.StorageCeiling + 1e-6, "storage parts stay under StorageCeiling %.1f (highest: "
                  "%s at h %.2f)" % (Sto.StorageCeiling, topIt.Name, topIt.Bb.ZMax))


def Allowed(a, b):
    """Overlaps that are by design, with the reason, or None."""
    if {a.Sub, b.Sub} == {"Enclosure", "ControlBox"} and any(n.startswith("Enc_Collar_") for n in (a.Name, b.Name)):
        return "the collars seat on the box's panels (tools/build_enclosure_interface.py)"
    return None


def PairChecks(rep):
    rep("")
    rep("Every pair of subsystems: overlaps of physical solids (common volume over %.1f mm3). Each rests on the values "
        "that place one solid and not the other" % VolTol)
    phys = [it for it in Items if it.Physical]
    near, gaps = {}, []
    hits = 0
    for i, a in enumerate(phys):
        for b in phys[i + 1:]:
            if a.Sub == b.Sub:
                continue
            ga = FreeCAD.BoundBox(a.Bb)
            ga.enlarge(GapNear)
            if not ga.intersect(b.Bb):
                continue
            key = tuple(sorted((a.Sub, b.Sub)))
            v, c = Common(a.Shape, b.Shape)
            if v:
                why = Allowed(a, b)
                if why:
                    rep.Info("%s meets %s (%.0f mm3), allowed: %s" % (a.Name, b.Name, v, why))
                    continue
                hits += 1
                rep.Check(False, "%s meets %s: %.0f mm3 at %s" % (a.Name, b.Name, v, Fmt(c.BoundBox)),
                          Relative(a.Deps, b.Deps))
                near[key] = (0.0, "%s / %s (overlap)" % (a.Name, b.Name))
                continue
            try:
                dist = a.Shape.distToShape(b.Shape)[0]
            except Exception:
                continue
            if dist < near.get(key, (1e9, ""))[0]:
                near[key] = (dist, "%s / %s" % (a.Name, b.Name))
            if dist < GapList:
                gaps.append((dist, a, b))
    rep.Info("%d overlapping solid pair(s) between subsystems, each checked above" % hits)
    rep("")
    rep("Least gap between each pair of subsystems (pairs farther than %.0f mm apart everywhere are not listed)" % GapNear)
    for key in sorted(near):
        dist, what = near[key]
        rep("  %-24s %8.2f  %s" % ("%s-%s" % key, dist, what))
    rep("")
    rep("Every solid pair of two subsystems closer than %.0f mm without overlapping (0.00 is a touch: a part seated on "
        "another, such as a tent post on a corner post), with the values that place one and not the other" % GapList)
    for dist, a, b in sorted(gaps, key=lambda g: g[0]):
        soft = [d for d in Relative(a.Deps, b.Deps) if TagOf(d) not in Firm]
        rep("  %6.2f  %s / %s  (%s)" % (dist, a.Name, b.Name, ", ".join(soft) or "firm values only"))


def Protected(Hd):
    """The volume the head interface's keep-out gate protects, in this frame: the union of its obstacle boxes at B0
    (machine Y turned into this frame), less the bowl's window above the chuck top, where the gate lets the head
    below the rim. Parts in here are the gate's, not this report's."""
    G = Hd["G"]
    shapes = []
    for o in Hd["Obstacles"](Hd["Layout"], G["ChuckTop"]):
        y = sorted((E.MachineYToFrameY(o.Y[0]), E.MachineYToFrameY(o.Y[1])))
        s = Box3(o.X[0], o.X[1], y[0], y[1], o.H[0], o.H[1])
        if o.Window:
            cx, cy, rIn = o.Window
            s = s.cut(Part.makeCylinder(rIn, o.H[1] - G["ChuckTop"] + 1, V(cx, E.MachineYToFrameY(cy), G["ChuckTop"])))
        shapes.append((o.Name, s))
    u = shapes[0][1]
    for _, s in shapes[1:]:
        u = u.fuse(s)
    return u.removeSplitter(), [n for n, _ in shapes]


def SweptChecks(rep, Hd):
    rep("")
    rep("Gripper-B's swept volume (each tier over X 0..XMax, the reach band Y %.2f..%.2f and the whole Z travel, both "
        "ring states) against every other subsystem" % (E.ReachFront, E.ReachBack))
    G = Hd["G"]
    prot, names = Protected(Hd)
    rep.Info("the part of a hit inside the head interface's obstacles (%s, at B0; the bowl less its window) is the "
             "keep-out gate's, compiled in and disabled until its table is regenerated from the measured machine. The "
             "storage stacks are pick targets: the storage interface's checks (CAD/15_storage_towers/15-01_*_checks.txt) "
             "and the head interface's part-to-part margins cover them; here only storage parts above StorageCeiling "
             "%.0f are checked" % (", ".join(names), Sto.StorageCeiling))
    swept = Hd["HeadSweptByEnc"]
    ceiling = Box3(-1e4, 1e4, -1e4, 1e4, Sto.StorageCeiling, 1e4)
    gated, checked, bad = {}, 0, 0
    for it in Items:
        if not it.Physical or it.Sub == "Head":
            continue
        shape = it.Shape
        if it.Sub == "Storage":
            if not it.Bb.ZMax > Sto.StorageCeiling:
                continue
            shape = it.Shape.common(ceiling)
        checked += 1
        hits, inGate = [], False
        for n, (s, _) in swept.items():
            v, c = Common(s, shape)
            if not v:
                continue
            free = c.cut(prot)
            if free.Volume > VolTol:
                hits.append((free.Volume, n, free.BoundBox))
            else:
                inGate = True
        if not hits:
            if inGate:
                gated.setdefault(it.Sub, []).append(it.Name.split("_", 1)[1])
            continue
        v, n, cb = max(hits, key=lambda h: h[0])
        what = "tiers %s outside every obstacle; most: %s %.0f mm3 at %s" % (", ".join(h[1] for h in hits), n, v,
                                                                           Fmt(cb))
        if it.Name.startswith(("Spin_lid", "Spin_diffuser")):
            rep.Rule("%s lies in the head's swept volume (%s). The lid is no obstacle of the head interface ('Not yet "
                     "an obstacle: the spin coater lid'): the head may enter the bowl only with the lid open, an "
                     "operating rule until the lid becomes an obstacle (#302)" % (it.Name, what))
            continue
        bad += 1
        near = any(math.hypot((h[2].XMin + h[2].XMax) / 2 - G["ChuckX"], (h[2].YMin + h[2].YMax) / 2 -
                              E.Head["ChuckFrameY"]) < G["RimR"] + G["Margin"] + 1.0 for h in hits)
        deps = Relative(SweptD + (["Head.MastTop"] if any(h[1] == "mast" for h in hits) else []) +
                        (ChuckD if near else []), it.Deps)
        rep.Check(False, "%s lies in the head's swept volume (%s)" % (it.Name, what), deps)
    for sub, names in sorted(gated.items()):
        rep.Info("%d %s part(s) meet the swept volume only inside the head interface's obstacles: %s" % (
            len(names), sub, ", ".join(names)))
    rep.Info("%d part(s) checked against the swept tiers; %d meet them outside every obstacle" % (checked, bad))


def EnclosureChecks(rep):
    rep("")
    rep("Every physical part inside the enclosure: the skin's inner faces below h %.0f, the tent film less %.0f "
        "(TentWallClear) and the roof less %.0f (TentTopClear) above it" % (E.TopMemberTop, E.TentWallClear,
                                                                           E.TentTopClear))
    s = E.Skin
    low = Box3(s["InX"][0], s["InX"][1], s["InY"][0], s["InY"][1], s["H"][0], E.TopMemberTop)
    tx, ty = E.TentPlan["X"], E.TentPlan["Y"]
    c = E.TentWallClear
    high = Box3(tx[0] + c, tx[1] - c, ty[0] + c, ty[1] - c, E.TopMemberTop - 1, E.TentTopH - E.TentTopClear)
    world = Box3(-3000, 3000, -3000, 3000, -3000, 3000).cut(low.fuse(high).removeSplitter())
    bad = 0
    for it in Items:
        if not it.Physical or it.Sub == "Enclosure":
            continue
        v, cs = Common(it.Shape, world)
        if v:
            bad += 1
            rep.Check(False, "%s reaches outside the enclosure's free volume: %.0f mm3 at %s" % (it.Name, v,
                                                                                               Fmt(cs.BoundBox)),
                      Relative(EnclosureD + ["TentWallClear", "TentTopClear"], it.Deps))
    rep.Info("%d part(s) reach outside the enclosure's free volume, each checked above" % bad)


# ------------------------------------------------------------------------------------------ outputs
def Rgb(h):
    return tuple(int(h[k:k + 2], 16) / 255.0 for k in (1, 3, 5))


def WriteModel():
    os.makedirs(OutDir, exist_ok=True)
    doc = FreeCAD.newDocument(DocName)
    groups = {}
    objs, stepObjs = [], []
    for key, text, _, _ in Subsystems:
        groups[key] = doc.addObject("App::DocumentObjectGroup", key)
        groups[key].Label = "%s: %s" % (key, text)
    vg = doc.addObject("App::DocumentObjectGroup", "Volumes")
    vg.Label = "Volumes: keep-ins and swept volumes (checks only, not in the STEP)"
    ug = doc.addObject("App::DocumentObjectGroup", "Unplaced")
    ug.Label = "Unplaced: no source gives a machine position"
    for it in Items:
        o = doc.addObject("Part::Feature", "Obj")
        o.Label = it.Name
        o.Shape = it.Shape
        for prop, val in (("Subsystem", it.Sub), ("Provenance", it.Tag), ("ShapeSource", it.Geo),
                          ("PlaceSource", it.PlaceTag), ("Kind", it.Kind), ("Note", it.Note),
                          ("RestsOn", ", ".join("%s %s" % (d, TagOf(d)) for d in it.Deps))):
            o.addProperty("App::PropertyString", prop, "MachineAssembly")
            setattr(o, prop, val)
        (vg if it.Kind == "volume" else groups[it.Sub]).addObject(o)
        objs.append((it, o))
        if it.Step:
            stepObjs.append(o)
    for name, sub, shape, note in Unplaced:
        o = doc.addObject("Part::Feature", "Unplaced")
        o.Label = name
        o.Shape = shape
        o.addProperty("App::PropertyString", "Note", "MachineAssembly")
        o.Note = note
        ug.addObject(o)
    doc.recompute()
    if FreeCAD.GuiUp:
        for it, o in objs:
            vo = o.ViewObject
            vo.ShapeColor = Rgb(SubColor[it.Sub])
            vo.Transparency = VolTransp if it.Kind == "volume" else SubTransp[it.Sub]
            vo.Visibility = it.Show
        for o in ug.Group:
            o.ViewObject.Visibility = False
    Import.export(stepObjs, os.path.join(OutDir, Stem + "_assembly.step"))
    if FreeCAD.GuiUp:
        SaveViews(doc, objs)
    doc.saveAs(os.path.join(OutDir, Stem + ".FCStd"))
    FreeCAD.closeDocument(doc.Name)


def SaveViews(doc, objs):
    import FreeCADGui as Gui
    Gui.setActiveDocument(doc.Name)
    view = Gui.getDocument(doc.Name).activeView()
    view.setCameraType("Orthographic")
    for name, fn in (("iso", view.viewIsometric), ("front", view.viewFront), ("top", view.viewTop),
                     ("right", view.viewRight)):
        fn()
        view.fitAll()
        Gui.updateGui()
        view.saveImage(os.path.join(OutDir, "%s_view_%s.png" % (Stem, name)), 1800, 1200, "White")
    for it, o in objs:
        o.ViewObject.ShapeColor = Rgb(ProvColor[it.Geo])     # the shape's own source; nearly every place is ASSUMED
    view.viewIsometric()
    view.fitAll()
    Gui.updateGui()
    view.saveImage(os.path.join(OutDir, "%s_view_iso_provenance.png" % Stem), 1800, 1200, "White")
    for it, o in objs:
        o.ViewObject.ShapeColor = Rgb(SubColor[it.Sub])


def Main():
    rep = Report()
    Enc = LoadGenerator("build_enclosure_interface.py")
    Hd = Enc["LoadGenerator"]("build_head_interface.py")
    Lid = LoadGenerator("build_lid_diffuser.py")
    assert set(Enc["FramePlace"]) <= set(FrameD), "the enclosure frame now rests on %s" % (Enc["FramePlace"],)
    known = {n for n, _, _, _ in E.Inputs}
    for name, value, tag, note in Hd["Inputs"]:
        if "Head." + name not in known:
            Extra["Head." + name] = (_HeadTagMap.get(tag, "ASSUMED"), "tools/build_head_interface.py G[%r] (%s): %s"
                                     % (name, tag, note))
    S = Hd["Sto"]
    parts, c = S["Build"](S["MaskP"])
    bare = max(parts[n].BoundBox.ZMax for n in ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1",
                                                 "EarMagnet2", "EarMagnet3") if n in parts)
    d = S["Layout"](c, bare)
    Hd["Layout"] = d
    Hd["HeadSweptByEnc"] = Enc["HeadSwept"](Hd)
    Hd["StoKeep"] = Enc["StorageKeepIns"]()
    Hd["EncFrame"] = Enc["FrameMembers"]()
    obs = Enc["HeadObstacles"](Hd, d, 0.0)        # the syringe block at B0

    BuildFrame(Enc)
    BuildHead(Hd)
    cap = BuildSyringe(Enc, Hd, obs)
    sto = BuildStorage(Hd, d)
    spin = BuildSpinCoater(Enc, Hd)
    box = BuildControlBox(Enc)
    BuildEnclosure(Enc)

    rep("Machine assembly (issue 352) %s: checks" % Version)
    rep("Frame: X = machine X, Y from the front lower member's inner face toward the back (machine Y = %.4f - Y, "
        "YZeroAtBack measured), h above the table = the bench top (no feet, #350)" % E.ReachBack)
    rep("Tags: MEAS measured, CAD from another generator, INTERFACE chosen by an interface, DERIV derived, PROVISIONAL "
        "agreed with a lead, PHOTO photo estimate, ASSUMED not measured. A clash rests on the values that place one "
        "part and not the other; it reads OWED when one of those is PROVISIONAL, PHOTO or ASSUMED, FAIL otherwise. "
        "DIFF: two sources disagree. RULE: a clash an operating rule avoids")
    rep("")
    Sources(rep, ["tools/enclosure_interface.py", "tools/build_enclosure_interface.py", "tools/stowage_interface.py",
                  "tools/build_head_interface.py", "tools/build_mask_stowage.py", "tools/build_lid_diffuser.py",
                  "tools/draw_wiring.py", "tools/build_machine_assembly.py"] +
            [r for k in InputFiles for r in InputFiles[k] if os.path.exists(os.path.join(Root, *r.split("/")))])
    rep("")
    rep("Subsystems and their colors (Paul Tol bright); the provenance view colors each solid by its shape's source: "
        "%s" % ", ".join("%s %s" % kv for kv in ProvColor.items()))
    for key, text, color, transp in Subsystems:
        its = [it for it in Items if it.Sub == key and it.Kind != "volume"]

        def Count(attr):
            tags = {}
            for it in its:
                tags[getattr(it, attr)] = tags.get(getattr(it, attr), 0) + 1
            return ", ".join("%s %d" % kv for kv in sorted(tags.items(), key=lambda kv: E.Strength.index(kv[0])))

        rep("  %-11s %s %3d solids  %s" % (key, color, len(its), text))
        rep("              shapes: %s; places: %s" % (Count("Geo"), Count("PlaceTag")))
    rep("  Unplaced: %s" % ("; ".join(sorted({n for _, _, _, n in Unplaced})) or "none"))
    x, y, top, pad = HeadPose(Hd)
    rep("  head pose drawn: Gripper-B over T1 at X %.2f, Y %.2f, ring face (raised) at the transit plane, pad bottom h "
        "%.2f, head top h %.2f; the syringe block at B0" % (x, y, pad, top))
    if cap:
        rep("  tip cap 10-10 turned %.0f deg about z, tip end at (%.1f, %.2f, h %.1f): USign %+d (UNMEAS)" % (
            cap[1], Hd["G"]["ChuckX"], E.Head["ChuckFrameY"], cap[2], Hd["G"]["USign"]))
    CrossSource(rep, Hd, obs, sto, spin, box, cap, Lid)
    PairChecks(rep)
    SweptChecks(rep, Hd)
    EnclosureChecks(rep)

    rep("")
    rep("Owed checks by the soft value they rest on")
    count = {}
    for _, soft in rep.OwedList:
        for s in soft:
            count[s] = count.get(s, 0) + 1
    for s, n in sorted(count.items(), key=lambda kv: -kv[1]):
        rep("  %3d  %s" % (n, s))
    rep("")
    rep("Values this assembly rests on beyond tools/enclosure_interface.py's inputs")
    for name in sorted({dd for it in Items for dd in it.Deps if dd in Extra}):
        rep("  %-26s %-11s %s" % (name, Extra[name][0], Extra[name][1][:150]))
    rep("")
    rep("Owed measurements (the enclosure interface's list, plus what this assembly needs)")
    for what, values, how in E.OwedMeasurements:
        rep("  - %s: %s (replaces %s)" % (what, how, values))
    rep("  - operator panel: its machine position (no source places it; it is in the FCStd, unplaced)")
    rep("  - lid: whether anything hangs below the LED plate (the diffuser's plate is drawn at the lid's measured "
        "bottom)")
    rep("")
    rep("%d check(s) failed, %d owed, %d difference(s) between sources, %d operating-rule conflict(s)"
        % (rep.Bad, rep.Owed, rep.Diffs, rep.Rules))

    os.makedirs(OutDir, exist_ok=True)
    text = "\n".join(rep.Lines) + "\n"
    open(os.path.join(OutDir, Stem + "_checks.txt"), "w", encoding="ascii", errors="replace", newline="\n").write(text)
    print(text)
    WriteModel()
    print("wrote %s" % OutDir)
    if rep.Bad:
        sys.exit(1)


Main()
