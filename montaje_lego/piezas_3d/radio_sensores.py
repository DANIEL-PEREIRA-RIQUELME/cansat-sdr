#!/usr/bin/env python3
"""Modelos 3D detallados de radio, sensores y almacenamiento del kit CanSat ESERO:
1. Transceptor HopeRF RFM69HW 433 MHz (19,7 × 16,0 mm, 16 almenas SMD paso 2,0 mm)
2. Barómetro/termómetro GY-BMP280 (15,0 × 11,5 mm, PCB morada, 6 pines)
3. IMU GY-521 / MPU-6050 (21,0 × 16,0 mm, PCB azul, 8 pines, LED PWR, ejes X/Y)
4. Lector microSD HW-125 (42,0 × 24,0 mm, PCB azul, jaula microSD, AMS1117 + puente 3,3V, SN74LVC125A)
"""
import math
import numpy as np
from .engine import (
    Scene3D, INK_DARK, INK_SOFT, lighten, darken,
    COL_PCB_GREEN, COL_PCB_GREEN_S, COL_PCB_PURPLE, COL_PCB_PURP_S,
    COL_PCB_BLUE, COL_PCB_BLUE_S,
    COL_GOLD, COL_SILVER, COL_STEEL, COL_PLASTIC_BK, COL_PLASTIC_DK,
    COL_IC_BODY, COL_IC_TOP, COL_WHITE,
    PIN_ALIM, PIN_MASA, PIN_SPI, PIN_RADIO, PIN_I2C, PIN_SAT, PIN_ANT, PIN_LIBRE,
)


