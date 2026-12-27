# Mask generator (issue 565): turns the P and N stencil drawings of a device (DXF) into printable masks (STEP), checks them,
# compares them with every design in the mask library, and saves design and mask with the ID from the lab's labeling app.
#
# Operators start "Mask Generator.cmd". From a shell: python mask_generator.py [--console], with FreeCAD's own Python or any
# Python 3.9 with numpy. README.md in this folder is the guide.
#
# This file holds the order of work and every question. The window (mask_window.py) and the console below only show them.
# pi_library.py compares and exchanges the records with the library on the Pi (issue 633).

import argparse
import concurrent.futures
import contextlib
import copy
import glob
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
if Here not in sys.path:
    sys.path.insert(0, Here)

import numpy as np

import dxf_reader
import mask_frame
import mask_library as L
import mask_picture
import outline_geometry as G
import pi_library
import pi_link
import stencil_checks as C

Version = "1.1"
OtherPole = {"P": "N", "N": "P"}
LayerRoles = {
    "openings": ("0", "OPENINGS", "OPENING", "CUT", "STENCIL"),
    "marks": ("REGISTRATION", "REG", "MARKS", "FIDUCIAL", "FIDUCIALS"),
    "contact": ("CONTACT", "CONTACTS", "TABS"),
    "ignore": ("NOTES", "TEXT", "DIMENSIONS", "DIM", "DEFPOINTS", "FRAME", "CONSTRUCTION", "CENTERLINE"),
}


class Cancelled(Exception):
    """The operator stopped. Nothing was saved."""


class Refused(Exception):
    """The tool will not go on; the text says why, for the operator."""


# ---------------------------------------------------------------- asking
class Console:
    """Questions as plain text. An empty line takes the first answer; "q" cancels anywhere."""

    def Say(self, text, level="note"):
        print({"warn": "WARNING: ", "refuse": "PROBLEM: "}.get(level, "") + text)

    def _Line(self, prompt):
        try:
            t = input(prompt).strip()
        except EOFError:
            raise Cancelled()
        if t.lower() == "q":
            raise Cancelled()
        return t

    def Ask(self, key, question, options):
        """options: (answer, label) pairs, the first is the default. Returns the answer."""
        print("\n" + question)
        for i, (_, label) in enumerate(options):
            print("  %d  %s" % (i + 1, label))
        while True:
            t = self._Line("Your choice [1]: ") or "1"
            if t.isdigit() and 1 <= int(t) <= len(options):
                return options[int(t) - 1][0]
            print("Type a number from 1 to %d, or q to cancel." % len(options))

    def AskText(self, key, question, default, check):
        """check(text) returns (value, problem)."""
        print("\n" + question)
        while True:
            value, problem = check(self._Line("%s: " % ("[%s]" % default if default else "")) or default)
            if not problem:
                return value
            print(problem)

    def AskFiles(self, key, question):
        print("\n%s\nOne file per line, an empty line to finish." % question)
        out = []
        while True:
            t = self._Line("File: ").strip('"')
            if not t:
                if out:
                    return out
                print("At least one file is needed, or q to cancel.")
            elif os.path.isfile(t):
                out.append(t)
            else:
                print("There is no such file: %s" % t)

    def Show(self, scene, path):
        print("Picture: %s" % path)

    def Busy(self, text):
        print(text)


# ---------------------------------------------------------------- one drawing
class Stencil:
    """One drawing of the set, in mm as drawn, and what becomes of it."""

    def __init__(self, path, polarity):
        self.Path, self.Polarity = path, polarity
        self.Openings, self.Marks, self.Contacts = [], [], []
        self.Scale, self.Layers, self.Motion = 1.0, {}, G.Motion()
        self.Hash, self.Lines = "", []                                    # Lines: all of the file, in its own units
        self.SwapOk = self.MotionOk = False
        self.Design, self.Number, self.Revision, self.Existing = None, None, None, None      # Existing: the library's record, if it is used
        self.Print, self.Void, self.Why = True, None, ""

    def Cuts(self):
        return self.Openings + self.Marks

    def Shape(self):
        return G.Shape(self.Cuts())

    def Move(self, motion):
        self.Openings, self.Marks, self.Contacts = (G.Moved(o, motion) for o in (self.Openings, self.Marks, self.Contacts))
        m = motion.Matrix() @ self.Motion.Matrix()                        # the new motion after the one done before
        t = motion.Points(np.array([[self.Motion.Dx, self.Motion.Dy]]))[0]
        mirror = bool(np.linalg.det(m) < 0)
        first = m @ np.array([-1.0, 0.0]) if mirror else m @ np.array([1.0, 0.0])
        self.Motion = G.Motion(math.degrees(math.atan2(first[1], first[0])), mirror, float(t[0]), float(t[1]))

    def Name(self):
        return "%s r%d" % (self.Design, self.Revision)


def RoleOf(layer):
    return next((role for role, names in LayerRoles.items() if layer.upper() in names), None)


