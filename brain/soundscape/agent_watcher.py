import os
import glob
import json
import time
import threading
from typing import Callable, Dict, Any, Optional

class AgentWatcher:
    """
    Watches local coding agent sessions (Claude Code & Codex).
    Detects session startup, user prompts, streaming tokens,
    answer completion, and session termination events.
    """
    def __init__(self,
                 on_event: Callable[[Dict[str, Any]], None],
                 poll_interval: float = 0.25,
                 min_session_time: Optional[float] = None):
        self.on_event = on_event
        self.poll_interval = poll_interval
        self.min_session_time = min_session_time
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        self.claude_projects_dir = os.path.expanduser("~/.claude/projects")
        self.codex_sessions_dir = os.path.expanduser("~/.codex/sessions")
        self.antigravity_brain_dir = os.path.expanduser("~/.gemini/antigravity/brain")
        
        # Track byte offsets: filepath -> last_byte_offset
        self.tracked_files: Dict[str, int] = {}
        self.has_initialized: bool = False

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._watch_loop, daemon=True)
        self.thread.start()
        print("[Watcher] Agent session watcher started (monitoring Claude Code, Codex & Antigravity).")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
            self.thread = None

    def _watch_loop(self):
        while self.running:
            try:
                self._tail_claude_transcripts()
                self._tail_codex_transcripts()
                self._tail_antigravity_transcripts()
                self.has_initialized = True
            except Exception:
                pass
            time.sleep(self.poll_interval)

    # =========================================================================
    # CLAUDE CODE WATCHER (~/.claude/projects/**/*.jsonl)
    # =========================================================================
    def _tail_claude_transcripts(self):
        if not os.path.exists(self.claude_projects_dir):
            return

        now = time.time()
        jsonl_files = []
        for root, _, files in os.walk(self.claude_projects_dir):
            for file in files:
                if file.endswith(".jsonl"):
                    full_path = os.path.join(root, file)
                    try:
                        mtime = os.path.getmtime(full_path)
                        # Only examine files touched in last 3 hours
                        if (now - mtime) < 10800:
                            jsonl_files.append((mtime, full_path))
                    except OSError:
                        continue

        jsonl_files.sort(key=lambda x: x[0], reverse=True)
        top_files = [f[1] for f in jsonl_files[:10]]

        for path in top_files:
            session_id = os.path.basename(path).replace(".jsonl", "")
            last_offset = self.tracked_files.get(path)
            try:
                size = os.path.getsize(path)
                if last_offset is None:
                    mtime = os.path.getmtime(path)
                    birthtime = getattr(os.stat(path), "st_birthtime", mtime)
                    if self.min_session_time is not None and birthtime <= self.min_session_time:
                        self.tracked_files[path] = size
                        continue

                    is_new_session = self.has_initialized or (now - mtime < 45 and size < 8192)
                    if is_new_session:
                        print(f"[Watcher] 🌟 New Claude Code session discovered ({session_id[:8]})")
                        self.on_event({
                            "type": "session_start",
                            "agent": "Claude Code",
                            "session_id": session_id[:8]
                        })
                        self.tracked_files[path] = 0
                        last_offset = 0
                    else:
                        # Anchor at current EOF on initial startup scan
                        self.tracked_files[path] = size
                        continue

                if size <= last_offset:
                    continue

                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(last_offset)
                    lines = f.readlines()
                    self.tracked_files[path] = f.tell()

                for line in lines:
                    line = line.strip()
                    if line:
                        self._parse_claude_line(path, line)
            except Exception:
                continue

    def _parse_claude_line(self, filepath: str, line: str):
        try:
            record = json.loads(line)
        except Exception:
            return

        session_id = os.path.basename(filepath).replace(".jsonl", "")
        rec_type = record.get("type", "")
        msg = record.get("message", {})
        role = msg.get("role", "")
        
        # 1. USER CHAT PROMPT DETECTION
        # Claude Code writes user prompt turns with role="user" or type="user"
        is_user = (rec_type == "user" or role == "user")
        if is_user:
            content = msg.get("content") or record.get("content") or ""
            # Filter out tool_result items (which Claude Code marks as role=user)
            is_tool_result = False
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "tool_result":
                        is_tool_result = True
                        break
            elif isinstance(content, dict) and content.get("type") == "tool_result":
                is_tool_result = True

            if not is_tool_result:
                text_content = ""
                if isinstance(content, str):
                    text_content = content
                elif isinstance(content, list):
                    for item in content:
                        if isinstance(item, dict) and item.get("type") == "text":
                            text_content += item.get("text", "")

                text_strip = text_content.strip()
                if text_strip and not text_strip.startswith("[Request interrupted"):
                    print(f"[Watcher] 💬 User prompt detected ({session_id[:8]}): {text_strip[:50]}...")
                    self.on_event({
                        "type": "user_prompt",
                        "agent": "Claude Code",
                        "session_id": session_id[:8],
                        "text": text_strip[:200]
                    })
                    return

        # 2. SLASH COMMANDS
        content = msg.get("content") or record.get("content") or ""
        text_str = str(content)
        lower_text = text_str.lower()
        if "/review" in lower_text:
            self.on_event({"type": "command", "command": "/review", "session_id": session_id[:8]})
        elif "/clear" in lower_text:
            self.on_event({"type": "command", "command": "/clear", "session_id": session_id[:8]})
        elif "/test" in lower_text:
            self.on_event({"type": "command", "command": "/test", "session_id": session_id[:8]})

        # 3. ANSWER COMPLETION DETECTION
        # When assistant finishes response turn (stop_reason: end_turn)
        stop_reason = msg.get("stop_reason") or record.get("stop_reason")
        if stop_reason in ["end_turn", "stop_sequence"]:
            print(f"[Watcher] ✨ Claude Code answer complete ({session_id[:8]})")
            self.on_event({
                "type": "answer_complete",
                "agent": "Claude Code",
                "session_id": session_id[:8]
            })

        # 4. ASSISTANT GENERATION & STREAMING
        is_assistant = (rec_type == "assistant" or role == "assistant")
        is_error = False
        is_success = False
        if "error" in lower_text or "failed" in lower_text or "exit code: 1" in lower_text:
            is_error = True
        elif "success" in lower_text or "passed" in lower_text:
            is_success = True

        tokens_est = 15
        if isinstance(msg, dict):
            usage = msg.get("usage", {})
            tokens_est = usage.get("output_tokens") or max(10, len(text_str) // 4)

        if is_assistant or rec_type in ["tool_use", "tool_result", "content"]:
            print(f"[Watcher] ⚡ Claude Code generating ({session_id[:8]}): ~{tokens_est} tokens")
            self.on_event({
                "type": "agent_stream",
                "agent": "Claude Code",
                "session_id": session_id[:8],
                "text": text_str[:1200],
                "tokens": max(5, tokens_est),
                "is_error": is_error,
                "is_success": is_success
            })

    # =========================================================================
    # CODEX WATCHER (~/.codex/sessions/**/*.jsonl)
    # =========================================================================
    def _tail_codex_transcripts(self):
        if not os.path.exists(self.codex_sessions_dir):
            return

        now = time.time()
        jsonl_files = []
        for root, _, files in os.walk(self.codex_sessions_dir):
            for file in files:
                if file.endswith(".jsonl"):
                    full_path = os.path.join(root, file)
                    try:
                        mtime = os.path.getmtime(full_path)
                        # Only examine files touched in last 3 hours
                        if (now - mtime) < 10800:
                            jsonl_files.append((mtime, full_path))
                    except OSError:
                        continue

        jsonl_files.sort(key=lambda x: x[0], reverse=True)
        top_files = [f[1] for f in jsonl_files[:10]]

        for path in top_files:
            session_id = os.path.basename(path).replace(".jsonl", "")
            last_offset = self.tracked_files.get(path)
            try:
                size = os.path.getsize(path)
                if last_offset is None:
                    mtime = os.path.getmtime(path)
                    birthtime = getattr(os.stat(path), "st_birthtime", mtime)
                    if self.min_session_time is not None and birthtime <= self.min_session_time:
                        self.tracked_files[path] = size
                        continue

                    is_new_session = self.has_initialized or (now - mtime < 45 and size < 8192)
                    if is_new_session:
                        print(f"[Watcher] 🌟 New Codex session discovered ({session_id[:8]})")
                        self.on_event({
                            "type": "session_start",
                            "agent": "Codex",
                            "session_id": session_id[:8]
                        })
                        self.tracked_files[path] = 0
                        last_offset = 0
                    else:
                        self.tracked_files[path] = size
                        continue

                if size <= last_offset:
                    continue

                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(last_offset)
                    lines = f.readlines()
                    self.tracked_files[path] = f.tell()

                for line in lines:
                    line = line.strip()
                    if line:
                        self._parse_codex_line(path, line)
            except Exception:
                continue

    def _parse_codex_line(self, filepath: str, line: str):
        try:
            record = json.loads(line)
        except Exception:
            return

        session_id = os.path.basename(filepath).replace(".jsonl", "")
        rtype = record.get("type", "")
        payload = record.get("payload", {})
        
        # 1. Codex session start
        if rtype == "session_meta":
            print(f"[Watcher] 🌟 Codex session initialized ({session_id[:8]})")
            self.on_event({
                "type": "session_start",
                "agent": "Codex",
                "session_id": session_id[:8]
            })
            return

        # 2. Codex user chat prompt
        if rtype == "event_msg" and payload.get("type") == "task_started":
            print(f"[Watcher] 💬 Codex user prompt started ({session_id[:8]})")
            self.on_event({
                "type": "user_prompt",
                "agent": "Codex",
                "session_id": session_id[:8]
            })
            return

        # 3. Codex answer completion
        if rtype == "event_msg" and payload.get("type") == "task_complete":
            print(f"[Watcher] ✨ Codex task completed ({session_id[:8]})")
            self.on_event({
                "type": "answer_complete",
                "agent": "Codex",
                "session_id": session_id[:8]
            })
            return

        # 4. Codex streaming tokens and events
        tokens = 20
        text_content = ""
        is_error = False
        is_success = False

        if rtype == "event_msg":
            ptype = payload.get("type", "")
            if ptype == "token_count":
                last_tokens = payload.get("info", {}).get("last_token_usage", {})
                tokens = max(5, last_tokens.get("output_tokens", 20))
            elif ptype == "item_completed":
                item = payload.get("item", {})
                if item.get("type") == "CommandExecution":
                    if item.get("exit_code", 0) != 0:
                        is_error = True
                    else:
                        is_success = True
                    text_content = str(item.get("aggregated_output", ""))
            else:
                return
        elif rtype == "response_item":
            text_content = str(payload)
            tokens = max(10, len(text_content) // 4)
        elif rtype == "token_usage_record":
            usage = payload.get("usage", {})
            tokens = max(5, usage.get("output_tokens", 20))
        else:
            return

        print(f"[Watcher] ⚡ Codex generating ({session_id[:8]}): ~{tokens} tokens")
        self.on_event({
            "type": "agent_stream",
            "agent": "Codex",
            "session_id": session_id[:8],
            "text": text_content[:1200],
            "tokens": tokens,
            "is_error": is_error,
            "is_success": is_success
        })

    # =========================================================================
    # ANTIGRAVITY WATCHER (~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl)
    # =========================================================================
    def _tail_antigravity_transcripts(self):
        if not os.path.exists(self.antigravity_brain_dir):
            return

        now = time.time()
        jsonl_files = []
        try:
            for entry in os.scandir(self.antigravity_brain_dir):
                if entry.is_dir():
                    transcript_path = os.path.join(entry.path, ".system_generated", "logs", "transcript.jsonl")
                    if os.path.exists(transcript_path):
                        try:
                            mtime = os.path.getmtime(transcript_path)
                            if (now - mtime) < 10800:
                                jsonl_files.append((mtime, transcript_path, entry.name))
                        except OSError:
                            continue
        except OSError:
            return

        jsonl_files.sort(key=lambda x: x[0], reverse=True)
        top_files = jsonl_files[:10]

        for mtime, path, session_id in top_files:
            last_offset = self.tracked_files.get(path)
            try:
                size = os.path.getsize(path)
                if last_offset is None:
                    birthtime = getattr(os.stat(path), "st_birthtime", mtime)
                    if self.min_session_time is not None and birthtime <= self.min_session_time:
                        self.tracked_files[path] = size
                        continue

                    is_new_session = self.has_initialized or (now - mtime < 45 and size < 8192)
                    if is_new_session:
                        print(f"[Watcher] 🌟 New Antigravity session discovered ({session_id[:8]})")
                        self.on_event({
                            "type": "session_start",
                            "agent": "Antigravity",
                            "session_id": session_id[:8]
                        })
                        self.tracked_files[path] = 0
                        last_offset = 0
                    else:
                        self.tracked_files[path] = size
                        continue

                if size <= last_offset:
                    continue

                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(last_offset)
                    lines = f.readlines()
                    self.tracked_files[path] = f.tell()

                for line in lines:
                    line = line.strip()
                    if line:
                        self._parse_antigravity_line(session_id, line)
            except Exception:
                continue

    def _parse_antigravity_line(self, session_id: str, line: str):
        try:
            record = json.loads(line)
        except Exception:
            return

        rtype = record.get("type", "")
        # 1. User prompt
        if rtype == "USER_INPUT":
            content = record.get("content", "")
            if isinstance(content, str) and content.strip():
                text_strip = content.strip()
                if "<USER_REQUEST>" in text_strip:
                    parts = text_strip.split("<USER_REQUEST>")
                    if len(parts) > 1:
                        text_strip = parts[1].split("</USER_REQUEST>")[0].strip()
                print(f"[Watcher] 💬 Antigravity prompt ({session_id[:8]}): {text_strip[:50]}...")
                self.on_event({
                    "type": "user_prompt",
                    "agent": "Antigravity",
                    "session_id": session_id[:8],
                    "text": text_strip[:200]
                })
            return

        # 2. Assistant stream / response
        if rtype == "PLANNER_RESPONSE":
            tokens = record.get("output_tokens", 25)
            self.on_event({
                "type": "agent_stream",
                "agent": "Antigravity",
                "session_id": session_id[:8],
                "tokens": max(5, tokens),
                "is_error": False,
                "is_success": False
            })
            if record.get("status") == "DONE":
                self.on_event({
                    "type": "answer_complete",
                    "agent": "Antigravity",
                    "session_id": session_id[:8]
                })
