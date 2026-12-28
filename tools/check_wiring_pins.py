"""Check the Mega pins drawn in docs/wiring against the firmware headers.

Compares tools/draw_wiring.py's DriverPins, EndstopPins and OtherPins with
pins_RAMPS_14_RMR.h (which includes pins_RAMPS.h) and Configuration_adv.h, then
confirms each pin label appears on sheet 1 and each pin is a wired terminal of the
Mega on sheet 2B. Then checks the interface table (issue #276): no pin in
ReservedPins collides with a firmware pin, a drawn pin or another reservation, and
each reservation's state matches the headers; PiGpio matches
pi-panel/rmr_io.example.json; docs/wiring/interface.md is what the generator writes
now. Exits non-zero on any mismatch.

Usage: python tools/check_wiring_pins.py
"""

import json
import os
import re
import sys

Here = os.path.dirname(os.path.abspath(__file__))
Root = os.path.dirname(Here)
sys.path.insert(0, Here)
import draw_wiring  # noqa: E402

MarlinDir = os.path.join(Root, "firmware", "Marlin-2.1.2.7", "Marlin")
RmrPins = os.path.join(MarlinDir, "src", "pins", "ramps", "pins_RAMPS_14_RMR.h")
RampsPins = os.path.join(MarlinDir, "src", "pins", "ramps", "pins_RAMPS.h")
ConfigAdv = os.path.join(MarlinDir, "Configuration_adv.h")
PiIo = os.path.join(Root, "pi-panel", "rmr_io.example.json")
InterfaceMd = os.path.join(Root, "docs", "wiring", draw_wiring.InterfaceFile)
# The RMR pins that Configuration_adv.h defines (the relay block, the lid switch, the motor-power sense).
# Every other numeric *_PIN there is a stock example inside a feature that is off.
AdvPins = ("UV_LAMP_PIN", "SOLENOID_VALVE_PIN", "LID_SWITCH_PIN", "MOTOR_POWER_SENSE_PIN")
DefineRe = re.compile(r"^\s*#define\s+(\w+)\s+(-?\d+)\b")


def Defines(path, firstWins, skipBlock=None):
    """Numeric #defines of a header; skipBlock names an #if ENABLED(...) block to ignore, up to its #else if it has one."""
    out = {}
    depth = 0
    skipping = 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if s.startswith("#if"):
                depth += 1
                if skipBlock and skipBlock in s and not skipping:
                    skipping = depth
            elif s.startswith("#else") and skipping == depth:
                skipping = 0
            elif s.startswith("#endif"):
                if skipping == depth:
                    skipping = 0
                depth -= 1
            if skipping:
                continue
            m = DefineRe.match(line)
            if m:
                if firstWins and m.group(1) in out:
                    continue
                out[m.group(1)] = int(m.group(2))
    return out


def BoardToDigital(label):
    return 54 + int(label[1:]) if label.startswith("A") else int(label)


