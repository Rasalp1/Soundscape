#!/usr/bin/env python3
"""
Interactive Auditory Test: The Lush Ambient Drone Soundscape in Serum 2
======================================================================
Configures Serum 2 into the deep, warm ambient drone soundscape:
  • Massive Multi-Voice Unison Stacking:
      - Osc A: Warm Harmonic Bed (14-Voice Unison, 0.32 detune, 72% Blend, 100% Width, Uni WT Pos 0.70)
      - Osc B: Crystalline Canopy Shimmer (10-Voice Unison, 0.24 detune, 75% Blend, +1 Octave / +12 st)
      - Osc C: Atmospheric Mid-Resonance (12-Voice Unison, 0.28 detune, 74% Blend, Uni WT Pos 0.72)
  • 100% Free-Running Phase Randomization on all oscillators (zero clicky attack)
  • Deep High-Cut Lowpass Ladder Filter (sitting warm at ~280-380 Hz)
  • Continuous Multi-Rate Modulations:
      - Slow respiratory filter cutoff breathing (0.22 - 0.34)
      - Binaural filter stereo spread wander (0.58 - 0.72)
      - Coprime wavetable morphing across all 3 oscillators
      - Analog micro-cents pitch drift & tape flutter (A/B/C Fine)
      - Spatial stereo panorama wandering
  • Continuous Root & Fifth Drone Pedal (C2 + G2) with sustained modal harmonies
  • Long 16-second breathing cycles with generous 3-second cross-dissolve melts
  • Expansive Reverb & Delay spatial wash (Macros 3 & 4)
"""
import sys
import os
import time
import math

sys.path.insert(0, os.path.abspath("brain"))
from soundscape.host_client import HostClient

