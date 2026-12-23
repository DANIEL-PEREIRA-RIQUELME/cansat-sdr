#!/usr/bin/env python3
"""Modelos 3D detallados de electromecánica, pasivos y conectores del kit CanSat ESERO:
1. Zumbador pasivo 12 mm (cara superior con orificio '+' y reverso abierto con PCB verde + 2 pines)
2. Interruptor deslizante DPDT (carcasa plateada, palanca negra en V, base marrón + 6 pines + 2 anclajes)
3. Tiras de pines macho / zócalos hembra 2,54 mm (separados e individuales) y jumper de 2 vías
4. LED rojo difuso 5 mm (2 patas) y LED RGB 5 mm (4 patas, cátodo común)
5. Resistencias axiales 1/4 W (malla continua de revolución sin solapes, horizontal y vertical R1–R3)
6. Pulsador táctil 6 × 6 mm (cuerpo negro, 4 remaches, 4 patas y base con rebajes)
7. Potenciómetro 10 kΩ RK09K (cuerpo negro '10K', eje largo en D 30 mm, brida plateada + 3 pines)
8. Antena monopolo 17,5 cm (hilo rígido únicamente, sin casquillos ni bornas) y tira J1 2p
"""
import math
import numpy as np
from .engine import (
    Scene3D, INK_DARK, INK_SOFT, lighten, darken,
    COL_GOLD, COL_SILVER, COL_STEEL, COL_COPPER, COL_PLASTIC_BK, COL_PLASTIC_DK,
    COL_PCB_GREEN, COL_RES_BEIGE, BAND_COLORS, LED_COLORS, COL_WHITE,
    PIN_ALIM, PIN_MASA, PIN_SAT, PIN_ANT, PIN_EXP,
)


# =============================================================================
# 1. ZUMBADOR PASIVO 12 mm (Ø 12 × 8,5 mm, paso 7,6 mm, reverso abierto PCB verde)
# =============================================================================
def draw_zumbador(sc: Scene3D, show_legs=True, leg_plus=7.5, leg_minus=4.2, pin_half=3.8):
    """Zumbador pasivo Ø 12 × 8,5 mm (S4 · BZ1). Todo en la misma capa L sin solapes."""
    R = 6.0
    H = 8.5
    L = sc._layer_base

    # Cilindro principal negro (z = 0..H)
    sc.add_cylinder(0.0, 0.0, 0.0, H, R, (44, 48, 56), n_seg=32,
                    layer=L, side_color=(32, 36, 44), stroke=INK_DARK, top_stroke_w=0.9)
    # Orificio acústico y marcas en cara superior (+Z, cull=True)
    sc.add_disk(0.0, 0.0, H + 0.03, 1.9, (12, 14, 18), n_seg=18, layer=L,
                stroke="#7C8696", stroke_w=0.65, flat_color=True, side=+1, z_bias=0.06)
    sc.add_disk(0.0, 0.0, H + 0.05, 1.15, (60, 68, 78), n_seg=14, layer=L,
                stroke=None, flat_color=True, side=+1, z_bias=0.09)
    sc.add_plane_text(+3.7, 0.0, H + 0.06, "+", size_mm=2.4, color="#FFFFFF", side=+1, layer=L, z_bias=0.14)
    sc.add_plane_text(-3.7, 0.0, H + 0.06, "−", size_mm=2.0, color="#A8B4C4", side=+1, layer=L, z_bias=0.14)
    sc.add_plane_text(0.0, -3.9, H + 0.06, "PASIVO", size_mm=1.0, color="#C8D2E0", side=+1, layer=L, z_bias=0.14)

    # Cara inferior (-Z, cull=True): PCB verde interna + 2 islotes estañados
    sc.add_disk(0.0, 0.0, -0.02, R - 0.85, (24, 96, 56), n_seg=28, layer=L,
                stroke=INK_DARK, stroke_w=0.55, side=-1, z_bias=0.05)
    for px, lbl in [(+pin_half, "+"), (-pin_half, "−")]:
        sc.add_rect_2d(px, 0.0, -0.04, 2.2, 2.0, COL_SILVER, layer=L,
                       stroke=INK_DARK, stroke_w=0.35, side=-1, z_bias=0.08)
        sc.add_plane_text(px, 2.0, -0.05, lbl, size_mm=1.6, color="#FFFFFF", side=-1, layer=L, z_bias=0.12)
    for hx in (-1.2, +1.2):
        sc.add_disk(hx, -2.2, -0.04, 0.55, COL_PLASTIC_DK, n_seg=10, layer=L, stroke=None, side=-1, z_bias=0.09)

    # 2 patillas metálicas sin solape (anillo collarín -0.9..0 + patilla -len..-0.9, misma capa L)
    if show_legs:
        sc.add_cylinder(+pin_half, 0.0, -0.9, 0.0, 0.54, PIN_SAT, n_seg=10, layer=L, stroke_w=0.25)
        sc.add_cylinder(-pin_half, 0.0, -0.9, 0.0, 0.54, PIN_MASA, n_seg=10, layer=L, stroke_w=0.25)
        sc.add_cylinder(+pin_half, 0.0, -leg_plus, -0.9, 0.40, COL_SILVER, n_seg=10, layer=L, metallic=True, stroke_w=0.3)
        sc.add_cylinder(-pin_half, 0.0, -leg_minus, -0.9, 0.40, COL_SILVER, n_seg=10, layer=L, metallic=True, stroke_w=0.3)


