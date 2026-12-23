"""Capture and fit for the thickness gauge's desk test (issue #557; docs/sensors/THICKNESS_GAUGE.md).

Grabs raw frames from the gauge camera, fits the two reflected lines, and turns their spacing
into a layer thickness with the formulas of tools/thickness_gauge_calc.py (imported, never
retyped). Needs OpenCV, numpy and scipy.

    python tools/thickness_gauge_capture.py --selftest          # no camera, about 1 minute

    python tools/thickness_gauge_capture.py new  --session DIR --camera N    # once per session
    python tools/thickness_gauge_capture.py live --session DIR               # numbers for aligning
    python tools/thickness_gauge_capture.py run SERIES --session DIR         # one step of the doc
    python tools/thickness_gauge_capture.py set  --session DIR NAME=VALUE    # correct an answer
    python tools/thickness_gauge_capture.py refit --session DIR [SERIES]     # from the saved frames
    python tools/thickness_gauge_capture.py summary --session DIR            # G1 to G9

SERIES, in the order of the doc's section 12: linearity, balance, mark, glass, check, slab,
static, placements, spots, focus-s2, focus-n1, s4, s1, s3, w1, thin.

The script names each manual step and waits. It never switches the laser, never opens a serial
port and never moves anything. A session folder holds one folder per series with the raw frames
(PNG, lossless), frames.csv and series.json. Keep it on a local disk outside the repo.

Picture layout: the lines run along the sensor's long side, so along the rows. Each picture
column is one fit across both lines. "Row" is therefore the position across the lines. The top
surface's line is the one nearer the laser's side; --top says whether that is the low rows
(the default) or the high rows of the picture.
"""

import argparse
import csv
import json
import math
import os
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")  # the camera opens much faster

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy.signal import find_peaks  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import thickness_gauge_calc as Calc  # noqa: E402

# ---------------------------------------------------------------------------
# Inputs. The optics come from the calculator; only the script's own choices are here.
# ---------------------------------------------------------------------------
P = Calc.Derived()
IDes = round(Calc.Deg(math.atan(P["NFilm"])))       # design incidence, deg, as in the calculator
NaN = float("nan")
GaussFwhm = 2.0 * math.sqrt(2.0 * math.log(2.0))    # FWHM of a Gaussian of sigma 1

Width, Height = P["SensorPx"]
FullScale = 2 ** P["BitDepth"] - 1                  # a pixel at this count is saturated
UmPerPx = P["PixelUm"] / P["Mag"]                   # nominal, until C1 gives the real scale
WantCols = int(round(P["LineLenMm"] * 1000.0 / UmPerPx))    # columns of line used per frame
FwhmPx = P["LineFwhm"] / UmPerPx                    # line width at focus

FitMaxIter = 60
MaxTurnDeg = 10.0           # largest turn of the lines in the picture that is searched
MinPeakCounts = 1.0         # a line needs this mean height over the columns, counts
MinPeakRatio = 0.02         # and this fraction of the brightest line (the doc goes to 20:1)
MinColumnCounts = 1.5       # and this height in a single column's fit, counts
ClipSigmas = 5.0            # columns further than this off their straight line are failed fits
MinGoodPart = 0.5           # doc section 5: fewer good columns than this is norange
Window = (0.5, 1.5)         # doc section 2: accepted range, in nominal thicknesses

DropFrames = 5              # thrown away after a settings change or a wait: ASSUMED enough
Fps = 10                    # YUY2 at 1280 x 800 (doc section 4)
GainMin = 0.0               # OpenCV cannot ask a control for its range: ASSUMED minimum
GammaNeutral = 100.0        # UVC gives gamma in hundredths, so 100 is 1.0: ASSUMED for this camera
SharpnessOff = 0.0

MarkPx = 2.0                # doc step 6: the top line sits on the mark within this
MarkFwhm = 0.10             # and its width matches S2's within this part
LinearLimit = 0.05          # doc step 3
SweepMm = 0.2               # doc step 10, focus sweep
SweepTolMm = 0.05           # how far the measured stage move may be from it

Limits = {                  # doc section 12, pass/fail table
    "G1Um": 2.5, "G2PlacementUm": 1.0, "G2StaticUm": 0.5, "G3Part": 0.5, "G3Ms": 10.0,
    "G4Um": 2.0, "G5Um": 60.0, "G8Index": 0.005, "G9Um": 0.3,
}
# G9 on the 1 mm slab: the lens is not telecentric, so a 0.2 mm move alone changes S by 0.18 %,
# which is 1.4 um there. The slab therefore gets S2's limit as a part of S.
Limits["G9Part"] = Limits["G9Um"] / Calc.Spacing(P["DNominal"], IDes, P["NFilm"])


class GaugeError(Exception):
    """A problem the operator has to solve; printed without a traceback."""


# ---------------------------------------------------------------------------
# The fit (section 5 of the doc)
# ---------------------------------------------------------------------------
def GaussModel(Par, X):
    """Two Gaussians of one 1/e2 radius plus an offset, as the calculator's FitTwo, for many
    columns at once. Par is (n, 6): A1, C1, A2, C2, W, B; X is (n, k). Returns model, Jacobian."""
    A1, C1, A2, C2, W, B = [Par[:, K, None] for K in range(6)]
    U1, U2 = (X - C1) / W, (X - C2) / W
    G1, G2 = np.exp(-2.0 * U1 ** 2), np.exp(-2.0 * U2 ** 2)
    Jac = np.stack([G1, 4.0 * A1 * G1 * U1 / W, G2, 4.0 * A2 * G2 * U2 / W,
                    4.0 * (A1 * G1 * U1 ** 2 + A2 * G2 * U2 ** 2) / W, np.ones_like(X)], axis=2)
    return A1 * G1 + A2 * G2 + B, Jac


def FitColumns(X, Y, Start):
    """Levenberg-Marquardt on every column at once. Returns Par, rms residual and converged."""
    Par = np.array(Start, dtype=float)
    N, K = X.shape
    Lam = np.full(N, 1e-3)
    Done = np.zeros(N, bool)
    Model, Jac = GaussModel(Par, X)
    Cost = np.sum((Y - Model) ** 2, axis=1)
    Eye = np.eye(6)
    for _ in range(FitMaxIter):
        Hess = np.einsum("nki,nkj->nij", Jac, Jac)
        Grad = np.einsum("nki,nk->ni", Jac, Y - Model)
        Diag = np.einsum("nii->ni", Hess) + 1e-12
        Step = np.linalg.solve(Hess + (Lam[:, None] * Diag)[:, :, None] * Eye, Grad[:, :, None])[:, :, 0]
        Try = np.where(Done[:, None], Par, Par + Step)
        Try[:, 4] = np.clip(np.abs(Try[:, 4]), 0.2, 50.0)
        Try[:, [1, 3]] = np.clip(Try[:, [1, 3]], X.min() - 5.0, X.max() + 5.0)
        TryModel, TryJac = GaussModel(Try, X)
        TryCost = np.sum((Y - TryModel) ** 2, axis=1)
        Better = (TryCost <= Cost) & ~Done
        Small = np.max(np.abs(Try - Par)[:, [1, 3, 4]], axis=1) < 1e-6
        Par[Better], Cost[Better] = Try[Better], TryCost[Better]
        Model[Better], Jac[Better] = TryModel[Better], TryJac[Better]
        Lam = np.where(Better, np.maximum(Lam * 0.2, 1e-9), np.minimum(Lam * 5.0, 1e9))
        Done |= Small
        if Done.all():
            break
    return Par, np.sqrt(Cost / max(K - 6, 1)), Done


def Shear(Img, Cols, Center, Slope, Fill):
    """Profile across the lines, averaged over Cols along the slope. Index = row at Center."""
    H = Img.shape[0]
    Rows = np.arange(H)[:, None] + np.round(Slope * (Cols - Center)).astype(int)[None, :]
    In = (Rows >= 0) & (Rows < H)
    Val = np.where(In, Img[np.clip(Rows, 0, H - 1), Cols[None, :]], Fill)
    return Val.mean(axis=1)


