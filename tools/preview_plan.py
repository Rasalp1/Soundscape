"""Deterministic calm → flow → shadow → resolution render score."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brain'))
from soundscape.sound_design import patch, modulation
from soundscape.composer import Composer
root = Path(__file__).resolve().parents[1]
events = []
def note(t, layer, pitch, velocity, duration):
    events.extend([dict(time=t, layer=layer, note=pitch, velocity=velocity),
                   dict(time=t + duration, layer=layer, note=pitch, velocity=0)])
composer = Composer(seed=191)
for t in (0, 8, 16, 24):
    chord, bass, _ = composer.harmony(48, .75 if t == 16 else .1)
    for i, pitch in enumerate(chord): note(t + i * .075, 0, pitch, 57, 6.8)
    note(t, 2, bass, 53, 6.8)
    cursor = t + .6
    while cursor < min(t + 7, 28):
        gesture, interval = composer.phrase_note(chord, .7 if t else .2)
        if gesture:
            pitch, velocity, duration = gesture
            note(cursor, 1, pitch, velocity, duration)
        cursor += interval
for i in range(700):
    t = i / 25
    tension = .75 if 16 <= t < 24 else .1
    for (layer, name), value in modulation(t, tension, .7 if t > 6 else 0).items():
        events.append(dict(time=t, layer=layer, name=name, value=value))
(root / 'config/preview.json').write_text(json.dumps(dict(patches=[patch(i) for i in range(3)], events=sorted(events, key=lambda e:e['time']))))
