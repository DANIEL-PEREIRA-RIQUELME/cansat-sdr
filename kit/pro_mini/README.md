<div align="justify">

# Arduino Pro Mini (3,3 V / 8 MHz)

Placa de microcontrolador compacta (33 × 18 mm) basada en el ATmega328P de Microchip, con un resonador de 8 MHz, un regulador lineal de 3,3 V (tipo MIC5205, 150 mA) y un LED en D13. Integra los tres buses de comunicación que usa el kit: SPI por hardware en D10–D13, I²C en A4/A5 y UART en D0/D1. No incorpora interfaz USB; la programación y la comunicación serie con el ordenador se realizan a través del adaptador FT232RL. El kit incluye dos unidades, ambas de la versión de 3,3 V / 8 MHz.

| Modelo 3D |
|:---:|
| ![Modelo 3D](../../guia/img_3d/kit/pro_mini/foto.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Microcontrolador | ATmega328P (AVR 8 bits) |
| Frecuencia de reloj | 8 MHz |
| Tensión de operación | 3,3 V |
| Memoria flash | 32 KB (30 KB útiles tras el bootloader) |
| SRAM | 2 KB |
| EEPROM | 1 KB |
| Alimentación por VCC | 3,3 V (sin regulador) |
| Alimentación por RAW | 3,6–16 V (a través del regulador) |
| Regulador (RAW → VCC) | 3,3 V, 150 mA máximo |
| Corriente máxima por pin | 40 mA (máximo absoluto) |
| Dimensiones de la placa | 33 × 18 mm |
| Conector de programación | GND · GND · VCC · RXI · TXO · DTR |
| Configuración en Arduino IDE | Arduino Pro or Pro Mini → ATmega328P (3.3V, 8 MHz) |
| Monitor serie | 38400 baudios |

## Patillaje

| Lado izquierdo (arriba → abajo) | Lado derecho (arriba → abajo) |
|---|---|
| D10, D11, D12, D13, A0, A1, A2, A3, VCC, RST, GND, RAW | D9, D8, D7, D6, D5, D4, D3, D2, GND, RST, RXI, TXO |

Pads interiores: A4, A5. Borde corto opuesto al conector de programación: A7, A6, GND.

| Bus / función | Pines |
|---|---|
| SPI (radio RFM69HW) | D13 SCK · D12 MISO · D11 MOSI · D10 NSS |
| I²C (BMP280, MPU-6050) | A4 SDA · A5 SCL |
| UART (FT232RL) | D0 RXI · D1 TXO |
| NSS radio | D10 |
| RESET radio | D3 (activo en alto; **D5 está unido a RST en ambas PCB: nunca poner a 0**) |
| CS microSD | D4 |
| Zumbador (BZ1) | D6 (+) |
| INT MPU-6050 | D2 |
| LED de placa | D13 (compartido con SCK del bus SPI) |
| Alimentación directa | VCC = raíl regulado · RAW = entrada al regulador |

## Uso en el kit

El Pro Mini n.º 1 se instala en el zócalo `SH1` de la **placa redonda** (satélite), alimentado a 3,3 V por `J1` → `SW1` → `F3` (puente interno de `VCC` hacia `SH1` izq. 9); el Pro Mini n.º 2 se instala en el zócalo `SH1` de la **placa cuadrada** (estación de tierra), con el FT232RL n.º 1 conectado en **`P1`** (debajo de `F1`–`F6`, dejando fuera la patilla 6 `DTR` porque `P1.1`/`F6` van a masa por diseño; no usar `ADAPTER1`, que es el conector SPI `SD_ADAPTER1`). En ambas placas el pin `RAW` no se conecta y `A4`/`A5` ocupan la pareja interior **inferior** (junto a `A2`/`A3`). Consulte el Apéndice A de la [guía](../../guia/guia_3D.pdf).

## Documentación

| Archivo | Contenido |
|---|---|
| [ATmega328P_Microchip_datasheet.pdf](ATmega328P_Microchip_datasheet.pdf) | Datasheet del microcontrolador ATmega328P |
| [Arduino_Pro_Mini_v14_schematic_SparkFun.pdf](Arduino_Pro_Mini_v14_schematic_SparkFun.pdf) | Esquema de referencia SparkFun Pro Mini v14 |
| [MIC5205_regulador_Microchip.pdf](MIC5205_regulador_Microchip.pdf) | Datasheet del regulador LDO MIC5205 (150 mA) |
| [Arduino_Pro_Mini_datasheet_components101.pdf](Arduino_Pro_Mini_datasheet_components101.pdf) | Ficha de Components101 |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen de cada archivo de documentación |

</div>
