<div align="justify">

# Potenciómetro de 10 kΩ

Un potenciómetro rotativo es una resistencia variable con tres terminales: los dos extremos están conectados a los extremos de una pista resistiva fija de 10 kΩ, y el terminal central (cursor) contacta con un punto móvil de esa pista. Al girar el eje, el cursor se desplaza y cambia la proporción de resistencia a cada lado, actuando como divisor de tensión ajustable: la tensión en el cursor varía entre 0 V y VCC según el ángulo de giro. El ADC del microcontrolador convierte esa tensión analógica en un valor digital de 10 bits (0–1023 en Arduino). La pieza del kit es un potenciómetro rotativo de cuerpo de 9 mm con eje largo de plástico negro, marcado «10K», y tres patas en fila más dos pestañas de sujeción.

| Datasheet | Cotas |
|:---:|:---:|
| ![datasheet](imagen_datasheet.png) | ![cotas](imagen_datasheet_cotas.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Resistencia total | 10 kΩ (±30 %, rango real 7–13 kΩ) |
| Potencia | 0,03 W |
| Ángulo de giro | 280° |
| Vida mecánica | 10 000 ciclos |
| Referencia de equivalencia | Alps RK09K |

## Patillaje

| Pata | Señal |
|---|---|
| Extremo 1 | GND |
| Centro (cursor) | Señal analógica (entrada ADC) |
| Extremo 3 | VCC |

## Uso en el kit

El potenciómetro forma parte del banco de prácticas (shield del Arduino UNO R3) y no se integra en la placa redonda (satélite) ni en la placa cuadrada (estación base); su descripción en el contexto del kit completo se encuentra en la [guía](../../guia/guia_3D.pdf).

## Documentación

| Archivo | Contenido |
|---|---|
| [Potenciometro_10k_Alps_RK09K_ref.pdf](Potenciometro_10k_Alps_RK09K_ref.pdf) | Alps RK09K — equivalente de referencia (la pieza del kit no lleva marca) |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen y fecha de descarga de los PDF |

</div>
