#!/usr/bin/env python3
"""
CanSat SDR — Receptor GNU Radio en tiempo real + puente WebSocket para panel_web/sdr.html.

Características:
  - Flowgraph GNU Radio real (gr.top_block):
      * Fuentes: SoapySDR (RTL-SDR/HackRF/Pluto), gr-osmosdr, archivo IQ (.cf32/.cu8) o
        simulador FSK/GFSK en tiempo real (--source sim).
      * Rama 1: FFT Blackman-Harris (1024 pts) -> stream espectro + waterfall a ~18 fps.
      * Rama 2: freq_xlating_fir_filter_ccf (con reconfiguración dinámica lock/unlock al cambiar
        de preset) -> detector de ráfagas con suelo de ruido adaptativo -> hilo de decodificación
        FSK/GFSK (discriminador en cuadratura, fase en zona activa, seguimiento de reloj,
        correlación 0xAA 0x2D <net>, de-whitening SX1231 opcional, CRC-16 CCITT).
  - Servidor WebSocket RFC 6455 nativo en asyncio (cero dependencias pip extra).
  - Servidor HTTP integrado opcional para servir panel_web/ en http://localhost:8000.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import collections
import hashlib
import http.server
import json
import math
import queue
import signal
import socketserver
import struct
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sx1231_sw as sx  # noqa: E402
from scipy import signal as sp_signal

try:
    from gnuradio import blocks, fft, filter as gr_filter, gr
    from gnuradio.fft import window as gr_window
    from gnuradio.filter import firdes
    HAS_GNURADIO = True
except ImportError as exc:
    HAS_GNURADIO = False
    GR_IMPORT_ERR = exc

try:
    from gnuradio import soapy as gr_soapy
except ImportError:
    gr_soapy = None

try:
    import osmosdr
except ImportError:
    osmosdr = None


# ---------------------------------------------------------------------------
# Protocolo RFM69HW / LowPowerLab / SX1231H (idéntico a pruebas_resiliencia/analisis/cansat_rf.py)
# ---------------------------------------------------------------------------
PREAMBLE_BYTE = 0xAA
SYNC1 = 0x2D
FXOSC_HZ = 32_000_000.0

PRESETS: dict[str, dict[str, Any]] = {
    "1k2":  {"br": 1200,   "fdev": 50000,  "bt": None},
    "4k8":  {"br": 4800,   "fdev": 5000,   "bt": 0.5},
    "55k":  {"br": 55555,  "fdev": 50000,  "bt": None},
    "100k": {"br": 100000, "fdev": 100000, "bt": None},
    "150k": {"br": 150000, "fdev": 150000, "bt": None},
    "250k": {"br": 250000, "fdev": 250000, "bt": None},
    "300k": {"br": 300000, "fdev": 300000, "bt": None},
}

CRC_VARIANTS = {
    "sx1231":      (0x1D0F, 0xFFFF),
    "genibus":     (0xFFFF, 0xFFFF),
    "ccitt-false": (0xFFFF, 0x0000),
    "xmodem":      (0x0000, 0x0000),
}


def quantize_sx1231_bitrate(br: float) -> float:
    """Bitrate exacto producido por el registro RegBitrate = round(32 MHz / br) del SX1231H."""
    reg = max(1, int(round(FXOSC_HZ / max(500.0, br))))
    return FXOSC_HZ / reg


def crc16_ccitt(data: bytes, init: int, xorout: int) -> int:
    crc = init
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if (crc & 0x8000) else (crc << 1)
            crc &= 0xFFFF
    return crc ^ xorout


def sx1231_whiten(data: bytes) -> bytes:
    """SX1231/RFM69 PN9 whitening (x^9 + x^5 + 1, init 0x1FF, LSB-first por byte)."""
    lfsr = 0x1FF
    out = bytearray(len(data))
    for i, b in enumerate(data):
        out[i] = b ^ (lfsr & 0xFF)
        for _ in range(8):
            fb = ((lfsr >> 0) ^ (lfsr >> 5)) & 1
            lfsr = (lfsr >> 1) | (fb << 8)
    return bytes(out)


def bytes_to_bits(data: bytes) -> np.ndarray:
    return np.unpackbits(np.frombuffer(bytes(data), dtype=np.uint8))


def bits_to_bytes(bits: np.ndarray) -> bytes:
    n = (len(bits) // 8) * 8
    if n == 0:
        return b""
    return np.packbits(bits[:n].astype(np.uint8)).tobytes()


def build_lpl_frame(
    payload: bytes,
    to_addr: int = 1,
    from_addr: int = 2,
    ctl: int = 0,
    network_id: int = 100,
    preamble_len: int = 3,
    whitening: bool = False,
    corrupt_crc: bool = False,
) -> bytes:
    body = bytes([len(payload) + 3, to_addr, from_addr, ctl]) + bytes(payload)
    c = crc16_ccitt(body, 0x1D0F, 0xFFFF)
    if corrupt_crc:
        c ^= 0x005A
    framed = body + bytes([c >> 8, c & 0xFF])
    if whitening:
        framed = sx1231_whiten(framed)
    return bytes([PREAMBLE_BYTE] * preamble_len + [SYNC1, network_id]) + framed


def modulate_fsk(
    bits: np.ndarray,
    fs: float,
    bitrate: float,
    fdev: float,
    f_off: float = 0.0,
    bt: float | None = None,
) -> np.ndarray:
    sps = fs / bitrate
    n = int(math.ceil(len(bits) * sps))
    t_idx = np.minimum((np.arange(n) / sps).astype(int), len(bits) - 1)
    nrz = 2.0 * bits[t_idx] - 1.0
    if bt:
        span = 3
        half = max(1, int(round(span * sps)))
        tt = np.arange(-half, half + 1) / sps
        alpha = math.sqrt(math.log(2) / 2) / bt
        g = (math.sqrt(math.pi) / alpha) * np.exp(-((math.pi * tt / alpha) ** 2))
        nrz = np.convolve(nrz, g / g.sum(), mode="same")
    phase = 2.0 * np.pi * np.cumsum(f_off + fdev * nrz) / fs
    return np.exp(1j * phase).astype(np.complex64)


def parse_cansat_telemetry(payload_ascii: str) -> dict[str, Any] | None:
    txt = payload_ascii.strip().rstrip(".")
    if not txt.startswith("CS,"):
        return None
    parts = txt.split(",")
    if len(parts) < 4:
        return None
    node_id = parts[1]
    try:
        seq = int(parts[2])
        ms = int(parts[3])
    except ValueError:
        return None

    if node_id == "S" and len(parts) >= 11:
        try:
            return {
                "kind": "mission",
                "node": node_id,
                "seq": seq,
                "ms": ms,
                "pressure_hpa": round(int(parts[4]) / 100.0, 2),
                "temp_c": round(int(parts[5]) / 100.0, 2),
                "alt_m": round(int(parts[6]) / 10.0, 1),
                "acc_g": [round(int(parts[7]) / 1000.0, 3), round(int(parts[8]) / 1000.0, 3), round(int(parts[9]) / 1000.0, 3)],
                "flags": int(parts[10]),
            }
        except ValueError:
            pass

    if len(parts) >= 7:
        try:
            return {
                "kind": "resilience",
                "node": node_id,
                "seq": seq,
                "ms": ms,
                "pwr_dbm": int(parts[4]),
                "freq_khz": int(parts[5]),
                "vcc_v": round(int(parts[6]) / 1000.0, 3),
                "tag": parts[7] if len(parts) >= 8 else "tx_node",
            }
        except ValueError:
            pass

    return {"kind": "generic", "node": node_id, "seq": seq, "ms": ms}


# ---------------------------------------------------------------------------
# Estado compartido y estadísticas protegidas por Lock
# ---------------------------------------------------------------------------
@dataclass
class ReceiverConfig:
    source: str = "soapy"
    device: str = "driver=rtlsdr"
    iq_file: str = ""
    center_freq: float = 433.92e6
    chan_offset: float = 0.0
    samp_rate: float = 1.024e6
    rf_gain: float = 15.0
    agc: bool = False
    ppm: float = 0.0
    bitrate: float = 55555.0
    fdev: float = 50000.0
    network_id: int = 100
    thresh_db: float = 10.0
    dc_free: int = 0
    demod: str = "sx1231"         # "sx1231" (réplica del chip) o "rafagas" (decodificador por ráfagas)
    mod: str = "fsk"              # "fsk" u "ook" (solo demodulador sx1231)
    rxbw_reg: int | None = None   # RegRxBw; None = el de Rfm69Lite para el perfil o el mínimo que cubre la señal
    afc: bool = True              # AfcAutoOn (el RTL-SDR añade su propio error de ppm)
    sync_tol: int = 0             # SyncTol
    ook_thresh_type: int = 1      # 0 fijo, 1 pico, 2 media
    ook_fixed_db: float = 6.0     # OokFixedThresh
    fft_size: int = 1024
    fft_fps: float = 18.0
    sim_fail_rate: float = 0.10
    lo_offset: float = 200e3  # LO del SDR por debajo del canal: aparta el pico DC del RTL-SDR


class ReceiverStats:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.rx_ok = 0
        self.rx_fail = 0
        self.rx_lost = 0
        self.last_seq_by_node: dict[str, int] = {}
        self.pkt_timestamps: list[float] = []
        self.noise_floor_db = -85.0
        self.peak_db = -85.0
        self.peak_freq_hz = 433.92e6
        self.clipping_pct = 0.0
        self.pkt_counter = 0
        self.started_at = time.time()
        self.sx_status: dict[str, Any] = {}

    def reset(self) -> None:
        with self._lock:
            self.rx_ok = 0
            self.rx_fail = 0
            self.rx_lost = 0
            self.last_seq_by_node.clear()
            self.pkt_timestamps.clear()
            self.pkt_counter = 0

    def update_rf(self, floor_db: float, peak_db: float, peak_freq_hz: float, clip_pct: float | None = None) -> None:
        with self._lock:
            self.noise_floor_db = floor_db
            self.peak_db = peak_db
            self.peak_freq_hz = peak_freq_hz
            if clip_pct is not None:
                self.clipping_pct = 0.8 * self.clipping_pct + 0.2 * clip_pct

    def record_packet(self, ok: bool, telem: dict[str, Any] | None) -> tuple[int, int]:
        now = time.time()
        lost_gap = 0
        with self._lock:
            self.pkt_counter += 1
            self.pkt_timestamps.append(now)
            if ok:
                self.rx_ok += 1
                if telem and "node" in telem and "seq" in telem:
                    nid = str(telem["node"])
                    seq = int(telem["seq"])
                    prev = self.last_seq_by_node.get(nid)
                    if prev is not None and seq > prev + 1 and (seq - prev) < 500:
                        lost_gap = seq - prev - 1
                        self.rx_lost += lost_gap
                    self.last_seq_by_node[nid] = seq
            else:
                self.rx_fail += 1
            return self.pkt_counter, lost_gap

    def to_dict(self, cfg: ReceiverConfig, active_source: str) -> dict[str, Any]:
        now = time.time()
        with self._lock:
            self.pkt_timestamps = [t for t in self.pkt_timestamps if now - t <= 5.0]
            total = self.rx_ok + self.rx_fail + self.rx_lost
            per = (100.0 * (self.rx_fail + self.rx_lost) / total) if total > 0 else 0.0
            return {
                "sx1231": dict(self.sx_status),
                "type": "stats",
                "ts": round(now, 3),
                "uptime_s": round(now - self.started_at, 1),
                "source": active_source,
                "gnuradio_version": gr.version() if HAS_GNURADIO else "none",
                "rx_ok": self.rx_ok,
                "rx_fail": self.rx_fail,
                "rx_lost": self.rx_lost,
                "per_pct": round(per, 2),
                "pkt_rate": round(len(self.pkt_timestamps) / 5.0, 2),
                "noise_floor_db": round(self.noise_floor_db, 1),
                "peak_db": round(self.peak_db, 1),
                "snr_db": round(max(0.0, self.peak_db - self.noise_floor_db), 1),
                "peak_freq_hz": round(self.peak_freq_hz, 1),
                "clipping_pct": round(self.clipping_pct, 3),
                "config": {
                    "center_freq": cfg.center_freq,
                    "chan_offset": cfg.chan_offset,
                    "samp_rate": cfg.samp_rate,
                    "rf_gain": cfg.rf_gain,
                    "agc": cfg.agc,
                    "ppm": cfg.ppm,
                    "bitrate": cfg.bitrate,
                    "fdev": cfg.fdev,
                    "network_id": cfg.network_id,
                    "thresh_db": cfg.thresh_db,
                    "dc_free": cfg.dc_free,
                    "fft_size": cfg.fft_size,
                    "demod": cfg.demod,
                    "mod": cfg.mod,
                    "afc": cfg.afc,
                    "rxbw_reg": cfg.rxbw_reg,
                    "sync_tol": cfg.sync_tol,
                    "lo_offset": cfg.lo_offset,
                    "tune_freq": cfg.center_freq + cfg.chan_offset,
                },
            }


# ---------------------------------------------------------------------------
# Decodificador FSK/GFSK (corre en hilo worker fuera del work() de GNU Radio)
# ---------------------------------------------------------------------------
class BurstDecoderWorker:
    def __init__(self, cfg: ReceiverConfig, stats: ReceiverStats, pkt_q: queue.Queue):
        self.cfg = cfg
        self.stats = stats
        self.pkt_q = pkt_q
        self.in_q: queue.Queue = queue.Queue(maxsize=48)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="CanSatBurstDecoder", daemon=True)
        self._thread.start()

    def submit(self, seg: np.ndarray, fs_chan: float, floor_lin: float) -> None:
        try:
            self.in_q.put_nowait((seg, fs_chan, floor_lin))
        except queue.Full:
            pass

    def stop(self) -> None:
        self._stop.set()
        try:
            self.in_q.put_nowait(None)
        except queue.Full:
            pass

    def _run(self) -> None:
        while not self._stop.is_set():
            item = self.in_q.get()
            if item is None:
                break
            seg, fs_chan, floor_lin = item
            try:
                self._decode_burst(seg, fs_chan, floor_lin)
            except Exception:
                pass

    def _slice_tracked(self, fi: np.ndarray, sps: float, t0: float) -> np.ndarray:
        """Muestreo de bits con seguimiento suave de fase por cruces por cero (early-late)."""
        bits: list[int] = []
        pos = t0
        n = len(fi)
        prev_val = 0.0
        while pos < n - 1:
            i = int(pos)
            frac = pos - i
            v = float(fi[i] * (1.0 - frac) + fi[i + 1] * frac)
            bits.append(1 if v > 0.0 else 0)
            # En transiciones de signo, ajustar ligeramente la fase hacia el centro del símbolo
            if bits and prev_val != 0.0 and (v > 0.0) != (prev_val > 0.0):
                mid_i = int(pos - 0.5 * sps)
                if 0 <= mid_i < n:
                    err = float(fi[mid_i])
                    sgn = 1.0 if v > 0.0 else -1.0
                    # Paso acotado para evitar saltos por ruido
                    adj = max(-0.08 * sps, min(0.08 * sps, -0.04 * sps * (err * sgn) / (abs(v) + 1e-3)))
                    pos += adj
            prev_val = v
            pos += sps
        return np.array(bits, dtype=np.uint8)

    def _decode_burst(self, seg: np.ndarray, fs_chan: float, floor_lin: float) -> None:
        br = quantize_sx1231_bitrate(max(1200.0, float(self.cfg.bitrate)))
        sps = fs_chan / br
        if sps < 3.0:
            return
        # Si sps es muy alto (p. ej. 4k8 o 1k2 sobre canal 1 MS/s), diezmar limpiamente a ~16 sps
        # sin recortar los tonos ±Fdev (+CFO): 1k2 usa Fdev 50 kHz y con d=53 el antialias los borraba.
        if sps > 32.0:
            occ_bw = float(self.cfg.fdev) + 0.5 * br + 25e3
            d_max = int(fs_chan // (2.4 * occ_bw))
            d = max(1, min(int(sps // 16.0), d_max))
            if d > 1 and len(seg) > d * 36:
                seg = sp_signal.decimate(seg, d, ftype="fir", zero_phase=True).astype(np.complex64)
                fs_chan = fs_chan / d
                sps = fs_chan / br
        if len(seg) < int(32 * sps):
            return

        p_burst = np.abs(seg) ** 2
        top_p = float(np.percentile(p_burst, 85)) + 1e-18
        rssi_dbfs = 10.0 * math.log10(top_p)
        floor_db = 10.0 * math.log10(floor_lin + 1e-18)
        snr_db = max(0.0, rssi_dbfs - floor_db)

        fi = np.angle(seg[1:] * np.conj(seg[:-1])) * (fs_chan / (2.0 * np.pi))
        k = max(1, int(sps / 2.2))
        if k > 1:
            fi = sp_signal.lfilter(np.ones(k) / k, 1.0, fi)

        # Zona activa real (excluye el pre-buffer de ruido para C3)
        active = p_burst[1:] > (top_p * 0.25)
        active_idx = np.flatnonzero(active)
        if len(active_idx) < int(24 * sps):
            return
        a0 = int(active_idx[0])
        core = fi[active_idx]

        med = float(np.median(core))
        lo_t, hi_t = core[core < med], core[core >= med]
        if len(lo_t) and len(hi_t):
            f_center = 0.5 * (float(np.median(lo_t)) + float(np.median(hi_t)))
            est_fdev = 0.5 * (float(np.median(hi_t)) - float(np.median(lo_t)))
        else:
            f_center, est_fdev = med, 0.0

        fi_c = fi - f_center

        # Fase óptima SOLO sobre los primeros 48 bits dentro de la zona activa (C3)
        win = fi_c[a0 : min(len(fi_c), a0 + int(56 * sps))]
        n_eye = min(48, int(len(win) / sps))
        best_ph, best_score = 0.0, -1.0
        for ph in np.linspace(0.0, sps, 16, endpoint=False):
            idx = (ph + sps * np.arange(n_eye)).astype(int)
            idx = idx[idx < len(win)]
            if len(idx):
                sc = float(np.mean(np.abs(win[idx])))
                if sc > best_score:
                    best_score, best_ph = sc, float(ph)

        t_start = max(0.0, a0 + best_ph - math.floor(a0 / sps) * sps)
        bits = self._slice_tracked(fi_c, sps, t_start)
        if len(bits) < 48:
            return

        sync_bits = bytes_to_bits(bytes([PREAMBLE_BYTE, SYNC1, int(self.cfg.network_id) & 0xFF]))
        sync_bipolar = 2.0 * sync_bits - 1.0

        # Buscar todos los syncs no solapados (A4)
        decoded_any = False
        for pol in (1, 0):
            bb = bits if pol == 1 else (1 - bits)
            corr = np.correlate(2.0 * bb - 1.0, sync_bipolar, mode="valid")
            hits = np.flatnonzero(corr >= len(sync_bipolar) - 0.1)
            if len(hits) == 0:
                hits = np.flatnonzero(corr >= len(sync_bipolar) - 2.1)
            if len(hits) == 0:
                continue

            next_min_bit = 0
            for hit in hits:
                h_idx = int(hit)
                if h_idx < next_min_bit:
                    continue
                # Segunda pasada (A3): refinar f_center en preámbulo+sync balanceado si hubo sesgo
                s0 = max(0, int(t_start + h_idx * sps))
                s1 = min(len(fi), int(t_start + (h_idx + len(sync_bipolar)) * sps))
                bb_use = bb
                if s1 - s0 > int(12 * sps):
                    pre_fi = fi[s0:s1]
                    p_med = float(np.median(pre_fi))
                    p_lo, p_hi = pre_fi[pre_fi < p_med], pre_fi[pre_fi >= p_med]
                    if len(p_lo) and len(p_hi):
                        f_pre = 0.5 * (float(np.median(p_lo)) + float(np.median(p_hi)))
                        if est_fdev > 500 and abs(f_pre - f_center) > 0.12 * est_fdev:
                            bits2 = self._slice_tracked(fi - f_pre, sps, t_start)
                            bb_use = bits2 if pol == 1 else (1 - bits2)
                            f_center = f_pre

                start_bit = h_idx + len(sync_bipolar)
                raw_after_sync = bits_to_bytes(bb_use[start_bit:])
                consumed_bytes = self._parse_and_emit(
                    raw_after_sync, rssi_dbfs, snr_db, f_center, est_fdev
                )
                decoded_any = True
                next_min_bit = start_bit + max(32, consumed_bytes * 8)
            if decoded_any:
                return

        # Ráfaga RF válida en energía pero sin sync word (ruido / otra red / colisión)
        if len(active_idx) > int(48 * sps) and snr_db > self.cfg.thresh_db + 3.0:
            self._emit_packet(
                ok=False, reason="SYNC_NOT_FOUND", rssi_db=rssi_dbfs, snr_db=snr_db,
                freq_off_hz=f_center, est_fdev_hz=est_fdev, length=0,
                to_addr=None, from_addr=None, ctl=None, crc_variant=None,
                payload=b"", raw=bits_to_bytes(bits[:128]),
            )

    def _parse_and_emit(
        self, raw_after_sync: bytes, rssi_dbfs: float, snr_db: float, f_center: float, est_fdev: float
    ) -> int:
        if len(raw_after_sync) < 6:
            self._emit_packet(
                ok=False, reason="TRUNCATED", rssi_db=rssi_dbfs, snr_db=snr_db,
                freq_off_hz=f_center, est_fdev_hz=est_fdev, length=0,
                to_addr=None, from_addr=None, ctl=None, crc_variant=None,
                payload=b"", raw=raw_after_sync,
            )
            return len(raw_after_sync)

        candidates_raw: list[tuple[str, bytes]] = []
        if self.cfg.dc_free == 1:
            chips = np.unpackbits(np.frombuffer(raw_after_sync, dtype=np.uint8))
            first = chips[0::2][: len(chips) // 2]
            candidates_raw.append(("manchester", bits_to_bytes(first)))
            candidates_raw.append(("manchester", bits_to_bytes(1 - first)))
        if self.cfg.dc_free == 2:
            candidates_raw.append(("whitening", sx1231_whiten(raw_after_sync)))
            candidates_raw.append(("plain", raw_after_sync))
        else:
            candidates_raw.append(("plain", raw_after_sync))
            candidates_raw.append(("whitening", sx1231_whiten(raw_after_sync)))

        best_fail: dict[str, Any] | None = None
        for mode_lbl, body in candidates_raw:
            length = body[0]
            if length < 3 or length > 64:
                if best_fail is None:
                    best_fail = {"reason": f"BAD_LEN ({length})", "length": length, "body": body[:20]}
                continue
            if len(body) < 1 + length + 2:
                if best_fail is None:
                    best_fail = {"reason": f"TRUNCATED ({len(body)}/{length + 3}B)", "length": length, "body": body}
                continue

            frame = body[: 1 + length]
            crc_rx = (body[1 + length] << 8) | body[2 + length]
            # Priorizar sx1231 (estándar RFM69HW del proyecto)
            for cname, (init, xorout) in CRC_VARIANTS.items():
                if crc16_ccitt(frame, init, xorout) == crc_rx:
                    to_addr, from_addr, ctl = frame[1], frame[2], frame[3]
                    payload = frame[4 : 1 + length]
                    variant = cname if mode_lbl == "plain" else f"{cname}+{mode_lbl[:6]}"
                    self._emit_packet(
                        ok=True, reason="OK", rssi_db=rssi_dbfs, snr_db=snr_db,
                        freq_off_hz=f_center, est_fdev_hz=est_fdev, length=length,
                        to_addr=to_addr, from_addr=from_addr, ctl=ctl,
                        crc_variant=variant, payload=payload, raw=body[: 3 + length],
                    )
                    return (3 + length) * (2 if mode_lbl == "manchester" else 1)

            if best_fail is None or best_fail["reason"].startswith("BAD_LEN"):
                best_fail = {
                    "reason": "CRC_ERROR",
                    "length": length,
                    "to": body[1],
                    "from": body[2],
                    "ctl": body[3],
                    "payload": body[4 : 1 + length],
                    "body": body[: 3 + length],
                }

        bf = best_fail or {"reason": "CRC_ERROR", "length": 0, "body": raw_after_sync[:16]}
        self._emit_packet(
            ok=False, reason=bf["reason"], rssi_db=rssi_dbfs, snr_db=snr_db,
            freq_off_hz=f_center, est_fdev_hz=est_fdev, length=bf.get("length", 0),
            to_addr=bf.get("to"), from_addr=bf.get("from"), ctl=bf.get("ctl"),
            crc_variant=None, payload=bf.get("payload", b""), raw=bf.get("body", b""),
        )
        return max(6, bf.get("length", 0) + 3)

    def _emit_packet(
        self, ok: bool, reason: str, rssi_db: float, snr_db: float,
        freq_off_hz: float, est_fdev_hz: float, length: int,
        to_addr: int | None, from_addr: int | None, ctl: int | None,
        crc_variant: str | None, payload: bytes, raw: bytes, extra: dict[str, Any] | None = None,
    ) -> None:
        ascii_txt = "".join(chr(b) if 32 <= b <= 126 else "." for b in payload)
        telem = parse_cansat_telemetry(ascii_txt) if ok else None
        pkt_id, lost_gap = self.stats.record_packet(ok, telem)

        msg = {
            "type": "packet",
            "id": pkt_id,
            "ts": round(time.time(), 3),
            "ok": ok,
            "reason": reason,
            "lost_gap": lost_gap,
            "freq_hz": round(self.cfg.center_freq + self.cfg.chan_offset + freq_off_hz, 1),
            "freq_off_hz": round(freq_off_hz, 1),
            "est_fdev_hz": round(est_fdev_hz, 1),
            "rssi_db": round(rssi_db, 1),
            "snr_db": round(snr_db, 1),
            "length": length,
            "to": to_addr,
            "from": from_addr,
            "ctl": ctl,
            "crc_variant": crc_variant,
            "payload_ascii": ascii_txt,
            "payload_hex": payload.hex(" ").upper(),
            "raw_hex": raw[:40].hex(" ").upper(),
            "telemetry": telem,
            "demod": "rafagas",
        }
        if extra:
            msg.update(extra)
        try:
            self.pkt_q.put_nowait(msg)
        except queue.Full:
            pass


def make_sx_config(cfg: ReceiverConfig) -> sx.Sx1231Config:
    """Traduce la configuración del receptor a los registros del SX1231H (como Rfm69Lite)."""
    ook = cfg.mod == "ook"
    br = sx.bitrate_real(cfg.bitrate)
    reg = cfg.rxbw_reg
    if reg is None:
        name = next((k for k, v in PRESETS.items() if v["br"] == round(cfg.bitrate) and v["fdev"] == round(cfg.fdev)), None)
        reg = sx.PRESET_RXBW.get(name) if not ook else None
        if reg is None:  # mínimo RxBw que cubre señal + error de cristales y cumple BitRate < 2·RxBw (§3.4.6)
            need = max((br if ook else cfg.fdev + br / 2.0) + 20e3, br / 2.0 * 1.01)
            reg = sx.rxbw_reg_for(need, ook=ook)
    # RxBwAfc: 0x81 (250 kHz, DccFreqAfc 1 %: evita el sesgo del FEI con índice de modulación bajo, §3.4.16)
    # o el que cubra señal + error de frecuencia si es mayor
    afc_reg = 0x81
    need_afc = (br if ook else cfg.fdev + br / 2.0) + 60e3
    if need_afc > sx.rxbw_hz(afc_reg, ook):
        afc_reg = sx.rxbw_reg_for(need_afc, dcc=4, ook=ook)
    afc = bool(cfg.afc)
    # Con 3 bytes de preámbulo (tx_resiliencia) el arranque (RSSI+AGC+AFC) debe acabar dentro del preámbulo
    if afc and sx.startup_bits(sx.rxbw_hz(int(reg), ook), br, ook, True, sx.rxbw_hz(afc_reg, ook)) > 24:
        afc = False
    return sx.Sx1231Config(
        fs=cfg.samp_rate, bitrate=cfg.bitrate, fdev=cfg.fdev, ook=ook, rxbw_reg=int(reg), afc=afc,
        afcbw_reg=int(afc_reg),
        rssi_thresh_db=cfg.thresh_db, sync=bytes([0x2D, int(cfg.network_id) & 0xFF]), sync_tol=int(cfg.sync_tol),
        dc_free=int(cfg.dc_free), ook_thresh_type=int(cfg.ook_thresh_type), ook_fixed_db=float(cfg.ook_fixed_db),
    )


class Sx1231Worker:
    """Hilo que alimenta el modelo del SX1231H con bloques de IQ y publica sus tramas."""

    def __init__(self, cfg: ReceiverConfig, stats: ReceiverStats, emitter: "BurstDecoderWorker"):
        self.cfg = cfg
        self.stats = stats
        self.emitter = emitter
        self.in_q: queue.Queue = queue.Queue(maxsize=64)
        self.overflows = 0
        self._pending: sx.Sx1231Config | None = None
        self.model = sx.Sx1231Receiver(make_sx_config(cfg), self._on_packet)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="Sx1231Model", daemon=True)
        self._thread.start()

    def reconfigure(self) -> None:
        self._pending = make_sx_config(self.cfg)

    def submit(self, x: np.ndarray) -> None:
        try:
            self.in_q.put_nowait(x)
        except queue.Full:
            self.overflows += 1  # el modelo no da abasto: se pierden muestras (equivale a un overflow del SDR)

    def stop(self) -> None:
        self._stop.set()
        try:
            self.in_q.put_nowait(None)
        except queue.Full:
            pass

    def _run(self) -> None:
        last = 0.0
        while not self._stop.is_set():
            x = self.in_q.get()
            if x is None:
                break
            if self._pending is not None:
                self.model = sx.Sx1231Receiver(self._pending, self._on_packet)
                self._pending = None
            try:
                self.model.process(x)
            except Exception as exc:  # nunca tumbar el receptor por una trama rara
                print(f"[SX1231] {exc!r}", file=sys.stderr)
            now = time.monotonic()
            if now - last > 0.25:
                last = now
                self.stats.sx_status = {**self.model.status(), "overflows": self.overflows}

    def _on_packet(self, m: dict[str, Any]) -> None:
        self.emitter._emit_packet(
            ok=m["ok"], reason=m["reason"], rssi_db=m["rssi_db"], snr_db=max(0.0, m["rssi_db"] - m["floor_db"]),
            freq_off_hz=m["fei_hz"], est_fdev_hz=self.cfg.fdev, length=m["length"],
            to_addr=m["to"], from_addr=m["from"], ctl=m["ctl"], crc_variant="sx1231" if m["ok"] else None,
            payload=m["payload"], raw=m["raw"],
            extra={"demod": "sx1231", "fei_hz": round(m["fei_hz"], 1), "afc_hz": round(m["afc_hz"], 1),
                   "floor_db": round(m["floor_db"], 1), "sync_errs": m["sync_errs"]},
        )


# ---------------------------------------------------------------------------
# Bloques GNU Radio personalizados
# ---------------------------------------------------------------------------
if HAS_GNURADIO:
    class SyntheticCanSatSource(gr.sync_block):
        """Fuente GNU Radio sintética en tiempo real: emite ruido AWGN + ráfagas FSK/GFSK reales."""

        def __init__(self, cfg: ReceiverConfig):
            gr.sync_block.__init__(self, name="SyntheticCanSatSource", in_sig=None, out_sig=[np.complex64])
            self.cfg = cfg
            self.rng = np.random.default_rng()
            self.seq_s = 0
            self.seq_a = 0
            self.t0 = time.monotonic()
            self.samples_emitted = 0
            self.pending_burst = np.zeros(0, dtype=np.complex64)
            self.burst_pos = 0
            self.next_burst_sample = int(cfg.samp_rate * 0.4)
            self.force_corrupt_next = False
            self.alt_phase = 0.0
            self.tx_freq_hz = cfg.center_freq + cfg.chan_offset  # Señal fija en el canal inicial

        def _make_next_burst(self) -> np.ndarray:
            fs = self.cfg.samp_rate
            br = quantize_sx1231_bitrate(max(1200.0, float(self.cfg.bitrate)))
            fdev = max(1200.0, float(self.cfg.fdev))
            bt = 0.5 if br <= 9600 else None
            corrupt = self.force_corrupt_next or (self.rng.random() < self.cfg.sim_fail_rate)
            self.force_corrupt_next = False

            elapsed_ms = int((time.monotonic() - self.t0) * 1000)
            self.alt_phase += 0.14
            alt_m = max(0.0, 260.0 * math.sin(self.alt_phase % math.pi))
            pres_pa = int(101325 * math.exp(-alt_m / 8434.5) + self.rng.normal(0, 12))
            temp_cc = int((24.2 - 0.0065 * alt_m + self.rng.normal(0, 0.1)) * 100)
            az_mg = int(1000 + self.rng.normal(0, 45))
            ax_mg = int(self.rng.normal(0, 35))
            ay_mg = int(self.rng.normal(0, 35))

            if self.rng.random() < 0.72:
                self.seq_s += 1
                payload = f"CS,S,{self.seq_s},{elapsed_ms},{pres_pa},{temp_cc},{int(alt_m * 10)},{ax_mg},{ay_mg},{az_mg},31".encode("ascii")
                frm_addr = 2
            else:
                self.seq_a += 1
                vcc_mv = int(3240 + self.rng.normal(0, 14))
                fk = int(self.tx_freq_hz / 1000)
                payload = f"CS,A,{self.seq_a:06d},{elapsed_ms},0,{fk},{vcc_mv},gr.sim\n".encode("ascii")
                frm_addr = 3

            frame = build_lpl_frame(
                payload=payload, to_addr=1, from_addr=frm_addr, ctl=0,
                network_id=int(self.cfg.network_id), preamble_len=3,
                whitening=(self.cfg.dc_free == 2), corrupt_crc=corrupt,
            )
            bits = bytes_to_bits(frame)
            drift_hz = float(self.rng.normal(0.0, 650.0))
            f_off = (self.tx_freq_hz - self.cfg.center_freq) + drift_hz
            sig = modulate_fsk(bits, fs, br, fdev, f_off=f_off, bt=bt)
            amp = float(10 ** (self.rng.uniform(-20.0, -10.0) / 20.0))
            ramp = min(64, len(sig) // 8)
            if ramp > 1:
                env = np.ones(len(sig), dtype=np.float32)
                env[:ramp] = np.linspace(0.0, 1.0, ramp, dtype=np.float32)
                env[-ramp:] = np.linspace(1.0, 0.0, ramp, dtype=np.float32)
                sig *= env
            return (sig * amp).astype(np.complex64)

        def work(self, input_items, output_items):
            out = output_items[0]
            n = len(out)
            fs = self.cfg.samp_rate
            target_t = self.t0 + (self.samples_emitted + n) / fs
            dt = target_t - time.monotonic()
            if dt > 0.001:
                time.sleep(min(dt, 0.08))

            noise_sigma = 0.0045
            re = self.rng.normal(0.0, noise_sigma, n).astype(np.float32)
            im = self.rng.normal(0.0, noise_sigma, n).astype(np.float32)
            buf = (re + 1j * im).astype(np.complex64)

            t_vec = (self.samples_emitted + np.arange(n, dtype=np.float64)) / fs
            buf += (0.006 * np.exp(1j * 2.0 * np.pi * (-220e3) * t_vec)).astype(np.complex64)

            cur = 0
            while cur < n:
                if self.burst_pos < len(self.pending_burst):
                    rem_b = len(self.pending_burst) - self.burst_pos
                    take = min(rem_b, n - cur)
                    buf[cur : cur + take] += self.pending_burst[self.burst_pos : self.burst_pos + take]
                    self.burst_pos += take
                    cur += take
                else:
                    abs_pos = self.samples_emitted + cur
                    if abs_pos >= self.next_burst_sample:
                        self.pending_burst = self._make_next_burst()
                        self.burst_pos = 0
                        gap = int(fs * self.rng.uniform(0.45, 0.95))
                        self.next_burst_sample = abs_pos + len(self.pending_burst) + gap
                    else:
                        skip = min(n - cur, int(self.next_burst_sample - abs_pos))
                        cur += max(1, skip)

            out[:] = buf
            self.samples_emitted += n
            return n


    class SpectrumTapBlock(gr.sync_block):
        """Recibe vectores FFT y actualiza último frame PSD (sin cola bloqueante) + clipping ADC."""

        def __init__(self, cfg: ReceiverConfig, stats: ReceiverStats, latest_fft_box: list):
            self.fft_size = cfg.fft_size
            gr.sync_block.__init__(
                self,
                name="SpectrumTapBlock",
                in_sig=[(np.complex64, self.fft_size)],
                out_sig=None,
            )
            self.cfg = cfg
            self.stats = stats
            self.latest_fft_box = latest_fft_box
            self.acc = np.zeros(self.fft_size, dtype=np.float64)
            self.acc_max = np.zeros(self.fft_size, dtype=np.float64)
            self.acc_n = 0
            self.last_emit = time.monotonic()
            w = np.array(gr_window.blackmanharris(self.fft_size), dtype=np.float64)
            self.norm = float(np.sum(w) ** 2)

        def work(self, input_items, output_items):
            vecs = input_items[0]
            if len(vecs) == 0:
                return 0
            p = (np.abs(vecs) ** 2).astype(np.float64)
            self.acc += np.mean(p, axis=0)
            self.acc_max = np.maximum(self.acc_max, np.max(p, axis=0))
            self.acc_n += 1

            now = time.monotonic()
            period = 1.0 / max(2.0, self.cfg.fft_fps)
            if now - self.last_emit >= period and self.acc_n > 0:
                avg_p = 0.25 * (self.acc / self.acc_n) + 0.75 * self.acc_max
                self.acc.fill(0.0)
                self.acc_max.fill(0.0)
                self.acc_n = 0
                self.last_emit = now

                psd_db = 10.0 * np.log10(avg_p / self.norm + 1e-18)
                if len(psd_db) > 512 and len(psd_db) % 512 == 0:
                    bins_db = psd_db.reshape(512, len(psd_db) // 512).max(axis=1)
                else:
                    bins_db = psd_db

                floor_db = float(np.percentile(bins_db, 25))
                pk_idx = int(np.argmax(bins_db))
                pk_db = float(bins_db[pk_idx])
                f_start = self.cfg.center_freq - self.cfg.samp_rate / 2.0
                pk_freq = f_start + pk_idx * (self.cfg.samp_rate / len(bins_db))

                self.stats.update_rf(floor_db, pk_db, pk_freq)
                self.latest_fft_box[0] = {
                    "type": "fft",
                    "fc": self.cfg.center_freq,
                    "fs": self.cfg.samp_rate,
                    "chan_off": self.cfg.chan_offset,
                    "floor": round(floor_db, 1),
                    "peak": round(pk_db, 1),
                    "bins": [int(round(v * 10.0)) for v in bins_db],
                }
            return len(vecs)


    class BurstDetectorBlock(gr.sync_block):
        """Detector ligero de ráfagas con suelo de ruido adaptativo (percentil 15) -> delega al worker."""

        def __init__(self, cfg: ReceiverConfig, fs_chan: float, worker: BurstDecoderWorker, stats: ReceiverStats):
            gr.sync_block.__init__(self, name="BurstDetectorBlock", in_sig=[np.complex64], out_sig=None)
            self.cfg = cfg
            self.fs = fs_chan
            self.worker = worker
            self.stats = stats

            self.pwr_ring: collections.deque[float] = collections.deque(maxlen=400)
            self.floor_lin = 0.0
            self.in_burst = False
            self.burst_chunks: list[np.ndarray] = []
            self.burst_len = 0
            self.quiet_samples = 0
            self.pre_ring = np.zeros(0, dtype=np.complex64)
            self.max_burst_samples = int(fs_chan * 0.65)
            self.ring_tick = 0
            self.burst_pwr: list[float] = []

        def work(self, input_items, output_items):
            x = input_items[0]
            n = len(x)
            if n == 0:
                return 0
            if self.cfg.demod != "rafagas":
                return n

            # Estimar clipping aproximado sobre la señal canalizada
            clip = float(np.mean(np.maximum(np.abs(x.real), np.abs(x.imag)) >= 0.98)) * 100.0
            self.stats.update_rf(self.stats.noise_floor_db, self.stats.peak_db, self.stats.peak_freq_hz, clip)

            step = max(16, int(self.fs * 2.5e-4))
            thresh_lin = 10.0 ** (self.cfg.thresh_db / 10.0)
            hang_limit = max(step * 4, int(self.fs * (16.0 / max(1200.0, self.cfg.bitrate))))
            pre_keep = max(step * 3, int(self.fs * (8.0 / max(1200.0, self.cfg.bitrate))))

            pos = 0
            while pos < n:
                end = min(n, pos + step)
                seg = x[pos:end]
                p_avg = float(np.mean(np.abs(seg) ** 2)) + 1e-18

                # Suelo de ruido adaptativo (percentil 15) CONGELADO durante la ráfaga: una trama 1k2
                # (~320 ms) es más larga que la ventana (400 pasos ≈ 100 ms) y la absorbería como suelo.
                if not self.in_burst:
                    self.pwr_ring.append(p_avg)
                    self.ring_tick += 1
                    if len(self.pwr_ring) >= 12 and (self.floor_lin == 0.0 or self.ring_tick % 8 == 0):
                        self.floor_lin = float(np.percentile(self.pwr_ring, 15)) + 1e-18
                else:
                    self.burst_pwr.append(p_avg)

                if self.floor_lin == 0.0:
                    pos = end
                    continue

                if not self.in_burst:
                    if p_avg > self.floor_lin * thresh_lin:
                        self.in_burst = True
                        self.quiet_samples = 0
                        self.burst_chunks = [self.pre_ring.copy(), seg.copy()] if len(self.pre_ring) else [seg.copy()]
                        self.burst_len = sum(len(c) for c in self.burst_chunks)
                    else:
                        if len(self.pre_ring) + len(seg) <= pre_keep:
                            self.pre_ring = np.concatenate([self.pre_ring, seg])
                        else:
                            self.pre_ring = np.concatenate([self.pre_ring, seg])[-pre_keep:]
                else:
                    self.burst_chunks.append(seg.copy())
                    self.burst_len += len(seg)
                    if p_avg < self.floor_lin * (thresh_lin * 0.45):
                        self.quiet_samples += len(seg)
                    else:
                        self.quiet_samples = 0

                    if self.quiet_samples >= hang_limit or self.burst_len >= self.max_burst_samples:
                        hit_max = self.burst_len >= self.max_burst_samples
                        burst_iq = np.concatenate(self.burst_chunks)
                        self.in_burst = False
                        self.burst_chunks = []
                        self.burst_len = 0
                        self.quiet_samples = 0
                        self.pre_ring = np.zeros(0, dtype=np.complex64)
                        burst_pwr = self.burst_pwr
                        self.burst_pwr = []
                        if hit_max:
                            # Portadora continua (cw on) o interferencia: la ráfaga más larga legal (1k2,
                            # 61 B) dura ~0,47 s, así que no es una trama. Se adopta su nivel como suelo
                            # (deja de disparar) y no se envía al decodificador (no infla Fallidos/PER).
                            self.floor_lin = float(np.median(burst_pwr)) + 1e-18 if burst_pwr else self.floor_lin
                            self.pwr_ring.clear()
                            self.pwr_ring.extend([self.floor_lin] * 12)
                        else:
                            self.worker.submit(burst_iq, self.fs, self.floor_lin)
                pos = end

            return n


    class Sx1231Block(gr.sync_block):
        """Sumidero GNU Radio: entrega el IQ (ya centrado en el canal) al hilo del modelo SX1231H."""

        def __init__(self, cfg: ReceiverConfig, worker: Sx1231Worker):
            gr.sync_block.__init__(self, name="Sx1231Block", in_sig=[np.complex64], out_sig=None)
            self.cfg = cfg
            self.worker = worker

        def work(self, input_items, output_items):
            x = input_items[0]
            if self.cfg.demod == "sx1231" and len(x):
                self.worker.submit(np.array(x, dtype=np.complex64))
            return len(x)


    class CanSatSdrFlowgraph(gr.top_block):
        """Flowgraph GNU Radio completo con reconfiguración segura lock/unlock al cambiar decimación."""

        def __init__(self, cfg: ReceiverConfig, stats: ReceiverStats, latest_fft_box: list, pkt_q: queue.Queue):
            super().__init__("CanSat_SDR_Web_Receiver")
            self.cfg = cfg
            self.stats = stats
            self.latest_fft_box = latest_fft_box
            self.pkt_q = pkt_q
            self.active_source = cfg.source
            self.src = None
            self.sim_src = None
            self.soapy_src = None
            self.osmo_src = None
            self.worker = BurstDecoderWorker(cfg, stats, pkt_q)

            self._build_source()

            # Rama 1: FFT Blackman-Harris
            self.s2v = blocks.stream_to_vector(gr.sizeof_gr_complex, cfg.fft_size)
            self.fft_blk = fft.fft_vcc(cfg.fft_size, True, gr_window.blackmanharris(cfg.fft_size), True, 1)
            self.spec_tap = SpectrumTapBlock(cfg, stats, latest_fft_box)
            self.connect(self.src, self.s2v, self.fft_blk, self.spec_tap)

            # Rama 2: Canalizador + Detector de ráfagas
            self.decim, self.fs_chan, taps = self._compute_channel_filter()
            self.xlate = gr_filter.freq_xlating_fir_filter_ccf(self.decim, taps, cfg.chan_offset, cfg.samp_rate)
            self.detector = BurstDetectorBlock(cfg, self.fs_chan, self.worker, stats)
            self.connect(self.src, self.xlate, self.detector)

            # Rama 3: réplica software del receptor SX1231H (rotador -> modelo con su propio filtrado)
            self.rotator = blocks.rotator_cc(-2.0 * math.pi * cfg.chan_offset / cfg.samp_rate)
            self.sx_worker = Sx1231Worker(cfg, stats, self.worker)
            self.sx_block = Sx1231Block(cfg, self.sx_worker)
            self.connect(self.src, self.rotator, self.sx_block)

        def _compute_channel_filter(self) -> tuple[int, float, list[float]]:
            # Mantener decim fija y segura (<=1.2 MS/s) para permitir cambio de preset en caliente sin lock/unlock
            decim = max(1, int(self.cfg.samp_rate // 1.2e6)) if self.cfg.samp_rate > 1.5e6 else 1
            fs_chan = self.cfg.samp_rate / decim
            cfo_margin = 25e3
            req_bw = self.cfg.fdev + 0.5 * self.cfg.bitrate + cfo_margin
            cutoff = min(0.45 * fs_chan, max(req_bw, 18e3))
            trans = max(cutoff * 0.25, 4e3)
            taps = firdes.low_pass(1.0, self.cfg.samp_rate, cutoff, trans, gr_window.WIN_HAMMING)
            return decim, fs_chan, taps

        def _build_source(self) -> None:
            mode = self.cfg.source
            if mode == "auto":
                if gr_soapy is not None:
                    try:
                        self._init_soapy()
                        self.active_source = f"soapy ({self.cfg.device})"
                        return
                    except Exception as e:
                        print(f"[SDR] SoapySDR no disponible ({e}), probando osmosdr...", file=sys.stderr)
                if osmosdr is not None:
                    try:
                        self._init_osmo()
                        self.active_source = "osmosdr"
                        return
                    except Exception as e:
                        print(f"[SDR] osmosdr no disponible ({e}).", file=sys.stderr)
                # Nunca caer al simulador en silencio: el usuario creería ver tramas reales.
                raise RuntimeError(
                    "No se pudo abrir ningún SDR. ¿Dongle enchufado? ¿Otro programa lo usa (SDR++, gqrx, "
                    "rtl_tcp)? ¿Módulo dvb_usb_rtl28xxu cargado (lsmod | grep dvb)? Prueba: SoapySDRUtil --find. "
                    "Para practicar sin dongle: make sdr-sim"
                )

            if mode == "soapy":
                self._init_soapy()
                self.active_source = f"soapy ({self.cfg.device})"
            elif mode == "osmosdr":
                self._init_osmo()
                self.active_source = "osmosdr"
            elif mode == "file":
                self._init_file()
                self.active_source = f"file ({Path(self.cfg.iq_file).name})"
            elif mode == "sim":
                self._init_sim()
                self.active_source = "gnuradio-sim"
            else:
                raise ValueError(f"Fuente desconocida: {mode}")

        def _set_soapy_gain(self, gain_db: float) -> None:
            if self.soapy_src is None:
                return
            try:
                self.soapy_src.set_gain(0, float(gain_db))
            except Exception:
                try:
                    self.soapy_src.set_gain(0, "TUNER", float(gain_db))
                except Exception:
                    pass

        def _init_soapy(self) -> None:
            if gr_soapy is None:
                raise RuntimeError("gnuradio.soapy no está instalado")
            self.soapy_src = gr_soapy.source(self.cfg.device, "fc32", 1, "", "bufflen=262144", [""], [""])
            self.soapy_src.set_sample_rate(0, self.cfg.samp_rate)
            self.soapy_src.set_frequency(0, self.cfg.center_freq)
            self.soapy_src.set_frequency_correction(0, self.cfg.ppm)
            self.soapy_src.set_gain_mode(0, bool(self.cfg.agc))
            if not self.cfg.agc:
                self._set_soapy_gain(self.cfg.rf_gain)
            self.src = self.soapy_src

        def _init_osmo(self) -> None:
            if osmosdr is None:
                raise RuntimeError("osmosdr no está instalado")
            self.osmo_src = osmosdr.source(args="numchan=1")
            self.osmo_src.set_sample_rate(self.cfg.samp_rate)
            self.osmo_src.set_center_freq(self.cfg.center_freq, 0)
            self.osmo_src.set_freq_corr(self.cfg.ppm, 0)
            self.osmo_src.set_gain_mode(bool(self.cfg.agc), 0)
            if not self.cfg.agc:
                self.osmo_src.set_gain(self.cfg.rf_gain, 0)
            self.src = self.osmo_src

        def _init_file(self) -> None:
            p = Path(self.cfg.iq_file)
            if not p.exists():
                raise FileNotFoundError(f"No existe el archivo IQ: {p}")
            if p.suffix.lower() == ".cu8":
                fsrc = blocks.file_source(gr.sizeof_char, str(p), True)
                u2f = blocks.uchar_to_float()
                sub = blocks.add_const_ff(-127.5)
                mul = blocks.multiply_const_ff(1.0 / 127.5)
                f2c = blocks.float_to_complex(1)
                thr = blocks.throttle(gr.sizeof_gr_complex, self.cfg.samp_rate, True)
                self.connect(fsrc, u2f, sub, mul, f2c, thr)
                self.src = thr
            else:
                fsrc = blocks.file_source(gr.sizeof_gr_complex, str(p), True)
                thr = blocks.throttle(gr.sizeof_gr_complex, self.cfg.samp_rate, True)
                self.connect(fsrc, thr)
                self.src = thr

        def _init_sim(self) -> None:
            self.sim_src = SyntheticCanSatSource(self.cfg)
            self.src = self.sim_src

        def apply_runtime_config(self, updates: dict[str, Any]) -> None:
            def opt_float(key: str) -> float | None:
                v = updates.get(key)
                if v is None or isinstance(v, bool):
                    return None
                try:
                    f = float(v)
                    return f if math.isfinite(f) else None
                except (TypeError, ValueError):
                    return None

            tune = opt_float("tune_freq")
            if tune is not None and 24e6 <= tune <= 1766e6:
                if self.soapy_src is not None or self.osmo_src is not None or self.sim_src is not None:
                    updates = {**updates, "center_freq": tune - self.cfg.lo_offset, "chan_offset": self.cfg.lo_offset}
                else:  # archivo IQ: el LO es el de la captura, solo se mueve el canal
                    updates = {**updates, "chan_offset": tune - self.cfg.center_freq}

            f = opt_float("center_freq")
            if f is not None and 24e6 <= f <= 1766e6:
                self.cfg.center_freq = f
                if self.soapy_src is not None:
                    self.soapy_src.set_frequency(0, f)
                elif self.osmo_src is not None:
                    self.osmo_src.set_center_freq(f, 0)

            off = opt_float("chan_offset")
            if off is not None:
                max_off = self.cfg.samp_rate * 0.45
                self.cfg.chan_offset = max(-max_off, min(max_off, off))
                self.xlate.set_center_freq(self.cfg.chan_offset)
                self.rotator.set_phase_inc(-2.0 * math.pi * self.cfg.chan_offset / self.cfg.samp_rate)

            if isinstance(updates.get("agc"), bool):
                self.cfg.agc = updates["agc"]
                if self.soapy_src is not None:
                    self.soapy_src.set_gain_mode(0, self.cfg.agc)
                    if not self.cfg.agc:
                        self._set_soapy_gain(self.cfg.rf_gain)
                elif self.osmo_src is not None:
                    self.osmo_src.set_gain_mode(self.cfg.agc, 0)
                    if not self.cfg.agc:
                        self.osmo_src.set_gain(self.cfg.rf_gain, 0)

            g = opt_float("rf_gain")
            if g is not None:
                self.cfg.rf_gain = max(0.0, min(49.6, g))
                if not self.cfg.agc:
                    if self.soapy_src is not None:
                        self._set_soapy_gain(self.cfg.rf_gain)
                    elif self.osmo_src is not None:
                        self.osmo_src.set_gain(self.cfg.rf_gain, 0)

            ppm = opt_float("ppm")
            if ppm is not None:
                self.cfg.ppm = max(-150.0, min(150.0, ppm))
                if self.soapy_src is not None:
                    self.soapy_src.set_frequency_correction(0, self.cfg.ppm)
                elif self.osmo_src is not None:
                    self.osmo_src.set_freq_corr(self.cfg.ppm, 0)

            recompute = False
            pr_name = updates.get("preset")
            if isinstance(pr_name, str) and pr_name in PRESETS:
                pr = PRESETS[pr_name]
                self.cfg.bitrate = float(pr["br"])
                self.cfg.fdev = float(pr["fdev"])
                recompute = True

            br = opt_float("bitrate")
            if br is not None and br > 0:
                self.cfg.bitrate = max(1200.0, min(300000.0, br))
                recompute = True

            fd = opt_float("fdev")
            if fd is not None and fd > 0:
                self.cfg.fdev = max(600.0, min(300000.0, fd))
                recompute = True

            nid = opt_float("network_id")
            if nid is not None:
                self.cfg.network_id = max(0, min(255, int(nid)))

            thr = opt_float("thresh_db")
            if thr is not None:
                self.cfg.thresh_db = max(3.0, min(40.0, thr))

            dc = opt_float("dc_free")
            if dc is not None:
                self.cfg.dc_free = max(0, min(2, int(dc)))

            if isinstance(updates.get("demod"), str) and updates["demod"] in ("sx1231", "rafagas"):
                self.cfg.demod = updates["demod"]
            if isinstance(updates.get("mod"), str) and updates["mod"] in ("fsk", "ook"):
                self.cfg.mod = updates["mod"]
            if isinstance(updates.get("afc"), bool):
                self.cfg.afc = updates["afc"]
            if "rxbw_reg" in updates:
                v = updates["rxbw_reg"]
                self.cfg.rxbw_reg = None if v in (None, "", "auto") else int(str(v), 0) & 0xFF
            for key, lo, hi in (("sync_tol", 0, 7), ("ook_thresh_type", 0, 2)):
                v = opt_float(key)
                if v is not None:
                    setattr(self.cfg, key, max(lo, min(hi, int(v))))
            v = opt_float("ook_fixed_db")
            if v is not None:
                self.cfg.ook_fixed_db = max(0.0, min(40.0, v))

            if recompute:
                _, _, new_taps = self._compute_channel_filter()
                self.xlate.set_taps(new_taps)
            sx_keys = {"preset", "bitrate", "fdev", "network_id", "thresh_db", "dc_free", "demod", "mod", "afc",
                       "rxbw_reg", "sync_tol", "ook_thresh_type", "ook_fixed_db"}
            if sx_keys & set(updates):
                self.sx_worker.reconfigure()

        def shutdown(self) -> None:
            self.stop()
            self.wait()
            self.worker.stop()
            self.sx_worker.stop()


# ---------------------------------------------------------------------------
# Servidor WebSocket RFC 6455 ligero (stdlib asyncio puro, seguro y sin bloqueos)
# ---------------------------------------------------------------------------
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
WS_MAX_FRAME = 65536


def ws_encode_frame(payload: bytes, opcode: int = 0x1) -> bytes:
    n = len(payload)
    header = bytearray([0x80 | (opcode & 0x0F)])
    if n < 126:
        header.append(n)
    elif n < 65536:
        header.append(126)
        header.extend(struct.pack("!H", n))
    else:
        header.append(127)
        header.extend(struct.pack("!Q", n))
    return bytes(header) + payload


async def ws_read_frame(reader: asyncio.StreamReader) -> tuple[int, bytes] | None:
    try:
        hdr = await reader.readexactly(2)
    except (asyncio.IncompleteReadError, ConnectionError):
        return None
    opcode = hdr[0] & 0x0F
    masked = (hdr[1] & 0x80) != 0
    length = hdr[1] & 0x7F
    if length == 126:
        length = struct.unpack("!H", await reader.readexactly(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", await reader.readexactly(8))[0]
    if length > WS_MAX_FRAME:
        return (0x8, struct.pack("!H", 1009))  # Message too big
    mask = await reader.readexactly(4) if masked else b""
    data = await reader.readexactly(length) if length else b""
    if masked:
        data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
    return opcode, data


class WsClient:
    def __init__(self, writer: asyncio.StreamWriter):
        self.writer = writer
        self.queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=96)
        self.task: asyncio.Task | None = None

    def enqueue(self, raw: bytes, drop_oldest: bool = False) -> None:
        if self.queue.full():
            if drop_oldest:
                try:
                    self.queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            else:
                return
        try:
            self.queue.put_nowait(raw)
        except asyncio.QueueFull:
            pass

    async def writer_loop(self) -> None:
        try:
            while True:
                raw = await self.queue.get()
                self.writer.write(raw)
                await asyncio.wait_for(self.writer.drain(), timeout=1.0)
        except Exception:
            pass
        finally:
            try:
                self.writer.close()
            except Exception:
                pass


class WsBridge:
    def __init__(self, flowgraph: CanSatSdrFlowgraph, stats: ReceiverStats, latest_fft_box: list, pkt_q: queue.Queue):
        self.fg = flowgraph
        self.stats = stats
        self.latest_fft_box = latest_fft_box
        self.pkt_q = pkt_q
        self.clients: set[WsClient] = set()
        self.recent_packets: list[dict[str, Any]] = []

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            req = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=5.0)
        except Exception:
            writer.close()
            return

        headers: dict[str, str] = {}
        for line in req.decode("latin1", errors="ignore").split("\r\n")[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()

        ws_key = headers.get("sec-websocket-key")
        if not ws_key:
            writer.write(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n\r\n")
            await writer.drain()
            writer.close()
            return

        accept = base64.b64encode(hashlib.sha1((ws_key + WS_GUID).encode("ascii")).digest()).decode("ascii")
        resp = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
        )
        writer.write(resp.encode("ascii"))
        await writer.drain()

        client = WsClient(writer)
        client.task = asyncio.create_task(client.writer_loop())
        self.clients.add(client)
        peer = writer.get_extra_info("peername")
        print(f"[WS] Cliente conectado: {peer} (total={len(self.clients)})")

        try:
            init_stats = self.stats.to_dict(self.fg.cfg, self.fg.active_source)
            client.enqueue(ws_encode_frame(json.dumps(init_stats, separators=(",", ":")).encode("utf-8")))
            for pkt in self.recent_packets[-30:]:
                client.enqueue(ws_encode_frame(json.dumps(pkt, separators=(",", ":")).encode("utf-8")))

            while True:
                frame = await ws_read_frame(reader)
                if frame is None:
                    break
                opcode, payload = frame
                if opcode == 0x8:
                    client.enqueue(ws_encode_frame(payload[:2], opcode=0x8))
                    break
                if opcode == 0x9:
                    client.enqueue(ws_encode_frame(payload, opcode=0xA))
                elif opcode == 0x1:
                    self._handle_command(payload.decode("utf-8", errors="ignore"), client)
        except Exception:
            pass
        finally:
            self.clients.discard(client)
            if client.task:
                client.task.cancel()
            try:
                writer.close()
            except Exception:
                pass
            print(f"[WS] Cliente desconectado: {peer} (total={len(self.clients)})")

    def _handle_command(self, text: str, client: WsClient) -> None:
        try:
            cmd = json.loads(text)
            if not isinstance(cmd, dict):
                return
        except json.JSONDecodeError:
            return
        ctype = cmd.get("type")
        try:
            if ctype == "set_config":
                self.fg.apply_runtime_config(cmd)
                self._broadcast_stats()
            elif ctype == "reset_stats":
                self.stats.reset()
                self.recent_packets.clear()
                self._broadcast_stats()
            elif ctype == "sim_inject_fail":
                if self.fg.sim_src is not None:
                    self.fg.sim_src.force_corrupt_next = True
        except Exception as exc:
            print(f"[WS] Error aplicando {ctype}: {exc!r}", file=sys.stderr)
            err = ws_encode_frame(json.dumps({"type": "error", "message": str(exc)}).encode("utf-8"))
            client.enqueue(err)

    def _broadcast_stats(self) -> None:
        raw = ws_encode_frame(
            json.dumps(self.stats.to_dict(self.fg.cfg, self.fg.active_source), separators=(",", ":")).encode("utf-8")
        )
        for c in list(self.clients):
            c.enqueue(raw, drop_oldest=True)

    async def broadcast_loop(self) -> None:
        last_stats = time.monotonic()
        while True:
            # 1. Paquetes (prioridad alta, nunca se descartan por FFT)
            for _ in range(30):
                try:
                    pkt = self.pkt_q.get_nowait()
                except queue.Empty:
                    break
                self.recent_packets.append(pkt)
                if len(self.recent_packets) > 200:
                    self.recent_packets = self.recent_packets[-200:]
                raw = ws_encode_frame(json.dumps(pkt, separators=(",", ":")).encode("utf-8"))
                for c in list(self.clients):
                    c.enqueue(raw, drop_oldest=False)

            # 2. Último frame FFT (si existe)
            fft_msg = self.latest_fft_box[0]
            if fft_msg is not None:
                self.latest_fft_box[0] = None
                raw_fft = ws_encode_frame(json.dumps(fft_msg, separators=(",", ":")).encode("utf-8"))
                for c in list(self.clients):
                    c.enqueue(raw_fft, drop_oldest=True)

            # 3. Estadísticas periódicas
            now = time.monotonic()
            if now - last_stats >= 0.5:
                self._broadcast_stats()
                last_stats = now

            await asyncio.sleep(0.02)

    def close_all(self) -> None:
        for c in list(self.clients):
            if c.task:
                c.task.cancel()
            try:
                c.writer.close()
            except Exception:
                pass
        self.clients.clear()


def start_static_http(directory: Path, host: str, port: int) -> None:
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(directory), **kwargs)

        def log_message(self, format, *args):
            pass

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer((host, port), QuietHandler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    print(f"[HTTP] Panel web servido en http://localhost:{port}/sdr.html  (TX en /index.html)")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Receptor GNU Radio + WebSocket para CanSat SDR")
    p.add_argument("--source", choices=["auto", "soapy", "osmosdr", "file", "sim"], default="auto",
                   help="Fuente IQ (def: auto -> soapy -> osmosdr -> sim)")
    p.add_argument("--device", default="driver=rtlsdr", help="Dispositivo SoapySDR (def: driver=rtlsdr)")
    p.add_argument("--file", default="", help="Archivo IQ .cf32 o .cu8 para --source file")
    p.add_argument("--freq", type=float, default=433.92e6,
                   help="Frecuencia del canal TX en Hz (def: 433.92e6). Con --source file: centro de la captura")
    p.add_argument("--offset", type=float, default=0.0, help="Desplazamiento extra del canal en Hz (def: 0)")
    p.add_argument("--lo-offset", type=float, default=200e3,
                   help="SDR sintonizado esta cantidad por debajo del canal para apartar el pico DC (def: 200e3; 0 = off)")
    p.add_argument("--fs", type=float, default=1.024e6, help="Frecuencia de muestreo IQ en S/s (def: 1.024e6; usar 2.4e6 para 250k/300k)")
    p.add_argument("--gain", type=float, default=15.0, help="Ganancia RF manual en dB (def: 15)")
    p.add_argument("--agc", action="store_true", help="Activar AGC del dongle SDR")
    p.add_argument("--ppm", type=float, default=0.0, help="Corrección PPM del oscilador")
    p.add_argument("--preset", choices=list(PRESETS.keys()), default="55k", help="Perfil RFM69HW inicial")
    p.add_argument("--bitrate", type=float, default=None, help="Sobrescribe bitrate [bps]")
    p.add_argument("--fdev", type=float, default=None, help="Sobrescribe desviación Fdev [Hz]")
    p.add_argument("--net", type=int, default=100, help="Network ID / 2º byte de Sync (def: 100 = 0x64)")
    p.add_argument("--thresh-db", type=float, default=10.0, help="Umbral RSSI / de ráfaga sobre el suelo [dB]")
    p.add_argument("--demod", choices=["sx1231", "rafagas"], default="sx1231",
                   help="sx1231 = réplica software del receptor del chip (def.) · rafagas = decodificador por ráfagas")
    p.add_argument("--mod", choices=["fsk", "ook"], default="fsk", help="Modulación (def: fsk)")
    p.add_argument("--rxbw", default="auto", help="RegRxBw en hex (p. ej. 0x42) o auto (def.)")
    p.add_argument("--no-afc", dest="afc", action="store_false",
                   help="Desactiva AfcAutoOn (por defecto activo: corrige el error de ppm del SDR con RegAfcBw = 0x81)")
    p.add_argument("--ws-host", default="127.0.0.1", help="Host del servidor WebSocket (def: 127.0.0.1)")
    p.add_argument("--ws-port", type=int, default=8765, help="Puerto WebSocket (def: 8765)")
    p.add_argument("--http-port", type=int, default=8000, help="Puerto HTTP para panel_web/ (0 desactiva)")
    return p.parse_args()


async def main_async(args: argparse.Namespace) -> int:
    if not HAS_GNURADIO:
        print(f"ERROR: GNU Radio no disponible en {sys.executable}: {GR_IMPORT_ERR}", file=sys.stderr)
        print("Ejecuta con /usr/bin/python3 (donde está instalado GNU Radio 3.10).", file=sys.stderr)
        return 1

    pr = PRESETS[args.preset]
    lo_off = 0.0 if args.source == "file" else float(args.lo_offset)
    cfg = ReceiverConfig(
        source=args.source,
        device=args.device,
        iq_file=args.file,
        center_freq=args.freq - lo_off,
        chan_offset=args.offset + lo_off,
        lo_offset=float(args.lo_offset),
        samp_rate=args.fs,
        rf_gain=args.gain,
        agc=args.agc,
        ppm=args.ppm,
        bitrate=args.bitrate if args.bitrate else float(pr["br"]),
        fdev=args.fdev if args.fdev else float(pr["fdev"]),
        network_id=args.net,
        thresh_db=args.thresh_db,
        demod=args.demod,
        mod=args.mod,
        rxbw_reg=None if args.rxbw == "auto" else int(args.rxbw, 0),
        afc=args.afc,
    )
    stats = ReceiverStats()
    latest_fft_box: list = [None]
    pkt_q: queue.Queue = queue.Queue(maxsize=256)

    try:
        fg = CanSatSdrFlowgraph(cfg, stats, latest_fft_box, pkt_q)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    try:
        fg.start()
    except RuntimeError as exc:  # osmosdr sin dispositivo se construye pero falla al arrancar
        print(f"ERROR: el SDR no arranca ({exc}). ¿Dongle enchufado y libre? Prueba: SoapySDRUtil --find"
              " · sin dongle: make sdr-sim", file=sys.stderr)
        fg.worker.stop()
        return 2
    print(f"[GR] Flowgraph GNU Radio {gr.version()} activo | fuente={fg.active_source}")
    if cfg.demod == "sx1231":
        st = fg.sx_worker.model.status()
        print(f"[SX1231] RxBw={st['rxbw_hz']/1e3:.1f} kHz · DCC={st['dcc_hz']/1e3:.2f} kHz · fd={st['fd_hz']/1e3:.1f} kS/s"
              f" (D={st['decim']}) · {st['sps']} muestras/bit · AFC={'on' if cfg.afc else 'off'} · {cfg.mod.upper()}")
    print(f"[GR] canal={(cfg.center_freq + cfg.chan_offset)/1e6:.4f} MHz | LO={cfg.center_freq/1e6:.4f} MHz | fs={cfg.samp_rate/1e6:.3f} MS/s | "
          f"canal decim={fg.decim} ({fg.fs_chan/1e3:.1f} kS/s) | br={cfg.bitrate:.0f} bps | fdev={cfg.fdev:.0f} Hz | net={cfg.network_id}")

    if args.http_port > 0:
        try:
            start_static_http(Path(__file__).resolve().parent, args.ws_host, args.http_port)
        except OSError as exc:  # p. ej. "make web" ya ocupa :8000 -> se sigue usando ese servidor
            print(f"[HTTP] Puerto {args.http_port} ocupado ({exc.strerror}); usa el servidor web ya abierto.")

    bridge = WsBridge(fg, stats, latest_fft_box, pkt_q)
    try:
        server = await asyncio.start_server(bridge.handle_client, args.ws_host, args.ws_port)
    except OSError as exc:
        print(f"ERROR: WebSocket :{args.ws_port} ocupado ({exc.strerror}). ¿Otro sdr_receiver_gr.py abierto?", file=sys.stderr)
        fg.shutdown()
        return 3
    print(f"[WS] Servidor WebSocket escuchando en ws://{args.ws_host}:{args.ws_port}")

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    bcast_task = asyncio.create_task(bridge.broadcast_loop())
    await stop_event.wait()

    print("\n[GR] Deteniendo receptor GNU Radio...")
    bcast_task.cancel()
    bridge.close_all()
    server.close()
    try:
        await asyncio.wait_for(server.wait_closed(), timeout=2.0)
    except asyncio.TimeoutError:
        pass
    fg.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main_async(parse_args())))
