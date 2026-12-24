"""Unit tests for the operator panel button rules in rmr_bridge.py (issue #218).

Runs without a Pi, pyserial or websockets: both modules are stubbed before the import.
    python -m unittest pi-panel/test_rmr_bridge.py      (from the repo root)
"""

import asyncio
import concurrent.futures
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import types
import unittest
import unittest.mock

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


class LibraryMessages(unittest.TestCase):
    """The mask library behind the bridge (issue 564), with a real library folder and the real WebSocket handler."""

    IDS = ("20260105-001-", "20260105-002-")

    def setUp(self):
        import mask_service
        self.S = mask_service
        self.dir = tempfile.mkdtemp(prefix="rmr_bridge_library_")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.folder = os.path.join(self.dir, "library")
        os.makedirs(self.folder)
        shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(bridge.__file__)), "mask_library_settings.example.json"),
                        os.path.join(self.folder, "settings.json"))
        self.ids = [i + str(mask_service.L.DammDigit(i.replace("-", ""))) for i in self.IDS]
        self.written = []
        saved = {k: getattr(bridge, k) for k in ("library", "library_error", "presets", "presets_error", "library_pool", "loop", "cfg", "write_serial")}
        self.addCleanup(lambda: [setattr(bridge, k, v) for k, v in saved.items()])
        self.addCleanup(bridge.clients.clear)
        bridge.library = bridge.library_error = bridge.presets = bridge.presets_error = None
        bridge.write_serial = lambda cmd, source="ws", before_write=None: self.written.append(cmd)
        bridge.cfg = types.SimpleNamespace(port="none")

    def talk(self, *scripts, folder="same", serve_dir=None):
        """Start the library as main() does, connect one page per script and let them send. A script is a list of messages;
        an entry may be a function of the page, for messages that depend on an answer. Returns the pages."""
        test, talking = self, [len(scripts)]

        class Page(FakeClient):
            def __init__(self, script):
                super().__init__("192.168.1.20")
                self.script = script

            def answer(self, req):
                return next((m for m in self.sent if m.get("req") == req), None)

            async def __aiter__(self):
                for message in self.script:
                    if callable(message):
                        message = message(self)
                    yield message if isinstance(message, str) else json.dumps(dict({"_rmr": "library"}, **message))
                    if isinstance(message, dict) and message.get("req"):
                        for _ in range(1000):
                            if self.answer(message["req"]):
                                break
                            await asyncio.sleep(0.005)
                        else:
                            test.fail("no answer to %s" % str(message)[:200])
                talking[0] -= 1                                # stay until every page is through and every request is answered
                while talking[0] or bridge.library_tasks:
                    await asyncio.sleep(0.005)
                await asyncio.sleep(0.02)

        async def go():
            bridge.loop = asyncio.get_running_loop()
            with concurrent.futures.ThreadPoolExecutor(1) as pool, contextlib.redirect_stdout(io.StringIO()):
                bridge.library_pool = pool
                if folder:
                    await bridge.loop.run_in_executor(pool, bridge.setup_library, self.folder if folder == "same" else folder, serve_dir)
                pages = [Page(s) for s in scripts]
                await asyncio.gather(*(bridge.ws_handler(p) for p in pages))
                await asyncio.sleep(0.02)
            return pages
        bridge.library = bridge.library_error = bridge.presets = bridge.presets_error = None      # a restart of the bridge
        return asyncio.run(go())

    def new_mask(self, n, req, change):
        return {"op": "new_mask", "req": req, "change": change, "id": self.ids[n], "design": "d-P", "revision": 1, "polarity": "P",
                "frame_name": "example-frame", "frame_version": "2", "slot": "A%d" % (n + 1)}

    def test_without_the_option_nothing_changes(self):
        page, = self.talk([{"op": "get"}, "G28"], folder=None)
        self.assertEqual(page.sent, [{"_rmr": "status", "serial": "closed", "port": "none", "caps": ["state"]}])
        self.assertEqual(self.written, ["G28"])

    def test_a_change_reaches_every_page_once_and_survives_a_restart(self):
        a, b = self.talk([{"op": "get", "req": "1"}, self.new_mask(0, "2", 0)], [])
        self.assertEqual(a.sent[0]["caps"], ["state", "library", "presets"])
        self.assertEqual((a.answer("1")["state"]["Change"], a.answer("2")["ok"]), (0, True))
        for page in (a, b):
            states = [m for m in page.sent if m.get("op") == "state"]
            self.assertEqual([m["change"] for m in states], [1])
            self.assertEqual(states[0]["state"]["Masks"][0]["Id"], self.ids[0])
        self.assertNotIn("2", [m.get("req") for m in b.sent])          # the answer goes to the sender only
        page, = self.talk([{"op": "get", "req": "1"}])
        self.assertEqual([(m["Id"], m["Slot"]) for m in page.answer("1")["state"]["Masks"]], [(self.ids[0], "A1")])
        self.assertEqual(self.written, [])                             # nothing of all this went to the serial port

    def test_two_pages_with_the_same_old_change(self):
        a, b = self.talk([self.new_mask(0, "1", 0)], [self.new_mask(1, "1", 0)])
        answers = sorted((p.answer("1") for p in (a, b)), key=lambda m: "ok" in m)
        self.assertTrue(answers[1]["ok"])
        self.assertTrue(answers[0]["stale"])
        self.assertEqual(answers[0]["state"]["Change"], 1)

    def test_too_large(self):
        with unittest.mock.patch.object(bridge, "LIBRARY_MAX_CHARS", 1000):
            with unittest.mock.patch.object(bridge.json, "loads", side_effect=json.loads) as loads:
                page, = self.talk([{"op": "add_design", "files": {"Dxf": "x" * 2000}}, {"op": "get", "req": "2"}])
        self.assertEqual(len([c for c in loads.call_args_list if "Dxf" in str(c)]), 0)     # reading it would hold up M112
        errors = [m for m in page.sent if "too large" in m.get("error", "")]
        self.assertEqual([(m["op"], m["req"]) for m in errors], [(None, None)])
        self.assertTrue(page.answer("2")["ok"])
        self.assertLess(bridge.LIBRARY_MAX_CHARS * 1.4, bridge.WS_MAX_BYTES)  # so that an error can be sent at all

    def test_too_large_presets(self):
        with unittest.mock.patch.object(bridge, "LIBRARY_MAX_CHARS", 1000):
            page, = self.talk([{"_rmr": "presets", "op": "save", "preset": "x" * 2000}])
        self.assertEqual([(m["_rmr"], "too large" in m["error"]) for m in page.sent if "error" in m], [("presets", True)])

    def test_dump_is_json(self):
        for message in ({"_rmr": "library", "ok": True}, {"_rmr": "library", "state": {}}, {"op": "a", "state": {
                "Change": 3, "Masks": [{"Id": "1", "Slot": None}, {}], "Slots": [], "Blocked": "\"x\" \u0142", "Relearn": {"Done": [1]}}}):
            self.assertEqual(json.loads(bridge._dump(message)), message)

    def test_a_folder_name_that_the_console_cannot_show(self):
        console = io.TextIOWrapper(io.BytesIO(), "cp1252")
        with contextlib.redirect_stdout(console):
            bridge.setup_library(os.path.join(self.dir, "\u0142"), None)
        self.assertIn("does not exist", bridge.library_error)

    def test_too_many_at_once(self):
        gate = threading.Event()
        self.addCleanup(gate.set)

        def begin(page):
            handle = bridge.library.Handle
            bridge.library = types.SimpleNamespace(Handle=lambda m: gate.wait(10) and handle(m))
            return "G28"

        def end(page):
            gate.set()
            return "G28"
        with unittest.mock.patch.object(bridge, "LIBRARY_MAX_WAITING", 3):
            page, = self.talk([begin] + [{"op": "get", "n": n} for n in range(8)] + [end])
        answers = [m for m in page.sent if m.get("op") == "get"]
        self.assertEqual((len(answers), sum("busy" in m.get("error", "") for m in answers)), (8, 5))

    def test_a_slow_disk_holds_up_nothing_else(self):
        gate = threading.Event()

        def slow(m):
            gate.wait(10)
            return {"_rmr": "library", "op": "get", "req": None, "ok": True}

        def begin(page):
            bridge.library = types.SimpleNamespace(Handle=slow)
            return {"op": "get"}

        def stop(page):
            self.assertEqual([m for m in page.sent if m.get("op") == "get"], [])
            gate.set()
            return "M112"
        self.addCleanup(gate.set)
        page, = self.talk([begin, "G1 X1", stop])
        self.assertEqual(self.written, ["G1 X1", "M112"])
        self.assertEqual(len([m for m in page.sent if m.get("op") == "get"]), 1)

    def test_a_broken_library_does_not_stop_the_bridge(self):
        self.talk([self.new_mask(0, "1", 0)])
        path = os.path.join(self.folder, "library.json")
        with open(path, "w") as f:
            f.write("{")
        page, = self.talk([{"op": "get", "req": "1"}, "G28"])
        self.assertEqual(page.sent[0]["caps"], ["state", "presets"])
        self.assertIn("damaged", page.sent[0]["library_error"])
        self.assertIn("damaged", page.answer("1")["error"])
        self.assertEqual(self.written, ["G28"])
        with open(path) as f:
            self.assertEqual(f.read(), "{")

    def test_not_where_the_bridge_serves_files(self):
        page, = self.talk([], serve_dir=self.dir)
        self.assertIn("over HTTP", page.sent[0]["library_error"])
        self.assertEqual(os.listdir(self.folder), ["settings.json"])

    def test_nonsense_never_reaches_marlin(self):
        page, = self.talk(["{" * 100000, '{"_rmr":"library"}', '{"_rmr":"library","op":[1],"req":{}}', "[" * 9])
        self.assertEqual(self.written, ["[" * 9])                      # only a line that starts with { is ours
        self.assertEqual([("error" in m, m["req"]) for m in page.sent[1:]], [(True, None)] * 2)

    # ---- the device presets (issue 566)
    def save(self, name, revision, req, change):
        return {"_rmr": "presets", "op": "save", "req": req, "change": change, "preset": {
            "format": "rmr-device-preset", "formatVersion": 1, "name": name, "revision": revision, "targetLayers": 5}}

    def test_a_preset_reaches_every_page_once_and_survives_a_restart(self):
        a, b = self.talk([self.save("Example A", 1, "1", 0)], [])
        self.assertTrue(a.answer("1")["ok"])
        for page in (a, b):
            states = [m for m in page.sent if m.get("op") == "state"]
            self.assertEqual([(m["_rmr"], m["change"]) for m in states], [("presets", 1)])
            self.assertEqual(states[0]["state"]["Presets"][0]["Name"], "Example A")
        self.assertNotIn("1", [m.get("req") for m in b.sent])
        page, = self.talk([{"_rmr": "presets", "op": "get", "req": "1"}, {"_rmr": "presets", "op": "revision", "req": "2",
                                                                         "name": "Example A", "revision": 1}])
        self.assertEqual([(p["Name"], p["Revision"]) for p in page.answer("1")["state"]["Presets"]], [("Example A", 1)])
        self.assertEqual(page.answer("2")["revision"]["Preset"]["targetLayers"], 5)
        self.assertEqual(self.written, [])

    def test_two_pages_save_with_the_same_old_change(self):
        a, b = self.talk([self.save("Example A", 1, "1", 0)], [self.save("Example B", 1, "1", 0)])
        answers = sorted((p.answer("1") for p in (a, b)), key=lambda m: "ok" in m)
        self.assertTrue(answers[1]["ok"])
        self.assertTrue(answers[0]["stale"])
        self.assertEqual([p["Name"] for p in answers[0]["state"]["Presets"]], ["Example A"])

    def test_masks_and_presets_do_not_need_each_other(self):
        ask = [{"op": "get", "req": "1"}, {"_rmr": "presets", "op": "get", "req": "2"}, "G28"]
        self.talk([self.new_mask(0, "1", 0), self.save("Example A", 1, "2", 0)])
        for name, works, broken in (("presets.json", "library", "presets"), ("library.json", "presets", "library"),
                                    ("settings.json", "presets", "library")):
            path = os.path.join(self.folder, name)
            with open(path, "rb") as f:
                good = f.read()
            with open(path, "w") as f:
                f.write("{")
            self.written.clear()
            page, = self.talk(ask)
            answers = {"library": page.answer("1"), "presets": page.answer("2")}
            self.assertEqual(page.sent[0]["caps"], ["state", works], name)
            self.assertTrue(page.sent[0][broken + "_error"])
            self.assertNotIn(works + "_error", page.sent[0])
            self.assertTrue(answers[works]["ok"], name)
            self.assertIn("not available", answers[broken]["error"])
            self.assertEqual(answers[broken]["_rmr"], broken)
            self.assertEqual(self.written, ["G28"])
            with open(path, "wb") as f:
                f.write(good)

    def test_without_the_option_no_presets_either(self):
        page, = self.talk([{"_rmr": "presets", "op": "get"}, "G28"], folder=None)
        self.assertEqual(page.sent, [{"_rmr": "status", "serial": "closed", "port": "none", "caps": ["state"]}])
        self.assertEqual(self.written, ["G28"])

    def test_page_hears_what_the_machine_lacks(self):
        def connected(page):
            bridge.library_pool.submit(bridge.library.SetReady, "camera").result(10)
            return {"op": "get", "req": "1"}
        page, = self.talk([connected])
        self.assertEqual([m["state"]["Lacks"]["Read"] for m in page.sent if m.get("op") == "state"], [["The storage tower is not connected."]])
        self.assertEqual(len(page.answer("1")["state"]["Lacks"]["Run"]), 2)


if __name__ == "__main__":
    unittest.main()
