# The mask library on this PC (issue 565): designs, masks and their history in one folder. pi_library.py exchanges them with
# the library on the Pi (issue 633). Everything else in the tool talks to the class MaskLibrary only. The format is described in
# README.md, "The library folder". The service on the Pi (issue 564) uses this same class, so: standard library only, Python
# 3.9 or later, Windows and Linux.

import datetime
import json
import os
import re
import shutil
import time
import uuid

Format, FormatVersion = "rmr-mask-library", 1
States = ("designed", "printed", "void", "retired")
Places = (None, "library", "fork", "head", "out")          # where a mask is; only the machine's library (issue 564) sets it
Gone = ("void", "retired")
NameRule = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,23}")

# H. M. Damm's table (2004): the check digit of the lab's sample IDs. It catches every single wrong digit and every swap of
# two neighbors. The digits of an ID with its check digit run back to 0.
DammTable = ("0317598642", "7092154863", "4206871359", "1750983426", "6123045978",
             "3674209581", "5869720134", "8945362017", "9438617205", "2581436790")


class LibraryError(RuntimeError):
    """Something about the library that the operator must know; the text is written for them."""


def DammDigit(digits):
    d = 0
    for c in digits:
        d = int(DammTable[d][int(c)])
    return d


def ParseId(text):
    """(ID as stored, "") or ("", what is wrong). Takes it typed with or without hyphens, or scanned as a link."""
    t = str(text).strip().rsplit("/", 1)[-1]
    m = re.fullmatch(r"([0-9]{8})-?([0-9]{3})-?([0-9])", t)
    if not m:
        return "", "An ID looks like 20261022-007-5: the day, a counter and a check digit."
    day, counter, check = m.groups()
    try:
        datetime.datetime.strptime(day, "%Y%m%d")
    except ValueError:
        return "", "The first eight digits must be a date, year first."
    if counter == "000":
        return "", "The counter in the middle starts at 001."
    if DammDigit(day + counter + check):
        return "", "The check digit does not fit: one of the digits is mistyped."
    return "%s-%s-%s" % (day, counter, check), ""


def Now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def InGit(path):
    """The git checkout that holds path, or None."""
    p = os.path.realpath(path)
    while True:
        if os.path.exists(os.path.join(p, ".git")):
            return p
        up = os.path.dirname(p)
        if up == p:
            return None
        p = up


