"""Three authored Serum voices. Values are normalized AU parameters (not seconds)."""
from pathlib import Path
import math

BANK = Path(__file__).resolve().parents[2] / 'config'


def patch(role):
    # Role 0: Aurora (The Lush Highcut Ambient Drone Pad)
    # Role 1: Prism (Soft Crystalline Counterpoint Pluck)
    # Role 2: Root (Deep Anchored Fundamental Bass Drone)
    if role == 0:
        settings = {
            'Main Vol': 0.45, 'Bus 1 Vol': 0.50,
            'A Enable': 1, 'B Enable': 1, 'C Enable': 1,
            'Sub Enable': 0, 'Noise Enable': 0,
            
            # --- OSC A (Warm Harmonic Bed: 14-Voice Unison) ---
            'A Level': 0.42,
            'A Unison': 13 / 15,          # 14 Voices (Massive Unison)
            'A Uni Detune': 0.32,         # Ultra-wide, warm chorus spread
            'A Uni Blend': 0.72,          # Fundamental anchor + detuned stereo wings
            'A Uni Width': 1.0,           # Full 180° panorama
            'A Uni WT Pos': 0.72,         # Wavetable position spread across unison voices
            'A Uni Warp': 0.58,
            'A Rand Phase': 1.0,          # 100% free-running analog phase randomization
            'A WT Pos': 0.28,
            'A Octave': 0.50,             # 0 st root fundamental
            'A Fine': 0.50, 'A Pan': 0.50,

            # --- OSC B (Halo Canopy Shimmer: 9-Voice Unison) ---
            'B Level': 0.22,
            'B Unison': 8 / 15,           # 9 Voices
            'B Uni Detune': 0.24,
            'B Uni Blend': 0.75,
            'B Uni Width': 1.0,
            'B Uni WT Pos': 0.70,
            'B Rand Phase': 1.0,
            'B WT Pos': 0.46,
            'B Octave': 0.625,            # +1 Octave (+12 st) canopy shimmer
            'B Fine': 0.50, 'B Pan': 0.50,

            # --- OSC C (Silk Atmospheric Mid-Body: 11-Voice Unison) ---
            'C Level': 0.28,
            'C Unison': 10 / 15,          # 11 Voices
            'C Uni Detune': 0.28,
            'C Uni Blend': 0.74,
            'C Uni Width': 1.0,
            'C Uni WT Pos': 0.72,
            'C Rand Phase': 1.0,
            'C WT Pos': 0.36,
            'C Octave': 0.50,
            'C Fine': 0.50, 'C Pan': 0.50,

            # --- DUAL WARM HIGHCUT FILTERS ---
            'Filter 1 On': 1, 'Filter 1 Type': 0.009345794, # Ladder Lowpass
            'Filter 1 Freq': 0.26,        # Deep warm high-cut cutoff (~280 Hz)
            'Filter 1 Res': 0.12,         # Gentle analog resonance
            'Filter 1 Drive': 0.12,       # Analog tape saturation
            'Filter 1 Stereo': 0.68,      # Binaural stereo cutoff offset
            'Filter 1 Wet': 1.0, 'Filter 1>BUS1': 1.0,
            'A>Filter Balance': 0,        # 100% to Filter 1
            'B>Filter Balance': 0.40,
            'C>Filter Balance': 0.40,
            
            'Filter 2 On': 1, 'Filter 2 Type': 0.009345794, # Secondary Warm Lowpass
            'Filter 2 Freq': 0.35,        # Secondary smooth high-cut
            'Filter 2 Res': 0.10,
            'Filter 2 Drive': 0.10,
            'Filter 2 Stereo': 0.62,
            'Filter 2 Wet': 0.60, 'Filter 2>BUS1': 1.0,
            'A>BUS1': 0, 'B>BUS1': 0, 'C>BUS1': 0, # Zero filter bypass

            # --- AMP ENVELOPE (Ambient Pad Swell & Dissolve) ---
            'Env 1 Attack': 0.68,         # ~3.2s slow oceanic swell
            'Env 1 Decay': 0.60,          # ~3.5s settling
            'Env 1 Sustain': 0.90,        # Continuous rich ambient drone bed
            'Env 1 Release': 0.80,        # ~8.5s cavernous dissolve
            'Env 1 Atk Curve': 0.65,

            # --- MACROS ---
            'Macro 1': 0.65, 'Macro 2': 0.35, 'Macro 3': 0.85, 'Macro 4': 0.60,
        }
    elif role == 1:
        # Prism (Pluck)
        settings = {
            'Main Vol': 0.36, 'Bus 1 Vol': 0.50,
            'A Enable': 1, 'B Enable': 1, 'C Enable': 0,
            'Sub Enable': 0, 'Noise Enable': 0,
            'A Level': 0.38, 'B Level': 0.12,
            'A Unison': 2 / 15, 'B Unison': 2 / 15,
            'A Uni Detune': 0.12, 'B Uni Detune': 0.09,
            'A Uni Width': 0.85, 'B Uni Width': 0.85,
            'A Fine': 0.50, 'B Fine': 0.50, 'A Pan': 0.50,
            'A Rand Phase': 0.80, 'B Rand Phase': 0.80,
            'A WT Pos': 0.45, 'B WT Pos': 0.54, 'B Octave': 0.625,
            'Filter 1 On': 1, 'Filter 1 Type': 0.009345794,
            'Filter 1 Freq': 0.42,
            'Filter 1 Res': 0.12, 'Filter 1 Drive': 0.10,
            'Filter 1 Wet': 1.0, 'Filter 1>BUS1': 1.0,
            'A>Filter Balance': 0, 'B>Filter Balance': 0,
            'Filter 2 On': 0,
            'A>BUS1': 0, 'B>BUS1': 0,
            'Env 1 Attack': 0.08, 'Env 1 Decay': 0.48,
            'Env 1 Sustain': 0.0, 'Env 1 Release': 0.52,
            'Macro 1': 0.60, 'Macro 2': 0.35, 'Macro 3': 0.45, 'Macro 4': 0.45,
        }
    else:
        # Root (Bass)
        settings = {
            'Main Vol': 0.42, 'Bus 1 Vol': 0.50,
            'Mono Toggle': 1.0,
            'A Enable': 1, 'B Enable': 0, 'C Enable': 0,
            'Sub Enable': 0, 'Noise Enable': 0,
            'A Level': 0.50, 'A Unison': 0, # Clean mono anchor
            'A Uni Detune': 0.0, 'A Uni Width': 0.0,
            'A Fine': 0.50, 'A Pan': 0.50, 'A Rand Phase': 0.0,
            'A WT Pos': 0.22,
            'Filter 1 On': 1, 'Filter 1 Type': 0.009345794,
            'Filter 1 Freq': 0.26,        # Deep warm sub lowpass
            'Filter 1 Res': 0.14, 'Filter 1 Drive': 0.15,
            'Filter 1 Wet': 1.0, 'Filter 1>BUS1': 0.0,
            'A>Filter Balance': 0, 'Filter 2 On': 0,
            'A>BUS1': 0,
            'Env 1 Attack': 0.42, 'Env 1 Decay': 0.45,
            'Env 1 Sustain': 0.85, 'Env 1 Release': 0.60,
            'Macro 1': 0.50, 'Macro 2': 0.30, 'Macro 3': 0.0, 'Macro 4': 0.15,
        }
    return settings


