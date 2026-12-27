# Sending to the real bridge, pi-panel/rmr_bridge.py, as its own process on this PC (issue 633). It has no serial port: it runs
# with a port name that does not exist, and the test fails if anything was meant for the machine. Skipped without the bridge's
# packages: pip install -r pi-panel/requirements.txt, in the Python that runs this test. It takes a minute, because one
# question stays open for longer than the bridge keeps a silent client.
#   python -m unittest test_bridge       from this folder

import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import unittest

from helpers import L, M, W
import pi_link
import test_pi
from pi_server import Repo, WaitFor

Missing = [name for name in ("websockets", "serial") if importlib.util.find_spec(name) is None]
OpenSeconds = 45                                          # the bridge pings every 20 s and drops a silent client 20 s later


class Bridge:
    """The process, and a second client that hears all that a page would hear."""

    def __init__(self, folder):
        os.makedirs(folder)
        shutil.copyfile(os.path.join(Repo, "pi-panel", "mask_library_settings.example.json"), os.path.join(folder, "settings.json"))
        with socket.create_server(("127.0.0.1", 0)) as s:
            port = s.getsockname()[1]
        self.Folder, self.Address, self.Clients, self.Bad, self.Heard = folder, "127.0.0.1:%d" % port, [], [], []
        self.Process = subprocess.Popen([sys.executable, os.path.join(Repo, "pi-panel", "rmr_bridge.py"), "--port", "no-such-port", "--ws-host",
                                         "127.0.0.1", "--ws-port", str(port), "--library-dir", folder], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.Ear = None
        WaitFor(self._Listen, 30)

    def _Listen(self):
        try:
            self.Ear = pi_link.Link(self.Address)
        except pi_link.LinkError:
            return False
        threading.Thread(target=self._Hear, daemon=True).start()
        return True

    def _Hear(self):
        try:
            while True:
                self.Heard.append(self.Ear._NextText(time.monotonic() + 600))
        except (pi_link.LinkError, TimeoutError, OSError):
            pass

    def ForTheMachine(self):
        """What the bridge wrote, or tried to write, to the serial port. It tells every client about each such text."""
        return [t for t in self.Heard if '"tx"' in t[:20] or "serial not open" in t]

    def Data(self):
        with open(os.path.join(self.Folder, "library.json"), encoding="utf-8") as f:
            return json.load(f)

    def Stop(self):
        self.Ear.Close()
        self.Process.terminate()
        self.Process.wait(10)


@unittest.skipIf(Missing, "the real bridge needs the Python packages %s: pip install -r pi-panel/requirements.txt" % " and ".join(
    {"serial": "pyserial"}.get(m, m) for m in Missing))
class RealBridge(test_pi.PiCase):
    def setUp(self):
        super().setUp()
        self.Server.Stop()
        self.Server = Bridge(os.path.join(self.Dir, "bridge"))
        self.addCleanup(self.Server.Stop)

    def test_example_set_with_a_question_that_stays_open(self):
        class Slow(test_pi.Script):
            def _Next(self, key, question):
                if key == "send":
                    time.sleep(OpenSeconds)
                return super()._Next(key, question)
        p, n = W.Write(os.path.join(self.Dir, "P.dxf"), W.Example(-1)), W.Write(os.path.join(self.Dir, "N.dxf"), W.Example(1))
        ui, pi = Slow(("confirm", "yes"), *self.Ids(2), ("send", "all")), self.Pi()
        self.assertTrue(pi.Start(ui))
        M.Generate(ui, self.Library, self.Frame, [p], [n], "demo", pi)
        self.assertTrue(M.SendToPi(ui, self.Library, pi)[1])
        self.Same(designs=2, masks=2)
        self.assertIn("has everything", self.Send()[0].Text())
        WaitFor(lambda: any('"op": "state"' in t for t in self.Server.Heard))
        self.assertEqual(self.Server.ForTheMachine(), [])

    def test_a_large_drawing_and_a_question_of_the_pi(self):
        other = self.Pc()
        outlines = [[[float(k % 700), float(k // 700), 0.0] for k in range(60000)]]
        self.Make("first-P", library=other, Outlines=outlines)
        start = time.monotonic()
        self.assertTrue(self.Send(test_pi.Send, library=other)[1])
        self.assertLess(time.monotonic() - start, 20)
        self.Make("demo-P", number=2, Outlines=outlines)
        self.assertTrue(self.Send(test_pi.Send, ("piasks", "send"))[1])
        self.Same(designs=2, masks=2)
        self.assertEqual(self.Server.ForTheMachine(), [])

    def test_this_test_would_notice(self):
        """Any other text does go to the machine's side: the reason why pi_link sends nothing else."""
        with pi_link.Link(self.Server.Address) as link:
            link._Frame(pi_link.Text, b"M115")
            WaitFor(lambda: len(self.Server.ForTheMachine()) >= 2)


if __name__ == "__main__":
    unittest.main()
