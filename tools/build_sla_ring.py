"""Build the 2-05P Clear V5 print from the published v27 PETG proposal.

Run with FreeCAD's Python, from any directory. By default, check a fresh
build against the published STEP. Pass --write to regenerate the print and
its check report. All measurements use the print frame in mm, back at z=0.
"""

import argparse
from collections import Counter
import math
from pathlib import Path
import shutil
import tempfile

import FreeCAD
import Part


V = FreeCAD.Vector
Proposal = Path(__file__).resolve().parents[1] / "CAD" / "20_gripper_b" / "R210_redesign" / "09_head_proposal"
Source = Proposal / "2-05P_Ring_v27_lobes_lead-in_balls_3x2mag_arc_slots_proposal_1pcs_N0.2_PETG_face-up.step"
Output = Proposal / "sla_ring"
PrintFile = "2-05P_Ring_v27_lobes_lead-in_trim0_KC2fill_D6.16_R1_1pcs_SLA_ClearV5.step"
CheckFile = "2-05P_Ring_v27_checks.txt"
PocketR = 3.08
DrainR = 1.0
FilletR = 1.0


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(a, b):
    return abs(a - b) < 1e-5


def cylinders(shape, radius):
    return [f for f in shape.Faces if isinstance(f.Surface, Part.Cylinder)
            and close(f.Surface.Radius, radius)]


def xy(face):
    c = face.Surface.Center
    return c.x, c.y


def angle(face):
    x, y = xy(face)
    return math.degrees(math.atan2(y, x)) % 360


def solid(shape):
    require(len(shape.Solids) == 1 and shape.isValid(), "Expected one valid solid")
    return shape.Solids[0]


def read_step(path):
    shape = Part.read(str(path))
    require(shape.ShapeType == "Solid" and shape.isClosed(), f"Open or compound STEP: {path.name}")
    shape.check(True)
    return solid(shape)


def prepare_ring(source):
    # Fill the three unused KC2 seats flush. The six ball seats in the lobes
    # are larger (R2.20) and must stay open.
    seats = cylinders(source, 1.975)
    require(len(seats) == 3 and all(close(math.hypot(*xy(f)), 51.5) for f in seats),
            "Unexpected KC2 seats")
    plugs = [Part.makeCylinder(f.Surface.Radius, 3, V(*xy(f), 6.75)) for f in seats]
    filled = solid(source.fuse(tuple(plugs)).removeSplitter())

    # Read the true centres from the walls. In particular the pick next to
    # the arc slot is at 303.879456 degrees, not at the nominal 310 degrees.
    pockets = cylinders(filled, 3.05)
    require(len(pockets) == 9, "Expected six pick pockets and three leg pockets")
    tools = []
    for face in pockets:
        x, y = xy(face)
        floor = face.BoundBox.ZMax
        require(close(floor, 9.15 if math.hypot(x, y) < 55 else 3.90), "Unexpected pocket depth")
        tools.append(Part.makeCylinder(PocketR, floor + .1, V(x, y, -.1)))
        # The original blind vent leaves 0.20 of skin in a 0.60 floor.
        tools.append(Part.makeCylinder(DrainR, .8, V(x, y, floor - .1)))
    bored = solid(filled.cut(tuple(tools)).removeSplitter())

    # A flat cut on the +X fingers only. Retain 1.50 above the 9.75 face.
    trimmed = solid(bored.cut(Part.makeBox(10, 160, 10, V(66, -80, 11.25))))
    return filled, bored, trimmed


def round_corners(trimmed):
    # Rotate each upright edge into its lobe or tab frame. Ignore the inner
    # finger faces, roots, and top/bottom edges. One tab ends on an oblique slot.
    edges = []
    for edge in trimmed.Edges:
        b = edge.BoundBox
        if not isinstance(edge.Curve, Part.Line) or b.ZLength < .01 or max(b.XLength, b.YLength) > 1e-5:
            continue
        x, y, _ = edge.CenterOfMass
        sector = round(math.atan2(y, x) / (math.pi / 3)) % 6
        a = sector * math.pi / 3
        u, v = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
        if sector % 2:
            outside = close(u, 64.5) and (close(abs(v), 10) or (sector == 5 and 9.6 < v < 9.8))
        else:
            outside = close(abs(v), 8.4) and (close(u, 61) or close(u, 68) or
                                             (sector == 0 and close(u, 66)))
        if outside:
            edges.append(edge)
    require(len(edges) == 20, "Unexpected upright corner count")
    rounded = solid(trimmed.makeFillet(FilletR, edges))

    # A sloped lead-in intersects each shoulder fillet in an ellipse. Split
    # the six arcs at their midpoints so STEP readback keeps the parameter
    # curves on their cylinders within Open CASCADE's tolerance.
    arcs = [e for e in rounded.Edges if isinstance(e.Curve, Part.Ellipse) and e.BoundBox.ZMin > 11]
    require(len(arcs) == 6, "Unexpected lead-in arcs")
    midpoints = [Part.Vertex(e.valueAt(sum(e.ParameterRange) / 2)) for e in arcs]
    split, _ = rounded.generalFuse([Part.makeCompound(midpoints)])
    return solid(split)