def Main():
    ramps = Defines(RampsPins, firstWins=True, skipBlock="FOAMCUTTER_XYUV")
    rmr = Defines(RmrPins, firstWins=False, skipBlock="ENABLED(RMR_X1P_TOWER)")   # off in the repo (#638)
    adv = Defines(ConfigAdv, firstWins=False)

    def Pin(name):
        return rmr[name] if name in rmr else ramps.get(name)

    marlinAxis = {"X": "X", "Y1": "Y", "Y2": "Y2", "Z": "Z", "A": "I", "B": "J", "C": "K"}
    endstopName = {"X": "X_MIN_PIN", "Y": "Y_MIN_PIN", "Z": "Z_STOP_PIN", "A": "I_MAX_PIN",
                   "B": "J_MIN_PIN", "C": "K_MIN_PIN"}
    otherName = {"servo gripper": ("SERVO0_PIN", rmr), "servo lid": ("SERVO1_PIN", rmr),
                 "UV SSR": ("UV_LAMP_PIN", adv), "lid switch S5": ("LID_SWITCH_PIN", adv),
                 "motor power sense": ("MOTOR_POWER_SENSE_PIN", adv)}
    fixed = {"valve SSR": 42, "ODrive TX2": 16, "ODrive RX2": 17}  # M42 P42; Serial2 on the Mega

    bad = 0
    rows = []
    for ax, labels in draw_wiring.DriverPins.items():
        if ax in draw_wiring.PendingAxes:
            continue
        for kind, label in zip(("STEP", "DIR", "ENABLE"), labels):
            name = "%s_%s_PIN" % (marlinAxis[ax], kind)
            rows.append((ax + " " + kind, label, name, Pin(name)))
    for ax, label in draw_wiring.EndstopPins:
        rows.append((ax + " endstop", label, endstopName[ax], Pin(endstopName[ax])))
    for what, label in draw_wiring.OtherPins.items():
        if what in otherName:
            name, table = otherName[what]
            rows.append((what, label, name, table.get(name)))
        else:
            rows.append((what, label, "(fixed)", fixed[what]))
    for what, label, name, fw in rows:
        ok = fw is not None and BoardToDigital(label) == fw
        bad += not ok
        print("%-4s %-22s drawn %-4s = D%-3d firmware %-22s %s"
              % ("ok" if ok else "FAIL", what, label, BoardToDigital(label), name, fw))

    # Axes drawn but not in the firmware yet (issue #264: U, the mask library elevator): each pin must be
    # free of every other drawn pin, and the firmware must either leave the axis's pins undefined or
    # define them as drawn. A pin the stock RAMPS file gives only to an LCD or SD card (none fitted) is
    # not caught here; docs/wiring/PIN_MAP.md's known-free list is the source for those.
    # A define may name another macro (#define U_STEP_PIN AUX4_07): resolve it through the numeric
    # defines of both pin files; one that does not resolve is a FAIL, never a silent PEND.
    rawRe = re.compile(r"^\s*#define\s+(\w+)\s+(\w+)\b")
    undefRe = re.compile(r"^\s*#undef\s+(\w+)\b")
    raw = {}
    for path in (RampsPins, RmrPins):            # the RMR file wins, as it includes the RAMPS one first
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = rawRe.match(line)
                if m:
                    raw[m.group(1)] = m.group(2)
                m = undefRe.match(line)
                if m and path == RmrPins:        # an #undef the RMR file does not follow with a #define
                    raw.pop(m.group(1), None)
    taken = {BoardToDigital(label): what for what, label, _, _ in rows}
    for ax in draw_wiring.PendingAxes:
        for kind, label in zip(("STEP", "DIR", "ENABLE"), draw_wiring.DriverPins[ax]):
            name, want = "%s_%s_PIN" % (ax, kind), BoardToDigital(label)
            val = raw.get(name)
            fw = None if val is None else (int(val) if val.lstrip("-").isdigit() else
                                           rmr.get(val, ramps.get(val)))
            clash = taken.get(want)
            if clash is not None:
                ok, why = False, "clashes with " + clash
            elif val is None:
                ok, why = True, "not defined yet"
            elif fw is None:
                ok, why = False, "defined as %s, which does not resolve to a pin number" % val
            else:
                ok, why = fw == want, "%s (D%d)" % (val, fw)
            bad += not ok
            print("%-4s %-22s drawn %-4s = D%-3d firmware %-22s %s"
                  % (("PEND" if val is None else "ok") if ok else "FAIL", ax + " " + kind, label, want, name, why))
            taken[want] = ax + " " + kind
            rows.append((ax + " " + kind, label, name, fw))

    svgDir = os.path.join(Root, "docs", "wiring")
    with open(os.path.join(svgDir, "wiring_schematic_legal.svg"), encoding="utf-8") as f:
        svg = f.read()
    labels = set(re.findall(r">([^<>]+)</text>", svg))
    words = set(w for s in labels for w in s.split())
    missing = [label for _, label, _, _ in rows if label not in words]
    bad += len(missing)
    print("wiring_schematic_legal.svg: %s" % ("every pin label present" if not missing
                                              else "MISSING " + ", ".join(missing)))
    # Sheet 2B: a word search would pass on terminal numbers and X4's labels, so ask the generator
    # for the Mega's own terminals instead: each pin must be one (a driver's three pins share the
    # terminal of its signal cable), and each terminal must carry a wire.
    d = draw_wiring.DeckSheet("upper")[1]
    wired = set(w[k] for w in d.Wires for k in ("a", "b"))
    have = {}
    for key in d.Ends:
        if key.startswith("MEGA.g"):
            for pin in draw_wiring.DriverPins[key[len("MEGA.g"):]]:
                have[pin] = key
        elif key.startswith("MEGA."):
            have[key[len("MEGA."):]] = key
    missing = [label for _, label, _, _ in rows if label not in have]
    unwired = sorted(set(k for k in have.values() if k not in wired))
    bad += len(missing) + len(unwired)
    print("sheet 2B, the Mega's terminals: %s" % ("every pin present and wired" if not missing and not unwired
                                                 else "MISSING %s, UNWIRED %s" % (missing, unwired)))
    bad += CheckReserved(rows, rmr, adv, raw, ramps)
    bad += CheckPiGpio()
    bad += CheckInterfaceMd()
    print("PASS" if not bad else "FAIL: %d problem(s)" % bad)
    return 1 if bad else 0


