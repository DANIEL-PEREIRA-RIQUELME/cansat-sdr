#!/usr/bin/env bash
# Build and (optionally) upload a sketch of this repo with arduino-cli.
#
# Usage:
#   ./build.sh <sketch_dir> [port] [board]
#     board: promini (default, Pro Mini 3.3 V 8 MHz) | uno
#   ./build.sh tx_node                       # compile only
#   ./build.sh tx_node /dev/ttyUSB0          # compile + upload to a Pro Mini 3.3 V
#   ./build.sh rx_node /dev/ttyACM0 uno      # compile + upload to an UNO
#
# One-time setup:
#   arduino-cli core update-index && arduino-cli core install arduino:avr
#   (All project libraries are already vendored under firmware/libraries and kit/.)
set -euo pipefail

SKETCH="${1:?sketch directory, e.g. tx_node}"
PORT="${2:-}"
BOARD="${3:-promini}"
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"

case "$BOARD" in
  promini) FQBN="arduino:avr:pro:cpu=8MHzatmega328" ;;
  uno)     FQBN="arduino:avr:uno" ;;
  *) echo "unknown board '$BOARD' (promini|uno)"; exit 1 ;;
esac

OUT="$HERE/$SKETCH/build"
arduino-cli compile --fqbn "$FQBN" \
  --libraries "$HERE/libraries" \
  --libraries "$ROOT/kit/bmp280/codigo" \
  --library "$ROOT/kit/microsd_hw125/codigo/SD-1.3.0" \
  --output-dir "$OUT" \
  --warnings default "$HERE/$SKETCH"

if [[ -n "$PORT" ]]; then
  if [[ "$BOARD" == "promini" ]]; then
    # Both kit PCBs tie P1.1/F6 (DTR) to GND: use SoftBoot (!BOOT) + cargar.py (or manual reset).
    python3 "$HERE/herramientas/cargar.py" "$OUT" --port "$PORT"
  else
    arduino-cli upload --fqbn "$FQBN" -p "$PORT" "$HERE/$SKETCH"
  fi
  echo "Uploaded. Open the console with:  arduino-cli monitor -p $PORT -c baudrate=38400"
fi
