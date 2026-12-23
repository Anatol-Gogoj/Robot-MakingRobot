# Run Sheet — Debug and Repair of the Gantry Machine

**Issue date:** 2026-08-12
**Language:** ASD-STE100 Simplified Technical English.
**For:** the on-site colleagues at the bench. The owner is remote.

---

## 1. What this sheet is

This sheet gives the tasks in sequence. It tells you what to do, in which order, to find and
correct the faults in the machine.

The machine has one primary fault: **the spin coater does not go to the home position correctly.**

Nine changes to the firmware are written. Six pull requests hold them. All of them build. All of
them had a review. **No one installed them on the machine.** No one tested them on hardware.

Your work makes these changes true or false. Until you test them, they are only text.

---

## 2. Words used in this sheet

| Word | Meaning in this sheet |
|---|---|
| Stack | The six pull requests. They are in sequence. Each one contains the changes of the one before it. |
| Tip | The last branch in the stack: `fix/44-feedback-numeric-validation`. It contains all nine changes. |
| Datum | The 0-degree reference position of the chuck. The command `M751` sets it. |
| Index search | A movement of the motor to find the index pulse of the encoder. |
| Index reference | The condition where the position count of the encoder starts at the index pulse. |
| Marker | The last line that a spin command writes. It starts with `OK:` or with `ERR:`. |
| Lane | A group of tasks. Four lanes can run at the same time. |

---

## 3. Safety

Read this section before you touch the machine.

> **WARNING — INJURY TO PERSONS**
> Do not look at the UV lamp. The UV light can cause injury to the eyes and the skin.
> Put on UV eye protection before you energize the lamp.

> **WARNING — INJURY TO PERSONS**
> Keep your hands away from the chuck. The chuck can turn at 1500 RPM.
> Close the lid before each spin cycle.

> **WARNING — INJURY TO PERSONS**
> The commands `M752` and `M750 H1` turn the chuck. They turn the chuck at approximately
> 15 RPM for as long as 8 seconds. Remove all items from the chuck before you send these commands.
> Close the lid.

> **CAUTION — DAMAGE TO EQUIPMENT**
> The button `Stop` in the spin coater panel of the UI sends `M112`. `M112` stops the firmware.
> The chuck then turns freely with no control. Do not use this button as a usual stop.

> **CAUTION — DAMAGE TO EQUIPMENT**
> The machine has no brake resistor that anyone confirmed. A fast stop from a high speed can
> put a high voltage on the DC bus. Do not command a fast stop. Task 12 examines this.

> **NOTE**
> After `M112`, the board is dead. The command `M999` does not start it again on this machine.
> To recover, disconnect the USB cable and connect it again, or remove the power and apply it again.
> A recovery of this type erases the datum. Send `M751` again after each recovery.

---

## 4. Tools and materials

| Item | Used for |
|---|---|
| Ubuntu laptop with PlatformIO | Tasks 3 to 11 |
| USB cable to the Mega 2560 | Tasks 3 to 11 |
| USB cable to the native USB port of the ODrive | Task 2 |
| `odrivetool` on the laptop | Task 2 |
| Chrome browser or Edge browser | All tasks that use the UI |
| Oscilloscope | Task 13 |
| Multimeter | Tasks 1, 12 and 13 |
| Stopwatch | Task 9 |

---

## 5. Rules for all tasks

1. Do the tasks in the sequence of this sheet.
2. Do one step at a time.
3. Record the result of each step. Record the full text of each `ERR:` line and each `WARN:` line.
4. If a step fails, stop that lane. Tell the owner. Do not go to the next step of that lane.
5. Do not judge a spin cycle by the phase indicator of the UI. The phase indicator is not correct.
   Read the marker line.
6. The word `ok` from Marlin does not mean that the command was a success. Read the marker line.
7. The success markers are `OK: CYCLE_COMPLETE`, `OK: INDEX_COMPLETE` and `OK: HOME_SET`. Since
   issue #45, `OK: FRAME_REFERENCED` is also a success marker of `M752`: the index search is done,
   and no datum is set.
8. The failure markers are `ERR: CYCLE_COMPLETE_NO_HOME`, `ERR: INDEX_HOME_FAILED`,
   `ERR: HOME_SET_FAILED` and `ERR: INDEX_INCOMPLETE`.
9. Some failures write no marker. If no marker comes, this is also a failure. Record it.
10. **Send `G28` before the first `M750`, `M752` or `M280 P1` after each reset, each power-on and
    each motor-power loss.** Keep the head at the top (`G1 Z0`). Since issue #567 the firmware
    refuses these commands while Z is not at its home or the head is low. It then writes
    `ERR: SPIN_HEAD_LOW` or `Lid refused:`. `G28` moves all four axes: a person must be in the room,
    and the area must be clear. `G28` also opens the lid, so close the lid after it.
    While pin 43 is not wired, the firmware does not see the E-stop. It can then think that a low
    head is at the top. Send `G28` after **every** use of the E-stop.
11. Since issue #567 the firmware refuses a spin above 1500 RPM (`ERR: SPIN_RPM_MAX`).
12. **Since issue #568 the firmware refuses a jog that moves X to the left, Y to the front or the
    syringe (B) down before the first `G28`.** It writes `Move refused: syringe guard, X, Y or B not
    homed`. Send `G28` first. X right, Y back, B up and all Z moves still operate.
13. **Look at the head before each `G28`.** `G28` moves the head up first. If the head is below the
    syringe or its shelf, the head hits it. If X is to the left of about 300, clear the head first: move
    the syringe up (B to 0), then Y to the back, then X to the right. These moves operate before a `G28`.
