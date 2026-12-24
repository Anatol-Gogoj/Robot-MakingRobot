# Run Sheet Results, August to September 2026

**Finished. Do not work from this file.** The open tasks are in [`RUN_SHEET.md`](RUN_SHEET.md).

These are the finished tasks of the run sheet and their results, word for word as they stood on 2026-12-23. The task numbers did not change.
"Rule 10", "section 5" and Task 1 are in `RUN_SHEET.md`.

What happened after these results were written:

- Task 2: the encoder has an index reference (issue #46, closed). Step 2.6 is not necessary now.
- Task 11: the merged firmware was installed on 2026-09-17.
- Tasks 14 and 15: issues #47 and #48 were corrected on 2026-10-20, in both pages.

---

## Task 2 — Check the index reference of the encoder

This task has the highest value in this sheet. Four other tasks wait for its result.

This task uses only the ODrive and the laptop. Marlin is not part of this task.

> **NOTE**
> A script with the name `odrive_report.py` is not in the repository. Do the steps by hand.

> **IMPORTANT — the Mega is not the cause**
> Two compiled firmware files were examined: the production firmware (April 2026) and the new
> stack tip (August 2026). **Neither one writes any index configuration to the ODrive.**
> Neither file contains `pos_vel_mapper`, `commutation_mapper`, `use_index_gpio`, `index_offset`,
> `gpio10`, `inc_encoder` or `save_configuration`.
> Both files only request an index search (`w axis0.requested_state 6`) and then command an
> absolute position (`t 0 <value>`).
> Thus the index configuration exists only in the memory of the ODrive. The Mega never writes it.
> The Mega never reads it back.
> The machine made good parts before. The Mega firmware did not change. Therefore look for a
> change in the ODrive, not in the Mega. Steps 2.10 to 2.12 examine this.

**Step 2.1** — Remove power from the Mega, or disconnect the Mega from the ODrive.

**Step 2.2** — Connect the native USB port of the ODrive to the laptop.

**Step 2.3** — Start `odrivetool`.

**Step 2.4** — Record the firmware version of the ODrive. All the steps that follow are correct
only for version 0.6.x.

**Step 2.5** — Read and record these values:

| Property | Correct value |
|---|---|
| `odrv0.config.gpio10_mode` | `0` (DIGITAL). The value `17` (AUTO) is not correct. |
| `axis0.commutation_mapper.config.use_index_gpio` | `True` |
| `axis0.commutation_mapper.config.index_gpio` | `10` |
| `axis0.pos_vel_mapper.config.use_index_gpio` | `True` |
| `axis0.pos_vel_mapper.config.index_gpio` | `10` |
| `axis0.pos_vel_mapper.config.index_offset` | A value is set |
| `axis0.pos_vel_mapper.config.index_offset_valid` | `True` |
| `axis0.config.startup_encoder_index_search` | Record the value |
| `inc_encoder0.config.cpr` | 4 multiplied by the PPR of the AMT102 |

> **WARNING — INJURY TO PERSONS**
> Step 2.6 turns the motor. An encoder index search rotates the shaft.
> Steps 2.1 to 2.5 only read data and move nothing. You can do them alone.
> **Do step 2.6 only when a person is in the room.** Remove all items from the chuck.
> Close the lid.

**Step 2.6** — Do the empirical test. This test is the most important part of the task.

> **NOTE — you must move the shaft first**
> The encoder counts from 0 when the ODrive gets power. If nobody turned the chuck,
> `pos_estimate` is already near 0. Then a result of near 0 after the index search tells you
> nothing: you cannot see the difference between "the encoder found the index mark" and "the
> chuck never moved". Move the chuck first, so the value is clearly not 0.

1. Send `M754`. Read `axis0.current_state`. It must be `1` (IDLE). The motor is then free.
2. Turn the chuck by hand. Two or three full turns.
3. Send `M754`. Read `axis0.pos_estimate`. Record it. Call it **P1**.
   P1 must now be near 2 or 3, not near 0. If P1 is still near 0, the encoder does not count.
   Stop and tell the owner.
4. Do an index search. Send `G28` if the board was reset (rule 10 of section 5), then `M752`. Or use
   `odrivetool`.
5. Send `M754`. Read `axis0.pos_estimate`. Record it. Call it **P2**.

**Step 2.7** — Read the result:

- If **P2** is near 0, the encoder **has** an index reference. The design of the firmware is correct.
- If **P2** is the same as **P1**, the encoder **does not have** an index reference. The design of
  the firmware is built on an incorrect assumption.

**Step 2.8** — Send **P1**, **P2** and all the values of Step 2.5 to the owner.

**Step 2.9** — If you change a property, send `odrv0.save_configuration()`.

### Find what changed in the ODrive

The Mega firmware did not change between good production and the fault. Thus something in the
ODrive changed. These three steps look for it.

**Step 2.10** — Record the exact firmware version of the ODrive. Ask the owner which version the
machine used during production. A version change can erase the configuration, or can move the
property to a new name.

**Step 2.11** — Read `odrv0.axis0.config.startup_encoder_index_search` and
`odrv0.config.gpio10_mode`. If both hold their default values, the configuration was probably
erased. An erase can happen after a firmware update, after `erase_configuration()`, or after a
`save_configuration()` that did not complete.

**Step 2.12** — Look for a record of the first ODrive setup. Look for a script, a text file, or a
log of an `odrivetool` session. This record is the recipe to build the configuration again.
Nothing in this repository holds it. Ask each colleague.

> **NOTE**
> The AMT102 is an incremental encoder. It loses its position at each power-off. The index pulse
> is the only absolute reference. If `gpio10_mode` is not `0` (DIGITAL), the ODrive never reads
> the index pulse. The command `t 0 <value>` then moves to a position that has no meaning.
> This agrees with the fault that you see.

> **STOP CONDITION**
> If the encoder does not have an index reference, tell the owner and stop. Four future tasks
> (issues #45, #52, #54 and #55) are built on the opposite assumption. The owner must plan again.
> Lane B does not stop. Continue with Task 3.

### Results — 2026-08-13, steps 2.1 to 2.5

**The encoder HAS an index reference. The stop condition above did not occur.**

ODrive firmware v0.6.11, read with `odrivetool` on the native USB port.

| Property | Value | Correct? |
|---|---|---|
| `config.gpio10_mode` | `0` (DIGITAL) | Yes |
| `axis0.commutation_mapper.config.use_index_gpio` | `True` | Yes |
| `axis0.commutation_mapper.config.index_gpio` | `10` | Yes |
| `axis0.commutation_mapper.config.index_offset` | `3.5765047` | Set |
| `axis0.pos_vel_mapper.config.use_index_gpio` | `True` | Yes |
| `axis0.pos_vel_mapper.config.index_gpio` | `10` | Yes |
| `axis0.pos_vel_mapper.config.index_offset` | `0.0` | Set |
| `axis0.pos_vel_mapper.config.index_offset_valid` | `True` | Yes |
| `axis0.config.startup_encoder_index_search` | `False` | See the note |
| `inc_encoder0.config.cpr` | `8192` | Yes (2048 PPR × 4) |

Step 2.6 is not done. It turns the motor and needs a person in the room.

> **NOTE — the ODrive does not search for the index when it starts**
> `startup_encoder_index_search` is `False`. Thus the ODrive does not know its absolute position
> after each power cycle. It knows where the index mark is, but not where the motor is, until
> something crosses the index mark. The firmware does this search only when you send `M752` or
> `M750 ... H1`. Since issue #45 it does not do it in `boot()`.

> **CAUTION — this configuration is in the ODrive only**
> These values are in the memory of the ODrive. They are not in the repository. If somebody does a
> factory reset, installs new ODrive firmware, or replaces the board, the values are lost. Nothing
> puts them back. Record them before you do any of these three things.

---

## Task 3 — Build the firmware

**Step 3.1** — Get the branch `fix/44-feedback-numeric-validation`. This branch is the tip. It
contains all nine changes.

```bash
git fetch origin && git checkout fix/44-feedback-numeric-validation
```

**Step 3.2** — Build the firmware.

```bash
cd Marlin-2.1.2.7 && pio run -e mega2560
```

**Step 3.3** — Record the flash percentage and the RAM percentage. The expected values are
flash 29.7 % and RAM 42.7 %. If your values are very different, stop and tell the owner.

**Step 3.4** — If the build fails, stop. Send the full output of the build to the owner.

---

## Task 4 — Install the firmware and do the first test

> **CAUTION — DAMAGE TO EQUIPMENT**
> Remove all items from the chuck before this task. Close the lid.

**Step 4.1** — Install the firmware on the Mega.

```bash
pio run -e mega2560 -t upload
```

**Step 4.2** — Open `RMR_Controller.html` in Chrome. Connect at 250000 baud.

**Step 4.3** — Send `M753`. This command examines the serial link to the ODrive. It does not move
anything. It is the correct first command on a cold machine.

**Step 4.4** — Make sure that `M753` reports the bus voltage. The expected value is about 24 V.

**Step 4.5** — If `M753` gives no reply, the serial link is dead. Go back to Task 1. Do not
continue in this lane.

---

## Task 5: only the results

The steps of Task 5 are still open and stay in `RUN_SHEET.md`.

### Results — 2026-08-13, partial

The new firmware is on the Mega. `M115` reports the build date `Aug 12 2026 16:21:55` and
`Cap:EMERGENCY_PARSER:1`. Before this, the board had firmware from `Aug 6 2026` with
`Cap:EMERGENCY_PARSER:0`.

> **NOTE — how to know which firmware is on the board**
> Send `M115`. Read the two values below. If they are not correct, the board has the old firmware
> and the test result is not valid.
> `Cap:EMERGENCY_PARSER:1` and a build date of the day you installed it.

| Step | Result | Note |
|---|---|---|
| 5.1 `G28` | **PASS** | Homing operated correctly in the full sequence. |
| 5.2 `G1` each axis | **PASS** | All axes moved and reported correctly. |
| 5.3 `M119` | **PASS** | All five end stops reported `open` when clear of the limits. |
| 5.4 `DemoProgram.gcode` | **PART** | The program ran. Nobody counted the lines for losses. |
| 5.5 Many jog commands | **NOT DONE** | — |

Also correct at 250000 baud with the new firmware: `M115`, `M503`, `M114`. The serial link does not
lose data.

**`EMERGENCY_PARSER` did not break the gantry.** Homing, motion and the serial path all operate. This
was the largest risk in the stack.

The first `M119` reported `y_min: TRIGGERED`. This was correct: the gantry was parked at the Y
minimum. When the axis was moved off the limit, the end stop reported `open`. There is no fault.

`M114` reported `A:343.00`. This is correct. The A axis homes to MAX, so Marlin uses the maximum
travel as its start position.

`M115` also reported `Cap:EEPROM:0`. This is issue #59. EEPROM is off, so neither UI has a Save or Load
EEPROM button. Every reset erases `M201`, `M203` and `M92` changes. Do not send `M500` or `M501`.

> **NOTE — the serial port stops after you install firmware**
> The Mega gets a new device number when the new firmware starts. The browser keeps the old one.
> The UI then cannot connect, and the name `/dev/rmr-mega` can be absent.
> You do not have to remove the USB cable. Do this on the laptop instead:
> ```
> DEV=$(basename $(dirname $(grep -l 2341 /sys/bus/usb/devices/*/idVendor)))
> echo "$DEV" | sudo tee /sys/bus/usb/drivers/usb/unbind
> sleep 2
> echo "$DEV" | sudo tee /sys/bus/usb/drivers/usb/bind
> ```
> Then push **Connect** in the UI again and select the port again. Issues #64 and #65.

---

## Task 6 — Test the emergency stop (pull request #51, issue #40)

> **WARNING — INJURY TO PERSONS**
> Close the lid. The chuck turns freely after `M112`. It takes time to stop.

**Step 6.1** — Send `G28`. Send `M280 P1 S115` to close the lid (115 deg is closed; the firmware refuses a spin above 120 RPM until the lid is commanded closed, #192). Then send `M750 S1000 D30 A3 C3 H0`.

**Step 6.2** — Send `M112` while the chuck turns. The chuck must turn freely and then stop.
Marlin stops. This is correct.

**Step 6.3** — Disconnect the USB cable. Connect it again. Marlin must start. The chuck must stay
stopped.

**Step 6.4** — Send `G28`, close the lid and start a spin cycle again. Disconnect the USB cable while the chuck turns. Do not
send `M112`. Connect the cable again. The chuck must stop in a few seconds.

**Step 6.5** — Send `G28`, close the lid and start a spin cycle again. Send many jog commands. Then send `M112`. The chuck must
stop.

**Step 6.6** — Connect the USB cable again after the `M112`. Send `G28` and close the lid. Send `M750`, `M751` and `M752` in the usual way. Make sure that they operate as before.

**Step 6.7** — Record all the results.

### Results — 2026-08-19

Steps 6.2, 6.3, 6.5 and 6.6 pass. Step 6.5 fills the command buffer before `M112`, which is the
claim that `EMERGENCY_PARSER` makes. Pull request #51 is validated. After `M112`, a GUI disconnect
and reconnect is enough to recover the board. A USB replug is not necessary.

Step 6.4 fails. The chuck did not stop when the USB cable was disconnected: the cycle ran to the end
and homed. `M750` does not check for the host, so the firmware did what its code specifies. The
cable was connected again only after the cycle had finished, so the reset path was not tested.
Issue #81.

---

## Task 8 — Test the bounded waits (pull request #57, issue #42)

**Step 8.1** — Send `M280 P1 S115` to close the lid (115 deg is closed; the firmware refuses a spin above 120 RPM until the lid is commanded closed, #192). Then send `M750 S1000 D10 A3 C3 H1`. Make sure that it operates as before. This is the
most important check of this task.

**Step 8.2** — Disconnect the serial cable of the ODrive while the firmware measures the speed.
Make sure that `MEASURE_LINK_LOST` comes in about 3 seconds. Make sure that **no** statistics
block comes. A value of `MinRPM=1000000000` is a fault.

**Step 8.3** — Connect the cable again. Send `M280 P1 S115` to close the lid. Then send `M750 S1000 D10 A3 C3 H0`. Disconnect the cable
while the chuck slows down. Make sure that `DECEL_LINK_LOST` comes in about 3 seconds. Marlin
must not stop for a long time.

**Step 8.4** — Make sure that `M750` never stops the machine for more than 2 minutes in any of
the tests above.

### Results — 2026-08-19

All four steps pass. Pull request #57 is validated.

- Step 8.1 was the first clean cycle on this machine. `M750 S1000 D10 A3 C3 H1` ended with
  `OK: INDEX_COMPLETE` and then `OK: CYCLE_COMPLETE`: `Samples=100`, `MeanRPM=1010.02`,
  `StdDevRPM=4.54`, `DatumNormalised turns=-442`, `HomeSettleErr=0.88 deg`.
- Step 8.2 passed two times. `MEASURE_LINK_LOST` came within 3 seconds, and no statistics block
  came.
- Step 8.3 passed. `DECEL_LINK_LOST` came, last seen at 58.59 RPM.

---

## Task 11 — Merge the stack

Do this task only after Tasks 4 to 10 pass.

> **CAUTION — DAMAGE TO THE RECORD**
> The six pull requests are in sequence. Each one uses the one before it as its base. Merge them
> in this sequence only. Do not change the base of a pull request to `main`. Do not put the six
> into one.

**Step 11.1** — Merge in this sequence:

```
#38  ->  #39  ->  #51  ->  #56  ->  #57  ->  #58
```

**Step 11.2** — After each merge, change the base of the next pull request to the branch that you
just merged into.

**Step 11.3** — Tell the owner after the last merge.

### Results — 2026-09-14

Done, but not in this sequence. The owner merged the whole stack, with #70 and #76, at once as one
consolidation pull request, #106, after the August bench work (the Task 6 and Task 8 results are above; Step 6.4 failed).
Tasks 9 and 10, and 7.4 to 7.7 (T5), are still open. The six pull requests remain open on GitHub and
can be closed; their content is in `main`. The merged firmware compiles and has not been installed on
the machine — repeat Tasks 5, 6 and 8 after the first install (the merge changed the measure-phase
result and the order of the two spincoater calls in `kill()`).

> **QUESTION FOR THE OWNER**
> Ask the owner to choose: merge all six after all the tests pass, or merge each one as its own
> tests pass.

---

## Task 14 — Correct the serial contract of the two UI files (issue #47)

Both UI files find the tokens of the firmware with `String.includes()`. The first match wins. Some
failure tokens contain a success token inside them. The operator then sees a green success for a
red failure.

| The firmware writes | The UI finds | The operator sees |
|---|---|---|
| `ERR: CYCLE_COMPLETE_NO_HOME` | `CYCLE_COMPLETE` | "Cycle complete", in green |
| `ERR: HOME_SET_FAILED` | `HOME_SET` | "Home datum set" |
| `STATE:HOME_SETTLE` | `HOME_SET` | "Home datum set", while the chuck still moves |

**Step 14.1** — Change the two files to find the exact token. Do not use `includes()`.

**Step 14.2** — Add the tokens that are absent: `HOME_SETTLE`, `MEASURE_LINK_LOST`,
`DECEL_LINK_LOST` and `DECEL_STALL`.

**Step 14.3** — Remove the token `INDEX_SETTLE`. The firmware does not write it now.

**Step 14.4** — Show the `ERR:` lines and the `WARN:` lines to the operator.

> **NOTE**
> To add a new entry to the map is not a correction. The map is in the sequence of insertion and
> the first match wins. You must change the method of comparison.

**Step 14.5** — Do this work against the tokens of the stack tip, not the tokens of `main`.

**Step 14.6** — Do not make a new UI file. `RMR_Controller.html` and `RMR_Touch.html` are the UI
of the machine.

### Results — 2026-09-14

14.1 done — merged with #106 (the commit from pull request #84). The two UI files now branch on the
message class (`ERR:` / `OK:`) and any `ERR:` line sets the error phase; the Touch UI also shows a
toast. 14.2 not done — the four tokens are still absent from the map, but each of those paths also
writes an `ERR:` line, so nothing is stuck green any more. 14.3 not done — `INDEX_SETTLE` is still
in the map. 14.4 half done — `ERR:` lines reach the operator, `WARN:` lines do not. New since this
sheet was written: a Stop from the Process Sequencer sends `M410` and the firmware answers
`STATE:STOPPED` and `OK: ABORTED`; neither UI maps them.

---

## Task 15 — Correct the Program Runner (issue #48)

The Program Runner waits for `ok` before it sends the next line. The automatic position report
(`M114`, one time each second) also writes `ok`. The runner counts those. It then sends many lines
quickly after a long `M750` command.

**Step 15.1** — Correct this in `RMR_Controller.html` **and** in `RMR_Touch.html`. The issue names
only the first file. The same fault is in both.

> **QUESTION FOR THE OWNER**
> Ask the owner to choose one method:
> 1. Stop the automatic `M114` report while a program runs. This is simple. The operator loses the
>    live position during a run.
> 2. Use line numbers to match each `ok` to its command. This is more work. The operator keeps the
>    live position.

### Results — 2026-09-14

Not done. Pull request #83 (method 2, a ledger that attributes each `ok` to its command) was written
in August but could not be merged: the September UI work rebuilt the connection code around the
Raspberry Pi bridge and the Process Sequencer, and #83 rebuilds the same code differently. The
question for the owner is still open. Whichever method is chosen must be written again on the current
files. The Process Sequencer does not have this fault — it keeps one command in flight and stops the
automatic `M114` report while it runs.
