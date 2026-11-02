# Soundscape

Generative ambient music driven by coding-agent activity, using three instances
of Serum 2 in a native macOS AU host.

**Listen:** [32-second Serum preview](assets/Soundscape-preview.wav).

The sound is authored in code: Aurora's moving-formant pad, Prism's harmonic
glass plucks, and Root's mono foundation use original 64-frame wavetables.
Independent envelopes, slow spectral motion, open voicings, restrained unison,
and a filtered delay/hall reverb create the arrangement. Agent activity changes
phrase density and timbre; cues play without changing the pad's envelope.

## Build and run

Requirements: macOS, Xcode command-line tools, Python 3.10+, `zstd` CLI, `rtk`, and an
installed/licensed Serum **2.1.5** AU. The current state adapter is validated
against that specific version. The existing host uses AU rather than VST3.

```bash
bash tools/build.sh
./soundscape start
```

The build regenerates wavetables and local AU states, compiles the Swift host,
and updates both binaries. Quit an already-running Soundscape host and stop an
existing conductor before launching the new build. Updating the files does not
replace a process already in memory. Rebuild after moving this checkout.

```bash
./soundscape gui          # Open the pad's Serum interface
./soundscape mute
./soundscape unmute
./soundscape service status
./soundscape service stop
./soundscape service start
```

Service commands operate an existing LaunchAgent; they do not install one.
The GUI currently exposes the pad instance. Its manually adjusted parameters
are relinquished for that conductor object’s lifetime; launch a fresh conductor
to restore automation. Pluck and bass settings live
in `brain/soundscape/sound_design.py`.

## Edit the sound

- `tools/build_sound_bank.py`: harmonic spectra and original wavetable generation.
- `brain/soundscape/sound_design.py`: patch parameters and continuous modulation.
- `brain/soundscape/conductor.py`: harmony, motifs, cue scheduling and event mapping.
- `host/Sources/AudioEngineManager.swift`: AU instances, MIDI and spatial processing.
- `config/serum-parameters.json`: parameter inventory captured from Serum 2.1.5.

AU values are normalized controls, not seconds or Hz. Wavetable files can also
be imported manually in Serum's AU/VST wavetable editor. Generated `.aupreset`
files are host state; they are not native `.SerumPreset` or VST preset files.

## Verify and render

```bash
python3 -m unittest discover -s tests -v
python3 tools/preview_plan.py
swift -module-cache-path /tmp/soundscape-swift-cache tools/render_preview.swift
```

The offline render writes `assets/Soundscape-preview.wav` without playing through
the speakers or changing the running host. It checks for silence, clipping and
non-finite audio. Root-level `test_*.py` files are current interactive listening demonstrations,
not the automated regression suite. Stop any existing conductor before running
them: they configure and play through the shared host.

See [AUDIT.md](AUDIT.md) for findings, validation evidence and remaining limits,
including the version-specific private preset-state adapter.

## Documentation

| Document | Purpose |
|---|---|
| [Sound-design reference](Lush_Synthesizer_Soundscapes.md) | Spectra, patch values, modulation, harmony, cues and mix |
| [Authoring workflow](docs/SOUND_DESIGN_WORKFLOW.md) | Editing, build/restart steps, auditions and troubleshooting |
| [Architecture](docs/ARCHITECTURE.md) | Scheduling, host protocol, state format and compatibility |
| [Audit](AUDIT.md) | Historical findings, measured results and validation limits |

The bed continues while idle and after session-end events. Token activity changes
pluck density and velocity rather than step tempo. Tension changes the existing
voices and selects darker harmony at chord boundaries. There is no independent
threat layer, pitch-shifted shimmer, mapped spatial macro or active remote Jev
classifier in the current conductor.
