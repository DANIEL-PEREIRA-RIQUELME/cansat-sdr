#!/usr/bin/env python3
"""Modelos 3D detallados de las 4 PCB del kit CanSat ESERO (doble cara exacta):
1. Placa redonda satélite (2250789A-Y8-201103, Ø 62 mm, 13 bloques de pines/pads)
2. Placa cuadrada estación (2250789A_Y6, 56,8 × 60,0 mm, 13 bloques de pines/pads)
3. Placa adaptadora de radio (35,5 × 32,8 mm, U1 2 mm -> 2×8 pines 2,54 mm + J3 SMA)
4. Shield Arduino UNO (22507084A-V2-201103, 53,3 × 68,6 mm, LEDs, pulsadores, pot, I2C, SD)
"""
import math
import numpy as np
from .engine import (
    Scene3D, INK_DARK, lighten, darken,
    COL_PCB_BLUE, COL_PCB_BLUE_S,
    COL_GOLD, COL_SILVER, COL_PLASTIC_DK, COL_WHITE,
    PIN_ALIM, PIN_MASA, PIN_SPI, PIN_RADIO, PIN_I2C, PIN_UART,
    PIN_SAT, PIN_ANT, PIN_EXP, PIN_AVISO, PIN_LIBRE,
)


# =============================================================================
# Coordenadas canónicas (mm) de la placa redonda satélite (2250789A-Y8-201103)
# Compartidas entre draw_placa_redonda y el motor de ensamblado 3D (0 desfase!)
# =============================================================================
REDONDA_R = 31.0
REDONDA_T = 1.6
REDONDA_SH1_L   = [(-7.4, 8.2 - 2.54 * i) for i in range(12)]
REDONDA_SH1_R   = [(+7.8, 8.2 - 2.54 * i) for i in range(12)]
REDONDA_SH1_F   = [(-6.1 + 2.54 * i, -22.5) for i in range(6)]
REDONDA_SH1_SUP = [(-4.9, +1.7), (-4.9, -0.84)]
REDONDA_SH1_I2C = [(-4.9, -8.5), (-4.9, -11.04)]
REDONDA_BZ1_CTR = (+1.2, +0.8)
REDONDA_P1      = [(-6.1 + 2.54 * i, -25.8) for i in range(6)]
REDONDA_ANT1    = (-21.2, +15.8)
REDONDA_SERIE1  = [(12.4 + 2.54 * i, +10.2) for i in range(4)]
REDONDA_BMP     = [(+19.8, +2.8 - 2.54 * i) for i in range(6)]    # idx 0=SDO arriba .. idx 5=1:VCC abajo
REDONDA_MPU     = [(+25.4, +7.6 - 2.54 * i) for i in range(8)]    # idx 0=INT arriba .. idx 7=1:VCC abajo
REDONDA_SD      = [(-21.6, +7.4 - 2.54 * i) for i in range(6)]    # idx 0=1:GND□ arriba .. idx 5=6:CS abajo
REDONDA_RGB     = [(-11.8, -17.0 - 1.8 * i) for i in range(4)]    # idx 0=R□, 1=GND, 2=G, 3=B
# R2 (sup.-izq.), R3 (centro), R1 (inf.-dcha.) con huella vertical R_Axial_Vertical (pad cuerpo -> pad pata)
REDONDA_RES     = [
    ("R2", (-19.2, -7.8), (-15.8, -7.8)),
    ("R3", (-16.8, -10.8), (-13.4, -10.8)),
    ("R1", (-14.4, -13.6), (-11.0, -13.6)),
]
# SW1 vertical (2 columnas × 3 filas + 2 anclajes arriba/abajo, idéntico a fotos/satelite_montado_cara_a.jpg)
REDONDA_SW1_CTR = (+14.0, -19.2)
REDONDA_J1      = [(+19.8, -16.8), (+19.8, -19.34)]               # idx 0=−GND arriba, idx 1=+BAT□ abajo
REDONDA_U1_CTR  = (0.0, +19.2)


