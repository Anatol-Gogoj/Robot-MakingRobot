# Known-bad fixtures for x1_check_lib.py, each with a corrected twin. ASCII only.
# The bad ones reproduce the three silent passes of an earlier X1 checker, with that design's numbers; each must FAIL here. The good twins must not show that FAIL.
#   CornerBracket(hole)  two M5 x 10 heads in a 2020 corner bracket, holes 11.5 from the corner: the heads
#                        overlap; 12.5 clears
#   PemTie(good)         cassette B bottom tie: printed tie 11.984 on a .040 sheet, M3 x 12 into an
#                        F-M3-1 flush nut: the tip ends at the nut's top face; good: .080 sheet, M3 x 16
#   DetentBall(variant)  a tray pulled over the deck rail's detent ball under a mask, a fixed tray above:
#                        'flat' the tray passes through the ball (the old checker excluded tray-vs-ball by kind),
#                        'ride' the tray rides up 0.7 on the ball and the mask's gap to the slot above drops,
#                        'good' the ball sits 0.3 under the rail top (no contact) and the tray stays down
#   Misc(good)           a driven lift with no home and no end stops, a margin under its requirement, an OWED item
#                        that hides a failing check, and an OWED filed with kind 'design'
#   Lever(r)             a clash that exists only between two states (the rotation sampler must find it)
#   OffHole(dx)          a screw moved off the hole table's axis
#   Heads(case)          head washers and flat heads: 'washer', 'flat' are right;
#                        'washer_p0', 'flat_proud', 'flat_uncut', 'flat_deep' are wrong
#   SameId()             a fastener named like a part
#   CrossPin(case)       a pin lying across a vertical lift: 'hit' a block squarely in its path,
#                        'mask_1p9' a payload 1.9 beside its path, 'clear' the same at 2.0
#   Stack(case)          a post standing in a stack, both fixed: 'post' FAILs; 'short' states hold only a stack too short to
#                        reach it, so the cover FAILs; 'clear' passes
#   Rest(case)           two subs: one's deck rises past the other's full stack. 'hit': the rest state brings the stack in
#                        and it FAILs; 'norest': no rest state, FAIL; 'clear' passes
#   Press(case)          a deck rising past a head at its press pose: 'hit', 'still' (the motion was never run), 'clear'
#   Carried(case)        a cover that needs a mask riding the fork: 'both' seats used, 'racked' one of them never
#   Travel(high)         Misc(True) whose lift gives its travel as 0..high; its states reach 25
#   Guide()              a listed contact that never touches: its least gap is reported
import os, sys, math
import FreeCAD as App
import Part

Here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, Here)
import x1_check_lib as CL

V = App.Vector


def Box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


