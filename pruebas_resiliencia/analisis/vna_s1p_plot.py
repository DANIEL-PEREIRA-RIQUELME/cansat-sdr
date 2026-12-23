#!/usr/bin/env python3
"""Plot and summarise one-port VNA measurements (Touchstone .s1p) of the antennas.

Reads any Touchstone v1 .s1p (RI, MA or DB format; Hz/kHz/MHz/GHz) as exported by NanoVNA-Saver,
LibreVNA, R&S/Keysight VNAs... Several files can be overlaid (e.g. with/without ferrite chokes).

Example:
  python3 vna_s1p_plot.py ../resultados/T02/antena_A.s1p ../resultados/T02/antena_B.s1p \
      --mark 433.92e6 --mark 868e6
"""

import argparse
import sys
from pathlib import Path

import numpy as np

UNITS = {"hz": 1.0, "khz": 1e3, "mhz": 1e6, "ghz": 1e9}


def read_s1p(path):
    unit, fmt, z0 = 1e9, "ma", 50.0  # Touchstone defaults: GHz S MA R 50
    f, s = [], []
    for line in Path(path).read_text(errors="ignore").splitlines():
        line = line.split("!")[0].strip()
        if not line:
            continue
        if line.startswith("#"):
            tok = line[1:].lower().split()
            for i, t in enumerate(tok):
                if t in UNITS:
                    unit = UNITS[t]
                elif t in ("ri", "ma", "db"):
                    fmt = t
                elif t == "r" and i + 1 < len(tok):
                    z0 = float(tok[i + 1])
            continue
        v = [float(x) for x in line.split()[:3]]
        if len(v) < 3:
            continue
        f.append(v[0] * unit)
        if fmt == "ri":
            s.append(complex(v[1], v[2]))
        elif fmt == "ma":
            s.append(v[1] * np.exp(1j * np.deg2rad(v[2])))
        else:
            s.append(10 ** (v[1] / 20) * np.exp(1j * np.deg2rad(v[2])))
    return np.array(f), np.array(s), z0


def summarise(name, f, s11, z0, marks):
    mag = np.abs(s11)
    db = 20 * np.log10(mag + 1e-12)
    vswr = (1 + mag) / np.maximum(1 - mag, 1e-9)
    z = z0 * (1 + s11) / (1 - s11)
    i_min = int(np.argmin(db))
    print(f"\n{name}: {f[0]/1e6:.1f}-{f[-1]/1e6:.1f} MHz, {len(f)} points, Z0={z0:g}")
    print(f"  best match: {f[i_min]/1e6:.2f} MHz, S11={db[i_min]:.1f} dB, VSWR={vswr[i_min]:.2f}")
    below = f[vswr < 2]
    if len(below):
        # contiguous band around the best point
        ok = vswr < 2
        lo = hi = i_min
        while lo > 0 and ok[lo - 1]:
            lo -= 1
        while hi < len(f) - 1 and ok[hi + 1]:
            hi += 1
        if ok[i_min]:
            print(f"  VSWR<2 band: {f[lo]/1e6:.2f}-{f[hi]/1e6:.2f} MHz ({(f[hi]-f[lo])/1e6:.2f} MHz)")
    for m in marks:
        if f[0] <= m <= f[-1]:
            k = int(np.argmin(np.abs(f - m)))
            ml = -10 * np.log10(max(1e-12, 1 - mag[k] ** 2))
            print(f"  @ {m/1e6:8.3f} MHz: S11={db[k]:6.1f} dB  VSWR={vswr[k]:5.2f}  Z={z[k].real:6.1f}{z[k].imag:+6.1f}j ohm"
                  f"  mismatch loss={ml:.2f} dB")
    return db, vswr, z


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+")
    p.add_argument("--mark", type=float, action="append", default=[], help="frequency to report [Hz]")
    p.add_argument("--out", default=None, help="output PNG (default: next to the first file)")
    a = p.parse_args(argv)
    marks = a.mark or [433.92e6, 868e6]

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(12, 8))
    ax1 = fig.add_subplot(2, 2, 1)
    ax2 = fig.add_subplot(2, 2, 3, sharex=ax1)
    ax3 = fig.add_subplot(1, 2, 2)
    # Smith chart grid (constant resistance / reactance circles)
    th = np.linspace(0, 2 * np.pi, 400)
    ax3.plot(np.cos(th), np.sin(th), "k", lw=0.8)
    for r in (0.2, 0.5, 1, 2, 5):
        c, rad = r / (1 + r), 1 / (1 + r)
        ax3.plot(c + rad * np.cos(th), rad * np.sin(th), color="0.8", lw=0.5)
    for x in (0.2, 0.5, 1, 2, 5):
        for sgn in (1, -1):
            zz = np.linspace(0, 50, 2000) + 1j * sgn * x
            gg = (zz - 1) / (zz + 1)
            ax3.plot(gg.real, gg.imag, color="0.8", lw=0.5)
    ax3.axhline(0, color="0.8", lw=0.5)
    ax3.set_aspect("equal")
    ax3.set_xlim(-1.05, 1.05)
    ax3.set_ylim(-1.05, 1.05)
    ax3.set_title("Smith chart (S11)")

    for fn in a.files:
        f, s, z0 = read_s1p(fn)
        db, vswr, _ = summarise(Path(fn).name, f, s, z0, marks)
        ax1.plot(f / 1e6, db, label=Path(fn).stem)
        ax2.plot(f / 1e6, vswr, label=Path(fn).stem)
        ax3.plot(s.real, s.imag, lw=1, label=Path(fn).stem)
        for m in marks:
            if f[0] <= m <= f[-1]:
                k = int(np.argmin(np.abs(f - m)))
                ax3.plot(s[k].real, s[k].imag, "o", ms=4)
    for ax in (ax1, ax2):
        for m in marks:
            ax.axvline(m / 1e6, color="tab:red", ls=":", lw=0.8)
        ax.grid(alpha=0.3)
    ax1.set_ylabel("|S11| [dB]")
    ax1.axhline(-10, color="0.5", ls="--", lw=0.6)
    ax1.legend(fontsize=8)
    ax2.set_ylabel("VSWR")
    ax2.set_ylim(1, 6)
    ax2.axhline(2, color="0.5", ls="--", lw=0.6)
    ax2.set_xlabel("Frequency [MHz]")
    fig.tight_layout()
    out = Path(a.out) if a.out else Path(a.files[0]).with_name(Path(a.files[0]).stem + "_s11.png")
    fig.savefig(out, dpi=130)
    print(f"\nplot: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
