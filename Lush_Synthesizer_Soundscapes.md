# Soundscape sound-design reference

This is the implemented sound design as of 2026-11-02. It supersedes the earlier
supersaw/“four vertical layers” proposal. For setup see [README](README.md);
for measurements and historical findings see [the audit](AUDIT.md).

## Musical intent

The soundscape has three complementary instruments: a slowly changing harmonic
bed, sparse articulated glass notes, and a stable low foundation. Richness comes
from spectral movement, register separation, common-tone harmony and space.
Increasing activity adds density and brightness. Increasing tension changes
harmonic colour and drive without replacing the whole sound with an alarm.

There is no separate threat instrument or shimmer processor. Tension is a control
signal affecting existing instruments. The upper octave in the pad supplies air;
the reverb is a conventional hall with no pitch-shifting feedback path.

## Instruments and signal path

| Channel / role | Name | Active oscillators | Unison per played note | Articulation |
|---|---|---|---|---|
| 0 / pad | Aurora | A at root register, quieter B one octave above | A: 5, B: 3 | Slow attack, sustained body, long release |
| 1 / pluck and cues | Prism | A only | A: 3 | Fast attack, decaying body, zero sustain |
| 2 / foundation | Root | A only | A: 1 | Soft onset and held low note |

Each row is a **separate Serum instance**. Channels in the host protocol select
instances; they do not turn a single Serum patch into a multitimbral instrument.
Root uses one oscillator voice and one held note; Serum's mono/legato mode is not
enabled. Oscillator C, sub and noise are disabled in every authored patch.

```mermaid
flowchart LR
    A[Aurora Serum AU] --> M[Main mixer]
    B[Prism Serum AU] --> M
    C[Root Serum AU] --> M
    M --> D[Filtered delay]
    D --> R[Large hall reverb]
    R --> G[Output gain and mute]
    G --> O[Audio output]
```

Within each Serum, active oscillators go through Filter 1 to Bus 1. The filter
uses the captured INIT type value `0.009345794`, wet `1.0`, resonance `0.12` and
initial drive `0.10`. Its type number is version-specific; it is not a portable
filter identifier. Effects are native host nodes shared by all three voices,
not per-instrument sends or Serum FX modules.

## Original wavetable construction

[`tools/build_sound_bank.py`](tools/build_sound_bank.py) generates all three
waveforms from sums of integer harmonics, with up to harmonic 48. Each table has
64 frames of 2,048 samples. Frames are mono, DC-free and individually normalized
to a peak of 0.85. Output is a 44.1 kHz, 32-bit float WAV with frame-size metadata.
The file's sample-rate header is not the musical note being played.

For harmonic number `h` and normalized frame position `p`:

| Table | Harmonic amplitude before frame normalization | Result |
|---|---|---|
| Aurora | `0.8 / h^1.7 + 0.14 * exp(-((h-(3+12p))/3.5)^2) / sqrt(h)` | Rolled-off string body with a broad formant moving through the spectrum |
| Prism | For `h` in `{1,2,3,5,8,13,21}`: `(0.5 + 0.5*cos(2πp+0.37h)^2) / h^1.5`; otherwise zero | Sparse, pitched glass with changing partial emphasis |
| Root | Odd `h`: `1/h^2.5`; even `h`: `0.12p/h^2` | Soft odd-harmonic foundation with subtle evolving even harmonics |

Each frame sums `amplitude * sin(2πhi/2048)`. These are harmonic waveforms;
Prism does not use inharmonic FM or physically modelled glass. Its first and last
frames match because its spectral weighting is cyclic. Intermediate frames vary.

The generated state places the same role-specific table in A, B and C; only the
oscillators enabled in the patch actually sound. Aurora A and B scan that table
independently. WAV files live in [`assets/wavetables`](assets/wavetables).

## Patch controls

