<div align="justify">

# Adaptador USB-serie FT232RL (módulo YP-05)

El módulo YP-05 convierte el puerto USB del ordenador en un puerto serie asíncrono (UART) mediante el circuito integrado FT232RL de FTDI. El chip gestiona el protocolo USB y expone las señales TXD, RXD, DTR, CTS y VCC en una tira de seis pines; en el ordenador aparece como un puerto COM (`/dev/ttyUSB0` en Linux). Un selector de tres pines elige la tensión de las líneas lógicas y de la salida VCC: 3,3 V o 5 V. El regulador interno proporciona hasta 50 mA en la posición de 3,3 V. El kit incluye dos unidades idénticas, distinguibles por su posición en las placas.

| Foto | Foto 2 | Chip (datasheet) |
|---|---|---|
| ![foto](../../guia/img_3d/ft232_pines.png) | ![foto 2](../../guia/img_3d/modulos.png) | ![chip](imagen_datasheet.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Chip | FT232RL (FTDI) |
| Interfaz con el PC | USB (conector mini-USB) |
| Tensión de las líneas lógicas | 3,3 V o 5 V (selector) |
| Salida VCC (posición 3,3 V) | 3,3 V, hasta 50 mA |
| Referencia de placa | YP-05 |
| Velocidad de monitor serie en el kit | 38 400 baudios |

## Patillaje

Orden de la tira acodada de 6 pines del módulo (pin 1 en el *pad* cuadrado del módulo; al enchufarlo en `P1` de cualquiera de las dos PCB del kit, el pin 1 `GND` va en el extremo izquierdo `P1.6`, que es redondo, y **no** en `P1.1`):

| Pin | FT232RL | Pro Mini | Función |
|---|---|---|---|
| 1 | GND | GND (`P1.6`) | Masa |
| 2 | CTS | GND (`P1.5`) | Control de flujo (sin uso en el kit) |
| 3 | VCC | VCC (`P1.4`) | 3,3 V del regulador interno, hasta 50 mA |
| 4 | TXD | RXI (`P1.3`) | Datos PC → Pro Mini |
| 5 | RXD | TXO (`P1.2`) | Datos Pro Mini → PC |
| 6 | DTR | DTR (`P1.1`) | **Dejar sin conectar en las placas del kit:** `P1.1` y `F6` están unidos a GND por diseño; la carga se realiza con `SoftBoot` + `cargar.py` o reset manual |

## Uso en el kit

El FT232RL n.º 1 se conecta en **`P1`** de la placa cuadrada (estación de tierra) y permanece conectado al PC durante la operación, con el monitor serie a 38 400 baudios (**no** usar `ADAPTER1`, que es `SD_ADAPTER1` del bus SPI de la microSD). El n.º 2 va en **`P1`** de la placa redonda (satélite) y se utiliza únicamente para programar y depurar el Pro Mini a bordo. En ambos casos el selector debe estar en **3,3 V** y la patilla 6 (`DTR`) debe quedar fuera de `P1.1`. Consulte el Apéndice A de la [guía](../../guia/guia_3D.pdf).

## Documentación

| Archivo | Contenido |
|---|---|
| [FT232R_FTDI_datasheet.pdf](FT232R_FTDI_datasheet.pdf) | Datasheet del chip FT232RL (FTDI) |
| [FT232RL_modulo_rojo_schematic.pdf](FT232RL_modulo_rojo_schematic.pdf) | Esquema de módulo FT232RL Waveshare (referencia; la YP-05 puede diferir) |
| [FTDI_Basic_SparkFun_schematic.pdf](FTDI_Basic_SparkFun_schematic.pdf) | Esquema FTDI Basic de SparkFun (referencia) |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen de cada PDF |

</div>
