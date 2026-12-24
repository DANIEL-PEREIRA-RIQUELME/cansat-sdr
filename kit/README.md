<div align="justify">

# Kit CanSat de ESERO España: componentes y documentación

<p align="center">
  <img src="../guia/img_3d/kit/vision_general.png" alt="Contenido del kit CanSat en 3D" width="96%">
</p>

Inventario del kit CanSat que distribuye [ESERO España](https://esero.es/cansat/) para el Desafío CanSat 2026/27. Cada carpeta contiene la ficha técnica (`README.md`), los *datasheets* del fabricante (`FUENTES_datasheets.md`) y, cuando son necesarios para compilar el firmware de vuelo, las librerías Arduino (`bmp280/codigo/` y `microsd_hw125/codigo/SD-1.3.0/`).

> La descripción completa del kit, patillaje en 3D sin cruces, montaje y programas están en [**`guia/guia_3D.pdf`**](../guia/guia_3D.pdf). Las fotografías reales de cámara están únicamente en [`fotos/`](../fotos/README.md).

## Arquitectura (solo 3,3 V)

- **Satélite** (placa redonda `2250789A-Y8-201103`): Arduino Pro Mini, RFM69HW en `U1`, GY-BMP280, GY-521 (MPU-6050), lector microSD `HW-125`, zumbador pasivo `BZ1`, LED RGB `S12` e interruptor `SW1`.
- **Estación de tierra** (placa cuadrada `2250789A_Y6`): Arduino Pro Mini, RFM69HW en `U1` y FT232RL en `P1` hacia el PC.

| Bus | Pines del Pro Mini | Dispositivos |
|---|---|---|
| SPI | D13 SCK, D12 MISO, D11 MOSI | radio (CS D10, RESET D3), microSD (CS D4) |
| I2C | A4 SDA, A5 SCL (par interior inferior) | BMP280 (`0x76`), MPU-6050 (`0x68`) |
| UART | RXI, TXO (`P1.1/F6` = DTR a GND por diseño) | FT232RL en `P1`, **38 400 baudios** |
| GPIO | D6, D3, D2, A1–A3 | zumbador pasivo (`BZ1` en D6), RESET radio (D3), INT MPU-6050 (D2), LED RGB (`A3/A2/A1`); **`D5 ↔ RST` (no usar)** |

## Componentes

| Pieza | Cant. | Uso | Documentación principal |
|---|:-:|---|---|
| [Arduino Pro Mini 3,3 V / 8 MHz](pro_mini/) | 2 | microcontrolador del satélite y estación | [ATmega328P](pro_mini/ATmega328P_Microchip_datasheet.pdf) · [SparkFun v14](pro_mini/Arduino_Pro_Mini_v14_schematic_SparkFun.pdf) · [MIC5205](pro_mini/MIC5205_regulador_Microchip.pdf) |
| [FT232RL (YP-05)](ft232rl/) | 2 | USB-serie 3,3 V | [FT232R](ft232rl/FT232R_FTDI_datasheet.pdf) |
| [RFM69HW 433 MHz](rfm69hw/) | 8 | transceptor FSK/GFSK | [RFM69HW](rfm69hw/RFM69HW_HopeRF_datasheet.pdf) · [SX1231H](rfm69hw/SX1231H_Semtech_datasheet.pdf) · [**guía de la radio**](rfm69hw/guia_radio/guia_radio.pdf) |
| [Placa redonda](placa_redonda/) | 2 | base del satélite | [`guia_3D.pdf`](../guia/guia_3D.pdf), Apéndice A |
| [Placa cuadrada](placa_cuadrada/) | 2 | base de la estación | [`guia_3D.pdf`](../guia/guia_3D.pdf), Apéndice A |
| [GY-BMP280](bmp280/) | 1 | presión y temperatura | [BMP280](bmp280/BMP280_datasheet_BST-BMP280-DS001.pdf) · [módulo](bmp280/GY-BMP280_modulo_Handsontec.pdf) |
| [GY-521 (MPU-6050)](mpu6050/) | 1 | aceleración y velocidad angular | [especificación](mpu6050/MPU-6000_MPU-6050_Product_Specification.pdf) · [registros](mpu6050/MPU-6000_MPU-6050_Register_Map.pdf) |
| [Lector microSD HW-125](microsd_hw125/) | 3 | registro a bordo (puente AMS1117) | [AMS1117](microsd_hw125/AMS1117_datasheet.pdf) · [SN74LVC125A](microsd_hw125/SN74LVC125A_TI_datasheet.pdf) · [SD Spec (web)](https://www.sdcard.org/downloads/pls/) |
| [Zumbador pasivo 12 mm](zumbador/) | 1 | baliza acústica pasiva (`D6`, `tone`) | [ref. CEM-1203(42)](zumbador/Zumbador_12mm_pasivo_ref.pdf) |
| [Interruptor DPDT](interruptor/) | 1 | interruptor general (`S9 · SW1`) | [referencia](interruptor/Interruptor_deslizante_DPDT_ref.pdf) |
| [Tiras de pines y jumpers](pines_y_jumpers/) | — | zócalos y conectores (varias tiras + 2 *jumpers*) | [macho](pines_y_jumpers/Tira_pines_macho_2.54_ref.pdf) · [hembra](pines_y_jumpers/Tira_pines_hembra_2.54_ref.pdf) |
| [Arduino UNO R3 (CH340)](arduino_uno/) | 1 | banco de prácticas (fuera del satélite) | [UNO R3](arduino_uno/Arduino_UNO_R3_A000066_datasheet.pdf) · [CH340](arduino_uno/CH340_WCH_datasheet.pdf) |
| [Cable USB A–B](cable_usb/) · [Shield UNO](shield_uno/) · [Adaptador radio](placa_adaptador_radio/) | 1 · 2 · — | banco de prácticas | fichas en cada carpeta |
| [LED 5 mm + RGB `S12`](led/) · [Resistencias](resistencias/) · [Pulsador](pulsador/) · [Potenciómetro](potenciometro/) | — · 8 · 2 · 1 | `100 Ω` (×3) + RGB `S12` en satélite; `220 Ω`, `4,7 kΩ` y resto en banco UNO | referencias comerciales en cada carpeta |
| Antena `17,5 cm` + tira `J1` *(pieza 20 del catálogo 3D)* | — | monopolo λ/4 (no incluido en caja) y borna de batería | [`catalogo_piezas_3d.pdf`](../montaje_lego/catalogo_piezas_3d.pdf) |

## Regeneración de figuras 3D

Las figuras 3D del kit y las láminas de placas sin cruces se regeneran con:

```bash
make figuras-3d
```

</div>