# ---------------------------------------------------------------------------------------------- corner bracket
def CornerBracket(hole=11.5, nut="HNTAP5-5"):
    S = CL.Sub("F")
    S.mover("F/frame")
    # 2020 members from the shared profile (the measured rail on hand, CONTRACT 10)
    rail = CL.Profile2020("y", -50, 50, -20, 0)
    cross = CL.Profile2020("x", 0, 60, -20, 0)
    S.hole("F/rail_slot", "F/rail", (0, hole, 10), (-1, 0, 0), 6.2, depth=6.1, op="slot", size="M5",
           slot_len=40.0, slot_dir=(0, 1, 0))
    S.hole("F/cross_slot", "F/cross", (hole, 0, 10), (0, -1, 0), 6.2, depth=6.1, op="slot", size="M5",
           slot_len=40.0, slot_dir=(1, 0, 0))
    S.part("F/rail", "2020 rail", "frame", "bought", "6063-T5", rail, "F/frame", vendor="Misumi", pn="HFS5-2020-100")
    S.part("F/cross", "2020 cross member", "frame", "bought", "6063-T5", cross, "F/frame", vendor="Misumi",
           pn="HFS5-2020-60")
    br = Box(0, 3, 0, 20, 1.25, 18.75).fuse(Box(0, 20, 0, 3, 1.25, 18.75)).removeSplitter()
    S.hole("F/br_a", "F/br", (3, hole, 10), (-1, 0, 0), 5.5, op="clear", size="M5")
    S.hole("F/br_b", "F/br", (hole, 3, 10), (0, -1, 0), 5.5, op="clear", size="M5")
    S.part("F/br", "Corner bracket 2020 (kit)", "bracket", "bought", "cast Al", CL.CutHoles(br, S.holes_of("F/br")),
           "F/frame", vendor="Amazon", pn="B0FK9W8KGW")
    # M5 x 8 through the 3 mm leg: the tip 5.0 under the slot face, the hammer nut's thread end (0..5), 1.1 off the core
    S.fastener("F/scr_a", "M5", "shcs", 8, (3, hole, 10), (-1, 0, 0), "F/frame", [("F/br", "F/br_a")],
               ("tnut", "F/rail", "F/rail_slot", nut))
    S.fastener("F/scr_b", "M5", "shcs", 8, (hole, 3, 10), (0, -1, 0), "F/frame", [("F/br", "F/br_b")],
               ("tnut", "F/cross", "F/cross_slot", nut))
    S.contact("F/br", "F/rail", "bracket leg on the rail's face", 0.05)
    S.contact("F/br", "F/cross", "bracket leg on the cross member's face", 0.05)
    S.contact("F/rail", "F/cross", "butt joint", 0.05)
    S.state("S0", "assembled")
    S.sequence("static", ["S0"])
    return S


# ---------------------------------------------------------------------------------------------- PEM tie
def PemTie(good=False):
    S = CL.Sub("T")
    S.mover("T/cass")
    stock = ".080 in" if good else ".040 in"
    t = CL.Gauge[stock]
    z0 = 20.0
    zt = z0 + t
    L = 16 if good else 12
    S.hole("T/pem", "T/sheet", (10, 10, zt), (0, 0, -1), 0.172 * 25.4, op="pem", size="M3", pem=("F-M3-1", t))
    S.part("T/sheet", "Cassette B left sheet foot", "plate", "laser", "5052-H32",
           CL.CutHoles(Box(0, 40, 0, 20, z0, zt), S.holes_of("T/sheet")), "T/cass", stock=stock, vendor="SendCutSend",
           pn="X1-bSheetL")
    S.hole("T/tie_h", "T/tie", (10, 10, 33.0), (0, 0, -1), 3.4, op="clear", size="M3")
    S.part("T/tie", "Cassette B bottom tie", "tie", "print", "PETG-CF",
           CL.CutHoles(Box(0, 40, 0, 20, zt, 33.0), S.holes_of("T/tie")), "T/cass", vendor="in house", pn="X1-bTieF",
           located_by="T/sheet")
    S.fastener("T/bTieFL", "M3", "shcs", L, (10, 10, 33.0), (0, 0, -1), "T/cass", [("T/tie", "T/tie_h")],
               ("pem", "T/sheet", "T/pem"))
    S.contact("T/tie", "T/sheet", "tie on the sheet's foot", 0.05)
    S.state("S0", "assembled")
    S.sequence("static", ["S0"])
    return S


