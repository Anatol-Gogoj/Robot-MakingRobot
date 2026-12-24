#!/usr/bin/env python3
"""The mask library's service on the Pi (issue 564): which mask is where, and what may be done with it.

The records live in the class MaskLibrary of tools/mask_generator/mask_library.py, which the mask generator uses too. This
file adds the machine's side: slots, moves, the tag decision, the bookkeeping of a relearn, and the messages of the bridge.
It sends no G-code and knows no axis. README.md, "The mask library", describes the messages and the fields.

Everything here waits for the disk. The bridge calls it from one worker thread and never from its event loop, and a run or
a relearn must use that same thread.

    python3 pi-panel/mask_service.py --library-dir <folder> --backup <folder>      a consistent copy of the library

Standard library only, Python 3.9 or later, Windows and Linux.
"""

import argparse
import base64
import binascii
import collections
import copy
import datetime
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
import traceback

Here = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(Here, "..", "tools", "mask_generator"))
import mask_library as L  # noqa: E402
from mask_library import LibraryError  # noqa: E402

SettingsName = "settings.json"
SettingsFormat, SettingsVersion = "rmr-mask-library-settings", 1
Example = "pi-panel/mask_library_settings.example.json"
# What this service writes in a mask record. A record that a PC sends cannot set these.
MachineFields = {"Place": None, "Slot": None, "SeenBy": None, "SeenAt": None, "Turned": False, "Stamps": 0,
                 "LastCleaned": None, "ReferencePicture": None}
Carried = ("fork", "head")
LargeFields = ("Outlines", "Marks", "Contacts", "Drawing")      # of a design; left out of the state that every page gets

MaxRecord = 20000                                               # characters of a sent record without those fields


# ---------------------------------------------------------------- settings
class Settings:
    """The machine's own settings, from settings.json in the library folder."""

    def __init__(self, path):
        def Wrong(text):
            return LibraryError("The library's settings file is wrong: %s (%s)" % (text, path))
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        except FileNotFoundError:
            raise LibraryError("The library has no settings file. Copy %s to %s and enter the machine's slots." % (Example, path))
        except (OSError, ValueError) as e:
            raise LibraryError("The library's settings file cannot be read (%s): %s" % (e, path))
        if not isinstance(d, dict) or d.get("Format") != SettingsFormat or d.get("FormatVersion") != SettingsVersion:
            raise Wrong("it is not of the format %s, version %d" % (SettingsFormat, SettingsVersion))
        slots, frames = d.get("Slots"), d.get("Frames")
        if not isinstance(slots, list) or not slots or not all(
                isinstance(s, dict) and IsText(s.get("Name"), 16) and IsText(s.get("Rack"), 40) for s in slots):
            raise Wrong("Slots must be a list, each with a Name and a Rack")
        self.Slots = [{"Name": s["Name"], "Rack": s["Rack"]} for s in slots]
        self._ByName = {s["Name"].lower(): s["Name"] for s in slots}
        if len(self._ByName) != len(slots):
            raise Wrong("two slots have the same name")
        if not isinstance(frames, list) or not all(
                isinstance(f, dict) and IsText(f.get("Name"), 60) and IsText(f.get("Version"), 20) for f in frames):
            raise Wrong("Frames must be a list, each with a Name and a Version, both as text")
        self.Frames = [(f["Name"], f["Version"]) for f in frames]
        machine = d.get("Machine") if d.get("Machine") is not None else {}
        if not isinstance(machine, dict):
            raise Wrong("Machine must be a group of fields")
        # For the run plan only. None: not known, and the plan says so.
        self.Machine = {k: machine.get(k) for k in ("StackSize", "StrokeMm")}
        if self.Machine["StackSize"] is not None and not IsCount(self.Machine["StackSize"]):
            raise Wrong("Machine.StackSize must be a whole number from 1, or null when it is not known")
        if self.Machine["StrokeMm"] is not None and not (IsNumber(self.Machine["StrokeMm"]) and self.Machine["StrokeMm"] > 0):
            raise Wrong("Machine.StrokeMm must be a number above 0, or null when it is not known")
        self.TagAngle, self.TagAngleTolerance = d.get("TagAngle"), d.get("TagAngleTolerance")
        if not IsNumber(self.TagAngle):
            raise Wrong("TagAngle must be a number, in degrees")
        # A mask can sit in three ways, 120 degrees apart. 60 or more could not tell them apart.
        if not IsNumber(self.TagAngleTolerance) or not 0 < self.TagAngleTolerance < 60:
            raise Wrong("TagAngleTolerance must be above 0 and below 60 degrees")

    def Slot(self, name):
        """The slot's name as the settings write it."""
        found = self._ByName.get(name.strip().lower()) if isinstance(name, str) else None
        if found is None:
            raise LibraryError("The machine has no slot %s." % Short(name))
        return found

    def Names(self):
        return [s["Name"] for s in self.Slots]

    def AngleFits(self, angle):
        return abs((angle - self.TagAngle + 180.0) % 360.0 - 180.0) <= self.TagAngleTolerance


def IsText(value, longest):
    return isinstance(value, str) and 0 < len(value.strip()) and len(value) <= longest


