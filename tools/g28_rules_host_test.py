# Host test of what a G28 may do (issues 404, 593 and 636): compiles, cut out of the firmware as they stand, the head, lid, Y, B
# and X part of GcodeSuite::G28() with its lock clearing at the end (G28.cpp), the motor-power lock of G0/G1 with its way
# out (G0_G1.cpp), check(), refusesXYHome() and lidMayOpenForHoming() (rmr_guards.cpp) and the whole guard of
# syringe_guard.cpp, with a host C++ compiler, for Gripper-A and for Gripper-B without and with its X switch moved, on its
# collar and with the numbers of the planned adapter, at both places of the syringe. Three more builds have the X1P storage
# tower on (issue 638): what its lock and its rules for the head do to the way out after a power loss.
# The settings are the text of Configuration.h and Configuration_adv.h, worked out by the compiler, so each head has its own
# offsets, limits and home position (issue 542).
#
#   python tools/g28_rules_host_test.py [--cxx g++] [-v]
#
# Each case is a short session on a simulated machine: which axes homed, where the lid stands, what was printed. The stubs
# stand in for homeaxis(), the servos, the planner and the chuck check, so this proves the rules and the lines, not the
# motion. Exits non-zero on a failure or without a compiler.

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

Here = os.path.dirname(os.path.abspath(__file__))
Marlin = os.path.join(os.path.dirname(Here), "firmware", "Marlin-2.1.2.7", "Marlin")
Adapter = {"RMR_HEAD_X_OFFSET": "-10.0", "RMR_HEAD_Y_OFFSET": "30.0", "RMR_X_SWITCH_SHIFT": "26.0"}   # issue 542
Deep = {"Z_MAX_POS": "138"}   # past the first day: the head reaches the chuck
Builds = {   # name: head, X switch moved, syringe place, Gripper-B's numbers that are replaced
    "Gripper-A": (1, 0, 1, {}), "Gripper-A, syringe at its new place": (1, 0, 2, {}),
    "Gripper-B": (2, 0, 1, {}), "Gripper-B, X switch moved": (2, 1, 1, {}), "Gripper-B, X switch moved, Z to 138": (2, 1, 1, Deep),
    "Gripper-B, syringe at its new place": (2, 0, 2, {}), "Gripper-B, the same with its X switch moved": (2, 1, 2, {}),
    "Gripper-B on the adapter, syringe at its new place": (2, 0, 2, Adapter), "Gripper-B, the same, X switch moved": (2, 1, 2, Adapter),
}
Towers = {"Gripper-A with the X1P tower": (1, 0, 1, {}), "Gripper-B with the X1P tower": (2, 0, 1, {}), "Gripper-B with the X1P tower, X switch moved": (2, 1, 1, {})}
Builds.update(Towers)
Rehome = "echo:Move refused: re-home (G28) after motor power loss"
X1P = "echo:Move refused: A not referenced (X1P %s)"   # the tower's lines (issue 638)
Locked = X1P % "locked: the motors lost their power; look, then G28 U A"
RightNoZ = X1P % "no way right before Z is homed; near the syringe look first: run sheet, rule 13"
DownNoX = X1P % "no way down before X and Z are homed"
Left = "echo:G28: lid left at 115 deg"
HeadUp = "echo:Home refused: X and Y need the head up: "
NoZ, Low = "Z not homed, home first (G28)", "head low (Z 100.00, limit %s), raise it first (G1 Z0)"
Held = "echo:SPIN WARN: G28_LID_HELD: "
Skipped = "echo:Skipped after Stop; lid left at %d deg"
Switch = "echo:Home refused: X switch not checked for Gripper-B (it must click with 5 mm or more between head and frame, then set RMR_X_SWITCH_MOVED)"
Beam = "echo:Move refused: syringe guard, beam (look first; then B to 0, Y back, X right)"
NeedsYB = "echo:Home refused: X needs Y at its rear stop and B up (%s; look first, then G28 X Y B)"
NotHomed = "echo:Move refused: syringe guard, X, Y or B not homed (G28; until then no X-, Y+ or B+)"
# Gripper-B with the syringe at today's place (issue 636)
Rails = "echo:Move refused: syringe guard, rails (left of X 300 and in front of Y 8 Z must be 100 or more; way out: Z to 100, Y back to 8, then up)"
NoZYet = "echo:Move refused: syringe guard, Z not homed (look first; until then only Y back and B up)"
Under = "echo:Home refused: head under the syringe rails (way out: Z to 100, then Y back to 8 or less, then G28)"
UnderNoZ = "echo:Home refused: head under the syringe rails, Z unknown (motor power off, push Y back by hand to 8 or less, then reset the board)"

