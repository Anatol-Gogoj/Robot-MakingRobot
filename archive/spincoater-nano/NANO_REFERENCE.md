# Nano RP2040 reference (retired)

None of this exists in the Marlin firmware.

Until #590 this text was part of `claude.md`. What the machine uses today is in [`docs/spincoater/CONTRACT.md`](../../docs/spincoater/CONTRACT.md), and gotchas are in [`docs/firmware/GOTCHAS.md`](../../docs/firmware/GOTCHAS.md).

### Benchtop Test Setup (Nano RP2040 Connect) — RETIRED REFERENCE

> **RETIRED REFERENCE — none of the commands, prefixes or phases in the next four subsections exist in the Marlin firmware.** The machine's spincoater interface is exactly `M750`/`M751`/`M752`/`M753` (`gcode.cpp:972-975`). In particular there is no `STOP` command on this machine — see gotcha #27. For the machine's actual contract see "Marlin/Mega Integration" in [`docs/spincoater/CONTRACT.md`](../../docs/spincoater/CONTRACT.md).

#### Wiring
- Nano pin 0 (TX1) → ODrive J11 pin 8 (UART RX / GPIO7)
- Nano pin 1 (RX1) → ODrive J11 pin 7 (UART TX / GPIO6)
- ODrive J11 ISOVDD → Nano 3.3V
- ODrive J11 ISOGND → Nano GND

#### PlatformIO Config
```ini
[env:nanorp2040connect]
platform = raspberrypi
board = nanorp2040connect
framework = arduino
monitor_speed = 115200
lib_deps =
    https://github.com/odriverobotics/ODriveArduino.git#master
```

The ODriveUART library must be pulled from GitHub — the PlatformIO registry name `odriverobotics/ODriveArduino @ ^0.1.0` does not resolve. The full firmware repo URL (`odriverobotics/ODrive.git`) is the wrong repo (that's the ODrive firmware, not the Arduino library).

#### Upload Method
The Nano RP2040 uses UF2 drag-and-drop: double-tap the reset button, a `RPI-RP2` USB drive appears, drag `firmware.uf2` onto it. PlatformIO's `picotool` upload protocol is unreliable.

### Reference firmware (archive/spincoater-nano/SpincoaterStage/src/main.cpp — v2.6, retired)

#### Serial Protocol (115200 baud, newline-terminated) — Nano only, NOT this machine

| Command | Description |
|---------|-------------|
| `SPIN <rpm> <dur_s> <accel> <decel> <home 0\|1>` | Run a full spin cycle with specified parameters |
| `START` | Run with current default parameters |
| `SET <param> <value>` | Set default: RPM, DUR, ACCEL, DECEL, HOME |
| `STATUS` | Report params + ODrive state + bus voltage + position |
| `STOP` | Emergency velocity zero — works mid-cycle (checked in all blocking loops) |
| `HOME` | Encoder index search — does NOT reset degree datum |
| `SETHOME` | Set current position as 0° datum — dial snaps to 0° |

#### Output Prefixes (Nano)

The Nano prefixes output as `OK:` / `ERR:` / `STATE:` / `DATA:` / `TELEM:` with no envelope. **On this machine every line is wrapped as `echo:SPIN <PREFIX>` and there are two additional prefixes (`WARN:`, `DIAG:`)** — see "Serial Protocol Reference" in [`docs/spincoater/CONTRACT.md`](../../docs/spincoater/CONTRACT.md), which is the authoritative contract.

#### Telemetry (Nano)

Emitted every 200ms during active phases via the ODrive `f 0` command (returns pos and vel in a single round-trip):
```
TELEM: RPM=<val> POS=<val> DEG=<val>
```
- `RPM` — current motor speed (vel × 60)
- `POS` — raw encoder position in turns
- `DEG` — absolute degrees from last SETHOME datum, normalized to [0, 360)

The Marlin form is identical apart from the `echo:SPIN ` envelope.

#### Spin Cycle Phases (Nano)

The Nano's seven phases were CONNECTING → CALIBRATING → RAMP_UP → MEASURING → RAMP_DOWN → SETTLING → HOMING. **The Marlin phase list is longer and includes five failure states the Nano never had** — see "Spin Cycle Phases (Marlin)" in [`docs/spincoater/CONTRACT.md`](../../docs/spincoater/CONTRACT.md). Do not use this list to write a UI.

#### Homing vs Set Home (Nano)

On the Nano, `HOME` ran a bare index search and `SETHOME` captured the datum. **The Marlin semantics are materially different — M752 physically moves the chuck back to the saved datum and can fail in nine distinct ways.** See "Datum Model" and "M752" in [`docs/spincoater/CONTRACT.md`](../../docs/spincoater/CONTRACT.md). Do not carry the Nano's "HOME does not overwrite the datum, full stop" model over; the Marlin rule is conditional on `_datumSet`.

#### Key Implementation Details
- **E-stop works mid-cycle:** `checkStop()` polls USB serial for STOP commands inside every blocking loop (ramp-up, measure, ramp-down, settling, calibration). Previously STOP was ignored until cycle completion.
- **No `sscanf` with `%f`:** The RP2040 mbed platform's C library doesn't link float support for scanf/sscanf. All parsing uses Arduino `String.toFloat()` / `String.toInt()`.
- **No `getParameterAsFloat()`:** The ODriveUART library's getter uses `sscanf` internally — broken on RP2040. All ODrive reads use raw ASCII commands (`r <property>`, `f 0`) with manual String parsing.
- **Serial bus contention avoidance:** `lastTelemRPM` is cached from telemetry reads and used for ramp-up/ramp-down exit conditions, eliminating separate `odrive.getVelocity()` calls that would conflict with telemetry's `f 0` reads on the same UART.
- **ODrive state machine:** Cannot go directly from CLOSED_LOOP_CONTROL to ENCODER_INDEX_SEARCH. `doHome()` explicitly transitions to IDLE first, waits for the transition, then commands the index search.

### Dashboard (SpincoaterDashboard.html — v2.5, retired)

Web Serial dashboard (Chrome/Edge only, 115200 baud). Dark theme matching RMR_Controller.html. Speaks the Nano protocol above, not Marlin's — it cannot drive this machine.

#### Features
- **Connection management** — connect/disconnect with status indicator
- **Parameter inputs** — RPM, Duration, Accel, Decel, Encoder homing toggle
- **Buttons:** Start, Stop, Set Home (yellow — sets 0° datum), Index Home (blue — encoder search, preserves datum), Status
- **Live RPM gauge** — progress bar scaled to target RPM, zeroes on stale (2s no telemetry)
- **SVG circular position dial** — needle rotates to show degrees from home, tick marks at 30° intervals, cardinal labels at 0/90/180/270. Needle dims to gray during high-speed spinning (> 60 RPM) where angular position is aliased. Shortest-path rotation logic prevents wraparound animation glitches (350°→10° doesn't animate 340° backwards).
- **Stats cards** — mean, std dev, min, max, range, samples, bus voltage, home position (displayed in degrees)
- **Serial console** — color-coded log levels, telemetry display toggle (default OFF), auto-scroll toggle
- **Raw command input** — send arbitrary commands to firmware