def setup_lush_architecture(client: HostClient):
    print("\n🎛️  [1/3] PROGRAMMING SERUM 2 AMBIENT DRONE ARCHITECTURE...")
    
    # Global & Bus Volume
    client.set_param("Main Vol", 0.88)
    client.set_param("Bus 1 Vol", 0.88)
    
    # --- OSCILLATOR A (The Warm Harmonic Bed - Fundamental Body) ---
    client.set_param("A Enable", 1.0)
    client.set_param("A Level", 0.55)
    client.set_param("A Unison", 0.85)        # 13-14 Voices (Massive Unison)
    client.set_param("A Uni Detune", 0.32)    # Wide, warm chorus spread
    client.set_param("A Uni Blend", 0.72)     # Center fundamental anchor with detuned stereo wings
    client.set_param("A Uni Width", 1.0)      # Ultra-wide 180° stereo field
    client.set_param("A Uni WT Pos", 0.70)    # Spread wavetable position across unison voices
    client.set_param("A Uni Warp", 0.58)      # Subtle warp spread across unison
    client.set_param("A Rand Phase", 1.0)     # 100% phase randomization (analog voice cards)
    client.set_param("A Position", 0.22)      # Warm analog saw morph position
    client.set_param("A Octave", 0.50)        # 0 st root fundamental
    client.set_param("A Warp", 0.0)           # Pure subtractive
    client.set_param("A Pan", 0.50)
    client.set_param("A Fine", 0.50)
    
    # --- OSCILLATOR B (The Crystalline Canopy Shimmer Layer) ---
    client.set_param("B Enable", 1.0)
    client.set_param("B Level", 0.30)         # Soft celestial shimmer
    client.set_param("B Unison", 0.65)        # 9-11 Voices
    client.set_param("B Uni Detune", 0.24)    # Silky crystalline detune
    client.set_param("B Uni Blend", 0.75)     # Solid center with shimmering wings
    client.set_param("B Uni Width", 1.0)
    client.set_param("B Uni WT Pos", 0.68)
    client.set_param("B Rand Phase", 1.0)
    client.set_param("B Position", 0.45)
    client.set_param("B Octave", 0.625)       # +1 Octave (+12 st) canopy shimmer
    client.set_param("B Warp", 0.0)
    client.set_param("B Pan", 0.50)
    client.set_param("B Fine", 0.50)

    # --- OSCILLATOR C (The Resonant Mid-Atmosphere & Harmonic Movement) ---
    client.set_param("C Enable", 1.0)
    client.set_param("C Level", 0.44)
    client.set_param("C Unison", 0.75)        # 11-13 Voices
    client.set_param("C Uni Detune", 0.28)    # Chorused lush stereo spread
    client.set_param("C Uni Blend", 0.74)
    client.set_param("C Uni Width", 1.0)      # Maximum stereo width
    client.set_param("C Uni WT Pos", 0.72)    # Spreads harmonic texture across stereo field
    client.set_param("C Rand Phase", 1.0)     # 100% phase randomization
    client.set_param("C Position", 0.35)      # Complementary harmonic wavetable morph
    client.set_param("C Octave", 0.50)        # 0 st complementary harmonic body
    client.set_param("C Warp", 0.0)
    client.set_param("C Pan", 0.50)
    client.set_param("C Fine", 0.50)

    # --- SUB & NOISE OSCILLATORS (Ground Floor & Organic Texture) ---
    client.set_param("Sub Enable", 1.0)
    client.set_param("Sub Level", 0.34)       # Clean mono bass anchor
    client.set_param("Sub Shape", 0.0)        # Pure sine wave
    client.set_param("Sub Octave", 0.375)     # -1 Octave (-12 st) deep sub anchor
    client.set_param("Noise Enable", 1.0)
    client.set_param("Noise Level", 0.07)     # Delicate organic tactile tape floor

    # --- FILTER 1 (Warm High-Cut Lowpass Ladder with Binaural Stereo Spread) ---
    client.set_param("Filter 1 On", 1.0)
    client.set_param("Filter 1 Type", 0.009345794) # Lowpass Ladder (Warm High-Cut)
    client.set_param("Filter 1 Freq", 0.28)   # Warm low-pass sitting low (~280-350 Hz)
    client.set_param("Filter 1 Res", 0.16)    # Gentle analog resonance
    client.set_param("Filter 1 Drive", 0.14)  # Warm saturation glue
    client.set_param("Filter 1 Stereo", 0.65) # Binaural stereo cutoff offset
    client.set_param("Filter 1 Wet", 1.0)
    client.set_param("Cutoff Rand", 0.0)

    # Route all oscillators through Filter 1 (zero high-frequency bypass)
    client.set_param("A>Filter Balance", 0.0) # 100% to Filter 1
    client.set_param("B>Filter Balance", 0.0) # 100% to Filter 1
    client.set_param("C>Filter Balance", 0.0) # 100% to Filter 1
    client.set_param("Sub Osc>Filter Balance", 0.0) # Sub to Filter 1
    client.set_param("Noise>Filter Balance", 0.0)   # Noise to Filter 1
    client.set_param("A>BUS1", 0.0)           # Do not bypass filter
    client.set_param("B>BUS1", 0.0)           # Do not bypass filter
    client.set_param("C>BUS1", 0.0)           # Do not bypass filter
    
    # --- AMP ENVELOPE (Env 1: The Ambient Pad Swell & Lingering Dissolve) ---
    client.set_param("Env 1 Attack", 0.65)    # ~2.8s slow majestic swell
    client.set_param("Env 1 Decay", 0.60)     # ~3.5s settling
    client.set_param("Env 1 Sustain", 0.88)   # Sustained drone body
    client.set_param("Env 1 Release", 0.76)   # ~7.5s cavernous tail dissolve
    client.set_param("Env 1 Atk Curve", 0.65) # Soft exponential swell
    
    # --- ROUTING MATRIX & SPATIAL FX MACROS ---
    client.set_param("Filter 1>BUS1", 1.0)
    client.set_param("Bus 1 Vol", 0.90)
    client.set_macro(1, 0.10)                 # Macro 1 = Tension / Threat (Calm & Pure)
    client.set_macro(2, 0.40)                 # Macro 2 = Timbral Center
    client.set_macro(3, 0.90)                 # Macro 3 = Reverb Bloom (90% wet cavernous space)
    client.set_macro(4, 0.62)                 # Macro 4 = Ping-Pong Delay Wash (62% cross-reflections)
    
    print("   ✓ Master volume & Tri-Oscillator architecture configured:")
    print("       • Osc A: 14-voice warm saw bed (Uni Blend: 72%, Detune: 0.32, WT Pos Spread: 0.70)")
    print("       • Osc B: 10-voice crystalline canopy (+12 st shimmer, Uni Blend: 75%)")
    print("       • Osc C: 12-voice atmospheric mid-resonance (Uni Blend: 74%, Detune: 0.28)")
    print("   ✓ Sub Octave (-12 st) & organic tape noise floor active")
    print("   ✓ Amp Envelope (2.8s attack swell, 7.5s release dissolve) active")
    print("   ✓ Phase randomization set to 100% on all 3 oscillators (zero click)")
    print("   ✓ Warm High-Cut Filter 1 (~300 Hz cutoff + 0.65 stereo spread) engaged")
    print("   ✓ Serum 2 Internal FX & Macro Modulation engaged")

