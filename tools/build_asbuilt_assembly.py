# As-built machine assembly (issue 406): the RMR as the 2026-12-05 Otter scan shows it, and the same machine with the
# moves the owner approved on 2026-12-05 and 12-06, with a clash report for both and a table of every place where the
# scan and an interface number differ by more than 1 mm.
#
# Two states:
#   "as scanned": every part the scan shows, placed and sized from the scan. The control box, the storage towers, the
#     prep towers, the tip cap, the lid diffuser and the enclosure are not built yet, so they are not drawn; their
#     keep-ins (storage, the box and its lift-out, the enclosure's free volume) are checked against the scanned parts.
#   "planned" (issue 582): the machine as it is meant to stand, drawn with recognizable shapes instead of scan boxes, and
#     every moving part in its own motion group. It holds the owner's approved moves (Planned below), the control box, the
#     11-01 basin, the syringe and the spin coater at the place of issue 583 (tip and chuck at X 116, Y 221), the
#     owner's lid on the pivot of issues 540 and 583 closed and parked, Gripper-B from CAD/20_gripper_b/R210_redesign 30 forward and
#     10 left (issue 542) with a mask on its ring and the head camera with its light (issue 346), the X1 storage concept
#     (CAD/19_x1_tower), the tip cap and the enclosure. The control box is 13-00 as it is in the repo (BoxNotes). The
#     basin's right-rear bay is not designed and not drawn. tools/machine_parts.py builds the parts that have no CAD and
#     holds the motion table; tools/machine_checks.py checks the pose drawn and the motions. It is a model to look at and
#     to find clashes with: the placement hold of 2026-12-05 still stands, and nothing may be cut or printed from it.
#
# Sources and rules:
#   - Scan values come from the scan report and its registered cloud, both in the main checkout's git-excluded
#     "scans (local)/analysis/" (scan_measurements_2026-12-05.md and RMR_scan_machine_frame_3mm_raw.ply). Neither is in
#     the repo, and neither may be: only the dimensions below are. Each scan value is tagged MEAS with the report
#     section it comes from ("cloud" marks a box this issue read from the registered cloud: in X and Y the 1st to
#     99th percentile extent of the points in a named crop, in h the crop's own band, where the parts are split).
#     The Gripper-A head's shape is the head and dispense lead's band profile of the same cloud (2026-12-06), which
#     the report does not give.
#   - X: the scan reads 0.93 % long in X against the owner's width tape (report, "Scale check"); every scan X here is
#     the raw value turned into the corrected one by the report's own formula, Xc(). Y and h are raw.
#   - A part drawn as the box of its scan points is a bounding box, not its shape: it carries the soft value
#     "Scan.Env.<part>" (ASSUMED), so a clash of such a box reads OWED, never FAIL.
#   - Every other number is read from the interfaces and generators that own it (tools/enclosure_interface.py,
#     tools/stowage_interface.py, tools/build_head_interface.py and 18-00's builders), never retyped. This generator
#     changes no interface file: the scan's values go into the interfaces later, through the leads' PRs. One value is
#     replaced at run time, in both states: the storage strip's left edge, 256 for the interface's 350 (StripLeftPlanned).
#   - Tags, OWED and FAIL follow 18-00: a clash rests on the values that place one part and not the other; it reads OWED
#     when one of them is PROVISIONAL, PHOTO or ASSUMED, FAIL otherwise. A missing input file is a FAIL. The script
#     exits non-zero only on a FAIL.
#   - The head was not at Z0 during the scan (owner, 2026-12-07). The scanned head stands where it was scanned; every
#     check of a swept volume built from the scanned head (its sweep over the Z travel from Z0) rests on the scan's Z,
#     "Scan.Zs" (ASSUMED 0 until the owner's tape H: the pad bottom above the bench at Z0), and reads OWED.
#   - Clutter in the scan is not modelled: the dismantled filter-feed pole in the box space and the tripod light
#     (owner, 2026-12-05), and the loose bench items, hanging cables and the room.
#   - Gripper-B is drawn in the planned state from the CAD in CAD/20_gripper_b/R210_redesign (v33 with the lobe hold ring proposal).
#
# Run (headless: model, STEP files and checks, no colors or views):
#   "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" tools/build_asbuilt_assembly.py
# In the FreeCAD GUI (colors and the PNG views), with a macro that runs this file:
#   "C:\Program Files\FreeCAD 1.1\bin\freecad.exe" <macro>.FCMacro
#
# Outputs, in CAD/18_machine_assembly/: 18-01_Asbuilt_assembly_v01.FCStd (both states), _assembly.step (as scanned),
# _planned_assembly.step, _planned_motions.json (the motion table), _planned_clashes.json, _checks.txt and, in the GUI,
# _asscanned_view_{iso,front,top,right}.png and _planned_view_{iso,front,top,right}.png.
# The planned pictures are drawn without the GUI from the list _planned_shots.json, which is written by hand:
#   RMR_STATES=planned RMR_CHECKS=0 RMR_SCENE=<folder outside the repo> freecadcmd tools/build_asbuilt_assembly.py
#   python tools/render_meshes.py shots <that folder>/scene.json \
#       CAD/18_machine_assembly/18-01_Asbuilt_assembly_v01_planned_shots.json \
#       --out CAD/18_machine_assembly/18-01_Asbuilt_assembly_v01_planned

import json
import math
import os
import sys

import FreeCAD
import Import
import Part

V = FreeCAD.Vector
Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
OutDir = os.path.join(Root, "CAD", "18_machine_assembly")
# Run options, all environment variables (issue 582):
#   RMR_ASSEMBLY_OUT   the folder for the outputs instead of CAD/18_machine_assembly
#   RMR_ASSEMBLY_IN    a folder of input files that replace the repo's by key (Basin.step, ControlBox.step, ...)
#   RMR_STATES         the states to build, comma separated (scanned,planned)
#   RMR_ROUTES         1 draws the cable and hose routes of tools/machine_routes.py too; tools/check_machine_routes.py checks them
#   RMR_SCENE          a folder for the planned state's meshes (tools/cad_mesh.py), for tools/render_meshes.py
#   RMR_CHECKS         0 leaves out the clash checks and the model files (with RMR_SCENE: a quick look);
#                      "model" writes the model files alone; a comma list of the
#                      planned state's sections (Sections below) runs only those and writes <stem>_planned_<list>.json, so
#                      several processes can share the work
OutDir = os.environ.get("RMR_ASSEMBLY_OUT", OutDir)
InputDir = os.environ.get("RMR_ASSEMBLY_IN", "")
StateKeys = [k.strip() for k in os.environ.get("RMR_STATES", "scanned,planned").split(",") if k.strip()]
SceneDir = os.environ.get("RMR_SCENE", "")
RunChecks = os.environ.get("RMR_CHECKS", "1") not in ("0", "model")
Sections = ("static", "lid", "syringe", "gantry", "head", "ways", "storage", "enclosure")
if os.environ.get("RMR_CHECKS", "1") not in ("0", "1", "model"):
    AllSections, Sections = Sections, tuple(k.strip() for k in os.environ["RMR_CHECKS"].split(",") if k.strip())
    if not Sections or set(Sections) - set(AllSections):
        raise SystemExit("RMR_CHECKS: 0, 1, model or a list of %s" % ", ".join(AllSections))
if not StateKeys or set(StateKeys) - {"scanned", "planned"}:
    raise SystemExit("RMR_STATES: scanned, planned or both")


Stem = "18-01_Asbuilt_assembly_v01"
DocName = "AsbuiltAssembly"
Version = "v20261224-A"
if Here not in sys.path:
    sys.path.insert(0, Here)


# The storage strip's left edge for this assembly: the box then stands against the right members (E.BoxAtRight). The value
# belongs to the storage lead (tools/stowage_interface.py, 350 until revision D, issue 281) and is not changed there.
import stowage_interface as StoSource  # noqa: E402

StripLeftPlanned = 256.0
StoSource.StripLeftMachineX = StoSource.Machine["MachineX0"] = StripLeftPlanned


def LoadAssembly():
    """tools/build_machine_assembly.py (18-00) up to its final Main() call: its builders, checks and report rules."""
    path = os.path.join(Here, "build_machine_assembly.py")
    src = open(path, encoding="utf-8").read()
    ns = {"__file__": path, "__name__": "build_machine_assembly"}
    exec(compile(src[:src.rindex("\nMain()")], "build_machine_assembly.py", "exec"), ns)
    return ns


M = LoadAssembly()
E, Sto = M["E"], M["Sto"]
Extra, Add, Box3, Moved, Common, Fmt = M["Extra"], M["Add"], M["Box3"], M["Moved"], M["Common"], M["Fmt"]
Relative, TagOf, Firm = M["Relative"], M["TagOf"], M["Firm"]

# Read each STEP input once: both states place the same files
_StepCache = {}
_ReadStep = M["ReadStep"]


def CachedReadStep(path):
    if path not in _StepCache:
        _StepCache[path] = _ReadStep(path)
    return [(label, s.copy()) for label, s in _StepCache[path]]


