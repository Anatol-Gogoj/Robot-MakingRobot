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
                                             # with --use the summary takes the new fit
    python tools/thickness_gauge_capture.py summary --session DIR            # G1 to G9

SERIES, in the order of the doc's section 12: side, linearity, balance, align, mark, glass, check,
slab, static, placements, spots, focus-s2, focus-n1, s4, s1, s3, w1, thin.

The script names each manual step and waits. It never switches the laser, never opens a serial
port and never moves anything. A session folder holds one folder per series with the raw frames
(PNG, lossless), frames.csv and series.json. Keep it on a local disk outside the repo.

Picture layout: the lines run along the sensor's long side, so along the rows. Each picture
column is one fit across both lines. "Row" is therefore the position across the lines. The top
surface's line is the one nearer the laser's side. The series "side" finds out whether that is
the low or the high rows: the lines move toward the laser's side when the sample is raised.
"""

import argparse
import csv
import json
import math
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")  # the camera opens much faster

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from scipy.optimize import curve_fit  # noqa: E402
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
FarPx = 40.0                # a second line further off than this can be one that the lens blurs (slab N1)
WideFwhm = 2.0 * FwhmPx     # and it is, if it is wider than this
SlabBlocks = 9              # such a pair is also fitted in this many stretches of the line, for its scatter
Window = (0.5, 1.5)         # doc section 2: accepted range, in nominal thicknesses
SatPart = 0.02              # a line counts as saturated above this part of its columns (a stuck pixel is one)
ClipPart = 0.15             # this many columns with one and the same peak count: the camera clips there
ClipMinCounts = 100         # looked for above this count only
RatioSpan = 3.0             # a line ratio further than this factor from the expected one is a stray line
GlassRatio = 1.1            # front to back reflection of a glass slip near Brewster's angle

DropFrames = 6              # thrown away after a settings change or a wait: ASSUMED enough
Fps = 10                    # YUY2 at 1280 x 800 (doc section 4)
GainMin = 0.0               # OpenCV cannot ask a control for its range: ASSUMED minimum
GammaNeutral = 100.0        # UVC gives gamma in hundredths, so 100 is 1.0: ASSUMED for this camera
SharpnessOff = 0.0

MarkPx = 2.0                # doc step 6: the top line sits on the mark within this
MarkFwhm = 0.10             # and its width matches S2's within this part
LinearLimit = 0.05          # doc step 3
SweepMm = 0.2               # doc step 10, focus sweep
SweepTolMm = 0.05           # how far the measured stage move may be from it
HeightErrMm = P["ZErrMm"]   # doc section 8: the height error the budget allows
LensUm = 1000.0 * Calc.ThinLens(P["LensF"], P["Mag"])[0]    # object distance of the camera lens
LensNa = Calc.NaObject(P["Mag"], P["LensN"])                # its aperture as the film sees it
FocusTurnMm = 0.7           # the camera's focus screw, per turn (fixture, issue #558)
FocusStep = 0.25            # turns each way in step 6; a full turn would blur the lines into each other
AxisTolMm = P["AxisErrMm"]  # step 6: the electrode line is this near to the lens axis
AxisSpots = 3               # step 6: spots of S2 read at both ends of the focus sweep, about 2 mm apart
SlopeLimit = 5.0            # step 6: S may change by this much per mm of stage height, um
AlignMm = 0.1               # step 6: height sweep, each way
SpeckleUm = 0.18            # um of S, 1 sigma of one spot's speckle (the selftest prints it)
FocusTolMm = 0.03           # the script asks for another turn of the screws outside this
SideMinPx = 5.0             # step 2: the lines have to move at least this far
PlaceSpread = 0.05          # places of a calibration that differ by more than this are not averaged
LostPart = 0.2              # a series that lost more of its frames than this stands against a go
ScaleFar = 0.25             # a scale further than this from nominal gets a warning

Limits = {                  # doc section 12, pass/fail table
    "G1Um": 2.5, "G2PlacementUm": 1.0, "G2StaticUm": 0.5, "G3Part": 0.5, "G3Ms": 10.0,
    "G4Um": 2.0, "G5Um": 60.0, "G8Index": 0.005, "G9Um": 0.3,
}
GoNeeds = ("G1", "G2", "G3", "G6", "G7", "G9")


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


def FitColumns(X, Y, Start, Free=(0, 1, 2, 3, 4, 5)):
    """Levenberg-Marquardt on every column at once, on the parameters in Free. Returns Par, rms
    residual and converged."""
    Par = np.array(Start, dtype=float)
    N, K = X.shape
    Lam = np.full(N, 1e-3)
    Done = np.zeros(N, bool)
    Model, Jac = GaussModel(Par, X)
    Cost = np.sum((Y - Model) ** 2, axis=1)
    Eye, Free = np.eye(len(Free)), list(Free)
    for _ in range(FitMaxIter):
        Part = Jac[:, :, Free]
        Hess = np.einsum("nki,nkj->nij", Part, Part)
        Grad = np.einsum("nki,nk->ni", Part, Y - Model)
        Diag = np.einsum("nii->ni", Hess) + 1e-12
        Step = np.zeros_like(Par)
        Step[:, Free] = np.linalg.solve(Hess + (Lam[:, None] * Diag)[:, :, None] * Eye, Grad[:, :, None])[:, :, 0]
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
    # Speckle breaks a line that the lens blurs into several peaks. Far from the first line they are
    # joined: Wide holds the width of each such line by its row.
    Broad, Wide = cv2.GaussianBlur(Prof.reshape(-1, 1), (0, 0), 3.0).ravel(), {}
    Far, _ = find_peaks(Broad, height=0.5 * Floor, prominence=0.5 * Floor)
    for Row in Far[np.abs(Far - Peaks[0]) > FarPx]:
        Fwhm = HalfWidth(Prof, int(Row))[1]
        if Fwhm > WideFwhm:
            Wide[float(Row)] = Fwhm
            Peaks = np.append(Peaks[np.abs(Peaks - Row) > 1.5 * Fwhm], Row)
    Peaks = Peaks[np.argsort(np.abs(Peaks - Peaks[0]))]
    return {"Center": Center, "Cols": Cols, "Slope": float(Best), "Peaks": Peaks.astype(float),
            "Fill": Fill, "Wide": Wide}


def ClipLevel(Img, Cols):
    """The count at which lines are cut off: full scale, or a lower one that many columns share as
    their peak (a camera that sends video levels stops at 235)."""
    Peaks = np.sort(Img[:, Cols].max(axis=0))
    Level = int(Peaks[int(0.99 * (len(Peaks) - 1))])        # above it, only a few hot pixels
    if Level >= ClipMinCounts and np.mean(Peaks == Level) >= ClipPart:
        return Level
    return FullScale


def TopColumns(Img, Found, Clip):
    """The top line alone in every column, with the same model as the pair. Returns the parameters,
    the widths, and which columns are good and which are saturated."""
    H, Cols, Slope, Center = Img.shape[0], Found["Cols"], Found["Slope"], Found["Center"]
    Pred = Found["Peaks"][0] + Slope * (Cols - Center)
    Reach = int(math.ceil(2.2 * FwhmPx))
    Rows = np.round(Pred).astype(int)[:, None] + np.arange(-Reach, Reach + 1)
    Y, X = Img[np.clip(Rows, 0, H - 1), Cols[:, None]].astype(float), Rows.astype(float)
    Ones = np.ones(len(Cols))
    Par, Rms, Done = FitColumns(X, Y, np.stack([np.maximum(Y.max(axis=1) - Found["Fill"], 1.0), Pred, 0.0 * Ones, Pred,
                                                2.0 * FwhmPx / GaussFwhm * Ones, Found["Fill"] * Ones], axis=1), (0, 1, 4, 5))
    Fwhm, Cut = Par[:, 4] * math.sqrt(2.0 * math.log(2.0)), (Y >= Clip).any(axis=1)
    Good = (Done & ~Cut & (Rows.min(axis=1) >= 0) & (Rows.max(axis=1) < H) & (np.abs(Par[:, 1] - Pred) < 2.5)
            & (Par[:, 0] > np.maximum(MinColumnCounts, 2.0 * Rms)) & (Fwhm > 0.4 * FwhmPx) & (Fwhm < 3.0 * FwhmPx))
    return Par, Fwhm, Good, Cut


def FitTop(Img, Found, Clip):
    """The top line alone: its row at the picture's middle, height and width. A line too weak for the
    fit gets them from the averaged profile."""
    Cols, Slope, Center = Found["Cols"], Found["Slope"], Found["Center"]
    Par, Fwhm, Good, _ = TopColumns(Img, Found, Clip)
    if Good.sum() < MinGoodPart * len(Cols):
        Prof = Shear(Img.astype(float) - Found["Fill"], Cols, Center, Slope, 0.0)
        Peak, Wide = HalfWidth(Prof, int(Found["Peaks"][0]))
        return {"top_row": float(Found["Peaks"][0]) + Slope * (0.5 * Img.shape[1] - Center), "top_peak": Peak, "fwhm_px": Wide}
    M, B = np.polyfit(Cols[Good] - 0.5 * Img.shape[1], Par[Good, 1], 1)
    return {"top_row": float(B), "top_peak": float(np.percentile(Par[Good, 0], 90)),
            "fwhm_px": float(np.median(Fwhm[Good])) * math.cos(math.atan(M))}


# A point out of focus lights the round lens aperture; across the lines that is a half ellipse
Aperture = np.cos(np.arange(1, 26) * math.pi / 26)
ApertureW = np.sin(np.arange(1, 26) * math.pi / 26) ** 2 / 13.0


def BlurredLine(X, A, C, R, B, W):
    """A line of 1/e2 radius W, blurred by a lens aperture of radius R, plus an offset. A is its
    height without the blur, so that it stands for the line's power."""
    return A * (np.exp(-2.0 * ((np.asarray(X)[:, None] - C - R * Aperture) / W) ** 2) @ ApertureW) + B


def FitProfile(Prof, Row1, Row2, Wide):
    """The sharp top line near Row1 and the blurred electrode line near Row2 in one averaged profile:
    (C1, C2, power 1, power 2, height 2), or None. Each line has its own width and window."""
    X, Reach = np.arange(len(Prof)), 2.2 * FwhmPx
    try:
        Near = np.abs(X - Row1) <= Reach
        (A1, C1, W, _), _ = curve_fit(lambda X, A, C, W, B: BlurredLine(X, A, C, 0.0, B, W), X[Near], Prof[Near],
                                      [Prof[Near].max(), Row1, 2.0 * FwhmPx / GaussFwhm, 0.0])
        W, C2, R = abs(W), Row2, Wide / math.sqrt(3.0)
        for _ in range(3):                      # the window follows the line
            Near = np.abs(X - C2) <= R + 1.5 * Reach
            Line = curve_fit(lambda X, A, C, R, B: BlurredLine(X, A, C, R, B, W), X[Near], Prof[Near],
                             [Prof[Near].max() * R / W, C2, R, 0.0])[0]
            C2, R = float(Line[1]), min(abs(float(Line[2])), 2.0 * Wide)
    except (RuntimeError, ValueError, TypeError):
        return None
    High = float(BlurredLine([C2], Line[0], C2, R, 0.0, W)[0])
    Rms = float(np.std(Prof[Near] - BlurredLine(X[Near], *Line, W)))
    if not (A1 > 0 and High > max(0.5 * MinPeakCounts, 2.0 * Rms) and abs(C1 - Row1) < 2.5 and abs(C2 - Row2) < 0.5 * Wide
            and Reach <= C1 < len(Prof) - Reach and R + Reach <= C2 < len(Prof) - R - Reach):
        return None
    return float(C1), C2, float(A1), float(Line[0]), High


def FitWide(Img, Want, Found, Clip, Out):
    """Fill Out for a pair whose electrode line the lens blurs: under 1 mm of film its light seems to
    come from 0.76 mm nearer, which makes it about 17 px wide. A single column shows only speckle
    there, so both lines are fitted in the profile averaged along the top line."""
    Cols, Center, Row1, Row2 = Found["Cols"], Found["Center"], Found["Peaks"][0], Found["Peaks"][1]
    Par, Fwhm, Good, Cut = TopColumns(Img, Found, Clip)
    Out["cols_saturated"] = Out["cols_top_saturated"] = int(Cut.sum())
    Out.update(FitTop(Img, Found, Clip))
    Pairs, Used, Slope = [], np.zeros(len(Cols), bool), Found["Slope"]
    Light = Img.astype(float) - Found["Fill"]
    if Good.sum() >= 10:
        Slope = float(np.polyfit(Cols[Good] - float(Center), Par[Good, 1], 1)[0])
        Row1 = float(np.median(Par[Good, 1] - Slope * (Cols[Good] - Center)))
        for Block in np.array_split(np.arange(len(Cols)), SlabBlocks):
            Mine = Block[Good[Block]]
            Pair = FitProfile(Shear(Light, Cols[Mine], Center, Slope, 0.0), Row1, Row2, Found["Wide"][Row2]) \
                if len(Mine) >= 0.5 * len(Block) else None
            if Pair:
                Pairs.append(Pair)
                Used[Mine] = True
    Out["cols_good"] = int(Used.sum())
    Out["cols_failed"] = Want - Out["cols_good"] - Out["cols_saturated"]
    Whole = FitProfile(Shear(Light, Cols[Used], Center, Slope, 0.0), Row1, Row2, Found["Wide"][Row2]) if len(Pairs) > 1 else None
    if Used.sum() < MinGoodPart * Want or not Whole:
        Out["reason"] = "saturated" if Out["cols_saturated"] > 0.5 * Want else "too few good columns"
        return Out
    Turn = math.cos(math.atan(Slope))
    Off = np.array([Pair[1] - Pair[0] for Pair in Pairs]) * Turn
    Out.update(state="ok", s_px=abs(Whole[1] - Whole[0]) * Turn, slope_deg=math.degrees(math.atan(Slope)),
               scatter_px=float(Off.std(ddof=1)), s_sem_px=float(Off.std(ddof=1) / math.sqrt(len(Off))),
               electrode_peak=Whole[4], ratio=Whole[2] / Whole[3])
    return Out


def FitFrame(Img, Want, Top="low", Roi=None):
    """Fit one picture (uint8 counts). Lengths in px. s_px is the spacing square to the lines;
    a peak is the 90th percentile over the columns of a line's height above the background. With
    one line in the picture, or a pair that cannot be fitted, top_row, top_peak and fwhm_px are the
    first line's own fit."""
    Out = {"state": "norange", "reason": "", "s_px": NaN, "s_sem_px": NaN, "scatter_px": NaN, "slope_deg": NaN,
           "top_row": NaN, "fwhm_px": NaN, "top_peak": NaN, "electrode_peak": NaN, "ratio": NaN,
           "cols": Want, "cols_good": 0, "cols_saturated": 0, "cols_top_saturated": 0, "cols_failed": Want,
           "max_count": int(Img.max()), "clip_count": FullScale,
           "line_count": 0, "other_lines_px": ""}
    Found = FindLines(Img, Want, Top, Roi)
    if Found is None:
        Out["reason"] = "no line"
        return Out
    Peaks, Cols, Center, Slope = Found["Peaks"], Found["Cols"], Found["Center"], Found["Slope"]
    Out["line_count"] = len(Peaks)
    Out["clip_count"] = Clip = ClipLevel(Img, Cols)
    H = Img.shape[0]
    Reach = int(math.ceil(2.2 * FwhmPx))
    Pred1 = Peaks[0] + Slope * (Cols - Center)
    First = np.round(Pred1).astype(int)
    # Rows are given at the picture's middle column, which does not move with the bright stretch
    ToMiddle = 0.5 * Img.shape[1] - Center
    Out["top_row"] = float(Peaks[0]) + Slope * ToMiddle
    Out["slope_deg"] = math.degrees(math.atan(Slope))
    if len(Peaks) < 2:
        Out["reason"] = "one line"
        Out.update(FitTop(Img, Found, Clip))
        Rows = np.clip(First[:, None] + np.arange(-Reach, Reach + 1), 0, H - 1)
        Out["cols_saturated"] = Out["cols_top_saturated"] = int((Img[Rows, Cols[:, None]] >= Clip).any(axis=1).sum())
        return Out
    Turn = math.cos(math.atan(Slope))
    Out["other_lines_px"] = " ".join("%.2f" % (abs(R - Peaks[0]) * Turn) for R in Peaks[2:])
    if Peaks[1] in Found["Wide"]:
        return FitWide(Img, Want, Found, Clip, Out)
    # Rows used around the two lines, relative to the first one. A third line gets cut off halfway.
    Gap = int(round(Peaks[1] - Peaks[0]))
    Rel = np.union1d(np.arange(-Reach, Reach + 1), Gap + np.arange(-Reach, Reach + 1))
    if len(Peaks) > 2:
        Half = 0.5 * (Peaks[2] + Peaks[1]) - Peaks[0]
        Rel = Rel[Rel < Half] if Gap > 0 else Rel[Rel > Half]
    Sigma = FwhmPx / GaussFwhm
    Rows = First[:, None] + Rel[None, :]
    Inside = (Rows.min(axis=1) >= 0) & (Rows.max(axis=1) < H)
    Raw = Img[np.clip(Rows, 0, H - 1), Cols[:, None]]
    Y = Raw.astype(float)
    X = Rows.astype(float)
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
    Cut = (Raw >= Clip) & Inside[:, None]
    Sat = Cut.any(axis=1)
    CutTop = Cut & (np.abs(X - Pred1[:, None]) <= np.abs(X - Pred2[:, None]))
    Good = (Inside & ~Sat & Done & (Par[:, 0] > Limit) & (Par[:, 2] > Limit)
            & (Fwhm > 0.4 * FwhmPx) & (Fwhm < 3.0 * FwhmPx)
            & (np.abs(Par[:, 1] - Pred1) < 2.5) & (np.abs(Par[:, 3] - Pred2) < 2.5))
    Out["cols_saturated"], Out["cols_top_saturated"] = int(Sat.sum()), int(CutTop.any(axis=1).sum())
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
        Out.update(FitTop(Img, Found, Clip))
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


