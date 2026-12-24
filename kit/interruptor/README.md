<div align="justify">

# Interruptor deslizante DPDT

Conmutador mecánico de doble polo doble tiro (DPDT) con cuerpo metálico y palanca negra. Al desplazar la palanca, dos contactos independientes cambian simultáneamente de posición, uniendo cada pin central (común) con uno u otro de los pines laterales. La conmutación se produce por contacto físico de láminas metálicas; la corriente máxima admitida es de 0,1 A a 30 V CC, lo que limita la potencia de la radio a +10 dBm como máximo. La pieza dispone de dos filas de tres pines y dos patas de sujeción laterales sin función eléctrica.

| Modelo 3D | Terminales | Referencia comercial |
|:---:|:---:|:---:|
| ![Modelo 3D](../../guia/img_3d/kit/interruptor/foto.png) | ![Terminales](../../guia/img_3d/kit/interruptor/imagen_datasheet.png) | ![Referencia comercial](imagen_datasheet.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Tipo | DPDT (doble polo, doble tiro) |
| Corriente máxima | 0,1 A a 30 V CC |
| Recorrido de la palanca | 2 mm |
| Vida mecánica | 10 000 maniobras |
| Paso de pines | 2,54 mm |

## Patillaje

| Fila | Pin izquierdo | Pin central (común) | Pin derecho |
|---|:---:|:---:|:---:|
| Fila 1 | 1 | **2** | 3 |
| Fila 2 | 4 | **5** | 6 |

- Palanca en un sentido: 2–1 y 5–4 en continuidad.
- Palanca en el otro sentido: 2–3 y 5–6 en continuidad.
- Las dos patas de sujeción de los extremos son mecánicas; no tienen continuidad eléctrica.
- El interruptor es simétrico y funciona en los dos sentidos de inserción.

## Uso en el kit

El interruptor ocupa la huella **SW1** de la placa redonda (satélite). La batería entra por **J1**, atraviesa SW1 y llega directamente a la línea VCC del Pro Mini; por eso SW1 actúa como interruptor general del satélite a 3,3 V. La potencia de transmisión de la radio no debe superar +10 dBm, en parte por el límite de 0,1 A de este interruptor. Consulta la [guía](../../guia/guia_3D.pdf) para más detalles.

## Documentación

| Archivo | Contenido |
|---|---|
| [Interruptor_deslizante_DPDT_ref.pdf](Interruptor_deslizante_DPDT_ref.pdf) | Hoja de datos NKK serie SS (SS22 = DPDT), equivalente de referencia |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen y fecha de los archivos de documentación |

</div>
