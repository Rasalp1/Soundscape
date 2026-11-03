import sys
import os
import time
import json
import subprocess
import argparse
import signal
import threading
from typing import Optional, Dict, Any
from .host_client import HostClient
from .conductor import Conductor
from .agent_watcher import AgentWatcher

CONFIG_DIR = os.path.expanduser("~/.config/soundscape")
MENUBAR_QUIT_FILE = os.path.join(CONFIG_DIR, "menubar_quit")
TMP_QUIT_FILE = "/tmp/soundscape_menubar_quit"

def is_menubar_quit() -> bool:
    return os.path.exists(MENUBAR_QUIT_FILE) or os.path.exists(TMP_QUIT_FILE)

def get_menubar_quit_time() -> float:
    for path in (MENUBAR_QUIT_FILE, TMP_QUIT_FILE):
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    content = f.read().strip()
                if not content:
                    return os.path.getmtime(path)
                data = json.loads(content)
                return float(data.get("timestamp", os.path.getmtime(path)))
            except Exception:
                try:
                    return float(content)
                except Exception:
                    return os.path.getmtime(path)
    return 0.0

def clear_menubar_quit():
    for path in (MENUBAR_QUIT_FILE, TMP_QUIT_FILE):
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass

def set_menubar_quit(timestamp: Optional[float] = None):
    if timestamp is None:
        timestamp = time.time()
    os.makedirs(CONFIG_DIR, exist_ok=True)
    payload = json.dumps({"timestamp": timestamp, "reason": "menubar_quit"}) + "\n"
    for path in (MENUBAR_QUIT_FILE, TMP_QUIT_FILE):
        try:
            with open(path, "w") as f:
                f.write(payload)
        except OSError:
            pass

def wait_for_new_coding_agent(stop_event: threading.Event, min_time: Optional[float] = None) -> Optional[Dict[str, Any]]:
    quit_time = min_time if min_time is not None else (get_menubar_quit_time() or time.time())
    new_agent_found = threading.Event()
    discovered_event: Dict[str, Any] = {}

    def on_event(event):
        if event.get("type") == "session_start":
            discovered_event.update(event)
            new_agent_found.set()

    watcher = AgentWatcher(on_event=on_event, poll_interval=0.5, min_session_time=quit_time)
    watcher.start()
    try:
        while not stop_event.is_set():
            if new_agent_found.wait(timeout=0.5):
                return discovered_event
            if os.path.exists("/tmp/soundscape.sock") and not is_menubar_quit():
                return {"type": "session_start", "agent": "Manual Launch", "session_id": "manual"}
    finally:
        watcher.stop()
    return None

