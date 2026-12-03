"""Single-clock generative arrangement with independent Serum instruments."""
import heapq
import itertools
import math
import queue
import threading
import time
from .sentiment_jev import TensionClassifier
from .sound_design import initialize, modulation
from .composer import Composer


class Conductor:
    CUES = {'session_start': (12, 19, 26), 'user_prompt': (19, 26),
            'answer_complete': (16, 23, 26, 31), 'success': (19, 23, 26, 28),
            'session_end': (24, 19, 14, 12), 'review': (12, 16, 19, 23),
            'error': (12, 13), 'clear': (19, 12), 'test': (12, 19)}

    def __init__(self, host, root_note=48, seed=None):
        self.host, self.root_note = host, max(24, min(72, root_note))
        self.classifier = TensionClassifier()
        # Audio scheduling must never wait on the optional remote classifier.
        self.classifier.use_jev = False
        self.composer = Composer(seed)
        self.random = self.composer.random
        self.seed = self.composer.seed
        self.bass_note = None
        self.harmony_duration = 12.0
        self.events = queue.Queue(maxsize=256)
        self.running = False
        self.thread = None
        self.wake = threading.Event()
        self.raw_tension, self.raw_velocity = 0.1, 0.0
        self.tension, self.flow = 0.1, 0.0
        self.current_state, self.current_agent, self.current_mode = 'idle', 'Soundscape', 'Lydian'
        self.pending = []
        self.serial = itertools.count()
        self.note_counts = {}
        self.held = set()
        self.chord = []
        self.chord_index = 0
        self.last_cue = -100.0
        self.last_token = -100.0
        self.owned_parameters = set()
        self.host.on_event = self.handle_host_event

    def start(self):
        if self.running:
            return
        if self.host.request({"cmd": "ping"}, "ping", timeout=1) != 2:
            raise RuntimeError('Running host is outdated. Restart the rebuilt Soundscape host.')
        initialize(self.host)
        print(f'[Conductor] Generative seed: {self.seed}; native Serum modulation active.')
        self.running = True
        self.wake.clear()
        self.thread = threading.Thread(target=self._run, name='soundscape-clock', daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        self.wake.set()
        if self.thread:
            self.thread.join()
        self.pending.clear()
        self.note_counts.clear()
        self.held.clear()
        for layer in range(3):
            self.host.all_off(channel=layer)

    def handle_event(self, event):
        try:
            self.events.put_nowait(event)
        except queue.Full:
            pass  # Bound telemetry backlog; musical timing always takes priority.

    def handle_host_event(self, event):
        if event.get('event') == 'param_changed':
            self.handle_event({'type': 'manual', 'name': event.get('name', ''),
                               'channel': event.get('channel', 0)})

    def trigger_stinger(self, kind):
        self.handle_event({'type': 'cue', 'kind': kind})

    def _on(self, layer, note, velocity):
        if layer == 2:
            for (l, n) in list(self.note_counts.keys()):
                if l == 2 and n != note:
                    self.note_counts.pop((l, n), None)
                    self.host.note_off(n, channel=2)
        key = layer, note
        if key not in self.note_counts:
            self.host.note_on(note, velocity, channel=layer)
        self.note_counts[key] = self.note_counts.get(key, 0) + 1

    def _off(self, layer, note):
        key = layer, note
        count = self.note_counts.get(key, 0)
        if count <= 1:
            self.note_counts.pop(key, None)
            if count == 1:
                self.host.note_off(note, channel=layer)
        else:
            self.note_counts[key] = count - 1

    def _schedule(self, when, action, *args):
        heapq.heappush(self.pending, (when, next(self.serial), action, args))

    def _pluck(self, when, note, velocity=62, duration=0.38):
        self._schedule(when, self._on, 1, note, velocity)
        self._schedule(when + duration, self._off, 1, note)

    def _cue(self, kind, now):
        if now - self.last_cue < 1.5 or kind not in self.CUES:
            return
        self.last_cue = now
        for i, interval in enumerate(self.CUES[kind]):
            self._pluck(now + i * 0.19, self.root_note + interval, 65 + i * 3, 0.65)

    def _event(self, event, now):
        kind = event.get('type')
        if kind == 'manual':
            self.owned_parameters.add((event.get('channel', 0), event['name']))
        elif kind == 'agent_stream':
            dt = max(0.15, now - self.last_token)
            self.raw_velocity = min(80, 0.65 * self.raw_velocity + 0.35 * max(0, event.get('tokens', 10)) / dt)
            self.last_token = now
            self.raw_tension, self.current_state = self.classifier.analyze_event(
                event.get('text', ''), event.get('is_error', False), event.get('is_success', False))
            self.current_agent = event.get('agent', 'Agent')
            if event.get('is_error'): self._cue('error', now)
            elif event.get('is_success'): self._cue('success', now)
        elif kind == 'cue':
            self._cue(event['kind'], now)
        elif kind == 'command':
            self._cue(event.get('command', '').lstrip('/'), now)
        else:
            kind = 'session_end' if kind == 'session_terminate' else kind
            self._cue(kind, now)
            if kind == 'session_end':
                self.raw_velocity, self.raw_tension = 0, 0.1
            self.current_state = kind or 'idle'

    def _harmony(self, now):
        self.current_mode = 'Aeolian' if self.tension > 0.55 else 'Lydian'
        self.chord, bass, self.harmony_duration = self.composer.harmony(self.root_note, self.tension)
        new = set(self.chord)
        # Common tones remain held; release only departing voices.
        for i, note in enumerate(sorted(new - self.held)):
            self._schedule(now + i * self.random.uniform(.045, .13), self._on, 0, note, self.random.randint(49, 65))
        for note in self.held - new:
            self._schedule(now + 2.5, self._off, 0, note)
        self.held = new
        if bass != self.bass_note:
            if self.bass_note is not None:
                self._off(2, self.bass_note)
            self._on(2, bass, self.random.randint(48, 59))
            self.bass_note = bass
        self.chord_index += 1

    def _run(self):
        start = previous = time.monotonic()
        harmony = pulse = status = start
        try:
            while self.running:
                now = time.monotonic()
                dt, previous = min(0.2, now - previous), now
                for _ in range(32):
                    try: self._event(self.events.get_nowait(), now)
                    except queue.Empty: break
                target_flow = min(1, self.raw_velocity / 24) * math.exp(-max(0, now - self.last_token - 2) / 5)
                self.flow += (target_flow - self.flow) * (1 - math.exp(-dt / 1.8))
                self.tension += (self.raw_tension - self.tension) * (1 - math.exp(-dt / 4))
                if now >= harmony:
                    self._harmony(now)
                    harmony = now + self.harmony_duration
                if now >= pulse:
                    note, interval = self.composer.phrase_note(self.chord, self.flow)
                    if note is not None and (self.flow > 0.08 or self.random.random() < 0.28):
                        pitch, velocity, duration = note
                        self._pluck(now, pitch, velocity, duration)
                    pulse = now + interval * (1.0 if self.flow > 0.3 else (2.4 - 1.4 * self.flow))
                while self.pending and self.pending[0][0] <= now:
                    _, _, action, args = heapq.heappop(self.pending)
                    action(*args)
                for (layer, name), value in modulation(now - start, self.tension, self.flow).items():
                    if (layer, name) not in self.owned_parameters:
                        if not self.host.set_param(name, value, channel=layer):
                            raise RuntimeError('Lost the audio host. Restart Soundscape to reload its patches.')
                self.host.set_fx(0.45 + 0.15 * (1 - self.flow) + 0.08 * self.tension, 0.22 + 0.08 * (1 - self.flow))
                if now >= status:
                    self.host.set_status(self.tension, self.current_state, self.current_agent, self.current_mode)
                    status = now + 0.5
                self.wake.wait(max(0, 0.04 - (time.monotonic() - now)))
        finally:
            self.running = False
            for layer in range(3): self.host.all_off(channel=layer)
