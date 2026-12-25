# Spin coater contract

M750 to M754, the datum rules, every printed line and every timeout.

Until #590 this text was part of `claude.md`. Paths that start with `Marlin/` are relative to `firmware/Marlin-2.1.2.7/`. Gotchas are in [`docs/firmware/GOTCHAS.md`](../firmware/GOTCHAS.md).

## Spin Coater Subsystem

> **Note:** the six-PR stack described below, plus #70 (M754) and #76 (measure liveness), was merged into `main` on 2026-09-14 as the consolidation PR #106; the September UI work followed as #107. Line citations in this section were taken at the stack tip and have drifted with every merge since; trust the function names and re-grep the numbers.

### Status: merged 2026-09-14 (PR #106)

Everything in this section was written against branch `fix/44-feedback-numeric-validation`, the tip of the six-PR stack below. That stack is now in `main` (PR #106, 2026-09-14), and the individual PRs were closed on 2026-10-01. The merge changed three things the stack did not have: `measureSpeed()` returns a three-way `MeasureResult`, `kill()` runs `safeStop()` before `emergencyStop()`, and `DispenseCureDemo1.gcode` was deleted.

The PRs were a strict stack of bases, not six independent branches off `main`. The consolidation merged the tip (`fix/69-boot-honest-index-search`, which carried the whole chain), then #76 and #70:

| Order | PR | Commits | What it does |
|---|---|---|---|
| 1 | #38 | `ac20bc5` | Merge VanVersion spincoater updates: settle to saved home datum |
| 2 | #39 | `c7940fe`, `33c8f45` | VanVersion follow-ups: fallback DEG, >1-turn settle guard, UV relay S-value; delete stale `DispenseCureDemo1.gcode` |
| 3 | #51 (issue #40) | `b81c8a1`, `f85257c` | Spincoater e-stop: `EMERGENCY_PARSER` + ODrive IDLE disarm in `kill()` and `setup()`; M112/M999 doc correction |
| 4 | #56 (issues #41, #43) | `092baf8`, `d9dc4f4` | `doIndexHome()` honest failure exits, fault introspection, datum preservation |
| 5 | #57 (issue #42) | `bd3058c` | Bound every blocking wait in the spin cycle; detect a dead link directly |
| 6 | #58 (issue #44) | `757fdad` | Reject corrupted ODrive replies instead of laundering them into zeros |

Aggregate `main..HEAD`: 12 files, +811/−480. Firmware surface is `spincoater.{h,cpp}`, `M750.cpp`, `M751_M752.cpp`, `Configuration_adv.h`, `MarlinCore.cpp`. `M753.cpp` is **unchanged across the whole stack**. The two HTML UIs were touched only for the M112/M999 recovery wording at the time; #84's message-class verdict parsing was cherry-picked into `main` with the consolidation (see the UI table below).

### Overview

The spin coater uses an ODrive S1 motor controller driving a D5312s-330kV motor with an AMT102 encoder. The Mega 2560 running Marlin drives the ODrive S1 directly over Serial2 — there is no second Arduino. `archive/spincoater-nano/` holds the retired Nano RP2040 bring-up firmware and its standalone dashboard; they are historical reference and are not part of the machine.

### Architecture

```
Machine:          Mega (Marlin + M750/M751/M752/M753) ──Serial2──► ODrive S1 ──► Motor
Retired reference: PC (SpincoaterDashboard.html) ──USB──► Nano RP2040 ──Serial1──► ODrive S1 ──► Motor
                   (hardware no longer wired — kept for rationale only)
```

### Hardware

- **Motor:** D5312s-330kV brushless outrunner
- **Controller:** ODrive S1
- **Encoder:** AMT102 (incremental with index pulse)
- **ODrive control mode:** Ramped Velocity Control (vel_ramp_rate for accel/decel)
- **UART baud:** 115200

### Marlin/Mega Integration (IMPLEMENTED — merged 2026-09-14; bench-verified only as far as the August sessions went)

The spincoater is integrated into the Mega/Marlin firmware; the Nano RP2040 is eliminated. `archive/spincoater-nano/SpincoaterStage/INTEGRATION_PLAN.md` holds the original design rationale, but **its parameter semantics are out of date and its M750 `A`/`C` table is wrong** (it documents them as rev/s² rates; they are seconds). Everything below is authoritative; that document is not.

#### Serial Port: Serial2 freed by relocating J endstop
J endstop moved from pin 17 (TX2) to pin 23. Serial2 (pins 16/17) now connects to the ODrive S1 at 115200 baud.

**Wiring: Mega ↔ ODrive S1 J11:**
- Mega pin 16 (TX2) → ODrive J11 pin 8 (UART RX / GPIO7)
- Mega pin 17 (RX2) → ODrive J11 pin 7 (UART TX / GPIO6)
- Mega 5V → ODrive J11 pin 9 (ISO VDD)
- Mega GND → ODrive J11 pin 10 (ISO GND)

> **Source and state (issue #596).** The pins are from ODrive's pinout picture, `docs/spincoater/SpincoaterPinMap.jfif`. It marks this block "ISOLATED IO. Requires external power.", so the Mega's side feeds it. Until #596 `claude.md`, `PIN_MAP.md` and `M753` named J11 pins 3 and 4, which carry CAN. **Do not move a wire because of this list:** the link works, so the wires are probably on the right pins already. Nobody has compared them with it yet (`docs/bench/RUN_SHEET.md` Task 1). Wiring sheet 1 still names pins 3 and 4.

#### Custom M-Codes: M750, M751, M752, M753, M754

##### M750 — spin cycle

```gcode
M750 [S<rpm>] [D<seconds>] [A<rise_seconds>] [C<sink_seconds>] [H<0|1>]
```
Blocking spin cycle. Defaults from `Configuration_adv.h:3511-3515`: `S=1000` (5000 until #567), `D=30`, `A=5.0`, `C=1.0`, `H=true`. `S` above `SPINCOATER_MAX_RPM` (1500) is refused.

**A and C are TIMES IN SECONDS, not rates.** `M750.cpp:183-184` derives `accel = (rpm/60)/rise_s` and `decel = (rpm/60)/sink_s` in rev/s² and writes them to `axis0.controller.config.vel_ramp_rate`. Every blocking loop calls `idle()`/`safe_delay()`.

Phase order (`M750.cpp:158-422`): parse+validate → speed limit (#567) → low-head guard, which waits for queued moves (#567) → lid gate (#192) → deferred `boot()` (first use, and the first after a motor-power loss, #132) → echo params → `H0` frame warning (#132: `WARN: Frame not referenced; DEG is unreferenced until M752` while the frame is unreferenced; `H1` is not warned) → CONNECTING → Vbus read → CALIBRATING/CLOSED_LOOP → RAMP_UP → MEASURING → RAMP_DOWN → SETTLING → STOPPED → optional index home (H1) → terminal line.

Ramp-up detail: the commanded velocity is `(rpm+10)/60` rev/s (deliberate overshoot, `:234`) and the exit threshold is `rpm × 0.98` (`:235`). The loop condition is a **signed** compare on `lastTelemRPM` (`:246`), so reverse rotation never satisfies it and exits via the hard timeout instead. There is **no telemetry-liveness check in ramp-up** — a link that dies at the start of ramp-up leaves `lastTelemRPM` at 0 and exits as `RAMP_TIMEOUT`, not as a link-lost token. The stall detector is gated on `lastTelemRPM > 100` (`:270`) so it cannot fire on a dead link.

Statistics (success path only, `:149-154`): `Samples`, `MeanRPM`, `StdDevRPM`, `MinRPM`, `MaxRPM`, `Range`. Variance is **population** (`/n`, `:146`), not sample.

**Every way M750 can fail:**

| Exit | Terminal marker | Source | Side effects |
|---|---|---|---|
| Bad params (`rpm/dur/rise/sink <= 0`) | **none** | `:167-170` | none |
| Target `S` above `SPINCOATER_MAX_RPM` (1500, #567) | **none** (`ERR: SPIN_RPM_MAX -- ...`) | `M750.cpp`, after the parameter check | none: returns before `boot()`, ODrive traffic or motion |
| No motor power (`RMR_MOTOR_POWER_REQUIRED` only, off, #569, gotcha 16) | **none** (`ERR: SPIN_NO_POWER -- ...`) | `rmr_guards::refusesChuck()` | none, as above |
| Head low, Z not homed or not trusted, or a Z crash latched (#567, gotcha 33) | **none** (`ERR: SPIN_HEAD_LOW -- ...`) | `rmr_guards::refusesChuck()` | none, as above. A Stop (`M410`) during its wait for queued moves ends with `STATE:STOPPED` + `OK: ABORTED` instead, wherever the head stopped |
| Lid not commanded closed (#192): target `S` above 120 RPM (`SPINCOATER_LID_MAX_OPEN_RPM`; the default 1000 when `S` is omitted) and `servo[1].read()` below 110 deg (`LID_CLOSED_MIN_ANGLE`). Not compiled with fewer than two servos | **none** (`ERR: SPIN_LID_OPEN -- ...`) | `:220-232` | none: returns before `boot()`, ODrive traffic or motion. Commanded state only, not a sensor (gotcha 26) |
| `boot()` failed | **none** | `:175-178` | `_ready` stays false |
| ODrive silent 5 s at CONNECTING | **none** | `:204-207` | none — **no forceIdle** |
| Closed loop refused | **none** | `:223-226` | `forceIdle()` already done inside `ensureClosedLoop()` |
| Ramp-up timeout | `STATE:RAMP_TIMEOUT` | `:251-266` | `setVelocity(0)`; no forceIdle, no wait for stop |
| RPM stall | `STATE:RAMP_STALL` | `:269-278` | `setVelocity(0)`; no forceIdle, no wait for stop |
| Link dead ≥3 s during measure | `STATE:MEASURE_LINK_LOST` | `:97-101`, `:289` | `setVelocity(0)` |
| Zero samples over the whole dwell | *none* (`DATA: Samples=0`) | `:140-143`, `:289` | `setVelocity(0)` |
| Link dead ≥3 s during ramp-down | `STATE:DECEL_LINK_LOST` | `:332-341` | `setVelocity(0)` re-issued; **deliberately does NOT forceIdle** — with the link down neither command reaches the drive, and a standing zero-velocity command is the better thing to leave |
| No RPM progress during ramp-down | `STATE:DECEL_STALL` | `:350-361` | `setVelocity(0)` **and** `forceIdle()` → freewheel |
| H1 and the home did not settle (#45, `docs/adr/0026`) | `ERR: CYCLE_COMPLETE_NO_HOME` | `:460-516` | one of three branches first: the search completed with no datum → `WARN: Index search done, no datum; adopting a first datum at the rotor, ...` and the fallback `doSetHome()` (`WARN: Fallback home set OK` or `ERR: Fallback home failed ...`); it failed with a datum → `WARN: Index homing failed — datum PRESERVED ...`; it failed with no datum → `ERR: Frame not referenced; run M752, then M751`. A motor-power loss after the search makes the home a failure (#132), so no fallback datum is taken in a dead frame; a loss during the fallback's own stable read makes `doSetHome()` refuse (`ERR: Frame not referenced; ...`) and the block print `ERR: Fallback home failed ...` |
| Success | `OK: CYCLE_COMPLETE` | `:518` | — |
| Operator abort — `M410` (Process Sequencer Stop) sets `Spincoater::abortRequested`, polled in ramp-up and in the measure loop (`measureSpeed()` returns `MEASURE_ABORTED`) | `STATE:STOPPED` + `OK: ABORTED` | `M750.cpp` ramp-up loop; `MeasureResult` switch after `measureSpeed()` | `setVelocity(0)`; flag cleared; returns with **no** `CYCLE_COMPLETE`-family token. Added 2026-09-14 — never run on hardware |

**Critical:** on **all fourteen abort rows** (every row above `H1 and the home did not settle`) **M750 emits no `CYCLE_COMPLETE`-family token at all** — there is no machine-readable "the cycle ended" signal on those paths. The only emitters are `M750.cpp:516` (`ERR: CYCLE_COMPLETE_NO_HOME`) and `:518` (`OK: CYCLE_COMPLETE`); every earlier failure returns before that block. Marlin still returns a bare `ok` in every case (gotcha #25).

**Known weakness (unfixed):** the Vbus read at `:215-218` prints raw `readRaw("vbus_voltage")` with **no strict parse**. Since `readRaw()` now returns `""` on a dead link, that path prints the literal line `echo:SPIN DATA: Vbus=V` and the cycle **continues**. Only `boot()` strict-parses Vbus (`spincoater.cpp:153`). Both UIs render that as a Vbus card reading `NaN`.

##### M751 — set datum

Boots the ODrive if needed (`M751_M752.cpp:32-39`; the link only, no motion), then `doSetHome()` (`spincoater.cpp:839-896`):
0. Frame gate (#45, `docs/adr/0026` D1): refused while `_frameValid` is false, that is after every reset, after a failed index search and after a motor-power loss (#132), with `ERR: Frame not referenced; run M752, then M751`. Run `M752` first. The flag is checked again after steps 1 and 2, just before the write, because `feedbackStable()` calls `idle()`, where a loss can clear it (#132).
1. `feedbackStable()` — up to 3 attempts, each two `f 0` round trips that must agree. Failure → `ERR: Could not obtain a stable ODrive position -- home NOT set`.
2. Velocity gate: `fabs(vel) > 0.05` rev/s (~3 RPM) → `ERR: Refusing to set home, axis moving at <n> RPM`. **M751 now refuses a spinning rotor.**
3. Success: writes `_homePos = pos`, `_datumSet = true`; emits `DATA: HomePos=`, `TELEM: ... DEG=0.00`, `OK: HOME_SET`.

**Terminal markers:** `OK: HOME_SET` / `ERR: HOME_SET_FAILED` (`M751_M752.cpp:44`) / **none** if the boot failed.

##### M752 — encoder index search + return to datum

**M752 physically rotates the chuck** (gotcha #26). Since #567 it is refused first of all, before any boot, with `ERR: SPIN_HEAD_LOW -- ...` and no terminal marker, while the head is low or Z is not homed (gotcha 33), and with `ERR: SPIN_NO_POWER -- ...` without motor power (`RMR_MOTOR_POWER_REQUIRED`, off, gotcha 16). `M751_M752.cpp:47-74` wraps `doIndexHome()` (`spincoater.cpp:509-833`), which ends one of three ways (`IndexHomeResult`, #45): settled to the datum, referenced with no datum, or failed.

1. `_frameValid = false`, then `STATE:HOMING`. Any exit before step 6 passes leaves the frame unreferenced. The motor-power loss counter is snapshotted here: a loss from now on voids the search (#132).
2. Liveness: poll `getState()` until != UNDEFINED, ≤5000 ms.
3. If not IDLE: `STATE:ENTERING_IDLE`, `forceIdle(3000)`, then `safe_delay(200)`.
4. Request `ENCODER_INDEX_SEARCH`; poll ≤3000 ms (plus credited fault-report time) for state 6. After 500 ms, if still IDLE, `reportFault()` once, then `clearErrors()` + re-request. On entry: `STATE:INDEX_SEARCH_ACTIVE`.
5. Wait for return to IDLE, ≤30000 ms. **The axis returns to IDLE after both a successful and a failed procedure, so reaching IDLE proves nothing** (`:582-584`).
6. **Verify `axis0.procedure_result`**: `>0` = failure; `<0` = unreadable → WARN only, continue (`docs/adr/0003`). If the loss counter changed since step 1, return failed with the frame unreferenced (exit 9): the ODrive restarted and reports IDLE and a fresh `procedure_result` for a search it never finished. The comparison and the write run with no `idle()` between them. Otherwise `_frameValid = true` (`:628`): the search completed. From here only a motor-power loss clears it (`invalidateFrame()`, #132), and exit 10 checks for that.
7. `safe_delay(300)` encoder settle.
8. **No datum:** `WARN: Frame referenced, no datum; settle skipped, run M751 to set the zero`, then wait for the freewheeling chuck to coast below 0.05 turns/s, at most `SPINCOATER_COAST_TIMEOUT_MS` (10 s, provisional until #80 measures the coast-down; a failed read counts as still turning, and a timeout carries on, so `OK: FRAME_REFERENCED` can arrive with the chuck still turning). Return "referenced with no datum" (or failed, exit 10, if a motor-power loss cleared the frame meanwhile): no settle, no `TELEM:`, and `M752` prints `OK: FRAME_REFERENCED` (`docs/adr/0026` D2). `M752` never adopts a datum.
9. **Frame normalization:** `feedbackStable()` must succeed; whole turns are then dropped from `_homePos` so the settle is a sub-turn move (gotcha 20).
10. `STATE:HOME_SETTLE`; switch to POSITION/TRAP_TRAJ, `vel_limit 0.25` rev/s (~15 RPM), accel/decel 0.5.
11. Arm closed loop, poll ≤2000 ms.
12. `t 0 <_homePos>` — trapezoidal move **to the saved datum**, poll ≤8000 ms for `|pos-_homePos| < 0.003` turns (1.08°) and `|vel| < 0.05`. The first reading that meets both **passes** the home, and only a motor-power loss takes that back (exit 10).
13. **Stand still, motor on** (#616). On the braking ramp the pass can come 0.9° early with the chuck still turning at up to 18°/s. So the motor stays on until the last 6 good readings (`SPINCOATER_STILL_READS`, about 0.33 s) all lie within 0.0005 turns (`SPINCOATER_STILL_TURNS`, 0.18°) of the datum and of each other. At most 2 s after the pass (`SPINCOATER_STILL_MAX_MS`) and never past the 8 s of step 12; then it goes on in any case, so a chuck that hunts or sticks short still passes. A lost reading neither counts nor clears the run. The drive's speed is not asked here, because its noise at standstill has never been measured. Above 4096 turns both limits are two float steps of the position (0.35° up to 8192 turns), until #80 ends the large turn counts.
14. Unwind: `idleAndRestoreVelocityMode()`. From here nothing holds the chuck.
15. **Angle at rest** (#616, only after a pass): a reading every 50 ms until 6 of them differ by at most the same 0.0005 turns, at most 1 s (`SPINCOATER_REST_MAX_MS`). The last good one is the angle at rest: `DATA: HomeSettleErr=<deg> deg`, then at most one `WARN:` (table below). After a failed settle one reading is taken for `TELEM:`, as before.
16. Position report `TELEM: RPM= POS= DEG=`, from that same reading.
17. `OK: INDEX_COMPLETE` or `ERR: INDEX_INCOMPLETE -- datum not reached`.

The rules of steps 12, 13 and 15 are in `Marlin/src/feature/spincoater_core.h`, in plain C++. `tools/spincoater_host_test.py` runs them, and steps 12 to 17 cut out of `spincoater.cpp`, against a simulated chuck. Nothing of #616 has run on the machine yet.

| Step 15 ended with | Line after `HomeSettleErr` |
|---|---|
| 6 still readings, 0.18° or less | none |
| 6 still readings, more than 0.18° | `WARN: Chuck rests <n> deg from the zero angle (goal 0.18)` |
| good readings, but not 6 still ones, at any angle | `WARN: Chuck not at rest yet, last read <n> deg from the zero angle` |
| no good reading | `WARN: Angle at rest not readable`, and no `HomeSettleErr` |

The home stays a success in all four. The motor's magnets may pull the chuck away once it is off, and nobody has measured yet how close it can rest.

**Every failure exit of `doIndexHome()`:**

| # | Condition | Emitted | Source | Unwind | Frame after |
|---|---|---|---|---|---|
| 1 | ODrive silent 5 s | `ERR: ODrive not responding` | `:524-531` | **none** | unreferenced |
| 2 | Cannot reach IDLE in 3 s | `ERR: Could not confirm ODrive IDLE...` + `ERR: Could not enter IDLE before index search` | `:424`, `:536-538` | forceIdle already attempted | unreferenced |
| 3 | Never entered state 6 | `ERR: Index search never started, state=<n>` + fault dump | `:571-581` | `forceIdle()` | unreferenced |
| 4 | Search ran >30 s | `ERR: Index search timeout (30s)` + fault dump | `:587-595` | `forceIdle()` | unreferenced |
| 5 | `procedure_result > 0` | `ERR: Index search failed, procedure_result=<n>` + fault dump | `:602-608` | `forceIdle()` | unreferenced |
| 6 | No stable position read before settle (a datum exists) | `ERR: No stable position read before settle -- refusing to move` | `:674-677` | `forceIdle()` | referenced |
| 7 | Arm refused in 2 s | `ERR: Could not enter closed loop -- return to datum skipped` + fault dump | `:748-752` | `idleAndRestoreVelocityMode()` | referenced |
| 8 | Settle timeout 8 s | `DATA: HomeSettle timeout (8s)` + one of two `datum PRESERVED` lines + `TELEM:` + `ERR: INDEX_INCOMPLETE -- datum not reached` | `:780-805`, `:831` | `idleAndRestoreVelocityMode()` | referenced |
| 9 | Motor-power loss while the search ran (the loss counter changed, #132) | nothing of its own: the firmware's `MOTOR POWER LOST` line came first, and the frame was already cleared at entry, so no frame `WARN:` | `:622` | **none** (the ODrive was seen IDLE) | unreferenced |
| 10 | Motor-power loss after the search completed (#132): checked at the no-datum return, before the settle starts, and after the settle | `WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG` (printed by the loss); after the settle also `TELEM:` + `ERR: INDEX_INCOMPLETE -- datum not reached`, even if the settle loop saw the datum, and with no `HomeSettleErr` and none of the #616 `WARN:` lines | `:665`, `:723`, `:828` | **none** before the settle, `idleAndRestoreVelocityMode()` after it | unreferenced |

"Referenced with no datum" (step 8) is not a failure: it returns before exit 6 and ends `M752` with `OK: FRAME_REFERENCED` (`M751_M752.cpp:68`). Until #45 it was an exit, `ERR: No valid home datum -- refusing settle. Run M751 (Set Home).`, which failed every cold `M752`.

**Only exit 8 and exit 10's after-settle check emit `INDEX_INCOMPLETE`**; the other exits return before it. A loss that kills the link usually shows first as exit 1, 3, 4, 6, 7 or 8, since an unpowered ODrive answers nothing. M752 supplies the universal terminal marker `ERR: INDEX_HOME_FAILED` on all ten (`M751_M752.cpp:71`). **Ordering trap:** on exit 8 the operator sees `ERR: INDEX_INCOMPLETE` immediately followed by `ERR: INDEX_HOME_FAILED` — two error lines for one failure.

**Terminal markers:** `OK: INDEX_COMPLETE` (settled) / `OK: FRAME_REFERENCED` (referenced, no datum, #45) / `ERR: INDEX_HOME_FAILED` (always, on any failure) / additionally `ERR: INDEX_INCOMPLETE` on exit 8 only / **none** if the boot failed or the low-head guard refused it.

##### M753 — UART diagnostic

`M753.cpp` — **untouched by the entire PR stack.** Sends `r vbus_voltage\n` on Serial2 and dumps every byte for up to 2000 ms, printing `DIAG:` lines only. It uses raw `SPINCOATER_SERIAL` directly, does **not** go through the strict parsers, and emits no `STATE:`/`OK:`/`ERR:` tokens — so neither UI's spincoater panel reacts to it beyond logging. It calls `Spincoater::init()` only; it never boots, never touches the datum, never moves the chuck. **This makes it the correct first command on a cold bench.**

##### M754 — ODrive configuration dump (read-only)

Merged with PR #70. Reads a fixed list of ODrive properties and prints them in one block, one `echo:SPIN CFG: <property> = <raw reply>` line each (`M754.cpp`). The list covers the encoder reference (whether the encoder is index-referenced for *position*), and since issue #201 also the index search lock-in (`axis0.config.calibration_lockin.*`; `vel` is in erev/s, so the chuck turns at `|vel| * 60 / 7` RPM, which is what ADR-0017's 120 RPM rule needs), the DC bus and regen limits (`config.dc_max_negative_current`, `config.max_regen_current`, the bus trip levels, `config.brake_resistor0.*`, `axis0.config.I_bus_hard_min`/`_max`, `axis0.config.motor.current_soft_max`, `vbus_voltage`, `ibus`), the last fault (`axis0.active_errors`, `axis0.disarm_reason`, never cleared) and the axis watchdog (`axis0.config.enable_watchdog`, `watchdog_timeout`, for #81). Lines starting `---` are section headings. Each query can wait 500 ms; on a healthy link the dump takes well under a second, and if the three firmware-version reads all go unanswered it stops there (1.5 s on a dead link); an intermittent link can cost up to 500 ms per property, about 18 s for all 37. It exists because the ODrive's native USB link failed on 2026-08-13 (`error -71`) while the Serial2 link stayed healthy, so run-sheet Task 2 — and with it issue #46 — can be answered over UART. It is read-only: it moves nothing, writes no datum and sends only `r` queries (`docs/adr/0004`). Neither UI parses `CFG:`; read the console. The values are recorded in `ODRIVE_CONFIG.md`.

#### `reportFault()` output shape

`spincoater.cpp:395-413`. Always four lines, read **before** any `clearErrors()` (gotcha #23):
```
echo:SPIN ERR: fault @ <context>
echo:SPIN DATA: procedure_result=<raw or <no reply>>
echo:SPIN DATA: active_errors=<raw or <no reply>>
echo:SPIN DATA: disarm_reason=<raw or <no reply>>
```
Contexts in use: `closed-loop entry timeout`, `full calibration timeout`, `closed-loop refused after full calibration`, `index search request refused (axis stayed IDLE)`, `index search never entered state 6`, `index search timeout`, `index search procedure_result != 0`, `closed-loop arm refused before settle`.

#### Datum Model

| Symbol | Where | Meaning |
|---|---|---|
| `_homePos` | `spincoater.cpp:37` | Absolute ODrive encoder position in **turns** at which the operator's 0° is defined |
| `_datumSet` | `spincoater.cpp:54` | True once a *meaningful* reference exists. While false, `_homePos` is its 0.0f initial value or a stale leftover and `getHomePos()` must not be trusted |
| `_frameValid` | `spincoater.cpp:64` | True while the encoder frame is index-referenced, so `pos_estimate` modulo one turn means a fixed chuck angle (#45, `docs/adr/0026` D1). False after a reset: the ODrive does not index-search on power-up. Also cleared by a motor-power loss, which power-cycles the ODrive (`invalidateFrame()`, #132). Tracked apart from `_datumSet`: a datum can exist in an unreferenced frame (after a failed search) and the frame can be referenced with no datum (after a cold `M752`) |

All three are file-scope statics in RAM (gotcha #19). Accessors: `getHomePos()` (`:912`), `isDatumValid()` (`:914`), `getDegreesFromHome()` (`:902` — **defined but never called anywhere in the firmware**; grep-verified dead code). `isFrameValid()` (`:216`, #132) reads `_frameValid`; `M750` uses it for the `H0` warning.

**Every write site — exhaustive (grep-verified):**

| Line | Write | Guard |
|---|---|---|
| `:229` | `_frameValid = false` | `invalidateFrame()`, from `motor_power::task()` on a motor-power loss (#132). Also clears `_ready` and bumps the loss counter `_frameLossCount`; leaves `_homePos` and `_datumSet` alone |
| `:516` | `_frameValid = false` | `doIndexHome()` entry. Every exit before the search is confirmed complete leaves it false: a failed search clears the frame (lead, 2026-11-28) |
| `:628` | `_frameValid = true` | `doIndexHome()`, after the search returned to IDLE, `procedure_result` read 0 or was unreadable (`docs/adr/0003`), and the loss counter still equals its snapshot from the search's start (#132) |
| `:709` | `_homePos -= whole_turns` | `doIndexHome()` datum normalization (gotcha 20): drops whole turns only, so the angle is unchanged and `_datumSet` is not touched. Reached only with a valid datum (the no-datum case returns at `:666`) |
| `:881-882` | `_homePos = pos; _datumSet = true` | `doSetHome()` (M751, and `M750 H1`'s fallback), after the frame gate, `feedbackStable()`, the velocity gate and a second frame check with no `idle()` before the write (#132) |

`boot()` writes none of them since #45. Until then it wrote `_homePos = initPos` and `_datumSet = bootHomed && bootSettled` after its own index search and settle, so a cold `M751` turned the chuck to the index mark before capturing the operator's zero and a cold `M752` searched twice.

**ESTABLISHES a datum:** M751 on a stationary axis with a stable read, once the frame is referenced; `M750 H1`'s fallback `doSetHome()` **only if the cycle's index search completed and no datum existed** (`WARN: Index search done, no datum; adopting a first datum at the rotor, ...`). Since #45 no datum is ever adopted after a failed home: a failed search clears the frame, and `doSetHome()` is refused.

**PRESERVES an existing datum (never moves it):** a motor-power loss, which clears only the frame (`invalidateFrame()`, #132, until its bench step 1 says otherwise); `doIndexHome()` normal operation — the routine moves the *rotor* to `_homePos`, never `_homePos` to the rotor; every failure exit of `doIndexHome()`, the settle timeout included; M750's H1 block, which reads `isDatumValid()` after a failed home and prints `datum PRESERVED` (`M750.cpp:483-500`). Until #45 that block compared the `_homePos` value before and after and printed "a first datum was established" over a datum that had only been normalised; the comparison and the line are gone.

**REFUSES to datum:** M751 while the frame is not referenced, after a reset, a failed search or a motor-power loss (`ERR: Frame not referenced; run M752, then M751`); `M750 H1`'s fallback once a motor-power loss voided its search (#132); M751 on a moving axis; M751 on an unstable/unreadable position; `M752` with no datum (it references the frame, skips the settle and ends `OK: FRAME_REFERENCED`, never adopting one).

**What the frame flag does not see:** an ODrive power cycle that pin 43 does not report. Since #132 a motor-power loss clears `_frameValid` (gotcha 16), but only with the contactor's aux contact wired to pin 43: unwired, the watcher never arms, so on today's bench nothing changes. An ODrive power cycle that leaves the motor contactor alone (its own supply, a loose plug) is invisible as well. After any such event run `M752` by hand. Whether the datum survives a motor-power loss is #132's bench step 1; until it is run the firmware keeps the datum, and a failed step 1 would add the second `WARN:` variant of `docs/adr/0026`, which clears `_datumSet` too. `docs/adr/0026` has the rest of the design (#80, #54).

#### Spin Cycle Phases (Marlin)

Every `STATE:` token M750 and the spincoater layer can emit, in rough order of appearance. Failure states are marked.

| STATE token | Emitted by | Meaning / exit condition |
|---|---|---|
| `BOOTING` | `M750.cpp:238`, `M751_M752.cpp:34,50` | About to run the deferred `boot()` (first use, and the first M75x after a motor-power loss, #132): the link only, no motion |
| `WAITING_ODRIVE` | `spincoater.cpp:167` | Probing `r vbus_voltage`, 15 s budget |
| `INDEX_SEARCH_ACTIVE` | `spincoater.cpp:554` | Axis confirmed in state 6 |
| `CONNECTING` | `M750.cpp:271` | Polling `getState()`, 5 s budget |
| `ODRIVE_FOUND` | `M750.cpp:283` | A non-UNDEFINED state was read |
| `CALIBRATING` | `M750.cpp:294` | `ensureClosedLoop()` running (50 attempts / 90 s wall clock) |
| `FULL_CALIBRATION` | `spincoater.cpp:479` | Full motor+encoder calibration, ≤60 s, max 2 attempts |
| `CLOSED_LOOP` | `M750.cpp:299` | Armed |
| `RAMP_UP` | `M750.cpp:302` | Exits at `rpm × 0.98`; hard timeout `max(3×rise_s, 10 s)` |
| `RAMP_TIMEOUT` | `M750.cpp:336` | **FAILURE** — never reached 98% within the hard timeout |
| `RAMP_STALL` | `M750.cpp:348` | **FAILURE** — <50 RPM gain in 3 s while above 100 RPM |
| `MEASURING` | `M750.cpp:360` | Welford sampling at 100 ms for D seconds |
| `MEASURE_LINK_LOST` | `M750.cpp:137` | **FAILURE** — no successful `feedback()` for 3 s |
| `RAMP_DOWN` | `M750.cpp:376` | Exits at `|RPM| <= 6.0`; stop re-issued every 1000 ms |
| `DECEL_LINK_LOST` | `M750.cpp:417` | **FAILURE** — no successful `feedback()` for 3 s. Rotor may still be spinning |
| `DECEL_STALL` | `M750.cpp:435` | **FAILURE** — no 0.5 RPM of progress within `max(3×sink_s, 10 s)`. Disarms → freewheel |
| `SETTLING` | `M750.cpp:448` | 1 s active telemetry dwell |
| `STOPPED` | `M750.cpp:457` | Ramp-down complete |
| `HOMING` | `spincoater.cpp:520` | `doIndexHome()` entered |
| `ENTERING_IDLE` | `spincoater.cpp:535` | Axis was not IDLE; `forceIdle(3000)` running |
| `HOME_SETTLE` | `spincoater.cpp:726` | **The chuck is moving** — trap-traj back to `_homePos`, 8 s watchdog, motor on until it stands (#616). Not printed when there is no datum (#45) |

Removed by this stack and no longer emitted anywhere: `STATE:INDEX_SETTLE` (renamed `HOME_SETTLE`) and `STATE:INDEX_FOUND_INSTANT` (deleted in `092baf8` — it used to report a refused index search as success). Both keys were dropped from both UIs' `stateMap` in #178 (2026-10-20). `STATE:INDEX_SEARCH_BOOT`, `STATE:INDEX_SETTLE_BOOT` and `DATA: InitialPos` went with the boot search in #45 (`docs/adr/0026`); #351 removed them from both UIs, which show a board on older firmware printing them as `State: <token>`.

#### Serial Protocol Reference (authoritative)

Every line the Marlin spincoater layer emits is wrapped as `echo:SPIN <PREFIX>`. This is the contract both UIs parse — line numbers re-grepped against `spincoater.cpp`, `M750.cpp`, `M751_M752.cpp`, `M753.cpp` at main `5647e2d` (2026-10-21).

**Prefixes:** `STATE:` phase transitions · `OK:` success · `ERR:` failure · `WARN:` non-fatal but registration-relevant (new in this stack; both UIs show each one in a warning row under the phase bar and never let it change the phase, and the Touch UI also toasts it, gotcha #17) · `DATA:` key=value results · `TELEM:` live telemetry · `DIAG:` M753 only.

**`OK:` lines**

| Line | Emitted by | Meaning |
|---|---|---|
| `OK: READY` | `spincoater.cpp:209` | `boot()` completed: the Vbus probe passed and VELOCITY/VEL_RAMP mode was written. Since #45 it implies no index search, no settle and no datum |
| `OK: Cycle — RPM=… DUR=…s RISE=…s SINK=…s HOME=ON/OFF` | `M750.cpp:206-210` | Parameter echo, not a result |
| `OK: HOME_SET` | `spincoater.cpp:894` | **Terminal, M751 success** |
| `OK: INDEX_COMPLETE` | `spincoater.cpp:830` | **Terminal, M752 success** — rotor reached the datum within 1.08°. Where it rests is in `HomeSettleErr` (#616) |
| `OK: FRAME_REFERENCED` | `M751_M752.cpp:68` | **Terminal, M752 success with no datum** (#45, `docs/adr/0026` D2): the search completed, the frame is referenced, the settle was skipped. Run `M751` to set the zero. Both UIs handle it since #286 |
| `OK: CYCLE_COMPLETE` | `M750.cpp:518` | **Terminal, M750 success** |

**`ERR:` lines — terminal markers first**

| Line | Emitted by | Meaning |
|---|---|---|
| `ERR: HOME_SET_FAILED` | `M751_M752.cpp:44` | **Terminal** — M751 failed |
| `ERR: INDEX_HOME_FAILED` | `M751_M752.cpp:71` | **Terminal** — M752 failed (any of ten exits). Not printed when the search completed with no datum (`OK: FRAME_REFERENCED`, #45) |
| `ERR: INDEX_INCOMPLETE -- datum not reached` | `spincoater.cpp:831` | Settle-timeout exit only; always followed by `INDEX_HOME_FAILED` |
| `ERR: CYCLE_COMPLETE_NO_HOME — rotor parked off datum, angular registration unverified` | `M750.cpp:516` | **Terminal** — cycle ran, H1 home did not settle (failed, or no datum to settle to) |

**`ERR:` lines — diagnostic**

| Line | Emitted by |
|---|---|
| `ERR: All values must be > 0` | `M750.cpp:186` |
| `ERR: SPIN_LID_OPEN -- lid not commanded closed (servo 1 at <n> deg); send M280 P1 S115 first` | `M750.cpp:226-228` (#192; no terminal marker follows, gotcha 26) |
| `ERR: SPIN_RPM_MAX -- target <n> RPM is above the limit of 1500 RPM` | `M750.cpp` (#567; no terminal marker follows, gotcha 33) |
| `ERR: SPIN_HEAD_LOW -- <why>` | `rmr_guards.cpp`, from `M750` and `M752` (#567; no terminal marker follows, gotcha 33) |
| `ERR: SPIN_NO_POWER -- no motor power (E-stop, contactor or the wire to pin 43)` | the same place, only with `RMR_MOTOR_POWER_REQUIRED` (#569, off; no terminal marker follows, gotcha 16) |
| `ERR: ODrive boot failed — check wiring and power` | `M750.cpp:196` |
| `ERR: ODrive boot failed` | `M751_M752.cpp:29,45` |
| `ERR: ODrive not detected (15s timeout)` | `spincoater.cpp:187` |
| `ERR: Index search timeout (30s)` | `spincoater.cpp:590` (M752 and M750 H1; its boot emitter went with #45) |
| `ERR: ODrive not responding (5s)` | `M750.cpp:225` |
| `ERR: ODrive not responding` | `spincoater.cpp:527` |
| `ERR: Could not enter closed loop (50 attempts)` | `spincoater.cpp:452` |
| `ERR: Closed-loop entry timeout (90s)` | `spincoater.cpp:457` |
| `ERR: Axis will not arm after 2 full calibrations` | `spincoater.cpp:473` |
| `ERR: Full calibration timeout (60s)` | `spincoater.cpp:491` |
| `ERR: Failed to enter closed-loop` | `M750.cpp:244` |
| `ERR: Ramp-up timeout — reached <n> of <n> RPM` | `M750.cpp:289-291` |
| `ERR: RPM stalled at <n> — target <n> unreachable` | `M750.cpp:300-303` |
| `ERR: No ODrive telemetry for 3s during measure -- link lost` | `M750.cpp:106` |
| `ERR: No telemetry samples during measure -- statistics unavailable` | `M750.cpp:159` |
| `ERR: Measure phase aborted -- stopping spin` | `M750.cpp:326` |
| `ERR: Ramp-down aborted, no ODrive telemetry for 3s -- last seen <n> RPM; rotor may still be spinning` | `M750.cpp:370-372` |
| `ERR: Ramp-down stalled at <n> RPM -- not decelerating` | `M750.cpp:388-390` |
| `ERR: Could not confirm ODrive IDLE -- axis may still be executing` | `spincoater.cpp:424` |
| `ERR: Could not enter IDLE before index search` | `spincoater.cpp:537` |
| `ERR: Index search never started, state=<n>` | `spincoater.cpp:576-577` |
| `ERR: Index search failed, procedure_result=<n>` | `spincoater.cpp:604-605` |
| `ERR: No stable position read before settle -- refusing to move` | `spincoater.cpp:675` |
| `ERR: Could not enter closed loop -- return to datum skipped` | `spincoater.cpp:749` |
| `ERR: Frame not referenced; run M752, then M751` | `spincoater.cpp:847` (`doSetHome()`, then `M751` prints `ERR: HOME_SET_FAILED`); `M750.cpp:506` (H1 failed with no datum, then `ERR: CYCLE_COMPLETE_NO_HOME`). #45 |
| `ERR: Could not obtain a stable ODrive position -- home NOT set` | `spincoater.cpp:858` |
| `ERR: Refusing to set home, axis moving at <n> RPM` | `spincoater.cpp:866-868` |
| `ERR: Fallback home failed — manual intervention required` | `M750.cpp:487` |
| `ERR: fault @ <context>` | `spincoater.cpp:397-398` |

**`WARN:` lines: 16 in total since #616; both UIs show them in the spincoater panel's warning row (gotcha #17)**

| Line | Emitted by | Meaning |
|---|---|---|
| `WARN: Could not read axis0.procedure_result -- index result unverified` | `spincoater.cpp:611` | `getProcedureResult()` returned -1 → unverified, **not** failed (`docs/adr/0003`); the frame is still marked referenced |
| `WARN: Frame referenced, no datum; settle skipped, run M751 to set the zero` | `spincoater.cpp:639` | The search completed and no datum exists (#45). Followed by `OK: FRAME_REFERENCED` in `M752`, or by the H1 block's lines in `M750` |
| `WARN: Settle failed — datum PRESERVED at <n> turns; rotor stopped <n> deg away` | `spincoater.cpp:797-801` | Operator datum intact |
| `WARN: Settle failed — datum PRESERVED (rotor position unreadable)` | `spincoater.cpp:804` | Operator datum intact |
| `WARN: Chuck rests <n> deg from the zero angle (goal 0.18)` | `spincoater.cpp`, `doIndexHome()` | The home passed and the chuck stands, but more than 0.18° off (#616). It can come on every layer until the bench shows how close the chuck can rest. What counts is that the angle is the same each time |
| `WARN: Chuck not at rest yet, last read <n> deg from the zero angle` | the same place | The home passed, but within 1 s after the motor went off there were not 6 still readings: the chuck still moves, or too many readings were lost to tell (#616) |
| `WARN: Angle at rest not readable` | the same place | The home passed, but no reading came after the motor went off (#616). No `HomeSettleErr` for this home. If the link was already dead when the motor went off, `ERR: Could not confirm ODrive IDLE` comes first: the motor may still be on |
| `WARN: Index search done, no datum; adopting a first datum at the rotor, run M751 to set your intended zero` | `M750.cpp:483` | H1 path: the search completed with no datum; precedes the fallback `doSetHome()` (#45) |
| `WARN: Index homing failed — datum PRESERVED at <n> turns (not re-datuming)` | `M750.cpp:498-500` | H1 path, the home failed, datum intact |
| `WARN: Fallback home set OK` | `M750.cpp:485` | H1 fallback succeeded |
| `WARN: Frame not referenced; DEG is unreferenced until M752` | `M750.cpp:264` | `H0` cycle while the frame is not referenced (after a reset, a failed search or a motor-power loss), after the parameter echo. `H1` is not warned: its search references the frame before the cycle ends (#132) |
| `WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG` | `spincoater.cpp:230` | `invalidateFrame()`, from `motor_power::task()`, after the `MOTOR POWER LOST` line, only if the frame was referenced. Needs `SPINCOATER` and `MOTOR_POWER_SENSE`. The datum is kept. Its text cannot match the UIs' `/MOTOR POWER LOST/` (#132) |
| `WARN: G28_LID_HELD: chuck still turning at <n> RPM after 30 s; lid left at <n> deg. Open it with M280 P1 S30 once the chuck has stopped` | `spincoater.cpp:990-992` | `G28` (#362): the chuck still read above 6 RPM at the end of the 30 s wait; the lid stays where it was and the other axes home. Printed during a `G28`, not an M75x, so the warning row holds it until the next spincoater command's first line |
| `WARN: G28_LID_HELD: chuck speed unreadable; lid left at <n> deg. Open it with M280 P1 S30 once the chuck is seen stopped` | `spincoater.cpp:999-1000` | `G28` (#362): no consistent speed read (link down, ODrive unpowered or booting); unreadable is never stopped (gotcha 24), so the lid stays where it was |
| `WARN: G28_LID_HELD: <why>; lid left at <n> deg` | `rmr_guards.cpp` | `G28` without Z (#567, gotcha 33): Z not homed, a Z crash latched, or the head low; the lid stays where it was and the other axes home |
| `WARN: LID_CHUCK_UNKNOWN: chuck speed unreadable; the lid opens anyway. Look at the chuck` | `rmr_guards.cpp` | `M280 P1` that opens the lid (#576, gotcha 33): no consistent speed read at the first check, and the chuck not last read as turning (#598). It opens the lid all the same; no page faults a run on it |

Removed by #45 (`docs/adr/0026`, Removed lines): the four boot `WARN:` lines (`datum established at the index mark on boot`, `boot settle did not reach the index mark`, `boot index search did not complete`, `could not read a consistent initial position`) and `procedure_result unreadable -- boot index search UNVERIFIED`; the unreachable `Settle failed and no datum existed — establishing one at pos=<n>` and its `run M751 to set your intended zero`; `Index homing failed; a first datum was established at <n> turns ...`, which the value comparison could print over a normalised operator datum; and `Index homing failed and no datum set — attempting fallback set-home`, since a failed search now clears the frame and leaves no fallback to attempt. The boot `ERR:` lines went too (`Could not start index search`, `Boot index search failed`, `Could not arm for boot settle`, `Boot settle did not converge in 8s`), as did `ERR: No valid home datum -- refusing settle. Run M751 (Set Home).` and the two unreachable settle-timeout `ERR:` lines (`Could not read ODrive position after settle failure`, `Refusing to establish datum, axis still moving at <n> RPM`).

**`DATA:` keys**

| Key | Emitted by | Units / meaning | UI card |
|---|---|---|---|
| `Vbus` | `spincoater.cpp:177` (strict-parsed at `:176`), `M750.cpp:288` (**unvalidated**) | Volts | Bus voltage |
| `Samples` | `M750.cpp:167`, `:160` | count | Samples |
| `MeanRPM` | `M750.cpp:168` | RPM | Mean |
| `StdDevRPM` | `M750.cpp:169` | RPM (population σ) | Std dev |
| `MinRPM` / `MaxRPM` / `Range` | `M750.cpp:170-172` | RPM | Min / Max / Range |
| `accel` / `decel` | `M750.cpp:211-212` | rev/s² — one line, two keys | — |
| `HomePos` | `spincoater.cpp:884` | turns | Home position (angle within one turn) |
| `HomeSettleErr` | `spincoater.cpp`, `doIndexHome()` | degrees from the datum, no sign, **at rest with the motor off** (#616). Until #616 it was the angle at the moment the motor was turned off, with the chuck still moving. The side is in the `DEG` of the `TELEM:` that follows | — (Run Log column) |
| `procedure_result` / `active_errors` / `disarm_reason` | `spincoater.cpp:404-411` | raw ODrive strings, or `<no reply>` | — |

**Irregularities a UI author must know:**
- `echo:SPIN DATA: HomeSettle timeout (8s)` (`spincoater.cpp:781`) is `DATA:`-prefixed but has **no `key=value`**, so it does not match the UIs' `/DATA:\s*(\w+)=(.*)/` regex. It is semantically an error, not data.
- `DATA: accel=… decel=…` is a single line carrying two keys; the regex captures only the first.
- On a dead link the M750 Vbus line degenerates to `echo:SPIN DATA: Vbus=V`, which both UIs render as the literal string `NaN`.
- `DegFromHome` is a **key the firmware never emits**. Both UIs used to key their Home card on it; since 2026-10-20 (issue #47) the card is driven by `DATA: HomePos=` (M751; until #45 also `DATA: InitialPos=` from the boot settle, which the UIs stopped reading in #351), the datum in absolute multi-turn turns, and shows the angle within one turn, `((x % 1) + 1) % 1 * 360`. The firmware prints a float to 2 decimals (`serial_base.h:181,198`), so the card is good to ±1.8°, and its unit says so. The firmware's `start` banner and a Web Serial connect blank the card, since a reset loses the RAM datum (gotcha 19), and so do `WARN: Frame referenced, no datum` and `OK: FRAME_REFERENCED`, which catch a reset the page missed (a bridge restart); a bridge connect, which resets nothing, and `STATE:BOOTING` do not, since after #132 a motor-power loss re-probes the link through `boot()` with the datum kept (#351).
- On the zero-sample measure path only `Samples=0` is emitted, and on the `MEASURE_LINK_LOST` path not even `Samples`. The stat cards used to keep the **previous** cycle's numbers on both paths; since 2026-10-20 both UIs blank the six RPM cards on `STATE:CONNECTING` (issue #47), so those paths show dashes.

**`TELEM:`**
```
echo:SPIN TELEM: RPM=<val> POS=<val> DEG=<val>
```
Rate-limited to 200 ms during RAMP_UP / RAMP_DOWN / SETTLING (`M750.cpp:34,51`), emitted per sample (100 ms) during MEASURING, and once each at the end of `doIndexHome()` and `doSetHome()`. `RPM` = `vel × 60`; `POS` = raw encoder turns; `DEG` = `fmod((pos − _homePos) × 360, 360)` normalized to [0, 360). **`DEG` is only meaningful when `isDatumValid()` is true** — nothing in the telemetry line says whether it is.

**`DIAG:`** — M753 only. Not a `STATE:`/`OK:`/`ERR:` producer; neither UI's spincoater panel reacts to it beyond logging.

#### Every bounded wait and its timeout

Nothing in the subsystem can hang forever at the stack tip — that was the point of PR #57.

`spincoater.cpp`: stale-flush dwell 50 ms (`:163`) · boot Vbus probe **15000 ms** (`:170`) · boot post-IDLE dwell 100 ms (`:204`) · `readRaw()` reply **500 ms** (`:251`) · `feedback()` reply **200 ms** (`:286`) · `feedbackStable()` **3 attempts** ≈1.35 s worst case (`:328-347`) · `clearErrors()` drain 50 ms (`:379`) · `forceIdle()` **3000 ms** default (`:415`, `spincoater.h:141`) · `ensureClosedLoop()` **50 attempts** (`:451`) and **90000 ms** wall clock (`:456`) · full-calibration cap **2 calibrations** (`:472`) · full-calibration completion **60000 ms** (`:490`) · `doIndexHome()` liveness **5000 ms** (`:526`) · enter IDLE **3000 ms** (`:536`) · index search enters state 6 **3000 ms + extraWindow** (`:549`) · index search completes **30000 ms** (`:589`) · encoder settle 300 ms (`:630`) · no-datum coast wait **`SPINCOATER_COAST_TIMEOUT_MS` 10000 ms, provisional** until #80 measures the coast-down (`:651`; `feedback()` every 50 ms until `|vel| < 0.05` turns/s) · closed-loop arm **2000 ms** (`:742`) · trap-traj settle **8000 ms** (`:765`), success window `<0.003` turns and `<0.05` rev/s (`:769`) · chuck stands still, motor on, **`SPINCOATER_STILL_MAX_MS` 2000 ms** inside those 8000 (#616) · angle at rest, motor off, **`SPINCOATER_REST_MAX_MS` 1000 ms** (#616) · `G28` lid check (#362): one `feedbackStable()` (about 0.75 s on a dead link), then while the chuck turns above 6 RPM a poll every 250 ms for at most **`SPINCOATER_G28_STOP_WAIT_MS` 30000 ms, provisional** (`:970`), and the same wait in `M280 P1` before it opens the lid (#576). Since #45 `boot()` has no index search, arm or settle wait.

`M750.cpp`: telemetry rate limit 200 ms (`:34`) · measure sample interval 100 ms (`:84`) · **measure telemetry liveness 3000 ms** (`:105`) · CONNECTING **5000 ms** (`:224`) · ramp-up hard timeout `rise_s × 3000`, **floor 10000 ms** (`:271-272`) · ramp-up stall window **3000 ms** with <50 RPM gain, gated on `>100` RPM (`:298-299`) · ramp-down no-progress timeout `sink_s × 3000`, **floor 10000 ms** (`:350-351`) · ramp-down exit threshold `|RPM| <= 6.0` (`:358`) · stop re-issue every **1000 ms** (`:363`) · **ramp-down telemetry liveness 3000 ms** (`:369`) · progress increment 0.5 RPM (`:383`) · SETTLING dwell 1000 ms (`:407`).

`M753.cpp`: diagnostic byte collection **2000 ms** (`:49`) — unchanged.

**Worst-case blocking time for one M750** is roughly boot (15 s, the Vbus probe; until #45 it also held a 5 + 30 + 2 + 8 s index search and settle) + closed-loop 90 s + ramp-up `max(10 s, 3×rise)` + measure `D` s + ramp-down `max(10 s, 3×sink)` + settle 1 s + index home (5+3+3+30+2+8+1 s with a datum, or 5+3+3+30+10 s with the no-datum coast wait). All bounded.

#### Implementation Files
- `Marlin/src/gcode/control/M750.cpp` — spin cycle handler
- `Marlin/src/gcode/control/M751_M752.cpp` — datum set + index home handlers
- `Marlin/src/gcode/control/M753.cpp` — UART diagnostic (probes ODrive Serial2 link)
- `Marlin/src/feature/spincoater.h` — ODrive communication namespace declaration (28 exported functions)
- `Marlin/src/feature/spincoater.cpp` — ODrive Serial2 raw ASCII communication layer
- Modified: `pins_RAMPS_14_RMR.h` (J_MIN_PIN 17→23), `gcode.cpp` (`:972-975`, four cases), `gcode.h` (`:1132-1135`), `Configuration_adv.h` (`SPINCOATER` flag `:3506` **and** `EMERGENCY_PARSER` `:2454`, enabled *for* the spincoater), `MarlinCore.cpp` (`kill()` `safeStop()` `:916` and disarm `:922`, `setup()` `startupSafetyDisarm()` `:1308`), `ini/features.ini:255` (build-src-filter registration for all four source files)

#### Feature Flag
`#define SPINCOATER` in Configuration_adv.h. All spincoater code is conditional — removing this define removes all spincoater functionality from the build. Note that `EMERGENCY_PARSER` is a **separate** define and does not disappear with it.

#### ODrive Boot Sequence (`spincoater.cpp:157-212`)

`boot()` runs on the first M750/M751/M752 call, and again on the first after a motor-power loss, which clears `_ready` (`invalidateFrame()`, #132). **M753 does not boot** — it calls `Spincoater::init()` only. Since #45 (`docs/adr/0026` D1) it brings the link up and nothing else: no index search, no settle, no chuck motion, and no write to `_homePos`, `_datumSet` or `_frameValid`.

0. **`init()`** — `Serial2.begin(115200)` if not already open, then a stale-buffer flush: send a bare newline, `flush()`, `safe_delay(50)`, drain everything waiting (`:151-154`).
1. **`STATE:WAITING_ODRIVE`** — probe `r vbus_voltage` in a 15 s loop. The reply is **strict-parsed and must be > 1.0 V** (`:166`); a garbled reply no longer counts as "found". Success emits `DATA: Vbus=<raw>V`. Failure → `ERR: ODrive not detected (15s timeout)`, `boot()` returns **false** and the calling M-code aborts.
2. Request IDLE, `safe_delay(100)`, then write VELOCITY control mode and VEL_RAMP input mode (`:193-197`). `M750` never sets the input mode and its `v` command sets only the control mode, so the spin ramp depends on this write.
3. **`OK: READY`**, `_ready = true` (`:199-200`). It means the link is up, nothing more: the frame is not referenced and no datum exists until `M752` and `M751` run.

Until #45, `boot()` also ran an index search (`STATE:INDEX_SEARCH_BOOT`) and a settle to the nearest whole turn (`STATE:INDEX_SETTLE_BOOT`, `DATA: BootSettleErr=`), then wrote `_homePos` and `_datumSet` from a stable read (`DATA: InitialPos=`) with one of four boot `WARN:` lines. A cold `M751` therefore turned the chuck before capturing the datum, and a cold `M752` searched twice.

**The ODrive *probe* is deferred; Serial2 itself is not.** `MarlinCore.cpp:1308` runs `Spincoater::startupSafetyDisarm()` during Marlin `setup()` — positioned **before** `SETUP_RUN(hal.init_board())` (`:1311`) — which calls `emergencyStop()` → `init()` → `Serial2.begin()` and transmits two `w axis0.requested_state 1` lines. **Pin 16 is therefore driven on every Mega power-on or reset**, including the DTR reset a browser triggers on connect. Issue #40.

#### E-Stop Path, End to End

1. `EMERGENCY_PARSER` is enabled (`Configuration_adv.h:2454`). The serial RX ISR pattern-matches `M112` and sets `EmergencyParser::killed_by_M112` **without the command entering the 4-slot queue** (`BUFSIZE 4`). That is the whole point: a blocking M750 never drains the queue.
2. Dispatch happens in `Temperature::task()`, reached from `idle()` and from `safe_delay()` (which calls it every ≤50 ms slice). Every cycle-level loop in `spincoater.cpp` and `M750.cpp` calls one or both. The two short reply-wait loops that do not call `idle()` poll the flag directly and break early (`spincoater.cpp:253`, `:288`), so worst-case added latency is one truncated reply wait, not a full 500 ms.
3. `kill()` (`MarlinCore.cpp:913`) runs, in order: `RmrRelays::allOff()` (`:914`, UV lamp and valve relays off, issue #131) → `disable_all_heaters()` → `Spincoater::safeStop()` (`:916` — September's cooperative-abort helper: zero velocity, a no-op until a boot succeeds, and again after a motor-power loss until the next boot, #132) → `cutter.kill()` → **`Spincoater::emergencyStop()` (`:922`)** → `Error:Printer halted. kill() called!` → `minkill(true)`.
4. `emergencyStop()` writes `w axis0.requested_state 1` **twice** with a `flush()` after each (~2.3 ms per write) and reads no reply. **The ODrive is DISARMED, not braked — the rotor freewheels** (gotcha #21). Coast-down time from full speed has **never been measured**.
5. `minkill(true)` (`MarlinCore.cpp:945`): ~600 ms message drain → `cli()` → ~250 ms → heaters off again → relays off again → `stepper.disable_all_steppers()` → **`for (;;) hal.watchdog_refresh();`**. The watchdog is deliberately *petted*, so the board **never self-resets**. The `hal.reboot()` branch is compiled out — it needs `HAS_KILL` or `SOFT_RESET_ON_KILL`, and neither is defined (no kill button is wired).

**Recovery is a hardware reset, never M999** (gotcha #6): reconnect the serial port in the UI (the ATmega16U2 bridge pulses RESET on DTR), press the board's RESET button, or power-cycle. On reboot, `setup()` drives the UV lamp and valve relays off before anything else, and `startupSafetyDisarm()` disarms the ODrive as early as the UART can transmit. **Recovery destroys the datum** — re-run M751 before any layer that depends on angular registration.

With `EMERGENCY_PARSER` enabled there is **no queued M112 handler at all** — `M108_M112_M410.cpp` is entirely `#if DISABLED(EMERGENCY_PARSER)`, and `gcode.cpp:607-608` compiles `case 108: case 112: case 410:` to a bare `break;`. An M112 reaching the queue would be silently discarded. The RX-path flag checked in `Temperature::task()` (`temperature.cpp:1880`) is the only path to `kill()`. That is fine in practice — the parser scans the RX stream, so M112 cannot actually arrive via the queue — but there is no second, redundant handler.

#### Where the firmware's tokens and the two HTML UIs currently DISAGREE

Both UIs carry functionally equivalent — not byte-identical — spincoater parsing. The consolidation (#106, 2026-09-14) cherry-picked #84's verdict-by-message-class commit into both: `spinMsg.startsWith('ERR:')` and `('OK:')` are now separate branches with an `errMap` (`RMR_Controller.html` ~`:1884`, `RMR_Touch.html` ~`:1775`), so a failure token can no longer be claimed by a success test, and **any** `ERR:` line sets the error phase (the Touch UI also toasts it). What is still open is tracked in issue #47 (UI) and #48 (Program Runner). Status per defect:

| # | Defect | Status 2026-10-20 |
|---|---|---|
| A | `HOME_SETTLE` has no `stateMap` key | **Fixed**: mapped to "Settling to datum..."; `STATE:` keys now match by longest key, so no shorter token can claim it |
| B | `ERR: HOME_SET_FAILED` contains `HOME_SET` | **Fixed** — renders as error phase "Could not set home datum" |
| C | `ERR: CYCLE_COMPLETE_NO_HOME` contains `CYCLE_COMPLETE` | **Fixed** — error phase "Cycle finished WITHOUT homing"; the Touch success toast fires only on `OK: CYCLE_COMPLETE` |
| D | `MEASURE_LINK_LOST`, `DECEL_LINK_LOST`, `DECEL_STALL` match nothing | **Fixed**: all three are mapped as error phases, and an unmapped state is shown as `State: <token>` instead of leaving the old phase on screen |
| E | `INDEX_INCOMPLETE` and `INDEX_HOME_FAILED` match nothing | **Fixed** — both mapped in `errMap` |
| F | Dead `stateMap` keys | **Fixed** 2026-10-20: `INDEX_SETTLE` and `INDEX_FOUND_INSTANT` are gone from both maps. `INDEX_SEARCH_BOOT` and `INDEX_SETTLE_BOOT`, which the firmware stopped emitting with #45 (ADR-0026), went in #351; a board on older firmware shows them as `State: <token>` |
| G | `WARN:` is entirely unhandled | **Fixed** 2026-10-20: each `WARN:` goes to a warning row under the phase bar and never to the phase; the Touch UI also toasts it. The row holds the WARNs of the command whose verdict is on screen: a terminal marker closes the command and the next command's first line clears the row, so the WARNs stay up through the M75x that printed them (since #45 `boot()` prints none). The console line is still plain RX text, and the Run Log journals it while logging is on |
| H | `ERR:` lines route to `logRx()`, not `logErr()` | **Fixed** 2026-10-20: a spincoater `ERR:` line goes through `logErr()`; `STATE:`, `OK:` and `WARN:` lines stay on `logRx()` |
| I | Stat cards go stale rather than clearing on an aborted measure | **Fixed** 2026-10-20: `STATE:CONNECTING`, which M750 emits once per cycle after the returns that run no cycle and before the measure, blanks the six RPM cards. Vbus and the Home card are left alone |
| J | `procedure_result`, `active_errors`, `disarm_reason`, `HomeSettleErr`, `accel` parse but hit no branch | **Open** — console log only; `CFG:` (M754) likewise |
| K | Both Program Runners advance on any bare `ok` | **Fixed 2026-10-20 (#48)**: an `ok` ledger in both pages gives each `ok` to the command that earned it, from any source including other bridge clients and buttons, and the runner advances only on its own line's (see the Program Runner bullet in [`ui/UI_REFERENCE.md`](../../ui/UI_REFERENCE.md)). It is no success check: gotcha #25 still applies. Since #180 the Process Sequencer does the same: each step waits for its own `ok` (see its Engine bullet there) |
| L | After M112 the firmware never sends another `ok` | **Fixed** 2026-10-20 (#48, PR #179): the firmware itself still never answers again after `M112`, but neither UI waits for it. The E-STOP button faults a running Process Sequencer (`seqFault`) and halts a running program with "Program halted: emergency stop (M112)" (`okLedgerLost`); an `M112` sent any other way halts it as "Program halted: M112 sent" |
| M | `STATE:STOPPED` / `OK: ABORTED` (the M410 cooperative abort, new 2026-09-14) are unmapped | **Fixed** 2026-10-20: `OK: ABORTED` has its own warn phase, "Aborted by operator" (the Touch UI also toasts it). It arrives after `STATE:STOPPED`, so it replaces the "Motor stopped" label. The Run Log still uses it to close its spin window |
| N | `ERR: SPIN_LID_OPEN` (#192, new 2026-11-28) shows only as the catch-all error phase, cut at 57 characters, and the Spin Coater block blamed a missing `CYCLE_COMPLETE` marker ("nothing shows the chuck stopped") although the chuck never started | **Fixed** 2026-11-28 (#286): `errMap` maps it to "Spin refused: lid not closed" (the Touch UI toasts it), a console line says the spin was refused before it started, and the Spin Coater block fails with that, without reopening the lid. A `uvLidClose` below 110 deg is warned under the field and before a spin above 120 RPM |
| O | `OK: FRAME_REFERENCED` (ADR-0026, printed once #45 lands) is unmapped: the phase stays at "Index search active...", the warning row is not closed, and `seqIndexHome()` fails the Homing block's default index step on every first Run All after a connect | **Fixed** 2026-11-28 (#286), before the firmware: a warn phase "Frame referenced, no datum: run M751", a `SPIN_TERMINAL` marker, and `seqIndexHome()` passes on it with a no-datum warning. The firmware prints it since #45. The boot keys and `DATA: InitialPos`, dead since #45, went in #351 (row F) |
| P | `ERR: SPIN_HEAD_LOW`, `ERR: SPIN_RPM_MAX`, `Lid refused:`, `UV LAMP OFF:` and `G28_LID_HELD` (#567, #362) | **Handled** from the start (#567, 2026-12-22): `errMap` labels them, the sender's block or program fails, the tracked lid angle and the lamp highlight follow the line (gotcha 33). `Lid refused:` for a turning chuck and `WARN: LID_CHUCK_UNKNOWN` (#576) needed no page change |
| Q | `ERR: SPIN_NO_POWER`, `UV refused:`, `Motor power not seen` and the `no motor power` forms of `Move refused:`, `Home refused:` and `Lid refused:` (#569) | **Handled** before a build prints them (2026-12-23): gotcha 16 has the rules |