# name, builds, [(command, what the machine does and prints)]. A build's kind is A or B for the head, R for Gripper-B with the
# syringe at today's place, under its rails, and X behind it for the moved switch. None = all; B and BX mean R and RX too, and
# so do the answers, unless one is given for R or RX. RD = the RX build that reaches the chuck, RF = the other one, the
# first day's; NX = BX alone. TA, TR and TRX are the builds with the X1P tower: they run only the cases that name them.
# Commands besides G-code: RESET, LOSS (motor power lost, then back), OFF and ON (the pin), AT x y z b (where the axes stand),
# HOMED <axes> (these and no others).
# STOP <event>: an M410 comes during that event, chuck = the chuck check, which is printed then. GO: it has been handled.
# STEPS: an M410 now, which counts the position in whole motor steps. STALE <axis> <mm>: the planner's place is that much more.
# TOWER: a G28 U A has homed the X1P tower.
# "home Z" = homeaxis(Z), "move X5" = queued. The first command of every case is a RESET with the lid at 115.
# X is the head's axis, but Y is the carriage's: Native() adds the head's offset to every Y of a case, but for a relative move.
Full = ["home Z", "lid 30", "home Y", "home B"]
Cases = [
    ("a bare G28 after a reset", None, [("G28", {"A": Full + ["gripper 90", "home X"], "BX": Full + ["home X"], "B": Full + [Switch]})]),
    ("G28 X Y Z B is the same", None, [("G28 X Y Z B", {"A": Full + ["gripper 90", "home X"], "BX": Full + ["home X"], "B": Full + [Switch]})]),
    ("a syringe or a tower alone, after a reset: the lid stays, nothing else is said", None,
     [("G28 C", [Left]), ("G28 U", [Left]), ("G28 A C U", [Left])]),
    ("the same with everything homed: the lid still stays", "A,BX", [("G28", ...), ("LID 115", []), ("G28 C", [Left])]),
    ("one axis after a reset", None,
     [("G28 X", [HeadUp + NoZ, Left]), ("G28 Y", [HeadUp + NoZ, Left]), ("G28 X Y B", [HeadUp + NoZ, Left, "home B"]),
      ("G28 B", [Left, "home B"]), ("G28 Z", ["home Z", Left])]),
    ("head low, all homed: X and Y stay, B homes, one line each for the homes and the lid", "A,BX",
     [("G28", ...), ("LID 115", []), ("AT 400 30 100 0", []),
      ("G28 X Y B", [HeadUp + Low, Held + Low + "; lid left at 115 deg", "home B"]), ("G28", ...), ("STATE", ["homed XYZB"])]),
    ("head up, all homed: Y alone homes and the lid opens", "A,BX", [("G28", ...), ("LID 115", []), ("G28 Y", ["lid 30", "home Y"])]),
    ("the last axis of the four opens the lid", "A,BX",
     [("G28 Z", ["home Z", Left]), ("G28 Y", [Left, "home Y"]), ("G28 X", {"A": [Left, NeedsYB % "B not homed"], "BX": [Left, NeedsYB % "B not homed"]}),
      ("G28 X B", {"A": ["lid 30", "home B", "gripper 90", "home X"], "BX": ["lid 30", "home B", "home X"]})]),
    ("the last of three without an X home", "B", [("G28 Z Y", ["home Z", Left, "home Y"]), ("G28 B", ["lid 30", "home B"]), ("STATE", ["homed YZB"])]),
    ("the syringe down and Y forward: the X home is refused by its own check", "A,BX",
     [("G28", ...), ("AT 400 0 0 100", []), ("G28 X", ["lid 30", NeedsYB % "B down"]), ("AT 400 30 0 0", []),
      ("G28 X", ["lid 30", NeedsYB % "Y not at the rear"])]),
    ("the lock after a power loss: only all four homed clear it", "A,BX",
     [("G28", ...), ("LID 115", []), ("LOSS", []), ("AT 500 0 0 0", []), ("G1 X510", [Rehome]), ("G28 C", [Left]), ("G1 X50", [Rehome]),
      ("G28 B", [Left, "home B"]), ("G1 X50", [Rehome]), ("G28 Z", ["home Z", Left]), ("G28 Y", [Left, "home Y"]), ("G1 X50", [Rehome]),
      ("G28 X", ...), ("G1 X50", ["move X50"])]),
    ("one axis missing, whichever it is: the lock stays and the lid too", "A,BX",
     [("LOSS", []), ("HOMED YZB", []), ("G28 B", [Left, "home B"]), ("G1 Z1", [Rehome]), ("HOMED XZB", []), ("G28 B", [Left, "home B"]), ("G1 Z1", [Rehome]),
      ("HOMED XYB", []), ("G28 B", [Left, "home B"]), ("G1 Z1", [Rehome]), ("HOMED XYZ", []), ("G28 C", [Left]), ("G1 Z1", [Rehome])]),
    ("X or Y is the last one missing, and the head is low: refused, and the lid stays for that reason", "A,BX",
     [("AT 400 0 100 0", []), ("HOMED YZB", []), ("G28 X", [HeadUp + Low, Left]), ("HOMED XZB", []), ("G28 Y", [HeadUp + Low, Left])]),
    ("one bare G28 clears it", "A,BX", [("G28", ...), ("LOSS", []), ("G28", ...), ("G1 X50 Y5 Z20", ["move X50 Y5 Z20"])]),
    ("without an X home, G28 Y Z B clears it and a bare G28 does not", "B",
     [("LOSS", []), ("G28", Full + [Switch]), ("G1 Z5", [Rehome]), ("G28 Y Z B", ["home Z", "lid 30", "home Y", "home B"]), ("G1 Z5", ["move Z5"])]),
    ("the way out behind the lock: B up, Y back, X right, and nothing else", None,
     [("AT 100 60 150 200", []), ("LOSS", []), ("G28 B", [Left, "home B"]), ("G91", []),
      ("G1 Y-5", ["move Y55"]), ("G1 X5", {"": ["move X105"], "R": [Rehome]}), ("G1 X5 Y-5", {"": ["move X110 Y50"], "R": [Rehome]}), ("G1 F600", ["feed 600"]),
      ("G1 X-5", [Rehome]), ("G1 Y5", [Rehome]), ("G1 B5", [Rehome]), ("G1 X5 Y5", [Rehome]), ("G1 Z-1", [Rehome]), ("G1 Z1", [Rehome]),
      ("G1 X5 Z1", [Rehome]), ("G1 X5 Z0", [Rehome]), ("G1 X5 A0", [Rehome]), ("G1 X5 C0", [Rehome]), ("G1 X5 U0", [Rehome]), ("G1 A1", [Rehome]), ("G1 U1", [Rehome]), ("G1 C1", [Rehome]), ("G1 X-5 F99", [Rehome]),
      ("FEED", ["feed 600"])]),
    ("before G28 B the way out is closed, so a line from before the E-stop cannot run", None,
     [("AT 100 60 0 200", []), ("LOSS", []), ("G1 X200", [Rehome]), ("G1 Y0", [Rehome]), ("G1 B0", [Rehome]), ("G28 B", [Left, "home B"]), ("G1 X200", {"": ["move X200"], "R": [Rehome]}),
      ("G1 Y55", ["move Y55"])]),
    ("under the rails X to the right opens once Z has homed too", "R,RX",
     [("AT 100 60 0 200", []), ("LOSS", []), ("G28 B", [Left, "home B"]), ("G1 X200", [Rehome]), ("G1 X200 Y50", [Rehome]), ("G28 Z", ["home Z", Left]), ("G1 X200", ["move X200"])]),
    ("a Stop in the chuck wait: nothing else homes, the lid stays", "A,BX",
     [("STOP chuck", []), ("G28", ["home Z", "chuck", Skipped % 115]), ("STATE", ["homed Z"]), ("GO", []), ("G28", ...), ("LID 115", []),
      ("STOP chuck", []), ("G28 Z", ["home Z", "chuck", Skipped % 115])]),
    ("a Stop while the lid opens", None, [("STOP lid 30", []), ("G28", ["home Z", "lid 30", Skipped % 30]), ("STATE", ["homed Z"])]),
    ("a Stop as Y, or as B, has homed", None,
     [("STOP home Y", []), ("G28", ["home Z", "lid 30", "home Y", Skipped % 30]), ("GO", []), ("STOP home B", []), ("G28", Full + [Skipped % 30]),
      ("STATE", ["homed YZB"])]),
    ("a Stop as Z has homed: neither the lid line nor a refusal follows", None, [("STOP home Z", []), ("G28 Z X", ["home Z", Skipped % 115])]),
    ("a Stop while the gripper closes", "A", [("STOP gripper 90", []), ("G28", Full + ["gripper 90", Skipped % 30]), ("STATE", ["homed YZB"])]),
    ("a Stop as X has homed, with nothing left: no line", "A,BX", [("STOP home X", []), ("G28", ...), ("STATE", ["homed XYZB"])]),
    ("a stopped G28 keeps the lock", "A,BX", [("LOSS", []), ("STOP home B", []), ("G28", Full + [Skipped % 30]), ("GO", []), ("G1 Z1", [Rehome])]),
    ("without motor power the way out is closed", None,
     [("AT 100 60 0 0", []), ("OFF", []), ("HOMED B", []), ("G1 Y50", [Rehome]), ("ON", []), ("G1 Y50", ["move Y50"])]),
    ("an axis whose planned place is not where the firmware counts it would move too: refused", None,
     [("AT 100 60 0 0", []), ("LOSS", []), ("HOMED B", []), ("STALE Z 7", []), ("G1 Y50", [Rehome]), ("STALE Z 0", []), ("G1 Y50", ["move Y50"])]),
    ("the guard's Y limit is the carriage's: 45 passes and 55 does not, whatever the head reads there (#542)", "A,BX",
     [("G28", ...), ("AT 600 0 0 100", []), ("G1 Y45", ["move Y45"]), ("G1 Y55", [Beam]), ("G1 Y50", ["move Y50"])]),
    ("a homed axis stops at the head's own limits, and Y starts at its rear end (#542)", "A,BX",
     [("G28", ...), ("G1 X0 Y-50", []), ("G1 X900", ["move X<max>"]), ("G1 Y900", ["move Y<max>"]), ("G1 Z900", ["move Z<max>"])]),
    ("before the first home there is no lock: Z moves, but not under the rails, and the guard keeps its own words", None,
     [("G1 Z1", {"": ["move Z1"], "R": [NoZYet]}), ("G1 X-1", {"": [NotHomed], "R": [NoZYet]})]),
    ("under the rails, before Z has homed: only Y back and B up (#636)", "R,RX",
     [("G91", []), ("G1 Y-5", ["move Y-5"]), ("G1 B-5", ["move B-5"]), ("G1 Y-5 B-5", ["move Y-10 B-10"]), ("G1 F600", ["feed 600"])]
     + [("G1 " + w, [NoZYet]) for w in ("X5", "X-5", "Y5", "B5", "Z5", "Z-5", "X5 Y-5", "Y-5 Z-5", "X5 F99")] + [("FEED", ["feed 600"]), ("G90", []),
      ("G28 Z", ["home Z", Left]), ("G1 X25", ["move X25"]), ("G1 Z30", ["move Z30"]), ("G1 Z0", ["move Z0"]), ("G1 X20", [NotHomed]), ("G1 Y20", [NotHomed])]),
    ("the first day: with Z to 40 the head cannot go in front of Y 8 left of X 300 (#636)", "RF",
     [("G28", ...), ("AT 200 0 0 0", []), ("G1 Y8", ["move Y8"]), ("G1 Y20", [Rails]), ("G1 X310", ["move X310"]), ("G1 Y20", ["move Y20"]), ("G1 X200", [Rails]), ("G1 X300", ["move X300"]),
      ("AT 200 0 0 0", []), ("G1 Z40", ["move Z40"]), ("G1 Y20", [Rails]), ("G1 Z100", []), ("G1 Z0", ["move Z0"])]),
    ("the way to the chuck and back (#636)", "RD",
     [("G28", ...), ("AT 117 0 0 0", []), ("G1 Y31", [Rails]), ("G1 Z100", ["move Z100"]), ("G1 Y31", ["move Y31"]), ("G1 Z138", ["move Z138"]),
      ("G1 Z0", [Rails]), ("G1 Z75", [Rails]), ("G1 Y0 Z0", [Rails]), ("G28", [Under]), ("G1 X50", ["move X50"]), ("G1 X117", ["move X117"]), ("STEPS", []),
      ("G1 Z100", ["move Z100"]), ("STEPS", []), ("G28", [Under]), ("G1 Z0", [Rails]), ("G1 Y0", ["move Y0"]), ("G1 Z0", ["move Z0"]), ("G28", ...), ("STATE", ["homed XYZB"])]),
    ("a G28 of any axis under the rails: refused before the lid or an axis moves (#636)", "RD",
     [("G28", ...), ("LID 115", []), ("AT 117 31 138 0", [])] + [("G28" + w, [Under]) for w in ("", " Z", " X", " Y", " B", " C", " A U", " X Y Z B")]
     + [("LID", ["lid 115"]), ("STATE", ["homed XYZB"]), ("G1 Z100", ["move Z100"]), ("G1 Y0", ["move Y0"]), ("G28 B", [Held + Low + "; lid left at 115 deg", "home B"]), ("G28", ...)]),
    ("where the refusal of G28 begins and ends (#636)", "RX",
     [("G28", ...)] + [s for p, w in (("299 9 0 0", [Under]), ("299 8.1 0 0", [Under]), ("299 8 0 0", ...), ("300 200 0 0", ...), ("16 8.005 100 0", ...), ("16 31 0 0", [Under]))
                       for s in (("AT " + p, []), ("G28 Z", w))]),
    ("under the rails with Z lost after a crash stop: no move helps, and the line says so (#636)", "RX",
     [("AT 117 31 138 0", []), ("HOMED XYB", []), ("G28", [UnderNoZ]), ("G28 Z", [UnderNoZ]), ("STATE", ["homed XYB"])]),
    ("where the head stands is not known: the board cannot refuse, the pages ask (#636)", "R,RX",
     [("AT 117 31 138 0", []), ("HOMED YZB", []), ("G28 Z", ...), ("STATE", ["homed YZB"]), ("LOSS", []), ("G28 Z", ...), ("STATE", ["homed Z"])]),
    ("Gripper-A and the syringe's new place know no rails (#636)", "A,NX",
     [("G28", ...), ("AT 117 31 100 0", []), ("G1 Z0", ["move Z0"]), ("G1 Y40", ["move Y40"]), ("G28", ...)]),
    # An M410 sets the position from whole motor steps, so an axis at its limit can read up to a step outside it.
    ("after a Stop, Y homed and X not: X to the right passes, to the left not (#636)", "A,B",
     [("G28 Z", ["home Z", Left]), ("G28 Y", [Left, "home Y"]), ("AT 100 0 0 0", []), ("STEPS", []), ("G1 X200", ["move X200<rear>"]), ("STEPS", []), ("G1 X150", [NotHomed])]),
    ("the same behind the lock of a power loss (#636)", "A,B",
     [("LOSS", []), ("HOMED YZB", []), ("AT 100 0 0 0", []), ("STEPS", []), ("G1 X200", ["move X200<rear>"]), ("STEPS", []), ("G1 X150", [Rehome])]),
    ("a start 1 mm outside is no rounding: the way back in counts as a move to the front (#636)", "A,B",
     [("HOMED YZB", []), ("AT 100 -1 0 0", []), ("G1 X200", [NotHomed]), ("LOSS", []), ("HOMED YZB", []), ("G1 X200", [Rehome])]),
    ("so does one 0.06 mm outside: a rounding is at most 0.05 (#636)", "A,B",
     [("HOMED YZB", []), ("AT 100 -0.06 0 0", []), ("G1 X200", [NotHomed]), ("AT 100 -0.04 0 0", []), ("G1 X200", ["move X200 Y0"])]),
    ("the refusal of G28 goes by the planner's place, not by a target that was never reached (#636)", "RX",
     [("G28", ...), ("AT 117 0 100 0", []), ("STALE Y 31", []), ("G28 Z", [Under]), ("STALE Y 0", []), ("AT 400 31 100 0", []), ("STALE X -283", []), ("G28 Z", [Under]),
      ("STALE X 0", []), ("AT 117 31 100 0", []), ("STALE Y -31", []), ("G28 Z", ...), ("STATE", ["homed XYZB"])]),
    ("a power loss with the X1P tower homed: Y back and B up pass, X right waits for Z, and every refusal is the tower's line (#638)", "TRX",
     [("G28", ...), ("TOWER", []), ("LID 115", []), ("G1 X20", ["move X20"]), ("AT 100 60 100 200", []), ("LOSS", []), ("G1 Y50", [Locked]), ("G28 B", [Left, "home B"]), ("AT 100 60 100 50", []), ("G91", []),
      ("G1 Y-5", ["move Y55"]), ("G1 B-5", ["move B45"]), ("G1 Y-5 B-5", ["move Y50 B40"]), ("G1 F600", ["feed 600"])]
     + [("G1 " + w, [Locked]) for w in ("X5", "X5 Y-5", "X-5", "Y5", "B5", "Z-5", "Z5", "C1", "A1", "U1", "X5 F99")] + [("FEED", ["feed 600"]),
      ("G28 Z", ["home Z", Left]), ("G1 X5", ["move X105"]), ("G1 X235.9", ["move X340.9"]), ("G1 X5", [Locked]), ("G28", ...), ("G1 X5", [Locked]), ("TOWER", []), ("G1 X5", ["move X21"])]),
    ("a power loss in, or right behind, a G28 that homes X: X may be unknown, so nothing passes until the next home (#638)", "TA,TRX",
     [("G28", ...), ("TOWER", []), ("G1 X20", ["move X20"]), ("G28 X", ...), ("LID 115", []), ("AT 100 60 100 200", []), ("LOSS", []), ("G28 B", [Left, "home B"]), ("G1 Y50", [Locked])]),
    ("the same with Gripper-A: X right passes at once, up to X 341 (#638)", "TA",
     [("G28", ...), ("TOWER", []), ("LID 115", []), ("G1 X20", ["move X20"]), ("AT 100 60 100 200", []), ("LOSS", []), ("G1 X200", [Locked]), ("G28 B", [Left, "home B"]), ("G1 X200", ["move X200"]), ("G1 Y50", ["move Y50"]),
      ("G1 X345", [Locked]), ("G1 X340", ["move X340"]), ("G1 Z0", [Locked])]),
    ("X never homed, so no move could lower the head: with the X1P tower locked every move is refused (#638)", "TR",
     [("G28", ...), ("TOWER", []), ("LID 115", []), ("G1 Z5", [DownNoX]), ("LOSS", []), ("G28 B", [Left, "home B"]), ("G1 Y0", [Locked]), ("G28 Z", ["home Z", Left]), ("G1 Y0", [Locked])]),
    ("a power loss with the X1P tower not homed: no lock, and the line of #404 stays (#638)", "TA,TRX",
     [("G28", ...), ("LID 115", []), ("AT 100 60 100 200", []), ("LOSS", []), ("G28 B", [Left, "home B"]), ("G1 Y50", ["move Y50"]), ("G1 Z0", [Rehome]), ("G1 X50", [Rehome])]),
    ("after a reset, with the X1P tower: X right waits for Z, also with Gripper-A (#638)", "TA,TR,TRX",
     [("AT 100 60 100 200", []), ("G1 X200", [RightNoZ]), ("G1 Z110", [DownNoX]), ("G28 Z", ["home Z", Left]), ("G1 X200", ["move X200"])]),
]