# =============================================================================
# 2. INTERRUPTOR DESLIZANTE DPDT (SW1: 9,6 × 4,6 mm, 6 pines 2×3 + 2 patas anclaje)
# =============================================================================
def draw_interruptor_dpdt(sc: Scene3D, show_legs=True):
    """Interruptor deslizante DPDT miniatura (9,6 × 4,6 × 4,4 mm). Todo en capa L sin solapes."""
    L = sc._layer_base
    W, D, H = 9.6, 4.6, 4.4
    COL_BAKELITE = (128, 72, 38)
    COL_COLLAR   = (176, 66, 48)

    # Base baquelita (z = 0..1.0) y carcasa plateada (z = 1.0..H) sin solape
    sc.add_box(0.0, 0.0, 0.0, W - 0.4, D - 0.3, 1.0, COL_BAKELITE, layer=L,
               stroke=INK_DARK, stroke_w=0.5, bot_color=lighten(COL_BAKELITE, 8))
    sc.add_box(0.0, 0.0, 1.0, W, D, H - 1.0, COL_SILVER, layer=L, metallic=True,
               stroke=INK_DARK, stroke_w=0.65, top_color=(224, 232, 240))
    # Ranura superior + palanca negra con muesca en V (sin solape, misma capa L)
    sc.add_rect_2d(0.0, 0.0, H + 0.03, 5.4, 2.1, COL_PLASTIC_DK, layer=L,
                   stroke=INK_DARK, stroke_w=0.35, side=+1, z_bias=0.06)
    sc.add_box(-1.0, 0.0, H, 2.2, 1.9, 3.6, COL_PLASTIC_BK, layer=L,
               stroke=INK_DARK, stroke_w=0.5, top_color=lighten(COL_PLASTIC_BK, 18))
    sc.add_box(-1.55, 0.0, H + 3.6, 0.75, 1.85, 0.7, COL_PLASTIC_BK, layer=L, stroke=INK_DARK, stroke_w=0.35)
    sc.add_box(-0.45, 0.0, H + 3.6, 0.75, 1.85, 0.7, COL_PLASTIC_BK, layer=L, stroke=INK_DARK, stroke_w=0.35)

    # Cara inferior (-Z, cull=True): 4 lengüetas dobladas + texto COM
    for sx in (-3.6, +3.6):
        for sy in (-1.7, +1.7):
            sc.add_rect_2d(sx, sy, -0.03, 1.2, 0.65, COL_SILVER, layer=L,
                           stroke=INK_DARK, stroke_w=0.25, side=-1, z_bias=0.05)
    sc.add_plane_text(0.0, 0.0, -0.05, "COM", size_mm=0.90, color="#FFFFFF", side=-1, layer=L, z_bias=0.10)

    if show_legs:
        # 6 pines eléctricos (collarín -0.65..0 + pin -3.6..-0.65, cero solape)
        for px in (-2.54, 0.0, +2.54):
            for py in (-1.1, +1.1):
                sc.add_box(px, py, -0.65, 1.05, 0.85, 0.65, COL_COLLAR, layer=L, stroke=INK_DARK, stroke_w=0.25)
                sc.add_box(px, py, -3.6, 0.55, 0.30, 2.95, COL_SILVER, layer=L, metallic=True, stroke_w=0.28)
        # 2 patas laterales anchas de sujeción mecánica estrictamente fuera de W/2 = 4.8 (±4.98)
        for sx in (-4.98, +4.98):
            sc.add_box(sx, 0.0, -3.2, 0.35, 1.6, 4.2, COL_STEEL, layer=L, metallic=True, stroke_w=0.3)