# ---------------------------------------------------------------------------------------------- detent ball
def DetentBall(variant="flat"):
    S = CL.Sub("D")
    S.mover("D/deck")
    S.mover("D/slide", parent="D/deck", joint=("prismatic", (0, 1, 0)), pos_tol=0.2)
    S.mover("D/lift", parent="D/slide", joint=("prismatic", (0, 0, 1)), pos_tol=0.0)
    # the rail and the tray of the slot above are 'ref' here only so the fixture's long rail is not a P1S bed FAIL
    S.part("D/rail", "Deck rail", "rail", "ref", "PETG", Box(-60, 60, -100, 300, -5, 0), "D/deck")
    by = 100.0                                               # the ball at the pass position, outside the tray at rest
    bz = -2.3 if variant == "good" else -1.2                 # the first design: the 4 mm ball's top 0.8 over the rail top
    S.part("D/ball", "Detent ball 4 mm", "ball", "bought", "52100", Part.makeSphere(2.0, V(0, by, bz)), "D/deck",
           pn="NO_PN", note="fixture: stands for the first design's detent ball")
    S.part("D/tray", "Tray (printed PETG-CF)", "tray", "print", "PETG-CF", Box(-80, 80, -80, 80, 0, 3.0), "D/lift",
           vendor="in house", pn="X1-tray")
    S.payload("D/mask", "mask", located_by="D/tray")
    mtop = CL.Mask().BoundBox.ZMax
    zu = 3.0 + mtop + 2.3
    S.part("D/upper", "Tray of the slot above (fixed)", "tray", "ref", "PETG-CF", Box(-80, 80, -100, 300, zu, zu + 3),
           "D/deck")
    S.contact("D/tray", "D/rail", "tray slides on the deck rail", 0.05)
    S.contact("D/tray", "D/ball", "detent ball under the tray", 0.05)
    S.contact("D/mask", "D/tray", "mask seated on its tray", 0.05)
    S.contact("D/ball", "D/rail", "ball pressed in the rail", 60.0)
    lift = 0.7 if variant == "ride" else 0.0
    m = ("D/lift", App.Placement(V(0, 0, 3.0), App.Rotation()))
    S.state("P0", "tray at the rack", joints={"D/slide": 0.0}, payloads={"D/mask": m})
    S.state("P1", "tray over the ball", joints={"D/slide": by, "D/lift": lift}, payloads={"D/mask": m})
    S.state("P2", "tray at the pass", joints={"D/slide": 2 * by}, payloads={"D/mask": m})
    S.sequence("pull", ["P0", "P1", "P2"])
    return S


# ---------------------------------------------------------------------------------------------- misc rules
def Misc(good=False):
    S = CL.Sub("M")
    S.mover("M/base")
    drive = dict(motor="M/motor", kind="leadscrew", lead=2.0, dm=7.0, starts=1, speed=5.0, accel=200.0,
                 curve="17HS08-1004S", current_A=0.5)
    if good:
        drive.update(home=("M/sw", "M/lip", "M/flag", "H"), ends=("M/lip", "M/stopHi"))
    S.mover("M/lift", parent="M/base", joint=("prismatic", (0, 0, 1)), pos_tol=0.2, drive=drive)
    S.part("M/motor", "Stepper", "motor", "bought", "mixed", Box(-21, 21, -21, 21, -30, -8), "M/base",
           vendor="StepperOnline", pn="17HS08-1004S")
    S.part("M/flag", "Carriage", "carriage", "print", "PETG", Box(-10, 10, -10, 10, 0, 10), "M/lift", vendor="in house",
           pn="X1-car")
    S.part("M/stopLo", "Low stop", "stop", "print", "PETG", Box(-10, 10, 12, 20, -5, 0), "M/base", vendor="in house",
           pn="X1-stopLo")
    S.part("M/stopHi", "High stop", "stop", "print", "PETG", Box(-10, 10, 12, 20, 40, 45), "M/base", vendor="in house",
           pn="X1-stopHi")
    S.part("M/sw", "Home switch", "switch", "bought", "mixed", Box(-9, -6, -5, 5, -6, 0.5), "M/base", vendor="Mouser",
           pn="653-D2F01FD3")
    S.contact("M/flag", "M/sw", "carriage presses its home switch", 20.0)
    # the flag sits on the lip at home
    S.part("M/lip", "Low stop lip", "stop", "print", "PETG", Box(-5, 5, -2, 2, -5, 0), "M/base", vendor="in house",
           pn="X1-lip")
    S.contact("M/flag", "M/lip", "carriage on its hard stop", 0.05)
    S.state("H", "home", joints={"M/lift": 0.0})
    S.state("T", "top", joints={"M/lift": 25.0})
    S.sequence("run", ["H", "T", "H"])
    S.margin("M/tab", 2.0 if good else 1.2, 1.5, "x", inputs=[("load", 37.0, "head crash 110 N / 3", "CALC"),
                                                         ("yield", 193.0, "5052-H32", "ASSUMED")])
    S.owed("first print of the stop lips", "print_test", blocks=["margin:M/tab"])
    if not good:
        S.owed("the lift may hit the stop", "design")
    return S


