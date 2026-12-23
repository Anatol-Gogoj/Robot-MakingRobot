# Double-reflection thickness gauge: paper study and desk test plan

Status: paper study for issue #551, a cheap candidate for #235 (in-situ layer thickness), 2026-12-17.
Nothing is built or bought. The PI's order freeze holds, and the owner orders.

Every number in this file comes from `python tools/thickness_gauge_calc.py` (about 30 s; `--quick`
skips the Monte Carlo) unless a source is named. The script lists its inputs first, each with its
source or the tag ASSUMED. Change an input there, rerun it, and update this file from the output.

## Summary
- A thin red laser line falls on the layer at 56 deg, Brewster's angle for the film. The film's top
  surface and the electrode under it each reflect a line. A camera on the reflected beams sees two
  parallel lines S = 2 D tan(T) cos(I) apart, with sin(T) = sin(I) / n. For D = 70 um and n = 1.47,
  S = 53.5 um.
- Both lines are in one picture, so the reading is absolute. A change in height, a gantry warm-up or
  a chuck datum moves both lines together and leaves S alone. Height enters only through the image
  scale, and the top line's position in the image measures the height to +-7.2 um, so every sample
  can be set to the calibration's height.
- At Brewster's angle the film's top surface reflects almost no p-polarized light. Turning a
  polarizer a few degrees toward s brings the top line up to match any electrode line, so a dim CNT
  electrode is not a dead end.
- Paper result for one frame of a 70 um layer, calibrated on a slab of the same resin: repeatability
  0.40 um and accuracy 0.57 um (1 sigma). Both are under the 1 um target, but they rest on ASSUMED
  inputs that the desk test must measure. The largest are the fit floor, the film tilt against the
  calibration, the slab-to-film index difference and the electrode's reflectance.
