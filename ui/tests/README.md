# UI checks

Behavioral checks for the two browser UIs (`RMR_Controller.html` and `RMR_Touch.html`). They
exist because PR bodies in this repo make quantitative claims, such as "13 of 17 checks fail
before this change", and a claim nobody can re-run is not evidence.

```bash
node ui/tests/run.mjs        # all checks against the HTML files in ui/
node ui/tests/run.mjs -v     # the same, with each check's own output
```

Node 18 or newer. No dependencies, no install step, nothing to build.

On a Windows machine without Node, VS Code's bundled Electron runs the suite:

```bash
ELECTRON_RUN_AS_NODE=1 "$LOCALAPPDATA/Programs/Microsoft VS Code/Code.exe" ui/tests/run.mjs > out.txt 2>&1
```

`Code.exe` is a GUI-subsystem program, so redirect its output or nothing prints. Write
`out.txt` outside the repo, or it shows up as an untracked file.

`harness.mjs` runs **every** inline `<script>` of a page in one vm scope, in page order, the way
a browser does: the pre-paint theme applier, the main UI script, and the shared Run Log module
at the end of the page. (An earlier version took only the first script, which after the theme
work was the ten-line theme applier.)

## What they actually run

The shipped `<script>` is extracted from the HTML file and executed in a Node `vm` context under
a stub DOM, and then its **real functions** are called. Nothing is re-implemented, so a check
that passes is a statement about what ships.

Two things make that work:

- `let` and `const` at the top of a `<script>` live in the script's own lexical scope, not on
  the global object, so a test cannot reach them by property access. The harness appends
  `globalThis.__ev = (s) => eval(s)` to the same scope, and a direct `eval` sees those bindings.
  Tests use `ev('isConnected')` to read and `ev('isConnected = true')` to write.
- Elements register themselves in the stub when their `id` is assigned, so a test can reach an
  input the page built at runtime with `createElement`. The stub is also seeded from the markup,
  so defaults declared as HTML attributes (`checked`, `value`) are visible; the Program Runner
  reads several at load. Radio groups (a `name`, no `id`) are seeded too, with browser-style
  exclusivity, so `document.querySelector('input[name="stampSide"]:checked')` resolves. That is
  how the Stamp block reads its feeder side.

The serial port is a stub writer that appends to an array, and `processLine()` is called directly
to feed a line in. That is all of it: no browser, no headless Chrome, no mock framework.

## Expected result on `main`

