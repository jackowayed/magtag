#!/bin/sh
set -eu

drive=${CIRCUITPY_DIR:-/Volumes/CIRCUITPY}
if [ ! -f "$drive/boot_out.txt" ]; then
    echo "No CircuitPython drive found at $drive. Connect your MagTag and try again." >&2
    exit 1
fi

src=$(dirname "$0")
cp "$src/subway.py" "$drive/"
cp "$src/air_quality.py" "$drive/"
cp "$src/elevators.py" "$drive/"
cp "$src/tea_timer.py" "$drive/"
cp "$src/code.py" "$drive/"
echo "Copied subway.py, elevators.py, air_quality.py, tea_timer.py, and code.py to $drive"
