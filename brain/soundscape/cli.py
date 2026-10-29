import sys
import os
import time
import subprocess
import argparse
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
    print("   • Mode: Lush Soundscape Pad (9-Voice Detune, Coprime LFO Respiration)")
    print("   • Listening to: Claude Code (~/.claude) & Codex (~/.codex)")
    print("   • Menu Bar Icon: Active in top macOS bar (Click to open Serum UI)")
    print("   • Press Ctrl+C to stop.\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping Soundscape...")
        watcher.stop()
        conductor.stop()
        client.close()
        print("Done.")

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

def cmd_gui(args):
    client = HostClient()
    if not check_or_start_host(client):
        print("❌ Could not connect to Soundscape host.")
        sys.exit(1)
    client.open_gui()
    print("✅ Opened Serum 2 GUI window.")

def main():
    parser = argparse.ArgumentParser(description="Soundscape: Dynamic live audio for coding agents")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("start", help="Start the soundscape brain and monitor agents")
    subparsers.add_parser("test-note", help="Send a test MIDI chord to Serum 2")
    subparsers.add_parser("gui", help="Open the Serum 2 synth interface window")

    args = parser.parse_args()
    if args.command == "start" or args.command is None:
        cmd_start(args)
    elif args.command == "test-note":
        cmd_test_note(args)
    elif args.command == "gui":
        cmd_gui(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()

