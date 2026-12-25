"""Numbers for the double-reflection thickness gauge (issue #551, for #235).

Plain Python. The closed-form sections need only the standard library; the Monte Carlo
section (line-fit precision with speckle and interference) needs numpy and scipy and is
skipped with a note if they are missing.

    python tools/thickness_gauge_calc.py            # everything, about 30 s
    python tools/thickness_gauge_calc.py --quick    # closed-form sections only

docs/sensors/THICKNESS_GAUGE.md quotes this script's output. Every input is in the
Inputs block below with its source or the tag ASSUMED. Change an input there, rerun, and
update the doc from the new output.

Geometry (derived in the doc): light at incidence I on a clear film of thickness D and
index N reflects once off the top surface and once off the index step under the film (the
electrode). Inside the film the ray runs at T, sin(T) = sin(I) / N, and comes back out
2 D tan(T) further along the surface. Both reflected beams leave at angle I, so they are
parallel, and their separation measured square to the beams is
    S = 2 D tan(T) cos(I).
A camera that looks along the reflected beams sees two lines S apart in its object plane.
"""

import math
import sys

# ---------------------------------------------------------------------------
# Inputs. Units: lengths in um unless the name says Mm (mm); angles in degrees.
# ---------------------------------------------------------------------------
Inputs = {
    # Film
    "DNominal": 70.0,       # um, CN9018 7.5 % HDDA preset, 70 +- 10 (CLAUDE.md Run Log preset)
    "DTol": 10.0,           # um, same preset
    "NFilm": 1.47,          # cured film index at the laser wavelength: ASSUMED (issue #551)
    "NRange": (1.45, 1.52), # ASSUMED span for sensitivity tables
    "NGlassD": 1.5231,      # Schott D 263 M, nd (587.6 nm), Schott technical details page
    "NGlassE": 1.5255,      # Schott D 263 M, ne (546.1 nm), same page; NGlass at Lambda by Cauchy fit
    "NGlassErr": 0.0015,    # tolerance Schott gives on ne, used for the glass index at Lambda
    "GlassUm": 170.0,       # um, Thorlabs CG15CH2 #1.5H, 170 +- 5 (measured with the micrometer)
    "MicErrUm": 1.0,        # um, micrometer reading of a glass slip, 1 sigma: ASSUMED
    # Light
    "Lambda": 0.635,        # um, Thorlabs CPS635R (doc parts table)
    "BeamDiaMm": 2.9,       # mm, CPS635R spec sheet: "Beam Dimensions Round, 2.9 mm" (1/e2 ASSUMED)
    "LaserMw": 1.2,         # mW, CPS635R typical (1.0 min, 1.4 max), laser class 3R
    "LineLenMm": 2.0,       # mm of line used for the fit (the collimated beam, uncut in y)
    "CylF": 100.0,          # mm, plano-convex cylindrical lens that focuses the line (doc parts table)
    # Camera: innomaker U20CAM-9281M, OmniVision OV9281
    "PixelUm": 3.0,         # um (innomaker page, OV9281 brief)
    "SensorPx": (1280, 800),
    "FullWellE": 6000.0,    # electrons per pixel: ASSUMED; not published. The OV9281 brief's
                            # 38 dB max S/N implies about 6300 e- if shot-noise limited
    "ReadNoiseE": 5.0,      # electrons rms: ASSUMED
    "QE": 0.25,             # at 635 nm: ASSUMED (not published, see doc)
    "BitDepth": 8,          # UVC YUY2/MJPEG luma (10-bit RAW not assumed available)
    # Lens: M12, about 25 mm focal length, no IR cut (doc parts table)
    "LensF": 25.0,          # mm
    "LensN": 2.4,           # Commonlands CIL251-F2.4-M12ANIR (doc parts table)
    "Mag": 0.5,             # design magnification of the desk build
    # Errors fed into the budget
    "FitFloorPx": 0.03,     # per-line centroid floor from effects not simulated (pixel response
                            # non-uniformity, defocus asymmetry, aberration): ASSUMED
    "AngleErrDeg": 0.5,     # printed fixture angle error before calibration, 1 sigma: ASSUMED
    "ZErrMm": 0.02,         # sample height error against the mark, 1 sigma: ASSUMED, about three
                            # times the +-7 um that the mark holds (doc step 6)
    "AxisErrMm": 0.10,      # electrode line off the lens axis after doc step 6: ASSUMED
    "FocusErrMm": 0.20,     # lit spot off the focus plane after doc step 6: ASSUMED
    "DeepErrRel": 0.10,     # part of the deep electrode correction that may be wrong: ASSUMED
    "LobeRad": 0.00178,     # rad, mean direction of a Lambertian electrode's light inside the lens
                            # aperture, off its axis: NA^2 / 4 x tan(56 deg)
    "NErr": 0.004,          # route 2 only: refractometer index corrected to 635 nm and to the
                            # spun film's cure state, 1 sigma: ASSUMED
    "SlabUm": 1000.0,       # um, reference slab N1 of the same resin (route 1)
    "SlabErrUm": 2.0,       # um, its thickness by the glass-sandwich micrometer, 1 sigma: ASSUMED
    "SlabFilmDn": 0.003,    # index difference slab against spun film (cure, oxygen): ASSUMED
    "FieldScaleRel": 0.001, # scale difference across the slab's lines (distortion): ASSUMED
    "TiltErrDeg": 0.1,      # film tilt, 1 sigma: ASSUMED (the chuck note says about 1e-3 rad)
    "RippleSlopeDeg": 0.1,  # local top-surface slope from spin ripple: ASSUMED
    "DnDt": -1.0e-4,        # per K, typical acrylate thermo-optic coefficient: ASSUMED
    "DeltaTK": 5.0,         # K between calibration and use: ASSUMED
    "Albedo": (0.01, 0.05, 0.2),   # diffuse reflectance of the electrode under the film: ASSUMED
    # Head (sensors-interface notes, head lead 2026-11-28)
    "HeadMinHeightMm": 57.1, # lowest optics at P+28.8 sit >= 57.1 mm above the film
    "HeadMaxR": 87.7,       # mm, sensor zone radius
}


def Rad(Deg):
    return Deg * math.pi / 180.0


def Deg(RadVal):
    return RadVal * 180.0 / math.pi


def InnerAngle(IncDeg, N):
    """Refraction angle T (rad) inside the film for incidence IncDeg."""
    return math.asin(math.sin(Rad(IncDeg)) / N)


def Spacing(D, IncDeg, N):
    """Separation of the two reflected beams, square to the beams (same unit as D)."""
    T = InnerAngle(IncDeg, N)
    return 2.0 * D * math.tan(T) * math.cos(Rad(IncDeg))


