#!/bin/bash
# flash_car.sh - uploads the car program to the Arduino THROUGH the Pi, over Wi-Fi.
# No cable swapping: the Arduino stays plugged into the Pi.
#     ./flash_car.sh               (finds deliverypi.local)
#     ./flash_car.sh 172.20.228.215
#
# Steps: compile on this laptop -> copy the compiled file to the Pi -> pause our
# app (it holds the USB port) -> avrdude writes the program to the Arduino ->
# the app starts again by itself a few seconds later.
# Needs: Arduino IDE (or arduino-cli) on this laptop, avrdude on the Pi
# (setup_pi.sh installs it).

set -e
HOST="${1:-deliverypi.local}"
cd "$(dirname "$0")"
SSH=(ssh -o StrictHostKeyChecking=accept-new)
[ -f "$HOME/.ssh/id_ed25519_bc" ] && SSH+=(-i "$HOME/.ssh/id_ed25519_bc" -o IdentitiesOnly=yes)

CLI="$(command -v arduino-cli || echo "/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli")"
OUT="$(mktemp -d)"

echo "== compiling the car program"
"$CLI" compile --fqbn arduino:avr:uno --output-dir "$OUT" arduino/delivery_car >/dev/null

echo "== copying it to $HOST"
"${SSH[@]}" "rahim@$HOST" 'mkdir -p ~/delivery/firmware'
scp "${SSH[@]:1}" "$OUT/delivery_car.ino.hex" "rahim@$HOST:delivery/firmware/delivery_car.hex"

echo "== uploading to the Arduino (the app pauses for a few seconds)"
"${SSH[@]}" "rahim@$HOST" '
  PORT=$(ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null | head -1)
  [ -n "$PORT" ] || { echo "No Arduino plugged into the Pi"; exit 1; }
  pkill -f "python3 -u [a]pp.py" || true   # [a] stops pkill from matching this command itself
  sleep 1
  avrdude -q -p atmega328p -c arduino -P "$PORT" -b 115200 -D -U flash:w:delivery/firmware/delivery_car.hex:i
'
echo "== done. The app restarts by itself in a few seconds."