# =============================================================================
# 3. TIRAS DE PINES MACHO, ZÓCALOS HEMBRA (SEPARADOS) Y JUMPERS 2,54 mm
# =============================================================================
def draw_tira_macho(sc: Scene3D, n_pins=12, right_angle=False, pin_colors=None,
                    pitch=2.54, pin_up=6.0, leg_down=3.0, spacer_h=2.5):
    """Tira de pines MACHO 2,54 mm independiente (pieza separada de los zócalos hembra).
    Todo en capa L sin solapes: plástico [0..spacer_h], pin largo [spacer_h..+pin_up], pata [-leg_down..0]."""
    L = sc._layer_base
    xs = [(i - (n_pins - 1) / 2.0) * pitch for i in range(n_pins)]
    for i, px in enumerate(xs):
        pcol = pin_colors[i] if (pin_colors and pin_colors[i] is not None) else COL_SILVER
        is_met = (pcol in (COL_GOLD, COL_SILVER))
        # Separador plástico negro segmentado (muesca en V visual mediante ancho 2.34 mm)
        sc.add_box(px, 0.0, 0.0, 2.34, 2.46, spacer_h, COL_PLASTIC_BK, layer=L,
                   stroke=INK_DARK, stroke_w=0.45, top_color=lighten(COL_PLASTIC_BK, 16))
        if not right_angle:
            sc.add_box(px, 0.0, spacer_h, 0.64, 0.64, pin_up, pcol, layer=L, metallic=is_met, stroke_w=0.28)
        else:
            # Codo 90° hacia +Y
            sc.add_box(px, 0.0, spacer_h, 0.64, 0.64, 1.6, pcol, layer=L, metallic=is_met, stroke_w=0.28)
            sc.add_box(px, 0.32 + pin_up / 2.0, spacer_h + 1.28, 0.64, pin_up, 0.64, pcol,
                       layer=L, metallic=is_met, stroke_w=0.28)
        if leg_down > 0.05:
            sc.add_box(px, 0.0, -leg_down, 0.64, 0.64, leg_down, pcol, layer=L, metallic=is_met, stroke_w=0.28)


def draw_zocalo_hembra(sc: Scene3D, n_pins=12, height=8.5, show_legs=True,
                       leg_len=3.2, pin_highlights=None, pitch=2.54):
    """Zócalo HEMBRA 2,54 mm independiente segmentado por celda (cada posición tiene su propio
    bloque 2,54×2,54 mm -> todos los alvéolos visibles de extremo a extremo y patillas siempre debajo!)."""
    L = sc._layer_base
    xs = [(i - (n_pins - 1) / 2.0) * pitch for i in range(n_pins)]
    zt = height + 0.04
    for i, px in enumerate(xs):
        # Celda individual 2,54×2,54×height
        sc.add_box(px, 0.0, 0.0, pitch, 2.54, height, COL_PLASTIC_BK, layer=L,
                   stroke="#1D222B", stroke_w=0.42, top_color=lighten(COL_PLASTIC_BK, 16),
                   bot_color=lighten(COL_PLASTIC_BK, 14))
        # Alvéolo superior (z_bias=+0.70 garantiza visibilidad sobre su propia celda en ambos extremos)
        sc.add_rect_2d(px, 0.0, zt, 1.32, 1.32, COL_PLASTIC_DK, layer=L,
                       stroke="#6A7688", stroke_w=0.40, flat_color=True, side=+1, z_bias=0.65)
        sc.add_rect_2d(px, 0.0, zt + 0.015, 0.56, 0.56, COL_GOLD, layer=L,
                       stroke=None, flat_color=True, side=+1, z_bias=0.72)
        if pin_highlights and i in pin_highlights:
            sc.add_disk(px, 0.0, zt + 0.025, 0.84, pin_highlights[i], n_seg=12,
                        layer=L, stroke="#FFFFFF", stroke_w=0.4, flat_color=True, side=+1, z_bias=0.80)
        # Patilla inferior (z_bias=-0.45 queda siempre detrás de la pared frontal de su celda)
        if show_legs:
            sc.add_box(px, 0.0, -leg_len, 0.54, 0.54, leg_len, COL_SILVER,
                       layer=L, stroke=INK_DARK, stroke_w=0.28, metallic=True, z_bias=-0.45)


