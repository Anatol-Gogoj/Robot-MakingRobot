# Exports Gripper-B's head as one STEP that opens without unzipping (issue 590), and the meshes for its picture.
#
# Source: CAD/20_gripper_b/R210_redesign/09_head_proposal/HeadProposal_LobeHold.FCStd, Wonjin Kim's RMR 210 head v33 with the lobe
# ring, the arc feet and the cast press pad. The script takes the head's parts where they stand in that model and leaves
# out the mask with its cartridge and the parts that the lobe ring and the feet replace. One part is exchanged: the lobe
# ring is the resin print of 2-05P (sla_ring/), turned from its print frame into the head's frame and checked against
# the PETG ring of the model. The model draws the cast pad solid, through the base it is cast on: the base is cut out of
# the pad here. Nothing else is moved or changed.
#
# Run with FreeCAD's console, never in the GUI:  freecadcmd tools/export_gripper_b.py
# Writes CAD/20_gripper_b/20-00_Gripper_B_head_v01_assembly.step, only when every check passes. The date in the STEP
# header is fixed (HeaderDate), so a rerun gives the same file.
#
# The picture, off screen: set RMR_MESH_OUT to a folder outside the repo, run this script, then
#   python tools/render_meshes.py views <RMR_MESH_OUT>/scene.json --views iso --out <prefix>
# and copy <prefix>_view_iso.png to CAD/20_gripper_b/20-00_Gripper_B_head_v01_view.png.
#
# Frame: the head's axis is Z, z = 0 at the ring's face, up is +Z. Units mm.

import os
import re
import sys
import tempfile

import FreeCAD
import Import
import Part

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)
sys.modules.pop("cad_mesh", None)
import cad_mesh as C

V = FreeCAD.Vector
Repo = os.path.dirname(Here)
Proposal = os.path.join(Repo, "CAD", "20_gripper_b", "R210_redesign", "09_head_proposal")
HeadModel = os.path.join(Proposal, "HeadProposal_LobeHold.FCStd")
RingPrint = os.path.join(Proposal, "sla_ring",
                         "2-05P_Ring_v27_lobes_lead-in_trim0_KC2fill_D6.16_R1_1pcs_SLA_ClearV5.step")
OutStep = os.path.join(Repo, "CAD", "20_gripper_b", "20-00_Gripper_B_head_v01_assembly.step")
HeaderDate = "2026-12-23T00:00:00"
HeadName = "Gripper_B_head_v33_lobe_ring_cast_pad"

RingInModel = "Ring_proposal"
PadParts = {"Pad_Ecoflex": "Cast_pad_Ecoflex_00-10", "Pad_base_v04": "Pad_base_v04"}
# Groups of the head model that are not part of this head as it is planned.
LeftOut = {"RMR_mask_and_cartridge", "Wonjin_v33_replaced_by_the_feet", "Wonjin_v33_ring_original"}
# Groups of the head model and the name each gets in the STEP. The pad's two parts get a group of their own.
Groups = {"Proposal_ring_and_feet": "Lobe_ring_and_feet", "Wonjin_v33_head": "Head",
          "Wonjin_v33_pusher_drive": "Pusher_drive"}
PadGroup = "Press_pad"

# Paul Tol's bright colors for the picture; the first match on the part's name wins.
Colors = [(r"^Ring_", "#66CCEE"), (r"^Foot_", "#CCBB44"), (r"^Cast_pad", "#EE6677"), (r"^Leg_", "#AA3377"),
          (r"^Body$", "#4477AA"), (r"^(Rack|Carriage|Piston|Rod)_", "#228833"), (r"", "#BBBBBB")]


def Require(ok, message):
    if not ok:
        raise RuntimeError("export_gripper_b: " + message)


def HeadRing(modelRing):
    """The resin ring in the head's frame. The print lies on its back, turned 180 deg about X."""
    ring = Part.read(RingPrint)
    ring.translate(V(0, 0, -modelRing.BoundBox.ZMax))
    ring.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    a, b = ring.BoundBox, modelRing.BoundBox
    Require(abs(a.ZMin - b.ZMin) < 1e-3 and abs(a.ZMax - b.ZMax) < 1e-3, "the resin ring's height does not match")
    common, larger = ring.common(modelRing).Volume, max(ring.Volume, modelRing.Volume)
    Require(common > 0.96 * larger, "the resin ring does not lie on the model's ring (%.1f %%)" % (100 * common / larger))
    print("  resin ring on the model's ring: %.2f %% of the volume in common" % (100 * common / larger))
    return ring


def CutPad(pad, base):
    """The cast pad without the volume of the base inside it, as one solid."""
    overlap, cut = pad.common(base).Volume, pad.cut(base)
    Require(len(cut.Solids) == 1, "the pad without its base is %d solids" % len(cut.Solids))
    Require(abs(cut.Volume - (pad.Volume - overlap)) < 1e-4 * pad.Volume, "the cut of the pad failed")
    print("  cast pad: %.1f cm3 drawn, %.1f cm3 of it inside the base, %.1f cm3 kept" % (
        pad.Volume / 1000, overlap / 1000, cut.Volume / 1000))
    return cut.Solids[0]


