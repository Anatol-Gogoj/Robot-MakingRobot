# Run Sheet — Debug and Repair of the Gantry Machine

**Issue date:** 2026-08-12
**Revised:** 2026-12-23
**Language:** ASD-STE100 Simplified Technical English.
**For:** the on-site colleagues at the bench. The owner is remote.

---

## 1. What this sheet is

This sheet gives the open tasks for the machine. It tells you what to do and in which order.

Most tasks of August are complete. Their results are in [`RUN_SHEET_2026-08_results.md`](RUN_SHEET_2026-08_results.md). Tasks 7, 9 and 10 are open. The spin coater went to its home position
correctly in the tests of 2026-08-19. The firmware of August was merged on 2026-09-14 and installed on
2026-09-17.

The firmware in this repository is newer than that. **The machine can still have the older firmware.**
Task 1 tells you which one it has. "Install the firmware", at the start of Lane B, tells you how to install
the newer one. No one has tested the newer firmware on the machine. Your work shows if it operates correctly.

---

## 2. Words used in this sheet

| Word | Meaning in this sheet |
|---|---|
| Datum | The 0-degree reference position of the chuck. The command `M751` sets it. |
| Index search | A movement of the motor to find the index pulse of the encoder. |
| Index reference | The condition where the position count of the encoder starts at the index pulse. |
| Marker | The last line that a spin command writes. It starts with `OK:` or with `ERR:`. |
| Lane | A group of tasks. |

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
> A recovery of this type erases the datum. After each recovery send `G28`, then `M752`, then `M751`.

---

## 4. Tools and materials

| Item | Used for |
|---|---|
| Ubuntu laptop with PlatformIO | "Install the firmware" |
| USB cable to the Mega 2560 | All tasks |
| Chrome browser or Edge browser | All tasks that use the UI |
| Oscilloscope | Task 13 |
| Multimeter | Tasks 1, 12, 13, 18 and 20 |
| Stopwatch | Tasks 9, 16, 17 and 18 |

---

## 5. Rules for all tasks

1. Do the tasks in the sequence of this sheet.
2. Do one step at a time.
3. Record the result of each step. Record the full text of each `ERR:` line and each `WARN:` line.
4. If a step fails, stop that lane. Tell the owner. Do not go to the next step of that lane.
5. Do not judge a spin cycle only by the phase indicator of the UI. Read the marker line.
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
    While pin 43 is not wired, the firmware does not see the E-stop. It continues to count moves and can
    think that a low head is at the top. After **every** use of the E-stop:
    - Keep the E-stop pressed. Send `M42 P4 S0` and `M42 P42 S0`.
    - Reset the board. Make sure that the UV lamp and the gas valve are off.
    - With Gripper-B, look at the head before you release the E-stop: rule 13.
    - Release the E-stop. Then do rule 13.
    - Tell the owner before you send `G28 C`. The reset also deletes the zero of the spin coater.