# =============================================================================
# 1. PLACA REDONDA SATÉLITE (2250789A-Y8-201103, Ø 62 mm, 1,6 mm)
# =============================================================================
def draw_placa_redonda(sc: Scene3D, t=1.6):
    """Placa redonda ESERO del satélite (Ø 62 × 1,6 mm, PCB azul oscuro ENIG).
    Coordenadas en mm respecto al centro (0, 0) de Cara A (+X dcha, +Y arriba).
    Al voltear 180° alrededor de Y (Cara B), se ven U1 (2×8 SMD), MPU_6050, SD_ADAPTER1,
    SW1, J1, pista D5↔RST y código 2250789A-Y8-201103 exactamente como en la PCB real.
    """
    R = REDONDA_R
    sc.pcb_circle(R, t=t, color=COL_PCB_BLUE, side_color=COL_PCB_BLUE_S, n_seg=64)

    # 2 taladros de fijación M3 dorados opuestos en diagonal (+19,+20) y (-19,-20)
    for hx, hy in [(+19.0, +20.0), (-19.0, -20.0)]:
        sc.pcb_mounting_hole(hx, hy, r_hole=1.7, r_ring=2.7, t=t)

    # --- 1. SH1 (ARDUINO_MINI_PRO): 12 izq + 12 dcha + 6 F1-F6 + 2 sup + 2 inf A4/A5 ---
    sh1_l   = REDONDA_SH1_L
    sh1_r   = REDONDA_SH1_R
    sh1_f   = REDONDA_SH1_F
    sh1_sup = REDONDA_SH1_SUP
    sh1_i2c = REDONDA_SH1_I2C

    l_rings = {0: PIN_RADIO, 1: PIN_SPI, 2: PIN_SPI, 3: PIN_SPI, 8: PIN_ALIM, 10: PIN_MASA}
    r_rings = {3: PIN_SAT, 4: PIN_AVISO, 5: PIN_SAT, 6: PIN_RADIO, 7: PIN_I2C, 8: PIN_MASA, 10: PIN_UART, 11: PIN_UART}
    f_rings = {0: PIN_MASA, 1: PIN_MASA, 2: PIN_ALIM, 3: PIN_UART, 4: PIN_UART, 5: PIN_AVISO}

    for i, (px, py) in enumerate(sh1_l):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_GOLD, ring_highlight=l_rings.get(i))
    for i, (px, py) in enumerate(sh1_r):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_GOLD, ring_highlight=r_rings.get(i))
    for i, (px, py) in enumerate(sh1_f):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_GOLD, ring_highlight=f_rings.get(i))
    for px, py in sh1_sup:
        sc.pcb_th_pad(px, py, t=t, r_pad=0.82, r_hole=0.42, pad_col=COL_GOLD, ring_highlight=PIN_LIBRE)
    for px, py in sh1_i2c:
        sc.pcb_th_pad(px, py, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_GOLD, ring_highlight=PIN_I2C)
    sc.pcb_silk_rect(+0.2, -7.2, 18.2, 33.4, t, side=+1, width=0.85)
    sc.add_plane_text(+0.2, +11.0, t + 0.04, "SH1 · PRO MINI", size_mm=1.35, color="#FFFFFF", side=+1)

    # --- 2. BZ1 (dentro de SH1): − GND (izq) y + D6 (dcha) ---
    sc.pcb_silk_circle(+1.2, +0.8, 5.8, t, side=+1, width=0.85)
    sc.pcb_th_pad(-0.7, +0.8, t=t, r_pad=0.95, r_hole=0.48, pad_col=COL_GOLD, ring_highlight=PIN_MASA)
    sc.pcb_th_pad(+3.2, +0.8, t=t, r_pad=0.95, r_hole=0.48, pad_col=COL_GOLD, ring_highlight=PIN_SAT)
    sc.add_plane_text(+1.2, +4.4, t + 0.04, "BZ1", size_mm=1.15, color="#FFCC99", side=+1)

    # --- 3. P1 (borde inferior, 6 pines: GND..P1.1□ DTR=GND!) ---
    p1_xy = [(-6.1 + 2.54 * i, -25.8) for i in range(6)]
    p1_rings = [PIN_MASA, PIN_MASA, PIN_ALIM, PIN_UART, PIN_UART, PIN_AVISO]
    for i, (px, py) in enumerate(p1_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.88, r_hole=0.45, square=(i == 5), pad_col=COL_GOLD, ring_highlight=p1_rings[i])
    sc.pcb_silk_rect(+0.25, -25.8, 15.6, 2.6, t, side=+1, width=0.75)
    sc.add_plane_text(+0.25, -28.4, t + 0.04, "P1 (1:DTR=GND!)", size_mm=1.1, color="#FFB3D9", side=+1)

    # --- 4. ANT1 (Cara A sup.-izq.: 3 pads SMD, central ANT + 2 GND) ---
    ax, ay = -21.2, +15.8
    sc.pcb_smd_pad(ax, ay, 3.0, 2.2, t, side=+1, color=COL_GOLD)
    sc.pcb_smd_pad(ax, ay + 3.4, 2.6, 1.8, t, side=+1, color=COL_GOLD)
    sc.pcb_smd_pad(ax, ay - 3.4, 2.6, 1.8, t, side=+1, color=COL_GOLD)
    sc.add_rect_2d(ax, ay, t + 0.04, 1.2, 1.0, PIN_ANT, layer=sc.side_layer(+1, 1.5), stroke=None, flat_color=True, side=+1)
    sc.add_plane_text(ax + 4.2, ay, t + 0.04, "ANT1", size_mm=1.25, color="#FFE082", side=+1)

    # --- 5. SERIE1 (Cara A sup.-dcha.: 4 pines GND, VCC, D8, D9□) ---
    ser_xy = [(12.4 + 2.54 * i, +10.2) for i in range(4)]
    for i, (px, py) in enumerate(ser_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.84, r_hole=0.42, square=(i == 3), pad_col=COL_GOLD,
                      ring_highlight=[PIN_MASA, PIN_ALIM, PIN_EXP, PIN_EXP][i])
    sc.add_plane_text(16.2, +12.4, t + 0.04, "SERIE1", size_mm=1.1, color="#FFFFFF", side=+1)

    # --- 6. J_BMP280 (Cara A dcha.: 6 pines SDO..1:VCC abajo, cuerpo hacia el interior izq.!) ---
    bmp_xy = REDONDA_BMP
    for i, (px, py) in enumerate(bmp_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.86, r_hole=0.44, square=(i == 5), pad_col=COL_GOLD,
                      ring_highlight=PIN_ALIM if i == 5 else (PIN_MASA if i == 4 else PIN_I2C))
    sc.pcb_silk_rect(+15.6, -3.55, 11.4, 15.2, t, side=+1, width=0.7)
    sc.add_plane_text(+14.2, -3.5, t + 0.04, "J_BMP280", size_mm=1.0, color="#D8B4FE", side=+1)

    # --- 7. MPU_6050 (borde dcho. en A / borde izq. al voltear en B: 8 pines INT..1:VCC) ---
    mpu_xy = REDONDA_MPU
    for i, (px, py) in enumerate(mpu_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.86, r_hole=0.44, square=(i == 7), pad_col=COL_GOLD,
                      ring_highlight=PIN_ALIM if i == 7 else (PIN_MASA if i == 6 else PIN_I2C))
    sc.pcb_silk_rect(+19.2, -1.3, 15.8, 20.8, 0.0, side=-1, width=0.75)
    sc.add_plane_text(+19.0, -1.3, -0.04, "MPU_6050", size_mm=1.15, color="#A8F0C6", angle_deg=90, side=-1)

    # --- 8. SD_ADAPTER1 (borde izq. en A: 6 pines 1:GND□ arriba .. 6:CS abajo) ---
    sd_xy = REDONDA_SD
    sd_rings = [PIN_MASA, PIN_ALIM, PIN_SPI, PIN_SPI, PIN_SPI, PIN_SAT]
    for i, (px, py) in enumerate(sd_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.86, r_hole=0.44, square=(i == 0), pad_col=COL_GOLD, ring_highlight=sd_rings[i])
    sc.pcb_silk_rect(-21.6, +1.05, 2.6, 15.6, 0.0, side=-1, width=0.75)
    sc.add_plane_text(-25.2, +1.05, -0.04, "SD_ADAPTER1", size_mm=1.05, color="#FFCC99", angle_deg=90, side=-1)

    # --- 9. LED RGB (4 pines) + R1, R2, R3 verticales (Cara A inf.-izq., idéntico a redonda_a.jpg) ---
    sc.pcb_silk_circle(-11.8, -19.7, 3.6, t, side=+1, width=0.7)
    for i, (px, py) in enumerate(REDONDA_RGB):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.74, r_hole=0.38, square=(i == 0),
                      pad_col=COL_GOLD, ring_highlight=PIN_MASA if i == 1 else PIN_EXP)
    for lbl, (x0, y0), (x1, y1) in REDONDA_RES:
        sc.pcb_th_pad(x0, y0, t=t, r_pad=0.74, r_hole=0.38, pad_col=COL_GOLD)
        sc.pcb_th_pad(x1, y1, t=t, r_pad=0.74, r_hole=0.38, pad_col=COL_GOLD)
        sc.pcb_silk_circle(x0, y0, 1.35, t, side=+1, width=0.55)
        sc.pcb_silk_line((x0 + 1.35, y0), (x1, y1), t, side=+1, width=0.55)
        sc.add_plane_text((x0 + x1) / 2.0, y0 + 1.85, t + 0.04, lbl, size_mm=0.85, color="#E2D4FA", side=+1)

    # --- 10. SW1 vertical (2 cols × 3 filas + 2 anclajes) y J1 (+BAT□ / −GND) ---
    swx, swy = REDONDA_SW1_CTR
    for dx in (-1.2, +1.2):
        for dy in (-2.54, 0.0, +2.54):
            sc.pcb_th_pad(swx + dx, swy + dy, t=t, r_pad=0.76, r_hole=0.40, pad_col=COL_GOLD, ring_highlight=PIN_ALIM)
    sc.pcb_th_pad(swx, swy - 4.7, t=t, r_pad=0.85, r_hole=0.45, pad_col=COL_SILVER)
    sc.pcb_th_pad(swx, swy + 4.7, t=t, r_pad=0.85, r_hole=0.45, pad_col=COL_SILVER)
    sc.pcb_silk_rect(swx, swy, 4.8, 9.8, 0.0, side=-1, width=0.75)
    sc.add_plane_text(swx, swy + 6.4, -0.04, "SW1", size_mm=1.15, color="#FFFFFF", side=-1)

    sc.pcb_th_pad(REDONDA_J1[0][0], REDONDA_J1[0][1], t=t, r_pad=0.90, r_hole=0.48, pad_col=COL_GOLD, ring_highlight=PIN_MASA)
    sc.pcb_th_pad(REDONDA_J1[1][0], REDONDA_J1[1][1], t=t, r_pad=0.90, r_hole=0.48, square=True, pad_col=COL_GOLD, ring_highlight=PIN_ALIM)
    sc.add_plane_text(REDONDA_J1[0][0] + 3.0, (REDONDA_J1[0][1] + REDONDA_J1[1][1]) / 2.0, -0.04, "J1", size_mm=1.15, color="#FFCCCC", side=-1)

    # --- 11. U1 (huella SMD RFM69HW 2×8 pads 2 mm en Cara B, zona superior de A -> dcha. de B!) ---
    ux, uy = 0.0, +19.2
    sc.pcb_silk_rect(ux, uy, 16.4, 16.4, 0.0, side=-1, width=0.85)
    for i in range(8):
        py = uy - 7.0 + 2.0 * i
        # Fila a (a1=3,3V en x=+7.6, y=+12.2 .. a8=RST en y=+26.2 -> en Cara B rotada queda arriba!)
        sc.pcb_smd_pad(ux + 7.6, py, 2.0, 1.3, 0.0, side=-1, color=COL_SILVER)
        # Fila b (b1=GND .. b2=ANT .. b8=NC en x=-7.6 -> en Cara B rotada queda abajo!)
        sc.pcb_smd_pad(ux - 7.6, py, 2.0, 1.3, 0.0, side=-1, color=COL_SILVER)
    # Resaltar pads clave de U1 (a1 3,3V, b2 ANT, a8 RST)
    sc.add_rect_2d(ux + 7.6, uy - 7.0, -0.04, 1.1, 0.9, PIN_ALIM, layer=sc.side_layer(-1, 1.5), stroke=None, flat_color=True, side=-1)
    sc.add_rect_2d(ux - 7.6, uy - 5.0, -0.04, 1.1, 0.9, PIN_ANT, layer=sc.side_layer(-1, 1.5), stroke=None, flat_color=True, side=-1)
    sc.add_rect_2d(ux + 7.6, uy + 7.0, -0.04, 1.1, 0.9, PIN_RADIO, layer=sc.side_layer(-1, 1.5), stroke=None, flat_color=True, side=-1)
    sc.add_plane_text(ux + 1.2, uy, -0.04, "U1", size_mm=2.1, color="#FFFFFF", angle_deg=90, side=-1)
    sc.add_plane_text(ux - 1.8, uy, -0.04, "RFM69HW", size_mm=1.15, color="#A8F0C6", angle_deg=90, side=-1)

    # --- Pista trampa D5 <-> RST en Cara B + serigrafía institucional ---
    sc.pcb_trace([(+7.8, -1.96), (+10.5, -6.0), (+10.5, -14.66), (+7.8, -14.66)], 0.0, side=-1, color="#E64096", width=1.15)
    sc.add_plane_text(+11.8, -9.2, -0.04, "D5=RST!", size_mm=0.95, color="#FFB3D9", angle_deg=90, side=-1)

    sc.add_plane_text(0.0, +21.5, t + 0.04, "esero Spain", size_mm=2.2, color="#FFFFFF", side=+1)
    sc.add_plane_text(0.0, +18.2, t + 0.04, "PARQUE de las CIENCIAS", size_mm=1.15, color="#CFE2FA", side=+1)
    sc.add_plane_text(-26.2, -5.0, -0.04, "2250789A-Y8-201103", size_mm=1.25, color="#FFFFFF", angle_deg=90, side=-1)


