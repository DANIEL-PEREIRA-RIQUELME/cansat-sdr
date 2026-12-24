#!/usr/bin/env python3
"""analizar_resiliencia - offline analysis & PASS/FAIL verification of the R00-R12 raw IQ captures.

Input
    A GNU Radio ``.cf32`` recording (interleaved complex64, 8 bytes/sample) plus its side-car:
      * ``<file>.cf32.json``      written by ``orquestador_tx.py`` (fc, fs, gain, test_id, EVT ``events``,
                                  HOP ``hops``, optional ``grc_recording``), or as a fallback
      * ``<file>.cf32.grc.json``  written by the recorder (fc, fs, gain, ``t_start_epoch_s``; no events).

Memory model
    One streaming pass with ``np.fromfile`` blocks of ~2.4 M samples (~19 MB). Only reduced spectra are
    kept (rows x nfft float32, capped to ~200 MB), so peak RAM stays far below 500 MB for multi-GB files.

Waterfall (no burst can be missed)
    Each row of ``dt`` seconds is the max-hold of ALL contiguous, non-overlapping Hann FFT frames inside
    the row (e.g. 234 frames of 2048 samples for dt = 0.2 s at 2.4 MS/s). A 300 kbit/s packet of ~1.6 ms
    always covers at least one full 0.85 ms frame, so every burst of every bitrate (1.2k..300k) is drawn
    at full brightness. This is a strictly stronger guarantee than sampling 24-40 frames per row.

Time alignment (step windows are [t_start + 0.4 s, t_end - 0.3 s])
    1. ``events[].t_iq_s``  (orquestador_tx.py found the recorder's .grc.json)          -> used directly
    2. ``t_epoch_s`` - ``grc_recording.t_start_epoch_s`` (or the .grc.json next to the file)
    3. relative times (``t_run_s``) + offset: ``--time-offset`` if given, otherwise the offset is found
       automatically by matching the step boundaries with the spectral novelty curve of the waterfall.
    ``--time-offset`` is always added on top (manual correction); ``--auto-align`` forces the automatic
    refinement (+-3 s) even when absolute timing exists.

Outputs (default ``pruebas_resiliencia/resultados/<stem>/``)
    <test>_waterfall.png, <test>_psd_tramos.png, <test>_verificacion_{carson|trayectoria|resumen}.png,
    <test>_resumen.json, <test>_informe.md   (+ a PASS/WARN/FAIL summary on stdout; exit code 1 on FAIL)

Usage
    python analizar_resiliencia.py <capture.cf32> [--out-dir DIR] [--nfft 2048] [--dt 0.2]
           [--time-offset S] [--auto-align] [--test R09B] [--fc HZ] [--fs HZ]

Requires only numpy, scipy and matplotlib (WinPython 3.12 compatible).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import transforms  # noqa: E402
from scipy import fft as sfft  # noqa: E402
from scipy import signal  # noqa: E402
from scipy.ndimage import median_filter, uniform_filter1d  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_RESULTS = ROOT / "resultados"

# ---------------------------------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------------------------------
CLIP_LEVEL = 0.98             # |I| or |Q| above this = ADC rail
CLIP_PASS, CLIP_WARN = 1e-3, 1e-2
GUARD_START_S, GUARD_END_S = 0.4, 0.3
FREQ_TOL_HZ = 15e3            # step-to-step relative frequency accuracy
GATE_DB = 2.0                 # frame power above the noise-frame reference -> "burst" frame
DETECT_SNR_DB = 10.0
SRD_BAND_HZ = (433.05e6, 434.79e6)
F_COLLIDE_HZ = 433.92e6
MAX_ROW_BYTES = 200e6         # cap on the reduced spectra kept in RAM

# Palette (validated categorical order + status colours + inks)
C_BLUE, C_ORANGE, C_AQUA, C_YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
C_MAGENTA, C_GREEN, C_VIOLET, C_RED = "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
STATUS_COLOR = {"PASS": "#0aac23", "WARN": "#fbb315", "FAIL": "#dc3c3d", "FAIL_SATURATION": "#dc3c3d",
                "INFO": "#666666", "N/A": "#9c9c9c"}
STATUS_RANK = {"PASS": 0, "INFO": 0, "N/A": 0, "WARN": 1, "FAIL": 2, "FAIL_SATURATION": 2}
BOARD_COLOR = {"A": C_BLUE, "B": C_ORANGE}

SH_FSK = {0: "FSK", 1: "GFSK BT1.0", 2: "GFSK BT0.5", 3: "GFSK BT0.3"}
SH_OOK = {0: "OOK", 1: "OOK fc=BR", 2: "OOK fc=2BR"}
PAT_NAME = {0: "ASCII", 1: "0x00", 2: "0xAA"}
DC_NAME = {0: "none", 1: "Manchester", 2: "whitening"}

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "axes.titlecolor": INK, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
})


# ---------------------------------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------------------------------
def db(x):
    return 10.0 * np.log10(np.maximum(np.asarray(x, dtype=np.float64), 1e-20))


def lower_half_median(x) -> float:
    x = np.asarray(x, dtype=np.float64).ravel()
    x = x[np.isfinite(x)]
    if x.size == 0:
        return float("nan")
    s = np.sort(x)
    return float(np.median(s[: max(1, s.size // 2)]))


def num(prm: dict | None, key: str, default=None):
    if not prm:
        return default
    v = prm.get(key, default)
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def finite(x) -> bool:
    return x is not None and isinstance(x, (int, float, np.floating, np.integer)) and math.isfinite(float(x))


def parabolic(f: np.ndarray, y: np.ndarray, i: int) -> float:
    if i <= 0 or i >= len(y) - 1:
        return float(f[i])
    a, b, c = float(y[i - 1]), float(y[i]), float(y[i + 1])
    den = a - 2 * b + c
    d = 0.0 if den == 0 else 0.5 * (a - c) / den
    d = max(-0.5, min(0.5, d))
    return float(f[i] + d * (f[1] - f[0]))


def longest_run(mask: np.ndarray) -> int:
    if not mask.any():
        return 0
    d = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    return int((ends - starts).max())


def fmt_rate(v) -> str:
    if v is None:
        return "?"
    v = float(v)
    return f"{v / 1000:.4g}k" if v >= 1000 else f"{v:g}"


def clip_status(r: float) -> str:
    if not finite(r):
        return "N/A"
    if r < CLIP_PASS:
        return "PASS"
    if r <= CLIP_WARN:
        return "WARN"
    return "FAIL_SATURATION"


def worst(statuses) -> str:
    out = "PASS"
    for s in statuses:
        if STATUS_RANK.get(s, 0) > STATUS_RANK.get(out, 0):
            out = s
    return "FAIL" if out == "FAIL_SATURATION" else out


def clean_json(o):
    if isinstance(o, dict):
        return {str(k): clean_json(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean_json(v) for v in o]
    if isinstance(o, np.ndarray):
        return clean_json(o.tolist())
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        v = float(o)
        return v if math.isfinite(v) else None
    if isinstance(o, Path):
        return str(o)
    return o


def short_desc(prm: dict, test: str) -> str:
    act = str(prm.get("action", "?")).lower()
    if act in ("off", ""):
        return "off"
    fk = num(prm, "f_khz")
    fstr = f"{fk / 1000:.3f}" if fk is not None else "?"
    p = num(prm, "p")
    pstr = f" {p:+.0f}dBm" if p is not None else ""
    if act == "cw":
        return f"CW {fstr}{pstr}"
    if act != "pkt":
        return str(prm.get("action"))
    mod = str(prm.get("mod", "fsk")).lower()
    sh = int(num(prm, "sh", 0) or 0)
    name = (SH_OOK if mod == "ook" else SH_FSK).get(sh, f"{mod.upper()} sh{sh}")
    s = f"{name} {fstr} BR{fmt_rate(num(prm, 'br'))}"
    if mod != "ook":
        s += f"/fd{fmt_rate(num(prm, 'fd'))}"
    s += pstr
    if test.startswith("R03"):
        s += f" {PAT_NAME.get(int(num(prm, 'pat', -1) or 0), '?')}/{DC_NAME.get(int(num(prm, 'dc', -1) or 0), '?')}"
    if test.startswith("R04"):
        s += f" ramp{int(num(prm, 'ramp', 0) or 0)}"
    if test.startswith("R12") or test.startswith("R07"):
        s += f" per{int(num(prm, 'per', 0) or 0)}"
    if int(num(prm, "hop", 0) or 0):
        s += " HOP"
    return s


# ---------------------------------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------------------------------
def parse_name(stem: str) -> dict:
    out: dict = {}
    m = re.search(r"fc(\d+)k", stem)
    if m:
        out["fc"] = int(m.group(1)) * 1e3
    m = re.search(r"fs(\d+)k", stem)
    if m:
        out["fs"] = int(m.group(1)) * 1e3
    m = re.search(r"_g(\d+(?:\.\d+)?)", stem)
    if m:
        out["gain"] = float(m.group(1))
    m = re.search(r"(?<![A-Za-z0-9])(R\d{2}[A-Z]?)(?![0-9])", stem)
    if m:
        out["test"] = m.group(1)
    return out


def load_meta(path: Path) -> tuple[dict, dict, list[str]]:
    notes: list[str] = []
    meta: dict = {}
    grc: dict = {}
    side = Path(str(path) + ".json")
    grc_p = Path(str(path) + ".grc.json")
    for p, target in ((side, "meta"), (grc_p, "grc")):
        if p.exists():
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                if target == "meta":
                    meta = d
                else:
                    grc = d
            except (OSError, ValueError) as exc:
                notes.append(f"could not read {p.name}: {exc}")
    if not grc and isinstance(meta.get("grc_recording"), dict):
        grc = meta["grc_recording"]
    if not meta and grc:
        meta = dict(grc)
        notes.append("side-car .cf32.json missing: using .cf32.grc.json (no EVT events -> single segment)")
    if not meta and not grc:
        notes.append("no side-car found: fc/fs/test taken from the file name / CLI")
    return meta, grc, notes


# ---------------------------------------------------------------------------------------------------
# Streaming pass
# ---------------------------------------------------------------------------------------------------
@dataclass
class Rows:
    dt: float
    L: int
    frames: int
    nfft: int
    maxhold: np.ndarray
    mean: np.ndarray
    gsum: np.ndarray
    gn: np.ndarray
    clip: np.ndarray
    zeros: np.ndarray
    zrun: np.ndarray
    nonfinite: np.ndarray
    pwr: np.ndarray

    @property
    def n(self) -> int:
        return self.maxhold.shape[0]

    @property
    def t0(self) -> np.ndarray:
        return np.arange(self.n) * self.dt


def read_iq(fh, start: int, count: int) -> np.ndarray:
    fh.seek(int(start) * 8)
    return np.fromfile(fh, dtype=np.complex64, count=int(count))


def probe_noise_frame_power(path: Path, n_total: int, nfft: int, win: np.ndarray, n_probe: int = 512) -> float:
    """10th percentile of the total power of frames spread over the file (= noise-only frame power)."""
    if n_total < nfft:
        return 0.0
    starts = np.linspace(0, n_total - nfft, n_probe).astype(np.int64)
    frames = []
    with open(path, "rb") as fh:
        for s in starts:
            x = read_iq(fh, s, nfft)
            if len(x) == nfft:
                frames.append(np.nan_to_num(x))
    if not frames:
        return 0.0
    X = sfft.fft(np.stack(frames) * win, axis=1)
    fp = (X.real ** 2 + X.imag ** 2).sum(axis=1)
    fp = fp[fp > 0]
    return float(np.percentile(fp, 10)) if fp.size else 0.0


def stream_pass(path: Path, n_total: int, nfft: int, frames_per_row: int, gate_thr: float,
                workers: int) -> Rows:
    L = frames_per_row * nfft
    nrows = n_total // L
    if nrows == 0:
        raise SystemExit("capture shorter than one waterfall row: lower --dt or --nfft")
    win = signal.windows.hann(nfft, sym=False).astype(np.float32)
    maxhold = np.zeros((nrows, nfft), np.float32)
    mean = np.zeros((nrows, nfft), np.float32)
    gsum = np.zeros((nrows, nfft), np.float32)
    gn = np.zeros(nrows, np.int64)
    clip = np.zeros(nrows, np.int64)
    zeros = np.zeros(nrows, np.int64)
    zrun = np.zeros(nrows, np.int64)
    nonfin = np.zeros(nrows, np.int64)
    pwr = np.zeros(nrows, np.float64)
    rows_per_block = max(1, int(2_400_000 // L))
    t_start = time.perf_counter()
    next_pct = 10
    done = 0
    with open(path, "rb") as fh:
        r = 0
        while r < nrows:
            nb = min(rows_per_block, nrows - r)
            blk = read_iq(fh, r * L, nb * L)
            nb = len(blk) // L
            if nb == 0:
                break
            for k in range(nb):
                i = r + k
                x = blk[k * L:(k + 1) * L]
                v = x.view(np.float32)
                fin = np.isfinite(v)
                if not fin.all():
                    nonfin[i] = int(v.size - np.count_nonzero(fin))
                    x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
                    v = x.view(np.float32)
                a = np.abs(v) > CLIP_LEVEL
                clip[i] = np.count_nonzero(a[0::2] | a[1::2])
                zm = (v[0::2] == 0) & (v[1::2] == 0)
                nz = int(np.count_nonzero(zm))
                zeros[i] = nz
                if nz:
                    zrun[i] = longest_run(zm)
                v64 = v.astype(np.float64)
                pwr[i] = 2.0 * float(np.dot(v64, v64)) / v64.size
                del v64
                fr = x.reshape(frames_per_row, nfft) * win
                S = sfft.fft(fr, axis=1, workers=workers, overwrite_x=True)
                p = S.real ** 2 + S.imag ** 2
                del S, fr
                fp = p.sum(axis=1)
                maxhold[i] = p.max(axis=0)
                mean[i] = p.mean(axis=0)
                m = fp > gate_thr
                c = int(np.count_nonzero(m))
                gn[i] = c
                if c:
                    gsum[i] = p[m].sum(axis=0)
            r += nb
            done = r
            pct = 100.0 * r / nrows
            if pct >= next_pct:
                el = time.perf_counter() - t_start
                print(f"  .. {pct:5.1f} %  ({r * L / 1e6:.0f} M samples, {el:.1f} s)", flush=True)
                next_pct = (int(pct) // 10 + 1) * 10
            del blk
    if done < nrows:
        maxhold, mean, gsum = maxhold[:done], mean[:done], gsum[:done]
        gn, clip, zeros, zrun, nonfin, pwr = gn[:done], clip[:done], zeros[:done], zrun[:done], nonfin[:done], pwr[:done]
    scale = np.float32(1.0 / float(np.sum(win)) ** 2)       # 0 dBFS = full-scale tone in one bin
    maxhold = np.fft.fftshift(maxhold * scale, axes=1)
    mean = np.fft.fftshift(mean * scale, axes=1)
    gsum = np.fft.fftshift(gsum * scale, axes=1)
    return Rows(dt=0.0, L=L, frames=frames_per_row, nfft=nfft, maxhold=maxhold, mean=mean, gsum=gsum, gn=gn,
                clip=clip, zeros=zeros, zrun=zrun, nonfinite=nonfin, pwr=pwr)


# ---------------------------------------------------------------------------------------------------
# Spectra & metrics
# ---------------------------------------------------------------------------------------------------
def notch(p: np.ndarray, mask: np.ndarray) -> np.ndarray:
    if not mask.any():
        return p
    q = np.array(p, dtype=np.float64, copy=True)
    idx = np.arange(len(q))
    q[mask] = np.interp(idx[mask], idx[~mask], q[~mask])
    return q


def notch_rows(a: np.ndarray, mask: np.ndarray) -> np.ndarray:
    cols = np.flatnonzero(mask)
    if cols.size == 0:
        return a
    b = np.array(a, copy=True)
    left, right = max(0, cols.min() - 1), min(a.shape[1] - 1, cols.max() + 1)
    b[:, cols] = 0.5 * (a[:, left:left + 1] + a[:, right:right + 1])
    return b


def noise_profile(rows_mean: np.ndarray, df: float) -> np.ndarray:
    q = np.percentile(rows_mean, 10, axis=0)
    k = max(3, int(round(36e3 / df)) | 1)
    return np.maximum(median_filter(q.astype(np.float64), size=k, mode="nearest"), 1e-20)


def occupied_bw(f: np.ndarray, p: np.ndarray, frac: float = 0.99):
    c = np.cumsum(p)
    if c.size == 0 or c[-1] <= 0:
        return float("nan"), float("nan"), float("nan")
    c = c / c[-1]
    tail = (1 - frac) / 2
    lo = f[min(np.searchsorted(c, tail), len(f) - 1)]
    hi = f[min(np.searchsorted(c, 1 - tail), len(f) - 1)]
    return float(hi - lo), float(lo), float(hi)


def step_spectrum(rows: Rows, idx: np.ndarray, prof: np.ndarray, dc_mask: np.ndarray) -> dict:
    mh = notch(rows.maxhold[idx].max(axis=0), dc_mask)
    mean = notch(rows.mean[idx].astype(np.float64).mean(axis=0), dc_mask)
    n_fr = int(len(idx) * rows.frames)
    gn = int(rows.gn[idx].sum())
    gated_used = gn >= max(20, 0.01 * n_fr)
    gated = notch(rows.gsum[idx].astype(np.float64).sum(axis=0) / gn, dc_mask) if gated_used else mean.copy()
    k = lower_half_median(gated / prof)
    if not finite(k) or k <= 0:
        k = 1.0
    noise = k * prof
    ns = np.clip(gated - noise, 0, None)
    g_sm = uniform_filter1d(gated, 3)
    clip = int(rows.clip[idx].sum())
    return {"mh": mh, "mean": mean, "gated": gated, "noise": noise, "ns": ns, "g_db": db(gated),
            "g_sm_db": db(g_sm), "noise_db": db(noise), "mh_db": db(mh), "duty": gn / max(1, n_fr),
            "gated_used": gated_used, "n_frames": n_fr, "clip_ratio": clip / max(1, len(idx) * rows.L),
            "power_dbfs": float(db(np.mean(rows.pwr[idx])))}


def spectrum_metrics(f: np.ndarray, sp: dict, enbw_bins: float, to_abs, span=None) -> dict:
    nf_mean = float(db(lower_half_median(sp["mean"])))
    nf_mh = float(db(lower_half_median(sp["mh"])))
    i_mh = int(np.argmax(sp["mh"]))
    peak_mh = float(sp["mh_db"][i_mh])
    snr = peak_mh - nf_mh
    excess = sp["g_sm_db"] - sp["noise_db"]
    snr_g = float(np.max(excess))
    detected = bool(snr >= DETECT_SNR_DB and snr_g >= 6.0)
    out = {"noise_floor_dbfs": nf_mean, "noise_floor_maxhold_dbfs": nf_mh, "peak_maxhold_dbfs": peak_mh,
           "peak_maxhold_mhz": to_abs(parabolic(f, sp["mh_db"], i_mh)) / 1e6, "snr_db": snr,
           "snr_gated_db": snr_g, "detected": detected, "duty": sp["duty"], "gated_used": sp["gated_used"],
           "clip_ratio": sp["clip_ratio"], "clip_status": clip_status(sp["clip_ratio"]),
           "mean_power_dbfs": sp["power_dbfs"], "obw99_hz": float("nan"), "obw_lo_hz": float("nan"),
           "obw_hi_hz": float("nan"), "bw20_hz": float("nan"), "bw20_noise_limited": False,
           "peak_mhz": float("nan"), "centroid_mhz": float("nan"), "burst_power_dbfs": float("nan")}
    if not detected:
        return out
    m = np.ones_like(f, dtype=bool) if span is None else (f >= span[0]) & (f <= span[1])
    ns = np.where(m, sp["ns"], 0.0)
    obw, lo, hi = occupied_bw(f, ns)
    if not finite(obw):
        return out
    band = (f >= lo) & (f <= hi)
    w = sp["ns"][band]
    centroid = float(np.sum(f[band] * w) / np.sum(w)) if np.sum(w) > 0 else float("nan")
    i_g = int(np.argmax(np.where(m, excess, -np.inf)))
    f_pk = parabolic(f, sp["g_db"], i_g)
    ref = float(sp["g_sm_db"][i_g])
    thr = ref - 20.0
    margin = max(0.5 * obw, 50e3)
    reg = (f >= lo - margin) & (f <= hi + margin)
    above = reg & (sp["g_sm_db"] >= thr)
    bw20 = float(f[above].max() - f[above].min()) if above.any() else float("nan")
    limited = bool(thr < float(np.median(sp["noise_db"][reg])) + 3.0)
    out.update({"obw99_hz": obw, "obw_lo_hz": lo, "obw_hi_hz": hi, "bw20_hz": bw20, "bw20_noise_limited": limited,
                "peak_mhz": to_abs(f_pk) / 1e6, "peak_offset_hz": f_pk,
                "centroid_mhz": to_abs(centroid) / 1e6 if finite(centroid) else float("nan"),
                "burst_power_dbfs": float(db(np.sum(w) / enbw_bins))})
    return out


def blind_peaks(f: np.ndarray, lin: np.ndarray, noise: np.ndarray, df: float, smooth_hz: float,
                min_sep_hz: float, min_snr: float = 15.0, top: int = 2) -> list[tuple[float, float]]:
    """Top spectral blobs (offset_hz, excess_dB) of a smoothed spectrum above noise + min_snr."""
    k = max(1, int(round(smooth_hz / df)))
    sm = uniform_filter1d(lin, k)
    nsm = uniform_filter1d(noise, k)
    ex = db(sm) - db(nsm)
    pk, _ = signal.find_peaks(ex, height=min_snr, distance=max(1, int(min_sep_hz / df)))
    if pk.size == 0:
        return []
    pk = pk[np.argsort(ex[pk])[::-1][:top]]
    return [(parabolic(f, ex, int(i)), float(ex[i])) for i in pk]


# ---------------------------------------------------------------------------------------------------
# Steps & transmitter expectations
# ---------------------------------------------------------------------------------------------------
@dataclass
class Step:
    label: str
    t_start: float
    t_end: float
    a: float
    b: float
    tx: dict
    idx: np.ndarray = field(default_factory=lambda: np.zeros(0, np.int64))
    spec: dict | None = None
    metrics: dict = field(default_factory=dict)

    def desc(self, test: str) -> str:
        if not self.tx:
            return "(no events)"
        parts = [f"{b}: {short_desc(p, test)}" for b, p in sorted(self.tx.items())]
        return " | ".join(parts) if len(parts) > 1 else short_desc(next(iter(self.tx.values())), test)


@dataclass
class TxExp:
    board: str
    f_abs: float
    f_off: float
    bw: float
    half: float
    mode: str
    hop: int
    br: float
    fd: float
    prm: dict


def tx_expectation(board: str, prm: dict, fc: float, ppm: float) -> TxExp | None:
    act = str(prm.get("action", "")).lower()
    if act not in ("cw", "pkt"):
        return None
    fk = num(prm, "f_khz")
    if fk is None:
        return None
    f_abs = fk * 1e3
    f_off = f_abs / (1 + ppm * 1e-6) - fc
    hop = int(num(prm, "hop", 0) or 0)
    br = num(prm, "br", 0.0) or 0.0
    fd = num(prm, "fd", 0.0) or 0.0
    mod = str(prm.get("mod", "fsk")).lower()
    if act == "cw":
        bw, half, mode = 0.0, 8e3, "peak"
    elif mod == "ook":
        bw, half, mode = 2 * br, 1.2 * br + 5e3, "centroid"
    else:
        bw = 2 * (fd + br / 2)
        half = 0.6 * bw + 5e3
        dc, pat = num(prm, "dc"), num(prm, "pat")
        h = 2 * fd / br if br > 0 else 0.0
        if dc == 0 and pat != 2:        # unbalanced data without DC-free coding: centroid is biased
            mode = "tones" if h >= 1.5 else "skip"
        else:
            mode = "centroid"
    return TxExp(board, f_abs, f_off, bw, half, mode, hop, br, fd, prm)


def step_expectations(st: Step, fc: float, ppm: float, include_hop: bool = False) -> list[TxExp]:
    out = []
    for b, prm in sorted(st.tx.items()):
        e = tx_expectation(b, prm, fc, ppm)
        if e is not None and (include_hop or not e.hop):
            out.append(e)
    return out


def tones_mid(f, sp, center, half, fd, df):
    m = np.flatnonzero(np.abs(f - center) <= half)
    if m.size < 5:
        return None
    y = sp["mh_db"][m]
    nf = float(db(lower_half_median(sp["mh"])))
    pk, _ = signal.find_peaks(y, height=nf + 10, distance=max(1, int(0.3 * fd / df)))
    if pk.size < 2:
        return None
    cand = pk[np.argsort(y[pk])[::-1][:8]]
    best = None
    for i in range(len(cand)):
        for j in range(i + 1, len(cand)):
            sep = abs(f[m[cand[i]]] - f[m[cand[j]]])
            if abs(sep - 2 * fd) <= 0.3 * 2 * fd:
                score = min(y[cand[i]], y[cand[j]])
                if best is None or score > best[0]:
                    best = (score, cand[i], cand[j])
    if best is None:
        return None
    fi = parabolic(f, sp["mh_db"], int(m[best[1]]))
    fj = parabolic(f, sp["mh_db"], int(m[best[2]]))
    return 0.5 * (fi + fj), abs(fi - fj)


def measure_tx(f, sp, e: TxExp, center: float, half: float, df: float) -> dict:
    m = np.abs(f - center) <= half
    if np.count_nonzero(m) < 3:
        return {"detected": False}
    ex = sp["g_sm_db"] - sp["noise_db"]
    snr_loc = float(np.max(ex[m]))
    if snr_loc < 8.0:
        return {"detected": False, "snr_local_db": snr_loc}
    res: dict = {"detected": True, "snr_local_db": snr_loc, "estimator": e.mode}
    if e.mode == "peak":
        ii = np.flatnonzero(m)
        i = int(ii[np.argmax(sp["g_db"][ii])])
        res["f_off"] = parabolic(f, sp["g_db"], i)
        return res
    if e.mode == "tones":
        tm = tones_mid(f, sp, center, half, e.fd, df)
        if tm is not None:
            res["f_off"], res["tone_sep_hz"] = tm
            return res
        res["estimator"] = "centroid(fallback)"
    w = sp["ns"][m]
    if np.sum(w) <= 0:
        return {"detected": False, "snr_local_db": snr_loc}
    res["f_off"] = float(np.sum(f[m] * w) / np.sum(w))
    return res


def build_steps(events: list[dict], times: list[float], duration: float) -> tuple[list[Step], list[float]]:
    starts: dict[str, float] = {}
    tx: dict[str, dict] = {}
    end_times: list[float] = []
    for t, e in sorted(zip(times, events), key=lambda z: z[0]):
        st = str(e.get("step", "?"))
        if st.upper() == "END":
            end_times.append(t)
            continue
        board = str(e.get("board") or e.get("id") or "?")
        prm = dict(e.get("params") or {})
        if "action" not in prm:
            desc = str(e.get("desc", "")).split()
            prm["action"] = desc[0] if desc else ""
        if st not in starts:
            starts[st] = t
            tx[st] = {}
        else:
            starts[st] = min(starts[st], t)
        tx[st][board] = prm
    order = sorted(starts, key=lambda s: starts[s])
    t0s = [starts[s] for s in order]
    typical = float(np.median(np.diff(t0s))) if len(t0s) > 1 else 10.0
    steps = []
    for i, s in enumerate(order):
        if i + 1 < len(order):
            te = t0s[i + 1]
        elif end_times:
            te = min(end_times)
        else:
            te = min(duration, t0s[i] + typical)
        steps.append(Step(s, t0s[i], te, 0.0, 0.0, tx[s]))
    return steps, end_times


def event_base_times(meta: dict, grc: dict, items: list[dict]) -> tuple[list[float], str, bool]:
    """Return (times, method, absolute)."""
    if not items:
        return [], "none", True
    if all(isinstance(e.get("t_iq_s"), (int, float)) for e in items):
        return [float(e["t_iq_s"]) for e in items], "events.t_iq_s", True
    t0 = grc.get("t_start_epoch_s") if grc else None
    if isinstance(t0, (int, float)) and all(isinstance(e.get("t_epoch_s"), (int, float)) for e in items):
        return [float(e["t_epoch_s"]) - float(t0) for e in items], "t_epoch_s - grc.t_start_epoch_s", True
    run_rel = (meta.get("orchestrator") or {}).get("run_sent_t_rel_s")
    out = []
    for e in items:
        if isinstance(e.get("t_run_s"), (int, float)):
            out.append(float(e["t_run_s"]))
        elif isinstance(e.get("t_rel_s"), (int, float)):
            out.append(float(e["t_rel_s"]) - (float(run_rel) if isinstance(run_rel, (int, float)) else 0.0))
        else:
            out.append(0.0)
    return out, "relative (t_run_s)", False


def auto_time_offset(rows_db: np.ndarray, dt: float, boundaries: list[float], duration: float,
                     search: tuple[float, float] | None = None) -> tuple[float, float]:
    """Offset that best places the step boundaries on spectral changes of the waterfall."""
    n = rows_db.shape[0]
    if n < 8 or not boundaries:
        return 0.0, 0.0
    nb = min(128, rows_db.shape[1])
    g = rows_db.shape[1] // nb
    X = rows_db[:, :g * nb].reshape(n, nb, g).mean(axis=2)
    w = max(2, int(round(1.5 / dt)))
    if n < 2 * w + 2:
        w = max(1, n // 4)
    c = np.vstack([np.zeros((1, nb)), np.cumsum(X, axis=0)])
    r = np.arange(w, n - w + 1)
    nov = np.abs((c[r] - c[r - w]) / w - (c[r + w] - c[r]) / w).mean(axis=1)
    tn = r * dt
    bnd = np.asarray(boundaries, dtype=np.float64)
    lo, hi = search if search else (-float(bnd.max()), duration - float(bnd.min()))
    grid = np.arange(lo, hi + dt / 8, dt / 4)
    if grid.size == 0:
        return 0.0, 0.0
    scores = np.array([np.interp(bnd + o, tn, nov, left=0.0, right=0.0).sum() for o in grid])
    i = int(np.argmax(scores))
    quality = float(scores[i] / (np.median(scores) + 1e-12))
    return float(grid[i]), quality


# ---------------------------------------------------------------------------------------------------
# Hops
# ---------------------------------------------------------------------------------------------------
def verify_hops(path: Path, n_total: int, fs: float, fc: float, ppm: float, nfft: int, hops: list[dict],
                steps: list[Step], df: float, dc_mask: np.ndarray, to_abs) -> dict:
    win = signal.windows.hann(nfft, sym=False).astype(np.float32)
    scale = 1.0 / float(np.sum(win)) ** 2
    f = np.fft.fftshift(np.fft.fftfreq(nfft, 1 / fs))
    groups: dict[str, list[dict]] = {}
    for h in hops:
        groups.setdefault(h["board"], []).append(h)
    results = []
    duration = n_total / fs
    with open(path, "rb") as fh:
        for board, hl in groups.items():
            hl.sort(key=lambda z: z["t"])
            ts = [h["t"] for h in hl]
            dwell = float(np.median(np.diff(ts))) if len(ts) > 1 else 0.2
            for i, h in enumerate(hl[:3000]):
                st = next((s for s in steps if s.t_start - 0.05 <= h["t"] < s.t_end), steps[0] if steps else None)
                prm = dict((st.tx.get(board) if st else None) or {"action": "pkt"})
                prm["f_khz"] = h["f_abs"] / 1e3
                prm["action"] = "pkt" if str(prm.get("action")) != "cw" else "cw"
                e = tx_expectation(board, prm, fc, ppm)
                if e is None:
                    continue
                t_a = h["t"] + 0.01
                t_b = (ts[i + 1] if i + 1 < len(ts) else h["t"] + dwell) - 0.01
                t_b = min(t_b, t_a + 0.6)
                rec = {"t": h["t"], "board": board, "expected_mhz": h["f_abs"] / 1e6, "detected": False,
                       "collision": False}
                if st is not None:
                    for o in step_expectations(st, fc, ppm):
                        if o.board != board and abs(o.f_abs - e.f_abs) < e.half + o.half:
                            rec["collision"] = True
                if t_a < 0 or t_b > duration or (t_b - t_a) * fs < 4 * nfft:
                    rec["note"] = "outside capture"
                    results.append(rec)
                    continue
                cnt = int((t_b - t_a) * fs) // nfft * nfft
                x = np.nan_to_num(read_iq(fh, int(t_a * fs), cnt))
                cnt = len(x) // nfft * nfft
                if cnt < 4 * nfft:
                    results.append(rec)
                    continue
                X = sfft.fft(x[:cnt].reshape(-1, nfft) * win, axis=1)
                mh = np.fft.fftshift((X.real ** 2 + X.imag ** 2).max(axis=0)) * scale
                mh = notch(mh, dc_mask)
                mh_db = db(uniform_filter1d(mh, 3))
                nf = float(db(lower_half_median(mh)))
                m = np.flatnonzero(np.abs(f - e.f_off) <= e.half + 40e3)
                if m.size < 3:
                    results.append(rec)
                    continue
                j = int(m[np.argmax(mh_db[m])])
                snr = float(mh_db[j] - nf)
                rec["snr_db"] = snr
                if snr >= DETECT_SNR_DB:
                    fm = to_abs(parabolic(f, mh_db, j))
                    rec.update({"detected": True, "measured_mhz": fm / 1e6, "err_hz": fm - h["f_abs"]})
                results.append(rec)
    offsets = {}
    for board in groups:
        errs = [r["err_hz"] for r in results if r["board"] == board and r["detected"] and not r["collision"]]
        offsets[board] = float(np.median(errs)) if errs else 0.0
    for r in results:
        if r.get("detected"):
            r["rel_err_hz"] = r["err_hz"] - offsets[r["board"]]
            r["hit"] = bool(abs(r["rel_err_hz"]) <= FREQ_TOL_HZ)
        else:
            r["hit"] = False
    valid = [r for r in results if r.get("note") != "outside capture"]
    clear = [r for r in valid if not r["collision"]]
    return {"n_hops": len(results), "n_in_capture": len(valid), "n_collision": sum(r["collision"] for r in valid),
            "hit_rate": (sum(r["hit"] for r in clear) / len(clear)) if clear else float("nan"),
            "offsets_hz": offsets, "hops": results}


# ---------------------------------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------------------------------
def fig_waterfall(out: Path, test: str, rows: Rows, fx: np.ndarray, steps: list[Step], end_times: list[float],
                  info: dict) -> None:
    img = db(rows.maxhold).astype(np.float32)
    t_end = rows.n * rows.dt
    vmax = float(np.percentile(img, 99.97)) + 1.0
    vmin = max(float(np.percentile(img, 5)), vmax - 80.0)
    dfx = fx[1] - fx[0]
    fig, ax = plt.subplots(figsize=(13, 9.5), dpi=150)
    im = ax.imshow(img, aspect="auto", origin="upper", cmap="inferno", vmin=vmin, vmax=vmax,
                   extent=[fx[0] - dfx / 2, fx[-1] + dfx / 2, t_end, 0])
    ax.grid(False)
    for edge in SRD_BAND_HZ:
        if fx[0] < edge / 1e6 < fx[-1]:
            ax.axvline(edge / 1e6, color="#bbbbbb", ls=":", lw=0.8)
    tr = transforms.blended_transform_factory(ax.transAxes, ax.transData)
    for st in steps:
        if 0 <= st.t_start <= t_end:
            ax.axhline(st.t_start, color="white", ls="--", lw=0.9, alpha=0.9)
            ax.text(0.995, st.t_start + 0.08 * max(1.0, t_end / 60), f"S{st.label}  {st.desc(test)}",
                    transform=tr, ha="right", va="top", fontsize=7.5, color="white",
                    bbox={"facecolor": "black", "alpha": 0.55, "edgecolor": "none", "pad": 1.5})
    for te in end_times[:1]:
        if 0 <= te <= t_end:
            ax.axhline(te, color="white", ls="--", lw=0.9, alpha=0.9)
            ax.text(0.995, te + 0.08 * max(1.0, t_end / 60), "END", transform=tr, ha="right", va="top",
                    fontsize=7.5, color="white", bbox={"facecolor": "black", "alpha": 0.55, "edgecolor": "none"})
    ax.set_xlabel("Frequency [MHz]")
    ax.set_ylabel("Time since start of recording [s]")
    cb = fig.colorbar(im, ax=ax, pad=0.01, fraction=0.035)
    cb.set_label(f"Max-hold power per bin [dBFS]  (RBW {info['rbw_hz'] / 1e3:.2f} kHz)")
    ax.set_title(f"{test} - raw IQ waterfall (max-hold of all {rows.frames} FFT frames per {rows.dt * 1e3:.0f} ms row)\n"
                 f"fc = {info['fc'] / 1e6:.3f} MHz | fs = {info['fs'] / 1e6:.3f} MS/s | gain = {info['gain']} dB | "
                 f"duration = {info['duration']:.2f} s | clipping ratio = {info['clip_ratio']:.2e} "
                 f"({clip_status(info['clip_ratio'])}) | align: {info['align']}", fontsize=9.5, loc="left")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def fig_psd(out: Path, test: str, steps: list[Step], f: np.ndarray, to_abs) -> None:
    sts = [s for s in steps if s.spec is not None]
    if not sts:
        return
    fx = to_abs(f) / 1e6
    n = len(sts)
    fig, axes = plt.subplots(n, 1, figsize=(12, 1.2 + 2.15 * n), sharex=True, squeeze=False, dpi=140)
    lo_all = min(float(np.percentile(s.spec["mh_db"], 1)) for s in sts) - 8
    lo_all = min(lo_all, min(float(np.min(db(s.spec["mean"]))) for s in sts) - 3)
    hi_all = max(float(np.max(s.spec["mh_db"])) for s in sts) + 6
    for k, (ax, st) in enumerate(zip(axes[:, 0], sts)):
        sp, mt = st.spec, st.metrics
        ax.plot(fx, sp["mh_db"], color=C_ORANGE, lw=0.8, label="max-hold")
        ax.plot(fx, db(sp["mean"]), color=C_BLUE, lw=1.0, label="Welch mean")
        if sp["gated_used"]:
            ax.plot(fx, sp["g_db"], color=C_AQUA, lw=0.8, ls="--", label="burst-gated mean")
        ax.plot(fx, sp["noise_db"], color=INK2, lw=0.6, ls=":", label="noise profile")
        if finite(mt.get("obw99_hz")):
            ax.axvspan(to_abs(mt["obw_lo_hz"]) / 1e6, to_abs(mt["obw_hi_hz"]) / 1e6, color=C_BLUE, alpha=0.10, lw=0)
        ax.set_ylim(max(lo_all, hi_all - 110), hi_all)
        ax.set_ylabel(f"S{st.label}\n[dBFS]")
        obw = f"{mt['obw99_hz'] / 1e3:.1f} kHz" if finite(mt.get("obw99_hz")) else "n/a"
        pk = f"{mt['peak_mhz']:.4f} MHz" if finite(mt.get("peak_mhz")) else "n/a"
        txt = (f"S{st.label} [{st.a:.1f}-{st.b:.1f} s]  {st.desc(test)}\n"
               f"OBW99 {obw} | peak {pk} | SNR {mt['snr_db']:.1f} dB | clip {mt['clip_ratio']:.1e} "
               f"({mt['clip_status']}) | duty {100 * mt['duty']:.0f} %")
        ax.text(0.005, 0.97, txt, transform=ax.transAxes, va="top", ha="left", fontsize=7.3, color=INK,
                bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": GRID, "pad": 2})
        if k == 0:
            ax.legend(loc="upper right", fontsize=7.5, ncol=4)
    axes[-1, 0].set_xlabel("Frequency [MHz]")
    fig.suptitle(f"{test} - PSD per step (max-hold, Welch mean, burst-gated mean; shaded = OBW 99 %)",
                 x=0.01, y=0.996, ha="left", fontsize=10, color=INK)
    fig.tight_layout(rect=[0, 0, 1, 0.985])
    fig.savefig(out)
    plt.close(fig)


def _xlabels(sts: list[Step], test: str) -> list[str]:
    labs = []
    for s in sts:
        lab = f"S{s.label}"
        p = next(iter(s.tx.values()), {}) if s.tx else {}
        if test.startswith("R01"):
            lab += f"\n{fmt_rate(num(p, 'br'))}/{fmt_rate(num(p, 'fd'))}"
        elif test.startswith("R05") and num(p, "p") is not None:
            lab += f"\n{num(p, 'p'):+.0f} dBm"
        labs.append(lab)
    return labs


def _clip_panel(ax, sts, x):
    vals = [max(s.metrics.get("clip_ratio", 0.0), 1e-7) for s in sts]
    cols = [STATUS_COLOR.get(s.metrics.get("clip_status", "N/A"), INK2) for s in sts]
    ax.bar(x, vals, color=cols, width=0.6)
    ax.set_yscale("log")
    ax.axhline(CLIP_PASS, color=STATUS_COLOR["WARN"], ls="--", lw=0.9)
    ax.axhline(CLIP_WARN, color=STATUS_COLOR["FAIL"], ls="--", lw=0.9)
    ax.set_ylim(1e-7, max(1.0, max(vals) * 2))
    ax.set_ylabel("Clipping ratio")
    for xi, s in zip(x, sts):
        ax.text(xi, max(s.metrics.get("clip_ratio", 0.0), 1e-7) * 1.4, s.metrics.get("clip_status", ""),
                ha="center", va="bottom", fontsize=7, color=INK2)


def fig_carson(out: Path, test: str, steps: list[Step]) -> None:
    sts = [s for s in steps if s.spec is not None]
    if not sts:
        return
    x = np.arange(len(sts))
    carson = [s.metrics.get("carson_hz", float("nan")) for s in sts]
    obw = [s.metrics.get("obw99_hz", float("nan")) for s in sts]
    bw20 = [s.metrics.get("bw20_hz", float("nan")) for s in sts]
    fig, axs = plt.subplots(3, 1, figsize=(10, 10), dpi=140, sharex=True,
                            gridspec_kw={"height_ratios": [2.2, 1, 1]})
    ax = axs[0]
    ax.plot(x, np.array(carson) / 1e3, color=INK2, lw=2, ls="--", marker="s", ms=8, label="Carson 2(Fdev+BR/2)")
    ax.plot(x, np.array(obw) / 1e3, color=C_BLUE, lw=2, marker="o", ms=8, label="Measured OBW 99 %")
    ax.plot(x, np.array(bw20) / 1e3, color=C_ORANGE, lw=2, marker="^", ms=8, label="Measured -20 dB BW")
    ax.axhline(500, color=STATUS_COLOR["FAIL"], lw=0.9, ls=":")
    ax.text(x[0], 520, "500 kHz (step-6 criterion)", fontsize=7.5, color=INK2)
    ax.set_yscale("log")
    ax.set_ylabel("Bandwidth [kHz]")
    for xi, o in zip(x, obw):
        if finite(o):
            ax.annotate(f"{o / 1e3:.0f}", (xi, o / 1e3), textcoords="offset points", xytext=(8, -3), fontsize=7.5,
                        color=INK)
    ax.legend(loc="upper left")
    ax.set_title(f"{test} - Carson staircase: measured occupied bandwidth vs theory", loc="left")
    axs[1].bar(x, [s.metrics.get("snr_db", 0.0) for s in sts], color=C_BLUE, width=0.6)
    axs[1].set_ylabel("SNR [dB]")
    _clip_panel(axs[2], sts, x)
    axs[2].set_xticks(x, _xlabels(sts, test))
    axs[2].set_xlabel("Step (BR / Fdev)")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def fig_summary(out: Path, test: str, steps: list[Step]) -> None:
    sts = [s for s in steps if s.spec is not None]
    if not sts:
        return
    x = np.arange(len(sts))
    fig, axs = plt.subplots(2, 2, figsize=(13, 8), dpi=140)
    ax = axs[0, 0]
    ax.plot(x, [s.metrics["peak_maxhold_dbfs"] for s in sts], color=C_ORANGE, marker="o", lw=2, label="Peak (max-hold)")
    bp = [s.metrics.get("burst_power_dbfs", float("nan")) for s in sts]
    if any(finite(v) for v in bp):
        ax.plot(x, bp, color=C_AQUA, marker="s", lw=2, label="Burst power (in OBW)")
    ax.plot(x, [s.metrics["noise_floor_dbfs"] for s in sts], color=C_BLUE, marker="v", lw=2, label="Noise floor / bin")
    ax.set_ylabel("Level [dBFS]")
    ax.legend(loc="best", fontsize=8)
    ax.set_title("Peak power, burst power and noise floor", loc="left")
    axs[0, 1].bar(x, [s.metrics["snr_db"] for s in sts], color=C_BLUE, width=0.6)
    axs[0, 1].set_ylabel("SNR [dB]")
    axs[0, 1].set_title("SNR (max-hold peak over max-hold floor)", loc="left")
    axs[1, 0].bar(x, [np.nan_to_num(s.metrics.get("obw99_hz", np.nan)) / 1e3 for s in sts], color=C_BLUE, width=0.6)
    axs[1, 0].set_ylabel("OBW 99 % [kHz]")
    axs[1, 0].set_title("Occupied bandwidth 99 %", loc="left")
    _clip_panel(axs[1, 1], sts, x)
    axs[1, 1].set_title("ADC clipping ratio (|I| or |Q| > 0.98)", loc="left")
    for a in axs.ravel():
        a.set_xticks(x, _xlabels(sts, test), fontsize=8)
    fig.suptitle(f"{test} - per-step summary", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def fig_trajectory(out: Path, test: str, steps: list[Step], rows: Rows, f: np.ndarray, df: float,
                   dc_mask: np.ndarray, to_abs, hop_res: dict | None, offsets: dict) -> None:
    fig, axs = plt.subplots(2, 1, figsize=(12, 9.5), dpi=140, sharex=True, gridspec_kw={"height_ratios": [2.3, 1]})
    ax = axs[0]
    # Background: per-row blind peaks
    mh = notch_rows(rows.maxhold, dc_mask)
    k = max(1, int(round(40e3 / df)))
    sm = uniform_filter1d(mh.astype(np.float64), k, axis=1)
    pts_t, pts_f = [], []
    for i in range(rows.n):
        y = db(sm[i])
        nf = float(db(lower_half_median(sm[i])))
        pk, _ = signal.find_peaks(y, height=nf + 15, distance=max(1, int(80e3 / df)))
        if pk.size:
            pk = pk[np.argsort(y[pk])[::-1][:2]]
            for j in pk:
                pts_t.append((i + 0.5) * rows.dt)
                pts_f.append(to_abs(f[j]) / 1e6)
    ax.scatter(pts_t, pts_f, s=4, color="#9c9c9c", alpha=0.5, lw=0, label="per-row top-2 peaks (max-hold)")
    for st in steps:
        ax.axvline(st.t_start, color=GRID, lw=0.8)
        for e in step_expectations(st, 0.0, 0.0):
            col = BOARD_COLOR.get(e.board, C_VIOLET)
            ax.hlines(e.f_abs / 1e6, st.t_start, st.t_end, color=col, lw=1.2, ls="--", alpha=0.9)
        tm = 0.5 * (st.a + st.b)
        for b, r in (st.metrics.get("tx") or {}).items():
            if r.get("measured_mhz") is None:
                continue
            col = BOARD_COLOR.get(b, C_VIOLET)
            filled = r.get("overlap") in ("clear", "cochannel")
            ax.plot(tm, r["measured_mhz"], marker="o", ms=8, mfc=col if filled else "white", mec=col, mew=1.6, ls="none")
        for fb in st.metrics.get("blind_peaks_mhz", []):
            ax.plot(tm, fb, marker="x", ms=9, color=C_VIOLET, mew=1.6, ls="none")
        if st.metrics.get("collision_expected"):
            ax.annotate("collision", (tm, F_COLLIDE_HZ / 1e6), textcoords="offset points", xytext=(10, 18),
                        fontsize=8.5, color=STATUS_COLOR["FAIL"],
                        arrowprops={"arrowstyle": "->", "color": STATUS_COLOR["FAIL"], "lw": 1})
    if hop_res:
        hx = [h["t"] for h in hop_res["hops"]]
        ax.scatter(hx, [h["expected_mhz"] for h in hop_res["hops"]], s=22, marker="s", facecolors="none",
                   edgecolors=C_ORANGE, lw=1.0, label="hop expected")
        det = [h for h in hop_res["hops"] if h.get("detected")]
        ax.scatter([h["t"] for h in det], [h["measured_mhz"] for h in det], s=10, color=C_ORANGE, label="hop measured")
    # legend proxies
    for b, col in BOARD_COLOR.items():
        if any(b in s.tx for s in steps):
            ax.plot([], [], color=col, ls="--", label=f"TX-{b} expected")
            ax.plot([], [], color=col, marker="o", ls="none", label=f"TX-{b} measured (hollow = overlapped)")
    ax.plot([], [], color=C_VIOLET, marker="x", ls="none", label="step blind peaks (top-2 > noise+15 dB)")
    ax.set_ylabel("Frequency [MHz]")
    ax.legend(loc="upper left", fontsize=7.5, ncol=2)
    offs = ", ".join(f"TX-{b}: {o / 1e3:+.2f} kHz ({o / F_COLLIDE_HZ * 1e6:+.1f} ppm)" for b, o in offsets.items())
    ax.set_title(f"{test} - tracked spectral peaks vs expected TX-A / TX-B frequencies\n"
                 f"combined crystal + RTL-SDR offset: {offs or 'n/a'}", loc="left", fontsize=9.5)
    ax2 = axs[1]
    ax2.axhspan(-FREQ_TOL_HZ / 1e3, FREQ_TOL_HZ / 1e3, color="#eeeeee", lw=0)
    ax2.axhline(0, color=INK2, lw=0.8)
    for st in steps:
        tm = 0.5 * (st.a + st.b)
        for b, r in (st.metrics.get("tx") or {}).items():
            if r.get("rel_err_hz") is None:
                continue
            col = BOARD_COLOR.get(b, C_VIOLET)
            filled = r.get("overlap") in ("clear", "cochannel")
            ax2.plot(tm, r["rel_err_hz"] / 1e3, marker="o", ms=7, mfc=col if filled else "white", mec=col, ls="none")
    if hop_res:
        for h in hop_res["hops"]:
            if h.get("rel_err_hz") is not None:
                ax2.plot(h["t"], h["rel_err_hz"] / 1e3, marker="x" if h["collision"] else ".",
                         color=STATUS_COLOR["FAIL"] if h["collision"] else C_ORANGE, ls="none", ms=5)
    ax2.set_ylabel("Rel. freq. error [kHz]\n(offset removed)")
    ax2.set_xlabel("Time since start of recording [s]")
    ax2.set_title(f"Step-to-step relative frequency error (grey band = +-{FREQ_TOL_HZ / 1e3:.0f} kHz)", loc="left",
                  fontsize=9)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


# ---------------------------------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Analyse & verify a resilience-test raw IQ capture (.cf32 + side-car).")
    p.add_argument("cf32", help="path to the .cf32 recording")
    p.add_argument("--out-dir", help="output directory (default pruebas_resiliencia/resultados/<stem>/)")
    p.add_argument("--nfft", type=int, default=2048, help="FFT size (default 2048)")
    p.add_argument("--dt", type=float, default=0.2, help="waterfall row duration in s (default 0.2)")
    p.add_argument("--time-offset", type=float, default=None,
                   help="seconds added to the event times (manual alignment; disables auto-alignment)")
    p.add_argument("--auto-align", action="store_true", help="force automatic alignment refinement (+-3 s)")
    p.add_argument("--test", help="override the test id (R00..R12, R09A ...)")
    p.add_argument("--fc", type=float, help="override centre frequency [Hz]")
    p.add_argument("--fs", type=float, help="override sample rate [S/s]")
    p.add_argument("--max-rows", type=int, default=2400, help="max waterfall rows (dt grows for long files)")
    p.add_argument("--workers", type=int, default=-1, help="FFT worker threads (default all cores)")
    return p


def main() -> int:
    args = build_parser().parse_args()
    path = Path(args.cf32).resolve()
    if not path.exists():
        raise SystemExit(f"file not found: {path}")
    stem = path.name[:-5] if path.name.lower().endswith(".cf32") else path.stem
    meta, grc, notes = load_meta(path)
    from_name = parse_name(stem)
    test = (args.test or meta.get("test_id") or from_name.get("test") or "").upper()
    if test in ("", "MANUAL"):
        test = from_name.get("test", test or "CAPTURE")
    fs = float(args.fs or meta.get("sample_rate") or grc.get("sample_rate") or from_name.get("fs") or 0)
    fc = float(args.fc or meta.get("center_freq_hz") or grc.get("center_freq_hz") or from_name.get("fc") or 0)
    if fs <= 0 or fc <= 0:
        raise SystemExit("sample rate / centre frequency unknown: provide the side-car or --fs/--fc")
    gain = meta.get("gain_db", grc.get("gain_db", from_name.get("gain", "?")))
    ppm = float(meta.get("rx_ppm_correction", 0.0) or 0.0)
    out_dir = Path(args.out_dir) if args.out_dir else DEFAULT_RESULTS / stem
    out_dir.mkdir(parents=True, exist_ok=True)
    size = path.stat().st_size
    n_total = size // 8
    duration = n_total / fs
    nfft = int(args.nfft)
    df = fs / nfft
    to_abs = lambda off: (fc + np.asarray(off, dtype=np.float64)) * (1.0 + ppm * 1e-6)  # noqa: E731

    print(f"# {path.name}\n# test {test} | fc {fc / 1e6:.4f} MHz | fs {fs / 1e6:.4f} MS/s | gain {gain} dB | "
          f"{n_total:,} samples = {duration:.2f} s ({size / 1e9:.2f} GB)")
    for n in notes:
        print(f"# NOTE: {n}")

    # --- row geometry ---
    frames_per_row = max(1, int(round(args.dt * fs / nfft)))
    max_rows = max(50, min(args.max_rows, int(MAX_ROW_BYTES / (12 * nfft))))
    while n_total // (frames_per_row * nfft) > max_rows:
        frames_per_row = int(math.ceil(frames_per_row * 1.25))
    win = signal.windows.hann(nfft, sym=False).astype(np.float32)
    enbw_bins = nfft * float(np.sum(win.astype(np.float64) ** 2)) / float(np.sum(win)) ** 2
    t_t0 = time.perf_counter()
    p_noise = probe_noise_frame_power(path, n_total, nfft, win)
    gate_thr = p_noise * 10 ** (GATE_DB / 10)
    print(f"# streaming pass: nfft {nfft}, {frames_per_row} frames/row, row {frames_per_row * nfft / fs * 1e3:.1f} ms")
    rows = stream_pass(path, n_total, nfft, frames_per_row, gate_thr, args.workers)
    rows.dt = rows.L / fs
    print(f"# pass done in {time.perf_counter() - t_t0:.1f} s: {rows.n} rows")

    f = np.fft.fftshift(np.fft.fftfreq(nfft, 1 / fs))
    dc_mask = np.abs(f) < max(2.5 * df, 3e3)
    prof = noise_profile(rows.mean, df)
    rows_db = db(notch_rows(rows.maxhold, dc_mask))
    analysed_dur = rows.n * rows.dt

    # --- time alignment ---
    events = [e for e in (meta.get("events") or []) if isinstance(e, dict) and "step" in e]
    hops_raw = [h for h in (meta.get("hops") or []) if isinstance(h, dict) and "f_khz" in h]
    ev_t, method, absolute = event_base_times(meta, grc, events)
    hop_t, _, _ = event_base_times(meta, grc, hops_raw)
    offset, quality = 0.0, float("nan")
    align = method
    if events:
        if args.time_offset is not None:
            offset = float(args.time_offset)
            align = f"{method} + manual offset {offset:+.3f} s"
        elif not absolute or args.auto_align:
            bnd = sorted({t for t in ev_t})
            search = (-3.0, 3.0) if absolute else None
            offset, quality = auto_time_offset(rows_db, rows.dt, bnd, analysed_dur, search)
            align = f"{method} + auto offset {offset:+.2f} s (novelty score x{quality:.1f} vs median)"
    ev_t = [t + offset for t in ev_t]
    hop_t = [t + offset for t in hop_t]
    print(f"# time alignment: {align}")

    # --- steps ---
    if events:
        steps, end_times = build_steps(events, ev_t, analysed_dur)
    else:
        steps, end_times = [Step("ALL", 0.0, analysed_dur, 0.0, 0.0, {})], []
    t0 = rows.t0
    for st in steps:
        st.a = max(0.0, st.t_start + GUARD_START_S)
        st.b = min(analysed_dur, st.t_end - GUARD_END_S)
        idx = np.flatnonzero((t0 >= st.a - 1e-9) & (t0 + rows.dt <= st.b + 1e-9))
        if idx.size == 0 and st.b > st.a:
            c = t0 + rows.dt / 2
            idx = np.flatnonzero((c >= st.a) & (c <= st.b))
        st.idx = idx
        if idx.size:
            st.spec = step_spectrum(rows, idx, prof, dc_mask)

    # --- per-step metrics ---
    for st in steps:
        if st.spec is None:
            st.metrics = {"no_data": True}
            continue
        exps = step_expectations(st, fc, ppm, include_hop=True)
        span = None
        if exps and not any(e.hop for e in exps):
            ext = [max(1.5 * e.bw, 150e3) + 50e3 for e in exps]
            span = (min(e.f_off - x for e, x in zip(exps, ext)), max(e.f_off + x for e, x in zip(exps, ext)))
        st.metrics = spectrum_metrics(f, st.spec, enbw_bins, to_abs, span)
        st.metrics["carson_hz"] = max((e.bw for e in exps), default=float("nan"))
        st.metrics["window_s"] = [st.a, st.b]
        st.metrics["n_rows"] = int(st.idx.size)

    # --- per-transmitter frequency tracking (2 passes: per-board offset, then relative error) ---
    recs = []
    for si, st in enumerate(steps):
        if st.spec is None:
            continue
        exps = step_expectations(st, fc, ppm)
        for e in exps:
            ov = "clear"
            for o in exps:
                if o is e:
                    continue
                d = abs(o.f_abs - e.f_abs)
                if d < 1e3:
                    ov = "cochannel" if ov == "clear" else ov
                elif d < e.half + o.half + 20e3:
                    ov = "partial"
            r1 = measure_tx(f, st.spec, e, e.f_off, e.half + 40e3, df) if e.mode != "skip" else {"detected": False}
            recs.append({"si": si, "e": e, "ov": ov, "r1": r1})
    offsets: dict[str, float] = {}
    for b in sorted({r["e"].board for r in recs}):
        def errs(cond):
            return [float(to_abs(r["r1"]["f_off"])) - r["e"].f_abs for r in recs
                    if r["e"].board == b and r["r1"].get("detected") and cond(r)]
        e_list = errs(lambda r: r["ov"] == "clear") or errs(lambda r: r["ov"] != "partial") or errs(lambda r: True)
        offsets[b] = float(np.median(e_list)) if e_list else 0.0
    for r in recs:
        e, st = r["e"], steps[r["si"]]
        off_b = offsets.get(e.board, 0.0)
        r2 = measure_tx(f, st.spec, e, e.f_off + off_b, e.half + 10e3, df) if e.mode != "skip" else {"detected": False}
        res = r2 if r2.get("detected") else r["r1"]
        d = {"expected_mhz": e.f_abs / 1e6, "overlap": r["ov"], "estimator": e.mode, "detected": bool(res.get("detected")),
             "snr_local_db": res.get("snr_local_db"), "measured_mhz": None, "err_hz": None, "rel_err_hz": None}
        if res.get("detected") and "f_off" in res:
            fm = float(to_abs(res["f_off"]))
            d.update({"measured_mhz": fm / 1e6, "err_hz": fm - e.f_abs, "rel_err_hz": fm - e.f_abs - off_b,
                      "estimator": res.get("estimator", e.mode)})
            if "tone_sep_hz" in res:
                d["tone_sep_hz"] = res["tone_sep_hz"]
        st.metrics.setdefault("tx", {})[e.board] = d

    # --- step blind peaks (R09 collision logic, R00 tones) ---
    for st in steps:
        if st.spec is None:
            continue
        exps = step_expectations(st, fc, ppm)
        bw = max((e.bw for e in exps), default=100e3) or 20e3
        bp = blind_peaks(f, st.spec["gated"], st.spec["noise"], df, smooth_hz=max(10e3, 0.5 * bw),
                         min_sep_hz=max(30e3, 0.8 * bw))
        st.metrics["blind_peaks_mhz"] = [float(to_abs(p)) / 1e6 for p, _ in bp]
        st.metrics["blind_peaks_excess_db"] = [x for _, x in bp]
        fr = [e.f_abs for e in exps]
        st.metrics["collision_expected"] = bool(len(fr) >= 2 and max(fr) - min(fr) < 1e3 and test.startswith("R09"))

    # --- hops ---
    hop_res = None
    if hops_raw:
        hops = [{"t": t, "f_abs": float(h["f_khz"]) * 1e3, "board": str(h.get("board") or h.get("id") or "?")}
                for t, h in zip(hop_t, hops_raw)]
        print(f"# verifying {len(hops)} hops ...")
        hop_res = verify_hops(path, n_total, fs, fc, ppm, nfft, hops, steps, df, dc_mask, to_abs)

    # ------------------------------------------------------------------------------------------------
    # Checks
    # ------------------------------------------------------------------------------------------------
    checks: list[dict] = []

    def add(cid, name, status, value=None, detail=""):
        checks.append({"id": cid, "check": name, "status": status, "value": value, "detail": detail})

    # Integrity
    exp_n = None
    if isinstance(grc.get("target_duration_s"), (int, float)):
        exp_n = int(round(float(grc["target_duration_s"]) * fs))
    elif isinstance(grc.get("samples_captured"), (int, float)):
        exp_n = int(grc["samples_captured"])
    if exp_n:
        dev = abs(n_total - exp_n) / exp_n
        add("integrity.samples", "Sample count vs expected duration", "PASS" if dev <= 1e-3 else "WARN",
            n_total, f"{n_total:,} samples vs {exp_n:,} expected ({100 * dev:.3f} % deviation)")
    else:
        add("integrity.samples", "Sample count vs expected duration", "INFO", n_total,
            f"{n_total:,} samples = {duration:.2f} s (no recorder target duration in the side-car)")
    if size % 8:
        add("integrity.size", "File size multiple of 8 bytes", "WARN", size, f"{size % 8} trailing bytes (truncated write)")
    test_dur = meta.get("test_duration_s")
    if isinstance(test_dur, (int, float)) and test_dur > 0 and duration < test_dur:
        add("integrity.duration", "Capture covers the test duration", "WARN", duration,
            f"capture {duration:.1f} s < test {test_dur} s")
    if end_times and min(end_times) > duration + 0.5:
        add("integrity.end", "Test END inside the capture", "WARN", min(end_times),
            f"END at {min(end_times):.1f} s but the capture ends at {duration:.1f} s")
    n_zero, max_run, n_nonfin = int(rows.zeros.sum()), int(rows.zrun.max(initial=0)), int(rows.nonfinite.sum())
    drop_rows = int(np.count_nonzero(rows.zrun >= 32))
    if n_nonfin:
        st_d = "FAIL"
    elif max_run >= int(1e-3 * fs):
        st_d = "FAIL"
    elif drop_rows:
        st_d = "WARN"
    else:
        st_d = "PASS"
    add("integrity.dropouts", "No zero-filled dropouts / non-finite samples", st_d, max_run,
        f"{n_zero} exact-zero samples, longest zero run {max_run} samples ({max_run / fs * 1e3:.2f} ms), "
        f"{drop_rows} rows with runs >= 32, {n_nonfin} non-finite floats")

    # Alignment
    if events:
        st_a = "PASS" if absolute else ("INFO" if args.time_offset is not None else
                                         ("PASS" if quality >= 1.5 else "WARN"))
        add("timing.alignment", "Event-to-IQ time alignment", st_a, offset, align)
    else:
        add("timing.alignment", "Event-to-IQ time alignment", "N/A", None, "no EVT events: whole capture analysed as one segment")

    # Clipping
    clip_all = float(rows.clip.sum()) / max(1, rows.n * rows.L)
    add("adc.clipping", "ADC linearity (overall clipping ratio)", clip_status(clip_all), clip_all,
        f"{clip_all:.3e} of samples with |I| or |Q| > {CLIP_LEVEL}")
    for st in steps:
        if st.spec is not None:
            add(f"adc.clipping.S{st.label}", f"ADC clipping step S{st.label}", st.metrics["clip_status"],
                st.metrics["clip_ratio"], f"{st.metrics['clip_ratio']:.3e}")

    # Frequency accuracy (allow +-6 % of Fdev for ultra-wideband FSK >= 250 kHz due to tuner tilt)
    rel = []
    for st in steps:
        exps_by_b = {e.board: e for e in step_expectations(st, fc, ppm)}
        for b, d in (st.metrics.get("tx") or {}).items():
            if d.get("rel_err_hz") is not None and d["overlap"] != "partial":
                fd = exps_by_b[b].fd if b in exps_by_b else 0.0
                tol = max(FREQ_TOL_HZ, 0.06 * fd)
                rel.append((st.label, b, d["rel_err_hz"], tol))
    if rel:
        worst_rel = max(rel, key=lambda z: abs(z[2]))
        ok = all(abs(z[2]) <= z[3] for z in rel)
        add("freq.relative", f"Step-to-step relative frequency accuracy (+-{FREQ_TOL_HZ / 1e3:.0f} kHz; wideband scaled)",
            "PASS" if ok else "FAIL", worst_rel[2],
            f"{len(rel)} measurements, worst {worst_rel[2] / 1e3:+.2f} kHz (S{worst_rel[0]} TX-{worst_rel[1]}, tol +-{worst_rel[3] / 1e3:.0f} kHz)")
    else:
        add("freq.relative", "Step-to-step relative frequency accuracy", "N/A", None, "no measurable static transmitter")
    for b, o in offsets.items():
        add(f"freq.offset.{b}", f"Combined crystal + RTL-SDR offset TX-{b}", "INFO", o,
            f"{o / 1e3:+.2f} kHz = {o / F_COLLIDE_HZ * 1e6:+.1f} ppm at 433.92 MHz (constant across steps expected)")

    tsteps = [s for s in steps if s.spec is not None]

    def first_tx(st):
        return next(iter(st.metrics.get("tx", {}).values()), {})

    # Test-specific physics
    if test.startswith("R00"):
        for st in tsteps:
            for e in step_expectations(st, fc, ppm):
                d = st.metrics.get("tx", {}).get(e.board, {})
                if e.mode == "peak":
                    snr = st.metrics["snr_db"]
                    add(f"R00.cw.S{st.label}", "R00 CW visible > 25 dB over noise", "PASS" if snr > 25 else
                        ("WARN" if snr > DETECT_SNR_DB else "FAIL"), snr, f"SNR {snr:.1f} dB")
                elif e.mode == "tones":
                    sep = d.get("tone_sep_hz")
                    okt = sep is not None and abs(sep - 2 * e.fd) <= FREQ_TOL_HZ
                    add(f"R00.tones.S{st.label}", f"R00 FSK tones at +-{e.fd / 1e3:.0f} kHz", "PASS" if okt else "FAIL",
                        sep, f"tone separation {sep / 1e3:.1f} kHz (expected {2 * e.fd / 1e3:.0f})" if sep else
                        "two tones not resolved")

    if test.startswith("R01"):
        obw = [(s.label, s.metrics.get("obw99_hz", float("nan")), s.metrics.get("carson_hz", float("nan"))) for s in tsteps]
        vals = [o for _, o, _ in obw]
        inc = all(finite(v) for v in vals) and all(b > a for a, b in zip(vals, vals[1:]))
        add("R01.obw_increasing", "R01 OBW 99 % increases along the Carson staircase", "PASS" if inc else "FAIL",
            [v for v in vals], " -> ".join(f"S{l}:{o / 1e3:.0f}k" if finite(o) else f"S{l}:n/a" for l, o, _ in obw))
        if tsteps:
            last = max(tsteps, key=lambda s: s.metrics.get("carson_hz", 0) if finite(s.metrics.get("carson_hz")) else 0)
            o6 = last.metrics.get("obw99_hz", float("nan"))
            add("R01.obw_max", "R01 widest step (300k/300k) OBW 99 % > 500 kHz",
                "PASS" if finite(o6) and o6 > 500e3 else "FAIL", o6,
                f"S{last.label}: OBW {o6 / 1e3:.0f} kHz vs Carson {last.metrics.get('carson_hz', float('nan')) / 1e3:.0f} kHz"
                if finite(o6) else "not detected")
        for s in tsteps:
            o, c = s.metrics.get("obw99_hz"), s.metrics.get("carson_hz")
            if finite(o) and finite(c) and c > 0:
                s.metrics["obw_over_carson"] = o / c

    if test.startswith("R02"):
        acp = {}
        for s in tsteps:
            p = first_tx(s)
            prm = next(iter(s.tx.values()), {})
            if str(prm.get("action")) != "pkt" or str(prm.get("mod", "fsk")).lower() != "fsk":
                continue
            sh = int(num(prm, "sh", 0) or 0)
            e = tx_expectation("A", prm, fc, ppm)
            if e is None:
                continue
            c =(p.get("measured_mhz") * 1e6 / (1 + ppm * 1e-6) - fc) if p.get("measured_mhz") else e.f_off + \
                offsets.get(next(iter(s.tx)), 0.0)
            ns, noise = s.spec["ns"], s.spec["noise"]
            main = np.abs(f - c) <= e.bw / 2
            res = {}
            for off in (100e3, 200e3):
                adj = (np.abs(np.abs(f - c) - off) <= 25e3)
                sig, nz = float(ns[adj].sum()), float(noise[adj].sum())
                limited = sig < 0.1 * nz
                val = 10 * math.log10(max(sig, 0.05 * nz, 1e-30) / max(float(ns[main].sum()), 1e-30))
                res[int(off / 1e3)] = (val, limited)
            s.metrics["acpr_dbc"] = {f"{k}k": v for k, (v, _) in res.items()}
            s.metrics["acpr_noise_limited"] = {f"{k}k": l for k, (_, l) in res.items()}
            acp[sh] = res[100]
        if 0 in acp and (2 in acp or 3 in acp):
            ref, ref_lim = acp[0]
            parts, oks = [], []
            for sh in (1, 2, 3):
                if sh in acp:
                    v, lim = acp[sh]
                    parts.append(f"{SH_FSK[sh]}: {v:.1f} dBc{' (<= noise)' if lim else ''}")
                    if sh in (2, 3):
                        oks.append(v <= ref - 3.0 or (lim and not ref_lim))
            status = "N/A" if ref_lim else ("PASS" if all(oks) else "FAIL")
            add("R02.acpr", "R02 GFSK BT0.5/0.3 lower adjacent-channel power (+-100 kHz) than FSK sh=0", status,
                {str(k): v[0] for k, v in acp.items()},
                f"FSK: {ref:.1f} dBc{' (<= noise)' if ref_lim else ''}; " + "; ".join(parts))
        else:
            add("R02.acpr", "R02 adjacent-channel power comparison", "N/A", None, "FSK/GFSK steps not found")

    if test.startswith("R05"):
        pw = [(s.label, s.metrics.get("burst_power_dbfs", float("nan")), num(next(iter(s.tx.values()), {}), "p"))
              for s in tsteps]
        vals = [v for _, v, _ in pw]
        mono = all(finite(v) for v in vals) and all(b - a > 0.3 for a, b in zip(vals, vals[1:]))
        det = " -> ".join(f"S{l}({p:+.0f}dBm):{v:.1f}" if finite(v) and p is not None else f"S{l}:n/a" for l, v, p in pw)
        xs = np.array([p for _, v, p in pw if finite(v) and p is not None], dtype=float)
        ys = np.array([v for _, v, p in pw if finite(v) and p is not None], dtype=float)
        if xs.size >= 2 and np.ptp(xs) > 0:
            slope = float(np.polyfit(xs, ys, 1)[0])
            det += f" | slope {slope:.2f} dB/dB (ideal 1.00)"
        add("R05.monotonic", "R05 received burst power increases monotonically", "PASS" if mono else "FAIL",
            vals, det)
        sat = [s.label for s in tsteps if s.metrics["clip_status"] != "PASS"]
        if sat:
            add("R05.saturation", "R05 SDR saturation threshold", "INFO", sat, f"clipping starts at step(s) {sat}")

    if test.startswith("R06") and not test.startswith("R06F"):
        fm = [(s.label, first_tx(s).get("measured_mhz")) for s in tsteps]
        good = [x for _, x in fm if x is not None]
        diffs = np.diff(good) * 1e6 if len(good) >= 2 else np.array([])
        ok = len(good) == 9 and diffs.size == 8 and np.all(np.abs(diffs - 180e3) <= FREQ_TOL_HZ)
        add("R06.comb", "R06 nine distinct channels spaced 180 kHz", "PASS" if ok else "FAIL", len(good),
            f"{len(good)} channels detected; spacings " + ", ".join(f"{d / 1e3:.1f}" for d in diffs) + " kHz")
        lv = [s.metrics.get("burst_power_dbfs") for s in tsteps if finite(s.metrics.get("burst_power_dbfs"))]
        if lv:
            add("R06.flatness", "R06 antenna + SDR response across the band", "INFO", float(np.ptp(lv)),
                f"burst power spread {np.ptp(lv):.1f} dB across the comb")

    if test.startswith("R08"):
        for s in tsteps:
            exps = step_expectations(s, fc, ppm)
            if len(exps) != 2:
                continue
            if abs(exps[0].f_abs - exps[1].f_abs) < 1e3:
                beat = crystal_beat(path, fs, fc, ppm, s, exps[0].f_off + np.mean(list(offsets.values()) or [0.0]))
                add(f"R08.beat.S{s.label}", "R08 crystal difference between boards (CW beat)", "INFO", beat,
                    f"delta f = {beat:.1f} Hz = {beat / exps[0].f_abs * 1e6:.2f} ppm" if beat else "beat not resolved")
            else:
                tx = s.metrics.get("tx", {})
                fa, fb = (tx.get(e.board, {}).get("measured_mhz") for e in exps)
                if fa and fb:
                    car = float(np.max(s.spec["g_db"]))
                    txt = []
                    for fim in (2 * fa - fb, 2 * fb - fa):
                        off = fim * 1e6 / (1 + ppm * 1e-6) - fc
                        m = np.abs(f - off) <= 3e3
                        if m.any():
                            lvl = float(np.max(s.spec["g_db"][m]))
                            nf = float(np.median(s.spec["noise_db"][m]))
                            txt.append(f"{fim:.4f} MHz: {lvl - car:.1f} dBc" + (" (<= noise)" if lvl < nf + 6 else ""))
                    add(f"R08.im3.S{s.label}", "R08 IM3 products 2fA-fB / 2fB-fA", "INFO", None, "; ".join(txt))

    if test.startswith("R09A") or test.startswith("R09B"):
        for b in sorted(offsets):
            pts = [(i, s.metrics["tx"][b]["measured_mhz"] * 1e6, s.metrics["tx"][b]["expected_mhz"] * 1e6)
                   for i, s in enumerate(tsteps) if b in s.metrics.get("tx", {})
                   and s.metrics["tx"][b].get("measured_mhz") and s.metrics["tx"][b]["overlap"] != "partial"]
            if len(pts) >= 3:
                xi = np.array([p[0] for p in pts], float)
                sm = float(np.polyfit(xi, [p[1] for p in pts], 1)[0])
                se = float(np.polyfit(xi, [p[2] for p in pts], 1)[0])
                okb = abs(sm - se) <= 10e3
                kind = "constant" if abs(se) < 1e3 else ("upward" if se > 0 else "downward")
                add(f"{test[:4]}.slope.{b}", f"{test[:4]} TX-{b} sweeps {kind} ({se / 1e3:+.0f} kHz/step)",
                    "PASS" if okb else "FAIL", sm, f"measured {sm / 1e3:+.1f} kHz/step vs expected {se / 1e3:+.0f} "
                    f"({len(pts)} non-overlapped steps)")
            else:
                add(f"{test[:4]}.slope.{b}", f"{test[:4]} TX-{b} trajectory", "N/A", None, "too few clear steps")
        coll = [s for s in tsteps if s.metrics.get("collision_expected")]
        off_mean = float(np.mean(list(offsets.values()))) if offsets else 0.0
        for s in coll:
            bp = s.metrics.get("blind_peaks_mhz", [])
            exc = s.metrics.get("blind_peaks_excess_db", [])
            single = len(bp) == 1 or (len(bp) >= 2 and exc[0] - exc[1] > 10)
            # For wideband FSK (e.g. 55k, Fdev=50 kHz) a blind peak sits on one of the +-Fdev lobes,
            # while the tracked FSK centroid sits right at 433.92 MHz + offset.
            fdev_max = max((e.fd for e in step_expectations(s, fc, ppm)), default=0.0)
            tx_m = [d["measured_mhz"] * 1e6 for d in (s.metrics.get("tx") or {}).values() if d.get("measured_mhz") is not None]
            center_hz = float(np.mean(tx_m)) if tx_m else (bp[0] * 1e6 if bp else float("nan"))
            near = bool(bp) and abs(bp[0] * 1e6 - (F_COLLIDE_HZ + off_mean)) <= fdev_max + 25e3 and \
                abs(center_hz - (F_COLLIDE_HZ + off_mean)) <= 25e3
            add(f"{test[:4]}.collision.S{s.label}", f"{test[:4]} collision on a single channel at S{s.label}",
                "PASS" if single and near else "FAIL", bp,
                f"centroid {center_hz / 1e6:.4f} MHz, blind peak {', '.join(f'{x:.4f}' for x in bp) or 'none'} MHz; "
                f"expected ~{(F_COLLIDE_HZ + off_mean) / 1e6:.4f} MHz (433.92 + offset {off_mean / 1e3:+.1f} kHz)")
        if not coll:
            add(f"{test[:4]}.collision", f"{test[:4]} collision step", "FAIL", None, "no step with both TX on the same channel")
        sep_steps = []
        for s in tsteps:
            fr = [e.f_abs for e in step_expectations(s, fc, ppm)]
            if len(fr) == 2 and abs(fr[0] - fr[1]) >= 400e3:
                sep_steps.append(len(s.metrics.get("blind_peaks_mhz", [])) >= 2)
        if sep_steps:
            frac = sum(sep_steps) / len(sep_steps)
            add(f"{test[:4]}.resolved", f"{test[:4]} two signals resolved when >= 400 kHz apart",
                "PASS" if frac >= 0.8 else "WARN", frac, f"{sum(sep_steps)}/{len(sep_steps)} steps with 2 blind peaks")

    if hop_res:
        hr = hop_res["hit_rate"]
        add("hops.tracking", f"Hop tracking (detected within +-{FREQ_TOL_HZ / 1e3:.0f} kHz, non-collision hops)",
            "N/A" if not finite(hr) else ("PASS" if hr >= 0.9 else "WARN" if hr >= 0.6 else "FAIL"), hr,
            f"{hop_res['n_in_capture']} hops in capture, hit rate {100 * hr:.1f} %" if finite(hr) else "no hops in capture")
        if hop_res["n_in_capture"]:
            cf = hop_res["n_collision"] / hop_res["n_in_capture"]
            add("hops.collisions", "Hops colliding with the static transmitter", "INFO", cf,
                f"{hop_res['n_collision']}/{hop_res['n_in_capture']} = {100 * cf:.1f} % (R09C design: 1/8 = 12.5 %)")

    overall = worst(c["status"] for c in checks)

    # ------------------------------------------------------------------------------------------------
    # Figures
    # ------------------------------------------------------------------------------------------------
    info = {"fc": fc, "fs": fs, "gain": gain, "duration": duration, "clip_ratio": clip_all, "align": align.split(" (")[0],
            "rbw_hz": enbw_bins * df}
    figs = {}
    p1 = out_dir / f"{test}_waterfall.png"
    fig_waterfall(p1, test, rows, to_abs(f) / 1e6, steps, end_times, info)
    figs["waterfall"] = p1.name
    p2 = out_dir / f"{test}_psd_tramos.png"
    fig_psd(p2, test, steps, f, to_abs)
    figs["psd"] = p2.name
    if test.startswith("R01"):
        p3 = out_dir / f"{test}_verificacion_carson.png"
        fig_carson(p3, test, steps)
    elif test.startswith("R09"):
        p3 = out_dir / f"{test}_verificacion_trayectoria.png"
        hop_off = hop_res["offsets_hz"] if hop_res else {}
        fig_trajectory(p3, test, steps, rows, f, df, dc_mask, to_abs, hop_res, {**hop_off, **offsets})
    else:
        p3 = out_dir / f"{test}_verificacion_resumen.png"
        fig_summary(p3, test, steps)
    figs["verification"] = p3.name

    # ------------------------------------------------------------------------------------------------
    # Reports
    # ------------------------------------------------------------------------------------------------
    step_out = []
    for st in steps:
        d = {"step": st.label, "t_start_s": st.t_start, "t_end_s": st.t_end, "window_s": [st.a, st.b],
             "config": st.desc(test), "tx_params": st.tx}
        d.update({k: v for k, v in st.metrics.items()})
        step_out.append(d)
    summary = {
        "file": str(path), "test_id": test, "overall": overall, "center_freq_hz": fc, "sample_rate": fs,
        "gain_db": gain, "rx_ppm_correction": ppm, "n_samples": n_total, "duration_s": duration,
        "file_size_bytes": size, "nfft": nfft, "row_dt_s": rows.dt, "frames_per_row": rows.frames,
        "rbw_hz": enbw_bins * df, "clipping_ratio": clip_all, "time_alignment": {"method": method, "offset_s": offset,
                                                                                  "description": align},
        "freq_offsets_hz": offsets, "notes": notes, "checks": checks, "steps": step_out,
        "hops": {k: v for k, v in hop_res.items()} if hop_res else None, "figures": figs,
        "analysis_wall_s": time.perf_counter() - t_t0,
    }
    (out_dir / f"{test}_resumen.json").write_text(json.dumps(clean_json(summary), indent=2, allow_nan=False),
                                                   encoding="utf-8")
    write_markdown(out_dir / f"{test}_informe.md", summary, steps, test, hop_res)
    print_console(summary, steps, test)
    print(f"# outputs in {out_dir}")
    return 1 if overall == "FAIL" else 0


def crystal_beat(path: Path, fs: float, fc: float, ppm: float, st: Step, center_off: float) -> float | None:
    """Two CW carriers on the same nominal channel: high-resolution FFT of 1 s -> frequency difference [Hz]."""
    t_mid = 0.5 * (st.a + st.b)
    n = int(min(1.0, st.b - st.a) * fs)
    if n < 4096:
        return None
    with open(path, "rb") as fh:
        x = np.nan_to_num(read_iq(fh, int((t_mid - n / fs / 2) * fs), n))
    if len(x) < 4096:
        return None
    X = np.fft.fftshift(np.fft.fft(x * signal.windows.hann(len(x), sym=False).astype(np.float32)))
    fr = np.fft.fftshift(np.fft.fftfreq(len(x), 1 / fs))
    m = np.flatnonzero(np.abs(fr - center_off) <= 30e3)
    y = db(np.abs(X[m]) ** 2)
    del X
    pk, _ = signal.find_peaks(y, distance=max(1, int(20 / (fs / len(x)))))
    if pk.size < 2:
        return None
    top = pk[np.argsort(y[pk])[::-1][:2]]
    if y[top[0]] - y[top[1]] > 30:
        return None
    return float(abs(fr[m[top[0]]] - fr[m[top[1]]]))


def _fmt(v, f="{:.1f}", scale=1.0):
    return f.format(v / scale) if finite(v) else "n/a"


def print_console(summary: dict, steps: list[Step], test: str) -> None:
    print()
    print(f"{'step':>5} {'window [s]':>13} {'peak MHz':>10} {'peak dBFS':>9} {'SNR':>6} {'OBW99 k':>8} "
          f"{'-20dB k':>8} {'clip':>9} {'duty':>5}  config")
    for st in steps:
        m = st.metrics
        if m.get("no_data"):
            print(f"{'S' + st.label:>5}  (no data in capture)  {st.desc(test)}")
            continue
        print(f"{'S' + st.label:>5} {st.a:6.1f}-{st.b:<6.1f} {_fmt(m.get('peak_mhz'), '{:.4f}'):>10} "
              f"{m['peak_maxhold_dbfs']:9.1f} {m['snr_db']:6.1f} {_fmt(m.get('obw99_hz'), '{:.1f}', 1e3):>8} "
              f"{_fmt(m.get('bw20_hz'), '{:.1f}', 1e3):>8} {m['clip_ratio']:9.1e} {100 * m['duty']:4.0f}%  {st.desc(test)}")
    print()
    for c in summary["checks"]:
        print(f"[{c['status']:^15}] {c['check']}: {c['detail']}")
    print(f"\n# OVERALL: {summary['overall']}")


def write_markdown(path: Path, s: dict, steps: list[Step], test: str, hop_res: dict | None) -> None:
    L = ['<div align="justify">', "", f"# Resilience capture analysis - {test}", "",
         f"- **File:** `{Path(s['file']).name}`",
         f"- **fc / fs / gain:** {s['center_freq_hz'] / 1e6:.4f} MHz / {s['sample_rate'] / 1e6:.4f} MS/s / {s['gain_db']} dB",
         f"- **Samples / duration:** {s['n_samples']:,} / {s['duration_s']:.2f} s",
         f"- **Analysis:** nfft {s['nfft']}, RBW {s['rbw_hz'] / 1e3:.2f} kHz, waterfall row {s['row_dt_s'] * 1e3:.1f} ms "
         f"(max-hold of {s['frames_per_row']} frames), step window = [start + {GUARD_START_S} s, end - {GUARD_END_S} s]",
         f"- **Time alignment:** {s['time_alignment']['description']}",
         f"- **Overall clipping ratio:** {s['clipping_ratio']:.3e} ({clip_status(s['clipping_ratio'])})",
         f"- **OVERALL VERDICT: {s['overall']}**", ""]
    for n in s["notes"]:
        L.append(f"> Note: {n}")
    L += ["", "## Checks", "", "| Check | Status | Detail |", "|---|---|---|"]
    for c in s["checks"]:
        L.append(f"| {c['check']} | **{c['status']}** | {str(c['detail']).replace('|', '/')} |")
    L += ["", "## Per-step metrics", "",
          "| Step | Window [s] | Configuration | Peak [MHz] | Peak [dBFS] | Noise [dBFS/bin] | SNR [dB] | OBW 99 % [kHz] "
          "| -20 dB BW [kHz] | Carson [kHz] | Clipping | Duty |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for st in steps:
        m = st.metrics
        if m.get("no_data"):
            L.append(f"| S{st.label} | - | {st.desc(test).replace('|', '/')} | no data |  |  |  |  |  |  |  |  |")
            continue
        L.append(f"| S{st.label} | {st.a:.1f}-{st.b:.1f} | {st.desc(test).replace('|', '/')} | {_fmt(m.get('peak_mhz'), '{:.4f}')} "
                 f"| {m['peak_maxhold_dbfs']:.1f} | {m['noise_floor_dbfs']:.1f} | {m['snr_db']:.1f} "
                 f"| {_fmt(m.get('obw99_hz'), '{:.1f}', 1e3)} | {_fmt(m.get('bw20_hz'), '{:.1f}', 1e3)}"
                 f"{' (noise-limited)' if m.get('bw20_noise_limited') else ''} | {_fmt(m.get('carson_hz'), '{:.1f}', 1e3)} "
                 f"| {m['clip_ratio']:.1e} ({m['clip_status']}) | {100 * m['duty']:.0f} % |")
    tx_rows = [(st, b, d) for st in steps for b, d in (st.metrics.get("tx") or {}).items()]
    if tx_rows:
        L += ["", "## Per-transmitter frequency tracking", "",
              "| Step | TX | Expected [MHz] | Measured [MHz] | Error [kHz] | Rel. error [kHz] | Overlap | Estimator |",
              "|---|---|---|---|---|---|---|---|"]
        for st, b, d in tx_rows:
            L.append(f"| S{st.label} | {b} | {d['expected_mhz']:.4f} | {_fmt(d.get('measured_mhz'), '{:.4f}')} "
                     f"| {_fmt(d.get('err_hz'), '{:+.2f}', 1e3)} | {_fmt(d.get('rel_err_hz'), '{:+.2f}', 1e3)} "
                     f"| {d['overlap']} | {d['estimator']} |")
    acp = [(st, st.metrics["acpr_dbc"]) for st in steps if "acpr_dbc" in st.metrics]
    if acp:
        L += ["", "## Adjacent-channel power (50 kHz bands, noise-subtracted)", "",
              "| Step | Config | ACPR +-100 kHz [dBc] | ACPR +-200 kHz [dBc] |", "|---|---|---|---|"]
        for st, a in acp:
            L.append(f"| S{st.label} | {st.desc(test)} | {a.get('100k', float('nan')):.1f} | {a.get('200k', float('nan')):.1f} |")
    if hop_res:
        L += ["", "## Hops", "", f"- Hops in capture: {hop_res['n_in_capture']} / {hop_res['n_hops']}",
              f"- Hit rate (non-collision): {_fmt(hop_res['hit_rate'] * 100 if finite(hop_res['hit_rate']) else None, '{:.1f}')} %",
              f"- Collisions with static TX: {hop_res['n_collision']}",
              "- Offsets: " + ", ".join(f"TX-{b} {o / 1e3:+.2f} kHz" for b, o in hop_res["offsets_hz"].items())]
    L += ["", "## Figures", ""]
    for k, v in s["figures"].items():
        L.append(f"### {k}\n\n![{k}]({v})\n")
    L.append("</div>")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