def Gain(IncDeg, N):
    """dS/dD: spacing per unit thickness."""
    return Spacing(1.0, IncDeg, N)


def Refract2(Dir, Normal, N1, N2):
    """Vector Snell's law in 2D. Dir is a unit ray, Normal a unit normal facing the ray's origin."""
    Cos1 = -(Dir[0] * Normal[0] + Dir[1] * Normal[1])
    Ratio = N1 / N2
    K = 1.0 - Ratio ** 2 * (1.0 - Cos1 ** 2)
    Cos2 = math.sqrt(K)
    return (Ratio * Dir[0] + (Ratio * Cos1 - Cos2) * Normal[0],
            Ratio * Dir[1] + (Ratio * Cos1 - Cos2) * Normal[1])


def TraceSpacing(D, IncDeg, N, TopSlopeDeg=0.0, BottomSlopeDeg=0.0, Diffuse=False):
    """Spacing seen by a camera fixed on the nominal specular direction (2D ray trace).

    The light comes in at IncDeg from the vertical, travelling +x and down. The top surface
    through the entry point (0, 0) is tilted by TopSlopeDeg, the bottom (electrode) surface
    through (0, -D) by BottomSlopeDeg; both tilts turn the surface normal toward -x. The
    camera looks back along the flat-film reflection, so it sees each line where its light
    leaves the top surface, projected onto its own transverse axis (cos I, -sin I).
    """
    I = Rad(IncDeg)
    Dir = (math.sin(I), -math.cos(I))
    Ta, Tb = Rad(TopSlopeDeg), Rad(BottomSlopeDeg)
    NTop = (-math.sin(Ta), math.cos(Ta))          # upward normal of the top surface
    NBot = (-math.sin(Tb), math.cos(Tb))          # upward normal of the bottom surface
    In = Refract2(Dir, NTop, 1.0, N)
    # Travel to the bottom plane: points P with (P - (0, -D)) . NBot = 0
    Lam = (-D * NBot[1]) / (In[0] * NBot[0] + In[1] * NBot[1])
    Pb = (Lam * In[0], Lam * In[1])
    if Diffuse:
        # A Lambertian electrode sends light every way; the camera keeps the ray that leaves
        # the top surface along the camera axis. Find it by tracing the camera axis backward.
        CamDown = (-math.sin(I), -math.cos(I))
        Back = Refract2(CamDown, NTop, 1.0, N)
        Up = (-Back[0], -Back[1])
    else:
        Dot = In[0] * NBot[0] + In[1] * NBot[1]
        Up = (In[0] - 2.0 * Dot * NBot[0], In[1] - 2.0 * Dot * NBot[1])
    # Travel up to the top plane through (0, 0): P . NTop = 0
    Mu = -(Pb[0] * NTop[0] + Pb[1] * NTop[1]) / (Up[0] * NTop[0] + Up[1] * NTop[1])
    Pe = (Pb[0] + Mu * Up[0], Pb[1] + Mu * Up[1])
    return Pe[0] * math.cos(I) - Pe[1] * math.sin(I)


def BestAngle(N):
    """Incidence where S is largest; there dS/dI = 0, so an angle error is second order."""
    Lo, Hi = 10.0, 80.0
    for _ in range(200):
        A = Lo + (Hi - Lo) / 3.0
        B = Hi - (Hi - Lo) / 3.0
        if Gain(A, N) < Gain(B, N):
            Lo = A
        else:
            Hi = B
    return 0.5 * (Lo + Hi)


def Fresnel(IncDeg, N1, N2):
    """Power reflectances (Rs, Rp) and transmittances (Ts, Tp) from N1 into N2."""
    I = Rad(IncDeg)
    SinT = N1 * math.sin(I) / N2
    if SinT >= 1.0:
        return 1.0, 1.0, 0.0, 0.0
    T = math.asin(SinT)
    CosI, CosT = math.cos(I), math.cos(T)
    Rs = ((N1 * CosI - N2 * CosT) / (N1 * CosI + N2 * CosT)) ** 2
    Rp = ((N2 * CosI - N1 * CosT) / (N2 * CosI + N1 * CosT)) ** 2
    return Rs, Rp, 1.0 - Rs, 1.0 - Rp


def Nearer(IncDeg, N):
    """Where the light of a speckled (diffuse) electrode line under a film seems to come from: this
    many film thicknesses nearer to the lens than the lit spot on the film (tangential image by
    refraction at the top surface)."""
    I, T = Rad(IncDeg), InnerAngle(IncDeg, N)
    return 2.0 * math.tan(T) * math.sin(I) - math.cos(I) ** 2 / (N * math.cos(T) ** 3)


def SpeckleSpacing(D, IncDeg, N, U, Axis=0.0, Focus=0.0):
    """Spacing seen with a speckled electrode line (all lengths in one unit). The top line is a beam
    parallel to the lens axis, so the sensor sees it where it crosses the focus plane. The electrode
    line is a source that fills the lens; Away from the focus plane, it is seen scaled about the lens
    axis. U is the object distance, Axis the top line's distance from the lens axis (positive on the
    electrode line's side), Focus how much nearer to the lens than the focus plane the lit spot is."""
    Away = Focus + Nearer(IncDeg, N) * D
    return (Axis + Spacing(D, IncDeg, N)) * U / (U - Away) - Axis


def HeightSlope(IncDeg, U, Axis, Focus):
    """dS per unit of stage height with a speckled electrode line, both offsets adding (unsigned)."""
    I = Rad(IncDeg)
    return (abs(math.cos(2 * I) / math.cos(I)) * Axis + 2.0 * math.sin(I) * Focus) / U


def ThinLens(F, Mag):
    """Object distance U, image distance V (mm) and extension V - F for magnification Mag."""
    U = F * (1.0 + 1.0 / Mag)
    V = F * (1.0 + Mag)
    return U, V, V - F


def NaObject(Mag, N):
    """Object-side numerical aperture of a lens at F-number N used at magnification Mag."""
    return Mag / (2.0 * N * (1.0 + Mag))


def Header(Text):
    print()
    print("=" * 78)
    print(Text)
    print("=" * 78)