# =============================================================================
# Coordenadas canónicas (mm) de la placa cuadrada estación (2250789A_Y6)
# =============================================================================
CUADRADA_W, CUADRADA_H, CUADRADA_T = 56.8, 60.0, 1.6


def _cxy(x_tl, y_tl):
    return (x_tl - CUADRADA_W / 2.0, CUADRADA_H / 2.0 - y_tl)


CUADRADA_U1_CTR   = _cxy(19.5, 10.0)
CUADRADA_U1_L     = [(_cxy(19.5, 10.0)[0] - 9.2, _cxy(19.5, 10.0)[1] + 7.0 - 2.0 * i) for i in range(8)]  # l1 RST .. l8 3.3V
CUADRADA_U1_R     = [(_cxy(19.5, 10.0)[0] + 9.2, _cxy(19.5, 10.0)[1] + 7.0 - 2.0 * i) for i in range(8)]  # r1 NC .. r8 GND
CUADRADA_SH1_L    = [_cxy(23.3, 20.8 + 2.54 * i) for i in range(12)]
CUADRADA_SH1_R    = [_cxy(37.7, 20.8 + 2.54 * i) for i in range(12)]
CUADRADA_SH1_F    = [_cxy(24.4 + 2.54 * i, 51.5) for i in range(6)]
CUADRADA_SH1_I2C  = [_cxy(25.9, 37.3), _cxy(25.9, 39.84)]  # A4 SDA, A5 SCL
CUADRADA_SD       = [_cxy(6.4 + 2.54 * i, 57.2) for i in range(6)]    # 1:GND□ .. 6:CS
CUADRADA_P1       = [_cxy(24.4 + 2.54 * i, 57.2) for i in range(6)]   # GND .. P1.1□ DTR=GND!
CUADRADA_BMP      = [_cxy(40.5 + 2.54 * i, 57.2) for i in range(6)]   # SDO .. 1:VCC□
CUADRADA_A03      = [[_cxy(6.2 + 2.54 * c, 30.8 + 2.54 * r) for c in range(3)] for r in range(4)]
CUADRADA_I2C1     = [_cxy(44.8 + 2.54 * i, 43.9) for i in range(4)]   # SDA, SCL, GND, VCC□
CUADRADA_I2C2     = [_cxy(44.8 + 2.54 * i, 48.8) for i in range(4)]
CUADRADA_MPU      = [_cxy(53.0, 18.3 + 2.54 * i) for i in range(8)]   # INT .. 1:VCC
CUADRADA_D7       = [_cxy(42.4 + 2.54 * i, 25.9) for i in range(3)]   # D7, VCC, GND□
CUADRADA_D6       = [_cxy(42.4 + 2.54 * i, 28.5) for i in range(3)]   # D6, VCC, GND□
CUADRADA_SERIE1   = [_cxy(42.5 + 2.54 * i, 13.3) for i in range(4)]   # GND, VCC, D8, D9□
CUADRADA_SW1      = [[_cxy(42.0 + 3.0 * ix, 3.0 + 2.54 * iy) for iy in range(3)] for ix in range(2)]
CUADRADA_J1       = [_cxy(51.0, 3.2), _cxy(53.54, 3.2)]               # +BAT□, −GND
CUADRADA_JANT1    = (_cxy(34.8, 5.2)[0], _cxy(34.8, 5.2)[1] + 1.4)