def ReadHead():
    """[(group, name, shape)] of the head, in the head's frame."""
    doc = FreeCAD.openDocument(HeadModel, True)
    groups = [o for o in doc.Objects if o.isDerivedFrom("App::DocumentObjectGroup")]
    names = {g.Name for g in groups}
    Require(names == LeftOut | set(Groups), "the head model's groups changed: %s" % sorted(names))
    grouped = {o.Name for g in groups for o in g.Group}
    loose = [o.Name for o in doc.Objects if o.isDerivedFrom("Part::Feature") and o.Name not in grouped]
    Require(not loose, "parts outside every group: %s" % loose)
    parts = []
    for g in groups:
        if g.Name in LeftOut:
            continue
        for o in g.Group:
            shape = o.Shape.copy()
            Require(shape.Solids, "%s holds no solid" % o.Name)
            if o.Name == RingInModel:
                parts.append((Groups[g.Name], "Ring_2-05P_Clear_V5", HeadRing(shape)))
            elif o.Name in PadParts:
                parts.append((PadGroup, PadParts[o.Name], shape))
            else:
                parts.append((Groups[g.Name], o.Name, shape))
    Require({n for _, n, _ in parts} >= set(PadParts.values()) | {"Ring_2-05P_Clear_V5"}, "the ring or the pad is missing")
    base = next(s for _, n, s in parts if n == PadParts["Pad_base_v04"])
    parts = [(g, n, CutPad(s, base) if n == PadParts["Pad_Ecoflex"] else s) for g, n, s in parts]
    FreeCAD.closeDocument(doc.Name)
    return parts


def WriteStep(parts):
    doc = FreeCAD.newDocument("GripperB")
    top = doc.addObject("App::Part", HeadName)
    top.Label = HeadName
    made = {}
    for group, name, shape in parts:
        if group not in made:
            made[group] = doc.addObject("App::Part", group)
            made[group].Label = group
            top.addObject(made[group])
        o = doc.addObject("Part::Feature", "P_" + C.SafeKey(name).replace(".", "_").replace("-", "_"))
        o.Label = name
        o.Shape = shape
        made[group].addObject(o)
    doc.recompute()
    folder = tempfile.mkdtemp(prefix="gripper_b_")
    raw = os.path.join(folder, "head.step")
    Import.export([top], raw)
    with open(raw, newline="") as f:
        text = f.read()
    text, n = re.subn(r"(FILE_NAME\('[^']*',')[^']*'", lambda m: m.group(1) + HeaderDate + "'", text, count=1)
    Require(n == 1, "no FILE_NAME in the STEP header")
    with open(raw, "w", newline="\n") as f:
        f.write(text.replace("\r\n", "\n"))
    return raw


def CheckStep(path, parts):
    back = Part.read(path)
    solids = sum(len(s.Solids) for _, _, s in parts)
    volume = sum(s.Volume for _, _, s in parts)
    Require(len(back.Solids) == solids, "%d solids in the STEP, %d in the model" % (len(back.Solids), solids))
    Require(abs(back.Volume - volume) < 1e-4 * volume, "the STEP's volume differs from the model's")
    a, b = back.BoundBox, Part.makeCompound([s for _, _, s in parts]).BoundBox
    Require(all(abs(getattr(a, k) - getattr(b, k)) < 0.01 for k in ("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax")),
            "the STEP's bounding box differs from the model's")
    print("  read back: %d parts, %d solids, %.1f cm3, %.1f x %.1f x %.1f mm" % (
        len(parts), solids, back.Volume / 1000, a.XLength, a.YLength, a.ZLength))


def WriteMeshes(parts, folder):
    w = C.MeshWriter(folder)
    for group, name, shape in parts:
        color = next(c for rx, c in Colors if re.search(rx, name))
        w.Add(name, w.Mesh(name, shape), color=color, props=dict(Group=group))
    print("  meshes: " + w.Save(dict(sourceFile=os.path.basename(OutStep))))


def Main():
    C.LowPriority()
    parts = ReadHead()
    raw = WriteStep(parts)
    CheckStep(raw, parts)
    os.makedirs(os.path.dirname(OutStep), exist_ok=True)
    with open(raw, "rb") as f, open(OutStep, "wb") as g:
        g.write(f.read())
    os.remove(raw)
    os.rmdir(os.path.dirname(raw))
    print("  wrote %s, %.1f MB" % (os.path.relpath(OutStep, Repo), os.path.getsize(OutStep) / 1e6))
    if os.environ.get("RMR_MESH_OUT"):
        WriteMeshes(parts, os.environ["RMR_MESH_OUT"])
    print("export_gripper_b: done")


Main()
