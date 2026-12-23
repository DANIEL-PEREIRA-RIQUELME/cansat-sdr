#!/usr/bin/env python3
"""Figuras de la nota de decodificación SDR (panel_web/doc/figuras/). Se pueden borrar y regenerar.

Señales simuladas con las mismas funciones de trama y modulación que usa panel_web/sdr_receiver_gr.py.

    /usr/bin/python3 figuras.py
"""
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import sdr_receiver_gr as R  # noqa: E402

OUT = os.path.join(HERE, "figuras")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
    "legend.fontsize": 6.8, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25, "lines.linewidth": 1.1,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})
AZUL, ROJO, VERDE, GRIS, NARANJA = "#1f5fa8", "#c0392b", "#2e8b57", "#7f8c8d", "#d98c10"
W = 6.3
FS = 1.024e6
LO_OFF = 200e3
rng = np.random.default_rng(7)


def guardar(fig, nombre):
    fig.savefig(os.path.join(OUT, nombre))
    plt.close(fig)
    print("  ", nombre)


def rafaga(br, fdev, bt, cfo, snr_db, pre_s=0.004, post_s=0.004, seq=42, fs=FS):
    """Trama tx_resiliencia completa + ruido, con el canal ya en +cfo Hz."""
    txt = f"CS,A,{seq:06d},{seq * 1000},0,433920,3300,man\n".encode()
    frame = R.build_lpl_frame(txt, 1, 2, 0, 100, 3)
    bits = R.bytes_to_bits(frame)
    brq = R.quantize_sx1231_bitrate(br)
    s = R.modulate_fsk(bits, fs, brq, fdev, cfo, bt)
    x = np.concatenate([np.zeros(int(pre_s * fs)), s, np.zeros(int(post_s * fs))]).astype(np.complex64)
    sigma = 10 ** (-snr_db / 20)
    x = x + sigma * (rng.standard_normal(len(x)) + 1j * rng.standard_normal(len(x))) / math.sqrt(2)
    return x.astype(np.complex64), bits, brq, int(pre_s * fs)


# ---------------------------------------------------------------------------
# 1. Espectro IQ: LO desplazado, pico DC y filtro de canal
# ---------------------------------------------------------------------------
def fig_espectro():
    x, _, _, _ = rafaga(55555, 50000, None, LO_OFF, 30, pre_s=0, post_s=0)
    x = np.tile(x, 6) + 0.08  # componente continua tipo RTL-SDR
    f, p = signal.welch(x, FS, window="blackmanharris", nperseg=1024, return_onesided=False)
    f, p = np.fft.fftshift(f), np.fft.fftshift(p)
    p_db = 10 * np.log10(p / p.max() + 1e-12)
    fc = 50000 + 55555 / 2 + 25e3
    fig, ax = plt.subplots(figsize=(W, 2.0))
    ax.plot(f / 1e3, p_db, color=AZUL, label="PSD de la trama 55k (Blackman-Harris, N = 1024)")
    ax.axvspan((LO_OFF - fc) / 1e3, (LO_OFF + fc) / 1e3, color=VERDE, alpha=0.12, label="paso del filtro de canal")
    ax.axvline(0, color=ROJO, ls="--", lw=1.1, alpha=0.8, label="pico DC del SDR (LO)")
    ax.axvline(LO_OFF / 1e3, color=GRIS, ls=":", lw=0.9)
    ax.annotate(r"$f_0$ (+200 kHz)", (LO_OFF / 1e3, -6), xytext=(270, -12), fontsize=6.8,
                arrowprops=dict(arrowstyle="->", lw=0.6, color=GRIS))
    ax.set_xlim(-512, 512)
    ax.set_ylim(-75, 3)
    ax.set_xlabel("frecuencia respecto al LO (kHz)")
    ax.set_ylabel("dB (rel.)")
    ax.legend(loc="upper left", frameon=False)
    guardar(fig, "espectro_lo.pdf")


# ---------------------------------------------------------------------------
# 2. Detector de ráfagas (1k2: trama más larga que la ventana del suelo)
# ---------------------------------------------------------------------------
def fig_deteccion():
    fs = 102.4e3  # basta para la envolvente; misma lógica a fs/10
    x, _, brq, _ = rafaga(1200, 50000, None, 0, 18, pre_s=0.12, post_s=0.12, fs=fs)
    L = int(fs * 2.5e-4)
    p = np.array([np.mean(np.abs(x[i:i + L]) ** 2) for i in range(0, len(x) - L, L)])
    t = np.arange(len(p)) * 2.5e-4 * 1e3
    gamma = 10 ** (10 / 10)
    floor = np.percentile(p[:400], 15)
    above = np.flatnonzero(p > gamma * floor)
    t_on, t_off = t[above[0]], t[above[-1]] + 16 / brq * 1e3
    fig, ax = plt.subplots(figsize=(W, 2.0))
    ax.semilogy(t, p, color=AZUL, lw=0.7, label=r"$P_m$ (bloques de 250 µs)")
    ax.axhline(floor, color=GRIS, ls="--", lw=0.9, label=r"suelo $\hat N$ (percentil 15, congelado en ráfaga)")
    ax.axhline(gamma * floor, color=ROJO, lw=0.9, label=r"inicio: $\gamma\hat N$ (+10 dB)")
    ax.axhline(0.45 * gamma * floor, color=NARANJA, lw=0.9, label=r"fin: $0{,}45\,\gamma\hat N$ durante 16 bits")
    ax.axvspan(t_on, t_off, color=VERDE, alpha=0.10, label="ráfaga entregada al decodificador")
    ax.set_xlabel("tiempo (ms)")
    ax.set_ylabel("potencia (lineal)")
    ax.set_xlim(t[0], t[-1])
    ax.legend(loc="center right", frameon=False, fontsize=6.3)
    guardar(fig, "deteccion.pdf")


