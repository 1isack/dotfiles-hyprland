#!/bin/bash
# Live calendar + clock. Refreshes every second. Today's date gets a colored
# box around it using the current pywal accent color.

tput civis   # hide cursor
trap 'tput cnorm; exit' INT TERM EXIT   # always restore cursor on exit

clear   # clear once at the start only

while true; do
    source ~/.cache/wal/colors.sh 2>/dev/null

    hex="${color4#\#}"
    r=$((16#${hex:0:2}))
    g=$((16#${hex:2:2}))
    b=$((16#${hex:4:2}))

    ansi=$'\033'"[1;38;2;${r};${g};${b}m"
    reset=$'\033'"[0m"

    today=$(date +%-d)

    printf '\033[H'   # move cursor to top-left instead of clearing
    cal "$@" | sed -E "s/(^| )(${today})( |\$)/\1${ansi}[\2]${reset}\3/"
    date +"      %H:%M"

    sleep 1
done