def SectionSpacing(P):
    Header("1. Spacing S = 2 D tan(T) cos(I) for D = %.0f um" % P["DNominal"])
    N = P["NFilm"]
    print("I (deg)   T (deg)   S (um)   dS/dD   (n = %.3f)" % N)
    for IncDeg in range(20, 75, 5):
        T = Deg(InnerAngle(IncDeg, N))
        print("%5.0f     %6.2f    %6.2f   %6.4f" % (IncDeg, T, Spacing(P["DNominal"], IncDeg, N),
                                                   Gain(IncDeg, N)))
    print()
    print("Largest S and Brewster's angle:")
    for NVal in (P["NRange"][0], N, P["NRange"][1], P["NGlass"]):
        IOpt = BestAngle(NVal)
        IB = Deg(math.atan(NVal))
        print("  n = %.3f: I_opt = %.2f deg, S(70 um) = %.2f um; Brewster %.2f deg, S(70 um) = %.2f um"
              % (NVal, IOpt, Spacing(70.0, IOpt, NVal), IB, Spacing(70.0, IB, NVal)))
    IDes = round(Deg(math.atan(N)))
    print("Design angle: %.0f deg, Brewster's angle for n %.2f rounded (section 3 says why)."
          % (IDes, N))
    print("At it S is %.2f %% below the largest S." % (100.0 * (1.0 - Gain(IDes, N) / Gain(BestAngle(N), N))))
    print("Entry to exit along the surface, 2 D tan(T): %.1f um"
          % (2 * P["DNominal"] * math.tan(InnerAngle(IDes, N))))
    return IDes


def Seen(D, LaserDeg, CameraDeg, N):
    """Spacing a camera at CameraDeg sees when the light arrives at LaserDeg (flat film)."""
    return 2.0 * D * math.tan(InnerAngle(LaserDeg, N)) * math.cos(Rad(CameraDeg))


def Residual(P, IDes, DLaser, DCamera, NRef, DRef):
    """Error in D of a 70 um film after calibrating on a reference (index NRef, thickness DRef)
    with the same fixture, when the true angles differ from IDes by DLaser and DCamera."""
    N, D = P["NFilm"], P["DNominal"]
    IL, IC = IDes + DLaser, IDes + DCamera
    K = Gain(IDes, NRef) * DRef / Seen(DRef, IL, IC, NRef)
    return K * Seen(D, IL, IC, N) / Gain(IDes, N) - D


def SectionSensitivity(P, IDes):
    Header("2. Sensitivities at the design angle I = %.1f deg" % IDes)
    N, D = P["NFilm"], P["DNominal"]
    G = Gain(IDes, N)
    print("dS/dD = %.4f, so 1 um of S is %.3f um of D" % (G, 1.0 / G))
    S = Spacing(D, IDes, N)
    for Dn in (0.001, 0.01):
        DPlus = S / Gain(IDes, N + Dn)
        print("n + %.3f: D reads %.3f um (true %.1f): %+.3f um" % (Dn, DPlus, D, DPlus - D))
    T = InnerAngle(IDes, N)
    print("closed form dD/D = dn / (n cos^2 T): factor 1/(n cos^2 T) = %.3f per unit n,"
          " i.e. dD/D = %.3f dn/n" % (1.0 / (N * math.cos(T) ** 2), 1.0 / math.cos(T) ** 2))
    print()
    print("Fixture angle errors. The camera sees S = 2 D tan(T(I_laser)) cos(I_camera); an")
    print("uncalibrated reading divides by Gain(I_nominal). Error in D for a 70 um film:")
    for IRef in (IDes, round(BestAngle(N))):
        print("  I = %.0f, uncalibrated: laser +0.5 deg %+.3f um, camera +0.5 deg %+.3f um"
              % (IRef, Seen(D, IRef + 0.5, IRef, N) / Gain(IRef, N) - D,
                 Seen(D, IRef, IRef + 0.5, N) / Gain(IRef, N) - D))
    print("  After calibrating on glass (n %.4f, 170 um) with the same fixture, the camera angle"
          % P["NGlass"])
    print("  cancels exactly and the laser angle leaves only the glass-to-film index difference:")
    for DL in (0.5, 1.0, 2.0):
        print("    laser %+.1f deg, camera +1.0 deg: %+.3f um"
              % (DL, Residual(P, IDes, DL, 1.0, P["NGlass"], P["GlassUm"])))
    print("  After calibrating on a slab of the same resin (section 9), any fixed angle error cancels:"
          " %+.3f um" % Residual(P, IDes, 2.0, 1.0, N, 1000.0))
    print("  Every change of fixture block or laser tilt needs a fresh calibration.")


def PeakFractions(P):
    """Fraction of a line's power on its brightest pixel: across the line, then along it."""
    PixObj = P["PixelUm"] / P["Mag"]
    Sigma = P["LineFwhm"] / (2.0 * math.sqrt(2.0 * math.log(2.0)))
    Across = math.erf(0.5 * PixObj / (Sigma * math.sqrt(2.0)))
    WAlong = 0.5 * P["BeamDiaMm"] * 1000.0          # 1/e2 radius of the collimated beam along the line
    Along = PixObj * math.sqrt(2.0 / math.pi) / WAlong
    return Across, Along


