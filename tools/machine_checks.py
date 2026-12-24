"""Clash checks of the planned machine for tools/build_asbuilt_assembly.py (18-01, issue #582).

Drawn pose: every pair of parts of two subsystems, and the pairs inside one subsystem that this assembly draws itself.
Motions: Y, X with the head, Z at the working places, B, C, the lid and the storage tower's groups, each at sampled positions
against what NotChecked below does not name; the racks are checked in and out.
Each clash gives its depth: the thinnest side of the shared solid's box, the largest over the positions. That is an estimate
of how far one part has to give way, not an exact penetration. A motion is sampled, not proven: a thin part can pass between
two positions; the number of positions is printed with each motion.

A clash rests on the values that place one part and not the other, as in 18-00: OWED when one of them is not firm, FAIL
otherwise, RULE when an operating rule avoids it. Imported by build_asbuilt_assembly.py inside FreeCAD.
"""

import copy
import math

import FreeCAD

import machine_parts as Parts

V = FreeCAD.Vector
VolTol = 0.5                       # mm3: a smaller shared volume is a touch
Soft = ("PHOTO", "PROVISIONAL", "ASSUMED")      # shape tags that keep a clash OWED (Shape.<tag> in machine_parts.py)
Skip = {"LidParked", "GantryXChain"}   # the second drawing of the lid; the chain re-forms as X moves

NotChecked = (
    "the pinion, the pusher feet, the ring's float, the tip cap's arm and the chuck as motions",
    "the X cable chain in any motion: it re-forms as X moves",
    "a storage motion against the storage tower's own parts: that is the tower's own check (CAD/19_x1_tower)",
    "a cartridge held by the head: none is drawn. The storage visits are checked with a bare head, and the way up with a mask "
    "on its own",
    "cables, hoses, and every part named as not drawn",
)
# Pairs that overlap by design: (regex-free name prefixes, prefix, reason)
ByDesign = (
    ("Syringe_cap_", "Syringe_150mL_barrel", "the stopper sits on the tip"),
    ("Syringe_cap_", "Syringe_shelf_rail", "the cap's bracket is bolted to the shelf rail"),
    ("Syringe_barrel_clamp", "Syringe_150mL_barrel", "the printed clamp grips the barrel"),
    ("Syringe_barrel_clamp", "Syringe_shelf_rail", "the printed clamp hooks into the shelf rails' slots"),
    ("Head_GripperB_Pad", "Storage_X1_Stack", "the pad goes into a cartridge's bore; the concept draws its stacks as plain cylinders"),
    ("Enc_Collar_", "Box_", "the collars seat on the box's panels"),
    ("Spin_lid_diffuser_Cup", "Spin_lid_diffuser_Fitting", "the fitting screws into the diffuser's cup"),
)
# What a part belongs to, for the report's lines: (name prefix, words), first match wins
Assemblies = (
    ("Head_GripperB_", "Gripper-B"), ("Head_Camera_", "the head camera or its light"), ("Head_Mask_", "the mask on the ring"),
    ("Head_Z_", "the Z module"),
    ("Gantry_X_", "the X carriage or its chain"), ("Gantry_", "the X beam's ends"), ("Syringe_cap_", "the tip cap"),
    ("Syringe_shelf", "the syringe's shelf"), ("Syringe_barrel_clamp", "the syringe's shelf"),
    ("Syringe_B_", "the syringe tower's post"), ("Syringe_post", "the syringe tower's post"),
    ("Syringe_C_", "the plunger drive"), ("Syringe_plate_", "the plunger drive"), ("Syringe_", "the syringe"),
    ("Spin_lid_diffuser_", "the lid"), ("Spin_lid_bracket", "the lid's hinge (not designed)"),
    ("Spin_lid_", "the lid"), ("Spin_", "the spin coater"),
    ("Storage_", "the storage tower"), ("Frame_", "the frame"), ("Box_", "the control box"), ("Enc_", "the enclosure"),
)
# Assemblies that another generator or study checks inside itself
Inside = ("Head_GripperB_", "Head_Camera_", "Syringe_cap_", "Syringe_clamp_", "Storage_", "Box_", "Enc_")


def Depth(shared):
    return max(min(s.BoundBox.XLength, s.BoundBox.YLength, s.BoundBox.ZLength) for s in shared.Solids) if shared.Solids else 0.0