def draw_pines_y_jumpers(sc: Scene3D):
    """Conjunto de conectores 2,54 mm del kit dispuestos en paralelo (todo en capa L sin solapes)."""
    L = sc._layer_base
    # 1. Tira macho 12 pines (y = +12.5)
    sc.push_tf(ty=+12.5)
    draw_tira_macho(sc, n_pins=12)
    sc.pop_tf()

    # 2. Zócalo hembra 12 posiciones (y = 0.0)
    draw_zocalo_hembra(sc, n_pins=12)

    # 3. 2 Jumpers puente de 2 vías (y = -12.5, x = -7 y +7)
    for jx in (-7.0, +7.0):
        sc.add_box(jx, -12.5, 0.0, 5.0, 2.5, 6.0, COL_PLASTIC_BK, layer=L,
                   stroke=INK_DARK, stroke_w=0.55, top_color=lighten(COL_PLASTIC_BK, 18))
        # Pestañas inferiores estrictamente en z = -0.65..0.0 (sin solape con cuerpo 0..6)
        sc.add_box(jx - 2.22, -12.5, -0.65, 0.56, 2.5, 0.65, COL_PLASTIC_BK, layer=L, stroke_w=0.3)
        sc.add_box(jx + 2.22, -12.5, -0.65, 0.56, 2.5, 0.65, COL_PLASTIC_BK, layer=L, stroke_w=0.3)
        for dx in (-1.27, +1.27):
            sc.add_rect_2d(jx + dx, -12.5, -0.03, 1.3, 1.3, COL_PLASTIC_DK,
                           layer=L, stroke="#6A7688", stroke_w=0.35, side=-1, z_bias=0.06)
            sc.add_rect_2d(jx + dx, -12.5, -0.045, 0.65, 0.65, COL_GOLD,
                           layer=L, stroke=None, side=-1, z_bias=0.10)
        sc.add_rect_2d(jx, -12.5, -0.04, 2.6, 0.5, COL_GOLD, layer=L, stroke=None, side=-1, z_bias=0.08)


# =============================================================================
# 4. LED 5 mm ROJO DIFUSO (2 PATAS) Y LED RGB 5 mm (4 PATAS, CÁTODO COMÚN)
# =============================================================================
def draw_led_5mm(sc: Scene3D, color_name="red", show_legs=True):
    """LED T-1¾ de Ø 5 mm opaco y limpio (todo en capa L sin solapes ni costuras)."""
    L = sc._layer_base
    col = LED_COLORS.get(color_name, LED_COLORS["red"])
    col_dk = darken(col, 30)

    # Faldón inferior (z = 0..1.15 mm, Ø 5.9 mm con chaflán plano en cátodo +X; inicio en π evita 3 vértices colineales!)
    n_seg = 24
    ang = np.linspace(math.pi, 3 * math.pi, n_seg, endpoint=False)
    xs = np.minimum(2.95 * np.cos(ang), 2.52)
    ys = 2.95 * np.sin(ang)
    bot = np.column_stack([xs, ys, np.zeros(n_seg)])
    top = np.column_stack([xs, ys, np.full(n_seg, 1.15)])
    for i in range(n_seg):
        j = (i + 1) % n_seg
        sc.add_poly([bot[i], bot[j], top[j], top[i]], col_dk, layer=L, stroke="self", stroke_w=0.4, cull=True)
    sc.add_poly(top, col, layer=L, stroke=INK_DARK, stroke_w=0.55, cull=True)
    sc.add_poly(bot[::-1], col_dk, layer=L, stroke=INK_DARK, stroke_w=0.55, cull=True)

    # Cuerpo cilíndrico (z = 1.15..6.1) + cúpula semiesférica (6.1..8.6) en la MISMA capa L, opaco!
    sc.add_cylinder(0.0, 0.0, 1.15, 6.1, 2.5, col, n_seg=24, layer=L, side_color=col_dk,
                    stroke=None, stroke_w=0.0, top_stroke_w=0.0, opacity=1.0)
    sc.add_dome(0.0, 0.0, 6.1, 2.5, 2.5, lighten(col, 14), n_lat=7, n_lon=24,
                layer=L, opacity=1.0)
    sc.add_disk(-0.85, -0.65, 8.22, 0.50, (255, 224, 224), n_seg=10, layer=L,
                stroke=None, flat_color=True, side=+1, z_bias=0.14)

    # Base inferior (-Z) marcas + / −
    sc.add_plane_text(-1.27, +1.55, -0.05, "+", size_mm=1.35, color="#FFFFFF", side=-1, layer=L, z_bias=0.10)
    sc.add_plane_text(+1.27, +1.55, -0.05, "−", size_mm=1.35, color="#FFFFFF", side=-1, layer=L, z_bias=0.10)

    if show_legs:
        sc.add_box(-1.27, 0.0, -16.0, 0.54, 0.54, 16.0, COL_SILVER, layer=L, metallic=True, stroke_w=0.3)
        sc.add_box(+1.27, 0.0, -12.0, 0.54, 0.54, 12.0, COL_SILVER, layer=L, metallic=True, stroke_w=0.3)