def SectionReflections(P, IDes):
    Header("3. Reflected power: top surface (Fresnel), the electrode line, and balancing them")
    N = P["NFilm"]
    Rs, Rp, Ts, Tp = Fresnel(IDes, 1.0, N)
    print("Top surface air -> n %.3f at %.1f deg: Rs = %.4f, Rp = %.6f (Brewster %.2f deg)"
          % (N, IDes, Rs, Rp, Deg(math.atan(N))))
    for IncDeg in (45.0, 49.0, 52.0, 54.0, 55.0, 56.0, 57.0):
        A, B, _, _ = Fresnel(IncDeg, 1.0, N)
        print("  I = %4.1f: Rs = %.4f  Rp = %.6f" % (IncDeg, A, B))
    print("  Rp at %.0f deg over the index range: %s"
          % (IDes, ", ".join("n %.2f: %.1e" % (NV, Fresnel(IDes, 1.0, NV)[1]) for NV in (1.45, 1.47, 1.49, 1.52))))
    Mag, LensN = P["Mag"], P["LensN"]
    Na = NaObject(Mag, LensN)
    Omega = math.pi * Na ** 2
    print()
    print("Lambertian electrode line seen through the film (lens NA_obj %.4f, solid angle %.3e sr):"
          % (Na, Omega))
    print("  fraction of laser power into the lens = T_in T_out rho cos(I) Omega / (pi n^2)")
    Fracs = {}
    for Rho in P["Albedo"]:
        Fracs[Rho] = Tp * Tp * Rho * math.cos(Rad(IDes)) * Omega / (math.pi * N ** 2)
        print("  rho = %.2f: %.3e of the laser" % (Rho, Fracs[Rho]))
    print()
    print("Balancing: a polarizer after the laser sets the polarization angle a from the p plane,")
    print("so R_top = Rp cos^2 a + Rs sin^2 a, while the electrode line barely changes (Tp ~ Ts")
    print("enter twice). The laser arm's fine tilt is set to the film's own Brewster angle, found")
    print("on the bench as the minimum of the p-polarized top line; a tilt left off by dI gives Rp:")
    IB = Deg(math.atan(N))
    for DI in (0.1, 0.2, 0.5):
        print("  dI %.1f deg: Rp = %.1e" % (DI, Fresnel(IB + DI, 1.0, N)[1]))
    RpFloor = Fresnel(IB + 0.2, 1.0, N)[1]
    print("  Angle a for a top-to-electrode ratio of 3 (Rp floor %.1e):" % RpFloor)
    for Rho in P["Albedo"]:
        Want = 3.0 * Fracs[Rho]
        if Want <= RpFloor:
            print("    rho = %.2f: not reachable, floor ratio %.1f" % (Rho, RpFloor / Fracs[Rho]))
            continue
        A = math.asin(math.sqrt((Want - RpFloor) / (Rs - RpFloor)))
        print("    rho = %.2f: a = %.2f deg" % (Rho, Deg(A)))
    print("  At 49 deg (largest S) the top line cannot be dimmed below Rp = %.4f: ratio %.0f for"
          " rho 0.05 and %.0f for rho 0.01, so 49 deg works only for rho of about 0.3 or more."
          % (Fresnel(49.0, 1.0, N)[1], Fresnel(49.0, 1.0, N)[1] / Fracs[0.05],
             Fresnel(49.0, 1.0, N)[1] / Fracs[0.01]))
    # Photon budget: brightest pixel of each line
    Photons = P["LaserMw"] * 1e-3 / (6.626e-34 * 2.998e8 / (P["Lambda"] * 1e-6))
    Across, Along = PeakFractions(P)
    print()
    print("Laser %.1f mW = %.2e photons/s. The brightest pixel takes %.3f of a line's power across"
          " it and %.4f along it." % (P["LaserMw"], Photons, Across, Along))
    for Rho in P["Albedo"]:
        EPerMs = Photons * Fracs[Rho] * P["QE"] * 1e-3 * Across * Along
        print("  rho = %.2f: electrode line peak %.0f e- per ms at full power; 70 %% of full well in %.3f ms"
              % (Rho, EPerMs, 0.7 * P["FullWellE"] / EPerMs))
    print("  The laser turned behind the polarizer sets the power, down to its 20 dB extinction.")
    print("  The polarizer's own leak at 9000:1 adds Rs/9000 = %.1e to the top line's floor." % (Rs / 9000.0))


def SectionOptics(P, IDes):
    Header("4. Camera optics (thin lens) and line focus")
    D, N = P["DNominal"], P["NFilm"]
    S = Spacing(D, IDes, N)
    W, H = P["SensorPx"]
    print("f (mm)  M      U (mm)  V (mm)  ext (mm)  um/px   S (px)  field (mm)     NA_obj  Airy r (um)  DOF (mm)")
    for F, Mag in ((12.0, 0.3), (16.0, 0.3), (16.0, 0.5), (25.0, 0.35), (25.0, 0.5), (25.0, 0.7)):
        U, V, Ext = ThinLens(F, Mag)
        PixObj = P["PixelUm"] / Mag
        Na = NaObject(Mag, P["LensN"])
        Airy = 0.61 * P["Lambda"] / Na
        # Depth of field with a 2-pixel blur circle on the sensor
        Dof = 2.0 * P["LensN"] * 2.0 * P["PixelUm"] * 1e-3 * (1.0 + Mag) / Mag ** 2
        print("%5.0f  %4.2f   %6.1f  %6.1f  %6.1f   %6.2f  %6.2f  %5.2f x %4.2f   %.4f  %6.2f       %.2f"
              % (F, Mag, U, V, Ext, PixObj, S / PixObj, W * PixObj * 1e-3, H * PixObj * 1e-3,
                 Na, Airy, Dof))
    print("(F-number %.1f, DOF for a 2 px blur circle, field long side along the line)" % P["LensN"])
    HeadPix = P["PixelUm"] / (6.2 / (83.0 - 6.2))
    print("Head camera for comparison (6.2 mm lens at 83 mm): %.1f um/px, S = %.1f px"
          % (HeadPix, S / HeadPix))
    print()
    # Laser line: a cylindrical lens focuses the collimated beam in x only.
    WIn = 0.5 * P["BeamDiaMm"] * 1000.0          # 1/e2 radius, um
    W0Target = P["LineFwhm"] / math.sqrt(2.0 * math.log(2.0))
    FCyl = W0Target * math.pi * WIn / P["Lambda"] / 1000.0
    print("Line focus: input 1/e2 radius %.0f um; for FWHM %.0f um (w0 %.1f um) the cylindrical"
          " lens focal length is %.0f mm" % (WIn, P["LineFwhm"], W0Target, FCyl))
    for FC in (75.0, 100.0, 150.0, 200.0):
        W0 = P["Lambda"] * FC * 1000.0 / (math.pi * WIn)
        Zr = math.pi * W0 ** 2 / P["Lambda"]
        print("  f_cyl %3.0f mm: w0 %.1f um, FWHM %.1f um, Rayleigh range +-%.2f mm,"
              " line FWHM on the film %.1f um, beam NA %.4f"
              % (FC, W0, W0 * math.sqrt(2 * math.log(2)), Zr / 1000.0,
                 W0 * math.sqrt(2 * math.log(2)) / math.cos(Rad(IDes)), P["Lambda"] / (math.pi * W0)))
    print("  The line on the film is longer by 1/cos(I); square to the beam (what the camera"
          " sees) it is the waist itself.")