def Fmt(b):
    return "X %.0f..%.0f, Y %.0f..%.0f, h %.0f..%.0f" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)


Broken = []                         # pairs FreeCAD could not compare: reported as failed checks, never as clear


def Shared(a, b, what=""):
    try:
        c = a.common(b)
    except Exception as e:
        Broken.append("%s (%s)" % (what, e))
        return None
    return c if c.Volume > VolTol else None


def Design(a, b):
    for pre, other, why in ByDesign:
        if (a.startswith(pre) and b.startswith(other)) or (b.startswith(pre) and a.startswith(other)):
            return why
    return None


def Assembly(name):
    return next((words for pre, words in Assemblies if name.startswith(pre)), name)


def SameAssembly(a, b):
    return any(a.startswith(p) and b.startswith(p) for p in Inside)


def Moved(it, placement):
    s = it.Shape.copy()
    s.Placement = placement.multiply(s.Placement)
    return s


def Slid(it, by):
    """A copy of an item moved by a vector."""
    out = copy.copy(it)
    out.Shape = Moved(it, Shift(by.x, by.y, by.z))
    out.Bb = out.Shape.BoundBox
    return out


def Shift(dx=0.0, dy=0.0, dz=0.0):
    return FreeCAD.Placement(V(dx, dy, dz), FreeCAD.Rotation())


def Steps(lo, hi, step):
    n = max(1, int(math.ceil((hi - lo) / step)))
    return [lo + (hi - lo) * k / n for k in range(n + 1)]