# =============================================================================
# 2. PLACA CUADRADA ESTACIÓN (2250789A_Y6, 56,8 × 60,0 mm, 1,6 mm)
# =============================================================================
def draw_placa_cuadrada(sc: Scene3D, t=1.6, b_upright_rx=False):
    """Placa cuadrada ESERO de la estación de tierra (56,8 × 60,0 × 1,6 mm, PCB azul oscuro).
    Sin taladros de montaje. Cara A: U1 (sup.-izq.), SH1 (centro), A0-A3 (4×3 izq.),
    ADAPTER1/P1/J_BMP280 (fila inf.), I2C_1/I2C_2, MPU_6050, D7/D6, SERIE1, SW1, J1.
    Cara B: J_ANT1 (3 pads SMD borde inf.), pista D3->U1, código 2250789A_Y6.
    """
    W, H = 56.8, 60.0
    sc.pcb_rect(W, H, t=t, color=COL_PCB_BLUE, side_color=COL_PCB_BLUE_S, corner_r=0.8)

    def xy(x_tl, y_tl):
        # Convierte coordenadas desde esquina sup.-izq. (0..56.8, 0..60.0) a centro (0,0)
        return (x_tl - W / 2.0, H / 2.0 - y_tl)

    # --- 1. U1 (Cara A sup.-izq.: 2×8 SMD paso 2,0 mm) ---
    ux, uy = xy(19.5, 10.0)
    sc.pcb_silk_rect(ux, uy, 20.0, 16.6, t, side=+1, width=0.85)
    for i in range(8):
        py = uy + 7.0 - 2.0 * i
        sc.pcb_smd_pad(ux - 9.2, py, 2.0, 1.3, t, side=+1, color=COL_SILVER)
        sc.pcb_smd_pad(ux + 9.2, py, 2.0, 1.3, t, side=+1, color=COL_SILVER)
    sc.add_rect_2d(ux - 9.2, uy - 7.0, t + 0.04, 1.1, 0.9, PIN_ALIM, layer=sc.side_layer(+1, 1.5), stroke=None, flat_color=True, side=+1)
    sc.add_rect_2d(ux - 9.2, uy + 7.0, t + 0.04, 1.1, 0.9, PIN_RADIO, layer=sc.side_layer(+1, 1.5), stroke=None, flat_color=True, side=+1)
    sc.add_rect_2d(ux + 9.2, uy - 5.0, t + 0.04, 1.1, 0.9, PIN_ANT, layer=sc.side_layer(+1, 1.5), stroke=None, flat_color=True, side=+1)
    sc.add_plane_text(ux, uy + 1.2, t + 0.04, "U1", size_mm=2.2, color="#FFFFFF", side=+1)
    sc.add_plane_text(ux, uy - 2.0, t + 0.04, "RFM69HW", size_mm=1.15, color="#A8F0C6", side=+1)

    # --- 2. SH1 (Cara A centro: 12+12+6+2+2) ---
    for i in range(12):
        px, py = xy(23.3, 20.8 + 2.54 * i)
        sc.pcb_th_pad(px, py, t=t, r_pad=0.84, r_hole=0.42, pad_col=COL_GOLD,
                      ring_highlight={0: PIN_RADIO, 1: PIN_SPI, 2: PIN_SPI, 3: PIN_SPI, 8: PIN_ALIM, 10: PIN_MASA}.get(i))
        px2, py2 = xy(37.7, 20.8 + 2.54 * i)
        sc.pcb_th_pad(px2, py2, t=t, r_pad=0.84, r_hole=0.42, pad_col=COL_GOLD,
                      ring_highlight={4: PIN_AVISO, 5: PIN_SAT, 6: PIN_RADIO, 7: PIN_I2C, 8: PIN_MASA, 10: PIN_UART, 11: PIN_UART}.get(i))
    for i in range(6):
        px, py = xy(24.4 + 2.54 * i, 51.5)
        sc.pcb_th_pad(px, py, t=t, r_pad=0.84, r_hole=0.42, pad_col=COL_GOLD,
                      ring_highlight=[PIN_MASA, PIN_MASA, PIN_ALIM, PIN_UART, PIN_UART, PIN_AVISO][i])
    for y_in, hl in [(27.3, PIN_LIBRE), (29.84, PIN_LIBRE), (37.3, PIN_I2C), (39.84, PIN_I2C)]:
        px, py = xy(25.9, y_in)
        sc.pcb_th_pad(px, py, t=t, r_pad=0.80, r_hole=0.40, pad_col=COL_GOLD, ring_highlight=hl)
    sc.pcb_silk_rect(*xy(30.5, 36.2), 18.0, 33.4, t, side=+1, width=0.85)
    sc.add_plane_text(*xy(30.5, 34.0), t + 0.04, "SH1 · PRO MINI", size_mm=1.3, color="#FFFFFF", side=+1)

    # Pista trampa D5 <-> RST en Cara A
    sc.pcb_trace([xy(37.7, 30.96), xy(40.2, 35.0), xy(40.2, 43.66), xy(37.7, 43.66)], t, side=+1, color="#E64096", width=1.1)

    # --- 3. Fila inferior (y=57.2): ADAPTER1 (6p) | P1 (6p) | J_BMP280 (6p) ---
    for i in range(6):
        sc.pcb_th_pad(*xy(6.4 + 2.54 * i, 57.2), t=t, r_pad=0.84, r_hole=0.42, square=(i == 0), pad_col=COL_GOLD,
                      ring_highlight=[PIN_MASA, PIN_ALIM, PIN_SPI, PIN_SPI, PIN_SPI, PIN_SAT][i])
        sc.pcb_th_pad(*xy(24.4 + 2.54 * i, 57.2), t=t, r_pad=0.84, r_hole=0.42, square=(i == 5), pad_col=COL_GOLD,
                      ring_highlight=[PIN_MASA, PIN_MASA, PIN_ALIM, PIN_UART, PIN_UART, PIN_AVISO][i])
        sc.pcb_th_pad(*xy(40.5 + 2.54 * i, 57.2), t=t, r_pad=0.84, r_hole=0.42, square=(i == 5), pad_col=COL_GOLD,
                      ring_highlight=[PIN_I2C, PIN_I2C, PIN_I2C, PIN_I2C, PIN_MASA, PIN_ALIM][i])
    sc.add_plane_text(*xy(12.7, 53.5), t + 0.04, "SD (NO FTDI!)", size_mm=0.95, color="#FFCC99", side=+1)
    sc.add_plane_text(*xy(30.7, 54.4), t + 0.04, "P1", size_mm=1.1, color="#FFB3D9", side=+1)
    sc.add_plane_text(*xy(46.8, 53.8), t + 0.04, "BMP280", size_mm=0.95, color="#D8B4FE", side=+1)

    # --- 4. A0..A3 (4×3 borde izq.) ---
    for row in range(4):
        for col_i in range(3):
            sc.pcb_th_pad(*xy(6.2 + 2.54 * col_i, 30.8 + 2.54 * row), t=t, r_pad=0.78, r_hole=0.40,
                          square=(col_i == 0), pad_col=COL_GOLD, ring_highlight=[PIN_MASA, PIN_ALIM, PIN_EXP][col_i])
    sc.add_plane_text(*xy(8.7, 27.6), t + 0.04, "A0–A3", size_mm=1.1, color="#E2D4FA", side=+1)

    # --- 5. I2C_1 / I2C_2 (2×4 inf.-dcha.), MPU_6050 (8p borde dcho.), D7/D6 (2×3), SERIE1 (4p), SW1 (2×3), J1 (2p) ---
    for y_i2c in (43.9, 48.8):
        for i in range(4):
            sc.pcb_th_pad(*xy(44.8 + 2.54 * i, y_i2c), t=t, r_pad=0.78, r_hole=0.40, square=(i == 3),
                          pad_col=COL_GOLD, ring_highlight=[PIN_I2C, PIN_I2C, PIN_MASA, PIN_ALIM][i])
    for i in range(8):
        sc.pcb_th_pad(*xy(53.0, 18.3 + 2.54 * i), t=t, r_pad=0.80, r_hole=0.40, pad_col=COL_GOLD,
                      ring_highlight=PIN_ALIM if i == 7 else (PIN_MASA if i == 6 else PIN_I2C))
    for y_d in (25.9, 28.5):
        for i in range(3):
            sc.pcb_th_pad(*xy(42.4 + 2.54 * i, y_d), t=t, r_pad=0.76, r_hole=0.38, square=(i == 2),
                          pad_col=COL_GOLD, ring_highlight=[PIN_EXP, PIN_ALIM, PIN_MASA][i])
    for i in range(4):
        sc.pcb_th_pad(*xy(42.5 + 2.54 * i, 13.3), t=t, r_pad=0.78, r_hole=0.40, square=(i == 3),
                      pad_col=COL_GOLD, ring_highlight=[PIN_MASA, PIN_ALIM, PIN_EXP, PIN_EXP][i])
    for ix in range(2):
        for iy in range(3):
            sc.pcb_th_pad(*xy(42.0 + 3.0 * ix, 3.0 + 2.54 * iy), t=t, r_pad=0.78, r_hole=0.40,
                          square=(ix == 1 and iy == 0), pad_col=COL_GOLD, ring_highlight=PIN_ALIM)
    sc.pcb_th_pad(*xy(51.0, 3.2), t=t, r_pad=0.86, r_hole=0.44, square=True, pad_col=COL_GOLD, ring_highlight=PIN_ALIM)
    sc.pcb_th_pad(*xy(53.54, 3.2), t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_GOLD, ring_highlight=PIN_MASA)

    sc.add_plane_text(*xy(43.5, 10.6), t + 0.04, "SW1", size_mm=1.05, color="#FFFFFF", side=+1)
    sc.add_plane_text(*xy(52.2, 6.2), t + 0.04, "J1", size_mm=1.05, color="#FFCCCC", side=+1)
    sc.add_plane_text(*xy(46.2, 16.0), t + 0.04, "SERIE1", size_mm=0.95, color="#FFFFFF", side=+1)
    sc.add_plane_text(*xy(48.6, 41.2), t + 0.04, "I2C 1/2", size_mm=0.95, color="#A8F0C6", side=+1)
    sc.add_plane_text(*xy(10.5, 46.5), t + 0.04, "esero Spain", size_mm=1.7, color="#FFFFFF", side=+1)

    # --- Cara B: J_ANT1 (3 pads SMD borde sup.-dcha. junto a SW1, tras U1 r7 — ver foto_reverso.png!) ---
    ax, ay = xy(34.8, 5.2)
    sc.pcb_smd_pad(ax, ay + 1.4, 2.2, 3.0, 0.0, side=-1, color=COL_SILVER)
    sc.pcb_smd_pad(ax - 3.0, ay - 1.4, 2.2, 2.8, 0.0, side=-1, color=COL_SILVER)
    sc.pcb_smd_pad(ax + 3.0, ay - 1.4, 2.2, 2.8, 0.0, side=-1, color=COL_SILVER)
    sc.add_rect_2d(ax, ay + 1.4, -0.04, 1.0, 1.2, PIN_ANT, layer=sc.side_layer(-1, 1.5), stroke=None, flat_color=True, side=-1)
    sc.pcb_silk_rect(ax, ay, 8.6, 6.4, 0.0, side=-1, width=0.65)
    ang_b = 180.0 if b_upright_rx else 0.0
    sc.add_plane_text(ax, ay - 4.8, -0.04, "J_ANT1", size_mm=1.2, color="#FFE082", angle_deg=ang_b, side=-1)
    sc.pcb_trace([xy(37.7, 36.04), xy(24.0, 22.0), xy(10.3, 3.0)], 0.0, side=-1, width=0.95)
    sc.add_plane_text(*xy(12.5, 16.0), -0.04, "2250789A_Y6", size_mm=1.55, color="#FFFFFF", angle_deg=ang_b, side=-1)
    sc.add_plane_text(*xy(12.5, 12.4), -0.04, "ESTACION TIERRA", size_mm=1.05, color="#CFE2FA", angle_deg=ang_b, side=-1)
    sc.add_plane_text(*xy(12.5, 52.8), -0.04, "ADAPTER1 (SD)", size_mm=1.0, color="#FFCC99", angle_deg=ang_b, side=-1)
    sc.add_plane_text(*xy(47.2, 52.8), -0.04, "J_BMP280", size_mm=1.0, color="#D8B4FE", angle_deg=ang_b, side=-1)
    sc.add_plane_text(*xy(48.8, 21.5), -0.04, "MPU", size_mm=1.05, color="#A8F0C6", angle_deg=ang_b, side=-1)


