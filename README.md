# Soundscape 🎵

> Real-time generative audio system for macOS that translates autonomous coding agent progress, sentiment, and struggle into live soundscapes powered by **Serum 2**.

---

## Architecture Overview

```
Claude Code / Codex Sessions (~/.claude, ~/.codex)
                   │
                   ▼ (Live JSONL Tailing & Hook Sniffer)
      [Soundscape Brain (Python)]
          ├── TypeSafe Jev Model & Deterministic Heuristics (Tension scoring)
          └── Generative Conductor (Modal shifting, Arpeggiator, Event Stingers)
                   │
                   ▼ (Unix Domain Socket /tmp/soundscape.sock)
      [Soundscape Host (Native Swift Menu Bar App)]
          ├── AVAudioEngine & CoreAudio (Zero-latency native audio)
          └── Serum 2 (AU Instrument .component) + Native GUI Window on click
```

---

## Quickstart

### 1. Requirements
- macOS (Apple Silicon or Intel)
- Serum 2 AU (`/Library/Audio/Plug-Ins/Components/Serum2.component`) — *Already verified on your system!*
- Python 3.10+
- Optional: `TYPESAFE_API_KEY` for advanced Jev System-1 non-autoregressive decision scoring (falls back to zero-latency deterministic heuristics automatically if not provided).

### 2. Run the Dynamic Soundscape (24/7 Background Service)
Soundscape is configured as a persistent macOS `LaunchAgent`. It starts automatically when you log in and keeps playing continuously in the background:
```bash
./soundscape service status    # Check service status
./soundscape service logs      # Tail recent logs
./soundscape service restart   # Restart background engine
./soundscape service stop      # Unload service
./soundscape service start     # Load service
```
*Tip: You can also run `./soundscape start` manually in the foreground at any time.*

### 3. Mute / Unmute & Menu Bar
Whenever you want silence, toggle mute without stopping the generative engine:
- **Menu Bar**: Click the waveform (`waveform`) in your top macOS menu bar and choose **"Mute Audio"** (icon switches to `speaker.slash`).
- **Terminal**: Run `./soundscape mute` and `./soundscape unmute`.

### 4. Open Serum 2 Interface
To edit wavetables, filters, or presets directly in Serum 2:
- Either click **"Open Serum 2 Interface..."** in your macOS top menu bar item (`🎵 Soundscape`).
- Or run in terminal:
  ```bash
  ./soundscape gui
  ```

### 5. Run the Full Audio Simulation
Experience how the music morphs from idyllic discovery → token acceleration → syntax error breakdown → `/review` stinger → victory fanfare:
```bash
./demo_simulation.py
```

### 6. CLI Commands
- `./soundscape test-stingers`: Play all 4 agent lifecycle event stingers (Startup, Prompt, Answer Complete, Termination).
- `./soundscape service status`: View background LaunchAgent status.
- `./soundscape mute` / `./soundscape unmute`: Toggle audio output.
- `./soundscape start`: Start live agent monitoring & music generation in foreground.
- `./soundscape test-note`: Send a test Cmaj7 chord to verify audio routing.
- `./soundscape gui`: Pop open the Serum 2 UI window.
- `./soundscape --help`: Show help options.

---

## Musical Mappings & Event Stingers

| Agent State / Event | Tension Score | Musical Mode | Serum Macro Automations | Event Stinger / Sound Cue |
|---|---|---|---|---|
| **Session Startup** | — | — | Reverb bloom to 80% | **Rising greeting progression** (Root -> 4th -> 5th -> Blooming Triad) |
| **User Prompt Sent** | — | — | Crisp high-pass shimmer | **Crystalline intake chime** (High dual-tone ping) |
| **Idyllic Progress / Exploring** | 0.00 – 0.20 | **Lydian** (Bright, mystical) | Cutoff wide open, warm reverb tail | Lush harmonic ground bed |
| **Active Coding / Building** | 0.20 – 0.50 | **Major / Dorian** (Focused, steady) | Filter balanced, delay active | Arpeggio tracking token velocity |
| **Agent Answer Complete** | — | **Major Pentatonic / 9th** | Long lingering release tail | **Major 9th resolving cadence bloom** |
| **Debugging / Struggle** | 0.50 – 0.75 | **Aeolian / Minor** (Tense, urgent) | Filter closing down, drive up | Subtle dissonances |
| **Test Failure / Panic / Crash** | 0.75 – 1.00 | **Locrian / Phrygian** (Dark, tritone) | Heavy distortion, tight low-pass | **Low tritone brass stab** |
| **`/review` Slash Command** | — | — | Resonant filter sweep | **Rapid ascending flourish** |
| **Session Termination / Exit** | — | — | Filter gentle rolloff | **Calming descending sunset cadence** |

