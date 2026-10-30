#!/usr/bin/env python3
"""
Soundscape Vertical Layering Demonstration
==========================================
Demonstrates the video-game adaptive audio technique (Vertical Layering):
1. [Calm/Idle] Layer 1 (Harmonic Ground) breathes solo. Layer 2 & 3 are silent.
2. [Flow / Coding] Agent streams tokens -> Layer 2 (Flow Arp) smoothly crossfades in.
3. [Threat / Boss] Agent hits compile errors -> Layer 3 (Threat Layer) swells up seamlessly
   (Sub bass surges, filter saturates, chords pivot into Aeolian/Phrygian without interrupting tempo).
4. [User /review] Stinger flourish cuts through the mix.
5. [Resolution] Tests pass -> Threat Layer dissolves back to 0%, Shimmer & Reverb Bloom expand.
"""
import sys
import os
import time

sys.path.insert(0, os.path.abspath("brain"))
from soundscape.host_client import HostClient
from soundscape.conductor import Conductor
from soundscape.cli import check_or_start_host

def run_vertical_layer_demo():
    client = HostClient()
    if not check_or_start_host(client):
        sys.exit(1)

    conductor = Conductor(client)
    conductor.start()

    print("=" * 68)
    print("🎮 ADAPTIVE AUDIO: VERTICAL LAYERING DEMO")
    print("=" * 68)

    # 1. Session Startup Stinger
    print("\n[Phase 1: SESSION STARTUP] Rising greeting progression...")
    conductor.handle_event({"type": "session_start", "agent": "Claude Code", "session_id": "vertical-demo"})
    time.sleep(4.0)

    # 1b. User Prompt Intake Stinger
    print("\n[Phase 1b: USER CHAT PROMPT] User sends instructions...")
    print("   • Crisp crystalline prompt intake chime triggers...")
    conductor.handle_event({
        "type": "user_prompt",
        "agent": "Claude Code",
        "session_id": "vertical-demo",
        "text": "Refactor audio engine into 4 vertical adaptive layers"
    })
    time.sleep(2.5)

    # 2. Activity: Layer 2 crossfades in
    print("\n[Phase 2: FLOW LAYER EMERGES] Agent begins rapid code generation...")
    print("   • Watch Layer 2 (Flow Arp) smoothly fade in over 2 seconds...")
    for i in range(10):
        conductor.handle_event({
            "type": "agent_stream",
            "session_id": "vertical-demo",
            "text": "Writing high-speed algorithms, parser AST nodes, and data structures...",
            "tokens": 45,
            "is_error": False,
            "is_success": False
        })
        time.sleep(0.40)
    time.sleep(3.0)

    # 3. Crisis / Boss: Layer 3 swells in seamlessly
    print("\n[Phase 3: THREAT LAYER SWELLS] Agent hits compiler failure & broken tests!")
    print("   • Watch Layer 3 (Threat / Grit) swell in seamlessly like a boss approaching...")
    print("   • Sub-bass surges, filter drive saturates, chord progression darkens...")
    for i in range(6):
        conductor.handle_event({
            "type": "agent_stream",
            "session_id": "vertical-demo",
            "text": "AssertionError: compilation failed! Multiple test crashes, syntax panic.",
            "tokens": 15,
            "is_error": True,
            "is_success": False
        })
        time.sleep(1.0)
    time.sleep(4.5)

    # 4. User issues /review
    print("\n[Phase 4: /REVIEW STINGER] User intervenes with code review command...")
    conductor.handle_event({
        "type": "command",
        "command": "/review",
        "session_id": "vertical-demo"
    })
    time.sleep(3.5)

    # 5. Victory: Threat dissolves, Transcendence blooms
    print("\n[Phase 5: RESOLUTION & TRANSCENDENCE] Bug fixed! All tests pass.")
    print("   • Layer 3 (Threat) smoothly dissolves back to 0%.")
    print("   • Shimmer air layer & cavernous reverb bloom into wide spatial expanse...")
    conductor.handle_event({
        "type": "agent_stream",
        "session_id": "vertical-demo",
        "text": "All 42 unit tests passed cleanly. System verified operational.",
        "tokens": 25,
        "is_error": False,
        "is_success": True
    })
    time.sleep(4.0)

    # 5b. Agent Answer Complete Stinger
    print("\n[Phase 5b: ANSWER COMPLETE] Agent finishes generation and presents results...")
    print("   • Major 9th resolving cadence bloom triggers...")
    conductor.handle_event({"type": "answer_complete", "agent": "Claude Code", "session_id": "vertical-demo"})
    time.sleep(4.0)

    print("\n[Phase 6: SESSION TERMINATION] Session complete. Returning to peaceful ambient rest.")
    conductor.handle_event({"type": "session_end", "session_id": "vertical-demo"})
    time.sleep(3.0)

    conductor.stop()
    client.close()
    print("\n🎉 Vertical Layering demonstration complete!\n")

if __name__ == "__main__":
    run_vertical_layer_demo()