def initialize(host):
    for layer, name in enumerate(('Aurora', 'Prism', 'Root')):
        path = BANK / (name + '.aupreset')
        if not path.exists() or not host.load_state(path, channel=layer):
            raise RuntimeError(f'Cannot load {name}; build the sound bank and restart the rebuilt host.')
        for parameter, value in patch(layer).items():
            if not host.set_param(parameter, value, channel=layer, confirmed=True):
                raise RuntimeError(f'Connection lost programming {name}: {parameter}')
    host.set_fx(0.48, 0.24)


def modulation(seconds, tension, flow):
    """Continuous multi-rate polyrhythmic modulations (respiratory filter, stereo wander, WT morph, analog drift)."""
    targets = {}
    
    # --- LAYER 0: AURORA (Ambient Pad) ---
    # 1. Primary Filter Respiratory Breathing (0.027 Hz & 0.013 Hz):
    # Undulates between ~0.20 (dark velvety warmth) and ~0.34 (soft golden harmonics)
    lfo_filter = (0.65 * math.sin(seconds * 0.170)) + (0.35 * math.sin(seconds * 0.082))
    targets[0, 'Filter 1 Freq'] = max(0.18, min(0.46, 0.26 + 0.05 * lfo_filter + 0.08 * tension))
    
    # 2. Binaural Stereo Spread Drift (0.019 Hz):
    targets[0, 'Filter 1 Stereo'] = max(0.50, min(0.85, 0.68 + 0.06 * math.sin(seconds * 0.119)))
    targets[0, 'Filter 1 Drive'] = max(0.10, min(0.35, 0.14 + 0.12 * tension))

    # 3. Secondary Warm Lowpass Breathing & Binaural Modulation:
    lfo_filter2 = (0.60 * math.sin(seconds * 0.131 + 1.5)) + (0.40 * math.sin(seconds * 0.063))
    targets[0, 'Filter 2 Freq'] = max(0.22, min(0.52, 0.35 + 0.06 * lfo_filter2 + 0.07 * tension))
    targets[0, 'Filter 2 Stereo'] = max(0.45, min(0.80, 0.62 + 0.05 * math.sin(seconds * 0.087)))
    
    # 4. Incommensurate Wavetable Position Morphs (Osc A, B, C):
    targets[0, 'A WT Pos'] = max(0.15, min(0.65, 0.32 + 0.18 * math.sin(seconds * 0.071)))
    targets[0, 'B WT Pos'] = max(0.25, min(0.75, 0.48 + 0.20 * math.sin(seconds * 0.047 + 1.2)))
    targets[0, 'C WT Pos'] = max(0.20, min(0.68, 0.38 + 0.16 * math.sin(seconds * 0.093 + 2.5)))

    # 5. Living Breathing Unison Field (Detune & Stereo Width Dynamics):
    targets[0, 'A Uni Detune'] = 0.28 + 0.04 * math.sin(seconds * 0.053)
    targets[0, 'A Uni Width'] = 0.94 + 0.06 * math.sin(seconds * 0.037)
    targets[0, 'B Uni Detune'] = 0.21 + 0.03 * math.sin(seconds * 0.061 + 2.0)
    targets[0, 'C Uni Detune'] = 0.25 + 0.03 * math.sin(seconds * 0.043 + 4.0)
    
    # 6. Analog Micro-Pitch Drift / Tape Flutter (+/- 1.5 cents):
    targets[0, 'A Fine'] = 0.50 + 0.012 * math.sin(seconds * 0.23)
    targets[0, 'B Fine'] = 0.50 + 0.010 * math.sin(seconds * 0.31 + 1.0)
    targets[0, 'C Fine'] = 0.50 - 0.011 * math.sin(seconds * 0.19 + 2.3)
    
    # 7. Spatial Panorama Micro-Wander:
    targets[0, 'A Pan'] = 0.50 + 0.04 * math.sin(seconds * 0.11)
    targets[0, 'B Pan'] = 0.50 - 0.05 * math.sin(seconds * 0.13)
    targets[0, 'C Pan'] = 0.50 + 0.03 * math.sin(seconds * 0.09 + 1.7)
    
    # --- LAYER 1: PRISM (Pluck) ---
    targets[1, 'Filter 1 Freq'] = max(0.30, min(0.60, 0.42 + 0.08 * flow + 0.04 * math.sin(seconds * 0.19)))
    targets[1, 'A WT Pos'] = max(0.20, min(0.70, 0.45 + 0.20 * math.sin(seconds * 0.137 + 0.7)))
    targets[1, 'A Pan'] = 0.50 + 0.16 * math.sin(seconds * 0.163)

    # --- LAYER 2: ROOT (Bass) ---
    targets[2, 'A WT Pos'] = max(0.12, min(0.55, 0.22 + 0.16 * tension + 0.08 * math.sin(seconds * 0.053)))
    targets[2, 'Filter 1 Drive'] = max(0.10, min(0.35, 0.14 + 0.16 * tension))

    # --- MACROS ACROSS ALL LAYERS ---
    for layer in range(3):
        phase = seconds + layer * 11
        targets[layer, 'Macro 1'] = 0.58 + 0.12 * math.sin(phase * 0.19) + 0.12 * flow
        targets[layer, 'Macro 2'] = 0.22 + 0.32 * tension + 0.08 * math.sin(phase * 0.071)
        targets[layer, 'Macro 3'] = 0.0 if layer == 2 else ((0.85 if layer == 0 else 0.40) + 0.08 * math.sin(phase * 0.047) + 0.06 * (1 - flow))
        targets[layer, 'Macro 4'] = (0.60 if layer == 0 else 0.40) + 0.10 * math.sin(phase * 0.113) + 0.08 * flow

    return targets

