# Archived Nano RP2040 spin coater bring-up

These files are kept for reference only. They are not maintained, `ui/tests/run.mjs` does not run
them, and nothing in the live repo builds or reads them. Do not flash them or connect the
dashboard to the machine.

## What each file was

| file | what it was |
|---|---|
| `SpincoaterStage/platformio.ini` | PlatformIO project for the Arduino Nano RP2040 Connect. It pulls the ODriveUART library from GitHub only for its Serial1 initialization side effect. |
| `SpincoaterStage/src/main.cpp` | Benchtop spin coater firmware v2.6 (April 2026). It drove the ODrive S1 over Serial1 with raw ASCII and took `SPIN`, `START`, `SET`, `STATUS`, `STOP`, `HOME` and `SETHOME` text commands over USB. |
| `SpincoaterStage/SpincoaterDashboard.html` | Standalone Web Serial dashboard v2.5 for that firmware: RPM gauge, position dial, statistics. It speaks the Nano protocol, not Marlin's. |
| `SpincoaterStage/INTEGRATION_PLAN.md` | The April 2026 design for moving the spin coater onto the Mega. A historical record: its M750 table documents `A` and `C` as rev/s² rates, but the firmware reads them as ramp times in seconds. |
| `SpincoaterStage.ino` | The first Arduino IDE sketch, built from the ODriveUART library's example. Superseded by `SpincoaterStage/`. |

The project folder keeps its `SpincoaterStage/` name, so references to `SpincoaterStage/...` elsewhere (the Marlin comments that say what was ported from it) still point at a recognizable folder. PlatformIO builds it from inside that folder, as before.

## Why they were retired

The Mega 2560 now drives the ODrive S1 directly over Serial2 (pins 16 and 17), so the machine has
no second microcontroller. The Nano and its wiring are not in the machine. None of the Nano's text
commands exist in the Marlin firmware; in particular there is no `STOP` command (`claude.md`
gotcha 27).

## What replaced them

The Marlin spin coater M-codes: `M750` (spin cycle), `M751` (set the datum), `M752` (index
search and return to the datum), `M753` (UART diagnostic) and `M754` (read-only ODrive
configuration dump). Their serial contract and every failure path are in
[`docs/spincoater/CONTRACT.md`](../../docs/spincoater/CONTRACT.md). The spin coater panel in `RMR_Controller.html` and `RMR_Touch.html`
replaced the dashboard.

The files moved here from the repo root in #307, step 1a of the repository relayout (#271).
