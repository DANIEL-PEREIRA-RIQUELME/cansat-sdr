<div align="justify">

# Radio HopeRF RFM69HW

Transceptor de radiofrecuencia en la banda de 433 MHz construido sobre el chip RF69 (HopeRF), equivalente al Semtech SX1231H. Un sintetizador PLL genera la portadora a partir de un cristal de 32 MHz con pasos de aproximadamente 61 Hz; el modulador desplaza la portadora ±F_dev según el bit (FSK o GFSK). El gestor de paquetes por hardware añade preámbulo, palabra de sincronismo, longitud y CRC, y en recepción realiza el proceso inverso y mide la potencia recibida (RSSI). La comunicación con el microcontrolador se realiza por bus SPI a 3,3 V; el microcontrolador escribe la configuración en los registros internos, carga los datos en una FIFO de 66 bytes y el módulo transmite o recibe el paquete de forma autónoma. La etapa de salida PA_BOOST entrega hasta +20 dBm a una carga de 50 Ω.

| Cara de componentes | Patillaje (datasheet) | Reverso |
|---|---|---|
| ![3D](guia_radio/figuras/rfm_3d_portada.png) | ![patillaje](../../guia/img_3d/kit/rfm69hw/imagen_datasheet_patillaje.png) | ![reverso](../../guia/img_3d/radio_pines.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Alimentación | 1,8–3,6 V (RFM69HW) / 2,4–3,6 V (SX1231H); máx. absoluto 3,9 V |
| Rango de frecuencia (módulo 433 MHz) | 424–510 MHz |
| Cristal | 32 MHz → paso de frecuencia ≈ 61 Hz |
| Potencia de salida (`PA_BOOST` HW) | −2 a +20 dBm en pasos de 1 dB |
| Condición a +20 dBm | Ciclo de trabajo ≤ 1 % y ROE de antena ≤ 3:1 |
| Consumo TX | 130 mA a +20 dBm; 95 mA a +17 dBm |
| Consumo RX | 16 mA |
| Consumo en reposo | 1,25 mA |
| Sensibilidad | −118 dBm (FSK, 1,2 kbit/s) |
| `RegVersion` (registro 0x10) | `0x24` |
| Dimensiones del módulo | 19,7 × 16 mm |
| Paso de pads | 2,0 mm (16 pads, 2 × 8) |
| Interfaz de control | SPI (máx. 3,3 V en todos los pines) |
| RESET | Activo en alto |

## Patillaje

| Pad | Nombre | Función |
|---|---|---|
| 1 | RESET | Reset, activo en alto |
| 2–7 | DIO0…DIO5 | E/S digitales configurables (DIO0: paquete enviado/recibido; DIO2: dato en modo continuo) |
| 8 | 3.3V | Alimentación (1,8–3,6 V) |
| 9, 11 | GND | Masa |
| 10 | ANA | Salida/entrada de RF a 50 Ω — punto de conexión de la antena externa |
| 12 | SCK | Reloj SPI |
| 13 | MISO | Datos SPI (salida del módulo) |
| 14 | MOSI | Datos SPI (entrada al módulo) |
| 15 | NSS | Selección de esclavo SPI, activo en bajo |
| 16 | NC | Sin conexión interna (el datasheet indica conectar a GND) |

El pin ANA es una salida de 50 Ω. Transmitir sin antena ni carga conectada refleja la potencia hacia el amplificador y puede dañarlo.

## Uso en el kit

La radio va soldada en la huella **U1** de la placa redonda (satélite, cara B) y también en la huella **U1** de la placa cuadrada (estación de tierra, cara A); en ambos casos los pads están a paso SMD de 2 mm y la radio se suelda directamente sobre ellos sin adaptador. Las conexiones al Pro Mini son: `D13` SCK, `D12` MISO, `D11` MOSI, `D10` NSS y **`D3` RESET** (nunca `D5`, que está unido a `RST` del Pro Mini), más 3,3 V y masa. En ambas PCB del kit los pines **`DIO0`–`DIO5` quedan sin pista** hacia el Pro Mini (`RADIO_A_DIO0 = 0xFF`, `RADIO_A_DIO2 = 0xFF` en `CansatBoard.h`). La antena es un monopolo de hilo rígido de 17,3 cm (λ/4 a 433,92 MHz), soldado al pad central de `ANT1` (placa redonda) o `J_ANT1` (placa cuadrada). El firmware utiliza la biblioteca `Rfm69Lite` con perfil por defecto `PRESET_55K` (55,5 kbit/s, F_dev 50 kHz). Consultar la [guía](../../guia/guia_3D.pdf) (Apéndice A) para el esquema completo de señales y el procedimiento de soldadura.

## Documentación

| Archivo | Contenido |
|---|---|
| [RFM69HW_HopeRF_datasheet.pdf](RFM69HW_HopeRF_datasheet.pdf) | Datasheet del módulo RFM69HW (79 págs.) |
| [SX1231H_Semtech_datasheet.pdf](SX1231H_Semtech_datasheet.pdf) | Datasheet del chip equivalente de alta potencia SX1231H |
| [SX1231_Semtech_datasheet.pdf](SX1231_Semtech_datasheet.pdf) | Datasheet del chip base SX1231 |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen, versión y licencia de cada archivo |
| [guia_radio/guia_radio.pdf](guia_radio/guia_radio.pdf) | Guía de la radio: funcionamiento interno, modulación, paquete, prestaciones y caracterización con SDR |
| [imagen_datasheet.png](imagen_datasheet.png) | Imagen comercial de referencia del módulo RFM69 (vista frontal) |

</div>