def IsCut(Row, Key="cols_saturated"):
    """Whether a frame's lines (or, with cols_top_saturated, its top line) are saturated."""
    return int(Row[Key]) > SatPart * int(Row["cols"])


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
# ManualExposure is the AUTO_EXPOSURE value to write. MSMF gets none: writing an exposure time makes
# it manual there, while writing AUTO_EXPOSURE would set the time itself (0, which is one second).
# Whether auto exposure is off cannot be read back on Windows; the exposure sweep of step 3 shows it.
Backends = {
    "msmf": {"ReadBack": "dshow", "ManualExposure": None},
    "v4l2": {"ReadBack": "v4l2", "ManualExposure": 1.0},
}
Apis = {"msmf": cv2.CAP_MSMF, "dshow": cv2.CAP_DSHOW, "v4l2": cv2.CAP_V4L2}


def Prop(Name):
    return getattr(cv2, "CAP_PROP_" + Name)


def ExposureMs(Backend, Value):
    """Exposure time of a control value: V4L2 counts 0.1 ms, Windows gives log2 of seconds."""
    return 0.1 * Value if Backend == "v4l2" else 1000.0 * 2.0 ** Value


def Shorter(Backend, Value):
    """The control value for half the exposure time, or None at the end of the range."""
    New = float(int(Value) // 2) if Backend == "v4l2" else Value - 1.0
    return New if ExposureMs(Backend, New) >= 0.1 else None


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
        self.Cap, self.Last, self.Refused, self.Exposure = None, None, [], None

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
        self.Exposure = Exposure
        self.Refused = [Name for Name, Value in self.Wanted(Exposure).items()
                        if not self.Cap.set(Prop(Name), Value)]
        self.Drop()

    def Wanted(self, Exposure):
        """Auto exposure goes off first; the exposure value written after it is the one that stays."""
        Manual = Backends[self.Setup["backend"]]["ManualExposure"]
        return dict({} if Manual is None else {"AUTO_EXPOSURE": Manual}, EXPOSURE=Exposure,
                    GAIN=self.Setup["gain"], GAMMA=self.Setup["gamma"], SHARPNESS=self.Setup["sharpness"])

    def SetExposure(self, Value):
        """Change the exposure of the running stream. False if the camera refused it."""
        Took = bool(self.Cap.set(Prop("EXPOSURE"), Value))
        if Took:
            self.Exposure = Value
        self.Drop()
        return Took

    def Grab(self):
        Ok, Buffer = self.Cap.read()
        if not Ok or Buffer is None:
            raise GaugeError("The camera sent no frame.")
        return Buffer

    def Drop(self):
        for _ in range(DropFrames):
            if not self.Cap.grab():
                raise GaugeError("The camera sent no frame.")

    def Read(self):
        """One new raw frame. Sensor noise never repeats, so equal frames mean a frozen stream, and
        that would pass for perfect repeatability. A frame without any light may repeat (laser off)."""
        for _ in range(5):
            Y, Chroma = Luma(self.Grab())
            if self.Last is None or Y.max() == Y.min() or not np.array_equal(Y, self.Last):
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
        """Lines that say which wanted settings did not take."""
        if "READBACK" in Values:
            return ["settings NOT CHECKED: " + Values["READBACK"]]
        Lines = []
        for Name, Value in self.Wanted(Exposure).items():
            Got = Values[Name]
            if Got != Value:
                Lines.append("%s did not take: asked %g, camera reports %g%s"
                             % (Name, Value, Got, " (the camera refused it)" if Name in self.Refused else ""))
        return Lines


# ---------------------------------------------------------------------------
# Session: one folder, session.json, one folder per series
# ---------------------------------------------------------------------------
LaserOff = "Laser OFF before anything is opened. "
# What the operator is asked: key, question, kind. Empty answers stay open and count as NOT RUN.
Questions = {
    "c1_um": ("C1 by micrometer: 5 readings, commas between (um)", "numbers"),
    "c1_own_err_um": ("The micrometer's own uncertainty at C1, 1 sigma, after its zero check (um)", "number"),
    "c2_um": ("C2 by micrometer: 5 readings, commas between (um)", "numbers"),
    "n1_um": ("Slab N1 by micrometer between glass slides: 5 readings, commas between (um)", "numbers"),
    "n1_own_err_um": ("The micrometer's own uncertainty at N1, 1 sigma, both slides and the press on the slab "
                      "included (um)", "number"),
    "s2_ref_um": ("S2 film thickness by profilometer or micrometer (um)", "number"),
    "s2_ref_err_um": ("Uncertainty of that S2 thickness (um)", "number"),
    "film_index": ("Film index at 635 nm from a refractometer (Enter if there is none)", "number"),
    "s1_true_um": ("S1 film thickness by profilometer or micrometer (um)", "number"),
    "s1_true_err_um": ("Uncertainty of that S1 thickness (um)", "number"),
    "s3_true_um": ("S3 total film thickness by profilometer or micrometer (um)", "number"),
    "s3_true_err_um": ("Uncertainty of that S3 thickness (um)", "number"),
    "balance_best": ("G3's limit is missed. Is this the best light, balance and focus you can reach? Say n while step 6 "
                     "has not set the focus (y / n)", "yesno"),
    "tilt_deg": ("Laser arm tilt from its start position (deg). The drawn fixture has no scale: turns of the tilt "
                 "screw x 0.57, clockwise is minus", "number"),
    "polarizer_deg": ("Polarizer angle from p (deg)", "number"),
    "laser_deg": ("Laser body angle (deg)", "number"),
    "s2_line": ("Is S2's electrode line sharp, or speckled like laser light on paper (sharp / speckled / unclear)", "line"),
    "cure_low_wet": ("W1, 10 min at the step 5 power: is the spot as wet as an unlit one (y / n)", "yesno"),
    "cure_full_wet": ("W1, 10 min at full power: is the spot as wet as an unlit one (y / n)", "yesno"),
    "thin_clean": ("Thinnest layer: does it read cleanly, two separate lines and steady numbers (y / n)", "yesno"),
    "room_start_c": ("Room temperature at the start (C)", "number"),
    "room_end_c": ("Room temperature at the end (C)", "number"),
}


def ParseNumber(Key, Text):
    try:
        Value = float(Text)
    except ValueError:
        raise GaugeError("%s needs a number, not %r." % (Key, Text)) from None
    Signed = Key.endswith("_deg") or Key.endswith("_c")
    if not math.isfinite(Value) or (Value <= 0 and not Signed):
        raise GaugeError("%s needs a positive number, not %r." % (Key, Text))
    return Value


def ParseAnswer(Key, Text):
    """An operator's answer as a value; None for an empty one."""
    if Key not in Questions:
        raise GaugeError("Unknown name %s. Known: %s" % (Key, ", ".join(Questions)))
    Text = Text.strip()
    Kind = Questions[Key][1]
    if not Text:
        return None
    if Kind == "numbers":
        Values = [ParseNumber(Key, Part) for Part in Text.split(",") if Part.strip()]
        if not Values or max(Values) > 1.2 * min(Values):
            raise GaugeError("%s: these readings differ by more than 20 %%. Check the typing." % Key)
        return Values
    if Kind == "number":
        Value = ParseNumber(Key, Text)
        if Key == "film_index" and not 1.3 <= Value <= 1.8:
            raise GaugeError("film_index should lie between 1.3 and 1.8.")
        return Value
    if Kind == "yesno":
        if Text.lower() not in ("y", "yes", "n", "no"):
            raise GaugeError("%s needs y or n, not %r." % (Key, Text))
        return Text.lower().startswith("y")
    for Known in ("sharp", "speckled", "unclear"):
        if len(Text) > 1 and Known.startswith(Text.lower()):
            return Known
    raise GaugeError("%s needs sharp, speckled or unclear, not %r." % (Key, Text))


class Console:
    """The operator at the keyboard. The selftest replaces it."""

    def Say(self, Text=""):
        print(Text, flush=True)

    def Ask(self, Text, Key=None):
        try:
            return input(Text).strip()
        except EOFError:
            raise GaugeError("No keyboard: this command waits for the operator at each step.") from None


class Quiet(Console):
    def Say(self, Text=""):
        pass


def Places(Count, Frames, Text):
    return [(Text % (K + 1, Count), Frames, 0.0) for K in range(Count)]


def Heights(Sample, Spots, Frames):
    """The places of a focus sweep: at the mark, above it and below it, the same spots each time."""
    Out = []
    for Lift, Word in ((0.0, ""), (SweepMm, "UP"), (-SweepMm, "DOWN")):
        for Spot in range(Spots):
            Where = " %s spot %d of %d" % ("to" if Spot else "on", Spot + 1, Spots) if Spots > 1 else " on"
            Text = LaserOff + "%s %s%s, then laser on." % ("Move" if Spot else "Put", Sample, Where)
            if Word and Spots == 1:
                Text = "Leave %s where it is." % Sample
            if Word and Spot == 0:
                Text += " Then turn the three stage screws together: stage %s to %.1f mm %s the mark." % (
                    Word, SweepMm, "above" if Lift > 0 else "below")
            Out.append((Text, Frames, Lift))
    return Out


# Each series: doc step, sample, whether the height mark is checked first, what to do before,
# the places (prompt, frames, stage height against the mark in mm), and what is asked before and after.
Series = {
    "side": dict(Step=2, Sample="card", Mark=False, Ask=(), After=(), Intro=
        "Which side of the picture is the laser's? This decides which line is the top surface's.",
        Places=[(LaserOff + "Put the white card on the stage, then laser on. One thin line must show.", 5, 0.0),
                ("Do not touch the card. Turn the three stage screws together: stage UP by about %.1f mm." % SweepMm,
                 5, 0.0)]),
    "linearity": dict(Step=3, Sample="C1", Mark=False, Ask=("room_start_c",), After=(), Intro=
        LaserOff + "Put C1 across the slide gap, then laser on. The brighter line must stay unsaturated at "
        "the longest exposure; turn the laser body down if it does not.",
        Places=[("", 5, 0.0)] * 4),
    "balance": dict(Step=5, Sample="S2", Mark=False, Ask=(), After=("tilt_deg", "polarizer_deg", "laser_deg", "s2_line"),
        Intro="Step 4: the laser has been on for 15 minutes. " + LaserOff + "Put S2 on, then laser on. "
        "Polarizer at p, tilt the laser arm to the minimum of the top line, lock it. Turn the polarizer toward s "
        "until the top line is 1 to 3 times the electrode line (1.8 or less, or G3 cannot pass), then the laser "
        "body until the brighter line peaks at 70 to 90 % of full scale. This comes before the height mark, because "
        "turning the laser also moves the line, by up to 0.5 mm. 'live' shows all of these.",
        Places=[("", 5, 0.0)]),
    "align": dict(Step=6, Sample="S2", Mark=False, Ask=(), After=(), Intro=
        "S2 stays as step 5 left it. This step puts the electrode line on the lens axis and into focus. It takes "
        "one or two rounds. Mark three spots on S2, about 2 mm apart, and move S2 only when asked. Loosen the clamp screw of the camera sled. 'skip' at any question ends it unfinished.",
        Places=[("", 10, 0.0)]),
    "mark": dict(Step=6, Sample="S2", Mark=False, Ask=(), After=(), Intro=
        "S2 stays as the alignment left it. This height becomes the mark for every later series.", Places=[("", 5, 0.0)]),
    "glass": dict(Step=7, Sample="C1", Mark=True, Ask=("c1_um", "c1_own_err_um"), After=(), Intro=
        "Glass calibration (route 2).",
        Places=Places(5, 20, LaserOff + "Lift C1 and put it back across the slide gap, line on the dot, "
                      "then laser on (placement %d of %d).")),
    "check": dict(Step=8, Sample="C2", Mark=True, Ask=("c2_um",), After=(), Intro="Check on the second glass slip.",
        Places=Places(5, 20, LaserOff + "Lift C2 and put it back, line on the dot, then laser on "
                      "(placement %d of %d).")),
    "slab": dict(Step=9, Sample="N1", Mark=True, Ask=("n1_um", "n1_own_err_um"), After=(), Intro=
        "Slab N1 (route 1 and the index).",
        Places=Places(3, 20, LaserOff + "Put N1 on a new spot over the electrode, then laser on (spot %d of %d).")),
    "static": dict(Step=10, Sample="S2", Mark=True, Ask=(), After=(), Intro="S2, static repeatability.",
        Places=[(LaserOff + "Put S2 on, line on the film over the electrode, then laser on. Do not touch "
                 "anything until this series ends.", 20, 0.0)]),
    "placements": dict(Step=10, Sample="S2", Mark=True, Ask=("s2_ref_um", "s2_ref_err_um"), After=(), Intro=
        "S2, placements at the same marked spot.",
        Places=Places(10, 5, LaserOff + "Lift S2 and put it back on the same marked spot, then laser on "
                      "(placement %d of %d).")),
    "spots": dict(Step=10, Sample="S2", Mark=True, Ask=(), After=(), Intro="S2, spots 2 mm apart.",
        Places=Places(5, 5, LaserOff + "Move S2 by 2 mm to the next spot, then laser on (spot %d of %d).")),
    "focus-s2": dict(Step=10, Sample="S2", Mark=True, Ask=(), After=(), Intro=
        "Focus sweep on S2, 5 spots about 2 mm apart at each height, the same spots each time.", Places=Heights("S2", 5, 4)),
    "focus-n1": dict(Step=10, Sample="N1", Mark=True, Ask=(), After=(), Intro="Focus sweep on N1.",
        Places=Heights("N1", 1, 20)),
    "s4": dict(Step=11, Sample="S4", Mark=True, Ask=(), After=(), Intro="S4, two layers, each over an electrode.",
        Places=[(LaserOff + "Put S4 on, then laser on.", 20, 0.0)]),
    "s1": dict(Step=12, Sample="S1", Mark=True, Ask=("s1_true_um", "s1_true_err_um"), After=(), Intro="S1, one layer, no electrode.",
        Places=[(LaserOff + "Put S1 on, then laser on.", 20, 0.0)]),
    "s3": dict(Step=12, Sample="S3", Mark=True, Ask=("s3_true_um", "s3_true_err_um"), After=(), Intro=
        "S3, several layers, no electrode.", Places=[(LaserOff + "Put S3 on, then laser on.", 20, 0.0)]),
    "w1": dict(Step=13, Sample="W1", Mark=True, Ask=(), After=("cure_low_wet", "cure_full_wet"), Intro=
        "W1, no cure. The film is wet: D uses the cured film's index and is only a rough number.",
        Places=[(LaserOff + "Put the freshly made W1 on, then laser on. The frames are taken first; the 10 minutes "
                 "on one spot at this power, the 10 minutes on a second spot at full power, and the touch test with a "
                 "clean pin come after them.", 20, 0.0)]),
    "thin": dict(Step=14, Sample="thin", Mark=True, Ask=(), After=("thin_clean", "room_end_c"), Intro=
        "The thinnest layer the owner could spin over an electrode.",
        Places=Places(10, 5, LaserOff + "Lift the sample and put it back on the same spot, then laser on "
                      "(placement %d of %d).")),
}
OverElectrode = ("S2", "S4", "N1", "W1", "thin")        # their second line is the CNT electrode's
GoSamples = ("C1", "C2", "S2", "N1")    # the two-line samples that a go rests on
MustRead = GoSamples + ("W1", "thin")   # all samples with two lines; a lost place can be taken again

FitKeys = ("state", "reason", "s_px", "s_sem_px", "scatter_px", "slope_deg", "top_row", "fwhm_px", "top_peak",
           "electrode_peak", "ratio", "cols", "cols_good", "cols_saturated", "cols_top_saturated", "cols_failed",
           "max_count", "clip_count", "line_count", "other_lines_px", "d_um")
Columns = ("series", "sample", "step", "place", "lift_mm", "frame", "file", "time", "exposure", "exposure_ms",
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
            {"created": Now(), "setup": Setup, "answers": {}, "side": None, "mark": None,
             "touched": {}}, indent=1), encoding="utf-8")
        return Session(Folder)

    def Save(self):
        Temp = self.File.with_suffix(".tmp")
        Temp.write_text(json.dumps(self.Data, indent=1), encoding="utf-8")
        os.replace(Temp, self.File)

    def Answer(self, Key):
        return self.Data["answers"].get(Key)

    def Micrometer(self, Which):
        """The mean of a sample's micrometer readings, or None."""
        Got = self.Answer(Which + "_um")
        return float(np.mean(Got)) if Got else None

    def MicrometerErr(self, Which):
        """1 sigma of that mean: the readings' spread over sqrt(n), and the micrometer's own error,
        which more readings do not reduce. None while one of the two is missing."""
        Got, Own = self.Answer(Which + "_um"), self.Answer(Which + "_own_err_um")
        if not Got or len(Got) < 2 or Own is None:
            return None
        return math.sqrt(np.var(Got, ddof=1) / len(Got) + Own ** 2)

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
    """The series.json of a run, or None for one that is missing or unreadable (an unfinished run)."""
    try:
        return json.loads((Folder / "series.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def ReadRows(File):
    with open(File, newline="", encoding="utf-8") as Handle:
        return list(csv.DictReader(Handle))


# ---------------------------------------------------------------------------
# From spacing to thickness
# ---------------------------------------------------------------------------
GlassSamples = ("C1", "C2")


def IsOk(Row):
    return Row["state"] == "ok"


def Usable(Row):
    """Two good lines. A frame that missed only the window counts: the window is judged again with
    the calibration known now."""
    return Row["state"] == "ok" or Row["reason"].startswith("outside")


def PlaceMeans(Rows, Use=Usable):
    """Per place: the mean S over the frames that Use accepts, px, in the order taken. NaN for a lost
    place: one with fewer than half of its frames accepted."""
    Out = {}
    for Row in Rows:
        Out.setdefault(int(Row["place"]), []).append(Number(Row["s_px"]) if Use(Row) else NaN)
    return [(float(np.nanmean(V)) if np.isfinite(V).sum() >= 0.5 * len(V) else NaN) for V in Out.values()]


def StepOf(Name):
    return "series %s (step %d)" % (Name, Series[Name]["Step"])


def Straight(Px, ScaleUm):
    """Spacing in px without the deep electrode error: a speckled electrode line seems to come from a
    point nearer to the lens than the film's surface, so it is seen too large (calculator section 8)."""
    D = np.asarray(Px) * ScaleUm / Calc.Gain(IDes, P["NFilm"])
    return Px * (1.0 - Calc.Nearer(IDes, P["NFilm"]) * D / LensUm)


def CalPlaces(Sess, Name):
    """(mean S of each place of a calibration series, "") or (None, why it cannot be used)."""
    Run = Sess.Latest(Name)
    if not Run:
        return None, StepOf(Name)
    Sample = Series[Name]["Sample"]
    PerPx, Want = UmPerPx / Calc.Gain(IDes, P["NGlass"] if Sample in GlassSamples else P["NFilm"]), Nominal(Sess, Sample)
    Means = np.array(PlaceMeans(Run[1], lambda Row: Usable(Row) and InWindow(Number(Row["s_px"]) * PerPx, Want)))
    if not np.isfinite(Means).all():
        return None, "a reading at every place of %s (place %d has none)" % (
            StepOf(Name), 1 + int(np.argmin(np.isfinite(Means))))
    Spread = float(np.max(np.abs(Means / Means.mean() - 1.0)))
    if Spread > PlaceSpread:
        return None, "steady places in %s (they differ by up to %.0f %%)" % (StepOf(Name), 100 * Spread)
    return Means, ""


def Calibration(Sess, Speckled=None):
    """K (um of S per px, from C1), K1 (um of D per px, from N1) and what they carry. A missing one
    is absent, and Why says what it needs. Warn holds scales far from the nominal one. Speckled says
    whether the electrode lines get the deep electrode correction; None takes the operator's answer."""
    Cal = {"Why": {}, "Warn": [], "Speckled": Sess.Answer("s2_line") != "sharp" if Speckled is None else Speckled}
    Means, Why = CalPlaces(Sess, "glass")
    C1 = Sess.Micrometer("c1")
    if Means is None or C1 is None:
        Cal["Why"]["K"] = Why or "answer c1_um (step 7)"
    else:
        Ks = Calc.Spacing(C1, IDes, P["NGlass"]) / Means
        Cal["K"], Cal["KStd"] = float(Ks.mean()), float(Ks.std(ddof=1))
        Err = Sess.MicrometerErr("c1")
        if Err:
            T = Calc.InnerAngle(IDes, P["NGlass"])
            Cal["KRel"] = math.sqrt((Err / C1) ** 2 + Cal["KStd"] ** 2 / len(Ks) / Cal["K"] ** 2
                                    + (P["NGlassErr"] / (P["NGlass"] * math.cos(T) ** 2)) ** 2)
    Means, Why = CalPlaces(Sess, "slab")
    N1 = Sess.Micrometer("n1")
    if Means is None or N1 is None:
        Cal["Why"]["K1"] = Why or "answer n1_um (step 9)"
    else:
        Means = Straight(Means, Cal.get("K", UmPerPx)) if Cal["Speckled"] else Means
        Cal["SlabPx"] = float(Means.mean())
        Cal["SlabRel"] = float(Means.std(ddof=1) / math.sqrt(len(Means)) / Cal["SlabPx"])
        Cal["K1"] = N1 / Cal["SlabPx"]
    for Name, Want, Text in (("K", UmPerPx, "K (C1)"), ("K1", UmPerPx / Calc.Gain(IDes, P["NFilm"]), "K1 (N1)")):
        if Name in Cal and abs(Cal[Name] / Want - 1.0) > ScaleFar:
            Cal["Warn"].append("%s is %.3f um per px, but %.3f was designed. Check the micrometer value and the lens spacer."
                               % (Text, Cal[Name], Want))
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
    Key = {"C1": "c1", "C2": "c2", "N1": "n1"}.get(Sample)
    if Key:
        return Sess.Micrometer(Key) or {"C1": P["GlassUm"], "C2": 100.0, "N1": P["SlabUm"]}[Sample]
    return Sess.Data["setup"]["nominal_um"]


def ExpectedRatio(Sess, Name):
    """The top to electrode ratio a series should show: glass by Fresnel, S2 as step 5 left it.
    None where nothing is known."""
    Sample = Series[Name]["Sample"]
    if Sample in GlassSamples:
        return GlassRatio
    Run = Sess.Latest("balance") if Sample == "S2" and Name != "balance" else None
    Known = [Number(Row["ratio"]) for Row in Run[1] if IsOk(Row)] if Run else []
    return float(np.median(Known)) if Known else None


def Judge(Fit, UmPerSPx, NominalUm, Ratio=None):
    """Add the thickness and apply the window rule (doc section 2) to a fitted frame. With an
    expected line ratio, a pair far from it is refused too: one of the two is a stray line."""
    Fit["d_um"] = Fit["s_px"] * UmPerSPx
    if Fit["state"] == "ok" and Ratio and not 1.0 / RatioSpan <= Fit["ratio"] / Ratio <= RatioSpan:
        Fit["state"], Fit["reason"] = "norange", "line ratio %.2g but %.2g expected (a stray line?)" % (Fit["ratio"], Ratio)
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
    """Ask the operator. A saved answer is shown, and Enter keeps it."""
    for Key in Keys:
        Old = Sess.Answer(Key)
        Hint = "" if Old is None else " [Enter keeps %s]" % (
            ", ".join("%g" % V for V in Old) if isinstance(Old, list) else Old)
        while True:
            try:
                Value = ParseAnswer(Key, Op.Ask("  %s%s: " % (Questions[Key][0], Hint), Key))
                break
            except GaugeError as Problem:
                Op.Say("  %s" % Problem)
        if Value is not None:
            Sess.Data["answers"][Key] = Value
            Sess.Save()
        elif Old is None:
            Op.Say("  Left open.")


def FitHere(Sess, Img):
    Setup = Sess.Data["setup"]
    return FitFrame(Img, WantCols, Setup["top"], Setup["roi"])


def AutoExpose(Sess, Op, Cam):
    """Start from the session's exposure and halve it until no line is saturated. Balance and
    linearity never come here."""
    if Cam.Exposure != Sess.Data["setup"]["exposure"]:
        Cam.SetExposure(Sess.Data["setup"]["exposure"])
    while IsCut(FitHere(Sess, Cam.Read()[0])):
        New = Shorter(Sess.Data["setup"]["backend"], Cam.Exposure)
        if New is None or not Cam.SetExposure(New):
            Op.Say("  WARNING: a line is SATURATED and the exposure does not get shorter.")
            return
        Op.Say("  A line is saturated. Exposure is now %.3g ms." % ExposureMs(Sess.Data["setup"]["backend"], New))


def Settle(Sess, Op, Cam, LiftMm=0.0):
    """Bring the stage to a height by the lines: onto the mark (doc step 6), or LiftMm above it for
    the focus sweep. True once it is there, False if the operator skips it."""
    Mark = Sess.Data["mark"]
    while True:
        Cam.Drop()
        AutoExpose(Sess, Op, Cam)
        Fits = [FitHere(Sess, Cam.Read()[0]) for _ in range(3)]
        Row, Fwhm, Slope = [float(np.median([Fit[Key] for Fit in Fits])) for Key in ("top_row", "fwhm_px", "slope_deg")]
        if Row != Row:
            Op.Say("  No line found.")
        else:
            Lift = LiftUm(Sess.Data["setup"], Row, Mark["top_row"], Slope)
            Text = "  Top line %+.1f px from the mark: the sample is %.0f um %s it." % (
                Row - Mark["top_row"], abs(Lift), "above" if Lift > 0 else "below")
            if LiftMm:
                Op.Say(Text)
                if abs(1e-3 * Lift - LiftMm) <= FocusTolMm:
                    return True
                if Lift * LiftMm < 0 and abs(Lift) > 50.0:
                    Op.Say("  If the stage did move %s, the laser's side is wrong: run 'side' again."
                           % ("up" if LiftMm > 0 else "down"))
            else:
                Wide = Fwhm / Mark["fwhm_px"] - 1.0
                Op.Say(Text + (" Line width %+.0f %% against S2's." % (100.0 * Wide) if Wide == Wide else ""))
                RowOk, WideOk = abs(Row - Mark["top_row"]) <= MarkPx, abs(Wide) <= MarkFwhm
                if RowOk and WideOk:
                    return True
                if RowOk:
                    Op.Say("  The height is right, but %s." % (
                        "the width is off by more than %.0f %%. Check that the sample lies flat and is clean" % (100 * MarkFwhm)
                        if Wide == Wide else "the two lines cannot be fitted: " + (Fits[-1]["reason"] or "too few good frames")))
        Goal = "%.2f to %.2f mm %s the mark" % (abs(LiftMm) - FocusTolMm, abs(LiftMm) + FocusTolMm,
                                                "above" if LiftMm > 0 else "below") if LiftMm else "within %g px" % MarkPx
        Text = Op.Ask("  Turn the three stage screws together until it is %s, then Enter. 'skip' goes on without it: "
                      % Goal, ("height", LiftMm))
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


def Touched(Sess, Name):
    """When the balance or the alignment was last begun. An aborted run counts: it may have turned a screw."""
    return Sess.Data["touched"].get(Name, "")


def LastSetup(Sess):
    """When the light, the focus or the lens axis was last changed on purpose (steps 5 and 6)."""
    return max(Touched(Sess, "balance"), Touched(Sess, "align"))


def Current(Sess, Name):
    """Whether the last balance or alignment begun was also finished, the alignment after the balance."""
    Run = Sess.Latest(Name)
    return bool(Run) and Run[0]["started"] == Touched(Sess, Name) and (
        Name == "balance" or Run[0]["started"] > Touched(Sess, "balance"))


def Ready(Sess, Name):
    """Refuse a series whose preparation is missing or out of date."""
    Mark = Sess.Data["mark"]
    if Name == "balance" and not Sess.Data["side"]:
        raise GaugeError("The laser's side of the picture is not known yet. Run 'side' (doc step 2) first.")
    if Name in ("align", "mark") and not Current(Sess, "balance"):
        raise GaugeError("Run 'balance' (doc step 5) to its end first.")
    if Name == "mark" and Sess.Answer("s2_line") != "sharp" and not Current(Sess, "align"):
        raise GaugeError("The lens axis and the focus are not set for this balance yet. Run 'align' (doc step 6) first. "
                         "Only a sharp electrode line (answer s2_line) does not need it.")
    if Series[Name]["Mark"] and not Mark:
        raise GaugeError("There is no height mark yet. Run 'mark' (doc step 6) first.")
    if Series[Name]["Mark"] and Mark["set"] < max(LastSetup(Sess), Sess.Data["side"] or ""):
        raise GaugeError("The height mark is older than the last side, balance or align step. Run 'mark' (doc step 6) again.")


class Skipped(Exception):
    """The operator ended the alignment."""


def AskSkip(Op, Text, Key):
    if Op.Ask(Text + " Enter: ", Key).lower() == "skip":
        raise Skipped


def MoveRow(Sess, Op, Cam, Goal, Tol=4.0):
    """Have the operator bring the top line to a picture row with the stage."""
    while True:
        Cam.Drop()
        Fit = FitHere(Sess, Cam.Read()[0])
        Off = Fit["top_row"] - Goal
        if abs(Off) <= Tol:
            return
        Lift = LiftUm(Sess.Data["setup"], Goal, Fit["top_row"], Fit["slope_deg"])
        Where = "no line found" if Off != Off else "it is on row %.0f, so stage %s by %.2f mm" % (
            Fit["top_row"], "UP" if Lift > 0 else "DOWN", 1e-3 * abs(Lift))
        AskSkip(Op, "  Turn the three stage screws together until the top line is on row %.0f (%s), then" % (Goal, Where),
                ("row", Goal))


def Align(Sess, Op, Cam, Shoot):
    """Doc step 6 for a speckled electrode line: first the lens axis, then the focus, then both again.

    With E the electrode line's distance from the lens axis and A how much nearer than the focus plane
    its light seems to come from, S changes by E / U per mm of the camera's focus screw, and by
    -(2 sin(I) A + |cos(2I) / cos(I)| E) / U per mm of stage height. A stage move changes the focus too,
    so the screw is turned back by as much; without that, S2's lines blur into each other. Should the
    operator have the screw's direction wrong, the second reading shows it. Returns what was reached."""
    Toward = 1.0 if Sess.Data["setup"]["top"] == "low" else -1.0        # Y counts from the top line to the electrode line
    LensMm, SideMove = 1e-3 * LensUm, 2.0 * math.sin(Calc.Rad(IDes))
    AxisMove = abs(math.cos(Calc.Rad(2 * IDes)) / math.cos(Calc.Rad(IDes)))
    Got = {"ok": False, "axis_row": NaN, "center_mm": NaN, "um_per_mm": NaN, "focus_mm": NaN, "axis_err_mm": NaN}
    Way = 1.0                   # what a turn the FIRST way does to A: toward the sample raises it
    Count, Off = 0, []          # Off: how far each spot's axis reading lies from the mean of its sweep, mm

    def Measure(Lift):
        """S in um and the top line's place Y in mm."""
        nonlocal Count
        for _ in range(4):
            Cam.Drop()
            AutoExpose(Sess, Op, Cam)
            Count += 1
            Good = [Row for Row in Shoot(Count, Lift) if Usable(Row)]
            if len(Good) >= 2:
                return (UmPerPx * float(np.mean([Number(Row["s_px"]) for Row in Good])),
                        1e-3 * UmPerPx * Toward * float(np.median([Number(Row["top_row"]) for Row in Good])))
            AskSkip(Op, "  The two lines cannot be fitted here. Clean the spot (laser off while you do). If the lines blur "
                    "into each other, answer 'skip', focus by eye on two thin lines, and run align again. Else", ("retry", 0))
        raise GaugeError("The two lines are lost. Did FIRST move the camera toward the sample? Focus by eye on two thin "
                         "lines (doc step 2), then run balance and align again.")

    def Spots(Order):
        """S and Y at each spot of S2, in this order. The first one is already under the line."""
        Out = {}
        for Nr, Spot in enumerate(Order):
            if Nr:
                AskSkip(Op, "  " + LaserOff + "Slide S2 to spot %d of %d (about 2 mm apart), laser on, then" % (Spot + 1, AxisSpots),
                        ("spot", Spot))
            Out[Spot] = Measure(0.0)
        return np.array([Out[Spot] for Spot in range(AxisSpots)])

    def Center():
        """Put the electrode line on the lens axis. True if it was there at once. The speckle differs
        between the two ends of the focus sweep, so several spots are read, each at both ends."""
        nonlocal Way
        Old = None
        for Try in range(8):
            Turns = FocusStep
            AskSkip(Op, "  Turn the camera's focus screw by %g turn so that the camera moves TOWARD the sample (counterclockwise on "
                    "the drawn fixture, #558). This way is called FIRST below. Then" % Turns if Old is None and not Got["axis_row"] > 0 else "  Turn the focus screw by %g turn the FIRST way, then" % Turns, ("focus", Turns))
            Plus = Spots(range(AxisSpots))
            AskSkip(Op, "  Turn it by %g turn the OTHER way (past where it was), then" % (2 * Turns), ("focus", -2 * Turns))
            Minus = Spots(range(AxisSpots - 1, -1, -1))
            AskSkip(Op, "  Turn it by %g turn the FIRST way, back to where it was, then" % Turns, ("focus", Turns))
            Pers = (Plus - Minus)[:, 0] / (2 * Turns * FocusTurnMm)     # um per mm = Way x E / U, for each spot
            Per, Y = float(Pers.mean()), float(np.concatenate([Plus, Minus])[:, 1].mean())
            Off.append(1e-3 * LensMm * (Pers - Per))
            One = math.sqrt(float(np.sum(np.square(Off))) / (len(Off) * (AxisSpots - 1)))
            Got["axis_err_mm"] = One / math.sqrt(AxisSpots)
            if Old and abs(Y - Old[0]) > 0.5 * AxisTolMm:
                Way = math.copysign(1.0, (Per - Old[1]) * (Y - Old[0]))
            Far = 1e-3 * Per * LensMm                                   # Way x E, mm
            Op.Say("  S changes by %+.1f um per mm of focus: the electrode line is %.2f +- %.2f mm off the lens axis (goal %.2f)."
                   % (Per, abs(Far), Got["axis_err_mm"], AxisTolMm))
            Op.Say("  The %d spots scatter by %.3f mm so far (%.3f expected from speckle)." % (
                AxisSpots, One, 1e-3 * LensMm * SpeckleUm * math.sqrt(2.0) / (2 * Turns * FocusTurnMm)))
            if abs(Far) <= AxisTolMm:
                Got["center_mm"], Got["axis_row"] = Far * Way, 1e3 * Y * Toward / UmPerPx
                return Try == 0
            Goal = 1e3 * (Y - Way * Far) * Toward / UmPerPx
            if not 0.05 * Height < Goal < 0.95 * Height:
                raise GaugeError("The lens axis would be on picture row %.0f. Move the camera across the lines first." % Goal)
            Old = (Y, Per)
            MoveRow(Sess, Op, Cam, Goal)
            Back = AxisMove * Far / (SideMove * FocusTurnMm)
            if abs(Back) > 0.03:
                AskSkip(Op, "  The stage move changed the focus. Turn the focus screw by %.2f turn the %s way, then"
                        % (abs(Back), "FIRST" if Back > 0 else "OTHER"), ("focus", Back))
        raise GaugeError("The electrode line does not get onto the lens axis. Did S2 lie flat at every spot, and is its line really speckled?")

    def Focus():
        """Set the focus. True if it was right at once."""
        nonlocal Way
        Old, Turned = None, 0.0
        for Try in range(8):
            Ends = []
            for Lift in (AlignMm, -AlignMm):
                MoveRow(Sess, Op, Cam, Got["axis_row"] - Toward * 1e3 * SideMove * Lift / UmPerPx)
                Ends.append(Measure(Lift))
            MoveRow(Sess, Op, Cam, Got["axis_row"])
            Per = (Ends[0][0] - Ends[1][0]) * SideMove / (Ends[1][1] - Ends[0][1])      # um per mm of height
            if Old is not None:
                Way = math.copysign(1.0, (Old - Per) * Turned)
            Away = -(1e-3 * Per * LensMm + AxisMove * Got["center_mm"]) / SideMove
            Got["um_per_mm"], Got["focus_mm"] = Per, Away
            Op.Say("  S changes by %+.1f um per mm of height (limit %.0f): the focus is %.2f mm off." % (Per, SlopeLimit, abs(Away)))
            if abs(Per) <= SlopeLimit:
                return Try == 0
            Turned = -Away / (Way * FocusTurnMm)
            Old = Per
            AskSkip(Op, "  Turn the camera's focus screw by %.2f turn the %s way, then"
                    % (abs(Turned), "FIRST" if Turned > 0 else "OTHER"), ("focus", Turned))
            MoveRow(Sess, Op, Cam, Got["axis_row"])
        raise GaugeError("The focus does not settle. Did S2 stay where it was, and is its line really speckled?")

    try:
        for _ in range(3):
            if Center() & Focus():
                break
        Got["ok"] = abs(Got["center_mm"]) <= AxisTolMm and abs(Got["um_per_mm"]) <= SlopeLimit
        Op.Say("  Aligned. The last turn of the focus screw must be clockwise: if it was not, go slightly past and come "
               "back. Tighten the clamp of the camera sled, look at the picture again ('live'), and do not touch the "
               "screw after that.")
    except Skipped:
        Op.Say("  Left unfinished. The summary will hold this against a go.")
    return Got


def RunSeries(Sess, Name, Op, Cam, Exposures=None, TimesMs=None, MaxFrames=None):
    """Capture one series: raw frames, one CSV row per frame, and every setting read back."""
    Spec, Setup = Series[Name], Sess.Data["setup"]
    Op.Say("Step %d, series %s, sample %s." % (Spec["Step"], Name, Spec["Sample"]))
    Ready(Sess, Name)
    AskOpen(Sess, Op, Spec["Ask"])
    Op.Say(Spec["Intro"])
    if Name != "linearity":
        Exposures, TimesMs = [Setup["exposure"]] * len(Spec["Places"]), None
    TimesMs = TimesMs or [ExposureMs(Setup["backend"], E) for E in Exposures]
    UmPerSPx, Route = Factor(Sess, Spec["Sample"], Calibration(Sess))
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
                "setup": dict(Setup), "exposures": Exposures, "exposures_ms": TimesMs, "want_cols": WantCols,
                "um_per_s_px": UmPerSPx, "route": Route, "nominal_um": Nominal(Sess, Spec["Sample"]),
                "ratio": ExpectedRatio(Sess, Name), "mark": Sess.Data["mark"], "controls_before": Before,
                "controls_after": None, "not_taken": NotTaken, "retakes": [], "opencv": cv2.__version__,
                "chroma": [255, 0], "answers": {}}
        WriteMeta(Folder, Meta)
        if Name in ("balance", "align"):
            Sess.Data["touched"][Name] = Meta["started"]
            Sess.Save()
        HeightOk, Lift0 = "", None
        with open(Folder / "frames.csv", "w", newline="", encoding="utf-8") as Handle:
            Out = csv.writer(Handle)
            Out.writerow(Columns)
            def Shoot(Place, Lift, Take=1):
                """Take, save and fit one place's frames; returns their CSV rows."""
                Mine, Frames = [], Spec["Places"][0 if Name == "align" else Place - 1][1]
                for Frame in range(min(Frames, MaxFrames or Frames)):
                    Img, Chroma = Cam.Read()
                    Meta["chroma"] = [min(Meta["chroma"][0], Chroma[0]), max(Meta["chroma"][1], Chroma[1])]
                    File = "p%02d%s_f%02d.png" % (Place, "" if Take == 1 else "_take%d" % Take, Frame + 1)
                    SavePng(Folder / File, Img)
                    Fit = Judge(FitHere(Sess, Img), UmPerSPx, Meta["nominal_um"], Meta["ratio"])
                    Row = dict(Fit, series=Name, sample=Spec["Sample"], step=Spec["Step"], place=Place, lift_mm=Lift,
                               frame=Frame + 1, file=File, time=Now(), exposure=Cam.Exposure, height_ok=HeightOk,
                               exposure_ms=float(TimesMs[Place - 1] if Name == "linearity" else
                                                 ExposureMs(Setup["backend"], Cam.Exposure)))
                    Mine.append({Key: Cell(Row[Key]) for Key in Columns})
                Op.Say("  " + PlaceLine(Meta, Mine))
                return Mine

            def Keep(Mine):
                Out.writerows([Row[Key] for Key in Columns] for Row in Mine)
                Handle.flush()
                return Mine

            if Name == "align":
                Meta["align"] = Align(Sess, Op, Cam, lambda Place, Lift: Keep(Shoot(Place, Lift)))
            for Place, (Prompt, Frames, Lift) in enumerate(Spec["Places"] if Name != "align" else (), 1):
                if Prompt:
                    Op.Ask(Prompt + " Enter: ", (Name, Place - 1))
                if Name == "linearity" and Place > 1 and not Cam.SetExposure(Exposures[Place - 1]):
                    NotTaken.append("EXPOSURE %g was refused by the camera" % Exposures[Place - 1])
                    Op.Say("  WARNING: " + NotTaken[-1])
                Take = 1
                while True:
                    if Spec["Mark"] and (Take > 1 or Lift != Lift0):
                        HeightOk = int(Settle(Sess, Op, Cam, Lift))
                    else:
                        Cam.Drop()
                        if Spec["Mark"] or Name in ("side", "mark"):
                            AutoExpose(Sess, Op, Cam)
                    Lift0, Mine = Lift, Shoot(Place, Lift, Take)
                    if Name == "linearity" or Spec["Sample"] not in MustRead or sum(map(Usable, Mine)) >= 0.5 * len(Mine):
                        break
                    Text = Op.Ask("  No reading there. Clean the sample or put it on again (laser off), then 'r' takes "
                                  "this place again. Enter keeps it as lost: ", (Name, "retake"))
                    if Text.lower() != "r":
                        break
                    Meta["retakes"].append("place %d, take %d: %s" % (Place, Take, Mine[0]["reason"]))
                    WriteMeta(Folder, Meta)
                    Take += 1
                Keep(Mine)
        After = Meta["controls_after"] = Cam.ReadBack()
        Late = [Line for Line in Cam.Check(Cam.Exposure, After) if Line not in NotTaken]
    finally:
        Cam.Close()
    if "READBACK" not in Before and "READBACK" not in After:
        Late += ["%s changed from %g to %g" % (Key, Before[Key], After[Key]) for Key in sorted(set(Before) & set(After))
                 if Before[Key] != After[Key] and Key not in Cam.Wanted(0)]
    for Line in Late:
        NotTaken.append("after the series: " + Line)
        Op.Say("  WARNING: " + NotTaken[-1])
    if Meta["chroma"][1] - Meta["chroma"][0] > 4:
        Op.Say("  WARNING: the picture has color (chroma %d to %d). Is this the mono camera?" % tuple(Meta["chroma"]))
    Rows = ReadRows(Folder / "frames.csv")
    if Name == "side":
        FindSide(Sess, Op, Rows)
    if Name == "mark":
        SetMark(Sess, Op, Rows)
    Meta["complete"] = True
    WriteMeta(Folder, Meta)
    for Line in SeriesReport(Meta, Rows):
        Op.Say("  " + Line)
    # These answers belong to this run: the ones of an earlier run go
    Missed = Name in ("balance", "mark") and Current(Sess, "balance") and ElectrodeNow(Sess)[0] is False
    for Key in Spec["After"] + (("balance_best",) if Name == "balance" or Missed else ()):
        Sess.Data["answers"].pop(Key, None)
    Sess.Save()
    AskOpen(Sess, Op, Spec["After"])
    if Missed:
        Op.Say("  G3's limit is missed: " + ElectrodeNow(Sess)[1])
        AskOpen(Sess, Op, ("balance_best",))
    Meta["answers"] = {Key: Sess.Answer(Key) for Key in Spec["Ask"] + Spec["After"]}
    if Name in ("balance", "mark"):
        Meta["answers"]["balance_best"] = Sess.Answer("balance_best")
    WriteMeta(Folder, Meta)
    Op.Say("Saved in %s" % Folder)
    return Folder


def WriteMeta(Folder, Meta):
    Temp = Folder / "series.tmp"
    Temp.write_text(json.dumps(Meta, indent=1), encoding="utf-8")
    os.replace(Temp, Folder / "series.json")


def FindSide(Sess, Op, Rows):
    """Step 2: the lines move toward the laser's side when the sample goes up."""
    Before, After = [[Row for Row in Rows if Row["place"] == Place] for Place in ("1", "2")]
    if {Row["line_count"] for Row in Rows} != {"1"}:
        raise GaugeError("The card must show exactly one line in every frame. Use a matte white card, and darken the room.")
    Shift = np.median([Number(R["top_row"]) for R in After]) - np.median([Number(R["top_row"]) for R in Before])
    if abs(Shift) < SideMinPx:
        raise GaugeError("The line moved by %.1f px only. Raise the stage by about %.1f mm (%.0f px) and run 'side' again."
                         % (Shift, SweepMm, 2e3 * SweepMm * math.sin(Calc.Rad(IDes)) / UmPerPx))
    Sess.Data["setup"]["top"] = "low" if Shift < 0 else "high"
    Sess.Data["side"] = Now()
    Sess.Save()
    Op.Say("  The line moved by %+.1f px, so the laser's side is at the %s rows. The top line is the one nearer to it."
           % (Shift, Sess.Data["setup"]["top"]))


def SetMark(Sess, Op, Rows):
    Good = [Row for Row in Rows if Usable(Row)]
    if len(Good) < 0.5 * len(Rows):
        raise GaugeError("No mark set: only %d of %d frames show two good lines." % (len(Good), len(Rows)))
    Sess.Data["mark"] = {"top_row": float(np.median([Number(R["top_row"]) for R in Good])),
                         "fwhm_px": float(np.median([Number(R["fwhm_px"]) for R in Good])), "set": Now()}
    Sess.Save()
    Op.Say("  Mark set: top line on row %.1f, line width %.2f px."
           % (Sess.Data["mark"]["top_row"], Sess.Data["mark"]["fwhm_px"]))


def Refit(Sess, Folder, Use=False):
    """Fit the saved frames of one series again and compare with frames.csv. Returns (frames, frames
    whose numbers differ). Plain: with the setup of that series, into refit.csv. With Use: with the
    session's present top side, roi and line ratio, and the result replaces frames.csv; the first
    one stays as frames_live.csv."""
    Meta, Rows, New = ReadMeta(Folder), ReadRows(Folder / "frames.csv"), []
    if Use:
        Meta["setup"].update({Key: Sess.Data["setup"][Key] for Key in ("top", "roi")})
        Meta["ratio"] = ExpectedRatio(Sess, Meta["series"])
        Meta["nominal_um"] = Nominal(Sess, Meta["sample"])
        Meta["um_per_s_px"], Meta["route"] = Factor(Sess, Meta["sample"], Calibration(Sess))
        if Meta["mark"] and Sess.Data["mark"] and Meta["mark"]["set"] == Sess.Data["mark"]["set"]:
            Meta["mark"] = Sess.Data["mark"]        # the same mark, fitted again; a series on another one keeps its own
    for Row in Rows:
        Fit = FitFrame(LoadPng(Folder / Row["file"]), Meta["want_cols"], Meta["setup"]["top"], Meta["setup"]["roi"])
        Fit = Judge(Fit, Meta["um_per_s_px"], Meta["nominal_um"], Meta["ratio"])
        New.append(dict(Row, **{Key: Cell(Fit[Key]) for Key in FitKeys}))
    with open(Folder / "refit.csv", "w", newline="", encoding="utf-8") as Handle:
        Out = csv.writer(Handle)
        Out.writerow(Columns)
        Out.writerows([Row[Key] for Key in Columns] for Row in New)
    if Use:
        if not (Folder / "frames_live.csv").exists():
            os.replace(Folder / "frames.csv", Folder / "frames_live.csv")
        os.replace(Folder / "refit.csv", Folder / "frames.csv")
        Meta["refitted"] = Now()
        WriteMeta(Folder, Meta)
        if Meta["series"] == "mark" and Sess.Data["mark"] and Sess.Latest("mark")[0]["started"] == Meta["started"]:
            Set = Sess.Data["mark"]["set"]
            SetMark(Sess, Quiet(), New)
            Sess.Data["mark"]["set"] = Set
            Sess.Save()
    return len(Rows), sum(A != B for A, B in zip(Rows, New))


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
        self.Px = np.array([Number(Row["s_px"]) if Usable(Row) else NaN for Row in self.Rows])
        if Cal["Speckled"] and Series[Name]["Sample"] in OverElectrode:
            self.Px = Straight(self.Px, Cal.get("K", UmPerPx))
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


def PlaceLine(Meta, Mine):
    """One line on one place's frames."""
    if Meta["series"] == "side":
        return "place %2d: %s line(s) found, row %.1f" % (int(Mine[0]["place"]), "/".join(sorted({Row["line_count"] for Row in Mine})),
                                                          np.median([Number(Row["top_row"]) for Row in Mine]))
    S = np.array([Number(Row["s_px"]) for Row in Mine])
    Some = S[np.isfinite(S)]
    Text = "place %2d: %d of %d frames ok" % (int(Mine[0]["place"]), sum(map(IsOk, Mine)), len(Mine))
    if len(Some):
        Text += ", S %.3f px" % Some.mean() + (" (std %.3f)" % Some.std(ddof=1) if len(Some) > 1 else "")
        Text += ", D %.2f um" % (Some.mean() * Meta["um_per_s_px"])
        Text += ", peaks %.0f and %.0f %% of full scale" % tuple(
            100.0 * np.nanmedian([Number(Row[Key]) for Row in Mine]) / FullScale for Key in ("top_peak", "electrode_peak"))
    Bad = sorted({Row["reason"] for Row in Mine if Row["reason"]})
    return Text + ("; norange: " + ", ".join(Bad) if Bad else "")


def SeriesReport(Meta, Rows):
    """The lines printed after a series, below the ones of its places."""
    if Meta["series"] in ("side", "align"):
        return []
    Lines = ["D by %s." % Meta["route"]]
    if Meta["series"] == "linearity":
        Lines.append("Linearity %s: %s" % Linearity(Meta, Rows))
    if Meta["series"].startswith("focus"):
        Lines.append("Stage by the lines' shift: %s mm from the first height." % ", ".join(
            "%+.3f" % Lift for Lift in FocusSpots(Meta, Rows)[1].mean(axis=1)))
    Extra = [Row["other_lines_px"].split()[0] for Row in Rows if Row["other_lines_px"]]
    if Meta["series"] == "s4":
        Near = np.nanmean([Number(Row["s_px"]) for Row in Rows])
        Far = [float(X) for X in Extra]
        Lines.append("Third line at %.2f px, %.2f times the second's distance (2 expected for equal layers)."
                     % (np.mean(Far), np.mean(Far) / Near) if Far else "No third line found.")
    elif Extra and Meta["sample"] not in ("S3", "N1"):
        Lines.append("WARNING: %d of %d frames show more than two lines (one at %s px). Look for a stray reflection."
                     % (len(Extra), len(Rows), Extra[0]))
    return Lines


def Linearity(Meta, Rows):
    """Doc step 3: the brighter line's peak over the exposure time stays within 5 % of its mean."""
    Rates = []
    for Place, Ms in enumerate(Meta["exposures_ms"], 1):
        Mine = [Row for Row in Rows if int(Row["place"]) == Place]
        if any(map(IsCut, Mine)):
            return "FAIL", "saturated at %.3g ms; use shorter exposures or less laser power" % Ms
        Peaks = [max(Number(Row["top_peak"]), Number(Row["electrode_peak"])) for Row in Mine if Usable(Row)]
        if len(Peaks) < 0.5 * len(Mine):
            return "FAIL", "no two good lines at %.3g ms" % Ms
        Rates.append(float(np.median(Peaks)) / Ms)
    Off = max(abs(R / np.mean(Rates) - 1.0) for R in Rates)
    return ("PASS" if Off <= LinearLimit else "FAIL"), ("peak per ms %s; largest deviation %.1f %% (limit %.0f %%)" % (
        ", ".join("%.4g" % R for R in Rates), 100.0 * Off, 100.0 * LinearLimit))


def Electrode(Meta, Rows):
    """G3 on S2's balance or mark frames: (True, False, or None if saturation hides it, the numbers).
    Only a pair of lines inside the window counts: another bright line is not the electrode's."""
    Ms, Half = Number(Rows[0]["exposure_ms"]), 0.5 * len(Rows)
    TopCut, AnyCut = [sum(IsCut(Row, Key) for Row in Rows) > Half for Key in ("cols_top_saturated", "cols_saturated")]
    if AnyCut:
        return None, "the %s line is SATURATED at %.3g ms, so turn the laser down and run balance again" % (
            "top" if TopCut else "electrode", Ms)
    Part = float(np.median([Number(Row["electrode_peak"]) if IsOk(Row) else 0.0 for Row in Rows])) / FullScale
    Text = "electrode line at %.0f %% of full scale (limit %.0f) at %.3g ms (limit %.0f), nothing saturated" % (
        100 * Part, 100 * Limits["G3Part"], Ms, Limits["G3Ms"])
    if sum(map(IsOk, Rows)) < Half:
        Text = "no electrode line one layer down (%s)" % next(Row["reason"] for Row in Rows if not IsOk(Row))
    return Part >= Limits["G3Part"] and Ms <= Limits["G3Ms"], Text


def ElectrodeNow(Sess):
    """G3 as (met or None, numbers, the run's meta). It is judged on the height mark's run, taken after
    the focus was set, if that is newer than the balance: the light is the same, but a line out of
    focus is dimmer. If the mark needed a shorter exposure, the balance decides, and a miss there is
    no miss yet, because the light can be set better."""
    Balance, Mark = Sess.Latest("balance"), Sess.Latest("mark")
    if not (Mark and Mark[0]["started"] > Balance[0]["started"]):
        return Electrode(*Balance) + (Balance[0],)
    if min(Number(Row["exposure_ms"]) for Row in Mark[1]) > 0.99 * Number(Balance[1][0]["exposure_ms"]):
        return Electrode(*Mark) + (Mark[0],)
    Good, Text = Electrode(*Balance)
    return Good or None, Text + "; in focus the lines saturate there" + (
        "" if Good else ", so turn the laser down and run balance again"), Balance[0]


def FocusSpots(Meta, Rows):
    """A focus sweep as arrays of [height, spot]: (heights asked in mm, measured lift of each spot from
    its first height in mm, S in px). The same spots are read at every height."""
    Asked = list(dict.fromkeys(Row["lift_mm"] for Row in Rows))
    Row0, Lifts, S = None, [], []
    for Lift in Asked:
        Mine = [Row for Row in Rows if Row["lift_mm"] == Lift]
        Spots = [[Row for Row in Mine if Row["place"] == Place] for Place in dict.fromkeys(Row["place"] for Row in Mine)]
        Tops = [[float(np.median([Number(Row[Key]) for Row in Spot])) for Key in ("top_row", "slope_deg")] for Spot in Spots]
        Row0 = Row0 or [Top[0] for Top in Tops]
        Lifts.append([1e-3 * LiftUm(Meta["setup"], Top[0], First, Top[1]) for Top, First in zip(Tops, Row0)])
        S.append(PlaceMeans(Mine))
    return np.array([float(Lift) for Lift in Asked]), np.array(Lifts), np.array(S)


def AlignLeft(Sess):
    """How far S2's electrode line may still be from the lens axis and from the focus, mm: what the
    alignment ended on and what speckle hides from it. Without a finished alignment, the budget's values."""
    Run = Sess.Latest("align")
    if not Current(Sess, "align") or not Run[0]["align"]["ok"]:
        return AxisTolMm, P["FocusErrMm"]
    Got = Run[0]["align"]
    # The height sweep reads S once at each end: that is how well it knows the focus. It nulls the place
    # the electrode line seems to come from, which lies nearer than the film's surface
    FocusMm = 1e-6 * LensUm * SpeckleUm * math.sqrt(2.0) / (2 * AlignMm) / (2.0 * math.sin(Calc.Rad(IDes)))
    return math.hypot(Got["center_mm"], Got["axis_err_mm"]), math.hypot(
        Got["focus_mm"] - 1e-3 * Calc.Nearer(IDes, P["NFilm"]) * P["DNominal"], FocusMm)


def SlabIndex(Sess, Cal):
    """(n, its 1 sigma) of slab N1 from the glass scale K (doc section 9 (a)); None if not there.
    The uncertainty holds the slab's thickness, the glass scale, the spots' scatter and, for a speckled
    electrode line, what its correction leaves."""
    N1, Err = Sess.Micrometer("n1"), Sess.MicrometerErr("n1")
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
    Left = 0.0
    if Cal["Speckled"]:
        # What the correction leaves: the electrode's lobe, the lens axis, and the focus, which counts
        # because N1's electrode line lies far off the axis when S2's is on it
        AxisMm, FocusMm = AlignLeft(Sess)
        Part = 1.0 - Calc.Spacing(P["DNominal"], IDes, N) / Calc.Spacing(N1, IDes, N)
        Left = math.hypot(math.hypot(P["LobeRad"], 1e3 * AxisMm / LensUm) * Calc.Nearer(IDes, N) / Calc.Gain(IDes, N),
                          1e3 * FocusMm * Part / LensUm)
    Rel = math.sqrt((Err / N1) ** 2 + Cal["KRel"] ** 2 + Cal["SlabRel"] ** 2 + Left ** 2)
    return N, N * math.cos(Calc.InnerAngle(IDes, N)) ** 2 * Rel


def Verdict(Good):
    return "PASS" if Good else "FAIL"


def SlabSlope(Sess, Cal):
    """What S of a speckled N1 does per mm of height on a good gauge, um: its electrode line is far from
    the lens axis and deep, so it moves although the axis and the focus are right for S2."""
    if not Cal["Speckled"]:
        return 0.0
    D, I = Sess.Micrometer("n1") or P["SlabUm"], Calc.Rad(IDes)

    def Seen(LiftUp):
        return Calc.SpeckleSpacing(D, IDes, P["NFilm"], LensUm, -Calc.Spacing(P["DNominal"], IDes, P["NFilm"])
                                   - 2.0 * math.sin(I) * LiftUp, LiftUp * math.cos(2 * I) / math.cos(I))

    return (Seen(1e3 * SweepMm) - Seen(-1e3 * SweepMm)) / (2 * SweepMm)


def Focus(Sess, Cal):
    """G9: (verdict, numbers). For each spot, S against the measured lift is a straight line over the
    three heights. The mean slope of the spots times the budget's height error is the judged change; on
    N1 the slope that a good gauge has there is taken off first."""
    Good, Moved, Text = True, True, []
    for Name in ("focus-s2", "focus-n1"):
        Asked, Lifts, S = FocusSpots(*Sess.Latest(Name))
        S, Lift = S * Cal.get("K", UmPerPx), Lifts.mean(axis=1)
        if not np.max(np.abs(Lift - Asked)) <= SweepTolMm:
            Moved = False
            Text.append("%s: the stage moved %+.2f and %+.2f mm, not +-%.1f" % (Name, Lift[1], Lift[2], SweepMm))
            continue
        if not np.isfinite(S).all():
            Good = False
            Text.append(Name + ": a spot gave no two good lines")
            continue
        Slope = float(np.mean([np.polyfit(Lifts[:, K], S[:, K], 1)[0] for K in range(S.shape[1])]))
        Known, Limit = SlabSlope(Sess, Cal) if Name == "focus-n1" else 0.0, Limits["G9Um"]
        Change = abs(Slope - Known) * HeightErrMm
        Good = Good and Change <= Limit
        Line = "%s: S changes by %+.1f um per mm of height%s, %.2f um for %.2f mm (limit %.2f); at the sweep's ends %+.2f and %+.2f um" % (
            Name, Slope, " (%+.1f calculated, taken off)" % Known if Known else "", Change, HeightErrMm, Limit, (S[1] - S[0]).mean(), (S[2] - S[0]).mean())
        if S.shape[1] > 1:
            # What is left after each spot's own thickness and each height's mean are taken out
            Left = S - S.mean(axis=0) - S.mean(axis=1)[:, None] + S.mean()
            Scatter = math.sqrt(float(np.sum(Left ** 2)) / ((S.shape[0] - 1) * (S.shape[1] - 1)))
            Line += "; the spots scatter by %.2f um (%.2f expected)" % (Scatter, SpeckleUm)
            if Scatter > 2.0 * SpeckleUm:
                Line += ": UNEVEN FILM OR SPECKLE, not focus alone"
        Text.append(Line)
    return "FAIL" if not Good else "PASS" if Moved else "NOT RUN", "; ".join(Text)


def LostFrames(Sess, Part=0.0, Samples=MustRead):
    """A line for each series on these samples that lost more than this part of its frames. The
    alignment judges itself."""
    Out = []
    for Name in Series:
        Run = Sess.Latest(Name)
        if Run and Name != "align" and Run[0]["sample"] in Samples:
            Lost = sum(not Usable(Row) for Row in Run[1])
            if Lost > Part * len(Run[1]):
                Out.append("%s: %d of %d frames gave no two good lines" % (StepOf(Name), Lost, len(Run[1])))
    return Out


def Doubts(Sess):
    """What stands against a GO although the criteria pass, each with the step that clears it."""
    Out, Setup, Mark, Last = LostFrames(Sess, LostPart, GoSamples), Sess.Data["setup"], Sess.Data["mark"], LastSetup(Sess)
    Run = Sess.Latest("linearity")
    if not Run or Linearity(*Run)[0] != "PASS":
        Out.append("%s has not %s" % (StepOf("linearity"), "passed" if Run else "run"))
    if Last and not Current(Sess, "balance"):
        Out.append(StepOf("balance") + " was begun again and not finished")
    if Sess.Answer("s2_line") != "sharp":
        if not Touched(Sess, "align"):
            Out.append(StepOf("align") + " has not run")
        elif not Current(Sess, "align") or not Sess.Latest("align")[0]["align"]["ok"]:
            Out.append(StepOf("align") + " was left unfinished, or is older than the last balance")
    for Name in Series:
        Run = Sess.Latest(Name)
        if not Run:
            continue
        Meta, Rows = Run
        Out += ["%s: %s" % (StepOf(Name), Line) for Line in Meta["not_taken"]]
        if any(Row["height_ok"] == "0" for Row in Rows):
            Out.append(StepOf(Name) + " was taken off its height")
        if Series[Name]["Mark"] and Meta["started"] < Last:
            Out.append(StepOf(Name) + " is older than the last balance or align step")
        elif Series[Name]["Mark"] and abs(Meta["mark"]["top_row"] - Mark["top_row"]) > MarkPx:
            Out.append(StepOf(Name) + " was taken on another height mark")
        Out += ["%s was taken with %s %s, now %s" % (StepOf(Name), Key, Meta["setup"][Key], Setup[Key])
                for Key in ("gain", "gamma", "sharpness") if Meta["setup"][Key] != Setup[Key]]
        if Name not in ("side", "linearity"):
            Out += ["%s was fitted with %s %s, now %s: use 'refit --use'" % (StepOf(Name), Key, Meta["setup"][Key], Setup[Key])
                    for Key in ("top", "roi") if Meta["setup"][Key] != Setup[Key]]
    return Out


def BalanceTries(Sess):
    """One line for every finished balance run, so that repeated tries stay visible."""
    Out = []
    for Folder in sorted(Sess.Folder.glob("balance_[0-9]*")):
        Meta = ReadMeta(Folder)
        if Meta and Meta["complete"]:
            Rows, Said = ReadRows(Folder / "frames.csv"), Meta["answers"].get
            Good, Text = Electrode(Meta, Rows)
            Ratios = [Number(Row["ratio"]) for Row in Rows if Usable(Row)]
            Out.append("balance try %d: %s; %s; ratio %s; tilt %s, polarizer %s, laser %s deg%s" % (
                len(Out) + 1, {True: "met", False: "missed", None: "open"}[Good], Text, "%.2f" % np.median(Ratios) if Ratios else "none",
                *["not said" if Said(Key) is None else Said(Key) for Key in ("tilt_deg", "polarizer_deg", "laser_deg")],
                "" if Good is not False else "; best reachable: %s" % {True: "yes", False: "no", None: "not said"}[Said("balance_best")]))
    return Out


def Criteria(Sess):
    """G1 to G9 of the doc as {name: (PASS, FAIL or NOT RUN, why)}, and the calibration. While nobody
    has said whether the electrode lines are sharp or speckled, both are judged, and a result that
    depends on it is NOT RUN."""
    Kinds = {"sharp": (False,), "speckled": (True,)}.get(Sess.Answer("s2_line"), (True, False))
    Out, Cal = CriteriaFor(Sess, Kinds[0])
    for Name, (State, Text) in (CriteriaFor(Sess, Kinds[1])[0] if len(Kinds) > 1 else {}).items():
        if State != Out[Name][0]:
            Out[Name] = ("NOT RUN", "depends on S2's electrode line (answer s2_line, step 5). Speckled: %s, %s. Sharp: %s, %s"
                         % (Out[Name] + (State, Text)))
    return Out, Cal


def CriteriaFor(Sess, Speckled):
    """Criteria for one kind of electrode line."""
    Cal, Out = Calibration(Sess, Speckled), {}
    Has = {Name: Sess.Latest(Name) is not None for Name in Series}

    def Need(Name, *Pairs):
        """NOT RUN with everything that is missing, or None."""
        Missing = [Text for Here, Text in Pairs if not Here]
        if Missing:
            Out[Name] = ("NOT RUN", "needs " + ", ".join(Missing))
        return bool(Missing)

    def Ran(Name):
        return Has[Name], StepOf(Name)

    def Said(Key):
        Step = next(Spec["Step"] for Spec in Series.values() if Key in Spec["Ask"] + Spec["After"])
        return Sess.Answer(Key) is not None, "answer %s (step %d)" % (Key, Step)

    def Known(Which):
        """K or K1, with what it still needs."""
        return Which in Cal, Cal["Why"].get(Which, "")

    if not Need("G1", Known("K"), Ran("check"), Said("c2_um")):
        R = Readings(Sess, "check", Cal)
        if R.Lost:
            Out["G1"] = ("FAIL", R.LostText())
        else:
            Off = R.Mean() - Sess.Micrometer("c2")
            Out["G1"] = (Verdict(abs(Off) <= Limits["G1Um"]), "C2 reads %.2f um, %+.2f um from its micrometer value "
                         "(limit %.1f)" % (R.Mean(), Off, Limits["G1Um"]))

    Scaled = ("K1" in Cal or "K" in Cal, "a calibration: %s, or %s" % (Cal["Why"].get("K1"), Cal["Why"].get("K")))
    if not Need("G2", Scaled, Ran("placements"), Ran("static")):
        A, B = Readings(Sess, "placements", Cal), Readings(Sess, "static", Cal)
        if A.Lost or B.Lost:
            Out["G2"] = ("FAIL", (A if A.Lost else B).LostText())
        else:
            Out["G2"] = (Verdict(A.Std() <= Limits["G2PlacementUm"] and B.Std() <= Limits["G2StaticUm"]),
                         "std of one frame over placements %.2f um (limit %.1f), static %.2f um (limit %.1f)"
                         % (A.Std(), Limits["G2PlacementUm"], B.Std(), Limits["G2StaticUm"]))

    if not Need("G3", Ran("balance")):
        Good, Text, Meta = ElectrodeNow(Sess)
        Open = [Line for Line in Meta["not_taken"] if "EXPOSURE" in Line or "NOT CHECKED" in Line]
        if Open:
            Out["G3"] = ("NOT RUN", "%s; but %s" % (Text, Open[0]))
        elif Good is None:
            Out["G3"] = ("NOT RUN", Text)
        elif Good or Sess.Answer("balance_best"):
            Out["G3"] = (Verdict(Good), Text)
        else:
            Out["G3"] = ("NOT RUN", Text + "; not the best light, balance and focus yet, so run balance or align again")

    if not Need("G4", Known("K1"), Ran("placements"), Said("s2_ref_um"),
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
            Found = R.D[np.isfinite(R.D)]
            TrueUm, Err = Sess.Answer(Name + "_true_um"), Sess.Answer(Name + "_true_err_um")
            Seen = sum(int(Row["line_count"]) > 0 and not IsCut(Row, "cols_top_saturated") for Row in R.Rows)
            Text.append("%s: %d of %d frames read a layer" % (Name.upper(), len(Found), len(R.D))
                        + (" (%.1f um)" % Found.mean() if len(Found) else ""))
            if Seen < 0.5 * len(R.Rows):
                Unknown.append("a clear top line on %s (%d of %d frames)" % (Name.upper(), Seen, len(R.Rows)))
            elif len(Found) and (TrueUm is None or Err is None):
                Unknown.append("answers %s_true_um and %s_true_err_um" % (Name, Name))
            elif len(Found):
                Wrong += int(np.sum(np.abs(Found - TrueUm) > Limits["G4Um"] + Err))
        if Wrong:
            Out["G6"] = ("FAIL", "; ".join(Text) + "; %d wrong by more than %.0f um and the reference's uncertainty"
                         % (Wrong, Limits["G4Um"]))
        elif Unknown:
            Out["G6"] = ("NOT RUN", "; ".join(Text) + "; needs " + ", ".join(Unknown))
        else:
            Out["G6"] = ("PASS", "; ".join(Text) + "; none of them wrong")

    if not Need("G7", Said("cure_low_wet"), Said("cure_full_wet")):
        Low, Full = Sess.Answer("cure_low_wet"), Sess.Answer("cure_full_wet")
        Out["G7"] = (Verdict(Low and Full), "W1 after 10 minutes: %s at the step 5 power, %s at full power (operator)"
                     % tuple("still wet" if Wet else "NOT as wet" for Wet in (Low, Full)))

    if not Need("G8", Known("K"), Known("K1"), *[
            Pair for Which in ("c1", "n1") for Pair in (
                (len(Sess.Answer(Which + "_um") or ()) != 1, "a second micrometer reading in %s_um (step %d)" % (Which, 7 if Which == "c1" else 9)),
                Said(Which + "_own_err_um"))]):
        Index = SlabIndex(Sess, Cal)
        if Index is None or Index[0] != Index[0]:
            Out["G8"] = ("FAIL", "no index between 1.2 and 2.0 fits N1's spacing")
        else:
            Out["G8"] = (Verdict(Index[1] <= Limits["G8Index"]), "N1 gives n = %.4f +- %.4f (limit %.3f)"
                         % (Index[0], Index[1], Limits["G8Index"]))
            if Speckled:
                Out["G8"] = (Out["G8"][0], Out["G8"][1] + "; %.4f without the correction for a speckled electrode"
                             % SlabIndex(Sess, Calibration(Sess, False))[0])

    if not Need("G9", Ran("focus-s2"), Ran("focus-n1")):
        Out["G9"] = Focus(Sess, Cal)
    return Out, Cal


def Summary(Sess):
    """The lines of the summary."""
    Gs, Cal = Criteria(Sess)
    Lines = ["Thickness gauge desk test, session %s" % Sess.Folder.name]
    ScatterUm = Cal["KStd"] / Cal["K"] * Sess.Micrometer("c1") if "K" in Cal else NaN
    if "K" in Cal:
        Lines.append("Glass scale K = %.4f um per px; C1's placements scatter by %.2f um" % (Cal["K"], ScatterUm))
    if "K1" in Cal:
        Lines.append("Route 1: K1 = %.4f um of layer per px" % Cal["K1"])
    if Sess.Latest("placements"):
        for Route in (1, 2):
            if (Route == 1 and "K1" not in Cal) or (Route == 2 and not Sess.Answer("film_index")):
                continue
            R = Readings(Sess, "placements", Cal, Route)
            if np.isfinite(R.D).any():
                Lines.append("S2 placements: %.2f um by %s" % (R.Mean(), R.Route))
                if Cal["Speckled"]:
                    Raw = Readings(Sess, "placements", Calibration(Sess, False), Route)
                    Lines[-1] += "; %.2f um without the correction for a speckled electrode" % Raw.Mean()
        if not Sess.Answer("film_index"):
            Lines.append("Route 2 needs film_index from a refractometer. With N1's index it only repeats route 1's number.")
    Run = Sess.Latest("linearity")
    Lines.append("Linearity (step 3): %s" % ("%s, %s" % Linearity(*Run) if Run else "NOT RUN"))
    Lines += ["WARNING: " + Line for Line in Cal["Warn"]]
    for Name in Series:
        Run = Sess.Latest(Name)
        Lines += ["Taken again, series %s: %s" % (Name, Line) for Line in (Run[0]["retakes"] if Run else ())]
    Lines += LostFrames(Sess)
    Tries = BalanceTries(Sess)
    Lines += ["Tries of step 5: %d" % len(Tries)] + ["  " + Line for Line in Tries]
    if Sess.Answer("s2_line") not in ("sharp", "speckled"):
        Lines.append("WARNING: it is not known whether S2's electrode line is sharp or speckled (set s2_line=...). Both are judged.")
    Open = Doubts(Sess)
    Lines += ["", *["%s  %-7s  %s" % (Name, Gs[Name][0], Gs[Name][1]) for Name in sorted(Gs)], ""]
    State = {Name: Pair[0] for Name, Pair in Gs.items()}
    Placement = Readings(Sess, "placements", Cal).Std() if State["G2"] == "FAIL" else 0.0
    if State["G3"] == "FAIL":
        Lines.append("NO-GO: G3 fails, so the electrode gives no usable line.")
    elif State["G7"] == "FAIL":
        Lines.append("NO-GO: G7 fails. Change to a longer wavelength before anything else.")
    elif all(State[Name] == "PASS" for Name in GoNeeds) and not Open:
        Lines.append("GO: G1, G2, G3, G6, G7 and G9 pass.")
    elif Placement > Limits["G2PlacementUm"] and Sess.Answer("s2_line") == "speckled" and ScatterUm <= Limits["G2PlacementUm"]:
        Lines.append("FALLBACK: S2's placements scatter, C1's do not, and the electrode line is speckled. That is "
                     "speckle: try the LED and slit before deciding.")
    else:
        Lines.append("NO DECISION YET. A go needs G1, G2, G3, G6, G7 and G9 to pass and nothing in doubt.")
        Lines += ["  %s: %s, %s" % (Name, *Gs[Name]) for Name in GoNeeds if State[Name] != "PASS"]
    if Open:
        Lines += ["In doubt, to be cleared before a go:"] + ["  " + Line for Line in Open]
    return Lines


def Live(Sess, Op, Cam, Exposure, Show):
    """Numbers for steps 2, 5 and 6 until Ctrl+C. Nothing is saved."""
    Setup, Mark = Sess.Data["setup"], Sess.Data["mark"]
    UmPerSPx, Route = Factor(Sess, "S2", Calibration(Sess))
    Op.Say("Ctrl+C stops. D by %s." % Route)
    if not Sess.Data["side"]:
        Op.Say("The laser's side is not known yet (run 'side'), so the two peaks may be swapped.")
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
            Text += "  %s" % (Fit["reason"] or "ok") + ("  SATURATED" if IsCut(Fit) else "")
            if Fit["fwhm_px"] > WideFwhm:
                Text += "  WIDE: over twice the sharp line. If focus does not cure it, move the laser's waist with the lens shims"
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


def Scene(Lines, Turn=0.0, MidRow=380.0, MidCol=640.0, Peak=0.7, Phase=None, Grain=None):
    """The electrons a whole camera picture collects, with the calculator's line model: Gaussian
    lines of its waist and the beam's Gaussian along them. Returns the first row and the rows that
    have light. Lines is a list of (distance from the first line in um, relative power, and the radius
    in um of the lens blur if there is one). Grain, a random generator, gives the blurred lines speckle:
    its grain is under a pixel, so a pixel holds the mean of about four. Phase adds the first two lines as fields with that phase between them (specular electrode); None adds
    powers (no interference)."""
    W0 = P["LineFwhm"] / math.sqrt(2.0 * math.log(2.0))
    Along = 0.5 * P["BeamDiaMm"] * 1000.0
    T, Sub = math.radians(Turn), 6
    Lines = [tuple(Line) + (0.0,) * (3 - len(Line)) for Line in Lines]
    Far = [(X + Side * R) / UmPerPx for X, _, R in Lines for Side in (-1, 1)]
    Tilt = abs(math.tan(T)) * max(MidCol, Width - MidCol)
    R0 = max(0, int(MidRow + min(Far) - Tilt - 12))
    R1 = min(Height, int(MidRow + max(Far) + Tilt + 13))
    Rows = (np.arange((R1 - R0) * Sub) + 0.5) / Sub - 0.5 + R0 - MidRow
    Cols = np.arange(Width) - MidCol
    Across = (Rows[:, None] * math.cos(T) - Cols[None, :] * math.sin(T)) * UmPerPx
    Env = np.exp(-((Rows[:, None] * math.sin(T) + Cols[None, :] * math.cos(T)) * UmPerPx / Along) ** 2)
    Fields = [math.sqrt(Power) * np.exp(-((Across - X) / W0) ** 2) * Env for X, Power, R in Lines if not R]
    Light = sum(F ** 2 for F in Fields)
    for X, Power, R in Lines:
        if R:
            Grid = np.linspace(-R - 4 * W0, R + 4 * W0, 2001)
            Blur = np.interp(Across - X, Grid, BlurredLine(Grid, Power, 0.0, R, 0.0, W0))
            Blur = (Blur * Env ** 2).reshape(R1 - R0, Sub, Width).mean(axis=1)
            if Grain is not None:
                Blur = Blur * Grain.exponential(1.0, Blur.shape + (4,)).mean(axis=2)
            Light = Light + np.repeat(Blur, Sub, axis=0)
    if Phase is not None:
        Light = Light + 2.0 * math.cos(Phase) * Fields[0] * Fields[1]
    Light = Light.reshape(R1 - R0, Sub, Width).mean(axis=1)
    return R0, Light / Light.max() * Peak * P["FullWellE"]


def Expose(Rng, R0, Electrons, Black=0.0, Noise=0.0):
    """One 8-bit frame of a Scene, with shot noise and read noise as in the calculator. With Noise,
    Black and Noise add a black level and more noise, both in counts, over the whole picture."""
    Electrons = np.minimum(Rng.poisson(Electrons), P["FullWellE"]) + Rng.normal(0, P["ReadNoiseE"], Electrons.shape)
    Electrons = Electrons / P["FullWellE"] * FullScale
    if Noise:
        Full = Rng.normal(Black, Noise, (Height, Width))
        Full[R0:R0 + len(Electrons)] += Electrons
        return np.clip(np.round(Full), 0, FullScale).astype(np.uint8)
    Img = np.zeros((Height, Width), np.uint8)
    Img[R0:R0 + len(Electrons)] = np.clip(np.round(Electrons), 0, FullScale)
    return Img


def Picture(Rng, Lines, Black=0.0, Noise=0.0, **Where):
    return Expose(Rng, *Scene(Lines, **Where), Black, Noise)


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
        self.Mode, self.Streaming, self.Blind = "yuy2", None, 0
        self.Px = 6.2               # the true um per px, which the script has to find out
        self.Lines, self.Diffuse, self.Lift, self.Power, self.Drift = [(50.0, 1.0)], False, 0.0, 1.0, 0.0
        self.Upside, self.Clip = False, FullScale
        self.Base, self.Focus, self.AxisRow = 0.0, 0.12, 460.0     # stage zero and focus error in mm, the lens axis
        self.Seen, self.Light = None, None

    def Render(self):
        """Rows as the calculator's SpeckleSpacing() has them: the top line and a specular second line
        are beams parallel to the lens axis; a speckled electrode line is seen scaled about the axis."""
        Rise = self.Base + self.Lift
        Top = (380.0 - self.AxisRow) * self.Px - 2000.0 * math.sin(Calc.Rad(IDes)) * Rise          # from the axis, um
        Focus = 1000.0 * (self.Focus + Rise * math.cos(Calc.Rad(2 * IDes)) / math.cos(Calc.Rad(IDes)))
        Lines = [(0.0, 1.0)]
        for S, Power in self.Lines:
            S, Blur = S + self.Drift, 0.0
            if self.Diffuse:
                D = S / Calc.Gain(IDes, 1.476)
                S = Calc.SpeckleSpacing(D, IDes, 1.476, LensUm, Top, Focus)
                Blur = LensNa * abs(Focus + Calc.Nearer(IDes, 1.476) * D)
            Lines.append((S * UmPerPx / self.Px, Power, Blur * UmPerPx / self.Px))
        Row = self.AxisRow + Top / self.Px
        Peak = self.Power * 1000.0 * 2.0 ** self.Now["EXPOSURE"] / 7.8125 * 0.8
        if self.Seen != (Lines, Row, Peak):
            self.Seen, self.Light = (Lines, Row, Peak), Scene(Lines, 1.5, Row, 610.0, Peak)
        Img = np.minimum(Expose(self.Rng, *self.Light), self.Clip).astype(np.uint8)
        return Img[::-1].copy() if self.Upside else Img


class FakeCap:
    """cv2.VideoCapture as OpenCV 5.0.0 behaves on Windows (see Backends)."""

    def __init__(self, Device, Api, Params):
        self.Device, self.Api, self.Params, self.Img = Device, Api, dict(zip(Params[::2], Params[1::2])), None
        self.Blind = False
        if Api == cv2.CAP_DSHOW and Device.Blind:
            Device.Blind -= 1
            self.Blind = Device.Blind == 0
        assert Device.Streaming is None, "two streams at once"
        Device.Streaming = self

    def isOpened(self):
        return not self.Blind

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

    def grab(self):
        return True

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
        self.Tilt, self.Laser, self.Wander, self.Stuck, self.Hide = 0.0, 0.2, 0.0, False, []
        self.Sharp, self.Glare, self.Film, self.Abort, self.Smear = False, None, 0.0, None, 0
        self.Way = 1.0                  # -1 for an operator who has the focus screw's direction wrong
        G, F = Calc.Gain(IDes, P["NGlass"]), Calc.Gain(IDes, 1.476)
        self.Samples = {"C1": [(171.3 * G, 0.9)], "C2": [(101.2 * G, 0.9)], "N1": [(1003.0 * F, 0.8)], "card": [],
                        "S2": [(69.0 * F, 0.8)], "S4": [(70.5 * F, 0.8), (141.0 * F, 0.3)], "S1": [(71.0 * F, 0.1)],
                        "S3": [(280.0 * F, 0.1)], "W1": [(80.0 * F, 0.8)], "thin": [(56.0 * F, 0.8)]}
        self.Bright = {"N1": 1.6}       # the slab's lines are too bright for S2's exposure

    def Say(self, Text=""):
        self.Said.append(Text)

    def Ask(self, Text, Key=None):
        self.Asked.append((Key, Text))
        D = self.Device
        if not isinstance(Key, tuple):
            if self.Abort == Key:
                raise KeyboardInterrupt
            return self.Answers.get(Key, "")
        Name, Place = Key
        if Name in ("focus", "spot"):                   # either way the lines sit on another piece of speckle
            if Name == "focus":
                D.Focus += Place * FocusTurnMm * self.Way
            else:
                self.Film = 0.4 * Place                 # the film is not the same at the three spots
            D.Drift = self.Film + D.Rng.normal(0.0, SpeckleUm)
            if self.Abort == Name:
                raise KeyboardInterrupt
            if Name == "spot" and self.Smear:
                self.Smear, D.Lines = self.Smear - 1, []
            return ""
        if Name == "retry":
            D.Lines = self.Samples["S2"]
            return ""
        if Name == "row":
            Row = Height - 1 - Place if D.Upside else Place
            D.Base, D.Lift = (380.0 - Row) * D.Px / (2000.0 * math.sin(Calc.Rad(IDes))), 0.0
            D.Drift = self.Film + D.Rng.normal(0.0, SpeckleUm)
            return ""
        if Name == "height":
            Dark = D.Power < 0.01
            D.Lift = 0.0 if self.Stuck else Place
            return "skip" if self.Stuck or Dark else ""
        if Place == "retake":
            Dirty, D.Lines = not D.Lines, self.Samples[Series[Name]["Sample"]]
            return "r" if Dirty else ""         # cleaned; a second try would not help anything else
        Sample, Lift = Series[Name]["Sample"], Series[Name]["Places"][Place][2]
        D.Lines, D.Diffuse = self.Samples[Sample], Sample in OverElectrode and not self.Sharp
        if (Name, Place) in self.Hide:                  # dirt: one line only, until it is taken again
            D.Lines = []
        D.Drift = 0.0 if Name in ("static", "balance", "mark", "side") else D.Rng.normal(0.0, self.Jitter)
        D.Drift += self.Wander * Lift
        D.Power = self.Laser if Name == "linearity" else self.Bright.get(Sample, 1.0)
        if self.Glare == Place and Name == "placements":
            D.Power = 3.0
        if Name == "side":
            D.Lift = SweepMm * Place
        elif Name.startswith("focus"):
            D.Lift = D.Lift if Place and Lift == Series[Name]["Places"][Place - 1][2] else 0.8 * Lift
        else:
            D.Lift = 0.05 if Place == 0 and Series[Name]["Mark"] else 0.0
        return ""


def SelfTest(Speckle=SpeckleFrames):
    """Runs its independent parts at the same time, prints them in order, and returns the exit code."""
    Start, Failed = time.time(), []
    print("Selftest, no camera. S true %.3f px at D %.0f um, limit %.2f px per frame. About a minute."
          % (Calc.Spacing(P["DNominal"], IDes, P["NFilm"]) / UmPerPx, P["DNominal"], TestLimitPx), flush=True)
    with ProcessPoolExecutor(4) as Pool:
        Day = Pool.submit(Collect, DeskDay)             # the longest one first
        Noise = [Pool.submit(SpeckleJob, 5570 + K, Speckle // 3, 5.0) for K in range(3)]
        Parts = [("Fit and refusals", Pool.submit(Collect, FitTests)), ("The whole desk test on a fake camera and a "
                 "scripted operator", Day), ("The same with the camera turned over", Pool.submit(Collect, TurnedOver)),
                 ("Step 6 from other starts", Pool.submit(Collect, AlignTests))]
        Pairs = np.array([Pair for Job in Noise for Pair in Job.result()])
        for Title, Lines in [(Title, Job.result()) for Title, Job in Parts] + [
                ("Speckle, diffuse electrode, %d frames of 2 mm at 5:1" % Speckle, Collect(SpeckleTests, Pairs))]:
            print(Title)
            for Name, Good, Text in Lines:
                print("  %-4s %s%s" % ("ok" if Good else "FAIL", Name, ": " + Text if Text else ""), flush=True)
                if not Good:
                    Failed.append(Name.strip())
    print("%s after %.0f s." % ("PASS" if not Failed else "FAIL (%d): %s" % (len(Failed), "; ".join(Failed)),
                                time.time() - Start))
    return 1 if Failed else 0


def Collect(Part, *Args):
    """Run one part of the selftest; returns its checks as (name, good, text)."""
    Lines = []

    def Check(Name, Good, Text=""):
        Lines.append((Name, bool(Good), Text))

    Part(Check, *Args)
    return Lines


def BlurTests(Check, Rng):
    """Speckled electrode lines with the lens blur they get at a focus error F: slab N1 and S2. The last
    F is the worst case of the focus sweep: 0.20 mm left by step 6 and 0.134 mm from the stage."""
    Count = 8
    for D, Name, Fs, Limit in ((1000.0, "N1", (-200.0, 0.0, 200.0, 334.0), 0.03), (70.0, "S2", (-200.0, 0.0, 200.0), 0.05)):
        for F in Fs:
            STrue, R = Calc.SpeckleSpacing(D, IDes, P["NFilm"], LensUm, 0.0, F), LensNa * abs(F + Calc.Nearer(IDes, P["NFilm"]) * D)
            Got = np.array([[FitFrame(Picture(Rng, [(0, 1), (STrue, 1.0 / Ratio, R)], Peak=Peak, Grain=Rng, MidRow=300.3,
                                              Turn=Rng.uniform(-2, 2)), WantCols)["s_px"] - STrue / UmPerPx
                             for _ in range(Count)] for Ratio, Peak in ((1.2, 0.9), (3.0, 0.7))])
            One, Mean = float(np.std(Got, ddof=1)), float(np.mean(Got))
            Check("%s speckled, %+.2f mm out of focus" % (Name, 1e-3 * F), np.isfinite(Got).all() and One < 0.10
                  and abs(Mean) < Limit + 3.0 * One / math.sqrt(Got.size), "%d of %d frames read, lens blur %.0f px; one frame "
                  "scatters by %.3f px, mean error %+.3f px" % (np.isfinite(Got).sum(), Got.size, 2.0 * R / UmPerPx, One, Mean))


def FitTests(Check):
    Rng = np.random.default_rng(557)
    STrue = Calc.Spacing(P["DNominal"], IDes, P["NFilm"])
    SPx = STrue / UmPerPx

    def Errors(Name, Cases):
        """Each case: (true S in px, FitFrame result). All must be ok and inside the limit."""
        Off = np.array([Fit["s_px"] - Right if Fit["state"] == "ok" else 9.0 for Right, Fit in Cases])
        Check(Name, np.max(np.abs(Off)) <= TestLimitPx,
              "worst %.4f px over %d frames" % (np.max(np.abs(Off)), len(Off)))

    # Formulas and statistics
    Off = max(abs(Calc.TraceSpacing(D, IDes, N) / Calc.Spacing(D, IDes, N) - 1.0)
              for D in (50.0, 70.0, 170.0, 1000.0) for N in (1.47, P["NGlass"]))
    Check("the spacing formula agrees with the calculator's ray trace", Off < 1e-9, "largest difference %.1e" % Off)
    Few = Readings.__new__(Readings)
    Draw = np.random.default_rng(1)
    Few.Groups = [Draw.normal(Draw.normal(0.0, 0.8), 0.6, 5) for _ in range(4000)]
    Check("std of one frame: 0.8 between places and 0.6 inside give 1.0", abs(Few.Std() - 1.0) < 0.03, "%.3f" % Few.Std())

    U = LensUm
    Seen = [Calc.SpeckleSpacing(D, IDes, P["NFilm"], U) / UmPerPx for D in (70.0, 1000.0)]
    Fixed = [float(Straight(X, UmPerPx)) for X in Seen]
    Raw, Right = 1000.0 * Seen[0] / Seen[1], 1000.0 * Fixed[0] / Fixed[1]
    Check("route 1 with a speckled electrode needs the correction", abs(Raw - 69.34) < 0.01 and abs(Right - 70.0) < 0.02,
          "70 um reads %.2f without it, %.2f with it" % (Raw, Right))

    # Without speckle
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

    # Whole pictures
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
    Errors("black level 16, 2 counts of noise, 3:1", [(SPx, FitFrame(Picture(
        Rng, [(0, 1), (STrue, 1 / 3)], Black=16.0, Noise=2.0, Phase=K * math.pi / 2), WantCols)) for K in range(4)])
    Img = Picture(Rng, [(0, 1), (STrue, 0.5)])
    Img[380, 640] = FullScale
    Fit = FitFrame(Img, WantCols)
    Check("a stuck pixel is not a saturated line", Fit["state"] == "ok" and Fit["cols_saturated"] == 1 and not IsCut(Fit))
    Wide = []
    for K in range(6):
        One, Two = [FitFrame(Picture(Rng, Lines, Turn=0.3 * K, MidRow=380.0 + K / 6), WantCols)["fwhm_px"]
                    for Lines in ([(0, 1)], [(0, 1), (STrue, 0.8)])]
        Wide.append(One / Two - 1.0)
    Check("one line alone gives the same width as in a pair", max(map(abs, Wide)) < 0.03, "within %.1f %%" % (100 * max(map(abs, Wide))))
    Fit = FitFrame(Picture(Rng, [(0, 1), (STrue, 0.05)], Peak=0.25, Black=5.0, Noise=2.0), WantCols)
    Check("a top line beside a hopeless second one still has a height and a width", Fit["state"] == "norange" and
          abs(Fit["top_row"] - 380.0) < 0.1 and abs(Fit["fwhm_px"] / 2.82 - 1.0) < 0.05,
          "row %.2f, width %.2f px (%s)" % (Fit["top_row"], Fit["fwhm_px"], Fit["reason"]))
    BlurTests(Check, Rng)
    for Um, Index, Text in ((170.0, P["NGlass"], "C1, 170 um of glass"), (1000.0, P["NFilm"], "N1, 1000 um")):
        S = Calc.Spacing(Um, IDes, Index)
        Errors(Text, [(S / UmPerPx, FitFrame(Picture(Rng, [(0, 1), (S, 0.6)], Turn=2.0), WantCols))])
    Fit = FitFrame(Picture(Rng, [(0, 1), (STrue, 0.8), (2 * STrue, 0.5)]), WantCols)
    Check("a second electrode at 2 S does not disturb the first", Fit["state"] == "ok"
          and abs(Fit["s_px"] - SPx) < TestLimitPx and abs(float(Fit["other_lines_px"]) - 2 * SPx) < 0.6,
          "S %.3f, third line at %s px" % (Fit["s_px"], Fit["other_lines_px"]))

    # Pictures that must not give a reading
    F = 1.0 / Calc.Gain(IDes, P["NFilm"]) * UmPerPx

    def Refused(Name, Img, Reason):
        Fit = Judge(FitFrame(Img, WantCols), F, P["DNominal"])
        Check(Name, Fit["state"] == "norange" and Fit["reason"].startswith(Reason), Fit["reason"])

    Refused("one line", Picture(Rng, [(0, 1)]), "one line")
    Refused("laser off", np.clip(np.round(Rng.normal(0, 0.6, (Height, Width))), 0, 255).astype(np.uint8), "no line")
    Refused("electrode one layer down (2 S)", Picture(Rng, [(0, 1), (2 * STrue, 0.5)]), "outside")
    Refused("saturated", Picture(Rng, [(0, 1), (STrue, 0.5)], Peak=3.0), "saturated")
    Img = np.minimum(Picture(Rng, [(0, 1), (STrue, 0.5)], Peak=1.2), 235).astype(np.uint8)
    Refused("cut off at 235 counts", Img, "saturated")
    Fit = FitFrame(Img, WantCols)
    Check("  only the top line is", IsCut(Fit, "cols_top_saturated") and Fit["clip_count"] == 235)
    Fit = FitFrame(Picture(Rng, [(0, 0.4), (STrue, 1)], Peak=1.5), WantCols)
    Check("  and here only the electrode line", IsCut(Fit) and not IsCut(Fit, "cols_top_saturated"))
    Fit = FitFrame(Picture(Rng, [(0, 1)], Peak=1.5), WantCols)
    Check("  one line alone is seen as saturated too", IsCut(Fit, "cols_top_saturated"))
    Fit = Judge(FitFrame(Picture(Rng, [(0, 1), (STrue, 0.05)]), WantCols), F, P["DNominal"], 1.5)
    Check("a line ratio far from the expected one", Fit["state"] == "norange" and "stray" in Fit["reason"], Fit["reason"])
    Img = Picture(Rng, [(0, 1), (STrue, 0.5)])
    Hidden = Img.copy()
    Hidden[:, 640 - 100:640 + 101] = 0
    Refused("60 % of the columns dark", Hidden, "too few")
    Hidden = Img.copy()
    Hidden[:, 640 - 40:640 + 41] = 0
    Fit = FitFrame(Hidden, WantCols)
    Check("24 % of the columns dark still reads", Fit["state"] == "ok" and abs(Fit["s_px"] - SPx) < TestLimitPx,
          "%d of %d columns good" % (Fit["cols_good"], Fit["cols"]))


def SpeckleTests(Check, Off):
    """Off: errors in px of the calculator's fit and of FitFrame, one row per frame."""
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
    Check("one frame, 1 sigma", True, "S %.3f um, D %.3f um; %d of %d frames are off by more than %.2f px"
          % (Ours * UmPerPx, Ours * UmPerPx / Calc.Gain(IDes, P["NFilm"]),
             int(np.sum(np.abs(Off[:, 1]) > TestLimitPx)), Count, TestLimitPx))


def DeskDay(Check):
    with tempfile.TemporaryDirectory(prefix="rmr_gauge_") as Temp:
        DryRun(Path(Temp), Check)


def AlignTests(Check):
    """The alignment from other starts (lens axis row, focus error in mm, screw direction)."""
    for Nr, (AxisRow, Focus, Way) in enumerate(((305.0, -0.08, 1.0), (465.0, 0.12, 1.0), (349.0, 0.15, -1.0))):
        Device = FakeDevice(np.random.default_rng(560 + Nr))
        Device.AxisRow, Device.Focus = AxisRow, Focus
        Op = FakeOperator(Device, FakeAnswers)
        Op.Way = Way
        with tempfile.TemporaryDirectory(prefix="rmr_gauge_") as Temp:
            Sess = Session.Create(Path(Temp) / "align", dict(DefaultSetup("msmf"), camera=1, readback_camera=1))
            try:
                for Name in ("side", "balance", "align"):
                    RunSeries(Sess, Name, Op, Camera(Sess.Data["setup"], lambda _, Api, Params: FakeCap(Device, Api, Params)),
                              None, None, 2)
                Said, Got = "", Sess.Latest("align")[0]["align"]["ok"]
            except GaugeError as Problem:
                Said, Got = str(Problem), False
        Row = 380.0 - 2000.0 * math.sin(Calc.Rad(IDes)) * Device.Base / Device.Px
        Axis = 1e-3 * ((Row - AxisRow) * Device.Px + 69.0 * Calc.Gain(IDes, 1.476))
        Off = Device.Focus + Device.Base * math.cos(Calc.Rad(2 * IDes)) / math.cos(Calc.Rad(IDes))
        Right = abs(Axis) < 0.15 and abs(Off) < 0.2
        Check("alignment from row %.0f, focus %+.2f mm%s" % (AxisRow, Focus, "" if Way > 0 else ", screw turned the wrong way"),
              Got and Right if Way > 0 else Right if Got else "two lines are lost" in Said,
              Said or "%.2f mm off the axis, %+.2f mm out of focus" % (Axis, Off))


def TurnedOver(Check):
    """The camera mounted so that the laser's side is at the high rows."""
    Device = FakeDevice(np.random.default_rng(559))
    Device.Upside = True
    Op = FakeOperator(Device, FakeAnswers)
    Setup = dict(DefaultSetup("msmf"), camera=1, readback_camera=1)
    with tempfile.TemporaryDirectory(prefix="rmr_gauge_") as Temp:
        Sess = Session.Create(Path(Temp) / "over", Setup)
        for Name in ("side", "balance", "align", "mark", "glass", "focus-s2", "focus-n1"):
            RunSeries(Sess, Name, Op, Camera(Sess.Data["setup"], lambda _, Api, Params: FakeCap(Device, Api, Params)), None, None, 2)
        Lifts = list(FocusSpots(*Sess.Latest("focus-s2"))[1].mean(axis=1))
        Ratio = ExpectedRatio(Sess, "static")
        G9 = Criteria(Sess)[0]["G9"]
        Check("side, balance and focus sweep", Sess.Data["setup"]["top"] == "high" and 1.2 < Ratio < 1.6
              and Lifts[1] > 0.19 and G9[0] == "PASS",
              "top %s, ratio %.2f, stage %+.3f mm, %s" % (Sess.Data["setup"]["top"], Ratio, Lifts[1], G9[1]))
        Before = Sess.Data["mark"]["top_row"]
        Sess.Data["setup"]["top"] = "low"
        Check("a changed side is in doubt until 'refit --use'", any("refit --use" in Line for Line in Doubts(Sess)))
        for Name in ("balance", "mark"):
            Refit(Sess, next(Sess.Folder.glob(Name + "_*")), True)
        Check("  which swaps the lines and moves the mark", abs(ExpectedRatio(Sess, "static") * Ratio - 1.0) < 0.06
              and abs(Before - Sess.Data["mark"]["top_row"]) > 5.0
              and not any("series mark (step 6) was fitted" in Line for Line in Doubts(Sess)))


FakeAnswers = {
    "c1_um": "171.2,171.5,171.3,171.1,171.4", "c1_own_err_um": "0.4", "c2_um": "101.0, 101.0",
    "n1_um": "1003,1004,1002", "n1_own_err_um": "1.5", "s2_ref_um": "69.5", "s2_ref_err_um": "1",
    "s1_true_um": "71", "s1_true_err_um": "1", "tilt_deg": "0.3", "polarizer_deg": "1.5", "laser_deg": "40",
    "s2_line": "speckled", "cure_low_wet": "y", "cure_full_wet": "y", "thin_clean": "y"}


def DryRun(Temp, Check):
    Device = FakeDevice(np.random.default_rng(558))
    Answers = dict(FakeAnswers)
    Op = FakeOperator(Device, Answers)
    Setup = dict(DefaultSetup("msmf"), camera=1, readback_camera=1)
    Sess = Session.Create(Temp / "good", dict(Setup))

    def Opener(Index, Api, Params):
        return FakeCap(Device, Api, Params)

    def Run(Name, Frames=2, Which=None):
        Which = Which or Sess
        return RunSeries(Which, Name, Op, Camera(Which.Data["setup"], Opener), LinearDefault("msmf"), None, Frames)

    def Raises(Name, Text, Job):
        try:
            Job()
        except GaugeError as Problem:
            Check(Name, Text in str(Problem), str(Problem)[:70])
        else:
            Check(Name, False, "nothing was refused")

    def Decision():
        return next(Line for Line in Summary(Sess) if Line.startswith(("GO", "NO", "FALL")))

    Check("an empty session is NOT RUN on G1 to G9", {V[0] for V in Criteria(Sess)[0].values()} == {"NOT RUN"}
          and len(Criteria(Sess)[0]) == 9 and Decision().startswith("NO DECISION"))
    Raises("a series before the mark", "no height mark", lambda: Run("glass"))
    Raises("the balance before the laser's side is known", "'side'", lambda: Run("balance"))
    Raises("a session inside the repo", "inside a git repo", lambda: Session.Create(Path(__file__).parent / "x", Setup))
    for Mode, Text in (("color", "raw"), ("mjpeg", "raw"), ("frozen", "same picture")):
        Device.Mode = Mode
        Raises("a camera that sends %s frames" % Mode, Text, lambda: Run("linearity"))
    Device.Mode = "yuy2"
    Check("the camera is released after an error", Device.Streaming is None)
    Op.Hide = [("check", 2)]
    for Name in Series:
        Run(Name)
    Op.Hide = []
    Gs, Cal = Criteria(Sess)
    for Name in sorted(Gs):
        Check("%s passes on a good gauge" % Name, Gs[Name][0] == "PASS", Gs[Name][1])
    Check("the scale is found", abs(Cal["K"] / Device.Px - 1.0) < 0.005, "K %.4f, true %.4f" % (Cal["K"], Device.Px))
    Check("the summary says GO", Decision().startswith("GO"), "; ".join(Doubts(Sess)))
    Check("G3's question is not asked when it passes", all(Key != "balance_best" for Key, _ in Op.Asked))
    Text = Linearity(*Sess.Latest("linearity"))
    Check("linearity passes", Text[0] == "PASS", Text[1])
    Meta, Rows = Sess.Latest("static")
    Check("every control is saved", set(ControlNames) <= set(Meta["controls_before"]) and set(ControlNames) <= set(Meta["controls_after"])
          and Meta["not_taken"] == [])
    Check("the height is set by the lines before a series", sum(Key == ("height", 0.0) for Key, _ in Op.Asked) >= 10
          and all(Row["height_ok"] == "1" for Row in Rows))
    Got = Sess.Latest("align")[0]["align"]
    Check("the alignment finds the lens axis and the focus", Got["ok"] and abs(Got["axis_row"] + 69.0 * Calc.Gain(IDes, 1.476) / Device.Px
          - Device.AxisRow) * Device.Px < 100.0 and abs(Device.Focus + Device.Base * math.cos(Calc.Rad(2 * IDes)) / math.cos(Calc.Rad(IDes))) < 0.25,
          "electrode line %.2f +- %.3f mm off the axis, S %+.1f um per mm of height" % (
              Got["center_mm"], Got["axis_err_mm"], Got["um_per_mm"]))
    Lifts = list(FocusSpots(*Sess.Latest("focus-s2"))[1].mean(axis=1))
    Check("the focus sweep's heights are set by the lines", abs(Lifts[1] - SweepMm) < 0.01 and abs(Lifts[2] + SweepMm) < 0.01,
          "%+.3f and %+.3f mm" % tuple(Lifts[1:]))
    Meta, Rows = Sess.Latest("slab")
    Check("a saturated sample shortens the exposure", {Row["exposure_ms"] for Row in Rows} == {"3.906250"} and not any(map(IsCut, Rows)))
    Meta, Rows = Sess.Latest("check")
    Check("a lost place is taken again and reported", len(Meta["retakes"]) == 1 and all(map(IsOk, Rows))
          and any("Taken again, series check" in Line for Line in Summary(Sess)), Meta["retakes"][0])
    Check("N1 gives the film's index only with the correction", abs(SlabIndex(Sess, Cal)[0] - 1.476) < 0.004 and
          SlabIndex(Sess, Calibration(Sess, False))[0] < 1.470, Gs["G8"][1])
    One, Raw = Readings(Sess, "placements", Cal, 1), Readings(Sess, "placements", Calibration(Sess, False), 1)
    Check("route 1 gives S2's thickness, and less without the correction", abs(One.Mean() - 69.0) < 0.4 and
          0.5 < One.Mean() - Raw.Mean() < 0.8, "%.2f and %.2f um, true 69.00" % (One.Mean(), Raw.Mean()))
    Sess.Data["answers"]["film_index"] = 1.476
    Two = Readings(Sess, "placements", Cal, 2)
    Check("route 2 with the right index gives S2's thickness", abs(Two.Mean() - 69.0) < 0.6, "%.2f um, true 69.00" % Two.Mean())
    del Sess.Data["answers"]["film_index"]
    Check("route 2 without a refractometer is not printed", not any("um by route 2" in Line for Line in Summary(Sess)))
    Totals = [Refit(Sess, Folder.parent) for Folder in sorted((Temp / "good").glob("*/series.json"))]
    Check("a refit from the saved frames gives the same numbers", sum(T[1] for T in Totals) == 0,
          "%d series, %d frames, %d differ" % (len(Totals), sum(T[0] for T in Totals), sum(T[1] for T in Totals)))

    def Verdicts(Name, Want, Text, Change):
        Saved = json.dumps(Sess.Data)
        Change()
        Got = Criteria(Sess)[0][Name]
        Check("%s is %s: %s" % (Name, Want, Text), Got[0] == Want, Got[1])
        Sess.Data = json.loads(Saved)

    def Set(**Values):
        return lambda: Sess.Data["answers"].update(Values)

    Verdicts("G1", "FAIL", "C2 is 4 um thinner", Set(c2_um=[97.0]))
    Verdicts("G4", "FAIL", "the reference is 5 um off", Set(s2_ref_um=74.5))
    Edge = 0.5 * (One.Mean() + Raw.Mean()) + 3.0       # passes with the correction and fails without it
    Verdicts("G4", "NOT RUN", "the kind of electrode line decides, and it is unclear", Set(s2_ref_um=Edge, s2_line="unclear"))
    Verdicts("G1", "FAIL", "a mistyped C1 value (too large by 15 %)", Set(c1_um=[197.0]))
    Saved = json.dumps(Sess.Data)
    Sess.Data["mark"]["top_row"] += 20.0
    Check("a mark that moved between the series stops the GO", Decision().startswith("NO DECISION") and
          any("another height mark" in Line for Line in Doubts(Sess)))
    Sess.Data = json.loads(Saved)
    Verdicts("G5", "FAIL", "not a clean reading", Set(thin_clean=False))
    Verdicts("G6", "FAIL", "S1 reads a wrong layer", Set(s1_true_um=90.0))
    Verdicts("G6", "NOT RUN", "S1's reference has no uncertainty", Set(s1_true_err_um=None))
    Verdicts("G7", "FAIL", "a cured spot", Set(cure_full_wet=False))
    Verdicts("G8", "FAIL", "a coarse micrometer", Set(n1_own_err_um=8.0))
    Verdicts("G8", "NOT RUN", "one reading of N1 only", Set(n1_um=[1003.0]))
    Verdicts("G8", "NOT RUN", "the micrometer's own error is not known", Set(c1_own_err_um=None))

    Device.Stuck, Device.Now["GAMMA"] = {"GAMMA"}, 220.0
    Run("static")
    Check("a setting that did not take is reported once", Sess.Latest("static")[0]["not_taken"] ==
          ["GAMMA did not take: asked 100, camera reports 220"])
    Check("  and there is no GO with it", Decision().startswith("NO DECISION"))
    Device.Stuck = set()
    Device.Blind = 2                                # the second read-back of the series finds no camera
    Run("static")
    Text = Sess.Latest("static")[0]["not_taken"]
    Check("a failed read-back after a series is named", len(Text) == 1 and
          Text[0].startswith("after the series: settings NOT CHECKED"), "; ".join(Text))
    Run("static")
    Check("GO again after a clean run", Decision().startswith("GO"), "; ".join(Doubts(Sess)))
    Saved, Op.Abort = json.dumps(Sess.Data), "focus"
    try:
        Run("align")
    except KeyboardInterrupt:
        pass
    Op.Abort = None
    Check("an alignment begun again and broken off stops the GO", Decision().startswith("NO DECISION")
          and any("left unfinished" in Line for Line in Doubts(Sess)))
    Raises("  and every later series", "older than the last side, balance", lambda: Run("static"))
    Sess.Data = json.loads(Saved)
    Sess.Data["touched"]["balance"] = Now()
    Check("an alignment from before the last balance stops the GO", Decision().startswith("NO DECISION"))
    Sess.Data = json.loads(Saved)
    Sess.Data["mark"].update(top_row=Sess.Data["mark"]["top_row"] + 20.0, set=Now())
    Refit(Sess, sorted(Sess.Folder.glob("placements_*"))[-1], True)
    Check("a refit does not move a series to a new mark", any(
        "placements (step 10) was taken on another height mark" in Line for Line in Doubts(Sess)))
    Sess.Data = json.loads(Saved)
    Sess.Save()
    Op.Jitter = 3.0
    Run("placements")
    Check("G2 is FAIL: placements scatter", Criteria(Sess)[0]["G2"][0] == "FAIL", Criteria(Sess)[0]["G2"][1])
    Check("  and the summary names the fallback", Decision().startswith("FALLBACK"))
    Op.Jitter = 0.15
    Run("placements")
    Op.Wander = 25.0
    Run("focus-s2", 1)
    Check("G9 is FAIL: S moves in the focus sweep", Criteria(Sess)[0]["G9"][0] == "FAIL", Criteria(Sess)[0]["G9"][1])
    Op.Wander, Op.Jitter = 0.0, 1.0
    Run("focus-s2", 1)
    Check("spots that scatter are named in G9", "UNEVEN" in Criteria(Sess)[0]["G9"][1])
    Op.Jitter, Op.Stuck = 0.15, True
    Run("focus-s2", 1)
    Check("G9 is NOT RUN: the stage did not move", Criteria(Sess)[0]["G9"][0] == "NOT RUN", Criteria(Sess)[0]["G9"][1])
    Op.Stuck = False
    Run("focus-s2", 1)
    Dark = Op.Samples["S1"]
    Op.Samples["S1"], Op.Bright["S1"] = [], 1e-4
    Run("s1")
    Check("G6 is NOT RUN: S1 stayed dark", Criteria(Sess)[0]["G6"][0] == "NOT RUN", Criteria(Sess)[0]["G6"][1])
    Op.Samples["S1"], Op.Bright["S1"] = Dark, 1.0
    Run("s1")
    Op.Glare = 1
    Run("placements")
    Rows = Sess.Latest("placements")[1]
    Check("glare at one place does not dim the later ones", [float(Row["exposure_ms"]) < 7.0 for Row in Rows[::2]] ==
          [False, True] + 8 * [False])
    Good = Op.Samples["S2"]
    Op.Samples["S2"] = [(Good[0][0], 0.3)]
    Run("balance")
    Check("G3 is NOT RUN: dim electrode line, better light possible", Criteria(Sess)[0]["G3"][0] == "NOT RUN",
          Criteria(Sess)[0]["G3"][1])
    Raises("a mark from before the last balance", "older than the last side, balance", lambda: Run("static"))
    Raises("a new mark before a new alignment", "Run 'align'", lambda: Run("mark"))
    Check("series from before the last balance are in doubt", "series glass (step 7) is older than the last balance or align step" in Doubts(Sess))
    Answers["balance_best"] = "y"
    Run("balance")
    Check("G3 is FAIL: dim electrode line at the best light", Criteria(Sess)[0]["G3"][0] == "FAIL" and Decision().startswith("NO-GO"))
    Op.Samples["S2"] = [(2.0 * Good[0][0], 0.9)]
    Run("balance")
    Check("  also when the only bright second line is another layer's", Criteria(Sess)[0]["G3"][0] == "FAIL", Criteria(Sess)[0]["G3"][1])
    Op.Samples["S2"], Op.Bright["S2"] = [(Good[0][0], 3.0)], 1.8
    Run("balance")
    Check("G3 is NOT RUN: the electrode line is saturated", Criteria(Sess)[0]["G3"][0] == "NOT RUN" and
          Sess.Answer("balance_best") is None, Criteria(Sess)[0]["G3"][1])
    Op.Samples["S2"], Op.Bright["S2"] = Good, 1.0
    Run("balance")
    Check("every try of the balance is listed", len(BalanceTries(Sess)) == 6 and "Tries of step 5: 6" in Summary(Sess),
          BalanceTries(Sess)[1])
    Check("a new balance forgets that answer", Sess.Answer("balance_best") is None and Criteria(Sess)[0]["G3"][0] == "PASS")
    Op.Smear = 1
    Run("align")
    Op.Bright["S2"] = 1.3
    Run("mark")
    Op.Bright["S2"] = 1.0
    State = Criteria(Sess)[0]["G3"]
    Check("lines that saturate once in focus are no G3 miss", State[0] == "PASS" and "in focus" in State[1], State[1])
    Check("a blurred spot does not count against the alignment", Sess.Latest("align")[0]["align"]["ok"] and any(
        not Usable(Row) for Row in Sess.Latest("align")[1]) and not any(Line.startswith("series align") for Line in Doubts(Sess)))
    Op.Abort = "tilt_deg"
    try:
        Run("balance")
    except KeyboardInterrupt:
        pass
    Op.Abort = None
    Check("a balance broken off at its questions is still listed", "tilt not said" in BalanceTries(Sess)[-1]
          and bool(Summary(Sess)))
    Device.Refuse, Device.Now["EXPOSURE"] = {"EXPOSURE"}, -6.0
    Run("balance")
    Check("G3 is NOT RUN: the exposure did not take", Criteria(Sess)[0]["G3"][0] == "NOT RUN", Criteria(Sess)[0]["G3"][1])
    Device.Refuse = set()
    Op.Laser = 1.0
    Run("linearity")
    Text = Linearity(*Sess.Latest("linearity"))
    Check("linearity fails on a saturated exposure", Text[0] == "FAIL" and "saturated" in Text[1], Text[1])
    Op.Laser, Device.Stuck = 0.2, {"EXPOSURE"}
    Run("linearity")
    Text = Linearity(*Sess.Latest("linearity"))
    Check("linearity fails when the exposure does not move", Text[0] == "FAIL" and
          any("EXPOSURE did not take" in Line for Line in Sess.Latest("linearity")[0]["not_taken"]), Text[1])
    Device.Stuck = set()

    File = next(iter(sorted((Temp / "good").glob("static_*/p01_f01.png"))))
    SavePng(File, np.roll(LoadPng(File), 1, axis=0))
    Check("a changed picture shows in the refit", Refit(Sess, File.parent) == (2, 1))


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
    if not math.isfinite(Value):
        raise GaugeError("%s needs a number." % Key)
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
    RefitArgs.add_argument("--use", action="store_true", help="fit with the session's present top and roi, and let the "
                           "summary use the result (after 'set top=high' or 'set roi=...')")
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
                     nominal_um=A.nominal,
                     readback_camera=A.camera if A.readback_camera is None else A.readback_camera)
        if A.exposure is not None:
            Setup["exposure"] = A.exposure
        Sess = Session.Create(A.session, Setup)
        Op.Say("Session %s. Class 3R laser: beam below eye level, black stage. Laser OFF before the hood, an end "
               "gate or the camera cap comes off, so at every change of a sample." % Sess.Folder)
        Op.Say("The script never switches the laser. Exposure %.3g ms." % ExposureMs(A.backend, Setup["exposure"]))
        return 0
    Sess = Session(A.session)
    Setup = Sess.Data["setup"]
    if A.Command == "live":
        Live(Sess, Op, Camera(Setup), Setup["exposure"] if A.exposure is None else A.exposure, A.show)
    elif A.Command == "run":
        Exposures = A.exposures or LinearDefault(Setup["backend"])
        Times = A.times_ms or [ExposureMs(Setup["backend"], E) for E in Exposures]
        if not (len(Exposures) == len(Times) == len(set(Exposures)) == 4 and all(0.0 < Ms < 1e4 for Ms in Times)
                and max(Times) >= 4.0 * min(Times)):
            raise GaugeError("The linearity series takes four different exposures (and their times) that span at least "
                             "a factor of 4. Equal ones would show nothing.")
        RunSeries(Sess, A.series, Op, Camera(Setup), Exposures, A.times_ms)
    elif A.Command == "set":
        New = []
        for Pair in A.pairs:                # all are read before one is stored
            Key, Equal, Text = Pair.partition("=")
            if not Equal:
                raise GaugeError("Write NAME=VALUE, for example c1_um=170.8,171.0")
            Here = Key in Setup and Key != "backend"
            New.append((Setup if Here else Sess.Data["answers"], Key, ParseSetup(Key, Text) if Here else ParseAnswer(Key, Text)))
        for Where, Key, Value in New:
            Where[Key] = Value
            if Key == "top":
                Sess.Data["side"] = Now()
            Op.Say("%s = %s" % (Key, Value))
        Sess.Save()
    elif A.Command == "refit":
        Folders = [F.parent for F in sorted(Sess.Folder.glob((A.series or "*") + "_[0-9]*/series.json"))]
        Folders = [Folder for Folder in Folders if ReadMeta(Folder)["complete"]]
        if not Folders:
            raise GaugeError("No finished series.")
        # Balance first (the other S2 series are checked against its line ratio), then the mark
        for Folder in sorted(Folders, key=lambda Folder: (not Folder.name.startswith("balance"), not Folder.name.startswith("mark"))):
            Op.Say("%s: %d frames, %d differ from %s" % ((Folder.name,) + Refit(Sess, Folder, A.use) + (
                "before; frames.csv is replaced, frames_live.csv keeps the first fit" if A.use else "frames.csv (see refit.csv)",)))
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
