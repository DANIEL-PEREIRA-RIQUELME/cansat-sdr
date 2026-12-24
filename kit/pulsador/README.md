<div align="justify">

# Pulsador 6 × 6 mm

Pulsador táctil de cuatro patas y cuerpo de 6 × 6 mm. Las dos patas de cada lado largo están unidas internamente, de modo que forman dos contactos; al pulsar, una lámina metálica une los dos. Se lee con una resistencia de *pull-up* o con `pinMode(pin, INPUT_PULLUP)`: el pin lee 0 mientras está pulsado.

| Datasheet de referencia |
|:---:|
| ![Datasheet de referencia](imagen_datasheet.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Cantidad en el kit | 2 |
| Cuerpo | 6 × 6 mm, botón negro |
| Separación entre patas | 6,5 × 4,5 mm |
| Referencia equivalente | Omron B3F |

## Uso en el kit

Pertenece al banco de prácticas del Arduino UNO (huellas `SW1` y `SW2` del [shield](../shield_uno/), con las *pull-up* de 4,7 kΩ `RPU1` y `RPU2`). No se usa en el satélite ni en la estación. Véase la [guía](../../guia/guia_3D.pdf), capítulo 7.

## Documentación

| Archivo | Contenido |
|---|---|
| [Pulsador_6x6_ref.pdf](Pulsador_6x6_ref.pdf) | pulsador 6 × 6 mm THT (Omron B3F, equivalente de referencia) |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | origen del documento |

</div>
