#!/usr/bin/env python3
"""The device presets on the Pi (issue 566): what every page can open, and what stays on the disk.

presets.json and presets-history.jsonl lie in the mask library's folder, so there is one folder, one backup and one set of
rights. Otherwise the two have nothing to do with each other: each works when the other one is damaged.

A saved revision never changes, and nothing is deleted. What a preset may say is checked by ui/src/run_plan.js alone. This file
checks only that it is a preset of a format it knows, with a name and the right revision, and of a sane size.

Everything here waits for the disk. The bridge calls it from the library's worker thread. It sends no G-code. README.md, "The
device presets", describes the messages.

Standard library only, Python 3.9 or later, Windows and Linux.
"""

import json
import os
import traceback
import unicodedata

import mask_service as S
from mask_service import L, LibraryError, Short

FileName, HistoryName = "presets.json", "presets-history.jsonl"
Format, FormatVersion = "rmr-device-presets", 1                 # of the file
PresetFormat, PresetVersion = "rmr-device-preset", 1            # of one preset, as run_plan.js defines it
MaxName, MaxPreset = 80, 200000                                 # characters
MaxDepth = 16                                                   # groups inside groups; a real preset has three
MaxFile = 10 * 1000 * 1000                                      # bytes of presets.json, which is read and written as a whole


def Key(name):
    """Names that differ only in case are the same."""
    return Spelled(Spelled(name).casefold())


def Spelled(name):
    """An accent can be written in two ways that look the same."""
    return unicodedata.normalize("NFC", name)


def CheckName(name):
    if not isinstance(name, str) or not 0 < len(name) <= MaxName or name != name.strip():
        raise LibraryError("A preset's name has 1 to %d characters, without a space at either end." % MaxName)
    if not name.isprintable():
        raise LibraryError("The preset's name has a character that cannot be seen, such as a line break or a special space. Type it again.")
    return name


def Depth(value):
    """How many groups lie inside each other. A loop, because a sender could nest them deeper than Python can follow."""
    depth, level = 0, [value]
    while level:
        level = [w for v in level if isinstance(v, (dict, list)) for w in (v.values() if isinstance(v, dict) else v)]
        depth += 1
        if depth > MaxDepth:
            break
    return depth


def Text(preset):
    """The preset as text, the same for the same content."""
    return json.dumps(preset, sort_keys=True, allow_nan=False)


