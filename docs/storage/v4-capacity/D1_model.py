# Storage towers v4, layout D1: FreeCAD study model, clash check and STEP.
# Run headless:  "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" D1_model.py
# or in the GUI through D1_render.FCMacro, which also sets colors and writes the renders.
# Writes D1_Model.FCStd, D1_Assembly.step and D1_Checks.txt next to this file. Geometry: D1_geom.py.

import math
import os
import sys

import FreeCAD as App
import Part

Here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, Here)
import D1_geom as G  # noqa: E402

V = App.Vector
Gui = None
try:
    import FreeCADGui
    if App.GuiUp:
        Gui = FreeCADGui
except ImportError:
    pass


def Prim(p):
    k = p[0]
    if k == "box":
        _, x0, x1, y0, y1, z0, z1 = p
        return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    if k == "hollow":
        _, x0, x1, y0, y1, z0, z1, w = p
        o = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
        i = Part.makeBox(x1 - x0 - 2 * w, y1 - y0 - 2 * w, z1 - z0 + 2, V(x0 + w, y0 + w, z0 - 1))
        return o.cut(i)
    if k == "cyl":
        _, ax, c1, c2, r, a0, a1, rin = p
        if ax == "z":
            pnt, d = V(c1, c2, a0), V(0, 0, 1)
        elif ax == "y":
            pnt, d = V(c1, a0, c2), V(0, 1, 0)
        else:
            pnt, d = V(a0, c1, c2), V(1, 0, 0)
        s = Part.makeCylinder(r, a1 - a0, pnt, d)
        if rin > 0:
            s = s.cut(Part.makeCylinder(rin, a1 - a0 + 2, pnt - d, d))
        return s
    if k == "arc":
        _, cx, cy, rin, rout, z0, z1, d0, d1 = p
        s = Part.makeCylinder(rout, z1 - z0, V(cx, cy, z0), V(0, 0, 1), d1 - d0)
        s = s.cut(Part.makeCylinder(rin, z1 - z0 + 2, V(cx, cy, z0 - 1), V(0, 0, 1)))
        s.rotate(V(cx, cy, 0), V(0, 0, 1), d0)
        return s
    if k == "obox":
        _, cx, cy, deg, s0, s1, w, z0, z1 = p
        s = Part.makeBox(s1 - s0, w, z1 - z0, V(cx + s0, cy - w / 2, z0))
        s.rotate(V(cx, cy, 0), V(0, 0, 1), deg)
        return s
    if k == "half":
        _, ax, c, z, rin, rout, a0, a1, side = p
        if ax == "y":
            ring = Part.makeCylinder(rout, a1 - a0, V(c, a0, z), V(0, 1, 0)).cut(
                Part.makeCylinder(rin, a1 - a0 + 2, V(c, a0 - 1, z), V(0, 1, 0)))
            hs = Part.makeBox(2 * rout + 2, a1 - a0 + 2, rout + 1, V(c - rout - 1, a0 - 1, z if side == "up" else z - rout - 1))
        else:
            ring = Part.makeCylinder(rout, a1 - a0, V(a0, c, z), V(1, 0, 0)).cut(
                Part.makeCylinder(rin, a1 - a0 + 2, V(a0 - 1, c, z), V(1, 0, 0)))
            hs = Part.makeBox(a1 - a0 + 2, 2 * rout + 2, rout + 1, V(a0 - 1, c - rout - 1, z if side == "up" else z - rout - 1))
        return ring.common(hs)
    raise ValueError(k)


def ShapeOf(part):
    sh = None
    for p in part["Prims"]:
        s = Prim(p)
        sh = s if sh is None else sh.fuse(s)
    for p in part["Cuts"]:
        sh = sh.cut(Prim(p))
    return sh.removeSplitter() if sh.Solids else sh


