"""Unit tests for the operator panel button rules in rmr_bridge.py (issue #218).

Runs without a Pi, pyserial or websockets: both modules are stubbed before the import.
    python -m unittest pi-panel/test_rmr_bridge.py      (from the repo root)
"""

import asyncio
import json
import os
import sys
import types
import unittest

for _name in ("serial", "websockets"):
    if _name not in sys.modules:
        sys.modules[_name] = types.ModuleType(_name)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import rmr_bridge as bridge  # noqa: E402


class FakeClient:
    def __init__(self, addr):
        self.remote_address = (addr, 50000)
        self.sent = []

    async def send(self, msg):
        self.sent.append(json.loads(msg))


class ButtonSpec(unittest.TestCase):
    def test_cmd_only(self):
        self.assertEqual(bridge.button_spec({"pin": 22, "cmd": "G28"}), ("G28", None))

    def test_action_only(self):
        self.assertEqual(bridge.button_spec({"pin": 16, "action": "start"}), (None, "start"))

    def test_cmd_and_action(self):
        self.assertEqual(bridge.button_spec({"pin": 25, "cmd": "M410", "action": "stop"}), ("M410", "stop"))

    def test_neither_is_refused(self):
        with self.assertRaises(ValueError):
            bridge.button_spec({"pin": 16})

    def test_unknown_action_is_refused(self):
        with self.assertRaises(ValueError):
            bridge.button_spec({"pin": 16, "action": "pause"})


class Loopback(unittest.TestCase):
    def test_addresses(self):
        for addr, want in (("127.0.0.1", True), ("::1", True), ("::ffff:127.0.0.1", True),
                           ("192.168.1.20", False), ("10.20.30.4", False), ("fe80::1%eth0", False),
                           ("?", False), ("", False)):
            self.assertEqual(bridge.is_loopback(FakeClient(addr)), want, addr)

    def test_no_remote_address(self):
        self.assertFalse(bridge.is_loopback(object()))


class Targets(unittest.TestCase):
    def setUp(self):
        self.panel = FakeClient("127.0.0.1")
        self.phone = FakeClient("192.168.1.20")

    def test_stop_goes_to_everyone(self):
        actors, err = bridge.button_targets("stop", [self.panel, self.phone])
        self.assertEqual(set(actors), {self.panel, self.phone})
        self.assertIsNone(err)

    def test_start_goes_to_the_panel_only(self):
        actors, err = bridge.button_targets("start", [self.panel, self.phone])
        self.assertEqual(actors, [self.panel])
        self.assertIsNone(err)

    def test_start_without_a_panel_page_is_refused(self):
        actors, err = bridge.button_targets("start", [self.phone])
        self.assertEqual(actors, [])
        self.assertIn("no panel page", err)

    def test_start_with_two_panel_pages_is_refused(self):
        actors, err = bridge.button_targets("start", [self.panel, FakeClient("::1"), self.phone])
        self.assertEqual(actors, [])
        self.assertIn("2 pages", err)

    def test_no_action(self):
        self.assertEqual(bridge.button_targets(None, [self.panel]), ([], None))

    def test_start_refused_while_another_page_is_busy(self):
        actors, err = bridge.button_targets("start", [self.panel, self.phone], lambda ws: ws is self.phone)
        self.assertEqual(actors, [])
        self.assertIn("another screen (192.168.1.20)", err)

    def test_busy_panel_itself_still_gets_start(self):
        # its own hold is the panel page's to resume
        actors, err = bridge.button_targets("start", [self.panel, self.phone], lambda ws: ws is self.panel)
        self.assertEqual(actors, [self.panel])
        self.assertIsNone(err)

    def test_stop_ignores_busy(self):
        actors, _ = bridge.button_targets("stop", [self.panel, self.phone], lambda ws: True)
        self.assertEqual(set(actors), {self.panel, self.phone})


class ClientMessages(unittest.TestCase):
    def tearDown(self):
        bridge.client_busy.clear()

    def test_state_is_recorded_and_not_gcode(self):
        ws = FakeClient("192.168.1.20")
        self.assertTrue(bridge.note_client_message(ws, '{"_rmr":"state","busy":true}'))
        self.assertTrue(bridge.client_busy[ws])
        self.assertTrue(bridge.note_client_message(ws, '{"_rmr":"state","busy":false}'))
        self.assertFalse(bridge.client_busy[ws])

    def test_other_brace_lines_never_reach_marlin(self):
        ws = FakeClient("192.168.1.20")
        self.assertTrue(bridge.note_client_message(ws, '{not json'))
        self.assertTrue(bridge.note_client_message(ws, '{"_rmr":"other"}'))
        self.assertNotIn(ws, bridge.client_busy)

    def test_gcode_passes(self):
        for line in ("G28", "M118 RMR:HOMED_ALL", "  M410"):
            self.assertFalse(bridge.note_client_message(FakeClient("::1"), line))


class WriteOrder(unittest.TestCase):
    """A button's pages hear of it after the command's echo and before its bytes leave."""

    def test_echo_dispatch_write(self):
        order = []

        class FakeSerial:
            is_open = True

            def write(self, data):
                order.append("write " + data.decode().strip())

        saved = (bridge.ser, bridge.schedule_broadcast)
        bridge.ser = FakeSerial()
        bridge.schedule_broadcast = lambda msg: order.append("broadcast " + json.loads(msg)["_rmr"])
        try:
            bridge.write_serial("M410", source="button:stop", before_write=lambda: order.append("dispatch"))
        finally:
            bridge.ser, bridge.schedule_broadcast = saved
        self.assertEqual(order, ["broadcast tx", "dispatch", "write M410"])


