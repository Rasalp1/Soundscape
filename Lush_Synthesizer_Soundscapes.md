# Soundscape sound-design reference

**Aurora has since been redesigned:** see the [space pad revision](docs/SPACE_PAD_REVISION.md)
for its current spectra, oscillator balance, filtering and effects. Earlier numeric
Aurora settings below describe the previous revision.

Source settings are authoritative. See [workflow](docs/SOUND_DESIGN_WORKFLOW.md)
and [architecture](docs/ARCHITECTURE.md). This bank targets the installed Serum
2.1.5 AU; it is not a VST3 host or a native `.SerumPreset` exporter.

## Three complementary instruments

| Instrument | Oscillators | Character |
|---|---|---|
| Aurora | A: Aurora, 14 voices; B: Halo, 9 voices (+12 st); C: Silk, 11 voices | Warm harmonic bed, canopy shimmer, silky atmospheric mid-body |
| Prism | A: Prism, 3 voices; B: Halo, 3 voices an octave above | Articulated crystalline counterpoint |
| Root | A: Root, 1 voice; B/C disabled | Anchored low fundamental sub drone |

Aurora's oscillators create a massive 34-voice unison cloud per note with 100% phase randomization and wavetable position unison spreading (Uni WT Pos 0.70-0.72). Halo supplies octave shimmer; Silk provides diffuse mid-body air. Each instrument runs as a dedicated Serum instance with its own parameter space and amp envelopes.

## Original harmonic tables

`tools/build_sound_bank.py` creates five mono 32-bit float WAVs, each containing
64 frames of 2,048 samples and up to 64 integer harmonics. These are additive
synthesis, without sampled factory material. The file sample rate is 44.1 kHz.
Frame metadata tells Serum how to divide the WAV into cycles.

| Table | Spectral design |
|---|---|
| Aurora | Rolled-off string harmonics with two moving broad formant bands |
| Halo | Harmonics 1, 2, 3, 4, 5, 7, 9, 12, 16, 24 with rotating amplitudes and subtle phase motion |
| Silk | Broad upper-partial window with dispersed harmonic phases and little fundamental |
| Prism | Sparse harmonics 1, 2, 3, 5, 8, 13, 21 with moving emphasis |
| Root | Soft odd harmonics with a small, slowly changing even-harmonic contribution |

Each spectral path closes at its endpoints. Frames target RMS 0.30 with a peak
ceiling of 0.85; tests check DC, seam continuity, adjacent-frame movement, and
energy consistency. This controls scan loudness without flattening the spectra.
Serum remains responsible for oscillator playback and pitch-dependent processing.

## Routing, envelopes and headroom

Aurora routes through dual warm MG lowpass filters (MG Low 12) rather than harsh bandpass filtering. Filter 1 sits at normalized baseline cutoff 0.26 (~280 Hz) with binaural stereo offset (0.68) and gentle tape saturation drive. Filter 2 sits at 0.35 with stereo spread 0.62.

All following values are normalized AU controls, **not seconds or linear gains**:
main volume 0.45, bus volume 0.50, A level 0.42, B level 0.22, C level 0.28.
Unison detune is 0.32 (A), 0.24 (B), 0.28 (C) across a full 180° stereo panorama (Uni Width 1.0) with Uni Blend 0.72-0.75. Phase randomization (1.0) decorrelates attacks completely, eliminating transient clicks.

| Envelope control | Aurora | Prism | Root |
|---|---:|---:|---:|
| Attack | 0.68 | 0.08 | 0.42 |
| Decay | 0.60 | 0.48 | 0.45 |
| Sustain | 0.90 | 0 | 0.85 |
| Release | 0.80 | 0.52 | 0.60 |

Unison counts are per note. Long releases (0.80) and 2.5s cross-dissolving chord overlaps provide a continuous, unbroken ambient soundscape on the pad layer. The Root bass strictly plays only one note at once with mono voicing and immediate previous-note release on chord transitions.

## Native motion

`tools/native_patch.py` writes smoothed, asymmetric, free-running LFO curves into
Serum's modulation state. Aurora uses four rates: 0.047, 0.071, 0.019 and 0.113 Hz
(roughly 21, 14, 53 and 9 second cycles). Alternating curves have different shapes.
LFOs are mono, so harmonic voices share slow gestures while oscillator phases vary.