def SectionErrors(P, IDes, SigmaFitS):
    Header("8. Error budget for one reading of a 70 um layer (1 sigma)")
    D, N = P["DNominal"], P["NFilm"]
    G = Gain(IDes, N)
    S = Spacing(D, IDes, N)
    T = InnerAngle(IDes, N)
    PixObj = P["PixelUm"] / P["Mag"]
    U, _, _ = ThinLens(P["LensF"], P["Mag"])
    HeightUm = 1000.0 * P["ZErrMm"] * HeightSlope(IDes, U, P["AxisErrMm"], P["FocusErrMm"])
    OffsetUm = 1000.0 * P["AxisErrMm"] * P["FocusErrMm"] / U
    SlabOff = Spacing(P["SlabUm"], IDes, N) - S     # S2's electrode line is on the lens axis, not the slab's
    DeepRel = Nearer(IDes, N) * 1e-3 * (P["SlabUm"] - D) / U
    Tilt = P["TiltErrDeg"]
    Slope = P["RippleSlopeDeg"]
    DnT = P["DnDt"] * P["DeltaTK"]
    Common = [
        ("Line fit with laser speckle, 5:1 (section 5)", SigmaFitS / G, "repeat"),
        ("Unmodelled fit floor %.2f px per line" % P["FitFloorPx"],
         math.sqrt(2.0) * P["FitFloorPx"] * PixObj / G, "repeat"),
        ("Top slope %.2f deg, bottom flat (ray trace)" % Slope,
         max(abs(TraceSpacing(D, IDes, N, Slope, 0.0) / G - D),
             abs(TraceSpacing(D, IDes, N, -Slope, 0.0) / G - D)), "repeat"),
        ("Speckled line %.2f mm off axis, %.2f mm off focus" % (P["AxisErrMm"], P["FocusErrMm"]),
         OffsetUm / G, "bias"),
        ("Height %.2f mm from the mark, with those two offsets" % P["ZErrMm"], HeightUm / G, "bias"),
        ("Film tilt %.2f deg against calibration (ray trace)" % Tilt,
         max(abs(TraceSpacing(D, IDes, N, Tilt, Tilt) / G - D),
             abs(TraceSpacing(D, IDes, N, -Tilt, -Tilt) / G - D)), "bias"),
        ("Index drift %.0f K x %.0e/K" % (P["DeltaTK"], P["DnDt"]),
         abs(S / Gain(IDes, N + DnT) - D), "bias"),
    ]
    Routes = (
        ("Route 1: calibrate on slab N1 of the same resin, D = Dref S / S_N1", [
            ("Slab thickness %.0f +- %.0f um" % (P["SlabUm"], P["SlabErrUm"]),
             D * P["SlabErrUm"] / P["SlabUm"], "bias"),
            ("Slab against spun film, index %.3f (cure state)" % P["SlabFilmDn"],
             abs(S / Gain(IDes, N + P["SlabFilmDn"]) - D), "bias"),
            ("Scale across the field for the slab's %.0f px (%.1f %%)"
             % (Spacing(P["SlabUm"], IDes, N) / PixObj, 100 * P["FieldScaleRel"]),
             D * P["FieldScaleRel"], "bias"),
            ("Slab's deep electrode line, %.0f %% of its %.2f %% correction" % (100 * P["DeepErrRel"], 100 * DeepRel),
             D * DeepRel * P["DeepErrRel"], "bias"),
            ("Slab's line off the axis by %.2f mm, %.2f mm off focus" % (1e-3 * SlabOff, P["FocusErrMm"]),
             D * P["FocusErrMm"] * SlabOff / Spacing(P["SlabUm"], IDes, N) / U, "bias"),
        ]),
        ("Route 2: calibrate on glass, n from elsewhere (refractometer)", [
            ("Scale from one glass slip %.2f %%" % (100 * P["ScaleErrRel"]), D * P["ScaleErrRel"], "bias"),
            ("Laser angle %.1f deg after glass calibration" % P["AngleErrDeg"],
             abs(Residual(P, IDes, P["AngleErrDeg"], P["AngleErrDeg"], P["NGlass"], P["GlassUm"])), "bias"),
            ("Index %.3f" % P["NErr"], abs(S / Gain(IDes, N + P["NErr"]) - D), "bias"),
        ]),
    )
    for Title, Own in Routes:
        print(Title)
        Rep, Bias = 0.0, 0.0
        for Name, Val, Kind in Common + Own:
            print("  %-60s %7.3f um  (%s)" % (Name, Val, Kind))
            if Kind == "repeat":
                Rep += Val ** 2
            else:
                Bias += Val ** 2
        print("  Repeatability (RSS of repeat terms): %.2f um" % math.sqrt(Rep))
        print("  Accuracy (RSS of all terms):         %.2f um" % math.sqrt(Rep + Bias))
    print("Thermal path gantry to chuck (about 9 um/K for a height scan): absent; both lines move")
    print("together. A height change dz moves the lines by 2 sin(I) dz = %.2f dz in the object plane"
          % (2 * math.sin(Rad(IDes))))
    print("and moves the lit spot along the camera axis by dz cos(2I)/cos(I) = %.3f dz."
          % (math.cos(Rad(2 * IDes)) / math.cos(Rad(IDes))))
    print("Specular electrode line: both beams are parallel to the lens axis, so S does not change.")
    print("Speckled electrode line: it fills the lens and moves by (y + S) x (f + %.3f D) / U, with y the"
          % Nearer(IDes, N))
    print("top line's distance from the lens axis and f how much nearer than the focus plane the spot is:")
    for Y, F in ((0.0, 0.0), (P["AxisErrMm"], P["FocusErrMm"]), (0.5, 0.3)):
        Seen70, Seen1000 = [1000.0 * SpeckleSpacing(1e-3 * X, IDes, N, U, Y, F) - Spacing(X, IDes, N) for X in (D, P["SlabUm"])]
        print("  y %.2f mm, f %.2f mm: S %+.2f um at %.0f um, %+.2f um at %.0f um; per mm of height %.1f um"
              % (Y, F, Seen70, D, Seen1000, P["SlabUm"], 1000.0 * HeightSlope(IDes, U, Y, F)))
    print("  Route 1 without the correction, y = f = 0: %.0f um reads %.2f um."
          % (D, P["SlabUm"] * SpeckleSpacing(1e-3 * D, IDes, N, U) / SpeckleSpacing(1e-3 * P["SlabUm"], IDes, N, U)))
    print("So setting the top line on a marked pixel column to +-2 px sets the height to +-%.1f um,"
          % (2 * PixObj / (2 * math.sin(Rad(IDes)))))
    print("which puts every sample at the calibration's height and in the laser waist.")
    print("Sensitivity 1/(n cos^2 T) = %.3f: an index error of 0.01 alone is %.2f um."
          % (1.0 / (N * math.cos(T) ** 2), abs(S / Gain(IDes, N + 0.01) - D)))


def SectionTilt(P, IDes):
    Header("7. Tilt and slope, 2D ray trace with the camera fixed (error in D for a 70 um layer)")
    D, N = P["DNominal"], P["NFilm"]
    G = Gain(IDes, N)
    print("  angle (deg)          0.05     0.10     0.50     1.00")
    for Name, Top, Bot, Dif in (("whole film, specular electrode", 1, 1, False),
                                ("whole film, diffuse electrode", 1, 1, True),
                                ("top surface only, specular", 1, 0, False),
                                ("top surface only, diffuse", 1, 0, True),
                                ("electrode only, specular", 0, 1, False)):
        Row = []
        for A in (0.05, 0.1, 0.5, 1.0):
            Row.append(max(abs(TraceSpacing(D, IDes, N, Top * A, Bot * A, Dif) / G - D),
                           abs(TraceSpacing(D, IDes, N, -Top * A, -Bot * A, Dif) / G - D)))
        print("  %-30s %s" % (Name, "  ".join("%6.3f" % V for V in Row)))
    ChuckDeg = Deg(1e-3)
    print("  Chuck slope 1e-3 rad (%.3f deg), whole film: %.3f um specular, %.3f um diffuse electrode"
          % (ChuckDeg, abs(TraceSpacing(D, IDes, N, ChuckDeg, ChuckDeg) / G - D),
             abs(TraceSpacing(D, IDes, N, ChuckDeg, ChuckDeg, True) / G - D)))
    print("  Entry to exit along the surface, 2 D tan(T): %.1f um" % (2 * D * math.tan(InnerAngle(IDes, N))))
    print("  A whole-film tilt is first order because the camera no longer looks along the")
    print("  reflected beams; it is a fixed bias on one machine and calibrates out.")
    print("  An electrode slope under a specular reflection is first order too; a rough, diffuse")
    print("  electrode is immune to its own slope (the camera picks the ray).")
    U, _, _ = ThinLens(P["LensF"], P["Mag"])
    Aperture = P["LensF"] / P["LensN"]
    Room = 0.5 * Aperture - 0.5 * P["BeamDiaMm"]
    print("  Capture: lens aperture %.1f mm at U %.1f mm, beam %.1f mm long; the specular beams stay"
          " in the aperture for a film tilt up to +-%.2f deg (the beams turn by twice the tilt)."
          % (Aperture, U, P["BeamDiaMm"], 0.5 * Deg(math.atan(Room / U))))