class Checker:
    def __init__(self, st, M):
        self.St, self.Rep, self.Relative = st, st.Rep, M["Relative"]
        self.Phys = [it for it in st.Items if it.Physical]
        self.Clashes = []                # dicts for the JSON list of clashes
        self.Teams = []                  # the same, summed by assembly

    def Group(self, *names):
        return [it for it in self.Phys if it.Group in names]

    def Carried(self, *roots):
        """The items of these groups and of every group they carry."""
        names, grew = set(roots), True
        while grew:
            grew = False
            for g, row in self.St.Motions.items():
                if row.get("parent") in names and g not in names:
                    names.add(g)
                    grew = True
        return [it for it in self.Phys if it.Group in names], names

    def Report(self, where, a, b, depth, box, pose, rule=None, extra=()):
        deps = self.Relative(a.Deps, b.Deps) + list(extra) + ["Shape." + g for g in dict.fromkeys((a.Geo, b.Geo)) if g in Soft]
        text = "%s: %s meets %s, %.1f deep at %s%s" % (where, a.Name, b.Name, depth, Fmt(box), (" (%s)" % pose) if pose else "")
        row = dict(where=where, a=a.Name, b=b.Name, depth=round(depth, 2), pose=pose, at=Fmt(box),
                   verdict="RULE" if rule else "")
        if rule:
            self.Rep.Rule(text + ": " + rule)
        else:
            owed = self.Rep.Owed
            self.Rep.Check(False, text, deps)
            row["verdict"] = "OWED" if self.Rep.Owed > owed else "FAIL"
        self.Clashes.append(row)

    # -------------------------------------------------------------------------------------- the drawn pose
    def Pose(self, gapList=3.0):
        rep = self.Rep
        rep("")
        rep("The pose drawn: every pair of parts of two subsystems, and pairs of one subsystem drawn here")
        items = [it for it in self.Phys if it.Group != "LidParked"]
        hits, design, near = [], {}, []
        for i, a in enumerate(items):
            wide = FreeCAD.BoundBox(a.Bb)
            wide.enlarge(gapList)
            for b in items[i + 1:]:
                if not wide.intersect(b.Bb) or SameAssembly(a.Name, b.Name):
                    continue
                c = Shared(a.Shape, b.Shape, a.Name + " / " + b.Name) if a.Bb.intersect(b.Bb) else None
                if c:
                    why = Design(a.Name, b.Name)
                    if why:
                        design.setdefault(why, []).append((a.Name, b.Name))
                    else:
                        hits.append((Depth(c), a, b, c.BoundBox))
                elif a.Sub != b.Sub and "Enclosure" not in (a.Sub, b.Sub):
                    gap = a.Shape.distToShape(b.Shape)[0]
                    if gap < gapList:
                        near.append((gap, a.Name, b.Name))
        for depth, a, b, box in sorted(hits, key=lambda h: -h[0]):
            self.Report("pose", a, b, depth, box, "")
        for why, pairs in design.items():
            rep.Info("%d pair(s) overlap by design: %s" % (len(pairs), why))
            for a, b in pairs:
                rep("          %s / %s" % (a, b))
        rep.Info("%d clash(es) in the drawn pose" % len(hits))
        for it in items:
            low = it.Shape.optimalBoundingBox().ZMin if it.Bb.ZMin < -0.05 else 0.0
            if low < -0.05:
                rep.Check(False, "%s reaches %.1f below the bench" % (it.Name, -low), it.Deps)
        rep("  Pairs of two subsystems closer than %.0f without a clash (0.00 is a touch)" % gapList)
        for gap, a, b in sorted(near):
            rep("  %6.2f  %s / %s" % (gap, a, b))

    # -------------------------------------------------------------------------------------- one motion
    def Motion(self, title, moving, poses, against, rule=None, extra=(), note=""):
        """moving: items; poses: [(label, placement)]; against: items. rule(a, b): a reason or None."""
        rep = self.Rep
        rep("")
        rep("%s: %d position(s)%s" % (title, len(poses), ("; " + note) if note else ""))
        worst, design = {}, {}
        boxes = [(b, b.Bb) for b in against]
        for it in moving:
            for label, pl in poses:
                bb = it.Bb.transformed(pl.toMatrix())
                close = [b for b, q in boxes if bb.intersect(q) and not SameAssembly(it.Name, b.Name)]
                if not close:
                    continue
                s = Moved(it, pl)
                for b in close:
                    c = Shared(s, b.Shape, it.Name + " / " + b.Name)
                    if not c:
                        continue
                    d, key = Depth(c), (it.Name, b.Name)
                    if Design(*key):
                        design[key] = max(d, design.get(key, 0.0))
                        continue
                    old = worst.get(key)
                    if old is None:
                        worst[key] = [d, it, b, c.BoundBox, label, label, label]
                    else:
                        old[6] = label
                        if d > old[0]:
                            old[0], old[3], old[4] = d, c.BoundBox, label
        for d, a, b, box, at, first, last in sorted(worst.values(), key=lambda w: -w[0]):
            pose = "worst at %s; from %s to %s" % (at, first, last) if first != last else "at %s" % at
            self.Report(title, a, b, d, box, pose, rule(a, b) if rule else None, extra)
        rep.Info("%s: %d pair(s) meet" % (title, len(worst)))
        for (a, b), d in sorted(design.items()):
            rep("  by design, not counted: %s / %s, up to %.1f deep: %s" % (a, b, d, Design(a, b)))
        teams = {}
        for d, a, b, box, at, first, last in worst.values():
            key = (Assembly(a.Name), Assembly(b.Name))
            old = teams.get(key)
            if old is None or d > old[0]:
                teams[key] = [d, a.Name, b.Name, Fmt(box), at, (old[5] if old else 0) + 1]
            else:
                old[5] += 1
        for (x, y), (d, a, b, box, at, n) in sorted(teams.items(), key=lambda k: -k[1][0]):
            rep("  sum   %s meets %s: %d pair(s), worst %.1f deep (%s / %s, %s)" % (x, y, n, d, a, b, at))
            self.Teams.append(dict(where=title, a=x, b=y, pairs=n, depth=round(d, 2), worst=[a, b], at=box, pose=at))

    def Near(self, title, moving, placement, against, gapList=3.0):
        """Lists what stands closer than gapList to the moving items at one position, without a clash."""
        found = []
        for it in moving:
            wide = it.Bb.transformed(placement.toMatrix())
            wide.enlarge(gapList)
            close = [b for b in against if wide.intersect(b.Bb)]
            s = Moved(it, placement) if close else None
            for b in close:
                gap = s.distToShape(b.Shape)[0]
                if gap < gapList and not Shared(s, b.Shape, it.Name + " / " + b.Name):
                    found.append((gap, it.Name, b.Name))
        self.Rep("")
        self.Rep("%s, closer than %.0f without a clash (0.00 is a touch)" % (title, gapList))
        for gap, a, b in sorted(found) or []:
            self.Rep("  %6.2f  %s / %s" % (gap, a, b))
        if not found:
            self.Rep("  none")

    def Map(self, title, moving, rows, cols, place, against):
        """A grid of positions with what each one hits: rows and cols are (letter, values), place(r, c) a placement."""
        rep = self.Rep
        rep("")
        rep("%s (. is clear, letters are what is hit)" % title)
        letters, grid = {}, []
        boxes = [(b, b.Bb) for b in against]
        for r in rows[1]:
            line = []
            for c in cols[1]:
                pl = place(r, c)
                hit = set()
                for it in moving:
                    bb = it.Bb.transformed(pl.toMatrix())
                    s = None
                    for b, q in boxes:
                        who = Assembly(b.Name)
                        if who in hit or not bb.intersect(q):
                            continue
                        s = s or Moved(it, pl)
                        if Shared(s, b.Shape):
                            hit.add(who)
                line.append("".join(sorted(letters.setdefault(h, chr(65 + len(letters))) for h in hit)) or ".")
            grid.append((r, line))
        rep("  %8s " % (rows[0] + " \\ " + cols[0]) + " ".join("%5.0f" % c for c in cols[1]))
        for r, line in grid:
            rep("  %8.0f " % r + " ".join("%5s" % c for c in line))
        for h, c in sorted(letters.items(), key=lambda k: k[1]):
            rep("  %s = %s" % (c, h))

    def Outside(self, title, items, poses, free, deps, extra=()):
        """Parts that reach outside the enclosure's free volume (free: the world less that volume)."""
        rep = self.Rep
        rep("")
        rep("%s: against the enclosure's free volume" % title)
        n = 0
        for it in items:
            best = None
            for label, pl in poses:
                c = Shared(Moved(it, pl), free, it.Name + " / free volume")
                if c and (best is None or Depth(c) > best[0]):
                    best = (Depth(c), c.BoundBox, label)
            if best:
                n += 1
                text = "%s: %s reaches %.1f outside the enclosure's free volume at %s (%s)" % (title, it.Name, best[0],
                                                                                           Fmt(best[1]), best[2])
                owed = rep.Owed
                rep.Check(False, text, self.Relative(deps, it.Deps) + list(extra))
                self.Clashes.append(dict(where=title, a=it.Name, b="enclosure free volume", depth=round(best[0], 2),
                                         pose=best[2], at=Fmt(best[1]), verdict="OWED" if rep.Owed > owed else "FAIL"))
        rep.Info("%s: %d part(s) reach outside" % (title, n))


