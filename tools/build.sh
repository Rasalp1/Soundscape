#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
rtk python3 tools/build_sound_bank.py
rtk swiftc -O -module-cache-path /tmp/soundscape-swift-cache host/Sources/*.swift -o bin/soundscape-host
rtk cp bin/soundscape-host bin/Soundscape.app/Contents/MacOS/soundscape-host

# The executable lives in an app bundle; sign the bundle after replacement.
rtk codesign --force --sign - bin/Soundscape.app
