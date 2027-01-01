#!/usr/bin/env bash
# Set up a TSOP38238 IR receiver on a Raspberry Pi and record one remote signal.
# Wiring (dome facing you, legs down): left OUT -> GPIO17, middle -> GND, right VS -> 3.3V
#
# Run it once to turn on the receiver, reboot, then run it again to record.
# Usage: ./pi/ir_setup.sh [output-file]
set -euo pipefail

PIN="${IR_PIN:-17}" # BCM GPIO number, not the physical pin number
OUT="${1:-ir_capture.txt}"
CONFIG="${CONFIG:-/boot/firmware/config.txt}"
[ -f "$CONFIG" ] || CONFIG=/boot/config.txt

if ! command -v ir-ctl >/dev/null; then
  sudo apt-get update
  sudo apt-get install -y v4l-utils
fi

if ! grep -Eq "^dtoverlay=gpio-ir(,|$)" "$CONFIG"; then
  sudo cp "$CONFIG" "$CONFIG.bak"
  printf '\n[all]\ndtoverlay=gpio-ir,gpio_pin=%s\n' "$PIN" | sudo tee -a "$CONFIG" >/dev/null
  echo "Turned on the IR receiver on GPIO $PIN. Now run: sudo reboot"
  echo "Then run this script again."
  exit 0
fi

if ! grep -Eq "^dtoverlay=gpio-ir,.*gpio_pin=$PIN(,|$)" "$CONFIG"; then
  echo "Warning: $CONFIG already has a gpio-ir line that does not name GPIO $PIN:" >&2
  grep -E "^dtoverlay=gpio-ir(,|$)" "$CONFIG" >&2
fi

DEVICE=""
for d in /dev/lirc*; do
  if [ -e "$d" ] && ir-ctl -d "$d" --features 2>/dev/null | grep -q "can receive"; then
    DEVICE="$d"
    break
  fi
done

if [ -z "$DEVICE" ]; then
  echo "No IR receiver device found. Did you reboot since the first run?" >&2
  exit 1
fi

echo "Point the remote at the sensor and press one button (Ctrl+C to quit)."
ir-ctl -d "$DEVICE" --receive="$OUT" --one-shot
echo "Saved to $OUT:"
cat "$OUT"