14. **Do not run the Stamp block or `DemoProgram.gcode`** until the syringe is at its new place (issue
    #583) and the press heights are measured with a tape. The guard of issue #568 does not stop the Z
    column at the place where the syringe is now.

---

## 6. The four lanes and their sequence

Four lanes exist. The lanes do not share files. Different persons can do different lanes at the
same time.

| Lane | Tasks | Start condition |
|---|---|---|
| **A — ODrive** | 1, 2 | Start now. This lane has the highest value. |
| **B — Firmware** | 3 to 11 | Start after Task 1. |
| **D — Shop** | 12, 13 | Start now. Task 12 needs the firmware of Task 4. |
| **C — User interface** | 14, 15 | Start now. This lane needs no hardware. |

**Do Lane A first if you have only one person.** Task 2 gives an answer that four other tasks need.

Inside Lane B, the sequence is fixed. Do not change it.

```
Task 1  (baseline)
   |
   +--> Lane A:  Task 2  ------------------> (result gates the future design work)
   |
   +--> Lane B:  Task 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9 -> 10 -> 11
   |
   +--> Lane D:  Task 12, Task 13  (no sequence between these two)
   |
   +--> Lane C:  Task 14 -> Task 15
```

---

# LANE A — THE ODRIVE

## Task 1 — Record the initial state

Do this task before you change anything.

Use the file `docs/spincoater/SpincoaterPinMap.jfif` in the repository. It shows the connector J11 of the ODrive S1.
This is the authoritative pinout.

| J11 pin | Function | J11 pin | Function |
|---|---|---|---|
| 1 | CAN_H | 2 | CAN_L |
| 3 | CAN_H | 4 | CAN_L |
| 5 | 12 V IN | 6 | 3.3 V |
| **7** | **UART TX (GPIO6)** | **8** | **UART RX (GPIO7)** |
| **9** | **ISO VDD** | **10** | **ISO GND** |
| 11 | DIR (GPIO5) | 12 | STEP (GPIO8) |

**Step 1.1** — Do not apply power to the machine yet. Look at the connector J11 of the ODrive.

**Step 1.2** — Record which pin of the Mega goes to which pin of J11. Take a photograph of the
connector. Compare the photograph with the table above.

> **NOTE — some files still show the incorrect pins**
> Wiring sheet 1 and the files in `archive/spincoater-nano/` say that the UART is on
> J11 pin 3 and J11 pin 4. The pinout image shows CAN on pin 3 and pin 4. The image shows the
> UART on pin 7 and pin 8. `docs/wiring/PIN_MAP.md`, `claude.md` and `M753` are corrected (issue #596).
> The serial link operates on the machine today. Thus the wires are probably correct.
> Record what the machine has. Do not change the wires.

**Step 1.3** — Make sure that the Mega pin 16 (TX2) goes to J11 pin 8 (UART RX).

**Step 1.4** — Make sure that the Mega pin 17 (RX2) goes to J11 pin 7 (UART TX).

**Step 1.5** — Find which wire supplies the pin `ISOVDD` (J11 pin 9).

> **NOTE — the isolated block needs external power**
> The pinout image says this in red text: "ISOLATED IO. Requires external power."
> Thus the Mega must supply 5 V to `ISOVDD`, and the Mega GND must go to `ISOGND`.
> If the isolator has no power, the serial link is dead. A dead link gives the same symptoms as an
> encoder fault. Find this before you look for a firmware fault.

**Step 1.6** — Measure the voltage between `ISOVDD` and `ISOGND` with the power on. Record the value.
The correct value is between 3.3 V and 5 V.

**Step 1.7** — Send the photograph and the measurements to the owner. Do not change a wire, also if a pin
is different from the table.

> **NOTE — the lines of `M753` are not a measurement**
> When the ODrive does not answer, `M753` writes these two lines: "Mega pin 16 (TX2) -> ODrive J11 pin 8 (RX)"
> and "Mega pin 17 (RX2) -> ODrive J11 pin 7 (TX)". These lines are text only. The firmware does not
> know the connector. Do not use these lines as proof. Firmware from before issue #596 writes pin 4 and
> pin 3 there.

### Find which firmware is on the Mega

Do these steps after the wiring inspection. Apply the power.

**Step 1.8** — Connect to the machine. Send `G28` (rule 10 of section 5). Send `M752`.

**Step 1.9** — Look at the `STATE:` lines. Use this table to find the firmware:

| The machine writes | The firmware is |
|---|---|
| `STATE:INDEX_SETTLE` | the production firmware (April 2026). This is expected. |
| `STATE:HOME_SETTLE` | the new stack tip. Tell the owner immediately. |
| no `STATE:INDEX_SEARCH_BOOT`, and `OK: FRAME_REFERENCED` at the end | the firmware of issue #45 (December 2026) or later. The first `M752` after a reset has no datum, so it writes no `SETTLE` line. Send `M751`, then `M752` again: the second `M752` writes `STATE:HOME_SETTLE`. |

**Step 1.10** — Record the answer. Tell the owner before you start Lane B.

> **NOTE**
> The two firmware builds write different words for the same phase. This is the quickest way to
> find which firmware is on the board. The owner expects the production firmware.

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

# LANE B — THE FIRMWARE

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

## Task 5 — Test the normal G-code (the most important test)

This test has the highest consequence in Lane B. The change `EMERGENCY_PARSER` alters the serial
receive path for **every** command, not only for the spin coater commands.

**Step 5.1** — Send `G28`. Make sure that all the axes go to the home position in the correct
sequence: Z, then Y, then B, then X, then A.

**Step 5.2** — Move each axis with `G1`. Make sure that each axis moves the correct distance in
the correct direction. Since issue #568, send `G1 X385 F6000` before you move B down, and keep Y at 0
while B is more than 20: the firmware refuses other moves near the syringe (`Move refused: syringe guard`).

**Step 5.3** — Send `M119`. Make sure that each end stop reports the correct condition.

**Step 5.4** — Type this program into the Program Runner. Run it. Count the `ok` lines in the console: each
line of the program must get one. Make sure that no line is lost and no line is incorrect. The head stays at
the top and at the back.

```gcode
G90
G1 Z0 F3000
G1 B0 F1500
G1 Y0 F6000
G1 X385 F6000
G1 X700 F12000
G1 X400 F12000
G1 X650 F12000
G1 X450 F12000
G1 X600 F12000
G1 X500 F12000
G1 X385 F6000
M400
```

Do not use `DemoProgram.gcode` here (rule 14). The results of August below are for that program.

**Step 5.5** — Send many jog commands quickly. Make sure that Marlin does not lose a command.

> **NOTE**
> The change `EMERGENCY_PARSER` also compiles the commands `M0` and `M1` into the firmware.
> Before this change, `M0` gave the reply "Unknown command". Now `M0` stops the program until an
> `M108` command comes. The files `fullcode.gcode` and `DemoProgram.gcode` contain no `M0` and no
> `M1`. If you use a different G-code file, look for `M0` and `M1` in it first.

**Step 5.6** — If any part of Task 5 fails, stop Lane B. Tell the owner immediately.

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

## Task 7 — Test the honest failure exits (pull request #56, issues #41 and #43)

> **NOTE**
> This change makes some failures loud that were silent before. You will see failures on
> operations that looked correct before. This is the intended result. Do not report it as a new fault.

> **NOTE — the firmware of issue #45 or later**
> After each reset there is no datum. Before Step 7.1, send `G28` (rule 10 of section 5), then `M752` (it ends with
> `OK: FRAME_REFERENCED`), then `M751` (it ends with `OK: HOME_SET`). Without the datum, Step 7.1
> ends with `ERR: CYCLE_COMPLETE_NO_HOME` and Step 7.2 ends with `OK: FRAME_REFERENCED`.

**Step 7.1** — Send `M280 P1 S115` to close the lid (115 deg is closed; the firmware refuses a spin above 120 RPM until the lid is commanded closed, #192). Then send `M750 S1000 D10 A3 C3 H1`. Make sure that it ends with `OK: CYCLE_COMPLETE`.

**Step 7.2** — Send `M752` on a good machine. Make sure that it ends with `OK: INDEX_COMPLETE`.
If no datum is set, it ends with `OK: FRAME_REFERENCED` (issue #45). That is also correct.

**Step 7.3** — Record the value of `procedure_result` that the firmware writes.

> **QUESTION FOR THE OWNER**
> If a home operation that looks correct reports a `procedure_result` that is not 0, tell the owner.
> The firmware treats a non-zero value as a hard failure. That rule must then change.

**Step 7.4** — Make a failure on purpose. Disconnect the index wire of the encoder.

**Step 7.5** — Send `M752`. Make sure that:
- The firmware writes `ERR:` lines with `procedure_result`, `active_errors` and `disarm_reason`.
- The chuck stops.
- The datum does **not** change. Read the Home value before and after.

**Step 7.6** — Send `M280 P1 S115` to close the lid. Then send `M750 S1000 D10 A3 C3 H1` with the same failure. Make sure that the last line
is `ERR: CYCLE_COMPLETE_NO_HOME`. Make sure that the datum does not change.

**Step 7.7** — Connect the index wire again.

**Step 7.8** — Remove the power from the machine. Apply the power again. Send `G28`, then `M752`. Make sure
that a new `WARN:` line comes. The line tells you which type of datum the firmware made.
With the firmware of issue #45 or later, the firmware makes no datum: the `WARN:` line is
`Frame referenced, no datum; settle skipped, run M751 to set the zero`, and the last line is
`OK: FRAME_REFERENCED`.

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

## Task 9 — Measure the coast time (a question that the owner needs)

**Step 9.1** — Remove all items from the chuck. Close the lid.

**Step 9.2** — Send `M280 P1 S115` to close the lid (115 deg is closed; the firmware refuses a spin above 120 RPM until the lid is commanded closed, #192). Then send `M750 S1500 D30 A5 C1 H0`
(1500 RPM is the highest speed that the firmware accepts since issue #567).

**Step 9.3** — Use the stopwatch. Measure the time from the start of the slow-down to the stop of
the chuck. Record the time in seconds.

**Step 9.4** — Make sure that the cycle either completes, or reports `DECEL_STALL` correctly.

**Step 9.5** — Send the measured time to the owner. The time limits in the firmware are estimates
today. The owner needs a real value.

---

## Task 10 — Test the strict parser (pull request #58, issue #44)

**Step 10.1** — Send `M280 P1 S115` to close the lid (115 deg is closed; the firmware refuses a spin above 120 RPM until the lid is commanded closed, #192). Then send `M750 S1000 D10 A3 C3 H0`. Then send `M752` immediately after it. This is the
most important check of this task. `M752` must complete correctly. It must **not** report
`no consistent position read`.

**Step 10.2** — Send `M280 P1 S115` to close the lid. Then send `M750 S1000 D10 A3 C3 H1`. Make sure that it operates as before.

**Step 10.3** — Send `M751`. Make sure that it operates as before.

**Step 10.4** — Send `M753`. Make sure that it reports the bus voltage.

**Step 10.5** — If any command reports `no consistent position read` on a good machine, record the
full log. Send the log to the owner.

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

# LANE D — THE SHOP

## Task 12 — Test the relays (issue #18)

Someone replaced the relay modules. The new modules are active-HIGH. The old modules were
active-LOW. Each load is on the contact `NO`.

> **WARNING — INJURY TO PERSONS**
> Put on UV eye protection before Step 12.3.

**Step 12.1** — Connect the gas supply to the solenoid valve.

**Step 12.2** — Send `M42 P42 S1`. The valve must open. Send `M42 P42 S0`. The valve must close.

**Step 12.3** — Send `M42 P4 S1`. The UV lamp must come on. Send `M42 P4 S0`. The lamp must go off.

**Step 12.4** — Remove the power from the machine. Apply the power again. Make sure that both
relays stay de-energized at power-on. This is a safety condition.

**Step 12.5** — Send each command 20 times. Make sure that the relay operates every time. A relay
that operates one time and then stops is the fault of gotcha 12.

**Step 12.6** — Find if a brake resistor is fitted to the ODrive. Look at the terminals `AUX`.
Record the answer. Find what absorbs the regenerated energy on this power supply.

**Step 12.7** — Send the answer of Step 12.6 to the owner. This answer controls a future decision
about the emergency stop.

---

## Task 13 — Diagnose the gripper servo (issue #53)

The gripper servo shakes while it holds a position. Do the steps in this sequence. The cheapest
step is first.

**Step 13.1** — Connect the oscilloscope to the signal wire of Servo 0 at the connector.

**Step 13.2** — Send `M280 P0 S120`. Look at the pulse while the servo holds the position.
Measure the change in the pulse width. Record the value.

- A large and irregular change shows a firmware timing fault.
- A clean and stable pulse shows a fault in the servo or in the mechanism.

**Step 13.3** — Connect the oscilloscope to the 5 V supply at the servo connector. Look at the
voltage while the servo shakes. Record the value.

**Step 13.4** — Compare the shake when the machine is not moving with the shake when an axis moves
quickly. If the shake changes with the step rate, the fault is in the firmware timing.

**Step 13.5** — Send `G28`. Then send `M280 P1 S90` to the lid servo with no load. Find if the lid servo shakes in
the same way. This step separates an electrical fault from a mechanical fault.

**Step 13.6** — Install a digital servo in place of the analog servo. Find if the shake stops.

**Step 13.7** — Send all the measurements to the owner.

---

# LANE C — THE USER INTERFACE

These two tasks need no hardware. A person with a laptop can do them at the same time as the
other lanes.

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

---

## Task 16 — Test the boot without an index search (issue #45, ADR-0026)

Added 2026-12-02. Do this task after the firmware of issue #45 is installed. A person must be in the
room: the index search turns the chuck. Put nothing on the chuck. The lid can stay open for the
index searches (ADR-0017). Close the lid before each `M750` (`M280 P1 S115`).

Send `G28` after each reset, each power-on and each time you close the E-stop, before the first `M752`,
`M750` or `M280 P1` (rule 10 of section 5). The steps below do not repeat this. Send `G28` with the lid
clear, and close the lid after it.

Make a mark on the chuck and a mark on the frame next to it before you start.

**Step 16.1** — Reset the board (disconnect and connect the USB). Send `M752`. Make sure that:
- The lines include `STATE:BOOTING`, `STATE:WAITING_ODRIVE`, `DATA: Vbus=` and `OK: READY`, and
  there is **no** `STATE:INDEX_SEARCH_BOOT` and **no** `STATE:INDEX_SETTLE_BOOT`.
- The chuck does not turn before `STATE:HOMING`.
- There is only **one** `STATE:INDEX_SEARCH_ACTIVE` line.
- The last two lines are `WARN: Frame referenced, no datum; settle skipped, run M751 to set the zero`
  and `OK: FRAME_REFERENCED`. There is no `STATE:HOME_SETTLE`.
- The chuck is stopped when `OK: FRAME_REFERENCED` comes. If it still turns, tell the owner: the
  10-second coast wait was too short.
Record the time from the `M752` to the last line.

**Step 16.2** — Reset the board again. Send `M751` first. Make sure that the chuck does not turn and
that the last two lines are `ERR: Frame not referenced; run M752, then M751` and
`ERR: HOME_SET_FAILED`.

**Step 16.3** — Send `M752`, then `M751`. Make sure that `M751` ends with `OK: HOME_SET`. Turn the
chuck by hand a few turns. Send `M752`. Make sure that it writes `STATE:HOME_SETTLE` and ends with
`OK: INDEX_COMPLETE`, and that the chuck mark stops at the frame mark. Record `HomeSettleErr`.

**Step 16.4** — Reset the board. Close the lid. Send `M750 S1000 D10 A3 C3 H1`. Make sure that:
- The chuck does not turn before `STATE:CONNECTING`.
- After `STATE:STOPPED` the lines include
  `WARN: Frame referenced, no datum; settle skipped, run M751 to set the zero` and
  `WARN: Index search done, no datum; adopting a first datum at the rotor, run M751 to set your intended zero`.
- Then `DATA: HomePos=`, `OK: HOME_SET` and `WARN: Fallback home set OK` come. The firmware waits
  up to 10 seconds for the chuck to stop before it sets the datum. If the chuck still turns after
  that, `ERR: Refusing to set home, axis moving at <n> RPM` and
  `ERR: Fallback home failed — manual intervention required` come instead. Record which one, and
  the time from `STATE:INDEX_SEARCH_ACTIVE` to `DATA: HomePos=`.
- The last line is `ERR: CYCLE_COMPLETE_NO_HOME`.

**Step 16.5** — Make a failed search: disconnect the index wire of the encoder. Send `M752`. Make
sure that it ends with `ERR: INDEX_HOME_FAILED` and that the datum does not change. Send `M751`.
Make sure that it ends with `ERR: Frame not referenced; run M752, then M751` and
`ERR: HOME_SET_FAILED`. Close the lid. Send `M750 S1000 D10 A3 C3 H1`. Make sure that it writes
`WARN: Index homing failed — datum PRESERVED at <n> turns (not re-datuming)` and ends with
`ERR: CYCLE_COMPLETE_NO_HOME`. Connect the index wire again.

**Step 16.6** — Do the T3 check of the mark: `M752`, `M751`, a photo of the mark, close the lid,
`M750 S1000 D10 A3 C3 H0`, `M752`. Do not reset between these commands. The mark must come back
within 1.08 deg. Record `HomeSettleErr`.

**Step 16.7** — Remove the power from the machine (the Mega and the ODrive). Apply the power again
and wait 30 seconds. Close the lid. Send `M750 S1000 D10 A3 C3 H0` before any `M752`. Before issue
#45, `boot()` turned the chuck past the index mark before the first closed loop. Now nothing does.
Record which lines come after `STATE:CALIBRATING`:
- `STATE:CLOSED_LOOP` at once, and the spin runs. This is the expected result.
- `STATE:FULL_CALIBRATION` first (the motor turns and makes a noise), then `STATE:CLOSED_LOOP`.
- An `ERR:` line, for example `ERR: Axis will not arm after 2 full calibrations`.
If it is not the first result, stop and tell the owner.

---

## Task 17 — Test the frame after a motor-power loss (issue #132, ADR-0026)

Added 2026-12-03. Do this task after the firmware of issue #132 is installed. A person must be in
the room: the index search turns the chuck, and the E-stop stops the motors. Put nothing on the
chuck. The lid can stay open for the index searches (ADR-0017). Close the lid before each `M750`
(`M280 P1 S115`).

Send `G28` after each reset, each power-on and each time you close the E-stop, before the first `M752`,
`M750` or `M280 P1` (rule 10 of section 5). The steps below do not repeat this. Send `G28` with the lid
clear, and close the lid after it.
`G28` reads the chuck speed from the ODrive before it moves the lid: wait the 30 seconds first.

You need the aux contact of the motor contactor wired to pin 43. Without it the firmware never
sees a motor-power loss, and nothing in this task can pass. To check it, open the E-stop once
after a reset: the line `MOTOR POWER LOST` must come. If it does not come, stop and tell the
owner.

After each time you close the E-stop again, wait 30 seconds before the next spin coater command.
A cold ODrive sends garbage for about 30 seconds. If a command ends with
`ERR: ODrive not detected (15s timeout)`, wait 30 seconds and send it again.

Make a mark on the chuck and a mark on the frame next to it before you start.

**Step 17.1** — This step tells the owner whether the datum stays correct after a motor-power
loss. Send `M752`, then `M751`. Turn the chuck by hand until its mark is at the frame mark, and
send `M751` again. Photograph the marks. Open the E-stop. Make sure that these two lines come, in
this order, and each one only once:
- `MOTOR POWER LOST — motion halted; re-home (G28) required`
- `WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG`

Wait 10 seconds. Close the E-stop and wait 30 seconds. Send `M752`. Make sure that the lines
include `STATE:BOOTING`, `STATE:WAITING_ODRIVE` and `OK: READY`, then `STATE:HOME_SETTLE`, and
that the last line is `OK: INDEX_COMPLETE`. Record `HomeSettleErr`. Photograph the marks. Record
how far the chuck mark is from the frame mark.
- The chuck mark is at the frame mark (within 1.08 deg, about 2 mm at a radius of 100 mm): the
  datum survives. Continue.
- The chuck mark is not at the frame mark: stop and tell the owner. The firmware must then clear
  the datum on a motor-power loss too.

**Step 17.2** — Close the lid. Send `M750 S1000 D10 A3 C3 H1`. When `STATE:MEASURING` comes, open
the E-stop. Make sure that:
- `MOTOR POWER LOST` comes, then
  `WARN: Frame invalidated by motor-power loss; run M752 before relying on DEG`.
- About 3 seconds later `ERR: No ODrive telemetry for 3s during measure -- link lost` and
  `STATE:MEASURE_LINK_LOST` come. There is no `OK: CYCLE_COMPLETE` and no
  `ERR: CYCLE_COMPLETE_NO_HOME`.
- The chuck coasts to a stop. Record the time.
- The board stays alive: send `M115`, and it answers.

**Step 17.3** — Close the E-stop and wait 30 seconds. Send `M751`. Make sure that the chuck does
not turn and that the lines are `STATE:BOOTING`, `STATE:WAITING_ODRIVE`, `DATA: Vbus=`,
`OK: READY`, `ERR: Frame not referenced; run M752, then M751` and `ERR: HOME_SET_FAILED`. Send
`M752`. Make sure that there is no `STATE:BOOTING` this time, and that it ends with
`OK: INDEX_COMPLETE` and the chuck mark at the frame mark (if step 17.1 passed). Send `M751`.
Make sure that it ends with `OK: HOME_SET`.

**Step 17.4** — Make sure that the warning comes only when the frame is referenced. Reset the
board (disconnect and connect the USB). Do not send a spin coater command. Open the E-stop. Make
sure that `MOTOR POWER LOST` comes and that **no** `WARN: Frame invalidated` line comes. Close the
E-stop and wait 30 seconds. Send `M752`. Open the E-stop again: the `WARN: Frame invalidated`
line comes once. Close the E-stop, wait 30 seconds, and open it again with no spin coater command
between: only `MOTOR POWER LOST` comes. Close the E-stop and wait 30 seconds.

**Step 17.5** — Make sure that `M750 ... H0` warns when the frame is not referenced. Reset the
board. Close the lid. Send `M750 S100 D5 A2 C2 H0`. Make sure that
`WARN: Frame not referenced; DEG is unreferenced until M752` comes after the `OK: Cycle` line and
the `DATA: accel=` line, and that the cycle ends with `OK: CYCLE_COMPLETE`. Send `M752`. Close the
lid. Send `M750 S100 D5 A2 C2 H0` again. Make sure that the warning does **not** come. Reset the
board. Close the lid. Send `M750 S100 D5 A2 C2 H1`. Make sure that the warning does **not** come.

**Step 17.6** — Make sure that a motor-power loss during an index search fails the search. Send
`M752`, then `M751`. Send `M752`. When `STATE:INDEX_SEARCH_ACTIVE` comes, open the E-stop. Make
sure that `MOTOR POWER LOST` comes and that **no** `WARN: Frame invalidated` line comes (the
search cleared the frame when it started). Wait until `ERR: INDEX_HOME_FAILED` comes (up to about
35 seconds; more `ERR:` lines can come before it). Close the E-stop and wait 30 seconds. Send
`M751`. Make sure that it ends with `ERR: Frame not referenced; run M752, then M751` and
`ERR: HOME_SET_FAILED`. Send `M752`. Make sure that it ends with `OK: INDEX_COMPLETE`.

Do this step again, but close the E-stop within 5 seconds of opening it, while the search still
waits. Record the lines. Make sure that the search still ends with `ERR: INDEX_HOME_FAILED`, and
**never** with `OK: INDEX_COMPLETE` or `OK: FRAME_REFERENCED`.

---

## Task 18 — Test the guards for the head, the lid, the lamp and the speed (issue #567)

Added 2026-12-22. Do this task after the firmware of issue #567 is installed. A person must be in the
room with a hand on the E-stop: axes, the lid and the chuck move. Put nothing on the chuck.

> **WARNING — INJURY TO PERSONS**
> Unplug the UV lamp from its relay before Step 18.5. Listen to the relay, or measure its contact.

**Step 18.1** — Reset the board (disconnect and connect the USB). Do not send `G28`. Send these commands
one at a time. Nothing must move.

| Send | The answer must be |
|---|---|
| `M280 P1 S115` | `Lid refused: Z not homed, home first (G28); lid left at 93 deg` |
| `M752` | `SPIN ERR: SPIN_HEAD_LOW -- Z not homed, home first (G28)`, and no `STATE:BOOTING` |
| `M750 S100 D5 A2 C2 H0` | the same `SPIN_HEAD_LOW` line |
| `M753` | the usual bytes from the ODrive. This command must still operate. |

**Step 18.2** — Send `G28`. Make sure that Z goes up first, then the lid opens. Send `M280 P1 S115`. The
lid closes. Send `M750 S1000 D10 A3 C3 H0`. It must end with `OK: CYCLE_COMPLETE`.

**Step 18.3** — Send `M280 P1 S30`. Move the head to a place away from the spin coater and the lid.
Send `G1 Z20 F600`. Send `M280 P1 S115`. With Gripper-A the answer must be
`Lid refused: head low (Z 20.00, limit 0.50), raise it first (G1 Z0); lid left at 30 deg`. The lid must
not move. Send `M750 S100 D5 A2 C2 H0` and `M752`: each one gives a `SPIN_HEAD_LOW` line and the chuck
does not turn. Send `G1 Z0 F600` and `M280 P1 S115` together. The lid must move only after Z is at the
top.

**Step 18.4** — Send `M84`. Send `M280 P1 S30`. The answer must be `Lid refused: Z not homed, ...`. Send
`G28`.

**Step 18.5** — Unplug the UV lamp. Send `M280 P1 S115`, then `M42 P4 S1`. The relay closes. Send
`M280 P1 S30`. Make sure that the relay opens **before** the lid moves and that
`UV LAMP OFF: lid opening` comes. Do this again with `G28` in place of `M280 P1 S30`.

**Step 18.6** — Send `M280 P1 S115`, then `M42 P4 S1`. Start a stopwatch. Send no more commands. The
relay must open after 600 seconds with `UV LAMP OFF: time limit (600 s)`. The UV button of the page must
go to OFF.

**Step 18.7** — Send `M280 P1 S900`. The answer must be `Lid refused: angle above 180 deg; lid left at
<n> deg`, and the lid must not move. Send `M750 S1501`. The answer must be
`SPIN ERR: SPIN_RPM_MAX -- target 1501 RPM is above the limit of 1500 RPM`. The chuck must not turn.

**Step 18.8** — Close the lid (`M280 P1 S115`). Start a spin with the Process Sequencer (1000 RPM, 30 s).
Send `M112`. The chuck must turn freely to a stop, as in Task 6. Reset the board.

**Step 18.9** — Do one Run All with an empty chuck and the UV lamp unplugged. Enable the Homing block
(All axes), the Spin Coater block (1000 RPM, 10 s) and the UV block (10 s). Clear the check boxes of the
Syringe block and the Stamp block, so that nothing is dispensed or pressed. It must complete with no
refusal.

**Step 18.10** — Measure the height of the lowest point of Gripper-A above the bench with the head at the
top (Z0). Send it to the owner. The limit for Gripper-A can then be set to this height - 338 - 5.

Steps 18.11 to 18.14 need the firmware of issue #576. Put nothing on the chuck.

**Step 18.11** — Send `G28`, then `M280 P1 S115`. Send `M750 S1000 D20 A20 C3 H0`. (`A20` makes the
chuck slow down in about 20 seconds after an `M410`, so that you have time.) While the machine measures,
send `M410`. Start a stopwatch. Send `M280 P1 S30` immediately. This line must come:
`Lid: chuck turning at <n> RPM; waiting up to 30 s for it to stop before the lid opens`. The lid must stay
closed until the chuck has stopped, then open. Record the time from `M410` to the start of the lid. The
ODrive controls this slow-down. It is not the time that a free chuck needs to stop. **If the lid opens while the chuck turns
quickly, push the E-stop and tell the owner.** If the chuck does not stop in 30 seconds, the answer must be
`Lid refused: chuck still turning at <n> RPM after 30 s; lid left at 115 deg`. That is also a pass.

**Step 18.12** — Do Step 18.11 again. While the machine waits for the chuck, send `M410` a second time. The
answer must be `Lid refused: stopped while waiting for the chuck (M410); lid left at 115 deg`. The lid must
not move.

**Step 18.13** — Wait until the chuck has stopped. Remove the power from the ODrive only. The gantry motors
must keep their power. If you cannot do this, do not do this step, and write that down. Send `G28`. The lid
must stay closed, with a `G28_LID_HELD` line. Send `M280 P1 S30`. After about one second the lid must open,
with `SPIN WARN: LID_CHUCK_UNKNOWN: chuck speed unreadable; the lid opens anyway. Look at the chuck`.
Then do the second half. Give the ODrive power and wait 30 seconds. **Reset the board** (disconnect and connect
the USB). Without this reset the firmware does not set the speed ramp of the ODrive again, and the chuck can
start with a jerk. Do Step 18.11 again, but remove the power from the ODrive while the machine waits for the
chuck. Now the chuck turns freely: measure the time from the power removal to the stop, and send it to the
owner. After 30 seconds the answer must be
`Lid refused: chuck speed lost while it was turning; look at the chuck, then send it again; lid left at 115 deg`.
Look at the chuck. When it has stopped, send `M280 P1 S30` again. The lid must open, with the `LID_CHUCK_UNKNOWN`
line. If the chuck stops before you can remove the power, write that down. That is not a fault. Give the
ODrive power, wait 30 seconds, reset the board and send `G28` before you do more steps.

**Step 18.14** — Send `M280 P1 S115`. The lid must close immediately, with no line about the chuck. Do this
while the chuck turns, too: do Step 18.11 again and send `M280 P1 S115` in place of `M280 P1 S30`.

---

## Task 19 — Test the syringe guard (issue #568)

Added 2026-12-23. Do this task after the firmware of issue #568 is installed. A person must be in the room
with a hand on the E-stop. Do Step 19.1 first: its result tells if the limit of Y 50 is safe. The steps
below are for the syringe at the place where it is now (`RMR_SYRINGE_PLACE_TODAY`).

> **WARNING — INJURY TO PERSONS**
> Send all moves at the speeds that this task gives. If a command that must be refused starts a move, push
> the E-stop.

**Step 19.1** — Measure the contact with the motors off. Send `G28`. Send `G1 X385 F6000`, then
`G1 B250 F1200`. Wait until the syringe stops. Send `M84`. Push the gantry to the front by hand, slowly, until the
X beam touches the syringe or its holder. Measure how far the gantry moved from its rear stop: this is Y at
the contact. Do this again with X at about 600. Keep X to the right of 385: more to the left, the head can
touch the syringe. Record the values. The scan of 2026-12-05 gives about 69. **If a value is less than 60, stop this task and tell the owner.** Push the gantry
back to the rear stop. Then send `G28`. (The position on the page is not correct after a push by hand.)

**Step 19.2** — Move the head to the middle of the machine. Reset the board (disconnect and connect the
USB). Do not send `G28`. Send these commands one at a time. Each `G28` in this table also
writes a `G28_LID_HELD` line, because Z is not homed. That is correct.

| Send | The answer must be |
|---|---|
| `G91` | `ok` only |
| `G1 X-5 F600` | `Move refused: syringe guard, X, Y or B not homed (G28; until then no X-, Y+ or B+)`. Nothing moves. |
| `G1 Y5 F600` | the same line. Nothing moves. |
| `G1 B5 F600` | the same line. Nothing moves. |
| `G1 X5 F600` | X moves 5 mm to the right. |
| `G90` | `ok` only |
| `G28 X` | `Home refused: X needs Y at its rear stop and B up (Y not homed; look first, then G28 X Y B)`. X does not move. |
| `G28 X Y` | Y moves to the back. Then the same line with `B not homed`. X does not move. |

**Step 19.3** — Press the `Home XYB` button on the page (`HOME` in the middle of the jog pad of the
Controller). Y, B and X must home in this sequence, with no refusal. Send `G28`.

**Step 19.4** — Test the regions with the raw G-code field of the page. The page refuses first (`not sent:`), which
is a pass. Then send the same lines from a serial terminal, so that the firmware answers. Wait for the end of
each move.

| Send | The answer must be |
|---|---|
| `G1 X385 Y0 B0 F3000` | the move operates |
| `G1 B100 F1200` | the syringe moves down |
| `G1 Y60 F600` | `Move refused: syringe guard, beam (look first; then B to 0, Y back, X right)` |
| `G1 X290 F600` | the same line with `head` |
| `G28 X` | `Home refused: X ... (B down; look first, then G28 X Y B)` |
| `G1 Y40 F600` | the move operates |
| `G28 X` | the same line with `Y not at the rear` |
| `G1 B0 F1200`, then `G1 Y60 F600` | both moves operate |
| `G1 B30 F600` | the line with `beam` |
| `G1 Y0 F600` | the move operates |

**Step 19.5** — Do these with an empty syringe or a cup below the tip, and the lid open. From X 600, Y 100,
Z 20, press `Lower` in the Syringe block. The head must go up, then Y to the back, then X to 385, and only then the
syringe goes down. Press `Raise`. Do it again with `Purge`. There must be no refusal.

Do not test the start from the press position (X 111, Y 23) at the place where the syringe is now: the Z
column can touch the shelf there. After the work of issue #583, start `Lower` once from X 111, Y 23, Z 100, with nothing
on the chuck. The head must go up only to Z 75, then Y to the back, then the head to the top, then X to 385.

**Step 19.6** — Close the lid (`M280 P1 S115`). Press `Run` in the Stamp block. It must refuse with `Stamp
refused: the lid was last commanded closed`, and nothing moves. Open the lid. Then connect the page again
(this resets the board) and press `Run` before a `G28`: it must not start.

**Step 19.7** — Only with a special build that has `RMR_SYRINGE_GUARD_TIMING` on: send ten moves with X, Y and
B. Record the largest `syringe guard us:` value. The estimate is 500. Then install the normal build again.

---

## 7. What to send to the owner

Send one report for each task. Put this in each report:

1. The task number.
2. The date and the time.
3. Pass or fail for each step.
4. The full text of each `ERR:` line and each `WARN:` line. Do not summarize them.
5. All measured values.
6. A photograph if the task asks for one.

---

## 8. The questions that only the bench can answer

Send an answer to each of these. The owner cannot continue without them.

| No. | Question | Task |
|---|---|---|
| 1 | After an index search, does `pos_estimate` go to near 0, or hold its value? | 2 |
| 2 | How many seconds does the chuck need to stop from 1500 RPM (the limit since issue #567)? | 9 |
| 3 | Does a good `M752` ever report a `procedure_result` that is not 0? | 7 |
| 4 | Is a brake resistor fitted? What absorbs the regenerated energy? | 12 |
| 5 | Does normal G-code still operate correctly at 250000 baud? **Part answered 2026-08-13: the serial link is correct. Motion is not tested.** | 5 |
| 6 | Does `M112` stop the chuck? Does the board start correctly after it? | 6 |
| 7 | Does `M752` operate correctly immediately after `M750`? | 10 |
| 8 | Does the lid servo shake in the same way as the gripper servo? | 13 |
| 9 | Do both relays operate correctly, and stay off at power-on? | 12 |
| 10 | Does the Mega supply 5 V to `ISOVDD` on J11 pin 9? | 1 |
| 11 | Is the UART on J11 pin 7 and pin 8, and not on pin 3 and pin 4? | 1 |
| 12 | Which firmware is on the Mega — `INDEX_SETTLE` or `HOME_SETTLE`? | 1 |
| 13 | Which ODrive firmware version did the machine use during production? | 2 |
| 14 | Does any record of the first ODrive setup exist anywhere? | 2 |
| 15 | After a motor-power loss and one `M752`, does the chuck mark come back to the frame mark? | 17 |
| 16 | At which Y does the X beam touch the lowered syringe? | 19 |

---

## 9. Conditions that stop the work

Stop and tell the owner if one of these happens:

1. Task 5 fails. Normal G-code has a new fault.
2. Task 2 shows that the encoder has no index reference. Lane B continues, but no new firmware
   design work can start.
3. A good machine reports `no consistent position read`.
4. A good `M752` reports a `procedure_result` that is not 0.
5. The build gives a flash percentage of more than 90 %.
6. A relay stays energized at power-on.

---

## 10. Rules for a change to the firmware

If you write a change to the firmware, obey these rules:

1. One issue, one branch, one pull request. Do not put unrelated corrections together.
2. Build the firmware before you push it.
3. Write the bench steps in the body of the pull request. Write them for a person who does not
   know the history.
4. Correctness is more important than speed. The machine makes real parts.
5. Before you commit, answer these four questions:
   - What was silently correct before, and will now fail loudly? Who handles that failure?
   - Does a new limit imply a physical limit (a speed, a time or a distance) that I did not calculate?
   - Does this change make a document, a comment or a UI text false?
   - Would a good machine now report a fault?

---

## 11. Decisions that you must not change

| No. | Decision | Reason |
|---|---|---|
| 1 | The emergency stop lets the chuck turn freely. It does not command a fast stop. | No one confirmed a brake resistor. A fast stop can damage the DC bus. |
| 2 | After `M112`, recovery is a reset of the board. `M999` does not work. | The firmware stops the interrupts and never receives `M999`. |
| 3 | A failed home operation never moves an existing datum. | The old automatic correction erased the operator datum silently. |
| 4 | A datum is never taken from a chuck that moves. | An incorrect datum breaks the registration between layers. |
| 5 | The dispense volume and the UV cure time belong in the GUI, not in the G-code. | These values change with each elastomer. |
| 6 | `RMR_Controller.html` and `RMR_Touch.html` are the UI. Do not make a new one. | Owner decision. |