def ReadStencil(ui, path, polarity, limits):
    """Read, scale and check one drawing on its own."""
    name = os.path.basename(path)
    s = Stencil(path, polarity)
    ui.Busy("Reading %s." % name)
    try:
        d = dxf_reader.ReadDxf(path, lambda layer: RoleOf(layer) == "ignore")
        with open(path, "rb") as f:
            s.Hash = hashlib.sha256(f.read()).hexdigest()
    except FileNotFoundError:
        raise Refused("There is no such file: %s" % path)
    except OSError as e:
        raise Refused("%s cannot be read: %s" % (name, e.strerror or e))
    except dxf_reader.DxfError as e:
        raise Refused("%s: %s" % (name, e))
    ui.Say("%s, %s stencil:" % (name, polarity))
    for kind, n in sorted(d.Skipped.items()):
        ui.Say("  left out: %d x %s" % (n, kind))

    # what is on each layer
    known = [n for n in d.Layers if RoleOf(n)]
    for layer, items in d.Layers.items():
        role = RoleOf(layer)
        if layer in d.Hidden:
            role = "ignore"
            ui.Say("  layer %s is switched off in the file, so it is left out" % layer, "warn")
        elif role is None and len(d.Layers) == 1:
            role = "openings"
        elif role is None:
            ignore = ("ignore", "Nothing that gets cut: leave it out")
            roles = [("openings", "Openings of the stencil"), ("marks", "Registration marks"), ("contact", "Contact tabs that must stay free")]
            role = ui.Ask("layer", "%s has a layer called %s with %d lines or arcs. What is on it?" % (name, layer, len(items)),
                          [ignore] + roles if known else roles + [ignore])
        s.Layers[layer] = role
    if "openings" not in s.Layers.values():
        raise Refused("%s: no layer holds the openings. Draw them on a layer called OPENINGS." % name)

    # the unit
    unit, scale, size, odd = C.Unit(d, limits, [n for n, role in s.Layers.items() if role in ("openings", "marks")])
    if scale is None or odd:
        if odd:
            ui.Say(odd.Text, "warn")
        units = {"mm": 1.0, "cm": 10.0, "inch": 25.4}
        order = ["mm", "inch"]
        if size <= limits["SmallSize"]:                    # small numbers: the largest unit with which it still fits comes first
            order = sorted(units, key=lambda u: (size * units[u] > 2 * limits["RefuseR"], -units[u]))
        words = {"mm": "millimeters", "cm": "centimeters", "inch": "inches"}
        options = [(u, "The drawing is in %s: the openings are %.2f mm across" % (words[u], size * units[u])) for u in order]
        if scale is not None and unit not in order:
            options.append(("file", "The file is right, the unit is %s: the openings are %.2f mm across" % (unit, size * scale)))
        answer = ui.Ask("units", "%s: which unit is it drawn in?%s" % (name, "" if odd else " The file does not say."), options)
        scale = units.get(answer, scale)
        unit = {"file": unit}.get(answer, answer)
    ui.Say("  unit: %s" % unit)
    s.Scale = scale
    s.Lines = [[float(v) for v in x] for x in d.AllSegments()]

    for layer, items in d.Layers.items():
        role = s.Layers[layer]
        if role == "ignore":
            ui.Say("  layer %s: left out" % layer)
            continue
        loops, problems = G.Join([tuple(v * scale for v in x[:4]) + x[4:] for x in items])
        if problems:
            raise Refused("%s, layer %s: the outlines are not clean.\n%s" % (name, layer, "\n".join(
                "- %s at x %.2f, y %.2f" % p for p in problems[:8])))
        {"openings": s.Openings, "marks": s.Marks, "contact": s.Contacts}[role].extend(loops)
        ui.Say("  layer %s: %d %s" % (layer, len(loops), {"openings": "openings", "marks": "registration marks",
                                                       "contact": "contact zones"}[role]))
    bad = [f for f in C.CheckOutlines(s.Cuts(), limits) if Tell(ui, f)]
    if bad:
        raise Refused("%s cannot become a mask:\n%s" % (name, "\n".join("- " + f.Text for f in bad)))
    return s


def Tell(ui, finding):
    """Say a finding; True when it stops the run."""
    if finding.Level != "refuse":
        ui.Say(finding.Text, finding.Level)
    return finding.Level == "refuse"


# ---------------------------------------------------------------- comparing with the library
class Known:
    """The library's designs as shapes, made once."""

    def __init__(self, library):
        self.Library, self.Shapes = library, {}

    def Shape(self, d):
        key = (d["Design"], d["Revision"])
        if key not in self.Shapes:
            self.Shapes[key] = G.Shape([np.array(o, float) for o in d["Outlines"] + d["Marks"]])
        return self.Shapes[key]

    def Exact(self, s, polarity):
        """Records with exactly these shapes in this place, the newest revision first."""
        mine = s.Shape()
        return [d for d in self._Newest(polarity) if G.Same(self.Shape(d), mine)]

    def MovedCopy(self, s):
        """(record, motion from the library's drawing to this one, the same with a mirror) or None. One of the motions can be
        None; a symmetric stencil has both. A plain move is looked for first."""
        mine, best = s.Shape(), None

        def Rank(plain):
            return 2 if plain is None else 0 if plain.OnlyMoves() else 1
        for d in self._Newest(s.Polarity):
            plain, mirrored = G.FindMotions(self.Shape(d), mine)
            if (plain or mirrored) and (best is None or Rank(plain) < Rank(best[1])):
                best = (d, plain, mirrored)
                if Rank(plain) == 0:
                    break
        return best

    def Alike(self, d, s):
        """How much of its area a drawing shares with a design, 0 to 1: (as it is drawn, the best when turned or mirrored)."""
        a, b = self.Shape(d), s.Shape()

        def At(m):
            return G.Likeness([m.Points(f) for f in a.Flat], b.Flat)
        return max(At(G.Motion()), At(G.Placed(a, b, 0.0, False))), max(
            At(G.Placed(a, b, deg, mirror)) for mirror in (False, True) for deg in (0.0, 90.0, 180.0, -90.0) if deg or mirror)

    def SetFits(self, record, stencils, m):
        """How well the other drawings of a set, moved by m, fit the stencils that were made together with this record."""
        out = [0.0]
        for s in stencils:
            flat = [m.Points(f) for f in s.Shape().Flat]
            with_ = [self.Library.Design(*w) for w in record["MadeWith"]]
            out += [G.Likeness(flat, self.Shape(w).Flat) for w in with_ if w and w["Outlines"] and w["Polarity"] == s.Polarity]
        return max(out)

    def _Newest(self, polarity):
        return sorted((d for d in self.Library.Designs(polarity) if d["Outlines"]), key=lambda d: (d["Created"], d["Revision"]), reverse=True)


def Title(record):
    return "%s r%d" % (record["Design"], record["Revision"])


def NamedPole(path):
    """The polarity that a file's name ends in, P or N, or ""."""
    m = PoleEnd.search(os.path.splitext(os.path.basename(path))[0])
    return m.group(2)[0].upper() if m else ""


def Exchange(stencils):
    for t in stencils:
        t.Polarity, t.SwapOk, t.MotionOk = OtherPole[t.Polarity], True, False


