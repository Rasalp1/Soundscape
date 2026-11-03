#!/usr/bin/env python3
"""Author original harmonic wavetables and local Serum 2.1.5 AU states.

Uses the captured INIT state, not a factory sound. The private state envelope is
version-pinned; fail closed if its layout changes. Requires the zstd CLI.
"""
import math
import os
from pathlib import Path
import plistlib
import struct

ROOT = Path(__file__).resolve().parents[1]
SIZE, FRAMES = 2048, 64
# Oscillators have different jobs, rather than copies of a single spectrum.
TABLES = {
    'Aurora': ('Aurora', 'Halo', 'Silk'),
    'Prism': ('Prism', 'Halo', 'Silk'),
    'Root': ('Root', 'Root', 'Root'),
}


def frame(kind, position):
    if kind not in {'Aurora', 'Halo', 'Silk', 'Prism', 'Root'}:
        raise ValueError(f'Unknown spectrum: {kind}')
    # A periodic spectral path lets scanning cross the table seam gracefully.
    theta = 2 * math.pi * position
    bloom = .5 - .5 * math.cos(theta)
    harmonics = []
    for h in range(1, 65):
        phase = 0.
        if kind == 'Aurora':
            # Hollow resonator constellation: spectral gaps replace the saw-like bed.
            islands = sum(weight * math.exp(-((h-center)/width)**2)
                          for center,width,weight in ((2+2*bloom,1.1,.8),
                              (7+3*math.sin(theta),1.6,.65),(18+6*bloom,2.5,.35)))
            amp = (.18 if h == 1 else 0) + islands / h**.3
            phase = .8 * math.sin(theta + h*.7)
        elif kind == 'Halo':
            # Open harmonic intervals: octave, fifth, major third, natural seventh.
            amp = (1 / h ** .55 if h in (1, 2, 3, 4, 5, 7, 9, 12, 16, 24) else 0)
            amp *= .65 + .35 * math.cos(theta + h * .43)
            phase = 1.1 * math.sin(theta + h * .31)
        elif kind == 'Silk':
            # Breath without a noise loop: diffuse upper harmonic clusters.
            window = math.exp(-((h - (16 + 7 * math.sin(theta))) / 10) ** 2)
            amp = window * (1 - math.exp(-(h / 5) ** 2)) / h ** .55
            phase = h * h * 2.399963229728653 + .18 * math.sin(theta + h)
        elif kind == 'Prism':
            amp = (1 / h ** 1.5 if h in (1, 2, 3, 5, 8, 13, 21) else 0)
            amp *= .5 + .5 * math.cos(theta + h * .37) ** 2
        else:
            amp = (1 / h ** 2.5 if h % 2 else .12 * bloom / h ** 2)
        harmonics.append((h, amp, phase))
    values = [sum(a * math.sin(2 * math.pi * h * i / SIZE + phase)
                  for h, a, phase in harmonics) for i in range(SIZE)]
    # Match energy through the scan; cap unusually high crest factors safely.
    rms = math.sqrt(sum(v * v for v in values) / SIZE)
    gain = min((.18 if kind in ('Aurora', 'Halo') else .30) / rms, .85 / max(abs(v) for v in values))
    return [v * gain for v in values]


def chunk(tag, data):
    return tag + struct.pack('<I', len(data)) + data + (b'\0' if len(data) % 2 else b'')


def wavetable(kind, path):
    samples = [v for f in range(FRAMES) for v in frame(kind, f / (FRAMES - 1))]
    payload = chunk(b'fmt ', struct.pack('<HHIIHH', 3, 1, 44100, 176400, 4, 32))
    payload += chunk(b'clm ', b'<!>2048 10000000')
    payload += chunk(b'data', struct.pack('<%df' % len(samples), *samples))
    path.write_bytes(b'RIFF' + struct.pack('<I', len(payload) + 4) + b'WAVE' + payload)


def build_state(name, destination):
    from serum_state import unpack, pack
    from native_patch import configure
    state = plistlib.loads((ROOT / 'config/serum-init.aupreset').read_bytes())
    header, processor = unpack(state['Processor State'])
    ch, controller = unpack(state['Controller State'])
    if header['productVersion'] != '2.1.5':
        raise ValueError('State adapter requires Serum 2.1.5')
    for i, table_name in enumerate(TABLES[name]):
        table = ROOT / 'assets/wavetables' / (table_name + '.wav')
        oscillator = processor[f'Oscillator{i}'][f'WTOsc{i}']
        oscillator['relativePathToWT'] = os.path.relpath(table.resolve(),
            '/Library/Audio/Presets/Xfer Records/Serum 2 Presets/Tables')
        oscillator['numFrames'] = SIZE * FRAMES
    role = tuple(TABLES).index(name)
    configure(processor, controller, role)
    state['Processor State'] = pack(header, processor)
    state['Controller State'] = pack(ch, controller)
    destination.write_bytes(plistlib.dumps(state))


def main():
    (ROOT / 'assets/wavetables').mkdir(parents=True, exist_ok=True)
    for name in sorted({table for tables in TABLES.values() for table in tables}):
        wavetable(name, ROOT / 'assets/wavetables' / (name + '.wav'))
        print('Built table', name)
    for name in TABLES:
        build_state(name, ROOT / 'config' / (name + '.aupreset'))
        print('Built patch', name)

if __name__ == '__main__':
    main()
