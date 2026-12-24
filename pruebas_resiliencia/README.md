<div align="justify">

# Pruebas de Resiliencia RF — 1 y 2 Transmisores RFM69HW + GNU Radio (SDR 2,4 MHz)

Carpeta dedicada a las **pruebas de resiliencia, coexistencia, ancho de banda máximo, *frequency hopping* y caracterización avanzada** con una o dos placas redondas CanSat (Arduino Pro Mini 3,3 V / 8 MHz + HopeRF RFM69HW a 433 MHz + antena monopolo) capturadas en bruto (IQ *raw*) con un receptor RTL-SDR de **2,4 MS/s** en **GNU Radio**.

---

## Estructura de esta carpeta

| Ruta | Contenido |
|---|---|
| [**`guia_radio.pdf`**](../kit/rfm69hw/guia_radio/guia_radio.pdf) | Modulación, registros del SX1231H y resultados verificados de `R01`, `R09B` y `R09C` (capítulo 11) |
| [`resultados/README.md`](resultados/README.md) | Resumen numérico exacto de las 5 capturas IQ reales (`2026-12-01`) y acceso directo a las gráficas y JSON |
| [`PLAN_PRUEBAS_RESILIENCIA.md`](PLAN_PRUEBAS_RESILIENCIA.md) | Investigación técnica y catálogo completo de las **13 pruebas (`R00` a `R12`)** con teoría RF, límites del SX1231H, normativa ETSI EN 300 220-1 y qué observar en cada *waterfall* |
| [`GUIA_CAPTURA_GNURADIO.md`](GUIA_CAPTURA_GNURADIO.md) | Guía paso a paso de captura IQ *raw* con GNU Radio, configuración sin AGC y compatibilidad con `analisis/` |
| [`analisis/`](analisis/README.md) | Scripts Python de análisis espectral, deriva, demodulación FSK, PER, balance de enlace, VNA $`S_{11}`$ y vuelo |
| [`firmware/prueba_rapida_tx2/`](firmware/prueba_rapida_tx2/prueba_rapida_tx2.ino) | Sketch ligero para la **puesta en marcha inmediata de la 2.ª placa redonda** (solo Pro Mini + RFM69HW + antena + USB FT232RL). Incluye `SoftBoot` (`!BOOT`) y secuencia automática `r00` |
| [`firmware/tx_resiliencia/`](firmware/tx_resiliencia/tx_resiliencia.ino) | Transmisor avanzado con consola serie, `SoftBoot`, control completo de FSK/GFSK/OOK, *whitening*, Manchester, `RegPaRamp`, potencia segura, **secuencias automáticas cada 10 s (`run R01`…`R12`)** e indicadores de LED RGB (`S12`: `A3/A2/A1`, `rgb`, `txled`) y zumbador pasivo (`D6`, `bz`, `txbip`) sincronizados con `panel_web/` |
| [`gnuradio/captura_iq_raw.grc`](gnuradio/captura_iq_raw.grc) | *Flowgraph* de **GNU Radio Companion** (con módulo embebido `epy_module` [`captura_iq_raw_grc_capture_helper.py`](gnuradio/captura_iq_raw_grc_capture_helper.py)) para visualizar espectro + *waterfall* en directo y grabar **exclusivamente muestras IQ en bruto (`.cf32`)** sin demodulación ni decodificación |
| [`gnuradio/captura_iq_raw.py`](gnuradio/captura_iq_raw.py) / [`capturar_headless.py`](gnuradio/capturar_headless.py) | Script Python generado del *flowgraph* con GUI (`0 dB` por defecto) y alternativa de captura IQ sin interfaz gráfica (`headless`) |
| [`gnuradio/iniciar_gnuradio.bat`](gnuradio/iniciar_gnuradio.bat) / [`ejecutar_captura.bat`](gnuradio/ejecutar_captura.bat) | Lanzadores Windows de GNU Radio Companion o ejecución directa (usan `%CONDA_ROOT%` o `%USERPROFILE%\radioconda`) |
| [`scripts/orquestador_tx.py`](scripts/orquestador_tx.py) | Controlador Python por puerto serie para **1 o 2 placas redondas simultáneas**: sincroniza el arranque de pruebas dual-TX, guarda log serie y genera el `.json` de metadatos + eventos `EVT` |
| [`scripts/analizar_resiliencia.py`](scripts/analizar_resiliencia.py) | Analizador *offline* de capturas `.cf32`: genera `*_informe.md`, `*_resumen.json`, *waterfalls*, PSD por tramos y gráficas de verificación Carson / trayectoria en `resultados/` |
| [`capturas_iq/`](capturas_iq/README.md) | Carpeta local de salida para los archivos IQ en bruto (`.cf32`, `.cu8`, etc.) — **excluida de GitHub en `.gitignore`** |

---

## Arranque rápido (cuando enchufes la 2.ª placa redonda por USB)

### 1. Compilar y cargar `tx_resiliencia` / `prueba_rapida_tx2`

```bash
# Compilar tx_resiliencia (Pro Mini 3,3 V / 8 MHz) con salida compacta
make fw-res

# Compilar prueba_rapida_tx2 directamente
arduino-cli compile --fqbn arduino:avr:pro:cpu=8MHzatmega328 \
  --libraries firmware/libraries \
  --output-dir pruebas_resiliencia/firmware/prueba_rapida_tx2/build \
  pruebas_resiliencia/firmware/prueba_rapida_tx2

# Cargar por USB sin depender de DTR (SoftBoot !BOOT o 1 pulsación de reset)
python3 firmware/herramientas/cargar.py \
  pruebas_resiliencia/firmware/tx_resiliencia/build \
  --port /dev/ttyUSB0   # o COM5 en Windows
```

### 2. Capturar IQ en bruto en GNU Radio y lanzar pruebas

1. Abre [`gnuradio/captura_iq_raw.grc`](gnuradio/captura_iq_raw.grc) en GNU Radio Companion (en Windows: `iniciar_gnuradio.bat` o `ejecutar_captura.bat`).
2. Comprueba que **AGC está desactivado** (**0 dB** de ganancia manual en mesa para evitar recorte), ajusta `fc` (`433,82 MHz` canal fijo, `433,85 MHz` barridos/FHSS `R06`/`R09`, `433,70 MHz` para `R08`) y arranca la grabación en `capturas_iq/` **2–3 s antes** que el orquestador.
3. Lanza una prueba (1 o 2 transmisores) desde consola:

```bash
# Ejemplo 1 transmisor (escalera de ancho de banda máximo R01):
python3 pruebas_resiliencia/scripts/orquestador_tx.py \
  --port-a /dev/ttyUSB0 --test R01 --gain 0 --wait-enter

# Ejemplo 2 transmisores simultáneos (cruce en X R09B):
python3 pruebas_resiliencia/scripts/orquestador_tx.py \
  --port-a /dev/ttyUSB0 --port-b /dev/ttyUSB1 --test R09B --gain 0 --wait-enter
```

> **Recordatorio de seguridad:** nunca transmitas sin antena conectada, no uses `D5` (unido a `RST`), usa **0 dBm** como referencia al aire en mesa (límite legal SRD: +10 dBm ERP con ciclo ≤ 10 % por hora) y alimentación externa de 3,3 V si superas +10 dBm.

</div>