Head = r"""
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <sstream>
#include <string>
#include <vector>
#define _CAT(a, ...) a##__VA_ARGS__
#define _P_ ~, 1
#define _P_1 ~, 1
#define _E3(a, b, ...) b
#define _E2(...) _E3(__VA_ARGS__)
#define _E1(v) _E2(_CAT(_P_, v), 0, 0)
#define ENABLED(v) _E1(v)
#define DISABLED(v) !ENABLED(v)
#define BOTH(a, b) (ENABLED(a) && ENABLED(b))
#define ANY(...) 0
#define _T3(a, b, ...) b
#define _T2(...) _T3(__VA_ARGS__)
#define _T_ ~, 1
#define _T_1 ~, 1
#define TERN0(v, ...) (ENABLED(v) ? (__VA_ARGS__) : false)
#define TERN1(v, ...) (ENABLED(v) ? (__VA_ARGS__) : true)
#define TERN_(v, ...) _CAT(TERN_, v)(__VA_ARGS__)
#define TERN_1(...) __VA_ARGS__
#define STRINGIFY_(M) #M
#define STRINGIFY(M) STRINGIFY_(M)
#define TERN_RMR_GUARDS_STOP(...)
#define TERN_Z_CRASH_SENSE(...)
#define TERN_FULL_REPORT_TO_HOST_FEATURE(...)
#define SPINCOATER 1
#define MOTOR_POWER_SENSE 1
#define HOME_Y_BEFORE_X 1
#define HOME_Z_FIRST 1
#define HAS_SERVOS 1
#define NUM_SERVOS 2
#define HAS_J_AXIS 1
#define HAS_Y_AXIS 1
#define X_HOME_DIR -1
#define Y_HOME_DIR -1
#define J_HOME_DIR -1
#define SAVED_POSITIONS 0
#define AXIS4_NAME 'A'
#define AXIS5_NAME 'B'
#define AXIS6_NAME 'C'
#define AXIS7_NAME 'U'
@CONFIG@
#if !ENABLED(RMR_GUARDS) || !ENABLED(RMR_SYRINGE_GUARD)
  #error "RMR_GUARDS or RMR_SYRINGE_GUARD is off in Configuration_adv.h."
#endif
#undef RMR_GUARDS   // TERN_ above needs the 1
#define RMR_GUARDS 1
#undef RMR_SYRINGE_GUARD
#define RMR_SYRINGE_GUARD 1
#define _MAX(a, b) std::max<float>(a, b)
#define ABS(x) std::fabs(x)
enum AxisEnum { X_AXIS, Y_AXIS, Z_AXIS, I_AXIS, J_AXIS, K_AXIS, U_AXIS, NUM_AXES };
#define LOOP_NUM_AXES(V) for (uint8_t V = 0; V < NUM_AXES; ++V)
struct xyz_pos_t { union { float v[7]; struct { float x, y, z, i, j, k, u; }; }; float &operator[](int n) { return v[n]; } float operator[](int n) const { return v[n]; } };
typedef xyz_pos_t xyze_pos_t; typedef float feedRate_t;
static xyz_pos_t current_position, destination, Stale; static float feedrate_mm_s; static bool Homed[7], Rel, Lock, Power = true;
static std::string Out;
template<class T> void Say(T v) { std::ostringstream o; o << v; Out += o.str(); }
static void Say(float v) { char b[20]; snprintf(b, 20, "%.2f", v); Out += b; }
static void Says() {}
template<class T, class... A> void Says(T v, A... r) { Say(v); Says(r...); }
#define SERIAL_ECHO_START() Says("echo:")
#define SERIAL_ECHOPGM(...) Says(__VA_ARGS__)
#define SERIAL_ECHO(x) Says(x)
#define SERIAL_ECHOLNPGM(...) Says(__VA_ARGS__, "\n")
#define SERIAL_ECHO_MSG(...) Says("echo:", __VA_ARGS__, "\n")
#define SERIAL_EOL() Says("\n")
static bool axis_was_homed(AxisEnum a) { return Homed[a]; }
static bool axis_is_trusted(AxisEnum a) { return Homed[a]; }
static const float Lo[7] = { X_MIN_POS, Y_MIN_POS, Z_MIN_POS }, Hi[7] = { X_MAX_POS, Y_MAX_POS, Z_MAX_POS, 195, 295, 125, 225 };
static const float Steps[7] = { @STEPS@ };   // per mm
static float base_home_pos(AxisEnum a) { return Lo[a]; }   // the towers home to their maximum, which no case needs
static void apply_motion_limits(xyz_pos_t &t) { for (int a = 0; a < 7; a++) if (Homed[a]) t[a] = std::min(Hi[a], std::max(Lo[a], t[a])); }
static struct Planner {   // where the next move starts: the counted place, but for the case STALE
  struct { float operator[](int a) const { return current_position[a] + Stale[a]; } } position; struct { float operator[](int) const { return 1; } } mm_per_step;
  void synchronize() {} float get_axis_position_mm(AxisEnum a) { return current_position[a]; }
} planner;
static std::string StopOn; static bool StopNow;
static void Event(const std::string &e) { Says(e, "\n"); if (e == StopOn) StopNow = true; }
static struct Servo { int n, deg; int read() { return deg; } void move(int d) { deg = d; Event((n ? "lid " : "gripper ") + std::to_string(d)); } } servo[2] = { { 0, 90 }, { 1, 115 } };
static void safe_delay(int) {}
static void homeaxis(AxisEnum a) { Event(std::string("home ") + "XYZABCU"[a]); current_position[a] = Lo[a]; Stale[a] = 0; Homed[a] = true; }
static bool skippedAfterStop() { if (StopNow) Says("echo:Skipped after Stop; lid left at ", servo[1].deg, " deg\n"); return StopNow; }
namespace Spincoater { static bool lidMayOpenForHoming(int) { if (StopOn == "chuck") Event("chuck"); return !StopNow; } }
#define GET_TEXT_F(x) x
#define kill(x) Says("kill\n")
static int Losses;
namespace motor_power { static int loss_count() { return Losses; } static bool ok() { return Power; } static bool needs_rehome() { return Lock; } static void clear_rehome() { Lock = false; } }
static const char *Line, *Whole;
static struct {
  bool seen_test(char c) { return strchr(Line + 2, c); } bool seen_axis() { return strpbrk(Line + 2, "XYZABCU"); }
  bool is_command(char, int) { return !strncmp(Whole, "G28", 3); }
} parser;
#include "syringe_guard_core.h"
"""

