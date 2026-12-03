# Soundscape

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform: macOS](https://img.shields.io/badge/platform-macOS-lightgrey.svg)](#requirements)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](#requirements)
[![Swift AU Host](https://img.shields.io/badge/Swift-Native%20AU%20Host-F05138.svg)](#documentation--source)
[![Serum 2.1.5 AU](https://img.shields.io/badge/Synth-Serum%202.1.5%20AU-7C3AED.svg)](#requirements)

Real-time generative ambient music driven by your coding-agent activity, rendered through three independently editable **Serum 2** instruments inside a native macOS Audio Unit menu-bar host.

🎧 **[Listen to the 32-second audio preview](assets/Soundscape-preview.m4a)**

---

## How it works

Soundscape watches local coding-agent sessions (**Claude Code**, **Codex**, and **Antigravity**) and translates session lifecycle events, token activity, and error/success tension into evolving harmony, timbre, and subtle musical cues.

### The three voices

| Voice | Role | Sound design |
|---|---|---|
| **Aurora** | Space pad | Three custom wavetables, 4 native LFOs, moving resonator clusters, octave shimmer, diffuse air, and a long hall reverb ([recipe](docs/SPACE_PAD_REVISION.md)) |
| **Prism** | Plucks & cues | Articulated harmonic glass with spectral movement, 2 native LFOs, and stereo echoes |
| **Root** | Bass | Restrained monophonic low foundation that tracks the generated harmony |

- **Native modulation + conductor macros:** Every patch includes a Serum modulation matrix and internal chorus/delay/reverb rack, plus four mapped macros (**Motion**, **Colour**, **Space**, **Air**). The conductor adds slow macro gestures on top of the native LFOs; touching a macro in Serum hands control of that macro back to you for that instance.
- **Stochastic composition:** Harmony, voicings, bass movement, phrase contours, rests, and timing are generated with a fresh random seed on each run (an explicit seed is supported in Python for replay and tests). Activity shapes density and colour; tension steers harmonic mode.

---

## Requirements

- **macOS** (Apple Silicon / Intel) with **Xcode Command Line Tools** (`swiftc`, `codesign`)
- **Python 3.10+** (standard library only; no `pip` dependencies required)
- **`zstd`** CLI (e.g. `brew install zstd`)
- An installed and licensed **Xfer Records Serum 2.1.5 AU** *(validated against 2.1.5; VST3 is not hosted)*

---

## Quick start

```bash
bash tools/build.sh
./soundscape start
```

`tools/build.sh` synthesizes the original wavetables, builds the machine-local `.aupreset` states, compiles the native Swift AU host (`bin/soundscape-host` and `bin/Soundscape.app`), and ad-hoc signs the app bundle.

> **Notes**
> - Re-run `bash tools/build.sh` if you move the repository directory.
> - Stop any running conductor and quit the host before launching a rebuilt binary.
> - Only one conductor or demo script should connect to the shared host at a time.

---

## Controls & CLI

Open any of the three live Serum 2 windows from the macOS menu bar (**Open Aurora · Pad**, **Open Prism · Plucks**, **Open Root · Bass**) or from the terminal:

```bash
./soundscape gui pad        # Open Aurora window
./soundscape gui plucks     # Open Prism window
./soundscape gui bass       # Open Root window
./soundscape mute           # Mute audio
./soundscape unmute         # Unmute audio
./soundscape quit           # Quit menu-bar host (standby until next agent session)
./soundscape test-stingers  # Audition session start, prompt, completion, and end cues
```

All three plugin windows can stay open simultaneously. The ambient bed continues while idle; use `./soundscape mute` or `./soundscape quit` for silence.

### Background service (optional)

If you run Soundscape via a macOS LaunchAgent (`~/Library/LaunchAgents/com.soundscape.engine.plist`), you can manage it with:

```bash
./soundscape service status
./soundscape service start
./soundscape service stop
./soundscape service restart
./soundscape service logs
```

---

## Verify & audition

```bash
# Run the unit test suite
python3 -m unittest discover -s tests -v

# Render a deterministic offline preview through Serum 2 (writes assets/Soundscape-preview.wav)
python3 tools/preview_plan.py
swift -module-cache-path /tmp/soundscape-swift-cache tools/render_preview.swift

# Verify native LFO modulation with no external automation
python3 tools/check_native_motion.py
```

Interactive examples (`demo_simulation.py`, `test_lush_soundscape.py`, `test_sound_design.py`) are also included—stop any running conductor before running them.

---

## Documentation & source

| File | Purpose |
|---|---|
| [Lush_Synthesizer_Soundscapes.md](Lush_Synthesizer_Soundscapes.md) | Sound-design reference: oscillators, filters, modulation, FX, and composition |
| [docs/SOUND_DESIGN_WORKFLOW.md](docs/SOUND_DESIGN_WORKFLOW.md) | Editing patches, rebuilding, auditioning, and troubleshooting |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Runtime architecture, IPC protocol, and Serum state integration |
| [docs/SPACE_PAD_REVISION.md](docs/SPACE_PAD_REVISION.md) | Current Aurora space-pad recipe |
| [AUDIT.md](AUDIT.md) | Historical findings and measured validation |
| [tools/build_sound_bank.py](tools/build_sound_bank.py) | Original harmonic spectra and WAV wavetable generator |
| [tools/native_patch.py](tools/native_patch.py) | LFO curves, modulation matrix, macro names, and internal FX |
| [brain/soundscape/sound_design.py](brain/soundscape/sound_design.py) | AU patch settings and macro gesture curves |
| [brain/soundscape/composer.py](brain/soundscape/composer.py) | Stochastic harmony, voice leading, and phrase generation |
| [brain/soundscape/conductor.py](brain/soundscape/conductor.py) | Event handling, cue scheduling, and live control loop |

---

## Privacy & local data

Soundscape runs **100% locally by default**:

- **Local transcript watching:** [agent_watcher.py](brain/soundscape/agent_watcher.py) tails recent session logs from `~/.claude/projects`, `~/.codex/sessions`, and `~/.gemini/antigravity/brain` strictly on your machine.
- **Optional external scoring:** [sentiment_jev.py](brain/soundscape/sentiment_jev.py) uses local regex heuristics by default. Only if you install `typesafe-sdk` **and** set `TYPESAFE_API_KEY` will up to 1,000 characters of agent output be sent to TypeSafe's API for tension scoring.
- **Local IPC:** The Unix domain socket and quit marker live under `~/.config/soundscape/` with `0700` directory / `0600` socket permissions.

---

## License

MIT — see [LICENSE](LICENSE).

*Xfer Records **Serum 2** is proprietary third-party software and is not included in this repository; you must provide your own licensed copy.*