def SectionLimits(P, IDes):
    Header("6. Thinnest and thickest layer")
    N = P["NFilm"]
    G = Gain(IDes, N)
    for Ratio, Name in ((2.5, "tails clear (S >= 2.5 FWHM)"), (1.5, "two peaks visible (S >= 1.5 FWHM)"),
                        (1.0, "Sparrow-like limit, model fit only (S >= 1.0 FWHM)")):
        print("  %-48s D_min = %.0f um at FWHM %.0f um" % (Name, Ratio * P["LineFwhm"] / G, P["LineFwhm"]))
    PixObj = P["PixelUm"] / P["Mag"]
    FieldX = P["SensorPx"][1] * PixObj
    print("  Field across the lines %.2f mm: D_max (both lines inside half the field) = %.2f mm"
          % (FieldX / 1000.0, 0.5 * FieldX / G / 1000.0))
    print("  Deeper electrodes: line k sits at k x S (k layers of %.0f um): %s um"
          % (P["DNominal"], ", ".join("%.1f" % (LayerK * Spacing(P["DNominal"], IDes, N))
                                      for LayerK in (1, 2, 3, 4))))


def SectionIndex(P, IDes):
    Header("9. Measuring n")
    N = P["NFilm"]
    T = InnerAngle(IDes, N)
    print("(a) Gauge calibrated on glass, then a slab of reference thickness Dref (n from S):")
    print("    dn = n cos^2 T dD/D")
    for DRef, DErr in ((70.0, 2.0), (500.0, 2.0), (1000.0, 2.0), (1000.0, 5.0)):
        print("    Dref %6.0f +- %.0f um -> dn = %.4f" % (DRef, DErr, N * math.cos(T) ** 2 * DErr / DRef))
    print("    Glass-sandwich micrometer: %.1f to %.1f %% compression would be dn %.4f to %.4f"
          % (0.3, 0.5, N * math.cos(T) ** 2 * 0.003, N * math.cos(T) ** 2 * 0.005))
    U = 1000.0 * ThinLens(P["LensF"], P["Mag"])[0]
    DRef, Slope = P["SlabUm"], N * math.cos(T) ** 2
    Deep = SpeckleSpacing(DRef, IDes, N, U) / Spacing(DRef, IDes, N) - 1.0
    Lobe = P["LobeRad"] * Nearer(IDes, N) / Gain(IDes, N)
    Axis = 1000.0 * P["AxisErrMm"] * Nearer(IDes, N) / U / Gain(IDes, N)
    print("    Speckled electrode under the %.0f um slab (section 8): S reads %.2f %% too large, so n comes out"
          % (DRef, 100 * Deep))
    print("    %.4f too low. Correct it. What the formula leaves: a Lambertian electrode's lobe dn %.4f, the lens"
          % (Slope * Deep, Slope * Lobe))
    Off = 1.0 - Spacing(P["DNominal"], IDes, N) / Spacing(DRef, IDes, N)
    print("    axis known to %.2f mm dn %.4f, the focus to %.2f mm dn %.4f (the slab's line lies %.2f mm off the axis)."
          % (P["AxisErrMm"], Slope * Axis, P["FocusErrMm"], Slope * 1000.0 * P["FocusErrMm"] * Off / U,
             1e-3 * Off * Spacing(DRef, IDes, N)))
    print("(b) Same film spot and same glass slip on two blocks, each calibrated on the glass. The")
    print("    camera angles and both thicknesses cancel: Q = [tan Tf(I1)/tan Tg(I1)] / [tan Tf(I2)/tan Tg(I2)]")
    NG = P["NGlass"]

    def Q(NF, I1, I2):
        return ((math.tan(InnerAngle(I1, NF)) / math.tan(InnerAngle(I1, NG)))
                / (math.tan(InnerAngle(I2, NF)) / math.tan(InnerAngle(I2, NG))))

    for I1, I2 in ((30.0, 60.0), (25.0, 65.0)):
        Q0 = Q(N, I1, I2)
        Slope = (Q(N + 1e-4, I1, I2) - Q0) / 1e-4
        for SigS, SigI in ((0.3, 0.05), (0.3, 0.2)):
            Rel = 0.0
            for DVal, NVal, IVal in ((1000.0, N, I1), (P["GlassUm"], NG, I1), (1000.0, N, I2), (P["GlassUm"], NG, I2)):
                Rel += (SigS / Spacing(DVal, IVal, NVal)) ** 2
            DQ1 = (Q(N, I1 + SigI, I2) - Q0)
            DQ2 = (Q(N, I1, I2 + SigI) - Q0)
            DQ = math.sqrt(Rel * Q0 ** 2 + DQ1 ** 2 + DQ2 ** 2)
            print("    I %2.0f/%2.0f, 1 mm slab, sigma S %.1f um, sigma laser I %.2f deg: dn = %.4f"
                  % (I1, I2, SigS, SigI, DQ / abs(Slope)))


def SectionCalibration(P, IDes):
    Header("10. Calibration samples (expected S at the design angle)")
    for Name, NVal, DVal in (("#1.5H cover glass 170 um, n %.4f" % P["NGlass"], P["NGlass"], 170.0),
                             ("#0 cover glass 85 um", P["NGlass"], 85.0),
                             ("#0 cover glass 115 um", P["NGlass"], 115.0),
                             ("AS 87 eco 100 um, nd 1.504", 1.504, 100.0),
                             ("PET 0.003 in, s-pol, n_y 1.64 (ASSUMED)", 1.64, 76.2),
                             ("PET 0.003 in, p-pol, n_z 1.49 (ASSUMED, simplified)", 1.49, 76.2),
                             ("Cured film 70 um", P["NFilm"], 70.0)):
        print("  %-50s S = %6.2f um" % (Name, Spacing(DVal, IDes, NVal)))
    print("  PET is biaxially oriented, so s and p light see different indices: two bottom lines.")
    print("  Use s-polarized light on PET, or glass only.")