def CheckReserved(rows, rmr, adv, raw, ramps):
    """Each ReservedPins row against the firmware, the drawn pins and the other rows. Returns the number of
    problems."""
    def Resolve(name):
        val = raw.get(name)
        if val is None:
            return None
        return int(val) if val.lstrip("-").isdigit() else rmr.get(val, ramps.get(val, "unresolved " + val))

    # Every pin the firmware uses, by define: the drawn rows (checked above against the headers), every
    # numeric *_PIN of the RMR file at 0 or above, the RMR pins of Configuration_adv.h, and the serial ports.
    # The stock pins_RAMPS.h numerics are not all read: many sit in blocks for options that are off (LCD,
    # TMC, cutter), and its TEMP_*_PIN are analog channel numbers, so they would raise false collisions. The
    # stock pins this build uses are the drawn rows, which come from it; MegaAvoid covers the rest.
    fwNames = {0: {"Serial0 RX (USB)"}, 1: {"Serial0 TX (USB)"}, 16: {"Serial2 TX"}, 17: {"Serial2 RX"}}
    for name, val in list(rmr.items()) + [(n, adv[n]) for n in AdvPins if n in adv]:
        if name.endswith("_PIN") and val >= 0:
            fwNames.setdefault(val, set()).add(name)
    for _, label, name, fw in rows:
        if name != "(fixed)" and isinstance(fw, int) and fw >= 0:
            fwNames.setdefault(fw, set()).add(name)
    drawn = {draw_wiring.MegaD(label): what for what, label, _, _ in rows}
    avoid = {draw_wiring.MegaD(p): w for p, w in draw_wiring.MegaAvoid}
    free = {draw_wiring.MegaD(p): w for p, w in draw_wiring.MegaFree}
    bad, seen, defines = 0, {}, {}
    for pin, use, lead, issue, state, define, same in draw_wiring.ReservedPins:
        d = draw_wiring.MegaD(pin)
        why = []
        if d in seen:
            why.append("reserved twice (%s)" % seen[d])
        seen[d] = use
        if define is not None:
            if define in defines:
                why.append("%s is reserved twice (D%d)" % (define, defines[define]))
            defines[define] = d
        if d in avoid:
            why.append("is on the avoid list: %s" % avoid[d])
        if d in free:
            why.append("is still listed as free in MegaFree")
        if same is not None:
            if drawn.get(d) != same:
                why.append("names the drawn %s, but D%d is drawn as %s" % (same, d, drawn.get(d, "nothing")))
            # A drawn pin may be named only by an endstop kept for a new use, or by a pending axis's own pin;
            # naming any other drawn pin would let a reservation take a pin in use.
            elif not (same.endswith(" endstop") or same.split()[0] in draw_wiring.PendingAxes):
                why.append("may not name the drawn %s: only an endstop or a pending axis's pin" % same)
        elif d in drawn:
            why.append("collides with the drawn %s" % drawn[d])
        if state not in ("reserved", "firmware", "drawn"):
            why.append("unknown state %s" % state)
        if state == "drawn" and (same is None or same.split()[0] not in draw_wiring.PendingAxes):
            why.append("state drawn needs a drawn pin of a pending axis")
        fw = Resolve(define) if define else None
        if isinstance(fw, str):
            why.append("%s is %s" % (define, fw))
        elif state == "firmware" and fw != d:
            why.append("state firmware, but %s is %s" % (define, "undefined" if fw is None else "D%d" % fw))
        elif fw is not None and fw >= 0 and fw != d:
            why.append("%s is D%d in the firmware" % (define, fw))
        others = sorted(fwNames.get(d, set()) - {define})
        if others:
            why.append("collides with the firmware's %s" % ", ".join(others))
        note = ""
        if state == "reserved" and fw == d:
            note = " (landed in the firmware: set its state to firmware)"
        if pin in draw_wiring.NoAnalogWrite:
            note += " (no analogWrite: %s, %s)" % draw_wiring.NoAnalogWrite[pin]
        ok = not why
        bad += not ok
        print("%-4s reserved %-4s = D%-3d %-9s %-44s %s%s"
              % ("ok" if ok else "FAIL", pin, d, state, use[:44], "; ".join(why) if why else
                 (define or "no define") + (" = D%d" % fw if isinstance(fw, int) and fw >= 0 else ""), note))
    for (fb, slot), (use, lead, issue) in draw_wiring.ReservedFuses.items():
        ok = draw_wiring.FuseUse[fb][slot - 1] == "spare"
        bad += not ok
        print("%-4s reserved F%s-%d %s (%s, %s)%s" % ("ok" if ok else "FAIL", fb[2], slot, use, lead, issue,
                                                     "" if ok else ": the slot is drawn as " + draw_wiring.FuseUse[fb][slot - 1]))
    return bad


