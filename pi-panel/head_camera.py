#!/usr/bin/env python3
"""The reader for the head camera (issue 592): a mask's tag, the way the mask lies, and a check of its stencil, all from pictures.

It takes pictures from a camera object or from saved files. It sends no G-code, moves nothing and decides nothing about a
mask: mask_service.py (issue 564) decides what a tag means. The light is a function that the caller gives. No real camera,
tag, tape or light has been tried yet. docs/sensors/HEAD_CAMERA.md describes the results, the settings and the limits.

    python3 pi-panel/head_camera.py --settings <file> <picture> [<picture> ...]      read the tag in saved pictures

Needs the packages in pi-panel/requirements-camera.txt. Python 3.10 or later, Windows and Linux.
"""

import argparse
import collections
import json
import math
import sys
import threading
import time

import cv2
import numpy as np
import zxingcpp

SettingsFormat, SettingsVersion = "rmr-head-camera-settings", 1
Example = "pi-panel/head_camera_settings.example.json"

TagSizes = (1, 2, 3)            # the picture is read at full, half and a third of its size: a blurred code often reads smaller
CodeVersion = "16x16"           # the lab's tag

Grid = 0.04                     # mm, one cell of the map in the mask's axes on which pictures are compared
Step = 0.1                      # mm between two measured points on an opening's edge
Search = 0.8                    # mm to each side in which an edge is looked for, once the picture is lined up
CornerSkip = 0.3                # mm next to a corner where an edge cannot be measured across, on a short edge a quarter of it
Coarse = 4                      # the first lining up uses a picture this many times smaller
SamePose = 1.0                  # mm between the head's places for two pictures to show the same view
NarrowEdge = 0.2                # mm that must be measured of an edge. At a shorter one only the pictures are compared
Loose = 0.5                     # 1/mm, how well the other edges must fix the mask's place to judge one edge by them


class NoPicture(Exception):
    """There is no usable picture. The text says why. It says nothing about the mask."""


# Kind: "tag" (Text is what the code says, Angle is where the label ear points, in degrees), "no tag" (a good picture, but no
# tag can be read in it) or "no picture" (says nothing about the mask). For the last two, Text says why. Place: the tag's
# center on the mask in mm, if the mask lay where the settings say. The first four fields are those of Read in
# mask_service.py; Typed is always False here.
Read = collections.namedtuple("Read", "Kind Text Angle Typed Place", defaults=("", None, False, None))

# Kind: "hold", "log" (small findings only), "nothing seen", "not compared" (the pictures do not show this stencil, or cannot
# be compared: nobody has checked it) or "no picture" (says nothing about the mask). Text: one or two sentences for the
# operator. Findings: a list of {"What": "debris" or "edge", "Level": "hold" or "log", "Size" in mm, "At": [x, y] on the mask,
# "Against": "reference" or "design"}. Checked: the part of the stencil that was checked, 0 to 1. NotChecked: a list of
# {"What": "area" (outside the pictures, or no clean picture of the same view) or "edge as a whole",
# "Box": [x0, y0, x1, y1]}. Shift and Turn: how the mask lay, in mm and degrees on the mask's axes.
Stencil = collections.namedtuple("Stencil", "Kind Text Findings Checked NotChecked Shift Turn", defaults=([], 0.0, [], None, None))

Shot = collections.namedtuple("Shot", "Picture Head")           # Head: [X, Y] of the head axis on the machine, in mm


# ---------------------------------------------------------------- settings
class Settings:
    """What belongs to the machine and is measured there. Every field of the example must be there."""
    Positive = ("MmPerPixel", "CodeSize", "CodeSizeTolerance", "Timeout", "MinSpread", "DebrisLog", "DebrisHold", "EdgeLog",
                "EdgeHold", "EdgeRun", "EdgeBand", "MinContrast", "MinLikeness", "MinLevels", "MaxShift", "MaxTurn")
    Numbers = ("PictureTurn", "MaskAngle", "CodeToEar", "Exposure", "Gain", "MinBright", "MaxOverexposed")
    Pairs = ("PictureSize", "OpticalCenter", "CameraOffset", "MaskCenter")
    Counts = ("TagPictures",)

    def __init__(self, values):
        def Need(good, text):
            if not good:
                raise ValueError("The head camera's settings are wrong: %s." % text)
        Need(isinstance(values, dict) and values.get("Format") == SettingsFormat and values.get("FormatVersion") == SettingsVersion,
             "they are not of the format %s, version %d" % (SettingsFormat, SettingsVersion))
        for name in self.Positive + self.Numbers:
            Need(IsNumber(values.get(name)), "%s must be a number" % name)
        for name in self.Positive:
            Need(values[name] > 0, "%s must be above 0" % name)
        for name in self.Pairs:
            v = values.get(name)
            Need(isinstance(v, list) and len(v) == 2 and all(IsNumber(n) for n in v), "%s must be two numbers" % name)
        for name in self.Counts + ("DropFrames",):
            Need(isinstance(values.get(name), int) and not isinstance(values[name], bool) and values[name] >= (name in self.Counts),
                 "%s must be a whole number" % name)
        Need(isinstance(values.get("OpeningsDark"), bool), "OpeningsDark must be true or false")
        Need(all(isinstance(n, int) and n >= 100 for n in values["PictureSize"]), "PictureSize must be two whole numbers of pixels")
        Need(0 <= values["MaxOverexposed"] < 1, "MaxOverexposed is a part of the picture, 0 to below 1")
        Need(values["MinContrast"] < 0.5, "MinContrast must be below 0.5")
        Need(values["CodeSizeTolerance"] < 0.5, "CodeSizeTolerance must be below 0.5")
        Need(values["DebrisLog"] <= values["DebrisHold"], "DebrisLog must not be above DebrisHold")
        Need(values["EdgeLog"] <= values["EdgeHold"] < Search, "EdgeLog, EdgeHold and %.1f must rise in this order" % Search)
        Need(values["MaxTurn"] <= 10, "MaxTurn must not be above 10")
        for name in self.Positive + self.Numbers + self.Pairs + self.Counts + ("DropFrames", "OpeningsDark"):
            setattr(self, name, values[name])

    @classmethod
    def Load(cls, path):
        try:
            with open(path, encoding="utf-8") as f:
                values = json.load(f)
        except (OSError, ValueError) as e:
            raise ValueError("The head camera's settings file cannot be read (%s). The example is %s." % (e, Example))
        return cls(values)