def SettleSwap(ui, known, stencils):
    """P given as N and the reverse: by the library's shapes, then by the file names."""
    stop, swap = ("cancel", "Stop, so I can check the files"), ("swap", "Exchange P and N")
    keep = ("keep", "It is intended: go on as given")
    new = [s for s in stencils if not known.Exact(s, s.Polarity)]
    other = {id(s): known.Exact(s, OtherPole[s.Polarity]) for s in new}
    hits = [s for s in new if other[id(s)]]
    what = " and ".join("the %s drawing %s has the shapes of %s" % (s.Polarity, os.path.basename(s.Path), Title(other[id(s)][0])) for s in hits)
    if hits and len(hits) == len(stencils):
        asks = [(stencils, "WARNING: P and N are swapped: %s." % what, [swap, stop, keep])]
    else:
        asks = [([s], "WARNING: the %s drawing %s has the shapes of the library's %s stencil %s. Either P and N are swapped, or the "
                 "drawing was mirrored on export." % (s.Polarity, os.path.basename(s.Path), OtherPole[s.Polarity], Title(other[id(s)][0])),
                 [stop, swap, keep]) for s in hits]
    for which, text, options in asks:
        answer = ui.Ask("swapped", text, options)
        if answer == "cancel":
            raise Cancelled()
        if answer == "swap":
            return Exchange(stencils)
        for s in which:
            s.SwapOk = True

    # shapes the library knows need no name; for the others the file name is the only hint
    wrong = [s for s in new if not s.SwapOk and NamedPole(s.Path) == OtherPole[s.Polarity]]
    if not wrong:
        return
    right = [s for s in stencils if s not in new or NamedPole(s.Path) == s.Polarity]
    answer = ui.Ask("names", "WARNING: the file names do not fit P and N: %s." % " and ".join(
        "%s was given as %s" % (os.path.basename(s.Path), s.Polarity) for s in wrong),
        ([stop] if right else [swap, stop]) + [("keep", "The file names are wrong: go on as given")])
    if answer == "cancel":
        raise Cancelled()
    if answer == "swap":
        Exchange(stencils)


def SettleDrawings(ui, known, stencils):
    """Swapped, moved, turned and mirrored drawings: warn, ask, and put back what was a mistake. This ends with any answers:
    the whole set is moved only while none of its drawings is in its place, and every move puts one there."""
    SettleSwap(ui, known, stencils)
    while True:
        again = False
        for s in [s for s in stencils if not known.Exact(s, s.Polarity)]:
            hit = None if s.MotionOk else known.MovedCopy(s)
            if not hit:
                continue
            record, m, mirrored = hit
            m = m or mirrored
            tail = " The tool offers to center every set, so the whole set need not be moved in the drawing." if m.OnlyMoves() else (
                " A mirrored copy is often an export mistake." if m.Mirror else "")
            options = [("set", "It is a mistake: put the whole set back the way it is in the library"),
                       ("one", "It is a mistake in this drawing only: put this one back"),
                       ("keep", "It is intended: go on with the drawing as it is"), ("cancel", "Stop, so I can check the files")]
            others = [t for t in stencils if t is not s]
            right = [t for t in others if known.Exact(t, t.Polarity)]
            if right:                                      # moving the whole set would put these out of their place
                del options[0]
                tail = " The %s drawing %s is as in the library.%s" % (right[0].Polarity, os.path.basename(right[0].Path), tail)
            elif mirrored and not m.Mirror:
                # the drawing itself cannot tell; the rest of the set may
                options.insert(1, ("setmirror", "It is a mistake, and the whole set is mirrored: put it back that way"))
                tail += " It is symmetric, so the tool cannot see from it whether the set was mirrored on export."
                if known.SetFits(record, others, mirrored.Inverse()) > known.SetFits(record, others, m.Inverse()) + 0.1:
                    options.insert(0, options.pop(1))
                    tail += " The rest of the set fits %s better MIRRORED." % Title(record)
                else:
                    tail += " Check the picture."
            answer = ui.Ask("moved", "WARNING: the %s drawing %s has the shapes of %s, but %s.%s Is that intended?" % (
                s.Polarity, os.path.basename(s.Path), Title(record), m.Text(), tail), options)
            if answer == "cancel":
                raise Cancelled()
            if answer == "keep":
                s.MotionOk = True
                continue
            back = (mirrored if answer == "setmirror" else m).Inverse()
            for t in [s] if answer == "one" else stencils:
                t.Move(back)
                t.MotionOk = False
            s.MotionOk = True                              # never asked twice, also when rounding leaves it just beside its place
            again = True
            break
        if not again:
            return


PoleEnd = re.compile(r"(^|[-_ .]+)(P|N|pos|neg|positive|negative)[0-9]*$", re.I)


def BaseName(design):
    """The set's name without the polarity: fin-P, fin_N2 and "fin pos" are all fin, but pin stays pin."""
    return PoleEnd.sub("", design)


def CleanName(text):
    """(name, problem). Spaces and dots become a dash; anything else that cannot be in a name is asked again."""
    t = BaseName(re.sub(r"[\s.]+", "-", str(text).strip())).strip("-_")
    odd = sorted(set(re.findall(r"[^A-Za-z0-9_-]", t)))
    if odd:
        return "", "A name can only have the letters a to z, digits, - and _. These do not work: %s" % " ".join(odd)
    if not L.NameRule.fullmatch(t):
        return "", "A name has up to 24 letters, digits, - or _, starts with a letter or digit, and is not just P or N."
    return t, ""


def FreeName(pi, stencils):
    """The check of a new design's name: CleanName, short enough with its -P or -P1, and none about which this PC and the Pi do
    not agree."""
    poles = [s.Polarity for s in stencils]
    def Check(text):
        base, problem = CleanName(text)
        new = sorted({s.Polarity for s in stencils if not s.Existing and not s.Design})
        room = 20 if any(poles.count(pole) > 1 for pole in new) else 22       # of the 24 letters that the library on the Pi takes
        if not problem and len(base) > room:
            return "", "The name of this design can have up to %d letters, because the tool adds the polarity." % room
        taken = [n for n in ("%s-%s" % (base, pole) for pole in new if poles.count(pole) == 1) if n.lower() in pi.Names]
        if taken and not problem:
            return "", "The name %s cannot be used: this PC and the Pi do not agree about the design that has it." % taken[0]
        return base, problem
    return Check


