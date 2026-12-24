---
name: cansat-panel-web
description: >-
  Desarrollo y verificación del panel web local minimalista por Web Serial API
  (panel_web/index.html), receptor SDR (panel_web/sdr.html) y servidor GNU Radio
  (panel_web/sdr_receiver_gr.py). Activar al editar panel_web/ o añadir sensores/controles.
---

<div align="justify">

# Skill: Panel Web Local (TX Web Serial + RX SDR GNU Radio)

## Arquitectura (`panel_web/`)
- **`common.css` + `common.js`:** tokens compartidos (paleta oficial + variantes AA en oscuro/arena), barra superior inmóvil (sin *layout shifts*), botón único de tema (`Claro → Arena → Oscuro` vía `localStorage('cansat-theme')`) y utilidades CSV/HTML/ResizeObserver.
- **`index.html` (TX Web Serial, 0 dependencias externas):** vista única unificada (espectro simulado, portadora/potencia/tramas, modulación SX1231H con perfiles rápidos RF integrados, visor 3D de placa redonda y sonido/LEDs) + consola lateral activable (`◧`) + botón `Consola` para vista de consola en grande.
- **`sdr.html` (Receptor SDR, 0 dependencias externas):** Espectro FFT + Waterfall acoplados (clic para sintonizar offset), KPIs de paquetes (OK / Fallidos / Perdidos / PER / Clipping), telemetría `cansat_mision` + `tx_resiliencia`, tabla fija filtrable, inspector HEX/CRC y exportación CSV/JSON. Incluye **Modo Demo** y conexión WebSocket (`ws://localhost:8765`).
- **`simple.html` (Modo `👴 +67`):** panel simplificado todo-en-uno con TX y RX SDR lado a lado (canal, `4k8`/`55k`, potencia baja/media/alta, espectro TX, espectro/waterfall RX, KPIs grandes y paquetes).
- **`sdr_receiver_gr.py` (GNU Radio 3.10 + WebSocket stdlib):** Flowgraph `gr.top_block` con fuentes `soapy`/`osmosdr`/`file`/`sim`, rama FFT Blackman-Harris, rama `freq_xlating_fir_filter_ccf` (`rafagas`) y rama rotada hacia `sx1231_sw.py` (`sx1231`, por defecto). Se ejecuta con `/usr/bin/python3` (`make sdr-rx` / `make sdr-sim`).
- **`sx1231_sw.py`:** Réplica software bloque a bloque del receptor digital SX1231H (FIR `RegRxBw`, DCC, CORDIC, RSSI, AFC/FEI, FSK/OOK, DPLL, sync, longitud, DC-free y CRC).
- **`export_placa_3d.py` → `placa_3d_data.js` (`make web-3d`):** Exporta la geometría procedural de `montaje_lego/piezas_3d/` para el visor 3D de `index.html`.
- **`doc/`:** Fuentes y PDFs de `panel_web/decodificacion_sdr.pdf` (`make decod`) y `panel_web/receptor_sx1231.pdf` (`make sx1231`).

## Estética y directrices UI
- Diseño **minimalista de instrumento de banco**, `tabular-nums`, sin dependencias externas, `scrollbar-gutter: stable` y anchos reservados en métricas/botones/readouts para cero saltos de maquetación.
- **3 temas en 1 botón icono** (`☀` Claro, `◑` Arena `#f3ece2`/`#faf6f0`, `☾` Oscuro) sincronizados vía `localStorage('cansat-theme')`.
- Paleta oficial de pines (`--c-alim`, `--c-masa`, `--c-radio`, `--c-spi`, `--c-i2c`, `--c-uart`, `--c-sat`, `--c-ant`, `--c-exp`, `--c-aviso`, `--c-libre`).
- En `index.html`, mantener siempre visible el botón rojo `STOP` en la barra superior separado del resto de acciones.

## Verificación rápida
```bash
make web-shot
```
Genera `/tmp/panel_web_check.png`, `/tmp/panel_sdr_check.png` y `/tmp/panel_67_check.png` en Chrome headless. Para probar el flujo completo GNU Radio + WebSocket sin dongle, usar `make sdr-sim`.

</div>