def draw_led_rgb_5mm(sc: Scene3D, show_legs=True, leg_len=11.0, pin_pitch=1.8):
    """LED RGB difuso blanco lechoso de 5 mm con 4 patillas en línea (S12 · LED RGB):
    Pin 1: R (rojo), Pin 2: GND cátodo común (pata más larga!), Pin 3: G (verde), Pin 4: B (azul).
    Patillas alineadas a lo largo de Y (para encajar directo en S12) o X si se rota.
    """
    L = sc._layer_base
    col_body = (232, 238, 248)
    col_rim  = (204, 214, 228)

    # Faldón inferior Ø 5.8 mm con chaflán plano en +Y (inicio en -π/2 evita 3 vértices colineales!)
    n_seg = 24
    ang = np.linspace(-math.pi / 2.0, 1.5 * math.pi, n_seg, endpoint=False)
    xs = 2.9 * np.cos(ang)
    ys = np.minimum(2.9 * np.sin(ang), 2.48)
    bot = np.column_stack([xs, ys, np.zeros(n_seg)])
    top = np.column_stack([xs, ys, np.full(n_seg, 1.15)])
    for i in range(n_seg):
        j = (i + 1) % n_seg
        sc.add_poly([bot[i], bot[j], top[j], top[i]], col_rim, layer=L, stroke="self", stroke_w=0.4, cull=True)
    sc.add_poly(top, col_body, layer=L, stroke=INK_DARK, stroke_w=0.55, cull=True)
    sc.add_poly(bot[::-1], col_rim, layer=L, stroke=INK_DARK, stroke_w=0.55, cull=True)

    # Cuerpo cilíndrico blanco lechoso + cúpula con 3 puntos sutiles RGB en la cúspide
    sc.add_cylinder(0.0, 0.0, 1.15, 6.1, 2.5, col_body, n_seg=24, layer=L, side_color=col_rim,
                    stroke=None, stroke_w=0.0, top_stroke_w=0.0, opacity=1.0)
    sc.add_dome(0.0, 0.0, 6.1, 2.5, 2.5, (242, 246, 252), n_lat=7, n_lon=24, layer=L, opacity=1.0)
    # 3 halos diminutos R, G, B en la cúpula para identificar visualmente LED RGB sin texto
    sc.add_disk(-0.75, +0.45, 8.20, 0.42, LED_COLORS["red"],   n_seg=10, layer=L, stroke=None, flat_color=True, side=+1, z_bias=0.14)
    sc.add_disk( 0.00, -0.75, 8.20, 0.42, LED_COLORS["green"], n_seg=10, layer=L, stroke=None, flat_color=True, side=+1, z_bias=0.14)
    sc.add_disk(+0.75, +0.45, 8.20, 0.42, LED_COLORS["blue"],  n_seg=10, layer=L, stroke=None, flat_color=True, side=+1, z_bias=0.14)

    if show_legs:
        # 4 patillas en línea a lo largo de Y: [+1.5p (R), +0.5p (GND larga), -0.5p (G), -1.5p (B)]
        ys4 = [+1.5 * pin_pitch, +0.5 * pin_pitch, -0.5 * pin_pitch, -1.5 * pin_pitch]
        lens = [leg_len * 0.85, leg_len * 1.12, leg_len * 0.90, leg_len * 0.78]
        cols = [LED_COLORS["red"], PIN_MASA, LED_COLORS["green"], LED_COLORS["blue"]]
        for py, ll, c_ring in zip(ys4, lens, cols):
            sc.add_box(0.0, py, -0.75, 0.62, 0.62, 0.75, c_ring, layer=L, stroke_w=0.22)
            sc.add_box(0.0, py, -ll, 0.48, 0.48, ll - 0.75, COL_SILVER, layer=L, metallic=True, stroke_w=0.26)


