"""The control box's bare 24 V supply board: its sizes, and the printed cover's place, in one file (issue #581).

THIS IS THE ONE FILE TO EDIT when the owner has measured the board. Change a value, and set its state from
ASSUMED to MEASURED. tools/build_psu_cover.py builds the printed cover from it, and tools/draw_wiring.py takes
the board, the cover's outside, its fan and its openings from it. Nothing else holds a copy.

While a single value is ASSUMED, the cover's files carry FIT_ONLY_NOT_FOR_USE in their names and the parts carry
the words, engraved.

The board can hold about 340 V DC, also for a time after unplugging. It stays unpowered until the finished cover,
printed in a V-0 rated material, is screwed on.

Axes, as in tools/draw_wiring.py: x from the box's front to its back, y from the left wall to the right wall.
Heights are over the TOP of the base plate. All in mm. Seen from the box's front, "left" is low y, "right" is high y.
Plain Python: nothing is imported, so any tool can read it.
"""

MEASURED, ASSUMED = "MEASURED", "ASSUMED"

# name: (value, state, how to measure it). None in a place means "not measured yet: put it where it fits best".
# "Live" is every bare metal part, solder joint, track or component that is not proven to be earthed.
Board = {
    # The way it lies in the box. The cover is drawn for this one way and for no other.
    "TerminalEdge": ("back", ASSUMED, "the board's edge with the terminals: front, back, left or right"),
    "Fins": ("across", ASSUMED, "the heatsink's fins run across (left to right, as the air does) or along (front to back)"),
    "Length": (210.0, ASSUMED, "board alone, front to back (the long side, x)"),
    "Width": (111.0, ASSUMED, "board alone, left to right (the short side, y)"),
    "FrontGap": (None, ASSUMED, "inside of the bottom ring's front rail to the board's front edge"),
    "RightGap": (None, ASSUMED, "inside of the bottom ring's right rail to the board's right edge"),
    # What reaches past the board's edge on each side, live or not: a heatsink, a terminal block, a coil. 0 if nothing.
    "PastFront": (0.0, ASSUMED, "furthest part past the board's front edge"),
    "PastBack": (0.0, ASSUMED, "furthest part past the board's back edge, with the wires' lugs on: their bare metal counts"),
    "PastLeft": (0.0, ASSUMED, "furthest part past the board's left edge"),
    "PastRight": (0.0, ASSUMED, "furthest part past the board's right edge"),
    # From the board's edge inward to the nearest live part. Negative if live metal reaches past the edge.
    "LiveFront": (0.0, ASSUMED, "board's front edge inward to the nearest live part"),
    "LiveBack": (0.0, ASSUMED, "board's back edge inward to the nearest live part; minus if a terminal or a wire's lug reaches past it"),
    "LiveLeft": (0.0, ASSUMED, "board's left edge inward to the nearest live part"),
    "LiveRight": (0.0, ASSUMED, "board's right edge inward to the nearest live part"),
    # Beside the fan the openings need Air to live parts even where the rest of the wall is lined with film.
    "FanStretch": (145.0, ASSUMED, "how much of the board, from its front edge, the next value covers"),
    "LiveRightAtFan": (0.0, ASSUMED, "as LiveRight, but on that stretch only, the earthed heatsink not counted"),
    # Heights over the top of the base plate.
    "Standoff": (12.0, MEASURED, "standoffs under the board (owner, 2026-12-22)"),
    "BoardThick": (1.6, ASSUMED, "the bare board's thickness"),
    "TailLength": (3.0, ASSUMED, "longest solder tail under the board"),
    "SinkTop": (58.0, ASSUMED, "base plate to the top of the added heatsink"),
    "PartTop": (62.0, ASSUMED, "base plate to the top of the tallest part, the heatsink included"),
    "TerminalTop": (32.0, ASSUMED, "base plate to the top of the terminal block"),
    "LowestAbove": (87.5, ASSUMED, "base plate to the lowest thing over the board (as drawn: the mid ring's bracket)"),
    "RingUnder": (86.0, ASSUMED, "base plate to the underside of the mid ring's right rail: the lower panel's opening ends there"),
    "RingFrontIn": (0.0, ASSUMED, "how far the mid ring's front rail stands further in, over the board, than the bottom ring's; minus: further out"),
    "RingRightIn": (0.0, ASSUMED, "the same of the right rails"),
    "BracketLeg": (18.0, ASSUMED, "a frame corner bracket: length of one leg (for the box's drawing, the cover does not use it)"),
    # Along the board, from its front edge; across it, from its left and right edges.
    "SinkFrom": (20.0, ASSUMED, "board's front edge to the heatsink's front end"),
    "SinkTo": (110.0, ASSUMED, "board's front edge to the heatsink's back end"),
    "SinkLeft": (25.0, ASSUMED, "board's left edge to the heatsink's left side"),
    "SinkRight": (12.0, ASSUMED, "board's right edge to the heatsink's right side"),
    "SinkEarthed": ("yes", ASSUMED, "heatsink passed the meter check and has its own earth wire: yes or no"),
    "TerminalLength": (20.0, ASSUMED, "depth of the terminal block, from the board's back edge toward the front"),
}

