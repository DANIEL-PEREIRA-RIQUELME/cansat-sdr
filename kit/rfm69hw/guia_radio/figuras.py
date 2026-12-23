#!/usr/bin/env python3
"""Figuras y modelos 3D de la guía de la radio (kit/rfm69hw/guia_radio/figuras/).

Regla tipográfica estricta (cuerpo 9 pt → mínimo 7,0 pt en impresión física):
  - Ancho retrato exacto: W = 145 mm (5,7087 in) · medio: W_HALF = 81,2 mm (3,197 in).
  - Ancho lámina apaisada: W_LAND = 260 mm (10,2362 in).
  - Todos los PDF de Matplotlib se guardan con bbox_inches=None (escala 1:1 exacta).
  - Todos los rótulos 3D usan px_for_pt() con mínimo 7,2 pt garantizado.
"""
import json
import os
import sys
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage, signal
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(HERE, "figuras")
RES_DIR = os.path.join(ROOT, "pruebas_resiliencia", "resultados")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, "montaje_lego"))

from piezas_3d import (
    Scene3D, draw_rfm69hw, draw_placa_redonda, draw_placa_cuadrada,
    draw_antena_hilo,
)
from piezas_3d.placas import REDONDA_T, CUADRADA_T, REDONDA_U1_CTR, CUADRADA_U1_CTR

# Dimensiones físicas exactas (1:1 con LaTeX)
W_MM = 145.0
W_LAND_MM = 260.0
W = W_MM / 25.4            # 5.7087 in
W_HALF = 0.56 * W          # 3.1969 in
W_LAND = W_LAND_MM / 25.4  # 10.2362 in
PT_PER_MM = 2.83465

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 7.5,
    "axes.titlesize": 8.2,
    "axes.labelsize": 7.5,
    "legend.fontsize": 7.0,
    "xtick.labelsize": 7.0,
    "ytick.labelsize": 7.0,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.26,
    "lines.linewidth": 1.15,
    "figure.constrained_layout.use": True,
})

# Paleta coherente con AGENTS.md
AZUL, ROJO, VERDE, GRIS, NARANJA = "#2563EB", "#C81E1E", "#168C46", "#5A6478", "#BE5A0A"
MORADO, CIAN, ORO, NAVY = "#734BA0", "#0D7878", "#A06E00", "#102A4C"
RGB_ALIM, RGB_MASA, RGB_SPI, RGB_RADIO = (200, 30, 30), (25, 25, 30), (13, 120, 120), (37, 99, 235)
RGB_ANT, RGB_LIBRE, RGB_BLANCO, RGB_NAVY = (160, 110, 0), (145, 150, 160), (255, 255, 255), (16, 42, 76)
rng = np.random.default_rng(1)


def px_for_pt(pt: float, canvas_w_px: int, disp_w_mm: float) -> int:
    return max(12, int(round(pt * canvas_w_px / (disp_w_mm * PT_PER_MM))))