# =============================================================================
# 5. RESISTENCIAS AXIALES 1/4 W (MALLA CONTINUA DE REVOLUCIÓN SIN SOLAPES)
# =============================================================================
def _resistor_lathe_segments(bands, r_mid=1.12, r_cap=1.30):
    """Segmentos axiales contiguos s ∈ [-3.25 .. +3.25] para un cuerpo 1/4 W sin ningún solape."""
    b0 = BAND_COLORS[bands[0]]
    b1 = BAND_COLORS[bands[1]]
    b2 = BAND_COLORS[bands[2]]
    b3 = BAND_COLORS[bands[3]]
    m3 = (bands[3] == "gold" or bands[3] == "silver")
    beige = COL_RES_BEIGE
    return [
        # Extremo izq. redondeado + bulbo izq. con banda 1 integrada
        (-3.25, 0.50, -3.05, 1.05, beige, False),
        (-3.05, 1.05, -2.82, r_cap, beige, False),
        (-2.82, r_cap, -2.26, r_cap, b0, False),          # Banda 1
        (-2.26, r_cap, -2.02, r_mid, beige, False),       # Transición a cintura
        # Cintura central con bandas 2 y 3 integradas a ras
        (-2.02, r_mid, -1.52, r_mid, beige, False),
        (-1.52, r_mid, -0.96, r_mid, b1, False),          # Banda 2
        (-0.96, r_mid, -0.44, r_mid, beige, False),
        (-0.44, r_mid, +0.12, r_mid, b2, False),          # Banda 3
        (+0.12, r_mid, +2.02, r_mid, beige, False),
        # Bulbo derecho con banda 4 (tolerancia oro) + extremo redondeado
        (+2.02, r_mid, +2.26, r_cap, beige, False),
        (+2.26, r_cap, +2.82, r_cap, b3, m3),             # Banda 4
        (+2.82, r_cap, +3.05, 1.05, beige, False),
        (+3.05, 1.05, +3.25, 0.50, beige, False),
    ]


def draw_resistor_axial(sc: Scene3D, bands, cy=0.0, pitch=15.24, leg_down=3.6,
                        vertical=False, leg_span=3.6):
    """Dibuja una resistencia axial 1/4 W con bandas continuas integradas en la malla (0 deformaciones).
    - vertical=False: horizontal centrada en (0, cy, z=1.4) con patas en ±pitch/2.
    - vertical=True:  montaje vertical en pie (como R1–R3 en la placa redonda): cuerpo en (0, cy, z=1.0..7.5),
                      pata inferior baja por (0, cy) y pata superior hace horquilla hasta (leg_span, cy).
    """
    L = sc._layer_base
    segs = _resistor_lathe_segments(bands)

    if not vertical:
        hx = pitch / 2.0
        zc = 1.45
        # Cuerpo de revolución continuo en [-3.25 .. +3.25] (TODO en capa L!)
        sc.add_lathe_axis((0.0, cy, zc), (1.0, 0.0, 0.0), segs, n_seg=18, layer=L,
                          cap_start=True, cap_end=True, stroke_cap=INK_SOFT, stroke_w=0.35)
        # Patas horizontales estrictamente desde ±3.25 hasta ±(hx - 0.25)
        sc.add_cylinder_between((-hx + 0.15, cy, zc), (-3.25, cy, zc), 0.30, COL_SILVER,
                                n_seg=10, layer=L, metallic=True, caps=False)
        sc.add_cylinder_between((+3.25, cy, zc), (+hx - 0.15, cy, zc), 0.30, COL_SILVER,
                                n_seg=10, layer=L, metallic=True, caps=False)
        # Codos suaves en las 2 esquinas + patas verticales bajando hacia -Z (misma capa L!)
        for sx in (-1.0, +1.0):
            ex = sx * hx
            sc.add_cylinder_between((ex - sx * 0.22, cy, zc), (ex, cy, zc - 0.28), 0.30, COL_SILVER,
                                    n_seg=10, layer=L, metallic=True, caps=False)
            sc.add_cylinder_between((ex, cy, zc - 0.25), (ex, cy, -leg_down), 0.30, COL_SILVER,
                                    n_seg=10, layer=L, metallic=True, caps=True, stroke_w=0.28)
    else:
        # Resistencia axial en pie (vertical, huella R_Axial_Vertical de S11 · R1–R3)
        z_mid = 4.35  # cuerpo de z = 1.10 a z = 7.60
        sc.add_lathe_axis((0.0, cy, z_mid), (0.0, 0.0, 1.0), segs, n_seg=16, layer=L,
                          cap_start=True, cap_end=True, stroke_cap=INK_SOFT, stroke_w=0.35)
        # Pata inferior recta en (0, cy)
        sc.add_cylinder_between((0.0, cy, -leg_down), (0.0, cy, 1.10), 0.28, COL_SILVER,
                                n_seg=10, layer=L, metallic=True, caps=True, stroke_w=0.25)
        # Horquilla superior: sube de 7.60 a 8.55, gira en arco hasta x = leg_span, baja hasta -leg_down
        arch_pts = [
            (0.0, cy, 7.60),
            (0.0, cy, 8.45),
            (leg_span * 0.25, cy, 8.95),
            (leg_span * 0.75, cy, 8.95),
            (leg_span, cy, 8.45),
            (leg_span, cy, -leg_down),
        ]
        for i in range(len(arch_pts) - 1):
            sc.add_cylinder_between(arch_pts[i], arch_pts[i + 1], 0.28, COL_SILVER,
                                    n_seg=10, layer=L, metallic=True,
                                    caps=(i == len(arch_pts) - 2), stroke_w=0.25)


