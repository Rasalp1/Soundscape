import time
import math
import random
import threading
from typing import Dict, Any, List
from .host_client import HostClient
from .sentiment_jev import TensionClassifier

class Conductor:
    """
    Adaptive Music Conductor with 4 Vertical Layers:
    ================================================
    Layer 1: The Harmonic Ground (Continuous lush modal chords with cross-dissolve & coprime LFO drift)
    Layer 2: The Flow Layer (Arpeggiator & pulse that fades in/out based on token streaming velocity)
    Layer 3: The Threat/Crisis Layer (Distortion, tritone sub-bass, filter bite that swells with tension)
    Layer 4: The Transcendence Layer (Shimmer air & cavernous reverb bloom on success/idle peace)
    """

    # Ambient drone open modal progressions with grounded pedal drone roots
    IDYLLIC_PROGRESSION = [
        ("Cmaj9(#11) [Lydian Ethereal Wonder]", [48, 55, 62, 64, 66, 71, 74], 16.0),
        ("Fmaj9(add6) / C [Warm Oceanic Swell]", [45, 53, 60, 64, 67, 69, 72, 76], 16.0),
        ("Am9(11) / C [Dorian Introspective Space]", [45, 52, 57, 60, 62, 67, 71, 76], 16.0),
        ("Gsus2(add4) / C [Celestial Luminous Resolution]", [48, 55, 60, 62, 67, 69, 71, 74], 18.0)
    ]

    TENSE_PROGRESSION = [
        ("Cm9 [Aeolian Shadow Drone]", [48, 55, 58, 63, 67, 70, 74], 15.0),
        ("Abmaj7(#11) / C [Phrygian Dread Swell]", [44, 48, 55, 60, 62, 67, 68, 74], 15.0),
        ("Fm11 / C [Dark Gravitational Pull]", [41, 48, 53, 60, 63, 65, 70], 15.0),
        ("Dbmaj7(#11) / C [Tritone Crisis Horizon]", [41, 48, 49, 56, 60, 65, 67], 16.0)
    ]

    MODES = {
        "Lydian":   [0, 2, 4, 6, 7, 9, 11],
        "Major":    [0, 2, 4, 5, 7, 9, 11],
        "Dorian":   [0, 2, 3, 5, 7, 9, 10],
        "Aeolian":  [0, 2, 3, 5, 7, 8, 10],
        "Phrygian": [0, 1, 3, 5, 7, 8, 10],
        "Locrian":  [0, 1, 3, 5, 6, 8, 10],
    }

    def __init__(self, host: HostClient, root_note: int = 48):
        self.host = host
        self.root_note = root_note
        self.classifier = TensionClassifier()

        # Telemetry & State
        self.current_state = "idle"
        self.current_agent = "Soundscape"
        self.current_mode = "Lydian"
        self.raw_tension = 0.10
        self.raw_velocity = 0.0
        self.last_token_time = time.time()
        self.start_time = time.time()

        # Ambient Drone Presence & Activity Dynamics
        self.is_audible = True
        self.idle_gain = 0.35             # Serene warm ambient drone bed during calm/idle
        self.activity_gain = 0.35         # Starts in peaceful ambient drone bed
        self.last_code_time = 0.0         # Timestamp of last active streaming event
        self.code_hold_duration = 18.0    # Sits in active flow for 18s after agent code burst before gently returning to ambient bed
        self.stinger_active_until = 0.0   # Holds master volume open while stinger flourish plays

        # Vertical Layer Smoothed Gains (0.0 to 1.0)
        self.layer_ground_gain = 0.85     # Continuous ground pad
        self.layer_flow_gain = 0.0        # Fades in when coding
        self.layer_threat_gain = 0.0      # Swells in when struggling
        self.layer_shimmer_gain = 0.60    # High when idyllic/peaceful

        # Sentient Amp Envelope Tracking (Ambient Drone swell & dissolve)
        self.current_attack = 0.65        # ~2.8s majestic swell
        self.current_release = 0.76       # ~7.5s cavernous dissolve
        self.current_sustain = 0.88       # Sustained continuous body

        # Chord progression tracking & Continuous Root Drone Pedal
        self.current_progression = self.IDYLLIC_PROGRESSION
        self.chord_index = 0
        self.active_chord_notes: List[int] = []
        self.active_pedal_notes: List[int] = []
        self.last_arp_note = None

        # Adaptive Baselines (Updated live whenever user touches controls in the Serum UI)
        self.base_master_vol = 0.88
        self.base_osc_a_level = 0.55
        self.base_osc_b_level = 0.30
        self.base_osc_c_level = 0.44
        self.base_sub_level = 0.34
        
        self.base_macro_1 = 0.10          # Tension / Threat
        self.base_macro_2 = 0.40          # Timbral Center
        self.base_macro_3 = 0.90          # Cavernous Reverb Wash
        self.base_macro_4 = 0.62          # Ping-Pong Delay Wash
        
        self.base_filter_freq = 0.28      # Warm high-cut cutoff (~280-350 Hz)
        self.base_filter_drive = 0.14     # Analog saturation warmth
        self.base_filter_res = 0.16       # Smooth resonance
        self.base_filter_stereo = 0.65    # Binaural stereo cutoff offset
        
        self.user_custom_filter = False
        self.user_custom_env = False

        # Wire bidirectional real-time UI interaction listener
        self.host.on_event = self.handle_host_event

        self.running = False
        self.threads: List[threading.Thread] = []

    def start(self):
        self.running = True
        self.start_time = time.time()
        self._init_serum_architecture()

        # Start concurrent threads:
        # 1. Harmonic progression engine (Layer 1)
        t_prog = threading.Thread(target=self._harmony_loop, daemon=True)
        # 2. Flow arpeggiator engine (Layer 2)
        t_flow = threading.Thread(target=self._flow_arp_loop, daemon=True)
        # 3. Continuous parameter & vertical layer slew engine (at 25 Hz)
        t_slew = threading.Thread(target=self._slew_engine_loop, daemon=True)

        self.threads = [t_prog, t_flow, t_slew]
        for t in self.threads:
            t.start()
        print("[Conductor] Adaptive Vertical Layering Engine LIVE.")

    def stop(self):
        self.running = False
        for t in self.threads:
            t.join(timeout=1.0)
        self.threads.clear()
        self._kill_chord()
        self.host.all_off()

    def _init_serum_architecture(self):
        """Programs Serum 2 with the deep, warm Ambient Drone soundscape architecture (Osc A + B + C)."""
        print("[Conductor] Configuring Serum 2 Ambient Drone Soundscape architecture...")
        # Start at ambient drone volume
        init_vol = float(self.base_master_vol * self.activity_gain)
        self.host.set_param("Main Vol", init_vol)
        self.host.set_param("Bus 1 Vol", init_vol)

        # --- OSCILLATOR A: 14-Voice Detuned Warm Analog Saw Bed (0 st) ---
        self.host.set_param("A Enable", 1.0)
        self.host.set_param("A Level", 0.55)
        self.host.set_param("A Unison", 0.85)        # 13-14 voices (Massive Unison)
        self.host.set_param("A Uni Detune", 0.32)    # Warm, silky detune spread
        self.host.set_param("A Uni Blend", 0.72)     # Solid center fundamental anchor with detuned wings
        self.host.set_param("A Uni Width", 1.0)      # Maximum 180° stereo field
        self.host.set_param("A Uni WT Pos", 0.70)    # Spread wavetable position across unison voices
        self.host.set_param("A Uni Warp", 0.58)
        self.host.set_param("A Rand Phase", 1.0)     # 100% phase randomization (analog voice cards)
        self.host.set_param("A Position", 0.22)
        self.host.set_param("A Octave", 0.50)        # 0 st fundamental body
        self.host.set_param("A Warp", 0.0)
        self.host.set_param("A Fine", 0.50)
        self.host.set_param("A Pan", 0.50)

        # --- OSCILLATOR B: Crystalline Canopy Shimmer Layer (+1 Octave / +12 st) ---
        self.host.set_param("B Enable", 1.0)
        self.host.set_param("B Level", 0.30)         # Soft celestial shimmer
        self.host.set_param("B Unison", 0.65)        # 9-11 voices
        self.host.set_param("B Uni Detune", 0.24)    # Silky crystalline detune
        self.host.set_param("B Uni Blend", 0.75)
        self.host.set_param("B Uni Width", 1.0)
        self.host.set_param("B Uni WT Pos", 0.68)
        self.host.set_param("B Rand Phase", 1.0)
        self.host.set_param("B Position", 0.45)
        self.host.set_param("B Octave", 0.625)       # +1 Octave (+12 st) canopy shimmer
        self.host.set_param("B Warp", 0.0)
        self.host.set_param("B Fine", 0.50)
        self.host.set_param("B Pan", 0.50)

        # --- OSCILLATOR C: Atmospheric Mid-Resonance & Harmonic Movement (12 voices, 0 st) ---
        self.host.set_param("C Enable", 1.0)
        self.host.set_param("C Level", 0.44)
        self.host.set_param("C Unison", 0.75)        # 11-13 voices
        self.host.set_param("C Uni Detune", 0.28)    # Chorused lush stereo spread
        self.host.set_param("C Uni Blend", 0.74)
        self.host.set_param("C Uni Width", 1.0)
        self.host.set_param("C Uni WT Pos", 0.72)    # Spreads harmonic texture across stereo field
        self.host.set_param("C Rand Phase", 1.0)
        self.host.set_param("C Position", 0.35)
        self.host.set_param("C Octave", 0.50)        # 0 st complementary harmonic body
        self.host.set_param("C Warp", 0.0)
        self.host.set_param("C Fine", 0.50)
        self.host.set_param("C Pan", 0.50)

        # Sub & Textured Noise: Ground floor anchor (-1 Octave) & organic texture
        self.host.set_param("Sub Enable", 1.0)
        self.host.set_param("Sub Level", 0.34)       # Clean mono sub anchor
        self.host.set_param("Sub Shape", 0.0)        # Pure sine wave
        self.host.set_param("Sub Octave", 0.375)     # -1 Octave (-12 st) deep sub ground
        self.host.set_param("Noise Enable", 1.0)
        self.host.set_param("Noise Level", 0.07)     # Delicate organic tactile tape floor

        # Warm High-Cut Lowpass Ladder Filter 1 with Binaural Stereo Spread
        self.host.set_param("Filter 1 On", 1.0)
        self.host.set_param("Filter 1 Type", 0.009345794) # Warm low-pass ladder (High-Cut)
        self.host.set_param("Filter 1 Freq", 0.28)   # Warm low-pass sitting low (~280-350 Hz)
        self.host.set_param("Filter 1 Res", 0.16)
        self.host.set_param("Filter 1 Drive", 0.14)  # Warm saturation glue
        self.host.set_param("Filter 1 Stereo", 0.65) # Binaural stereo cutoff offset
        self.host.set_param("Filter 1 Wet", 1.0)
        self.host.set_param("Cutoff Rand", 0.0)

        # Amp Envelope (Env 1): Slow majestic swell & lingering natural dissolve
        self.host.set_param("Env 1 Attack", 0.65)    # ~2.8s swell
        self.host.set_param("Env 1 Decay", 0.60)     # ~3.5s settling
        self.host.set_param("Env 1 Sustain", 0.88)   # Sustained drone body
        self.host.set_param("Env 1 Release", 0.76)   # ~7.5s dissolve
        self.host.set_param("Env 1 Atk Curve", 0.65) # Gentle exponential swell

        # Routing Matrix to FX Bus: route all 3 Oscillators (A, B, C) directly through Filter 1
        self.host.set_param("A>Filter Balance", 0.0)  # Route Osc A 100% to Filter 1
        self.host.set_param("B>Filter Balance", 0.0)  # Route Osc B 100% to Filter 1
        self.host.set_param("C>Filter Balance", 0.0)  # Route Osc C 100% to Filter 1
        self.host.set_param("Sub Osc>Filter Balance", 0.0) # Sub to Filter 1
        self.host.set_param("Noise>Filter Balance", 0.0)   # Noise to Filter 1
        self.host.set_param("A>BUS1", 0.0)            # Do not bypass filter
        self.host.set_param("B>BUS1", 0.0)            # Do not bypass filter
        self.host.set_param("C>BUS1", 0.0)            # Do not bypass filter
        self.host.set_param("Filter 1>BUS1", 1.0)
        self.host.set_param("Bus 1 Vol", 0.90)

        # Spatial FX Macros:
        # Macro 1: Tension / Drive (Calm baseline)
        # Macro 2: Timbral Motion
        # Macro 3: Cavernous Reverb Bloom (90% wet)
        # Macro 4: Ping-Pong Cross Delay Wash (62% wet)
        self.host.set_macro(1, 0.10)
        self.host.set_macro(2, 0.40)
        self.host.set_macro(3, 0.90)
        self.host.set_macro(4, 0.62)

    def handle_host_event(self, event: Dict[str, Any]):
        """Receives real-time UI events when user tweaks knobs or modulation in Serum 2 GUI."""
        if event.get("event") == "param_changed":
            name = event.get("name", "")
            try:
                val = float(event.get("value", 0.0))
            except (ValueError, TypeError):
                return
            self._apply_user_param_change(name, val)

    def _apply_user_param_change(self, name: str, val: float):
        name_lower = name.lower()
        if name_lower == "main vol":
            self.base_master_vol = max(0.05, min(1.0, val))
            print(f"[Conductor] 🎛️ User set Master Volume baseline to {val:.2f}")
        elif name_lower == "macro 1":
            self.raw_tension = val
            self.layer_threat_gain = val
            self.base_macro_1 = val
            print(f"[Conductor] 🎛️ User dialed Macro 1 (Tension/Threat) to {val:.2f} — generative mood adapted")
        elif name_lower == "macro 2":
            self.base_macro_2 = val
            print(f"[Conductor] 🎛️ User dialed Macro 2 (Timbral Center) to {val:.2f}")
        elif name_lower == "macro 3":
            self.base_macro_3 = val
            print(f"[Conductor] 🎛️ User dialed Macro 3 (Reverb Wash) to {val:.2f} — spatial tail updated")
        elif name_lower == "macro 4":
            self.base_macro_4 = val
            print(f"[Conductor] 🎛️ User dialed Macro 4 (Delay Wash) to {val:.2f} — delay feedback updated")
        elif name_lower == "filter 1 freq":
            self.base_filter_freq = val
            self.user_custom_filter = True
            print(f"[Conductor] 🎛️ User dialed Filter Cutoff to {val:.2f} — filter locked to user preference")
        elif name_lower == "filter 1 res":
            self.base_filter_res = val
            self.user_custom_filter = True
        elif name_lower == "filter 1 drive":
            self.base_filter_drive = val
            self.user_custom_filter = True
        elif name_lower == "a level":
            self.base_osc_a_level = val
            print(f"[Conductor] 🎛️ User dialed Osc A Level to {val:.2f}")
        elif name_lower == "b level":
            self.base_osc_b_level = val
            print(f"[Conductor] 🎛️ User dialed Osc B Level to {val:.2f}")
        elif name_lower == "c level":
            self.base_osc_c_level = val
            print(f"[Conductor] 🎛️ User dialed Osc C Level to {val:.2f}")
        elif name_lower == "sub level":
            self.base_sub_level = val
            print(f"[Conductor] 🎛️ User dialed Sub Level to {val:.2f}")
        elif name_lower == "env 1 attack":
            self.current_attack = val
            self.user_custom_env = True
            print(f"[Conductor] 🎛️ User dialed Env 1 Attack to {val:.2f} — swell dynamics updated")
        elif name_lower == "env 1 release":
            self.current_release = val
            self.user_custom_env = True
            print(f"[Conductor] 🎛️ User dialed Env 1 Release to {val:.2f} — tail dissolve updated")
        elif name_lower == "env 1 sustain":
            self.current_sustain = val
            self.user_custom_env = True
            print(f"[Conductor] 🎛️ User dialed Env 1 Sustain to {val:.2f}")

    def handle_event(self, event: Dict[str, Any]):
        etype = event.get("type")

        if etype == "agent_stream":
            self.last_code_time = time.time()
            text = event.get("text", "")
            is_err = event.get("is_error", False)
            is_succ = event.get("is_success", False)
            tokens = event.get("tokens", 10)
            agent = event.get("agent") or event.get("session_id", "Agent")[:8]
            self.current_agent = agent

            # Update velocity
            now = time.time()
            dt = max(0.01, now - self.last_token_time)
            self.raw_velocity = (0.65 * self.raw_velocity) + (0.35 * (tokens / dt))
            self.last_token_time = now

            # Classify tension
            tension, state = self.classifier.analyze_event(text, is_err, is_succ)
            self.raw_tension = tension
            self.current_state = state
            self.current_agent = event.get("session_id", "Agent")[:8]

            if is_err:
                self.trigger_stinger("error")
            elif is_succ:
                self.trigger_stinger("success")

        elif etype == "command":
            cmd = event.get("command")
            if cmd == "/review":
                self.trigger_stinger("review")
            elif cmd == "/clear":
                self.trigger_stinger("clear")
            elif cmd == "/test":
                self.trigger_stinger("test")

        elif etype == "session_start":
            agent = event.get("agent", "Agent")
            sess = event.get("session_id", "session")
            self.current_agent = f"{agent} ({sess[:8]})"
            self.current_state = "started"
            print(f"[Conductor] 🌟 Session startup detected: {self.current_agent}")
            self.trigger_stinger("session_start")

        elif etype == "user_prompt":
            agent = event.get("agent", "Agent")
            sess = event.get("session_id", "session")
            self.current_agent = f"{agent} ({sess[:8]})"
            self.current_state = "prompt"
            print(f"[Conductor] 💬 User prompt sent to {self.current_agent}")
            self.trigger_stinger("user_prompt")

        elif etype == "answer_complete":
            agent = event.get("agent", "Agent")
            sess = event.get("session_id", "session")
            self.current_agent = f"{agent} ({sess[:8]})"
            self.current_state = "complete"
            print(f"[Conductor] ✨ Agent answer complete for {self.current_agent}")
            self.trigger_stinger("answer_complete")

        elif etype in ["session_end", "session_terminate"]:
            sess = event.get("session_id", "session")
            self.current_state = "idle"
            self.raw_velocity = 0.0
            self.raw_tension = 0.10
            print(f"[Conductor] 🛑 Session terminated: {sess[:8]}")
            self.trigger_stinger("session_end")

    def trigger_stinger(self, kind: str):
        """Layer 4: Transient Event Flourishes"""
        def _play():
            now = time.time()
            if kind == "session_start":
                # Warm rising progression / system boot (Root -> 4th -> 5th -> Triad bloom)
                self.stinger_active_until = now + 2.2
                self.activity_gain = max(self.activity_gain, 0.88)
                self.host.set_param("Main Vol", 0.85)
                self.host.set_param("Bus 1 Vol", 0.85)
                self.host.set_macro(3, 0.80)
                notes = [self.root_note, self.root_note + 5, self.root_note + 7]
                for n in notes:
                    self.host.note_on(n, velocity=80)
                    time.sleep(0.12)
                triad = [self.root_note + 12, self.root_note + 16, self.root_note + 19]
                for n in triad:
                    self.host.note_on(n, velocity=85)
                time.sleep(0.9)
                for n in notes + triad:
                    self.host.note_off(n)

            elif kind == "user_prompt":
                # Crisp crystalline intake chime (quick high ascending interval)
                self.stinger_active_until = now + 1.2
                self.activity_gain = max(self.activity_gain, 0.88)
                self.host.set_param("Main Vol", 0.85)
                self.host.set_param("Bus 1 Vol", 0.85)
                p1 = self.root_note + 19  # G4
                p2 = self.root_note + 24  # C5
                self.host.note_on(p1, velocity=78)
                time.sleep(0.08)
                self.host.note_off(p1)
                self.host.note_on(p2, velocity=90)
                time.sleep(0.35)
                self.host.note_off(p2)

            elif kind == "answer_complete":
                # Major 9th resolving cadence bloom (agent finished turn)
                self.stinger_active_until = now + 2.5
                self.activity_gain = max(self.activity_gain, 0.88)
                self.host.set_param("Main Vol", 0.85)
                self.host.set_param("Bus 1 Vol", 0.85)
                self.host.set_macro(3, 0.88)
                chord = [self.root_note + 12, self.root_note + 16, self.root_note + 19, self.root_note + 23, self.root_note + 26]
                for n in chord:
                    self.host.note_on(n, velocity=84)
                time.sleep(1.2)
                for n in chord:
                    self.host.note_off(n)

            elif kind == "session_end":
                # Calming descending power-down / sunset cadence
                self.stinger_active_until = now + 2.5
                self.activity_gain = max(self.activity_gain, 0.88)
                self.host.set_param("Main Vol", 0.85)
                self.host.set_param("Bus 1 Vol", 0.85)
                desc = [self.root_note + 12, self.root_note + 7, self.root_note, self.root_note - 12]
                for n in desc:
                    self.host.note_on(n, velocity=78)
                    time.sleep(0.20)
                time.sleep(0.9)
                for n in desc:
                    self.host.note_off(n)

            elif kind == "review":
                # Celestial ascending arpeggio flourish (Wait 0.05s between notes)
                self.stinger_active_until = now + 1.5
                self.activity_gain = max(self.activity_gain, 0.88)
                self.host.set_param("Main Vol", 0.85)
                self.host.set_param("Bus 1 Vol", 0.85)
                notes = [self.root_note + 12, self.root_note + 16, self.root_note + 19, self.root_note + 23, self.root_note + 26]
                for n in notes:
                    self.host.note_on(n, velocity=95)
                    time.sleep(0.065)
                    self.host.note_off(n)

            elif kind == "success":
                # Major 9th chime resolution + Reverb Bloom
                self.stinger_active_until = now + 2.5
                self.activity_gain = max(self.activity_gain, 0.88)
                self.host.set_param("Main Vol", 0.85)
                self.host.set_param("Bus 1 Vol", 0.85)
                self.current_attack = 0.58
                self.current_release = 0.72
                self.host.set_param("Env 1 Attack", 0.58)
                self.host.set_param("Env 1 Release", 0.72)
                self.host.set_macro(3, 0.95)
                chime = [self.root_note + 12, self.root_note + 16, self.root_note + 19, self.root_note + 24, self.root_note + 26]
                for n in chime:
                    self.host.note_on(n, velocity=90)
                time.sleep(1.2)
                for n in chime:
                    self.host.note_off(n)

            elif kind == "error":
                # Low tritone crisis stab with instantaneous punchy attack
                self.stinger_active_until = now + 1.5
                self.activity_gain = max(self.activity_gain, 0.88)
                self.host.set_param("Main Vol", 0.85)
                self.host.set_param("Bus 1 Vol", 0.85)
                self.current_attack = 0.20
                self.current_release = 0.35
                self.host.set_param("Env 1 Attack", 0.20)
                self.host.set_param("Env 1 Release", 0.35)
                stab = [self.root_note - 12, self.root_note - 6]
                for n in stab:
                    self.host.note_on(n, velocity=115)
                time.sleep(0.40)
                for n in stab:
                    self.host.note_off(n)
        threading.Thread(target=_play, daemon=True).start()

    # =========================================================================
    # LAYER 1: HARMONIC GROUND ENGINE
    # =========================================================================
    def _harmony_loop(self):
        """Cycles through deep ambient modal drone progressions with continuous pedal drone & cross-dissolve melts."""
        while self.running:
            # If not audible, silence and sleep
            if not self.is_audible or self.activity_gain < 0.02:
                self._kill_chord()
                time.sleep(0.15)
                continue

            # Ensure continuous root & 5th pedal drone is sounding (C2 = 36, G2 = 43)
            pedal_chord = [self.root_note - 12, self.root_note - 5]
            if not self.active_pedal_notes:
                for pn in pedal_chord:
                    self.host.note_on(pn, velocity=76)
                    time.sleep(0.040)
                self.active_pedal_notes = pedal_chord

            # Choose progression based on current threat level
            if self.layer_threat_gain > 0.45:
                self.current_progression = self.TENSE_PROGRESSION
                self.current_mode = "Locrian" if self.layer_threat_gain > 0.8 else "Aeolian"
            else:
                self.current_progression = self.IDYLLIC_PROGRESSION
                self.current_mode = "Lydian" if self.raw_tension < 0.25 else "Dorian"

            name, chord, duration = self.current_progression[self.chord_index % len(self.current_progression)]
            self.chord_index += 1

            # Strum new chord gently into the drone (40ms strum)
            new_notes = []
            for n in chord:
                if not self.running or not self.is_audible: break
                self.host.note_on(n, velocity=78)
                new_notes.append(n)
                time.sleep(0.040)

            # Generous 2.5s cross-dissolve: let old chord hold into the new chord for gapless melt
            time.sleep(2.50)
            for old_n in self.active_chord_notes:
                self.host.note_off(old_n)
            self.active_chord_notes = new_notes

            # Hold chord for the measure duration (minus strum and crossfade)
            hold_remaining = max(1.0, duration - 2.5 - (len(chord) * 0.040))
            steps = int(hold_remaining * 10)
            for _ in range(steps):
                if not self.running or not self.is_audible: break
                time.sleep(0.10)

    def _kill_chord(self):
        for n in self.active_chord_notes:
            self.host.note_off(n)
        self.active_chord_notes = []
        for pn in self.active_pedal_notes:
            self.host.note_off(pn)
        self.active_pedal_notes = []

    # =========================================================================
    # LAYER 2: FLOW ARPEGGIATOR ENGINE
    # =========================================================================
    def _flow_arp_loop(self):
        """Plays rhythmic arpeggio pulses that smoothly emerge when coding."""
        step = 0
        while self.running:
            # If Flow layer is silent (idle) or engine is inaudible, sleep and do nothing
            if not self.is_audible or self.layer_flow_gain < 0.05:
                if self.last_arp_note:
                    self.host.note_off(self.last_arp_note)
                    self.last_arp_note = None
                time.sleep(0.20)
                continue

            # Arpeggiator tempo and note rate scale with velocity
            if self.raw_velocity > 45:
                sleep_dur = 0.125  # 16th note rush
            elif self.raw_velocity > 15:
                sleep_dur = 0.20   # 8th note flow
            else:
                sleep_dur = 0.35   # Ambient pulse

            # Note selection from the active chord notes
            if self.active_chord_notes:
                n = self.active_chord_notes[step % len(self.active_chord_notes)]
                arp_note = n + 12  # One octave above chord root

                if self.last_arp_note:
                    self.host.note_off(self.last_arp_note)

                # Velocity directly scaled by Flow Layer Gain
                vel = int((50 + min(45, self.raw_velocity * 0.7)) * self.layer_flow_gain)
                self.host.note_on(arp_note, velocity=max(20, min(120, vel)))
                self.last_arp_note = arp_note

            step += 1
            time.sleep(sleep_dur)

    # =========================================================================
    # CONTINUOUS SLEW & PARAMETER ENGINE (25 Hz)
    # =========================================================================
    def _slew_engine_loop(self):
        """
        Runs at 25 Hz. Continuously interpolates vertical layer gains and
        modulates Serum parameters so all musical transitions are 100% seamless.
        """
        while self.running:
            now = time.time()
            elapsed = now - self.start_time

            # 1. Activity Gating Envelope
            time_since_code = now - self.last_code_time
            is_currently_coding = (self.last_code_time > 0 and time_since_code < self.code_hold_duration)
            is_stinger_playing = (now < self.stinger_active_until)
            # When coding or playing stinger, swell up to 1.0; when calm/idle, settle into serene warm ambient bed
            target_activity = 1.0 if (is_currently_coding or is_stinger_playing) else self.idle_gain

            if target_activity > self.activity_gain:
                # Responsive attack swell (~0.4s)
                self.activity_gain += 0.20 * (target_activity - self.activity_gain)
            else:
                # Very slow musical dissolve (~3.5s)
                self.activity_gain += 0.03 * (target_activity - self.activity_gain)

            # Master Volume Control tracking activity
            if self.activity_gain < 0.01:
                self.activity_gain = 0.0
                if self.is_audible:
                    self.is_audible = False
                    self.host.set_param("Main Vol", 0.0)
                    self.host.set_param("Bus 1 Vol", 0.0)
                    self._kill_chord()
                    self.host.all_off()
                    self.host.set_status(0.0, "Idle (Silent)", "Waiting for code", self.current_mode)
                    print("[Conductor] 🤫 Audio finished — fading to silence.")
            else:
                if not self.is_audible:
                    self.is_audible = True
                    desc = "stinger flourish" if is_stinger_playing else "ambient drone bed"
                    print(f"[Conductor] 🎵 Audio active ({self.current_agent}) [{desc}] — swelling soundscape...")
                
                master_vol = float(self.base_master_vol * self.activity_gain)
                self.host.set_param("Main Vol", master_vol)
                self.host.set_param("Bus 1 Vol", master_vol)
                self.host.set_status(self.raw_tension, self.current_state, self.current_agent, self.current_mode)

            # 2. Decay velocity if no recent tokens
            if (now - self.last_token_time) > 1.2:
                self.raw_velocity = max(0.0, self.raw_velocity * 0.90)

            # 2. Target Layer Gains:
            # Flow Layer targets 1.0 when agent is streaming, 0.0 when idle
            target_flow = min(1.0, self.raw_velocity / 18.0)
            # Threat Layer targets 0.0 when tension < 0.30, climbs to 1.0 as tension reaches 0.9
            if self.raw_tension > 0.30:
                target_threat = min(1.0, (self.raw_tension - 0.30) / 0.60)
            else:
                target_threat = 0.0
            # Shimmer Layer targets high when peaceful, dims during crisis
            target_shimmer = max(0.20, 1.0 - (self.raw_tension * 0.8))

            # 3. Smooth Slew (Exponential Lerp ~1.5 - 2.5s time constant)
            alpha = 0.08  # ~25 Hz * 0.08 = smooth gradual swell
            self.layer_flow_gain += alpha * (target_flow - self.layer_flow_gain)
            self.layer_threat_gain += alpha * (target_threat - self.layer_threat_gain)
            self.layer_shimmer_gain += alpha * (target_shimmer - self.layer_shimmer_gain)

            # 4. Sentient Amp Envelope Morphing (adapts unless customized by user)
            if not self.user_custom_env:
                target_attack = 0.65 - (0.35 * self.layer_threat_gain)   # 0.65 down to 0.30
                target_release = 0.76 - (0.32 * self.layer_threat_gain)  # 0.76 down to 0.44
                target_sustain = 0.88 - (0.10 * self.layer_threat_gain)

                self.current_attack += alpha * (target_attack - self.current_attack)
                self.current_release += alpha * (target_release - self.current_release)
                self.current_sustain += alpha * (target_sustain - self.current_sustain)

                self.host.set_param("Env 1 Attack", float(self.current_attack))
                self.host.set_param("Env 1 Release", float(self.current_release))
                self.host.set_param("Env 1 Sustain", float(self.current_sustain))

            # 5. Continuous Respiratory Filter Cutoff Breathing (0.027 Hz & 0.013 Hz coprime LFOs):
            lfo_filter_breath = (0.65 * math.sin(2.0 * math.pi * 0.027 * elapsed)) + \
                                (0.35 * math.sin(2.0 * math.pi * 0.013 * elapsed))

            if not self.user_custom_filter:
                # Cutoff undulates smoothly between ~0.22 and ~0.34 in calm mode, opening to ~0.46 during threat
                cutoff = self.base_filter_freq + (0.06 * lfo_filter_breath) + (0.18 * self.layer_threat_gain)
                self.host.set_param("Filter 1 Freq", float(max(0.15, min(0.95, cutoff))))

                # Binaural Stereo Spread Wander (0.019 Hz)
                stereo_spread = self.base_filter_stereo + (0.07 * math.sin(2.0 * math.pi * 0.019 * elapsed))
                self.host.set_param("Filter 1 Stereo", float(max(0.20, min(1.0, stereo_spread))))

                self.host.set_param("Filter 1 Drive", float(self.base_filter_drive + (0.03 * lfo_filter_breath) + (0.35 * self.layer_threat_gain)))
                self.host.set_param("Filter 1 Res", float(self.base_filter_res + (0.25 * self.layer_threat_gain)))

            # Wavetable position drift across all 3 oscillators at incommensurate coprime rates (52s, 34s, 77s)
            lfo_wt_a = 0.22 + (0.24 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.019 * elapsed)))
            lfo_wt_b = 0.35 + (0.25 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.029 * elapsed)))
            lfo_wt_c = 0.25 + (0.28 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.013 * elapsed)))
            self.host.set_param("A Position", float(lfo_wt_a))
            self.host.set_param("B Position", float(lfo_wt_b))
            self.host.set_param("C Position", float(lfo_wt_c))

            # Analog Micro-Pitch Drift / Tape Flutter:
            drift_a = 0.50 + 0.014 * math.sin(2.0 * math.pi * 0.067 * elapsed)
            drift_b = 0.50 + 0.012 * math.sin(2.0 * math.pi * 0.089 * elapsed)
            drift_c = 0.50 + 0.015 * math.sin(2.0 * math.pi * 0.053 * elapsed)
            self.host.set_param("A Fine", float(drift_a))
            self.host.set_param("B Fine", float(drift_b))
            self.host.set_param("C Fine", float(drift_c))

            # Spatial Panorama Micro-Wander:
            pan_a = 0.50 + 0.05 * math.sin(2.0 * math.pi * 0.031 * elapsed)
            pan_b = 0.50 - 0.06 * math.sin(2.0 * math.pi * 0.041 * elapsed)
            pan_c = 0.50 + 0.04 * math.cos(2.0 * math.pi * 0.023 * elapsed)
            self.host.set_param("A Pan", float(pan_a))
            self.host.set_param("B Pan", float(pan_b))
            self.host.set_param("C Pan", float(pan_c))

            # 6. Push Live Controls & Spatial FX Macros adapting to user baselines:
            # Macro 1: Tension / Drive (swells with threat)
            self.host.set_macro(1, float(self.layer_threat_gain))
            # Macro 2: Timbral Motion (undulates with filter breath)
            self.host.set_macro(2, float(max(0.0, min(1.0, self.base_macro_2 + 0.12 * lfo_filter_breath))))
            # Macro 3: Cavernous Reverb Bloom (adapts around user baseline)
            rev_delta = 0.06 * (1.0 - self.layer_flow_gain) - 0.08 * self.layer_threat_gain
            self.host.set_macro(3, float(max(0.0, min(1.0, self.base_macro_3 + rev_delta))))
            # Macro 4: Ping-Pong Cross Delay Wash (adapts around user baseline)
            del_delta = 0.12 * self.layer_flow_gain
            self.host.set_macro(4, float(max(0.0, min(1.0, self.base_macro_4 + del_delta))))

            # Tri-Oscillator & Sub Level control adapting to user baselines:
            self.host.set_param("A Level", float(max(0.0, min(1.0, self.base_osc_a_level * (0.90 + 0.10 * self.layer_flow_gain)))))
            self.host.set_param("B Level", float(max(0.0, min(1.0, self.base_osc_b_level * (0.80 + 0.20 * self.layer_shimmer_gain)))))
            self.host.set_param("C Level", float(max(0.0, min(1.0, self.base_osc_c_level * (0.85 + 0.15 * self.layer_flow_gain)))))
            self.host.set_param("Sub Level", float(max(0.0, min(1.0, self.base_sub_level * (0.80 + 0.20 * self.layer_threat_gain)))))

            # Wide Unisons across all 3 oscillators
            self.host.set_param("A Unison", float(0.85 + (0.10 * self.layer_flow_gain)))
            self.host.set_param("B Unison", float(0.65 + (0.05 * self.layer_flow_gain)))
            self.host.set_param("C Unison", float(0.75 + (0.10 * self.layer_flow_gain)))

            # Notify Menu Bar Host with active layer telemetry when audible
            if self.is_audible:
                self.host.set_status(
                    tension=self.raw_tension,
                    state=f"{self.current_state} [L2:{int(self.layer_flow_gain*100)}% L3:{int(self.layer_threat_gain*100)}%]",
                    agent_name=self.current_agent,
                    mode=self.current_mode
                )

            time.sleep(0.040) # 25 Hz

            # Notify Menu Bar Host with active layer telemetry when audible
            if self.is_audible:
                self.host.set_status(
                    tension=self.raw_tension,
                    state=f"{self.current_state} [L2:{int(self.layer_flow_gain*100)}% L3:{int(self.layer_threat_gain*100)}%]",
                    agent_name=self.current_agent,
                    mode=self.current_mode
                )

            time.sleep(0.040) # 25 Hz
