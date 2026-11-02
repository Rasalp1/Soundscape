#!/usr/bin/env python3
"""Author original harmonic wavetables and local Serum 2.1.5 AU states.

Uses the captured INIT state, not a factory sound. The private state envelope is
version-pinned; fail closed if its layout changes. Requires the zstd CLI.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import plistlib
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SIZE, FRAMES = 2048, 64


def frame(kind, position):
    harmonics = []
    for h in range(1, 49):
        if kind == 'Aurora':
            # Moving broad formant on a rolled-off string spectrum.
            formant = math.exp(-((h - (3 + 12 * position)) / 3.5) ** 2)
            amp = (0.8 / h ** 1.7 + 0.14 * formant / h ** 0.5)
        elif kind == 'Prism':
            # Sparse harmonic glass; upper partials emerge through the scan.
            amp = (1 / h ** 1.5 if h in (1, 2, 3, 5, 8, 13, 21) else 0)
            amp *= 0.5 + 0.5 * math.cos(position * math.pi * 2 + h * 0.37) ** 2
        else:
            amp = (1 / h ** 2.5 if h % 2 else 0.12 * position / h ** 2)
        harmonics.append((h, amp))
    values = [sum(a * math.sin(2 * math.pi * h * i / SIZE)
                  for h, a in harmonics) for i in range(SIZE)]
    peak = max(abs(v) for v in values)
    return [v * 0.85 / peak for v in values]


def chunk(tag, data):
    return tag + struct.pack('<I', len(data)) + data + (b'\0' if len(data) % 2 else b'')


def wavetable(kind, path):
    samples = [v for f in range(FRAMES) for v in frame(kind, f / (FRAMES - 1))]
    payload = chunk(b'fmt ', struct.pack('<HHIIHH', 3, 1, 44100, 176400, 4, 32))
    payload += chunk(b'clm ', b'<!>2048 10000000')
    payload += chunk(b'data', struct.pack('<%df' % len(samples), *samples))
    path.write_bytes(b'RIFF' + struct.pack('<I', len(payload) + 4) + b'WAVE' + payload)


def cbor_text(text):
    data = text.encode()
    return (bytes([0x60 + len(data)]) if len(data) < 24 else
            b'\x78' + bytes([len(data)]) if len(data) < 256 else
            b'\x79' + struct.pack('>H', len(data))) + data


def build_state(table, destination):
    state = plistlib.loads((ROOT / 'config/serum-init.aupreset').read_bytes())
    blob = state['Processor State']
    header_size = struct.unpack_from('<Q', blob, 9)[0]
    header = json.loads(blob[17:17 + header_size])
    if header['productVersion'] != '2.1.5':
        raise ValueError('State adapter requires Serum 2.1.5')
    offset = 17 + header_size
    unpacked_size, encoding = struct.unpack_from('<II', blob, offset)
    if encoding != 2:
        raise ValueError('Unexpected state encoding')
    raw = subprocess.run(['zstd', '-d', '-q', '-c'], input=blob[offset + 8:],
                         capture_output=True, check=True).stdout
    assert len(raw) == unpacked_size
    old = cbor_text('S2 Tables/Default Shapes.wav')
    assert raw.count(old) == 3
    raw = raw.replace(old, cbor_text(os.path.relpath(table.resolve(), '/Library/Audio/Presets/Xfer Records/Serum 2 Presets/Tables')))
    # numFrames in this state denotes sample count, not wavetable cycles.
    old_size = cbor_text('numFrames') + b'\x19\x48\x00'
    assert raw.count(old_size) == 3
    raw = raw.replace(old_size, cbor_text('numFrames') + b'\x1a' + struct.pack('>I', SIZE * FRAMES))
    header['hash'] = hashlib.md5(raw).hexdigest()
    encoded = json.dumps(header, separators=(',', ':')).encode()
    packed = subprocess.run(['zstd', '-q', '-c'], input=raw, capture_output=True, check=True).stdout
    state['Processor State'] = b'XferJson\0' + struct.pack('<Q', len(encoded)) + encoded + struct.pack('<II', len(raw), 2) + packed
    destination.write_bytes(plistlib.dumps(state))


def main():
    for name in ('Aurora', 'Prism', 'Root'):
        table = ROOT / 'assets/wavetables' / (name + '.wav')
        wavetable(name, table)
        build_state(table, ROOT / 'config' / (name + '.aupreset'))
        print('Built', name)

if __name__ == '__main__':
    main()
