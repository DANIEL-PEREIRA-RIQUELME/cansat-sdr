#!/usr/bin/env python3
"""Plot the data of a CanSat flight recorded by firmware/cansat_mision.

Accepts either source:
  * the microSD file LOGnn.CSV (full data: pressure, temperature, altitude, accel, gyro)
  * the ground-station log (rx_node output, raw or saved with serial_logger.py): the RX lines
    whose payload starts with "CS,S," (radio data: no gyro)

Units in the files: P in Pa, T in centi-degC, altitude in dm, accel in mg, gyro in deci-deg/s.

Examples:
  python plot_mision.py LOG03.CSV
  python plot_mision.py ../resultados/vuelo01.log --out ../resultados/vuelo01.png
"""
import argparse
import csv
import math
import sys

STATES = {0: "en rampa", 1: "en vuelo", 2: "aterrizado"}


def read_sd(path):
    rows = []
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append({k: float(v) for k, v in r.items()})
            except (TypeError, ValueError):
                continue  # half-written last line after a power cut
    return rows


def read_radio(path):
    """RX,<ms>,<from>,<to>,<len>,<rssi>,<id>,<seq>,<gap>,CS,S,<seq>,<ms>,<P>,<T>,<alt>,<ax>,<ay>,<az>,<flags>"""
    rows = []
    with open(path, errors="replace") as fh:
        for line in fh:
            i = line.find("RX,")
            if i < 0 or ",CS,S," not in line:
                continue
            f = line[i:].strip().split(",")
            try:
                p = f[f.index("CS") :]
                rows.append({"ms": float(p[3]), "P_Pa": float(p[4]), "T_cC": float(p[5]), "alt_dm": float(p[6]),
                             "ax_mg": float(p[7]), "ay_mg": float(p[8]), "az_mg": float(p[9]),
                             "flags": float(p[10]), "rssi": float(f[5])})
            except (ValueError, IndexError):
                continue
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--out", help="PNG file (default: show the window)")
    a = ap.parse_args(argv)

    with open(a.file, errors="replace") as fh:
        first = fh.readline()
    rows = read_sd(a.file) if first.startswith("ms,P_Pa") else read_radio(a.file)
    if not rows:
        print("no CanSat data found in", a.file)
        return 1

    import matplotlib
    if a.out:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    t = [(r["ms"] - rows[0]["ms"]) / 1000 for r in rows]
    alt = [r["alt_dm"] / 10 for r in rows]
    temp = [r["T_cC"] / 100 for r in rows]
    amod = [math.sqrt(r["ax_mg"] ** 2 + r["ay_mg"] ** 2 + r["az_mg"] ** 2) / 1000 for r in rows]
    has_gyro = "gx_dds" in rows[0]
    n = 4 if has_gyro or "rssi" in rows[0] else 3

    fig, ax = plt.subplots(n, 1, figsize=(9, 2.3 * n), sharex=True)
    ax[0].plot(t, alt)
    ax[0].set_ylabel("altura (m)")
    ax[1].plot(t, temp, color="tab:red")
    ax[1].set_ylabel("T (°C)")
    ax[2].plot(t, amod, color="tab:green")
    ax[2].set_ylabel("|a| (g)")
    if has_gyro:
        for k, c in (("gx_dds", "x"), ("gy_dds", "y"), ("gz_dds", "z")):
            ax[3].plot(t, [r[k] / 10 for r in rows], label=c)
        ax[3].set_ylabel("giro (°/s)")
        ax[3].legend(loc="upper right")
    elif "rssi" in rows[0]:
        ax[3].plot(t, [r["rssi"] for r in rows], ".", color="tab:purple")
        ax[3].set_ylabel("RSSI (dBm)")
    ax[-1].set_xlabel("tiempo (s)")
    for x in ax:
        x.grid(alpha=0.3)
    vmax = max(alt)
    fig.suptitle(f"{a.file}: {len(rows)} muestras, altura máxima {vmax:.1f} m")
    fig.tight_layout()
    if a.out:
        fig.savefig(a.out, dpi=120)
        print("saved", a.out)
    else:
        plt.show()
    return 0


if __name__ == "__main__":
    sys.exit(main())