M["ReadStep"] = CachedReadStep
_Input = M["Input"]


def InputWithOverride(key):
    """18-00's Input(), or the file RMR_ASSEMBLY_IN holds under that key (a file still on another branch)."""
    if InputDir:
        for ext in (".step", ".STEP", ".stp"):
            p = os.path.join(InputDir, key + ext)
            if os.path.exists(p):
                return p, "%s (RMR_ASSEMBLY_IN)" % (key + ext), CachedReadStep(p)
    return _Input(key)


M["Input"] = InputWithOverride
import machine_checks as Checks  # noqa: E402
import machine_parts as Parts  # noqa: E402

Extra.update(Parts.Notes)

# ------------------------------------------------------------------------------------------ scan values
ScanReport = "scans (local)/analysis/scan_measurements_2026-12-05.md (local, git-excluded)"
ScanCloud = "scans (local)/analysis/RMR_scan_machine_frame_3mm_raw.ply (local, git-excluded)"


def S(name, value, section, note=""):
    """One scan value, tagged MEAS with its source section, recorded for the report."""
    Extra["Scan." + name] = ("MEAS", "scan 2026-12-05, %s%s" % (section, (": " + note) if note else ""))
    return value


def Soft(name, tag, note):
    Extra[name] = (tag, note)
    return name


XScale = S("XScale", 1.0093, "report, Scale check", "X reads 0.93 % long against the owner's width tape")
XOrigin = S("XOrigin", -101.6, "report, Registration 3", "X origin: the left outer face at X -101.6 (ZToLeftOuter)")


def Xc(x):
    """The report's X correction (Scale check): Xc = (X + 101.6) / 1.0093 - 101.6."""
    return (x - XOrigin) / XScale + XOrigin


Zs = S("Zs", 0.0, "owner, 2026-12-07", "the head was NOT at Z0 in the scan; its Z (Zs >= 0) is owed")
Extra["Scan.Zs"] = ("ASSUMED", "the scan's Z position Zs, taken as 0 here: the head was not at Z0 (owner, 2026-12-07); "
                               "owed by the owner's tape H, the Gripper-A pad bottom above the bench at Z0 (Zs = H - "
                               "pad bottom as scanned)")

# The gantry frame (report, Measurements; heights MEAS raw, the outer faces read about 1.5 proud: Mesh quality note)
FrameScan = dict(
    InnerDepth=S("InnerDepth", 461.6, "report, Measurements: lower member inner-face gap, box left end",
                 "two sessions agree (461.5); 457.4 if the scan were 0.93 % long in Y too"),
    LeftInnerX=S("LeftInnerX", -81.6, "report, Measurements: left inner face (slot-derived)"),
    RightInnerX=S("RightInnerX", Xc(882.7), "report, Measurements: right lower member inner face, raw 882.7"),
    Bands=dict(front=dict(lower=(0.0, 20.1), middle=(249.5, 270.9), top=(399.5, 421.1)),
               back=dict(lower=(0.0, 20.9), center=(342.0, 362.4), top=(398.0, 422.1))),
    SideMiddle=dict(left=(250.8, 270.9), right=(252.0, 272.2)),
    Rails=dict(left=((-24.9, 492.1), 461.7), right=((-24.2, 492.1), 461.9)),
)
S("Bands", FrameScan["Bands"], "report, Measurements: front lower, middle, top; back lower, centre, top members")
S("SideMiddle", FrameScan["SideMiddle"], "report, Measurements and Surprise 2: left and right middle members")
S("Rails", FrameScan["Rails"], "report, Measurements: side 2040 rails (tops, front ends, the left back end)")
Soft("Scan.RightRailBackEnd", "ASSUMED", "the right side 2040's back end is occluded in the scan (seen to Y 459.6); "
                                         "taken at the left rail's back end")
Soft("Scan.SideLikeFront", "ASSUMED", "the side lower and top members, not measured in the scan, taken at the front "
                                      "members' scanned heights (as tools/enclosure_interface.py takes them)")

# The moving gantry at Y_MIN (report, Measurements): X beam, its left end hardware, the X chain, Y end plates, steppers
GantryScan = [
    # name, raw X, Y, h, source
    ("Xbeam", (-101.0, 903.0), (398.0, 436.0), (437.9, 507.9), "report, Measurements: X beam (X between the Y end "
                                                                "plates' inner faces)"),
    ("Xbeam_left_end", (-128.0, -1.0), (341.0, 469.0), (381.0, 507.0),
     "report, Measurements: X beam left end hardware"),
    ("Xchain", (104.0, 720.0), (430.0, 560.0), (455.0, 558.0), "report, Measurements: X cable chain (X from the cloud, "
                                                                "crop Y 510..525, h 430..520)"),
    ("Ystepper_left", (-157.2, -111.2), (385.0, 454.0), (300.8, 495.6), "report, Measurements: left Y stepper"),
    ("Yplate_left", (-111.8, -101.0), (303.0, 510.0), (307.5, 505.4), "report, Measurements: left Y end plate"),
    ("Ystepper_right", (916.7, 984.6), (334.0, 399.0), (301.0, 465.0), "report, Measurements: right Y stepper (low "
                                                                        "confidence, cluttered)"),
    ("Yplate_right", (903.0, 915.0), (302.0, 487.0), (305.0, 507.0), "report, Measurements: right Y end plate"),
]
for _n, _x, _y, _h, _src in GantryScan:
    S("Gantry." + _n, (_x, _y, _h), _src)

# The head as scanned: Gripper-A, from the head lead's band profile of the scanned cloud (2026-12-06): per 10 mm band
# above the pad bottom, the plan extent about the pad axis (dX, and machine dY: + toward the front). Bands from 100 up
# are the gantry X beam's underside (fixed in Z), so the head is the bands 0..100.
GripperABands = S("GripperABands", [
    (0.0, 10.0, -40.6, 41.8, -54.5, 47.3), (10.0, 20.0, -45.2, 45.6, -59.2, 54.6),
    (20.0, 30.0, -44.1, 45.9, -66.5, 55.7), (30.0, 40.0, -43.9, 74.9, -71.6, 54.3),
    (40.0, 50.0, -44.9, 84.8, -76.1, 51.7), (50.0, 60.0, -70.8, 87.2, -81.5, 52.0),
    (60.0, 70.0, -76.1, 91.1, -88.4, 51.8), (70.0, 80.0, -76.2, 92.4, -103.3, 76.7),
    (80.0, 90.0, -76.1, 89.2, -105.8, 76.6), (90.0, 100.0, -76.1, 83.6, -109.1, 76.2)],
    "head lead's Gripper-A lower profile of the cloud, 2026-12-06", "bands 0..100 above the pad bottom")
PadBottomH = S("PadBottomH", 332.2, "head lead's analysis of the cloud, 2026-12-06",
               "Gripper-A pad bottom at the scan's Z (the report's lowest head point 331.1)")
PadAxisX = S("PadAxisX", 500.4, "report, Measurements: head position (X corrected; raw about 505)")
PadAxisMachineY = S("PadAxisMachineY", -6.3, "head lead's analysis of the cloud, 2026-12-05",
                    "the pad axis at Y_MIN, 37.6 behind the chuck axis (machine Y 31.3)")
ColumnScan = S("Column", ((461.0, 543.0), (317.0, 396.0), (520.0, 789.7)),
               "report, Measurements: Z column and motor top (moves with X, Y and Z)")

# The syringe tower at B0 (the report's extents, split into parts by boxes read from the cloud)
SyringeTip = S("SyringeTip", (Xc(119.5), 271.0, 568.3), "report, Measurements: syringe tip (raw X 119.5)")
SyringeScan = [
    # name, raw X, Y, h, source, slides with the syringe in the planned state
    ("Bchain_loop", (92.5, 198.7), (0.5, 64.0), (242.8, 390.0), "cloud, crop X 25..200, Y 0.5..70, h 240..390", False),
    ("Base_inner", (29.7, 195.7), (0.5, 69.5), (390.0, 421.1), "cloud, crop X 25..200, Y 0.5..70, h 390..421", False),
    ("Front_post", (43.0, 189.0), (-20.0, 68.0), (421.1, 476.0), "report, Measurements: syringe front post", False),
    ("Bpost_lower", (89.4, 174.2), (56.1, 111.7), (476.0, 700.0), "cloud, crop X 30..200, Y 40..140, h 476..700",
     False),
    ("Upper_column", (59.9, 177.7), (72.0, 241.4), (700.0, 1020.0), "cloud, crop X 30..200, Y 60..241, h 700..1020",
     True),
    ("Top_block", (77.3, 166.1), (173.8, 241.4), (1020.0, 1079.9), "cloud, crop h 1020..1080; top h 1079.9 from the "
                                                                      "report (syringe tower top)", True),
    ("Shelf", (67.3, 146.5), (241.4, 324.5), (690.0, 840.0), "cloud, crop X 30..200, Y 241..340, h 690..840", True),
    ("Barrel", (86.6, 150.0), (248.6, 309.4), (568.3, 690.0), "cloud, crop X 30..200, Y 241..340, h 568..690; tip h "
                                                                "568.3 from the report", True),
]
for _n, _x, _y, _h, _src, _ in SyringeScan:
    S("Syringe." + _n, (_x, _y, _h), _src)
