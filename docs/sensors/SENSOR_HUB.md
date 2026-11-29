# Sensor hub: hardware, protocol v1 and Run Log contract

Status: contract for issue #234 (ADR-0027), 2026-11-28. Nothing here is built yet. The hub
firmware, the UI work and the bridge work build against this file; a change to a key, unit,
resolution, command, range, ADC channel, Run Log field or threshold changes this file first.

The rule (ADR-0027):
- **Mega:** only the signals the firmware must act on in real time: endstops, interlocks, the
  motor-power sense, anything that gates a move. Unchanged.
- **Sensor hub:** every sensor that is logged or checked by the host: UV irradiance,
  temperatures, humidity, electrode resistance, and a thickness sensor whose reading is
  available on analog or plain serial.
- **Host** (the Pi, once #91 is in service): instruments that need vendor software or high
  bandwidth (cameras, a confocal controller with only USB or Ethernet). Parked until #91.

## Owner decisions (2026-11-28)
1. Logged sensors connect to a USB sensor hub, not the Mega and not the Pi's GPIO.
2. Host-side instruments with vendor software (a confocal controller on USB/Ethernet, the #240
   camera) wait for the Pi panel (#91). `rmr_bridge.py` does not run on the bench laptop in the
   meantime.
3. The cure LED wavelength is not known; it is measured with the Y2 spectrometer before the
   #236 sensor is bought.
4. #235 thickness sensor budget: $1k to $5k.

## Hub hardware
- Raspberry Pi Pico-class board (RP2040 or RP2350), USB CDC to the host, powered by its USB
  (5 V). Sensors run from its 3V3, with a budget of 150 mA total for all sensors.
The control box interface issues #276 and #277 are open, not merged. The rail slot, the grommet
names UF and UB and the cable routes below are cited per those issues and are provisional until
they merge.
- **Place in the control box (provisional, per issue #276, not yet merged; also until the box's
  layout checks pass):** the upper deck's logic rail (the Mega's rail), extended past 0V-S2;
  #276 gives the slot as x 252 to 300 at y 110 in box coordinates, about 45 mm of rail for the
  hub and its ADC together. The target
  is one combined carrier (Pico plus ADC), long axis across the rail, 45 mm or less along it. A
  wider carrier goes back to the control box's owner before it is built.
- **USB** leaves by the upper front grommet **UF** (provisional, per issue #276, not yet
  merged), beside the Mega's USB. The hub ties
  nothing to the box's 0 V; its ground reaches the box only through the host.
- **Sensor cables** enter by the upper back grommet **UB** with the other gantry and spin coater field cables (provisional,
  per issue #277, not yet merged; the storage strip on the box's left is full, so UL is not used
  for them, though #276 still names UL). #277 sets UB's position.
  They run in the field duct, never the motor duct. Each ends in a GX12 inline connector on a
  pigtail of about 300 mm, so the box lifts out by unplugging (ADR-0015).
- **Host link:** USB. Today the bench laptop opens the hub as a second Web Serial port, beside
  the Mega's. Later the Pi's bridge opens it as `/dev/rmr-sens`.
- **Ground and shields:** the hub's ground is the host's USB ground, which the Mega already
  shares. Analog sensor cables are shielded twisted pair, the shield drained at the box end only,
  to a USLKG 5 PE terminal at the hub's own rail end (not the #269 shield bar, which sits beside
  the motor duct).
- **Local buses:**
  - I2C0 at 100 kHz, for sensors within 0.5 m of the hub (or behind a differential I2C
    extender).
  - 1-Wire, for remote temperature probes.
  - An external 16-bit ADC (ADS1115-class, on I2C0) for the analog channels, 0 to 3.0 V full
    scale.

### Hub pin map (provisional)
Provisional until the hub firmware issue, which may move any of these. The hub uses no Mega pin
and no Pi GPIO. Pin numbers are the Raspberry Pi Pico's header (GPn = RP2040/RP2350 GPIO n).

| Pico pin | GPIO | Use | Notes |
|---|---|---|---|
| 6 | GP4 | I2C0 SDA | 100 kHz; 4.7 k pull-up to 3V3 on the carrier unless a breakout carries one |
| 7 | GP5 | I2C0 SCL | as SDA |
| 9 | GP6 | ADC ALERT/RDY (optional) | conversion-ready input from the ADS1115-class ADC; open-drain, so enable the GP6 pull-up or fit 10 k to 3V3 |
| 10 | GP7 | electrode probe excitation enable (reserved) | only if the #238 circuit switches its excitation |
| 29 | GP22 | 1-Wire data | 4.7 k pull-up to 3V3; syringe barrel probe (`tsyr`) |
| 36 | 3V3(OUT) | sensor supply | 150 mA budget for all sensors |
| 38 | GND | sensor ground, ADC ground | the shield drains go to PE at the rail end, not here |
| - | GP25 | on-board LED, hub status | on a Pico; on the wireless boards the LED is not on GP25 |

I2C0 addresses: the ADC at 0x48 (ADDR to GND); the enclosure T/RH sensor (#239) at its part's
fixed address, checked against 0x48 when the part is chosen. The Pico's own ADC inputs
(GP26 to GP28) are not used: every analog channel goes through the external ADC.

## Hub protocol (protocol version 1)
- USB CDC, ASCII, one line per message, terminated by `\n`. A host must also accept `\r\n`.
- Every hub line starts with `RMRSENS ` (with the space). No Marlin line does, and no existing UI
  token is a prefix or substring of it (`claude.md` gotcha 17).
- Values are plain decimals. A channel with no valid reading prints `-` (never `0`, never `nan`).

### Host to hub
| Command | Reply | Notes |
|---|---|---|
| `ID` | `RMRSENS ID proto=1 fw=<semver> serial=<hex> ch=<comma list>` | identifies the hub; the pages check it after opening the port |
| `CAL` | `RMRSENS CAL uv_k=<mW/cm2 per V> uv_ref=<meter model> uv_date=<YYYY-MM-DD>` | reads the stored UV calibration |
| `CAL SET uv_k=<x> uv_ref=<text> uv_date=<YYYY-MM-DD>` | the `CAL` line | stored in the hub's flash; the calibration travels with the hardware, not with a browser |
| `RATE <ms>` | `RMRSENS OK RATE <ms>` | stream period, 100 to 5000 ms, default 250 |
| `RES` | `RMRSENS RES ohm=<x> state=ok\|open\|short` | one electrode resistance measurement (#238) |
| `THK` | `RMRSENS THK um=<x> state=ok\|norange` | reserved for #235, only if the chosen sensor reports through the hub |

### Hub to host, unprompted
- `RMRSENS READY proto=1 fw=<semver>` at boot.
- `RMRSENS S t=<ms since hub boot> uv=<mW/cm2> tenc=<degC> rh=<%RH> tsyr=<degC>` every period.
  Keys may be added in later versions; a parser ignores keys it does not know.
- `RMRSENS ERR <code> <text>` on any fault (sensor missing, ADC error, bad command).

### Channels and units
| key | quantity | unit | resolution | sensor (issue) |
|---|---|---|---|---|
| uv | irradiance at the substrate plane (after `uv_k`) | mW/cm2 | 0.01 | UV photodiode + TIA, analog (#236) |
| tenc | enclosure air temperature | degC | 0.1 | I2C T/RH sensor (#239) |
| rh | enclosure relative humidity | %RH | 0.1 | same (#239) |
| tsyr | resin temperature at the syringe barrel | degC | 0.1 | 1-Wire probe (#239) |
| (RES) | two-point electrode resistance | ohm | 3 significant figures | probe pair, ratiometric (#238) |
| par | argon line pressure (reserved) | kPa gauge | 0.1 | pressure transducer, analog (#250, when unparked) |

### ADC channel plan
Four single-ended channels on the ADS1115-class ADC:

| Input | Channel |
|---|---|
| AIN0 | `uv` |
| AIN1 | RES |
| AIN2 | `par` (reserved, #250) |
| AIN3 | spare (a #235 analog thickness output, if one is chosen) |

## Host paths
- **Web Serial (now):** each page opens the hub as a second port, filtered on the RP2040/RP2350
  USB vendor ID 0x2E8A and confirmed by the `ID` reply, independent of the Mega port. A lost hub
  never touches the Mega connection or the `ok` ledger.
- **Bridge (after #91):** `rmr_bridge.py` opens `/dev/rmr-sens` and forwards each hub line
  unchanged as `{"_rmr":"sens","line":"RMRSENS ..."}` to every client. It accepts
  `{"_rmr":"senscmd","cmd":"RES"}` from a page and writes it to the hub (never to Marlin), and
  it lists `"sens"` in its greeting's `caps`. Pages parse one format on both transports.
- **udev:** `/dev/rmr-sens` is keyed on VID, PID and USB serial (`pi-panel/99-rmr-serial.rules`,
  with #65).

## Run Log (per layer)
The fields below go into the shared Run Log module (the Controller's copy is canonical and is
synced to Touch, `claude.md` gotcha 29).

- Samples are captured only inside an event window, like the spin statistics (gotcha 29).
- **Layer row, UV** (window `uv.on` to `uv.off`):
  - `uvDose` mJ/cm2: trapezoidal integral of `uv` over the window.
  - `uvMean`, `uvMin` mW/cm2: over the steady part (from `uvRise` to `uv.off`).
  - `uvRise` s: time from `uv.on` to the first sample at or above 90 % of the window's median.
  - `uvN`: sample count. A window with no samples leaves the cells blank with "no sensor data".
- **Layer row, environment:** `tEncDisp`, `rhDisp`, `tSyrDisp` at the `dispense` event, and
  `tEncSpin`, `rhSpin`, `tSyrSpin` at `spin.start`. Each is the newest sample if it is 5 s old
  or newer, else blank.
- **Layer row, thickness** (#235, filled when that sensor exists): `thkWet`, `thkWetSd` um and
  `thkWetN` after the spin; `thkCure`, `thkCureSd` um and `thkCureN` after the cure. Per-point
  values go in the Log sheet as `r<mm>@<deg>:<um>`, separated by `;`.
- **Electrode row** (#238): `elecR` ohm.
- **Device settings** (blank = no check): `uvTargetDose` mJ/cm2, `uvDoseTol` %, `elecRMax` ohm.
  Thickness uses the device's existing thickness +/- tolerance.
- **Device metadata:** hub serial, fw, `uv_k`, reference meter and calibration date, captured at
  the first sample of the device; shown in the XLSX Specs block.
- **XLSX:** new columns go in the measured area from `L` rightward of sheet `Template`, every
  field in sheet `Log`; headers carry the unit.

### Checks and what they do
| Check | Condition | Action |
|---|---|---|
| `uv low` | `uvDose` below `uvTargetDose` x (1 - `uvDoseTol`/100) | flag only |
| `uv dead` | lamp commanded on, hub connected with a valid `uv` channel, and no sample at or above 0.5 mW/cm2 within 10 s of `uv.on` | fails the run through `seqFault` (the UV block's `finally` still turns the lamp off) |
| `thk out` (#235) | wet or cured mean outside thickness +/- tol | Run Log hold |
| `elec open` (#238) | `state=open` or `elecR` > `elecRMax` | Run Log hold |

Nothing here adds an interlock or touches the firmware relay off-drive (#131) or the lid rule
(ADR-0017).

## Ownership
By subsystem; a change that crosses one goes through that subsystem's owner.
- **Control box:** the hub's place on the DIN rail, the USB route to the host, and the cable
  entries (per issues #276 and #277, not yet merged).
- **Spin coater lid:** the UV sensor mount in the lid and its cable route to the box edge, done
  with #104 (lid light seal) as one lid CAD job, after the lid is measured (the 15 mm gap and
  the LED cutout in `tools/build_lid_diffuser.py` are assumed). Its entry into the box belongs
  to the control box.
- **Head and dispenser:** the syringe temperature probe on the barrel (#239), the electrode
  probes (#238) and the thickness probe mount (#235) on the head.
- **Spin coater:** the argon line pressure transducer (`par`, #250), when unparked.
- **Mask library:** the #240 camera (host side, parked with #91). The mask ID reaches the Run
  Log as a bridge message still to be defined with the mask library.