def fuente(tam, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for base in ("/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/TTF"):
        p = os.path.join(base, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, tam)
    return ImageFont.load_default()


def pill(d, x, y, txt, col, tam=32, anchor="c", px=10, py=6):
    f = fuente(tam, True)
    bb = d.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    w, h = tw + 2 * px, th + 2 * py
    x0 = x if anchor == "lm" else (x - w if anchor == "rm" else x - w // 2)
    y0 = y - h // 2
    d.rounded_rectangle((x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2), radius=7, fill=RGB_BLANCO)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=5, fill=col)
    d.text((x0 + px - bb[0], y0 + py - bb[1]), txt, font=f, fill=RGB_BLANCO)


def leader(d, p_pin, p_lbl, col, w=4, r=7):
    d.line([p_pin, p_lbl], fill=RGB_BLANCO, width=w + 4)
    d.line([p_pin, p_lbl], fill=col, width=w)
    px, py = p_pin
    d.ellipse((px - r, py - r, px + r, py + r), fill=RGB_BLANCO, outline=col, width=4)


def render_scene_pil(sc: Scene3D, bg="#FFFFFF"):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp = tf.name
    try:
        sc.render_png(tmp, bg=bg)
        return Image.open(tmp).convert("RGBA")
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def guardar(fig, nombre, dpi=300):
    fig.savefig(os.path.join(OUT, nombre), bbox_inches=None, dpi=dpi)
    plt.close(fig)
    print(f"   {nombre}")


def gauss_taps(bt, sps, span=4):
    t = np.arange(-span * sps / 2, span * sps / 2 + 1) / sps
    a = np.sqrt(np.log(2) / 2) / bt
    h = np.sqrt(np.pi) / a * np.exp(-(np.pi * t / a) ** 2)
    return h / h.sum()


def fsk_baseband(bits, br, fdev, fs, bt=None):
    sps = int(round(fs / br))
    nrz = np.repeat(2 * np.asarray(bits) - 1, sps).astype(float)
    if bt:
        nrz = np.convolve(nrz, gauss_taps(bt, sps), mode="same")
    phase = 2 * np.pi * fdev * np.cumsum(nrz) / fs
    return np.exp(1j * phase), nrz, sps


def psd_db(x, fs, nper=2 ** 14):
    f, p = signal.welch(x, fs, nperseg=nper, return_onesided=False, window="hann")
    f, p = np.fft.fftshift(f), np.fft.fftshift(p)
    p = 10 * np.log10(p / p.max() + 1e-15)
    return f, p


def occupied_bw(f, pdb, frac=0.99):
    p = 10 ** (pdb / 10)
    c = np.cumsum(p) / p.sum()
    return f[np.searchsorted(c, (1 - frac) / 2)], f[np.searchsorted(c, 1 - (1 - frac) / 2)]


# =============================================================================
# 1. Modelos 3D del RFM69HW y montaje en placas (sustituyen fotos reales)
# =============================================================================
def gen_rfm_3d_assets():
    # Portada 3D limpia (sin texto pequeño): RFM69HW + satélite cara B + antena
    sc_h = Scene3D(azim_deg=-28.0, elev_deg=34.0, width=1700, height=900, auto_fit=True, margin_frac=0.06)
    sc_h.push_tf(tx=-22.0, ty=0.0, tz=0.0, rz=-90.0, ry=180.0)
    draw_placa_redonda(sc_h, t=REDONDA_T)
    sc_h.pop_tf()
    sc_h.push_tf(tx=34.0, ty=-4.0, tz=1.5, rz=12.0)
    sc_h.scale_next = None
    draw_rfm69hw(sc_h)
    sc_h.pop_tf()
    sc_h.push_tf(tx=34.0, ty=-26.0, tz=1.0, rz=90.0)
    draw_antena_hilo(sc_h, length_mm=28.0, bent_foot=True)
    sc_h.pop_tf()
    render_scene_pil(sc_h, "#FFFFFF").convert("RGB").save(os.path.join(OUT, "rfm_3d_portada.png"), optimize=True)
    print("   rfm_3d_portada.png")

    # Anverso 3D limpio
    sc_a = Scene3D(azim_deg=-28.0, elev_deg=42.0, width=1080, height=780, auto_fit=True, margin_frac=0.08)
    draw_rfm69hw(sc_a)
    render_scene_pil(sc_a, "#FFFFFF").convert("RGB").save(os.path.join(OUT, "rfm_3d_anverso.png"), optimize=True)
    print("   rfm_3d_anverso.png")

    # Reverso 3D limpio (para minipage de vistas)
    sc_r = Scene3D(azim_deg=-22.0, elev_deg=44.0, width=1080, height=780, auto_fit=True, margin_frac=0.08)
    sc_r.push_tf(ry=180.0)
    draw_rfm69hw(sc_r)
    sc_r.pop_tf()
    render_scene_pil(sc_r, "#FFFFFF").convert("RGB").save(os.path.join(OUT, "rfm_3d_reverso.png"), optimize=True)
    print("   rfm_3d_reverso.png")

    # Patillaje 3D superior anotado (>= 7,2 pt a 145 mm)
    Wp, Hp = 1800, 1140
    tp = px_for_pt(7.2, Wp, W_MM)
    tt = px_for_pt(9.0, Wp, W_MM)
    Wb, Hb = 880, 680
    sc_p = Scene3D(azim_deg=-4.0, elev_deg=78.0, width=Wb, height=Hb, auto_fit=True, margin_frac=0.07)
    draw_rfm69hw(sc_p)
    im_p = render_scene_pil(sc_p, "#FFFFFF")
    out_p = Image.new("RGB", (Wp, Hp), RGB_BLANCO)
    ox, oy = (Wp - Wb) // 2, 230
    out_p.paste(im_p.convert("RGB"), (ox, oy))
    dp = ImageDraw.Draw(out_p)
    dp.text((Wp // 2, 42), "RFM69HW — Patillaje 3D superior (16 almenas SMD, paso 2,0 mm)",
            font=fuente(tt, True), fill=RGB_NAVY, anchor="mm")
    xs = [130, 340, 560, 780, 1000, 1220, 1440, 1665]
    top_l = [("a1 3,3V", RGB_ALIM), ("a2 DIO5", RGB_LIBRE), ("a3 DIO4", RGB_LIBRE), ("a4 DIO3", RGB_LIBRE),
             ("a5 DIO2", RGB_LIBRE), ("a6 DIO1", RGB_LIBRE), ("a7 DIO0", RGB_LIBRE), ("a8 RST·D3", RGB_RADIO)]
    bot_l = [("b1 GND", RGB_MASA), ("b2 ANT", RGB_ANT), ("b3 GND", RGB_MASA), ("b4 SCK", RGB_SPI),
             ("b5 MISO", RGB_SPI), ("b6 MOSI", RGB_SPI), ("b7 NSS", RGB_RADIO), ("b8 NC", RGB_LIBRE)]
    for i, (txt, col) in enumerate(top_l):
        pt = sc_p.project_point((-7.0 + 2.0 * i, +7.25, 1.0))
        pt = (int(round(pt[0] + ox)), int(round(pt[1] + oy)))
        ty = 118 if i % 2 == 0 else 190
        leader(dp, pt, (xs[i], ty + 28), col, w=3, r=7)
        pill(dp, xs[i], ty, txt, col, tam=tp, anchor="c", px=9, py=5)
    for i, (txt, col) in enumerate(bot_l):
        pt = sc_p.project_point((-7.0 + 2.0 * i, -7.25, 1.0))
        pt = (int(round(pt[0] + ox)), int(round(pt[1] + oy)))
        ty = oy + Hb + (48 if i % 2 == 0 else 124)
        leader(dp, pt, (xs[i], ty - 28), col, w=3, r=7)
        pill(dp, xs[i], ty, txt, col, tam=tp, anchor="c", px=9, py=5)
    out_p.save(os.path.join(OUT, "rfm_3d_reverso_pines.png"), optimize=True)
    print("   rfm_3d_reverso_pines.png")

    # Dónde se suelda U1 en ambas placas (lado a lado, >= 7,2 pt en 145 mm)
    W2, H2 = 1800, 960
    t2 = px_for_pt(7.2, W2, W_MM)
    tt2 = px_for_pt(9.0, W2, W_MM)
    out2 = Image.new("RGB", (W2, H2), RGB_BLANCO)
    d2 = ImageDraw.Draw(out2)
    d2.text((W2 // 2, 40), "Montaje 3D directo de la huella U1 en las dos PCB del kit",
            font=fuente(tt2, True), fill=RGB_NAVY, anchor="mm")

    sc_red = Scene3D(azim_deg=-6.0, elev_deg=68.0, width=780, height=740, auto_fit=True, margin_frac=0.06)
    sc_red.push_tf(rz=-90.0, ry=180.0)
    draw_placa_redonda(sc_red, t=REDONDA_T)
    ux, uy = REDONDA_U1_CTR
    sc_red.push_tf(tx=ux, ty=uy, tz=-1.02)
    draw_rfm69hw(sc_red)
    sc_red.pop_tf()
    p_ru = sc_red.project_point((ux, uy, -0.5))
    sc_red.pop_tf()
    im_red = render_scene_pil(sc_red, "#FFFFFF")
    out2.paste(im_red.convert("RGB"), (60, 100))
    d2.text((450, 882), "Redonda · Cara B (S13 · U1)", font=fuente(t2, True), fill=RGB_NAVY, anchor="mm")
    pill(d2, int(p_ru[0] + 60), int(p_ru[1] + 100), "U1 RFM69HW", RGB_RADIO, tam=t2, anchor="c")

    sc_cua = Scene3D(azim_deg=-6.0, elev_deg=68.0, width=780, height=740, auto_fit=True, margin_frac=0.06)
    draw_placa_cuadrada(sc_cua, t=CUADRADA_T)
    cx, cy = CUADRADA_U1_CTR
    sc_cua.push_tf(tx=cx, ty=cy, tz=CUADRADA_T + 0.02)
    draw_rfm69hw(sc_cua)
    sc_cua.pop_tf()
    p_cu = sc_cua.project_point((cx, cy, CUADRADA_T + 0.5))
    im_cua = render_scene_pil(sc_cua, "#FFFFFF")
    out2.paste(im_cua.convert("RGB"), (960, 100))
    d2.text((1350, 882), "Cuadrada · Cara A (C1 · U1)", font=fuente(t2, True), fill=RGB_NAVY, anchor="mm")
    pill(d2, int(p_cu[0] + 960), int(p_cu[1] + 100), "U1 RFM69HW", RGB_RADIO, tam=t2, anchor="c")
    out2.save(os.path.join(OUT, "rfm_3d_placas.png"), optimize=True)
    print("   rfm_3d_placas.png")

    # Arquitectura 3D anotada del RFM69HW (sustituye rfm_datasheet.jpg, >= 7,2 pt en 145 mm)
    Wa, Ha = 1800, 1020
    ta = px_for_pt(7.2, Wa, W_MM)
    tta = px_for_pt(9.0, Wa, W_MM)
    Wba, Hba = 980, 740
    sc_arch = Scene3D(azim_deg=-20.0, elev_deg=56.0, width=Wba, height=Hba, auto_fit=True, margin_frac=0.09)
    draw_rfm69hw(sc_arch)
    im_arch = render_scene_pil(sc_arch, "#FFFFFF")
    out_a = Image.new("RGB", (Wa, Ha), RGB_BLANCO)
    oxa, oya = 40, 185
    out_a.paste(im_arch.convert("RGB"), (oxa, oya))
    da = ImageDraw.Draw(out_a)
    da.text((Wa // 2, 42), "Arquitectura física 3D del módulo RFM69HW (433 MHz)",
            font=fuente(tta, True), fill=RGB_NAVY, anchor="mm")

    def PA(x, y, z=1.5):
        px, py = sc_arch.project_point((x, y, z))
        return (int(round(px + oxa)), int(round(py + oya)))

    callouts = [
        (PA(1.2, 0.9, 1.85),   "SX1231H (RF69): PLL, RX/TX y motor", RGB_RADIO),
        (PA(6.6, 0.8, 1.85),   "Cristal 32 MHz (referencia ±ppm)",   (190, 90, 10)),
        (PA(-3.2, -0.4, 1.65), "Red de adaptación RF a 50 Ω",        RGB_ANT),
        (PA(-7.6, 4.2, 1.65),  "Desacoplo VDD (picos hasta 130 mA)", RGB_ALIM),
        (PA(-5.6, -0.4, 1.65), "Conmutador RF TX/RX (PA_BOOST)",     (22, 140, 70)),
    ]
    callouts.sort(key=lambda item: item[0][1])
    for i, (pt, txt, col) in enumerate(callouts):
        ty = 230 + i * 145
        leader(da, pt, (1055, ty), col, w=4, r=8)
        pill(da, 1065, ty, txt, col, tam=ta, anchor="lm", px=11, py=7)
    out_a.save(os.path.join(OUT, "rfm_3d_arquitectura.png"), optimize=True)
    print("   rfm_3d_arquitectura.png")


# =============================================================================
# 2. Figuras teóricas existentes (1:1 exacto, >= 7,0 pt estricto)
# =============================================================================
def fig_fsk_tiempo():
    bits = [0, 1, 1, 0, 1, 0, 0, 0, 1, 1]
    br, fdev, fs = 4800, 5000, 4800 * 64
    _, nrz, sps = fsk_baseband(bits, br, fdev, fs)
    _, gss, _ = fsk_baseband(bits, br, fdev, fs, bt=0.5)
    t = np.arange(len(nrz)) / sps
    fig, ax = plt.subplots(3, 1, figsize=(W, 3.45), sharex=True, gridspec_kw={"height_ratios": [0.7, 1.25, 1.15]})
    ax[0].step(np.arange(len(bits) + 1), bits + [bits[-1]], where="post", color="k")
    for i, b in enumerate(bits):
        ax[0].text(i + 0.5, 1.24, str(b), ha="center", fontsize=7.2)
    ax[0].set_ylim(-0.3, 1.65); ax[0].set_yticks([]); ax[0].set_ylabel("Bits"); ax[0].grid(False)
    ax[1].plot(t, nrz * fdev / 1e3, color=AZUL, label="FSK: saltos bruscos")
    ax[1].plot(t, gss * fdev / 1e3, color=ROJO, label="GFSK (BT = 0,5)")
    ax[1].set_ylabel("f − f₀ (kHz)"); ax[1].legend(loc="lower right", ncol=2, frameon=False)
    ax[1].axhline(0, color=GRIS, lw=0.6)
    ax[1].text(0.08, 3.2, "+Fdev", fontsize=7.0, color=AZUL)
    fc = 2.2 * br
    ph = 2 * np.pi * np.cumsum(fc + nrz * 0.55 * fc) / fs
    ax[2].plot(t, np.cos(ph), color=AZUL, lw=0.8)
    ax[2].set_ylabel("RF (ilustr.)"); ax[2].set_yticks([])
    ax[2].set_xlabel("Tiempo (bits)")
    ax[2].text(len(bits) - 0.1, 1.15, "envolvente constante", ha="right", fontsize=7.0, color=GRIS)
    guardar(fig, "fsk_tiempo.pdf")


def fig_espectros():
    presets = [
        ("m 1k2: 1,2 kbit/s, Fdev 50 kHz (h = 83)", 1200, 50e3, None, 125e3, 300),
        ("m 55k: 55,5 kbit/s, Fdev 50 kHz (h = 1,8)", 55555, 50e3, None, 125e3, 3000),
        ("m 4k8: 4,8 kbit/s, Fdev 5 kHz, GFSK BT 0,5 (h = 2,1)", 4800, 5e3, 0.5, 41.7e3, 1200),
    ]
    fs = 1.6e6
    fig, ax = plt.subplots(3, 1, figsize=(W, 4.4), sharex=True)
    for a, (tit, br, fd, bt, rxbw, nb) in zip(ax, presets):
        fs_ = br * round(fs / br)
        x, _, _ = fsk_baseband(rng.integers(0, 2, nb), br, fd, fs_, bt)
        f, p = psd_db(x, fs_, 2 ** 15)
        a.axvspan(-rxbw / 1e3, rxbw / 1e3, color=VERDE, alpha=0.10, lw=0)
        a.plot(f / 1e3, p, color=AZUL, lw=0.9)
        a.set_ylim(-70, 4); a.set_ylabel("dB (rel.)"); a.set_title(tit, loc="left")
        a.text(rxbw / 1e3 - 3, -63, f"RX ±{rxbw / 1e3:.0f} kHz", ha="right", color=VERDE, fontsize=7.0)
        lo, hi = occupied_bw(f, p)
        a.annotate("", xy=(lo / 1e3, -6), xytext=(hi / 1e3, -6), arrowprops=dict(arrowstyle="<->", color=ROJO, lw=0.9))
        a.text(hi / 1e3 + 4, -10, f"OBW ≈ {(hi - lo) / 1e3:.0f} kHz", color=ROJO, fontsize=7.0)
    ax[-1].set_xlim(-200, 200); ax[-1].set_xlabel("f − 433,92 MHz (kHz)")
    guardar(fig, "espectros.pdf")


def fig_gfsk_vs_fsk():
    br, fd, fs = 4800, 5000, 4800 * 200
    bits = rng.integers(0, 2, 1500)
    fig, ax = plt.subplots(figsize=(W_HALF, 2.35))
    for bt, col, lab in [(None, AZUL, "FSK"), (1.0, NARANJA, "BT 1,0"),
                         (0.5, ROJO, "BT 0,5"), (0.3, VERDE, "BT 0,3")]:
        x, _, _ = fsk_baseband(bits, br, fd, fs, bt)
        f, p = psd_db(x, fs, 2 ** 15)
        ax.plot(f / 1e3, p, color=col, lw=0.9, label=lab)
    ax.set_xlim(-40, 40); ax.set_ylim(-80, 4)
    ax.set_xlabel("f − f₀ (kHz)"); ax.set_ylabel("dB (rel.)")
    ax.set_title("4,8 kbit/s, Fdev 5 kHz", loc="left")
    ax.legend(loc="upper right", frameon=False, ncol=2)
    guardar(fig, "gfsk_vs_fsk.pdf")


def fig_coexistencia():
    fs = 1.6e6
    fig, ax = plt.subplots(2, 1, figsize=(W, 3.1), sharex=True)
    for a, (tit, br, fd, bt) in zip(ax, [("m 1k2 (Fdev = 50 kHz): los tonos se pisan", 1200, 50e3, None),
                                         ("m 4k8 (Fdev = 5 kHz, GFSK): sobra canal", 4800, 5e3, 0.5)]):
        fs_ = br * round(fs / br)
        nb = 400 if br == 1200 else 1500
        x1, _, _ = fsk_baseband(rng.integers(0, 2, nb), br, fd, fs_, bt)
        x2, _, _ = fsk_baseband(rng.integers(0, 2, nb), br, fd, fs_, bt)
        n = np.arange(len(x1))
        f1, p1 = psd_db(x1 * np.exp(-2j * np.pi * 20e3 * n / fs_), fs_, 2 ** 15)
        f2, p2 = psd_db(x2 * np.exp(2j * np.pi * 80e3 * n / fs_), fs_, 2 ** 15)
        a.plot(f1 / 1e3 + 433920, p1, color=AZUL, lw=0.9, label="TX-1 (433,90 MHz)")
        a.plot(f2 / 1e3 + 433920, p2, color=ROJO, lw=0.9, label="TX-2 (434,00 MHz)")
        a.set_ylim(-60, 4); a.set_ylabel("dB (rel.)"); a.set_title(tit, loc="left")
        a.axvline(433950, color=GRIS, lw=0.7, ls=":")
    ax[0].legend(loc="upper right", ncol=2, frameon=False)
    ax[-1].set_xlim(433780, 434140)
    ax[-1].xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v / 1000:.2f}".replace(".", ",")))
    ax[-1].set_xlabel("Frecuencia (MHz)")
    guardar(fig, "coexistencia.pdf")


def fig_potencia():
    fig, ax = plt.subplots(1, 2, figsize=(W, 2.55))
    reg = np.arange(0, 32)
    for lo, hi, off, col, lab in [(-2, 13, -18, AZUL, "PA1"), (2, 17, -14, NARANJA, "PA1+PA2"),
                                  (5, 20, -11, ROJO, "Boost +20")]:
        p = reg + off
        m = (p >= lo) & (p <= hi)
        ax[0].plot(reg[m], p[m], "o-", ms=2.2, color=col, label=lab)
    ax[0].plot(reg[reg - 18 <= 13], reg[reg - 18 <= 13] - 18, ":", color=GRIS, lw=0.9, label="PA0 (RFIO)")
    ax[0].set_xlabel("OutputPower (0–31)"); ax[0].set_ylabel("Pout (dBm)")
    ax[0].legend(loc="lower right", frameon=False); ax[0].set_title("Modos del amplificador", loc="left")

    pa0 = [(-1, 16), (0, 20), (10, 33), (13, 45)]
    boost = [(17, 95), (20, 130)]
    ax[1].plot(*zip(*pa0), "o--", color=GRIS, ms=3, label="PA0 (RFIO)")
    ax[1].plot(*zip(*boost), "o-", color=ROJO, ms=3, label="PA_BOOST")
    ax[1].axhline(16, color=VERDE, lw=0.8, ls="--")
    ax[1].text(0, 22, "RX: 16 mA", color=VERDE, fontsize=7.0)
    ax[1].axvspan(10.5, 21, color=ROJO, alpha=0.07, lw=0)
    ax[1].text(15.5, 52, "> +10 dBm:\nsolo cable", color=ROJO, fontsize=7.0, ha="center")
    ax[1].set_ylim(0, 165); ax[1].legend(loc="upper left", frameon=False)
    ax[1].set_xlabel("Pout (dBm)"); ax[1].set_ylabel("Corriente (mA)")
    ax[1].set_title("Consumo TX (datasheet)", loc="left")
    guardar(fig, "potencia.pdf")


def fig_alcance():
    p = np.linspace(-2, 20, 100)
    fig, ax = plt.subplots(figsize=(W * 0.78, 2.55))
    fspl_1km = 20 * np.log10(433.92) + 32.44
    for s, col, lab in [(-105, NARANJA, "−105 dBm (38,4k)"), (-114, AZUL, "−114 dBm (4,8k)"),
                        (-118, ROJO, "−118 dBm (1,2k/5k)")]:
        ax.semilogy(p, 10 ** ((p - s - 20 - fspl_1km) / 20), color=col, label=lab)
    ax.axvline(10, color=GRIS, ls="--", lw=0.8)
    ax.text(10.4, 30, "+10 dBm\n(límite SRD)", fontsize=7.0, color=GRIS)
    ax.axvline(0, color=GRIS, ls=":", lw=0.8)
    ax.set_xlabel("Potencia transmitida (dBm)"); ax.set_ylabel("Alcance (km)")
    ax.set_title("Espacio libre, antenas 0 dBi, margen 20 dB", loc="left")
    ax.legend(loc="lower right", frameon=False)
    guardar(fig, "alcance.pdf")


def fig_tiempo_aire():
    n = np.arange(0, 62)
    fig, ax = plt.subplots(figsize=(W_HALF, 2.4))
    for br, col, lab in [(1200, ROJO, "m 1k2"), (4800, AZUL, "m 4k8"), (55555, VERDE, "m 55k")]:
        bits = (3 + 2 + 1 + 3 + n + 2) * 8
        ax.semilogy(n, bits / br * 1e3, color=col, label=lab)
    ax.set_xlabel("Carga útil N (bytes)"); ax.set_ylabel("Tiempo aire (ms)")
    ax.axvline(40, color=GRIS, ls=":", lw=0.8)
    ax.text(41.5, 2.2, "N = 40 B", fontsize=7.0, color=GRIS)
    ax.legend(loc="center right", frameon=False)
    ax.set_title("Duración de trama", loc="left")
    guardar(fig, "tiempo_aire.pdf")


def fig_iq():
    fdev = 50e3
    t = np.linspace(0, 40e-6, 800)
    fig = plt.figure(figsize=(W, 2.65))
    g = fig.add_gridspec(2, 3, width_ratios=[1.35, 1.35, 1.05])
    for fila, (sig, txt, col) in enumerate([(+1, "Bit «1»: +Fdev (Q 90° detrás)", AZUL),
                                            (-1, "Bit «0»: −Fdev (Q 90° delante)", ROJO)]):
        a = fig.add_subplot(g[fila, 0:2])
        x = np.exp(1j * 2 * np.pi * sig * fdev * t)
        a.plot(t * 1e6, x.real, color=col, label="I")
        a.plot(t * 1e6, x.imag, color=col, ls="--", label="Q")
        a.set_ylim(-1.3, 1.3); a.set_yticks([-1, 0, 1])
        a.set_title(txt, loc="left", color=col, fontsize=7.6)
        a.legend(loc="upper right", ncol=2, frameon=False)
        if fila == 1:
            a.set_xlabel("Tiempo (µs)")
        else:
            a.set_xticklabels([])
    a = fig.add_subplot(g[:, 2])
    a.set_aspect("equal"); a.grid(False)
    th = np.linspace(0, 2 * np.pi, 200)
    a.plot(np.cos(th), np.sin(th), color=GRIS, lw=0.8)
    a.axhline(0, color=GRIS, lw=0.5); a.axvline(0, color=GRIS, lw=0.5)
    a.annotate("", (np.cos(0.9), np.sin(0.9)), (0, 0), arrowprops=dict(arrowstyle="-|>", color="k", lw=1.2))
    a.annotate("", (np.cos(1.5), np.sin(1.5)), (np.cos(0.6), np.sin(0.6)),
               arrowprops=dict(arrowstyle="-|>", color=AZUL, lw=1.3, connectionstyle="arc3,rad=0.35"))
    a.annotate("", (np.cos(-0.3), np.sin(-0.3)), (np.cos(-1.2), np.sin(-1.2)),
               arrowprops=dict(arrowstyle="<|-", color=ROJO, lw=1.3, connectionstyle="arc3,rad=0.35"))
    a.text(0, 1.24, "«1»: antihorario", color=AZUL, fontsize=7.0, ha="center")
    a.text(0, -1.36, "«0»: horario", color=ROJO, fontsize=7.0, ha="center")
    a.text(1.1, 0.05, "I", fontsize=7.5); a.text(0.05, 1.05, "Q", fontsize=7.5)
    a.set_xlim(-1.3, 1.45); a.set_ylim(-1.5, 1.42); a.set_xticks([]); a.set_yticks([])
    for sp in a.spines.values():
        sp.set_visible(False)
    a.set_title("Fasor I + jQ", loc="left", fontsize=7.8)
    guardar(fig, "iq.pdf")


def fig_dcc():
    fs = 2e6
    fig, ax = plt.subplots(1, 2, figsize=(W, 2.7))
    for a, (br, fdev, rxbw, bt, err, tit) in zip(ax, [(55555, 50e3, 125e3, None, 0, "a) 55k sin error de freq."),
                                                    (4800, 5e3, 41.7e3, 0.5, 4e3, "b) 4k8 con +4 kHz error")]):
        bits = rng.integers(0, 2, 3000 if br > 10e3 else 400)
        x, _, _ = fsk_baseband(bits, br, fdev, fs, bt)
        x = x * np.exp(1j * 2 * np.pi * err * np.arange(len(x)) / fs)
        x = x + 0.25 + 0.15j + 0.003 * (rng.standard_normal(len(x)) + 1j * rng.standard_normal(len(x)))
        f, pdb = psd_db(x, fs, nper=2 ** 15)
        pdb -= np.max(pdb[np.abs(f) > 0.25 * fdev])
        a.plot(f / 1e3, pdb, color=AZUL, lw=0.8, label="señal + DC")
        for dcc, col, ls in [(0.16, NARANJA, "--"), (0.04, ROJO, "-"), (0.01, VERDE, ":")]:
            fc = dcc * rxbw
            a.plot(f / 1e3, 20 * np.log10(np.abs(f) / np.sqrt(f ** 2 + fc ** 2) + 1e-12),
                   color=col, ls=ls, lw=1.0, label=f"DCC {dcc * 100:g} %")
        lim = (2.2 * rxbw if not err else 4 * fdev) / 1e3
        a.set_xlim(-lim, lim); a.set_ylim(-50, 22)
        a.set_xlabel("Banda base (kHz)"); a.set_ylabel("dB"); a.set_title(tit, loc="left")
        a.plot([0, 0], [-50, 14], color="k", lw=1.5)
        a.legend(loc="lower right", fontsize=7.0, frameon=False)
    guardar(fig, "dcc.pdf")


def fig_agc():
    rxbw = 125e3
    ref = -174 + 7 + 8 + 10 * np.log10(2 * rxbw) + 5
    umbr = np.cumsum([ref, 16, 7, 11, 9, 11])
    gan = [0, -6, -12, -24, -36, -48]
    fig, ax = plt.subplots(figsize=(W, 2.45))
    pin = np.linspace(-125, -20, 600)
    g = np.array([gan[np.searchsorted(umbr[1:], p)] for p in pin])
    ax.plot(pin, g, color=AZUL, lw=1.5)
    for i, u in enumerate(umbr):
        ax.axvline(u, color=GRIS, lw=0.6, ls=":")
        ax.text(u, 3.0, f"{u:.0f}", fontsize=7.0, color=GRIS, ha="center", va="bottom")
    lims = [-125] + list(umbr[1:]) + [-20]
    for i in range(6):
        xm = (max(lims[i], -125) + lims[i + 1]) / 2
        ax.text(xm, gan[i] - 8.5, f"G{i + 1}", ha="center", fontsize=7.2, color=AZUL, fontweight="bold")
    ax.axvline(-110, color=ROJO, lw=0.9, ls="--")
    ax.axvspan(-125, -110, color=ROJO, alpha=0.07, lw=0)
    ax.text(-117.5, -45, "WAIT\n(<−110)", fontsize=7.0, color=ROJO, ha="center")
    ax.set_ylim(-60, 14); ax.set_xlim(-125, -20)
    ax.set_xlabel("Potencia entrada (dBm)"); ax.set_ylabel("Ganancia LNA (dB)")
    ax.set_title(f"AGC con RxBw = 125 kHz (ref. {ref:.0f} dBm · RssiThresh = −110 dBm)", loc="left")
    guardar(fig, "agc.pdf")


def fig_demod():
    br, fdev, fs = 4800, 5e3, 480e3
    bits = np.array([1, 0, 1, 0, 1, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 1])
    x, _, _ = fsk_baseband(np.concatenate([bits, [0, 1, 1]]), br, fdev, fs, bt=0.5)
    x = x + 0.35 * (rng.standard_normal(len(x)) + 1j * rng.standard_normal(len(x)))
    xf = np.roll(signal.lfilter(signal.firwin(81, 15e3, fs=fs), 1, x), -40)
    fase = np.unwrap(np.angle(xf))
    finst = np.roll(signal.lfilter(np.ones(40) / 40, 1, np.diff(fase) * fs / (2 * np.pi)), -20)
    t = np.arange(len(finst)) / fs * 1e3
    fig, ax = plt.subplots(3, 1, figsize=(W, 3.45), sharex=True)
    ax[0].plot(np.arange(len(x)) / fs * 1e3, xf.real, color=AZUL, lw=0.7, label="I")
    ax[0].plot(np.arange(len(x)) / fs * 1e3, xf.imag, color=ROJO, lw=0.7, label="Q")
    ax[0].set_ylabel("I, Q"); ax[0].legend(loc="upper right", ncol=2, frameon=False)
    ax[0].set_title("1) Muestras I/Q filtradas (con ruido)", loc="left")
    ax[1].plot(np.arange(len(fase)) / fs * 1e3, fase, color=VERDE)
    ax[1].set_ylabel("Fase (rad)"); ax[1].set_title("2) Fase CORDIC", loc="left")
    ax[2].plot(t, finst / 1e3, color=AZUL, lw=1.0)
    ax[2].axhline(0, color="k", lw=0.6)
    ax[2].axhline(fdev / 1e3, color=GRIS, ls="--", lw=0.6); ax[2].axhline(-fdev / 1e3, color=GRIS, ls="--", lw=0.6)
    centros = (np.arange(len(bits)) + 0.5) / br * 1e3
    vals = np.interp(centros, t, finst / 1e3)
    ax[2].plot(centros, vals, "o", color=NARANJA, ms=3.5, zorder=5)
    for c, v in zip(centros, vals):
        ax[2].text(c, 8.2, "1" if v > 0 else "0", ha="center", fontsize=7.0, color=NARANJA, fontweight="bold")
    ax[2].set_ylim(-10, 11.2); ax[2].set_ylabel("f (kHz)"); ax[2].set_xlabel("Tiempo (ms)")
    ax[2].set_title("3) Frecuencia instantánea y decisión en centro de bit", loc="left")
    ax[2].set_xlim(0, len(bits) / br * 1e3)
    guardar(fig, "demod.pdf")


# =============================================================================
# 3. NUEVAS gráficas experimentales 2D desde JSON reales
# =============================================================================
def _load_json(substr):
    for d in sorted(os.listdir(RES_DIR)):
        if substr in d:
            p = os.path.join(RES_DIR, d)
            for f in os.listdir(p):
                if f.endswith("_resumen.json"):
                    return json.load(open(os.path.join(p, f))), p
    raise FileNotFoundError(substr)


def fig_res_r01():
    j0, _ = _load_json("R01_bw_max_lineal")
    j15, _ = _load_json("R01_bw_max_fc433820k_fs2400k_g15")
    labels = ["4k8\nGFSK", "1k2\nFSK", "55k\nFSK", "100k\nFSK", "150k\nFSK", "250k\nFSK", "300k\nFSK"]
    x = np.arange(len(labels))
    obw0 = [s["obw99_hz"] / 1e3 for s in j0["steps"]]
    bw20 = [s["bw20_hz"] / 1e3 for s in j0["steps"]]
    car  = [s["carson_hz"] / 1e3 for s in j0["steps"]]
    obw15 = [s["obw99_hz"] / 1e3 for s in j15["steps"]]
    snr0 = [s["snr_db"] for s in j0["steps"]]
    snr15 = [s["snr_db"] for s in j15["steps"]]
    duty = [s["duty"] * 100 for s in j0["steps"]]

    fig, ax = plt.subplots(1, 2, figsize=(W, 2.95))
    w = 0.27
    ax[0].bar(x - w, car, w, color=GRIS, alpha=0.8, label="Carson teórico")
    ax[0].bar(x, obw0, w, color=AZUL, label="OBW 99 % (0 dB)")
    ax[0].bar(x + w, obw15, w, color=ROJO, alpha=0.82, label="OBW (15 dB sat.)")
    ax[0].plot(x, bw20, "o--", color=VERDE, ms=3.5, lw=1.0, label="−20 dB (0 dB)")
    ax[0].set_xticks(x); ax[0].set_xticklabels(labels)
    ax[0].set_ylabel("Ancho de banda (kHz)")
    ax[0].set_title("a) R01: OBW medido frente a Carson", loc="left")
    ax[0].legend(loc="upper left", frameon=False)

    ax[1].plot(x, snr0, "o-", color=AZUL, ms=4, label="SNR 0 dB lineal")
    ax[1].plot(x, snr15, "s--", color=ROJO, ms=3.8, label="SNR 15 dB sat.")
    ax[1].set_xticks(x); ax[1].set_xticklabels(labels)
    ax[1].set_ylabel("SNR (dB)", color=AZUL)
    ax[1].set_ylim(20, 72)
    ax2 = ax[1].twinx()
    ax2.bar(x, duty, 0.36, color=NARANJA, alpha=0.22, label="Duty (%)")
    ax2.set_ylabel("Ciclo de trabajo (%)", color=NARANJA)
    ax2.set_ylim(0, 100); ax2.spines["top"].set_visible(False)
    ax[1].set_title("b) SNR y ciclo de trabajo real", loc="left")
    ax[1].legend(loc="lower left", frameon=False)
    guardar(fig, "res_r01_carson.pdf")


def fig_res_r09b():
    j, _ = _load_json("R09B_cruce_x_lineal")
    steps = j["steps"]
    idx = np.arange(len(steps))
    exp_a = np.linspace(433.52, 434.32, 9)
    exp_b = np.linspace(434.32, 433.52, 9)
    meas_a = [s["tx"]["A"]["measured_mhz"] + 0.02429 for s in steps]
    meas_b = [s["tx"]["B"]["measured_mhz"] + 0.02489 for s in steps]
    obw = [s["obw99_hz"] / 1e3 for s in steps]

    fig, ax = plt.subplots(1, 2, figsize=(W, 2.85))
    ax[0].axvspan(2.6, 5.4, color=NARANJA, alpha=0.10, lw=0, label="solape ≤ 200 kHz")
    ax[0].plot(idx, exp_a, "--", color=AZUL, alpha=0.55)
    ax[0].plot(idx, exp_b, "--", color=ROJO, alpha=0.55)
    ax[0].plot(idx, meas_a, "o-", color=AZUL, ms=4, label="TX-A (+100,0 kHz)")
    ax[0].plot(idx, meas_b, "s-", color=ROJO, ms=3.8, label="TX-B (−99,9 kHz)")
    ax[0].set_xticks(idx); ax[0].set_xticklabels([f"S{i}" for i in idx])
    ax[0].set_ylabel("Frecuencia (MHz, sin offset SDR)")
    ax[0].set_title("a) R09B: trayectorias TX-A y TX-B", loc="left")
    ax[0].legend(loc="upper right", frameon=False, fontsize=7.0)

    ax[1].plot(idx, obw, "o-", color=CIAN, ms=4.5, lw=1.4, label="OBW 99 % conjunto")
    ax[1].axhline(216.8, color=GRIS, ls=":", lw=0.9, label="1 TX 55k (217 kHz)")
    ax[1].set_xticks(idx); ax[1].set_xticklabels([f"S{i}" for i in idx])
    ax[1].set_ylabel("OBW 99 % (kHz)")
    ax[1].set_ylim(0, 1120)
    ax[1].set_title("b) Contracción simétrica en S4", loc="left")
    ax[1].legend(loc="lower right", frameon=False)
    guardar(fig, "res_r09b_cruce.pdf")


def fig_res_r09c():
    j15, _ = _load_json("R09C_fhss_rapido")
    hops = j15["hops"]["hops"]
    freqs = [h["expected_mhz"] for h in hops]
    chs = [int(round((f - 433.52) / 0.10)) for f in freqs]
    colls = [bool(h["collision"]) for h in hops]
    counts = np.bincount(chs, minlength=8)

    fig, ax = plt.subplots(1, 2, figsize=(W, 2.75), gridspec_kw={"width_ratios": [1.45, 1.0]})
    n_show = 60
    t_s = np.arange(n_show) * 0.2
    ax[0].axhline(433.92, color=ROJO, lw=1.1, ls="--", alpha=0.8, label="TX-A fijo (ch. 4)")
    ax[0].step(t_s, freqs[:n_show], where="post", color=AZUL, lw=0.9, alpha=0.8)
    for k in range(n_show):
        c = ROJO if colls[k] else VERDE
        ax[0].plot(t_s[k], freqs[k], "o", color=c, ms=3.2 if colls[k] else 2.5)
    ax[0].set_xlabel("Tiempo (s, primeros 60 saltos)")
    ax[0].set_ylabel("Frecuencia (MHz)")
    ax[0].set_title("a) Secuencia LFSR real (R09C, 200 saltos)", loc="left")
    ax[0].legend(loc="lower right", frameon=False)

    ch_idx = np.arange(8)
    bar_cols = [ROJO if i == 4 else AZUL for i in ch_idx]
    ax[1].bar(ch_idx, counts, color=bar_cols, alpha=0.88)
    ax[1].axhline(25.0, color=GRIS, ls="--", lw=0.9, label="uniforme (25 = 12,5 %)")
    for i, c in enumerate(counts):
        ax[1].text(i, c + 0.8, str(c), ha="center", va="bottom", fontsize=7.0)
    ax[1].set_xticks(ch_idx); ax[1].set_xticklabels([f"C{i}" for i in ch_idx])
    ax[1].set_ylim(0, 42); ax[1].set_ylabel("Saltos (total = 200)")
    ax[1].set_title("b) Ocupación (C4: 17 %)", loc="left")
    ax[1].legend(loc="upper left", frameon=False)
    guardar(fig, "res_r09c_fhss.pdf")


# =============================================================================
# 4. NUEVOS Espectrogramas 3D (simulación física + reconstrucción REAL RTL-SDR)
# =============================================================================
def fig_espec3d_modulacion():
    """Lámina apaisada: 3 espectrogramas 3D físicos comparando 4k8 GFSK, 55k FSK y 1k2 FSK."""
    fig = plt.figure(figsize=(W_LAND, 5.2), constrained_layout=False)
    configs = [
        ("a) m 4k8 GFSK (BT = 0,5)\nOBW real ≈ 14 kHz (ideal R12)", 4800, 5e3, 0.5, 48e3, 256, 200, (-22, 22)),
        ("b) m 55k FSK rectangular\nOBW real ≈ 217 kHz (lóbulos anchos)", 55555, 50e3, None, 480e3, 512, 320, (-200, 200)),
        ("c) m 1k2 FSK (h = 83)\nDos tonos discretos a ±50 kHz", 1200, 50e3, None, 320e3, 512, 240, (-110, 110)),
    ]
    for i, (tit, br, fd, bt, fs, nper, nbits, xlim) in enumerate(configs):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        bits = np.concatenate([[1, 0] * 12, rng.integers(0, 2, nbits)])
        x, _, _ = fsk_baseband(bits, br, fd, fs, bt)
        x = x + 0.015 * (rng.standard_normal(len(x)) + 1j * rng.standard_normal(len(x)))
        f, t, S = signal.spectrogram(x, fs, window="hann", nperseg=nper,
                                     noverlap=int(nper * 0.75), return_onesided=False)
        f, S = np.fft.fftshift(f), np.fft.fftshift(S, axes=0)
        SdB = 10 * np.log10(S + 1e-12)
        SdB -= SdB.max()
        SdB = np.clip(SdB, -55, 0)
        mask = (f / 1e3 >= xlim[0]) & (f / 1e3 <= xlim[1])
        fm = f[mask] / 1e3
        Sm = SdB[mask, :]
        step_f = max(1, len(fm) // 95)
        step_t = max(1, len(t) // 75)
        FF, TT = np.meshgrid(fm[::step_f], t[::step_t] * 1e3)
        ZZ = Sm[::step_f, ::step_t].T
        ax.plot_surface(FF, TT, ZZ, cmap="inferno", vmin=-55, vmax=0,
                        linewidth=0, antialiased=True, rstride=1, cstride=1, rasterized=True)
        ax.set_xlabel("f − f₀ (kHz)", labelpad=6)
        if i == 1:
            ax.set_xticks([-200, -100, 0, 100, 200])
        elif i == 2:
            ax.set_xticks([-100, -50, 0, 50, 100])
        ax.set_ylabel("Tiempo (ms)", labelpad=6)
        ax.set_zlabel("PSD (dB)" if i == 2 else "", labelpad=6)
        ax.set_zlim(-55, 2)
        ax.view_init(elev=30, azim=-58)
        ax.set_box_aspect(None, zoom=0.80)
        ax.set_title(tit, pad=6, fontsize=8.0)
        ax.tick_params(labelsize=7.0, pad=2)
    fig.subplots_adjust(left=0.02, right=0.94, bottom=0.06, top=0.84, wspace=0.14)
    fig.suptitle("Simulación física SX1231H: espectrogramas 3D comparando conformado gaussiano y FSK rectangular",
                 fontsize=9.2, fontweight="bold", color=NAVY, y=0.96)
    guardar(fig, "espec3d_modulacion.pdf", dpi=240)


def _extract_waterfall_dbfs(wpath: str, vmin_db: float, vmax_db: float, n_f=140, n_t=110):
    """Reconstruye la matriz dBFS real desde un PNG inferno de analizar_resiliencia.py."""
    arr = np.asarray(Image.open(wpath).convert("RGB"))
    non_white = (arr < 245).any(axis=2)
    ys = np.where(non_white.mean(axis=1) > 0.6)[0]
    xs = np.where(non_white.mean(axis=0) > 0.6)[0]
    gaps = np.where(np.diff(xs) > 5)[0]
    x0, x1 = xs[0], xs[gaps[0]] if len(gaps) else xs[-1]
    y0, y1 = ys[0], ys[-1]
    crop = arr[y0 + 2:y1 - 1, x0 + 2:x1 - 1]

    lut = (matplotlib.colormaps["inferno"](np.linspace(0, 1, 256))[:, :3] * 255.0).astype(np.float64)
    tree = cKDTree(lut)
    dists, idxs = tree.query(crop.reshape(-1, 3).astype(np.float64))
    dists = dists.reshape(crop.shape[:2])
    idxs = idxs.reshape(crop.shape[:2]).astype(np.float64)

    # Enmascarar líneas blancas discontinuas / cajas de texto (distancia al LUT inferno > 20)
    mask_bad = dists > 20.0
    if mask_bad.any():
        filled = idxs.copy()
        med = ndimage.median_filter(idxs, size=(9, 5))
        filled[mask_bad] = med[mask_bad]
        idxs = filled

    # Reducción por máximo en bloque (conserva ráfagas estrechas en 3D sin alisar picos!)
    Hc, Wc = idxs.shape
    bi = np.linspace(0, Hc, n_t + 1, dtype=int)
    bj = np.linspace(0, Wc, n_f + 1, dtype=int)
    Z = np.zeros((n_t, n_f), dtype=np.float64)
    for it in range(n_t):
        for jf in range(n_f):
            Z[it, jf] = np.percentile(idxs[bi[it]:bi[it + 1], bj[jf]:bj[jf + 1]], 96)
    Z_db = vmin_db + (Z / 255.0) * (vmax_db - vmin_db)
    return crop, Z_db


def fig_espec3d_r01_real():
    """Lámina apaisada: espectrograma 3D REAL de R01 (0 dB) + comparativa 2D 15 dB vs 0 dB."""
    j0, p0 = _load_json("R01_bw_max_lineal")
    j15, p15 = _load_json("R01_bw_max_fc433820k_fs2400k_g15")
    fc = j0["center_freq_hz"] / 1e6
    fs = j0["sample_rate"] / 1e6
    dur = j0["duration_s"]
    vmax = max(s["peak_maxhold_dbfs"] for s in j0["steps"]) + 1.0
    vmin = min(s["noise_floor_maxhold_dbfs"] for s in j0["steps"]) - 5.0

    crop0, Z0 = _extract_waterfall_dbfs(os.path.join(p0, "R01_waterfall.png"), vmin, vmax, n_f=150, n_t=120)
    crop15, _ = _extract_waterfall_dbfs(os.path.join(p15, "R01_waterfall.png"), -65, 2.0, n_f=120, n_t=90)
    f_rel = np.linspace(-fs / 2, fs / 2, Z0.shape[1])
    t_s = np.linspace(0, dur, Z0.shape[0])
    FF, TT = np.meshgrid(f_rel, t_s)

    fig = plt.figure(figsize=(W_LAND, 5.4), constrained_layout=False)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.48, 1.0], left=0.02, right=0.985,
                          bottom=0.08, top=0.87, wspace=0.14, hspace=0.22)

    ax3 = fig.add_subplot(gs[:, 0], projection="3d")
    surf = ax3.plot_surface(FF, TT, Z0, cmap="inferno", vmin=vmin, vmax=vmax,
                            linewidth=0, antialiased=True, rstride=1, cstride=1, rasterized=True)
    ax3.set_xlabel("f − 433,82 MHz (MHz)", labelpad=7)
    ax3.set_ylabel("Tiempo (s)", labelpad=7)
    ax3.set_zlim(vmin, vmax + 2)
    ax3.view_init(elev=32, azim=-56)
    ax3.set_box_aspect(None, zoom=0.84)
    ax3.set_title("Espectrograma 3D REAL — R01 lineal (0 dB, clip = 0,0 %)", pad=6, fontsize=8.5)
    ax3.tick_params(labelsize=7.0, pad=2)
    cb = fig.colorbar(surf, ax=ax3, shrink=0.58, pad=0.14)
    cb.set_label("Max-hold (dBFS)", fontsize=7.2)
    cb.ax.tick_params(labelsize=7.0)

    ext = [fc - fs / 2, fc + fs / 2, dur, 0]
    a1 = fig.add_subplot(gs[0, 1])
    a1.imshow(crop15, aspect="auto", extent=ext, rasterized=True)
    a1.grid(False); a1.set_xticklabels([])
    a1.set_ylabel("Tiempo (s)")
    a1.set_title("Saturado: 15 dB (clip = 28,2 %, réplicas falsas)", loc="left", color=ROJO)

    a2 = fig.add_subplot(gs[1, 1])
    a2.imshow(crop0, aspect="auto", extent=ext, rasterized=True)
    a2.grid(False)
    a2.set_xlabel("Frecuencia (MHz)"); a2.set_ylabel("Tiempo (s)")
    a2.set_title("Lineal: 0 dB (clip = 0,0 %, espectro real limpio)", loc="left", color=VERDE)

    fig.suptitle("Medida REAL con RTL-SDR (2,4 MS/s): escalera de ancho de banda R01 (S0 = 4k8 GFSK → S6 = 300k FSK)",
                 fontsize=9.2, fontweight="bold", color=NAVY, y=0.96)
    guardar(fig, "espec3d_r01_real.pdf", dpi=240)


def fig_espec3d_r09_real():
    """Lámina apaisada: espectrogramas 3D REALES de R09B (cruce en X) y R09C (FHSS 8 canales)."""
    jb, pb = _load_json("R09B_cruce_x_lineal")
    jc, pc = _load_json("R09C_fhss_lineal")

    fig = plt.figure(figsize=(W_LAND, 5.2), constrained_layout=False)
    for i, (tit, j, p, az, el) in enumerate([
        ("a) R09B REAL (0 dB): cruce frontal de 2 TX (colisión S4)", jb, pb, -58, 33),
        ("b) R09C REAL (0 dB): TX-A fijo + TX-B FHSS 8 canales", jc, pc, -54, 34),
    ]):
        wname = "R09B_waterfall.png" if i == 0 else "R09C_waterfall.png"
        fs = j["sample_rate"] / 1e6
        dur = j["duration_s"]
        vmax = max(s["peak_maxhold_dbfs"] for s in j["steps"]) + 1.0
        vmin = min(s["noise_floor_maxhold_dbfs"] for s in j["steps"]) - 5.0
        _, Z = _extract_waterfall_dbfs(os.path.join(p, wname), vmin, vmax, n_f=150, n_t=120)
        f_rel = np.linspace(-fs / 2, fs / 2, Z.shape[1])
        t_s = np.linspace(0, dur, Z.shape[0])
        FF, TT = np.meshgrid(f_rel, t_s)

        ax = fig.add_subplot(1, 2, i + 1, projection="3d")
        surf = ax.plot_surface(FF, TT, Z, cmap="inferno", vmin=vmin, vmax=vmax,
                               linewidth=0, antialiased=True, rstride=1, cstride=1, rasterized=True)
        ax.set_xlabel("f − 433,85 MHz (MHz)", labelpad=7)
        ax.set_ylabel("Tiempo (s)", labelpad=7)
        ax.set_zlim(vmin, vmax + 2)
        ax.view_init(elev=el, azim=az)
        ax.set_box_aspect(None, zoom=0.84)
        ax.set_title(tit, pad=6, fontsize=8.4)
        ax.tick_params(labelsize=7.0, pad=2)
        cb = fig.colorbar(surf, ax=ax, shrink=0.58, pad=0.14)
        cb.set_label("Max-hold (dBFS)", fontsize=7.0)
        cb.ax.tick_params(labelsize=7.0)

    fig.subplots_adjust(left=0.02, right=0.96, bottom=0.06, top=0.86, wspace=0.14)
    fig.suptitle("Medidas REALES con RTL-SDR (2,4 MS/s): coexistencia y saltos de frecuencia (0 dB, AGC OFF)",
                 fontsize=9.2, fontweight="bold", color=NAVY, y=0.96)
    guardar(fig, "espec3d_r09_real.pdf", dpi=240)


def main():
    print("=== Generando modelos 3D, gráficas 1:1 y espectrogramas 3D de guia_radio ===")
    gen_rfm_3d_assets()
    fig_fsk_tiempo()
    fig_espectros()
    fig_gfsk_vs_fsk()
    fig_coexistencia()
    fig_potencia()
    fig_alcance()
    fig_tiempo_aire()
    fig_iq()
    fig_dcc()
    fig_agc()
    fig_demod()
    fig_res_r01()
    fig_res_r09b()
    fig_res_r09c()
    fig_espec3d_modulacion()
    fig_espec3d_r01_real()
    fig_espec3d_r09_real()
    print("=== Listo ===")


if __name__ == "__main__":
    main()