def SettleDesigns(ui, library, known, stencils, frame, given, pi):
    """Which design and revision each drawing is, and which masks get printed."""
    default = CleanName(BaseName(os.path.splitext(os.path.basename(stencils[0].Path))[0]))[0]
    base = CleanName(given)[0] if given else ""
    if not base:
        base = ui.AskText("name", "What is the design called? The tool adds -P and -N itself.", default, CleanName)
    exact = {id(s): known.Exact(s, s.Polarity) for s in stencils}
    # of several revisions with the same shapes, take the ones that sit at the same place on their masks
    shifts = [set(tuple(d["Shift"]) for d in e) for e in exact.values() if e]
    common = set.intersection(*shifts) if shifts else set()
    found = []
    for s in stencils:
        e = [d for d in exact[id(s)] if tuple(d["Shift"]) in common] or exact[id(s)]
        if e:
            s.Existing, s.Design, s.Revision = e[0], e[0]["Design"], e[0]["Revision"]
            found.append(s)
    for s in found:
        if BaseName(s.Design).lower() != base.lower():
            if ui.Ask("othername", "The %s drawing is already in the library as %s, not under the name %s. One design does not get "
                      "two names." % (s.Polarity, Title(s.Existing), base),
                      [("use", "Use the design that is there: %s" % Title(s.Existing)), ("cancel", "Stop")]) == "cancel":
                raise Cancelled()
    bases = sorted({BaseName(s.Design) for s in found})
    fresh = [s for s in stencils if not s.Existing]
    if fresh and found and base.lower() not in [b.lower() for b in bases]:
        base = ui.Ask("whichname", "The %s drawing is new. Which design does it belong to?" % " and the ".join(s.Polarity for s in fresh),
                      [(b, "%s: it is a change of that design" % b) for b in bases] + [(base, "%s: a new design" % base)])
    for s in found:
        SettleExisting(ui, library, s, frame)
    for s in fresh:
        base = SettleNew(ui, library, known, stencils, s, base, pi)
    for i, s in enumerate(stencils):
        for t in stencils[:i]:
            if s.Design.lower() == t.Design.lower():
                raise Refused("%s and %s are both %s. Give each design only once in a set." % (
                    os.path.basename(t.Path), os.path.basename(s.Path), s.Design if s.Revision != t.Revision else s.Name()))


def SettleNew(ui, library, known, stencils, s, base, pi):
    """Name one new drawing; returns the base name, which the rest of the set uses too."""
    check = FreeName(pi, stencils)
    while True:
        problem = check(base)[1]
        if problem:
            base = ui.AskText("name", "%s What is this design called?" % problem, "", check)
        several = sum(t.Polarity == s.Polarity for t in stencils) > 1
        taken = {t.Design.lower() for t in stencils if t.Design}
        taken |= pi.Names
        names = ["%s-%s%d" % (base, s.Polarity, k) for k in range(1, 100)] if several else ["%s-%s" % (base, s.Polarity)]
        there = {}                                                        # the designs of this name, their newest revisions
        for d in library.Designs(s.Polarity):
            if re.fullmatch(re.escape("%s-%s" % (base, s.Polarity)) + "[0-9]*" * several, d["Design"], re.I) and d["Design"].lower() not in taken:
                if d["Design"] not in there or d["Revision"] > there[d["Design"]]["Revision"]:
                    there[d["Design"]] = d
        fresh = next(n for n in names if not library.Revisions(n) and n.lower() not in taken) if several or not there else ""
        if not there:
            s.Design, s.Revision, s.Why = fresh, 1, "new design"
            return base
        # the design that looks most like the drawing comes first
        alike = {name: known.Alike(d, s) if d["Outlines"] else (0.0, 0.0) for name, d in there.items()}
        order = sorted(there, key=lambda n: -max(alike[n]))
        text = "The library already has %s, with other shapes than the %s drawing %s." % (
            ", ".join("%s up to revision %d" % (n, there[n]["Revision"]) for n in order), s.Polarity, os.path.basename(s.Path))
        now, turned = alike[order[0]]
        if turned > now + 0.1 and turned > 0.7:
            text = "WARNING: the %s drawing %s looks like a changed %s that was TURNED OR MIRRORED: %.0f %% of the area fits then, " \
                   "against %.0f %% as it is drawn. That is often an export mistake.\n%s" % (
                       s.Polarity, os.path.basename(s.Path), order[0], 100 * turned, 100 * now, text)
        options = [("revision" if k == 0 else "revision:" + n, "Make this drawing revision %d of %s%s" % (
            there[n]["Revision"] + 1, n, " (%.0f %% the same)" % (100 * alike[n][0]) if there[n]["Outlines"] else "")) for k, n in enumerate(order)]
        if fresh:
            options.append(("add", "It is one more stencil of this design: call it %s" % fresh))
        answer = ui.Ask("samename", text, options + [("rename", "It is another design: give it another name"), ("cancel", "Stop")])
        if answer == "cancel":
            raise Cancelled()
        if answer == "add":
            s.Design, s.Revision, s.Why = fresh, 1, "new design"
            return base
        if answer != "rename":
            name = order[0] if answer == "revision" else answer.split(":", 1)[1]
            s.Design, s.Revision, s.Why = name, there[name]["Revision"] + 1, "new revision"
            return base
        base = ui.AskText("name", "What is the other design called?", "", check)


def Where(m):
    place = {"library": "in the machine's library", "fork": "on the fork", "head": "on the head", "out": "taken out of the machine"}
    return "%s: %s%s%s, frame %s/%s" % (m["Id"], m["State"], ", " + place[m["Place"]] if m["Place"] else "",
                                        ", slot %s" % m["Slot"] if m["Slot"] else "", m["FrameName"], m["FrameVersion"])


def SettleExisting(ui, library, s, frame):
    """The same shapes are in the library: reprint, use what is there, or mark a failed print."""
    title = Title(s.Existing)
    masks = [m for m in library.Masks(s.Design, s.Revision) if m["State"] not in L.Gone]
    same = [m for m in masks if (m["FrameName"], m["FrameVersion"]) == (frame["Name"], frame["Version"])]
    lines, options = [], []
    reprint = ("reprint", "Print another one: same design and revision, new ID")
    if same:
        head = "%s is already in the library, on this mask frame." % title
        lines = [Where(m) for m in masks]
        options = [("reuse", "Print nothing for it: use the mask that is there"), reprint]
    elif masks:
        head = "%s is in the library, but the mask frame has changed since (now %s/%s)." % (title, frame["Name"], frame["Version"])
        fits = []
        for m in masks:
            ok, why = mask_frame.StillFits(frame, m["FrameName"], m["FrameVersion"])
            fits.append(ok)
            lines.append("%s. %s%s" % (Where(m), {True: "Still fits the machine", False: "Does NOT fit the machine any more",
                                                  None: "Not known whether it still fits the machine"}[ok], ": " + why if why else ""))
        options = [("reprint", "Print it on the new frame: same design and revision, new ID")]
        if any(f is not False for f in fits):
            options.append(("reuse", "Print nothing for it: use the old mask"))
    else:
        gone = library.Masks(s.Design, s.Revision)
        head = "%s is in the library, but no usable mask of it%s." % (title, " is left" if gone else " was made")
        lines = [Where(m) for m in gone]
        options = [reprint]
    if masks:
        options.append(("failed", "An earlier print failed or broke: mark it and print a new one"))
    options.append(("cancel", "Stop"))
    answer = ui.Ask("existing", "\n".join([head] + ["- " + l for l in lines]), options)
    if answer == "cancel":
        raise Cancelled()
    s.Print = answer != "reuse"
    s.Why = {"reuse": "stays as it is", "reprint": "reprint"}.get(answer, "replaces a mask")
    if answer == "reprint" and masks and not same:
        s.Why = "same design on the new frame"
    if answer == "failed":
        maskId = masks[0]["Id"] if len(masks) == 1 else ui.Ask("whichmask", "Which mask?", [(m["Id"], Where(m)) for m in masks])
        state = ui.Ask("whatfailed", "What happened to mask %s?" % maskId, [
            ("void", "The print failed, it never became a mask"), ("retired", "It broke or wore out")])
        s.Void = (maskId, state, "replaced by a reprint")


