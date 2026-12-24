"""Unit tests for the head camera's reader, head_camera.py (issue 592). No camera, no Pi, no machine.

    python -m unittest pi-panel/test_head_camera.py      (from the repo root)

Every picture is drawn here, with an invented ID and an invented stencil. The drawing code has its own geometry, written apart
from the module's, so that a wrong sign in one of them shows. Without the packages of requirements-camera.txt the tests are skipped.
"""

import contextlib
import io
import json
import math
import os
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock

sys.dont_write_bytecode = True
Here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, Here)

try:
    import cv2
    import numpy as np
    import zxingcpp
    import head_camera as H
    Missing = ""
except ImportError as e:
    Missing = "pi-panel/requirements-camera.txt is not installed: %s" % e

with open(os.path.join(Here, "head_camera_settings.example.json"), encoding="utf-8") as f:
    Example = json.load(f)
Id, OtherId = "20990101-001-2", "20990101-002-0"        # invented, with the right check digits

Cell = 0.02                                             # mm, the raster on which a mask is drawn
Half = 33.0                                             # mm, half its side
LeftOpening = [[-24, -10, 0], [-2, -10, 0], [-2, 4, 0], [-12, 4, 0], [-12, 9, 0], [-24, 9, 0]]
RightOpening = [[2, -10, 0], [20, -10, math.tan(math.pi / 8)], [24, -6, 0], [24, 9, 0], [14, 9, 0], [14, 4, 0], [2, 4, 0]]
Design = [LeftOpening, RightOpening]
Shift = [0.5, -1.0]
Centers = [(-11.0, 0.0), (11.0, 0.0)]                   # where on the mask the two pictures look


def setUpModule():
    if Missing:
        raise unittest.SkipTest(Missing)


def MakeSettings(**changes):
    return H.Settings({**Example, **changes})


def HeadFor(point, s):
    """The head's place from which the camera looks at this point of a mask that lies right, with its ear to the front."""
    return [s.MaskCenter[0] + point[0] - s.CameraOffset[0], s.MaskCenter[1] - point[1] - s.CameraOffset[1]]


