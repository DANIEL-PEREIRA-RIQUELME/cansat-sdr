#!/usr/bin/env python3
"""Figuras de la nota «Receptor SX1231H en software» (panel_web/doc/figuras/sx_*.pdf).

Todas salen del propio modelo panel_web/sx1231_sw.py con tramas tx_resiliencia simuladas.

    /usr/bin/python3 figuras_sx.py
"""
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal
from scipy.special import comb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import sdr_receiver_gr as R  # noqa: E402
import sx1231_sw as S  # noqa: E402

OUT = os.path.join(HERE, "figuras")
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
    "legend.fontsize": 6.6, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25, "lines.linewidth": 1.1,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})
AZUL, ROJO, VERDE, GRIS, NARANJA, MORADO = "#1f5fa8", "#c0392b", "#2e8b57", "#7f8c8d", "#d98c10", "#734BA0"
W = 6.3
FS = 1.024e6
C = S.Sx1231Config


def guardar(fig, nombre):
    fig.savefig(os.path.join(OUT, nombre))
    plt.close(fig)
    print("  ", nombre)


def tramas(br, fdev, bt, n, per, snr_ch_db, rxbw, cfo=0.0, ook=False, dc=0, seed=1, fs=FS, pre=3):
    """n tramas tx_resiliencia con ruido; snr_ch_db referida al ancho 2·RxBw del canal."""
    rng = np.random.default_rng(seed)
    brq = S.bitrate_real(br)
    out = []
    for seq in range(n):
        txt = f"CS,A,{seq:06d},{seq * 1000},0,433920,3300,man\n".encode()
        fr = R.build_lpl_frame(txt, 1, 2, 0, 100, pre, whitening=(dc == 2))
        if dc == 1:
            head, body = fr[:pre + 2], fr[pre + 2:]
            bb = R.bytes_to_bits(body)
            ch = np.empty(2 * len(bb), np.uint8)
            ch[0::2], ch[1::2] = bb, 1 - bb
            bits = np.concatenate([R.bytes_to_bits(head), ch])
        else:
            bits = R.bytes_to_bits(fr)
        if ook:
            sp = fs / brq
            idx = np.minimum((np.arange(int(len(bits) * sp)) / sp).astype(int), len(bits) - 1)
            iq = bits[idx].astype(np.complex64) * np.exp(2j * np.pi * cfo * np.arange(len(idx)) / fs)
        else:
            iq = R.modulate_fsk(bits, fs, brq, fdev, cfo, bt)
        g = np.zeros(max(0, int(per * fs) - len(iq)), np.complex64)
        out += [g[:len(g) // 2], iq, g[len(g) // 2:]]
    x = np.concatenate(out)
    snr_fs = snr_ch_db - 10 * math.log10(fs / (2 * rxbw))
    sigma = math.sqrt(10 ** (-snr_fs / 10))
    x = x + sigma * (rng.standard_normal(len(x)) + 1j * rng.standard_normal(len(x))) / math.sqrt(2)
    return x.astype(np.complex64)


def correr(cfg, x, trace=None, chunk=8192):
    got = []
    rx = S.Sx1231Receiver(cfg, got.append, trace)
    for i in range(0, len(x), chunk):
        rx.process(x[i:i + chunk])
    return got, rx


# ---------------------------------------------------------------------------
def fig_filtros():
    fig, axs = plt.subplots(1, 2, figsize=(W, 2.3))
    for ax, (nom, br, fd, bt, reg) in zip(axs, (("55k", 55555, 50000, None, 0x42), ("4k8", 4800, 5000, 0.5, 0x53))):
        rx = S.Sx1231Receiver(C(fs=FS, bitrate=br, fdev=fd, rxbw_reg=reg), lambda m: None)
        h = rx.front_rx.h
        f, H = signal.freqz(h, worN=4096, fs=rx.fd, whole=True)
        f = np.where(f >= rx.fd / 2, f - rx.fd, f)
        o = np.argsort(f)
        a1 = rx.front_rx.dcc_a[1].real
        _, Hd = signal.freqz([-a1, a1], [1, a1], worN=f[o], fs=rx.fd)
        x = tramas(br, fd, bt, 6, 0.02 if br > 10e3 else 0.12, 60, rx.rxbw)
        xd = S.Decimator(rx.D, FS, 1.25 * rx.rxbw)(x)
        fp, P = signal.welch(xd, rx.fd, nperseg=2048 if br > 10e3 else 4096, return_onesided=False)
        op = np.argsort(fp)
        ax.plot(fp[op] / 1e3, 10 * np.log10(P[op] / P.max() + 1e-12), color=GRIS, lw=0.8, label="PSD de la señal")
        ax.plot(f[o] / 1e3, 20 * np.log10(np.abs(H[o]) + 1e-9), color=AZUL, label=f"FIR de canal ({len(h)} coef.)")
        ax.plot(f[o] / 1e3, 20 * np.log10(np.abs(Hd) + 1e-9), color=NARANJA, lw=0.9, label="DCC")
        ax.axvline(-rx.rxbw / 1e3, color=ROJO, ls="--", lw=0.7)
        ax.axvline(rx.rxbw / 1e3, color=ROJO, ls="--", lw=0.7, label=f"±RxBw = ±{rx.rxbw / 1e3:.1f} kHz")
        ax.set_xlim(-rx.fd / 2e3, rx.fd / 2e3)
        ax.set_ylim(-70, 5)
        ax.set_title(f"{nom}: RegRxBw = 0x{reg:02X}, $f_d$ = {rx.fd / 1e3:.1f} kS/s", fontsize=7.5)
        ax.set_xlabel("frecuencia (kHz)")
        ax.legend(loc="lower center", frameon=False, fontsize=5.8)
    axs[0].set_ylabel("dB")
    guardar(fig, "sx_filtros.pdf")


def fig_dcc():
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(W, 2.1), gridspec_kw={"width_ratios": [1.3, 1]})
    rxbw = 125e3
    fd = 512e3
    f = np.logspace(1, 5.2, 600)
    for k, pct in enumerate(S.DCC_PCT):
        fc = pct / 100 * rxbw
        a1 = math.exp(-2 * math.pi * fc / fd)
        _, H = signal.freqz([a1, -a1], [1, -a1], worN=f, fs=fd)
        ax.semilogx(f, 20 * np.log10(np.abs(H)), lw=1.3 if k == 2 else 0.7,
                    color=AZUL if k == 2 else plt.cm.Greys(0.35 + 0.08 * k),
                    label=f"DccFreq={k:03b}: {fc / 1e3:g} kHz" if k in (0, 2, 4, 7) else None)
    ax.set_ylim(-30, 2)
    ax.set_xlabel("frecuencia (Hz), RxBw = 125 kHz")
    ax.set_ylabel("dB")
    ax.legend(frameon=False, loc="lower right", fontsize=5.8)
    # Efecto en el tiempo: un escalón de frecuencia (tono) de larga duración
    t = np.arange(int(2e-3 * fd)) / fd
    z = np.exp(2j * np.pi * 2e3 * t) * (t > 0.2e-3)
    for pct, col in ((4.0, AZUL), (16.0, ROJO)):
        fc = pct / 100 * rxbw
        a1 = math.exp(-2 * math.pi * fc / fd)
        y = signal.lfilter([a1, -a1], [1, -a1], z)
        ax2.plot(t * 1e3, np.abs(y), color=col, label=f"tono de 2 kHz, $f_c$ = {fc / 1e3:g} kHz")
    ax2.set_xlabel("tiempo (ms)")
    ax2.set_ylabel("|salida DCC|")
    ax2.legend(frameon=False, fontsize=5.8)
    guardar(fig, "sx_dcc.pdf")


def fig_cordic():
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(W, 2.3), gridspec_kw={"width_ratios": [1, 1.25]})
    z = 0.62 * np.exp(1j * math.radians(140))
    x, y = z.real, z.imag
    pts = [(x, y)]
    x, y = (y, -x)  # pre-rotación -90°
    pts.append((x, y))
    for i in range(8):
        d = 1.0 if y > 0 else -1.0
        x, y = x + d * y * 2 ** -i, y - d * x * 2 ** -i
        pts.append((x, y))
    pts = np.array(pts)
    ax.plot(pts[:, 0], pts[:, 1], "o-", ms=2.5, color=AZUL, lw=0.8)
    for i, (px, py) in enumerate(pts[:5]):
        ax.annotate(str(i), (px, py), xytext=(3, 3), textcoords="offset points", fontsize=6)
    ax.annotate("", (0, 0), (pts[0, 0], pts[0, 1]), arrowprops=dict(arrowstyle="<-", color=ROJO, lw=0.9))
    ax.axhline(0, color=GRIS, lw=0.6)
    ax.axvline(0, color=GRIS, lw=0.6)
    ax.set_aspect("equal")
    ax.set_xlim(-0.8, 1.15)
    ax.set_ylim(-0.75, 0.75)
    ax.set_xlabel("I")
    ax.set_ylabel("Q")
    ax.set_title("vectorización: $y \\to 0$, $x \\to K^{-1}|z|$", fontsize=7.5)
    rng = np.random.default_rng(3)
    zz = (rng.standard_normal(20000) + 1j * rng.standard_normal(20000))
    its = np.arange(2, 21)
    e_ph, e_mag = [], []
    for n in its:
        S.CORDIC_ITERS = n
        S.CORDIC_ATAN = np.array([math.atan(2.0 ** -i) for i in range(n)])
        S.CORDIC_K = float(np.prod([1.0 / math.sqrt(1.0 + 2.0 ** (-2 * i)) for i in range(n)]))
        m, ph = S.cordic_vectoring(zz)
        e_ph.append(np.max(np.abs(np.angle(np.exp(1j * (ph - np.angle(zz)))))))
        e_mag.append(np.max(np.abs(m / np.abs(zz) - 1)))
    S.CORDIC_ITERS = 16
    S.CORDIC_ATAN = np.array([math.atan(2.0 ** -i) for i in range(16)])
    S.CORDIC_K = float(np.prod([1.0 / math.sqrt(1.0 + 2.0 ** (-2 * i)) for i in range(16)]))
    ax2.semilogy(its, np.degrees(e_ph), "o-", ms=2.5, color=AZUL, label="error máx. de fase (°)")
    ax2.semilogy(its, e_mag, "s-", ms=2.3, color=NARANJA, label="error relativo máx. de módulo")
    ax2.semilogy(its, np.degrees(np.arctan(2.0 ** -(its - 1))), ":", color=GRIS, label=r"cota $\arctan 2^{-(N-1)}$")
    ax2.axvline(16, color=ROJO, ls="--", lw=0.7)
    ax2.set_xlabel("iteraciones $N$")
    ax2.legend(frameon=False, fontsize=6)
    guardar(fig, "sx_cordic.pdf")