# The tower at rest, homed and at the handover's height, under the firmware's own core, texts and gantry rules.
TowerHead = r"""
#include "x1p_tower_core.h"
typedef const char *FSTR_P;
#define F(x) x
#define SERIAL_ECHOF(x) Says(x)
#define ALL_AXES_ENUM NUM_AXES
static void set_current_from_steppers_for_axis(AxisEnum) {}
static void sync_plan_position() {}
namespace x1p_tower {
  using namespace x1p_core;
  static int lossesKnown, lossesSynced; static bool xKnown, xHoming;
  struct Machine {
    static bool level(Input) { return false; }   // LOW: every switch closed
    static float pos(Axis ax) { return ax == ELEVATOR ? float(X1P_HANDOVER) : 0; }
    static bool trusted(Axis ax) { return Homed[ax == ELEVATOR ? I_AXIS : U_AXIS]; }
    static void unhome() { Homed[I_AXIS] = Homed[U_AXIS] = false; }
    static bool stopSeen() { return false; }
    static bool lossSeen() { return Losses != lossesKnown; }
    static void forget() { lossesKnown = Losses; }
  };
  static Tower<Machine> tower;
@TOWERCODE@
  static bool endsLine() {
@TOWERRULE@
  }
  static void homedNow() { Homed[I_AXIS] = Homed[U_AXIS] = tower.homedA = tower.homedU = true; tower.locked = FINE; }
  static void reset() { memset(&tower, 0, sizeof tower); lossesKnown = lossesSynced = Losses; xKnown = xHoming = false; }
}
"""

