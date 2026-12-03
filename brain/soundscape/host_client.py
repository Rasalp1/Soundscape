import os
import socket
import json
import time
import threading
from typing import Optional, Dict, Any, Callable

DEFAULT_SOCKET_PATH = os.path.expanduser("~/.config/soundscape/soundscape.sock")


class HostClient:
    def __init__(self, socket_path: str = DEFAULT_SOCKET_PATH, on_event: Optional[Callable[[Dict[str, Any]], None]] = None):
        self.socket_path = socket_path
        self.on_event = on_event
        self.sock: Optional[socket.socket] = None
        self.running = False
        self.reader_thread: Optional[threading.Thread] = None
        self._send_lock = threading.RLock()
        self._ever_connected = False
        self._replies: Dict[str, Any] = {}
        self._reply_cond = threading.Condition()
        self.menubar_quit_received = False

    def connect(self) -> bool:
        with self._send_lock:
            if self.sock is not None:
                return True
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                sock.connect(self.socket_path)
            except OSError:
                sock.close()
                return False
            self.sock = sock
            self._ever_connected = True
            self.running = True
            self.reader_thread = threading.Thread(target=self._reader_loop, args=(sock,), daemon=True)
            self.reader_thread.start()
            return True

    def _reader_loop(self, sock):
        buf = ""
        while self.running and self.sock is sock:
            try:
                data = sock.recv(4096)
                if not data:
                    break
                buf += data.decode("utf-8", errors="ignore")
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        msg = json.loads(line)
                        if msg.get("event") == "menubar_quit":
                            self.menubar_quit_received = True
                        if "event" in msg and self.on_event:
                            self.on_event(msg)
                        elif "name" in msg:
                            with self._reply_cond:
                                self._replies[msg["name"]] = msg
                                self._reply_cond.notify_all()
                    except Exception:
                        pass
            except Exception:
                break

        with self._send_lock:
            if self.sock is sock:
                self.sock = None
            sock.close()
        with self._reply_cond:
            self._reply_cond.notify_all()

    def is_connected(self) -> bool:
        return self.sock is not None

    def was_menubar_quit(self) -> bool:
        return self.menubar_quit_received

    def send(self, command: Dict[str, Any]) -> bool:
        with self._send_lock:
            if self.sock is None:
                # Reconnecting would leave a fresh host without the authored bank.
                if self._ever_connected or not self.connect():
                    return False
            sock = self.sock
            try:
                sock.sendall((json.dumps(command) + "\n").encode())
                return True
            except OSError:
                sock.close()
                if self.sock is sock:
                    self.sock = None
                return False

    def note_on(self, note: int, velocity: int = 90, channel: int = 0) -> bool:
        return self.send({
            "cmd": "note_on",
            "note": int(note),
            "velocity": int(velocity),
            "channel": int(channel)
        })

    def note_off(self, note: int, velocity: int = 0, channel: int = 0) -> bool:
        return self.send({
            "cmd": "note_off",
            "note": int(note),
            "velocity": int(velocity),
            "channel": int(channel)
        })

    def control_change(self, controller: int, value: int, channel: int = 0) -> bool:
        return self.send({
            "cmd": "cc",
            "controller": int(controller),
            "value": int(value),
            "channel": int(channel)
        })

    def set_param(self, name: str, value: float, channel: int = 0, confirmed: bool = False) -> bool:
        """Set an exact exposed AU parameter on role 0/1/2 using a normalized value.

        confirmed=True waits for host acknowledgement; it does not validate audio.
        """
        command = {"cmd": "set_param", "channel": channel, "name": str(name),
                   "value": float(value), "reply": confirmed}
        if confirmed:
            return self.request(command, name) == 1
        return self.send(command)

    def request(self, command, key, timeout=5.0):
        with self._reply_cond:
            self._replies.pop(key, None)
            if not self.send(command):
                return None
            deadline = time.monotonic() + timeout
            while key not in self._replies:
                if not self.is_connected():
                    return None
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return None
                self._reply_cond.wait(remaining)
            return self._replies.pop(key).get("value")

    def load_state(self, path, channel=0):
        return self.request({"cmd": "load_state", "path": str(path),
                             "channel": channel}, "load_state") == 1

    def get_param(self, name: str, timeout: float = 0.5, channel: int = 0):
        return self.request({"cmd": "get_param", "name": name, "channel": channel}, name, timeout)

    def set_fx(self, reverb_mix: float, delay_mix: float) -> bool:
        """Set shared native host FX wet mix; host caps reverb at .45, delay at .30."""
        return self.send({
            "cmd": "set_fx",
            "reverb": float(max(0.0, min(1.0, reverb_mix))),
            "delay": float(max(0.0, min(1.0, delay_mix)))
        })

    def set_macro(self, index: int, value: float, channel: int = 0) -> bool:
        """Set a normalized Serum macro; Motion / Colour / Space / Air are mapped in the authored bank."""
        return self.send({
            "cmd": "macro",
            "index": int(index),
            "value": float(max(0.0, min(1.0, value))),
            "channel": int(channel)
        })

    def all_off(self, channel: int = 0) -> bool:
        return self.send({"cmd": "all_off", "channel": int(channel)})

    def set_status(self, tension: float, state: str, agent_name: str, mode: str) -> bool:
        return self.send({
            "cmd": "status",
            "tension": float(tension),
            "state": str(state),
            "agent_name": str(agent_name),
            "mode": str(mode)
        })

    def open_gui(self, channel: int = 0) -> bool:
        return self.send({"cmd": "open_gui", "channel": channel})

    def mute(self, muted: bool = True) -> bool:
        return self.send({"cmd": "mute", "muted": bool(muted)})

    def quit(self) -> bool:
        return self.send({"cmd": "quit"})

    def close(self):
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None
        if self.reader_thread and self.reader_thread.is_alive():
            self.reader_thread.join(timeout=0.2)
            self.reader_thread = None