def check_pockets(source, ring, lines):
    # A 1 mm cylinder can be either a concave drain or a convex fillet.
    drains = [f for f in cylinders(ring, DrainR) if f.Orientation == "Reversed"]
    walls = cylinders(ring, PocketR)
    require(len(walls) == len(drains) == 9 and not cylinders(ring, .30), "Pocket or rib count")
    sides = [f for f in ring.Faces if not (isinstance(f.Surface, Part.Plane)
             and abs(f.normalAt(0, 0).z) > .999999)]
    lines.extend(["", "Magnet pockets in the back, mm. Angles counter-clockwise from +X.",
                  "ID       angle          x          y    bore    depth    floor    drain   min wall"])
    before = sorted(cylinders(source, 3.05), key=lambda f: (-round(f.BoundBox.ZMax, 4), angle(f)))
    for i, old in enumerate(before):
        label = f"P{i+1}" if i < 6 else f"L{i-5}"
        centre = xy(old)
        wall = min(walls, key=lambda f: math.dist(centre, xy(f)))
        drain = min(drains, key=lambda f: math.dist(centre, xy(f)))
        h = old.BoundBox.ZMax
        for f, z0, z1 in [(wall, 0, h), (drain, h, h + .60)]:
            require(math.dist(centre, xy(f)) < 1e-5 and close(f.BoundBox.ZMin, z0)
                    and close(f.BoundBox.ZMax, z1) and close(f.Area, math.tau * f.Surface.Radius * (z1-z0)),
                    f"{label} moved, blocked or incomplete")
        gap = min(wall.distToShape(f)[0] for f in sides if not f.isSame(wall) and not f.isSame(drain))
        if label == "P6":
            require(close(angle(wall), 303.879456) and gap >= .80, "P6 to slot")
        elif i >= 6:
            require(gap >= .30, f"{label} tab wall")
        require(close(gap, 1.184764 if i == 5 else 1.42 if i < 6 else .42), f"{label} wall changed")
        lines.append(f"{label}  {angle(wall):10.5f} {centre[0]:10.5f} {centre[1]:10.5f}"
                     f" {2*wall.Surface.Radius:7.2f} {wall.BoundBox.ZLength:8.2f}"
                     f" {drain.BoundBox.ZLength:8.2f} {2*drain.Surface.Radius:8.2f} {gap:10.6f}")


def check_features(source, ring):
    def surfaces(s):
        faces = [f for r in (43, 52.2, 4.8, 2.2, 1.7) for f in cylinders(s, r)]
        seats = [f for f in s.Faces if isinstance(f.Surface, Part.Cone)
                 and close(abs(f.Surface.SemiAngle), math.pi / 4)]
        flanks = [f for f in s.Faces if isinstance(f.Surface, Part.Plane)
                  and close(f.BoundBox.ZMin, 2.7) and close(f.BoundBox.ZMax, 4.5)
                  and close(f.normalAt(0, 0).z, math.sqrt(.5))]
        require(len(seats) == len(flanks) == 6, "Ball seat or V groove count")
        return sorted(tuple(round(x, 5) for x in (*f.CenterOfMass, f.Area)) for f in faces + seats + flanks)

    require(surfaces(source) == surfaces(ring), "Bore, slots, lobe pockets or V grooves changed")
    require(not cylinders(ring, 1.975), "KC2 seats remain")
    for a in (0, 120, 240):
        local = ring.copy()
        local.rotate(V(), V(0, 0, 1), -a)
        require(not Part.makeCylinder(1.975, 3, V(51.5, 0, 6.75)).cut(local).Solids, "KC2 fill")
        for y in (-7, 7):
            for z in (11, 12):
                section = Part.makeLine(V(60, y, z), V(71, y, z)).common(local)
                require(close(section.BoundBox.XMax, 66 if a == 0 and z > 11.25 else 68),
                        f"Finger extent at {a} deg, y={y}, z={z}")