TowerTop = S("TowerTop", 1079.9, "report, Measurements: syringe tower top (B block, Motor 2)")
TowerX = S("TowerX", (62.8, 167.7), "report, Measurements: syringe tower plan above h 425 (raw X)")
ShelfRearY = S("ShelfRearY", [x for x in SyringeScan if x[0] == "Shelf"][0][2][1],
               "cloud, crop X 30..200, Y 241..340, h 690..840: the shelf's rear end as scanned")

# The spin coater as scanned (report, Measurements)
SpinScan = dict(
    Axis=S("ChuckAxis", (107.4, 262.4), "report, Measurements: chuck axis (module wall fit; X corrected)"),
    HubTop=S("HubTop", 227.7, "report, Measurements: chuck top, the hub plateau (d 69.8)"),
    HubD=S("HubD", 69.8, "report, Measurements: chuck top, the hub plateau"),
    ModuleD=S("ModuleD", 200.0, "report, Measurements: spin coater module diameter"),
    ModuleWallTop=S("ModuleWallTop", 185.0, "report, Measurements: spin coater module, wall visible up to about 185 "
                                            "(medium)"),
    BasinFloor=S("BasinFloor", 191.4, "report, Measurements: basin floor"),
    BasinRim=S("BasinRim", 270.9, "report, Measurements: basin rim top"),
    BasinInD=S("BasinInD", 241.2, "report, Measurements: basin rim inner edge"),
    BasinOutD=S("BasinOutD", 245.5, "report, Measurements: basin outer wall (sigma 3.2)"),
    LidCentre=S("LidCentre", (297.7, 398.0), "report, Measurements: lid centre parked (X corrected, Y +-5)"),
    LidH=S("LidH", (287.0, 334.2), "report, Measurements: lid heights (standoff tops to 334.2); its underside from photos, "
                                   "+-4 (spin coater lead, 2026-12-23)"),
)

# ------------------------------------------------------------------------------------------ the approved moves
Planned = dict(
    SyringeSlide=50.0,          # toward machine +Y (the front): the tip from frame Y 271 to 221 (issue #583)
    ChuckX=116.0,
)
Extra["Plan.SyringeSlide"] = ("INTERFACE", "owner, 2026-12-23 (#583): the syringe, its plunger drive, clamps and tip cap 50 "
                                           "toward machine +Y (frame Y -50) and 1.5 left, to X 116.0; the post and "
                                           "the B axis stay")
Extra["Plan.ShelfTrim"] = ("INTERFACE", "#583: the shelf rails' rear ends cut to 39.5 behind the syringe's center: about 50 off "
                                        "by the model, 64 by the scan")
Extra["Plan.ChuckX"] = ("INTERFACE", "owner and head lead, 2026-12-06 (#406): chuck axis at X 116.0, set by the "
                                     "closed lid's 20 to the library tower")
Extra["Plan.ChuckUnderTip"] = ("INTERFACE", "owner, 2026-12-23 (#583): the chuck centred under the slid tip, frame Y 221.0 "
                                            "(Gripper-B's axis meets it at machine Y 42.7), its top at the scanned hub, h 227.7")
Extra["Plan.FrontMiddleRaised"] = ("INTERFACE", "owner, 2026-12-06 (#406): the front middle member raised to h >= 335, "
                                                "the ADR-0015 place tools/draw_wiring.py GantryMembers draws")
Extra["Plan.Basin1101"] = ("INTERFACE", "owner, 2026-12-05 (#406): the 11-01 PET-CF basin replaces the scanned one")
Extra["Plan.BoxDrawn"] = ("INTERFACE", "#406: the control box at its drawn place, as 18-00 places it (E.Box)")


def PlanChuck():
    """The planned chuck axis: X 116.0, Y under the slid tip."""
    return Planned["ChuckX"], SyringeTip[1] - Planned["SyringeSlide"]


# ------------------------------------------------------------------------------------------ the states
class State:
    def __init__(self, key, title):
        self.Key, self.Title = key, title
        self.Items, self.Missing, self.Unplaced = [], [], []
        self.Rep = M["Report"]()
        self.Volumes = {}                      # name: (solid, deps) checked against physical parts


def Use(st):
    """Point 18-00's builders and checks at this state's lists."""
    M["Items"], M["Missing"], M["Unplaced"] = st.Items, st.Missing, st.Unplaced


def BoxRaw(x, y, h):
    return Box3(Xc(x[0]), Xc(x[1]), y[0], y[1], h[0], h[1])


def BuildFrame(st):
    fs = FrameScan
    x0, x1 = E.Frame["OuterX"][0], fs["RightInnerX"] + E.Member     # left outer face: the report's origin (-101.6)
    xi0, xi1 = fs["LeftInnerX"], fs["RightInnerX"]
    d = fs["InnerDepth"]
    yo0, yo1 = -E.Member, d + E.Member
    base = ["Scan.XScale", "Scan.XOrigin", "Scan.InnerDepth"]
    for face, bands in fs["Bands"].items():
        for name, (h0, h1) in bands.items():
            deps = base + ["Scan.Bands"]
            yy = (yo0, 0.0) if face == "front" else (d, yo1)
            Add("Frame_%s_%s" % (face, name), "Frame", Box3(x0, x1, yy[0], yy[1], h0, h1), "placeholder", "MEAS", deps,
                "2020 member at its scanned height")
    for side, (xa, xb) in (("left", (x0, xi0)), ("right", (xi1, x1))):
        f = fs["Bands"]["front"]
        for name, band, deps in (("lower", f["lower"], ["Scan.SideLikeFront"]),
                                 ("top", f["top"], ["Scan.SideLikeFront"]),
                                 ("middle", fs["SideMiddle"][side], ["Scan.SideMiddle"])):
            Add("Frame_%s_%s" % (side, name), "Frame", Box3(xa, xb, 0.0, d, band[0], band[1]), "placeholder", "MEAS",
                base + deps, "2020 side member")
        (ry0, ry1), top = fs["Rails"][side]
        Add("Frame_%s_rail2040" % side, "Frame", Box3(xa, xb, ry0, ry1, f["top"][1], top), "placeholder", "MEAS",
            base + ["Scan.Rails"] + (["Scan.RightRailBackEnd"] if side == "right" else []),
            "side 2040 rail, its top as scanned")
    for x in (x0, xi1):
        for y, top in ((yo0, fs["Bands"]["front"]["top"][1]), (d, fs["Bands"]["back"]["top"][1])):
            Add("Frame_post_%d_%d" % (round(x), round(y)), "Frame", Box3(x, x + E.Member, y, y + E.Member, 0.0, top),
                "placeholder", "MEAS", base + ["Scan.Bands"], "corner post")
    for name, x, y, h, src in GantryScan:
        Extra["Scan.Env.Gantry_" + name] = ("ASSUMED", "drawn as the box of its scan points (%s)" % src)
        S("Gantry." + name, (x, y, h), src)
        Add("Frame_gantry_" + name, "Frame", BoxRaw(x, y, h), "placeholder", "MEAS",
            ["Scan.XScale", "Scan.Gantry." + name, "Scan.Env.Gantry_" + name],
            "moving gantry at Y_MIN as scanned: " + src)


def BuildHead(st):
    """Gripper-A as scanned (the head lead's bands) and the Z column, at the scanned pose; Gripper-B's published
    envelope at the same pad axis and pad height (a hidden volume: one head at a time)."""
    ax, ay = PadAxisX, E.MachineYToFrameY(PadAxisMachineY)
    deps = ["Scan.PadAxisX", "Scan.PadAxisMachineY", "Scan.PadBottomH", "Head.YZeroAtBack"]
    body = None
    for lo, hi, dx0, dx1, back, front in GripperABands:
        b = Box3(ax + dx0, ax + dx1, ay - front, ay - back, PadBottomH + lo, PadBottomH + hi)
        body = b if body is None else body.fuse(b)
    Add("Head_GripperA_scan", "Head", body.removeSplitter(), "placeholder", "MEAS", deps + ["Scan.GripperABands"],
        "Gripper-A as scanned (bands 0..100 above the pad bottom, head lead 2026-12-06), at the scan's Z")
    (cx, cy, ch) = ColumnScan
    Extra["Scan.Env.Column"] = ("ASSUMED", "the Z column drawn as the box of its scan points")
    Add("Head_Zcolumn_scan", "Head", BoxRaw(cx, cy, ch), "placeholder", "MEAS",
        ["Scan.XScale", "Scan.Column", "Scan.Env.Column"], "Z column and motor as scanned (moves with X, Y and Z)")
    Hd = st.Hd
    tiers = Hd["EnvBState"](True)
    top = PadBottomH + Hd["G"]["BPadDepth"]
    Add("Head_GripperB_envelope_alternative", "Head", Hd["EnvSolid"](tiers, ax, ay, top), "volume", "CAD",
        deps + ["Head.BPadDepth"], "Gripper-B's published envelope with its pad bottom at the scanned pad; hidden, not "
        "checked (one head at a time)")