def Photo(scene, s, head, maskAt=(0.0, 0.0), turn=0.0, center=(0.0, 0.0), cell=Cell, blur=0.05, noise=2.0, falloff=0.3, seed=1):
    """What the camera sees of a scene that is drawn in a mask's axes, seen from above. The mask lies maskAt mm (to the right,
    to the back) beside its place and is turned by turn degrees. center: the point of the mask in the middle of the scene."""
    width, height = s.PictureSize
    scene = cv2.GaussianBlur(scene, (0, 0), blur / cell)

    def OnScene(u, v):
        t = math.radians(s.PictureTurn)
        right, below = (u - s.OpticalCenter[0]) * s.MmPerPixel, (v - s.OpticalCenter[1]) * s.MmPerPixel
        x = head[0] + s.CameraOffset[0] + right * math.cos(t) + below * math.sin(t)
        toBack = -(head[1] + s.CameraOffset[1]) + right * math.sin(t) - below * math.cos(t)
        dx, dy = x - s.MaskCenter[0] - maskAt[0], toBack + s.MaskCenter[1] - maskAt[1]
        a = math.radians(turn + s.MaskAngle - 270)
        mx, my = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        mid = (scene.shape[0] - 1) / 2
        return (mx - center[0]) / cell + mid, (my - center[1]) / cell + mid
    corners = np.float32([OnScene(0, 0), OnScene(width, 0), OnScene(0, height)])
    m = cv2.getAffineTransform(np.float32([[0, 0], [width, 0], [0, height]]), corners)
    out = cv2.warpAffine(scene, m, (width, height), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    y, x = np.mgrid[-1:1:height * 1j, -1:1:width * 1j]
    out = out * (1 - falloff * (0.7 * (x - 0.2) ** 2 + 0.3 * y ** 2) / 1.3)
    return np.clip(out + np.random.default_rng(seed).normal(0, noise, out.shape), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- drawing tags
def TagScene(text=Id, up=90.0, dark=30.0, light=190.0, cell=Cell, form=None):
    """A label on a mask, 24 mm around it. up: where the top of the code points, in degrees as seen from above."""
    code = np.array(zxingcpp.write_barcode_to_image(zxingcpp.create_barcode(
        text, zxingcpp.BarcodeFormat.DataMatrix, **(form or {"force_square": True})), scale=1, add_quiet_zones=False))
    n = int(48 / cell)
    y, x = np.mgrid[0:n, 0:n] * cell - (n - 1) / 2 * cell           # mm, x to the right and y to the back
    a = math.radians(up)
    inUp, inRight = x * math.cos(a) + y * math.sin(a), x * math.sin(a) - y * math.cos(a)
    scene = np.full((n, n), 150.0, np.float32)
    scene[(abs(inUp) < 6) & (abs(inRight) < 6)] = light
    module = 9.03 / 16
    row, col = np.floor(code.shape[0] / 2 - inUp / module).astype(int), np.floor(code.shape[1] / 2 + inRight / module).astype(int)
    on = (row >= 0) & (row < code.shape[0]) & (col >= 0) & (col < code.shape[1])
    scene[on] = np.where(code[row[on], col[on]] > 0, light, dark)
    return scene


def TagPhoto(s, scene, at=(0.0, -65.25), look=(4.0, 8.0), **how):
    """A picture of the tag at at. look: where the lens axis is, seen from the tag, to the right and to the back."""
    head = HeadFor((at[0] + look[0], at[1] + look[1]), s)
    return Photo(scene, s, head, center=at, **how), head


TagPixel = (640 - 4 / 0.038, 400 + 8 / 0.038)           # where the tag's center then is in the picture


def Off(a, b):
    return abs((a - b + 180) % 360 - 180)


class Tag(unittest.TestCase):
    def setUp(self):
        self.S = MakeSettings()

    def test_the_four_directions_and_a_few_degrees_off(self):
        for ear in (0, 90, 180, 270):
            for more in (0, -7, 3.4, 24.6):
                with self.subTest(ear=ear, more=more):
                    picture, head = TagPhoto(self.S, TagScene(up=ear + more - 180))
                    read = H.FindTag(picture, self.S, head)
                    self.assertEqual((read.Kind, read.Text, read.Typed), ("tag", Id, False))
                    self.assertLess(Off(read.Angle, ear + more), 1)
                    self.assertTrue(0 <= read.Angle < 360)
                    self.assertLess(math.dist(read.Place, (0, -65.25)), 0.15)

    def test_a_camera_that_is_mounted_turned(self):
        s = MakeSettings(PictureTurn=94)
        picture, head = TagPhoto(s, TagScene(up=90))
        read = H.FindTag(picture, s, head)
        self.assertEqual((read.Kind, read.Text), ("tag", Id))
        self.assertLess(Off(read.Angle, 270), 1)
        self.assertLess(math.dist(read.Place, (0, -65.25)), 0.15)

    def test_how_the_label_sits_on_the_ear_is_a_setting(self):
        s = MakeSettings(CodeToEar=90)
        self.assertLess(Off(H.FindTag(TagPhoto(s, TagScene(up=180))[0], s).Angle, 270), 1)

    def test_spoiled_pictures_never_give_a_wrong_id(self):
        rng = np.random.default_rng(592)
        kinds = {}
        scenes = [TagScene(up=u) for u in (90, 78)]
        for i in range(60):
            blur = rng.uniform(0.05, 0.45)
            picture, _ = TagPhoto(self.S, scenes[i % 2], blur=blur, noise=rng.uniform(1, 12), seed=i)
            if i % 3 == 1:                                          # low contrast
                picture = np.clip(120 + (picture - 120.0) * rng.uniform(0.05, 0.5), 0, 255).astype(np.uint8)
            if i % 3 == 2:                                          # a glare spot on or near the tag
                u, v = np.array(TagPixel) + rng.uniform(-150, 150, 2)
                y, x = np.mgrid[0:800, 0:1280]
                spot = 400 * np.exp(-((x - u) ** 2 + (y - v) ** 2) / (2 * rng.uniform(20, 120) ** 2))
                picture = np.clip(picture + spot, 0, 255).astype(np.uint8)
            read = H.FindTag(picture, self.S)
            self.assertIn(read.Kind, ("tag", "no tag", "no picture"))
            if read.Kind == "tag":
                self.assertEqual(read.Text, Id)
                self.assertLess(Off(read.Angle, (270, 258)[i % 2]), 1)
            kinds[read.Kind] = kinds.get(read.Kind, 0) + 1
        self.assertGreater(kinds.get("tag", 0), 10)                 # the test must see both sides of the limit
        self.assertGreater(kinds.get("no tag", 0), 10)

    def test_glare_right_on_the_code_is_not_readable(self):
        picture, _ = TagPhoto(self.S, TagScene())
        y, x = np.mgrid[0:800, 0:1280]
        picture[np.hypot(x - TagPixel[0], y - TagPixel[1]) < 100] = 255
        self.assertEqual(H.FindTag(picture, self.S).Kind, "no tag")

    def test_a_good_picture_without_a_tag(self):
        scene = np.full((2400, 2400), 150.0, np.float32)
        scene[:, 1300:] = 60
        self.assertEqual(H.FindTag(TagPhoto(self.S, scene)[0], self.S).Kind, "no tag")

    def test_pictures_that_say_nothing(self):
        good, _ = TagPhoto(self.S, TagScene())
        for name, picture in {"black": good // 12, "overexposed": np.clip(good * 4.0, 0, 255).astype(np.uint8),
                              "even": np.full_like(good, 120), "size": good[:400], "color": np.dstack([good] * 3),
                              "none": None}.items():
            with self.subTest(name):
                read = H.FindTag(picture, self.S)
                self.assertEqual((read.Kind, read.Angle), ("no picture", None))
                self.assertTrue(read.Text)

    def test_a_covered_lens_and_a_torn_frame(self):
        y, x = np.mgrid[-1:1:800j, -1:1:1280j]
        for falloff, noise in ((0.3, 2), (0.0, 3)):
            gray = 150 * (1 - falloff * (x * x + y * y) / 2) + np.random.default_rng(1).normal(0, noise, x.shape)
            self.assertEqual(H.FindTag(gray.astype(np.uint8), self.S).Kind, "no picture")
        torn, _ = TagPhoto(self.S, TagScene())
        torn[400:] = 0
        self.assertEqual(H.FindTag(torn, self.S).Kind, "no picture")

    def test_two_different_tags_are_not_one(self):
        a, _ = TagPhoto(self.S, TagScene(), look=(12.0, 0.0))
        b, _ = TagPhoto(self.S, TagScene(OtherId), look=(-12.0, 0.0))
        self.assertEqual(H.FindTag(a, self.S).Text, Id)
        self.assertEqual(H.FindTag(b, self.S).Text, OtherId)
        both = np.hstack([a[:, :640], b[:, 640:]])
        read = H.FindTag(both, self.S)
        self.assertEqual(read.Kind, "no picture")                   # and not "no tag", after which a person may type an ID
        twice = np.hstack([a[:, :640], TagPhoto(self.S, TagScene(up=0), look=(-12.0, 0.0))[0][:, 640:]])
        self.assertEqual(H.FindTag(twice, self.S).Kind, "no picture")
        camera = FakeCamera(both, a)                                # a later picture does not settle it
        self.assertEqual(H.HeadCamera(camera, MakeSettings(DropFrames=0)).ReadTag().Kind, "no picture")
        self.assertIn(OtherId, read.Text)

    def test_two_readings_of_one_code_that_differ_are_not_one(self):
        real = zxingcpp.read_barcodes
        picture, _ = TagPhoto(self.S, TagScene())
        other, _ = TagPhoto(self.S, TagScene(OtherId))
        half = cv2.resize(other, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        with unittest.mock.patch.object(H.zxingcpp, "read_barcodes",
                                        lambda p, **k: real(half if p.shape == half.shape else p, **k)):
            self.assertEqual(H.FindTag(picture, self.S).Kind, "no picture")

    def test_a_code_of_another_size_or_form_is_not_the_tag(self):
        s = MakeSettings(MmPerPixel=0.03)                           # the picture shows it, seemingly, as 7.1 mm
        read = H.FindTag(TagPhoto(self.S, TagScene())[0], s)
        self.assertEqual(read.Kind, "no tag")
        self.assertIn("mm wide", read.Text)
        read = H.FindTag(TagPhoto(self.S, TagScene(form={"force_square": False}))[0], self.S)
        self.assertEqual(read.Kind, "no tag")
        self.assertIn("form", read.Text)

    def test_a_code_that_reads_only_when_it_is_small(self):
        picture, _ = TagPhoto(self.S, TagScene())
        real = zxingcpp.read_barcodes
        with unittest.mock.patch.object(H.zxingcpp, "read_barcodes", lambda p, **k: real(p, **k) if p.shape[1] < 500 else []):
            read = H.FindTag(picture, self.S)
        self.assertEqual((read.Kind, read.Text), ("tag", Id))
        self.assertLess(Off(read.Angle, 270), 1)


# ---------------------------------------------------------------- the camera
class FakeCamera:
    """frames: what Frame() gives, one after the other; the last one stays. An exception is raised, and a threading.Event is
    waited for, which is how a camera hangs."""

    def __init__(self, *frames):
        self.Frames, self.Log, self.Lit = list(frames), [], False

    def Open(self):
        self.Log.append("open")

    def Frame(self):
        self.Log.append("lit" if self.Lit else "dark")
        frame = self.Frames.pop(0) if len(self.Frames) > 1 else self.Frames[0]
        if isinstance(frame, threading.Event):
            frame.wait(20)
            raise OSError("woke up late")
        if isinstance(frame, Exception):
            raise frame
        return frame

    def Close(self):
        self.Log.append("close")

    def Light(self, on):
        self.Lit = on
        self.Log.append("on" if on else "off")


class Camera(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = MakeSettings(DropFrames=2, Timeout=0.5)
        cls.Good, _ = TagPhoto(cls.S, TagScene())
        cls.Plain, _ = TagPhoto(cls.S, np.pad(np.full((2400, 1300), 150.0, np.float32), ((0, 0), (0, 1100)), constant_values=60))

    def test_the_first_frames_are_dropped_and_the_light_goes_off(self):
        black = np.zeros_like(self.Good)
        c = FakeCamera(black, black, self.Good, black)
        read = H.HeadCamera(c, self.S, c.Light).ReadTag()
        self.assertEqual((read.Kind, read.Text), ("tag", Id))
        self.assertEqual(c.Log, ["open", "on", "lit", "lit", "lit", "off", "close"])

    def test_a_camera_that_is_gone(self):
        for gone in (OSError("no such device"), H.NoPicture("The camera gave no frame.")):
            c = FakeCamera(self.Good, gone)
            read = H.HeadCamera(c, self.S, c.Light).ReadTag()
            self.assertEqual(read.Kind, "no picture")
            self.assertFalse(c.Lit)
            self.assertEqual(c.Log[-1], "close")
        c = FakeCamera(self.Good)
        c.Open = unittest.mock.Mock(side_effect=OSError("not plugged in"))
        read = H.HeadCamera(c, self.S, c.Light).ReadTag()
        self.assertEqual(read.Kind, "no picture")
        self.assertIn("not plugged in", read.Text)

    def test_a_camera_that_hangs(self):
        wake = threading.Event()
        c = FakeCamera(wake, self.Good)
        head = H.HeadCamera(c, self.S, c.Light)
        start = time.monotonic()
        read = head.ReadTag()
        self.assertEqual(read.Kind, "no picture")
        self.assertLess(time.monotonic() - start, 0.5 + 0.3)
        time.sleep(0.05)
        self.assertFalse(c.Lit)                                     # also while the camera still hangs
        start = time.monotonic()
        self.assertEqual(head.ReadTag().Kind, "no picture")         # no second thread piles up behind the first
        self.assertLess(time.monotonic() - start, 0.2)
        self.assertEqual(c.Log.count("open"), 1)
        wake.set()
        head._Worker.join(5)
        self.assertFalse(c.Lit)
        self.assertEqual(head.ReadTag().Text, Id)                   # and it works again

    def test_a_light_that_hangs_or_fails(self):
        c = FakeCamera(self.Good)
        wake = threading.Event()
        start = time.monotonic()
        self.assertEqual(H.HeadCamera(c, self.S, lambda on: wake.wait(20)).ReadTag().Kind, "no picture")
        self.assertLess(time.monotonic() - start, 0.5 + 0.3)
        wake.set()

        def Stuck(on):
            if not on:
                raise OSError("pin busy")
        head = H.HeadCamera(FakeCamera(self.Good), self.S, Stuck)
        self.assertEqual(head.ReadTag().Kind, "tag")
        self.assertIn("pin busy", head.LightFault)

    def test_a_light_that_does_not_answer_when_it_goes_off(self):
        wake = threading.Event()
        head = H.HeadCamera(FakeCamera(self.Good), self.S, lambda on: on or wake.wait(20))
        head.ReadTag()
        self.assertIn("has not answered", head.LightFault)
        wake.set()

    def test_a_light_that_comes_on_after_the_time_was_up(self):
        wake, c = threading.Event(), FakeCamera(self.Good)

        def Slow(on):
            if on:
                wake.wait(20)
            c.Light(on)
        head = H.HeadCamera(c, self.S, Slow)
        self.assertEqual(head.ReadTag().Kind, "no picture")
        wake.set()
        head._Worker.join(5)
        self.assertFalse(c.Lit)
        self.assertNotIn("lit", c.Log)                              # and no picture is taken any more

    def test_a_driver_that_ends_its_thread(self):
        c = FakeCamera(self.Good)
        c.Frame = unittest.mock.Mock(side_effect=SystemExit(3))
        self.assertEqual(H.HeadCamera(c, self.S, c.Light).ReadTag().Kind, "no picture")
        self.assertFalse(c.Lit)

    def test_no_tag_needs_every_picture_to_be_good(self):
        s = MakeSettings(DropFrames=0, Timeout=2, TagPictures=3)
        self.assertEqual(H.HeadCamera(FakeCamera(self.Plain), s).ReadTag().Kind, "no tag")
        self.assertEqual(H.HeadCamera(FakeCamera(self.Plain, self.Plain, self.Good), s).ReadTag().Kind, "tag")
        self.assertEqual(H.HeadCamera(FakeCamera(self.Plain, OSError("gone")), s).ReadTag().Kind, "no picture")

    def test_the_usb_camera_checks_what_the_driver_took(self):
        s = MakeSettings()
        for ignored in (None, cv2.CAP_PROP_AUTO_EXPOSURE, cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FOURCC):
            values = {}
            driver = unittest.mock.Mock()
            driver.isOpened.return_value = True
            driver.set.side_effect = lambda p, v: values.__setitem__(p, 3 if p == ignored else v)
            driver.get.side_effect = values.get
            driver.read.return_value = (True, np.dstack([self.Good, np.full_like(self.Good, 128)]))
            with unittest.mock.patch.object(cv2, "VideoCapture", return_value=driver):
                read = H.HeadCamera(H.UsbCamera("/dev/none", s), s).ReadTag()
            self.assertEqual(read.Kind, "tag" if ignored is None else "no picture")
            driver.release.assert_called()
            self.assertEqual(values[cv2.CAP_PROP_EXPOSURE], s.Exposure)
        driver.isOpened.return_value = False
        with unittest.mock.patch.object(cv2, "VideoCapture", return_value=driver):
            self.assertEqual(H.HeadCamera(H.UsbCamera("/dev/none", s), s).ReadTag().Kind, "no picture")


# ---------------------------------------------------------------- drawing stencils
def Bent(outline, corner, dx, dy):
    """The outline with one edge moved: the corner and the next one."""
    out = [list(p) for p in outline]
    for i in (corner, (corner + 1) % len(out)):
        out[i][0] += dx
        out[i][1] += dy
    return out


def StencilScene(outlines, spots=(), hole=35.0, solid=170.0, shift=Shift):
    """A stencil from above. spots: (x, y, width, height or None for a disc, gray), on the mask."""
    n = int(2 * Half / Cell)
    big = np.full((n, n), solid, np.float32)
    mid = (n - 1) / 2

    def Cells(points):
        return np.round((np.array(points, float) / Cell + mid) * 256).astype(np.int32)
    for o in outlines:
        points = []
        for (x0, y0, bulge), (x1, y1, _) in zip(o, o[1:] + o[:1]):
            points.append((x0, y0))
            if bulge:                                               # by halving the arc, unlike the module
                def Halve(a, b, k, depth):
                    if depth == 0:
                        return []
                    m = ((a[0] + b[0]) / 2 + k * (b[1] - a[1]) / 2, (a[1] + b[1]) / 2 - k * (b[0] - a[0]) / 2)
                    h = math.tan(math.atan(k) / 2)
                    return Halve(a, m, h, depth - 1) + [m] + Halve(m, b, h, depth - 1)
                points += Halve((x0, y0), (x1, y1), bulge, 5)
        cv2.fillPoly(big, [Cells(np.array(points) + shift)], hole, shift=8, lineType=cv2.LINE_AA)
    for x, y, w, h, gray in spots:
        if h is None:
            cv2.circle(big, tuple(int(v) for v in Cells([x, y])), int(w / 2 / Cell * 256), gray, -1, shift=8, lineType=cv2.LINE_AA)
        else:
            cv2.fillPoly(big, [Cells([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)])],
                         gray, shift=8, lineType=cv2.LINE_AA)
    return big


def Box(x0, y0, x1, y1):
    return [[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]]


def Circle(x, y, r):
    return [[x - r, y, 1], [x + r, y, 1]]


Sides = [Box(-20, -12, -6, 12), Box(16, -12, 22, 12)]   # two large openings, with a small one between them


def Shots(scene, s, centers=None, seed=1, **how):
    return [(Photo(scene, s, HeadFor(c, s), seed=seed + i, **how), HeadFor(c, s)) for i, c in enumerate(centers or Centers)]


class StencilCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = MakeSettings()
        cls.CleanScene = StencilScene(Design)
        cls.Clean = Shots(cls.CleanScene, cls.S, seed=50)

    def Check(self, scene, reference=True, s=None, outlines=None, centers=None, **how):
        s = s or self.S
        return H.CheckStencil(Shots(scene, s, centers, **how), outlines or Design, Shift, s, self.Clean if reference is True else reference)

    def assertNothing(self, result):
        self.assertEqual((result.Kind, result.Findings, result.Checked), ("nothing seen", [], 1.0), result)

    def test_a_clean_mask(self):
        for reference in (True, None):
            result = self.Check(self.CleanScene, reference)
            self.assertNothing(result)
            self.assertEqual(result.NotChecked, [])
            self.assertIn("No debris of 0.2 mm or more seen from above", result.Text)
            self.assertNotRegex(result.Text, r"(is|mask) clean")
            self.assertNothing(self.Check(self.CleanScene, reference, blur=0.12, noise=5, maskAt=(-1.1, 0.8), turn=1.8))
        json.dumps(result._asdict())

    def test_a_clean_mask_that_lies_beside_its_place(self):
        for maskAt, turn in (((1, 0), 0), ((0, -1), 0), ((-0.7, 0.7), 1.0), ((1.0, 1.0), -2.0)):
            for reference in (True, None):
                with self.subTest(maskAt=maskAt, turn=turn, reference=bool(reference)):
                    result = self.Check(self.CleanScene, reference, maskAt=maskAt, turn=turn)
                    self.assertNothing(result)
                    self.assertLess(math.dist(result.Shift, maskAt), 0.06)
                    self.assertAlmostEqual(result.Turn, turn, delta=0.1)

    def test_debris(self):
        for reference in (True, None):
            for size, kind in ((0.1, "nothing seen"), (0.3, "log"), (0.6, "hold")):
                for place in ((-15.0, -3.0), (8.0, -4.2)):
                    with self.subTest(size=size, place=place, reference=bool(reference)):
                        result = self.Check(StencilScene(Design, [(*place, size, None, 150)]), reference, maskAt=(0.5, -0.3))
                        self.assertEqual(result.Kind, kind, result)
                        if kind != "nothing seen":
                            [found] = result.Findings
                            self.assertEqual(found["What"], "debris")
                            self.assertLess(math.dist(found["At"], place), 0.15)
                            self.assertAlmostEqual(found["Size"], size, delta=0.09)

    def test_debris_on_an_edge(self):
        edge = 4 + Shift[1]                                         # an upper edge of the left opening, on the mask
        for x, y, w, h, gray in ((-7.0, edge, 0.7, None, 160), (-7.0, edge - 0.1, 1.2, 0.3, 160), (-7.0, edge + 0.2, 0.7, None, 40)):
            for reference in (True, None):
                with self.subTest(w=w, h=h, gray=gray, reference=bool(reference)):
                    result = self.Check(StencilScene(Design, [(x, y, w, h, gray)]), reference)
                    self.assertEqual(result.Kind, "hold", result)
                    self.assertEqual({f["What"] for f in result.Findings}, {"debris"})

    def test_a_thin_fiber_across_an_opening(self):
        result = self.Check(StencilScene(Design, [(-17, -1, 0.12, 8, 170)]))
        self.assertEqual(result.Kind, "hold", result)
        self.assertGreater(result.Findings[0]["Size"], 6)

    def test_debris_in_the_overlap_is_found_once(self):
        result = self.Check(StencilScene(Design, [(-4, -4, 0.6, None, 150), (6, -4, 0.6, None, 150)]))
        self.assertEqual(len(result.Findings), 2, result)

    def test_a_moved_edge(self):
        for name, opening, corner, direction in (("left side", 0, 5, (1, 0)), ("bottom", 0, 0, (0, -1)), ("tab", 1, 4, (-1, 0))):
            for size, kind in ((0.2, "log"), (0.4, "hold")):
                for reference in (True, None):
                    with self.subTest(name, size=size, reference=bool(reference)):
                        outlines = list(Design)
                        outlines[opening] = Bent(Design[opening], corner, size * direction[0], size * direction[1])
                        result = self.Check(StencilScene(outlines), reference, maskAt=(0.4, 0.2))
                        if kind == "log":                           # it lies right on the lower limit
                            self.assertIn(result.Kind, ("log", "nothing seen"), result)
                            self.assertLess(max([f["Size"] for f in result.Findings if f["What"] == "edge"] or [0]), 0.25)
                        else:
                            self.assertEqual(result.Kind, "hold", result)
                            [found] = [f for f in result.Findings if f["What"] == "edge"]
                            self.assertAlmostEqual(found["Size"], size, delta=0.05)

    def test_a_whole_opening_that_has_moved(self):
        outlines = [LeftOpening, [[x + 0.4, y, b] for x, y, b in RightOpening]]
        result = self.Check(StencilScene(outlines))
        self.assertEqual(result.Kind, "hold", result)

    def test_a_torn_edge(self):
        """A piece of the stencil is gone, farther than an edge is looked for."""
        result = self.Check(StencilScene(Design, [(-7, 4, 6, 4, 35)]))
        self.assertEqual(result.Kind, "hold", result)

    def test_a_print_that_differs_from_its_drawing(self):
        """The clean picture shows the same edge, but the design does not."""
        printed = StencilScene([Bent(LeftOpening, 5, 0.4, 0), RightOpening])
        result = self.Check(printed, Shots(printed, self.S, seed=9))
        self.assertEqual((result.Kind, result.Findings[0]["Against"]), ("hold", "design"), result)

    def test_debris_that_was_there_before_is_in_the_clean_picture(self):
        scene = StencilScene(Design, [(-15, -3, 0.6, None, 150)])
        self.assertNothing(self.Check(scene, Shots(scene, self.S, seed=9)))
        self.assertEqual(self.Check(self.CleanScene, Shots(scene, self.S, seed=9)).Kind, "hold")    # a wrong clean picture shows

    def test_what_lies_outside_the_pictures_is_not_checked(self):
        for reference in (True, None):
            result = self.Check(StencilScene(Design, [(20, 0, 1.0, None, 150)]), reference, centers=Centers[:1])
            self.assertEqual(result.Kind, "nothing seen")           # the debris is on the other side
            self.assertTrue(0.4 < result.Checked < 0.9, result.Checked)
            self.assertIn("Not checked", result.Text)
            box = [g for g in result.NotChecked if g["What"] == "area"][0]["Box"]
            self.assertGreater(box[2], 24)

    def test_no_clean_picture_from_the_same_place(self):
        result = self.Check(self.CleanScene, self.Clean[:1])
        self.assertLess(result.Checked, 0.9)
        self.assertEqual(result.Kind, "nothing seen")
        away = [(self.CleanScene, (-9.0, 0.0)), (self.CleanScene, (9.0, 0.0))]
        away = [Shots(scene, self.S, [c])[0] for scene, c in away]
        result = self.Check(self.CleanScene, away)
        self.assertEqual((result.Kind, result.Checked), ("not compared", 0))

    def test_one_edge_alone_cannot_be_judged(self):
        """The picture shows one straight edge. Nothing tells a moved edge from a moved mask."""
        s = MakeSettings()
        square = [[[-30, -20, 0], [30, -20, 0], [30, 20, 0], [-30, 20, 0]]]
        result = H.CheckStencil(Shots(StencilScene(square), s, [(0, 20)]), square, Shift, s)
        self.assertIn("edge as a whole", [g["What"] for g in result.NotChecked])
        self.assertIn("only the shape", result.Text)

    def test_another_stencil_is_not_compared(self):
        other = [[[-20, -30, 0], [-8, -30, 0], [-8, 30, 0], [-20, 30, 0]], [[5, -30, 0], [9, -30, 0], [9, 30, 0], [5, 30, 0]]]
        for scene, kind in ((StencilScene(other), "not compared"), (StencilScene([]), "no picture")):
            result = self.Check(scene)
            self.assertEqual((result.Kind, result.Findings), (kind, []), result)
        self.assertEqual(self.Check(self.CleanScene, Shots(StencilScene(other), self.S)).Kind, "not compared")

    def test_a_mask_far_from_its_place(self):
        self.assertEqual(self.Check(self.CleanScene, maskAt=(6, 0)).Kind, "not compared")

    def test_too_little_contrast(self):
        self.assertEqual(self.Check(StencilScene(Design, hole=158)).Kind, "not compared")

    def Both(self, design, now, kinds, references=(True, None), **how):
        """Check another design, with a clean picture and without. Returns the findings of each."""
        clean, out = Shots(StencilScene(design), self.S, seed=70), []
        for reference in references:
            with self.subTest(reference=bool(reference)):
                result = self.Check(now, clean if reference else None, outlines=design, **how)
                self.assertIn(result.Kind, kinds, result)
                self.assertEqual(result.Checked, 1.0)
                out.append(result.Findings)
        return out

    def test_a_film_over_whole_openings(self):
        """It changes only the gray of the opening, and no edge moves."""
        self.assertEqual(self.Check(StencilScene(Design, hole=100)).Kind, "hold")
        left = StencilScene(Design)
        part = left[:, :left.shape[1] // 2]
        part[part < 60] = 100
        for found in self.Both(Design, left, ["hold"]):
            self.assertGreater(found[0]["Size"], 15)
            self.assertLess(found[0]["At"][0], 0)

    def test_debris_that_lies_half_on_an_edge(self):
        """Where it crosses the edge it has the edge's own gray."""
        edge = 4 + Shift[1]
        for width in (0.3, 0.12):
            for found in self.Both(Design, StencilScene(Design, [(-7, edge, width, 0.9, 100)]), ["hold"]):
                self.assertAlmostEqual(found[0]["Size"], 0.9, delta=0.12)

    def test_debris_on_a_short_edge(self):
        design = Sides + [Box(4, -2, 5.8, -0.2)]
        for size in (0.6, 0.8):
            spot = (4.9 + Shift[0], -2 + Shift[1], size, None, 165)
            for found in self.Both(design, StencilScene(design, [spot]), ["hold"]):
                self.assertAlmostEqual(found[0]["Size"], size, delta=0.1)

    def test_debris_that_is_almost_as_dark_as_the_opening(self):
        for gray in (75, 80):
            [found] = self.Check(StencilScene(Design, [(-15, -3, 0.55, None, gray)])).Findings
            self.assertAlmostEqual(found["Size"], 0.55, delta=0.06)

    def test_a_tilted_edge_and_a_moved_corner(self):
        for low in ([[4, -2, 0], [12, -2.4, 0]], [[4, -2.5, 0], [12, -1.5, 0]]):
            now = StencilScene(Sides + [low + [[12, 0, 0], [4, 0, 0]]])
            for found in self.Both(Sides + [Box(4, -2, 12, 0)], now, ["hold"]):
                self.assertEqual({f["What"] for f in found}, {"edge"})

    def test_the_end_of_a_narrow_slot(self):
        for found in self.Both(Sides + [Box(4, -8, 4.4, 8)], StencilScene(Sides + [Box(4, -8, 4.4, 7.6)]), ["hold"]):
            self.assertAlmostEqual(found[0]["Size"], 0.4, delta=0.05)

    def test_small_openings(self):
        """A tenth of a millimeter is no finding, also where the opening is small. A clean one is none at all."""
        for design, now in (([Circle(-8, 0, 0.5), Circle(0, 3, 0.5), Circle(8, -2, 0.5)], None),
                            ([Box(-10, -8, -9.6, 8), Box(3, -8, 3.4, 8)], None),
                            (Sides + [Box(4, -2, 5.5, -0.5)], Sides + [Box(4.1, -2, 5.5, -0.5)]),
                            (Sides + [Circle(8, 0, 1.5)], Sides + [Circle(8, 0, 1.4)])):
            self.assertEqual(self.Both(design, StencilScene(now or design), ["nothing seen"]), [[], []])

    def test_a_curve_drawn_with_many_short_lines(self):
        a = np.linspace(0, 2 * math.pi, 1200, endpoint=False)
        design = Sides[:1] + [[[8 + 8 * math.cos(t), 8 * math.sin(t), 0] for t in a]]
        now = Sides[:1] + [[[x + 0.2, y, 0] for x, y, _ in design[1]]]
        for found in self.Both(design, StencilScene(now), ["log"]):
            self.assertEqual({f["What"] for f in found}, {"edge"})
        self.Both(design, StencilScene(design), ["nothing seen"], (None,))

    def test_two_parallel_edges_judge_each_other(self):
        design = [Box(-30, 8, 30, 12)]
        result = self.Check(StencilScene([Box(-30, 8, 30, 12.5)]), None, outlines=design, centers=[(0, 0)])
        self.assertEqual((result.Kind, result.Findings[0]["What"]), ("hold", "edge"), result)

    def test_a_design_whose_drawing_makes_no_sense(self):
        for bad in ([[0, 0, 0]], [[0, 0, 0], [1, 0, 0]], [[0, 0, 0]] * 4):
            result = self.Check(self.CleanScene, None, outlines=Design + [bad])
            self.assertEqual((result.Kind, result.Checked), ("not compared", 0), result)

    def test_a_design_without_a_drawing(self):
        for outlines, shift in ((None, None), ([], [0, 0]), (Design, None)):
            self.assertEqual(H.CheckStencil(self.Clean, outlines, shift, self.S).Kind, "not compared")

    def test_a_bad_picture_says_nothing_about_the_mask(self):
        black = np.zeros_like(self.Clean[0][0])
        bad = [self.Clean[0], (black, self.Clean[1][1])]
        self.assertEqual(H.CheckStencil(bad, Design, Shift, self.S).Kind, "no picture")
        self.assertEqual(H.CheckStencil([], Design, Shift, self.S).Kind, "no picture")
        self.assertEqual(H.CheckStencil(self.Clean, Design, Shift, self.S, bad).Kind, "not compared")

    def test_a_dimmer_light_a_turned_camera_and_a_bright_background(self):
        self.assertNothing(self.Check(StencilScene(Design, hole=25, solid=120)))
        turned = MakeSettings(PictureTurn=94)
        centers = [(x, y) for x in (-15.0, 0.0, 15.0) for y in (0.0,)]
        clean = Shots(self.CleanScene, turned, centers, seed=9)
        self.assertNothing(self.Check(self.CleanScene, clean, turned, centers=centers, maskAt=(0.5, 1)))
        bright = MakeSettings(OpeningsDark=False)
        scene = StencilScene(Design, hole=200, solid=60)
        self.assertNothing(self.Check(scene, None, bright))
        spotted = StencilScene(Design, [(-15, -3, 0.6, None, 80)], hole=200, solid=60)
        self.assertEqual(self.Check(spotted, Shots(scene, bright, seed=9), bright).Kind, "hold")


# ---------------------------------------------------------------- the geometry, settings and saved pictures
class Geometry(unittest.TestCase):
    def test_a_pixel_on_the_mask_by_hand(self):
        s = MakeSettings(CameraOffset=[5, 70], MaskCenter=[300, 100], MmPerPixel=0.04, OpticalCenter=[640, 400])
        # The camera stands 65.25 mm in front of the mask's center: machine Y is 165.25 there, and the drawing's y is -65.25.
        m = H.ToMask([295, 95.25], s)
        for pixel, want in (((640, 400), (0, -65.25)), ((740, 400), (4, -65.25)), ((640, 300), (0, -61.25))):
            np.testing.assert_allclose(H.Apply(m, [pixel])[0], want, atol=1e-9)
        # The mask lies with its ear to the right. Its drawing's bottom is there, so what is right of the center is below it.
        m = H.ToMask([300, 30], MakeSettings(CameraOffset=[5, 70], MaskCenter=[300, 100], MaskAngle=0))
        np.testing.assert_allclose(H.Apply(m, [(639.5, 399.5)])[0], (0, -5), atol=1e-9)

    def test_arcs(self):
        circle = H.Flat([[-2, 0, 1], [2, 0, 1]])
        np.testing.assert_allclose(np.hypot(*circle.T), 2, atol=1e-9)
        self.assertGreater(len(circle), 60)
        corner = H.Flat(RightOpening)                               # the arc bulges out of the opening's corner
        self.assertTrue(any(np.allclose(p, (20 + 4 * math.sin(math.pi / 4), -6 - 4 * math.cos(math.pi / 4))) for p in corner) or
                        np.min(np.abs(np.hypot(corner[:, 0] - 20, corner[:, 1] + 6) - 4)) < 1e-9)
        self.assertLess(corner[(corner[:, 0] > 20.1) & (corner[:, 0] < 23.9)][:, 1].max(), -6)

    def test_direction_of_the_outline_does_not_matter(self):
        backward = [[x, y, 0] for x, y, _ in LeftOpening[::-1]]
        a, b = H.Drawing([LeftOpening], Shift), H.Drawing([backward], Shift)
        self.assertEqual({tuple(np.round((*p, *n), 6) + 0.0) for p, n in zip(a.Points, a.Normals)},
                         {tuple(np.round((*p, *n), 6) + 0.0) for p, n in zip(b.Points, b.Normals)})


class SettingsFile(unittest.TestCase):
    def test_wrong_values_are_refused(self):
        for change in ({"MmPerPixel": 0}, {"MmPerPixel": "0.04"}, {"MmPerPixel": True}, {"Timeout": float("nan")}, {"DropFrames": -1},
                       {"TagPictures": 0}, {"PictureSize": [1280]}, {"PictureSize": [1280.5, 800]}, {"Format": "x"}, {"OpeningsDark": 1},
                       {"DebrisLog": 0.6}, {"EdgeHold": 0.9}, {"MaxTurn": 40}, {"MaxOverexposed": 1}, {"CameraOffset": None}):
            with self.subTest(change), self.assertRaises(ValueError):
                MakeSettings(**change)
        for name in Example:
            if name != "About":
                with self.subTest(name), self.assertRaises(ValueError):
                    H.Settings({k: v for k, v in Example.items() if k != name})

    def test_saved_pictures(self):
        with tempfile.TemporaryDirectory(prefix="Bilder \u00fc ") as folder:
            good, text, settings = (os.path.join(folder, n) for n in ("tag.png", "text.png", "settings.json"))
            cv2.imencode(".png", TagPhoto(MakeSettings(), TagScene())[0])[1].tofile(good)
            with open(text, "w") as f:
                f.write("no picture")
            with open(settings, "w") as f:
                json.dump(Example, f)

            def Run(*args):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    return H.Main(["--settings", *args]), out.getvalue()
            code, out = Run(settings, good)
            self.assertEqual(code, 0)
            self.assertIn(Id, out)
            code, out = Run(settings, text, os.path.join(folder, "gone.png"))
            self.assertEqual((code, out.count("no picture,")), (1, 2))
            self.assertEqual(Run(text, good)[0], 2)


if __name__ == "__main__":
    unittest.main()