def fig_demod():
    br, fd, reg = 4800, 5000, 0x53
    cfg = C(fs=FS, bitrate=br, fdev=fd, rxbw_reg=reg, afc=False)
    x = tramas(br, fd, 0.5, 1, 0.2, 20, S.rxbw_hz(reg), seed=4)
    rx = S.Sx1231Receiver(cfg, lambda m: None)
    d = rx.dec(x)
    p, f, _ = rx._run_front(rx.front_rx, d, 0.0)
    rx._rx_reset()
    soft = rx._soft(p, f)
    sps = rx.sps
    pm = np.convolve(p, np.ones(int(sps)) / int(sps), mode="same")
    on = np.flatnonzero(pm > 10 * np.median(pm))[0] - int(sps / 2)
    n0, n1 = on - int(2 * sps), on + int(34 * sps)
    t = (np.arange(n0, n1) - on) / sps
    fig, ax = plt.subplots(figsize=(W, 2.3))
    ax.plot(t, f[n0:n1] / 1e3, color=GRIS, lw=0.35, alpha=0.7, label="$\\Delta\\phi\\,f_d/2\\pi$ (CORDIC)")
    ax.plot(t, soft[n0:n1] / 1e3, color=AZUL, lw=1.0, label="recortada y filtrada (¼ bit)")
    ax.axhline(0, color=ROJO, lw=0.8, ls="--", label="umbral 0 Hz")
    for k in (1, -1):
        ax.axhline(k * fd / 1e3, color=VERDE, lw=0.6, ls=":")
    ax.set_ylim(-3.2 * fd / 1e3, 3.2 * fd / 1e3)
    ax.set_xlim(t[0], t[-1])
    ax.set_xlabel("tiempo (bits desde el inicio de la trama)")
    ax.set_ylabel("frecuencia (kHz)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, ncol=3, fontsize=6)
    ax.axvspan(24, 34, color=VERDE, alpha=0.07)
    ax.text(29, -2.85 * fd / 1e3, "sync 0x2D 0x64 (inicio)", ha="center", fontsize=6.3, color=VERDE)
    ax.text(12, -2.85 * fd / 1e3, "preámbulo 0xAA ×3", ha="center", fontsize=6.3, color=GRIS)
    guardar(fig, "sx_demod_fsk.pdf")


def fig_secuencia():
    br, fd, reg = 4800, 5000, 0x53
    tr = []
    cfg = C(fs=FS, bitrate=br, fdev=fd, rxbw_reg=reg, afc=True, afcbw_reg=0x81)
    x = tramas(br, fd, 0.5, 3, 0.15, 26, S.rxbw_hz(reg), cfo=6e3, seed=5)
    got, rx = correr(cfg, x, tr)
    rs = [(t, v) for t, k, v in tr if k == "rssi"]
    st = [(t, v) for t, k, v in tr if k == "state"]
    t_agc = [t for t, v in st if v == "AGC"][-1]
    t0 = t_agc - 2e-3
    t1 = t_agc + 9e-3
    fig, ax = plt.subplots(figsize=(W, 2.3))
    tt = np.array([t for t, _ in rs])
    db = np.array([v[0] for _, v in rs])
    th = np.array([v[1] for _, v in rs])
    m = (tt > t0) & (tt < t1)
    ax.step((tt[m] - t_agc) * 1e3, db[m], where="post", color=AZUL, lw=0.8, label="RSSI (pasos de 0,5 dB, ventana $T_{rssi}$)")
    ax.step((tt[m] - t_agc) * 1e3, th[m], where="post", color=ROJO, lw=0.8, ls="--", label="RssiThreshold (suelo + 10 dB)")
    cols = {"AGC": NARANJA, "AFC": MORADO, "SETTLE": GRIS, "RX": VERDE}
    seq = [(t, v) for t, v in st if t0 < t < t1]
    for (ta, va), (tb, _) in zip(seq, seq[1:] + [(t1, None)]):
        if va in cols:
            ax.axvspan((ta - t_agc) * 1e3, (tb - t_agc) * 1e3, color=cols[va], alpha=0.15)
            ax.text(((ta + min(tb, t1)) / 2 - t_agc) * 1e3, db[m].max() + 4, va, ha="center", fontsize=6,
                    color=cols[va])
    for k in range(1, 9):
        ax.axvline(k * 1e3 / br * 0 + (k * 8 / br) * 1e3, color=GRIS, lw=0.3, alpha=0.5)
    ax.text(24 / br * 1e3, db[m].min() - 2.2, "fin del preámbulo (24 bits)", fontsize=6, color=GRIS, ha="center")
    ax.set_xlabel("tiempo respecto al disparo (ms)")
    ax.set_ylabel("dB (rel. a fondo de escala)")
    ax.set_ylim(db[m].min() - 3, db[m].max() + 7)
    ax.legend(loc="center right", frameon=False, fontsize=6)
    ax.set_xlim((t0 - t_agc) * 1e3, (t1 - t_agc) * 1e3)
    fei = [v for _, k, v in tr if k == "fei"]
    ax.set_title(f"4k8 con AFC, error de frecuencia simulado 6 kHz → FEI medido {fei[-1] / 1e3:.2f} kHz", fontsize=7.5)
    guardar(fig, "sx_secuencia.pdf")


def fig_arranque():
    casos = (("1k2", 1200, 50000, 0x42), ("4k8", 4800, 5000, 0x53), ("38k4", 38400, 40000, 0x4A),
             ("55k", 55555, 50000, 0x42), ("100k", 100000, 100000, 0x49), ("300k", 300000, 300000, 0x40))
    fig, ax = plt.subplots(figsize=(W, 2.2))
    labels = []
    for i, (nom, br, fd, reg) in enumerate(casos):
        brq = S.bitrate_real(br)
        for j, afc in enumerate((False, True)):
            rxbw = S.rxbw_hz(reg)
            t = S.seq_times(max(rxbw, S.rxbw_hz(0x81)) if afc else rxbw, brq)
            seg = [2 * t["Trssi"], t["Tcf"] + t["Tdcc"] + t["Trssi"]]
            if afc:
                t2 = S.seq_times(rxbw, brq)
                seg += [t["Tafc"], t["Tpllafc"] + t2["Tcf"] + t2["Tdcc"]]
            seg = np.array(seg) * brq
            y = i * 2.6 + j
            left = 0
            for k, (v, col) in enumerate(zip(seg, (AZUL, NARANJA, MORADO, GRIS))):
                ax.barh(y, v, left=left, color=col, height=0.8,
                        label=("2 muestras RSSI", "AGC: $T_{cf}+T_{dcc}+T_{rssi}$", "FEI: 4 bits",
                               "PLL + filtros tras AFC")[k] if (i == 0 and j == 1) else None)
                left += v
            ax.text(left + 0.4, y, f"{left:.1f}", va="center", fontsize=5.8)
            labels.append((y, f"{nom} {'AFC' if afc else '—'}"))
    ax.axvline(24, color=ROJO, ls="--", lw=0.9, label="preámbulo de 3 bytes (24 bits)")
    ax.set_yticks([y for y, _ in labels])
    ax.set_yticklabels([l for _, l in labels], fontsize=6)
    ax.invert_yaxis()
    ax.set_xlabel("bits consumidos tras superar el umbral RSSI")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=5.8, ncol=3)
    ax.set_xlim(0, 36)
    guardar(fig, "sx_arranque.pdf")


