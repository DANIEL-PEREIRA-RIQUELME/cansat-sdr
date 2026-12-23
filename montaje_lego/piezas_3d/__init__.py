"""Biblioteca reutilizable de modelos 3D CAD del kit CanSat ESERO España 2026/27."""
from .engine import Scene3D
from .placas import (
    draw_placa_redonda,
    draw_placa_cuadrada,
    draw_placa_adaptador_radio,
    draw_shield_uno,
    REDONDA_R, REDONDA_T, REDONDA_SH1_L, REDONDA_SH1_R, REDONDA_SH1_F,
    REDONDA_SH1_SUP, REDONDA_SH1_I2C, REDONDA_BZ1_CTR, REDONDA_P1,
    REDONDA_ANT1, REDONDA_SERIE1, REDONDA_BMP, REDONDA_MPU, REDONDA_SD,
    REDONDA_RGB, REDONDA_RES, REDONDA_SW1_CTR, REDONDA_J1, REDONDA_U1_CTR,
)
from .micros import (
    draw_pro_mini,
    draw_ft232rl,
    draw_arduino_uno,
    draw_cable_usb,
)
from .radio_sensores import (
    draw_rfm69hw,
    draw_bmp280,
    draw_mpu6050,
    draw_hw125_sd,
)
from .pasivos_electromec import (
    draw_zumbador,
    draw_interruptor_dpdt,
    draw_tira_macho,
    draw_zocalo_hembra,
    draw_pines_y_jumpers,
    draw_led_5mm,
    draw_led_rgb_5mm,
    draw_resistor_axial,
    draw_resistencias,
    draw_pulsador_6x6,
    draw_potenciometro_10k,
    draw_antena_hilo,
    draw_antena_y_borna,
)

__all__ = [
    "Scene3D",
    "draw_placa_redonda",
    "draw_placa_cuadrada",
    "draw_placa_adaptador_radio",
    "draw_shield_uno",
    "draw_pro_mini",
    "draw_ft232rl",
    "draw_arduino_uno",
    "draw_cable_usb",
    "draw_rfm69hw",
    "draw_bmp280",
    "draw_mpu6050",
    "draw_hw125_sd",
    "draw_zumbador",
    "draw_interruptor_dpdt",
    "draw_tira_macho",
    "draw_zocalo_hembra",
    "draw_pines_y_jumpers",
    "draw_led_5mm",
    "draw_led_rgb_5mm",
    "draw_resistor_axial",
    "draw_resistencias",
    "draw_pulsador_6x6",
    "draw_potenciometro_10k",
    "draw_antena_hilo",
    "draw_antena_y_borna",
]
