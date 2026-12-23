#!/usr/bin/env python3
"""Generador del Manual Visual de Montaje 3D Estilo LEGO Ultraminimalista (18 pasos)
para el satélite CanSat ESERO España (placa redonda 2250789A-Y8-201103).

Características:
- Usa exclusivamente los modelos CAD 3D de alta precisión de montaje_lego/piezas_3d/
  (idénticos a catalogo_piezas_3d.pdf, con perspectiva y capas 100 % corregidas).
- Montaje completo y granular en 18 pasos independientes (fiel a fotos/satelite_montado_cara_a.jpg
  y 124548986.jpg + 3× resistencias 100 Ω R1–R3 + LED RGB 5 mm 4p).
- Pines MACHO y zócalos HEMBRA completamente separados en piezas y pasos propios.
- Antena: únicamente cable de 17,5 cm (sin casquillos ni bornas).
- Maquetación ultraminimalista: en cada página solo piezas, número de paso y animación 3D.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from piezas_3d import (
    Scene3D,
    draw_placa_redonda,
    draw_pro_mini,
    draw_ft232rl,
    draw_rfm69hw,
    draw_bmp280,
    draw_mpu6050,
    draw_hw125_sd,
    draw_zumbador,
    draw_interruptor_dpdt,
    draw_tira_macho,
    draw_zocalo_hembra,
    draw_led_rgb_5mm,
    draw_resistor_axial,
    draw_antena_hilo,
    REDONDA_R, REDONDA_T, REDONDA_SH1_L, REDONDA_SH1_R, REDONDA_SH1_F,
    REDONDA_SH1_I2C, REDONDA_BZ1_CTR, REDONDA_P1, REDONDA_ANT1,
    REDONDA_BMP, REDONDA_MPU, REDONDA_SD, REDONDA_RGB, REDONDA_RES,
    REDONDA_SW1_CTR, REDONDA_J1, REDONDA_U1_CTR,
)
from piezas_3d.engine import (
    COL_GOLD, COL_SILVER,
    PIN_ALIM, PIN_MASA, PIN_SPI, PIN_RADIO, PIN_I2C, PIN_SAT, PIN_ANT, PIN_AVISO,
)

OUT_DIR = os.path.join(HERE, "renders", "montaje")
os.makedirs(OUT_DIR, exist_ok=True)

T = REDONDA_T          # 1.6 mm espesor PCB redonda
H_SOC = 8.5            # altura estándar zócalo hembra 2,54 mm
H_SPC = 2.5            # altura separador plástico tira macho


# =============================================================================
# Posicionamiento exacto (0 mm desfase) sobre la placa redonda
# =============================================================================
def _draw_shadow(sc: Scene3D, z_plane=-0.35):
    sc.add_disk(1.2, -1.5, z_plane, REDONDA_R + 0.9, (206, 222, 238), n_seg=48,
                layer=-90.0, stroke=None, flat_color=True, cull=False)


def _guide(sc: Scene3D, x, y, z0, z1, color="#2563EB", layer=62.0):
    sc.add_line((x, y, z0), (x, y, z1), color=color, width=1.45, layer=layer, dashed=True, opacity=0.82)


def _place_socket(sc: Scene3D, pins_xy, z_base, layer_base, show_legs=False, pin_highlights=None):
    xs = [p[0] for p in pins_xy]
    ys = [p[1] for p in pins_xy]
    cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
    vertical = (max(ys) - min(ys)) > (max(xs) - min(xs))
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=cx, ty=cy, tz=z_base, rz=(-90.0 if vertical else 0.0))
    draw_zocalo_hembra(sc, n_pins=len(pins_xy), height=H_SOC, show_legs=show_legs,
                       leg_len=2.8, pin_highlights=pin_highlights)
    sc.pop_tf()


def _place_bz1(sc: Scene3D, dz=0.0, layer_base=20.0):
    bx, by = REDONDA_BZ1_CTR
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=bx, ty=by, tz=T + dz)
    draw_zumbador(sc, show_legs=(dz > 0.1), leg_plus=5.2, leg_minus=3.4, pin_half=1.95)
    sc.pop_tf()


def _place_resistors(sc: Scene3D, dz=0.0, layer_base=20.0):
    sc.set_layer_base(layer_base)
    for _, (x0, y0), (x1, y1) in REDONDA_RES:
        sc.push_tf(tx=x0, ty=y0, tz=T + dz)
        draw_resistor_axial(sc, ["brown", "black", "brown", "gold"],
                            vertical=True, leg_span=(x1 - x0), leg_down=(3.0 if dz > 0.1 else 0.0))
        sc.pop_tf()


def _place_led_rgb(sc: Scene3D, dz=0.0, layer_base=20.0):
    cy = (REDONDA_RGB[0][1] + REDONDA_RGB[-1][1]) / 2.0
    cx = REDONDA_RGB[0][0]
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=cx, ty=cy, tz=T + dz)
    draw_led_rgb_5mm(sc, show_legs=(dz > 0.1), leg_len=5.2, pin_pitch=1.8)
    sc.pop_tf()


def _place_sw1(sc: Scene3D, dz=0.0, layer_base=20.0):
    swx, swy = REDONDA_SW1_CTR
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=swx, ty=swy, tz=T + dz, rz=90.0)
    draw_interruptor_dpdt(sc, show_legs=(dz > 0.1))
    sc.pop_tf()


def _place_j1(sc: Scene3D, dz=0.0, layer_base=20.0):
    cx = REDONDA_J1[0][0]
    cy = (REDONDA_J1[0][1] + REDONDA_J1[1][1]) / 2.0
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=cx, ty=cy, tz=T + dz, rz=90.0)
    draw_tira_macho(sc, n_pins=2, pin_colors=[PIN_ALIM, PIN_MASA],
                    pin_up=5.8, leg_down=(2.8 if dz > 0.1 else 0.0))
    sc.pop_tf()


def _place_sh1_12p(sc: Scene3D, dz=0.0, layer_base=20.0):
    show_l = (dz > 0.1)
    _place_socket(sc, REDONDA_SH1_L, T + dz, layer_base, show_legs=show_l,
                  pin_highlights={0: PIN_RADIO, 8: PIN_ALIM})
    _place_socket(sc, REDONDA_SH1_R, T + dz, layer_base, show_legs=show_l,
                  pin_highlights={4: PIN_AVISO})


def _place_sh1_f_i2c(sc: Scene3D, dz=0.0, layer_base=20.0):
    show_l = (dz > 0.1)
    _place_socket(sc, REDONDA_SH1_F, T + dz, layer_base, show_legs=show_l,
                  pin_highlights={2: PIN_ALIM, 5: PIN_AVISO})
    _place_socket(sc, REDONDA_SH1_I2C, T + dz, layer_base, show_legs=show_l,
                  pin_highlights={0: PIN_I2C, 1: PIN_I2C})


def _place_p1_socket(sc: Scene3D, dz=0.0, layer_base=20.0):
    _place_socket(sc, REDONDA_P1, T + dz, layer_base, show_legs=(dz > 0.1),
                  pin_highlights={2: PIN_ALIM, 5: PIN_AVISO})


def _place_bmp_socket(sc: Scene3D, dz=0.0, layer_base=20.0):
    _place_socket(sc, REDONDA_BMP, T + dz, layer_base, show_legs=(dz > 0.1),
                  pin_highlights={5: PIN_ALIM})


def _place_promini(sc: Scene3D, dz=0.0, layer_base=36.0, show_pins=True):
    z0 = T + H_SOC + H_SPC + dz
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=+0.2, ty=-5.77, tz=z0)
    draw_pro_mini(sc, show_male_pins=show_pins, pin_side=-1, seated=(dz <= 0.1))
    sc.pop_tf()


def _place_bmp280(sc: Scene3D, dz=0.0, layer_base=36.0, show_pins=True):
    z0 = T + H_SOC + H_SPC + dz
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=+15.6, ty=-3.55, tz=z0, rz=180.0)
    draw_bmp280(sc, show_male_pins=show_pins, pin_side=-1, seated=(dz <= 0.1))
    sc.pop_tf()


def _place_hw125(sc: Scene3D, dz=0.0, layer_base=24.0):
    sc.set_layer_base(layer_base)
    # Con tz = T + 25.4 (+dz), las 6 puntas acodadas (x_local=-25.4) apoyan exactamente en z=T (0 mm de desvío!)
    sc.push_tf(tx=-16.2, ty=+1.05, tz=T + 25.4 + dz, ry=-90.0)
    draw_hw125_sd(sc, bridge_3v3=True, right_angle=True)
    sc.pop_tf()


def _place_rfm69_cara_b(sc: Scene3D, dz_b=0.0, layer_base=20.0):
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=REDONDA_U1_CTR[0], ty=REDONDA_U1_CTR[1], tz=-dz_b, rz=90.0, rx=180.0)
    draw_rfm69hw(sc)
    sc.pop_tf()


def _place_mpu_pins_cara_b(sc: Scene3D, dz_b=0.0, layer_base=20.0):
    cx = REDONDA_MPU[0][0]
    cy = (REDONDA_MPU[0][1] + REDONDA_MPU[-1][1]) / 2.0
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=cx, ty=cy, tz=-dz_b, rz=-90.0, rx=180.0)
    pcols = [COL_SILVER] * 7 + [PIN_ALIM]
    draw_tira_macho(sc, n_pins=8, pin_colors=pcols, pin_up=5.4, leg_down=(2.4 if dz_b > 0.1 else 0.0))
    sc.pop_tf()


def _place_mpu_cara_b(sc: Scene3D, dz_b=0.0, layer_base=36.0, show_pins=False):
    cy = (REDONDA_MPU[0][1] + REDONDA_MPU[-1][1]) / 2.0
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=+25.4 - 6.2, ty=cy, tz=-(H_SPC + 1.4 + dz_b), rz=-90.0)
    draw_mpu6050(sc, show_male_pins=show_pins, pin_side=+1)
    sc.pop_tf()


def _place_antena(sc: Scene3D, dz=0.0, layer_base=26.0, length_mm=42.0, tilt_y=-14.0):
    ax, ay = REDONDA_ANT1
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=ax, ty=ay, tz=T + dz, rz=180.0, ry=tilt_y)
    draw_antena_hilo(sc, length_mm=length_mm, bent_foot=True)
    sc.pop_tf()


def _place_p1_elevador(sc: Scene3D, dz=0.0, layer_base=34.0):
    _place_socket(sc, REDONDA_P1, T + H_SOC + dz, layer_base, show_legs=(dz > 0.1),
                  pin_highlights={2: PIN_ALIM, 5: PIN_AVISO})


def _place_ft232(sc: Scene3D, dz=0.0, layer_base=42.0):
    sc.set_layer_base(layer_base)
    sc.push_tf(tx=+0.25, ty=-25.8 - 5.5, tz=T + 2 * H_SOC + 20.5 + dz, rz=90.0, ry=90.0)
    draw_ft232rl(sc, jumper_3v3=True)
    sc.pop_tf()


def _draw_mounted_state(sc: Scene3D, upto_step: int, viewing_face: str = "A",
                        rear_p1: bool = False, left_front: bool = False):
    """Dibuja la PCB redonda y todos los componentes ya montados hasta upto_step (0..18).
    - left_front=True cuando la cámara está en az≈-40° (HW-125, R1–R3, LED RGB y ANT1 en primer plano izq.).
    - rear_p1=True cuando la cámara está en az≈154° (P1/FT232RL al fondo, esero delante).
    """
    sc.set_layer_base(0.0)
    draw_placa_redonda(sc)

    la_base = 20.0 if viewing_face == "A" else -42.0
    la_top  = 36.0 if viewing_face == "A" else -58.0
    lb_base = 20.0 if viewing_face == "B" else -42.0
    lb_top  = 36.0 if viewing_face == "B" else -58.0

    # Si left_front=True (az≈-40°), orden real de profundidad con margen >=16 (supera side_layer +14):
    # Pro Mini (36 -> 50) < HW-125 vertical (54 -> 68, tapa al 100% Pro Mini!) < R1–R3 / LED RGB (70, delante de HW-125!)
    la_res_led = (70.0 if (left_front and viewing_face == "A") else la_base)

    if upto_step >= 1:
        _place_bz1(sc, dz=0.0, layer_base=la_base)
    if upto_step >= 2:
        _place_resistors(sc, dz=0.0, layer_base=la_res_led)
    if upto_step >= 3:
        _place_led_rgb(sc, dz=0.0, layer_base=la_res_led)
    if upto_step >= 4:
        _place_sw1(sc, dz=0.0, layer_base=la_base)
    if upto_step >= 5:
        _place_j1(sc, dz=0.0, layer_base=la_base)
    if upto_step >= 6:
        _place_sh1_12p(sc, dz=0.0, layer_base=la_base)
    if upto_step >= 7:
        _place_sh1_f_i2c(sc, dz=0.0, layer_base=la_base)
    if upto_step >= 8:
        _place_p1_socket(sc, dz=0.0, layer_base=(16.0 if (rear_p1 and viewing_face == "A") else la_base))
    if upto_step >= 9:
        _place_bmp_socket(sc, dz=0.0, layer_base=la_base)
    # Paso 10 es sub-montaje externo Pro Mini + pines macho
    if upto_step >= 11:
        _place_promini(sc, dz=0.0, layer_base=la_top, show_pins=True)
    # Paso 12 es sub-montaje externo BMP280 + pines macho
    if upto_step >= 13:
        _place_bmp280(sc, dz=0.0, layer_base=la_top, show_pins=True)
    if upto_step >= 14:
        if viewing_face == "A" and (rear_p1 or left_front):
            # 54.0 > 36.0+14.0=50.0 -> HW-125 tapa por completo la esquina trasera de Pro Mini y sus pads!
            hw_layer = 54.0
        else:
            hw_layer = la_base
        _place_hw125(sc, dz=0.0, layer_base=hw_layer)
    if upto_step >= 15:
        _place_rfm69_cara_b(sc, dz_b=0.0, layer_base=lb_base)
    if upto_step >= 16:
        _place_mpu_pins_cara_b(sc, dz_b=0.0, layer_base=lb_base)
        _place_mpu_cara_b(sc, dz_b=0.0, layer_base=lb_top, show_pins=False)
    if upto_step >= 17:
        ant_layer = (70.0 if (rear_p1 and viewing_face == "A") else (52.0 if left_front else la_base))
        _place_antena(sc, dz=0.0, layer_base=ant_layer, length_mm=42.0, tilt_y=-14.0)
    if upto_step >= 18:
        if rear_p1 and viewing_face == "A":
            _place_p1_elevador(sc, dz=0.0, layer_base=17.0)
            _place_ft232(sc, dz=0.0, layer_base=18.0)
        else:
            _place_p1_elevador(sc, dz=0.0, layer_base=la_top)
            _place_ft232(sc, dz=0.0, layer_base=la_top + 12.0 if viewing_face == "A" else lb_top - 28.0)


def _new_cara_a_scene(az=30.0, el=35.0, w=1560, h=1040, margin=0.06):
    sc = Scene3D(azim_deg=az, elev_deg=el, width=w, height=h, auto_fit=True, margin_frac=margin)
    _draw_shadow(sc, z_plane=-0.4)
    return sc


def _new_cara_b_scene(az=-32.0, el=36.0, w=1560, h=1040, margin=0.06):
    sc = Scene3D(azim_deg=az, elev_deg=el, width=w, height=h, auto_fit=True, margin_frac=margin)
    sc.push_tf(ry=180.0, rz=-90.0)
    _draw_shadow(sc, z_plane=T + 0.4)
    return sc


# =============================================================================
# Los 18 pasos granulares de montaje + portada + vistas finales
# =============================================================================
def render_step_01():
    """Paso 1: Soldar zumbador pasivo BZ1 primero (bajo SH1)."""
    sc = _new_cara_a_scene(az=28.0, el=36.0)
    _draw_mounted_state(sc, upto_step=0, viewing_face="A")
    dz = 17.5
    bx, by = REDONDA_BZ1_CTR
    _guide(sc, bx - 1.95, by, T + 0.2, T + dz - 3.4, color="#56677D")
    _guide(sc, bx + 1.95, by, T + 0.2, T + dz - 5.2, color="#BE5A0A")
    _place_bz1(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((bx + 9.5, by, T + dz + 6.0), (bx + 9.5, by, T + 3.5), layer=110.0)
    sc.add_callout_badge((bx + 6.5, by + 5.5, T + dz + 9.0), "+ D6", PIN_SAT, layer=120.0, font_px=13)
    sc.render_png(os.path.join(OUT_DIR, "paso_01.png"))


def render_step_02():
    """Paso 2: Soldar únicamente las 3 resistencias 100 Ω (R1, R2, R3)."""
    sc = _new_cara_a_scene(az=-36.0, el=35.0)
    _draw_mounted_state(sc, upto_step=1, viewing_face="A")
    dz = 16.5
    for _, (x0, y0), (x1, y1) in REDONDA_RES:
        _guide(sc, x0, y0, T + 0.2, T + dz - 2.8, color="#734BA0")
        _guide(sc, x1, y1, T + 0.2, T + dz - 2.8, color="#734BA0")
    _place_resistors(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((-22.8, -10.8, T + dz + 6.5), (-22.8, -10.8, T + 3.0), layer=110.0)
    sc.add_callout_badge((-16.5, -10.8, T + dz + 11.0), "100 Ω (R1–R3)", PIN_SAT, layer=120.0, font_px=12)
    sc.render_png(os.path.join(OUT_DIR, "paso_02.png"))


def render_step_03():
    """Paso 3: Soldar únicamente el LED RGB 5 mm de 4 patillas (S12)."""
    sc = _new_cara_a_scene(az=-32.0, el=35.0)
    _draw_mounted_state(sc, upto_step=2, viewing_face="A", left_front=True)
    dz = 16.5
    for px, py in [REDONDA_RGB[0], REDONDA_RGB[-1]]:
        _guide(sc, px, py, T + 0.2, T + dz - 4.8, color="#734BA0")
    _place_led_rgb(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((-16.8, -20.5, T + dz + 6.0), (-16.8, -20.5, T + 3.0), layer=110.0)
    sc.add_callout_badge((-11.8, -19.7, T + dz + 10.5), "2: GND (larga)", PIN_MASA, layer=120.0, font_px=12)
    sc.render_png(os.path.join(OUT_DIR, "paso_03.png"))


def render_step_04():
    """Paso 4: Soldar únicamente el interruptor deslizante DPDT (SW1) en Cara A."""
    sc = _new_cara_a_scene(az=34.0, el=36.0)
    _draw_mounted_state(sc, upto_step=3, viewing_face="A")
    dz = 16.5
    swx, swy = REDONDA_SW1_CTR
    _guide(sc, swx, swy - 2.54, T + 0.2, T + dz - 3.4, color="#C81E1E")
    _guide(sc, swx, swy + 2.54, T + 0.2, T + dz - 3.4, color="#C81E1E")
    _place_sw1(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((swx + 6.5, swy, T + dz + 6.5), (swx + 6.5, swy, T + 2.5), layer=110.0)
    sc.add_callout_badge((swx, swy, T + dz + 10.5), "SW1", PIN_ALIM, layer=120.0, font_px=12)
    sc.render_png(os.path.join(OUT_DIR, "paso_04.png"))


def render_step_05():
    """Paso 5: Soldar únicamente la tira macho 2p de batería (J1) en Cara A."""
    sc = _new_cara_a_scene(az=36.0, el=36.0)
    _draw_mounted_state(sc, upto_step=4, viewing_face="A")
    dz = 16.5
    for px, py in REDONDA_J1:
        _guide(sc, px, py, T + 0.2, T + dz - 2.6, color="#C81E1E")
    _place_j1(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((REDONDA_J1[1][0] + 5.2, REDONDA_J1[1][1], T + dz + 6.5),
                      (REDONDA_J1[1][0] + 5.2, REDONDA_J1[1][1], T + 2.5), layer=110.0)
    sc.add_callout_badge((REDONDA_J1[1][0] + 2.0, REDONDA_J1[1][1] - 2.5, T + dz + 10.0),
                         "+BAT□", PIN_ALIM, layer=120.0, font_px=12)
    sc.render_png(os.path.join(OUT_DIR, "paso_05.png"))


def render_step_06():
    """Paso 6: Soldar los 2 zócalos hembra 12p laterales de SH1."""
    sc = _new_cara_a_scene(az=30.0, el=36.0)
    _draw_mounted_state(sc, upto_step=5, viewing_face="A")
    dz = 17.5
    for pt in [REDONDA_SH1_L[0], REDONDA_SH1_L[-1], REDONDA_SH1_R[0], REDONDA_SH1_R[-1]]:
        _guide(sc, pt[0], pt[1], T + 0.2, T + dz - 2.6, color="#2563EB")
    _place_sh1_12p(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((-11.8, -5.0, T + dz + 7.5), (-11.8, -5.0, T + 3.0), layer=110.0)
    sc.add_lego_arrow((+12.2, -5.0, T + dz + 7.5), (+12.2, -5.0, T + 3.0), layer=110.0)
    sc.render_png(os.path.join(OUT_DIR, "paso_06.png"))


def render_step_07():
    """Paso 7: Soldar zócalo hembra 6p (F1–F6) y zócalo hembra 2p (A4/A5 interior inferior)."""
    sc = _new_cara_a_scene(az=28.0, el=36.0)
    _draw_mounted_state(sc, upto_step=6, viewing_face="A")
    dz = 17.5
    for pt in [REDONDA_SH1_F[0], REDONDA_SH1_F[-1], REDONDA_SH1_I2C[0], REDONDA_SH1_I2C[1]]:
        _guide(sc, pt[0], pt[1], T + 0.2, T + dz - 2.6, color="#168C46")
    _place_sh1_f_i2c(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((+0.2, -26.5, T + dz + 7.5), (+0.2, -26.5, T + 3.0), layer=110.0)
    sc.add_callout_badge((-4.9, -9.8, T + dz + 11.5), "A4/A5 (inf.)", PIN_I2C, layer=120.0, font_px=12)
    sc.render_png(os.path.join(OUT_DIR, "paso_07.png"))


def render_step_08():
    """Paso 8: Soldar únicamente el zócalo hembra 6p de programación P1."""
    sc = _new_cara_a_scene(az=30.0, el=36.0)
    _draw_mounted_state(sc, upto_step=7, viewing_face="A")
    dz = 17.5
    for pt in [REDONDA_P1[0], REDONDA_P1[-1]]:
        _guide(sc, pt[0], pt[1], T + 0.2, T + dz - 2.6, color="#B4146E")
    _place_p1_socket(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((+0.25, -29.8, T + dz + 7.5), (+0.25, -29.8, T + 2.5), layer=110.0)
    sc.add_callout_badge((REDONDA_P1[-1][0] + 3.0, REDONDA_P1[-1][1] - 2.0, T + dz + 10.5),
                         "P1.1□ GND", PIN_AVISO, layer=120.0, font_px=12)
    sc.render_png(os.path.join(OUT_DIR, "paso_08.png"))


def render_step_09():
    """Paso 9: Soldar únicamente el zócalo hembra 6p del barómetro J_BMP280."""
    sc = _new_cara_a_scene(az=34.0, el=36.0)
    _draw_mounted_state(sc, upto_step=8, viewing_face="A")
    dz = 17.5
    for pt in [REDONDA_BMP[0], REDONDA_BMP[-1]]:
        _guide(sc, pt[0], pt[1], T + 0.2, T + dz - 2.6, color="#2563EB")
    _place_bmp_socket(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((+24.8, -3.5, T + dz + 7.5), (+24.8, -3.5, T + 2.5), layer=110.0)
    sc.add_callout_badge((REDONDA_BMP[-1][0] + 4.5, REDONDA_BMP[-1][1], T + dz + 10.5),
                         "1:VCC", PIN_ALIM, layer=120.0, font_px=12)
    sc.render_png(os.path.join(OUT_DIR, "paso_09.png"))


def render_step_10():
    """Paso 10 (SUB-MONTAJE): Soldar las 4 tiras de pines MACHO bajo el Arduino Pro Mini."""
    sc = Scene3D(azim_deg=34.0, elev_deg=28.0, width=1560, height=1040, auto_fit=True, margin_frac=0.08)
    z_pm = 17.5
    sc.set_layer_base(10.0)
    sc.push_tf(tx=-7.62, ty=0.0, tz=0.0, rz=-90.0)
    draw_tira_macho(sc, n_pins=12, pin_up=3.0, leg_down=5.6)
    sc.pop_tf()
    sc.push_tf(tx=+7.62, ty=0.0, tz=0.0, rz=-90.0)
    draw_tira_macho(sc, n_pins=12, pin_up=3.0, leg_down=5.6)
    sc.pop_tf()
    sc.push_tf(tx=0.0, ty=-15.24, tz=0.0)
    draw_tira_macho(sc, n_pins=6, pin_up=3.0, leg_down=5.6)
    sc.pop_tf()
    sc.push_tf(tx=-5.08, ty=-3.81, tz=0.0, rz=-90.0)
    draw_tira_macho(sc, n_pins=2, pin_colors=[PIN_I2C, PIN_I2C], pin_up=3.0, leg_down=5.6)
    sc.pop_tf()

    for px, py in [(-7.62, 13.97), (-7.62, -13.97), (+7.62, 13.97), (+7.62, -13.97),
                   (-6.35, -15.24), (+6.35, -15.24), (-5.08, -2.54), (-5.08, -5.08)]:
        _guide(sc, px, py, 5.6, z_pm - 0.2, color="#168C46", layer=40.0)

    sc.set_layer_base(50.0)
    sc.push_tf(tz=z_pm)
    draw_pro_mini(sc, show_male_pins=False)
    sc.pop_tf()

    sc.add_lego_arrow((-12.5, 0.0, z_pm + 1.0), (-12.5, 0.0, 4.0), layer=95.0)
    sc.add_lego_arrow((+12.5, 0.0, z_pm + 1.0), (+12.5, 0.0, 4.0), layer=95.0)
    sc.add_callout_badge((-5.08, -3.81, 0.0), "A4/A5", PIN_I2C, layer=110.0, font_px=13, dx_px=-46, dy_px=10)
    sc.render_png(os.path.join(OUT_DIR, "paso_10.png"))


def render_step_11():
    """Paso 11: Encajar Arduino Pro Mini (con sus pines macho) en SH1."""
    sc = _new_cara_a_scene(az=30.0, el=34.0)
    _draw_mounted_state(sc, upto_step=9, viewing_face="A")
    dz = 16.5
    z_soc_top = T + H_SOC
    for pt in [REDONDA_SH1_L[0], REDONDA_SH1_L[-1], REDONDA_SH1_R[0], REDONDA_SH1_R[-1], REDONDA_SH1_I2C[1]]:
        _guide(sc, pt[0], pt[1], z_soc_top + 0.3, z_soc_top + dz - 2.0, color="#1B8A4B")
    _place_promini(sc, dz=dz, layer_base=70.0, show_pins=True)
    sc.add_lego_arrow((-12.8, -5.5, z_soc_top + dz + 4.0), (-12.8, -5.5, z_soc_top + 1.5), color="#1B8A4B", layer=110.0)
    sc.add_lego_arrow((+12.8, -5.5, z_soc_top + dz + 4.0), (+12.8, -5.5, z_soc_top + 1.5), color="#1B8A4B", layer=110.0)
    sc.add_callout_badge((+0.2, +5.0, z_soc_top + dz + 6.5), "RST ↑", PIN_RADIO, layer=120.0, font_px=13)
    sc.render_png(os.path.join(OUT_DIR, "paso_11.png"))


def render_step_12():
    """Paso 12 (SUB-MONTAJE): Soldar tira macho 6p bajo el barómetro GY-BMP280."""
    sc = Scene3D(azim_deg=-34.0, elev_deg=28.0, width=1560, height=1040, auto_fit=True, margin_frac=0.10)
    z_bmp = 14.0
    # Tira macho 6p abajo en x=-4.2 (VCC arriba en +6.35 -> PIN_ALIM rojo)
    sc.set_layer_base(10.0)
    sc.push_tf(tx=-4.2, ty=0.0, tz=0.0, rz=-90.0)
    draw_tira_macho(sc, n_pins=6, pin_colors=[PIN_ALIM] + [COL_GOLD] * 5, pin_up=2.8, leg_down=5.6)
    sc.pop_tf()
    for py in (+6.35, -6.35):
        _guide(sc, -4.2, py, 5.4, z_bmp - 0.2, color="#168C46", layer=40.0)
    sc.set_layer_base(50.0)
    sc.push_tf(tz=z_bmp)
    draw_bmp280(sc, show_male_pins=False)
    sc.pop_tf()
    sc.add_lego_arrow((-8.8, 0.0, z_bmp + 0.5), (-8.8, 0.0, 3.0), layer=95.0)
    sc.add_callout_badge((-4.2, +6.35, z_bmp + 3.2), "1:VCC", PIN_ALIM, layer=110.0, font_px=13)
    sc.render_png(os.path.join(OUT_DIR, "paso_12.png"))


def render_step_13():
    """Paso 13: Encajar GY-BMP280 (con pines macho) en J_BMP280 (1:VCC abajo)."""
    sc = _new_cara_a_scene(az=32.0, el=35.0)
    _draw_mounted_state(sc, upto_step=11, viewing_face="A")
    z_soc_top = T + H_SOC
    dz = 16.5
    for pt in [REDONDA_BMP[0], REDONDA_BMP[-1]]:
        _guide(sc, pt[0], pt[1], z_soc_top + 0.2, z_soc_top + dz - 2.0, color="#1B8A4B")
    _place_bmp280(sc, dz=dz, layer_base=70.0, show_pins=True)
    sc.add_lego_arrow((+25.5, -3.55, z_soc_top + dz + 4.0), (+25.5, -3.55, z_soc_top + 1.5),
                      color="#1B8A4B", layer=110.0)
    sc.add_callout_badge((+21.5, -10.5, z_soc_top + dz + 5.5), "1:VCC ↓", PIN_ALIM, layer=120.0, font_px=13)
    sc.render_png(os.path.join(OUT_DIR, "paso_13.png"))


def render_step_14():
    """Paso 14: Puentear AMS1117 (3,3 V) y soldar lector microSD HW-125 vertical en Cara A."""
    sc = _new_cara_a_scene(az=-42.0, el=32.0)
    _draw_mounted_state(sc, upto_step=13, viewing_face="A", left_front=True)
    dz = 18.0
    for pt in [REDONDA_SD[0], REDONDA_SD[-1]]:
        _guide(sc, pt[0], pt[1], T + 0.2, T + dz - 1.5, color="#BE5A0A")
    _place_hw125(sc, dz=dz, layer_base=70.0)
    sc.add_lego_arrow((-26.8, +1.0, T + dz + 10.0), (-26.8, +1.0, T + 3.0), layer=110.0)
    sc.add_callout_badge((-19.5, +8.5, T + dz + 24.0), "Puente 3,3 V", PIN_SAT, layer=120.0, font_px=12)
    sc.add_callout_badge((-22.0, +7.8, T + 3.5), "1:GND□", PIN_MASA, layer=120.0, font_px=11, dx_px=-42)
    sc.render_png(os.path.join(OUT_DIR, "paso_14.png"))


def render_step_15():
    """Paso 15 (VOLTEO 180° A CARA B): Soldar radio SMD RFM69HW en U1."""
    sc = _new_cara_b_scene(az=-32.0, el=36.0)
    _draw_mounted_state(sc, upto_step=14, viewing_face="B")
    dz_b = 17.0
    ux, uy = REDONDA_U1_CTR
    for dx, dy in [(+7.6, -7.0), (+7.6, +7.0), (-7.6, -7.0), (-7.6, +7.0)]:
        _guide(sc, ux + dx, uy + dy, -0.2, -dz_b + 0.2, color="#2563EB")
    _place_rfm69_cara_b(sc, dz_b=dz_b, layer_base=70.0)
    sc.add_lego_arrow((ux, uy + 11.5, -dz_b - 2.0), (ux, uy + 11.5, -2.5), layer=110.0)
    sc.add_callout_badge((ux + 7.6, uy - 7.0, -dz_b - 3.5), "a1 3,3V", PIN_ALIM, layer=120.0, font_px=12)
    sc.add_callout_badge((ux - 7.6, uy - 5.0, -dz_b - 3.5), "b2 ANT", PIN_ANT, layer=120.0, font_px=12)
    sc.pop_tf()
    sc.render_png(os.path.join(OUT_DIR, "paso_15.png"))


def render_step_16():
    """Paso 16 (CARA B): Soldar tira macho 8p + IMU GY-521 (MPU-6050) boca abajo."""
    sc = _new_cara_b_scene(az=-32.0, el=36.0)
    _draw_mounted_state(sc, upto_step=15, viewing_face="B")
    dz_pins = 8.5
    dz_mpu  = 21.0
    for pt in [REDONDA_MPU[0], REDONDA_MPU[-1]]:
        _guide(sc, pt[0], pt[1], -0.2, -(H_SPC + 1.4 + dz_mpu) + 0.3, color="#168C46")
    _place_mpu_pins_cara_b(sc, dz_b=dz_pins, layer_base=68.0)
    _place_mpu_cara_b(sc, dz_b=dz_mpu, layer_base=84.0, show_pins=False)
    sc.add_lego_arrow((+29.5, -1.3, -(H_SPC + 1.4 + dz_mpu) - 2.0), (+29.5, -1.3, -dz_pins - 4.0),
                      color="#E06D10", layer=110.0)
    sc.add_lego_arrow((+29.5, -1.3, -dz_pins - 0.5), (+29.5, -1.3, -2.0),
                      color="#E1262D", layer=110.0)
    sc.add_callout_badge((REDONDA_MPU[-1][0] - 2.0, REDONDA_MPU[-1][1] - 3.0, -(H_SPC + 1.4 + dz_mpu) - 3.5),
                         "1:VCC", PIN_ALIM, layer=120.0, font_px=12)
    sc.add_callout_badge((REDONDA_MPU[0][0] - 2.0, REDONDA_MPU[0][1] + 2.5, -(H_SPC + 1.4 + dz_mpu) - 3.5),
                         "8:INT", PIN_I2C, layer=120.0, font_px=12)
    sc.pop_tf()
    sc.render_png(os.path.join(OUT_DIR, "paso_16.png"))


def render_step_17():
    """Paso 17 (VUELTA 180° A CARA A): Soldar únicamente cable antena 17,5 cm en pad central ANT1."""
    sc = _new_cara_a_scene(az=-128.0, el=33.0)
    _draw_mounted_state(sc, upto_step=16, viewing_face="A", rear_p1=True)
    dz = 15.0
    ax, ay = REDONDA_ANT1
    _guide(sc, ax, ay, T + 0.2, T + dz, color="#A06E00")
    _place_antena(sc, dz=dz, layer_base=70.0, length_mm=38.0, tilt_y=-14.0)
    sc.add_lego_arrow((ax - 5.5, ay + 4.0, T + dz + 18.0), (ax - 5.5, ay + 4.0, T + 3.0), layer=110.0)
    sc.add_callout_badge((ax - 4.0, ay + 6.0, T + dz + 32.0), "17,5 cm", PIN_ANT, layer=120.0, font_px=13)
    sc.render_png(os.path.join(OUT_DIR, "paso_17.png"))


def render_step_18():
    """Paso 18 (PROGRAMACIÓN): Encajar elevador hembra 6p + FT232RL (3,3 V, DTR fuera)."""
    sc = _new_cara_a_scene(az=154.0, el=30.0)
    _draw_mounted_state(sc, upto_step=17, viewing_face="A", rear_p1=True)
    z_soc_top = T + H_SOC
    dz_elev = 8.0
    dz_ft   = 18.5
    for pt in [REDONDA_P1[0], REDONDA_P1[4]]:
        _guide(sc, pt[0], pt[1], z_soc_top + 0.2, z_soc_top + H_SOC + dz_ft - 0.5, color="#1B8A4B")
    _place_p1_elevador(sc, dz=dz_elev, layer_base=68.0)
    _place_ft232(sc, dz=dz_ft, layer_base=84.0)
    sc.add_lego_arrow((-11.5, -25.8, z_soc_top + H_SOC + dz_ft + 10.0), (-11.5, -25.8, z_soc_top + 3.0),
                      color="#1B8A4B", layer=110.0)
    sc.add_callout_badge((+10.5, -25.8, z_soc_top + dz_elev + 6.0), "DTR ✗", PIN_AVISO, layer=120.0, font_px=12, dx_px=-42)
    sc.add_callout_badge((-10.5, -28.0, z_soc_top + H_SOC + dz_ft + 12.0), "3,3 V", PIN_ALIM, layer=120.0, font_px=12, dx_px=34)
    sc.render_png(os.path.join(OUT_DIR, "paso_18.png"))


def render_hero_completo():
    """Portada: satélite 100 % montado con TODAS las piezas visibles (incl. LED RGB, R1–R3, ANT1 17,5 cm, HW-125, Pro Mini, BMP280, SW1, J1)."""
    sc = _new_cara_a_scene(az=-40.0, el=33.0, w=1760, h=1180, margin=0.05)
    _draw_mounted_state(sc, upto_step=17, viewing_face="A", left_front=True)
    sc.render_png(os.path.join(OUT_DIR, "hero_completo.png"))


def render_final_cara_a():
    """Vista final Cara A (az=-40°: LED RGB, R1–R3, ANT1 17,5 cm, HW-125, Pro Mini, BMP280, SW1, J1 todos visibles)."""
    sc = _new_cara_a_scene(az=-40.0, el=34.0, w=1320, h=960, margin=0.06)
    _draw_mounted_state(sc, upto_step=17, viewing_face="A", left_front=True)
    sc.render_png(os.path.join(OUT_DIR, "final_cara_a.png"))


def render_final_cara_b():
    """Vista final Cara B (RFM69HW + GY-521 MPU-6050, idéntico a fotos/satelite_montado_cara_b.jpg)."""
    sc = _new_cara_b_scene(az=-32.0, el=36.0, w=1320, h=960, margin=0.06)
    _draw_mounted_state(sc, upto_step=17, viewing_face="B")
    sc.pop_tf()
    sc.render_png(os.path.join(OUT_DIR, "final_cara_b.png"))


# =============================================================================
# Iconos individuales de piezas (modelos exactos de piezas_3d/)
# =============================================================================
def _render_icon(name, fn, az=-34.0, el=34.0):
    sc = Scene3D(azim_deg=az, elev_deg=el, width=420, height=320, auto_fit=True, margin_frac=0.09)
    fn(sc)
    sc.render_png(os.path.join(OUT_DIR, f"icon_{name}.png"))


def _icon_specs():
    return [
        ("pcb_redonda",   lambda sc: draw_placa_redonda(sc),                                           30.0, 40.0),
        ("buzzer",        lambda sc: draw_zumbador(sc, show_legs=True, leg_plus=7.0, leg_minus=4.0),  -34.0, 28.0),
        ("res_100",       lambda sc: draw_resistor_axial(sc, ["brown", "black", "brown", "gold"],
                                                         vertical=True, leg_span=3.6, leg_down=3.5),  -34.0, 28.0),
        ("led_rgb",       lambda sc: draw_led_rgb_5mm(sc, show_legs=True, leg_len=9.5),               -34.0, 24.0),
        ("sw1",           lambda sc: draw_interruptor_dpdt(sc, show_legs=True),                       -36.0, 30.0),
        ("macho_2p",      lambda sc: draw_tira_macho(sc, n_pins=2, pin_colors=[PIN_ALIM, PIN_MASA]),  -34.0, 30.0),
        ("macho_2p_i2c",  lambda sc: draw_tira_macho(sc, n_pins=2, pin_colors=[PIN_I2C, PIN_I2C]),    -34.0, 30.0),
        ("macho_6p",      lambda sc: draw_tira_macho(sc, n_pins=6),                                   -34.0, 32.0),
        ("macho_8p",      lambda sc: draw_tira_macho(sc, n_pins=8),                                   -34.0, 32.0),
        ("macho_12p",     lambda sc: draw_tira_macho(sc, n_pins=12),                                  -34.0, 34.0),
        ("hembra_2p",     lambda sc: draw_zocalo_hembra(sc, n_pins=2, pin_highlights={0: PIN_I2C, 1: PIN_I2C}), -34.0, 30.0),
        ("hembra_6p",     lambda sc: draw_zocalo_hembra(sc, n_pins=6),                                -34.0, 34.0),
        ("hembra_12p",    lambda sc: draw_zocalo_hembra(sc, n_pins=12),                               -34.0, 36.0),
        ("promini",       lambda sc: draw_pro_mini(sc, show_male_pins=False),                         -34.0, 36.0),
        ("promini_pines", lambda sc: draw_pro_mini(sc, show_male_pins=True, pin_side=-1),             -34.0, 30.0),
        ("bmp280",        lambda sc: draw_bmp280(sc, show_male_pins=False),                           -34.0, 36.0),
        ("bmp280_pines",  lambda sc: draw_bmp280(sc, show_male_pins=True, pin_side=-1),               -34.0, 30.0),
        ("hw125",         lambda sc: draw_hw125_sd(sc, bridge_3v3=True, right_angle=True),            -34.0, 36.0),
        ("rfm69",         lambda sc: draw_rfm69hw(sc),                                                -34.0, 38.0),
        ("mpu6050",       lambda sc: draw_mpu6050(sc, show_male_pins=False),                          -34.0, 36.0),
        ("antena_175",    lambda sc: draw_antena_hilo(sc, length_mm=28.0, bent_foot=True),            -34.0, 22.0),
        ("ft232",         lambda sc: draw_ft232rl(sc, jumper_3v3=True),                               -34.0, 36.0),
    ]


# =============================================================================
# Metadatos de los 18 pasos + generación de montaje.tex ultraminimalista
# =============================================================================
STEPS_META = [
    (1,  "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_01.png", [
        ("pcb_redonda",  "1×", "Placa redonda"),
        ("buzzer",       "1×", "Zumbador"),
    ]),
    (2,  "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_02.png", [
        ("res_100",      "3×", "R 100 Ω"),
    ]),
    (3,  "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_03.png", [
        ("led_rgb",      "1×", "LED RGB 4p"),
    ]),
    (4,  "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_04.png", [
        ("sw1",          "1×", "Interruptor"),
    ]),
    (5,  "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_05.png", [
        ("macho_2p",     "1×", "Macho 2p"),
    ]),
    (6,  "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_06.png", [
        ("hembra_12p",   "2×", "Hembra 12p"),
    ]),
    (7,  "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_07.png", [
        ("hembra_6p",    "1×", "Hembra 6p"),
        ("hembra_2p",    "1×", "Hembra 2p"),
    ]),
    (8,  "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_08.png", [
        ("hembra_6p",    "1×", "Hembra 6p"),
    ]),
    (9,  "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_09.png", [
        ("hembra_6p",    "1×", "Hembra 6p"),
    ]),
    (10, "SUB-MONTAJE", "PinExp",   "SOLDAR",     "LegoOrange", None,     "paso_10.png", [
        ("promini",      "1×", "Pro Mini"),
        ("macho_12p",    "2×", "Macho 12p"),
        ("macho_6p",     "1×", "Macho 6p"),
        ("macho_2p_i2c", "1×", "Macho 2p"),
    ]),
    (11, "CARA A",      "LegoBlue", "ENCAJAR",    "LegoGreen",  None,     "paso_11.png", [
        ("promini_pines","1×", "Pro Mini"),
    ]),
    (12, "SUB-MONTAJE", "PinExp",   "SOLDAR",     "LegoOrange", None,     "paso_12.png", [
        ("bmp280",       "1×", "GY-BMP280"),
        ("macho_6p",     "1×", "Macho 6p"),
    ]),
    (13, "CARA A",      "LegoBlue", "ENCAJAR",    "LegoGreen",  None,     "paso_13.png", [
        ("bmp280_pines", "1×", "GY-BMP280"),
    ]),
    (14, "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", None,     "paso_14.png", [
        ("hw125",        "1×", "HW-125 SD"),
    ]),
    (15, "CARA B",      "PinSpi",   "SOLDAR SMD", "LegoOrange", "CARA B", "paso_15.png", [
        ("rfm69",        "1×", "RFM69HW"),
    ]),
    (16, "CARA B",      "PinSpi",   "SOLDAR",     "LegoOrange", None,     "paso_16.png", [
        ("mpu6050",      "1×", "GY-521 MPU"),
        ("macho_8p",     "1×", "Macho 8p"),
    ]),
    (17, "CARA A",      "LegoBlue", "SOLDAR",     "LegoOrange", "CARA A", "paso_17.png", [
        ("antena_175",   "1×", "Cable 17,5 cm"),
    ]),
    (18, "CARA A",      "LegoBlue", "ENCAJAR",    "LegoGreen",  None,     "paso_18.png", [
        ("hembra_6p",    "1×", "Hembra 6p"),
        ("ft232",        "1×", "FT232RL 3,3V"),
    ]),
]


def _format_parts_grid(parts):
    cells = [f"\\legopart{{icon_{ic}.png}}{{{qty}}}{{{lbl}}}" for ic, qty, lbl in parts]
    if len(cells) <= 2:
        return "\\hspace{4pt}".join(cells)
    return "\\hspace{4pt}".join(cells[:2]) + "\\\\[6pt]" + "\\hspace{4pt}".join(cells[2:])


def generate_tex():
    total = len(STEPS_META)
    pages = []
    for num, cara, cara_col, accion, acc_col, flip, img, parts in STEPS_META:
        parts_tex = _format_parts_grid(parts)
        p = f"\\legostep{{{num}}}{{{cara}}}{{{cara_col}}}{{{accion}}}{{{acc_col}}}{{{parts_tex}}}{{{img}}}\n"
        if flip:
            p += f"\\drawflipbadge{{{flip}}}\n"
        pages.append(p)

    tex = rf"""\documentclass[10pt,a4paper,landscape]{{article}}