- LFO 1 scans A and moves the body filter.
- LFO 2 scans B in the opposing direction, moves its filter and pan, and varies chorus mix.
- LFO 3 slowly scans C and gently exchanges B/C level emphasis.
- LFO 4 pans C and adds a shallow secondary scan to A.

Prism and Root retain their two active LFOs at 0.31/0.17 Hz and 0.067/0.043 Hz.
Two additional curves are initialized but unrouted in those instruments. Aurora
has 18 matrix routes; Prism and Root have 12, including deliberately zero-depth
bass effect routes. Macro Motion scales every LFO route. Setting it to zero
removes matrix LFO movement; chorus and other effects may still evolve internally.

| Macro | Destinations |
|---|---|
| Motion | All native LFO route depths |
| Colour | Body cutoff and drive |
| Space | Delay and reverb wet levels, restrained on Root |
| Air | B level and upper filter cutoff; also C level on Aurora |

The conductor adds slower macro gestures at 25 Hz. Manual edits relinquish Python
ownership per instance/control; native modulation continues. WT base knobs need
not rotate when the internal matrix modulates them.

## Space

Aurora and Prism use native chorus, stereo delay, and hall reverb, while Root operates completely dry with all native FX removed. Chorus runs at
0.17 Hz with 7/11 ms delays, depth 3.4, feedback 8, and a 6.5 kHz filter. Base wet
levels are 20/8 for Aurora/Prism. Delay uses unsynchronized 375/500 ms taps,
feedback 24 and a 2.8 kHz filter, with base wet levels 8/15. Hall has predelay
18 ms, size 78, feedback 46, width 75, and base wet levels 18/16. These are
observed plain state values, distinct from normalized AU parameters.

A restrained shared host delay and room connect the ensemble. No pitch-shifting
shimmer or output limiter is used: the shimmer comes from authored harmonics.
Preserve headroom when editing levels, macro depths or overlapping voices.

The AU state contains tables, matrix and effects; runtime applies the normalized
oscillator/envelope recipe from `brain/soundscape/sound_design.py`. Both parts
are required. WAVs can be imported into Serum separately, but contain no routing,
modulation or effects. Xfer documents the oscillator and wavetable model in its
[Serum 2 manual](https://xferrecords.com/web-manual/serum-2/using-oscillators-and-filters).

## Stochastic composition

`Composer` uses fresh system entropy by default and logs its seed. Tests and the
preview supply explicit seeds. The seed reproduces musical decisions, not
necessarily identical audio: Serum phase randomization and realtime timing remain.

At each phrase boundary it chooses a new diatonic root degree, third-stack chord
and one or two seventh/ninth/eleventh extensions. It considers register variants,
rejects cramped/widely dispersed candidates, and balances nearest-tone voice
leading with random variation. Calm uses a Lydian scale; tension above .55 uses
Aeolian. Generated chord holds vary between 8.5 and 17.5 seconds. There is no fixed
four-chord playback cycle.

The default tonal root is MIDI 48. Bass follows each generated chord root in a
low register, with a short overlap when it changes. Common pad notes stay held;
new notes enter with varied strum spacing and velocities, and departing notes
release after 1.5 seconds. Note ownership prevents a shared note from being cut
off while another part still holds it.

Prism builds phrases of 7, 8, 11 or 12 steps, using nearby chord-degree motion,
rests, octave variation and a 60–96 pitch register. Intervals vary around 0.32,
0.43, 0.57 and 0.86 seconds with small timing deviations. Notes last 0.18–0.65 s.
Flow increases probability and velocity; occasional idle plucks remain.

## Agent events and cues

Local sentiment supplies tension, smoothed over a 4 s time constant. Flow smooths
over 1.8 s and decays after streaming stops. Remote Jev calls are disabled on the
clock. Tension does not automatically decay just because time passes.

Lifecycle cues retain recognizable intervals on Prism, over the generated bed:
startup `[12,19,26]`, prompt `[19,26]`, answer complete `[16,23,26,31]`, success
`[19,23,26,28]`, exit `[24,19,14,12]`, review `[12,16,19,23]`, error `[12,13]`,
clear `[19,12]`, test `[12,19]`. Offsets are semitones above the configured root.
Starts are 190 ms apart, note holds 650 ms, with a global 1.5 s cue cooldown.

Session end returns activity/tension toward idle but does not silence the bed.
Mute acts after all effects while the clock continues. Stop clears scheduled
notes and releases all three instruments.
