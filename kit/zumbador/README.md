<div align="justify">

# Zumbador pasivo de 12 mm

Transductor electroacústico **pasivo** (bobina electromagnética sin oscilador interno) de 12 mm de diámetro, confirmado en pruebas en vivo sobre la placa redonda: reproduce melodías multifrecuencia (*Marcha Imperial*, `1 397–3 520 Hz`) y un barrido limpio de `800–4 200 Hz` excitado mediante `tone()` desde el pin **D6**, sin *brown-out* (`VCC` cae `23–86 mV` durante el pulso y recupera el 100 %).

| Foto | Referencia pasivo (CUI CEM-1203(42)) |
|:---:|:---:|
| ![foto](../../guia/img_3d/kit/zumbador/foto.png) | ![pasivo](../../guia/img_3d/kit/zumbador/imagen_datasheet_pasivo.png) |

## Datos

| Parámetro | Valor (ref. CUI CEM-1203(42)) |
|---|---|
| Tipo | **Pasivo** electromagnético (sin oscilador interno) — confirmado en hardware |
| Diámetro | 12 mm |
| Altura | ≈ 8,5 mm |
| Tensión nominal | 3,5 V pico (opera a 3,3 V en la placa redonda) |
| Corriente | ≈ 35 mA (bobina de baja resistencia DC; próximo al límite de 40 mA del ATmega328P) |
| Frecuencia de resonancia | ≈ 2 048 Hz |
| Señal de excitación | Onda cuadrada (`tone(6, freq, ms)`); nunca mantener en continua (`HIGH`) |

> La pieza del kit no lleva marca de modelo; el PDF adjunto es el equivalente comercial de referencia más cercano.

## Patillaje

| Terminal | Pin en placa redonda (`S4 · BZ1`) | Descripción |
|---|---|---|
| **+** (pata larga / marcado «+») | **D6** (agujero derecho de `BZ1`) | Excitación por onda cuadrada (`BUZZER_PIN = 6`, `tone()`) |
| **−** (pata corta) | **GND** (agujero izquierdo de `BZ1`) | Masa |

## Uso en el kit y buenas prácticas eléctricas

- Ocupa la huella **`S4 · BZ1`** en la placa redonda (satélite), debajo del zócalo del Arduino Pro Mini (`S3 · SH1`).
- El firmware de vuelo (`firmware/cansat_mision`) lo emplea como baliza acústica tras el aterrizaje (`tone(6, 2048, ms)`).
- Al ser una bobina de baja resistencia DC, conviene usar pitidos cortos (`≤ 120 ms`) y liberar **D6** a `INPUT` al terminar (`noTone(6); pinMode(6, INPUT);`), o intercalar una resistencia serie de `47–100 Ω` si se requieren tonos prolongados.

## Documentación

| Archivo | Contenido |
|---|---|
| [Zumbador_12mm_pasivo_ref.pdf](Zumbador_12mm_pasivo_ref.pdf) | CUI CEM-1203(42) — transductor magnético pasivo de 12 mm (equivalente de referencia) |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen y fecha de descarga del PDF de referencia |

</div>