[`brain/soundscape/sound_design.py`](brain/soundscape/sound_design.py) is the
source of truth. Values below are **normalized AU controls**, not seconds,
decibels, cents or Hz. No envelope-time conversion is assumed.

| Parameter | Aurora | Prism | Root |
|---|---:|---:|---:|
| Main Vol | 0.42 | 0.42 | 0.42 |
| Bus 1 Vol | 0.50 | 0.50 | 0.50 |
| A Level | 0.48 | 0.48 | 0.48 |
| B Level at initialization | 0.16 | Disabled | Disabled |
| A Unison | 4/15 (5 voices) | 2/15 (3 voices) | 0 (1 voice) |
| A Uni Detune | 0.12 | 0.12 | 0.12; no detuned companions |
| A Uni Width | 0.78 | 0.78 | 0 |
| A Rand Phase | 0.75 | 0.75 | 0 |
| Filter 1 Freq at initialization | 0.48 | 0.65 | 0.32 |
| Env 1 Attack | 0.54 | 0.08 | 0.38 |
| Env 1 Decay | 0.55 | 0.48 | 0.45 |
| Env 1 Sustain | 0.78 | 0 | 0.70 |
| Env 1 Release | 0.65 | 0.48 | 0.55 |

Aurora B has unison `2/15`, detune `0.09`, width `0.85` and octave `0.625`.
These settings bound oscillator cost more tightly than the old large stacks.
They are not a hard cap on total voices: chord changes and release tails can
increase concurrent voices. Headroom must be measured after changing patches.

## Continuous movement

`modulation(seconds, tension, flow)` produces normalized parameter targets.
The scheduler sends them at a nominal 25 Hz. The numbers multiplying time in
`sin(seconds * rate)` are **radians per second**, not Hz.

| Target | Motion / response |
|---|---|
| Aurora A WT Pos | Centre 0.42, amplitudes 0.23 and 0.08, periods approximately 57.6 s and 133.7 s |
| Aurora B WT Pos | Centre 0.52, amplitude 0.27, period approximately 88.5 s, phase offset 1.8 radians |
| Aurora A / B Fine | Centre 0.5, small normalized excursions 0.008 / 0.007 |
| Aurora Filter 1 Freq | `0.45 + 0.06*sin(0.083t) + 0.13*tension` |
| Aurora Filter 1 Drive | `0.10 + 0.16*tension` |
| Aurora B Level | `0.12 + 0.06*(1-tension)` |
| Prism A WT Pos | Centre 0.48, amplitude 0.31, period approximately 45.9 s |
| Prism Filter 1 Freq | `0.56 + 0.12*flow + 0.05*sin(0.19t)` |
| Prism A Pan | Centre 0.5, amplitude 0.17, period approximately 38.5 s |
| Root A WT Pos | `0.18 + 0.30*tension + 0.07*sin(0.053t)` |
| Root Filter 1 Drive | `0.08 + 0.18*tension` |

Use the exact `A WT Pos` / `B WT Pos` controls for wavetable scanning. `A Position`
is a different exposed parameter. The modulation is performed by the Python
conductor; these trajectories are not stored in Serum LFOs or its modulation
matrix. Loading an AU state without the conductor does not recreate this motion.

## Harmony and timing

The default root is MIDI 48, with a foundation held at MIDI 36. The constructor
accepts roots from 24 through 72, clamping values outside that range. Chords are
specified as semitone offsets from that root:

| Phrase | Calm offsets | Shadow offsets | Hold interval |
|---|---|---|---:|
| 1 | 0, 7, 14, 16, 23 | 0, 7, 14, 15, 22 | 16 s |
| 2 | 0, 9, 16, 19, 26 | 0, 8, 15, 19, 26 | 20 s |
| 3 | 0, 7, 12, 16, 21 | 0, 5, 12, 15, 22 | 16 s |
| 4 | 0, 7, 14, 19, 23 | 0, 7, 13, 20, 25 | 24 s |