# =============================================================================
# 1. RADIO HOPERF RFM69HW 433 MHz (19,7 × 16,0 mm, 16 almenas SMD)
# =============================================================================
def draw_rfm69hw(sc: Scene3D, t=1.0):
    """Módulo SMD RFM69HW 433 MHz (19,7 × 16,0 × 1,0 mm, PCB verde ENIG).
    Orientación canónica: 8 almenas en borde superior (+Y: 3.3V..RESET) y 8 en borde inferior (-Y: GND..NC)
    para que coincida con la huella U1 de la placa redonda/cuadrada (a1=3.3V izq, a8=RESET dcha; b2=ANT).
    Incluye SX1231H QFN-28, cristal 32 MHz, 2 barras ENIG, 2 ICs RF SOT-23 (conmutador 100 y N83),
    red de adaptación RF (~18 inductores/condensadores SMD) y reverso completo con tabla de bandas 433 MHz.
    """
    W, H = 19.7, 16.0
    sc.pcb_rect(W, H, t=t, color=COL_PCB_GREEN, side_color=COL_PCB_GREEN_S, corner_r=0.25)

    # 16 almenas SMD doradas paso 2,0 mm (x = -7.0 .. +7.0)
    # Fila superior (+Y, a1..a8): 3.3V, DIO5, DIO4, DIO3, DIO2, DIO1, DIO0, RESET
    top_lbls = ["3.3V", "DIO5", "DIO4", "DIO3", "DIO2", "DIO1", "DIO0", "RST"]
    top_cols = [PIN_ALIM, COL_GOLD, COL_GOLD, COL_GOLD, COL_GOLD, COL_GOLD, COL_GOLD, PIN_RADIO]
    # Fila inferior (-Y, b1..b8): GND, ANA, GND, SCK, MISO, MOSI, NSS, NC
    bot_lbls = ["GND", "ANA", "GND", "SCK", "MISO", "MOSI", "NSS", "NC"]
    bot_cols = [PIN_MASA, PIN_ANT, PIN_MASA, PIN_SPI, PIN_SPI, PIN_SPI, PIN_RADIO, PIN_LIBRE]

    for i in range(8):
        px = -7.0 + 2.0 * i
        # Almena superior (+Y = +8.0) visible por ambas caras y en el canto
        for side, z in [(+1, t), (-1, 0.0)]:
            sc.pcb_smd_pad(px, +7.25, 1.35, 1.50, z, side=side, color=COL_GOLD, stroke_w=0.32)
            # Muesca semicircular almenada
            sc.add_disk(px, +7.92, z + side * 0.03, 0.44, (226, 236, 246), n_seg=10,
                        layer=sc.side_layer(side, 1.2), stroke=INK_DARK, stroke_w=0.28, flat_color=True, side=side)
            if top_cols[i] != COL_GOLD:
                sc.add_rect_2d(px, +6.30, z + side * 0.03, 1.2, 0.35, top_cols[i],
                               layer=sc.side_layer(side, 1.4), stroke=None, flat_color=True, side=side)
        # Borde metálico vertical de la almena en +Y (polígono orientado hacia +Y, cull=True -> nunca atraviesa la PCB!)
        sc.add_poly([[px + 0.55, +8.02, 0.0], [px - 0.55, +8.02, 0.0],
                     [px - 0.55, +8.02, t],   [px + 0.55, +8.02, t]],
                    COL_GOLD, layer=sc._layer_base + 0.05, metallic=True, stroke=INK_DARK, stroke_w=0.25, cull=True)

        # Almena inferior (-Y = -8.0)
        for side, z in [(+1, t), (-1, 0.0)]:
            sc.pcb_smd_pad(px, -7.25, 1.35, 1.50, z, side=side, color=COL_GOLD, stroke_w=0.32)
            sc.add_disk(px, -7.92, z + side * 0.03, 0.44, (226, 236, 246), n_seg=10,
                        layer=sc.side_layer(side, 1.2), stroke=INK_DARK, stroke_w=0.28, flat_color=True, side=side)
            if bot_cols[i] != COL_GOLD:
                sc.add_rect_2d(px, -6.30, z + side * 0.03, 1.2, 0.35, bot_cols[i],
                               layer=sc.side_layer(side, 1.4), stroke=None, flat_color=True, side=side)
        sc.add_poly([[px - 0.55, -8.02, 0.0], [px + 0.55, -8.02, 0.0],
                     [px + 0.55, -8.02, t],   [px - 0.55, -8.02, t]],
                    COL_GOLD, layer=sc._layer_base + 0.05, metallic=True, stroke=INK_DARK, stroke_w=0.25, cull=True)

        # Serigrafía de pines en ambas caras
        sc.add_plane_text(px, +5.25, t + 0.04, top_lbls[i], size_mm=0.62, color="#FFFFFF", angle_deg=90, side=+1)
        sc.add_plane_text(px, -5.25, t + 0.04, bot_lbls[i], size_mm=0.62, color="#FFFFFF", angle_deg=90, side=+1)
        sc.add_plane_text(px, +5.25, -0.04, top_lbls[i], size_mm=0.68, color="#FFFFFF", angle_deg=90, side=-1)
        sc.add_plane_text(px, -5.25, -0.04, bot_lbls[i], size_mm=0.68, color="#FFFFFF", angle_deg=90, side=-1)

    # --- Cara A: componentes reales ---
    # Transceptor RF69 (SX1231H) QFN-28
    sc.smd_ic_qfn(+1.2, +0.9, t, body=5.0, h=0.85, pins_per_side=7, label="RF69", side=+1)
    # Cristal 32.000 MHz-H en marco blanco + 2 barras doradas ENIG con vías
    sc.pcb_silk_rect(+6.6, +0.8, 3.6, 4.4, t, side=+1, color="#FFFFFF", width=0.6)
    sc.smd_crystal(+6.6, +0.8, t, w=2.5, h=3.2, t=0.85, label="32M", side=+1)
    for gy in (-3.2, +4.4):
        sc.pcb_smd_pad(+7.8, gy, 2.2, 0.9, t, side=+1, color=COL_GOLD, stroke_w=0.25)
        sc.add_disk(+7.8, gy, t + 0.04, 0.25, COL_PLASTIC_DK, n_seg=8, layer=sc.side_layer(+1, 1.3), stroke=None, side=+1)

    # 2 ICs RF auxiliares (SOT-23-6 conmutador '100' junto a ANA y SOT-23 'N83' despejado de DIO5)
    sc.smd_ic_sot23(-5.8, -2.2, t, n_pins=5, yaw=90.0, label="100", side=+1)
    sc.smd_ic_sot23(-5.5, +1.5, t, n_pins=3, yaw=90.0, label="N83", side=+1)

    # Condensador cerámico grande (0805) junto a 3.3V
    sc.smd_cap(-7.6, +4.2, t, size="0805", yaw=90.0, side=+1)
    # 3 condensadores cerámicos junto al cristal
    for cy in (-1.2, +0.4, +2.0):
        sc.smd_cap(+4.6, cy, t, size="0402", yaw=0.0, side=+1)
    # Red de adaptación RF (inductores azules + condensadores 0402 en 2 columnas entre RF69 y SOT-23)
    for cy in (-3.2, -1.8, -0.4, +1.0, +2.4):
        sc.smd_inductor(-2.4, cy, t, w=1.2, h=0.65, t=0.65, yaw=0.0, side=+1)
        sc.smd_cap(-4.0, cy + 0.2, t, size="0402", yaw=90.0, side=+1)
    # Pasivos alrededor del conmutador de antena (ANA) y filtro armónicos
    sc.smd_inductor(-7.8, -1.6, t, w=1.2, h=0.65, t=0.65, yaw=90.0, side=+1)
    sc.smd_cap(-7.8, -3.4, t, size="0402", yaw=0.0, side=+1)
    sc.smd_resistor(-3.4, +3.8, t, size="0402", yaw=0.0, side=+1)
    sc.smd_cap(+1.2, -3.1, t, size="0402", yaw=0.0, side=+1)
    sc.smd_cap(+3.0, -3.1, t, size="0402", yaw=90.0, side=+1)

    # --- Cara B (reverso real: RFM69 REV:2.0 + tabla bandas 433MHz marcada) ---
    sc.add_plane_text(+1.5, +2.2, -0.04, "HopeRF", size_mm=1.15, color="#FFFFFF", side=-1)
    sc.add_plane_text(+1.5, +0.5, -0.04, "RFM69 REV:2.0", size_mm=1.05, color="#FFFFFF", side=-1)
    sc.add_plane_text(-4.5, +1.8, -0.04, "[*] 69H  [*] W", size_mm=0.85, color="#FFFFFF", side=-1)
    # Tabla de frecuencias con marca en 433MHz
    sc.pcb_silk_rect(0.0, -1.7, 13.8, 2.2, 0.0, side=-1, color="#FFFFFF", width=0.55)
    sc.add_rect_2d(-1.8, -1.7, -0.03, 3.2, 1.8, COL_PLASTIC_DK, layer=sc.side_layer(-1, 1.0), stroke=None, side=-1)
    sc.add_plane_text(-5.0, -1.7, -0.05, "315", size_mm=0.78, color="#FFFFFF", side=-1)
    sc.add_plane_text(-1.8, -1.7, -0.05, "433MHz", size_mm=0.78, color="#FFEB66", side=-1)
    sc.add_plane_text(+1.8, -1.7, -0.05, "868", size_mm=0.78, color="#FFFFFF", side=-1)
    sc.add_plane_text(+5.0, -1.7, -0.05, "915", size_mm=0.78, color="#FFFFFF", side=-1)
    # Rectángulo blanco con las 2 vías doradas
    sc.add_rect_2d(+7.6, +0.6, -0.025, 2.4, 5.2, COL_WHITE, layer=sc.side_layer(-1, 0.8), stroke=None, side=-1)
    for vy in (-1.0, +2.2):
        sc.add_disk(+7.6, vy, -0.04, 0.55, COL_GOLD, n_seg=10, layer=sc.side_layer(-1, 1.1), stroke=INK_DARK, stroke_w=0.25, side=-1)


