#!/usr/bin/env python3
"""Spectrum analysis of an IQ capture.

Outputs: peak list, 99 % occupied bandwidth, FSK centre/deviation estimate, clipping check,
a PNG (spectrum + waterfall) and a JSON summary next to the capture (or in --outdir).

Example:
  python3 psd_analysis.py ../capturas_iq/T05_1k2_433920.cu8 --nominal 433920000 --span 400e3
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

import cansat_rf as rf


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("capture")
    p.add_argument("--fs", type=float)
    p.add_argument("--fc", type=float)
    p.add_argument("--rx-ppm", type=float, help="receiver correction; overrides the JSON side-car")
    p.add_argument("--nominal", type=float, help="programmed TX frequency [Hz] (for error in ppm)")
    p.add_argument("--span", type=float, default=600e3, help="analysis span around the strongest signal [Hz]")
    p.add_argument("--nfft", type=int, default=16384)
    p.add_argument("--max-hold", action="store_true", help="max-hold instead of average (bursty signals)")
    p.add_argument("--seconds", type=float, default=None, help="only analyse the first N seconds")
    p.add_argument("--cal-db", type=float, default=0.0, help="dBFS -> dBm offset from a calibration (adds to levels)")
    p.add_argument("--outdir", default=None)
    p.add_argument("--no-plot", action="store_true")
    a = p.parse_args(argv)

    cap = rf.load_capture(a.capture, a.fs, a.fc, a.rx_ppm, max_seconds=a.seconds)
    clip = rf.clipping_ratio(cap)
    spec_avg = rf.welch_spectrum(cap.iq, cap.fs, a.nfft)
    spec = rf.welch_spectrum(cap.iq, cap.fs, a.nfft, max_hold=True) if a.max_hold else spec_avg
    peaks = rf.find_peaks_db(spec)
    if not peaks:
        print("no signal above the noise floor")
        return 1
    f_strong = max(peaks, key=lambda t: t[1])[0]
    span = (f_strong - a.span / 2, f_strong + a.span / 2)
    if a.nominal:
        f_nom_off = a.nominal / (1 + cap.rx_ppm * 1e-6) - cap.fc
        span = (f_nom_off - a.span / 2, f_nom_off + a.span / 2)
    obw, lo, hi = rf.occupied_bandwidth(spec, 0.99, span)

    # FSK statistics from the instantaneous frequency of the strongest signal
    centre_guess = 0.5 * (lo + hi) if np.isfinite(obw) else f_strong
    bb, fs_bb = rf.mix_and_decimate(cap.iq, cap.fs, centre_guess, max(obw if np.isfinite(obw) else 200e3, 50e3))
    tones = rf.fsk_tone_stats(bb, fs_bb)

    nf_db = 10 * np.log10(rf.noise_floor(spec_avg))
    summary = {
        "capture": str(a.capture),
        "fc_hz": cap.fc, "fs_hz": cap.fs, "rx_ppm": cap.rx_ppm, "duration_s": cap.duration,
        "clipping_ratio": clip,
        "rbw_hz": spec.rbw,
        "noise_floor_dbfs_per_bin": nf_db + a.cal_db,
        "peaks": [{"freq_hz": float(cap.true_freq(f)), "offset_hz": f, "level_db": l + a.cal_db, "snr_db": s}
                  for f, l, s in peaks],
        "obw99_hz": obw,
        "obw99_low_hz": float(cap.true_freq(lo)), "obw99_high_hz": float(cap.true_freq(hi)),
    }
    if tones:
        fc_true = float(cap.true_freq(centre_guess + tones["center_hz"]))
        summary.update({"fsk_center_hz": fc_true, "fsk_fdev_hz": tones["fdev_hz"],
                        "fsk_tone_low_hz": float(cap.true_freq(centre_guess + tones["f_low_hz"])),
                        "fsk_tone_high_hz": float(cap.true_freq(centre_guess + tones["f_high_hz"]))})
        if a.nominal:
            summary["center_error_hz"] = fc_true - a.nominal
            summary["center_error_ppm"] = (fc_true - a.nominal) / a.nominal * 1e6

    unit = "dBm" if a.cal_db else "dBFS"
    print(f"capture {a.capture}: fc={cap.fc/1e6:.6f} MHz fs={cap.fs/1e6:.3f} MS/s, {cap.duration:.2f} s, RBW={spec.rbw:.1f} Hz")
    if clip > 1e-4:
        print(f"!! WARNING: {clip*100:.3f} % of samples clipped -> RTL-SDR saturating, results unreliable")
    print(f"noise floor: {summary['noise_floor_dbfs_per_bin']:.1f} {unit}/bin")
    print("peaks:")
    for pk in summary["peaks"]:
        print(f"  {pk['freq_hz']/1e6:12.6f} MHz  {pk['level_db']:7.1f} {unit}  SNR {pk['snr_db']:5.1f} dB")
    print(f"OBW 99 %: {obw/1e3:.2f} kHz  [{summary['obw99_low_hz']/1e6:.6f} .. {summary['obw99_high_hz']/1e6:.6f} MHz]")
    if tones:
        print(f"FSK centre {summary['fsk_center_hz']/1e6:.6f} MHz, Fdev {tones['fdev_hz']/1e3:.2f} kHz")
        if a.nominal:
            print(f"centre error vs nominal: {summary['center_error_hz']:+.0f} Hz = {summary['center_error_ppm']:+.2f} ppm")

    outdir = Path(a.outdir) if a.outdir else Path(a.capture).parent
    outdir.mkdir(parents=True, exist_ok=True)
    stem = Path(a.capture).stem
    (outdir / f"{stem}_psd.json").write_text(json.dumps(summary, indent=2))

    if not a.no_plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 8), height_ratios=[1, 1.3])
        fabs = cap.true_freq(spec_avg.f) / 1e6
        ax1.plot(fabs, spec_avg.db + a.cal_db, lw=0.7, label="average")
        if a.max_hold:
            ax1.plot(fabs, spec.db + a.cal_db, lw=0.5, alpha=0.7, label="max hold")
        if np.isfinite(obw):
            ax1.axvspan(summary["obw99_low_hz"] / 1e6, summary["obw99_high_hz"] / 1e6, color="tab:orange", alpha=0.15,
                        label=f"OBW99 {obw/1e3:.1f} kHz")
        ax1.set_xlabel("Frequency [MHz]")
        ax1.set_ylabel(f"Power per bin [{unit}]")
        ax1.set_title(f"{stem}  (RBW {spec.rbw:.0f} Hz)")
        ax1.grid(alpha=0.3)
        ax1.legend(loc="upper right")
        # waterfall
        nfft_w = 2048
        nrows = min(600, len(cap.iq) // nfft_w)
        step = len(cap.iq) // max(1, nrows)
        rows = []
        win = np.hanning(nfft_w)
        for r in range(nrows):
            seg = cap.iq[r * step: r * step + nfft_w]
            rows.append(20 * np.log10(np.abs(np.fft.fftshift(np.fft.fft(seg * win))) + 1e-9))
        if rows:
            W = np.array(rows)
            fw = cap.true_freq(np.fft.fftshift(np.fft.fftfreq(nfft_w, 1 / cap.fs))) / 1e6
            ax2.imshow(W, aspect="auto", origin="upper", extent=[fw[0], fw[-1], cap.duration, 0],
                       vmin=np.percentile(W, 30), vmax=W.max(), cmap="viridis")
            ax2.set_xlabel("Frequency [MHz]")
            ax2.set_ylabel("Time [s]")
        fig.tight_layout()
        fig.savefig(outdir / f"{stem}_psd.png", dpi=130)
        print(f"plot: {outdir / (stem + '_psd.png')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
