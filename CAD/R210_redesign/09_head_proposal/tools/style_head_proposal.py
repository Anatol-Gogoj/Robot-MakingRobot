# Colours the head proposal model in the FreeCAD GUI and saves it (a console run cannot store colours).
#
# Run after build_head_proposal.py, with the GUI (a window opens and closes by itself):
#   freecad.exe filter_mask/tools/style_head_proposal.py
# Paul Tol bright palette. Groups and what is shown:
#   Proposal_ring_and_feet: ring 2-05P blue, half transparent; arc feet 2-11P and (v27 only) lobe saddles 2-13P cyan; ring balls grey; lobe magnets red
#   RMR_mask_and_cartridge: mask yellow; cartridge grey; plate dark grey; filter white; CNT film black;
#                           ear magnets red; mask balls green
#   Wonjin_v33_head: light grey, the large printed parts half transparent; magnets purple
#   Wonjin_v33_pusher_drive: push rods, carriages, tubes, pistons, springs, caps, racks, pinion: purple, transparent
#   Wonjin_v33_replaced_by_the_feet: his tip spacers and ball transfers: hidden (toggle to compare)
#   Wonjin_v33_ring_original: hidden (toggle it to compare with 2-05P)

import os
import FreeCAD
import FreeCADGui

Here = os.path.dirname(os.path.abspath(__file__))
FC = os.path.join(os.path.dirname(Here), "assembly", "HeadProposal_LobeHold.FCStd")

BLUE, CYAN, GREEN, YELLOW, RED, PURPLE, GREY = (
    (0.267, 0.467, 0.667), (0.400, 0.800, 0.933), (0.133, 0.533, 0.200), (0.800, 0.733, 0.267),
    (0.933, 0.400, 0.467), (0.667, 0.200, 0.467), (0.733, 0.733, 0.733))
DARK, WHITE, BLACK = (0.45, 0.45, 0.45), (0.97, 0.97, 0.97), (0.1, 0.1, 0.1)


def Style(obj, color, transp=0, visible=True):
    vo = obj.ViewObject
    vo.ShapeColor = color
    vo.Transparency = transp
    vo.LineColor = (0.2, 0.2, 0.2)
    vo.Visibility = visible


doc = FreeCAD.openDocument(FC)
FreeCADGui.setActiveDocument(doc.Name)
for g in doc.Objects:
    if g.TypeId != "App::DocumentObjectGroup":
        continue
    for o in g.Group:
        n = o.Label
        if g.Name.startswith("Proposal"):
            if n == "Ring_proposal":
                Style(o, BLUE, 45)
            elif n.startswith(("Foot_", "Saddle")):
                Style(o, CYAN)
            elif n.startswith("LobeMagnet"):
                Style(o, RED)
            else:
                Style(o, GREY)
        elif g.Name.startswith("RMR"):
            if n == "RMR_Mask":
                Style(o, YELLOW)
            elif n == "RMR_Plate":
                Style(o, DARK)
            elif n == "RMR_Filter":
                Style(o, WHITE)
            elif n == "RMR_CntFilm":
                Style(o, BLACK)
            elif "Magnet" in n:
                Style(o, RED)
            elif "MaskBall" in n:
                Style(o, GREEN)
            else:
                Style(o, GREY)
        elif g.Name.startswith("Wonjin_v33_pusher_drive"):
            Style(o, PURPLE, 50)
        elif g.Name.startswith("Wonjin_v33_replaced"):
            Style(o, PURPLE, 50, visible=False)
        elif g.Name.startswith("Wonjin_v33_ring"):
            Style(o, GREY, 30, visible=False)
        else:
            big = o.Shape.Volume > 15000
            Style(o, PURPLE if "Magnet" in n else GREY, 60 if big else 0)
v = FreeCADGui.ActiveDocument.ActiveView
v.viewIsometric()
v.fitAll()
doc.save()
FreeCAD.closeDocument(doc.Name)
open(os.path.join(os.path.dirname(Here), "assembly", ".style_done"), "w").write("ok")
FreeCADGui.getMainWindow().close()
