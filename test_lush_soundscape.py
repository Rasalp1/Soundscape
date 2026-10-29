#!/usr/bin/env python3
"""
Interactive Auditory Test: The Lush Synthesizer Soundscape in Serum 2
====================================================================
Configures Serum 2 into the lush soundscape architecture:
  • 9-voice Unison with 0.24 detune & 70% Blend
  • 100% Phase Randomization (no clicky transients)
  • Filter 1 warm ladder frequency respiration
  • Dual oscillator layering (Saw base + Shimmer air)
  • Textured Noise floor & Sub grounding
  • Internal Reverb & Delay cavernous wash (Macros 3 & 4)
  • Open Drop-2/Drop-4 extended modal chords (Cmaj9#11 Lydian -> Fmaj9 -> Am11 -> Gsus2)
  • Seamless cross-fading voice dissolves
"""
import sys
import os
import time
import math

sys.path.insert(0, os.path.abspath("brain"))
from soundscape.host_client import HostClient

def setup_lush_architecture(client: HostClient):
    print("\n🎛️  [1/3] PROGRAMMING SERUM 2 LUSH SOUNDSCAPE ENGINE...")
    
    # Global & Bus Volume
    client.set_param("Main Vol", 0.85)
    client.set_param("Bus 1 Vol", 0.85)
    
    # --- OSCILLATOR A (The Warm Harmonic Bed) ---
    client.set_param("A Enable", 1.0)
    client.set_param("A Level", 0.85)
    client.set_param("A Unison", 0.60)        # 9-10 Voices
    client.set_param("A Uni Detune", 0.25)    # Silky chorus spread
    client.set_param("A Uni Blend", 0.72)     # Anchored root center, shimmering wings
    client.set_param("A Uni Width", 1.0)      # Ultra-wide 180° stereo field
    client.set_param("A Rand Phase", 1.0)     # 100% phase randomization (analog voice cards)
    client.set_param("A Position", 0.25)      # Warm analog saw morph position
    
    # --- OSCILLATOR B (The Shimmer Air Layer) ---
    client.set_param("B Enable", 1.0)
    client.set_param("B Level", 0.45)         # Audible shimmer layer
    client.set_param("B Unison", 0.35)        # 5 Voices
    client.set_param("B Uni Detune", 0.16)    # Tighter detune for crystal clarity
    client.set_param("B Uni Blend", 0.65)
    client.set_param("B Uni Width", 1.0)
    client.set_param("B Rand Phase", 1.0)
    client.set_param("B Position", 0.50)
    
    # --- SUB & NOISE OSCILLATORS (Ground & Organic Texture) ---
    client.set_param("Sub Enable", 1.0)
    client.set_param("Sub Level", 0.50)       # Solid fundamental base
    client.set_param("Noise Enable", 1.0)
    client.set_param("Noise Level", 0.18)     # Sub-threshold organic air / tape hiss
    
    # --- FILTER 1 (Warm Analog Ladder Respiration) ---
    client.set_param("Filter 1 On", 1.0)
    client.set_param("Filter 1 Freq", 0.72)   # Open & warm (~2.5 kHz)
    client.set_param("Filter 1 Res", 0.18)    # Subtle analog resonance
    client.set_param("Filter 1 Drive", 0.15)  # Gentle saturation warmth
    client.set_param("Filter 1 Wet", 1.0)
    
    # --- INTERNAL SPATIAL FX & MACROS ---
    client.set_macro(1, 0.15)                 # Macro 1 = Tension / Drive (Low & Relaxed)
    client.set_macro(2, 0.45)                 # Macro 2 = Timbral Motion
    client.set_macro(3, 0.85)                 # Macro 3 = Serum Internal Reverb Bloom
    client.set_macro(4, 0.60)                 # Macro 4 = Cross Ping-Pong Delay Wash
    
    print("   ✓ Master volume & 9-voice unison detune configured")
    print("   ✓ Phase randomization set to 100% (zero transient click)")
    print("   ✓ Filter 1 warm lowpass & organic noise enabled")
    print("   ✓ Internal Reverb & Delay wet sends engaged")

