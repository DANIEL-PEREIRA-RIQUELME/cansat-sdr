#!/usr/bin/env python3
"""capturar_headless.py - Headless GNU Radio raw IQ (.cf32) recorder using SoapyRTLSDR.

Runs the exact same pure-IQ pipeline as captura_iq_raw.grc (no demodulation, no decoding,
AGC disabled, manual RF gain, 2.4 MS/s complex64 .cf32) for automated CLI captures.
Writes <file>.cf32 and <file>.cf32.grc.json with exact UTC start/stop epoch timestamps.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from gnuradio import blocks, gr, soapy


def safe_tag(tag: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(tag).strip()).strip("._")
    return clean or "captura"


class RawIqRecorder(gr.top_block):
    def __init__(self, out_path: str, fc: float, fs: float, gain: float, ppm: float,
                 bufflen: int, dev_args: str, duration_s: float):
        super().__init__("Raw IQ Recorder (GNU Radio)")
        stream_args = f"bufflen={bufflen}"
        self.src = soapy.source("driver=rtlsdr", "fc32", 1, dev_args, stream_args, [""], [""])
        self.src.set_sample_rate(0, fs)
        self.src.set_frequency(0, fc)
        self.src.set_frequency_correction(0, ppm)
        self.src.set_gain_mode(0, False)  # AGC OFF (mandatory)
        self.src.set_gain(0, gain)

        n_samples = int(round(duration_s * fs))
        self.head = blocks.head(gr.sizeof_gr_complex, n_samples)
        self.sink = blocks.file_sink(gr.sizeof_gr_complex, out_path, False)
        self.sink.set_unbuffered(False)

        self.connect(self.src, self.head, self.sink)


def main() -> int:
    ap = argparse.ArgumentParser(description="Headless GNU Radio raw IQ (.cf32) capture from RTL-SDR.")
    ap.add_argument("--tag", required=True, help="Capture tag (e.g. R01_bw_max, R09B_cruce_x)")
    ap.add_argument("--fc", type=float, default=433.82e6, help="Center frequency Hz (default 433.82e6)")
    ap.add_argument("--fs", type=float, default=2.4e6, help="Sample rate S/s (default 2.4e6)")
    ap.add_argument("--gain", type=float, default=0.0, help="Manual RF gain dB (default 0.0 for bench)")
    ap.add_argument("--ppm", type=float, default=0.0, help="Frequency correction PPM (default 0.0)")
    ap.add_argument("--duration", type=float, required=True, help="Capture duration in seconds")
    ap.add_argument("--bufflen", type=int, default=262144, help="USB buffer length (default 262144)")
    ap.add_argument("--dev-args", default="", help="Optional SoapySDR device args")
    ap.add_argument("--out-dir", default=str(Path(__file__).resolve().parent.parent / "capturas_iq"),
                    help="Output directory for .cf32 and .grc.json")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    now_utc = datetime.now(timezone.utc)
    stamp = now_utc.strftime("%Y%m%d_%H%M%S")
    fname = f"{stamp}_{safe_tag(args.tag)}_fc{int(round(args.fc / 1000.0))}k_fs{int(round(args.fs / 1000.0))}k_g{int(round(args.gain))}.cf32"
    out_path = out_dir / fname

    tb = RawIqRecorder(str(out_path), args.fc, args.fs, args.gain, args.ppm,
                       args.bufflen, args.dev_args, args.duration)

    def _stop_handler(sig, frame):
        tb.stop()

    signal.signal(signal.SIGINT, _stop_handler)
    signal.signal(signal.SIGTERM, _stop_handler)

    t_start = time.time()
    t_start_utc = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    meta = {
        "iq_file": fname,
        "format": "complex64 (.cf32)",
        "recorder": "capturar_headless.py (GNU Radio SoapyRTLSDR)",
        "center_freq_hz": float(args.fc),
        "sample_rate": float(args.fs),
        "gain_db": float(args.gain),
        "agc": False,
        "ppm": float(args.ppm),
        "rx_ppm_correction": 0.0,
        "target_duration_s": float(args.duration),
        "t_start_utc": t_start_utc,
        "t_start_epoch_s": round(t_start, 4),
        "t_stop_utc": None,
        "t_stop_epoch_s": None,
        "duration_wall_s": None,
    }
    sidecar = Path(str(out_path) + ".grc.json")
    sidecar.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"RECORDING_START {out_path}", flush=True)

    tb.start()
    tb.wait()
    tb.sink.close()

    t_stop = time.time()
    size_b = out_path.stat().st_size if out_path.exists() else 0
    n_got = size_b // 8
    meta["t_stop_utc"] = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    meta["t_stop_epoch_s"] = round(t_stop, 4)
    meta["duration_wall_s"] = round(t_stop - t_start, 4)
    meta["samples_captured"] = n_got
    meta["duration_samples_s"] = round(n_got / args.fs, 4)
    meta["file_size_bytes"] = size_b
    sidecar.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"RECORDING_DONE {out_path} ({n_got} samples = {n_got/args.fs:.2f} s, {size_b/1e6:.1f} MB)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