# ---------------------------------------------------------------------------------------------- between-sample clash
def Lever(r_block=40.0):
    """A 50 long arm turns 90 deg about z; a block sits at 45 deg. Both states are clear; at r 40 the arm passes
    through the block between them (the sampler must find it), at r 60 it does not."""
    S = CL.Sub("L")
    S.mover("L/base")
    S.mover("L/arm", parent="L/base", joint=("revolute", (0, 0, 0), (0, 0, 1)), pos_tol=0.1)
    S.part("L/lever", "Arm", "lever", "print", "PETG", Box(0, 50, -2, 2, 0, 4), "L/arm", vendor="in house",
           pn="X1-lever")
    c = r_block / math.sqrt(2.0)
    S.part("L/block", "Block", "block", "print", "PETG", Box(c - 2, c + 2, c - 2, c + 2, 0, 4), "L/base",
           vendor="in house", pn="X1-block")
    S.state("A0", "arm at 0 deg", joints={"L/arm": 0.0})
    S.state("A1", "arm at 90 deg", joints={"L/arm": 90.0})
    S.sequence("swing", ["A0", "A1"])
    return S


# ---------------------------------------------------------------------------------------------- screw off its hole
def OffHole(dx=0.5):
    """PemTie's corrected joint with the screw moved dx off the hole table's axis."""
    S = PemTie(True)
    f = S.Fasts["T/bTieFL"]
    f.P0 = f.P0 + V(dx, 0, 0)
    return S


# ---------------------------------------------------------------------------------------------- heads and washers
def Heads(case):
    """One M5 screw through a 10 plate into a nut under it. washer: p0 is the head's seat, the washer's top (z 11.0);
    washer_p0: p0 on the plate (z 10), so the washer is drawn inside the plate. flat: sunk in its countersink;
    flat_proud: 0.5 over it; flat_uncut: no countersink in the plate; flat_deep: the countersink 1.0 too deep."""
    S = CL.Sub("H")
    S.mover("H/m")
    flat = case.startswith("flat")
    op = "csk" if flat and case != "flat_uncut" else "clear"
    S.hole("H/h", "H/plate", (0, 0, 10), (0, 0, -1), 5.5, op=op, size="M5")
    plate = CL.CutHoles(Box(-15, 15, -15, 15, 0, 10), S.holes_of("H/plate"))
    if case == "flat_deep":
        plate = plate.cut(CL.HoleTool(CL.Rec(P=V(0, 0, 9), Axis=V(0, 0, -1), Dia=5.5, Depth=None, Op="csk", Size="M5",
                                             Cbore=None, SlotDir=None, SlotLen=0.0), extra=1.0))
    S.part("H/plate", "Plate", "plate", "machined", "6061-T6", plate, "H/m", vendor="SendCutSend", pn="X1-plate")
    wt = CL.NutWasher["M5"][1]
    z = {"washer": 10.0 + wt, "flat_proud": 10.5}.get(case, 10.0)
    S.fastener("H/scr", "M5", "fhcs" if flat else "shcs", 20, (0, 0, z), (0, 0, -1), "H/m", [("H/plate", "H/h")],
               ("nut", "ISO4032"), washers=[] if flat else [("head", "M5")])
    S.contact("H/scr#nut", "H/plate", "nut on the plate", 0.05)
    if not flat:
        S.contact("H/scr#washer_head", "H/plate", "washer on the plate", 0.05)
    S.state("S0", "assembled")
    S.sequence("static", ["S0"])
    return S


