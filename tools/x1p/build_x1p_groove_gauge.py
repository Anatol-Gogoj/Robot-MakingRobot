# X1P: the graded groove gauge 19-90, the last test piece before step 2 (issue 623, ADR-0045). Run headless:
#   freecadcmd tools/x1p/build_x1p_groove_gauge.py
# It writes one STEP file to CAD/19_x1p_tower/parts/ and prints the sizes. ASCII, mm.
#
# Four grooves, 2.65, 2.70, 2.75 and 2.80 wide and 2.0 deep, open on the bed face as the fork rail's groove is, with 3.2
# of roof as on the 5.2 rail and a 0.3 x 45 deg chamfer on both mouth edges. 1 to 4 dots on top mark the width. Slide
# each one on the rib of the step 1 lane (2.6 wide, 1.2 tall).
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x1p_geom as G

Widths, Depth, Chamfer, Height, Pitch = (2.65, 2.70, 2.75, 2.80), 2.0, 0.3, 5.2, 14.0
Rib = G.P["rib"][1]
FileName = "19-90_X1P_test_groove_gauge_graded_v02_1pcs_N0.4.step"


def Main():
    length = 8.5 * 2 + Pitch * (len(Widths) - 1)
    g = G.Box(0, length, 0, 25, 0, Height)
    for i, w in enumerate(Widths):
        x, h, c = 8.5 + Pitch * i, w / 2, Chamfer
        g = g.cut(G.Box(x - h, x + h, -1, 26, -1, Depth))
        g = g.cut(G.PolyXZ([(x - h - c - 1, -1), (x + h + c + 1, -1), (x + h, c), (x - h, c)], -1, 26))
        for j in range(i + 1):
            g = g.cut(G.Cyl(0.9, x, 5 + 4 * j, Height - 0.8, Height + 1))
        print("groove with %d dots: %.2f wide, %.3f a side on the %.1f rib" % (i + 1, w, (w - Rib) / 2, Rib))
    g = g.removeSplitter()
    print("graded groove gauge: %.1f x 25 x %.1f, %d solid, %.2f cm3" % (length, Height, len(g.Solids), g.Volume / 1000))
    if len(g.Solids) != 1 or not g.isValid():
        print("not one valid solid: nothing written")
        return 1
    os.makedirs(G.PartsDir, exist_ok=True)
    g.exportStep(os.path.join(G.PartsDir, FileName))
    return 0


G.Run(Main)
