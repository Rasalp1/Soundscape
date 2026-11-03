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

## First rebuild (historical)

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

## First-rebuild evidence (historical)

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
It is explicitly version-pinned, not a supported Xfer scripting SDK. The first rebuild replaced INIT wavetable references/sample counts; the native
modulation revision also authors LFOs, matrix routes, filters, macros and FX.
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

## Native modulation and generative revision — 2026-11-02

The reported stationary sound was reproduced against the running host: six
`A WT Pos` samples over two seconds were all `0.56395525`. The saved Aurora state
had zero internal modulation routes. Logs showed the previous conductor still
executing removed `_play` code, with socket failures, despite rebuilt files on
disk. The rebuilt host also failed to launch due to an invalid app-bundle
signature. These were runtime deployment failures as well as missing native
patch movement; the earlier offline preview did not establish live behaviour.

Changes in this revision:

- Two native free-running LFOs and 12 matrix routes per instrument, including
  Motion-scaled wavetable, cutoff, pan and chorus movement.
- Real mapped Motion / Colour / Space / Air macros, with stable address aliases
  so renaming them in Serum does not break canonical automation names.
- A second active filter path for upper oscillator B; native chorus, stereo delay
  and hall reverb on each instrument. The host room is reduced to a subtle wash.
- Generated diatonic roots, extended voicings, register choices, moving bass,
  phrase lengths, rests, note durations and timing; fresh entropy by default.
- Independent Aurora, Prism and Root windows plus instance-scoped UI notifications.
- AU observer originator tokens instead of KVO write-flag timing; this prevents
  programmatic writes from claiming manual ownership through delayed callbacks.
- Protocol version check, serialized socket lifecycle, and explicit failure on
  dropped connections instead of continuing against a fresh unconfigured host.
- App-bundle signing added to the build, followed by an actual host/service restart.
- WAV writer finalization fixed so offline artifacts have valid RIFF lengths.

Validation:

- Serum 2.1.5 round-tripped both LFO curves/rates, all inspected matrix mappings,
  bandpass Filter 2, and the internal chorus/delay/reverb rack.
- Twelve regression tests pass, including native state, variation across 300
  generated harmonies, explicit-seed replay, fresh entropy, manual ownership and
  outdated-host rejection.
- A held-note native-LFO A/B render uses no Python automation and disables only
  LFO-linked routes in its control render; static macro routes remain unchanged.
  Measured relative RMS difference: `0.6308`, exceeding the `0.03` regression threshold.
- Regenerated 32 s audition: sample peak `0.3524661` (~−9.1 dBFS), RMS
  `0.05892296` (~−24.6 dBFS), with finalized headers and no clipping/non-finite
  samples. The score uses composer seed 191, 8 s audition sections and a fixed
  host room; live phrases use fresh seeds and variable durations.
- After restarting the actual service, measured Motion macro samples changed on
  all instances: Aurora `.5991 → .6237`, Prism `.6663 → .6939`, Root `.5207 → .5481`.
- Host inspection confirmed all three windows visible with distinct titles:
  Aurora · Pad, Prism · Plucks, and Root · Bass. Playback was unmuted.

The active patches now contain native modulation and FX; descriptions above of
empty FX racks, fixed progressions and the first preview levels are historical.
The current specification is the linked sound-design reference. Long-duration
realtime performance and subjective listening remain separate from these checks.


## Sound-design revision — 2026-11-03

Audit of the working tree found these limitations in the synthesis path:

- Every oscillator in a patch loaded the same table; C was disabled. Complementary
  spectra and independent air motion were missing despite multiple oscillators.
- Aurora used one moving formant and two LFOs. Its spectrum lacked independent
  upper harmonic detail and a longer evolution cycle.
- Frame-by-frame peak normalization could change perceived energy while scanning;
  Aurora and Root did not close their table endpoints.
- The native motion check hard-coded six routes, which would miss new LFO routes.
- The integration is Serum 2.1.5 AU, not VST3. Runtime control settings are applied
  after loading the generated AU state, so the state alone is not a complete patch.

Implemented five additive tables, distinct Aurora/Halo/Silk oscillator assignments,
four-rate pad motion, bounded level breathing, a softer/slower pad envelope,
rebalanced parallel filters, and more spacious native effects. Root remains centered.
The motion check discovers LFO slots and isolates A for a controlled comparison.

Validation: 16 unit tests pass, including five-table DC/peak/energy/seam checks and
three-oscillator routing coverage. Actual installed Serum rendered the 32-second
preview: peak 0.25704938 (about -11.8 dBFS), RMS 0.04258371. Held-note native-motion
A/B without conductor automation gives relative RMS difference 0.5118. These
measurements demonstrate audio output and native movement, not a listening-quality
score. An isolated C-only render also passed: peak 0.00400924, RMS 0.00098641.
The first isolated render exposed an overly quiet air layer; its level and filter
were adjusted before the final ensemble render. Extended real-time CPU, mono listening and aesthetic audition remain manual
checks. Loading the AU required running the renderer outside the macOS sandbox.