class Dispatch(unittest.TestCase):
    def run_dispatch(self, conns, name, cmd, action):
        async def go():
            bridge.clients.clear()
            bridge.clients.update(conns)
            bridge._dispatch_button(name, cmd, action)
            for _ in range(3):
                await asyncio.sleep(0)
        try:
            asyncio.run(go())
        finally:
            bridge.clients.clear()

    def test_start_asks_the_panel_and_informs_the_rest(self):
        panel, phone = FakeClient("127.0.0.1"), FakeClient("192.168.1.20")
        self.run_dispatch([panel, phone], "start", None, "start")
        self.assertEqual(panel.sent, [{"_rmr": "button", "name": "start", "cmd": None, "action": "start"}])
        self.assertEqual(phone.sent, [{"_rmr": "button", "name": "start", "cmd": None}])

    def test_refused_start_reports_to_everyone(self):
        phone = FakeClient("192.168.1.20")
        self.run_dispatch([phone], "start", None, "start")
        self.assertEqual(phone.sent[0], {"_rmr": "button", "name": "start", "cmd": None})
        self.assertEqual(phone.sent[1]["_rmr"], "error")
        self.assertNotIn("action", phone.sent[0])

    def test_stop_asks_everyone(self):
        panel, phone = FakeClient("127.0.0.1"), FakeClient("192.168.1.20")
        self.run_dispatch([panel, phone], "stop", "M410", "stop")
        for c in (panel, phone):
            self.assertEqual(c.sent, [{"_rmr": "button", "name": "stop", "cmd": "M410", "action": "stop"}])

    def test_plain_button_is_unchanged(self):
        panel = FakeClient("127.0.0.1")
        self.run_dispatch([panel], "home_all", "G28", None)
        self.assertEqual(panel.sent, [{"_rmr": "button", "name": "home_all", "cmd": "G28"}])



class ZCrashTower(unittest.TestCase):
    """The Z crash input (#447): the tower latches red on the trip and clears on Z homed."""

    TRIP = "echo:Z CRASH STOP -- motion halted; re-home (G28) required"
    LOCKED = "echo:Move refused: re-home (G28) after Z crash stop"
    OPEN = "echo:Move refused: Z crash input open (lift Z, check the float switch)"
    G28_REFUSED = ("echo:Home refused: Z crash switch open (lift the head off the obstruction, "
                   "check the float switch, then G28)")

    def setUp(self):
        bridge._z_crash = False
        bridge._motor_lost = False
        bridge._estop = False
        bridge._error_until = 0.0
        bridge._serial_open = True
        bridge._last_tx_ts = 0.0

    def test_trip_latches_red_with_buzzer(self):
        bridge.note_serial_line(self.TRIP)
        self.assertTrue(bridge._z_crash)
        self.assertEqual(bridge._tower_state(), ("red", True))

    def test_lock_refusal_sets_the_latch(self):
        bridge.note_serial_line(self.LOCKED)
        self.assertTrue(bridge._z_crash)

    def test_report_with_z_unhomed_keeps_it(self):
        bridge.note_serial_line(self.TRIP)
        bridge.note_serial_line("echo:RMR_HOMEBITS: homed=XY--B-- trusted=XY--B-- idle=XY-----")
        self.assertTrue(bridge._z_crash)

    def test_report_with_z_homed_clears_it(self):
        bridge.note_serial_line(self.TRIP)
        bridge.note_serial_line("echo:RMR_HOMEBITS: homed=XYZ-B-- trusted=XYZ-B-- idle=XY-----")
        self.assertFalse(bridge._z_crash)
        self.assertEqual(bridge._tower_state(), ("green", False))

    def test_six_character_report_works_too(self):
        bridge.note_serial_line(self.TRIP)
        bridge.note_serial_line("echo:RMR_HOMEBITS: homed=XYZAB- trusted=XYZAB- idle=XY----")
        self.assertFalse(bridge._z_crash)

    def test_boot_clears_it(self):
        bridge.note_serial_line(self.TRIP)
        bridge.note_serial_line("start")
        self.assertFalse(bridge._z_crash)

    def test_g28_without_z_after_a_trip_latches(self):
        bridge.note_serial_line("echo:Home refused: Z crash stop (home Z first: G28 or G28 Z)")
        self.assertTrue(bridge._z_crash)

    def test_open_input_refusals_alarm_without_latching(self):
        for line in (self.OPEN, self.G28_REFUSED):
            bridge._error_until = 0.0
            bridge.note_serial_line(line)
            self.assertFalse(bridge._z_crash)
            self.assertEqual(bridge._tower_state(), ("red", True))

    def test_motor_power_lines_are_unchanged(self):
        bridge.note_serial_line("echo:MOTOR POWER LOST — motion halted; re-home (G28) required")
        self.assertTrue(bridge._motor_lost)
        self.assertFalse(bridge._z_crash)

    def test_no_motor_power_since_boot_latches_until_restored(self):
        line = "echo:Motor power not seen on pin 43: moves, G28, spins and the UV lamp are refused until it is"
        for clear in ("echo:Motor power restored \u2014 re-home (G28) before moving", "start"):
            bridge.note_serial_line(line)
            self.assertEqual(bridge._tower_state(), ("red", True))
            bridge.note_serial_line(clear)
            self.assertFalse(bridge._motor_lost)
            self.assertEqual(bridge._tower_state(), ("green", False))

    def test_homebits_parser(self):
        self.assertIsNone(bridge._homebits_z_homed("X:0.00 Y:0.00 Z:0.00"))
        self.assertTrue(bridge._homebits_z_homed("echo:RMR_HOMEBITS: homed=--Z---- trusted=------- idle=-------"))
        self.assertFalse(bridge._homebits_z_homed("echo:RMR_HOMEBITS: homed=------- trusted=------- idle=-------"))


if __name__ == "__main__":
    unittest.main()
