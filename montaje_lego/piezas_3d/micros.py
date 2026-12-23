#!/usr/bin/env python3
"""Modelos 3D detallados de microcontroladores y USB del kit CanSat ESERO:
1. Arduino Pro Mini 3,3 V / 8 MHz (clon The Simple Pro-Mini, 35 pads/pines)
2. Adaptador USB-serie FT232RL (módulo YP-05, 27 puntos de conexión)
3. Arduino UNO R3 (clon CH340G, 32 pines principales + 32 paralelos + 6 ICSP + 12 extra + 4 X1)
4. Cable USB A–B (conectores macho USB-A y USB-B con pines internos y malla translúcida)
"""
import math
import numpy as np
from .engine import (
    Scene3D, INK_DARK, INK_SOFT, lighten, darken,
    COL_PCB_BLUE, COL_PCB_BLUE_S, COL_PCB_RED, COL_PCB_RED_S,
    COL_GOLD, COL_SILVER, COL_STEEL, COL_COPPER, COL_PLASTIC_BK, COL_PLASTIC_DK,
    COL_IC_BODY, COL_IC_TOP, COL_BTN_RED, COL_CERAMIC, COL_WHITE,
    PIN_ALIM, PIN_MASA, PIN_SPI, PIN_RADIO, PIN_I2C, PIN_UART, PIN_SAT, PIN_AVISO, PIN_EXP,
)


