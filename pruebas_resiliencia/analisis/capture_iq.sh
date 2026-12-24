#!/usr/bin/env bash
# Record an IQ capture with rtl_sdr and write the JSON side-car used by the Python scripts.
#
# Usage:
#   ./capture_iq.sh <name> <center_freq_Hz> [seconds] [gain_dB] [sample_rate] [ppm] [device_index]
#
#   ./capture_iq.sh T05_1k2_A 433700000 10 20.7
#     -> ../capturas_iq/<date>_T05_1k2_A.cu8 (+ .cu8.json)
#
# Tips (see pruebas_resiliencia/analisis/README.md):
#   * Tune 200-300 kHz AWAY from the signal (offset tuning) to keep it off the DC spike at the centre.
#   * Use a fixed gain (never AGC) and write it down; check the clipping ratio printed by psd_analysis.py.
#   * 2.4 MS/s is the maximum stable rate; 2.048 MS/s if you see dropped samples ("lost at least N bytes").
#   * Gains available on R820T/R828D: run `rtl_test` to list them (0.0 ... 49.6 dB).
set -euo pipefail

NAME="${1:?name}"
FC="${2:?center frequency in Hz}"
SECS="${3:-10}"
GAIN="${4:-20.7}"
FS="${5:-2400000}"
PPM="${6:-0}"
DEV="${7:-0}"

HERE="$(cd "$(dirname "$0")" && pwd)"
OUTDIR="$HERE/../capturas_iq"
mkdir -p "$OUTDIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$OUTDIR/${STAMP}_${NAME}.cu8"
NSAMP=$(python3 -c "print(int($SECS*$FS))")

echo "rtl_sdr -d $DEV -f $FC -s $FS -g $GAIN -p $PPM -n $NSAMP $OUT"
rtl_sdr -d "$DEV" -f "$FC" -s "$FS" -g "$GAIN" -p "$PPM" -n "$NSAMP" "$OUT"

cat > "$OUT.json" <<EOF
{
  "center_freq_hz": $FC,
  "sample_rate": $FS,
  "gain_db": $GAIN,
  "ppm": $PPM,
  "rx_ppm_correction": 0.0,
  "device_index": $DEV,
  "timestamp_utc": "$STAMP",
  "name": "$NAME",
  "notes": ""
}
EOF
echo "wrote $OUT (+ .json). Edit 'notes' in the JSON with the setup (attenuators, TX config, antenna)."