def SameId():
    """Misc(True) with a screw that takes the id of its low stop's lip."""
    S = Misc(True)
    S.fastener("M/lip", "M3", "shcs", 8, (60, 0, 0), (0, 0, -1), "M/base", [], ("nut", "ISO4032"))
    return S


def Guide():
    """Misc(True) with a rod 0.5 off the carriage, listed as a contact: no FAIL, but the report names the 0.5."""
    S = Misc(True)
    S.part("M/rod", "Guide rod", "rod", "bought", "303 SS", Box(10.5, 13.5, -3, 3, -5, 45), "M/base", vendor="McMaster-Carr",
           pn="4143N13")
    S.contact("M/flag", "M/rod", "the rod guides the carriage with 0.5 play", 0.05)
    return S


# ---------------------------------------------------------------------------------------------- a cross-lying pin
def CrossPin(case):
    """A 6 mm pin along x rises 100. Both end states are 40 or more from everything. The first sweep routine read the
    block in its path as 5.0 clear, because the round pin's swept prism had no side walls."""
    S = CL.Sub("X")
    S.mover("X/base")
    S.mover("X/lift", parent="X/base", joint=("prismatic", (0, 0, 1)), pos_tol=0.1)
    S.part("X/pin", "Cross pin 6 mm", "pin", "bought", "steel", Part.makeCylinder(3, 20, V(-10, 0, 0), V(1, 0, 0)), "X/lift",
           vendor="McMaster-Carr", pn="X1-pin", tol=0.05)
    if case == "hit":
        S.part("X/block", "Block", "block", "print", "PETG", Box(0, 5, -2.5, 2.5, 48, 53), "X/base", vendor="in house",
               pn="X1-block")
    else:
        y = {"mask_1p9": 4.9, "clear": 5.0}[case]
        S.payload("X/mask", "mask", solid=Box(-30, 30, 0, 60, 0, 5))
    pl = {} if case == "hit" else {"X/mask": ("X/base", App.Placement(V(0, y, 48), App.Rotation()))}
    S.state("LO", "pin low", joints={"X/lift": 0.0}, payloads=pl)
    S.state("HI", "pin high", joints={"X/lift": 100.0}, payloads=pl)
    S.sequence("rise", ["LO", "HI"])
    return S


# ---------------------------------------------------------------------------------------------- required states
def Disc(z):
    return App.Placement(V(0, 0, z), App.Rotation())


def StackSub(prefix="P", n=10, held=None, post_x=None, rest=True):
    """A fixed stack of n discs, r 20, 5 high, at pitch 5 (standing for cartridges); 'held' of them in the only state. A
    post from z 30 up stands at post_x."""
    S = CL.Sub(prefix)
    S.mover(prefix + "/m")
    ids = [S.payload("%s/c%02d" % (prefix, i), "cartridge", solid=Part.makeCylinder(20, 5)) for i in range(n)]
    for a, b in zip(ids, ids[1:]):
        S.contact(a, b, "stack neighbors", 0.05)
    if post_x is not None:
        S.part(prefix + "/post", "Post", "post", "print", "PETG", Box(post_x, post_x + 10, -5, 5, 30, 100), prefix + "/m",
               vendor="in house", pn="X1-post")
    S.state("FULL" if prefix == "P" else prefix + "_FULL", "stack", payloads={
        k: (prefix + "/m", Disc(5.0 * i)) for i, k in enumerate(ids[:n if held is None else held])})
    S.sequence(prefix + "_static", [list(S.States)[0]])
    S.cover("stack_full", payloads=[prefix + "/c*"], count=n, why="the post meets the upper half of the stack only")
    if rest:
        S.rest(list(S.States)[0])
    return S


def Stack(case):
    return StackSub(held=4 if case == "short" else None, post_x=25.0 if case == "clear" else 15.0)


