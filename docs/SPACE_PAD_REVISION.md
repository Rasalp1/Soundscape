# Ambient Drone & Space Pad Architecture

This design crafts an expansive, warm, living ambient drone soundscape powered by Serum 2.

## 1. High-Cut Warm Dual Ladder Filtering
- Replaced bright bandpass filtering with dual warm lowpass ladder filters (`MG Low 12`).
- **Filter 1 Cutoff**: baseline 0.26 (~280 Hz) with binaural stereo spread (0.68) and gentle analog tape saturation drive (0.12).
- **Filter 2 Cutoff**: baseline 0.35 (~450 Hz) with binaural stereo spread (0.62).
- Both filters modulate with incommensurate coprime LFO frequencies (0.027 Hz, 0.013 Hz, and 0.021 Hz), breathing between warm dusk (~200 Hz) and soft dawn (~380 Hz) without any harsh treble peaks.

## 2. Ultra-Wide Multi-Voice Unison Stacking
- **Oscillator A (`Aurora`)**: 14 Voices (`13/15`), detune 0.32, center blend 0.72, full 180° panorama width 1.0, wavetable position unison spread (`A Uni WT Pos`) 0.72, 100% free-running analog phase randomization.
- **Oscillator B (`Halo`)**: 9 Voices (`8/15`), detune 0.24, center blend 0.75, width 1.0, wavetable spread 0.70, +1 Octave (+12 st) canopy shimmer.
- **Oscillator C (`Silk`)**: 11 Voices (`10/15`), detune 0.28, center blend 0.74, width 1.0, wavetable spread 0.72, silky atmospheric mid-body.
- Total unison count: **34 voices per note** (up to 136 stereo voices per 4-note chord) generating a massive, shimmering acoustic cloud.

## 3. Continuous Polyrhythmic Modulations
- **Dual Cutoff Breathing**: Composite respiratory LFOs gently cycle filter frequencies.
- **Binaural Stereo Offset Wander**: Filter 1 & 2 stereo widths breathe gently.
- **Unison Detune & Width Dynamics**: `A Uni Detune` (0.24-0.32), `A Uni Width` (0.88-1.0), `B Uni Detune`, and `C Uni Detune` oscillate slowly.
- **Wavetable Position Morphing**: Osc A, B, and C scan through their 64-frame additive wavetables at independent prime rates.
- **Analog Pitch Drift**: Micro-pitch drift $\pm 1.5$ cents across oscillators simulating analog tape wow & flutter.
- **Stereo Panorama Drift**: Oscillators drift slowly across the stereo stage.

## 4. Seamless Drone Continuity & Spatial Architecture
- **Held Common Tones**: Modal chords cross-dissolve with 2.5s release overlap.
- **Sub-Bass Pedal Drone**: Anchored root bass transitions strictly enforce single-voice monophony (previous bass note released immediately on transition; Root VST has Mono Toggle active and all native FX removed).
- **Master Spatial Bus**: Expansive large hall reverb (wet 45%-65%) and filtered tape delay (wet 20%-30%) breathing dynamically with tension and agent flow.

Restart the conductor (`./soundscape service restart`) to load the rebuilt bank. Offline preview (`assets/Soundscape-preview.wav`) renders using the validated Serum 2 AU engine.
