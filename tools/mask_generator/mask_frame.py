# The mask frame as an input with a version (issue 565): everything of a mask but its openings. A frame file is JSON; the
# repo's is frame_x1_concept.json, and a lab PC may use its own from outside the repo. README.md, "The frame file", lists
# the fields. The geometry itself comes from tools/build_filter_cartridge.py and tools/x1_tower_model.py; this file only
# says which mask, with which settings, and what must be true of it. Standard library only.

import hashlib
import json
import os

Format, FormatVersion = "rmr-mask-frame", 1
Here = os.path.dirname(os.path.abspath(__file__))
RepoFrame = os.path.join(Here, "frame_x1_concept.json")
Bases = ("x1", "lobe", "step")
NeededFeatures = ("tabs", "pin notches", "fork holes")          # what the storage tower needs on every mask
MarkFields = ("X", "Y", "Width", "Height", "LetterWidth", "LetterHeight", "GapX", "GapY", "Stroke", "Depth")
Fields = {"Format", "FormatVersion", "Name", "Version", "About", "NotForPrint", "Base", "File", "Settings", "Storage", "Cuts",
          "Limits", "StorageFeatures", "Marks", "OlderVersions", "Recorded"}       # Recorded: only in the copy kept with a mask


class FrameError(RuntimeError):
    """Something wrong with the frame file; the text is written for the operator."""


def LoadFrame(path, recorded=True):
    """The frame file's fields, checked. recorded False: do not look at the recorded checks, to make them again."""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except OSError:
        raise FrameError("The mask frame file cannot be read: %s" % path)
    except ValueError as e:
        raise FrameError("The mask frame file is not valid JSON (%s): %s" % (e, path))
    if not isinstance(d, dict) or d.get("Format") != Format or d.get("FormatVersion") != FormatVersion:
        raise FrameError("This is not a mask frame file of format %s, version %d: %s" % (Format, FormatVersion, path))
    unknown = sorted(set(d) - Fields)
    if unknown:
        raise FrameError("The mask frame file has fields this tool does not know: %s" % ", ".join(unknown))
    for k in ("Name", "Version", "Base", "StorageFeatures", "Marks"):
        if not d.get(k):
            raise FrameError("The mask frame file has no %s: %s" % (k, path))
    if d["Base"] not in Bases:
        raise FrameError("The mask frame's Base must be one of %s." % ", ".join(Bases))
    missing = [n for n in NeededFeatures if not any(f.get("What") == n for f in d["StorageFeatures"])]
    if missing:
        raise FrameError("The mask frame lacks storage features the machine needs: %s." % ", ".join(missing))
    for box in ("Polarity", "Design"):
        if set(d["Marks"].get(box, {})) != set(MarkFields):
            raise FrameError("The mask frame's Marks need %s with exactly %s." % (box, ", ".join(MarkFields)))
    if not all(isinstance(d["Marks"].get(k), (int, float)) for k in ("MinUnder", "MinToEdge")):
        raise FrameError("The mask frame's Marks need MinUnder and MinToEdge.")
    if not isinstance(d["Version"], str) or not isinstance(d["Name"], str):
        raise FrameError("The mask frame's Name and Version must be text.")
    if d["Base"] == "step":
        if not d.get("File"):
            raise FrameError("A mask frame with Base step needs File, the frame's STEP file.")
        d["File"] = os.path.join(os.path.dirname(os.path.abspath(path)), d["File"])
    import stencil_checks
    odd = sorted(set(d.get("Limits", {})) - set(stencil_checks.Limits))
    if odd:
        raise FrameError("The mask frame file sets limits this tool does not have: %s" % ", ".join(odd))
    d["Path"] = os.path.abspath(path)
    d["Recorded"] = d.get("Recorded") if recorded else None
    if recorded and os.path.exists(RecordPath(path)):
        try:
            with open(RecordPath(path), encoding="utf-8") as f:
                d["Recorded"] = json.load(f)
        except ValueError:
            raise FrameError("The mask frame's recorded checks are damaged: %s" % RecordPath(path))
    if d["Recorded"]:
        if d["Recorded"].get("Version") != d["Version"]:
            raise FrameError("The mask frame is version %s, but its checks were recorded for version %s. Run: mask_generator "
                             "--record-frame <frame file>" % (d["Version"], d["Recorded"].get("Version")))
        if d["Recorded"].get("Fields") != FieldsHash(d):
            raise FrameError("The mask frame file has changed since its checks were recorded, but its version is still %s. "
                             "Whoever changed it must raise Version and run: mask_generator --record-frame <frame file>" % d["Version"])
    return d


def FieldsHash(frame):
    """One number for everything in the frame file that makes a mask what it is, the frame's STEP file included."""
    d = {k: v for k, v in frame.items() if k in Fields - {"Recorded", "About", "NotForPrint", "OlderVersions", "File"}}
    if frame["Base"] == "step":
        try:
            with open(frame["File"], "rb") as f:
                d["File"] = hashlib.sha256(f.read()).hexdigest()
        except OSError:
            raise FrameError("The mask frame's STEP file cannot be read: %s" % frame["File"])
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def RecordPath(path):
    """The file the tool writes beside a frame file: its fingerprint and the text of today's checks on it."""
    return os.path.splitext(os.path.abspath(path))[0] + ".recorded.json"


def LimitsOf(frame):
    import stencil_checks
    return dict(stencil_checks.Limits, **frame.get("Limits", {}))


def TextProblem(box, lines):
    """Why lines of text do not fit in a box of the frame's Marks, or "". The letters have one size and are never made smaller."""
    rows, w, h = len(lines), box["LetterWidth"], box["LetterHeight"]
    if rows * h + (rows - 1) * box["GapY"] > box["Height"] + 1e-6:
        return "%d lines do not fit in their place on the mask frame" % rows
    long = [t for t in lines if len(t) * w + (len(t) - 1) * box["GapX"] > box["Width"] + 1e-6]
    return "%s is too long for its place on the mask frame" % long[0] if long else ""


def StillFits(frame, name, version):
    """(True, False or None for not known, why) for a mask made on another frame version."""
    if (name, version) == (frame["Name"], frame["Version"]):
        return True, "the same frame"
    old = frame.get("OlderVersions", {}).get("%s/%s" % (name, version))
    if old is None:
        return None, "the frame file does not say"
    return bool(old["Fits"]), old.get("Why", "")
