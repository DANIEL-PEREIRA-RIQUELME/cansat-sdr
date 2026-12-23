"""cansat_rf - shared helpers for the CANSAT RF characterization scripts.

IQ files are the raw output of ``rtl_sdr`` (interleaved unsigned 8-bit I/Q, ``.cu8``) with an optional
JSON side-car written by ``capture_iq.sh`` (same name + ``.json``)::

    {"center_freq_hz": 433820000, "sample_rate": 2400000, "gain_db": 20.7, "ppm": 0,
     "rx_ppm_correction": 0.0, "timestamp": "...", "notes": "..."}

Frequency convention used everywhere (see pruebas_resiliencia/analisis/README.md):
    f_true = f_displayed * (1 + rx_ppm * 1e-6)
where ``rx_ppm`` comes from calibrating the RTL-SDR against a known reference
(rx_ppm = (f_ref_true / f_ref_displayed - 1) * 1e6). Use rx_ppm = 0 if the capture was already made with
``rtl_sdr -p <ppm>`` correction.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy import signal

# ----------------------------------------------------------------------------------------------------
# IQ I/O
# ----------------------------------------------------------------------------------------------------


@dataclass
class Capture:
    iq: np.ndarray            # complex64, normalised to |x| <= ~1 (full scale)
    fs: float                 # sample rate [Hz]
    fc: float                 # tuned centre frequency [Hz]
    rx_ppm: float = 0.0       # receiver correction, see module docstring
    meta: dict = field(default_factory=dict)

    @property
    def duration(self) -> float:
        return len(self.iq) / self.fs

    def true_freq(self, offset_hz):
        """Absolute frequency of a baseband offset, corrected for the receiver ppm."""
        return (self.fc + np.asarray(offset_hz)) * (1.0 + self.rx_ppm * 1e-6)


def load_capture(path: str | Path, fs: float | None = None, fc: float | None = None,
                 rx_ppm: float | None = None, max_seconds: float | None = None,
                 skip_seconds: float = 0.0) -> Capture:
    """Load a .cu8 (rtl_sdr), .cs8 (HackRF) or .cf32/.c64 (complex float) capture plus its JSON side-car."""
    path = Path(path)
    meta = {}
    side = path.with_suffix(path.suffix + ".json")
    if not side.exists():
        side = path.with_suffix(".json")
    if side.exists():
        meta = json.loads(side.read_text())
    fs = float(fs if fs is not None else meta.get("sample_rate", 0))
    fc = float(fc if fc is not None else meta.get("center_freq_hz", 0))
    if rx_ppm is None:
        rx_ppm = float(meta.get("rx_ppm_correction", 0.0))
    if fs <= 0:
        raise ValueError("sample rate unknown: pass --fs or provide the JSON side-car")

    suffix = path.suffix.lower()
    bytes_per_sample = {".cu8": 2, ".cs8": 2, ".cf32": 8, ".c64": 8}.get(suffix)
    if bytes_per_sample is None:
        raise ValueError(f"unsupported IQ format {suffix} (use .cu8/.cs8/.cf32)")
    offset = int(skip_seconds * fs) * bytes_per_sample
    n_samples = -1 if max_seconds is None else int(max_seconds * fs)

    if suffix == ".cu8":
        raw = np.fromfile(path, dtype=np.uint8, offset=offset, count=-1 if n_samples < 0 else 2 * n_samples)
        x = (raw.astype(np.float32) - 127.4) / 128.0
        iq = (x[0::2] + 1j * x[1::2]).astype(np.complex64)
    elif suffix == ".cs8":
        raw = np.fromfile(path, dtype=np.int8, offset=offset, count=-1 if n_samples < 0 else 2 * n_samples)
        x = raw.astype(np.float32) / 128.0
        iq = (x[0::2] + 1j * x[1::2]).astype(np.complex64)
    else:
        iq = np.fromfile(path, dtype=np.complex64, offset=offset, count=n_samples)
    return Capture(iq=iq, fs=fs, fc=fc, rx_ppm=rx_ppm, meta=meta)


def save_cu8(path: str | Path, iq: np.ndarray, fs: float, fc: float, **meta) -> None:
    """Write complex samples as rtl_sdr-style .cu8 plus JSON side-car (used by the synthetic generator)."""
    path = Path(path)
    x = np.empty(2 * len(iq), dtype=np.float32)
    x[0::2] = iq.real
    x[1::2] = iq.imag
    u8 = np.clip(np.round(x * 128.0 + 127.4), 0, 255).astype(np.uint8)
    u8.tofile(path)
    meta.update({"center_freq_hz": fc, "sample_rate": fs})
    path.with_suffix(path.suffix + ".json").write_text(json.dumps(meta, indent=2))


def clipping_ratio(cap: Capture) -> float:
    """Fraction of samples at the ADC rails. > 1e-4 means the RTL-SDR is saturating: reduce gain/attenuate."""
    a = np.maximum(np.abs(cap.iq.real), np.abs(cap.iq.imag))
    return float(np.mean(a > 0.98))


# ----------------------------------------------------------------------------------------------------
# Spectrum
# ----------------------------------------------------------------------------------------------------


@dataclass
class Spectrum:
    f: np.ndarray        # baseband offset [Hz], ascending
    psd: np.ndarray      # linear power per bin (full scale = 1), averaged
    rbw: float           # equivalent noise bandwidth of one bin [Hz]

    @property
    def db(self) -> np.ndarray:
        return 10 * np.log10(self.psd + 1e-20)


def welch_spectrum(iq: np.ndarray, fs: float, nfft: int = 8192, max_hold: bool = False) -> Spectrum:
    """Averaged (or max-hold) power spectrum with a Hann window. Power per bin in dBFS."""
    win = signal.windows.hann(nfft, sym=False)
    if max_hold:
        nseg = max(1, len(iq) // nfft)
        segs = iq[: nseg * nfft].reshape(nseg, nfft) * win
        spec = np.abs(np.fft.fftshift(np.fft.fft(segs, axis=1), axes=1)) ** 2
        p = spec.max(axis=0) / (np.sum(win) ** 2)
    else:
        _, p = signal.welch(iq, fs=fs, window=win, nperseg=nfft, noverlap=nfft // 2,
                            return_onesided=False, scaling="spectrum", detrend=False)
        p = np.fft.fftshift(p)
    f = np.fft.fftshift(np.fft.fftfreq(nfft, 1 / fs))
    enbw = fs * np.sum(win ** 2) / np.sum(win) ** 2
    return Spectrum(f=f, psd=p, rbw=enbw)


def noise_floor(spec: Spectrum) -> float:
    """Robust per-bin noise floor estimate (median of the lower half), linear."""
    s = np.sort(spec.psd)
    return float(np.median(s[: len(s) // 2]))


def occupied_bandwidth(spec: Spectrum, fraction: float = 0.99, span: tuple[float, float] | None = None,
                       subtract_noise: bool = True) -> tuple[float, float, float]:
    """Occupied bandwidth containing ``fraction`` of the power (ETSI/ITU definition).

    Returns (obw_hz, f_low, f_high) as baseband offsets."""
    f, p = spec.f, spec.psd.copy()
    if span is not None:
        m = (f >= span[0]) & (f <= span[1])
        f, p = f[m], p[m]
    if subtract_noise:
        p = np.clip(p - noise_floor(spec), 0, None)
    c = np.cumsum(p)
    if c[-1] <= 0:
        return float("nan"), float("nan"), float("nan")
    c /= c[-1]
    tail = (1 - fraction) / 2
    lo = f[np.searchsorted(c, tail)]
    hi = f[min(np.searchsorted(c, 1 - tail), len(f) - 1)]
    return float(hi - lo), float(lo), float(hi)


def find_peaks_db(spec: Spectrum, min_snr_db: float = 15.0, min_sep_hz: float = 2000.0, max_peaks: int = 20):
    """List of (offset_hz, level_dBFS, snr_dB) for spectral peaks above the noise floor."""
    nf_db = 10 * np.log10(noise_floor(spec) + 1e-20)
    db = spec.db
    df = spec.f[1] - spec.f[0]
    idx, _ = signal.find_peaks(db, height=nf_db + min_snr_db, distance=max(1, int(min_sep_hz / df)))
    idx = idx[np.argsort(db[idx])[::-1]][:max_peaks]
    out = []
    for i in sorted(idx):
        fi = parabolic_peak(spec.f, db, i)
        out.append((fi, float(db[i]), float(db[i] - nf_db)))
    return out


def parabolic_peak(f: np.ndarray, y: np.ndarray, i: int) -> float:
    """Sub-bin peak position by parabolic interpolation of 3 points (y in dB)."""
    if i <= 0 or i >= len(y) - 1:
        return float(f[i])
    a, b, c = y[i - 1], y[i], y[i + 1]
    den = a - 2 * b + c
    d = 0.0 if den == 0 else 0.5 * (a - c) / den
    return float(f[i] + d * (f[1] - f[0]))


# ----------------------------------------------------------------------------------------------------
# Baseband helpers
# ----------------------------------------------------------------------------------------------------


def mix_and_decimate(iq: np.ndarray, fs: float, f_off: float, bw: float) -> tuple[np.ndarray, float]:
    """Shift ``f_off`` to 0 Hz and decimate keeping ``bw`` (two-sided) of bandwidth. Returns (x, fs_new)."""
    n = np.arange(len(iq), dtype=np.float64)
    x = iq * np.exp(-2j * np.pi * f_off / fs * n).astype(np.complex64)
    decim = max(1, int(fs // (2.5 * bw)))
    if decim > 1:
        x = signal.resample_poly(x, 1, decim)
    return x.astype(np.complex64), fs / decim


def inst_freq(x: np.ndarray, fs: float) -> np.ndarray:
    """Instantaneous frequency [Hz] by the quadrature (phase difference) discriminator."""
    return np.angle(x[1:] * np.conj(x[:-1])) * fs / (2 * np.pi)


def envelope_db(x: np.ndarray, n_smooth: int) -> np.ndarray:
    p = np.abs(x) ** 2
    k = np.ones(max(1, n_smooth)) / max(1, n_smooth)
    return 10 * np.log10(np.convolve(p, k, mode="same") + 1e-20)


def find_bursts(x: np.ndarray, fs: float, min_len_s: float = 1e-3, thresh_db: float = 10.0):
    """(start, stop) sample indices of transmissions (power above floor + thresh_db)."""
    env = envelope_db(x, int(fs * 2e-4) + 1)
    floor = np.percentile(env, 20)
    on = env > floor + thresh_db
    edges = np.flatnonzero(np.diff(on.astype(np.int8)))
    if on[0]:
        edges = np.r_[0, edges]
    if on[-1]:
        edges = np.r_[edges, len(on) - 1]
    bursts = [(int(a), int(b)) for a, b in zip(edges[0::2], edges[1::2]) if (b - a) / fs >= min_len_s]
    return bursts, floor


def fsk_tone_stats(x: np.ndarray, fs: float, thresh_db: float = 10.0):
    """Estimate FSK centre offset and deviation from the instantaneous frequency during bursts.

    Returns dict(center_hz, fdev_hz, f_low_hz, f_high_hz, n_samples)."""
    bursts, _ = find_bursts(x, fs, thresh_db=thresh_db)
    fi_all = []
    for a, b in bursts:
        fi = inst_freq(x[a:b], fs)
        guard = max(1, int(0.05 * len(fi)))  # drop PA ramp at both ends
        fi_all.append(fi[guard:-guard] if len(fi) > 4 * guard else fi)
    if not fi_all:
        return None
    fi = np.concatenate(fi_all)
    med = np.median(fi)
    lo, hi = fi[fi < med], fi[fi >= med]
    if len(lo) == 0 or len(hi) == 0:
        return None
    f_low, f_high = float(np.median(lo)), float(np.median(hi))
    return {"center_hz": 0.5 * (f_low + f_high), "fdev_hz": 0.5 * (f_high - f_low),
            "f_low_hz": f_low, "f_high_hz": f_high, "n_samples": int(len(fi))}


# ----------------------------------------------------------------------------------------------------
# RFM69 / LowPowerLab framing
# ----------------------------------------------------------------------------------------------------

PREAMBLE_BYTE = 0xAA
SYNC1 = 0x2D

CRC_VARIANTS = {
    # name: (init, xorout)   polynomial is always 0x1021 (x^16 + x^12 + x^5 + 1), MSB first
    "sx1231 (init 0x1D0F, xorout 0xFFFF)": (0x1D0F, 0xFFFF),
    "genibus (init 0xFFFF, xorout 0xFFFF)": (0xFFFF, 0xFFFF),
    "ccitt-false (init 0xFFFF)": (0xFFFF, 0x0000),
    "xmodem (init 0x0000)": (0x0000, 0x0000),
}


def crc16_ccitt(data: bytes, init: int, xorout: int) -> int:
    crc = init
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if (crc & 0x8000) else (crc << 1)
            crc &= 0xFFFF
    return crc ^ xorout


def bytes_to_bits(data: bytes) -> np.ndarray:
    return np.unpackbits(np.frombuffer(bytes(data), dtype=np.uint8))


def bits_to_bytes(bits: np.ndarray) -> bytes:
    n = len(bits) // 8 * 8
    return np.packbits(bits[:n].astype(np.uint8)).tobytes()


def build_lpl_frame(payload: bytes, to: int = 1, frm: int = 2, ctl: int = 0, network_id: int = 100,
                    preamble_len: int = 3, crc: tuple[int, int] = (0x1D0F, 0xFFFF)) -> bytes:
    """On-air bytes of a LowPowerLab RFM69 frame (no AES, no whitening)."""
    body = bytes([len(payload) + 3, to, frm, ctl]) + bytes(payload)
    c = crc16_ccitt(body, *crc)
    return bytes([PREAMBLE_BYTE] * preamble_len + [SYNC1, network_id]) + body + bytes([c >> 8, c & 0xFF])


def modulate_fsk(bits: np.ndarray, fs: float, bitrate: float, fdev: float, f_off: float = 0.0,
                 bt: float | None = None) -> np.ndarray:
    """Continuous-phase (G)FSK baseband for test signals. bit 1 -> +fdev."""
    sps = fs / bitrate
    n = int(math.ceil(len(bits) * sps))
    t_idx = np.minimum((np.arange(n) / sps).astype(int), len(bits) - 1)
    nrz = (2.0 * bits[t_idx] - 1.0)
    if bt:
        span = 3
        tt = np.arange(-span * sps, span * sps + 1) / sps
        alpha = math.sqrt(math.log(2) / 2) / bt
        g = (math.sqrt(math.pi) / alpha) * np.exp(-(math.pi * tt / alpha) ** 2)
        nrz = np.convolve(nrz, g / g.sum(), mode="same")
    phase = 2 * np.pi * np.cumsum(f_off + fdev * nrz) / fs
    return np.exp(1j * phase).astype(np.complex64)


@dataclass
class Packet:
    t_s: float
    level_dbfs: float
    freq_offset_hz: float
    polarity: int
    length: int
    raw: bytes                  # length byte + message + crc as received
    crc_variant: str | None
    to: int | None = None
    frm: int | None = None
    ctl: int | None = None
    payload: bytes = b""
    note: str = ""


def slice_bits(fi: np.ndarray, sps: float, n_bits: int, t0: float) -> np.ndarray:
    pos = t0 + sps * np.arange(n_bits)
    pos = pos[pos < len(fi) - 1]
    i = pos.astype(int)
    frac = pos - i
    v = fi[i] * (1 - frac) + fi[i + 1] * frac
    return (v > 0).astype(np.uint8)


def best_phase(fi: np.ndarray, sps: float, n_bits: int = 48) -> float:
    """Sampling phase that maximises eye opening over the first ``n_bits`` (preamble region)."""
    best, best_v = 0.0, -1.0
    for ph in np.linspace(0, sps, 16, endpoint=False):
        pos = (ph + sps * np.arange(n_bits)).astype(int)
        pos = pos[pos < len(fi)]
        v = np.mean(np.abs(fi[pos])) if len(pos) else 0
        if v > best_v:
            best, best_v = ph, v
    return best


def decode_lpl_bursts(x: np.ndarray, fs: float, bitrate: float, network_id: int = 100,
                      thresh_db: float = 10.0, aes_key: bytes | None = None, t_offset: float = 0.0):
    """Demodulate FSK bursts in baseband ``x`` (already centred and decimated) and parse LowPowerLab frames."""
    sps = fs / bitrate
    if sps < 4:
        raise ValueError(f"only {sps:.1f} samples/bit: capture with a higher rate or a narrower decimation")
    bursts, floor = find_bursts(x, fs, min_len_s=20 / bitrate, thresh_db=thresh_db)
    sync_bits = bytes_to_bits(bytes([PREAMBLE_BYTE, SYNC1, network_id]))
    packets: list[Packet] = []
    pad = int(3 * sps)  # keep a few bit periods after the detected end: the last CRC bits must not be cut
    for a, b in bursts:
        seg = x[max(0, a - pad): min(len(x), b + pad)]
        fi = inst_freq(seg, fs)
        fi = signal.lfilter(np.ones(max(1, int(sps / 2))) / max(1, int(sps / 2)), 1, fi)  # matched-ish filter
        # Centre = midpoint between the two tones (the plain median sits on one tone when 0s and 1s are
        # unbalanced, which is the normal case for high modulation index FSK such as the 1k2 preset, h ~ 83).
        guard = max(1, int(0.05 * len(fi)))
        core = fi[guard:-guard] if len(fi) > 4 * guard else fi
        med = np.median(core)
        lo_t, hi_t = core[core < med], core[core >= med]
        if len(lo_t) and len(hi_t):
            f_center = float(0.5 * (np.median(lo_t) + np.median(hi_t)))
        else:
            f_center = float(med)
        fi = fi - f_center
        ph = best_phase(fi, sps)
        n_bits = int((len(fi) - ph) / sps)
        bits = slice_bits(fi, sps, n_bits, ph)
        level = float(10 * np.log10(np.mean(np.abs(x[a:b]) ** 2) + 1e-20))
        for polarity in (1, 0):
            bb = bits if polarity == 1 else 1 - bits
            # correlate with preamble tail + sync word
            s = 2.0 * sync_bits - 1
            c = np.correlate(2.0 * bb - 1, s, mode="valid")
            hits = np.flatnonzero(c >= len(s) - 1e-9)
            if len(hits) == 0:
                continue
            start = hits[0] + len(s)
            body = bits_to_bytes(bb[start:])
            if len(body) < 3:
                continue
            length = body[0]
            pkt = _parse_body(body, length, aes_key)
            pkt.t_s = t_offset + a / fs
            pkt.level_dbfs = level
            pkt.freq_offset_hz = f_center
            pkt.polarity = polarity
            packets.append(pkt)
            break
    return packets, floor


def _parse_body(body: bytes, length: int, aes_key: bytes | None) -> Packet:
    """Try the declared length and, for AES, the 16-byte padded length; check every CRC variant."""
    candidates = [length]
    padded = int(math.ceil(length / 16) * 16)
    if padded != length:
        candidates.append(padded)
    for n in candidates:
        if len(body) < 1 + n + 2:
            continue
        frame = body[: 1 + n]
        crc_rx = (body[1 + n] << 8) | body[2 + n]
        for name, (init, xo) in CRC_VARIANTS.items():
            if crc16_ccitt(frame, init, xo) == crc_rx:
                msg = frame[1:]
                note = "" if n == length else f"AES-padded length {n} (declared {length})"
                if aes_key:
                    msg = _aes_ecb_decrypt(aes_key, msg)
                    note = (note + " decrypted").strip()
                return Packet(0, 0, 0, 1, length, body[: 3 + n], name, msg[0], msg[1], msg[2],
                              msg[3:length], note)
    n = min(length, max(0, len(body) - 3))
    msg = body[1: 1 + n]
    return Packet(0, 0, 0, 1, length, body[: 3 + n], None,
                  msg[0] if len(msg) > 0 else None, msg[1] if len(msg) > 1 else None,
                  msg[2] if len(msg) > 2 else None, msg[3:], "CRC mismatch")


def _aes_ecb_decrypt(key: bytes, data: bytes) -> bytes:
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    except ImportError:  # pragma: no cover
        return data
    n = len(data) // 16 * 16
    if n == 0:
        return data
    dec = Cipher(algorithms.AES(key), modes.ECB()).decryptor()
    return dec.update(data[:n]) + dec.finalize() + data[n:]