def CheckPiGpio():
    """PiGpio against pi-panel/rmr_io.example.json: every pin there is in the table with its use, and no GPIO
    is listed twice. Returns the number of problems."""
    with open(PiIo, encoding="utf-8") as f:
        io = json.load(f)
    want = {"status tower red": io["tower"]["red"], "status tower amber": io["tower"]["amber"],
            "status tower green": io["tower"]["green"], "buzzer": io["tower"]["buzzer"],
            "E-stop sense": io["estop"]["pin"]}
    useOf = {"home_all": "home button", "start": "S6", "stop": "S7", "estop": "software E-stop",
             "uv_off": "UV off", "valve_shut": "valve shut"}
    for b in io["buttons"]:
        want[useOf.get(b["name"], b["name"])] = b["pin"]
    bad = 0
    gpios = [g for g, _, _, _ in draw_wiring.PiGpio]
    if len(set(gpios)) != len(gpios):
        bad += 1
        print("FAIL Pi GPIO listed twice in PiGpio: %s" % gpios)
    for use, pin in want.items():
        try:
            have = draw_wiring.Gpio(use)
        except KeyError:
            have = None
        ok = have == str(pin)
        bad += not ok
        print("%-4s Pi GPIO %-22s rmr_io.example.json %-3s PiGpio %s" % ("ok" if ok else "FAIL", use, pin, have))
    return bad


def CheckInterfaceMd():
    """docs/wiring/interface.md is what draw_wiring.InterfaceMd() writes now."""
    with open(InterfaceMd, encoding="utf-8") as f:
        on = f.read().replace("\r\n", "\n")
    try:
        ok = on == draw_wiring.InterfaceMd()
    except ValueError as e:
        print("FAIL %s: the generator refuses it: %s" % (draw_wiring.InterfaceFile, e))
        return 1
    print("%s: %s" % (draw_wiring.InterfaceFile, "current" if ok else "STALE: run python tools/draw_wiring.py"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(Main())
