# Author, build and audition

[README](../README.md) · [Sound-design reference](../Lush_Synthesizer_Soundscapes.md) · [Architecture](ARCHITECTURE.md)

## Prerequisites

Use macOS with Xcode command-line tools, Python 3.10+, `zstd`, `rtk` (used by the
build script), and a licensed Serum 2.1.5 AU registered on the machine. The
expected component is `/Library/Audio/Plug-Ins/Components/Serum2.component`.
No Python third-party packages are required for the bank generator, preview
score or regression suite. Serum authorization must already work locally.

## Choose the editing surface

| Change | Edit | Rebuild / restart needed |
|---|---|---|
| Partial amplitudes, formant motion, frame count or waveform normalization | `tools/build_sound_bank.py` | Regenerate bank, then start a fresh conductor |
| Oscillator levels, unison, envelopes or initial filter | `brain/soundscape/sound_design.py:patch` | Start a fresh conductor |
| Wavetable scans, pitch drift, pan, tension response | `brain/soundscape/sound_design.py:modulation` | Start a fresh conductor |
| Voicings, motif, note density, cue notes or smoothing | `brain/soundscape/conductor.py` | Start a fresh conductor |
| Delay time/feedback, reverb type, graph or MIDI routing | `host/Sources/AudioEngineManager.swift` | Recompile and relaunch host, then conductor |
| Offline audition score / fixed effects settings | `tools/preview_plan.py` / `tools/render_preview.swift` | Regenerate score / rerender |

Keep reusable patch settings in `sound_design.py`, not copied into demo scripts.
Use exact names from `config/serum-parameters.json`. Envelope values are
normalized controls; verify timing by ear or measurement rather than relabelling
a number as seconds. Internal macros have no assigned destinations in this bank.

## Build and launch

From the repository root:

```bash
bash tools/build.sh
```

The build writes the three WAV tables, their local AU states, `bin/soundscape-host`
and `bin/Soundscape.app/Contents/MacOS/soundscape-host`. It does not replace an
already-running process, restart the service or generate a new preview.

For a clean live audition:

1. If using the existing LaunchAgent, run `./soundscape service stop`. For a
   foreground conductor, press Ctrl+C in its terminal.
2. Choose **Quit Soundscape** from the menu-bar host before relaunching a rebuilt
   binary. Stopping the Python service alone may leave the host running.
3. Run `./soundscape start`, or `./soundscape service start` for an already-installed
   LaunchAgent. Use only one conductor/demo at a time on the shared socket.
4. Use `./soundscape gui` to inspect Aurora, and `./soundscape mute` / `unmute` to
   control playback. Muting does not stop the arrangement or reduce synthesis work.

Service commands manage `~/Library/LaunchAgents/com.soundscape.engine.plist`;
this repository does not install that file. `service restart` restarts the service,
not necessarily an existing host. `service status` and `service logs` inspect it.

## Automated checks and offline preview

```bash
python3 -m unittest discover -s tests -v
python3 tools/preview_plan.py
swift -module-cache-path /tmp/soundscape-swift-cache tools/render_preview.swift
```

The score is generated into ignored `config/preview.json`. The renderer overwrites
`assets/Soundscape-preview.wav`: 32 s, stereo, 44.1 kHz float audio through actual
Serum instances and native effects. It rejects silence, sample peaks at or above
1.0, non-finite audio and a stalled offline renderer. Reported RMS is full-file
RMS, not LUFS; the peak check is sample peak, not an intersample true-peak test.
The existing preview measured approximately −6.8 dBFS peak and −22.3 dBFS RMS.

A sandbox may prevent access to the registered AU; run the render in an environment
permitted to load the installed plugin. Missing-file messages are failures to
investigate even if Serum produces fallback audio. A successful AU state assignment
alone does not prove the intended wavetable is sounding.

Listen to both calm and active sections, including chord departures and release
tails. Compare changes at similar perceived level. Check mono compatibility,
low-frequency clarity and whether increasing activity adds detail without masking
the pad. Follow with a longer live session to inspect dropouts, CPU use and fatigue.
No limiter is inserted automatically; preserve headroom when adding voices or gain.

## Live examples

Stop an existing conductor/service before running these examples. They configure
the shared host and play audible audio:

```bash
python3 test_lush_soundscape.py   # Current three-voice ambient arrangement
python3 test_sound_design.py     # Audition each authored patch separately
python3 demo_simulation.py       # Synthetic agent events through the conductor
./soundscape test-stingers       # Four lifecycle cue examples
```

The root-level `test_*.py` files are interactive demos, not assertions. The automated
suite lives in `tests/`. `./soundscape test-note` and the menu's test chord send MIDI
to the current pad instance without initializing the bank; they are routing checks.

`play_lush_soundscape.swift` is a compatibility launcher for the current offline
preview workflow. The checked-in `bin/play_lush_soundscape` is a historical binary
and is not built by `tools/build.sh`; do not use it to assess the current design.

## Troubleshooting

| Symptom | Check |
|---|---|
| Initialization cannot load Aurora/Prism/Root | Rebuild the bank, use the rebuilt host, confirm installed Serum is 2.1.5 |
| Missing wavetable or fallback sound | Rebuild after moving the checkout; verify the library base path and WAV file permissions |
| Patch write fails | Compare exact display name with the captured inventory; initialization requires acknowledgements |
| GUI changes have no effect on plucks/bass | GUI currently exposes Aurora only; edit the other roles in `sound_design.py` |
| A pad parameter no longer moves | Manual ownership lasts for that conductor object's lifetime; launch a fresh conductor |
| Session-end event does not silence audio | Expected: ambient playback continues; mute or stop the conductor |
| Cue occasionally absent | Global 1.5 s cooldown suppresses bursts; queue overflow can also drop telemetry |
| Rebuilt sound seems unchanged | Old host/conductor processes may still be running; relaunch both |
| Macro changes do not add space | Use host `set_fx`; there are no authored macro-to-effect mappings |

For a Serum upgrade, capture fresh INIT state and parameter metadata, inspect the
serialization and routing, then repeat state-load checks, the regression suite
and actual rendering. The normal build does not perform this compatibility work.