Tail = r"""
static void G28() {
  // as GcodeSuite::G28() works them out: a tower or the syringe homes only when named
  const bool homeX = parser.seen_test('X'), homeY = parser.seen_test('Y'), homeZ = parser.seen_test('Z'), homeI = parser.seen_test('A'), homeJ = parser.seen_test('B'),
             homeK = parser.seen_test('C'), homeU = parser.seen_test('U'), all = homeY == homeX && homeZ == homeX && homeI == homeX && homeJ == homeX && homeK == homeX && homeU == homeX,
             doX = all || homeX, doY = all || homeY, doZ = all || homeZ, doJ = all || homeJ;
@DEFINES@
  bool xHomeRefused = false; const bool zcrashRefused = false;
@UNDER@
  if (doZ) homeaxis(Z_AXIS);
@HOMES@
@LOCK@
}
static void G1() {
  destination = current_position; float feed = feedrate_mm_s; static const char names[] = "XYZABCU";
@TOWERFIRST@
@REHOME@
  const feedRate_t syringe_entry_feedrate = feedrate_mm_s;
  for (int a = 0; a < 7; a++) if (const char *p = strchr(Line + 2, names[a])) destination[a] = (Rel ? current_position[a] : 0) + atof(p + 1);
  if (const char *p = strchr(Line, 'F')) feedrate_mm_s = atof(p + 1);
@WAYOUT@
@TOWERLAST@
  if (syringe_guard::refusesMove(destination)) { feedrate_mm_s = syringe_entry_feedrate; return; }
  std::string m; apply_motion_limits(destination);
  for (int a = 0; a < 7; a++) if (destination[a] != current_position[a]) { std::ostringstream o; o << " " << names[a] << destination[a]; m += o.str(); }
  if (m.size()) Says("move", m, "\n"); else if (feedrate_mm_s != feed) Says("feed ", int(feedrate_mm_s), "\n");
  current_position = destination;
}
static void Do(const char *c) {
  Line = Whole = c; Out.clear(); float x, y, z, b; char a; int d;
  if (*c == 'G' && c[1] != '9' && c[1] != 'O') { @TOWERNEXT@ }   // as gcode.cpp does before every command
  if (!strcmp(c, "RESET")) { memset(&Stale, 0, sizeof Stale); for (int i = 0; i < 7; i++) current_position[i] = Lo[i]; std::fill(Homed, Homed + 7, false); Rel = Lock = false; Power = true; feedrate_mm_s = 0; servo[1].deg = 115; StopOn.clear(); StopNow = false; }
  else if (!strncmp(c, "STOP ", 5)) StopOn = c + 5;
  else if (!strcmp(c, "GO")) { StopOn.clear(); StopNow = false; }
  else if (!strcmp(c, "STEPS")) for (int i = 0; i < 7; i++) current_position[i] = std::lround(current_position[i] * Steps[i]) / Steps[i];
  else if (!strcmp(c, "LID")) Says("lid ", servo[1].deg, "\n");
  else if (!strcmp(c, "LOSS")) { std::fill(Homed, Homed + 7, false); Lock = true; Losses++; }
  else if (!strcmp(c, "OFF")) { std::fill(Homed, Homed + 7, false); Lock = true; Power = false; Losses++; }
  else if (!strcmp(c, "TOWER")) { @TOWERHOMED@ }
  else if (!strcmp(c, "ON")) Power = true;
  else if (!strcmp(c, "FEED")) Says("feed ", int(feedrate_mm_s), "\n");
  else if (!strcmp(c, "STATE")) { Says("homed "); for (int i : { 0, 1, 2, 4 }) if (Homed[i]) Says("XYZABCU"[i]); Says("\n"); }
  else if (!strncmp(c, "HOMED ", 6)) for (int i = 0; i < 7; i++) Homed[i] = strchr(c + 6, "XYZABCU"[i]);
  else if (sscanf(c, "LID %d", &d) == 1) servo[1].deg = d;
  else if (sscanf(c, "AT %f %f %f %f", &x, &y, &z, &b) == 4) { current_position.x = x; current_position.y = y; current_position.z = z; current_position.j = b; }
  else if (sscanf(c, "STALE %c %f", &a, &x) == 2) Stale[strchr("XYZABCU", a) - "XYZABCU"] = x;
  else if (!strcmp(c, "G91")) Rel = true;
  else if (!strcmp(c, "G90")) Rel = false;
  else if (!strncmp(c, "G28", 3)) { std::string l = std::string("  ") + (c + 3); Line = l.c_str(); G28(); }
  else G1();
}
int main(int argc, char **) {
  int bad = 0, n = 0; bool good = true;
  auto Step = [&](const char *c, const char *want) { const std::string lid = std::to_string(servo[1].deg); Do(c); if (want && Out != want) { good = false; printf("    %s\n      got:\n%s      want:\n%s", c, Out.c_str(), want); } };
  auto End = [&](const char *name) { n++; if (!good) { bad++; printf("  FAIL  %s\n", name); } else if (argc > 1) printf("  PASS  %s\n", name); good = true; };
@CASES@
  printf("%d of %d cases passed\n", n - bad, n);
  return bad != 0;
}
"""