# ---------------------------------------------------------------------------
# 3. Discriminador, centrado en frecuencia y muestreo de bits (55k, CFO 12 kHz)
# ---------------------------------------------------------------------------
def fig_discriminador():
    cfo = 12e3
    x, bits, brq, n0 = rafaga(55555, 50000, None, cfo, 16)
    sps = FS / brq
    fi = np.angle(x[1:] * np.conj(x[:-1])) * FS / (2 * np.pi)
    k = max(1, int(sps / 2.2))
    fil = signal.lfilter(np.ones(k) / k, 1.0, fi)
    act = fil[n0 + k:n0 + int(len(bits) * sps)]
    med = np.median(act)
    fc = 0.5 * (np.median(act[act >= med]) + np.median(act[act < med]))
    fd = 0.5 * (np.median(act[act >= med]) - np.median(act[act < med]))
    nb = 40
    t0 = n0 + k / 2 + sps / 2
    n = np.arange(n0 - int(3 * sps), int(n0 + nb * sps))
    tb = (n - n0) / sps
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(W, 2.4), gridspec_kw={"width_ratios": [3.2, 1]})
    ax.plot(tb, fi[n] / 1e3, color=GRIS, lw=0.4, alpha=0.6, label=r"$\hat f[n]$ bruto")
    ax.plot(tb, fil[n] / 1e3, color=AZUL, lw=1.0, label=r"$\tilde f[n]$ (media móvil ½ bit)")
    ax.axhline(fc / 1e3, color=ROJO, ls="--", lw=0.8, label=rf"$\hat f_c$ = {fc / 1e3:.1f} kHz")
    for s in (+1, -1):
        ax.axhline((fc + s * fd) / 1e3, color=VERDE, ls=":", lw=0.8)
    idx = (t0 + sps * np.arange(nb)).astype(int)
    ax.plot((idx - n0) / sps, fil[idx] / 1e3, "o", ms=2.3, color=NARANJA, label="instantes de decisión")
    for i in range(nb):
        ax.text(i + 0.5, (fc + 1.45 * fd) / 1e3, str(int(fil[idx[i]] > fc)), ha="center", fontsize=5.6,
                color=NARANJA)
    ax.axvspan(24, 40, color=VERDE, alpha=0.07)
    ax.text(32, (fc - 1.35 * fd) / 1e3, "sync 0x2D 0x64", ha="center", fontsize=6.3, color=VERDE)
    ax.set_xlim(-3, nb)
    ax.set_ylim((fc - 1.7 * fd) / 1e3, (fc + 1.7 * fd) / 1e3)
    ax.set_xlabel("tiempo (bits)")
    ax.set_ylabel("frecuencia (kHz)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=6, ncol=4, handlelength=1.5)
    # Búsqueda de fase
    a0 = n0 + k
    phs = np.linspace(0, sps, 16, endpoint=False)
    sc = [np.mean(np.abs(fil[(a0 + ph + sps * np.arange(48)).astype(int)] - fc)) / 1e3 for ph in phs]
    ax2.plot(phs / sps, sc, "o-", ms=2.5, color=AZUL)
    ax2.axvline(phs[int(np.argmax(sc))] / sps, color=NARANJA, ls="--", lw=0.8)
    ax2.set_xlabel(r"fase $\tau/T_b$")
    ax2.set_ylabel(r"$J(\tau)$ (kHz)")
    guardar(fig, "discriminador.pdf")


# ---------------------------------------------------------------------------
# 4. Correlación con la palabra de sincronismo
# ---------------------------------------------------------------------------
def fig_correlacion():
    txt = b"CS,A,000042,42000,0,433920,3300,man\n"
    frame = R.build_lpl_frame(txt, 1, 2, 0, 100, 3)
    bits = R.bytes_to_bits(frame).astype(float)
    bits = np.concatenate([rng.integers(0, 2, 30), bits]).astype(float)
    ref = 2 * R.bytes_to_bits(bytes([0xAA, 0x2D, 0x64])) - 1.0
    c = np.correlate(2 * bits - 1, ref, mode="valid")
    fig, ax = plt.subplots(figsize=(W, 1.8))
    ax.stem(np.arange(len(c)), c, linefmt=AZUL, markerfmt=" ", basefmt=GRIS)
    ax.axhline(22, color=ROJO, ls="--", lw=0.8, label=r"umbral $C \geq 22$ (≤ 1 bit erróneo)")
    pk = int(np.argmax(c))
    ax.annotate(f"$C = 24$ en $k = {pk}$\n(fin del preámbulo + sync)", (pk, 24), xytext=(pk + 25, 18),
                fontsize=6.8, arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.set_xlim(0, len(c))
    ax.set_ylim(-26, 28)
    ax.set_xlabel("desplazamiento $k$ (bits)")
    ax.set_ylabel("$C[k]$")
    ax.legend(loc="lower right", frameon=False)
    guardar(fig, "correlacion.pdf")


if __name__ == "__main__":
    fig_espectro()
    fig_deteccion()
    fig_discriminador()
    fig_correlacion()