\usepackage[utf8]{{inputenc}}
\usepackage[T1]{{fontenc}}
\usepackage[spanish,es-tabla]{{babel}}
\usepackage[a4paper,landscape,margin=0cm]{{geometry}}
\usepackage{{helvet}}
\renewcommand{{\familydefault}}{{\sfdefault}}
\usepackage{{graphicx}}
\usepackage{{xcolor}}
\usepackage{{tikz}}
\usetikzlibrary{{calc,arrows.meta}}
\usepackage[most]{{tcolorbox}}

\DeclareUnicodeCharacter{{2212}}{{\ensuremath{{-}}}}
\DeclareUnicodeCharacter{{25A1}}{{\ensuremath{{\square}}}}
\DeclareUnicodeCharacter{{2192}}{{\ensuremath{{\rightarrow}}}}
\DeclareUnicodeCharacter{{00D7}}{{\ensuremath{{\times}}}}
\DeclareUnicodeCharacter{{00F8}}{{\o}}
\DeclareUnicodeCharacter{{00D8}}{{\O}}
\DeclareUnicodeCharacter{{03A9}}{{\ensuremath{{\Omega}}}}
\DeclareUnicodeCharacter{{2717}}{{\ensuremath{{\times}}}}

\pagestyle{{empty}}
\setlength{{\parindent}}{{0pt}}

