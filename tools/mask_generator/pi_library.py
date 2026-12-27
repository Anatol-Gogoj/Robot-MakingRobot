# The library on the Pi, as the mask generator sees it (issue 633): what this PC lacks is copied from there before a set, and
# what the Pi lacks is sent after a question. Nothing is changed that either side already has. pi_link.py is the connection;
# pi-panel/README.md, "Messages", describes the requests; README.md, "The library on the Pi", is the guide.

import base64
import copy
import hashlib
import json
import os
import re
import time

import numpy as np

import mask_library as L
import outline_geometry as G
import pi_link
from pi_link import LinkError

FileName = "pi.json"                                      # in the library folder, which is never inside a git checkout
Format = "rmr-mask-generator-pi"
HeldName = "pi_held.json"                                 # beside it: what the Pi holds and this PC could not copy, for a run without the Pi
MaxRecord = 20000                                         # characters of a record without its drawing; mask_service.py refuses more
LargeFields = ("Outlines", "Marks", "Contacts", "Drawing")
BusyText = "Try again in a moment."                       # how every "busy" of the bridge and of the library ends
Tries, BusyTries, BusySeconds = 5, 8, 1.0
Farthest = 1000.0                                         # mm; no drawing for this mask is that large
Faults = (L.LibraryError, ArithmeticError, LookupError, TypeError, ValueError, AttributeError, StopIteration, MemoryError)


# ---------------------------------------------------------------- the address
def ReadAddress(library):
    """The Pi's address from the library folder, or "". Raises LibraryError when the file is there but wrong."""
    path = os.path.join(library.Folder, FileName)
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        return ""
    except (OSError, ValueError):
        d = None
    address = pi_link.ParseAddress(d["Address"])[0] if isinstance(d, dict) and isinstance(d.get("Address"), str) else ""
    if not address:
        raise L.LibraryError("The file with the Pi's address is damaged: %s. Delete it, then the tool asks for the address again." % path)
    return address


def SaveAddress(library, address):
    path = os.path.join(library.Folder, FileName)
    with open(path + ".new", "w", encoding="utf-8", newline="\n") as f:
        json.dump({"Format": Format, "Address": address}, f, indent=1)
        f.write("\n")
    os.replace(path + ".new", path)


def ReadHeld(library):
    """(names, numbers, IDs) that were not free on the Pi when it last answered."""
    try:
        with open(os.path.join(library.Folder, HeldName), encoding="utf-8") as f:
            d = json.load(f)
        return ({str(n).lower() for n in d["Names"]}, {n for n in d["Numbers"] if type(n) is int}, {str(i) for i in d["Ids"]})
    except (OSError, ValueError, LookupError, TypeError):
        return set(), set(), set()                         # the Pi knows it, and the next answer writes the file again


def SaveHeld(library, names, numbers, ids):
    if (names, numbers, ids) == ReadHeld(library):
        return
    path = os.path.join(library.Folder, HeldName)
    try:
        with open(path + ".new", "w", encoding="utf-8", newline="\n") as f:
            json.dump({"Format": Format, "Names": sorted(names), "Numbers": sorted(numbers), "Ids": sorted(ids)}, f, indent=1)
            f.write("\n")
        os.replace(path + ".new", path)
    except OSError:
        pass                                               # only a run without the Pi needs it, and that one warns anyway


# ---------------------------------------------------------------- records
def Name(r):
    return "%s r%d" % (r["Design"], r["Revision"])


def Count(n, what):
    return "%d %s%s" % (n, what, "" if n == 1 else "s")


def Amount(items):
    """2 designs and 1 mask."""
    n = [sum("Id" not in i for i in items), sum("Id" in i for i in items)]
    return " and ".join(Count(k, what) for k, what in zip(n, ("design", "mask")) if k) or "nothing"


def Apart(theirs, mine):
    return "%s on the Pi and %s on this PC are two records that cannot stand side by side." % (Name(theirs), Name(mine))


def TwoMasks(maskId):
    return "Two different masks have the ID %s." % maskId