def fig_afc():
    br, fd, reg = 4800, 5000, 0x53
    cfos = np.arange(-30e3, 30.1e3, 5e3)
    ok_off, ok_on, ok_on1, fei_m, fei_m1 = [], [], [], [], []
    n = 8
    for c in cfos:
        x = tramas(br, fd, 0.5, n, 0.1, 16, S.rxbw_hz(reg), cfo=c, seed=int(c) % 97 + 3)
        kw = dict(fs=FS, bitrate=br, fdev=fd, rxbw_reg=reg, rssi_thresh_db=4)
        g0, _ = correr(C(afc=False, **kw), x)
        g1, _ = correr(C(afc=True, afcbw_reg=0x41, **kw), x)
        g2, _ = correr(C(afc=True, afcbw_reg=0x81, **kw), x)
        ok_off.append(sum(g["ok"] for g in g0) / n)
        ok_on.append(sum(g["ok"] for g in g1) / n)
        ok_on1.append(sum(g["ok"] for g in g2) / n)
        fei_m.append(np.median([g["afc_hz"] for g in g1]) if g1 else np.nan)
        fei_m1.append(np.median([g["afc_hz"] for g in g2]) if g2 else np.nan)
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(W, 2.2))
    w = 1.4
    ax.bar(cfos / 1e3 - w, ok_off, width=w, color=GRIS, label="AFC off")
    ax.bar(cfos / 1e3, ok_on, width=w, color=NARANJA, label="AFC, RegAfcBw 0x41 (DCC 10 kHz)")
    ax.bar(cfos / 1e3 + w, ok_on1, width=w, color=AZUL, label="AFC, RegAfcBw 0x81 (DCC 2,5 kHz)")
    ax.axvspan(-fd / 1e3, fd / 1e3, color=VERDE, alpha=0.08)
    ax.set_xlabel("error de frecuencia TX–RX (kHz)")
    ax.set_ylabel("tramas con CRC correcto")
    ax.set_title("4k8 (RxBw 41,7 kHz, $F_{dev}$ 5 kHz)", fontsize=7.5)
    ax.legend(frameon=False, fontsize=5.6, loc="lower left", bbox_to_anchor=(0, 1.08), ncol=1)
    ax.set_title("")
    ax.set_ylim(0, 1.05)
    ax2.plot(cfos / 1e3, np.array(fei_m) / 1e3, "o-", ms=3, color=NARANJA, label="AfcValue (0x41)")
    ax2.plot(cfos / 1e3, np.array(fei_m1) / 1e3, "s-", ms=2.5, color=AZUL, label="AfcValue (0x81)")
    ax2.plot(cfos / 1e3, cfos / 1e3, ":", color=GRIS, label="ideal")
    ax2.set_xlabel("error de frecuencia (kHz)")
    ax2.set_ylabel("corrección (kHz)")
    ax2.legend(frameon=False, fontsize=6)
    guardar(fig, "sx_afc.pdf")


