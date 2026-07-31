#!/bin/bash
if pgrep -f "quickshell -c capture-widget" > /dev/null; then
    pkill -f "quickshell -c capture-widget"
else
    quickshell -c capture-widget &
fi
