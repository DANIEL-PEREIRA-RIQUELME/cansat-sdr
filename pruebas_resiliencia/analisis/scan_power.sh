#!/usr/bin/env bash
# Wide spectrum survey with rtl_power.
#
# Usage:
#   ./scan_power.sh <name> <start_Hz> <stop_Hz> [bin_Hz] [seconds] [gain_dB]
#   ./scan_power.sh bg_400_900 400M 900M 10k 60 20.7        # background survey 400-900 MHz, 1 min
#   ./scan_power.sh T06_h2 866M 870M 2k 30 30               # around the 2nd harmonic of 433.92 MHz
#
# Output: ../capturas_iq/<date>_<name>.csv (rtl_power format) -> plot with:
#   python3 plot_rtl_power.py ../capturas_iq/<file>.csv
set -euo pipefail
NAME="${1:?name}"; START="${2:?start}"; STOP="${3:?stop}"
BIN="${4:-10k}"; SECS="${5:-60}"; GAIN="${6:-20.7}"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HERE/../capturas_iq/$(date -u +%Y%m%dT%H%M%SZ)_${NAME}.csv"
mkdir -p "$HERE/../capturas_iq"
echo "rtl_power -f ${START}:${STOP}:${BIN} -g $GAIN -i 1 -e ${SECS}s $OUT"
rtl_power -f "${START}:${STOP}:${BIN}" -g "$GAIN" -i 1 -e "${SECS}s" "$OUT"
echo "wrote $OUT"
