import socket
import json
import time
import threading
from typing import Optional, Dict, Any, Callable

class HostClient:
    def __init__(self, socket_path: str = "/tmp/soundscape.sock", on_event: Optional[Callable[[Dict[str, Any]], None]] = None):
        self.socket_path = socket_path
        self.on_event = on_event
        self.sock: Optional[socket.socket] = None
        self.running = False
        self.reader_thread: Optional[threading.Thread] = None
        self._send_lock = threading.Lock()
        self._replies: Dict[str, Any] = {}
        self._reply_cond = threading.Condition()

    def connect(self) -> bool:
        try:
            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.sock.connect(self.socket_path)
            self.running = True
            self.reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
            self.reader_thread.start()
            return True
        except Exception:
            self.sock = None
            return False

    def _reader_loop(self):
        buf = ""
        while self.running and self.sock:
            try:
                data = self.sock.recv(4096)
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

    def is_connected(self) -> bool:
        return self.sock is not None

    def send(self, command: Dict[str, Any]) -> bool:
        if not self.sock:
            if not self.connect():
                return False
        with self._send_lock:
            try:
                line = json.dumps(command) + "\n"
                self.sock.sendall(line.encode("utf-8"))
                return True
            except (socket.error, BrokenPipeError):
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

    def set_param(self, name: str, value: float) -> bool:
        """Sets any internal Serum 2 parameter (Unison, WT Pos, Filter, etc.)"""
        return self.send({
            "cmd": "set_param",
            "name": str(name),
            "value": float(value)
        })

    def get_param(self, name: str, timeout: float = 0.5) -> Optional[float]:
        """Queries the current value of a Serum 2 parameter"""
        if not self.send({"cmd": "get_param", "name": str(name)}):
            return None
        with self._reply_cond:
            if name in self._replies:
                return self._replies.pop(name).get("value")
            if self._reply_cond.wait(timeout):
                if name in self._replies:
                    return self._replies.pop(name).get("value")
        return None

    def set_fx(self, reverb_mix: float, delay_mix: float) -> bool:
        """Normalized 0.0 to 1.0 wet mix for spatial Reverb and Delay"""
        return self.send({
            "cmd": "set_fx",
            "reverb": float(max(0.0, min(1.0, reverb_mix))),
            "delay": float(max(0.0, min(1.0, delay_mix)))
        })

    def set_macro(self, index: int, value: float, channel: int = 0) -> bool:
        """value is normalized 0.0 to 1.0"""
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

    def open_gui(self) -> bool:
        return self.send({"cmd": "open_gui"})

    def mute(self, muted: bool = True) -> bool:
        return self.send({"cmd": "mute", "muted": bool(muted)})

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