class Lock:
    """One writer at a time. The system frees the lock when the program ends, however it ends."""

    def __init__(self, path):
        self.Path = path

    def __enter__(self):
        self.File = open(self.Path, "a+b")
        end = time.time() + 10
        while True:
            try:
                self.File.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(self.File.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.File, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except OSError:
                if time.time() > end:
                    self.File.close()
                    raise LibraryError("Another program is writing to the mask library. Try again in a moment.")
                time.sleep(0.1)

    def __exit__(self, *_):
        if os.name == "nt":
            import msvcrt
            self.File.seek(0)
            msvcrt.locking(self.File.fileno(), msvcrt.LK_UNLCK, 1)
        self.File.close()


class MaskLibrary:
    def __init__(self, folder):
        self.Folder = os.path.abspath(folder)
        repo = InGit(self.Folder)
        if repo:
            raise LibraryError("The library folder lies inside a git checkout (%s). Real designs must stay out of the "
                               "repository. Choose another folder." % repo)
        os.makedirs(self.Folder, exist_ok=True)
        self.File = os.path.join(self.Folder, "library.json")
        self.History = os.path.join(self.Folder, "history.jsonl")
        with Lock(self.File + ".lock"):
            self.Data = self._Read()
            self._MarkUnfinished(self.Data)

    # ---- reading
    @staticmethod
    def _Empty():
        return {"Format": Format, "FormatVersion": FormatVersion, "Change": 0, "Designs": [], "Masks": [], "Slots": []}

    def _Read(self):
        if not os.path.exists(self.File):
            if os.path.exists(self.History) and os.path.getsize(self.History):
                raise LibraryError("The library file is missing, but its history is there: %s. Nothing was changed. Restore it from "
                                   "its backup." % self.File)
            return self._Empty()
        try:
            with open(self.File, encoding="utf-8") as f:
                data = json.load(f)
        except ValueError:
            raise LibraryError("The library file is damaged: %s. Nothing was changed. Restore it from its backup." % self.File)
        if not isinstance(data, dict) or data.get("Format") != Format or data.get("FormatVersion") != FormatVersion:
            raise LibraryError("The library file has a format this tool does not know (version %s). Use the newer tool." % (
                data.get("FormatVersion") if isinstance(data, dict) else "none"))
        if type(data.get("Change")) is not int or not all(isinstance(data.get(k), list) for k in ("Designs", "Masks", "Slots")):
            raise LibraryError("The library file is damaged: %s. Nothing was changed. Restore it from its backup." % self.File)
        return data

    def _MarkUnfinished(self, data):
        """A history line above the library's last change was written before a crash: say so in the history, before a later
        change hides it. The line that says so has no number of its own, or it would look unfinished itself."""
        if not os.path.exists(self.History):
            return
        with open(self.History, encoding="utf-8", errors="replace") as f:
            text = f.read()
        late, marked = set(), set()
        for line in text.splitlines():
            try:
                h = json.loads(line)
                if h.get("What") == "Unfinished":
                    marked.add((h["Detail"]["Change"], h["Detail"]["Time"]))
                elif h["Change"] > data["Change"]:
                    late.add((h["Change"], h["Time"]))
            except (ValueError, KeyError, TypeError):
                continue                             # a line cut off by the crash itself
        if text and not text.endswith("\n"):
            self._Append("\n")
        for change, at in sorted(late - marked):
            self._Append(json.dumps({"ChangeId": str(uuid.uuid4()), "Time": Now(), "By": "machine", "What": "Unfinished",
                                     "Id": None, "Detail": {"Change": change, "Time": at}}) + "\n")

    def _LastNumber(self, data):
        """The highest change number in the library or its history, so that a number is never used twice."""
        last = data["Change"]
        if os.path.exists(self.History):
            with open(self.History, encoding="utf-8", errors="replace") as f:
                for line in f:
                    try:
                        last = max(last, int(json.loads(line).get("Change", 0)))
                    except (ValueError, TypeError, AttributeError):
                        continue
        return last

    def _Append(self, text):
        with open(self.History, "a", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())

    def Designs(self, polarity=None):
        return [d for d in self.Data["Designs"] if polarity in (None, d["Polarity"])]

    def Revisions(self, design):
        return sorted((d for d in self.Data["Designs"] if d["Design"].lower() == design.lower()), key=lambda d: d["Revision"])

    def Number(self, design):
        """The design's number, which is short enough to print on the mask: its own, or the next free one."""
        own = self.Revisions(design)
        return own[0]["Number"] if own else 1 + max([d["Number"] for d in self.Data["Designs"]], default=0)

    def Design(self, design, revision):
        return next((d for d in self.Revisions(design) if d["Revision"] == revision), None)

    def Masks(self, design=None, revision=None):
        return [m for m in self.Data["Masks"] if (design is None or m["Design"].lower() == design.lower())
                and (revision is None or m["Revision"] == revision)]

    def Mask(self, maskId):
        return next((m for m in self.Data["Masks"] if m["Id"] == maskId), None)

    def Path(self, relative):
        return os.path.join(self.Folder, *relative.split("/"))

    # ---- writing
    def _Write(self, data):
        """Replace library.json in one step."""
        temp = self.File + ".new"
        with open(temp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=1, ensure_ascii=True)
            f.flush()
            os.fsync(f.fileno())
        for k in range(20):
            try:
                os.replace(temp, self.File)
                break
            except PermissionError:                      # a virus scanner or a viewer holds the file for a moment
                if k == 19:
                    raise LibraryError("The library file cannot be replaced. Close programs that have it open: %s" % self.File)
                time.sleep(0.1)
        self._SyncFolder(self.Folder)

    @staticmethod
    def _SyncFolder(folder):
        """On Linux the entries of a folder need their own flush."""
        if os.name != "nt":
            fd = os.open(folder, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)

    def Change(self, change, events, by="person", expect=None):
        """The general change: run change(data) on the library as it is on disk now, log the events and replace the file, all
        under the lock. events: [{"What": ..., "Id": ID or None, "Detail": {...}}], or None when change(data) returns them. No
        events means that there was nothing to change, and nothing is written. expect: the Change number the caller worked
        from; the change is refused when the library has moved on. An error in change(data) leaves everything as it was."""
        with Lock(self.File + ".lock"):
            data = self._Read()
            if expect is not None and data["Change"] != expect:
                raise LibraryError("The library has changed meanwhile (change %d, expected %d). Start again." % (data["Change"], expect))
            made = change(data)
            events = made if events is None else events
            if events:
                self._MarkUnfinished(data)
                number = self._LastNumber(data) + 1
                if not os.path.exists(self.File):        # so that a history never stands alone, unless the library was lost
                    self._Write(self._Empty())
                data["Change"], at = number, Now()
                self._Append("".join(json.dumps(dict({"Change": number, "ChangeId": str(uuid.uuid4()), "Time": at, "By": by}, **e),
                                                ensure_ascii=True) + "\n" for e in events))
                self._Write(data)
            self.Data = data if events else self._Read()

    def Save(self, designs, masks, voids=(), by="person", expect=None, more=None):
        """Enter one run in one change. designs and masks are records from NewDesign and NewMask, each with the files to
        copy: {"Record": ..., "Files": {record field: source path}}. voids: (ID, state, note) for masks this run replaces.
        Entries that are already in the library (same EntryId) are left alone, also in the history. more(data): what else
        belongs to the same change; it runs on the data with the entries in it, before anything is written, and returns its
        events. by and expect: see Change."""
        def Enter(data):
            events, copies = [], []
            known = {r["EntryId"] for r in data["Designs"] + data["Masks"]}
            for item in designs:
                r = item["Record"]
                if r["EntryId"] in known:
                    continue
                same = [d for d in data["Designs"] if d["Design"].lower() == r["Design"].lower()]
                if not re.search(r"-%s[0-9]*$" % r["Polarity"], r["Design"], re.I):
                    raise LibraryError("The name %s does not end in its polarity, %s." % (r["Design"], r["Polarity"]))
                if any(d["Polarity"] != r["Polarity"] for d in same):
                    raise LibraryError("%s is the name of a stencil of the other polarity." % r["Design"])
                if r["Revision"] != 1 + max([d["Revision"] for d in same], default=0):
                    raise LibraryError("%s revision %d is not the next one: somebody else saved to the library meanwhile. "
                                       "Start again." % (r["Design"], r["Revision"]))
                if any(d["Number"] == r["Number"] and d["Design"].lower() != r["Design"].lower() for d in data["Designs"]) or any(
                        d["Number"] != r["Number"] for d in same):
                    raise LibraryError("Design number %d is taken: somebody else saved to the library meanwhile. Start again." %
                                       r["Number"])
                copies.append((item, "designs/%s/r%d" % (r["Design"], r["Revision"])))
                data["Designs"].append(r)
                events.append({"What": "design added", "Id": None, "Detail": {"Design": r["Design"], "Revision": r["Revision"]}})
            for item in masks:
                r = item["Record"]
                if r["EntryId"] in known:
                    continue
                if any(m["Id"] == r["Id"] for m in data["Masks"]):
                    raise LibraryError("ID %s is already used in the library." % r["Id"])
                if not any(d["Design"] == r["Design"] and d["Revision"] == r["Revision"] for d in data["Designs"]):
                    raise LibraryError("The library has no %s revision %d." % (r["Design"], r["Revision"]))
                copies.append((item, "masks/%s" % r["Id"]))
                data["Masks"].append(r)
                events.append({"What": "mask added", "Id": r["Id"], "Detail": {"Design": r["Design"], "Revision": r["Revision"]}})
            for maskId, state, note in voids:
                if self._SetState(data, maskId, state, note):
                    events.append({"What": "mask " + state, "Id": maskId, "Detail": {"Note": note}})
            events += (more(data) or []) if more else []
            for item, folder in copies:                    # only when nothing was refused
                self._Copy(item, folder)
            return events

        self.Change(Enter, None, by, expect)

    def Update(self, kind, key, fields, what, detail=None, by="person", expect=None):
        """Change fields of one record, as one change with one history line. kind "mask" with key an ID, or "design" with key
        (design, revision). What a saved revision is never changes: of a design, only SentToPi and fields this class does not
        know can be set. Returns the record."""
        fixed = set(DesignFields) - {"SentToPi"} if kind == "design" else {"EntryId", "Id", "Design", "Revision", "Polarity",
                                                                       "FrameName", "FrameVersion", "Created"}
        odd = sorted(fixed & set(fields))
        if odd:
            raise LibraryError("These fields of a %s never change: %s." % (kind, ", ".join(odd)))
        found = []

        def Set(data):
            if kind == "design":
                r = next((d for d in data["Designs"] if d["Design"].lower() == key[0].lower() and d["Revision"] == key[1]), None)
            else:
                r = next((m for m in data["Masks"] if m["Id"] == key), None)
            if r is None:
                raise LibraryError("The library has no %s %s." % (kind, key if kind == "mask" else "%s r%d" % tuple(key)))
            rest = dict(fields)
            if kind == "mask" and "State" in rest:
                self._SetState(data, key, rest.pop("State"), rest.pop("Note", ""))
            r.update(rest)
            found[:] = [r]

        event = {"What": what, "Id": key if kind == "mask" else None, "Detail": dict(detail or {})}
        if kind == "design":
            event["Detail"].update(Design=key[0], Revision=key[1])
        self.Change(Set, [event], by, expect)
        return found[0]

    def _Copy(self, item, folder):
        target = self.Path(folder)
        os.makedirs(target, exist_ok=True)
        for field, source in item["Files"].items():
            name = item.get("Names", {}).get(field) or os.path.basename(source)
            with open(source, "rb") as f, open(os.path.join(target, name), "wb") as g:
                shutil.copyfileobj(f, g)
                g.flush()
                os.fsync(g.fileno())                       # on the disk before library.json names it
            item["Record"][field] = folder + "/" + name
        for path in (target, os.path.dirname(target), os.path.dirname(os.path.dirname(target))):
            self._SyncFolder(path)

    @staticmethod
    def _SetState(data, maskId, state, note):
        """True when this changed something."""
        if state not in States:
            raise LibraryError("There is no mask state called %s." % state)
        m = next((m for m in data["Masks"] if m["Id"] == maskId), None)
        if m is None:
            raise LibraryError("The library has no mask %s." % maskId)
        if m["State"] in Gone and state != m["State"]:
            raise LibraryError("Mask %s is %s and stays so." % (maskId, m["State"]))
        before = m["State"], m["Note"]
        m["State"] = state                                 # Place and Slot stay: a broken mask can still lie in its slot
        if note:
            m["Note"] = note
        return (m["State"], m["Note"]) != before


DesignFields = ("EntryId", "Design", "Number", "Revision", "Polarity", "Outlines", "Marks", "Contacts", "Shift", "MadeWith",
                "Drawing", "Dxf", "DxfSha256", "Preview", "ToolVersion", "Created", "SentToPi")


def NewDesign(design, number, revision, polarity, outlines, marks, shift, madeWith, dxfHash, toolVersion):
    """outlines None: a mask that was made without this tool. Its design has no drawing in the library, so nothing is compared
    with it."""
    return {"EntryId": str(uuid.uuid4()), "Design": design, "Number": number, "Revision": revision, "Polarity": polarity,
            "Outlines": None if outlines is None else Rounded(outlines), "Marks": Rounded(marks or []), "Contacts": [],
            "Shift": None if shift is None else [round(float(v), 4) + 0.0 for v in shift], "MadeWith": madeWith, "Drawing": None,
            "Dxf": None, "DxfSha256": dxfHash, "Preview": None, "ToolVersion": toolVersion, "Created": Now(), "SentToPi": None}


def NewMask(maskId, design, revision, polarity, frameName, frameVersion, toolVersion, note=""):
    return {"EntryId": str(uuid.uuid4()), "Id": maskId, "Design": design, "Revision": revision, "Polarity": polarity,
            "FrameName": frameName, "FrameVersion": frameVersion, "State": "designed", "Place": None, "Slot": None,
            "Note": note,
            "CarrierId": None, "InsertId": None, "ToolVersion": toolVersion, "Created": Now(), "SentToPi": None}


def Rounded(outlines):
    return [[[round(float(v), 6) + 0.0 for v in row] for row in o] for o in outlines]