def HeadPose(x, frameY, ringH=None):
    """Offset of the head from the drawn pose to put its axis at X, frame Y, and its ring face at ringH (None: Z 0)."""
    dz = 0.0 if ringH is None else ringH - Parts.RingFaceZ0
    return Shift(x + Parts.HeadLeft - Parts.Pose["X"], frameY - (Parts.HeadAxisY0 - Parts.Pose["Y"]), dz + Parts.Pose["Z"])


def FrontLimit(ck, onX, headAll, mask, firmwareMax):
    """Where the head, its camera and a held mask first meet the frame's front members beyond Parts.HeadYMax, with the head at
    the drawn X and Z 0 to 120 in steps of 10, which covers both members it can reach."""
    rail = [i for i in ck.Phys if i.Name.startswith("Frame_front_")]
    camera = [i for i in onX if i.Name.startswith("Head_Camera_")]
    rest = [i for i in headAll if i not in camera and i not in mask]
    found = {}
    for name, items in (("the head camera", camera), ("the bare head", rest), ("the mask on the ring", mask)):
        for y in Steps(Parts.HeadYMax, firmwareMax, 1.0):
            poses = [Shift(dy=-y, dz=-z) for z in Steps(0.0, 120.0, 10.0)]
            if any(it.Bb.transformed(p.toMatrix()).intersect(r.Bb) and Shared(Moved(it, p), r.Shape, it.Name + " / " + r.Name)
                   for it in items for p in poses for r in rail):
                found[name] = y
                break
    ck.Rep.Info("front limit: carriage Y %.0f (issue #542, whose firmware will call it %.0f). Beyond it, with Z between 0 and "
                "120, a front member is first met by %s"
                % (Parts.HeadYMax, Parts.HeadYMax + Parts.HeadForward, "; ".join("%s at carriage Y %.0f" % (n, y) for n, y in found.items()) or "nothing up to Y %.0f"
                   % firmwareMax))


