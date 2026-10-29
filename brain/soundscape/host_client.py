import socket
import json
import time
from typing import Optional, Dict, Any

class HostClient:
    def __init__(self, socket_path: str = "/tmp/soundscape.sock"):
        self.socket_path = socket_path
        self.sock: Optional[socket.socket] = None

    def connect(self) -> bool:
        try:
            self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.sock.connect(self.socket_path)
            return True
        except Exception:
            self.sock = None
            return False

    def is_connected(self) -> bool:
        return self.sock is not None

    def send(self, command: Dict[str, Any]) -> bool:
        if not self.sock:
            if not self.connect():
                return False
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

    def get_param(self, name: str) -> Optional[float]:
        """Queries the current value of a Serum 2 parameter"""
        if not self.sock:
            if not self.connect():
                return None
        try:
            line = json.dumps({"cmd": "get_param", "name": str(name)}) + "\n"
            self.sock.sendall(line.encode("utf-8"))
            data = self.sock.recv(1024).decode("utf-8")
            res = json.loads(data)
            return res.get("value")
        except Exception:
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

    def close(self):
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None

