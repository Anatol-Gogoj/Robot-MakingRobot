"""Draw the RMR control panel wiring diagrams as legal-size (14 x 8.5 in) SVG sheets.

Sheet 1: wiring schematic (every circuit on one page).
Sheets 2A and 2B: the same circuits on the lower and upper decks of the box, every part where sheet 3
puts it and every wire routed through the ducts and channels from terminal to terminal. Sheet 2C: what
each name means, and the terminal plan read from the same wire lists. Sheet 2D: the operator panel.
Sheet 2E: the color of every terminal block, from the same wire lists.
Sheet 3: packing study, two decks in a 2020 frame.
Sheet 4: the frame and its two deck plates; the plates, and the side and top panels on their nest
sheets, are also written as DXF for laser cutting.

Every wire is a polyline of horizontal and vertical segments only; Sheet.Wire()
refuses anything else. Colors are Paul Tol's vibrant scheme. Units are mm.

Usage: python tools/draw_wiring.py [out_dir]   (default docs/wiring)
"""

import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import textwrap

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psu_board as Psu            # noqa: E402  (the bare 24 V supply board's sizes and its cover, issue #581)

PageW = 355.6   # 14 in
PageH = 215.9   # 8.5 in

# Paul Tol vibrant
TolBlue = "#0077BB"
TolCyan = "#33BBEE"
TolTeal = "#009988"
TolOrange = "#EE7733"
TolRed = "#CC3311"
TolMagenta = "#EE3377"
TolGrey = "#BBBBBB"

# Text in the family of a vibrant line whose own color is too light to read on white (WCAG 2.1 contrast on
# #fff: TolTeal 3.55, TolMagenta 3.91, TolCyan 2.21). Each is the nearest Tol color from the bright or
# muted scheme that reaches 4.5:1.
TolMutedGreen = "#117733"    # 5.66:1, the label of the PE line (TolTeal)
TolBrightPurple = "#AA3377"  # 6.09:1, the label of the FB2 line (TolMagenta)
TolBrightBlue = "#4477AA"    # 4.70:1, the label of the 0V-S bus (TolCyan)

Css = """
text{font-family:Arial,Helvetica,sans-serif;fill:#000}
path,line{fill:none;stroke-linecap:butt;stroke-linejoin:miter}
.ac{stroke:%(red)s;stroke-width:.6}
.va{stroke:%(blue)s;stroke-width:.5}
.ve{stroke:%(mag)s;stroke-width:.5}
.zp{stroke:#000;stroke-width:.55}
.zs{stroke:%(cyan)s;stroke-width:.5}
.pe{stroke:%(teal)s;stroke-width:.45;stroke-dasharray:2.4 .7 .5 .7}
.lv{stroke:%(orange)s;stroke-width:.42}
.sg{stroke:#000;stroke-width:.22}
.zl{stroke:#000;stroke-width:.3}
.cb{stroke:#000;stroke-width:.85}
.sgc{stroke:#000;stroke-width:.5}
.mo{stroke:#000;stroke-width:.3}
.un{stroke-dasharray:1.1 .8}
.mech{stroke:#000;stroke-width:.2;stroke-dasharray:.8 .6}
.sym{stroke:#000;stroke-width:.32;fill:none}
.symf{stroke:#000;stroke-width:.32;fill:#fff}
.bx{fill:#fff;stroke:#000;stroke-width:.3}
.bxl{fill:#fff;stroke:#000;stroke-width:.22}
.frame{fill:none;stroke:#000;stroke-width:.4}
.zone{fill:none;stroke:#888;stroke-width:.2;stroke-dasharray:1.5 1}
.rail{fill:#d9d9d9;stroke:#666;stroke-width:.2}
.duct{fill:#f3f3f3;stroke:#999;stroke-width:.2}
.dot{stroke:none}
""" % dict(red=TolRed, blue=TolBlue, mag=TolMagenta, cyan=TolCyan, teal=TolTeal, orange=TolOrange)

ClassColor = {"ac": TolRed, "va": TolBlue, "ve": TolMagenta, "zp": "#000", "zs": TolCyan,
              "pe": TolTeal, "lv": TolOrange, "sg": "#000", "mo": "#000",
              "zl": "#000", "cb": "#000", "sgc": "#000"}

# Mega pins as the breakout labels them (A0 = D54 ... A9 = D63). Source of truth is
# Marlin/src/pins/ramps/pins_RAMPS_14_RMR.h on top of pins_RAMPS.h; tools/check_wiring_pins.py
# compares these tables with those headers.
DriverPins = {  # drawn axis: (PUL+ = STEP, DIR+ = DIR, ENA+ = ENABLE)
    "X": ("A0", "A1", "38"), "Y1": ("A6", "A7", "A2"), "Y2": ("36", "34", "30"),
    "Z": ("46", "48", "A8"), "A": ("2", "9", "12"), "B": ("21", "22", "31"),
    "C": ("13", "19", "20"),
    # U, the mask library elevator (issue #264): the storage study's pin plan. docs/wiring/PIN_MAP.md lists 37,
    # 41 and 49 as free in the current build; the firmware has no U axis yet (tools/check_wiring_pins.py: PENDING)
    "U": ("37", "41", "49")}
PendingAxes = ("U",)               # drawn, but not in the firmware yet
SchDrvW, SchDrvPitch = 22.0, 25.0  # sheet 1: driver box width and pitch, eight in a row
EndstopPins = [("X", "3"), ("Y", "14"), ("Z", "40"), ("A", "15"), ("B", "23"), ("C", "A9")]
# The gantry's endstops on X4 (issue #277): A's pin 15 is the cartridge column's top beam B1 of the storage strip
# (#276), so its cable lands on P-UL by UL with the other beam cables, not on X4.
GantryEndstops = [(ax, p) for ax, p in EndstopPins if ax != "A"]
# P-UL (issue #277, ADR-0031): one pluggable block of three poles (24 V from F1-1, 0 V to 0V-S, the beam's output)
# per required beam of the storage strip, as tools/stowage_interface.py BeamPins confirms them: the library beams A
# and B (pins 57, 58) and C's beams B1 and B2 (15, 47). StorageCrossCheck() reads BeamPins and fails if a required
# beam has no block here. D's optional beam (59) has no block yet: a fifth cable needs 3 more poles, which the rail
# no longer holds since PE-UL took a second block (issue #336; the control box lead's open item). (cable, label, Mega pin or None, wire
# class). Only B1, on today's A endstop pin, and its 0 V are wired in; the rest wait on the storage firmware and F1-1.
PulCables = (("library A", "A3"), ("library B", "A4"), ("C's B1", "15"), ("C's B2", "47"))
PulPoles = [p for cable, pin in PulCables
            for p in ((cable, "24", None, "va"), (cable, "0V", "0V" if pin == "15" else None, "zs"),
                      (cable, pin, pin, "sg"))]
# PE-UL: two USLKG 5 by UL, as PE-H (issue #336 review): one clamp takes the field rail's 12 AWG home run
# (BondPoints()), the other three the beam cables' drains, two to a clamp in twin ferrules.
PulPeBlocks = 2
FieldGroups = [("X2", 7), ("P-UL", None), ("X4", 2 * len(GantryEndstops)), ("X5", 6), ("X6", 6), ("X7", 5),
               ("X8", 4)]
OtherPins = {"servo gripper": "5", "servo lid": "6", "UV SSR": "4", "valve SSR": "42",
             "lid switch S5": "39", "motor power sense": "43", "ODrive TX2": "16",
             "ODrive RX2": "17"}
MegaSerial0 = {"0": "USB serial RX0, the host link at 250000 baud", "1": "USB serial TX0, the host link"}
# Pin reservations (issue #276): Mega pins another subsystem's lead asked for and the control box lead
# granted, as board labels. Every new request goes through the control box lead (ADR-0029), which adds
# a row here; docs/wiring/interface.md prints them and tools/check_wiring_pins.py checks each against the
# firmware headers, the drawn pins and the other rows. (pin, use, lead, issue, state, firmware define or
# None, the drawn pin it is or None), where state is
#   "reserved": nothing uses the pin yet; the firmware must leave the define undefined or set it to the pin;
#   "firmware": the define is already the pin in the headers, but the sheets do not draw it (or it is the
#               drawn pin named in the last field, kept for a new use);
#   "drawn":    a drawn pin of an axis in PendingAxes, with the firmware still to come.
ReservedPins = [
    ("44", "servo P2, the tip cap; needs NUM_SERVOS 3 and a third SERVO_DELAY entry, about 1000 ms provisional "
           "(head lead, docs/head/INTERFACE.md)", "head and dispense", "#243", "reserved",
     "SERVO2_PIN", None),
    ("A10", "C_MAX (K max) endstop, the syringe swap", "head and dispense", "#284", "firmware", "K_MAX_PIN", None),
    ("A11", "Y2_MIN endstop, for Y_DUAL_ENDSTOPS", "head and dispense", "#7", "reserved", "Y2_MIN_PIN", None),
    ("A3", "U_MAX, library beam A", "mask library", "#275", "reserved", "U_MAX_PIN", None),
    ("A4", "U_MIN, library beam B", "mask library", "#275", "reserved", "U_MIN_PIN", None),
    ("47", "C column top beam B2", "mask library", "#275", "firmware", "RMR_BEAM_C2_PIN", None),
    ("A12", "Z crash switch, Gripper-B ring float, NC to 0V-S", "head and dispense", "#447", "firmware",
     "RMR_Z_CRASH_PIN", None),
    ("A5", "D check beam (optional)", "mask library", "#275", "reserved", None, None),
    ("15", "kept as the C column's top beam B1", "mask library", "#275", "firmware", "I_MAX_PIN",
     "A endstop"),
    ("37", "mask library elevator", "mask library", "#264", "drawn", "U_STEP_PIN", "U STEP"),
    ("41", "mask library elevator", "mask library", "#264", "drawn", "U_DIR_PIN", "U DIR"),
    ("49", "mask library elevator", "mask library", "#264", "drawn", "U_ENABLE_PIN", "U ENABLE"),
]
# Requests withdrawn, kept so the pin is not granted twice by mistake: (pin, use, lead, issue, why).
WithdrawnPins = [("A3", "argon line pressure transducer", "spin coater", "#250",
                  "goes to the sensor hub (#234), or asks again when #250 is unparked")]
# Free pins, as the control box lead's survey of 2026-11-28 lists them (pins_RAMPS_14_RMR.h on top of
# pins_RAMPS.h, no LCD, no SD card, TEMP_SENSOR_x 0). None of them is checked on the board.
MegaFree = [("24", "old E0 ENABLE, -1 in the RMR file; not verified"),
            ("26", "old E0 STEP, -1 in the RMR file; not verified"),
            ("28", "old E0 DIR, -1 in the RMR file; not verified"),
            ("8", "old heater MOSFET C (MOSFET_C_PIN -1): output only, not verified; OC4C, digital only"),
            ("10", "old heater MOSFET A (MOSFET_A_PIN -1): output only, not verified"),
            ("45", "OC5B (Timer5): a servo or digital only"),
            ("A13", "stock thermistor input, free while every TEMP_SENSOR_x is 0: analog"),
            ("A14", "stock thermistor input, free while every TEMP_SENSOR_x is 0: analog"),
            ("A15", "stock thermistor input, free while every TEMP_SENSOR_x is 0: analog")]
MegaAvoid = [("7", "stock SERVO0 alternate; OC4B, the servo timer"),
             ("11", "OC1A: Timer1 runs Marlin's stepper ISR"),
             ("18", "TX1: the old Z endstop's EMI history (claude.md gotcha 9)"),
             ("32", "stock Z_MIN_PROBE_PIN"),
             ("50", "SPI MISO: keep SPI whole"), ("51", "SPI MOSI: keep SPI whole"),
             ("52", "SPI SCK: keep SPI whole"), ("53", "SPI SS: keep SPI whole")]
# Pins whose timer Marlin needs, so they never take analogWrite: (compare output, what the timer runs).
# Marlin's AVR servo ISR runs on Timer4 on the Mega 2560 (HAL/AVR/ServoTimers.h: _useTimer4, Timer3 only
# above 12 servos); it drives the servo pins with digitalWrite, so any pad takes a servo. Timer1 runs the
# stepper ISR. Timer0 runs millis() and, on compare A, the temperature ISR, which runs with no heaters too
# (HAL/AVR/timers.h: TEMPERATURE_ISR_ENABLED() tests TIMSK0 OCIE0A). Pin 4 takes M42 S0/S1 only because of
# the M42.cpp patch (gotcha 12); pin 13 is C STEP and sees only digitalWrite, but an M42 S2..254 on it would
# be an analogWrite.
NoAnalogWrite = {"4": ("OC0B", "Timer0, millis() and the temperature ISR (compare A)"),
                 "13": ("OC0A", "Timer0, millis() and the temperature ISR (compare A)"),
                 "6": ("OC4A", "Timer4, the servo ISR"),
                 "7": ("OC4B", "Timer4, the servo ISR"), "8": ("OC4C", "Timer4, the servo ISR"),
                 "11": ("OC1A", "Timer1, the stepper ISR")}
MegaPins = 70                      # D0 to D69 (A0 = D54 ... A15 = D69)
# Pi GPIO (BCM). "drawn" pins are on sheet 1 and in the operator panel's wiring list; "example" pins are
# only in pi-panel/rmr_io.example.json; "reserved" and "provisional" pins are kept for another issue and drawn nowhere
# (PiStates). (BCM, use, wiring, state); tools/check_wiring_pins.py compares
# the table with rmr_io.example.json.
PiGpio = [("5", "status tower red", "SSR tower R input +", "drawn"),
          ("6", "status tower amber", "SSR tower A input +", "drawn"),
          ("13", "status tower green", "SSR tower G input +", "drawn"),
          ("26", "buzzer", "SSR buzzer input +", "drawn"),
          ("20", "E-stop sense: S2 NC2, closed = released", "NC2 to GND, 1 k to 3V3", "drawn"),
          ("22", "home button (optional)", "NO to GND", "drawn"),
          ("16", "S6 Start / Resume", "NO to GND", "drawn"),
          ("25", "S7 Stop (M410)", "NO to GND", "drawn"),
          ("17", "software E-stop button (M112)", "the example config only", "example"),
          ("23", "UV off button", "the example config only", "example"),
          ("24", "valve shut button", "the example config only", "example"),
          ("12", "head camera light", "SSR input +, issue #373", "reserved"),
          ("27", "frame lights", "issue #372, parked", "reserved"),
          ("21", "up camera light", "issue #549, its plan not approved yet; the fallback is GPIO 19", "provisional")]
PiStates = {"drawn": "drawn (sheet 1)", "example": "`rmr_io.example.json` only", "reserved": "reserved, not drawn",
            "provisional": "PROVISIONAL, not drawn"}


def Gpio(use):
    """The BCM number of the PiGpio row whose use starts with this text."""
    hits = [g for g, u, _, _ in PiGpio if u.startswith(use)]
    if len(hits) != 1:
        raise KeyError(use)
    return hits[0]


def Fmt(v):
    s = "%.2f" % v
    s = s.rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


def Esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Sheet:
    def __init__(self, title, size=(PageW, PageH)):
        self.Title = title
        self.W, self.H = size  # paper in mm: Legal for the wiring sheets, ANSI B for the shop drawings
        self.Parts = []
        self.TextParts = []   # drawn last, so a haloed label sits on top of every wire
        self.CssExtra = ""
        self.SvgClass = ""    # class of the <svg>, the scope of CssExtra's rules (see DeckCss)

    def Add(self, s):
        self.Parts.append(s)

    def Wire(self, pts, cls, extra=""):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) > 1e-6 and abs(y1 - y2) > 1e-6:
                raise ValueError("diagonal segment %r -> %r" % ((x1, y1), (x2, y2)))
        d = "M" + " L".join("%s %s" % (Fmt(x), Fmt(y)) for x, y in pts)
        self.Add('<path class="%s" d="%s"%s/>' % (cls, d, extra))

    def Rect(self, x, y, w, h, cls="bx", rx=0.0):
        r = ' rx="%s"' % Fmt(rx) if rx else ""
        self.Add('<rect class="%s" x="%s" y="%s" width="%s" height="%s"%s/>'
                 % (cls, Fmt(x), Fmt(y), Fmt(w), Fmt(h), r))

    def FillRect(self, x, y, w, h, fill):
        self.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="none"/>'
                 % (Fmt(x), Fmt(y), Fmt(w), Fmt(h), fill))

    def Text(self, x, y, s, size=2.0, anchor="start", weight="normal", rot=0, fill=None,
             italic=False, mono=False, halo=False):
        attrs = 'x="%s" y="%s" font-size="%s"' % (Fmt(x), Fmt(y), Fmt(size))
        if fill:
            # an inline style: the sheet's text{fill:#000} outranks a fill attribute
            attrs += ' style="fill:%s"' % fill
        if halo:
            attrs += ' stroke="#fff" stroke-width="%s" paint-order="stroke"' % Fmt(size * 0.45)
        if anchor != "start":
            attrs += ' text-anchor="%s"' % anchor
        if weight != "normal":
            attrs += ' font-weight="%s"' % weight
        if italic:
            attrs += ' font-style="italic"'
        if mono:
            attrs += ' font-family="Consolas,\'Courier New\',monospace"'
        if rot:
            attrs += ' transform="rotate(%s %s %s)"' % (Fmt(rot), Fmt(x), Fmt(y))
        self.TextParts.append("<text %s>%s</text>" % (attrs, Esc(s)))

    def Lines(self, x, y, lines, size=2.0, lead=None, **kw):
        lead = lead or size * 1.22
        for i, s in enumerate(lines):
            self.Text(x, y + i * lead, s, size=size, **kw)

    def Dot(self, x, y, cls="zp", r=0.6):
        self.Add('<circle class="dot" cx="%s" cy="%s" r="%s" fill="%s"/>'
                 % (Fmt(x), Fmt(y), Fmt(r), ClassColor.get(cls, "#000")))

    def Circle(self, x, y, r, cls="symf"):
        self.Add('<circle class="%s" cx="%s" cy="%s" r="%s"/>' % (cls, Fmt(x), Fmt(y), Fmt(r)))

    def Svg(self):
        body = "\n".join(self.Parts + self.TextParts)
        cls = ' class="%s"' % self.SvgClass if self.SvgClass else ""
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<svg xmlns="http://www.w3.org/2000/svg"%s width="%sin" height="%sin" '
                'viewBox="0 0 %s %s">\n<title>%s</title>\n<style>%s</style>\n'
                '<rect x="0" y="0" width="%s" height="%s" fill="#fff"/>\n%s\n</svg>\n'
                % (cls, Fmt(self.W / 25.4), Fmt(self.H / 25.4), Fmt(self.W), Fmt(self.H), Esc(self.Title),
                   Css + self.CssExtra, Fmt(self.W), Fmt(self.H), body))


# ---------------------------------------------------------------- symbols
# Symbols draw only their own body; the caller draws the wires up to them.

def FuseV(sh, x, yTop, yBot, cls):
    """Fuse on a vertical wire from yTop to yBot."""
    sh.Wire([(x, yTop), (x, yBot)], cls)
    ym = (yTop + yBot) / 2
    sh.Rect(x - 1.0, ym - 2.0, 2.0, 4.0, "symf")
    sh.Wire([(x, ym - 2.0), (x, ym + 2.0)], "sym")


def FuseH(sh, x0, x1, y, cls):
    sh.Wire([(x0, y), (x1, y)], cls)
    xm = (x0 + x1) / 2
    sh.Rect(xm - 2.0, y - 1.0, 4.0, 2.0, "symf")
    sh.Wire([(xm - 2.0, y), (xm + 2.0, y)], "sym")


def ContactV(sh, x, y, kind="NO", gap=1.8, w=3.2):
    """Contact on a vertical wire: the wire must stop at y and resume at y+gap."""
    sh.Wire([(x - w / 2, y), (x + w / 2, y)], "sym")
    sh.Wire([(x - w / 2, y + gap), (x + w / 2, y + gap)], "sym")
    if kind == "NC":
        sh.Wire([(x + w / 2 - 0.4, y), (x + w / 2 - 0.4, y + gap)], "sym")


def ContactH(sh, x, y, kind="NO", gap=1.8, h=3.2):
    """Contact on a horizontal wire: the wire must stop at x and resume at x+gap."""
    sh.Wire([(x, y - h / 2), (x, y + h / 2)], "sym")
    sh.Wire([(x + gap, y - h / 2), (x + gap, y + h / 2)], "sym")
    if kind == "NC":
        sh.Wire([(x, y - h / 2 + 0.4), (x + gap, y - h / 2 + 0.4)], "sym")


def ResistorH(sh, x0, x1, y, cls):
    sh.Wire([(x0, y), (x1, y)], cls)
    xm = (x0 + x1) / 2
    sh.Rect(xm - 2.4, y - 0.9, 4.8, 1.8, "symf")


def ResistorV(sh, x, y0, y1, cls):
    sh.Wire([(x, y0), (x, y1)], cls)
    ym = (y0 + y1) / 2
    sh.Rect(x - 0.9, ym - 2.4, 1.8, 4.8, "symf")


def CapV(sh, x, y, cls):
    """Capacitor on a vertical wire; wire must stop at y and resume at y+1.0."""
    sh.Wire([(x - 1.6, y), (x + 1.6, y)], "sym")
    sh.Wire([(x - 1.6, y + 1.0), (x + 1.6, y + 1.0)], "sym")


def DiodeV(sh, x, y0, y1, cathodeTop=True):
    """Diode body on a vertical wire, drawn like the part: a body with a cathode band."""
    sh.Wire([(x, y0), (x, y1)], "sg")
    ym = (y0 + y1) / 2
    sh.Rect(x - 0.9, ym - 2.0, 1.8, 4.0, "symf")
    yb = ym - 2.0 if cathodeTop else ym + 1.2
    sh.FillRect(x - 0.9, yb, 1.8, 0.8, "#000")


def Coil(sh, x, y, label, r=2.4):
    sh.Circle(x, y, r)
    sh.Text(x, y + 0.75, label, size=2.0, anchor="middle", weight="bold")


def Motor(sh, x, y, r=3.2, label="M"):
    sh.Circle(x, y, r)
    sh.Text(x, y + 0.8, label, size=2.3, anchor="middle", weight="bold")


def Tag(sh, x, y, label, cls, side="right", size=1.8, bold=False):
    """Net tag: a small rectangle carrying a net name, attached at (x, y)."""
    w = len(label) * size * 0.52 + 1.4
    h = size + 1.0
    x0 = x if side == "right" else x - w
    sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="#fff" stroke="%s" stroke-width=".25"/>'
           % (Fmt(x0), Fmt(y - h / 2), Fmt(w), Fmt(h), ClassColor.get(cls, "#000")))
    sh.Text(x0 + w / 2, y + size * 0.36, label, size=size, anchor="middle",
            weight="bold" if bold else "normal")
    return w


def RailTag(sh, x, y, label, cls, size=1.8):
    """Return/ground tag: a bar across the end of a vertical wire, label below."""
    sh.Wire([(x - 1.6, y), (x + 1.6, y)], cls)
    sh.Wire([(x - 1.0, y + 0.7), (x + 1.0, y + 0.7)], cls)
    sh.Text(x, y + 0.7 + size + 0.3, label, size=size, anchor="middle")


def LegendBlock(sh, x, y, w):
    sh.Text(x, y, "Legend", size=2.4, weight="bold")
    y += 3.2
    items = [("ac", "Mains 110 VAC, L and N"),
             ("va", "+24 V always on (FB1)"),
             ("ve", "+24 V cut by the E-stop (FB2)"),
             ("zp", "0 V power, returns to star S"),
             ("zs", "0 V signal bus 0V-S (Mega GND only)"),
             ("pe", "Protective earth PE"),
             ("lv", "Logic supply: 5 V, 5.1 V, 5.4 V, 3V3"),
             ("sg", "Signal")]
    col = w / 2
    for i, (cls, label) in enumerate(items):
        cx = x + (i % 2) * col
        cy = y + (i // 2) * 3.0
        sh.Wire([(cx, cy - 0.6), (cx + 7, cy - 0.6)], cls)
        sh.Text(cx + 8.2, cy, label, size=1.9)
    y += 4 * 3.0 + 0.6
    # symbols
    sx = x
    ContactH(sh, sx + 2, y - 0.6, "NO")
    sh.Wire([(sx, y - 0.6), (sx + 2, y - 0.6)], "sg")
    sh.Wire([(sx + 3.8, y - 0.6), (sx + 5.8, y - 0.6)], "sg")
    sh.Text(sx + 6.8, y, "NO contact", size=1.9)
    sx = x + col
    ContactH(sh, sx + 2, y - 0.6, "NC")
    sh.Wire([(sx, y - 0.6), (sx + 2, y - 0.6)], "sg")
    sh.Wire([(sx + 3.8, y - 0.6), (sx + 5.8, y - 0.6)], "sg")
    sh.Text(sx + 6.8, y, "NC contact (closed at rest)", size=1.9)
    y += 3.4
    FuseH(sh, x, x + 6, y - 0.6, "sg")
    sh.Text(x + 6.8, y, "Fuse", size=1.9)
    sh.Circle(x + col + 2.6, y - 0.6, 1.5)
    sh.Text(x + col + 6.8, y, "Coil, lamp or motor (letter inside)", size=1.9)
    y += 3.4
    Tag(sh, x, y - 0.6, "F2-1", "ve")
    sh.Text(x + 7.6, y, "Net tag: same name = same wire", size=1.9)
    sh.Dot(x + col + 2.6, y - 0.6)
    sh.Wire([(x + col, y - 0.6), (x + col + 5.2, y - 0.6)], "sg")
    sh.Wire([(x + col + 2.6, y - 0.6), (x + col + 2.6, y + 0.9)], "sg")
    sh.Text(x + col + 6.8, y, "Dot = joined; crossing without a dot = not joined", size=1.9)
    return y


# ---------------------------------------------------------------- sheet 1

def DrawFrame(sh, title, subtitle):
    sh.Rect(4.5, 4.5, PageW - 9, PageH - 9, "frame")
    sh.Text(8, 11.2, title, size=4.2, weight="bold")
    sh.Text(8, 15.4, subtitle, size=2.1)


def TitleBlock(sh, x, y, w, h, lines):
    sh.Rect(x, y, w, h, "bx")
    sh.Text(x + 2, y + 4.6, lines[0], size=3.0, weight="bold")
    for i, s in enumerate(lines[1:]):
        sh.Text(x + 2, y + 8.4 + i * 2.75, s, size=2.0)


def BuildSchematic():
    sh = Sheet("RMR control panel wiring schematic")
    DrawFrame(sh, "RMR control panel: wiring schematic",
              "The layered E-stop panel of the 2026-10-06 panel reference, with the supplies of 2026-10-15. "
              "Planned wiring, not the machine as it is wired today.")

    # ------------------------------------------------ band 1: mains, PSU, K2 and K3 poles
    sh.Text(8, 21, "Mains and 24 V supply", size=2.4, weight="bold")
    # inlet
    sh.Rect(8, 24, 17, 20, "bx")
    sh.Lines(16.5, 29, ["Inlet C14", "with Q0", "110 VAC", "15 A cord"], size=1.9, anchor="middle")
    yL, yN, yPE = 27.0, 33.0, 41.0
    sh.Text(25.8, yL - 0.7, "L", size=1.7)
    sh.Text(25.8, yN - 0.7, "N", size=1.7)
    sh.Text(25.8, yPE - 0.7, "PE", size=1.7)
    # Q0 rear switch at x 31
    qx = 31.0
    sh.Wire([(25, yL), (qx, yL)], "ac")
    sh.Wire([(25, yN), (qx, yN)], "ac")
    ContactH(sh, qx, yL, "NO")
    ContactH(sh, qx, yN, "NO")
    sh.Wire([(qx + 0.9, yL + 1.6), (qx + 0.9, yN - 1.6)], "mech")
    sh.Text(qx + 0.9, 23.9, "Q0 15 A", size=1.7, anchor="middle")
    sh.Text(qx + 0.9, 37.6, "breaker", size=1.7, anchor="middle")
    # taps for rung A
    tL, tN = 38.0, 41.0
    k1x = 48.0
    sh.Wire([(qx + 1.8, yL), (k1x, yL)], "ac")
    sh.Wire([(qx + 1.8, yN), (k1x, yN)], "ac")
    sh.Dot(tL, yL, "ac")
    sh.Dot(tN, yN, "ac")
    sh.Wire([(tL, yL), (tL, yL - 3.2)], "ac")
    Tag(sh, tL, yL - 4.6, "L1", "ac", side="right")
    sh.Wire([(tN, yN), (tN, yN + 4.2)], "ac")
    Tag(sh, tN + 1.2, yN + 5.6, "N1", "ac", side="left")
    # K1 main poles
    ContactH(sh, k1x, yL, "NO")
    ContactH(sh, k1x, yN, "NO")
    sh.Wire([(k1x + 0.9, yL + 1.6), (k1x + 0.9, yN - 1.6)], "mech")
    sh.Text(k1x + 0.9, 23.9, "K1 1-2", size=1.7, anchor="middle")
    sh.Text(k1x + 0.9, 37.6, "K1 3-4", size=1.7, anchor="middle")
    sh.Text(k1x + 0.9, 39.6, "HC1-63", size=1.7, anchor="middle")
    psuX0, psuX1 = 57.0, 78.0
    sh.Wire([(k1x + 1.8, yL), (psuX0, yL)], "ac")
    sh.Wire([(k1x + 1.8, yN), (psuX0, yN)], "ac")
    # PSU
    sh.Rect(psuX0, 22, psuX1 - psuX0, 22, "bx")
    sh.Lines(67.5, 30.5, ["PSU", "24 V DC", "bare board"], size=2.0, anchor="middle")
    sh.Text(psuX0 + 0.6, yL - 0.6, "L", size=1.5)
    sh.Text(psuX0 + 0.6, yN - 0.6, "N", size=1.5)
    sh.Text(psuX0 + 0.6, yPE - 0.6, "FG", size=1.5)
    sh.Text(psuX1 - 0.6, yL - 0.6, "V+", size=1.5, anchor="end")
    sh.Text(psuX1 - 3.4, 43.2, "V-", size=1.5, anchor="middle")
    # PE inlet -> tag, FG -> tag
    sh.Wire([(25, yPE), (28.5, yPE)], "pe")
    Tag(sh, 28.5, yPE, "PE", "pe")
    sh.Wire([(psuX0, yPE), (53.5, yPE)], "pe")
    Tag(sh, 53.5, yPE, "PE", "pe", side="left")

    # V+ node, the trunk fuses F3 (issue #205) and one pole each of K2 and K3 (issue #570, ADR-0045)
    vpx, f3x = 96.0, 81.5
    sh.Wire([(psuX1, yL), (f3x, yL)], "va")
    sh.Dot(f3x, yL, "va")
    FuseH(sh, f3x, vpx, yL, "va")
    sh.Text((f3x + vpx) / 2, yL + 2.9, "F3-1 %s A" % F3Poles[0][1], size=1.5, anchor="middle")
    # FB1 bus, through F3-2
    fb1Y = 19.0
    sh.Wire([(f3x, yL), (f3x, fb1Y)], "va")
    FuseH(sh, f3x, vpx + 4.0, fb1Y, "va")
    sh.Wire([(vpx + 4.0, fb1Y), (238, fb1Y)], "va")
    sh.Text((f3x + vpx + 4.0) / 2, fb1Y - 1.6, "F3-2 10 A", size=1.5, anchor="middle")
    sh.Text(100, fb1Y - 1.0, "+24 V always on (while K1 is in), 12 AWG to FB1", size=1.7, fill=TolBlue)
    # one pole of K2 and one of K3 in series
    sh.Wire([(vpx, yL), (vpx, 29.5)], "va")
    (kindA, nameA), (kindB, nameB) = [StopContact(c) for c in StopPaths["bus"][1]]
    ContactV(sh, vpx, 29.5, kindA)
    sh.Wire([(vpx, 31.3), (vpx, 34.5)], "va")
    ContactV(sh, vpx, 34.5, kindB)
    sh.Text(vpx + 2.2, 31.0, nameA, size=1.7)
    sh.Text(vpx + 2.2, 36.0, nameB, size=1.7)
    sh.Text(vpx + 2.2, 38.2, "each cuts the bus;", size=1.6)
    sh.Text(vpx + 2.2, 40.2, "Finder 22.64,", size=1.6)
    sh.Text(vpx + 2.2, 42.2, "63 A, 24 V DC", size=1.6)
    fb2Y = 84.0
    sh.Wire([(vpx, 36.3), (vpx, fb2Y)], "ve")
    sh.Text(vpx - 1.0, 70, "12 AWG", size=1.6, anchor="end", rot=0)

    # V- to S bar
    sY = 50.0
    sh.Wire([(psuX1 - 3.4, 44), (psuX1 - 3.4, 47.0), (106.5, 47.0), (106.5, sY - 2.0)], "zp")
    sh.Text(80, 46.2, "V-  10 AWG", size=1.6)

    # ------------------------------------------------ FB1 and its loads
    fb1Drops = [(118, "F1-1", ""), (142, "F1-2", "3 A"), (166, "F1-3", "3 A"),
                (183, "F1-4", "3 A"), (197, "F1-5", "3 A")] + [
        (x, "F1-%d" % n, "%s A" % FuseAmps["FB1"][n - 1]) for x, n in ((213, FanFuse), (230, LowFanFuse))]
    sh.Text(104, 23.3, "FB1", size=2.4, weight="bold", fill=TolBlue)
    sh.Text(104, 25.6, "12-way", size=1.6)
    for x, name, amp in fb1Drops:
        sh.Dot(x, fb1Y, "va")
        if not amp:
            sh.Wire([(x, fb1Y), (x, 21.5)], "va")
            sh.Text(x, 24.2, name + " spare", size=1.7, anchor="middle")
            continue
        FuseV(sh, x, fb1Y, 26.0, "va")
        sh.Text(x + 1.6, 22.3, name, size=1.7)
        sh.Text(x + 1.6, 24.4, amp, size=1.7)
    # since 2026-10-15 one 5 V PSU feeds the Pi at the operator panel and the Mega runs on the Pi's USB,
    # so F1-1 (the Mega buck) is spare; since 2026-11-12 F1-3 feeds the screen's 12 V DC-DC (ADR-0020)
    bucks = [(142, "5 V PSU", "DDR-30G-5, Pi", "5 V to Pi 5 (note 4)"),
             (166, "12 V DC-DC", "DDR-60G-12", "12 V to screen (note 6)")]
    for x, l1, l2, outLabel in bucks:
        sh.Wire([(x, 26.0), (x, 28.0)], "va")
        sh.Rect(x - 8, 28.0, 16, 8.5, "bx")
        sh.Text(x, 31.4, l1, size=1.9, anchor="middle", weight="bold")
        sh.Text(x, 34.4, l2, size=1.7, anchor="middle")
        # IN- to S
        sh.Wire([(x - 5, 36.5), (x - 5, sY)], "zp")
        sh.Text(x - 4.4, 39.0, "IN-", size=1.5)
        # OUT+
        sh.Wire([(x + 5, 36.5), (x + 5, 41.4)], "lv")
        Tag(sh, x + 5, 43.0, outLabel, "lv", side="left" if x != 118 else "left", size=1.6)
    sh.Wire([(183, 26.0), (183, 28.6)], "va")
    Tag(sh, 179.0, 30.2, "F1-4", "va")
    sh.Text(177.0, 34.0, "to tower SSRs", size=1.6)
    sh.Wire([(197, 26.0), (197, 28.6)], "va")
    Tag(sh, 193.0, 30.2, "F1-5", "va")
    sh.Text(191.0, 34.0, "to E-stop latch", size=1.6)
    sh.Text(191.0, 36.0, "(rung B)", size=1.6)
    # the two bays' fans (issue #571, ADR-0044): the supply's and the outlet's
    for x, name, size in ((213, "outlet fan", FanSize[0]), (230, "supply fans", Psu.FanSize)):
        sh.Wire([(x, 26.0), (x, 28.0)], "va")
        sh.Rect(x - 7, 28.0, 14, 8.5, "bx")
        sh.Text(x, 31.4, name, size=1.7, anchor="middle", weight="bold")
        sh.Text(x, 34.4, ("24 V, 2 x %s mm" if name.endswith("s") else "24 V, %s mm") % Mm(size), size=1.6, anchor="middle")
        sh.Wire([(x, 36.5), (x, 39.0)], "zp")
        sh.Text(x, 41.2, "to 0V-P 2", size=1.6, anchor="middle")

    # S bar
    sh.Wire([(108.8, sY), (236, sY)], "zp")
    sh.Rect(104.2, sY - 2.0, 4.6, 4.0, "bx")
    sh.Text(106.5, sY + 0.75, "S", size=2.2, anchor="middle", weight="bold")
    sh.Text(170, sY - 1.0, "Star S at PSU V-: every 0 V return lands here on its own wire", size=1.7)
    for x in (137, 161):
        sh.Dot(x, sY)
    # servo PSU IN- tag stub and 0V-P drop and PE bond
    sh.Wire([(222, sY), (222, sY + 3.0)], "zp")
    Tag(sh, 222, sY + 4.6, "S", "zp", side="right", bold=True)
    sh.Text(226.5, sY + 5.4, "servo PSU IN-", size=1.6)
    sh.Dot(222, sY)
    # 0V-P drop from S to the 0V-P bus
    zpY = 92.0
    sh.Dot(110.5, sY)
    sh.Wire([(110.5, sY), (110.5, zpY)], "zp")
    sh.Text(112.0, 58.5, "0V-P bus, 10 AWG", size=1.6)
    # PE bond and PE bar
    peY = 70.0
    sh.Dot(150, sY)
    sh.Wire([(150, sY), (150, peY)], "pe")
    sh.Text(151.2, 58.5, "0 V to PE bond:", size=1.6)
    sh.Text(151.2, 60.6, "the only one", size=1.6)
    sh.Wire([(122, peY), (236, peY)], "pe")
    sh.Dot(150, peY, "pe")
    peItems = [(126, "inlet"), (136, "PSU FG, heatsink"), (166, "chassis"), (178, "DIN rails"),
               (192, "frame"), (210, "motor shields,"), (229, "door plate")]
    for x, label in peItems:
        sh.Wire([(x, peY), (x, peY + 2.2)], "pe")
        sh.Dot(x, peY, "pe")
    sh.Text(126, peY + 4.5, "inlet earth", size=1.6, anchor="middle")
    sh.Text(136, peY + 6.6, "PSU FG, its heatsink", size=1.6, anchor="middle")
    sh.Text(166, peY + 4.5, "chassis stud", size=1.6, anchor="middle")
    sh.Text(178, peY + 6.6, "DIN rails", size=1.6, anchor="middle")
    sh.Text(192, peY + 4.5, "frame", size=1.6, anchor="middle")
    sh.Text(210, peY + 4.5, "motor shields", size=1.6, anchor="middle")
    sh.Text(210, peY + 6.6, "(driver end)", size=1.6, anchor="middle")
    sh.Text(229, peY + 4.5, "operator", size=1.6, anchor="middle")
    sh.Text(229, peY + 6.6, "plate", size=1.6, anchor="middle")
    sh.Text(122, peY - 1.0, "PE bars", size=1.8, weight="bold", fill=TolMutedGreen)

    # ------------------------------------------------ rungs A and B
    sh.Text(8, 50.2, "Control rungs", size=2.4, weight="bold")
    # rung A
    ra = 56.0
    sh.Text(8, ra - 2.6, "A  110 VAC: master contactor K1", size=1.8, weight="bold")
    x = 10.0
    w = Tag(sh, 8, ra, "L1", "ac")
    sh.Wire([(8 + w, ra), (14, ra)], "ac")
    FuseH(sh, 14, 22, ra, "ac")
    sh.Text(18, ra + 3.4, "F0 1 A T", size=1.6, anchor="middle")
    sh.Text(18, ra + 5.3, "250 VAC", size=1.6, anchor="middle")
    sh.Wire([(22, ra), (30, ra)], "ac")
    ContactH(sh, 30, ra, "NO")
    sh.Wire([(30.9, ra - 2.4), (30.9, ra - 1.6)], "sym")
    sh.Wire([(29.5, ra - 2.4), (32.3, ra - 2.4)], "sym")
    sh.Text(30.9, ra + 3.4, "S1 knob", size=1.6, anchor="middle")
    sh.Text(30.9, ra + 5.3, "maintained", size=1.6, anchor="middle")
    sh.Wire([(31.8, ra), (52.6, ra)], "ac")
    sh.Dot(40, ra, "ac")
    Coil(sh, 55, ra, "K1")
    sh.Wire([(57.4, ra), (66, ra)], "ac")
    Tag(sh, 66, ra, "N1", "ac")
    sh.Text(55, ra - 3.0, "K1 coil 110 VAC", size=1.6, anchor="middle")
    sh.Wire([(40, ra), (40, ra + 6.5), (53.0, ra + 6.5)], "ac")
    sh.Circle(55, ra + 6.5, 2.0)
    sh.Text(55, ra + 7.2, "H1", size=1.6, anchor="middle", weight="bold")
    sh.Wire([(57.0, ra + 6.5), (63, ra + 6.5), (63, ra)], "ac")
    sh.Dot(63, ra, "ac")
    sh.Text(59, ra + 10.4, "H1 knob lamp, lit while K1 is in", size=1.6, anchor="middle")
    sh.Text(73.5, ra + 0.6, "rung wire rated", size=1.6)
    sh.Text(73.5, ra + 2.6, ">= 300 V", size=1.6)

    # rung B
    # rung B (issue #570, ADR-0045): node X behind NC1; the reset path S3, Z, both mirror contacts; the
    # seal-in through a contact of each contactor; node Y feeds both coils, whose 0 V side NC3 cuts
    rb = 74.0
    sh.Text(8, rb - 5.0, "B  24 V: motor contactors K2 and K3, E-stop latch", size=1.8, weight="bold")
    w = Tag(sh, 8, rb, "F1-5", "va")
    sh.Wire([(8 + w, rb), (16.5, rb)], "va")
    door = {dev: "NO" if no else "NC" for dev, no, _, _ in StopContacts}     # S2's and S3's contacts, by name
    ContactH(sh, 16.5, rb, door["S2 NC1"])
    sh.Text(17.4, rb - 2.3, "S2 NC1", size=1.5, anchor="middle")
    sh.Wire([(18.3, rb), (27, rb)], "ve")
    xX, xY, rs, rc = 22.5, 52.0, rb + 5.0, 2.1
    sh.Dot(xX, rb, "ve")
    sh.Text(xX, rb - 1.0, "X", size=1.7, anchor="middle", weight="bold")
    ContactH(sh, 27, rb, door["S3"])
    sh.Wire([(27.9, rb - 2.4), (27.9, rb - 1.6)], "sym")
    sh.Wire([(26.5, rb - 2.4), (29.3, rb - 2.4)], "sym")
    sh.Text(27.9, rb - 3.0, "S3 Reset", size=1.5, anchor="middle")
    sh.Wire([(28.8, rb), (36, rb)], "ve")
    sh.Text(32.4, rb - 1.0, "Z", size=1.7, anchor="middle", weight="bold")
    (kindA, nameA), (kindB, nameB) = [StopContact(c) for c in StopPaths["reset"][1]]
    ContactH(sh, 36, rb, kindA)
    sh.Text(36.9, rb - 2.3, nameA, size=1.5, anchor="middle")
    sh.Wire([(37.8, rb), (45, rb)], "ve")
    ContactH(sh, 45, rb, kindB)
    sh.Text(45.9, rb - 2.3, nameB, size=1.5, anchor="middle")
    sh.Wire([(46.8, rb), (59 - rc, rb)], "ve")
    sh.Dot(xY, rb, "ve")
    sh.Text(xY, rb - 1.0, "Y", size=1.7, anchor="middle", weight="bold")
    # seal-in
    sh.Wire([(xX, rb), (xX, rs), (36, rs)], "ve")
    (kindA, nameA), (kindB, nameB) = [StopContact(c) for c in StopPaths["hold"][1]]
    ContactH(sh, 36, rs, kindA)
    sh.Text(36.9, rs + 3.0, nameA, size=1.4, anchor="middle")
    sh.Wire([(37.8, rs), (45, rs)], "ve")
    ContactH(sh, 45, rs, kindB)
    sh.Text(45.9, rs + 3.0, nameB, size=1.4, anchor="middle")
    sh.Wire([(46.8, rs), (59 - rc, rs)], "ve")
    sh.Wire([(xY, rs), (xY, rb)], "ve")
    sh.Dot(xY, rs, "ve")
    sh.Text(24.0, rs + 3.0, "seal-in", size=1.4)
    # the coils, their 0 V side through NC3
    Coil(sh, 59, rb, "K2", r=rc)
    Coil(sh, 59, rs, "K3", r=rc)
    sh.Text(59, rb - 3.0, "coils 24 V, A1-A2", size=1.5, anchor="middle")
    sh.Wire([(59 + rc, rb), (70, rb)], "zp")
    sh.Wire([(59 + rc, rs), (65, rs), (65, rb)], "zp")
    sh.Dot(65, rb)
    ContactH(sh, 70, rb, door["S2 NC3"])
    sh.Text(70.9, rb - 2.3, "S2 NC3", size=1.5, anchor="middle")
    sh.Wire([(71.8, rb), (76, rb), (76, rb + 2.6)], "zp")
    RailTag(sh, 76, rb + 2.6, "0V-P", "zp", size=1.5)
    for i, s in enumerate(("Reset needs K2 and", "K3 both dropped", "out: 11-12 closed", "(mirror contacts).", "Freeing S2 starts", "nothing.")):
        sh.Text(80.0, rb - 1.9 + i * 1.8, s, size=1.4)

    # ------------------------------------------------ band 2: FB2, drives
    sh.Wire([(10, fb2Y), (346, fb2Y)], "ve")
    sh.Dot(vpx, fb2Y, "ve")
    sh.Text(114, fb2Y - 1.2, "FB2  12-way  +24 V cut by the E-stop (K2 and K3)", size=2.0, weight="bold",
            fill=TolBrightPurple, halo=True)
    sh.Wire([(10, zpY), (246, zpY)], "zp")
    sh.Dot(110.5, zpY)
    sh.Text(246.5, zpY + 0.6, "0V-P", size=1.7, weight="bold")
    zsY = 140.0
    sh.Wire([(8, zsY), (346, zsY)], "zs")
    # 0V-S meets star S on its own wire (ADR-0021): the Mega's 0 V, and with it the servo PWM, is
    # referenced to the servo supply's 0 V there, since both DDR-30G-5 converters are isolated
    Tag(sh, 346, zsY, "S", "zp", side="right", size=1.6, bold=True)
    sh.Text(281, zsY - 1.0, "0V-S signal bus", size=1.8, fill=TolBrightBlue, weight="bold", halo=True,
            anchor="end")

    # eight driver columns, 22 wide at a 25 pitch (issue #264: the eighth, U, drives the mask library
    # elevator from the spare F2-12); every offset inside a column is scaled from the old 24 mm box
    dw = SchDrvW / 24.0
    drivers = [(12 + SchDrvPitch * i, ax, fz, desc) for i, (ax, fz, desc) in enumerate([
        ("X", "F2-1", "Gantry X"), ("Y1", "F2-2", "Gantry Y"), ("Y2", "F2-3", "follows Y"),
        ("Z", "F2-4", "Gantry Z"), ("A", "F2-5", "Filter feed (I)"), ("B", "F2-6", "Syringe ht (J)"),
        ("C", "F2-7", "Syringe (K)"), ("U", "F2-12", "Mask library")])]
    pins = DriverPins
    megaY0, megaY1 = 150.0, 160.0
    dTop, dBot = 106.0, 122.0
    for cx, ax, fz, desc in drivers:
        fx = cx + 3 * dw
        sh.Dot(fx, fb2Y, "ve")
        FuseV(sh, fx, fb2Y, 90.0, "ve")
        sh.Wire([(fx, 90.0), (fx, dTop)], "ve")
        sh.Text(fx + 1.5, 87.0, fz, size=1.5)
        sh.Text(fx + 1.5, 89.0, "5 A", size=1.5)
        gx = cx + 7 * dw
        sh.Wire([(gx, dTop), (gx, zpY)], "zp")
        sh.Dot(gx, zpY)
        mox = [o * dw for o in (12.0, 14.5, 17.0, 19.5)]
        mx = cx + (mox[0] + mox[-1]) / 2
        for ox in mox:
            sh.Wire([(cx + ox, dTop), (cx + ox, 101.2)], "mo")
        sh.Wire([(cx + mox[0], 101.2), (cx + mox[-1], 101.2)], "mo")
        sh.Wire([(mx, 101.2), (mx, 100.8)], "mo")
        Motor(sh, mx, 97.6, 3.2)
        sh.Rect(cx, dTop, SchDrvW, dBot - dTop, "bx")
        sh.Text(cx + SchDrvW / 2, dTop + 6.2, ax, size=3.2, anchor="middle", weight="bold")
        sh.Text(cx + SchDrvW / 2, dTop + 9.6, "TB6600", size=1.7, anchor="middle")
        sh.Text(cx + SchDrvW / 2, dTop + 12.0, desc, size=1.45, anchor="middle")
        pp = pins[ax]
        for k, ox in enumerate((5.0, 10.0, 15.0)):
            sh.Wire([(cx + ox * dw, dBot), (cx + ox * dw, megaY0)], "sg")
            sh.Text(cx + ox * dw, megaY0 + 2.6, pp[k], size=1.6, anchor="middle", weight="bold")
        sh.Wire([(cx + 20 * dw, dBot), (cx + 20 * dw, zsY)], "zs")
        sh.Dot(cx + 20 * dw, zsY, "zs")
    # pin key on the X driver
    cx = 12
    sh.Text(cx + 3 * dw, dTop - 0.6, "+V", size=1.3, anchor="middle")
    sh.Text(cx + 7 * dw, dTop - 0.6, "0V", size=1.3, anchor="middle")
    sh.Text(cx + 5 * dw, dBot + 1.9, "PUL+", size=1.2, anchor="middle")
    sh.Text(cx + 10 * dw, dBot + 1.9, "DIR+", size=1.2, anchor="middle")
    sh.Text(cx + 15 * dw, dBot + 1.9, "ENA+", size=1.2, anchor="middle")
    sh.Text(cx + 20 * dw, dBot + 1.9, "COM", size=1.2, anchor="middle")

    # ODrive column
    ox0 = 212.0
    fx = ox0 + 3
    sh.Dot(fx, fb2Y, "ve")
    FuseV(sh, fx, fb2Y, 90.0, "ve")
    sh.Wire([(fx, 90.0), (fx, dTop)], "ve")
    sh.Text(fx + 1.5, 87.0, "F2-8", size=1.6)
    sh.Text(fx + 1.5, 89.0, "10 A, 14 AWG", size=1.6)
    sh.Wire([(ox0 + 7, dTop), (ox0 + 7, zpY)], "zp")
    sh.Dot(ox0 + 7, zpY)
    for ox in (13.0, 16.0, 19.0):
        sh.Wire([(ox0 + ox, dTop), (ox0 + ox, 101.2)], "mo")
    sh.Wire([(ox0 + 13, 101.2), (ox0 + 19, 101.2)], "mo")
    sh.Wire([(ox0 + 16, 101.2), (ox0 + 16, 100.8)], "mo")
    Motor(sh, ox0 + 16, 97.6, 3.2)
    sh.Rect(ox0 + 25, 95.0, 9.0, 5.0, "bxl")
    sh.Text(ox0 + 29.5, 98.2, "AMT102", size=1.4, anchor="middle")
    sh.Wire([(ox0 + 29.5, 100.0), (ox0 + 29.5, dTop)], "sg")
    sh.Rect(ox0, dTop, 34, dBot - dTop, "bx")
    sh.Text(ox0 + 17, dTop + 5.0, "ODrive S1", size=2.4, anchor="middle", weight="bold")
    sh.Text(ox0 + 17, dTop + 8.0, "spin coater, D5312s", size=1.6, anchor="middle")
    sh.Text(ox0 + 17, dTop + 11.0, "J11, isolated UART", size=1.5, anchor="middle")
    # J11 lines: pins 7 to 10 are its isolated part, which takes its supply from outside, pins 3 and 4 are CAN
    # (docs/spincoater/SpincoaterPinMap.jfif, issue #596)
    jl = [(ox0 + 4, "J11-7 TX", "17", "sg"), (ox0 + 11, "J11-8 RX", "16", "sg")]
    for x, lab, mp, cls in jl:
        sh.Wire([(x, dBot), (x, megaY0)], cls)
        sh.Text(x, dBot + 1.9, lab, size=1.3, anchor="middle")
        sh.Text(x, megaY0 + 2.6, mp, size=1.7, anchor="middle", weight="bold")
    sh.Text(ox0 + 4, megaY0 + 4.6, "RX2", size=1.3, anchor="middle")
    sh.Text(ox0 + 11, megaY0 + 4.6, "TX2", size=1.3, anchor="middle")
    sh.Wire([(ox0 + 18, dBot), (ox0 + 18, zsY)], "zs")
    sh.Dot(ox0 + 18, zsY, "zs")
    sh.Text(ox0 + 18, dBot + 1.9, "J11-10", size=1.3, anchor="middle")
    sh.Wire([(ox0 + 26, dBot), (ox0 + 26, megaY0)], "lv")
    sh.Text(ox0 + 26, dBot + 1.9, "J11-9", size=1.3, anchor="middle")
    sh.Text(ox0 + 26, megaY0 + 2.6, "5V", size=1.7, anchor="middle", weight="bold")

    # ------------------------------------------------ Mega
    sh.Rect(10, megaY0, 238, megaY1 - megaY0, "bx")
    sh.Text(129, megaY0 + 6.6, "Arduino Mega 2560 on a screw-terminal breakout   |   Marlin, "
            "BOARD_RAMPS_14_RMR (1025)   |   pins by board label", size=2.0, anchor="middle",
            weight="bold")

    # right edge exits: 5, 6, 4, 42
    exits = [(151.8, "5"), (153.8, "6"), (155.8, "4"), (157.8, "42")]
    for y, lab in exits:
        sh.Text(247.4, y + 0.55, lab, size=1.5, anchor="end", weight="bold")
    # servo PSU and servos
    f9 = 264.0
    sh.Dot(f9, fb2Y, "ve")
    FuseV(sh, f9, fb2Y, 90.0, "ve")
    sh.Text(f9 + 1.5, 87.0, "F2-9", size=1.6)
    sh.Text(f9 + 1.5, 89.0, "3 A", size=1.6)
    sh.Wire([(f9, 90.0), (f9, 94.0)], "ve")
    sh.Rect(256, 94.0, 16, 8.0, "bx")
    sh.Text(264, 97.4, "Servo PSU", size=1.8, anchor="middle", weight="bold")
    sh.Text(264, 100.4, "DDR-30G-5, 5.4 V", size=1.3, anchor="middle")
    sh.Wire([(256, 98.0), (250.5, 98.0)], "zp")
    Tag(sh, 250.5, 98.0, "S", "zp", side="left", bold=True)
    sh.Text(253.2, 97.2, "IN-", size=1.2, anchor="middle")
    # servo 0 V (OUT-) and +5.4 V rails
    sh.Wire([(272, 96.5), (279, 96.5), (279, 122.0)], "zp")
    sh.Wire([(272, 100.0), (276, 100.0), (276, 119.0)], "lv")
    sh.Text(279.6, 95.8, "OUT-", size=1.3)
    sh.Text(279.6, 100.6, "+5.4 V", size=1.15)
    # the isolated converter's -Vo is jumpered to its -Vin (ADR-0021): the servo 0 V meets S there
    sh.Wire([(279, 96.5), (279, 93.2)], "zp")
    Tag(sh, 277.9, 91.9, "S", "zp", size=1.6, bold=True)
    servos = [(105.0, "Gripper", "M280 P0", 252.0, 151.8), (117.0, "Lid", "M280 P1", 254.5, 153.8)]
    for sy, l1, l2, px, py in servos:
        sh.Rect(257, sy, 13, 8.0, "bx")
        sh.Text(263.5, sy + 3.3, l1 + " servo", size=1.5, anchor="middle", weight="bold")
        sh.Text(263.5, sy + 6.2, l2, size=1.5, anchor="middle")
        sh.Wire([(270, sy + 2.0), (276, sy + 2.0)], "lv")
        sh.Dot(276, sy + 2.0, "lv")
        sh.Wire([(270, sy + 5.0), (279, sy + 5.0)], "zp")
        sh.Dot(279, sy + 5.0)
        sh.Wire([(248, py), (px, py), (px, sy + 4.0), (257, sy + 4.0)], "sg")

    def SsrBlock(fx, fname, inX, inY, title):
        sh.Dot(fx, fb2Y, "ve")
        FuseV(sh, fx, fb2Y, 90.0, "ve")
        sh.Text(fx + 1.5, 87.0, fname, size=1.6)
        sh.Text(fx + 1.5, 89.0, "2 A", size=1.6)
        sh.Wire([(fx, 90.0), (fx, 94.0)], "ve")
        bx0 = fx - 5.5
        sh.Rect(bx0, 94.0, 15, 10.0, "bx")
        sh.Text(bx0 + 8.5, 98.0, title, size=1.7, anchor="middle", weight="bold")
        sh.Text(bx0 + 8.5, 101.0, "3-32 V in", size=1.3, anchor="middle")
        sh.Text(bx0 + 8.5, 102.9, "1.5 A DC out", size=1.3, anchor="middle")
        sh.Text(fx - 0.6, 95.8, "+", size=1.5, anchor="end")
        sh.Text(bx0 + 0.5, 97.3, "IN+", size=1.2)
        sh.Text(bx0 + 0.5, 101.5, "IN-", size=1.2)
        sh.Text(fx + 0.6, 105.9, "-", size=1.5)
        sh.Wire([(248, inY), (inX, inY), (inX, 96.8), (bx0, 96.8)], "sg")
        sh.Wire([(bx0, 101.0), (inX + 2.0, 101.0), (inX + 2.0, zsY)], "zs")
        sh.Dot(inX + 2.0, zsY, "zs")

    # SSR-UV: OUT- -> S4 lid switch -> UV array -> 0V-P
    ux = 292.0
    SsrBlock(ux, "F2-10", 283.5, 155.8, "SSR-UV")
    sh.Wire([(ux, 104.0), (ux, 107.5)], "ve")
    ContactV(sh, ux, 107.5, "NO")
    sh.Text(ux + 2.2, 108.4, "S4 lid switch,", size=1.4, weight="bold")
    sh.Text(ux + 2.2, 110.2, "closed = lid shut", size=1.4)
    sh.Wire([(ux, 109.3), (ux, 113.0)], "ve")
    sh.Rect(ux - 7, 113.0, 14, 7.5, "bx")
    sh.Text(ux, 116.3, "UV LED array", size=1.5, anchor="middle", weight="bold")
    sh.Text(ux, 118.9, "8 x (LED + 330 R)", size=1.3, anchor="middle")
    sh.Wire([(ux, 120.5), (ux, 123.0)], "zp")
    RailTag(sh, ux, 123.0, "0V-P", "zp", size=1.4)

    # KS across the motor bus, behind F2-10 (issue #570, ADR-0045): its contact 11-14 feeds Mega pin 43
    kx = 304.5
    sh.Dot(ux, 91.6, "ve")
    sh.Wire([(ux, 91.6), (kx, 91.6), (kx, 94.4)], "ve")
    Coil(sh, kx, 96.5, "KS", r=2.1)
    sh.Wire([(kx, 98.6), (kx, 101.0)], "zp")
    RailTag(sh, kx, 101.0, "0V-P", "zp", size=1.4)
    sh.Text(298.0, 90.6, "KS senses the bus", size=1.4)

    # SSR-valve: OUT- -> argon valve -> 0V-P, D1 across the coil
    vx = 322.0
    SsrBlock(vx, "F2-11", 311.5, 157.8, "SSR-valve")
    sh.Wire([(vx, 104.0), (vx, 113.0)], "ve")
    sh.Dot(vx, 110.0, "ve")
    sh.Rect(vx - 7, 113.0, 14, 7.5, "bx")
    sh.Text(vx, 116.3, "Argon valve", size=1.5, anchor="middle", weight="bold")
    sh.Text(vx, 118.9, "closes unpowered?", size=1.3, anchor="middle")
    sh.Wire([(vx, 110.0), (vx + 11.0, 110.0), (vx + 11.0, 111.0)], "sg")
    DiodeV(sh, vx + 11.0, 111.0, 122.5, cathodeTop=True)
    sh.Wire([(vx + 11.0, 122.5), (vx, 122.5)], "sg")
    sh.Dot(vx, 122.5)
    sh.Text(vx + 12.6, 115.6, "D1", size=1.4, weight="bold")
    sh.Text(vx + 12.6, 117.4, "1N4007", size=1.3)
    sh.Text(vx + 12.6, 119.2, "band to +", size=1.3)
    sh.Wire([(vx, 120.5), (vx, 125.0)], "zp")
    RailTag(sh, vx, 125.0, "0V-P", "zp", size=1.4)
    # F2-12 feeds the U driver, drawn with the others (issue #264)

    # ------------------------------------------------ band 3: Mega bottom edge
    zs2 = 198.0
    sh.Wire([(8, zsY), (8, zs2), (128, zs2)], "zs")
    sh.Text(10, zs2 + 2.6, "0V-S (same bus as above, joined at the left)", size=1.5, fill=TolBrightBlue)
    where = {"X": "min", "Y": "min", "Z": "min", "A": "MAX end", "B": "min", "C": "open end"}
    ends = [(16 + 12 * i, pn, ax, where[ax]) for i, (ax, pn) in enumerate(EndstopPins)]
    sh.Text(10, 165.2, "Endstops: NO, COM to 0V-S", size=1.6, weight="bold", halo=True)
    for x, pin, ax, where in ends:
        sh.Text(x, megaY1 - 1.2, pin, size=1.7, anchor="middle", weight="bold")
        sh.Wire([(x, megaY1), (x, 176.0)], "sg")
        ContactV(sh, x, 176.0, "NO")
        sh.Wire([(x, 177.8), (x, zs2)], "zs")
        sh.Dot(x, zs2, "zs")
        sh.Text(x + 2.0, 174.4, ax, size=1.8, weight="bold")
        sh.Text(x + 2.0, 181.2, where, size=1.4)
    # Z cap
    sh.Dot(40, 169.0)
    sh.Wire([(40, 169.0), (46, 169.0), (46, 186.0)], "sg")
    CapV(sh, 46, 186.0, "sg")
    sh.Wire([(46, 187.0), (46, zs2)], "zs")
    sh.Dot(46, zs2, "zs")
    sh.Text(47.6, 189.6, "100 nF", size=1.4)
    # pin 39 S5
    x = 90
    sh.Text(x, megaY1 - 1.2, "39", size=1.7, anchor="middle", weight="bold")
    sh.Wire([(x, megaY1), (x, 176.0)], "sg")
    ContactV(sh, x, 176.0, "NO")
    sh.Wire([(x, 177.8), (x, zs2)], "zs")
    sh.Dot(x, zs2, "zs")
    sh.Text(x + 2.0, 174.4, "S5 lid", size=1.5, weight="bold")
    sh.Text(x + 2.0, 181.2, "closed =", size=1.4)
    sh.Text(x + 2.0, 183.0, "lid shut", size=1.4)
    # pin 43 sense
    x = 100
    sh.Text(x, megaY1 - 1.2, "43", size=1.7, anchor="middle", weight="bold")
    sh.Text(110, megaY1 - 1.2, "5V", size=1.7, anchor="middle", weight="bold")
    sh.Wire([(x, megaY1), (x, 178.0)], "sg")
    sh.Dot(x, 166.0)
    ResistorH(sh, x, 110, 166.0, "sg")
    sh.Wire([(110, 166.0), (110, megaY1)], "lv")
    sh.Text(105, 164.2, "1 k", size=1.4, anchor="middle")
    ContactV(sh, x, 178.0, "NO")
    sh.Wire([(x, 179.8), (x, zs2)], "zs")
    sh.Dot(x, zs2, "zs")
    sh.Text(x + 2.0, 177.6, "KS 11-14", size=1.5, weight="bold")
    sh.Text(x + 2.0, 181.6, "closed = motor", size=1.4)
    sh.Text(x + 2.0, 183.4, "bus live", size=1.4)
    # GND one wire
    x = 122
    sh.Text(x, megaY1 - 1.2, "GND", size=1.7, anchor="middle", weight="bold")
    sh.Wire([(x, megaY1), (x, zs2)], "zs")
    sh.Dot(x, zs2, "zs")
    sh.Text(x + 1.2, 189.0, "the one wire", size=1.4)
    sh.Text(x + 1.2, 190.8, "0V-S to Mega", size=1.4)
    sh.Text(x + 1.2, 192.6, "GND", size=1.4)
    # Mega power input
    x = 134
    sh.Text(x, megaY1 - 1.2, "PWR", size=1.7, anchor="middle", weight="bold")
    sh.Text(x - 1.0, 164.8, "not used:", size=1.4)
    sh.Text(x - 1.0, 166.7, "USB from", size=1.4)
    sh.Text(x - 1.0, 168.6, "the Pi", size=1.4)
    # USB to Pi
    x = 144
    sh.Text(x, megaY1 - 1.2, "USB", size=1.7, anchor="middle", weight="bold")
    sh.Wire([(x, megaY1), (x, 186.0), (152, 186.0)], "sg")
    sh.Text(144.8, 184.8, "USB", size=1.3)

    # ------------------------------------------------ Pi 5 and tower
    pX0, pY0, pX1, pY1 = 152.0, 166.0, 178.0, 194.0
    sh.Rect(pX0, pY0, pX1 - pX0, pY1 - pY0, "bx")
    sh.Text(165, pY0 + 5.0, "Raspberry", size=1.9, anchor="middle", weight="bold")
    sh.Text(165, pY0 + 7.6, "Pi 5", size=1.9, anchor="middle", weight="bold")
    sh.Text(165, pY0 + 10.6, "rmr_bridge.py", size=1.4, anchor="middle")
    sh.Text(165, pY0 + 13.0, "GPIO = BCM", size=1.4, anchor="middle")
    sh.Wire([(156, pY0), (156, 163.0)], "lv")
    Tag(sh, 154.0, 162.6, "5 V PSU", "lv", side="right", size=1.4)
    # HDMI to screen
    sh.Wire([(174, pY0), (174, 163.4), (236, 163.4)], "sg")
    sh.Text(176, 162.6, "HDMI + USB touch", size=1.4)
    sh.Rect(236, 160.6, 14, 10.0, "bx")
    sh.Text(243, 164.4, "10 in", size=1.5, anchor="middle", weight="bold")
    sh.Text(243, 166.6, "touch", size=1.5, anchor="middle", weight="bold")
    sh.Text(243, 168.8, "screen", size=1.5, anchor="middle", weight="bold")
    sh.Wire([(243, 170.6), (243, 172.6)], "lv")
    Tag(sh, 243, 174.0, "12 V DC-DC, F1-3", "lv", side="left", size=1.3)
    # tower SSRs
    gp = [(170.0, Gpio("status tower red"), "red"), (174.0, Gpio("status tower amber"), "amber"),
          (178.0, Gpio("status tower green"), "green"), (182.0, Gpio("buzzer"), "buzzer")]
    sh.Rect(190, 168.0, 14, 16.0, "bx")
    sh.Text(197, 186.8, "SSR x 4", size=1.5, anchor="middle", weight="bold")
    sh.Rect(214, 168.0, 12, 16.0, "bx")
    sh.Text(220, 175.4, "Status", size=1.5, anchor="middle", weight="bold")
    sh.Text(220, 177.6, "tower", size=1.5, anchor="middle", weight="bold")
    sh.Text(220, 179.8, "+ buzzer", size=1.3, anchor="middle")
    for y, g, col in gp:
        sh.Wire([(pX1, y), (190, y)], "sg")
        sh.Text(pX1 - 0.4, y + 0.5, g, size=1.4, anchor="end", weight="bold")
        sh.Text(184.0, y - 0.4, col, size=1.2, anchor="middle")
        sh.Wire([(204, y), (214, y)], "va")
    sh.Text(pX1 - 0.4, 168.6, "GPIO", size=1.2, anchor="end")
    # SSR IN- to Pi GND, OUT+ from F1-4
    sh.Wire([(197, 184.0), (197, 190.0)], "sg")
    sh.Text(198.0, 190.0, "IN- to Pi GND", size=1.2)
    sh.Wire([(200, 168.0), (200, 165.5), (207, 165.5)], "va")
    Tag(sh, 207, 165.5, "F1-4", "va", size=1.3)
    sh.Text(206.0, 189.0, "", size=1.2)
    sh.Wire([(226, 180.0), (229, 180.0), (229, 183.0)], "zp")
    RailTag(sh, 229, 183.0, "0V-P", "zp", size=1.3)
    sh.Text(226.6, 177.6, "COM", size=1.2)
    sh.Text(214.5, 191.0, "Tower common shown at 0 V:", size=1.3)
    sh.Text(214.5, 192.8, "check it (note 3)", size=1.3)
    # GPIO 20 E-stop NC2 with 1 k to 3V3, GPIO 22 button
    sh.Wire([(158, pY1), (158, 197.0)], "sg")
    sh.Dot(158, 197.0)
    ResistorH(sh, 158, 168, 197.0, "sg")
    sh.Wire([(168, 197.0), (168, pY1)], "lv")
    sh.Text(163, 195.4, "1 k", size=1.3, anchor="middle")
    sh.Wire([(158, 197.0), (158, 200.5)], "sg")
    ContactV(sh, 158, 200.5, "NC")
    sh.Wire([(158, 202.3), (158, 205.0), (174, 205.0), (174, pY1)], "sg")
    sh.Text(158, pY1 - 0.8, Gpio("E-stop sense"), size=1.4, anchor="middle", weight="bold")
    sh.Text(168, pY1 - 0.8, "3V3", size=1.4, anchor="middle", weight="bold")
    sh.Text(174, pY1 - 0.8, "GND", size=1.4, anchor="middle", weight="bold")
    sh.Text(156.2, 201.9, "S2 NC2", size=1.4, anchor="end", weight="bold")
    sh.Text(156.2, 203.7, "closed =", size=1.2, anchor="end")
    sh.Text(156.2, 205.3, "released", size=1.2, anchor="end")
    sh.Wire([(pX0, 191.0), (148, 191.0), (148, 196.0)], "sg")
    ContactV(sh, 148, 196.0, "NO")
    sh.Wire([(148, 197.8), (148, 205.0), (158, 205.0)], "sg")
    sh.Text(pX0 + 0.4, 190.6, Gpio("home button"), size=1.4, weight="bold")
    sh.Text(146.4, 196.6, "home", size=1.2, anchor="end")
    sh.Text(146.4, 198.2, "button", size=1.2, anchor="end")
    sh.Text(146.4, 199.8, "(optional)", size=1.2, anchor="end")
    # S6 Start / Resume (GPIO 16) and S7 Stop (GPIO 25), the panel's flush buttons (issue #218):
    # NO to GND, internal pull-ups, on the GND return the home button and S2 NC2 share
    for gy, gx, pin, tag in ((191.0, 183.0, Gpio("S6"), "S6"), (187.0, 189.0, Gpio("S7"), "S7")):
        sh.Wire([(pX1, gy), (gx, gy), (gx, 196.0)], "sg")
        sh.Text(pX1 - 0.4, gy + 0.5, pin, size=1.4, anchor="end", weight="bold")
        ContactV(sh, gx, 196.0, "NO")
        sh.Wire([(gx, 197.8), (gx, 205.0)], "sg")
        sh.Text(gx + 2.0, 197.4, tag, size=1.3, weight="bold")
    sh.Wire([(174, 205.0), (189.0, 205.0)], "sg")
    sh.Dot(174, 205.0)
    sh.Dot(183.0, 205.0)
    sh.Text(185.0, 199.6, "start", size=1.1)
    sh.Text(191.0, 199.6, "stop", size=1.1)
    sh.Text(195.0, 197.4, "rmr_io.json: estop pin %s, nc true," % Gpio("E-stop sense"), size=1.3)
    sh.Text(195.0, 199.2, "cmd M112; start %s" % Gpio("S6"), size=1.3)
    sh.Text(195.0, 201.0, "(action start), stop %s (cmd M410," % Gpio("S7"), size=1.3)
    sh.Text(195.0, 202.8, "action stop); tower %s active high" % "/".join(PiTowerGpio), size=1.3)

    # ------------------------------------------------ legend, notes, title block
    lx, ly = 244.0, 21.0
    LegendBlock(sh, lx, ly, 104.0)
    notes = [
        ("1", ["Source: control panel wiring reference of 2026-10-06 (stages 0 to 9). Mega pins",
               "checked against pins_RAMPS_14_RMR.h and Configuration_adv.h on main ad6c755",
               "(pin 43 MOTOR_POWER_SENSE on; pin 39 UV_LID_INTERLOCK off)."]),
        ("2", ["E-stop (ADR-0045): NC1 and NC3 drop K2 and K3, so FB2 loses every actuator (drivers, ODrive,",
               "servos, UV, valve). FB1 stays live: NC2 makes the Pi send M112, then the Mega needs a reset."]),
        ("3", ["Read off the parts first: tower common polarity, lid feed voltage, valve coil, servo torque at",
               "5.4 V. The J11 link works today: compare its wires with this sheet before changing any."]),
        ("4", ["Isolated DDR-30G-5 (ADR-0021): the Pi's set so the Pi 5 reads 5.1 V at 5 A, -Vo untied; the",
               "servos' at 5.4 V, -Vo to -Vin. 0V-S meets S on its own wire, so the servo PWM has a 0 V."]),
        ("5", ["Firmware (issue #131): setup(), kill() and a motor-power loss drive pins 4 and 42 to",
               "their OFF level. The bootloader's seconds before setup() are not covered."]),
        ("6", ["12 V DC-DC (ADR-0020), isolated: the screen's DC-12V jack (12 V 2 A; adapter 3 A).",
               "Its 0 V out is not tied in the box: the Pi's HDMI references it. Plug 5.5 x 2.5 mm."]),
    ]
    ny = 48.0
    sh.Text(lx, ny, "Notes", size=2.4, weight="bold")
    ny += 3.3
    for num, lines in notes:
        sh.Text(lx, ny, num, size=1.65, weight="bold")
        for s2 in lines:
            sh.Text(lx + 3.0, ny, s2, size=1.65)
            ny += 2.3
        ny += 0.5
    dn = ["Drive and wiring rules",
          "Every driver: PUL-, DIR- and ENA- jumpered at the driver (COM);",
          "one COM wire per driver to 0V-S. Driver top: +V, 0V, A+, A-, B+, B-.",
          "F2-1 to F2-8 and F2-12 on 14 AWG copper. Motor shields to PE at the driver end only.",
          "Mega pins are board labels (A0 = D54, A2 = D56, A8 = D62, A9 = D63).",
          "1 k pull-ups on pin 43 (KS) and GPIO %s (S2 NC2), closed to 0 V." % Gpio("E-stop sense"),
          "Servo, lid and UV wires cross the hinge: stranded, service loop,",
          "strain relief at both ends.",
          "Q0: the inlet's 2-pole %d A breaker and switch (Schurter DF11, UL 1077, ADR-0041); no line fuse. It clears" % InletAmps[0],
          "300 A at most: use a 20 A circuit with nothing else large on it. It trips at %s to %s A, so clamp-meter"
          % tuple(Mm(math.floor(k * InletAmps[0] * 10 + 1e-6) / 10) for k in InletTrip),
          "the cord's L in use and keep it at 12 A or less. Q0 off leaves the inlet's rear live: UNPLUG THE CORD first.",
          "Before the first power-on: 24 V supply's selector to 110 V, if any; meter L, N, PE from the plug to X0 (2A)."]
    sh.Text(258, 160.4, dn[0], size=2.0, weight="bold")
    for i, s2 in enumerate(dn[1:]):
        sh.Text(258, 162.9 + i * 2.1, s2, size=1.5)
    TitleBlock(sh, 256, 186, 92, 21.5, [
        "RMR control panel: wiring schematic",
        "Sheet 1. Legal 14 x 8.5 in, landscape. Print at 100 %.",
        "Robot-MakingRobot, docs/wiring. Drawn 2026-10-14, revised 2026-12-23 (#570).",
        "Status: design, not yet wired or tested on the machine.",
        "Sheets 2A and 2B show the same circuits on the two decks.",
    ])
    return sh


# ---------------------------------------------------------------- sheet 2: wiring on the two decks

# Sheet 2 draws sheet 1's circuits on the two decks of the box, one deck per page (2A lower, 2B upper),
# seen from above with the front at the left, so the left wall is at the top. Every rail, part, duct,
# cable slot, grommet and PE stud comes from the enclosure constants further down (DeckSolids(),
# CableSlots, CableEntries, PeStud and the rest), so the wiring follows the layout. Wires run in lanes:
# the ducts, and the free channels between rails. A wire leaves its terminal at right angles into the
# lane beside it, takes a track of that lane, and turns only where two lanes cross or meet at right
# angles. A wire that changes deck ends in its cable slot on both pages; SlotWires() lists each one
# once, and both pages draw and tabulate it from there. A lane is drawn as wide as its wires need:
# DeckSheet() widens each crowded duct or channel on paper and narrows the rest, so the parts keep
# their order and their places relative to each other but not their exact distances; sheet 3 gives
# those.
# The parts follow the owner's decisions of 2026-10-15: the Pi sits at the operator panel on the 5 V
# PSU, the Mega runs on the Pi's USB, the tower runs on 24 V through SSRs in the box, and the ODrive
# sits in the spin coater's base. The screen takes 12 V from a DC-DC on F1-3 (ADR-0020, issue #220).
# Sheet 1 carries the same.

WirePitch = 0.5                    # paper mm between two tracks of a lane
WireMargin = 0.45                  # paper mm from a lane's edge to its first track
WireGap = 0.8                      # paper mm between two runs on one track
DeckGap = 0.15                     # paper mm of white two parallel wires on adjacent tracks must keep
DeckDotR = (WirePitch - DeckGap) / 2   # a wire-end dot: two on adjacent tracks keep DeckGap apart
TurnCost = 25.0                    # paper mm a turn costs when a path is chosen
DeckPaper = (20.0, 30.0, 228.0, 162.0)   # the plan's paper box: x, y, width, height


class DeckMap:
    """Deck (x, y) in mm to paper mm, seen from above with the front at the left: x runs right and
    y runs down, so the left wall is at the top. Each axis is piecewise linear; a band (lo, hi, k)
    is drawn k times denser than the rest of its axis. With no bands the map is a uniform scale."""

    def __init__(self, bandsX=(), bandsY=()):
        x0, y0, w, h = DeckPaper
        self.Ax = self.Axis(BoxD, w, bandsX, x0)
        self.Ay = self.Axis(BoxW, h, bandsY, y0)

    @staticmethod
    def Axis(span, width, bands, off):
        cuts = sorted(set([0.0, span] + [min(max(v, 0.0), span) for a, b, _ in bands for v in (a, b)]))
        dens = []
        for a, b in zip(cuts, cuts[1:]):
            ks = [k for lo, hi, k in bands if lo <= a + 1e-9 and b <= hi + 1e-9]
            dens.append((a, b, max(ks) if ks else 1.0))
        s = width / sum((b - a) * k for a, b, k in dens)
        pts = [(0.0, off)]
        for a, b, k in dens:
            pts.append((b, pts[-1][1] + (b - a) * k * s))
        return pts

    @staticmethod
    def At(pts, v):
        for (a, pa), (b, pb) in zip(pts, pts[1:]):
            if v <= b + 1e-9 or b == pts[-1][0]:
                return pa + (v - a) * (pb - pa) / (b - a)
        return pts[-1][1]

    def X(self, x):
        return self.At(self.Ax, x)

    def Y(self, y):
        return self.At(self.Ay, y)

    def R(self, box):
        x0, y0, x1, y1 = box
        return (self.X(x0), self.Y(y0), self.X(x1), self.Y(y1))


class Lane:
    """A routing lane on paper: a duct, or a free channel between parts. Its tracks run along its
    axis, 'x' (left to right on paper) or 'y' (top to bottom)."""

    def __init__(self, name, rect, axis, real):
        self.Name, self.Rect, self.Axis, self.Real = name, rect, axis, real
        x0, y0, x1, y1 = rect
        self.Across = (y0, y1) if axis == "x" else (x0, x1)
        self.Along = (x0, x1) if axis == "x" else (y0, y1)
        n = int((self.Across[1] - self.Across[0] - 2 * WireMargin) / WirePitch + 1e-9) + 1
        self.Cap = max(n, 1)
        self.At = [self.Across[0] + WireMargin + i * WirePitch for i in range(self.Cap)]
        self.Used = [[] for _ in range(self.Cap)]

    def Track(self, i):
        while i >= len(self.At):
            self.At.append(self.At[-1] + WirePitch)
            self.Used.append([])
        return self.At[i]


class DeckWiring:
    """One deck of sheet 2: its lanes, its parts and their terminals, its wires, and the router."""

    def __init__(self, sh, deck, dmap):
        self.Sh, self.Deck, self.M = sh, deck, dmap
        self.Lanes, self.Ends, self.Parts, self.Wires, self.Exits = {}, {}, {}, [], {}
        self.Dots, self.Drawn = [], []
        self.Mains = ()            # lanes inside the 110 VAC compartment
        self.Labels = {}           # terminal block: (slice labels, bridges), for sheet 2C

    # ---- geometry
    def AddLane(self, name, box, axis):
        self.Lanes[name] = Lane(name, self.M.R(box), axis, box)

    def Part(self, key, box, lines=(), size=1.5, rot=0, dashed=False, fill="#fff", at=None):
        """A part's footprint, with its name lines centred in it (or at=(fx, fy), fractions of its box)."""
        sh = self.Sh
        r = self.M.R(box)
        self.Parts[key] = r
        dash = ' stroke-dasharray="1.2 .7"' if dashed else ""
        sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="#000" stroke-width=".25"%s/>'
               % (Fmt(r[0]), Fmt(r[1]), Fmt(r[2] - r[0]), Fmt(r[3] - r[1]), fill, dash))
        if lines:
            fx, fy = at or (0.5, 0.5)
            cx, cy = r[0] + (r[2] - r[0]) * fx, r[1] + (r[3] - r[1]) * fy
            lead = size * 1.2
            for i, s2 in enumerate(lines):
                off = (i - (len(lines) - 1) / 2) * lead
                sz = size if i == 0 else size * 0.78
                if rot:
                    sh.Text(cx + off + sz * 0.35, cy, s2, size=sz, anchor="middle", rot=rot,
                            weight="bold" if i == 0 else "normal")
                else:
                    sh.Text(cx, cy + off + sz * 0.35, s2, size=sz, anchor="middle",
                            weight="bold" if i == 0 else "normal")
        return r

    def InLane(self, name, lane, x=None, y=None):
        """An end inside a lane: a cable slot, the shield bar, or a grommet at the lane's end."""
        L = self.Lanes[lane]
        self.Ends[name] = ("i", self.M.X(x) if L.Axis == "x" else self.M.Y(y), lane)

    def Face(self, key, face, lane, names, labels=None, pad=0.1, size=1.0):
        """Terminals spread along one face ('x0', 'x1', 'y0' or 'y1' in deck terms) of part key,
        wired into lane; labels default to the names, and an empty label draws the terminal alone."""
        x0, y0, x1, y1 = self.Parts[key]
        lo, hi = (x0, x1) if face[0] == "y" else (y0, y1)
        n = len(names)
        labels = names if labels is None else labels
        for i, (nm, lab) in enumerate(zip(names, labels)):
            u = lo + (hi - lo) * (pad + (1 - 2 * pad) * (i + 0.5) / n)
            p = {"y0": (u, y0), "y1": (u, y1), "x0": (x0, u), "x1": (x1, u)}[face]
            self.Ends["%s.%s" % (key, nm)] = ("t", p[0], p[1], lane)
            self.TermMark(p, face, lab, size)

    def TermMark(self, p, face, lab, size=1.0):
        sh, s = self.Sh, 0.6
        x, y = p
        bx = {"y0": (x - s / 2, y), "y1": (x - s / 2, y - s), "x0": (x, y - s / 2), "x1": (x - s, y - s / 2)}[face]
        sh.Rect(bx[0], bx[1], s, s, "symf")
        if not lab:
            return
        if face == "y0":
            sh.Text(x, y + s + size * 0.9, lab, size=size, anchor="middle")
        elif face == "y1":
            sh.Text(x, y - s - size * 0.25, lab, size=size, anchor="middle")
        elif face == "x0":
            sh.Text(x + s + 0.3, y + size * 0.35, lab, size=size)
        else:
            sh.Text(x - s - 0.3, y + size * 0.35, lab, size=size, anchor="end")

    def Block(self, key, box, labels, laneA, laneB, bridges=(), title=None, size=1.0, note=None):
        """Feed-through terminals over box, slices along x: slice n has clamp KEY.na on the y0 face
        (into laneA) and KEY.nb on the y1 face (into laneB); bridges join slices (i, j)."""
        sh = self.Sh
        x0, y0, x1, y1 = self.Part(key, box)
        self.Labels[key] = (labels, list(bridges))
        n = len(labels)
        w = (x1 - x0) / n
        for i, lab in enumerate(labels):
            xc = x0 + w * (i + 0.5)
            if i:
                sh.Wire([(x0 + w * i, y0), (x0 + w * i, y1)], "sym")
            self.Ends["%s.%da" % (key, i + 1)] = ("t", xc, y0, laneA)
            self.Ends["%s.%db" % (key, i + 1)] = ("t", xc, y1, laneB)
            self.TermMark((xc, y0), "y0", "", size)
            self.TermMark((xc, y1), "y1", "", size)
            ym = (y0 + y1) / 2
            if len(lab) > 2:
                sh.Text(xc + size * 0.36, ym, lab, size=size, anchor="middle", weight="bold", rot=-90)
            else:
                sh.Text(xc, ym + size * 0.35, lab, size=size, anchor="middle", weight="bold")
            if key != "X2":                        # X2 goes by its labels alone (X2Labels)
                sh.Text(xc, y0 + 2.1, str(i + 1), size=0.8, anchor="middle", fill="#555")
        for i, j in bridges:
            xa, xb = x0 + w * (i + 0.5), x0 + w * (j + 0.5)
            yb = y1 - 2.2
            sh.Wire([(xa, yb), (xb, yb)], "sym")
            for k in range(i, j + 1):
                sh.Dot(x0 + w * (k + 0.5), yb, r=0.28)
        if title:
            sh.Text((x0 + x1) / 2, (y0 + y1) / 2 + (y1 - y0) * 0.33, title, size=1.25, anchor="middle",
                    weight="bold", halo=True)
        if note:
            sh.Text((x0 + x1) / 2, (y0 + y1) / 2 - (y1 - y0) * 0.27, note, size=0.95, anchor="middle", halo=True)

    # ---- wires
    def W(self, cls, a, b, via=None, weight=1, dash=False, slot=None):
        """slot: the SlotWires() row of a wire that changes deck."""
        self.Wires.append(dict(cls=cls, a=a, b=b, via=via, weight=weight, dash=dash, slot=slot))

    def Exit(self, name, lane, wall, u0, u1):
        """A grommet, gland or inlet in a wall, reached from lane: its ends spread over u0 to u1 (deck
        mm along the wall). wall is 'left', 'right', 'front' or 'back'."""
        self.Exits[name] = dict(lane=lane, wall=wall, u=(u0, u1), wires=[])

    def Out(self, cls, a, exitName, weight=1, dash=False, slot=None):
        w = dict(cls=cls, a=a, b=None, via=None, weight=weight, dash=dash, slot=slot)
        self.Exits[exitName]["wires"].append(w)
        self.Wires.append(w)

    def Point(self, e):
        if e[0] == "t":
            return e[1], e[2]
        L = self.Lanes[e[2]]
        c = (L.Across[0] + L.Across[1]) / 2
        return (e[1], c) if L.Axis == "x" else (c, e[1])

    def PlaceExits(self):
        """Spread each exit's ends over its opening, in the order their wires arrive."""
        M = self.M
        for name, ex in self.Exits.items():
            wires, wall = ex["wires"], ex["wall"]
            alongX = wall in ("left", "right")
            wires.sort(key=lambda w: self.Point(self.Ends[w["a"]])[0 if alongX else 1])
            u0, u1 = ex["u"]
            p0, p1 = (M.X(u0), M.X(u1)) if alongX else (M.Y(u0), M.Y(u1))
            n = len(wires)
            # the stub from the wall must not run on the line of a terminal's stub or a slot end in the
            # same lane, or the two would read as joined: shift the whole spread off them
            near = [self.Point(e)[0 if alongX else 1] for e in self.Ends.values() if e[-1] == ex["lane"]]
            step = (p1 - p0) / n
            shift = min((k * WirePitch / 2 for k in range(-int(step / WirePitch), int(step / WirePitch) + 1)),
                        key=lambda s: (any(abs(p0 + step * (i + 0.5) + s - q) < WirePitch for i in range(n)
                                           for q in near), abs(s)))
            ex["pts"] = []
            for i, w in enumerate(wires):
                p = p0 + step * (i + 0.5) + shift
                pt = {"left": (p, M.Y(0.0)), "right": (p, M.Y(BoxW)), "front": (M.X(0.0), p),
                      "back": (M.X(BoxD), p)}[wall]
                key = "%s#%d" % (name, i)
                self.Ends[key] = ("t", pt[0], pt[1], ex["lane"])
                w["b"] = key
                ex["pts"].append((pt, w["cls"]))

    # ---- routing
    def Joint(self, a, b, tol=0.3):
        """Where lanes a and b cross or meet, or None: only lanes at right angles join."""
        A, B = self.Lanes[a], self.Lanes[b]
        if A.Axis == B.Axis:
            return None
        ax0, ay0, ax1, ay1 = A.Rect
        bx0, by0, bx1, by1 = B.Rect
        x0, x1 = max(ax0, bx0) - tol, min(ax1, bx1) + tol
        y0, y1 = max(ay0, by0) - tol, min(ay1, by1) + tol
        if x0 > x1 or y0 > y1:
            return None
        return ((x0 + x1) / 2, (y0 + y1) / 2)

    def Path(self, la, pa, lb, pb):
        """The lanes from la to lb with the least length plus TurnCost per turn."""
        best = [None]

        def Go(path, cost, pt):
            cur = path[-1]
            if cur == lb:
                total = cost + abs(pt[0] - pb[0]) + abs(pt[1] - pb[1])
                if best[0] is None or total < best[0][0]:
                    best[0] = (total, list(path))
                return
            if len(path) > 8:
                return
            for n in self.Lanes:
                if n in path:
                    continue
                j = self.Joint(cur, n)
                if j is None:
                    continue
                c = cost + abs(pt[0] - j[0]) + abs(pt[1] - j[1]) + TurnCost
                if best[0] is not None and c >= best[0][0]:
                    continue
                path.append(n)
                Go(path, c, j)
                path.pop()

        Go([la], 0.0, pa)
        if best[0] is None:
            raise ValueError("%s deck: no path from lane %s to lane %s" % (self.Deck, la, lb))
        return best[0][1]

    @staticmethod
    def Free(ivs, lo, hi):
        return all(hi + WireGap < a or lo - WireGap > b for a, b, _ in ivs)

    def Take(self, L, lo, hi, pref, weight, wire=None):
        """The first free track (weight tracks side by side) in the preferred order; past the lane's
        capacity it adds tracks beyond its far edge, which DeckSheet() then widens the lane to hold."""
        n = L.Cap
        if pref == "lo":
            order = list(range(n))
        elif pref == "hi":
            order = list(range(n - 1, -1, -1))
        else:
            order = sorted(range(n), key=lambda i: abs(i - (n - 1) / 2))
        for i in order + list(range(n, n + 400)):
            ks = list(range(i, i + weight)) if (pref != "hi" or i >= n) else list(range(i - weight + 1, i + 1))
            if min(ks) < 0:
                continue
            for k in ks:
                L.Track(k)
            if all(self.Free(L.Used[k], lo, hi) for k in ks):
                for k in ks:
                    L.Used[k].append((lo, hi, wire))
                return sum(L.At[k] for k in ks) / len(ks)
        raise RuntimeError("lane %s: no track" % L.Name)

    def Route(self):
        """Path and tracks for every wire. Returns {lane: (tracks it needs, tracks that fit)}."""
        self.PlaceExits()
        segs = {n: [] for n in self.Lanes}
        for w in self.Wires:
            ea, eb = self.Ends[w["a"]], self.Ends[w["b"]]
            w["path"] = w["via"] or self.Path(ea[-1], self.Point(ea), eb[-1], self.Point(eb))
            if w["path"][0] != ea[-1] or w["path"][-1] != eb[-1]:
                raise ValueError("%s to %s: via must start and end in the ends' lanes" % (w["a"], w["b"]))
            w["tracks"] = [None] * len(w["path"])
            for k, ln in enumerate(w["path"]):
                L = self.Lanes[ln]
                vals, sides = [], []
                for end in (0, 1):
                    if (k == 0) if end == 0 else (k == len(w["path"]) - 1):
                        e = ea if end == 0 else eb
                        if e[0] == "t":
                            along, across = (e[1], e[2]) if L.Axis == "x" else (e[2], e[1])
                            if not L.Along[0] - 1.0 <= along <= L.Along[1] + 1.0:
                                raise ValueError("%s deck: %s is off the end of lane %s"
                                                 % (self.Deck, w["a"] if end == 0 else w["b"], ln))
                            vals.append(along)
                            sides.append("lo" if across <= L.Across[0] + 1e-6 else
                                         "hi" if across >= L.Across[1] - 1e-6 else "mid")
                        else:
                            vals.append(e[1])
                            sides.append("mid")
                    else:
                        nb = self.Lanes[w["path"][k - 1] if end == 0 else w["path"][k + 1]]
                        if self.Joint(ln, nb.Name) is None:
                            raise ValueError("lanes %s and %s do not meet" % (ln, nb.Name))
                        vals += list(nb.Across)
                        mid = (L.Across[0] + L.Across[1]) / 2
                        sides.append("lo" if nb.Along[1] <= mid else "hi" if nb.Along[0] >= mid else "mid")
                pref = sides[0] if sides[0] == sides[1] else "mid"
                segs[ln].append((w, k, min(vals), max(vals), pref))
        for ln, lst in segs.items():
            L = self.Lanes[ln]
            lst.sort(key=lambda s: (s[0]["weight"] == 1, s[3] - s[2]))
            for w, k, lo, hi, pref in lst:
                w["tracks"][k] = self.Take(L, lo, hi, pref, w["weight"], w)
        return {n: (max([i + 1 for i, u in enumerate(L.Used) if u] or [0]), L.Cap) for n, L in self.Lanes.items()}

    def Draw(self):
        sh = self.Sh
        for w in sorted(self.Wires, key=lambda w: 0 if w["cls"] == "cb" else 1):
            ea, eb = self.Ends[w["a"]], self.Ends[w["b"]]
            t, path = w["tracks"], w["path"]
            pts = []
            L0 = self.Lanes[path[0]]
            if ea[0] == "t":
                pts.append((ea[1], ea[2]))
                pts.append((ea[1], t[0]) if L0.Axis == "x" else (t[0], ea[2]))
            else:
                pts.append((ea[1], t[0]) if L0.Axis == "x" else (t[0], ea[1]))
                self.Dots.append((pts[-1], w["cls"]))
            for k in range(1, len(path)):
                prev = self.Lanes[path[k - 1]]
                pts.append((t[k], t[k - 1]) if prev.Axis == "x" else (t[k - 1], t[k]))
            L1 = self.Lanes[path[-1]]
            if eb[0] == "t":
                pts.append((eb[1], t[-1]) if L1.Axis == "x" else (t[-1], eb[2]))
                pts.append((eb[1], eb[2]))
            else:
                pts.append((eb[1], t[-1]) if L1.Axis == "x" else (t[-1], eb[1]))
                self.Dots.append((pts[-1], w["cls"]))
            clean = [pts[0]]
            for q in pts[1:]:
                if abs(q[0] - clean[-1][0]) > 1e-6 or abs(q[1] - clean[-1][1]) > 1e-6:
                    clean.append(q)
            if len(clean) > 1:
                sh.Wire(clean, w["cls"], ' stroke-dasharray="1.1 .8"' if w["dash"] else "")
                self.Drawn.append((clean, w["cls"], w))
        for (x, y), cls in self.Dots:
            sh.Dot(x, y, cls, r=DeckDotR)


# ---- what is on each deck

def DeckBoxes(deck):
    """{label: box} of the labelled parts on a deck; a repeated label gets ' 2', ' 3' after it."""
    out, seen = {}, {}
    for s in DeckSolids():
        if s["deck"] != deck or s["kind"] not in ("part", "clamp") or not s["label"]:
            continue
        lab = s["label"]
        seen[lab] = seen.get(lab, 0) + 1
        out[lab if seen[lab] == 1 else "%s %d" % (lab, seen[lab])] = s["box"]
    return out


def DuctBox(deck, start):
    return [box for d, box, _, label, _ in Ducts() if d == deck and label.startswith(start)][0]


LowerExits = ("LF", "LB")         # the lower deck's grommets (issue #277)
SsrNames = ["SSR-UV", "SSR-valve", "tower R", "tower A", "tower G", "buzzer"]
TowerSsr = ["tower R", "tower A", "tower G", "buzzer"]
PiTowerGpio = [Gpio(u) for u in ("status tower red", "status tower amber", "status tower green", "buzzer")]


X2Labels = ["1", "2", "3", "Y", "Yb", "4", "5"]    # X2's clamps are named by these everywhere, never by their position
DoorCable = "door cable, 5 cores: X2 1, 2 to S2 NC1; 2, 3 to S3; 4, 5 to S2 NC3 (via LF)"


def SlotWires():
    """[(slot, class, lower end, upper end, what)] for every conductor that changes deck, each once; wires
    that share a "what" are one line of the slot table. An end in a slot or a grommet is named by it: the door cable passes slot 3 to the lower front grommet LF,
    the screen's 12 V slot 2 to LF, and J11 slot 2 to the lower back grommet LB (issue #277)."""
    out = []
    for ax in DriveAxes:
        n = FuseUse["FB2"].index(ax) + 1
        out.append((1, "ve", "FB2.%d" % n, "%s.+V" % ax, "F2-%d to driver %s +V" % (n, ax)))
    for ax in DriveAxes:
        bar, name = ("0V-P 2", "0V-P 2") if ax in ZpTwoAxes else ("0V-P", "0V-P 1")
        out.append((1, "zp", "%s.%s" % (bar, ax), "%s.0V" % ax, "%s to driver %s 0V" % (name, ax)))
    out += [(2, "ve", "KS.A1", "SSR-UV.OUT+", "F2-10, looped through KS A1, to SSR-UV +"),
            (2, "ve", "FB2.11", "SSR-valve.OUT+", "F2-11 to SSR-valve +"),
            (2, "va", "FB1.4", "tower R.OUT+", "F1-4 to the tower SSRs + (jumpered)"),
            (2, "zp", "0V-P 2.UV", "X6.2b", "0V-P 2 to X6 UV-"),
            (2, "zp", "0V-P 2.V", "X6.6b", "0V-P 2 to X6 V-"),
            (2, "zp", "0V-P 2.T", "X7.5b", "0V-P 2 to X7 C (tower common)"),
            (2, "lv", "servo PSU.OUT+", "X5.1b", "servo PSU +5.4 V to X5 V+"),
            (2, "zl", "servo PSU.OUT-", "X5.3b", "servo PSU 0 V to X5 0V"),
            (2, "pe", "GB1.%d" % BarTerm("GB1", "up"), "GB4.%d" % BarTerm("GB4", "down"),
             "ground bar GB1 to GB4: the decks' PE link"),
            (2, "va", "FB1.3", "12 V DC-DC.+Vin", "F1-3 to the 12 V DC-DC +Vin (screen supply)"),
            (2, "zp", "Star S.P12", "12 V DC-DC.-Vin", "12 V DC-DC -Vin to star S"),
            (2, "va", "FB1.%d" % FanFuse, "fan", "F1-%d to the outlet fan +" % FanFuse),
            (2, "zp", "0V-P 2.FN", "fan", "0V-P 2 to the outlet fan -"),
            (2, "lv", "LF", "12 V DC-DC.+Vo", "screen +12 V: the plug's pigtail, via the lower front grommet"),
            (2, "zl", "LF", "12 V DC-DC.-Vo", "screen 12 V return, isolated: the same pigtail"),
            (2, "sg", "LB", "MEGA.17", "J11: Mega 17 (RX2) from the ODrive's TX, pin 7, via the lower back grommet"),
            (2, "sg", "LB", "MEGA.16", "J11: Mega 16 (TX2) to the ODrive's RX, pin 8"),
            (2, "zs", "LB", "0V-S.9b", "J11: 0V-S to the ODrive's ISO GND, pin 10"),
            (2, "lv", "LB", "MEGA.5V", "J11: Mega 5 V to the ODrive's ISO VDD, pin 9"),
            (3, "va", "FB1.5", "X2.1b", "F1-5 to X2 1 (E-stop latch)"),
            (3, "ve", "K2.7", "X2.2b", "K2 7 to X2 2 (seal-in, node X)"),
            (3, "ve", "K2.11", "X2.3b", "K2 11 to X2 3 (reset path, node Z)"),
            (3, "ve", "K3.11", "X2.4a", "K3 11 to X2 Y (reset path)"),
            (3, "ve", "K3.7", "X2.4b", "K3 7 to X2 Y (seal-in)"),
            (3, "ve", "K2.A1", "X2.5a", "K2 A1 and K3 A1 to X2 Yb (coils)"),
            (3, "ve", "K3.A1", "X2.5b", "K2 A1 and K3 A1 to X2 Yb (coils)"),
            (3, "zp", "K2.A2", "X2.6b", "K2 A2 and K3 A2 to X2 4, in one twin ferrule"),
            (3, "zp", "K3.A2", "X2.6b", "K2 A2 and K3 A2 to X2 4, in one twin ferrule"),
            (3, "zp", "0V-P.K2", "X2.7b", "0V-P 1 to X2 5 (the coils' return)"),
            (3, "sg", "KS.14", "MEGA.43", "KS 14 to Mega 43 (motor bus sense)"),
            (3, "zs", "KS.11", "0V-S.1a", "KS 11 to 0V-S"),
            (3, "zs", "Star S.0VS", "0V-S.4a", "star S to 0V-S: the Mega's 0 V reference (ADR-0021)"),
            (3, "va", "LF", "X2.1a", DoorCable), (3, "ve", "LF", "X2.2a", DoorCable), (3, "ve", "LF", "X2.3a", DoorCable),
            (3, "zp", "LF", "X2.6a", DoorCable), (3, "zp", "LF", "X2.7a", DoorCable)]
    return out


# The E-stop chain's gauges (issue #570, ADR-0045), where they are not those of the wire class: the contactors' power
# contacts 1-2 on the 12 AWG trunk, their other contacts 16 AWG and coils 18 AWG (the terminals take 16 AWG or thicker and
# 18 to 14 AWG, S22EN, XII-2026, p. 9), the 0 V trunk 10 AWG (ADR-0019's 60 C column: 30 A for F3-1's 20 A and F3-2's 10 A),
# and 20 AWG for every other wire through slot 3. The drivers' 24 V and 0 V through slot 1 are 14 AWG (sheet 2A's note).
ContactorAwg = {"1": 12, "2": 12, "5": 16, "6": 16, "7": 16, "8": 16, "11": 16, "12": 16, "A1": 18, "A2": 18}
ZpTrunk = [("PSU.V-a", "Star S.IN"), ("Star S.0VP", "0V-P.IN"), ("0V-P.LK", "0V-P 2.IN")]
AwgOD = {10: 4.2, 12: 3.3, 14: 2.8, 16: 2.4, 18: 2.1, 20: 1.9}    # outside: 10 to 14 THHN, the rest UL 1007: ASSUMED


def ChainAwg(a, b, slot=None):
    """The gauge of a wire from a to b where it is set above, or None: its class decides then (WireOD)."""
    for e in (a, b):
        key, _, term = (e or "").partition(".")
        if key in ("K2", "K3"):
            return ContactorAwg[term]
        if key == "KS":
            return 20
    if (a, b) in ZpTrunk or (b, a) in ZpTrunk:
        return 10
    return {1: 14, 3: 20}.get(slot)


def WireDia(cls, a, b, slot=None):
    """A wire's outside diameter, mm."""
    awg = ChainAwg(a, b, slot)
    return AwgOD[awg] if awg else WireOD[cls]


def DrawnDia(w):
    """WireDia() of a wire as a deck draws it, its slot followed to the far end."""
    return WireDia(w["cls"], w["slot"][2], w["slot"][3], w["slot"][0]) if w["slot"] else WireDia(w["cls"], w["a"], w["b"])


def LowerWiring(d):
    B = DeckBoxes("lower")
    In, Out = Frame + RingClear, BoxD - Frame - RingClear
    low = DuctBox("lower", "duct 1/2 x 1 in: 24 V")
    mains = DuctBox("lower", "duct 1/2 x 1 in: mains")
    lo = LowerRails()
    r24, sp, k2, k1 = lo["24 V"], B["servo PSU"], B["K2"], B["K1"]
    r24a0, r24a1 = r24["a0"], r24["a1"]   # the rail as cut (issue #395): 47.9 mm longer at the back than its parts
    # The floor behind the 24 V rail as cut holds ground bar GB1 at its back edge (issue #571): the channel between the
    # rail's end and the bar's wires goes up to slots 2 and 1. GB2 stands in the 110 VAC compartment, at its front edge,
    # and its wires reach it along the strip in front of it
    gb1, gb2 = BarBox("GB1"), BarBox("GB2")
    chan = (r24a1, gb1[0] - 1.5)
    if chan[1] - chan[0] < BackChanMin:
        raise ValueError("lower deck: the channel between the 24 V rail and ground bar GB1 is %s wide, %s wanted"
                         % (Mm(chan[1] - chan[0]), Mm(BackChanMin)))
    past = CableSlots[0][1] - 4.0
    s1, s2, s3 = CableSlots
    u = dict((k, uu) for _, uu, _, k in CableEntries)
    # lanes: the duct between the fuse rail and the 24 V row runs on (free) to the back ring; free
    # channels in front of the 24 V row, along its top, in the channel at its end and across it at slots 2 and 1, and
    # the strip in front of GB2 for its PE wires; the mains duct, and the strips each side of the 110 V rail
    d.AddLane("duct", (In, low[1], BoxD - Frame, low[3]), "x")
    d.AddLane("front", (In, low[3], r24a0, MainsZoneY), "y")
    d.AddLane("slot 3", (In, s3[1], r24a0, s3[3]), "x")
    d.AddLane("top", (In, k2[3], r24a1, SupplyEdge), "x")
    d.AddLane("channel", (chan[0], low[3], chan[1], MainsZoneY), "y")
    d.AddLane("slot 1", (r24a1, past, chan[1], k2[3]), "x")
    d.AddLane("slot 2", (r24a1, s2[1], chan[1], s2[3]), "x")
    d.AddLane("PE strip", (mains[0], MainsZoneY, gb2[2], gb2[1]), "x")
    d.AddLane("mains duct", (mains[0], k2[3], mains[2], mains[3]), "y")
    d.AddLane("mains front", (mains[2], gb2[3], Out, k1[1]), "x")
    d.AddLane("mains back", (mains[2], k1[3], Out, MainsY1), "x")
    d.AddLane("back", (Out, MainsY0, BoxD, MainsY1), "y")
    # issue #277: the operator panel's feeds leave by the lower front grommet, from the channel in front of the 24 V
    # row; the ODrive's feed and J11 by the lower back one, at the back end of the lower duct
    d.AddLane("LB", (BoxD - Frame - RingClear, u["LB"] - GrommetHole / 2, BoxD, u["LB"] + GrommetHole / 2), "y")
    # issue #336: the sensor hub's own lane, between the hub and the lower duct's line, to LB; and a link down the gap
    # between the fuse rail and the hub's rail to the lower duct, for the hub's USB to LF
    hub, hubRail = B["sensor hub"], lo["sensor hub"]
    d.AddLane("hub", (lo["fuses"]["a1"], hub[3], BoxD - Frame, low[1]), "x")
    d.AddLane("hub link", (B["FB1"][2], hub[3], hubRail["a0"], low[3]), "y")
    d.Mains = ("mains front", "mains back", "back")
    d.InLane("S1", "slot 1", x=(s1[0] + s1[2]) / 2)
    d.InLane("S2", "slot 2", x=(s2[0] + s2[2]) / 2)
    d.InLane("S3", "slot 3", x=(s3[0] + s3[2]) / 2)
    d.Exit("LF", "front", "front", u["LF"] - 21.0, u["LF"] + 21.0)
    d.Exit("LB", "LB", "back", u["LB"] + LbOdriveSpan[0], u["LB"] + LbOdriveSpan[1])
    d.Exit("LB-h", "LB", "back", u["LB"] + LbHubSpan[0], u["LB"] + LbHubSpan[1])
    tabs = [(s[1] + s[4]) / 2 for n, s in InletSolids(False) if n in ("tab 1", "tab 2")]
    d.Exit("inlet", "back", "back", min(tabs) - 12.0, max(tabs))
    d.Exit("gland", "back", "back", DoorGland[0] - 6.0, DoorGland[0] + 6.0)
    # the supply fans' one pair of leads: from the front channel over the bottom ring's front and right rails, under the mid ring and
    # past the cover's front right corner, to the fans between the two right rails, where both fans' own leads join it (issue #571)
    fanX = LowFansAt()[0][0]
    d.AddLane("fan front", (3.0, LowFanLead - 6.0, r24a0, LowFanLead + 6.0), "x")
    d.AddLane("front wall", (3.0, LowFanLead - 6.0, Frame - 2.0, BoxW - 3.0), "y")
    d.AddLane("right wall", (3.0, BoxW - Frame + 2.0, fanX + 8.0, BoxW - 3.0), "x")
    d.Exit("supply fans", "right wall", "right", fanX - 8.0, fanX + 8.0)

    # parts and terminals
    out12 = [str(i + 1) for i in range(12)]
    d.Part("FB2", B["FB2"], ["FB2  12-way", "+24 V cut by the E-stop (K2, K3)"], size=1.7, at=(0.5, 0.42))
    d.Face("FB2", "y1", "duct", out12 + ["IN"], [""] * 12 + ["IN"])
    d.Part("FB1", B["FB1"], ["FB1  12-way", "+24 V always on"], size=1.7, at=(0.5, 0.42))
    d.Face("FB1", "y1", "duct", ["IN"] + out12, ["IN"] + [""] * 12)
    # K2 and K3 stand with the edge of their rail clip toward the supply's cover (issue #570, ADR-0045; S22EN, p. 5)
    for key in ("K2", "K3"):
        d.Part(key, B[key], [key, "Finder 22.64", "24 V coil;", "clip edge to", "the supply"], size=1.4)
        d.Face(key, "y0", "duct", ["1", "11", "A1", "5", "7"])
        d.Face(key, "y1", "top", ["2", "12", "A2", "6", "8"])
    d.Part("KS", B["KS"], ["KS"], size=1.0, rot=-90)
    # its contact terminals are at one end and its coil's at the other (S38EN, p. 1): the contact's end faces the duct
    d.Face("KS", "y0", "duct", ["11", "14"], size=0.8, pad=0.0)
    d.Face("KS", "y1", "top", ["A1", "A2"], size=0.8, pad=0.0)
    d.Part("F3", B["F3"], ["F3", "RT18-32", "3-pole"], size=1.4, dashed=True)
    d.Face("F3", "y0", "duct", ["out1", "out2", "out3"], ["1", "2", "3"])
    d.Face("F3", "y1", "top", ["in1", "in2", "in3"], ["1", "2", "3"])
    d.Part("Star S", B["Star S"], ["Star S", "uxcell"], size=1.35, rot=-90)
    d.Face("Star S", "y0", "duct", ["0VP", "P5", "SP", "P12", "0VS"], ["", "", "", "", ""])
    d.Face("Star S", "y1", "top", ["IN", "PE"], ["in", ""])
    d.Part("0V-P", B["0V-P"], ["0V-P 1", "linked to 0V-P 2"], size=1.35, rot=-90)
    d.Face("0V-P", "y0", "duct", ["IN", "K2", "LK"], ["in", "", ""])
    zp1 = [ax for ax in DriveAxes if ax not in ZpTwoAxes]
    d.Face("0V-P", "y1", "top", zp1, [""] * len(zp1))
    d.Part("0V-P 2", B["0V-P 2"], ["0V-P 2"], size=1.35, rot=-90)
    d.Face("0V-P 2", "y0", "duct", ["IN", "OD", "FL"], ["in", "", ""])     # FL by the duct: the top lane is full (SupplyLane())
    zp2 = ["KS", "UV", "V", "T", "FN"] + [ax for ax in DriveAxes if ax in ZpTwoAxes]
    d.Face("0V-P 2", "y1", "top", zp2, [""] * len(zp2))
    d.Part("servo PSU", sp, ["Servo PSU", "DDR-30G-5", "5.4 V"], size=1.3)
    d.Face("servo PSU", "y0", "duct", ["IN+", "IN-", "OUT+", "OUT-"], ["+24", "0V", "+5.4V", "0V"])
    d.Part("5 V PSU", B["5 V PSU"], ["5 V PSU", "DDR-30G-5", "for the Pi"], size=1.3, at=(0.5, 0.6))
    d.Face("5 V PSU", "y0", "duct", ["IN+", "IN-", "OUT+", "OUT-"], ["+24", "0V", "+5V", "0V"])
    d.Part("PSU", B["24 V supply"], ["24 V supply: bare board", "under its printed cover (#581),", SupplyText() + ";",
                                     "terminals toward the mains duct"], size=1.7, dashed=bool(Psu.Assumed()))
    d.Face("PSU", "x1", "mains duct", ["V+a", "V+b", "V-a", "V-b", "FG", "N", "L", "HS"],
           ["+V", "+V", "-V", "-V", "FG", "N", "L", "sink"])
    d.Part("K1", k1, ["K1", "HC1-63", "coil 110 VAC"], size=1.5)
    d.Face("K1", "y0", "mains front", ["1", "3", "A2"])
    d.Face("K1", "y1", "mains back", ["2", "4", "A1"])
    d.Part("F0", B["F0"], ["F0", "1 A T"], size=1.3, dashed=True, rot=-90)
    d.Face("F0", "y0", "mains front", ["in"], [""])
    d.Face("F0", "y1", "mains back", ["out"], [""])
    d.Block("PE", B["PE"], ["PE", "PE", "PE", "PE"], "mains front", "mains back", title="PE")
    d.Block("X1", B["X1"], ["1", "2", "3"], "mains front", "mains back", title="X1", note="door 110 V")
    d.Block("X0", B["X0"], ["L", "L", "N", "N", "PE"], "mains front", "mains back", bridges=[(0, 1), (2, 3)],
            title="X0", note="mains in")
    ways = [str(i + 1) for i in range(BarTerms)]
    for key, face, lane in (("GB1", "x0", "channel"), ("GB2", "y0", "PE strip")):
        d.Part(key, B[key], [key], size=1.2, rot=0 if GroundBars[key][3] else -90, dashed=True)
        d.Face(key, face, lane, ways, ways, size=0.8, pad=0.04)
    sens = ["S%d" % (i + 1) for i in range(HubCables)]
    d.Part("hub", hub, ["sensor hub", "DIN carrier", "(ADR-0027)"], size=1.3, dashed=not PartSize["Hub"][3])
    d.Face("hub", "y1", "hub", sens + ["USB"], [s[1:] for s in sens] + ["USB"])
    drains = ["D%d" % (i + 1) for i in range((HubCables + 1) // 2)]
    d.Part("PE-H", B["PE-H"], [], dashed=True)
    d.Face("PE-H", "y1", "hub", drains, [""] * len(drains))

    # 110 VAC
    W = d.W
    W("ac", "X0.1a", "K1.1")
    W("ac", "X0.3a", "K1.3")
    W("ac", "X0.2a", "F0.in")
    W("ac", "F0.out", "X1.1b")
    W("ac", "X1.2b", "K1.A1")
    W("ac", "X0.4b", "X1.3b")
    W("ac", "X0.4a", "K1.A2")
    W("ac", "K1.2", "PSU.L")
    W("ac", "K1.4", "PSU.N")
    d.Out("ac", "X0.1b", "inlet")
    d.Out("ac", "X0.3b", "inlet")
    d.Out("pe", "X0.5b", "inlet")
    for i in range(3):
        d.Out("ac", "X1.%da" % (i + 1), "gland")
    d.Out("pe", "PE.3a", "gland")
    W("pe", "X0.5a", "PE.1a")
    W("pe", "PSU.FG", "PE.2b")
    W("pe", "PSU.HS", "PE.1b")            # the board's added heatsink, its own earth wire (issue #581)
    W("pe", "PE.4a", "GB2.%d" % BarTerm("GB2", "pebar"))
    W("pe", "Star S.PE", "GB2.%d" % BarTerm("GB2", "star"))
    W("pe", "GB1.%d" % BarTerm("GB1", "bars"), "GB2.%d" % BarTerm("GB2", "bars"))
    # 24 V, the two E-stop contactors (issue #570, ADR-0045: one pole of each cuts the bus, their mirror contacts 11-12 and
    # their holding contacts 7-8 in series), the bus sense relay KS, the star and the 0 V buses
    W("va", "PSU.V+a", "F3.in2")
    W("va", "F3.out2", "FB1.IN")
    W("va", "PSU.V+b", "F3.in1")
    W("va", "F3.out1", "K2.1")
    W("va", "K2.2", "K3.2")
    W("ve", "K3.1", "FB2.IN")
    W("ve", "K2.12", "K3.12")
    W("ve", "K2.8", "K3.8")
    W("ve", "FB2.10", "KS.A1")
    W("zp", "KS.A2", "0V-P 2.KS")
    for a, b in ZpTrunk:
        W("zp", a, b)
    W("va", "FB1.2", "5 V PSU.IN+")
    W("zp", "5 V PSU.IN-", "Star S.P5")
    W("ve", "FB2.9", "servo PSU.IN+")
    W("zp", "servo PSU.IN-", "Star S.SP")
    W("zl", "servo PSU.OUT-", "servo PSU.IN-")   # isolated DDR-30G-5: the servos' 0 V meets 0 V here
    d.Out("ve", "FB2.8", "LB")
    d.Out("zp", "0V-P 2.OD", "LB")
    d.Out("va", "FB1.%d" % LowFanFuse, "supply fans")
    d.Out("zp", "0V-P 2.FL", "supply fans")
    d.Out("lv", "5 V PSU.OUT+", "LF")
    d.Out("zl", "5 V PSU.OUT-", "LF")
    # the sensor hub (issue #336): its sensor cables in by LB on their own side of the hole, their drains to PE-H at
    # the box end only, its USB out by LF to the host
    for s in sens:
        d.Out("sgc", "hub." + s, "LB-h")
    for dr in drains:
        d.Out("pe", "PE-H." + dr, "LB-h")
    d.Out("sgc", "hub.USB", "LF")
    for row in SlotWires():
        slot, cls, a = row[:3]
        if a in LowerExits:
            d.Out(cls, "S%d" % slot, a, slot=row)
        else:
            W(cls, a, "S%d" % slot, slot=row)
    return d


def UpperWiring(d):
    B = DeckBoxes("upper")
    In = Frame + RingClear
    fd, sd, md = UpRows["field duct"], UpRows["signal duct"], UpRows["motor duct"]
    up = UpperRails()
    clamp = ShieldBarBox()
    back0, back1 = BackRunX - BackRunW / 2, BackRunX + BackRunW / 2
    feed = DuctBox("upper", "24 V feeds")
    ssrIn = DuctBox("upper", "SSR inputs")
    ssr = B["SSR-UV"]
    gb3, gb4 = BarBox("GB3"), BarBox("GB4")
    s1, s2, s3 = CableSlots
    u = dict((k, uu) for _, uu, _, k in CableEntries)
    # lanes: the ducts (the 24 V feed duct reaching down to slot 1, the motor duct, the back run reaching
    # the left wall); free channels in front of the logic rail (slot 3, the front grommet), along the left
    # wall (field cables), behind the SSRs (their outputs, slot 2), to and past the shield bar, along the
    # right wall, and behind the back run to the ground bar
    d.AddLane("front", (Frame + 1.0, 2.0, LogicRail0 - 0.5, sd[0]), "y")
    d.AddLane("left wall", (Frame + 1.0, 2.0, BoxD - Frame, FieldRail0 - 17.0), "x")
    d.AddLane("field duct", (LogicRail0 - 0.5, fd[0], back0, fd[1]), "x")
    d.AddLane("signal duct", (In, sd[0], DuctBox("upper", "duct 1/2 x 1 in: driver signals")[2], sd[1]), "x")
    d.AddLane("SSR inputs", ssrIn, "y")
    d.AddLane("SSR outputs", (ssr[2], fd[1], back0, s2[3]), "y")
    d.AddLane("slot 2", (s2[0] - 2.0, s2[1], back0, s2[3]), "x")
    # the 24 V feed duct's lane reaches up past slot 1 to slot 2's channel: the screen's 12 V pair runs in
    # the duct from the DC-DC's output toward slot 2 (issue #264)
    d.AddLane("feed duct", (feed[0], s2[3], feed[2], md[0]), "y")
    # the shield bar lies beside the motor duct's back end (issue #264), and each motor cable's drain wire crosses
    # from the duct to its own terminal on it. Since issue #277 the strip motors A and U stay in the duct to the
    # back run and ULM; the other six leave it in front of the bar for UR ("motor exit").
    d.AddLane("motor duct", (DrvX[0], md[0], back0, md[1]), "x")
    d.AddLane("drains", (clamp[0], md[1], clamp[2], clamp[1]), "x")
    d.AddLane("back run", (back0, 0.0, back1, md[1]), "y")
    d.AddLane("past bar", (clamp[2], md[1], back0, clamp[3]), "y")
    d.AddLane("right wall", (Frame + 1.0, clamp[3], back1, BoxW - 2.0), "x")
    d.AddLane("behind", (back1, In, gb4[0] - 1.5, BoxW - 2.0), "y")
    # issue #277: the six gantry and syringe block motor cables leave the motor duct in the free strip in front of
    # the shield bar for UR; the field cables run along the left wall past the field rail's end, cross the strip
    # motors' cables where those drop into ULM, and run behind the back run to UB
    d.AddLane("motor exit", (gb3[2] + 2.0, md[1], clamp[0] - 2.0, clamp[3]), "y")
    dc = B["12 V DC-DC"]
    d.InLane("S1", "feed duct", y=(s1[1] + s1[3]) / 2)
    d.InLane("S2", "slot 2", x=(s2[0] + s2[2]) / 2)
    d.InLane("S3", "front", y=(s3[1] + s3[3]) / 2)
    d.InLane("ULM", "back run", y=0.0)
    d.Exit("UL", "left wall", "left", u["UL"] - 21.0, u["UL"] + 21.0)
    d.Exit("UF", "front", "front", u["UF"] - 21.0, u["UF"] + 21.0)
    d.Exit("UR", "right wall", "right", u["UR"] - 21.0, u["UR"] + 21.0)
    d.Exit("UB", "behind", "back", u["UB"] - 21.0, u["UB"] + 21.0)
    d.Exit("fan", "right wall", "right", FanAt[0] - 8.0, FanAt[0] + 8.0)      # the outlet fan's leads, up the wall

    # field rail
    ng = len(GantryEndstops)
    blocks = [("X2", X2Labels, [(3, 4)], "E-stop"),
              ("X4", [p for _, p in GantryEndstops] + ["C"] * ng, [(ng, 2 * ng - 1)], "endstops"),
              ("X5", ["V+", "V+", "0V", "0V", "P0", "P1"], [(0, 1), (2, 3)], "servos"),
              ("X6", ["UV+", "UV-", "S5", "S5c", "V+", "V-"], [], "lid, valve"),
              ("X7", ["R", "A", "G", "Bz", "C"], [], "tower"),
              ("X8", ["L+", "L-", "0V", "A12"], [], "reserved")]
    for key, labels, bridges, note in blocks:
        d.Block(key, B[key], labels, "left wall", "field duct", bridges=bridges, title=key, note=note)
    # P-UL: the storage strip's beam cables on pluggable blocks, one per cable (issue #277), and the field rail's
    # USLKG 5, which takes their drains, beside it by UL
    d.Block("P-UL", B["P-UL"], [lab for _, lab, _, _ in PulPoles], "left wall", "field duct", title="P-UL",
            note="beams", size=0.9)
    pulDrains = ["D%d" % (i + 1) for i in range((len(PulCables) + 1) // 2)]
    d.Part("PE-UL", B["PE-UL"], [], dashed=True)
    d.Face("PE-UL", "y0", "left wall", pulDrains, [""] * len(pulDrains))
    # logic rail
    d.Part("MEGA", B["Mega 2560"], ["Arduino Mega 2560", "screw-terminal shield", "on a DIN carrier",
                                           "USB from the Pi"], size=1.6, at=(0.5, 0.47))
    top = [p for _, p in EndstopPins] + ["GND", "5V", "5", "6", "39", "43", "4", "42"]
    d.Face("MEGA", "y0", "field duct", top)
    d.Face("MEGA", "y1", "signal duct", ["g" + ax for ax in DriveAxes] + ["16", "17"],
           [""] * len(DriveAxes) + ["16 TX2", "17 RX2"], pad=0.04)
    for ax in DriveAxes:
        x, y = d.Ends["MEGA.g" + ax][1:3]
        d.Sh.Text(x + 0.4, y - 1.2, "%s: %s" % (ax, " ".join(DriverPins[ax])), size=0.95, anchor="start", rot=-90)
    d.Face("MEGA", "x0", "front", ["USB"])
    d.Block("0V-S", B["0V-S"], ["X", "Y1", "Y2", "Z", "A", "B", "C", "U", "J", "lk"], "field duct",
            "signal duct", bridges=[(0, 9)], title="0V-S")
    d.Block("0V-S2", B["0V-S2"], ["1", "2", "3", "lk"], "field duct", "signal duct", bridges=[(0, 3)], title="0V-S2")
    # SSR rail
    for name in SsrNames:
        d.Part(name, B[name], [name], size=1.05, at=(0.5, 0.55))
        d.Face(name, "x0", "SSR inputs", ["IN+", "IN-"], ["+", "-"], size=0.8, pad=0.05)
        d.Face(name, "x1", "SSR outputs", ["OUT+", "OUT-"], ["+", "-"], size=0.8, pad=0.05)
    # drivers and the shield bar
    for ax in RowAxes:
        d.Part(ax, B[ax], [ax, "TB6600", DriverAmps[ax]] + (["mask library"] if ax == "U" else []), size=2.0)
        d.Face(ax, "y0", "signal duct", ["SIG", "COM"], ["sig", "com"])
        d.Face(ax, "y1", "motor duct", ["+V", "0V", "M"], ["+V", "0V", "M"])
    d.Part("clamp", clamp, ["shield bar, EC2GB152: motor drain wires"], size=1.1, at=(0.5, 0.7), dashed=True)
    d.Face("clamp", "y0", "drains", DriveAxes, DriveAxes, size=0.8)
    d.Face("clamp", "y1", "right wall", ["PE"], [""])
    ways = [str(i + 1) for i in range(BarTerms)]
    for key, face, lane in (("GB3", "y1", "right wall"), ("GB4", "x0", "behind"), ("GB5", "x0", "behind")):
        d.Part(key, B[key], [key], size=1.2, rot=0 if GroundBars[key][3] else -90, dashed=True)
        d.Face(key, face, lane, ways, ways, size=0.8, pad=0.04)
    # the screen's 12 V DC-DC (ADR-0020): input toward slot 2, output toward the motor duct
    d.Part("12 V DC-DC", dc, ["12 V DC-DC", "DDR-60G-12", "screen, isolated"], size=1.4)
    d.Face("12 V DC-DC", "y0", "slot 2", ["+Vin", "-Vin"], ["+24", "0V"])
    d.Face("12 V DC-DC", "y1", "motor duct", ["+Vo", "-Vo"], ["+12V", "0V"])

    W = d.W
    for i, ax in enumerate(DriveAxes):
        W("sgc", "MEGA.g" + ax, ax + ".SIG")
        W("zs", ax + ".COM", "0V-S.%db" % (i + 1))
        W("pe", ax + ".M", "clamp." + ax)          # the cable's drain wire to the shield bar
        if ax in UlmAxes:
            W("cb", ax + ".M", "ULM", weight=2)
        else:
            d.Out("cb", ax + ".M", "UR", weight=2)
    for i, (ax, pin) in enumerate(GantryEndstops):
        W("sg", "MEGA." + pin, "X4.%db" % (i + 1))
    W("zs", "X4.%db" % (ng + 1), "0V-S.3a")
    # P-UL: only B1, on today's A endstop pin 15, and its cable's 0 V are drawn (the rest wait on the storage
    # firmware and F1-1)
    for i, (cable, lab, pin, c) in enumerate(PulPoles):
        if pin == "15":
            W("sg", "MEGA.15", "P-UL.%db" % (i + 1))
        elif pin == "0V":
            W("zs", "P-UL.%db" % (i + 1), "0V-S.5a")
        d.Out(c, "P-UL.%da" % (i + 1), "UL")
    for dr in pulDrains:
        d.Out("pe", "PE-UL." + dr, "UL")
    W("zs", "MEGA.GND", "0V-S.2a")
    W("sg", "MEGA.5", "X5.5b")
    W("sg", "MEGA.6", "X5.6b")
    W("sg", "MEGA.39", "X6.3b")
    W("zs", "X6.4b", "0V-S2.3a")
    W("sg", "MEGA.4", "SSR-UV.IN+")
    W("sg", "MEGA.42", "SSR-valve.IN+")
    W("zs", "SSR-UV.IN-", "0V-S2.1b")
    W("zs", "SSR-valve.IN-", "0V-S2.2b")
    W("zs", "0V-S2.4a", "0V-S.10a")
    W("ve", "SSR-UV.OUT-", "X6.1b")
    W("ve", "SSR-valve.OUT-", "X6.5b")
    for i, name in enumerate(TowerSsr):
        W("va", name + ".OUT-", "X7.%db" % (i + 1))
    for a, b in zip(TowerSsr, TowerSsr[1:]):
        W("va", a + ".OUT+", b + ".OUT+")
        W("sg", a + ".IN-", b + ".IN-")
    # cables to the Pi at the operator panel, through the front; J11 goes down slot 2 to LB (SlotWires())
    d.Out("sgc", "MEGA.USB", "UF")
    for name in TowerSsr:
        d.Out("sg", name + ".IN+", "UF")
    d.Out("sg", "tower R.IN-", "UF")
    # field cables
    fieldCls = {"X4": ["sg"] * 6 + ["zs"] * 6, "X5": ["lv", "lv", "zl", "zl", "sg", "sg"],
                "X6": ["ve", "zp", "sg", "zs", "ve", "zp"]}
    fieldCls["X4"] = ["sg"] * ng + ["zs"] * ng
    fieldCls["X7"] = ["va", "va", "va", "va", "zp"]
    for key, cls in fieldCls.items():
        for i, c in enumerate(cls):
            d.Out(c, "%s.%da" % (key, i + 1), "UB")
    W("pe", "clamp.PE", "GB5.%d" % BarTerm("GB5", "shield"))
    d.Out("pe", "GB3.%d" % BarTerm("GB3", "trunk"), "UR")
    W("pe", "GB3.%d" % BarTerm("GB3", "bars"), "GB4.%d" % BarTerm("GB4", "bars"))
    W("pe", "GB4.%d" % BarTerm("GB4", "bars"), "GB5.%d" % BarTerm("GB5", "bars"))
    for row in SlotWires():
        slot, cls, _, b, _ = row
        if b == "fan":
            d.Out(cls, "S%d" % slot, "fan", slot=row)
        else:
            W(cls, "S%d" % slot, b, slot=row)
    return d


# ---- the page

# Stroke widths of the wire classes on sheets 2A and 2B, paper mm (sheet 1 and the line work of sheets 3 to 5
# keep the wider ones in Css). Tracks lie WirePitch apart, so two parallel wires keep a white gap of WirePitch
# less the mean of their widths. A gap under DeckGap, under two dots of a 300 dpi printer, closes up on paper.
# ac, the widest, is therefore at most WirePitch - DeckGap = 0.35; 0.33 also holds the 0.15 at the 0.48 that
# two grommet ends can come to. Every class is the width it had on these sheets (ac 0.4, sgc 0.36, zp 0.34,
# va and ve 0.32, lv 0.3, zs and pe 0.28, zl 0.24, sg 0.17, cb 0.75) times 0.825, so mains, 0 V, 24 V, signals
# and PE still differ in weight as well as in color. cb is a cable of two or three tracks.
DeckWire = {"ac": 0.33, "sgc": 0.30, "zp": 0.28, "va": 0.26, "ve": 0.26, "lv": 0.25, "zs": 0.23, "pe": 0.23,
            "mo": 0.25, "zl": 0.20, "sg": 0.14, "cb": 0.62}
DeckPeDash = "1.2 .4 .3 .4"        # Css's PE dash (2.4 .7 .5 .7) scaled by 0.23 / 0.45, its gaps kept at 0.4
# Sheet 2's four SVGs sit inline on one page when the PDF is made, and an inline <style> applies to the whole
# page, so the last sheet's Css would win over an override of equal specificity. The rules below are scoped
# to svg.deck, which only 2A and 2B carry, and outrank the plain classes whatever the order.
DeckCss = ("".join("svg.deck .%s{stroke-width:%s}" % (c, Fmt(w)) for c, w in DeckWire.items())
           + "svg.deck .pe{stroke-dasharray:%s}" % DeckPeDash)


def DeckWidthCheck():
    """Raise unless two single tracks, and a two-track cable beside a single track, keep DeckGap apart."""
    for a, wa in DeckWire.items():
        for b, wb in DeckWire.items():
            if "cb" not in (a, b) and WirePitch - (wa + wb) / 2 < DeckGap - 1e-9:
                raise ValueError("wire classes %s and %s on adjacent tracks keep %.3f mm, under %.2f"
                                 % (a, b, WirePitch - (wa + wb) / 2, DeckGap))
        if a != "cb" and 1.5 * WirePitch - (DeckWire["cb"] + wa) / 2 < DeckGap - 1e-9:
            raise ValueError("a cable beside a %s wire keeps %.3f mm, under %.2f"
                             % (a, 1.5 * WirePitch - (DeckWire["cb"] + wa) / 2, DeckGap))


def DeckFrame(d):
    """The deck's frame, plate or ring, rails, ducts, slots, PE stud, 110 VAC compartment, walls."""
    sh, M = d.Sh, d.M
    F = Frame

    def Rect(box, fill, stroke=0.25, cls=None):
        x0, y0, x1, y1 = M.R(box)
        if cls:
            sh.Rect(x0, y0, x1 - x0, y1 - y0, cls)
            return
        sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="#000" stroke-width="%s"/>'
               % (Fmt(x0), Fmt(y0), Fmt(x1 - x0), Fmt(y1 - y0), fill, Fmt(stroke)))

    Rect((0, 0, BoxD, BoxW), "#fff", 0.35)
    if d.Deck == "lower":
        for box in ((0, 0, BoxD, F), (0, BoxW - F, BoxD, BoxW), (0, F, F, BoxW - F), (BoxD - F, F, BoxD, BoxW - F)):
            Rect(box, ZoneFill["frame"], 0.15)
    else:
        x0, y0, x1, y1 = M.R((F, F, BoxD - F, BoxW - F))
        sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#000" stroke-width=".2" '
               'stroke-dasharray="1.2 .7"/>' % (Fmt(x0), Fmt(y0), Fmt(x1 - x0), Fmt(y1 - y0)))
    for x, y in PostCentres:
        Rect((x - F / 2, y - F / 2, x + F / 2, y + F / 2), PostFill, 0.25)
    for s in DeckSolids():
        if s["deck"] == d.Deck and s["kind"] == "rail":
            Rect(s["box"], None, cls="rail")
    for s in DeckSolids():
        if s["deck"] == d.Deck and s["kind"] == "duct":
            Rect(s["box"], None, cls="duct")
    # cable slots: holes in the upper plate; on the lower deck they are overhead
    for i, (a0, b0, a1, b1) in enumerate(CableSlots):
        x0, y0, x1, y1 = M.R((a0, b0, a1, b1))
        r = min(x1 - x0, y1 - y0) / 2
        sh.Add('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="none" stroke="%s" stroke-width=".35"%s/>'
               % (Fmt(x0), Fmt(y0), Fmt(x1 - x0), Fmt(y1 - y0), Fmt(r), TolOrange,
                  ' stroke-dasharray="1 .6"' if d.Deck == "lower" else ""))
        lx, ly = (x1 + 0.8, y0 + 1.6) if i != 2 else (x0 + 0.4, y1 + 1.8)
        sh.Text(lx, ly, "slot %d" % (i + 1), size=1.2, weight="bold", fill=TolRed, halo=True)
    px, py = PeStud["base" if d.Deck == "lower" else "upper"]
    sh.Circle(M.X(px), M.Y(py), 0.9, "symf")
    sh.Text(M.X(px) + 1.2, M.Y(py) - 0.9, "PE stud", size=1.0, halo=True)
    if d.Deck == "lower":
        zx, zy = M.X(MainsZoneX), M.Y(MainsZoneY)
        sh.Wire([(zx, M.Y(BoxW - F)), (zx, zy), (M.X(BoxD - F), zy)], "ac", ' stroke-dasharray="2 1"')
        sh.Text(zx + 1.0, zy + 2.4, "110 VAC compartment: no wall (ADR-0013); mains parts 10 mm inside this line,"
                " low voltage outside it", size=1.15, fill=TolRed, weight="bold", halo=True)
    # walls
    x0, y0, x1, y1 = M.R((0, 0, BoxD, BoxW))
    sh.Text(x0 + 1.0, y0 - 1.2, "LEFT WALL", size=1.4, weight="bold", halo=True)
    sh.Text(x0 + 1.0, y1 + 2.6, "RIGHT WALL", size=1.4, weight="bold", halo=True)
    sh.Text(x0 - 1.2, (y0 + y1) / 2, "FRONT", size=1.4, anchor="middle", weight="bold", rot=-90)
    sh.Text(x1 + 2.4, (y0 + y1) / 2, "BACK", size=1.4, anchor="middle", weight="bold", rot=-90)


def DeckExits(d, notes):
    """The grommets, inlet and gland on the walls, with what leaves through each."""
    sh, M = d.Sh, d.M
    r = GrommetHole / 2
    marks = []
    for panel, u, what, key in CableEntries:
        wall, z0 = PanelWall[panel]
        if ("lower" if IsLower(panel) else "upper") == d.Deck:
            marks.append((key, wall, u - r, u + r))
    if d.Deck == "lower":
        marks += [("inlet", "back", MainsCuts[InletName][0][0] - MainsCuts[InletName][1][1] / 2,
                   MainsCuts[InletName][0][0] + MainsCuts[InletName][1][1] / 2),
                  ("gland", "back", DoorGland[0] - DoorGland[1] / 2, DoorGland[0] + DoorGland[1] / 2),
                  ("supply fans", "right") + LowFanSpan()]
    else:
        marks.append(("fan", "right", FanAt[0] - FanHole / 2, FanAt[0] + FanHole / 2))
    for key, wall, a, b in marks:
        if wall in ("left", "right"):
            y = M.Y(0.0) - 0.9 if wall == "left" else M.Y(BoxW)
            sh.FillRect(M.X(a), y, M.X(b) - M.X(a), 0.9, "#000")
        else:
            x = M.X(0.0) - 0.9 if wall == "front" else M.X(BoxD)
            sh.FillRect(x, M.Y(a), 0.9, M.Y(b) - M.Y(a), "#000")
        lines = notes[key]
        bold = ["bold"] + ["normal"] * (len(lines) - 1)
        if wall == "left":
            for i, s2 in enumerate(lines):
                sh.Text(M.X(b) + 1.0, M.Y(0.0) - 2.3 - (len(lines) - 1 - i) * 1.5, s2, size=1.15, weight=bold[i],
                        halo=True)
        elif wall == "right":
            for i, s2 in enumerate(lines):
                sh.Text(M.X(b) + 1.0, M.Y(BoxW) + 2.3 + i * 1.5, s2, size=1.15, weight=bold[i], halo=True)
        elif wall == "front":
            for i, s2 in enumerate(lines):
                sh.Text(M.X(0.0) - 2.6 - (len(lines) - 1 - i) * 1.5, (M.Y(a) + M.Y(b)) / 2, s2, size=1.15,
                        anchor="middle", rot=-90, weight=bold[i])
        else:
            for i, s2 in enumerate(lines):
                sh.Text(M.X(BoxD) + 2.0 + i * 1.5, (M.Y(a) + M.Y(b)) / 2, s2, size=1.1, anchor="middle", rot=-90,
                        weight=bold[i])


def WireLegend(sh, x, y, w):
    sh.Text(x, y, "Legend", size=2.0, weight="bold")
    items = [("ac", "110 VAC"), ("va", "+24 V always on (FB1)"), ("ve", "+24 V cut by the E-stop (FB2)"),
             ("zp", "0 V power (0V-P, star S)"), ("zs", "0V-S signal 0 V"), ("pe", "PE"),
             ("lv", "+5.4 V servo, +5 V Pi, +12 V screen"), ("zl", "their 0 V"), ("sg", "signal"),
             ("sgc", "multi-core signal cable"), ("cb", "motor cable")]
    col = w / 2
    for i, (cls, lab) in enumerate(items):
        cx, cy = x + (i % 2) * col, y + 3.2 + (i // 2) * 2.3
        sh.Wire([(cx, cy - 0.45), (cx + 5.0, cy - 0.45)], cls)
        sh.Text(cx + 6.0, cy, lab, size=1.3)
    cy = y + 3.2 + 6 * 2.3
    sh.Rect(x, cy - 1.4, 5.0, 1.8, "duct")
    sh.Text(x + 6.0, cy, "wire duct", size=1.3)
    sh.Rect(x + col, cy - 1.2, 5.0, 1.4, "rail")
    sh.Text(x + col + 6.0, cy, "DIN rail", size=1.3)
    cy += 2.3
    sh.Add('<rect x="%s" y="%s" width="5" height="1.8" rx=".9" fill="none" stroke="%s" stroke-width=".35"/>'
           % (Fmt(x), Fmt(cy - 1.4), TolOrange))
    sh.Text(x + 6.0, cy, "cable slot (dashed: overhead)", size=1.3)
    sh.Dot(x + col + 2.5, cy - 0.45, "zp", r=DeckDotR)
    sh.Text(x + col + 6.0, cy, "wire ends in a slot", size=1.3)
    cy += 2.3
    sh.FillRect(x, cy - 1.0, 5.0, 0.9, "#000")
    sh.Text(x + 6.0, cy, "grommet, inlet or gland", size=1.3)
    sh.Rect(x + col, cy - 1.4, 5.0, 1.8, "bx")
    sh.Text(x + col + 6.0, cy, "part (dashed: size assumed)", size=1.3)
    return cy + 1.5


def SlotTable(sh, x, y):
    sh.Text(x, y, "Wires between the decks", size=2.0, weight="bold")
    y += 2.8
    cur, rows = None, []
    for slot, cls, _, _, what in SlotWires():
        if rows and rows[-1][0] == slot and rows[-1][2] == what:
            rows[-1][1].append(cls)
        else:
            rows.append((slot, [cls], what))
    for slot, classes, what in rows:
        if slot != cur:
            cur = slot
            x0, y0, x1, y1 = CableSlots[slot - 1]
            sh.Text(x, y, "Slot %d (x %s-%s, y %s-%s)" % (slot, Mm(x0), Mm(x1), Mm(y0), Mm(y1)), size=1.3,
                    weight="bold")
            y += 1.8
        for i, cls in enumerate(classes):
            sh.Wire([(x + 0.4 + 3.0 * i / len(classes), y - 0.45), (x + 0.4 + 3.0 * (i + 1) / len(classes), y - 0.45)], cls)
        sh.Text(x + 4.2, y, what, size=1.2)
        y += 1.55
    return y


def DeckSheet(deck):
    """Sheet 2A or 2B. Routes the deck, widens every lane its wires overflow, and routes again until
    every wire has a track inside its lane."""
    bands = {}
    DeckWidthCheck()
    for _ in range(12):
        bx = [(lo, hi, k) for ax, lo, hi, k in bands.values() if ax == "x"]
        by = [(lo, hi, k) for ax, lo, hi, k in bands.values() if ax == "y"]
        sh = Sheet("RMR control panel wiring, %s deck" % deck)
        sh.CssExtra = DeckCss
        sh.SvgClass = "deck"
        d = DeckWiring(sh, deck, DeckMap(bx, by))
        DeckFrame(d)
        (LowerWiring if deck == "lower" else UpperWiring)(d)
        use = d.Route()
        over = [n for n, (need, cap) in use.items() if need > cap]
        if not over:
            break
        for n in over:
            L = d.Lanes[n]
            need = 2 * WireMargin + (use[n][0] - 1) * WirePitch + 0.25
            have = L.Across[1] - L.Across[0]
            if have <= 0:
                raise ValueError("%s deck: the lane %s has no width between its parts, and %d wires need it "
                                 "(issue #202)" % (deck, n, use[n][0]))
            x0, y0, x1, y1 = L.Real
            band = ("y", y0, y1) if L.Axis == "x" else ("x", x0, x1)
            k = bands[n][3] if n in bands else 1.0
            bands[n] = band + (k * need / have * 1.04,)
    else:
        raise ValueError("%s deck: the lanes %s still overflow" % (deck, ", ".join(over)))
    MainsWireChecks(d)
    if deck == "lower":
        BackChannel(d)
        SupplyLane(d)
        MainsBarStrips(d)
    d.Draw()
    CrossChecks(d)
    return sh, d, use, bands


def CrossChecks(d):
    """Raise unless no two parts overlap on paper and no drawn wire passes through a part: a run may
    end on a part's face but not cross its inside."""
    eps = 0.05

    def Inside(a, b):
        return a[0] < b[2] - eps and b[0] < a[2] - eps and a[1] < b[3] - eps and b[1] < a[3] - eps

    parts = list(d.Parts.items())
    for i, (ka, ra) in enumerate(parts):
        for kb, rb in parts[i + 1:]:
            if Inside(ra, rb):
                raise ValueError("%s deck: %s overlaps %s" % (d.Deck, ka, kb))
    segs = []
    for pts, cls, w in d.Drawn:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            segs.append((min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2), w))
    for pts, cls, w in d.Drawn:
        # no corner or end of one wire on another wire: that would read as a joint. Wires that meet at
        # a terminal are joined there anyway; wires that cross at right angles are not joined
        mine = set(e for e in (w["a"], w["b"]) if d.Ends[e][0] == "t")
        for x, y in pts:
            for x0, y0, x1, y1, v in segs:
                if v is not w and not mine & set((v["a"], v["b"])) and                         x0 - 1e-6 <= x <= x1 + 1e-6 and y0 - 1e-6 <= y <= y1 + 1e-6:
                    raise ValueError("%s deck: %s to %s touches %s to %s at (%.2f, %.2f)"
                                     % (d.Deck, w["a"], w["b"], v["a"], v["b"], x, y))
    for pts, cls, w in d.Drawn:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            seg = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
            for key, r in parts:
                if (x1 == x2 and r[0] + eps < x1 < r[2] - eps and Inside((r[0], seg[1], r[2], seg[3]), r)) or                         (y1 == y2 and r[1] + eps < y1 < r[3] - eps and Inside((seg[0], r[1], seg[2], r[3]), r)):
                    raise ValueError("%s deck: a %s wire runs through %s" % (d.Deck, cls, key))


def BackChannel(d):
    """(wires, stack height, limit) in the channel between the 24 V rail and ground bar GB1, at its fullest place
    beside it: the wires sheet 2A draws through that place and every other PE wire of the bar, as if all of them
    came this way. Raises if the stack rises over the bar's wire screws, where it would cover them."""
    L, y0, y1 = d.Lanes["channel"], BarBox("GB1")[1], BarBox("GB1")[3]
    spans = []
    for w in d.Wires:
        if "channel" in w["path"]:
            k = w["path"].index("channel")
            t = w["tracks"][k]
            spans += [(lo, hi, w) for i, u in enumerate(L.Used) for lo, hi, v in u if v is w and abs(L.At[i] - t) < 1e-6]
    at = [d.M.Y(y0 + (y1 - y0) * i / 40) for i in range(41)]
    drawn = max(([w for lo, hi, w in spans if lo <= y <= hi] for y in at), key=lambda ws: sum(DrawnDia(w) ** 2
                                                                                        for w in ws))
    bars = [b for b in BarsOn("base") if b not in MainsBars]      # GB2's wires keep to the strip in front of it
    here = sum(1 for w in d.Wires for e in (w["a"], w["b"]) if e.split(".")[0] in bars)
    rest = sum(len(t) for b in bars for t in BarLandings[b]) - here
    n = len(drawn) + rest
    r24, x1 = LowerRails()["24 V"], BarBox("GB1")[0] - 1.5
    floor, over = x1 - r24["a1"], x1 - r24["need"][1]
    area = (sum(DrawnDia(w) ** 2 for w in drawn) + rest * WireOD["pe"] ** 2) / ChanFill
    low = floor * DinRailH
    h = area / floor if area <= low else DinRailH + (area - low) / over
    if h > MountedH("GndBar"):
        raise ValueError("%d wires stack %.1f high in the channel beside ground bar GB1, over its %s"
                         % (n, h, Mm(MountedH("GndBar"))))
    return n, h, MountedH("GndBar")


def SupplyLane(d, moved=()):
    """(the wires, the y up to which they reach, x) where the wire lane beside F3, K2, K3 and the 0 V bars is fullest: the
    wires sheet 2A draws through lane "top" at each x in front of the mains duct, stacked SupplyStack high at ChanFill beside
    the part there, and never less than ClipRoom beside a contactor. moved leaves out wires as (end, end). Raises if that is
    past SupplyEdge, where the supply's cover may stand."""
    L, worst = d.Lanes["top"], None
    parts = [s for s in DeckSolids() if s["deck"] == "lower" and s["block"] == "R24" and s["kind"] == "part"]
    x, x1 = R24Rail0, SupplyRoom()[2] - Psu.Around
    while x <= x1:
        side = max(s["box"][3] for s in parts if s["box"][0] - 6.0 <= x <= s["box"][2] + 6.0)    # wires do not dip into a gap
        clip = ClipRoom if any(s["key"] == "Ctr" and s["box"][0] <= x <= s["box"][2] for s in parts) else 0.0
        ws = [w for u in L.Used for lo, hi, w in u if lo <= d.M.X(x) <= hi and (w["a"], w["b"]) not in moved]
        need = side + max(clip, sum(DrawnDia(w) ** 2 for w in ws) / ChanFill / SupplyStack)
        if worst is None or need > worst[1]:
            worst = (len(ws), need, x)
        x += 1.0
    if worst[1] > SupplyEdge + 0.1 and not moved:      # the wire sizes are estimates: 0.1 is nothing
        raise ValueError("%d wires in the lane beside the 24 V rail reach y %.1f at x %s, past SupplyEdge %s"
                         % (worst[0], worst[1], Mm(worst[2]), Mm(SupplyEdge)))
    return worst


def MainsBarStrips(d):
    """((wires, stack height), (wires, stack height), limit) on each side of ground bar GB2: all its PE wires in the
    strip in front of it, as if every one ran the whole strip, and the 110 VAC lane's wires between it and K1, at the
    fullest place beside it. Raises if a stack rises over the bar's wire screws."""
    x0, y0, x1, y1 = BarBox("GB2")
    front = max(s["box"][3] for s in DeckSolids() if s["deck"] == "lower" and s["box"][3] <= y0
                and s["box"][0] < x1 and x0 < s["box"][2])
    lane, limit, out = d.Lanes["mains front"], MountedH("GndBar"), []
    beside = max((sum(1 for u in lane.Used for lo, hi, _ in u if lo <= d.M.X(x0 + (x1 - x0) * i / 40) <= hi)
                  for i in range(41)))
    for n, wide, what in ((sum(len(t) for t in BarLandings["GB2"]), y0 - front, "PE wires in front of"),
                          (beside, lane.Real[3] - lane.Real[1], "110 VAC lane wires behind")):
        h = n * WireOD["pe"] ** 2 / ChanFill / wide
        if h > limit:
            raise ValueError("%d %s ground bar GB2 stack %.1f high, over its %s" % (n, what, h, Mm(limit)))
        out.append((n, h))
    return out[0], out[1], limit


def MainsWireChecks(d):
    """Raise unless every 110 VAC wire stays in the compartment's lanes and the mains duct; the PSU's
    own DC leads keep to the mains duct; and no other wire but PE enters any of them (ADR-0013)."""
    inside = set(d.Mains) | ({"mains duct"} if d.Mains else set())
    for w in d.Wires:
        lanes = set(w["path"])
        dc = w["cls"] != "ac" and (w["a"].startswith("PSU.") or w["b"].startswith("PSU."))
        if w["cls"] == "ac" and not lanes <= inside:
            raise ValueError("110 VAC wire %s to %s leaves the compartment by %s" % (w["a"], w["b"], lanes - inside))
        if w["cls"] not in ("ac", "pe") and lanes & (set(d.Mains) if dc else inside):
            raise ValueError("low-voltage wire %s to %s runs in the 110 VAC compartment" % (w["a"], w["b"]))


FanFuse = 8                        # the outlet fan's slot on FB1: always on, so it goes on cooling after an E-stop
LowFanFuse = 9                     # the supply fan's, on FB1 for the same reason, and never on the board's own fan output
ExitNotes = {
    "LF": ["LF, lower front", "to the operator panel: Pi 5 V, screen 12 V,", "the E-stop loop (5-core door cable from X2),",
           "sensor hub USB"],
    "LB": ["LB, lower back", "spin coater base: ODrive 24 V (F2-8, 0V-P 2), J11;",
           "rear chase: sensor hub cables, SDP810 tubes"],
    "inlet": ["IEC inlet, 15 A breaker Q0", "L, N, PE"],
    "gland": ["M20 gland: door 110 V", "X1 1-3 and PE"],
    "UL": ["UL: the storage strip's beam cables", "on P-UL's pluggable blocks; drains to the USLKG 5"],
    "ULM": ["ULM", "the strip motors A and U"],
    "UF": ["UF, upper front", "to the operator panel: Mega USB, Pi GPIO", "to the tower SSRs, camera USB"],
    "UR": ["UR: the gantry and syringe block motors", "X, Y1, Y2, Z, B, C; the gantry PE trunk"],
    "fan": ["outlet fan, inside the wall over the shield bar", "F1-%d, 1 A, always on; - to 0V-P 2" % FanFuse],
    "supply fans": ["two 60 mm fans inside the wall, blow out", "F1-%d, 1 A, always on; - to 0V-P 2: one pair, joined at the fans" % LowFanFuse],
    "UB": ["UB, upper back", "X4 to X7: endstops, servos, lid", "and valve, tower; camera"],
}
FuseUse = {"FB2": ["X", "Y1", "Y2", "Z", "A", "B", "C", "ODrive", "servo", "UV, KS", "valve", "U"],
           "FB1": ["spare", "5 V PSU", "12 V DC-DC", "tower", "latch", "spare", "spare", "fan", "supply fans", "spare", "spare",
                   "spare"]}
FuseAmps = {"FB2": ["5", "5", "5", "5", "5", "5", "5", "10", "3", "2", "2", "5"],
            "FB1": ["", "3", "3", "3", "3", "", "", "1", "1", "", "", ""]}
# Spare fuse slots granted to another subsystem, not drawn yet: {(module, slot): (use, lead, issue)}. Each
# must be a "spare" in FuseUse (InterfaceChecks()). FB1 stays live through the E-stop (K2 and K3 cut only FB2).
ReservedFuses = {("FB1", 1): ("library beam supply, 24 V: NPN open-collector beams", "mask library", "#275"),
                 ("FB1", 6): ("head camera light, 24 V, 1 A", "head and dispense", "#373"),
                 ("FB1", 7): ("up camera light, 24 V, 1 A, PROVISIONAL: its plan is not approved yet", "head and dispense",
                              "#549")}
# F3, the 3-pole trunk fuse holder (issue #205): (pole, amps, from, to), as sheet 1 and sheet 2C draw it.
F3Poles = [("F3-1", "20", "PSU V+", "K2, K3, then FB2 (cut by the E-stop)"), ("F3-2", "10", "PSU V+", "FB1 (always on)"),
           ("F3-3", "", "", "spare")]


def WireNotes(deck):
    common = [
        "Seen from above, the front at the left, the left wall at the top. Parts sit where sheet 3 puts them; ducts and channels are",
        "drawn wider than scale: measure from sheet 3. Terminals are drawn on the face their wires leave from; read the real order",
        "off each part. The Pi sits at the operator panel on the 5 V PSU and the Mega runs on its USB: F1-1 is spare. NC2 and the",
        "home button are wired at the panel, X8 is reserved: head light, crash switch. The ODrive sits in the spin coater's base;",
        "F1-3 feeds the screen. The 5 V and servo supplies are DDR-30G-5 converters (ADR-0021): set their outputs on the bench.",
        "Gauges (#205, #570), copper: PSU -V to S, S to 0V-P 1, 0V-P 1 to 2: 10 AWG. Mains, the PSU to F3, F3 to K2 and FB1, K2 to",
        "K3, K3 to FB2: 12. F2-1 to F2-8, F2-12 and their 0 V returns, the servo 5.4 V and Pi 5 V pairs: 14. K2's and K3's other",
        "contacts 16, coils 18. The F0 rung: 18 AWG UL 1015, 600 V. The screen's 12 V: the plug's 18 AWG",
        "pigtail. Everything else: the 20 AWG on hand, copper-clad aluminum (about 3 A), on fuses of 3 A or less.",
        "PE home runs of the frame, the DIN rails and the TB6600 cases go to ground bars GB1 to GB5: sheet 2C lists",
        "each terminal (most are not drawn here), sheet 4 the holes. 0 V meets PE only at star S, by its one wire to GB2.",
        "Open: tower common polarity, lid feed, valve coil, servo torque at 5.4 V. The J11 link works today: compare its wires first (sheet 1)."]
    if deck == "lower":
        return common + [
            "Mains duct: a separator between the 110 VAC wires and the PSU's DC and PE leads. Every 110 VAC terminal finger-safe or",
            "covered (ADR-0013). Fuses: F3-1 %s A and F3-2 10 A (10 x 38 mm, DC), F0 1 A T; FB1's and FB2's stand on the modules above."
            % F3Poles[0][1],
            "The PSU is a bare board, terminal order assumed: no mains before its printed cover (#581) is screwed on. Its FG and its",
            "heatsink have their own earth wires to PE. The two %s mm fans (F1-%d) blow out through the lower right panel; their leads go up" % (Mm(Psu.FanSize), LowFanFuse),
            "at the front, tied under the mid ring. Tie the wires beside K2 and K3 in a stack %s high at most: none may rest against" % Mm(SupplyStack),
            "the cover's air openings. J11: a shielded 4-core from slot 2 by the 24 V duct to LB (ADR-0031), its drain to GB1 only.",
            "INLET: UNPLUG THE CORD before reaching in: with Q0 off its C14 pins and factory links stay live, and the links",
            "(taken as bare) stand %s over X0. Fit the insulating cover before power. Land X0's wires with a loop before the"
            % Mm(math.floor(InletRoom()["X0"])),
            "panel goes on: the inlet hides X0's screws. 90 degree flag connectors, barrels up; about %s to F0 (estimate):"
            % Mm(math.floor(InletRoom()["F0"] * 10) / 10),
            "measure F0 and one fitted connector before cutting the panel. The load tabs are not marked L and N: with the",
            "cord unplugged and Q0 on, meter the plug's L to X0 1, N to X0 3 and PE to X0 5 and GB2.",
            "Sensor hub (ADR-0027, issue #336, size assumed): its %d shielded cables come in by LB on the hub's side of the hole,"
            % HubCables,
            "tied apart from the ODrive feed, the drains two to a clamp of PE-H at the box end only. USB by LF."]
    return common + [
        "Motor cables: each drain wire, spliced to a short 14 AWG green lead (the bar's setscrews take 14 to",
        "4 AWG), to its own terminal of the shield bar (EC2GB152, size assumed). The strip motors A and U",
        "leave by ULM through the back run; the other six by UR, in front of the shield bar (ADR-0031).",
        "Each TB6600: PUL-, DIR- and ENA- jumpered to COM at the driver.",
        "Field cables X4 to X7 leave by UB: along the left wall past the field rail, across A's and U's cables",
        "at ULM at right angles, then behind the back run. P-UL holds the strip's beam cables by UL; only",
        "B1 (pin 15) is wired in; the beams' 24 V (F1-1) and pins 47, 57 and 58 wait on the storage firmware.",
        "Until F1-1 feeds P-UL's 24 V poles, pin 15 stays A's NO switch to 0 V (sheet 1): never fit an NPN",
        "beam there first, or it reads not triggered and A drives past its end on a G28.",
        "1 k from 5V to 43 and 100 nF from 40 to GND on the Mega's screw shield."]


def BuildDeckWiring(deck):
    """Sheet 2A (lower deck) or 2B (upper deck)."""
    sh, d, use, bands = DeckSheet(deck)
    lower = deck == "lower"
    DrawFrame(sh, "RMR control panel: %s deck wiring" % deck,
              ("Lower deck, on the base plate: 110 VAC and 24 V power. " if lower else
               "Upper deck, on the upper plate: drives, logic and field terminals. ") +
              "Sheet 1's circuits on the parts of sheet 3, every wire from terminal to terminal.")
    DeckExits(d, ExitNotes)
    if lower:
        for key in ("FB2", "FB1"):
            for i in range(12):
                x, y = d.Ends["%s.%d" % (key, i + 1)][1:3]
                amps = FuseAmps[key][i]
                lab = "F%s-%d  %s" % (key[2], i + 1, FuseUse[key][i]) + ("  %s A" % amps if amps else "")
                d.Sh.Text(x + 0.33, y - 1.2, lab, size=0.95, anchor="start", rot=-90,
                          fill="#555" if FuseUse[key][i] == "spare" else None)
    cx, cw = 256.0, 94.0
    y = WireLegend(sh, cx, 30.0, cw)
    y = SlotTable(sh, cx, y + 3.4)
    sh.Text(cx, y + 2.6, "Notes", size=2.0, weight="bold")
    notes = WireNotes(deck)
    if y + 5.4 + (len(notes) - 1) * 1.75 > 185.5:
        raise ValueError("the notes of the %s deck's wiring sheet run into its title block" % deck)
    for i, s2 in enumerate(notes):
        sh.Text(cx, y + 5.4 + i * 1.75, s2, size=1.2)
    TitleBlock(sh, 256, 186, 92, 21.5, [
        "RMR control panel: %s deck wiring" % deck,
        "Sheet 2%s (2%s: %s deck). Legal 14 x 8.5 in, landscape, 100 %%." % (("A", "B", "upper") if lower else
                                                                            ("B", "A", "lower")),
        "Robot-MakingRobot, docs/wiring. Drawn 2026-10-19 (issue #164), revised 2026-12-23 (#570).",
        "Status: design, not yet built or tested.",
        "Circuits: sheet 1. Positions: sheet 3. Frame and PE: sheet 4.",
    ])
    return sh


# ---- sheet 2C: names and terminals

# What each name on sheets 1, 2A and 2B means and where it sits, then the terminal plan: what lands on
# every terminal block and bus, read from the same wire lists that draw sheets 2A and 2B (LowerWiring(),
# UpperWiring(), SlotWires()), so the plan cannot drift from the drawings. Only the field side of a
# terminal (what the cable meets outside the box) is written here by hand, in FieldUse.

NameParts = [
    ("Lower deck: 110 VAC and 24 V power", [
        ("Q0", "the IEC inlet's 2-pole switch and 15 A breaker (Schurter DF11): cuts the box off; the inlet's own rear stays live", "back wall"),
        ("X0", "mains in: L, L, N, N, PE from the inlet", "110 V rail"),
        ("F0", "fuse holder, 1 A T: feeds the K1 rung", "110 V rail"),
        ("K1", "110 VAC contactor HC1-63: mains to the 24 V PSU, coil by S1", "110 V rail"),
        ("X1", "door 110 V: out to S1 and H1 on the panel", "110 V rail"),
        ("PE", "4 ground blocks: inlet PE, PSU FG and heatsink, door plate, GB2", "110 V rail"),
        ("PSU", "24 V supply, a bare board under its printed cover (#581)", "110 VAC area"),
        ("FB1", "12-way fuse module: +24 V always on", "fuse rail"),
        ("FB2", "12-way fuse module: +24 V cut by the E-stop (behind K2 and K3)", "fuse rail"),
        ("F3", "3-pole fuse holder RT18-32, 10 x 38 mm: F3-1 %s A from PSU V+ to K2 (FB2), F3-2 10 A "
               "to FB1, F3-3 spare" % F3Poles[0][1], "24 V rail"),
        ("K2, K3", "contactors Finder 22.64.0.024.4717: 1-2 of each in series cut FB2, 11-12 (mirror) let Reset work, "
                   "7-8 hold in", "24 V rail"),
        ("KS", "relay Finder 38.51.7.024.5050 across FB2: 11-14 tell Mega pin 43 that the bus is live", "24 V rail"),
        ("star S", "the 0 V star at the PSU's -V; the only 0 V to PE bond", "24 V rail"),
        ("0V-P 1, 2", "0 V power buses, linked: drivers, ODrive, K2 and K3 coils, loads", "24 V rail"),
        ("servo PSU", "Mean Well DDR-30G-5 at 5.4 V for the gripper and lid servos, -Vo tied to -Vin", "24 V row, back"),
        ("5 V PSU", "Mean Well DDR-30G-5, set for 5.1 V at the Pi: feeds the Pi at the operator panel", "24 V row, back"),
        ("GB1, GB2", "ground bars, Square D PK7GTA, on the base plate", "slot 2; by K1"),
        ("sensor hub", "USB sensor hub on its DIN carrier (ADR-0027): sensor cables and SDP810 tubes by LB, USB "
                       "by LF; PE-H, two USLKG 5, takes their drains", "hub rail, behind FB1"),
    ]),
    ("Upper deck: drives, logic, field terminals", [
        ("X2", "E-stop latch: the door cable from S2 and S3", "field rail"),
        ("P-UL", "the storage strip's beam cables on pluggable blocks, one per cable: 24 V, 0 V and the "
                 "beams' outputs; PE-UL beside it, two USLKG 5, takes their drains", "field rail, by UL"),
        ("X4", "endstops X, Y, Z, B, C: a signal and a common for each axis (A's pin 15 is beam B1 on P-UL)",
         "field rail"),
        ("X5", "servos: V+ (5.4 V), 0 V and signal for the gripper and lid", "field rail"),
        ("X6", "lid (UV array, switch S5) and the argon valve", "field rail"),
        ("X7", "status tower: red, amber, green, buzzer, common", "field rail"),
        ("X8", "reserved: head light, crash switch", "field rail"),
        ("Mega", "Arduino Mega 2560 on a screw shield; runs on the Pi's USB", "logic rail"),
        ("0V-S", "signal 0 V bus, 10 linked: driver COMs, Mega GND, endstops", "logic rail"),
        ("0V-S2", "second 0V-S group: SSR input returns, S5 return", "logic rail"),
        ("SSR-UV", "DC solid-state relay: Mega pin 4 switches the UV array", "SSR rail"),
        ("SSR-valve", "DC solid-state relay: Mega pin 42 switches the argon valve", "SSR rail"),
        ("tower R A G", "DC SSRs: Pi GPIO %s switch the red, amber, green lamps" % ", ".join(PiTowerGpio[:3]),
         "SSR rail"),
        ("buzzer", "DC SSR: Pi GPIO %s switches the tower's buzzer" % Gpio("buzzer"), "SSR rail"),
        ("X ... C", "TB6600 drivers: X, Y1, Y2 (follows Y), Z, A (filter feed), B (syringe height), "
                    "C (syringe)", "drivers rail"),
        ("U", "TB6600 of the mask library elevator, on F2-12", "drivers rail"),
        ("shield bar", "Siemens EC2GB152: a terminal for each motor cable's drain wire, bonded to PE", "beside the motor duct"),
        ("GB3", "ground bar, Square D PK7GTA, on the upper plate", "front right corner"),
        ("GB4, GB5", "ground bars, the same", "behind back run"),
        ("12 V DC-DC", "Mean Well DDR-60G-12, isolated: 12 V for the screen, fed by F1-3", "behind slot 2"),
        ("fans", "80 mm F1-%d; two %g mm for the PSU F1-%d; 0V-P 2" % (FanFuse, Psu.FanSize, LowFanFuse), "right walls"),
    ]),
    ("Outside the box (sheet 1)", [
        ("S1, H1", "panel knob that switches K1 on; H1 its lamp, lit while K1 is in", "operator panel"),
        ("S2", "E-stop mushroom: NC1 and NC3 drop K2 and K3, NC2 tells the Pi (GPIO %s)" % Gpio("E-stop sense"), "operator panel"),
        ("S3", "Reset push button (NO): pulls K2 and K3 in after an E-stop", "operator panel"),
        ("S4", "lid switch in series with the UV array: closed = lid shut", "lid"),
        ("S5", "lid switch to Mega pin 39 (UV_LID_INTERLOCK, off for now)", "lid"),
        ("S6", "Start / Resume push button (NO, green): Pi GPIO %s, Run All or resume a hold" % Gpio("S6"),
         "operator panel"),
        ("S7", "Stop push button (NO, red): Pi GPIO %s, M410 and a soft stop of the run" % Gpio("S7"),
         "operator panel"),
        ("D1", "1N4007 across the argon valve's coil, band to +", "at the valve"),
        ("Pi", "Raspberry Pi 5 with the touch screen, runs rmr_bridge.py", "operator panel"),
        ("screen", "10.1 in touch screen: HDMI and USB from the Pi, 12 V from the DC-DC", "operator panel"),
        ("ODrive", "ODrive S1 spin coater drive; J11 is its UART", "spin coater base"),
        ("X, Y, Z (nodes)", "E-stop latch: X after NC1, Z after S3, Y at the coils (sheet 1, rung B)", ""),
    ]),
]

NameEntries = [
    ("UL", "upper left grommet: the storage strip's beam cables (P-UL)"),
    ("ULM", "upper left grommet 2: the strip motors A and U"),
    ("UF", "upper front grommet: Mega USB, Pi GPIO, camera USB"),
    ("UR", "upper right grommet: motors X, Y1, Y2, Z, B, C; gantry PE"),
    ("UB", "upper back grommet: X4 to X7, camera"),
    ("LF", "lower front grommet: Pi 5 V, screen 12 V, door cable, hub USB"),
    ("LB", "lower back grommet: ODrive 24 V, J11, sensor hub cables, SDP810 tubes"),
    ("inlet", "IEC inlet with its 15 A breaker Q0, back panel"),
    ("gland", "M20 gland, back panel: door 110 V cable"),
    ("slot 1", "upper plate: driver +V and 0 V"),
    ("slot 2", "upper plate: SSR feeds, returns, servo 5.4 V, PE link, 12 V DC-DC, fan, J11"),
    ("slot 3", "upper plate: E-stop latch, pin 43, 0V-S, door cable"),
]

NameAbbrev = [
    ("PE", "protective earth"), ("FG", "the PSU's frame ground (earth) terminal"),
    ("NC, NO", "normally closed, normally open contact"), ("SSR", "solid-state relay"),
    ("COM", "common"), ("PUL, DIR, ENA", "a TB6600's step, direction, enable inputs"),
    ("F1-n, F2-n, F3-n", "fuse n of FB1, of FB2, of F3"), ("0V-P, 0V-S", "0 V power, 0 V signal"),
    ("GPIO", "a Pi input/output pin (BCM numbers)"), ("J11", "the ODrive's isolated UART connector"),
    ("RX2, TX2", "the Mega's Serial2 pins (17, 16)"), ("USLKG 5", "DIN ground terminal block"),
    ("UK 2.5 B", "DIN feed-through terminal block"), ("TS35", "35 mm top-hat DIN rail"),
    ("SJOOW", "oil-resistant portable cord, 300 V"), ("AWG", "American wire gauge"),
]

# The field side of each terminal: what the cable meets outside the box, by (block, terminal).
FieldUse = {}
for _i, (_ax, _pin) in enumerate(GantryEndstops):
    FieldUse[("X4", _i + 1)] = "endstop %s signal" % _ax
    FieldUse[("X4", _i + 1 + len(GantryEndstops))] = "endstop %s common" % _ax
for _i, (_cable, _lab, _pin, _c) in enumerate(PulPoles):
    FieldUse[("P-UL", _i + 1)] = "%s beam cable: %s" % (_cable, {"24": "+24 V", "0V": "0 V"}.get(
        _lab, "beam on pin %s" % _lab))
FieldUse.update({
    ("X5", 1): "gripper servo +5.4 V", ("X5", 2): "lid servo +5.4 V", ("X5", 3): "gripper servo 0 V",
    ("X5", 4): "lid servo 0 V", ("X5", 5): "gripper servo signal", ("X5", 6): "lid servo signal",
    ("X6", 1): "S4, then the UV array +", ("X6", 2): "UV array -", ("X6", 3): "lid switch S5",
    ("X6", 4): "S5's other side", ("X6", 5): "argon valve + (D1 across)", ("X6", 6): "argon valve -",
    ("X7", 1): "tower red", ("X7", 2): "tower amber", ("X7", 3): "tower green", ("X7", 4): "tower buzzer",
    ("X7", 5): "tower common",
    # X8's poles are kept for the head, in this order: its light (issue #373) and the crash switch (issue #447)
    ("X8", 1): "head light LED+ (reserved)", ("X8", 2): "head light LED- (reserved)",
    ("X8", 3): "crash switch 0V-S (reserved)", ("X8", 4): "crash switch A12 (reserved)",
    ("X2", 1): "+24 V to S2 NC1", ("X2", 2): "NC1 out, S3 in (node X)", ("X2", 3): "S3 out (node Z)",
    ("X2", 6): "to S2 NC3", ("X2", 7): "from S2 NC3",
    ("X0", 1): "L from the inlet", ("X0", 3): "N from the inlet", ("X0", 5): "PE from the inlet",
    ("X1", 1): "to S1", ("X1", 2): "from S1: K1 coil, H1", ("X1", 3): "N to H1",
    ("PE", 3): "door plate PE", ("0V-S", 9): "ODrive J11-10, ISO GND", ("0V-P 2", "OD"): "ODrive DC-",
})


def NameEnd(name):
    """A wire end as the terminal plan writes it."""
    if name in ("S1", "S2", "S3"):
        return "slot " + name[1]
    if name == "ULM":
        return "ULM"
    if "#" in name:
        return name.split("#")[0]
    if "." not in name:
        return "shield bar" if name.startswith("clamp") else name
    key, term = name.split(".", 1)
    if key == "MEGA":
        return "Mega " + ({"GND": "GND", "USB": "USB"}.get(term) or
                          (term[1:] + " signals" if term.startswith("g") else term))
    if key == "PSU":
        return "PSU " + {"V+a": "+V", "V+b": "+V", "V-a": "-V", "V-b": "-V"}.get(term, term)
    if key in DriveAxes:
        return "driver %s %s" % (key, term)
    if key in ("FB1", "FB2"):
        return "%s %s" % (key, term) if term == "IN" else "F%s-%s" % (key[2], term)
    for bus, text in (("0V-S2", "0V-S2"), ("0V-S", "0V-S"), ("0V-P 2", "0V-P 2"), ("0V-P", "0V-P 1"),
                      ("Star S", "star S"), ("clamp", "shield bar")):
        if key == bus:
            return text
    if key in GroundBars:
        return "%s %s" % (key, term)
    if key in SsrNames:
        return "%s %s" % (key, term.replace("OUT", "out ").replace("IN", "in ").replace("+", "+").strip())
    if key == "X2":
        return "X2 " + X2Labels[int(term.rstrip("ab")) - 1]
    if key[0] == "X" or key == "PE":
        return "%s %s" % (key, term.rstrip("ab"))
    return "%s %s" % (key, term)


# The terminal blocks of sheets 2A and 2B, in the order sheets 2C and 2E list them.
NonKitBlocks = ("P-UL",)           # pluggable, not the kits' UK 2.5 B: no color on sheet 2E
TerminalBlocks = [("upper", "X2"), ("upper", "P-UL"), ("upper", "X4"), ("upper", "X5"), ("upper", "X6"), ("upper", "X7"),
                  ("upper", "X8"), ("upper", "0V-S"), ("upper", "0V-S2"), ("lower", "X0"), ("lower", "X1"),
                  ("lower", "PE")]


def TerminalPlan(d):
    """{(part, terminal): [(where the other end goes, by)]} for one deck; by is the slot or the
    grommet a wire passes, or ''. A wire to a slot is followed to its end on the other deck."""
    out = {}
    for w in d.Wires:
        for here, there in ((w["a"], w["b"]), (w["b"], w["a"])):
            if here not in d.Ends or d.Ends[here][0] != "t" or "#" in here:
                continue
            key, term = here.split(".", 1)
            if there in ("S1", "S2", "S3"):
                s, _, low, high, what = w["slot"]        # not looked up by the end: a clamp may hold two (X2 4)
                far = low if d.Deck == "upper" else high
                if far in LowerExits:
                    text = re.split("[:,]", what)[0] + ", " + far
                else:
                    text = NameEnd(far)
                by = "slot %d" % s
            elif "#" in there or there == "ULM":
                text, by = None, NameEnd(there)
            else:
                text, by = NameEnd(there), ""
            out.setdefault((key, term), []).append((text, by))
    return out


# The E-stop chain's wires as ADR-0045 (issue #570) sets them: every wire that ends on K2, K3 or KS, (end, end, class,
# AWG). StopChainChecks() compares the wire lists of sheets 2A and 2B with it, so a change there has to be made twice.
StopWires = [
    ("F3.out1", "K2.1", "va", 12), ("K2.2", "K3.2", "va", 12), ("K3.1", "FB2.IN", "ve", 12),
    ("X2.2b", "K2.7", "ve", 16), ("X2.3b", "K2.11", "ve", 16), ("K2.12", "K3.12", "ve", 16), ("K2.8", "K3.8", "ve", 16),
    ("K3.11", "X2.4a", "ve", 16), ("K3.7", "X2.4b", "ve", 16), ("K2.A1", "X2.5a", "ve", 18), ("K3.A1", "X2.5b", "ve", 18),
    ("K2.A2", "X2.6b", "zp", 18), ("K3.A2", "X2.6b", "zp", 18), ("FB2.10", "KS.A1", "ve", 20),
    ("KS.A1", "SSR-UV.OUT+", "ve", 20), ("KS.A2", "0V-P 2.KS", "zp", 20), ("KS.14", "MEGA.43", "sg", 20),
    ("KS.11", "0V-S.1a", "zs", 20)]
# Contacts by device, closed when it is not operated (NC) or operated (NO): the contactors' and KS's (S22EN, XII-2026,
# p. 5; S38EN, I-2026, p. 1), and S2's and S3's on the cores of the door cable, which end on X2's field side.
StopContacts = [(k, no, "%s.%s" % (k, a), "%s.%s" % (k, b)) for k in ("K2", "K3")
                for a, b, no in (("1", "2", True), ("5", "6", True), ("7", "8", True), ("11", "12", False))]
StopContacts += [("KS", True, "KS.11", "KS.14"), ("S2 NC1", False, "X2.1a", "X2.2a"), ("S3", True, "X2.2a", "X2.3a"),
                 ("S2 NC3", False, "X2.6a", "X2.7a")]
DoorCores = [("X2.1a", "va"), ("X2.2a", "ve"), ("X2.3a", "ve"), ("X2.6a", "zp"), ("X2.7a", "zp")]    # with their class
# The three paths through the contactors: from, the contacts in order, to. Sheet 1 draws them from this table, and
# StopChainChecks() finds the same contacts in the same order in the wire lists.
StopPaths = {"reset": ("X2.3a", [("K2", "11", "12"), ("K3", "12", "11")], "X2.4a"),
             "hold": ("X2.2a", [("K2", "7", "8"), ("K3", "8", "7")], "X2.4a"),
             "bus": ("F3.out1", [("K2", "1", "2"), ("K3", "2", "1")], "FB2.IN")}
# What may hang on each fuse module: the far end of every wire on it, its feed among them; FB2 has every driver's +V
# besides (DriveAxes). All that moves, heats or doses is on FB2, which the E-stop cuts; FB1 stays live.
BusEnds = {"FB2": ["K3.1", "LB", "servo PSU.IN+", "KS.A1", "SSR-valve.OUT+"],
           "FB1": ["F3.out2", "5 V PSU.IN+", "12 V DC-DC.+Vin", "tower R.OUT+", "X2.1b", "fan", "supply fans"]}


def StopContact(c):
    """(NO or NC, name) of the contactor contact c, (device, terminal, terminal), as sheet 1 draws it."""
    dev, a, b = c
    for d, no, x, y in StopContacts:
        if d == dev and {x, y} == {"%s.%s" % (dev, a), "%s.%s" % (dev, b)}:
            return "NO" if no else "NC", "%s %s-%s" % c
    raise ValueError("%s has no contact %s-%s" % c)


def StopNets(wires, blocks, operated, short=(), contacts=True):
    """Net(end) -> its net's name, with the devices in operated operated, the fuses whole and short joined; without
    contacts, every contact counts as open."""
    parent = {}

    def Find(e):
        while parent.get(e, e) != e:
            e = parent[e]
        return e

    def Join(a, b):
        parent[Find(a)] = Find(b)
    for a, b, _, _ in wires:
        for e in (a, b):                                  # a fuse module's and a 0 V bus's outputs are one net
            key, _, term = e.partition(".")
            if key in ("FB1", "FB2", "0V-P", "0V-P 2", "Star S"):
                Join(e, key)
        Join(a, b)
    for n in "123":
        Join("F3.in" + n, "F3.out" + n)
    Join("PSU.V+a", "PSU.V+b")
    Join("PSU.V-a", "PSU.V-b")
    for key, (labels, bridges) in blocks.items():
        for n in range(1, len(labels) + 1):
            Join("%s.%da" % (key, n), "%s.%db" % (key, n))
        for i, j in bridges:
            for n in range(i + 1, j + 1):
                Join("%s.%da" % (key, n), "%s.%da" % (key, n + 1))
    for dev, no, a, b in StopContacts:
        if contacts and (dev in operated) == no:
            Join(a, b)
    if short:
        Join(*short)
    return Find


def StopChainWires(lo, up):
    """[(end, end, class, AWG or None)] of both decks' wires, those that change deck once and by their two ends. The end of
    a wire that leaves the box, or of a fan's, is its exit's name, which has no dot."""
    exits = {id(w): name for d in (lo, up) for name, e in d.Exits.items() for w in e["wires"]}
    out = [(w["a"], w["b"] or exits[id(w)], w["cls"], ChainAwg(w["a"], w["b"])) for d in (lo, up) for w in d.Wires if not w["slot"]]
    return out + [(a, b, c, ChainAwg(a, b, s)) for s, c, a, b, _ in SlotWires()]


def StopChainChecks():
    """Raise unless the wire lists of sheets 2A and 2B close the E-stop chain of ADR-0045 (issue #570): (1) K2, K3 and KS
    have exactly StopWires, the door cable's cores are on DoorCores, the two fuse modules carry exactly BusEnds, the 0 V
    trunk is 10 AWG, and no terminal of K2, K3 or X2 has two wires but X2 4's twin ferrule; (2) the paths through the
    contactors are StopPaths, which sheet 1 draws; (3) walked through the contacts from the supply, the reset path, the
    seal-in and the bus do what the ADR says in every state, also with one contactor stuck or one short in the door
    cable; (4) slot 3's lines of the slot table name their wires' ends, and it is at most SlotFillMax full. Returns
    (states walked, wires in slot 3, its fill).

    The walk is static: it cannot show that both contactors latch before the reset path opens (the ADR's test step 3). The
    texts written by hand, FieldUse on sheet 2C, OpWiring on 2D and the notes, are not compared."""
    lo, up = (DeckWiring(Sheet(""), deck, DeckMap()) for deck in ("lower", "upper"))
    LowerWiring(lo)
    UpperWiring(up)
    every = StopChainWires(lo, up)
    wires = [w for w in every if "." in w[0] and "." in w[1]]
    blocks = dict(list(lo.Labels.items()) + list(up.Labels.items()))
    parts = ("K2", "K3", "KS")

    def Key(w):
        return (tuple(sorted(w[:2])),) + tuple(w[2:])
    mine = sorted(Key(w) for w in wires if w[0].split(".")[0] in parts or w[1].split(".")[0] in parts)
    want = sorted(Key(w) for w in StopWires)
    if mine != want:
        raise ValueError("the wires on K2, K3 and KS are not those of ADR-0045: extra %s, missing %s"
                         % ([w for w in mine if w not in want], [w for w in want if w not in mine]))
    ends = [e for w in every for e in w[:2] if e.split(".")[0] in ("K2", "K3", "X2")]
    twice = sorted(e for e in set(ends) if ends.count(e) > (2 if e == "X2.6b" else 1))
    if twice:
        raise ValueError("%s has two wires: one per terminal, but for X2 4's twin ferrule" % ", ".join(twice))
    door = sorted((b, c) for a, b, c, _ in every if a == "LF" and b.startswith("X2."))
    if door != sorted(DoorCores):
        raise ValueError("the door cable's cores are on %s, %s wanted" % (door, sorted(DoorCores)))
    for bus, cls in (("FB1", "va"), ("FB2", "ve")):
        on = [(b if a.split(".")[0] == bus else a, c) for a, b, c, _ in every if bus in (a.split(".")[0], b.split(".")[0])]
        may = BusEnds[bus] + (["%s.+V" % ax for ax in DriveAxes] if bus == "FB2" else [])
        if sorted(on) != sorted((e, cls) for e in may):
            raise ValueError("the wires on %s go to %s, %s wanted, all %s" % (bus, sorted(on), sorted(may), cls))
    trunk = sorted(tuple(sorted(w[:2])) + w[2:] for w in every if w[3] == 10)
    if trunk != sorted(tuple(sorted(t)) + ("zp", 10) for t in ZpTrunk):
        raise ValueError("the 0 V trunk is %s, not %s in 10 AWG" % (trunk, ZpTrunk))
    net = StopNets(wires, blocks, (), contacts=False)
    for name, (at, path, end) in StopPaths.items():
        for dev, a, b in path:
            if net(at) != net("%s.%s" % (dev, a)):
                raise ValueError("the %s path does not run from %s to %s.%s" % (name, at, dev, a))
            at = "%s.%s" % (dev, b)
        if net(at) != net(end):
            raise ValueError("the %s path does not run from %s to %s" % (name, at, end))

    def Walk(operated, short=()):
        """(K2's coil on, K3's, FB2 live, pin 43 low), or None if the 24 V is shorted to 0 V."""
        net = StopNets(wires, blocks, operated, short)
        plus, zero = net("PSU.V+a"), net("PSU.V-a")
        if plus == zero:
            return None
        coils = [net(k + ".A1") == plus and net(k + ".A2") == zero for k in ("K2", "K3")]
        return coils[0], coils[1], net("FB2") == plus, net("MEGA.43") == net("MEGA.GND")
    states = 0
    pressed = {"S2 NC1", "S2 NC3"}
    for k2 in (False, True):
        for k3 in (False, True):
            for reset in (False, True):
                for open_ in ((), ("S2 NC1",), ("S2 NC3",), tuple(pressed)):
                    for ks in (False, True):
                        on = set(open_) | {k for k, v in (("K2", k2), ("K3", k3), ("S3", reset), ("KS", ks)) if v}
                        # Reset pulls them in only with both out; they hold only with both in; either NC drops them
                        coil = not open_ and ((k2 and k3) or (reset and not k2 and not k3))
                        if Walk(on) != (coil, coil, k2 and k3, ks):
                            raise ValueError("the E-stop chain with %s operated: (K2 coil, K3 coil, FB2, pin 43) is %s, "
                                             "%s wanted" % (sorted(on) or "nothing", Walk(on), (coil, coil, k2 and k3, ks)))
                        states += 1
    cores = [x for x, _ in DoorCores]
    for i, a in enumerate(cores):
        for b in cores[i + 1:]:
            got = Walk(pressed | {"K2", "K3", "KS"}, (a, b))
            if got and (got[0] or got[1]):
                raise ValueError("with the E-stop pressed, a short from %s to %s holds a contactor in" % (a, b))
            states += 1
    net = StopNets(wires, blocks, ())
    if net("KS.A1") != net("FB2") or net("KS.A2") != net("0V-P"):
        raise ValueError("KS is not across FB2 and 0V-P")
    x0, y0, x1, y1 = CableSlots[2]
    w, h = min(x1 - x0, y1 - y0), max(x1 - x0, y1 - y0)
    for s, _, a, b, what in SlotWires():
        if s == 3 and a != "LF" and (NameEnd(a) not in what or NameEnd(b) not in what):
            raise ValueError("the slot table calls the wire from %s to %s %r" % (NameEnd(a), NameEnd(b), what))
    dias = [WireDia(c, a, b, s) for s, c, a, b, _ in SlotWires() if s == 3]
    fill = sum(math.pi * v * v / 4 for v in dias) / (w * (h - w) + math.pi * w * w / 4)
    if fill > SlotFillMax:
        raise ValueError("cable slot 3 is %.0f %% full with %d wires, %.0f %% allowed" % (100 * fill, len(dias), 100 * SlotFillMax))
    return states, len(dias), fill


def Wrap(s, width):
    return textwrap.wrap(s, width) or [""]


def BuildNomenclature():
    """Sheet 2C: names, the terminal plan, fuses, cable entries and abbreviations."""
    sh = Sheet("RMR control panel names and terminals")
    DrawFrame(sh, "RMR control panel: names and terminals",
              "Sheet 2C: what each name on sheets 1, 2A and 2B is and where it sits, and what lands on every "
              "terminal. The terminal plan is read from the wire lists that draw sheets 2A and 2B.")
    lead, size = 2.2, 1.8
    perChar = 0.53 * size              # average width of a character of Arial at this size, mm
    cols = [8.0, 95.0, 182.0, 268.0]       # four columns, each 84 mm wide

    class Cursor:
        col, y = 0, 22.0

    def Need(n):
        bottom = 207.0 if Cursor.col < 2 else 183.0       # columns 3 and 4 stop above the title block
        if Cursor.y + n * lead > bottom:
            Cursor.col += 1
            Cursor.y = 22.0
            if Cursor.col >= len(cols):
                raise ValueError("sheet 2C: the names run off the page")

    def Break():
        Cursor.col += 1
        Cursor.y = 22.0

    def Head(text, keep=0):
        """A heading, kept in one column with the keep rows that follow it."""
        Need(2 + keep)
        Cursor.y += 1.2 if Cursor.y > 22.0 else 0.0
        sh.Text(cols[Cursor.col], Cursor.y, text, size=2.3, weight="bold")
        Cursor.y += lead + 0.6

    def Row(cells, bold0=True, fill=None):
        """cells: [(dx, text, width)] in the current column, dx and width in mm; wraps each cell."""
        wrapped = [(dx, Wrap(t, max(4, int(wd / perChar)))) for dx, t, wd in cells]
        k = max(len(lines) for _, lines in wrapped)
        Need(k)
        x0 = cols[Cursor.col]
        for j, (dx, lines) in enumerate(wrapped):
            for i, s2 in enumerate(lines):
                sh.Text(x0 + dx, Cursor.y + i * lead, s2, size=size, fill=fill or "#000",
                        weight="bold" if (j == 0 and bold0) else "normal")
        Cursor.y += k * lead

    for title, rows in NameParts:
        Head(title)
        for name, what, where in rows:
            Row([(0.0, name, 17.0), (18.0, what, 46.0), (65.0, where, 19.0)])
    lo, up = DeckSheet("lower")[1], DeckSheet("upper")[1]
    plans = {"lower": TerminalPlan(lo), "upper": TerminalPlan(up)}
    Head("Terminal plan", keep=12)
    Row([(0.0, "No.", 5.0), (5.0, "label", 7.0), (12.5, "in the box (by)", 38.0), (52.0, "field side (by)", 32.0)],
        fill="#555")
    for deck, key in TerminalBlocks:
        d = lo if deck == "lower" else up
        labels, bridges = d.Labels[key]
        Head("%s  (%s deck)%s" % (key, deck, ", clamps named by label" if key == "X2" else ""), keep=len(labels) + 2)
        for n, lab in enumerate(labels, 1):
            first = [i + 1 for i, j in bridges if i + 1 < n <= j + 1]
            inside, field, by = [], FieldUse.get((key, n), ""), set()
            for side in ("a", "b"):
                for text, via in plans[deck].get((key, "%d%s" % (n, side)), []):
                    if text is None:
                        by.add(via)
                    else:
                        inside.append(text + (" (%s)" % via if via else ""))
            if by:
                field = (field + " " if field else "") + "(%s)" % ", ".join(sorted(by))
            if not inside and first:
                inside = ["bridged to %d" % first[0]]
            Row([(0.0, "" if key == "X2" else str(n), 5.0), (5.0, lab, 7.0), (12.5, "; ".join(inside) or "-", 38.0),
                 (52.0, field or "-", 32.0)])
    Head("Buses on the lower deck")
    for key, title in (("Star S", "star S"), ("0V-P", "0V-P 1"), ("0V-P 2", "0V-P 2")):
        ends = []
        for (k, term), lst in sorted(plans["lower"].items()):
            if k == key:
                ends += [t + (" (%s)" % v if v else "") if t else "%s (%s)" % (FieldUse.get((k, term), "out"), v)
                         for t, v in lst]
        Row([(0.0, title, 11.0), (12.5, "; ".join(ends), 71.0)])
    Head("E-stop contactors and bus sense relay", keep=4)
    for key in ("K2", "K3", "KS"):
        ends = dict((term, "; ".join(t + (" (%s)" % v if v else "") for t, v in lst))
                    for (k, term), lst in plans["lower"].items() if k == key)
        order = [t for t in ("1", "2", "11", "12", "14", "7", "8", "A1", "A2") if t in ends]
        Row([(0.0, key, 6.0), (7.0, ", ".join("%s: %s" % (t, ends[t]) for t in order), 77.0)])
    Row([(7.0, "K2, K3: one wire a terminal, strip 10 mm. Contacts take 16 AWG or thicker, 3.5 N.m; the coil 18 to 14 AWG, "
               "0.6 N.m. 5-6 are free. KS: up to two wires of 16 AWG a terminal.", 77.0)], bold0=False)
    Head("Fuses")
    for fb in ("FB1", "FB2"):
        uses = ["%s-%d %s%s" % ("F" + fb[2], i + 1, FuseUse[fb][i], (" (%s A)" % FuseAmps[fb][i]) if FuseAmps[fb][i] else "")
                for i in range(12)]
        Row([(0.0, fb, 6.0), (7.0, ", ".join(uses), 77.0)])
    Row([(0.0, "F0", 6.0), (7.0, "1 A T, 5 x 20 mm: the K1 rung (S1, K1 coil, H1)", 77.0)])
    Row([(0.0, "F3", 6.0), (7.0, "10 x 38 mm, DC rated: F3-1 %s A, PSU V+ to K2 (FB2); F3-2 10 A, PSU V+ to "
                               "FB1; F3-3 spare" % F3Poles[0][1], 77.0)])
    Break()
    Head("Cable entries and slots")
    for name, what in NameEntries:
        Row([(0.0, name, 9.0), (10.0, what, 74.0)])
    full = [b for b in GroundBars if len(BarLandings[b]) == BarTerms]
    Head("Ground bars by terminal (no spare on %s)" % ", ".join(full), keep=8)
    for bar in GroundBars:
        n, used = 0, BarLandings[bar]
        for i, wires in enumerate(used):
            Row([(0.0, bar if i == 0 else "", 8.0), (8.5, str(i + 1), 3.0), (12.5, "; ".join(w for _, w in wires), 71.0)])
        if len(used) < BarTerms:
            Row([(0.0, "", 8.0), (8.5, "%d" % (len(used) + 1) if len(used) + 1 == BarTerms else
                                  "%d-%d" % (len(used) + 1, BarTerms), 4.0), (12.5, "spare", 71.0)])
    Head("Abbreviations")
    for name, what in NameAbbrev:
        Row([(0.0, name, 18.0), (19.0, what, 65.0)])
    TitleBlock(sh, 256, 186, 92, 21.5, [
        "RMR control panel: names and terminals",
        "Sheet 2C (2A, 2B: the decks; 2D: the panel). Legal 14 x 8.5 in, 100 %.",
        "Robot-MakingRobot, docs/wiring. Drawn 2026-10-20 (issue #171), revised 2026-12-23 (#570).",
        "Status: design, not yet built or tested.",
        "Circuits: sheet 1. Positions: sheet 3. Wiring: sheets 2A, 2B.",
    ])
    return sh


# ---- sheet 2D: the operator panel

# A render of the operator panel as it might look, seen from the front: the 10 in touch screen with the
# Pi behind it, S1 (the power knob, its H1 lamp inside), S2 (the E-stop) and S3 (Reset), as ordered on
# 2026-09-14: a 22 mm latching rotary selector with a green 110 V lamp, a 2NC red mushroom, and a blue
# momentary button. The screen shows the Touch UI's Jog tab. The housing behind the plate is not
# designed yet; the plate, the display and the controls come from the layout below. A faint extension of the housing,
# inside a dashed outline round the whole future panel, holds a pad of arrow keys and a select key to
# drive the screen without touching it; nothing about it is designed (OpNav).
# Issue #218 added S6 (green, Start / Resume) and S7 (red, Stop), two 22 mm flush buttons read by the Pi
# on GPIO 16 and 25, and took the layout the owner laid out on the bench on 2026-11-11: the screen in the
# middle, S2 above S1 to its left, and S3, S6, S7 from top to bottom to its right. Issue #219 moved S3 into
# the left column (owner, 2026-11-11): E-stop, Reset and power on one side, so recovering from an E-stop
# never reaches across the screen, and the right column keeps only the Pi's soft Start and Stop.
OpScale = 1.75                                     # real mm per paper mm
OpNav = (34.0, 24.0, 28.0)                         # future pad: key pitch, arrow key side, select key diameter

# The operator panel's layout (issue #219), shared by sheet 2D and tools/build_operator_panel.py, which
# builds the FreeCAD model in CAD/13_control_box. Millimetres, origin at the centre of the display's
# front face, x to the right and y up as the operator sees the panel.
# The display, from the owner's 3D scan of 2026-11-11 (CR-Scan Otter, 0.27 mm voxels; the scan stays
# out of git in CAD/DisplayScan), taken face down on a table whose plane fits to 0.11 mm rms, so the
# table is its front face. The scan reads 159.7 mm where the owner measured 160.
OpDisplay = (244.7, 159.7, 5.4)                    # body at 1 to 3 mm off the front face: width, height, corner R
OpDisplayWall = 8.0                                # its sides run straight back from the front face this far
OpDisplayEdge = 10.0                               # ... then round over onto the back, which is this far back at the edge
OpDisplayBack = 13.3                               # the back rises to this next to the rear housing
OpHousing = (150.7, 96.6, 9.5, 40.5)               # rear housing: width, height, corner R, its back face from the front
OpVesaHalf = 37.5                                  # VESA 75 holes at +-37.5 (the scan: +-37.6, centred within 0.2)
OpVesaHoleD = 4.0                                  # M4; the scan cannot see into the holes, so their depth is unknown
OpPorts = (-34.0, 30.0, 20.0, 28.0)                # port openings in the housing's left end: y from, y to, depth from, to
# The display's two fans vent through the rear housing's back face (owner's photo, 2026-11-12): a ring of
# slots each, seen in the scan centred at (+-41, -2) and about 40 mm across (the photo, scaled by the
# VESA pitch: 38). The bracket must leave both open, and nothing may sit closer behind them than
# OpFanExhaust, so the air can turn and leave sideways.
OpFans = [(41.0, -2.0), (-41.0, -2.0)]             # grille centres, x and y as the layout's
OpFanD = 40.0                                      # grille diameter
OpFanClear = 3.0                                   # bracket cut-out radius beyond the grille
OpFanExhaust = 20.0                                # least depth of free air behind a grille
OpBezel = (14.0, 12.0)                             # owner: front face edge to the lit area, short sides and long sides
OpLit = (OpDisplay[0] - 2 * OpBezel[0], OpDisplay[1] - 2 * OpBezel[1])   # 216.7 x 135.7, a 10.1 in 16:10 panel
OpWindowMargin = 3.0                               # window = lit area plus this all round, so the plate's edge does not
                                                   # shade the UI's edge targets (tab bar, Connected) seen off axis
OpWindow = (OpLit[0] + 2 * OpWindowMargin, OpLit[1] + 2 * OpWindowMargin)
# The front plate, laser cut from the owner's 1/8 in cast acrylic. S2's collar clamps the plate and its
# yellow legend plate together, so plate + legend plate must stay within OpPlateMaxT: 3/16 in (4.76) with
# a 1.5 mm legend plate would be 6.26. A thicker plate needs the real legend plate measured first.
OpPlate = (408.0, 228.0, 1.0)                      # width, height, corner R: the 2020 ring behind it clears the
                                                   # controls' bodies and the cradle (OpFrameGap); a corner R
                                                   # above 1 would leave the ring's square corners showing past it
OpPlateT = 3.175                                   # 1/8 in
# The controls: name, kind, x, y. The bench layout of 2026-11-11 (issue #218) with S3 moved under S2 (#219):
# the left column is E-stop, Reset, power; the right is Start and Stop. The columns sit far enough
# out that the bodies behind the plate (OpRearBody) clear the cradle.
OpControls = [("S2", "estop", -158.0, 66.0), ("S3", "blue", -158.0, 0.0), ("S1", "selector", -158.0, -50.0),
              ("S6", "green", 158.0, 35.0), ("S7", "red", 158.0, -35.0)]
# Assumed, not measured: each control's body behind the plate (square across, depth from the plate's back
# face) and its parts in front of the plate (diameter, height).
OpRearBody = {"estop": (40.0, 60.0), "selector": (32.0, 55.0), "blue": (32.0, 50.0), "green": (32.0, 50.0),
              "red": (32.0, 50.0)}
OpLegendPlate = (60.0, 1.5)                        # S2's yellow legend plate
OpFront = {"estop": (40.0, 30.0), "selector": (30.0, 9.0), "blue": (30.0, 9.0), "green": (30.0, 9.0),
           "red": (30.0, 9.0)}
# The printed cradle behind the plate: a ring round the display's straight sides, screwed to the plate
# from the front (M3 into heat-set inserts), locates the display. A printed bracket standing on the ring
# presses it forward against the plate through closed-cell foam pads on the rear housing's back face. No
# screw goes into the VESA holes: with one, the bracket would fix the display's depth twice over.
OpCradleGap, OpCradleWall, OpCradleDepth = 0.5, 10.0, 7.0
# The cradle in two PETG pieces for a 256 mm bed (Bambu P1S): split on its top and bottom sides with a
# 24 mm half lap, clear of the bracket's legs and of every screw. The plate holds each piece with four
# M3 screws, so the lap only keeps the pocket's walls in line.
OpCradleLap = (16.0, 40.0, 0.2)                    # lap from x, to x, gap at each end of a tongue (as printed and
                                                   # fitted by the owner, 2026-11-12)
OpPrintBed = 256.0                                 # Bambu P1S, square
OpBracket = (95.0, 5.0, 30.0)                      # pad plate side, thickness, width of the legs and the arm
OpBracketGap = 0.0                                 # bracket to housing, installed: the face bears on the housing
OpBracketPress = 0.0                               # how much shorter the printed legs are than the gap they span.
                                                   # The angled struts make the bracket stiff, so any interference
                                                   # loads the display hard: it is printed to exact contact, 2 mm
                                                   # shorter than the foam design (owner, 2026-11-12); shim if it rattles
OpPadD = 15.0                                      # foam pads, one by each VESA hole, when OpBracketGap > 0
# The bracket is a trapezoid seen from the side (owner, 2026-11-12: "/_\" rather than an upside-down U):
# from each end of the pad plate a straight strut runs down at an angle, past the housing's side and over
# the display's back, to a foot on the ring. An M3 x OpLegScrewL goes down through each foot into the
# ring's inserts at x = +-8, its head reached straight from behind through a counterbore cut down through
# the strut, so a short screw does (the owner has nothing over M3 x 30).
OpLegFoot = 6.0                                    # foot thickness on the ring
OpLegStrut = (3.0, 6.0)                            # strut: starts this far past the housing's side, thickness
OpLegClear = 2.0                                   # least gap from a strut to the display
OpLegScrewX = 8.0                                  # the two foot screws, x = +-8 (the fitted cradle's inserts)
OpLegCbore = 6.2                                   # access counterbore over each screw head (M3 socket head 5.5)
OpScrewD, OpInsertD, OpInsertL = 3.4, 4.2, 6.0     # M3 clearance, heat-set insert hole (the owner drills it out to
                                                   # suit), its depth: 6 of the ring's 7 mm (owner wants 6 to 8,
                                                   # 2026-11-12), so a 1 mm floor stays (set flush: a melt
                                                   # lip on the ring's front would hold it off the plate)
OpInsert = (4.0, 5.0)                              # the insert: M3 x 4 x 5 from the owner's stock (lengths 4, 6, 8;
                                                   # 5 OD), leaving 2 mm of the hole for melt and the screw tip
OpScrewHeadD = 5.5                                 # M3 pan head
OpCradleScrewL = 8.0                               # M3 x 8 through the plate into the ring's front inserts
OpLegScrewL = 10.0                                 # M3 x 10 through each foot into the ring's back inserts


def OpRing():
    """The cradle ring: pocket (w, h, r), outside (w, h, r), and the centre lines of its sides (x, z)."""
    bw, bh, br = OpDisplay
    iw, ih, ir = bw + 2 * OpCradleGap, bh + 2 * OpCradleGap, br + OpCradleGap
    return (iw, ih, ir), (iw + 2 * OpCradleWall, ih + 2 * OpCradleWall, ir + OpCradleWall), \
        (iw / 2 + OpCradleWall / 2, ih / 2 + OpCradleWall / 2)


def OpCradleScrews():
    """Screws through the plate into the ring's front: two on each side, clear of S2's legend plate."""
    rx, rz = OpRing()[2]
    return [(sx * rx, sz * 45.0) for sx in (1, -1) for sz in (1, -1)] + \
           [(sx * 60.0, sz * rz) for sx in (1, -1) for sz in (1, -1)]


def OpLegScrews():
    """Screws down the bracket's legs into the ring's back, on its top and bottom sides."""
    rz = OpRing()[2][1]
    return [(sx * OpLegScrewX, sz * rz) for sx in (1, -1) for sz in (1, -1)]


# The frame (owner, 2026-11-11): a ring of 2020 (6 mm slot, the 1000 mm sticks of the frame order, 4 spare)
# on the plate's back edge stiffens the 1/8 in acrylic, and two vertical spines behind the display carry a
# monitor spring arm on their back slots. Joints: the side posts are tapped M5 at their ends (the M5 tap,
# 4.2 core) and held by M5 x 30 through 5.56 mm holes drilled across the top and bottom rails, from the
# rails' outer faces; each riser is tapped M5 at its back end and held by M5 x 30 through a 5.56 mm hole
# drilled across its spine, from the spine's back face (never through the rail: that head would sit under
# the acrylic). As built: OpAsBuilt. Each M5 x 30 takes a DIN 125 washer, since its head bridges the 6 mm slot
# on 1.35 mm of lip.
# Each riser's front end stands on the rail's back face with a cast corner bracket on both sides
# (OpRiserBrackets), because pulling the panel to move the arm puts that joint in tension. The plate screws
# to the ring with M5 x 8 into M5 roll-in T-nuts, and the arm's VESA plate to the spines with M4 x 8 into
# M4 roll-in T-nuts: the arm's own M4 x 10 to 16 would bottom on the slot floor.
OpProfile = 20.0                                   # 2020
# The owner's word on the built frame (issue #527); how its joints hold was not reported.
OpAsBuilt = ("assembled by the owner, no frame issues reported, 2026-12-11; by the rail's drawing a 5.0 bore gives M5 "
             "little thread, so use M6 if a joint is rebuilt or works loose")
OpFrameGap = 3.0                                   # least clearance from the ring to a control's body or the cradle
OpFrameScrewD, OpFrameScrewHeadD = 5.5, 8.7        # M5 x 8 socket head through the plate into the ring's front slot
OpSpineX, OpSpineY = 50.0, 62.0                    # spines' centre lines at x = +-50 (VESA 100), their front face
                                                   # Y 62: each spine crosses half a fan grille (OpFans), so it
                                                   # stands 21.5 mm behind the vents, not 10.5
OpArmVesa = 100.0                                  # the arm's VESA plate, screwed to the spines' back slots
OpArmPlate = (120.0, 3.0)                          # assumed: the arm's plate, square, thickness
OpBracketKit = 17.0                                # cast corner bracket, 17 x 20 mm (the kit's listing)
OpRiserBrackets = 2                                # per riser, one each side
OpFrameScrewL, OpArmScrewL, OpJointScrewL = 8.0, 8.0, 30.0   # M5 plate screws, M4 arm screws, M5 joint screws


def OpFrameScrews():
    """M5 x 8 through the plate into the ring: two up each post, five along each rail, off S2's legend plate."""
    w, h, p = OpPlate[0], OpPlate[1], OpProfile
    return [(sx * (w / 2 - p / 2), sz * 30.0) for sx in (1, -1) for sz in (1, -1)] + \
           [(x, sz * (h / 2 - p / 2)) for x in (0.0, 100.0, -100.0, 170.0, -170.0) for sz in (1, -1)]


def OpFrameCuts():
    """The 2020 pieces: (name, count, length mm)."""
    w, h, p = OpPlate[0], OpPlate[1], OpProfile
    return [("rail (top, bottom)", 2, w), ("post (left, right)", 2, h - 2 * p), ("spine", 2, h),
            ("riser", 4, OpSpineY - p)]


def OpFrameSticks():
    """How many 1000 mm sticks the frame's pieces take, first fit by decreasing length (as NestSticks)."""
    sticks = []
    for L in sorted((L for _, n, L in OpFrameCuts() for _ in range(n)), reverse=True):
        for s in sticks:
            if sum(q + Kerf for q in s) + L + Kerf <= StickL - EndTrim:
                s.append(L)
                break
        else:
            sticks.append([L])
    return len(sticks)


def OpRoundRect(x0, y0, w, h, r):
    """A closed rectangle with corner radius r as (x, y, bulge) vertices, counter-clockwise: a bulge of
    tan(22.5 deg) on the vertex before each corner makes that segment a quarter circle."""
    q = math.tan(math.pi / 8)
    x1, y1 = x0 + w, y0 + h
    return [(x0 + r, y0, 0.0), (x1 - r, y0, q), (x1, y0 + r, 0.0), (x1, y1 - r, q),
            (x1 - r, y1, 0.0), (x0 + r, y1, q), (x0, y1 - r, 0.0), (x0, y0 + r, q)]


def OpPlateDxf():
    """The operator panel's front plate for the laser (issue #219), as DxfDoc writes the panels: R12,
    millimetres, layer CUT. Drawn as the operator sees it, so cut it front face up: origin at the
    plate's bottom-left corner, x to the right, y up. The outline, the window, the five control holes,
    the cradle's M3 holes and the ring's M5 holes, all from the layout that sheet 2D and the model use."""
    w, h, r = OpPlate
    c = (w / 2, h / 2)
    ww, wh = OpWindow
    contours = [("poly", OpRoundRect(0.0, 0.0, w, h, r)),
                ("poly", OpRoundRect(c[0] - ww / 2, c[1] - wh / 2, ww, wh, 1.0))]
    contours += [("circle", c[0] + x, c[1] + y, OpHoleD) for _, _, x, y in OpControls]
    contours += [("circle", c[0] + x, c[1] + y, OpScrewD) for x, y in OpCradleScrews()]
    contours += [("circle", c[0] + x, c[1] + y, OpFrameScrewD) for x, y in OpFrameScrews()]
    if w + 2 * NestGap > min(SheetW, LaserBed[0]) or h + 2 * NestGap > min(SheetH, LaserBed[1]):
        raise ValueError("the operator plate does not fit a 24 x 18 in sheet on the laser bed")
    return DxfDoc((w, h), contours)


def OpBomUse():
    """What the operator panel takes from the frame's stock (issue #219)."""
    screws = len(OpFrameScrews())
    return {"sticks": OpFrameSticks(), "brackets": 4 * OpRiserBrackets, "m5 nuts": screws, "m5 x 8": screws,
            "m4 nuts": 4, "m4 x 8": 4, "m5 x 30": 8}
# Measured by the owner on 2026-11-11: every 22 mm device's threaded collar is 21.8 mm across, and its
# nut reaches through a front plate 5 to 6 mm thick at most; S2's base clamps with two angled screws
# whose rounded tips bear on the plate's back face; the screen has a VESA 75 pattern on its back.
OpCollarD = 21.8                                   # measured collar diameter, mm
OpHoleD = 22.3                                     # hole to cut for it: the usual 22 mm device hole, unverified here
OpPlateMaxT = 5.0                                  # thickest front plate the collars clamp, lower end of 5 to 6 mm
OpVesa = 75.0                                      # screen mount pattern on its back, mm square
OpWiring = [
    ("S1 power knob", "NO, 110 V", "X1 1 in, X1 2 out", "110 V door cable (M20 gland)"),
    ("H1 lamp, in S1", "110 V", "X1 2 and X1 3 (N)", "110 V door cable"),
    ("panel PE", "", "PE 3", "110 V door cable"),
    ("S2 E-stop", "NC1", "X2 1 (+24 V), X2 2 (node X)", "E-stop loop, cores 1, 2 (LF)"),
    ("S2 E-stop", "NC2", "Pi GPIO %s and GND, 1 k to 3V3" % Gpio("E-stop sense"), "at the panel"),
    ("S2 E-stop", "NC3", "X2 4 (coils' 0 V side), X2 5 (0V-P 1)", "E-stop loop, cores 4, 5 (LF)"),
    ("S3 Reset", "NO", "X2 2 (node X) to X2 3 (node Z)", "E-stop loop, cores 2, 3 (LF)"),
    ("S6 Start", "NO", "Pi GPIO %s and GND" % Gpio("S6"), "at the panel"),
    ("S7 Stop", "NO", "Pi GPIO %s and GND" % Gpio("S7"), "at the panel"),
    ("touch screen", "HDMI, USB", "Pi 5", "at the panel"),
    ("touch screen", "DC-12V jack", "12 V DC-DC (F1-3)", "12 V pigtail (LF)"),
    ("Pi 5", "5 V in", "5 V PSU (F1-2)", "5 V feed (LF)"),
    ("Pi 5", "USB", "Mega", "USB cable (UF)"),
    ("Pi 5", "GPIO %s" % ", ".join(PiTowerGpio), "tower SSRs (GND to their inputs -)", "tower inputs (UF)"),
]
OpDefs = """<defs>
<linearGradient id="opHousing" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E4E4E4"/><stop offset="1" stop-color="#B8B8B8"/></linearGradient>
<linearGradient id="opBezel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3A3A3A"/><stop offset="1" stop-color="#161616"/></linearGradient>
<radialGradient id="opRed" cx=".38" cy=".35" r=".7"><stop offset="0" stop-color="#EE7766"/><stop offset=".55" stop-color="#CC3311"/><stop offset="1" stop-color="#7A1E0A"/></radialGradient>
<radialGradient id="opBlue" cx=".38" cy=".35" r=".7"><stop offset="0" stop-color="#88BBEE"/><stop offset=".6" stop-color="#4477AA"/><stop offset="1" stop-color="#22446A"/></radialGradient>
<radialGradient id="opGreen" cx=".4" cy=".35" r=".7"><stop offset="0" stop-color="#CCEEBB"/><stop offset=".55" stop-color="#228833"/><stop offset="1" stop-color="#11441A"/></radialGradient>
<radialGradient id="opGrey" cx=".38" cy=".35" r=".7"><stop offset="0" stop-color="#DDDDDD"/><stop offset=".6" stop-color="#777777"/><stop offset="1" stop-color="#333333"/></radialGradient>
<radialGradient id="opRing" cx=".5" cy=".5" r=".5"><stop offset=".7" stop-color="#F2F2F2"/><stop offset="1" stop-color="#8C8C8C"/></radialGradient>
</defs>"""


def BuildOperatorPanel():
    """Sheet 2D: the operator panel rendered from the front, its wiring, and the future arrow pad."""
    sh = Sheet("RMR operator panel")
    DrawFrame(sh, "RMR control panel: operator panel",
              "Sheet 2D: the operator panel from the front at 1:1.75 (plate, window and display as modelled in "
              "CAD/13_control_box; the controls' sizes assumed), and what each control wires to. The dashed outline "
              "is the panel as it may grow.")
    sh.Add(OpDefs)
    X0, Y0, S = 14.0, 27.0, OpScale

    def P(x, y):
        return X0 + x / S, Y0 + y / S

    def Rect(x, y, w, h, fill, stroke="#000", sw=0.3, rx=0.0, extra=""):
        px, py = P(x, y)
        sh.Add('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="%s"%s/>'
               % (Fmt(px), Fmt(py), Fmt(w / S), Fmt(h / S), Fmt(rx / S), fill, stroke, Fmt(sw), extra))

    def Disc(x, y, d, fill, stroke="#000", sw=0.25, extra=""):
        px, py = P(x, y)
        sh.Add('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="%s"%s/>'
               % (Fmt(px), Fmt(py), Fmt(d / 2 / S), fill, stroke, Fmt(sw), extra))

    def Label(x, y, lines, size=1.6, fill="#000", bold0=True):
        px, py = P(x, y)
        for i, s2 in enumerate(lines):
            sh.Text(px, py + i * size * 1.25, s2, size=size if i == 0 else size * 0.85, fill=fill, anchor="middle",
                    weight="bold" if (i == 0 and bold0) else "normal")

    def Plate(x, y, w, lines):
        Rect(x - w / 2, y, w, 9.5 + 4.5 * (len(lines) - 1), "#FFFFFF", sw=0.2, rx=1.5)
        Label(x, y + 6.0, lines, size=1.45)

    W, H = OpPlate[0], OpPlate[1]

    def L(x, y):                                   # layout (centre, y up) to the sheet's housing frame
        return W / 2 + x, H / 2 - y

    # the plate, the window onto the display and the lit area, the controls, the screw heads and mounting holes
    # the panel as it may grow: a faint extension joined to the housing's right edge, and a dashed
    # outline round both. Drawn first, so the housing's own outline stays on top where they meet
    pitch, key, sel = OpNav
    ext = 2 * pitch + key + 28.0
    Rect(W - 8.0, 0, ext + 8.0, H, "url(#opHousing)", stroke="none", sw=0, rx=8.0, extra=' fill-opacity=".35"')
    Rect(0, 0, W + ext, H, "none", sw=0.35, rx=8.0, extra=' stroke-dasharray="1.6 1"')
    Rect(0, 0, W, H, "url(#opHousing)", sw=0.4, rx=8.0)
    # the window in the plate onto the display, and the lit area inside it
    sw_, sh_ = OpWindow
    sx, sy = L(-sw_ / 2, sh_ / 2)
    Rect(sx, sy, sw_, sh_, "url(#opBezel)", sw=0.3, rx=1.0)
    aw, ah = OpLit
    ax, ay = L(-aw / 2, ah / 2)
    Rect(ax, ay, aw, ah, "#1E1E24", stroke="#000", sw=0.2)
    # the Touch UI's Jog tab, roughly as it draws in its tol-dark theme
    Rect(ax, ay, aw, 13.0, "#2B2B33", stroke="none", sw=0)
    Label(ax + 22.0, ay + 8.5, ["RMR Touch"], size=1.7, fill="#FFFFFF")
    Rect(ax + aw - 46.0, ay + 3.0, 42.0, 7.5, "#4477AA", stroke="none", sw=0, rx=2.0)
    Label(ax + aw - 25.0, ay + 8.2, ["Connected"], size=1.3, fill="#FFFFFF")
    Label(ax + aw - 92.0, ay + 8.5, ["X 385.00  Y 120.00  Z 10.00"], size=1.2, fill="#BBCCEE", bold0=False)
    tabs = ["Jog", "Recipe", "Log", "Spin", "Console", "Program", "Advanced"]
    tw = aw / len(tabs)
    for i, t in enumerate(tabs):
        Rect(ax + i * tw + 0.8, ay + 14.5, tw - 1.6, 9.0, "#4477AA" if i == 0 else "#33333C", stroke="none", sw=0, rx=1.5)
        Label(ax + (i + 0.5) * tw, ay + 20.6, [t], size=1.25, fill="#FFFFFF", bold0=i == 0)
    cx, cy, b = ax + 62.0, ay + 72.0, 22.0
    for dx, dy, arrow in ((0, -1, "Y+"), (0, 1, "Y-"), (-1, 0, "X-"), (1, 0, "X+")):
        Rect(cx + dx * (b + 3.0) - b / 2, cy + dy * (b + 3.0) - b / 2, b, b, "#4477AA", stroke="none", sw=0, rx=3.0)
        Label(cx + dx * (b + 3.0), cy + dy * (b + 3.0) + 2.5, [arrow], size=1.7, fill="#FFFFFF")
    Rect(cx - b / 2, cy - b / 2, b, b, "#228833", stroke="none", sw=0, rx=3.0)
    Label(cx, cy - 0.5, ["HOME", "ALL"], size=1.25, fill="#FFFFFF")
    zx = ax + 135.0
    for i, t in enumerate(("Z up", "Z down")):
        Rect(zx, ay + 38.0 + i * 31.0, 30.0, 26.0, "#4477AA", stroke="none", sw=0, rx=3.0)
        Label(zx + 15.0, ay + 53.5 + i * 31.0, [t], size=1.4, fill="#FFFFFF")
    for i, t in enumerate(("Step  1 mm", "Feed  3000 mm/min", "A  B  C axes")):
        Rect(ax + 172.0, ay + 38.0 + i * 21.0, 44.0, 16.0, "#33333C", stroke="none", sw=0, rx=2.0)
        Label(ax + 194.0, ay + 48.0 + i * 21.0, [t], size=1.2, fill="#DDDDDD", bold0=False)
    Label(sx + sw_ / 2, sy + sh_ + 7.0, ["window onto the 10.1 in display, Pi 5 behind it (Touch UI, Jog tab)"],
          size=1.5, bold0=False)

    # the M3 pan heads of the cradle screws, and the M5 heads into the 2020 ring
    for x, y in OpCradleScrews():
        Disc(*L(x, y), OpScrewHeadD, "#555555", sw=0.15)
    for x, y in OpFrameScrews():                   # M5 socket heads into the 2020 ring behind the plate
        Disc(*L(x, y), OpFrameScrewHeadD, "#777777", sw=0.15)

    # the controls where OpControls puts them: the E-stop on its yellow plate and the power knob with its
    # lamp to the left of the screen; Reset, then the soft Start and Stop the Pi reads (issue #218), to its right
    text = {"S2": ["S2  E-STOP", "push to stop, twist to release"], "S1": ["S1  POWER, H1 lamp", "on: K1 in, lamp lit"],
            "S3": ["S3  RESET", "motor power back after an E-stop"], "S6": ["S6  START", "Run All, or resume a hold"],
            "S7": ["S7  STOP", "soft stop (M410): the run ends"]}
    fills = {"blue": "url(#opBlue)", "green": "url(#opGreen)", "red": "url(#opRed)"}
    for name, kind, x, y in OpControls:
        kx, ky = L(x, y)
        if kind == "estop":
            Disc(kx, ky, OpLegendPlate[0], "#EEDD88", sw=0.3)
            Disc(kx, ky, 34.0, "url(#opRing)", sw=0.2)
            Disc(kx, ky, OpFront["estop"][0], "url(#opRed)", sw=0.35)
            Label(kx, ky - 5.0, ["EMERGENCY"], size=1.15, fill="#FFFFFF")
            Label(kx, ky + 6.5, ["STOP"], size=1.15, fill="#FFFFFF")
            Plate(kx, ky + OpLegendPlate[0] / 2 + 3.0, 56.0, text[name])
        elif kind == "selector":
            Disc(kx, ky, 30.0, "url(#opRing)", sw=0.25)
            Disc(kx, ky, 23.0, "url(#opGreen)", sw=0.3)
            Rect(kx - 3.0, ky - 10.0, 6.0, 20.0, "#1C3A20", stroke="none", sw=0, rx=2.5,
                 extra=' transform="rotate(45 %s %s)"' % tuple(Fmt(v) for v in P(kx, ky)))
            Label(kx - 20.0, ky - 8.0, ["0"], size=1.4)
            Label(kx + 20.0, ky - 8.0, ["I"], size=1.4)
            Plate(kx, ky + 17.0, 56.0, text[name])
        else:
            Disc(kx, ky, 30.0, "url(#opRing)", sw=0.25)
            Disc(kx, ky, 22.0, fills[kind], sw=0.3)
            Plate(kx, ky + 18.0, 56.0, text[name])

    # the future arrow pad, in the extension drawn first above: four arrow keys round a select key,
    # to move between the screen's controls and press one without touching the screen
    cx, cy = W + ext / 2, 80.0
    ghost = ' fill-opacity=".4" stroke-dasharray="1 .7"'
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        kx_, ky_ = cx + dx * pitch, cy + dy * pitch
        Rect(kx_ - key / 2, ky_ - key / 2, key, key, "#777777", sw=0.25, rx=3.0, extra=ghost)
        tip, base, half = 7.0, -5.0, 6.0          # the arrow: tip along (dx, dy), base across it
        pts = [(kx_ + dx * tip, ky_ + dy * tip), (kx_ + dx * base - dy * half, ky_ + dy * base + dx * half),
               (kx_ + dx * base + dy * half, ky_ + dy * base - dx * half)]
        d = "M" + " L".join("%s %s" % tuple(Fmt(v) for v in P(x, y)) for x, y in pts) + " Z"
        sh.Add('<path d="%s" style="fill:#FFFFFF;fill-opacity:.85" stroke="none"/>' % d)
    Disc(cx, cy, sel + 6.0, "url(#opRing)", sw=0.25, extra=ghost)
    Disc(cx, cy, sel, "#228833", sw=0.25, extra=ghost)
    Label(cx, cy + 1.5, ["SELECT"], size=1.3, fill="#FFFFFF")
    Label(cx, 18.0, ["FUTURE"], size=1.8, fill="#555555")
    Label(cx, cy + pitch + key / 2 + 14.0, ["arrow keys and select"], size=1.4, fill="#555555")
    px, py = P(W + 8.0, cy + pitch + key / 2 + 26.0)
    for i, s2 in enumerate(["To use the screen without touching it (gloves,",
                            "dirty hands). Not designed: how the keys reach",
                            "the Pi (a USB keypad sends arrows and Enter with",
                            "no new wiring; GPIO keys would need new bridge",
                            "actions, as S6 and S7 have), and how the Touch",
                            "UI moves between its controls."]):
        sh.Text(px, py + i * 2.0, s2, size=1.35, fill="#555555")

    # what the front plate must allow for, from the owner's measurements
    nx, ny = 168.0, 164.0
    sh.Text(nx, ny, "Front plate (measured 2026-11-11)", size=2.1, weight="bold")
    for i, s2 in enumerate([
            "S1, S2, S3, S6, S7: a %.1f mm hole each; their collars measure %.1f mm." % (OpHoleD, OpCollarD),
            "Cut one test hole first: %.1f mm is the usual 22 mm device hole, not read" % OpHoleD,
            "off these parts' listings.",
            "Plate %.0f to 6 mm thick at most, less any legend plate under a collar" % OpPlateMaxT,
            "(S2's yellow plate): the collar nuts reach no further.",
            "S2's base clamps with two angled screws whose round tips bear on the",
            "plate's back: keep the back flat and bare round its hole.",
            "Screen: VESA %.0f x %.0f on its back, from the scan of 2026-11-11." % (OpVesa, OpVesa),
            "Model (issue #219): CAD/13_control_box, plate %.0f x %.0f x %.2f," % (OpPlate[0], OpPlate[1], OpPlateT),
            "window %.1f x %.1f onto a %.1f x %.1f display; a 2020 ring" % (OpWindow[0], OpWindow[1], OpDisplay[0],
                                                                         OpDisplay[1]),
            "behind it, and two spines for a monitor arm (VESA %.0f)." % OpArmVesa]):
        sh.Text(nx, ny + 3.6 + i * 2.15, s2, size=1.3)

    # what each control wires to
    tx, ty = 14.0, 164.0
    sh.Text(tx, ty, "Behind the panel", size=2.1, weight="bold")
    cols = (0.0, 30.0, 58.0, 118.0)
    for j, h in enumerate(("control", "contact", "lands on", "cable (by)")):
        sh.Text(tx + cols[j], ty + 3.4, h, size=1.3, fill="#555555")
    for i, row in enumerate(OpWiring):
        for j, s2 in enumerate(row):
            sh.Text(tx + cols[j], ty + 6.2 + i * 2.15, s2, size=1.3, weight="bold" if j == 0 else "normal")
    TitleBlock(sh, 256, 186, 92, 21.5, [
        "RMR control panel: operator panel",
        "Sheet 2D (2A, 2B: the decks; 2C: names). Legal 14 x 8.5 in, 100 %.",
        "Robot-MakingRobot, docs/wiring. Drawn 2026-10-20 (#171), revised 2026-12-23 (#570).",
        "Status: plate and 2020 frame laid out (#219); the arm not chosen.",
        "Circuits: sheet 1. Terminals: sheet 2C.",
    ])
    return sh


# ---- sheet 2E: terminal block colors

# The terminal blocks come from the two GUETNEU kits of the 2026-09-14 order (B0GYRMR3W9): 60 blocks each
# in six colors, the split not listed, and no white. The PE blocks are the green-yellow grounding blocks
# (USLKG 5, BomRows), which bond to their rail. A block takes the color of the wire class that lands on
# it, so the colors follow the terminal plan. Two exceptions: the mains neutral is grey, for want of white
# blocks, and the +5.4 V servo supply is yellow (its wire is red), so that it is never taken for +24 V. The
# kits' plain green blocks look like PE and do not bond to the rail, so no block is green.
KitColors = ("red", "yellow", "blue", "black", "green", "grey")
KitEach = 20                       # blocks of each color in the two kits: the listing's photos show 10 of
                                   # each per kit, though it does not state the split (count them)
# Single-color packs of the same GUETNEU block (6.2 mm pitch, 42.5 long), so the kits' end covers and
# bridges fit them: sheet 2E needs more blue and grey than the kits hold (issue #209). Prices read on
# WireDate.
ColorPacks = {"blue": ("B0CJB9LSHR", 100, 21.99), "grey": ("B0BXKCPVS1", 100, 23.99)}
BlockUse = {"blue": "every 0 V terminal: 0V-P, 0V-S and the supplies' own (sheet 2E)",
            "grey": "the mains neutral, signals and spares (sheet 2E)"}
BlockColorOf = {"ac": "black", "va": "red", "ve": "red", "lv": "yellow", "zp": "blue", "zs": "blue",
                "zl": "blue", "sg": "grey", "pe": "green-yellow"}
BlockRole = {"ac": "110 VAC line", "N": "110 VAC neutral", "va": "+24 V always on (FB1)",
             "ve": "+24 V cut by the E-stop (FB2)", "lv": "+5.4 V servo, +5 V Pi", "zp": "0 V power (0V-P)",
             "zs": "0V-S signal 0 V", "zl": "0 V of the servo and Pi supplies", "sg": "signal",
             "pe": "PE", "": "spare"}
BlockFill = {"black": "#222222", "grey": TolGrey, "red": TolRed, "blue": TolBlue, "yellow": "#EECC66",
             "green-yellow": "url(#tbGreenYellow)"}
BlockDefs = ('<defs><pattern id="tbGreenYellow" width="2" height="2" patternUnits="userSpaceOnUse" '
             'patternTransform="rotate(45)"><rect width="2" height="2" fill="#228833"/>'
             '<rect width="1" height="2" fill="#CCBB44"/></pattern></defs>')


def TerminalColors(lo, up):
    """{(deck, block, n): (color, role)} for every terminal of TerminalBlocks, from the classes of the wires
    that land on it in sheets 2A and 2B. A wire class carries its color across a terminal's two sides and
    through block bridges; a terminal on the net of a block terminal labelled N is the mains neutral.
    Raises if a terminal's wires ask for two colors, a class has no block color, or a color is not in the
    kits."""
    out = {}
    for deck, d in (("lower", lo), ("upper", up)):
        cls, parent = {}, {}

        def Find(e):
            while parent.get(e, e) != e:
                e = parent[e]
            return e

        def Union(a, b):
            parent[Find(a)] = Find(b)

        def Real(e):
            return "." in e and "#" not in e     # a terminal, not a slot, grommet or cable end
        for w in d.Wires:
            for e in (w["a"], w["b"]):
                cls.setdefault(e, set()).add(w["cls"])
            if Real(w["a"]) and Real(w["b"]):
                Union(w["a"], w["b"])
        keys = [k for dk, k in TerminalBlocks if dk == deck and k not in NonKitBlocks]
        for key in keys:
            labels, bridges = d.Labels[key]
            for n in range(1, len(labels) + 1):
                Union("%s.%da" % (key, n), "%s.%db" % (key, n))
            for i, j in bridges:
                Union("%s.%da" % (key, i + 1), "%s.%da" % (key, j + 1))
        neutral = {Find("%s.%da" % (k, n + 1)) for k in keys for n, lab in enumerate(d.Labels[k][0])
                   if lab == "N"}
        for key in keys:
            for n in range(1, len(d.Labels[key][0]) + 1):
                ends = ("%s.%da" % (key, n), "%s.%db" % (key, n))
                classes = set().union(*(cls.get(e, set()) for e in ends))
                missing = classes - set(BlockColorOf)
                if missing:
                    raise ValueError("terminal %s %d: no block color for wire class %s"
                                     % (key, n, ", ".join(sorted(missing))))
                isN = Find(ends[0]) in neutral and classes == {"ac"}
                colors = {"grey" if isN else BlockColorOf[c] for c in classes} or {"grey"}
                if len(colors) > 1:
                    raise ValueError("terminal %s %d: its wires (%s) ask for blocks of %s"
                                     % (key, n, ", ".join(sorted(classes)), " and ".join(sorted(colors))))
                color = colors.pop()
                if color != "green-yellow" and color not in KitColors or color == "green":
                    raise ValueError("terminal %s %d: no %s block in the kits" % (key, n, color))
                role = BlockRole["N"] if isN else ", ".join(BlockRole[c] for c in sorted(classes)) or BlockRole[""]
                out[(deck, key, n)] = (color, role)
    return out


def BlocksNeeded(colors):
    """{color: blocks needed}: one per terminal of the plan (TerminalColors()), and for green-yellow one
    more per DIN rail but the 110 V one, whose PE bar has its own, and PE-H's and PE-UL's second. Raises if the
    kits and the
    color packs hold fewer blocks of a color than that."""
    need = {}
    for c, _ in colors.values():
        need[c] = need.get(c, 0) + 1
    need["green-yellow"] = (need.get("green-yellow", 0) + len([s for s in DeckSolids() if s["kind"] == "rail"]) - 1
                            + HubPeBlocks - 1 + PulPeBlocks - 1)
    for c, n in need.items():
        have = KitEach + ColorPacks.get(c, ("", 0, 0.0))[1]
        if c != "green-yellow" and n > have:
            raise ValueError("sheet 2E needs %d %s blocks; the kits and packs hold %d" % (n, c, have))
    return need


def PeBlocksNeeded():
    """Green-yellow grounding blocks: one per DIN rail (the 110 V rail's is one of its PE bar's), the rest
    of the PE bar, and X0's PE terminal."""
    return (len([s for s in DeckSolids() if s["kind"] == "rail"]) - 1 + PeBarTerms + 1 + HubPeBlocks - 1
            + PulPeBlocks - 1)


def BlockChip(sh, x, y, color, w=3.0, h=2.2):
    sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="#000" stroke-width=".2"/>'
           % (Fmt(x), Fmt(y), Fmt(w), Fmt(h), BlockFill[color]))


def RailStrip(sh, rail, d, deck, colors, x0, y, title):
    """One DIN rail at 1:1 along its length from x0: its terminal blocks in their colors with the label
    above and the number below each, end clamps grey, end covers white, other parts dashed. The rail is drawn
    from end to end as its parts set them (rail["need"]): a piece cut longer (issue #395) has bare rail past
    them, which the title gives, since the field rail as cut, 347 mm, is longer than the sheet's frame."""
    a0, a1 = rail.get("need", (rail["a0"], rail["a1"]))
    H = 10.0
    bare = (a0 - rail["a0"], rail["a1"] - a1)
    sh.Text(x0, y - 8.6, "%s: %s mm%s" % (title, Mm(rail["a1"] - rail["a0"]),
                                          ", drawn %s: the rail past the drawn ends, %s mm at the front end and %s "
                                          "at the back, is not drawn" % (Mm(a1 - a0), Mm(bare[0]),
                                                                                Mm(bare[1]))
                                          if sum(bare) > DinCutTol else ""), size=2.2, weight="bold")
    sh.Rect(x0, y + 3.0, a1 - a0, 4.0, "rail")
    for key, label, b0, b1 in rail["run"]:
        x = x0 + b0 - a0
        if key == "PETerm" and label not in d.Labels:
            # a rail's own USLKG 5 ground block, not a block of the terminal plan (P-UL's drains, issue #277)
            BlockChip(sh, x, y, "green-yellow", b1 - b0, H)
            sh.Text(x + (b1 - b0) / 2, y - 0.9, "PE", size=1.35, anchor="middle")
        elif key in ("Term", "PETerm"):
            w = PartSize[key][0]
            labels = d.Labels[label][0]
            for i, lab in enumerate(labels):
                BlockChip(sh, x + i * w, y, colors[(deck, label, i + 1)][0], w, H)
                sh.Text(x + (i + 0.5) * w, y - 0.9, lab, size=1.35, anchor="middle")
                if label != "X2":                  # X2 goes by its labels alone (X2Labels)
                    sh.Text(x + (i + 0.5) * w, y + H + 2.3, str(i + 1), size=1.35, anchor="middle", fill="#444444")
            sh.Wire([(x + 0.3, y - 3.2), (x + 0.3, y - 3.7), (b1 - a0 + x0 - 0.3, y - 3.7),
                     (b1 - a0 + x0 - 0.3, y - 3.2)], "sym")
            sh.Text((x + x0 + b1 - a0) / 2, y - 4.6, label, size=2.0, anchor="middle", weight="bold")
        elif key == "Cover":
            sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="#fff" stroke="#000" stroke-width=".2"/>'
                   % (Fmt(x), Fmt(y - 0.6), Fmt(b1 - b0), Fmt(H + 1.2)))
        elif key == "Stop":
            sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="#888888" stroke="#000" stroke-width=".2"/>'
                   % (Fmt(x), Fmt(y + 1.5), Fmt(b1 - b0), Fmt(H - 3.0)))
        else:
            sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="#fff" stroke="#000" stroke-width=".2" '
                   'stroke-dasharray="1 .6"/>' % (Fmt(x), Fmt(y), Fmt(b1 - b0), Fmt(H)))
            sh.Text(x + (b1 - b0) / 2, y + H / 2 + 0.6, label or key, size=1.6, anchor="middle", fill="#444444")


def BlockRanges(colors, deck, key, n):
    """[(first, last, color, role)]: the terminals of one block in runs of the same color and role."""
    out = []
    for i in range(1, n + 1):
        c, r = colors[(deck, key, i)]
        if out and out[-1][2:] == (c, r):
            out[-1] = (out[-1][0], i, c, r)
        else:
            out.append((i, i, c, r))
    return out


def BuildTerminalColors():
    """Sheet 2E: the color of every terminal block, from the terminal plan, each terminal rail at 1:1."""
    sh = Sheet("RMR control panel terminal block colors")
    DrawFrame(sh, "RMR control panel: terminal block colors",
              "Sheet 2E: the color of every terminal block, read from the wire lists that draw sheets 2A and 2B, "
              "so it follows the terminal plan. Each rail at 1:1 along its length, front of the box at the left.")
    sh.Add(BlockDefs)
    lo, up = DeckSheet("lower")[1], DeckSheet("upper")[1]
    colors = TerminalColors(lo, up)
    rails = [(UpperRails()["field"], up, "upper", "Field rail, upper deck", 33.0),
             (UpperRails()["logic"], up, "upper", "Logic rail, upper deck", 63.0),
             (LowerRails()["110 V"], lo, "lower", "110 V rail, lower deck", 93.0)]
    for rail, d, deck, title, y in rails:
        RailStrip(sh, rail, d, deck, colors, 10.0, y, title)
    # below the field rail's strip, which reaches x 345 since issue #277
    sh.Text(260.0, 60.0, "Grey: end clamp", size=1.6)
    sh.Text(260.0, 63.0, "White: end cover", size=1.6)
    sh.Text(260.0, 66.0, "Dashed: not a kit block (P-UL: pluggable, not chosen)", size=1.6)
    sh.Text(260.0, 69.0, "Blocks 6.2 mm wide, printed at 100 %", size=1.6)

    # the rule, left
    x, y = 8.0, 116.0
    sh.Text(x, y, "A block takes the color of the wire that lands on it", size=2.2, weight="bold")
    rule = [("black", "110 VAC line"),
            ("grey", "110 VAC neutral (the kits have no white), signals and spares"),
            ("red", "+24 V, always on and cut by the E-stop"),
            ("blue", "every 0 V: 0V-P, 0V-S and the supplies' own (blue wire, white bands)"),
            ("yellow", "+5.4 V servo supply: its wire is red, the block says it is not 24 V"),
            ("green-yellow", "PE: grounding blocks, which bond to their rail")]
    for i, (c, text) in enumerate(rule):
        BlockChip(sh, x, y + 2.0 + i * 3.4, c)
        sh.Text(x + 4.2, y + 3.8 + i * 3.4, text, size=1.7)
    sh.Lines(x, y + 25.5, ["Never use the kits' plain green blocks: they look like PE and do not",
                           "bond to the rail. What lands on each terminal: sheet 2C."], size=1.6, lead=2.3)

    # how many of each, left
    y = 149.0
    sh.Text(x, y, "Blocks needed", size=2.2, weight="bold")
    need = BlocksNeeded(colors)
    perRail = len([s for s in DeckSolids() if s["kind"] == "rail"]) - 1
    if need["green-yellow"] != PeBlocksNeeded():
        raise ValueError("sheet 2E counts %d green-yellow blocks, the BoM %d" % (need["green-yellow"],
                                                                                PeBlocksNeeded()))
    order = ["grey", "blue", "red", "black", "yellow", "green-yellow"]
    for i, c in enumerate(o for o in order if o in need):
        yy = y + 3.6 + i * 2.9
        BlockChip(sh, x, yy - 1.8, c)
        sh.Text(x + 4.2, yy, c, size=1.7)
        sh.Text(x + 34.0, yy, str(need[c]), size=1.7, anchor="end")
        sh.Text(x + 37.0, yy, ("USLKG 5 or the kits' grounding blocks, %d of them one per other DIN rail, %d the "
                               "second of PE-UL and PE-H" % (perRail, HubPeBlocks + PulPeBlocks - 2))
                if c == "green-yellow" else
                ("the kits and a %d-pack" % ColorPacks[c][1]) if c in ColorPacks else "the kits", size=1.5)
    sh.Lines(x, y + 23.0, [
        "The two kits hold 120 blocks in six colors; the listing does not give the split, but its",
        "photos show 10 of each per kit, 20 in all. The blue and grey packs in the BoM (issue #209)",
        "are the same GUETNEU block and cover those two; count the other colors before wiring.",
        "The per-rail blocks are not placed on sheets 2A, 2B and 3 yet (ADR-0014), except the field",
        "rail's, beside P-UL, which takes the storage strip's beam cable drains (ADR-0031)."], size=1.5, lead=2.15)

    # block by block, middle
    tx, ty = 128.0, 116.0
    sh.Text(tx, ty, "Block by block", size=2.2, weight="bold")
    cols = [0.0, 13.0, 23.0, 50.0]
    for j, h in enumerate(["Block", "No.", "Color", "Wire class"]):
        sh.Text(tx + cols[j], ty + 4.0, h, size=1.5, fill="#555555")
    sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#000" stroke-width=".2"/>'
           % (Fmt(tx), Fmt(ty + 5.0), Fmt(tx + 122.0), Fmt(ty + 5.0)))
    yy = ty + 7.6
    for deck, key in TerminalBlocks:
        if key in NonKitBlocks:
            continue
        d = lo if deck == "lower" else up
        for j, (a, b, c, role) in enumerate(BlockRanges(colors, deck, key, len(d.Labels[key][0]))):
            if j == 0 and yy > ty + 8.0:
                sh.Add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#999" stroke-width=".12"/>'
                       % (Fmt(tx), Fmt(yy - 1.75), Fmt(tx + 122.0), Fmt(yy - 1.75)))
            if j == 0:
                sh.Text(tx, yy, key, size=1.6, weight="bold")
            no = ", ".join(X2Labels[a - 1:b]) if key == "X2" else str(a) if a == b else "%d-%d" % (a, b)
            sh.Text(tx + cols[1], yy, no, size=1.6)
            BlockChip(sh, tx + cols[2], yy - 1.75, c, 2.6, 2.0)
            sh.Text(tx + cols[2] + 3.4, yy, c, size=1.6)
            sh.Text(tx + cols[3], yy, role, size=1.6)
            yy += 2.45
    if yy > 207.0:
        raise ValueError("sheet 2E: the block table runs off the page")

    TitleBlock(sh, 256, 186, 92, 21.5, [
        "RMR control panel: terminal block colors",
        "Sheet 2E (2A, 2B: the decks; 2C: terminals). Legal 14 x 8.5 in, 100 %.",
        "Robot-MakingRobot, docs/wiring. Drawn 2026-10-22 (issue #207), revised 2026-12-23 (#570).",
        "Status: design, not yet built.",
        "Colors from the wire lists of sheets 2A and 2B.",
    ])
    return sh


# ---------------------------------------------------------------- sheets 3 and 4: enclosure

# Envelope from the owner: 18 in deep x 13.5 in wide x 11 in tall. x = depth (front 0 -> back),
# y = width (left 0 -> right), z = height (floor 0 -> top). Millimetres.
# The 18 in depth (457.2) was rounded down to whole millimetres for a cut-to-order rail; the rails are
# now cut in the shop, and 457 also leaves the 18 in sheet edge for the plates. The width was 13 in
# (330) until 2026-10-21: the measured 24 V PSU is 11 mm wider than the assumed one, and across the
# lower deck at the old K2 the fuse rail, its duct channel, K2, the lane along K2's top face, MainsGap and the
# PSU need 301 of the frame's inside width; 13.5 in gives 302.9 (ADR-0018, issue #202).
BoxD, BoxW, BoxH = 457.0, 342.9, 279.4
Frame = 20.0                       # 2020 extrusion on every edge
ZoneFill = {"110": "#FFAABB", "24": "#EEDD88", "drv": "#77AADD", "log": "#99DDFF",
            "fld": "#44BB99", "frame": "#DDDDDD"}   # Paul Tol "light" scheme
PostFill = "#BBBBBB"
LidFill = "#BBCC33"                # Tol light "pear": the lid ring lifts off
PlateFill = "#555555"              # aluminum plate seen edge-on
BracketFill = "#888888"

# Frame stack-up, shared by sheets 3 and 4 and the two plate DXFs. The frame is built like a
# platform-framed house, in two modules. Lower module: the base plate (under the whole frame;
# the box stands on it), the bottom ring and four lower posts. Upper module, built and wired on
# the bench: the mid ring (the platform), the upper plate on top of it, four upper posts
# standing on the plate, and the lid ring. It drops onto four M6 studs in the lower post tops,
# which pass through the mid ring and the plate into sockets in the upper posts and locate the
# two decks to each other.
# Materials (ADR-0009): both decks are 1/16 in 5052-H32, sheared and drilled in the shop through
# a template cut on the laser. The base plate is the floor of the 110 VAC compartment, and the
# upper plate is its ceiling, so neither is plastic. Only the side and top panels are acrylic:
# 1/8 in cast, McMaster 8560K259 (24 x 24 in, trimmed to 24 x 18), which McMaster lists with a
# thickness tolerance of -0.025 to +0.015 in (2.54 to 3.56 mm). The panel screw passes
# ScrewFits() at both ends of that range.
BasePlateT = 1.5875                # 1/16 in 5052-H32 aluminum
UpPlateT = 1.5875                  # the same sheet stock
PanelT = 3.175                     # 1/8 in cast acrylic side and top panels, nominal
# Every part stands on a 35 mm top-hat DIN rail screwed to its deck. EN 60715 makes that rail 7.5 or
# 15 mm tall; the rails on hand measure 7.5 (owner, 2026-10-17): slotted aluminum rails from the 2026-09-14
# order (B0BFFSMBC7, "7.5mm High"; issue #158), four 17.75 in and four 12.5 in (DinStock, issue #395). Parts without
# DIN feet (TB6600s, the Mega) sit on a printed clip that adds Clip over the rail's top
# face (the 2026-10-15 assumption; measure the first printed clip).
DinRailH = 7.5
Clip = 10.0
PartClear = 3.0                    # from the top of a part to the plate or ring over it
RingClear = 3.0                    # from a rail end or a part to the inside of the frame ring

# The sensor hub's DIN carrier (#234, ADR-0027): a Pico-class board and its ADC, long axis across the rail, at most
# this long along it (the sensors lead); a wider carrier goes back to the control box lead before it is built.
SensorHubAlong = 45.0
# Part sizes in mm: (along its DIN rail, across it, listed height, sourced, mount). A sourced size
# is measured or read from a datasheet or a listing's dimension drawing (listings read 2026-10-17)
# and is drawn solid; an assumed size is drawn dashed. The parts are the ones the 2026-10-06 panel
# reference names as delivered. Mount: "rail" stands on the rail's top face, so MountedH() adds
# DinRailH (conservative for parts whose feet hook under the flanges); "clip" adds the rail and
# a printed clip; "incl" already includes the rail (Phoenix gives UK 2,5 heights on NS 35/7,5);
# "plate" stands on the deck itself.
PartSize = {
    "TB6600": (28.0, 96.0, 68.0, True, "clip"),  # measured 96 x 68 x 28
    "SSR": (6.1, 88.1, 70.9, True, "rail"),      # LClCTC SSR-41FDD on its 41F-1Z socket, B0D95FQVL6
                                                 # drawing: 0.24 x 3.47 x 2.79 in
    "K1": (36.1, 82.0, 65.0, True, "rail"),      # BAOMAIN HC1-63, B01J1RFZSY: 1.42 x 3.23 x 2.56 in
    "Ctr": (53.5, 90.0, 56.7, True, "rail"),     # K2 and K3, the E-stop contactors (issue #570, ADR-0045): Finder
                                                 # 22.64.0.024.4717, 95.8 across with the clip out, 56.7 over the rail
                                                 # (data sheet S22EN, XII-2026, p. 14)
    "KS": (6.2, 87.8, 72.1, True, "rail"),       # the motor bus sense relay, Finder 38.51.7.024.5050 (S38EN, I-2026,
                                                 # outline drawing, p. 13)
    "FB1": (153.0, 47.8, 43.2, True, "rail"),    # 12-way like FB2: the 2026-09-14 order brought two
                                                 # 12-position modules, not the 6-way (issue #158)
    "FB2": (153.0, 47.8, 43.2, True, "rail"),    # OONO 12-way, B08PT47SFD drawing
    "Bar": (20.0, 78.0, 53.0, True, "rail"),     # uxcell 1 in 9 out, B07XB8DY7Z: 78 x 53 x 20
    "Term": (6.2, 42.5, 42.0, True, "incl"),     # UK 2.5 B (GUETNEU kit B0GYRMR3W9); Phoenix UK 2,5 B
                                                 # per Conrad: 42.5 x 6.2 x 42
    "PlugTerm": (3.5, 42.5, 42.0, False, "incl"),  # P-UL's pole: WAGO 2020-1201 X-COM S-Mini 1-conductor/1-pin
                                                 # carrier terminal block for 35 x 7.5 rail, push-in, 1 mm2, its
                                                 # plug a WAGO 2020 female connector (issue #277). Width 0.138 in
                                                 # (3.5 mm), as Standard Electric Supply's listing gives it; WAGO's
                                                 # data sheet not read. That listing gives 1.909 in (48.5 mm) "H":
                                                 # if that is across the rail it is 6 mm over the row (open item),
                                                 # so the 42.5 x 42 here are the UK 2.5 B's, assumed
    "PETerm": (6.2, 42.5, 42.0, False, "incl"),  # Erayco USLKG5N ground block, B07M9LDK8F: 6.2 wide;
                                                 # depth and height assumed (issue #158)
    "Cover": (2.0, 42.5, 42.0, False, "incl"),   # end cover between terminal groups
    "Stop": (8.0, 42.5, 42.0, False, "incl"),    # end clamp
    "F0": (18.0, 80.0, 60.0, False, "rail"),     # Dinkle DK4-TF(5x20) fuse holder, B0F1DQLG89 (issue
                                                 # #158); not measured, so this assumed size stays
    "F3": (54.0, 82.0, 66.0, False, "rail"),     # BAOMAIN RT18-32(X) 3-pole fuse holder for 10 x 38 mm
                                                 # fuses, B08XNZ4DG3 (issue #205): 18 a pole; no
                                                 # drawing, so depth and height are assumed over the
                                                 # 77-79 x 60-61 retailers give for one RT18-32 pole
    "Mega": (99.0, 53.0, 35.0, False, "clip"),   # A000067 board, lying along its rail on a DIN carrier
                                                 # with the screw shield; the 35 is assumed
    "PSU6": (35.0, 90.0, 54.5, True, "rail"),    # servo supply: Mean Well DDR-30G-5 set to 5.4 V
                                                 # (ADR-0021, issue #244): 35 W x 90 H x 54.5 D on
                                                 # TS35 (DDR-30-SPEC, 2026-03-31)
    "PSU5": (35.0, 90.0, 54.5, True, "rail"),    # Pi supply: Mean Well DDR-30G-5 set so the Pi 5
                                                 # reads 5.1 V at 5 A (ADR-0021); the same size
    "DDR12": (52.5, 90.0, 54.5, True, "rail"),   # Mean Well DDR-60G-12, the screen's 12 V (ADR-0020):
                                                 # 52.5 W x 90 H x 54.5 D on TS35 (DDR-60-SPEC,
                                                 # 2026-03-31, mechanical page)
    "ShieldBar": (216.0, 13.0, 13.0, False, "plate"),  # the motor shields' bar, a Siemens EC2GB152 like the PE
                                                 # bars (issue #269); not measured: 216 long is its package's
                                                 # 8.50 in (Menards, EC2GB15PU), 13 its 0.50 in depth
    "GndBar": (73.0, 11.1, 22.0, False, "plate"),  # the plates' ground bars, Square D PK7GTA (issue #546): 2.87 in (73)
                                                 # long, 0.437 in (11.1) and 0.312 in (7.9) across (Schneider's data
                                                 # sheet, which does not say which of the two stands up, so the plan
                                                 # takes the larger); 22 tall with its wire screws is assumed
    "Hub": (SensorHubAlong, 42.5, 40.0, False, "rail"),  # the sensor hub's DIN carrier (ADR-0027, issue #336): not
                                                 # built. Along the rail the sensors lead's limit; across it the
                                                 # field row's 42.5, and 40 tall, both assumed (HubBand())
}


def MountedH(key):
    """Height of a part above its deck, rail and clip included."""
    h, mount = PartSize[key][2], PartSize[key][4]
    return h + {"rail": DinRailH, "clip": DinRailH + Clip, "incl": 0.0, "plate": 0.0}[mount]


# Cable entries (owner, 2026-10-17): desk grommets in place of cable glands, large enough to pass a
# USB-B plug, with a slit rubber base: ZLTASYRY 4-pack (B0DYZP4256). Its listing, read on BomDate,
# gives a 2 in (50 mm) hole and 2.36 in overall; its drawing gives the sleeve 1.97 in across and
# the grommet 0.83 in tall with its flange, so about 16 mm of sleeve stands inside a 3 mm wall. A
# 3 mm wall grips the sleeve poorly: a ring cut from the acrylic offcut is pressed onto the sleeve
# behind the wall. Caliper one grommet before cutting; the hole and the ring bore follow it.
GrommetHole = 50.0
GrommetFlange = 2.36 * 25.4
GrommetSleeve = 1.97 * 25.4
RingOD, RingGrip = 64.0, 0.2       # ring bore = sleeve - RingGrip, a press fit: cut one ring first
GrommetsInPack = 4
HeadM5 = 8.7                       # M5 socket head across, as its pack lists it (ISO 4762 allows 8.72
                                   # knurled): each grommet flange clears the panel screws
HeadM5H = 5.0                      # and 5 tall (ISO 4762 k for M5), standing proud of what it holds
EntryEdge = 1.0                    # from a ring's edge to the rail behind the panel
RingName = "Grommet ring"
# One grommet per entry, halfway up its panel's window: (panel, u of the centre, what leaves there,
# the packing study's name for the exit). Issue #277 (ADR-0031): the storage strip left of the box is full
# (#275), so the left wall keeps only the strip's own cables. UL (the library beams, on P-UL) and ULM (the
# strip motors U and A, at the back run's end) stay where the storage interface (revision C) matches them.
# UF stays on the Mega's centre line (Mega USB, Pi GPIO). UR carries the six gantry and syringe block motor
# cables from the motor duct, in the free strip in front of the shield bar. UB (upper back) carries every
# gantry, syringe block and spin coater field cable and the camera's USB; LB (lower back) the ODrive's 24 V and
# J11, in line with the lower duct, and the sensor hub's cables (issue #336); LF (lower front, which replaces the
# lower left LL) the operator panel's Pi 5 V, screen 12 V and E-stop loop, and the hub's USB. UB and LB stand clear
# of the back wall's mains span (MainsSpan); RunChecks() and PanelChecks() hold each one.
CableEntries = [("Upper side, left", 182.0, "the strip's beam cables (P-UL)", "UL"),
                ("Upper side, left", 390.0, "the strip motors U and A", "ULM"),
                ("Upper front", 110.0, "Mega USB, Pi GPIO, camera USB", "UF"),
                ("Upper side, right", 120.0, "the gantry and syringe block motors, gantry PE", "UR"),
                ("Upper back", 70.0, "gantry, syringe block and spin coater field cables, the tower", "UB"),
                ("Lower front", 130.0, "Pi 5 V feed, screen 12 V, E-stop loop, sensor hub USB", "LF"),
                ("Lower back: inlet and Q0", 80.0, "ODrive 24 V feed, J11, sensor hub cables, SDP810 tubes", "LB")]
# Driver current, each TB6600's DIP setting, on its label on sheet 2B and in interface.md: U and A drive the storage
# towers' worm stages at 0.5 A (owner, 2026-11-28, #300, ADR-0030; tools/stowage_interface.py Axes); the others are
# not set on the sheets.
DriverAmps = {"X": "not set", "Y1": "not set", "Y2": "not set", "Z": "not set", "A": "0.5 A", "B": "not set",
              "C": "not set", "U": "0.5 A"}
# The motor cables by entry (ADR-0031): the strip motors leave by ULM through the back run, the rest by UR.
UlmAxes = ("A", "U")
UrAxes = tuple(ax for ax in ("X", "Y1", "Y2", "Z", "A", "B", "C", "U") if ax not in UlmAxes)
# Motor and signal bundles outside the box keep this far apart (#275's near-length rule): a motor entry's
# hole and a signal entry's hole at least this far apart, edge to edge (RunChecks()).
BundleGap = 42.0

# The lower bay, from the deck to the underside of the upper plate, is the larger of two needs: the
# tallest lower part plus PartClear; and, when a lower wall has a cable
# entry, a window between the bottom ring and the mid ring that holds its grommet ring EntryEdge clear
# of both rails, 66 tall, so a 106 bay, which rules here. ADR-0011 records the change
# from ADR-0010's 78.6. The 24 V supply's cover is not in the list: BracketChecks() and tools/psu_board.py hold its
# height to the mid ring's brackets over it.
LowerKeys = ("K1", "Ctr", "KS", "FB1", "FB2", "Bar", "Term", "PETerm", "F0", "PSU6", "PSU5", "Hub")
LowBayParts = max(MountedH(k) for k in LowerKeys) + PartClear
LowTallest = max(LowerKeys, key=MountedH)
LowBayEntry = (RingOD + 2 * EntryEdge + 2 * Frame
               if any(p.startswith("Lower") for p, _, _, _ in CableEntries) else 0.0)
LowBay = max(LowBayParts, LowBayEntry)
DrvH = MountedH("TB6600")          # TB6600 standing on its 96 x 28 base, on rail and clip
LoDeck = BasePlateT                # lower deck floor: top of the base plate
UpPlate0 = LoDeck + LowBay         # underside of the upper plate = top of the mid ring
UpDeck = UpPlate0 + UpPlateT       # upper deck floor
MidF0 = UpPlate0 - Frame           # underside of the mid ring
TopIn = BoxH - Frame               # underside of the lid ring = upper post tops
LowPostL = MidF0 - LoDeck          # the lower posts set the mid ring height
UpPostL = TopIn - UpDeck
RingLong, RingShort = BoxD - 2 * Frame, BoxW - 2 * Frame
# Every post end tap is M6 (owner, 2026-12-11, issue #527): the rail's centre bore BoreD is the M6 tap drill, and
# an M5 tap cuts almost nothing in it. PostThread is the locating studs' and the lid screws'; PostTapChecks() holds
# both to the bore.
PostThread = "M6"
StudL, StudLow = 50.0, 12.0        # M6 x 50 rod; thread in a lower post top
StudSock = StudL - StudLow - Frame - UpPlateT  # what reaches into the upper post's socket
# Slots in the upper plate for the rail-leg screw of each upper-post bracket, on the ring
# centre line, 25 to 39 mm from the plate edge, so any 20 mm cast bracket lands in them.
BracketSlotA, BracketSlotB = 25.0, 39.0
# 2020 profile: European-standard 2020 with a 6 mm slot, the same slot as OpenBuilds V-slot
# (Rat Rig lists V-slot 2020 with a 6 mm slot, 6 mm deep), bought as 1000 mm sticks (IXGNIJ
# B08PQPJYHX, 6 mm slot, +/-0.5 mm cuts). The profile drawing of the rail on hand (owner, 2026-12-11, issue
# #527) gives a 6.2 slot, a 1.8 lip, an 11 chamber, a 7.8 square core and a 5.0 centre bore. BoreD was 4.2,
# assumed, until then. SlotOpen and SlotDepth stay 6.0, on the safe side of the drawing's 6.2 and
# (20 - RailCore) / 2 = 6.1: ScrewFits() then stops every tip 0.6 short of the real floor. The photo in CAD/ is
# not this profile: it measures a 5.2 to 5.3 mm slot and a 4.3 mm bore, which matches McMaster 5537T101 (5 mm
# slot, 6.3 deep, 4.3 bore), so it sets no value here.
SlotOpen, SlotLip, SlotDepth, SlotCavity, BoreD = 6.0, 1.8, 6.0, 11.0, 5.0
RailCore = 7.8                     # the square core round the bore (the same drawing)
# A screw into a slot T-nut must stop short of the slot floor and still catch three threads of
# the nut, which sits under the lip: SlotLip + 3 pitches <= tip past the rail face <=
# SlotDepth - 0.5. ScrewFits() checks every joint against that before anything is drawn.
WasherM5 = 1.0                     # DIN 125 flat washer thickness
BracketLegT = 3.5                  # cast 2020 corner bracket leg; assumed, measure the first one
BracketW = 17.0                    # across the bracket: the BoM's TOCLUX kit lists 17 x 20 mm
JointScrews = [
    # (joint, thread, length, stack under the head: plate, leg and washers)
    # The plate rows are M5 since rev C of both plates (issue #516): M5 x 8 would leave 6.41 past the face, over
    # SlotDepth - 0.5, so the plates take M5 x 6 and the bracket leg M5 x 10, each into a kit sliding T-nut.
    ("base plate to bottom ring, from below", "M5", 6, [BasePlateT]),
    ("upper plate to mid ring", "M5", 6, [UpPlateT]),
    ("upper-post bracket leg through the upper plate", "M5", 10, [BracketLegT, UpPlateT]),
    ("acrylic panel to the frame", "M5", 8, [PanelT]),
    ("aluminum back panel to the frame", "M5", 8, [WasherM5, BasePlateT]),
    # the gantry mount (GantryChecks) adds its rows with the mount: through a bracket leg, its spacer and the
    # panel into a lower post, and through the other leg into a gantry member, each into an M5 roll-in T-nut
]
ThreadPitch = {"M4": 0.7, "M5": 0.8, "M6": 1.0}


def ScrewFits():
    """[(joint, screw, tip past the rail face, threads caught in the T-nut)]; raises if any
    screw would bottom on the slot floor or catch fewer than three threads."""
    out = []
    for joint, thread, length, stack in JointScrews:
        tip = length - sum(stack)
        caught = (tip - SlotLip) / ThreadPitch[thread]
        if tip > SlotDepth - 0.5 or caught < 3.0:
            raise ValueError("%s: %s x %d leaves %.2f mm past the face (%.1f threads)"
                             % (joint, thread, length, tip, caught))
        out.append((joint, "%s x %d" % (thread, length), tip, caught))
    return out


# Screws through a deck plate into a plain nut under it (DIN rails, ducts, on either deck): each must
# carry the nut's full height and two threads past it. Under the base plate a tip must end 1 mm over
# the floor where the plate sags most. Under the upper plate the nut and tail hang into the lower bay,
# so they must end PartClear over whatever stands under the rail or duct they hold down (HangGaps).
# The nut is ISO 4032's: 4.7 tall at most, 8 across flats. A DIN 934 nut is shorter (4) and as wide, so it passes
# too. The DIN rail's and the duct's base thicknesses are assumed: measure one of each.
# The shield bar's screws take the same nut, from the M5 assortment, and an external tooth washer (DIN 6797 A,
# 0.6 thick; measure one) between bar and plate. The bar is not measured, so sheet 4 gives their length from its
# foot (OpenScrews, issue #264). The plates' ground bars take their kit's own screws (BarChecks, issue #546).
PlainNutH = {"M5": 4.7}
HexNutAcross = {"M5": 8 / math.cos(math.radians(30))}   # across corners, sharp
ToothWasherT = 0.6
DinRailBaseT = 1.0                 # TS35 x 7.5 steel rail base, assumed
DuctBaseT = 2.5                    # McMaster slotted duct base, assumed
FootH = 0.51 * 25.4                # the rubber feet: the base plate's underside stands this high
FootD = 25.4                       # ... and this far across (the BoM's B08B87SRRG, "1 in diameter", on hand)
# The feet stand under the long bottom rails, each on a plate-to-ring screw's hole: FootRingHole counts along a long
# rail's ring holes (RingHoles()) from each end, 0 the first one in. The foot's M5 takes the place of that hole's
# plate screw and goes through the foot and the base plate into the same kit sliding T-nut (issue #527: the owner's
# placement, confirmed 2026-12-11).
# FootCentres and FootRailIn follow from it. From issue #350 until then each foot had its own hole in the plate, 15
# from the rail's end (RevCFeet); before that the feet were centred on the posts, where the 1 in feet reached 2.7
# past the frame's front and back faces, into the gantry's lower members (GantryChecks() now checks it). FootStack
# is the foot from its steel washer to its bottom face, what the screw passes before the plate: OWED, caliper one
# foot. Until then FootScrew has no length. RollInNutL is an M5 T-nut's length along the slot (assumed): a foot's
# nut keeps that from the next plate screw's.
FootRingHole = 0
FootStack = None
RollInNutL = 11.0
DeckPlateT = {"base": BasePlateT, "upper": UpPlateT}
ScrewEnd = 15.0                    # least distance from a rail or duct screw to either end of its run
MidBracket = 20.0                  # the mid ring's inside corner brackets in plan: a square this wide in
                                   # each corner, up to the plate (TOCLUX lists 17 x 20 mm; not measured)
# Each rail and duct screw takes a plain nut with medium strength (blue) threadlocker and no washer (owner,
# 2026-12-11, issue #535). The nylon insert lock nuts drawn until then were never ordered. The threadlocker goes on
# the threads below the plate just before the nut: the duct's base is plastic, so it stays off that, and a duct
# screw is only snugged. LockLines is that rule as sheet 4 prints it.
LockLines = ["Rail and duct nuts, both plates: no washer; blue threadlocker on the threads below the plate just before "
             "the nut, kept off",
             "the duct's plastic base. Duct screws only snug. Let it cure (time on its label) before the box is moved."]
ThroughScrews = [
    # (joint, thread, length, stack under the head over the plate, the DeckSolids kind it holds down)
    # M5 since issue #516. OWED: the slot width of the aluminum DIN rails on hand (an M5 needs 5.2 or more) and
    # the McMaster duct base's holes; neither is measured, so neither is checked here.
    ("DIN rail to its plate", "M5", 12, [DinRailBaseT], "rail"),
    ("duct to its plate", "M5", 12, [DuctBaseT], "duct"),
]


def NutFits():
    """[(joint, screw, thread past the nut)]; raises if a screw leaves under two threads past its
    nut, if its tip under the base plate ends within 1 mm of the floor where that plate sags most
    (PlateSag), or if its nut and tail under the upper plate end within PartClear of what stands
    under them (HangGaps); OpenScrews checks the plate screws not chosen yet."""
    floor = FootH - PlateSag(E5052, Nu5052, BasePlateT) - 1.0
    out = []
    for joint, thread, length, stack, _ in ThroughScrews:
        tails = {p: length - sum(stack) - t for p, t in DeckPlateT.items()}
        past = min(tails.values()) - PlainNutH[thread]
        if past < 2 * ThreadPitch[thread]:
            raise ValueError("%s: %s x %d leaves %.1f mm past the nut" % (joint, thread, length, past))
        if tails["base"] > floor + 1e-6:
            raise ValueError("%s: %s x %d ends %.2f mm under the base plate, past the %.2f mm that the feet "
                             "leave over the floor less the plate's sag and 1 mm"
                             % (joint, thread, length, tails["base"], floor))
        out.append((joint, "%s x %d" % (thread, length), past))
    HangGaps()
    OpenScrews()
    return out


def UnderUpperPlate():
    """[(box, top, name)]: what stands under the upper plate, top as a height over the lower deck: the
    lower deck's solids, the mid ring and the ring's inside corner brackets (MidBracket)."""
    F = Frame
    under = [(s["box"], s["top"], "lower deck's " + (s["label"] or s["key"] or s["kind"]))
             for s in DeckSolids() if s["deck"] == "lower"]
    under += [(b, LowBay, "mid ring") for b in ((0, 0, BoxD, F), (0, BoxW - F, BoxD, BoxW), (0, 0, F, BoxW),
                                                (BoxD - F, 0, BoxD, BoxW))]
    under += [((x, y, x + MidBracket, y + MidBracket), LowBay, "mid ring's corner bracket")
              for x in (F, BoxD - F - MidBracket) for y in (F, BoxW - F - MidBracket)]
    return under


def TailRoom(fp):
    """(longest tail, name): how far a screw may reach under the upper plate over the plan footprint fp
    (x0, y0, x1, y1) of its nut, PartClear over the tallest thing under it with the plate sagged by
    PlateSag; name says what that is."""
    tops = [(top, name) for (c0, d0, c1, d1), top, name in UnderUpperPlate()
            if c0 < fp[2] and fp[0] < c1 and d0 < fp[3] and fp[1] < d1]
    top, name = max(tops, default=(0.0, "lower deck"))
    return LowBay - PlateSag(E5052, Nu5052, UpPlateT) - PartClear - top, name


def RunFootprint(s, r, onCentre, head, ends=None):
    """Plan footprint of the nuts of screws along an upper run s (a DeckSolids dict) whose holes come from
    the final layout: anywhere along it at least ends (low end, high end; ScrewEnd at both if None) from its
    ends, on its centre line (a DIN rail's slots) or across its base with a socket head head across on the
    base, and the nut's half across corners r past that. Raises if the run is too short for both."""
    ends = (ScrewEnd, ScrewEnd) if ends is None else ends
    x0, y0, x1, y1 = s["box"]
    a0, b0, a1, b1 = (x0, y0, x1, y1) if s["alongX"] else (y0, x0, y1, x1)   # a along the run
    if a1 - a0 < ends[0] + ends[1] - 1e-9:
        raise ValueError("the upper deck's %s is %.1f mm long, too short for a screw %s and %s mm from its ends"
                         % (s["label"] or s["block"], a1 - a0, Mm(ends[0]), Mm(ends[1])))
    b0, b1 = ((b0 + b1) / 2, (b0 + b1) / 2) if onCentre else (b0 + head / 2, b1 - head / 2)
    fp = (a0 + ends[0] - r, b0 - r, a1 - ends[1] + r, b1 + r)
    return fp if s["alongX"] else (fp[1], fp[0], fp[3], fp[2])


EndStep = 0.1                      # a run's first-screw distance (RunScrewEnds) goes up in these steps


def RunScrewEnds(u, thread, tail):
    """(low end, high end, what sets them): the least distance from each end of the upper run u (a DeckSolids
    dict) to its first screw, ScrewEnd or more in EndStep steps, at which every nut from there to the run's
    middle keeps its tail PartClear over what stands under it (TailRoom; the plate sagged by PlateSag). The low
    end is the run's front end (along x) or its left end (along y). What sets them names what stands under a
    nut at ScrewEnd, at either end, or is None when ScrewEnd clears at both ends. Issue #516: an M5 nut under the upper
    FIELD rail at ScrewEnd from its front end stands over the mid ring's corner bracket (MidBracket, modelled
    as a solid square, not measured). Raises if no distance up to the run's middle clears."""
    x0, y0, x1, y1 = u["box"]
    half = ((x1 - x0) if u["alongX"] else (y1 - y0)) / 2
    r, onCentre, head = HexNutAcross[thread] / 2, u["kind"] == "rail", SocketHead[thread][0]
    RunFootprint(u, r, onCentre, head)    # raises if the run is too short for a screw ScrewEnd from each end
    out, why = [], []
    for side in (0, 1):
        k = 0
        while True:
            e = round(ScrewEnd + k * EndStep, 6)
            if e > half + 1e-9:
                raise ValueError("the upper deck's %s: no first screw up to its middle keeps an %s tail %s mm over "
                                 "what stands under it" % (u["label"] or u["block"], thread, Mm(PartClear)))
            room, name = TailRoom(RunFootprint(u, r, onCentre, head, (e, half) if side == 0 else (half, e)))
            if room >= tail - 1e-9:
                out.append(e)
                break
            if k == 0:
                why.append(name)
            k += 1
    return out[0], out[1], " and ".join(dict.fromkeys(why)) or None


def ScrewEndRules():
    """[(run, thread, low end, high end, what sets them)] for each upper rail or duct whose first screw must
    stand further than ScrewEnd from an end (RunScrewEnds); sheet 4 and sheet 7 print each one."""
    out = []
    for _, thread, length, stack, kind in ThroughScrews:
        tail = length - sum(stack) - UpPlateT
        for u in DeckSolids():
            if u["deck"] == "upper" and u["kind"] == kind:
                lo, hi, why = RunScrewEnds(u, thread, tail)
                if lo > ScrewEnd + 1e-9 or hi > ScrewEnd + 1e-9:
                    out.append((u, thread, lo, hi, why))
    return out


def ScrewEndText(u, lo, hi):
    """The first-screw rule of an upper run as sheet text, for each end where it exceeds ScrewEnd."""
    x0, y0, x1, y1 = u["box"]
    ax, a0, a1, low, high = (("x", x0, x1, "front", "back") if u["alongX"] else ("y", y0, y1, "left", "right"))
    parts = ["%s or more from its %s end (%s %s)" % (Mm(e), side, ax, Mm(a))
             for e, side, a in ((lo, low, a0), (hi, high, a1)) if e > ScrewEnd + 1e-9]
    return "%s %s: first screw %s" % (u["label"] or u["block"], u["kind"], " and ".join(parts))


def HangGaps():
    """{joint: (gap, upper solid, name)} for each screw through the upper plate: the least height from
    the top of anything under the plate (UnderUpperPlate) to the tip of its tail, with the plate sagged
    by PlateSag, over every upper rail or duct it holds down (RunFootprint: on a rail's centre line,
    across a duct's base), each run's first screw at its RunScrewEnds() distance from each end. Raises if a
    run is too short for its screws (RunFootprint, RunScrewEnds) or a gap is under PartClear."""
    out = {}
    for joint, thread, length, stack, kind in ThroughScrews:
        tail = length - sum(stack) - UpPlateT
        for u in DeckSolids():
            if u["deck"] != "upper" or u["kind"] != kind:
                continue
            lo, hi, _ = RunScrewEnds(u, thread, tail)
            room, name = TailRoom(RunFootprint(u, HexNutAcross[thread] / 2, kind == "rail", SocketHead[thread][0],
                                               (lo, hi)))
            if joint not in out or room + PartClear - tail < out[joint][0]:
                out[joint] = (room + PartClear - tail, u, name)
        if joint in out and out[joint][0] < PartClear - 1e-6:
            gap, u, name = out[joint]
            where = "%.1f mm over" % gap if gap >= 0 else "%.1f mm into" % -gap
            raise ValueError("%s: an %s x %d under the upper deck's %s ends %s the %s; PartClear is %s mm"
                             % (joint, thread, length, u["label"] or u["block"], where, name, Mm(PartClear)))
    return out


def OpenScrews():
    """[(screws, thread, plate, least tail, longest tail, what sets it)] for the plate screws whose
    hardware is not chosen: the shield bar's, anywhere along it (the plates' ground bars come with theirs,
    BarChecks()). The least tail carries the nut and two threads past it; the longest keeps TailRoom
    under the upper plate. Raises if no length fits."""
    bar = PlainNutH["M5"] + 2 * ThreadPitch["M5"]
    r = HexNutAcross["M5"] / 2
    c0, d0, c1, d1 = ShieldBarBox()
    out = [("shield bar", "M5", "upper", bar) + TailRoom((c0 - r, d0 - r, c1 + r, d1 + r))]
    for what, thread, plate, least, room, name in out:
        if room < least - 1e-6:
            raise ValueError("%s screws through the %s plate: no %s fits; the nut and two threads need %.1f mm "
                             "under the plate, and the %s leaves %.1f" % (what, plate, thread, least, name, room))
    return out


# Plate stiffness. Timoshenko and Woinowsky-Krieger, Theory of Plates and Shells, Table 8: a
# simply supported rectangular plate under a uniform load q sags w_max = alpha q a^4 / D at the
# centre, a the shorter side, alpha by the side ratio b / a. The spans run between the ring's
# slot centre lines. 5052-H32: E 70.3 GPa, Poisson 0.33 (handbook values), in MPa below.
TimoshenkoAlpha = [(1.0, 0.00406), (1.1, 0.00485), (1.2, 0.00564), (1.3, 0.00638), (1.4, 0.00705),
                   (1.5, 0.00772), (1.6, 0.00830), (1.7, 0.00883), (1.8, 0.00931), (1.9, 0.00974),
                   (2.0, 0.01013)]
E5052, Nu5052 = 70300.0, 0.33
DeckLoadKg = 5.0                   # assumed for either deck


def PlateSag(eMpa, nu, t):
    """Centre sag in mm of a deck plate of thickness t on its ring under DeckLoadKg."""
    a, b = BoxW - Frame, BoxD - Frame
    r = b / a
    alpha = None
    for (r0, a0), (r1, a1) in zip(TimoshenkoAlpha, TimoshenkoAlpha[1:]):
        if r0 <= r <= r1:
            alpha = a0 + (a1 - a0) * (r - r0) / (r1 - r0)
            break
    q = DeckLoadKg * 9.81 / (a * b)              # N/mm2
    d = eMpa * t ** 3 / (12 * (1 - nu ** 2))     # N mm
    return alpha * q * a ** 4 / d
PostCentres = [(Frame / 2, Frame / 2), (Frame / 2, BoxW - Frame / 2),
               (BoxD - Frame / 2, Frame / 2), (BoxD - Frame / 2, BoxW - Frame / 2)]
# Layout 3b (ADR-0010): the packing study's arrangement, with the field rail shifted and two upper
# left grommets so that every cable group has a duct path. Upper deck rows across the width (y),
# from the left wall: the field rail, the logic rail (Mega and 0V-S) and the drivers, with an 18 mm
# channel between rows (the study's 9 mm wiring channel on each side) and a 1/2 in duct in each
# channel, then the motor duct RowGap behind the drivers. Slotted wire duct 1 in wide for the motor
# cables (McMaster 7578K14, 1 1/2 in tall), 1/2 in wide for the signal runs (7578K114, 1 in tall).
DuctWide, DuctNarrow, RowGap = 25.4, 12.7, 3.0
DuctTall = {DuctWide: 38.1, DuctNarrow: 25.4}
Chan = 18.0
DriveAxes = ["X", "Y1", "Y2", "Z", "A", "B", "C", "U"]   # every TB6600
RowAxes = DriveAxes                # all eight on the drivers' rail (issue #264)
ZpTwoAxes = ("U",)                 # drivers returned to 0V-P 2: 0V-P 1's nine outputs are all used


def UpDeckRows():
    """{row: (y0, y1)} on the upper deck."""
    rows, y = {}, Frame + RingClear
    for name, w, after in [("terminals", PartSize["Term"][1], Chan), ("logic", PartSize["Mega"][1], Chan),
                           ("drivers", PartSize["TB6600"][1], RowGap), ("motor duct", DuctWide, 0.0)]:
        rows[name] = (y, y + w)
        y += w + after
    for duct, a, b in (("field duct", "terminals", "logic"), ("signal duct", "logic", "drivers")):
        c = (rows[a][1] + rows[b][0]) / 2
        rows[duct] = (c - DuctNarrow / 2, c + DuctNarrow / 2)
    return rows


UpRows = UpDeckRows()
DrvX = [Frame + RingClear + 5.0 + 34.0 * i for i in range(len(RowAxes))]   # TB6600 left edges along x, 28 wide
# The eighth driver, U (issue #264, ADR-0022), stands on the drivers' rail with the others, where the shield
# clamp and cable slot 1 used to be. The clamp is replaced by a shield bar, a ground bar with a terminal for
# each motor cable's drain wire, lying along x in the strip between the motor duct and the right wall, its
# back end ShieldGap in front of the back run and ShieldChan left along the wall; slot 1 and its 24 V
# feed duct moved
# into the gap between the drivers' rail and the 12 V DC-DC's: the drivers' row blocks y 154.5 to 250.5
# from the front ring to the DC-DC, and behind it the plate is over the 110 VAC compartment, so the feeds
# can pass the row only there.
ShieldGap = 2.0                    # from the shield bar's back end to the back run
ShieldChan = 14.0                  # from the shield bar's wall side to RingClear: the PE wires pass there
FeedGap = 1.0                      # from the 24 V feed duct to each rail end beside it
# The back run carries only the strip motors' two cables to ULM since issue #277 (ADR-0031); it stays the 1 in duct.
# The field rail may run to FieldEndGap in front of it (EntryChecks(), the control box lead's x 372): A's and U's
# cables drop from the back run straight into ULM, whose hole spans the back run's whole width. The duct stops
# BackRunCross short of the RingClear line along the left wall, a window through which the field cables bound for
# UB cross the back run's line, at right angles to A's and U's cables dropping into ULM; about eleven field cables
# of about 5 mm, two deep, need about 30 mm of the window's 20 x 38 mm.
BackRunW = DuctWide
BackRunCross = 20.0
FieldEndGap = 5.0
# What the study placed freely (tools/layout_study/layout3b_build.json); everything else follows
# from a neighbour, a channel or the ring, and StudyMatch() holds every block centre to that file.
FieldRail0 = 40.0                  # front end of the field terminal rail
LogicRail0 = 38.0                  # front end of the logic rail; the Mega's USB jack faces the front
# The screen's 12 V DC-DC (ADR-0020) stands behind the drivers' rail, behind cable slot 2, on its own
# short rail along x, its back face level with the drivers'. Its rail reaches Dc12RailEnd past the DC-DC's
# back end, room for the rail's USLKG 5 ground block (6.2 mm), and Dc12RailFront past its front end; the
# 24 V feed duct runs between the drivers' rail and this one, FeedGap clear of each (issue #264). It gets
# its input up slot 2 and sends its 12 V down it.
Dc12RailFront = 2.0                # rail past the DC-DC's front end
Dc12RailEnd = 7.0                  # rail past its back end, for the ground block
Dc12X0 = 316.0                     # front end of the DC-DC itself; its rail starts 15 mm past the drivers'
DcDcBlockEnd = 6.5                 # rail past one end of each DDR-30G-5 for its USLKG 5 (6.2 wide), ADR-0021
DcDcGap = 0.5                      # between the servo converter's rail and the Pi converter's
BackChanMin = 14.0                 # floor between the 24 V rail's back end and the ground bars, for the slot 1 and 2 wires
# The wires in that channel, at their diameters by class (12 AWG THHN 3.3 for the power and PE wires, though most are
# 14; 14 AWG 2.8 and 20 AWG 1.9 for the rest: ESTIMATES) and packed to ChanFill of the room, must stack no higher than
# the bars (BackChannel()). Over the 24 V rail's bare end the room runs on to its last part, so only the first DinRailH
# of the stack is as narrow as the floor.
WireOD, ChanFill = {"pe": 3.3, "ve": 3.3, "va": 3.3, "zp": 3.3, "lv": 2.8, "zl": 2.8, "sg": 1.9, "zs": 1.9}, 0.4
HubRailGap = 1.0                   # from the fuse rail's back end to the sensor hub's rail (issue #336)
# PE-H: two USLKG 5 (issue #336 review). A block has two clamps, each taken as one conductor, or two drains in a twin
# ferrule: one clamp takes the rail's 12 AWG home run (BondPoints()), three take the drains of up to six cables.
HubPeBlocks = 2
HubLaneMin = 5.0                   # free floor kept between the hub and the lower duct's line, for the hub's cables
# LB carries the hub's sensor cables beside the ODrive's 24 V feed and J11 (issue #336): each group keeps to its own
# side of the hole, the sensors on the hub's side (spans in y from LB's centre, sheet 2A's exits), HubLbGap apart.
LbHubSpan, LbOdriveSpan, HubLbGap = (-21.0, -9.0), (5.0, 21.0), 12.0
HubCables = 5                      # shielded twisted-pair sensor cables, GX12 pigtails at LB (ADR-0027)
HubDrainClamps = (2 * HubPeBlocks - 1) * 2   # drains PE-H takes, two to a clamp in twin ferrules
R24Across = 85.1                   # the 24 V rail is centred for a part this deep: the contactor it was laid out for. The
                                   # base plate's holes follow it, so it stays although K2 and K3 are 90 deep (issue #570)
R24Rail0 = 32.0                    # front end of the 24 V rail: F3, K2, K3, Star S, 0V-P, KS. F3
                                   # (issue #205) clears cable slot 3 by 1 mm; the study had 87
# The mains strip along the right wall, MainsStripW wide (the width the 110 V rail, the mains duct and GB2 were laid out
# for, with the 24 V supply in its case): the supply's bare board lies in front under its printed cover (SupplyCover(),
# issue #581); the 110 V rail behind it ends at the back ring, where the inlet is. The 110 VAC compartment is a zone of the lower deck, not a box: it runs
# from a line MainsGap outside the mains parts (MainsZoneX, MainsZoneY) to the ring, with no wall on
# that line (the owner's decision of 2026-10-18, ADR-0013; ADR-0012's bent wall is rejected).
# RunChecks() keeps every mains part at least MainsGap inside the line, every low-voltage part and
# duct outside it, and every upper-plate cable slot off it, so nothing low-voltage on the lower deck
# stands within MainsGap of a mains part.
MainsY1 = BoxW - Frame - RingClear
MainsStripW = 126.0
MainsX0, MainsY0 = Frame + RingClear, MainsY1 - MainsStripW
MainsGap = 10.0                    # from a mains part to anything low-voltage on the lower deck
MainsZoneX, MainsZoneY = MainsX0 - MainsGap, MainsY0 - MainsGap
# The 24 V supply is a bare board on standoffs under a printed cover (owner, 2026-12-23; issues #571 and #581). EVERY SIZE
# OF IT IS IN tools/psu_board.py and nowhere else: SupplyCover() asks that file for the cover's place in SupplyRoom().
# Its live parts keep Psu.Air to the cover's inside, so past the cover's outside the MainsGap rule is met by the cover
# itself. SupplyEdge is where the wire lane beside F3, K2 and K3 ends: nothing of the cover may come nearer to the
# contactors. The wires in that lane are tied in a stack no higher than SupplyStack, under the cover's air
# openings; SupplyLane() recomputes from sheet 2A's wires what they need, and ClipRoom is what a Finder 22 series
# contactor's rail clip takes toward the lane when it is pulled out (95.8 over the 90 of its case, S22EN, p. 14).
SupplyEdge, SupplyStack, ClipRoom = 184.7, 25.4, 5.8
SupplyVolts = 24.0
MainsDuctGap = 1.9                 # from the mains duct to the 110 V rail's front end: the duct stays over the holes its
                                   # base is screwed through, which the base plate already has
InletU = (MainsY0 + MainsY1) / 2       # the packing study's INLET exit, in line with the 110 V rail. The inlet bought
                                   # (issue #546) stands 17.1 to the right of it (MainsCuts), clear of the door
                                   # cable's gland: about 50 conductor-mm on its 3 wires, so the study is not rescored
BackRunX = [u for _, u, _, k in CableEntries if k == "ULM"][0]   # the motor cables' back run
# Cable passes through the upper plate (x0, y0, x1, y1), 13 wide with round ends, each beside the
# open end of its duct (a duct's base is solid) and over a free channel of the lower deck, and none
# over the 110 VAC compartment (RunChecks()): 1 rises between the drivers' rail end and the 12 V DC-DC's
# rail to the 24 V duct (issue #264), 2 behind the SSR rail, 3 in front of the Mega, beside X2 and K2.
CableSlots = [(300.0, 156.0, 313.0, 178.0), (290.0, 136.0, 350.0, 149.0), (23.0, 90.0, 36.0, 106.0)]
SlotUse = ["driver 24 V feeds, 0V-P returns", "SSR feeds and returns, servo 5.4 V",
           "X2, the E-stop latch, pin 43 sense"]
SlotFillMax = 0.40                 # of a cable slot's area that its wires may take (checked for slot 3, StopChainChecks())
# PE studs: an M5 through each plate with a ring lug on bare metal, whose 12 AWG wire lands on a ground bar of its
# deck (BarLandings). Until issue #546 a ground bar's first screw stood there. The base plate's stands outside the
# 110 VAC compartment, in front of the 5 V PSU; the upper plate's behind the motor cables' back run, clear of the
# mid ring's back right corner bracket under the plate (issue #154).
PeStud = {"base": (330.0, 150.0), "upper": (425.0, 280.0)}
# The plates' ground bars (owner, 2026-12-17, issue #546, ADR-0041): five Square D PK7GTA, 7 terminals each, two on the
# base plate and three on the upper one, in place of the 15-terminal Siemens EC2GB152, which is about 8 in long and has
# no room on the base plate with its wires. {bar: (plate, x0, y0, runs along x, the side its wires enter: +1 toward the
# higher x or y, -1 toward the lower)}. Places approved by the control box lead, 2026-12-17. Base: GB1 and GB2 side by
# side on the free floor between the 24 V rail and the servo converter, in front of slot 2, their wires between them.
# Since issue #571 (ADR-0044) the places of two E-stop contactors take that floor: GB1 stands across the channel's back
# edge, under slot 2, its wires toward the front, with one of its mounting screws level with the plate's PE stud, so the
# stud stands between two terminals' wires (BarStudGap()); and GB2 along the front edge of the 110 VAC compartment, its wires
# toward the 24 V side; it holds no wire but PE, and MainsGap is between mains and low voltage, not PE.
# Upper: GB3 in the front right corner by UR (the front posts, the drivers' cases, the gantry trunk), GB4 and GB5 in
# line behind the back run: with the PE stud where it is, the strip there holds two, past UB's field cables.
GroundBars = {"GB1": ("base", 337.0, 97.5, False, -1), "GB2": ("base", 279.0, MainsY0, True, -1),
              "GB3": ("upper", 25.5, 289.45, True, 1),
              "GB4": ("upper", 419.45, 104.5, False, -1), "GB5": ("upper", 419.45, 181.5, False, -1)}
MainsBars = ("GB2",)               # the ground bars inside the 110 VAC compartment
SlotFree = 80.0                    # height kept free under a cable slot over a ground bar (RunChecks())
BarPart = ("Square D PK7GTA", "4008-PK7GTA-ND")
BarTerms = 7
# Two wires of one size may share a terminal: Schneider FAQ FA298383 lists every PK ground bar for "up to (2) wires
# under each terminal screw", and FA126819 gives two 14 or two 12 AWG copper at 25 lb-in (read 2026-12-17). Neither
# says that sizes may mix, so BarChecks() refuses that.
# One wire of 14 to 10 AWG takes 20 lb-in, two of 14 or 12 AWG take 25, the mounting screws 30 (both FAQ and data sheet).
BarWiresPerTerm, BarTorque, BarScrewTorque = 2, "20 lb-in for one wire, 25 for two", "30 lb-in"
# The kit's two mounting screws are #8-32 x 0.68 in thread-forming pan heads (FA97334), for 3.7 mm (#26) holes drilled
# with the bar as the template (FA313449). In 1/16 in plate one engages 2.0 threads, the least NEC 250.8(A) takes
# without a nut, so each gets a #8-32 nut under the plate. The spacing is not stated as such: the data sheet's
# "maximum length of segment", 1.26 in (32), and its photo (the third way from each end) agree; the bar itself sets it.
BarScrewL, BarHoleD, BarHoleSpan = 0.68 * 25.4, 3.7, 32.0
BarSides = (11.1, 7.9)             # the bar's two cross dimensions: either may stand up
BarNutH, BarNutAcross = 0.130 * 25.4, 0.344 * 25.4 / math.cos(math.radians(30))   # ASME B18.6.3 #8 hex nut, at most
BarNutPart = ("90480A009", 100, 3.35)   # McMaster zinc-plated #8-32 hex nut: part, pack, price
BarWireRoom = {"base": 12.0, "upper": 16.5}   # free floor in front of a bar's wire side, each bar its own
BarLugR = 6.0                      # the PE stud's ring lug, washer and nut round its axis (assumed): clear of the bars
# Every PE wire that lands on a bar (terminals 1 to 7 from the front on GB1 to GB3, from the left wall on GB4 and GB5):
# [(code, what)] a terminal. A code names the BondPoints() part it belongs to (BarCodes), or an extra: "plate" the
# plate's PE stud, "bars" a link between two bars of a deck, "star" the one 0 V to PE bond, "drain" J11's shield
# drain on a 14 AWG lead. The rest are 12 AWG. BarAlone never shares its terminal.
BarCodes = {"lpost": "lower post", "bring": "bottom ring rail", "lrail": "DIN rail: fuses", "panel": "aluminum lower back",
            "pebar": "PE bar on rail 1", "up": "link to the upper module", "mring": "mid ring rail",
            "upost": "upper post", "lring": "lid ring rail", "urail": "DIN rail: field", "case": "TB6600 case",
            "shield": "motor shield bar", "down": "link to the lower module", "trunk": "trunk to the gantry bar"}
BarExtras = {"plate": 1, "bars": None, "star": None, "drain": None}
BarOnce = ("star", "drain", "pebar", "up")   # exactly one each on the base plate's bars, and one 0 V to PE bond in the box
BarFours = {"lpost": ["lower post, %s" % c for c in ("front left", "back left", "front right", "back right")],
            "upost": ["upper post, %s" % c for c in ("front left", "back left", "front right", "back right")],
            "bring": ["bottom ring, %s" % s for s in ("left", "right", "front", "back")],
            "mring": ["mid ring, %s" % s for s in ("left", "right", "front", "back")],
            "lring": ["lid ring, %s" % s for s in ("left", "right", "front", "back")]}


def BarNames():
    """{code: the wires' names} of the parts that come in sets: posts, rings, the drawn DIN rails and the drivers."""
    out = dict((c, sorted(v)) for c, v in BarFours.items())
    out["case"] = sorted("case " + ax for ax in DriveAxes)
    for code, rails in (("lrail", LowerRails()), ("urail", UpperRails())):
        out[code] = sorted({"fuses": "fuse", "drivers": "drivers'"}.get(r, r) + " rail" for r in rails)
    return out


BarAlone = ("pebar", "up", "down", "star", "shield", "trunk", "drain")
BarLandings = {
    "GB1": [[("lpost", "lower post, front left"), ("lpost", "lower post, back left")],
            [("bring", "bottom ring, left"), ("bring", "bottom ring, front")],
            [("lrail", "fuse rail"), ("lrail", "24 V rail")],
            [("drain", "J11 shield drain, 14 AWG lead")],
            [("up", "link to GB4 (slot 2)")],        # 5 and 6 stand each side of the PE stud: one wire each
            [("bars", "link to GB2")],
            [("lrail", "sensor hub rail"), ("lrail", "servo PSU rail")]],
    "GB2": [[("pebar", "PE 4, the 110 V rail's PE blocks")],
            [("star", "star S, the 0 V to PE bond")],
            [("bars", "link to GB1"), ("plate", "base plate's PE stud")],
            [("lpost", "lower post, front right"), ("lpost", "lower post, back right")],
            [("bring", "bottom ring, right"), ("bring", "bottom ring, back")],
            [("lrail", "110 V rail")],
            [("lrail", "5 V PSU rail"), ("panel", "lower back panel's PE stud")]],
    "GB3": [[("trunk", "trunk to the gantry bar (UR)")],
            [("bars", "link to GB4")],
            [("upost", "upper post, front left"), ("upost", "upper post, front right")],
            [("mring", "mid ring, front"), ("lring", "lid ring, front")],
            [("case", "case X"), ("case", "case Y1")],
            [("case", "case Y2"), ("case", "case Z")],
            [("case", "case A"), ("case", "case B")]],
    "GB4": [[("down", "link to GB1 (slot 2)")],
            [("bars", "link to GB3"), ("bars", "link to GB5")],
            [("urail", "field rail"), ("urail", "logic rail")],
            [("urail", "SSR rail"), ("urail", "12 V DC-DC rail")],
            [("urail", "drivers' rail"), ("upost", "upper post, back left")],
            [("mring", "mid ring, left"), ("mring", "mid ring, back")],
            [("lring", "lid ring, left"), ("lring", "lid ring, back")]],
    "GB5": [[("shield", "shield bar")],
            [("bars", "link to GB4"), ("plate", "upper plate's PE stud")],
            [("case", "case C"), ("case", "case U")],
            [("upost", "upper post, back right"), ("mring", "mid ring, right")],
            [("lring", "lid ring, right")]]}


def BarBox(bar):
    """A plate ground bar's footprint (x0, y0, x1, y1) on its deck."""
    _, x0, y0, alongX, _ = GroundBars[bar]
    L, w, _ = PartSize["GndBar"][:3]
    return (x0, y0, x0 + L, y0 + w) if alongX else (x0, y0, x0 + w, y0 + L)


def BarHoles(bar):
    """The centres of a bar's two mounting holes, BarHoleSpan apart about its middle (the bar is the template)."""
    x0, y0, x1, y1 = BarBox(bar)
    cx, cy, h = (x0 + x1) / 2, (y0 + y1) / 2, BarHoleSpan / 2
    return [(cx - h, cy), (cx + h, cy)] if GroundBars[bar][3] else [(cx, cy - h), (cx, cy + h)]


def BarWays(bar):
    """The coordinates of a bar's terminals 1 to 7 along it. Nine ways at a quarter of BarHoleSpan, the third from
    each end a mounting screw: DERIVED from the photo and the 32 between the screws, not from a dimension."""
    x0, y0, x1, y1 = BarBox(bar)
    c = (x0 + x1) / 2 if GroundBars[bar][3] else (y0 + y1) / 2
    return [c + k * BarHoleSpan / 4 for k in (-4, -3, -1, 0, 1, 3, 4)]


def BarStudGap(bar):
    """The gap between a bar's nearest wire, straight out of its terminal, and the PE stud's lug and nut, or None
    where the stud is not in the floor its wires need (issue #571). Two wires of a terminal lie side by side."""
    x0, y0, x1, y1 = BarBox(bar)
    plate, _, _, alongX, side = GroundBars[bar]
    along, across = PeStud[plate] if alongX else PeStud[plate][::-1]
    lo, hi = (y0, y1) if alongX else (x0, x1)
    depth = across - hi if side > 0 else lo - across
    if not -BarLugR < depth < BarWireRoom[plate] + BarLugR:
        return None
    return min(abs(w - along) - len(wires) * WireOD["pe"] / 2
               for w, wires in zip(BarWays(bar), BarLandings[bar])) - BarLugR


def BarTerm(bar, code, what=None):
    """The terminal number (1 up) of bar that takes a landing with this code (and this text)."""
    for i, wires in enumerate(BarLandings[bar]):
        if any(c == code and what in (None, w) for c, w in wires):
            return i + 1
    raise ValueError("%s has no %s" % (bar, what or code))


def BarsOn(plate):
    return [b for b, v in GroundBars.items() if v[0] == plate]


def BarTails():
    """(shortest, longest) tail of a kit screw under its plate, as the bar stands on one side or the other, over the
    star washer under the bar."""
    t = [BarScrewL - side - ToothWasherT - p for side in BarSides for p in DeckPlateT.values()]
    return min(t), max(t)


def BarChecks():
    """Raise unless the plates' ground bars hold together on paper: every part BondPoints() lists for a module lands on
    that module's bars as often as it counts, with each plate's PE stud; no bar has more than BarTerms terminals in
    use, no terminal more than BarWiresPerTerm wires, mixed sizes, or company for a BarAlone wire; the links join
    all of a plate's bars; a bar in the 110 VAC compartment keeps MainsGap to its mains parts; each bar has BarWireRoom of free floor on its wire side to itself; its screws' tails carry
    the nut, keep clear of the floor or of what stands under the upper plate (TailRoom()), and its drilled holes keep
    PanelWeb to every hole and slot the plate already has. RunChecks() places the bars themselves. Returns
    {plate: (wires, terminals used, terminals)}."""
    out = {}
    tmin, tmax = BarTails()
    if tmin < BarNutH:
        raise ValueError("a ground bar's screw leaves %.2f under the plate, under its nut's %.2f" % (tmin, BarNutH))
    r = BarNutAcross / 2
    for plate, module in (("base", "lower"), ("upper", "upper")):
        bars, got = BarsOn(plate), {}
        links = set()
        for b in bars:
            terms = BarLandings[b]
            if len(terms) > BarTerms:
                raise ValueError("%s has %d terminals in use, the bar %d" % (b, len(terms), BarTerms))
            for i, wires in enumerate(terms):
                if not 1 <= len(wires) <= BarWiresPerTerm:
                    raise ValueError("%s terminal %d takes %d wires, %d at most" % (b, i + 1, len(wires), BarWiresPerTerm))
                if len(wires) > 1 and any(c in BarAlone for c, _ in wires):
                    raise ValueError("%s terminal %d: %s must be alone" % (b, i + 1, " and ".join(w for _, w in wires)))
                for c, w in wires:
                    got[c] = got.get(c, 0) + 1
                    if c == "bars":
                        links.add((b, w[len("link to "):]))
        want = {}
        for m, part, n, _ in BondPoints():
            if m == module:
                code = [c for c, p in BarCodes.items() if part.startswith(p)]
                if len(code) != 1:
                    raise ValueError("BarCodes does not name %s" % part)
                want[code[0]] = want.get(code[0], 0) + n
        want["plate"] = BarExtras["plate"]
        have = {c: n for c, n in got.items() if BarExtras.get(c, 1) is not None}
        if have != want:
            raise ValueError("the %s deck's ground bars take %s, BondPoints() lists %s" % (module, have, want))
        names = {}
        for b in bars:
            for t in BarLandings[b]:
                for c, w in t:
                    names.setdefault(c, []).append(w)
        for c, ws in BarNames().items():
            if c in want and sorted(names.get(c, [])) != ws:
                raise ValueError("the %s deck's ground bars name %s; the box has %s" % (module, sorted(names.get(c, [])), ws))
        for c in BarOnce:
            if got.get(c, 0) != (1 if plate == "base" else 0):
                raise ValueError("%d '%s' wires on the %s deck's ground bars, %d wanted"
                                 % (got.get(c, 0), c, module, 1 if plate == "base" else 0))
        texts = [w for b in bars for t in BarLandings[b] for c, w in t if c != "bars"]
        if len(set(texts)) != len(texts):
            raise ValueError("a PE wire lands twice on the %s deck's bars" % module)
        if any((b, a) not in links for a, b in links):
            raise ValueError("a link between the %s deck's bars has one end only" % module)
        reach = {bars[0]}
        while any(a in reach and b not in reach for a, b in links):
            reach |= {b for a, b in links if a in reach}
        if reach != set(bars):
            raise ValueError("the %s deck's bars are not all linked: %s" % (module, sorted(set(bars) - reach)))
        _, holes, slots = PlateGeom(plate)
        solids = [s for s in DeckSolids() if s["deck"] == module]
        rooms = []
        for b in bars:
            x0, y0, x1, y1 = BarBox(b)
            alongX, side = GroundBars[b][3:]
            w = BarWireRoom[plate]
            px, py = PeStud[plate]
            gap = math.hypot(max(x0 - px, px - x1, 0.0), max(y0 - py, py - y1, 0.0)) - BarLugR
            if gap < 0:
                raise ValueError("%s stands %.1f into the %s plate's PE stud's lug" % (b, -gap, plate))
            if b in MainsBars:                       # PE only, but its screws are bare: the mains duct and the PE blocks aside
                for s in solids:
                    a = s["box"]
                    if s["mains"] and s["kind"] == "part" and s["key"] != "PETerm":
                        near = math.hypot(max(a[0] - x1, x0 - a[2], 0.0), max(a[1] - y1, y0 - a[3], 0.0))
                        if near < MainsGap - 1e-9:
                            raise ValueError("%s stands %.1f from %s; %s wanted from a mains part"
                                             % (b, near, s["label"] or s["key"], Mm(MainsGap)))
            stud = BarStudGap(b)
            if stud is not None and stud <= 0:
                raise ValueError("%s's wires leave %.2f to the %s plate's PE stud's lug" % (b, stud, plate))
            room = ((x0, y1, x1, y1 + w) if side > 0 else (x0, y0 - w, x1, y0)) if alongX else \
                ((x1, y0, x1 + w, y1) if side > 0 else (x0 - w, y0, x0, y1))
            rooms.append((b, room))
            for s in solids:
                a = s["box"]
                if a[0] < room[2] - 1e-6 and room[0] < a[2] - 1e-6 and a[1] < room[3] - 1e-6 and room[1] < a[3] - 1e-6:
                    raise ValueError("%s has under %s mm for its wires: the %s stands there"
                                     % (b, Mm(w), s["label"] or s["key"] or s["kind"]))
            for hx, hy in BarHoles(b):
                if plate == "upper":
                    left, what = TailRoom((hx - r, hy - r, hx + r, hy + r))
                else:
                    left, what = FootH - PlateSag(E5052, Nu5052, BasePlateT) - 1.0, "floor"
                    for fx, fy in FootCentres:
                        if math.hypot(fx - hx, fy - hy) < FootD / 2 + r:
                            raise ValueError("%s's screw at (%s, %s) lands on a foot" % (b, Mm(hx), Mm(hy)))
                if tmax > left + 1e-9:
                    raise ValueError("%s's screw at (%s, %s) hangs %.1f under the plate; the %s leaves %.1f"
                                     % (b, Mm(hx), Mm(hy), tmax, what, left))
                for px, py, d in holes:
                    if math.hypot(px - hx, py - hy) - d / 2 - BarHoleD / 2 < PanelWeb:
                        raise ValueError("%s's hole at (%s, %s) is too near the plate's hole at (%s, %s)"
                                         % (b, Mm(hx), Mm(hy), Mm(px), Mm(py)))
                for sx0, sy0, sx1, sy1 in slots:
                    if math.hypot(max(sx0 - hx, hx - sx1, 0.0), max(sy0 - hy, hy - sy1, 0.0)) - BarHoleD / 2 < PanelWeb:
                        raise ValueError("%s's hole at (%s, %s) is too near a slot" % (b, Mm(hx), Mm(hy)))
        for i, (a, ra) in enumerate(rooms):
            for b, rb in rooms[i + 1:]:
                if ra[0] < rb[2] - 1e-6 and rb[0] < ra[2] - 1e-6 and ra[1] < rb[3] - 1e-6 and rb[1] < ra[3] - 1e-6:
                    raise ValueError("%s and %s share the floor their wires need" % (a, b))
        out[plate] = (sum(got.values()), sum(len(BarLandings[b]) for b in bars), BarTerms * len(bars))
    return out
HeadM4, HeadM4H = 7.0, 4.0         # M4 socket head across and tall (7.00, 3.91 as the M4 x 12 pack of
                                   # 2026-10-18 listed it); ISO 4762 allows 7.22 across knurled, 4.0 tall
HeadM6, HeadM6H = 10.0, 6.0        # M6 socket head (ISO 4762; McMaster 91292A141 lists 10 and 6, 5 mm key)
SocketHead = {"M4": (HeadM4, HeadM4H), "M5": (HeadM5, HeadM5H), "M6": (HeadM6, HeadM6H)}   # (across, tall) by thread
# Clearance holes in the deck plates, ISO 273 medium for M5. Every hole and slot is 5.5 since rev C (issue
# #516): until rev B the ring holes and the bracket slots were 4.5, for M4; opening a 4.5 hole to 5.5 is a redrill.
# The upper plate's four post holes, which the M6 studs pass, are HolePost since its rev D (issue #527), between ISO
# 273's fine 6.4 and medium 6.6 for M6. The mid and lid ring's long rails and the upper posts' sockets take the same.
HoleRing, HoleM5 = 5.5, 5.5        # M5 into the ring T-nuts, the feet and the bracket legs; M5 PE studs
HolePost = 6.5                     # M6 studs and lid screws
Dia = "\u00d8"


def Mm(v):
    s = "%.1f" % v
    return s[:-2] if s.endswith(".0") else s


def Mm2(v):
    """v to 0.01, trailing zeros dropped: the DIN stock (17.75 in = 450.85 mm) and its drops (issue #395)."""
    s = ("%.2f" % v).rstrip("0")
    return s[:-1] if s.endswith(".") else s


Envelope = "%s x %s x %s in" % tuple(Mm(v / 25.4) for v in (BoxD, BoxW, BoxH))   # depth x width x height


def RingHoles():
    """Plate screw holes on the slot centre lines of a ring: 5 per long rail, 3 per short."""
    xs = [Frame + RingLong * (i + 0.5) / 5 for i in range(5)]
    ys = [Frame + RingShort * (i + 0.5) / 3 for i in range(3)]
    c = Frame / 2
    return ([(x, c) for x in xs] + [(x, BoxW - c) for x in xs] + [(c, y) for y in ys]
            + [(BoxD - c, y) for y in ys])


def LongRingXs():
    """The x of a long ring rail's plate screw holes (RingHoles()), front to back."""
    return sorted(x for x, y in RingHoles() if abs(y - Frame / 2) < 1e-6)


# The feet: the holes FootRingHole in from each end of the two long bottom rails (front left, front right, back
# left, back right), and their distance from the rails' ends (the posts' inner faces).
FootCentres = [(x, y) for x in (LongRingXs()[FootRingHole], LongRingXs()[-1 - FootRingHole])
               for y in (Frame / 2, BoxW - Frame / 2)]
FootRailIn = FootCentres[0][0] - Frame


def BaseRingScrews():
    """How many of the base plate's ring holes take a plate screw: all but the ones a foot's screw takes."""
    n = sum(1 for x, y in RingHoles() if all(math.hypot(x - fx, y - fy) > 1e-6 for fx, fy in FootCentres))
    if n != len(RingHoles()) - len(FootCentres):
        raise ValueError("a foot is not on a ring screw hole of the base plate")
    return n


def BracketSlots(ring=None):
    """Upper-post bracket screw slots, HoleRing wide (ring if given), along the ring rails beside each post."""
    a, b, c, h = BracketSlotA, BracketSlotB, Frame / 2, (HoleRing if ring is None else ring) / 2
    out = []
    for x0, x1 in ((a, b), (BoxD - b, BoxD - a)):
        for yc in (c, BoxW - c):
            out.append((x0, yc - h, x1, yc + h))
    for y0, y1 in ((a, b), (BoxW - b, BoxW - a)):
        for xc in (c, BoxD - c):
            out.append((xc - h, y0, xc + h, y1))
    return out


RevBRing = 4.5                     # rev B's ring holes and bracket slots, for M4 (issue #516 opened them to 5.5)
# Revs B and C of the base plate (issue #350) had a 5.5 hole of its own for each foot, 15 from the long rails' ends.
RevCFeet = [(x, y) for x in (Frame + 15.0, BoxD - Frame - 15.0) for y in (Frame / 2, BoxW - Frame / 2)]


def PlateGeom(kind, rev=None):
    """Deck plate seen from above: (outline points, holes [(x, y, dia)], slots [(x0, y0, x1, y1)]).
    Both plates are plain rectangles with the ring's screw holes. The upper plate also has a hole at each post,
    which the locating studs pass; the base plate has none there, and none of their own for the feet, which share
    ring holes since rev D (FootCentres, issue #527). rev "B" or "C" gives that earlier revision's holes and slots
    instead (ShopRetag())."""
    ring = RevBRing if rev == "B" else HoleRing
    outline = [(0.0, 0.0), (BoxD, 0.0), (BoxD, BoxW), (0.0, BoxW)]
    if kind == "upper":
        holes = [(x, y, HolePost if rev is None else HoleM5) for x, y in PostCentres]
    else:
        holes = [] if rev is None else [(x, y, HoleM5) for x, y in RevCFeet]
    holes += [(x, y, ring) for x, y in RingHoles()]
    if kind in PeStud:
        holes.append(PeStud[kind] + (HoleM5,))
    slots = [] if kind == "base" else list(CableSlots) + BracketSlots(ring)
    return outline, holes, slots


def ObroundPts(x0, y0, x1, y1):
    """A slot with full-round ends as four (x, y, bulge) vertices, counter-clockwise; the
    bulge of 1 on a vertex makes the segment after it a half circle."""
    if x1 - x0 >= y1 - y0:
        r = (y1 - y0) / 2
        return [(x0 + r, y0, 0.0), (x1 - r, y0, 1.0), (x1 - r, y1, 0.0), (x0 + r, y1, 1.0)]
    r = (x1 - x0) / 2
    return [(x1, y0 + r, 0.0), (x1, y1 - r, 1.0), (x0, y1 - r, 0.0), (x0, y0 + r, 1.0)]


def DxfDoc(extent, contours):
    """ASCII DXF R12, millimetres, every entity on layer CUT; extent is the far corner (x, y).
    A contour is ("poly", [(x, y, bulge)]), a closed POLYLINE, or ("circle", x, y, dia)."""
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009",
           "9", "$INSUNITS", "70", "4",
           "9", "$EXTMIN", "10", "0.0", "20", "0.0", "30", "0.0",
           "9", "$EXTMAX", "10", "%.4f" % extent[0], "20", "%.4f" % extent[1], "30", "0.0",
           "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for c in contours:
        if c[0] == "poly":
            out.extend(["0", "POLYLINE", "8", "CUT", "66", "1", "10", "0.0", "20", "0.0", "30", "0.0",
                        "70", "1"])
            for x, y, bulge in c[1]:
                out.extend(["0", "VERTEX", "8", "CUT", "10", "%.4f" % x, "20", "%.4f" % y, "30", "0.0"])
                if bulge:
                    out.extend(["42", "%.4f" % bulge])
            out.extend(["0", "SEQEND", "8", "CUT"])
        else:
            _, x, y, d = c
            out.extend(["0", "CIRCLE", "8", "CUT", "10", "%.4f" % x, "20", "%.4f" % y, "30", "0.0",
                        "40", "%.4f" % (d / 2)])
    out.extend(["0", "ENDSEC", "0", "EOF"])
    return "\n".join(out) + "\n"


def DxfPlate(kind):
    """One deck plate as ASCII DXF R12: closed POLYLINEs (outline, slots) and CIRCLEs (holes)
    on layer CUT, millimetres, origin at the plate's front-left corner seen from above."""
    outline, holes, slots = PlateGeom(kind)
    return DxfDoc((BoxD, BoxW), [("poly", [(x, y, 0.0) for x, y in outline])]
                  + [("poly", ObroundPts(*s)) for s in slots]
                  + [("circle", x, y, d) for x, y, d in holes])


# ---------------------------------------------------------------- cut list, panels, PE bonding

StickL, Kerf, EndTrim = 1000.0, 3.0, 2.0   # 1000 mm sticks; saw kerf; one squaring cut per stick


def CutPieces():
    """(part, qty, length, ends) for every rail, cut in the shop from 1000 mm sticks."""
    return [("Lower post", len(PostCentres), LowPostL, "tap %s top" % PostThread),
            ("Upper post", len(PostCentres), UpPostL,
             "tap %s top; drill %s%s x %d bottom" % (PostThread, Dia, Mm(HolePost), math.ceil(StudSock) + 2)),
            ("Bottom ring, long", 2, RingLong, "between the lower posts"),
            ("Ring rail, short", 6, RingShort, "bottom, mid and lid ring"),
            ("Mid and lid ring, long", 4, BoxD, "drill %s%s through, 10 from ends" % (Dia, Mm(HolePost)))]


def NestSticks():
    """First-fit decreasing: a list of the lengths cut from each stick. Each piece costs its
    length plus one kerf, and each stick loses EndTrim to its squaring cut."""
    pieces = sorted((L for _, n, L, _ in CutPieces() for _ in range(n)), reverse=True)
    sticks = []
    for L in pieces:
        for s in sticks:
            if sum(p + Kerf for p in s) + L + Kerf <= StickL - EndTrim:
                s.append(L)
                break
        else:
            sticks.append([L])
    return sticks


LowerPanelH = LoDeck + LowPostL    # lower panels: from the floor to the lower post tops
UpperPanelH = BoxH - LowerPanelH   # upper panels: from the mid ring to the top of the lid ring
# The lower front and back panels start LowerTrim up, so their bottom edges stand clear of the gantry's lower
# members' top faces (ADR-0036, #350): the box needs only its 457 frame between those members, and below z
# LowerTrim the bottom ring's front and back rails are the wall. Their bottom post screws sit at LowEndScrewZ,
# which leaves PanelWeb or more of panel under the hole. The side panels still start at the floor.
LowerTrim = 11.0
LowEndScrewZ = 16.0
TrimPanelH = LowerPanelH - LowerTrim


def IsLower(name):
    """True for a lower wall panel (trimmed or not), False for an upper one and the top."""
    wall, z0 = PanelWall[name]
    return wall != "top" and z0 < LowerPanelH - 1e-6


def EnclosurePanels():
    """(name, qty, width, height, material, screws each). Each panel lies flat on its own outside
    face of the frame, so the corners stay open by one panel thickness. The screws are M5 into
    T-nuts: lower panels into the lower posts (2 per post) and, on the sides, the bottom ring (the
    lower front and back panels start LowerTrim up, over the ring's slot, so they have no ring
    screw), upper panels into the upper posts
    (2 per post) and the mid ring. None goes into the lid ring, so the lid ring
    still lifts off alone with the top. Every mains part sits on metal: the lower back panel,
    which carries the inlet and Q0, is cut from the base plate's sheet. Each panel is its own part:
    vents and gland holes make the left and right, or front and back, panels differ."""
    return [("Lower side, left", 1, BoxD, LowerPanelH, "acrylic", 6),
            ("Lower side, right", 1, BoxD, LowerPanelH, "acrylic", 6),
            ("Lower front", 1, BoxW, TrimPanelH, "acrylic", 4),
            ("Lower back: inlet and Q0", 1, BoxW, TrimPanelH, "aluminum", 4),
            ("Upper side, left", 1, BoxD, UpperPanelH, "acrylic", 6),
            ("Upper side, right", 1, BoxD, UpperPanelH, "acrylic", 6),
            ("Upper front", 1, BoxW, UpperPanelH, "acrylic", 5),
            ("Upper back", 1, BoxW, UpperPanelH, "acrylic", 5),
            ("Top, on the lid ring", 1, BoxD, BoxW, "acrylic", 8)]


SheetW, SheetH = 609.6, 457.2      # 24 x 18 in: the acrylic and the aluminum sheets
NestGap = 4.0                      # between parts and from the sheet edge
# The owner's laser (2026-10-17): 813 x 457 mm. A 24 x 18 in sheet goes in with its 24 in side along
# the 813 mm axis; PanelNest() checks that every part also lies inside the cutting area.
LaserBed = (813.0, 457.0)
ShearGap = 1.0                     # the aluminum is sheared, not lasered: no kerf to leave


def NestPlan():
    """The 1/8 in acrylic panels on 24 x 18 in sheets, and the two deck plates (the lower back
    panel beside the base plate) on the aluminum sheets: {sheet: [(panel name, x, y, w, h)]}. Hand-placed; PanelNest()
    proves every placement fits and that each acrylic panel is placed as often as it is used.
    The grommet rings, one per cable entry, take the offcut of acrylic 2, two abreast beside the
    upper side panels."""
    g, a = NestGap, ShearGap
    return {
        "acrylic 1": [("Top, on the lid ring", g, g, BoxD, BoxW),
                      ("Lower side, left", g, 2 * g + BoxW, BoxD, LowerPanelH),
                      ("Lower front", 2 * g + BoxD, g, TrimPanelH, BoxW)],
        "acrylic 2": [("Upper side, left", g, g, BoxD, UpperPanelH),
                      ("Upper side, right", g, 2 * g + UpperPanelH, BoxD, UpperPanelH)]
                     + [(RingName, 2 * g + BoxD + (k % 2) * (RingOD + g), g + (k // 2) * (RingOD + g),
                         RingOD, RingOD) for k in range(len(CableEntries))],
        "acrylic 3": [("Upper front", g, g, UpperPanelH, BoxW),
                      ("Upper back", 2 * g + UpperPanelH, g, UpperPanelH, BoxW),
                      ("Lower side, right", g, 2 * g + BoxW, BoxD, LowerPanelH)],
        "aluminum 1": [("Base plate", a, a, BoxD, BoxW),
                       ("Lower back: inlet and Q0", 2 * a + BoxD, a, TrimPanelH, BoxW)],
        "aluminum 2": [("Upper plate", a, a, BoxD, BoxW)],
    }


def PanelNest():
    """Check NestPlan(); returns the number of acrylic sheets."""
    used = {}
    for sheet, parts in NestPlan().items():
        g = NestGap if sheet.startswith("acrylic") else ShearGap
        for i, (name, x, y, w, h) in enumerate(parts):
            if x < g - 1e-6 or y < g - 1e-6 or x + w > SheetW - g + 1e-6 or y + h > SheetH - g + 1e-6:
                raise ValueError("%s: %s runs off the sheet" % (sheet, name))
            if x + w > LaserBed[0] or y + h > LaserBed[1]:
                raise ValueError("%s: %s lies outside the laser bed" % (sheet, name))
            for name2, x2, y2, w2, h2 in parts[i + 1:]:
                if x < x2 + w2 + g - 1e-6 and x2 < x + w + g - 1e-6 and \
                        y < y2 + h2 + g - 1e-6 and y2 < y + h + g - 1e-6:
                    raise ValueError("%s: %s and %s overlap" % (sheet, name, name2))
            used[name] = used.get(name, 0) + 1
    for name, n, w, h, mat, _ in EnclosurePanels():
        if used.get(name, 0) != n:
            raise ValueError("%s placed %d times, needs %d" % (name, used.get(name, 0), n))
    return sum(1 for s in NestPlan() if s.startswith("acrylic"))


# ---------------------------------------------------------------- panel cut-outs and their DXFs

# Each panel is a part on its own (u, v) axes, millimetres from its corner. A wall panel has v up
# from its bottom edge and u along x (side panels: the front edge at u = 0) or along y (front and
# back panels: the left edge at u = 0); the top has u = x and v = y, like the deck plates. A cut
# panel is the same part seen from either face, so it is turned over to put its u = 0 edge where
# this says. (wall, z of the panel's bottom edge):
PanelWall = {"Lower side, left": ("left", 0.0), "Lower side, right": ("right", 0.0),
             "Lower front": ("front", LowerTrim), "Lower back: inlet and Q0": ("back", LowerTrim),
             "Upper side, left": ("left", LowerPanelH), "Upper side, right": ("right", LowerPanelH),
             "Upper front": ("front", LowerPanelH), "Upper back": ("back", LowerPanelH),
             "Top, on the lid ring": ("top", BoxH)}
BackPanel, TopPanel = "Lower back: inlet and Q0", "Top, on the lid ring"
PanelWeb = 2.0                     # least material between two cuts, or between a cut and an edge
PostScrewIn = Frame / 2            # post screws this far from each post end: level with the rings
# The four lid screws (M6 x 35 socket head, issue #527; ISO 4762 gives a 10 mm head, 10.22 knurled, 6 tall) stand
# on the lid ring under the top. The top clears each head by LidHeadPlay across and passes the 5 mm key to it. Each
# passes the lid ring's HolePost into
# its upper post's end tap, which must take LidScrew's length less the ring. The box's rubber feet go on FootScrew
# into the kit's sliding T-nuts in the long bottom rails, through the base plate (FootRingHole). Sheet 4 and the box
# assembly drawing read these two, never the sheet's text.
LidScrew = (PostThread, 35)
LidHeadPlay = 1.5                  # what the M5 heads had in their 10.0 holes until issue #527
LidAccess = SocketHead[LidScrew[0]][0] + LidHeadPlay
SocketWallMin = 0.5                # least wall of the rail's core round an upper post's stud socket


def PostTapChecks():
    """Raise unless the bore is PostThread's tap drill, each end tap holds 2 diameters of thread (the studs in the
    lower posts, the lid screws in the upper ones), the stud socket leaves SocketWallMin of the core, and the stud
    socket and the lid tap do not meet. Returns (thread height in %, the studs' thread, the lid screws' thread,
    the socket's wall)."""
    d, p = float(PostThread[1:]), ThreadPitch[PostThread]
    if abs(d - p - BoreD) > 0.05:
        raise ValueError("%s's tap drill is %s, the bore is %s" % (PostThread, Mm(d - p), Mm(BoreD)))
    if LidScrew[0] != PostThread:
        raise ValueError("the lid screws are %s, the post ends are tapped %s" % (LidScrew[0], PostThread))
    lid = LidScrew[1] - Frame
    for what, depth in (("studs", StudLow), ("lid screws", lid)):
        if depth < 2 * d - 1e-9:
            raise ValueError("the %s catch %s of thread, under 2 x %s" % (what, Mm(depth), PostThread))
    wall = (RailCore - HolePost) / 2
    if wall < SocketWallMin:
        raise ValueError("a %s socket leaves %.2f of the rail's core" % (Mm(HolePost), wall))
    if math.ceil(StudSock) + 2 + lid + 2 > UpPostL:
        raise ValueError("the stud socket and the lid screw's tap meet in the upper post")
    return 100 * (d - BoreD) / (1.299 * p), StudLow, lid, wall


def ScrewName(screw):
    """'M6 x 35' for ("M6", 35); 'M5 (length owed)' while the length is None."""
    return "%s (length owed)" % screw[0] if screw[1] is None else "%s x %d" % screw


# Vent slots: 4 wide on an 8 mm pitch, so a 4 mm web, kept 4 in from what they serve. 4 mm is
# narrower than the 12 mm test finger of IEC 60529 code 2.
VentW, VentPitch, VentInset = 4.0, 8.0, 4.0
# The cable entries and their grommets are defined with the frame stack, which sizes the lower bay
# to the lower grommet (GrommetHole, RingOD, CableEntries).
# Air (issue #571, ADR-0044; the heat calculation is tools/box_heat.py). Wall slots stand in groups of VentGroup
# with a VentRib of solid acrylic between groups, VentInset in from the frame: SlotGroups().
VentGroup, VentRib = 9, 12.0
# The 24 V supply's bare board has no fan of its own (issue #571): two 60 x 60 fans side by side inside the lower right
# panel, between the bottom and the mid ring's rails, draw the lower bay's air through the board's cover from left to right
# and blow it out. Two, so that one that stops does not end the cooling (control box lead). Their size, height and places
# are tools/psu_board.py's: across from the heatsink as far as the front brackets and the cover's hatch allow. Each guard
# is cut into the panel: slots VentW wide with LowFanWeb between them, inside the fan's round opening, LowFanOpen of it
# open at least. No other slot is near, so the air cannot turn back in. LowFanPitch and LowFanHole are the usual screws and
# opening of a 60 mm frame, ASSUMED until a fan is in hand. A screw holds the fan's outer flange only (LowFanScrew long,
# its nut between the flanges): through both flanges it would end inside the cover.
PsuVentPanel = "Lower side, right"
LowFanHole, LowFanPitch, LowFanWeb, LowFanOpen = 58.0, Psu.FanPitch, 2.0, 0.60
LowFanScrew, LowFanFlange, NutM4H = 12, 4.0, 3.2   # M4 screw's length; the flange, ASSUMED; the nut's height, ISO 4032
LowFanLead = 172.0                 # y where the fan's leads turn from the front channel to the front wall, past LF's ring
# Air in, in the left side panels: (panel, front edge of the first slot, groups, slot height or None for the whole
# window). The upper row ends under UL's and ULM's flanges.
AirIn = [("Upper side, left", 26.0, 5, 30.0), ("Lower side, left", 66.0, 4, None)]
# The outlet fan of the upper bay: 80 x 80 x 25, 24 V DC, inside the upper right panel, blowing out, a wire finger
# guard between the two (ASSUMED 5 thick, as is the fan's screw pattern until the fan is in hand: 71.5 is the usual
# one of an 80 mm frame). FanAt is its centre, (x, z) of the box. Four M4 button heads stand outside, nothing else.
FanPanel, FanSize, FanAt = "Upper side, right", (80.0, 25.0), (230.0, 205.0)
FanHole, FanPitch, FanScrewD, FanGuardT = 76.0, 71.5, 4.5, 5.0      # 4.5 clears an M4
ButtonM4D, ButtonM4H = 7.6, 2.2    # M4 button head across and tall, ISO 7380-1
# PLACES KEPT, nothing cut or fitted. Two more TB6600 (drivers 9 and 10: the storage tower's fork and second lift) hang
# by printed carriers from the inner slot of the lid ring's back rail, on edge, terminals down: (name, box, the way of
# FB2 each shares, the driver on that way today). Every axis on those two ways is a 0.5 to 1 A motor.
HungDrivers = [("9", (405.0, 102.0, 200.0, 433.0, 198.0, 268.0), "F2-5", "A"),
               ("10", (405.0, 202.0, 200.0, 433.0, 298.0, 268.0), "F2-12", "U")]
# Their terminals face down, so a hung driver is wired on the bench or in the open top, and then hung: the carrier's two
# screws enter the rail's inner slot along x, over the driver, reached from the front with the top panel off. Its wires
# get a loop of HungLoop, and HungWireRoom stays free under the terminals up to the sockets' backs: a 14 AWG THHN of
# 2.8 (NEC Chapter 9 Table 5, 0.111 in) turns forward in 10 straight and a radius of 4 times that, 21 (ASSUMED rule).
HungWireRoom, HungLoop = 25.0, 200.0
# The motor sockets of issue #390 on the upper back panel, a place only: columns (y) and rows (z) of the box, hole and
# depth behind the panel, both ASSUMED until one socket is measured. Nothing of it is in the DXFs.
SocketCols, SocketRows, SocketHole, SocketDeep = [150.0 + 30.0 * k for k in range(5)], (148.0, 178.0), 16.0, 28.0
WallClear = 2.0                    # least gap between a part on a wall and anything else (WallPartChecks())
# PLACEHOLDERS, for the owner to supply. Nothing is cut while one is None, and PanelOpen() lists it
# on sheet 4 and on the console.
# Cut-outs in the aluminum lower back panel: ((u, v) of the centre, ("rect", w, h) or ("round", d),
# [(du, dv, dia)] screw holes about the centre); a "rect" may carry a corner radius as a fourth item.
# The inlet (owner, 2026-12-17, issue #546, ADR-0041): Schurter DF11.1089.0010.01, a C14 inlet in one housing with a
# 2-pole rocker that is also a thermal circuit breaker, so it is Q0 and Q0Cut stays None, and no fuse goes in the
# line. Numbers from the DF11 data sheet, screw-on mounting: the cut-out 73.5 x 29 +/-0.1 with corners R 2.95 and two
# 3.6 holes 82.5 apart (p. 3), the flange 91.5 x 32.5 (p. 3), 15 A 250 VAC by UL and 10 A by IEC (p. 1), 300 A short
# circuit capacity (p. 1). It lies on its side, clear of the door cable's gland and over the panel's PE stud; its flange
# ends 9.1 short of MainsSpan, inside the enclosure's mains collar.
# Its centre was (274, 58) until issue #571: there the breaker's body overlapped by 1.8 the ring screw's head of the
# corner bracket between the lower back right post and the mid ring. InletRoom() counts the brackets since then.
InletName = "IEC inlet with breaker"
InletPart = ("Schurter DF11.1089.0010.01", "486-1097-ND")
InletAmps = (15, 10)               # UL and CSA, IEC
InletTrip = (1.05, 1.32)           # it trips somewhere between these multiples of its rating at 23 degC (p. 4)
InletCutTol = 0.1                  # on the opening and its screw spacing (p. 3)
InletCut = (73.5, 29.0, 2.95)      # the opening: along u, along v, corner radius (p. 3)
InletScrews = (82.5, 3.6)          # the mounting holes: spacing, diameter (p. 3)
InletFlange = (91.5, 32.5)
# It stands with its breaker end toward the right wall and its C14 end toward the gland (control box lead,
# 2026-12-17): F0 ends at y 297, so the deep end lies partly past it. Behind the flange's back face, which is the
# panel's outer face (p. 3): the breaker's body 41.7, its two load tabs (6.3 x 0.8) and the factory links' sleeves 10.6
# more, the C14 end 27.9 with its PE tab. InletAlong gives where they sit along the body from its breaker end, scaled off
# p. 3's drawing (ESTIMATE, within 0.5): the body's end, the two load tabs, the links' sleeves, the PE tab.
InletDepth, InletBodyDepth, InletC14Depth = 41.7 + 10.6, 41.7, 27.9
InletLong = 72.7                   # the body in the opening, along u
InletAlong = {"body": (0.0, 49.9), "tabs": (9.4, 17.8), "links": (42.2, 45.7), "PE": 68.4}
InletTabZ = 5.5                    # the load tabs stand this far over and under the body's centre line (the same)
# Each of the three wires takes an insulated 90 degree flag connector, McMaster 7820K84 (the maker's drawing, read
# 2026-12-17): 0.667 in (16.9) long in the tab's direction with the barrel past the tab's end, 0.246 in (6.2) thick,
# 0.677 in (17.2) across, of which 7.4 is the barrel. The tabs lie on edge here, so the barrel points up or down: up,
# away from X0. InletFlag is how far one reaches past the tab's end if FlagIn of the tab goes in (ESTIMATE: none tried).
FlagPart, FlagL, FlagT, FlagW, FlagBarrel, FlagIn = "7820K84", 0.667 * 25.4, 0.246 * 25.4, 0.677 * 25.4, 7.4, 7.9
InletFlag = FlagL - FlagIn
# Least gap from the inlet with its connectors on to anything on the lower deck, F0 first: refused under InletClear,
# and PanelOpen() warns under InletWarn (control box lead, 2026-12-17: the connectors are insulated and F0's body is
# plastic). F0's own size is assumed (PartSize), so both are to be measured before the panel is cut.
InletClear, InletWarn = 2.0, 5.0
PlugAcross = 22.0                  # the cord's C13 plug along u, at most (ESTIMATE), centred on the C14 inlet,
InletC14At = InletLong - 9.45      # which is 9.45 from the body's C14 end (p. 3)
MainsCuts = {InletName: ((268.0, 55.0), ("rect",) + InletCut,
                         [(s * InletScrews[0] / 2, 0.0, InletScrews[1]) for s in (-1, 1)])}
Q0Cut = None                       # only if the inlet's switch is not 2-pole; the same form
# The back panel's own PE stud (BondPoints), inside the 110 VAC compartment's span of the back
# wall, from the compartment's edge to the right ring: (u, v) on the panel, 12 over the bottom ring's top
# (z LoDeck + Frame + 12; the panel starts at LowerTrim).
BackPeStud = (290.0, LoDeck + Frame + 12.0 - LowerTrim)
MainsSpan = (MainsZoneY, BoxW - Frame)
# The 110 VAC door cable (X1 to the S1 knob, the H1 lamp and the plate PE: sheets 1 and 2) leaves the
# compartment straight through the aluminum back panel, so it never crosses into the low-voltage side
# or shares a grommet with it: an M20 x 1.5 nylon cable gland (6 to 12 mm cable), halfway up the
# window (ADR-0013). (u of the centre, hole, across the locknut's corners, assumed.)
DoorGland = (205.0, 20.5, 30.0)
# The box in the gantry (issue #158 part A, ADR-0015, ADR-0036). The gantry is 2020 with a 6 mm slot (owner,
# 2026-10-19), so the kit's M5 roll-in T-nuts fit it. It stands on the bench with no feet, and the control box
# stands on its own rubber feet (FootH), on its own: h is up from the bench, and a box z is h - FootH (owner,
# 2026-12-07, #350). The front and back members run left to right in the planes of the box's front and back faces;
# the right members run front to back beside its right face. Measured face to face on 2026-10-19: in front, lower
# member to middle member 230 and middle to top 130; at the back, center member to top 38; the front and back top
# members at one height (the owner's scan of 2026-12-05 agrees within 2). The front middle member, which can move,
# goes up to GantryMidGap so the box lifts out under it (ADR-0015; the scan still read it at 230, and the owner
# raises it). GantryMembers: (face, member, h of its bottom face).
GantryMeasured = {"front lower to middle": 230.0, "front middle to top": 130.0, "back center to top": 38.0}
GantryMidGap = 315.0               # front, lower member's top face to the middle member's bottom face
GantryTopH = Frame + GantryMeasured["front lower to middle"] + Frame + GantryMeasured["front middle to top"]
# Two spare cast corner brackets hold the box to the gantry's right middle member, one at each right post
# (owner, 2026-12-07: "Accept right only mounting of the box"; ADR-0036). The vertical leg lies on the upper right
# panel over one solid spacer (MountSpacer()), held by that post's bottom panel screw (MountScrewZ), which passes the
# panel in a vertical slot MountSlotL long; the horizontal leg rests on the member's top face, held by one M5 into
# a roll-in T-nut. So the owner moves that member until its top face is BracketHoleIn under the screw line:
# RightMidTopH over the bench, and the slot lets the bracket seat on it +/- (MountSlotL - HoleM5) / 2 off that
# height. The brackets and their spacers set the box's X; its Y is held only by the T-nuts' clamp on the member,
# within the 457 frame's clearance between the lower members (LowerGapResidual). The joint locates the box; it is
# not structural. BracketHoleIn is a hole's distance from the bracket's inside corner, assumed until a bracket is
# measured. The member stands beside the mid ring, clear of the lower right panel's supply fans (the enclosure lead,
# 2026-12-07): no band in the right face's plane both clears the vent and meets no socket screw head, standing and
# lifted (MemberRoom()), so the screws whose socket heads would meet it take ISO 7380 button heads (ButtonScrews()),
# which a member may pass when the head stands ButtonClear or more inside its play at the play's low end (the
# control box lead, 2026-12-07, option a). The owner's tape of the member's inner face confirms that play.
# No bracket at the back: the scan puts the back center member's inner face in the back lower member's plane, and
# at any height inside the box a member there meets the back face (the upper back acrylic stands proud of the
# aluminum, and the grommet flanges, the door gland, the PE stud and the post screws fill the rest; GantryChecks()
# checks the band it would need). It stays at its measured height, over the lifted box. None at the front either:
# the box lifts out forward under the front middle member.
BracketHoleIn = 10.0
MountSlotL = 12.0
MountWalls = ("right",)
MountScrewZ = UpDeck + PostScrewIn # the upper side panels' bottom post screw line, box z
RightMidTopH = FootH + MountScrewZ - BracketHoleIn
# How far the owner may set the member's top face off RightMidTopH: at it or up to 1.5 above, never below (the
# enclosure lead's P-PSU seal sits under it; control box lead, 2026-12-07). At either end, with the feet settled
# or not, the bracket hole keeps SlotMargin of the slot, and the member's top stays HeadGapMin under the bracket
# screw's head (GantryChecks()).
RightMidTopTol = (0.0, 1.5)
SlotMargin = 0.5
HeadGapMin = 2.0
# ISO 7380-1 M5 button head: k 2.75 tall, dk 9.5 across. ButtonClear: what such a head keeps inside a member's play.
ButtonM5H, ButtonM5D = 2.75, 9.5
ButtonClear = 2.0
# A member under the heads (the right lower member) is never passed in the lift: the heads rise away from it, so a
# head beside it only has to clear it standing, by StaticClear. The box's feet settle under its weight by up to
# FootSettle (ASSUMED: measure a loaded foot), so every standing height check lets the box sink that far.
# RightMemberStep: the right middle member's inner face this far outside the right lower member's (scan,
# 2026-12-05, slot centres 893.8 and 882.7 + 10 raw, X-corrected; PROVISIONAL): the spacer sets the box's X on the
# middle member, so the lower member's play is the middle one's less this.
StaticClear = 1.0
FootSettle = 1.0
RightMemberStep = 1.09
GantryMembers = [("front", "lower", 0.0), ("front", "middle", Frame + GantryMidGap),
                 ("front", "top", GantryTopH), ("back", "lower", 0.0),
                 ("back", "center", GantryTopH - GantryMeasured["back center to top"] - Frame),
                 ("back", "top", GantryTopH), ("right", "lower", 0.0), ("right", "middle", RightMidTopH - Frame)]
# The play from the panel's outer face to the member's inner face at each mount, PROVISIONAL until the owner tapes
# the right middle member's inner face (#350, owed inputs): the control box lead's nominal 5.9. The box stands with
# its right panels' screw heads on the right lower member's inner face (the owner's tape of 2026-12-03 placed it
# there); the 2026-12-05 scan reads the right middle member's inner face 5.95 out from the right panels (its
# X-corrected 874.7 against 868.76) or 6.09 (1.09 past the right lower member's, on the tape's 873.76).
MountPlay = {"right": 5.9}
MountPlaySource = ("PROVISIONAL: the control box lead's nominal; the 2026-12-05 scan reads 5.95 to 6.09 with the "
                   "box's right panel heads on the right lower member; tape it")
# The gap between the lower members' inner faces, at both box ends (owner, 2026-12-07, MEAS): a loose 457 rail
# square to the members, its far end on the back member's inner face, left 3.85 to 3.90 at the front. Only the
# 457 frame stands between them now, in the band from the feet to the members' top faces, and it wants FrameGapMin
# in all; the trimmed front and back panels' bottom edges stand PanelEdgeClear or more over the members' top faces.
LowerGapResidual = (3.85, 3.90)
SpacerTol = 0.5                    # a mount spacer within this of the play (control box lead, 2026-12-07)
# The frame is centred front to back between the lower members (control box lead, 2026-12-07): its front face this
# far behind the front lower member's inner face, half the mean residual, set with a feeler or a shim card before the
# right brackets are tightened. The storage lead takes it as the interface number, +/- 0.5.
BoxFrontGap = round(sum(LowerGapResidual) / len(LowerGapResidual) / 2, 2)
FrameGapMin = 1.0
PanelEdgeClear = 2.0
# A mains cut-out in the back panel (MainsCuts, Q0Cut) carries a flange outside, this far past the cut-out along u
# and along v: the inlet's own (InletFlange).
CutFlange = tuple((a - b) / 2 for a, b in zip(InletFlange, MainsCuts[InletName][1][1:3]))
# To come out, the box lifts until its feet clear a lower member's top face by LiftMargin, then slides forward
# under the front middle member, which wants LiftMargin over the lifted box too. The lift is fixed at LiftL: the
# storage strip's slide band keys to it, and the storage lead's window with the feet is StorageLiftWindow
# (2026-12-07); GantryChecks() holds both.
LiftMargin = 5.0
LiftL = Frame + LiftMargin
StorageLiftWindow = (22.05, 34.45)


def MountPanelOf(wall):
    """The wall panel a mount bracket's screw passes (the one whose span holds MountScrewZ)."""
    for name, (w, z0) in PanelWall.items():
        if w == wall and z0 < MountScrewZ < z0 + PanelSpec(name)[3]:
            return name
    raise ValueError("no %s panel at the mount screw line z %s" % (wall, Mm(MountScrewZ)))


def MountJoint(wall):
    """The JointScrews name of the panel screw through a mount bracket on wall."""
    return "mount bracket over the %s %s panel" % (wall, "lower" if IsLower(MountPanelOf(wall)) else "upper")


def MemberPlay(wall, name):
    """A gantry member's inner face out from the panels' outer face, nominal and PROVISIONAL: on a mount wall
    the middle member's MountPlay (the spacer) and the lower member's that less RightMemberStep; 0 for the
    others, which are taken as in the face's plane."""
    if wall not in MountWalls:
        return 0.0
    return {"middle": MountPlay[wall], "lower": MountPlay[wall] - RightMemberStep}.get(name, 0.0)


def MemberPlayLow(wall, name):
    """MemberPlay() at its low end: the spacer may be SpacerTol thinner than the play."""
    play = MemberPlay(wall, name)
    return play - SpacerTol if play > 0 else 0.0


def MemberClear(name):
    """What a head beside a member must keep inside its play: ButtonClear by one the heads pass in the lift (the
    middle member), StaticClear by one under them (the lower member)."""
    return StaticClear if name == "lower" else ButtonClear


def MeetsMember(p, wall, name, m0, m1):
    """Does the protrusion p (FaceProtrusions() form) share height with the member (box z m0 to m1), with the
    box sunk FootSettle on its feet, and stand too far out to pass it: deeper than the member's low-end play
    less MemberClear()?"""
    return (p[3] - FootSettle < m1 - 1e-6 and p[4] > m0 + 1e-6
            and p[5] > MemberPlayLow(wall, name) - MemberClear(name) + 1e-9)


def MountSpacer(play):
    """The thickness of the one solid spacer (a 5052 or printed block with a 5.5 hole) between a mount bracket's
    vertical leg and its panel, so the bracket's member-side hole lands on the member's slot: the play to 0.1,
    within 0.5 of it as the control box lead's rule asks, and none at a play of 0.5 or less. Raises on a negative
    play (the panel would stand in the member)."""
    if play < -1e-9:
        raise ValueError("a mount member's inner face %s inside the panel's outer face" % Mm(-play))
    return 0.0 if play <= 0.5 + 1e-9 else round(play, 1)


# The M5 lengths on hand: the kit (8 to 35 mm, 9 per size) and the packs on the BoM.
M5Lengths = (8, 10, 12, 16, 20, 25, 30, 35)
MaxHeadWashers = 2


def SizeScrew(thread, stack):
    """(length, washers under the head): the shortest stocked length, with the fewest DIN 125 washers under its
    head (up to MaxHeadWashers), that lands its tip SlotLip + 3 pitches to SlotDepth - 0.5 past the rail face
    through stack. Raises if none does."""
    for k in range(MaxHeadWashers + 1):
        for L in M5Lengths:
            tip = L - sum(stack) - k * WasherM5
            if SlotLip + 3 * ThreadPitch[thread] - 1e-9 <= tip <= SlotDepth - 0.5 + 1e-9:
                return L, k
    raise ValueError("no %s length lands through a %s mm stack" % (thread, Mm(round(sum(stack), 2))))


def PanelSpec(name):
    """The EnclosurePanels() row of a panel."""
    for row in EnclosurePanels():
        if row[0] == name:
            return row
    raise KeyError(name)


def PanelWindow(name):
    """(u0, v0, u1, v1): the opening behind a panel, between the frame members it is screwed to."""
    wall, z0 = PanelWall[name]
    if wall == "top":
        return (Frame, Frame, BoxD - Frame, BoxW - Frame)
    span = BoxD if wall in ("left", "right") else BoxW
    if IsLower(name):
        return (Frame, LoDeck + Frame - z0, span - Frame, LowerPanelH - z0)
    return (Frame, UpDeck - z0, span - Frame, TopIn - z0)


def PanelScrews(name):
    """(u, v) of each M5 on the slot centre lines. A wall panel: two per post, PostScrewIn from
    the post ends, and one (upper front, upper back) or two (sides) at an even pitch into the bottom
    ring (lower panels) or the mid ring (upper panels). The lower front and back panels start LowerTrim
    up: they have no ring screw, and their bottom post screws sit at LowEndScrewZ. A mount bracket's
    screw is the post screw it covers (MountBrackets()). The top: three per long lid-ring rail between
    the lid screws, one per short rail."""
    wall, z0 = PanelWall[name]
    c = Frame / 2
    if wall == "top":
        xs = [c + (BoxD - Frame) * k / 4 for k in (1, 2, 3)]
        return ([(x, c) for x in xs] + [(x, BoxW - c) for x in xs]
                + [(c, BoxW / 2), (BoxD - c, BoxW / 2)])
    span = BoxD if wall in ("left", "right") else BoxW
    endWall = wall in ("front", "back")
    lower = IsLower(name)
    if lower:
        low = LowEndScrewZ if endWall else LoDeck + PostScrewIn
        posts, ring = (low - z0, MidF0 - PostScrewIn - z0), LoDeck + c - z0
    else:
        posts, ring = (UpDeck + PostScrewIn - z0, TopIn - PostScrewIn - z0), MidF0 + c - z0
    n = 0 if endWall and lower else 1 if endWall else 2
    us = [c + (span - Frame) * k / (n + 1) for k in range(1, n + 1)]
    return [(u, v) for u in (c, span - c) for v in posts] + [(u, ring) for u in us]


def SlotGroups(u0, groups, v0, v1):
    """[(u0, v0, u1, v1)]: groups of VentGroup slots on VentPitch from u0 on, VentRib solid between groups."""
    step = (VentGroup - 1) * VentPitch + VentW + VentRib
    return [(u0 + g * step + k * VentPitch, v0, u0 + g * step + k * VentPitch + VentW, v1)
            for g in range(groups) for k in range(VentGroup)]


def SlotArea(slots):
    """The open area of vent slots with round ends, mm2."""
    out = 0.0
    for u0, v0, u1, v1 in slots:
        w, h = sorted((u1 - u0, v1 - v0))
        out += w * (h - w) + math.pi * w ** 2 / 4
    return out


def SideVents(name):
    """The air inlet slots of a left side panel (AirIn), on its (u, v)."""
    out = []
    for panel, u0, groups, tall in AirIn:
        if panel == name:
            _, w1, _, w3 = PanelWindow(name)
            out += SlotGroups(u0, groups, w1 + VentInset, w3 - VentInset if tall is None else w1 + VentInset + tall)
    return out


def TopVents():
    """Three slots over each TB6600 along its 96 mm length: (u0, v0, u1, v1) on the top; the last six over the places
    of the two hung drivers (HungDrivers)."""
    y0, y1 = UpRows["drivers"]
    out = []
    for x in DrvX:
        for k in (-1, 0, 1):
            uc = x + 14.0 + VentPitch * k
            out.append((uc - VentW / 2, y0 + VentInset, uc + VentW / 2, y1 - VentInset))
    for _, (x0, y0, _, x1, y1, _), _, _ in HungDrivers:
        for k in (-1, 0, 1):
            uc = (x0 + x1) / 2 + VentPitch * k
            out.append((uc - VentW / 2, y0 + VentInset, uc + VentW / 2, y1 - VentInset))
    return out


def LowFanAt():
    """(x, z) of the middle of the supply's two fans in box coordinates, from tools/psu_board.py."""
    x, _, up = SupplyCover()["fan"]
    return x, LoDeck + up


def LowFansAt():
    """[(x, z)] of the supply fans' centres in box coordinates, front one first."""
    return sorted((x, LoDeck + up) for x, _, up in SupplyCover()["fans"])


def FanGuard(x, z):
    """One supply fan's guard on its panel's (u, v): upright slots VentW wide with round ends, LowFanWeb apart, each as long
    as the round opening LowFanHole lets it be."""
    r, z0, pitch, out = LowFanHole / 2 - VentW / 2, PanelWall[PsuVentPanel][1], VentW + LowFanWeb, []
    k = int(r // pitch)
    for i in range(-k, k + 1):
        half = math.sqrt(r ** 2 - (i * pitch) ** 2) + VentW / 2
        out.append((x + i * pitch - VentW / 2, z - z0 - half, x + i * pitch + VentW / 2, z - z0 + half))
    return out


def PsuVent():
    """(panel, slots): the supply fans' guards (FanGuard())."""
    return PsuVentPanel, [q for x, z in LowFansAt() for q in FanGuard(x, z)]


def LowFanGeom():
    """The supply fans' screw holes on their panel, four a fan, (u, v, dia)."""
    h, z0 = LowFanPitch / 2, PanelWall[PsuVentPanel][1]
    return [(x + i * h, z - z0 + j * h, FanScrewD) for x, z in LowFansAt() for i in (-1, 1) for j in (-1, 1)]


def LowFanSpan():
    """(x0, x1) of the supply fans' frames on the right wall: what the enclosure's collar goes round."""
    xs = [x for x, _ in LowFansAt()]
    return min(xs) - Psu.FanSize / 2, max(xs) + Psu.FanSize / 2


def PsuVentChecks():
    """{"slots": the guards' slots, "open": the least open share of a fan's round opening, "member": the least height from a
    fan's frame to a gantry member}. Raises if a fan is thicker than a wall rail is deep, its frame leaves the panel's
    window by less than WallClear, stands in the cover's hatch, in the other fan or behind a gantry member, a guard is less
    open than LowFanOpen, or a screw reaches the fan's inner flange, past which the cover stands."""
    name, a = PsuVentPanel, Psu.FanSize / 2
    w, z0, fans = PanelWindow(name), PanelWall[name][1], LowFansAt()
    if Psu.FanThick > Frame + 1e-9:
        raise ValueError("a supply fan is %s thick, the rails it stands between %s deep" % (Mm(Psu.FanThick), Mm(Frame)))
    if any(b[0] - f[0] < 2 * a - 1e-9 for f, b in zip(fans, fans[1:])):
        raise ValueError("the supply fans' frames overlap")
    grip = PanelThick(name) + LowFanFlange + NutM4H
    if not grip <= LowFanScrew <= PanelThick(name) + Psu.FanThick - LowFanFlange:
        raise ValueError("an M4 x %s screw does not hold a supply fan by its outer flange alone: %.1f to %.1f"
                         % (LowFanScrew, grip, PanelThick(name) + Psu.FanThick - LowFanFlange))
    hatch = SupplyCover()["hatch"]
    hx0, _, hx1, _ = hatch["box"]
    member = []
    for x, z in fans:
        if min(x - a - w[0], z - a - z0 - w[1], w[2] - x - a, w[3] + z0 - z - a) < WallClear - 1e-9:
            raise ValueError("a supply fan at x %s, z %s does not stand %s inside its panel's window"
                             % (Mm(x), Mm(z), Mm(WallClear)))
        if hatch["face"] > BoxW - Psu.FanThick - WallClear and x + a > hx0 - WallClear + 1e-9 \
                and x - a < hx1 + WallClear - 1e-9:
            raise ValueError("a supply fan at x %.1f to %.1f stands in the hatch of the supply's cover, x %.1f to %.1f"
                             % (x - a, x + a, hx0, hx1))
        for _, m0, m1 in MemberBands(PanelWall[name][0]):
            member.append(max(m0 - z - a, z - a - m1))
    if min(member) < 0:
        raise ValueError("a right gantry member stands in front of a supply fan")
    share = min(SlotArea(FanGuard(x, z)) for x, z in fans) / (math.pi * LowFanHole ** 2 / 4)
    if share < LowFanOpen:
        raise ValueError("a supply fan's guard is %.0f %% open; %.0f wanted" % (100 * share, 100 * LowFanOpen))
    return {"slots": len(PsuVent()[1]), "open": share, "member": min(member)}


def FanGeom():
    """The outlet fan's holes on FanPanel, (u, v, dia): the opening and its four screws."""
    u, v, h = FanAt[0], FanAt[1] - PanelWall[FanPanel][1], FanPitch / 2
    return [(u, v, FanHole)] + [(u + i * h, v + j * h, FanScrewD) for i in (-1, 1) for j in (-1, 1)]


def WallParts():
    """[(name, (x0, y0, z0, x1, y1, z1))]: what the walls carry inside, in box coordinates: the outlet fan with its
    guard, the supply's two fans in the lower bay, and the places kept for drivers 9 and 10 and for the motor sockets of issue #390."""
    a, t = FanSize
    (x, z), r = FanAt, SocketHole / 2
    s = Psu.FanSize / 2
    return ([("the outlet fan", (x - a / 2, BoxW - FanGuardT - t, z - a / 2, x + a / 2, BoxW, z + a / 2))]
            + [("supply fan %d" % (i + 1), (fx - s, BoxW - Psu.FanThick, fz - s, fx + s, BoxW, fz + s))
               for i, (fx, fz) in enumerate(LowFansAt())]
            + [("driver %s's place" % n, b) for n, b, _, _ in HungDrivers]
            + [("a motor socket's place", (BoxD - SocketDeep, y - r, zz - r, BoxD, y + r, zz + r))
               for y in SocketCols for zz in SocketRows])


def WallPartChecks():
    """{wall part: (least gap, to what)}. Raises unless each WallParts() entry keeps WallClear to every deck part, frame
    member, corner bracket, plate, panel and grommet's cables (BondObstacles(), which holds the other wall parts too), its
    own panel aside; HungWireRoom is free under drivers 9 and 10 from their front to the sockets' backs; the sockets' holes keep BundleGap to UB's (motor cables beside signal cables); and the fan's
    opening and screws keep WallClear inside their panel's window."""
    own = {"the outlet fan": "the right panels", "supply fan 1": "the right panels", "supply fan 2": "the right panels", "a motor socket's place": "the back panels"}
    out = {}
    for name, a in WallParts():
        for what, b in BondObstacles():
            if what == own.get(name) or b == a or what == name == "a motor socket's place" \
                    or (name.startswith("supply fan") and what.startswith(("24 V supply", "supply fan"))):
                # the fans draw from the cover, Psu.Around away, and stand Psu.FanGap apart: PsuVentChecks()
                continue
            gap = max(max(b[k] - a[k + 3], a[k] - b[k + 3]) for k in range(3))
            if gap < WallClear - 1e-9:
                raise ValueError("%s comes %.2f from %s; %s wanted" % (name, gap, what, Mm(WallClear)))
            if name not in out or gap < out[name][0]:
                out[name] = (gap, what)
    for n, (x0, y0, z0, _, y1, _), _, _ in HungDrivers:
        under = (x0, y0, z0 - HungWireRoom, BoxD - SocketDeep, y1, z0)
        for what, b in BondObstacles():
            if max(max(b[k] - under[k + 3], under[k] - b[k + 3]) for k in range(3)) < -1e-9:
                raise ValueError("%s stands in the %s under driver %s's terminals" % (what, Mm(HungWireRoom), n))
    ub = [(BoxPoint(p, u, v)) for (p, u, v, _), e in zip(GrommetAt(), CableEntries) if e[3] == "UB"][0]
    near = min(math.hypot(y - ub[1], z - ub[2]) for y in SocketCols for z in SocketRows) - (GrommetHole + SocketHole) / 2
    if near < BundleGap - 1e-9:
        raise ValueError("a motor socket's hole comes %.1f from UB's; %s wanted" % (near, Mm(BundleGap)))
    w = PanelWindow(FanPanel)
    for u, v, d in FanGeom():
        if min(u - d / 2 - w[0], v - d / 2 - w[1], w[2] - u - d / 2, w[3] - v - d / 2) < WallClear:
            raise ValueError("the outlet fan's holes run over the frame")
    return out


def GrommetAt():
    """[(panel, u, v, cables)]: each cable entry halfway up its panel's window."""
    out = []
    for panel, u, cables, _ in CableEntries:
        _, w1, _, w3 = PanelWindow(panel)
        out.append((panel, u, (w1 + w3) / 2, cables))
    return out


def RoundRect(uc, vc, w, h, r):
    """A w x h rectangle about (uc, vc) with corners of radius r (0 for sharp ones) as (u, v, bulge) vertices,
    counter-clockwise, like ObroundPts(): a bulge of tan(22.5 deg) makes the segment after it a quarter circle."""
    a, b, k = w / 2, h / 2, math.tan(math.pi / 8)
    if r <= 0:
        return [(uc - a, vc - b, 0.0), (uc + a, vc - b, 0.0), (uc + a, vc + b, 0.0), (uc - a, vc + b, 0.0)]
    return [(uc - a + r, vc - b, 0.0), (uc + a - r, vc - b, k), (uc + a, vc - b + r, 0.0), (uc + a, vc + b - r, k),
            (uc + a - r, vc + b, 0.0), (uc - a + r, vc + b, k), (uc - a, vc + b - r, 0.0), (uc - a, vc - b + r, k)]


def MainsOpenings():
    """The rectangular mains cut-outs of the back panel as RoundRect() vertices, arcs and all: what the DXF cuts."""
    return [RoundRect(c[0][0], c[0][1], *(tuple(c[1][1:]) + (0.0,))[:3])
            for c in list(MainsCuts.values()) + [Q0Cut] if c is not None and c[1][0] == "rect"]


def MainsGeom():
    """(holes, cut-outs) of the IEC inlet, of Q0 if it has its own, and of the door cable gland, on
    the back panel; a cut-out's rounded corners as chords (MainsOpenings() has the arcs)."""
    holes, polys = [], [list(DxfShape(("poly", p))[1]) for p in MainsOpenings()]
    for cut in list(MainsCuts.values()) + [Q0Cut]:
        if cut is None:
            continue
        (uc, vc), shape, screws = cut
        if shape[0] != "rect":
            holes.append((uc, vc, shape[1]))
        holes += [(uc + du, vc + dv, d) for du, dv, d in screws]
    _, w1, _, w3 = PanelWindow(BackPanel)
    holes.append((DoorGland[0], (w1 + w3) / 2, DoorGland[1]))
    return holes, polys


def InletSolids(flag=True):
    """[(name, (x0, y0, z0, x1, y1, z1))]: the inlet behind the back panel in box coordinates, its breaker end toward
    the right wall: the breaker's body, the links' sleeves, the C14 end and the three tabs, each tab with its flag
    connector (barrel up) if flag."""
    (uc, vc), shape, _ = MainsCuts[InletName]
    zc, face, hz = PanelWall[BackPanel][1] + vc, BoxD + BasePlateT, shape[2] / 2
    end = uc + InletLong / 2

    def Along(t0, t1, depth, z0, z1, root=None):
        return (face - depth, end - t1, z0, BoxD if root is None else face - root, end - t0, z1)

    b0, b1 = InletAlong["body"]
    out = [("body", Along(b0, b1, InletBodyDepth, zc - hz, zc + hz)),
           ("links", Along(*(InletAlong["links"] + (InletDepth, zc - hz, zc + hz, InletBodyDepth)))),
           ("C14 end", Along(b1, InletLong, InletC14Depth, zc - hz, zc + hz))]
    tabs = [("tab 1", InletAlong["tabs"][0], InletDepth, zc + InletTabZ, InletBodyDepth),
            ("tab 2", InletAlong["tabs"][1], InletDepth, zc - InletTabZ, InletBodyDepth),
            ("PE tab", InletAlong["PE"], InletC14Depth, zc, InletC14Depth - 6.7)]
    for name, t, depth, z, root in tabs:
        half, w = (FlagT / 2, (FlagW - FlagBarrel) / 2) if flag else (0.4, 3.15)
        out.append((name, Along(t - half, t + half, depth + (InletFlag if flag else 0.0), z - w,
                                z + w + (FlagBarrel if flag else 0.0), root)))
    return out


def CornerBrackets():
    """[(name, box)]: the frame's cast corner brackets in box coordinates, each as its two legs (BracketLegT thick,
    BracketLegL long, BracketW wide) and its two M5 socket heads, BracketHoleIn from the corner (assumed until a bracket is
    measured). tools/build_box_model.py draws the same 32."""
    F, T, L, w = Frame, BracketLegT, BracketLegL, BracketW
    out = []

    def Add(name, p, a, b):
        """The bracket with its inside corner at p and its legs along the unit vectors a and b."""
        c = [1 - abs(a[k]) - abs(b[k]) for k in range(3)]                   # across the bracket
        for leg, u, v in (("ring", a, b), ("post", b, a)):                  # the leg along u, standing T off along v
            for what, u0, u1, v0, v1, half in (("leg", 0.0, L, 0.0, T, w / 2),
                                               ("screw head", BracketHoleIn - HeadM5 / 2, BracketHoleIn + HeadM5 / 2, T,
                                                T + HeadM5H, HeadM5 / 2)):
                q = [[p[k] + u[k] * i + v[k] * j + c[k] * h for k in range(3)] for i in (u0, u1) for j in (v0, v1)
                     for h in (-half, half)]
                out.append(("corner bracket's %s %s, %s" % (leg, what, name),
                            tuple(min(r[k] for r in q) for k in range(3)) + tuple(max(r[k] for r in q) for k in range(3))))

    for x, y in PostCentres:
        dx, dy = (1 if x < BoxD / 2 else -1), (1 if y < BoxW / 2 else -1)
        xi, yi = x + dx * F / 2, y + dy * F / 2
        at = "%s %s" % ("front" if dx > 0 else "back", "left" if dy > 0 else "right")
        for z, up, joint in ((LoDeck + F, 1, "bottom ring to lower post"), (MidF0, -1, "lower post to mid ring"),
                             (UpDeck, 1, "upper post on the upper plate")):
            Add("%s, %s, long rail" % (joint, at), (xi, y, z), (dx, 0, 0), (0, 0, up))
            Add("%s, %s, short rail" % (joint, at), (x, yi, z), (0, dy, 0), (0, 0, up))
        for z, joint in ((MidF0 + F / 2, "mid ring corner"), (TopIn + F / 2, "lid ring corner")):
            Add("%s, %s" % (joint, at), (xi, yi, z), (dx, 0, 0), (0, dy, 0))
    return out


# The four corner brackets beside the supply's cover, the only ones that may come nearer to it than BracketFree (control box
# lead, 2026-12-23): each lies in the band of a rail or post, and the cover is plastic with Psu.Air to live metal inside it.
CoverBrackets = ("bottom ring to lower post, front right, long rail", "bottom ring to lower post, front right, short rail",
                 "lower post to mid ring, front right, long rail", "lower post to mid ring, front right, short rail")


def BracketBlocks():
    """[(name, box, band)]: the 32 corner brackets as full blocks, BracketLegL square and BracketW wide. band is None, or for
    the four of CoverBrackets the same block as wide as the rail or post in whose band it lies (Frame): all the room it can
    take there while it is no wider than that. BracketW is a shop's listing, not a measurement."""
    legs = {}
    for name, b in CornerBrackets():
        what, at = name.split(", ", 1)
        if what.endswith("leg"):
            q = legs.setdefault(at, list(b))
            legs[at] = [min(q[k], b[k]) for k in range(3)] + [max(q[k + 3], b[k + 3]) for k in range(3)]
    if len(legs) != 32:
        raise ValueError("%d corner brackets, not 32" % len(legs))
    out = []
    for at, b in legs.items():
        band = None
        if at in CoverBrackets:
            k = 1 if at.endswith("long rail") else 0                       # across the rail
            mid = (b[k] + b[k + 3]) / 2
            band = tuple(mid - Frame / 2 if i == k else mid + Frame / 2 if i == k + 3 else v for i, v in enumerate(b))
        out.append((at, tuple(b), band))
    if sum(1 for _, _, band in out if band) != len(CoverBrackets):
        raise ValueError("a bracket of CoverBrackets is not on the frame")
    return out


BracketFree = 4.0                  # from any part to a corner bracket's full block, until one is measured (issue #571):
                                   # then the measured bracket plus 2


def BracketChecks():
    """[(gap, part, bracket)], nearest first: every part, rail and duct on the decks (DeckSolids()) and on the walls
    (WallParts()) to every corner bracket's full block. Raises under BracketFree. A pair counts unless the upper plate lies
    between them. One exemption: the supply's cover keeps only Psu.Around to the four of CoverBrackets, judged as wide
    as the rail or post they lie in, so BracketW may not pass Frame. The mains inlet is not in the list: InletRoom() holds
    it to every bracket's legs and screw heads."""
    parts = [(s["label"] or s["key"] or s["kind"], s["deck"], s["key"] == "PSU",
              s["box"][:2] + ((LoDeck if s["deck"] == "lower" else UpDeck),) + s["box"][2:]
              + ((LoDeck if s["deck"] == "lower" else UpDeck) + s["top"],)) for s in DeckSolids()]
    parts += [(n, "lower" if b[5] <= UpPlate0 else "upper", False, b) for n, b in WallParts()]
    out = []
    for name, deck, cover, a in parts:
        for at, b, band in BracketBlocks():
            if (b[5] <= UpPlate0 + 1e-6) != (deck == "lower"):
                continue
            want = BracketFree
            if cover and band:
                if BracketW > Frame + 1e-6:
                    raise ValueError("a corner bracket %s wide stands out of its %s rail toward the supply's cover"
                                     % (Mm(BracketW), Mm(Frame)))
                b, want = band, Psu.Around
            gap = max(max(b[k] - a[k + 3], a[k] - b[k + 3]) for k in range(3))
            if gap < want - 1e-6:
                raise ValueError("%s comes %.1f from the corner bracket at %s; %s wanted" % (name, gap, at, Mm(want)))
            out.append((gap, name, at))
    return sorted(out)


def CoverBracketGap():
    """(gap, bracket): the supply's cover to the nearest corner bracket, one of CoverBrackets taken as wide as
    its rail or post."""
    return min((gap, at) for gap, name, at in BracketChecks() if name == "24 V supply")


def InletRoom(flag=True):
    """{name: gap}: from the inlet's solids, with the flag connectors on if flag, to each part, rail and duct on the
    lower deck, the bottom and mid rings, the post beside it, every corner bracket with its screws' heads
    (CornerBrackets(), issue #571) and the nuts under the upper plate, nearest first. The gap
    between two boxes is the largest of the three axes' clearances, negative when they overlap."""
    fixed = [(s["label"] or s["key"] or s["kind"], s["box"][:2] + (LoDeck,) + s["box"][2:] + (LoDeck + s["top"],))
             for s in DeckSolids() if s["deck"] == "lower"]
    tail = max(length - sum(stack) - UpPlateT for _, _, length, stack, _ in ThroughScrews)
    fixed += [("bottom ring's back rail", (BoxD - Frame, 0.0, LoDeck, BoxD, BoxW, LoDeck + Frame)),
              ("mid ring's back rail", (BoxD - Frame, 0.0, MidF0, BoxD, BoxW, UpPlate0)),
              ("lower post", (BoxD - Frame, BoxW - Frame, LoDeck, BoxD, BoxW, MidF0)),
              ("nuts under the upper plate", (0.0, 0.0, UpPlate0 - PlateSag(E5052, Nu5052, UpPlateT) - tail, BoxD, BoxW,
                                              UpPlate0))]
    fixed += CornerBrackets()
    out = {}
    for gap, name in sorted((min(max(max(b[k] - a[k + 3], a[k] - b[k + 3]) for k in range(3))
                                 for _, a in InletSolids(flag)), name) for name, b in fixed):
        out.setdefault(name, gap)
    return out


def InletChecks():
    """Raise unless the inlet, with its flag connectors on, keeps InletClear to everything on the lower deck (F0 is the
    nearest part behind its tabs) and to the frame's corner brackets and their screws' heads, its flange keeps EntryEdge to the gland's locknut, the panel screws' heads and the PE
    stud's, and the cord's plug keeps it to the gland outside. Returns the room to F0, the least of the flange's gaps
    and the plug's to the gland."""
    for name, gap in InletRoom().items():
        if gap < (0.0 if name in ("bottom ring's back rail", "mid ring's back rail") else InletClear) - 1e-9:
            raise ValueError("the inlet, its flag connectors reaching %s past the tabs, comes %s from the %s; %s wanted"
                             % (Mm(round(InletFlag, 1)), "%.2f" % gap, name, Mm(InletClear)))
    (uc, vc), shape, screws = MainsCuts[InletName]
    if shape != ("rect",) + InletCut or sorted(screws) != [(s * InletScrews[0] / 2, 0.0, InletScrews[1]) for s in (-1, 1)]:
        raise ValueError("the inlet's cut-out is not the data sheet's (InletCut, InletScrews)")
    hw, hh = InletFlange[0] / 2, InletFlange[1] / 2
    edge = min(vc - hh, PanelSpec(BackPanel)[3] - vc - hh, uc - hw - MainsSpan[0], MainsSpan[1] - uc - hw)
    if edge < EntryEdge - 1e-9:
        raise ValueError("the inlet's flange keeps %s to the panel's edges and the 110 VAC span's ends; %s wanted"
                         % (Mm(round(edge, 2)), Mm(EntryEdge)))
    _, w1, _, w3 = PanelWindow(BackPanel)
    near = [("the door cable gland's locknut", DoorGland[0], (w1 + w3) / 2, DoorGland[2] / 2),
            ("the PE stud's head", BackPeStud[0], BackPeStud[1], HeadM5 / 2)]
    near += [("a panel screw's head", u, v, HeadM5 / 2) for u, v in PanelScrews(BackPanel)]
    gaps = []
    for name, u, v, r in near:
        g = math.hypot(max(abs(u - uc) - hw, 0.0), max(abs(v - vc) - hh, 0.0)) - r
        if g < EntryEdge - 1e-9:
            raise ValueError("the inlet's flange comes %s from %s; %s wanted" % (Mm(round(g, 2)), name, Mm(EntryEdge)))
        gaps.append((g, name))
    plug = uc + InletLong / 2 - InletC14At - PlugAcross / 2 - (DoorGland[0] + DoorGland[2] / 2)
    if plug < EntryEdge - 1e-9:
        raise ValueError("the cord's plug comes %s from the door cable's gland; %s wanted" % (Mm(round(plug, 2)),
                                                                                          Mm(EntryEdge)))
    return InletRoom()["F0"], min(gaps), plug


def InletBodyToF0():
    """From F0's back face to the bare tabs' ends, along x."""
    return min(s[0] for _, s in InletSolids(False)) - DeckBoxes("lower")["F0"][2]


def InletBracketGap():
    """(gap, which) of the corner bracket leg or screw head nearest the inlet."""
    return min((g, n) for n, g in InletRoom().items() if n.startswith("corner bracket"))


def InletMeasure():
    """What to measure before the lower back panel is cut, or None once every gap behind the inlet is InletWarn or more."""
    out = []
    gap = InletRoom()["F0"]
    if gap < InletWarn:
        out.append("the F0 fuse holder and one flag connector fitted on a tab: by the drawings %s is left between them "
                   "(ESTIMATE; under %s fails)" % (Mm(math.floor(gap * 10) / 10), Mm(InletClear)))
    gap, _ = InletBracketGap()
    if gap < InletWarn:
        out.append("one real corner bracket: its width (%s assumed; %s at most, or the supply's cover meets it at four places), its leg (%s "
                   "assumed) and its hole's place (%s from the corner assumed): the inlet passes the back right one by %s"
                   % (Mm(BracketW), Mm(Frame), Mm(BracketLegT), Mm(BracketHoleIn),
                                                              Mm(math.floor(gap * 10) / 10)))
    return "measure " + "; and ".join(out) if out else None


def PanelGeom(name):
    """A panel on its (u, v) axes, in the form of PlateGeom(): (outline, holes [(u, v, dia)],
    slots [(u0, v0, u1, v1)], cut-outs [[(u, v)]])."""
    _, _, w, h, _, _ = PanelSpec(name)
    outline = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    wall, z0 = PanelWall[name]
    holes, slots, polys = [], [], []
    mounts = [(u, z - z0) for w, u, z in MountBrackets() if w == wall and name == MountPanelOf(w)]
    for u, v in PanelScrews(name):
        if any(abs(u - mu) < 1e-6 and abs(v - mv) < 1e-6 for mu, mv in mounts):
            slots.append((u - HoleM5 / 2, v - MountSlotL / 2, u + HoleM5 / 2, v + MountSlotL / 2))
        else:
            holes.append((u, v, HoleM5))
    if name == TopPanel:
        holes += [(x, y, LidAccess) for x, y in PostCentres]
        slots += TopVents()
    if name == BackPanel:
        holes.append(BackPeStud + (HoleM5,))
        mh, mp = MainsGeom()
        holes += mh
        polys += mp
    vName, vSlots = PsuVent()
    if vName == name:
        slots += vSlots
    slots += SideVents(name)
    if name == FanPanel:
        holes += FanGeom()
    if name == PsuVentPanel:
        holes += LowFanGeom()
    holes += [(u, v, GrommetHole) for p, u, v, _ in GrommetAt() if p == name]
    return outline, holes, slots, polys


def PanelChecks():
    """Raise unless each panel has its screw count; every vent slot lies in its window; each
    grommet ring lies in its panel's window (EntryEdge clear of the rails), each flange clears the
    panel's screw heads, and one ring is nested per grommet; the mains cut-outs
    and the PE stud lie in the back panel's 110 VAC window; the templates fit. Returns the number
    of grommets."""
    for name, _, _, _, _, n in EnclosurePanels():
        if len(PanelScrews(name)) != n:
            raise ValueError("%s: %d screws drawn, %d listed" % (name, len(PanelScrews(name)), n))
    w0, w1, w2, w3 = PanelWindow(TopPanel)
    for u0, v0, u1, v1 in TopVents():
        if u0 < w0 + VentInset or v0 < w1 or u1 > w2 - VentInset or v1 > w3:
            raise ValueError("top vent at u %s runs over the lid ring" % Mm(u0))
    for name, _, _, _ in AirIn:
        w0, w1, w2, w3 = PanelWindow(name)
        flanges = [(u, v) for p, u, v, _ in GrommetAt() if p == name]
        for u0, v0, u1, v1 in SideVents(name):
            if min(u0 - w0, v0 - w1, w2 - u1, w3 - v1) < VentInset - 1e-9:
                raise ValueError("%s: the air slot at u %s runs over the frame" % (name, Mm(u0)))
            for u, v in flanges:
                if math.hypot(max(u0 - u, u - u1, 0.0), max(v0 - v, v - v1, 0.0)) < GrommetFlange / 2 + EntryEdge:
                    raise ValueError("%s: the air slot at u %s meets a grommet's flange" % (name, Mm(u0)))
    PsuVentChecks()
    WallPartChecks()
    entries = GrommetAt()
    rings = sum(1 for parts in NestPlan().values() for p in parts if p[0] == RingName)
    if rings != len(entries):
        raise ValueError("%d grommet rings nested for %d entries" % (rings, len(entries)))
    for i, (panel, u, v, cables) in enumerate(entries):
        r = RingOD / 2 + EntryEdge - 1e-6
        w0, w1, w2, w3 = PanelWindow(panel)
        if u - r < w0 or v - r < w1 or u + r > w2 or v + r > w3:
            raise ValueError("%s: the grommet ring on %s runs over a rail" % (cables, panel))
        for su, sv in PanelScrews(panel):
            if math.hypot(su - u, sv - v) < (GrommetFlange + HeadM5) / 2 + EntryEdge:
                raise ValueError("%s: the grommet flange on %s meets a panel screw" % (cables, panel))
        for panel2, u2, v2, cables2 in entries[i + 1:]:
            if panel2 == panel and math.hypot(u2 - u, v2 - v) < RingOD + EntryEdge:
                raise ValueError("grommets for %s and %s on %s overlap" % (cables, cables2, panel))
    w0, w1, w2, w3 = PanelWindow(BackPanel)
    holes, polys = MainsGeom()
    for pts in polys + [[(u - d / 2, v - d / 2), (u + d / 2, v + d / 2)] for u, v, d in holes]:
        us, vs = [p[0] for p in pts], [p[1] for p in pts]
        if min(us) < max(w0, MainsSpan[0]) or max(us) > min(w2, MainsSpan[1]) or \
                min(vs) < w1 or max(vs) > w3:
            raise ValueError("a mains cut-out leaves the back panel's 110 VAC window")
    u, v = BackPeStud
    if not (max(w0, MainsSpan[0]) + HoleM5 / 2 <= u <= min(w2, MainsSpan[1]) - HoleM5 / 2
            and w1 + HoleM5 / 2 <= v <= w3 - HoleM5 / 2):
        raise ValueError("the back panel's PE stud is not in its 110 VAC window")
    gu, gv, r = DoorGland[0], (w1 + w3) / 2, DoorGland[2] / 2
    if gu - r < max(w0, MainsSpan[0]) or gu + r > min(w2, MainsSpan[1]) or gv - r < w1 or gv + r > w3 \
            or math.hypot(gu - u, gv - v) < r + HoleM5:
        raise ValueError("the door cable gland's locknut leaves the 110 VAC window or meets the PE stud")
    InletChecks()
    TemplateFits()
    return len(entries)


def PanelOpen():
    """The placeholders still open, each a cut that is not in the DXFs yet."""
    out = []
    if Psu.Assumed():
        out.append("NO PANEL IS CUT while tools/psu_board.py holds an ASSUMED size of the 24 V supply's board (%d of them): the "
                   "supply fans' places in the lower right panel and the room in the lower bay follow from them" % len(Psu.Assumed()))
    out.append("lower right side panel, before cutting: a supply fan in hand, its screw holes %s apart and its %s opening "
               "checked against it" % (Mm(LowFanPitch), Mm(LowFanHole)))
    out.append("upper right side panel, before cutting: the outlet fan and its guard in hand, its screw holes %s apart "
               "and its %s opening checked against them" % (Mm(FanPitch), Mm(FanHole)))
    out += ["%s: body cut-out and screw spacing" % k for k, cut in MainsCuts.items() if cut is None]
    return out + (["lower back panel, before cutting: " + InletMeasure()] if InletMeasure() else [])


def MountBrackets():
    """[(wall, u, z)]: the mount brackets, one at each lower post of a MountWalls face, centred on the post's
    screw line, each over the post's panel screw at box z MountScrewZ."""
    out = []
    for wall in MountWalls:
        span = BoxD if wall in ("left", "right") else BoxW
        out += [(wall, u, MountScrewZ) for u in (Frame / 2, span - Frame / 2)]
    return out


def LowerPanelOf(wall):
    """The lower panel on a wall."""
    return [n for n, (w, _) in PanelWall.items() if w == wall and IsLower(n)][0]


MountSpacerH = 16.0                # a mount spacer block: BracketW wide, this tall, centred on the screw (assumed)


def MountSpacerBoxes():
    """[(wall, u, (x0, y0, z0, x1, y1, z1))]: each mount bracket's spacer block in box coordinates, between the
    lower panel's outer face and the bracket's vertical leg, BracketW wide and MountSpacerH tall about the
    bracket's screw. Empty for a mount with no spacer."""
    out = []
    for wall, u, zs in MountBrackets():
        sp = MountSpacer(MountPlay[wall])
        if sp <= 0:
            continue
        if wall != "right":
            raise ValueError("MountSpacerBoxes() places spacers on the right wall only, not %s" % wall)
        face = BoxW + PanelT
        out.append((wall, u, (u - BracketW / 2, face, zs - MountSpacerH / 2, u + BracketW / 2, face + sp,
                              zs + MountSpacerH / 2)))
    return out


def MountPanelScrew(wall):
    """(thread, length, washers under the head) of the panel screw through a mount bracket on wall, as
    SizeScrew() picked it for the leg, the spacer and the lower panel (JointScrews)."""
    row = [r for r in JointScrews if r[0] == MountJoint(wall)][0]
    return row[1], row[2], len(row[3]) - 3


def MountWasherRule(wall):
    """[(washers under the head, least, most)]: with the panel screw MountPanelScrew() picked, how many DIN 125
    washers go under its head for a spacer plus panel thickness, as calipered, from least to most, so its tip
    still lands SlotLip + 3 pitches to SlotDepth - 0.5 past the post face. Each band is open at the top."""
    thread, L, _ = MountPanelScrew(wall)
    lo, hi = SlotLip + 3 * ThreadPitch[thread], SlotDepth - 0.5
    out = []
    for k in range(MaxHeadWashers + 2):
        a, b = L - BracketLegT - k * WasherM5 - hi, L - BracketLegT - k * WasherM5 - lo
        if b > 0:
            out.append((k, round(max(a, 0.0), 2), round(b, 2)))
    return sorted(out, key=lambda r: r[1])


def MountWasherText(wall):
    """The rule of MountWasherRule() in words, for the sheets and the BoM."""
    thread, L, _ = MountPanelScrew(wall)
    rows = MountWasherRule(wall)
    bands = ["%s to %s: %d" % (Exact(a), Exact(nxt[1] if nxt else b), k)
             for (k, a, b), nxt in zip(rows, rows[1:] + [None])]
    return ("caliper the spacer and the %s acrylic panel; with %s x %d, washers under the head by the two "
            "added: %s; outside %s to %s, ask the control box lead"
            % (MountPanelOf(wall).lower(), thread, L, "; ".join(bands), Exact(rows[0][1]), Exact(rows[-1][2])))


FootScrew = ("M5", None if FootStack is None else SizeScrew("M5", [FootStack, BasePlateT])[0])


def RingThread():
    """The thread of the plate screws into the ring T-nuts (JointScrews); both plates use the same."""
    threads = {r[1] for r in JointScrews if r[0] in ("base plate to bottom ring, from below",
                                                     "upper plate to mid ring")}
    if len(threads) != 1:
        raise ValueError("the two plates' ring screws differ: %s" % sorted(threads))
    return threads.pop()


def FootChecks():
    """Raise unless each foot is on a ring screw hole (BaseRingScrews()), whose plate screw its own screw replaces,
    and lies inside the frame's front and back faces and the side panels' planes, under its long bottom rail with
    its nut (a kit sliding T-nut, taken as RollInNutL long) clear of the rail's end and of every other plate
    screw's nut in that slot, off every other plate screw's head (SocketHead) under the plate and off the PE stud,
    and nothing on the lower deck stands over it, but the 24 V supply's cover, whose screws (M3, taken as M4) keep off it. Returns the least of those margins."""
    BaseRingScrews()
    r = FootD / 2
    least = None
    for x, y in FootCentres:
        margins = [x - r, BoxD - (x + r), x - Frame - RollInNutL / 2, BoxD - Frame - RollInNutL / 2 - x,
                   PanelT - (r - y), PanelT - (y + r - BoxW)]   # sideways, inside the side panels' planes
        for hx, hy in RingHoles():
            if math.hypot(hx - x, hy - y) < 1e-6:
                continue                  # the foot's own hole
            if abs(hy - y) < 1e-6:
                margins.append(abs(hx - x) - RollInNutL)
            margins.append(math.hypot(hx - x, hy - y) - r - SocketHead[RingThread()][0] / 2)
        px, py = PeStud["base"]
        margins.append(math.hypot(px - x, py - y) - r - HexNutAcross["M5"] / 2)
        for s in DeckSolids():
            if s["deck"] != "lower":
                continue
            x0, y0, x1, y1 = s["box"]
            if s["key"] == "PSU":              # the supply's cover may stand over a foot; its screws from below may not
                margins += [math.hypot(sx - x, sy - y) - r - SocketHead["M4"][0] / 2 for sx, sy, *_ in SupplyCover()["screws"]]
                continue
            margins.append(max(x0 - (x + r), (x - r) - x1, y0 - (y + r), (y - r) - y1))
        m = min(margins)
        if m < -1e-6:
            raise ValueError("the foot at (%s, %s) misses by %s: its edges, its nut in the rail, a plate screw, the PE "
                             "stud or a lower deck part" % (Mm(x), Mm(y), Mm(round(-m, 2))))
        least = m if least is None else min(least, m)
    return least


def MountScrewRow(wall):
    """The JointScrews row of the panel screw through a mount bracket on wall: head washers, the leg, the
    spacer washers and the lower panel."""
    spacer = MountSpacer(MountPlay[wall])
    t = BasePlateT if PanelSpec(MountPanelOf(wall))[4] == "aluminum" else PanelT
    stack = [BracketLegT, spacer, t]
    L, k = SizeScrew("M5", stack)
    return (MountJoint(wall), "M5", L, [WasherM5] * k + stack)


JointScrews += [MountScrewRow(w) for w in MountWalls] + [
    ("mount bracket to a gantry member", "M5", 8, [BracketLegT]),
    ("button head panel screw beside the mount member", "M5", 8, [PanelT])]


def ButtonScrews():
    """{(panel, u, v)}: the panel screws of a mount wall whose socket head (HeadM5H out) would meet that wall's
    mount member, standing or lifted LiftL (with LiftMargin), so they take ISO 7380 button heads; the mount
    brackets' own screws are left out. Raises if a button head would still meet the member."""
    out = set()
    for wall in MountWalls:
        mounts = {(round(u, 3), round(z, 3)) for w, u, z in MountBrackets() if w == wall}
        for mname, m0, m1 in MemberBands(wall):
            if MemberPlay(wall, mname) <= 0:
                continue
            for name, (w, z0) in PanelWall.items():
                if w != wall:
                    continue
                for u, v in PanelScrews(name):
                    if (round(u, 3), round(z0 + v, 3)) in mounts:
                        continue
                    b0, b1 = z0 + v - HeadM5 / 2, z0 + v + HeadM5 / 2
                    stand = b0 - FootSettle < m1 - 1e-6 and b1 > m0 + 1e-6
                    lifted = b1 <= m0 + 1e-6 and b1 + LiftL + LiftMargin > m0 + 1e-6
                    if not (stand or lifted):
                        continue
                    if HeadM5H <= MemberPlayLow(wall, mname) - MemberClear(mname) + 1e-9:
                        continue          # a socket head passes it
                    if ButtonM5H > MemberPlayLow(wall, mname) - MemberClear(mname) + 1e-9:
                        raise ValueError("a button head at u %s, z %s on the %s face still meets the %s member: "
                                         "%s inside its play at the low end, %s wanted"
                                         % (Mm(u), Mm(round(z0 + v, 2)), wall, mname,
                                            Mm(round(MemberPlayLow(wall, mname) - ButtonM5H, 2)),
                                            Mm(MemberClear(mname))))
                    out.add((name, round(u, 3), round(v, 3)))
    return out




def FaceProtrusions(wall):
    """[(what, u0, u1, z0, z1, depth)]: what stands proud of a wall face, in box z, and how far out of the
    lower panel's plane: the panel screw heads (socket, or button where ButtonScrews() puts one), the grommet
    flanges, the back panel's door cable gland, PE stud and mains cut-outs (with CutFlange), a panel thicker
    than the face's lower panel, and the mount brackets (named "mount bracket ..."). Depths that are not
    measured are taken large, so only the screw heads use the depth rule (MeetsMember())."""
    out = []
    plane = BasePlateT if PanelSpec(LowerPanelOf(wall))[4] == "aluminum" else PanelT
    buttons = ButtonScrews() if wall in MountWalls else set()
    far = 2 * Frame
    for name, (w, z0) in PanelWall.items():
        if w != wall:
            continue
        short = name.split(":")[0].lower()
        _, _, pw, ph, mat, _ = PanelSpec(name)
        if (BasePlateT if mat == "aluminum" else PanelT) > plane + 1e-6:
            out.append(("%s, proud of the lower panel's plane" % short, 0.0, pw, z0, z0 + ph,
                        (BasePlateT if mat == "aluminum" else PanelT) - plane))
        t = (BasePlateT if mat == "aluminum" else PanelT) - plane
        for u, v in PanelScrews(name):
            if (name, round(u, 3), round(v, 3)) in buttons:
                out.append(("%s button head screw at u %s" % (short, Mm(u)), u - ButtonM5D / 2, u + ButtonM5D / 2,
                            z0 + v - ButtonM5D / 2, z0 + v + ButtonM5D / 2, t + ButtonM5H))
            else:
                out.append(("%s screw at u %s" % (short, Mm(u)), u - HeadM5 / 2, u + HeadM5 / 2,
                            z0 + v - HeadM5 / 2, z0 + v + HeadM5 / 2, t + HeadM5H))
        if name == FanPanel:
            r = ButtonM4D / 2
            out += [("outlet fan screw at u %s" % Mm(u), u - r, u + r, z0 + v - r, z0 + v + r, t + ButtonM4H)
                    for u, v, _ in FanGeom()[1:]]
        if name == PsuVentPanel:
            r = ButtonM4D / 2
            out += [("supply fan screw at u %s" % Mm(u), u - r, u + r, z0 + v - r, z0 + v + r, t + ButtonM4H)
                    for u, v, _ in LowFanGeom()]
        for p, u, v, cables in GrommetAt():
            if p == name:
                r = GrommetFlange / 2
                out.append(("grommet flange (%s)" % cables, u - r, u + r, z0 + v - r, z0 + v + r, far))
        if name == BackPanel:
            _, w1, _, w3 = PanelWindow(BackPanel)
            r, gv = DoorGland[2] / 2, (w1 + w3) / 2
            out.append(("door cable gland", DoorGland[0] - r, DoorGland[0] + r, z0 + gv - r, z0 + gv + r, far))
            u, v = BackPeStud
            out.append(("PE stud", u - HeadM5 / 2, u + HeadM5 / 2, z0 + v - HeadM5 / 2, z0 + v + HeadM5 / 2, far))
            for cutName, cut in list(MainsCuts.items()) + [("Q0", Q0Cut)]:
                if cut is None:
                    continue
                (uc, vc), shape = cut[0], cut[1]
                hw, hh = (shape[1] / 2, shape[2] / 2) if shape[0] == "rect" else (shape[1] / 2, shape[1] / 2)
                out.append(("%s and its flange" % cutName, uc - hw - CutFlange[0], uc + hw + CutFlange[0],
                            z0 + vc - hh - CutFlange[1], z0 + vc + hh + CutFlange[1], far))
    for w, u, zs in MountBrackets():
        if w == wall:
            zm = zs - BracketHoleIn
            out.append(("mount bracket at u %s" % Mm(u), u - BracketW / 2, u + BracketW / 2, zm, zm + Frame, far))
    return out


def RectGap(a, b):
    """Least distance between two rectangles (u0, u1, z0, z1); 0 when they touch or overlap."""
    du = max(a[0] - b[1], b[0] - a[1], 0.0)
    dz = max(a[2] - b[3], b[2] - a[3], 0.0)
    return math.hypot(du, dz)


def MemberBands(wall):
    """[(member, z0, z1)]: the gantry members on a face, in box z (h - FootH), lowest first."""
    return sorted(((n, h - FootH, h - FootH + Frame) for w, n, h in GantryMembers if w == wall), key=lambda m: m[1])


def MemberRoom(wall, lift, step=0.05):
    """[(z0, z1)]: the ranges, to step, of a member's bottom face (box z, from the lower members' top faces to
    the box's top) where a Frame-tall member in the face's plane meets no protrusion of that face (the mount
    brackets left out, any head however deep) and stays LiftMargin over every protrusion under it once the
    box is lifted lift."""
    prot = [p for p in FaceProtrusions(wall) if not p[0].startswith("mount bracket")]
    lowerTop = Frame - FootH
    out = []
    for k in range(int(round((BoxH - Frame - lowerTop) / step)) + 1):
        lo = lowerTop + step * k
        clear = all(p[4] <= lo + 1e-6 or p[3] >= lo + Frame - 1e-6 for p in prot)
        if clear and all(p[4] + lift + LiftMargin <= lo + 1e-6 for p in prot if p[4] <= lo + 1e-6):
            if out and abs(lo - out[-1][1] - step) < 1e-6:
                out[-1] = (out[-1][0], lo)
            else:
                out.append((lo, lo))
    return out


def GantryChecks():
    """Raise unless the box stands in the gantry and lifts out; return what sheet 5 prints. Box z throughout.

    Standing: nothing proud of the front, back or right face meets a gantry member on that face (resting on
    a member's top face is allowed, as the brackets do); the members on a face do not run into each other;
    the 457 frame fits between the lower members with FrameGapMin to spare (the measured gap); the trimmed
    front and back panels' bottom edges stand PanelEdgeClear or more over the lower members. Each mount
    bracket lies on its post, off its panel's window, over a post screw, with its member's top face
    BracketHoleIn under that screw, clear of the gland, the PE stud and the grommets; its spacer follows
    MountSpacer().
    Lifting out: the box rises LiftL, which lies in StorageLiftWindow and lifts its feet LiftMargin over the
    lower members' top faces. Raised that far, with the brackets off, every protrusion stays LiftMargin under
    the next member above it on its face, and the box's top, with the top panel's screw heads, passes
    LiftMargin or more under the front middle member on the way out forward. The room under the back center
    member is reported, not required.
    Also returns the button heads' clearances inside the right members' plays, how far the two socket heads on
    a bracket overlap at BracketHoleIn (0 if they clear), and each mount's member top height, play, spacer and
    panel screw."""
    lift = LiftL
    boxTop = BoxH + PanelT + HeadM5H
    lowerTop = Frame - FootH                      # the lower members' top faces, box z
    out = {"lift": lift, "box top": boxTop}
    if not StorageLiftWindow[0] - 1e-9 <= lift <= StorageLiftWindow[1] + 1e-9:
        raise ValueError("lift %s is outside the storage lead's window %s to %s"
                         % (Mm(lift), Mm(StorageLiftWindow[0]), Mm(StorageLiftWindow[1])))
    if -FootH + lift - lowerTop < LiftMargin - 1e-9:
        raise ValueError("lifted %s, the feet clear the lower members by %s"
                         % (Mm(lift), Mm(round(-FootH + lift - lowerTop, 2))))
    for wall in ("front", "back", "right"):
        members = MemberBands(wall)
        for (na, a0, a1), (nb, b0, b1) in zip(members, members[1:]):
            if b0 < a1 - 1e-6:
                raise ValueError("the %s gantry members %s and %s overlap" % (wall, na, nb))
        prot = FaceProtrusions(wall)
        room = None
        for p in prot:
            what, z1 = p[0], p[4]
            for name, m0, m1 in members:
                if what.startswith("mount bracket") and abs(p[3] - m1) < 1e-6:
                    continue                      # it rests on that member, bolted; its slot takes the settling
                if MeetsMember(p, wall, name, m0, m1):
                    raise ValueError("%s on the %s face meets the %s member (z %s to %s)"
                                     % (what, wall, name, Mm(round(m0, 2)), Mm(round(m1, 2))))
            if what.startswith("mount bracket"):
                continue                          # off before the lift
            above = [(m0, nm) for nm, m0, _ in members if m0 >= z1 - 1e-6
                     and p[5] > MemberPlayLow(wall, nm) - ButtonClear + 1e-9]
            if above:
                m0, nm = min(above)
                r = m0 - (z1 + lift)
                if r < LiftMargin - 1e-9:
                    raise ValueError("lifted %s, %s on the %s face comes %s under the %s member at z %s"
                                     % (Mm(lift), what, wall, Mm(round(r, 2)), nm, Mm(round(m0, 2))))
                room = r if room is None else min(room, r)
        out["%s room" % wall] = room
    z = {(w, n): m0 for w in ("front", "back", "right") for n, m0, _ in MemberBands(w)}
    fwd = z[("front", "middle")] - (boxTop + lift)
    if fwd < LiftMargin - 1e-9:
        raise ValueError("sliding out forward, the box's top (z %s, raised %s) passes %s under the front "
                         "middle member" % (Mm(round(boxTop, 1)), Mm(round(lift, 1)), Mm(round(fwd, 1))))
    out["forward"] = fwd
    out["front middle least h"] = FootH + boxTop + lift + LiftMargin
    out["back exit"] = z[("back", "center")] - (boxTop + lift)
    # The lift that works: the feet clear the lower members' top faces, and the top passes under the front
    # middle member; LiftMargin is wanted at each end.
    out["lift band"] = (lowerTop + FootH, z[("front", "middle")] - boxTop)
    # ... and the lifts that keep LiftMargin at both ends: what the sheets give the operator.
    out["lift window"] = (out["lift band"][0] + LiftMargin, out["lift band"][1] - LiftMargin)
    if not out["lift window"][0] - 1e-9 <= lift <= out["lift window"][1] + 1e-9:
        raise ValueError("lift %s is outside %s to %s, the lifts that keep %s at the feet and under the front middle "
                         "member" % (Mm(lift), Mm(out["lift window"][0]), Mm(round(out["lift window"][1], 2)),
                                     Mm(LiftMargin)))
    for wall in ("front", "back", "right"):
        high = max(p[4] for p in FaceProtrusions(wall))
        if high > boxTop:
            raise ValueError("something on the %s face reaches z %s, over the box's top (%s), which the "
                             "forward pass is checked against" % (wall, Mm(round(high, 1)), Mm(round(boxTop, 1))))
    # Front to back: the frame and the feet between the lower members (both stand below their top faces), the
    # trimmed panels over them; a foot reaching past a frame face would count.
    FootChecks()
    xs = [x for x, _ in FootCentres]
    span = max(BoxD, max(xs) - min(xs) + FootD)
    gap = BoxD + min(LowerGapResidual) - span
    if gap < FrameGapMin - 1e-9:
        raise ValueError("between the lower members (%s + %s measured) the box needs %s front to back: the %s frame "
                         "and its %s feet; that leaves %s, under %s"
                         % (Mm(BoxD), Exact(min(LowerGapResidual)), Mm(round(span, 2)), Mm(BoxD), Mm(FootD),
                            Mm(round(gap, 2)), Mm(FrameGapMin)))
    out["frame gap"] = gap
    out["feet span"] = span
    edge = min(PanelWall[LowerPanelOf(w)][1] for w in ("front", "back")) - FootSettle - lowerTop
    if edge < PanelEdgeClear - 1e-9:
        raise ValueError("the trimmed front and back panels' bottom edges stand %s over the lower members with the "
                         "feet settled %s" % (Mm(round(edge, 2)), Mm(FootSettle)))
    out["panel edge"] = edge
    off = abs(BracketHoleIn - Frame / 2)
    if off > (SlotOpen - 5.0) / 2:
        raise ValueError("the mount bracket's member-side hole sits %s off the member's slot centre; an M5 "
                         "passes the %s slot opening only within %s" % (Mm(round(off, 2)), Mm(SlotOpen),
                                                                         Mm((SlotOpen - 5.0) / 2)))
    out["mid to top"] = z[("front", "top")] - z[("front", "middle")] - Frame
    out["mounts"] = {}
    for wall, u, zs in MountBrackets():
        name = MountPanelOf(wall)
        span = BoxD if wall in ("left", "right") else BoxW
        z0 = PanelWall[name][1]
        w0, _, w2, _ = PanelWindow(name)
        u0, u1 = u - BracketW / 2, u + BracketW / 2
        if not (u1 <= w0 or u0 >= w2) or u0 < 0.0 or u1 > span:
            raise ValueError("the %s mount bracket at u %s leaves its post" % (wall, Mm(u)))
        if not any(abs(su - u) < 1e-6 and abs(z0 + sv - zs) < 1e-6 for su, sv in PanelScrews(name)):
            raise ValueError("no panel screw through the %s mount bracket at u %s" % (wall, Mm(u)))
        if not any(abs(m1 - (zs - BracketHoleIn)) < 1e-6 for _, _, m1 in MemberBands(wall)):
            raise ValueError("no %s member's top face %s under the bracket's screw at u %s"
                             % (wall, Mm(BracketHoleIn), Mm(u)))
        if zs + MountSlotL / 2 > z0 + PanelSpec(name)[3] - PanelWeb + 1e-6 or zs - MountSlotL / 2 < z0 + PanelWeb - 1e-6:
            raise ValueError("the %s mount slot at u %s leaves under %s of panel beside it" % (wall, Mm(u), Mm(PanelWeb)))
        zm = zs - BracketHoleIn
        for what, a0, a1, b0, b1, _ in FaceProtrusions(wall):
            if what.startswith(("door cable gland", "PE stud", "grommet", "IEC", "Q0")) and \
                    RectGap((u0, u1, zm, zm + Frame), (a0, a1, b0, b1)) < EntryEdge:
                raise ValueError("the %s mount bracket at u %s meets the %s" % (wall, Mm(u), what))
        row = [r for r in JointScrews if r[0] == MountJoint(wall)][0]
        out["mounts"][wall] = {"member top h": zm + FootH, "play": MountPlay[wall],
                               "spacer": MountSpacer(MountPlay[wall]), "screw": "%s x %d" % (row[1], row[2]),
                               "head washers": len(row[3]) - 3, "brackets": 0}
    for wall, _, _ in MountBrackets():
        out["mounts"][wall]["brackets"] += 1
    # Where a member in a face's plane could stand with socket heads all round: the ranges of its bottom face
    # (box z) where no protrusion enters it and every protrusion under it keeps LiftMargin once lifted. The back
    # has none, which is why no back bracket is drawn; the right one's lie over the supply fans, which is why the
    # right member stands beside the mid ring with button heads round it (MeetsMember()).
    out["member bands"] = {w: MemberRoom(w, lift) for w in ("back", "right")}
    # The mount member set anywhere in RightMidTopTol, the box on its feet settled or not: the bracket hole (on the
    # member's top face plus BracketHoleIn) keeps SlotMargin of the panel's slot about the screw, the member's top
    # stays HeadGapMin under the screw's head, and nothing on the face meets the member.
    float_ = (MountSlotL - HoleM5) / 2
    out["slot left"], out["head gap"] = None, None
    for wall in MountWalls:
        _, m0, m1 = [m for m in MemberBands(wall) if m[0] == "middle"][0]
        prot = [p for p in FaceProtrusions(wall) if not p[0].startswith("mount bracket")]
        for d in RightMidTopTol:
            for settle in (0.0, FootSettle):
                off = abs(d + settle)
                left = float_ - off
                gap = (MountScrewZ - settle - HeadM5 / 2) - (m1 + d)
                if left < SlotMargin - 1e-9:
                    raise ValueError("the %s member set %s up, the box settled %s: the bracket hole is %s off the screw, "
                                     "%s of the slot left (%s wanted)" % (wall, Mm(d), Mm(settle), Mm(round(off, 2)),
                                                                          Mm(round(left, 2)), Mm(SlotMargin)))
                if gap < HeadGapMin - 1e-9:
                    raise ValueError("the %s member set %s up: its top comes %s under the bracket screw's head"
                                     % (wall, Mm(d), Mm(round(gap, 2))))
                for p in prot:
                    q = p[:3] + (p[3] - settle, p[4] - settle, p[5])
                    if MeetsMember(q, wall, "middle", m0 + d, m1 + d):
                        raise ValueError("%s on the %s face meets the middle member set %s up" % (p[0], wall, Mm(d)))
                out["slot left"] = left if out["slot left"] is None else min(out["slot left"], left)
                out["head gap"] = gap if out["head gap"] is None else min(out["head gap"], gap)
    # The button heads beside the mount member: how far inside its play they stand, at the play's nominal and at
    # its PROVISIONAL low end (MeetsMember() wants ButtonClear at the low end).
    nb = len(ButtonScrews())
    out["buttons"] = {"count": nb, "clear nominal": MountPlay["right"] - ButtonM5H,
                      "clear low": MemberPlayLow("right", "middle") - ButtonM5H,
                      "lower clear nominal": MemberPlay("right", "lower") - ButtonM5H,
                      "lower clear low": MemberPlayLow("right", "lower") - ButtonM5H} if nb else None
    # The panel-side head stands on the vertical leg, BracketHoleIn up from the corner; the member-side
    # head on the horizontal leg, BracketHoleIn out from the panel face. Each reaches BracketLegT +
    # HeadM5H off its leg's rail and HeadM5 / 2 either side of its hole, so they meet in the corner
    # unless BracketHoleIn - HeadM5 / 2 >= BracketLegT + HeadM5H.
    out["head overlap"] = max(0.0, BracketLegT + HeadM5H - (BracketHoleIn - HeadM5 / 2))
    return out


def MidTopText():
    """'h 122.13 to 123.63: at or up to 1.5 above, never below': the right middle member's set height."""
    lo, hi = RightMidTopH + RightMidTopTol[0], RightMidTopH + RightMidTopTol[1]
    return "h %s to %s: at or up to %s above, never below" % (Exact(round(lo, 2)), Exact(round(hi, 2)),
                                                              Fmt(RightMidTopTol[1] - RightMidTopTol[0]))


def ButtonText(g):
    """The button heads by the right members in words: how far inside each member's play they stand."""
    b = g["buttons"]
    return ("the %d ISO 7380 button heads by the right members stand %s inside the middle member's play (%s at its "
            "low end, %s wanted) and %s inside the lower member's (%s at its low end, %s wanted; the plays %s and %s "
            "are PROVISIONAL)" % (b["count"], Exact(round(b["clear nominal"], 2)), Exact(round(b["clear low"], 2)),
                                  Mm(ButtonClear), Exact(round(b["lower clear nominal"], 2)),
                                  Exact(round(b["lower clear low"], 2)), Mm(StaticClear),
                                  Mm(MemberPlay("right", "middle")), Exact(round(MemberPlay("right", "lower"), 2))))


def GantryOpen():
    """What the gantry mount still waits on: listed on sheet 5 and on the console."""
    g, out = GantryChecks(), []
    if g["head overlap"] > 0:
        out.append("mount bracket holes: at %s from the corner the two socket heads overlap %s in the corner, "
                   "as in every frame bracket; measure a bracket" % (Mm(BracketHoleIn), "%.2f" % g["head overlap"]))
    for wall, m in g["mounts"].items():
        out.append("%s middle member: the owner sets its top face to %s; the play from the %s panels to its "
                   "inner face, %s, is %s; the spacer (%s thick) and the panel screw (%s) follow the tape"
                   % (wall, MidTopText(), wall, Mm(round(m["play"], 2)), MountPlaySource,
                      Mm(m["spacer"]), m["screw"]))
    out.append("box feet: how far a foot settles under the box (FootSettle %s assumed): every standing check allows "
               "for it; measure a loaded foot" % Mm(FootSettle))
    if FootScrew[1] is None:
        out.append("box feet: caliper one foot from its steel washer to its bottom face (FootStack); it sets the length of "
                   "the %d foot screws into the long bottom rails' kit sliding T-nuts" % len(FootCentres))
    out.append(ButtonText(g) + "; tape both right members' inner faces at the box, and measure a loaded foot's "
               "settling (FootSettle %s assumed)" % Mm(FootSettle))
    return out


def BackPanelFeatures():
    """[(tag, u, v, dia, what)]: every hole of the aluminum lower back panel as PanelGeom() cuts it, named."""
    outline, holes, slots, polys = PanelGeom(BackPanel)
    if slots or len(polys) != len(MainsOpenings()):
        raise ValueError("the back panel template draws round holes and MainsOpenings() only; it has %d slots, %d "
                         "cut-outs" % (len(slots), len(polys)))
    _, w1, _, w3 = PanelWindow(BackPanel)
    names = {(round(u, 3), round(v, 3)): "M5 panel screw into a lower post" for u, v in PanelScrews(BackPanel)}
    names[(round(BackPeStud[0], 3), round(BackPeStud[1], 3))] = "PE stud (M5, bonded, bare metal both faces)"
    names[(round(DoorGland[0], 3), round((w1 + w3) / 2, 3))] = "door cable gland, M20 x 1.5"
    for name, cut in MainsCuts.items():
        if cut is not None:
            (uc, vc), _, screws = cut
            names.update({(round(uc + du, 3), round(vc + dv, 3)): "%s, M3 mounting screw" % name
                          for du, dv, _ in screws})
    for pnl, u, v, cables in GrommetAt():
        if pnl == BackPanel:
            names[(round(u, 3), round(v, 3))] = "grommet LB (%s)" % cables
    out = []
    for k, (u, v, d) in enumerate(sorted(holes, key=lambda h: (h[0], h[1]))):
        what = names.get((round(u, 3), round(v, 3)))
        if what is None:
            raise ValueError("back panel hole at (%s, %s) has no name" % (Fmt(u), Fmt(v)))
        out.append(("H%d" % (k + 1), u, v, d, what))
    return out


def BuildBackTemplate():
    """The aluminum lower back panel at 1:1 on ANSI B, to check the DXF against and to lay on the sheet: the
    outline, every hole with a centre mark and tag, the chart, and what is still open (the IEC inlet)."""
    W, H = ShopPage
    M, T = ShopMargin, ShopTextH
    sh = Sheet("RMR lower back panel template", size=ShopPage)
    sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#000" stroke-width=".7"/>'
           % (Fmt(M), Fmt(M), Fmt(W - 2 * M), Fmt(H - 2 * M)))
    _, _, pw, ph, _, _ = PanelSpec(BackPanel)
    sh.Text(M + 6, M + 10, "Lower back panel (aluminum): template, 1:1", size=5.0, weight="bold")
    sh.Text(M + 6, M + 16, "Print at 100 %% on 17 x 11 in and check the %s mm bar before using it. The DXF "
            "panel_lower_back_template.dxf governs." % Mm(100), size=T)
    v = View(sh, (W - pw) / 2, M + 30, pw, ph, 1.0)
    outline, holes, _, _ = PanelGeom(BackPanel)
    v.Poly(outline, fill="#fff", stroke=0.5)
    feats = BackPanelFeatures()
    for tag, u, vv, d, _ in feats:
        v.Hole(u, vv, d, stroke=0.3)
        r = min(d / 2 + 2.0, 6.0)
        sh.Wire([(v.X(u) - r, v.Y(vv)), (v.X(u) + r, v.Y(vv))], "sg")
        sh.Wire([(v.X(u), v.Y(vv) - r), (v.X(u), v.Y(vv) + r)], "sg")
        ty = v.Y(vv) - d / 2 - 1.2 if d > 10 else v.Y(vv) - d / 2 - 1.0
        cutScrew = any(c is not None and (u, vv) in [(c[0][0] + p, c[0][1] + q) for p, q, _ in c[2]]
                       for c in MainsCuts.values())    # a cut-out's screw holes take their tags above them
        mid = d > 10 or cutScrew
        sh.Text(v.X(u) + (0 if mid else d / 2 + 2.6), v.Y(vv) - 4.4 if cutScrew else ty if d > 10 else v.Y(vv) - 1.6, tag,
                size=2.5, anchor="middle" if mid else "start", weight="bold")
    cuts = []
    for k, (name, cut) in enumerate((n, c) for n, c in list(MainsCuts.items()) + [("Q0", Q0Cut)] if c is not None):
        (uc, vc), shape, _ = cut
        if shape[0] != "rect":
            continue
        tag = "C%d" % (len(cuts) + 1)
        v.RoundBox(uc, vc, *(tuple(shape[1:]) + (0.0,))[:3], stroke=0.4)
        sh.Text(v.X(uc), v.Y(vc) + 0.9, "%s  %s x %s" % (tag, Mm(shape[1]), Mm(shape[2])), size=2.5, anchor="middle",
                weight="bold")
        cuts.append((tag, uc, vc, shape, name))
    _, w1, _, w3 = PanelWindow(BackPanel)
    v.Box(MainsSpan[0], w1, MainsSpan[1], w3, fill="none", dashed=True, stroke=0.25)
    sh.Text(v.X(MainsSpan[0]) + 1.5, v.Y(w1) - 1.5, "110 VAC span (MainsSpan)", size=2.2)
    v.DimH(0, pw, 0, Mm(pw), below=True, off=6.0)
    v.DimV(0, ph, pw, Mm(round(ph, 2)), right=True, off=5.0)
    # scale check bar
    bx, by = M + 8, v.Y(0) + 16
    sh.Wire([(bx, by), (bx + 100, by)], "zl")
    for k in range(11):
        sh.Wire([(bx + 10 * k, by - (2.0 if k % 5 == 0 else 1.0)), (bx + 10 * k, by)], "sg")
    sh.Text(bx + 102, by + 1.0, "100 mm check bar", size=T)
    # chart
    y = by + 10
    cols = [M + 8, M + 26, M + 50, M + 74, M + 98]
    for x, head in zip(cols, ["Tag", "u", "v", "Dia", "What"]):
        sh.Text(x, y, head, size=T, weight="bold")
    y += 1.4
    sh.Wire([(M + 8, y), (W - M - 8, y)], "zl")
    for tag, u, vv, d, what in feats:
        y += 5.0
        for x, cell in zip(cols, [tag, "%.2f" % u, "%.2f" % vv, "%.1f" % d, what]):
            sh.Text(x, y, cell, size=T)
    for tag, uc, vc, shape, name in cuts:
        y += 5.0
        for x, cell in zip(cols, [tag, "%.2f" % uc, "%.2f" % vc, "cut", "%s: opening %s x %s +/-%s about its center, corners R %s"
                                  % (name, Mm(shape[1]), Mm(shape[2]), Mm(InletCutTol), Mm2(shape[3]))]):
            sh.Text(x, y, cell, size=T)
    open_ = [k for k, cut in MainsCuts.items() if cut is None]
    notes = [
        "1. 1/16 in (1.5875) 5052-H32, sheared from the aluminum sheet beside the base plate (sheet 4, aluminum 1): "
        "%s x %s. u from the box's left wall, v up from the bottom edge: this is the inner face; seen from behind "
        "the box, u = 0 is at the right." % (Mm(pw), Mm(round(ph, 4))),
        "2. The panel starts at box z %s, h %s over the bench on the feet, so its bottom edge clears the back lower "
        "member's top face by %s (ADR-0036). Below it the bottom ring's back rail is the wall."
        % (Mm(LowerTrim), Exact(round(LowerTrim + FootH, 3)), Exact(round(LowerTrim + FootH - Frame, 3))),
        "3. Hole sizes +0.2/-0. Deburr every hole. Leave both faces bare at the PE stud; the panel is bonded there.",
    ]
    if open_:
        notes.append("4. NOT FOR CUTTING YET: the %s cut-out is a placeholder until the owner's readings (MainsCuts, "
                     "#350). Drilling the holes above now is fine; the inlet opening follows in a later revision."
                     % ", ".join(open_))
    else:
        notes.append("4. C1 and its two %s%s holes take the mains inlet (%s, data sheet p. 3: %s x %s flange, outside; "
                     "screw spacing %s +/-%s). Nibble inside the line and file to it, corners too, then try the inlet. Two M3 countersunk screws with nuts, 0.5 Nm at most. "
                     "Its breaker end goes toward the right wall (u high), its C14 socket toward the gland."
                     % (Dia, Mm(MainsCuts[InletName][2][0][2]), InletPart[0], Mm(InletFlange[0]), Mm(InletFlange[1]),
                        Mm(MainsCuts[InletName][2][1][0] * 2), Mm(InletCutTol)))
        if InletMeasure():
            notes.append("5. BEFORE CUTTING, " + InletMeasure() + ".")
    y += 9.0
    for n in notes:
        for piece in textwrap.wrap(n, 150):
            sh.Text(M + 8, y, piece, size=T)
            y += 4.2
        y += 1.0
    if y > H - M - 4:
        raise ValueError("the back panel template's notes run off the sheet (y %s)" % Fmt(y))
    return sh


def NestXform(name, x, y, w, h):
    """Map a panel's (u, v) to its place on a nest sheet; a part laid across turns 90 degrees
    counter-clockwise."""
    _, _, pw, ph, _, _ = PanelSpec(name)
    if abs(w - pw) < 1e-6 and abs(h - ph) < 1e-6:
        return lambda u, v: (x + u, y + v)
    if abs(w - ph) < 1e-6 and abs(h - pw) < 1e-6:
        return lambda u, v: (x + ph - v, y + u)
    raise ValueError("%s placed as %s x %s" % (name, Mm(w), Mm(h)))


def PanelContours(name, xf):
    """DxfDoc() contours of one panel through xf: every inner cut first, then the outline."""
    outline, holes, slots, polys = PanelGeom(name)
    out = [("circle",) + xf(u, v) + (d,) for u, v, d in holes]
    out += [("poly", [xf(u, v) + (b,) for u, v, b in ObroundPts(*s)]) for s in slots]
    if polys:                         # only the back panel has cut-outs: cut their corners as arcs
        out += [("poly", [xf(u, v) + (b,) for u, v, b in p]) for p in MainsOpenings()]
    out.append(("poly", [xf(u, v) + (0.0,) for u, v in outline]))
    return out


def RingContours(x, y):
    """A grommet ring in its RingOD square at (x, y): the bore, then the outline as two half-circle
    arcs, so it reads back as a part."""
    c, r = (x + RingOD / 2, y + RingOD / 2), RingOD / 2
    return [("circle", c[0], c[1], GrommetSleeve - RingGrip),
            ("poly", [(c[0] - r, c[1], 1.0), (c[0] + r, c[1], 1.0)])]


def PanelDxfFiles():
    """{file name: DXF}: one file per acrylic nest sheet, each part where NestPlan() puts it, origin
    at the sheet's corner; and the aluminum back panel alone, origin at its (u, v) corner, as the
    template it is drilled and nibbled through."""
    out = {}
    for sheet, parts in NestPlan().items():
        if sheet.startswith("acrylic"):
            contours = []
            for name, x, y, w, h in parts:
                if name == RingName:
                    contours += RingContours(x, y)
                else:
                    contours += PanelContours(name, NestXform(name, x, y, w, h))
            out["panels_%s.dxf" % sheet.replace(" ", "_")] = DxfDoc((SheetW, SheetH), contours)
    _, _, w, h, _, _ = PanelSpec(BackPanel)
    out["panel_lower_back_template.dxf"] = DxfDoc((w, h), PanelContours(BackPanel, lambda u, v: (u, v)))
    return out


def TemplateFits():
    """The spare acrylic sheet carries both templates: the upper plate along the 24 in side and the
    back panel turned beside it. Raises if they do not fit the sheet and the laser bed."""
    g = NestGap
    w, h = g + BoxD + g + PanelSpec(BackPanel)[3] + g, g + BoxW + g
    if w > min(SheetW, LaserBed[0]) or h > min(SheetH, LaserBed[1]):
        raise ValueError("the two templates do not fit one sheet")


# Read-back. CheckWebs() parses a DXF as written, not the geometry that made it, and measures
# every web. A circle or an obround is a stadium (every point within r of a segment); an outline or
# a cut-out is a polygon, its arcs split into chords whose sag is added to the margin.

def ReadDxf(text):
    """(extent, contours) of an R12 DXF as DxfDoc() writes it: [("circle", x, y, r)] and
    [("poly", [(x, y, bulge)])]."""
    lines = text.split("\n")
    pairs = [(lines[i].strip(), lines[i + 1].strip()) for i in range(0, len(lines) - 1, 2)]
    k = pairs.index(("9", "$EXTMAX"))
    extent = (float(pairs[k + 1][1]), float(pairs[k + 2][1]))
    i, out, cur = pairs.index(("2", "ENTITIES")) + 1, [], None
    while i < len(pairs):
        code, val = pairs[i]
        i += 1
        if code != "0":
            continue
        if val in ("CIRCLE", "VERTEX"):
            g = {}
            while pairs[i][0] != "0":
                g[pairs[i][0]] = float(pairs[i][1]) if pairs[i][0] in ("10", "20", "40", "42") else 0.0
                i += 1
            if val == "CIRCLE":
                out.append(("circle", g["10"], g["20"], g["40"]))
            else:
                cur.append((g["10"], g["20"], g.get("42", 0.0)))
        elif val == "POLYLINE":
            cur = []
        elif val == "SEQEND":
            out.append(("poly", cur))
        elif val == "ENDSEC":
            break
    return extent, out


def DxfShape(c):
    """("st", a, b, r, 0) for a circle or an obround, ("pg", pts, None, 0, sag) for any other
    closed polyline."""
    if c[0] == "circle":
        return ("st", (c[1], c[2]), (c[1], c[2]), c[3], 0.0)
    pts = c[1]
    if len(pts) == 4 and [round(b, 6) for _, _, b in pts] == [0.0, 1.0, 0.0, 1.0]:
        (x0, y0, _), (x1, y1, _), (x2, y2, _), (x3, y3, _) = pts
        return ("st", ((x3 + x0) / 2, (y3 + y0) / 2), ((x1 + x2) / 2, (y1 + y2) / 2),
                math.hypot(x2 - x1, y2 - y1) / 2, 0.0)
    poly, sag = [], 0.0
    for k, (x, y, b) in enumerate(pts):
        poly.append((x, y))
        if b:
            nx, ny, _ = pts[(k + 1) % len(pts)]
            half = math.hypot(nx - x, ny - y) / 2
            theta = 4 * math.atan(b)
            r = half * (b * b + 1) / (2 * abs(b))
            off = (r - abs(b) * half) * (1 if b > 0 else -1)
            ux, uy = (nx - x) / (2 * half), (ny - y) / (2 * half)
            cx, cy = (x + nx) / 2 - uy * off, (y + ny) / 2 + ux * off
            a0, n = math.atan2(y - cy, x - cx), max(8, int(abs(theta) / 0.05))
            poly += [(cx + r * math.cos(a0 + theta * j / n), cy + r * math.sin(a0 + theta * j / n))
                     for j in range(1, n)]
            sag = max(sag, r * (1 - math.cos(theta / (2 * n))))
    return ("pg", poly, None, 0.0, sag)


def PtSeg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = 0.0 if n == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def SegSeg(p, q, a, b):
    """Least distance between segments pq and ab; 0 when they cross."""
    def Turn(o, s, t):
        return (s[0] - o[0]) * (t[1] - o[1]) - (s[1] - o[1]) * (t[0] - o[0])
    d1, d2, d3, d4 = Turn(a, b, p), Turn(a, b, q), Turn(p, q, a), Turn(p, q, b)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(PtSeg(p, a, b), PtSeg(q, a, b), PtSeg(a, p, q), PtSeg(b, p, q))


def Edges(s):
    if s[0] == "st":
        return [(s[1], s[2])]
    return list(zip(s[1], s[1][1:] + s[1][:1]))


def ShapeGap(s, t):
    """Material between two shapes, measured edge to edge."""
    d = min(SegSeg(p, q, a, b) for p, q in Edges(s) for a, b in Edges(t))
    return d - s[3] - t[3] - s[4] - t[4]


def Inside(pt, s):
    """pt inside shape s."""
    if s[0] == "st":
        return PtSeg(pt, s[1], s[2]) < s[3]
    x, y, inside = pt[0], pt[1], False
    for (x1, y1), (x2, y2) in Edges(s):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def CheckWebs(text):
    """Read a panel DXF back: every part inside the extent and the laser bed, every cut inside one
    part, no cut inside another, and every web (cut to edge, cut to cut, part to part) at least
    PanelWeb. Returns (least web, where); raises otherwise."""
    extent, contours = ReadDxf(text)
    shapes = [DxfShape(c) for c in contours]
    pgs = [s for s in shapes if s[0] == "pg"]
    outlines = [s for s in pgs if not any(t is not s and Inside(s[1][0], t) for t in pgs)]
    for o in outlines:
        for x, y in o[1]:
            if not (-1e-6 <= x <= min(extent[0], LaserBed[0]) + 1e-6
                    and -1e-6 <= y <= min(extent[1], LaserBed[1]) + 1e-6):
                raise ValueError("a part runs off the sheet or the laser bed at (%.1f, %.1f)" % (x, y))
    cuts = {id(o): [] for o in outlines}
    for s in shapes:
        if any(s is o for o in outlines):
            continue
        ref = s[1] if s[0] == "st" else s[1][0]
        home = [o for o in outlines if Inside(ref, o)]
        if len(home) != 1:
            raise ValueError("cut at (%.1f, %.1f) is not inside one part" % ref)
        cuts[id(home[0])].append(s)
    least = [float("inf"), ""]

    def Web(d, s, what):
        if d < least[0]:
            ref = s[1] if s[0] == "st" else s[1][0]
            least[:] = [d, "%s at (%.1f, %.1f)" % (what, ref[0], ref[1])]

    for o in outlines:
        mine = cuts[id(o)]
        for i, s in enumerate(mine):
            Web(ShapeGap(s, o), s, "cut to edge")
            for t in mine[i + 1:]:
                for a, b in ((s, t), (t, s)):
                    if Inside(a[1] if a[0] == "st" else a[1][0], b):
                        raise ValueError("a cut lies inside another")
                Web(ShapeGap(s, t), s, "cut to cut")
    for i, o in enumerate(outlines):
        for p in outlines[i + 1:]:
            Web(ShapeGap(o, p), o, "part to part")
    if least[0] < PanelWeb - 1e-9:
        raise ValueError("web %.2f mm, under %s: %s" % (least[0], Mm(PanelWeb), least[1]))
    return least[0], least[1]


# PE bonding. Anodize insulates (and the cut ends of a rail meet anodized faces), so every rail
# is its own metal part. Each one gets a tapped M5 hole through its slot floor into the core and
# its own 12 AWG home run to a ground bar of its module: unbolting one part never opens another's
# bond, and each bond can be measured alone. Two of them may share a bar's terminal (BarLandings), so
# loosening that terminal opens both: measure both again.
BarTerminals = 15                  # Siemens EC2GB152: the shield bar and the gantry's bar
JumperM = 0.5                      # average run: Manhattan from the part to its bar plus 150 mm,
                                   # with each module's bar(s) at its plate's PE stud (until issue #546)


def BondPoints():
    """(module, part, count, landing) for every separate metal part of the box."""
    rails = {d: sum(1 for s in DeckSolids() if s["kind"] == "rail" and s["deck"] == d) for d in ("lower", "upper")}
    return [("lower", "lower post", 4, "tapped bond hole, ring lug"),
            ("lower", "bottom ring rail", 4, "tapped bond hole, ring lug"),
            ("lower", "DIN rail: fuses, 24 V, 110 V, servo and 5 V PSU, sensor hub", rails["lower"], "its PE terminal"),
            ("lower", "aluminum lower back panel", 1, "M5 stud, ring lug"),
            ("lower", "PE bar on rail 1 (inlet PE, PSU FG)", 1, "bar to bar"),
            ("lower", "link to the upper module", 1, "unclamp to lift the module"),
            ("upper", "mid ring rail", 4, "tapped bond hole, ring lug"),
            ("upper", "upper post", 4, "tapped bond hole, ring lug"),
            ("upper", "lid ring rail", 4, "tapped bond hole, ring lug"),
            ("upper", "DIN rail: field, logic, SSRs, drivers", rails["upper"], "its PE terminal"),
            ("upper", "TB6600 case", len(DriveAxes), "ring lug and tooth washer under an ear screw"),
            ("upper", "motor shield bar", 1, "ring lug"),
            ("upper", "link to the lower module", 1, "unclamp to lift the module"),
            ("upper", "trunk to the gantry bar", 1, "leaves with the motor cables")]


def BondSummary():
    """{module: (jumpers, ground bars)} and the total jumper count."""
    out = {}
    for module, _, n, _ in BondPoints():
        out[module] = out.get(module, 0) + n
    out = {m: (n, len(BarsOn("base" if m == "lower" else "upper"))) for m, n in out.items()}
    return out, sum(n for n, _ in out.values())


# The rails' bond joint (control box lead, 2026-12-11, issue #527): drill the M5 tap drill and tap M5 straight through
# both walls of the rail's core, from one slot to the opposite one, then BondScrew through a tooth washer and a ring
# lug on the rail's face. One wall alone holds 1.75 threads round the 5.0 bore; NEC 250.8(A)(5) wants two or a nut.
BondScrew = ("M5", 16)
BondLugT = 1.0                     # a 12 AWG ring lug's tongue, assumed: caliper it (BondFit() gives the most it may be)
BondThreadsMin = 2.0
BondLugR = 6.0                     # the lug's ring and the screw head round the screw's axis, assumed
BondHeadOut = ToothWasherT + BondLugT + HeadM5H   # how far the joint stands off the rail's face
BracketLegL = 20.0                 # the kit's corner bracket along a rail (TOCLUX lists 17 x 20 mm)


def BondFit():
    """{"wall", "threads", "tip", "far", "lug max"}: the bond screw's hold in the rail's core. Raises unless its tip
    passes the far wall and it engages BondThreadsMin threads in the two walls together."""
    thread, L = BondScrew
    far = (Frame + RailCore) / 2              # the far wall's outer side, from the face the lug lies on
    tip = L - BondLugT - ToothWasherT
    wall = (RailCore - BoreD) / 2
    threads = 2 * wall / ThreadPitch[thread]
    if tip < far - 1e-9:
        raise ValueError("the bond screw %s ends %.2f past the rail's face, short of the core's far wall at %.2f"
                         % (ScrewName(BondScrew), tip, far))
    if threads < BondThreadsMin:
        raise ValueError("the bond screw engages %.2f threads, under %s" % (threads, Mm(BondThreadsMin)))
    return {"wall": wall, "threads": threads, "tip": tip, "far": far, "lug max": L - ToothWasherT - far}


def BondObstacles():
    """[(name, (x0, y0, z0, x1, y1, z1))]: what a bond joint on the frame must clear, in box coordinates: the plates,
    the panels, the frame's own members, the corner brackets, each deck's parts, the grommets with their cables over
    the rails, and the 110 VAC stretch of the lower back wall, which holds the inlet."""
    F, D, W_, big = Frame, BoxD, BoxW, 50.0
    out = [("the base plate", (0, 0, 0, D, W_, LoDeck)), ("the upper plate", (0, 0, UpPlate0, D, W_, UpDeck)),
           ("the left panels", (0, -big, 0, D, 0, BoxH)), ("the right panels", (0, W_, 0, D, W_ + big, BoxH)),
           ("the front panels", (-big, 0, 0, 0, W_, BoxH)), ("the back panels", (D, 0, 0, D + big, W_, BoxH)),
           ("the top panel", (0, 0, BoxH, D, W_, BoxH + big))]
    for x, y in PostCentres:
        for z0, z1, nm in ((LoDeck, MidF0, "a lower post"), (UpDeck, TopIn, "an upper post")):
            out.append((nm, (x - F / 2, y - F / 2, z0, x + F / 2, y + F / 2, z1)))
    for z0, nm in ((LoDeck, "the bottom ring"), (MidF0, "the mid ring"), (TopIn, "the lid ring")):
        out += [(nm, b) for b in ((0, 0, z0, D, F, z0 + F), (0, W_ - F, z0, D, W_, z0 + F),
                                  (0, F, z0, F, W_ - F, z0 + F), (D - F, F, z0, D, W_ - F, z0 + F))]
    L, h = BracketLegL, BracketW / 2
    for x, y in PostCentres:
        dx, dy = (1 if x < D / 2 else -1), (1 if y < W_ / 2 else -1)
        xi, yi = x + dx * F / 2, y + dy * F / 2
        for z, up in ((LoDeck + F, 1), (MidF0, -1), (UpDeck, 1)):
            z0, z1 = sorted((z, z + up * L))
            out.append(("a corner bracket", (min(xi, xi + dx * L), y - h, z0, max(xi, xi + dx * L), y + h, z1)))
            out.append(("a corner bracket", (x - h, min(yi, yi + dy * L), z0, x + h, max(yi, yi + dy * L), z1)))
        for z in (MidF0 + F / 2, TopIn + F / 2):
            out.append(("a corner bracket", (min(xi, xi + dx * L), min(yi, yi + dy * L), z - h,
                                             max(xi, xi + dx * L), max(yi, yi + dy * L), z + h)))
    for s in DeckSolids():
        x0, y0, x1, y1 = s["box"]
        z = LoDeck if s["deck"] == "lower" else UpDeck
        out.append((s["label"] or s["key"] or s["kind"], (x0, y0, z, x1, y1, z + s["top"])))
    for panel, u, v, _ in GrommetAt():
        wall, z0 = PanelWall[panel]
        r, z = RingOD / 2, z0 + v
        out.append(("a grommet's cables", {"left": (u - r, 0, z - r, u + r, F, z + r),
                                           "right": (u - r, W_ - F, z - r, u + r, W_, z + r),
                                           "front": (0, u - r, z - r, F, u + r, z + r),
                                           "back": (D - F, u - r, z - r, D, u + r, z + r)}[wall]))
    out.append(("the 110 VAC stretch of the back wall", (D - F, MainsSpan[0], LoDeck + F, D, MainsSpan[1], MidF0)))
    return out + WallParts()


def BondHoles():
    """[(part, (x, y, z), (dx, dy, dz))]: each rail's bond screw, the point where its axis meets the rail's face and the
    way its head points. Posts: on the face that looks along the side wall, half way between the brackets on a lower
    post and at mid-length of an upper one. Ring rails: on the bottom ring's top face and the underside of the mid and
    lid rings, half way between two plate screws' holes, the pair nearest mid-length whose joint clears every
    BondObstacles() entry on all three rings."""
    F = Frame
    fixed = BondObstacles()

    def Head(p, d):
        lo = [p[k] + (min(0.0, d[k] * BondHeadOut) if d[k] else -BondLugR) for k in range(3)]
        hi = [p[k] + (max(0.0, d[k] * BondHeadOut) if d[k] else BondLugR) for k in range(3)]
        return lo, hi

    def Hit(p, d):
        lo, hi = Head(p, d)
        return [n for n, b in fixed if all(lo[k] < b[k + 3] - 1e-6 and b[k] < hi[k] - 1e-6 for k in range(3))]

    out = []
    for x, y in PostCentres:
        dx = 1 if x < BoxD / 2 else -1
        out.append(("lower post", (x + dx * F / 2, y, (LoDeck + F + MidF0) / 2), (dx, 0, 0)))
        out.append(("upper post", (x + dx * F / 2, y, (UpDeck + TopIn) / 2), (dx, 0, 0)))
    rings = (("bottom ring rail", LoDeck + F, 1), ("mid ring rail", MidF0, -1), ("lid ring rail", TopIn, -1))
    ys = sorted(y for x, y in RingHoles() if abs(x - F / 2) < 1e-6)
    for along, fix in (("x", F / 2), ("x", BoxW - F / 2), ("y", F / 2), ("y", BoxD - F / 2)):
        row, mid = (LongRingXs(), BoxD / 2) if along == "x" else (ys, BoxW / 2)
        for q in sorted(((a + b) / 2 for a, b in zip(row, row[1:])), key=lambda v: (round(abs(v - mid), 3), v)):
            trio = [(nm, (q, fix, z) if along == "x" else (fix, q, z), (0, 0, dz)) for nm, z, dz in rings]
            if not any(Hit(p, d) for _, p, d in trio):
                out += trio
                break
        else:
            raise ValueError("no place for the bond screws along %s at %s" % (along, Mm(fix)))
    for nm, p, d in out:
        if Hit(p, d):
            raise ValueError("the bond screw of the %s at %s meets %s" % (nm, tuple(Mm(v) for v in p), Hit(p, d)[0]))
    want = {part.replace(" rail", ""): n for _, part, n, land in BondPoints() if land.startswith("tapped")}
    got = {}
    for nm, _, _ in out:
        got[nm.replace(" rail", "")] = got.get(nm.replace(" rail", ""), 0) + 1
    if got != want:
        raise ValueError("BondHoles() places %s, BondPoints() counts %s" % (got, want))
    return out


def BondChecks():
    """Run BondFit() and BondHoles(), and raise unless each bond hole, the M5 across the core, keeps BondHoleWeb of metal
    or air to what else enters that rail: in a post the stud, its socket and the lid screw's tap; in a long mid or lid
    rail its HolePost cross holes; and, in the opposite slot that the tip just reaches, the plates', the feet's and the
    panels' screws with their T-nuts. Returns the least of those margins."""
    BondFit()
    r, nut = float(BondScrew[0][1:]) / 2, RollInNutL / 2
    margins = []
    for nm, (x, y, z), d in BondHoles():
        if nm == "lower post":
            margins.append((MidF0 - StudLow - (z + r), "stud"))
        elif nm == "upper post":
            margins.append((z - r - (UpDeck + math.ceil(StudSock) + 2), "socket"))
            margins.append((BoxH - LidScrew[1] - (z + r), "lid screw"))
        if "post" in nm:
            wall = "front" if d[0] > 0 else "back"     # the opposite slot opens on that outer face
            for panel, (w, z0) in PanelWall.items():
                if w == wall:
                    margins += [(abs(z0 + v - z) - nut - r, "panel screw") for u, v in PanelScrews(panel)
                                if abs(u - y) < 1e-6]
            continue
        screws = PanelScrews(TopPanel) if nm == "lid ring rail" else RingHoles()
        margins += [(math.hypot(a - x, b - y) - nut - r, "plate or top panel screw") for a, b in screws]
        if nm != "bottom ring rail":
            margins += [(math.hypot(a - x, b - y) - HolePost / 2 - r, "cross hole") for a, b in PostCentres]
    least, what = min(margins)
    if least < BondHoleWeb:
        raise ValueError("a bond hole comes within %.2f of a %s; %s wanted" % (least, what, Mm(BondHoleWeb)))
    return least


BondHoleWeb = 5.0                  # least distance from a bond hole to anything else in that rail


def BondPlaces():
    """{part: distance from a named end of the cut piece}: where the shop drills each bond hole. "lower post": from its
    tapped top; "upper post": from either end; "bottom long", "ring long" and "short": from the nearer end."""
    BondChecks()
    out = {}

    def Put(key, v):
        if abs(out.setdefault(key, v) - v) > 1e-6:
            raise ValueError("the bond holes of the %s pieces differ: %s and %s" % (key, Mm(out[key]), Mm(v)))
    for nm, (x, y, z), d in BondHoles():
        if nm == "lower post":
            Put(nm, MidF0 - z)
        elif nm == "upper post":
            Put(nm, z - UpDeck)
        elif min(y, BoxW - y) <= Frame / 2 + 1e-6:      # a long rail
            if nm == "bottom ring rail":
                Put("bottom long", min(x, BoxD - x) - Frame)
            else:
                Put("ring long", min(x, BoxD - x))
        else:
            Put("short", min(y, BoxW - y) - Frame)
    return out


def BondEndText():
    """Which end of each ring rail its bond hole goes toward, in words, for the assembler: the holes are off mid-length
    (BondHoles()), and a rail turned end for end puts the joint against a grommet's cables."""
    at = {}
    for nm, (x, y, z), d in BondHoles():
        if "post" in nm:
            continue
        if min(y, BoxW - y) <= Frame / 2 + 1e-6:
            at.setdefault("long", set()).add("front" if x < BoxD / 2 else "back")
        else:
            at.setdefault("front short" if x < BoxD / 2 else "back short", set()).add("left" if y < BoxW / 2 else "right")
    if any(len(v) != 1 for v in at.values()):
        raise ValueError("the rings' bond holes do not line up: %s" % at)
    return "long rails' toward the %s, front short rails' toward the %s, back short rails' toward the %s" % tuple(
        next(iter(at[k])) for k in ("long", "front short", "back short"))


class View:
    """Orthographic view: real (a, b) mm to paper mm. a runs right, b runs up; with down, b runs
    down. A deck plan seen from above with the front at the left takes down: the generator's x and y
    are a left-handed set, so with y running up the left wall would land at the bottom and the plan
    would read as seen from below. Bottom is the real b of the view's lower edge on paper; b0 moves it
    from 0 (a view with b up only)."""

    def __init__(self, sh, x0, y0, aSpan, bSpan, scale, down=False, b0=0.0):
        self.Sh, self.X0, self.Y0, self.ASpan, self.BSpan, self.S = sh, x0, y0, aSpan, bSpan, scale
        self.Down = down
        self.B0 = 0.0 if down else b0
        self.Bottom = bSpan if down else b0

    def X(self, a):
        return self.X0 + a / self.S

    def Y(self, b):
        return self.Y0 + (b if self.Down else self.BSpan - (b - self.B0)) / self.S

    def Top(self, b0, b1):
        """Paper y of the upper edge of the band from b0 to b1."""
        return min(self.Y(b0), self.Y(b1))

    def Box(self, a0, b0, a1, b1, fill="#fff", dashed=False, stroke=0.25, lines=(), size=1.4,
            bold=True, rot=0):
        sh = self.Sh
        x, y = self.X(a0), self.Top(b0, b1)
        w, h = (a1 - a0) / self.S, (b1 - b0) / self.S
        dash = ' stroke-dasharray="1.2 .7"' if dashed else ""
        sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="#000" stroke-width="%s"%s/>'
               % (Fmt(x), Fmt(y), Fmt(w), Fmt(h), fill, Fmt(stroke), dash))
        if lines:
            cx, cy = x + w / 2, y + h / 2
            lead = size * 1.18
            if rot:
                for i, s2 in enumerate(lines):
                    off = (i - (len(lines) - 1) / 2) * lead
                    sh.Text(cx + off + size * 0.35, cy, s2, size=size, anchor="middle", rot=rot,
                            weight="bold" if (bold and i == 0) else "normal")
            else:
                for i, s2 in enumerate(lines):
                    off = (i - (len(lines) - 1) / 2) * lead
                    sh.Text(cx, cy + off + size * 0.35, s2, size=size, anchor="middle",
                            weight="bold" if (bold and i == 0) else "normal")

    def Poly(self, pts, fill="#fff", stroke=0.3, dashed=False):
        """Closed polygon; a path, so the fill goes in style (the sheet CSS sets path fill none)."""
        dash = ' stroke-dasharray="1.2 .7"' if dashed else ""
        d = "M" + " L".join("%s %s" % (Fmt(self.X(a)), Fmt(self.Y(b))) for a, b in pts) + " Z"
        self.Sh.Add('<path d="%s" style="fill:%s" stroke="#000" stroke-width="%s"%s/>'
                    % (d, fill, Fmt(stroke), dash))

    def Hole(self, a, b, dia, fill="#fff", stroke=0.18):
        self.Sh.Add('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="#000" stroke-width="%s"/>'
                    % (Fmt(self.X(a)), Fmt(self.Y(b)), Fmt(dia / 2 / self.S), fill, Fmt(stroke)))

    def Obround(self, a0, b0, a1, b1, fill="#fff", stroke=0.25):
        """Slot with full-round ends, along a or along b, from the DXF's own vertices. They run
        counter-clockwise, which a view with b down draws clockwise, so its arcs sweep the other way."""
        rp = Fmt(min(a1 - a0, b1 - b0) / 2 / self.S)
        p = [(Fmt(self.X(a)), Fmt(self.Y(b))) for a, b, _ in ObroundPts(a0, b0, a1, b1)]
        sw = (1 if self.Down else 0,)
        d = ("M%s %s L%s %s A%s %s 0 0 %s %s %s L%s %s A%s %s 0 0 %s %s %s Z"
             % (p[0] + p[1] + (rp, rp) + sw + p[2] + p[3] + (rp, rp) + sw + p[0]))
        self.Sh.Add('<path d="%s" style="fill:%s" stroke="#000" stroke-width="%s"/>'
                    % (d, fill, Fmt(stroke)))

    def RoundBox(self, ac, bc, w, h, r, fill="#fff", stroke=0.25):
        """A w x h opening about (ac, bc) with corners of radius r, drawn upright (b up)."""
        self.Sh.Add('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="#000" stroke-width="%s"/>'
                    % (Fmt(self.X(ac - w / 2)), Fmt(self.Y(bc + h / 2)), Fmt(w / self.S), Fmt(h / self.S),
                       Fmt(r / self.S), fill, Fmt(stroke)))

    def Line(self, pts, cls):
        self.Sh.Wire([(self.X(a), self.Y(b)) for a, b in pts], cls)

    def Title(self, s, sub=None):
        self.Sh.Text(self.X0, self.Y0 - 1.6, s, size=2.2, weight="bold")
        if sub:
            self.Sh.Text(self.X0 + self.ASpan / self.S, self.Y0 - 1.6, sub, size=1.4, anchor="end")

    def DimH(self, a0, a1, b, label, below=True, off=2.6):
        """Horizontal dimension line at real height b (paper offset outside the view)."""
        sh = self.Sh
        y = self.Y(b) + (off if below else -off)
        sh.Wire([(self.X(a0), y), (self.X(a1), y)], "sg")
        sh.Wire([(self.X(a0), y - 0.9), (self.X(a0), y + 0.9)], "sg")
        sh.Wire([(self.X(a1), y - 0.9), (self.X(a1), y + 0.9)], "sg")
        sh.Text((self.X(a0) + self.X(a1)) / 2, y - 0.5, label, size=1.35, anchor="middle", halo=True)

    def DimV(self, b0, b1, a, label, right=True, off=2.6):
        sh = self.Sh
        x = self.X(a) + (off if right else -off)
        sh.Wire([(x, self.Y(b0)), (x, self.Y(b1))], "sg")
        sh.Wire([(x - 0.9, self.Y(b0)), (x + 0.9, self.Y(b0))], "sg")
        sh.Wire([(x - 0.9, self.Y(b1)), (x + 0.9, self.Y(b1))], "sg")
        sh.Text(x + (0.6 if right else -0.6), (self.Y(b0) + self.Y(b1)) / 2, label, size=1.35,
                anchor="middle", rot=-90, halo=True)

    def OrdX(self, vals, b, size=1.1):
        """Ordinate values of a, ticked and written below the edge at real height b."""
        y = self.Y(b)
        for a in vals:
            x = self.X(a)
            self.Sh.Wire([(x, y + 0.5), (x, y + 1.6)], "sg")
            self.Sh.Text(x + size * 0.35, y + 1.9, Mm(a), size=size, anchor="end", rot=-90)

    def OrdY(self, vals, a, size=1.1):
        """Ordinate values of b, ticked and written left of the edge at real a."""
        x = self.X(a)
        for b in vals:
            y = self.Y(b)
            self.Sh.Wire([(x - 1.6, y), (x - 0.5, y)], "sg")
            self.Sh.Text(x - 1.9, y + size * 0.35, Mm(b), size=size, anchor="end")


def PlanFrame(v, deckLabel, upper=False):
    """The frame of a deck plan. Each wall is named in its own frame band, nearest the plate's
    edge; the right wall's band also carries the note on the ring, the left wall's the deck's name."""
    sh = v.Sh
    if upper:
        v.Poly(PlateGeom("upper")[0], fill="#fff", stroke=0.35)
        v.Box(Frame, Frame, BoxD - Frame, BoxW - Frame, fill="none", dashed=True, stroke=0.2)
        note = "posts on the plate, mid ring (dashed) under it"
    else:
        v.Box(0, 0, BoxD, BoxW, fill=ZoneFill["frame"], stroke=0.35)
        v.Box(Frame, Frame, BoxD - Frame, BoxW - Frame, fill="#fff", stroke=0.25)
        note = "bottom ring on the base plate"
    for x, y in PostCentres:
        v.Box(x - Frame / 2, y - Frame / 2, x + Frame / 2, y + Frame / 2, fill=PostFill, stroke=0.3)

    def Band(b, line):
        """Baseline of text line `line` (0 nearest the edge) in the band of the side wall at b."""
        edge = v.Y(b)
        return edge + 1.47 + 1.13 * line if edge < v.Y(BoxW - b) else edge - 0.6 - 1.45 * line
    sh.Text(v.X(BoxD / 2), Band(0.0, 0), "LEFT SIDE", size=1.2, anchor="middle", weight="bold")
    sh.Text(v.X(BoxD / 2), Band(BoxW, 0), "RIGHT SIDE", size=1.2, anchor="middle", weight="bold")
    at = (FanAt[0] + FanSize[0] / 2 + BoxD - Frame) / 2 if upper else BoxD / 2    # behind the outlet fan's outline
    sh.Text(v.X(at), Band(BoxW, 1), note, size=1.2, anchor="middle")
    sh.Text(v.X(Frame + 4), Band(0.0, 1), deckLabel, size=1.2, italic=True)
    # turned to read upward, a name stands left of its x: both sit 0.6 inside the plate's edge
    sh.Text(v.X(0) + 1.55, v.Y(BoxW / 2), "FRONT", size=1.3, anchor="middle", rot=-90, weight="bold")
    sh.Text(v.X(BoxD) - 0.6, v.Y(BoxW / 2), "BACK", size=1.3, anchor="middle", rot=-90, weight="bold")


def SectionFrame(v, span):
    """Frame members of an elevation with the near rails left off: far posts (lower and upper),
    far rails, near rails cut at the ends, the lid ring and both plates. span = BoxW or BoxD."""
    F = Frame
    for a0 in (0.0, span - F):
        v.Box(a0, LoDeck, a0 + F, MidF0, fill=PostFill, stroke=0.25)
        v.Box(a0, UpDeck, a0 + F, TopIn, fill=PostFill, stroke=0.25)
        v.Box(a0, LoDeck, a0 + F, LoDeck + F, fill=ZoneFill["frame"], stroke=0.25)
        v.Box(a0, MidF0, a0 + F, UpPlate0, fill=ZoneFill["frame"], stroke=0.25)
    v.Box(F, LoDeck, span - F, LoDeck + F, fill=ZoneFill["frame"], stroke=0.2)
    v.Box(F, MidF0, span - F, UpPlate0, fill=ZoneFill["frame"], stroke=0.2)
    v.Box(0, TopIn, span, BoxH, fill=LidFill, stroke=0.25)
    for a0 in (0.0, span - F):
        v.Box(a0, TopIn, a0 + F, BoxH, fill=LidFill, stroke=0.25)
    v.Box(0, 0, span, LoDeck, fill=PlateFill, stroke=0.1)
    v.Box(0, UpPlate0, span, UpDeck, fill=PlateFill, stroke=0.1)


# ---------------------------------------------------------------- sheet 3: parts at their real sizes

# PartSize and MountedH() sit with the frame stack, which takes the lower bay from them.

def RailRun(start, items):
    """Parts in a row along a DIN rail from `start`. An item is a gap in mm or (part key, label,
    count): count > 1 makes a group of terminals drawn as one block. Returns [(key, label, a0, a1)]
    and the end of the run."""
    out, a = [], start
    for it in items:
        if isinstance(it, (int, float)):
            a += it
            continue
        key, label, n = (it + (1,))[:3]
        out.append((key, label, a, a + n * PartSize[key][0]))
        a += n * PartSize[key][0]
    return out, a


def TerminalRun(start, groups, lead=()):
    """A terminal rail: the `lead` items (parts or gaps), an end clamp, groups of UK 2.5 B blocks
    with an end cover between, end clamp."""
    items = list(lead) + [("Stop", "")]
    for i, (label, n) in enumerate(groups):
        items += ([("Cover", "")] if i else []) + [("Term", label, n)]
    return RailRun(start, items + [("Stop", "")])


def DinRun(alongX, centre, runEnd, block, fill, ext=5.0):
    """A DIN rail with its parts, along x or along y, centred across at `centre`. The rail reaches
    ext past each end of the run (none under a PSU, which sits on its clip); block is the packing
    study's name for the group."""
    run, end = runEnd
    return dict(alongX=alongX, centre=centre, run=run, a0=run[0][2] - ext, a1=end + ext, block=block,
                fill=fill)


def FieldRun():
    """The field rail's items from its front end (issue #277, ADR-0031): X2 by cable slot 3, then P-UL, the
    storage strip's pluggable beam blocks, and the rail's own USLKG 5 ground block, which takes the beam
    cables' drains, by UL; then the gantry's terminals X4 to X7 and X8, reserved for the head, toward the rail's back end,
    by UB."""
    items = [("Stop", "")]
    for i, (label, n) in enumerate(FieldGroups):
        if label == "P-UL":
            items += [("Cover", ""), ("PlugTerm", "P-UL", len(PulPoles)), ("PETerm", "PE-UL", PulPeBlocks)]
            continue
        items += ([("Cover", "")] if i else []) + [("Term", label, n)]
    return items + [("Stop", "")]


def UpperRails():
    """{rail: DinRun()} on the upper deck: the field, logic and drivers' rails along x, and the SSR
    rail along y, one channel past the logic rail's end."""
    def Row(r):
        return sum(UpRows[r]) / 2
    drv = []
    for i, ax in enumerate(RowAxes):
        drv += ([6.0] if i else []) + [("TB6600", ax)]
    logic = DinRun(True, Row("logic"), TerminalRun(LogicRail0 + 5.0, [("0V-S", 10), ("0V-S2", 4)],
                                                   lead=[("Mega", "Mega 2560"), 4.0]),
                   "LOGIC", ZoneFill["fld"])
    ssr = [("SSR", s) for s in ("SSR-UV", "SSR-valve", "tower R", "tower A", "tower G", "buzzer")]
    return DinAsCut("upper", {
        "field": DinRun(True, Row("terminals"), RailRun(FieldRail0 + 5.0, FieldRun()), "FIELD", ZoneFill["fld"]),
        "logic": logic,
        "SSR": DinRun(False, logic["a1"] + Chan + PartSize["SSR"][1] / 2,
                      RailRun(UpRows["logic"][0] + 5.0, ssr), "SSR", ZoneFill["log"]),
        "drivers": DinRun(True, Row("drivers"), RailRun(DrvX[0], drv), "DRV", ZoneFill["drv"]),
        "12 V DC-DC": DinRun(True, UpRows["drivers"][1] - PartSize["DDR12"][1] / 2,
                             RailRun(Dc12X0, [("DDR12", "12 V DC-DC"), Dc12RailEnd - Dc12RailFront]), "PS12",
                             ZoneFill["24"], Dc12RailFront),
    })


def LowerRails():
    """{rail: DinRun()} on the lower deck, every rail along x: the fuse rail along the left wall,
    the 24 V rail one channel behind it, F3 at its front end, the servo and 5 V DDR-30G-5 converters
    (ADR-0021) side by side in the same row against the back ring, past cable slot 2 and the base PE stud (the fuse rail, with FB1
    a 12-way, leaves no room for it at its end: issue #158), and the mains strip along the right wall:
    the 24 V supply's cover, which stands on the plate itself (SupplyCover()), then one channel behind it the 110 V
    rail, X0 at its back end by the inlet."""
    x0 = y0 = Frame + RingClear
    fuses = DinRun(True, y0 + PartSize["FB2"][1] / 2,
                   RailRun(x0 + 5.0, [("FB2", "FB2"), 6.0, ("FB1", "FB1")]), "RFB", ZoneFill["24"])
    yK = y0 + PartSize["FB2"][1] + Chan
    k2 = DinRun(True, yK + R24Across / 2,
                RailRun(R24Rail0 + 5.0, [("F3", "F3"), 4.0, ("Ctr", "K2"), ("Ctr", "K3"), 6.0, ("Bar", "Star S"), 6.0,
                                         ("Bar", "0V-P"), 4.0,
                                         ("Bar", "0V-P"), 0.5, ("KS", "KS")]), "R24", ZoneFill["24"])
    k2["a1"] = CableSlots[1][0]     # cut to the front end of cable slot 2, 5.3 past KS (issue #571)
    mains = [("PETerm", "PE", PeBarTerms), 4.0, ("Term", "X1", 3), 4.0, ("K1", "K1"), 4.0, ("F0", "F0"), 4.0,
             ("Term", "X0", 5)]
    yM = (MainsY0 + MainsY1) / 2
    # The two DDR-30G-5 (ADR-0021) stand side by side in the 24 V row against the back ring, each on its
    # own short rail that reaches DcDcBlockEnd past its outer end for its USLKG 5 ground block. They are
    # 90 mm deep, so the old servo PSU's spot one channel past the 24 V rail would leave 5 mm to the
    # 110 VAC compartment for the PSU's trunk and the 0V-P returns; that floor is left free instead.
    # The servo rail starts 0.5 mm past cable slot 2 (x 350).
    pi0 = BoxD - Frame - RingClear - DcDcBlockEnd - PartSize["PSU5"][0]
    sv0 = pi0 - DcDcGap - PartSize["PSU6"][0]
    servo = DinRun(True, yK + PartSize["PSU6"][1] / 2, RailRun(sv0, [("PSU6", "servo PSU")]), "PS6",
                   ZoneFill["24"], 0.0)
    servo["a0"] -= DcDcBlockEnd
    pi = DinRun(True, yK + PartSize["PSU5"][1] / 2, RailRun(pi0, [("PSU5", "5 V PSU")]), "PS5", ZoneFill["24"], 0.0)
    pi["a1"] += DcDcBlockEnd
    # The sensor hub (#234, ADR-0027, issue #336): its own short rail along x against the left wall, behind FB1, from
    # HubRailGap past the fuse rail's end to the RingClear line at the back ring. An end clamp, the hub, its two
    # USLKG 5 (PE-H: the rail's home run and the sensor cables' drains) and an end clamp stand at the back end, by LB;
    # the rail in front of them is the hub's slack.
    hubItems = [("Stop", ""), ("Hub", "sensor hub"), ("PETerm", "PE-H", HubPeBlocks), ("Stop", "")]
    hubEnd = BoxD - Frame - RingClear - 5.0
    hub = DinRun(True, y0 + PartSize["Hub"][1] / 2, RailRun(hubEnd - RailRun(0.0, hubItems)[1], hubItems), "HUB",
                 ZoneFill["log"])
    hub["a0"] = fuses["a1"] + HubRailGap
    return DinAsCut("lower", {
        "fuses": fuses,
        "sensor hub": hub,
        "24 V": k2,
        "servo PSU": servo,
        "5 V PSU": pi,
        "110 V": DinRun(True, yM, RailRun(BoxD - Frame - RingClear - 5.0 - RailRun(0.0, mains)[1], mains),
                        "R110", ZoneFill["110"]),
    })


def HubBand():
    """The sensor hub's band (issue #336, ADR-0027) as interface.md reports it: {rail: (x0, x1), centre: y, parts:
    (y0, y1), hub: (x0, x1), pe: (x0, x1), clamps: [(x0, x1)], slack: the free rail in front of the front clamp,
    past the 5 mm a rail keeps beyond its parts, along: the longest carrier that fits, across: the widest one that
    keeps HubLaneMin to the lower duct's line, height: the tallest over the rail's top face, PartClear under the
    sagged upper plate and the tails of the screws through it (TailRoom(), ThroughScrews), lb: (sensor span, ODrive
    span) in y at the back wall, gap: between the two}. Raises if the carrier does not fit its rail, is wider or
    taller than that, or the sensor cables' span in LB comes within HubLbGap of the ODrive's."""
    r = LowerRails()["sensor hub"]
    run = dict((label, (a0, a1)) for _, label, a0, a1 in r["run"])
    clamps = [(a0, a1) for key, _, a0, a1 in r["run"] if key == "Stop"]
    half = PartSize["Hub"][1] / 2
    slack = clamps[0][0] - (r["a0"] + 5.0)
    if slack < -1e-6:
        raise ValueError("the sensor hub (%s mm along its rail) does not fit its rail" % Mm(PartSize["Hub"][0]))
    lowDuct = [b for d, b, _, label, _ in Ducts() if d == "lower" and label.startswith("duct 1/2 x 1 in: 24 V")][0]
    across = lowDuct[1] - HubLaneMin - (Frame + RingClear)
    if PartSize["Hub"][1] > across + 1e-6:
        raise ValueError("the sensor hub is %s mm across its rail; the band holds %s and keeps %s mm to the lower "
                         "duct's line" % (Mm(PartSize["Hub"][1]), Mm(across), Mm(HubLaneMin)))
    sag = PlateSag(E5052, Nu5052, UpPlateT)
    hubBox = (run["sensor hub"][0], r["centre"] - half, run["sensor hub"][1], r["centre"] + half)
    top = LowBay - sag - PartClear
    for _, thread, length, stack, kind in ThroughScrews:
        tail = length - sum(stack) - UpPlateT
        for u in DeckSolids():
            if u["deck"] == "upper" and u["kind"] == kind:
                fp = RunFootprint(u, HexNutAcross[thread] / 2, kind == "rail", SocketHead[thread][0],
                                  RunScrewEnds(u, thread, tail)[:2])
                if fp[0] < hubBox[2] and hubBox[0] < fp[2] and fp[1] < hubBox[3] and hubBox[1] < fp[3]:
                    top = min(top, LowBay - sag - tail - PartClear)
    height = top - DinRailH
    if PartSize["Hub"][2] > height + 1e-6:
        raise ValueError("the sensor hub stands %s mm over its rail; the bay holds %s" % (Mm(PartSize["Hub"][2]),
                                                                                       Mm(height)))
    if HubCables > HubDrainClamps:
        raise ValueError("PE-H takes %d drains, under the hub's %d cables" % (HubDrainClamps, HubCables))
    u = dict((k, uu) for _, uu, _, k in CableEntries)["LB"]
    lb = tuple((u + a, u + b) for a, b in (LbHubSpan, LbOdriveSpan))
    if lb[1][0] - lb[0][1] < HubLbGap - 1e-6 or lb[0][0] < u - GrommetHole / 2 or lb[1][1] > u + GrommetHole / 2:
        raise ValueError("LB's sensor span y %s to %s and the ODrive's y %s to %s are not %s mm apart inside the hole"
                         % (Mm(lb[0][0]), Mm(lb[0][1]), Mm(lb[1][0]), Mm(lb[1][1]), Mm(HubLbGap)))
    return dict(rail=(r["a0"], r["a1"]), centre=r["centre"], parts=(r["centre"] - half, r["centre"] + half),
                hub=run["sensor hub"], pe=run["PE-H"], clamps=clamps, slack=slack, along=PartSize["Hub"][0] + slack,
                across=across, height=height, lb=lb, gap=lb[1][0] - lb[0][1])


def ShieldBarBox():
    """The motor shields' bar (issue #269): along x in the strip between the motor duct and the right wall,
    ShieldChan short of RingClear, its back end ShieldGap in front of the back run. Raises if it does not
    fit between the duct and that channel."""
    x1 = BackRunX - BackRunW / 2 - ShieldGap
    y1 = BoxW - Frame - RingClear - ShieldChan
    y0 = y1 - PartSize["ShieldBar"][1]
    if y0 < UpRows["motor duct"][1] - 1e-9:
        raise ValueError("the shield bar reaches y %.1f, into the motor duct" % y0)
    return (x1 - PartSize["ShieldBar"][0], y0, x1, y1)


def FeedX():
    """Centre line of the 24 V feed duct: cable slot 1's, between the drivers' rail end and the 12 V
    DC-DC's rail (issue #264). Raises unless the duct keeps FeedGap from both."""
    up = UpperRails()
    c = (CableSlots[0][0] + CableSlots[0][2]) / 2
    if min(c - DuctNarrow / 2 - up["drivers"]["a1"], up["12 V DC-DC"]["a0"] - c - DuctNarrow / 2) < FeedGap - 1e-9:
        raise ValueError("the 24 V feed duct at x %.2f keeps less than %s mm from a rail end" % (c, Mm(FeedGap)))
    return c


def Ducts():
    """[(deck, (x0, y0, x1, y1), width, label, in the mains compartment)]: the slotted duct runs,
    which meet in tees. Upper deck: a narrow duct in each channel, one joining them between the logic
    rail's end and the SSRs, and one taking the driver 24 V from slot 1 to the motor duct between the
    drivers' rail and the 12 V DC-DC's; the motor duct behind the drivers, with the shield bar beside its
    back end, and the back run, which carries the strip motors' cables (A, U) across the corridor behind every
    rail to ULM, BackRunCross short of the left wall so the field cables cross under its end (issue #277).
    Lower deck: one
    between the fuse rail and the 24 V rail, and one in the mains compartment between the PSU and
    the 110 V rail."""
    up, lo = UpperRails(), LowerRails()
    n = DuctNarrow / 2
    fd, sd, md = UpRows["field duct"], UpRows["signal duct"], UpRows["motor duct"]
    drv0, drv1 = up["drivers"]["a0"], up["drivers"]["a1"]
    ssrX = (up["logic"]["a1"] + up["SSR"]["centre"] - PartSize["SSR"][1] / 2) / 2
    feedX = FeedX()
    back0, back1 = BackRunX - BackRunW / 2, BackRunX + BackRunW / 2
    lowY = (lo["fuses"]["centre"] + PartSize["FB2"][1] / 2 + lo["24 V"]["centre"] - R24Across / 2) / 2
    mainsX = lo["110 V"]["a0"] - MainsDuctGap - n        # the room in front of it is the supply's
    return [
        ("upper", (FieldRail0, fd[0], back0, fd[1]), DuctNarrow, "duct 1/2 x 1 in: field signals, SSR outputs",
         False),
        ("upper", (drv0, sd[0], min(drv1, CableSlots[1][0] - 1.0), sd[1]), DuctNarrow,
         "duct 1/2 x 1 in: driver signals", False),
        ("upper", (ssrX - n, fd[1], ssrX + n, sd[0]), DuctNarrow, "SSR inputs", False),
        ("upper", (feedX - n, CableSlots[0][3] + 2.0, feedX + n, md[0]), DuctNarrow, "24 V feeds", False),
        ("upper", (DrvX[0], md[0], back0, md[1]), DuctWide,
         "duct 1 x 1 1/2 in: motor cables, driver 24 V", False),
        ("upper", (back0, Frame + RingClear + BackRunCross, back1, md[1]), BackRunW,
         "duct 1/2 x 1 in: back run, the strip motors' cables to ULM", False),
        ("lower", (Frame + RingClear, lowY - n, lo["fuses"]["a1"], lowY + n), DuctNarrow,
         "duct 1/2 x 1 in: 24 V feeds and 0V returns", False),
        ("lower", (mainsX - n, MainsY0, mainsX + n, MainsY1), DuctNarrow, "duct 1/2 x 1 in: mains", True),
    ]


def SupplyRoom(edge=None):
    """(x0, y0, x1, y1) of the floor the 24 V supply's cover may fill, Psu.Around inside it: from the front ring to the
    mains duct, and from the wire lane's edge (SupplyEdge, or edge), which the cover's wall may touch, to the right ring."""
    return (Frame, (SupplyEdge if edge is None else edge) - Psu.Around, DuctBox("lower", "duct 1/2 x 1 in: mains")[0],
            BoxW - Frame)


def SupplyCover(sizes=None, edge=None):
    """tools/psu_board.py's answer for the board's sizes (or with sizes over them) in SupplyRoom(): the cover's outside, its
    height over the base plate, the fan's centre and why it does not fit, if so."""
    return Psu.CoverOutside(SupplyRoom(edge), sizes)


def SupplyFits():
    """SupplyCover() as drawn. Raises with its reasons if the cover does not fit its room."""
    c = SupplyCover()
    if c["why"]:
        raise ValueError("the 24 V supply's cover does not fit: " + "; ".join(c["why"]))
    return c


def SupplyText():
    """"sizes ASSUMED" while one of the board's sizes is, or "sizes measured"."""
    return "sizes ASSUMED" if Psu.Assumed() else "sizes measured"


RailPlanFill = "#EEEEEE"
KeyFill = {"Mega": ZoneFill["log"]}
MainsBlocks = ("PSU", "R110")


def DeckSolids():
    """Everything standing on the two decks, as boxes in deck coordinates seen from above:
    [dict(deck, kind, box (x0, y0, x1, y1), key, label, fill, block, mount, top, dashed, alongX,
    mains)]. kind is rail, part, duct or clamp (the shield bar); top is the height over the deck; block is the
    packing study's name for the group the box belongs to; mains marks the 110 VAC compartment."""
    out = []
    for deck, rails in (("upper", UpperRails()), ("lower", LowerRails())):
        for r in rails.values():
            c, ax, mains = r["centre"], r["alongX"], r["block"] in MainsBlocks

            def Box(a0, a1, half):
                return (a0, c - half, a1, c + half) if ax else (c - half, a0, c + half, a1)

            out.append(dict(deck=deck, kind="rail", box=Box(r["a0"], r["a1"], 17.5),
                            need=Box(*r.get("need", (r["a0"], r["a1"])), 17.5), key=None, label="",
                            fill=RailPlanFill, block=r["block"], mount="plate", top=DinRailH,
                            dashed=False, alongX=ax, mains=mains))
            for key, label, a0, a1 in r["run"]:
                out.append(dict(deck=deck, kind="part", box=Box(a0, a1, PartSize[key][1] / 2), key=key,
                                label=label, fill=KeyFill.get(key, r["fill"]), block=r["block"],
                                mount=PartSize[key][4], top=MountedH(key),
                                dashed=not PartSize[key][3],
                                alongX=ax, mains=mains))
    cover = SupplyFits()
    out.append(dict(deck="lower", kind="part", box=tuple(cover["box"]), key="PSU", label="24 V supply", fill=ZoneFill["110"],
                    block="PSU", mount="plate", top=cover["height"], dashed=bool(Psu.Assumed()), alongX=True, mains=True))
    for deck, box, w, label, mains in Ducts():
        out.append(dict(deck=deck, kind="duct", box=box, key=None, label=label, fill="#fff", block=None,
                        mount="plate", top=DuctTall[w], dashed=True,
                        alongX=box[2] - box[0] >= box[3] - box[1], mains=mains))
    for bar, (plate, _, _, alongX, _) in GroundBars.items():
        out.append(dict(deck="lower" if plate == "base" else "upper", kind="clamp", box=BarBox(bar), key="GndBar",
                        label=bar, fill=ZoneFill["frame"], block="GB", mount="plate", top=MountedH("GndBar"),
                        dashed=not PartSize["GndBar"][3], alongX=alongX, mains=bar in MainsBars))
    out.append(dict(deck="upper", kind="clamp", box=ShieldBarBox(), key="ShieldBar", label="shield bar",
                    fill=ZoneFill["drv"], block="SHIELD", mount="plate", top=MountedH("ShieldBar"),
                    dashed=not PartSize["ShieldBar"][3], alongX=True, mains=False))
    return out


# The packing study (ADR-0010) scored layout 3b from block centres. StudyMatch() holds the drawing to
# that file, so moving a rail here without rescoring it fails loudly; StudyScore() rescores the
# layout as drawn with layout_study.Score(), which needs no solver.
StudyFile = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout_study", "layout3b_build.json")
HandWire = 57478                   # the 2026-10-17 hand layout, results_2026-10-17.json
# Blocks the study does not place: the sensor hub (issue #336) is wired to no other block, only to LB, LF and its own
# PE-H, so it changes no net the study scores, and layout_study.Blocks has no size for it; and the plates' ground
# bars (issue #546), whose PE wires the study never scored.
StudyOmit = ("HUB", "GB")


def StudyBlocks():
    """{block: (cx, cy, rot)}: the drawn layout in the study's terms (layout_study.Blocks), each rail
    with its parts and the driver block with its motor duct; rot 1 where the study turned the block
    so that its length runs along y."""
    ext = {"PSU": list(SupplyRoom())}       # its room, so that a measured board's size does not move the study's block
    for s in DeckSolids():
        if s["block"] and s["block"] not in StudyOmit and s["key"] != "PSU":
            # a rail counts at the ends its parts set (issue #395): bare rail cut longer carries no wire, so it
            # must not move a block's centre and change the score
            b = s.get("need", s["box"])
            e = ext.setdefault(s["block"], list(b))
            e[:] = [min(e[0], b[0]), min(e[1], b[1]), max(e[2], b[2]), max(e[3], b[3])]
    ext["DRV"][3] = UpRows["motor duct"][1]
    rot = {"SSR": 1}
    return {b: ((e[0] + e[2]) / 2, (e[1] + e[3]) / 2, rot.get(b, 0)) for b, e in ext.items()}


def StudyExits():
    """{exit: (x, y, deck)} of the cable entries and the inlet, in the form of layout_study.Exits."""
    at = {"left": lambda u: (u, 0.0), "right": lambda u: (u, BoxW), "front": lambda u: (0.0, u),
          "back": lambda u: (BoxD, u)}
    out = {}
    for panel, u, _, key in CableEntries:
        wall, z0 = PanelWall[panel]
        out[key] = at[wall](u) + ("lower" if IsLower(panel) else "upper",)
    out["INLET"] = (BoxD, InletU, "lower")
    return out


def StudyMatch(tol=1.0):
    """Raise unless every block centre lies within tol of layout3b_build.json, turned as there, and
    every exit sits where the file puts it. Returns the file's expected wire length."""
    with open(StudyFile, encoding="utf-8") as f:
        study = json.load(f)
    drawn, exits = StudyBlocks(), StudyExits()
    if set(drawn) != set(study["place"]) or set(exits) != set(study["exits"]):
        raise ValueError("the drawn blocks or exits differ from %s" % os.path.basename(StudyFile))
    for b, (cx, cy, rot) in study["place"].items():
        x, y, r = drawn[b]
        if math.hypot(x - cx, y - cy) > tol or r != rot:
            raise ValueError("block %s is drawn at (%.1f, %.1f), the study has (%.1f, %.1f): rescore it "
                             "with layout_study.Score() and update the file" % (b, x, y, cx, cy))
    for e, (x, y, deck) in study["exits"].items():
        if math.hypot(exits[e][0] - x, exits[e][1] - y) > tol or exits[e][2] != deck:
            raise ValueError("exit %s is at (%.1f, %.1f), the study has (%.1f, %.1f)"
                             % (e, exits[e][0], exits[e][1], x, y))
    return study["expected_wire"]


# The cable-entry nets of the study (issue #277, ADR-0031), in the form of layout_study.Nets: the study's own list
# keeps the old entries (UL, UR, LL, UF), so StudyNets() swaps every net that ends at an entry for these. The
# conductor counts are the old ones moved with their cables: the ODrive feed (2) and J11 (3 of LOGIC-UF's 4,
# and since issue #596 its 5 V) to LB;
# the Pi feed (2), the screen's 12 V (2) and FIELD-LL's 5 to LF; the motor cables by their drivers, 4 conductors
# each (UlmAxes to ULM, UrAxes to UR); X4 to X7 to UB at their terminals' count; P-UL's poles to UL.
EntryNets = ([("RFB", "LB", 2), ("LOGIC", "LB", 4), ("LOGIC", "UF", 1), ("PS5", "LF", 2), ("PS12", "LF", 2),
              ("FIELD", "LF", 5), ("SHIELD", "ULM", 4 * len(UlmAxes)), ("SHIELD", "UR", 4 * len(UrAxes)),
              ("FIELD", "UB", 2 * len(GantryEndstops) + 6 + 6 + 5), ("FIELD", "UL", len(PulPoles))])


def StudyNets():
    """layout_study.Nets with its entry nets replaced by EntryNets."""
    if os.path.dirname(StudyFile) not in sys.path:
        sys.path.insert(0, os.path.dirname(StudyFile))
    import layout_study
    old = ("UL", "UR", "LL", "UF")
    return [n for n in layout_study.Nets if n[0] not in old and n[1] not in old] + EntryNets


def StudyScore():
    """(wire at the study's deck rise, wire at the drawn one), conductor-mm: layout_study.Score() on
    the drawn block centres and exits, with the entry nets of StudyNets()."""
    if os.path.dirname(StudyFile) not in sys.path:
        sys.path.insert(0, os.path.dirname(StudyFile))
    import layout_study
    args = dict(exits=StudyExits(), nets=StudyNets())
    study = layout_study.Score("B", StudyBlocks(), **args)["wire"]
    return study, layout_study.Score("B", StudyBlocks(), rise=LowBay + UpPlateT, **args)["wire"]


def EntryChecks(up):
    """Raise unless the cable entries keep their rules (issue #277, ADR-0031): the field rail ends FieldEndGap in
    front of the back run, whose duct lies inside ULM's hole; UF is on the Mega's centre line; UR's hole is in front
    of the shield bar, in the strip the motor cables leave by; UB's and LB's rings stand clear of the back wall's
    mains span and LF's of the 110 VAC compartment's edge; LB's lane at the back wall meets the lower duct; only UL
    and ULM are on the left wall; and every motor entry's hole keeps BundleGap from every signal entry's, edge to
    edge (#275's near-length rule)."""
    u = dict((k, uu) for _, uu, _, k in CableEntries)
    back0, back1 = BackRunX - BackRunW / 2, BackRunX + BackRunW / 2
    if up["field"]["a1"] > back0 - FieldEndGap + 1e-6:
        raise ValueError("the field rail ends at x %s, within %s of the back run at x %s"
                         % (Mm(up["field"]["a1"]), Mm(FieldEndGap), Mm(back0)))
    if back0 < u["ULM"] - GrommetHole / 2 or back1 > u["ULM"] + GrommetHole / 2:
        raise ValueError("the back run (x %s to %s) is not inside ULM's hole" % (Mm(back0), Mm(back1)))
    if abs(u["UF"] - up["logic"]["centre"]) > 1e-6:
        raise ValueError("the front grommet is off the Mega's centre line")
    if u["UR"] + GrommetHole / 2 > ShieldBarBox()[0] - 1e-6:
        raise ValueError("UR's hole reaches x %s, past the shield bar's front end at x %s"
                         % (Mm(u["UR"] + GrommetHole / 2), Mm(ShieldBarBox()[0])))
    for key in ("UB", "LB", "LF"):
        if u[key] + RingOD / 2 > MainsZoneY + 1e-6:
            raise ValueError("%s's ring reaches y %s, past the 110 VAC compartment's edge at y %s"
                             % (key, Mm(u[key] + RingOD / 2), Mm(MainsZoneY)))
    lowY = [b for d, b, _, label, _ in Ducts() if d == "lower" and label.startswith("duct 1/2 x 1 in: 24 V")][0]
    if not (u["LB"] - GrommetHole / 2 < lowY[1] and lowY[3] < u["LB"] + GrommetHole / 2):
        raise ValueError("LB's hole (y %s to %s) does not span the lower duct's end (y %s to %s)"
                         % (Mm(u["LB"] - GrommetHole / 2), Mm(u["LB"] + GrommetHole / 2), Mm(lowY[1]), Mm(lowY[3])))
    run = [r for r in up["field"]["run"] if r[0] not in ("Stop", "Cover")]
    near = min(run, key=lambda r: abs((r[2] + r[3]) / 2 - u["ULM"]))
    pul = [r for r in run if r[1] == "P-UL"][0]
    if near[1] in ("P-UL", "PE-UL") or abs((pul[2] + pul[3]) / 2 - u["UL"]) > abs((pul[2] + pul[3]) / 2 - u["ULM"]):
        raise ValueError("P-UL (x %s to %s) is not by UL, or is the field rail's group nearest ULM"
                         % (Mm(pul[2]), Mm(pul[3])))
    left = sorted(k for p, _, _, k in CableEntries if PanelWall[p][0] == "left")
    if left != ["UL", "ULM"]:
        raise ValueError("only UL and ULM may be on the left wall (the storage strip); it has %s" % left)
    motor = MotorEntries()
    for a in motor:
        for b in u:
            if b in motor:
                continue
            gap = EntryGap(a, b)
            if gap < BundleGap - 1e-6:
                raise ValueError("motor entry %s and signal entry %s are %s apart, edge to edge, under %s"
                                 % (a, b, Mm(gap), Mm(BundleGap)))


def MotorEntries():
    return [k for _, _, _, k in CableEntries if any(kind == "motor" for _, kind in EntryCables[k])]


def ClosestBundles():
    """(gap, motor entry, signal entry): the nearest motor and signal entries outside the box (EntryGap())."""
    motor = MotorEntries()
    return min((EntryGap(a, b), a, b) for a in motor for _, _, _, b in CableEntries if b not in motor)


def HoleRim(panel, u, v, n=720):
    """n points on a grommet hole's edge, in box coordinates (on the frame's face behind the panel)."""
    r = GrommetHole / 2
    return [BoxPoint(panel, u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n))
            for k in range(n)]


def EntryGap(a, b):
    """Edge-to-edge distance between two grommet holes in box coordinates: the least distance between their
    rims, sampled every half degree (good to about 0.1 mm here), so it holds for holes on different walls."""
    at = {}
    for (panel, u, v, _), key in zip(GrommetAt(), [k for _, _, _, k in CableEntries]):
        at[key] = (panel, u, v)
    ra, rb = HoleRim(*at[a]), HoleRim(*at[b])
    if math.dist(BoxPoint(*at[a]), BoxPoint(*at[b])) - GrommetHole > 3 * BundleGap:
        return math.dist(BoxPoint(*at[a]), BoxPoint(*at[b])) - GrommetHole    # far apart: the bound will do
    return min(math.dist(p, q) for p in ra for q in rb)


def RunChecks():
    """Raise unless every solid stands inside the frame ring (RingClear clear) and under its bay
    (PartClear clear); nothing on a deck overlaps anything but its own rail, or a duct its tees;
    every plate slot lies over free lower deck (a ground bar with SlotFree over it aside), clear of everything on the upper plate and off the
    110 VAC compartment; each PE stud is clear of its deck's parts; the mains parts stand MainsGap inside
    the 110 VAC compartment's edge and the rest outside it; the motor grommet clears the field rail and
    the front one is on the Mega's line; and the drawing matches the study (StudyMatch()). Returns the length
    of each rail's run, end clamps included."""
    solids = DeckSolids()
    bays = {"upper": TopIn - UpDeck, "lower": UpPlate0 - LoDeck}
    lo, hx, hy = Frame + RingClear - 1e-6, BoxD - Frame - RingClear + 1e-6, BoxW - Frame - RingClear + 1e-6

    def Name(s):
        return "%s deck %s" % (s["deck"], s["label"] or s["key"] or s["kind"])

    def Hit(a, b):
        return a[0] < b[2] - 1e-6 and b[0] < a[2] - 1e-6 and a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6

    for s in solids:
        x0, y0, x1, y1 = s["box"]
        near = RingClear - Psu.Around if s["key"] == "PSU" else 0.0       # the supply's cover may come Psu.Around near
        if x0 < lo - near or y0 < lo or x1 > hx or y1 > hy + near:
            raise ValueError("%s at x %.1f-%.1f, y %.1f-%.1f leaves the frame" % (Name(s), x0, x1, y0, y1))
        if s["top"] > bays[s["deck"]] - PartClear + 1e-6:
            raise ValueError("%s stands %.1f mm in a %.1f mm bay" % (Name(s), s["top"], bays[s["deck"]]))
    for i, s in enumerate(solids):
        for t in solids[i + 1:]:
            if s["deck"] != t["deck"] or not Hit(s["box"], t["box"]):
                continue
            if s["kind"] == t["kind"] == "duct" or ("rail" in (s["kind"], t["kind"]) and s["block"] == t["block"]):
                continue
            raise ValueError("%s overlaps %s" % (Name(s), Name(t)))
    for i, sl in enumerate(CableSlots):
        if sl[3] > MainsZoneY - 1e-6:
            raise ValueError("slot %d reaches over the 110 VAC compartment (y %s)" % (i + 1, Mm(MainsZoneY)))
        if sl[0] < Frame or sl[1] < Frame or sl[2] > BoxD - Frame or sl[3] > BoxW - Frame:
            raise ValueError("slot %d runs over the mid ring" % (i + 1))
        for s in solids:
            if s["key"] == "GndBar" and s["deck"] == "lower" and LowBay - s["top"] >= SlotFree - 1e-6:
                continue          # a ground bar is low: SlotFree is left over it for the slot's wires (issue #571)
            if (s["deck"] == "upper" or s["kind"] != "duct") and Hit(sl, s["box"]):
                raise ValueError("slot %d (%s) meets the %s" % (i + 1, SlotUse[i], Name(s)))
    for kind, (px, py) in PeStud.items():
        deck = "lower" if kind == "base" else "upper"
        for s in solids:
            x0, y0, x1, y1 = s["box"]
            if s["deck"] == deck and x0 - HoleM5 < px < x1 + HoleM5 and y0 - HoleM5 < py < y1 + HoleM5:
                raise ValueError("the %s PE stud at (%s, %s) is under the %s" % (kind, Mm(px), Mm(py), Name(s)))
    for s in solids:
        if s["deck"] == "lower":
            x0, y0, x1, y1 = s["box"]
            inside = x0 >= MainsZoneX + MainsGap - 1e-6 and y0 >= MainsZoneY + MainsGap - 1e-6
            if s["key"] == "PSU":              # the cover is the barrier: Psu.Air of it is inside
                inside = y0 >= max(SupplyEdge, MainsZoneY) - 1e-6
            outside = x1 <= MainsZoneX + 1e-6 or y1 <= MainsZoneY + 1e-6
            if not (inside if s["mains"] else outside):
                raise ValueError("%s is on the wrong side of the 110 VAC compartment's edge, or a mains "
                                 "part within %s mm of it" % (Name(s), Mm(MainsGap)))
    up = UpperRails()
    EntryChecks(up)
    StudyMatch()
    BarChecks()
    BracketChecks()
    return {name: r["run"][-1][3] - r["run"][0][2]
            for rails in (up, LowerRails()) for name, r in rails.items()}


# The aluminum DIN rails on hand (owner, 2026-12-05, issue #395): four 17.75 in and four 12.5 in, all uncut,
# not the five 18 in rails of issue #158. {stock key: (length mm, rails on hand)}.
DinStock = {"L": (17.75 * 25.4, 4), "S": (12.5 * 25.4, 4)}
# The cut plan (control box lead, confirmed 2026-12-06, issue #395): one line per stock rail in cutting order,
# (rail id, stock key, [(deck, drawn rail, length as cut)]). Each piece is cut longer than its parts need, or
# equal, never shorter, so the drawn rail grows to it (DinAsCut) and no part moves. A rail with no pieces stays
# whole as a spare. Kerf per piece and EndTrim per rail as in the 2020 cut list.
DinCutPlan = [
    ("L1", "L", [("upper", "field", 347.0), ("lower", "sensor hub", 88.0)]),
    ("L2", "L", [("lower", "fuses", 322.0), ("upper", "SSR", 52.7), ("lower", "5 V PSU", 41.5)]),
    ("L3", "L", [("upper", "drivers", 276.0), ("lower", "110 V", 154.5)]),
    ("L4", "L", [("upper", "12 V DC-DC", 61.5), ("lower", "servo PSU", 41.5)]),
    ("S1", "S", []),
    ("S2", "S", [("upper", "logic", 217.8)]),
    ("S3", "S", [("lower", "24 V", 258.0)]),
    ("S4", "S", []),
]
# Rails cut before the plan changed, {rail id: the piece no longer used}: S1's 228 was the 24 V rail until issue #571
# made that one 258; L4's 240 carried the 24 V supply in its case until its bare board went onto the plate (ADR-0044). The
# piece is left over, and so is the offcut of a rail with no other piece.
DinLeftOver = {"S1": 228.0, "L4": 240.0}
# Where a rail's extra length goes, by DinAsCutGrow: "ring", it starts at the RingClear line at the front ring
# and reaches back from there (control box lead, 2026-12-05: the field rail "front to the ring"); a number, its
# a1 end is put there and it grows toward a0; any other rail keeps its a0 end and grows past a1. The SSR rail,
# along y, has 55.15 mm between the field signals duct (y 80.85) and cable slot 2 (y 136): grown 6.1 toward +y
# it would run 0.2 onto the slot, and toward -y 0.85 into the duct (issue #395), so it ends SsrSlotGap short of
# the slot, 1.45 clear of the duct. The 24 V rail keeps its front end at x 32 and grows to the back, so the
# operator panel's feeds to LF cross bare plate in the front lane, not the rail's cut end (control box lead,
# 2026-12-06). The deck's clearance checks then hold each grown rail to its neighbors.
SsrSlotGap = 1.0
DinAsCutGrow = {("upper", "field"): "ring", ("upper", "SSR"): CableSlots[1][1] - SsrSlotGap}
DinCutTol = 0.05                   # a plan length this much under the drawn need is the same piece, rounded


def DinPlanChecks():
    """Raise unless the cut plan uses each stock rail on hand exactly once and each rail's pieces, kerfs and
    squaring cut fit its length. Returns {(deck, rail): length as cut}."""
    for key, (L, n) in DinStock.items():
        used = sum(1 for _, k, _ in DinCutPlan if k == key)
        if used != n:
            raise ValueError("the DIN cut plan lists %d rails of %s mm, %d on hand" % (used, Mm2(L), n))
    if len({rid for rid, _, _ in DinCutPlan}) != len(DinCutPlan):
        raise ValueError("the DIN cut plan names a stock rail twice")
    cut = {}
    for rid, key, pieces in DinCutPlan:
        stock = DinStock[key][0]
        old = DinLeftOver.get(rid, 0.0)
        need = EndTrim + sum(L + Kerf for _, _, L in pieces) + (old + Kerf if old else 0.0) if pieces else 0.0
        if need > stock + 1e-9:
            raise ValueError("DIN rail %s: %s needs %s mm with kerfs and the squaring cut, the rail is %s mm"
                             % (rid, " + ".join(Mm(L) for _, _, L in pieces), Mm2(need), Mm2(stock)))
        if [L for _, _, L in pieces] != sorted((L for _, _, L in pieces), reverse=True):
            raise ValueError("DIN rail %s: sheet 6 cuts longest first, the plan lists %s"
                             % (rid, " + ".join(Mm(L) for _, _, L in pieces)))
        for deck, nm, L in pieces:
            if (deck, nm) in cut:
                raise ValueError("the DIN cut plan cuts the %s deck's %s rail twice" % (deck, nm))
            cut[(deck, nm)] = L
    return cut


def DinAsCut(deck, rails):
    """The drawn rails of one deck grown to their lengths in DinCutPlan, each the way DinAsCutGrow says. Raises,
    naming the
    rail and the shortfall, if a piece is shorter than its parts need, and if a drawn rail is not in the plan or
    a planned one is not drawn. Each rail keeps the ends its parts set as "need", for sheet 2's lanes."""
    cut = DinPlanChecks()
    planned = sorted(nm for d, nm in cut if d == deck)
    if planned != sorted(rails):
        raise ValueError("the %s deck draws the rails %s, the DIN cut plan cuts %s"
                         % (deck, sorted(rails), planned))
    for nm, r in rails.items():
        r["need"] = (r["a0"], r["a1"])   # where the rail would end if cut to its parts: sheet 2's lanes
        L, need = cut[(deck, nm)], r["a1"] - r["a0"]
        if L < need - DinCutTol:
            raise ValueError("the %s deck's %s rail is cut %s mm, its parts need %s: %s mm short"
                             % (deck, nm, Mm(L), Mm(round(need, 2)), Mm(round(need - L, 2))))
        if L <= need + DinCutTol:
            continue               # cut to the drawn length, within the plan's rounding
        grow = DinAsCutGrow.get((deck, nm))
        if isinstance(grow, float):
            if grow < r["a1"] - 1e-9 or grow - L > r["a0"] + 1e-9:
                raise ValueError("the %s deck's %s rail, cut %s mm and ending at %s, leaves its parts"
                                 % (deck, nm, Mm(L), Mm(grow)))
            r["a0"], r["a1"] = grow - L, grow
        else:
            if grow == "ring":
                r["a0"] = Frame + RingClear
            r["a1"] = r["a0"] + L
        if r["a0"] > r["need"][0] + 1e-9 or r["a1"] < r["need"][1] - 1e-9:
            raise ValueError("the %s deck's %s rail, cut %s mm and placed at %s to %s, does not reach its parts' "
                             "ends %s to %s" % (deck, nm, Mm(L), Mm(r["a0"]), Mm(r["a1"]),
                                                Mm(r["need"][0]), Mm(r["need"][1])))
    return rails
PeBarTerms = 4                     # USLKG blocks in the PE bar on the 110 V rail (sheet 2A)
# The aluminum rails are stiff enough once screwed down (issue #158): a TS35 x 7.5 rail of 1.0 mm sheet
# (roughly the EN 60715 outline: a 27 mm base, two 6.5 mm webs, two 4 mm lips) lies on its plate, so gravity
# only presses it down; the worst pull is a part hanging off it with the box on its side, taken as the
# cased 24 V supply's assumed 3 kg at 3 g (the heaviest part a rail ever carried here; it is off the rails now) (88 N), at midspan between two screws 150 mm apart.
DinRailSection = [(27.0, 1.0, 0.5), (1.0, 6.5, 4.25), (1.0, 6.5, 4.25), (4.0, 1.0, 7.0), (4.0, 1.0, 7.0)]
EAluminum, ESteel = 69000.0, 200000.0   # MPa
RailPull, RailSpan = 3.0 * 9.81 * 3.0, 150.0


def DinRailBend(E):
    """Midspan deflection (mm) of a DIN rail between two screws under RailPull: F L^3 / (48 E I)."""
    area = sum(w * h for w, h, _ in DinRailSection)
    zc = sum(w * h * z for w, h, z in DinRailSection) / area
    i = sum(w * h ** 3 / 12 + w * h * (z - zc) ** 2 for w, h, z in DinRailSection)
    return RailPull * RailSpan ** 3 / (48 * E * i), i


def NestDinRails():
    """The DIN rails cut from the rails on hand by DinCutPlan: [(rail id, stock length, [lengths in cutting
    order])], spares with no lengths. Raises unless every drawn rail is one piece of the plan at its length."""
    cut = DinPlanChecks()
    drawn = {}
    for s in DeckSolids():
        if s["kind"] == "rail":
            drawn.setdefault(s["deck"], []).append((s["box"][2] - s["box"][0]) if s["alongX"]
                                                   else (s["box"][3] - s["box"][1]))
    for deck in ("upper", "lower"):
        got = sorted(round(L, 3) for L in drawn.get(deck, []))
        want = sorted(round(r["a1"] - r["a0"], 3) for r in (UpperRails() if deck == "upper"
                                                             else LowerRails()).values())
        plan = sorted(round(L, 3) for (d, _), L in cut.items() if d == deck)
        if len(got) != len(plan) or any(abs(a - b) > DinCutTol for a, b in zip(got, want)) \
                or any(abs(a - b) > DinCutTol for a, b in zip(want, plan)):
            raise ValueError("the %s deck draws DIN rails of %s mm, the cut plan cuts %s"
                             % (deck, ", ".join(Mm(L) for L in got), ", ".join(Mm(L) for L in plan)))
    return [(rid, DinStock[key][0], [L for _, _, L in pieces]) for rid, key, pieces in DinCutPlan]


def PlanLabel(s):
    """(lines, text size, rotation) of a solid in a plan view."""
    key, label = s["key"], s["label"]
    if s["kind"] == "rail" or not label:
        return [], 1.1, 0
    if s["kind"] == "duct":
        return [label], 1.1, 0 if s["alongX"] else -90
    fixed = {"TB6600": ([label, "TB6600"], 1.2, 0),
             "Mega": (["Mega 2560", "99 x 53, along its rail", "+ screw shield"], 1.25, 0),
             "PSU": (["24 V supply: a bare board", "under its printed cover (#581),",
                      "%s x %s x %s high outside;" % tuple(Mm(round(v, 1)) for v in (
                          s["box"][2] - s["box"][0], s["box"][3] - s["box"][1], s["top"])), "board " + SupplyText()],
                     1.2, 0),
             "PSU6": (["Servo", "DDR-30G-5", "5.4 V"], 1.0, 0),
             "PSU5": (["5 V", "DDR-30G-5", "Pi"], 1.0, 0),
             "DDR12": (["12 V DC-DC", "52.5 x 90", "screen"], 1.1, 0),
             "ShieldBar": (["shield bar"], 1.1, 0)}
    if key in fixed:
        return fixed[key]
    narrow = s["alongX"] and s["box"][2] - s["box"][0] < 14
    return [label], 0.95 if key == "SSR" else 1.15, -90 if narrow else 0


def BuildPacking():
    sh = Sheet("RMR control panel packing study")
    DrawFrame(sh, "RMR control panel: packing study, " + Envelope,
              "Two decks in a 2020 frame, both on 1/16 in aluminum plates: lower deck for 110 VAC and "
              "24 V power, upper deck for drives and logic; acrylic walls. Scale 1:3.5 when printed at 100 %.")
    S = 3.5
    F = Frame
    # the plans' and the elevations' top edges on the page: at 13.5 in wide (ADR-0018) the plans need
    # 98 mm, so they start higher and the elevations end just inside the frame
    PlanTop, ElevTop = 22.0, 128.0
    lengths = RunChecks()
    solids = DeckSolids()
    upper = UpperRails()
    wireStudy, wireDrawn = StudyScore()
    room = TopIn - UpDeck - DrvH
    short = {"UL": "beams", "ULM": "A, U", "UF": "USB, GPIO", "UR": "motors", "UB": "field",
             "LF": "Pi, screen, E-stop, hub USB", "LB": "ODrive, J11, hub"}

    def Plan(v, deck):
        """Rails first, then ducts, parts and the clamp, each at its footprint."""
        for kind in ("rail", "duct", "part", "clamp"):
            for s in solids:
                if s["deck"] == deck and s["kind"] == kind:
                    lines, size, rot = PlanLabel(s)
                    v.Box(*s["box"], fill=s["fill"], dashed=s["dashed"], stroke=0.15 if kind == "rail" else 0.25,
                          lines=lines, size=size, rot=rot, bold=kind != "duct")

    def Entries(v, deck):
        """A bar at the wall for each grommet on this deck, named in the frame band beside it: past
        its back end, or before its front end where that would meet the wall's name."""
        r = GrommetHole / 2
        for panel, u, _, key in CableEntries:
            wall, z0 = PanelWall[panel]
            if ("lower" if IsLower(panel) else "upper") != deck:
                continue
            if wall == "front":
                v.Box(-2.0, u - r, 0.0, u + r, fill="#000", stroke=0.1)
                sh.Text(v.X(F / 2) + 0.4, v.Y(u), short[key], size=1.0, anchor="middle", rot=-90, halo=True)
                continue
            if wall == "back":
                v.Box(BoxD, u - r, BoxD + 2.0, u + r, fill="#000", stroke=0.1)
                sh.Text(v.X(BoxD - F / 2) + 0.4, v.Y(u), short[key], size=1.0, anchor="middle", rot=-90, halo=True)
                continue
            b = 0.0 if wall == "left" else BoxW
            v.Box(u - r, b - 2.0 if wall == "left" else b, u + r, b if wall == "left" else b + 2.0,
                  fill="#000", stroke=0.1)
            a, width = u + r + 1.5, len(short[key]) * 0.55 * S   # the label's start and its length, real mm
            back = a + width < BoxD - F and (a > BoxD / 2 + 25 or a + width < BoxD / 2 - 25)
            sh.Text(v.X(a if back else u - r - 1.5), v.Y(F / 2 if wall == "left" else BoxW - F / 2) + 0.4,
                    short[key], size=1.0, anchor="start" if back else "end", halo=True)

    # ------------------------------------------------ upper deck plan
    up = View(sh, 10.0, PlanTop, BoxD, BoxW, S, down=True)
    up.Title("A  Upper deck, seen from above", "1/16 in aluminum plate on the mid ring; parts at true size. "
             "Not in the box: the ODrive (spin coater base), the Pi (operator panel)")
    PlanFrame(up, "upper plate %s x %s, part of the upper module" % (Mm(BoxD), Mm(BoxW)), upper=True)
    Plan(up, "upper")
    mega = [p for p in upper["logic"]["run"] if p[0] == "Mega"][0]
    yc = upper["logic"]["centre"]
    up.Box(mega[2] - 6.0, yc - 9.5, mega[2], yc + 9.5, fill=ZoneFill["log"], stroke=0.2)
    sh.Text(up.X(mega[2] - 7.0), up.Y(yc + 12) + 0.4, "USB", size=1.0, anchor="end")
    fx0, fx1 = upper["field"]["a0"], upper["field"]["a1"]
    # the field rail reaches the back run (issue #277), so its length is written in the field duct, at its back end
    sh.Text(up.X(fx1 - 2), up.Y(sum(UpRows["field duct"]) / 2) + 0.4, "field rail %d mm" % round(lengths["field"]),
            size=1.0, anchor="end", halo=True)
    for i, (a0, b0, a1, b1) in enumerate(CableSlots):
        up.Obround(a0, b0, a1, b1, stroke=0.35)
        sh.Text(up.X((a0 + a1) / 2), up.Y((b0 + b1) / 2) + 0.45, "slot %d" % (i + 1), size=1.05,
                anchor="middle", halo=True)
    Entries(up, "upper")
    walls = WallParts()                      # over the deck, on the walls and the lid ring (issue #571): outlines only
    for name, b in walls:
        if name.startswith("driver"):
            up.Box(b[0], b[1], b[3], b[4], fill="none", dashed=True, stroke=0.3)
            sh.Text(up.X(b[0] + 7.0), up.Y((b[1] + b[4]) / 2), name, size=1.0, anchor="middle", rot=-90, halo=True)
        elif name == "the outlet fan":
            up.Box(b[0], b[1], b[3], b[4], fill="none", dashed=True, stroke=0.3,
                   lines=["outlet fan, on the wall"], size=1.0)
    up.DimH(0, BoxD, up.Bottom, "18 in (457 mm)")
    up.DimV(0, BoxW, BoxD, "%s in (%s mm)" % (Mm(BoxW / 25.4), Mm(BoxW)))

    # ------------------------------------------------ lower deck plan
    lo = View(sh, 150.0, PlanTop, BoxD, BoxW, S, down=True)
    lo.Title("B  Lower deck, upper deck lifted off", "1/16 in aluminum base plate, bonded to PE")
    PlanFrame(lo, "parts inside the bottom ring, %s x %s mm" % (Mm(BoxD - 2 * F), Mm(BoxW - 2 * F)))
    Plan(lo, "lower")
    # the 110 VAC compartment's edge: a line on the deck, no wall (ADR-0013)
    sh.Add('<path d="M%s %s L%s %s L%s %s" fill="none" stroke="%s" stroke-width=".6" '
           'stroke-dasharray="2.4 1.2"/>'
           % (Fmt(lo.X(BoxD - F)), Fmt(lo.Y(MainsZoneY)), Fmt(lo.X(MainsZoneX)), Fmt(lo.Y(MainsZoneY)),
              Fmt(lo.X(MainsZoneX)), Fmt(lo.Y(BoxW - F)), TolRed))
    gu = DoorGland[0]
    lo.Box(BoxD - F, gu - DoorGland[2] / 2, BoxD, gu + DoorGland[2] / 2, fill="#fff", stroke=0.3)
    sh.Text(lo.X(BoxD) + 1.5, lo.Y(gu) + 0.5, "door 110 V", size=1.1, rot=-90, anchor="middle")
    r110 = LowerRails()["110 V"]
    sh.Text(lo.X(BoxD - F - 2.0), lo.Y(MainsZoneY + 7.0) + 0.5,
            "110 VAC, no wall", size=1.3, anchor="end", weight="bold", fill=TolRed)
    for nm, ib in InletSolids(False):  # over X0 and the bottom ring, so drawn dashed
        lo.Box(ib[0], ib[1], ib[3], ib[4], fill="none", dashed=nm in ("body", "C14 end"),
               stroke=0.3 if nm in ("body", "C14 end") else 0.2)
    iu = MainsCuts[InletName][0][0]
    sh.Text(lo.X(BoxD) + 1.5, lo.Y(iu) + 0.5, "inlet, 15 A breaker", size=1.2, rot=-90, anchor="middle")
    for nm, b in walls:
        if nm.startswith("supply fan"):
            lo.Box(b[0], b[1], b[3], b[4], fill="none", dashed=True, stroke=0.3, lines=[nm], size=1.0)
    lo.Box(PsuVentSpan[0], BoxW, PsuVentSpan[1], BoxW + 2.0, fill="#fff", dashed=True, stroke=0.2)
    Entries(lo, "lower")

    # ------------------------------------------------ elevations
    RailFill, ClipFill = "#888888", "#FFFFFF"

    def Elevation(v, depth):
        """Every solid seen from the front (depth "x": a = y) or from the right wall (depth "y": a = x,
        so the front stays at the left, under the plan), painted farthest first: DIN rails dark,
        printed clips white and dashed."""
        if depth == "x":
            order = lambda t: -t["box"][0]       # the front face nearest
        else:
            order = lambda t: t["box"][3]        # the right wall's side nearest
        for s in sorted(solids, key=order):
            x0, y0, x1, y1 = s["box"]
            a0, a1 = (y0, y1) if depth == "x" else (x0, x1)
            base = LoDeck if s["deck"] == "lower" else UpDeck
            if s["kind"] == "rail":
                v.Box(a0, base, a1, base + DinRailH, fill=RailFill, stroke=0.12)
                continue
            z = base + (DinRailH if s["mount"] in ("rail", "clip") else 0.0)
            if s["mount"] == "clip":
                v.Box(a0, z, a1, z + Clip, fill=ClipFill, dashed=True, stroke=0.15)
                z += Clip
            v.Box(a0, z, a1, base + s["top"], fill=s["fill"], dashed=s["dashed"], stroke=0.2)

    def Tag(v, a, z, lines, size=1.1, rot=0):
        """A label over an elevation, in the middle of what shows of a part."""
        for i, s2 in enumerate(lines):
            off = (i - (len(lines) - 1) / 2) * size * 1.18
            if rot:
                sh.Text(v.X(a) + off + size * 0.35, v.Y(z), s2, size=size, anchor="middle", rot=rot, halo=True)
            else:
                sh.Text(v.X(a), v.Y(z) + off + size * 0.35, s2, size=size, anchor="middle", halo=True)

    def Mid(rail, key=None):
        """Centre of a rail's run, or of its parts whose key or label is `key`, along the rail."""
        p = [q for q in rail["run"] if key is None or key in q[:2]]
        return (p[0][2] + p[-1][3]) / 2

    lower = LowerRails()
    fr = View(sh, 10.0, ElevTop, BoxW, BoxH, S)
    fr.Title("C  End view from the front", "front rails left off; heights, DIN rails dark grey")
    SectionFrame(fr, BoxW)
    Elevation(fr, "x")
    Tag(fr, lower["fuses"]["centre"], LoDeck + 31, ["FB1, FB2"])
    Tag(fr, lower["24 V"]["centre"], LoDeck + 45, ["K2, K3", "24 V rail"])
    cover = SupplyCover()
    Tag(fr, (cover["box"][1] + cover["box"][3]) / 2, LoDeck + 44, ["24 V supply's cover", "fans at its right"])
    Tag(fr, upper["field"]["centre"], UpDeck + 21, ["UK 2.5 B", "42 on rail"])
    Tag(fr, upper["logic"]["centre"], UpDeck + 34, ["Mega", "35 + 17.5"])
    Tag(fr, upper["SSR"]["a0"] / 2 + upper["SSR"]["a1"] / 2, UpDeck + 66, ["SSRs behind"], size=1.0)
    Tag(fr, upper["drivers"]["centre"], UpDeck + 50, ["TB6600s", "68 + clip 10 + rail 7.5"], size=1.15)
    Tag(fr, sum(UpRows["motor duct"]) / 2, UpDeck + 19, ["motor duct"], size=1.0, rot=-90)
    Tag(fr, (ShieldBarBox()[1] + ShieldBarBox()[3]) / 2, UpDeck + 22, ["shield bar"], size=1.0, rot=-90)
    for name, b in walls:
        if name.startswith("driver"):
            fr.Box(b[1], b[2], b[4], b[5], fill="none", dashed=True, stroke=0.3)
            Tag(fr, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2 - 8, [name + ","  , "hung from the lid ring"], size=1.0)
    fr.DimV(LoDeck, UpPlate0, BoxW, "%s mm lower" % Mm(UpPlate0 - LoDeck))
    fr.DimV(UpDeck, TopIn, BoxW, "%s mm upper" % Mm(round(TopIn - UpDeck, 1)))
    sh.Text(fr.X(upper["drivers"]["centre"]), fr.Y(UpDeck + 92) + 0.4,
            "%d mm over the drivers for the top-face wires" % round(room), size=1.15, anchor="middle", halo=True)
    sh.Text(fr.X(56), fr.Y(MidF0 + F / 2) + 0.45, "mid ring", size=1.1, anchor="middle", halo=True)
    sh.Text(fr.X(BoxW / 2), fr.Y(TopIn + F / 2) + 0.45,
            "lid ring: off alone (4 screws) or with the upper module", size=1.15, anchor="middle",
            halo=True)
    sh.Text(fr.X(2), fr.Y(0) + 2.4, "LEFT", size=1.2, weight="bold")
    sh.Text(fr.X(BoxW / 2), fr.Y(0) + 2.4, "base plate under the frame", size=1.1, anchor="middle")
    sh.Text(fr.X(BoxW - 2), fr.Y(0) + 2.4, "RIGHT", size=1.2, weight="bold", anchor="end")

    # Seen from the right wall, projected from plan B above it: the 24 V supply's cover, the 110 V rail and the
    # motor duct stand nearest and hide the fuse modules, the field terminals and the Mega.
    sd = View(sh, 150.0, ElevTop, BoxD, BoxH, S)
    sd.Title("D  Side view from the right", "right rails left off; nearer parts hide farther ones")
    SectionFrame(sd, BoxD)
    Elevation(sd, "y")
    mainsDuct = [s["box"] for s in solids if s["kind"] == "duct" and s["mains"]][0]
    clamp = ShieldBarBox()
    Tag(sd, (cover["box"][0] + cover["box"][2]) / 2 + 40, LoDeck + 42, ["24 V supply's cover"])
    Tag(sd, (mainsDuct[0] + mainsDuct[2]) / 2, LoDeck + 12.7, ["mains"], size=1.0, rot=-90)
    for label, z in (("PE", 30), ("X1", 30), ("K1", 60), ("F0", 55), ("X0", 30)):
        Tag(sd, Mid(lower["110 V"], label), LoDeck + z, [label])
    # the strips of the 5 V PSU and FB1 that show over the 42 mm terminal blocks
    Tag(sd, Mid(lower["110 V"], "X0"), LoDeck + 45.7, ["5 V PSU behind"], size=0.9)
    Tag(sd, (Mid(lower["110 V"], "PE") + Mid(lower["110 V"], "X1")) / 2, LoDeck + 46.3, ["FB1 behind"], size=0.9)
    Tag(sd, (upper["drivers"]["a0"] + clamp[0]) / 2, UpDeck + 19, ["motor duct"])
    Tag(sd, (clamp[0] + clamp[2]) / 2, UpDeck + 7, ["shield bar, nearest"], size=1.0)
    for key, label, a0, a1 in upper["drivers"]["run"]:
        Tag(sd, (a0 + a1) / 2, UpDeck + 70, [label], size=1.4)
    Tag(sd, upper["SSR"]["centre"], UpDeck + 60, ["SSRs"])
    Tag(sd, BackRunX, UpDeck + 19, ["back run"], size=1.0, rot=-90)
    for name, b in walls:
        if name.startswith("supply fan"):
            sd.Box(b[0], b[2], b[3], b[5], fill="none", dashed=True, stroke=0.3, lines=[name + ",", "this side"], size=1.0)
        elif name != "a motor socket's place":
            sd.Box(b[0], b[2], b[3], b[5], fill="none", dashed=True, stroke=0.3)
    fan = dict(walls)["the outlet fan"]
    Tag(sd, (fan[0] + fan[3]) / 2, fan[5] - 9, ["outlet fan, this side"], size=1.0)
    Tag(sd, (HungDrivers[0][1][0] + HungDrivers[0][1][3]) / 2, HungDrivers[0][1][5] - 32, ["drivers 9, 10: places"], size=1.0,
        rot=-90)
    sd.DimV(0, BoxH, BoxD, "11 in (279 mm)")
    sh.Text(sd.X(2), sd.Y(0) + 2.4, "FRONT", size=1.2, weight="bold")
    sh.Text(sd.X(BoxD - 2), sd.Y(0) + 2.4, "BACK", size=1.2, weight="bold", anchor="end")

    # ------------------------------------------------ legend and notes
    cx = 291.0
    sh.Text(cx, 26.0, "Zones", size=2.2, weight="bold")
    zones = [(ZoneFill["110"], "110 VAC and the 24 V supply"), (ZoneFill["24"], "24 V distribution and DC-DC"),
             (ZoneFill["drv"], "drives"), (ZoneFill["log"], "logic and SSRs"),
             (ZoneFill["fld"], "field terminals"), (ZoneFill["frame"], "2020 frame (posts darker)"),
             (LidFill, "lid ring, lifts off"), (PlateFill, "1/16 in aluminum plate, edge-on"),
             ("#888888", "DIN rail, 7.5 tall (elevations)")]
    for i, (fill, lab) in enumerate(zones):
        y = 29.5 + i * 3.0
        sh.Add('<rect x="%s" y="%s" width="5" height="2.2" fill="%s" stroke="#000" stroke-width=".2"/>'
               % (Fmt(cx), Fmt(y - 1.7), fill))
        sh.Text(cx + 6.4, y, lab, size=1.5)
    y = 29.5 + len(zones) * 3.0
    sh.Add('<rect x="%s" y="%s" width="5" height="2.2" fill="#fff" stroke="#000" stroke-width=".25"/>'
           % (Fmt(cx), Fmt(y - 1.7)))
    sh.Text(cx + 6.4, y, "solid outline: measured or datasheet", size=1.5)
    y += 3.0
    sh.Add('<rect x="%s" y="%s" width="5" height="2.2" fill="#fff" stroke="#000" stroke-width=".25" '
           'stroke-dasharray="1.2 .7"/>' % (Fmt(cx), Fmt(y - 1.7)))
    sh.Text(cx + 6.4, y, "dashed: size assumed, measure", size=1.5)
    at = {k: Mm(u) for _, u, _, k in CableEntries}
    if LowBayEntry > LowBayParts:
        bay = ["The lower grommets set the lower bay:",
               "its %s mm ring needs a %s mm window between" % (Mm(RingOD), Mm(LowBayEntry - 2 * F)),
               "the bottom and mid rings. %s alone" % LowTallest,
               "would set %s, which leaves %s (ADR-0011)." % (Mm(LowBayParts), Mm(LowBayParts - 2 * F))]
    else:
        bay = ["%s, the tallest lower part," % LowTallest,
               "sets the lower bay: %s + %s." % (Mm(LowBayParts - PartClear), Mm(PartClear))]
    notes = [
        ("Mounting", [
            "Every part stands on a 7.5 mm DIN rail; parts",
            "without DIN feet add a printed clip, 10 mm.",
            "TB6600s stand on their 96 x 28 base, ears",
            "88 apart across the rail, fins vertical. The",
            "24 V supply is a bare board on %s standoffs" % Mm(Psu.Value("Standoff")),
            "under a screwed-down printed cover. The Mega",
            "lies along its rail, USB jack to the front",
            "grommet; the SSR sockets stand across their",
            "own short rail."]),
        ("Height budget (mm)", [
            "base plate %s, lower bay %s, upper plate %s,"
            % (Mm(BasePlateT), Mm(LowBay), Mm(UpPlateT)),
            "rail %s + clip 10 + drivers 68, wire room %s,"
            % (Mm(DinRailH), Mm(round(room, 1))),
            "lid ring 20 = 279.4."] + bay),
        ("Build and access", [
            "Two modules, like a platform-framed house.",
            "Lower: base plate, bottom ring and lower",
            "posts; stages 3 and 4 run on it alone.",
            "Upper: mid ring, upper plate, upper posts",
            "and lid ring, built and wired on the bench,",
            "then set on 4 studs in the lower posts that",
            "locate the decks. Inter-deck wires cross on",
            "pluggable terminals. Frame: sheet 4."]),
        ("Heat and cables", [
            "Air (ADR-0044): in by slots in the top and left",
            "panels, out by an 80 mm fan upper right (F1-%d)" % FanFuse,
            "and two %s mm lower right (F1-%d). Seven 50 mm" % (Mm(Psu.FanSize), LowFanFuse),
            "grommets (ADR-0031): upper left x %s (strip" % at["UL"],
            "beams) and %s (A, U), upper front (USB, GPIO)," % at["ULM"],
            "upper right (6 motors), upper back (field), lower",
            "front (Pi, screen, E-stop, hub USB), lower back",
            "(ODrive, the sensor hub's cables).",
            "Mains in at the back wall behind the 110 V rail, the",
            "inlet's body over X0 (dashed); the 110 V door cable",
            "beside it by an M20 gland; no wall (ADR-0013)."]),
        ("Sizes: along x across x high (mm)", [
            "TB6600 28 x 96 x 68, measured. The 24 V supply's",
            "board: %s. From the listings: K1 HC1-63" % SupplyText(),
            "36 x 82 x 65; K2, K3: 53.5 x 90 x 56.7 (datasheet); FB1",
            "and FB2 153 x 48 x 43; uxcell bar 20 x 78 x",
            "53; SSR 6.1 x 88 x 71 (41F-1Z socket);",
            "UK 2.5 B 6.2 x 42.5 x 42; 5 V and servo DDR-30G-5",
            "35 x 90 x 54.5 (datasheet); Mega 99 x 53 (A000067);",
            "12 V DC-DC 52.5 x 90 x 54.5 (datasheet). Assumed",
            "(dashed): F0, F3, PE blocks, end clamps, shield bar,",
            "GB heights, Mega height, sensor hub; add the rail."]),
        ("Layout 3b (ADR-0010)", [
            "From the CP-SAT packing study: %s" % "{:,}".format(wireDrawn),
            "conductor-mm as drawn (%s at the study's" % "{:,}".format(wireStudy),
            "%s bay; wires before #570), %s by hand." % (Mm(LowBayParts), "{:,}".format(HandWire)),
            "Each block centre is held to layout3b_build",
            ".json; no box overlaps another, and no plate",
            "slot lies over the mains (y %s and up)." % Mm(MainsZoneY)]),
    ]
    y += 4.6
    for head, lines in notes:
        sh.Text(cx, y, head, size=1.75, weight="bold")
        y += 2.4
        for s2 in lines:
            sh.Text(cx, y, s2, size=1.45)
            y += 1.95
        y += 1.1
    if y > 186.0:
        raise ValueError("sheet 3 notes run into the title block (y %.1f)" % y)
    TitleBlock(sh, 288, 186, 60, 21.5, [
        "Packing study",
        "Sheet 3. Legal, landscape, 100 %. Scale 1:3.5.",
        "Layout 3b (ADR-0010), 2026-10-17; 13.5 in wide",
        "for the measured PSU (ADR-0018), 2026-10-21;",
        "air, inlet and kept places (ADR-0044), 2026-12-23.",
        "Frame and plates: sheet 4. Measure dashed sizes.",
    ])
    return sh


# ---------------------------------------------------------------- sheet 4: frame and deck plates

def RailProfile():
    """Simplified 2020 outline in rail-local (u right, v down from the top face): four slots
    drawn from SlotOpen, SlotLip, SlotCavity and SlotDepth."""
    lo, hi = 10 - SlotOpen / 2, 10 + SlotOpen / 2
    c0, c1 = 10 - SlotCavity / 2, 10 + SlotCavity / 2
    web = 1.2                      # cavity floor stops short of the core corners: the webs
    k0, k1 = SlotDepth + web, 20 - SlotDepth - web
    top = [(0.0, 0.0), (lo, 0.0), (lo, SlotLip), (c0, SlotLip), (c0, 3.0), (k0, SlotDepth),
           (k1, SlotDepth), (c1, 3.0), (c1, SlotLip), (hi, SlotLip), (hi, 0.0)]
    pts = []
    for k in range(4):
        side = top
        for _ in range(k):
            side = [(20 - v, u) for u, v in side]
        pts += side
    return pts


def Bracket(v, a, b, da, db):
    """Corner bracket glyph: right angle at (a, b), legs 18 mm along da and db (+1 or -1)."""
    v.Poly([(a, b), (a + 18 * da, b), (a, b + 18 * db)], fill=BracketFill, stroke=0.2)


def ModuleBrace(sh, x, y0, y1, label):
    """Bracket left of an elevation that names the module between paper y0 (top) and y1."""
    sh.Wire([(x + 1.0, y0 + 0.3), (x, y0 + 0.3), (x, y1 - 0.3), (x + 1.0, y1 - 0.3)], "sg")
    sh.Text(x - 0.6, (y0 + y1) / 2, label, size=1.2, anchor="middle", rot=-90, weight="bold")


def FrameElevation(sh, v, span, fromFront):
    """The frame seen from the right side (span = BoxD, the front at the left, under the plates) or
    from the front (span = BoxW)."""
    F = Frame
    dash = ' stroke-dasharray="1 .6"'
    railLen = RingShort if fromFront else RingLong
    v.Box(0, 0, span, LoDeck, fill=PlateFill, stroke=0.1)
    for a0 in (0.0, span - F):
        v.Box(a0, LoDeck, a0 + F, MidF0, fill=PostFill, stroke=0.25)
        v.Box(a0, UpDeck, a0 + F, TopIn, fill=PostFill, stroke=0.25)
    v.Box(F, LoDeck, span - F, LoDeck + F, fill=ZoneFill["frame"], stroke=0.25,
          lines=["bottom ring %s" % Mm(railLen)], size=1.25, bold=False)
    v.Box(0, MidF0, span, UpPlate0, fill=ZoneFill["frame"], stroke=0.25)
    v.Box(0, UpPlate0, span, UpDeck, fill=PlateFill, stroke=0.1)
    v.Box(0, TopIn, span, BoxH, fill=LidFill, stroke=0.25)
    if fromFront:
        # the long rails of the mid and lid rings, end-on at the corners
        for a0 in (0.0, span - F):
            v.Box(a0, MidF0, a0 + F, UpPlate0, fill=ZoneFill["frame"], stroke=0.25)
            v.Box(a0, TopIn, a0 + F, BoxH, fill=LidFill, stroke=0.25)
    sh.Text(v.X(span / 2), v.Y(MidF0 + F / 2) + 0.45,
            "mid ring %s%s" % (Mm(railLen if fromFront else BoxD),
                               "" if fromFront else ": the upper module's platform"),
            size=1.25, anchor="middle")
    sh.Text(v.X(span / 2), v.Y(TopIn + F / 2) + 0.45,
            "lid ring %s%s" % (Mm(railLen if fromFront else BoxD),
                               "" if fromFront else ": off alone with 4 screws"),
            size=1.25, anchor="middle")
    for a0, da in ((F, 1), (span - F, -1)):
        Bracket(v, a0, LoDeck + F, da, 1)       # bottom ring to lower post
        Bracket(v, a0, MidF0, da, -1)           # lower post to mid ring: holds the modules
        Bracket(v, a0, UpDeck, da, 1)           # upper post, rail leg on the plate
    for a in (F / 2, span - F / 2):
        sh.Text(v.X(a) + 0.45, v.Y((LoDeck + MidF0) / 2), "lower post %s" % Mm(LowPostL),
                size=1.15, anchor="middle", rot=-90)
        sh.Text(v.X(a) + 0.45, v.Y((UpDeck + TopIn) / 2), "upper post %s" % Mm(UpPostL),
                size=1.15, anchor="middle", rot=-90)
        # locating stud: lower post top, through the mid ring and the plate, into the upper post
        rs = float(PostThread[1:]) / 2
        v.Box(a - rs, MidF0 - StudLow, a + rs, UpDeck + StudSock, fill="#444444", stroke=0.1)
        # lid screw into the upper post top
        lidD, lidH = SocketHead[LidScrew[0]]
        v.Box(a - lidD / 2, BoxH, a + lidD / 2, BoxH + lidH, fill="#fff", stroke=0.2)
        sh.Wire([(v.X(a), v.Y(BoxH)), (v.X(a), v.Y(BoxH - 35))], "sg", dash)
    for a in sorted(set((y if fromFront else x) for x, y in FootCentres)):
        # foot: an M5 through the plate into a kit sliding T-nut in the long bottom rail's bottom slot
        v.Box(a - FootD / 2, -8, a + FootD / 2, 0, fill="#fff", dashed=True, stroke=0.2)
        sh.Wire([(v.X(a), v.Y(-8)), (v.X(a), v.Y(LoDeck + SlotDepth))], "sg", dash)
    # the PE bond screws' heads (BondHoles()): each rail in the near or far wall of the view, the posts in profile
    for nm, (x, y, z), d in BondHoles():
        a, da, across = (y, d[1], x) if fromFront else (x, d[0], y)
        if "post" not in nm and not (across < F if fromFront else across > BoxW - F):
            continue
        if fromFront and "post" in nm:
            continue                      # end-on over the post's label here; the side view shows them
        if da:
            v.Box(min(a, a + da * BondHeadOut), z - HeadM5 / 2, max(a, a + da * BondHeadOut), z + HeadM5 / 2,
                  fill="#000", stroke=0.1)
        else:
            v.Box(a - HeadM5 / 2, min(z, z + d[2] * BondHeadOut), a + HeadM5 / 2, max(z, z + d[2] * BondHeadOut),
                  fill="#000", stroke=0.1)
    ModuleBrace(sh, v.X0 - 3.2, v.Y(MidF0), v.Y(0), "LOWER MODULE")
    ModuleBrace(sh, v.X0 - 3.2, v.Y(BoxH), v.Y(MidF0), "UPPER MODULE")


def BuildFrame():
    sh = Sheet("RMR control panel frame and deck plates")
    DrawFrame(sh, "RMR control panel: frame and deck plates",
              "2020 frame %s x %s x %s mm (inside %s) in two modules, on two 1/16 in 5052 "
              % (Mm(BoxD), Mm(BoxW), Mm(BoxH), Envelope) +
              "deck plates, with 1/8 in acrylic walls. Views 1:5, detail E 2:1, printed at 100 %. Millimetres.")
    S = 5.0
    F = Frame

    # ------------------------------------------------ the two plates, from above
    for kind, x0, title, sub in [("base", 16.0, "A  Base plate, lower deck", "deck_base_plate.dxf"),
                                 ("upper", 130.0, "B  Upper plate", "deck_upper_plate.dxf")]:
        v = View(sh, x0, 30.0, BoxD, BoxW, S, down=True)
        v.Title(title, sub)
        outline, holes, slots = PlateGeom(kind)
        v.Poly(outline, fill="#EEEEEE", stroke=0.3)
        sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#000" '
               'stroke-width=".18" stroke-dasharray="1 .6"/>'
               % (Fmt(v.X(F)), Fmt(v.Top(F, BoxW - F)), Fmt(RingLong / S), Fmt(RingShort / S)))
        for x, y in PostCentres:
            v.Box(x - F / 2, y - F / 2, x + F / 2, y + F / 2, fill="none", dashed=True, stroke=0.18)
        if kind == "base":
            for x, y in FootCentres:
                v.Hole(x, y, FootD, fill="none", stroke=0.15)
        for bar in BarsOn(kind):       # the ground bars: their holes are drilled at assembly, so not in the DXF
            b0, b1, b2, b3 = BarBox(bar)
            v.Box(b0, b1, b2, b3, fill="#fff", dashed=True, stroke=0.18)
            for hx, hy in BarHoles(bar):
                v.Hole(hx, hy, BarHoleD, stroke=0.15)
            if GroundBars[bar][3]:
                sh.Text(v.X((b0 + b2) / 2), v.Y((b1 + b3) / 2) + 0.45, bar, size=1.2, anchor="middle", weight="bold")
            else:
                sh.Text(v.X((b0 + b2) / 2) + 0.45, v.Y((b1 + b3) / 2), bar, size=1.2, anchor="middle", weight="bold",
                        rot=-90)
        for s in slots:
            v.Obround(*s)
        for i, (a0, b0, a1, b1) in enumerate(CableSlots if kind == "upper" else []):
            sh.Text(v.X((a0 + a1) / 2), v.Top(b0, b1) - 0.6, str(i + 1), size=1.3, anchor="middle",
                    weight="bold")
        for x, y, d in holes:
            v.Hole(x, y, d)
        if kind in PeStud:
            px, py = PeStud[kind]
            sh.Text(v.X(px) - 1.2, v.Y(py) + 0.45, "PE", size=1.2, anchor="end", weight="bold")
        ty = 0.75 * BoxW               # clear of the cable slots and the PE studs
        sh.Text(v.X(BoxD / 2), v.Y(ty) - 1.0, "5052-H32, 1/16 in: sheared and drilled", size=1.6,
                anchor="middle", weight="bold")
        sh.Text(v.X(BoxD / 2), v.Y(ty) + 1.4,
                "seen from above, front on the left; the DXF (y up) shows it from below", size=1.3,
                anchor="middle")
        sh.Text(v.X(BoxD / 2), v.Y(ty) + 3.2, "dashed: %s" %
                ("posts and bottom ring on the plate" if kind == "base"
                 else "upper posts on the plate, mid ring under it"), size=1.3, anchor="middle")
        xs = sorted(set(round(x, 1) for x, _, _ in holes) | {0.0, BoxD})
        ys = sorted(set(round(y, 1) for _, y, _ in holes) | {0.0, BoxW})
        v.OrdX(xs, v.Bottom)
        v.OrdY(ys, 0)
        v.DimV(0, BoxW, BoxD, Mm(BoxW))
        nRing = len(RingHoles())
        ringScr = {j: s for j, s, _, _ in ScrewFits()}
        thruScr = " or ".join(sorted({"%s x %d" % (t, L) for _, t, L, _, _ in ThroughScrews}))
        thruThread = ThroughScrews[0][1]
        owed = ("OWED before drilling: the DIN rails' slot width (an %s needs 5.2 or more) and the duct base's holes. "
                "An %s head stands %s under a rail's top face: check a clipped part's latch clears it"
                % (thruThread, thruThread, Mm(DinRailH - DinRailBaseT - SocketHead[thruThread][1])))
        tails = [length - sum(stack) - BasePlateT for _, _, length, stack, _ in ThroughScrews]
        floorGap = FootH - PlateSag(E5052, Nu5052, BasePlateT) - max(tails)
        hangGap = min((g for g, _, _ in HangGaps().values()), default=LowBay)
        openWin = OpenScrews()
        barHoles = "; ".join("%s (%s)" % (b, ", ".join("%s, %s" % (Mm(x), Mm(y)) for x, y in BarHoles(b)).replace(
            ", %s," % Mm(BarHoles(b)[1][0]), ") (%s," % Mm(BarHoles(b)[1][0]), 1)) for b in BarsOn(kind))
        barText = ["DRILL AT ASSEMBLY, %s%s (#26), the bar as the template%s: %s"
                   % (Dia, Mm(BarHoleD), " (spacing about %s, not measured)" % Mm(BarHoleSpan) if kind == "base" else "",
                      barHoles)]
        clampW = [w for w in openWin if w[0] == "shield bar"][0]
        clampLen = [math.ceil((ToothWasherT + UpPlateT + clampW[3]) * 10) / 10,
                    math.floor((ToothWasherT + UpPlateT + clampW[4]) * 10) / 10]
        if kind == "base":
            px, py = PeStud[kind]
            sched = ["%d x %s%s: %d take %s into kit sliding T-nuts in the bottom ring, from below; slide them in before "
                     "the ring closes" % (nRing, Dia, Mm(HoleRing), BaseRingScrews(),
                                          ringScr["base plate to bottom ring, from below"]),
                     "The %d under the feet (circles) take the foot screw instead, %s, into the same kit T-nuts. A plate with rev A's "
                     "corner holes or older foot holes is fine" % (len(FootCentres), ScrewName(FootScrew)),
                     "%s%s at (%s, %s): PE stud, M5 and a ring lug on bare metal, wired to GB2. "
                     "Drill through the acrylic template (sheet B's DXF plus this PE stud)" % (Dia, Mm(HoleM5), Mm(px), Mm(py)),
                     "DIN rail and duct holes from the final layout, %s%s: %s, plain nut below; the tails end %s mm "
                     "or more over the floor with the plate's sag (NutFits)"
                     % (Dia, Mm(HoleM5), thruScr, Mm(math.floor(floorGap * 10) / 10))] + LockLines + [
                     owed] + barText + [
                     "Ground bars, both plates (Square D PK7GTA): the kit's #8-32 x 0.68 in screws from above, tooth washer "
                     "under the bar, bare metal, a #8-32 nut below, %s;" % BarScrewTorque,
                     "wires %s, two of one size at most (sheet 2C); GB1 takes its wires from the front, GB2 from the left" % BarTorque,
                     "Before drilling GB1, check on the real bar that its wires clear the PE stud. GB2: no screw or wire tail "
                     "points into the mains duct beside it, and the duct's cover is on",
                     "The 24 V supply's standoffs and its cover's screws are not in this DXF: #581 gives them" + (" once the board is measured" if Psu.Assumed() else ""),
                     "THE PLATE IS ALREADY DRILLED for older rail places. Lay the rail in place first and reuse an old hole where a slot lands "
                     "on it. Otherwise keep 7.5 or more between hole centres, on another slot if needed. Never open an old hole into a slot "
                     "to make it meet: pick another rail slot. The same goes for GB1 and GB2"]
            sched = textwrap.wrap(" ".join([". ".join(sched[:3]) + ".", sched[3] + ".", " ".join(LockLines), owed + ".",
                                            " ".join(barText) + ".", " ".join(sched[-5:-3]) + ".",
                                            sched[-3] + ".", sched[-2] + "."]), 160) + textwrap.wrap(sched[-1] + ".", 160)
            if len(sched) > 13:
                raise ValueError("sheet 4's base plate notes take %d lines and run into view C" % len(sched))
        else:
            px, py = PeStud[kind]
            sched = ["%d x %s%s: the %s locating studs. %d x %s%s: %s into kit sliding T-nuts in the mid ring, slid "
                     "in before the ring closes"
                     % (len(PostCentres), Dia, Mm(HolePost), PostThread, nRing, Dia, Mm(HoleRing),
                        ringScr["upper plate to mid ring"]),
                     "%d slots %s wide, %s to %s from the edges: upper-post bracket screws, %s into the brackets' "
                     "second kit nuts, also in the mid ring. PE stud at (%s, %s)"
                     % (len(BracketSlots()), Mm(HoleRing), Mm(BracketSlotA), Mm(BracketSlotB),
                        ringScr["upper-post bracket leg through the upper plate"], Mm(px), Mm(py)),
                     "Template: cut this DXF from 1/8 in acrylic; drill, then nibble the slots to it.",
                     "DIN rail and duct holes from the final layout (OWED first: see A), %s%s: %s, plain nut and threadlocker below as in A, "
                     "%s mm or more from each end" % (Dia, Mm(HoleM5), thruScr, Mm(ScrewEnd)),
                     "of the run; the tails end %s mm or more over what stands below (HangGaps)"
                     % Mm(math.floor(hangGap * 10) / 10)] + [
                     "%s, so its nut clears the %s (RunScrewEnds)" % (ScrewEndText(u, lo, hi), why)
                     for u, _, lo, hi, why in ScrewEndRules()] + [
                     "Shield bar (not measured): M5, plain nut, tooth washer, the bar's foot + %s to + %s long (OpenScrews)"
                     % (Mm(clampLen[0]), Mm(clampLen[1]))] + barText + [
                     "Drill them with the plate off the box. GB3 stands over the 24 V supply's cover: first check for %s or more from the "
                     "plate's underside to the cover" % Mm(math.ceil(BarTails()[1] + PartClear)),
                     "Cable slots, round ends, edge trim:  " +
                     ";  ".join("%d: x %s-%s, y %s-%s" % (i + 1, Mm(a0), Mm(a1), Mm(b0), Mm(b1))
                                for i, (a0, b0, a1, b1) in enumerate(CableSlots)) +
                     ".  None over the 110 VAC compartment (y %s up)" % Mm(MainsZoneY),
                     "  ".join("%d: %s." % (i + 1, u) for i, u in enumerate(SlotUse))]
        sh.Lines(v.X(0), v.Y(v.Bottom) + 8.2, sched, size=1.3, lead=1.85)

    # ------------------------------------------------ the frame from the right and from the front
    sd = View(sh, 18.0, 133.0, BoxD, BoxH, S)
    sd.Title("C  Frame from the right side", "studs dark, screws dashed, PE bonds black")
    FrameElevation(sh, sd, BoxD, False)
    sd.DimV(LoDeck, UpPlate0, 300, "%s lower bay" % Mm(UpPlate0 - LoDeck))
    sd.DimV(UpDeck, TopIn, 300, "%s upper bay" % Mm(TopIn - UpDeck))
    sh.Text(sd.X(BoxD / 2), sd.Y(0) + 2.2, "base plate; feet add their height", size=1.2,
            anchor="middle")
    xL = sd.X(BoxD) + 1.0
    sh.Text(xL + 0.6, sd.Y(BoxH) - 3.0, "z", size=1.3, weight="bold")
    for z, dy in [(0.0, 1.3), (LoDeck, -0.25), (LoDeck + F, 0.45), (MidF0, 0.45), (UpPlate0, 1.3),
                  (UpDeck, -0.25), (TopIn, 0.45), (BoxH, 0.45)]:
        sh.Wire([(xL, sd.Y(z)), (xL + 1.6, sd.Y(z))], "sg")
        sh.Text(xL + 2.0, sd.Y(z) + dy, Mm(z), size=1.15)
    sd.DimH(0, BoxD, 0, Mm(BoxD), off=6.2)

    fr = View(sh, 140.0, 133.0, BoxW, BoxH, S)
    fr.Title("D  Frame from the front")
    FrameElevation(sh, fr, BoxW, True)
    sh.Text(fr.X(BoxW / 2), fr.Y((LoDeck + MidF0) / 2), "lower bay", size=1.3, anchor="middle")
    sh.Text(fr.X(BoxW / 2), fr.Y((UpDeck + TopIn) / 2), "upper bay", size=1.3, anchor="middle")
    fr.DimV(0, BoxH, BoxW, "279.4 (11 in)")
    fr.DimH(0, BoxW, 0, Mm(BoxW), off=6.2)

    # ------------------------------------------------ detail E: a plate on a ring rail, 2:1
    fits = {j: (scr, tip) for j, scr, tip, _ in ScrewFits()}
    de = View(sh, 240.0, 33.0, 26.0, 27.0, 0.5)
    de.Title("E  Plate on a ring rail", "2:1")
    prof = [(u, 20 - w) for u, w in RailProfile()]
    de.Poly(prof, fill=ZoneFill["frame"], stroke=0.25)
    de.Hole(10, 10, BoreD)
    top = 20 + UpPlateT
    de.Box(0, 20, 26, top, fill="#999999", stroke=0.25)
    de.Box(6.0, 20 - SlotLip - 3.5, 14.0, 20 - SlotLip, fill="#666666", stroke=0.2)
    scr, tipLen = fits["upper plate to mid ring"]
    tip = 20 - tipLen
    thread = RingThread()
    shank = float(thread[1:])
    headD, headH = SocketHead[thread]
    de.Box(10 - shank / 2, tip, 10 + shank / 2, top, fill="#BBBBBB", stroke=0.2)
    de.Box(10 - headD / 2, top, 10 + headD / 2, top + headH, fill="#BBBBBB", stroke=0.25)
    de.DimH(10 - SlotOpen / 2, 10 + SlotOpen / 2, 0, "%s opening" % Mm(SlotOpen), off=2.4)
    de.DimV(20 - SlotDepth, 20, 20, "%s slot" % Mm(SlotDepth), off=2.0)
    de.DimV(tip, 20, 0, "%s tip" % Mm(tipLen), right=False, off=2.0)
    de.DimV(20, top, 26, Mm(UpPlateT), off=2.0)
    sh.Text(de.X(22), de.Y(20 + UpPlateT / 2) + 0.42, "plate", size=1.1, anchor="middle")
    sh.Text(de.X(14.6), de.Y(top + 1.1) + 0.45, "%s socket head" % scr, size=1.2)
    # the screw (#BBBBBB) is drawn over the middle of the nut, so this label sits on the screw: black
    # (10.9:1), where white would be 1.9:1
    sh.Text(de.X(10), de.Y(20 - SlotLip - 1.75) + 0.4, "T-nut", size=1.0, anchor="middle")
    sh.Text(de.X(13), de.Y(3.6), "2020, simplified", size=1.1, anchor="middle", halo=True)
    sh.Lines(de.X(0), de.Y(-1) + 5.6, [
        "Euro 2020, 6 mm slot. Lip %s, bore %s (rail's drawing, 2026-12-11)." % (Mm(SlotLip), Mm(BoreD)),
        "Drawn %s deep; the drawing's %s core gives %s." % (Mm(SlotDepth), Mm(RailCore), Mm((Frame - RailCore) / 2)),
        "Base plate: the same joint upside down, from below."],
        size=1.2, lead=1.7)

    # ------------------------------------------------ notes beside the detail
    short = {"base plate to bottom ring, from below": "base plate",
             "upper plate to mid ring": "upper plate",
             "upper-post bracket leg through the upper plate": "bracket leg",
             "acrylic panel to the frame": "acrylic panel",
             "aluminum back panel to the frame": "back panel + washer",
             MountJoint("right"): "mount, right panel, spacer, head washers",
             "button head panel screw beside the mount member": "ISO 7380 button head beside the member",
             "mount bracket to a gantry member": "mount, gantry"}
    bond, _ = BondSummary()
    BondChecks()
    bf, bondDrill = BondFit(), float(BondScrew[0][1:]) - ThreadPitch[BondScrew[0]]

    def Bars(n):
        return "%d bar%s" % (n, "" if n == 1 else "s")

    nx = 300.0
    notes = [
        ("Two modules", [
            "Like a platform-framed house. Lower module:",
            "base plate, bottom ring, 4 lower posts. Upper",
            "module, built and wired on the bench: mid ring",
            "(the platform), upper plate, 4 upper posts",
            "standing on the plate, lid ring. It drops onto",
            "%d %s studs (%d long) in the lower post tops;" % (len(PostCentres), PostThread, round(StudL)),
            "each passes the mid ring and the plate into a",
            "%s%s socket in its upper post, so the decks" % (Dia, Mm(HolePost)),
            "line up within about 0.3 mm. 8 brackets from",
            "the lower posts to the mid ring hold it down."]),
        ("Joints", [
            "Corner brackets on the kit's M5 screws and",
            "sliding T-nuts, slid in before a joint closes:",
            "8 on the bottom ring, 8 lower posts to mid ring,",
            "4 in the mid ring, 8 upper posts (rail legs on",
            "the plate), 4 in the lid ring. Each plate,",
            "screwed every 97 mm or less, keeps its ring",
            "square: no diagonal braces."]),
        ("Screws, checked by ScrewFits()", [
            "Each stops 0.5 short of the slot floor and",
            "catches 3 or more threads of its T-nut (the",
            "plates' and bracket legs': kit sliding nuts):"] +
            ["%s: %s, tip %s" % (short[j], scr, Mm(t)) for j, (scr, t) in fits.items()] +
            ["Lid %s needs %s of end tap; feet %s." % (ScrewName(LidScrew), Mm(LidScrew[1] - Frame),
                                                       ScrewName(FootScrew))]),
        ("PE bonding", [
            "Anodize insulates: each rail is its own part.",
            "Drill %s%s, tap %s through both walls of the core" % (Dia, Mm(bondDrill), BondScrew[0]),
            "(2 x %s, %s threads); %s, ring lug, tooth washer." % (Mm(bf["wall"]), Mm(bf["threads"]),
                                                              ScrewName(BondScrew)),
            "Caliper the lug: over %s it falls short." % Mm(bf["lug max"]),
            "Black on C, D: posts facing along the side walls,",
            "the bottom ring's top, the mid and lid rings' under-",
            "side; from an end: sheet 6. The screw blocks its",
            "slot: slide the kit T-nuts in first.",
            "One 12 AWG home run per part to its",
            "module's bar: lower %d parts, %s; upper %d, %s."
            % (bond["lower"][0], Bars(bond["lower"][1]), bond["upper"][0], Bars(bond["upper"][1])),
            "Terminals: sheet 2C. DIN rails by their PE blocks,",
            "TB6600s under an ear screw. Measure each to PE",
            "at 0.2 to 10 A (IEC 60204-1 18.2.2)."]),
        ("Stiffness", [
            "%d kg on a plate, simply supported on its ring" % round(DeckLoadKg),
            "(Timoshenko Table 8): %.1f mm for 1/16 in 5052." % PlateSag(E5052, Nu5052, BasePlateT)]),
    ]
    y = 30.0
    for head, lines in notes:
        sh.Text(nx, y, head, size=1.7, weight="bold")
        y += 2.3
        for s2 in lines:
            sh.Text(nx, y, s2, size=1.35)
            y += 1.8
        y += 1.0

    # ------------------------------------------------ cut list, plates and panels
    tx = 216.0

    def Table(y, widths, rows, size=1.3, lead=2.25):
        w = sum(widths)
        sh.Wire([(tx, y), (tx + w, y)], "zl")
        for i, row in enumerate(rows):
            cx = tx
            for wd, cell in zip(widths, row):
                sh.Text(cx + 0.7, y + lead - 0.6, cell, size=size, weight="bold" if i == 0 else "normal")
                cx += wd
            y += lead
            sh.Wire([(tx, y), (tx + w, y)], "zl" if i == 0 or i == len(rows) - 1 else "sg")
        return y

    pieces, sticks = CutPieces(), NestSticks()
    sh.Text(tx, 126.0, "Cut list: 2020, 6 mm slot, from %s mm sticks (shop copy: sheet 6)" % Mm(StickL),
            size=1.7, weight="bold")
    y = Table(127.4, [27.0, 7.0, 11.0, 32.0], [["Part", "Qty", "Length", "Ends"]] +
              [[nm, str(n), Mm(L), ends] for nm, n, L, ends in pieces])
    plan = ["%d: %s" % (i + 1, " + ".join(Mm(L) for L in s)) for i, s in enumerate(sticks)]
    half = (len(plan) + 1) // 2
    sh.Lines(tx, y + 2.0, [
        "%d mm in %d pieces from %d sticks (kerf %s, one squaring cut each):"
        % (round(sum(n * L for _, n, L, _ in pieces)), sum(n for _, n, _, _ in pieces), len(sticks), Mm(Kerf)),
        "; ".join(plan[:half]) + ";",
        "; ".join(plan[half:]) + ".",
        "Cut equal parts against one stop: the plates set the squareness."],
        size=1.25, lead=1.75)
    y += 9.4
    nSheets = PanelNest()
    sheetOf = {name: sheet for sheet, parts in NestPlan().items() for name, _, _, _, _ in parts}
    sh.Text(tx, y + 2.0, "Plates and panels", size=1.7, weight="bold")
    rows = [["Part", "Nest sheet", "Size", "Material"]]
    rows += [[nm, sheetOf[nm], "%s x %s" % (Mm(BoxD), Mm(BoxW)), "5052, 1/16 in"]
             for nm in ("Base plate", "Upper plate")]
    rows += [[nm.split(":")[0], sheetOf[nm], "%s x %s" % (Mm(w), Mm(h)),
              "acrylic, 1/8 in" if mat == "acrylic" else "5052, 1/16 in"]
             for nm, n, w, h, mat, _ in EnclosurePanels()]
    rows.append(["%s x %d" % (RingName, len(CableEntries)), sheetOf[RingName],
                 "%s%s, bore %s" % (Dia, Mm(RingOD), Mm(GrommetSleeve - RingGrip)), "acrylic, 1/8 in"])
    y = Table(y + 3.4, [25.0, 14.0, 16.0, 20.0], rows, lead=2.0)
    nEntries = PanelChecks()
    web = min(CheckWebs(t)[0] for t in PanelDxfFiles().values())
    vents = TopVents()
    pending, hold = [], []
    open_ = [k for k, cut in MainsCuts.items() if cut is None]
    if open_:
        pending += ["the %s cut-out" % k for k in open_]
        hold.append("the back panel template")
    walls = ["%s %s" % ("lower" if IsLower(p) else "upper", PanelWall[p][0]) for p, _, _, _ in CableEntries]
    sides = ", ".join(("two " if walls.count(w) == 2 else "") + w
                      for i, w in enumerate(walls) if w not in walls[:i])
    text = ("CUT NO PANEL YET: the 24 V board's sizes are ASSUMED (tools/psu_board.py). " if Psu.Assumed() else "") + (
        "Acrylic panels on %d sheets of 24 x 18 in, each inside the %s x %s laser bed: one DXF per "
        "sheet, panels_acrylic_1.dxf to _%d.dxf. The aluminum lower back panel carries the inlet and the door "
        "cable's M20 gland "
        "(every mains part sits on metal); drill and nibble it through "
        "panel_lower_back_template.dxf, cut from the spare sheet. Each part is drawn from outside: "
        "u along x (front at 0) or y (left at 0), v up; turn it over to match. Screws %s%s on the "
        "slot centre lines, %s from each post end, ring screws at an even pitch, except the lower front and "
        "back panels: they start at z %s, clear of the gantry's lower members, with their bottom post screws "
        "at z %s and no ring screw; the upper right panel's bottom post screws pass the gantry mount brackets in "
        "%s x %s vertical slots, and the %d screws beside the right gantry member are ISO 7380 button heads "
        "(sheet 5); the top has 8 "
        "into the lid ring and %s%s over each lid screw. Vents: %d slots %s x %s on %s over the "
        "TB6600s and drivers 9 and 10's places. The left panels' slots and a fan in each right panel "
        "make the rest of the air path (ADR-0044). Cable entries: %d desk grommets in %s%s holes (%s), each held by a %s%s acrylic "
        "ring pressed onto its sleeve behind the wall; caliper one grommet before cutting. Q0 is "
        "the inlet's own 2-pole breaker (Schurter DF11). Read back from the DXFs: least web %s mm (%s "
        "needed). Order list: bom_frame.csv."
        % (nSheets, Mm(LaserBed[0]), Mm(LaserBed[1]), nSheets, Dia, Mm(HoleM5), Mm(PostScrewIn),
           Mm(LowerTrim), Mm(LowEndScrewZ), Mm(HoleM5), Mm(MountSlotL), len(ButtonScrews()), Dia, Mm(LidAccess), len(vents), Mm(VentW), Mm(vents[0][3] - vents[0][1]), Mm(VentPitch),
           nEntries, Dia, Mm(GrommetHole), sides, Dia, Mm(RingOD), Mm(web), Mm(PanelWeb)))
    if pending:
        text += (" NOT CUT YET, placeholders until the owner's data: %s. Hold the %s until then."
                 % (", ".join(pending), " and ".join(hold)))
    sh.Lines(tx, y + 2.0, textwrap.wrap(text, 118), size=1.2, lead=1.65)

    # ------------------------------------------------ assembly and title
    ax = 296.0
    sh.Text(ax, 126.0, "Assembly", size=1.7, weight="bold")
    steps = [
        ["Caliper a grommet before cutting:" if LowBayEntry > LowBayParts else
         "Measure the tallest part before cutting:",
         "the %s sets the lower posts (%s). Measure"
         % ("lower grommet's ring" if LowBayEntry > LowBayParts else "tallest lower part", Mm(LowPostL)),
         "the first stick and a bracket leg, then rerun", "ScrewFits()."],
        ["Cut the list, equal parts against one stop.", "Tap and drill the ends; drill and tap one",
         "bond hole in every rail."],
        ["Lower module: feet and lower posts on the", "base plate, bottom ring on brackets, plate",
         "screws from below, studs in with threadlocker,", "GB1 and GB2 and the PE stud."],
        ["Build the lower deck, every 110 VAC terminal", "finger-safe or covered (ADR-0013); bond and",
         "measure it."],
        ["Upper module, on the bench: mid ring on its", "corner brackets, upper plate on it, upper",
         "posts over the stud holes (a loose stud as a", "pin) with their brackets, then the lid ring.",
         "GB3 to GB5 and the PE stud; wire it."],
        ["Set it on the studs; 8 brackets to the lower", "posts; plug the inter-deck terminals; clamp",
         "the PE link; measure; panels last."]]
    y = 128.6
    for i, lines in enumerate(steps):
        sh.Text(ax, y, "%d" % (i + 1), size=1.3, weight="bold")
        sh.Lines(ax + 2.6, y, lines, size=1.3, lead=1.8)
        y += 1.8 * len(lines) + 0.5
    TitleBlock(sh, 288, 186, 60, 21.5, [
        "Frame and deck plates",
        "Sheet 4. Legal, landscape, 100 %.",
        "Views 1:5, detail E 2:1. Revised 2026-12-23.",
        "Two modules. Design, not yet built.",
        "DXFs: both deck plates, panel sheets, template.",
    ])
    return sh


FrameBrackets = 8 + 8 + 4 + 8 + 4  # bottom ring, lower posts to mid ring, mid ring, upper posts, lid ring


def BuildGantry():
    sh = Sheet("RMR control box in the gantry")
    g = GantryChecks()
    fits = {j: (scr, tip) for j, scr, tip, _ in ScrewFits()}
    F, S, t, tb = Frame, 5.0, BracketLegT, BasePlateT
    z = {(w, n): m0 for w in ("front", "back", "right") for n, m0, _ in MemberBands(w)}
    zMid, zTop, zCtr = z[("front", "middle")], z[("front", "top")], z[("back", "center")]
    zBench, zLow = -FootH, Frame - FootH
    lift, boxTop = g["lift"], g["box top"]
    mnt = g["mounts"]["right"]
    zRm, zs = z[("right", "middle")], MountScrewZ
    zm = zs - BracketHoleIn                       # the right middle member's top face
    sp = mnt["spacer"]
    play = MountPlay["right"]
    DrawFrame(sh, "RMR control box: mount in the gantry",
              "The box stands on its rubber feet, the gantry on the bench. Two cast corner brackets hold it to the "
              "gantry's right middle member; it comes out by lifting %s and sliding forward under the front middle "
              "member. Views 1:5, detail C 1:1, printed at 100 %%. Millimetres; z up from the base plate's "
              "underside, h up from the bench (h = z + %s)." % (Mm(round(lift, 1)), Exact(FootH)))
    span = zTop + F - zBench + 6.0
    panelFill, rubber = "#DDDDDD", "#555555"

    def Heads(v, a0, a1, zz):
        for q in sorted(set(round(x, 2) for x in zz)):
            v.Box(min(a0, a1), q - HeadM5 / 2, max(a0, a1), q + HeadM5 / 2, fill="#BBBBBB", stroke=0.12)

    def Member(v, a0, m, label=None, left=False):
        v.Poly([(a0 + u, m + F - vv) for u, vv in RailProfile()], fill=ZoneFill["frame"], stroke=0.2)
        if label:
            if left:
                sh.Text(v.X(a0) - 1.0, v.Y(m + F / 2) + 0.45, label, size=1.2, anchor="end")
            else:
                sh.Text(v.X(a0 + F) + 1.0, v.Y(m + F / 2) + 0.45, label, size=1.2)

    def H(q):
        return Mm(round(q + FootH, 1))

    # ------------------------------------------------ A: from the right side, front on the left
    va = View(sh, 62.0, 30.0, BoxD, span, S, b0=zBench)
    va.Title("A  Box in the gantry, from the right side", "front on the left; the right members in front, outlined")
    va.Line([(-90, zBench), (BoxD + 90, zBench)], "zl")
    sh.Text(va.X(BoxD + 88), va.Y(zBench) + 2.0, "bench, h 0", size=1.2, anchor="end")
    va.Box(0, 0, BoxD, LoDeck, fill=PlateFill, stroke=0.1)
    va.Box(0, LoDeck, BoxD, MidF0, fill="#F6F6F6", stroke=0.2, lines=["lower module"], size=1.3)
    va.Box(0, MidF0, BoxD, UpPlate0, fill=ZoneFill["frame"], stroke=0.2)
    va.Box(0, UpPlate0, BoxD, UpDeck, fill=PlateFill, stroke=0.1)
    va.Box(0, UpDeck, BoxD, TopIn, fill="#F6F6F6", stroke=0.2, lines=["upper module"], size=1.3)
    va.Box(0, TopIn, BoxD, BoxH, fill=LidFill, stroke=0.2)
    va.Box(0, BoxH, BoxD, BoxH + PanelT, fill=panelFill, stroke=0.12)
    for x in sorted(set(round(u, 2) for u, _ in PanelScrews(TopPanel))):
        va.Box(x - HeadM5 / 2, BoxH + PanelT, x + HeadM5 / 2, boxTop, fill="#BBBBBB", stroke=0.12)
    va.Box(-PanelT, LowerTrim, 0, LowerPanelH, fill=panelFill, stroke=0.15)
    va.Box(-PanelT, LowerPanelH, 0, BoxH, fill=panelFill, stroke=0.15)
    va.Box(BoxD, LowerTrim, BoxD + tb, LowerPanelH, fill=PlateFill, stroke=0.12)
    va.Box(BoxD, LowerPanelH, BoxD + PanelT, BoxH, fill=panelFill, stroke=0.15)
    for x in sorted(set(x for x, _ in FootCentres)):
        va.Box(x - FootD / 2, zBench, x + FootD / 2, 0, fill=rubber, stroke=0.12)
    for wall, x0, sgn in (("front", -PanelT, -1), ("back", BoxD + tb, 1)):
        upFace = -PanelT if wall == "front" else BoxD + PanelT
        zz = [z0 + v for name, (w, z0) in PanelWall.items() if w == wall for _, v in PanelScrews(name)]
        Heads(va, x0, x0 + sgn * HeadM5H, [q for q in zz if q <= LowerPanelH])
        Heads(va, upFace, upFace + sgn * HeadM5H, [q for q in zz if q > LowerPanelH])
        a0 = x0 if sgn > 0 else x0 - F
        for name, m0, _ in MemberBands(wall):
            label = "%s %s, h %s to %s" % (wall, name, H(m0), H(m0 + F))
            if (wall, name) == ("front", "middle"):
                label += ": raised %s" % Mm(round(m0 + FootH - (F + GantryMeasured["front lower to middle"]), 1))
            Member(va, a0, m0, label, left=sgn < 0)
    # the right members, between the viewer and the box: outlined across the whole depth
    for name, m0, m1 in MemberBands("right"):
        va.Box(-PanelT - F - 30, m0, BoxD + tb + F + 30, m1, fill="none", stroke=0.3, dashed=True)
        sh.Text(va.X(BoxD * 0.22), va.Y((m0 + m1) / 2) + 0.45, "right %s member, h %s to %s" % (name, H(m0), H(m1)),
                size=1.2, anchor="middle", halo=True)
    for _, u, q in MountBrackets():
        va.Box(u - BracketW / 2, zm, u + BracketW / 2, zm + F, fill=BracketFill, stroke=0.15)
        va.Hole(u, q, HeadM5, fill="#BBBBBB")
    # the way out: lifted, then forward
    va.Box(-PanelT, zBench + lift, BoxD + PanelT, boxTop + lift, fill="none", dashed=True, stroke=0.2)
    ya = TopIn - 25.0               # over the upper module's label
    va.Line([(BoxD * 0.6, ya), (-PanelT - F - 40, ya)], "sgc")
    va.Poly([(-PanelT - F - 46, ya), (-PanelT - F - 38, ya + 6), (-PanelT - F - 38, ya - 6)], fill="#000", stroke=0.1)
    sh.Text(va.X(BoxD * 0.3), va.Y(ya) - 1.0, "brackets off, lifted %s (dashed), then out forward"
            % Mm(round(lift, 1)), size=1.3, anchor="middle", halo=True)
    xA = -PanelT - F
    va.DimV(zLow, zMid, xA, "%s (was %s)" % (Mm(GantryMidGap), Mm(GantryMeasured["front lower to middle"])),
            right=False, off=2.0)
    va.DimV(boxTop + lift, zMid, BoxD * 0.12, "%s clear" % Mm(round(g["forward"], 1)), off=0.0)
    va.DimV(zCtr + F, zTop, BoxD + tb + F, Mm(GantryMeasured["back center to top"]), off=2.0)
    va.DimV(zBench, zBench + lift, BoxD * 0.62, "lift %s" % Mm(round(lift, 1)), off=0.0)
    xT = va.X(BoxD + tb + F) + 34.0
    sh.Text(xT + 0.6, va.Y(zBench + span - 6.0) + 1.5, "h", size=1.3, weight="bold")
    for q in sorted({zBench, zLow, 0.0, LowerTrim, zm, BoxH, boxTop, zMid, zMid + F, zCtr, zCtr + F, zTop,
                     zTop + F}):
        sh.Wire([(xT, va.Y(q)), (xT + 1.6, va.Y(q))], "sg")
        sh.Text(xT + 2.0, va.Y(q) + 0.45, H(q), size=1.1)

    # ------------------------------------------------ B: the front face
    vb = View(sh, 210.0, 30.0, BoxW, span, S, b0=zBench)
    vb.Title("B  Front face, from the front", "the right members in section")
    vb.Line([(-25, zBench), (BoxW + 45, zBench)], "zl")
    for name in ("Lower front", "Upper front"):
        _, z0 = PanelWall[name]
        _, _, w, h, _, _ = PanelSpec(name)
        vb.Box(0, z0, w, z0 + h, fill="#EEEEEE", stroke=0.25)
        for pnl, u, v, _ in GrommetAt():
            if pnl == name:
                vb.Hole(u, z0 + v, GrommetFlange, fill="#888888")
        for u, v in PanelScrews(name):
            vb.Hole(u, z0 + v, HeadM5, fill="#BBBBBB")
    vb.Box(0, 0, BoxW, LowerTrim, fill=ZoneFill["frame"], stroke=0.15)
    vb.Box(0, BoxH, BoxW, BoxH + PanelT, fill=panelFill, stroke=0.12)
    for u in (F / 2, BoxW - F / 2):
        vb.Box(u - HeadM5 / 2, BoxH + PanelT, u + HeadM5 / 2, boxTop, fill="#BBBBBB", stroke=0.12)
    for u in sorted(set(y for _, y in FootCentres)):
        vb.Box(u - FootD / 2, zBench, u + FootD / 2, 0, fill=rubber, stroke=0.12)
    for name, m0, m1 in MemberBands("front"):
        vb.Box(-25, m0, BoxW + 25, m1, fill=ZoneFill["frame"], stroke=0.2,
               lines=["front %s member (2020), part shown" % name], size=1.2, bold=False)
    face = BoxW + PanelT
    vb.Box(BoxW, 0, face, LowerPanelH, fill=panelFill, stroke=0.12)
    for name, m0, m1 in MemberBands("right"):
        a0 = face + (play if name == "middle" else HeadM5H)
        Member(vb, a0, m0, "right %s" % name)
    vb.Poly([(face + sp, zm), (face + sp + F, zm), (face + sp + F, zm + t), (face + sp + t, zm + t),
             (face + sp + t, zm + F), (face + sp, zm + F)], fill=BracketFill, stroke=0.15)
    vb.DimV(zLow, LowerTrim, -25, "%s" % Mm(round(LowerTrim - zLow, 2)), right=False, off=1.6)
    sh.Lines(vb.X(0), vb.Y(zBench) + 4.0, [
        "Lower front and back panels start at z %s (h %s), %s over the lower members' top faces; bottom post"
        % (Mm(LowerTrim), H(LowerTrim), Mm(round(g["panel edge"], 2))),
        "screws at z %s, no ring screw: under them the bottom ring is the wall. Side and upper panels unchanged."
        % Mm(LowEndScrewZ),
        "The gantry stands on the bench with no feet; only the box has feet, %d under its long bottom rails, %s in from"
        % (len(FootCentres), Mm(FootRailIn)),
        "the rails' ends, so they stay inside the frame's front and back faces (%s front to back between the members)."
        % Mm(round(g["feet span"], 1))],
        size=1.2, lead=1.7)

    # ------------------------------------------------ C: the right bracket, 1:1, section across the right wall
    c0, ox = zm - 22.0, 24.0                       # lowest z drawn; the frame's face at a = ox
    vc = View(sh, 289.0, 30.0, 62.0, 52.0, 1.0, b0=c0)

    def A(a):
        return a + ox
    vc.Title("C  Right mount bracket, 1:1", "section on a post, looking forward")
    top = c0 + 52.0
    for b0, b1, fill in ((LoDeck, MidF0, PostFill), (MidF0, UpPlate0, ZoneFill["frame"]), (UpPlate0, UpDeck, PlateFill),
                         (UpDeck, TopIn, PostFill)):
        if b1 > c0 and b0 < top:
            vc.Box(A(-F), max(b0, c0), A(0), min(b1, top), fill=fill, stroke=0.2)
    vc.Box(A(0), c0, A(PanelT), min(top, LowerPanelH), fill=panelFill, stroke=0.2)
    vc.Box(A(0), LowerPanelH, A(PanelT), top, fill=panelFill, stroke=0.2)
    if sp:
        vc.Box(A(PanelT), zs - 8.0, A(PanelT + sp), zs + 8.0, fill="#AAAAAA", stroke=0.15)
    leg = PanelT + sp
    vc.Poly([(A(leg), zm), (A(leg + F), zm), (A(leg + F), zm + t), (A(leg + t), zm + t), (A(leg + t), zm + F),
             (A(leg), zm + F)], fill=BracketFill, stroke=0.2)
    vc.Poly([(A(PanelT + play + u), zm - vv) for u, vv in RailProfile()], fill=ZoneFill["frame"], stroke=0.2)
    scrP, tipP = fits[MountJoint("right")]
    scrM, tipM = fits["mount bracket to a gantry member"]
    hw = mnt["head washers"] * WasherM5
    vc.Box(A(-SlotLip - 3.5), zs - 4, A(-SlotLip), zs + 4, fill="#666666", stroke=0.15)
    vc.Box(A(-tipP), zs - 2.5, A(leg + t + hw), zs + 2.5, fill="#BBBBBB", stroke=0.15)
    if hw:
        vc.Box(A(leg + t), zs - 5.0, A(leg + t + hw), zs + 5.0, fill="#AAAAAA", stroke=0.1)
    vc.Box(A(leg + t + hw), zs - HeadM5 / 2, A(leg + t + hw + HeadM5H), zs + HeadM5 / 2, fill="#BBBBBB",
           stroke=0.2)
    xm = leg + BracketHoleIn
    vc.Box(A(xm - 4), zm - SlotLip - 3.5, A(xm + 4), zm - SlotLip, fill="#666666", stroke=0.15)
    vc.Box(A(xm - 2.5), zm - tipM, A(xm + 2.5), zm + t, fill="#BBBBBB", stroke=0.15)
    vc.Box(A(xm - HeadM5 / 2), zm + t, A(xm + HeadM5 / 2), zm + t + HeadM5H, fill="#BBBBBB", stroke=0.2)
    sh.Text(vc.X(A(PanelT + play + F / 2)), vc.Y(zm - F / 2) + 0.45, "member", size=1.1, anchor="middle",
            halo=True)
    sh.Text(vc.X(A(-F / 2)), vc.Y(zs + 6) + 0.45, "%s post" % ("upper" if zs > UpDeck else "lower"), size=1.1,
            anchor="middle", halo=True)
    sh.Text(vc.X(A(-F / 2)), vc.Y((max(MidF0, c0) + min(UpPlate0, top)) / 2) + 0.45, "mid ring", size=1.1,
            anchor="middle", halo=True)
    vc.DimV(zm, zs, A(leg), Mm(BracketHoleIn), right=False, off=1.6)
    vc.DimH(A(PanelT), A(PanelT + play), zm + F + 2, "play %s" % Mm(round(play, 2)), below=False, off=1.0)
    sh.Lines(vc.X(0), vc.Y(c0) + 3.4, [
        "%s, %d washer%s under the head, through leg, %s spacer and panel" % (scrP, mnt["head washers"],
                                                                             "s" if mnt["head washers"] != 1 else "",
                                                                             Mm(mnt["spacer"])),
        "into the post's roll-in nut, tip %s; %s through the leg into the member's nut, tip %s."
        % (Mm(round(tipP, 2)), scrM, Mm(round(tipM, 2))),
        "Spacer: one 5052 or printed block, %s5.5 hole, within 0.5 of the taped play; %s x %s, it bears on the acrylic"
        % (Dia, Mm(BracketW), Mm(MountSpacerH)),
        "%s a side of the %s x %s slot at any screw position (the head washers bear on the bracket's steel leg)."
        % (Mm((BracketW - HoleM5) / 2), Mm(HoleM5), Mm(MountSlotL)),
    ] + textwrap.wrap(MountWasherText("right")[0].upper() + MountWasherText("right")[1:] + ".", 95) + [
        "Leg %s and holes %s from the corner: assumed, measure." % (Mm(BracketLegT), Mm(BracketHoleIn))],
        size=1.2, lead=1.65)

    # ------------------------------------------------ notes
    open_ = GantryOpen()
    notes = [
        ("The gantry (owner, 2026-10-19, 2026-12-07)", [
            "2020, 6 mm slot, so the kit's M5 roll-in T-nuts fit. It stands on the bench with no feet; the box stands on",
            "its own %d rubber feet (B08B87SRRG), h %s, so its base plate's underside is at h %s. The front and back members"
            % (len(FootCentres), Exact(FootH), Exact(FootH)),
            "run left to right in the planes of the box's front and back faces; the right ones run front to back beside",
            "its right face. Measured face to face: front, lower to middle %s and middle to top %s; back, center to top %s;"
            % (Mm(GantryMeasured["front lower to middle"]), Mm(GantryMeasured["front middle to top"]),
               Mm(GantryMeasured["back center to top"])),
            "front and back top at one height. The front middle member moves up to %s over the lower one (its underside at"
            % Mm(GantryMidGap),
            "h %s, %s or more needed), %s under the top one. Between the lower members the owner measured %s + %s to %s."
            % (H(zMid), Exact(round(g["front middle least h"], 3)), Mm(round(g["mid to top"], 1)), Mm(BoxD),
               Exact(LowerGapResidual[0]), Exact(LowerGapResidual[1]))]),
        ("Mount (ADR-0036)", [
            "%d spare cast corner brackets from the kit, one at each right post: the vertical leg on the %s"
            % (mnt["brackets"], MountPanelOf("right").lower()),
            "over a %s spacer, held by the upper post's bottom panel screw at z %s in a %s x %s vertical slot, so it seats"
            % (Mm(mnt["spacer"]), Mm(zs), Mm(HoleM5), Mm(MountSlotL)),
            "%s%s off; the horizontal leg on the right middle member's top face, one M5 into a roll-in T-nut. SET THAT"
            % ("\u00b1", Mm((MountSlotL - HoleM5) / 2)),
            "MEMBER'S TOP FACE TO %s (the scan read it at about 272), clear of the supply fans. Its %d"
            % (MidTopText().upper(), len(ButtonScrews())),
            "neighbouring panel screws are BUTTON HEAD, ISO 7380 M5 x %d: a socket head there meets the member (%s inside"
            % ([r for r in JointScrews if r[0].startswith("button")][0][2],
               Exact(round(g["buttons"]["clear nominal"], 2))),
            "its play nominal, %s at the play's low end, %s wanted). Centre the frame front to back"
            % (Exact(round(g["buttons"]["clear low"], 2)), Mm(ButtonClear)),
            "(about %s each side, feeler or shim card) before tightening the brackets: they hold Y only by their"
            % Mm(BoxFrontGap),
            "T-nuts' clamp. No bracket at the front or"
            "back. Not structural, and no bond: anodize insulates, so PE stays on the trunk to the gantry bar (ADR-0009)."]),
        ("Taking it out", [
            "Unplug the mains cord first. Free every cable that leaves the box: the door cable is wired to X1",
            "inside, through the M20 gland, so free it at the door (S1, H1); the field and motor cables, the Mega",
            "USB, and the PE trunk at the gantry bar. Take the 2 brackets off the right member and the box. Lift %s,"
            % Mm(round(lift, 1)),
            "so the feet clear a lower member by %s; a lift of %s to %s keeps %s at the feet and under the front middle"
            % (Mm(LiftMargin), Mm(round(g["lift window"][0], 1)), Mm(round(g["lift window"][1], 1)), Mm(LiftMargin)),
            "member, and the storage strip wants %s to %s."
            % (Exact(StorageLiftWindow[0]), Exact(StorageLiftWindow[1])),
            "Slide it out forward: its top (z %s with the top panel's screw heads) passes %s under the front"
            % (Mm(round(boxTop, 1)), Mm(round(g["forward"], 1))),
            "middle member. Out the back it would pass %s under the back center member, behind the mains."
            % Mm(round(g["back exit"], 1))]),
        ("Checked by GantryChecks()", [
            "Nothing proud of the front, back or right face (screw heads, grommet flanges, gland, PE stud, brackets) meets",
            "a member, with the box sunk %s on its feet; lifted, each keeps %s (front), %s (back) and %s (right) under the"
            % (Mm(FootSettle), Mm(round(g["front room"], 1)), Mm(round(g["back room"], 1)),
               "-" if g["right room"] is None else Mm(round(g["right room"], 2))),
            "member above it. The frame"
            "leaves %s between the lower members (%s wanted). Brackets on the posts, off the panel windows; ScrewFits()"
            % (Mm(g["frame gap"]), Mm(FrameGapMin)),
            "passes both mount screws."] + textwrap.wrap(ButtonText(g)[0].upper() + ButtonText(g)[1:] + ".", 110)),
    ]
    if open_:
        notes.append(("OPEN", open_))
    y = 128.0
    for head, lines in notes:
        sh.Text(12.0, y, head, size=1.7, weight="bold")
        y += 2.3
        for s2 in lines:
            for piece in textwrap.wrap(s2, 150):
                sh.Text(12.0, y, piece, size=1.35)
                y += 1.8
        y += 1.0
    TitleBlock(sh, 288, 186, 60, 21.5, [
        "Box in the gantry",
        "Sheet 5. Legal, landscape, 100 %.",
        "Views 1:5, detail C 1:1. Redrawn 2026-12-07.",
        "Issues #158 part A, #350; ADR-0036. Not built.",
        "Gantry: owner's tape 2026-10-19, scan 12-05.",
    ])
    return sh


# ---------------------------------------------------------------- sheet 6: the shop cut list

# Sheet 6 (issue #360): every 2020 and DIN rail cut for the shop, on both sides of one US Letter sheet,
# with a check box for each cut. It draws on the same
# functions as sheet 4's cut list, the BoM and the operator panel model: CutPieces() and NestSticks() for
# the box frame, OpFrameCuts() and OpFrameSticks() for the operator panel's frame, NestDinRails() for the
# DIN rails (DinCutPlan on DinStock, issue #395), with StickL, Kerf and EndTrim. CutNests() repeats each nest
# with the part names attached and refuses one that differs from the function it stands for, so the sheet
# and sheet 4 cannot disagree. No length on the sheet is typed: each comes from those functions.
CutRowFill = ("#99DDFF", "#EEDD88")   # Tol light: the cut groups of a stick alternate
CutWasteFill = "#DDDDDD"              # Tol light pale grey: squaring cut and drop
CutClampMin = 60.0                    # assumed: the shortest end the saw's vise holds; measure it on the saw
CutPage = (215.9, 279.4)              # US Letter, portrait: sheet 6 prints on both sides of one sheet
CutPages = 2                          # its front and back
CutMargin = 10.0                      # paper edge to the border, on the top, the bottom and the free side
CutGutter = 19.0                      # on the bound side (front left, back right): room for a 3-hole punch
CutCheck = 4.0                        # side of a check box on paper: big enough to tick with a pen
CutCheckGap = 1.6                     # between two check boxes in a row
CutRow = 6.6                          # pitch of the rows that carry check boxes


def OpFrameEnds():
    """End work of each OpFrameCuts() piece, by name, from the joints described above OpProfile."""
    c = Mm(OpProfile / 2)
    return {"rail (top, bottom)": "drill %s%s across, %s from each end, from the outer face (posts)"
                                  % (Dia, Mm(HoleM5), c),
            "post (left, right)": "tap M5 both ends",
            "spine": "drill %s%s across, %s from each end, from the back face (risers)" % (Dia, Mm(HoleM5), c),
            "riser": "tap M5 back end; front end on %d corner brackets" % OpRiserBrackets}


def CutFirstFit(items, stock):
    """First fit decreasing, as NestSticks() and NestDinRails(): items are (name, length, ends); returns
    a list of sticks, each a list of items in cutting order. Each piece costs its length plus one Kerf,
    and each stick loses EndTrim to its squaring cut."""
    sticks = []
    for it in sorted(items, key=lambda it: -it[1]):
        for s in sticks:
            if sum(p[1] + Kerf for p in s) + it[1] + Kerf <= stock - EndTrim:
                s.append(it)
                break
        else:
            sticks.append([it])
    return sticks


def CutDrop(stick, stock, kerf=None, trim=None):
    """What is left of a stick after its squaring cut and every piece with its kerf."""
    kerf = Kerf if kerf is None else kerf
    trim = EndTrim if trim is None else trim
    return stock - trim - sum(p[1] + kerf for p in stick)


def CutNests():
    """[(key, title, stock, tool, sticks, ids)] for the three sections of sheet 6, each stick a list of
    (name, length, ends) in cutting order. stock is one length for every stick, or a list with one per stick;
    ids names each stick, or is None for key + number. Raises if the box or DIN rail nest differs from
    NestSticks() or
    NestDinRails(), if the operator panel nest takes another number of sticks than OpFrameSticks() or
    other pieces than OpFrameCuts() (OpFrameSticks() returns only a count), if a count differs from
    CutPieces(), or if the real blade could leave a shorter drop than the sheet lists."""
    endDeg, sqDeg = CutToolChecks()
    box = CutFirstFit([(nm, L, ends) for nm, n, L, ends in CutPieces() for _ in range(n)], StickL)
    if [[p[1] for p in s] for s in box] != NestSticks():
        raise ValueError("sheet 6's box frame nest differs from NestSticks()")
    ends = OpFrameEnds()
    if sorted(ends) != sorted(nm for nm, _, _ in OpFrameCuts()):
        raise ValueError("OpFrameEnds() names %s, OpFrameCuts() %s"
                         % (sorted(ends), sorted(nm for nm, _, _ in OpFrameCuts())))
    op = CutFirstFit([(nm, L, ends[nm]) for nm, n, L in OpFrameCuts() for _ in range(n)], StickL)
    if len(op) != OpFrameSticks():
        raise ValueError("sheet 6's operator panel nest takes %d sticks, OpFrameSticks() %d"
                         % (len(op), OpFrameSticks()))
    if sorted((p[0], p[1]) for s in op for p in s) != sorted((nm, L) for nm, n, L in OpFrameCuts()
                                                             for _ in range(n)):
        raise ValueError("sheet 6's operator panel pieces differ from OpFrameCuts()")
    shown = {"5 V PSU": "5 V DDR-30G-5", "servo PSU": "servo DDR-30G-5"}   # the converters of ADR-0021
    din = [[("%s deck, %s rail" % (deck.capitalize(), shown.get(nm, nm)), L, "file square, deburr")
            for deck, nm, L in pieces] for _, _, pieces in DinCutPlan]
    want = NestDinRails()          # checks every drawn rail against the plan the sheet lists
    dinStock = [L for _, L, _ in want]
    for s, L in zip(din, dinStock):
        # a hacksaw cut filed square may take the full Kerf, and the squaring cut its EndTrim: the plan's
        # drop is what is left of the rail after both (CutDrop), so it must not be negative
        if s and CutDrop(s, L) < -1e-9:
            raise ValueError("sheet 6: a %s mm DIN rail cannot give %s" % (Mm(L), " + ".join(Mm(p[1]) for p in s)))
    for s in box + op:
        # the blade's own kerf and a squaring cut of a full kerf must not eat into the listed drop
        if CutDrop(s, StickL, BladeKerf, max(EndTrim, BladeKerf)) < CutDrop(s, StickL) - 1e-9:
            raise ValueError("with the blade's %.2f mm kerf, a stick of %s leaves less than listed"
                             % (BladeKerf, " + ".join(Mm(p[1]) for p in s)))
    for nm, n, L, _ in CutPieces():
        got = sum(1 for s in box for p in s if p[0] == nm and p[1] == L)
        if got != n:
            raise ValueError("sheet 6 lists %d of %s, CutPieces() %d" % (got, nm, n))
    stocks = " and ".join("%d x %s mm (%s in)" % (n, Mm2(L), Mm2(L / 25.4))
                          for L, n in sorted(DinStock.values(), reverse=True))
    return [("B", "Control box frame: 2020, 6 mm slot, from %s mm sticks" % Mm(StickL), StickL, "saw", box, None),
            ("P", "Operator panel frame: 2020, from the same sticks", StickL, "saw", op, None),
            ("R", "DIN rails: from the aluminum rails on hand, %s" % stocks, dinStock, "hacksaw", din,
             [rid for rid, _, _ in want])]


def CutGroups(stick):
    """A stick's pieces as [(name, length, ends, count)], neighbours of the same name and length merged."""
    out = []
    for nm, L, ends in stick:
        if out and out[-1][0] == nm and out[-1][1] == L:
            out[-1][3] += 1
        else:
            out.append([nm, L, ends, 1])
    return out


def CutBox(sh, x, y, w, h):
    """An unfilled outline, as a path: a rect with a line class would be filled black."""
    sh.Wire([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], "sg")


def CutCheckBox(sh, x, yc):
    """An empty check box, CutCheck square, its left edge at x and centred on yc."""
    h = CutCheck / 2
    sh.Wire([(x, yc - h), (x + CutCheck, yc - h), (x + CutCheck, yc + h), (x, yc + h), (x, yc - h)], "ck")


def Inch(v):
    return "%.2f" % (v / 25.4)


def Inch32(v):
    """v in mm as inches to the nearest 1/32, the fraction reduced: "17 31/32", "3 3/8", "18", "21/32".
    The rounding is at most 1/64 in (0.40 mm), so the millimeter value stays the one to cut to."""
    n = int(round(v / 25.4 * 32))
    whole, num = divmod(n, 32)
    if not num:
        return str(whole)
    g = math.gcd(num, 32)
    frac = "%d/%d" % (num // g, 32 // g)
    return "%d %s" % (whole, frac) if whole else frac


def CutWrap(text, width, size):
    """The lines of text that fit width mm at a font size, from Arial's mean advance of about 0.52 of
    the size. An estimate, not a bound: digits and capitals are wider, so it is set with room to
    spare and the rendered pages are checked by eye."""
    return textwrap.wrap(text, max(10, int(width / (0.52 * size))))


def CutFrame(sh, page, title):
    """Border, heading and footer of one side of sheet 6. Returns (x0, x1, yTop, yEnd), the space inside.
    The bound edge, CutGutter wide, is the front's left and the back's right, so the two borders line up
    when the sheet is printed on both sides and flipped on its long edge."""
    x0 = CutGutter if page == 1 else CutMargin
    x1 = sh.W - (CutMargin if page == 1 else CutGutter)
    sh.Rect(x0, CutMargin, x1 - x0, sh.H - 2 * CutMargin, "frame")
    sh.Text(x0 + 4.0, CutMargin + 7.0, title, size=4.2, weight="bold")
    yb = sh.H - CutMargin - 3.0
    outer, oa = (x1 - 4.0, "end") if page == 1 else (x0 + 4.0, "start")
    inner, ia = (x0 + 4.0, "start") if page == 1 else (x1 - 4.0, "end")
    sh.Wire([(x0, yb - 4.2), (x1, yb - 4.2)], "sg")
    sh.Text(outer, yb, "Page %d of %d" % (page, CutPages), size=2.8, weight="bold", anchor=oa)
    sh.Text(inner, yb, "RMR control box, sheet 6: cut list, 2020 and DIN rails. %s"
            % ("Continued overleaf." if page < CutPages else "Issues #360, #395 and #571."), size=2.1, anchor=ia)
    return x0 + 4.0, x1 - 4.0, CutMargin + 12.0, yb - 6.5


def CutSection(sh, x0, x1, y, nest):
    """One nest of CutNests() from y down: its heading, then per stick a row with a bar to scale, a check
    box for its squaring cut and its drop, and under it a row per cut group with one check box a piece.
    Returns the y under the section."""
    key, title, stock, tool, sticks, ids = nest
    stocks = stock if isinstance(stock, list) else [stock] * len(sticks)
    ids = ids or ["%s%d" % (key, i + 1) for i in range(len(sticks))]
    unit = "stick" if tool == "saw" else "rail"
    xc, xq, xp, xmm, xin, xf, xk, xe = (x0 + 9.0, x0 + 15.5, x0 + 22.5, x0 + 76.0, x0 + 88.0, x0 + 104.0,
                                        x0 + 107.0, x0 + 132.0)
    room = int((xe - 2.0 - xk + CutCheckGap) // (CutCheck + CutCheckGap))   # boxes the Done column holds
    pieces = sum(len(s) for s in sticks)
    total = sum(p[1] for s in sticks for p in s)
    sh.Text(x0, y, "%s. %s" % (key, title), size=3.0, weight="bold")
    y += 4.2
    used = [r for r, s in zip(ids, sticks) if s]
    spare = [r for r, s in zip(ids, sticks) if not s and r not in DinLeftOver]
    if isinstance(stock, list):
        intro = ("%d pieces, %s mm in all, from %d %ss, %s; %s stay%s whole as spare%s. Kerf allowed %s mm a cut, "
                 "squaring cut %s mm a %s. Pieces in cutting order, longest first; the bars draw every %s to one "
                 "scale, so a short %s draws short."
                 % (pieces, Mm(total), len(used), unit, ", ".join(used), " and ".join(spare),
                    "" if len(spare) > 1 else "s", "s" if len(spare) > 1 else "", Mm(Kerf), Mm(EndTrim), unit,
                    unit, unit) if spare else
                 "%d pieces, %s mm in all, from %d %ss, %s. Kerf allowed %s mm a cut, squaring cut %s mm a %s. "
                 "Pieces in cutting order, longest first; the bars draw every %s to one scale."
                 % (pieces, Mm(total), len(used), unit, ", ".join(used), Mm(Kerf), Mm(EndTrim), unit, unit))
    else:
        intro = ("%d pieces, %s mm in all, from %d %ss, %s1 to %s%d. Kerf allowed %s mm a cut, squaring cut %s mm "
                 "a %s. Pieces in cutting order, longest first; the bar draws each %s to scale."
                 % (pieces, Mm(round(total)), len(sticks), unit, key, key, len(sticks), Mm(Kerf), Mm(EndTrim),
                    unit, unit))
    for ln in CutWrap(intro, x1 - x0, 2.2):
        sh.Text(x0, y, ln, size=2.2)
        y += 2.8
    y += 1.4
    for x, label, anchor in ((x0, unit.capitalize(), "start"), (xc, "Cut", "start"), (xq, "Qty", "start"),
                             (xp, "Part", "start"), (xmm, "mm", "end"), (xin, "in", "end"),
                             (xf, "1/32 in", "end"),
                             (xk, "Done", "start"), (xe, "End work and use" if key == "B" else "End work",
                                                     "start")):
        sh.Text(x, y, label, size=2.3, weight="bold", anchor=anchor)
    y += 1.3
    sh.Wire([(x0, y), (x1, y)], "zl")
    for i, s in enumerate(sticks):
        # the stick's own row: a bar to scale, the squaring cut's box and the drop
        yc = y + CutRow / 2
        sh.Text(x0, yc + 1.1, ids[i], size=3.0, weight="bold")
        sc = (xf - xp) / max(stocks)
        xr = xp + stocks[i] * sc          # the bar's end: this stick's own length at the section's scale
        by, bh = yc - 1.7, 3.4
        bx = xp
        if not s:
            # a spare: its whole length, uncut, and no box to tick
            sh.FillRect(xp, by, xr - xp, bh, "#ffffff")
            CutBox(sh, xp, by, xr - xp, bh)
            if ids[i] in DinLeftOver:
                sh.Text((xp + xr) / 2, by + 2.5, "was cut to %s, not used now" % Mm(DinLeftOver[ids[i]]), size=2.0,
                        anchor="middle")
                sh.Text(xk, yc + 0.8, "left over: the 24 V rail is %s's piece since issue #571"
                        % [r for r, _, p in DinCutPlan if ("lower", "24 V") in [q[:2] for q in p]][0], size=2.1)
                y += CutRow
                sh.Wire([(x0, y), (x1, y)], "sg")
                continue
            sh.Text((xp + xr) / 2, by + 2.5, "spare, %s mm (%s in): do not cut" % (Mm2(stocks[i]),
                                                                              Mm2(stocks[i] / 25.4)),
                    size=2.0, anchor="middle")
            sh.Text(xk, yc + 0.8, "keep whole", size=2.1)
            y += CutRow
            sh.Wire([(x0, y), (x1, y)], "sg")
            continue
        sh.FillRect(bx, by, EndTrim * sc, bh, CutWasteFill)
        bx += EndTrim * sc
        if ids[i] in DinLeftOver:                       # a piece cut earlier that the plan no longer uses (issue #571)
            w = DinLeftOver[ids[i]] * sc
            CutBox(sh, bx, by, w, bh)
            sh.Text(bx + w / 2, by + 2.3, "%s: left over" % Mm(DinLeftOver[ids[i]]), size=1.7, anchor="middle")
            bx += w + Kerf * sc
        groups = CutGroups(s)
        for g, (nm, L, ends, n) in enumerate(groups):
            for _ in range(n):
                sh.FillRect(bx, by, L * sc, bh, CutRowFill[g % 2])
                CutBox(sh, bx, by, L * sc, bh)
                if L * sc > 2.4:
                    sh.Text(bx + L * sc / 2, by + 2.5, str(g + 1), size=2.0, anchor="middle")
                bx += (L + Kerf) * sc
        drop = CutDrop(s, stocks[i]) - (DinLeftOver[ids[i]] + Kerf if ids[i] in DinLeftOver else 0.0)
        sh.FillRect(bx, by, xr - bx, bh, CutWasteFill)
        CutBox(sh, xp, by, xr - xp, bh)
        CutCheckBox(sh, xk, yc)
        sh.Text(xk + CutCheck + 1.2, yc + 0.8, "squaring cut", size=2.1)
        if isinstance(stock, list):        # DIN rails of two lengths: name the stock, drop to 0.01
            note = "%s in rail; drop %s mm (%s in); kerf %d x %s" % (Mm2(stocks[i] / 25.4), Mm2(drop), Inch(drop),
                                                                     len(s), Mm(Kerf))
        else:
            note = "drop %s mm (%s in); kerf %d x %s" % (Mm(drop), Inch(drop), len(s), Mm(Kerf))
        sh.Text(xe, yc + 0.8, note, size=2.1)
        y += CutRow
        for g, (nm, L, ends, n) in enumerate(groups):
            yc = y + CutRow / 2
            if n > room:
                raise ValueError("sheet 6: %d x %s needs %d check boxes, the Done column holds %d"
                                 % (n, nm, n, room))
            sh.FillRect(xc - 0.6, yc - 1.9, 4.6, 3.8, CutRowFill[g % 2])
            sh.Text(xc + 1.7, yc + 0.9, str(g + 1), size=2.5, anchor="middle")
            sh.Text(xq, yc + 0.9, "%d x" % n, size=2.5)
            sh.Text(xp, yc + 0.9, nm[:1].upper() + nm[1:], size=2.5)
            sh.Text(xmm, yc + 0.9, Mm(L), size=2.7, anchor="end", weight="bold")
            sh.Text(xin, yc + 0.9, Inch(L), size=2.5, anchor="end")
            sh.Text(xf, yc + 0.9, Inch32(L), size=2.5, anchor="end")
            for j in range(n):
                CutCheckBox(sh, xk + j * (CutCheck + CutCheckGap), yc)
            lines = CutWrap(ends, x1 - xe, 2.0)
            if len(lines) > 2:
                raise ValueError("sheet 6: the end work of %s takes %d lines, a row holds 2" % (nm, len(lines)))
            for k, ln in enumerate(lines):
                sh.Text(xe, yc + (0.7 if len(lines) == 1 else -0.5 + 2.4 * k), ln, size=2.0)
            y += CutRow
        sh.Wire([(x0, y), (x1, y)], "sg")
    return y


def BuildCutList():
    """Sheet 6 as two Sheets, the front and the back of one US Letter sheet. Raises if either side's
    content runs into its footer."""
    nests = CutNests()
    endDeg, _ = CutToolChecks()
    nBox = len(nests[0][4])
    nOp = len(nests[1][4])
    sides = []
    for page in range(1, CutPages + 1):
        sh = Sheet("RMR control box: cut list, 2020 and DIN rails, page %d of %d" % (page, CutPages), CutPage)
        sh.CssExtra = ".ck{fill:none;stroke:#000;stroke-width:.35}"
        sides.append(sh)
    front, back = sides

    # ------------------------------------------------ front: how to cut, the stops, the box frame
    x0, x1, y, yEnd = CutFrame(front, 1, "Cut list: 2020 extrusion and DIN rails")
    lead = ("For the shop. Every length comes from tools/draw_wiring.py (CutPieces, NestSticks, OpFrameCuts, "
            "NestDinRails), as on sheet 4 and in bom_frame.csv. Millimeters, then inches to 0.01 and to the nearest "
            "1/32 in (within 0.4 mm; cut to the millimeters). Tick a box as "
            "each cut is made: on a stick's own row for its squaring cut, one box a piece on the rows under "
            "it. Print at 100 %, both sides, flipped on the long edge.")
    for ln in CutWrap(lead, x1 - x0, 2.3):
        front.Text(x0, y, ln, size=2.3)
        y += 2.9
    y += 3.0
    tapDrill = float(PostThread[1:]) - ThreadPitch[PostThread]
    PostTapChecks()
    places = BondPlaces()
    bonds = [(part, n) for _, part, n, land in BondPoints() if land.startswith("tapped")]
    tight = min(((CutDrop(s, StickL), "%s%d" % (k, i + 1)) for k, _, _, _, ss, _ in nests[:2]
                 for i, s in enumerate(ss)))
    short = ["%s%d (%s mm)" % (k, i + 1, Mm(CutDrop(s, StickL))) for k, _, _, _, ss, _ in nests[:2]
             for i, s in enumerate(ss) if CutDrop(s, StickL) < CutClampMin]
    how = [
        ("Saw", "The 10 in miter saw with the 100-tooth thin-aluminum blade and the try square (bom_frame.csv, "
                "Cutting tools). The blade takes %s mm a cut against the %s mm allowed, so each drop comes out "
                "at least as long as listed. Face shield over safety glasses."
                % (Mm(round(BladeKerf, 1)), Mm(Kerf))),
        ("Clamp", "Clamp the long side of the stick in the vise, on the side away from the stop; the piece "
                  "rests on the stop. Let the blade stop before raising it, so a short piece between the blade "
                  "and the stop is not thrown. %s"
                  % ("On the last cut of %s the drop is under %s mm: clamp the piece against the stop and let "
                     "the drop fall free." % (" and ".join(short), Mm(CutClampMin)) if short else "")),
        ("Square", "Set the blade square to the table and to the fence with the try square, and check every cut "
                   "end with it: within %s mm across the %s mm face (%.2f deg)."
                   % (Mm(EndSquare), Mm(Frame), endDeg)),
        ("Sticks", "Pull %d sticks: %d for the box (B), %d for the operator panel (P, overleaf). Measure each "
                   "one; the tightest, %s, needs %s mm of stick. Square one factory end first: the plan allows "
                   "%s mm, and even a full %s mm kerf leaves each drop at least as listed."
                   % (nBox + nOp, nBox, nOp, tight[1], Mm(StickL - tight[0]), Mm(EndTrim),
                      Mm(round(BladeKerf, 1)))),
        ("Stop", "A spare stick clamped to the bench in line with the fence, shimmed to the table, with a spare "
                 "corner bracket on a T-nut in its top slot as the stop. Set it to the length from the blade's "
                 "near face, cut one piece, measure it, adjust, then cut the rest."),
        ("Order", "Work down the Stops table, longest first. Each stick lists its pieces longest first, so one "
                  "stop setting serves every stick that carries that length. Cut equal parts against one stop: "
                  "the plates set the squareness. Tick each piece's box as it comes off the saw."),
        ("Ends", "Deburr both ends and mark each piece with its part and stick. Box posts: the %s x %s plug tap "
                 "straight into the bore, which is its %s tap drill; %s%s holes and sockets: the %s mm drill. Operator "
                 "panel (%s%s holes: the 7/32 in drill): %s."
                 % (PostThread, Mm(ThreadPitch[PostThread]), Mm(tapDrill), Dia, Mm(HolePost), Mm(HolePost), Dia,
                    Mm(HoleM5), OpAsBuilt)),
        ("Bonds", "One PE bond hole in each of the box's %d pieces. Drill %s and tap %s straight through both core walls, "
                  "slot to opposite slot, this far from an end: lower post %s from its tapped top; upper post %s; "
                  "bottom long rail %s; mid and lid long rails %s, in the slots of their %s%s holes; short rails %s. "
                  "Facing: sheet 4."
                  % (sum(n for _, n in bonds), Mm(5.0 - ThreadPitch["M5"]), BondScrew[0],
                     Mm(places["lower post"]), Mm(places["upper post"]), Mm(places["bottom long"]),
                     Mm(places["ring long"]), Dia, Mm(HolePost), Mm(places["short"]))),
        ("DIN rails", "Overleaf. Hacksaw. Square one factory end, mark each piece from the squared end with the "
                      "try square, cut on the waste side of the line and file to it. A cut and its filing may "
                      "take up to %s mm." % Mm(Kerf)),
    ]
    front.Text(x0, y, "How to cut", size=3.0, weight="bold")
    y += 4.4
    for head, text in how:
        lines = CutWrap(text, x1 - x0 - 18.0, 2.25)
        front.Text(x0, y, head, size=2.25, weight="bold")
        front.Lines(x0 + 18.0, y, lines, size=2.25, lead=2.85)
        y += 2.85 * len(lines) + 1.0

    # stops: every distinct 2020 length, longest first, with the sticks that carry it
    y += 3.0
    front.Text(x0, y, "Stops, 2020 (B and P sticks), longest first", size=3.0, weight="bold")
    y += 4.4
    for x, label, anchor in ((x0, "Stop mm", "start"), (x0 + 28.0, "in", "end"), (x0 + 45.0, "1/32 in", "end"),
                             (x0 + 50.0, "Pieces", "start"), (x0 + 65.0, "Sticks", "start"),
                             (x0 + 89.0, "Part", "start")):
        front.Text(x, y, label, size=2.3, weight="bold", anchor=anchor)
    front.Wire([(x0, y + 1.2), (x1, y + 1.2)], "zl")
    y += 1.2
    stops = {}
    for k, _, _, _, ss, _ in nests[:2]:
        for i, s in enumerate(ss):
            for nm, L, _ in s:
                e = stops.setdefault((L, nm), [0, []])
                e[0] += 1
                if "%s%d" % (k, i + 1) not in e[1]:
                    e[1].append("%s%d" % (k, i + 1))
    for (L, nm), (n, where) in sorted(stops.items(), key=lambda kv: (-kv[0][0], kv[0][1])):
        y += 3.3
        front.Text(x0 + 17.0, y, Mm(L), size=2.4, anchor="end", weight="bold")
        front.Text(x0 + 28.0, y, Inch(L), size=2.4, anchor="end")
        front.Text(x0 + 45.0, y, Inch32(L), size=2.4, anchor="end")
        front.Text(x0 + 50.0, y, str(n), size=2.4)
        front.Text(x0 + 65.0, y, ", ".join(where), size=2.4)
        front.Text(x0 + 89.0, y, nm[:1].upper() + nm[1:], size=2.4)
    y += 1.3
    front.Wire([(x0, y), (x1, y)], "zl")
    y = CutSection(front, x0, x1, y + 8.0, nests[0])
    if y > yEnd:
        raise ValueError("sheet 6, page 1: the content runs %.1f mm into the footer" % (y - yEnd))

    # ------------------------------------------------ back: the operator panel frame, the DIN rails, title
    x0, x1, y, yEnd = CutFrame(back, 2, "Cut list, continued")
    y = CutSection(back, x0, x1, y + 2.0, nests[1])
    y = CutSection(back, x0, x1, y + 5.0, nests[2])   # 5, not 8: R's eight rails fill the page (issue #395)
    tw, th = 70.0, 21.5
    if y + 6.0 > yEnd - th:
        raise ValueError("sheet 6, page 2: the content runs %.1f mm into the title block" % (y + 6.0 - yEnd + th))
    TitleBlock(back, x1 - tw, yEnd - th, tw, th, [
        "Cut list, 2020 and DIN rails",
        "Sheet 6. US Letter, portrait, 100 %, both sides.",
        "Bars to scale per section. Drawn 2026-12-06, revised 2026-12-23.",
        "Issues #360, #395, #571. S3 is the one rail still to cut.",
        "Same nests as sheet 4 and bom_frame.csv.",
    ])
    return front, back


# ---------------------------------------------------------------- shop drawings of the deck plates

# Part drawings of the two deck plates for a machine shop (issue #213): one ANSI B sheet each, drawn
# from PlateGeom() like the plate DXFs and in the DXF's own frame (origin at the plate's front-left
# corner, x toward the back, y toward the right wall, so the plate is seen from below), so the shop can
# hold each drawing against the file it cuts from. ShopChecks() reads each DXF back from disk and
# refuses a chart, as printed, that differs from it. Only the plate's own holes and slots are drawn;
# the DIN rail, duct, ground bar and shield bar holes are drilled at assembly (sheet 4).
# Datums: the centres of two holes (ShopDatums), not the cut edges: on the upper plate two that the frame's
# studs pass, on the base plate the end ring holes of the long left row (its foot holes until rev D, issue
# #527). Every centre is +/-ShopPosTol from them and every edge lies on its nominal line or up to
# ShopOutlineTol[1] inside it, so the plate is never larger than nominal round its holes; how far the studs let
# it shift against the frame is not covered here.
# Holes: 5.5 mm is ISO 273 medium clearance for M5, the size of every hole and slot since rev C (#516) but
# the upper plate's post holes, 6.5 for M6 since its rev D (issue #527); 0.25 mm of radial float at the smallest
# hole; a centre at the corner of its +/-ShopPosTol zone is ShopPosTol x 1.41 = 0.21 mm off, so one hole still
# passes a screw at true position (ShopChecks). That is per hole: where the hand-built frame puts each stud and
# T-nut is not. A CNC punch, laser, waterjet or mill holds it.
# Revisions: ShopRevs lists each plate's revisions, newest last, and ShopGeomPin the ShopGeomId() of
# the newest. A change to PlateGeom() changes the id, and ShopChecks() then refuses to write the
# drawings until the plate gets a new revision and the pin is updated.
ShopPage = (431.8, 279.4)          # ANSI B, 17 x 11 in, landscape
ShopMargin = 10.0                  # paper edge to the border
ShopScale = 2.0                    # 1:2
ShopDrawn = "A. GOGOJ"
ShopDwg = {"base": ("RMR-CB-DECK-BASE", "DECK PLATE, BASE"),
           "upper": ("RMR-CB-DECK-UPPER", "DECK PLATE, UPPER")}
ShopRevs = {"base": [("A", "FIRST RELEASE, ISSUE #213", "2026-10-27", "AG"),   # (rev, what, date, by)
                     ("B", "HOLES A1-A4 MOVED TO THE FEET, ISSUE #350", "2026-12-07", "AG"),
                     ("C", "ALL HOLES AND SLOTS 5.5 FOR M5, ISSUE #516", "2026-12-11", "AG"),
                     ("D", "FOOT HOLES A1-A4 REMOVED, ISSUE #527", "2026-12-11", "AG")],
            "upper": [("A", "FIRST RELEASE, ISSUE #213", "2026-10-27", "AG"),
                      ("B", "SLOT D1 MOVED 32.5 BACK, ISSUE #264", "2026-11-28", "AG"),
                      ("C", "ALL HOLES AND SLOTS 5.5 FOR M5, ISSUE #516", "2026-12-11", "AG"),
                      ("D", "POST HOLES A1-A4 6.5 FOR M6, ISSUE #527", "2026-12-11", "AG")]}
ShopGeomPin = {"base": "96bf8bdc6296", "upper": "c1918276116e"}
ShopPosTol = 0.15                  # hole and slot centres from the datums, plus or minus
ShopSizeTol = (0.2, 0.0)           # hole and slot sizes: plus, minus
ShopOutlineTol = (0.0, 0.5)        # each edge from its nominal line: outward, inward
ShopScrews = [(HoleM5, 5.0), (HoleRing, 5.0), (HolePost, float(PostThread[1:]))]   # (hole, the screw through it)
ShopTextH = 3.0                    # notes, chart and dimensions
ShopTagH = 2.5                     # feature tags in the view
ShopMark = 1.5                     # centre marks run this far past a hole or slot, on paper
ShopCapW = 0.66                    # advance width of an upper-case Arial character over the font size, a bound
ShopNearer = 1.5                   # a tag with no leader is this much nearer its own feature, on paper
PlusMinus = chr(0xB1)
# Inch sheets (deck_<kind>_plate_in, drawing <number>-IN): the same plates in decimal inches to 0.001,
# with no leading zero below one inch, as ASME Y14.5 writes inch values. Each converts its millimeter
# drawing, which governs: centres round to the nearest 0.001 in, sizes round up and the far edges
# down, and each tolerance is narrowed so that every zone, measured from datum A1 as note 3 measures
# it, lies inside its millimeter zone (ShopInchChecks proves it zone by zone, edges included). A plate
# that meets an inch sheet then meets its millimeter sheet. The DXFs stay in millimeters, on the
# millimeter limits (sizes at their least, the outline at its largest), so just outside the inch
# limits, and note 2 says to offset the cut into them.
InchPosTol = 0.005                 # 0.127 mm; with rounding, from A1, inside 0.15 (checked per feature)
InchSizeTol = (0.006, 0.0)         # 0.152 mm: with up to 0.0254 of rounding up, inside +0.2
InchOutlineTol = (-0.001, 0.019)   # .001 to .019 inside the line: A1 rounds to .394, 0.0076 mm off 10


def InFmt(v):
    """A length in inches to 0.001, with no leading zero below one inch."""
    s = "%.3f" % v
    return s[1:] if s.startswith("0.") else s


def InUp(mm):
    """mm in inches, rounded up to 0.001."""
    return math.ceil(mm / 25.4 * 1000 - 1e-6) / 1000


def InDown(mm):
    """mm in inches, rounded down to 0.001."""
    return math.floor(mm / 25.4 * 1000 + 1e-6) / 1000


def ShopName(kind, unit="mm"):
    """(drawing number, title) of a plate's sheet in the unit, "mm" or "in"."""
    no, title = ShopDwg[kind]
    return (no, title) if unit == "mm" else (no + "-IN", title)


def ShopExtent(unit="mm"):
    """The plate's length and width as its drawing prints them: to 0.1 mm, or in inches rounded down
    to 0.001, so the far edges' nominal lines never lie outside the millimeter ones."""
    if unit == "mm":
        return "%.1f" % BoxD, "%.1f" % BoxW
    return InFmt(InDown(BoxD)), InFmt(InDown(BoxW))


def ShopShape(x0, y0, x1, y1):
    """("slot", width, overall length, the axis it runs along) of a PlateGeom() slot."""
    return ("slot", min(x1 - x0, y1 - y0), max(x1 - x0, y1 - y0), "X" if x1 - x0 >= y1 - y0 else "Y")


def ShopSize(shape, unit="mm"):
    """A feature's size as the chart prints it: to 0.1 mm, or in inches rounded up to 0.001."""
    f = (lambda v: "%.1f" % v) if unit == "mm" else (lambda v: InFmt(InUp(v)))
    if shape[0] == "hole":
        return "%s%s THRU" % (Dia, f(shape[1]))
    return "SLOT %s X %s, ALONG %s" % (f(shape[1]), f(shape[2]), shape[3])


def ShopFeatures(kind, rev=None):
    """[(tag, x, y, size, shape)] for each hole and slot of PlateGeom(kind) in the DXF's frame, x and y at
    its centre; shape is ("hole", dia) or ShopShape(). One letter per size: holes first, largest first,
    then slots, narrowest first. Each letter numbers its features in PlateGeom()'s order, so on the upper
    plate D1 to D3 are sheet 4's cable slots 1 to 3 (C1 to C3 in rev C, issue #516, when every hole was an A).
    rev "B" or "C" gives that earlier revision's features."""
    _, holes, slots = PlateGeom(kind, rev)
    items = [((0, -round(d, 3)), x, y, ("hole", d)) for x, y, d in holes]
    items += [((1, round(min(x1 - x0, y1 - y0), 3)), (x0 + x1) / 2, (y0 + y1) / 2, ShopShape(x0, y0, x1, y1))
              for x0, y0, x1, y1 in slots]
    out = []
    for i, key in enumerate(sorted(set(k for k, _, _, _ in items))):
        group = [(x, y, s) for k, x, y, s in items if k == key]
        out += [("%s%d" % (chr(ord("A") + i), n + 1), x, y, ShopSize(s), s) for n, (x, y, s) in enumerate(group)]
    return out


def ShopRetag(kind, rev):
    """'B1-B16 ARE A1-A16, ...': how an earlier rev's tags ("B" or "C") map onto this revision's for the features
    whose tag changed, each run of one letter given as a range, so a plate cut to that rev is opened to this one by
    its chart; '' when none changed. Features this revision dropped are left out."""
    new = {(round(x, 3), round(y, 3)): tag for tag, x, y, _, _ in ShopFeatures(kind)}
    pairs = [(tag, new.get((round(x, 3), round(y, 3)))) for tag, x, y, _, _ in ShopFeatures(kind, rev)]
    runs = []
    for old, nw in pairs:
        if nw is None or old == nw:
            continue
        if runs and runs[-1][0][0] == old[0] and runs[-1][2][0] == nw[0] and \
                int(old[1:]) == int(runs[-1][1][1:]) + 1 and int(nw[1:]) == int(runs[-1][3][1:]) + 1:
            runs[-1][1], runs[-1][3] = old, nw
        else:
            runs.append([old, old, nw, nw])
    return ", ".join("%s IS %s" % (a, c) if a == b else "%s-%s ARE %s-%s" % (a, b, c, d) for a, b, c, d in runs)


def ShopRows(kind, unit="mm"):
    """The chart as printed: [(tag, x, y, size)], the centre to 0.01 mm and the size to 0.1 mm, or the
    centre to the nearest 0.001 in and the size rounded up to it."""
    if unit == "mm":
        return [(tag, "%.2f" % x, "%.2f" % y, size) for tag, x, y, size, _ in ShopFeatures(kind)]
    return [(tag, InFmt(x / 25.4), InFmt(y / 25.4), ShopSize(s, unit)) for tag, x, y, _, s in ShopFeatures(kind)]


def ShopDatums(kind):
    """The tags of the two datum holes: on the upper plate the posts' holes, on the base plate the ring holes at the
    ends of the long left row (the feet's own holes until rev D), front left and back left (the origin's side and
    the far end of the x axis)."""
    at = {(round(x, 3), round(y, 3)): tag for tag, x, y, _, s in ShopFeatures(kind) if s[0] == "hole"}
    pts = [(x, Frame / 2) for x in LongRingXs()] if kind == "base" else PostCentres
    left = sorted((x, y) for x, y in pts if abs(y - min(q for _, q in pts)) < 1e-6)
    tags = [at.get((round(x, 3), round(y, 3))) for x, y in (left[0], left[-1])]
    if None in tags:
        raise ValueError("deck %s plate: no hole at a datum" % kind)
    return tags


def ShopGeomId(kind):
    """A short hash of what the drawings tell the shop about the part: its outline and its charts and
    overall size in both units."""
    outline, _, _ = PlateGeom(kind)
    text = repr([("%.3f" % x, "%.3f" % y) for x, y in outline] + ShopRows(kind) + ShopRows(kind, "in")
                + [ShopExtent(), ShopExtent("in")])
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def ShopHalf(shape, scale):
    """Half width and half height on paper of a feature with its centre marks, in a view at 1:scale."""
    if shape[0] == "hole":
        h = shape[1] / 2 / scale + ShopMark
        return h, h
    _, w, length, along = shape
    a, b = length / 2 / scale + ShopMark, w / 2 / scale + ShopMark
    return (a, b) if along == "X" else (b, a)


def PtBoxGap(p, b):
    """Distance from the point p to the box b (x0, y0, x1, y1); 0 inside it."""
    return math.hypot(max(b[0] - p[0], 0.0, p[0] - b[2]), max(b[1] - p[1], 0.0, p[1] - b[3]))


def BoxesMeet(a, b, pad=0.0):
    return a[0] - pad < b[2] and b[0] - pad < a[2] and a[1] - pad < b[3] and b[1] - pad < a[3]


def SegBoxGap(p, q, b):
    """Least distance from the segment pq to the box b (x0, y0, x1, y1); 0 when they meet."""
    if PtBoxGap(p, b) == 0.0 or PtBoxGap(q, b) == 0.0:
        return 0.0
    c = [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]
    return min(SegSeg(p, q, c[i], c[(i + 1) % 4]) for i in range(4))


def ShopTags(v, feats):
    """[(x, y, leader)]: the paper centre of each feature's tag, with None or a leader (tail, tip) to the
    feature. A tag stands inside the outline, clear of every feature's marks and of every other tag and
    leader, at the first free place on rings round its feature, nearest ring first, beside a slot's long
    side first, then toward the plate's middle first. It stands beside its feature when it is ShopNearer
    nearer that feature than any other; where features crowd (a corner hole between two bracket slots),
    farther out, with a leader that keeps clear of every other feature and tag. Raises when a tag finds
    no place."""
    boxes, edges = [], []
    for _, x, y, _, shape in feats:
        hx, hy = ShopHalf(shape, v.S)
        boxes.append((v.X(x) - hx, v.Y(y) - hy, v.X(x) + hx, v.Y(y) + hy))
        ex, ey = hx - ShopMark, hy - ShopMark       # the hole or slot itself, without its marks
        edges.append((ex, ey, shape[0] == "hole"))
    inner = (v.X(0) + 1.0, v.Y(BoxW) + 1.0, v.X(BoxD) - 1.0, v.Y(0) - 1.0)
    mx, my = (inner[0] + inner[2]) / 2, (inner[1] + inner[3]) / 2
    out, taken, leaders = [], [], []
    for k, (tag, _, _, _, shape) in enumerate(feats):
        fb = boxes[k]
        cx, cy = (fb[0] + fb[2]) / 2, (fb[1] + fb[3]) / 2
        hx, hy = (fb[2] - fb[0]) / 2, (fb[3] - fb[1]) / 2
        tw, th = len(tag) * ShopTagH * ShopCapW / 2, ShopTagH * 0.75 / 2   # half sizes
        toMid = math.atan2(my - cy, mx - cx)
        # a slot's tag goes beside the middle of its long side first, where no end of it is nearer
        across = [] if shape[0] == "hole" else ([math.pi / 2, 3 * math.pi / 2] if shape[3] == "X" else [0.0, math.pi])
        angles = sorted((math.pi * j / 8 for j in range(16)),
                        key=lambda a: (min((abs(math.sin((a - b) / 2)) for b in across), default=0.0) > 1e-6,
                                       abs(math.atan2(math.sin(a - toMid), math.cos(a - toMid)))))

        def Places(rings):
            for ring in rings:
                gap = 0.6 + 0.8 * ring
                for a in angles:
                    dx, dy = math.cos(a), math.sin(a)
                    t = min((hx + tw + gap) / abs(dx) if abs(dx) > 1e-9 else float("inf"),
                            (hy + th + gap) / abs(dy) if abs(dy) > 1e-9 else float("inf"))
                    px, py = cx + dx * t, cy + dy * t
                    tb = (px - tw, py - th, px + tw, py + th)
                    if not (inner[0] <= tb[0] and tb[2] <= inner[2] and inner[1] <= tb[1] and tb[3] <= inner[3]):
                        continue
                    if any(BoxesMeet(tb, b, 0.3) for b in boxes) or any(BoxesMeet(tb, b, 0.6) for b in taken):
                        continue
                    if any(SegBoxGap(p, q, tb) < 0.4 for p, q in leaders):
                        continue
                    yield px, py, tb

        found = None
        for px, py, tb in Places(range(4)):
            own = PtBoxGap((px, py), fb)
            if all(PtBoxGap((px, py), b) >= own + ShopNearer for j, b in enumerate(boxes) if j != k):
                found = (px, py, tb, None)
                break
        if not found:
            for px, py, tb in Places(range(2, 24)):
                d = math.hypot(cx - px, cy - py)
                ux, uy = (cx - px) / d, (cy - py) / d
                s = min(tw / abs(ux) if abs(ux) > 1e-9 else float("inf"),
                        th / abs(uy) if abs(uy) > 1e-9 else float("inf")) + 0.5
                ex, ey, round_ = edges[k]
                e = ex if round_ else min(ex / abs(ux) if abs(ux) > 1e-9 else float("inf"),
                                          ey / abs(uy) if abs(uy) > 1e-9 else float("inf"))
                tail, tip = (px + ux * s, py + uy * s), (cx - ux * e, cy - uy * e)
                if any(SegBoxGap(tail, tip, b) < 0.3 for j, b in enumerate(boxes) if j != k):
                    continue
                if any(SegBoxGap(tail, tip, b) < 0.4 for b in taken):
                    continue
                if any(SegSeg(tail, tip, p, q) < 0.6 for p, q in leaders):
                    continue
                found = (px, py, tb, (tail, tip))
                break
        if not found:
            raise ValueError("shop drawing: no room for the tag of %s" % tag)
        out.append((found[0], found[1], found[3]))
        taken.append(found[2])
        if found[3]:
            leaders.append(found[3])
    return out


def ShopArrow(sh, x, y, dx, dy, length=3.0, width=1.0):
    """A filled arrowhead with its tip at (x, y), pointing along the unit axis (dx, dy)."""
    bx, by, px, py = x - dx * length, y - dy * length, -dy * width / 2, dx * width / 2
    sh.Add('<path d="M%s %s L%s %s L%s %s Z" style="fill:#000" stroke="none"/>'
           % (Fmt(x), Fmt(y), Fmt(bx + px), Fmt(by + py), Fmt(bx - px), Fmt(by - py)))


def ShopCell(sh, x, y, w, h, label, value, size=2.6, bold=False):
    """A title block cell: its frame, a small label at the top left and the value under it."""
    sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#000" stroke-width=".35"/>'
           % (Fmt(x), Fmt(y), Fmt(w), Fmt(h)))
    sh.Text(x + 1.2, y + 2.4, label, size=1.8)
    sh.Text(x + 1.2, y + h - 1.6, value, size=size, weight="bold" if bold else "normal")


def ShopWrap(text, width, size):
    """Lines of text no wider than width mm at character height size."""
    return textwrap.wrap(text, int(width / (size * ShopCapW)))


def ShopNotes(kind, unit="mm"):
    """The notes, only what the shop needs to make, mark and supply the plate."""
    no = ShopDwg[kind][0]
    d0, d1 = ShopDatums(kind)
    at = {tag: (x, y) for tag, x, y, _ in ShopRows(kind, unit)}
    if unit == "mm":
        first = "DIMENSIONS IN MILLIMETERS; THIS DRAWING GOVERNS. AN INCH VERSION IS DRAWING %s-IN." % no
        make = ("MAKE FROM deck_%s_plate.dxf (MILLIMETERS, LAYER CUT, IN THE FRAME OF THIS VIEW) BY ANY PROCESS "
                "THAT HOLDS THE TOLERANCES. THE FILE'S HOLES AND SLOTS ARE AT THEIR LEAST SIZE AND ITS OUTLINE AT "
                "ITS LARGEST: CUT TO THE MIDDLE OF EACH TOLERANCE, NOT ON THE FILE'S LINES. REPORT ANY DIFFERENCE "
                "BETWEEN THE FILE AND THIS DRAWING BEFORE CUTTING." % kind)
        f, out, inward = Fmt, ShopOutlineTol[0], ShopOutlineTol[1]
    else:
        first = ("DIMENSIONS IN INCHES, CONVERTED FROM DRAWING %s (MILLIMETERS), WHICH GOVERNS. EVERY TOLERANCE "
                 "ZONE HERE LIES INSIDE ITS ZONE THERE." % no)
        make = ("MAKE FROM deck_%s_plate.dxf (MILLIMETERS, LAYER CUT, IN THE FRAME OF THIS VIEW) BY ANY PROCESS "
                "THAT HOLDS THE TOLERANCES. THE FILE IS ON THE MILLIMETER LIMITS (HOLES AND SLOTS AT THEIR LEAST, "
                "THE OUTLINE AT ITS LARGEST), JUST OUTSIDE THESE: CUT TO THE MIDDLE OF EACH TOLERANCE, NOT ON THE "
                "FILE'S LINES. REPORT ANY OTHER DIFFERENCE OVER .001 BEFORE CUTTING." % kind)
        f, out, inward = InFmt, InchOutlineTol[0], InchOutlineTol[1]
    if out == 0:
        edge = "ON ITS NOMINAL LINE OR UP TO %s INSIDE IT, NEVER OUTSIDE" % f(inward)
    elif out < 0:
        edge = "%s TO %s INSIDE ITS NOMINAL LINE" % (f(-out), f(inward))
    else:
        edge = "UP TO %s OUTSIDE OR %s INSIDE ITS NOMINAL LINE" % (f(out), f(inward))
    return [first, make,
            "DATUMS: THE CENTERS OF HOLES %s (X %s, Y %s) AND %s (Y %s). MEASURE EVERY CENTER AND EDGE FROM "
            "THEM, NOT FROM THE CUT EDGES. EACH EDGE LIES %s." % (d0, at[d0][0], at[d0][1], d1, at[d1][1], edge),
            "ALL HOLES AND SLOTS THRU. DEBURR EVERY EDGE, HOLE AND SLOT ON BOTH FACES.",
            ] + ([  # revs C and D only opened holes or dropped the feet's, so a rev B or C plate opens to rev D
            # (the upper plate's rev A has cable slot D1 elsewhere, so it does not). The base plate's rev A differs from
            # its rev B only in where A1 to A4 stand, at the posts, so rev B's tags are rev A's too.
            "A REV B OR C PLATE: OPEN ITS SMALLER HOLES AND SLOTS TO SIZE, SAME CENTERS. REV C'S %s; REV B'S %s."
            % (ShopRetag(kind, "C"), ShopRetag(kind, "B")) if kind == "upper" else
            "A REV A, B OR C PLATE MAY KEEP ITS A1-A4; OPEN SMALLER HOLES. REV C'S %s; REV A, B: %s."
            % (ShopRetag(kind, "C"), ShopRetag(kind, "B").replace(" IS ", "=").replace(" ARE ", "="))]
            if ShopRevs[kind][-1][0] == "D" else []) + [
            'MARK THE PART NUMBER "%s REV %s"%s IN PERMANENT INK ON THE FACE SHOWN, NEAR THE ORIGIN.'
            % (no, ShopRevs[kind][-1][0], "" if unit == "mm" else " (THE MILLIMETER DRAWING'S NUMBER)"),
            "THE CUSTOMER MAY SUPPLY THE MATERIAL AS ONE 18 X 24 IN SHEET OF 5052: USE IT AS SUPPLIED, NO "
            "CERTIFICATE NEEDED." +
            (" CUT THE PLATE FROM ONE CORNER AND RETURN THE REST IN ONE PIECE." if kind == "base" else "")]


def BuildShopPlate(kind, unit="mm"):
    """The part drawing of one deck plate for the shop, in millimeters or inches ("mm" or "in"): the
    plate at 1:2 in the DXF's frame with every feature tagged, the hole and slot chart, the notes, the
    title and revision blocks."""
    no, title = ShopName(kind, unit)
    length, width = ShopExtent(unit)
    W, H = ShopPage
    M, S, T = ShopMargin, ShopScale, ShopTextH
    sh = Sheet("%s %s" % (no, title), size=ShopPage)
    sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#000" stroke-width=".7"/>'
           % (Fmt(M), Fmt(M), Fmt(W - 2 * M), Fmt(H - 2 * M)))
    feats = ShopFeatures(kind)

    # ------------------------------------------------ the plate
    v = View(sh, 34.0, 20.0, BoxD, BoxW, S)
    outline, holes, slots = PlateGeom(kind)
    v.Poly(outline, fill="#fff", stroke=0.6)
    for x, y, d in holes:
        v.Hole(x, y, d, stroke=0.4)
    for s in slots:
        v.Obround(*s, stroke=0.4)
    for _, x, y, _, shape in feats:
        hx, hy = ShopHalf(shape, S)
        sh.Wire([(v.X(x) - hx, v.Y(y)), (v.X(x) + hx, v.Y(y))], "sg")
        sh.Wire([(v.X(x), v.Y(y) - hy), (v.X(x), v.Y(y) + hy)], "sg")
    for (tag, _, _, _, _), (px, py, leader) in zip(feats, ShopTags(v, feats)):
        sh.Text(px, py + ShopTagH * 0.375, tag, size=ShopTagH, anchor="middle", weight="bold")
        if leader:
            (ax, ay), (bx, by) = leader
            d = math.hypot(bx - ax, by - ay)
            sh.Add('<path d="M%s %s L%s %s" stroke="#000" stroke-width=".25"/>'
                   % (Fmt(ax), Fmt(ay), Fmt(bx - (bx - ax) / d * 2.0), Fmt(by - (by - ay) / d * 2.0)))
            ShopArrow(sh, bx, by, (bx - ax) / d, (by - ay) / d, length=2.2, width=0.75)
    x0, x1, yt, yb = v.X(0), v.X(BoxD), v.Y(BoxW), v.Y(0)
    xm, ym = (x0 + x1) / 2, (yt + yb) / 2
    sh.Text(xm, yt - 2.0, "BOX RIGHT WALL", size=2.5, anchor="middle")
    sh.Text(xm, yb + 4.5, "BOX LEFT WALL", size=2.5, anchor="middle")
    sh.Text(x0 - 2.0, ym, "BOX FRONT", size=2.5, anchor="middle", rot=-90)
    sh.Text(x1 + 4.0, ym, "BOX BACK", size=2.5, anchor="middle", rot=-90)
    # the origin and the axes of the hole chart, as in the DXF
    sh.Add('<path d="M%s %s H%s M%s %s V%s" stroke="#000" stroke-width=".4"/>'
           % (Fmt(x0 + 1.5), Fmt(yb + 7.5), Fmt(x0 + 16), Fmt(x0 - 7.5), Fmt(yb - 1.5), Fmt(yb - 16)))
    ShopArrow(sh, x0 + 18.5, yb + 7.5, 1, 0)
    ShopArrow(sh, x0 - 7.5, yb - 18.5, 0, -1)
    sh.Text(x0 + 20.5, yb + 8.6, "X", size=T, weight="bold")
    sh.Text(x0 - 7.5, yb - 20.5, "Y", size=T, anchor="middle", weight="bold")
    sh.Text(x0 - 1.5, yb + 4.5, "0, 0", size=2.5, anchor="end", weight="bold")
    # overall size: length below, width on the right
    yd = yb + 13.5
    for x in (x0, x1):
        sh.Wire([(x, yb + 1.0), (x, yd + 1.5)], "sg")
    sh.Wire([(x0, yd), (x1, yd)], "sg")
    ShopArrow(sh, x0, yd, -1, 0)
    ShopArrow(sh, x1, yd, 1, 0)
    sh.Text(xm, yd - 1.0, length, size=T, anchor="middle")
    xd, gap = x1 + 15.5, T * 0.5 + 1.2
    for y in (yt, yb):
        sh.Wire([(x1 + 1.0, y), (xd + 1.5, y)], "sg")
    sh.Wire([(xd, yt), (xd, ym - gap)], "sg")
    sh.Wire([(xd, ym + gap), (xd, yb)], "sg")
    ShopArrow(sh, xd, yt, 0, -1)
    ShopArrow(sh, xd, yb, 0, 1)
    sh.Text(xd, ym + T * 0.36, width, size=T, anchor="middle")
    sh.Text(xm, yb + 21.0, "VIEW AS IN THE DXF, SCALE 1:%d" % S, size=3.5, anchor="middle", weight="bold")

    # ------------------------------------------------ notes, under the view
    nx, ny, lead, right = 14.0, yb + 27.5, T * 1.2, x1 + 3.5
    sh.Text(nx, ny, "NOTES", size=T, weight="bold")
    ny += lead
    notes = ShopNotes(kind, unit)
    datumNote = 1 + next(i for i, n in enumerate(notes) if n.startswith("DATUMS:"))
    for i, note in enumerate(notes):
        for j, line in enumerate(ShopWrap(note, right - nx - 6.0, T)):
            if j == 0:
                sh.Text(nx, ny, "%d." % (i + 1), size=T)
            sh.Text(nx + 6.0, ny, line, size=T)
            ny += lead
    if ny - lead > H - M - 2.0:
        raise ValueError("%s: the notes run %.1f mm past the border" % (no, ny - lead - (H - M - 2.0)))

    # ------------------------------------------------ revision block, top right
    rx, rw = W - M - 120.0, 120.0
    revs = ShopRevs[kind]
    rev, revDate = revs[-1][0], revs[0][2]       # the current revision; the date first drawn
    # DESCRIPTION was 66 wide and REV 12, DATE 24, BY 18 until rev C's text needed the room (issue #516)
    cols = [("REV", 10.0), ("DESCRIPTION", 78.0), ("DATE", 22.0), ("BY", 10.0)]
    rh = 5.0                                     # a revision row: 7 until rev C, 6 until rev D made four (#527)
    for r in revs:
        for (head, cw), cell in zip(cols, r):
            if len(cell) * 2.6 * ShopCapW > cw - 2.0:
                raise ValueError("%s: revision %s's %s %r is wider than its %s mm column" % (no, r[0], head, cell,
                                                                                          Mm(cw)))
    cx = rx
    for i, (head, cw) in enumerate(cols):
        sh.Add('<rect x="%s" y="%s" width="%s" height="5" fill="#E6E6E6" stroke="#000" stroke-width=".35"/>'
               % (Fmt(cx), Fmt(M), Fmt(cw)))
        sh.Text(cx + cw / 2, M + 3.7, head, size=2.2, anchor="middle", weight="bold")
        for j, r in enumerate(revs):
            sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#000" stroke-width=".35"/>'
                   % (Fmt(cx), Fmt(M + 5 + rh * j), Fmt(cw), Fmt(rh)))
            sh.Text(cx + cw / 2, M + 5 + rh * j + rh / 2 + 0.95, r[i], size=2.6, anchor="middle")
        cx += cw

    # ------------------------------------------------ hole and slot chart, under the revision block
    cy = M + 5 + rh * len(revs) + 7.5
    sh.Text(rx, cy, "HOLE AND SLOT CHART", size=T, weight="bold")
    cols = [("TAG", 14.0, "middle"), ("X", 22.0, "end"), ("Y", 22.0, "end"), ("SIZE", 62.0, "start")]
    rowH, cy = 4.4, cy + 2.0
    rows = ShopRows(kind, unit)

    def Row(cells, fill, bold):
        sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="#000" stroke-width=".25"/>'
               % (Fmt(rx), Fmt(cy), Fmt(rw), Fmt(rowH), fill))
        cxx = rx
        for (_, cw, anchor), s in zip(cols, cells):
            tx = {"middle": cxx + cw / 2, "end": cxx + cw - 2.0, "start": cxx + 2.0}[anchor]
            sh.Text(tx, cy + rowH - 1.15, s, size=T, anchor=anchor, weight="bold" if bold else "normal")
            cxx += cw

    Row([c[0] for c in cols], "#E6E6E6", True)
    for k, row in enumerate(rows):
        cy += rowH
        Row(row, "#F2F2F2" if k % 2 else "#fff", False)
    xs = rx
    for _, cw, _ in cols[:-1]:            # column lines over the row fills
        xs += cw
        sh.Add('<path d="M%s %s V%s" stroke="#000" stroke-width=".25"/>'
               % (Fmt(xs), Fmt(cy - rowH * len(rows)), Fmt(cy + rowH)))
    cy += rowH + 4.0
    nHoles = sum(1 for f in feats if f[4][0] == "hole")
    nSlots = len(feats) - nHoles
    chartNotes = ["X, Y: CENTER FROM THE ORIGIN 0, 0, THE NOMINAL LOWER LEFT CORNER. DATUMS: NOTE %d." % datumNote]
    if nSlots:
        chartNotes += ["SLOT W X L: WIDTH X OVERALL LENGTH, FULL-RADIUS ENDS, LONG AXIS ALONG X OR Y.",
                       "%d HOLES AND %d SLOTS, ALL THRU." % (nHoles, nSlots)]
    else:
        chartNotes += ["%d HOLES, ALL THRU." % nHoles]
    for note in chartNotes:
        for line in ShopWrap(note, rw, 2.5):
            sh.Text(rx, cy, line, size=2.5)
            cy += 3.4
    tbH, tbW = 56.0, 150.0
    tx, ty = W - M - tbW, H - M - tbH
    if cy > ty - 2.0:
        raise ValueError("%s: the chart runs %.1f mm into the title block" % (no, cy - (ty - 2.0)))

    # ------------------------------------------------ title block, bottom right
    tolW = 55.0
    sh.Add('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#000" stroke-width=".5"/>'
           % (Fmt(tx), Fmt(ty), Fmt(tbW), Fmt(tbH)))
    sh.Add('<path d="M%s %s V%s" stroke="#000" stroke-width=".35"/>' % (Fmt(tx + tolW), Fmt(ty), Fmt(ty + tbH)))
    d0, d1 = ShopDatums(kind)
    f, pos, size, edge = ((Fmt, ShopPosTol, ShopSizeTol, ShopOutlineTol) if unit == "mm"
                          else (InFmt, InchPosTol, InchSizeTol, InchOutlineTol))
    tol = ["DIMENSIONS IN %s" % ("MILLIMETERS" if unit == "mm" else "INCHES"),
           "CENTERS %s%s FROM %s, %s" % (PlusMinus, f(pos), d0, d1),
           "HOLE, SLOT SIZES +%s / -%s" % (f(size[0]), f(size[1])),
           "EDGES %s%s / -%s (NOTE %d)" % ("-" if edge[0] < 0 else "+", f(abs(edge[0])), f(edge[1]), datumNote),
           "DEBURR ALL EDGES"]
    sh.Text(tx + 1.5, ty + 4.5, "UNLESS OTHERWISE SPECIFIED:", size=2.2, weight="bold")
    for i, s in enumerate(tol):
        sh.Text(tx + 1.5, ty + 10.0 + i * 4.2, s, size=2.5, weight="bold" if i == 0 else "normal")
    sh.Text(tx + 1.5, ty + tbH - 3.0, "DO NOT SCALE DRAWING", size=2.5, weight="bold")
    mx0, mw = tx + tolW, tbW - tolW
    ShopCell(sh, mx0, ty, mw, 13.0, "TITLE", title, size=4.2, bold=True)
    sh.Text(mx0 + mw - 1.2, ty + 2.4, "RMR CONTROL BOX", size=1.8, anchor="end")
    ShopCell(sh, mx0, ty + 13.0, mw, 8.0, "MATERIAL", "AL 5052-H32 SHEET, 0.063 IN (1.59 MM), ASTM B209"
             if unit == "mm" else "AL 5052-H32 SHEET, .063 THICK, ASTM B209")
    ShopCell(sh, mx0, ty + 21.0, mw, 8.0, "FINISH", "NONE, MILL FINISH: NO ANODIZE, PAINT OR COATING")
    ShopCell(sh, mx0, ty + 29.0, 70.0, 12.0, "DWG NO", no, size=4.0, bold=True)
    ShopCell(sh, mx0 + 70.0, ty + 29.0, mw - 70.0, 12.0, "REV", rev, size=4.0, bold=True)
    cx = mx0
    for label, val, cw in [("SIZE", "B", 18.0), ("SCALE", "1:%d" % S, 22.0), ("QTY", "1", 18.0),
                           ("SHEET", "1 OF 1", mw - 58.0)]:
        ShopCell(sh, cx, ty + 41.0, cw, 7.5, label, val)
        cx += cw
    cx = mx0
    for label, val, cw in [("DRAWN", ShopDrawn, 35.0), ("DATE", revDate, 30.0), ("CHECKED", "", mw - 65.0)]:
        ShopCell(sh, cx, ty + 48.5, cw, 7.5, label, val)
        cx += cw
    return sh


def ShopParse(row, unit="mm"):
    """(kind, x, y, sizes, along) read back from a printed chart row (ShopRows), in the row's unit."""
    tag, xs, ys, size = row
    num = r"(\d+\.\d)" if unit == "mm" else r"(\d*\.\d{3})"
    slot = re.fullmatch(r"SLOT %s X %s, ALONG ([XY])" % (num, num), size)
    hole = re.fullmatch(re.escape(Dia) + num + " THRU", size)
    if slot:
        return ("slot", float(xs), float(ys), (float(slot.group(1)), float(slot.group(2))), slot.group(3))
    if hole:
        return ("hole", float(xs), float(ys), (float(hole.group(1)),), None)
    raise ValueError("shop drawing: %s's size %r does not read back" % (tag, size))


def ShopChecks(outDir):
    """Raise unless each plate's geometry is the one its newest revision pins (ShopGeomPin), a hole at
    its smallest size and the worst corner of its position zone still passes its screw at true
    position, and each plate's DXF, read back from outDir, holds the plate's outline and exactly the
    features of its chart as printed: each centre within the 0.005 mm that printing to 0.01 rounds off,
    each size exact (a size that does not print exactly to 0.1 mm fails). Returns [(file, holes, slots)]."""
    for kind in ("base", "upper"):
        if ShopGeomId(kind) != ShopGeomPin[kind]:
            raise ValueError("deck %s plate: its geometry is %s, but revision %s pins %s. Add a revision to "
                             "ShopRevs and set ShopGeomPin to the new id."
                             % (kind, ShopGeomId(kind), ShopRevs[kind][-1][0], ShopGeomPin[kind]))
    worst = ShopPosTol * math.sqrt(2)
    for hole, screw in ShopScrews:
        if worst >= (hole - ShopSizeTol[1] - screw) / 2:
            raise ValueError("shop drawings: a centre %.2f mm off leaves no float for an M%g in a %.1f mm hole"
                             % (worst, screw, hole - ShopSizeTol[1]))
    corners = sorted((x, y) for x in (0.0, BoxD) for y in (0.0, BoxW))
    out = []
    for kind in ("base", "upper"):
        name = "deck_%s_plate.dxf" % kind
        with open(os.path.join(outDir, name), encoding="ascii") as f:
            extent, contours = ReadDxf(f.read())
        if abs(extent[0] - BoxD) > 1e-3 or abs(extent[1] - BoxW) > 1e-3:
            raise ValueError("%s: extent %r, the drawing has %s x %s" % (name, extent, Mm(BoxD), Mm(BoxW)))
        got, outlines = [], 0
        for c in contours:
            s = DxfShape(c)
            if s[0] == "pg":
                pts = sorted(s[1])
                if len(pts) != 4 or any(math.hypot(p[0] - q[0], p[1] - q[1]) > 1e-3 for p, q in zip(pts, corners)):
                    raise ValueError("%s: a contour that is neither the outline, a hole nor a slot" % name)
                outlines += 1
                continue
            _, a, b, r, _ = s
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            if length < 1e-6:
                got.append(("hole", a[0], a[1], (2 * r,), None))
            else:
                along = "X" if abs(b[0] - a[0]) > abs(b[1] - a[1]) else "Y"
                got.append(("slot", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (2 * r, length + 2 * r), along))
        if outlines != 1:
            raise ValueError("%s: %d outlines" % (name, outlines))
        rows = ShopRows(kind)
        for row in rows:
            k, x, y, sizes, along = ShopParse(row)
            for i, (gk, gx, gy, gs, ga) in enumerate(got):
                if (gk == k and ga == along and abs(gx - x) <= 0.0051 and abs(gy - y) <= 0.0051
                        and all(abs(p - q) < 1e-6 for p, q in zip(gs, sizes))):
                    del got[i]
                    break
            else:
                raise ValueError("%s: nothing in the file matches %s as printed: %s" % (name, row[0], row))
        if got:
            raise ValueError("%s: %d features missing from the chart, the first at (%.3f, %.3f)"
                             % (name, len(got), got[0][1], got[0][2]))
        nHoles = sum(1 for row in rows if ShopParse(row)[0] == "hole")
        out.append((name, nHoles, len(rows) - nHoles))
    return out


def ShopInchChecks():
    """Raise unless every tolerance zone of the inch sheets, as printed, lies inside the millimeter
    sheet's, as printed, both measured from datum A1 as note 3 measures them (A3 only sets the direction
    of x, so it must share A1's y): each centre's square, each size's band, and the band of each edge
    about its nominal line. A plate that meets an inch sheet then meets its millimeter sheet, and
    ShopChecks' float and file checks hold for it too. Returns the number of features checked."""
    k = 25.4
    posMm, posIn = float(Fmt(ShopPosTol)), float(InFmt(InchPosTol))
    sizeMm, sizeIn = [float(Fmt(t)) for t in ShopSizeTol], [float(InFmt(t)) for t in InchSizeTol]
    edgeMm = [float(Fmt(t)) for t in ShopOutlineTol]
    edgeIn = [math.copysign(float(InFmt(abs(t))), t) for t in InchOutlineTol]
    lengthMm, widthMm = (float(t) for t in ShopExtent())
    lengthIn, widthIn = (float(t) for t in ShopExtent("in"))
    count = 0
    for kind in ("base", "upper"):
        mm, inch = ShopRows(kind), ShopRows(kind, "in")
        if [r[0] for r in mm] != [r[0] for r in inch]:
            raise ValueError("deck %s plate: the inch chart's tags differ from the millimeter chart's" % kind)
        pm = {r[0]: ShopParse(r) for r in mm}
        pi = {r[0]: ShopParse(r, "in") for r in inch}
        d0, d1 = ShopDatums(kind)
        if pm[d0][2] != pm[d1][2] or pi[d0][2] != pi[d1][2]:
            raise ValueError("deck %s plate: datums %s and %s do not share a y" % (kind, d0, d1))
        om, oi = pm[d0][1:3], pi[d0][1:3]
        # each edge's nominal line, as its distance from A1, with its band: outward, then inward
        for side, dm, di in (("front", om[0], oi[0]), ("back", lengthMm - om[0], lengthIn - oi[0]),
                             ("left wall", om[1], oi[1]), ("right wall", widthMm - om[1], widthIn - oi[1])):
            if ((di + edgeIn[0]) * k > dm + edgeMm[0] + 1e-9 or (di - edgeIn[1]) * k < dm - edgeMm[1] - 1e-9):
                raise ValueError("deck %s plate: the %s edge's band, %s in from %s, leaves the one %s mm from it"
                                 % (kind, side, InFmt(di), d0, Fmt(dm)))
        for tag in pm:
            ka, xa, ya, sa, la = pm[tag]
            kb, xb, yb, sb, lb = pi[tag]
            if (ka, la, len(sa)) != (kb, lb, len(sb)):
                raise ValueError("deck %s plate, %s: a %s in the inch chart, a %s in the millimeter chart"
                                 % (kind, tag, kb, ka))
            for p, q, p0, q0 in ((xa, xb, om[0], oi[0]), (ya, yb, om[1], oi[1])):
                if abs((q - q0) * k - (p - p0)) + posIn * k > posMm + 1e-9:
                    raise ValueError("deck %s plate, %s: the zone %s in from %s leaves the one %s mm from it"
                                     % (kind, tag, InFmt(q - q0), d0, Fmt(p - p0)))
            for p, q in zip(sa, sb):
                if (q - sizeIn[1]) * k < p - sizeMm[1] - 1e-9 or (q + sizeIn[0]) * k > p + sizeMm[0] + 1e-9:
                    raise ValueError("deck %s plate, %s: the band of %s in leaves the one of %s mm"
                                     % (kind, tag, InFmt(q), p))
            count += 1
    return count


# ---------------------------------------------------------------- bill of materials

# Sourcing (ADR-0009): Amazon for the rail, the hardware, the sheet stock and the PE parts;
# McMaster only for the slotted duct, which Amazon does not sell at these sizes for less (2 m of
# 1 x 1 1/2 in duct was $47.84 there on BomDate). Amazon prices, ASINs and pack contents were
# read on amazon.com on BomDate; the two duct prices are the McMaster reading of 2026-10-15,
# because its pages would not load on BomDate. Prices change: check them before ordering.
# Quantities come from the frame, panel and bonding constants above.
BomDate = "2026-10-17"
Amz, Mc = "Amazon", "McMaster"
Trc = "TRC Electronics"            # Mean Well distributor: the 12 V DC-DC (issue #220)
Dk = "Digi-Key"                    # the screen's plug pigtail (issue #220)
Dc12Date = "2026-11-12"            # its price, read at TRC; Amazon refused automated reads that day
DdrDate = "2026-11-23"             # the two DDR-30G-5 (ADR-0021, issue #244), read at TRC
DdrEff = 0.85                      # DDR-30G-5 efficiency, typical (DDR-30-SPEC, 2026-03-31)
# The screen's 12 V (ADR-0020): the screen is rated 12 V 2 A and its adapter 12.0 V 3.0 A (the owner's photos
# of both labels, 2026-11-12); the supply is sized for the adapter.
# The plug's pigtail is taken as 6 ft of 18 AWG stranded copper, 7.95 ohm per 1000 ft at 75 C (NEC
# Chapter 9 Table 8), so at the adapter's full current both conductors together drop ScreenDrop() volts.
ScreenAmps, ScreenVolts, PigtailM, Awg18OhmPerM = 3.0, 12.0, 6 * 0.3048, 7.95 / 304.8
Dc12Eff, Dc12InMin = 0.91, 22.0       # DDR-60G-12 efficiency at 24 V in (DDR-60-SPEC), and the least input
                                      # voltage assumed at it after FB1 and the slot 2 run


def ScreenDrop():
    """(volts lost in the pigtail at ScreenAmps, the DC-DC's input current at the most input power)."""
    return 2 * PigtailM * Awg18OhmPerM * ScreenAmps, ScreenVolts * ScreenAmps / Dc12Eff / Dc12InMin


# Purchase plan per line (issue #145), the CSV's Plan column; BomCsv sums the totals by it. Buy:
# order it; the gantry PE wire is bought with the box (owner, 2026-10-18, issue #149), and the bond
# survey only sets how much of it the gantry takes. LabFirst: the control box's screws, nuts and
# rod; take them from the lab's bins first and buy only what is missing. Optional: the cutting
# tools, since the shop's saw or Misumi cut to order would do instead. NotBought: every unpriced
# line.
Buy, LabFirst, Optional, NotBought = "buy", "lab stock first", "optional", "not bought"
RollM = 15.24                      # one 50 ft roll of wire
# The 12 AWG power runs of sheet 2, copper THHN/THWN-2, one 25 ft roll per colour (issue #158): the
# 12 AWG hookup wire of the 2026-09-14 order is copper-clad aluminum. Colours: US practice for the
# mains (white is the neutral); red keeps +24 V apart from the black line conductor. The 0 V trunk, blue here until
# issue #570, is 10 AWG now (BomRows()).
Thhn12 = [("black", "B0G13JNC44", 18.99, "mains L from the inlet through K1 to the PSU"),
          ("white", "B0G13KR5LS", 16.99, "mains N, the same path"),
          ("red", "B0G13QR6XF", 16.99, "+24 V: PSU V+ to F3, F3 to K2 and FB1, K2 to K3, K3 to FB2")]
# Copper and aluminum resistivity at 20 C, ohm m: CCA conducts like a copper wire of area A x ratio.
RhoCu, RhoAl = 1.68e-8, 2.65e-8
# Cutting the 2020 sticks in house (issue #145): a 10 in miter saw whose maker lists aluminum, a blade
# made for thin aluminum, and an engineer's square to set the saw and check each end. From the
# Metabo HPT C10FCG2 owner's manual (p. 6 specifications; p. 7 "Applications: Wood and aluminum
# sash.") and the Amazon listings of the blade (Diablo D10100N) and the square (Kinex 4034-12-010),
# read on ToolDate, as were the M4 packs added with them, the socket head packs that replaced the
# button heads (issue #149) and the gantry PE wire.
ToolDate = "2026-10-18"
WireDate = "2026-10-22"            # prices of the 14 and 18 AWG copper and the F3 lines (issue #205)
SawRpm, SawMaxKerf = 5000.0, 7 / 64 * 25.4    # C10FCG2: no-load speed; the widest kerf it takes
BladeMaxRpm, BladeKerf = 6000.0, 0.091 * 25.4  # D10100N: 10 in, 100 TCG teeth, 5/8 in arbor
SquareErr, SquareL = 0.015, 100.0              # Kinex 4034-12-010, DIN 875/1: 15 um over its 100 mm blade
EndSquare = 0.1                                # wanted: a cut end within 0.1 mm across the 20 mm face


def CutToolChecks():
    """Raise unless the blade is rated above the saw's speed, its kerf fits the saw and stays within
    the cut list's Kerf, and the square's error is under a tenth of the end tolerance. Returns (the
    end tolerance, the square's error) in degrees."""
    if BladeMaxRpm < SawRpm:
        raise ValueError("blade rated %d rpm on a %d rpm saw" % (BladeMaxRpm, SawRpm))
    if BladeKerf > SawMaxKerf or BladeKerf > Kerf:
        raise ValueError("blade kerf %.2f mm: the saw takes %.2f, the cut list allows %.2f"
                         % (BladeKerf, SawMaxKerf, Kerf))
    endDeg = math.degrees(math.atan(EndSquare / Frame))
    sqDeg = math.degrees(math.atan(SquareErr / SquareL))
    if sqDeg > endDeg / 10:
        raise ValueError("the square (%.3f deg) cannot set a %.2f deg end" % (sqDeg, endDeg))
    return endDeg, sqDeg


def Link(src, part):
    if src == Amz and part not in ("", "-"):
        return "https://www.amazon.com/dp/%s" % part
    if src == Mc:
        return "https://www.mcmaster.com/%s/" % part
    if src == Dk:
        return "https://www.digikey.com/en/products/result?keywords=%s" % part
    if src == Trc:
        return "https://www.trcelectronics.com/products/mean-well-%s" % part.lower()
    return ""


# The deck plates' screws since issue #516, all M5: McMaster 18-8 packs where their pages were read on
# PlateFastDate ({screw: (part, pack, price)}); a screw without an entry comes from the lab's M5 stock, which is on
# hand (owner, 2026-12-11), unpriced. PlateNut is the rail and duct screws' plain nut (issue #535) and PlateNutH its
# height, both from its page, read the same day.
PlateFastDate = "2026-12-11"
InletDate = "2026-12-17"           # prices of the inlet, its cord and connectors and the PK7GTA bars (issue #546)
FanDate = "2026-12-22"             # the outlet fan's listing price and the finger guard's sizes (issue #571)
PlateFast = {"M5 x 10": ("91292A124", 100, 13.07), "M5 x 12": ("91292A125", 100, 14.86)}
PlateNut, PlateNutH = ("91828A241", 100, 9.77), 4.0   # part, pack, price; DIN 934, 8 across flats
# The M6 post ends' hardware (issue #527), read on McMaster's product pages on PlateFastDate.
PostFastStud, PostFastLid = ("94595A329", 5, 8.33), ("91292A141", 25, 10.50)   # part, pack, price
PostTapPart, PostDrillPart = ("8305A37", 9.96), ("2951A137", 3.67)


def ScrewLine(screw, qty, use, note):
    """A BomRows() line for qty socket head screws through a deck plate (issue #516)."""
    thread, L = screw.split(" x ")
    desc = "18-8 stainless socket head screw %s x %s mm thread, %s mm long, fully threaded" % (
        thread, Mm(ThreadPitch[thread]), L)
    note = note + ". " if note else ""
    if screw in PlateFast:
        part, pack, price = PlateFast[screw]
        return ("Frame", Mc, LabFirst, "Socket head %s, 18-8, %d" % (screw, pack), part, "McMaster " + desc,
                qty, "pack of %d" % pack, -(-qty // pack), price, use, note + "Price read %s" % PlateFastDate)
    return ("Frame", "lab stock", NotBought, "Socket head %s, 18-8 or 304" % screw, "-", desc, qty, "each", 0, None,
            use, note + "From the lab's M5 stock (on hand, owner, 2026-12-11); no pack priced yet")


def BomRows():
    """(section, source, plan, item, part or ASIN, description, qty needed, order unit, units to
    order, price per unit or None, used for, notes)."""
    mounts = len(MountBrackets())
    brackets = FrameBrackets + mounts
    gantry = GantryChecks()
    ringScrews = len(RingHoles())  # per plate
    legs = len(BracketSlots())
    panelScrews = sum(n * k for _, n, _, _, _, k in EnclosurePanels())
    bonds, jumpers = BondSummary()
    railBonds = sum(n for _, _, n, land in BondPoints() if land.startswith("tapped"))
    lugs = sum(n for _, _, n, land in BondPoints() if "ring lug" in land)
    nBars = sum(b for _, b in bonds.values())
    barWires = sum(1 for b in GroundBars for t in BarLandings[b] for c, _ in t if c == "plate") + sum(
        1 for b in GroundBars for t in BarLandings[b] for c, _ in t if c == "bars") // 2
    sticks, pieces = NestSticks(), CutPieces()
    nPieces = sum(n for _, n, _, _ in pieces)
    op = OpBomUse()                # the operator panel's 2020 frame (issue #219) draws on the same stock
    fits = {j: s for j, s, _, _ in ScrewFits()}
    PostTapChecks()
    plateScr, plateLeg = fits["base plate to bottom ring, from below"], fits["upper-post bracket leg through the upper plate"]
    if fits["upper plate to mid ring"] != plateScr:
        raise ValueError("the two plates' ring screws differ: %s, %s" % (plateScr, fits["upper plate to mid ring"]))
    thru = sorted({(t, L) for _, t, L, _, _ in ThroughScrews})
    if len(thru) != 1:
        raise ValueError("the rail and duct screws differ: %s" % thru)
    thruThread, thruScr, thruHead = thru[0][0], "%s x %d" % thru[0], SocketHead[thru[0][0]]
    # the kit's sliding nuts: 2 per bracket and one per plate screw; enough kits for both
    kitNuts = 2 * (FrameBrackets + op["brackets"]) + 2 * ringScrews   # the mount brackets take roll-in nuts
    kits = max(-(-(brackets + op["brackets"] + 1) // 40), -(-kitNuts // 80))
    nSheets = PanelNest()
    nEntries = PanelChecks()
    dinRails = [s for s in DeckSolids() if s["kind"] == "rail"]
    dinCuts = NestDinRails()
    dinLen = [max(s["box"][2] - s["box"][0], s["box"][3] - s["box"][1]) for s in dinRails]
    dinScrews = sum(max(2, 1 + math.ceil(L / 150.0)) for L in dinLen)   # one per 150 mm, 2 at least
    ductLen = {w: sum(max(b[2] - b[0], b[3] - b[1]) for _, b, wd, _, _ in Ducts() if wd == w)
               for w in (DuctNarrow, DuctWide)}
    trim = sum(2 * (max(s[2] - s[0], s[3] - s[1]) - min(s[2] - s[0], s[3] - s[1]))
               + math.pi * min(s[2] - s[0], s[3] - s[1]) for s in CableSlots)
    lugs += 2                      # each plate's PE stud
    wireM = (jumpers + barWires) * JumperM
    boxRolls = math.ceil(wireM / RollM) - 1   # the wire on hand covers what is left
    narrowDuct, wideDuct = ductLen[DuctNarrow], ductLen[DuctWide]
    ductScrews = sum(max(2, 1 + math.ceil(max(b[2] - b[0], b[3] - b[1]) / 150.0)) for _, b, _, _, _ in Ducts())
    clipNames = {"TB6600": "TB6600",
                 "Mega": "Mega carrier", "PSU6": "servo PSU",
                 "PSU5": "5 V PSU"}
    clips = {}
    for s in DeckSolids():
        if s["mount"] == "clip":
            clips[s["key"]] = clips.get(s["key"], 0) + 1
    endDeg, sqDeg = CutToolChecks()
    read = "Price read %s" % ToolDate
    wread = "Price read %s" % WireDate
    blocks = BlocksNeeded(TerminalColors(DeckSheet("lower")[1], DeckSheet("upper")[1]))
    peBlocks = PeBlocksNeeded()
    feet = len(FootCentres)
    mnt = gantry["mounts"]["right"]
    nButton = len(ButtonScrews())
    washers = mounts * mnt["head washers"]
    bendAl, railI = DinRailBend(EAluminum)
    ccaMm2 = 3.31 * RhoCu / RhoAl              # 12 AWG CCA as an equivalent copper area
    wire = [("Power wiring", Amz, Buy, "12 AWG stranded THHN, %s, 25 ft" % colour, part,
             "YDDECW THHN/THWN-2 12 AWG stranded copper, 600 V, 90 C, UL 83, nylon over PVC, 25 ft, %s" % colour,
             "the 12 AWG runs of sheet 2", "25 ft roll", 1, price, use,
             ("Copper only: the 2026-09-14 order's 12 AWG is copper-clad aluminum (Not in this BoM). 12 AWG "
              "copper is rated 30 A at 90 C (NEC Table 310.16). " if i == 0 else "") + read)
            for i, (colour, part, price, use) in enumerate(Thhn12)]
    return [
        # ---- frame
        ("Frame", Amz, Buy, "2020 rail, 6 mm slot, 1000 mm, silver, 10-pack", "B08PQPJYHX",
         "IXGNIJ 10 pcs 1000 mm T-slot 2020 European standard anodized rail, 6063-T5, cut +/-0.5 mm",
         "%d sticks" % (len(sticks) + op["sticks"]), "10-pack", 1, 74.99,
         "%d pieces, %d mm: the sheet 4 cut list; the operator panel's frame, %d sticks (OpFrameCuts)"
         % (nPieces, round(sum(n * L for _, n, L, _ in pieces)), op["sticks"]),
         "%d sticks spare. 6 mm slot per the brand's comparison table; measure depth and lip on the first"
         % (10 - len(sticks) - op["sticks"])),
        ("Frame", Amz, Buy, "Corner bracket kit, 2020, 40 sets", "B0FK9W8KGW",
         "TOCLUX 40 cast corner brackets 17 x 20 mm, 80 M5 sliding T-nuts, 80 M5 socket cap screws, hex key",
         brackets + op["brackets"], "kit of 40", kits, 24.99,
         "bottom 8, lower posts to mid ring 8, mid ring 4, upper posts 8, lid ring 4, gantry mount %d (right), "
         "operator panel risers %d; one more for the length stop. Sliding T-nuts: 2 per frame and operator panel bracket (the upper posts' "
         "second nut takes the plate leg's %s), and the plate screws %d (%d per plate, %d of the base plate's under the "
         "feet), %d of the %d"
         % (mounts, op["brackets"], plateLeg, 2 * ringScrews, ringScrews, feet, kitNuts, 80 * kits),
         "Slide the kit's nuts in from the rail ends before each joint closes; the plates' ring nuts go into the "
         "bottom ring's bottom slots and the mid ring's top slots before each ring closes. The kit's M5 sliding "
         "nuts fit the 6 mm slot (owner, 2026-12-11)"),
        ("Frame", Amz, Buy, "Roll-in spring T-nut M5, 2020, 100", "B0DX7B5ZNN",
         "Yaocom 100 pcs 2020 series M5 half roll-in spring T-nuts",
         panelScrews + mounts + op["m5 nuts"], "pack of 100", 1, 9.99,
         "panels %d, gantry mount %d (sheet 5), operator plate %d" % (panelScrews, mounts, op["m5 nuts"]),
         "Spring-leaf roll-in nut: drops in after assembly, so it also goes into the standing gantry. Ball-spring nuts were $8.89 for 25 (B082F9B1TZ)"),
        ("Frame", Amz, Buy, "Roll-in spring T-nut M4, 2020, 100", "B0FLP1BW2M",
         "Yaocom 100 pcs 2020 series M4 half roll-in spring T-nuts",
         op["m4 nuts"], "pack of 100", 1, 9.99,
         "monitor arm plate %d" % op["m4 nuts"],
         "The deck plates' screws took these until issue #516; they are M5 into the kit's sliding T-nuts now"),
        ("Frame", Amz, LabFirst, "Socket head M5 x 8, 304, 100", "B0DF75LXL4",
         "Joamang 100 pcs M5-0.8 x 8 304 (A2-70) stainless socket head cap screws, fully threaded, head %s "
         "across, 5 tall" % Mm(HeadM5),
         panelScrews - nButton + op["m5 x 8"], "pack of 100", 1, 9.88,
         "panels %d, mount brackets to the gantry %d, operator plate to its ring %d"
         % (panelScrews - mounts - nButton, mounts, op["m5 x 8"]),
         "Back panel: add a flat washer. Acrylic panels: snug by hand. " + read),
        ("Frame", Amz, LabFirst, "Socket head M5 x 16, 304, 100", "B0GHN9C98P",
         "100 pcs M5-0.8 x 16 304 stainless socket head cap screws",
         railBonds, "pack of 100", 1, 8.60,
         "rail bond holes %d" % railBonds, "Also the gantry bond holes. Through both walls of the rail's core, %s "
         "threads; the ring lug's tongue may be %s mm thick at most (BondFit): caliper one"
         % (Mm(BondFit()["threads"]), Mm(BondFit()["lug max"]))),
        ("Frame", Amz, LabFirst, "M5 socket head assortment, nuts and washers", "B0FGV561HZ",
         "Fgruh 272 pcs: 72 M5 socket cap screws 8 to 35 mm (9 per size), 40 nuts, 80 flat, 80 spring washers",
         "x 30: %d; x %d: %d; flat washers: %d; box feet: %d, %s"
         % (op["m5 x 30"], int(mnt["screw"].split(" x ")[1]), mounts,
            washers, len(FootCentres), "length owed (caliper a foot: FootStack)" if FootScrew[1] is None
            else "x %d" % FootScrew[1]),
         "kit", 1, 9.99,
         "back panel washers, the PE studs of both plates and the back panel, shield bar and gantry bar screws, nuts; the "
         "right mount brackets' panel screws (%s, %d washers under each head, through a %s spacer under each leg, "
         "ADR-0036); the operator panel's frame joints (x 30, with flat washers)"
         % (mnt["screw"], mnt["head washers"], Mm(mnt["spacer"])),
         "Black 12.9 alloy steel. The listing gives 8 to 35 mm, 9 per size: check it has the sizes used, and buy "
         "a pack of one length if the shield bar's screws land on it. The spacer follows the play at the right "
         "member, PROVISIONAL until taped (sheet 5); %s" % MountWasherText("right")),
        ("Frame", Mc, LabFirst, "Threaded rod %s x %s, zinc-plated steel, %d" % (PostThread, Mm(StudL), PostFastStud[1]),
         PostFastStud[0], "McMaster low-strength zinc-plated steel threaded rod %s x %s mm, %s mm long, fully threaded"
         % (PostThread, Mm(ThreadPitch[PostThread]), Mm(StudL)), len(PostCentres), "pack of %d" % PostFastStud[1], 1,
         PostFastStud[2], "locating studs, lower posts to upper posts",
         "Blue threadlocker into the lower posts. The studs only locate, so the low strength grade is enough. Price "
         "read %s" % PlateFastDate),
        ("Frame", Mc, LabFirst, "Socket head %s, 18-8, %d" % (ScrewName(LidScrew), PostFastLid[1]), PostFastLid[0],
         "McMaster 18-8 stainless socket head screw %s x %s mm thread, %d mm long, 24 mm of thread at least, 5 mm key"
         % (LidScrew[0], Mm(ThreadPitch[LidScrew[0]]), LidScrew[1]), len(PostCentres), "pack of %d" % PostFastLid[1],
         1, PostFastLid[2], "lid ring to the upper posts' end taps, %s mm of thread" % Mm(LidScrew[1] - Frame),
         "Price read %s" % PlateFastDate),
        ("Frame", Amz, LabFirst, "M4 socket head assortment, 304", "B0CLM7VMB8",
         "Sutemribor 385 pcs M4 x 5, 6, 8, 10, 12, 16, 20 304 stainless socket head cap screws with nuts, "
         "lock and flat washers",
         "x 8: %d" % op["m4 x 8"], "kit", 1, 9.99,
         "the monitor arm's plate to the operator panel's spines (x 8), and spare sizes",
         "Per-size counts are not listed on the page. No hex key in the kit. " + read),
        ScrewLine(thruScr, dinScrews + ductScrews,
                  "DIN rails %d, duct %d (one per 150 mm of rail or duct, 2 at least), through the plate"
                  % (dinScrews, ductScrews),
                  "In a DIN rail the head stands %s mm over the plate, %s under the rail's top face: check that a "
                  "part's foot clears one before fitting the rest, or use low-head screws there. OWED: the slot "
                  "width of the rails on hand (an %s needs 5.2 or more) and the duct base's holes"
                  % (Mm(DinRailBaseT + thruHead[1]), Mm(DinRailH - DinRailBaseT - thruHead[1]), thruThread)),
        ("Frame", Mc, Buy, "Hex nut %s, plain, 18-8, %d" % (thruThread, PlateNut[1]), PlateNut[0],
         "McMaster 18-8 stainless steel hex nut %s x %s mm, DIN 934, 8 mm wide, %s mm high"
         % (thruThread, Mm(ThreadPitch[thruThread]), Mm(PlateNutH)), dinScrews + ductScrews,
         "pack of %d" % PlateNut[1], -(-(dinScrews + ductScrews) // PlateNut[1]), PlateNut[2],
         "under the plate, on each %s, with blue threadlocker and no washer" % thruScr,
         "On hand (owner, 2026-12-17). The lock nuts it replaces were listed as stock and were not there. It takes %d; any "
         "plain %s nut up to %s mm tall (ISO 4032) does, and "
         "%s leaves %s mm or more past it (NutFits). The M5 assortment's 40 do not cover these and the "
         "shield bar and PE stud nuts. Price read %s"
         % (dinScrews + ductScrews, thruThread, Mm(PlainNutH[thruThread]), thruScr,
            Mm(round(min(p for _, _, p in NutFits()), 1)), PlateFastDate)),
        ScrewLine(plateScr, BaseRingScrews() + ringScrews, "both plates to their rings, base plate %d (the feet's "
                  "screws take its other %d) and upper plate %d, into the kit's sliding T-nuts"
                  % (BaseRingScrews(), feet, ringScrews),
                  "Under the base plate the heads stand %s mm clear of the floor on the feet"
                  % Mm(FootH - SocketHead[RingThread()][1])),
        ScrewLine(plateLeg, legs, "upper-post bracket legs through the upper plate's slots, into the kit's "
                  "sliding T-nuts", ""),
        ("Frame", "on hand", NotBought, "Rubber feet 1 x 0.51 in, steel washer, 10-pack", "B08B87SRRG",
         "Round rubber bumper feet with built-in stainless washer, 0.51 in high, 1 in diameter",
         feet, "pack of 10", 0, None,
         "under the box's long bottom rails %d, their centres %s mm from the rails' ends, each on an %s through a "
         "ring screw hole of the base plate into that hole's kit sliding T-nut (issue #527; owner, "
         "2026-12-11); the gantry stands on the bench with none (owner, 2026-12-07, ADR-0036)"
         % (len(FootCentres), Mm(FootRailIn), ScrewName(FootScrew)),
         "On hand (owner, 2026-12-07). They add 0.51 in below the 11 in envelope and keep the base plate's screw "
         "heads and nuts off the bench. Caliper one: its washer to its bottom face sets the screw (FootStack)"),
        ("Frame", "lab stock", NotBought, "Button head M5 x %d, ISO 7380, 304" % [r for r in JointScrews
                                                                                 if r[0].startswith("button")][0][2],
         "-", "ISO 7380-1 M5 button head socket screws (head 9.5 across, 2.75 tall)", nButton, "each", 0, None,
         "the %d panel screws beside the right gantry member (ButtonScrews(), sheet 5): never socket heads there"
         % nButton, "A socket head there meets the member: its heads stand 5 out, the member %s" % Mm(MountPlay["right"])),
        ("Frame", "on hand", NotBought, "Blue threadlocker", "-", "", 1, "-", 0, None,
         "studs into the lower posts; the plain nuts under the DIN rail and duct screws, both plates (%d)"
         % (dinScrews + ductScrews),
         "Medium strength. On the rail and duct screws: on the threads below the plate just before the nut, kept off "
         "the duct's plastic base; let it cure before the box is moved"),
        # ---- plates and panels
        ("Plates and panels", Amz, Buy, "Aluminum 5052, 1/16 x 18 x 24 in", "B084KZ756P",
         "2TWENTYTWO STEEL DESIGNS 1/16 in 5052 aluminum plate, 18 x 24 in, laser-cut blank", 2, "each", 2,
         23.81, "base plate and lower back panel %s x %s; upper plate" % (Mm(BoxW), Mm(TrimPanelH)),
         "Shear in the shop; drill and nibble through an acrylic template cut on the laser"),
        ("Plates and panels", Amz, Buy, "Edge trim, 1/16 in U-channel, 10 ft", "B0CQLC4P4S",
         "Rubber U-channel edge trim, fits 0 to 5/64 in edges, 10 ft, black", "%d mm" % round(trim), "10 ft", 1,
         7.99, "the %d cable slots in the upper plate" % len(CableSlots), ""),
        ("Plates and panels", Mc, Buy, "Cast acrylic 1/8 x 24 x 24 in, clear", "8560K259",
         "Clear scratch- and UV-resistant cast acrylic sheet, 24 x 24 x 1/8 in", "%d sheets" % nSheets,
         "each", nSheets + 1, 39.04,
         "%d panels and %d grommet rings on %d sheets (sheet 4, NestPlan)"
         % (sum(n for _, n, _, _, m, _ in EnclosurePanels() if m == "acrylic"), nEntries, nSheets),
         "Trim each sheet to 24 x 18 in first: the nest is laid out on that size, and the %s mm bed "
         "takes no more than 18 in. The extra sheet: the drilling templates, the upper plate's (both "
         "plates) and the lower back panel's beside it. The 6 in offcuts are spare. McMaster price of "
         "2026-10-18; shipping extra. Ordered in place of the Amazon 4-pack of 18 x 24 in sheets "
         "(B0CZLDGK69, $49.99)" % Mm(LaserBed[1])),
        ("Plates and panels", Amz, Buy, "Acrylic bonding cement, 4 oz", "B0DS69HMN6",
         "Berkland acrylic bonding cement, 4 oz", 1, "each", 1, 19.99,
         "acrylic bonding (the owner's line)",
         "In the Amazon order since 2026-10-15, kept by the owner on 2026-10-18; price read from the cart "
         "that day"),
        ("Plates and panels", Amz, Buy, "Desk grommet 2 in (50 mm), 4-pack", "B0DYZP4256",
         "ZLTASYRY 4 desk grommets: 2 in (50 mm) hole, 2.36 in overall, ABS, removable cable cover, "
         "slit rubber base; a hole saw and 6 cable ties included", nEntries, "4-pack",
         math.ceil(nEntries / GrommetsInPack), 7.59,
         "cable entries: " + "; ".join(c for _, _, c, _ in CableEntries),
         "Owner's choice, in place of cable glands: passes a USB-B plug. Holes %s mm in the panel "
         "DXFs, each grommet held by a %s mm acrylic ring on its sleeve; caliper one first"
         % (Mm(GrommetHole), Mm(RingOD))),
        # ---- duct
        ("Cable duct", Mc, Buy, "Slotted wire duct 1/2 W x 1 H, gray", "7578K114",
         "Slotted wire duct with snap-on cover, 1 in high x 1/2 in wide, gray", "%d mm" % round(narrowDuct),
         "6 1/2 ft length", math.ceil(narrowDuct / (6.5 * 304.8)), 25.51,
         "upper signal, field, SSR and 24 V feed runs; both lower runs",
         "McMaster price of 2026-10-15; shipping extra"),
        ("Cable duct", Mc, Buy, "Slotted wire duct 1 W x 1 1/2 H", "7578K14",
         "Slotted wire duct with snap-on cover, 1 1/2 in high x 1 in wide", "%d mm" % round(wideDuct),
         "3 1/4 ft length", math.ceil(wideDuct / (3.25 * 304.8)), 23.74,
         "motor duct behind the drivers, and the back run to ULM",
         "McMaster price of 2026-10-15; gray or white"),
        # ---- PE bonding of the box
        ("PE bonding", Dk, Buy, "Ground bar kit, %d terminals" % BarTerms, BarPart[1],
         "%s ground bar kit: 73 mm, %d terminals, 14 to 4 AWG copper, two #8-32 thread-forming screws" % (BarPart[0], BarTerms),
         "base plate %d, upper plate %d" % (bonds["lower"][1], bonds["upper"][1]), "each", nBars, 11.70,
         "GB1 to GB5 (sheets 2C and 4); home runs: lower %d, upper %d" % (bonds["lower"][0], bonds["upper"][0]),
         "In place of the 15-terminal EC2GB152, about 8 in long, which has no room on the base plate with its wires "
         "(ADR-0041). Two wires of one size at most per terminal; %s (Schneider FAQs FA298383 and FA126819). Price read "
         "%s" % (BarTorque, InletDate)),
        ("PE bonding", Mc, LabFirst, "Hex nut #8-32, zinc-plated steel, %d" % BarNutPart[1], BarNutPart[0],
         "McMaster low-strength steel hex nut 8-32, 11/32 in wide, 1/8 in high", 2 * nBars, "pack of %d" % BarNutPart[1], 1,
         BarNutPart[2], "under the plate on each ground bar screw",
         "The kit's screw engages 2.0 threads in 1/16 in plate, NEC 250.8(A)'s least without a nut. Price read %s" % InletDate),
        ("PE bonding", "on hand", NotBought, "Ground bar kit, %d terminals, for the motor shields" % BarTerminals, "B007ZZGSQI",
         "SIEMENS EC2GB152 ground bar kit: %d terminal positions and a ground lug" % BarTerminals,
         "shield bar 1", "each", 0, None,
         "the shield bar beside the motor duct: each motor cable's drain wire on its own terminal (8 of %d)"
         % BarTerminals,
         "On hand (owner, 2026-12-17), about 8 in long by eye; buy no more of them. Its length, holes and foot height are "
         "not measured; sheet 3 draws it at its package's 8.50 x 0.50 in"),
        ("PE bonding", Amz, Buy, "12 AWG stranded green THHN, 50 ft", "B0DPK8KDLJ",
         "THHN wire 12 gauge 50 ft, stranded copper, green", "%.1f m" % wireM, "50 ft roll",
         boxRolls, 29.99,
         "%d jumpers at about %.1f m, both module links, the bars' links and the plates' PE studs"
         % (jumpers + barWires, JumperM),
         "Start with the 12 AWG PE wire on hand; with one roll, it must cover the last %.1f m. 12 AWG is "
         "3.31 mm2, above the 2.5 mm2 floor of IEC 60364-5-54 543.1.3 for a separate PE conductor"
         % (wireM - boxRolls * RollM)),
        ("PE bonding", Amz, Buy, "Ring terminal 12-10 AWG, #10, heat shrink, 100", "B0DM8FW4LV",
         "12-10 AWG #10 stud heat-shrink ring terminals", lugs, "pack of 100", 1, 9.99,
         "the part end of each jumper; the bar end goes bare into its clamp", "Also the gantry jumpers"),
        ("PE bonding", Amz, Buy, "External tooth lock washers, 304, M2.5 to M12", "B0CP7YZ9JY",
         "500 pcs external tooth (star) lock washer assortment, M2.5 to M12", lugs + 2 * (nBars + 1), "kit", 1, 9.99,
         "under each ring lug; under the ground bars on both plates (M4 size on the #8 screws) and the shield bar",
         "Per-size counts are not listed; DIN 6797 A, taken as 0.6 thick for M5 (measure one: sheet 4's shield "
         "bar screw length counts it)"),
        ("PE bonding", Amz, Buy, "Ground terminal block USLKG 5, green-yellow, 20", "B07M9LDK8F",
         "Erayco USLKG5N DIN rail ground terminal blocks: 6.2 mm wide, 24 to 10 AWG (0.2 to 4 mm2), 600 V "
         "30 A, 20 pcs", peBlocks, "pack of 20", 1, 21.99,
         "one per DIN rail (%d), %d more in the %d-way PE bar on the 110 V rail, %d more in PE-H for the sensor "
         "hub's drains, %d more in PE-UL for the beam cables' drains, and X0's PE terminal (sheet 2E); each jumper "
         "lands bare" % (len(dinRails), PeBarTerms - 1, PeBarTerms, HubPeBlocks - 1, PulPeBlocks - 1),
         "In place of the terminal kits' 8 ground blocks, kept as spares: a 2.5 mm2 block takes 12 AWG (3.31 "
         "mm2) at its limit at best, this one mid-range. The rails are aluminum: meter each block to its rail. "
         + read),
        *[("Terminal blocks", Amz, Buy, "UK2.5B terminal blocks, %s, %d" % (c, n), part,
           "GUETNEU UK-2.5B DIN rail feed-through terminal blocks, 6.2 mm pitch, 42.5 mm, 32 A, %s, %d pcs"
           % (c, n), blocks[c], "pack of %d" % n, 1, price, BlockUse[c],
           "Sheet 2E needs %d %s; the two terminal kits of the 2026-09-14 order hold about %d (their photos show "
           "10 of each color per kit). The same GUETNEU block as the kits, so their end covers and bridges fit "
           "(issue #209). Price read %s" % (blocks[c], c, KitEach, WireDate))
          for c, (part, n, price) in ColorPacks.items()],
        *wire,
        ("Power wiring", Amz, Buy, "DIN fuse holder 5 x 20 mm, 15-pack", "B0F1DQLG89",
         "Dinkle DK4-TF(5x20) DIN rail fuse holder, UL 300 V 16 A, 12 to 24 AWG, 15 pcs", 1, "pack of 15", 1,
         39.99, "F0, the 110 V control rung on the 110 V rail",
         "UL listed; the rest are spares. Not measured: F0 stays dashed on sheet 3. " + read),
        ("Power wiring", Amz, Buy, "Fuse 5 x 20 mm, 1 A time delay, ceramic, 5-pack", "B008R8XVHQ",
         "T1AH250V ceramic cartridge fuses, 5 x 20 mm, 5 pcs", 1, "pack of 5", 1, 10.99, "F0 (1 A T)",
         "High breaking capacity (H) on the mains side. The blade fuses on hand are 32 V automotive parts. "
         + read),
        ("Power wiring", Amz, Buy, "14 AWG stranded THHN, red, 50 ft", "B0G13N5WGX",
         "YDDECW THHN/THWN-2 14 AWG stranded copper, 600 V, 90 C, UL 83, nylon over PVC, 50 ft, red",
         "the 14 AWG runs of sheet 2", "50 ft roll", 1, 19.99,
         "+ of F2-1 to F2-8 and F2-12 (drivers, ODrive), the servo 5.4 V and the Pi 5 V",
         "Copper (issue #205): the 20 AWG on hand is copper-clad aluminum and conducts like 22 AWG copper, 3 A "
         "(NFPA 79 Table 12.5.1), under these 5 and 10 A fuses. If a 2.5 mm2 ferrule does not fit the TB6600 "
         "and SSR terminals, buy 16 AWG. About 32 ft needed, 42 for the NFPA 79 version (ADR-0019). " + wread),
        ("Power wiring", Amz, Buy, "14 AWG stranded THHN, blue, 50 ft", "B0FPX7D8BQ",
         "Kimbluth THHN 14 AWG stranded copper, 600 V, nylon over PVC, 50 ft, blue",
         "the 14 AWG runs of sheet 2", "50 ft roll", 1, 23.99, "0 V returns of the same runs",
         "About 28 ft needed, 37 for the NFPA 79 version. " + wread),
        ("Power wiring", "to choose", NotBought, "10 AWG stranded THHN, blue", "-",
         "THHN/THWN-2 10 AWG stranded copper, 600 V", "the 0 V trunk of sheet 2", "roll", 1, None,
         "0 V power: PSU V- to Star S, Star S to 0V-P 1, the link to 0V-P 2 (issue #570, ADR-0045)",
         "To buy, no price read. 30 A of fuses return on it (F3-1 20 A, F3-2 10 A): 10 AWG in ADR-0019's 60 C column. Try one "
         "in a uxcell block and in the 24 V board's terminal first: that they take 10 AWG is ASSUMED. If blue is not to be had: "
         "another color with blue bands, never white, the mains neutral's (ADR-0019). It replaces the blue 12 AWG roll that was on this list"),
        ("Power wiring", "to choose", NotBought, "16 AWG and 18 AWG stranded copper hookup wire, 300 V, red; 18 AWG also blue", "-",
         "UL 1007 or better", "K2's and K3's control wires of sheet 2", "roll", 3, None,
         "16 AWG on K2's and K3's contacts 7, 8, 11 and 12; 18 AWG on their coils, A1 and A2 (issue #570)",
         "To buy, no price read. The contact terminals take 16 AWG or thicker and the coil's 18 to 14 AWG (Finder S22EN, XII-2026, "
         "p. 9). No thicker insulation: 14 AWG THHN would fill cable slot 3 past %.0f %%. One twin ferrule for two 18 AWG "
         "at X2 4: try one in the block" % (100 * SlotFillMax)),
        ("Power wiring", Amz, Buy, "18 AWG UL 1015 hookup wire, 600 V, black, 25 ft", "B0DWT4LT96",
         "MECCANIXITY UL 1015 18 AWG stranded tinned copper, PVC, 600 V, 105 C, 25 ft, black", 1, "25 ft roll",
         1, 9.99, "the F0 rung in the box, L side: X0 to F0, F0 to X1 1, X1 2 to K1 A1",
         "The 20 AWG on hand is automotive wire whose listing rules out 110/220 VAC. " + wread),
        ("Power wiring", Amz, Buy, "18 AWG UL 1015 hookup wire, 600 V, white, 25 ft", "B0DWT4SMSK",
         "MECCANIXITY UL 1015 18 AWG stranded tinned copper, PVC, 600 V, 105 C, 25 ft, white", 1, "25 ft roll",
         1, 9.99, "the F0 rung in the box, N side: X0 to X1 3 and to K1 A2", wread),
        ("Power wiring", Amz, Buy, "DIN fuse holder 10 x 38 mm, 3-pole", "B08XNZ4DG3",
         "BAOMAIN RT18-32(X) 3-pole DIN rail fuse holder for 10 x 38 mm fuses, 600 V AC 30 A, UL Recognized "
         "(E495065), 18 to 8 AWG, copper wire only, blown-fuse LEDs", 1, "each", 1, 10.99,
         "F3, the trunk fuses on the 24 V rail: F3-1 to K2 and K3 (FB2), F3-2 to FB1, F3-3 spare",
         "The owner's pick, for its reviews (2026-10-22). The 1200 W PSU can drive more than the FB modules' 30 A "
         "input and 12 AWG takes, so each trunk has its own fuse (NFPA 79 7.2.1.1). AC ratings only: at 24 V "
         "the DC-rated fuses interrupt, and the LEDs may not light. Not measured: F3 is dashed on sheet 3. "
         + wread),
        ("Power wiring", "to choose", NotBought, "Fuse 10 x 38 mm, %s A, DC rated" % F3Poles[0][1], "-",
         "10 x 38 mm fuse for 24 V DC or more, for example a gPV type", 1, "each", 2, None,
         "F3-1, the FB2 trunk; one spare",
         "To buy, no price read. 20 A: 12 AWG in ADR-0019's 60 C column (issue #570). It replaces the 25 A pack that was on this "
         "list. The motors' real current is not measured: by calculation about 10.5 A with the drivers set to 1.5 A"),
        ("E-stop", "to choose", NotBought, "Contactor, 63 A at 24 V DC, mirror contact, coil 24 V AC/DC", "22.64.0.024.4717",
         "Finder 22.64.0.024.4717: 3 NO and 1 NC mirror contact (EN 60947-4-1), AgSnO2, 53.5 x 90 x 56.7 on TS35, coil 6 W "
         "(data sheet S22EN, XII-2026)", 2, "each", 2, None,
         "K2 and K3: one pole of each in series between F3-1 and FB2 (issue #570, ADR-0045)",
         "To buy, no price read. Torque 3.5 N.m at the contacts, 0.6 at the coil, one wire a terminal. The BMC7-25U on hand "
         "leaves the chain: no DC rating is on record for it"),
        ("E-stop", "to choose", NotBought, "Relay module, 6.2 mm, coil 24 V, gold contact", "38.51.7.024.5050",
         "Finder 38.51.7.024.5050: 1 changeover, AgNi + Au, 6.2 x 87.8 x 72.1 on TS35 (data sheet S38EN, I-2026)", 1, "each", 1, None,
         "KS, across the motor bus behind F2-10: its contact feeds Mega pin 43 (issue #570)", "To buy, no price read"),
        ("E-stop", "to choose", NotBought, "Third NC contact block for the E-stop button S2", "-",
         "the button's own type", 1, "each", 1, None, "NC3, in the 0 V side of K2's and K3's coils (issue #570)",
         "To buy, no price read. That the button takes three blocks, and the blocks' rating at 24 V DC for the coils' 0.5 A, are "
         "ASSUMED: read them off the button. If it takes two: a new 22 mm mushroom with 3 NC"),
        ("Power wiring", Amz, Buy, "Fuse 10 x 38 mm, 10 A, 1000 V DC gPV, 10-pack", "B0B7MX355G",
         "Heschen HSPV-30 10 x 38 mm gPV fuses, 10 A, 1000 V DC, 33 kA, 10 pcs", 1, "pack of 10", 1, 13.49,
         "F3-2, the FB1 trunk; spares", "FB1's four loads are fused at 3 A each. " + wread),
        ("Power wiring", Amz, Buy, "Cord 18/4 SJOOW, 300 V, 25 ft", "B0BKPRWN4N",
         "GEARit 18 AWG 4-conductor SJOOW portable cord, 300 V, stranded copper, 25 ft", 1, "25 ft", 1, 24.30,
         "the 110 V door cable: X1 1 to 3 and the plate PE, out through the M20 gland",
         "Caliper the jacket: the gland takes 6 to 12 mm. " + read),
        ("Power wiring", Dk, Buy, "Mains inlet C14 with a 2-pole %d A breaker switch" % InletAmps[0], InletPart[1],
         "%s power entry module: C14 inlet and TA45 thermal circuit breaker, screw-on, 6.3 x 0.8 mm quick-connect tabs"
         % InletPart[0], 1, "each", 1, 47.70, "the mains inlet in the lower back panel, and Q0 (ADR-0041)",
         "UL and CSA %d A 250 VAC, IEC %d A; it interrupts 300 A at most, so use a 20 A building circuit with nothing else "
         "large on it. A tariff may be added at checkout. Price read %s" % (InletAmps + (InletDate,))),
        ("Power wiring", Dk, Buy, "Power cord NEMA 5-15P to C13, 14 AWG, 15 A, 10 ft", "TL460-ND",
         "Eaton Tripp Lite P007-010: 14 AWG, 15 A", 1, "each", 1, 24.96, "the wall outlet to the inlet",
         "Never an 18 or 16 AWG computer cord here. Price read %s" % InletDate),
        ("Power wiring", Mc, Buy, "Flag quick-disconnect, 90 degrees, insulated, 12-10 AWG, 10", FlagPart,
         "McMaster fully insulated female flag terminals for 0.250 x 0.032 in tabs, nylon, 600 V, UL", 3, "pack of 10", 1,
         11.78, "L, N and PE on the inlet's tabs, the wires leaving sideways",
         "Straight ones do not fit: the tabs end %s behind F0's assumed body. Barrels up, away from X0. Price read %s"
         % (Mm(math.floor((InletBodyToF0()) * 10) / 10), InletDate)),
        ("Power wiring", "lab stock", NotBought, "M3 x 10 countersunk screws and M3 nuts", "-",
         "flat head M3 x 10 with plain nuts", 2, "each", 0, None, "the inlet's flange to the lower back panel",
         "0.5 Nm at most (data sheet p. 1). Not confirmed on hand"),
        ("Power wiring", Mc, Buy, "Insulating sheet for the cover over the inlet's rear", "1451T11",
         "McMaster flame-retardant polypropylene film, 12 x 12 x 0.017 in (0.43 mm), UL 94 V-0, black", 1, "each", 1, 6.36,
         "a cover over the DF11's C14 pins and factory links, live with the cord in even when Q0 is off (ADR-0013)",
         "Fold it into an open box over the inlet's rear with openings for the three wires, cut on the real inlet, and hold "
         "it with a nylon cable tie round the breaker's body. Fit it before the box is powered. ITW Formex GK-17, 0.43 mm, "
         "V-0, is an equal (its data sheet). Price read %s" % InletDate),
        ("Cooling", Dk, Buy, "Fan 80 x 80 x 25 mm, 24 V DC", "MF80252V1-1000U-A99",
         "Sunon MF80252V1-1000U-A99: 24 V DC, 75 mA, 41 CFM free, 0.18 in H2O shut off, two leads", 1, "each", 1, 8.20,
         "the upper bay's outlet, upper right panel, on F1-%d (ADR-0044)" % FanFuse,
         "Price read %s in a search listing, not on the page: Digi-Key refuses automated reads, and other listings say "
         "6.59 and 8.47. Any 80 x 80 x 25, 24 V fan with flanges open at both faces and at least its flow and "
         "pressure serves; measure it before cutting the panel" % FanDate),
        ("Cooling", Dk, NotBought, "Wire finger guard for an 80 mm fan", "08172",
         "Qualtek 08172: nickel-chrome steel wire, holes 71.4 apart, 4.95 thick (maker's page, read %s)" % FanDate,
         1, "each", 1, None, "between the fan and the panel's opening",
         "To buy with the fan; no price read (the sellers' pages refuse automated reads)"),
        ("Cooling", "lab stock", NotBought, "M4 x 40 button head screws, ISO 7380, with nuts and washers", "-",
         "through the panel, the guard and both of the fan's flanges", 4, "each", 0, None, "the outlet fan",
         "Button heads because the right side slides past the gantry. Snug only: a tight nut bends the flanges. Not "
         "confirmed on hand"),
        ("Cooling", "to choose", NotBought, "Fan %s x %s x %s mm, 24 V DC, plastic frame"
         % (Mm(Psu.FanSize), Mm(Psu.FanSize), Mm(Psu.FanThick)), "CFM-6020V-245-335-20",
         "for example Same Sky CFM-6020V-245-335-20: PBT frame, 25.5 CFM free, 0.27 in H2O shut off (distributor's listing, read "
         "2026-12-23)", 2, "each", 2, None,
         "the 24 V supply's outlet, side by side in the lower right panel by its heatsink, both on F1-%d (ADR-0044)" % LowFanFuse,
         "To buy, no price read. No thicker than the %s of the rails it stands between; its guard is cut into the panel. Together the two "
         "may draw 0.8 A at most, for the 1 A fuse. Both fans' leads join one red and black pair at the fans, soldered under "
         "heat-shrink and tied on both sides: their own leads do not reach F1-%d, and the 24 V duct has no room to spare. A tachometer lead stays unused. Measure one before cutting the panel" % (Mm(Frame), LowFanFuse)),
        ("Cooling", "lab stock", NotBought, "M4 x %s button head screws, ISO 7380, with nuts" % LowFanScrew, "-",
         "through the panel and the fan's outer flange only, the nut between the flanges", 4 * Psu.FanCount, "each", 0, None,
         "the supply fans",
         "Never longer: a screw through both flanges ends inside the 24 V supply's cover. Screw the fans to the panel on the "
         "bench, before the panel goes on: no tool reaches the nuts afterwards. Button heads because the right side "
         "slides past the gantry. A fan whose corners are closed tubes takes self-tapping fan screws as short instead. Snug "
         "only. Not confirmed on hand"),
        ("Cooling", "lab stock", NotBought, "Blade fuse, 1 A, the FB modules' ATO/ATC size", "-",
         "32 V blade fuse, 1 A", 2, "each", 0, None, "F1-%d, the outlet fan, and F1-%d, the supply's two fans" % (FanFuse, LowFanFuse), "Not confirmed on hand"),
        ("Power supplies", Trc, Buy, "DC-DC converter, DIN rail, 24 to 12 V, 60 W, isolated", "DDR-60G-12",
         "Mean Well DDR-60G-12: 9 to 36 V DC in, 12 V 5 A out (adjustable 9 to 13.2 V), 60 W, 4 kV DC input to "
         "output isolation, 52.5 x 90 x 54.5 mm on TS35", 1, "each", 1, 43.82,
         "the screen's 12 V on its own rail on the upper deck, fed by F1-3 (ADR-0020)",
         "The screen is rated 12 V 2 A, its adapter 12 V 3 A; sized for the adapter: 5 A, 60 W. At 36 W it draws "
         "%.2f A from %s V, 60 %% of F1-3's 3 A, which also opens before its own current limit on an overload. "
         "Its 0 V out is not tied in the box; the Pi's HDMI references it. Mean Well DDR-60-SPEC (2026-03-31). "
         "Price read %s" % (ScreenDrop()[1], Mm(Dc12InMin), Dc12Date)),
        ("Power supplies", Trc, Buy, "DC-DC converter, DIN rail, 24 to 5 V, 30 W, isolated", "DDR-30G-5",
         "Mean Well DDR-30G-5: 9 to 36 V DC in, 5 V 6 A out (adjustable 4.5 to 5.5 V), 30 W, 4 kV DC input to "
         "output isolation, 35 x 90 x 54.5 mm on TS35", 2, "each", 2, 35.36,
         "the Pi's 5 V (F1-2) and the servos' 5.4 V (F2-9), side by side against the back ring in the 24 V row, "
         "each on its own 41.5 mm rail (ADR-0021), in place of the two supplies on printed clips",
         "Pi: set so the Pi 5 reads 5.1 V at 5 A, its -Vo untied; at the trim's 5.5 V top that allows 80 mOhm of "
         "loop, about 4.7 m of 14 AWG each way. Servos: 5.4 V, 0.35 V under the over-voltage latch (5.75 to 7 V; a power cycle resets it), -Vo jumpered "
         "to -Vin; 0V-S meets star S on its own wire, so the PWM has a 0 V. At 30 W one draws %.2f A from %s V at "
         "%d %% efficiency, under the 3 A of F1-2 and F2-9, and its 110 to 150 %% overload limit acts before the "
         "fuse; inrush 15 A typical at 24 V, duration not given. Mean Well DDR-30-SPEC (2026-03-31). Price read %s"
         % (30.0 / (DdrEff * Dc12InMin), Mm(Dc12InMin), round(100 * DdrEff), DdrDate)),
        ("Drives", "as the seven on hand", NotBought, "TB6600 stepper driver, one more", "-",
         "the same TB6600 as the seven on hand, 96 x 68 x 28 mm (measured)", 1, "each", 1, None,
         "U, the mask library elevator, on F2-12 and 0V-P 2, eighth on the drivers' rail (issue #264)",
         "To buy, not priced yet (a priced line must be bought, BomCsv): the seven came in the 2026-09-14 "
         "order. Buy the same model, so its printed clip and its "
         "terminal faces match the drawings, and set its current for the U motor before the first move"),
        ("Power supplies", Dk, Buy, "DC plug pigtail, 5.5 x 2.5 mm, right angle, 18 AWG, 6 ft", "10-02226",
         "Tensility 10-02226 (Digi-Key 839-10-02226-ND): 1830 mm of 2-conductor 18 AWG UL 2464, 300 V, 80 C, "
         "from a 5.5 x 2.5 mm right-angle DC plug (center red, sleeve black) to stripped, tinned leads; rated "
         "48 V, 7 A", 1, "each", 1, 6.57,
         "screen 12 V: the DC-DC's output screws to the screen, out through the lower front grommet",
         "The screen's plug is 5.5 x 2.5 mm (owner, 2026-11-12). Red to +Vo, black to -Vo. Its 7 A rating (the "
         "maker's drawing) covers the DC-DC's current limit, at most 6.75 A. At the adapter's 3 A it drops "
         "%.2f V (%.1f %%); the DC-DC's output trims up to 13.2 V if the screen needs it. A longer run to the "
         "panel drops in proportion. Price read %s" % (ScreenDrop()[0], 100 * ScreenDrop()[0] / ScreenVolts,
                                                       Dc12Date)),
        ("Wire marking", Amz, Buy, "Flexible ID tape 12 mm, TZe-FX231 type, 4-pack", "B0FJ25359S",
         "Greateam TZe-FX231 compatible flexible ID laminated tape, black on white, 12 mm x 8 m, 4 cassettes",
         "both ends of every wire and cable", "4-pack", 1, 16.29,
         "the owner's Brother PT-D220: wrap a cable, fold a flag on thin wire; names by function (X-PUL, F2-4)",
         "The listing names the PT-D220. At about 40 mm a flag, one 8 m cassette makes some 200. " + read),
        # ---- PE bonding of the gantry
        ("Gantry PE", "on hand", NotBought, "Ground bar kit, %d terminals" % BarTerminals, "B007ZZGSQI",
         "SIEMENS EC2GB152 ground bar kit: %d terminal positions and a ground lug" % BarTerminals, 1, "each", 0,
         None, "the gantry PE point, fed by the trunk from GB3",
         "On hand (owner, 2026-12-17). Jumper count from a survey: measure every metal part to this bar; bond each that "
         "reads open. Over %d jumpers, add a %s" % (BarTerminals - 1, BarPart[0])),
        ("Gantry PE", Amz, Buy, "12 AWG stranded green THHN, 50 ft", "B0DPK8KDLJ",
         "THHN wire 12 gauge 50 ft, stranded copper, green", "the survey sets it", "50 ft roll", 1, 29.99,
         "trunk and stationary gantry parts",
         "Rail bond holes as in the box: M5 x 16, lug, tooth washer. With the box's roll this makes %.1f m; "
         "the box takes %.1f, which leaves %.1f for the gantry, more with the wire on hand. %s"
         % ((boxRolls + 1) * RollM, wireM, (boxRolls + 1) * RollM - wireM, read)),
        ("Gantry PE", Amz, Buy, "12 AWG silicone wire, green, 25 ft", "B06XDLS4TC",
         "BNTECHGO 12 gauge silicone wire, green, 25 ft, fine-stranded tinned copper", "the survey sets it",
         "25 ft roll", 1, 18.98, "carriages: one flexible jumper along each moving cable run",
         "V-wheels and belts isolate a carriage from its rail. " + read),
        ("Plates and panels", Amz, Buy, "Cable gland M20 x 1.5, 6-12 mm, 10-pack", "B0DJXC78WR",
         "SDTC Tech 10 nylon cord grips M20 x 1.5, IP68, locknut and gasket, 6 to 12 mm cable", 1, "10-pack", 1,
         7.99, "the 110 V door cable out of the back panel (X1 to S1, H1 and the plate PE)",
         "%s%s hole in the back panel template, inside the 110 VAC window. %s" % (Dia, Mm(DoorGland[1]), read)),
        ("Plates and panels", "printed", NotBought, "Printed DIN clips and carriers", "-",
         ", ".join("%s %d" % (clipNames[k], n) for k, n in clips.items()), sum(clips.values()), "-", 0, None,
         "the parts without DIN feet (PartSize mount clip), each %s mm over its rail" % Mm(Clip),
         "Printed in house. The 24 V supply needs none: its bare board stands on standoffs on the plate (ADR-0044)"),
        ("Plates and panels", "printed", NotBought, "Printed cover over the 24 V supply's bare board", "-",
         "flame-retardant polycarbonate, UL 94 V-0 by its maker, walls 3 mm or more (issue #581)", 1, "each", 0, None,
         "a fixed barrier over about 340 V DC; the supply is not powered without it",
         "One spool to buy, no price read. PLA, PETG, ASA, PET-CF or acrylic is for a trial fit only, with the cord out"),
        # ---- cutting the 2020 sticks
        ("Cutting tools", Amz, Optional, "Miter saw, 10 in, single bevel", "B0FBPB1MJ8",
         "Metabo HPT C10FCG2 10 in compound miter saw, 15 A, 5000 rpm, wood blade and vise included", 1, "each",
         1, 169.00, "the %d frame pieces of the sheet 4 cut list" % nPieces,
         "Its owner's manual lists wood and aluminum sash (p. 7) and takes a 10 in, 5/8 in arbor blade up to "
         "7/64 in kerf (p. 6). Bolt it to a level bench (p. 7: four 5/16 in bolts, not included) and clamp "
         "each piece in its vise. " + read),
        ("Cutting tools", Amz, Optional, "Saw blade, 10 in, 100 TCG, thin aluminum", "B0798GY3VQ",
         "Diablo D10100N: 10 in, 100 TCG teeth, 5/8 in arbor, .091 in kerf, .071 in plate, 6000 max rpm",
         1, "each", 1, 59.94, "in place of the saw's wood blade for every aluminum cut",
         "Rated %d rpm on the %d rpm saw; its %s mm kerf is within the saw's %s and the cut list's %s. %s"
         % (BladeMaxRpm, SawRpm, Mm(round(BladeKerf, 1)), Mm(round(SawMaxKerf, 1)), Mm(Kerf), read)),
        ("Cutting tools", Amz, Optional, "Engineer's try square, 4 in, DIN 875/1", "B079R9ZHRZ",
         "Kinex 4034-12-010, 100 x 70 mm with a base, square within 15 um, inspection certificate", 1, "each", 1,
         28.67, "set the blade square to the table and to the fence; check each cut end",
         "An end within %s mm across the 20 mm face is %.2f deg; the square is good to %.3f deg. %s"
         % (Mm(EndSquare), endDeg, sqDeg, read)),
        ("Cutting tools", "spare parts", NotBought, "Length stop", "-",
         "a spare stick clamped to the bench in line with the saw fence, shimmed to the table's height, with a "
         "spare corner bracket on a T-nut in its top slot as the stop", 1, "-", 0, None,
         "cut each set of equal pieces against one stop, up to %s mm" % Mm(max(L for _, _, L, _ in pieces)),
         "%d sticks and %d brackets are spare after the operator panel's frame"
         % (10 - len(sticks) - op["sticks"],
            40 * -(-(brackets + op["brackets"] + 1) // 40) - brackets - op["brackets"])),
        ("Cutting tools", Amz, Optional, "Bar clamp, 12 in, 2-pack", "B001NP9S7M",
         "IRWIN QUICK-GRIP one-handed mini bar clamps, 12 in, 2-pack (1964745)", 2, "2-pack", 1, 19.87,
         "the stop stick to the bench", read),
        ("Cutting tools", Amz, Optional, "Deburring tool", "B01L2XR4P2",
         "AFA Tooling deburring tool, anodized aluminum handle, 11 M2 HSS blades", 1, "each", 1, 9.99,
         "every cut end, so it seats flat on its bracket and plate", read),
        ("Cutting tools", Amz, Optional, "Face shield, ANSI Z87.1", "B08P7MPWZ7",
         "NoCry face shield, clear anti-fog visor, adjustable headgear, ANSI Z87.1", 1, "each", 1, 32.37,
         "over safety glasses: the saw throws aluminum chips", "Safety glasses and hearing protection: on hand. "
         + read),
        # ---- tools and parts not in this BoM
        ("Tools", Mc, LabFirst, "%s x %s hand tap, plug" % (PostThread, Mm(ThreadPitch[PostThread])), PostTapPart[0],
         "McMaster uncoated high-speed steel tap, plug chamfer, %s x %s mm, 1 in thread length"
         % (PostThread, Mm(ThreadPitch[PostThread])), 1, "each", 1, PostTapPart[1],
         "the box's %d post end taps (studs and lid screws), straight into the %s bore"
         % (2 * len(PostCentres), Mm(BoreD)), "Price read %s" % PlateFastDate),
        ("Tools", Mc, LabFirst, "%s mm drill bit, jobber" % Mm(HolePost), PostDrillPart[0],
         "McMaster uncoated high-speed steel drill bit, jobbers', %s mm, 105 mm overall" % Mm(HolePost), 1, "each", 1,
         PostDrillPart[1], "mid and lid rail holes, upper post sockets, and the upper plate's four post holes if a rev C "
         "plate is opened by hand", "Price read %s" % PlateFastDate),
        ("Tools", "on hand", NotBought, "M5 x 0.8 hand tap", "-", "", 1, "-", 0, None,
         "every bond hole, through both walls of the rail's core", "The operator panel's frame: " + OpAsBuilt),
        ("Tools", "shop", NotBought, "Sheet shear, hand nibbler, files", "-", "", "", "-", 0, None,
         "shear the plates and the back panel from the 18 x 24 in sheets; nibble and file the plate slots and "
         "the inlet cut-out", "Check the shop has them before ordering the sheet"),
        ("Tools", "shop", NotBought, "4.2 mm, 7/32 in (5.56 mm) and #26 (3.7 mm) drills (the #26 not confirmed)", "-", "", "", "-", 0, None,
         "bond holes (4.2 through, then tap M5); the operator panel's frame holes (5.56); the ground bars' screws (3.7)", ""),
        ("Not in this BoM", "ordered 2026-09-14", NotBought, "Electrical parts", "-",
         "K1, a contactor BMC7-25U (no longer used, issue #570), two 12-way fuse modules (FB1, FB2), two terminal kits with 8 USLKG 2.5 ground blocks, five "
         "uxcell 1-in 9-out blocks (Star S and 0V-P use 3), SSRs, buttons, E-stop, tower with buzzer, 20 AWG "
         "copper-clad aluminum wire (below), ferrules and crimper", "", "-", 0, None, "", ""),
        ("Not in this BoM", "on hand", NotBought, "Aluminum DIN rails, %s, slotted"
         % " and ".join("%s in" % Mm2(L / 25.4) for L, _ in sorted(DinStock.values(), reverse=True)), "B0BFFSMBC7",
         "International Connector T&G 35 x 7.5 mm slotted aluminum (ordered 2026-09-14); %s on hand, uncut "
         "on 2026-12-05, cut since" % " and ".join("%d x %s in" % (n, Mm2(L / 25.4))
                                            for L, n in sorted(DinStock.values(), reverse=True)),
         sum(1 for _, _, r in dinCuts if r), "each", 0, None,
         "%d rail pieces, %s mm: %s; %s spare; S1's 228 piece left over (issue #571)" % (len(dinRails), Mm(sum(dinLen)),
                                               "; ".join("%s %s" % (rid, " + ".join(Mm(L) for L in r))
                                                         for rid, _, r in dinCuts if r),
                                               " and ".join(rid for rid, _, r in dinCuts
                                                             if not r and rid not in DinLeftOver)),
         "Cut with a hacksaw to the cut plan, " + Mm(Kerf) + " mm kerf a piece and " + Mm(EndTrim)
         + " mm squaring cut a rail (DinCutPlan, sheet 6); each piece is as long as or longer than its parts "
         "need. No steel rail needed: screwed down "
         "every %s mm, a pull of %d N between two screws bends the rail %.2f mm (I = %d mm4; steel %.2f)"
         % (Mm(RailSpan), round(RailPull), bendAl, round(railI), DinRailBend(ESteel)[0])),
        ("Not in this BoM", "on hand", NotBought, "Brother PT-D220 label maker", "-",
         "TZe tape up to 12 mm", "", "-", 0, None, "wire, terminal strip and device labels",
         "Standard TZe tape on the terminal kits' marker strips and on the devices"),
        ("Not in this BoM", "on hand", NotBought, "12 AWG copper-clad aluminum hookup wire", "-",
         "VIABRICO 600 ft, 6 colours, copper clad aluminium, low voltage (ordered 2026-09-14)", "", "-", 0, None,
         "nothing in the box",
         "Aluminum's resistivity is %.2f times copper's, so 12 AWG CCA conducts like %.1f mm2 of copper, about "
         "14 AWG; the 12 AWG power runs use the copper THHN above" % (RhoAl / RhoCu, ccaMm2)),
        ("Not in this BoM", "on hand", NotBought, "20 AWG copper-clad aluminum hookup wire", "-",
         "Iron Forge Cable 20 AWG automotive primary wire, 10 x 100 ft, copper-clad aluminum, PVC, 105 C "
         "(ordered 2026-09-14)", "", "-", 0, None, "signals, and loads fused at 3 A or less",
         "It conducts like 22 AWG copper (3 A, NFPA 79 Table 12.5.1) and its listing rules out 110/220 VAC: "
         "never on F2-1 to F2-8 or F2-12, the servo 5.4 V or Pi 5 V pairs, the PSU trunks or the F0 rung (issue #205)"),
        ("Not in this BoM", "not chosen", NotBought, "Pluggable inter-deck terminals, USB isolator", "-",
         "", "", "-", 0, None, "", ""),
    ]


def BomCsv():
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["Section", "Source", "Plan", "Item", "Part or ASIN", "Description", "Qty needed",
                "Order unit", "Units to order", "Price per unit (USD, %s)" % BomDate, "Line total", "Used for",
                "Notes", "Link"])
    bySrc, byPlan, gantry = {}, {}, 0.0
    for sec, src, plan, item, part, desc, need, unit, units, price, use, note in BomRows():
        # The plan must agree with the price and the section, or the totals below mean nothing.
        want = ((NotBought,) if price is None else
                {"Cutting tools": (Optional,), "Gantry PE": (Buy,)}.get(sec, (Buy, LabFirst)))
        if plan not in want:
            raise ValueError("%s, %s: plan %r, expected %s" % (sec, item, plan, " or ".join(want)))
        line = units * price if (price is not None and units) else None
        if line:
            bySrc[src] = bySrc.get(src, 0.0) + line
            if sec == "Gantry PE":
                gantry += line
            else:
                byPlan[plan] = byPlan.get(plan, 0.0) + line
        w.writerow([sec, src, plan, item, part, desc, need, unit, units,
                    "" if price is None else "%.2f" % price, "" if line is None else "%.2f" % line,
                    use, note, Link(src, part)])

    def Total(label, usd, note=""):
        w.writerow(["", "", "", label, "", "", "", "", "", "", "%.2f" % usd, "", note, ""])

    box, lab = byPlan.get(Buy, 0.0) + byPlan.get(LabFirst, 0.0), byPlan.get(LabFirst, 0.0)
    for key in (Amz, Mc, Trc, Dk):
        Total("Total, %s" % key, bySrc.get(key, 0.0))
    Total("Total, control box", box)
    Total("Total, lab stock first (control box fasteners)", lab,
          "Take these from the lab's bins first; buy only what is missing")
    Total("Total, gantry PE", gantry, "Bought with the box; the survey sets how much of it the gantry takes")
    Total("New spend: control box and gantry PE, fasteners from lab stock, no cutting tools", box - lab + gantry,
          "New spend is what has to be bought new: the control box total less the lab-stock fasteners, "
          "plus the gantry PE. The optional cutting tools are not in it, and neither are the lines without a price: "
          "issue #570's contactors, relay, contact block, fuses and wire, and the fans")
    Total("Total, cutting tools", byPlan.get(Optional, 0.0),
          "Optional: the alternatives are the shop's saw (no cost) or Misumi cut to order, which ADR-0009 "
          "priced at $146 against $75 for the sticks (+$71)")
    Total("Total, all priced lines", sum(bySrc.values()),
          "Amazon prices read on %s (the cutting tools, the M5 x 8 pack and the M4 assortment, the "
          "cable gland, the gantry PE wire, the acrylic cement and the issue #158 lines on %s; the issue #205 "
          "wire and fuse lines and the issue #209 terminal block packs on %s), McMaster on 2026-10-15 (the "
          "acrylic on 2026-10-18, the issue #516 M5 screws and the issue #535 M5 nut on %s), TRC Electronics and Digi-Key on %s (the 12 V DC-DC and its pigtail), TRC on %s (the two "
          "DDR-30G-5), the issue #546 inlet, cord, ground bar, connector and #8-32 nut lines on %s, the issue #571 fan from a search listing on %s; shipping and "
          "tax extra" % (BomDate, ToolDate, WireDate, PlateFastDate, Dc12Date, DdrDate, InletDate, FanDate))
    return out.getvalue()

# ---------------------------------------------------------------- the interface table (issue #276)

# docs/wiring/interface.md: what the box offers the rest of the machine, written from the constants above so
# it cannot drift from the sheets. Box coordinates: x front (operator) to back, 0 to BoxD; y left to right,
# 0 to BoxW; z up, 0 at the base plate's underside, the feet below it. A point on a wall is given on the
# frame's face behind its panel (the panel's inner face); the panel lies PanelThick() further out.
InterfaceFile = "interface.md"
# Every cable that leaves the box ends in an inline connector on a pigtail about this long, box side, so the
# box lifts out by unplugging (ADR-0029). GX16-5 for motor cables, pin 5 the shield drain (control box lead,
# 2026-11-28: a GX16-4 has no contact for it); GX12 for field and sensor cables, a spare pin as the drain of
# a shielded one.
PigtailL = 300.0
MotorConnector = "GX16-5"          # tools/stowage_interface.py Pigtail["MotorConnector"] must name the same part
ConnectorOf = {
    "motor": MotorConnector + " inline pair, one per motor cable; pin 5 carries the shield drain to PE in the box",
    "field": "GX12 inline pairs, one per cable, keyed or of different pin counts (see the rule above); a spare pin "
             "carries the drain of a shielded cable",
    "loop": "GX12 inline pair of 5 pins or more for the 5 cores, which mates with no other pair at this hole; unplugged, it "
            "opens both channels, S2 NC1's and NC3's, and K2 and K3 drop, as on an E-stop press",
    "power": "inline pair, type open: rate its contacts for the fuse it hangs on",
    "usb": "none: the USB cable unplugs at its far end and is pushed back through the grommet",
    "tube": "none: the tube comes off its fitting in the box and is drawn out through the grommet",
    "plug": "the DC-DC's own plug pigtail, unchanged",
    "beam": "none: the cable lands on its pluggable block in P-UL inside the box; at a lift-out it is unplugged "
            "there and drawn out through UL into the strip",
    "pe": "a bolted ring lug for now; a connector with a PE contact that mates first and breaks last later",
    "mains": "unchanged, no pigtail",
}
# What leaves at each entry, as sheet 2 draws it (ExitNotes), with the connector class of each cable.
OdriveFuse = "F2-%d" % (FuseUse["FB2"].index("ODrive") + 1)
EntryCables = {
    "UL": [("P-UL: the %s beam cable (pin %s)" % (cable, pin if not pin.startswith("A") else "%d, %s" % (
        54 + int(pin[1:]), pin)), "beam") for cable, pin in PulCables],
    "ULM": [("%s motor" % ax, "motor") for ax in UlmAxes],
    "UF": [("Mega USB, to the bench laptop or the Pi", "usb"), ("Pi GPIO, to the tower SSRs", "field"),
           ("camera USB extension, from the Pi (#240)", "usb")],
    "UR": [("%s motor" % ax, "motor") for ax in UrAxes] + [("gantry PE trunk", "pe")],
    "UB": [("X4: the gantry and syringe block endstops, a pair each", "field"), ("X5: the servos", "field"),
           ("X6: the lid (S4 and the UV array, S5) and the argon valve", "field"), ("X7: the status tower", "field"),
           ("camera USB extension, to the head camera (#240)", "usb")],
    "LF": [("Pi 5 V feed, the 5 V supply", "power"), ("screen 12 V, the DC-DC's plug pigtail", "plug"),
           ("E-stop loop, from X2", "loop"), ("sensor hub USB, to the host (#234, issue #336)", "usb")],
    "LB": [("ODrive 24 V feed, %s and 0V-P 2" % OdriveFuse, "power"),
           ("J11, the ODrive's isolated UART, to the spin coater base: 4 conductors and the shield's drain, so a pair with "
            "5 pins", "field"),
           ("the sensor hub's %d shielded sensor cables, on the hub's side of the hole (#234, issue #336)" % HubCables,
            "field"),
           ("the SDP810's two tubes, to the FFU plenum and the work area (#333)", "tube")],
    "gland": [("110 VAC panel cable: X1 1-3 and PE", "mains")],
    "inlet": [("mains: L, N, PE", "mains")],
}
# The storage strip left of the box was taken as 18 1/16 in between the inner front and back walls (owner's
# measurement of the area for the box and the feeder, 2026-11-16). The owner measured the gap between the lower
# gantry members' inner faces at the box on 2026-12-07 (LowerGapResidual): it settles the box's fit, and the
# interface lists both.
StripDepth = (18 + 1 / 16) * 25.4
MarlinAxisOf = {"X": "X", "Y1": "Y", "Y2": "Y2", "Z": "Z", "A": "I", "B": "J", "C": "K", "U": "U"}
AxisRole = {"X": "gantry X", "Y1": "gantry Y, first motor", "Y2": "gantry Y, second motor", "Z": "gantry Z",
            "A": "filter feed, the C column's lift", "B": "syringe height", "C": "syringe plunger",
            "U": "mask library elevator"}


def Exact(v):
    """v to 4 decimals, trailing zeros dropped: a sheet thickness as bought (3.175, 1.5875)."""
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return s if s != "-0" else "0"


def PanelThick(panel):
    """The panel's thickness: the lower back is aluminum, the rest acrylic."""
    return BasePlateT if PanelSpec(panel)[4] == "aluminum" else PanelT


def BoxPoint(panel, u, v):
    """(x, y, z) in box coordinates of a panel's point (u, v), on the frame's face behind the panel."""
    wall, z0 = PanelWall[panel]
    if wall == "top":
        return (u, v, BoxH)
    z = z0 + v
    return {"left": (u, 0.0, z), "right": (u, BoxW, z), "front": (0.0, u, z), "back": (BoxD, u, z)}[wall]


def BoxNeedsX():
    """What the box needs front to back between the lower gantry members' inner faces: the frame or its feet,
    whichever reaches further, and FrameGapMin, since the lower front and back panels stand over the members
    (ADR-0036)."""
    return GantryChecks()["feet span"] + FrameGapMin


def LidLimit():
    """How far an item may stand over the top panel's M5 heads and stay on the lid through a lift-out: the
    room at the nominal lift less LiftMargin, rounded down to 0.1 mm, so the lift keeps LiftMargin at the feet
    and at the front middle member (control box lead, 2026-11-28)."""
    return math.floor((GantryChecks()["forward"] - LiftMargin) * 10 + 1e-6) / 10


def MmDown(v):
    """v rounded down to 0.1 mm, for a limit."""
    return Mm(math.floor(v * 10 + 1e-6) / 10)


def MegaLabel(d):
    """The board label of digital pin d (A0 = D54)."""
    return "A%d" % (d - 54) if d >= 54 else str(d)


def MegaD(label):
    return 54 + int(label[1:]) if label.startswith("A") else int(label)


def DrawnPins():
    """[(label, what)] of every Mega pin the sheets draw, named as tools/check_wiring_pins.py names them."""
    out = []
    for ax, labels in DriverPins.items():
        out += [(lab, "%s %s" % (ax, kind)) for kind, lab in zip(("STEP", "DIR", "ENABLE"), labels)]
    out += [(lab, "%s endstop" % ax) for ax, lab in EndstopPins]
    out += [(lab, what) for what, lab in OtherPins.items()]
    return out


def InterfaceChecks():
    """Raise unless the interface table agrees with the drawings: each grommet's (u, v) is a GrommetHole in
    PanelGeom() and a circle of that size in the nested panel DXF; its box (x, y) is the sheets' plan
    position (StudyExits(), which sheet 2's exits and sheet 3's plans share); on the front and back, its
    box (y, z) is sheet 5's flange centre (FaceProtrusions()); it sits inside its panel's window. Each
    entry's cable list covers every entry and every motor once; each reserved fuse is a spare; the
    reserved pins are board labels, used once. Returns the number of grommets checked."""
    exits, dxf = StudyExits(), {}
    for name, text in PanelDxfFiles().items():
        dxf[name] = [c for c in ReadDxf(text)[1] if c[0] == "circle"]
    keys = [k for _, _, _, k in CableEntries]
    n = 0
    for (panel, u, v, _), key in zip(GrommetAt(), keys):
        if (u, v, GrommetHole) not in PanelGeom(panel)[1]:
            raise ValueError("%s: no %s hole at (%s, %s) in PanelGeom()" % (key, Mm(GrommetHole), Fmt(u), Fmt(v)))
        x, y, z = BoxPoint(panel, u, v)
        ex = exits[key]
        if abs(ex[0] - x) > 1e-6 or abs(ex[1] - y) > 1e-6 or ex[2] != ("upper" if z > UpPlate0 else "lower"):
            raise ValueError("%s: box (%s, %s, %s) against the plans' %s" % (key, Fmt(x), Fmt(y), Fmt(z), ex))
        wall, z0 = PanelWall[panel]
        w0, w1, w2, w3 = PanelWindow(panel)
        if not (w0 < u < w2 and w1 < v < w3):
            raise ValueError("%s: (%s, %s) outside its panel's window" % (key, Fmt(u), Fmt(v)))
        if wall in ("front", "back"):
            r = GrommetFlange / 2
            hits = [p for p in FaceProtrusions(wall) if p[0].startswith("grommet flange")
                    and abs((p[1] + p[2]) / 2 - y) < 1e-6 and abs((p[3] + p[4]) / 2 - z) < 1e-6
                    and abs(p[2] - p[1] - 2 * r) < 1e-6]
            if len(hits) != 1:
                raise ValueError("%s: sheet 5 has no flange centred at y %s, z %s" % (key, Fmt(y), Fmt(z)))
        found = 0
        for sheet, parts in NestPlan().items():
            for name, px, py, pw, ph in parts:
                if name != panel:
                    continue
                if name == BackPanel:
                    # the aluminum lower back panel is drilled through its template, origin at its (u, v) corner
                    cx, cy, file = u, v, "panel_lower_back_template.dxf"
                else:
                    cx, cy = NestXform(name, px, py, pw, ph)(u, v)
                    file = "panels_%s.dxf" % sheet.replace(" ", "_")
                found += sum(1 for c in dxf.get(file, []) if abs(c[1] - cx) < 1e-3 and abs(c[2] - cy) < 1e-3
                             and abs(c[3] - GrommetHole / 2) < 1e-3)
        if found != 1:
            raise ValueError("%s: %d grommet circles in the panel DXFs, 1 wanted" % (key, found))
        n += 1
    if sorted(EntryCables) != sorted(keys + ["gland", "inlet"]):
        raise ValueError("EntryCables covers %s, the entries are %s" % (sorted(EntryCables), sorted(keys)))
    motors = sorted(c.split()[0] for cs in EntryCables.values() for c, k in cs if k == "motor")
    if motors != sorted(DriveAxes):
        raise ValueError("motor cables at the entries: %s, drivers: %s" % (motors, sorted(DriveAxes)))
    if any(k not in ConnectorOf for cs in EntryCables.values() for _, k in cs):
        raise ValueError("a cable class without a connector")
    StorageCrossCheck()
    for (fb, slot), _ in ReservedFuses.items():
        if FuseUse[fb][slot - 1] != "spare":
            raise ValueError("F%s-%d is reserved but drawn as %s" % (fb[2], slot, FuseUse[fb][slot - 1]))
    g = GantryChecks()
    z = {(w, n): m0 for w in ("front", "back") for n, m0, _ in MemberBands(w)}
    if LidLimit() < 0 or g["lift"] + g["box top"] + LidLimit() > z[("front", "middle")] - LiftMargin + 1e-6:
        raise ValueError("the lid limit %s does not keep %s mm under the front middle member at the nominal lift"
                         % (Mm(LidLimit()), Mm(LiftMargin)))
    labels = [p for p, _, _, _, _, _, _ in ReservedPins]
    for p in labels:
        if not (p.isdigit() and int(p) < 54 or p.startswith("A") and p[1:].isdigit() and int(p[1:]) < 16):
            raise ValueError("reserved pin %s is not a board label" % p)
    if len(set(labels)) != len(labels):
        raise ValueError("a pin is reserved twice: %s" % labels)
    return n


# Strip entries the storage interface still places without the box's feet: its Z is the box z, FootH under the h
# that ADR-0036 makes it. StorageCrossCheck() accepts exactly that offset or none, each within 0.01, until the
# storage lead's follow-up to #350 adds FootH to UL and ULM; that follow-up removes this allowance.
StorageLag = set()
StorageMatch = {}                  # entry: "h" (with the feet) or "box z (storage lags by FootH)", as matched


def StorageCrossCheck():
    """Raise unless the storage interface (tools/stowage_interface.py, read, not copied) agrees with the box at
    the strip wall (issue #277): UL and ULM at the same u and height, every grommet the storage interface lists on
    the box's left wall is one of the box's left-wall entries, and the motor pigtails' connector is the same part.
    The height may sit at the box's h or exactly FootH under it (StorageLag), and StorageMatch says which.
    Returns the number of strip entries."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import stowage_interface as SI
    mine = {k: (p, u, v) for (p, u, v, _), (_, _, _, k) in zip(GrommetAt(), CableEntries)}
    for key, e in SI.CableEntries.items():
        if "left" not in e["Wall"]:
            continue
        if key not in mine or PanelWall[mine[key][0]][0] != "left":
            raise ValueError("the storage interface has %s on the box's left wall; the box has no such entry" % key)
        p, u, v = mine[key]
        h = BoxPoint(p, u, v)[2] + FootH    # the storage interface's Z is up from the bench
        if abs(e["U"] - u) > 1e-6 or (abs(e["Z"] - h) > 0.01 and abs(e["Z"] - (h - FootH)) > 0.01):
            raise ValueError("%s: the storage interface has u %s, Z %s; the box has u %s, h %s"
                             % (key, Fmt(e["U"]), Fmt(e["Z"]), Fmt(u), Fmt(round(h, 2))))
        if abs(e["Z"] - h) > 0.01:
            StorageLag.add(key)
            StorageMatch[key] = "box z (storage lags by FootH %s)" % Exact(FootH)
        else:
            StorageMatch[key] = "h (with the feet)"
    for key in ("UL", "ULM"):
        if key not in SI.CableEntries or key not in SI.StripEntries:
            raise ValueError("the storage interface does not list %s as a strip entry" % key)
    have = {MegaD(pin) for _, pin in PulCables}
    for name, beam in SI.BeamPins.items():
        if "optional" not in beam["Use"] and beam["Pin"] not in have:
            raise ValueError("the storage interface's beam %s (pin %d) has no block on P-UL" % (name, beam["Pin"]))
    if SI.Pigtail["MotorConnector"] != MotorConnector:
        raise ValueError("motor connector: the storage interface has %s, the box %s"
                         % (SI.Pigtail["MotorConnector"], MotorConnector))
    return len(SI.StripEntries)


def InterfaceOpen():
    """What the interface still waits on, computed: listed in interface.md."""
    out = []
    g = GantryChecks()
    m = g["mounts"]["right"]
    out.append("The right mount: the play from the right panels to the right middle member's inner face is %s mm, "
               "%s. The spacer (%s thick) and the panel screw (%s) follow the owner's tape." % (
                   Fmt(round(m["play"], 2)), MountPlaySource, Mm(m["spacer"]), m["screw"]))
    StorageCrossCheck()
    if StorageLag:
        out.append("The storage interface still places %s on the box without its feet (Z = box z): with the feet "
                   "(ADR-0036) they stand %s higher, at h = z + %s. The storage lead updates it (#281); until "
                   "then StorageCrossCheck() accepts exactly that difference." % (
                       " and ".join(sorted(StorageLag)), Exact(FootH), Exact(FootH)))
    out.append("Front to back, the storage strip was taken as %s mm (18 1/16 in) between the inner front and back "
               "walls; the owner measured %s + %s to %s between the lower members at the box (2026-12-07), %s more. "
               "The strip's depth and its BoxY0 (the box's front panel on the front member) are the storage lead's."
               % (Exact(StripDepth), Fmt(BoxD), Exact(LowerGapResidual[0]), Exact(LowerGapResidual[1]),
                  Exact(round(BoxD + LowerGapResidual[0] - StripDepth, 4))))
    out.append("The right members: " + ButtonText(g) + ". Tape both inner faces at the box; FootSettle (%s mm, the "
               "feet's settling under the box) is assumed: measure a loaded foot." % Fmt(FootSettle))
    hb = HubBand()
    out.append("Sensor hub: its carrier's size across the rail (%s mm here) and its height are assumed; the band "
               "holds a carrier up to %s mm along, %s mm across and %s mm over the rail. A Pico board is 51 x 21 mm, "
               "so it lies flat in the band neither across the rail (SENSOR_HUB.md's long axis) nor along it: stand "
               "it on edge, or bring a larger carrier to the control box lead. Fit the real carrier before it is built."
               % (Mm(PartSize["Hub"][1]), Mm(hb["along"]), Mm(hb["across"]), Mm(hb["height"])))
    field = UpperRails()["field"]
    room = BackRunX - BackRunW / 2 - FieldEndGap - field["a1"]
    slack = (field["need"][0] - field["a0"], field["a1"] - field["need"][1])   # free rail as cut (issue #395)
    out.append("P-UL: WAGO 2020-1201 carrier blocks, %s mm wide by Standard Electric Supply's listing (WAGO's data "
               "sheet not read); the listing's 1.909 in (48.5 mm) height, if it is the size across the rail, is 6 mm "
               "more than the field rail's row: fit one on the rail before buying. D's optional beam (pin 59) has no "
               "block yet: its 3 poles take %s mm. Past P-UL's end of the rail there are %s mm of rail and %s more of "
               "floor before the back run, %s in all, too little; the rail as cut has %s mm free at its front end, by "
               "X2, so the block fits only if the whole field run slides that far forward." % (
                   Mm(PartSize["PlugTerm"][0]), Mm(3 * PartSize["PlugTerm"][0]), Mm(slack[1]), Mm(room),
                   Mm(slack[1] + room), Mm(slack[0])))
    out.append("The owner confirms GX16-5 for the motor cables before ordering: the owner chose GX16-4, which has "
               "no contact for the shield drain.")
    out.append("For the connectors issue: the power feeds at LF and LB (%s) and the gantry PE trunk at UR, which "
               "stays a bolted ring lug until a connector with a PE contact that mates first and breaks last is "
               "chosen." % ConnectorOf["power"])
    out.append("The owner confirms the driver currents: U and A at %s (ADR-0030, #300); the others are not set on "
               "the sheets." % DriverAmps["U"])
    return out


def InterfaceMd():
    """docs/wiring/interface.md."""
    InterfaceChecks()
    g = GantryChecks()
    z = {(w, n): m0 for w in ("front", "back", "right") for n, m0, _ in MemberBands(w)}
    midZ = z[("front", "middle")]
    m = g["mounts"]["right"]
    L = []
    A = L.append
    A("# Control box interface")
    A("")
    A("Generated by `tools/draw_wiring.py` (`InterfaceMd()`) from the constants that draw the sheets; do not "
      "edit by hand. Issue #276, ADR-0029. Pin and fuse reservations go through the control box lead.")
    A("")
    A("## Coordinates")
    A("")
    A("- Box x runs from the front (operator side) to the back, 0 to %s. Box y runs from left to right, 0 to %s. "
      "Box z runs up, 0 at the base plate's underside; the rubber feet stand %s below it, on the bench. h is up "
      "from the bench: h = z + %s. The gantry stands on the bench with no feet (ADR-0036)."
      % (Fmt(BoxD), Fmt(BoxW), Exact(FootH), Exact(FootH)))
    A("- The frame is %s x %s x %s (x, y, z), 2020 with a %s mm slot. A point on a wall is on the frame's face "
      "behind the panel; the panel lies outside it: %s acrylic, the lower back %s aluminum."
      % (Fmt(BoxD), Fmt(BoxW), Fmt(BoxH), Mm(SlotOpen), Exact(PanelT), Exact(BasePlateT)))
    A("- A wall panel's (u, v): v up from its bottom edge; u along x on the side walls (front edge at u = 0), "
      "along y on the front and back walls (left edge at u = 0). On the top, u = x and v = y.")
    A("- Front to back: only the frame stands between the lower gantry members (h 0 to %s); the lower front and "
      "back panels start at z %s, over the members' top faces. The right mount brackets hold the box; their "
      "member's slot lets it sit anywhere within the gap." % (Fmt(Frame), Fmt(LowerTrim)))
    A("")
    A("## Envelope and lift-out (ADR-0015)")
    A("")
    A("| What | Value |")
    A("|---|---|")
    A("| Frame | x 0 to %s, y 0 to %s, z 0 to %s |" % (Fmt(BoxD), Fmt(BoxW), Fmt(BoxH)))
    A("| Over the panels | x -%s to %s, y -%s to %s; panel screw heads stand %s proud |"
      % (Exact(PanelT), Exact(BoxD + max(PanelThick(p) for p, (w, _) in PanelWall.items() if w == "back")),
         Exact(PanelT), Exact(BoxW + PanelT), Fmt(HeadM5H)))
    A("| Top panel | z %s to %s; its M5 heads to z %s |" % (Fmt(BoxH), Exact(BoxH + PanelT), Exact(g["box top"])))
    A("| Front middle gantry member, underside | z %s (h %s; h %s or more needed) |"
      % (Exact(round(midZ, 4)), Fmt(midZ + FootH), Exact(round(g["front middle least h"], 4))))
    A("| Right middle gantry member, top face (the mount) | z %s, h %s: the owner sets it at %s |"
      % (Exact(round(m["member top h"] - FootH, 4)), Exact(round(m["member top h"], 4)), MidTopText()))
    A("| Lift to come out | %s nominal, the storage lead's window %s to %s: the feet %s over a lower member's top "
      "face. %s to %s keeps %s at both ends; at %s the feet just clear it, at %s the heads touch the front middle "
      "member |"
      % (Exact(g["lift"]), Fmt(StorageLiftWindow[0]), Fmt(StorageLiftWindow[1]), Mm(LiftMargin),
         Exact(g["lift window"][0]), Exact(round(g["lift window"][1], 4)), Mm(LiftMargin),
         Exact(g["lift band"][0]), Exact(round(g["lift band"][1], 4))))
    A("| Room over the top panel's heads, lifted %s, under the front middle member | %s |"
      % (Exact(g["lift"]), Exact(round(g["forward"], 4))))
    A("| Room under the back center member at that lift (reported, not used) | %s |" % Fmt(g["back exit"]))
    A("| Between the lower gantry members' inner faces | %s + %s to %s, measured at both box ends (owner, "
      "2026-12-07): the box needs %s, its %s frame or its feet where they reach further, with %s to spare; the "
      "storage strip was taken as %s |"
      % (Fmt(BoxD), Exact(LowerGapResidual[0]), Exact(LowerGapResidual[1]), Exact(round(BoxNeedsX(), 4)), Fmt(BoxD),
         Fmt(FrameGapMin), Exact(StripDepth)))
    A("")
    A("**Lid rule.** Anything that stands more than %s mm over the top panel's M5 heads (above z %s) comes off "
      "the lid without tools before a lift-out; the towers' knurled thumb screws come off with the towers. Nothing "
      "on the lid covers a driver vent in the top panel. The limit keeps %s mm at both ends of the nominal %s "
      "lift: the feet clear a lower member by %s, and an item %s mm tall passes the front middle member with %s. "
      "Without that margin, an item would touch the member at %s over the heads."
      % (Mm(LidLimit()), MmDown(g["box top"] + LidLimit()), Mm(LiftMargin), Exact(g["lift"]), Mm(LiftMargin),
         Mm(LidLimit()), Exact(round(g["forward"] - LidLimit(), 4)), Exact(g["forward"])))
    A("")
    A("Lift-out (sheet 5): unplug the mains cord first. Free the 110 VAC panel cable at the operator panel "
      "(S1, H1): it is wired to X1 inside, through the M20 gland, with no connector. Unplug every inline pair, push "
      "the box-side pigtails back through their grommets, unplug the Mega USB at its far end, and free the gantry PE "
      "trunk at the gantry bar. Take the lid's removable parts off and the 2 right mount brackets off; lift "
      "%s and slide forward under the front middle member. The lid's hard points for the prep towers are a later "
      "issue." % Exact(g["lift"]))
    A("")
    A("## Cable entries")
    A("")
    A("Each grommet is a %s mm hole halfway up its panel's window (flange %s across). x, y, z are the hole's "
      "centre on the frame's face." % (Mm(GrommetHole), Mm(GrommetFlange)))
    A("")
    A("| Entry | Wall | u | v | x | y | z | Hole | Carries |")
    A("|---|---|---|---|---|---|---|---|---|")
    for (panel, u, v, cables), key in zip(GrommetAt(), [k for _, _, _, k in CableEntries]):
        x, y, zz = BoxPoint(panel, u, v)
        A("| %s | %s | %s | %s | %s | %s | %s | %s %s | %s |"
          % (key, panel.split(":")[0].lower(), Fmt(u), Fmt(v), Fmt(x), Fmt(y), Fmt(zz), Dia, Mm(GrommetHole),
             cables))
    _, w1, _, w3 = PanelWindow(BackPanel)
    gv = (w1 + w3) / 2
    x, y, zz = BoxPoint(BackPanel, DoorGland[0], gv)
    A("| gland | lower back | %s | %s | %s | %s | %s | %s %s, M20 x 1.5 | the 110 VAC panel cable (ADR-0013) |"
      % (Fmt(DoorGland[0]), Fmt(gv), Fmt(x), Fmt(y), Fmt(zz), Dia, Mm(DoorGland[1])))
    (uc, vc), shape, _ = MainsCuts[InletName]
    x, y, zz = BoxPoint(BackPanel, uc, vc)
    A("| inlet | lower back | %s | %s | %s | %s | %s | %s x %s, R %s; flange %s x %s | mains L, N, PE: C14, %s; its 2-pole "
      "%d A breaker is Q0 (ADR-0041); %s deep behind the panel |"
      % (Fmt(uc), Fmt(vc), Fmt(x), Fmt(y), Fmt(zz), Mm(shape[1]), Mm(shape[2]), Mm2(shape[3]), Mm(InletFlange[0]),
         Mm(InletFlange[1]), InletPart[0], InletAmps[0], Mm(InletDepth)))
    A("")
    A("Issue #277 (ADR-0031) set these entries: the left wall keeps only the storage strip's cables (UL, ULM), "
      "every gantry, syringe block and spin coater cable leaves by the right wall or the back, and the operator "
      "panel's by the front. UB, LB and LF keep their rings outside the back wall's mains span and the 110 VAC "
      "compartment's edge (y %s). Outside the box, a motor entry's hole stands at least %s mm from a signal "
      "entry's, edge to edge (#275's near-length rule); the closest pair is %s at %s mm."
      % (Mm(MainsZoneY), Mm(BundleGap), "%s and %s" % ClosestBundles()[1:], Mm(ClosestBundles()[0])))
    A("")
    A("## Connectors at the entries (ADR-0029)")
    A("")
    A("Every cable that leaves the box ends in an inline connector on a pigtail of about %s mm, box side: GX16-5 "
      "for motor cables, pin 5 the shield drain (the owner confirms it before ordering), and GX12 for field and "
      "sensor cables, a spare pin as the drain of a shielded one. No connector is mounted in a panel. The mains inlet "
      "and the 110 VAC panel cable are unchanged. One pair per cable. Pairs that carry 24 V (the X6 lid and "
      "valve feeds, the E-stop loop) and pairs that land on Mega pins (X4's endstops, X5's servos) are keyed "
      "apart or have different pin counts, so no wrong mate puts 24 V on a Mega pin." % Mm(PigtailL))
    A("")
    A("| Entry | Cable | Connector |")
    A("|---|---|---|")
    for key in [k for _, _, _, k in CableEntries] + ["gland", "inlet"]:
        for cable, kind in EntryCables[key]:
            A("| %s | %s | %s |" % (key, cable, ConnectorOf[kind]))
    A("")
    A("ADR-0031 (amends ADR-0022): the strip motors' cables (%s) take the back run to ULM; the other six leave the "
      "motor duct for UR in front of the shield bar, each drain on its own terminal of the shield bar."
      % " and ".join(UlmAxes))
    A("")
    A("## Driver slots (ADR-0022)")
    A("")
    rails = {s["block"]: s for s in DeckSolids() if s["deck"] == "upper" and s["kind"] == "rail"}
    drv = {s["label"]: s["box"] for s in DeckSolids() if s["deck"] == "upper" and s["key"] == "TB6600"}
    A("Eight TB6600 on the drivers' rail (x %s to %s at y %s), left edges at x = %s + %s i. Every slot is "
      "used; the rail takes no ninth: cable slot 1 starts at x %s, past the rail's end."
      % (Mm(rails["DRV"]["box"][0]), Mm(rails["DRV"]["box"][2]), Fmt((rails["DRV"]["box"][1] + rails["DRV"]["box"][3]) / 2),
         Fmt(DrvX[0]), Fmt(DrvX[1] - DrvX[0]), Mm(CableSlots[0][0])))
    A("")
    A("| Slot | Axis | Marlin axis | Role | x | y | Fuse | PUL, DIR, ENA | Current | Leaves by |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    for i, ax in enumerate(RowAxes):
        x0, y0, x1, y1 = drv[ax]
        f = FuseUse["FB2"].index(ax) + 1
        A("| %d | %s | %s%s | %s | %s to %s | %s to %s | F2-%d, %s A | %s | %s | %s |"
          % (i, ax, MarlinAxisOf[ax], ", firmware pending" if ax in PendingAxes else "", AxisRole[ax], Fmt(x0), Fmt(x1),
             Fmt(y0), Fmt(y1), f, FuseAmps["FB2"][f - 1], ", ".join(DriverPins[ax]), DriverAmps[ax],
             "ULM" if ax in UlmAxes else "UR"))
    A("")
    A("Places kept for drivers 9 and 10 (issue #571, ADR-0044), not fitted: each hangs from the lid ring's back rail by a "
      "printed carrier, on edge. They have no Mega pins and no fuse way of their own: each would share one way of FB2 with "
      "a driver set to 0.5 A.")
    A("")
    A("| Place | x | y | z | Shares |")
    A("|---|---|---|---|---|")
    for name, b, way, ax in HungDrivers:
        A("| driver %s | %s to %s | %s to %s | %s to %s | %s with %s |"
          % (name, Mm(b[0]), Mm(b[3]), Mm(b[1]), Mm(b[4]), Mm(b[2]), Mm(b[5]), way, ax))
    A("")
    A("Driver current (`DriverAmps`): the TB6600's DIP setting, on each driver's label on sheet 2B. U and A drive the "
      "storage towers' worm stages at 0.5 A, the lowest setting of the common TB6600 table (owner, 2026-11-28, #300, "
      "ADR-0030); a bench step confirms it on the installed units' printed table. The others are not set on the "
      "sheets.")
    A("")
    A("## Fuse slots")
    A("")
    A("FB2 is cut by the E-stop (K2 and K3 in series, ADR-0045); FB1 stays live through it. Both are 12-way modules.")
    A("")
    for fb in ("FB1", "FB2"):
        A("| %s | Use | Fuse | Reserved |" % fb)
        A("|---|---|---|---|")
        for i, use in enumerate(FuseUse[fb]):
            r = ReservedFuses.get((fb, i + 1))
            A("| F%s-%d | %s | %s | %s |" % (fb[2], i + 1, use, (FuseAmps[fb][i] + " A") if FuseAmps[fb][i] else "",
                                            "%s (%s, %s)" % r if r else ""))
        A("")
    A("| F3 | From | To | Fuse |")
    A("|---|---|---|---|")
    for pole, amps, a, b in F3Poles:
        A("| %s | %s | %s | %s |" % (pole, a, b, (amps + " A") if amps else ""))
    A("")
    A("## Sensor hub (#234, ADR-0027)")
    A("")
    hb = HubBand()
    A("Issue #336: the hub has its own TS35 rail on the lower deck, against the left wall behind FB1. The upper deck "
      "has no band for it on the field side: the field rail holds no %s mm past X8 once P-UL is on it, the logic "
      "rail ends at the SSR inputs' duct, and the strip behind the back run is beside the strip motors' cables. On "
      "the lower deck the motor duct, the TB6600 row and the SSR duct are all on the other deck, and the 110 VAC "
      "compartment's edge is at y %s. Its cables need no opening in the upper plate." % (Mm(SensorHubAlong),
                                                                                        Mm(MainsZoneY)))
    A("")
    A("| Item | Where |")
    A("|---|---|")
    A("| Deck | lower, on the base plate |")
    A("| Rail | TS35 along x, x %s to %s, centred at y %s |"
      % (Mm(hb["rail"][0]), Mm(hb["rail"][1]), Fmt(hb["centre"])))
    A("| Parts | y %s to %s (%s mm across the rail), front to back: the slack, an end clamp, the hub, PE-H, an end "
      "clamp |" % (Mm(hb["parts"][0]), Mm(hb["parts"][1]), Mm(hb["parts"][1] - hb["parts"][0])))
    A("| Hub carrier | x %s to %s as drawn, %s x %s x %s mm (along, across, tall; across and tall assumed). It fits "
      "up to %s mm along the rail (the slack used up), %s mm across (keeping %s mm of floor to the lower duct's line "
      "for the hub's cables), %s mm over the rail's top face (%s mm under the sagged upper plate and the tails of "
      "the screws through it) |"
      % (Mm(hb["hub"][0]), Mm(hb["hub"][1]), Mm(PartSize["Hub"][0]), Mm(PartSize["Hub"][1]), Mm(PartSize["Hub"][2]),
         Mm(hb["along"]), Mm(hb["across"]), Mm(HubLaneMin), Mm(hb["height"]), Mm(PartClear)))
    A("| Slack | %s mm of rail in front of the front end clamp, past the 5 mm a rail keeps beyond its parts |"
      % Mm(hb["slack"]))
    A("| PE-H | %d USLKG 5 at x %s to %s, the hub's own rail end by LB: one clamp the rail's 12 AWG home run, the "
      "other %d the sensor cables' drains, two to a clamp in twin ferrules, at the box end only; never 0V-S, never "
      "the #269 shield bar |" % (HubPeBlocks, Mm(hb["pe"][0]), Mm(hb["pe"][1]), 2 * HubPeBlocks - 1))
    A("| End clamps | %s |" % ", ".join("x %s to %s" % (Mm(a), Mm(b)) for a, b in hb["clamps"]))
    A("| Sensor cables | %d shielded twisted pair in by LB, each on a GX12 pigtail at LB, at y %s to %s of the hole; "
      "the ODrive's 24 V feed and J11 at y %s to %s, %s mm away at the wall. From the lower duct's end (x %s) to LB "
      "the two run side by side across the floor: tie them apart, never in one bundle |"
      % (HubCables, Mm(hb["lb"][0][0]), Mm(hb["lb"][0][1]), Mm(hb["lb"][1][0]), Mm(hb["lb"][1][1]), Mm(hb["gap"]),
         Mm(LowerRails()["fuses"]["a1"])))
    A("| SDP810 tubes | both in by LB, from the rear chase (#333) |")
    A("| USB | out by LF, to the host at the operator panel; not by cable slot 3 |")
    A("| Mega pins | none |")
    A("")
    A("The hub's ground is the host's USB ground. Every analog cable's shield is drained at the box end only, to "
      "PE-H (ADR-0027). The hub is no block of the packing study (`StudyOmit`): it is wired to no other block.")
    A("")
    A("## Mega 2560 pins")
    A("")
    A("Board labels (A0 = D54). Axes by their drawn names (A = Marlin I, B = J, C = K). \"firmware\" means "
      "the firmware headers define it (`pins_RAMPS_14_RMR.h` on top of the stock `pins_RAMPS.h`, and "
      "`Configuration_adv.h` for the relays, the lid switch and the motor-power sense) and "
      "`tools/check_wiring_pins.py` checked it. Never `analogWrite` %s: Marlin needs their timers."
      % ", ".join("%s (%s, %s)" % ((k,) + NoAnalogWrite[k]) for k in sorted(NoAnalogWrite, key=int)))
    A("")
    A("| Pin | D | Use | Lead | State |")
    A("|---|---|---|---|---|")
    drawn = {}
    for lab, what in DrawnPins():
        drawn.setdefault(MegaD(lab), []).append(what)
    res = {}
    for p, use, lead, iss, state, define, same in ReservedPins:
        res.setdefault(MegaD(p), []).append((use, lead, iss, state, define, same))
    wd = {MegaD(p): (use, lead, iss, why) for p, use, lead, iss, why in WithdrawnPins}
    free, avoid = {MegaD(p): w for p, w in MegaFree}, {MegaD(p): w for p, w in MegaAvoid}
    for d in range(MegaPins):
        lab = MegaLabel(d)
        uses, leads, states = [], [], []
        if str(d) in MegaSerial0:
            uses.append(MegaSerial0[str(d)])
            leads.append("control box")
            states.append("fixed")
        for what in drawn.get(d, []):
            ax = what.split()[0]
            pending = ax in PendingAxes
            uses.append("%s (%s)" % (what, AxisRole[ax]) if ax in AxisRole else what)
            leads.append("control box")
            states.append("drawn, firmware pending" if pending else "firmware, drawn")
        for use, lead, iss, state, define, same in res.get(d, []):
            if same and same in drawn.get(d, []):
                if use != AxisRole.get(same.split()[0]):
                    uses[drawn[d].index(same) + (1 if str(d) in MegaSerial0 else 0)] += " = %s" % use
                leads.append("%s (%s)" % (lead, iss))
                continue
            uses.append(use)
            leads.append("%s (%s)" % (lead, iss))
            states.append({"reserved": "reserved", "firmware": "firmware, not drawn",
                           "drawn": "drawn, firmware pending"}[state] + (" (`%s`)" % define if define else ""))
        if d in wd:
            use, lead, iss, why = wd[d]
            uses.append("withdrawn: %s (%s, %s): %s" % (use, lead, iss, why))
        if d in free:
            uses.append(free[d])
            states.append("free")
        if d in avoid:
            uses.append(avoid[d])
            states.append("avoid")
        if not states:
            uses.append("not assigned; stock RAMPS uses it only for options that are off; not verified")
            states.append("unassigned")
        if lab in NoAnalogWrite:
            uses.append("no analogWrite (%s, %s)" % NoAnalogWrite[lab])
        A("| %s | %d | %s | %s | %s |" % (lab, d, "; ".join(uses), ", ".join(dict.fromkeys(leads)),
                                         ", ".join(dict.fromkeys(states))))
    A("")
    A("Mega I2C is not available (20 is K ENABLE, 21 is J STEP), and neither is Serial1 (19 is K DIR). "
      "Logged sensors go to the sensor hub (ADR-0027).")
    A("")
    A("## Pi GPIO (BCM)")
    A("")
    A("| GPIO | Use | Wiring | State |")
    A("|---|---|---|---|")
    for gp, use, wiring, state in PiGpio:
        A("| %s | %s | %s | %s |" % (gp, use, wiring, PiStates[state]))
    A("")
    A("The camera (#240) is a USB device on the Pi, mounted on the gantry head; it uses no GPIO.")
    A("")
    A("## Open")
    A("")
    for item in InterfaceOpen():
        A("- %s" % item)
    return "\n".join(L) + "\n"


def Main():
    outDir = sys.argv[1] if len(sys.argv) > 1 else os.path.join("docs", "wiring")
    os.makedirs(outDir, exist_ok=True)
    print("E-stop chain (ADR-0045): %d states walked, %d wires in cable slot 3, %.0f %% full"
          % ((lambda n, k, f: (n, k, 100 * f))(*StopChainChecks())))
    cutFront, cutBack = BuildCutList()
    sheets = [("wiring_schematic_legal.svg", BuildSchematic()),
              ("wiring_din_rails_lower_legal.svg", BuildDeckWiring("lower")),
              ("wiring_din_rails_upper_legal.svg", BuildDeckWiring("upper")),
              ("wiring_din_rails_names_legal.svg", BuildNomenclature()),
              ("wiring_din_rails_panel_legal.svg", BuildOperatorPanel()),
              ("wiring_din_rails_colors_legal.svg", BuildTerminalColors()),
              ("packing_study_legal.svg", BuildPacking()),
              ("frame_plates_legal.svg", BuildFrame()),
              ("gantry_mount_legal.svg", BuildGantry()),
              ("panel_lower_back_template.svg", BuildBackTemplate()),
              ("cut_list_front_letter.svg", cutFront),
              ("cut_list_back_letter.svg", cutBack)]
    for name, sh in sheets:
        path = os.path.join(outDir, name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(sh.Svg())
        print("wrote", path)
    for kind in ("base", "upper"):
        path = os.path.join(outDir, "deck_%s_plate.dxf" % kind)
        with open(path, "w", encoding="ascii", newline="\n") as f:
            f.write(DxfPlate(kind))
        print("wrote", path)
    for name, nHoles, nSlots in ShopChecks(outDir):
        print("shop drawing of %s: %d holes and %d slots, the same as the file" % (name, nHoles, nSlots))
    print("inch shop drawings: %d features, every tolerance zone inside the millimeter drawing's"
          % ShopInchChecks())
    for kind in ("base", "upper"):
        for unit, suffix in (("mm", ""), ("in", "_in")):
            path = os.path.join(outDir, "deck_%s_plate%s.svg" % (kind, suffix))
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(BuildShopPlate(kind, unit).Svg())
            print("wrote", path)
    PanelChecks()
    for name, text in PanelDxfFiles().items():
        path = os.path.join(outDir, name)
        with open(path, "w", encoding="ascii", newline="\n") as f:
            f.write(text)
        with open(path, encoding="ascii") as f:
            web, where = CheckWebs(f.read())
        print("wrote %s: read back, least web %.2f mm, %s" % (path, web, where))
    path = os.path.join(outDir, "operator_plate.dxf")
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write(OpPlateDxf())
    with open(path, encoding="ascii") as f:
        web, where = CheckWebs(f.read())
    print("wrote %s: read back, least web %.2f mm, %s" % (path, web, where))
    print("the supply's cover to the nearest corner bracket, taken as wide as its rail: %.1f mm, %s" % CoverBracketGap())
    c = SupplyCover()
    sink = c["board"][0] + (Psu.Value("SinkFrom") + Psu.Value("SinkTo")) / 2
    print("the supply fans, frames x %.1f to %.1f: their middle stands %.1f %s the heatsink's; guards %.0f %% open"
          % (LowFanSpan() + (abs(LowFanAt()[0] - sink), "behind" if LowFanAt()[0] > sink else "in front of",
                             100 * PsuVentChecks()["open"])))
    for item in PanelOpen():
        print("OPEN, not cut yet:", item)
    for item in GantryOpen():
        print("OPEN, gantry mount:", item)
    path = os.path.join(outDir, "bom_frame.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(BomCsv())
    print("wrote", path)
    path = os.path.join(outDir, InterfaceFile)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(InterfaceMd())
    print("wrote %s: %d grommets checked against PanelGeom(), the panel DXFs and the sheets" % (path, InterfaceChecks()))
    for key, how in sorted(StorageMatch.items()):
        print("storage cross-check: %s Z matches the box's %s" % (key, how))


PsuVentSpan = LowFanSpan()         # tools/enclosure_interface.py reads it with PanelWindow(PsuVentPanel)

if __name__ == "__main__":
    Main()
