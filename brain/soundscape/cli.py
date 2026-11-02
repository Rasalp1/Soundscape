import sys
import os
import time
import subprocess
import argparse
import signal
from .host_client import HostClient
from .conductor import Conductor
from .agent_watcher import AgentWatcher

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
    client = HostClient()
    if not check_or_start_host(client):
        sys.exit(1)

    conductor = Conductor(client)
    watcher = AgentWatcher(on_event=conductor.handle_event)
    
    conductor.start()
    watcher.start()
    
    print("\n🎵 Soundscape is LIVE!")
    print("   • Synth Engine: Serum 2 (Native AU via AVAudioEngine)")
    print("   • Mode: Aurora pad / Prism plucks / Root foundation")
    print("   • Listening to: Claude Code (~/.claude) & Codex (~/.codex)")
    print("   • Menu Bar Icon: Active in top macOS bar (Click to open Serum UI)")
    print("   • Press Ctrl+C to stop.\n")

    def shutdown_handler(signum=None, frame=None):
        print("\nStopping Soundscape gracefully...")
        watcher.stop()
        conductor.stop()
        client.close()
        print("Done.")
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        shutdown_handler()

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
    client.open_gui()
    print("✅ Opened Serum 2 GUI window.")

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
        if not os.path.exists(plist_path):
            print(f"❌ LaunchAgent plist not found at {plist_path}.")
            sys.exit(1)
        subprocess.run(["launchctl", "load", plist_path])
        print("✅ Soundscape background service started.")
    elif action == "stop":
        subprocess.run(["launchctl", "unload", plist_path])
        print("🛑 Soundscape background service stopped.")
    elif action == "restart":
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

    subparsers.add_parser("start", help="Start the soundscape brain in foreground")
    subparsers.add_parser("test-note", help="Send a MIDI chord to the current pad (does not initialize the sound bank)")
    subparsers.add_parser("test-stingers", help="Play all 4 lifecycle event stingers (Startup, Prompt, Complete, Termination)")
    subparsers.add_parser("gui", help="Open the Aurora pad instance of Serum 2")
    subparsers.add_parser("mute", help="Mute Soundscape audio")
    subparsers.add_parser("unmute", help="Unmute Soundscape audio")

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
    elif args.command == "service":
        cmd_service(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()