# =============================================================================
# 1. ARDUINO PRO MINI 3,3 V / 8 MHz ("The Simple Pro-Mini")
# =============================================================================
def draw_pro_mini(sc: Scene3D, show_male_pins=False, pin_side=-1, t=1.5, seated=False):
    """Arduino Pro Mini 3,3 V / 8 MHz (18,0 × 33,0 × 1,5 mm).
    Orientación vertical: conector FTDI (6 pines) abajo (-Y), A7/A6/GND arriba (+Y).
    Incluye los 35 pads/pines completos, ATmega328P TQFP-32 a 45°, resonador 8 MHz,
    regulador SOT-23-5, diodo SOD-123, botón RESET rojo, 2 LEDs (L + PWR),
    2 tantalios naranjas, resistencias/MLCC SMD y serigrafía completa en ambas caras.
    """
    W, H = 18.0, 33.0
    sc.pcb_rect(W, H, t=t, color=COL_PCB_BLUE, side_color=COL_PCB_BLUE_S, corner_r=0.4)

    # Coordenadas reales paso 2,54 mm (centradas)
    # 12 pines laterales en y = +13.97 .. -13.97 (11 pasos = 27.94 mm)
    ys12 = [13.97 - 2.54 * i for i in range(12)]
    left_xy  = [(-7.62, y) for y in ys12]
    right_xy = [(+7.62, y) for y in ys12]
    # 6 pines FTDI abajo (-Y = -15.24)
    ftdi_xy  = [(-6.35 + 2.54 * i, -15.24) for i in range(6)]
    # 3 pines superiores A7, A6, GND (+Y = +15.24)
    top3_xy  = [(-2.54, 15.24), (0.0, 15.24), (2.54, 15.24)]
    # 2 pads interiores A4, A5 (desplazados a la izq. junto a A2/A3/VCC)
    i2c_xy   = [(-5.08, -2.54), (-5.08, -5.08)]

    left_lbls  = ["10", "11", "12", "13", "A0", "A1", "A2", "A3", "VCC", "RST", "GND", "RAW"]
    right_lbls = ["9",  "8",  "7",  "6",  "5",  "4",  "3",  "2",  "GND", "RST", "RXI", "TXO"]
    ftdi_lbls  = ["GND", "GND", "VCC", "RXI", "TXO", "DTR"]
    top3_lbls  = ["A7", "A6", "GND"]
    i2c_lbls   = ["A4", "A5"]

    # Colores de aro semántico sutil en pines críticos
    left_rings = {0: PIN_RADIO, 1: PIN_SPI, 2: PIN_SPI, 3: PIN_SPI, 8: PIN_ALIM, 10: PIN_MASA}
    right_rings = {3: PIN_SAT, 4: PIN_AVISO, 5: PIN_SAT, 6: PIN_RADIO, 7: PIN_I2C, 8: PIN_MASA, 10: PIN_UART, 11: PIN_UART}
    ftdi_rings = {0: PIN_MASA, 1: PIN_MASA, 2: PIN_ALIM, 3: PIN_UART, 4: PIN_UART, 5: PIN_AVISO}

    # Pads pasantes (35 totales) visibles por ambas caras
    for i, (px, py) in enumerate(left_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.88, r_hole=0.45, pad_col=COL_SILVER,
                      ring_highlight=left_rings.get(i))
        sc.add_plane_text(px + 1.85, py, t + 0.04, left_lbls[i], size_mm=0.92,
                          color="#F0F6FC", side=+1, anchor="start")
        sc.add_plane_text(px + 1.85, py, -0.04, left_lbls[i], size_mm=0.88,
                          color="#CFE0F5", side=-1, anchor="end")

    for i, (px, py) in enumerate(right_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.88, r_hole=0.45, pad_col=COL_SILVER,
                      ring_highlight=right_rings.get(i))
        sc.add_plane_text(px - 1.85, py, t + 0.04, right_lbls[i], size_mm=0.92,
                          color="#F0F6FC", side=+1, anchor="end")
        sc.add_plane_text(px - 1.85, py, -0.04, right_lbls[i], size_mm=0.88,
                          color="#CFE0F5", side=-1, anchor="start")

    for i, (px, py) in enumerate(ftdi_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.88, r_hole=0.45, square=(i == 0), pad_col=COL_SILVER,
                      ring_highlight=ftdi_rings.get(i))
        sc.add_plane_text(px, py + 1.85, t + 0.04, ftdi_lbls[i], size_mm=0.72,
                          color="#F0F6FC", angle_deg=90, side=+1)
        sc.add_plane_text(px, py + 1.85, -0.04, ftdi_lbls[i], size_mm=0.72,
                          color="#CFE0F5", angle_deg=90, side=-1)

    for i, (px, py) in enumerate(top3_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_SILVER)
        sc.add_plane_text(px, py - 1.55, t + 0.04, top3_lbls[i], size_mm=0.82,
                          color="#F0F6FC", side=+1)
        sc.add_plane_text(px, py - 1.55, -0.04, top3_lbls[i], size_mm=0.80,
                          color="#CFE0F5", side=-1)

    for i, (px, py) in enumerate(i2c_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.86, r_hole=0.44, pad_col=COL_SILVER,
                      ring_highlight=PIN_I2C)
        sc.add_plane_text(px + 1.35, py + 0.1, t + 0.04, i2c_lbls[i], size_mm=0.78,
                          color="#A8F0C6", side=+1, anchor="start")
        sc.add_plane_text(px + 1.35, py + 0.1, -0.04, i2c_lbls[i], size_mm=0.78,
                          color="#A8F0C6", side=-1, anchor="end")

    # Tiras macho soldadas (2×12 + 6 FTDI + 2 I2C; si seated=True, las agujas quedan ocultas dentro del zócalo!)
    if show_male_pins:
        plen = 0.0 if seated else 4.6
        sc.male_header_strip(left_xy,  z_bot=0.0, z_top=t, side=pin_side, pin_len=plen)
        sc.male_header_strip(right_xy, z_bot=0.0, z_top=t, side=pin_side, pin_len=plen)
        sc.male_header_strip(ftdi_xy,  z_bot=0.0, z_top=t, side=pin_side, pin_len=plen)
        sc.male_header_strip(i2c_xy,   z_bot=0.0, z_top=t, side=pin_side, pin_len=plen)

    # --- Pistas sutiles bajo máscara (ambas caras) ---
    for px, py in left_xy[:6]:
        sc.pcb_trace([(px, py), (px + 2.5, py), (0.0, 2.5)], t, side=+1, width=0.55)
    for px, py in right_xy[:6]:
        sc.pcb_trace([(px, py), (px - 2.5, py), (0.0, 2.5)], t, side=+1, width=0.55)
    sc.pcb_trace([(-5.08, -2.54), (-2.0, -1.0), (0.0, 1.5)], 0.0, side=-1, width=0.65)
    sc.pcb_trace([(-5.08, -5.08), (-2.5, -3.5), (-0.5, 0.5)], 0.0, side=-1, width=0.65)
    sc.pcb_trace([(-6.35, -15.24), (-6.35, -11.4), (-7.62, -11.4)], 0.0, side=-1, width=0.7)
    sc.pcb_trace([(1.27, -15.24), (3.8, -11.4), (7.62, -11.4)], 0.0, side=-1, width=0.7)

    # --- Cara A (componentes) ---
    # ATmega328P TQFP-32 rotado 45° en centro-superior
    sc.smd_ic_tqfp(0.0, 2.2, t, body=6.8, h=1.0, pins_per_side=8, yaw=45.0, label="328P", side=+1)
    # Pulsador RESET SMD arriba del MCU (actuador rojo)
    sc.tact_switch_smd(0.0, 10.6, t, w=4.0, h=3.0, t=1.25, btn_col=COL_BTN_RED, side=+1)
    sc.add_plane_text(0.0, 8.2, t + 0.04, "RST", size_mm=0.85, color="#F0F6FC", side=+1)
    # Resonador cerámico/metálico 8 MHz abajo-derecha del MCU
    sc.smd_crystal(3.2, -3.4, t, w=3.2, h=1.6, t=0.85, yaw=90.0, label="8M", side=+1)
    # Regulador LDO SOT-23-5 (MIC5205-3.3) centro-inferior
    sc.smd_ic_sot23(-0.3, -8.5, t, n_pins=5, yaw=0.0, label="LDO", side=+1)
    # Diodo de protección SMD (SOD-123) bajo el regulador (misma capa 4.0)
    L_comp = sc.side_layer(+1, 4.0)
    sc.add_box(-0.3, -11.5, t, 3.0, 1.5, 1.0, COL_IC_BODY, layer=L_comp,
               stroke=INK_DARK, stroke_w=0.35, top_color=COL_IC_TOP)
    sc.add_rect_2d(-1.1, -11.5, t + 1.03, 0.45, 1.35, COL_SILVER, layer=L_comp, stroke=None, side=+1, z_bias=0.10)
    # 2 LEDs SMD: L (D13 verde) arriba-dcha y PWR (rojo) centro-inf
    sc.smd_led(4.4, 13.3, t, color_name="green", size="0603", yaw=0.0, side=+1)
    sc.add_plane_text(4.4, 14.6, t + 0.04, "L", size_mm=0.8, color="#A8F0C6", side=+1)
    sc.smd_resistor(2.4, 13.3, t, size="0603", code="102", side=+1)

    sc.smd_led(-0.3, -5.8, t, color_name="red", size="0603", yaw=0.0, side=+1)
    sc.add_plane_text(1.4, -5.8, t + 0.04, "PWR", size_mm=0.72, color="#FFCCCC", side=+1, anchor="start")
    sc.smd_resistor(-2.4, -5.8, t, size="0603", code="102", side=+1)

    # 2 Condensadores de tantalio naranjas (izq junto a VCC/RST y der junto a GND/RST)
    sc.smd_cap(-4.2, -8.8, t, size="A", yaw=90.0, tantalum=True, side=+1)
    sc.smd_cap(+4.2, -8.2, t, size="A", yaw=90.0, tantalum=True, side=+1)
    # Pasivos SMD adicionales (MLCC y resistencias pull-up 10k)
    sc.smd_cap(-3.8, 7.6, t, size="0603", yaw=0.0, side=+1)
    sc.smd_cap(-3.8, 9.6, t, size="0603", yaw=0.0, side=+1)
    sc.smd_resistor(3.8, 6.2, t, size="0603", yaw=90.0, code="103", side=+1)
    sc.smd_resistor(-4.0, -12.4, t, size="0603", yaw=0.0, code="151", side=+1)
    sc.smd_cap(3.8, -12.0, t, size="0603", yaw=0.0, side=+1)

    # --- Cara B (reverso: serigrafía real "The Simple Pro-Mini" + tabla 8MHz/3V3) ---
    sc.pcb_silk_rect(-7.62, 0.0, 2.3, 30.2, 0.0, side=-1, width=0.55)
    sc.pcb_silk_rect(+7.62, 0.0, 2.3, 30.2, 0.0, side=-1, width=0.55)
    sc.pcb_silk_rect(0.0, -15.24, 15.0, 2.3, 0.0, side=-1, width=0.55)
    sc.add_plane_text(+0.2, 10.5, -0.04, "The Simple", size_mm=1.25, color="#F0F6FC", side=-1)
    sc.add_plane_text(+0.2, 7.6, -0.04, "Pro-Mini", size_mm=1.45, color="#FFEB99", side=-1)
    # Tabla de casillas de frecuencia y tensión centrada en zona despejada
    for iy, lbl in enumerate(["8MHz [x]", "16MHz [ ]", "20MHz [ ]", "3V3 [x]"]):
        sc.add_plane_text(+0.6, 3.8 - 2.3 * iy, -0.04, lbl, size_mm=0.95, color="#DCE8F8", side=-1)


