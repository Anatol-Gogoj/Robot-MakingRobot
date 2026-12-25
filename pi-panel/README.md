# RMR Integrated Touch Panel (Raspberry Pi)

Turns a Raspberry Pi and a generic 10″ touchscreen into a built-in operator panel for the
machine. The Pi owns the USB link to the Arduino Mega (Marlin). The web UI runs in a browser on
the Pi and talks to the Pi over a **WebSocket** instead of the browser's Web Serial API.
`RMR_Touch.html` is the operator page; `RMR_Controller.html` works the same way and is the one to
open for debugging and tuning.

Because the browser no longer needs Web Serial, **any browser works**, such as Firefox or a
lightweight WebKit kiosk (`cog`). Chromium is not required.

The Pi panel is not in service on the machine yet; the instructions below have not been run end
to end on the final hardware.

## Architecture

```
   10" touch  (HDMI video  +  USB touch-HID)
        │
   ┌────┴─────┐   browser (Firefox / cog kiosk) → RMR_Touch.html  (bridge mode auto-selected)
   │  Pi 4/5  │        │  WebSocket ws://localhost:8765   (+ static HTTP :8000)
   │          │   ┌────┴─────────────┐
   │          │   │ rmr_bridge.py    │  owns the serial port, fans out to all clients
   │          │   └────┬─────────────┘
   └────┬─────┘        │
        │ USB  /dev/rmr-mega @ 250000     ← the only control link
   ┌────┴─────┐
   │ Mega 2560│   Marlin  (M750 drives the spincoater)
   └────┬─────┘
        │ Serial2 UART (pins 16/17, 115200)
   ┌────┴─────┐
   │ ODrive S1│──▶ motor
   └────┬─────┘
        ╎ USB → Pi  (OPTIONAL: /dev/rmr-odrive, for odrivetool / debugging only)
```

The Mega drives the ODrive over Serial2 (`M750` to `M754`), so run-time control is one USB link
(Pi to Mega). Wiring the ODrive's USB to the Pi is only a convenience for `odrivetool` during
calibration and tuning; it is not used at run time.

## Hardware

- **Raspberry Pi 4 (2 to 4 GB) or Pi 5.** A Pi 3 struggles with a browser UI.
- **10″ touchscreen:** HDMI video with **USB-HID capacitive touch** is the most universal
  (plug-and-play on Linux, no driver). Avoid panels that need a vendor touch driver.
- A separate **5 V / 3 A** supply for the Pi (do not power it from the Mega).
- The screen's own supply, if it has a DC jack. The machine's 10.1 in screen takes 12 V on a barrel
  jack (its adapter is rated 12 V 3 A), from the control box's isolated 12 V DC-DC on fuse F1-3
  (`docs/adr/0020-screen-on-12-v-from-a-dc-dc-on-the-upper-deck.md`).
- Active cooling if it lives in an enclosure.

## One-time setup

### 1. OS and repo
Install Raspberry Pi OS (64-bit, Bookworm). Clone this repo, for example to
`/home/pi/Robot-MakingRobot`.