def Read(*path):
    with open(os.path.join(Marlin, *path), encoding="utf-8") as f:
        return f.read()


def Cut(text, start, end, after=""):
    if text.count(start) != 1:
        sys.exit("%r is in the source %d times, not once" % (start, text.count(start)))
    a = text.index(start)
    b = text.index(after, a) if after else a
    return text[a:text.index(end, b) + len(end)]


def Lit(s):
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def Config(head, switch, place, numbers):
    """The axis limits of Configuration.h, then Configuration_adv.h from RMR_HEAD to the end of RMR_GUARDS, as they stand."""
    base = "".join(line + "\n" for line in Read("Configuration.h").splitlines() if re.match(r"#define ([XY]_BED_SIZE|[XYZ]_(MIN|MAX)_POS) ", line))
    adv = Read("Configuration_adv.h")
    block = Cut(adv, "#define RMR_HEAD_GRIPPER_A 1", "\n#endif\n", after="#define UV_LAMP_MAX_ON_S")
    edits = [(r"#define RMR_HEAD\s+\S+", "#define RMR_HEAD %d" % head), (r"#define RMR_SYRINGE_PLACE\s+\S+", "#define RMR_SYRINGE_PLACE %d" % place),
             (r"(?://)?#define RMR_X_SWITCH_MOVED\b", "#define RMR_X_SWITCH_MOVED" if switch else "//")]
    for name, value in numbers.items():   # the first of each is Gripper-B's
        block, n = re.subn(r"(?m)^( *#define %s +)-?[\d.]+" % name, r"\g<1>" + value, block, count=1)
        if n != 1:
            sys.exit("%s is not in Configuration_adv.h" % name)
    for old, new in edits:
        block, n = re.subn("(?m)^" + old, new, block)
        if n != 1:
            sys.exit("%s is in Configuration_adv.h %d times, not once" % (old, n))
    return base + block


def PerHead(name, head, numbers={}):
    """One number of Configuration_adv.h, read here and not by the compiler, so that the two can be compared."""
    if name in numbers:
        return float(numbers[name])
    found = re.findall(r"^ *#define %s +(-?[\d.]+)" % name, Read("Configuration_adv.h"), re.M)   # Gripper-B's, then Gripper-A's
    if len(found) != 2:
        sys.exit("%s is defined %d times, not once per head" % (name, len(found)))
    return float(found[head == 1])


def One(name, numbers={}):
    """The same for a number that only Gripper-B has."""
    return float(numbers.get(name) or re.search(r"^ *#define %s +([\d.]+)" % name, Read("Configuration_adv.h"), re.M)[1])


