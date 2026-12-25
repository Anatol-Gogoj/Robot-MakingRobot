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
  a chuck datum moves both lines together and leaves S alone when both are mirror reflections. With a
  speckled electrode line, height enters through the camera lens (section 8). The top line's position
  in the image measures the height to +-7.2 um, so every sample can be set to the same height.
- At Brewster's angle the film's top surface reflects almost no p-polarized light. Turning a
  polarizer a few degrees toward s brings the top line up to match any electrode line, so a dim CNT
  electrode is not a dead end.
- Paper result for one frame of a 70 um layer, calibrated on a slab of the same resin: repeatability
  0.40 um and accuracy 0.70 um (1 sigma). Both are under the 1 um target, but they rest on ASSUMED
  inputs that the desk test must measure. The largest are the fit floor, the lens axis and focus
  error with a speckled electrode, the film tilt against the
  calibration, the slab-to-film index difference and the electrode's reflectance.
- Desk set: one innomaker U20CAM-9281M camera (the head camera's model), a 25 mm M12 lens with no
  IR-cut filter, a Thorlabs CPS635R laser with a 100 mm cylindrical lens, a polarizer film and cover
  glass. The parts marked CHOSEN cost $455.85 (read 2026-12-17). The fixture is
  3D-printed; it is drawn, not made yet (section 11).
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

A camera that looks back along the reflected beams images the top surface. With a specular electrode
it sees two lines whose spacing in its object plane is S, whatever its focus, because both beams are
parallel to its axis.
The two lines do not blur alike, though. The top line keeps the laser beam's own small aperture
(NA 0.0145), while a diffuse electrode line fills the lens aperture (NA 0.0694), so it blurs faster
out of focus. Its center moves too, when it is off the lens axis and out of focus at the same time.
Under a thick film its light also seems to come from nearer to the lens. Section 8 has both effects.
The desk test aligns the lens for the first, corrects the second, and checks with a focus sweep.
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
sensor (read on Google Patents, 2026-12-17). The effect of surface ripple is computed in section 7.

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

**Slab N1 with a speckled electrode needs another fit.** At perfect focus its electrode line is blurred
to about 105 um (17 px), because its light seems to come from 0.76 mm nearer (section 8), and a single
column holds little but speckle. The capture script finds such a line by its width. It averages the
picture along the top line and fits the two lines separately in that profile. The electrode line gets its
own width and window, with the shape of a line seen through a round aperture out of focus. Nine
stretches of the line, fitted one by one, give the scatter. The selftest checks it on synthetic speckled
pictures from -0.2 to +0.33 mm of focus error, the worst case of the focus sweep (0.20 mm left by step 6
and 0.13 mm from the stage). It reads every frame. One frame scatters by 0.02 to 0.05 px, and the mean
is right within 0.02 px. The fit above lost every frame at +0.2 mm and scattered by up to 0.8 px elsewhere.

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
  Speckled line 0.10 mm off axis, 0.20 mm off focus              0.349 um  (bias)
  Height 0.02 mm from the mark, with those two offsets           0.139 um  (bias)
  Film tilt 0.10 deg against calibration (ray trace)             0.302 um  (bias)
  Index drift 5 K x -1e-04/K                                     0.035 um  (bias)
  Slab thickness 1000 +- 2 um                                    0.140 um  (bias)
  Slab against spun film, index 0.003 (cure state)               0.209 um  (bias)
  Scale across the field for the slab's 127 px (0.1 %)           0.070 um  (bias)
  Slab's deep electrode line, 10 % of its 0.94 % correction      0.066 um  (bias)
  Slab's line off the axis by 0.71 mm, 0.20 mm off focus         0.174 um  (bias)
  Repeatability (RSS of repeat terms): 0.40 um
  Accuracy (RSS of all terms):         0.70 um
Route 2: calibrate on glass, n from elsewhere (refractometer)
  ...the same first seven terms...
  Scale from one glass slip 0.60 %                               0.423 um  (bias)
  Laser angle 0.5 deg after glass calibration                    0.018 um  (bias)
  Index 0.004                                                    0.279 um  (bias)
  Repeatability (RSS of repeat terms): 0.40 um
  Accuracy (RSS of all terms):         0.81 um
```
- **Route 1 is the plan.** A slab of the same resin, cured over an electrode, is the reference:
  D = Dref x S / S_N1. Scale, angle and index all cancel. The slab's deep electrode line does not
  when it is speckled, and is corrected (below). What is left is the slab's thickness, how
  far the slab's index is from a spun film's (cure dose, oxygen inhibition; 0.003 ASSUMED), and the
  scale across the 127 px the slab's lines span (0.1 % ASSUMED).
- **Route 2** needs the index from elsewhere. Its scale term assumes one #1.5H cover glass slip
  measured with the micrometer to 1 um (0.59 %), and the glass index at 635 nm. That index is 1.5209,
  from a Cauchy fit through Schott's nd 1.5231 and ne 1.5255, with Schott's +-0.0015 on ne. A stage
  micrometer (Thorlabs R1L3S2P, $202.10, line spacing +-1 um) would cut the scale term; it is OPEN.
- **Specular electrode line.** Both beams are parallel to the lens axis, and the sensor sees each where
  it crosses the focus plane. Height and focus do not change S.
- **Speckled electrode line.** It is a source that fills the lens, so out of focus it is scaled about
  the lens axis, and the top line is not. S reads too large by about (y + S)(f + 0.755 D) / U. Here y
  is the top line's distance from the lens axis (positive on the electrode line's side), f is how much
  nearer to the lens than the focus plane the lit spot sits, and U is 75 mm. The term 0.755 D is
  refraction: the light seems to come from 0.755 D nearer than the film's surface. A 3D ray trace of
  a Lambertian electrode agrees (calculated, nothing measured). It has four consequences:
  - **Offset.** 0.5 mm off the axis and 0.3 mm out of focus add 2.6 um to S at 70 um. It vanishes when
    either is zero, so step 6 of the desk test sets both. The budget holds what that step may leave,
    0.10 mm and 0.20 mm (ASSUMED).
  - **Deep electrode.** At y = f = 0, S of the 1 mm slab reads 1.02 % too large, and a 70 um layer
    0.07 %. Uncorrected, route 1 would read 70 um as 69.34 um. The capture script corrects it.
  - **Height.** S changes by (0.67 y + 1.66 f) / U per unit of height: 5.3 um per mm with the two
    offsets of the budget.
  - **Slab off the axis.** Step 6 puts the electrode line of S2 on the lens axis. The slab's then lies
    0.71 mm off it, so a leftover focus error of 0.20 mm changes route 1 by 0.17 um at 70 um.
- **Height.** A height change dz moves the lines by 1.66 dz in the object plane and moves the lit spot
  by -0.670 dz along the camera axis. The line shift is also the cure: setting the top line on a
  marked pixel row to +-2 px sets the height to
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
- **Method (a)** uses the same slab N1 as route 1, read with the glass calibration. With a speckled
  electrode under the slab, n comes out 0.010 too low without section 8's correction. The correction
  leaves 0.0018 (a Lambertian electrode sends more light to one side of the lens), 0.0013 (lens axis
  known to 0.10 mm) and 0.0025 (focus known to 0.20 mm, because the slab's line lies 0.71 mm off the
  axis). The script takes the last two from what step 6 measured.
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
  base and gives 0.57 deg per turn. The arm's weight keeps it down. Start with the lock screw in the middle of its
  slot: the arm is then at 56 deg as drawn. From there the screw may turn 3.5 turns either way. The slot lets it go a
  little farther, but that was not checked. The arm has no tilt scale. For the tilt that the script asks for in step
  5, count the turns from the start position, multiply by 0.57 and type degrees. Clockwise is minus: it lifts the arm
  and makes the angle smaller. One M4 screw in a slot locks the arm. It is on the side where tightening presses the
  arm down onto the tilt screw, so the angle stays. **After any change of the tilt, or after the camera arm has been
  out, calibrate again** (section 1).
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
  alone is +-0.7 and +-1.7. The desk test needs 0.10 mm or less (step 6 of section 12), and no print holds that. So
  center the electrode line with the stage height, which moves it 1.66 mm per mm, and only then focus. The stage
  reaches 1.5 mm of line shift one way and 2.7 mm the other (1.0 with the slab N1), so not every worst case. This has
  a price: the film also moves 1.79 mm along the beam per mm, off the waist. At +-0.9 mm the line gets 1.4 times as
  wide. Keep the line under twice its sharp width, which is about 0.9 mm of stage height either way from the waist. If
  centering needs more, move the waist with the shims, as far as the lens's own focal length has left them range. Or
  take the lens spacer off, turn it by 180 deg and try again: that may reverse its share of the tilt. The middle of
  the picture is not exactly the lens's axis: a sensor 0.15 mm off behind the lens puts them 0.30 mm apart on the
  film.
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
Software: `tools/thickness_gauge_capture.py` (issue #557; Python with OpenCV, numpy and scipy). It
saves raw frames without loss, runs section 5's fit on each, writes one CSV per series, and prints
G1 to G9 as PASS, FAIL or NOT RUN. It names each manual step and waits. It never switches the laser
and never opens a serial port. Check it first, without a camera (about a minute):
```
python tools/thickness_gauge_capture.py --selftest
```
Then start a session, in a folder outside the repo and outside OneDrive. N is the gauge camera's
index; 0 is often a laptop's own webcam.
```
python tools/thickness_gauge_capture.py new --session DIR --camera N
```
Every later command takes the same `--session DIR`; `CAP` below is short for
`python tools/thickness_gauge_capture.py`.

| Step | Command | What it does |
|---|---|---|
| 2, 5, 6 | `CAP live --session DIR` | Prints the top line's row, the line width, both peaks, their ratio and D until Ctrl+C. `--show` adds the picture |
| 2 | `CAP run side --session DIR` | Finds which side of the picture is the laser's, and with it which line is the top one |
| 3 | `CAP run linearity --session DIR` | 4 exposures, 5 frames each |
| 5 | `CAP run balance --session DIR` | G3; asks for the angles |
| 6 | `CAP run align --session DIR` | Guides the lens axis and focus alignment, and says which way to turn |
| 6 | `CAP run mark --session DIR` | Sets the height mark. Every later series starts by bringing the top line back onto it |
| 7 | `CAP run glass --session DIR` | K |
| 8 | `CAP run check --session DIR` | G1 |
| 9 | `CAP run slab --session DIR` | K1, n, G8 |
| 10 | `CAP run static`, `placements`, `spots`, `focus-s2`, `focus-n1`, each with `--session DIR` | G2, G4, G9 |
| 11 | `CAP run s4 --session DIR` | The second and third lines |
| 12 | `CAP run s1`, `s3`, each with `--session DIR` | G6 |
| 13 | `CAP run w1 --session DIR` | S on the wet film, then the operator's answers for G7 |
| 14 | `CAP run thin --session DIR` | G5 |
| after | `CAP summary --session DIR` | G1 to G9 and the go or no-go |
| after | `CAP refit --session DIR` | Fits the saved frames again and compares with the live numbers. With `--use` it fits with the present `top` and `roi`, and the summary takes the result |

`CAP set --session DIR NAME=VALUE` corrects an answer (`c1_um=170.8,171.2,170.9`) or a camera
setting (`exposure=-8`).

- **During a series** the script checks the height by the lines, halves the exposure when a line is
  saturated (never in steps 3 and 5), prints one result line per place, and offers to take a place
  without a reading again. The summary lists the places that were taken again and every try of step 5.
- **Sharp or speckled.** The script asks this in step 5. For a speckled line it corrects the deep
  electrode (section 8) and prints D and n with and without the correction. For an unclear one it
  judges G1 to G9 both ways, and a check whose result depends on it is NOT RUN.
- **Stray lines.** A frame reads `norange` when the line ratio is more than a factor of 3 from the
  expected one: about 1.1 on glass, the ratio of step 5 on S2.
- **Lost frames.** The summary lists every series with frames that gave no two good lines. More than
  20 % of them stand against a go.
- **Go** needs more than the six checks. The linearity sweep must have passed, every setting must
  have taken, the alignment of step 6 must be finished (not needed for a sharp electrode line), and
  every series must be on the height mark and newer than the last step 5 and alignment. A step 5 or 6
  that was begun again and broken off counts as not done. Otherwise the summary says NO DECISION YET
  and names each missing item with its step.
- **Windows.** OpenCV 5.0.0 needs two of its backends here (read in its source, not tried on a
  camera). DirectShow hands out YUY2 only as converted color. Media Foundation gives the raw bytes,
  but reports a control's factory default instead of its present value. The script therefore captures
  through Media Foundation and reads the controls back through DirectShow, before and after each
  series. A setting that did not take is printed and stays in the summary. Auto exposure is the
  exception: OpenCV cannot read it back on Windows, and the exposure sweep of step 3 shows whether
  it is off. On Linux, V4L2 does both.
- **Exposure values.** Windows counts log2 of seconds (-7 is 7.8 ms), Linux units of 0.1 ms.
- **What the selftest shows** (synthetic frames, 2 mm of line, 70 um). Without speckle, S comes back
  within 0.01 px in every frame, also with a specular electrode at any interference phase, lines
  turned by up to 5 deg, and line ratios from 1:20 to 20:1. These frames have a black level of 0.
  At a black level of 16 with 2 counts of extra noise the error stays under 0.01 px at 3:1, but
  reached 0.026 to 0.030 px at 20:1 and 1:20. With speckle at 5:1, S scatters by
  0.030 px (0.18 um of S, 0.24 um of D, 1 sigma over 120 frames), the same as the calculator's own
  fit of the same frames.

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
  At least 0.4 mm thick: below that its two lines are too close for the fit of a blurred line (section 5).
- **W1:** a wet, uncured film of the resin on a slide, made just before step 13.
- **Reference thickness for S2:** a stylus profilometer at the film's edge step, if one can be used.
  Otherwise use the micrometer across two glass slides, as for N1. Record which.
- All film samples are on 1 mm slides of one batch; the slips lie across the slide gap (section 11).

### Steps
1. **Laser safety.** Class 3R. Beam below eye level, black stage. The laser is off before the hood, an end
   gate or the camera cap comes off. That includes every change of a sample, and the slides to the next
   spot if a gate is opened for them.
2. **Assemble.** Put a white card on the stage and set the height so that the laser line on the card
   is thinnest in the camera image. Rotate the camera so that the line runs along the sensor's long
   side. Then raise the stage by about 0.2 mm: the line moves toward the laser's side of the picture
   (about 55 px). The top surface's line is always the one nearer that side. A wrong guess would swap
   the two lines.
3. **Camera settings and linearity.** 1280 x 800 YUY2, manual exposure, gain at its minimum, gamma
   neutral, sharpness 0. Log every UVC control. On C1, step the exposure over 4 values that keep the
   brighter line unsaturated and check that the line peaks scale with exposure within 5 %. Use long
   exposures and little laser power (the script's default is 3.9 to 31 ms). Keep the settings fixed
   for each series.
4. **Warm-up.** Laser on for 15 minutes before any reading.
5. **Brewster and balance, on S2.** Polarizer at p. Tilt the laser arm to the minimum of the top line
   and lock it. Then turn the polarizer toward s until the top line is 1 to 3 times the electrode
   line. G3 can pass only at a ratio of 1.8 or less, since the top line may reach 90 % of full scale
   and the electrode line needs 50 %. Turn the laser body until the brighter line peaks at 70 to 90 % of
   full scale. This comes before the height mark, because turning the laser also moves the line, by up
   to 0.5 mm. Record both angles, the exposure and the line ratio. Do not touch the tilt again in this
   session. After any change of the tilt, or after the camera arm has been out, calibrate again: repeat
   this step and all that follow. If the
   electrode line stays below 50 %, the script asks whether this is the best light, balance and focus
   that can be reached (no, as long as step 6 has not set the focus). Every repeat of this step makes
   the height mark and all later series invalid.
6. **Lens axis, focus and height mark, on S2.** The alignment is for a speckled electrode line; with a
   sharp one neither sweep changes S, and it is not needed. Mark three spots on S2, about 2 mm apart,
   and move S2 only when the script asks. Do not use the middle of the picture as the lens axis: a
   sensor 0.15 mm off behind the lens puts the two 0.30 mm apart on the film.
   - **Lens axis.** Turn the camera's focus screw (0.7 mm per turn) a quarter turn each way and watch S.
     The first way is the one that moves the camera toward the sample: counterclockwise on the drawn
     fixture (#558). Loosen the clamp screw of the camera sled before.
     S changes by the electrode line's distance from the lens axis over U: 0.3 mm gives 4 um per mm, or
     1.4 um between the ends. Set the stage height so that this is near zero (0.10 mm or less). A full
     turn would blur the electrode line to 97 um, wider than S. Speckle moves S by about 0.18 um at each
     end, and differently, because the pattern changes over about 0.26 mm of focus (8 lambda F#^2, F# at
     the film 7.2). One spot finds the axis to about 0.055 mm (1 sigma), and the budget holds 0.10. Read
     three spots at both ends and take the mean, which gives 0.03 mm. Their scatter goes into G8's uncertainty.
     The stage move changes the focus by 0.67 mm per mm, so turn the screw back by as much, as the
     script says. Without that, a move of 0.3 mm blurs the two lines of S2 into each other.
   - **Focus.** With the electrode line on the axis, raise and lower the stage by 0.1 mm. S changes by
     1.66 f / U per unit of height. Turn the focus screw until this is 5 um per mm or less.
   - Do both once more. End with a clockwise turn, which on the drawn fixture means going slightly past
     on the counterclockwise side first. Then tighten the clamp and look at the picture again.
   - **Line width.** Centering by the stage takes the film off the laser's waist, so the lines get wider.
     The fit works up to about twice the sharp width (16.4 um, 2.7 px). `live` says WIDE above that. If
     focus does not cure it, move the waist with the lens shims.
   - **Mark.** Mark the top line's pixel row (the lines run along the rows). Before every
   series below, turn the three stage screws together until the top line sits on that row within +-2 px, and check
   that the line FWHM matches the S2 value within 10 %. The slab and the glass slips can be brighter
   than S2: shorten the exposure until neither line is saturated (the script does).
7. **Glass calibration (route 2 and the instrument check).** C1 across the slide gap, line on the dot.
   Take 20 frames and fit each. The scale K = S_true / S_px, with S_true from the micrometer and
   n 1.5209. Lift and replace C1 5 times, 20 frames each, and record K's scatter. The micrometer's
   uncertainty has two parts: the spread of its 5 readings over sqrt(5), and its own error after a
   zero check, which more readings do not reduce.
8. **Check on C2.** Read its thickness with K, 5 placements of 20 frames, and compare with the
   micrometer.
9. **Slab N1 (route 1 and the index).** Set its height by the mark. Read S_N1 at 3 spots, 20 frames
   each. With the micrometer thickness: K1 = Dref / S_N1 for route 1, and n from the glass scale
   (section 9 (a)). Its thickness needs the same two uncertainties as C1's.
10. **S2, the real case.** Line on the film over the electrode.
    - Note whether the electrode line is sharp (specular) or speckled (diffuse).
    - 20 frames without touching anything (static repeatability, photon noise and floor only);
    - 10 placements at the same marked spot, 5 frames each (speckle and placement);
    - 5 spots 2 mm apart, 5 frames each (layer variation);
    - focus sweep: at the mark and at +0.2 and -0.2 mm from it, the same 5 marked spots each time,
      4 frames per spot. Fit S against the height measured by the lines, spot by spot. The mean slope
      times 0.02 mm is G9's number. A lift moves the line along the film, so each height sees new
      speckle: one spot scatters by about 0.18 um of S. Much more than that means an uneven film or
      strong speckle, not focus alone. Repeat the sweep on N1, one spot, 20 frames per height.
    - Read D both ways: route 1 (K1) and route 2 (K and n). Route 2 is a second opinion only with n
      from a refractometer. With n from N1 it repeats route 1's number exactly.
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
| G3 Electrode line | On S2, on the mark's frames of step 6 (same light as step 5, focus set), the electrode line one layer down reaches 50 % of full scale at an exposure of 10 ms or less, with the top line unsaturated (at most 2 % of its columns). A saturated electrode line gives no result: turn the laser down. A miss counts as a fail only at the best light, balance and focus that can be reached |
| G4 Agreement on the film | S2's route 1 mean D is within (2 um + the reference's own uncertainty) of the profilometer or micrometer |
| G5 Thinnest layer | The thinnest layer measured reads cleanly at 60 um or less, covering the 70 +- 10 window |
| G6 No electrode | S1 and S3 never give a reading inside the 0.5 to 1.5 times nominal window that is more than (2 um + the reference's own uncertainty) from their true thickness. Both must show an unsaturated top line in at least half of the frames |
| G7 No cure | W1 shows no cure at either spot |
| G8 Index | N1 gives n with an uncertainty of 0.005 or better. It holds N1's thickness, the glass scale K, the scatter of S_N1 and, for a speckled electrode, what section 9's correction leaves, in quadrature |
| G9 Focus | In the focus sweeps, the slope of S over the height times 0.02 mm is at most 0.3 um. On N1 with a speckled electrode, the slope calculated for a good gauge (about -23 um per mm) is taken off first |

**Changed on 2026-12-23, before any measurement:**
- **G3:** "unsaturated" means the top line only, and a stuck pixel does not count. It is read after the
  focus is set, since a line out of focus is dimmer. G3's fail ends the method, so a poor light setting
  must not cause it. Every try is listed in the summary.
- **G6:** the reference's own uncertainty is allowed, as in G4. A dark sample no longer passes.
- **G8:** the first version held only the slab's thickness. The other errors are as large.
- **G9** is weaker than before. It asked that S change by 0.3 um or less over +-0.2 mm. A perfect gauge
  fails that with a speckled electrode line: S changes by 0.5 to 0.7 um with the top line on the lens
  axis, and by up to 2.5 um with it 1 mm off. The mark holds the height to +-7.2 um, so the change is
  now judged for 0.02 mm, about three times that. On N1 a good gauge has a slope of its own, because
  the slab's electrode line is deep and 0.71 mm off the lens axis; only the rest is judged.
- **Go** also needs the linearity sweep, the settings, the alignment and the height mark (above).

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
- The capture-and-fit script (`tools/thickness_gauge_capture.py`, #557) has never seen a camera. Its
  selftest passes on synthetic frames. The first session with the real camera checks whether the
  camera delivers raw YUY2, obeys its settings and reports them back (steps 2 and 3).
- The fixture is drawn (`tools/build_thickness_gauge_fixture.py`, #558), not printed. Measure the real
  parts first, above all the Commonlands lens and holder, the camera board's corner holes (2.1 mm in
  the maker's manual, 3.0 mm in its model) and its two lens seat holes (not published), the USB plug
  and the owner's M2 inserts. Then correct the generator's `Buy` table and rerun it.
- The CIL251's flange distance and the spacer height: found at the bench.
- Whether the lab's laser rules need anything for a class 3R module.
- The mount (head, arm or spin coater): head lead and spin coater lead, after a go.
- PET as a calibration sample: biaxially oriented PET sees different indices for s and p light
  (n about 1.64 in plane and 1.49 through the thickness, ASSUMED typical values), which would give
  two electrode lines (script section 10). Use glass, or s light only.