def InTheWay(r, others):
    """The design among others that keeps r from standing beside them, or None: same revision, same number, or the same name
    written or numbered in another way. These are the rules of MaskLibrary.Save and of the Pi."""
    same = [d for d in others if d["Design"].lower() == r["Design"].lower() and d["EntryId"] != r["EntryId"]]
    return next((d for d in same if d["Revision"] == r["Revision"]), None) or next(
        (d for d in same if (d["Design"], d["Number"], d["Polarity"]) != (r["Design"], r["Number"], r["Polarity"])), None) or next(
        (d for d in others if d["Number"] == r["Number"] and d["Design"].lower() != r["Design"].lower()), None)


def ShapeOf(d):
    """A design as a shape, or None when it has no drawing."""
    return G.Shape([np.array(o, float) for o in d["Outlines"] + d["Marks"]]) if d["Outlines"] else None


def Exactly(a, b):
    """The same numbers, so that the Pi finds the copy by itself and asks."""
    return sorted(map(json.dumps, a["Outlines"] + a["Marks"])) == sorted(map(json.dumps, b["Outlines"] + b["Marks"]))


def Keys(r, kind):
    """Whether a record has what every use of it needs."""
    whole = [r.get("Revision")] + ([r.get("Number")] if kind == "design" else []) if isinstance(r, dict) else [None]
    return all(type(v) is int and v > 0 for v in whole) and all(
        isinstance(r.get(k), str) for k in ("EntryId", "Design", "Polarity", "Created") + (("Id",) if kind == "mask" else ()))


def Sound(r, kind):
    """Whether this PC's library and the tool can work with a record from the Pi."""
    if not L.NameRule.fullmatch(r["Design"]) or r["Polarity"] not in ("P", "N"):
        return False                                       # the name becomes a folder's name
    if kind == "design" and not re.search(r"-%s[0-9]*$" % r["Polarity"], r["Design"], re.I):
        return False                                       # MaskLibrary.Save refuses it
    if kind == "mask":
        return (L.ParseId(r["Id"])[0] == r["Id"] and r.get("State") in L.States and isinstance(r.get("Note"), str)
                and r.get("Place") in L.Places and all(isinstance(r.get(k), str) for k in ("FrameName", "FrameVersion")))
    try:
        if not isinstance(r["Marks"], list) or not isinstance(r["Contacts"], list) or not all(
                isinstance(w[0], str) and type(w[1]) is int and len(w) == 2 for w in r["MadeWith"]):
            return False
        if any(not (np.abs(np.array(o, float)[:, :2]) < Farthest).all() for o in (r["Outlines"] or []) + r["Marks"]):
            return False
        shape = ShapeOf(r)
        return shape is None or bool(np.isfinite(shape.Center).all() and len(r["Shift"]) == 2 and np.isfinite(r["Shift"]).all())
    except (KeyError, TypeError, ValueError, IndexError, ArithmeticError):
        return False


class Item(dict):
    """One record on its way to the Pi: its kind, the record, and the fields of the message."""

    def __init__(self, kind, record, fields):
        super().__init__(record)
        self.Kind, self.Fields = kind, fields


