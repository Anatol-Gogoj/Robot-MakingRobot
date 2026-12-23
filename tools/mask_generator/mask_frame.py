# The mask frame as an input with a version (issue 565): everything of a mask but its openings. A frame file is JSON; the
# repo's is frame_x1_concept.json, and a lab PC may use its own from outside the repo. README.md, "The frame file", lists
# the fields. The geometry itself comes from tools/build_filter_cartridge.py and tools/x1_tower_model.py; this file only
# says which mask, with which settings, and what must be true of it. Standard library only.

import json
import os

Format, FormatVersion = "rmr-mask-frame", 1
Here = os.path.dirname(os.path.abspath(__file__))
RepoFrame = os.path.join(Here, "frame_x1_concept.json")
Bases = ("x1", "lobe", "step")
NeededFeatures = ("tabs", "pin notches", "fork holes")          # what the storage tower needs on every mask
Fields = {"Format", "FormatVersion", "Name", "Version", "About", "NotForPrint", "Base", "File", "Settings", "Storage", "Cuts",
          "Limits", "StorageFeatures", "Marks", "OlderVersions"}


class FrameError(RuntimeError):
    """Something wrong with the frame file; the text is written for the operator."""


def LoadFrame(path):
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
        if set(d["Marks"].get(box, {})) != {"X", "Y", "Width", "Height", "Gap", "Stroke", "Depth"}:
            raise FrameError("The mask frame's Marks need %s with X, Y, Width, Height, Gap, Stroke and Depth." % box)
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
    d["Recorded"] = None
    if os.path.exists(RecordPath(path)):
        try:
            with open(RecordPath(path), encoding="utf-8") as f:
                d["Recorded"] = json.load(f)
        except ValueError:
            raise FrameError("The mask frame's recorded checks are damaged: %s" % RecordPath(path))
        if d["Recorded"].get("Version") != d["Version"]:
            raise FrameError("The mask frame is version %s, but its checks were recorded for version %s. Run: mask_generator "
                             "--record-frame <frame file>" % (d["Version"], d["Recorded"].get("Version")))
    return d


def RecordPath(path):
    """The file the tool writes beside a frame file: its fingerprint and the text of today's checks on it."""
    return os.path.splitext(os.path.abspath(path))[0] + ".recorded.json"


def LimitsOf(frame):
    import stencil_checks
    return dict(stencil_checks.Limits, **frame.get("Limits", {}))


def StillFits(frame, name, version):
    """(True, False or None for not known, why) for a mask made on another frame version."""
    if (name, version) == (frame["Name"], frame["Version"]):
        return True, "the same frame"
    old = frame.get("OlderVersions", {}).get("%s/%s" % (name, version))
    if old is None:
        return None, "the frame file does not say"
    return bool(old["Fits"]), old.get("Why", "")