11. Since issue #567 the firmware refuses a spin above 1500 RPM (`ERR: SPIN_RPM_MAX`).
12. **Since issue #568 the firmware refuses a jog that moves X to the left, Y to the front or the
    syringe (B) down before the first `G28`.** It writes `Move refused: syringe guard, X, Y or B not
    homed`. Send `G28` first. With Gripper-A, X right, Y back, B up and all Z moves still operate. The firmware for
    Gripper-B permits less (issue #636): until Z is homed, only Y back and B up. For all other moves it writes
    `Move refused: syringe guard, Z not homed`. Until Step 21.5 is complete, `G28` does not home X. Then X to the left, Y to the
    front and B down stay refused after a good `G28` too.
13. **Look at the head before each `G28`.** `G28` moves the head up first. If the head is below the
    syringe or its shelf, the head hits it.

    **With Gripper-B:** if X is to the left of 300 and Y is more than 8, `G28` is dangerous.
    - If the firmware knows the position, it refuses `G28`. Send `G90`, `G1 Z100 F600`, `G1 Y0 F600`, `G1 Z0 F600`, then `G28`.
    - After a reset, an E-stop or a motor-power loss, or if someone pushed an axis by hand, the firmware does not know the
      position. Remove the motor power (push the E-stop). The head can go down then: hold it. Make sure that the lid is fully open. If it is
      not, open it fully by hand first. If the pad touches the chuck, turn the Z screw by hand and lift the head a few millimeters, never
      more than 30. Then push the head to the back by hand, until Y is at its rear end. Do not push it to the right. During the push, look at
      the gap between the head and the lid at the right rear: about 10 mm is left at the rear end (calculated, not measured). Stop if it is
      less than 5 mm, and tell the owner. Then reset the board, release the E-stop and send `G28`.
    - The pages ask before each `G28` that you send: `Is the head behind the chuck (Y 8 or less)?` Look at the
      head before you push **OK**. If you are not sure, push **Cancel**. The home button of the operator panel does not ask:
      do not use it with Gripper-B.

    **With Gripper-A:** if X is to the left of about 300, clear the head first:
    - If someone used the E-stop, reset the board first (rule 10). Without the reset, `G28 B` can open the lid
      into a low head.
    - Send `G28 B`. Only the syringe moves, up to its switch. The lid stays where it is, and the
      line `G28: lid left at <n> deg` comes. With firmware from before issue #567, do not send `G28 B`: it opens the lid first. Use the
      jog button of B in small steps, and look at the syringe.
    - With a firmware that has `RMR_X1P_TOWER` on (none has it now), X to the right is refused after a reset. Do as
      [X1P_FIRMWARE.md](../storage/X1P_FIRMWARE.md) says in "The head after a reset or a loss of motor power".
    - Then move Y to the back and X to the right, with the jog buttons or with relative moves in small steps:
      `G91`, then `G1 Y-5 F600` again and again, then `G1 X5 F600`, and `G90` at the end. Nothing stops these
      moves at the end of the axis: look at the machine. Do not use `G28 Y` or `G28 X` here.
    - After a reset the firmware thinks that X, Y and B are at their home positions. Thus `G1 B0` does not raise the
      syringe, and `G1 Y0` does not move Y to its rear end.
    - Then send `G28`.
14. **Do not run the Stamp block or `DemoProgram.gcode`** until the syringe is at its new place (issue
    #583) and the press heights are measured with a tape. Their moves are for Gripper-A. The guard of issue #568 does not
    stop its Z column at the place where the syringe is now. With Gripper-B the pages refuse both.

---

## 6. The lanes and their sequence

Three lanes exist. Do them one after the other: they use the same machine.

| Lane | Tasks | Start condition |
|---|---|---|
| **A — ODrive** | 1 | Start now. |
| **B — Firmware** | 24, 5, 18, 19, 22, 6 and 8, 7, 9, 10, 16, 17, 23 | Start after Task 1 and "Install the firmware". |
| **B, later** | 20, 21, 25 | Only when the owner tells you to: Task 20 after pin 43 is wired. With Gripper-B on the machine, do Task 21 first, immediately after Task 24. Task 25 only with the powered storage tower. |
| **D — Shop** | 12, 13 | Start after Task 1 and "Install the firmware". |

Inside Lane B, do the tasks in the sequence of this sheet, which is the sequence of the table. Do not do Task 20 now, and Task 21 only with Gripper-B on the
machine: then it comes before Task 5. Tasks 18, 19 and 22
come early, because they test the guards that protect the machine in the other tasks.

Tasks 2, 3, 4, 11, 14 and 15 are closed: [`RUN_SHEET_2026-08_results.md`](RUN_SHEET_2026-08_results.md). The task numbers did not change.
Tasks 6 and 8 passed in August. Do them again in a short form, because the firmware changed after that.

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
> UART on pin 7 and pin 8. `docs/wiring/PIN_MAP.md`, `docs/spincoater/CONTRACT.md` and `M753` are corrected (issue #596).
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

Do these steps after the wiring inspection. Apply the power. **Do not send `G28` before Step 1.10.** With
older firmware, `G28` also pulls the syringe plunger fully back.

**Step 1.8** — Connect to the machine. Send `M115`. Record the build date and the line `Cap:EMERGENCY_PARSER`.
The build date is reliable only if the firmware was built from an empty build folder.

**Step 1.9** — Send `M756`. This command only reads. Use this table to find the firmware:

| The machine writes | The firmware is |
|---|---|
| `Cap:EMERGENCY_PARSER:0` | older than the firmware of 2026-08-12. Stop and tell the owner. |
| `Cap:EMERGENCY_PARSER:1`, and `echo:Unknown command: "M756"` | older than issue #290 (December 2026). The firmware of 2026-09-17 is one of these. `G28` can also move the A axis and the syringe plunger. |
| `echo:RMR_HOMEBITS: homed=` and 6 characters | of issue #290 or later. `G28` also moves the A axis. |
| `echo:RMR_HOMEBITS: homed=` and 7 characters | of issue #393 or later. `G28` moves only Z, the lid, Y, B, the gripper and X. |

The 7 characters do not show that the guards of issues #567, #568 and #576 are in the firmware. The build date
and the version that Step I.1 recorded show that. Rules 10 to 12 and Tasks 18 and 19 need these guards.

**Step 1.10** — Record the answer. Tell the owner before you start Lane B.

---

# LANE B — THE FIRMWARE

## Install the firmware

Do Task 1 first. Do this section when the owner tells you to install a newer firmware.

> **CAUTION — DAMAGE TO EQUIPMENT**
> Remove all items from the chuck. Close the lid. The chuck must be stopped. The installation resets the
> Mega, and the datum is lost.

**Step I.1** — Get the newest `main`. Record the line that the last command writes: it is the version that you
install.

```bash
git switch main && git pull --ff-only && git log -1 --oneline
```

**Step I.2** — Build the firmware. Start in the top folder of the repository. The first command empties the build
folder, so that `M115` shows the correct build date.

```bash
cd firmware/Marlin-2.1.2.7 && pio run -e mega2560 -t clean && pio run -e mega2560
```

**Step I.3** — Record the flash percentage and the RAM percentage. On 2026-12-23 they were about 32 % and
46 %. If your values are very different, stop and tell the owner. If the build fails, stop. Send the full
output to the owner.

**Step I.4** — Close every open page of the UI, the Touch page and the pages on other computers too. An open page
can hold the serial port, and then the upload fails. Install the firmware.

```bash
pio run -e mega2560 -t upload
```

**Step I.5** — Open `ui/RMR_Controller.html` from the same repository in Chrome. The page and the firmware
must have the same version. An older page can think that a refused move is complete. Connect at 250000 baud.

**Step I.6** — Send `M753`. This command examines the serial link to the ODrive. It does not move anything.
It must report the bus voltage, about 24 V. If it does not, the serial link is dead. Go back to Task 1. Do
not continue in this lane.

**Step I.7** — Do Steps 1.8 to 1.10 of Task 1 again.

> **NOTE — the serial port can stop after you install firmware**
> The Mega can get a new device number when the new firmware starts. The UI then cannot connect, and the
> name `/dev/rmr-mega` can be absent. Do these things in this order, and stop when **Connect** works:
> 1. Reload the page. Push **Connect** and select the port again.
> 2. Remove the USB cable of the Mega and connect it again. Reload the page and push **Connect**.
> 3. If nobody is at the machine, do this on the laptop instead of step 2:
> ```
> DEV=$(basename $(dirname $(grep -l 2341 /sys/bus/usb/devices/*/idVendor)))
> echo "$DEV" | sudo tee /sys/bus/usb/drivers/usb/unbind
> sleep 2
> echo "$DEV" | sudo tee /sys/bus/usb/drivers/usb/bind
> ```
> Then reload the page, push **Connect** and select the port again. Issues #64 and #65.

---

## Task 24 — Which head is this firmware for? (issue #542)

Do this task after each installation. It moves nothing. The USB cable is sufficient.

> **CAUTION — DAMAGE TO EQUIPMENT**
> The firmware cannot see which head is on the machine. If the head and the firmware do not agree, the head can hit the
> frame. Do not send `G28`.

**Step 24.1** — Look at the machine. Record which head is on the Z axis: Gripper-A (fingers) or Gripper-B (round ring).

**Step 24.2** — Send `M211`. One line shows `Min:` and `Max:` with all axes. Compare X, Y and Z with this table:

| The firmware is for | X | Y | Z |
|---|---|---|---|
| Gripper-A | 0 to 770 | 0 to 200 | 0 to 186 |
| Gripper-B | 16 to 770 | 0 to 170 | 0 to 40 |

Since issue #636 the firmware and the pages in `main` are for Gripper-B. Its values change when the machine is measured (Task 21). The
owner then gives you the new values.

**Step 24.3** — The head of Step 24.1 and the firmware of Step 24.2 must agree. If they do not, or if the values are not
in the table, stop. Do not send `G28`. Tell the owner.

**Step 24.4** — Open each control page and connect it. The page asks for the same values itself. If they are not the
values of the page, a red bar at the top says:
`This page is for Gripper-B, the board is built for other limits. Open the page that belongs to the firmware.`
(or `Gripper-A`). The page then starts no run, no spin and no program, and the gripper buttons do not operate.
Jog, console, Stop and E-stop continue to operate. There must be no red bar.

> **CAUTION — DAMAGE TO EQUIPMENT**
> No red bar does not mean that the head is correct. The page compares itself with the firmware only. If the page and the
> firmware are both for Gripper-A and Gripper-B is on the machine, there is no red bar. `G28` then moves the feet that push off a
> mask. Step 24.1 is the only check of the head.

> **NOTE**
> Firmware from before issue #542 shows the values of Gripper-A for each head.

---

## Task 5 — Test the normal G-code (the most important test)

This test has the highest consequence in Lane B. The change `EMERGENCY_PARSER` alters the serial
receive path for **every** command, not only for the spin coater commands.

**Step 5.1** — Send `G28`. Make sure that this occurs in the correct sequence: Z goes to its home position,
the lid opens, Y, then B, then X. With Gripper-A the gripper closes before X. A, U and C must not move.

**Step 5.2** — Move X, Y, Z and B with `G1`. Make sure that each axis moves the correct distance in
the correct direction. Move Y only at X 385: more to the left the firmware for
Gripper-B refuses it. Move Z only at X 385 and Y 0, and not lower than `G1 Z20`. Send `G1 Z0` before you
move X or Y again. Do not move C: it needs `G28 C`, which pulls the plunger fully back. Do not send
`G28 A` or `G28 U`. They are for the storage towers, which are not on the machine. The firmware then turns the motor for the full
length of a tower (195 mm for A, 226 mm for U) before it stops. A mechanism that is still connected to that
driver hits its end. Since issue #568, send `G1 X385 F6000` before you move B down, and keep Y at 0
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

Do not use `DemoProgram.gcode` here (rule 14).

**Step 5.5** — Send many jog commands quickly. Make sure that Marlin does not lose a command.

> **NOTE**
> The change `EMERGENCY_PARSER` also compiles the commands `M0` and `M1` into the firmware.
> Before this change, `M0` gave the reply "Unknown command". Now `M0` stops the program until an
> `M108` command comes. Look for `M0` and `M1` in each G-code file before you run it.

**Step 5.6** — If any part of Task 5 fails, stop Lane B. Tell the owner immediately.

The results of August are in [`RUN_SHEET_2026-08_results.md`](RUN_SHEET_2026-08_results.md).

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
Send `G1 Z20 F600`. Send `M280 P1 S115`. The answer must be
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
Send `M112`. The chuck must turn freely until it stops. Nothing brakes it, so this takes time. Keep the lid closed
until the chuck has stopped. Then reset the board.

**Step 18.9** — Do one Run All with an empty chuck and the UV lamp unplugged. Enable the Homing block
(All axes), the Spin Coater block (1000 RPM, 10 s) and the UV block (10 s). Clear the check boxes of the
Syringe block and the Stamp block, so that nothing is dispensed or pressed. It must complete with no
refusal.

**Step 18.10** — Measure the height of the lowest point of the head above the bench with the head at the
top (Z0). Send it to the owner. The limit for this head can then be set to this height - 338 - 5.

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

**Step 18.13** — Wait until the chuck has stopped. Send `M280 P1 S30`, then `M280 P1 S115`. The firmware must read the
stopped chuck one time: since issue #598 it remembers the last speed. Remove the power from the ODrive only. The gantry motors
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
writes `G28: lid left at 93 deg`, and the lid does not move. That is correct: since issue #404 the lid moves
only when X, Y, Z and B are all homed.

| Send | The answer must be |
|---|---|
| `G91` | `ok` only |
| `G1 X-5 F600` | `Move refused: syringe guard, X, Y or B not homed (G28; until then no X-, Y+ or B+)`. Nothing moves. |
| `G1 Y5 F600` | the same line. Nothing moves. |
| `G1 B5 F600` | the same line. Nothing moves. |
| `G1 X5 F600` | X moves 5 mm to the right. |
| `G90` | `ok` only |
| `G28 X` | `Home refused: X and Y need the head up: Z not homed, home first (G28)`. X does not move. |
| `G28 X Y` | the same line. X and Y do not move. |
| `G28 X Y Z` | Z goes up, then Y moves to the back. Then `Home refused: X needs Y at its rear stop and B up (B not homed; look first, then G28 X Y B)`. X does not move. |

With the firmware for Gripper-B, the four moves of this table, `G1 X5` too, get this line, and nothing moves:
`Move refused: syringe guard, Z not homed (look first; until then only Y back and B up)`. The page asks before each `G28`: look at
the head, then push **OK**.

**Step 19.3** — Press the home button on the page (`HOME` in the middle of the jog pad of the Controller, `HOME ALL`
on the Touch page). Z, Y, B and X must home in this sequence, with no refusal. The lid opens after Z.

**Step 19.4** — Test the regions with the raw G-code field of the page. The page refuses first (`not sent:`), which
is a pass. Then send the same lines from a serial terminal, so that the firmware answers. Wait for the end of
each move. Keep the head at the top (`G1 Z0`): with a low head `G28 X` gives a different line (Step 22.3).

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

With Gripper-A, do not test the start from the press position (X 111, Y 23) at the place where the syringe is now: the Z
column can touch the shelf there. With Gripper-B, Step 21.9 tests the way out. After the work of issue #583, start `Lower` once from X 111, Y 23, Z 100, with nothing
on the chuck. The head must go up only to Z 75, then Y to the back, then the head to the top, then X to 385.

**Step 19.6** — Only with Gripper-A: with Gripper-B the Stamp block does not operate. Close the lid (`M280 P1 S115`). Press `Run` in the Stamp block. It must refuse with `Stamp
refused: the lid was last commanded closed`, and nothing moves. Open the lid. Then connect the page again
(this resets the board) and press `Run` before a `G28`: it must not start.

**Step 19.7** — Only with a special build that has `RMR_SYRINGE_GUARD_TIMING` on: send ten moves with X, Y and
B. Record the largest `syringe guard us:` value. The estimate is 500. Then install the normal build again.

---

## Task 22 — Test the Stop, the rules of `G28` and a lost link of the ODrive (issues #594, #593, #404 and #598)

Added 2026-12-24. Do this task after the firmware of these issues is installed. A person must be in the room with a hand on
the E-stop. Put nothing on the chuck. Disconnect the UV lamp from its relay.

Some steps send more than one line at the same time. Use a serial terminal that can send a block of text. The field for one command on
the page is not sufficient.

**Step 22.1** — Send `G28`, then `M280 P1 S115`. Send `M750 S500 D20 A3 C3 H0`. When the chuck turns, send these two lines at the
same time: `G1 X50 F3000` and `M750 S500 D20 A3 C3 H0`. Then send `M410`. The spin must end with `STATE:STOPPED` and `OK: ABORTED`. Then
these two lines must come, each with its `ok`:
- `Skipped after Stop: G1 X50 F3000`
- `Skipped after Stop: M750 S500 D20 A3 C3 H0`

The gantry must not move and the chuck must not start again. Then send `G1 X50 F3000`: it must operate.

**Step 22.2** — Send `G4 S60` and `M42 P4 S0` at the same time. After five seconds send `M410`. Both commands must end at once, each with its
`ok`, and no `Skipped` line comes.

Then send `M280 P1 S115`, and `M750 S500 D20 A10 C3 H0`. When `STATE:MEASURING` comes, send `M410` and at once `G28`: the chuck
still slows down then. After the `chuck turning` line, send `M410` again. If the chuck stops before you can do this, that is no fault: write it down. Z homes, then
`Skipped after Stop: G28; lid left at 115 deg` must come. The lid, Y, the syringe and X must not move.

**Step 22.3** — Wait until the chuck has stopped. Send `G28`. Move the head to a place where nothing is below it, then send `G1 Z20 F600`. Send
`G28 X Y B`. These lines must come: `Home refused: X and Y need the head up: head low (Z 20.00, limit 0.50), raise it first (G1 Z0)`, then
`G28_LID_HELD` with the same reason. Only the syringe can move. X and Y must not move. Then send `G28`. All four axes must home.

**Step 22.4** — Do this step only if no filled syringe is installed, because `G28 C` pulls the plunger fully back. Send
`M280 P1 S115`. Reset the board (disconnect and connect the USB). Send `G28 C`. The lid must not move, and
`G28: lid left at 93 deg` must come. Send `G28`.

**Step 22.5** — Do this step only if you can remove the power from the ODrive alone. Send `G28` and `M280 P1 S115`. Send
`M750 S500 D30 A3 C3 H0`. When `STATE:MEASURING` comes, remove the power from the ODrive. Wait for `MEASURE_LINK_LOST`. Send `M280 P1 S30`
at once. `Lid: chuck speed lost, last read <n> RPM; waiting up to 30 s for it to stop before the lid opens` must come. After 30 seconds the answer
must be `Lid refused: chuck speed lost while it was turning; ...`. Look at the chuck. When it has stopped, send `M280 P1 S30` again: the lid must
open, with the `LID_CHUCK_UNKNOWN` line. Give the ODrive power, wait 30 seconds, reset the board and send `G28`.

**Step 22.6** — Do this step only if pin 43 is wired. Send `G28`. Send `G1 X400 F6000` and wait. Push the E-stop. `MOTOR POWER LOST` must come.
Release the E-stop and wait 30 seconds. Then send these commands one at a time.

| Send | The answer must be |
|---|---|
| `G91` | `ok` only |
| `G1 X5 F600` | `Move refused: re-home (G28) after motor power loss`. Nothing moves. |
| `G28 B` | `G28: lid left at <n> deg`. Only the syringe can move. |
| `G1 X5 F600` | X moves 5 mm to the right. |
| `G1 X-5 F600` | the `Move refused: re-home` line again. Nothing moves. |
| `G1 Z1 F600` | the same line. Nothing moves. |
| `G90` | `ok` only |
| `G28` | all four axes home, and the lid opens |
| `G1 X380 F6000` | the move operates |

With the firmware for Gripper-B, the `G1 X5` after `G28 B` gets the `Move refused: re-home` line too, and nothing moves (rule 13).

---

## Task 20 — Test the refusals without motor power (issue #569)

Added 2026-12-23. **Do this task only when pin 43 is wired and the owner tells you to.** The function is off in the
usual firmware. If pin 43 is not wired, the firmware with this function refuses each home, each move, each spin
and the UV lamp.

> **WARNING — INJURY TO PERSONS**
> Disconnect the UV lamp from its relay for this task. A person must be in the room with a hand on the E-stop.
> Put nothing on the chuck.

**Step 20.1** — Do this before you install the firmware. Disconnect the wire of pin 43 from the Mega. Set the multimeter to
resistance. Measure between this wire and the 0 V of the Mega. With motor power on, the value must be near 0 ohm. With the E-stop pushed, the circuit must be open. If not, stop and tell the owner.

**Step 20.2** — Connect the wire again. Do Step I.1 of "Install the firmware" first. Then, in
`firmware/Marlin-2.1.2.7/Marlin/Configuration_adv.h`, remove the `//` before `#define RMR_MOTOR_POWER_REQUIRED`. Then
continue at Step I.2. Do not do Step I.1 again after the edit: `git` can refuse, or it can change the version.

**Step 20.3** — Push the E-stop. Reset the board (disconnect and connect the USB). Wait 5 seconds. This line must come
one time: `Motor power not seen on pin 43: moves, G28, spins and the UV lamp are refused until it is`. Then send
these commands one at a time. Nothing must move and the lamp relay must not click.

| Send | The answer must be |
|---|---|
| `G28` | `Home refused: no motor power (E-stop, contactor or the wire to pin 43)` |
| `G1 X10 F600` | `Move refused: no motor power (...)` |
| `M752` | `ERR: SPIN_NO_POWER -- no motor power (...)` |
| `M280 P1 S30` | `Lid refused: no motor power (...); lid left at 93 deg` |
| `M42 P4 S1` | `UV refused: no motor power (...)` |
| `M42 P4 S0` | `ok` only |

**Step 20.4** — Release the E-stop and apply motor power again. `Motor power restored` must come. Wait 30 seconds, so that
the ODrive is ready. Send `G28`. It must operate as in Step 5.1.

**Step 20.5** — Send `M280 P0 S90` (with Gripper-B `M280 P1 S30`: its servo 0 moves other parts). The board waits approximately 2 seconds in this command. In that time, push the E-stop
and apply motor power again at once. `MOTOR POWER LOST` must come. Send `G1 X10 F600`: it must be refused. Wait 30 seconds. Send `G28`.
If you cannot do this in 2 seconds, record that and continue.

**Step 20.6** — Look for a false loss. Send the program of Step 5.4 again and again for 5 minutes. Then move Z and B between 0 and 20 at
`F3000`, with X at 385 and Y at 0, for 2 minutes. `MOTOR POWER LOST` must not come.

**Step 20.7** — With no axis in motion, disconnect the wire of pin 43 at its terminal. `MOTOR POWER LOST` must come. Connect it
again and send `G28`.

If a step fails, put the `//` back, install the usual firmware again from Step I.2 and tell the owner.

At the end of this task, tell the owner that `Configuration_adv.h` has an edit that is not committed. The owner decides
what to do with it.

---

## Task 21 — Test Gripper-B: `G28`, and the way to the chuck and back (issues #545 and #636)

Added 2026-12-23. Changed 2026-12-28 for Gripper-B on its own collar, with the syringe at the place where it is today. **Do this
task when the owner tells you to, before all other tasks that move the head.** A person must be at the E-stop.

> **CAUTION — DAMAGE TO EQUIPMENT**
> There is no crash switch. Nothing stops the head when it moves down into something. Look at the head during every move down.
>
> At the chuck the Z column is below the rails that hold the syringe. If the head goes up there, the column hits them. The only
> way in: Y to 8 or less, Z down to 100, Y to the front, then down. The only way out: Z up to 100, Y back to 8 or less, then up.
> The firmware stops a wrong lift only while it knows the position. Never push the head by hand between two steps. X and Y let go
> after 120 seconds without a move, and the firmware does not see a push. If it occurs, do rule 13.
>
> Do not define `RMR_X_SWITCH_MOVED` before Step 21.5.

Before you start, make sure that Task 24 is complete, that it shows the values of Gripper-B, and that the pages show no red bar.
After each reset this line must come: `No crash switch in this build: a person must watch every move down`.

**Step 21.1** — Remove the motor power. The head can go down then: hold it. The head must be near its highest position, Y at
the back and the syringe up. Push the head slowly to the left by hand until the X switch clicks. The head must not touch the frame. Measure the
smallest gap between the head and the frame at the click. If the gap is less than 5 mm, or if the head touches the frame first,
attach a block to the bumper of the switch, so that the switch clicks earlier, and measure again. Record the gap and the
length of the block.

**Step 21.2** — Push the head to about the middle of X, and Y to the back. The head must be less than 50 mm below its highest
position, because the Z home searches only 60 mm. If it is lower, turn the Z screw by hand: a Z jog is refused before
Z is homed. Apply the motor power. Send `G28 Z` on the page. The page must ask if the head is behind the chuck. Push **Cancel**:
nothing must move. Send `G28 Z` again, look at the head, and push **OK**. Z must go up to its switch.

**Step 21.3** — Send these commands one at a time. The page asks before each `G28`.

| Send | The answer must be |
|---|---|
| `G28 Y B` | The lid opens. Then Y and B go to their home positions. X does not move. |
| `G28 X` | `Home refused: X switch not checked for Gripper-B (...)`. X does not move. |
| `G91` | `ok` only |
| `G1 X10 F600` | X moves 10 mm to the right. |
| `G1 B30 F600` | `Move refused: syringe guard, X, Y or B not homed (...)`. Nothing moves. |
| `G90` | `ok` only |

If a motor-power loss occurs before Step 21.5, `G28` alone does not permit moves again, because it includes X. Send
`G28 Y Z B`.

**Step 21.4** — Tell the owner the gap and the length of the block. Continue only when the owner agrees.

**Step 21.5** — In `firmware/Marlin-2.1.2.7/Marlin/Configuration_adv.h`, remove the `//` before `#define RMR_X_SWITCH_MOVED` and
set `RMR_X_SWITCH_SHIFT` to the length of the block. In both pages set the first X value of `HEADS.B` to the same number. Build and install
from Step I.2, not from Step I.1. Do Task 24 again: the X minimum must be the new number. Look at the head: it must be behind the
chuck and less than 50 mm below its highest position. Send `G28` with a hand on the E-stop. Z goes up, the lid opens, Y and B
go home, then X goes to the switch and stops with the same gap. The feet that push off a mask must not move. Send `M114`: X and
Y must be the `Min:` values of Task 24.

**Step 21.6** — Send `G1 X200 F3000`. Then send `G1 Y20 F600`. Nothing must move. The page shows `Move not sent: the Z column would
hit the rails that carry the syringe`. From a serial terminal the answer is
`Move refused: syringe guard, rails (left of X 300 and in front of Y 8 Z must be 100 or more; way out: Z to 100, Y back to 8, then up)`.

**Step 21.7** — With the head at the top, measure the height of the head's lowest point above the bench, and the height of the
chuck. Send both to the owner. The owner gives you the new Z limit. Set it as `Z_MAX_POS` for Gripper-B in
`Configuration_adv.h` and in `HEADS.B` in both pages. Install the firmware from Step I.2, and do Task 24 again.

**Step 21.8** — The chuck must be empty and stopped, and the syringe up. Send `G28`, then `M280 P1 S30`, then `G90`, then
`G1 X117 F3000`. Look at the lid: it must be fully open before Z goes down. By calculation the head touches the lid if the lid is 5 degrees
short of fully open.
Now go in slowly. Look at the gaps between the column and the rails, between the column and the syringe, between the head and the
basin, and between the head and the open lid at the right rear. The gap to the lid is smallest at Y 0 with the head low: about 10 mm by
calculation. If a gap is less than 3 mm, send no more moves in and go back the same way. Do not move X while the head is in the
basin: the firmware does not stop it, and the head hits the wall. Push the E-stop only if something touches or moves in the wrong direction: the
head can go down when the motors have no power.
1. Move Z down to 100 in steps of 10 mm (`G1 Z10 F300`, `G1 Z20 F300`, and so on). Y stays at 0.
2. Move Y to 31 in steps of 5 mm (`G1 Y5 F300`, and so on).
3. Move Z down in steps of 10 mm, and in steps of 1 mm for the last 10 mm. Stop above the chuck.
4. Record X, Y and Z, and the smallest gap that you saw at each of the four places.

**Step 21.9** — Send `G28` at this place. It must be refused with `Home refused: head under the syringe rails (way out: Z to 100, then
Y back to 8 or less, then G28)`. Nothing must move. Then push **Stop**. In the Syringe block set the height to 0 and push **Lower**.
The head must go up to Z 100, then Y to the back, then the head to the top, then X to 385. It must not touch anything. While
Y goes to the back, look at the gap between the head and the open lid. If you do this with typed commands, use `G90`, `G1 Z100 F600`, `G1 Y0 F600`, `G1 Z0 F600`, in this sequence.

**Step 21.10** — Send `G1 X400 F6000` and wait. Push the E-stop. If pin 43 is wired, `MOTOR POWER LOST` must come. Do rule 10,
then rule 13, then send `G28`. All four axes must home.

At the end of this task, tell the owner that `Configuration_adv.h` and the two pages have edits that are not committed. The owner decides
what to do with them.

---

## Tasks 6 and 8 — Test the emergency stop and the bounded waits again

Both tasks passed on 2026-08-19, except Step 6.4. The full steps and the results are in
[`RUN_SHEET_2026-08_results.md`](RUN_SHEET_2026-08_results.md). The firmware changed after that. This is the short form.

> **WARNING — INJURY TO PERSONS**
> The chuck turns freely after `M112`. It takes time to stop. In Step 8.2 the chuck continues to turn at
> about 110 RPM until you stop it. Keep the lid closed until the chuck has stopped.

Before each `M750`, send `G28`. When it is complete, send `M280 P1 S115` to close the lid.

**Step 6.1** — Send `M750 S1000 D30 A3 C3 H0`. While the chuck turns, send many `M114` commands. Then send
`M112`. The chuck must turn freely and then stop.

**Step 6.2** — Wait until the chuck has stopped. Disconnect in the UI and connect again. Marlin must start.
The chuck must stay stopped.

**Step 6.3** — Send `G28`, `M280 P1 S115`, `M752` and `M751`. `M752` must end with `OK: FRAME_REFERENCED`, and `M751` with
`OK: HOME_SET`.

**Step 8.1** — Send `M750 S1000 D10 A3 C3 H1`. It must end with `OK: CYCLE_COMPLETE`.

In Steps 8.2 and 8.3 you disconnect the serial link of the ODrive. It is the small plug in the middle of the
connector J11 (pins 7 to 12). You can also disconnect the wires at the Mega pins 16 and 17. **Do not touch the
wide plug (pins 13 to 30).** It has the wires of the encoder.

**Step 8.2** — Send `M750 S100 D30 A3 C3 H0`. When `STATE:MEASURING` comes, disconnect the serial link.
`MEASURE_LINK_LOST` must come in about 3 seconds, with no statistics block. The stop command cannot go to the
ODrive, so the chuck continues to turn. Connect the link again and send `M112`. If the chuck does not slow down,
push the E-stop or use the main power switch. When the chuck has stopped, disconnect in the UI and connect again.

**Step 8.3** — Send `M750 S300 D10 A3 C20 H0`. When `STATE:RAMP_DOWN` comes, disconnect the serial link.
`DECEL_LINK_LOST` must come in about 3 seconds. The chuck must slow down and stop. If it does not, connect the
link, send `M112`, and use the E-stop or the main power switch if that does not help. Connect the link again
after the test.

Do not do Step 6.4 of August (the USB cable disconnected while the chuck turns). It failed, because `M750`
does not look for the computer (issue #81). In each spin cycle, keep the main power switch in reach.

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

> **HOLD**
> Do not do Steps 7.4 to 7.7 until the owner tells you to do them.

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

## Task 9 — Measure the coast time (a question that the owner needs)

This task measures how long the chuck turns when the drive is off. An E-stop and `M112` stop it in this way.

**Step 9.1** — Remove all items from the chuck. Send `G28`. Send `M280 P1 S115` to close the lid.

**Step 9.2** — Send `M750 S1500 D30 A5 C3 H0`. 1500 RPM is the highest speed that the firmware accepts since
issue #567.

> **NOTE — a spin test above 1500 RPM (issue #636)**
> Only when the owner tells you to. It needs a special build, with `RMR_SPIN_TEST_RPM` in `Configuration_adv.h`. The board then writes
> `Spin test build: M750 takes up to 3000 RPM. Dry chuck, nothing on it, lid closed` when it starts. The chuck must be dry and empty, and the lid
> closed. Type the command in the console: the pages do not accept more than 1500. Use slow ramps (for example `A10 C10`), because nobody
> knows yet which voltage the power supply accepts when the chuck slows down. Increase the speed in steps of 250 RPM. Stop at the first
> vibration or `ERR:` line. Install the normal firmware again after the test.

**Step 9.3** — When `STATE:MEASURING` comes, send `M112` and start the stopwatch. The chuck turns freely. Keep
the lid closed. Look through the lid. Stop the stopwatch when the chuck stands still. Record the time in seconds.

**Step 9.4** — Disconnect in the UI and connect again. Send `G28`.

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

## Task 16 — Test the boot without an index search (issue #45, ADR-0026)

Added 2026-12-02. Do this task after the firmware of issue #45 is installed. A person must be in the
room: the index search turns the chuck. Put nothing on the chuck. The lid can stay open for the
index searches (ADR-0017). Close the lid before each `M750` (`M280 P1 S115`).

Send `G28` after each reset and each power-on, before the first `M752`, `M750` or `M280 P1`. If you used the
E-stop, do the steps of rule 10 first (section 5). The steps below do not repeat this. Send `G28` with the lid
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

> **HOLD**
> Do not do Step 16.5 until the owner tells you to do it. It is the same test as Steps 7.4 to 7.7.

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
sees a motor-power loss, and nothing in this task can pass. **If the contact is not wired, skip this
task and write that down. That is not a failure.** To check it, open the E-stop once after a reset: the
line `MOTOR POWER LOST` must come. If the contact is wired and the line does not come, stop and tell the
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

## Task 23 — Test that the chuck stops at the same angle each time (issue #616)

Added 2026-12-25. Do this task after the firmware of issue #616 is installed. A person must be in the room with a hand on
the E-stop. Do not touch the chuck while its motor is on. Send `G28` first.

Attach the usual disk to the chuck in the same way as for a real device. Make sure that it cannot come loose. Put nothing
else on the chuck. The disk stays on for the full task, also for `M752`: its mass is a part of this test, and the bare chuck
is too small for the photographs.

The motor now stays on until the chuck stands. Then the firmware turns it off and reads the angle again. `HomeSettleErr` is
that angle at rest. Its older values are the angle at the moment when the motor went off.

Make a thin mark on the rim of the disk and a thin mark on the frame next to it. Put the camera on a stand, so that it
does not move between the photographs. Put a ruler in the picture, at the height of the marks.

**Step 23.1** — Send `M752` and wait for the last line. Turn the disk by hand until the marks are in line. Let it go and wait until it
stands by itself. Send `M751`. Make sure that it ends with `OK: HOME_SET`. In this way the zero is at an angle at which the
chuck can rest. Take a photograph.

**Step 23.2** — Do this ten times, and do not reset the board between them:
1. Close the lid (`M280 P1 S115`). Send `M750 S1000 D10 A5 C3 H1`. If the motor power comes from a separate 24 V bench
   supply, use `A10 C20` and not `A5 C3`.
2. Make sure that the last line is `OK: CYCLE_COMPLETE`.
3. Open the lid. Do not touch the disk. Take a photograph of the marks.
4. Record `HomeSettleErr`, the `DEG` of the last `TELEM:` line, and each `WARN:` line with the word `Chuck` or `Angle`.

Measure the distance between the marks in each photograph. Change it to degrees: distance x 57.3 / radius of the mark on
the disk, both in mm. Give the angles to one side a plus and the angles to the other side a minus. The largest and the
smallest of the ten angles must be at most 0.27 deg apart. That is 0.5 mm at a radius of 105 mm.

Make sure that the photographs and `DEG` agree. `DEG` 0.90 is 0.90 deg to one side, and `DEG` 359.10 is 0.90 deg to the other
side. `HomeSettleErr` and `<n>` in the warnings have no sign: they show 0.90 for both, and these two angles are 1.8 deg apart.
Thus use the photographs and `DEG` to compare the ten angles, and not `<n>`.
- `WARN: Chuck rests <n> deg from the zero angle (goal 0.18)` is not a failure. If the ten angles
  are at most 0.27 deg apart, the layers still match. Record it and tell the owner.
- `WARN: Chuck not at rest yet` or `WARN: Angle at rest not readable`: record how often it comes, and tell the owner.

If you have time: after the tenth photograph, make sure that the last line has come and the disk does not move. Push the disk
down gently by hand, about 60 mm from its center, as a stamp does. Stop if the disk tips. Remove your hand and take one more
photograph. It shows if a press turns the chuck (issue #340). Do not count it with the ten.

**Step 23.3** — Send `M752` five times, without a spin between them. Make sure that each one ends with
`OK: INDEX_COMPLETE`. Record the time from `STATE:HOME_SETTLE` to the last line. The firmware needs less than 1 second more
than before this change.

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

**Step 13.2** — Only with Gripper-A on the machine. Send `M280 P0 S120`. Look at the pulse while the servo holds the position.
Measure the change in the pulse width. Record the value.

- A large and irregular change shows a firmware timing fault.
- A clean and stable pulse shows a fault in the servo or in the mechanism.

**Step 13.3** — Connect the oscilloscope to the 5 V supply at the servo connector. Look at the
voltage while the servo shakes. Record the value.

**Step 13.4** — Compare the shake when the machine is not moving with the shake when an axis moves
quickly. If the shake changes with the step rate, the fault is in the firmware timing.

**Step 13.5** — Send `G28`, but only if Step 1.9 showed 7 characters. With older firmware `G28` pulls the
syringe plunger back: ask the owner first. Then send `M280 P1 S90` to the lid servo with no load. Find if the lid servo shakes in
the same way. This step separates an electrical fault from a mechanical fault.

**Step 13.6** — Install a digital servo in place of the analog servo. Find if the shake stops.

**Step 13.7** — Send all the measurements to the owner.

---

## Task 25 — First motions of the X1P storage tower (issue #638)

Do this task only when the powered tower is there and the board has a firmware with `RMR_X1P_TOWER` on. The firmware from the
repo has it off. A person must be in the room with a hand on the E-stop.

**Step 25.1** — Read [X1P_FIRMWARE.md](../storage/X1P_FIRMWARE.md). Do the seven steps of its section "First motions" in their order. Record the
value of each number that you change, and send the list to the owner.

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

Send an answer to each of these. The numbers that are not in the table are answered or not necessary now.

| No. | Question | Task |
|---|---|---|
| 2 | How many seconds does the chuck need to stop from 1500 RPM with the drive off? | 9 |
| 3 | Does a good `M752` ever report a `procedure_result` that is not 0? | 7 |
| 4 | Is a brake resistor fitted? What absorbs the regenerated energy? | 12 |
| 5 | Does normal G-code operate correctly with the installed firmware? | 5 |
| 7 | Does `M752` operate correctly immediately after `M750`? | 10 |
| 8 | Does the lid servo shake in the same way as the gripper servo? | 13 |
| 9 | Do both relays operate correctly, and stay off at power-on? | 12 |
| 10 | Does the Mega supply 5 V to `ISOVDD` on J11 pin 9? | 1 |
| 11 | Is the UART on J11 pin 7 and pin 8, and not on pin 3 and pin 4? | 1 |
| 12 | Which firmware is on the Mega? | 1 |
| 15 | After a motor-power loss and one `M752`, does the chuck mark come back to the frame mark? | 17 |
| 16 | At which Y does the X beam touch the lowered syringe? | 19 |
| 17 | Does the motor power input give a false loss while the axes move? | 20 |
| 18 | How large is the gap between Gripper-B and the frame when the X switch clicks? | 21 |
| 19 | Does the chuck come to rest at the same angle after each spin, and how far from the zero? | 23 |
| 20 | How large are the smallest gaps on Gripper-B's way to the chuck: column to rails, column to syringe, head to basin, head to the open lid? | 21 |

---

## 9. Conditions that stop the work

Stop and tell the owner if one of these happens:

1. Task 5 fails. Normal G-code has a new fault.
2. A good machine reports `no consistent position read`.
3. A good `M752` reports a `procedure_result` that is not 0.
4. The build gives a flash percentage of more than 90 %.
5. A relay stays energized at power-on.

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