def Hex(c):
    return tuple(int(c[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


# ---------------------------------------------------------------------------------------------- clash check
# Designed contacts (prefix pairs; a moving prefix pairs with parts of its own column or with the named fixed part)
Allowed = [("LibBlocks", "LibRail"), ("LibTab", "LibBelt"), ("LibArm", "LibPlate"), ("LibArm", "LibPad"),
           ("LibPlate", "LibBlocks"), ("LibTab", "LibPlate"), ("CartBlocks", "CartRail"), ("CartPlate", "CartBlocks"),
           ("CartWeb", "CartPlate"), ("CartWeb", "CartPad"), ("Masks", "LibPad"), ("Cartridges", "CartPad"),
           ("Masks", "CageRods"), ("Masks", "CageTopRing"), ("Masks", "CageSpider"), ("CartPlate", "CartBelt"),
           ("CartBelt", "CartDrive30T"), ("CartBelt", "CartBotIdler20T"), ("CartBelt", "CartTopIdler"),
           ("CartBelt", "CartBaseBar"), ("LibBelt", "LibDrive30T"), ("LibBelt", "LibIdler20T"),
           ("CartWeb", "CartBelt")]   # the belt ends are clamped in the carriage (BE: wedge in the plate)


def IsAllowed(a, b):
    for p, q in Allowed:
        for x, y in ((a, b), (b, a)):
            if x.startswith(p) and y.startswith(q):
                col = x[-1]
                if y[-1] in "ABCD" and y[-1] != col and not y.startswith(("LibRail", "CartRail")):
                    continue
                return True
    return False


def Clashes(states, lines):
    worst = []
    for lp, cp in states:
        parts = G.Model(lp, cp)
        sh = {p["Name"]: ShapeOf(p) for p in parts}
        kinds = {p["Name"]: p for p in parts}
        movers = [p["Name"] for p in parts if p["Mover"]]
        names = list(sh)
        for i, a in enumerate(movers):
            for b in names:
                if b == a or (b in movers and movers.index(b) < i):
                    continue
                if IsAllowed(a, b) or (kinds[a]["Kind"] == "stack" and b.startswith(("Tube", "Cage"))):
                    continue
                bb = sh[a].BoundBox
                if not bb.intersect(sh[b].BoundBox):
                    continue
                v = sh[a].common(sh[b]).Volume
                if v > 0.01:
                    worst.append((v, a, b, lp, cp))
    if worst:
        for v, a, b, lp, cp in sorted(worst, reverse=True):
            lines.append("  CLASH %-22s %-22s %9.2f mm^3 at pad A %.2f, pad C %.2f" % (a, b, v, lp, cp))
    else:
        lines.append("  ok: no overlap over 0.01 mm^3 at any checked state")
    return worst


def Gaps(lines):
    """Smallest gaps that the D1 changes set, at the two extreme states."""
    pairs = [("LibArmA", "LibWormHousing"), ("LibPlateA", "LibWormHousing"), ("LibBlocksA", "LibRailStopA"),
             ("LibBlocksB", "LibRailStopB"), ("LibTabA", "LibDrive30T"), ("LibTabB", "LibOutboardBearing"),
             ("LibBlocksA", "LibHeadPlate"), ("LibTabA", "LibIdlerCheek1"), ("LibPadA", "CageSpiderA"),
             ("CartPlateC", "CartBaseBar"), ("CartPlateD", "CartBaseBar"), ("CartPlateC", "CartBotIdler20T"),
             ("CartPlateD", "CartDrive30T"), ("CartWebC", "CartWormHousing"), ("CartWebD", "CartWormHousing"),
             ("CartBlocksC", "CartIdlerHead"), ("CartPlateC", "CartTopIdler2"), ("CartPadD", "LibWormHousing"),
             ("LibArmB", "CageSpiderB")]
    for lp, cp, lab in ((G.LibPadLow, G.CPadLow, "A full, C full"), (G.S0, G.CPadHigh, "B full, D full")):
        parts = {p["Name"]: p for p in G.Model(lp, cp)}
        lines.append("  %s (pad A %.2f, pad C %.2f):" % (lab, lp, cp))
        for a, b in pairs:
            if a in parts and b in parts:
                d = ShapeOf(parts[a]).distToShape(ShapeOf(parts[b]))[0]
                lines.append("    %-20s %-22s %7.2f mm" % (a, b, d))


def Build(doc=None):
    lines = ["D1 study model (2026-11-28): checks", "=" * 90,
             "Study model built from D1_geom.py (positions: SI and BE v3; D1 changes: v4_calc.py). Not the generator:",
             "joints, fasteners, bias steel and belt clamps are not modelled.", ""]
    lines.append("Clashes, moving parts against everything, 5 states per tower (designed contacts excepted):")
    states = []
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        states.append((G.LibPadLow + t * (G.S0 - G.LibPadLow), G.CPadLow + t * (G.CPadHigh - G.CPadLow)))
    Clashes(states, lines)
    lines.append("")
    lines.append("Gaps at the ends of travel:")
    Gaps(lines)
    lines.append("")
    # the snapshot document: A full (B empty), C full (D empty)
    parts = G.Model()
    if doc is None:
        doc = App.newDocument("D1_Model")
    groups = {}
    objs = []
    for p in parts:
        g = groups.get(p["Group"])
        if g is None:
            g = doc.addObject("App::DocumentObjectGroup", p["Group"])
            groups[p["Group"]] = g
        o = doc.addObject("Part::Feature", p["Name"])
        o.Shape = ShapeOf(p)
        g.addObject(o)
        objs.append(o)
        if Gui is not None:
            vo = o.ViewObject
            vo.ShapeColor = Hex(p["Color"])
            vo.Transparency = int(p["Alpha"])
            vo.LineColor = (0.2, 0.2, 0.2)
    doc.recompute()
    bb = None
    for o in objs:
        if o.Shape.Solids:
            bb = o.Shape.BoundBox if bb is None else bb.united(o.Shape.BoundBox)
    lines.append("Snapshot state: A full (44 masks, pad %.2f), B empty; C full (42, pad %.2f), D empty" % (
        G.LibPadLow, G.CPadLow))
    lines.append("Parts: %d; bounding box x %.1f..%.1f, y %.1f..%.1f, z %.1f..%.1f" % (
        len(objs), bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))
    hw = [o for o in objs if not o.Name.startswith(("ControlBoxRef", "UMotorBand"))]
    tall = max((o.Shape.BoundBox.ZMax, o.Name) for o in hw if o.Shape.Solids and not o.Name.startswith(("Masks", "Cartridges")))
    lines.append("Highest hardware: %s at z %.2f (StorageCeiling 350)" % (tall[1], tall[0]))
    rig = max((o.Shape.BoundBox.XMax, o.Name) for o in hw if o.Shape.Solids and not o.Name.startswith(("Tube", "Cage", "Masks", "Cartridges")))
    lines.append("Largest x of any part: %s at %.2f (rigid limit 253.5 in the slide band)" % (rig[1], rig[0]))
    doc.saveAs(os.path.join(Here, "D1_Model.FCStd"))
    import Import
    Import.export([o for o in objs if not o.Name.startswith("ControlBoxRef")], os.path.join(Here, "D1_Assembly.step"))
    open(os.path.join(Here, "D1_Checks.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return doc


if __name__ in ("__main__", "D1_model") and not os.environ.get("D1_NO_AUTORUN"):
    Build()
