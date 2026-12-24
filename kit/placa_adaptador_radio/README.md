<div align="justify">

# Placa adaptadora de radio (ESERO / ZGZ Makerspace)

PCB de adaptación que convierte los 16 pads SMD de paso 2,0 mm del módulo RFM69HW a dos filas de pines macho de paso estándar 2,54 mm, separadas 1,0" entre sí. No contiene circuito activo propio: su función es exclusivamente mecánica y de paso, exponiendo con nombres legibles todos los pines del módulo. La serigrafía identifica cada señal en ambas filas: RST, DIO0–DIO5, 3V3, SCK, MISO, MOSI, NSS, GND y ANT. La placa lleva también tres pads (J3) para un conector SMA hembra de borde, que permite conectar una antena externa de 433 MHz.

Fotografías de la placa: [vista 1](../../fotos/pcb_adaptador_radio_1.jpg) y [vista 2](../../fotos/pcb_adaptador_radio_2.jpg).

## Datos

| Parámetro | Valor |
|---|---|
| Módulo compatible | RFM69HW (HopeRF), pads SMD 2,0 mm, 16 pines |
| Paso de salida | 2,54 mm (compatible con pines macho estándar) |
| Separación entre filas | 1,0" (25,4 mm) |
| Conector de antena | J3: 3 pads para SMA hembra de borde (no incluido en el kit) |
| Fabricante de la PCB | ESERO Spain / ZGZ Makerspace |

## Patillaje

| Pin (fila 1) | Señal | Pin (fila 2) | Señal |
|---|---|---|---|
| RST *(pad cuadrado)* | RESET activo en alto | NC *(pad cuadrado)* | No conectado |
| DIO0 | Interrupción 0 | NSS | Chip select SPI |
| DIO1 | Interrupción 1 | MOSI | SPI datos entrada |
| DIO2 | Interrupción 2 | MISO | SPI datos salida |
| DIO3 | Interrupción 3 | SCK | SPI reloj |
| DIO4 | Interrupción 4 | GND | Masa |
| DIO5 | Interrupción 5 | ANT | Antena (50 Ω) |
| 3V3 | Alimentación 3,3 V | GND | Masa |

## Uso en el kit

La placa adaptadora no se usa en la placa redonda (satélite) ni en la placa cuadrada (estación): en ambas, el módulo RFM69HW va soldado directamente sobre la huella SMD `U1`, con NSS en `D10` y RESET en **`D3`** (`D5` está unido a `RST` del Pro Mini), sin adaptador intermedio. El adaptador permite integrar una radio en entornos de desarrollo con cables dupont o conectores de paso 2,54 mm; la separación de 1,0" entre filas impide su inserción directa en una protoboard estándar. Consulta la [guía](../../guia/guia_3D.pdf) (Apéndice A) para el detalle de la huella U1 en cada placa.

## Documentación

| Archivo | Contenido |
|---|---|
| [`guia_3D.pdf`](../../guia/guia_3D.pdf) | Guía del kit (Apéndice A: huella `U1` en placas redonda y cuadrada) |
| [Foto vista 1](../../fotos/pcb_adaptador_radio_1.jpg) · [vista 2](../../fotos/pcb_adaptador_radio_2.jpg) | PCB real en `fotos/` |

</div>
