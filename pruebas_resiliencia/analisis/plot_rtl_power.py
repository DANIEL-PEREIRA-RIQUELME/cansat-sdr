#!/usr/bin/env python3
"""Plot an rtl_power CSV (max-hold and average over time) and list the strongest peaks.

Example:
  python3 plot_rtl_power.py ../capturas_iq/20261120T101500Z_bg_400_900.csv --top 15
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


def load(path):
    rows = defaultdict(dict)  # (date,time) -> {freq: dB}
    for line in Path(path).read_text().splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) < 7:
            continue
        key = (p[0], p[1])
        f_lo, step = float(p[2]), float(p[4])
        vals = [float(v) if v not in ("nan", "-nan") else np.nan for v in p[6:]]
        for i, v in enumerate(vals):
            rows[key][f_lo + i * step] = v
    freqs = np.array(sorted({f for r in rows.values() for f in r}))
    M = np.full((len(rows), len(freqs)), np.nan)
    idx = {f: i for i, f in enumerate(freqs)}
    for j, r in enumerate(rows.values()):
        for f, v in r.items():
            M[j, idx[f]] = v
    return freqs, M


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--top", type=int, default=10)
    a = p.parse_args(argv)
    f, M = load(a.csv)
    mx, av = np.nanmax(M, axis=0), np.nanmean(M, axis=0)
    floor = np.nanmedian(av)
    order = np.argsort(mx)[::-1]
    print(f"{len(f)} bins {f[0]/1e6:.3f}-{f[-1]/1e6:.3f} MHz, {M.shape[0]} sweeps, median floor {floor:.1f} dB")
    shown, last = 0, []
    for k in order:
        if any(abs(f[k] - x) < 50e3 for x in last):
            continue
        print(f"  {f[k]/1e6:10.4f} MHz  max {mx[k]:6.1f} dB  avg {av[k]:6.1f} dB")
        last.append(f[k])
        shown += 1
        if shown >= a.top:
            break
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(f / 1e6, mx, lw=0.6, label="max hold")
    ax.plot(f / 1e6, av, lw=0.6, label="average")
    ax.set_xlabel("Frequency [MHz]")
    ax.set_ylabel("Power [dB, uncalibrated]")
    ax.grid(alpha=0.3)
    ax.legend()
    out = Path(a.csv).with_suffix(".png")
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    print(f"plot: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
