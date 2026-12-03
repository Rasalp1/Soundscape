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
    def request(self, *args, **kwargs): return 2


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

    def test_root_bass_strictly_monophonic(self):
        h = Host(); c = Conductor(h)
        c._on(2, 36, 60)
        self.assertEqual([call[0] for call in h.calls], ['on'])
        self.assertEqual(c.note_counts, {(2, 36): 1})
        # Playing another root note immediately releases the previous one
        c._on(2, 40, 65)
        self.assertEqual([call[0] for call in h.calls], ['on', 'off', 'on'])
        self.assertEqual(h.calls[1], ('off', (36,), {'channel': 2}))
        self.assertEqual(h.calls[2], ('on', (40, 65), {'channel': 2}))
        self.assertEqual(c.note_counts, {(2, 40): 1})
        # Non-root layers still support multiple voices
        c._on(1, 72, 60)
        c._on(1, 76, 60)
        self.assertIn((1, 72), c.note_counts)
        self.assertIn((1, 76), c.note_counts)
        self.assertEqual(patch(2)['Mono Toggle'], 1.0)

    def test_common_chord_tones_remain_held_and_transpose(self):
        h = Host(); c = Conductor(h, root_note=50, seed=17)
        c.composer.harmony = lambda root, tension: ([root, root+7, root+14, root+16], 38, 12)
        c._harmony(0)
        while c.pending:
            _, _, f, args = heapq.heappop(c.pending); f(*args)
        self.assertEqual(c.held, {50,57,64,66})
        h.calls.clear()
        c.composer.harmony = lambda root, tension: ([root, root+9, root+14, root+19], 38, 12)
        c._harmony(20)
        while c.pending:
            _, _, f, args = heapq.heappop(c.pending); f(*args)
        self.assertFalse(any(call[1][0] in (50,64) for call in h.calls))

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
        for name in ('Aurora', 'Halo', 'Silk', 'Prism', 'Root'):
            data = (ROOT / 'assets/wavetables' / (name + '.wav')).read_bytes()
            offset = data.index(b'data') + 8
            values = struct.unpack('<%df' % ((len(data) - offset) // 4), data[offset:])
            self.assertEqual(len(values), 64 * 2048)
            self.assertLessEqual(max(map(abs, values)), .851)
            for start in range(0, len(values), 2048):
                self.assertLess(abs(sum(values[start:start+2048]) / 2048), 1e-6)
            self.assertTrue(values[:2048] != values[2048 * 17:2048 * 18])
            frames = [values[start:start+2048] for start in range(0,len(values),2048)]
            energy = [math.sqrt(sum(v*v for v in frame)/2048) for frame in frames]
            self.assertLess(max(energy)/min(energy), 1.12, name)
            self.assertLess(max(abs(a-b) for a,b in zip(frames[0],frames[-1])), 1e-6, name)
            self.assertLess(max(math.sqrt(sum((a-b)**2 for a,b in zip(left,right))/2048)
                                for left,right in zip(frames,frames[1:])), .09, name)
            tables.append(values)
        self.assertNotEqual(tables[0], tables[1])

    def test_native_modulation_and_effects_are_programmed(self):
        import plistlib
        sys.path.insert(0, str(ROOT / 'tools'))
        from serum_state import unpack, pack
        for role in ('Aurora','Prism','Root'):
            state = plistlib.loads((ROOT / 'config' / (role+'.aupreset')).read_bytes())
            header, processor = unpack(state['Processor State'])
            self.assertEqual(unpack(pack(header, processor))[1], processor)
            self.assertEqual(processor['ModSlot0']['source'], [6,25])
            self.assertGreater(processor['ModSlot0']['plainParams']['kParamAmount'], 0)
            self.assertEqual(processor['LFO0']['plainParams']['kParamMode'], 'Free')
            expected_fx = 0 if role == 'Root' else 3
            self.assertEqual(len(processor['FXRack0']['FX']), expected_fx)
            if role == 'Root':
                routes = [v for k,v in processor.items() if k.startswith('ModSlot') and 'destModuleTypeString' in v]
                self.assertFalse(any('FX' in r.get('destModuleTypeString', '') for r in routes))
            self.assertEqual(processor['VoiceFilter1']['plainParams']['kParamEnable'], 1)

    def test_pad_uses_three_complementary_tables_and_independent_motion(self):
        import plistlib
        sys.path.insert(0, str(ROOT / 'tools'))
        from serum_state import unpack
        state = plistlib.loads((ROOT / 'config/Aurora.aupreset').read_bytes())
        processor = unpack(state['Processor State'])[1]
        paths = [processor[f'Oscillator{i}'][f'WTOsc{i}']['relativePathToWT'] for i in range(3)]
        self.assertEqual(len(set(paths)), 3)
        base = Path('/Library/Audio/Presets/Xfer Records/Serum 2 Presets/Tables')
        for path in paths:
            self.assertTrue((base / path).resolve().is_file())
        routes = [v for k,v in processor.items() if k.startswith('ModSlot')]
        for osc in range(3):
            self.assertTrue(any(r.get('destModuleTypeString') == 'WTOsc' and
                                r['destModuleID'] == osc and r['source'][0] in (6,7,8,9)
                                for r in routes))
        rates = [processor[f'LFO{i}']['plainParams']['kParamRate'] for i in range(4)]
        self.assertEqual(len(set(rates)), 4)
        self.assertEqual(patch(0)['C Enable'], 1)
        self.assertEqual(patch(2)['C Enable'], 0)

    def test_harmony_and_phrases_vary_without_leaving_safe_register(self):
        from soundscape.composer import Composer
        composer = Composer(191)
        chords = set(); rhythms = set(); notes = set()
        for i in range(300):
            chord, bass, duration = composer.harmony(48, (i%3)/2)
            chords.add(tuple(chord))
            self.assertTrue(all(24 <= n <= 108 for n in chord))
            self.assertEqual(len(chord),len(set(chord)))
            self.assertTrue(24 <= bass <= 55 and 8.5 <= duration <= 17.5)
            for _ in range(12):
                note, interval = composer.phrase_note(chord, .8)
                rhythms.add(round(interval,2))
                if note:
                    notes.add(note[0]);self.assertTrue(60<=note[0]<=96)
        self.assertGreater(len(chords),100)
        self.assertGreater(len(rhythms),20)
        self.assertGreater(len(notes),12)

    def test_fresh_entropy_by_default_and_replay_with_explicit_seed(self):
        from soundscape.composer import Composer
        with mock_patch('soundscape.composer.secrets.randbits', side_effect=[11,22]):
            self.assertEqual(Composer().seed,11)
            self.assertEqual(Composer().seed,22)
        a,b = Composer(12),Composer(12)
        self.assertEqual([a.harmony(48,.2) for _ in range(20)],
                         [b.harmony(48,.2) for _ in range(20)])

    def test_manual_ownership_is_scoped_to_instance(self):
        c = Conductor(Host())
        c.handle_host_event({'event':'param_changed','name':'Macro 1','channel':1})
        c._event(c.events.get_nowait(),0)
        self.assertEqual(c.owned_parameters,{(1,'Macro 1')})

    def test_rejects_outdated_host(self):
        host=Host();host.request=lambda *a,**k:None
        with self.assertRaisesRegex(RuntimeError,'outdated'):Conductor(host).start()

    def test_menubar_quit_state_lifecycle(self):
        import tempfile
        import time
        from soundscape.cli import is_menubar_quit, set_menubar_quit, clear_menubar_quit, get_menubar_quit_time

        with tempfile.TemporaryDirectory() as td:
            with mock_patch('soundscape.cli.CONFIG_DIR', td), \
                 mock_patch('soundscape.cli.MENUBAR_QUIT_FILE', f'{td}/menubar_quit'):

                clear_menubar_quit()
                self.assertFalse(is_menubar_quit())

                now = time.time()
                set_menubar_quit(now)
                self.assertTrue(is_menubar_quit())
                self.assertAlmostEqual(get_menubar_quit_time(), now, places=2)

                clear_menubar_quit()
                self.assertFalse(is_menubar_quit())

    def test_agent_watcher_min_session_time_filtering(self):
        import tempfile
        import time
        from soundscape.agent_watcher import AgentWatcher

        with tempfile.TemporaryDirectory() as td:
            claude_dir = Path(td) / "claude"
            claude_dir.mkdir()
            old_file = claude_dir / "old_session.jsonl"
            old_file.write_text('{"type": "user", "message": {"content": "hello"}}\n')

            events = []
            quit_time = time.time() + 10.0  # Set quit time in future of old_file birthtime

            watcher = AgentWatcher(on_event=events.append, min_session_time=quit_time)
            watcher.claude_projects_dir = str(claude_dir)
            watcher.codex_sessions_dir = str(td)
            watcher.antigravity_brain_dir = str(td)

            # Old session must NOT trigger session_start
            watcher._tail_claude_transcripts()
            self.assertEqual(len([e for e in events if e.get("type") == "session_start"]), 0)

            # A session with min_session_time in past SHOULD trigger session_start
            events.clear()
            watcher2 = AgentWatcher(on_event=events.append, min_session_time=quit_time - 100.0)
            watcher2.claude_projects_dir = str(claude_dir)
            watcher2.codex_sessions_dir = str(td)
            watcher2.antigravity_brain_dir = str(td)
            watcher2._tail_claude_transcripts()
            self.assertEqual(len([e for e in events if e.get("type") == "session_start"]), 1)
            self.assertEqual(events[0]["agent"], "Claude Code")

    def test_host_client_menubar_quit_detection(self):
        from soundscape.host_client import HostClient
        client = HostClient()
        self.assertFalse(client.was_menubar_quit())
        client.menubar_quit_received = True
        self.assertTrue(client.was_menubar_quit())

if __name__ == '__main__': unittest.main()
