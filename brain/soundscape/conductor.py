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

    # Lush open modal chord progressions (Octaves 3, 4, 5)
    IDYLLIC_PROGRESSION = [
        ("Cmaj9(#11) [Lydian]", [48, 55, 64, 71, 74, 78], 7.0),
        ("Fmaj9 [Warm Expansion]", [53, 60, 64, 67, 69, 72, 76], 7.0),
        ("Am11 [Dorian Introspection]", [57, 64, 67, 72, 74, 79], 7.0),
        ("Gsus2/B -> Cmaj9 [Celestial Bloom]", [59, 67, 69, 74, 79], 7.5)
    ]

    TENSE_PROGRESSION = [
        ("Cm9 [Aeolian Shadow]", [48, 55, 63, 70, 74, 75], 6.5),
        ("Abmaj7(#11) [Phrygian Dread]", [44, 51, 60, 67, 68, 74], 6.5),
        ("Fm11 [Dark Compression]", [41, 48, 56, 63, 65, 70], 6.5),
        ("Dbmaj7/F -> C(b5) [Tritone Crisis]", [41, 49, 56, 60, 66], 7.0)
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

        # Vertical Layer Smoothed Gains (0.0 to 1.0)
        self.layer_ground_gain = 0.85     # Always on
        self.layer_flow_gain = 0.0       # Fades in when coding
        self.layer_threat_gain = 0.0     # Swells in when struggling
        self.layer_shimmer_gain = 0.50   # High when idyllic/success

        # Sentient Amp Envelope Tracking (closely linked to sentiment)
        self.current_attack = 0.55       # ~1.6s initial swell
        self.current_release = 0.68      # ~4.5s initial dissolve
        self.current_sustain = 0.85      # Continuous body

        # Chord progression tracking
        self.current_progression = self.IDYLLIC_PROGRESSION
        self.chord_index = 0
        self.active_chord_notes: List[int] = []
        self.last_arp_note = None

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
        """Programs Serum 2 with the lush 9-voice dual-oscillator soundscape preset."""
        print("[Conductor] Configuring Serum 2 Lush Soundscape architecture...")
        self.host.set_param("Main Vol", 0.90)
        self.host.set_param("Bus 1 Vol", 0.90)

        # Osc A: 9-voice detuned warm analog saw
        self.host.set_param("A Enable", 1.0)
        self.host.set_param("A Level", 0.85)
        self.host.set_param("A Unison", 0.60)
        self.host.set_param("A Uni Detune", 0.25)
        self.host.set_param("A Uni Blend", 1.0)       # 100% unison blend: equal volume across all voices
        self.host.set_param("A Uni Width", 1.0)       # Maximum stereo panorama
        self.host.set_param("A Rand Phase", 1.0)      # 100% phase randomization (analog voice cards)
        self.host.set_param("A Position", 0.25)
        self.host.set_param("A Octave", 0.50)         # 0 st fundamental body
        self.host.set_param("A Warp", 0.0)            # Pure subtractive (skipping FM)

        # Osc B: Crystalline Canopy Shimmer Layer (+1 Octave)
        self.host.set_param("B Enable", 1.0)
        self.host.set_param("B Level", 0.50)
        self.host.set_param("B Unison", 0.35)         # 5 voices
        self.host.set_param("B Uni Detune", 0.16)
        self.host.set_param("B Uni Blend", 1.0)       # 100% unison blend
        self.host.set_param("B Uni Width", 1.0)
        self.host.set_param("B Rand Phase", 1.0)
        self.host.set_param("B Position", 0.50)
        self.host.set_param("B Octave", 0.625)        # +1 Octave (+12 st) canopy shimmer

        # Sub & Textured Noise: Ground floor anchor (-1 Octave) & organic texture
        self.host.set_param("Sub Enable", 1.0)
        self.host.set_param("Sub Level", 0.45)
        self.host.set_param("Sub Shape", 0.0)         # Pure sine wave
        self.host.set_param("Sub Octave", 0.375)      # -1 Octave (-12 st) sub ground anchor
        self.host.set_param("Noise Enable", 1.0)
        self.host.set_param("Noise Level", 0.16)

        # Warm Ladder Filter 1
        self.host.set_param("Filter 1 On", 1.0)
        self.host.set_param("Filter 1 Type", 0.0093)  # Warm low-pass ladder
        self.host.set_param("Filter 1 Freq", 0.68)
        self.host.set_param("Filter 1 Res", 0.18)
        self.host.set_param("Filter 1 Drive", 0.15)
        self.host.set_param("Filter 1 Wet", 1.0)
        self.host.set_param("Cutoff Rand", 0.20)      # Analog voice cutoff variance

        # Amp Envelope (Env 1): Slow majestic swell & lingering natural dissolve
        self.host.set_param("Env 1 Attack", 0.55)     # ~1.6 s swell
        self.host.set_param("Env 1 Decay", 0.55)      # ~2.5 s settling
        self.host.set_param("Env 1 Sustain", 0.85)    # Strong body
        self.host.set_param("Env 1 Release", 0.68)    # ~4.5 s dissolve
        self.host.set_param("Env 1 Atk Curve", 0.60)  # Gentle exponential swell

        # Routing Matrix to FX Bus
        self.host.set_param("A>Filter Balance", 1.0)
        self.host.set_param("B>Filter Balance", 1.0)
        self.host.set_param("Sub Osc>Filter Balance", 1.0)
        self.host.set_param("Filter 1>BUS1", 1.0)
        self.host.set_param("Bus 1 Vol", 0.90)

        # Spatial FX Macros:
        # Macro 1: Tension / Drive
        # Macro 2: Timbral Motion
        # Macro 3: Cavernous Reverb Bloom (85% wet)
        # Macro 4: Ping-Pong Cross Delay Wash (60% wet)
        self.host.set_macro(1, 0.15)
        self.host.set_macro(2, 0.45)
        self.host.set_macro(3, 0.85)
        self.host.set_macro(4, 0.60)

    def handle_event(self, event: Dict[str, Any]):
        etype = event.get("type")

        if etype == "agent_stream":
            text = event.get("text", "")
            is_err = event.get("is_error", False)
            is_succ = event.get("is_success", False)
            tokens = event.get("tokens", 10)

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
            self.current_state = "started"
            self.trigger_stinger("session_start")

        elif etype == "session_end":
            self.current_state = "idle"
            self.raw_velocity = 0.0
            self.raw_tension = 0.10

    def trigger_stinger(self, kind: str):
        """Layer 4: Transient Event Flourishes"""
        def _play():
            if kind == "review":
                # Celestial ascending arpeggio flourish (Wait 0.05s between notes)
                notes = [self.root_note + 12, self.root_note + 16, self.root_note + 19, self.root_note + 23, self.root_note + 26]
                for n in notes:
                    self.host.note_on(n, velocity=95)
                    time.sleep(0.065)
                    self.host.note_off(n)
            elif kind == "success":
                # Major 9th chime resolution + Reverb Bloom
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
            elif kind == "session_start":
                # Rising fourths greeting
                r = [self.root_note, self.root_note + 5, self.root_note + 12]
                for n in r:
                    self.host.note_on(n, velocity=80)
                    time.sleep(0.12)
                time.sleep(0.5)
                for n in r:
                    self.host.note_off(n)
        threading.Thread(target=_play, daemon=True).start()

    # =========================================================================
    # LAYER 1: HARMONIC GROUND ENGINE
    # =========================================================================
    def _harmony_loop(self):
        """Cycles through open modal chords with cross-dissolve & bar timing."""
        while self.running:
            # Choose progression based on current threat level
            if self.layer_threat_gain > 0.45:
                self.current_progression = self.TENSE_PROGRESSION
                self.current_mode = "Locrian" if self.layer_threat_gain > 0.8 else "Aeolian"
            else:
                self.current_progression = self.IDYLLIC_PROGRESSION
                self.current_mode = "Lydian" if self.raw_tension < 0.25 else "Dorian"

            name, chord, duration = self.current_progression[self.chord_index % len(self.current_progression)]
            self.chord_index += 1

            # Strum new chord gently (30ms strum)
            new_notes = []
            for n in chord:
                if not self.running: break
                self.host.note_on(n, velocity=82)
                new_notes.append(n)
                time.sleep(0.030)

            # Cross-fade: hold old chord 0.7s into the new chord for gapless melt
            time.sleep(0.70)
            for old_n in self.active_chord_notes:
                self.host.note_off(old_n)
            self.active_chord_notes = new_notes

            # Hold chord for the measure duration (minus strum and crossfade)
            hold_remaining = max(1.0, duration - 0.73)
            steps = int(hold_remaining * 10)
            for _ in range(steps):
                if not self.running: break
                time.sleep(0.10)

    def _kill_chord(self):
        for n in self.active_chord_notes:
            self.host.note_off(n)
        self.active_chord_notes = []

    # =========================================================================
    # LAYER 2: FLOW ARPEGGIATOR ENGINE
    # =========================================================================
    def _flow_arp_loop(self):
        """Plays rhythmic arpeggio pulses that smoothly emerge when coding."""
        step = 0
        while self.running:
            # If Flow layer is silent (idle), sleep and do nothing
            if self.layer_flow_gain < 0.05:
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

            # 1. Decay velocity if no recent tokens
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

            # 4. Sentient Amp Envelope Morphing (closely linked to sentiment / tension)
            # Idyllic/Peaceful/Flow: Slow majestic attack swell (~1.8s - 2.5s) and lingering release (~4.5s - 6s)
            # High Tension/Struggle/Crisis: Punchy, urgent, biting attack (down to 25ms) and tight release
            target_attack = 0.58 - (0.35 * self.layer_threat_gain)   # 0.58 down to 0.23
            target_release = 0.70 - (0.32 * self.layer_threat_gain)  # 0.70 down to 0.38
            target_sustain = 0.85 - (0.15 * self.layer_threat_gain)

            self.current_attack += alpha * (target_attack - self.current_attack)
            self.current_release += alpha * (target_release - self.current_release)
            self.current_sustain += alpha * (target_sustain - self.current_sustain)

            self.host.set_param("Env 1 Attack", float(self.current_attack))
            self.host.set_param("Env 1 Release", float(self.current_release))
            self.host.set_param("Env 1 Sustain", float(self.current_sustain))

            # 5. Continuous Coprime Dual-LFO Filter Respiration:
            # Primary 0.11 Hz (~9.1s) swell + Secondary 0.043 Hz (~23.2s) organic ocean tide
            lfo_filter_primary = math.sin(2.0 * math.pi * 0.11 * elapsed)
            lfo_filter_secondary = math.sin(2.0 * math.pi * 0.043 * elapsed)
            lfo_filter_composite = (0.65 * lfo_filter_primary) + (0.35 * lfo_filter_secondary)
            cutoff_lfo_breath = 0.15 * lfo_filter_composite

            # Base cutoff clamps down as threat rises (0.72 down to 0.32)
            base_cutoff = 0.72 - (0.40 * self.layer_threat_gain)
            final_cutoff = max(0.18, min(0.92, base_cutoff + cutoff_lfo_breath))
            self.host.set_param("Filter 1 Freq", float(final_cutoff))

            # Subtle Drive modulation tracking the filter swell
            self.host.set_param("Filter 1 Drive", float(0.12 + (0.04 * lfo_filter_composite) + (0.48 * self.layer_threat_gain)))
            self.host.set_param("Filter 1 Res", float(0.18 + (0.42 * self.layer_threat_gain)))

            # Wavetable position drift at 0.07 Hz (~14.3s)
            lfo_wt = 0.20 + (0.28 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.07 * elapsed)))
            self.host.set_param("A Position", float(lfo_wt))

            # 6. Push Live Controls & Spatial FX Macros to Serum 2 & AudioEngine:
            # Macro 1: Tension / Drive (swells with threat)
            self.host.set_macro(1, float(self.layer_threat_gain))
            # Macro 2: Timbral Motion
            self.host.set_macro(2, float(0.35 + (0.20 * lfo_filter_primary)))
            # Macro 3: Cavernous Reverb Bloom (expands when idle/peaceful)
            rev_macro = float(0.75 + (0.20 * (1.0 - self.layer_flow_gain)) - (0.15 * self.layer_threat_gain))
            self.host.set_macro(3, max(0.40, min(1.0, rev_macro)))
            # Macro 4: Ping-Pong Cross Delay Wash (swells when flowing / coding)
            delay_macro = float(0.40 + (0.35 * self.layer_flow_gain))
            self.host.set_macro(4, max(0.20, min(0.75, delay_macro)))

            # Sub & Shimmer Oscillator Level control
            # Sub bass swells during threat to add heavy presence
            self.host.set_param("Sub Level", float(0.45 + (0.35 * self.layer_threat_gain)))
            # Shimmer air dims during threat, brightens during peace
            self.host.set_param("B Level", float(0.50 * self.layer_shimmer_gain))

            # Unison width scales with activity flow
            self.host.set_param("A Unison", float(0.45 + (0.35 * self.layer_flow_gain)))

            # Notify Menu Bar Host with active layer telemetry
            self.host.set_status(
                tension=self.raw_tension,
                state=f"{self.current_state} [L2:{int(self.layer_flow_gain*100)}% L3:{int(self.layer_threat_gain*100)}%]",
                agent_name=self.current_agent,
                mode=self.current_mode
            )

            time.sleep(0.040) # 25 Hz
