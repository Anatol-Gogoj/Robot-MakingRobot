"""The control box's bare 24 V supply board: its sizes, in one place (issue #581).

THIS IS THE ONE FILE TO EDIT when the owner has measured the board. Change a value, and set its state from
ASSUMED to MEASURED. tools/build_psu_cover.py builds the printed cover from it, and tools/draw_wiring.py takes
the board and the cover's outside from it. Nothing else holds a copy.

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
Board = {
    # The way it lies in the box. The cover is drawn for this one way and for no other.
    "TerminalEdge": ("back", ASSUMED, "the board's edge with the terminals: front, back, left or right"),
    "Fins": ("across", ASSUMED, "the heatsink's fins run across (left to right, as the air does) or along (front to back)"),
    "Length": (210.0, ASSUMED, "board alone, front to back (the long side, x)"),
    "Width": (114.0, ASSUMED, "board alone, left to right (the short side, y)"),
    "FrontGap": (None, ASSUMED, "inside of the bottom ring's front rail to the board's front edge"),
    "RightGap": (None, ASSUMED, "inside of the bottom ring's right rail to the board's right edge"),
    # What reaches past the board's edge on each side: a heatsink, a terminal block, a coil. 0 if nothing does.
    "PastFront": (0.0, ASSUMED, "furthest part past the board's front edge"),
    "PastBack": (0.0, ASSUMED, "furthest part past the board's back edge"),
    "PastLeft": (0.0, ASSUMED, "furthest part past the board's left edge"),
    "PastRight": (0.0, ASSUMED, "furthest part past the board's right edge"),
    # Heights over the top of the base plate.
    "Standoff": (12.0, MEASURED, "standoffs under the board (owner, 2026-12-22)"),
    "BoardThick": (1.6, ASSUMED, "the bare board's thickness"),
    "TailLength": (3.0, ASSUMED, "longest solder tail under the board"),
    "SinkTop": (58.0, ASSUMED, "base plate to the top of the added heatsink"),
    "PartTop": (62.0, ASSUMED, "base plate to the top of the tallest part, the heatsink included"),
    "TerminalTop": (32.0, ASSUMED, "base plate to the top of the terminal block"),
    "LowestAbove": (87.5, ASSUMED, "base plate to the lowest thing over the board (as drawn: the mid ring's bracket)"),
    # Along the board, from its front edge.
    "SinkFrom": (20.0, ASSUMED, "board's front edge to the heatsink's front end"),
    "SinkTo": (110.0, ASSUMED, "board's front edge to the heatsink's back end"),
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

# The wires on the supply's terminals, for the exits in the terminal cover: (name, outside diameter over the insulation),
# left to right, 12 AWG THHN as on sheet 2A. The heatsink's own earth wire leaves with the mains wires. The 24 V wires and the mains wires leave in two groups; each group's middle
# is given from the board's right edge.
Wires24 = [("V+a", 3.3), ("V+b", 3.3), ("V-a", 3.3), ("V-b", 3.3)]
WiresMains = [("heatsink earth", 3.3), ("FG", 3.3), ("N", 3.3), ("L", 3.3)]
Wires24At, WiresMainsAt = 75.0, 27.0
WiresState = ASSUMED

# The cover's rules (issue #581). These are decisions, not sizes of the board.
Air = 10.0             # from a live part to the cover. The whole board, edge to edge, counts as live
AirFilm = 3.0          # the least, where V-0 film is fixed to the wall
FilmT = 0.43           # that film: McMaster 1451T11, 0.017 in, UL 94 V-0
Wall = 3.0             # every wall, printed solid
Around = 1.0           # free round the cover, to the parts beside it
Above = 4.0            # free over the cover, to the lowest bracket or ring
# A corner screw comes from under the base plate into an M3 heat-set insert (the operator panel's: 4.0 long, 5.0 across, in
# a 4.2 hole). ScrewIn is its axis from the cover's outer faces: Wall outside the hole. Its insert keeps Air to the
# board's corner (ScrewLeast); with ScrewWall of plastic round the hole kept out of that too, no film is needed there
# (ScrewClean).
InsertL, InsertD, InsertHole, ScrewWall = 4.0, 5.0, 4.2, 1.6
ScrewIn = Wall + InsertHole / 2
ScrewLeast = Air + InsertD / 2
ScrewClean = Air + ScrewWall + InsertHole / 2
Plenum = 8.0           # at most this much more room on the right, between the board and the fan
FanSize, FanThick, FanUp = 60.0, 20.0, 53.0   # the fan's square, its thickness and its centre over the base plate

# The room as drawn: x0 (front ring), y0 (K2 and K3), x1 (mains duct), y1 (right ring), over the base plate.
# tools/build_psu_cover.py takes it from tools/draw_wiring.py and refuses to run when this copy differs.
Room = (20.0, 176.3, 264.9, 322.9)


def Value(name):
    return Board[name][0]


def Assumed():
    """The names still ASSUMED. An empty list means that the cover is built for the real board."""
    out = [k for k, (_, state, _) in Board.items() if state != MEASURED]
    out += [n for n, state in (("CapPoints", CapPointsState), ("Wires", WiresState)) if state != MEASURED]
    return out


def CoverOutside(room=None, sizes=None):
    """The cover's place: a dict with
    board (x0, y0, x1, y1), live (the board with what reaches past its edges), box (the cover's outer faces x0, y0, x1, y1),
    height, off {side: outer face to the live box}, film [sides whose wall needs film], screws [(x, y, needs film)], fan (x, y, z)
    of the fan's centre, slack {"x", "y"} left in the room, why [reasons why it does not fit; empty if it does].
    sizes overrides values of Board by name."""
    v = {k: row[0] for k, row in Board.items()}
    v.update(sizes or {})
    x0, y0, x1, y1 = room or Room
    x0, y0, x1, y1 = x0 + Around, y0 + Around, x1 - Around, y1 - Around
    lx = v["Length"] + v["PastFront"] + v["PastBack"]
    ly = v["Width"] + v["PastLeft"] + v["PastRight"]
    full, why = Air + Wall, []

    def Need(o):
        """The other direction's offset that puts a corner screw clear without film, for the offset o in this one."""
        d = o - ScrewIn
        return ScrewIn + max(0.0, ScrewClean ** 2 - d * d) ** 0.5

    spareX, spareY = x1 - x0 - lx, y1 - y0 - ly
    if v["FrontGap"] is None:
        back = max(spareX / 2, full)             # the back wall has the wires' exits, so it never takes film
        front = spareX - back
    else:
        front = v["FrontGap"] - Around - v["PastFront"]
        back = spareX - front
    offX = {"front": min(front, Need(full)), "back": min(back, Need(full))}
    wantL = max(full, Need(min(offX.values())))
    if v["RightGap"] is None:
        left = min(wantL, spareY / 2) if spareY >= 2 * full else spareY / 2
        right = spareY - left
    else:
        right = v["RightGap"] - Around - v["PastRight"]
        left = spareY - right
    have = {"front": front, "back": back, "left": left, "right": right}
    ex0, ey0 = x0 + front, y0 + left
    live = (ex0, ey0, ex0 + lx, ey0 + ly)
    off = dict(offX, left=min(left, wantL), right=min(right, full + Plenum))
    film = []
    for side in ("front", "back", "left", "right"):
        o = off[side]
        if o < Wall + FilmT + AirFilm - 1e-6:
            why.append("%s side: %.1f from the board to the neighbor, %.1f is the least, even with film"
                       % (side, have[side] + Around, Wall + FilmT + AirFilm + Around))
        elif o < full - 1e-6:
            film.append(side)
            if side != "front":
                why.append("%s side: %.1f from the board to the neighbor, %.1f wanted: a wall with air slots or wire exits "
                           "cannot take film instead" % (side, have[side] + Around, full + Around))
    box = (live[0] - off["front"], live[1] - off["left"], live[2] + off["back"], live[3] + off["right"])
    screws = []
    for sx, cx, lxe in (("front", box[0] + ScrewIn, live[0]), ("back", box[2] - ScrewIn, live[2])):
        for sy, cy, lye in (("left", box[1] + ScrewIn, live[1]), ("right", box[3] - ScrewIn, live[3])):
            dx = max(0.0, lxe - cx if sx == "front" else cx - lxe)
            dy = max(0.0, lye - cy if sy == "left" else cy - lye)
            d = (dx * dx + dy * dy) ** 0.5
            if d < ScrewLeast - 1e-6:
                why.append("%s %s screw: its insert would be %.1f from the board's corner, %.0f wanted"
                           % (sx, sy, d - InsertD / 2, Air))
            screws.append((cx, cy, d < ScrewClean - 1e-6))
    if v["TerminalEdge"] != "back":
        why.append("the terminals are at the %s edge: this cover has them at the back, by the mains duct" % v["TerminalEdge"])
    if v["Fins"] != "across":
        why.append("the heatsink's fins run %s: the air crosses from left to right and needs fins that run across" % v["Fins"])
    top = max(v["PartTop"], v["SinkTop"])
    height = top + Air + Wall
    if height + Above > v["LowestAbove"] + 1e-6:
        why.append("height: the cover's top is at %.1f and wants %.0f free over it, the lowest thing above is at %.1f"
                   % (height, Above, v["LowestAbove"]))
    board = (live[0] + v["PastFront"], live[1] + v["PastLeft"], live[2] - v["PastBack"], live[3] - v["PastRight"])
    fan = (board[0] + (v["SinkFrom"] + v["SinkTo"]) / 2, (room or Room)[3] + FanThick / 2, FanUp)
    return {"board": board, "live": live, "box": box, "height": height, "off": off, "film": film, "screws": screws, "fan": fan,
            "slack": {"x": spareX - 2 * full, "y": spareY - 2 * full}, "why": why, "sizes": v}