# =============================================================================
# 2. SENSOR GY-BMP280 (15,0 × 11,5 mm, PCB MORADA, 6 PINES)
# =============================================================================
def draw_bmp280(sc: Scene3D, show_male_pins=False, pin_side=-1, t=1.4, seated=False):
    """Módulo GY-BMP280 (11,5 × 15,0 × 1,4 mm, PCB morada ENIG).
    6 pines en borde izquierdo (-X = -4.2, de abajo hacia arriba: 1:VCC□, GND, SCL, SDA, CSB, SDO)
    para encajar directamente en J_BMP280 de la placa redonda (1:VCC abajo!).
    Incluye cápsula metálica Bosch LGA-8 con orificio barométrico, 4 resistencias '103',
    2 condensadores cerámicos, 2 taladros M3 dorados y serigrafía trasera completa.
    """
    W, H = 11.5, 15.0
    sc.pcb_rect(W, H, t=t, color=COL_PCB_PURPLE, side_color=COL_PCB_PURP_S, corner_r=0.7)

    # 2 taladros de fijación M3 dorados en las 2 esquinas derechas
    for hy in (+5.0, -5.0):
        sc.pcb_mounting_hole(+3.2, hy, r_hole=1.35, r_ring=2.15, t=t)

    # 6 pines paso 2,54 mm (orden físico real verificado en foto: arriba=VCC□, abajo=SDO;
    # al rotar 180° en J_BMP280 queda 1:VCC□ abajo y cuerpo hacia el interior de la PCB!)
    pins_xy = [(-4.2, 6.35 - 2.54 * i) for i in range(6)]
    lbls = ["VCC", "GND", "SCL", "SDA", "CSB", "SDO"]
    rings = [PIN_ALIM, PIN_MASA, PIN_I2C, PIN_I2C, PIN_I2C, PIN_I2C]
    for i, (px, py) in enumerate(pins_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.88, r_hole=0.45, square=(i == 0),
                      pad_col=COL_GOLD, ring_highlight=rings[i])
        sc.add_plane_text(px + 1.55, py, t + 0.04, lbls[i], size_mm=0.82,
                          color="#FFFFFF", side=+1, anchor="start")
        sc.add_plane_text(px + 1.55, py, -0.04, lbls[i], size_mm=0.85,
                          color="#FFFFFF", side=-1, anchor="end")

    if show_male_pins:
        pcols = [PIN_ALIM, COL_GOLD, COL_GOLD, COL_GOLD, COL_GOLD, COL_GOLD]
        plen = 0.0 if seated else 5.8
        sc.male_header_strip(pins_xy, z_bot=0.0, z_top=t, side=pin_side, pin_len=plen, pin_colors=pcols)

    # --- Cara A: cápsula metálica BMP280 LGA-8 + 4×103 + 2×MLCC (TODO en capa 4.0) ---
    L_comp = sc.side_layer(+1, 4.0)
    sc.add_box(+2.8, 0.0, t, 2.2, 2.6, 0.95, COL_SILVER, layer=L_comp, metallic=True,
               stroke=INK_DARK, stroke_w=0.45, top_color=(226, 234, 242))
    # Orificio barométrico circular negro característico del BMP280
    sc.add_disk(+3.3, +0.65, t + 0.98, 0.36, COL_PLASTIC_DK, n_seg=12,
                layer=L_comp, stroke=INK_DARK, stroke_w=0.2, flat_color=True, side=+1, z_bias=0.55)
    # 4 resistencias SMD negras 10 kΩ ('103') frente a SCL..SDO
    for ry in (1.2, -0.8, -2.8, -4.8):
        sc.smd_resistor(+0.5, ry, t, size="0603", yaw=0.0, code="103", side=+1)
    # 2 condensadores MLCC beige (C1 junto a VCC/GND, C2 junto a BMP280)
    sc.smd_cap(+0.5, +4.2, t, size="0603", yaw=0.0, side=+1)
    sc.smd_cap(+4.8, 0.0, t, size="0603", yaw=90.0, side=+1)
    # Pistas sutiles morado claro
    sc.pcb_trace([(-4.2, +6.35), (+0.5, +4.2), (+2.8, 0.0)], t, side=+1, color="#8D58C4", width=0.6)
    sc.add_plane_text(+2.6, +6.4, t + 0.04, "3.3V", size_mm=0.78, color="#FFCCDD", side=+1)

    # --- Cara B (reverso limpio: serigrafía GY-BM 280) ---
    sc.add_plane_text(+2.6, +0.8, -0.04, "GY-BM", size_mm=1.25, color="#FFFFFF", side=-1)
    sc.add_plane_text(+2.6, -1.0, -0.04, "280", size_mm=1.45, color="#FFFFFF", side=-1)
    sc.add_plane_text(+2.6, -2.6, -0.04, "0x76", size_mm=0.85, color="#E4D2FA", side=-1)