def SettleShift(ui, library, stencils, limits, pi):
    """One common shift for P and N, so that they keep lining up. A mask that is there already fixes it."""
    def Fits(shift, group):
        return all(C.CheckReach(G.Moved(s.Cuts(), G.Motion(0, False, *shift)), limits)[0] <= limits["RefuseR"] + 1e-6 for s in group)

    k = G.EnclosingCircle(np.vstack([G.Flatten(o) for s in stencils for o in s.Cuts()]))
    fresh = (round(-k[0], 3) + 0.0, round(-k[1], 3) + 0.0)
    if math.hypot(*fresh) < 0.01:
        fresh = (0.0, 0.0)
    old = [s for s in stencils if s.Existing]
    shifts = sorted({tuple(s.Existing["Shift"]) for s in old})
    apart = max([math.hypot(a[0] - b[0], a[1] - b[1]) for a in shifts for b in shifts], default=0.0)
    if not old:
        shift = fresh
        reach = [max(G.MaxRadius(o)[0] for s in stencils for o in G.Moved(s.Cuts(), G.Motion(0, False, *m))) for m in (fresh, (0, 0))]
        if not Fits((0.0, 0.0), stencils):
            if math.hypot(*fresh) >= 0.01 and Fits(fresh, stencils):
                ui.Say("Where the set is drawn, the openings reach r %.1f, too far for the mask (at most r %.1f). The tool moved P and N "
                       "together by (%.2f, %.2f) mm, to the center. They now reach r %.1f." % (reach[1], limits["RefuseR"], *fresh, reach[0]))
        elif math.hypot(*fresh) >= 0.01:
            if ui.Ask("center", "The set is not centered on the mask. Move P and N together by (%.2f, %.2f) mm? The openings then reach "
                      "r %.1f instead of r %.1f." % (fresh + tuple(reach)), [("center", "Yes, center the set"),
                                                                       ("asdrawn", "No, leave it where it is drawn")]) == "asdrawn":
                shift = (0.0, 0.0)
    elif apart <= 0.01 and Fits(shifts[0], stencils):
        return shifts[0]
    else:
        if apart > 0.01:
            why = "WARNING: these stencils sit at different places on their masks, up to %.2f mm apart:\n%s\nP and N would not line up." % (
                apart, "\n".join("- %s: shifted by (%.2f, %.2f)" % (Title(s.Existing), *s.Existing["Shift"]) for s in old))
        else:
            why = ("WARNING: at the place where %s sits on its mask, the new drawing reaches beyond r %.1f. Paired with a mask made at "
                   "another place, P and N would not line up." % (Title(old[0].Existing), limits["RefuseR"]))
        if not Fits(fresh, stencils):
            raise Refused(why + "\nThe set does not fit centered either.")
        if ui.Ask("recenter", why, [("recenter", "Center the whole set again and print all of its masks, as new revisions"),
                                    ("cancel", "Stop")]) == "cancel":
            raise Cancelled()
        for s in old:
            if s.Design.lower() in pi.Names:
                raise Refused("%s cannot get a new revision: the Pi has another record in its place." % s.Design)
            s.Revision = library.Revisions(s.Design)[-1]["Revision"] + 1
            s.Existing, s.Print, s.Why = None, True, "new revision: same shapes at another place on the mask"
        shift = fresh
    return shift


# ---------------------------------------------------------------- building
def FindFreeCad():
    """The command that runs FreeCAD without a window. RMR_FREECADCMD (a path, or a JSON list) overrides the search."""
    own = os.environ.get("RMR_FREECADCMD")
    if own:
        return json.loads(own) if own.lstrip().startswith("[") else [own]
    exe = "freecadcmd.exe" if os.name == "nt" else "freecadcmd"
    places = [os.path.join(os.path.dirname(sys.executable), exe)]
    for root in (os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA") and os.path.join(os.environ["LOCALAPPDATA"], "Programs")):
        if root:
            places += sorted(glob.glob(os.path.join(root, "FreeCAD*", "bin", exe)), reverse=True)
    places += [os.path.join(p, exe) for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    found = next((p for p in places if os.path.isfile(p)), None)
    if not found:
        raise Refused("FreeCAD was not found on this PC. Install FreeCAD 1.1, or set RMR_FREECADCMD to its freecadcmd.")
    return [found]


@contextlib.contextmanager
def TempFolder():
    """A temporary folder. That a virus scanner holds a file in it at the end is no error of the run."""
    folder = tempfile.mkdtemp(prefix="rmr_mask_")
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)


Running = []                                                              # the FreeCAD processes of this run


def Kill(p):
    if os.name == "nt":                                                   # with its children
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=0x08000000)
    else:
        p.kill()


def StopBuilds():
    """End this run's FreeCAD processes; no new one starts. For a window that closes."""
    Running.append(None)
    for p in [p for p in Running if p]:
        Kill(p)


def RunWorker(command, job, folder, name):
    """Build one mask in its own FreeCAD process. Returns the result, or raises Refused."""
    if None in Running:
        raise Cancelled()
    path, result = os.path.join(folder, name + ".job.json"), os.path.join(folder, name + ".result.json")
    job = dict(job, Here=Here, Result=result)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(job, f)
    flags = 0x08000000 | 0x4000 if os.name == "nt" else 0                 # no console window, below normal priority
    # its own settings file, so that a PC's import preferences do not change what the second DXF reading gives
    command = command + ["-u", os.path.join(folder, name + ".user.cfg"), os.path.join(Here, "mask_worker.py")]
    logPath = os.path.join(folder, name + ".log")
    try:
        with open(logPath, "wb") as log:
            p = subprocess.Popen(command, env=dict(os.environ, RMR_MASK_JOB=path), cwd=folder, stdin=subprocess.DEVNULL, stdout=log,
                                 stderr=subprocess.STDOUT, creationflags=flags)
            Running.append(p)
            try:
                p.wait(3000)
            except subprocess.TimeoutExpired:
                Kill(p)
                raise Refused("FreeCAD did not finish %s within 50 minutes." % name)
            finally:
                Running.remove(p)
    except OSError as e:
        raise Refused("FreeCAD did not run: %s" % e)
    with open(logPath, encoding="utf-8", errors="replace") as log:
        said = log.read()[-1500:]
    if not os.path.exists(result):
        raise Refused("FreeCAD ended without a result for %s.\n%s" % (name, said))
    with open(result, encoding="utf-8") as f:
        data = json.load(f)
    if data.get("Ok") is not True:
        raise Refused("%s: %s" % (name, data.get("Error", "no reason given")))
    return data