# =============================================================================
# 2. ADAPTADOR USB-SERIE FT232RL (MÓDULO YP-05)
# =============================================================================
def draw_ft232rl(sc: Scene3D, jumper_3v3=True, t=1.6):
    """Adaptador USB-serie FT232RL (módulo YP-05, 36,0 × 17,5 × 1,6 mm, PCB ROJA).
    Mini-USB dorado a la izquierda (-X), 6 pines acodados a la derecha (+X),
    selector 3.3V/VCC/5V con jumper negro, FT232RL SSOP-28, 3 LEDs (TX, RX, PWR),
    18 pads laterales (9+9), tantalio A106 y serigrafía trasera 'YP-05'.
    """
    W, H = 36.0, 17.5
    sc.pcb_rect(W, H, t=t, color=COL_PCB_RED, side_color=COL_PCB_RED_S, corner_r=0.5)

    # 6 pines acodados en borde derecho (x = +16.4, y = +6.35 .. -6.35)
    p6_xy = [(16.4, 6.35 - 2.54 * i) for i in range(6)]
    p6_lbls = ["GND", "CTS", "VCC", "TXD", "RXD", "DTR"]
    p6_rings = [PIN_MASA, PIN_UART, PIN_ALIM, PIN_UART, PIN_UART, PIN_AVISO]
    for i, (px, py) in enumerate(p6_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.88, r_hole=0.45, square=(i == 0),
                      pad_col=COL_SILVER, ring_highlight=p6_rings[i])
        sc.add_plane_text(px - 2.4, py, t + 0.04, p6_lbls[i], size_mm=0.82,
                          color="#FFFFFF", side=+1, anchor="end")
        sc.add_plane_text(px - 2.0, py, -0.04, p6_lbls[i], size_mm=0.85,
                          color="#FFE0E0", side=-1, anchor="start")
    # Tira macho acodada saliendo hacia +X por la cara superior
    sc.male_header_strip(p6_xy, z_bot=0.0, z_top=t, side=+1, pin_len=6.2,
                         right_angle_dir=(1.0, 0.0), pin_colors=[COL_SILVER] * 6)

    # Selector de tensión 3 pines (arriba=3.3V, centro=VCC, abajo=5V)
    sel_xy = [(11.6, 2.54), (11.6, 0.0), (11.6, -2.54)]
    for i, (px, py) in enumerate(sel_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.85, r_hole=0.44, pad_col=COL_SILVER,
                      ring_highlight=PIN_ALIM if i == 0 else None)
    sc.add_plane_text(11.6, 4.3, t + 0.04, "3.3V", size_mm=0.85, color="#FFEB99", side=+1)
    sc.add_plane_text(11.6, -4.3, t + 0.04, "5V", size_mm=0.85, color="#FFFFFF", side=+1)
    sc.male_header_strip(sel_xy, z_bot=0.0, z_top=t, side=+1, pin_len=5.8,
                         pin_colors=[COL_GOLD, COL_GOLD, COL_GOLD])
    # Capuchón jumper negro puenteando 3.3V y centro (misma capa 4.0 que los pines!)
    jy = 1.27 if jumper_3v3 else -1.27
    L_comp = sc.side_layer(+1, 4.0)
    sc.add_box(11.6, jy, t + 2.6, 2.55, 5.05, 5.8, COL_PLASTIC_BK, layer=L_comp,
               stroke=INK_DARK, stroke_w=0.5, top_color=lighten(COL_PLASTIC_BK, 16))
    sc.add_rect_2d(11.6, jy, t + 8.43, 1.1, 3.2, COL_GOLD, layer=L_comp, stroke=None, side=+1, z_bias=0.10)

    # 9 pads superiores + 9 pads inferiores sin poblar (paso 2,54 mm)
    top9_lbls = ["DCD", "DSR", "GND", "RI", "RXD", "VCC", "RTS", "DTR", "TXD"]
    bot9_lbls = ["PWR", "TEN", "SLP", "CTS", "3V3", "5V",  "RXL", "TXL", "GND"]
    for i in range(9):
        px = -9.6 + 2.54 * i
        sc.pcb_th_pad(px, +7.55, t=t, r_pad=0.80, r_hole=0.42, pad_col=COL_SILVER)
        sc.add_plane_text(px, +5.85, t + 0.04, top9_lbls[i], size_mm=0.68, color="#FFFFFF", angle_deg=90, side=+1)
        sc.pcb_th_pad(px, -7.55, t=t, r_pad=0.80, r_hole=0.42, pad_col=COL_SILVER)
        sc.add_plane_text(px, -5.85, t + 0.04, bot9_lbls[i], size_mm=0.68, color="#FFFFFF", angle_deg=90, side=+1)

    # --- Cara A: Mini-USB dorado a la izquierda (-X), todo en capa unificada L_comp ---
    sc.add_box(-15.5, 0.0, t, 9.0, 7.6, 3.9, COL_GOLD, layer=L_comp, metallic=True,
               stroke=INK_DARK, stroke_w=0.65, top_color=lighten(COL_GOLD, 18))
    # Boca oscura del Mini-USB sobre la cara -X (normal hacia -X con cull=True -> nunca atraviesa en reverso!)
    x_m = -20.02
    sc.add_poly([[x_m, +3.1, t + 0.55], [x_m, -3.1, t + 0.55],
                 [x_m, -3.1, t + 3.25], [x_m, +3.1, t + 3.25]],
                COL_PLASTIC_DK, layer=L_comp, stroke=INK_DARK, stroke_w=0.35, cull=True, z_bias=0.06)
    # 5 patillas SMD traseras del Mini-USB estrictamente fuera del cuerpo (x = -11.0 + 0.45 = -10.55)
    for k in range(5):
        sc.add_box(-10.55, -1.6 + 0.8 * k, t, 0.9, 0.32, 0.35, COL_SILVER, layer=L_comp, metallic=True, stroke_w=0.2)

    # FT232RL SSOP-28 horizontal (14+14 pines)
    sc.smd_ic_soic(3.4, 0.0, t, w=5.3, length=10.2, h=1.6, pins_per_side=14, yaw=90.0, label="FT232RL", side=+1)

    # Tantalio negro A106 + MLCC en esquina sup-izq (misma capa L_comp)
    sc.add_box(-13.8, 5.1, t, 3.2, 1.6, 1.4, COL_IC_BODY, layer=L_comp,
               stroke=INK_DARK, stroke_w=0.35, top_color=COL_IC_TOP)
    sc.add_rect_2d(-14.9, 5.1, t + 1.43, 0.55, 1.4, COL_WHITE, layer=L_comp, stroke=None, side=+1, z_bias=0.08)
    sc.add_plane_text(-13.5, 5.1, t + 1.45, "A106", size_mm=0.62, color="#E0E6EE", side=+1, layer=L_comp, z_bias=0.14)
    sc.smd_cap(-17.0, 5.1, t, size="0603", yaw=90.0, side=+1)

    # Matriz central en recuadro blanco (3 resistencias arriba + MLCC + LED TX + LED RX abajo)
    sc.pcb_silk_rect(-6.0, 0.0, 6.4, 5.4, t, side=+1, color="#FFFFFF", width=0.65)
    sc.smd_resistor(-8.0, +1.4, t, size="0603", yaw=90.0, code="0", side=+1)
    sc.smd_resistor(-6.0, +1.4, t, size="0603", yaw=90.0, code="102", side=+1)
    sc.smd_resistor(-4.0, +1.4, t, size="0603", yaw=90.0, code="102", side=+1)
    sc.smd_cap(-8.0, -1.4, t, size="0603", yaw=90.0, side=+1)
    sc.smd_led(-6.0, -1.4, t, color_name="green", size="0603", yaw=90.0, side=+1)
    sc.smd_led(-4.0, -1.4, t, color_name="red", size="0603", yaw=90.0, side=+1)
    sc.add_plane_text(-6.0, -3.5, t + 0.04, "TX", size_mm=0.72, color="#FFFFFF", side=+1)
    sc.add_plane_text(-4.0, -3.5, t + 0.04, "RX", size_mm=0.72, color="#FFFFFF", side=+1)

    # LED PWR + resistencia 102 bajo el USB
    sc.smd_led(-16.2, -5.2, t, color_name="red", size="0603", yaw=0.0, side=+1)
    sc.smd_resistor(-13.4, -5.2, t, size="0603", yaw=0.0, code="102", side=+1)
    sc.add_plane_text(-16.2, -6.6, t + 0.04, "PWR", size_mm=0.72, color="#FFFFFF", side=+1)

    # --- Cara B (reverso: YP-05 + 2 taladros de centrado del Mini-USB + pistas) ---
    sc.pcb_silk_rect(1.0, 0.0, 12.0, 5.2, 0.0, side=-1, color="#FFFFFF", width=0.85)
    sc.add_plane_text(1.0, 0.0, -0.04, "YP-05", size_mm=2.2, color="#FFFFFF", side=-1)
    # 2 pivotes/taladros pasantes de centrado del Mini-USB
    for py in (-2.2, +2.2):
        sc.add_disk(-14.5, py, -0.03, 0.75, COL_PLASTIC_DK, n_seg=12,
                    layer=sc.side_layer(-1, 1.0), stroke=INK_DARK, stroke_w=0.35, flat_color=True, side=-1)
    sc.pcb_trace([(-10.5, 0.0), (0.0, 0.0), (11.6, 0.0), (16.4, 1.27)], 0.0, side=-1, color="#D84C50", width=0.8)
    sc.pcb_trace([(3.4, 3.5), (12.0, 3.5), (16.4, -1.27)], 0.0, side=-1, color="#D84C50", width=0.7)


