#!/usr/bin/env python3
"""Generate a synthetic RTL-SDR capture (.cu8 + .json) with RFM69/LowPowerLab FSK packets.

Used to test the analysis pipeline without hardware, and to learn what the real captures should look like.

Examples:
  # 1k2 preset: 1.2 kbit/s, Fdev 50 kHz, TX at 433.000 MHz, receiver tuned 250 kHz below (offset tuning)
  python3 synth_test_signal.py ../capturas_iq/synth_1k2.cu8 --preset 1k2 --f-tx 433000000 --fc 432750000

  # two transmitters 100 kHz apart, overlapping in time 
  python3 synth_test_signal.py ../capturas_iq/synth_dual.cu8 --preset 1k2 --f-tx 433900000 --f-tx2 434000000 --fc 433700000

  # unmodulated carrier with a 12 ppm error and slow drift
  python3 synth_test_signal.py ../capturas_iq/synth_cw.cu8 --cw --f-tx 433920000 --ppm-error 12 --drift-hz-per-s 3
"""

import argparse
import sys

import numpy as np

import cansat_rf as rf

PRESETS = {"1k2": (1200, 50000, None), "55k": (55555, 50000, None), "4k8": (4800, 5000, 0.5)}


def packet_signal(args, f_tx, tx_id, n_total, rng):
    bitrate, fdev, bt = PRESETS[args.preset]
    x = np.zeros(n_total, dtype=np.complex64)
    period = int(args.period * args.fs)
    start = int(0.05 * args.fs) + (0 if tx_id == "A" else int(args.offset2 * args.fs))
    seq = 0
    f_off = f_tx * (1 + args.ppm_error * 1e-6) - args.fc
    while start < n_total:
        payload = f"CS,{tx_id},{seq:06d},{start * 1000 // int(args.fs)},0,{int(f_tx) // 1000},3301\n".encode()
        payload = payload.ljust(args.len, b".")[:61]
        frame = rf.build_lpl_frame(payload, network_id=args.net)
        burst = rf.modulate_fsk(rf.bytes_to_bits(frame), args.fs, bitrate, fdev, f_off, bt)
        burst *= np.exp(1j * rng.uniform(0, 2 * np.pi))
        stop = min(n_total, start + len(burst))
        x[start:stop] += burst[: stop - start]
        start += period
        seq += 1
    return x


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", help="output .cu8 path")
    p.add_argument("--fs", type=float, default=2.4e6)
    p.add_argument("--fc", type=float, default=433.7e6, help="tuned (centre) frequency of the simulated SDR")
    p.add_argument("--f-tx", type=float, default=433.92e6)
    p.add_argument("--f-tx2", type=float, default=None, help="second transmitter (dual-TX scenario)")
    p.add_argument("--offset2", type=float, default=0.0, help="start delay of TX2 [s]")
    p.add_argument("--preset", choices=PRESETS, default="55k")
    p.add_argument("--len", type=int, default=50, help="payload length (padded)")
    p.add_argument("--net", type=int, default=100)
    p.add_argument("--period", type=float, default=1.0)
    p.add_argument("--seconds", type=float, default=3.0)
    p.add_argument("--snr-db", type=float, default=30.0, help="per-sample SNR in the full capture bandwidth")
    p.add_argument("--level", type=float, default=0.3, help="signal amplitude (full scale = 1)")
    p.add_argument("--cw", action="store_true", help="unmodulated carrier instead of packets")
    p.add_argument("--ppm-error", type=float, default=0.0, help="TX crystal error [ppm]")
    p.add_argument("--drift-hz-per-s", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args(argv)

    rng = np.random.default_rng(a.seed)
    n = int(a.seconds * a.fs)
    if a.cw:
        t = np.arange(n) / a.fs
        f_off = a.f_tx * (1 + a.ppm_error * 1e-6) - a.fc
        phase = 2 * np.pi * (f_off * t + 0.5 * a.drift_hz_per_s * t ** 2)
        x = np.exp(1j * phase).astype(np.complex64)
    else:
        x = packet_signal(a, a.f_tx, "A", n, rng)
        if a.f_tx2:
            x += packet_signal(a, a.f_tx2, "B", n, rng)
    x *= a.level
    noise_rms = a.level / (10 ** (a.snr_db / 20))
    x += (noise_rms / np.sqrt(2)) * (rng.standard_normal(n) + 1j * rng.standard_normal(n)).astype(np.complex64)
    rf.save_cu8(a.out, x, a.fs, a.fc, gain_db=0, ppm=0, rx_ppm_correction=0.0, synthetic=True,
                notes=f"synthetic {'CW' if a.cw else a.preset} f_tx={a.f_tx} f_tx2={a.f_tx2} ppm={a.ppm_error}")
    print(f"wrote {a.out} ({n} samples, {a.seconds} s)")


if __name__ == "__main__":
    sys.exit(main())
