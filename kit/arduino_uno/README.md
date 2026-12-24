<div align="justify">

# Arduino UNO R3 (clon con CH340)

Placa de desarrollo basada en el microcontrolador ATmega328P en encapsulado TQFP, con oscilador de 16 MHz y operación a 5 V. La conversión USB-serie la realiza el chip CH340G, que sustituye al ATMEGA16U2 del modelo oficial; ambos presentan un puerto COM al sistema operativo cuando se conectan por USB-B. La placa incluye un regulador AMS1117 que proporciona una salida de 3,3 V y otra de 5 V, conectores de paso 2,54 mm compatibles con shields apilables, y un bloque adicional de 3 × 4 pines con señales etiquetadas `3.3V`, `GND`, `SCL`, `SDA`, `RX`, `TX` y `5V`. En el kit CanSat de ESERO España, el Arduino UNO no forma parte del satélite (placa redonda) ni de la estación de tierra (placa cuadrada); ambas plataformas utilizan el Arduino Pro Mini 3,3 V / 8 MHz como microcontrolador embarcado.

| Datasheet |
|:---:|
| ![datasheet](imagen_datasheet.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Microcontrolador | ATmega328P, TQFP, 16 MHz |
| Tensión de operación | 5 V |
| Salida regulada 3,3 V | pin `3.3V` del bloque lateral (AMS1117) |
| Salida regulada 5 V | pin `5V` del bloque lateral |
| Chip USB-serie | CH340G |
| Conector USB | USB-B (tipo impresora) |
| Pines de E/S | 14 digitales (6 con PWM), 6 analógicos |
| Esquema de referencia | SparkFun / Arduino UNO R3 |

## Patillaje

| Pin | Señal | Nivel |
|---|---|---|
| `3.3V` | Tensión regulada de salida | 3,3 V |
| `5V` | Tensión regulada de salida | 5 V |
| `GND` | Masa | — |
| `SCL` / `A5` | I2C reloj | 5 V |
| `SDA` / `A4` | I2C datos | 5 V |
| `RX` / `D0` | UART recepción | 5 V |
| `TX` / `D1` | UART transmisión | 5 V |
| `D3`–`D11` | GPIO / PWM | 5 V |
| `D13` | LED integrado | 5 V |

> **Nota:** los pines de E/S operan a 5 V y no son compatibles directamente con la radio RFM69HW ni con el BMP280, que admiten un máximo de 3,9 V y 3,6 V respectivamente.

## Uso en el kit

El Arduino UNO no se instala en la placa redonda (satélite) ni en la placa cuadrada (estación de tierra); ambas usan el Arduino Pro Mini 3,3 V / 8 MHz como microcontrolador. Consulta la [guía](../../guia/guia_3D.pdf) para la descripción completa de las dos placas y su arquitectura de alimentación a 3,3 V.

## Documentación

| Archivo | Contenido |
|---|---|
| [Arduino_UNO_R3_A000066_datasheet.pdf](Arduino_UNO_R3_A000066_datasheet.pdf) | Datasheet del UNO R3 oficial (referencia; el clon difiere en el chip USB-serie y los reguladores) |
| [Arduino_UNO_R3_schematic.pdf](Arduino_UNO_R3_schematic.pdf) | Esquema del UNO R3 oficial |
| [UNO_R3_CH340_clon_schematic.pdf](UNO_R3_CH340_clon_schematic.pdf) | Esquema de un clon con CH340G |
| [CH340_WCH_datasheet.pdf](CH340_WCH_datasheet.pdf) | Datasheet del chip USB-serie CH340 |
| [AMS1117_datasheet.pdf](../microsd_hw125/AMS1117_datasheet.pdf) | Datasheet del regulador AMS1117 |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen de cada PDF |

</div>