# =============================================================================
# 3. ARDUINO UNO R3 (CLON CH340G)
# =============================================================================
def draw_arduino_uno(sc: Scene3D, t=1.6):
    """Arduino UNO R3 clon CH340G (68,6 × 53,4 × 1,6 mm, PCB azul oscuro).
    Orientación horizontal: USB-B y Jack DC a la izquierda (-X), ICSP a la derecha (+X),
    DIGITAL arriba (+Y), POWER + ANALOG IN abajo (-Y).
    Incluye los 32 pines hembra principales + 32 pads paralelos + 6 ICSP + 12 bloque 3×4 + 4 X1,
    ATmega328P TQFP-32 (0°), CH340G SOIC-16, cristal 12 MHz, resonador 16 MHz,
    regulador 5 V SOT-223, U5 3,3 V SOT-23-5, op-amp SOIC-8, 2 electrolíticos 47µF,
    4 LEDs (L, TX, RX, ON), pulsador RESET y 4 taladros de fijación.
    """
    W, H = 68.6, 53.4
    sc.pcb_rect(W, H, t=t, color=COL_PCB_BLUE, side_color=COL_PCB_BLUE_S, corner_r=0.9)

    # 4 taladros de fijación reales del UNO R3
    for hx, hy in [(-19.0, 24.0), (-20.3, -24.1), (31.8, 11.4), (31.8, -16.5)]:
        sc.pcb_mounting_hole(hx, hy, r_hole=1.6, r_ring=2.5, t=t)

    # --- 4 zócalos hembra principales (32 pines totales) + 32 pads paralelos interiores ---
    # DIGITAL sup (10 pines, arriba-izq -> centro): SCL, SDA, AREF, GND, 13, 12, ~11, ~10, ~9, 8
    dig10_xy = [(-11.4 + 2.54 * i, 24.1) for i in range(10)]
    dig10_lbl = ["SCL", "SDA", "AREF", "GND", "13", "12", "~11", "~10", "~9", "8"]
    # DIGITAL inf (8 pines, centro -> dcha): 7, ~6, ~5, 4, ~3, 2, TX1, RX0 (paso extra 1.27 mm entre D8 y D7!)
    dig8_xy = [(15.2 + 2.54 * i, 24.1) for i in range(8)]
    dig8_lbl = ["7", "~6", "~5", "4", "~3", "2", "TX1", "RX0"]

    # POWER (8 pines, abajo-izq -> centro): NC, IOREF, RST, 3.3V, 5V, GND, GND, VIN
    pwr8_xy = [(-6.3 + 2.54 * i, -24.1) for i in range(8)]
    pwr8_lbl = ["NC", "IOREF", "RST", "3V3", "5V", "GND", "GND", "VIN"]
    # ANALOG IN (6 pines, centro -> dcha): A0..A5
    ana6_xy = [(16.5 + 2.54 * i, -24.1) for i in range(6)]
    ana6_lbl = ["A0", "A1", "A2", "A3", "A4", "A5"]

    for grp, lbls, dy_in, dy_txt, hl in [
        (dig10_xy, dig10_lbl, -2.54, -4.6, {0: PIN_I2C, 1: PIN_I2C, 3: PIN_MASA, 4: PIN_SPI, 5: PIN_SPI, 6: PIN_SPI, 7: PIN_RADIO}),
        (dig8_xy,  dig8_lbl,  -2.54, -4.6, {6: PIN_UART, 7: PIN_UART}),
        (pwr8_xy,  pwr8_lbl,  +2.54, +4.6, {3: PIN_ALIM, 4: PIN_ALIM, 5: PIN_MASA, 6: PIN_MASA}),
        (ana6_xy,  ana6_lbl,  +2.54, +4.6, {4: PIN_I2C, 5: PIN_I2C}),
    ]:
        sc.female_header_strip(grp, z_surf=t, side=+1, height=8.5, show_legs=True, leg_len=1.8, z_opp=0.0,
                               pin_highlights=hl)
        for i, (px, py) in enumerate(grp):
            sc.pcb_th_pad(px, py, t=t, r_pad=0.88, r_hole=0.45, pad_col=COL_SILVER)
            # Pad paralelo interior sin poblar
            sc.pcb_th_pad(px, py + dy_in, t=t, r_pad=0.78, r_hole=0.40, pad_col=COL_SILVER)
            sc.add_plane_text(px, py + dy_txt, t + 0.04, lbls[i], size_mm=1.0,
                              color="#F0F6FC", angle_deg=90, side=+1)

    # ICSP (2×3 pines macho en borde derecho)
    icsp_xy = [(29.0 + 2.54 * ix, -2.54 + 2.54 * iy) for ix in range(2) for iy in range(3)]
    for px, py in icsp_xy:
        sc.pcb_th_pad(px, py, t=t, r_pad=0.84, r_hole=0.42, pad_col=COL_SILVER)
    sc.male_header_strip(icsp_xy, z_bot=0.0, z_top=t, side=+1, pin_len=5.8, pin_colors=[COL_GOLD] * 6)
    sc.add_plane_text(25.2, 0.0, t + 0.04, "ICSP", size_mm=1.15, color="#FFFFFF", angle_deg=90, side=+1)

    # Bloque extra 3×4 sin poblar junto a ANALOG IN (12 pads)
    for ix in range(4):
        for iy in range(3):
            px = 16.5 + 2.54 * ix
            py = -16.8 + 2.54 * iy
            sc.pcb_th_pad(px, py, t=t, r_pad=0.76, r_hole=0.38, pad_col=COL_SILVER)
    # Cabecera X1 (4 pads junto a CH340G)
    for iy in range(4):
        sc.pcb_th_pad(-10.5, -9.5 + 2.54 * iy, t=t, r_pad=0.76, r_hole=0.38, pad_col=COL_SILVER)
    sc.add_plane_text(-10.5, -11.6, t + 0.04, "X1", size_mm=0.95, color="#FFFFFF", side=+1)

    # --- Conectores grandes (USB-B plateado y Jack DC negro en borde izquierdo -X), capa unificada 4.0 ---
    L_comp = sc.side_layer(+1, 4.0)
    # USB-B (16 × 12 × 10.8 mm, sobresaliendo por -X hasta -39.2)
    sc.add_box(-31.2, 11.2, t, 16.0, 12.0, 10.8, COL_SILVER, layer=L_comp, metallic=True,
               stroke=INK_DARK, stroke_w=0.7, top_color=(226, 234, 244))
    # Boca oscura + núcleo blanco en cara -X (normal hacia -X, cull=True -> cero rayos X al voltear!)
    xu = -39.22
    sc.add_poly([[xu, 11.2 + 4.1, t + 1.6], [xu, 11.2 - 4.1, t + 1.6],
                 [xu, 11.2 - 4.1, t + 9.2], [xu, 11.2 + 4.1, t + 9.2]],
                COL_PLASTIC_DK, layer=L_comp, stroke=INK_DARK, stroke_w=0.4, cull=True, z_bias=0.08)
    sc.add_poly([[xu - 0.03, 11.2 + 1.8, t + 3.4], [xu - 0.03, 11.2 - 1.8, t + 3.4],
                 [xu - 0.03, 11.2 - 1.8, t + 6.6], [xu - 0.03, 11.2 + 1.8, t + 6.6]],
                COL_WHITE, layer=L_comp, stroke=INK_DARK, stroke_w=0.3, cull=True, z_bias=0.14)
    # Jack DC cilíndrico negro (14.2 × 9 × 10.8 mm, frente en x = -36.9)
    sc.add_box(-29.8, -14.8, t, 14.2, 9.0, 10.8, COL_PLASTIC_BK, layer=L_comp,
               stroke=INK_DARK, stroke_w=0.7, top_color=lighten(COL_PLASTIC_BK, 14))
    ang_dc = np.linspace(0, 2 * math.pi, 18, endpoint=False)
    dc_pts = [[-36.92, -14.8 - 3.1 * math.cos(a), t + 5.4 + 3.1 * math.sin(a)] for a in ang_dc]
    sc.add_poly(dc_pts, COL_PLASTIC_DK, layer=L_comp, stroke=INK_DARK, stroke_w=0.45, cull=True, z_bias=0.08)

    # Pulsador RESET naranja-rojo (esquina arriba-izquierda sobre USB-B)
    sc.tact_switch_smd(-28.5, 22.8, t, w=6.0, h=3.6, t=1.8, btn_col=COL_BTN_RED, side=+1)
    sc.add_plane_text(-23.0, 22.8, t + 0.04, "RESET", size_mm=1.0, color="#FFFFFF", side=+1)

    # --- ICs reales del clon CH340G ---
    # ATmega328P TQFP-32 ortogonal (0°) en centro-derecha
    sc.smd_ic_tqfp(14.5, -1.5, t, body=7.0, h=1.0, pins_per_side=8, yaw=0.0, label="328P", side=+1)
    # CH340G SOIC-16 bajo USB-B
    sc.smd_ic_soic(-15.5, 10.2, t, w=4.2, length=10.2, h=1.5, pins_per_side=8, yaw=0.0, label="CH340G", side=+1)
    # Cristal 12 MHz HC-49S metálico junto a CH340G
    sc.smd_crystal(-9.2, 10.5, t, w=4.6, h=11.0, t=3.2, yaw=0.0, label="12M", side=+1)
    # Resonador 16 MHz SMD junto al ATmega328P
    sc.smd_crystal(14.5, -8.5, t, w=3.2, h=1.6, t=0.8, yaw=0.0, label="16M", side=+1)
    # Regulador 5 V AMS1117-5.0 SOT-223 arriba del Jack DC
    sc.smd_ic_sot223(-27.0, -3.5, t, yaw=90.0, label="AMS1117", side=+1)
    # U5 regulador 3,3 V SOT-23-5 y Op-amp LM358 SOIC-8
    sc.smd_ic_sot23(-15.2, -5.5, t, n_pins=5, yaw=0.0, label="3V3", side=+1)
    sc.smd_ic_soic(-15.2, -13.5, t, w=4.0, length=5.0, h=1.4, pins_per_side=4, yaw=0.0, label="LM358", side=+1)

    # 2 Condensadores electrolíticos SMD plateados (47uF 25V), misma capa L_comp sin solapes
    for cy in (-12.0, -19.0):
        sc.add_box(-21.2, cy, t, 6.4, 6.4, 0.6, COL_PLASTIC_BK, layer=L_comp, stroke=INK_DARK, stroke_w=0.35)
        sc.add_cylinder(-21.2, cy, t + 0.6, t + 5.6, 2.95, COL_SILVER, n_seg=18,
                        layer=L_comp, metallic=True, stroke=INK_DARK, top_stroke_w=0.5)
        sc.add_rect_2d(-22.7, cy, t + 5.63, 1.4, 4.2, COL_PLASTIC_BK, layer=L_comp, stroke=None, side=+1, z_bias=0.10)

    # Fusible rearmable PT + diodo M7 + pasivos SMD (misma capa L_comp)
    sc.add_box(-20.2, 18.2, t, 4.6, 3.2, 1.0, (196, 152, 42), layer=L_comp, stroke=INK_DARK, stroke_w=0.35)
    sc.add_box(-25.0, -21.5, t, 4.5, 2.4, 1.6, COL_IC_BODY, layer=L_comp, stroke=INK_DARK, stroke_w=0.35)

    # 4 LEDs SMD en fila (L, TX, RX, ON)
    for lx, col, lbl in [(0.0, "yellow", "L"), (4.0, "orange", "TX"), (8.0, "orange", "RX"), (12.0, "green", "ON")]:
        sc.smd_led(lx, 12.2, t, color_name=col, size="0805", yaw=90.0, side=+1)
        sc.add_plane_text(lx, 14.5, t + 0.04, lbl, size_mm=1.05, color="#FFFFFF", side=+1)
        sc.smd_resistor(lx, 9.2, t, size="0603", yaw=90.0, code="102", side=+1)

    # Serigrafía frontal
    sc.add_plane_text(2.5, 1.5, t + 0.04, "UNO R3", size_mm=3.2, color="#FFFFFF", side=+1)
    sc.add_plane_text(2.5, -2.2, t + 0.04, "CH340G · 5 V", size_mm=1.25, color="#CFE2FA", side=+1)
    sc.add_plane_text(6.0, 17.6, t + 0.04, "DIGITAL (PWM~)", size_mm=1.2, color="#DCE8F8", side=+1)
    sc.add_plane_text(4.0, -17.6, t + 0.04, "POWER", size_mm=1.1, color="#DCE8F8", side=+1)
    sc.add_plane_text(22.5, -17.6, t + 0.04, "ANALOG IN", size_mm=1.1, color="#DCE8F8", side=+1)

    # --- Cara B (reverso: soldaduras de conectores grandes, pistas y serigrafía) ---
    for px, py in [(-31.0, 16.5), (-31.0, 5.9), (-26.0, 16.5), (-26.0, 5.9),
                   (-29.0, -14.8), (-24.5, -14.8), (-29.0, -19.2)]:
        sc.solder_fillet(px, py, 0.0, side=-1, r_base=1.3, h=0.9)
    sc.pcb_trace([(-26.0, 11.2), (-15.5, 10.2), (14.5, -1.5)], 0.0, side=-1, width=1.0)
    sc.pcb_trace([(-24.5, -14.8), (-6.3, -24.1), (16.5, -24.1)], 0.0, side=-1, width=1.1)
    sc.add_plane_text(0.0, 1.5, -0.04, "UNO R3 (CH340G)", size_mm=2.6, color="#DCE8F8", side=-1)
    sc.add_plane_text(0.0, -3.0, -0.04, "BANCO DE PRACTICAS · 5 V", size_mm=1.35, color="#A8C8EC", side=-1)