def CheckPreset(preset):
    if not isinstance(preset, dict) or preset.get("format") != PresetFormat:
        raise LibraryError("This is not a device preset. Nothing was saved.")
    if type(preset.get("formatVersion")) is not int or preset["formatVersion"] != PresetVersion:
        raise LibraryError("This preset has the format version %s. The Pi knows version %d." % (
            Short(preset.get("formatVersion")), PresetVersion))
    CheckName(preset.get("name"))
    if not S.IsCount(preset.get("revision")):
        raise LibraryError("A preset's revision must be a whole number from 1.")
    if Depth(preset) > MaxDepth:
        raise LibraryError("This preset has too many groups inside each other. Nothing was saved.")
    try:
        size = len(Text(preset))
    except ValueError:
        raise LibraryError("This preset has a number that is not a number. Nothing was saved.")
    if size > MaxPreset:
        raise LibraryError("This preset is too large: %d kB, and the limit is %d kB. Nothing was saved." % (
            size // 1000 + 1, MaxPreset // 1000))
    return preset


class PresetFile(L.MaskLibrary):
    """The mask library's way to write, with its lock, its order (history first) and its change numbers, on another file. Its
    methods for masks and designs have no meaning here."""

    def __init__(self, folder):
        S.CheckFolder(folder)
        self.Folder = os.path.abspath(folder)
        self.File, self.History = os.path.join(self.Folder, FileName), os.path.join(self.Folder, HistoryName)
        with Worded(), L.Lock(self.File + ".lock"):
            self.Seen, self.Data = self._Stamp(), self._Read()
            self._MarkUnfinished(self.Data)

    def Change(self, change, events, by="person", expect=None):
        self.Seen = False                                    # after an error, read it again
        with Worded():
            super().Change(change, events, by, expect)
        self.Seen = self._Stamp()

    def _NoMasks(self, *_, **__):
        raise TypeError("A file of presets holds no masks and no designs.")

    Save = Update = Designs = Revisions = Number = Design = Masks = Mask = _SetState = _Copy = _NoMasks

    def _Stamp(self):
        try:
            s = os.stat(self.File)
            return s.st_mtime_ns, s.st_size, s.st_ino
        except FileNotFoundError:
            return None

    def Refresh(self):
        """Read the file again if it is another one than before: a person may have restored it. Needs no lock, because the file is
        always replaced in one step."""
        stamp = self._Stamp()
        if stamp != self.Seen:
            self.Data = self._Read()
            self.Seen = stamp

    @staticmethod
    def _Empty():
        return {"Format": Format, "FormatVersion": FormatVersion, "Change": 0, "Presets": []}

    def _Read(self):
        if not os.path.exists(self.File):
            if os.path.exists(self.History) and os.path.getsize(self.History):
                raise LibraryError("The file of the presets is missing, but its history is there: %s. Nothing was changed. Restore it "
                                   "from its backup." % self.File)
            return self._Empty()
        damaged = LibraryError("The file of the presets is damaged: %s. Nothing was changed. Restore it from its backup." % self.File)
        try:
            with open(self.File, encoding="utf-8") as f:
                data = json.load(f)
        except (ValueError, RecursionError):
            raise damaged
        if not isinstance(data, dict):
            raise damaged
        if data.get("Format") != Format or data.get("FormatVersion") != FormatVersion:
            raise LibraryError("The file of the presets has a format that this bridge does not know (version %s)." % Short(
                data.get("FormatVersion")))
        if type(data.get("Change")) is not int or not isinstance(data.get("Presets"), list) or not all(map(IsEntry, data["Presets"])):
            raise damaged
        return data


class Worded:
    """The texts of mask_library.py, in the words for presets."""
    Words = (("The library has changed", "The presets have changed"), ("The library file", "The file of the presets"),
             ("the mask library", "the device presets"))

    def __enter__(self):
        return self

    def __exit__(self, kind, error, _):
        if kind is LibraryError:
            text = str(error)
            for old, new in self.Words:
                text = text.replace(old, new)
            if text != str(error):
                raise LibraryError(text) from error


def IsEntry(p):
    """One name with all its revisions, which run from 1 without a gap."""
    if not isinstance(p, dict) or not isinstance(p.get("Name"), str) or not isinstance(p.get("Hidden"), bool):
        return False
    revisions = p.get("Revisions")
    return isinstance(revisions, list) and bool(revisions) and all(
        isinstance(r, dict) and r.get("Revision") == k + 1 and isinstance(r.get("Preset"), dict) for k, r in enumerate(revisions))


def Find(data, name):
    CheckName(name)
    return next((p for p in data["Presets"] if Key(p["Name"]) == Key(name)), None)


class PresetService:
    def __init__(self, folder, serveDir=None, onChange=None):
        """serveDir: the folder that the bridge gives out over HTTP. onChange(state): called after every change."""
        S.CheckFolder(folder, serveDir)
        self.File, self.OnChange = PresetFile(folder), onChange
        self.Told = self.File.Data["Change"]

    def _Tell(self):
        if self.File.Data["Change"] != self.Told:
            self.Told = self.File.Data["Change"]
            if self.OnChange:
                try:
                    self.OnChange(self.State())
                except Exception:                            # the change is on disk; a page that did not hear of it can ask
                    traceback.print_exc()

    def State(self):
        """The newest revision of every preset, hidden ones too. An older one is read with "revision"."""
        return {"Change": self.File.Data["Change"], "Presets": [
            dict(p["Revisions"][-1], Name=p["Name"], Hidden=p["Hidden"]) for p in self.File.Data["Presets"]]}

    def Handle(self, message):
        """The answer to one message from a page. Never raises."""
        return S.Answer("presets", message, self._Handle)

    def _Handle(self, message):
        op = message.get("op")
        self.File.Refresh()
        self._Tell()
        data = self.File.Data
        if op == "get":
            return {"ok": True, "change": data["Change"], "state": self.State()}
        if op == "revision":
            return self._Revision(data, message)
        if op not in ("save", "hide", "show"):
            raise LibraryError("The presets do not know the request %s." % Short(op))
        changeId = S.ChangeId(message)
        preset = CheckPreset(message.get("preset")) if op == "save" else None
        known = Find(data, preset["name"] if preset else message.get("name"))
        if changeId and changeId in data.get("Received", []) or (       # sent again because the answer got lost
                preset and known and any(Text(r["Preset"]) == Text(preset) for r in known["Revisions"])):
            return dict({"ok": True, "change": data["Change"], "already": True}, **({"hidden": bool(known and known["Hidden"])} if preset else {}))
        change = message.get("change")
        if isinstance(change, bool) or change != data["Change"]:
            return {"error": "The presets have changed since you last saw them. Look at them again, then repeat what you wanted.",
                    "stale": True, "change": data["Change"], "state": self.State()}
        if preset:
            return self._Save(data, preset, known, changeId)
        return self._Hide(data, known, message, op == "hide", changeId)

    def _Revision(self, data, message):
        known, revision = Find(data, message.get("name")), message.get("revision")
        if known is None:
            raise LibraryError("There is no preset %s." % Short(message.get("name")))
        if not S.IsCount(revision) or revision > len(known["Revisions"]):
            raise LibraryError("The preset %s has no revision %s. The newest is %d." % (known["Name"], Short(revision), len(known["Revisions"])))
        return {"ok": True, "change": data["Change"], "revision": dict(known["Revisions"][revision - 1], Name=known["Name"], Hidden=known["Hidden"])}

    def _Edit(self, data, changeId, change):
        def Do(d):
            events = change(d)
            if changeId:
                d.setdefault("Received", []).append(changeId)
            return events
        self.File.Change(Do, None, "person", data["Change"])
        self._Tell()

    def _Save(self, data, preset, known, changeId):
        name, revision = preset["name"], preset["revision"]
        newest = len(known["Revisions"]) if known else 0
        if known and revision <= newest:
            raise LibraryError("The Pi already has %s up to revision %d, and a saved revision never changes%s. The next one is %d." % (
                known["Name"], newest, "; it is hidden" if known["Hidden"] else "", newest + 1))
        if revision != newest + 1:
            raise LibraryError("The Pi has %s, so the next one is revision %d." % (
                "%s up to revision %d" % (known["Name"], newest) if known else "no preset %s" % name, newest + 1))
        if known and Spelled(known["Name"]) != Spelled(name):
            raise LibraryError("The Pi writes this name %s. Use the same letters." % known["Name"])
        if self.File.Seen and self.File.Seen[1] + len(Text(preset)) > MaxFile:
            raise LibraryError("The Pi has no room for more presets: their file may have %d MB. Nothing was saved." % (MaxFile // 10 ** 6))

        def Add(d):
            entry = Find(d, name)
            if entry is None:
                entry = {"Name": name, "Hidden": False, "Revisions": []}
                d["Presets"].append(entry)
            entry["Revisions"].append({"Revision": revision, "Saved": L.Now(), "Preset": preset})
            return [S.Event("preset saved", None, Name=name, Revision=revision)]
        self._Edit(data, changeId, Add)
        return {"ok": True, "change": self.File.Data["Change"], "hidden": bool(known and known["Hidden"])}

    def _Hide(self, data, known, message, hidden, changeId):
        if known is None:
            raise LibraryError("There is no preset %s." % Short(message.get("name")))
        if known["Hidden"] == hidden:
            return {"ok": True, "change": data["Change"], "already": True}

        def Set(d):
            Find(d, known["Name"])["Hidden"] = hidden
            return [S.Event("preset hidden" if hidden else "preset shown", None, Name=known["Name"])]
        self._Edit(data, changeId, Set)
        return {"ok": True, "change": self.File.Data["Change"]}