### 2. Python bridge dependencies (isolated venv)
```bash
cd /home/pi/Robot-MakingRobot/pi-panel
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
`requirements.txt` installs `pyserial` and `websockets`. `gpiozero` (for physical buttons, the
status tower and the E-stop sense) is already present in Raspberry Pi OS; without it the bridge
runs with GPIO disabled.

### 3. Stable serial device names (udev)
So the Mega is always `/dev/rmr-mega`, the ODrive `/dev/rmr-odrive` and the sensor hub
(`docs/sensors/SENSOR_HUB.md`) `/dev/rmr-sens`, regardless of USB enumeration order. Each rule
matches the board's VID:PID **and** its own USB serial number (issue #65), so no other board with
the same IDs can take the name. The shipped serials are placeholders, and a rule with a
placeholder never matches: until you fill in each board's serial, its link does not appear, and
`rmr-bridge.service` (default `--port /dev/rmr-mega`) cannot open the Mega. That also holds on a
Pi that had working VID:PID-only rules: reinstalling this file removes `/dev/rmr-mega` until the
serial is in.
```bash
# install first, then edit ONLY the installed copy (never the copy in the clone):
sudo cp 99-rmr-serial.rules /etc/udev/rules.d/
# plug in ONE board at a time and read its IDs and serial
# (/dev/ttyUSB0 instead for a CH340 or FTDI clone of the Mega):
lsusb
udevadm info -a -n /dev/ttyACM0 | grep -E 'looking at|KERNELS==|idVendor|idProduct|serial'
# use the ATTRS{serial} from the same "looking at parent device" block as the board's
# idVendor/idProduct (later serial lines are USB hubs and the host controller), then
# replace REPLACE_WITH_MEGA_SERIAL, REPLACE_WITH_ODRIVE_SERIAL, and for the hub
# REPLACE_WITH_HUB_PID and REPLACE_WITH_HUB_SERIAL:
sudo nano /etc/udev/rules.d/99-rmr-serial.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
ls -l /dev/rmr-*
```
The real serials stay in `/etc/udev/rules.d/` on the Pi. The clone is of a public repo, so do not
edit or commit them there; a locally edited tracked file can also make a later `git pull` refuse.
The shipped rules cover a genuine Mega (2341:0042), the ODrive S1 (1209:0d31 and 0d32) and the hub
(vendor 2e8a); other Mega IDs are listed as comments. A CH340 clone reports no serial, so its
commented rule pins it to a physical USB port instead. Check each link: `ls -l /dev/rmr-*` must
show every link pointing at its own board, and again after you move each board to a different
USB port (except a port-pinned CH340, whose link by design follows only its port).

The serial match keeps a different board off the name. It may not help when one board leaves a
stale node behind, as after a firmware flash with the port still open in a browser (#65, #64). If
the stale node is still registered, it carries the same serial as the new one, so no udev key can
tell the two apart; whether it is still registered is not known yet (check with
`udevadm info -q path -n /dev/ttyACM0` the next time it happens). Close every program holding the
port before a flash; if the link is gone after one, `docs/bench/RUN_SHEET.md`'s note "the serial port stops
after you install firmware" unbinds and rebinds the Mega without unplugging it.

### 4. Test the bridge manually
```bash
cd /home/pi/Robot-MakingRobot
pi-panel/.venv/bin/python pi-panel/rmr_bridge.py \
    --port /dev/rmr-mega --baud 250000 \
    --serve-dir "$PWD/ui" --http-port 8000 --ws-port 8765
```
You should see `[serial] opened /dev/rmr-mega @ 250000` and `[ws] listening on ws://0.0.0.0:8765`.
Open a browser on the Pi at **`http://localhost:8000/RMR_Touch.html`**. The page detects HTTP and
connects to the bridge, and its console shows `Bridge connected`.