# =============================================================================
# 3. PLACA ADAPTADORA DE RADIO (35,5 × 32,8 mm, 2×8 pines 2,54 mm + U1 + J3 SMA)
# =============================================================================
def draw_placa_adaptador_radio(sc: Scene3D, t=1.6):
    """Placa adaptadora RFM69HW 2,0 mm -> 2×8 pines 2,54 mm (35,5 × 32,8 × 1,6 mm, PCB azul)."""
    W, H = 35.5, 32.8
    sc.pcb_rect(W, H, t=t, color=COL_PCB_BLUE, side_color=COL_PCB_BLUE_S, corner_r=0.7)

    # 2 filas de 8 pines separadas 25,4 mm (1,0"): x = -12.7 y +12.7; y = +13.5 .. -4.28
    left_lbls  = ["RST", "DIO0", "DIO1", "DIO2", "DIO3", "DIO4", "DIO5", "3V3"]
    right_lbls = ["NC",  "NSS",  "MOSI", "MISO", "SCK",  "GND",  "ANT",  "GND"]
    l_hl = {0: PIN_RADIO, 7: PIN_ALIM}
    r_hl = {0: PIN_LIBRE, 1: PIN_RADIO, 2: PIN_SPI, 3: PIN_SPI, 4: PIN_SPI, 5: PIN_MASA, 6: PIN_ANT, 7: PIN_MASA}

    for i in range(8):
        py = 13.4 - 2.54 * i
        sc.pcb_th_pad(-12.7, py, t=t, r_pad=0.90, r_hole=0.46, square=(i == 0), pad_col=COL_GOLD, ring_highlight=l_hl.get(i))
        sc.pcb_th_pad(+12.7, py, t=t, r_pad=0.90, r_hole=0.46, square=(i == 0), pad_col=COL_GOLD, ring_highlight=r_hl.get(i))
        sc.add_plane_text(-14.6, py, t + 0.04, left_lbls[i], size_mm=0.82, color="#FFFFFF", side=+1, anchor="end")
        sc.add_plane_text(+14.6, py, t + 0.04, right_lbls[i], size_mm=0.82, color="#FFFFFF", side=+1, anchor="start")
        sc.add_plane_text(-14.6, py, -0.04, left_lbls[i], size_mm=0.82, color="#CFE2FA", side=-1, anchor="start")
        sc.add_plane_text(+14.6, py, -0.04, right_lbls[i], size_mm=0.82, color="#CFE2FA", side=-1, anchor="end")

    # Huella SMD central U1 (2×8 pads 2,0 mm, centro en y = +4.6)
    sc.pcb_silk_rect(0.0, +4.6, 16.4, 16.4, t, side=+1, width=0.85)
    for i in range(8):
        py_smd = 4.6 + 7.0 - 2.0 * i
        sc.pcb_smd_pad(-7.6, py_smd, 2.0, 1.3, t, side=+1, color=COL_SILVER)
        sc.pcb_smd_pad(+7.6, py_smd, 2.0, 1.3, t, side=+1, color=COL_SILVER)
        # Pistas de abanico desde U1 hasta los pines 2,54 mm
        py_th = 13.4 - 2.54 * i
        sc.pcb_trace([(-7.6, py_smd), (-10.2, py_smd), (-12.7, py_th)], t, side=+1, width=0.7)
        sc.pcb_trace([(+7.6, py_smd), (+10.2, py_smd), (+12.7, py_th)], t, side=+1, width=0.7)
    sc.add_plane_text(0.0, +5.4, t + 0.04, "U1", size_mm=2.2, color="#FFFFFF", side=+1)
    sc.add_plane_text(0.0, +2.6, t + 0.04, "RFM69HW", size_mm=1.15, color="#A8F0C6", side=+1)

    # Conector SMA borde inferior J3 (3 pads SMD en cara A y 2 pads GND en cara B)
    sc.pcb_smd_pad(0.0, -13.2, 2.4, 4.4, t, side=+1, color=COL_SILVER)
    sc.pcb_smd_pad(-4.2, -13.2, 2.8, 4.4, t, side=+1, color=COL_SILVER)
    sc.pcb_smd_pad(+4.2, -13.2, 2.8, 4.4, t, side=+1, color=COL_SILVER)
    sc.add_rect_2d(0.0, -13.2, t + 0.04, 1.2, 1.6, PIN_ANT, layer=sc.side_layer(+1, 1.5), stroke=None, flat_color=True, side=+1)
    sc.pcb_smd_pad(-4.2, -13.2, 2.8, 4.4, 0.0, side=-1, color=COL_SILVER)
    sc.pcb_smd_pad(+4.2, -13.2, 2.8, 4.4, 0.0, side=-1, color=COL_SILVER)
    sc.pcb_trace([(+7.6, -0.4), (+5.0, -6.5), (0.0, -13.2)], t, side=+1, width=0.95)
    sc.add_plane_text(0.0, -9.2, t + 0.04, "J3 (SMA)", size_mm=1.15, color="#FFE082", side=+1)

    # Serigrafía en reverso
    sc.add_plane_text(0.0, +4.0, -0.04, "esero Spain", size_mm=2.1, color="#FFFFFF", side=-1)
    sc.add_plane_text(0.0, +0.2, -0.04, "ADAPTADOR RFM69", size_mm=1.2, color="#CFE2FA", side=-1)
    sc.add_plane_text(0.0, -3.2, -0.04, "2.0mm -> 2.54mm (1.0\")", size_mm=1.0, color="#A8C8EC", side=-1)


