#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/build_sound_bank.py
mkdir -p bin/Soundscape.app/Contents/MacOS
swiftc -O -module-cache-path /tmp/soundscape-swift-cache host/Sources/*.swift -o bin/soundscape-host
cp bin/soundscape-host bin/Soundscape.app/Contents/MacOS/soundscape-host

# The executable lives in an app bundle; sign the bundle after replacement.
codesign --force --sign - bin/Soundscape.app
