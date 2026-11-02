"""Single-clock generative arrangement with independent Serum instruments."""
import heapq
import itertools
import math
import queue
import random
import threading
import time
from .sentiment_jev import TensionClassifier
from .sound_design import initialize, modulation


class Conductor:
    # Open voicings leave room for the bass and sparse upper-register counterpoint.
    CALM = [(0, 7, 14, 16, 23), (0, 9, 16, 19, 26),
            (0, 7, 12, 16, 21), (0, 7, 14, 19, 23)]
    SHADOW = [(0, 7, 14, 15, 22), (0, 8, 15, 19, 26),
              (0, 5, 12, 15, 22), (0, 7, 13, 20, 25)]
    CUES = {'session_start': (12, 19, 26), 'user_prompt': (19, 26),
            'answer_complete': (16, 23, 26, 31), 'success': (19, 23, 26, 28),
            'session_end': (24, 19, 14, 12), 'review': (12, 16, 19, 23),
            'error': (12, 13), 'clear': (19, 12), 'test': (12, 19)}

    def __init__(self, host, root_note=48, seed=17):
        self.host, self.root_note = host, max(24, min(72, root_note))
        self.classifier = TensionClassifier()
        # Audio scheduling must never wait on the optional remote classifier.
        self.classifier.use_jev = False
        self.random = random.Random(seed)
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
        initialize(self.host)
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
            self.handle_event({'type': 'manual', 'name': event.get('name', '')})

    def trigger_stinger(self, kind):
        self.handle_event({'type': 'cue', 'kind': kind})

    def _on(self, layer, note, velocity):
        key = layer, note
        if key not in self.note_counts:
            self.host.note_on(note, velocity, channel=layer)
        self.note_counts[key] = self.note_counts.get(key, 0) + 1

    def _off(self, layer, note):
        key = layer, note
        count = self.note_counts.get(key, 0)
        if count <= 1:
            self.note_counts.pop(key, None)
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
            self.owned_parameters.add((0, event['name']))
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
        progression = self.SHADOW if self.tension > 0.55 else self.CALM
        self.current_mode = 'Aeolian' if self.tension > 0.55 else 'Lydian'
        self.chord = [self.root_note + i for i in progression[self.chord_index % 4]]
        new = set(self.chord)
        # Common tones remain held; release only departing voices.
        for i, note in enumerate(sorted(new - self.held)):
            self._schedule(now + i * 0.075, self._on, 0, note, self.random.randint(49, 65))
        for note in self.held - new:
            self._schedule(now + 1.5, self._off, 0, note)
        self.held = new
        if self.chord_index == 0:
            self._on(2, self.root_note - 12, 58)
        self.chord_index += 1

    def _run(self):
        start = previous = time.monotonic()
        harmony = pulse = status = start
        step = 0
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
                    harmony = now + (16, 20, 16, 24)[(self.chord_index - 1) % 4]
                if now >= pulse:
                    # A repeatable eight-step motif with breathing space and accents.
                    pattern = (0, 2, None, 1, 3, None, 2, 4)
                    degree = pattern[step % 8]
                    if degree is not None and self.chord and self.random.random() < 0.16 + 0.72 * self.flow:
                        self._pluck(now, min(108, self.chord[degree] + 12),
                                    int(37 + 30 * self.flow + (8 if step % 4 == 0 else 0)))
                    step += 1
                    pulse = now + 0.43 * (1.07 if step % 2 else 0.93)
                while self.pending and self.pending[0][0] <= now:
                    _, _, action, args = heapq.heappop(self.pending)
                    action(*args)
                for (layer, name), value in modulation(now - start, self.tension, self.flow).items():
                    if (layer, name) not in self.owned_parameters:
                        self.host.set_param(name, value, channel=layer)
                self.host.set_fx(0.25 + 0.06 * (1 - self.flow) - 0.06 * self.tension,
                                 0.10 + 0.07 * self.flow)
                if now >= status:
                    self.host.set_status(self.tension, self.current_state, self.current_agent, self.current_mode)
                    status = now + 0.5
                self.wake.wait(max(0, 0.04 - (time.monotonic() - now)))
        finally:
            for layer in range(3): self.host.all_off(channel=layer)
