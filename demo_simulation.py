#!/usr/bin/env python3
"""
Soundscape Demo Simulation
Simulates a real Claude Code session lifecycle:
1. Agent starts session
2. Idyllic smooth progress (Lydian mode, low tension)
3. Deep thinking & arpeggio speedup
4. Error occurs (panic / traceback -> Aeolian/Locrian mode, tritone stabs)
5. User issues '/review' command (arpeggio sweep)
6. Agent fixes bug & passes tests (Major triad fanfare, resolution)
"""
import sys
import os
import time

sys.path.insert(0, os.path.abspath("brain"))
from soundscape.host_client import HostClient
from soundscape.conductor import Conductor
from soundscape.cli import check_or_start_host

def run_simulation():
    client = HostClient()
    if not check_or_start_host(client):
        sys.exit(1)

    conductor = Conductor(client)
    conductor.start()
    
    print("=" * 60)
    print("🎬 Starting Soundscape Dynamic Audio Simulation...")
    print("=" * 60)

    # 1. Session Start
    print("\n[Step 1] Agent session starts...")
    conductor.handle_event({"type": "session_start", "session_id": "demo-sim"})
    time.sleep(2.5)

    # 2. Idyllic Progress
    print("\n[Step 2] Agent exploring codebase (Smooth & Idyllic, Lydian Mode)...")
    for _ in range(6):
        conductor.handle_event({
            "type": "agent_stream",
            "session_id": "demo-sim",
            "text": "Reading files and understanding architecture. System is clean and nominal.",
            "tokens": 25,
            "is_error": False,
            "is_success": False
        })
        time.sleep(0.8)

    # 3. High streaming activity
    print("\n[Step 3] Rapid code generation (Token velocity spike -> Arpeggiator accelerates)...")
    for _ in range(8):
        conductor.handle_event({
            "type": "agent_stream",
            "session_id": "demo-sim",
            "text": "Writing module implementations, functions, and data structures...",
            "tokens": 60,
            "is_error": False,
            "is_success": False
        })
        time.sleep(0.35)

    # 4. Critical Error!
    print("\n[Step 4] 💥 Test failure & compiler error encountered (Dissonant Mode + Error Stab)!")
    conductor.handle_event({
        "type": "agent_stream",
        "session_id": "demo-sim",
        "text": "AssertionError: test failed! Fatal compiler error in build pipeline. Panic at line 42.",
        "tokens": 15,
        "is_error": True,
        "is_success": False
    })
    time.sleep(3.0)

    # 5. User issues /review
    print("\n[Step 5] 🔍 User triggers '/review' command (Filter sweep & stinger)...")
    conductor.handle_event({
        "type": "command",
        "command": "/review",
        "session_id": "demo-sim"
    })
    time.sleep(2.5)

    # 6. Bug Fixed & Tests Passed
    print("\n[Step 6] ✨ Bug fixed! All tests pass (Resolution Chime & Fanfare)!")
    conductor.handle_event({
        "type": "agent_stream",
        "session_id": "demo-sim",
        "text": "Tests passed: 42 passed, 0 failed. Build verified clean and operational.",
        "tokens": 30,
        "is_error": False,
        "is_success": True
    })
    time.sleep(3.5)

    print("\n[Step 7] Session complete. Returning to gentle ambient drone.")
    conductor.handle_event({"type": "session_end", "session_id": "demo-sim"})
    time.sleep(2.0)

    conductor.stop()
    client.close()
    print("\n🎉 Simulation complete! Soundscape is fully operational.")

if __name__ == "__main__":
    run_simulation()

