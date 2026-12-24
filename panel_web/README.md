<div align="justify">

# Panel Web Local (Web Serial TX + Receptor SDR GNU Radio)

Suite web local minimalista sin *bundler* ni dependencias externas, con **3 temas visuales** sincronizados (`Claro`, `Arena / marrón claro` y `Oscuro`) y paleta oficial de pines del kit CanSat ESERO.

## Páginas incluidas

1. **[`index.html`](index.html) — Transmisor CanSat TX (Web Serial API, 38400 baud)**
   Vista única unificada con todas las cajas de configuración (espectro simulado, portadora/potencia/tramas, modulación SX1231H con perfiles rápidos RF integrados, **visor 3D exacto de la placa redonda** exportado directamente desde [`montaje_lego/piezas_3d/`](../montaje_lego/piezas_3d/) vía [`export_placa_3d.py`](export_placa_3d.py) → [`placa_3d_data.js`](placa_3d_data.js) (`make web-3d`) —21 piezas, 5 638 polígonos y serigrafía en perspectiva real en Cara A y Cara B— y panel **Sonido y LEDs** con control de LED RGB `A3/A2/A1`, LED `D9`, zumbador pasivo `D6` y destello/pitido automático en cada TX `txled`/`txbip`), **consola lateral activable (`◧`)** y botón **`Consola`** para abrir el terminal completo en grande.

2. **[`sdr.html`](sdr.html) — Receptor SDR & Decodificador GNU Radio**
   Página dedicada de estación terrena conectada por WebSocket (`ws://localhost:8765`) a [`sdr_receiver_gr.py`](sdr_receiver_gr.py) (o en **Modo Demo** sin hardware): espectro FFT + waterfall acoplados, contadores OK/Fallidos/Perdidos/PER/Clipping, telemetría en vivo, tabla fija filtrable, inspector HEX/CRC y exportación `CSV`/`JSON`.

3. **[`simple.html`](simple.html) — Modo `👴 +67` (TX + RX juntos y simplificados)**
   Panel todo-en-uno con controles básicos (canal, `4k8`/`55k`, potencia baja/media/alta, pruebas rápidas de sonido/LED), espectro TX simulado, espectro + waterfall RX SDR, contadores grandes y lista limpia de paquetes recibidos.

## Uso rápido

### Solo panel TX (Web Serial)
```bash
make web       # Sirve index.html, sdr.html y simple.html en http://localhost:8000
make web-shot  # Capturas PNG headless de las tres páginas en /tmp/
```

## Estructura adicional

- **`common.css` / `common.js`:** tokens compartidos (paleta oficial de 11 colores + variantes AA en oscuro/arena), barra superior fija, botón único de tema (`localStorage('cansat-theme')`) y utilidades de gráficos/CSV.
- **`export_placa_3d.py` → `placa_3d_data.js` (`make web-3d`):** exporta la geometría 3D procedural de la placa redonda desde `montaje_lego/piezas_3d/`.
- **`doc/`:** fuentes LaTeX y generadores de figuras de [`decodificacion_sdr.pdf`](decodificacion_sdr.pdf) (`doc/decodificacion_sdr.tex`, `doc/figuras.py`, `make decod`) y [`receptor_sx1231.pdf`](receptor_sx1231.pdf) (`doc/receptor_sx1231.tex`, `doc/figuras_sx.py`, `make sx1231`).

### Receptor SDR real con GNU Radio (RTL-SDR / SoapySDR / osmosdr)
```bash
make sdr-rx
# Abre http://localhost:8000/sdr.html y pulsa "Conectar GNU Radio"
```

### Prueba sin dongle SDR (simulador FSK/GFSK dentro de GNU Radio)
```bash
make sdr-sim
# Abre http://localhost:8000/sdr.html y pulsa "Conectar GNU Radio"
```

### Conexión real: placa TX (FT232RL) + SDR (RTL-SDR)

1. Una vez por equipo: `sudo usermod -aG dialout $USER` y volver a iniciar sesión (sin esto Chrome no abre `/dev/ttyUSB0`). El RTL-SDR ya tiene reglas `udev` y `dvb_usb_rtl28xxu` en lista negra.
2. Enchufa los dos USB y comprueba: `ls /dev/ttyUSB*` y `SoapySDRUtil --find`.
3. `make sdr-rx` (si no hay dongle termina con error; ya **no** cae al simulador en silencio).
4. Abre **ambas** páginas desde `http://localhost:8000` (no `file://`): [`index.html`](index.html) → **Conectar FT232RL** (firmware [`tx_resiliencia`](../pruebas_resiliencia/firmware/tx_resiliencia/tx_resiliencia.ino)) y [`sdr.html`](sdr.html), que se conecta sola al WebSocket.
5. Con **Seguir TX** marcado, cada cambio de frecuencia, bitrate, Fdev o DC-free en `index.html` reconfigura GNU Radio. El SDR se sintoniza 200 kHz por debajo del canal (`--lo-offset`) para que el pico DC del RTL-SDR no caiga sobre la señal.

Límites: para `250k`/`300k` arranca con `--fs 2.4e6`. Al desconectar o cerrar la pestaña TX se envía `stop` para no dejar la radio emitiendo.

### Demoduladores

| `--demod` | Qué hace | Documentación |
|---|---|---|
| `sx1231` (defecto) | Réplica bloque a bloque del receptor del SX1231H ([`sx1231_sw.py`](sx1231_sw.py)): FIR de canal `RegRxBw`, DCC, CORDIC, RSSI + umbral, AFC/FEI, FSK **y OOK**, DPLL, sync con `SyncTol`, longitud, DC-free y CRC | [`receptor_sx1231.pdf`](receptor_sx1231.pdf) (`make sx1231`) |
| `rafagas` | Detector de ráfagas + discriminador con estimación robusta de centro y fase (solo FSK/GFSK) | [`decodificacion_sdr.pdf`](decodificacion_sdr.pdf) (`make decod`) |

Se cambia en vivo desde [`sdr.html`](sdr.html) (selector **Demodulador** y casilla **AFC**). Opciones del modelo: `--mod fsk|ook`, `--rxbw 0x53` (o `auto`: el de `Rfm69Lite` por perfil) y `--no-afc`. El AFC viene activo para absorber el error de ppm del RTL-SDR; cuesta ≈ 8 dB de umbral RSSI en `4k8` (§3.4.3.1 del datasheet), así que con un dongle con TCXO conviene `--no-afc`.

### Reproducir una captura IQ grabada (`.cf32` / `.cu8`)
```bash
/usr/bin/python3 panel_web/sdr_receiver_gr.py --source file --file ruta/captura.cf32 --freq 433.82e6 --fs 2.4e6 --preset 55k
```

</div>