def fig_ook():
    br = 4800
    cfg = C(fs=FS, bitrate=br, ook=True, rxbw_reg=0x53)
    x = tramas(br, 0, None, 1, 0.2, 18, S.rxbw_hz(0x53, True), ook=True, seed=8)
    rx = S.Sx1231Receiver(cfg, lambda m: None)
    d = rx.dec(x)
    p, _, _ = rx._run_front(rx.front_rx, d, 0.0)
    k = max(1, int(rx.sps / 4))
    db = 10 * np.log10(np.convolve(p, np.ones(k) / k, mode="full")[:len(p)] + 1e-20)
    floor = np.median(db[:int(0.004 * rx.fd)])
    db = np.maximum(db, floor)
    on = np.flatnonzero(db > floor + 10)[0]
    sps = rx.sps
    n0, n1 = on - int(3 * sps), on + int(60 * sps)
    nb = int((n1 - n0) / sps)
    thr_pk = []
    peak = -200.0
    fixed = floor + 6
    for b in range(nb):
        seg = db[n0 + int(b * sps): n0 + int((b + 1) * sps)]
        peak = max(peak - S.OOK_STEP_DB[0] * S.OOK_DEC_PER_CHIP[0], seg.max())
        thr_pk.append(max(peak - 6, fixed))
    a = math.exp(-2 * math.pi * br / (4 * math.pi) / rx.fd)
    avg = signal.lfilter([1 - a], [1, -a], db[n0:n1], zi=[a * db[n0]])[0]
    t = (np.arange(n0, n1) - on) / sps
    fig, ax = plt.subplots(figsize=(W, 2.2))
    ax.plot(t, db[n0:n1] - floor, color=GRIS, lw=0.6, label="RSSI instantáneo (¼ bit)")
    ax.step(np.arange(nb) + (n0 - on) / sps, np.array(thr_pk) - floor, where="post", color=ROJO, lw=1.0,
            label="umbral pico: pico − 6 dB, decae 0,5 dB/bit")
    ax.plot(t, avg - floor, color=AZUL, lw=0.9, label="umbral media ($f_c$ = BR/4π)")
    ax.axhline(6, color=NARANJA, ls="--", lw=0.8, label="OokFixedThresh = 6 dB")
    ax.set_xlim(t[0], t[-1])
    ax.set_xlabel("tiempo (bits)")
    ax.set_ylabel("dB sobre el suelo")
    ax.legend(frameon=False, fontsize=5.8, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    guardar(fig, "sx_ook.pdf")


def fig_bitsync():
    fig, ax = plt.subplots(figsize=(W, 2.0))
    for err, col in ((0.0, AZUL), (0.03, NARANJA), (-0.05, ROJO)):
        br_tx = 55555 * (1 + err)
        tr = []
        x = tramas(br_tx, 50000, None, 4, 0.02, 20, 125e3, seed=11)
        got, _ = correr(C(fs=FS), x, tr)
        bits = [v for _, k, v in tr if k == "bit"]
        # separar por trama: cada RX empieza tras un evento "state RX"
        idx = [i for i, (_, k, v) in enumerate([e for e in tr if e[1] in ("bit", "state")]) if k == "state" and v == "RX"]
        ev = [e for e in tr if e[1] in ("bit", "state")]
        for j, i0 in enumerate(idx[:3]):
            cs = []
            for e in ev[i0 + 1:]:
                if e[1] != "bit":
                    break
                cs.append(100 * e[2][2])
            ax.plot(cs, color=col, lw=0.8, alpha=0.85,
                    label=f"error de BR {err * 100:+.0f} % ({sum(g['ok'] for g in got)}/4 CRC ok)" if j == 0 else None)
    ax.set_xlim(0, 330)
    ax.set_xlabel("bit recibido")
    ax.set_ylabel("error de BR estimado (%)")
    for err, col in ((0.0, AZUL), (0.03, NARANJA), (-0.05, ROJO)):
        ax.axhline(100 * err, color=col, ls=":", lw=0.7)
    ax.legend(frameon=False, fontsize=6, loc="center right")
    guardar(fig, "sx_bitsync.pdf")


def fig_sync():
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(W, 2.1))
    n = 16
    tols = range(0, 4)
    pfa = [sum(comb(n, k) for k in range(t + 1)) / 2 ** n for t in tols]
    for br, col in ((4800, AZUL), (55555, NARANJA), (300000, ROJO)):
        ax.semilogy(list(tols), np.array(pfa) * br * 3600, "o-", ms=3, color=col, label=f"{br / 1e3:g} kbit/s")
    ax.set_xlabel("SyncTol")
    ax.set_ylabel("falsos sync por hora (ruido)")
    ax.set_xticks(list(tols))
    ax.legend(frameon=False, fontsize=6)
    p = np.logspace(-4, -0.5, 200)
    for t, col in zip(tols, (AZUL, VERDE, NARANJA, ROJO)):
        miss = 1 - sum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(t + 1))
        ax2.loglog(p, miss, color=col, label=f"SyncTol = {t}")
    ax2.set_ylim(1e-6, 1.2)
    ax2.set_xlabel("BER en el canal")
    ax2.set_ylabel("P(no detectar el sync)")
    ax2.legend(frameon=False, fontsize=6)
    guardar(fig, "sx_sync.pdf")


