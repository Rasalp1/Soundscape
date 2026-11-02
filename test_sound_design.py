#!/usr/bin/env python3
"""Audible audition of the three authored patches, using shared configuration.

This replaces the old maximum-unison knob sweep. Stop any existing conductor
before running: the demo loads the current bank into the shared host and leaves
it configured. These are listening examples, not automated regression tests.
"""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent / 'brain'))
from soundscape.cli import check_or_start_host
from soundscape.host_client import HostClient
from soundscape.sound_design import initialize, modulation


def main():
    client = HostClient()
    if not check_or_start_host(client):
        raise SystemExit('Build and start the current host first.')
    try:
        initialize(client)
        for layer, name, notes, hold in (
            (0, 'Aurora: moving-formant pad', [48, 55, 62, 64, 71], 10),
            (1, 'Prism: harmonic glass plucks', [72, 79, 86], 0.35),
            (2, 'Root: one-voice low foundation', [36], 8),
        ):
            print(name)
            for note in notes:
                client.note_on(note, velocity=58, channel=layer)
            start = time.monotonic()
            while time.monotonic() - start < hold:
                for (target, parameter), value in modulation(time.monotonic() - start, .1, .3).items():
                    if target == layer:
                        client.set_param(parameter, value, channel=target)
                time.sleep(.04)
            for note in notes:
                client.note_off(note, channel=layer)
            time.sleep(6)  # Leave room to hear envelope and effect tails.
    except KeyboardInterrupt:
        pass
    finally:
        for layer in range(3):
            client.all_off(channel=layer)
        client.close()


if __name__ == '__main__':
    main()