def IsNumber(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


# ---------------------------------------------------------------- where a pixel lies on the mask
def Turning(degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array([[c, -s], [s, c]])


def PictureAxes(settings):
    """The matrix from pixels (right, down) to mm in the plan: seen from above, x to the machine's right, y to its back."""
    return settings.MmPerPixel * Turning(settings.PictureTurn) @ np.diag([1.0, -1.0])


def ToMask(head, settings):
    """The 2 x 3 matrix from a pixel to the mask drawing's axes, for a picture taken with the head axis at head, if the mask
    lies exactly where the settings say. The machine's Y grows to the front and the drawing's y to the back. Only here is the
    one turned into the other."""
    camera = np.array(head, float) + settings.CameraOffset - settings.MaskCenter
    camera[1] = -camera[1]
    turn = Turning(270.0 - settings.MaskAngle)          # the drawing has the label ear at 270 degrees
    a = turn @ PictureAxes(settings)
    return np.column_stack([a, turn @ camera - a @ np.array(settings.OpticalCenter, float)])


def Chain(outer, inner):
    """The 2 x 3 matrix that does inner first, then outer."""
    return np.column_stack([outer[:, :2] @ inner[:, :2], outer[:, :2] @ inner[:, 2] + outer[:, 2]])


def Apply(matrix, points):
    return np.asarray(points, float) @ matrix[:, :2].T + matrix[:, 2]


# ---------------------------------------------------------------- is it a picture?
def LoadPicture(path):
    """A saved picture as gray levels. Raises NoPicture."""
    try:
        picture = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_GRAYSCALE)      # imread fails on some Windows paths
    except (OSError, cv2.error) as e:
        raise NoPicture("The file cannot be read: %s" % e)
    if picture is None:
        raise NoPicture("The file is not a picture: %s" % path)
    return picture


def CheckPicture(picture, settings):
    """The picture as gray levels, if something can be seen in it. Raises NoPicture."""
    width, height = settings.PictureSize
    if not isinstance(picture, np.ndarray) or picture.dtype != np.uint8 or picture.shape != (height, width):
        raise NoPicture("The camera gave something else than a gray picture of %d x %d." % (width, height))
    if np.percentile(picture[::4, ::4], 98) < settings.MinBright:
        raise NoPicture("The picture is black. Is the light on?")
    if (picture >= 250).mean() > settings.MaxOverexposed:
        raise NoPicture("The picture is overexposed.")
    if (picture.min(axis=1) == picture.max(axis=1)).mean() > 0.02:      # a real row always has some noise
        raise NoPicture("A part of the picture is missing.")
    small = cv2.resize(picture, None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_AREA).astype(np.float32)
    y, x = (n.ravel() for n in np.mgrid[:small.shape[0], :small.shape[1]])
    light = SurfaceAt(Surface(x, y, small.ravel(), small.shape), x, y, small.shape)     # noise and uneven light show nothing
    dark, bright = np.percentile(small.ravel() - light, (0.2, 99.8))
    if bright - dark < settings.MinSpread:
        raise NoPicture("The picture is one even gray. Is something in front of the lens?")
    return picture


# ---------------------------------------------------------------- the tag
def FindTag(picture, settings, head=None):
    """Read the tag in one picture. head: where the head axis was, for Place."""
    try:
        picture = CheckPicture(picture, settings)
    except NoPicture as e:
        return Read("no picture", str(e))
    found, wrong = [], ""
    for size in TagSizes:
        small = picture if size == 1 else cv2.resize(picture, None, fx=1 / size, fy=1 / size, interpolation=cv2.INTER_AREA)
        # A size does not stop the search. A code that reads differently at another size is not to be trusted.
        for code in zxingcpp.read_barcodes(small, formats=zxingcpp.BarcodeFormat.DataMatrix, try_invert=False, try_downscale=False,
                                           text_mode=zxingcpp.TextMode.Plain):
            if not code.valid:
                continue
            p = code.position
            corners = np.array([[c.x, c.y] for c in (p.top_left, p.top_right, p.bottom_right, p.bottom_left)], float)
            corners = corners * size + (size - 1) / 2
            sides = np.linalg.norm(corners - np.roll(corners, -1, axis=0), axis=1) * settings.MmPerPixel
            if (code.extra or {}).get("Version", CodeVersion) != CodeVersion:
                wrong = "The code in the picture is not of the lab's %s form." % CodeVersion
            elif np.abs(sides / settings.CodeSize - 1).max() > settings.CodeSizeTolerance:
                wrong = "The code in the picture is %.1f mm wide and not %.1f." % (sides.mean(), settings.CodeSize)
            else:
                found.append((code.text, corners))
    if not found:
        return Read("no tag", wrong or "No tag can be read in the picture.")
    text, corners = found[0]
    # Two tags, or one that reads in two ways: nobody may pick one of them, and no later picture may either.
    if any(t != text or np.abs(c - corners).max() * settings.MmPerPixel > 1.0 for t, c in found):
        return Read("no picture", "The picture shows more than one tag: %s." % ", ".join(sorted({t for t, _ in found})))
    up = PictureAxes(settings) @ ((corners[0] + corners[1]) - (corners[3] + corners[2]))
    angle = (math.degrees(math.atan2(up[1], up[0])) + settings.CodeToEar) % 360.0
    place = None if head is None else [round(float(v), 2) for v in Apply(ToMask(head, settings), corners.mean(axis=0))]
    return Read("tag", text, round(angle, 1) % 360.0, False, place)


# ---------------------------------------------------------------- the camera
class UsbCamera:
    """A UVC camera on Linux, through OpenCV: YUY2, fixed exposure and gain. Never tried with a real camera."""

    def __init__(self, device, settings):
        self.Device, self.Settings, self._Capture = device, settings, None

    def Open(self):
        width, height = self.Settings.PictureSize
        yuyv = cv2.VideoWriter_fourcc(*"YUYV")
        cap = self._Capture = cv2.VideoCapture(self.Device, cv2.CAP_V4L2)
        if not cap.isOpened():
            raise NoPicture("The camera %s does not open. Is it plugged in?" % self.Device)
        wanted = ((cv2.CAP_PROP_FOURCC, yuyv, "YUY2"), (cv2.CAP_PROP_FRAME_WIDTH, width, "the width"),
                  (cv2.CAP_PROP_FRAME_HEIGHT, height, "the height"), (cv2.CAP_PROP_CONVERT_RGB, 0, "raw pictures"),
                  (cv2.CAP_PROP_AUTO_EXPOSURE, 1, "manual exposure"),       # V4L2_EXPOSURE_MANUAL
                  (cv2.CAP_PROP_EXPOSURE, self.Settings.Exposure, "the exposure"), (cv2.CAP_PROP_GAIN, self.Settings.Gain, "the gain"))
        for prop, value, _ in wanted:
            cap.set(prop, value)
        for prop, value, name in wanted:                                    # a camera may ignore a setting without a word
            if abs(cap.get(prop) - value) > 0.5:
                raise NoPicture("The camera did not take %s." % name)

    def Frame(self):
        width, height = self.Settings.PictureSize
        good, frame = self._Capture.read()
        if not good or frame is None or frame.size != width * height * 2:
            raise NoPicture("The camera gave no frame.")
        return frame.reshape(height, width, 2)[:, :, 0].copy()              # YUY2: every first byte is the gray level

    def Close(self):
        if self._Capture is not None:
            self._Capture.release()
            self._Capture = None


class HeadCamera:
    """Takes pictures within a time limit. camera: an object with Open(), Frame() (waits for the next frame and returns its
    gray levels) and Close(). Each may raise or hang. light: a function that is called with True and False, or None."""

    def __init__(self, camera, settings, light=None):
        self.Camera, self.Settings, self.Light = camera, settings, light
        self.LightFault = ""                    # why the light could not be switched off, after the last picture
        self._Worker = None

    def Take(self):
        """One picture. Raises NoPicture, at the latest when the time is up."""
        if self._Worker is not None and self._Worker.is_alive():
            raise NoPicture("The camera still hangs from the last picture.")
        out, late = {}, threading.Event()
        self.LightFault = ""
        self._Worker = threading.Thread(target=self._Work, args=(out, late), daemon=True)
        self._Worker.start()
        self._Worker.join(self.Settings.Timeout)
        if self._Worker.is_alive():
            late.set()
            threading.Thread(target=self._LightOff, daemon=True).start()        # it may hang too
            raise NoPicture("The camera gave no picture within %g s." % self.Settings.Timeout)
        if "Why" in out:
            raise NoPicture(out["Why"])
        return CheckPicture(out["Picture"], self.Settings)

    def _Work(self, out, late):
        try:
            try:
                self.Camera.Open()
                if self.Light and not late.is_set():
                    self.Light(True)
                for _ in range(self.Settings.DropFrames + 1):   # the first ones are from before the light, or from a buffer
                    if late.is_set():                           # the light may have come on after the time was up
                        return
                    picture = self.Camera.Frame()
                out["Picture"] = picture
            finally:
                try:
                    self._LightOff()
                finally:
                    self.Camera.Close()
        except NoPicture as e:
            out["Why"] = str(e)
        except BaseException as e:  # noqa: BLE001  whatever a driver raises, it means that there is no picture
            out["Why"] = "The camera failed: %s" % (e or type(e).__name__)

    def _LightOff(self):
        if self.Light:
            self.LightFault = "The camera's light has not answered since it was switched off."
            try:
                self.Light(False)
                self.LightFault = ""
            except Exception as e:  # noqa: BLE001  a lamp that stays on spoils no picture
                self.LightFault = "The camera's light did not switch off: %s" % (e or type(e).__name__)

    def ReadTag(self, head=None):
        """Read the tag, with up to TagPictures pictures. "no tag" only if every one of them was a good picture."""
        read = None
        for _ in range(self.Settings.TagPictures):
            try:
                picture = self.Take()
            except NoPicture as e:
                return Read("no picture", str(e))
            read = FindTag(picture, self.Settings, head)
            if read.Kind != "no tag":
                return read
        return read


# ---------------------------------------------------------------- the stencil's drawing
class Drawing:
    """The openings of a design as they lie on the mask, and points on their edges."""

    def __init__(self, outlines, shift):
        self.Polygons, points, normals, edges, owners, starts, ends = [], [], [], [], [], [], []
        edge = 0
        for owner, outline in enumerate(outlines):
            poly = Flat(outline) + np.array(shift, float)
            x, y = poly[:, 0], poly[:, 1]
            if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0:
                poly = poly[::-1]
            self.Polygons.append(poly)
            along = np.roll(poly, -1, axis=0) - poly
            unit = along / np.linalg.norm(along, axis=1)[:, None]
            sharp = [float(unit[i - 1] @ unit[i]) < math.cos(math.radians(20)) for i in range(len(poly))]
            start = next((i for i, s in enumerate(sharp) if s), 0)      # begin at a corner, so no edge is cut in two
            chains = []
            for i in [(start + k) % len(poly) for k in range(len(poly))]:
                # A new edge starts at a corner, and on a curve after every 30 degrees.
                if not chains or sharp[i] or float(unit[chains[-1][0]] @ unit[i]) < math.cos(math.radians(30)):
                    chains.append([])
                chains[-1].append(i)
            for chain in chains:
                last = (chain[-1] + 1) % len(poly)
                corners = poly[chain + [last]]
                way = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(corners, axis=0), axis=1))])

                def At(t):
                    return np.column_stack([np.interp(t, way, corners[:, 0]), np.interp(t, way, corners[:, 1])])
                skip = min(CornerSkip, way[-1] / 4)
                a, b = skip * sharp[chain[0]], way[-1] - skip * sharp[last]
                n = max(1, round((b - a) / Step))
                t = a + (np.arange(n) + 0.5) * (b - a) / n
                forward = At(np.minimum(t + Step / 2, way[-1])) - At(np.maximum(t - Step / 2, 0))
                forward /= np.linalg.norm(forward, axis=1)[:, None]
                points.append(At(t))
                normals.append(np.column_stack([forward[:, 1], -forward[:, 0]]))        # from the opening into the stencil
                edges += [edge] * n
                owners += [owner] * n
                starts += [sharp[chain[0]] and k == 0 for k in range(n)]
                ends += [sharp[last] and k == n - 1 for k in range(n)]
                edge += 1
        self.Points, self.Normals = np.vstack(points), np.vstack(normals)
        self.Edges, self.Owners = np.array(edges), np.array(owners)
        self.AtStart, self.AtEnd = np.array(starts), np.array(ends)     # the first and the last point beside a corner

    def Draw(self, matrix, shape, scale=8):
        """The openings as 1 and the stencil as 0 on a raster. matrix: from the mask to the raster's pixels."""
        out = np.zeros(shape, np.uint8)
        polygons = [np.round(Apply(matrix, p) * 2 ** scale).astype(np.int32) for p in self.Polygons]
        for p in polygons:
            cv2.fillPoly(out, [p], 1, shift=scale)
        return out


