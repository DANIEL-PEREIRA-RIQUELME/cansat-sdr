<div align="justify">

# Lector microSD HW-125

El HW-125 es un módulo adaptador de tarjeta microSD con interfaz SPI que incorpora un regulador **AMS1117-3.3** y un *buffer* de cuatro canales **SN74LVC125A**. El regulador rebaja la tensión de alimentación a 3,3 V para la tarjeta, y el *buffer* adapta las señales SPI del microcontrolador al nivel lógico que acepta la tarjeta. La tarjeta opera en modo SPI según la especificación SD simplificada: el microcontrolador lee y escribe bloques de 512 bytes, y la librería SD los organiza en un sistema de archivos FAT legible en cualquier PC. El kit incluye tres unidades; el satélite utiliza una para guardar una copia completa de los datos de telemetría en cada vuelo.

| Patillaje 3D: reverso y anverso | Módulo (referencia) |
|:---:|:---:|
| ![Patillaje 3D: reverso y anverso](../../guia/img_3d/microsd_pines.png) | ![Módulo (referencia)](imagen_datasheet.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Interfaz | SPI |
| Regulador integrado | AMS1117-3.3 (caída mínima 1,1–1,3 V) |
| *Buffer* de nivel | SN74LVC125A |
| Tensión de alimentación nominal | 5 V (AMS1117 activo) / 3,3 V (AMS1117 puenteado) |
| Tensión en la tarjeta | 3,3 V |
| Capacidad máxima de tarjeta | 32 GB (FAT32; exFAT no compatible con la librería SD) |
| Formato de nombre de archivo | 8.3 (`LOG00.CSV`) |
| Corriente de pico (escritura) | 50–100 mA |

## Patillaje

Pines numerados según la serigrafía de `SD_ADAPTER1` en la placa redonda.

| N.º | Señal | Conexión en el satélite |
|---|---|---|
| 1 | GND | Masa (*pad* cuadrado) |
| 2 | VCC | 3,3 V, con el AMS1117 puenteado |
| 3 | MISO | D12, compartido con la radio |
| 4 | MOSI | D11, compartido con la radio |
| 5 | SCK | D13, compartido con la radio |
| 6 | CS | D4 |

## Uso en el kit

El lector microSD se monta en la huella `SD_ADAPTER1` de la placa redonda (satélite), en la fila inferior (serigrafía en cara B; el módulo se inserta verticalmente por la cara A, Paso 14 de [`montaje.pdf`](../../montaje_lego/montaje.pdf)); el *pad* cuadrado (GND, pin 1) va en el pin 1 del conector. Dado que el satélite opera a 3,3 V, antes de instalarlo se une con un puente de estaño la entrada (pata 3) y la salida (pata 2) del AMS1117, y se marca el módulo como «3,3 V». La radio y la microSD comparten el bus SPI (SCK/MOSI/MISO) con selectores CS independientes (D10 y D4 respectivamente); si el canal MISO del 74LVC125A no pasa a alta impedancia con CS en alto, se intercala una resistencia de 1 kΩ en la línea MISO del módulo. Consulta la [guía](../../guia/guia_3D.pdf) para el detalle del montaje y las pruebas de verificación.

## Documentación

| Archivo | Contenido |
|---|---|
| [AMS1117_datasheet.pdf](AMS1117_datasheet.pdf) | Datasheet del regulador AMS1117-3.3 |
| [SN74LVC125A_TI_datasheet.pdf](SN74LVC125A_TI_datasheet.pdf) | Datasheet del *buffer* SN74LVC125A (TI) |
| [SD Physical Layer Simplified Spec (web oficial)](https://www.sdcard.org/downloads/pls/) | Especificación SD simplificada (SD Association) |
| [MicroSD_adapter_module_doc.pdf](MicroSD_adapter_module_doc.pdf) | Ficha del módulo genérico HW-125 |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen de cada archivo de documentación |

Código de ejemplo y librerías: [`codigo/`](codigo/)

</div>
