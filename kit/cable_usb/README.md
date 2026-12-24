<div align="justify">

# Cable USB A–B

El cable USB A–B es un cable estándar de comunicación y alimentación con un conector tipo A (plano, rectangular) en un extremo —el que se inserta en el PC— y un conector tipo B (cuasi cuadrado, con dos esquinas achaflanadas) en el otro, del mismo tipo que el que llevan las impresoras de escritorio. Transporta tanto alimentación (5 V / hasta 500 mA en USB 2.0) como datos serie a través del chip controlador USB-serie integrado en la placa receptora. El ejemplar incluido en el kit es azul y de longitud corta.

| Datasheet |
|:---:|
| ![cable USB A–B](imagen_datasheet.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Conector extremo PC | USB tipo A macho |
| Conector extremo placa | USB tipo B macho |
| Estándar | USB 2.0 |
| Tensión de alimentación (bus) | 5 V |
| Corriente máxima (bus USB 2.0) | 500 mA |
| Cantidad en el kit | 1 |

## Uso en el kit

El cable USB A–B se conecta al Arduino UNO R3 (puerto USB tipo B del UNO, controlado por el chip CH340) para alimentarlo desde el PC y cargar programas durante las prácticas introductorias. El Arduino UNO R3 junto con este cable **no se utilizan ni en la placa redonda (satélite) ni en la placa cuadrada (estación de tierra)**; ambas placas se programan y alimentan a través de los adaptadores FT232RL con cable USB A–mini-B (no incluido en el kit). Consulta la [guía](../../guia/guia_3D.pdf) para más detalle sobre la arquitectura del sistema.

## Documentación

| Archivo | Contenido |
|---|---|
| [Cable_USB_A_B_ref.pdf](Cable_USB_A_B_ref.pdf) | Referencia comercial del cable USB A–B |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen de cada archivo de documentación |
| [`fotos/cable_usb_a_a.jpg`](../../fotos/cable_usb_a_a.jpg) | Fotografía real del cable incluido en la caja (nota: para el UNO se referencia un USB A–B estándar) |

</div>