**`node ui/tests/run.mjs` reports 29 passed, 0 failed, 0 skipped** (measured 2026-11-28 with the
#286 lid-gate and frame-marker check added; 28 earlier that day with the #284 C-homing check added; 27 on 2026-11-11 with the #218 panel-button check added; it was 22 on 2026-10-20, after #48, #173, #182 and #183). Any
failure, or a change in that count, is a regression.

Until #48 was fixed, `ok attribution: Controller`, `ok attribution: Touch` and
`homing indicator: Touch` failed on `main` as its reproductions: a foreign `ok` (for example from
the auto-report `M114`) advanced the Program Runner and cleared the Touch homing indicator.

A check whose target file is not on the branch is **skipped**. A section covering a feature the
branch predates is skipped too. The August branches `fix/47-ui-error-markers` and
`fix/48-program-runner-ok-attribution` predate the September UI rebuild, so their old pass
counts no longer describe anything that would merge.

## What each check covers

| file | issue | asserts |
|---|---|---|
| `ok-attribution.test.mjs` | #48 | Only a program line's own `ok` advances the Program Runner. Covers foreign traffic mid-program, pause/resume in both orderings, a write that throws, ledger overflow halting the run, and E-stop clearing the ledger. Also the Pi bridge (entries from the TX echo, another client's poll and a two-line button counted, a dropped write or a closed port halting the run), the firmware lines that clear the ledger (`start`, `kill() called`, `MOTOR POWER LOST`, `Resend:`), which lines earn an entry (not a comment-only line, not `M112`), a stopped run's late `ok`, Resume on the Pause button, and the auto-report poll waiting for an empty ledger. Since #180 the same for the Process Sequencer, driving the real Homing and UV blocks: only a step's own `ok` advances it, not an earlier console command's (Web Serial) nor another client's or a button's (bridge echo); a stopped run's late `ok` does not advance the next run; a cleared ledger (`start`, the bridge losing the port, a disconnect, an overflow) fails the step in flight at once; and the UV block's `M752`, which since #183 follows the lamp-off, waits for its own `ok`, not an earlier console command's. |
| `homing-indicator.test.mjs` | #48 | `RMR_Touch`'s homing indicator clears on `G28`'s own `ok`, not on whichever arrives first, and a firmware restart drops it without a "Homing complete" toast. |
| `runlog.test.mjs` | none | The Run Log module in either UI: the real Syringe block records the dispense at its `M400`; spin statistics are captured only between `spin.start` and `spin.done` (a `Samples=0` measure leaves the cell blank); a spin refused with `ERR: SPIN_LID_OPEN` records nothing (no spin time, result or RPM, no `re-spun` flag; a re-spin keeps the earlier spin; a row the spin opened after a cure is removed; the block's `block.fail` / `run.fail` add no fault flag, while any other failure still does) and is journaled (#286); UV on/off/aborted; hand-pressed electrodes alternate P/N and close the layer; an edited cell survives a later automatic value; Hold / Break pause between commands, and a Stop during a hold rejects with `RunLogAbort`; turning logging off and on notes the gap; CSV and XLSX exports; localStorage persistence. |
| `runlog-sync.test.mjs` | none | The shared `RMR-RUNLOG` block is identical in both pages (line endings aside, so a CRLF checkout passes), and each page carries its glue (containers, host object, every hook, and the Touch `tabNames` order). |
| `syringe-dose.test.mjs` | none | The retuned Syringe block: exact command order (`M114` position query, lower, dose, `M400`, dwell, retract at its own feed, raise; the B snap lift is gone); the dose and retract guards refusing with nothing sent (max retract defaults to 2 mm, and a 0.5 mL drip-stopping pullback passes); the stroke guard checking the fresh `M114` position rather than the readout, and refusing when the reply has no C; the purge and prime routines; `G90` still sent when a Stop or fault lands inside the relative-mode section (a Stop sends `M410` then `G90` in both UIs); barrel calibration from the bore; and the Run Log's preset-to-sequencer apply path. |
| `stamp-block.test.mjs` | none | The Stamp block in either UI: exact command order (travel, `M400`, gripper open, feeder advance, grab, transit, press, three-step retreat, dispose); the filter feeder advances toward MIN (`G1 A-`, since the axis homes to MAX) once per pick in left-only or right-only mode and once per L+R pair when alternating; the lift-Z guard refusing a lift at or below the press or approach depth before anything is sent, without consuming the alternating side; the filter-feeder jog buttons (Advance = `A-`, Retract = `A+`, locked until homed, refused while a sequence runs). |
| `lid-angle.test.mjs` | none | Every lid-close path in either UI uses the same 115 degree angle as the UV block: the Manual-tab slider and Close preset (Controller), the Lid CLOSE button and long-press servo sheet (Touch), the UV block default, and the built-in presets. The raw override stays 0 to 180 in both. A check has the UV block report a cure the firmware's lid interlock refused instead of counting it. Since #191 the Spin Coater block and Start Spin close to the same angle, read from the UV block's field. |
| `uv-refusal-feedback.test.mjs` | none | When the firmware's UV lid interlock refuses a UV-on (`UV inhibited: lid open`) or cuts the lamp mid-cure (`UV cut: lid opened`), both UIs raise an error toast, log a console line, show the UV pair as OFF, and set the sequencer's refusal flag. |
| `relay-off-by-firmware.test.mjs` | #141 | The relay pairs drop to OFF, with nothing sent, on the firmware's own lines for the events on which the #131 firmware turns the UV lamp and valve relays off by itself: `start`, `echo:MOTOR POWER LOST` and `kill() called`. `kill() called` still fails a running sequence. A sent `M112` alone (E-STOP, console, or the bridge's echo of a dropped write) changes nothing until the `kill() called` line arrives. A pair last driven on a pin other than 4 or 42 keeps its highlight. Unknown-command echoes of the words, ordinary traffic, `Motor power restored`, a refused move, other `Error:` lines, `M999` / `M18` / `M84`, and the bridge's E-stop sense on its own leave an ON highlight alone. |
| `spin-markers.test.mjs` | #47 | `OK:` and `ERR:` are read by message class. `STATE:HOME_SETTLE` does not latch "Home datum set"; `ERR: HOME_SET_FAILED` does not read as success; `ERR: CYCLE_COMPLETE_NO_HOME` is not green; an unmapped `ERR:` still shows as an error. A `WARN:` goes to the warning row (and a toast on Touch) without changing the verdict, stays up for its command and is cleared by the next one. `OK: ABORTED` replaces the "Motor stopped" before it. `STATE:CONNECTING` blanks the six RPM stat cards, so a `Samples=0` or `MEASURE_LINK_LOST` cycle shows dashes. The Home card shows `HomePos` / `InitialPos` as the angle within one turn and is blanked by `STATE:BOOTING`. The dead `INDEX_SETTLE` / `INDEX_FOUND_INSTANT` keys are gone, the boot keys `INDEX_SEARCH_BOOT` / `INDEX_SETTLE_BOOT` still map until #45 (ADR-0026), and a spincoater `ERR:` is logged with `logErr()`. `ERR: SPIN_LID_OPEN` shows "Spin refused: lid not closed" (not truncated, toasted on Touch) with a console line saying the spin was refused before it started, and is no terminal marker. `OK: FRAME_REFERENCED` is a warn phase, "Frame referenced, no datum: run M751", and a terminal marker that `OK: INDEX_COMPLETE` and longer tokens do not match (gotcha 17). Marker text is taken verbatim from the firmware sources. |
| `seq-fault-on-reset.test.mjs` | #182 | Both pages in one check. A firmware `start`, the bridge losing the port or failing a write, a disconnect, a `Resend:` and a ledger overflow each fail a Process Sequencer run at once while it sits in a 30 s UV cure with no step waiting for its `ok`, not when the cure ends. The fault names its cause; the UV block's `finally` sends the lamp-off and the argon-close where the link still allows (after a disconnect nothing goes out, and the fault says a lamp or valve may still be on); the Run Log's `uv.off` carries `aborted` and the layer row records the cure as cut short. A `start` or a closed port during a Run Log hold ends the hold (`RunLogAbort`) with logging on or off. A `start` with a step in flight names the restart and the lost `ok`. With no run going, a `start`, a closed port, a dropped write, a `Resend:` and a connect fault nothing, and the next run completes. |
| `syntax-check.mjs` | none | Every `<script>` block parses. It is cheap, and it catches the edit that broke a 1700-line file. |
| `uv-index-order.test.mjs` | #183 | Both pages from one row (it runs itself once per page). With "Home spincoater after the cure" on, the UV block sends lamp on, lamp off, argon closed, then `M752`, then the lid reopen; the lamp-off and argon-close go out with nothing ahead of them in the `ok` ledger, nothing is sent while the `M752` runs, the `M752` step is given at least the ~130 s worst case, and the Run Log's `uv.on` / `uv.off` come from the lamp `M42`s' own `ok`s. A Stop or a fault mid-cure sends the lamp-off (and argon-close) at once and no `M752`, and leaves the lid closed. With the option off there is no `M752`. The block fails, leaving the lid closed, unless the `M752` printed `OK: INDEX_COMPLETE` or `OK: FRAME_REFERENCED` (after #45; it then warns that no datum is set and reopens the lid, #286): on `ERR: INDEX_HOME_FAILED`, on a failed ODrive boot, with no marker at all, or when only an earlier command's marker came. A Stop during the `M752` ends the run with the lid closed. On the pre-#183 pages 25 of its 36 checks per page fail. |
| `uv-relay-flags.test.mjs` | #186 | Both pages from one row (it runs itself once per page), each on Web Serial and on the bridge-echo path (before the bridge's echo and after it). A Stop between the lamp-on write and its `ok` sends `M42 P4 S0`, and one between the argon-open write and its `ok` sends `M42 P42 S0` and no lamp command; so do a step timeout on a lamp-on whose `ok` never comes, a `MOTOR POWER LOST` before it, and the lid interlock refusing it. A normal cure sends exactly one lamp-off and one argon-close. The Run Log records no cure for a lamp-on that never got its `ok`, even when that `ok` comes late, and a layer's finished cure is left unchanged by a later stopped one. A Stop between the lamp-off write and its `ok` sends the lamp-off again, closes the argon, and records the cure as cut short. On the pre-#186 pages 18 of its 76 checks per page fail. |
| `seq-end-poll.test.mjs` | #188 | Both pages from one row (the test takes both files). The auto-report poll that a Process Sequencer run pauses: a run that ends after a disconnect, by the Disconnect button or by a link dropped under the page, starts no poll, so nothing logs `Not connected` once a second; a connect brings the poll back once while the Auto box is ticked, and not when it was unticked in between; a run that ends normally or by Stop while connected restores it, and a run that began with the poll off ends with it off; re-ticking the box mid-run, a further connect, and a connect while a run holds the poll paused never leave a second interval behind. |
| `homing-index.test.mjs` | #187 | `RMR_Controller` only (the Touch page's Homing block has no "Spincoater index" option). With the option on, the Homing block sends `G28`, `M118 RMR:HOMED_ALL`, then `M752`, logs before the `M752` that it runs with the lid open (intended, so the operator can check the chuck alignment), and gives the `M752` step the shared `SPIN_INDEX_TIMEOUT_MS` bound, so a first `M752` after a reset that takes 90 s passes. The block, and a Run All before its Spin Coater block, fails unless the `M752` printed `OK: INDEX_COMPLETE` or `OK: FRAME_REFERENCED`: on `ERR: INDEX_HOME_FAILED`, on a failed ODrive boot, or on an `ok` with no marker. A Run All whose `M752` ends `OK: FRAME_REFERENCED`, the first one after a connect once #45 is flashed (ADR-0026), completes with a no-datum warning. With the option off there is no `M752`. An `M752` that has not answered after the bound still fails the block. Time is compressed 100 to 1 (every ok-timeout and every fake-Marlin hold alike). |
| `lid-spin-rule.test.mjs` | #191 | Both pages from one row. Above 120 RPM the Spin Coater block and Start Spin send `M400` and the lid close before the `M750`, and at or below it the `M750` alone; an `M750` with no number after `S` counts as the 5000 RPM default. Start Spin sends the `M750` only on the lid close's own `ok` and never reopens. The block reopens only after `OK: CYCLE_COMPLETE` or `ERR: CYCLE_COMPLETE_NO_HOME`, and fails with the lid left closed on every other ending, with the `M750` lines taken from `M750.cpp`: the `M410` abort, `RAMP_TIMEOUT`, `RAMP_STALL`, `MEASURE_LINK_LOST`, `Samples=0`, `DECEL_LINK_LOST`, `DECEL_STALL`, a failed boot, no marker, an earlier command's marker only, a Stop, a fault and a timeout. Dispense, purge and the Lower helper refuse with nothing sent while the lid was last commanded closed, from this page or through the bridge echo of another client or a button; prime, which never moves B, does not. A partial `G28` opens the lid, `G28 O` changes nothing, and an unknown state (after a connect or a `start`) does not block. Run All (Syringe, Spin, UV, Stamp, with and without Homing or UV) completes two cycles on a healthy machine, and a `RAMP_TIMEOUT` stops it at the Spin Coater block. |
| `spin-lid-gate-frame.test.mjs` | #286 | Both pages from one row. `LID_CLOSED_MIN_DEG` and `SPIN_LID_RPM` equal `LID_CLOSED_MIN_ANGLE` and `SPINCOATER_LID_MAX_OPEN_RPM` read from `M750.cpp`. A UV lid-close angle below 110 deg shows a warning under the field, also after a preset apply (`seqRefresh()`), and 110 or more hides it. A Spin Coater block at 1000 RPM with the lid closed to 100 deg warns before sending, then fails on the firmware's `ERR: SPIN_LID_OPEN` saying the spin was refused before it started, the chuck did not turn and the lid stays where it is, without the "nothing shows the chuck stopped" text and without reopening the lid; a refusal after a close to 115 says the firmware still read the lid as open; the normal 115 deg path still reopens after `OK: CYCLE_COMPLETE`. Start Spin and a typed `M750` get the refusal label and console line. `seqIndexHome()` passes on `OK: INDEX_COMPLETE`, passes with a no-datum warning (console and toast) on `OK: FRAME_REFERENCED`, and fails on `ERR: INDEX_HOME_FAILED`, on no marker, and on an earlier command's marker followed by this one's failure. |
| `c-homing.test.mjs` | #284 | Both pages from one row. A full home means X Y Z A B (a bare `G28`, or one naming those five), and only a `G28` naming C homes C; a `;` comment's letters are not read as axes. The C state starts `unknown` on page load. It becomes `homed` on the `ok` of a `G28` naming C, not on an earlier command's, also when another client's `G28 C` comes through the bridge echo, and a bare `G28` leaves it alone. It becomes `no` on `start`, a Web Serial connect, `echo:MOTOR POWER LOST`, the kill() line and the firmware's C refusal, and `unknown` on a bridge connect, an `M112` and the physical E-stop; `M18`, `M84`, `M999`, the re-home refusal, a disconnect, a keep-out refusal and an `Unknown command` echo of the words change nothing. Dispense, purge, prime, the plunger jog, the Syringe block's Run and a Run All with the Syringe block refuse with nothing sent while C is `no`, and go ahead while it is `unknown`; without the Syringe block C does not gate Run All. `Move refused: C not homed (G28 C)`, after a prime let through on `unknown`, fails it at once (with the `G90` that closes relative mode and no further C move), halts the Program Runner before the refused line's `ok` can send the next line, is logged as an error with an error toast, and leaves the full-home flag set. |

## What they do not cover

Anything that needs the machine. No check here proves that a servo moved, an endstop triggered,
or the ODrive answered, because a stub writer accepts anything. The serial contract they assert
is Marlin's *documented* one (one `ok` per accepted command, in order). If the firmware ever
breaks that contract, these checks pass and the bench fails.

Treat a passing run as "the UI logic does what we think", never as "it works on the machine".
Bench steps live in the PR bodies and in `docs/bench/RUN_SHEET.md`.