def ToolVersion():
    """This tool's version, and the commit of the checkout it runs from."""
    try:
        flags = 0x08000000 if os.name == "nt" else 0
        r = subprocess.run(["git", "-C", Here, "describe", "--always", "--dirty", "--abbrev=12"], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, creationflags=flags, timeout=20)
        commit = r.stdout.decode().strip()
    except (OSError, subprocess.TimeoutExpired):
        commit = ""
    return Version + (" (%s)" % commit if commit else "")


def FrameData(frame):
    return {k: v for k, v in frame.items() if k != "Path"}


def MarkLines(s):
    """What the rear left tab says: the design's number, and the revision below it."""
    return ["%d" % s.Number, "R%d" % s.Revision]


def BuildMasks(ui, stencils, frame, shift, folder):
    """One STEP per mask, two at a time: {id(stencil): path}."""
    command = FindFreeCad()
    ui.Busy("Building and checking %d mask%s in FreeCAD. This takes about a minute." % (len(stencils), "s"[:len(stencils) > 1]))
    steps = {}
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        jobs = []
        for s in stencils:
            step = os.path.join(folder, "%s_r%d.step" % (s.Design, s.Revision))
            jobs.append((s, step, pool.submit(RunWorker, command, dict(
                FrameData=FrameData(frame), Outlines=[o.tolist() for o in G.Moved(s.Cuts(), G.Motion(0, False, *shift))],
                Letter=s.Polarity, Lines=MarkLines(s), Step=step, Dxf=os.path.abspath(s.Path), DxfLines=s.Lines), folder,
                "%s_r%d" % (s.Design, s.Revision))))
        for s, step, job in jobs:
            for note in job.result()["Notes"]:
                ui.Say("  %s: %s" % (s.Name(), note))
            steps[id(s)] = step
    return steps


