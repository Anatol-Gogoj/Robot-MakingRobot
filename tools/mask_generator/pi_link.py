# The connection to the bridge on the Pi (issue 633): a small WebSocket client, because FreeCAD's Python has none. Standard
# library only.
#
# The bridge writes every text that is not a JSON object to the machine as G-code. So Link.Send is the only way out of here:
# it takes a dict, marks it as a message for the mask library, and refuses any other request. Nothing else touches the socket.

import base64
import hashlib
import json
import os
import re
import socket
import struct
import threading
import time

DefaultPort = 8765
ConnectSeconds, GreetingSeconds, SendSeconds, AnswerSeconds = 8, 10, 60, 60
MaxMessage = 4 * 1024 * 1024                              # characters of one message that the bridge still reads
MaxReceived = 1024 * 1024 * 1024                          # against nonsense only: the full state holds every drawing
Requests = ("get", "add_design", "add_mask")              # all that this tool may ask of the bridge
AcceptKey = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"        # RFC 6455, section 1.3
Text, Closing, Ping, Pong = 1, 8, 9, 10                   # frame types, RFC 6455, section 5.2


class LinkError(RuntimeError):
    """The Pi cannot be reached or does not answer; the text says why, as one clause for the operator."""


class NoLibrary(LinkError):
    """The bridge answers, but it keeps no mask library."""


# ---------------------------------------------------------------- the address
def ParseAddress(text):
    """(address as "host:port", "") or ("", what is wrong)."""
    t = str(text).strip()
    m = re.fullmatch(r"(?:ws://)?([A-Za-z0-9._-]+|\[[0-9A-Fa-f:.]+(?:%[A-Za-z0-9._-]+)?\])(?::([0-9]{1,5}))?/?", t, re.I)
    if not m or not 0 < int(m.group(2) or DefaultPort) < 65536:
        return "", "An address is the name or the number of the Pi in the network, with :port behind it if the port is not %d." % DefaultPort
    return "%s:%d" % (m.group(1), int(m.group(2) or DefaultPort)), ""


# ---------------------------------------------------------------- closing the window ends every connection
Stopped = threading.Event()
Links = []


def StopAll():
    """End every connection and let no new one start. For a window that closes, from its own thread."""
    Stopped.set()
    for link in list(Links):
        link.Cut()


# ---------------------------------------------------------------- one connection
def LibraryText(message):
    """The one form in which anything leaves for the bridge."""
    if not isinstance(message, dict) or message.get("op") not in Requests:
        raise ValueError("This is no message for the mask library.")
    return json.dumps(dict(message, _rmr="library"), allow_nan=False)


