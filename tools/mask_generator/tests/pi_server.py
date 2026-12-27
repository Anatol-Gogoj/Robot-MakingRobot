# A stand-in for the bridge on the Pi (issue 633), for the tests: a small WebSocket server from the standard library with the
# real MaskService behind it. It speaks as rmr_bridge.py does, and it can break the connection at a chosen place.

import base64
import hashlib
import json
import os
import shutil
import socket
import struct
import sys
import threading
import time

Repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.append(os.path.join(Repo, "pi-panel"))
import mask_service as S

Key = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
Places = ("while it reads", "before it saves", "before it answers", "in the answer")


class Cut(Exception):
    """The connection ends here."""


class PiServer:
    def __init__(self, folder):
        os.makedirs(folder)
        shutil.copyfile(os.path.join(Repo, "pi-panel", "mask_library_settings.example.json"), os.path.join(folder, "settings.json"))
        self.Folder, self.Clients, self.Lock = folder, [], threading.RLock()
        self.Texts, self.Pongs, self.Bad = [], [], []       # everything that arrived; Bad: what a bridge must never get
        self.Break = None                                   # (op, which one of its kind, place): break the connection there, once
        self.Seen = {}
        self.Before = None                                  # called with each message before it is handled; may return the answer
        self.Noise = False
        self.Greeting = {"_rmr": "status", "serial": "closed", "port": "none", "caps": ["state", "library", "presets"]}
        self.Restart()
        self.Socket = socket.create_server(("127.0.0.1", 0))
        self.Address = "127.0.0.1:%d" % self.Socket.getsockname()[1]
        threading.Thread(target=self._Accept, daemon=True).start()

    def Restart(self):
        """As after a new start of the bridge."""
        self.Service = S.MaskService(self.Folder, None, self._Changed)

    def Exchange(self):
        """Another Pi at the same address, with an empty library."""
        for name in set(os.listdir(self.Folder)) - {"settings.json"}:
            path = os.path.join(self.Folder, name)
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
        self.Restart()

    def Stop(self):
        self.Socket.close()
        for c in list(self.Clients):
            c.close()

    def Do(self, op, **fields):
        """A request from somebody else, a page or another PC."""
        with self.Lock:
            return self.Service.Handle(dict({"_rmr": "library", "op": op, "change": self.Service.Library.Data["Change"]}, **fields))

    def Data(self):
        with open(os.path.join(self.Folder, "library.json"), encoding="utf-8") as f:
            return json.load(f)

    # ---- the wire
    @staticmethod
    def Frame(op, data, final=True):
        n = len(data)
        head = bytes([(0x80 if final else 0) | op])
        return head + (bytes([n]) if n < 126 else struct.pack("!BH", 126, n) if n < 65536 else struct.pack("!BQ", 127, n)) + data

    def Put(self, c, message):
        text = message if isinstance(message, str) else json.dumps(message)
        data = text.encode()
        if not self.Noise:
            return c.sendall(self.Frame(1, data))
        k = len(data) // 3
        c.sendall(self.Frame(1, b"echo:busy: processing") + self.Frame(1, b'{"_rmr": "tx", "cmd": "M105", "source": "ws"}') + self.Frame(1, b"{odd")
                  + self.Frame(1, b'{"_rmr": "status", "serial": "closed", "port": "none"}') + self.Frame(1, data[:k], False)
                  + self.Frame(9, b"are you there") + self.Frame(0, data[k:2 * k], False) + self.Frame(10, b"") + self.Frame(0, data[2 * k:]))

    def _Changed(self, state):
        for c in list(self.Clients):
            try:
                c.sendall(self.Frame(1, json.dumps({"_rmr": "library", "op": "state", "change": state["Change"], "state": state}).encode()))
            except OSError:
                pass

    def _Accept(self):
        while True:
            try:
                c, _ = self.Socket.accept()
            except OSError:
                return
            threading.Thread(target=self._Talk, args=(c,), daemon=True).start()

    def _Talk(self, c):
        def Take(n):
            out = b""
            while len(out) < n:
                more = c.recv(n - len(out))
                if not more:
                    raise Cut()
                out += more
            return out
        try:
            head = b""
            while not head.endswith(b"\r\n\r\n"):
                head += Take(1)
            fields = dict(line.split(": ", 1) for line in head.decode().split("\r\n")[1:] if line)
            accept = base64.b64encode(hashlib.sha1((fields["Sec-WebSocket-Key"] + Key).encode()).digest()).decode()
            c.sendall(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: %s\r\n\r\n"
                       % accept).encode())
            self.Clients.append(c)
            c.sendall(self.Frame(1, b"echo:a serial line before the greeting") + self.Frame(1, b'{"_rmr": "status", "serial": "closed"}'))
            if self.Greeting is not None:
                self.Put(c, self.Greeting)
            while True:
                first, n = Take(2)
                op, masked, n = first & 15, n & 128, n & 127
                n = struct.unpack("!H", Take(2))[0] if n == 126 else struct.unpack("!Q", Take(8))[0] if n == 127 else n
                if self.Break and self.Break[2] == Places[0] and op == 1:
                    mask, data = Take(4), Take(min(n, 100))
                    if self._Breaks("get" if n < 300 else "add", Places[0]):
                        raise Cut()
                    data += Take(n - len(data))
                else:
                    mask, data = Take(4), Take(n)
                long = (mask * (n // 4 + 1))[:n]
                data = (int.from_bytes(data, "little") ^ int.from_bytes(long, "little")).to_bytes(n, "little")
                if not masked or first & 0x70:
                    self.Bad.append("a frame that is not masked")
                if op == 8:
                    raise Cut()
                if op == 10:
                    self.Pongs.append(data)
                elif op != 9:
                    self._Handle(c, data.decode())
        except (Cut, OSError):
            pass
        finally:
            if c in self.Clients:
                self.Clients.remove(c)
            c.close()

    def _Breaks(self, op, place):
        if not self.Break or self.Break[2] != place or not op.startswith(self.Break[0].split("_")[0]):
            return False
        if place != Places[0] and op != self.Break[0]:
            return False
        self.Seen[op] = self.Seen.get(op, 0) + 1
        if self.Seen[op] < self.Break[1]:
            return False
        self.Break, self.Seen = None, {}
        return True

    def _Handle(self, c, text):
        self.Texts.append(text)
        try:
            m = json.loads(text)
        except ValueError:
            m = None
        if not text.startswith("{") or not isinstance(m, dict) or m.get("_rmr") != "library":
            return self.Bad.append(text[:200])
        op = m["op"]
        if self._Breaks(op, Places[1]):
            raise Cut()
        answer = self.Before(m) if self.Before else None
        if answer is None:
            with self.Lock:
                answer = self.Service.Handle(m)
        answer.update(op=op, req=m.get("req"), _rmr="library")
        if self._Breaks(op, Places[2]):
            raise Cut()
        if self._Breaks(op, Places[3]):
            data = json.dumps(answer).encode()
            c.sendall(self.Frame(1, data)[:len(data) // 2])
            raise Cut()
        self.Put(c, answer)


def WaitFor(check, seconds=10):
    end = time.time() + seconds
    while not check():
        if time.time() > end:
            raise AssertionError("this did not happen in time")
        time.sleep(0.01)