def Press(case):
    """A head parked beside a deck's way ('hit': 1 into it), and the deck rising past it. 'still': the deck never moves
    while the head is there, so the swept cover FAILs."""
    S = CL.Sub("H")
    S.mover("H/head", joint=("prismatic", (1, 0, 0)), pos_tol=0.1)
    S.mover("H/deck", joint=("prismatic", (0, 0, 1)), pos_tol=0.1)
    S.part("H/ring", "Head ring", "head", "ref", "mixed", Part.makeCylinder(20, 10, V(0, 0, 50)), "H/head")
    S.part("H/arm", "Deck arm", "deck", "print", "PETG", Box(19, 40, -5, 5, 0, 4), "H/deck", vendor="in house", pn="X1-arm")
    at = -10.0 if case == "clear" else 0.0
    S.state("AWAY", "head away, deck low", joints={"H/head": -100.0})
    S.state("LO", "head at the press, deck low", joints={"H/head": at})
    S.state("HI", "deck high", joints={"H/head": -100.0 if case == "still" else at, "H/deck": 100.0})
    S.sequence("press", ["AWAY", "LO", "AWAY", "HI"] if case == "still" else ["AWAY", "LO", "HI"])
    S.cover("deck_travel_during_press", joints={"H/head": at}, swept=("H/deck", 0.0, 100.0))
    return S


def Carried(case):
    """A fork that runs out and back with two seats: disc a rides it over 0..60, disc b over 40..100. Together they cover
    0..100. 'racked': b stays in its rack while the fork runs its part empty, so the cover FAILs."""
    S = CL.Sub("K")
    S.mover("K/rack")
    S.mover("K/fork", joint=("prismatic", (0, 1, 0)), pos_tol=0.1)
    for k in "ab":
        S.payload("K/mask_" + k, "mask", solid=Part.makeCylinder(10, 3))
    ra, rb = ("K/rack", Disc(0)), ("K/rack", App.Placement(V(0, 100, 0), App.Rotation()))
    on = ("K/fork", Disc(0))
    S.state("A0", "a on the fork at its rack", joints={"K/fork": 0.0}, payloads={"K/mask_a": on, "K/mask_b": rb})
    S.state("A60", "a carried to 60", joints={"K/fork": 60.0}, payloads={"K/mask_a": on, "K/mask_b": rb})
    b = on if case == "both" else ("K/rack", App.Placement(V(200, 100, 0), App.Rotation()))
    S.state("B100", "b on the fork at its rack", joints={"K/fork": 100.0}, payloads={"K/mask_b": b})
    S.state("B40", "b carried to 40", joints={"K/fork": 40.0}, payloads={"K/mask_b": b})
    S.sequence("a", ["A0", "A60"])
    S.sequence("b", ["B100", "B40"])
    S.cover("fork_travel_with_mask", payloads=["K/mask_*"], count=1, carrier="K/fork", swept=("K/fork", 0.0, 100.0))
    return S


def Travel(high):
    S = Misc(True)
    S.Movers["M/lift"].Drive["travel"] = (0.0, high)
    return S


def Rest(case):
    """A deck that rises from z -60 to 100 beside the stack of sub P, reaching 1 into its radius ('clear': 5 outside)."""
    S = CL.Sub("Q")
    S.mover("Q/deck", joint=("prismatic", (0, 0, 1)), pos_tol=0.1)
    x = 25.0 if case == "clear" else 19.0
    S.part("Q/arm", "Deck arm", "deck", "print", "PETG", Box(x, x + 20, -5, 5, 0, 4), "Q/deck", vendor="in house",
           pn="X1-arm")
    S.state("LO", "deck low", joints={"Q/deck": -60.0})
    S.state("HI", "deck high", joints={"Q/deck": 100.0})
    S.sequence("rise", ["LO", "HI"])
    S.cover("deck_past_stack", payloads=["P/c*"], count=10, swept=("Q/deck", -60.0, 100.0))
    S.rest("LO")
    return [StackSub(rest=case != "norest"), S]


