#!/bin/bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )/.." >/dev/null 2>&1 && pwd )"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
export PYTHONUNBUFFERED=1

LOG_DIR="$HOME/Library/Logs/Soundscape"
mkdir -p "$LOG_DIR"

MARKER="$HOME/.config/soundscape/menubar_quit"
TMP_MARKER="/tmp/soundscape_menubar_quit"

if [ ! -f "$MARKER" ] && [ ! -f "$TMP_MARKER" ]; then
    # Launch native Menu Bar Host app if not running
    if ! pgrep -f "Soundscape.app/Contents/MacOS/soundscape-host" > /dev/null 2>&1; then
        echo "[Daemon] Starting Soundscape.app..."
        open "$DIR/bin/Soundscape.app"
    fi

    # Wait for socket to be ready
    for i in {1..30}; do
        if [ -S /tmp/soundscape.sock ]; then
            break
        fi
        sleep 0.2
    done
else
    echo "[Daemon] Menu bar quit marker active; skipping host launch and starting in dormant standby mode..."
fi

echo "[Daemon] Launching Soundscape Conductor & Agent Watcher..."
exec "$DIR/soundscape" start