def Limits(head, numbers):
    """Where X, Y and Z must stop: Gripper-A's three numbers, and Gripper-B's worked out here from the carriage's."""
    if head == 1:
        return {"X": 770, "Y": 200, "Z": 186}
    return {"X": One("RMR_CARRIAGE_X_MAX") + PerHead("RMR_HEAD_X_OFFSET", 2, numbers), "Y": One("RMR_CARRIAGE_Y_MAX") + PerHead("RMR_HEAD_Y_OFFSET", 2, numbers), "Z": One("Z_MAX_POS", numbers)}


def CheckGripperB():
    """Gripper-B's own numbers against the machine. The cases take the limits from the same lines, so they cannot see a wrong one."""
    rules = [("RMR_HEAD_X_OFFSET", PerHead("RMR_HEAD_X_OFFSET", 2), -3, 3, "the collar hangs the head in line with the column (#636)"),
             ("RMR_HEAD_Y_OFFSET", PerHead("RMR_HEAD_Y_OFFSET", 2), -3, 3, "the collar hangs the head in line with the column (#636)"),
             ("RMR_X_SWITCH_SHIFT", One("RMR_X_SWITCH_SHIFT"), 11, 30, "less, and the head meets the frame's left side (#545)"),
             ("RMR_RAILS_Y", One("RMR_RAILS_Y"), 1 + PerHead("RMR_HEAD_Y_OFFSET", 2), 12, "Y homes behind it, and further forward the column stands under the rails"),
             ("RMR_RAILS_Z", One("RMR_RAILS_Z"), 60, 130, "the column meets the rails at about Z 45, and the head lands at 133 or deeper"),
             ("RMR_CARRIAGE_X_MAX", One("RMR_CARRIAGE_X_MAX"), 700, 770, "770 is the right end"),
             ("RMR_CARRIAGE_Y_MAX", One("RMR_CARRIAGE_Y_MAX"), 140, 175, "the head meets the front rail at 176"),
             # The frame stands still when an offset changes, so the sums have limits of their own, in G-code.
             ("X minimum (switch shift + X offset)", One("RMR_X_SWITCH_SHIFT") + PerHead("RMR_HEAD_X_OFFSET", 2), 11, 30, "the head meets the left frame at 6.1"),
             ("Y maximum (carriage + Y offset)", One("RMR_CARRIAGE_Y_MAX") + PerHead("RMR_HEAD_Y_OFFSET", 2), 160, 200, "the head with its camera meets the front rail at 206"),
             ("Z_MAX_POS", One("Z_MAX_POS"), 10, 40, "deeper, and the pad comes near the closed lid. #222 changes this line"),
             ("RMR_LID_CLEAR_Z", PerHead("RMR_LID_CLEAR_Z", 2), 0.1, 0.5, "the top of travel only. #222 changes this line")]
    for name, value, low, high, why in rules:
        if not low <= value <= high:
            sys.exit("FAIL: Gripper-B: %s is %g, not %g to %g: %s" % (name, value, low, high, why))


def Native(line, off):
    """A line of a case with its carriage Y as the head reads it."""
    at = re.match(r"AT (\S+) (\S+) (.*)", line)
    if at:
        return "AT %s %g %s" % (at[1], float(at[2]) + off, at[3])
    return re.sub(r"\bY(-?[\d.]+)", lambda m: "Y%g" % (float(m[1]) + off), line) if line.startswith(("G1 ", "move ")) else line


def CheckOrder(g28):
    """Tail puts the refusal under the rails (#636) ahead of every home. Does it stand there in G28.cpp too?"""
    body = g28[g28.index("void GcodeSuite::G28()"):]
    if body.count("syringe_guard::refusesHome()") != 1:
        sys.exit("FAIL: G28.cpp asks refusesHome() %d times, not once" % body.count("syringe_guard::refusesHome()"))
    before = body[:body.index("if (syringe_guard::refusesHome()) {")]
    wait, stop = before.rfind("planner.synchronize();"), before.rfind("if (skippedAfterStop()) {")
    if not 0 <= wait < stop:
        sys.exit("FAIL: G28.cpp must wait for the queued moves, and look for a Stop, before it asks refusesHome()")
    for word in ("homeaxis(", "home_z_safely(", "do_z_clearance(", "do_blocking_move", "servo[", "MOVE_SERVO", "lampOffForLid(", "set_axis_never_homed(", "clear_rehome("):
        if word in before:
            sys.exit("FAIL: G28.cpp has %s ahead of refusesHome(): something moves before the refusal" % word)


def CheckTowerOrder(g1):
    """The tower's lock comes ahead of every other refusal, since a program halts on its line. Its head rules come after the
    way out of a power loss, which they count on, and ahead of the syringe guard and the queueing. Tail has the same order."""
    body = g1[g1.index("void GcodeSuite::G0_G1("):]
    words = ("while (planner.is_full()) idle();", "if (x1p_tower::refusesLine()) return;", "if (!motor_power::ok())", "#define REHOME_WHY ", "get_destination_from_command();   ",
             "!syringe_guard::isWayOut(destination)", "if (x1p_tower::endsLine()) {", "if (syringe_guard::refusesMove(destination)) {", "prepare_line_to_destination();")
    places = [body.find(w) for w in words]
    if places != sorted(places) or places[0] < 0 or any(body.count("x1p_tower::" + f) != 1 for f in ("refusesLine()", "endsLine()")):
        sys.exit("FAIL: G0_G1.cpp does not ask the X1P tower and the other guards in this order: " + ", ".join(words))


def WithTower(out, tail, g1):
    """The X1P tower's numbers, core, texts, lock and rules for the head, and its calls in G0/G1."""
    code, on, off = Read("src", "feature", "x1p_tower.cpp"), "", "\n  }\n"
    for f in ("  static FSTR_P text(", "  static bool refuse(", "  static float startPos(", "  static bool wayOutOpen(", "  void nextCommand(", "  bool refusesLine("):
        on += Cut(code, f, off)
    on += Cut(code, "  bool saysLocked()", "\n")
    rule = Cut(code, "    xyz_pos_t to = destination, from;", ", onlyZ));\n")
    numbers = "#define RMR_X1P_TOWER\n" + Cut(Read("Configuration.h"), "#if ENABLED(RMR_X1P_TOWER)\n\n", "\n#endif // RMR_X1P_TOWER\n")
    parts = {"@TOWERFIRST@": Cut(g1, "    if (x1p_tower::refusesLine())", "\n"), "@TOWERLAST@": Cut(g1, "    if (x1p_tower::endsLine()) {", "\n    }\n"),
             "@TOWERNEXT@": "x1p_tower::nextCommand();", "@TOWERHOMED@": "x1p_tower::homedNow();"}
    for name, value in parts.items():
        tail = tail.replace(name, value)
    tail = tail.replace('if (!strcmp(c, "RESET")) {', 'if (!strcmp(c, "RESET")) { x1p_tower::reset();')
    return out + numbers + TowerHead.replace("@TOWERCODE@", on).replace("@TOWERRULE@", rule), tail


