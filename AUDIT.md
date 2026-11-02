# Sound engine audit — 2026-11-02

For the current specification see [the sound-design reference](Lush_Synthesizer_Soundscapes.md),
[architecture](docs/ARCHITECTURE.md), and [authoring workflow](docs/SOUND_DESIGN_WORKFLOW.md).
This audit records the rebuild and its validation rather than a separate patch recipe.

The repository had a functioning macOS AU host and agent-event feed, but the
claimed sound architecture was substantially ahead of its implementation.

| Finding | Consequence | Change |
|---|---|---|
| No authored or explicitly loaded wavetables | All oscillators depended on INIT/default content | Generate Aurora, Prism and Root from harmonic spectra and load their AU states |
| Macros were labelled as effects without matrix destinations; `setFX` was empty | Reverb/delay instructions produced no spatial processing on INIT | Actual host delay and hall reverb, with bounded wet levels |
| All musical layers shared one Serum instance and Env 1 | Plucks inherited pad attacks; cues changed the whole instrument | Three Serum instances with independent envelopes and voice budgets |
| Every MIDI event used both legacy and scheduled MIDI APIs | Risk of duplicate notes and releases | One AUv2 MIDI path |
| Crossfades retriggered common chord tones before releasing their previous occurrences | Notes could be cut off during transitions | Sustain common tones; reference-count overlapping cue/arp ownership |
| Three continuously automated, large unison stacks, sub on every chord voice | Expensive voice counts and muddy bass | Fixed 5/3-voice pad, 3-voice pluck, mono foundation; no polyphonic sub doubling |
| `Position` automation rather than the exposed `WT Pos` control | Wavetable scanning was not explicitly targeting WT position | Use exact `A WT Pos`/`B WT Pos` names from installed parameter inventory |
| Fuzzy parameter matching and write-only initialization | Wrong/missing controls could pass silently | Exact names and acknowledged initialization writes |
| Multiple sleeping threads and untracked cue threads | Races, late notes after shutdown, irregular timing | One monotonic scheduler with queued events and cancellable future notes |
| Two sleeps in the purported 25 Hz loop | Actual rate was approximately 12.5 Hz | One deadline-adjusted 40 ms loop |
| Startup exposed socket before plugin was ready | Configuration could be dropped | Open socket after all voices and effects are ready |
| Mute killed held notes | Unmute could lose the sustained bed | Final gain stage mutes tails while arrangement continues |

## Authored sound

Aurora uses a rolled-off harmonic string spectrum with a travelling formant.
Five detuned fundamental voices and three quieter octave voices provide width.
Prism uses sparse harmonic clusters with changing partial weights, a fast
attack and zero sustain. Root is a single-voice odd-harmonic wave with subtle even
partials, held below the harmony. All three tables contain 64 frames of 2048
samples, are peak-normalized to 0.85, and contain no DC offset.

Independent slow wavetable scans, small pitch drift, restrained panning, and
smoothed tension/flow controls animate the sound. Open five-note voicings leave
space for a syncopated eight-step motif. Events produce short pitched gestures
on the pluck voice, with a cooldown to prevent notification storms. A 430 ms
filtered delay feeds a hall reverb. These effects are in the host, not inside
Serum's empty FX rack. Macros are no longer advertised as imaginary FX routes.

## Evidence and limits

- Inspected the installed Serum 2.1.5 AU: 2,622 parameters; saved INIT state and
  parameter inventory in `config/`.
- Generated states successfully loaded in isolated Serum instances without
  missing-wavetable errors.
- Swift host compiled successfully.
- Seven deterministic tests pass (`python3 -m unittest discover -s tests -v`).
- Rendered `assets/Soundscape-preview.wav` through three actual Serum instances
  and native effects: 32 seconds, 44.1 kHz stereo, peak 0.458835 (~−6.8 dBFS),
  RMS 0.076897 (~−22.3 dBFS). The preview uses fixed 14% delay / 27% reverb wet mixes and 8 s chord sections.
  This is a programmed audition score, not a recording
  of a running agent session. Automated measurements do not substitute for
  subjective listening or a long-running realtime CPU/dropout test.

The AU preset-state adapter uses observed, private Serum 2.1.5 serialization.
It is explicitly version-pinned, not a supported Xfer scripting SDK. It replaces
only the INIT wavetable references/sample counts and recompresses the state.
Rebuild after moving the checkout because table references are relative to the
installed Serum library. Future Serum versions need revalidation. This repository
hosts AU, not VST3; a VST3 host is not implemented by this change. The WAV tables
can also be imported in Serum's VST version using its wavetable editor.

The remote Jev classifier is disabled on the scheduler path to avoid network
stalls. Deterministic local sentiment mapping remains. The agent watcher itself
and service installation are outside this sound-engine audit; no claim is made
that event ingestion or daemon recovery has been comprehensively hardened.

Reference: Xfer's [wavetable editor documentation](https://xferrecords.com/manual/serum-2/docs)
describes WAV import; private AU state manipulation is based on local inspection,
not that documentation.

The former standalone supersaw examples have been replaced with shared-patch
Python auditions and an offline-preview Swift launcher. The historical
`bin/play_lush_soundscape` executable is excluded from the current build workflow.
