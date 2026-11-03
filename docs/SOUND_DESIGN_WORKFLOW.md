# Author, build and audition

[README](../README.md) · [Sound design](../Lush_Synthesizer_Soundscapes.md) · [Architecture](ARCHITECTURE.md)

## Editing surfaces

| Change | Source | Apply |
|---|---|---|
| Original harmonic spectra | `tools/build_sound_bank.py` | Rebuild bank; fresh conductor |
| Native LFO shapes/rates, matrix, named macros, filter type, Serum FX | `tools/native_patch.py` | Rebuild bank; fresh conductor |
| Oscillator/envelope settings | `brain/soundscape/sound_design.py:patch` | Fresh conductor |
| Slow macro gestures | `brain/soundscape/sound_design.py:modulation` | Fresh conductor |
| Generative harmony and phrases | `brain/soundscape/composer.py` | Fresh conductor |
| Events, cue gestures, scheduling | `brain/soundscape/conductor.py` | Fresh conductor |
| Windows, MIDI, host room, protocol | `host/Sources/` | Recompile, sign, quit/relaunch host and conductor |
| Audition score | `tools/preview_plan.py` | Regenerate score and render |

Keep patch recipes shared between demos and the conductor. Normalized AU values
and native-state plain units are different representations. Macro names may change
visually; automation resolves `Macro 1`–`Macro 8` through their stable AU addresses.

## Build and replace running code

Requirements: macOS, Xcode command-line tools, Python 3.10+, `zstd`, `rtk`, and a
licensed/registered Serum 2.1.5 AU. No additional Python packages are required.

```bash
bash tools/build.sh
```

This generates WAVs and local AU states, builds both host executables, then ad-hoc
signs `bin/Soundscape.app`. Signing the bundle after copying the executable is
required; an invalid signature can make macOS kill the host at launch.

1. Stop the current foreground conductor with Ctrl+C, or run
   `./soundscape service stop` for an existing LaunchAgent.
2. Quit the menu-bar host using **Quit Soundscape**.
3. Start `./soundscape start` or `./soundscape service start`.
4. Open `./soundscape gui pad`, `gui plucks`, and `gui bass` as needed.

Only one conductor or audible demo should run on the shared socket. Service
commands manage an existing `~/Library/LaunchAgents/com.soundscape.engine.plist`;
they do not install it. A service restart alone does not guarantee the host was
replaced. Startup rejects the old protocol instead of silently sending new
commands to it. On a lost host connection, restart to reload the bank.

## Verify movement and sound

```bash
python3 -m unittest discover -s tests -v
python3 tools/preview_plan.py
swift -module-cache-path /tmp/soundscape-swift-cache tools/render_preview.swift
python3 tools/check_native_motion.py
```

The ordinary preview writes `assets/Soundscape-preview.wav`. It uses a fixed
explicit composer seed for a repeatable musical comparison, unlike live startup.
The native-motion test creates temporary held-note renders with all external
parameter automation absent. It disables only the LFO-linked matrix routes for
the control render, keeping static macro mappings and effects settings the same. The isolated control
disables B/C and random A phase; modulation slots are discovered from the generated
state so new LFO routes cannot accidentally remain active in the control.

Check native LFO and matrix indicators inside each Serum window, plus moving
Motion/Colour/Space/Air macros. A base WT-position knob staying still is expected
when its motion comes from an internal modulation route. Native movement continues
when you manually hold a macro at a chosen value. Setting Motion to zero removes
all its LFO-linked contributions, while other patch processing remains.

The renderer uses isolated AU instances and does not change the running host or
play through the speakers. The OS must permit loading the installed plugin.
Missing-wavetable messages require investigation even if fallback audio appears.
A successful state assignment alone is not an acoustic test.

Listen for spectral movement, independent pluck transients, changing register and
phrase contours, smooth chord departures, stable bass and clear stereo space.
Check mono compatibility and several minutes of realtime CPU/dropout behaviour.
No output limiter is inserted; preserve headroom when editing gains or feedback.

## Audible examples and controls

With an existing conductor stopped:

```bash
python3 test_lush_soundscape.py
python3 test_sound_design.py
python3 demo_simulation.py
./soundscape test-stingers
```

These use the shared bank and host. Root-level `test_*.py` files are listening
demos; automated assertions live in `tests/`. The CLI/menu test chord sends MIDI
to the current pad without configuring the bank. `play_lush_soundscape.swift`
delegates to the current offline preview; `bin/play_lush_soundscape` is a historical
binary excluded from the current build.

Mute acts after the effects while the arrangement continues. Session end does not
silence the bed. Manual parameter ownership lasts for that conductor object's
lifetime and is isolated to the edited instance; start a fresh conductor to restore
all Python macro automation. Native LFOs do not depend on that ownership state.

## Troubleshooting

| Symptom | Check |
|---|---|
| No visible movement | Check native modulation indicators and macros; verify both host and conductor were restarted |
| Host dies immediately after build | `codesign --verify --verbose bin/Soundscape.app`; rebuild/sign the whole bundle |
| Startup says host is outdated | Quit the old menu-bar process and relaunch the rebuilt app |
| Plucks cannot be inspected | Open **Prism · Plucks** / `./soundscape gui plucks` |
| One macro stopped moving | It may be manually owned; its native destinations still work; restart conductor to restore automation |
| Missing tables / INIT sound | Rebuild after moving checkout; verify Serum library base path and installed version |
| Cue sometimes absent | Global 1.5 s cooldown suppresses bursts |
| Program stopped after host restart | Expected fail-fast connection handling; start fresh to reload all three patches |

Before a Serum upgrade, capture fresh INIT state and parameter metadata, inspect
the private schema, then repeat native-state, rendering and live checks. The normal
build does not perform version-migration work automatically.
