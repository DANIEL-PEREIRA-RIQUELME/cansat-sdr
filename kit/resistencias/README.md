<div align="justify">

# Resistencias de película de carbono

Resistencias de 1/4 W con el valor codificado en bandas de color: dos cifras, multiplicador y tolerancia (oro, ±5 %). La banda de tolerancia marca el extremo final de la lectura.

| Referencia comercial |
|:---:|
| ![Referencia comercial](imagen_datasheet.png) |

## Datos

| Valor | Bandas | Cantidad | Uso previsto |
|---|---|:-:|---|
| 100 Ω | marrón-negro-marrón-oro | 3 | huellas verticales `R1`–`R3` (`S11`) de la placa redonda para el LED RGB `S12` (`A3`/`A2`/`A1`) |
| 220 Ω | rojo-rojo-marrón-oro | 3 | `RL1`–`RL3` del shield: limitación de corriente de los LEDs |
| 4,7 kΩ | amarillo-violeta-rojo-oro | 2 | `RPU1`, `RPU2` del shield: *pull-up* de los pulsadores |

Potencia nominal: 1/4 W. Con un LED rojo (V_F ≈ 2 V) a 5 V, 220 Ω fijan unos 14 mA.

## Uso en el kit

Las tres resistencias de 100 Ω se montan en pie en `R1`–`R3` (`S11`) de la placa redonda (satélite) para limitar la corriente del LED RGB `S12` (`A3`/`A2`/`A1`). Las de 220 Ω y 4,7 kΩ pertenecen al banco de prácticas del Arduino UNO ([shield](../shield_uno/)). Véase la [guía](../../guia/guia_3D.pdf), capítulo 7.

## Documentación

| Archivo | Contenido |
|---|---|
| [Resistencia_pelicula_carbono_ref.pdf](Resistencia_pelicula_carbono_ref.pdf) | resistencia de película de carbono (Yageo CFR, equivalente de referencia) |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | origen del documento |

</div>
