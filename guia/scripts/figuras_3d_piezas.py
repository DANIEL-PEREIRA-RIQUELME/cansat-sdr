#!/usr/bin/env python3
"""Generador de figuras 3D de piezas y módulos para guia_3D.pdf (sin fotos reales).

Regla tipográfica estricta (cuerpo 9 pt → mínimo 7,0 pt en impresión física):
  - Todo texto, pastilla, etiqueta y leyenda gráfica se calcula con px_for_pt()
    respecto al ancho físico real de inserción en el PDF.
  - Láminas apaisadas: 265 × 162 mm (2650 × 1620 px → 7,0 pt = 25 px).
  - Figuras verticales a ancho completo: 145 mm (1800 px → 7,0 pt = 31 px).
  - Subfiguras \\dos (0,48\\textwidth): 69,6 mm (980 px → 7,0 pt = 35 px).

Salida: guia/img_3d/ (sin tocar guia/figuras/ ni guia/guia.pdf).
"""
import math
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_ROOT = os.path.abspath(os.path.join(HERE, "..", "img_3d"))
sys.path.insert(0, os.path.join(RAIZ, "montaje_lego"))

from piezas_3d import (
    Scene3D,
    draw_placa_redonda,
    draw_placa_cuadrada,
    draw_placa_adaptador_radio,
    draw_shield_uno,
    draw_pro_mini,
    draw_ft232rl,
    draw_arduino_uno,
    draw_cable_usb,
    draw_rfm69hw,
    draw_bmp280,
    draw_mpu6050,
    draw_hw125_sd,
    draw_zumbador,
    draw_interruptor_dpdt,
    draw_tira_macho,
    draw_pines_y_jumpers,
    draw_led_5mm,
    draw_resistencias,
    draw_pulsador_6x6,
    draw_potenciometro_10k,
    draw_antena_hilo,
    REDONDA_ANT1, REDONDA_T,
)
from piezas_3d.engine import PIN_ALIM

# Paleta oficial de pines (AGENTS.md / guia.pdf)
ALIM  = (200, 30, 30)
MASA  = (25, 25, 30)
SPI   = (13, 120, 120)
RADIO = (37, 99, 235)
I2C   = (22, 140, 70)
UART  = (90, 100, 120)
SAT   = (190, 90, 10)
ANT   = (160, 110, 0)
EXP   = (115, 75, 160)
AVISO = (180, 20, 110)
LIBRE = (145, 150, 160)
BLANCO = (255, 255, 255)
NAVY   = (16, 42, 76)
GRIS   = (72, 84, 100)

PT_PER_MM = 2.83465
W_PORTRAIT_MM = 145.0
W_HALF_MM = 145.0 * 0.48  # 69.6 mm
W_LAND_MM = 265.0

AUDIT_LOG = []


def px_for_pt(pt: float, canvas_w_px: int, disp_w_mm: float) -> int:
    return max(12, int(round(pt * canvas_w_px / (disp_w_mm * PT_PER_MM))))


def pt_of_px(px: int, canvas_w_px: int, disp_w_mm: float) -> float:
    return px * (disp_w_mm * PT_PER_MM) / canvas_w_px