class Link:
    """A connection to the bridge, open and greeted. It answers pings only while it waits for an answer, and the bridge drops
    a silent client: so close it before a question to the operator."""

    def __init__(self, address):
        self.Address, self.Buffer, self.Count, self.Socket = address, bytearray(), 0, None
        host, port = address.rsplit(":", 1)
        if Stopped.is_set():
            raise LinkError("the tool is closing")
        try:
            self.Socket = socket.create_connection((host.strip("[]"), int(port)), ConnectSeconds)
        except socket.gaierror:
            raise LinkError("this PC finds nothing in the network with the name %s" % host)
        except ConnectionRefusedError:
            raise LinkError("the machine at %s is there, but no bridge runs on it" % address)
        except (OSError, UnicodeError) as e:
            raise LinkError("no connection to %s (%s)" % (address, getattr(e, "strerror", None) or e))
        Links.append(self)
        try:
            if Stopped.is_set():                           # closed while it connected
                raise LinkError("the tool is closing")
            self.Socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self._Shake()
            self._Greet()
        except BaseException:
            self.Close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.Close()

    # ---- opening
    def _Shake(self):
        """The handshake of RFC 6455, section 4.1. No extension is offered, so nothing comes compressed."""
        key, end = base64.b64encode(os.urandom(16)).decode(), time.monotonic() + GreetingSeconds
        self._Out(("GET / HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
                   "Sec-WebSocket-Version: 13\r\n\r\n" % (self.Address, key)).encode("ascii"), GreetingSeconds)
        other = LinkError("the program at %s is not the machine's bridge" % self.Address)
        try:
            while b"\r\n\r\n" not in self.Buffer:
                if len(self.Buffer) > 65536:
                    raise other
                self._Fill(end)
        except (LinkError, TimeoutError):
            raise other
        head, _, rest = bytes(self.Buffer).partition(b"\r\n\r\n")
        self.Buffer = bytearray(rest)
        lines = head.decode("latin-1").split("\r\n")
        fields = {k.strip().lower(): v.strip() for k, _, v in (line.partition(":") for line in lines[1:])}
        accept = base64.b64encode(hashlib.sha1((key + AcceptKey).encode()).digest()).decode()
        if (not re.match(r"HTTP/1\.1 101(\s|$)", lines[0]) or fields.get("upgrade", "").lower() != "websocket"
                or "upgrade" not in fields.get("connection", "").lower() or fields.get("sec-websocket-accept") != accept
                or fields.get("sec-websocket-extensions") or fields.get("sec-websocket-protocol")):
            raise other

    def _Greet(self):
        """Wait for the bridge's greeting. Serial lines and other status messages can come before it."""
        end = time.monotonic() + GreetingSeconds
        while True:
            try:
                m = self._Message(end)
            except TimeoutError:
                raise LinkError("the program at %s does not greet as the machine's bridge does" % self.Address)
            if m.get("_rmr") == "status" and isinstance(m.get("caps"), list):
                if "library" not in m["caps"]:
                    raise NoLibrary("the bridge runs, but without a mask library%s" % (
                        ": %s" % m["library_error"] if m.get("library_error") else ""))
                return

    # ---- asking
    def Send(self, message):
        """The only function that sends a text."""
        text = LibraryText(message)
        if len(text) > MaxMessage:
            raise ValueError("The message is larger than the bridge reads.")
        self._Frame(Text, text.encode("ascii"))

    def Request(self, op, **fields):
        """Send one request and return its answer. Everything else that comes meanwhile is left out."""
        self.Count += 1
        req = "mask-generator-%d-%s" % (self.Count, os.urandom(4).hex())
        self.Send(dict(fields, op=op, req=req))
        end = time.monotonic() + AnswerSeconds
        while True:
            try:
                m = self._Message(end)
            except TimeoutError:
                raise LinkError("the Pi gave no answer within %d seconds" % AnswerSeconds)
            if m.get("_rmr") == "library" and m.get("req") == req:
                return m

    # ---- frames, RFC 6455, section 5
    def _Frame(self, kind, data):
        """Send one masked frame."""
        head = bytes([0x80 | kind])
        if len(data) < 126:
            head += bytes([0x80 | len(data)])
        elif len(data) < 65536:
            head += struct.pack("!BH", 0x80 | 126, len(data))
        else:
            head += struct.pack("!BQ", 0x80 | 127, len(data))
        mask = os.urandom(4)
        long = (mask * (len(data) // 4 + 1))[:len(data)]
        body = (int.from_bytes(data, "little") ^ int.from_bytes(long, "little")).to_bytes(len(data), "little")
        self._Out(head + mask + body, SendSeconds)

    def _Message(self, end):
        """The next JSON object, or {} for any other text. Raises TimeoutError at the time end."""
        text = self._NextText(end)
        if not text.lstrip().startswith("{"):
            return {}                                      # a line from the serial port
        try:
            m = json.loads(text)
        except (ValueError, RecursionError):
            return {}
        return m if isinstance(m, dict) else {}

    def _NextText(self, end):
        parts, size, kind = [], 0, None
        while True:
            head = self._Take(2, end)
            final, op, n = head[0] & 0x80, head[0] & 0x0F, head[1] & 0x7F
            if n == 126:
                n = struct.unpack("!H", self._Take(2, end))[0]
            elif n == 127:
                n = struct.unpack("!Q", self._Take(8, end))[0]
            broken = LinkError("the Pi sent something that is no WebSocket message")
            if head[0] & 0x70 or head[1] & 0x80 or size + n > MaxReceived or (op >= 8 and (n > 125 or not final)):
                raise broken
            data = self._Take(n, end)
            if op == Ping:
                self._Frame(Pong, data)
            elif op == Closing:
                raise LinkError("the bridge closed the connection")
            elif op in (0, 1, 2):
                if (op == 0) != (kind is not None):
                    raise broken
                kind = kind or op
                parts.append(data)
                size += n
                if final:
                    return b"".join(parts).decode("utf-8", "replace")
            elif op != Pong:
                raise broken

    # ---- bytes
    def _Out(self, data, seconds):
        try:
            self.Socket.settimeout(seconds)
            self.Socket.sendall(data)
        except OSError as e:                               # half a frame may be out, so this connection cannot be used again
            self.Cut()
            raise LinkError("the connection broke while sending (%s)" % (e.strerror or e))

    def _Take(self, n, end):
        while len(self.Buffer) < n:
            self._Fill(end)
        data = bytes(self.Buffer[:n])
        del self.Buffer[:n]
        return data

    def _Fill(self, end):
        left = end - time.monotonic()
        if left <= 0:
            raise TimeoutError()
        try:
            self.Socket.settimeout(left)
            data = self.Socket.recv(1 << 20)
        except socket.timeout:
            raise TimeoutError()
        except OSError as e:
            raise LinkError("the tool is closing" if Stopped.is_set() else "the connection broke (%s)" % (e.strerror or e))
        if not data:
            raise LinkError("the tool is closing" if Stopped.is_set() else "the connection broke")
        self.Buffer += data

    # ---- closing
    def Cut(self):
        """End the connection at once, also while another thread waits in it."""
        for end in (lambda: self.Socket.shutdown(socket.SHUT_RDWR), self.Socket.close):
            try:
                end()
            except OSError:
                pass

    def Close(self):
        if self in Links:
            Links.remove(self)
            try:
                self._Frame(Closing, struct.pack("!H", 1000))
            except LinkError:
                pass
            self.Cut()
