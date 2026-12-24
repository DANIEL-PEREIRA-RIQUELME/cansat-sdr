<div align="justify">

# CANSAT_SDR_ — Reglas globales de agente (Antigravity & Claude Code)

> **Idioma y estilo:** responde siempre en **español**, conciso y técnico. No sobre-expliques.

## Mapa rápido del repositorio (evita `find`/`ls` exploratorios)
- `guia/` — Guía 3D del kit (`guia_3D.tex` → `guia_3D.pdf`), scripts `scripts/figuras_3d_piezas.py` y `scripts/figuras_3d_placas.py`.
- `kit/` — Fichas por pieza + datasheets de fabricante + librerías necesarias (`bmp280/codigo/` y `microsd_hw125/codigo/SD-1.3.0`) + `rfm69hw/guia_radio/guia_radio.pdf`.
- `montaje_lego/` — Manual 3D horizontal estilo LEGO (`generar_montaje.py` → `montaje.pdf`), catálogo 3D (`generar_catalogo_piezas.py` → `catalogo_piezas_3d.pdf`) y motor CAD procedural `piezas_3d/`.
- `panel_web/` — Panel web local minimalista por Web Serial API (`index.html`, `sdr.html`, `simple.html`, 0 dependencias), receptor GNU Radio (`sdr_receiver_gr.py` + `sx1231_sw.py`), exportador 3D (`export_placa_3d.py`) y notas técnicas `doc/` (`decodificacion_sdr.pdf`, `receptor_sx1231.pdf`).
- `firmware/` — Sketches (`cansat_mision`, `tx_node`, `rx_node`), `herramientas/cargar.py` y librerías (`Rfm69Lite`, `CansatBoard.h`, `SoftBoot`).
- `pruebas_resiliencia/` — Campaña RF `R00`–`R12`, `firmware/tx_resiliencia/`, `scripts/orquestador_tx.py`, `scripts/analizar_resiliencia.py`, `analisis/` (scripts SDR/telemetría), JSONs verificados (resultados resumidos en `guia_radio.pdf`, cap. 11).
- `fotos/` — **Única** carpeta con fotografías reales de cámara (sin metadatos EXIF/GPS).

## Verdades hardware inmutables (verificadas en cobre y en vivo)
- **Placas:** redonda satélite `2250789A-Y8-201103` (Ø 62 mm) y cuadrada estación `2250789A_Y6`. Solo **3,3 V** (8 MHz Pro Mini).
- **Trampas de diseño en AMBAS PCB:**
  1. `D5 ↔ RST` unidos en cobre (cara B redonda / cara A cuadrada): **nunca** poner `D5` a `LOW`.
  2. `P1.1□ / F6 → GND`: dejar patilla 6 (`DTR`) del FT232RL **fuera de `P1`**; cargar con `SoftBoot` (`!BOOT`) + `firmware/herramientas/cargar.py` o reset manual.
  3. Puente interno `F3 → SH1 izq. 9 VCC` dentro del Pro Mini: sin Pro Mini montado, los periféricos tienen `0 V`.
- **Periféricos:** `S4 · BZ1` en `D6` es **zumbador pasivo** (`tone(6, f)`). `U1` (RFM69HW) usa `D10 NSS`, `D3 RESET`, `D13/D12/D11 SPI`, `DIO0/DIO2 = 0xFF` (sin pista). `S2 · SD_ADAPTER1` (`D4 CS`) requiere puente en AMS1117. `I2C` en par interior **inferior** (`A4 SDA`, `A5 SCL`): `BMP280` `0x76` (`1:VCC` abajo), `MPU-6050` `0x68` (`D2 INT`, `5:XCL / 6:XDA`). Consola serie siempre a **`38400 baud`** (0,2 % error a 8 MHz).

## Paleta oficial de pines (obligatoria en guías, mapas, 3D y web)
| Función | Macro LaTeX | Hex | Uso típico |
|---|---|---|---|
| Alimentación | `\pAlim{}` | `#C81E1E` | `VCC`, `3,3 V`, `+ BAT□`, `a1`/`l8` |
| Masa | `\pMasa{}` | `#19191E` | `GND`, `− GND` |
| SPI | `\pSpi{}` | `#0D7878` | `D13 SCK`, `D12 MISO`, `D11 MOSI` |
| Radio | `\pRadio{}` | `#2563EB` | `D10 NSS`, `D3 RESET` |
| I2C / sensores | `\pIic{}` | `#168C46` | `A4 SDA`, `A5 SCL`, `D2 INT` |
| UART / Serie | `\pUart{}` | `#5A6478` | `P1`, `RXI`, `TXO`, `TXD`, `RXD`, `RST` |
| Zumbador / SD | `\pSat{}` | `#BE5A0A` | `D6 BZ1+`, `D4 SD CS` |
| Antena RF | `\pAnt{}` | `#A06E00` | `ANT`, `ANT1`, `J_ANT1`, `b2`/`r7` |
| Ampliación | `\pExp{}` | `#734BA0` | `A0–A3`, `D7–D9`, `SERIE1`, LED RGB |
| Aviso crítico | `\pAviso{}` | `#B4146E` | `D5 (¡RST!)`, `DTR=GND!`, `ADAPTER1` |
| Libre / NC | `\pLibre{}` | `#9196A0` | `NC`, `RAW`, `DIO0–DIO5` |

## Reglas de eficiencia (ahorro estricto de tokens)
1. **Usa SIEMPRE `Makefile`** (`make guia-3d`, `make radio`, `make montaje`, `make catalogo`, `make decod`, `make sx1231`, `make pdfs`, `make pdfs-all`, `make figuras-3d`, `make fw`, `make fw-res`, `make fw-mision`, `make web-3d`, `make web-shot`, `make check`). Nunca ejecutes `latexmk` ni `arduino-cli` sin filtrar.
2. **Inspección visual selectiva:** tras compilar un PDF, rasteriza **solo las páginas modificadas** con `make preview PDF=... FROM=X TO=Y` (130 DPI) en vez de convertir documentos enteros.
3. **Delega lo mecánico a modelos baratos:** búsquedas extensas, auditorías de enlaces o lecturas masivas → subagente `flash`/`flash_lite` (Antigravity) o `haiku`/`sonnet` (`verificador-rapido`, `compilador-pdf`, `ingeniero-rf` en `.claude/agents/`).
4. **Carga skills bajo demanda:** consulta las skills en `.agents/skills/` (enlazadas en `.claude/skills/`) solo cuando toques ese subsistema: `cansat-latex`, `cansat-pcb-mapas`, `cansat-firmware`, `cansat-lego-3d`, `cansat-panel-web`.

</div>
