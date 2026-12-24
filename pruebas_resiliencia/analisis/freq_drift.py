#!/usr/bin/env python3
"""Track the frequency of an unmodulated carrier (CW) over time.

The strongest carrier is shifted to baseband, decimated, split in blocks and its frequency estimated per
block (FFT + parabolic interpolation). Output: CSV (t, f_abs, error_Hz, error_ppm, level_dBFS) and a plot.

Examples:
  python3 freq_drift.py ../capturas_iq/T04_A_cold_start.cu8 --nominal 433920000 --block 0.25
  # receiver calibration against a reference of known frequency: prints the rx_ppm to use later
  python3 freq_drift.py ../capturas_iq/T03_ref.cu8 --nominal 433500000 --calibrate
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

import cansat_rf as rf


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("capture")
    p.add_argument("--fs", type=float)
    p.add_argument("--fc", type=float)
    p.add_argument("--rx-ppm", type=float)
    p.add_argument("--nominal", type=float, required=True, help="programmed/known frequency [Hz]")
    p.add_argument("--block", type=float, default=0.25, help="block length [s] (resolution ~ 1/block Hz)")
    p.add_argument("--bw", type=float, default=20e3, help="bandwidth kept around the carrier [Hz]")
    p.add_argument("--calibrate", action="store_true", help="treat the signal as a reference and print rx_ppm")
    p.add_argument("--outdir", default=None)
    p.add_argument("--no-plot", action="store_true")
    a = p.parse_args(argv)

    cap = rf.load_capture(a.capture, a.fs, a.fc, 0.0 if a.calibrate else a.rx_ppm)
    spec = rf.welch_spectrum(cap.iq[: int(min(len(cap.iq), cap.fs))], cap.fs, 65536)
    k = int(np.argmax(spec.psd))
    f_coarse = rf.parabolic_peak(spec.f, spec.db, k)
    x, fs2 = rf.mix_and_decimate(cap.iq, cap.fs, f_coarse, a.bw)

    nblk = int(a.block * fs2)
    nfft = 1 << int(np.ceil(np.log2(nblk * 4)))
    win = np.hanning(nblk)
    rows = []
    for i in range(len(x) // nblk):
        seg = x[i * nblk:(i + 1) * nblk] * win
        S = np.fft.fftshift(np.fft.fft(seg, nfft))
        f = np.fft.fftshift(np.fft.fftfreq(nfft, 1 / fs2))
        db = 20 * np.log10(np.abs(S) + 1e-12)
        j = int(np.argmax(db))
        f_off = f_coarse + rf.parabolic_peak(f, db, j)
        f_abs = float(cap.true_freq(f_off))
        level = float(10 * np.log10(np.mean(np.abs(x[i * nblk:(i + 1) * nblk]) ** 2) + 1e-20))
        rows.append(((i + 0.5) * a.block, f_abs, f_abs - a.nominal, (f_abs - a.nominal) / a.nominal * 1e6, level))
    if not rows:
        print("capture too short")
        return 1
    R = np.array(rows)
    t, f_abs, err = R[:, 0], R[:, 1], R[:, 2]
    slope = np.polyfit(t, f_abs, 1)[0] if len(t) > 2 else 0.0

    print(f"{len(R)} blocks of {a.block} s; carrier mean {f_abs.mean():.1f} Hz")
    print(f"error vs nominal: mean {err.mean():+.1f} Hz ({err.mean()/a.nominal*1e6:+.3f} ppm), "
          f"p-p {np.ptp(err):.1f} Hz, std {err.std():.1f} Hz, drift {slope:+.3f} Hz/s ({slope*60:+.1f} Hz/min)")
    if a.calibrate:
        f_disp = f_abs.mean()
        rx_ppm = (a.nominal / f_disp - 1) * 1e6
        print(f"\nCALIBRATION: displayed {f_disp:.1f} Hz for a {a.nominal:.1f} Hz reference")
        print(f"  -> rx_ppm = {rx_ppm:+.3f}   (use --rx-ppm {rx_ppm:+.3f}, or capture with rtl_sdr -p {round(rx_ppm)};"
              " check the sign once: the reference must then appear at its true frequency)")

    outdir = Path(a.outdir) if a.outdir else Path(a.capture).parent
    outdir.mkdir(parents=True, exist_ok=True)
    stem = Path(a.capture).stem
    with open(outdir / f"{stem}_drift.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["t_s", "f_abs_hz", "error_hz", "error_ppm", "level_dbfs"])
        w.writerows(rows)
    if not a.no_plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
        ax[0].plot(t, err, ".-", ms=3)
        ax[0].set_ylabel(f"f - {a.nominal/1e6:.6f} MHz [Hz]")
        ax[0].grid(alpha=0.3)
        ax[0].set_title(f"{stem}: mean {err.mean():+.0f} Hz, drift {slope*60:+.1f} Hz/min")
        ax[1].plot(t, R[:, 4], lw=0.8)
        ax[1].set_ylabel("level [dBFS]")
        ax[1].set_xlabel("time [s]")
        ax[1].grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(outdir / f"{stem}_drift.png", dpi=130)
        print(f"csv/plot: {outdir / (stem + '_drift.*')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
