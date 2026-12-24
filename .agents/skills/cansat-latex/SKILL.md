---
name: cansat-latex
description: >-
  Compilación, macros de pines y reglas de edición de los 6 documentos LaTeX del
  repositorio (guia_3D.pdf, guia_radio.pdf, montaje.pdf, catalogo_piezas_3d.pdf,
  decodificacion_sdr.pdf y receptor_sx1231.pdf). Activar al editar cualquier archivo .tex o bibliografía.
---

<div align="justify">

# Skill: Documentación LaTeX de CANSAT_SDR_

## Documentos y comandos de compilación (siempre vía `Makefile`)
| PDF final | Fuente principal | Comando silencioso |
|---|---|---|
| `guia/guia_3D.pdf` | `guia/guia_3D.tex` + `guia/capitulos/` | `make guia-3d` (alias `make guia`) |
| `kit/rfm69hw/guia_radio/guia_radio.pdf` | `kit/rfm69hw/guia_radio/guia_radio.tex` | `make radio` |
| `montaje_lego/montaje.pdf` | `montaje_lego/montaje.tex` | `make montaje` (alias `make lego`) |
| `montaje_lego/catalogo_piezas_3d.pdf` | `montaje_lego/catalogo_piezas_3d.tex` | `make catalogo` |
| `panel_web/decodificacion_sdr.pdf` | `panel_web/doc/decodificacion_sdr.tex` | `make decod` |
| `panel_web/receptor_sx1231.pdf` | `panel_web/doc/receptor_sx1231.tex` | `make sx1231` |

> **Ahorro de tokens:** `make` oculta los logs de `latexmk` y muestra solo 1 línea en éxito o las 20 líneas de fallo en error (log completo en `/tmp/cansat_*.log`).

## Macros obligatorias de pines y referencias
- Pastillas de color (definidas en `guia/preamble/user/macros.tex`, `guia_radio.tex` y `montaje.tex`):
  `\pAlim{}`, `\pMasa{}`, `\pSpi{}`, `\pRadio{}`, `\pIic{}`, `\pUart{}`, `\pSat{}`, `\pAnt{}`, `\pExp{}`, `\pAviso{}`, `\pLibre{}`.
- Secciones de placa: `\secbox{S3 · SH1}`, `\secbox{C1 · U1}`.
- Rutas del repo: `\repo{...}` / `\archivo{...}` (usan `\DeclareUrlCommand`: **NO escapar `_`**, escribir `tx_resiliencia.ino` literal).
- Leyenda de colores: `\leyendapines`.

## Trampas de `pdflatex` + `babel-spanish` ya resueltas (evitar repetirlas)
1. **`\%` dentro de `$...$`:** en `babel-spanish` provoca `! Incompatible glue units`. Escribir siempre fuera de modo matemático (`12,5~\%`, `$D$~\%`).
2. **Virgulilla `~`:** en LaTeX es espacio duro, NO «aproximadamente». Usar siempre `≈ ` o `$\approx$`.
3. **Comas en `\foreach` de TikZ:** envolver con llaves cualquier ítem con coma (`{9: VCC (3,3V)}`) y terminar el último ítem con `%` antes del salto de línea.
4. **Porcentajes en `tabularx`:** escapar siempre `\%` dentro de `\texttt{...}` en celdas `tabularx` o falla con `File ended while scanning use of \TX@get@body`.
5. **Tablas con rutas largas (`\repo{...}`):** usar columnas con ajuste (`@{}>{\raggedright\arraybackslash}p{6.2cm} L@{}`) y `\newline`, nunca `l` sin límite.
6. **PDFs con unicode en plantillas simples (`montaje.tex`):** declarar `\DeclareUnicodeCharacter` para `−`, `□`, `→`, `×`, `Ø`.

## Verificación visual barata
Rasterizar **solo las páginas editadas** (nunca el documento entero):
```bash
make preview PDF=guia/guia_3D.pdf FROM=19 TO=22
```
Luego inspeccionar únicamente los PNG resultantes en `/tmp/pdf_preview/`.

</div>
