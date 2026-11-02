import heapq
import json
import math
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch as mock_patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'brain'))
from soundscape.conductor import Conductor
from soundscape.sound_design import patch, modulation, initialize


class Host:
    def __init__(self): self.calls = []
    def note_on(self, *args, **kwargs): self.calls.append(('on', args, kwargs))
    def note_off(self, *args, **kwargs): self.calls.append(('off', args, kwargs))
    def all_off(self, **kwargs): self.calls.append(('all_off', kwargs))
    def load_state(self, *args, **kwargs): return True
    def set_param(self, *args, **kwargs): return True
    def set_fx(self, *args): pass


class EngineTests(unittest.TestCase):
    def test_patch_parameters_exist_in_installed_serum(self):
        parameters = {p['name'] for p in json.loads((ROOT / 'config/serum-parameters.json').read_text())}
        for layer in range(3):
            self.assertFalse(set(patch(layer)) - parameters)
        for (_, name), value in modulation(100, .8, .7).items():
            self.assertIn(name, parameters)

    def test_modulation_bounds_and_continuity(self):
        previous = modulation(0, 1, 1)
        for i in range(1, 15000):
            current = modulation(i * .04, 1, 1)
            for key, value in current.items():
                self.assertTrue(0 <= value <= 1)
                self.assertLess(abs(value - previous[key]), .01)
            previous = current

    def test_shared_notes_release_only_after_last_owner(self):
        h = Host(); c = Conductor(h)
        c._on(1, 72, 60); c._on(1, 72, 70)
        c._off(1, 72)
        self.assertEqual([call[0] for call in h.calls], ['on'])
        c._off(1, 72)
        self.assertEqual([call[0] for call in h.calls], ['on', 'off'])

    def test_common_chord_tones_remain_held_and_transpose(self):
        h = Host(); c = Conductor(h, root_note=50)
        c._harmony(0)
        while c.pending:
            _, _, f, args = heapq.heappop(c.pending); f(*args)
        self.assertEqual(c.held, {50 + x for x in c.CALM[0]})
        h.calls.clear(); c._harmony(20)
        while c.pending:
            _, _, f, args = heapq.heappop(c.pending); f(*args)
        self.assertFalse(any(call[1][0] == 50 for call in h.calls))

    def test_shutdown_cancels_future_notes_on_every_layer(self):
        h = Host(); c = Conductor(h)
        c._cue('success', 10)
        self.assertTrue(c.pending)
        c.stop()
        self.assertFalse(c.pending)
        self.assertEqual(h.calls, [('all_off', {'channel': i}) for i in range(3)])

    def test_failed_state_load_prevents_start(self):
        h = Host(); h.load_state = lambda *a, **k: False
        c = Conductor(h)
        with self.assertRaises(RuntimeError): c.start()
        self.assertFalse(c.running)

    def test_tables_have_no_dc_and_are_distinct(self):
        tables = []
        for name in ('Aurora', 'Prism', 'Root'):
            data = (ROOT / 'assets/wavetables' / (name + '.wav')).read_bytes()
            offset = data.index(b'data') + 8
            values = struct.unpack('<%df' % ((len(data) - offset) // 4), data[offset:])
            self.assertEqual(len(values), 64 * 2048)
            self.assertLessEqual(max(map(abs, values)), .851)
            for start in range(0, len(values), 2048):
                self.assertLess(abs(sum(values[start:start+2048]) / 2048), 1e-6)
            self.assertTrue(values[:2048] != values[2048 * 17:2048 * 18])
            tables.append(values)
        self.assertNotEqual(tables[0], tables[1])

if __name__ == '__main__': unittest.main()
