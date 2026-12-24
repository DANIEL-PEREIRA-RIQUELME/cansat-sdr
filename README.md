<div align="justify">

<div align="center">

<img src="guia/img_3d/kit/portada_3d.png" alt="Kit CanSat ESERO España — Modelado 3D" width="90%">

# CANSAT SDR — Kit ESERO España, Firmware y Caracterización RF

**Documentación técnica completa, modelos CAD 3D procedurales, firmware para Arduino Pro Mini 3,3 V / 8 MHz, panel web SDR (Web Serial + GNU Radio) y caracterización real en 433 MHz.**

![Hardware](https://img.shields.io/badge/Hardware-Pro_Mini_3.3V_%2F_8MHz-2563EB?style=flat-square)
![Radio](https://img.shields.io/badge/Radio-RFM69HW_433_MHz_(SX1231H)-0D7878?style=flat-square)
![SDR](https://img.shields.io/badge/SDR-GNU_Radio_%2B_RTL--SDR_2.4_MS%2Fs-168C46?style=flat-square)
![License](https://img.shields.io/badge/License-MIT_%2B_CC_BY_4.0-5A6478?style=flat-square)

</div>

Proyecto del equipo **GranaSAT (Universidad de Granada)** para el [Desafío CanSat 2026/27 de ESERO España](https://esero.es/cansat/). Todas las asignaciones de pines están verificadas sobre cobre y medidas eléctricamente en vivo.

---

## Documentos principales (PDF)

| Documento | Qué incluye | Fuente |
|---|---|---|
| [**`guia_3D.pdf`**](guia/guia_3D.pdf) | Guía completa del kit en **modelado 3D** con láminas apaisadas sin cruces de líneas, tipografía impresa estricta `≥ 7,0 pt`, paleta unificada de pines, firmware y mapas de interconexión (Apéndice A). | [`guia/`](guia/) |
| [**`guia_radio.pdf`**](kit/rfm69hw/guia_radio/guia_radio.pdf) | Guía técnica del transceptor **RFM69HW / SX1231H**: arquitectura interna, modulación FSK/GFSK, síntesis de frecuencia, firmware `Rfm69Lite`, gráficas reales JSON y **espectrogramas 3D** (`R01`, `R09B`, `R09C`). | [`kit/rfm69hw/guia_radio/`](kit/rfm69hw/guia_radio/) |
| [**`montaje.pdf`**](montaje_lego/montaje.pdf) | Manual de montaje horizontal A4 estilo instrucciones **LEGO** en 18 pasos con renderizado CAD 3D procedural. | [`montaje_lego/`](montaje_lego/) |
| [**`catalogo_piezas_3d.pdf`**](montaje_lego/catalogo_piezas_3d.pdf) | Catálogo ilustrado anverso/reverso de las 20 piezas del kit en modelado CAD 3D procedural. | [`montaje_lego/`](montaje_lego/) |
| [**`decodificacion_sdr.pdf`**](panel_web/decodificacion_sdr.pdf) | Nota técnica del demodulador por ráfagas FSK/GFSK del receptor SDR en software. | [`panel_web/doc/`](panel_web/doc/) |
| [**`receptor_sx1231.pdf`**](panel_web/receptor_sx1231.pdf) | Nota técnica de la réplica bloque a bloque del receptor digital SX1231H en software (`sx1231_sw.py`). | [`panel_web/doc/`](panel_web/doc/) |

---

## Galería 3D del kit y la radio

<p align="center">
  <img src="guia/img_3d/kit/vision_general.png" alt="Las 20 piezas del kit en 3D" width="96%">
</p>

<table>
  <tr>
    <td align="center" width="52%">
      <img src="guia/img_3d/mapa_redonda_a.png" alt="Mapa 3D placa redonda Cara A" width="100%"><br>
      <sub><b>Satélite — Placa redonda (<code>2250789A-Y8-201103</code>)</b>: trazas 3D Cara A</sub>
    </td>
    <td align="center" width="48%">
      <img src="kit/rfm69hw/guia_radio/figuras/rfm_3d_portada.png" alt="RFM69HW 3D" width="100%"><br>
      <sub><b>Transceptor RFM69HW (SX1231H)</b>: modelo 3D y 16 almenas SMD</sub>
    </td>
  </tr>
</table>

> Las fotografías reales hechas con cámara se guardan exclusivamente en [`fotos/`](fotos/README.md) (sin metadatos EXIF/GPS).

---

## Hallazgos clave verificados (hardware y RF)

### Placas del kit (`2250789A-Y8-201103` y `2250789A_Y6`) — solo **3,3 V**
- **`D5 ↔ RST` unidos en cobre:** nunca poner `D5` a `LOW` (mantener en `INPUT`).
- **`P1.1□ / F6 → GND`:** dejar la patilla 6 (`DTR`) del FT232RL **fuera de `P1`**; cargar con `SoftBoot` (`!BOOT`) + [`firmware/herramientas/cargar.py`](firmware/herramientas/cargar.py).
- **Puente interno `F3 → SH1 izq. 9 VCC`:** sin el Pro Mini montado, los periféricos reciben `0 V`.
- **`S4 · BZ1` (`D6`):** zumbador **pasivo** (`tone(6, f)`). Consola serie siempre a **`38400 baud`**.
- **Verificación en vivo:** placa redonda verificada con `BMP280 (0x76)`, `MPU-6050 (0x68)`, `RFM69HW (0x24)` y `BZ1` operativos.

### Campaña RF real en 433 MHz (`R01`, `R09B`, `R09C`)
| Perfil | Modulación | OBW 99 % medido | Carson | Coexistencia práctica |
|---|---|---:|---:|---|
| **`4k8`** | GFSK `BT = 0,5` | **14,1 kHz** | 14,8 kHz | **100 kHz ensayado** (50 kHz estimado; pendiente validar) |
| **`55k`** | FSK rectangular | **216,8 kHz** | 155,6 kHz | Solape parcial a 200 kHz; resueltos a **`≥ 400 kHz`** (`300 kHz` no ensayado) |
| **`300k`** | FSK rectangular | **1 197,7 kHz** | 900,0 kHz | 69 % de toda la banda SRD (433,05–434,79 MHz) |

---

## Mapa del repositorio

| Carpeta | Contenido |
|---|---|
| [`guia/`](guia/) | Fuente LaTeX y figuras 3D de `guia_3D.pdf` (`scripts/figuras_3d_piezas.py`, `scripts/figuras_3d_placas.py`). |
| [`montaje_lego/`](montaje_lego/README.md) | Motor CAD 3D procedural (`piezas_3d/`), `generar_montaje.py` → `montaje.pdf` y `generar_catalogo_piezas.py` → `catalogo_piezas_3d.pdf`. |
| [`kit/`](kit/README.md) | Fichas por componente, *datasheets* de fabricante, librerías necesarias para `cansat_mision` y [`guia_radio.pdf`](kit/rfm69hw/guia_radio/guia_radio.pdf). |
| [`firmware/`](firmware/README.md) | `cansat_mision`, `tx_node`, `rx_node`, `herramientas/cargar.py` y librerías propias (`Rfm69Lite`, `CansatBoard.h`, `SoftBoot`). |
| [`panel_web/`](panel_web/README.md) | Panel web minimalista (0 dependencias): `index.html` (TX Web Serial), `sdr.html` (RX SDR), `simple.html`, `sdr_receiver_gr.py`, `sx1231_sw.py`, `export_placa_3d.py` y notas técnicas `doc/`. |
| [`pruebas_resiliencia/`](pruebas_resiliencia/README.md) | Campaña RF `R00`–`R12`, `firmware/tx_resiliencia/`, `scripts/orquestador_tx.py`, `scripts/analizar_resiliencia.py`, `analisis/` y resultados en JSON/PNG. |
| [`referencias/`](referencias/README.md) | Documentación educativa ESERO/ESA, CEPT Report 85, GranaSAT 2016 y enlaces oficiales a normativa. |
| [`fotos/`](fotos/README.md) | Única carpeta con fotografías reales de cámara (sin EXIF/GPS). |
| [`.agents/`](.agents/skills/) · [`.claude/`](.claude/agents/) | Reglas ([`AGENTS.md`](AGENTS.md)), 5 *skills* compartidas (enlazadas en `.claude/skills`) y subagentes de Claude Code (`.claude/agents/`). |

---

## Compilación y uso rápido

Todo se gestiona con el [`Makefile`](Makefile) silencioso (1 línea por tarea; logs en `/tmp/cansat_*.log`):

```bash
make help          # Lista todos los comandos disponibles
make guia-3d       # Regenera figuras 3D y compila guia/guia_3D.pdf (alias: make guia)
make radio         # Regenera gráficas 2D/3D y compila guia_radio.pdf
make montaje       # Regenera renders 3D y compila montaje_lego/montaje.pdf (alias: make lego)
make catalogo      # Regenera catálogo 3D -> montaje_lego/catalogo_piezas_3d.pdf
make decod         # Compila panel_web/decodificacion_sdr.pdf
make sx1231        # Compila panel_web/receptor_sx1231.pdf
make pdfs          # Compila los 3 PDFs principales
make pdfs-all      # Compila los 6 PDFs del repositorio
make fw            # Compila tx_resiliencia, tx_node y rx_node (con salida a build/)
make fw-mision     # Compila cansat_mision (BMP280 + MPU-6050 + microSD + RFM69HW)
make web           # Sirve panel_web/ en http://localhost:8000
make web-3d        # Exporta modelo CAD 3D a panel_web/placa_3d_data.js
make sdr-rx        # Arranca receptor GNU Radio (auto RTL-SDR/Soapy) + web :8000 / WS :8765
make sdr-sim       # Arranca receptor GNU Radio en modo simulador FSK/GFSK
make check         # Comprueba integridad del repositorio y compila tx_resiliencia
```

## Flujo de trabajo con IA (Antigravity + Claude Code)

[`AGENTS.md`](AGENTS.md) (enlazado por `CLAUDE.md`) define las verdades de hardware, la paleta oficial de pines y las reglas de ahorro de tokens. Las 5 *skills* viven en [`.agents/skills/`](.agents/skills/) (enlazadas desde `.claude/skills/`) y se cargan solo bajo demanda (`cansat-latex`, `cansat-pcb-mapas`, `cansat-firmware`, `cansat-lego-3d`, `cansat-panel-web`).

## Licencia y atribución

- Código, firmware y scripts propios: **MIT License**.
- Guías, documentación, renders 3D y fotografías originales: **CC BY 4.0**.
- Consulta [`LICENSE`](LICENSE) y [`THIRD_PARTY.md`](THIRD_PARTY.md) para los materiales y estándares de terceros (los PDF que prohíben redistribución se enlazan a sus webs oficiales).

</div>