# The points a meter's probe must reach through the hatch, one pair for each large capacitor:
# (what, from the board's front edge, from the board's right edge, height over the base plate).
CapPoints = [
    ("C1 +", 142.0, 22.0, 15.0),
    ("C1 -", 142.0, 32.0, 15.0),
    ("C2 +", 160.0, 22.0, 15.0),
    ("C2 -", 160.0, 32.0, 15.0),
]
CapPointsState = ASSUMED

# The board's mounting holes: (from the front edge, from the right edge, diameter, "earth" if its ring reads 0 ohm to FG, else
# "live"). For the base plate's drawing.
MountHoles = [(5.0, 5.0, 3.5, "live"), (5.0, 106.0, 3.5, "live"), (205.0, 5.0, 3.5, "live"), (205.0, 106.0, 3.5, "live")]
MountHolesState = ASSUMED

# The wires on the supply's terminals, for the exits in the terminal cover: (name, outside diameter over the insulation),
# left to right, 12 AWG THHN as on sheet 2A. The heatsink's own earth wire leaves beside FG. The 24 V wires and the mains
# wires leave in two groups; each group's middle is given from the board's right edge.
Wires24 = [("V+a", 3.3), ("V+b", 3.3), ("V-a", 3.3), ("V-b", 3.3)]
WiresMains = [("heatsink earth", 3.3), ("FG", 3.3), ("N", 3.3), ("L", 3.3)]
Wires24At, WiresMainsAt = 75.0, 27.0
WiresState = ASSUMED

# The cover's rules (issue #581 and the control box lead, 2026-12-23). Decisions, not sizes of the board.
Air = 10.0             # from a live part to the cover, to a screw or insert, and to every opening
AirFilm = 3.0          # the least, where V-0 film is fixed to the wall. An opening needs Air to live metal, film or not
FilmT = 0.43           # that film: McMaster 1451T11, 0.017 in, UL 94 V-0
Gap = 2.0              # from anything of the board, live or not, to the cover, its tongue included
Wall = 3.0             # every wall, printed solid
Around = 1.0           # free round the cover, to the parts beside it
Above = 4.0            # free over the cover, to the lowest bracket or ring
LeftFrom = 30.0        # the left wall's openings start here: the wires beside it are tied and stand 25 high
# A corner screw comes from under the base plate into an M3 heat-set insert (the operator panel's: 4.0 long, 5.0 across, in
# a 4.2 hole). ScrewIn is its axis from the cover's outer faces: Wall outside the hole. InsertLeast is the least air from
# the insert to live metal, with film over its boss. From ScrewClean on, axis to live metal, the boss needs no film.
CoverScrew = "M3 x 6 pan head, from under the base plate"
ScrewHole, ScrewHead = 3.4, 2.4                       # its hole in the base plate; its head below the plate
InsertL, InsertD, InsertHole, ScrewWall = 4.0, 5.0, 4.2, 1.6
Boss = InsertHole / 2 + ScrewWall
ScrewIn = Wall + InsertHole / 2
InsertLeast = 5.0
ScrewClean = Air + Boss
Plenum = 40.0          # at most this much more room on the right of a narrow board, so that the hood ends close to the fan
FrontMore = 45.0       # at most this much more in front of a short board, for the right wall's slots
FanSize, FanThick, FanUp = 60.0, 20.0, 53.0           # 24 V DC, blowing out; their centres over the base plate
FanCount, FanGap, FanFromRing = 2, 1.0, 24.0          # side by side; the front ring's inside face to the first frame (corner brackets)
FanClear = 0.5                                        # from the last frame to where the hatch's pad begins to stand out
FanHole = 58.0                                        # each guard's round opening in the panel
FanPitch = 50.0                                       # its screw holes; the guard is a pattern cut into the panel
# The two pieces' joint, the hatch and the air slots.
Lap, Slit, Play, Root, BehindTerminals = 12.0, 0.3, 0.8, 4.0, 3.0   # Play holds the film folded round the tongue's end
PadT, HatchT, HatchLap, HatchMin, HatchZ0, HatchScrewIn = 5.0, 4.0, 8.0, 40.0, 21.0, 4.5
HatchLeast = 22.0                                     # the narrowest opening for one probe at a time
HatchPlug, HatchPlay = 3.0, 0.3                       # the hatch's rim reaches this far into its opening: seam = lap + rim, 10 or more
# The way in. The hatch's pad stands PadT out, further than the 1 left beside the mid ring's right rail. With that ring on,
# the hood comes down PadT further left, moves right with its foot just over the wires beside K2 and K3, and goes down.
LaneTall, WayClear = 25.4, 1.0
DriverRoom = 120.0                                    # free to the right of the hatch for a screwdriver, panel off
SlotW, Rib, SlotL, AreaRight = 4.0, 3.0, 60.0, 6000.0         # AreaRight: as much as fits, up to this
RibFan = 2.0                                          # between the slots in front of the fans: a panel guard stands outside them
CrossBar = 2.0                                        # the upright across the middle of each fan (control box lead)
AreaLeast = 2800.0                                    # mm2 of slots on each side
FanLeast = 1000.0                                     # mm2 of them straight in front of each fan's opening
WindowFrom = 20.0                                     # the bottom ring's top: the lower panel's opening starts there
Sides = ("front", "back", "left", "right")