- Desk set: one innomaker U20CAM-9281M camera (the head camera's model), a 25 mm M12 lens with no
  IR-cut filter, a Thorlabs CPS635R laser with a 100 mm cylindrical lens, a polarizer film and cover
  glass. The parts marked CHOSEN cost $455.85 (read 2026-12-17). The fixture is printed.
- Limits:
  - It needs an index step under the layer, such as an electrode. Film on film of the same resin
    gives no second line.
  - It needs a reference of the same resin (route 1) or the cured index to about 0.004 (route 2).
    An index error of 0.01 alone is 0.70 um.
  - At this line width the laser version is good down to about 54 um (section 6).
  - As drawn it does not fit inside the head's sensor zone (section 10).

## 1. Principle
Light arrives at incidence I (from the film's normal) on a clear film of thickness D and index n,
over an electrode or any other index step.
1. Part of the light reflects at the top surface and leaves at angle I.
2. The rest refracts into the film at T, with sin(T) = sin(I) / n (Snell's law).
3. It travels down D / cos(T), reflects at the electrode, travels back up, and leaves the top surface
   2 D tan(T) further along the plane of incidence than where it entered.
4. If the electrode is parallel to the top surface, the light leaves at angle I again (Snell's law at
   the same surface), so the two reflected beams are parallel.
5. Two parallel beams whose exit points are 2 D tan(T) apart along the surface are separated, square
   to the beams, by that distance times cos(I):

   S = 2 D tan(T) cos(I),   so   D = S / (2 tan(T) cos(I)).

A camera that looks back along the reflected beams images the top surface. It sees two lines whose
spacing in its object plane is S, whatever its focus, because both beams are parallel to its axis.
The two lines do not blur alike, though. The top line keeps the laser beam's own small aperture
(NA 0.0145), while a diffuse electrode line fills the lens aperture (NA 0.0694), so it blurs faster
out of focus. Its center stays put to first order; the desk test checks this with a focus sweep.
Moving the sample up or down moves both lines together, so S carries no height, thermal or datum
error.

Spacing against incidence for D = 70 um, n = 1.47 (script section 1):
```
I (deg)   T (deg)   S (um)   dS/dD
   45      28.75     54.32   0.7759
   50      31.41     54.95   0.7849
   55      33.87     53.89   0.7699
   60      36.10     51.04   0.7291
Largest S and Brewster's angle:
  n = 1.450: I_opt = 49.60 deg, S(70 um) = 56.00 um; Brewster 55.41 deg, S(70 um) = 54.82 um
  n = 1.470: I_opt = 49.43 deg, S(70 um) = 54.96 um; Brewster 55.77 deg, S(70 um) = 53.57 um
  n = 1.520: I_opt = 49.05 deg, S(70 um) = 52.54 um; Brewster 56.66 deg, S(70 um) = 50.62 um
Design angle: 56 deg, Brewster's angle for n 1.47 rounded (section 3 says why).
At it S is 2.71 % below the largest S.
```
The design angle is 56 deg, not the 49 deg where S peaks. Section 3 has the reason: at 49 deg the
top line cannot be dimmed enough for a dark electrode. The price is 2.71 % of S.

Sensitivity to the index: D = S / (2 tan(T) cos(I)) gives dD/D = dn / (n cos^2 T) = 1.466 dn/n at
56 deg. An index error of 0.001 gives 0.070 um, and 0.01 gives 0.70 um (script section 2).

Sensitivity to the fixture's angles (script section 2). The camera sees S = 2 D tan(T(I_laser))
cos(I_camera), so the laser's and the camera's angle errors act separately, and both are first
order. Uncalibrated, 0.5 deg on the laser gives +0.603 um and 0.5 deg on the camera -0.908 um. The
fix is calibration on the same fixture:
- On glass, the camera's angle cancels exactly. The laser's leaves only the glass-to-film index
  difference: +0.018 um per 0.5 deg, +0.072 um per 2 deg.
- On a slab of the same resin, any fixed angle error cancels completely.
- Every change of block or of the laser's tilt needs a fresh calibration.

Prior art: US 6111649 (Hitachi Denshi, "Thickness measuring apparatus using light from slit")
locates one surface with an angled slit image and a camera, and the other surface with a separate
sensor. US 7148448, which #551 cites for "ripple shifts the spacing", is "Monitored laser shock
peening" (General Electric) and is not about thickness gauging. That citation is wrong (read on
Google Patents, 2026-12-17). The ripple effect is computed here instead (section 7).

## 2. What the camera sees
- **Which line is which.** The light comes down from the laser's side. The electrode line exits
  2 D tan(T) (95.6 um) further along the surface, away from the laser. In the image, the top-surface
  line is the one nearer the laser's side, and the next line is the electrode under this layer.
  Electrodes deeper in the stack give further lines at 2 S, 3 S and so on, if enough light gets
  through the CNT above them: 53.5, 106.9, 160.4 and 213.9 um for 70 um layers (script section 6).
  The substrate's own surfaces give lines further out.
- **Specular or diffuse electrode.** The top surface of a spun film is smooth, so its line is a mirror
  reflection of the laser line. The CNT electrode is not known to be smooth, so both cases are
  covered:
  - Specular: a mirror line, bright, but sensitive to the electrode's own slope (section 7).
  - Diffuse: the CNT scatters light every way. The camera still sees the scattered line at the same
    S, because it accepts only light that leaves along its own axis. Inside the film, that light runs
    at T by Snell's law, whatever direction it was scattered in. A diffuse electrode is therefore
    immune to its own slope, but it is dim and, under a laser, speckled.
- **Brightness** (script section 3). A Lambertian electrode of reflectance rho sends
  T_in T_out rho cos(I) Omega / (pi n^2) of the laser into the lens: 1.25e-5 for rho 0.01 and
  6.24e-5 for rho 0.05 (lens solid angle 1.5e-2 sr). The electrode's reflectance under cured resin
  is unknown; the desk test measures it.
- **Balancing the two lines.** This sets the design angle.
  - At 49 deg the top surface reflects Rp = 0.0034 even of pure p light. That is 54 times a rho 0.05
    electrode line and 272 times a rho 0.01 one, which an 8-bit picture cannot hold. 49 deg works
    only for rho of about 0.3 or more.
  - At Brewster's angle (55.77 deg for n 1.47) Rp is zero. At 56 deg it is 5.3e-6, and over
    n 1.45 to 1.52 it stays at or below 4.9e-5.
  - The laser arm has a fine tilt. On the bench it is set to the film's own Brewster angle, found as
    the minimum of the p-polarized top line. A tilt left 0.2 deg off leaves Rp = 4.1e-6.
  - A polarizer film after the laser sets the polarization angle a from the p plane, so
    R_top = Rp cos^2 a + Rs sin^2 a, with Rs = 0.1363. For a top-to-electrode ratio of 3,
    a = 0.90 deg for rho 0.01, 2.10 deg for rho 0.05 and 4.24 deg for rho 0.20. The polarizer's own
    9000:1 extinction adds Rs/9000 = 1.5e-5 to the floor.
  - Turning the laser module behind the polarizer sets the power. The CPS635R is linearly polarized
    with 20 dB extinction (Thorlabs spec sheet).
- **No electrode.** Film on bare glass gives a weak resin-to-glass line, since 1.47 against 1.52 is a
  small index step. Film on a cured layer of the same resin gives no line. The next line is then the
  electrode one layer down, at about 2 S, which would read as a 140 um layer. The reading must
  therefore be accepted only inside a window around the nominal thickness (for example 0.5 to 1.5
  times nominal). Anything else is reported as `state=norange`, the reserved reply in
  `docs/sensors/SENSOR_HUB.md`. The desk test checks this on samples S1 and S3.
- **Wet film.** The same geometry measures a wet layer, with the wet resin's index. The liquid index
  is lower than the cured one by about 0.01 to 0.04 for commercial acrylics (Aloui et al., eXPRESS
  Polymer Letters 2018, abstract), so the wet and cured readings need their own references.

## 3. Light
- **Laser line.** A Thorlabs CPS635R gives a round 2.9 mm, 635 nm, 1.2 mW collimated beam, linearly
  polarized, laser class 3R (Thorlabs spec sheet). A plano-convex cylindrical lens of f 100 mm
  (Thorlabs LJ1567RM-A) focuses it in the plane of incidence only. That gives a line about 2.9 mm
  long with a waist of w0 = 13.9 um (FWHM 16.4 um) square to the beam and a Rayleigh range of
  +-0.96 mm (script section 4). On the film the line is 29.4 um wide, longer by 1/cos(I), but the
  camera sees the waist itself. Other focal lengths (script section 4):
  - f 75 mm: FWHM 12.3 um, Rayleigh range +-0.54 mm.
  - f 150 mm: FWHM 24.6 um, Rayleigh range +-2.16 mm.
- **Why a thin line.** The two lines are only 53.5 um apart. When their tails overlap, the fit pulls
  them together, and with a laser the overlapping tails also interfere. Section 5 has the
  consequence: keep S / FWHM at 2.5 or more.
- **Wavelength and the resin.** The light must not cure a wet layer. The owner's initiator is a UV
  type (head lead notes, 2026-12-17); its product is not known here.
  - BAPO absorbs up to 450 nm and TPO up to 420 nm (Dumur, Eur. Polym. J. 186, 111874, 2023; read
    from an excerpt only).
  - Irgacure 184 absorbs at 240 to 250 nm with a smaller band at 320 to 335 nm (RadTech 2008,
    paper 072).
  - The longest edge found is 450 nm, 185 nm short of 635 nm. No source says in so many words that
    635 nm does not cure them, so the desk test checks it on a wet film (step 13).
- **Laser or LED.** A laser speckles on a diffuse electrode, and its two lines interfere where they
  overlap.
  - An LED behind a 25 um slit, imaged onto the film, has neither problem. It costs about $830
    (Edmund 25 um air slit #58-541 $158, Thorlabs M625L4 $254.08 with LEDD1B driver $380.04,
    projection lens LA1509-A $38.64) and needs a longer exposure.
  - The simulation (section 5) puts the laser's speckle at 0.17 um of S over a 2 mm line, inside
    the budget. The LED is therefore the fallback, bought only if the desk test fails on speckle.
- **Laser safety.** The CPS635R is class 3R, not class 2 like the HG-C1050. Keep the beam below eye
  level and the stage under it black and matte. Never look down a fixture arm. Check the lab's
  rules for class 3R before the first power-up; I don't know what they require.

## 4. Camera and lens
- **Camera.** A second innomaker U20CAM-9281M: an OV9281 mono global-shutter sensor with 3 um pixels,
  1280 x 800 (product brief v1.4), USB 2.0 UVC, $32.99 (inno-maker.com, read 2026-12-17). The page
  states an "M12 18mm Len Seat No IR filter". Uncompressed YUY2 runs at 10 fps at 1280 x 800, and
  the exposure has a manual mode (datasheet rev 1.0, sections 2.2 and 3.2). The head camera's
  software can be shared.
- **Lens.** Commonlands CIL251-F2.4-M12ANIR: 25 mm, F/2.4, no filter, 8 mm image circle, $39,
  47 in US stock (commonlands.com, read 2026-12-17). Do not use the head camera's lens filter option
  "M12A650": its "650nm IRC Filter" (Commonlands) sits on the edge of 635 nm. The head camera itself
  cannot do this job: its 6.2 mm lens at 83 mm gives 37.2 um per pixel, which puts S at 1.4 px
  (script section 4).
- **Magnification.** At M = 0.5 the thin-lens layout is (script section 4):
  ```
  f (mm)  M      U (mm)  V (mm)  ext (mm)  um/px   S (px)  field (mm)     NA_obj  Airy r (um)  DOF (mm)
     25  0.35     96.4    33.8     8.8     8.57    6.24  10.97 x 6.86   0.0540    7.17       0.32
     25  0.50     75.0    37.5    12.5     6.00    8.91   7.68 x 4.80   0.0694    5.58       0.17
  ```
  So the desk build has 6.00 um per pixel, S = 8.9 px, a 16.4 um line that is 2.7 px wide (well
  sampled), a 75 mm working distance, and 0.17 mm of depth of field for a 2-pixel blur. Put the
  sensor's long side along the line.
- **Holder extension.** At M = 0.5 the lens sits 12.5 mm further from the sensor than at infinity
  focus (V - f). The tallest Commonlands holder is 12 mm (CLA019-LCP, 18 mm screw spacing to match
  the innomaker seat, $4.50). Neither vendor publishes the CIL251's flange distance, so the extra
  height is found at the bench: print spacers of 12, 16, 20 and 24 mm between the board and the
  holder, with M2 inserts at both ends (#558; the 6 to 12 mm first named here would leave the lens's
  thread short of the holder on the sizes assumed there). Print them in black, light-tight. The
  M12 thread sets the lens-to-sensor distance, and the camera arm's focus screw the fine focus.
- **Exposure** (script section 3). The photon budget assumes QE 0.25 at 635 nm and a 6000 e- full
  well. Neither is published; the OV9281 brief's 38 dB maximum S/N implies about 6300 e- if
  shot-noise limited. The brightest pixel takes 0.333 of a line's power across the line and 0.0033
  along it. With those, at full laser power an electrode line reaches 70 % of full well in 0.319 ms
  for rho 0.01 and 0.064 ms for rho 0.05. With the lines balanced, 8-bit YUY2 is enough at
  2.7 px per line.
- **UVC processing.** UVC YUY2 paths often apply gamma, sharpening and a black-level offset.
  Sharpening biases a Gaussian fit, and gamma distorts the peak ratio. Set gamma neutral and
  sharpness to 0, log every UVC control with each series, and check linearity with an exposure
  sweep (procedure step 3).

## 5. Finding the lines
Per frame:
1. Take the region around the lines. In each pixel column along the line, fit two Gaussians with one
   shared width plus an offset.
2. Fit a straight line through each set of centers along the line. Both get one shared slope, because
   the lines are parallel.
3. S is the distance between the two fitted lines, square to them, times the calibrated scale in um
   per pixel.

The script's `FitTwo` is step 1 on a summed profile. Pixel columns with a saturated sample or a failed
fit are dropped. A frame with fewer than half its columns good is reported as `state=norange`.

The Monte Carlo (script section 5) builds frames from a coherent model:
- the beam profile, with random phases on a diffuse electrode;
- low-pass filtering by the lens pupil, then pixels, shot noise, read noise and 8-bit quantization;
- the two-Gaussian fit, 40 frames per case, so each sigma is good to about +-11 %.
```
S true = 53.47 um, line FWHM 16 um, 6.00 um/px, 8-bit, line length 1.0 mm simulated
LED/slit (incoherent), any electrode, 1:1        bias +0.00 um  sigma 0.01 um  (D: 0.01 um)
laser, diffuse electrode (speckle), 1:1          bias -0.05 um  sigma 0.21 um  (D: 0.28 um)
laser, diffuse electrode (speckle), 5:1          bias -0.01 um  sigma 0.23 um  (D: 0.31 um)
laser, diffuse electrode (speckle), 20:1         bias +0.02 um  sigma 0.25 um  (D: 0.32 um)
laser, specular electrode, random phase, 1:1     bias +0.00 um  sigma 0.01 um  (D: 0.01 um)
Worst bias over 8 phases against thickness, FWHM 16.4 um:
  D  40 um (S/FWHM 1.86): 1.45 um of S, 1.90 um of D
  D  50 um (S/FWHM 2.33): 0.31 um of S, 0.41 um of D
  D  60 um (S/FWHM 2.79): 0.03 um of S, 0.04 um of D
  D  70 um (S/FWHM 3.26): 0.02 um of S, 0.03 um of D
Check against Dorsch et al. (1994): dx = C lambda / (2 pi sin u) = 1.46 um per spot;
over a 2.0 mm line of about 219 grains (grain lambda/NA = 9.1 um): 0.10 um.
Simulated 1.0 mm line: 0.23 um; scaled to 2.0 mm: 0.17 um.
```
- **Speckle.** The simulated value is about twice the analytic estimate from Dorsch, Hausler and
  Herrmann (Appl. Opt. 33(7), 1306, 1994; formula as quoted in arXiv:1401.1946, eq. 1, with C = 1).
  The grain count is rough, so the budget uses the simulation. Even a 20:1 line ratio, which leaves
  the dim line at a few percent of full scale, costs little. Speckle is frozen while nothing moves,
  so it shows up between placements or spots, not between frames at one spot.
- **Interference.** With a laser and a specular electrode, the tails of the two lines interfere. The
  phase turns once every 0.262 um of thickness. At S / FWHM = 1.8 that biases S by up to +-3.1 um.
  At S / FWHM of 2.79 or more it is 0.03 um or less.
- **What is not simulated.** Photon noise alone (0.01 um) is not a real floor: the simulation leaves
  out pixel response non-uniformity, lens aberration across 9 px, defocus asymmetry and line
  curvature. The budget therefore adds an ASSUMED floor of 0.03 px per line. The desk test measures
  the real floor.

## 6. Thinnest and thickest layer
```
tails clear (S >= 2.5 FWHM)                      D_min = 54 um at FWHM 16 um
two peaks visible (S >= 1.5 FWHM)                D_min = 32 um at FWHM 16 um
Sparrow-like limit, model fit only (S >= 1.0 FWHM) D_min = 21 um at FWHM 16 um
Field across the lines 4.80 mm: D_max (both lines inside half the field) = 3.14 mm
```
- With the laser, the reading is clean down to about 54 um (interference bias 0.41 um at 50 um). It
  is biased by 1.9 um at 40 um.
- The LED and slit has no interference, so it reads down to about 32 um at the same line width, or
  further with a model fit.
- A thinner line extends both limits. The f 75 mm cylinder gives a FWHM of 12.3 um but only
  +-0.54 mm of focus depth.
- The top of the range, about 3 mm, is far above any single layer. The gauge can read a whole stack
  down to the substrate, provided the deeper lines are bright enough.

## 7. Tilt and surface slope
A 2D ray trace with the camera fixed on the nominal reflected direction gives the error in D for a
70 um layer (script section 7):
```
angle (deg)                     0.05     0.10     0.50     1.00
whole film, specular electrode  0.151   0.302   1.511   3.023
whole film, diffuse electrode   0.091   0.181   0.912   1.838
top surface only, specular      0.022   0.044   0.223   0.456
top surface only, diffuse       0.049   0.098   0.496   1.009
electrode only, specular        0.173   0.347   1.755   3.565
```
- **Whole-film tilt** is first order. The reflected beams turn by twice the tilt, and the camera then
  measures their spacing slightly off square. On the machine, the chuck's tilt against the head is
  fixed, so it calibrates out. On the desk, every sample must sit flat on the same stage as the
  calibration sample. The chuck note in the sensors lead's file gives a substrate slope of about
  1e-3 rad (0.057 deg), worth 0.173 um with a specular electrode and 0.104 um with a diffuse one.
- **Capture.** The lens aperture (10.4 mm at 75 mm) keeps the 2.9 mm beam inside it for a film tilt
  up to +-1.43 deg.
- **Top-surface slope** (spin ripple, or a wedge across the 95.6 um between entry and exit) gives
  0.044 to 0.098 um per 0.1 deg.
- **Electrode slope under a specular reflection** is the largest term: 3.6 um per degree. A wavy but
  smooth CNT layer would show it as scatter between spots. A rough, diffuse electrode does not
  (section 2).

## 8. Error budget
One frame of a 70 um layer, 1 sigma (script section 8). Two calibration routes:
```
Route 1: calibrate on slab N1 of the same resin, D = Dref S / S_N1
  Line fit with laser speckle, 5:1 (section 5)                   0.216 um  (repeat)
  Unmodelled fit floor 0.03 px per line                          0.333 um  (repeat)
  Top slope 0.10 deg, bottom flat (ray trace)                    0.044 um  (repeat)
  Height 0.10 mm against calibration (axis 0.067 mm, scale 0.089 %)   0.063 um  (bias)
  Film tilt 0.10 deg against calibration (ray trace)             0.302 um  (bias)
  Index drift 5 K x -1e-04/K                                     0.035 um  (bias)
  Slab thickness 1000 +- 2 um                                    0.140 um  (bias)
  Slab against spun film, index 0.003 (cure state)               0.209 um  (bias)
  Scale across the field for the slab's 127 px (0.1 %)           0.070 um  (bias)
  Repeatability (RSS of repeat terms): 0.40 um
  Accuracy (RSS of all terms):         0.57 um
Route 2: calibrate on glass, n from elsewhere (refractometer)
  ...the same first six terms...
  Scale from one glass slip 0.60 %                               0.423 um  (bias)
  Laser angle 0.5 deg after glass calibration                    0.018 um  (bias)
  Index 0.004                                                    0.279 um  (bias)
  Repeatability (RSS of repeat terms): 0.40 um
  Accuracy (RSS of all terms):         0.72 um
```
- **Route 1 is the plan.** A slab of the same resin, cured over an electrode, is the reference:
  D = Dref x S / S_N1. Scale, angle and index all cancel. What is left is the slab's thickness, how
  far the slab's index is from a spun film's (cure dose, oxygen inhibition; 0.003 ASSUMED), and the
  scale across the 127 px the slab's lines span (0.1 % ASSUMED).
- **Route 2** needs the index from elsewhere. Its scale term assumes one #1.5H cover glass slip
  measured with the micrometer to 1 um (0.59 %), and the glass index at 635 nm. That index is 1.5209,
  from a Cauchy fit through Schott's nd 1.5231 and ne 1.5255, with Schott's +-0.0015 on ne. A stage
  micrometer (Thorlabs R1L3S2P, $202.10, line spacing +-1 um) would cut the scale term; it is OPEN.
- **Height.** A height change dz moves the lines by 1.66 dz in the object plane and changes the
  camera distance by -0.670 dz. The lens is not telecentric, so that changes the scale. The line
  shift is also the cure: setting the top line on a marked pixel column to +-2 px sets the height to
  +-7.2 um. Every sample is set this way, which also puts its top surface in the laser waist.
- **Thermal.** The gantry-to-chuck thermal loop (about 9 um/K for a height scan, sensors lead's
  estimate) does not appear.
- **Averaging.** N frames at different spots divide the repeat terms by sqrt(N). Frames at one spot
  do not divide the speckle term.

## 9. Measuring n
Route 1 does not need n. Route 2 and the wet layer do, and the script's section 9 compares the ways:
```
(a) Gauge calibrated on glass, then a slab of reference thickness Dref (n from S):
    Dref   1000 +- 2 um -> dn = 0.0020
    Dref   1000 +- 5 um -> dn = 0.0050
(b) Same film spot and same glass slip on two blocks, each calibrated on the glass.
    I 30/60, 1 mm slab, sigma S 0.3 um, sigma laser I 0.05 deg: dn = 0.0144
```
- **Method (a)** uses the same slab N1 as route 1, read with the glass calibration.
- **Method (b), two angles, is too weak** (dn 0.013 to 0.014) and is dropped.
- **Slab thickness.** Measure N1 with the micrometer across two glass slides: slide + slab + cover
  slide, minus the two slides, read at the same spot. Cast the slab over most of the slide, so the
  slide spreads the ratchet force. A stylus profilometer at the slab's edge step is better, if one
  can be used.
  - Why the slides: Arkema's TDS gives cured CN9018 alone a Young's modulus of 1 MPa (TDS dated
    2026-12-13), so a bare micrometer anvil on the film is not trusted.
  - Compression of 0.3 to 0.5 % would cost dn 0.0030 to 0.0050. A thin, wide slab is confined and
    far stiffer than a free block, so the real compression should be much smaller. Check it: read
    the stack at the ratchet and again at a light touch, and use the difference as the uncertainty.
- **Refractometer.** If a lab refractometer (Abbe type) can be borrowed, measure the liquid and a
  cured film at 589 nm and correct to 635 nm by the dispersion. For D 263 glass that correction is
  -0.0022 (1.5231 to 1.5209). Where to borrow one is OPEN.
- **Data sheets.** None of the published sheets gives the index.
  - Arkema's CN9018 TDS (2026-12-13) lists no refractive index. Its sister oligomers CN9021 and
    CN9030 list 1.455 and 1.483 (search snippets only).
  - The Sartomer SR238 (HDDA) TDS lists none. Sigma-Aldrich 246816 gives HDDA n20/D 1.456.
  - Cured values are higher by about 0.01 to 0.04 (Aloui et al. 2018).
  - So 1.47 for the cured film is a plausible guess, not a number.
- **Temperature.** The index drifts with temperature by about -1e-4 per K (ASSUMED, typical for
  acrylates), which is 0.035 um over 5 K.

## 10. On the head, or not
The sensor zone (head lead, 2026-11-28): optics inside r 87.7 and at or above P+28.8, which is at
least 57.1 mm above the film. Script section 11:
```
f 25 mm: U >= 112 mm, M = 0.29 (10.5 um/px, S = 5.1 px); lens 93 mm and laser lens 89 mm to either side of the spot: span >= 182 mm
f 35 mm: U >= 112 mm, M = 0.45 (6.6 um/px, S = 8.1 px); lens 93 mm and laser lens 89 mm to either side of the spot: span >= 182 mm
The span is over the zone's 175.4 mm diameter even with the spot under the head axis.
```
- At 56 deg the two arms span at least 182 mm, more than the zone's 175.4 mm diameter. With the spot
  under the axis, both beams would also cross the band below P+28.8 inside r 74, where the legs, ring
  and mask are. As drawn, it does not go on the head.
- Ways forward, all for the head lead and none decided:
  - Folding mirrors, so that the arms rise steeply inside the zone and turn to 56 deg near the film.
  - A spot outside the head's footprint, on an arm (an envelope change, back to the head lead and the
    storage lead).
  - A fixed gauge at the spin coater, looking at the chuck from outside the bowl rim, with the chuck
    turning the substrate under it. The rim and lid geometry would decide; that is the spin coater
    lead's.
- Because the reading is absolute, it does not need the gantry's height repeatability. It needs the
  film within about +-0.5 mm of the laser waist (Rayleigh range +-0.96 mm), and the camera's depth of
  field; the top line's image position gives the height to set.
- Until one of these is agreed, the gauge is a bench instrument. On a go, the size, the working
  distance and the cable (one USB 2.0 for the camera, plus 5 V for the laser) go to the head lead for
  #295.

## 11. Desk prototype
### Fixture (drawn, not printed)
`tools/build_thickness_gauge_fixture.py` (#558) draws the fixture and checks it. It reads every optical number from
`tools/thickness_gauge_calc.py`. The files are in `CAD/21_thickness_gauge/`: the model and the assembly
(`21-00_Thickness_gauge_fixture_v01`), the check report (`_checks.txt`) and one STEP per printed part (21-11 to
21-29).

**Nothing is printed, and every print file is marked `not-for-print`.** No part is on hand. The report lists each size
with its source: a maker's drawing, a measurement in a maker's model, or ASSUMED. The two Commonlands parts (lens and
holder) are ASSUMED, because their drawings could not be read. Measure the parts, correct the `Buy` table in the
generator, run it again, and only then print, in black PETG on the Bambu P1S (256 mm bed).

It is not one block. The laser module stands behind the lens and the polarizer, so the laser arm ends about 191 mm
from the spot. The assembled fixture is about 300 mm long, and the laser arm must move by itself. The largest print is
the base, 198 x 102 mm. The split fixes the camera arm's angle by pin holes 35.8 mm apart: 0.1 mm of hole error is
0.16 deg. That error stays the same, and the calibration removes it (section 1).
- **Base.** Two posts carry the tilt pins at the height of the film, in line with the laser line. Two walls hold the
  camera arm on four 4 mm dowel pins and four M4 screws. Two more walls stand beside the laser arm.
- **Laser arm.** Everything loads from the rear. From the spot outward:
  - The beam bore, then the cylindrical lens in its smooth 25.4 mm mount, flat side toward the spot. Its cylinder axis
    is set by eye to two grooves along the laser line. No mark for that axis is published.
  - Shims of 0.5, 0.5 and 1.0 mm, split before and behind the lens, under a printed ring with three M2 screws. They
    move the waist by +-1 mm. The lens's focal length can be +-1 mm off, and red light focuses 0.33 mm farther, so at
    most 0.33 mm is left, against a Rayleigh range of +-0.96 mm.
  - The polarizer film, taped at its edges, in a wheel that turns by hand in a notch on top. Its flat rear face has
    marks every 5 deg, and a thin flat lip beside it has a 10-part vernier, so one step is 0.5 deg. Direct marks every
    0.5 deg would be 0.22 mm apart, too fine to print. Take a reading as good to about 0.5 deg until a printed wheel
    is checked.
  - The tail, with the laser in it. A collar with marks every 10 deg clamps on the laser's body and turns with it.
    Turning the laser sets the power. The laser can point up to 5 mrad off its body (Thorlabs drawing), so turning it
    also moves the line, by up to 0.5 mm. Set the power before the height mark. The three small lock screws on the
    wheel, the laser and the collar are finger-tight only: they push against their own inserts.
- **Tilt.** The laser arm turns +-2 deg on its two pins. One M4 screw through the arm stands on a dowel pin in the
  base and gives 0.57 deg per turn. The arm's weight keeps it down. One M4 screw in a slot locks the arm. It is on the
  side where tightening presses the arm down onto the tilt screw, so the angle stays. **After any change of the tilt,
  or after the camera arm has been out, calibrate again** (section 1).
- **Camera arm.** A closed tube at 56 deg. The board (four M2 screws on 28 mm centers) sits on a sled. A spacer of 12,
  16, 20 or 24 mm goes between the board and the lens holder, with M2 inserts at both ends. The height that fits
  depends on where the lens's barrel ends, which no document read gives. On the assumed 12 mm, the 20 mm spacer leaves
  5.5 mm of thread in the holder. The sensor's long side is along the laser line. A cap closes the tube behind the
  camera.
- **Focus.** An M4 screw through the cap moves the sled +-4 mm along the camera's axis, against a spring. One turn is
  0.7 mm, and the cap has marks every 1/8 turn (0.09 mm). **Clockwise pulls the camera away from the sample.
  Counterclockwise lets the spring push it toward the sample.** The wrong way can lose both lines. An M4 clamp screw
  from above locks it. Focus with the cap on and the clamp loose, watching the picture, and end with a clockwise turn.
  Then tighten the clamp and look again. By design the clamp does not move the sled along the axis, but no print has
  shown it.
- **Aim of the lens.** Its axis is drawn through the spot. Errors in the prints and the parts, nearly all assumed, can
  put the lines off the axis by about +-0.9 mm as a root sum of squares, and +-2.3 mm at the worst. The lens's axis
  alone is +-0.7 and +-1.7. That is more than the 0.5 mm wanted, so center the lines with the stage height, which
  moves them 1.66 mm per mm, and only then focus. The stage reaches 1.5 mm of line shift one way and 2.7 mm the other
  (1.0 with the slab N1), so not every worst case. This has a price: the film also moves 1.79 mm along the beam per
  mm, off the waist. At +-0.9 mm the line gets 1.4 times as wide. Keep the line under twice its sharp width, which is
  about 0.9 mm of stage height either way from the waist. If centering needs more, move the waist with the shims, as
  far as the lens's own focal length has left them range. Or take the lens spacer off, turn it by 180 deg and try
  again: that may reverse its share of the tilt. The middle of the picture is not exactly the lens's axis: a sensor
  0.15 mm off behind the lens puts them 0.30 mm apart on the film.
- **Stage.** Three M4 screws with springs under the stage, reached from above, outside the arms. From the nominal
  height the stage goes 0.9 mm up and 1.6 mm down, so the 1 mm slab N1 on its slide also reaches the film height.
  Slides go in from either end, with the end gate off. Two slides with a 5 mm gap carry a cover glass, and nothing
  touches the glass under the spot. The light that passes it ends in a black well. The guides have marks every 2 mm
  for the spot series.
- **Hood and end gates.** The hood lifts off for access to the spot. A gate at each end of the stage stands in a
  groove. Lift it 3 mm and slide it outward to load a slide. With the hood, both gates and the camera cap on, no
  straight ray from the laser line gets out, in any direction and at any tilt or stage height checked (rays about 1
  deg apart; a narrower gap could be missed).
- **Laser safety.** Class 3R. **Laser off before the hood, a gate or the camera cap comes off.** The arms point 34 deg
  up, so the camera arm without its cap would send the reflected beam up and out. Keep the fixture below eye level.
- **Order of assembly.** Springs and stage on the base, and the tilt screw's dowel pin in its groove with a drop of
  glue. Lens, shims, clamp ring, polarizer wheel, tail and laser into the laser arm, then the arm between its walls
  and the two tilt pins from outside. The camera arm with its pins and screws. Spacer, holder and lens on the board,
  the board on the sled, the sled into the tube from the rear, then the sled clamp. The focus spring, the cap with its
  two screws, and the focus screw. The stage screws. The hood and the end gates last.
- **From the owner's kits** (the kits' lengths are not listed, so check them): M4 socket heads, 9 x 12 mm, 1 x 10, 3 x
  25 and 2 x 30, plus 2 washers; M2 socket heads, 2 x 4 mm, 11 x 6, 3 x 8, 1 x 10 and 1 x 12, plus 4 washers; 15 M4
  and 18 M2 heat-set inserts; seven 4 x 12 dowel pins; four springs 0.7 x 7 x 25. There are no M3 screws. The lens
  holder's own screw holes are not known: drill them to 2.2 mm if they are smaller. The camera board's two lens seat
  holes are not published either. Do not drill the board: if M2 does not fit there, change the spacer.

### Parts list (prices read 2026-12-17)
| # | Status | Item | Vendor and part | Price | Note |
|---|---|---|---|---|---|
| 1 | CHOSEN | Camera, OV9281 mono global shutter, USB UVC | inno-maker.com U20CAM-9281M | $32.99 | Same as the head camera; stock lens (2.8 mm) unused |
| 2 | CHOSEN | Lens, 25 mm F/2.4, no filter, M12 | Commonlands CIL251-F2.4-M12ANIR | $39.00 | 47 in US stock; flange distance not published |
| 3 | CHOSEN | M12 holder, 18 mm spacing, 12 mm tall | Commonlands CLA019-LCP | $4.50 | Printed spacer below it |
| 4 | CHOSEN | Laser, 635 nm, 1.2 mW, collimated 2.9 mm, class 3R | Thorlabs CPS635R | $114.39 | Needs 4.9 to 5.2 V |
| 5 | CHOSEN | Power cable for CPS modules | Thorlabs CPSA | $44.94 | |
| 6 | OPEN | 5 V supply | Thorlabs DS5 | $25.21 | Skip if a regulated 5.0 V bench supply is on hand |
| 7 | CHOSEN | Cylindrical lens f 100 mm, 1 in, mounted, AR 350 to 700 nm | Thorlabs LJ1567RM-A | $128.37 | |
| 8 | CHOSEN | Linear polarizer film, 25 mm square, 9000:1 | Edmund Optics #29-479 (XP42-18) | $21.25 | |
| 9 | CHOSEN | Cover glass #1.5H, 170 +- 5 um, D 263 M, n 1.523 at 589.3 nm, pack of 200 | Thorlabs CG15CH2 | $35.52 | Calibration |
| 10 | CHOSEN | Cover glass #0, 85 to 115 um, pack of 200 | Thorlabs CG00C2 | $34.89 | Second thickness for the accuracy check |
| 11 | OPEN | Stage micrometer, 1 mm in 10 um divisions | Thorlabs R1L3S2P | $202.10 | Only if G1 fails on scale |
| 12 | OPEN | Ultra-thin window, 0.10 +- 0.01 mm, nd 1.504, 20 x 20 mm | Edmund Optics #20-200 (AS 87 eco) | $36.50 | Third thickness, if wanted |
| 13 | OPEN | Clear polyester film 0.003 in +- 0.0003, 40 in x 10 ft roll | McMaster-Carr 8567K32 | not shown | No price was shown; PET is birefringent (Open items), so glass is preferred |
| 14 | OPEN | Fallback light: 25 um x 3 mm air slit | Edmund Optics #58-541 | $158.00 | Only if speckle fails (procedure, decision rules) |
| 15 | OPEN | Fallback light: 625 nm mounted LED and driver | Thorlabs M625L4 + LEDD1B | $254.08 + $380.04 | Same condition; driver supply not included |
| 16 | OPEN | Fallback light: slit projection lens f 100 mm | Thorlabs LA1509-A | $38.64 | Same condition |
| 17 | ASSUMED | Outside micrometer, glass slides, Kapton tape, black PETG, screws, inserts, pins, springs | on hand | $0 | As in the HG-C1050 plan and the owner's kits |

CHOSEN total: $455.85 (lines 1 to 5 and 7 to 10). With the DS5: $481.06.

Not bought from: Amazon or AliExpress. For comparison, the #235 budget for a confocal probe is $1k
to $5k.

## 12. Desk test procedure
No gantry, no Mega, no serial port to the machine. The camera talks only to a laptop over USB.
Software: Python with OpenCV (UVC capture, manual exposure), numpy and scipy, running section 5's
fit. Writing that capture-and-fit script is an open item (below).

### Samples
- **S1, S2, S3** as in the HG-C1050 top-surface plan (sensors lead):
  - S1: one cured layer of about 70 um on bare glass.
  - S2: one cured layer over a CNT electrode, with part of the electrode left bare.
  - S3: 3 or 4 cured layers on bare glass.
- **S4:** two cured layers, each over its own electrode. This checks the deeper line at about 2 S.
- **C1:** one #1.5H cover glass slip. Micrometer: 5 readings at the measuring spot, marked with a
  pen dot outside the line.
- **C2:** one #0 cover glass slip, measured the same way.
- **N1:** a cured slab of about 1 mm of the same resin over an electrode, cast over most of a glass
  slide. The route 1 reference and the index sample (section 9).
- **W1:** a wet, uncured film of the resin on a slide, made just before step 13.
- **Reference thickness for S2:** a stylus profilometer at the film's edge step, if one can be used.
  Otherwise use the micrometer across two glass slides, as for N1. Record which.
- All film samples are on 1 mm slides of one batch; the slips lie across the slide gap (section 11).

### Steps
1. **Laser safety.** Class 3R. Beam below eye level, black stage, the laser off when changing samples.
2. **Assemble.** Put a white card on the stage and set the height so that the laser line on the card
   is thinnest in the camera image. Rotate the camera so that the line runs along the sensor's long
   side.
3. **Camera settings and linearity.** 1280 x 800 YUY2, manual exposure, gain at its minimum, gamma
   neutral, sharpness 0. Log every UVC control. On C1, step the exposure over 4 values that keep the
   brighter line unsaturated and check that the line peaks scale with exposure within 5 %. Keep the
   settings fixed for each series.
4. **Warm-up.** Laser on for 15 minutes before any reading.
5. **Brewster and balance, on S2.** Polarizer at p. Tilt the laser arm to the minimum of the top line
   and lock it. Then turn the polarizer toward s until the top line is 1 to 3 times the electrode
   line. Turn the laser body until the brighter line peaks at 70 to 90 % of full scale. Record both
   angles, the exposure and the line ratio. Do not touch the tilt again in this session.
6. **Height mark.** On S2, mark the top line's pixel column. Before every series below, turn the
   three stage screws together until the top line sits on that column within +-2 px, and check
   that the line FWHM matches the S2 value within 10 %.
7. **Glass calibration (route 2 and the instrument check).** C1 across the slide gap, line on the dot.
   Take 20 frames and fit each. The scale K = S_true / S_px, with S_true from the micrometer and
   n 1.5209. Lift and replace C1 5 times, 20 frames each, and record K's scatter.
8. **Check on C2.** Read its thickness with K, 5 placements of 20 frames, and compare with the
   micrometer.
9. **Slab N1 (route 1 and the index).** Set its height by the mark. Read S_N1 at 3 spots, 20 frames
   each. With the micrometer thickness: K1 = Dref / S_N1 for route 1, and n from the glass scale
   (section 9 (a)).
10. **S2, the real case.** Line on the film over the electrode.
    - Note whether the electrode line is sharp (specular) or speckled (diffuse).
    - 20 frames without touching anything (static repeatability, photon noise and floor only);
    - 10 placements at the same marked spot, 5 frames each (speckle and placement);
    - 5 spots 2 mm apart, 5 frames each (layer variation);
    - focus sweep: stage +0.2 and -0.2 mm from the mark, 20 frames each; S must not change by more
      than 0.3 um. Repeat the sweep on N1.
    - Read D both ways: route 1 (K1) and route 2 (K and n).
11. **S4.** Record the positions of the second and third lines, and confirm that the nearest electrode
    line reads one layer.
12. **S1 and S3, no electrode.** Record what the gauge finds: the resin-to-glass line, nothing, or the
    slide's bottom. Check that the window rule of section 2 reports `norange` instead of a wrong layer.
13. **W1, no cure.**
    - Leave the line on one spot of W1 for 10 minutes at the step 5 power, then at full power for
      10 minutes on a second spot.
    - Touch-test both spots against an unlit spot with a clean pin. All three must be equally wet.
    - Record S on W1. D needs the liquid's index, if one becomes known.
14. **Thinnest layer.** If the owner can spin a thinner layer (a higher RPM) over an electrode, repeat
    the step 10 placements on it.
15. **Room temperature** at the start and end.

### Record sheet
| Item | Frames | Mean S (px) | Std S (px) | D (um) | Std D (um) | Reference (um) | Notes |
|---|---|---|---|---|---|---|---|
| Brewster tilt, polarizer angle, laser angle, ratio | n/a | | | | | | exposure, UVC controls |
| C1 calibration, placements 1 to 5 | 5 x 20 | | | (K) | | micrometer | |
| C2 check, placements 1 to 5 | 5 x 20 | | | | | micrometer | |
| N1, three spots | 3 x 20 | | | (K1), n = | | micrometer | |
| S2 static | 20 | | | | | | |
| S2 placements | 10 x 5 | | | | | | specular or speckled |
| S2 five spots | 5 x 5 | | | route 1 / route 2 | | profilometer or micrometer | |
| S2 and N1 focus sweep +-0.2 mm | 2 x 20 each | | | | | | |
| S4 lines 1, 2, 3 | 20 | | | | | | |
| S1, S3 | 20 | | | | | | what was found |
| W1 no-cure check | n/a | | | | | | wet / tacky / cured |

### Pass/fail for the go or no-go
| Check | Pass |
|---|---|
| G1 Accuracy on glass | C2 reads its micrometer thickness within +-2.5 um after calibrating on C1 (both slips carry the micrometer's error: 1.16 um 1 sigma expected) |
| G2 Repeatability | On S2, the placement std of D is at most 1.0 um, and the static std at most 0.5 um |
| G3 Electrode line | On S2, after step 5, the electrode line reaches 50 % of full scale at an exposure of 10 ms or less, with the top line unsaturated |
| G4 Agreement on the film | S2's route 1 mean D is within (2 um + the reference's own uncertainty) of the profilometer or micrometer |
| G5 Thinnest layer | The thinnest layer measured reads cleanly at 60 um or less, covering the 70 +- 10 window |
| G6 No electrode | S1 and S3 never give a reading inside the 0.5 to 1.5 times nominal window that is not their true thickness |
| G7 No cure | W1 shows no cure at either spot |
| G8 Index | N1 gives n with an uncertainty of 0.005 or better |
| G9 Focus | The S2 and N1 focus sweeps change S by 0.3 um or less |

- **Go:** G1, G2, G3, G6, G7 and G9 pass. The gauge is then a #235 candidate, with G4, G5 and G8
  telling how good it is. The next step is the mount question (section 10).
- **No-go:** G3 fails, meaning the CNT electrode under cured resin gives no usable line even at
  Brewster's angle. That ends this method, since nothing else can supply the second line.
- **No-go:** G7 fails. Change to a longer wavelength before anything else.
- **Fallback:** G2's placement std fails on S2 while C1's placement scatter (in um) passes, and the
  S2 electrode line is speckled. That is speckle. Try the LED and slit (parts 14 to 16) before
  deciding.
- **Against the other #235 options:**
  - The HG-C1050 test decides whether triangulation reads the top surface at all. Even if it does,
    triangulation needs a differential scan and carries the about 9 um/K thermal loop.
  - A confocal probe costs $1k to $5k and has its own minimum thickness.
  - This gauge is absolute and costs about $456, but it needs a reference of the same resin and an
    electrode.
  - The comparison and the recommendation go on #235 with the desk results.

## Open items
- The cured index of CN9018 7.5 % HDDA, and how far a 1 mm slab's index is from a spun film's: the
  desk test (N1) or a borrowed refractometer.
- The capture-and-fit script for the desk test (UVC capture with logged controls, section 5's fit,
  the window rule): a follow-up, not in this PR.
- The fixture is drawn (`tools/build_thickness_gauge_fixture.py`, #558), not printed. Measure the real parts first, above
  all the Commonlands lens and holder, the camera board's corner holes (2.1 mm in the maker's manual, 3.0 mm in its
  model) and its two lens seat holes (not published), the USB plug and the owner's M2 inserts. Then correct the generator's `Buy` table and rerun it.
- The CIL251's flange distance and the spacer height: found at the bench.
- Whether the lab's laser rules need anything for a class 3R module.
- The mount (head, arm or spin coater): head lead and spin coater lead, after a go.
- #551's citation of US 7148448 is wrong (that patent is laser shock peening). Correct it on the
  issue.
- PET as a calibration sample: biaxially oriented PET sees different indices for s and p light
  (n about 1.64 in plane and 1.49 through the thickness, ASSUMED typical values), which would give
  two electrode lines (script section 10). Use glass, or s light only.