# =============================================================================
# 3. IMU GY-521 / MPU-6050 (21,0 × 16,0 mm, PCB AZUL, 8 PINES)
# =============================================================================
def draw_mpu6050(sc: Scene3D, show_male_pins=False, pin_side=-1, t=1.4):
    """Módulo GY-521 MPU-6050 (21,0 × 16,0 × 1,4 mm, PCB azul oscuro).
    8 pines en borde superior (+Y = +6.2, izq -> dcha: 1:VCC, GND, SCL, SDA, XCL, XDA, AD0, INT)
    para coincidir con MPU_6050 en Cara B de la placa redonda.
    Incluye QFN-24 MPU-6050, regulador LDO SOT-23-5, LED PWR verde, 4 resistencias (472/102),
    7 condensadores MLCC, flechas de ejes X/Y, 2 taladros M3 y serigrafía trasera GY-521.
    """
    W, H = 21.0, 16.0
    sc.pcb_rect(W, H, t=t, color=COL_PCB_BLUE, side_color=COL_PCB_BLUE_S, corner_r=0.7)

    # 2 taladros M3 en esquinas inferiores
    for hx in (-7.6, +7.6):
        sc.pcb_mounting_hole(hx, -5.0, r_hole=1.4, r_ring=2.2, t=t)

    # 8 pines paso 2,54 mm en borde superior (+Y = +6.2)
    # Orden físico real verificado en fotos/satelite_montado_cara_b.jpg:
    # Cara componentes (+Z): izq->dcha = INT, AD0, XDA, XCL, SDA, SCL, GND, VCC□
    # Cara trasera GY-521 (-Z): al voltear 180° en Y, izq->dcha = VCC□..INT (encaja boca abajo en Cara B!)
    pins_xy = [(-8.89 + 2.54 * i, +6.2) for i in range(8)]
    lbls = ["INT", "AD0", "XDA", "XCL", "SDA", "SCL", "GND", "VCC"]
    rings = [PIN_I2C, PIN_I2C, PIN_LIBRE, PIN_LIBRE, PIN_I2C, PIN_I2C, PIN_MASA, PIN_ALIM]
    for i, (px, py) in enumerate(pins_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.88, r_hole=0.45, square=(i == 7),
                      pad_col=COL_SILVER, ring_highlight=rings[i])
        sc.add_plane_text(px, py - 2.1, t + 0.04, lbls[i], size_mm=0.78,
                          color="#FFFFFF", angle_deg=90, side=+1)
        sc.add_plane_text(px, py - 2.8, -0.04, lbls[i], size_mm=0.82,
                          color="#FFFFFF", angle_deg=90, side=-1)

    if show_male_pins:
        pcols = [COL_GOLD] * 7 + [PIN_ALIM]
        sc.male_header_strip(pins_xy, z_bot=0.0, z_top=t, side=pin_side, pin_len=5.8, pin_colors=pcols)

    # --- Cara A: MPU-6050 QFN-24 + LDO SOT-23-5 + LED verde + 4R + 7C + ejes X/Y ---
    sc.smd_ic_qfn(0.0, -1.2, t, body=4.0, h=0.9, pins_per_side=6, label="6050", side=+1)
    # Regulador LDO 3,3 V SOT-23-5 a la derecha (junto a VCC/GND)
    sc.smd_ic_sot23(+6.2, +0.4, t, n_pins=5, yaw=0.0, label="3V3", side=+1)
    # LED verde PWR + R201 (102) a la derecha
    sc.smd_led(+8.4, -1.2, t, color_name="green", size="0603", yaw=90.0, side=+1)
    sc.add_plane_text(+8.4, +0.6, t + 0.04, "PWR", size_mm=0.65, color="#A8F0C6", side=+1)
    sc.smd_resistor(+6.2, -2.0, t, size="0603", yaw=0.0, code="102", side=+1)
    # 3 resistencias pull-up/pull-down 4,7 kΩ ('472') para SCL, SDA, AD0
    sc.smd_resistor(-2.4, +2.0, t, size="0603", yaw=90.0, code="472", side=+1)
    sc.smd_resistor(+0.0, +2.0, t, size="0603", yaw=90.0, code="472", side=+1)
    sc.smd_resistor(+2.4, +2.0, t, size="0603", yaw=90.0, code="472", side=+1)
    # 7 condensadores MLCC de desacoplo y bomba de carga
    for cx, cy, yw in [(-3.6, -1.2, 90), (-3.6, -3.2, 90), (+3.6, -0.4, 90), (+3.6, -2.4, 90),
                       (0.0, -5.0, 0), (-2.2, -5.0, 0), (+2.2, -5.0, 0)]:
        sc.smd_cap(cx, cy, t, size="0603", yaw=yw, side=+1)
    # Ejes X / Y serigrafiados con puntas de flecha en esquina izquierda
    sc.pcb_silk_line((-9.4, -1.6), (-5.4, -1.6), t, side=+1, color="#FFFFFF", width=1.0)
    sc.pcb_silk_line((-6.1, -1.1), (-5.4, -1.6), t, side=+1, color="#FFFFFF", width=0.9)
    sc.pcb_silk_line((-6.1, -2.1), (-5.4, -1.6), t, side=+1, color="#FFFFFF", width=0.9)
    sc.pcb_silk_line((-5.4, -1.6), (-5.4, +2.6), t, side=+1, color="#FFFFFF", width=1.0)
    sc.pcb_silk_line((-5.9, +1.9), (-5.4, +2.6), t, side=+1, color="#FFFFFF", width=0.9)
    sc.pcb_silk_line((-4.9, +1.9), (-5.4, +2.6), t, side=+1, color="#FFFFFF", width=0.9)
    sc.add_plane_text(-9.0, -0.3, t + 0.04, "X", size_mm=1.2, color="#FFFFFF", side=+1)
    sc.add_plane_text(-6.7, +2.2, t + 0.04, "Y", size_mm=1.2, color="#FFFFFF", side=+1)

    # --- Cara B (reverso limpio: serigrafía GY-521) ---
    sc.add_plane_text(0.0, -3.5, -0.04, "GY-521", size_mm=2.1, color="#FFFFFF", side=-1)
    sc.add_plane_text(0.0, -6.0, -0.04, "MPU-6050 · 0x68", size_mm=0.95, color="#CFE2FA", side=-1)