def fuente(tam, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for base in ("/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/TTF"):
        p = os.path.join(base, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, tam)
    return ImageFont.load_default()


def save_out(im, rel_path, min_px=None, disp_w_mm=None):
    full = os.path.join(OUT_ROOT, rel_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    im.convert("RGB").save(full, optimize=True)
    if min_px is not None and disp_w_mm is not None:
        actual_pt = pt_of_px(min_px, im.width, disp_w_mm)
        return (rel_path, im.width, im.height, disp_w_mm, min_px, round(actual_pt, 2))
    return (rel_path, im.width, im.height, None, None, None)


def render_scene_pil(sc: Scene3D, bg="#FFFFFF"):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp = tf.name
    try:
        sc.render_png(tmp, bg=bg)
        return Image.open(tmp).convert("RGBA")
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def pill(d, x, y, txt, col, tam=26, anchor="lm", pad_x=10, pad_y=6):
    f = fuente(tam, True)
    bb = d.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    w, h = tw + 2 * pad_x, th + 2 * pad_y
    if anchor == "lm":
        x0 = x
    elif anchor == "rm":
        x0 = x - w
    else:
        x0 = x - w // 2
    y0 = y - h // 2
    d.rounded_rectangle((x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2), radius=8, fill=BLANCO)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=6, fill=col)
    d.text((x0 + pad_x - bb[0], y0 + pad_y - bb[1]), txt, font=f, fill=BLANCO)
    return (x0, y0, x0 + w, y0 + h)


def leader(d, p_pin, p_lbl, col, w=4, r=8):
    d.line([p_pin, p_lbl], fill=BLANCO, width=w + 4)
    d.line([p_pin, p_lbl], fill=col, width=w)
    px, py = p_pin
    d.ellipse((px - r, py - r, px + r, py + r), fill=BLANCO, outline=col, width=4)


# =============================================================================
# 0. Portada 3D limpia (sin texto minúsculo): kit/portada_3d.png
# =============================================================================
def gen_portada_3d():
    W, H = 1800, 960
    sc = Scene3D(azim_deg=-26.0, elev_deg=34.0, width=W, height=H, auto_fit=True, margin_frac=0.06)
    # Placa redonda satélite (izquierda)
    sc.push_tf(tx=-38.0, ty=4.0, tz=0.0, rz=12.0)
    draw_placa_redonda(sc)
    sc.pop_tf()
    # Placa cuadrada estación (derecha)
    sc.push_tf(tx=38.0, ty=4.0, tz=0.0, rz=-10.0)
    draw_placa_cuadrada(sc)
    sc.pop_tf()
    # Pro Mini delante-izquierda (sin solapar borde de la redonda)
    sc.push_tf(tx=-32.0, ty=-48.0, tz=2.0, rz=18.0)
    draw_pro_mini(sc, show_male_pins=False)
    sc.pop_tf()
    # RFM69HW primer plano centro
    sc.push_tf(tx=2.0, ty=-48.0, tz=4.0, rz=-8.0)
    draw_rfm69hw(sc)
    sc.pop_tf()
    # BMP280 y MPU-6050 delante-derecha
    sc.push_tf(tx=27.0, ty=-46.0, tz=2.0, rz=12.0)
    draw_bmp280(sc, show_male_pins=False)
    sc.pop_tf()
    sc.push_tf(tx=50.0, ty=-44.0, tz=2.0, rz=-14.0)
    draw_mpu6050(sc, show_male_pins=False)
    sc.pop_tf()
    im = render_scene_pil(sc, bg="#FFFFFF")
    return save_out(im, "kit/portada_3d.png")


# =============================================================================
# 1. Cap. 1 (APAISADA 265 × 162 mm): kit/vision_general.png (cuadrícula 5×4)
# =============================================================================
def gen_vision_general():
    pieces = [
        (1,  "Placa redonda (×2)",      lambda sc: draw_placa_redonda(sc),         -30, 38),
        (2,  "Placa cuadrada (×2)",     lambda sc: draw_placa_cuadrada(sc),        -30, 38),
        (3,  "Pro Mini 3,3 V (×2)",     lambda sc: draw_pro_mini(sc),              -32, 36),
        (4,  "FT232RL 3,3 V (×2)",      lambda sc: draw_ft232rl(sc),               -32, 36),
        (5,  "RFM69HW 433 MHz (×8)",    lambda sc: draw_rfm69hw(sc),               -32, 38),
        (6,  "GY-BMP280 (×1)",          lambda sc: draw_bmp280(sc),                -32, 36),
        (7,  "GY-521 MPU-6050 (×1)",    lambda sc: draw_mpu6050(sc),               -32, 36),
        (8,  "microSD HW-125 (×3)",     lambda sc: draw_hw125_sd(sc),              -32, 36),
        (9,  "Zumbador pasivo (×1)",    lambda sc: draw_zumbador(sc),              -34, 30),
        (10, "Interruptor DPDT (×1)",   lambda sc: draw_interruptor_dpdt(sc),      -35, 30),
        (11, "Tiras pines / jumpers",   lambda sc: draw_pines_y_jumpers(sc),       -34, 40),
        (12, "Arduino UNO R3 (×1)",     lambda sc: draw_arduino_uno(sc),           -32, 36),
        (13, "Shield didáctico (×1)",   lambda sc: draw_shield_uno(sc),            -32, 38),
        (14, "Adaptador radio (×2)",    lambda sc: draw_placa_adaptador_radio(sc), -32, 38),
        (15, "Cable USB A–B (×1)",      lambda sc: draw_cable_usb(sc),             -34, 38),
        (16, "LEDs 5 mm (×3) + RGB",    lambda sc: draw_led_5mm(sc, "red"),        -34, 26),
        (17, "Resistencias (×8)",       lambda sc: draw_resistencias(sc),          -34, 36),
        (18, "Pulsadores 6×6 (×2)",     lambda sc: draw_pulsador_6x6(sc),          -35, 34),
        (19, "Potenciómetro 10 kΩ",     lambda sc: draw_potenciometro_10k(sc),     -42, 26),
        (20, "Hilo antena* (17,3 cm)",  lambda sc: draw_antena_hilo(sc, 28.0),     -34, 24),
    ]
    W, H = 2650, 1620
    canvas = Image.new("RGB", (W, H), (247, 250, 254))
    d = ImageDraw.Draw(canvas)

    t_title = px_for_pt(10.0, W, W_LAND_MM)  # ~35 px
    t_lbl = px_for_pt(7.2, W, W_LAND_MM)     # ~25 px
    t_num = px_for_pt(7.4, W, W_LAND_MM)     # ~26 px

    # Cabecera
    d.rectangle((0, 0, W, 86), fill=NAVY)
    d.text((38, 43), "KIT CANSAT ESERO ESPAÑA — MODELADO 3D COMPLETO (20 PIEZAS)",
           font=fuente(t_title, True), fill=BLANCO, anchor="lm")
    d.text((W - 38, 43), "Solo 3,3 V · 433 MHz  (*hilo no incluido en caja)",
           font=fuente(t_lbl, False), fill=(255, 214, 60), anchor="rm")

    # Cuadrícula 5 × 4 amplia (sin barra lateral microscópica; tabla 1.1 tiene el detalle)
    cols, rows = 5, 4
    mx, my_top, my_bot = 28, 106, 26
    gap = 18
    cw = (W - 2 * mx - (cols - 1) * gap) // cols
    ch = (H - my_top - my_bot - (rows - 1) * gap) // rows

    for idx, (num, title, fn, az, el) in enumerate(pieces):
        r, c = divmod(idx, cols)
        x0 = mx + c * (cw + gap)
        y0 = my_top + r * (ch + gap)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=14,
                            fill=BLANCO, outline=(196, 214, 232), width=3)
        img_h = ch - 60
        sc = Scene3D(azim_deg=az, elev_deg=el, width=cw - 24, height=img_h, auto_fit=True, margin_frac=0.07)
        fn(sc)
        im_p = render_scene_pil(sc, bg="#FFFFFF")
        canvas.paste(im_p.convert("RGB"), (x0 + 12, y0 + 10))
        # Círculo numerado
        cx_b, cy_b = x0 + 34, y0 + 34
        d.ellipse((cx_b - 22, cy_b - 22, cx_b + 22, cy_b + 22), fill=ALIM, outline=BLANCO, width=3)
        d.text((cx_b, cy_b), str(num), font=fuente(t_num, True), fill=BLANCO, anchor="mm")
        # Pie legible >= 7,2 pt
        d.text((x0 + cw // 2, y0 + ch - 26), title, font=fuente(t_lbl, True), fill=NAVY, anchor="mm")

    return save_out(canvas, "kit/vision_general.png", min_px=t_lbl, disp_w_mm=W_LAND_MM)


# =============================================================================
# 2. Cap. 3: Pro Mini vistas 3D + diagrama promini.png (>= 7,0 pt en 145 mm)
# =============================================================================
def gen_promini_fotos():
    sc1 = Scene3D(azim_deg=-32.0, elev_deg=36.0, width=1040, height=760, auto_fit=True, margin_frac=0.07)
    draw_pro_mini(sc1, show_male_pins=False)
    save_out(render_scene_pil(sc1), "kit/pro_mini/foto.png")

    sc2 = Scene3D(azim_deg=-30.0, elev_deg=38.0, width=1040, height=760, auto_fit=True, margin_frac=0.07)
    sc2.push_tf(tx=-6.0, ry=180.0)
    draw_pro_mini(sc2, show_male_pins=False)
    sc2.pop_tf()
    sc2.push_tf(tx=+12.0, ty=0.0, tz=0.0, rz=90.0)
    draw_tira_macho(sc2, n_pins=12, pin_up=5.5, leg_down=2.8)
    sc2.pop_tf()
    sc2.push_tf(tx=+17.0, ty=0.0, tz=0.0, rz=90.0)
    draw_tira_macho(sc2, n_pins=6, pin_up=5.5, leg_down=2.8)
    sc2.pop_tf()
    return save_out(render_scene_pil(sc2), "fotos/pro_mini_2_reverso.png")


def gen_promini_pines():
    """Pro Mini 3D anotado pin a pin (>= 7,0 pt en 145 mm = 411 pt -> 31 px sobre 1800 px)."""
    W, H = 1800, 1520
    t_title = px_for_pt(9.2, W, W_PORTRAIT_MM)   # 41 px
    t_pill = px_for_pt(7.2, W, W_PORTRAIT_MM)    # 32 px

    W_b, H_b = 720, 1140
    sc = Scene3D(azim_deg=-5.0, elev_deg=78.0, width=W_b, height=H_b, auto_fit=True, margin_frac=0.06)
    draw_pro_mini(sc, show_male_pins=False)
    board_im = render_scene_pil(sc, bg="#FFFFFF")

    L_m = (W - W_b) // 2
    T_m = 92
    out = Image.new("RGB", (W, H), BLANCO)
    out.paste(board_im.convert("RGB"), (L_m, T_m))
    d = ImageDraw.Draw(out)

    d.text((W // 2, 42), "ARDUINO PRO MINI 3,3 V / 8 MHz — Patillaje 3D (S3 · SH1)",
           font=fuente(t_title, True), fill=NAVY, anchor="mm")

    def P(x, y, z=1.55):
        px, py = sc.project_point((x, y, z))
        return (int(round(px + L_m)), int(round(py + T_m)))

    ys12 = [13.97 - 2.54 * i for i in range(12)]
    left_info = [
        ("D10 · NSS radio (U1 b7)", RADIO),
        ("D11 · MOSI (SPI)", SPI),
        ("D12 · MISO (SPI)", SPI),
        ("D13 · SCK (SPI + LED)", SPI),
        ("A0 · libre", LIBRE),
        ("A1 · R2 → LED B", EXP),
        ("A2 · R3 → LED G", EXP),
        ("A3 · R1 → LED R□", EXP),
        ("VCC · 3,3 V (puente F3)", ALIM),
        ("RST · reset ATmega328P", UART),
        ("GND · masa", MASA),
        ("RAW · sin uso (solo 3,3 V)", LIBRE),
    ]
    right_info = [
        ("D9 · SERIE1 pin 1□", EXP),
        ("D8 · SERIE1 pin 2", EXP),
        ("D7 · libre (SWITCH_PIN)", LIBRE),
        ("D6 · + BZ1 pasivo", SAT),
        ("D5 · ¡RST! (solo INPUT)", AVISO),
        ("D4 · CS microSD", SAT),
        ("D3 · RESET radio (a8)", RADIO),
        ("D2 · INT MPU-6050", I2C),
        ("GND · masa", MASA),
        ("RST · unido a D5!", AVISO),
        ("RXI ← TXD (P1.3)", UART),
        ("TXO → RXD (P1.2)", UART),
    ]
    y_start = T_m + 100
    y_step = 82
    for i, (txt, col) in enumerate(left_info):
        pt = P(-7.62, ys12[i])
        ty = y_start + i * y_step
        lx = L_m - 22
        leader(d, pt, (lx, ty), col, w=3, r=7)
        pill(d, lx - 6, ty, txt, col, tam=t_pill, anchor="rm", pad_x=10, pad_y=6)
    for i, (txt, col) in enumerate(right_info):
        pt = P(+7.62, ys12[i])
        ty = y_start + i * y_step
        rx = L_m + W_b + 22
        leader(d, pt, (rx, ty), col, w=3, r=7)
        pill(d, rx + 6, ty, txt, col, tam=t_pill, anchor="lm", pad_x=10, pad_y=6)

    # A4 / A5 interior inferior (con etiquetas en zona libre inferior-derecha sobre el chip)
    p_a4, p_a5 = P(-5.08, -2.54), P(-5.08, -5.08)
    leader(d, p_a4, (L_m + W_b // 2 + 12, p_a4[1] - 46), I2C, w=4, r=7)
    pill(d, L_m + W_b // 2 + 18, p_a4[1] - 46, "A4 SDA", I2C, tam=t_pill - 1, anchor="lm", pad_x=8, pad_y=5)
    leader(d, p_a5, (L_m + W_b // 2 + 12, p_a5[1] + 46), I2C, w=4, r=7)
    pill(d, L_m + W_b // 2 + 18, p_a5[1] + 46, "A5 SCL", I2C, tam=t_pill - 1, anchor="lm", pad_x=8, pad_y=5)

    # F1..F6 abajo en 2 filas claras sin solape
    ftdi_info = [
        ("F1 GND", MASA, 0, 220),
        ("F2 GND", MASA, 1, 460),
        ("F3 VCC 3,3V", ALIM, 0, 720),
        ("F4 RXI", UART, 1, 1020),
        ("F5 TXO", UART, 0, 1270),
        ("F6 DTR=GND!", AVISO, 1, 1520),
    ]
    for i, (txt, col, row, lx_p) in enumerate(ftdi_info):
        pt = P(-6.35 + 2.54 * i, -15.24)
        ly = T_m + H_b + (95 if row == 0 else 195)
        leader(d, pt, (lx_p, ly - 28), col, w=3, r=7)
        pill(d, lx_p, ly, txt, col, tam=t_pill, anchor="c", pad_x=10, pad_y=6)

    return save_out(out, "promini.png", min_px=t_pill - 1, disp_w_mm=W_PORTRAIT_MM)


# =============================================================================
# 3. Cap. 3: ft232_pines.png (>= 7,0 pt en 145 mm)
# =============================================================================
def gen_ft232_pines():
    W, H = 1800, 1020
    t_title = px_for_pt(9.2, W, W_PORTRAIT_MM)
    t_pill = px_for_pt(7.2, W, W_PORTRAIT_MM)

    W_b, H_b = 1000, 680
    sc = Scene3D(azim_deg=-18.0, elev_deg=54.0, width=W_b, height=H_b, auto_fit=True, margin_frac=0.08)
    draw_ft232rl(sc, jumper_3v3=True)
    im = render_scene_pil(sc, bg="#FFFFFF")

    out = Image.new("RGB", (W, H), BLANCO)
    ox, oy = 40, 210
    out.paste(im.convert("RGB"), (ox, oy))
    d = ImageDraw.Draw(out)
    d.text((W // 2, 42), "ADAPTADOR USB-SERIE FT232RL (YP-05) — Pines y selector 3,3 V",
           font=fuente(t_title, True), fill=NAVY, anchor="mm")

    def P(x, y, z=5.5):
        px, py = sc.project_point((x, y, z))
        return (int(round(px + ox)), int(round(py + oy)))

    pins = [
        ("1 · GND (→ P1.6)", MASA),
        ("2 · CTS (→ P1.5 masa)", MASA),
        ("3 · VCC 3,3 V (→ P1.4)", ALIM),
        ("4 · TXD (→ P1.3 RXI)", UART),
        ("5 · RXD (← P1.2 TXO)", UART),
        ("6 · DTR ¡FUERA de P1.1□!", AVISO),
    ]
    for i, (txt, col) in enumerate(pins):
        pt = P(22.4, 6.35 - 2.54 * i, 5.5)
        tx = 1055
        ty = 260 + i * 114
        leader(d, pt, (tx - 10, ty), col, w=4, r=8)
        pill(d, tx, ty, txt, col, tam=t_pill, anchor="lm", pad_x=11, pad_y=7)

    pj = P(11.6, 1.27, 8.6)
    d.rounded_rectangle((pj[0] - 46, pj[1] - 34, pj[0] + 46, pj[1] + 34), radius=8, outline=ALIM, width=5)
    leader(d, (pj[0], pj[1] - 34), (pj[0], 178), ALIM, w=4, r=7)
    pill(d, pj[0], 140, "JUMPER: SIEMPRE en 3,3 V", ALIM, tam=t_pill, anchor="c", pad_x=12, pad_y=7)

    return save_out(out, "ft232_pines.png", min_px=t_pill, disp_w_mm=W_PORTRAIT_MM)


# =============================================================================
# 4. Cap. 4: RFM69HW frontal + patillaje superior 3D + reverso 3D + ANT1 3D
# =============================================================================
def gen_rfm69_figs():
    # Frontal limpia (usada en \dos)
    sc_f = Scene3D(azim_deg=-30.0, elev_deg=38.0, width=1020, height=760, auto_fit=True, margin_frac=0.08)
    draw_rfm69hw(sc_f)
    save_out(render_scene_pil(sc_f), "kit/rfm69hw/foto.png")

    # Vista superior 3D anotada (>= 7,0 pt en subfigura \dos de 69,6 mm -> 35 px en 980 px?
    # Para que se lea holgado, en 04_radio.tex la mostraremos a \textwidth en modo 3D o con etiquetas grandes)
    W_p, H_p = 1800, 1140
    t_title_p = px_for_pt(9.2, W_p, W_PORTRAIT_MM)
    t_pill_p = px_for_pt(7.2, W_p, W_PORTRAIT_MM)

    W_bp, H_bp = 880, 680
    sc_top = Scene3D(azim_deg=-4.0, elev_deg=78.0, width=W_bp, height=H_bp, auto_fit=True, margin_frac=0.07)
    draw_rfm69hw(sc_top)
    im_top = render_scene_pil(sc_top, bg="#FFFFFF")

    out_top = Image.new("RGB", (W_p, H_p), BLANCO)
    oxt, oyt = (W_p - W_bp) // 2, 230
    out_top.paste(im_top.convert("RGB"), (oxt, oyt))
    dt = ImageDraw.Draw(out_top)
    dt.text((W_p // 2, 42), "RFM69HW — Vista superior 3D y las 16 almenas SMD (paso 2,0 mm)",
            font=fuente(t_title_p, True), fill=NAVY, anchor="mm")

    def PT(x, y, z=1.0):
        px, py = sc_top.project_point((x, y, z))
        return (int(round(px + oxt)), int(round(py + oyt)))

    top_labels = [
        ("a1 3,3V", ALIM), ("a2 DIO5", LIBRE), ("a3 DIO4", LIBRE), ("a4 DIO3", LIBRE),
        ("a5 DIO2", LIBRE), ("a6 DIO1", LIBRE), ("a7 DIO0", LIBRE), ("a8 RST·D3", RADIO),
    ]
    bot_labels = [
        ("b1 GND", MASA), ("b2 ANT", ANT), ("b3 GND", MASA), ("b4 SCK", SPI),
        ("b5 MISO", SPI), ("b6 MOSI", SPI), ("b7 NSS", RADIO), ("b8 NC", LIBRE),
    ]
    xs_top = [130, 340, 560, 780, 1000, 1220, 1440, 1665]
    for i, (txt, col) in enumerate(top_labels):
        pt = PT(-7.0 + 2.0 * i, +7.25)
        ty = 118 if i % 2 == 0 else 190
        leader(dt, pt, (xs_top[i], ty + 28), col, w=3, r=7)
        pill(dt, xs_top[i], ty, txt, col, tam=t_pill_p, anchor="c", pad_x=9, pad_y=5)
    for i, (txt, col) in enumerate(bot_labels):
        pt = PT(-7.0 + 2.0 * i, -7.25)
        ty = oyt + H_bp + (48 if i % 2 == 0 else 124)
        leader(dt, pt, (xs_top[i], ty - 28), col, w=3, r=7)
        pill(dt, xs_top[i], ty, txt, col, tam=t_pill_p, anchor="c", pad_x=9, pad_y=5)
    save_out(out_top, "kit/rfm69hw/imagen_datasheet_patillaje.png", min_px=t_pill_p, disp_w_mm=W_PORTRAIT_MM)

    # Reverso 3D con 16 almenas anotadas (>= 7,0 pt en 145 mm)
    W_b, H_b = 880, 680
    sc_b = Scene3D(azim_deg=-4.0, elev_deg=76.0, width=W_b, height=H_b, auto_fit=True, margin_frac=0.07)
    sc_b.push_tf(ry=180.0)
    draw_rfm69hw(sc_b)
    im_b = render_scene_pil(sc_b, bg="#FFFFFF")

    out = Image.new("RGB", (W_p, H_p), BLANCO)
    ox, oy = (W_p - W_b) // 2, 230
    out.paste(im_b.convert("RGB"), (ox, oy))
    d = ImageDraw.Draw(out)
    d.text((W_p // 2, 42), "RADIO RFM69HW 433 MHz — Reverso 3D (cara apoyada en U1)",
           font=fuente(t_title_p, True), fill=NAVY, anchor="mm")

    def PB(x, y, z=-0.04):
        px, py = sc_b.project_point((x, y, z))
        return (int(round(px + ox)), int(round(py + oy)))

    # Tras ry=180°, x=+7 (RST/NC) queda a la izq., x=-7 (3,3V/GND) a la dcha.
    top_p = [
        ("1 RST·D3", RADIO), ("2 DIO0", LIBRE), ("3 DIO1", LIBRE), ("4 DIO2", LIBRE),
        ("5 DIO3", LIBRE), ("6 DIO4", LIBRE), ("7 DIO5", LIBRE), ("8 3,3V", ALIM),
    ]
    bot_p = [
        ("16 NC", LIBRE), ("15 NSS", RADIO), ("14 MOSI", SPI), ("13 MISO", SPI),
        ("12 SCK", SPI), ("11 GND", MASA), ("10 ANT", ANT), ("9 GND", MASA),
    ]
    for i, (txt, col) in enumerate(top_p):
        pt = PB(7.0 - 2.0 * i, +7.25)
        ty = 118 if i % 2 == 0 else 190
        leader(d, pt, (xs_top[i], ty + 28), col, w=3, r=7)
        pill(d, xs_top[i], ty, txt, col, tam=t_pill_p, anchor="c", pad_x=9, pad_y=5)
    for i, (txt, col) in enumerate(bot_p):
        pt = PB(7.0 - 2.0 * i, -7.25)
        ty = oy + H_b + (48 if i % 2 == 0 else 124)
        leader(d, pt, (xs_top[i], ty - 28), col, w=3, r=7)
        pill(d, xs_top[i], ty, txt, col, tam=t_pill_p, anchor="c", pad_x=9, pad_y=5)

    sc_b.pop_tf()
    return save_out(out, "radio_pines.png", min_px=t_pill_p, disp_w_mm=W_PORTRAIT_MM)


def gen_antena_ant1():
    """Detalle 3D de S1 · ANT1 sobre placa redonda + monopolo 17,3 cm (>= 7,0 pt en 145 mm)."""
    W, H = 1800, 1080
    t_title = px_for_pt(9.2, W, W_PORTRAIT_MM)
    t_pill = px_for_pt(7.2, W, W_PORTRAIT_MM)

    W_b, H_b = 1040, 860
    sc = Scene3D(azim_deg=-24.0, elev_deg=52.0, width=W_b, height=H_b, auto_fit=True, margin_frac=0.07)
    draw_placa_redonda(sc)
    ax, ay = REDONDA_ANT1
    sc.set_layer_base(24.0)
    sc.push_tf(tx=ax, ty=ay, tz=REDONDA_T + 8.0, rz=180.0, ry=-12.0)
    draw_antena_hilo(sc, length_mm=24.0, bent_foot=True)
    sc.pop_tf()
    sc.add_line((ax, ay, REDONDA_T + 0.2), (ax, ay, REDONDA_T + 7.8), color="#A06E00", width=2.4, layer=60.0, dashed=True)
    sc.add_lego_arrow((ax - 5.2, ay, REDONDA_T + 20.0), (ax - 5.2, ay, REDONDA_T + 3.0), color="#D11013", layer=75.0)
    im = render_scene_pil(sc, bg="#FFFFFF")

    out = Image.new("RGB", (W, H), BLANCO)
    ox, oy = 720, 105
    out.paste(im.convert("RGB"), (ox, oy))
    d = ImageDraw.Draw(out)
    d.text((W // 2, 42), "S1 · ANT1 (cara A redonda) — Monopolo λ/4 de 17,3 cm",
           font=fuente(t_title, True), fill=NAVY, anchor="mm")

    def P(x, y, z=REDONDA_T + 0.05):
        px, py = sc.project_point((x, y, z))
        return (int(round(px + ox)), int(round(py + oy)))

    p_top = P(ax, ay + 3.4)
    p_ctr = P(ax, ay)
    p_bot = P(ax, ay - 3.4)
    p_cab = P(ax + 1.5, ay, REDONDA_T + 26.0)

    leader(d, p_cab, (690, 210), ALIM, w=4, r=8)
    pill(d, 682, 210, "Hilo cobre 17,3 cm (λ/4)", ALIM, tam=t_pill, anchor="rm", pad_x=11, pad_y=7)
    leader(d, p_top, (690, 390), MASA, w=4, r=8)
    pill(d, 682, 390, "GND lateral (no soldar hilo)", MASA, tam=t_pill, anchor="rm", pad_x=11, pad_y=7)
    leader(d, p_ctr, (690, 565), ANT, w=5, r=9)
    pill(d, 682, 565, "Pad CENTRAL = ANT (→ U1 b2)", ANT, tam=t_pill, anchor="rm", pad_x=11, pad_y=7)
    leader(d, p_bot, (690, 740), MASA, w=4, r=8)
    pill(d, 682, 740, "GND lateral (no soldar hilo)", MASA, tam=t_pill, anchor="rm", pad_x=11, pad_y=7)

    return save_out(out, "antena_ant1.png", min_px=t_pill, disp_w_mm=W_PORTRAIT_MM)


# =============================================================================
# 5. Cap. 5: modulos.png APAISADA (265 × 162 mm), BMP280/MPU-6050 3D + ejes 3D
# =============================================================================
def gen_modulos_grid():
    """Lámina apaisada 2×2 con los 4 módulos 3D y pines >= 7,2 pt."""
    W, H = 2650, 1620
    t_title = px_for_pt(9.0, W, W_LAND_MM)    # ~32 px
    t_sub = px_for_pt(7.2, W, W_LAND_MM)      # ~25 px
    t_pill = px_for_pt(7.3, W, W_LAND_MM)     # ~26 px

    out = Image.new("RGB", (W, H), (247, 250, 254))
    d = ImageDraw.Draw(out)
    cards = [
        ("GY-BMP280 · Barómetro", "3,3 V · I2C 0x76", I2C,
         lambda sc: draw_bmp280(sc, show_male_pins=False), -26, 48,
         [("1:VCC□ (3,3 V)", ALIM), ("2:GND", MASA), ("3:SCL (A5)", I2C),
          ("4:SDA (A4)", I2C), ("5:CSB (NC)", LIBRE), ("6:SDO (0x76)", LIBRE)]),
        ("GY-521 (MPU-6050) · IMU", "3,3 V · I2C 0x68 · INT D2", I2C,
         lambda sc: draw_mpu6050(sc, show_male_pins=False), -26, 48,
         [("1:VCC□ (3,3 V)", ALIM), ("2:GND", MASA), ("3:SCL (A5)", I2C),
          ("4:SDA (A4)", I2C), ("5:XCL / 6:XDA", LIBRE), ("7:AD0 · 8:INT·D2", I2C)]),
        ("microSD HW-125", "3,3 V (puente*) · SPI CS D4", SAT,
         lambda sc: draw_hw125_sd(sc, bridge_3v3=True, right_angle=True), -28, 42,
         [("1:GND□", MASA), ("2:VCC (3,3 V)", ALIM), ("3:MISO (D12)", SPI),
          ("4:MOSI (D11)", SPI), ("5:SCK (D13)", SPI), ("6:CS (D4)", SAT)]),
        ("FT232RL (YP-05)", "Jumper 3,3 V · P1 sin DTR", UART,
         lambda sc: draw_ft232rl(sc, jumper_3v3=True), -28, 44,
         [("1:GND (P1.6)", MASA), ("2:CTS (masa)", MASA), ("3:VCC 3,3 V", ALIM),
          ("4:TXD (P1.3)", UART), ("5:RXD (P1.2)", UART), ("6:DTR ¡FUERA!", AVISO)]),
    ]
    mx, my, gap = 30, 28, 28
    cw = (W - 2 * mx - gap) // 2
    ch = (H - 2 * my - gap) // 2
    for idx, (title, sub, col, fn, az, el, items) in enumerate(cards):
        r, c = divmod(idx, 2)
        x0 = mx + c * (cw + gap)
        y0 = my + r * (ch + gap)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16, fill=BLANCO, outline=col, width=4)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + 72), radius=16, fill=col)
        d.rectangle((x0, y0 + 44, x0 + cw, y0 + 72), fill=col)
        d.text((x0 + 24, y0 + 36), title, font=fuente(t_title, True), fill=BLANCO, anchor="lm")
        d.text((x0 + cw - 24, y0 + 36), sub, font=fuente(t_sub, False), fill=(240, 246, 255), anchor="rm")

        sc = Scene3D(azim_deg=az, elev_deg=el, width=760, height=ch - 108, auto_fit=True, margin_frac=0.07)
        fn(sc)
        im_m = render_scene_pil(sc, bg="#FFFFFF")
        out.paste(im_m.convert("RGB"), (x0 + 18, y0 + 90))

        py = y0 + 148
        for txt, pcol in items:
            pill(d, x0 + 800, py, txt, pcol, tam=t_pill, anchor="lm", pad_x=12, pad_y=8)
            py += 100

    return save_out(out, "modulos.png", min_px=t_sub, disp_w_mm=W_LAND_MM)


def gen_sensores_figs():
    # BMP280 frontal + tira macho
    sc1 = Scene3D(azim_deg=-30.0, elev_deg=38.0, width=960, height=720, auto_fit=True, margin_frac=0.08)
    sc1.push_tf(tx=-5.0)
    draw_bmp280(sc1, show_male_pins=False)
    sc1.pop_tf()
    sc1.push_tf(tx=+9.0, rz=90.0)
    draw_tira_macho(sc1, n_pins=6, pin_colors=[PIN_ALIM] + [(226, 180, 54)] * 5)
    sc1.pop_tf()
    save_out(render_scene_pil(sc1), "kit/bmp280/foto.png")

    # BMP280 3D anotado (reemplaza esquema 2D bitmap; mostrado a \textwidth = 145 mm o \dos)
    W_s, H_s = 1800, 960
    t_title_s = px_for_pt(9.0, W_s, W_PORTRAIT_MM)
    t_pill_s = px_for_pt(7.2, W_s, W_PORTRAIT_MM)

    sc_b1 = Scene3D(azim_deg=-24.0, elev_deg=48.0, width=540, height=580, auto_fit=True, margin_frac=0.08)
    draw_bmp280(sc_b1, show_male_pins=True, pin_side=-1)
    im_b1 = render_scene_pil(sc_b1, bg="#FFFFFF")

    sc_b2 = Scene3D(azim_deg=-10.0, elev_deg=68.0, width=540, height=580, auto_fit=True, margin_frac=0.08)
    sc_b2.push_tf(ry=180.0)
    draw_bmp280(sc_b2, show_male_pins=False)
    sc_b2.pop_tf()
    im_b2 = render_scene_pil(sc_b2, bg="#FFFFFF")

    out_bmp = Image.new("RGB", (W_s, H_s), BLANCO)
    db = ImageDraw.Draw(out_bmp)
    db.text((W_s // 2, 42), "GY-BMP280 — Modelo 3D anverso/reverso y arquitectura de bus I2C (0x76)",
            font=fuente(t_title_s, True), fill=NAVY, anchor="mm")
    out_bmp.paste(im_b1.convert("RGB"), (15, 165))
    out_bmp.paste(im_b2.convert("RGB"), (565, 165))
    db.text((285, 800), "Anverso (LGA-8 + 4×10 kΩ)", font=fuente(t_pill_s, True), fill=NAVY, anchor="mm")
    db.text((835, 800), "Reverso (GY-BMP280 · 0x76)", font=fuente(t_pill_s, True), fill=NAVY, anchor="mm")
    notes_bmp = [
        ("1:VCC 3,3 V (máx. 3,6 V)", ALIM),
        ("2:GND masa", MASA),
        ("3:SCL → A5 (pull-up 10 kΩ)", I2C),
        ("4:SDA → A4 (pull-up 10 kΩ)", I2C),
        ("5:CSB → 10 kΩ a VCC (I2C)", LIBRE),
        ("6:SDO → 10 kΩ a GND (0x76)", LIBRE),
    ]
    for i, (txt, col) in enumerate(notes_bmp):
        pill(db, 1775, 220 + i * 95, txt, col, tam=t_pill_s, anchor="rm", pad_x=10, pad_y=6)
    save_out(out_bmp, "kit/bmp280/imagen_modulo_esquema.png", min_px=t_pill_s, disp_w_mm=W_PORTRAIT_MM)

    # MPU-6050 frontal + tira macho
    sc2 = Scene3D(azim_deg=-30.0, elev_deg=38.0, width=960, height=720, auto_fit=True, margin_frac=0.08)
    sc2.push_tf(ty=+5.0)
    draw_mpu6050(sc2, show_male_pins=False)
    sc2.pop_tf()
    sc2.push_tf(ty=-11.5)
    draw_tira_macho(sc2, n_pins=8)
    sc2.pop_tf()
    save_out(render_scene_pil(sc2), "kit/mpu6050/foto.png")

    # MPU-6050 3D con ejes de sensibilidad +X, +Y, +Z destacados (>= 7,2 pt en 145 mm)
    sc_ax = Scene3D(azim_deg=-32.0, elev_deg=32.0, width=1020, height=760, auto_fit=True, margin_frac=0.14)
    draw_mpu6050(sc_ax, show_male_pins=False)
    # Flechas 3D sobre la PCB
    z_top = 1.45
    sc_ax.set_layer_base(50.0)
    sc_ax.add_lego_arrow((0.0, -1.2, z_top + 1.0), (11.5, -1.2, z_top + 1.0), color="#C81E1E", layer=65.0)
    sc_ax.add_lego_arrow((0.0, -1.2, z_top + 1.0), (0.0, 10.0, z_top + 1.0), color="#168C46", layer=65.0)
    sc_ax.add_lego_arrow((0.0, -1.2, z_top + 1.0), (0.0, -1.2, z_top + 11.8), color="#2563EB", layer=65.0)
    im_ax = render_scene_pil(sc_ax, bg="#FFFFFF")

    out_mpu = Image.new("RGB", (W_s, H_s), BLANCO)
    dm = ImageDraw.Draw(out_mpu)
    dm.text((W_s // 2, 42), "GY-521 (MPU-6050) — Ejes 3D de acelerómetro y giroscopio (0x68)",
            font=fuente(t_title_s, True), fill=NAVY, anchor="mm")
    oxm, oym = 80, 110
    out_mpu.paste(im_ax.convert("RGB"), (oxm, oym))

    def PM(x, y, z):
        px, py = sc_ax.project_point((x, y, z))
        return (int(round(px + oxm)), int(round(py + oym)))

    px_tip = PM(12.2, -1.2, z_top + 1.0)
    py_tip = PM(0.0, 10.6, z_top + 1.0)
    pz_tip = PM(0.0, -1.2, z_top + 12.6)
    pill(dm, px_tip[0] + 10, px_tip[1], "+X", ALIM, tam=t_pill_s, anchor="lm", pad_x=10, pad_y=6)
    pill(dm, py_tip[0] - 10, py_tip[1] - 10, "+Y", I2C, tam=t_pill_s, anchor="rm", pad_x=10, pad_y=6)
    pill(dm, pz_tip[0] + 12, pz_tip[1], "+Z (perp. PCB)", RADIO, tam=t_pill_s, anchor="lm", pad_x=10, pad_y=6)

    notes_mpu = [
        ("1:VCC 3,3 V · 2:GND", ALIM),
        ("3:SCL (A5) · 4:SDA (A4)", I2C),
        ("5:XCL · 6:XDA (libres)", LIBRE),
        ("7:AD0 (GND → 0x68)", LIBRE),
        ("8:INT → D2 (LOW reposo)", I2C),
        ("Regla mano derecha (+ω)", RADIO),
    ]
    for i, (txt, col) in enumerate(notes_mpu):
        pill(dm, 1765, 220 + i * 95, txt, col, tam=t_pill_s, anchor="rm", pad_x=10, pad_y=6)

    return save_out(out_mpu, "kit/mpu6050/imagen_datasheet_ejes.png", min_px=t_pill_s, disp_w_mm=W_PORTRAIT_MM)


# =============================================================================
# 6. Cap. 6: microsd_pines.png (>= 7,0 pt en 145 mm)
# =============================================================================
def gen_microsd_pines():
    W, H = 1920, 1020
    t_title = px_for_pt(9.0, W, W_PORTRAIT_MM)   # ~42 px
    t_pill = px_for_pt(7.2, W, W_PORTRAIT_MM)    # ~34 px

    out = Image.new("RGB", (W, H), BLANCO)
    d = ImageDraw.Draw(out)
    d.text((W // 2, 42), "LECTOR microSD HW-125 — Patillaje 3D y puente AMS1117 (3,3 V)",
           font=fuente(t_title, True), fill=NAVY, anchor="mm")

    # Izquierda: reverso 3D
    sc_b = Scene3D(azim_deg=-18.0, elev_deg=54.0, width=640, height=580, auto_fit=True, margin_frac=0.08)
    sc_b.push_tf(rx=180.0)
    draw_hw125_sd(sc_b, bridge_3v3=True, right_angle=True)
    im_b = render_scene_pil(sc_b, bg="#FFFFFF")
    ox1, oy1 = 300, 165
    out.paste(im_b.convert("RGB"), (ox1, oy1))
    d.text((520, 118), "REVERSO (pines)", font=fuente(t_pill, True), fill=NAVY, anchor="mm")

    pins_b = [("CS·D4", SAT), ("SCK·D13", SPI), ("MOSI·D11", SPI),
              ("MISO·D12", SPI), ("VCC 3,3V", ALIM), ("1:GND□", MASA)]
    for i, (txt, col) in enumerate(pins_b):
        px, py = sc_b.project_point((-25.4, -6.35 + 2.54 * i, 4.0))
        pt = (int(round(px + ox1)), int(round(py + oy1)))
        ty = 215 + i * 120
        leader(d, pt, (280, ty), col, w=4, r=7)
        pill(d, 272, ty, txt, col, tam=t_pill, anchor="rm", pad_x=10, pad_y=6)
    sc_b.pop_tf()

    d.line([(970, 96), (970, H - 30)], fill=(204, 218, 232), width=3)

    # Derecha: anverso 3D con puente AMS1117
    sc_f = Scene3D(azim_deg=-26.0, elev_deg=44.0, width=880, height=620, auto_fit=True, margin_frac=0.08)
    draw_hw125_sd(sc_f, bridge_3v3=True, right_angle=True)
    im_f = render_scene_pil(sc_f, bg="#FFFFFF")
    ox2, oy2 = 1005, 195
    out.paste(im_f.convert("RGB"), (ox2, oy2))
    d.text((1445, 118), "ANVERSO · Puente IN–OUT", font=fuente(t_pill, True), fill=SAT, anchor="mm")

    px, py = sc_f.project_point((-5.65, +8.75, 2.3))
    p_br = (int(round(px + ox2)), int(round(py + oy2)))
    d.ellipse((p_br[0] - 42, p_br[1] - 32, p_br[0] + 42, p_br[1] + 32), outline=SAT, width=5)
    leader(d, (p_br[0], p_br[1] - 32), (1445, 215), SAT, w=4, r=7)
    pill(d, 1445, 185, "Puente IN(3) ↔ OUT(2) · ¡Solo 3,3 V!", SAT, tam=t_pill, anchor="c", pad_x=11, pad_y=6)

    return save_out(out, "microsd_pines.png", min_px=t_pill, disp_w_mm=W_PORTRAIT_MM)


# =============================================================================
# 7. Cap. 7: zumbador e interruptor 3D (sin texto -> escala libre)
# =============================================================================
def gen_otros_3d():
    sc1 = Scene3D(azim_deg=-34.0, elev_deg=32.0, width=860, height=680, auto_fit=True, margin_frac=0.09)
    draw_zumbador(sc1, show_legs=True)
    save_out(render_scene_pil(sc1), "kit/zumbador/foto.png")

    sc2 = Scene3D(azim_deg=-24.0, elev_deg=46.0, width=860, height=680, auto_fit=True, margin_frac=0.09)
    sc2.push_tf(ry=180.0)
    draw_zumbador(sc2, show_legs=True)
    sc2.pop_tf()
    save_out(render_scene_pil(sc2), "kit/zumbador/imagen_datasheet_pasivo.png")

    sc3 = Scene3D(azim_deg=-36.0, elev_deg=30.0, width=860, height=680, auto_fit=True, margin_frac=0.09)
    draw_interruptor_dpdt(sc3, show_legs=True)
    save_out(render_scene_pil(sc3), "kit/interruptor/foto.png")

    sc4 = Scene3D(azim_deg=-36.0, elev_deg=32.0, width=860, height=680, auto_fit=True, margin_frac=0.09)
    sc4.push_tf(ry=180.0)
    draw_interruptor_dpdt(sc4, show_legs=True)
    sc4.pop_tf()
    return save_out(render_scene_pil(sc4), "kit/interruptor/imagen_datasheet.png")


# =============================================================================
# 8. Cap. 12: plot_mision.pdf (vectorial exacto 145 mm = 5.7087 in, >= 7,0 pt!)
# =============================================================================
def gen_plot_mision():
    W_IN = W_PORTRAIT_MM / 25.4
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 7.5,
        "axes.titlesize": 8.5, "axes.labelsize": 7.5,
        "legend.fontsize": 7.0, "xtick.labelsize": 7.0, "ytick.labelsize": 7.0,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.28, "lines.linewidth": 1.2,
    })
    t = np.linspace(0, 140, 281)
    alt = np.where(t < 15, 0.0,
          np.where(t < 35, 350.0 * np.sin((t - 15) / 20 * np.pi / 2),
          np.where(t < 120, 350.0 * (1.0 - (t - 35) / 85.0), 0.0)))
    temp = 24.5 - 0.0065 * alt + 0.12 * np.sin(t / 7.0)
    rng = np.random.default_rng(7)
    amod = np.where(t < 15, 1.0,
           np.where(t < 19, 4.2 - 0.7 * (t - 15),
           np.where(t < 35, 1.0 + 0.35 * np.sin(t),
           np.where(t < 120, 1.0 + 0.18 * rng.standard_normal(len(t)),
                    1.0))))
    amod[(t > 119.5) & (t < 121.0)] = 3.6
    gz = np.where((t >= 15) & (t < 120), 22.0 * np.sin(t / 3.5), 0.0)

    fig, ax = plt.subplots(4, 1, figsize=(W_IN, 4.45), sharex=True, constrained_layout=True)
    ax[0].plot(t, alt, color="#2563EB")
    ax[0].set_ylabel("Altitud (m)")
    ax[0].set_title("Ejemplo sintético de telemetría (plot_mision.py) — vuelo y aterrizaje", loc="left")
    ax[1].plot(t, temp, color="#C81E1E")
    ax[1].set_ylabel("T (°C)")
    ax[2].plot(t, amod, color="#168C46")
    ax[2].set_ylabel("|a| (g)")
    ax[3].plot(t, gz, color="#BE5A0A", label="ωz (°/s)")
    ax[3].set_ylabel("Giro (°/s)")
    ax[3].set_xlabel("Tiempo desde encendido (s)")
    ax[3].legend(loc="upper right", frameon=False)
    for a in ax:
        a.axvline(15, color="#9196A0", ls="--", lw=0.7)
        a.axvline(120, color="#9196A0", ls="--", lw=0.7)
    ax[0].text(16.5, 315, "despegue", fontsize=7.0, color="#5A6478")
    ax[0].text(121.5, 315, "aterrizaje", fontsize=7.0, color="#5A6478")

    out_pdf = os.path.join(OUT_ROOT, "plot_mision.pdf")
    os.makedirs(os.path.dirname(out_pdf), exist_ok=True)
    fig.savefig(out_pdf, bbox_inches=None)
    plt.close(fig)
    return ("plot_mision.pdf", round(W_IN * 72, 1), round(4.45 * 72, 1), W_PORTRAIT_MM, None, 7.0)


def _run(job):
    return {
        "portada":  gen_portada_3d,
        "vision":   gen_vision_general,
        "pm_fotos": gen_promini_fotos,
        "pm_pines": gen_promini_pines,
        "ft232":    gen_ft232_pines,
        "rfm69":    gen_rfm69_figs,
        "ant1":     gen_antena_ant1,
        "modulos":  gen_modulos_grid,
        "sensores": gen_sensores_figs,
        "microsd":  gen_microsd_pines,
        "otros":    gen_otros_3d,
        "mision":   gen_plot_mision,
    }[job]()


def main():
    jobs = ["portada", "vision", "pm_fotos", "pm_pines", "ft232", "rfm69",
            "ant1", "modulos", "sensores", "microsd", "otros", "mision"]
    print("=== AUDITORÍA TIPOGRÁFICA (figuras_3d_piezas.py, mínimo >= 7,0 pt) ===")
    with ProcessPoolExecutor() as ex:
        for res in ex.map(_run, jobs):
            rel, w, h, dmm, mpx, apt = res
            if apt is not None:
                status = "OK" if apt >= 7.0 else "FAIL"
                print(f"  [{status}] {rel:42s} {int(round(w)):4d}x{int(round(h)):4d}  disp={dmm:5.1f}mm  min={apt:4.2f} pt")
                assert apt >= 7.0, f"Texto demasiado pequeño en {rel}: {apt} pt"
            else:
                print(f"  [OK]   {rel:42s} {w:4d}x{h:4d}  (sin etiquetas)")


if __name__ == "__main__":
    main()