def Program(build):
    head, switch, place, numbers = Builds[build]
    g28, g1, guards, guard = (Read(*p) for p in (("src", "gcode", "calibrate", "G28.cpp"), ("src", "gcode", "motion", "G0_G1.cpp"),
                                               ("src", "feature", "rmr_guards.cpp"), ("src", "feature", "syringe_guard.cpp")))
    off, clear = PerHead("RMR_HEAD_Y_OFFSET", head, numbers), PerHead("RMR_LID_CLEAR_Z", head)
    if head == 1 and off != 0:   # Gripper-A is the zero
        sys.exit("FAIL: %s: RMR_HEAD_Y_OFFSET is %g" % (build, off))
    if head == 1 and clear != 0.5:   # its lowest point at Z 0 is not measured, so only the top of travel is safe
        sys.exit("FAIL: %s: RMR_LID_CLEAR_Z is %g, not 0.5" % (build, clear))
    steps = re.search(r"(?m)^#define DEFAULT_AXIS_STEPS_PER_UNIT +\{ *([^}]*)\}", Read("Configuration.h"))[1]
    CheckOrder(g28)
    CheckTowerOrder(g1)
    out = Head.replace("@CONFIG@", Config(head, switch, place, numbers)).replace("@STEPS@", ", ".join(steps.split(",")[:7]))
    must = {"RMR_HEAD_Y_OFFSET": off, "RMR_LID_CLEAR_Z": clear, "X_MIN_POS": 0, "Y_MIN_POS": off, "Z_MIN_POS": 0}
    if head == 2:   # X homes to its switch, so its minimum is where the switch stands, as the head reads it
        CheckGripperB()
        must["X_MIN_POS"] = One("RMR_X_SWITCH_SHIFT", numbers) + PerHead("RMR_HEAD_X_OFFSET", 2, numbers)
    out += "".join('static_assert(float(%s) == float(%r), "%s is not this head\'s");\n' % (n, v, n) for n, v in must.items())
    out += "namespace syringe_guard {" + guard.split("namespace syringe_guard {")[1].split("#endif // RMR_SYRINGE_GUARD")[0]
    out += "namespace rmr_guards {\nenum class Block : uint8_t { None, Stopped, ZCrash, ZNotHomed, HeadLow };\n"
    for f in ("  static float headZ(", "  Block check(", "  static void printWhy(", "  bool lidMayOpenForHoming(", "  bool refusesXYHome("):
        out += Cut(guards, f, "\n  }\n")
    out += "static void lampOffForLid() {}\n}\n"
    homes = Cut(g28, "    // RMR (#594): a Stop (M410) while no axis homes", "    // 'R' to specify a specific raise")
    homes += Cut(g28, "      // Home Y (before X)", "        homeaxis(X_AXIS);\n\n      #endif\n    }\n").replace("#endif", "", 1)
    lock = Cut(g28, "  if (TERN1(Z_CRASH_SENSE, !zcrashRefused)", "\n  }\n")
    tail = Tail.replace("@DEFINES@", Cut(g28, "  #define G28_NO_X_HOME ", "\n") + Cut(g28, "  #define G28_HAS_HOMED(", "\n")).replace("@HOMES@", homes)
    tail = tail.replace("@LOCK@", lock).replace("@UNDER@", Cut(g28, "  // RMR (#636): Z homes first and lifts the head.", "    }\n  #endif\n"))
    tail = tail.replace("@REHOME@", Cut(g1, "    #define REHOME_WHY ", "return; }\n"))
    tail = tail.replace("@WAYOUT@", Cut(g1, "    if (rehomeLock && !syringe_guard::isWayOut(destination)) {", "\n    }\n"))
    if build in Towers:
        out, tail = WithTower(out, tail, g1)
    tail = re.sub(r"@TOWER[A-Z]+@", "", tail)
    rails = head == 2 and place == 1
    kind = ("R" if rails else "B" if head == 2 else "A") + ("X" if switch else "")
    kinds = {kind, kind.replace("R", "B"), {"RX": "RD" if numbers is Deep else "RF", "BX": "NX"}.get(kind)}
    if build in Towers:
        kinds = {"T" + kind}
    low, top = Low % ("%.2f" % clear), Limits(head, numbers)
    y = float(steps.split(",")[1])   # after a Stop, Y at its rear end moves on by the rounding of one step, if that end is no whole step
    rear = "" if abs(round(off * y) / y - off) < 1e-6 else " Y%g" % off
    cases = []
    for name, builds, steps in Cases:
        if not kinds & set((builds or "A,AX,B,BX").split(",")):
            continue
        cases.append('  Do("RESET");\n')
        relative = False
        for cmd, want in steps:
            if isinstance(want, dict):
                want = next(want[k] for k in (kind, kind[0], kind.replace("R", "B"), "") if k in want)
            relative = relative or cmd == "G91"
            cmd = cmd if relative else Native(cmd, off)
            want = want if want is ... else [re.sub("([XYZ])<max>", lambda m: "%s%g" % (m[1], top[m[1]]), Native(w, off)).replace("<rear>", rear) for w in want]
            cases.append("  Step(%s, %s);\n" % (Lit(cmd), "nullptr" if want is ... else Lit("".join(w + "\n" for w in want).replace(Low, low))))
        cases.append("  End(%s);\n" % Lit(name))
    return out + tail.replace("@CASES@", "".join(cases))


def Run():
    p = argparse.ArgumentParser()
    p.add_argument("--cxx", default=None)
    p.add_argument("-v", action="store_true", help="print every case")
    a = p.parse_args()
    cxx = a.cxx or next((c for c in ("g++", "clang++") if shutil.which(c)), None)
    if not cxx:
        sys.exit("no host C++ compiler found (g++ or clang++); pass --cxx")
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        for i, build in enumerate(Builds):
            src, exe = os.path.join(d, "g28_%d.cpp" % i), os.path.join(d, "g28_%d.exe" % i)
            with open(src, "w", encoding="utf-8") as f:
                f.write(Program(build))
            r = subprocess.run([cxx, "-std=c++17", "-I", os.path.join(Marlin, "src", "feature"), "-o", exe, src], capture_output=True, text=True)
            if r.returncode:
                sys.exit("the cut firmware code does not compile:\n" + r.stderr[:6000])
            r = subprocess.run([exe] + (["-v"] if a.v else []), capture_output=True, text=True, timeout=30)
            print("%s: %s" % (build, r.stdout.strip()))
            bad += r.returncode != 0
    sys.exit(bad != 0)


if __name__ == "__main__":
    Run()
