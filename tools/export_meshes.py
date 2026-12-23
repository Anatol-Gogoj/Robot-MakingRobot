# Exports a STEP or FCStd as meshes for the off-screen renderer (issue 560): one PLY per part, its edges, and scene.json
# with each part's color, transparency, visibility, placement and string properties (format: tools/cad_mesh.py).
# Run with freecadcmd, never in the GUI:
#
#   set RMR_MESH_IN=CAD/18_machine_assembly/18-00_Machine_assembly_v01.FCStd
#   set RMR_MESH_OUT=<a folder outside the repo>
#   freecadcmd tools/export_meshes.py
#
# Optional:
#   RMR_MESH_COLORS      JSON (or a JSON file): [[regex on the label, "#RRGGBB", transparency], ...]; the first match
#                        wins and overrides the file's own color. A STEP read headless has no colors, so its parts take
#                        these rules, else Paul Tol's bright colors in turn.
#   RMR_MESH_HIDDEN=1    also export parts the FCStd hides (written with "visible": false).
#   RMR_MESH_DEVIATION   view deviation in percent of each part's size, as FreeCAD's (default 0.5).
#
# Links (App::Link) take the linked part's color when they have none, and its placement only with LinkTransform. A link's
# Scale and link arrays (ElementCount) are not handled: such a part is drawn once, unscaled.
#
# Then render: python tools/render_meshes.py views <RMR_MESH_OUT>/scene.json --out <prefix>

import json
import os
import re
import sys
import time

import FreeCAD
import Import

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)
sys.modules.pop("cad_mesh", None)
import cad_mesh as C


def Rules():
    text = os.environ.get("RMR_MESH_COLORS", "").strip()
    if not text:
        return []
    if os.path.exists(text):
        with open(text) as f:
            text = f.read()
    return [(re.compile(r[0]), r[1], r[2] if len(r) > 2 else None) for r in json.loads(text)]


def StringProps(o):
    out = {}
    for n in o.PropertiesList:
        if n in ("Label", "Label2", "ExpressionEngine") or n.startswith("_"):
            continue
        try:
            if o.getTypeIdOfProperty(n) == "App::PropertyString":
                out[n] = getattr(o, n)
        except Exception:
            pass
    return out


def Leaves(doc):
    """Objects that carry geometry of their own: Part features and links to them."""
    for o in doc.Objects:
        if o.TypeId == "App::Link":
            target = o.getLinkedObject(True)
            if target is not None and hasattr(target, "Shape"):
                yield o, target
        elif o.isDerivedFrom("Part::Feature"):
            yield o, o


def Main():
    C.LowPriority()
    src, out = os.environ["RMR_MESH_IN"], os.environ["RMR_MESH_OUT"]
    deviation = float(os.environ.get("RMR_MESH_DEVIATION", C.DefaultDeviation))
    hidden = os.environ.get("RMR_MESH_HIDDEN") == "1"
    rules = Rules()
    t = time.time()
    if src.lower().endswith(".fcstd"):
        doc = FreeCAD.openDocument(src, True)
        styles = C.FcstdStyles(src)
    else:
        doc = FreeCAD.newDocument("ExportMeshes")
        Import.insert(src, doc.Name)
        styles = {}
    w = C.MeshWriter(out, deviation)
    n, palette, names = 0, iter(C.TolBright * 1000), set()
    for o, target in Leaves(doc):
        s = dict(styles.get(o.Name, {}))
        if o is not target:                     # a link's view has no color of its own: take the linked part's
            own = styles.get(target.Name, {})
            for k in ("color", "transparency", "lines", "lineColor", "lineWidth"):
                if k in own and k not in s:
                    s[k] = own[k]
        if not s.get("visible", True) and not hidden:
            continue
        shape = target.Shape
        if shape.isNull() or not (shape.Faces or shape.Edges):
            continue
        for rx, color, transparency in rules:
            if rx.search(o.Label):
                s["color"] = color
                if transparency is not None:
                    s["transparency"] = transparency
                break
        if "color" not in s:
            s["color"] = next(palette)
        key = w.Mesh(target.Name, shape)
        if key is None:
            continue
        name = o.Label if o.Label not in names else "%s_%s" % (o.Label, o.Name)        # labels may repeat
        names.add(name)
        place = o.getGlobalPlacement() if hasattr(o, "getGlobalPlacement") else o.Placement
        if o is not target and getattr(o, "LinkTransform", False):
            place = place.multiply(target.Placement)   # the link's placement times the target's
        w.Add(name, key, matrix=C.MatrixOf(place),
              props=dict(StringProps(o), Object=o.Name, Label=o.Label), **s)
        n += 1
    path = w.Save(dict(sourceFile=os.path.basename(src)))
    print("export_meshes: %d parts, %d meshes, %.0f s -> %s" % (n, len(w.Keys), time.time() - t, path))


Main()
