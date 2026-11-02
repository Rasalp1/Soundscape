#!/usr/bin/env python3
"""Audible 60-second demo of the current Aurora / Prism / Root arrangement.

Stop any existing conductor before running. This configures the shared host.
For regression assertions use: python3 -m unittest discover -s tests -v
See Lush_Synthesizer_Soundscapes.md and docs/SOUND_DESIGN_WORKFLOW.md.
"""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent / 'brain'))
from soundscape.cli import check_or_start_host
from soundscape.conductor import Conductor
from soundscape.host_client import HostClient


def main():
    client = HostClient()
    if not check_or_start_host(client):
        raise SystemExit('Build and start the current host first.')
    conductor = Conductor(client)
    try:
        conductor.start()
        print('Aurora pad + Root foundation + sparse Prism notes; playing for 60 seconds.')
        print('Stop with Ctrl+C. The shared host must not have another conductor running.')
        time.sleep(60)
    except KeyboardInterrupt:
        pass
    finally:
        conductor.stop()
        client.close()


if __name__ == '__main__':
    main()
