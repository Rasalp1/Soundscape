import os
import glob
import json
import time
import threading
from typing import Callable, Dict, Any, Optional

class AgentWatcher:
    def __init__(self,
                 on_event: Callable[[Dict[str, Any]], None],
                 poll_interval: float = 0.25):
        self.on_event = on_event
        self.poll_interval = poll_interval
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        self.claude_sessions_dir = os.path.expanduser("~/.claude/sessions")
        self.claude_projects_dir = os.path.expanduser("~/.claude/projects")
        self.codex_dir = os.path.expanduser("~/.codex")
        
        self.tracked_files: Dict[str, int] = {}  # filepath -> last_byte_offset
        self.active_sessions: Dict[str, Dict[str, Any]] = {}

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._watch_loop, daemon=True)
        self.thread.start()
        print("[Watcher] Agent session watcher started.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
            self.thread = None

    def _watch_loop(self):
        while self.running:
            try:
                self._check_claude_sessions()
                self._tail_claude_transcripts()
            except Exception as e:
                # Keep loop alive on transient read errors
                pass
            time.sleep(self.poll_interval)

    def _check_claude_sessions(self):
        if not os.path.exists(self.claude_sessions_dir):
            return

        session_files = glob.glob(os.path.join(self.claude_sessions_dir, "*.json"))
        found_sessions = set()

        for sf in session_files:
            try:
                with open(sf, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    sid = data.get("sessionId") or os.path.basename(sf).replace(".json", "")
                    found_sessions.add(sid)
                    
                    prev = self.active_sessions.get(sid)
                    status = data.get("status", "active")
                    cwd = data.get("cwd", "")
                    
                    if not prev:
                        self.active_sessions[sid] = data
                        self.on_event({
                            "type": "session_start",
                            "session_id": sid,
                            "agent": "Claude Code",
                            "cwd": cwd,
                            "status": status
                        })
                    elif prev.get("status") != status:
                        self.active_sessions[sid]["status"] = status
                        self.on_event({
                            "type": "status_change",
                            "session_id": sid,
                            "status": status
                        })
            except Exception:
                continue

        # Check for ended sessions
        for sid in list(self.active_sessions.keys()):
            if sid not in found_sessions:
                self.on_event({
                    "type": "session_end",
                    "session_id": sid
                })
                del self.active_sessions[sid]

    def _tail_claude_transcripts(self):
        if not os.path.exists(self.claude_projects_dir):
            return

        # Find recent .jsonl files modified in the last 12 hours
        now = time.time()
        jsonl_files = []
        for root, _, files in os.walk(self.claude_projects_dir):
            for file in files:
                if file.endswith(".jsonl"):
                    full_path = os.path.join(root, file)
                    try:
                        mtime = os.path.getmtime(full_path)
                        if (now - mtime) < 43200:  # 12 hours
                            jsonl_files.append((mtime, full_path))
                    except OSError:
                        continue

        # Sort newest first, inspect top 5
        jsonl_files.sort(key=lambda x: x[0], reverse=True)
        top_files = [f[1] for f in jsonl_files[:5]]

        for path in top_files:
            last_offset = self.tracked_files.get(path)
            try:
                size = os.path.getsize(path)
                if last_offset is None:
                    # Start near end for existing large logs
                    self.tracked_files[path] = max(0, size - 2048)
                    continue
                if size <= last_offset:
                    continue

                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(last_offset)
                    lines = f.readlines()
                    self.tracked_files[path] = f.tell()

                for line in lines:
                    line = line.strip()
                    if not line:
                        continue
                    self._parse_transcript_line(path, line)
            except Exception:
                continue

    def _parse_transcript_line(self, filepath: str, line: str):
        try:
            record = json.loads(line)
        except Exception:
            return

        session_id = os.path.basename(filepath).replace(".jsonl", "")
        
        # Check for tool use / results
        rec_type = record.get("type") or record.get("source")
        content = record.get("content") or ""
        text_str = str(content)

        # Detect slash commands in user or prompt input
        if "/review" in text_str.lower():
            self.on_event({"type": "command", "command": "/review", "session_id": session_id})
        elif "/clear" in text_str.lower():
            self.on_event({"type": "command", "command": "/clear", "session_id": session_id})
        elif "/test" in text_str.lower():
            self.on_event({"type": "command", "command": "/test", "session_id": session_id})

        # Tool execution check
        is_error = False
        is_success = False
        if "error" in text_str.lower() or "failed" in text_str.lower() or "exit code: 1" in text_str.lower():
            is_error = True
        elif "success" in text_str.lower() or "passed" in text_str.lower():
            is_success = True

        tokens_est = max(1, len(text_str) // 4)

        self.on_event({
            "type": "agent_stream",
            "session_id": session_id,
            "text": text_str[:1500],
            "tokens": tokens_est,
            "is_error": is_error,
            "is_success": is_success
        })