def fig_per():
    snrs = np.arange(0, 15, 2)
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(W, 2.3))
    casos = (("55k", 55555, 50000, None, 0x42, 24, 0.03, AZUL), ("4k8", 4800, 5000, 0.5, 0x53, 12, 0.1, NARANJA))
    for nom, br, fd, bt, reg, n, per, col in casos:
        rxbw = S.rxbw_hz(reg)
        for thr, ls in ((4, "-"), (10, "--")):
            pk, trg = [], []
            for s in snrs:
                x = tramas(br, fd, bt, n, per, s, rxbw, seed=int(s) + 100)
                g, rx = correr(C(fs=FS, bitrate=br, fdev=fd, rxbw_reg=reg, rssi_thresh_db=thr), x)
                pk.append(sum(m["ok"] for m in g) / n)
                trg.append(min(1.0, rx.stats["triggers"] / n))
            ax.plot(snrs, pk, ls, marker="o", ms=2.5, color=col, label=f"{nom}, umbral RSSI {thr} dB")
            ax2.plot(snrs, trg, ls, marker="o", ms=2.5, color=col, label=f"{nom}, {thr} dB")
        # Teoría: FSK no coherente, 47 bytes tras el sync
        ebn0 = 10 ** ((snrs + 10 * np.log10(2 * rxbw / S.bitrate_real(br))) / 10)
        ber = 0.5 * np.exp(-ebn0 / 2)
        ax.plot(snrs, (1 - ber) ** (8 * 47 + 16), ":", color=col, lw=0.9, label=f"{nom}, teoría FSK no coherente")
    ax.set_xlabel("SNR en el canal $2\\,$RxBw (dB)")
    ax.set_ylabel("fracción de tramas con CRC ok")
    ax.legend(frameon=False, fontsize=5.4, loc="lower right")
    ax2.set_xlabel("SNR en el canal (dB)")
    ax2.set_ylabel("P(disparo RSSI)")
    ax2.legend(frameon=False, fontsize=5.8, loc="lower right")
    guardar(fig, "sx_per.pdf")


if __name__ == "__main__":
    todas = [fig_filtros, fig_dcc, fig_cordic, fig_demod, fig_secuencia, fig_arranque, fig_afc, fig_ook,
             fig_bitsync, fig_sync, fig_per]
    pedir = set(sys.argv[1:])
    for fn in todas:
        if not pedir or fn.__name__[4:] in pedir:
            fn()