def Flat(outline):
    """The outline [[x, y, bulge], ...] of a DXF polyline as corner points, arcs in steps of 5 degrees at most."""
    out = []
    pts = [tuple(float(v) for v in p) for p in outline]
    for (x0, y0, bulge), (x1, y1, _) in zip(pts, pts[1:] + pts[:1]):
        if math.hypot(x1 - x0, y1 - y0) < 1e-4:
            continue
        out.append((x0, y0))
        if abs(bulge) > 1e-6:
            sweep = 4 * math.atan(bulge)
            k = (1 / math.tan(sweep / 2)) / 2
            cx, cy = (x0 + x1) / 2 - k * (y1 - y0), (y0 + y1) / 2 + k * (x1 - x0)
            n = max(1, math.ceil(abs(math.degrees(sweep)) / 5))
            for i in range(1, n):
                out.append(tuple(Turning(math.degrees(sweep) * i / n) @ (x0 - cx, y0 - cy) + (cx, cy)))
    out = np.array(out).reshape(-1, 2)
    if len(out) < 3 or abs(np.sum(out[:, 0] * np.roll(out[:, 1], -1) - np.roll(out[:, 0], -1) * out[:, 1])) < 1e-3:
        raise ValueError("an outline has no area")
    return out


# ---------------------------------------------------------------- lining the pictures up on the mask
class View:
    """All pictures of one mask, lined up together on its drawing."""

    def __init__(self, shots, drawing, settings):
        self.Shots, self.Drawing, self.Settings = shots, drawing, settings
        self.Nominal = [ToMask(s.Head, settings) for s in shots]
        self.Raw = [cv2.GaussianBlur(s.Picture, (3, 3), 0).astype(np.float32) for s in shots]
        self.Motion = np.array([0.0, 0.0, 0.0])         # how the mask lies: x, y in mm and turn in radians
        self._Find()
        self.Why = "The openings and the stencil look alike in the pictures."
        for reach in (1.2, Search, Search):
            self._Levels()
            if all(e is None for e in self.Even):
                return
            self.Offsets = self._Measure(reach)
            seen = np.isfinite(self.Offsets)
            step = Fitted(drawing.Points[seen], drawing.Normals[seen], self.Offsets[seen], damp=1e-3)
            self.Motion += step
        self._Levels()
        self.Offsets = self._Measure(Search)
        self.Why = ""
        if self.Likeness < settings.MinLikeness:
            self.Why = "The pictures do not show this stencil in its place."
        elif math.hypot(*self.Motion[:2]) > settings.MaxShift or abs(math.degrees(self.Motion[2])) > settings.MaxTurn:
            self.Why = "The mask lies too far from its place."

    def Matrix(self, i):
        """From a pixel of picture i to the drawing, with the mask where it was found."""
        x, y, turn = self.Motion
        back = Turning(-math.degrees(turn))
        return Chain(np.column_stack([back, -back @ (x, y)]), self.Nominal[i])

    def _Find(self):
        """The first lining up: try every shift and turn that the settings allow, for all pictures at once."""
        s = self.Settings
        reach = math.ceil(s.MaxShift / (s.MmPerPixel * Coarse)) + 1
        small = []
        for raw in self.Raw:
            p = cv2.resize(raw, None, fx=1 / Coarse, fy=1 / Coarse, interpolation=cv2.INTER_AREA)
            y, x = (n.ravel() for n in np.mgrid[:p.shape[0], :p.shape[1]])
            side = 1 if s.OpeningsDark else -1
            p = p - SurfaceAt(Surface(x, y, p.ravel(), p.shape, side), x, y, p.shape).reshape(p.shape).astype(np.float32)
            small.append((p.mean() - p) * side)
        side = 2 * reach + 1
        # Among places that fit alike, the one nearest to where the mask should lie wins.
        off = np.arange(side) - reach
        nearest = 1 - 0.02 * (off[None, :] ** 2 + off[:, None] ** 2) / reach ** 2
        steps = max(1, math.ceil(s.MaxTurn / 0.5))
        best = (-1.0, None)
        grow = np.array([[1 / Coarse, 0, 0.5 / Coarse - 0.5 + reach], [0, 1 / Coarse, 0.5 / Coarse - 0.5 + reach]])
        for turn in np.linspace(-s.MaxTurn, s.MaxTurn, 2 * steps + 1):
            total = np.zeros((side, side))
            for i, p in enumerate(small):
                r = np.column_stack([Turning(turn), [0.0, 0.0]])
                matrix = Chain(grow, Chain(cv2.invertAffineTransform(self.Nominal[i]), r))
                drawn = self.Drawing.Draw(matrix, (p.shape[0] + 2 * reach, p.shape[1] + 2 * reach)).astype(np.float32)
                fits = cv2.matchTemplate(drawn, p, cv2.TM_CCORR)             # p has no mean, so none needs to go here
                count = cv2.boxFilter(drawn, cv2.CV_64F, (p.shape[1], p.shape[0]), anchor=(0, 0), normalize=False,
                                      borderType=cv2.BORDER_CONSTANT)[:side, :side]
                spread = count - count ** 2 / p.size
                total += np.where((fits > 0) & (spread > 1), fits.astype(float) ** 2 / np.maximum(spread, 1), 0)
            total *= nearest
            row, col = np.unravel_index(np.argmax(total), total.shape)
            if total[row, col] > best[0]:
                best = (total[row, col], (turn, row - reach, col - reach))
        turn, row, col = best[1]
        # The picture fits the drawing moved by (col, row) small pixels: the mask lies the other way.
        moved = self.Nominal[0][:, :2] @ (-np.array([col, row], float) * Coarse)
        self.Motion = np.array([moved[0], moved[1], math.radians(turn)])

    def _Levels(self):
        """Even out the light of each picture. It falls off toward the picture's edge, so the stencil's gray is a smooth surface,
        and an opening's gray is a fixed part of it. Sets
        Ratio: the picture divided by that surface, or None if it cannot be told
        Part: the openings' part of the stencil's gray
        Even: 0 for an opening and 1 for the stencil, or None
        Likeness: how much better the drawing explains the pictures than a stencil without openings does, at most 1."""
        raws = self.Raw
        drawings = [self.Drawing.Draw(cv2.invertAffineTransform(self.Matrix(i)), raw.shape) for i, raw in enumerate(raws)]
        self.Ratio, self.Part, self.Even = [], [], []
        solids = []
        for raw, drawn in zip(raws, drawings):
            ys, xs = np.nonzero(cv2.dilate(drawn, self._Square(0.25), borderValue=0)[4::8, 4::8] == 0)
            solid = None
            if len(xs) > 200:
                f = Surface(xs * 8 + 4, ys * 8 + 4, raw[4::8, 4::8][ys, xs], raw.shape)
                few = np.meshgrid(np.arange(3.5, raw.shape[1], 8), np.arange(3.5, raw.shape[0], 8))      # it is smooth
                solid = cv2.resize(np.maximum(SurfaceAt(f, *few, raw.shape), 1.0).astype(np.float32), raw.shape[::-1])
            solids.append(solid)
            part = None
            for margin in (0.25, 0.1) if solid is not None else ():             # the smaller one is for narrow slots
                hole = cv2.erode(drawn, self._Square(margin), borderValue=1) > 0
                if hole.sum() > 300:
                    part = float(np.median(raw[hole] / solid[hole]))
                    break
            self.Part.append(part)
        # A picture that shows only the one or the other takes what is missing from its neighbors.
        known = [p for p in self.Part if p is not None]
        levels = [float(np.median(f)) for f in solids if f is not None]
        left = blank = 0.0
        for i, (raw, solid, drawn) in enumerate(zip(raws, solids, drawings)):
            if solid is None and levels:
                solid = np.full_like(raw, np.median(levels))
            if self.Part[i] is None and known:
                self.Part[i] = float(np.median(known))
            contrast = None if solid is None or self.Part[i] is None else solid * (1 - self.Part[i])
            if contrast is None or np.percentile(contrast if self.Settings.OpeningsDark else -contrast, 5) < self.Settings.MinLevels:
                self.Ratio.append(None)
                self.Even.append(None)
                continue
            self.Ratio.append(raw / solid)
            self.Even.append(((self.Ratio[i] - self.Part[i]) / (1 - self.Part[i])).astype(np.float32))
            e = np.clip(self.Even[i][::4, ::4], -0.5, 1.5)
            left += float(((e - 1 + drawn[::4, ::4]) ** 2).sum())
            blank += float(((e - 1) ** 2).sum())
        self.Likeness = 1 - left / blank if blank > 0 else 0.0

    def _Square(self, margin):
        side = 2 * int(margin / self.Settings.MmPerPixel) + 1
        return np.ones((side, side), np.uint8)

    def _Measure(self, reach):
        """For each point on the drawing's edges: how far the picture's edge lies outside of it, in mm. inf: the point is in
        a picture, but no edge within reach. nan: in no picture."""
        d = self.Drawing
        t = np.arange(-reach, reach + 1e-9, Grid / 2)
        total, count, seen = np.zeros(len(d.Points)), np.zeros(len(d.Points)), np.zeros(len(d.Points), bool)
        for i, even in enumerate(self.Even):
            if even is None:
                continue
            back = cv2.invertAffineTransform(self.Matrix(i))
            where = Apply(back, d.Points)
            inside = Inside(where, even.shape, reach / self.Settings.MmPerPixel + 2)
            k = np.nonzero(inside)[0]
            if not len(k):
                continue
            seen[k] = True
            places = Apply(back, (d.Points[k][:, None, :] + t[None, :, None] * d.Normals[k][:, None, :]).reshape(-1, 2))
            # OpenCV's maps may have at most 32767 rows or columns, so the points go in blocks.
            level = np.vstack([cv2.remap(even, b[:, :, 0], b[:, :, 1], cv2.INTER_LINEAR)
                               for b in np.array_split(places.reshape(len(k), len(t), 2).astype(np.float32), len(k) // 8000 + 1)])
            rises = (level[:, :-1] < 0.5) & (level[:, 1:] >= 0.5)
            part = (0.5 - level[:, :-1]) / np.where(rises, level[:, 1:] - level[:, :-1], 1)
            at = np.where(rises, t[:-1] + part * (t[1] - t[0]), np.inf)
            nearest = at[np.arange(len(k)), np.argmin(np.abs(at), axis=1)]
            good = np.isfinite(nearest)
            total[k[good]] += nearest[good]
            count[k[good]] += 1
        return np.where(count > 0, total / np.maximum(count, 1), np.where(seen, np.inf, np.nan))


def Inside(pixels, shape, margin):
    return ((pixels >= margin) & (pixels <= np.array([shape[1], shape[0]]) - 1 - margin)).all(axis=1)


def Centered(xs, ys, shape):
    return np.asarray(xs) / shape[1] - 0.5, np.asarray(ys) / shape[0] - 0.5


def Surface(xs, ys, values, shape, side=0):
    """A smooth surface of second order through the values. Spots that do not fit it are left out: with side 1 only those
    below it and with side -1 only those above it, so that it settles on the brighter or the darker of two grays."""
    x, y = Centered(xs, ys, shape)
    a = np.column_stack([np.ones_like(x), x, y, x * x, x * y, y * y])
    keep, fit = np.ones(len(values), bool), None
    for _ in range(12 if side else 4):
        fit = np.linalg.lstsq(a[keep], values[keep], rcond=1e-3)[0]
        miss = values - a @ fit
        keep = miss * side >= -10.0 if side else np.abs(miss) <= max(4.0, 3 * np.median(np.abs(miss)))
    return fit


def SurfaceAt(f, xs, ys, shape):
    x, y = Centered(xs, ys, shape)
    return f[0] + f[1] * x + f[2] * y + f[3] * x * x + f[4] * x * y + f[5] * y * y


def Rows(points, normals):
    """What a small motion (x, y, turn) of the mask does to an edge point, along its normal."""
    return np.column_stack([normals, normals[:, 1] * points[:, 0] - normals[:, 0] * points[:, 1]])


def Fitted(points, normals, offsets, damp=0.0):
    """The motion (x, y, turn) that explains most of the offsets. A part that has moved by itself counts for little."""
    a = Rows(points, normals)
    weight, motion = np.ones(len(a)), np.zeros(3)
    ridge = np.diag([damp, damp, damp * 1000.0]) * max(1, len(a))
    for _ in range(12):
        n = (a * weight[:, None]).T @ a + ridge
        motion = np.linalg.lstsq(n, (a * weight[:, None]).T @ offsets, rcond=1e-9)[0]
        weight = 1 / (1 + ((offsets - a @ motion) / 0.05) ** 2)
    return motion


# ---------------------------------------------------------------- the stencil check
def Moved(drawing, offsets):
    """How far each edge point has moved against the rest of the stencil, in mm. offsets: finite where the edge was found.
    Also the edges that the rest cannot judge. An edge is compared with all other edges, and an opening with the others.
    Otherwise a moved edge would draw the whole mask along and hide a part of its own motion."""
    known = np.isfinite(offsets)
    a = Rows(drawing.Points, drawing.Normals)
    out = np.full(len(offsets), np.nan)
    if not known.any():
        return out, []
    out[known] = offsets[known] - a[known] @ Fitted(drawing.Points[known], drawing.Normals[known], offsets[known])
    judged = np.zeros(len(offsets), bool)
    for groups in (drawing.Edges, drawing.Owners):
        for g in np.unique(groups[known]):
            mine, rest = known & (groups == g), known & (groups != g)
            if rest.sum() < 10:
                continue
            n = a[rest].T @ a[rest] * Step + 1e-6 * np.eye(3)       # what nothing fixes comes out as a huge spread below
            spread = np.einsum("ij,jk,ik->i", a[mine], np.linalg.inv(n), a[mine])
            if spread.max() > Loose:
                continue
            alone = offsets[mine] - a[mine] @ Fitted(drawing.Points[rest], drawing.Normals[rest], offsets[rest])
            if groups is drawing.Edges:
                judged |= mine
            out[mine] = np.where(np.abs(alone) > np.abs(out[mine]), alone, out[mine])
    return out, [int(e) for e in np.unique(drawing.Edges[known & ~judged])]


def Smooth(values, count):
    """The running median over count points. At the ends the window stays whole and moves inward."""
    n = len(values)
    count = min(count, n)
    windows = np.lib.stride_tricks.sliding_window_view(values, count)
    return np.median(windows, axis=1)[np.clip(np.arange(n) - count // 2, 0, n - count)]


def Straight(offsets):
    """The offsets along one edge as a straight line, if the edge has moved or tilted as a whole, else None. A bump on the edge
    is then no part of the line, so it stays visible as debris. So does the whole difference if there is no such line."""
    x, known = np.linspace(-1, 1, len(offsets)), np.isfinite(offsets)
    if known.sum() < 2:
        return None
    a, v = np.column_stack([np.ones(known.sum()), x[known]]), offsets[known]
    line = np.array([np.median(v), 0.0])
    for _ in range(12):
        w = 1 / (1 + ((v - a @ line) / 0.05) ** 2)
        line = np.linalg.lstsq((a * w[:, None]).T @ a, (a * w[:, None]).T @ v, rcond=1e-9)[0]
    fits = np.abs(v - a @ line) <= 0.08
    return line[0] + line[1] * x if fits.sum() >= 0.8 * len(offsets) else None


def CheckStencil(shots, outlines, shift, settings, reference=None):
    """Compare pictures of a mask with its design and with pictures of the same mask when it was clean.

    shots: [(picture, [X, Y] of the head axis), ...], enough of them to cover the openings, each overlapping its neighbors by
    2 mm. outlines: Outlines and Marks of the design record, together. shift: its Shift. reference: shots from the same
    places, or None for a mask that has none yet. Returns a Stencil."""
    shots, reference = [Shot(*s) for s in shots], [Shot(*s) for s in reference or []]
    if not shots:
        return Stencil("no picture", "No picture was taken.")
    if not outlines or shift is None:
        return Stencil("not compared", "The stencil was not checked: its design has no drawing.")
    for group, name in ((shots, ""), (reference, " of the clean mask")):
        for i, s in enumerate(group):
            try:
                CheckPicture(s.Picture, settings)
            except NoPicture as e:
                kind = "not compared" if name else "no picture"
                return Stencil(kind, "Picture %d%s cannot be used. %s" % (i + 1, name, e))
    try:
        drawing = Drawing(outlines, shift)
    except ValueError as e:
        return Stencil("not compared", "The stencil was not checked. Its design's drawing cannot be used: %s." % e)
    now = View(shots, drawing, settings)
    if now.Why:
        return Stencil("not compared", "The stencil was not checked. %s" % now.Why)
    then = View(reference, drawing, settings) if reference else None
    if then and then.Why:
        return Stencil("not compared", "The stencil was not checked, because the clean picture does not fit. %s" % then.Why)

    board = Board(drawing, settings)
    findings, loose = CheckEdges(now, then, board, settings)
    board.Compare(now, then)
    findings += board.Debris("reference" if then else "design")
    findings.sort(key=lambda f: (f["Level"] != "hold", -f["Size"]))
    checked, gaps = board.Coverage()
    gaps += loose
    where = dict(Checked=checked, NotChecked=gaps, Shift=[round(float(v), 2) for v in now.Motion[:2]],
                 Turn=round(math.degrees(now.Motion[2]), 2))
    if checked == 0:
        return Stencil("not compared", "The stencil was not checked: no picture shows its openings well enough.", [], **where)
    kind = findings[0]["Level"] if findings else "nothing seen"
    return Stencil(kind, Sentence(findings, checked, loose, bool(then), settings), findings, **where)


def Sentence(findings, checked, loose, hasReference, settings):
    """Never says that a mask is clean: the camera cannot see that."""
    parts = []
    for what, name in (("debris", "debris"), ("edge", "an edge that has moved")):
        mine = [f for f in findings if f["What"] == what]
        if mine:
            most = max(mine, key=lambda f: f["Size"])
            parts.append("%s: %d place%s, the largest %.1f mm at x %.1f, y %.1f." % (
                name[0].upper() + name[1:], len(mine), "" if len(mine) == 1 else "s", most["Size"], *most["At"]))
        elif what == "debris":
            parts.append("No debris of %g mm or more seen from above%s." % (
                settings.DebrisLog, ", apart from what the clean picture shows too" if hasReference else ""))
        else:
            parts.append("No edge has moved by %g mm or more." % settings.EdgeLog)
    if checked < 0.995:
        parts.append("Not checked: %.0f %% of the stencil." % max(1, 100 * (1 - checked)))
    if loose:
        parts.append("For %d edge%s, only the shape was checked and not the place." % (len(loose), "" if len(loose) == 1 else "s"))
    if not hasReference:
        parts.append("There was no clean picture to compare with, only the design.")
    return " ".join(parts)


def CheckEdges(now, then, board, settings):
    """The edges that have moved, and those whose place nothing in the pictures can judge. Marks on the board what a moved
    edge explains, so that it is not counted as debris too."""
    d = now.Drawing
    count = max(3, round(2 * settings.EdgeRun / Step))              # a running median sees what fills half of its window
    findings, loose, worst = [], set(), {}
    against = [("design", now.Offsets)]
    if then:
        both = np.isfinite(then.Offsets)
        against.insert(0, ("reference", np.where(both, now.Offsets - np.where(both, then.Offsets, 0), np.nan)))
    for name, offsets in against:
        moved, free = Moved(d, offsets)
        moved = np.where(np.isinf(offsets), Search, moved)              # no edge near its place: it moved at least that far
        if name == against[0][0]:
            loose.update(free)
        for e in np.unique(d.Edges):
            k = np.nonzero((d.Edges == e) & np.isfinite(moved))[0]
            if len(k) * Step < NarrowEdge:
                continue
            run, line = Smooth(moved[k], count), Straight(moved[k])
            if line is not None:                                        # a tilted edge has moved most at its ends
                run = np.where(np.abs(line) > np.abs(run), line, run)
            if name == against[0][0]:
                board.Explain(d, k, Straight(then.Offsets[k]) if then else np.zeros(len(k)), Straight(now.Offsets[k]))
            i = int(np.argmax(np.abs(run)))
            size = float(abs(run[i]))
            if size >= settings.EdgeLog and size > worst.get(int(e), (0,))[0]:
                worst[int(e)] = (size, name, d.Points[k[i]])
    for size, name, at in worst.values():
        findings.append({"What": "edge", "Level": "hold" if size >= settings.EdgeHold else "log", "Size": round(size, 2),
                         "At": [round(float(v), 1) for v in at], "Against": name})
    gaps = []
    for e in sorted(loose):
        p = d.Points[d.Edges == e]
        if len(p) * Step >= NarrowEdge:
            gaps.append({"What": "edge as a whole", "Box": Box(p)})
    return findings, gaps


def Box(points):
    return [round(float(v), 1) for v in (*points.min(axis=0), *points.max(axis=0))]


class Board:
    """A map of the openings and a band around them, in the drawing's axes, on which pictures are compared cell by cell."""

    def __init__(self, drawing, settings):
        self.Drawing, self.Settings = drawing, settings
        every = np.vstack(drawing.Polygons)
        room = settings.EdgeBand + 1.0
        self.Low = every.min(axis=0) - room
        size = np.ceil((every.max(axis=0) + room - self.Low) / Grid).astype(int) + 1
        self.Shape = (int(size[1]), int(size[0]))
        self.FromMask = np.column_stack([np.eye(2) / Grid, -self.Low / Grid])
        self.Holes = drawing.Draw(self.FromMask, self.Shape)
        self.Zone = cv2.dilate(self.Holes, Disc(settings.EdgeBand / Grid)) > 0
        self.Seen = np.zeros(self.Shape, bool)
        self.Clear, self.Any = np.zeros(self.Shape, bool), np.zeros(self.Shape, bool)       # surely different, and all of it
        self.Explained = np.zeros(self.Shape, np.uint8)

    def Explain(self, d, k, before, after):
        """The strip that an edge has crossed, from where it was to where it is, belongs to the edge and is no debris."""
        if before is None or after is None or np.abs(after - before).max() <= 0.06:      # Compare allows for that much
            return
        for part in np.split(np.arange(len(k)), np.nonzero(np.diff(k) != 1)[0] + 1):
            p, n = d.Points[k[part]], d.Normals[k[part]]
            # At a corner the strip goes on, because no point is measured there.
            along = np.column_stack([-n[:, 1], n[:, 0]])
            more = CornerSkip + max(abs(before[part]).max(), abs(after[part]).max()) + Step
            for at, sign, corner in ((0, -1, d.AtStart), (-1, 1, d.AtEnd)):
                if corner[k[part[at]]]:
                    p = np.insert(p, 0 if at == 0 else len(p), p[at] + sign * more * along[at], axis=0)
                    n = np.insert(n, 0 if at == 0 else len(n), n[at], axis=0)
                    part = np.insert(part, 0 if at == 0 else len(part), part[at])
            a, b = p + before[part][:, None] * n, p + after[part][:, None] * n
            strip = np.round(Apply(self.FromMask, np.vstack([a, b[::-1]])) * 16).astype(np.int32)
            cv2.fillPoly(self.Explained, [strip], 1, shift=4)
            cv2.polylines(self.Explained, [strip], True, 1, thickness=3, shift=4)

    def Flat(self, view, i, part):
        """Picture i on the map, 0 where it is as dark as this part of the stencil's gray and 1 for the stencil, and the cells
        that it covers."""
        m = Chain(self.FromMask, view.Matrix(i))
        flat = cv2.warpAffine((view.Ratio[i] - part) / (1 - part), m, self.Shape[::-1], flags=cv2.INTER_LINEAR, borderValue=0)
        edge = math.ceil(Search / view.Settings.MmPerPixel) + 2
        cover = np.zeros(view.Ratio[i].shape, np.uint8)
        cover[edge:-edge, edge:-edge] = 1
        return flat, cv2.warpAffine(cover, m, self.Shape[::-1], flags=cv2.INTER_NEAREST) > 0

    def Compare(self, now, then):
        """Cells that differ from the clean picture taken from the same place, or from the design if there is none."""
        ring = Disc(2)
        # The drawing does not say how sharp the picture is. Both a sharp and a soft one agree with it.
        sharp, soft = (cv2.GaussianBlur(1 - self.Holes.astype(np.float32), (0, 0), blur / Grid) for blur in (0.04, 0.12))
        drawn = np.minimum(sharp, soft), np.maximum(sharp, soft)
        # A film across a whole opening changes nothing but its gray. So the gray of an opening comes from the clean picture, or
        # from the opening that differs most from the stencil. The picture's own would hide the film.
        parts = [p for p, e in zip(now.Part, now.Even) if e is not None]
        usual = (min if self.Settings.OpeningsDark else max)(parts, default=0)
        for i, shot in enumerate(now.Shots):
            if now.Even[i] is None:
                continue
            (low, high), part = drawn, usual
            if then:
                far = [math.dist(shot.Head, s.Head) for s in then.Shots]
                j = int(np.argmin(far))
                if far[j] > SamePose or then.Even[j] is None:
                    continue
                part = then.Part[j]
                low, also = self.Flat(then, j, part)
                high = low
            flat, cover = self.Flat(now, i, part)
            if then:
                cover &= also
            least = self.Settings.MinContrast
            # An edge may sit a cell or two beside its place in the clean picture. Only what no neighbor explains is sure.
            sure = (flat > cv2.dilate(high, ring) + least) | (flat < cv2.erode(low, ring) - least)
            self.Clear |= sure & cover
            # The rim of debris is blurred. It ends where the difference falls to half of its peak close by.
            differ = np.maximum(np.maximum(flat - high, low - flat), 0)
            self.Any |= (differ > np.maximum(least / 2, 0.5 * cv2.dilate(differ, Disc(4)))) & cover
            self.Seen |= cover

    def Debris(self, against):
        s = self.Settings
        free = self.Zone & (self.Explained == 0)
        seeds = (self.Clear & free).astype(np.uint8)
        spots = ((cv2.dilate(seeds, Disc(2)) > 0) & self.Any & free).astype(np.uint8)
        # Where debris crosses an edge it has the edge's own gray for a few cells. Spots so near to each other are one.
        spots = cv2.morphologyEx(spots, cv2.MORPH_CLOSE, Disc(4))
        n, names, stats, centers = cv2.connectedComponentsWithStats(spots, connectivity=8)
        out = []
        for i in range(1, n):
            x, y, w, h, area = stats[i]
            if math.hypot(w, h) * Grid < s.DebrisLog:
                continue
            ys, xs = np.nonzero(names[y:y + h, x:x + w] == i)
            sides = cv2.minAreaRect(np.column_stack([xs, ys]).astype(np.float32))[1]
            size = (max(sides) + 1) * Grid                              # from the first cell's center to the last one's, plus one
            if size >= s.DebrisLog:
                at = centers[i] * Grid + self.Low
                out.append({"What": "debris", "Level": "hold" if size >= s.DebrisHold else "log", "Size": round(float(size), 2),
                            "At": [round(float(v), 1) for v in at], "Against": against})
        return out

    def Coverage(self):
        """The checked part of the zone, and the boxes around what is missing."""
        missing = self.Zone & ~self.Seen
        checked = 1 - missing.sum() / self.Zone.sum()
        n, _, stats, _ = cv2.connectedComponentsWithStats(missing.astype(np.uint8), connectivity=8)
        gaps = [{"What": "area", "Box": Box(np.array([[x, y], [x + w, y + h]]) * Grid + self.Low)}
                for x, y, w, h, area in stats[1:n] if area * Grid ** 2 >= 0.04]
        # Never round up to 1 while something is missing.
        return (1.0 if not missing.any() else min(0.999, round(float(checked), 3))), gaps


def Disc(radius):
    r = max(1, round(radius))
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    return (x * x + y * y <= r * r + 0.5 * r).astype(np.uint8)


# ---------------------------------------------------------------- saved pictures from the command line
def Main(argv=None):
    parser = argparse.ArgumentParser(description="Read the mask tag in saved pictures.")
    parser.add_argument("--settings", required=True, help="the head camera's settings, as in %s" % Example)
    parser.add_argument("pictures", nargs="+")
    args = parser.parse_args(argv)
    try:
        settings = Settings.Load(args.settings)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    good = True
    for path in args.pictures:
        start = time.monotonic()
        try:
            read = FindTag(LoadPicture(path), settings)
        except NoPicture as e:
            read = Read("no picture", str(e))
        good &= read.Kind == "tag"
        print("%s: %s, %s%s (%.0f ms)" % (path, read.Kind, read.Text, "" if read.Angle is None else ", ear at %.1f degrees" % read.Angle,
                                          1000 * (time.monotonic() - start)))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(Main())
