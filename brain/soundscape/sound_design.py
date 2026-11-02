"""Three authored Serum voices. Values are normalized AU parameters (not seconds)."""
from pathlib import Path
import math

BANK = Path(__file__).resolve().parents[2] / 'config'


def patch(role):
    settings = {
        'Main Vol': 0.42, 'Bus 1 Vol': 0.50,
        'A Enable': 1, 'B Enable': int(role == 0), 'C Enable': 0,
        'Sub Enable': 0, 'Noise Enable': 0,
        'A Level': 0.48, 'B Level': 0.16,
        'A Unison': 4 / 15 if role == 0 else (2 / 15 if role == 1 else 0),
        'B Unison': 2 / 15,
        'A Uni Detune': 0.12, 'B Uni Detune': 0.09,
        'A Uni Width': 0.78 if role != 2 else 0,
        'B Uni Width': 0.85, 'B Octave': 0.625,
        'A Fine': 0.5, 'B Fine': 0.5, 'A Pan': 0.5,
        'A Rand Phase': 0.75 if role != 2 else 0,
        'A WT Pos': 0.30, 'B WT Pos': 0.65,
        'Filter 1 On': 1, 'Filter 1 Type': 0.009345794,
        'Filter 1 Freq': (0.48, 0.65, 0.32)[role],
        'Filter 1 Res': 0.12, 'Filter 1 Drive': 0.10,
        'Filter 1 Wet': 1, 'Filter 1>BUS1': 1,
        'A>Filter Balance': 0, 'B>Filter Balance': 0,
        'A>BUS1': 0, 'B>BUS1': 0,
        'Env 1 Attack': (0.54, 0.08, 0.38)[role],
        'Env 1 Decay': (0.55, 0.48, 0.45)[role],
        'Env 1 Sustain': (0.78, 0.0, 0.70)[role],
        'Env 1 Release': (0.65, 0.48, 0.55)[role],
    }
    return settings


def initialize(host):
    for layer, name in enumerate(('Aurora', 'Prism', 'Root')):
        path = BANK / (name + '.aupreset')
        if not path.exists() or not host.load_state(path, channel=layer):
            raise RuntimeError(f'Cannot load {name}; build the sound bank and restart the rebuilt host.')
        for parameter, value in patch(layer).items():
            if not host.set_param(parameter, value, channel=layer, confirmed=True):
                raise RuntimeError(f'Connection lost programming {name}: {parameter}')
    host.set_fx(0.24, 0.12)


def modulation(seconds, tension, flow):
    """Bounded, continuous slow modulation with distinct spectral trajectories."""
    return {
        (0, 'A WT Pos'): 0.42 + 0.23 * math.sin(seconds * 0.109) + 0.08 * math.sin(seconds * 0.047),
        (0, 'B WT Pos'): 0.52 + 0.27 * math.sin(seconds * 0.071 + 1.8),
        (0, 'A Fine'): 0.5 + 0.008 * math.sin(seconds * 0.31),
        (0, 'B Fine'): 0.5 + 0.007 * math.sin(seconds * 0.23 + 1),
        (0, 'Filter 1 Freq'): 0.45 + 0.06 * math.sin(seconds * 0.083) + 0.13 * tension,
        (0, 'Filter 1 Drive'): 0.10 + 0.16 * tension,
        (0, 'B Level'): 0.12 + 0.06 * (1 - tension),
        (1, 'A WT Pos'): 0.48 + 0.31 * math.sin(seconds * 0.137 + 0.7),
        (1, 'Filter 1 Freq'): 0.56 + 0.12 * flow + 0.05 * math.sin(seconds * 0.19),
        (1, 'A Pan'): 0.5 + 0.17 * math.sin(seconds * 0.163),
        (2, 'A WT Pos'): 0.18 + 0.30 * tension + 0.07 * math.sin(seconds * 0.053),
        (2, 'Filter 1 Drive'): 0.08 + 0.18 * tension,
    }
