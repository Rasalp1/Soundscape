#!/usr/bin/env python3
"""
Test Sound Design: Programmatic Knob & Parameter Control in Serum 2
Directly modulates internal synth parameters from Python:
- Osc A Unison Voices
- Osc A Unison Detune
- Osc A Wavetable Position (A WT Pos / A Position)
- Filter 1 Cutoff & Resonance
- Macro Knobs
"""
import sys
import os
import time

sys.path.insert(0, os.path.abspath("brain"))
from soundscape.host_client import HostClient

def test_knobs():
    client = HostClient()
    if not client.connect():
        print("❌ Cannot connect to Soundscape host.")
        sys.exit(1)

    print("=" * 65)
    print("🎛️  PROGRAMMATIC SERUM 2 KNOB TWEAKING DEMO")
    print("=" * 65)

    # 1. Thin Lead -> Massive 16-Voice Super Unison
    print("\n[Demo 1] Modulating UNISON VOICES and DETUNE...")
    print("   -> Starting with 1 voice (thin/pure)...")
    client.set_param("A Unison", 0.0)      # 1 voice
    client.set_param("A Uni Detune", 0.1)  # Minimal detune
    client.set_param("A Level", 0.8)
    
    # Play chord
    notes = [48, 55, 60]
    for n in notes: client.note_on(n, velocity=90)
    time.sleep(1.2)

    print("   -> Cranking to MAXIMUM UNISON (SuperSaw Stack) + Wide Stereo...")
    # Serum A Unison ranges 0.0 to 1.0 (up to 16 voices)
    for v in [0.2, 0.4, 0.6, 0.8, 1.0]:
        client.set_param("A Unison", v)
        client.set_param("A Uni Detune", v * 0.7)
        client.set_param("A Uni Width", 1.0)
        time.sleep(0.3)

    time.sleep(1.0)
    for n in notes: client.note_off(n)
    time.sleep(0.5)

    # 2. Wavetable Position Sweep
    print("\n[Demo 2] Sweeping WAVETABLE POSITION (A Position)...")
    client.note_on(48, velocity=95)
    client.note_on(60, velocity=85)
    
    print("   -> Morphing wavetable from 0.0 -> 1.0...")
    for step in range(30):
        pos = step / 30.0
        client.set_param("A Position", pos)
        time.sleep(0.06)
        
    print("   -> Morphing back from 1.0 -> 0.0...")
    for step in range(30, 0, -1):
        pos = step / 30.0
        client.set_param("A Position", pos)
        time.sleep(0.06)

    client.note_off(48)
    client.note_off(60)
    time.sleep(0.5)

    # 3. Filter Cutoff & Resonance Sweep
    print("\n[Demo 3] Sweeping FILTER 1 CUTOFF and RESONANCE...")
    client.set_param("Filter 1 On", 1.0)
    client.set_param("Filter 1 Res", 0.65) # High resonance for acidic whistle
    
    chord = [60, 63, 67, 70] # Cm7
    for n in chord: client.note_on(n, velocity=90)
    
    print("   -> Sweeping Filter Cutoff from low (muffled) to high (screaming)...")
    for step in range(35):
        cutoff = 0.15 + (0.75 * (step / 35.0))
        client.set_param("Filter 1 Freq", cutoff)
        time.sleep(0.05)
        
    time.sleep(0.5)
    for n in chord: client.note_off(n)

    # Reset to balanced state
    client.set_param("A Unison", 0.4)
    client.set_param("A Uni Detune", 0.35)
    client.set_param("Filter 1 Res", 0.2)
    client.set_param("Filter 1 Freq", 0.8)

    client.close()
    print("\n✅ Sound design demo complete! All knobs manipulated directly from code.")

if __name__ == "__main__":
    test_knobs()