def Value(name):
    return Board[name][0]


def Assumed():
    """The names still ASSUMED, or with no value at all. An empty list means that the cover is built for the real board."""
    out = [k for k, (value, state, _) in Board.items() if state != MEASURED or value is None]
    out += [n for n, state in (("CapPoints", CapPointsState), ("MountHoles", MountHolesState), ("Wires", WiresState))
            if state != MEASURED]
    return out


def Rows(z0, z1, w, rib):
    out = []
    while z0 + w <= z1 + 1e-6:
        out.append((z0, z0 + w))
        z0 += w + rib
    return out


def Segments(a0, a1, longest, rib):
    """The run a0 to a1 as equal slots of at most longest, rib between them."""
    n = max(1, int(-(-(a1 - a0 + rib - 1e-9) // (longest + rib))))
    each = (a1 - a0 - (n - 1) * rib) / n
    return [(a0 + i * (each + rib), a0 + i * (each + rib) + each) for i in range(n)]


def CoverOutside(room, sizes=None, caps=None, design=None):
    """The cover's place in room (x0, y0, x1, y1), the faces of what stands round it; Around is kept from each. A dict with
    board, outline (with what reaches past its edges), lives [boxes that hold every live part, seen from above],
    box (the cover's outer faces x0, y0, x1, y1), height, off {side: outer face to the outline}, film [sides whose wall needs
    film], screws [(x, y, film, insert to live metal)], fans [(x, y, z) of each centre], fan (the middle of the pair), ringOff (the hood only goes in with the mid ring off), joint (x), root (x),
    hatch {box: x0, z0, x1, z1 of the plate; opening: the same of the hole; face: y of its outside}, grille (x0, x1),
    slots {side: [(a0, z0, a1, z1)]}, area {side: mm2}, fanArea (mm2 of the right slots straight in front of the fans), why [plain reasons why it does not fit; empty if it does], sizes.
    A cover over low parts grows, while there is room above it, until its slots are large enough.
    sizes overrides values of Board by name, caps the CapPoints, design the slots' and the hatch's numbers."""
    v = {k: row[0] for k, row in Board.items()}
    v.update(sizes or {})
    d = {"SlotW": SlotW, "Rib": Rib, "RibFan": RibFan, "CrossBar": CrossBar, "SlotL": SlotL, "AreaRight": AreaRight, "HatchLap": HatchLap, "HatchZ0": HatchZ0, "Lap": Lap, "Grow": 0.0}
    d.update({k: x for k, x in (design or {}).items() if k in d})
    x0, y0, x1, y1 = room
    x0, y0, x1, y1 = x0 + Around, y0 + Around, x1 - Around, y1 - Around
    past = {s: max(0.0, v["Past" + s.capitalize()], -v["Live" + s.capitalize()]) for s in Sides}
    inside = {s: v["Live" + s.capitalize()] for s in Sides}
    if v["SinkEarthed"] != "yes":                                         # then the heatsink itself is live
        for s, a in (("front", v["SinkFrom"]), ("back", v["Length"] - v["SinkTo"]), ("left", v["SinkLeft"]), ("right", v["SinkRight"])):
            inside[s] = min(inside[s], a)
    past = {s: max(past[s], -inside[s]) for s in Sides}
    inn = {s: past[s] + inside[s] for s in Sides}                         # the outline's edge to the nearest live part
    lx, ly = v["Length"] + past["front"] + past["back"], v["Width"] + past["left"] + past["right"]
    free = {s: Gap + (Play + Wall if s in ("left", "right") else 0.0) for s in Sides}      # left and right, the tongue stands inside
    wish = {s: Wall + max(Air - inn[s], free[s]) for s in Sides}
    tongue = {s: Play + Wall if s in ("left", "right") else 0.0 for s in Sides}
    least = {s: Wall + max(tongue[s] + FilmT + AirFilm - inn[s], free[s]) for s in Sides}
    why = []

    def Other(o, sideO, side):
        """The least offset on side that clears the corner screw without film, for the offset o on sideO."""
        a, b = max(0.0, o + inn[sideO] - ScrewIn), max(0.0, o - ScrewIn)
        return max(wish[side], ScrewIn - inn[side] + max(0.0, ScrewClean ** 2 - a * a) ** 0.5,
                   ScrewIn + max(0.0, (Boss + Gap) ** 2 - b * b) ** 0.5)

    spareX, spareY = x1 - x0 - lx, y1 - y0 - ly
    if v["FrontGap"] is None:
        back = wish["back"] + max(0.0, (spareX - wish["front"] - wish["back"]) / 2)
        back = min(back, max(Other(wish[t], t, "back") for t in ("left", "right")))       # the rest of the room goes to the front
        front = spareX - back
    else:
        front = v["FrontGap"] - Around - past["front"]
        back = spareX - front
    offX = {s: min(o, max(Other(wish[t], t, s) for t in ("left", "right"))) for s, o in (("front", front), ("back", back))}
    wantL = max(Other(offX[s], s, "left") for s in ("front", "back"))
    if v["RightGap"] is None:
        left = min(wantL, wish["left"] + max(0.0, (spareY - wish["left"] - wish["right"]) / 2))
        right = spareY - left
    else:
        right = v["RightGap"] - Around - past["right"]
        left = spareY - right
    offX["front"] = max(offX["front"], min(front, offX["front"] + FrontMore))
    have = {"front": front, "back": back, "left": left, "right": right}
    out = (x0 + front, y0 + left, x0 + front + lx, y0 + left + ly)
    off = dict(offX, left=min(left, wantL), right=min(right, wish["right"] + Plenum))
    film = []
    for s in Sides:
        o = off[s]
        need = least[s] if s in ("front", "right") else wish[s]
        if o < need - 1e-6:
            why.append("%s side: %.1f from the board's outside to what stands there, %.1f is the least%s"
                       % (s, have[s] + Around, need + Around, ", even with film" if s in ("front", "right") else
                          ": this wall has openings all along and cannot take film"))
        elif o < wish[s] - 1e-6:
            film.append(s)
    box = (out[0] - off["front"], out[1] - off["left"], out[2] + off["back"], out[3] + off["right"])
    board = (out[0] + past["front"], out[1] + past["left"], out[2] - past["back"], out[3] - past["right"])
    # two boxes hold the live parts: all of it, and beside the fan one that may stay further from the right edge
    atFan = v["LiveRightAtFan"] if v["SinkEarthed"] == "yes" else min(v["LiveRightAtFan"], v["SinkRight"])
    if v["LiveRightAtFan"] < v["LiveRight"] - 1e-6:
        why.append("LiveRightAtFan (%.1f) is less than LiveRight (%.1f), which holds for the whole edge: measure again"
                   % (v["LiveRightAtFan"], v["LiveRight"]))
    xf = board[0] + min(v["FanStretch"], v["Length"])
    live = (out[0] + inn["front"], out[1] + inn["left"], out[2] - inn["back"], out[3] - inn["right"])
    lives = [live] if atFan <= inside["right"] + 1e-6 or xf >= live[2] else [(xf,) + live[1:], live[:3] + (board[3] - atFan,)]
    screws = []
    for sx, cx in (("front", box[0] + ScrewIn), ("back", box[2] - ScrewIn)):
        for sy, cy in (("left", box[1] + ScrewIn), ("right", box[3] - ScrewIn)):
            def Far(q):
                a = max(0.0, q[0] - cx if sx == "front" else cx - q[2])
                b = max(0.0, q[1] - cy if sy == "left" else cy - q[3])
                return (a * a + b * b) ** 0.5
            toLive = min(Far(q) for q in lives)
            if toLive - InsertD / 2 < InsertLeast - 1e-6:
                why.append("%s %s screw: its insert would be %.1f from live metal, %.0f is the least, even with film"
                           % (sx, sy, toLive - InsertD / 2, InsertLeast))
            elif Far(out) < Boss + Gap - 1e-6:
                why.append("%s %s screw: no room for its boss beside the board's corner" % (sx, sy))
            screws.append((cx, cy, toLive < ScrewClean - 1e-6, toLive - InsertD / 2))
    top = max(v["PartTop"], v["SinkTop"])
    height = top + Air + Wall + d["Grow"]
    if height + Above > v["LowestAbove"] + 1e-6:
        why.append("height: the cover's top is at %.1f and wants %.0f free over it, the lowest thing above is at %.1f"
                   % (height, Above, v["LowestAbove"]))
    if v["TerminalEdge"] != "back":
        why.append("the terminals are at the %s edge: this cover has them at the back, by the mains duct" % v["TerminalEdge"])
    if v["Fins"] != "across":
        why.append("the heatsink's fins run %s: the air crosses from left to right and needs fins that run across" % v["Fins"])

    # ---- the joint: the tongue stops short of the terminals
    joint = board[2] - v["TerminalLength"] - BehindTerminals - d["Lap"]
    root = joint - Root - Play - Wall
    half = (FanCount * FanSize + (FanCount - 1) * FanGap) / 2                   # of the row of fans
    fanLow = room[0] + FanFromRing + half                                       # its middle, as far to the front as it goes
    # ---- the hatch, over the capacitor points, between the bottom ring and the mid ring
    m = d["HatchLap"]
    hz0, hz1 = d["HatchZ0"], min(height, v["RingUnder"] - Above, v["RingUnder"] - WayClear - LaneTall - WayClear)
    capX = [board[0] + p[1] for p in (caps or CapPoints)]
    wide = max(HatchMin, max(capX) - min(capX) + 20.0)
    hx1 = min((max(capX) + min(capX)) / 2 + wide / 2, joint - 1.0 - m)
    hx0 = max(hx1 - wide, fanLow + half + FanClear + PadT + m)
    tall = hz1 - hz0 - 2 * m
    if tall < 15.0 or hx1 - hx0 < HatchLeast:
        why.append("hatch: only %.0f x %.0f left for its opening behind the fans, %.0f x 15 is the least" % (hx1 - hx0, tall, HatchLeast))
        tall, hx1 = max(tall, 15.0), max(hx1, hx0 + HatchLeast)
    elif min(capX) < hx0 - 4.0 or max(capX) > hx1 + 4.0:                       # a probe may lean a little
        why.append("hatch: its opening behind the fans runs from %.0f to %.0f over the board, the capacitor points from %.0f to %.0f"
                   % (hx0 - board[0], hx1 - board[0], min(capX) - board[0], max(capX) - board[0]))
    fanX = max(fanLow, min(board[0] + (v["SinkFrom"] + v["SinkTo"]) / 2, hx0 - m - PadT - FanClear - half))
    fans = [(fanX - half + FanSize / 2 + i * (FanSize + FanGap), room[3] + FanThick / 2, FanUp) for i in range(FanCount)]
    hatch = {"box": (hx0 - m, hz0, hx1 + m, hz0 + tall + 2 * m), "opening": (hx0, hz0 + m, hx1, hz0 + m + tall),
             "face": box[3] + PadT + HatchT}
    # ---- the air slots: in on the left and at the front, out on the right toward the fan
    slots = {"left": [], "right": [], "front": []}
    w, rib, long_ = d["SlotW"], d["Rib"], d["SlotL"]
    rows = Rows(WindowFrom + 2.0, min(height - Wall - 1.0, v["RingUnder"] - 1.0), w, rib)
    roof = min(height - Wall - 1.0, v["RingUnder"] - 1.0)
    fanRows = Rows(WindowFrom + 2.0, roof, w, min(rib, d["RibFan"]))
    fanRows = [(a + roof - fanRows[-1][1], b + roof - fanRows[-1][1]) for a, b in fanRows]      # as high as they go: the fans reach higher
    span = d["AreaRight"] / (len(fanRows) * w) + 2 * rib
    lim = [box[0] + Wall + 3.0, hx0 - m - PadT - rib]
    if "right" in film:
        lim[1] = min(lim[1], xf - 2 * Air)                    # Air without film past the slots, then film before the live parts
        clear = off["right"] - Wall + past["right"] + atFan
        if clear < Air - 1e-6:
            why.append("right side: live metal beside the fan is %.1f from the slots, %.0f wanted; film cannot help at an opening"
                       % (clear, Air))
    a0 = min(max(fanX - span / 2, lim[0]), max(lim[1] - span, lim[0]))
    grille = (a0, min(a0 + span, lim[1]))
    if grille[1] - grille[0] > 5.0:
        # uprights: one before the first fan's opening, one between the fans, and a thin one across the middle of each fan,
        # which stiffens the bars between the slots and ties them together while the hood prints standing on its front wall
        cut = [(fans[0][0] - FanHole / 2 - rib / 2, rib)] + [((p[0] + q[0]) / 2, rib) for p, q in zip(fans, fans[1:])]
        cut += [(f[0], d["CrossBar"]) for f in fans if d["CrossBar"] > 0]
        a, runs = grille[0], []
        for c, wide_ in sorted(cut) + [(grille[1] + rib / 2, rib)]:
            if c - wide_ / 2 - a > 5.0:
                runs.append((a, min(c - wide_ / 2, grille[1])))
            a = max(a, c + wide_ / 2)
        slots["right"] = [(a, z, b, y) for z, y in fanRows for a, b in runs if b - a > 1.0]
    slots["left"] = [(a, z, b, y) for z, y in Rows(LeftFrom, height - Wall - 1.0, w, rib)
                     for a, b in Segments(box[0] + Wall + 3.0, root - 1.0, long_, rib)]
    if "front" not in film:
        slots["front"] = [(a, z, b, y) for z, y in rows for a, b in Segments(box[1] + Wall + 3.0, box[3] - Wall - 3.0, long_, rib)]
    area = {s: sum((q[2] - q[0]) * (q[3] - q[1]) for q in slots[s]) for s in slots}
    for s in ("left", "right"):
        if area[s] < AreaLeast:
            why.append("%s side: only %.1f cm2 of slots fit, %.0f wanted" % (s, area[s] / 100, AreaLeast / 100))
    # the slots straight in front of the fans' round openings: the fans stand close, so these carry most of the air
    each = []
    for fx, _, fz in fans:
        seen = 0.0
        for a0, z0, a1, z1 in slots["right"]:
            for k in range(20):                                             # strips of the slot, each up to the circle's edge
                z = z0 + (k + 0.5) * (z1 - z0) / 20 - fz
                half = max(0.0, FanHole ** 2 / 4 - z * z) ** 0.5
                seen += max(0.0, min(a1, fx + half) - max(a0, fx - half)) * (z1 - z0) / 20
        each.append(seen)
    if (min(area["left"], area["right"]) < AreaLeast or min(each) < FanLeast) and height + 1.0 + Above <= v["LowestAbove"] and height < v["RingUnder"] + 2.0:
        taller = CoverOutside(room, sizes, caps, dict(design or {}, Grow=d["Grow"] + 1.0))
        if len(taller["why"]) <= len(why):
            return taller
    if min(each) < FanLeast:
        why.append("right side: only %.1f cm2 of slots straight in front of one fan, %.0f wanted" % (min(each) / 100, FanLeast / 100))
    ringOff = off["right"] - 2 * Wall - Play - PadT < WayClear - 1e-6           # no room to come down PadT further left
    ringOff = ringOff or max(v["RingFrontIn"], v["RingRightIn"]) > 1e-6         # the real ring stands in the hood's way
    if FanUp + FanSize / 2 + 1.0 > v["RingUnder"] + 1e-6:
        why.append("the fans reach %.0f over the base plate, the mid ring's underside is at %.1f" % (FanUp + FanSize / 2, v["RingUnder"]))
    return {"board": board, "fanArea": sum(each), "fanAreas": each, "fans": fans, "ringOff": ringOff, "outline": out, "lives": lives, "box": box, "height": height, "off": off, "film": film,
            "screws": screws, "fan": (fanX, room[3] + FanThick / 2, FanUp), "joint": joint, "root": root, "hatch": hatch,
            "grille": grille, "slots": slots, "area": area, "why": why, "sizes": v}