def draw_resistencias(sc: Scene3D):
    """Los 3 valores reales de resistencias 1/4 W del kit (8 uds. en total):
    - 100 Ω ±5 % (marrón-negro-marrón-oro, 3 uds.)
    - 220 Ω ±5 % (rojo-rojo-marrón-oro, 3 uds.)
    - 4,7 kΩ ±5 % (amarillo-violeta-rojo-oro, 2 uds.)
    """
    draw_resistor_axial(sc, ["brown", "black", "brown", "gold"],  cy=+5.2)
    draw_resistor_axial(sc, ["red", "red", "brown", "gold"],      cy=0.0)
    draw_resistor_axial(sc, ["yellow", "violet", "red", "gold"],  cy=-5.2)


# =============================================================================
# 6. PULSADOR TÁCTIL 6 × 6 mm (cuerpo negro, 4 remaches, 4 patas gull-wing)
# =============================================================================
def draw_pulsador_6x6(sc: Scene3D):
    """Pulsador táctil THT 6 × 6 mm. Todo en capa L sin solapes."""
    L = sc._layer_base
    sc.add_box(0.0, 0.0, 0.0, 6.0, 6.0, 3.5, COL_PLASTIC_BK, layer=L,
               stroke=INK_DARK, stroke_w=0.65, top_color=lighten(COL_PLASTIC_BK, 16),
               bot_color=(64, 70, 82))
    for sx in (-2.2, +2.2):
        for sy in (-2.2, +2.2):
            sc.add_cylinder(sx, sy, 3.5, 3.85, 0.48, COL_PLASTIC_DK, n_seg=10, layer=L, stroke_w=0.3)
    sc.add_cylinder(0.0, 0.0, 3.5, 5.2, 1.75, (28, 32, 38), n_seg=20, layer=L,
                    side_color=(20, 24, 30), stroke=INK_DARK, top_stroke_w=0.65)
    # 4 patas estrictamente fuera de ±3.0 mm (hombro ±3.0..±3.45, pata ±3.45..±3.80)
    for sx in (-1, +1):
        for sy in (-2.25, +2.25):
            sc.add_box(sx * 3.225, sy, 0.55, 0.45, 0.72, 0.45, COL_SILVER, layer=L, metallic=True, stroke_w=0.25)
            sc.add_box(sx * 3.625, sy, -3.4, 0.35, 0.70, 4.40, COL_SILVER, layer=L, metallic=True, stroke_w=0.28)
    # Rebajes longitudinales en base inferior (-Z, cull=True)
    sc.add_rect_2d(-2.0, 0.0, -0.03, 0.75, 5.2, COL_PLASTIC_DK, layer=L, stroke="#9AA4B4", stroke_w=0.35, side=-1, z_bias=0.06)
    sc.add_rect_2d(+2.0, 0.0, -0.03, 0.75, 5.2, COL_PLASTIC_DK, layer=L, stroke="#9AA4B4", stroke_w=0.35, side=-1, z_bias=0.06)
    sc.add_plane_text(-0.9, +0.9, -0.05, "A", size_mm=1.35, color="#A8F0C6", side=-1, layer=L, z_bias=0.10)
    sc.add_plane_text(+0.9, +0.9, -0.05, "B", size_mm=1.35, color="#A8F0C6", side=-1, layer=L, z_bias=0.10)