# ---------------------------------------------------------------- the Pi's library
class PiLibrary:
    """What the Pi has, as this PC last saw it. address "": no Pi is set, and nothing here does anything."""

    def __init__(self, address, library):
        self.Address, self.Library, self.Link = address, library, None
        self.Change, self.Designs, self.Masks, self.There = None, [], [], set()
        # of the Pi, not free for a new design or mask on this PC
        self.Names, self.Numbers, self.Ids = ReadHeld(library) if address else (set(), set(), set())
        self.Others, self.Drawn = [], []                   # the Pi's designs that this PC could not copy; those with a drawing
        self.Told, self.Agreed, self.Shapes = set(), set(), {}

    # ---- talking
    def Ask(self, op, **fields):
        """One request over the open connection, or a new one. Tries again while the Pi is busy."""
        for k in range(BusyTries):
            if self.Link is None:
                self.Link = pi_link.Link(self.Address)
            answer = self.Link.Request(op, **fields)
            if not str(answer.get("error", "")).endswith(BusyText) or k == BusyTries - 1:
                return answer
            pi_link.Stopped.wait(BusySeconds)

    def Close(self):
        if self.Link is not None:
            self.Link.Close()
            self.Link = None

    def Question(self, ui, key, question, options):
        """The bridge drops a silent client, so nothing stays open while a person thinks."""
        self.Close()
        return ui.Ask(key, question, options)

    def Tell(self, ui, text, level="note"):
        """Say something once."""
        if text not in self.Told:
            self.Told.add(text)
            ui.Say(text, level)

    def ShowBoth(self, ui, why, mine, theirs):
        def Line(r):
            what = "mask %s, %s" % (r["Id"], Name(r)) if r.get("Id") else "%s%s" % (
                Name(r), ", number %d" % r["Number"] if r.get("Number") else "")
            return "%s%s, made %s, entry %s" % (what, ", %s" % r["State"] if r.get("State") else "", r.get("Created"),
                                                str(r.get("EntryId"))[:8])
        self.Tell(ui, "%s Nothing was changed.\n  this PC: %s\n  the Pi: %s" % (why, Line(mine), Line(theirs)), "warn")

    def Test(self):
        """Raises LinkError unless a library answers."""
        try:
            self._Get(False)
        finally:
            self.Close()

    def _Get(self, full):
        answer = self.Ask("get", full=full)
        if answer.get("ok") is not True:
            raise LinkError("the Pi says: %s" % answer.get("error"))
        state = answer.get("state")
        if (not isinstance(state, dict) or type(answer.get("change")) is not int or state.get("Change") != answer["change"] or not all(
                isinstance(state.get(k), list) and all(Keys(r, kind) for r in state[k]) for k, kind in (("Designs", "design"), ("Masks", "mask")))):
            raise LinkError("this tool does not understand the Pi's library: one of them needs an update")
        entries = [r["EntryId"] for r in state["Designs"] + state["Masks"]]
        if len(set(entries)) != len(entries):
            raise LinkError("two records in the Pi's library have the same entry number")
        return state

    # ---- before a set
    def Start(self, ui):
        """Before the first question of a set. True when the Pi answered."""
        return bool(self.Address) and self._Look(ui) is not None

    def Again(self, ui):
        """Right before masks are built: True when the Pi's library has changed so that the set must be compared again."""
        return bool(self.Address) and self._Look(ui) is True

    def _Look(self, ui):
        """None: no answer. True: something came that matters for a set."""
        ui.Busy("Asking the library on the Pi.")
        try:
            return self._Newest(ui)
        except LinkError as e:
            ui.Say("The library on the Pi does not answer (%s), so a name or a number of a new design may clash with one there later." % e,
                   "warn")
            return None
        except Faults as e:                                # a set can be made without the Pi, so nothing from there may stop it
            ui.Say("What the Pi has could not be taken over, so a name or a number of a new design may clash with one there later. Please "
                   "report this text: %s: %s" % (type(e).__name__, e), "warn")
            return None
        finally:
            self.Close()

    def _Newest(self, ui):
        """Take over what is new on the Pi. The drawings hold up the bridge for a moment, a page's Stop button too, so they are
        asked for only when the change number is a new one."""
        if self.Change is not None:
            state = self._Get(False)
            if state["Change"] == self.Change and {r["EntryId"] for r in state["Designs"] + state["Masks"]} == self.There:
                self._Final(ui)
                return False
        return self.TakeOver(ui, self._Get(True))

    def _Final(self, ui):
        """void and retired are final. When only this PC knows, a person has to tell the Pi."""
        for m in self.Library.Masks():
            p = next((p for p in self.Masks if p["EntryId"] == m["EntryId"]), None)
            if p and m["State"] in L.Gone and p.get("State") not in L.Gone:
                self.Tell(ui, "Mask %s is %s on this PC, but not on the Pi. Mark it there too, on the Masks tab: until then the machine's "
                          "library counts it as usable." % (m["Id"], m["State"]), "warn")

    def TakeOver(self, ui, state):
        """Copy what this PC lacks, and take over what the Pi knows better: where a mask is, its state, and when it arrived.
        state: with the drawings. Returns whether something came that matters for a set."""
        for k in range(Tries):
            self.Library.Change(lambda data: [], None)     # read the file again: another window may have saved
            try:
                return self._TakeOver(ui, state)
            except L.LibraryError:
                if k == Tries - 1:
                    raise

    def _TakeOver(self, ui, state):
        data, seen = self.Library.Data, {d["EntryId"] for d in self.Others}
        here = {r["EntryId"]: r for r in data["Designs"] + data["Masks"]}
        for field, other in (("Designs", "Masks"), ("Masks", "Designs")):
            if {p["EntryId"] for p in state[field]} & {r["EntryId"] for r in data[other]}:
                raise LinkError("a design and a mask have the same entry number, here and there")
        names, numbers, ids, others, tell = set(), set(), set(), [], []
        designs, masks, updates, mine = [], [], [], list(data["Designs"])

        # ---- the designs, in the Pi's order
        for p in state["Designs"]:
            if p["EntryId"] in here:
                continue
            name, hit = p["Design"].lower(), InTheWay(p, mine)
            last = max((d["Revision"] for d in mine if d["Design"].lower() == name), default=0)
            if name in names or hit or p["Revision"] != last + 1 or not Sound(p, "design"):
                if hit:
                    tell.append((Apart(p, hit), hit, p))
                    names.add(hit["Design"].lower())       # a new revision of it would carry the same number
                elif name not in names:
                    tell.append(("The Pi has %s, and this PC cannot copy it." % Name(p), None, p))
                names.add(name)
                numbers.add(p["Number"])
                others.append(p)
                continue
            r = copy.deepcopy(p)
            r.update(Dxf=None, Preview=None)               # files on the Pi, not here
            designs.append(r)
            mine.append(r)
        # A record of the Pi can be in the way of more than one design here: one by its name, another one by its number.
        there = {p["EntryId"] for p in state["Designs"]}
        for d in data["Designs"]:
            hit = d["EntryId"] not in there and InTheWay(d, state["Designs"])
            if hit:
                names.add(d["Design"].lower())
                tell.append((Apart(hit, d), d, hit))

        # ---- the masks
        entry = {(d["Design"], d["Revision"]): d["EntryId"] for d in mine}
        theirs = {(d["Design"], d["Revision"]): d["EntryId"] for d in state["Designs"]}
        used = {m["Id"]: m for m in data["Masks"]}
        for p in state["Masks"]:
            m, key = here.get(p["EntryId"]), (p["Design"], p["Revision"])
            if m is not None:
                if p.get("State") in L.States and p.get("Place") in L.Places:
                    known = ("Place", "Slot") if m["State"] in L.Gone else ("State", "Place", "Slot")      # void and retired are final
                    new = {k: p.get(k) for k in known if p.get(k) != m.get(k)}
                    if new:
                        updates.append(("Masks", p["EntryId"], new, "mask as on the Pi"))
            elif p["Id"] in used:
                ids.add(p["Id"])
                if used[p["Id"]]["State"] not in L.Gone:   # else it was replaced already
                    tell.append((TwoMasks(p["Id"]), used[p["Id"]], p))
            elif key not in entry or entry[key] != theirs.get(key) or not Sound(p, "mask"):
                ids.add(p["Id"])                           # its design could not be copied, and that was said
            else:
                r = copy.deepcopy(p)
                r.pop("NotUsable", None)                   # worked out by the Pi for its pages, not part of the record
                r.update({k: None for k in ("Step", "FrameFile", "FrameStep") if k in r})
                masks.append(r)

        # ---- when each record arrived there: also for one whose answer got lost
        for field in ("Designs", "Masks"):
            for p in state[field]:
                if p["EntryId"] in here and p.get("SentToPi") and here[p["EntryId"]].get("SentToPi") != p["SentToPi"]:
                    updates.append((field, p["EntryId"], {"SentToPi": p["SentToPi"]}, "%s sent" % field[:-1].lower()))

        def More(d):
            events = [{"What": "copied from the Pi", "Id": None, "Detail": {"Designs": len(designs), "Masks": len(masks)}}] * bool(designs or masks)
            for field, entryId, new, what in updates:
                r = next(r for r in d[field] if r["EntryId"] == entryId)
                r.update(new)
                detail = dict(new, **({} if field == "Masks" else {"Design": r["Design"], "Revision": r["Revision"]}))
                events.append({"What": what, "Id": r.get("Id"), "Detail": detail})
            return events
        if designs or masks or updates:
            self.Library.Save([{"Record": r, "Files": {}} for r in designs], [{"Record": r, "Files": {}} for r in masks], by="machine",
                              expect=data["Change"], more=More)

        self.Change, self.Designs, self.Masks = state["Change"], state["Designs"], state["Masks"]
        self.There = {r["EntryId"] for r in self.Designs + self.Masks}
        self.Names, self.Numbers, self.Ids, self.Others = names, numbers, ids, others
        self.Drawn = [d for d in self.Designs if d.get("Outlines") and Sound(d, "design")]
        SaveHeld(self.Library, names, numbers, ids)
        if designs or masks:
            ui.Say("Copied from the library on the Pi: %s that this PC did not have." % Amount(designs + masks))
        for why, own, p in tell:
            if own is None:
                self.Tell(ui, why + " Its name and number stay taken.", "warn")
            else:
                self.ShowBoth(ui, why, own, p)
        self._Final(ui)
        return bool(designs or {d["EntryId"] for d in others} != seen or any(new.get("State") in L.Gone for _, _, new, _ in updates))

    def Clash(self, r):
        """Whether the Pi will refuse this PC's design, because it has another record in its place."""
        there = r["EntryId"] in self.There if self.Change is not None else r["SentToPi"]       # no answer in this run
        return not there and r["Design"].lower() in self.Names

    # ---- what to send
    def Lacks(self):
        """Whether this PC has a record that was not on the Pi when it was last seen."""
        return any(r["EntryId"] not in self.There and not self._Replaced(r) for r in self.Library.Designs() + self.Library.Masks())

    def _Replaced(self, r):
        """Whether r is a void or retired mask whose ID is another mask's on the Pi. It can never go there, and need not."""
        return r.get("State") in L.Gone and any(m["Id"] == r["Id"] and m["EntryId"] != r["EntryId"] for m in self.Masks)

    def _Bytes(self, relative):
        """The content of a library file, or None when it is not on this PC."""
        try:
            with open(self.Library.Path(relative), "rb") as f:
                return f.read()
        except (OSError, TypeError, AttributeError):
            return None

    def _DesignItem(self, r):
        """(item, "") or (None, why this design stays here)."""
        files = {k: self._Bytes(r[k]) for k in ("Dxf", "Preview")}
        if r["DxfSha256"]:
            if files["Dxf"] is None:
                return None, "its drawing is not here. It must come from the PC that made it"
            if hashlib.sha256(files["Dxf"]).hexdigest() != r["DxfSha256"]:
                return None, "its drawing file was changed after the masks were built: %s" % self.Library.Path(r["Dxf"])
        return self._Item("design", r, {}, files)

    def _MaskItem(self, r):
        files = {"FrameFile": self._Bytes(r.get("FrameFile"))}
        if "FrameFile" in r and not r["FrameFile"]:
            return None, "it is a copy without its frame file. It must come from the PC that made it"
        if r.get("FrameFile") and files["FrameFile"] is None:
            return None, "its frame file is missing: %s" % self.Library.Path(r["FrameFile"])
        return self._Item("mask", r, {"design_entry": self.Library.Design(r["Design"], r["Revision"])["EntryId"]}, files)

    @staticmethod
    def _Item(kind, r, fields, files):
        r = copy.deepcopy(r)
        fields = dict(fields, record=r, files={k: base64.b64encode(v).decode("ascii") for k, v in files.items() if v is not None})
        try:
            small = {k: v for k, v in r.items() if k not in LargeFields} if kind == "design" else r
            if len(json.dumps(small, allow_nan=False)) > MaxRecord:
                return None, "its record is larger than the Pi takes"
            size = len(pi_link.LibraryText(dict(fields, op="add_" + kind, confirm=True, change=10 ** 9, req="x" * 64)))
        except ValueError:
            return None, "its record holds a number that is none"
        if size > pi_link.MaxMessage:
            return None, "with its drawing it is larger than the Pi takes (%.1f MB, the limit is %.1f MB)" % (
                size / 1048576.0, pi_link.MaxMessage / 1048576.0)
        return Item(kind, r, fields), ""

    def _OnTrial(self, r):
        """Whether a mask is on a trial frame, which is not for the machine."""
        try:
            frame = json.loads(self._Bytes(r.get("FrameFile")) or b"{}")
        except ValueError:
            frame = {}
        return bool(isinstance(frame, dict) and frame.get("NotForPrint")) or str(r.get("Step")).endswith("_NOT_FOR_PRINT.step")

    def Waiting(self, ui):
        """What the Pi lacks and may get, as (items, the items that are only for trial masks). Says what stays here and why."""
        lib, designs, masks, stay = self.Library, [], [], {}
        for r in lib.Designs():
            name = r["Design"].lower()
            if r["EntryId"] in self.There:
                continue
            hit = InTheWay(r, self.Designs)
            if name in stay:
                continue                                   # a later revision: it needs the one before it
            if hit:
                self.ShowBoth(ui, Apart(hit, r), r, hit)
                stay[name] = ""
                continue
            item, why = self._DesignItem(r)
            if item is None:
                stay[name] = why
                self.Tell(ui, "%s, any later revision of it and their masks are not sent: %s." % (Name(r), why), "warn")
            else:
                designs.append(item)
        ready = self.There | {i["EntryId"] for i in designs}
        ids = {m["Id"]: m for m in self.Masks}
        for r in lib.Masks():
            design = lib.Design(r["Design"], r["Revision"])
            if r["EntryId"] in self.There or self._Replaced(r) or design is None or design["EntryId"] not in ready:
                continue
            if r["Id"] in ids:
                self.ShowBoth(ui, TwoMasks(r["Id"]), r, ids[r["Id"]])
                continue
            item, why = self._MaskItem(r)
            if item is None:
                self.Tell(ui, "Mask %s is not sent: %s." % (r["Id"], why), "warn")
            else:
                masks.append(item)
        lost = [i for i in designs + masks if i["SentToPi"]]
        if lost:
            self.Tell(ui, "%s were on the Pi before and are missing there now. It was probably restored from an older backup." % Amount(lost)
                      if len(lost) > 1 else "%s was on the Pi before and is missing there now. It was probably restored from an older backup."
                      % Amount(lost), "warn")
        # a design goes with the trial masks when it has no other mask, and no later revision needs it
        trial, needed = [m for m in masks if self._OnTrial(m)], set()
        for d in reversed(designs):
            own = lib.Masks(d["Design"], d["Revision"])
            if own and all(self._OnTrial(m) for m in own) and d["Design"].lower() not in needed:
                trial.append(d)
            else:
                needed.add(d["Design"].lower())
        return designs + masks, trial

    # ---- sending
    def Send(self, ui, asked=True):
        """Offer what the Pi lacks, and send it on the operator's word. asked False: at the start of the window, where masks on
        a trial frame are no reason to ask. True when nothing is left that should be on the Pi. Raises what ui.Ask raises."""
        try:
            return self._Send(ui, asked)
        except LinkError as e:
            ui.Say("The library on the Pi does not answer (%s). What it does not have stays on this PC, and the tool offers it again "
                   "the next time. Do not enter it by hand on the Masks tab." % e, "warn")
            return False
        finally:
            self.Close()

    def _Send(self, ui, asked):
        ui.Busy("Asking the library on the Pi.")
        self._Newest(ui)
        items, trial = self.Waiting(ui)
        left = {i["EntryId"] for i in trial}
        real = [i for i in items if i["EntryId"] not in left]
        if not items:
            if asked:
                ui.Say("The library on the Pi has everything from this PC." if not self.Lacks() else
                       "There is nothing to send. The rest stays on this PC, for the reasons above.")
            return not self.Lacks()
        masks = [i for i in trial if "Id" in i]
        # a design whose mask cannot go is named itself
        ids = ", ".join([i["Id"] for i in masks] + [Name(i) for i in trial if "Id" not in i and Name(i) not in map(Name, masks)])
        if not real and not asked:
            ui.Say("On a trial frame, and only on this PC: %s." % ids)
            return False
        when = " Only while no run is under way. Until they are there, another PC can take the same name, number or ID."
        if trial:
            note = "\nOn a trial frame, which is not for the machine: %s. On the Pi their IDs and their designs' names and numbers can never be " \
                   "used again." % ids
            options = [("all", "Send everything, the trial masks too: %s" % Amount(items)), ("no", "Not now")]
            options = [("send", "Send without the trial masks: %s" % Amount(real))] + options if real else options[::-1]
        else:
            note, options = "", [("send", "Send"), ("no", "Not now")]
        answer = self.Question(ui, "send", "Send %s to the library on the Pi?%s%s" % (Amount(items), when, note), options)
        if answer == "no":
            ui.Say("Nothing was sent. The tool offers it again the next time. Do not enter these by hand on the Masks tab.")
            return False
        self._Newest(ui)                                   # a person may take long: the Pi could be another one by now
        return self._Go(ui, items if answer == "all" else real)

    def _Go(self, ui, items):
        ui.Busy("Sending %s to the library on the Pi." % Amount(items))
        sent, stopped = [], set()
        try:
            for item in items:
                if item.Kind == "design":
                    if item["Design"].lower() in stopped:
                        ui.Say("%s was not sent, because the revision before it is not on the Pi." % Name(item), "warn")
                    elif self._One(ui, item):
                        sent.append(item)
                    else:
                        stopped.add(item["Design"].lower())
                elif item.Fields["design_entry"] not in self.There:
                    ui.Say("Mask %s was not sent, because its design is not on the Pi." % item["Id"], "warn")
                elif self._One(ui, item):
                    sent.append(item)
        finally:
            ui.Say("Confirmed by the Pi: %s of %s." % (Amount(sent), Amount(items)))
            if any("Id" in i for i in sent):
                ui.Say("The records of these masks are on the Pi, so nobody enters them there. Once a mask is printed and assembled, put it "
                       "into a slot of the machine and say so on the Masks tab, with its ID.")
        return not self.Lacks()

    def _One(self, ui, item):
        """Send one record. True when it is on the Pi."""
        title = "Mask %s" % item["Id"] if item.Kind == "mask" else Name(item)
        stale, confirm = 0, False
        while True:
            if item["EntryId"] in self.There:
                return True
            if item.Kind == "design" and not self._Follows(item):
                ui.Say("%s was not sent, because the revision before it is not on the Pi any more. The tool offers both again the next time."
                       % title, "warn")
                return False
            if item.Kind == "design" and not self._Compared(ui, item):
                return False
            answer = self.Ask("add_" + item.Kind, **dict(item.Fields, change=self.Change, **({"confirm": True} if confirm else {})))
            if answer.get("ok") is True and answer.get("already") is not True and answer.get("sent"):
                self._Mark(item, answer["sent"])
                self.Change = answer["change"]
                return True
            if answer.get("ok") is True:
                # it was there already. The Pi's change number may count changes that this PC has not compared yet.
                self.TakeOver(ui, self._Get(True))
                if item["EntryId"] not in self.There:
                    ui.Say("The Pi says that it has %s, but its library does not show it. It stays unsent." % title, "warn")
                return item["EntryId"] in self.There
            if answer.get("stale") is True:
                stale, confirm = stale + 1, False
                if stale == Tries:
                    ui.Say("%s was not sent: the library on the Pi changed again and again meanwhile. Try again later." % title, "warn")
                    return False
                self.TakeOver(ui, self._Get(True))
                hit = InTheWay(item, self.Designs) if item.Kind == "design" else next((m for m in self.Masks if m["Id"] == item["Id"]), None)
                if hit and hit["EntryId"] != item["EntryId"]:
                    self.ShowBoth(ui, Apart(hit, item) if item.Kind == "design" else TwoMasks(item["Id"]), item, hit)
                    ui.Say("%s stays on this PC." % title)
                    return False
            elif answer.get("confirm"):
                options, why = [("leave", "No, leave it on this PC"), ("send", "Yes, send it anyway")], ""
                own = item.Kind == "design" and self._Moved(item)
                if own:
                    options = [("send", "Yes, send it"), options[0]]
                    why = " That is this design itself, %s, at another place on the mask. The Pi needs the new revision for its masks." % Name(own)
                if self.Question(ui, "piasks", "%s: the Pi asks before it takes this. %s%s" % (title, answer["confirm"], why), options) == "leave":
                    ui.Say("%s stays on this PC." % title)
                    return False
                before = self.Change, set(self.There)
                self._Newest(ui)
                confirm = before == (self.Change, self.There)      # the answer was about the library as it was
            else:
                both, why = answer.get("conflict"), str(answer.get("error") or "This tool does not understand the Pi's answer.")
                if isinstance(both, dict) and all(isinstance(both.get(k), dict) and both[k].get("Design") and both[k].get("Revision")
                                                  for k in ("sent", "library")):
                    self.ShowBoth(ui, "The Pi refused %s: %s" % (title, why), both["sent"], both["library"])
                else:
                    ui.Say("The Pi refused %s: %s" % (title, why), "warn")
                return False

    def _Follows(self, item):
        """Whether the revision before this one is on the Pi. Another PC's design of the same name is no substitute."""
        before = self.Library.Design(item["Design"], item["Revision"] - 1) if item["Revision"] > 1 else None
        return before is None or before["EntryId"] in self.There

    def _Moved(self, item):
        """The Pi's earlier revision of the same design with the same shapes: only their place on the mask is another one."""
        return next((d for d in self.Designs if d["Design"] == item["Design"] and d.get("Outlines") and d.get("Shift") != item["Shift"]
                     and Exactly(d, item)), None)

    def _Compared(self, ui, item):
        """Whether a design may go although the Pi has its shapes under another name. The Pi itself finds only exact copies."""
        if not item["Outlines"]:
            return True
        for d in self.Drawn:
            pair = (item["EntryId"], d["EntryId"])
            if (d["Polarity"] != item["Polarity"] or d["Design"].lower() == item["Design"].lower() or pair in self.Agreed
                    or Exactly(d, item)):
                continue
            for r in (d, item):
                if r["EntryId"] not in self.Shapes:
                    self.Shapes[r["EntryId"]] = ShapeOf(r)
            if G.Same(self.Shapes[d["EntryId"]], self.Shapes[item["EntryId"]]):
                if self.Question(ui, "samethere", "The Pi has the shapes of %s already, as %s. One design should not get two names. Send it "
                                 "anyway?" % (Name(item), Name(d)), [("leave", "No, leave it on this PC"), ("send", "Yes, send it anyway")]) == "leave":
                    ui.Say("%s stays on this PC." % Name(item))
                    return False
                self.Agreed.add(pair)
        return True

    def _Mark(self, item, when):
        """The Pi has it: known here at once, and written into this PC's record."""
        self.There.add(item["EntryId"])
        (self.Designs if item.Kind == "design" else self.Masks).append(dict(item, SentToPi=when))
        if item.Kind == "design" and item["Outlines"]:
            self.Drawn.append(dict(item))
        key = item["Id"] if item.Kind == "mask" else (item["Design"], item["Revision"])
        self.Library.Update(item.Kind, key, {"SentToPi": when}, "%s sent" % item.Kind, by="machine")