# =============================================================================
# 4. LECTOR MICROSD HW-125 (42,0 × 24,0 mm, PCB AZUL, AMS1117 + SN74LVC125A)
# =============================================================================
def draw_hw125_sd(sc: Scene3D, bridge_3v3=True, right_angle=True, t=1.5):
    """Módulo lector microSD HW-125 (42,0 × 24,0 × 1,5 mm, PCB azul cobalto).
    6 pines en borde izquierdo (-X = -19.2, arriba -> abajo: CS, SCK, MOSI, MISO, VCC, GND□).
    Jaula metálica push-push microSD a la derecha, AMS1117-3.3 SOT-223 arriba-centro
    (con puente dorado 3,3 V entre pin 3 VIN y pin 2 VOUT), buffer SN74LVC125A SOIC-14
    abajo-centro, 4×R '332', 4×MLCC, 4 taladros M2 y reverso 'MicroSD Card Adapter.'.
    """
    W, H = 42.0, 24.0
    sc.pcb_rect(W, H, t=t, color=COL_PCB_BLUE, side_color=COL_PCB_BLUE_S, corner_r=0.8)

    # 4 taladros de fijación M2 en las esquinas
    for hx in (-18.5, +18.5):
        for hy in (+9.5, -9.5):
            sc.pcb_mounting_hole(hx, hy, r_hole=1.1, r_ring=1.85, t=t)

    # 6 pines paso 2,54 mm en borde izquierdo (orden físico real verificado en microsd_hw125_cara/pines.jpg:
    # cara componentes +Z: arriba=GND□ junto a AMS1117, abajo=CS junto a LVC125A;
    # en reverso -Z mirando "MicroSD Card Adapter" con pines a la izq.: arriba=CS .. abajo=GND!)
    pins_xy = [(-19.0, 6.35 - 2.54 * i) for i in range(6)]
    lbls = ["GND", "VCC", "MISO", "MOSI", "SCK", "CS"]
    rings = [PIN_MASA, PIN_ALIM, PIN_SPI, PIN_SPI, PIN_SPI, PIN_SAT]
    for i, (px, py) in enumerate(pins_xy):
        sc.pcb_th_pad(px, py, t=t, r_pad=0.88, r_hole=0.45, square=(i == 0),
                      pad_col=COL_SILVER, ring_highlight=rings[i])
        sc.add_plane_text(px + 2.9, py, t + 0.04, lbls[i], size_mm=0.88,
                          color="#FFFFFF", side=+1, anchor="start")
        sc.add_plane_text(px + 2.3, py, -0.04, lbls[i], size_mm=0.95,
                          color="#FFFFFF", side=-1, anchor="end")

    pcols = [PIN_MASA, PIN_ALIM, COL_SILVER, COL_SILVER, COL_SILVER, PIN_SAT]
    if right_angle:
        sc.male_header_strip(pins_xy, z_bot=0.0, z_top=t, side=+1, pin_len=6.4,
                             right_angle_dir=(-1.0, 0.0), pin_colors=pcols)
    else:
        sc.male_header_strip(pins_xy, z_bot=0.0, z_top=t, side=-1, pin_len=5.8, pin_colors=pcols)

    # --- Cara A: Jaula metálica microSD push-push a la derecha (TODO en capa unificada 4.0) ---
    L_comp = sc.side_layer(+1, 4.0)
    # 8 pines SMD visibles estrictamente fuera del borde izq. de la jaula (x = 6.0 - 0.7 = 5.3)
    for k in range(8):
        py = -4.5 + 1.25 * k
        sc.add_box(+5.3, py, t, 1.4, 0.55, 0.35, COL_SILVER, layer=L_comp, metallic=True, stroke_w=0.22)
    # Carcasa metálica cepillada (x = +6.0 .. +21.0, y = -7.25 .. +7.25, z = t .. t + 1.85)
    sc.add_box(+13.5, 0.0, t, 15.0, 14.5, 1.85, COL_SILVER, layer=L_comp, metallic=True,
               stroke=INK_DARK, stroke_w=0.65, top_color=(222, 230, 240))
    # Detalle estampado en techo y ranura de inserción SOLO en cara +X (normal +X, cull=True -> cero rayos X!)
    sc.add_rect_2d(+13.5, 0.0, t + 1.88, 9.2, 9.5, (186, 196, 208), layer=L_comp,
                   stroke=INK_SOFT, stroke_w=0.4, side=+1, z_bias=0.08)
    xs_slot = +21.02
    sc.add_poly([[xs_slot, -5.7, t + 0.35], [xs_slot, +5.7, t + 0.35],
                 [xs_slot, +5.7, t + 1.50], [xs_slot, -5.7, t + 1.50]],
                COL_PLASTIC_DK, layer=L_comp, stroke=INK_DARK, stroke_w=0.35, cull=True, z_bias=0.08)
    # 4 lengüetas de soldadura estrictamente fuera de y = ±7.25 (en ±7.75)
    for lx, ly in [(+7.5, +7.75), (+7.5, -7.75), (+19.5, +7.75), (+19.5, -7.75)]:
        sc.add_box(lx, ly, t, 1.8, 1.0, 0.45, COL_SILVER, layer=L_comp, metallic=True, stroke_w=0.25)
    sc.add_plane_text(+13.5, -9.0, t + 0.04, "J1 · HW-125", size_mm=1.15, color="#FFFFFF", side=+1)

    # Regulador AMS1117-3.3 SOT-223 arriba-centro (rotado 180° -> 3 patas arriba, aleta abajo!)
    sc.smd_ic_sot223(-4.5, +6.2, t, yaw=180.0, label="AMS1117", bridge_3v3=bridge_3v3, side=+1)
    sc.add_plane_text(-4.5, +1.5, t + 0.04, "U (3.3V)", size_mm=0.82, color="#FFEB99", side=+1)

    # Buffer SN74LVC125A SOIC-14 abajo-centro (7 patas izq, 7 patas dcha)
    sc.smd_ic_soic(-4.5, -5.2, t, w=4.2, length=8.8, h=1.45, pins_per_side=7, yaw=0.0, label="LVC125A", side=+1)
    sc.add_plane_text(-4.5, -10.8, t + 0.04, "U1", size_mm=0.95, color="#FFFFFF", side=+1)

    # 4 resistencias 3,3 kΩ ('332') flanqueando U1 + 4 condensadores MLCC (C1..C4)
    sc.smd_resistor(-9.8, -3.5, t, size="0603", yaw=0.0, code="332", side=+1)
    sc.smd_resistor(-9.8, -5.6, t, size="0603", yaw=0.0, code="332", side=+1)
    sc.smd_resistor(+1.2, -3.5, t, size="0603", yaw=0.0, code="332", side=+1)
    sc.smd_resistor(+1.2, -5.6, t, size="0603", yaw=0.0, code="332", side=+1)
    sc.smd_cap(-10.2, +7.6, t, size="0805", yaw=0.0, side=+1)  # C2
    sc.smd_cap(+1.2, +7.6, t, size="0805", yaw=0.0, side=+1)   # C3
    sc.smd_cap(+1.2, +5.2, t, size="0603", yaw=0.0, side=+1)   # C4
    sc.smd_cap(-9.8, -8.2, t, size="0603", yaw=0.0, side=+1)   # C1

    # --- Cara B (reverso real: pistas SPI + 2 tetones de jaula + serigrafía) ---
    sc.add_plane_text(+1.5, +1.5, -0.04, "MicroSD Card Adapter.", size_mm=1.65, color="#FFFFFF", side=-1)
    sc.add_plane_text(+12.5, +9.8, -0.04, "HW-125", size_mm=1.15, color="#DCE8F8", side=-1)
    # 2 orificios pasantes de posicionamiento de la jaula microSD
    for px, py in [(+9.0, +5.2), (+17.5, -5.2)]:
        sc.add_disk(px, py, -0.03, 0.75, COL_PLASTIC_DK, n_seg=10,
                    layer=sc.side_layer(-1, 1.0), stroke=INK_DARK, stroke_w=0.35, flat_color=True, side=-1)
    # Pistas SPI visibles en reverso
    for i in range(4):
        py = 6.35 - 2.54 * i
        sc.pcb_trace([(-19.0, py), (-6.0, py - 2.0), (+5.5, py - 1.5)], 0.0, side=-1, width=0.75)
