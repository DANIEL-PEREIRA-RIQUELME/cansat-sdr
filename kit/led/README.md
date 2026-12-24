<div align="justify">

# LED rojo de 5 mm

Diodo semiconductor de emisión de luz en cápsula difusa T-1¾ (5 mm) de color rojo. Conduce en sentido directo (ánodo → cátodo) con una caída de tensión típica de 2,0 V, emitiendo fotones por recombinación electrón-hueco; en sentido inverso no conduce y se destruye si la tensión supera su límite. La cápsula difusa dispersa la luz para ampliar el ángulo de visibilidad. Requiere siempre una resistencia en serie que fije la corriente de trabajo, ya que la tensión directa es prácticamente independiente de la corriente. El modelo del kit no lleva marca; los datos de referencia corresponden al Kingbright L-53ID, un equivalente documentado de 5 mm rojo difuso.

| Cotas (datasheet) |
|:---:|
| ![Cotas (datasheet)](imagen_datasheet.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Diámetro de cápsula | 5 mm (T-1¾) |
| Color | Rojo difuso |
| Tensión directa V_F a 20 mA | 2,0 V típ. / 2,5 V máx. |
| Corriente continua máxima | 30 mA |
| Tensión inversa máxima | 5 V |
| Potencia disipada máxima | 105 mW |
| Ángulo de emisión (2θ½) | 60° |

## Patillaje

| Pata | Señal | Identificación |
|---|---|---|
| Larga | Ánodo (+) | — |
| Corta / lado plano del reborde | Cátodo (−) | — |

## Uso en el kit

El LED rojo de 5 mm forma parte del banco de prácticas: el shield del Arduino UNO incluye huellas D1, D2 y D3 para tres LEDs, cada uno con su resistencia en serie (RL1, RL2, RL3), y sirven como indicadores de estado durante las pruebas de software previas al ensamblado de las placas. Para la **placa redonda (satélite)** se monta el **LED RGB de 5 mm de cátodo común** (4 patas) en la huella dedicada `S12` junto a las tres resistencias de `100 Ω` en `S11` (`R1→A3` rojo, `2:GND` cátodo, `R3→A2` verde, `R2→A1` azul), usado por [`cansat_mision`](../../firmware/cansat_mision/cansat_mision.ino) y [`tx_resiliencia`](../../pruebas_resiliencia/firmware/tx_resiliencia/tx_resiliencia.ino) como indicador de arranque y transmisión RF. Consulta la [guía](../../guia/guia_3D.pdf) para más detalle.

## Documentación

| Archivo | Contenido |
|---|---|
| [LED_5mm_rojo_ref.pdf](LED_5mm_rojo_ref.pdf) | Datasheet del Kingbright L-53ID (equivalente de referencia; no es el modelo exacto del kit) |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen de los documentos técnicos |

</div>