def play_soundscape_journey(client: HostClient):
    print("\n🎹 [2/3] PLAYING LUSH OPEN MODAL CHORD PROGRESSION...")
    print("   (Listen to the slow beating frequencies, stereo spread & spatial tail)\n")
    
    # Open voicings spread across audible Octaves 3, 4, 5:
    # 1. Cmaj9#11 (Lydian - Floating Ethereal Wonder)
    # C3 (48), G3 (55), E4 (64), B4 (71), D5 (74), F#5 (78)
    chord_1 = [48, 55, 64, 71, 74, 78]
    
    # 2. Fmaj9 (Warm Expansion)
    # F3 (53), C4 (60), E4 (64), G4 (67), A4 (69), C5 (72), E5 (76)
    chord_2 = [53, 60, 64, 67, 69, 72, 76]
    
    # 3. Am11 (Deep Introspective Dorian Space)
    # A3 (57), E4 (64), G4 (67), C5 (72), D5 (74), G5 (79)
    chord_3 = [57, 64, 67, 72, 74, 79]
    
    # 4. Gsus2 / B -> Cmaj9 (Celestial Resolution)
    # B3 (59), G4 (67), A4 (69), D5 (74), G5 (79)
    chord_4 = [59, 67, 69, 74, 79]

    progression = [
        ("Cmaj9(#11) [Lydian]", chord_1, 7.5),
        ("Fmaj9 [Warm Expansion]", chord_2, 7.5),
        ("Am11 [Dorian Introspection]", chord_3, 7.5),
        ("Gsus2 / B [Celestial Resolution]", chord_4, 8.0),
    ]

    active_notes = []
    start_time = time.time()
    
    for idx, (name, chord, hold_sec) in enumerate(progression):
        print(f"   ▶ [{idx+1}/4] Playing {name} (Holding for {hold_sec}s)...")
        
        # Humanized gentle strum (30ms between notes)
        new_notes = []
        for n in chord:
            client.note_on(n, velocity=88)
            new_notes.append(n)
            time.sleep(0.030)
            
        # Cross-dissolve: let old chord hold for 0.7s into new chord before releasing
        time.sleep(0.7)
        for old_n in active_notes:
            client.note_off(old_n)
        active_notes = new_notes
        
        # Organic Incommensurate Drift Simulation during chord hold:
        # Modulate Filter Freq and WT Position smoothly like free-running 0.07Hz/0.11Hz LFOs
        sub_steps = int((hold_sec - 0.7) * 20)
        for s in range(sub_steps):
            elapsed = time.time() - start_time
            # Non-repeating coprime modulation: 0.07Hz WT Pos, 0.11Hz Filter Cutoff
            lfo_wt = 0.20 + (0.28 * (0.5 + 0.5 * math.sin(2 * math.pi * 0.07 * elapsed)))
            lfo_filter = 0.62 + (0.16 * (0.5 + 0.5 * math.sin(2 * math.pi * 0.11 * elapsed)))
            
            client.set_param("A Position", lfo_wt)
            client.set_param("Filter 1 Freq", lfo_filter)
            time.sleep(0.05)

    print("\n✨ [3/3] RELEASING KEYS -> REVERB & DELAY TAIL BLOOM...")
    print("   Allowing the 6-second cavernous tail to dissolve smoothly...")
    for n in active_notes:
        client.note_off(n)
    
    # Expand reverb bloom during decay
    for step in range(25):
        client.set_macro(3, 0.85 + (0.12 * (step / 25.0))) # Bloom to 0.97
        time.sleep(0.18)
        
    time.sleep(1.5)
    # Restore balanced macro
    client.set_macro(3, 0.75)
    client.all_off()
    print("✅ Auditory landscape test complete!\n")

def main():
    client = HostClient()
    if not client.connect():
        print("❌ Cannot connect to Soundscape host socket at /tmp/soundscape.sock.")
        print("   Make sure the Soundscape host is running ('./soundscape start' or Menu Bar App).")
        sys.exit(1)
        
    try:
        setup_lush_architecture(client)
        play_soundscape_journey(client)
    except KeyboardInterrupt:
        print("\nInterrupted by user. Silencing notes...")
        client.all_off()
    finally:
        client.close()

if __name__ == "__main__":
    main()

