# Soundscape

Generative ambient music driven by coding-agent activity, using three independently
editable Serum 2 instruments in a native macOS AU host.

[Listen to the 32-second preview](assets/Soundscape-preview.wav).

- **Aurora:** three-layer space pad: moving resonator clusters, octave shimmer,
  diffuse air, and a long, prominent hall. See [latest recipe](docs/SPACE_PAD_REVISION.md).
- **Prism:** articulated harmonic glass with spectral movement and stereo echoes.
- **Root:** restrained low foundation that follows the generated harmony.

Aurora uses three distinct custom tables and four native LFOs; Prism and Root
use two active LFOs each. Every patch includes a modulation matrix and a Serum chorus,
delay and hall-reverb rack. Four mapped macros—**Motion, Colour, Space, Air**—shape
the sound. The conductor adds slow macro gestures above the native modulation.

Harmony, voicings, bass movement, phrase contours, rests, articulation and timing
are generated with a fresh random seed each run. Musical constraints keep the
result coherent; an explicit seed is available in the Python API for replay/tests.
Agent activity changes density and colour, while tension steers the harmonic mode.

## Build and run

Requirements: macOS, Xcode command-line tools, Python 3.10+, `zstd`, `rtk`, and an
installed/licensed **Serum 2.1.5 AU**. The state adapter is validated against that
version; this repository does not implement a VST3 host.

```bash
bash tools/build.sh
./soundscape start
```

The build generates the original wavetables and AU states, compiles both host
binaries, and signs the app bundle. Rebuild after moving the checkout. Stop an
existing conductor and quit the host before launching a rebuilt version; files
on disk do not replace code already running. Only one conductor/demo should use
the shared host at a time. An outdated host is rejected during initialization.

## View and control every instrument

Use the menu-bar **Open Aurora · Pad**, **Open Prism · Plucks**, and **Open Root ·
Bass** entries, or:

```bash
./soundscape gui pad
./soundscape gui plucks
./soundscape gui bass
./soundscape mute
./soundscape unmute
```

All three windows can stay open. Native LFO modulation appears in Serum's matrix
and modulation indicators; an LFO does not necessarily move the base knob value.
Macro gestures are visible as moving macro controls. Editing a macro in one
instance relinquishes conductor automation for that macro in that instance until
a fresh conductor starts. The patch's internal LFOs continue running.

```bash
./soundscape service status
./soundscape service stop
./soundscape service start
./soundscape service logs
```

These commands manage an existing LaunchAgent; they do not install one. A service
restart alone may leave the old host running. The ambient bed continues while
idle and after session-end cues; mute or stop for silence.

## Verify and audition

```bash
python3 -m unittest discover -s tests -v
python3 tools/preview_plan.py
swift -module-cache-path /tmp/soundscape-swift-cache tools/render_preview.swift
python3 tools/check_native_motion.py
```

The preview uses actual Serum instances offline. The native-motion check compares
a held note with LFO routes enabled/disabled and no external automation. Interactive
examples are `test_lush_soundscape.py`, `test_sound_design.py`, `demo_simulation.py`
and `./soundscape test-stingers`; stop an existing conductor before running them.

## Documentation and source

| Document / source | Purpose |
|---|---|
| [Sound-design reference](Lush_Synthesizer_Soundscapes.md) | Oscillators, filters, native modulation, effects and composition |
| [Authoring workflow](docs/SOUND_DESIGN_WORKFLOW.md) | Editing, rebuilds, auditioning and troubleshooting |
| [Architecture](docs/ARCHITECTURE.md) | Runtime, protocol and version-specific state integration |
| [Audit](AUDIT.md) | Historical findings and measured validation |
| [Native patch](tools/native_patch.py) | LFO curves, matrix, macro names and internal FX |
| [Sound bank generator](tools/build_sound_bank.py) | Original harmonic spectra and WAV generation |
| [Sound controls](brain/soundscape/sound_design.py) | AU patch settings and macro gestures |
| [Composer](brain/soundscape/composer.py) | Stochastic harmony, voice leading and phrases |
| [Conductor](brain/soundscape/conductor.py) | Event handling and scheduling |

AU parameters are normalized controls, not seconds/Hz. The native state builder
uses observed plain units. `.aupreset` files are version-specific AU host state,
not native `.SerumPreset` or VST preset files. Original WAV tables are reusable
separately; they do not contain the whole soundscape.
