#!/bin/bash
# Regenerates the album-art tint from the current pywal accent, then
# re-applies the Pywal spicetify theme so Spotify picks up the new colors.
# Only touches the Spotify process if it was already running -- never
# launches it on its own.
~/.local/bin/compute-spotify-tint.sh

if pgrep -x spotify > /dev/null; then
    pkill -x spotify
    sleep 1
    spicetify apply 2>/dev/null
    spotify &
else
    spicetify apply 2>/dev/null
fi