At each chord boundary the conductor chooses Shadow when smoothed tension is
above 0.55, otherwise Calm. Menu labels are “Aeolian” and “Lydian”; the voicings
are authoritative and are not constrained by a runtime scale quantizer.
Common tones stay held. New tones enter 75 ms apart at randomized velocities
49–65. Departing tones release after a 1.5 s overlap, then follow their envelope.
The foundation stays on the root throughout; it does not follow each chord bass.

Prism follows chord indices `[0, 2, rest, 1, 3, rest, 2, 4]`, one octave above the
pad notes. Steps alternate approximately 460 ms and 400 ms. Token activity changes
note probability and velocity, not the step tempo: probability on a non-rest step
is `0.16 + 0.72*flow`. Therefore occasional plucks also occur while idle. The seeded
random source defaults to 17; live event timing and Serum phase randomization
mean identical seeds do not guarantee identical rendered audio.

## Agent response and cues

The local classifier estimates raw tension. The conductor smooths tension with
a 4 s time constant and flow with a 1.8 s time constant. Flow depends on token
velocity, with a decay beginning 2 s after the last stream event and a 5 s decay
time constant. Tension does not automatically decay with elapsed idle time.
The remote Jev path is disabled in the live conductor to avoid blocking its clock.

All cues play on Prism. Offsets below are relative to the configured root:

| Trigger | Offsets | Gesture |
|---|---|---|
| Session start | 12, 19, 26 | Rising open greeting |
| User prompt | 19, 26 | Two-note intake |
| Answer complete | 16, 23, 26, 31 | Extended upper resolution |
| Success | 19, 23, 26, 28 | Rising completion phrase |
| Session end / terminate | 24, 19, 14, 12 | Descending farewell |
| `/review` | 12, 16, 19, 23 | Ascending broken chord |
| Error | 12, 13 | Restrained semitone tension cue |
| `/clear` | 19, 12 | Descending fifth |
| `/test` | 12, 19 | Rising fifth |

Cue notes start 190 ms apart, last 650 ms before note-off, and use velocities
65, 68, 71, 74 as applicable. One global 1.5 s cooldown suppresses overlapping
notification bursts. This can suppress a cue even when its event was received.
Session end resets raw activity and tension but **does not stop the ambient bed**.
Use mute for silence or stop the conductor to end playback.

## Space, mix and manual control

The host delay is 430 ms with 28% feedback and a 4,200 Hz low-pass. It feeds the
native large-hall reverb. The live conductor sets delay wet mix to
`0.10 + 0.07*flow` and reverb wet mix to
`0.25 + 0.06*(1-flow) - 0.06*tension`. Host limits are 30% delay and 45% reverb.
These percentages are host wet/dry controls, not Serum macro values. There is no
explicit tempo sync, ping-pong routing, sidechain ducking or output limiter.

Mute acts after the effects. The musical clock and held notes continue so the
bed is present on unmute. The exposed Serum GUI is Aurora only. A reported manual
parameter change relinquishes that pad parameter from conductor automation for
the remainder of that Conductor object's lifetime. Start a fresh conductor to
restore automation. Manual gestures do not rewrite source settings or persist a
preset, and do not grant ownership of host effect mixes.

## Authoring and acceptance

Follow [the workflow](docs/SOUND_DESIGN_WORKFLOW.md) to change a spectrum, patch,
modulation or phrase. Run the regression suite and render a new audition before
judging a change. Listen for clear register separation, audible pluck transients,
smooth chord transitions, useful silence between gestures, stable low end and
room decay that leaves detail audible. Check several minutes of realtime use
for CPU load, dropouts and fatigue; the short offline render does not test those.

The current preset loader uses private Serum 2.1.5 AU state. The WAV tables are
separate reusable assets; `.aupreset` files do not contain the whole running
soundscape. See [architecture and compatibility](docs/ARCHITECTURE.md) for limits.