def SectionHead(P, IDes):
    Header("11. Size on the head (sensor zone: inside r %.1f, optics >= %.1f mm above the film)"
           % (P["HeadMaxR"], P["HeadMinHeightMm"]))
    # 10 mm from lens front to principal plane: ASSUMED
    U = P["HeadMinHeightMm"] / math.cos(Rad(IDes)) + 10.0
    LaserH = max(P["CylF"], P["HeadMinHeightMm"] / math.cos(Rad(IDes)) + 5.0) * math.sin(Rad(IDes))
    for F in (16.0, 25.0, 35.0):
        Mag = F / (U - F)
        Horiz = U * math.sin(Rad(IDes))
        print("  f %2.0f mm: U >= %.0f mm, M = %.2f (%.1f um/px, S = %.1f px); lens %.0f mm and laser"
              " lens %.0f mm to either side of the spot: span >= %.0f mm"
              % (F, U, Mag, P["PixelUm"] / Mag, Spacing(P["DNominal"], IDes, P["NFilm"]) / (P["PixelUm"] / Mag),
                 Horiz, LaserH, Horiz + LaserH))
    Span = U * math.sin(Rad(IDes)) + LaserH
    if Span > 2 * P["HeadMaxR"]:
        print("  The span is over the zone's %.1f mm diameter even with the spot under the head axis."
              % (2 * P["HeadMaxR"]))
    else:
        print("  The span fits the zone's %.1f mm diameter only with the spot under the head axis."
              % (2 * P["HeadMaxR"]))
    print("  With the spot under the axis both beams would also cross the band below P+28.8 inside")
    print("  r 74 (legs, ring, mask). So the gauge needs its spot outside the head's footprint, or")
    print("  folding mirrors: head lead.")


def SimulateImage(Rng, P, SpacingUm, Coherent, Bottom, TopToBottom, Phase=None, Np=None, Ny=1024):
    """One synthetic frame in ADC counts: (Img, Xp, X1, X2, W0). Rows of Img run across the
    lines at the pixel centers Xp (um), columns run along them; X1 and X2 are the true lines."""
    Dx, Dy = 0.5, 1.0                    # object grid, um
    Nx = 512                             # 256 um across, Ny um along the line
    X = (Np.arange(Nx) - Nx / 2) * Dx
    W0 = P["LineFwhm"] / math.sqrt(2.0 * math.log(2.0))
    X1 = -0.5 * SpacingUm
    X2 = X1 + SpacingUm
    ATop = Np.exp(-((X - X1) / W0) ** 2)[:, None] * Np.ones((1, Ny))
    ABot = Np.exp(-((X - X2) / W0) ** 2)[:, None] * Np.ones((1, Ny))
    if Bottom == "diffuse":
        ABot = ABot * Np.exp(1j * Rng.uniform(0, 2 * math.pi, (Nx, Ny)))
    else:
        ABot = ABot * Np.exp(1j * (Phase if Phase is not None else Rng.uniform(0, 2 * math.pi)))
    # Amplitude ratio so the integrated powers are TopToBottom : 1 after the pupil
    Na = NaObject(P["Mag"], P["LensN"])
    Fx = Np.fft.fftfreq(Nx, Dx)
    Fy = Np.fft.fftfreq(Ny, Dy)
    Pupil = (Fx[:, None] ** 2 + Fy[None, :] ** 2) <= (Na / P["Lambda"]) ** 2
    ET = Np.fft.ifft2(Np.fft.fft2(ATop) * Pupil)
    EB = Np.fft.ifft2(Np.fft.fft2(ABot) * Pupil)
    PT = Np.sum(Np.abs(ET) ** 2)
    PB = Np.sum(Np.abs(EB) ** 2)
    EB = EB * math.sqrt(PT / PB / TopToBottom)
    if Coherent:
        I = Np.abs(ET + EB) ** 2
    else:
        I = Np.abs(ET) ** 2 + Np.abs(EB) ** 2
    # Bin into camera pixels (object pixel PixObj um) across, rows of PixObj along
    PixObj = P["PixelUm"] / P["Mag"]
    BinX = int(round(PixObj / Dx))
    BinY = int(round(PixObj / Dy))
    NxB = Nx // BinX
    NyB = Ny // BinY
    Img = I[:NxB * BinX, :NyB * BinY].reshape(NxB, BinX, NyB, BinY).sum(axis=(1, 3))
    # Scale so the brightest pixel is 70 % of full well, add shot and read noise, quantize
    Img = Img / Img.max() * 0.7 * P["FullWellE"]
    Img = Rng.poisson(Img).astype(float) + Rng.normal(0, P["ReadNoiseE"], Img.shape)
    Lsb = P["FullWellE"] / (2 ** P["BitDepth"] - 1)
    Img = Np.clip(Np.round(Img / Lsb), 0, 2 ** P["BitDepth"] - 1)
    Xp = (Np.arange(NxB) + 0.5) * PixObj - Nx * Dx / 2
    return Img, Xp, X1, X2, W0


def SimulateOnce(Rng, P, IDes, SpacingUm, Coherent, Bottom, TopToBottom, Phase=None, Np=None):
    """One synthetic frame (1.024 mm of line) summed along the line; returns the fitted spacing (um)."""
    Img, Xp, X1, X2, W0 = SimulateImage(Rng, P, SpacingUm, Coherent, Bottom, TopToBottom, Phase, Np)
    return FitTwo(Xp, Img.sum(axis=1), X1, X2, W0)


def FitTwo(Xp, Prof, X1, X2, W0):
    """Least-squares fit of two Gaussians of one shared width plus an offset; returns C2 - C1."""
    import numpy as Np
    from scipy.optimize import curve_fit

    def Model(X, A1, C1, A2, C2, Wd, B):
        return A1 * Np.exp(-2 * ((X - C1) / Wd) ** 2) + A2 * Np.exp(-2 * ((X - C2) / Wd) ** 2) + B

    P0 = [Prof.max(), X1, Prof.max() * 0.5, X2, W0, 0.0]
    try:
        Par, _ = curve_fit(Model, Xp, Prof, p0=P0, maxfev=4000)
    except RuntimeError:
        return float("nan")
    return Par[3] - Par[1]