def BuildSyringe(st):
    """The syringe tower as the boxes of its scan points."""
    for name, x, y, h, src, _ in SyringeScan:
        Extra["Scan.Env.Syringe_" + name] = ("ASSUMED", "drawn as the box of its scan points (%s)" % src)
        Add("Syringe_%s_scan" % name, "Syringe", BoxRaw(x, y, h), "placeholder", "MEAS",
            ["Scan.XScale", "Scan.Syringe." + name, "Scan.Env.Syringe_" + name], src)


def BuildSpinCoater(st):
    sp = SpinScan
    out = {}
    mod = E.SpinModule
    cx, cy = sp["Axis"]
    xy = ["Scan.ChuckAxis"]
    Add("Spin_module_scan", "SpinCoater", Part.makeCylinder(sp["ModuleD"] / 2.0, mod["H"], V(cx, cy, 0.0)),
        "placeholder", "MEAS", xy + ["Scan.ModuleD", "SpinModule"], "the module as a drum of the scanned diameter "
        "and the owner's taped height to the basin (SpinModule H)")
    cup = Part.makeCylinder(sp["BasinOutD"] / 2.0, sp["BasinRim"] - mod["H"], V(cx, cy, mod["H"])).cut(
        Part.makeCylinder(sp["BasinInD"] / 2.0, sp["BasinRim"], V(cx, cy, sp["BasinFloor"])))
    Add("Spin_basin_scan", "SpinCoater", cup, "placeholder", "MEAS",
        xy + ["Scan.BasinOutD", "Scan.BasinInD", "Scan.BasinFloor", "Scan.BasinRim", "SpinModule"],
        "the basin as scanned (not the 11-01 part): a cup from the module top to the rim, floor at h %.1f"
        % sp["BasinFloor"])
    Add("Spin_hub_scan", "SpinCoater", Part.makeCylinder(sp["HubD"] / 2.0, sp["HubTop"] - sp["BasinFloor"],
                                                          V(cx, cy, sp["BasinFloor"])),
        "placeholder", "MEAS", xy + ["Scan.HubD", "Scan.HubTop", "Scan.BasinFloor"], "the chuck hub as scanned")
    lx, ly = sp["LidCentre"]
    h0, h1 = sp["LidH"]
    Add("Spin_lid_parked_scan", "SpinCoater", Part.makeCylinder(E.LidD / 2.0, h1 - h0, V(lx, ly, h0)),
        "placeholder", "MEAS", ["Scan.LidCentre", "Scan.LidH", "LidD"], "the lid as built, parked open (its "
        "plates and standoffs as one envelope, LidD across)")
    out.update(Axis=(cx, cy))
    return out


# ------------------------------------------------------------------------------------------ checks
def Firmness(deps):
    return [("%s (%s)" % (d, TagOf(d))) for d in dict.fromkeys(deps) if TagOf(d) not in Firm]


def ScanSweeps(st, xrun=False):
    """{name: (solid, deps)}: the scanned Gripper-A body and Z column swept over X 0..XMax, Y from Y_MIN (as scanned)
    YMax toward the front, and Z from the scan's Z down by ZMaxA, Gripper-A's Z limit. xrun: the X run alone, at Y_MIN
    and the scan's Z (the head lead's press path runs X at Y_MIN and Z0, 2026-12-06; the scan's Z is taken as Z0)."""
    G = st.Hd["G"]
    ax, ay1 = 0.0, E.MachineYToFrameY(PadAxisMachineY)
    ay0 = ay1 if xrun else ay1 - G["YMax"]
    dz = 0.0 if xrun else G["ZMaxA"]
    tag = ", X run at Y_MIN" if xrun else ""
    out = {}
    body = None
    for lo, hi, dx0, dx1, back, front in GripperABands:
        b = Box3(ax + dx0, G["XMax"] + dx1, ay0 - front, ay1 - back, PadBottomH + lo - dz, PadBottomH + hi)
        body = b if body is None else body.fuse(b)
    deps = ["Scan.Zs", "Scan.GripperABands", "Scan.PadBottomH", "Scan.PadAxisMachineY", "Head.XMax", "Head.ZMaxA"] + (
        [] if xrun else ["Head.YMax"])
    out["Gripper-A body (scan%s)" % tag] = (body.removeSplitter(), deps)
    (cx, cy, ch) = ColumnScan
    ox0, ox1 = Xc(cx[0]) - PadAxisX, Xc(cx[1]) - PadAxisX
    oy0, oy1 = cy[0] - ay1, cy[1] - ay1
    col = Box3(ox0, G["XMax"] + ox1, ay0 + oy0, ay1 + oy1, ch[0] - dz, ch[1])
    out["Z column (scan%s)" % tag] = (col, deps + ["Scan.Column", "Scan.PadAxisX", "Scan.Env.Column"])
    return out





def SweptChecks(st):
    """The scanned Gripper-A body and Z column sweeps against every other physical part. Hits on syringe, spin
    coater and control box parts are the keep-out gate's zones (to be regenerated from the measured machine, #349);
    storage parts count only above StorageCeiling, as in 18-00. The moving gantry is left out: it moves with the head in
    Y. Each sweep is classified on its own, so a firm hit is never hidden by a soft one on the same part."""
    rep = st.Rep
    rep("")
    rep("Swept volumes against every other subsystem: the scanned Gripper-A body and Z column (over X 0..XMax, Y_MIN "
        "as scanned and YMax toward the front, Z from the scan's Z down by ZMaxA; owed on Scan.Zs). The moving "
        "gantry is not checked here: it moves with the head in Y")
    sweeps = ScanSweeps(st)
    for n, (s, deps) in sweeps.items():
        M["Add"]("Keep_Swept_" + n.replace(" ", "_").replace("(", "").replace(")", "").replace(",", ""), "Head", s,
                 "volume", "MEAS", deps, "swept volume: " + n)
    ceiling = Box3(-1e4, 1e4, -1e4, 1e4, Sto.StorageCeiling, 1e4)
    gate, checked, bad = {}, 0, 0
    for it in st.Items:
        if (not it.Physical or it.Sub == "Head" or it.Name.startswith("Frame_gantry_")
                or it.Name == "Spin_lid_parked_scan"):
            continue
        shape = it.Shape
        if it.Sub == "Storage":
            if not it.Bb.ZMax > Sto.StorageCeiling:
                continue
            shape = it.Shape.common(ceiling)
        checked += 1
        hits = []
        for n, (s, deps) in sweeps.items():
            v, c = Common(s, shape)
            if v:
                hits.append((v, n, c.BoundBox, Relative(deps, it.Deps)))
        if not hits:
            continue
        if it.Name.startswith("Spin_lid"):
            v, n, cb, _ = max(hits, key=lambda h: h[0])
            rep.Rule("%s lies in a swept volume (%s; most: %s %.0f mm3 at %s): the head enters the bowl only with the "
                     "lid open (an operating rule until the lid becomes an obstacle, #302)"
                     % (it.Name, ", ".join(h[1] for h in hits), n, v, Fmt(cb)))
            continue
        if it.Sub in ("Syringe", "SpinCoater") or (it.Sub == "ControlBox" and it.Bb.ZMax <= E.Box["TopHeads"] + 1e-6):
            gate.setdefault(it.Sub, []).append(it.Name.split("_", 1)[1])
            continue
        bad += 1
        firm = [h for h in hits if not Firmness(h[3])]
        soft = [h for h in hits if Firmness(h[3])]
        for group in (firm, soft):
            if not group:
                continue
            v, n, cb, _ = max(group, key=lambda h: h[0])
            alld = []
            for h in group:
                alld += h[3]
            rep.Check(False, "%s lies in a swept volume (%s; most: %s %.0f mm3 at %s)"
                      % (it.Name, ", ".join(h[1] for h in group), n, v, Fmt(cb)), list(dict.fromkeys(alld)))
        if it.Name.startswith("Frame_left") and any(h[1].startswith("Gripper-B") for h in hits):
            rep.Info("Gripper-B (BRBody r %.1f) at X 0 reaches X %.1f; the scanned left inner face is at X %.1f. Open "
                     "question: whether X_MIN moves, and whether the gate keeps Gripper-B off X 0"
                     % (E.Head["BRBody"], -E.Head["BRBody"], FrameScan["LeftInnerX"]))
    for sub, names in sorted(gate.items()):
        rep.Info("%d %s part(s) meet a swept volume: the keep-out gate's zones, regenerated from the measured machine "
                 "in #349 (gate off until then): %s" % (len(names), sub, ", ".join(names)))
    rep.Info("%d part(s) checked against the swept volumes; %d meet them and are checked above" % (checked, bad))