Flags: `--port` (default `/dev/rmr-mega`), `--baud` (250000), `--ws-host` (`0.0.0.0`),
`--ws-port` (8765), `--serve-dir` (off unless given), `--http-port` (8000), `--io` (path to
the GPIO config, off unless given), and `--library-dir` (the folder of the mask library and the device
presets, off unless given; see [The mask library](#the-mask-library)).

### 5. Run on boot (systemd)
```bash
# edit paths/User in rmr-bridge.service if needed, then:
sudo cp pi-panel/rmr-bridge.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now rmr-bridge.service
journalctl -u rmr-bridge -f      # watch it
```
The unit passes `--io pi-panel/rmr_io.json`. If that file does not exist, the bridge says so and
runs without GPIO. It also passes `--library-dir /home/pi/RMR-mask-library`. Without that folder the bridge
says so and runs without the mask library and the device presets. After an update of the clone, copy the unit file again if it changed.

### 6. Kiosk browser autostart (no Chromium needed)
Point a full-screen browser at the UI. Two options:

- **Firefox kiosk:** `firefox --kiosk "http://localhost:8000/RMR_Touch.html"`
- **cog** (lean WPE WebKit): `sudo apt install cog && cog "http://localhost:8000/RMR_Touch.html"`

Autostart on Bookworm (labwc/wayfire desktop): add to `~/.config/wayfire.ini`:
```ini
[autostart]
panel = firefox --kiosk http://localhost:8000/RMR_Touch.html
blank = swayidle timeout 0 'true'    # or disable screen blanking via raspi-config
```
On the older X11 desktop, put a `.desktop` launcher in `~/.config/autostart/`. Disable screen
blanking with `raspi-config` → Display, or `xset s off -dpms` (X11).

### 7. On-screen keyboard (touch input for text fields)
The panel has text and number fields (raw G-code, preset names, tunables), so add a virtual
keyboard:
- Wayland (Bookworm): `sudo apt install wvkbd` (or `squeekboard`)
- X11: `sudo apt install onboard` (or `matchbox-keyboard`)

## Using it

- **On the Pi:** `http://localhost:8000/RMR_Touch.html` (bridge mode is selected automatically).
  The Process Sequencer is its **Recipe** tab and the Run Log its **Log** tab.
- **Debugging and tuning:** swap the URL to `RMR_Controller.html` (same bridge).
- **From a phone or laptop on the LAN:** `http://<pi-hostname>.local:8000/RMR_Touch.html`.
  Several clients can be connected at once; every serial line and every command (including
  physical-button presses) is mirrored to all of them.

### Transport selection (URL)
The page picks its transport automatically; query parameters override it:

| Situation | Transport | How |
|---|---|---|
| Served over `http(s)://` (the Pi) | WebSocket bridge | automatic |
| Opened as a local `file://` (dev laptop) | Web Serial | automatic |
| Force bridge | WebSocket | `?transport=ws` |
| Force Web Serial | Web Serial | `?transport=serial` |
| Bridge on another host/port | WebSocket | `?ws=ws://host:8765` |

`RMR_Controller.html` also has a **Web Serial / Pi Bridge** selector in its header that overrides
the automatic choice without a URL change. The choice is remembered (`localStorage`), so a dev
laptop served over `http://localhost` can switch to Web Serial once and stay there. The selector
is disabled while connected, and "Web Serial" shows as `(n/a)` in insecure contexts (plain
`http://` to a LAN IP), where the browser does not expose the API; use `localhost`, `https://` or
a local `file://` instead. `RMR_Touch.html` has no selector; use the URL parameters.

## GPIO I/O: buttons, status tower, E-stop sense

All of it is optional and off unless configured. Copy `rmr_io.example.json` to `rmr_io.json`,
edit it, and pass it with `--io …/rmr_io.json` (the systemd unit already does). Pins are BCM GPIO
numbers.

**Physical buttons (gloves or dirty hands):** momentary buttons mapped to G-code. The default
wiring is button between the GPIO pin and GND (internal pull-up, active-low); `bounce` sets the
debounce time in seconds. Each press goes through the same write path as the UI and is echoed to
every connected screen. A `cmd` may hold several lines (`\n` inside the JSON string). The example
`home_all` button sends `G28` and then `M118 RMR:HOMED_ALL`. Marlin prints that marker back only
after the homing has finished, and every browser UI uses it to unlock the Process Sequencer's
homing gate (Syringe, UV and Stamp stay locked until a full home).

**Operator panel Start and Stop (issue #218):** a button may carry an `"action"` instead of, or as
well as, a `"cmd"`, and the bridge then asks the browser pages to act on it:

- `"action": "stop"` (S7, red, GPIO 25, with `"cmd": "M410"`): the bridge writes `M410` itself, so
  moves stop even when no page answers, then tells **every** page to stop: each ends its Process
  Sequencer run (the UV block still turns the lamp off) and its Program Runner. It is a soft
  (category 2) stop; the hardware E-stop stays the only safety function.
- `"action": "start"` (S6, green, GPIO 16, no `cmd`): resumes an open Run Log hold or break; with
  none, starts Run All when nothing is running; otherwise it does nothing and says so. Run All's
  own checks still apply (connection, enabled blocks, homing gate). Only the page the Pi's own
  browser opened over `localhost` acts on it, so a phone or laptop on the LAN never starts a run.
  The bridge refuses the press, with an error on every screen, when no such page is open, when
  more than one is (two tabs would start two runs), and while another screen has a run, a program
  or a Run Log hold open (each page reports that to the bridge): resume or stop it on that screen.
  One press does one thing: during a break, Start ends the break, and a second press 1.5 s or more
  later starts Run All. An SSH tunnel to the Pi also reaches the bridge over loopback, so close
  such a page before using the button.

**Status tower and buzzer:** a red/amber/green tower light and buzzer, driven from machine state
the bridge infers from the serial stream and the connection:

| State | Tower | Meaning |
|---|---|---|
| `green` | steady | connected and idle |
| `amber` | steady | active: a command was sent in the last 1.5 s |
| `red` + buzzer | red steady, buzzer beeping | E-stop sense asserted; a Marlin error (an `Error:` or `!!` line, `kill()`, "emergency"), held 5 s after the last one; or `MOTOR POWER LOST` or `Motor power not seen` (a build with `RMR_MOTOR_POWER_REQUIRED`), latched until `Motor power restored` or a firmware restart |
| `red` | steady | serial link down (Mega unplugged or not responding) |

Omit any channel you don't have, and use `"active_high": false` for active-LOW relay or driver
boards. Tower lights are usually 12 or 24 V: switch them from the Pi's 3.3 V GPIO through a
transistor, MOSFET or relay, and do not drive them directly.

**E-stop sense:** wire the auxiliary contact of the hardware E-stop to a GPIO input so the
software knows it was hit. The tower goes red with the buzzer, the UI is told
(`{"_rmr":"estop"}`), it re-locks the homing gate and fails any running sequence, and if `"cmd"`
is set the bridge also sends it (for example `M112`). Match `"pull"` to the contact wiring. Set
`"nc": true` for a normally-closed contact, which is the safer choice: an open contact reads as
pressed, so a cut wire also raises the alarm. The Mega also prints `MOTOR POWER LOST` when the
motor bus goes dead (pin 43, once it is wired), which latches the tower red even without this input
wired. That comes later than this input, because the bus has to discharge first: keep `"cmd": "M112"`
on the control box of `docs/adr/0045`. After an `M112` the firmware stays dead until the board is
reset: restart the bridge (`sudo systemctl restart rmr-bridge`), which reopens the port and so resets
the Mega. The spin coater's zero is lost with it.

A trimmed `rmr_io.json` (see `rmr_io.example.json` for every example button):

```json
{
  "buttons": [
    { "pin": 22, "name": "home_all", "cmd": "G28\nM118 RMR:HOMED_ALL", "pull": "up", "bounce": 0.05 },
    { "pin": 16, "name": "start",    "action": "start", "pull": "up", "bounce": 0.05 },
    { "pin": 25, "name": "stop",     "cmd": "M410", "action": "stop", "pull": "up", "bounce": 0.05 }
  ],
  "tower":   { "red": 5, "amber": 6, "green": 13, "buzzer": 26, "active_high": true },
  "estop":   { "pin": 20, "pull": "up", "nc": true, "cmd": "M112" }
}
```

> **SAFETY: the GPIO E-stop (button or sense) is a software convenience, not a safety
> interlock.** It sends or echoes `M112`, and it only works if the Pi, the USB link and the
> firmware are all alive. Also fit a hardware E-stop that physically cuts stepper-driver and
> ODrive motor power, independent of the Pi, and wire its aux contact to the `estop` sense input
> so the panel reports it.

## The mask library

With `--library-dir <folder>` the bridge also keeps the mask library (issue #564): which masks exist, which slot each one lies
in, and what may be done with it. The rules are in `mask_service.py`. The records are those of the mask generator, and
`tools/mask_generator/README.md`, "The library folder", describes them. **No page shows the library yet, and neither the
camera nor the storage tower is connected to it.**

### Setting it up
Tried on Debian 13 on a PC, not on a Pi yet. The user is `pi` and the clone is `/home/pi/Robot-MakingRobot`, as in the unit files. With
other names, change them here and in the unit files.

1. **The clock.** The library writes the time of every change. `timedatectl` must show the right time and time zone. A Pi without a
   battery for its clock has a wrong time after a power cut until it reaches the network. The order of the changes stays right, because
   every change has a number.
2. **The folder**, outside the clone and outside the folder that `--serve-dir` serves. The service refuses any other place, because real
   designs must not get into the public repo or out over HTTP. The device presets lie in it too.
   ```bash
   install -d -m 700 /home/pi/RMR-mask-library
   install -m 600 pi-panel/mask_library_settings.example.json /home/pi/RMR-mask-library/settings.json
   ```
3. **The machine's own data**, in that `settings.json`. The values in the example are invented.

   | Field | What to enter |
   |---|---|
   | `Slots` | Every slot, in the order in which the pages show them. `Name`: up to 16 characters. `Rack`: free text for the operator, up to 40 characters, such as `Cassette B (front, lifts out)` |
   | `Frames` | Name and version of the mask frames that fit the head, both as text |
   | `TagAngle`, `TagAngleTolerance` | The angle at which the head camera sees a tag, in degrees |
   | `Machine` | Optional, for the run plan: `StackSize`, the cartridges in a full stack, and `StrokeMm`, the stroke of the syringe's plunger. Without a number, or with `null`, the plan says that it is not known |

   The slots are listed here and nowhere else. **Restart the bridge after every change of this file**; it reads it only at its start.
   Before a slot gets another name, take its mask out on the page: a mask in a slot that no longer exists cannot be used.
4. **Start the bridge** with `--library-dir`, as the unit file does. A restart resets the Mega, so the axes must be homed again, and the
   spin coater's zero is lost. The log (`journalctl -u rmr-bridge -n 20`) then says `[library] ...` and `[presets] ...`.

If something is wrong with the folder, the settings or a file, the bridge runs on, says why in its log and in its greeting
(`library_error`, `presets_error`), and leaves the file as it is. The masks and the presets do not need each other: when one file is
damaged, the other one still works.

| Sign | Cause |
|---|---|
| no settings file, or it is wrong | steps 2 and 3. The presets work without it |
| `Permission denied` | the folder belongs to another user: `sudo chown -R pi:pi /home/pi/RMR-mask-library` |
| a file is damaged or missing | restore it from the backup |
| neither `library` nor `library_error` in the greeting | the bridge was started without `--library-dir`: the installed unit file is an old one |
| the log is empty until the bridge stops | the same: `PYTHONUNBUFFERED=1` is missing |

**Who can read the designs and the presets:** anyone who can reach the bridge's WebSocket can read them all, just as they can
already send G-code. There is no password. So keep the bridge on a network that you trust. Other users of the Pi can read nothing: the
folder is 700, and `UMask=0077` in the unit file makes new files 600. If the folder has files from before that, run
`chmod -R go= /home/pi/RMR-mask-library` once.

### The backup
By hand, also while the bridge runs. It writes a dated folder with the records, the presets, both histories, the drawings and the settings:
```bash
python3 pi-panel/mask_service.py --library-dir /home/pi/RMR-mask-library --backup <folder>
```
It says what the backup holds: `with masks (change 12) and presets (change 4)`. A folder that ends in `.part` is not a complete backup: it
did not finish, or the masks or the presets are damaged, lost or cannot be read. The command then copies what is good, says what is
missing and ends with an error.

**Every night**, onto a drive that stays in the Pi. Making the drive ready erases it: find it with `lsblk -o NAME,SIZE,MODEL,LABEL` and format
it as ext4 with the label `RMRBACKUP`. Then:
```bash
sudo mkdir -p /mnt/rmr-backup
echo 'LABEL=RMRBACKUP /mnt/rmr-backup ext4 defaults,noatime,nofail 0 2' | sudo tee -a /etc/fstab
sudo systemctl daemon-reload && sudo mount /mnt/rmr-backup
sudo chown pi:pi /mnt/rmr-backup && sudo chmod 700 /mnt/rmr-backup
sudo cp pi-panel/rmr-library-backup.service pi-panel/rmr-library-backup.timer /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now rmr-library-backup.timer
sudo systemctl start rmr-library-backup && ls /mnt/rmr-backup      # try it at once
```
- While there is no mask and no preset yet, it stops with "There is no library in ...". That is right: a file appears with the first change.
- Without the drive it fails on purpose. The backup command alone would make the missing folder and fill the Pi's own card.
- **Nobody is told when it fails**, and `systemctl --failed` does not show a missing drive. So look at the date of the newest folder once a
  month, and copy that folder to a second place, away from the machine. `systemctl status rmr-library-backup` says why a night is missing.
- The drive is not encrypted, so whoever takes it has the designs. Old backups are never deleted by themselves.

**Restore**, with the name of a complete backup:
```bash
sudo systemctl stop rmr-bridge && mv /home/pi/RMR-mask-library /home/pi/RMR-mask-library.old
cp -a /mnt/rmr-backup/rmr-mask-library-<date>-<time> /home/pi/RMR-mask-library && sudo systemctl start rmr-bridge
```
Then compare the list with the masks in the machine: whatever changed after the backup is missing. Keep the `.old` folder until that is done.

### What it adds to the records

| Field of a mask | Meaning |
|---|---|
| `Place` | `library`, `fork`, `head`, `out` (a person took it out), or null: nobody knows |
| `Slot` | The slot it lies in. On the fork or the head: the slot it came from |
| `SeenBy`, `SeenAt` | `camera` or `hand`, and when |
| `Turned` | It lies turned in its slot, so the machine does not use it |
| `Stamps`, `LastCleaned`, `ReferencePicture` | Stamps made, the last cleaning, and the picture of the clean stencil (not used yet) |

At the top level of `library.json`, `Slots` holds only what no mask record can: a slot that was seen `empty`, or that holds an
`unknown` mask, with the reason. A slot in neither place was never looked at, which is not the same as empty. `Relearn` is the last
scan, and `Received` lists the changes that a PC sent.

### Messages
A page sends `{"_rmr":"library","op":...,"req":...,"change":...,"confirm":false, ...}`. `req` is any short text and comes back in the
answer. `change` is the library's change number that the page last saw. Only the sender gets the answer. After every change, every
page gets `{"_rmr":"library","op":"state","change":...,"state":{...}}` once.

| `op` | Fields | Does |
|---|---|---|
| `get` | `full` | Returns the state. With `full: true` also the drawings |
| `add` | `id` or `design` (and `revision`), `slot` | The mask was put into the slot |
| `remove` | `id`, `slot` or `design` | It was taken out. With a slot that has no known mask: the slot is empty |
| `put_back` | `id` or `slot`, or nothing if there is only one | The mask from the fork or the head is back in its slot |
| `printed`, `void`, `retired` | `id`, `slot` or `design`; `note` | `void` and `retired` are final |
| `cleaned` | `id`, `slot` or `design` | |
| `new_mask` | `id`, `design`, `revision`, `polarity`, `frame_name`, `frame_version`; `slot`, `note` | A record for a printed mask that the generator did not make |
| `add_design` | `record`, `files` (`Dxf`, `Preview`) | A design from the generator. Files are base64 |
| `add_mask` | `record`, `design_entry`, `files` (`FrameFile`) | A mask from the generator. `design_entry` is its design's `EntryId` |

| Answer | Meaning |
|---|---|
| `ok`, `change` | Done. `already`: it was done before, and nothing changed. `not_usable`: why the machine will not use this mask |
| `confirm` | A question, for example because the slot is occupied. Nothing changed. Send the same request with `confirm: true` |
| `choose` | The name fits several masks: the list. Send the request again with an `id` |
| `error` | A sentence for the operator. Nothing changed. `stale` with `state`: the page had an old `change`. `conflict`: both records |

- When a request names a mask in more than one way, all names must fit the same mask. Otherwise it is refused.
- `change_id` may come with every edit, 8 to 64 letters, digits or hyphens. The library applies each one once, so a PC can send a
  change again when the answer got lost. A design or a mask with an `EntryId` that is already there is also left alone. If that `EntryId` belongs to another
  record, the request is refused.
- The same design and revision, the same mask ID or the same design number with another `EntryId` is refused.
- The Pi finds only exact copies of a drawing. The generator compares with a tolerance, so it gets the state with `full` first. The
  `change` number then makes sure that it compared with the newest library.
- A message above 4 MB gets an error, with `op` and `req` null, because the bridge does not read it. Above 6 MB the connection is
  closed. The bridge does nothing else while it reads a message, so send large drawings when no run is under way.
- A record that is sent may hold at most 20,000 characters without the drawing, because every page gets it after every change.

**What the machine lacks.** The state's `Lacks` has two lists of sentences for the operator: `Read` for reading the slots and `Run` for a run
with the plan. An empty list means that the job can be started. The bridge says this, never the page. Today both lists name the
storage tower and the head camera, and `Run` also the program that takes masks to the head. No message starts a motion.
`Machine` holds the two numbers from the settings, or null. When a part gets ready or is gone, every page gets a new state with the same
`change` as before, so draw every state that arrives.

### For the code that will move the masks
`MaskService` and `Relearn` in `mask_service.py` are told what happens and keep the records right. They send no G-code. Call them in the
bridge's library thread.
- **`SetReady`** with `tower`, `camera` or `program` is the only way to clear `Lacks`. Call it after every start, once the part really
  works, and with `False` when it is gone.
- **In a run:** `Pick` before the fork goes, `TagRead`, `AcceptOther` if the operator confirms another mask of the same design, `ToHead`,
  `Stamped`, `ToFork`, and `Returned` once the mask lies in its slot. `ToHead` refuses a mask whose tag was not read, or that a
  person has marked as retired or void since. Call `MayStamp` before each press, because that can also happen on the head.
- **A typed ID** (`Typed` in the read) is taken only after a good picture without a tag, or to correct a typed one. So typing cannot
  overrule a tag that the camera did read.
- **Relearn:** `Start` or `Continue`, then `SlotStarted`, `Empty` or `Tag`, and `Back` for each slot. `Stop` finishes the mask on the
  fork. A camera fault stops the scan and changes no mask's record. A slot without a recorded mask is then marked as `unknown`,
  because the fork did take a mask from it. The list of what was found is in the state, `Relearn.Report`. After a complete scan its
  `NotFound` names every mask that was in the machine once and is in no slot now, except those that a person took out, or marked as
  void or retired before.
- After `MotionFault`, or a restart with a mask on the fork or the head, nothing more is recorded until a person says where that mask
  is: `put_back`, `remove` or `add`. If nobody had identified that mask, `remove` and `add` first ask whether the fork is empty.

## The device presets

They are in the same folder, in `presets.json` and `presets-history.jsonl` (issue #566), so that every screen has the same presets.
The rules are in `preset_service.py`. **No page uses them yet.** Today's pages keep their own presets in the browser.

- **A saved revision never changes, and nothing is deleted.** A changed preset is a new revision: the newest one plus 1. A new name
  starts at 1. `hide` takes a preset off the list, and `show` brings it back.
- Names that differ only in case are the same. A name has 1 to 80 characters in one line, without a space at either end.
- The Pi checks the format (`rmr-device-preset`, version 1), the name, the revision, plain JSON and the size: 200 kB for one preset, 10 MB for the whole file, because it is read and written in one piece. **What a preset may
  say is checked by the page**, with `check` in `ui/src/run_plan.js` (PR #602).
- Real recipes stay in this folder and never get into the repo.

A page sends `{"_rmr":"presets","op":...,"req":...,"change":...}`. `req`, `change`, `change_id`, `ok`, `already`, `error` and `stale` work as in the
library's [messages](#messages), with a change number of their own. After every change, every page gets `{"_rmr":"presets","op":"state","change":...,"state":{...}}` once.

| `op` | Fields | Does |
|---|---|---|
| `get` | | Returns the state: `Change` and `Presets`, each with `Name`, `Hidden`, the newest `Revision`, when it was `Saved`, and the `Preset` itself |
| `revision` | `name`, `revision` | Returns one revision, also an old one, in `revision`, with the same fields |
| `save` | `preset` | Saves a new revision. `hidden` in the answer: this preset is off the list and stays so |
| `hide`, `show` | `name` | |

`get` and `revision` need no `change`. The same revision with the same content, sent again, answers `already`.
A field with `null` counts as content, so a page always sends a preset as `load` in `run_plan.js` returns it.

## How it works (protocol)

- **Data plane** (line-oriented, 1:1 with serial): the browser sends the bridge a raw command
  string (the bridge appends `\n`); the bridge sends the browser one raw serial line per message,
  which the UI feeds to its `processLine()`.
- **Meta plane** (JSON, starts with `{` and carries `_rmr`):
  - `status`: serial port open or closed
  - `tx`: every write, echoed to all clients with its source (`ws`, `button:NAME` or `estop`)
  - `button`: a physical button fired; with `action` (`start` or `stop`) the page is asked to act on it
  - `estop`: the sense input changed
  - `motorpower`: `MOTOR POWER LOST`, `Motor power not seen` or `Motor power restored` was seen (the UIs act on the serial line itself)
  - `error`: a bridge error
  - `library`: the mask library, both ways, only when the greeting's `caps` lists `library`
    ([messages](#messages))
  - `presets`: the device presets, the same way ([The device presets](#the-device-presets))
  - from a page to the bridge, `{"_rmr":"state","busy":true|false}`: whether that page has a run, a
    program or a Run Log hold open. Pages send it only when the bridge's greeting lists
    `"caps": ["state"]`; the bridge never writes a line that starts with `{` to the serial port.
- The bridge holds the port open, so the Mega resets (DTR) **once** at bridge start rather than
  on every UI connect. It reopens the serial port with backoff (1 s, growing to at most 5 s
  between tries) if the USB drops, and the UI retries the WebSocket every 2 s.

## Troubleshooting

- **UI says "serial closed":** check that `/dev/rmr-mega` exists (udev), that the Mega is
  powered, and that no other program holds the port. Watch `journalctl -u rmr-bridge -f`.
- **Can't reach the panel from another device:** the bridge binds `0.0.0.0`. Check the Pi's
  firewall and that you used the Pi's hostname or IP and ports 8000 and 8765.
- **Buttons, tower or E-stop do nothing:** is `gpiozero` present, and does `--io` point at your
  `rmr_io.json`? Are the BCM pin numbers and `active_high` polarity right? At startup the bridge
  log shows `[gpio] status tower …`, `[gpio] E-stop sense …` and a `[gpio] … -> …` line per button.
- **Spincoater tuning:** connect `odrivetool` to `/dev/rmr-odrive` (USB). The Mega's Serial2 link
  is separate and can stay connected.

## Files in this folder

| File | What it is |
|---|---|
| `rmr_bridge.py` | the bridge between the serial port and the pages, with the buttons, the status tower and the E-stop sense |
| `mask_service.py`, `preset_service.py` | the [mask library](#the-mask-library) and the [device presets](#the-device-presets) behind the bridge |
| `head_camera.py` | reads a mask's tag and checks its stencil in pictures from the head camera. It was never tried with a real camera. Guide: [`docs/sensors/HEAD_CAMERA.md`](../docs/sensors/HEAD_CAMERA.md) |
| `rmr_io.example.json` | example of the buttons, the tower and the E-stop sense. Copy it to `rmr_io.json` |
| `mask_library_settings.example.json` | invented example of the mask library's `settings.json` |
| `head_camera_settings.example.json` | example of the camera reader's settings. Every value is assumed |
| `requirements.txt`, `requirements-camera.txt` | Python packages of the bridge, and of the camera reader, which the bridge does not need |
| `99-rmr-serial.rules` | stable device names for the Mega, the ODrive and the sensor hub |
| `rmr-bridge.service` | starts the bridge at boot |
| `rmr-library-backup.service`, `rmr-library-backup.timer` | nightly backup of the mask library and the presets |
| `test_rmr_bridge.py`, `test_mask_service.py`, `test_preset_service.py`, `test_head_camera.py` | tests: `python -m unittest pi-panel/test_rmr_bridge.py`, and the same for the others. The camera's tests are skipped without `requirements-camera.txt` |
