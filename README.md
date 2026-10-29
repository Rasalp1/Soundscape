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

### 2. Run the Dynamic Soundscape
Launch the watcher and music engine:
```bash
./soundscape start
```
*Tip: If the native host binary isn't running yet, `soundscape start` will automatically boot it in your macOS Menu Bar.*

### 3. Open Serum 2 Interface
To edit wavetables, filters, or presets directly in Serum 2:
- Either click **"Open Serum 2 Interface..."** in your macOS top menu bar item (`🎵 Soundscape`).
- Or run in terminal:
  ```bash
  ./soundscape gui
  ```

### 4. Run the Full Audio Simulation
Experience how the music morphs from idyllic discovery → token acceleration → syntax error breakdown → `/review` stinger → victory fanfare:
```bash
./demo_simulation.py
```

### 5. CLI Commands
- `./soundscape start`: Start live agent monitoring & music generation.
- `./soundscape test-note`: Send a test Cmaj7 chord to verify audio routing.
- `./soundscape gui`: Pop open the Serum 2 UI window.
- `./soundscape --help`: Show help options.

---

## Musical Mappings

| Agent State / Event | Tension Score | Musical Mode | Serum Macro Automations | Event Stinger |
|---|---|---|---|---|
| **Idyllic Progress / Exploring** | 0.00 – 0.20 | **Lydian** (Bright, mystical) | Cutoff wide open, warm reverb tail | Rising fourths chime |
| **Active Coding / Building** | 0.20 – 0.50 | **Major / Dorian** (Focused, steady) | Filter balanced, delay active | Arpeggio tracking token velocity |
| **Debugging / Struggle** | 0.50 – 0.75 | **Aeolian / Minor** (Tense, urgent) | Filter closing down, drive up | Subtle dissonances |
| **Test Failure / Panic / Crash** | 0.75 – 1.00 | **Locrian / Phrygian** (Dark, tritone) | Heavy distortion, tight low-pass | Low tritone brass stab |
| **`/review` Slash Command** | — | — | Resonant filter sweep | Rapid ascending flourish |
| **All Tests Pass / Victory** | Drops to 0.05 | Instant **Major 9th** resolution | Reverb bloom | Ascending major chime |