# =============================================================================
# 4. SHIELD PARA ARDUINO UNO (22507084A-V2-201103, 53,3 × 68,6 mm)
# =============================================================================
def draw_shield_uno(sc: Scene3D, t=1.6):
    """Shield de prácticas ESERO para Arduino UNO R3 (68,6 × 53,3 × 1,6 mm, PCB azul oscuro).
    Orientación apaisada estándar UNO (izq.=USB, dcha.=borde corto):
    Cabeceras UNO (10+8 arriba, 8+6 abajo), LEDs D1-D3 + RL1-RL3, I2C J1/J2, bloque GND 6p + J4 3p,
    microSD J5 (6p), potenciómetro RV1 (3p), pulsadores SW1/SW2 + RPU1/RPU2, 4 taladros UNO.
    """
    W, H = 68.6, 53.3
    sc.pcb_rect(W, H, t=t, color=COL_PCB_BLUE, side_color=COL_PCB_BLUE_S, corner_r=0.9)

    # 4 taladros estándar UNO
    for hx, hy in [(-19.0, 24.0), (-20.3, -24.1), (31.8, 11.4), (31.8, -16.5)]:
        sc.pcb_mounting_hole(hx, hy, r_hole=1.6, r_ring=2.2, t=t, plated=False)

    # Cabeceras laterales Arduino UNO (paso 2,54 mm)
    for i in range(10):
        sc.pcb_th_pad(-11.4 + 2.54 * i, +24.1, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_GOLD,
                      ring_highlight={0: PIN_I2C, 1: PIN_I2C, 3: PIN_MASA, 4: PIN_SPI, 5: PIN_SPI, 6: PIN_SPI, 7: PIN_RADIO}.get(i))
    for i in range(8):
        sc.pcb_th_pad(+15.2 + 2.54 * i, +24.1, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_GOLD,
                      ring_highlight={6: PIN_UART, 7: PIN_UART}.get(i))
    for i in range(8):
        sc.pcb_th_pad(-6.3 + 2.54 * i, -24.1, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_GOLD,
                      ring_highlight={3: PIN_ALIM, 4: PIN_ALIM, 5: PIN_MASA, 6: PIN_MASA}.get(i))
    for i in range(6):
        sc.pcb_th_pad(+16.5 + 2.54 * i, -24.1, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_GOLD,
                      ring_highlight={4: PIN_I2C, 5: PIN_I2C}.get(i))

    # 3 LEDs D1, D2, D3 + 3 resistencias RL1, RL2, RL3 (zona centro-arriba)
    for idx, lx in enumerate([-6.0, +2.0, +10.0]):
        sc.pcb_silk_circle(lx, +5.5, 2.9, t, side=+1, width=0.7)
        sc.pcb_th_pad(lx, +6.8, t=t, r_pad=0.78, r_hole=0.40, pad_col=COL_GOLD, ring_highlight=PIN_EXP)
        sc.pcb_th_pad(lx, +4.2, t=t, r_pad=0.78, r_hole=0.40, square=True, pad_col=COL_GOLD, ring_highlight=PIN_MASA)
        sc.add_plane_text(lx, +1.2, t + 0.04, f"D{idx+1}", size_mm=1.0, color="#FFFFFF", side=+1)
        # Resistencia RL1..RL3 encima
        sc.pcb_th_pad(lx, +11.5, t=t, r_pad=0.76, r_hole=0.38, pad_col=COL_GOLD)
        sc.pcb_th_pad(lx, +18.8, t=t, r_pad=0.76, r_hole=0.38, pad_col=COL_GOLD)
        sc.pcb_silk_rect(lx, +15.15, 2.2, 5.2, t, side=+1, width=0.6)
        sc.add_plane_text(lx + 2.2, +15.15, t + 0.04, f"RL{idx+1}", size_mm=0.85, color="#CFE2FA", angle_deg=90, side=+1)

    # Conectores I2C J1 y J2 (4 pines c/u, zona derecha-abajo)
    for jx, lbl in [(+25.0, "J2"), (+20.2, "J1")]:
        for i in range(4):
            sc.pcb_th_pad(jx, -10.0 - 2.54 * i, t=t, r_pad=0.80, r_hole=0.40, square=(i == 0),
                          pad_col=COL_GOLD, ring_highlight=[PIN_ALIM, PIN_MASA, PIN_I2C, PIN_I2C][i])
        sc.add_plane_text(jx, -7.2, t + 0.04, lbl, size_mm=1.05, color="#A8F0C6", side=+1)

    # Bloque GND (6 pines) + J4 (3 pines) en centro-abajo
    for i in range(6):
        sc.pcb_th_pad(+2.5 + 2.54 * i, -5.0, t=t, r_pad=0.80, r_hole=0.40, square=(i == 0), pad_col=COL_GOLD, ring_highlight=PIN_MASA)
    sc.pcb_silk_rect(+8.85, -5.0, 15.6, 2.6, t, side=+1, width=0.65)
    sc.add_plane_text(+8.85, -2.5, t + 0.04, "GND (6p)", size_mm=0.9, color="#DCE8F8", side=+1)
    for i in range(3):
        sc.pcb_th_pad(-6.5 + 2.54 * i, -5.0, t=t, r_pad=0.80, r_hole=0.40, square=(i == 2), pad_col=COL_GOLD, ring_highlight=PIN_EXP)
    sc.add_plane_text(-4.0, -2.5, t + 0.04, "J4", size_mm=1.0, color="#FFFFFF", side=+1)

    # Conector microSD J5 (6 pines, zona izq.-arriba)
    for i in range(6):
        sc.pcb_th_pad(-26.0 + 2.54 * i, +9.0, t=t, r_pad=0.84, r_hole=0.42, square=(i == 5), pad_col=COL_GOLD,
                      ring_highlight=[PIN_MASA, PIN_ALIM, PIN_SPI, PIN_SPI, PIN_SPI, PIN_SAT][i])
    sc.pcb_silk_rect(-19.65, +9.0, 15.6, 2.6, t, side=+1, width=0.7)
    sc.add_plane_text(-19.65, +12.2, t + 0.04, "J5 · SD", size_mm=1.1, color="#FFCC99", side=+1)

    # Potenciómetro RV1 (3 pines en triángulo, centro-dcha.-abajo)
    sc.pcb_th_pad(+12.0, -15.0, t=t, r_pad=0.88, r_hole=0.45, pad_col=COL_GOLD, ring_highlight=PIN_SAT)
    sc.pcb_th_pad(+3.5, -12.5, t=t, r_pad=0.88, r_hole=0.45, pad_col=COL_GOLD, ring_highlight=PIN_MASA)
    sc.pcb_th_pad(+3.5, -17.5, t=t, r_pad=0.88, r_hole=0.45, pad_col=COL_GOLD, ring_highlight=PIN_ALIM)
    sc.pcb_silk_rect(+7.5, -15.0, 9.6, 9.6, t, side=+1, width=0.7)
    sc.add_plane_text(+7.5, -15.0, t + 0.04, "RV1", size_mm=1.25, color="#FFFFFF", side=+1)

    # Pulsadores SW1, SW2 (2×2 pines) + RPU1, RPU2 (zona izq.-abajo)
    for sx, lbl, ry_r in [(-11.0, "SW1", "RPU2"), (-21.0, "SW2", "RPU1")]:
        sc.pcb_silk_rect(sx, -12.0, 6.4, 6.4, t, side=+1, width=0.65)
        for dx in (-2.25, +2.25):
            for dy in (-3.25, +3.25):
                sc.pcb_th_pad(sx + dx, -12.0 + dy, t=t, r_pad=0.76, r_hole=0.38, pad_col=COL_GOLD, ring_highlight=PIN_EXP)
        sc.add_plane_text(sx, -12.0, t + 0.04, lbl, size_mm=1.05, color="#FFFFFF", side=+1)
        # Resistencia pull-up debajo
        sc.pcb_th_pad(sx - 3.6, -19.2, t=t, r_pad=0.74, r_hole=0.38, pad_col=COL_GOLD)
        sc.pcb_th_pad(sx + 3.6, -19.2, t=t, r_pad=0.74, r_hole=0.38, pad_col=COL_GOLD)
        sc.pcb_silk_rect(sx, -19.2, 5.0, 2.0, t, side=+1, width=0.55)
        sc.add_plane_text(sx, -16.8, t + 0.04, ry_r, size_mm=0.85, color="#CFE2FA", side=+1)

    # Serigrafía en ambas caras
    sc.add_plane_text(-24.0, -2.0, t + 0.04, "esero Spain", size_mm=1.8, color="#FFFFFF", side=+1)
    sc.add_plane_text(0.0, +2.0, -0.04, "22507084A-V2-201103", size_mm=2.0, color="#FFFFFF", side=-1)
    sc.add_plane_text(0.0, -2.5, -0.04, "SHIELD PRACTICAS UNO R3", size_mm=1.25, color="#CFE2FA", side=-1)
    sc.pcb_trace([(-26.0, +9.0), (-11.4 + 2.54 * 7, +24.1)], 0.0, side=-1, width=0.9)
    sc.pcb_trace([(+20.2, -15.08), (-11.4, +24.1)], 0.0, side=-1, width=0.85)