def Run(st, M, E, chuck, freeOutside, tentDeps, sections):
    """All checks of the planned state; sections: the names to run (static, lid, syringe, gantry, head, ways, storage,
    enclosure)."""
    ck = Checker(st, M)
    rep = st.Rep
    G = st.Hd["G"]
    cx, cy = chuck
    gantryY, gyNames = ck.Carried("GantryY")
    gantryY = [it for it in gantryY if it.Group not in Skip]
    headAll, _ = ck.Carried("HeadZ")
    onX, _ = ck.Carried("GantryX")
    lid, parked, chuckParts = ck.Group("Lid"), ck.Group("LidParked"), ck.Group("Chuck")
    syr, _ = ck.Carried("SyringeB")
    still = [it for it in ck.Phys if it.Group not in gyNames and it.Group not in Skip and it.Sub != "Enclosure"]

    def Not(items, *lists):
        out = {id(i) for l in lists for i in l}
        return [i for i in items if id(i) not in out]

    racksOut = [Slid(i, V(*st.Motions[g]["axis"]) * st.Motions[g]["range"][1]) for g in ("RackA", "RackB")
                for i in ck.Group(g)]
    mask = ck.Group("RingMask")                           # what the ring holds: not there when the head takes one
    ys = Steps(0.0, Parts.HeadYMax - 10.0, 20.0) + [Parts.HeadYMax]
    rep("")
    rep("Not checked here:")
    for text in NotChecked:
        rep("  - " + text)
    if "static" in sections:
        ck.Pose()
    if "lid" in sections:
        pivot = V(Parts.LidPivotX, Parts.LidPivotY, 0)
        poses = [("%.1f deg" % a, FreeCAD.Placement(V(), FreeCAD.Rotation(V(0, 0, 1), -a), pivot))
                 for a in Steps(0.0, Parts.LidSwingDeg, 2.5)]
        ck.Motion("Lid swing", lid, poses, Not(still, lid), note="closed over the chuck to parked at %.1f deg, B at 0"
                  % Parts.LidSwingDeg)
        # the gantry's Y travel over the parked and the closed lid: the head at Z 0 anywhere in X
        for name, group in (("parked", parked), ("closed", lid)):
            poses = [("Y %.0f" % y, Shift(dy=-y)) for y in ys]
            ck.Motion("Gantry over the %s lid" % name, [i for i in gantryY if i.Group == "GantryY"], poses, group)
            poses = [("X %.0f Y %.0f" % (x, y), Shift(x - Parts.Pose["X"], -y)) for x in Steps(0.0, 320.0, 40.0)
                     for y in ys if y <= Parts.HeadYLeft]
            ck.Motion("Head at Z 0 over the %s lid" % name, onX, poses, group)
    if "syringe" in sections:
        poses = [("B %.0f" % b, Shift(dz=-b)) for b in Steps(0.0, 295.0, 15.0)]
        rest = Not(still, syr)

        def LidRule(a, b):
            return "B goes down only with the lid parked (the pages' lid guard, #191)" if b.Group == "Lid" else None

        ck.Motion("Syringe down (B)", syr, poses, rest + parked, LidRule)
        plunger = ck.Group("PlungerC")
        poses = [("C %.0f" % c, Shift(dz=Parts.Pose["C"] - c)) for c in Steps(0.0, 125.0, 12.5)]
        ck.Motion("Plunger (C)", plunger, poses, [i for i in Not(syr, plunger) if i.Name != "Syringe_resin"])
        # the beam against the lowered syringe: at which Y they meet
        beam = [i for i in gantryY if i.Group == "GantryY"]
        low = []
        for y in Steps(0.0, Parts.HeadYMax, 10.0):
            for b in Steps(0.0, 295.0, 15.0):
                for i in syr:
                    q = i.Bb.transformed(Shift(dz=-b).toMatrix())
                    if any(q.intersect(g.Bb.transformed(Shift(dy=-y).toMatrix())) for g in beam):
                        low.append((y, b))
                        break
        rep("")
        rep("Beam against the lowered syringe (boxes only; the firmware guard is issue #568)")
        if low:
            byY = {}
            for y, b in low:
                byY.setdefault(y, []).append(b)
            rep.Info("they meet from machine Y %.0f on: %s" % (min(byY), "; ".join(
                "Y %.0f with B %.0f to %.0f" % (y, min(v), max(v)) for y, v in sorted(byY.items()))))
        else:
            rep.Info("they never meet")
    if "gantry" in sections:
        target = Not(still, lid)
        ck.Motion("Gantry along Y", [i for i in gantryY if i.Group == "GantryY"], [("Y %.0f" % y, Shift(dy=-y)) for y in ys],
                  target, note="beam, end plates and motors; the syringe at B 0")
        left = Parts.HeadLeft                             # these X are machine X: the head axis stands this much left of it
        xs = [0.0, Parts.GantryXMin, 40.0, 80.0, cx + left, cx + 50.1 + left, 210.0, 256.0, 300.0, 340.8, 350.0, 400.0,
              462.0, 560.0, 660.0, 770.0]
        poses = [("X %.0f Y %.0f" % (x, y), Shift(x - Parts.Pose["X"], -y)) for x in xs for y in ys
                 if y <= Parts.HeadYLeft or x >= 350.0]
        ck.Motion("Head at Z 0 over the machine", onX, poses, target, note="X is machine X, the head "
                  "axis %.0f left of it; carriage Y to %.0f from X 350 on (issue #542), to %.0f below it; X 0 is today's "
                  "limit, %.0f the one planned for Gripper-B (issues #542 and #545)"
                  % (Parts.HeadLeft, Parts.HeadYMax, Parts.HeadYLeft, Parts.GantryXMin))
        ck.Motion("Head at Z 0 over the machine, racks out", racksOut, poses, target)
        ck.Map("Head at Z 0 near the syringe tower: machine Y down the side, machine X across", onX, ("Y", Steps(0.0, 150.0, 15.0)),
               ("X", [0.0, Parts.GantryXMin, 40.0, 60.0, 80.0, cx + left, 145.0, cx + 50.1 + left, 190.0, 210.0, 230.0, 250.0]),
               lambda y, x: Shift(x - Parts.Pose["X"], -y), target)
        free = Parts.RingFaceZ0
        low = min(i.Bb.ZMin for i in headAll)
        rep.Info("lowest point of the head with a mask at Z 0: h %.1f (ring face %.1f)" % (low, free))
        FrontLimit(ck, onX, headAll, mask, G["YMax"])
    if "head" in sections:
        # straight down at each working place
        chuckTop = max(i.Bb.ZMax for i in chuckParts)
        press = chuckTop + 3.0 + 3.8                       # ring face with the pad on a 3 mm substrate
        places = [("press at the chuck's centre", cx, cy, press), ("press at the right rear", cx + 50.1, cy + 42.2, press)]
        places = [p + (None,) for p in places] + [tuple(p) + (None,) * (5 - len(p)) for p in st.HeadPlaces]
        for name, x, y, h, first in places:
            poses = [("ring face h %.0f" % (Parts.RingFaceZ0 - k), HeadPose(x, y, Parts.RingFaceZ0 - k))
                     for k in Steps(0.0, Parts.RingFaceZ0 - h, 6.0)]
            others = Not(still, lid, chuckParts)
            if name.startswith("press"):
                others += parked
            if first:                                      # (group, dz): what the storage tower does before this visit
                down = ck.Carried(first[0])[0]
                others = Not(others, down) + [Slid(i, V(0, 0, first[1])) for i in others if i in down]
            note = "axis X %.1f, Y %.1f (machine Y %.1f), ring face down to h %.1f" % (x, y, Parts.HeadAxisY0 - y, h)
            if name.endswith("right rear"):
                note += "; the basin is drawn round: this press needs the right-rear bay, which is not designed (issue #583)"
            ck.Motion("Head down, %s" % name, Not(headAll, mask), poses, others, note=note)
            seat = Parts.RingFaceZ0 - min(i.Bb.ZMin for i in mask) - Parts.Pose["Z"]
            if not name.startswith("press"):
                ck.Near("Head down, %s: closest parts at the lowest point" % name, Not(headAll, mask), poses[-1][1], others)
            held = [i for i in others if i.Name.endswith("CarriedMask")]
            if name.startswith("take the mask") and held:
                up = held[0].Bb.ZMin + seat               # the ring face with the mask on it, still at the fork
                ck.Motion("Head up from the presentation, the mask it took", mask,
                          [("ring face h %.0f" % k, HeadPose(x, y, k)) for k in Steps(up, Parts.RingFaceZ0, 6.0)],
                          Not(others, held), note="from ring face h %.1f" % up)
            if name.startswith("press"):                  # the held mask lands on the substrate; then the ring floats
                land = chuckTop + 3.0 + seat
                ck.Motion("Head down, %s, the mask it holds" % name, mask,
                          [("ring face h %.0f" % (Parts.RingFaceZ0 - k), HeadPose(x, y, Parts.RingFaceZ0 - k))
                           for k in Steps(0.0, Parts.RingFaceZ0 - land, 6.0)], others,
                          note="down to its landing on a 3 mm substrate, ring face h %.1f" % land)
            ck.Motion("Head down, %s, racks out" % name, racksOut, poses, others)
    if "ways" in sections:
        # around the right-rear press: at its X from its place toward the front, and at its Y from the right
        px, py = cx + 50.1, cy + 42.2
        mx, my = px + Parts.HeadLeft, Parts.HeadAxisY0 - py
        zs = [0.0, 30.0, 60.0, 90.0, 100.0, 105.0, 110.0, 115.0, 120.0, 130.0, 160.0]
        obst = Not(still, lid, chuckParts) + parked
        ck.Map("Head at the right-rear press's machine X %.1f: Z down the side, machine Y across" % mx, headAll, ("Z", zs),
               ("Y", [my] + Steps(10.0, 80.0, 10.0)), lambda z, y: Shift(mx - Parts.Pose["X"], -y, -z), obst)
        ck.Map("Head at the right-rear press's machine Y %.1f: Z down the side, machine X across" % my, headAll,
               ("Z", zs), ("X", [mx, 180.0, 185.0, 190.0, 200.0, 220.0, 250.0, 280.0, 310.0, 340.0]),
               lambda z, x: Shift(x - Parts.Pose["X"], -my, -z), obst)
    if "storage" in sections:
        store = [i for i in ck.Phys if i.Sub == "Storage"]
        rest = [i for i in still if i.Sub != "Storage"] + parked
        for g, row in st.Motions.items():
            if row.get("kind") != "linear" or not any(i.Group == g and i.Sub == "Storage" for i in store):
                continue
            moving, _ = ck.Carried(g)
            ax = V(*row["axis"])
            poses = [("%s %.0f" % (g, t), Shift(*(ax * (t - row["drawn"])))) for t in Steps(row["range"][0], row["range"][1],
                                                                                         15.0)]
            ck.Motion("Storage %s" % g, moving, poses, rest)
    if "enclosure" in sections:
        here = [("drawn", Shift())]
        solid = [i for i in still if i.Sub not in ("Frame",)]
        ck.Outside("Fixed parts", solid + parked, here, freeOutside, tentDeps)
        top = max(i.Bb.ZMax for i in syr)
        rep.Info("the syringe tower is drawn upright at the scanned heights; setting the post upright lifts it by about 7 (issue "
                 "#583), so its top comes to about h %.0f against the tent's limit of %.1f (%.1f less %.1f of air)"
                 % (top + 7.0, E.TentTopH - E.TentTopClear, E.TentTopH, E.TentTopClear))
        poses = [("Y %.0f" % y, Shift(dy=-y)) for y in (0.0, 100.0, Parts.HeadYMax)]
        ck.Outside("Gantry over its Y travel", [i for i in gantryY if i.Group == "GantryY"], poses, freeOutside, tentDeps)
        poses = [("X %.0f Y %.0f" % (x, y), Shift(x - Parts.Pose["X"], -y)) for x, y in ((0.0, 0.0),
                 (0.0, Parts.HeadYLeft), (Parts.GantryXMin, 0.0), (Parts.GantryXMin, Parts.HeadYLeft), (770.0, 0.0),
                 (770.0, Parts.HeadYMax))]
        ck.Outside("Head at the ends of its travel", onX, poses, freeOutside, tentDeps)
        pivot = V(Parts.LidPivotX, Parts.LidPivotY, 0)
        poses = [("%.1f deg" % a, FreeCAD.Placement(V(), FreeCAD.Rotation(V(0, 0, 1), -a), pivot))
                 for a in Steps(0.0, Parts.LidSwingDeg, 5.0)]
        ck.Outside("Lid swing", lid, poses, freeOutside, tentDeps)
    for text in Broken:
        rep.Check(False, "FreeCAD could not compare %s: not checked" % text)
    return ck.Clashes, ck.Teams