def RecordFrame(ui, path):
    """Write the frame's fingerprint and the text of today's checks on it. Done by whoever changes the frame."""
    frame, old = mask_frame.LoadFrame(path, recorded=False), None
    if os.path.exists(mask_frame.RecordPath(path)):
        with open(mask_frame.RecordPath(path), encoding="utf-8") as f:
            old = json.load(f)
    opening = [[-20.0, -10.0, 0.0], [20.0, -10.0, 0.0], [20.0, 10.0, 0.0], [-20.0, 10.0, 0.0]]
    with TempFolder() as folder:
        data = RunWorker(FindFreeCad(), dict(FrameData=FrameData(frame), Outlines=[opening], Letter="P", Lines=["1", "R1"],
                                             Record=True), folder, "frame")["Recorded"]
    if old and old["Version"] == frame["Version"] and (not NearlyEqual(old["Fingerprint"], data["Fingerprint"]) or
                                                       old.get("Fields", mask_frame.FieldsHash(frame)) != mask_frame.FieldsHash(frame)):
        raise Refused("The frame has changed, but its version is still %s. Raise Version in %s first." % (
            frame["Version"], os.path.basename(path)))
    with open(mask_frame.RecordPath(path), "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(data, Fields=mask_frame.FieldsHash(frame)), f, indent=1)
        f.write("\n")
    ui.Say("Recorded frame %s/%s: %d check lines." % (frame["Name"], frame["Version"], len(data["Checks"])))


def NearlyEqual(a, b):
    def Numbers(d):
        return [x for k in sorted(d) for x in (d[k] if isinstance(d[k], list) else [d[k]])]
    return all(abs(x - y) <= 0.05 for x, y in zip(Numbers(a), Numbers(b)))


# ---------------------------------------------------------------- the whole run
def Generate(ui, library, frame, pFiles=(), nFiles=(), name="", pi=None, saved=None):
    """From drawings to saved masks. Returns the mask records made. Raises Cancelled or Refused; both leave the library as it
    was. pi: the PiLibrary, after its Start. saved: a list that gets the mask records as soon as they are saved, for a caller
    that must know it also when something fails later."""
    pi = pi or pi_library.PiLibrary("", library)
    limits = mask_frame.LimitsOf(frame)
    ui.Say("Library: %s (%d designs, %d masks)" % (library.Folder, len(library.Designs()), len(library.Masks())))
    ui.Say("Mask frame: %s, version %s" % (frame["Name"], frame["Version"]))
    ui.Say(C.LimitsNote)
    if frame.get("NotForPrint"):
        ui.Say("NOT FOR THE MACHINE. %s" % frame["NotForPrint"], "warn")
    if not frame["Recorded"]:
        raise Refused("The mask frame has no recorded checks. Run: mask_generator --record-frame %s" % frame["Path"])
    pFiles = list(pFiles) or ui.AskFiles("P", "Which drawings are the P stencils (DXF)?")
    nFiles = list(nFiles) or ui.AskFiles("N", "Which drawings are the N stencils (DXF)?")
    paths = [os.path.normcase(os.path.realpath(f)) for f in pFiles + nFiles]
    if len(set(paths)) != len(paths):
        raise Refused("The same file was given twice.")
    if any(L.InGit(f) and not os.path.realpath(f).startswith(os.path.join(os.path.realpath(Here), "")) for f in pFiles + nFiles):
        ui.Say("These drawings lie inside a git checkout. Keep real designs out of the repository.", "warn")
    stencils = [ReadStencil(ui, f, pol, limits) for pol, files in (("P", pFiles), ("N", nFiles)) for f in files]
    for i, s in enumerate(stencils):
        for t in stencils[:i]:
            if s.Polarity == t.Polarity and G.Same(s.Shape(), t.Shape()):
                raise Refused("%s and %s are the same stencil." % (os.path.basename(t.Path), os.path.basename(s.Path)))
    while True:
        made = GenerateSet(ui, library, frame, copy.deepcopy(stencils), name, limits, pi, [] if saved is None else saved)
        if made is not None:
            return made
        ui.Say("The library on the Pi has changed since this set was compared. The tool compares it again.", "warn")


def GenerateSet(ui, library, frame, stencils, name, limits, pi, saved):
    """One set, from the comparison to the saved masks. Returns None, with nothing built, when the Pi's library has changed
    during the questions."""
    known = Known(library)
    ui.Busy("Comparing with the library.")
    SettleDrawings(ui, known, stencils)
    SettleDesigns(ui, library, known, stencils, frame, name, pi)
    SettleClashes(ui, stencils, pi)
    shift = SettleShift(ui, library, stencils, limits, pi)
    for s in stencils:
        s.Number = library.Number(s.Design)
    fresh = sorted({s.Design.lower() for s in stencils if not library.Revisions(s.Design)}, key=[s.Design.lower() for s in stencils].index)
    for s in stencils:
        if s.Design.lower() in fresh:
            # new designs of one set get numbers in a row, above every number that the Pi holds and this PC could not copy
            s.Number = max([s.Number] + [n + 1 for n in pi.Numbers]) + fresh.index(s.Design.lower())

    # ---- what the operator gets, before anything is built
    move = G.Motion(0, False, *shift)
    findings = []
    for s in stencils:
        r, found = C.CheckReach(G.Moved(s.Cuts(), move), limits)
        findings += [C.Finding(f.Level, "%s: %s" % (s.Name(), f.Text), f.X, f.Y) for f in found]
    bad = [f for f in findings if f.Level == "refuse"]
    if bad:
        raise Refused("The set does not fit on the mask:\n%s" % "\n".join("- " + f.Text for f in bad))
    sets = {pol: [(s.Name(), G.Moved(s.Openings, move)) for s in stencils if s.Polarity == pol] for pol in "PN"}
    zones = {pol: [(s.Name(), G.Moved(s.Contacts, move)) for s in stencils if s.Polarity == pol and s.Contacts] for pol in "PN"}
    devices, found = C.CheckPair(sets, zones, limits)
    findings += found
    ui.Say("Every drawing is shifted by (%.3f, %.3f) mm, P and N alike." % shift)
    count = len({d[0] for d in devices})
    ui.Say("%d device%s:" % (count, "" if count == 1 else "s"))
    for i, pn, nn, area, x, y in devices:
        ui.Say("  %d: %s over %s at x %.1f, y %.1f, overlap %.1f mm2" % (i + 1, pn, nn, x, y, area))
    for f in findings:
        ui.Say(f.Text, f.Level)
    prints = [s for s in stencils if s.Print]
    for s in stencils:
        ui.Say("%s: %s" % (s.Name(), s.Why))
    for s in prints:
        problem = mask_frame.TextProblem(frame["Marks"]["Design"], MarkLines(s))
        if problem:
            raise Refused("%s: the mark %s." % (s.Name(), problem))
    if not prints:
        ui.Say("Nothing to print: every mask of this set is there already.")
        return []

    with TempFolder() as folder:
        lines = ["%d device%s, shift (%.2f, %.2f) mm" % (count, "" if count == 1 else "s", *shift), "Frame %s/%s, seen from above" % (frame["Name"], frame["Version"])]
        scene = mask_picture.Scene({pol: [(s.Name(), G.Moved(s.Openings, move), G.Moved(s.Marks, move)) for s in stencils
                                          if s.Polarity == pol] for pol in "PN"}, limits, zones, findings, "P over N on the device", lines)
        picture = os.path.join(folder, "preview.svg")
        with open(picture, "w", encoding="utf-8", newline="\n") as f:
            f.write(mask_picture.Svg(scene))
        ui.Show(scene, picture)
        warned = sum(f.Level == "warn" for f in findings)
        if ui.Ask("confirm", "The picture shows P over N on the device, seen from above, the label ear at the front.%s Build %s?" % (
                " Read the %d warning%s first." % (warned, "" if warned == 1 else "s") if warned else "",
                " and ".join(s.Name() for s in prints)), [("yes", "Yes, build"), ("cancel", "Stop")]) == "cancel":
            raise Cancelled()
        if pi.Again(ui):                                                  # another PC may have sent a design during the questions
            return None
        steps = BuildMasks(ui, prints, frame, shift, folder)

        # ---- only now the IDs: a run that ends before this point has used none
        used, records = set(), []

        def CheckId(text):
            value, problem = L.ParseId(text)
            if value and (library.Mask(value) or value in used):
                return "", "ID %s is already used. Every mask gets its own." % value
            if value in pi.Ids:
                return "", "ID %s is already used on the Pi. Every mask gets its own." % value
            return value, problem

        tool = ToolVersion()
        framePath = os.path.join(folder, "frame.json")
        with open(framePath, "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(FrameData(frame), **({"File": "frame.step"} if frame["Base"] == "step" else {})), f, indent=1)
        frameFiles = dict({"FrameFile": framePath}, **({"FrameStep": frame["File"]} if frame["Base"] == "step" else {}))
        designs = []
        for s in prints:
            maskId = ui.AskText("id", "Mask %s is built and passes its checks. Get an ID for it in the lab's labeling app (class MASK) "
                                "and type it here." % s.Name(), "", CheckId)
            used.add(maskId)
            step = "%s_%s_r%d%s.step" % (maskId, s.Design, s.Revision, "_NOT_FOR_PRINT" if frame.get("NotForPrint") else "")
            records.append(dict(Record=L.NewMask(maskId, s.Design, s.Revision, s.Polarity, frame["Name"], frame["Version"], tool),
                                Files=dict(frameFiles, Step=steps[id(s)]), Names={"Step": step, "FrameStep": "frame.step"}))
            if not s.Existing:
                r = L.NewDesign(s.Design, s.Number, s.Revision, s.Polarity, s.Openings, s.Marks, shift,
                                [[t.Design, t.Revision] for t in stencils if t is not s], s.Hash, tool)
                r["Contacts"] = L.Rounded(s.Contacts)
                r["Drawing"] = dict(Scale=s.Scale, Layers=s.Layers, Deg=round(s.Motion.Deg, 6), Mirror=s.Motion.Mirror,
                                    Move=[round(s.Motion.Dx, 6), round(s.Motion.Dy, 6)])
                designs.append(dict(Record=r, Files={"Dxf": s.Path, "Preview": picture},
                                    Names={"Dxf": "drawing.dxf"}))
        library.Save(designs, records, [s.Void for s in prints if s.Void])
        saved += [item["Record"] for item in records]

    ui.Say("Saved in the library:")
    for item in records:
        ui.Say("  %s" % library.Path(item["Record"]["Step"]))
    ui.Say("Next:")
    if frame.get("NotForPrint"):
        ui.Say("These masks are on a trial frame, so they are not for the machine. With the machine's frame, the steps are:", "warn")
    k = 1
    for text in [
            "Print with the stencil on the bed, first layer 0.1 mm, no supports.",
            "Check the marks on the two left tabs: %s." % "; ".join("%s has %s, %s" % (s.Name(), s.Polarity, " ".join(
                MarkLines(s))) for s in prints),
            "Assemble: 3 steel balls and 3 magnets, glued.",
            "Print the label with each mask's ID and press it into the pocket on the label ear.",
            "Send the mask to the Pi if that is not done yet. Then put it into a slot of the machine and say so on the Masks tab."
            if pi.Address else "Add the mask to the machine's library."]:
        ui.Say("  %d. %s" % (k, text))
        k += 1
    return [item["Record"] for item in records]


def SettleClashes(ui, stencils, pi):
    """Drawings that meet a design which is on the Pi and could not be copied to this PC, so nothing above has compared them."""
    for s in stencils:
        if s.Existing:
            if s.Print and pi.Clash(s.Existing):
                ui.Say("The Pi has another record in the place of %s, so it will not take a mask of it." % s.Name(), "warn")
            continue
        for d in pi.Drawn:
            if d in pi.Others and d["Polarity"] == s.Polarity and G.Same(pi_library.ShapeOf(d), s.Shape()):
                if ui.Ask("onpi", "The %s drawing %s is on the Pi already, as %s. This PC could not copy that one, because it has another "
                          "record in its place. One design should not get two names." % (s.Polarity, os.path.basename(s.Path), Title(d)),
                          [("cancel", "Stop"), ("keep", "Go on: make it as %s" % s.Name())]) == "cancel":
                    raise Cancelled()
                break


# ---------------------------------------------------------------- the library on the Pi
def OpenPi(ui, library, given=""):
    """The Pi's library, not asked yet. given: an address for this run, instead of the one in the library folder."""
    if given:
        address, problem = pi_link.ParseAddress(given)
        if problem:
            raise Refused("--pi %s: %s" % (given, problem))
        return pi_library.PiLibrary(address, library)
    try:
        return pi_library.PiLibrary(pi_library.ReadAddress(library), library)
    except L.LibraryError as e:
        ui.Say(str(e), "warn")
        return pi_library.PiLibrary("", library)


def SetPi(ui, library):
    """Ask for the Pi's address until a library answers there, and save it."""
    typed = ""
    while True:
        typed = ui.AskText("address", "What is the address of the Pi at the machine? It is only the name or the number in the address "
                           "of the control page: without http://, and without the : and what comes after it.", typed, pi_link.ParseAddress)
        pi = pi_library.PiLibrary(typed, library)
        ui.Busy("Asking the library on the Pi.")
        try:
            pi.Test()
        except pi_link.LinkError as e:
            ui.Say("The address was not saved, because no library answered: %s.%s" % (
                e, "" if typed.endswith(":%d" % pi_link.DefaultPort) else " Try it without the : and the number behind it."), "refuse")
            continue
        pi_library.SaveAddress(library, typed)
        ui.Say("The address is saved on this PC.")
        return pi


def SendToPi(ui, library, pi, asked=True):
    """Send what the Pi lacks, after a question. Whatever happens here, the masks are saved on this PC already. Returns (the
    Pi's library, whether it has everything now)."""
    done = False
    try:
        if not pi.Address:
            pi = SetPi(ui, library)
        done = pi.Send(ui, asked)
    except Cancelled:
        ui.Say("The sending was stopped. What is not on the Pi yet stays on this PC.")
    except L.LibraryError as e:
        ui.Say("The sending stopped: %s What the tool has made is saved on this PC." % e, "refuse")
    except Exception:
        ui.Say("The sending failed. What the tool has made is saved on this PC. Please report this text:\n%s" % traceback.format_exc(), "refuse")
    return pi, done


def OpenFrame(library, given):
    """The frame file: the one asked for, else this PC's own in the library folder, else the repo's."""
    own = os.path.join(library.Folder, "frame.json")
    return mask_frame.LoadFrame(given or (own if os.path.exists(own) else mask_frame.RepoFrame))


def LibraryFolder(given=None):
    return given or os.environ.get("RMR_MASK_LIBRARY") or os.path.join(os.path.expanduser("~"), "RMR-mask-library")


def Main(argv=None):
    a = argparse.ArgumentParser(description="Turn P and N stencil drawings (DXF) into printable masks.")
    a.add_argument("--console", action="store_true", help="ask in this console instead of in a window")
    a.add_argument("--library", help="library folder (default: RMR-mask-library in your home folder, or RMR_MASK_LIBRARY)")
    a.add_argument("--frame", help="mask frame file (default: frame.json in the library folder, else the repo's)")
    a.add_argument("--p", nargs="+", default=[], metavar="DXF", help="P stencil drawings")
    a.add_argument("--n", nargs="+", default=[], metavar="DXF", help="N stencil drawings")
    a.add_argument("--name", default="", help="name of the design")
    a.add_argument("--pi", metavar="ADDRESS", default="", help="address of the Pi for this run only (default: the one saved in the library folder)")
    a.add_argument("--send", action="store_true", help="send what the library on the Pi lacks, after a question, then stop")
    a.add_argument("--record-frame", metavar="FILE", help="record the checks of a changed frame file, then stop")
    o = a.parse_args(argv)
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")                          # a console that lacks a letter shows ? instead of failing
    try:
        if o.record_frame:
            RecordFrame(Console(), o.record_frame)
            return 0
        if not o.console and not o.send:
            import mask_window
            return mask_window.Run(o)
        ui, library, saved = Console(), L.MaskLibrary(LibraryFolder(o.library)), []
        pi = OpenPi(ui, library, o.pi)
        if o.send:
            return 0 if SendToPi(ui, library, pi)[1] else 1
        pi.Start(ui)
        Generate(ui, library, OpenFrame(library, o.frame), o.p, o.n, o.name, pi, saved)
        if saved and pi.Address:
            SendToPi(ui, library, pi)
        elif saved:
            ui.Say("These masks are not in the library on the Pi. To send them: python mask_generator.py --send. It asks for the Pi's address.")
        return 0
    except Cancelled:
        print("Stopped. No new mask was saved, and no ID was used.")
        return 1
    except (Refused, L.LibraryError, mask_frame.FrameError) as e:
        print("PROBLEM: %s" % e)
        return 2
    except Exception:
        print("The tool itself failed. Please report this text. The library's history.jsonl shows what was saved.\n" + traceback.format_exc())
        return 3


if __name__ == "__main__":
    sys.exit(Main())
