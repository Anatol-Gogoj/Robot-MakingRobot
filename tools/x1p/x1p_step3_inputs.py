# X1P step 3, the motor tower (issue 637, ADR-0046): every number that a measurement can still change, one named line each.
# It draws nothing and writes nothing. ASCII, mm unless a line says otherwise.
#
# Each line: name, value, tag, what settles it, what it is used for.
#   MEAS     measured in the lab
#   STD      from a standard or a data sheet
#   ASSUMED  not measured. A file that rests on such a number keeps _NOT_FOR_PRINT or _NOT_FOR_CUT in its name
#            until the reading is in (Open, at the end).
Lines = (
    # ---- acrylic and laser
    ("Sheet", 2.87, "MEAS", "13 places of one sheet, 2.83 to 2.90; measure the new sheet too", "combs, slots"),
    ("KerfSide", 0.10, "MEAS", "step 2 test B: comb 32.00 within 0.10", "laser file"),
    ("LaserScale", 1.0018, "MEAS", "step 2 test B: scale bar 150.00 and 100.00", "laser file"),
    # ---- fits of printed parts
    ("BoreTwo", 13.3, "ASSUMED", "step 2 test A: 13.3 or 13.4 in the test block 19-79", "pinions"),
    ("InsertM4", 5.4, "ASSUMED", "step 2 insert test in the fit block 19-86", "every hole for an M4 heat-set insert"),
    ("GrooveW", 2.65, "MEAS", "gauge 19-90 in PET-CF on a PLA rib; step 2 test D", "left fork rail"),
    ("NutM2", 4.3, "MEAS", "step 1 fit block", "fork rails"),
    # ---- heights, step 2 tests
    ("TiltRight", 0.0, "ASSUMED", "step 2 test C: drop of the right rail's front tip in rack B", "height chain"),
    ("PutBack", 0.20, "ASSUMED", "step 2 test F: height spread of cassette B after lift-out", "height chain, pitch"),
    ("CombLine", 0.10, "ASSUMED", "step 2 test E and the first three teeth", "height chain, pitch"),
    ("Pitch", 16.0, "ASSUMED", "step 2 tests C, E and F together", "combs, elevator travel"),
    # ---- bought parts
    (
        "ShaftLen",
        20.0,
        "STD",
        "17HS08-1004S data sheet, 20 +-1; measure the motor in hand",
        "drive top (its motor seat), fork motor shim above 20.8",
    ),
    ("NutFlange", 22.0, "ASSUMED", "T8 nut in hand: flange diameter", "nut yoke"),
    ("NutFlangeT", 3.5, "ASSUMED", "T8 nut in hand: flange thickness", "nut yoke"),
    ("NutBody", 10.2, "ASSUMED", "T8 nut in hand: body diameter", "nut yoke"),
    ("NutLen", 15.0, "ASSUMED", "T8 nut in hand: whole length", "nut yoke"),
    ("NutCircle", 16.0, "ASSUMED", "T8 nut in hand: diameter of the hole circle", "nut yoke"),
    ("BushLen", 24.0, "STD", "LM8UU, 8 x 15 x 24; the 45 long LM8LUU does not fit", "bushing housing"),
    ("LedEnd", 5.0, "ASSUMED", "beam pair in hand: LED from the end of the housing", "both sensor holders"),
    (
        "BeamL",
        20.0,
        "STD",
        "Adafruit 2168 product page: 20 x 10 x 8; its data sheet says 9 thick",
        "both sensor holders",
    ),
    ("BeamW", 10.0, "STD", "same", "both sensor holders"),
    ("BeamT", 9.0, "STD", "the thicker of the two; measure it", "both sensor holders"),
    (
        "CableD",
        8.0,
        "ASSUMED",
        "moving cable in hand; 7.5 at most by its data sheet, the spare choice is 8.0",
        "arm, clamp",
    ),
    ("CableR", 37.5, "STD", "smallest moving radius, 5 x 7.5", "loop"),
    ("SocketD", 16.0, "ASSUMED", "GX16 socket in hand: hole in the panel", "socket panel"),
    # ---- the machine
    (
        "GantryLowTop",
        20.0,
        "ASSUMED",
        "top of the gantry's lower members over the bench; their top slots must be free",
        "straps",
    ),
    (
        "GantryMidTop",
        345.0,
        "ASSUMED",
        "top of the gantry's front middle bar over the bench; its top slot must be free",
        "far rod top tie",
    ),
    (
        "RingFace",
        338.5,
        "ASSUMED",
        "chosen for the drawing, not a reading: RingFaceAtZ0 shows whether the head reaches it",
        "handover height",
    ),
    (
        "RingFaceAtZ0",
        372.0,
        "ASSUMED",
        "height of the head's ring face over the bench at Z 0 with the ring free, taped on the machine",
        "Z of the handover, check of the head over the tower",
    ),
)
RingFaceAtZ0Range = (369.0, 376.0)  # lowest and highest value by calculation, until it is taped
Inputs = {n: dict(value=v, tag=t, settles=s, use=u) for n, v, t, s, u in Lines}


def Get(name):
    return Inputs[name]["value"]


# The release groups and what each file still waits for. Files in Open keep the marker in their names.
Groups = {
    "A": "waits for nothing",
    "B": "waits for the insert test or a height on the gantry",
    "C": "waits for the hand tests of step 2",
    "D": "waits for a bought part in hand",
}
Open = {"B", "C", "D"}
