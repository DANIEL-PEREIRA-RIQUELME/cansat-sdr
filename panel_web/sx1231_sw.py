#!/usr/bin/env python3
"""
Receptor SX1231H (RFM69HW) reproducido en software, bloque a bloque.

Sigue la cadena del datasheet de Semtech (SX1231H rev. 2, §3.4 y §5.5) sobre muestras IQ complejas
ya centradas en el canal (salida del rotador de GNU Radio):

    decimador -> NCO (AFC) -> FIR de canal 16 coef. (RxBw) -> DCC -> [filtro complejo OOK]
      -> CORDIC (módulo y fase) -> RSSI / secuenciador (WAIT, AGC, AFC)
      -> demodulador FSK (diferencia de fase) u OOK (umbral pico / fijo / media)
      -> sincronizador de bit (DPLL) -> motor de paquetes (sync con SyncTol, longitud, DC-free, CRC)

Solo depende de NumPy y SciPy: se puede probar y simular sin GNU Radio.
Registros por defecto = los que escribe firmware/libraries/Rfm69Lite (RxBw 0x42, AfcBw 0x81 elección del modelo; defecto datasheet 0x8B, sync 2 B
tol 0, PayloadLength 66, CRC on, AFC off).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np
from scipy import signal as sps

FXOSC = 32e6
FSTEP = FXOSC / 2 ** 19
MANT = {0: 16, 1: 20, 2: 24}
DCC_PCT = (16.0, 8.0, 4.0, 2.0, 1.0, 0.5, 0.25, 0.125)
OOK_STEP_DB = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0)
OOK_DEC_PER_CHIP = (1.0, 0.5, 0.25, 0.125, 2.0, 4.0, 8.0, 16.0)
OOK_AVG_DIV = (32.0 * math.pi, 8.0 * math.pi, 4.0 * math.pi, 2.0 * math.pi)
PRESET_RXBW = {"1k2": 0x42, "4k8": 0x53, "55k": 0x42}  # Rfm69Lite.cpp
CORDIC_ITERS = 16
CORDIC_K = float(np.prod([1.0 / math.sqrt(1.0 + 2.0 ** (-2 * i)) for i in range(CORDIC_ITERS)]))
CORDIC_ATAN = np.array([math.atan(2.0 ** -i) for i in range(CORDIC_ITERS)])


# ---------------------------------------------------------------------------
# Registros
# ---------------------------------------------------------------------------
def rxbw_hz(reg: int, ook: bool = False) -> float:
    """RegRxBw / RegAfcBw -> ancho de banda de canal de un lado (§3.4.6)."""
    mant = MANT.get((reg >> 3) & 0x03, 24)
    return FXOSC / (mant * 2 ** ((reg & 0x07) + (3 if ook else 2)))


def dcc_hz(reg: int, ook: bool = False) -> float:
    """Corte del cancelador de continua: DccFreq en % de RxBw (§3.4.7)."""
    return DCC_PCT[(reg >> 5) & 0x07] / 100.0 * rxbw_hz(reg, ook)


def rxbw_reg_for(bw_needed: float, dcc: int = 2, ook: bool = False) -> int:
    """Menor RxBw de la tabla 14 que cubre bw_needed (con DccFreq dado)."""
    regs = [(dcc << 5) | (m << 3) | e for e in range(8) for m in (0, 1, 2)]
    ok = [r for r in regs if rxbw_hz(r, ook) >= bw_needed]
    return min(ok, key=lambda r: rxbw_hz(r, ook)) if ok else (dcc << 5)


def bitrate_real(br: float) -> float:
    return FXOSC / max(1, round(FXOSC / max(500.0, br)))


def seq_times(rxbw: float, br: float, ook: bool = False) -> dict[str, float]:
    """Tiempos del secuenciador de RX (§4.2.3), en segundos."""
    tb = 1.0 / br
    f4 = 4.0 * rxbw
    tcf = (34.0 if ook else 21.0) / f4
    tdcc = max(8.0, 2.0 ** round(math.log2(8.0 * rxbw * tb) + 1.0)) / f4
    trssi = 2.0 * max(1, int(f4 * tb)) / f4
    return {"Tana": 20e-6, "Tcf": tcf, "Tdcc": tdcc, "Trssi": trssi, "Tafc": 4.0 * tb, "Tpllafc": 5.0 / 300e3}


def startup_bits(rxbw: float, br: float, ook: bool, afc: bool, afcbw: float | None = None) -> float:
    """Bits de preámbulo que consume el arranque tras superar RssiThreshold (2 RSSI + AGC [+ AFC])."""
    t = seq_times(afcbw if (afc and afcbw) else rxbw, br, ook)  # AGC y AFC con RxBwAfc (§3.4.3.1)
    tot = 2 * t["Trssi"] + t["Tcf"] + t["Tdcc"] + t["Trssi"]
    if afc:
        t2 = seq_times(rxbw, br, ook)  # tras el AFC, vuelve a RxBw: retardo de grupo de canal y DCC
        tot += t["Tafc"] + t["Tpllafc"] + t2["Tcf"] + t2["Tdcc"]
    return tot * br


def whiten_seq(n: int) -> np.ndarray:
    """PN9 x^9+x^5+1, semilla 0x1FF, 8 bits por byte (§5.5.8.2).
    Nota: genera FF E1... (LSB primero por byte); en SX1231H Fig. 38 el orden en aire es
    MSB primero (FF 87..., bits invertidos por byte). Simulador coherente consigo mismo."""
    lfsr, out = 0x1FF, np.zeros(n, dtype=np.uint8)
    for i in range(n):
        out[i] = lfsr & 0xFF
        for _ in range(8):
            lfsr = (lfsr >> 1) | ((((lfsr >> 0) ^ (lfsr >> 5)) & 1) << 8)
    return out


PN9 = whiten_seq(80)


def crc_sx1231(data: bytes | bytearray) -> int:
    crc = 0x1D0F
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc ^ 0xFFFF


# ---------------------------------------------------------------------------
# Bloques de señal (todos con estado entre llamadas)
# ---------------------------------------------------------------------------
class Decimator:
    """FIR antisolapamiento + diezmado por D en forma polifásica (equivale a los decimadores del chip)."""

    def __init__(self, D: int, fs: float, f_pass: float):
        self.D = max(1, int(D))
        self.h = None
        if self.D > 1:
            f_out = fs / self.D
            f_stop = max(f_pass * 1.05, f_out - f_pass)  # nada aliasa dentro de ±f_pass
            n, beta = sps.kaiserord(60.0, (f_stop - f_pass) / (fs / 2.0))
            n = max(n | 1, 15)
            self.h = sps.firwin(n, 0.5 * (f_pass + f_stop), fs=fs, window=("kaiser", beta)).astype(np.float64)
            self.hist = np.zeros(len(self.h) - 1, dtype=np.complex128)
            self.phase = 0

    def __call__(self, x: np.ndarray) -> np.ndarray:
        if self.h is None:
            return x.astype(np.complex128, copy=False)
        L, D, n = len(self.h), self.D, len(x)
        buf = np.concatenate([self.hist, x])
        n_out = 0 if n - 1 - self.phase < 0 else (n - 1 - self.phase) // D + 1
        y = np.zeros(0, dtype=np.complex128)
        if n_out:
            p0 = L - 1 + self.phase
            pad = (-p0) % D
            z = sps.upfirdn(self.h, np.concatenate([np.zeros(pad, dtype=np.complex128), buf]), 1, D)
            k0 = (p0 + pad) // D
            y = z[k0:k0 + n_out]
        self.phase = self.phase + n_out * D - n
        self.hist = buf[-(L - 1):]
        return y


def cordic_vectoring(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """CORDIC en modo vectorización (16 iteraciones): devuelve módulo y fase de I + jQ (§3.4.10)."""
    x, y = z.real.astype(np.float64), z.imag.astype(np.float64)
    ang = np.zeros_like(x)
    # Pre-rotación ±90° para llevar el vector al semiplano derecho (rango de convergencia ±99,9°)
    left = x < 0
    up = left & (y >= 0)
    dn = left & (y < 0)
    x[up], y[up], ang[up] = y[up], -x[up], math.pi / 2
    x[dn], y[dn], ang[dn] = -y[dn], x[dn], -math.pi / 2
    for i in range(CORDIC_ITERS):
        d = np.where(y > 0, 1.0, -1.0)
        s = 2.0 ** -i
        x, y = x + d * y * s, y - d * x * s
        ang += d * CORDIC_ATAN[i]
    return x * CORDIC_K, ang


# ---------------------------------------------------------------------------
# Configuración (equivalente a los registros)
# ---------------------------------------------------------------------------
@dataclass
class Sx1231Config:
    fs: float = 1.024e6           # muestreo de entrada (Hz)
    bitrate: float = 55555.0      # RegBitrate (se cuantifica como el chip)
    fdev: float = 50000.0         # solo informativo (el demodulador FSK no lo necesita)
    ook: bool = False             # ModulationType
    rxbw_reg: int = 0x42          # RegRxBw (DccFreq | Mant | Exp)
    afcbw_reg: int = 0x81         # RegAfcBw: 250 kHz, DccFreqAfc 1 % (elección del modelo; defecto datasheet 0x8B = 50 kHz)
    afc: bool = False             # AfcAutoOn
    afc_autoclear: bool = True    # AfcAutoclearOn
    rssi_thresh_db: float = 10.0  # umbral RSSI sobre el suelo de ruido (sustituye a RssiThreshold absoluto)
    rssi_cal_db: float = 0.0      # dBFS -> "dBm" si se calibra el SDR
    seq_delays: bool = True       # aplicar Tcf/Tdcc/Trssi/Tafc del secuenciador tras el disparo
    sync: bytes = b"\x2D\x64"     # RegSyncValue (SyncSize + 1 bytes)
    sync_tol: int = 0             # SyncTol
    dc_free: int = 0              # DcFree: 0 nada, 1 Manchester, 2 whitening
    payload_max: int = 66         # RegPayloadLength (modo longitud variable)
    ook_thresh_type: int = 1      # 0 fijo, 1 pico, 2 media
    ook_peak_step: int = 0        # OokPeakThreshStep
    ook_peak_dec: int = 0         # OokPeakThreshDec
    ook_fixed_db: float = 6.0     # OokFixedThresh (sobre el suelo)
    ook_avg_filt: int = 2         # OokAverageThreshFilt
    rx_timeout_bits: int = 512    # reinicio si no hay sync (protección de CPU; ver nota técnica)


@dataclass
class _Front:
    """Estado de NCO + FIR de canal + DCC + diferencia de fase."""
    h: np.ndarray
    zi: np.ndarray
    dcc_b: np.ndarray
    dcc_a: np.ndarray
    dcc_zi: np.ndarray
    last_ph: float = 0.0
    last_y: complex = 0j


class Sx1231Receiver:
    WAIT, AGC, AFC, SETTLE, RX = range(5)
    STATE_NAMES = ("WAIT", "AGC", "AFC", "SETTLE", "RX")

    def __init__(self, cfg: Sx1231Config, emit: Callable[[dict[str, Any]], None], trace: list | None = None):
        self.emit = emit
        self.trace = trace  # lista opcional de eventos (t, tipo, valor) para figuras y depuración
        self.stats = {"triggers": 0, "syncs": 0, "crc_ok": 0, "crc_fail": 0, "len_drop": 0, "timeouts": 0}
        self.configure(cfg)

    # ------------------------------------------------------------------ configuración
    def configure(self, cfg: Sx1231Config) -> None:
        self.cfg = cfg
        self.br = bitrate_real(cfg.bitrate)
        self.rxbw = rxbw_hz(cfg.rxbw_reg, cfg.ook)
        self.afcbw = rxbw_hz(cfg.afcbw_reg, cfg.ook)
        bw_max = max(self.rxbw, self.afcbw if cfg.afc else 0.0)
        # El chip trabaja a ≈ 4·RxBw tras sus decimadores; aquí la mayor frecuencia ≥ 4·RxBw entera con fs
        self.D = max(1, int(cfg.fs // (4.0 * bw_max)))
        self.fd = cfg.fs / self.D
        self.dec = Decimator(self.D, cfg.fs, 1.25 * bw_max)
        self.sps = self.fd / self.br
        self.if_hz = 0.5 * self.rxbw if cfg.ook else 0.0  # OOK: arquitectura low-IF (§3.4.8)
        self.front_rx = self._make_front(self.rxbw, cfg.rxbw_reg)
        self.front_afc = self._make_front(self.afcbw, cfg.afcbw_reg) if cfg.afc else None
        t = seq_times(self.rxbw, self.br, cfg.ook)
        ta = seq_times(self.afcbw, self.br, cfg.ook) if cfg.afc else t  # WAIT/AGC/AFC con RxBwAfc (§3.4.3.1)
        self.t = t
        self.n_rssi = max(2, int(round(ta["Trssi"] * self.fd)))
        self.d_agc = int(round((ta["Tcf"] + ta["Tdcc"] + ta["Trssi"]) * self.fd)) if cfg.seq_delays else 0
        self.d_afc_meas = int(round(t["Tafc"] * self.fd))
        self.d_afc_settle = int(round((t["Tpllafc"] + t["Tcf"] + t["Tdcc"]) * self.fd)) if cfg.seq_delays else 0
        self.nco_hz = 0.0          # AfcValue aplicado (Hz)
        self.nco_ph = 0.0
        self.abs_n = 0             # índice absoluto (a fd) del siguiente sample
        self.state = self.WAIT
        self.until = 0
        self.rssi_acc, self.rssi_cnt, self.rssi_prev_hi = 0.0, 0, False
        self.floor_db: float | None = None
        self.blocked = False
        self.last_rssi_db = -120.0
        self.fei_acc, self.fei_cnt, self.fei_hz = 0.0, 0, 0.0
        self.ook_avg_zi = None
        self._rx_reset()

    def _make_front(self, bw: float, reg: int) -> _Front:
        # FIR de canal de 16 coeficientes a 4·RxBw; a fd > 4·RxBw se escala la longitud (misma duración)
        ntap = max(16, int(round(16.0 * self.fd / (4.0 * bw))))
        h = sps.firwin(ntap, min(bw, 0.45 * self.fd), fs=self.fd, window="hamming").astype(np.complex128)
        if self.cfg.ook:  # filtro complejo: paso bajo trasladado a +IF (rechaza la imagen)
            h = h * np.exp(2j * np.pi * self.if_hz * np.arange(ntap) / self.fd)
        fc = DCC_PCT[(reg >> 5) & 7] / 100.0 * bw
        a1 = math.exp(-2.0 * math.pi * fc / self.fd)
        b = np.array([a1, -a1]) if fc > 0 else np.array([1.0, 0.0])
        a = np.array([1.0, -a1])
        # H(z) = a1 (1 - z^-1) / (1 - a1 z^-1): paso alto de 1.er orden con corte fc
        return _Front(h=h, zi=np.zeros(ntap - 1, np.complex128), dcc_b=b.astype(np.complex128),
                      dcc_a=a.astype(np.complex128), dcc_zi=np.zeros(1, np.complex128))

    def _tr(self, kind: str, idx: float, value: Any) -> None:
        if self.trace is not None:
            self.trace.append(((self.abs_n + idx) / self.fd, kind, value))

    # ------------------------------------------------------------------ cadena de muestras
    def _run_front(self, fr: _Front, x: np.ndarray, nco_ph0: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        n = len(x)
        w = 2.0 * np.pi * (self.nco_hz - self.if_hz) / self.fd
        lo = np.exp(-1j * (nco_ph0 + w * np.arange(n)))
        y, fr.zi = sps.lfilter(fr.h, [1.0], x * lo, zi=fr.zi)
        y, fr.dcc_zi = sps.lfilter(fr.dcc_b, fr.dcc_a, y, zi=fr.dcc_zi)
        mag, ph = cordic_vectoring(y)
        dph = np.diff(np.concatenate([[fr.last_ph], ph]))
        dph = (dph + np.pi) % (2.0 * np.pi) - np.pi
        fr.last_ph = float(ph[-1]) if n else fr.last_ph
        # r[n] = y[n]·y*[n−1]: su argumento es Δφ; promediado en complejo no sufre los «clics» de FM (FEI)
        r = y * np.conj(np.concatenate([[fr.last_y], y[:-1]])) if n else y
        fr.last_y = complex(y[-1]) if n else fr.last_y
        return mag * mag, dph * self.fd / (2.0 * np.pi), r

    def process(self, x: np.ndarray) -> None:
        d = self.dec(np.asarray(x))
        pos = 0
        while pos < len(d):
            pos = self._process_segment(d[pos:], pos_base=pos) + pos

    def _snapshot(self, fr: _Front | None):
        return None if fr is None else (fr.zi.copy(), fr.dcc_zi.copy(), fr.last_ph, fr.last_y)

    def _restore(self, fr: _Front | None, snap) -> None:
        if fr is not None:
            fr.zi, fr.dcc_zi, fr.last_ph, fr.last_y = snap[0].copy(), snap[1].copy(), snap[2], snap[3]

    def _process_segment(self, d: np.ndarray, pos_base: int) -> int:
        """Procesa d; devuelve cuántas muestras consumió (menos que len(d) si el AFC movió el NCO)."""
        n = len(d)
        snaps = (self._snapshot(self.front_rx), self._snapshot(self.front_afc), self.nco_ph)
        p_rx, f_rx, r_rx = self._run_front(self.front_rx, d, self.nco_ph)
        if self.front_afc is not None:
            p_afc, f_afc, r_afc = self._run_front(self.front_afc, d, self.nco_ph)
        else:
            p_afc, f_afc, r_afc = p_rx, f_rx, r_rx
        w = 2.0 * np.pi * (self.nco_hz - self.if_hz) / self.fd
        cut = self._state_machine(p_rx, f_rx, p_afc, r_afc)
        if cut is not None and cut < n:
            # El AFC terminó en 'cut': rehacer los filtros hasta ahí y continuar con el NCO corregido
            self._restore(self.front_rx, snaps[0])
            self._restore(self.front_afc, snaps[1])
            self.nco_ph = snaps[2]
            nco_new = self.nco_hz
            self.nco_hz = self._nco_before_afc
            self._run_front(self.front_rx, d[:cut], self.nco_ph)
            if self.front_afc is not None:
                self._run_front(self.front_afc, d[:cut], self.nco_ph)
            self.nco_ph = (self.nco_ph + 2.0 * np.pi * (self.nco_hz - self.if_hz) / self.fd * cut) % (2 * np.pi)
            self.nco_hz = nco_new
            self.abs_n += cut
            return cut
        self.nco_ph = (self.nco_ph + w * n) % (2.0 * np.pi)
        self.abs_n += n
        return n

    # ------------------------------------------------------------------ secuenciador
    def _rssi_windows(self, p: np.ndarray, i0: int) -> tuple[np.ndarray, np.ndarray]:
        """Muestras de RSSI (media de potencia en ventanas de Trssi) completadas desde i0. Devuelve (dB, índice fin)."""
        vals, ends = [], []
        i = i0
        need = self.n_rssi - self.rssi_cnt
        if len(p) - i >= need:
            acc = self.rssi_acc + float(np.sum(p[i:i + need]))
            vals.append(acc / self.n_rssi)
            ends.append(i + need)
            i += need
            self.rssi_acc, self.rssi_cnt = 0.0, 0
            m = (len(p) - i) // self.n_rssi
            if m:
                blk = p[i:i + m * self.n_rssi].reshape(m, self.n_rssi).mean(axis=1)
                vals.extend(blk.tolist())
                ends.extend((i + self.n_rssi * np.arange(1, m + 1)).tolist())
                i += m * self.n_rssi
        self.rssi_acc += float(np.sum(p[i:]))
        self.rssi_cnt += len(p) - i
        db = 10.0 * np.log10(np.asarray(vals, dtype=np.float64) + 1e-20)
        db = np.round(db * 2.0) / 2.0 + self.cfg.rssi_cal_db  # resolución de RssiValue: 0,5 dB
        return db, np.asarray(ends, dtype=np.int64)

    def _thr_db(self) -> float:
        return (self.floor_db if self.floor_db is not None else -200.0) + self.cfg.rssi_thresh_db

    def _state_machine(self, p_rx, f_rx, p_afc, r_afc) -> int | None:
        n = len(p_rx)
        i = 0
        while i < n:
            if self.state == self.WAIT:
                p = p_afc if self.cfg.afc else p_rx  # con AFC automático, WAIT/AGC/AFC usan RxBwAfc (§3.4.3.1)
                db, ends = self._rssi_windows(p[i:], 0)
                ends = ends + i
                if len(db) == 0:
                    return None
                if self.floor_db is None:
                    self.floor_db = float(np.median(db))
                trig = None
                for k in range(len(db)):
                    hi = db[k] > self._thr_db()
                    if not hi:
                        self.floor_db += 0.02 * (db[k] - self.floor_db)  # suelo: media exponencial fuera de ráfaga
                        self.blocked = False
                    self.last_rssi_db = float(db[k])
                    self._tr("rssi", ends[k], (float(db[k]), self._thr_db()))
                    if hi and self.rssi_prev_hi and not self.blocked:  # dos muestras seguidas (§3.4.3)
                        trig = int(ends[k])
                        self.rssi_prev_hi = False
                        break
                    self.rssi_prev_hi = hi
                if trig is None:
                    return None
                self.stats["triggers"] += 1
                self.trig_rssi_db = self.last_rssi_db
                self.rssi_acc, self.rssi_cnt = 0.0, 0
                self.state, self.until = self.AGC, trig + self.d_agc
                self._tr("state", trig, "AGC")
                i = trig
            elif self.state == self.AGC:
                if self.until >= n:
                    self.until -= n
                    return None
                i = self.until
                if self.cfg.afc:
                    self.state, self.until = self.AFC, i + self.d_afc_meas
                    self._tr("state", i, "AFC")
                    self.fei_acc, self.fei_cnt = 0j, 0
                else:
                    self._rx_start(i)
            elif self.state == self.AFC:
                j = min(n, self.until)
                self.fei_acc += complex(np.sum(r_afc[i:j]))
                self.fei_cnt += j - i
                if self.until > n:
                    self.until -= n
                    return None
                fei = float(np.angle(self.fei_acc)) * self.fd / (2.0 * np.pi)  # FEI sobre 4 bits (§3.4.14)
                self.fei_hz = round(fei / FSTEP) * FSTEP  # FeiValue en pasos de FSTEP
                self._nco_before_afc = self.nco_hz
                self.nco_hz += self.fei_hz  # AfcValue: se corrige Frf
                self.state, self.until = self.SETTLE, self.d_afc_settle
                self._tr("state", j, "SETTLE")
                self._tr("fei", j, self.fei_hz)
                return j  # las muestras siguientes deben pasar por el NCO corregido
            elif self.state == self.SETTLE:
                if self.until >= n - i:
                    self.until -= n - i
                    return None
                i += self.until
                self._rx_start(i)
            elif self.state == self.RX:
                done_at = self._rx_feed(p_rx[i:], f_rx[i:])
                if done_at is None:
                    return None
                i += done_at
                self.state = self.WAIT
                self._tr("state", i, "WAIT")
                self.rssi_acc, self.rssi_cnt, self.rssi_prev_hi = 0.0, 0, False
                if self.cfg.afc and self.cfg.afc_autoclear and self.nco_hz != 0.0:
                    # AfcAutoclearOn: la próxima trama parte de Frf sin corregir (rehacer filtros desde i)
                    self._nco_before_afc, self.nco_hz = self.nco_hz, 0.0
                    return i
        return None

    # ------------------------------------------------------------------ demodulador + sincronizador de bit
    def _rx_reset(self) -> None:
        self.buf_p = np.zeros(0)
        self.buf_s = np.zeros(0)
        self.buf_db = np.zeros(0)
        self.nb = 0.0              # inicio del bit actual dentro del buffer (muestras)
        self.n_trans = 0
        self.sps_est = self.sps    # periodo de bit estimado por el DPLL (muestras)
        self.bits_seen = 0
        self.low_bits = 0
        self.ook_peak = -200.0
        self.pk = {"state": "SYNC", "reg": 0, "chips": [], "bytes": bytearray(), "len": 0, "nbits": 0}
        self.fei_rx_acc, self.fei_rx_cnt = 0.0, 0
        self.sync_rssi = []
        self.post_zi = None

    def _rx_start(self, i: int) -> None:
        self.state = self.RX
        self._rx_reset()
        self.nb = 0.0
        self.rx_start_abs = self.abs_n + i
        self._tr("state", i, "RX")

    def _soft(self, p: np.ndarray, f: np.ndarray) -> np.ndarray:
        if not self.cfg.ook:
            # FSK: frecuencia instantánea (§3.4.11) recortada (clics de FM) y filtrada a ¼ de bit
            lim = 2.0 * max(self.cfg.fdev, 0.5 * self.br)
            k = max(1, int(self.sps / 4))
            if self.post_zi is None or len(self.post_zi) != k - 1:
                self.post_zi = np.zeros(max(0, k - 1))
            if k == 1:
                return np.clip(f, -lim, lim)
            y, self.post_zi = sps.lfilter(np.ones(k) / k, [1.0], np.clip(f, -lim, lim), zi=self.post_zi)
            return y
        # OOK: RSSI instantáneo en dB (suavizado ¼ de bit) comparado con el umbral (§3.4.12)
        k = max(1, int(self.sps / 4))
        pm = np.convolve(p, np.ones(k) / k, mode="full")[:len(p)] if k > 1 else p
        db = 10.0 * np.log10(pm + 1e-20)
        # El RSSI del chip no baja de su propio suelo de ruido: se satura en el suelo medido
        if self.floor_db is not None:
            db = np.maximum(db, self.floor_db - self.cfg.rssi_cal_db)
        return db

    def _ook_threshold(self, db_bit: np.ndarray) -> float:
        floor = (self.floor_db if self.floor_db is not None else -200.0) - self.cfg.rssi_cal_db
        fixed = floor + self.cfg.ook_fixed_db
        if self.cfg.ook_thresh_type == 0:
            return fixed
        if self.cfg.ook_thresh_type == 1:  # pico − 6 dB con decaimiento, suelo OokFixedThresh
            dec = OOK_STEP_DB[self.cfg.ook_peak_step] * OOK_DEC_PER_CHIP[self.cfg.ook_peak_dec]
            self.ook_peak = max(self.ook_peak - dec, float(np.max(db_bit)) if len(db_bit) else -200.0)
            return max(self.ook_peak - 6.0, fixed)
        return float("nan")  # media: se calcula por muestra en _rx_feed

    def _rx_feed(self, p: np.ndarray, f: np.ndarray) -> int | None:
        """Añade muestras al demodulador; devuelve el índice (en p) donde terminó la recepción o None."""
        base_len = len(self.buf_s)
        self.buf_p = np.concatenate([self.buf_p, p])
        soft_new = self._soft(p, f)
        if self.cfg.ook and self.cfg.ook_thresh_type == 2:
            fc = self.br / OOK_AVG_DIV[self.cfg.ook_avg_filt]
            a = math.exp(-2.0 * math.pi * fc / self.fd)
            if self.ook_avg_zi is None:
                self.ook_avg_zi = np.array([a * float(soft_new[0]) if len(soft_new) else 0.0])
            thr, self.ook_avg_zi = sps.lfilter([1.0 - a], [1.0, -a], soft_new, zi=self.ook_avg_zi)
            self.buf_db = np.concatenate([self.buf_db, soft_new])
            soft_new = soft_new - thr
        elif self.cfg.ook:
            self.buf_db = np.concatenate([self.buf_db, soft_new])
        self.buf_s = np.concatenate([self.buf_s, soft_new])
        if not self.cfg.ook:  # FEI informativo sobre los 4 primeros bits (preámbulo)
            n_fei = int(4 * self.sps)
            if self.fei_rx_cnt < n_fei:
                take = min(n_fei - self.fei_rx_cnt, len(f))
                self.fei_rx_acc += float(np.sum(f[:take]))
                self.fei_rx_cnt += take
        thr_lin = 10.0 ** ((self._thr_db() - self.cfg.rssi_cal_db) / 10.0)
        while self.nb + self.sps_est + 1 <= len(self.buf_s):
            S = self.sps_est
            a, b = self.nb, self.nb + S
            ia, ib = int(math.ceil(a)), int(math.ceil(b))
            if self.cfg.ook and self.cfg.ook_thresh_type != 2:
                thr = self._ook_threshold(self.buf_db[ia:ib])
                seg = self.buf_db[max(0, ia - 1):ib + 1] - thr
            else:
                seg = self.buf_s[max(0, ia - 1):ib + 1]
            off = ia - 1 if ia > 0 else 0
            # Decisión: integra y descarga sobre el bit (FSK) / mayoría frente al umbral (OOK)
            core = seg[(ia - off):(ib - off)]
            if self.cfg.ook:
                bit = 1 if np.count_nonzero(core > 0) * 2 > len(core) else 0
            else:
                bit = 1 if float(np.sum(core)) > 0 else 0
            # DPLL de 2.º orden (PI): las transiciones corrigen la fase (kp) y el periodo de bit (ki)
            sg = seg > 0
            ch = np.flatnonzero(sg[1:] != sg[:-1])
            corr = 0.0
            if len(ch):
                kp, ki = (0.5, 0.05) if self.n_trans < 12 else (0.2, 0.02)
                used = 0
                for c in ch:
                    v0, v1 = seg[c], seg[c + 1]
                    tc = off + c + (v0 / (v0 - v1) if v0 != v1 else 0.5)
                    e = tc - a
                    if e < 0 or e >= S:  # cada transición pertenece a un único bit
                        continue
                    if e > 0.5 * S:  # más cerca de la frontera siguiente
                        e -= S
                    corr += e
                    used += 1
                    self.n_trans += 1
                e_mean = corr / max(1, used)
                corr = kp * e_mean
                if used:
                    self.sps_est = min(1.08 * self.sps, max(0.92 * self.sps, self.sps_est + ki * e_mean))
            self.nb = b + corr
            self._tr("bit", 0, (bit, corr / S, self.sps / self.sps_est - 1.0))
            # RSSI del bit para la detección de caída de señal
            pb = float(np.mean(self.buf_p[ia:ib])) if ib > ia else 0.0
            self.low_bits = self.low_bits + 1 if pb < thr_lin else 0
            self.bits_seen += 1
            ev = self._packet_bit(bit, pb)
            consumed = ib - base_len
            if ev == "done":
                return max(0, consumed)
            if self.pk["state"] == "SYNC":
                if self.low_bits >= 16 or self.bits_seen >= self.cfg.rx_timeout_bits:
                    if self.bits_seen >= self.cfg.rx_timeout_bits:
                        self.stats["timeouts"] += 1
                        self.blocked = True  # no re-disparar hasta que el RSSI baje (portadora continua)
                    return max(0, consumed)
        # Recortar el buffer (mantener una muestra antes del bit actual)
        cut = max(0, int(self.nb) - 2)
        if cut:
            self.buf_s, self.buf_p = self.buf_s[cut:], self.buf_p[cut:]
            if self.cfg.ook:
                self.buf_db = self.buf_db[cut:]
            self.nb -= cut
        return None

    # ------------------------------------------------------------------ motor de paquetes
    def _packet_bit(self, bit: int, p_bit: float) -> str | None:
        pk = self.pk
        cfg = self.cfg
        if pk["state"] == "SYNC":
            nbits = 8 * len(cfg.sync)
            pk["reg"] = ((pk["reg"] << 1) | bit) & ((1 << nbits) - 1)
            self.sync_rssi.append(p_bit)
            if len(self.sync_rssi) > nbits:
                self.sync_rssi.pop(0)
            if self.bits_seen >= nbits:
                errs = bin(pk["reg"] ^ int.from_bytes(cfg.sync, "big")).count("1")
                if errs <= cfg.sync_tol:  # SyncAddressMatch (§5.2.3)
                    self.stats["syncs"] += 1
                    pk.update(state="DATA", chips=[], bytes=bytearray(), len=0, nbits=0, sync_errs=errs)
                    pk["rssi_db"] = 10.0 * math.log10(np.mean(self.sync_rssi) + 1e-20) + cfg.rssi_cal_db
            return None
        # Datos tras el sync: Manchester (2 chips por bit) y/o whitening por byte
        if cfg.dc_free == 1:
            pk["chips"].append(bit)
            if len(pk["chips"]) < 2:
                return None
            bit = pk["chips"][0]  # '1' = 10, '0' = 01 (§5.5.8.1)
            pk["chips"] = []
        pk["nbits"] += 1
        cur = pk.setdefault("cur", 0)
        pk["cur"] = ((cur << 1) | bit) & 0xFF
        if pk["nbits"] % 8:
            return None
        byte = pk["cur"]
        k = len(pk["bytes"])
        if cfg.dc_free == 2:
            byte ^= int(PN9[k]) if k < len(PN9) else 0
        pk["bytes"].append(byte)
        if k == 0:
            L = byte
            if L == 0 or L > cfg.payload_max:  # longitud mayor que PayloadLength: se descarta (§5.5.4)
                self.stats["len_drop"] += 1
                self._emit(ok=False, reason=f"BAD_LEN ({L})")
                return "done"
            pk["len"] = L
            return None
        if len(pk["bytes"]) == 1 + pk["len"] + 2:
            body = bytes(pk["bytes"][: 1 + pk["len"]])
            crc_rx = (pk["bytes"][-2] << 8) | pk["bytes"][-1]
            ok = crc_sx1231(body) == crc_rx
            self.stats["crc_ok" if ok else "crc_fail"] += 1
            self._emit(ok=ok, reason="OK" if ok else "CRC_ERROR")
            return "done"
        return None

    def _emit(self, ok: bool, reason: str) -> None:
        pk = self.pk
        b = bytes(pk["bytes"])
        L = pk["len"]
        fei = self.fei_hz if self.cfg.afc else (self.fei_rx_acc / self.fei_rx_cnt if self.fei_rx_cnt else 0.0)
        self.emit({
            "ok": ok,
            "reason": reason,
            "length": L,
            "to": b[1] if len(b) > 1 else None,
            "from": b[2] if len(b) > 2 else None,
            "ctl": b[3] if len(b) > 3 else None,
            "payload": b[4:1 + L] if len(b) > 4 else b"",
            "raw": b,
            "rssi_db": pk.get("rssi_db", self.trig_rssi_db if hasattr(self, "trig_rssi_db") else -120.0),
            "floor_db": (self.floor_db or -120.0) + self.cfg.rssi_cal_db,
            "fei_hz": fei,
            "afc_hz": self.nco_hz,
            "sync_errs": pk.get("sync_errs", 0),
            "t_abs": self.abs_n / self.fd,
        })

    # ------------------------------------------------------------------ diagnóstico
    def status(self) -> dict[str, Any]:
        return {
            "state": self.STATE_NAMES[self.state],
            "rxbw_hz": round(self.rxbw, 1),
            "afcbw_hz": round(self.afcbw, 1),
            "dcc_hz": round(dcc_hz(self.cfg.rxbw_reg, self.cfg.ook), 1),
            "fd_hz": round(self.fd, 1),
            "decim": self.D,
            "sps": round(self.sps, 2),
            "bitrate": round(self.br, 2),
            "rssi_db": round(self.last_rssi_db, 1),
            "floor_db": round((self.floor_db or -120.0) + self.cfg.rssi_cal_db, 1),
            "thresh_db": round(self._thr_db(), 1),
            "afc_hz": round(self.nco_hz, 1),
            "fei_hz": round(self.fei_hz, 1),
            "afc": self.cfg.afc,
            "ook": self.cfg.ook,
            **self.stats,
        }
