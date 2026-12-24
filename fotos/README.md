<div align="justify">

# Fotografías reales del kit (`fotos/`)

Única carpeta del repositorio reservada a **fotografías tomadas con cámara** del kit CanSat ESERO España y del satélite montado. Todos los demás directorios, guías y README emplean modelos CAD 3D procedurales o esquemas vectoriales.

> **Privacidad:** todos los archivos de esta carpeta han sido procesados para eliminar completamente metadatos **EXIF/GPS** y orientarse físicamente mediante Pillow (`ImageOps.exif_transpose`).

## Inventario completo (33 fotografías: 32 `.jpg` + 1 `.png`)

### Satélite montado y soldaduras
- `satelite_montado_cara_a.jpg` — Satélite ensamblado en placa redonda (cara A: Pro Mini, FT232RL, BMP280, HW-125, SW1, antena).
- `satelite_montado_cara_b.jpg` — Satélite ensamblado en placa redonda (cara B: RFM69HW, GY-521 MPU-6050 y marca `GND` en `SD_ADAPTER1`).
- `fallos_soldadura_promini_macro.png` — Macro de las dos soldaduras frías detectadas y reparadas en el Pro Mini (`D12 MISO` y `A4 SDA`).

### PCBs del kit
- `pcbs_todas.jpg` — Conjunto de placas de circuito impreso del kit.
- `pcb_redonda_satelite_1.jpg`, `pcb_redonda_satelite_2.jpg`, `pcb_redonda_reverso.jpg` — Placa redonda virgen (`2250789A-Y8-201103`), caras A y B.
- `pcb_cuadrada_nodo.jpg`, `pcb_cuadrada_reverso.jpg`, `pcb_cuadrada_con_zocalos_y_ft232.jpg` — Placa cuadrada (`2250789A_Y6`), caras A/B y montaje con zócalos (FT232RL insertado por error en `SD_ADAPTER1`).
- `pcb_adaptador_radio_1.jpg`, `pcb_adaptador_radio_2.jpg` — Placas adaptadoras de radio SMD → 2,54 mm.
- `pcb_shield_uno_1.jpg`, `pcb_shield_uno_2.jpg` — *Shields* didácticos de Arduino UNO.

### Microcontroladores, USB y banco UNO
- `pro_mini_cara_componentes.jpg`, `pro_mini_2_en_bolsa.jpg`, `pro_mini_2_reverso.jpg` — Arduino Pro Mini 3,3 V / 8 MHz.
- `ft232rl_yp05.jpg`, `ft232rl_yp05_2.jpg`, `ft232rl_yp05_reverso.jpg` — Adaptadores USB-serie FT232RL (YP-05).
- `arduino_uno_clon.jpg`, `cable_usb_a_a.jpg` — Arduino UNO R3 (CH340) y cable USB incluido en la caja.

### Radio, periféricos, caja y pasivos
- `caja_kit_1.jpg`, `caja_kit_2.jpg`, `kit_completo_desplegado.jpg` — Presentación del kit y contenido desplegado.
- `rfm69hw_x3.jpg` — Módulos RFM69HW 433 MHz.
- `microsd_hw125_cara.jpg`, `microsd_hw125_pines.jpg` — Lectores microSD HW-125.
- `zumbador.jpg`, `interruptor_deslizante.jpg` — Zumbador pasivo 12 mm e interruptor DPDT.
- `leds_resistencias.jpg`, `pulsadores_potenciometro_led.jpg`, `pines_resistencias_jumpers_rfm69.jpg` — Pasivos, LEDs, pulsadores, potenciómetro, tiras y *jumpers*.

</div>