def SectionMonteCarlo(P, IDes, Trials):
    Header("5. Monte Carlo: spacing from a two-Gaussian fit of one frame (%d trials each)" % Trials)
    try:
        import numpy as Np
        import scipy  # noqa: F401
    except ImportError:
        print("  numpy/scipy missing: skipped. The budget uses 0.5 um of S for the fit term.")
        return 0.5
    Rng = Np.random.default_rng(551)
    S = Spacing(P["DNominal"], IDes, P["NFilm"])
    print("  S true = %.2f um, line FWHM %.0f um, %.2f um/px, %d-bit, line length 1.0 mm simulated"
          % (S, P["LineFwhm"], P["PixelUm"] / P["Mag"], P["BitDepth"]))
    Cases = (
        ("LED/slit (incoherent), any electrode, 1:1", False, "specular", 1.0),
        ("laser, diffuse electrode (speckle), 1:1", True, "diffuse", 1.0),
        ("laser, diffuse electrode (speckle), 5:1", True, "diffuse", 5.0),
        ("laser, diffuse electrode (speckle), 20:1", True, "diffuse", 20.0),
        ("laser, specular electrode, random phase, 1:1", True, "specular", 1.0),
    )
    Results = {}
    for Name, Coh, Bot, Ratio in Cases:
        Vals = []
        for _ in range(Trials):
            Vals.append(SimulateOnce(Rng, P, IDes, S, Coh, Bot, Ratio, Np=Np))
        Arr = Np.array([V for V in Vals if V == V])
        Results[Name] = (Arr.mean() - S, Arr.std())
        print("  %-48s bias %+.2f um  sigma %.2f um  (D: %.2f um)"
              % (Name, Arr.mean() - S, Arr.std(), Arr.std() / Gain(IDes, P["NFilm"])))
    print("  (incoherent light makes no speckle, so a diffuse electrode is the same model there)")
    print()
    print("  Laser, specular electrode, bias against the interference phase (overlapping tails):")
    for Fwhm in (P["LineFwhm"], 30.0):
        Q = dict(P)
        Q["LineFwhm"] = Fwhm
        Row = []
        for K in range(8):
            Row.append(SimulateOnce(Rng, Q, IDes, S, True, "specular", 1.0, Phase=K * math.pi / 4, Np=Np) - S)
        print("    FWHM %.0f um (S/FWHM %.1f): bias over phase 0..315 deg: %s um"
              % (Fwhm, S / Fwhm, " ".join("%+.2f" % V for V in Row)))
    print("  Worst bias over 8 phases against thickness, FWHM %.1f um:" % P["LineFwhm"])
    for DVal in (40.0, 50.0, 60.0, 70.0, 80.0):
        SVal = Spacing(DVal, IDes, P["NFilm"])
        Worst = max(abs(SimulateOnce(Rng, P, IDes, SVal, True, "specular", 1.0, Phase=K * math.pi / 4,
                                     Np=Np) - SVal) for K in range(8))
        print("    D %3.0f um (S/FWHM %.2f): %.2f um of S, %.2f um of D"
              % (DVal, SVal / P["LineFwhm"], Worst, Worst / Gain(IDes, P["NFilm"])))
    print("    The phase steps through 2 pi every %.3f um of thickness (lambda / (2 n cos T))."
          % (P["Lambda"] / (2 * P["NFilm"] * math.cos(InnerAngle(IDes, P["NFilm"])))))
    print("  (40 trials: each sigma is good to about +-11 %; a bias under 2 sigma/sqrt(40) is noise)")
    Speckle = Results["laser, diffuse electrode (speckle), 5:1"][1]
    # Dorsch et al. 1994 single-spot estimate, then averaged over independent grains
    Na = NaObject(P["Mag"], P["LensN"])
    Spot = P["Lambda"] / (2 * math.pi * Na)
    Grains = P["LineLenMm"] * 1000.0 / (P["Lambda"] / Na)
    print()
    print("  Check against Dorsch et al. (1994): dx = C lambda / (2 pi sin u) = %.2f um per spot;"
          % Spot)
    print("  over a %.1f mm line of about %.0f grains (grain lambda/NA = %.1f um): %.2f um."
          % (P["LineLenMm"], Grains, P["Lambda"] / Na, Spot / math.sqrt(Grains)))
    print("  Simulated 1.0 mm line: %.2f um; scaled to %.1f mm: %.2f um."
          % (Speckle, P["LineLenMm"], Speckle / math.sqrt(P["LineLenMm"] / 1.0)))
    return Speckle / math.sqrt(P["LineLenMm"] / 1.0)


def Derived():
    """The inputs plus the ones that follow from them: LineFwhm, NGlass and ScaleErrRel."""
    P = dict(Inputs)
    # Line width square to the beam: Gaussian waist of the collimated beam behind the cylinder lens
    W0 = P["Lambda"] * P["CylF"] * 1000.0 / (math.pi * 0.5 * P["BeamDiaMm"] * 1000.0)
    P["LineFwhm"] = W0 * math.sqrt(2.0 * math.log(2.0))
    # Cover glass index at Lambda from a two-term Cauchy fit through nd and ne
    B = (P["NGlassE"] - P["NGlassD"]) / (1.0 / 0.5461 ** 2 - 1.0 / 0.5876 ** 2)
    A = P["NGlassD"] - B / 0.5876 ** 2
    P["NGlass"] = A + B / P["Lambda"] ** 2
    # Scale (um per pixel, with the angle term) calibrated on one glass slip: relative error from
    # the micrometer reading and from the glass index (dD/D = dn / (n cos^2 T))
    TG = InnerAngle(round(Deg(math.atan(P["NFilm"]))), P["NGlass"])
    P["ScaleErrRel"] = math.sqrt((P["MicErrUm"] / P["GlassUm"]) ** 2
                                 + (P["NGlassErr"] / (P["NGlass"] * math.cos(TG) ** 2)) ** 2)
    return P


def Main():
    P = Derived()
    Quick = "--quick" in sys.argv
    print("Double-reflection thickness gauge, issue #551. Inputs:")
    for K, V in P.items():
        print("  %-16s %s" % (K, ("%.4f" % V) if K in ("LineFwhm", "NGlass", "ScaleErrRel") else V))
    IDes = SectionSpacing(P)
    SectionSensitivity(P, IDes)
    SectionReflections(P, IDes)
    SectionOptics(P, IDes)
    if Quick:
        SigmaFit = 0.5
        print("\n(--quick: Monte Carlo skipped, fit term set to 0.5 um)")
    else:
        SigmaFit = SectionMonteCarlo(P, IDes, 40)
    SectionLimits(P, IDes)
    SectionTilt(P, IDes)
    SectionErrors(P, IDes, SigmaFit)
    SectionIndex(P, IDes)
    SectionCalibration(P, IDes)
    SectionHead(P, IDes)


if __name__ == "__main__":
    Main()
