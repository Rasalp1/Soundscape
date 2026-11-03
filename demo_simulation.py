#!/usr/bin/env python3
"""Audible synthetic-agent demonstration of the current three-voice engine.

Calm → token flow → errors → review → success → ambient rest. Tension modifies
existing voices; it does not activate a fourth instrument. Only one conductor
may use the shared host at a time. See docs/SOUND_DESIGN_WORKFLOW.md.
"""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent / 'brain'))
from soundscape.host_client import HostClient
from soundscape.conductor import Conductor
from soundscape.cli import check_or_start_host


def main():
    client = HostClient()
    if not check_or_start_host(client):
        raise SystemExit('Build and start the current host first.')
    conductor = Conductor(client)

    def event(kind, **details):
        conductor.handle_event(dict(type=kind, agent='Demo', session_id='sound-design-demo', **details))

    try:
        conductor.start()
        print('Calm: held Aurora harmony, Root foundation, occasional Prism notes.')
        event('session_start')
        time.sleep(5)
        event('user_prompt')
        time.sleep(3)

        print('Flow: greater Prism note probability and velocity, with varied phrase timing.')
        for _ in range(25):
            event('agent_stream', text='Writing parser nodes', tokens=30)
            time.sleep(.4)

        print('Tension: more filter drive and spectral change; Shadow chosen at a chord boundary.')
        for _ in range(10):
            event('agent_stream', text='Compilation failed', tokens=15, is_error=True)
            time.sleep(1)
        time.sleep(10)

        print('Review: ascending Prism cue, subject to the shared cue cooldown.')
        event('command', command='/review')
        time.sleep(3)

        print('Resolution: repeated successful events lower tension; harmony changes at its boundary.')
        for _ in range(10):
            event('agent_stream', text='Tests passed', tokens=10, is_success=True)
            time.sleep(1)
        event('answer_complete')
        time.sleep(4)

        print('Session end: descending cue and return to ambient rest, not silence.')
        event('session_end')
        time.sleep(8)
    except KeyboardInterrupt:
        pass
    finally:
        conductor.stop()
        client.close()
    print('Demo stopped; all three instruments received all-notes-off.')


if __name__ == '__main__':
    main()