def XRunChecks(st):
    """The head's X run at Y_MIN and the scan's Z (the first leg of the press path) against the syringe tower and the
    spin coater: the gap the shelf trim and the syringe slide open (head lead, 2026-12-05: about 1.2 as scanned,
    from the cloud). The scan boxes are coarser than the cloud, so an overlap here is OWED on the
    boxes; the least gap is listed for each part."""
    rep = st.Rep
    rep("")
    rep("The head's X run at Y_MIN at the scan's Z (Gripper-A and the Z column as scanned, over X 0..XMax) against the "
        "syringe tower and the spin coater")
    runs = ScanSweeps(st, xrun=True)
    for n, (s, deps) in runs.items():
        M["Add"]("Keep_Xrun_" + n.split(" (")[0].replace(" ", "_"), "Head", s, "volume", "MEAS", deps, "X run: " + n)
    for it in st.Items:
        if not it.Physical or it.Sub not in ("Syringe", "SpinCoater"):
            continue
        least = (1e9, "")
        for n, (s, deps) in runs.items():
            v, c = Common(s, it.Shape)
            if v:
                least = (0.0, n)
                rep.Check(False, "%s meets the %s: %.0f mm3 at %s (%.1f deep in Y)" % (
                    it.Name, n, v, Fmt(c.BoundBox), c.BoundBox.YLength), Relative(deps, it.Deps))
                continue
            try:
                dist = s.distToShape(it.Shape)[0]
            except Exception:
                continue
            if dist < least[0]:
                least = (dist, n)
        if 0.0 < least[0] < 50.0:
            rep.Info("%s clears the X run by %.1f (%s)" % (it.Name, least[0], least[1]))


def KeepIns(st):
    """{name: (solid, deps, skip)}: the storage keep-ins (not the payload zones the head visits), the control box with
    its panels and screw heads at its drawn place, and its ADR-0015 lift-out sweep. skip: subsystems not checked."""
    out = {}
    for n, (s, _) in st.Hd["StoKeep"].items():
        if n.startswith("Payload_"):
            continue
        out["storage keep-in " + n] = (s, ["StripLeftX"], ("Storage", "ControlBox", "Head", "Enclosure"))
    (box, _), (lift, _) = st.Enc["BoxAndSlide"]()
    out["control box (panels, screw heads)"] = (box, ["StripLeftX", "BoxY0", "Box"], ("ControlBox", "Storage", "Head",
                                                                               "Enclosure"))
    out["control box lift-out sweep (ADR-0015)"] = (lift, ["StripLeftX", "BoxY0", "Box"], ("ControlBox", "Storage",
                                                                                            "Head",
                                                                                     "Enclosure"))
    return out


def KeepInChecks(st):
    rep = st.Rep
    rep("")
    rep("Keep-ins against the scanned machine: the storage keep-ins (payload zones excluded), the control box at its "
        "drawn place and its lift-out sweep, against every physical part of another owner (the frame, the moving "
        "gantry, the syringe tower and the spin coater). The head against the storage keep-ins is the storage "
        "interface's check (CAD/15_storage_towers/15-01_*_checks.txt), on Gripper-B")
    keep = KeepIns(st)
    bad = 0
    for kn, (ks, kdeps, skip) in keep.items():
        for it in st.Items:
            if not it.Physical or it.Sub in skip:
                continue
            v, c = Common(ks, it.Shape)
            if v:
                bad += 1
                rep.Check(False, "%s meets the %s: %.0f mm3 at %s" % (it.Name, kn, v, Fmt(c.BoundBox)),
                          Relative(kdeps, it.Deps))
    rep.Info("%d keep-in overlap(s), each checked above" % bad)


def GantrySweepChecks(st, free):
    """The moving gantry (X beam, its left end, the X chain, the Y end plates and steppers) as scanned at Y_MIN, swept
    YMax toward the front, against the enclosure's free volume and the enclosure, storage and control box parts."""
    rep = st.Rep
    rep("")
    rep("The moving gantry as scanned at Y_MIN, swept %.0f toward the front (Y_MAX), against the enclosure's free "
        "volume and the enclosure, storage and control box parts" % st.Hd["G"]["YMax"])
    ymax = st.Hd["G"]["YMax"]
    moving = [it for it in st.Items if it.Name.startswith("Frame_gantry_")]
    others = [it for it in st.Items if it.Physical and it.Sub in ("Enclosure", "Storage", "ControlBox")]
    bad = 0
    for it in moving:
        b = it.Bb
        sw = Box3(b.XMin, b.XMax, b.YMin - ymax, b.YMax, b.ZMin, b.ZMax)
        deps = it.Deps + ["Head.YMax"]
        v, c = Common(sw, free)
        if v:
            bad += 1
            rep.Check(False, "%s swept over Y reaches outside the enclosure's free volume: %.0f mm3 at %s"
                      % (it.Name, v, Fmt(c.BoundBox)), Relative(deps, M["EnclosureD"] + ["TentWallClear",
                                                                                           "TentTopClear"]))
        for o in others:
            v, c = Common(sw, o.Shape)
            if v:
                bad += 1
                rep.Check(False, "%s swept over Y meets %s: %.0f mm3 at %s" % (it.Name, o.Name, v, Fmt(c.BoundBox)),
                          Relative(deps, o.Deps))
    rep.Info("%d gantry sweep hit(s), each checked above" % bad)


def EnclosureChecks(st, free):
    """18-00's EnclosureChecks, less the frame members and posts (the frame carries the enclosure; its scanned top
    faces read 1 to 2 proud of h 420) and the moving gantry (its Y sweep is checked above). The side 2040s stay, as in
    18-00."""
    rep = st.Rep
    rep("")
    rep("Every physical part inside the enclosure: the skin's inner faces below h %.0f, the tent film less %.0f "
        "(TentWallClear) and the roof less %.0f (TentTopClear) above it; the frame's members and posts and the moving "
        "gantry are left out (see above)" % (E.TopMemberTop, E.TentWallClear, E.TentTopClear))
    bad = 0
    for it in st.Items:
        if not it.Physical or it.Sub == "Enclosure":
            continue
        if it.Sub == "Frame" and "rail2040" not in it.Name:
            continue
        v, cs = Common(it.Shape, free)
        if v:
            bad += 1
            rep.Check(False, "%s reaches outside the enclosure's free volume: %.0f mm3 at %s" % (it.Name, v,
                                                                                               Fmt(cs.BoundBox)),
                      Relative(M["EnclosureD"] + ["TentWallClear", "TentTopClear"], it.Deps))
    rep.Info("%d part(s) reach outside the enclosure's free volume, each checked above" % bad)


def FreeVolumeOutside():
    """The world less the enclosure's free volume, as 18-00's EnclosureChecks builds it."""
    s = E.Skin
    low = Box3(s["InX"][0], s["InX"][1], s["InY"][0], s["InY"][1], s["H"][0], E.TopMemberTop)
    tx, ty = E.TentPlan["X"], E.TentPlan["Y"]
    c = E.TentWallClear
    high = Box3(tx[0] + c, tx[1] - c, ty[0] + c, ty[1] - c, E.TopMemberTop - 1, E.TentTopH - E.TentTopClear)
    return Box3(-3000, 3000, -3000, 3000, -3000, 3000).cut(low.fuse(high).removeSplitter())


# ------------------------------------------------------------------------------------------ scan vs interface
def GripperAReach():
    """The largest plan distance from the pad axis to a corner of the scanned Gripper-A bands 0..100."""
    return max(math.hypot(dx, dy) for _, _, dx0, dx1, back, front in GripperABands for dx in (dx0, dx1)
               for dy in (back, front))


def ColumnReach():
    """The largest plan distance from the pad axis to a corner of the scanned Z column box."""
    (cx, cy, _) = ColumnScan
    ay = E.MachineYToFrameY(PadAxisMachineY)
    return max(math.hypot(Xc(x) - PadAxisX, y - ay) for x in cx for y in cy)