# =============================================================================
# 4. CABLE USB A–B (CONECTORES MACHO USB-A Y USB-B + CABLE AZUL TRANSLÚCIDO)
# =============================================================================
def draw_cable_usb(sc: Scene3D):
    """Cable USB 2.0 A–B azul translúcido (mostrando ambos conectores completos en U compacta).
    Extremo USB-A (4 contactos planos: 1:VBUS, 2:D−, 3:D+, 4:GND) y extremo USB-B
    (4 contactos 2×2 en cavidad achaflanada) unidos por bucle de cable azul blindado.
    """
    COL_USB_BLUE = (46, 134, 212)
    COL_USB_BOOT = (34, 108, 184)
    L = sc._layer_base
    # TODO el cable y ambos conectores viven en la MISMA capa L y SIN solapes geométricos,
    # de modo que la profundidad 3D real ordena cable, capuchones, blindajes y bocas desde cualquier ángulo!

    # Bucle de cable azul translúcido (tubo continuo en plano XY, z=4.5, desde x=-6.5)
    pts = []
    for t_s in np.linspace(0.0, 1.0, 26):
        ang = math.pi * (0.5 - t_s)
        x = 6.0 + 18.0 * math.cos(ang)
        y = 11.5 * math.sin(ang)
        pts.append((x, y, 4.5))
    wire_path = [(-6.5, 11.5, 4.5), (6.0, 11.5, 4.5)] + pts + [(6.0, -11.5, 4.5), (-6.5, -11.5, 4.5)]
    for i in range(len(wire_path) - 1):
        p0 = np.array(wire_path[i], dtype=float)
        p1 = np.array(wire_path[i + 1], dtype=float)
        v = p1 - p0
        vn = np.linalg.norm(v)
        if vn > 1e-4:
            u = v / vn
            p0_e = p0 - u * (0.35 if i > 0 else 0.0)
            p1_e = p1 + u * (0.35 if i < len(wire_path) - 2 else 0.0)
            sc.add_cylinder_between(p0_e, p1_e, 2.25, COL_USB_BLUE,
                                    n_seg=14, layer=L, stroke=None, caps=False)

    # --- Conector USB-A macho (arriba, y=+11.5, mirando hacia -X) ---
    # Aliviador [-6.5 .. -11.0], capuchón azul [-11.0 .. -27.0], blindaje metálico [-27.0 .. -39.0]
    sc.add_cylinder_between((-6.5, 11.5, 4.5), (-11.0, 11.5, 4.5), 3.1, COL_USB_BOOT, n_seg=14, layer=L)
    sc.add_box(-19.0, 11.5, 0.8, 16.0, 15.2, 7.6, COL_USB_BLUE, layer=L,
               stroke=INK_DARK, stroke_w=0.65, top_color=lighten(COL_USB_BLUE, 20))
    for rx in (-13.2, -15.6):
        for ry in (9.5, 13.5):
            sc.add_disk(rx, ry, 8.43, 0.65, COL_WHITE, n_seg=10, layer=L, stroke=None, side=+1, z_bias=0.08)
    sc.add_box(-33.0, 11.5, 2.35, 12.0, 12.0, 4.5, COL_SILVER, layer=L, metallic=True,
               stroke=INK_DARK, stroke_w=0.6, top_color=(226, 234, 244))
    # 2 ventanas rectangulares de retención (en ambas caras Z, cull=True; z_bias cubre el centroide del blindaje)
    for sy in (8.6, 14.4):
        sc.add_rect_2d(-34.2, sy, 6.88, 2.2, 2.4, COL_PLASTIC_DK, layer=L, stroke=INK_DARK, stroke_w=0.3, side=+1, z_bias=1.2)
        sc.add_rect_2d(-34.2, sy, 2.32, 2.2, 2.4, COL_PLASTIC_DK, layer=L, stroke=INK_DARK, stroke_w=0.3, side=-1, z_bias=1.2)
    # Boca USB-A en cara -X (normal hacia -X, cull=True -> se oculta limpiamente en vista trasera!)
    xa = -39.02
    sc.add_poly([[xa, 11.5 + 5.2, 2.85], [xa, 11.5 - 5.2, 2.85],
                 [xa, 11.5 - 5.2, 6.35], [xa, 11.5 + 5.2, 6.35]],
                COL_PLASTIC_DK, layer=L, stroke=INK_DARK, stroke_w=0.35, cull=True, z_bias=0.06)
    sc.add_poly([[xa - 0.03, 11.5 + 4.9, 4.6], [xa - 0.03, 11.5 - 4.9, 4.6],
                 [xa - 0.03, 11.5 - 4.9, 6.1], [xa - 0.03, 11.5 + 4.9, 6.1]],
                COL_WHITE, layer=L, stroke=INK_DARK, stroke_w=0.3, cull=True, z_bias=0.10)
    for py, pcol in [(8.1, PIN_ALIM), (10.35, COL_GOLD), (12.65, COL_GOLD), (14.9, PIN_MASA)]:
        sc.add_poly([[xa - 0.05, py + 0.55, 4.15], [xa - 0.05, py - 0.55, 4.15],
                     [xa - 0.05, py - 0.55, 4.65], [xa - 0.05, py + 0.55, 4.65]],
                    pcol, layer=L, stroke=INK_DARK, stroke_w=0.22, cull=True, z_bias=0.14)
    sc.add_plane_text(-22.2, 11.5, 8.45, "USB-A", size_mm=2.0, color="#FFFFFF", side=+1, layer=L, z_bias=0.14)
    sc.add_plane_text(-18.5, 11.5, 0.75, "1:VBUS · 4:GND", size_mm=1.15, color="#FFFFFF", side=-1, layer=L, z_bias=0.14)

    # --- Conector USB-B macho (abajo, y=-11.5, mirando hacia -X) ---
    sc.add_cylinder_between((-6.5, -11.5, 4.5), (-11.0, -11.5, 4.5), 3.1, COL_USB_BOOT, n_seg=14, layer=L)
    sc.add_box(-19.0, -11.5, 0.0, 16.0, 11.8, 9.6, COL_USB_BLUE, layer=L,
               stroke=INK_DARK, stroke_w=0.65, top_color=lighten(COL_USB_BLUE, 20))
    # Nervaduras de agarre estrictamente sobre la cara superior (z = 9.60..9.95, misma capa L)
    for gx in (-13.5, -15.5, -17.5):
        sc.add_box(gx, -11.5, 9.60, 0.7, 9.5, 0.35, COL_USB_BOOT, layer=L, stroke=INK_DARK, stroke_w=0.25)
    # Blindaje metálico USB-B [-27.0 .. -37.4]
    sc.add_box(-32.2, -11.5, 0.85, 10.4, 8.4, 7.8, COL_SILVER, layer=L, metallic=True,
               stroke=INK_DARK, stroke_w=0.6, top_color=(226, 234, 244))
    # Boca interior USB-B en cara -X (normal hacia -X, cull=True)
    xb = -37.42
    sc.add_poly([[xb, -11.5 + 3.4, 1.5], [xb, -11.5 - 3.4, 1.5],
                 [xb, -11.5 - 3.4, 7.9], [xb, -11.5 + 3.4, 7.9]],
                COL_PLASTIC_DK, layer=L, stroke=INK_DARK, stroke_w=0.35, cull=True, z_bias=0.06)
    sc.add_poly([[xb - 0.03, -11.5 + 1.8, 3.2], [xb - 0.03, -11.5 - 1.8, 3.2],
                 [xb - 0.03, -11.5 - 1.8, 6.2], [xb - 0.03, -11.5 + 1.8, 6.2]],
                COL_WHITE, layer=L, stroke=INK_DARK, stroke_w=0.3, cull=True, z_bias=0.10)
    for py, pz, pcol in [(-13.0, 6.4, PIN_ALIM), (-10.0, 6.4, COL_GOLD),
                         (-13.0, 2.7, COL_GOLD), (-10.0, 2.7, PIN_MASA)]:
        sc.add_poly([[xb - 0.05, py + 0.55, pz - 0.3], [xb - 0.05, py - 0.55, pz - 0.3],
                     [xb - 0.05, py - 0.55, pz + 0.3], [xb - 0.05, py + 0.55, pz + 0.3]],
                    pcol, layer=L, stroke=INK_DARK, stroke_w=0.2, cull=True, z_bias=0.14)
    sc.add_plane_text(-21.5, -11.5, 9.65, "USB-B", size_mm=1.8, color="#FFFFFF", side=+1, layer=L, z_bias=0.14)
    sc.add_plane_text(-19.0, -11.5, -0.05, "2x2 PIN", size_mm=1.5, color="#FFFFFF", side=-1, layer=L, z_bias=0.14)
