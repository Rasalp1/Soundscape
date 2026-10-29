import time
import math
import random
import threading
from typing import Dict, Any, List
from .host_client import HostClient
from .sentiment_jev import TensionClassifier

class Conductor:
    MODES = {
        "Lydian":   [0, 2, 4, 6, 7, 9, 11],
        "Major":    [0, 2, 4, 5, 7, 9, 11],
        "Dorian":   [0, 2, 3, 5, 7, 9, 10],
        "Aeolian":  [0, 2, 3, 5, 7, 8, 10],
        "Phrygian": [0, 1, 3, 5, 7, 8, 10],
        "Locrian":  [0, 1, 3, 5, 6, 8, 10],
    }

    # Open Drop-2 / Drop-4 modal voicings spread across 3 audible octaves
    MODAL_VOICINGS = {
        "Lydian":   [0, 7, 16, 23, 26, 30], # Root, 5th, 10th(3rd), Maj7, 9th, #11
        "Major":    [0, 7, 16, 21, 23, 26], # Root, 5th, 3rd, 6th, Maj7, 9th
        "Dorian":   [0, 7, 15, 22, 24, 29], # Root, 5th, min3rd, min7th, 8ve, 11th
        "Aeolian":  [0, 7, 15, 20, 22, 26], # Root, 5th, min3rd, b6, min7, 9th
        "Phrygian": [0, 1, 7, 15, 19, 22],  # Root, b2, 5th, min3rd, 5th, min7
        "Locrian":  [0, 6, 13, 15, 18, 22], # Root, b5, b9, min3rd, b5, min7
    }

    def __init__(self, host: HostClient, root_note: int = 48): # C3
        self.host = host
        self.root_note = root_note
        self.classifier = TensionClassifier()
        
        self.current_mode = "Lydian"
        self.current_state = "idle"
        self.current_agent = "Soundscape"
        self.current_tension = 0.10
        self.token_velocity = 0.0
        self.last_token_time = time.time()
        
        self.running = False
        self.thread = None
        self.active_drone_notes = []
        self.last_arp_note = None
        self.start_time = time.time()

    def start(self):
        self.running = True
        self.start_time = time.time()
        self._init_lush_soundscape()
        self.thread = threading.Thread(target=self._music_loop, daemon=True)
        self.thread.start()
        print("[Conductor] Live lush soundscape music engine started.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
            self.thread = None
        self._kill_drone()
        self.host.all_off()

    def _init_lush_soundscape(self):
        """Initializes Serum 2 into the lush soundscape architecture."""
        print("[Conductor] Initializing Serum 2 Lush Soundscape architecture...")
        # Master volume
        self.host.set_param("Main Vol", 0.90)
        self.host.set_param("Bus 1 Vol", 0.90)

        # Osc A: 9-voice detuned pad
        self.host.set_param("A Enable", 1.0)
        self.host.set_param("A Level", 0.85)
        self.host.set_param("A Unison", 0.60)       # 9-10 voices
        self.host.set_param("A Uni Detune", 0.25)   # Silky chorus spread
        self.host.set_param("A Uni Blend", 0.72)    # Centered root anchor, shimmering wings
        self.host.set_param("A Uni Width", 1.0)     # 100% stereo panorama
        self.host.set_param("A Rand Phase", 1.0)    # 100% phase randomization (zero clicky attack)
        self.host.set_param("A Position", 0.25)     # Warm analog saw table

        # Osc B: Glassy shimmer layer
        self.host.set_param("B Enable", 1.0)
        self.host.set_param("B Level", 0.45)
        self.host.set_param("B Unison", 0.35)       # 5 voices
        self.host.set_param("B Uni Detune", 0.16)
        self.host.set_param("B Uni Blend", 0.65)
        self.host.set_param("B Uni Width", 1.0)
        self.host.set_param("B Rand Phase", 1.0)
        self.host.set_param("B Position", 0.50)

        # Sub & Textured Noise
        self.host.set_param("Sub Enable", 1.0)
        self.host.set_param("Sub Level", 0.50)
        self.host.set_param("Noise Enable", 1.0)
        self.host.set_param("Noise Level", 0.18)

        # Warm Ladder Filter 1
        self.host.set_param("Filter 1 On", 1.0)
        self.host.set_param("Filter 1 Freq", 0.70)
        self.host.set_param("Filter 1 Res", 0.18)
        self.host.set_param("Filter 1 Drive", 0.15)
        self.host.set_param("Filter 1 Wet", 1.0)

        # Serum Internal Spatial FX Macros
        self.host.set_macro(1, 0.15) # Tension / Drive (Low & Relaxed)
        self.host.set_macro(2, 0.45) # Timbral Motion
        self.host.set_macro(3, 0.85) # Reverb Bloom
        self.host.set_macro(4, 0.60) # Delay Cross Wash
        print("[Conductor] Serum 2 soundscape profile loaded successfully.")

    def handle_event(self, event: Dict[str, Any]):
        etype = event.get("type")
        
        if etype == "agent_stream":
            text = event.get("text", "")
            is_err = event.get("is_error", False)
            is_succ = event.get("is_success", False)
            tokens = event.get("tokens", 10)
            
            # Update token velocity
            now = time.time()
            dt = max(0.01, now - self.last_token_time)
            self.token_velocity = (0.7 * self.token_velocity) + (0.3 * (tokens / dt))
            self.last_token_time = now
            
            # Analyze tension
            tension, state = self.classifier.analyze_event(text, is_err, is_succ)
            self.current_tension = tension
            self.current_state = state
            self.current_agent = event.get("session_id", "Agent")[:8]
            self._update_harmonic_mode(tension)
            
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
            self.token_velocity = 0.0
            self._update_harmonic_mode(0.1)

    def trigger_stinger(self, kind: str):
        def _play():
            scale = self.MODES[self.current_mode]
            if kind == "review":
                # Upward arpeggio sweep
                notes = [self.root_note + 12 + scale[i % len(scale)] for i in range(5)]
                for n in notes:
                    self.host.note_on(n, velocity=100)
                    time.sleep(0.07)
                    self.host.note_off(n)
            elif kind == "success":
                # Celestial major triad chime
                chime = [self.root_note + 12, self.root_note + 16, self.root_note + 19, self.root_note + 24]
                for n in chime:
                    self.host.note_on(n, velocity=95)
                time.sleep(0.6)
                for n in chime:
                    self.host.note_off(n)
            elif kind == "error":
                # Low tritone bass stab
                stab = [self.root_note - 12, self.root_note - 6]
                for n in stab:
                    self.host.note_on(n, velocity=115)
                time.sleep(0.35)
                for n in stab:
                    self.host.note_off(n)
            elif kind == "session_start":
                # Rising fourths chime
                r = [self.root_note, self.root_note + 5, self.root_note + 12]
                for n in r:
                    self.host.note_on(n, velocity=85)
                    time.sleep(0.12)
                time.sleep(0.4)
                for n in r:
                    self.host.note_off(n)
        threading.Thread(target=_play, daemon=True).start()

    def _update_harmonic_mode(self, tension: float):
        prev_mode = self.current_mode
        if tension < 0.20:
            self.current_mode = "Lydian"
        elif tension < 0.40:
            self.current_mode = "Major"
        elif tension < 0.60:
            self.current_mode = "Dorian"
        elif tension < 0.80:
            self.current_mode = "Aeolian"
        elif tension < 0.92:
            self.current_mode = "Phrygian"
        else:
            self.current_mode = "Locrian"

        if prev_mode != self.current_mode:
            print(f"[Conductor] Mode shifted: {prev_mode} -> {self.current_mode} (Tension: {tension:.2f})")
            self._revoice_drone()

        # Update Serum Macros & Physical Parameters
        # Macro 1 = Tension / Drive
        self.host.set_macro(1, tension)
        
        # Physical Filter Cutoff & Resonance: warm and open in low tension, tighter and driven in high tension
        cutoff = max(0.25, min(0.92, 0.80 - (tension * 0.50)))
        self.host.set_param("Filter 1 Freq", cutoff)
        self.host.set_param("Filter 1 Res", 0.15 + (0.35 * tension))
        
        # Unison Voices & Detune dynamic scaling
        activity_factor = min(1.0, self.token_velocity / 60.0)
        unison_val = 0.35 + (0.45 * activity_factor) # 5 to 9 voices
        self.host.set_param("A Unison", unison_val)
        self.host.set_param("A Uni Detune", 0.20 + (0.15 * activity_factor))
        self.host.set_param("A Uni Width", 1.0)

        # Macro 3 = Reverb Depth (Expands when idle/calm)
        rev = 0.65 + (0.25 * (1.0 - min(1.0, self.token_velocity / 50.0)))
        self.host.set_macro(3, rev)

        # Notify Menu Bar Host
        self.host.set_status(tension, self.current_state, self.current_agent, self.current_mode)

    def _revoice_drone(self):
        """Cross-dissolves into the full open modal voicing for the active mode."""
        intervals = self.MODAL_VOICINGS.get(self.current_mode, self.MODAL_VOICINGS["Lydian"])
        new_notes = [self.root_note + interval for interval in intervals]
        old_notes = list(self.active_drone_notes)

        # Strum the new open voicing gently
        for n in new_notes:
            self.host.note_on(n, velocity=78)
            time.sleep(0.035)

        self.active_drone_notes = new_notes

        # Cross-fade: hold old notes for 0.6s so chords melt into each other without gaps
        def _release_old():
            time.sleep(0.60)
            for n in old_notes:
                self.host.note_off(n)

        threading.Thread(target=_release_old, daemon=True).start()

    def _kill_drone(self):
        for n in self.active_drone_notes:
            self.host.note_off(n)
        self.active_drone_notes = []

    def _music_loop(self):
        self._revoice_drone()
        step = 0
        
        while self.running:
            now = time.time()
            elapsed = now - self.start_time

            # Decay token velocity gradually if no streaming
            if (now - self.last_token_time) > 1.0:
                self.token_velocity = max(0.0, self.token_velocity * 0.85)

            # Continuous Coprime LFO Respiration:
            # WT Position drifts at 0.07 Hz (~14.3s cycle)
            # Filter Cutoff breathes at 0.11 Hz (~9.1s cycle)
            lfo_wt = 0.20 + (0.28 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.07 * elapsed)))
            base_cutoff = 0.70 - (self.current_tension * 0.40)
            lfo_filter = base_cutoff + (0.12 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.11 * elapsed)))
            
            self.host.set_param("A Position", float(lfo_wt))
            self.host.set_param("Filter 1 Freq", float(max(0.20, min(0.95, lfo_filter))))

            # Gentle arpeggios that track token velocity
            base_sleep = 0.25
            if self.token_velocity > 40:
                sleep_dur = 0.125
                note_prob = 0.85
            elif self.token_velocity > 10:
                sleep_dur = 0.20
                note_prob = 0.60
            else:
                sleep_dur = 0.40   # Slow, spacious ambient breathing
                note_prob = 0.35

            if random.random() < note_prob:
                scale = self.MODES[self.current_mode]
                deg = scale[step % len(scale)]
                octave = 12 if random.random() > 0.4 else 24
                note = self.root_note + octave + deg

                if self.last_arp_note:
                    self.host.note_off(self.last_arp_note)

                vel = int(60 + min(40, self.token_velocity * 0.6))
                self.host.note_on(note, velocity=vel)
                self.last_arp_note = note

            step += 1
            time.sleep(sleep_dur)