def DiffTable(rep, Hd):
    """Every quantity the scan measures that an interface also states. A row whose values differ by more than 1 mm is
    a DIFF line; the rest are info lines. Interface values are read from their owners at run time."""
    fs, sp = FrameScan, SpinScan
    mb = E.MemberBands
    rows = [
        ("inner depth between the lower members", fs["InnerDepth"], E.InnerDepth, "InnerDepth"),
        ("front lower member top h", fs["Bands"]["front"]["lower"][1], mb["front"]["lower"][1],
         "MemberBands.front/back"),
        ("front middle member bottom h", fs["Bands"]["front"]["middle"][0], mb["front"]["middle"][0],
         "MemberBands.front/back"),
        ("front middle member top h", fs["Bands"]["front"]["middle"][1], mb["front"]["middle"][1],
         "MemberBands.front/back"),
        ("front top member top h", fs["Bands"]["front"]["top"][1], mb["front"]["top"][1], "MemberBands.front/back"),
        ("back lower member top h", fs["Bands"]["back"]["lower"][1], mb["back"]["lower"][1], "MemberBands.front/back"),
        ("back centre member top h", fs["Bands"]["back"]["center"][1], mb["back"]["center"][1],
         "MemberBands.front/back"),
        ("back top member top h", fs["Bands"]["back"]["top"][1], mb["back"]["top"][1], "MemberBands.front/back"),
        ("left side 2040 top h", fs["Rails"]["left"][1], E.SideRailBand[1], "SideRailH"),
        ("right side 2040 top h", fs["Rails"]["right"][1], E.SideRailBand[1], "SideRailH"),
        ("side 2040 front end Y", fs["Rails"]["left"][0][0], E.Frame["OuterY"][0], "SideRails"),
        ("side 2040 back end Y", fs["Rails"]["left"][0][1], E.Frame["OuterY"][1], "SideRails"),
        ("right inner face X (corrected)", fs["RightInnerX"], E.Frame["InnerX"][1], "RightInnerX"),
        ("chuck axis X (corrected)", sp["Axis"][0], E.Head["ChuckX"], "Head.ChuckX"),
        ("chuck axis Y", sp["Axis"][1], E.Head["ChuckFrameY"], "Head.ChuckY"),
        ("chuck top h (head interface)", sp["HubTop"], E.Head["ChuckTop"], "Head.ChuckTop"),
        ("chuck top h (owner's tape)", sp["HubTop"], E.ChuckTopOwner, "ChuckTopOwner"),
        ("spin coater module diameter", sp["ModuleD"], E.SpinModule["D"], "SpinModule"),
        ("spin coater module top h (scan medium)", sp["ModuleWallTop"], E.SpinModule["H"], "SpinModule"),
        ("basin rim h (scanned basin vs the 11-01 stacking)", sp["BasinRim"], E.BasinRimH, "BasinRimH"),
        ("basin outer diameter (scanned basin vs 11-01)", sp["BasinOutD"], E.BasinD, "BasinD"),
        ("lid parked centre X (corrected)", sp["LidCentre"][0], E.LidStowed["X"], "LidStowed"),
        ("lid parked centre Y", sp["LidCentre"][1], E.LidStowed["Y"], "LidStowed"),
        ("syringe tip h at B0", SyringeTip[2], E.Head["ChuckTop"] + E.Head["TipAboveChuckB0"], "Head.TipAboveChuckB0"),
        ("syringe axis X (corrected)", SyringeTip[0], E.SyringeAxisX, "SyringeAxisX"),
        ("syringe axis X against the head interface's chuck", SyringeTip[0], E.Head["ChuckX"], "Head.ChuckX"),
        ("syringe axis Y against the head interface's chuck", SyringeTip[1], E.Head["ChuckFrameY"], "Head.ChuckY"),
        ("syringe tower top h (B block)", TowerTop, E.SyringeTowerTop, "SyringeTowerTop"),
        ("syringe tower top h against the head interface's chain", TowerTop, E.Head["SyringeTopB0"],
         "Head.SyringeTopB0"),
        ("syringe tip to the tower top", TowerTop - SyringeTip[2], E.Head["BlockTopAboveTip"], "Head.BlockTopAboveTip"),
        ("syringe tower left X above h 425 (corrected)", Xc(TowerX[0]), E.Head["SyringeX"][0], "Head.ShelfV"),
        ("syringe tower right X above h 425 (corrected)", Xc(TowerX[1]), E.Head["SyringeX"][1], "Head.ShelfV"),
        ("shelf rear end behind the tip axis", ShelfRearY - SyringeTip[1], -E.Head["ShelfU"][0], "Head.ShelfU"),
        ("Gripper-A reach from the pad axis, bands 0..100", GripperAReach(), E.Head["AR"], "Head.AR"),
        ("Z column reach from the pad axis (plan)", ColumnReach(), E.Head["MastR"], "Head.MastR"),
        ("Z column top h (at the scan's Z)", ColumnScan[2][1], E.Head["MastTop"], "Head.MastTop"),
        ("left Y stepper overhang (corrected)", Xc(-101.6) - Xc(-157.2), E.YStepperOverhang, "YStepperOverhang"),
        ("right Y stepper overhang (corrected, low confidence)", Xc(984.6) - Xc(903.3), E.YStepperOverhang,
         "YStepperOverhang"),
        ("Y end plate lowest h", min(g[3][0] for g in GantryScan if g[0].startswith("Yplate")),
         E.YStepperZone["H"][0], "YStepperZone"),
        ("Y end plate back end Y (at Y_MIN)", max(g[2][1] for g in GantryScan if g[0].startswith("Yplate")),
         E.YStepperZone["Y"][1], "YStepperZone"),
        ("head axis Y at Y_MIN", E.MachineYToFrameY(PadAxisMachineY), E.ReachBack,
         "ReachBack (tools/stowage_interface.py Machine)"),
    ]
    rep("")
    rep("Scan against the interfaces: every quantity both state, scan minus interface (mm). The scan's outer faces "
        "read about 1.5 proud (report, Mesh quality note), so a top face up to about +1.5 may be the mesh. DIFF: more "
        "than 1 mm apart")
    rep("  %-54s %9s %9s %8s  %s" % ("quantity", "scan", "interface", "diff", "interface value (tag)"))
    table = []
    for label, scan, iface, name in rows:
        try:
            tag = TagOf(name)
        except KeyError:
            tag = "not tagged"
        d = scan - iface
        line = "%-54s %9.1f %9.1f %+8.1f  %s (%s)" % (label, scan, iface, d, name, tag)
        table.append((label, scan, iface, d, name, tag))
        if abs(d) > 1.0:
            rep.Diff(line)
        else:
            rep.Info(line)
    for label, scan in (("left side middle member h", fs["SideMiddle"]["left"]),
                        ("right side middle member h", fs["SideMiddle"]["right"])):
        rep.Diff("%-54s %9s %9s %8s  %s" % (label, "%.1f..%.1f" % scan, "none", "present",
                                              "MemberBands.left/right (%s)" % TagOf("MemberBands.left/right")))
        table.append((label, "%.1f..%.1f" % scan, "none", "present", "MemberBands.left/right",
                      TagOf("MemberBands.left/right")))
    rep.Info("the scanned basin is not the 11-01 part (the report: inner rim d %.1f, the 11-01 STEP is 252 x 85); the "
             "planned state draws 11-01" % sp["BasinInD"])
    rep.Info("the X beam (top h %.1f) and the X chain (up to h %.1f) stay under GantryTallTop %.0f (ASSUMED)"
             % (GantryScan[0][3][1], GantryScan[2][3][1], E.GantryTallTop))
    return table


# ------------------------------------------------------------------------------------------ build and report
def Setup():
    Enc = M["LoadGenerator"]("build_enclosure_interface.py")
    Hd = Enc["LoadGenerator"]("build_head_interface.py")
    known = {n for n, _, _, _ in E.Inputs}
    for name, value, tag, note in Hd["Inputs"]:
        if "Head." + name not in known:
            Extra["Head." + name] = (M["_HeadTagMap"].get(tag, "ASSUMED"),
                                     "tools/build_head_interface.py G[%r] (%s): %s" % (name, tag, note))
    S_ = Hd["Sto"]
    parts, c = S_["Build"](S_["MaskP"])
    bare = max(parts[n].BoundBox.ZMax for n in ("Mask", "MaskBall1", "MaskBall2", "MaskBall3", "EarMagnet1",
                                                 "EarMagnet2", "EarMagnet3") if n in parts)
    d = S_["Layout"](c, bare)
    Hd["Layout"] = d
    Hd["HeadSweptByEnc"] = Enc["HeadSwept"](Hd)
    Hd["StoKeep"] = Enc["StorageKeepIns"]()
    return Enc, Hd, d


def Put(name, sub, shape, kind, geo, deps, group="", look=0, note="", show=True, mesh=None):
    """18-00's Add with what the planned state needs on top: the motion group, the transparency, whether the part is drawn,
    and the name of the shared mesh of a repeated part."""
    it = Add(name, sub, shape, kind, geo, deps, note)
    it.Group, it.Look, it.Mesh = group, look, mesh
    it.Show = show and kind != "volume"
    return it


def BuildTowerParts(st):
    """The storage tower: the X1 concept."""
    Parts.BuildTower(Put)
    st.Notes = ["storage tower: %s, a concept, not built" % Parts.TowerFile]
    st.HeadPlaces = Parts.TowerHeadPlaces()
    return Parts.TowerMotions()


def BoxNotes():
    """Which control box this is, and what a later rebuild changes."""
    return ["control box: %s without its zone volumes. A block of the old supply's size stands for the bare 24 V board and its "
            "cover (issue 581). The air path and the fans of issue 571 (PR #578) and the mains inlet are not drawn; the box's "
            "own model follows in issue 548" % M["InputFiles"]["ControlBox"][0],
            "a rebuild follows after PR #578 is merged (it also narrows the enclosure's collar at the box's right side) and "
            "after the readings of issue 583 are in"]


def BuildPlannedBox(Enc):
    """The control box against the right members, its zone volumes left out, the bare 24 V board as a block."""
    before = len(M["Items"])
    out = M["BuildControlBox"](Enc)
    keep = []
    for it in M["Items"][before:]:
        name = it.Name[4:] if it.Name.startswith("Box_") else it.Name
        it.Group, it.Mesh, it.Look = "", None, 0
        if " zone" in name:
            continue
        if it.Kind != "volume":
            it.Deps = list(dict.fromkeys(it.Deps + ["Parts.StripLeft"]))
            if name.startswith(("Lower side", "Lower front", "Lower back", "Upper side", "Upper front", "Upper back", "Top")):
                it.Look = 78
            if name.startswith("24 V PSU"):
                it.Name = "Box_24 V supply board under a printed cover (issue 581, size not known)"
                it.Kind, it.Geo, it.Tag = "placeholder", "ASSUMED", "ASSUMED"
                it.Deps.append("Parts.SupplyCover")
                it.Note = "the supply stays a bare board; a plain block of its old case's size stands for board and cover"
        keep.append(it)
    M["Items"][before:] = keep
    return out