# ---------------------------------------------------------------------------------------------- shared constants
def TNutRules(case):
    """'long': M5 x 10 bottoms on the core; 'rollin': a roll-in nut; 'old': the v1 tuple with its own slot numbers;
    'param': a sub that states a different lip."""
    if case == "long":
        S = CornerBracket(12.5)
        for k in ("F/scr_a", "F/scr_b"):
            S.Fasts[k].L = 10.0
        return S
    if case == "rollin":
        return CornerBracket(12.5, nut="B0DX7B5ZNN")
    if case == "old":
        S = CornerBracket(12.5)
        S.Fasts["F/scr_a"].End = ("tnut", "F/rail", "F/rail_slot", 1.8, 3.0, 8.0)
        return S
    S = CornerBracket(12.5)
    S.param("Slot2020Lip", 2.0, "mm", "fixture: a sub that measured its own lip")
    return S


# ---------------------------------------------------------------------------------------------- engagement (CONTRACT 7a)
def Engage(gap=0.6):
    """A tine moves in under a mask resting on two comb pins with 'gap' (tine top to mask underside), lifts it off by
    1.0 and withdraws; a mask above at 2.6. Tolerances: tine print 0.20, mask 0.20, movers 0.20 each (y and z): at 0.6
    the worst case is -0.20 (FAIL at an allowance of 0.10), at 1.0 it is 0.20 (pass). The box stands for the mask."""
    S = CL.Sub("E")
    S.mover("E/base")
    S.mover("E/fy", parent="E/base", joint=("prismatic", (0, 1, 0)), pos_tol=0.2)
    S.mover("E/fz", parent="E/fy", joint=("prismatic", (0, 0, 1)), pos_tol=0.2)
    for i, x in enumerate((-50, 50)):
        S.part("E/pin%d" % i, "Comb pin", "comb", "print", "PETG", Box(x - 3, x + 3, -5, 5, -10, 0), "E/base",
               vendor="in house", pn="X1v2-pin")
    S.part("E/tine", "Fork tine", "tine", "print", "PETG-CF", Box(-10, 10, -40, 40, -gap - 3, -gap), "E/fz",
           vendor="in house", pn="X1v2-tine")
    S.payload("E/mask", "mask", solid=Box(-60, 60, -60, 60, 0, 5))
    S.payload("E/above", "mask", solid=Box(-60, 60, -60, 60, 0, 5))
    on_base = ("E/base", App.Placement(V(0, 0, 0), App.Rotation()))
    on_fork = ("E/fz", App.Placement(V(0, 0, -gap), App.Rotation()))
    above = ("E/base", App.Placement(V(0, 0, 8.6), App.Rotation()))
    S.engage("E/pin0", "E/mask", "mask rests on its comb", 0.05, ["R", "A", "T"], 0.1)
    S.engage("E/pin1", "E/mask", "mask rests on its comb", 0.05, ["R", "A", "T"], 0.1)
    S.engage("E/tine", "E/mask", "tine lifts its own mask", 0.05, ["T", "S", "O"], 0.1)
    S.state("R", "fork out, mask on the comb", joints={"E/fy": -150.0}, payloads={"E/mask": on_base, "E/above": above})
    S.state("A", "fork in under the mask", joints={"E/fy": 0.0}, payloads={"E/mask": on_base, "E/above": above})
    S.state("T", "fork touches the mask", joints={"E/fz": gap}, payloads={"E/mask": on_base, "E/above": above})
    S.state("S", "mask lifted 1.0", joints={"E/fz": gap + 1.0}, payloads={"E/mask": on_fork, "E/above": above})
    S.state("O", "fork out with the mask", joints={"E/fy": -150.0, "E/fz": gap + 1.0},
            payloads={"E/mask": on_fork, "E/above": above})
    S.sequence("pick", ["R", "A", "T", "S", "O"])
    return S