% === Paleta LEGO minimalista ===
\definecolor{{LegoBg}}{{HTML}}{{EDF5FC}}
\definecolor{{LegoPanel}}{{HTML}}{{DCECFB}}
\definecolor{{LegoBlue}}{{HTML}}{{006CB7}}
\definecolor{{LegoNavy}}{{HTML}}{{102A4C}}
\definecolor{{LegoRed}}{{HTML}}{{D11013}}
\definecolor{{LegoYellow}}{{HTML}}{{FFCF00}}
\definecolor{{LegoGreen}}{{HTML}}{{1B8A4B}}
\definecolor{{LegoOrange}}{{HTML}}{{E06D10}}
\definecolor{{LegoInk}}{{HTML}}{{1A2433}}
\definecolor{{LegoMuted}}{{HTML}}{{6B7C93}}
\definecolor{{PinSpi}}{{HTML}}{{0D7878}}
\definecolor{{PinExp}}{{HTML}}{{734BA0}}

% === Icono individual de pieza ===
\newcommand{{\legopart}}[3]{{%
  \begin{{minipage}}[t]{{2.55cm}}\centering
    \includegraphics[width=2.35cm,height=1.65cm,keepaspectratio]{{renders/montaje/#1}}\\[1pt]
    {{\fontsize{{11pt}}{{11.5pt}}\selectfont\bfseries\color{{LegoNavy}}#2}}\\[-1pt]
    {{\fontsize{{7.4pt}}{{8.2pt}}\selectfont\color{{LegoInk}}#3}}
  \end{{minipage}}%
}}

% === Indicador minimalista de progreso (18 puntos) ===
\newcommand{{\legodots}}[1]{{%
  \begin{{tikzpicture}}[baseline=-2pt]
    \foreach \k in {{1,...,{total}}}{{%
      \ifnum\k=#1
        \fill[LegoRed] (\k*0.29, 0) circle (0.105cm);
      \else
        \ifnum\k<#1
          \fill[LegoBlue] (\k*0.29, 0) circle (0.075cm);
        \else
          \fill[LegoBlue!28] (\k*0.29, 0) circle (0.070cm);
        \fi
      \fi
    }}
  \end{{tikzpicture}}%
}}

% === Insignia circular "Voltear 180°" ===
\newcommand{{\drawflipbadge}}[1]{{%
  \begin{{tikzpicture}}[remember picture, overlay]
    \coordinate (fb) at ($(current page.north east)+(-2.2cm, -3.1cm)$);
    \fill[LegoYellow, draw=LegoNavy, line width=1.6pt] (fb) circle (1.08cm);
    \draw[LegoNavy, line width=2.1pt, -{{Stealth[length=5.5pt]}}]
      ($(fb)+(140:0.78cm)$) arc (140:-140:0.78cm);
    \node[anchor=center, font=\sffamily\bfseries\fontsize{{8pt}}{{9.2pt}}\selectfont, text=LegoNavy, align=center]
      at (fb) {{180°\\#1}};
  \end{{tikzpicture}}%
}}

% === Página de paso ultraminimalista: SOLO piezas + animación 3D ===
\newcommand{{\legostep}}[7]{{%
\newpage
\begin{{tikzpicture}}[remember picture, overlay]
  \fill[LegoBg] (current page.south west) rectangle (current page.north east);
  \fill[white, rounded corners=14pt, draw=LegoBlue!22, line width=1.1pt]
    ($(current page.south west)+(0.65cm, 0.65cm)$) rectangle ($(current page.north east)+(-0.65cm, -0.65cm)$);

  % Animación 3D protagonista
  \node[anchor=center] at ($(current page.center)+(2.85cm, -0.15cm)$) {{%
    \includegraphics[width=21.8cm, height=18.2cm, keepaspectratio]{{renders/montaje/#7}}%
  }};

  % Caja de piezas (arriba-izquierda)
  \node[anchor=north west] (partsbox) at ($(current page.north west)+(1.15cm, -1.10cm)$) {{%
    \begin{{tcolorbox}}[enhanced, width=6.15cm, colback=LegoPanel, colframe=LegoBlue, boxrule=1.6pt,
      arc=9pt, left=5pt, right=5pt, top=8pt, bottom=8pt]
      \centering #6
    \end{{tcolorbox}}%
  }};

  % Número de paso gigante
  \node[anchor=north west, font=\sffamily\bfseries\fontsize{{60pt}}{{60pt}}\selectfont, text=LegoNavy]
    at ($(partsbox.south west)+(0.15cm, -0.30cm)$) {{#1}};

  % Pastillas discretas arriba-derecha (Cara + Acción)
  \node[anchor=north east] (facepill) at ($(current page.north east)+(-1.15cm, -1.10cm)$) {{%
    \begin{{tcolorbox}}[hbox, colback=#3, colframe=#3, arc=5pt, left=7pt, right=7pt, top=3pt, bottom=3pt, boxsep=0pt]
      {{\sffamily\bfseries\fontsize{{8.5pt}}{{9pt}}\selectfont\color{{white}}#2}}
    \end{{tcolorbox}}%
  }};
  \node[anchor=east] at ($(facepill.west)+(-0.20cm, 0cm)$) {{%
    \begin{{tcolorbox}}[hbox, colback=#5, colframe=#5, arc=5pt, left=7pt, right=7pt, top=3pt, bottom=3pt, boxsep=0pt]
      {{\sffamily\bfseries\fontsize{{8.5pt}}{{9pt}}\selectfont\color{{white}}#4}}
    \end{{tcolorbox}}%
  }};

  % Progreso minimalista en esquina inferior izquierda
  \node[anchor=south west] at ($(current page.south west)+(1.15cm, 1.05cm)$) {{\legodots{{#1}}}};
\end{{tikzpicture}}%
\null
}}

\begin{{document}}

% ===========================================================================
% PORTADA ULTRAMINIMALISTA
% ===========================================================================
\begin{{tikzpicture}}[remember picture, overlay]
  \fill[LegoBg] (current page.south west) rectangle (current page.north east);
  \fill[white, rounded corners=16pt, draw=LegoBlue!22, line width=1.2pt]
    ($(current page.south west)+(0.8cm, 0.8cm)$) rectangle ($(current page.north east)+(-0.8cm, -0.8cm)$);

  % Gran render 3D del satélite 100 % montado (todas las piezas visibles incl. LED RGB, R1–R3, antena 17,5 cm)
  \node[anchor=center] at ($(current page.center)+(2.6cm, -0.1cm)$) {{%
    \includegraphics[width=21.2cm, height=17.4cm, keepaspectratio]{{renders/montaje/hero_completo.png}}%
  }};

  \node[anchor=north west] (logo) at ($(current page.north west)+(1.5cm, -1.55cm)$) {{%
    \begin{{tcolorbox}}[hbox, colback=LegoRed, colframe=LegoRed, arc=5pt, left=9pt, right=9pt, top=4pt, bottom=4pt, boxsep=0pt]
      {{\sffamily\bfseries\fontsize{{13pt}}{{13pt}}\selectfont\color{{white}}CANSAT}}
    \end{{tcolorbox}}%
  }};
  \node[anchor=north west, font=\sffamily\bfseries\fontsize{{28pt}}{{31pt}}\selectfont, text=LegoNavy, align=left]
    (ttl) at ($(logo.south west)+(0cm, -0.45cm)$) {{MONTAJE\\SATÉLITE}};
  \node[anchor=north west, font=\sffamily\fontsize{{10.5pt}}{{13pt}}\selectfont, text=LegoMuted, align=left]
    at ($(ttl.south west)+(0cm, -0.30cm)$) {{\texttt{{2250789A-Y8-201103}}\\3,3 V · 433 MHz · {total} pasos}};

  \node[anchor=south west, font=\sffamily\bfseries\fontsize{{9pt}}{{10pt}}\selectfont, text=LegoBlue]
    at ($(current page.south west)+(1.5cm, 1.35cm)$) {{ESERO ESPAÑA}};
\end{{tikzpicture}}
\null

% ===========================================================================
% LOS {total} PASOS DE MONTAJE
% ===========================================================================
{"".join(pages)}

% ===========================================================================
% PÁGINA FINAL: RESULTADO COMPLETO (CARA A + CARA B)
% ===========================================================================
\newpage
\begin{{tikzpicture}}[remember picture, overlay]
  \fill[LegoBg] (current page.south west) rectangle (current page.north east);
  \fill[white, rounded corners=14pt, draw=LegoBlue!22, line width=1.1pt]
    ($(current page.south west)+(0.65cm, 0.65cm)$) rectangle ($(current page.north east)+(-0.65cm, -0.65cm)$);

  \node[anchor=north] at ($(current page.north)+(-7.0cm, -1.25cm)$) {{%
    \begin{{tcolorbox}}[hbox, colback=LegoBlue, colframe=LegoBlue, arc=5pt, left=10pt, right=10pt, top=3.5pt, bottom=3.5pt, boxsep=0pt]
      {{\sffamily\bfseries\fontsize{{10pt}}{{10.5pt}}\selectfont\color{{white}}CARA A}}
    \end{{tcolorbox}}%
  }};
  \node[anchor=center] at ($(current page.center)+(-7.0cm, -0.55cm)$) {{%
    \includegraphics[width=13.2cm, height=15.4cm, keepaspectratio]{{renders/montaje/final_cara_a.png}}%
  }};

  \draw[LegoBlue!25, line width=1pt] ($(current page.north)+(0, -1.6cm)$) -- ($(current page.south)+(0, 1.6cm)$);

  \node[anchor=north] at ($(current page.north)+(+7.0cm, -1.25cm)$) {{%
    \begin{{tcolorbox}}[hbox, colback=PinSpi, colframe=PinSpi, arc=5pt, left=10pt, right=10pt, top=3.5pt, bottom=3.5pt, boxsep=0pt]
      {{\sffamily\bfseries\fontsize{{10pt}}{{10.5pt}}\selectfont\color{{white}}CARA B}}
    \end{{tcolorbox}}%
  }};
  \node[anchor=center] at ($(current page.center)+(+7.0cm, -0.55cm)$) {{%
    \includegraphics[width=13.2cm, height=15.4cm, keepaspectratio]{{renders/montaje/final_cara_b.png}}%
  }};
\end{{tikzpicture}}
\null

\end{{document}}
"""
    tex_path = os.path.join(HERE, "montaje.tex")
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(tex)
    print(f"Generado {tex_path} ({total} pasos + portada + resultado final)")


def _run_job(job_id):
    step_fns = {
        "paso_01": render_step_01,
        "paso_02": render_step_02,
        "paso_03": render_step_03,
        "paso_04": render_step_04,
        "paso_05": render_step_05,
        "paso_06": render_step_06,
        "paso_07": render_step_07,
        "paso_08": render_step_08,
        "paso_09": render_step_09,
        "paso_10": render_step_10,
        "paso_11": render_step_11,
        "paso_12": render_step_12,
        "paso_13": render_step_13,
        "paso_14": render_step_14,
        "paso_15": render_step_15,
        "paso_16": render_step_16,
        "paso_17": render_step_17,
        "paso_18": render_step_18,
        "hero":    render_hero_completo,
        "final_a": render_final_cara_a,
        "final_b": render_final_cara_b,
    }
    if job_id in step_fns:
        step_fns[job_id]()
        return job_id
    icons = {name: (fn, az, el) for name, fn, az, el in _icon_specs()}
    if job_id.startswith("icon:"):
        name = job_id[5:]
        fn, az, el = icons[name]
        _render_icon(name, fn, az=az, el=el)
        return job_id
    raise ValueError(job_id)


def main():
    jobs = [f"paso_{i:02d}" for i in range(1, 19)] + ["hero", "final_a", "final_b"] + [
        f"icon:{name}" for name, _, _, _ in _icon_specs()
    ]
    with ProcessPoolExecutor() as ex:
        for done in ex.map(_run_job, jobs):
            print(f"  ok: {done}")
    generate_tex()


if __name__ == "__main__":
    main()
