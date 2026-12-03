# Architecture and compatibility

[README](../README.md) · [Sound design](../Lush_Synthesizer_Soundscapes.md) · [Workflow](SOUND_DESIGN_WORKFLOW.md)

AgentWatcher polls local Claude Code/Codex JSONL files and feeds a bounded queue.
The conductor uses one monotonic clock and a timed-action heap. Composer supplies
stochastic harmony and phrases; a separate macro function supplies slow control
signals. HostClient sends newline-delimited JSON to `~/.config/soundscape/soundscape.sock`.

```mermaid
flowchart LR
    W[Agent events] --> C[Conductor and Composer]
    C --> I[Swift IPC host]
    I --> A[Aurora: native LFOs, matrix, filters, FX]
    I --> P[Prism: native LFOs, matrix, filters, FX]
    I --> B[Root: native LFOs, matrix, filters, FX]
    A --> M[Shared room and output gain]
    P --> M
    B --> M
```

## Timing and ownership

The Python clock is nominally 25 Hz, with up to 32 events drained per tick from
a 256-event queue. Overflow telemetry is dropped. It is not sample-accurate MIDI
scheduling. Native LFO processing lives inside Serum and does not depend on this
control-rate tick. Status is sent at approximately 2 Hz.

Held-note ownership is keyed by `(instance, pitch)`. Common pad tones sustain;
overlapping plucks/cues share a note until all owners release it. Manual parameter
ownership is also per instance. AU parameter observer originator tokens exclude
our writes from UI notifications, rather than relying on a short-lived KVO flag.
Each instance retains its own window and view controller. Repeated open requests
reuse the window; concurrent pending requests are coalesced.

## Startup, connection and commands

The host creates all three units and output routing before opening its socket.
The conductor requires protocol version 2, loads each bank state, waits for exact
parameter-write acknowledgements, then starts scheduling. Host version mismatch
fails explicitly. Socket writes are serialized; a dropped established connection
does not silently reconnect to an unconfigured INIT synth. The conductor exits
on failed automation delivery so a fresh start can reload its bank.

| Command | Behaviour |
|---|---|
| `ping` | Protocol version 2 and Serum identity |
| `inspect` | Instance names, window titles/visibility, mute state |
| `load_state` | Assign AU state to selected instance; check plugin state version |
| `set_param`, `get_param` | Exact parameter name on selected instance; writes normalized |
| `macro` | Set a mapped macro; canonical names resolve through stable AU addresses |
| `note_on`, `note_off`, `cc`, `all_off` | One AUv2 MIDI path into selected instance |
| `set_fx` | Shared host room wet mix; independent of internal Serum racks |
| `open_gui` | Open selected instance's window |
| `set_volume`, `mute` | Final output gain |
| `status` | Menu-bar telemetry |

The protocol's `channel` selects 0/Aurora, 1/Prism or 2/Root; default is 0.
`param_changed` notifications include the channel. The socket is restricted to
the current user. This is a local protocol, not a remote service API.

The menu's legacy “Blended Symphony / Focus Active Agent” switch changes a label
only; it does not alter conductor agent routing.

## State authoring

The captured `config/serum-init.aupreset` and `serum-parameters.json` come from
Serum 2.1.5. `tools/serum_state.py` reads/writes the observed XferJson envelope,
zstd-compressed CBOR and hash. Unsupported CBOR forms are rejected rather than
silently discarded. `native_patch.py` defines original LFO curves, matrix routes,
macro names, filter type and internal FX using observed schema fields.

The builder generates original harmonic WAV tables, sets wavetable references
and sample counts, configures native processor/controller state, and writes three
AU presets. The conductor subsequently applies normalized oscillator/envelope
settings. These files therefore contain native modulation and effects but still
need the patch configuration to reproduce the complete authored instrument.

This is a private **Serum 2.1.5-specific** state adapter, not an official scripting
SDK. Both template and runtime plugin versions are checked. The library base path
is `/Library/Audio/Presets/Xfer Records/Serum 2 Presets/Tables`; references depend
on checkout location. Rebuild after moving it. A plugin upgrade or different
library location requires fresh validation, not simply removing the guard.

AU state is not a native `.SerumPreset` or VST preset. The project hosts AU,
not VST3. WAVs can be imported separately, but do not include host composition,
macro automation or the three-instance routing.

## Validation boundaries

The regression suite covers control bounds, native state contents/round trips,
voice ownership, common tones, shutdown, fresh seeds, replay, harmonic/phrase
variation, instance-scoped manual control and rejection of outdated hosts.
`check_native_motion.py` renders a held note without external automation and
compares native LFO routes on/off. The ordinary preview uses seed 191 and fixed
8 s audition sections, plus shared-room mixes of 2% delay / 8% reverb.

The renderer finalizes WAV headers before reporting success and checks sample
peaks, silence, finite samples and rendering progress. Sample peak is not a
true-peak/intersample measurement; RMS is not LUFS. These checks do not establish
subjective quality, long-running CPU reliability, or complete watcher coverage.
