# Sensor hub: hardware, protocol v1 and Run Log contract

Status: contract for issue #234 (ADR-0027), 2026-11-28; updated 2026-12-23 (issue #591) with the
hub's final place in the control box, the `tchk` channel, #333's reserved channels, the host
outputs and the camera service. Nothing here is built yet. The hub firmware, the hub's carrier,
the UI work and the bridge work build against this file; a change to a key, unit, resolution,
command, range, ADC channel, Run Log field or threshold changes this file first. Where the hub sits
in the control box is not decided here: `docs/wiring/interface.md` owns it.

The rule (ADR-0027):
- **Mega:** only the signals the firmware must act on in real time: endstops, interlocks, the
  motor-power sense, anything that gates a move. Unchanged.
- **Sensor hub:** every sensor that is logged or checked by the host: UV irradiance,
  temperatures, humidity, electrode resistance, and a thickness sensor whose reading is
  available on analog or plain serial.
- **Host** (the Pi, once #91 is in service): instruments that need vendor software or high
  bandwidth (cameras, a confocal controller with only USB or Ethernet). Parked until #91.

## Owner decisions (2026-11-28, except where dated)
1. Logged sensors connect to a USB sensor hub, not the Mega and not the Pi's GPIO.
2. Host-side instruments with vendor software (a confocal controller on USB/Ethernet, the #240
   camera) wait for the Pi panel (#91). `rmr_bridge.py` does not run on the bench laptop in the
   meantime.
3. The cure LED wavelength is not known; it is measured with the Y2 spectrometer before the
   #236 sensor is bought.
4. #235 thickness sensor budget: $1k to $5k.
5. The thickness scans get a reference pad on the spin coater's outer flange, beyond the lid's
   footprint (#302), and the hub gets a chuck housing temperature channel, `tchk`.
6. 2026-12-04: the Pi switches the head camera's light, not the hub (#373).

## Hub hardware
- Raspberry Pi Pico-class board (RP2040 or RP2350), USB CDC to the host, powered by its USB
  (5 V). Sensors run from its 3V3, with a budget of 150 mA total for all sensors.
- **Place in the control box:** the lower deck, on the hub's own DIN rail. Section "Sensor hub" of
  `docs/wiring/interface.md` holds every position and limit: the rail, the room for the carrier
  along, across and above it, the PE terminals, the cable lanes. This file repeats none of its
  numbers. What a carrier designer needs besides that section:
  - One vertical carrier board on a DIN clip holds the Pico and the ADC. The band is too small for
    a Pico board lying flat on the rail.
  - The field terminals sit on the carrier's bottom edge. Their entries face across the rail, toward
    the lane to LB.
  - The ADC breakout stands with its 28 mm side vertical.
  - Leave room for #333's filter pressure sensor: it sits on the carrier, on I2C0, with two tubes.
  - The USB cable goes down the carrier's side toward LF, not over the top.
  - Measure the free height before printing the carrier: the real mid ring and upper plate may sit
    lower than drawn.
  - A carrier that does not fit the section's limits goes back to the control box's owner before it
    is built.
- **USB** leaves by the lower front grommet **LF**. The hub ties nothing to the box's 0 V; its
  ground reaches the box only through the host.
- **Sensor cables**, and #333's two pressure tubes, enter by the lower back grommet **LB**. Each
  cable ends in a GX12 inline connector on a pigtail (ADR-0029), so the box lifts out by unplugging
  (ADR-0015). `docs/enclosure/INTERFACE.md` (section 11) and issues #302 and #333 were written
  before the hub had this place; where they send a hub cable or tube to UB, it goes to LB.
- **Cable count:** six cables are named here, one each for `uv`, `tenc` with `rh`, `tsyr`, `tchk`,
  the electrode probes and `par`. #333 adds more. On 2026-12-23 that is already more
  than `docs/wiring/interface.md` plans for: agree the count with the control box's owner before the
  carrier is laid out.
- **Host link:** USB. Today the bench laptop opens the hub as a second Web Serial port, beside
  the Mega's. Later the Pi's bridge opens it as `/dev/rmr-sens`.
- **Ground and shields:** the hub's ground is the host's USB ground, which the Mega already
  shares. Analog sensor cables are shielded twisted pair, the shield drained at the box end only,
  to PE-H, the PE terminals at the hub's own rail end (never 0V-S, never the #269 shield bar).
- **Local buses:**
  - I2C0 at 100 kHz, for sensors within 0.5 m of the hub (or behind a differential I2C
    extender). The enclosure T/RH sensor (`tenc`, `rh`) is not one of them: its cable is about
    1.9 m long (`docs/enclosure/INTERFACE.md`, section 11), too far for plain I2C0. It needs a
    UART or 1-Wire part, or a differential I2C extender. The part is not chosen (#239).
  - 1-Wire, for remote temperature probes: `tsyr` and `tchk`.
  - An external 16-bit ADC (ADS1115-class, on I2C0) for the analog channels, 0 to 3.0 V full
    scale.

### Hub pin map (provisional)
Provisional until the hub firmware issue, which may move any of these. The hub uses no Mega pin
and no Pi GPIO. Pin numbers are the Raspberry Pi Pico's header (GPn = RP2040/RP2350 GPIO n).

| Pico pin | GPIO | Use | Notes |
|---|---|---|---|
| 1, 2 | GP0, GP1 | UART0 (reserved, #333) | inside particle sensor |
| 6 | GP4 | I2C0 SDA | 100 kHz; 4.7 k pull-up to 3V3 on the carrier unless a breakout carries one |
| 7 | GP5 | I2C0 SCL | as SDA |
| 9 | GP6 | ADC ALERT/RDY (optional) | conversion-ready input from the ADS1115-class ADC; open-drain, so enable the GP6 pull-up or fit 10 k to 3V3 |
| 10 | GP7 | electrode probe excitation enable (reserved) | only if the #238 circuit switches its excitation |
| 11, 12 | GP8, GP9 | UART1 (reserved, #333) | outside particle sensor |
| 29 | GP22 | 1-Wire data | 4.7 k pull-up to 3V3; syringe barrel probe (`tsyr`) and chuck housing probe (`tchk`), see below |
| 36 | 3V3(OUT) | sensor supply | 150 mA budget for all sensors on 3V3 |
| 38 | GND | sensor ground, ADC ground | the shield drains go to PE-H, not here |
| 40 | VBUS | 5 V supply (reserved, #333) | the two particle sensors, outside the 3V3 budget; #333 checks their current against the USB port's |
| - | GP25 | on-board LED, hub status | on a Pico; on the wireless boards the LED is not on GP25 |

I2C0 addresses: the ADC at 0x48 (ADDR to GND); 0x25 is reserved for #333's filter pressure sensor.
If the enclosure T/RH sensor (#239) comes in on I2C0 through an extender, its address is checked
against both. If it is a UART part, note that #333 reserves both hardware UARTs, so it needs a PIO
UART. The Pico's own ADC inputs (GP26 to GP28) are not used: every analog channel goes through the
external ADC.

Two points are open. Settle both before the carrier is laid out, since each can add a pin and a
terminal:
- How the hub tells the two 1-Wire probes apart. Either both share GP22 and the hub stores which ROM
  code is which probe, or `tchk` gets a GPIO of its own. A probe the hub cannot assign prints `-`,
  never the other probe's value.
- The pins of #333's room T/RH sensor. One of its options is an extender on I2C1, which has no pins
  assigned here; GP6 and GP7, one of the I2C1 pairs, are taken.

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
- `RMRSENS S t=<ms since hub boot> uv=<mW/cm2> tenc=<degC> rh=<%RH> tsyr=<degC> tchk=<degC>` every period.
  New keys go at the end of the line, and a parser ignores keys it does not know, so a new key does
  not change the protocol version. `tchk` was added that way (issue #591).
- `RMRSENS ERR <code> <text>` on any fault (sensor missing, ADC error, bad command).

### Channels and units
| key | quantity | unit | resolution | sensor (issue) |
|---|---|---|---|---|
| uv | irradiance at the substrate plane (after `uv_k`) | mW/cm2 | 0.01 | UV photodiode + TIA, analog (#236) |
| tenc | enclosure air temperature | degC | 0.1 | T/RH sensor, part not chosen; not on plain I2C0 (#239) |
| rh | enclosure relative humidity | %RH | 0.1 | same (#239) |
| tsyr | resin temperature at the syringe barrel | degC | 0.1 | 1-Wire probe (#239) |
| tchk | chuck housing temperature, near the bearing | degC | 0.1 | 1-Wire probe (#235, mount in #302) |
| (RES) | two-point electrode resistance | ohm | 3 significant figures | probe pair, ratiometric (#238) |
| par | argon line pressure (reserved) | kPa gauge | 0.1 | pressure transducer, analog (#250, when unparked) |

**Reserved for #333** (enclosure air). The enclosure work is paused, so nothing sends these yet and
no other channel takes their names. #333 holds the parts and the details. When they are built they
go at the end of the `S` line, after `tchk`.

| key | quantity | unit | resolution |
|---|---|---|---|
| nc05in | particle number concentration inside, 0.3 to 0.5 um | #/cm3 | 0.1 |
| nc25in | the same, 0.3 to 2.5 um | #/cm3 | 0.1 |
| nc05out | particle number concentration in the room air, 0.3 to 0.5 um | #/cm3 | 0.1 |
| nc25out | the same, 0.3 to 2.5 um | #/cm3 | 0.1 |
| troom | room air temperature | degC | 0.1 |
| rhroom | room relative humidity | %RH | 0.1 |
| dpfilt | pressure drop across the HEPA filter, plenum minus work area | Pa | 0.1 |

The particle channels show trends, never the ISO 14644-1 class. The enclosure's own overpressure is
not measured: it is too small for the sensor (#333, ADR-0032).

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

## Host outputs and cameras (not hub channels)
The hub only measures. It switches no light and carries no camera; there is no hub command for
either.

**Lights.** The Pi switches the camera lights from its own GPIO (BCM numbers), because the program
that takes the picture runs there. None of them is built.

| BCM | Light | Issue | State |
|---|---|---|---|
| 12 | head camera light, amber | #373 | approved by the owner, 2026-12-04 |
| 27 | frame lights | #372 | reserved; parked with the fixed cameras |
| 21 | up-looking camera's light | #549 | PROVISIONAL: the owner chose the camera (2026-12-17), but has not approved #549's plan yet |

The control box's owner assigns Pi pins. Check a pin against the Pi GPIO table in
`docs/wiring/interface.md` before wiring it.

**Cameras.** They are USB devices on the host, read by a camera service of its own on the Pi, not
inside `rmr_bridge.py`. The service waits for the Pi (#91). It takes the pictures for the mask tag
and the stencil (#240) and, once #549's plan is approved and built, the up-looking camera's. How the
mask ID reaches the Run Log is still to be defined with the mask library.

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
- **Layer row, thickness scan pairs** (#235), when a thickness comes from the difference between two
  scans. There are up to three scans per layer: before the layer goes on, after the spin and after
  the cure. `tChkPre`, `tChkWet` and `tChkPost` (degC) are `tchk` at the start of each, by the same
  5 s rule. They are logged because the chuck's stack grows with temperature; a blank one does not
  blank the thickness. `thkWet` uses the first and the second scan, `thkCure` the first and the
  third. Each of the two is judged by itself: it counts only if the chuck's zero stayed the same
  between its two scans, because otherwise the second scan may not measure the same points. If it
  does not count, it stays blank with a reason, the first one seen:
  - "reset between scans": the firmware's `start` line came (the Mega's boot banner, not the hub's
    `READY`).
  - "motor power lost between scans": `MOTOR POWER LOST` came. It power-cycles the ODrive, and
    whether the angle survives is not tested (#132, `docs/bench/RUN_SHEET.md` step 17.1). This case
    may be dropped after that test. The firmware prints the line only when the contactor's contact
    is wired to pin 43; without it the loss is not seen.
  - "zero moved between scans": `OK: HOME_SET` came.
  - "link lost between scans": the page was not connected to the Mega or the bridge the whole time.
- **Layer row, enclosure air** (reserved, #333), over the wet window (`dispense` to `uv.off`):
  `dpFiltWetMin` and `dpFiltWetMean` Pa, and the means `nc05inWet`, `nc25inWet`, `nc05outWet` and
  `nc25outWet` #/cm3. A window with no samples leaves the cells blank.
- **Electrode row** (#238): `elecR` ohm.
- **Device settings** (blank = no check): `uvTargetDose` mJ/cm2, `uvDoseTol` %, `elecRMax` ohm.
  Thickness uses the device's existing thickness +/- tolerance. Reserved for #333: `dpFiltMin` and
  `dpFiltMax` Pa, blank until the filter unit is chosen and commissioned.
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
| `filt low` (reserved, #333) | `dpfilt` below `dpFiltMin` for 30 s in a row inside the wet window | flag and warn toast only |
| `filt high` (reserved, #333) | `dpfilt` above `dpFiltMax` for 30 s in a row inside the wet window | flag and warn toast only |

A thickness left blank for one of the reasons above is not checked by `thk out`.

Nothing here adds an interlock or touches the firmware relay off-drive (#131) or the lid rule
(ADR-0017).

## Ownership
By subsystem; a change that crosses one goes through that subsystem's owner.
- **Sensors and data:** this file, the hub's firmware and carrier, the Run Log's sensor fields and
  the camera service on the Pi.
- **Control box:** the hub's place, its PE terminals, the USB route to the host and the cable
  entries (`docs/wiring/interface.md`); the Pi's pins, and the solid-state relays and fuses of
  the camera lights.
- **Spin coater lid:** the UV sensor mount in the lid and its cable route to the box edge, done
  with #104 (lid light seal) as one lid CAD job, after the lid is measured (the 15 mm gap and
  the LED cutout in `tools/build_lid_diffuser.py` are assumed). Its entry into the box belongs
  to the control box.
- **Head and dispenser:** the syringe temperature probe on the barrel (#239), the electrode
  probes (#238) and the thickness probe mount (#235) on the head; the cameras' offsets and poses.
- **Spin coater:** the chuck housing probe (`tchk`) and the thickness reference pad (#302); the
  argon line pressure transducer (`par`, #250), when unparked.
- **Mask library:** the rules for the mask ID (#240): what a read, a wrong ID or no read leads to.
- **Enclosure:** the places of #333's sensors and pressure taps, and of the enclosure T/RH sensor
  (`docs/enclosure/INTERFACE.md`, section 11).
