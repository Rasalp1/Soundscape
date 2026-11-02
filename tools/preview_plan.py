"""Deterministic calm → flow → shadow → resolution render score."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brain'))
from soundscape.sound_design import patch, modulation
from soundscape.conductor import Conductor
root = Path(__file__).resolve().parents[1]
events = []
def note(t, layer, pitch, velocity, duration):
    events.extend([dict(time=t, layer=layer, note=pitch, velocity=velocity),
                   dict(time=t + duration, layer=layer, note=pitch, velocity=0)])
for t, chord in [(0, Conductor.CALM[0]), (8, Conductor.CALM[1]),
                 (16, Conductor.SHADOW[0]), (24, Conductor.CALM[3])]:
    for i, pitch in enumerate(chord): note(t + i * .075, 0, 48 + pitch, 57, 6.8)
note(0, 2, 36, 58, 27)
for i in range(44):
    if i % 8 in (2, 5): continue
    t = 6 + i * .43
    chord = Conductor.SHADOW[0] if 16 <= t < 24 else Conductor.CALM[1]
    note(t, 1, 60 + chord[i % 5], 52 + i % 4 * 5, .32)
for i in range(700):
    t = i / 25
    tension = .75 if 16 <= t < 24 else .1
    for (layer, name), value in modulation(t, tension, .7 if t > 6 else 0).items():
        events.append(dict(time=t, layer=layer, name=name, value=value))
(root / 'config/preview.json').write_text(json.dumps(dict(patches=[patch(i) for i in range(3)], events=sorted(events, key=lambda e:e['time']))))
