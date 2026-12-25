#!/bin/sh
set -eu

drive=${CIRCUITPY_DIR:-/Volumes/CIRCUITPY}
if [ ! -f "$drive/boot_out.txt" ]; then
    echo "No CircuitPython drive found at $drive. Connect your MagTag and try again." >&2
    exit 1
fi

src=$(dirname "$0")
cp "$src/tea_timer.py" "$drive/"
cp "$src/code.py" "$drive/"
echo "Copied tea_timer.py and code.py to $drive"