def check_build(source, filled, bored, trimmed, ring):
    check_features(source, ring)
    fillets = [f for f in cylinders(ring, FilletR) if f.Orientation == "Forward"]
    counts = Counter(round(angle(f) / 60) % 6 for f in fillets)
    require([counts[i] for i in range(6)] == [6, 2, 4, 2, 4, 2], "Fillet distribution")
    cut = trimmed.cut(ring)
    require(len(cut.Solids) == 20 and not ring.cut(trimmed).Solids
            and not cut.common(Part.makeCylinder(56, 17, V(0, 0, -1))).Solids,
            "Fillets must remove only the 20 exterior corners")
    added, removed = ring.cut(source), source.cut(ring)
    require(len(added.Solids) == 3 and close(added.Volume, filled.Volume - source.Volume),
            "Unexpected material outside KC2 fill")
    require(close(bored.Volume - trimmed.Volume, 34.801378), "Unexpected +X trim volume")
    require(close(source.Volume + added.Volume - removed.Volume, ring.Volume), "Volume balance")
    b = ring.BoundBox
    actual = (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)
    expected = (-64.5, 68, -62.723702, 62.723702, 0, 14.212)
    require(all(close(x, y) for x, y in zip(actual, expected)), "Unexpected envelope")
    lines = [
        "Gripper-B 2-05P v27, Clear V5 resin, R1 outside corners",
        "Generated by tools/build_sla_ring.py from " + Source.name,
        "Print one " + PrintFile,
        "",
        f"PASS  Reopened STEP, one valid closed solid, {len(ring.Faces)} faces, BOPCheck passed",
        f"PASS  Bounds in mm, X {b.XMin:.4f} to {b.XMax:.4f}, Y {b.YMin:.4f} to {b.YMax:.4f}, Z 0 to {b.ZMax:.4f}",
        "PASS  Three KC2 sites filled at r 51.5. Six 90 deg lobe seats and three lobe magnet pockets retained.",
        "PASS  Bore, two slot arcs and three V grooves retained.",
        "PASS  Both +X fingers reach x 68 at z 11 and x 66 at z 12. The other four reach 68 at both heights.",
        "PASS  R1 upright corners at 0/60/120/180/240/300 deg, counts 6/2/4/2/4/2. All fillets outside the 112 OD.",
        "",
        "Volume in mm3 relative to the PETG print",
        f"  PETG ring                    {source.Volume:12.4f}",
        f"  Fill three old ball pockets  {added.Volume:+12.4f}",
        f"  Smooth pockets and drains    {bored.Volume-filled.Volume:+12.4f}",
        f"  Trim both +X fingers         {trimmed.Volume-bored.Volume:+12.4f}",
        f"  Round 20 corners             {-cut.Volume:+12.4f}",
        f"  Clear V5 ring                {ring.Volume:12.4f}",
    ]
    check_pockets(source, ring, lines)
    lines.extend(["", "PASS  P6 to slot >= 0.80 mm. Leg pocket to tab edge >= 0.30 mm.",
                  "CAD checks only. Verify the cured magnet fit and the finger clearance on the bench."])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the STEP and text report after checking")
    args = parser.parse_args()
    # BOPCheck flags curve-on-surface errors at the PETG ribs. They are
    # completely removed by the smooth bores. Check the input topology here
    # and run the full Boolean check on both reimported SLA solids.
    source = solid(Part.read(str(Source)))
    filled, bored, trimmed = prepare_ring(source)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / PrintFile
        round_corners(trimmed).exportStep(str(path))
        # Remove the STEP writer's trailing spaces before readback and publication.
        path.write_bytes(b"\n".join(line.rstrip() for line in path.read_bytes().splitlines()) + b"\n")
        ring = read_step(path)
        report = check_build(source, filled, bored, trimmed, ring)
        print(report)
        published = Output / PrintFile
        checks = Output / CheckFile
        if args.write:
            Output.mkdir(exist_ok=True)
            shutil.copyfile(path, published)
            checks.write_text(report, encoding="utf-8")
        else:
            existing = read_step(published)
            require(not existing.cut(ring).Solids and not ring.cut(existing).Solids,
                    "Published STEP differs from the build")
            require(checks.read_text(encoding="utf-8") == report, "Check report is out of date")
            print("PASS  The published STEP and check report match a fresh build.")


if __name__ == "__main__":
    main()