def IsNumber(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def IsCount(value):
    return isinstance(value, int) and not isinstance(value, bool) and 0 < value < 10 ** 6


def Short(value):
    text = str(value)
    return text if len(text) <= 40 else text[:37] + "..."


def Title(m):
    return "%s (%s r%d)" % (m["Id"], m["Design"], m["Revision"])


# ---------------------------------------------------------------- may this mask be used?
def NotUsable(mask, settings):
    """Every reason why the machine must not use this mask, as sentences. An empty list means that it may."""
    out = []
    state, place = mask.get("State"), mask.get("Place")
    if state != "printed":
        out.append({"designed": "It is not marked as printed.", "void": "It is void: the print failed.",
                    "retired": "It is retired."}.get(state, "Its state is not known."))
    if place != "library":
        out.append({"fork": "It is on the fork.", "head": "It is on the head.", "out": "It is out of the machine."}.get(
            place, "The records do not know where it is."))
    elif mask.get("Slot") not in settings.Names():
        out.append("Its slot, %s, is not in the machine's settings." % mask.get("Slot"))
    if mask.get("Turned"):
        out.append("It lies turned in its slot. Take it out and load it with the label ear to the front.")
    if not FrameFits(mask, settings):
        out.append("Its frame, %s version %s, does not fit this machine." % (mask.get("FrameName"), mask.get("FrameVersion")))
    return out


def FrameFits(mask, settings):
    return (mask.get("FrameName"), mask.get("FrameVersion")) in settings.Frames


# ---------------------------------------------------------------- the tag decision
class Read(collections.namedtuple("Read", "Kind Text Angle Typed", defaults=("", None, False))):
    """What came back about the mask on the fork. Kind: "tag" (Text is the ID, Angle in degrees), "no tag" (a good picture,
    but no tag in it after the retries) or "no picture" (no picture, or a timeout; Text may say why). Typed: a person read the
    ID and typed it. Then there is no Angle, and the person answers for the mask lying with its ear to the front."""


Decision = collections.namedtuple("Decision", "Go Offer Why Seen")


def CheckTyped(read, last):
    """A person may type the ID only when the last good picture showed no tag, or to correct a typed one. last: what was read
    before of the same mask, or None. Otherwise typing would overrule a tag that the camera did read."""
    if read.Typed and not (last and (last.Kind == "no tag" or last.Typed)):
        raise LibraryError("The ID can be typed only after a good picture in which no tag can be read.")


def Decide(expected, read, masks, settings):
    """May the head take the mask on the fork? expected: the record of the mask that should be there. Changes nothing.
    Offer, on a hold: "type" (the operator may type the ID), "confirm" (the operator may confirm that the other mask is
    fine), "swap" (only another mask helps) or "camera" (a fault that says nothing about the mask). Seen: the record of the
    mask that was read, if there is one."""
    if read.Kind == "no picture" or (read.Kind == "tag" and not read.Typed and not IsNumber(read.Angle)):
        return Decision(False, "camera", "The camera gave no usable picture. This says nothing about the mask.", None)
    if read.Kind == "no tag":
        return Decision(False, "type", "The picture is good, but no tag can be read in it.", None)
    if read.Kind != "tag":
        raise LibraryError("There is no tag result called %s." % Short(read.Kind))
    maskId, _ = L.ParseId(read.Text)
    seen = next((m for m in masks if m["Id"] == maskId), None) if maskId else None
    if not read.Typed and not settings.AngleFits(read.Angle):
        return Decision(False, "swap", "The mask lies turned: its tag is at %.0f degrees and must be at %.0f." % (
            read.Angle, settings.TagAngle), seen)
    if not maskId:
        return Decision(False, "swap", "The tag does not carry a mask's ID: %s." % Short(read.Text), None)
    if seen is None:
        return Decision(False, "swap", "ID %s is not in the records, or is not a mask." % maskId, None)
    # The head must not take a mask that is broken or does not fit, also when it is the right one: a person may have marked it
    # after the fork took it.
    unfit = NotUsable(dict(seen, Place="library", Slot=settings.Names()[0], Turned=False), settings)
    if maskId == expected["Id"]:
        return Decision(False, "swap", "This is %s, the right mask. %s" % (Title(seen), " ".join(unfit)), seen) if unfit else (
            Decision(True, None, "", seen))
    if (seen["Design"].lower(), seen["Revision"]) != (expected["Design"].lower(), expected["Revision"]):
        return Decision(False, "swap", "This is %s. The run needs %s r%d." % (Title(seen), expected["Design"], expected["Revision"]), seen)
    if seen.get("Place") in Carried:
        unfit.append("By the records it is on the %s, so two masks carry its ID." % seen["Place"])
    if unfit:
        return Decision(False, "swap", "This is %s, another mask of the same design. %s" % (Title(seen), " ".join(unfit)), seen)
    return Decision(False, "confirm", "This is %s, another mask of the same design." % Title(seen), seen)


# ---------------------------------------------------------------- the rules on the records (data is the library's own dict)
def FindMask(data, maskId):
    return next((m for m in data["Masks"] if m["Id"] == maskId), None)


def InSlot(data, slot):
    """The mask that lies in the slot, or None."""
    return next((m for m in data["Masks"] if m.get("Place") == "library" and m.get("Slot") == slot), None)


def NoteOf(data, slot):
    return next((n for n in data["Slots"] if n.get("Slot") == slot), None)


def SetNote(data, slot, seen, why, by):
    """What no mask record can hold: the slot is "empty", or holds an "unknown" mask. seen None: nothing is known."""
    data["Slots"][:] = [n for n in data["Slots"] if n.get("Slot") != slot]
    if seen:
        data["Slots"].append({"Slot": slot, "Seen": seen, "Why": why, "SeenBy": by, "SeenAt": L.Now()})


def PutIn(data, mask, slot, by, turned=False):
    """The mask was seen in the slot."""
    other = InSlot(data, slot)
    if other is not None and other is not mask:
        raise LibraryError("Slot %s still holds %s." % (slot, Title(other)))
    SetNote(data, slot, None, None, None)
    mask.update(Place="library", Slot=slot, SeenBy=by, SeenAt=L.Now(), Turned=turned)


def TakeOut(mask, place=None):
    """place None: nobody knows where the mask is. "out": a person took it out."""
    mask.update(Place=place, Slot=None, Turned=False)


def InHand(data):
    """What the fork and the head hold: [{"Id" (None: a mask that nobody has identified), "Place", "Slot": where it came
    from}]."""
    out = [{"Id": m["Id"], "Place": m["Place"], "Slot": m.get("Slot")} for m in data["Masks"] if m.get("Place") in Carried]
    now = (data.get("Relearn") or {}).get("Now")
    if now and not any(c["Slot"] == now for c in out):
        out.append({"Id": None, "Place": "fork", "Slot": now})
    return out


def Moving(what, item):
    """The question before a person's word replaces what the machine is doing now."""
    return "The machine is moving %s now. After this, the records show the %s without a mask." % (what, item["Place"])


Unidentified = ("When the machine stopped, the fork held a mask from slot %s that nobody has identified. After this, the records "
                "show the fork as empty. Confirm only if it is.")


def EndCarry(data, slot):
    """A person said where the mask from this slot is, so the relearn no longer has it on the fork."""
    scan = data.get("Relearn")
    if scan and scan.get("Now") == slot:
        scan["Now"] = None


def ForgetScan(data, maskId):
    """A person said where this mask is. That is newer than what a relearn saw of it."""
    scan = data.get("Relearn")
    if scan:
        scan["Left"].pop(maskId, None)
        scan["Twice"].pop(maskId, None)


def Settle(data, slot, read, settings):
    """The mask from the slot is back in it, and read is what was seen of it (None: nothing). Corrects the records and returns
    what was found: {"Slot", "Id", "Found": [...], ...}."""
    scan = data.get("Relearn") if (data.get("Relearn") or {}).get("Now") == slot else None
    recorded = next((m for m in data["Masks"] if m.get("Place") == "fork" and m.get("Slot") == slot), None)
    result = {"Slot": slot, "Id": None, "Found": [], "Recorded": recorded["Id"] if recorded else None}

    def NotRecorded():
        """The recorded mask is not the one in this slot."""
        if recorded is not None:
            TakeOut(recorded)
            if scan:
                scan["Left"][recorded["Id"]] = slot

    if read is None or read.Kind == "no picture" or (read.Kind == "tag" and not read.Typed and not IsNumber(read.Angle)):
        if recorded is not None:
            recorded["Place"] = "library"                   # how and when it was last seen stays as it was
        elif (NoteOf(data, slot) or {}).get("Seen") != "unknown":
            SetNote(data, slot, "unknown", "The fork took a mask from here, but the camera gave no picture of it.", "machine")
        return result
    if read.Kind == "no tag":
        NotRecorded()
        result["Found"].append("unreadable")
        SetNote(data, slot, "unknown", "Its tag cannot be read%s." % (
            "; the records had %s here" % Title(recorded) if recorded else ""), "camera")
        return result
    maskId, _ = L.ParseId(read.Text)
    mask = FindMask(data, maskId) if maskId else None
    result["Tag"] = Short(read.Text)
    by = "hand" if read.Typed else "camera"
    if mask is None:
        NotRecorded()
        result["Found"].append("unknown ID")
        SetNote(data, slot, "unknown", "Its tag says %s, which is no mask in the records." % Short(read.Text), by)
        return result
    result["Id"] = maskId
    before = mask.get("Slot") if mask is not recorded and mask.get("Place") == "library" else None
    readHere = scan and any(d["Slot"] == before and d["Id"] == maskId for d in scan["Done"])
    if (mask is not recorded and mask.get("Place") in Carried) or readHere or (scan and maskId in scan["Twice"]):
        # Two masks carry one ID. Nobody can say which is the right one, so the machine takes neither from a slot. One that the
        # head already holds stays in use: its own tag was read before.
        NotRecorded()
        result["Found"].append("seen twice")
        where = [before] if before else []
        if before:
            TakeOut(mask)
            SetNote(data, before, "unknown", "Its ID, %s, was also read in slot %s." % (maskId, slot), by)
        if scan:
            where = scan["Twice"].setdefault(maskId, where)
            scan["Left"].pop(maskId, None)
        where.append(slot)
        SetNote(data, slot, "unknown", "Its ID, %s, was also read %s." % (
            maskId, "in slot %s" % where[0] if where[0] != slot else "on the mask that the %s holds" % mask["Place"]), by)
        return result
    if mask is not recorded:
        NotRecorded()
        if before:
            SetNote(data, before, "unknown", "%s was recorded here, but it was found in slot %s." % (Title(mask), slot), by)
        came = before or (scan["Left"].pop(maskId, None) if scan else None)
        if came != slot:
            result["Found"].append("moved" if came else "not in the records as loaded")
            result["From"] = came
    turned = bool(mask.get("Turned")) if read.Typed else not settings.AngleFits(read.Angle)
    PutIn(data, mask, slot, by, turned)
    if turned:
        result["Found"].append("turned")
    return result


# ---------------------------------------------------------------- what a sender may send
def CheckRecord(record, kind):
    """A copy of a record from a PC, with what the Pi must not take over from there set back."""
    def Need(good, field):
        if not good:
            raise LibraryError("The %s record that was sent has no valid %s." % (kind, field))
    Need(isinstance(record, dict), "form")
    r = copy.deepcopy(record)
    try:
        json.dumps(r, allow_nan=False)
    except (ValueError, RecursionError):
        Need(False, "numbers")
    small = {k: v for k, v in r.items() if k not in LargeFields} if kind == "design" else r
    if len(json.dumps(small)) > MaxRecord:                   # it goes to every page after every change
        raise LibraryError("The %s record that was sent is too large." % kind)
    Need(isinstance(r.get("EntryId"), str) and re.fullmatch(r"[0-9A-Za-z-]{8,64}", r["EntryId"]), "EntryId")
    CheckName(r.get("Design"), r.get("Polarity"))
    Need(IsCount(r.get("Revision")), "Revision")
    for field, longest in (("ToolVersion", 80), ("Created", 40)):
        Need(IsText(r.get(field), longest), field)
    if kind == "design":
        def Outlines(value):
            return isinstance(value, list) and all(isinstance(o, list) and o and all(
                isinstance(p, list) and len(p) == 3 and all(IsNumber(v) for v in p) for p in o) for o in value)
        Need(IsCount(r.get("Number")), "Number")
        Need(r.get("Outlines") is None or (r["Outlines"] and Outlines(r["Outlines"])), "Outlines")
        for field in ("Marks", "Contacts"):
            Need(Outlines(r.get(field)), field)
        shift = r.get("Shift")
        Need(shift is None or (isinstance(shift, list) and len(shift) == 2 and all(IsNumber(v) for v in shift)), "Shift")
        Need(isinstance(r.get("MadeWith"), list) and all(isinstance(p, list) and len(p) == 2 and isinstance(p[0], str)
                                                         and IsCount(p[1]) for p in r["MadeWith"]), "MadeWith")
        Need(r.get("Drawing") is None or isinstance(r["Drawing"], dict), "Drawing")
        Need(r.get("DxfSha256") is None or isinstance(r["DxfSha256"], str), "DxfSha256")
        r["Dxf"] = r["Preview"] = None                      # set again for the files that really came
    else:
        good, problem = L.ParseId(r.get("Id", ""))
        if problem:
            raise LibraryError(problem)
        r["Id"] = good
        for field, longest in (("FrameName", 60), ("FrameVersion", 20)):
            Need(IsText(r.get(field), longest), field)
        Need(r.get("State") in L.States, "State")
        Need(isinstance(r.get("Note"), str) and len(r["Note"]) <= 500, "Note")
        for field in ("CarrierId", "InsertId"):
            Need(r.get(field) is None or IsText(r[field], 60), field)
        r.update(MachineFields, FrameFile=None)
    r["SentToPi"] = L.Now()
    return r


def CheckName(design, polarity):
    if not isinstance(design, str) or not L.NameRule.fullmatch(design):
        raise LibraryError("A design's name has 1 to 24 letters, digits, hyphens or underscores: %s." % Short(design))
    if polarity not in ("P", "N"):
        raise LibraryError("The polarity must be P or N.")
    if not re.search(r"-%s[0-9]*$" % polarity, design, re.I):
        raise LibraryError("The name %s does not end in its polarity, -%s." % (design, polarity))


def Files(message, names):
    """The files of a message, decoded: {field: bytes}. names: the fields that may come."""
    given = message.get("files") or {}
    if not isinstance(given, dict) or set(given) - set(names):
        raise LibraryError("The files that may come with this are: %s." % ", ".join(names))
    try:
        return {k: base64.b64decode(v, validate=True) for k, v in given.items()}
    except (TypeError, ValueError, binascii.Error):
        raise LibraryError("A file did not arrive in one piece. Send it again.")


class Confirm(Exception):
    """The request changes something that a person must agree to first."""


class Several(Exception):
    """The name fits more than one mask. args[0]: their records."""


def Answer(kind, message, handle):
    """The answer to one message: what handle(message) returns, or why it did not. Never raises. kind: the message's "_rmr"."""
    answer = {"_rmr": kind}
    for k in ("op", "req"):                                  # given back as they came, so that the sender knows its answer
        answer[k] = message.get(k) if isinstance(message.get(k), (str, int)) and len(str(message[k])) <= 64 else None
    try:
        answer.update(handle(message))
    except Confirm as e:
        answer["confirm"] = str(e)
    except Several as e:
        answer["choose"] = [{k: m.get(k) for k in ("Id", "Design", "Revision", "State", "Place", "Slot")} for m in e.args[0]]
    except LibraryError as e:
        answer["error"] = str(e)
    except Exception as e:
        traceback.print_exc()
        answer["error"] = "The %s could not do this (%s: %s). Look at the newest state before you go on." % (kind, type(e).__name__, e)
    return answer


def ChangeId(message):
    """The sender's own name for this change, or None."""
    changeId = message.get("change_id")
    if changeId is not None and (not isinstance(changeId, str) or not re.fullmatch(r"[0-9A-Za-z-]{8,64}", changeId)):
        raise LibraryError("The change_id is not valid.")
    return changeId


# ---------------------------------------------------------------- what the machine lacks
Parts = {"tower": "The storage tower is not connected.", "camera": "The head camera is not connected.",
         "program": "The program that takes masks to the head does not exist yet."}
Needs = {"Read": ("tower", "camera"), "Run": ("tower", "camera", "program")}     # Read: the slots. Run: a run with the plan


# ---------------------------------------------------------------- the service
class MaskService:
    def __init__(self, folder, serveDir=None, onChange=None):
        """serveDir: the folder that the bridge gives out over HTTP. onChange(state): called after every change."""
        CheckFolder(folder, serveDir)
        self.Settings = Settings(os.path.join(folder, SettingsName))
        self.Library = L.MaskLibrary(folder)
        self.OnChange, self.Ready = onChange, set()          # Ready: the Parts that work
        data = self.Library.Data
        for field in ("Designs", "Masks", "Slots"):
            if not isinstance(data.get(field), list):
                raise LibraryError("The library file is damaged: it has no list of %s. Nothing was changed. Restore it from its "
                                   "backup." % field)
        self.Told = data["Change"]
        self.Asked, self.AskedAt = set(), None               # requests that were answered with "confirm", at that change number
        self.Checked, self.Reading = None, None              # the mask the head may take; what was read of the one on the fork
        self.Lost = set()                                    # slots whose mask was on the fork or head when something went wrong
        if (data.get("Relearn") or {}).get("State") in ("running", "stopping"):
            def Stopped(d):
                d["Relearn"].update(State="stopped", Why="The service was started again.")
                return [Event("relearn stopped", None, Why=d["Relearn"]["Why"])]
            self._Do(Stopped)
        self.Lost = {c["Slot"] for c in InHand(self.Library.Data)}

    # ---- writing
    def _Do(self, change, by="machine", expect=None):
        self.Library.Change(change, None, by, expect)
        self._Tell()

    def SetReady(self, part, ready=True):
        """The only way to clear what the machine lacks (State()["Lacks"]), for the code that will move the masks. It says so
        after every start and takes it back when the part is gone. No message from a page can do this. Every page hears of it,
        although the library's change number stays."""
        if part not in Parts:
            raise LibraryError("The machine has no part called %s." % Short(part))
        if ready != (part in self.Ready):
            (self.Ready.add if ready else self.Ready.discard)(part)
            self._Tell(True)

    def _Tell(self, anyway=False):
        if anyway or self.Library.Data["Change"] != self.Told:
            self.Told = self.Library.Data["Change"]
            if self.OnChange:
                try:
                    self.OnChange(self.State())
                except Exception:                            # the change is on disk; a page that did not hear of it can ask
                    traceback.print_exc()

    def Refresh(self):
        """Read the file again: the generator may write to the same folder."""
        self.Library.Change(lambda data: [], None)
        self._Tell()
        return self.Library.Data

    # ---- what the pages see
    def State(self, full=False):
        """The whole library as the pages get it. full: with the drawings, for the comparison in the mask generator."""
        data, hand = self.Library.Data, InHand(self.Library.Data)
        slots = []
        for s in self.Settings.Slots:
            mask, note = InSlot(data, s["Name"]), NoteOf(data, s["Name"])
            row = {"Slot": s["Name"], "Rack": s["Rack"], "Id": None, "Holds": "never looked at", "Why": None, "SeenBy": None,
                   "SeenAt": None}
            away = next((c for c in hand if c["Slot"] == s["Name"]), None)
            if mask:
                row.update(Holds="mask", Id=mask["Id"], SeenBy=mask.get("SeenBy"), SeenAt=mask.get("SeenAt"))
            elif away:
                row.update(Holds="away", Id=away["Id"], Why="Its mask is on the %s." % away["Place"])
            elif note:
                row.update(Holds=note.get("Seen"), Why=note.get("Why"), SeenBy=note.get("SeenBy"), SeenAt=note.get("SeenAt"))
            slots.append(row)
        scan = copy.deepcopy(data.get("Relearn"))
        if scan:
            scan["Report"] = Report(scan)
        return {"Change": data["Change"],
                "Designs": [d if full else {k: v for k, v in d.items() if k not in LargeFields} for d in data["Designs"]],
                "Masks": [dict(MachineFields, **dict(m, NotUsable=NotUsable(m, self.Settings))) for m in data["Masks"]],
                "Slots": slots, "InHand": [dict(c, Lost=c["Slot"] in self.Lost) for c in hand], "Blocked": self.Blocked(),
                "Relearn": scan, "Frames": [list(f) for f in self.Settings.Frames], "Machine": dict(self.Settings.Machine),
                "Lacks": {job: [Parts[p] for p in needs if p not in self.Ready] for job, needs in Needs.items()}}

    def Blocked(self):
        """Why no move may be recorded, or "". Only a person can lift this, with add, remove or put_back."""
        lost = [c for c in InHand(self.Library.Data) if c["Slot"] in self.Lost]
        return " ".join("Say first where %s is: it was on the %s, from slot %s, when the machine stopped." % (
            "mask %s" % c["Id"] if c["Id"] else "the mask", c["Place"], c["Slot"]) for c in lost)

    def _Relearning(self, data):
        return (data.get("Relearn") or {}).get("State") in ("running", "stopping")

    # ---- messages
    def Handle(self, message):
        """The answer to one library message from a page or the generator. Never raises."""
        return Answer("library", message, self._Handle)

    def _Handle(self, message):
        op = message.get("op")
        edit = self.Edits.get(op) if isinstance(op, str) else None
        data = self.Refresh()
        if op == "get":
            return {"ok": True, "change": data["Change"], "state": self.State(message.get("full") is True)}
        if edit is None:
            raise LibraryError("The library does not know the request %s." % Short(op))
        changeId = ChangeId(message)
        if changeId and changeId in data.get("Received", []):    # sent again because the answer got lost
            return {"ok": True, "change": data["Change"], "already": True}
        given = message.get("record")
        entry = given.get("EntryId") if op in ("add_design", "add_mask") and isinstance(given, dict) else None
        there = next((r for r in data["Designs"] + data["Masks"] if r["EntryId"] == entry), None) if entry else None
        if there:
            sent = dict(given, Id=L.ParseId(given["Id"])[0]) if "Id" in given else given
            if any(there.get(k) != sent.get(k) for k in ("Id", "Design", "Revision", "Number")):
                raise LibraryError("The EntryId of this record belongs to another record in the library. Nothing was saved.")
            return {"ok": True, "change": data["Change"], "already": True}
        change = message.get("change")
        if isinstance(change, bool) or change != data["Change"]:
            return {"error": "The library has changed since you last saw it. Look at it again, then repeat what you wanted.",
                    "stale": True, "change": data["Change"], "state": self.State()}
        # A confirmation counts only for a request that was asked about, in this same state of the library.
        if self.AskedAt != data["Change"]:
            self.Asked, self.AskedAt = set(), data["Change"]
        key = hashlib.sha256(json.dumps({k: v for k, v in message.items() if k not in ("req", "confirm")},
                                        sort_keys=True).encode()).hexdigest()
        confirmed = message.get("confirm") is True and key in self.Asked
        try:
            more = edit(self, data, message, confirmed, changeId) or {}
        except Confirm:
            self.Asked.add(key)
            raise
        hand = InHand(self.Library.Data)
        self.Lost &= {c["Slot"] for c in hand}
        if not any(c["Id"] == self.Checked for c in hand):   # a person took it off the fork: it needs a new look
            self.Checked = None
        if not any(c["Place"] == "fork" for c in hand):
            self.Reading = None
        if "error" in more:
            return more
        return dict({"ok": True, "change": self.Library.Data["Change"]}, **more)

    def _Edit(self, data, changeId, change):
        """One change by a person, worked out from the library as it is in data."""
        def Do(d):
            events = change(d)
            if events and changeId:
                d.setdefault("Received", []).append(changeId)
            return events
        self._Do(Do, "person", data["Change"])

    # ---- which mask is meant
    def _Which(self, data, message, fits, what):
        """The one mask that the message names by id, slot or design. fits(mask): whether what is asked can apply to it, for a
        name. Raises Several when the name fits more than one."""
        named = [k for k in ("id", "slot", "design") if message.get(k) is not None]
        slot = self.Settings.Slot(message["slot"]) if "slot" in named else None

        def Agree(mask):
            """void and retired are final, so names that do not agree must not pick a mask."""
            if slot and mask.get("Slot") != slot:
                raise LibraryError("%s is not in slot %s by the records. Nothing was changed." % (Title(mask), slot))
            if "design" in named and mask["Design"].lower() != str(message["design"]).strip().lower() or (
                    message.get("revision") not in (None, mask["Revision"])):
                raise LibraryError("%s is not a mask of the design that was named. Nothing was changed." % Title(mask))
            return mask
        if "id" in named:
            maskId, problem = L.ParseId(message["id"])
            if problem:
                raise LibraryError(problem)
            mask = FindMask(data, maskId)
            if mask is None:
                raise LibraryError("The library has no mask %s." % maskId)
            return Agree(mask)
        if "design" in named:
            name, revision = str(message["design"]).strip().lower(), message.get("revision")
            all_ = [m for m in data["Masks"] if m["Design"].lower() == name and revision in (None, m["Revision"])]
            if not all_:
                raise LibraryError("The library has no mask of the design %s%s." % (
                    Short(message["design"]), "" if revision is None else " r%s" % Short(revision)))
            found = [m for m in all_ if fits(m)]
            if not found:
                raise LibraryError("No mask of the design %s can be %s." % (all_[0]["Design"], what))
            found = [m for m in found if slot in (None, m.get("Slot"))] or found[:1]
            if len(found) > 1:
                raise Several(found)
            return Agree(found[0])
        if slot:
            mask = InSlot(data, slot) or next((m for m in data["Masks"] if m.get("Place") in Carried and m.get("Slot") == slot), None)
            if mask is None:
                raise LibraryError("The records have no mask in slot %s." % slot)
            return mask
        raise LibraryError("Say which mask: by its ID, its slot or its design.")

    # ---- hand edits: where a mask is
    def _PlacesFree(self, data):
        if self._Relearning(data):
            raise LibraryError("A relearn is running. Stop it before you change what lies where.")

    def _Load(self, data, mask, slot, confirmed):
        """A person put the mask into the slot. Raises Confirm with the reasons, or changes data."""
        self._PlacesFree(data)
        ask, hand = [], InHand(data)
        mine = next((c for c in hand if c["Id"] == mask["Id"]), None)
        away = next((c for c in hand if c["Slot"] == slot and c is not mine), None)
        if away and away["Id"]:
            raise LibraryError("The mask of slot %s, %s, is on the %s. Say first where that one is." % (slot, away["Id"], away["Place"]))
        if away:
            ask.append(Unidentified % slot if slot in self.Lost else Moving("the mask of slot %s" % slot, away))
        there, note = InSlot(data, slot), NoteOf(data, slot)
        if there is mask and not mask.get("Turned"):
            return []
        if there and there is not mask:
            ask.append("Slot %s holds %s by the records. That one would be recorded as out of the machine." % (slot, Title(there)))
        if note and note.get("Seen") == "unknown" and not away:
            ask.append("An unidentified mask lies in slot %s. %s" % (slot, note.get("Why") or ""))
        came = mask.get("Slot") if mask.get("Place") in ("library",) + Carried else None
        if mask.get("Place") == "library" and came != slot:
            ask.append("%s is recorded in slot %s. That slot would be recorded as empty." % (Title(mask), came))
        if mine and came not in self.Lost:
            ask.append(Moving(Title(mask), mine))
        if mask["State"] in L.Gone:
            ask.append("%s is %s, so the machine will not use it." % (Title(mask), mask["State"]))
        if ask and not confirmed:
            raise Confirm(" ".join(a.strip() for a in ask))
        detail = {"Slot": slot}
        if there and there is not mask:
            TakeOut(there, "out")
            ForgetScan(data, there["Id"])
            detail["Out"] = there["Id"]
        if came and came != slot:
            detail["From"] = came
            SetNote(data, came, "empty", "Its mask was put into slot %s." % slot, "hand")
        for s in {came, slot}:
            EndCarry(data, s)
        ForgetScan(data, mask["Id"])
        PutIn(data, mask, slot, "hand")
        return [Event("mask put in", mask["Id"], **detail)]

    def _Add(self, data, message, confirmed, changeId):
        slot = self.Settings.Slot(message.get("slot"))
        chosen = self._Which(data, {k: v for k, v in message.items() if k != "slot"}, lambda m: m["State"] not in L.Gone, "loaded")
        self._Edit(data, changeId, lambda d: self._Load(d, FindMask(d, chosen["Id"]), slot, confirmed))
        return {"id": chosen["Id"], "not_usable": NotUsable(FindMask(self.Library.Data, chosen["Id"]), self.Settings)}

    def _Remove(self, data, message, confirmed, changeId):
        self._PlacesFree(data)
        slot = self.Settings.Slot(message["slot"]) if message.get("slot") is not None else None
        if slot and message.get("id") is None and message.get("design") is None and InSlot(data, slot) is None:
            away = next((c for c in InHand(data) if c["Slot"] == slot), None)
            if away is None or away["Id"] is None:
                return self._Empty(data, slot, away, confirmed, changeId)
        chosen = self._Which(data, message, lambda m: m.get("Place") in ("library",) + Carried,
                             "taken out: none is there by the records")
        if chosen.get("Place") not in ("library",) + Carried:
            raise LibraryError("%s is not in the machine by the records." % Title(chosen))
        came = chosen["Slot"]
        if chosen["Place"] in Carried and came not in self.Lost and not confirmed:
            raise Confirm(Moving(Title(chosen), chosen))

        def Out(d):
            mask = FindMask(d, chosen["Id"])
            TakeOut(mask, "out")
            EndCarry(d, came)
            ForgetScan(d, mask["Id"])
            SetNote(d, came, "empty", "Its mask was taken out.", "hand")
            return [Event("mask taken out", mask["Id"], Slot=came)]
        self._Edit(data, changeId, Out)
        return {"id": chosen["Id"]}

    def _Empty(self, data, slot, away, confirmed, changeId):
        """A person says that a slot without a known mask is empty now."""
        note = NoteOf(data, slot)
        if away and not confirmed:
            raise Confirm(Unidentified % slot if slot in self.Lost else Moving("the mask of slot %s" % slot, away))
        if not away and note and note.get("Seen") == "empty":
            raise LibraryError("Slot %s is already recorded as empty." % slot)

        def Out(d):
            EndCarry(d, slot)
            SetNote(d, slot, "empty", "Entered by hand.", "hand")
            return [Event("slot emptied", None, Slot=slot)]
        self._Edit(data, changeId, Out)
        return {"slot": slot}

    def _PutBack(self, data, message, confirmed, changeId):
        """The mask that was on the fork or the head is back in the slot it came from."""
        self._PlacesFree(data)
        hand = InHand(data)
        if message.get("id") is not None:
            hand = [c for c in hand if c["Id"] == L.ParseId(message["id"])[0]]
        elif message.get("slot") is not None:
            hand = [c for c in hand if c["Slot"] == self.Settings.Slot(message["slot"])]
        if len(hand) != 1:
            raise LibraryError("Say which mask is back in its slot." if hand else "That mask is not on the fork or the head by the records.")
        item = hand[0]
        if item["Slot"] not in self.Lost and not confirmed:
            raise Confirm(Moving("this mask", item))

        def Back(d):
            EndCarry(d, item["Slot"])
            if item["Id"]:
                mask = FindMask(d, item["Id"])
                ForgetScan(d, mask["Id"])
                PutIn(d, mask, item["Slot"], "hand", bool(mask.get("Turned")))
            else:
                SetNote(d, item["Slot"], "unknown", "It was put back by hand and not identified.", "hand")
            return [Event("mask put back", item["Id"], Slot=item["Slot"])]
        self._Edit(data, changeId, Back)
        return {"id": item["Id"], "slot": item["Slot"]}

    # ---- hand edits: what state a mask is in
    def _SetState(self, state):
        def Set(data, message, confirmed, changeId):
            chosen = self._Which(data, message, lambda m: m["State"] == "designed" if state == "printed" else m["State"] not in L.Gone,
                                 "marked as %s" % state)
            note = message.get("note") or ""
            if not isinstance(note, str) or len(note) > 500:
                raise LibraryError("A note has at most 500 characters.")
            if chosen["State"] == state and not note:
                return {"id": chosen["Id"], "already": True}
            self._Edit(data, changeId, lambda d: [Event("mask " + state, chosen["Id"], Note=note)]
                       if self.Library._SetState(d, chosen["Id"], state, note) else [])
            return {"id": chosen["Id"]}
        return Set

    def _Printed(self, *a):
        return self._SetState("printed")(*a)

    def _Void(self, *a):
        return self._SetState("void")(*a)

    def _Retired(self, *a):
        return self._SetState("retired")(*a)

    def _Cleaned(self, data, message, confirmed, changeId):
        chosen = self._Which(data, message, lambda m: m["State"] not in L.Gone, "cleaned")

        def Clean(d):
            FindMask(d, chosen["Id"])["LastCleaned"] = L.Now()
            return [Event("mask cleaned", chosen["Id"])]
        self._Edit(data, changeId, Clean)
        return {"id": chosen["Id"]}

    # ---- new records
    def _Save(self, data, designs, masks, changeId, more=None):
        def More(d):
            events = more(d) if more else []
            if changeId:
                d.setdefault("Received", []).append(changeId)
            return events
        self.Library.Save(designs, masks, by="person", expect=data["Change"], more=More)
        self._Tell()

    def _NewMask(self, data, message, confirmed, changeId):
        """A record made by hand, for a mask that the generator did not make. It exists, so it counts as printed."""
        maskId, problem = L.ParseId(message.get("id", ""))
        if problem:
            raise LibraryError(problem)
        if FindMask(data, maskId):
            raise LibraryError("ID %s is already used in the library. Every mask gets its own." % maskId)
        name, revision, polarity = message.get("design"), message.get("revision"), message.get("polarity")
        CheckName(name, polarity)
        if not IsCount(revision):
            raise LibraryError("The revision must be a whole number from 1.")
        frame, version, note = message.get("frame_name"), message.get("frame_version"), message.get("note") or ""
        if not IsText(frame, 60) or not IsText(version, 20):
            raise LibraryError("A mask needs the name and the version of its frame, both as text.")
        if not isinstance(note, str) or len(note) > 500:
            raise LibraryError("A note has at most 500 characters.")
        slot = self.Settings.Slot(message["slot"]) if message.get("slot") is not None else None
        known, designs = self.Library.Revisions(name), []
        if known:
            name = known[0]["Design"]                        # as the library writes it
            if known[0]["Polarity"] != polarity:
                raise LibraryError("%s is a stencil of polarity %s." % (name, known[0]["Polarity"]))
        if not any(d["Revision"] == revision for d in known):
            if revision != len(known) + 1:
                raise LibraryError("The library has %s up to revision %d, so the next one is %d." % (name, len(known), len(known) + 1))
            designs.append({"Record": L.NewDesign(name, self.Library.Number(name), revision, polarity, None, None, None, [], None,
                                                  "by hand"), "Files": {}})
        record = L.NewMask(maskId, name, revision, polarity, frame.strip(), version.strip(), "by hand", note)
        record.update(MachineFields, State="printed")
        self._Save(data, designs, [{"Record": record, "Files": {}}], changeId,
                   lambda d: self._Load(d, FindMask(d, maskId), slot, confirmed) if slot else [])
        return {"id": maskId, "not_usable": NotUsable(self.Library.Mask(maskId), self.Settings)}

    def _AddDesign(self, data, message, confirmed, changeId):
        """A design from the mask generator."""
        r = CheckRecord(message.get("record"), "design")
        known = self.Library.Revisions(r["Design"])
        same = next((d for d in known if d["Revision"] == r["Revision"]), None)
        if same:
            return Conflict("The library already has another %s r%d." % (same["Design"], same["Revision"]), r, same,
                            ("EntryId", "Design", "Revision", "Number", "Polarity", "DxfSha256", "Created"))
        if known and known[0]["Design"] != r["Design"]:
            raise LibraryError("The library writes this name %s. Use the same letters." % known[0]["Design"])
        taken = next((d for d in data["Designs"] if d["Number"] == r["Number"] and d["Design"] != r["Design"]), None) or next(
            (d for d in known if d["Number"] != r["Number"]), None)
        if taken:
            return dict(Conflict("%s has the number %d in the library. The number of %s must be %d." % (
                taken["Design"], taken["Number"], r["Design"], self.Library.Number(r["Design"])), r, taken,
                ("EntryId", "Design", "Revision", "Number", "Created")), number=self.Library.Number(r["Design"]))
        if r["Outlines"] and not confirmed:
            # The PC compares drawings with a tolerance, against the state that its change number names. This finds plain copies.
            copies = [d for d in self.Library.Designs(r["Polarity"]) if d["Outlines"] and SameOutlines(d, r)]
            if copies:
                raise Confirm("The library already has exactly this drawing, as %s r%d." % (copies[0]["Design"], copies[0]["Revision"]))
        files = Files(message, ("Dxf", "Preview"))
        if "Dxf" in files and r.get("DxfSha256") != hashlib.sha256(files["Dxf"]).hexdigest():
            raise LibraryError("The drawing's file is not the one that its record names. Send it again.")
        self._SaveWithFiles(data, r, files, {"Dxf": "drawing.dxf", "Preview": "preview.svg"}, "design", changeId)
        return {"sent": r["SentToPi"]}

    def _AddMask(self, data, message, confirmed, changeId):
        """A mask from the mask generator. design_entry is its design's EntryId, so that it cannot land on another PC's design
        of the same name."""
        r = CheckRecord(message.get("record"), "mask")
        same = FindMask(data, r["Id"])
        if same:
            return Conflict("ID %s is already used for another mask." % r["Id"], r, same,
                            ("EntryId", "Id", "Design", "Revision", "State", "Created"))
        design = self.Library.Design(r["Design"], r["Revision"])
        if design is None or design["Design"] != r["Design"]:
            raise LibraryError("The library has no %s r%d. Send the design first." % (r["Design"], r["Revision"]))
        if message.get("design_entry") != design["EntryId"] or design["Polarity"] != r["Polarity"]:
            raise LibraryError("The library's %s r%d is not the design this mask was made from." % (r["Design"], r["Revision"]))
        files = Files(message, ("FrameFile",))
        self._SaveWithFiles(data, r, files, {"FrameFile": "frame.json"}, "mask", changeId)
        return {"id": r["Id"], "sent": r["SentToPi"]}

    def _SaveWithFiles(self, data, record, files, names, kind, changeId):
        with tempfile.TemporaryDirectory(prefix="rmr_library_") as folder:
            item = {"Record": record, "Files": {}, "Names": names}
            for field, content in files.items():
                item["Files"][field] = os.path.join(folder, names[field])
                with open(item["Files"][field], "wb") as f:
                    f.write(content)
            self._Save(data, [item] if kind == "design" else [], [item] if kind == "mask" else [], changeId)

    Edits = {"add": _Add, "remove": _Remove, "put_back": _PutBack, "printed": _Printed, "void": _Void, "retired": _Retired,
             "cleaned": _Cleaned, "new_mask": _NewMask, "add_design": _AddDesign, "add_mask": _AddMask}

    # ---- moves in a run. A pick is on disk before it happens, a return only after the mask is seen in its slot. So a crash
    # leaves a mask "on the fork" that is in its slot, and never the other way round.
    def _Held(self, data, maskId, place):
        if self.Blocked():
            raise LibraryError(self.Blocked())
        mask = FindMask(data, maskId)
        if mask is None or mask.get("Place") != place:
            raise LibraryError("Mask %s is not on the %s by the records." % (Short(maskId), place))
        if self._Relearning(data) or (data.get("Relearn") or {}).get("Now"):
            raise LibraryError("The relearn has mask %s, so a run cannot use it." % maskId)
        return mask

    def Pick(self, maskId):
        """The fork is about to take this mask out of its slot. Send the move only after this returned."""
        def Do(data):
            if self.Blocked():
                raise LibraryError(self.Blocked())
            self._PlacesFree(data)
            if any(c["Place"] == "fork" for c in InHand(data)):
                raise LibraryError("The fork already holds a mask by the records.")
            mask = FindMask(data, maskId)
            if mask is None:
                raise LibraryError("The library has no mask %s." % Short(maskId))
            why = NotUsable(mask, self.Settings)
            if why:
                raise LibraryError("The machine must not use %s. %s" % (Title(mask), " ".join(why)))
            mask["Place"] = "fork"
            return [Event("mask picked", maskId, Slot=mask["Slot"])]
        self._Do(Do)
        self.Checked = self.Reading = None

    def TagRead(self, maskId, read):
        """What the camera, or a person, read of the mask on the fork. Returns the Decision. Only a "go" lets ToHead pass."""
        data = self.Library.Data
        mask = self._Held(data, maskId, "fork")
        CheckTyped(read, self.Reading)
        decision = Decide(mask, read, data["Masks"], self.Settings)
        self.Checked = None
        if decision.Offer == "camera":
            return decision
        if decision.Go:
            def Do(d):
                FindMask(d, maskId).update(SeenBy="hand" if read.Typed else "camera", SeenAt=L.Now(), Turned=False)
                return [Event("tag read", maskId, Typed=read.Typed)]
        else:
            def Do(d):
                return [Event("tag refused", maskId, Why=decision.Why, Typed=read.Typed)]
        self._Do(Do)
        self.Reading = read
        if decision.Go:
            self.Checked = maskId
        return decision

    def AcceptOther(self, maskId):
        """The operator confirmed that the other mask of the same design, which was read, is fine. Corrects the records and
        returns the ID of the mask that the run goes on with."""
        read = self.Reading
        found = {}

        def Do(data):
            expected = self._Held(data, maskId, "fork")
            decision = Decide(expected, read, data["Masks"], self.Settings) if read else None
            if not decision or decision.Offer != "confirm":
                raise LibraryError("There is no other mask to confirm.")
            other, slot = decision.Seen, expected["Slot"]
            if other.get("Place") == "library":
                SetNote(data, other["Slot"], "unknown", "%s was recorded here, but it was found in slot %s." % (Title(other), slot), "camera")
            TakeOut(expected)
            other.update(Place="fork", Slot=slot, SeenBy="hand" if read.Typed else "camera", SeenAt=L.Now(), Turned=False)
            found["Id"] = other["Id"]
            return [Event("other mask confirmed", other["Id"], Instead=maskId, Slot=slot)]
        self._Do(Do, "person")
        self.Checked = found["Id"]
        self.Reading = read._replace(Text=found["Id"])
        return found["Id"]

    def ToHead(self, maskId):
        """The head is about to take the mask from the fork. The caller asks MayStamp before each press."""
        def Do(data):
            mask = self._Held(data, maskId, "fork")
            self._Fit(mask)
            if self.Checked != maskId:
                raise LibraryError("The tag of %s was not read, so the head must not take it." % Title(mask))
            if any(c["Place"] == "head" for c in InHand(data)):
                raise LibraryError("The head already holds a mask by the records.")
            mask["Place"] = "head"
            return [Event("mask on the head", maskId, Slot=mask["Slot"])]
        self._Do(Do)

    def ToFork(self, maskId):
        """The mask goes from the head back to the fork."""
        def Do(data):
            mask = self._Held(data, maskId, "head")
            if any(c["Place"] == "fork" for c in InHand(data)):
                raise LibraryError("The fork already holds a mask by the records.")
            mask["Place"] = "fork"
            return [Event("mask back on the fork", maskId, Slot=mask["Slot"])]
        self._Do(Do)
        self.Checked = maskId
        self.Reading = None                                  # it was read before the head took it, and that stands

    def _Fit(self, mask):
        why = NotUsable(dict(mask, Place="library", Slot=self.Settings.Names()[0]), self.Settings)
        if why:
            raise LibraryError("The machine must not use %s. %s" % (Title(mask), " ".join(why)))

    def MayStamp(self, maskId):
        """Ask before each press: a person may have marked the mask as retired or void while the head holds it. Raises
        LibraryError with the reason. Writes nothing."""
        self._Fit(self._Held(self.Library.Data, maskId, "head"))

    def Stamped(self, maskId):
        def Do(data):
            mask = self._Held(data, maskId, "head")
            mask["Stamps"] = (mask.get("Stamps") or 0) + 1
            return [Event("stamped", maskId, Stamps=mask["Stamps"])]
        self._Do(Do)

    def Returned(self, maskId):
        """The mask from the fork lies in its slot again. When its tag was refused, the slot is recorded with what was read.
        Returns what Settle found."""
        found = {}

        def Do(data):
            mask = self._Held(data, maskId, "fork")
            found.update(Settle(data, mask["Slot"], self.Reading, self.Settings))
            return [Event("mask returned", maskId, **found)]
        self._Do(Do)
        self.Checked = self.Reading = None
        return found

    def MotionFault(self, why):
        """The machine stopped, and nobody knows for certain where the masks on the fork and the head are."""
        hand = InHand(self.Library.Data)
        self.Lost |= {c["Slot"] for c in hand}               # first of all, also when the disk fails below
        self.Checked = self.Reading = None

        def Do(data):
            if self._Relearning(data):
                data["Relearn"].update(State="fault", Why=str(why))
            elif not hand:
                return []
            return [Event("motion fault", None, Why=str(why), Holding=[c["Id"] for c in hand])]
        self._Do(Do)


def Event(what, maskId, **detail):
    return {"What": what, "Id": maskId, "Detail": detail}


def Conflict(text, sent, there, fields):
    return {"error": text, "conflict": {"sent": {k: sent.get(k) for k in fields}, "library": {k: there.get(k) for k in fields}}}


def SameOutlines(a, b):
    def Key(d):
        return sorted(json.dumps(o) for o in L.Rounded(d["Outlines"] + (d["Marks"] or [])))
    return Key(a) == Key(b)


# ---------------------------------------------------------------- relearn
class Relearn:
    """The bookkeeping of a scan of the slots. The caller moves the machine and tells this class what happened:

        Start or Continue, then for each slot of Next():
            SlotStarted(slot)      before the fork goes for it
            Empty()                the fork found no mask there
            Tag(read)              what the camera made of the mask on the fork
            Back()                 the mask lies in its slot again
        Stop(), MotionFault(why)   at any time

    Whether the machine may start (homed, referenced, no run) is for the caller to check. The scan is in the library file, so
    it survives a restart. Everything a slot gave is saved before the next one starts."""

    def __init__(self, service):
        self.Service, self.Reading = service, None

    @property
    def Scan(self):
        return self.Service.Library.Data.get("Relearn")

    def _Ready(self, data):
        if self.Service.Blocked():
            raise LibraryError(self.Service.Blocked())
        if self.Service._Relearning(data):
            raise LibraryError("A relearn is already running.")
        if InHand(data):
            raise LibraryError("The fork or the head still holds a mask by the records.")

    def Start(self, slots=None):
        """slots: only these, for a quick check after a swap by hand. Default: every slot."""
        names = self.Service.Settings.Names()
        chosen = names if slots is None else [n for n in names if n in {self.Service.Settings.Slot(s) for s in slots}]
        if not chosen:
            raise LibraryError("Choose at least one slot.")

        def Do(data):
            self._Ready(data)
            data["Relearn"] = {"State": "running", "Why": "", "Started": L.Now(), "Ended": None, "Slots": chosen,
                               "All": len(chosen) == len(names), "Now": None, "Done": [], "Left": {}, "Twice": {}, "NotFound": None}
            return [Event("relearn started", None, Slots=chosen)]
        self.Service._Do(Do)
        self.Reading = None

    def Continue(self):
        """Go on with a scan that was stopped, had a fault or was cut off by a restart."""
        def Do(data):
            self._Ready(data)
            scan = data.get("Relearn")
            if not scan or scan["State"] not in ("stopped", "fault"):
                raise LibraryError("There is no relearn to continue.")
            names = set(self.Service.Settings.Names())
            if set(scan["Slots"]) - names or (scan["All"] and set(scan["Slots"]) != names):
                raise LibraryError("The machine's slots have changed since this relearn began. Start a new one.")
            scan.update(State="running", Why="")
            return [Event("relearn continued", None, Done=len(scan["Done"]))]
        self.Service._Do(Do)
        self.Reading = None

    def Next(self):
        """The next slot to read, or None when the scan is over, stopped or in a fault."""
        scan = self.Scan
        if not scan or scan["State"] != "running" or scan["Now"]:
            return None
        done = {d["Slot"] for d in scan["Done"]}
        return next((s for s in scan["Slots"] if s not in done), None)

    def SlotStarted(self, slot):
        """The fork is about to go for this slot. What the records have in it counts as on the fork from now on."""
        if self.Service.Blocked():
            raise LibraryError(self.Service.Blocked())
        if slot is None or slot != self.Next():
            raise LibraryError("Slot %s is not the next one of this relearn." % Short(slot))

        def Do(data):
            data["Relearn"]["Now"] = slot
            mask = InSlot(data, slot)
            if mask:
                mask["Place"] = "fork"
            return [Event("relearn takes slot", mask["Id"] if mask else None, Slot=slot)]
        self.Service._Do(Do)
        self.Reading = self.Service.Checked = self.Service.Reading = None

    def _Now(self, data):
        scan = data.get("Relearn")
        if not scan or not scan["Now"] or scan["Now"] in self.Service.Lost:
            raise LibraryError(self.Service.Blocked() or "The relearn has no mask on the fork.")
        return scan

    def Tag(self, read):
        """Returns False when this was a camera fault. The scan then stops, and the mask on the fork still goes back."""
        self._Now(self.Service.Library.Data)
        if read.Kind not in ("tag", "no tag", "no picture"):
            raise LibraryError("There is no tag result called %s." % Short(read.Kind))
        CheckTyped(read, self.Reading)
        if read.Kind == "no picture" or (read.Kind == "tag" and not read.Typed and not IsNumber(read.Angle)):
            why = "Camera fault: %s" % (Short(read.Text) or "no picture")

            def Do(data):
                data["Relearn"].update(State="fault", Why=why)
                return [Event("relearn stopped", None, Why=why)]
            self.Service._Do(Do)
            self.Reading = None                             # Back then leaves the record as it is
            return False
        self.Reading = read
        return True

    def Back(self):
        """The mask from the fork lies in its slot again."""
        def Do(data):
            scan = self._Now(data)
            if self.Reading is None and scan["State"] != "fault":
                raise LibraryError("The mask from slot %s was not read." % scan["Now"])
            found = Settle(data, scan["Now"], self.Reading, self.Service.Settings)
            return self._End(data, scan, found if self.Reading else None)
        self.Service._Do(Do)
        self.Reading = None

    def Empty(self):
        """The fork found no mask in the slot."""
        def Do(data):
            scan = self._Now(data)
            slot = scan["Now"]
            if self.Reading is not None or scan["State"] == "fault":
                raise LibraryError("The camera already looked at a mask from slot %s, so the slot was not empty." % slot)
            mask = next((m for m in data["Masks"] if m.get("Place") == "fork" and m.get("Slot") == slot), None)
            if mask:
                TakeOut(mask)
                scan["Left"][mask["Id"]] = slot
            SetNote(data, slot, "empty", "The relearn found no mask here.", "machine")
            return self._End(data, scan, {"Slot": slot, "Id": None, "Found": ["empty"], "Recorded": mask["Id"] if mask else None})
        self.Service._Do(Do)

    def _End(self, data, scan, found):
        """The slot is finished: with a result, or without one after a camera fault."""
        slot, scan["Now"] = scan["Now"], None
        if found is None:
            return [Event("relearn put back", None, Slot=slot)]
        scan["Done"].append(found)
        events = [Event("relearned", found["Id"], **{k: v for k, v in found.items() if k != "Id"})]
        if len(scan["Done"]) == len(scan["Slots"]):
            scan.update(State="done", Ended=L.Now(), Why="")
            if scan["All"]:                                   # only a complete scan can say that a mask is nowhere
                scan["NotFound"] = self._NotFound(data, scan)
            events.append(Event("relearn finished", None, **Report(scan)))
        elif scan["State"] == "stopping":
            scan["State"] = "stopped"
        return events

    def _NotFound(self, data, scan):
        """After a complete scan: every mask that was in the machine once and is in no slot now. A mask that a person took out,
        or that is void or retired, is not missing, unless this scan had it in its slot by the records."""
        out = []
        for m in data["Masks"]:
            left = scan["Left"].get(m["Id"])
            if m.get("Place") == "library" and m.get("Slot") not in scan["Slots"]:
                left = m["Slot"]                              # a slot that the settings no longer have, so nobody looked there
                TakeOut(m)
            missing = m.get("Place") is None and (left or (m.get("SeenAt") and m["State"] not in L.Gone))
            if missing and m["Id"] not in scan["Twice"]:
                out.append({"Id": m["Id"], "Slot": left})
        return out

    def Stop(self):
        """Finish the mask on the fork, if there is one, and stop."""
        def Do(data):
            scan = data.get("Relearn")
            if not scan or scan["State"] != "running":
                return []
            scan.update(State="stopping" if scan["Now"] else "stopped", Why="Stopped by the operator.")
            return [Event("relearn stopped", None, Why=scan["Why"])]
        self.Service._Do(Do, "person")

    def MotionFault(self, why):
        self.Reading = None
        self.Service.MotionFault(why)


def Report(scan):
    """What a relearn has found so far, for the list at its end. Left: masks that were not in their recorded slot and have not
    been seen elsewhere yet. NotFound: after a complete scan, every mask that should be in the machine and was in no slot (Slot:
    where it was recorded, if that is known); None before."""
    def Rows(what, *fields):
        return [{k: d.get(k) for k in fields} for d in scan["Done"] if what in d["Found"]]
    return {"Empty": Rows("empty", "Slot", "Recorded"), "Unreadable": Rows("unreadable", "Slot", "Recorded"),
            "Turned": Rows("turned", "Slot", "Id"), "UnknownId": Rows("unknown ID", "Slot", "Tag", "Recorded"),
            "SeenTwice": [{"Id": i, "Slots": list(s)} for i, s in scan["Twice"].items()],
            "Moved": Rows("moved", "Id", "From", "Slot"), "New": Rows("not in the records as loaded", "Id", "Slot"),
            "Left": [{"Id": i, "Slot": s} for i, s in scan["Left"].items()],
            "NotFound": copy.deepcopy(scan["NotFound"]), "Read": len(scan["Done"]), "Of": len(scan["Slots"])}


# ---------------------------------------------------------------- folders and the backup
def Inside(inner, outer):
    a, b = (os.path.normcase(os.path.realpath(p)) for p in (inner, outer))
    return a == b or a.startswith(b.rstrip(os.sep) + os.sep)


def CheckFolder(folder, serveDir=None):
    """Real designs must not get into the public repository or out over HTTP."""
    if serveDir and (Inside(folder, serveDir) or Inside(serveDir, folder)):
        raise LibraryError("The library folder and the folder that the bridge serves over HTTP (%s) lie in each other. Choose another "
                           "library folder." % serveDir)
    repo = L.InGit(folder)
    if repo:
        raise LibraryError("The folder %s lies inside a git checkout (%s). Real designs must stay out of the repository." % (folder, repo))
    if not os.path.isdir(folder):
        raise LibraryError("The library folder does not exist: %s. Create it, and copy %s into it as %s." % (folder, Example, SettingsName))


def Backup(folder, target):
    """Copy the library and the presets to a new folder inside target, while the bridge may be running. Returns the new folder's
    path. It has its final name only when it is complete."""
    import preset_service                                    # here, because that module needs this one
    CheckFolder(folder)
    if Inside(target, folder):
        raise LibraryError("The backup must not lie inside the library folder.")
    repo = L.InGit(target)
    if repo:
        raise LibraryError("The backup folder lies inside a git checkout (%s). Real designs must stay out of the repository." % repo)
    # Whatever is good is copied, also when the other one is damaged, lost or cannot be read. A copy of a damaged one is no backup.
    there, wrong = [], []
    for name, kind in (("library.json", L.MaskLibrary), (preset_service.FileName, preset_service.PresetFile)):
        try:
            one = kind(folder)
            if os.path.exists(one.File):
                there.append(one)
            elif kind is L.MaskLibrary and any(os.path.isdir(d) and os.listdir(d) for d in (one.Path("designs"), one.Path("masks"))):
                wrong.append("The library file is missing, but the files of its masks are there: %s." % one.File)
        except LibraryError as e:
            wrong.append(str(e))
        except (OSError, RecursionError) as e:
            wrong.append("%s cannot be read (%s)." % (name, e))
    if not there:
        raise LibraryError(" ".join(wrong) or "There is no library in %s." % folder)
    name = "rmr-mask-library-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    done = os.path.join(target, name)
    part = done + ".part"
    if os.path.exists(done) or os.path.exists(part):
        raise LibraryError("There is already a backup of this second: %s. Try again." % done)
    os.makedirs(part)
    os.chmod(part, 0o700)                                    # like the library's own folder, and a restore keeps it

    def Copy(*paths):
        for f in paths:
            try:
                if os.path.exists(f):
                    shutil.copy2(f, part)
            except OSError as e:
                wrong.append("%s cannot be copied (%s)." % (os.path.basename(f), e))
    for one in there:
        try:
            with L.Lock(one.File + ".lock"):                 # records and history of one and the same change
                Copy(one.File, one.History)
        except LibraryError as e:
            wrong.append("%s: %s" % (os.path.basename(one.File), e))
    Copy(os.path.join(folder, SettingsName), os.path.join(folder, "frame.json"))
    # Files of designs and masks are written before the change that names them, and never changed after it.
    for sub in ("designs", "masks"):
        if os.path.isdir(os.path.join(folder, sub)):
            shutil.copytree(os.path.join(folder, sub), os.path.join(part, sub))
    records = []
    if os.path.exists(os.path.join(part, "library.json")):
        with open(os.path.join(part, "library.json"), encoding="utf-8") as f:
            data = json.load(f)
        records = data["Designs"] + data["Masks"]
    missing = [p for r in records for p in (r.get("Dxf"), r.get("Preview"), r.get("FrameFile"))
               if p and not os.path.exists(os.path.join(part, *p.split("/")))]
    for root, _, files in os.walk(part):
        for f in files:
            with open(os.path.join(root, f), "r+b") as g:
                os.fsync(g.fileno())
    if wrong:
        raise LibraryError("The copy in %s is not complete. %s" % (part, " ".join(wrong)))
    if missing:
        raise LibraryError("The library lacks files that its records name, so the copy in %s is not complete: %s" % (part, ", ".join(missing[:5])))
    os.rename(part, done)
    return done


def Holds(folder):
    """What a backup holds, so that a person sees when the masks or the presets are not in it."""
    out = []
    for name, what in (("library.json", "masks"), ("presets.json", "presets")):
        path = os.path.join(folder, name)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                out.append("%s (change %d)" % (what, json.load(f)["Change"]))
        else:
            out.append("no " + what)
    return " and ".join(out)


def Main(argv=None):
    a = argparse.ArgumentParser(description="Back up the mask library and the device presets.")
    a.add_argument("--library-dir", required=True, help="the library folder that the bridge uses")
    a.add_argument("--backup", required=True, metavar="FOLDER", help="write a dated copy of the library into this folder")
    o = a.parse_args(argv)
    try:
        done = Backup(o.library_dir, o.backup)
        print("Backup written: %s, with %s" % (done, Holds(done)))
        return 0
    except (LibraryError, OSError) as e:
        print("PROBLEM: %s" % e)
        return 2


if __name__ == "__main__":
    sys.exit(Main())