def play_soundscape_journey(client: HostClient):
    print("\n🎹 [2/3] PLAYING LUSH AMBIENT DRONE SOUNDSCAPE...")
    print("   (Listen to the continuous root pedal drone, respiratory filter swells, and stereo width)\n")
    
    # Persistent Root Drone Foundation: C2 (36) + G2 (43)
    pedal_drone = [36, 43]
    print("   ▶ Starting continuous Root & 5th Bass Drone (C2 = 36, G2 = 43)...")
    for n in pedal_drone:
        client.note_on(n, velocity=85)
        time.sleep(0.060)

    # Ambient drone modal harmonies:
    # 1. Cmaj9#11 [Lydian Ethereal Wonder]
    chord_1 = [48, 55, 62, 64, 66, 71, 74] # C3, G3, D4, E4, F#4, B4, D5
    
    # 2. Fmaj9(add6)/C [Warm Oceanic Swell]
    chord_2 = [45, 53, 60, 64, 67, 69, 72, 76] # A2, F3, C4, E4, G4, A4, C5, E5
    
    # 3. Am9(11)/C [Dorian Introspective Space]
    chord_3 = [45, 52, 57, 60, 62, 67, 71, 76] # A2, E3, A3, C4, D4, G4, B4, E5
    
    # 4. Gsus2(add4)/C -> Cmaj7 [Luminous Resolution]
    chord_4 = [48, 55, 60, 62, 67, 69, 71, 74] # C3, G3, C4, D4, G4, A4, B4, D5

    progression = [
        ("Cmaj9(#11) [Lydian Ethereal Wonder]", chord_1, 14.0),
        ("Fmaj9(add6) / C [Warm Oceanic Swell]", chord_2, 14.0),
        ("Am9(11) / C [Dorian Introspective Space]", chord_3, 14.0),
        ("Gsus2(add4) / C [Luminous Celestial Resolution]", chord_4, 15.0),
    ]

    active_upper_notes = []
    start_time = time.time()
    
    for idx, (name, chord, hold_sec) in enumerate(progression):
        print(f"   ▶ [{idx+1}/4] Floating into {name} (Holding for {hold_sec}s)...")
        
        # Humanized gentle strum into new modal chord (40ms spacing)
        new_notes = []
        for n in chord:
            client.note_on(n, velocity=78)
            new_notes.append(n)
            time.sleep(0.040)
            
        # Generous 2.5s cross-dissolve: let old chord hold while new chord establishes
        time.sleep(2.5)
        for old_n in active_upper_notes:
            client.note_off(old_n)
        active_upper_notes = new_notes
        
        # Continuous Multi-Rate Modulations throughout chord hold:
        sub_steps = int((hold_sec - 2.5) * 20)
        for s in range(sub_steps):
            elapsed = time.time() - start_time
            
            # 1. Primary Filter Respiratory Breathing (0.027 Hz & 0.013 Hz):
            # Cutoff undulates smoothly between ~0.22 and ~0.34 (warm low-pass highcut)
            lfo_filter_breath = (0.65 * math.sin(2.0 * math.pi * 0.027 * elapsed)) + \
                                (0.35 * math.sin(2.0 * math.pi * 0.013 * elapsed))
            cutoff = 0.28 + (0.06 * lfo_filter_breath)
            
            # 2. Binaural Stereo Spread Wander (0.019 Hz):
            stereo_spread = 0.65 + (0.07 * math.sin(2.0 * math.pi * 0.019 * elapsed))
            
            # 3. Coprime Wavetable Position Morphs:
            lfo_wt_a = 0.22 + (0.24 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.021 * elapsed)))
            lfo_wt_b = 0.35 + (0.25 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.033 * elapsed)))
            lfo_wt_c = 0.25 + (0.28 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.011 * elapsed)))
            
            # 4. Analog Micro-Pitch Drift / Tape Flutter:
            drift_a = 0.50 + 0.014 * math.sin(2.0 * math.pi * 0.067 * elapsed)
            drift_b = 0.50 + 0.012 * math.sin(2.0 * math.pi * 0.089 * elapsed)
            drift_c = 0.50 + 0.015 * math.sin(2.0 * math.pi * 0.053 * elapsed)
            
            # 5. Spatial Panorama Micro-Wandering:
            pan_a = 0.50 + 0.05 * math.sin(2.0 * math.pi * 0.031 * elapsed)
            pan_b = 0.50 - 0.06 * math.sin(2.0 * math.pi * 0.041 * elapsed)
            pan_c = 0.50 + 0.04 * math.cos(2.0 * math.pi * 0.023 * elapsed)
            
            # Apply real-time parameters
            client.set_param("Filter 1 Freq", cutoff)
            client.set_param("Filter 1 Stereo", stereo_spread)
            client.set_param("A Position", lfo_wt_a)
            client.set_param("B Position", lfo_wt_b)
            client.set_param("C Position", lfo_wt_c)
            client.set_param("A Fine", drift_a)
            client.set_param("B Fine", drift_b)
            client.set_param("C Fine", drift_c)
            client.set_param("A Pan", pan_a)
            client.set_param("B Pan", pan_b)
            client.set_param("C Pan", pan_c)
            
            # Modulate Macro 2 (Timbral Center) with filter breath
            client.set_macro(2, 0.40 + 0.12 * lfo_filter_breath)
            time.sleep(0.050)

    print("\n✨ [3/3] RELEASING HARMONIES -> TAIL & PEDAL BLOOM...")
    print("   Allowing the upper harmonies to dissolve while pedal holds...")
    for n in active_upper_notes:
        client.note_off(n)
        
    # Reverb bloom expands into infinite tail
    for step in range(30):
        client.set_macro(3, 0.90 + (0.08 * (step / 30.0))) # Bloom to 0.98
        time.sleep(0.12)
        
    print("   Releasing pedal drone anchor into cavernous reverb tail...")
    for n in pedal_drone:
        client.note_off(n)
        
    time.sleep(3.5)
    # Restore balanced macro
    client.set_macro(3, 0.85)
    client.all_off()
    print("✅ Ambient drone soundscape journey complete!\n")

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