def check_or_start_host(host_client: HostClient) -> bool:
    if host_client.connect():
        return True
    
    app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../bin/Soundscape.app"))
    bin_path = os.path.join(app_path, "Contents/MacOS/soundscape-host")
    standalone_bin = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../bin/soundscape-host"))
    
    if os.path.exists(app_path):
        print("🚀 Launching native Soundscape Menu Bar App...")
        subprocess.Popen(["open", app_path])
    elif os.path.exists(bin_path):
        print("🚀 Launching native Serum 2 Host...")
        subprocess.Popen([bin_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif os.path.exists(standalone_bin):
        print("🚀 Launching native Serum 2 Host binary...")
        subprocess.Popen([standalone_bin], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        print(f"❌ Host binary not found at {app_path}. Run build first.")
        return False
    
    # Wait for socket
    for _ in range(25):
        time.sleep(0.2)
        if host_client.connect():
            print("✅ Connected to Soundscape Host.")
            return True
    print("❌ Failed to connect to host socket after launch.")
    return False

def cmd_start(args):
    force = getattr(args, "force", False)
    if force:
        clear_menubar_quit()

    stop_event = threading.Event()
    current_conductor = None
    current_watcher = None
    current_client = None

    def shutdown_handler(signum=None, frame=None):
        print("\nStopping Soundscape gracefully...")
        stop_event.set()
        if current_watcher:
            current_watcher.stop()
        if current_conductor:
            current_conductor.stop()
        if current_client:
            current_client.close()
        print("Done.")
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)

    pending_event = None

    while not stop_event.is_set():
        if is_menubar_quit():
            print("\n⏸️  Soundscape was quit from the Menu Bar.")
            print("   Waiting for a new coding agent to launch before restarting...")
            pending_event = wait_for_new_coding_agent(stop_event)
            if stop_event.is_set() or not pending_event:
                break
            print(f"\n🌟 New coding agent launched ({pending_event.get('agent', 'Agent')})!")
            print("🚀 Launching Soundscape Menu Bar App...")
            clear_menubar_quit()

        client = HostClient()
        current_client = client
        if not check_or_start_host(client):
            if is_menubar_quit():
                continue
            print("❌ Could not connect to Soundscape host.")
            sys.exit(1)

        conductor = Conductor(client)
        current_conductor = conductor
        watcher = AgentWatcher(on_event=conductor.handle_event)
        current_watcher = watcher

        conductor.start()
        watcher.start()

        if pending_event:
            conductor.handle_event(pending_event)
            pending_event = None

        print("\n🎵 Soundscape is LIVE!")
        print("   • Synth Engine: Serum 2 (Native AU via AVAudioEngine)")
        print("   • Mode: Aurora pad / Prism plucks / Root foundation")
        print("   • Listening to: Claude Code (~/.claude), Codex (~/.codex) & Antigravity")
        print("   • Menu Bar Icon: Active in top macOS bar (Click to open Serum UI)")
        print("   • Press Ctrl+C to stop.\n")

        while not stop_event.is_set():
            time.sleep(0.5)
            if not conductor.running or not client.is_connected() or client.was_menubar_quit():
                break

        watcher.stop()
        conductor.stop()
        client.close()
        current_watcher = None
        current_conductor = None
        current_client = None

        if stop_event.is_set():
            break

        if is_menubar_quit() or (client and client.was_menubar_quit()):
            continue
        else:
            print("⚠️  Soundscape host disconnected.")
            break

def cmd_test_note(args):
    client = HostClient()
    if not check_or_start_host(client):
        print("❌ Could not connect to Soundscape host.")
        sys.exit(1)
    print("🎵 Playing test chord on Serum 2...")
    notes = [60, 64, 67, 71] # Cmaj7
    for n in notes:
        client.note_on(n, velocity=90)
    time.sleep(1.2)
    for n in notes:
        client.note_off(n)
    print("✅ Test chord completed.")

def cmd_test_stingers(args):
    client = HostClient()
    if not check_or_start_host(client):
        print("❌ Could not connect to Soundscape host.")
        sys.exit(1)
    
    conductor = Conductor(client)
    conductor.start()
    
    print("=" * 68)
    print("🔔 SOUNDSCAPE EVENT STINGERS & CUES DEMO")
    print("=" * 68)
    
    print("\n1. 🌟 SESSION STARTUP CUE")
    print("   • Triggered when a new agent session is launched.")
    print("   • Rising Prism greeting (root offsets +12, +19, +26 semitones).")
    conductor.handle_event({"type": "session_start", "agent": "Claude Code", "session_id": "test-session"})
    time.sleep(3.2)
    
    print("\n2. 💬 USER CHAT PROMPT CUE")
    print("   • Triggered when the user submits a new prompt or instruction.")
    print("   • Crisp crystalline dual-tone intake chime.")
    conductor.handle_event({"type": "user_prompt", "agent": "Claude Code", "session_id": "test-session", "text": "Fix the parser bug"})
    time.sleep(2.5)
    
    print("\n3. ✨ AGENT ANSWER COMPLETION CUE")
    print("   • Triggered when the agent completes streaming its response / finishes task.")
    print("   • Prism resolution (+16, +23, +26, +31 semitones), over the continuing pad.")
    conductor.handle_event({"type": "answer_complete", "agent": "Claude Code", "session_id": "test-session"})
    time.sleep(3.5)
    
    print("\n4. 🛑 SESSION TERMINATION CUE")
    print("   • Triggered when a session exits or shuts down.")
    print("   • Descending Prism farewell (+24, +19, +14, +12); the ambient bed continues.")
    conductor.handle_event({"type": "session_end", "session_id": "test-session"})
    time.sleep(3.5)
    
    conductor.stop()
    client.close()
    print("\n🎉 All 4 event stingers demonstrated successfully!\n")

def cmd_gui(args):
    client = HostClient()
    if not check_or_start_host(client):
        print("❌ Could not connect to Soundscape host.")
        sys.exit(1)
    client.open_gui(channel={"pad": 0, "plucks": 1, "bass": 2}[args.voice])
    print(f"✅ Opened Serum 2 {args.voice} window.")

def cmd_mute(args):
    client = HostClient()
    if not client.connect():
        print("❌ Could not connect to Soundscape host (is it running?).")
        sys.exit(1)
    client.mute(True)
    print("🔇 Soundscape audio muted.")

def cmd_unmute(args):
    client = HostClient()
    if not client.connect():
        print("❌ Could not connect to Soundscape host (is it running?).")
        sys.exit(1)
    client.mute(False)
    print("🔊 Soundscape audio unmuted.")

def cmd_quit(args):
    client = HostClient()
    if not client.connect():
        print("❌ Could not connect to Soundscape host (is it running?).")
        sys.exit(1)
    client.quit()
    print("🛑 Sent quit command to Soundscape menu bar host.")

def cmd_service(args):
    plist_path = os.path.expanduser("~/Library/LaunchAgents/com.soundscape.engine.plist")
    action = args.action

    if action == "status":
        res = subprocess.run(["launchctl", "list"], capture_output=True, text=True)
        lines = [line for line in res.stdout.splitlines() if "soundscape" in line.lower()]
        if lines:
            print("🟢 Soundscape LaunchAgent Status:")
            for l in lines:
                print(f"   {l}")
        else:
            print("⚪ Soundscape LaunchAgent is NOT loaded.")
    elif action == "start":
        clear_menubar_quit()
        if not os.path.exists(plist_path):
            print(f"❌ LaunchAgent plist not found at {plist_path}.")
            sys.exit(1)
        subprocess.run(["launchctl", "load", plist_path])
        print("✅ Soundscape background service started.")
    elif action == "stop":
        subprocess.run(["launchctl", "unload", plist_path])
        print("🛑 Soundscape background service stopped.")
    elif action == "restart":
        clear_menubar_quit()
        subprocess.run(["launchctl", "unload", plist_path])
        time.sleep(1)
        subprocess.run(["launchctl", "load", plist_path])
        print("🔄 Soundscape background service restarted.")
    elif action == "logs":
        log_file = os.path.expanduser("~/Library/Logs/Soundscape/soundscape.out.log")
        if os.path.exists(log_file):
            print(f"📜 Last 30 lines of {log_file}:\n")
            with open(log_file, "r") as f:
                lines = f.readlines()
                print("".join(lines[-30:]))
        else:
            print("No log file found.")

def main():
    parser = argparse.ArgumentParser(description="Soundscape: Dynamic live audio for coding agents")
    subparsers = parser.add_subparsers(dest="command")

    start_parser = subparsers.add_parser("start", help="Start the soundscape brain in foreground")
    start_parser.add_argument("--force", "-f", action="store_true", help="Force startup, ignoring previous menu bar quit")
    subparsers.add_parser("test-note", help="Send a MIDI chord to the current pad (does not initialize the sound bank)")
    subparsers.add_parser("test-stingers", help="Play all 4 lifecycle event stingers (Startup, Prompt, Complete, Termination)")
    gui_parser = subparsers.add_parser("gui", help="Open a Serum instrument window")
    gui_parser.add_argument("voice", nargs="?", choices=["pad", "plucks", "bass"], default="pad")
    subparsers.add_parser("mute", help="Mute Soundscape audio")
    subparsers.add_parser("unmute", help="Unmute Soundscape audio")
    subparsers.add_parser("quit", help="Quit Soundscape menu bar host (enters standby until new agent)")

    svc_parser = subparsers.add_parser("service", help="Manage an already-installed Soundscape LaunchAgent")
    svc_parser.add_argument("action", choices=["status", "start", "stop", "restart", "logs"], default="status", nargs="?")

    args = parser.parse_args()
    if args.command == "start" or args.command is None:
        cmd_start(args)
    elif args.command == "test-note":
        cmd_test_note(args)
    elif args.command == "test-stingers":
        cmd_test_stingers(args)
    elif args.command == "gui":
        cmd_gui(args)
    elif args.command == "mute":
        cmd_mute(args)
    elif args.command == "unmute":
        cmd_unmute(args)
    elif args.command == "quit":
        cmd_quit(args)
    elif args.command == "service":
        cmd_service(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()

