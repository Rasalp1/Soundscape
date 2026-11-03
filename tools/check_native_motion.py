"""A/B render native matrix movement with a held note and NO external automation.

Requires installed Serum. Uses temporary plans/audio; does not alter live host.
"""
from array import array
import json
import plistlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brain'))
from soundscape.sound_design import patch
from serum_state import unpack
ROOT = Path(__file__).resolve().parents[1]


def samples(path):
    data=path.read_bytes();offset=12
    while offset+8 <= len(data):
        kind=data[offset:offset+4];length=struct.unpack_from('<I',data,offset+4)[0]
        if kind==b'data':
            result=array('f');result.frombytes(data[offset+8:offset+8+length]);return result
        offset+=8+length+(length%2)
    raise ValueError('Missing WAV data')


def main():
    with tempfile.TemporaryDirectory(prefix='soundscape-motion-') as directory:
        directory=Path(directory);audio=[]
        for enabled in (False,True):
            patches=[patch(i) for i in range(3)]
            patches[0].update({'A Unison':0,'B Enable':0,'C Enable':0,'A Rand Phase':0,
                              'Env 1 Attack':0,'Env 1 Sustain':1,'Macro 1':.85})
            if not enabled:
                state = plistlib.loads((ROOT / 'config/Aurora.aupreset').read_bytes())
                processor = unpack(state['Processor State'])[1]
                patches[0].update({f'Mod {int(key[7:])+1} Amount':.5
                    for key, route in processor.items()
                    if key.startswith('ModSlot') and route.get('source', [0])[0] in (6,7,8,9)})
            plan=dict(duration=12.,patches=patches,events=[dict(time=0.,layer=0,note=60,velocity=70)])
            source=directory/f'{enabled}.json';output=directory/f'{enabled}.wav'
            source.write_text(json.dumps(plan))
            subprocess.run(['swift','-module-cache-path','/tmp/soundscape-swift-cache',
                            'tools/render_preview.swift',str(source),str(output)],cwd=ROOT,check=True)
            audio.append(samples(output))
        # Ignore attack/startup and compare exactly the same sustained input.
        off,on=(x[44100*2:] for x in audio)
        ratio=(sum((a-b)**2 for a,b in zip(off,on))/sum(a*a for a in off))**.5
        print(f'Native matrix A/B relative RMS difference: {ratio:.4f}')
        assert ratio > .03, 'Native matrix produced no measurable change without external automation'

if __name__=='__main__':main()