def BuildPlanned(st, Enc, Hd):
    """The planned machine with recognizable parts (tools/machine_parts.py), each in its motion group."""
    tip = (Planned["ChuckX"], SyringeTip[1] - Planned["SyringeSlide"], SyringeTip[2])
    chuck = PlanChuck()
    Parts.BuildFrame(Put, E, FrameScan)
    Parts.BuildGantry(Put, E, Xc, FrameScan)
    if not Parts.BuildHead(Put):
        st.Missing.append(("Head", Parts.HeadFile))
    Parts.BuildSyringe(Put, tip, SyringeTip[0], M)
    path, rel, solids = M["Input"]("TipCap")
    G = Hd["G"]
    rot = -90.0 if (G["USign"] > 0) == bool(G["YZeroAtBack"]) else 90.0
    Parts.BuildTipCap(Put, tip, solids, rel, rot)
    _, brel, bsolids = M["Input"]("Basin")
    _, drel, dsolids = M["Input"]("Diffuser")
    arm, lean = Parts.BuildSpinCoater(Put, chuck, SpinScan, [(brel, s) for _, s in bsolids],
                                      [(drel, n, s) for n, s in dsolids], E.MemberBands["back"], FrameScan["LeftInnerX"])
    st.Spin = dict(Axis=chuck, Arm=arm, Lean=lean)
    st.Cap = (rel, rot, tip)
    st.Motions = Parts.MotionTable(chuck, tip, G)
    st.Motions.update(BuildTowerParts(st))
    st.Box = BuildPlannedBox(Enc)
    st.Notes += BoxNotes()
    before = len(M["Items"])
    M["BuildEnclosure"](Enc)
    for it in M["Items"][before:]:
        it.Group, it.Mesh, it.Look = "", None, 88
    if os.environ.get("RMR_ROUTES") == "1":
        import machine_routes as Routes
        Routes.AddTo(Put, M, st)


def Overrides():
    """What this run replaces, for the reports."""
    out = ["the storage strip's left edge is taken at X %.0f in this assembly, not at the storage interface's value"
           % StripLeftPlanned]
    if InputDir:
        names = sorted(n for n in os.listdir(InputDir) if n.split(".")[0] in M["InputFiles"])
        out.append("input files replaced through RMR_ASSEMBLY_IN: %s" % (", ".join(names) or "none"))
    return out


def PlannedChecks(st):
    """The planned state's checks (tools/machine_checks.py) and the list of its clashes as JSON."""
    Use(st)
    rep = st.Rep
    rep("")
    rep("=" * 100)
    rep("State: %s" % st.Title)
    rep("=" * 100)
    for key, text, color, _ in M["Subsystems"]:
        n = sum(1 for it in st.Items if it.Sub == key and it.Kind != "volume")
        if n:
            rep("  %-11s %s %3d parts" % (key, color, n))
    for note in st.Notes + Overrides():
        rep("  " + note)
    for key, what in st.Missing:
        rep.Check(False, "input %s missing: %s" % (key, what))
    rows, teams = Checks.Run(st, M, E, st.Spin["Axis"], FreeVolumeOutside(), M["EnclosureD"] + ["TentWallClear", "TentTopClear"],
                      Sections)
    rep("")
    rep("State %s: %d check(s) failed, %d owed, %d operating-rule conflict(s)" % (st.Key, rep.Bad, rep.Owed, rep.Rules))
    path = os.path.join(OutDir, "%s_planned_%s.json" % (Stem, "clashes" if len(Sections) == 8 else "_".join(Sections)))
    with open(path, "w", encoding="ascii", newline="\n") as f:
        json.dump(dict(summary=teams, clashes=rows, lines=rep.Lines), f, indent=1)
    return path


def BuildState(st, Enc, Hd, d):
    st.Enc, st.Hd = Enc, Hd
    Use(st)
    if st.Key == "planned":
        BuildPlanned(st, Enc, Hd)
        return
    BuildFrame(st)
    BuildHead(st)
    BuildSyringe(st)
    st.Spin = BuildSpinCoater(st)


# What each subsystem holds here (18-00's own descriptions name the Gripper-B envelope and the tip cap, which the
# as-scanned state does not draw)
SubText = dict(
    Frame="gantry frame and the moving gantry (X beam, its left end, X chain, Y end plates and steppers)",
    Head="Gripper-A and the Z column as scanned (Gripper-B's envelope: a hidden volume)",
    Syringe="syringe tower (scan boxes)",
    SpinCoater="spin coater module, hub, basin and lid",
)


def ReportState(st):
    rep = st.Rep
    Use(st)
    rep("")
    rep("=" * 100)
    rep("State: %s" % st.Title)
    rep("=" * 100)
    for key, text, color, _ in M["Subsystems"]:
        its = [it for it in st.Items if it.Sub == key and it.Kind != "volume"]
        if its:
            rep("  %-11s %s %3d solids  %s" % (key, color, len(its), SubText.get(key, text)))
    for key, what in st.Missing:
        rep.Check(False, "input %s missing: %s" % (key, what))
    rep("  head pose drawn: Gripper-A as scanned, pad axis X %.1f, Y %.2f (machine Y %.1f), pad bottom h %.1f at the "
        "scan's Z" % (PadAxisX, E.MachineYToFrameY(PadAxisMachineY), PadAxisMachineY, PadBottomH))
    M["PairChecks"](rep)
    SweptChecks(st)
    XRunChecks(st)
    KeepInChecks(st)
    free = FreeVolumeOutside()
    GantrySweepChecks(st, free)
    EnclosureChecks(st, free)
    rep("")
    rep("Owed checks of this state by the soft value they rest on")
    count = {}
    for _, soft in rep.OwedList:
        for s in soft:
            count[s] = count.get(s, 0) + 1
    for s, n in sorted(count.items(), key=lambda kv: -kv[1]):
        rep("  %3d  %s" % (n, s))
    rep("")
    rep("State %s: %d check(s) failed, %d owed, %d difference(s) between sources, %d operating-rule conflict(s)"
        % (st.Key, rep.Bad, rep.Owed, rep.Diffs, rep.Rules))


def Rgb(h):
    return tuple(int(h[k:k + 2], 16) / 255.0 for k in (1, 3, 5))


def WriteScene(st):
    """The planned state's meshes and manifest for tools/render_meshes.py; a repeated part's mesh is written once."""
    import cad_mesh
    color = {k: c for k, _, c, _ in M["Subsystems"]}
    w = cad_mesh.MeshWriter(SceneDir)
    for k, it in enumerate(st.Items):
        if it.Kind == "volume":
            continue
        key = w.Mesh(it.Mesh or "p%04d" % k, it.Shape)
        if key is None:
            continue
        w.Add(it.Name, key, color[it.Sub], it.Look, it.Show, it.Look < 80, matrix=cad_mesh.MatrixOf(it.Shape.Placement),
              props=dict(Subsystem=it.Sub, Group=it.Group, Provenance=it.Tag, Kind=it.Kind, Note=it.Note))
    return w.Save(dict(motions=st.Motions, pose=Parts.Pose))


def WriteMotions(st):
    """The motion table as JSON: the pose drawn, each group's axis or pivot, travel, home and members."""
    groups = {}
    for it in st.Items:
        if getattr(it, "Group", ""):
            groups.setdefault(it.Group, []).append(it.Name)
    table = dict(frame="X = machine X, Y from the front lower member's inner face toward the back, h above the bench; mm and deg",
                 pose=Parts.Pose, groups={})
    for g, names in groups.items():
        row = st.Motions.get(g) or (st.Motions.get("Mask_") if g.startswith("Mask_") else None)
        if row is None:
            st.Rep.Check(False, "motion group %s has no row in the motion table" % g)
            row = {}
        table["groups"][g] = dict(row, parts=names)
    for g in st.Motions:
        if g not in groups and not g.endswith("_"):
            st.Rep.Check(False, "motion table row %s has no part" % g)
    os.makedirs(OutDir, exist_ok=True)
    path = os.path.join(OutDir, Stem + "_planned_motions.json")
    with open(path, "w", encoding="ascii", newline="\n") as f:
        json.dump(table, f, indent=1)
    return path