def FindLines(Img, Want, Top, Roi=None):
    """Find the bright stretch, the slope and the lines. Returns a dict, or None for no line."""
    H, W = Img.shape
    X0, X1, Y0, Y1 = Roi if Roi else (0, W, 0, H)
    Smooth = cv2.GaussianBlur(Img.astype(np.float32), (0, 0), FwhmPx / GaussFwhm)
    Fill = float(np.median(Smooth[Y0:Y1:4, X0:X1:4]))
    Smooth = Smooth - Fill
    Smooth[:Y0], Smooth[Y1:] = 0.0, 0.0
    # The brightest stretch of Want columns; a single hot pixel cannot pull a box this long
    Env = np.zeros(W)
    Env[X0:X1] = Smooth[:, X0:X1].max(axis=0)
    Box = np.convolve(Env, np.ones(Want), mode="same")
    Center = int(np.argmax(Box))
    Cols = np.arange(max(X0, Center - Want // 2), min(X1, Center - Want // 2 + Want))
    # Slope: the shear that gives the sharpest profile, coarse then fine
    Sparse = Cols[::8]
    Best = 0.0
    for Span, StepDeg in ((MaxTurnDeg, 0.5), (0.6, 0.1)):
        Mid = Best
        Slopes = np.tan(np.radians(np.arange(-Span, Span + 1e-9, StepDeg)) + math.atan(Mid))
        Best = max(Slopes, key=lambda M: float(np.sum(Shear(Smooth, Sparse, Center, M, 0.0) ** 2)))
    Prof = Shear(Smooth, Cols, Center, Best, 0.0)
    Noise = 1.4826 * float(np.median(np.abs(Prof - np.median(Prof))))
    Floor = max(MinPeakCounts, 8.0 * Noise, MinPeakRatio * float(Prof.max()))
    Peaks, _ = find_peaks(Prof, height=Floor, prominence=Floor)
    if len(Peaks) == 0:
        return None
    if Top == "high":
        Peaks = Peaks[::-1]
    return {"Center": Center, "Cols": Cols, "Slope": float(Best), "Peaks": Peaks.astype(float),
            "Fill": Fill}


def FitFrame(Img, Want, Top="low", Roi=None):
    """Fit one picture (uint8 counts). Lengths in px. s_px is the spacing square to the lines;
    a peak is the 90th percentile over the columns of a line's height above the background. With
    one line in the picture, top_row, top_peak and fwhm_px are that line's."""
    Out = {"state": "norange", "reason": "", "s_px": NaN, "s_sem_px": NaN, "scatter_px": NaN, "slope_deg": NaN,
           "top_row": NaN, "fwhm_px": NaN, "top_peak": NaN, "electrode_peak": NaN, "ratio": NaN,
           "cols": Want, "cols_good": 0, "cols_saturated": 0, "cols_failed": Want, "max_count": int(Img.max()),
           "line_count": 0, "other_lines_px": ""}
    Found = FindLines(Img, Want, Top, Roi)
    if Found is None:
        Out["reason"] = "no line"
        return Out
    Peaks, Cols, Center, Slope = Found["Peaks"], Found["Cols"], Found["Center"], Found["Slope"]
    Out["line_count"] = len(Peaks)
    # Rows are given at the picture's middle column, which does not move with the bright stretch
    ToMiddle = 0.5 * Img.shape[1] - Center
    Out["top_row"] = float(Peaks[0]) + Slope * ToMiddle
    Out["slope_deg"] = math.degrees(math.atan(Slope))
    if len(Peaks) < 2:
        Out["reason"] = "one line"
        Prof = Shear(Img.astype(float) - Found["Fill"], Cols, Center, Slope, 0.0)
        Out["top_peak"], Out["fwhm_px"] = HalfWidth(Prof, int(Peaks[0]))
        return Out
    Turn = math.cos(math.atan(Slope))
    Out["other_lines_px"] = " ".join("%.2f" % (abs(R - Peaks[0]) * Turn) for R in Peaks[2:])
    # Rows used around the two lines, relative to the first one. A third line gets cut off halfway.
    Reach = int(math.ceil(2.2 * FwhmPx))
    Gap = int(round(Peaks[1] - Peaks[0]))
    Rel = np.union1d(np.arange(-Reach, Reach + 1), Gap + np.arange(-Reach, Reach + 1))
    if len(Peaks) > 2:
        Half = 0.5 * (Peaks[2] + Peaks[1]) - Peaks[0]
        Rel = Rel[Rel < Half] if Gap > 0 else Rel[Rel > Half]
    H = Img.shape[0]
    Sigma = FwhmPx / GaussFwhm
    First = np.round(Peaks[0] + Slope * (Cols - Center)).astype(int)
    Rows = First[:, None] + Rel[None, :]
    Inside = (Rows.min(axis=1) >= 0) & (Rows.max(axis=1) < H)
    Raw = Img[np.clip(Rows, 0, H - 1), Cols[:, None]]
    Y = Raw.astype(float)
    X = Rows.astype(float)
    Pred1 = Peaks[0] + Slope * (Cols - Center)
    Pred2 = Pred1 + (Peaks[1] - Peaks[0])
    Base = np.full(len(Cols), Found["Fill"])
    Near1 = np.abs(X - Pred1[:, None]) < 1.5
    Near2 = np.abs(X - Pred2[:, None]) < 1.5
    Amp1 = np.maximum(np.max(np.where(Near1, Y, -1.0), axis=1) - Base, 1.0)
    Amp2 = np.maximum(np.max(np.where(Near2, Y, -1.0), axis=1) - Base, 1.0)
    Par, Rms, Done = FitColumns(X, Y, np.stack(
        [Amp1, Pred1, Amp2, Pred2, np.full(len(Cols), 2.0 * Sigma), Base], axis=1))
    Fwhm = Par[:, 4] * math.sqrt(2.0 * math.log(2.0))
    Limit = np.maximum(MinColumnCounts, 2.0 * Rms)
    Sat = (Raw >= FullScale).any(axis=1) & Inside
    Good = (Inside & ~Sat & Done & (Par[:, 0] > Limit) & (Par[:, 2] > Limit)
            & (Fwhm > 0.4 * FwhmPx) & (Fwhm < 3.0 * FwhmPx)
            & (np.abs(Par[:, 1] - Pred1) < 2.5) & (np.abs(Par[:, 3] - Pred2) < 2.5))
    Out["cols_saturated"] = int(Sat.sum())
    # Two straight lines with one slope; columns far off either line are dropped as failed fits
    Xc = Cols - float(Center)
    C1, C2 = Par[:, 1], Par[:, 3]
    A1 = A2 = M = 0.0
    for _ in range(6):
        if Good.sum() < 10:
            break
        A1, A2, M = CommonSlope(Xc[Good], C1[Good], C2[Good])
        R1, R2 = C1 - A1 - M * Xc, C2 - A2 - M * Xc
        Lim1 = ClipSigmas * max(1.4826 * float(np.median(np.abs(R1[Good]))), 0.02)
        Lim2 = ClipSigmas * max(1.4826 * float(np.median(np.abs(R2[Good]))), 0.02)
        Keep = Good & (np.abs(R1) < Lim1) & (np.abs(R2) < Lim2)
        if Keep.sum() == Good.sum():
            break
        Good = Keep
    Out["cols_good"] = int(Good.sum())
    Out["cols_failed"] = Want - Out["cols_good"] - Out["cols_saturated"]
    if Good.sum() < MinGoodPart * Want or Good.sum() < 10:
        Out["reason"] = "saturated" if Out["cols_saturated"] > 0.5 * Want else "too few good columns"
        return Out
    Turn = math.cos(math.atan(M))
    Off = (C2 - C1 - (A2 - A1))[Good] * Turn
    Out.update(state="ok", s_px=abs(A2 - A1) * Turn, slope_deg=math.degrees(math.atan(M)), top_row=A1 + M * ToMiddle,
               scatter_px=float(Off.std()), s_sem_px=float(Off.std() / math.sqrt(Good.sum())),
               fwhm_px=float(np.median(Fwhm[Good])) * Turn,
               top_peak=float(np.percentile(Par[Good, 0], 90)),
               electrode_peak=float(np.percentile(Par[Good, 2], 90)),
               ratio=float(Par[Good, 0].sum() / Par[Good, 2].sum()))
    return Out


def CommonSlope(X, Y1, Y2):
    """Least squares of Y1 = A1 + M X and Y2 = A2 + M X with one slope M."""
    Dx = X - X.mean()
    M = np.sum(Dx * (Y1 - Y1.mean() + Y2 - Y2.mean())) / (2.0 * np.sum(Dx ** 2))
    return Y1.mean() - M * X.mean(), Y2.mean() - M * X.mean(), M


def HalfWidth(Prof, Peak):
    """Height and full width at half height of the peak near index Peak, by interpolation."""
    Lo, Hi = max(0, Peak - 2), min(len(Prof), Peak + 3)
    Peak = Lo + int(np.argmax(Prof[Lo:Hi]))
    Half = 0.5 * Prof[Peak]
    Edges = []
    for Step in (-1, 1):
        K = Peak
        while 0 < K < len(Prof) - 1 and Prof[K] > Half:
            K += Step
        Fall = Prof[K - Step] - Prof[K]
        Edges.append(K - Step * ((Half - Prof[K]) / Fall if Fall > 0 else 0.0))
    return float(Prof[Peak]), float(Edges[1] - Edges[0])


# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------
# Every control OpenCV can ask a UVC camera for. All are read back and saved with each series.
ControlNames = ("AUTO_EXPOSURE", "EXPOSURE", "GAIN", "GAMMA", "SHARPNESS", "BRIGHTNESS", "CONTRAST",
                "SATURATION", "HUE", "BACKLIGHT", "MONOCHROME", "AUTO_WB", "WB_TEMPERATURE",
                "WHITE_BALANCE_BLUE_U", "WHITE_BALANCE_RED_V", "AUTOFOCUS", "FOCUS", "ZOOM", "IRIS",
                "PAN", "TILT", "ROLL", "TEMPERATURE", "TRIGGER", "ISO_SPEED")
StreamNames = ("FRAME_WIDTH", "FRAME_HEIGHT", "FPS", "FOURCC", "CONVERT_RGB", "BACKEND")

# Windows needs two of OpenCV's backends (read in the source of OpenCV 5.0.0, videoio/src):
# - cap_dshow.cpp hands YUY2 out only as converted RGB, so it cannot give raw frames;
# - cap_msmf.cpp gives the raw bytes, but its readComplexProperty() returns a control's factory
#   default instead of its present value, so it cannot say whether a setting took.
# So frames come through MSMF, and the controls are read back through DSHOW while MSMF is closed.
# On Linux V4L2 does both.
Backends = {
    "msmf": {"ReadBack": "dshow", "ManualExposure": 0.0},
    "v4l2": {"ReadBack": "v4l2", "ManualExposure": 1.0},
}
Apis = {"msmf": cv2.CAP_MSMF, "dshow": cv2.CAP_DSHOW, "v4l2": cv2.CAP_V4L2}


def Prop(Name):
    return getattr(cv2, "CAP_PROP_" + Name)


def ExposureMs(Backend, Value):
    """Exposure time of a control value: V4L2 counts 0.1 ms, Windows gives log2 of seconds."""
    return 0.1 * Value if Backend == "v4l2" else 1000.0 * 2.0 ** Value


def Luma(Buffer):
    """The Y plane of one raw YUY2 frame, and the spread of its chroma. Anything else is refused."""
    Data = np.asarray(Buffer)
    if Data.dtype == np.uint8 and Data.size == 2 * Width * Height:
        Pairs = Data.reshape(Height, Width, 2)
        Y, C = Pairs[:, :, 0], Pairs[:, :, 1]
        if int(Y.min()) >= 120 and int(Y.max()) <= 136 and int(C.max()) - int(C.min()) > 16:
            raise GaugeError("The frame's bytes are in UYVY order, not YUY2. The script does not read that.")
        return Y.copy(), [int(C.min()), int(C.max())]
    raise GaugeError(
        "The camera did not deliver a raw %d x %d YUY2 frame (got shape %s, %s). A size that changes from "
        "frame to frame means MJPEG, and three channels mean converted colors; neither may be fitted. "
        "Check --camera and --backend." % (Width, Height, Data.shape, Data.dtype))


class Camera:
    """The UVC camera. Opener has cv2.VideoCapture's signature; the selftest passes a fake one."""

    def __init__(self, Setup, Opener=cv2.VideoCapture):
        self.Setup, self.Opener = Setup, Opener
        self.Cap, self.Last, self.Refused = None, None, []

    def Open(self, Exposure):
        Name = self.Setup["backend"]
        # The frame rate matters: MSMF picks the native format by size and rate only, and the
        # camera offers uncompressed YUY2 at 10 fps (doc section 4)
        Stream = [Prop("FRAME_WIDTH"), Width, Prop("FRAME_HEIGHT"), Height, Prop("FPS"), Fps, Prop("CONVERT_RGB"), 0]
        if Name == "v4l2":
            Stream = [Prop("FOURCC"), cv2.VideoWriter_fourcc(*"YUYV")] + Stream
        self.Cap = self.Opener(self.Setup["camera"], Apis[Name], Stream)
        if not self.Cap.isOpened():
            self.Cap = None
            raise GaugeError("Camera %s did not open on %s." % (self.Setup["camera"], self.Setup["backend"]))
        self.Refused = [Name for Name, Value in self.Wanted(Exposure).items()
                        if not self.Cap.set(Prop(Name), Value)]
        self.Drop()

    def Wanted(self, Exposure):
        """Auto exposure goes off first; the exposure value written after it is the one that stays."""
        return {"AUTO_EXPOSURE": Backends[self.Setup["backend"]]["ManualExposure"], "EXPOSURE": Exposure,
                "GAIN": self.Setup["gain"], "GAMMA": self.Setup["gamma"], "SHARPNESS": self.Setup["sharpness"]}

    def SetExposure(self, Value):
        if not self.Cap.set(Prop("EXPOSURE"), Value):
            self.Refused.append("EXPOSURE")
        self.Drop()

    def Grab(self):
        Ok, Buffer = self.Cap.read()
        if not Ok or Buffer is None:
            raise GaugeError("The camera sent no frame.")
        return Buffer

    def Drop(self):
        for _ in range(DropFrames):
            self.Grab()

    def Read(self):
        """One new raw frame. Sensor noise never repeats, so equal frames mean a frozen stream, and
        that would pass for perfect repeatability."""
        for _ in range(5):
            Y, Chroma = Luma(self.Grab())
            if self.Last is None or not np.array_equal(Y, self.Last):
                self.Last = Y
                return Y, Chroma
        raise GaugeError("The camera sends the same picture again and again. Is the laser on? Unplug the "
                         "camera and plug it in again.")

    def Close(self):
        if self.Cap is not None:
            self.Cap.release()
            self.Cap = None

    def ReadBack(self):
        """Every control and stream value the camera reports, through the backend that can tell."""
        Name = Backends[self.Setup["backend"]]["ReadBack"]
        if Name == self.Setup["backend"] and self.Cap is not None:
            Cap, Own = self.Cap, False
        else:
            self.Close()
            Index = self.Setup["readback_camera"] if Name != self.Setup["backend"] else self.Setup["camera"]
            Cap, Own = self.Opener(Index, Apis[Name], []), True
        try:
            if not Cap.isOpened():
                return {"READBACK": "camera %s did not open on %s" % (Index, Name)}
            Values = {Key: float(Cap.get(Prop(Key))) for Key in ControlNames}
            if not Own:
                Values.update({Key: float(Cap.get(Prop(Key))) for Key in StreamNames})
            return Values
        finally:
            if Own:
                Cap.release()

    def Check(self, Exposure, Values):
        """Lines that say which wanted settings did not take. Auto exposure has no read-back on DSHOW."""
        if "READBACK" in Values:
            return ["settings NOT CHECKED: " + Values["READBACK"]]
        Lines = []
        for Name, Value in self.Wanted(Exposure).items():
            Got = Values[Name]
            if Name == "AUTO_EXPOSURE" and Backends[self.Setup["backend"]]["ReadBack"] == "dshow":
                if Name in self.Refused:
                    Lines.append("AUTO_EXPOSURE did not take: the camera refused it")
            elif Got != Value:
                Lines.append("%s did not take: asked %g, camera reports %g%s"
                             % (Name, Value, Got, " (the camera refused it)" if Name in self.Refused else ""))
        return Lines


# ---------------------------------------------------------------------------
# Session: one folder, session.json, one folder per series
# ---------------------------------------------------------------------------
LaserOff = "Laser OFF. "
# What the operator is asked: key, question, kind. Empty answers stay open and count as NOT RUN.
Questions = {
    "c1_um": ("C1 thickness by micrometer, mean of 5 readings (um)", "number"),
    "c1_err_um": ("C1's uncertainty, 1 sigma, reading and spread together (um)", "number"),
    "c2_um": ("C2 thickness by micrometer (um)", "number"),
    "n1_um": ("Slab N1 thickness by micrometer between glass slides (um)", "number"),
    "n1_err_um": ("N1's uncertainty, 1 sigma (um)", "number"),
    "s2_ref_um": ("S2 film thickness by profilometer or micrometer (um)", "number"),
    "s2_ref_err_um": ("Uncertainty of that S2 thickness (um)", "number"),
    "film_index": ("Film index at 635 nm from a refractometer (Enter if there is none)", "number"),
    "s1_true_um": ("S1 film thickness by profilometer or micrometer (um)", "number"),
    "s3_true_um": ("S3 total film thickness by profilometer or micrometer (um)", "number"),
    "tilt_deg": ("Laser arm tilt reading (deg)", "number"),
    "polarizer_deg": ("Polarizer angle from p (deg)", "number"),
    "laser_deg": ("Laser body angle (deg)", "number"),
    "s2_line": ("Is S2's electrode line sharp or speckled (sharp / speckled)", "text"),
    "cure_low_wet": ("W1, 10 min at the step 5 power: is the spot as wet as an unlit one (y / n)", "yesno"),
    "cure_full_wet": ("W1, 10 min at full power: is the spot as wet as an unlit one (y / n)", "yesno"),
    "thin_clean": ("Thinnest layer: does it read cleanly, two separate lines and steady numbers (y / n)", "yesno"),
    "room_start_c": ("Room temperature at the start (C)", "number"),
    "room_end_c": ("Room temperature at the end (C)", "number"),
}


def ParseAnswer(Key, Text):
    """An operator's answer as a value; None for an empty one."""
    if Key not in Questions:
        raise GaugeError("Unknown name %s. Known: %s" % (Key, ", ".join(Questions)))
    Text = Text.strip()
    Kind = Questions[Key][1]
    if not Text:
        return None
    if Kind == "number":
        try:
            Value = float(Text)
        except ValueError:
            raise GaugeError("%s needs a number, not %r." % (Key, Text)) from None
        Signed = Key.endswith("_deg") or Key.endswith("_c")
        if not math.isfinite(Value) or (Value <= 0 and not Signed):
            raise GaugeError("%s needs a positive number, not %r." % (Key, Text))
        return Value
    if Kind == "yesno":
        if Text.lower() not in ("y", "yes", "n", "no"):
            raise GaugeError("%s needs y or n, not %r." % (Key, Text))
        return Text.lower().startswith("y")
    return Text.lower()


class Console:
    """The operator at the keyboard. The selftest replaces it."""

    def Say(self, Text=""):
        print(Text, flush=True)

    def Ask(self, Text, Key=None):
        try:
            return input(Text).strip()
        except EOFError:
            raise GaugeError("No keyboard: this command waits for the operator at each step.") from None


def Places(Count, Frames, Text):
    return [(Text % (K + 1, Count), Frames) for K in range(Count)]


# Each series: doc step, sample, whether the height mark is checked first, what to do before,
# the places (prompt, frames), and what is asked before and after.
Series = {
    "linearity": dict(Step=3, Sample="C1", Mark=False, Ask=("room_start_c",), After=(), Intro=
        LaserOff + "Put C1 across the slide gap, then laser on. The brighter line must stay unsaturated at "
        "the longest exposure; turn the laser body down if it does not.",
        Places=[("", 5)] * 4),
    "balance": dict(Step=5, Sample="S2", Mark=False, Ask=(), After=("tilt_deg", "polarizer_deg", "laser_deg", "s2_line"),
        Intro="Step 4: the laser has been on for 15 minutes. " + LaserOff + "Put S2 on, then laser on. "
        "Polarizer at p, tilt the laser arm to the minimum of the top line, lock it. Turn the polarizer toward s "
        "until the top line is 1 to 3 times the electrode line (1.8 or less, or G3 cannot pass), then the laser "
        "body until the brighter line peaks at 70 to 90 % of full scale. 'live' shows all of these.",
        Places=[("", 5)]),
    "mark": dict(Step=6, Sample="S2", Mark=False, Ask=(), After=(), Intro=
        "S2 stays as step 5 left it. This height becomes the mark for every later series.", Places=[("", 5)]),
    "glass": dict(Step=7, Sample="C1", Mark=True, Ask=("c1_um", "c1_err_um"), After=(), Intro=
        "Glass calibration (route 2).",
        Places=Places(5, 20, LaserOff + "Lift C1 and put it back across the slide gap, line on the dot, "
                      "then laser on (placement %d of %d).")),
    "check": dict(Step=8, Sample="C2", Mark=True, Ask=("c2_um",), After=(), Intro="Check on the second glass slip.",
        Places=Places(5, 20, LaserOff + "Lift C2 and put it back, line on the dot, then laser on "
                      "(placement %d of %d).")),
    "slab": dict(Step=9, Sample="N1", Mark=True, Ask=("n1_um", "n1_err_um"), After=(), Intro=
        "Slab N1 (route 1 and the index).",
        Places=Places(3, 20, LaserOff + "Put N1 on a new spot over the electrode, then laser on (spot %d of %d).")),
    "static": dict(Step=10, Sample="S2", Mark=True, Ask=(), After=(), Intro="S2, static repeatability.",
        Places=[(LaserOff + "Put S2 on, line on the film over the electrode, then laser on. Do not touch "
                 "anything until this series ends.", 20)]),
    "placements": dict(Step=10, Sample="S2", Mark=True, Ask=("s2_ref_um", "s2_ref_err_um"), After=(), Intro=
        "S2, placements at the same marked spot.",
        Places=Places(10, 5, LaserOff + "Lift S2 and put it back on the same marked spot, then laser on "
                      "(placement %d of %d).")),
    "spots": dict(Step=10, Sample="S2", Mark=True, Ask=(), After=(), Intro="S2, spots 2 mm apart.",
        Places=Places(5, 5, LaserOff + "Move S2 by 2 mm to the next spot, then laser on (spot %d of %d).")),
    "focus-s2": dict(Step=10, Sample="S2", Mark=True, Ask=(), After=(), Intro="Focus sweep on S2.", Places=None),
    "focus-n1": dict(Step=10, Sample="N1", Mark=True, Ask=(), After=(), Intro="Focus sweep on N1.", Places=None),
    "s4": dict(Step=11, Sample="S4", Mark=True, Ask=(), After=(), Intro="S4, two layers, each over an electrode.",
        Places=[(LaserOff + "Put S4 on, then laser on.", 20)]),
    "s1": dict(Step=12, Sample="S1", Mark=True, Ask=("s1_true_um",), After=(), Intro="S1, one layer, no electrode.",
        Places=[(LaserOff + "Put S1 on, then laser on.", 20)]),
    "s3": dict(Step=12, Sample="S3", Mark=True, Ask=("s3_true_um",), After=(), Intro=
        "S3, several layers, no electrode.", Places=[(LaserOff + "Put S3 on, then laser on.", 20)]),
    "w1": dict(Step=13, Sample="W1", Mark=True, Ask=(), After=("cure_low_wet", "cure_full_wet"), Intro=
        "W1, no cure. The film is wet: D uses the cured film's index and is only a rough number.",
        Places=[(LaserOff + "Put the freshly made W1 on, then laser on. The frames are taken first; the 10 minutes "
                 "on one spot at this power, the 10 minutes on a second spot at full power, and the touch test with a "
                 "clean pin come after them.", 20)]),
    "thin": dict(Step=14, Sample="thin", Mark=True, Ask=(), After=("thin_clean", "room_end_c"), Intro=
        "The thinnest layer the owner could spin over an electrode.",
        Places=Places(10, 5, LaserOff + "Lift the sample and put it back on the same spot, then laser on "
                      "(placement %d of %d).")),
}
for FocusName in ("focus-s2", "focus-n1"):
    Series[FocusName]["Places"] = [(LaserOff + "Put %s on, then laser on. The first frames are at the mark."
                               % Series[FocusName]["Sample"], 20),
                              ("Turn the three stage screws together: stage UP by %.1f mm from the mark." % SweepMm, 20),
                              ("Turn the three stage screws together: stage DOWN to %.1f mm below the mark." % SweepMm, 20)]

FitKeys = ("state", "reason", "s_px", "s_sem_px", "scatter_px", "slope_deg", "top_row", "fwhm_px", "top_peak",
           "electrode_peak", "ratio", "cols", "cols_good", "cols_saturated", "cols_failed", "max_count",
           "line_count", "other_lines_px", "d_um")
Columns = ("series", "sample", "step", "place", "frame", "file", "time", "exposure", "exposure_ms",
           "height_ok") + FitKeys


def Cell(Value):
    if isinstance(Value, float):
        return "" if Value != Value else "%.6f" % Value
    return str(Value)


def Number(Text):
    return float(Text) if Text not in ("", None) else NaN


class Session:
    def __init__(self, Folder):
        self.Folder = Path(Folder)
        self.File = self.Folder / "session.json"
        if not self.File.is_file():
            raise GaugeError("%s has no session.json. Start with: new --session DIR --camera N" % self.Folder)
        self.Data = json.loads(self.File.read_text(encoding="utf-8"))

    @staticmethod
    def Create(Folder, Setup):
        Folder = Path(Folder).resolve()
        if any((Up / ".git").exists() for Up in (Folder, *Folder.parents)):
            raise GaugeError("The session folder is inside a git repo, and this one is public. Pick a folder outside.")
        if (Folder / "session.json").exists():
            raise GaugeError("%s already holds a session." % Folder)
        Folder.mkdir(parents=True, exist_ok=True)
        (Folder / "session.json").write_text(json.dumps(
            {"created": Now(), "setup": Setup, "answers": {}, "mark": None}, indent=1), encoding="utf-8")
        return Session(Folder)

    def Save(self):
        Temp = self.File.with_suffix(".tmp")
        Temp.write_text(json.dumps(self.Data, indent=1), encoding="utf-8")
        os.replace(Temp, self.File)

    def Answer(self, Key):
        return self.Data["answers"].get(Key)

    def Latest(self, Name):
        """(meta, rows) of the newest finished run of a series, or None."""
        for Folder in sorted(self.Folder.glob(Name + "_[0-9]*"), reverse=True):
            Meta = ReadMeta(Folder)
            if Meta and Meta["complete"]:
                return Meta, ReadRows(Folder / "frames.csv")
        return None


def Now():
    return datetime.now().isoformat(timespec="milliseconds")


def ReadMeta(Folder):
    File = Folder / "series.json"
    return json.loads(File.read_text(encoding="utf-8")) if File.is_file() else None


def ReadRows(File):
    with open(File, newline="", encoding="utf-8") as Handle:
        return list(csv.DictReader(Handle))


# ---------------------------------------------------------------------------
# From spacing to thickness
# ---------------------------------------------------------------------------
GlassSamples = ("C1", "C2")


def PlaceMeans(Rows, Key="s_px"):
    """Per place: the mean over its frames with two good lines, in the order taken."""
    Out = {}
    for Row in Rows:
        Out.setdefault(int(Row["place"]), []).append(Number(Row[Key]) if Number(Row["s_px"]) > 0 else NaN)
    return [(float(np.nanmean(V)) if np.isfinite(V).any() else NaN) for V in Out.values()]


def Calibration(Sess):
    """K (um of S per px, from C1), K1 (um of D per px, from N1) and what they carry. Missing ones
    are absent."""
    Cal = {}
    Run, C1 = Sess.Latest("glass"), Sess.Answer("c1_um")
    if Run and C1:
        Ks = Calc.Spacing(C1, IDes, P["NGlass"]) / np.array(PlaceMeans(Run[1]))
        if np.isfinite(Ks).sum() >= 3:
            Cal["K"] = float(np.nanmean(Ks))
            Cal["KStd"] = float(np.nanstd(Ks, ddof=1))
            Err = Sess.Answer("c1_err_um")
            if Err:
                T = Calc.InnerAngle(IDes, P["NGlass"])
                Cal["KRel"] = math.sqrt((Err / C1) ** 2 + Cal["KStd"] ** 2 / np.isfinite(Ks).sum() / Cal["K"] ** 2
                                        + (P["NGlassErr"] / (P["NGlass"] * math.cos(T) ** 2)) ** 2)
    Run, N1 = Sess.Latest("slab"), Sess.Answer("n1_um")
    if Run and N1:
        Means = np.array(PlaceMeans(Run[1]))
        if np.isfinite(Means).sum() >= 2:
            Cal["SlabPx"] = float(np.nanmean(Means))
            Cal["SlabRel"] = float(np.nanstd(Means, ddof=1) / math.sqrt(np.isfinite(Means).sum()) / Cal["SlabPx"])
            Cal["K1"] = N1 / Cal["SlabPx"]
    return Cal


def Factor(Sess, Sample, Cal, Route=None):
    """um of thickness per px of spacing for a sample, and how it was calibrated."""
    if Sample in GlassSamples:
        if Sample == "C2" and "K" in Cal:
            return Cal["K"] / Calc.Gain(IDes, P["NGlass"]), "glass scale K"
        return UmPerPx / Calc.Gain(IDes, P["NGlass"]), "nominal scale"
    if Sample != "N1" and "K1" in Cal and Route in (None, 1):
        return Cal["K1"], "route 1, slab N1"
    Index = Sess.Answer("film_index")
    Label = "n %.4f" % Index if Index else "n %.2f ASSUMED" % P["NFilm"]
    Scale, Name = (Cal["K"], "route 2, glass scale K") if "K" in Cal else (UmPerPx, "nominal scale")
    return Scale / Calc.Gain(IDes, Index or P["NFilm"]), "%s, %s" % (Name, Label)


def Nominal(Sess, Sample):
    """The thickness the window rule is centered on, um."""
    Key = {"C1": "c1_um", "C2": "c2_um", "N1": "n1_um"}.get(Sample)
    if Key:
        return Sess.Answer(Key) or {"C1": P["GlassUm"], "C2": 100.0, "N1": P["SlabUm"]}[Sample]
    return Sess.Data["setup"]["nominal_um"]


def Judge(Fit, UmPerSPx, NominalUm):
    """Add the thickness and apply the window rule (doc section 2) to a fitted frame."""
    Fit["d_um"] = Fit["s_px"] * UmPerSPx
    if Fit["state"] == "ok" and not InWindow(Fit["d_um"], NominalUm):
        Fit["state"], Fit["reason"] = "norange", "outside %g to %g times nominal" % Window
    return Fit


def InWindow(D, NominalUm):
    return Window[0] * NominalUm <= D <= Window[1] * NominalUm


def LiftUm(Setup, RowNow, RowMark, SlopeDeg=0.0):
    """How much higher the sample sits than at the mark, from the top line's shift: the lines move
    by 2 sin(I) dz (doc section 8), toward the laser's side when the sample goes up."""
    Toward = 1.0 if Setup["top"] == "low" else -1.0
    Shift = (RowMark - RowNow) * Toward * math.cos(math.radians(SlopeDeg)) * UmPerPx
    return Shift / (2.0 * math.sin(Calc.Rad(IDes)))


# ---------------------------------------------------------------------------
# Running one series
# ---------------------------------------------------------------------------
def AskOpen(Sess, Op, Keys):
    """Ask what is still open. A saved answer is shown, not asked again ('set' changes it)."""
    for Key in Keys:
        if Sess.Answer(Key) is not None:
            Op.Say("  %s: %s" % (Questions[Key][0], Sess.Answer(Key)))
            continue
        while True:
            try:
                Value = ParseAnswer(Key, Op.Ask("  %s: " % Questions[Key][0], Key))
                break
            except GaugeError as Problem:
                Op.Say("  %s" % Problem)
        if Value is None:
            Op.Say("  Left open.")
        else:
            Sess.Data["answers"][Key] = Value
            Sess.Save()


def FitHere(Sess, Img):
    Setup = Sess.Data["setup"]
    return FitFrame(Img, WantCols, Setup["top"], Setup["roi"])


def OnMark(Sess, Op, Cam):
    """Doc step 6: bring the top line back onto the marked row. True once it is, False if skipped."""
    Mark = Sess.Data["mark"]
    while True:
        Cam.Drop()
        Fits = [FitHere(Sess, Cam.Read()[0]) for _ in range(3)]
        Row = float(np.median([F["top_row"] for F in Fits]))
        Fwhm = float(np.median([F["fwhm_px"] for F in Fits]))
        if Row == Row:
            Off = Row - Mark["top_row"]
            Lift = LiftUm(Sess.Data["setup"], Row, Mark["top_row"])
            Wide = Fwhm / Mark["fwhm_px"] - 1.0
            Op.Say("  Top line %+.1f px from the mark (sample %.0f um too %s), width %+.0f %% against S2's."
                   % (Off, abs(Lift), "high" if Lift > 0 else "low", 100.0 * Wide))
            if abs(Off) <= MarkPx and abs(Wide) <= MarkFwhm:
                return True
        else:
            Op.Say("  No line found.")
        Text = Op.Ask("  Turn the three stage screws together until it is within %g px, then Enter. "
                      "'skip' goes on without it: " % MarkPx, "mark")
        if Text.lower() == "skip":
            return False


def SavePng(File, Img):
    Ok, Data = cv2.imencode(".png", Img, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    if not Ok:
        raise GaugeError("Could not encode %s." % File)
    File.write_bytes(Data.tobytes())


def LoadPng(File):
    Img = cv2.imdecode(np.frombuffer(File.read_bytes(), np.uint8), cv2.IMREAD_UNCHANGED)
    if Img is None or Img.ndim != 2 or Img.dtype != np.uint8:
        raise GaugeError("%s is not an 8-bit gray PNG." % File)
    return Img


def NewFolder(Sess, Name):
    while True:
        Folder = Sess.Folder / ("%s_%s" % (Name, datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:-3]))
        try:
            Folder.mkdir()
            return Folder
        except FileExistsError:
            time.sleep(0.002)


def RunSeries(Sess, Name, Op, Cam, Exposures=None, TimesMs=None, MaxFrames=None):
    """Capture one series: raw frames, one CSV row per frame, and every setting read back."""
    Spec, Setup = Series[Name], Sess.Data["setup"]
    Op.Say("Step %d, series %s, sample %s." % (Spec["Step"], Name, Spec["Sample"]))
    if Spec["Mark"] and not Sess.Data["mark"]:
        raise GaugeError("There is no height mark yet. Run 'mark' (doc step 6) first.")
    AskOpen(Sess, Op, Spec["Ask"])
    Op.Say(Spec["Intro"])
    if Name != "linearity":
        Exposures, TimesMs = [Setup["exposure"]] * len(Spec["Places"]), None
    TimesMs = TimesMs or [ExposureMs(Setup["backend"], E) for E in Exposures]
    Cal = Calibration(Sess)
    UmPerSPx, Route = Factor(Sess, Spec["Sample"], Cal)
    NominalUm = Nominal(Sess, Spec["Sample"])
    if not Spec["Places"][0][0]:
        Op.Ask("Press Enter when that is done: ", (Name, 0))
    try:
        Cam.Open(Exposures[0])
        Before = Cam.ReadBack()
        NotTaken = Cam.Check(Exposures[0], Before)
        for Line in NotTaken:
            Op.Say("  WARNING: " + Line)
        if Cam.Cap is None:
            Cam.Open(Exposures[0])
        Folder = NewFolder(Sess, Name)
        Meta = {"series": Name, "sample": Spec["Sample"], "step": Spec["Step"], "started": Now(), "complete": False,
                "setup": Setup, "exposures": Exposures, "exposures_ms": TimesMs, "want_cols": WantCols,
                "um_per_s_px": UmPerSPx, "route": Route, "nominal_um": NominalUm, "mark": Sess.Data["mark"],
                "controls_before": Before, "controls_after": None, "not_taken": NotTaken, "opencv": cv2.__version__,
                "chroma": [255, 0]}
        WriteMeta(Folder, Meta)
        HeightOk = ""
        with open(Folder / "frames.csv", "w", newline="", encoding="utf-8") as Handle:
            Out = csv.writer(Handle)
            Out.writerow(Columns)
            for Place, (Prompt, Frames) in enumerate(Spec["Places"]):
                if Prompt:
                    Op.Ask(Prompt + " Enter: ", (Name, Place))
                    if Place == 0 and Spec["Mark"]:
                        HeightOk = int(OnMark(Sess, Op, Cam))
                if Name == "linearity" and Place > 0:
                    Cam.SetExposure(Exposures[Place])
                else:
                    Cam.Drop()
                for Frame in range(min(Frames, MaxFrames or Frames)):
                    Img, Chroma = Cam.Read()
                    Meta["chroma"] = [min(Meta["chroma"][0], Chroma[0]), max(Meta["chroma"][1], Chroma[1])]
                    File = "p%02d_f%02d.png" % (Place + 1, Frame + 1)
                    SavePng(Folder / File, Img)
                    Fit = Judge(FitHere(Sess, Img), UmPerSPx, NominalUm)
                    Row = dict(Fit, series=Name, sample=Spec["Sample"], step=Spec["Step"], place=Place + 1,
                               frame=Frame + 1, file=File, time=Now(), exposure=Exposures[Place],
                               exposure_ms=float(TimesMs[Place]), height_ok=HeightOk)
                    Out.writerow([Cell(Row[Key]) for Key in Columns])
                Handle.flush()
        Meta["controls_after"] = Cam.ReadBack()
    finally:
        Cam.Close()
    Moved = sorted(Key for Key in Before if Before[Key] != Meta["controls_after"].get(Key)
                   and not (Name == "linearity" and Key == "EXPOSURE"))
    if Moved:
        Meta["not_taken"].append("changed during the series: " + ", ".join(
            "%s %s to %s" % (Key, Before[Key], Meta["controls_after"].get(Key)) for Key in Moved))
        Op.Say("  WARNING: " + Meta["not_taken"][-1])
    if Meta["chroma"][1] - Meta["chroma"][0] > 4:
        Op.Say("  WARNING: the picture has color (chroma %d to %d). Is this the mono camera?" % tuple(Meta["chroma"]))
    Meta["complete"] = True
    WriteMeta(Folder, Meta)
    Rows = ReadRows(Folder / "frames.csv")
    if Name == "mark":
        SetMark(Sess, Op, Rows)
    for Line in SeriesReport(Meta, Rows):
        Op.Say("  " + Line)
    AskOpen(Sess, Op, Spec["After"])
    Op.Say("Saved in %s" % Folder)
    return Folder


def WriteMeta(Folder, Meta):
    (Folder / "series.json").write_text(json.dumps(Meta, indent=1), encoding="utf-8")


def SetMark(Sess, Op, Rows):
    Good = [Row for Row in Rows if Number(Row["s_px"]) > 0]
    if len(Good) < 0.5 * len(Rows):
        raise GaugeError("No mark set: only %d of %d frames show two good lines." % (len(Good), len(Rows)))
    Sess.Data["mark"] = {"top_row": float(np.median([Number(R["top_row"]) for R in Good])),
                         "fwhm_px": float(np.median([Number(R["fwhm_px"]) for R in Good])), "set": Now()}
    Sess.Save()
    Op.Say("  Mark set: top line on row %.1f, line width %.2f px."
           % (Sess.Data["mark"]["top_row"], Sess.Data["mark"]["fwhm_px"]))


def Refit(Folder):
    """Fit the saved frames of one series again with the saved setup. Writes refit.csv and returns
    (frames, frames whose numbers differ from frames.csv)."""
    Meta, Rows = ReadMeta(Folder), ReadRows(Folder / "frames.csv")
    Differ = 0
    with open(Folder / "refit.csv", "w", newline="", encoding="utf-8") as Handle:
        Out = csv.writer(Handle)
        Out.writerow(Columns)
        for Row in Rows:
            Fit = FitFrame(LoadPng(Folder / Row["file"]), Meta["want_cols"], Meta["setup"]["top"], Meta["setup"]["roi"])
            Fit = Judge(Fit, Meta["um_per_s_px"], Meta["nominal_um"])
            New = dict(Row, **{Key: Cell(Fit[Key]) for Key in FitKeys})
            Differ += New != Row
            Out.writerow([New[Key] for Key in Columns])
    return len(Rows), Differ


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------
class Readings:
    """One finished series as thicknesses, with the calibration known now (not the one known when
    it was taken). D is NaN where a frame has no reading inside the window."""

    def __init__(self, Sess, Name, Cal, Route=None):
        self.Meta, self.Rows = Sess.Latest(Name)
        self.UmPerSPx, self.Route = Factor(Sess, Series[Name]["Sample"], Cal, Route)
        NominalUm = Nominal(Sess, Series[Name]["Sample"])
        self.Place = np.array([int(Row["place"]) for Row in self.Rows])
        self.Px = np.array([Number(Row["s_px"]) for Row in self.Rows])
        self.D = np.array([X if InWindow(X, NominalUm) else NaN for X in self.Px * self.UmPerSPx])
        self.Groups = [self.D[self.Place == K] for K in sorted(set(self.Place))]
        self.Lost = sum(np.isfinite(G).sum() < 0.5 * len(G) for G in self.Groups)

    def Mean(self):
        return float(np.nanmean([np.nanmean(G) for G in self.Groups if np.isfinite(G).any()]))

    def Std(self):
        """Std of one frame taken at a random place: the spread between the places plus the spread
        inside them. A place's mean already carries 1/m of the inner spread."""
        Groups = [G[np.isfinite(G)] for G in self.Groups if np.isfinite(G).any()]
        Inner = [G.var(ddof=1) for G in Groups if len(G) > 1]
        Inner = float(np.mean(Inner)) if Inner else 0.0
        if len(Groups) < 2:
            return math.sqrt(Inner)
        Outer = float(np.var([G.mean() for G in Groups], ddof=1))
        return math.sqrt(Outer + Inner * (1.0 - 1.0 / np.mean([len(G) for G in Groups])))

    def LostText(self):
        return "%d of %d places gave no reading in the window" % (self.Lost, len(self.Groups))


def SeriesReport(Meta, Rows):
    """The lines printed after a series, with the calibration it was taken with."""
    Lines = []
    for Place in sorted({int(Row["place"]) for Row in Rows}):
        Mine = [Row for Row in Rows if int(Row["place"]) == Place]
        S = np.array([Number(Row["s_px"]) for Row in Mine])
        Some = S[np.isfinite(S)]
        Text = "place %2d: %d of %d frames ok" % (Place, sum(Row["state"] == "ok" for Row in Mine), len(Mine))
        if len(Some):
            Text += ", S %.3f px" % Some.mean() + (" (std %.3f)" % Some.std(ddof=1) if len(Some) > 1 else "")
            Text += ", D %.2f um" % (Some.mean() * Meta["um_per_s_px"])
            Text += ", peaks %.0f and %.0f %% of full scale" % tuple(
                100.0 * np.nanmedian([Number(Row[Key]) for Row in Mine]) / FullScale for Key in ("top_peak", "electrode_peak"))
        Bad = sorted({Row["reason"] for Row in Mine if Row["reason"]})
        Lines.append(Text + ("; norange: " + ", ".join(Bad) if Bad else ""))
    Lines.append("D by %s." % Meta["route"])
    if Meta["series"] == "linearity":
        Lines.append("Linearity %s: %s" % Linearity(Meta, Rows))
    if Meta["series"].startswith("focus"):
        Lines.append("Stage by the lines' shift: %s mm from the mark." % ", ".join("%+.3f" % M for M in StageMoves(Meta, Rows)))
    if Meta["series"] == "s4":
        Near = np.nanmean([Number(Row["s_px"]) for Row in Rows])
        Far = [float(Row["other_lines_px"].split()[0]) for Row in Rows if Row["other_lines_px"]]
        Lines.append("Third line at %.2f px, %.2f times the second's distance (2 expected for equal layers)."
                     % (np.mean(Far), np.mean(Far) / Near) if Far else "No third line found.")
    return Lines


def Linearity(Meta, Rows):
    """Doc step 3: the brighter line's peak over the exposure time stays within 5 % of its mean."""
    Rates = []
    for Place, Ms in enumerate(Meta["exposures_ms"], 1):
        Mine = [Row for Row in Rows if int(Row["place"]) == Place]
        if any(int(Row["cols_saturated"]) for Row in Mine):
            return "FAIL", "saturated at %.3g ms; use shorter exposures or less laser power" % Ms
        Peaks = [max(Number(Row["top_peak"]), Number(Row["electrode_peak"])) for Row in Mine if Number(Row["s_px"]) > 0]
        if len(Peaks) < 0.5 * len(Mine):
            return "FAIL", "no two good lines at %.3g ms" % Ms
        Rates.append(float(np.median(Peaks)) / Ms)
    Off = max(abs(R / np.mean(Rates) - 1.0) for R in Rates)
    return ("PASS" if Off <= LinearLimit else "FAIL"), ("peak per ms %s; largest deviation %.1f %% (limit %.0f %%)" % (
        ", ".join("%.4g" % R for R in Rates), 100.0 * Off, 100.0 * LinearLimit))


def StageMoves(Meta, Rows):
    """Measured stage height at each place of a focus sweep against the first one, mm, up positive."""
    Row0 = None
    Out = []
    for Place in sorted({int(Row["place"]) for Row in Rows}):
        Mine = [Row for Row in Rows if int(Row["place"]) == Place]
        Now_ = float(np.nanmedian([Number(Row["top_row"]) for Row in Mine]))
        Slope = float(np.nanmedian([Number(Row["slope_deg"]) for Row in Mine]))
        Row0 = Now_ if Row0 is None else Row0
        Out.append(1e-3 * LiftUm(Meta["setup"], Now_, Row0, Slope))
    return Out


def SlabIndex(Sess, Cal):
    """(n, its 1 sigma) of slab N1 from the glass scale K (doc section 9 (a)); None if not there.
    The uncertainty holds the slab's thickness, the glass scale and the spots' scatter."""
    N1, Err = Sess.Answer("n1_um"), Sess.Answer("n1_err_um")
    if not (N1 and Err and "SlabPx" in Cal and "KRel" in Cal):
        return None
    G = Cal["K"] * Cal["SlabPx"] / N1
    Lo, Hi = 1.2, 2.0                       # Gain falls as the index grows
    if not Calc.Gain(IDes, Hi) < G < Calc.Gain(IDes, Lo):
        return NaN, NaN
    for _ in range(60):
        Mid = 0.5 * (Lo + Hi)
        Lo, Hi = (Mid, Hi) if Calc.Gain(IDes, Mid) > G else (Lo, Mid)
    N = 0.5 * (Lo + Hi)
    Rel = math.sqrt((Err / N1) ** 2 + Cal["KRel"] ** 2 + Cal["SlabRel"] ** 2)
    return N, N * math.cos(Calc.InnerAngle(IDes, N)) ** 2 * Rel


def Verdict(Good):
    return "PASS" if Good else "FAIL"


def Criteria(Sess):
    """G1 to G9 of the doc as {name: (PASS, FAIL or NOT RUN, why)}, and the calibration."""
    Cal, Out = Calibration(Sess), {}
    Has = {Name: Sess.Latest(Name) is not None for Name in Series}

    def Need(Name, *Pairs):
        """NOT RUN with everything that is missing, or None."""
        Missing = [Text for Here, Text in Pairs if not Here]
        if Missing:
            Out[Name] = ("NOT RUN", "needs " + ", ".join(Missing))
        return bool(Missing)

    def Ran(Name):
        return Has[Name], "series " + Name

    def Said(Key):
        return Sess.Answer(Key) is not None, "answer " + Key

    if not Need("G1", ("K" in Cal, "the glass calibration (series glass and answer c1_um)"), Ran("check"), Said("c2_um")):
        R = Readings(Sess, "check", Cal)
        if R.Lost:
            Out["G1"] = ("FAIL", R.LostText())
        else:
            Off = R.Mean() - Sess.Answer("c2_um")
            Out["G1"] = (Verdict(abs(Off) <= Limits["G1Um"]), "C2 reads %.2f um, %+.2f um from its micrometer value "
                         "(limit %.1f)" % (R.Mean(), Off, Limits["G1Um"]))

    Scaled = ("K1" in Cal or "K" in Cal, "a calibration (series slab with n1_um, or glass with c1_um)")
    if not Need("G2", Scaled, Ran("placements"), Ran("static")):
        A, B = Readings(Sess, "placements", Cal), Readings(Sess, "static", Cal)
        if A.Lost or B.Lost:
            Out["G2"] = ("FAIL", (A if A.Lost else B).LostText())
        else:
            Out["G2"] = (Verdict(A.Std() <= Limits["G2PlacementUm"] and B.Std() <= Limits["G2StaticUm"]),
                         "std of one frame over placements %.2f um (limit %.1f), static %.2f um (limit %.1f)"
                         % (A.Std(), Limits["G2PlacementUm"], B.Std(), Limits["G2StaticUm"]))

    if not Need("G3", Ran("balance")):
        Rows = Sess.Latest("balance")[1]
        Part = float(np.median([np.nan_to_num(Number(Row["electrode_peak"])) for Row in Rows])) / FullScale
        Ms = Number(Rows[0]["exposure_ms"])
        Sat = any(int(Row["cols_saturated"]) for Row in Rows)
        Out["G3"] = (Verdict(Part >= Limits["G3Part"] and Ms <= Limits["G3Ms"] and not Sat),
                     "electrode line at %.0f %% of full scale (limit %.0f) at %.3g ms (limit %.0f), %s"
                     % (100 * Part, 100 * Limits["G3Part"], Ms, Limits["G3Ms"],
                        "a line is SATURATED" if Sat else "nothing saturated"))

    if not Need("G4", ("K1" in Cal, "route 1 (series slab and answer n1_um)"), Ran("placements"), Said("s2_ref_um"),
                Said("s2_ref_err_um")):
        R = Readings(Sess, "placements", Cal, 1)
        if R.Lost:
            Out["G4"] = ("FAIL", R.LostText())
        else:
            Off, Limit = R.Mean() - Sess.Answer("s2_ref_um"), Limits["G4Um"] + Sess.Answer("s2_ref_err_um")
            Out["G4"] = (Verdict(abs(Off) <= Limit), "S2 reads %.2f um by route 1, %+.2f um from the reference "
                         "(limit %.1f)" % (R.Mean(), Off, Limit))

    if not Need("G5", Scaled, Ran("thin"), Said("thin_clean")):
        R = Readings(Sess, "thin", Cal)
        if R.Lost:
            Out["G5"] = ("FAIL", R.LostText())
        else:
            Out["G5"] = (Verdict(R.Mean() <= Limits["G5Um"] and Sess.Answer("thin_clean")),
                         "thinnest layer reads %.2f um (limit %.0f), std %.2f um, %s by the operator"
                         % (R.Mean(), Limits["G5Um"], R.Std(), "clean" if Sess.Answer("thin_clean") else "NOT clean"))

    if not Need("G6", Scaled, Ran("s1"), Ran("s3")):
        Wrong, Unknown, Text = 0, [], []
        for Name in ("s1", "s3"):
            R = Readings(Sess, Name, Cal)
            Found, TrueUm = R.D[np.isfinite(R.D)], Sess.Answer(Name + "_true_um")
            Text.append("%s: %d of %d frames read a layer" % (Name.upper(), len(Found), len(R.D))
                        + (" (%.1f um)" % Found.mean() if len(Found) else ""))
            if len(Found) and TrueUm is None:
                Unknown.append(Name + "_true_um")
            elif len(Found):
                Wrong += int(np.sum(np.abs(Found - TrueUm) > Limits["G4Um"]))
        if Wrong:
            Out["G6"] = ("FAIL", "; ".join(Text) + "; %d wrong by more than %.0f um" % (Wrong, Limits["G4Um"]))
        elif Unknown:
            Out["G6"] = ("NOT RUN", "; ".join(Text) + "; needs answer " + ", ".join(Unknown))
        else:
            Out["G6"] = ("PASS", "; ".join(Text) + "; none of them wrong")

    if not Need("G7", Said("cure_low_wet"), Said("cure_full_wet")):
        Low, Full = Sess.Answer("cure_low_wet"), Sess.Answer("cure_full_wet")
        Out["G7"] = (Verdict(Low and Full), "W1 after 10 minutes: %s at the step 5 power, %s at full power (operator)"
                     % tuple("still wet" if Wet else "NOT as wet" for Wet in (Low, Full)))

    if not Need("G8", ("K" in Cal, "the glass calibration"), Said("c1_err_um"), Ran("slab"), Said("n1_um"), Said("n1_err_um")):
        Index = SlabIndex(Sess, Cal)
        if Index is None or Index[0] != Index[0]:
            Out["G8"] = ("FAIL", "no index between 1.2 and 2.0 fits N1's spacing")
        else:
            Out["G8"] = (Verdict(Index[1] <= Limits["G8Index"]), "N1 gives n = %.4f +- %.4f (limit %.3f)"
                         % (Index[0], Index[1], Limits["G8Index"]))

    if not Need("G9", Ran("focus-s2"), Ran("focus-n1")):
        Good, Bad, Text = True, False, []
        for Name in ("focus-s2", "focus-n1"):
            Meta, Rows = Sess.Latest(Name)
            Moves = StageMoves(Meta, Rows)
            Means = np.array(PlaceMeans(Rows)) * Cal.get("K", UmPerPx)
            if abs(Moves[1] - SweepMm) > SweepTolMm or abs(Moves[2] + SweepMm) > SweepTolMm:
                Bad = True
                Text.append("%s: the stage moved %+.2f and %+.2f mm, not +-%.1f" % (Name, Moves[1], Moves[2], SweepMm))
                continue
            if not np.isfinite(Means).all():
                Good = False
                Text.append(Name + ": no two good lines at one of the heights")
                continue
            Change = float(np.max(np.abs(Means[1:] - Means[0])))
            Limit = Limits["G9Um"] if Name == "focus-s2" else Limits["G9Part"] * Means[0]
            Good = Good and Change <= Limit
            Text.append("%s: S changes by %.2f um (limit %.2f)" % (Name, Change, Limit))
        Out["G9"] = ("FAIL" if not Good else "NOT RUN" if Bad else "PASS", "; ".join(Text))
    return Out, Cal


def Summary(Sess):
    """The lines of the summary."""
    Gs, Cal = Criteria(Sess)
    Lines = ["Thickness gauge desk test, session %s" % Sess.Folder.name]
    if "K" in Cal:
        ScatterUm = Cal["KStd"] / Cal["K"] * Sess.Answer("c1_um")
        Lines.append("Glass scale K = %.4f um per px; C1's placements scatter by %.2f um" % (Cal["K"], ScatterUm))
    if "K1" in Cal:
        Lines.append("Route 1: K1 = %.4f um of layer per px" % Cal["K1"])
    if Sess.Latest("placements"):
        for Route in (1, 2):
            if Route == 1 and "K1" not in Cal:
                continue
            R = Readings(Sess, "placements", Cal, Route)
            if np.isfinite(R.D).any():
                Lines.append("S2 placements: %.2f um by %s" % (R.Mean(), R.Route))
    Run = Sess.Latest("linearity")
    Lines.append("Linearity (step 3): %s" % ("%s, %s" % Linearity(*Run) if Run else "NOT RUN"))
    Balance = Sess.Latest("balance")
    for Name in Series:
        Run = Sess.Latest(Name)
        if not Run:
            continue
        for Line in Run[0]["not_taken"]:
            Lines.append("WARNING, series %s: %s" % (Name, Line))
        if any(Row["height_ok"] == "0" for Row in Run[1]):
            Lines.append("WARNING, series %s: taken off the height mark" % Name)
        if Balance and Name in ("glass", "slab") and Run[0]["started"] < Balance[0]["started"]:
            Lines.append("WARNING, series %s is older than the last balance step. If the laser arm's tilt "
                         "changed, calibrate again." % Name)
    Lines.append("")
    Lines += ["%s  %-7s  %s" % (Name, Gs[Name][0], Gs[Name][1]) for Name in sorted(Gs)]
    Lines.append("")
    State = {Name: Pair[0] for Name, Pair in Gs.items()}
    Placement = Readings(Sess, "placements", Cal).Std() if State["G2"] == "FAIL" else 0.0
    if State["G3"] == "FAIL":
        Lines.append("NO-GO: G3 fails, so the electrode gives no usable line.")
    elif State["G7"] == "FAIL":
        Lines.append("NO-GO: G7 fails. Change to a longer wavelength before anything else.")
    elif all(State[Name] == "PASS" for Name in ("G1", "G2", "G3", "G6", "G7", "G9")):
        Lines.append("GO: G1, G2, G3, G6, G7 and G9 pass.")
    elif Placement > Limits["G2PlacementUm"] and Sess.Answer("s2_line") == "speckled" and "K" in Cal \
            and ScatterUm <= Limits["G2PlacementUm"]:
        Lines.append("FALLBACK: S2's placements scatter, C1's do not, and the electrode line is speckled. That is "
                     "speckle: try the LED and slit before deciding.")
    else:
        Lines.append("NO DECISION YET: a go needs G1, G2, G3, G6, G7 and G9 to pass.")
    return Lines


def Live(Sess, Op, Cam, Exposure, Show):
    """Numbers for steps 2, 5 and 6 until Ctrl+C. Nothing is saved."""
    Setup, Mark = Sess.Data["setup"], Sess.Data["mark"]
    UmPerSPx, Route = Factor(Sess, "S2", Calibration(Sess))
    Op.Say("Ctrl+C stops. D by %s." % Route)
    try:
        Cam.Open(Exposure)
        while True:
            Img = Cam.Read()[0]
            Fit = Judge(FitHere(Sess, Img), UmPerSPx, Setup["nominal_um"])
            Text = "%d lines" % Fit["line_count"]
            if Fit["line_count"]:
                Text += "  row %6.1f" % Fit["top_row"]
                if Mark:
                    Text += " (%+.1f px from the mark)" % (Fit["top_row"] - Mark["top_row"])
                Text += "  turn %+.1f deg  width %.2f px" % (Fit["slope_deg"], Fit["fwhm_px"])
                Text += "  peak %.0f %%" % (100 * Fit["top_peak"] / FullScale)
            if Fit["s_px"] == Fit["s_px"]:
                Text += " and %.0f %%  ratio %.2f  S %.2f px  D %.1f um" % (
                    100 * Fit["electrode_peak"] / FullScale, Fit["ratio"], Fit["s_px"], Fit["d_um"])
            Text += "  %s" % (Fit["reason"] or "ok") + ("  SATURATED" if Fit["max_count"] >= FullScale else "")
            Op.Say(Text)
            if Show:
                cv2.imshow("thickness gauge", Img)
                cv2.waitKey(1)
            time.sleep(0.3)
    except KeyboardInterrupt:
        Op.Say("Stopped.")
    finally:
        Cam.Close()
        if Show:
            cv2.destroyAllWindows()


# ---------------------------------------------------------------------------
# Selftest: synthetic pictures only, no camera
# ---------------------------------------------------------------------------
TestLimitPx = 0.03          # the doc's fit floor per line, here the limit on S in one frame
SpeckleFrames = 120         # enough to tell two paired scatters 10 % apart


def Scene(Lines, Turn=0.0, MidRow=380.0, MidCol=640.0, Peak=0.7, Phase=None):
    """The electrons a whole camera picture collects, with the calculator's line model: Gaussian
    lines of its waist and the beam's Gaussian along them. Returns the first row and the rows that
    have light. Lines is a list of (distance from the first line in um, relative power). Phase adds
    the first two lines as fields with that phase between them (specular electrode); None adds
    powers (no interference)."""
    W0 = P["LineFwhm"] / math.sqrt(2.0 * math.log(2.0))
    Along = 0.5 * P["BeamDiaMm"] * 1000.0
    T, Sub = math.radians(Turn), 6
    Far = [X / UmPerPx for X, _ in Lines]
    Tilt = abs(math.tan(T)) * max(MidCol, Width - MidCol)
    R0 = max(0, int(MidRow + min(Far) - Tilt - 12))
    R1 = min(Height, int(MidRow + max(Far) + Tilt + 13))
    Rows = (np.arange((R1 - R0) * Sub) + 0.5) / Sub - 0.5 + R0 - MidRow
    Cols = np.arange(Width) - MidCol
    Across = (Rows[:, None] * math.cos(T) - Cols[None, :] * math.sin(T)) * UmPerPx
    Env = np.exp(-((Rows[:, None] * math.sin(T) + Cols[None, :] * math.cos(T)) * UmPerPx / Along) ** 2)
    Fields = [math.sqrt(Power) * np.exp(-((Across - X) / W0) ** 2) * Env for X, Power in Lines]
    Light = sum(F ** 2 for F in Fields)
    if Phase is not None:
        Light = Light + 2.0 * math.cos(Phase) * Fields[0] * Fields[1]
    Light = Light.reshape(R1 - R0, Sub, Width).mean(axis=1)
    return R0, Light / Light.max() * Peak * P["FullWellE"]


def Expose(Rng, R0, Electrons):
    """One 8-bit frame of a Scene, with shot noise and read noise as in the calculator."""
    Electrons = np.minimum(Rng.poisson(Electrons), P["FullWellE"]) + Rng.normal(0, P["ReadNoiseE"], Electrons.shape)
    Img = np.zeros((Height, Width), np.uint8)
    Img[R0:R0 + len(Electrons)] = np.clip(np.round(Electrons / P["FullWellE"] * FullScale), 0, FullScale)
    return Img


def Picture(Rng, Lines, **Where):
    return Expose(Rng, *Scene(Lines, **Where))


def SpeckleJob(Seed, Frames, Ratio):
    """Errors in px of the calculator's own fit and of FitFrame on the same speckled frames, 2 mm of line."""
    Rng, STrue, Out = np.random.default_rng(Seed), Calc.Spacing(P["DNominal"], IDes, P["NFilm"]), []
    for _ in range(Frames):
        Small, Xp, X1, X2, W0 = Calc.SimulateImage(Rng, P, STrue, True, "diffuse", Ratio, None, np, 2048)
        Img = np.zeros((Height, Width), np.uint8)
        R, C = Rng.integers(0, Height - Small.shape[0]), Rng.integers(0, Width - Small.shape[1])
        Img[R:R + Small.shape[0], C:C + Small.shape[1]] = Small
        Out.append(((Calc.FitTwo(Xp, Small.sum(axis=1), X1, X2, W0) - STrue) / UmPerPx,
                    FitFrame(Img, WantCols)["s_px"] - STrue / UmPerPx))
    return Out


class FakeDevice:
    """A camera and the stage in front of it, for the selftest's dry run of the whole desk test."""

    Defaults = {"EXPOSURE": -5.0, "GAIN": 16.0, "GAMMA": 220.0, "SHARPNESS": 3.0, "AUTO_EXPOSURE": 1.0}

    def __init__(self, Rng):
        self.Rng, self.Now, self.Stuck, self.Refuse = Rng, dict(self.Defaults), set(), set()
        self.Mode, self.Streaming = "yuy2", None
        self.Px = 6.2               # the true um per px, which the script has to find out
        self.Lines, self.Lift, self.Power, self.Drift = [(50.0, 1.0)], 0.0, 1.0, 0.0
        self.Seen, self.Light = None, None

    def Render(self):
        Swell = 1.0 + self.Lift * abs(math.cos(Calc.Rad(2 * IDes)) / math.cos(Calc.Rad(IDes))) / 75.0
        Lines = [(0.0, 1.0)] + [((S + self.Drift) * Swell * UmPerPx / self.Px, Power) for S, Power in self.Lines]
        Row = 380.0 - 2.0 * math.sin(Calc.Rad(IDes)) * self.Lift * 1000.0 / self.Px
        Peak = self.Power * 1000.0 * 2.0 ** self.Now["EXPOSURE"] / 7.8125 * 0.8
        if self.Seen != (Lines, Row, Peak):
            self.Seen, self.Light = (Lines, Row, Peak), Scene(Lines, 1.5, Row, 610.0, Peak)
        return Expose(self.Rng, *self.Light)


class FakeCap:
    """cv2.VideoCapture as OpenCV 5.0.0 behaves on Windows (see Backends)."""

    def __init__(self, Device, Api, Params):
        self.Device, self.Api, self.Params, self.Img = Device, Api, dict(zip(Params[::2], Params[1::2])), None
        assert Device.Streaming is None, "two streams at once"
        Device.Streaming = self

    def isOpened(self):
        return True

    def release(self):
        self.Device.Streaming = None

    @staticmethod
    def Name(Id):
        return next((Name for Name in ControlNames if Prop(Name) == Id), None)

    def set(self, Id, Value):
        Name = self.Name(Id)
        if Name in self.Device.Refuse or Name not in self.Device.Now:
            return False
        if Name not in self.Device.Stuck:
            self.Device.Now[Name] = float(Value)
        return True

    def get(self, Id):
        Table = self.Device.Defaults if self.Api == cv2.CAP_MSMF else self.Device.Now
        return Table.get(self.Name(Id), -1.0)

    def read(self):
        if self.Device.Mode == "color":
            return True, np.zeros((Height, Width, 3), np.uint8)
        if self.Device.Mode == "mjpeg":
            return True, np.zeros((1, 81234), np.uint8)
        if self.Img is None or self.Device.Mode != "frozen":
            self.Img = self.Device.Render()
        Raw = np.full((Height, Width, 2), 128, np.uint8)
        Raw[:, :, 0] = self.Img
        return True, Raw.reshape(1, -1)


class FakeOperator:
    """Answers the prompts and does to FakeDevice what the operator does to the stage."""

    def __init__(self, Device, Answers):
        self.Device, self.Answers, self.Said, self.Asked, self.Jitter = Device, Answers, [], [], 0.15
        self.Blur, self.Laser = 0.0, 0.2
        G, F = Calc.Gain(IDes, P["NGlass"]), Calc.Gain(IDes, 1.476)
        self.Samples = {"C1": [(171.3 * G, 1.0)], "C2": [(101.2 * G, 1.0)], "N1": [(1003.0 * F, 0.8)],
                        "S2": [(69.0 * F, 0.8)], "S4": [(70.5 * F, 0.8), (141.0 * F, 0.3)], "S1": [(71.0 * F, 0.1)],
                        "S3": [(280.0 * F, 0.1)], "W1": [(80.0 * F, 0.8)], "thin": [(56.0 * F, 0.8)]}

    def Say(self, Text=""):
        self.Said.append(Text)

    def Ask(self, Text, Key=None):
        self.Asked.append(Text)
        if Key == "mark":
            self.Device.Lift = 0.0
            return ""
        if isinstance(Key, tuple):
            Name, Place = Key
            D = self.Device
            D.Lines = self.Samples[Series[Name]["Sample"]]
            if Name in ("static", "balance", "mark"):
                D.Drift = 0.0
            elif not Name.startswith("focus") or Place == 0:
                D.Drift = D.Rng.normal(0.0, self.Jitter)    # a sample lifted and put back
            else:
                D.Drift += self.Blur                        # a line that wanders out of focus
            D.Power = self.Laser if Name == "linearity" else 1.0
            D.Lift = (0.0, SweepMm, -SweepMm)[Place] if Name.startswith("focus") else 0.05 if Place == 0 and Series[Name]["Mark"] else 0.0
            return ""
        return self.Answers.get(Key, "")


def SelfTest(Speckle=SpeckleFrames):
    Failed = []
    Start = time.time()

    def Check(Name, Good, Text=""):
        print("  %-4s %s%s" % ("ok" if Good else "FAIL", Name, ": " + Text if Text else ""), flush=True)
        if not Good:
            Failed.append(Name)

    Rng = np.random.default_rng(557)
    STrue = Calc.Spacing(P["DNominal"], IDes, P["NFilm"])
    SPx = STrue / UmPerPx
    print("Selftest, no camera. S true %.3f px at D %.0f um, limit %.2f px per frame."
          % (SPx, P["DNominal"], TestLimitPx))

    def Errors(Name, Cases):
        """Each case: (true S in px, FitFrame result). All must be ok and inside the limit."""
        Off = np.array([Fit["s_px"] - True_ if Fit["state"] == "ok" else 9.0 for True_, Fit in Cases])
        Check(Name, np.max(np.abs(Off)) <= TestLimitPx,
              "worst %.4f px over %d frames" % (np.max(np.abs(Off)), len(Off)))

    Pool = ThreadPoolExecutor(3)
    Jobs = [Pool.submit(SpeckleJob, 5570 + K, Speckle // 3, 5.0) for K in range(3)]     # section 5 reads them

    print("1. Without speckle")
    Errors("no interference, 1:1", [(SPx, FitFrame(Picture(Rng, [(0, 1), (STrue, 1)]), WantCols)) for _ in range(5)])
    Errors("specular electrode, 16 phases, 1:1", [(SPx, FitFrame(Picture(
        Rng, [(0, 1), (STrue, 1)], Phase=K * math.pi / 8), WantCols)) for K in range(16)])
    Cases = []
    for K in range(4):
        Small = Calc.SimulateImage(Rng, P, STrue, True, "specular", 1.0, K * math.pi / 2, np, 2048)[0]
        Img = np.zeros((Height, Width), np.uint8)
        Img[200:200 + Small.shape[0], 500:500 + Small.shape[1]] = Small
        Cases.append((SPx, FitFrame(Img, WantCols)))
    Errors("specular electrode, the calculator's own frames", Cases)

    print("2. Whole pictures")
    for Turn in (-5.0, -2.0, 1.0, 5.0):
        Errors("turned %+.0f deg" % Turn, [(SPx, FitFrame(Picture(
            Rng, [(0, 1), (STrue, 0.3)], Turn=Turn, Phase=1.0 + K), WantCols)) for K in range(2)])
    Errors("off center", [(SPx, FitFrame(Picture(Rng, [(0, 1), (STrue, 0.5)], MidRow=R, MidCol=C, Phase=2.0), WantCols))
                          for R, C in ((40, 250), (720, 1050), (400.37, 300.5))])
    for Ratio in (3.0, 10.0, 20.0, 1.0 / 5.0, 1.0 / 20.0):
        Cases = [(SPx, FitFrame(Picture(Rng, [(0, 1), (STrue, 1.0 / Ratio)], Phase=K * math.pi / 2), WantCols))
                 for K in range(4)]
        Errors("top to electrode %g:1, 4 phases" % Ratio, Cases)
        Check("  its ratio", all(abs(F["ratio"] / Ratio - 1.0) < 0.15 for _, F in Cases),
              ", ".join("%.3g" % F["ratio"] for _, F in Cases))
    Fit = FitFrame(Picture(Rng, [(0, 1), (-STrue, 0.4)], MidRow=300.0), WantCols, "high")
    Check("top line on the high rows", Fit["state"] == "ok" and abs(Fit["s_px"] - SPx) < TestLimitPx
          and abs(Fit["top_row"] - 300.0) < 0.1 and abs(Fit["ratio"] - 2.5) < 0.2, "row %.2f" % Fit["top_row"])
    Cases = []
    for _ in range(3):
        Img = Picture(Rng, [(0, 1), (STrue, 0.5)])
        Img[Rng.integers(365, 405, 40), Rng.integers(0, Width, 40)] = FullScale - 1
        Cases.append((SPx, FitFrame(Img, WantCols)))
    Errors("40 hot pixels around the lines", Cases)
    for Um, Index, Text in ((170.0, P["NGlass"], "C1, 170 um of glass"), (1000.0, P["NFilm"], "N1, 1000 um")):
        S = Calc.Spacing(Um, IDes, Index)
        Errors(Text, [(S / UmPerPx, FitFrame(Picture(Rng, [(0, 1), (S, 0.6)], Turn=2.0), WantCols))])
    Fit = FitFrame(Picture(Rng, [(0, 1), (STrue, 0.8), (2 * STrue, 0.5)]), WantCols)
    Check("a second electrode at 2 S does not disturb the first", Fit["state"] == "ok"
          and abs(Fit["s_px"] - SPx) < TestLimitPx and abs(float(Fit["other_lines_px"]) - 2 * SPx) < 0.6,
          "S %.3f, third line at %s px" % (Fit["s_px"], Fit["other_lines_px"]))

    print("3. Pictures that must not give a reading")
    F = 1.0 / Calc.Gain(IDes, P["NFilm"]) * UmPerPx

    def Refused(Name, Img, Reason):
        Fit = Judge(FitFrame(Img, WantCols), F, P["DNominal"])
        Check(Name, Fit["state"] == "norange" and Fit["reason"].startswith(Reason), Fit["reason"])

    Refused("one line", Picture(Rng, [(0, 1)]), "one line")
    Refused("laser off", np.clip(np.round(Rng.normal(0, 0.6, (Height, Width))), 0, 255).astype(np.uint8), "no line")
    Refused("electrode one layer down (2 S)", Picture(Rng, [(0, 1), (2 * STrue, 0.5)]), "outside")
    Refused("saturated", Picture(Rng, [(0, 1), (STrue, 0.5)], Peak=3.0), "saturated")
    Img = Picture(Rng, [(0, 1), (STrue, 0.5)])
    Hidden = Img.copy()
    Hidden[:, 640 - 100:640 + 101] = 0
    Refused("60 % of the columns dark", Hidden, "too few")
    Hidden = Img.copy()
    Hidden[:, 640 - 40:640 + 41] = 0
    Fit = FitFrame(Hidden, WantCols)
    Check("24 % of the columns dark still reads", Fit["state"] == "ok" and abs(Fit["s_px"] - SPx) < TestLimitPx,
          "%d of %d columns good" % (Fit["cols_good"], Fit["cols"]))

    print("4. The whole desk test on a fake camera and a scripted operator")
    with tempfile.TemporaryDirectory(prefix="rmr_gauge_") as Temp:
        DryRun(Path(Temp), Rng, Check)

    print("5. Speckle, diffuse electrode, %d frames of 2 mm at 5:1" % Speckle)
    Off = np.array([Pair for Job in Jobs for Pair in Job.result()])
    Pool.shutdown()
    Theirs, Ours = Off.std(axis=0, ddof=1)
    Bias, Count = float(Off[:, 1].mean()), len(Off)
    # Two scatters of the same frames never come out equal. Pitman and Morgan: with equal true
    # scatters, the sum and the difference of the pairs are uncorrelated. "Worse" is one-sided, 5 %.
    Corr = float(np.corrcoef(Off[:, 1] + Off[:, 0], Off[:, 1] - Off[:, 0])[0, 1])
    Shared = float(np.corrcoef(Off.T)[0, 1])
    Student = Corr * math.sqrt((Count - 2) / (1.0 - Corr ** 2))
    Tell = math.exp(1.66 * math.sqrt((1.0 - Shared ** 2) / (Count - 2))) - 1.0
    Check("scatter no worse than the calculator's fit of the same frames", Student <= 1.66 and Tell <= 0.10,
          "%.4f px against %.4f px, ratio %.3f; the test tells a ratio of %.2f"
          % (Ours, Theirs, Ours / Theirs, 1.0 + Tell))
    Check("no bias beyond chance", abs(Bias) <= 3.0 * Ours / math.sqrt(Count), "%+.4f px" % Bias)
    print("       One frame, 1 sigma: S %.3f um, D %.3f um. %d of %d frames are off by more than %.2f px."
          % (Ours * UmPerPx, Ours * UmPerPx / Calc.Gain(IDes, P["NFilm"]),
             int(np.sum(np.abs(Off[:, 1]) > TestLimitPx)), Count, TestLimitPx))
    print("%s after %.0f s." % ("PASS" if not Failed else "FAIL (%d): %s" % (len(Failed), "; ".join(Failed)),
                                time.time() - Start))
    return 1 if Failed else 0


def DryRun(Temp, Rng, Check):
    Device = FakeDevice(Rng)
    Device.Stuck = {"GAMMA"}
    Answers = {"c1_um": "171.3", "c1_err_um": "0.45", "c2_um": "101.0", "n1_um": "1003", "n1_err_um": "2",
               "s2_ref_um": "69.5", "s2_ref_err_um": "1", "s1_true_um": "71", "tilt_deg": "0.3", "polarizer_deg": "1.5",
               "laser_deg": "40", "s2_line": "speckled", "cure_low_wet": "y", "cure_full_wet": "y", "thin_clean": "y"}
    Op = FakeOperator(Device, Answers)
    Setup = dict(DefaultSetup("msmf"), camera=1, readback_camera=1)
    Sess = Session.Create(Temp / "good", Setup)

    def Opener(Index, Api, Params):
        return FakeCap(Device, Api, Params)

    def Run(Name, Frames=2, Which=None):
        return RunSeries(Which or Sess, Name, Op, Camera(Setup, Opener), LinearDefault("msmf"), None, Frames)

    def Raises(Name, Text, Job):
        try:
            Job()
        except GaugeError as Problem:
            Check(Name, Text in str(Problem), str(Problem)[:70])
        else:
            Check(Name, False, "nothing was refused")

    Check("an empty session is NOT RUN on G1 to G9", {V[0] for V in Criteria(Sess)[0].values()} == {"NOT RUN"}
          and len(Criteria(Sess)[0]) == 9)
    Raises("a series before the mark", "no height mark", lambda: Run("glass"))
    Raises("a session inside the repo", "inside a git repo", lambda: Session.Create(Path(__file__).parent / "x", Setup))
    for Mode, Text in (("color", "raw"), ("mjpeg", "raw"), ("frozen", "same picture")):
        Device.Mode = Mode
        Raises("a camera that sends %s frames" % Mode, Text, lambda: Run("balance"))
    Device.Mode = "yuy2"
    Check("the camera is released after an error", Device.Streaming is None)
    for Name in Series:
        Run(Name)
    Gs, Cal = Criteria(Sess)
    Lines = Summary(Sess)
    for Name in sorted(Gs):
        Check("%s passes on a good gauge" % Name, Gs[Name][0] == "PASS", Gs[Name][1])
    Check("the scale is found", abs(Cal["K"] / Device.Px - 1.0) < 0.005, "K %.4f, true %.4f" % (Cal["K"], Device.Px))
    Check("the summary says GO", Lines[-1].startswith("GO"), Lines[-1])
    Text = Linearity(*Sess.Latest("linearity"))
    Check("linearity passes", Text[0] == "PASS", Text[1])
    Meta = Sess.Latest("static")[0]
    Check("only the setting that did not take is reported", Meta["not_taken"] ==
          ["GAMMA did not take: asked 100, camera reports 220"], "; ".join(Meta["not_taken"]))
    Check("every control is saved", set(ControlNames) <= set(Meta["controls_before"]) and set(ControlNames) <= set(Meta["controls_after"]))
    Check("the height is set by the lines before a series", sum("turn the three" in T.lower() for T in Op.Asked) >= 10
          and all(Row["height_ok"] == "1" for Row in Sess.Latest("static")[1]))
    Totals = [Refit(Folder.parent) for Folder in sorted((Temp / "good").glob("*/series.json"))]
    Check("a refit from the saved frames gives the same numbers", sum(T[1] for T in Totals) == 0,
          "%d series, %d frames, %d differ" % (len(Totals), sum(T[0] for T in Totals), sum(T[1] for T in Totals)))

    def Fails(Name, Text, Change):
        Saved = json.dumps(Sess.Data)
        Change()
        Got = Criteria(Sess)[0][Name]
        Check("%s: %s" % (Name, Text), Got[0] == "FAIL", Got[1])
        Sess.Data = json.loads(Saved)

    def Set(**Values):
        return lambda: Sess.Data["answers"].update(Values)

    Fails("G1", "C2 is 4 um thinner", Set(c2_um=97.0))
    Fails("G4", "the reference is 5 um off", Set(s2_ref_um=74.5))
    Fails("G5", "not a clean reading", Set(thin_clean=False))
    Fails("G6", "S1 reads a wrong layer", Set(s1_true_um=90.0))
    Fails("G7", "a cured spot", Set(cure_full_wet=False))
    Fails("G8", "a coarse micrometer", Set(n1_err_um=8.0))
    Op.Jitter = 3.0
    Fails("G2", "placements scatter", lambda: Run("placements"))
    Check("  and the summary names the fallback", any(Line.startswith("FALLBACK") for Line in Summary(Sess)))
    Op.Jitter = 0.15
    Run("placements")
    Op.Samples["S2"] = [(Op.Samples["S2"][0][0], 0.3)]
    Fails("G3", "a dim electrode line", lambda: Run("balance"))
    Check("  and the summary says NO-GO", any(Line.startswith("NO-GO") for Line in Summary(Sess)))
    Op.Samples["S2"] = [(Op.Samples["S2"][0][0], 0.8)]
    Op.Blur = 0.6
    Fails("G9", "S moves in the focus sweep", lambda: Run("focus-s2"))
    Op.Blur = 0.0
    Real, Op.Ask = Op.Ask, lambda Text, Key=None: (Op.__class__.Ask(Op, Text, (Key[0], 0) if isinstance(Key, tuple) else Key))
    Run("focus-s2")
    Check("G9 is NOT RUN when the stage did not move", Criteria(Sess)[0]["G9"][0] == "NOT RUN", Criteria(Sess)[0]["G9"][1])
    Op.Ask = Real

    Op.Laser = 1.0
    Run("linearity")
    Text = Linearity(*Sess.Latest("linearity"))
    Check("linearity fails on a saturated exposure", Text[0] == "FAIL" and "saturated" in Text[1], Text[1])

    File = next(iter(sorted((Temp / "good").glob("static_*/p01_f01.png"))))
    SavePng(File, np.roll(LoadPng(File), 1, axis=0))
    Check("a changed picture shows in the refit", Refit(File.parent) == (2, 1))


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------
def DefaultSetup(Backend):
    """About 7.8 ms, inside G3's 10 ms. V4L2 counts 0.1 ms, Windows gives log2 of seconds."""
    return {"backend": Backend, "exposure": 78.0 if Backend == "v4l2" else -7.0, "gain": GainMin, "gamma": GammaNeutral,
            "sharpness": SharpnessOff, "top": "low", "nominal_um": P["DNominal"], "roi": None}


def LinearDefault(Backend):
    """Four exposures up to 31 ms. Long ones, because UVC counts whole 0.1 ms: at 0.5 ms the
    camera's own rounding is as large as the 5 % limit."""
    return [40.0, 80.0, 160.0, 320.0] if Backend == "v4l2" else [-8.0, -7.0, -6.0, -5.0]


def NumberList(Text):
    return [float(Part) for Part in Text.split(",")]


def Numbers(Text):
    try:
        return NumberList(Text)
    except ValueError:
        raise GaugeError("%r is not a number." % Text) from None


def ParseSetup(Key, Text):
    if Key == "top":
        if Text not in ("low", "high"):
            raise GaugeError("top is low or high.")
        return Text
    if Key == "roi":
        if Text in ("", "none"):
            return None
        Box = [int(V) for V in Numbers(Text)]
        if len(Box) != 4 or not (0 <= Box[0] < Box[1] <= Width and 0 <= Box[2] < Box[3] <= Height):
            raise GaugeError("roi is first column, end column, first row, end row, for example 200,1100,100,700.")
        return Box
    Value = Numbers(Text)[0]
    if Key.endswith("camera") and (Value < 0 or Value != int(Value)):
        raise GaugeError("%s is a whole number." % Key)
    if Key == "nominal_um" and Value <= 0:
        raise GaugeError("%s is a positive number." % Key)
    return int(Value) if Key.endswith("camera") else Value


def Main():
    Args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    Args.add_argument("--selftest", action="store_true", help="synthetic frames only, no camera")
    Sub = Args.add_subparsers(dest="Command")
    Backend = "msmf" if sys.platform == "win32" else "v4l2"
    Default = DefaultSetup(Backend)
    New = Sub.add_parser("new", help="start a session folder")
    New.add_argument("--camera", type=int, required=True, help="the gauge camera's index. 0 is often a laptop's webcam")
    New.add_argument("--readback-camera", type=int, help="its index on DirectShow, if it differs (Windows)")
    New.add_argument("--backend", choices=sorted(Backends), default=Backend)
    New.add_argument("--exposure", type=float, help="Windows: log2 of seconds (-7 is 7.8 ms). Linux: units of 0.1 ms")
    New.add_argument("--gain", type=float, default=Default["gain"], help="the camera's minimum gain (default %(default)g)")
    New.add_argument("--gamma", type=float, default=Default["gamma"], help="neutral gamma (default %(default)g, for 1.0)")
    New.add_argument("--sharpness", type=float, default=Default["sharpness"])
    New.add_argument("--top", choices=("low", "high"), default="low", help="picture rows nearer the laser's side")
    New.add_argument("--nominal", type=float, default=Default["nominal_um"], help="layer thickness aimed at, um")
    LiveArgs = Sub.add_parser("live", help="print the lines' numbers until Ctrl+C (steps 2, 5 and 6)")
    LiveArgs.add_argument("--exposure", type=float)
    LiveArgs.add_argument("--show", action="store_true", help="also show the picture")
    RunArgs = Sub.add_parser("run", help="capture one series")
    RunArgs.add_argument("series", choices=list(Series))
    RunArgs.add_argument("--exposures", type=NumberList, help="linearity only: four values, for example=-8,-7,-6,-5")
    RunArgs.add_argument("--times-ms", type=NumberList, help="linearity only: their true times, if known")
    SetArgs = Sub.add_parser("set", help="change an answer or a camera setting of the session")
    SetArgs.add_argument("pairs", nargs="+", metavar="NAME=VALUE")
    RefitArgs = Sub.add_parser("refit", help="fit the saved frames again")
    RefitArgs.add_argument("series", nargs="?", choices=list(Series))
    SummaryArgs = Sub.add_parser("summary", help="G1 to G9")
    for Parser in (New, LiveArgs, RunArgs, SetArgs, RefitArgs, SummaryArgs):
        Parser.add_argument("--session", required=True, metavar="DIR")
    A = Args.parse_args()
    if A.selftest:
        return SelfTest()
    if not A.Command:
        Args.print_help()
        return 2
    Op = Console()
    if A.Command == "new":
        Setup = dict(DefaultSetup(A.backend), camera=A.camera, gain=A.gain, gamma=A.gamma, sharpness=A.sharpness,
                     top=A.top, nominal_um=A.nominal,
                     readback_camera=A.camera if A.readback_camera is None else A.readback_camera)
        if A.exposure is not None:
            Setup["exposure"] = A.exposure
        Sess = Session.Create(A.session, Setup)
        Op.Say("Session %s. Class 3R laser: beam below eye level, black stage, laser off when changing samples." % Sess.Folder)
        Op.Say("The script never switches the laser. Exposure %.3g ms." % ExposureMs(A.backend, Setup["exposure"]))
        return 0
    Sess = Session(A.session)
    Setup = Sess.Data["setup"]
    if A.Command == "live":
        Live(Sess, Op, Camera(Setup), Setup["exposure"] if A.exposure is None else A.exposure, A.show)
    elif A.Command == "run":
        Exposures = A.exposures or LinearDefault(Setup["backend"])
        if len(Exposures) != 4 or (A.times_ms and len(A.times_ms) != 4):
            raise GaugeError("The linearity series takes four exposures (and four times).")
        RunSeries(Sess, A.series, Op, Camera(Setup), Exposures, A.times_ms)
    elif A.Command == "set":
        for Pair in A.pairs:
            Key, Equal, Text = Pair.partition("=")
            if not Equal:
                raise GaugeError("Write NAME=VALUE, for example c1_um=170.8")
            if Key in Setup and Key != "backend":
                Setup[Key] = ParseSetup(Key, Text)
            else:
                Sess.Data["answers"][Key] = ParseAnswer(Key, Text)
            Op.Say("%s = %s" % (Key, Setup.get(Key, Sess.Answer(Key))))
        Sess.Save()
    elif A.Command == "refit":
        Folders = [F.parent for F in sorted(Sess.Folder.glob((A.series or "*") + "_[0-9]*/series.json"))]
        for Folder in Folders:
            Op.Say("%s: %d frames, %d differ from the live fit (refit.csv)" % ((Folder.name,) + Refit(Folder)))
        if not Folders:
            raise GaugeError("No saved series.")
    elif A.Command == "summary":
        Text = "\n".join(Summary(Sess)) + "\n"
        (Sess.Folder / "summary.txt").write_text(Text, encoding="utf-8")
        Op.Say(Text)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(Main())
    except GaugeError as Problem:
        sys.exit("ERROR: %s" % Problem)
    except KeyboardInterrupt:
        sys.exit("Stopped. An unfinished series does not count; run it again.")