# =============================================================================
# 7. POTENCIÓMETRO 10 kΩ RK09K (cuerpo negro '10K', eje largo en D 30 mm)
# =============================================================================
def draw_potenciometro_10k(sc: Scene3D):
    """Potenciómetro rotativo 10 kΩ (RK09K). Todo en capa L sin solapes."""
    L = sc._layer_base
    sc.add_box(0.0, 0.0, 0.0, 9.6, 6.8, 9.8, COL_PLASTIC_BK, layer=L,
               stroke=INK_DARK, stroke_w=0.65, top_color=lighten(COL_PLASTIC_BK, 16))
    sc.add_plane_text(0.0, 0.0, 9.85, "10K", size_mm=2.2, color="#FFFFFF", side=+1, layer=L, z_bias=0.14)
    # Chapa trasera (-Y = -3.4..-3.9) y abrazaderas laterales (±4.8..±5.3)
    sc.add_box(0.0, -3.65, 0.3, 9.6, 0.5, 9.2, COL_SILVER, layer=L, metallic=True, stroke_w=0.45)
    for sx in (-5.05, +5.05):
        sc.add_box(sx, -1.2, 0.2, 0.5, 4.6, 9.4, COL_SILVER, layer=L, metallic=True, stroke_w=0.4)
        sc.add_box(sx, -1.2, -3.6, 0.5, 2.2, 3.8, COL_STEEL, layer=L, metallic=True, stroke_w=0.3)

    # Collarín + eje largo plástico negro saliendo hacia +Y (sin solapes)
    sc.add_cylinder_between((0.0, 3.4, 4.9), (0.0, 5.2, 4.9), 3.3, (52, 58, 68), n_seg=18, layer=L)
    sc.add_cylinder_between((0.0, 5.2, 4.9), (0.0, 12.2, 4.9), 2.95, COL_PLASTIC_BK, n_seg=20, layer=L)
    sc.add_cylinder_between((0.0, 12.2, 4.9), (0.0, 21.8, 4.9), 2.70, (48, 54, 64), n_seg=18, layer=L)
    sc.add_box(0.0, 21.95, 4.9, 4.6, 0.3, 0.9, COL_PLASTIC_DK, layer=L, stroke=INK_DARK, stroke_w=0.25)

    # 3 pines eléctricos en fila (collarín -0.8..0 + pin -4.0..-0.8, cero solape, misma capa L)
    for px, pcol, lbl in [(-2.54, PIN_MASA, "1"), (0.0, PIN_SAT, "2"), (+2.54, PIN_ALIM, "3")]:
        sc.add_box(px, +1.8, -0.8, 1.05, 0.58, 0.8, pcol, layer=L, stroke_w=0.2)
        sc.add_box(px, +1.8, -4.0, 0.85, 0.42, 3.2, COL_SILVER, layer=L, metallic=True, stroke_w=0.3)
        sc.add_plane_text(px, +1.8, -0.05, lbl, size_mm=1.2, color="#FFFFFF", side=-1, layer=L, z_bias=0.10)


# =============================================================================
# 8. ANTENA MONOPOLO 17,5 cm (CABLE ÚNICAMENTE) + TIRA 2 PINES J1
# =============================================================================
def draw_antena_hilo(sc: Scene3D, length_mm=30.0, bent_foot=True,
                     jacket_col=(188, 196, 206)):
    """Antena monopolo λ/4 de 17,5 cm: ÚNICAMENTE un cable/hilo con la punta pelada para soldar.
    Sin casquillos metálicos, sin bornas ni adornos extra. Todo en capa L sin solapes."""
    L = sc._layer_base
    # Segmento pelado/estañado en la base para soldar al pad central ANT1
    if bent_foot:
        # Pie horizontal de 3,5 mm para apoyar plano sobre el pad SMD ANT1 + subida vertical
        sc.add_cylinder_between((-3.2, 0.0, 0.35), (0.0, 0.0, 0.35), 0.36, COL_SILVER,
                                n_seg=12, layer=L, metallic=True, caps=True, stroke_w=0.25)
        sc.add_cylinder_between((0.0, 0.0, 0.35), (0.0, 0.0, 3.2), 0.36, COL_SILVER,
                                n_seg=12, layer=L, metallic=True, caps=False)
        z_start = 3.2
    else:
        sc.add_cylinder_between((0.0, 0.0, 0.0), (0.0, 0.0, 3.2), 0.36, COL_SILVER,
                                n_seg=12, layer=L, metallic=True, caps=True, stroke_w=0.25)
        z_start = 3.2

    # Cable fino uniforme (funda gris/plateada limpia como en fotos/satelite_montado_cara_a.jpg)
    sc.add_cylinder_between((0.0, 0.0, z_start), (0.0, 0.0, length_mm), 0.58, jacket_col,
                            n_seg=14, layer=L, side_color=darken(jacket_col, 24),
                            caps=True, stroke_w=0.35)


def draw_antena_y_borna(sc: Scene3D):
    """Ficha de catálogo E-08: cable de antena 17,5 cm únicamente (izq.) + tira macho 2p J1 (dcha.)."""
    # Izquierda: únicamente el cable de antena de 17,5 cm
    sc.push_tf(tx=-6.5)
    draw_antena_hilo(sc, length_mm=26.0, bent_foot=True)
    sc.pop_tf()

    # Derecha: tira de 2 pines macho J1 (+BAT rojo / −GND negro) sin rayos X
    sc.push_tf(tx=+6.0)
    draw_tira_macho(sc, n_pins=2, pin_colors=[PIN_ALIM, PIN_MASA], pin_up=6.0, leg_down=3.0)
    sc.pop_tf()
