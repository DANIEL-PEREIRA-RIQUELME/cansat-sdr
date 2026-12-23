#!/usr/bin/env python3
"""Packet error rate and RSSI statistics from an rx_node log.

Reads logs written by serial_logger.py (or a raw copy of the rx_node console) and computes, per
transmitter id, the received/lost packets (from sequence gaps), PER and RSSI statistics.
Optionally restrict to a time window (--from/--to in seconds since the first line).

Example:
  python3 per_report.py ../resultados/T07/rx_dual_100k.log --plot
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


def parse(path):
    rows = []
    t0 = None
    for line in Path(path).read_text(errors="ignore").splitlines():
        if line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 3:      # serial_logger format
            t_pc, msg = float(parts[1]), parts[2]
        else:
            t_pc, msg = None, parts[0]
        if not msg.startswith("RX,"):
            continue
        f = msg.split(",")
        if len(f) < 9:
            continue
        try:
            ms, rssi, tx_id, seq = int(f[1]), int(f[5]), f[6], int(f[7])
        except ValueError:
            continue
        t = t_pc if t_pc is not None else ms / 1000
        t0 = t if t0 is None else t0
        rows.append((t - t0, tx_id, seq, rssi))
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("log")
    p.add_argument("--from", dest="t_from", type=float, default=0)
    p.add_argument("--to", dest="t_to", type=float, default=float("inf"))
    p.add_argument("--plot", action="store_true")
    a = p.parse_args(argv)

    rows = [r for r in parse(a.log) if a.t_from <= r[0] <= a.t_to]
    if not rows:
        print("no RX lines found")
        return 1
    by_id = defaultdict(list)
    for t, i, s, r in rows:
        by_id[i].append((t, s, r))
    print(f"{a.log}: {len(rows)} packets, window {rows[0][0]:.1f}-{rows[-1][0]:.1f} s")
    for i, lst in sorted(by_id.items()):
        seqs = np.array([s for _, s, _ in lst])
        rssi = np.array([r for _, _, r in lst])
        expected = int(seqs.max() - seqs.min() + 1)
        received = len(np.unique(seqs))
        lost = expected - received
        per = 100.0 * lost / expected if expected else float("nan")
        print(f"  TX {i}: received {received}/{expected}  lost {lost}  PER {per:.2f} %   "
              f"RSSI mean {rssi.mean():.1f} dBm  min {rssi.min()}  max {rssi.max()}  std {rssi.std():.1f}")
    if a.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(10, 4))
        for i, lst in sorted(by_id.items()):
            t = [x[0] for x in lst]
            r = [x[2] for x in lst]
            ax.plot(t, r, ".", ms=3, label=f"TX {i}")
        ax.set_xlabel("time [s]")
        ax.set_ylabel("RSSI [dBm]")
        ax.grid(alpha=0.3)
        ax.legend()
        out = Path(a.log).with_suffix(".rssi.png")
        fig.tight_layout()
        fig.savefig(out, dpi=130)
        print(f"plot: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