def WriteModel(states):
    os.makedirs(OutDir, exist_ok=True)
    doc = FreeCAD.newDocument(DocName)
    color = {k: c for k, _, c, _ in M["Subsystems"]}
    transp = {k: t for k, _, _, t in M["Subsystems"]}
    byState = {}
    for st in states:
        top = doc.addObject("App::DocumentObjectGroup", "State_" + st.Key)
        top.Label = "%s: %s" % (st.Key, st.Title)
        groups = {}
        for key, text, _, _ in M["Subsystems"]:
            g = doc.addObject("App::DocumentObjectGroup", "G")
            g.Label = "%s %s" % (st.Key, key)
            top.addObject(g)
            groups[key] = g
        vg = doc.addObject("App::DocumentObjectGroup", "G")
        vg.Label = "%s volumes (checks only, not in the STEP)" % st.Key
        top.addObject(vg)
        objs, stepObjs = [], []
        for it in st.Items:
            o = doc.addObject("Part::Feature", "Obj")
            o.Label = "%s %s" % ("AS" if st.Key == "scanned" else "PL", it.Name)
            o.Shape = it.Shape
            for prop, val in (("State", st.Key), ("Subsystem", it.Sub), ("Provenance", it.Tag),
                              ("ShapeSource", it.Geo), ("PlaceSource", it.PlaceTag), ("Kind", it.Kind),
                              ("Note", it.Note), ("RestsOn", ", ".join("%s %s" % (dd, TagOf(dd)) for dd in it.Deps))):
                o.addProperty("App::PropertyString", prop, "AsbuiltAssembly")
                setattr(o, prop, val)
            (vg if it.Kind == "volume" else groups[it.Sub]).addObject(o)
            objs.append((it, o))
            if it.Step:
                stepObjs.append(o)
        byState[st.Key] = (objs, stepObjs, top)
    doc.recompute()
    if FreeCAD.GuiUp:
        for key, (objs, _, _) in byState.items():
            for it, o in objs:
                vo = o.ViewObject
                vo.ShapeColor = Rgb(color[it.Sub])
                vo.Transparency = M["VolTransp"] if it.Kind == "volume" else transp[it.Sub]
                vo.Visibility = it.Show
    for key, name in (("scanned", "_assembly.step"), ("planned", "_planned_assembly.step")):
        if key in byState:
            Import.export(byState[key][1], os.path.join(OutDir, Stem + name))
    if FreeCAD.GuiUp:
        SaveViews(doc, byState)
    doc.saveAs(os.path.join(OutDir, Stem + ".FCStd"))
    FreeCAD.closeDocument(doc.Name)


def SaveViews(doc, byState):
    import FreeCADGui as Gui
    Gui.setActiveDocument(doc.Name)
    view = Gui.getDocument(doc.Name).activeView()
    view.setCameraType("Orthographic")
    for key, tag in (("scanned", "asscanned"), ("planned", "planned")):
        if key not in byState:
            continue
        for k2, (objs, _, _) in byState.items():
            for it, o in objs:
                o.ViewObject.Visibility = (k2 == key) and it.Show
        for name, fn in (("iso", view.viewIsometric), ("front", view.viewFront), ("top", view.viewTop),
                         ("right", view.viewRight)):
            fn()
            view.fitAll()
            Gui.updateGui()
            view.saveImage(os.path.join(OutDir, "%s_%s_view_%s.png" % (Stem, tag, name)), 1800, 1200, "White")
    for k2, (objs, _, _) in byState.items():
        for it, o in objs:
            o.ViewObject.Visibility = (k2 == "planned") and it.Show


def Main():
    Enc, Hd, d = Setup()
    head = M["Report"]()
    head("As-built machine assembly (issue 406) %s: checks" % Version)
    head("Frame: X = machine X, Y from the front lower member's inner face toward the back (machine Y = %.4f - Y), h "
         "above the bench; the interfaces' shared frame, as 18-00" % E.ReachBack)
    head("Tags: MEAS measured (the scan's values are MEAS with their report section), CAD from another generator, "
         "INTERFACE chosen (the owner's approved moves are INTERFACE), DERIV derived, PROVISIONAL agreed with a lead, "
         "PHOTO photo estimate, ASSUMED not measured. A clash rests on the values that place one part and not the "
         "other; it reads OWED when one of those is PROVISIONAL, PHOTO or ASSUMED, FAIL otherwise. A part drawn as the "
         "box of its scan points rests on Scan.Env.<part> (ASSUMED). DIFF: two sources disagree. RULE: a clash an "
         "operating rule avoids")
    head("")
    for text in Overrides():
        head("Note: " + text)
    head("Scan inputs (local, never in the repo): %s; %s" % (ScanReport, ScanCloud))
    head("Not modelled: the dismantled filter-feed pole in the box space and the tripod light (clutter, owner "
         "2026-12-05), loose bench items, hanging cables, the room. The Z carriage between the head's band 100 and the "
         "Z column's bottom (h %.0f..%.0f) is not separated from the X beam in the scan and is not drawn"
         % (PadBottomH + 100.0, ColumnScan[2][0]))
    head("")
    M["Sources"](head, ["tools/enclosure_interface.py", "tools/build_enclosure_interface.py",
                        "tools/stowage_interface.py", "tools/build_head_interface.py", "tools/build_mask_stowage.py",
                        "tools/draw_wiring.py", "tools/build_machine_assembly.py", "tools/build_asbuilt_assembly.py",
                        "tools/machine_parts.py", "tools/machine_checks.py", Parts.HeadFile, Parts.CameraFile,
                        Parts.TowerFile, Parts.ClampFile, Parts.WedgeFile] +
              [r for k in M["InputFiles"] for r in M["InputFiles"][k]
               if os.path.exists(os.path.join(Root, *r.split("/")))])
    DiffTable(head, Hd)

    states = [State("scanned", "as scanned on 2026-12-05 (scanned parts only; keep-ins of the parts not built yet)"),
              State("planned", "the planned machine: approved moves, every part with CAD, plain shapes for the rest")]
    states = [st for st in states if st.Key in StateKeys]
    for st in states:
        BuildState(st, Enc, Hd, d)
        if st.Key == "planned":
            print("wrote %s" % WriteMotions(st))
            if SceneDir:
                print("wrote %s" % WriteScene(st))
    if not RunChecks:
        for st in states:
            print("%s: %d parts, %d failed" % (st.Key, len(st.Items), st.Rep.Bad))
            print("\n".join(st.Rep.Lines))
        failed = sum(st.Rep.Bad for st in states)
        if os.environ.get("RMR_CHECKS") == "model":
            WriteModel(states)
            print("wrote %s" % OutDir)
        if failed:
            sys.exit(1)
        return
    if len(Sections) < 8:
        for st in states:
            if st.Key == "planned":
                print("wrote %s" % PlannedChecks(st))
        if any(st.Rep.Bad for st in states):
            sys.exit(1)
        return
    for st in states:
        if st.Key == "planned":
            PlannedChecks(st)
        else:
            ReportState(st)

    tail = M["Report"]()
    tail("")
    tail("Values this assembly rests on beyond tools/enclosure_interface.py's inputs")
    used = {dd for st in states for it in st.Items for dd in it.Deps if dd in Extra}
    for name in sorted(used):
        tail("  %-34s %-10s %s" % (name, Extra[name][0], Extra[name][1]))
    tail("")
    tail("Owed measurements this assembly adds to the enclosure interface's list")
    tail("  - H: the Gripper-A pad bottom above the bench at Z0 (gives Scan.Zs; every scanned head sweep rests on it)")
    tail("  - the spin coater module's top h (SpinModule H %.1f by tape, the scan about %.0f) and how 11-01 seats on "
         "it" % (E.SpinModule["H"], SpinScan["ModuleWallTop"]))
    tail("  - the lid's hinge joint, servo linkage and weight (issue 540); what sticks out under its lower plate (issue 579)")
    tail("  - the Z module by calipers: width, depth, its place against the head axis, its bottom end (issue 542)")
    tail("  - the gantry's back stop, known to about 5 (the right-rear press leaves 0.5 of rear travel), and the depth and "
         "overhang of the Z module's lower end plate (issue 583)")
    tail("  - the right ends of the two bars under the spin coater (issue 583)")
    tail("  - the right Y stepper and the right side 2040's back end (occluded or cluttered in the scan)")
    tail("  - the inner depth by tape at both ends of the box (the scan cannot settle 1 mm: 461.6 raw, 457.4 if Y "
         "reads long as X does)")
    bad = sum(st.Rep.Bad for st in states) + head.Bad
    tail("")
    tail("Total: %d check(s) failed, %d owed, %d difference(s) between sources, %d operating-rule conflict(s) (%s)"
         % (bad, sum(st.Rep.Owed for st in states) + head.Owed, sum(st.Rep.Diffs for st in states) + head.Diffs,
            sum(st.Rep.Rules for st in states),
            "; ".join("%s: %d failed, %d owed" % (st.Key, st.Rep.Bad, st.Rep.Owed) for st in states)))
    lines = head.Lines + [line for st in states for line in st.Rep.Lines] + tail.Lines
    os.makedirs(OutDir, exist_ok=True)
    text = "\n".join(lines) + "\n"
    open(os.path.join(OutDir, Stem + "_checks.txt"), "w", encoding="ascii", errors="replace", newline="\n").write(text)
    print(text)
    WriteModel(states)
    print("wrote %s" % OutDir)
    if bad:
        sys.exit(1)


Main()
