<div align="justify">

# Guía de Captura IQ en Bruto con GNU Radio (`radioconda`)

Esta guía explica cómo usar **GNU Radio 3.10.12** (por ejemplo mediante `radioconda` en Windows o el paquete del sistema en Linux) y el *flowgraph* [`gnuradio/captura_iq_raw.grc`](gnuradio/captura_iq_raw.grc) para visualizar el espectro/waterfall de **2,4 MHz** y grabar únicamente **muestras IQ *raw* (`.cf32`)** sin demodulación ni decodificación.

---

## 1. Requisitos del entorno

- **GNU Radio 3.10.x** con `gr-soapy`, `SoapyRTLSDR` (o `gr-osmosdr`), `rtl-sdr` y `QT GUI`.
- En Windows se recomienda `radioconda` (define `CONDA_ROOT` o instálalo en `%USERPROFILE%\radioconda`; ver `gnuradio/iniciar_gnuradio.bat` y `gnuradio/ejecutar_captura.bat`).
- **Driver RTL-SDR:** en Windows usa el driver `WinUSB` instalado con `zadig.exe`; en Linux añade reglas `udev` y lista negra de `dvb_usb_rtl28xxu`. Cierra cualquier otro programa SDR antes de abrir GNU Radio.

---

## 2. Arquitectura del *flowgraph* (`captura_iq_raw.grc`)

```text
                        +---> QT GUI Frequency Sink (espectro 2,4 MHz en vivo)
                        |
Soapy RTLSDR Source ----+---> QT GUI Waterfall Sink (cascada en vivo, escalones 10 s)
  (2.4 MS/s, fc32,      |
   bufflen=262144,      +---> File Sink (.cf32 activo o /dev/null en espera, vía grc_capture_helper)
   AGC=OFF, manual)
```

- **Sin demodulador ni decodificador:** las muestras complejas en banda base (`complex64`, 8 bytes/muestra) salen en bruto del sintonizador RTL-SDR.
- **Formato `.cf32`:** nativo de GNU Radio y compatible directamente con `pruebas_resiliencia/analisis/cansat_rf.py::load_capture()`.
- **Tasa de escritura:** $`2{,}4\times 10^6 \times 8\;\text{B/s} = \mathbf{19{,}2\;\text{MB/s}}`$ ($`\approx 1{,}15\;\text{GB/min}`$).
- **Marcas UTC (`grc_capture_helper`):** al marcar `Grabar IQ raw (.cf32)` se crea `<UTC>_<tag>_fc<kHz>k_fs2400k_g<dB>.cf32` junto con `.cf32.grc.json`.

---

## 3. Cómo capturar cada prueba paso a paso

1. **Conecta el RTL-SDR** (con antena) y cierra otros programas que usen el dispositivo.
2. **Abre el *flowgraph*:** [`gnuradio/captura_iq_raw.grc`](gnuradio/captura_iq_raw.grc) (o ejecuta [`gnuradio/captura_iq_raw.py`](gnuradio/captura_iq_raw.py) directamente; para captura sin GUI usa [`gnuradio/capturar_headless.py`](gnuradio/capturar_headless.py); en Windows: `iniciar_gnuradio.bat` o `ejecutar_captura.bat`).
3. **Ajusta los parámetros ANTES de marcar `Grabar IQ raw (.cf32)`:**
   - **Frecuencia central (`center_freq`):**
     - `433820000` Hz (433,82 MHz) para pruebas centradas en 433,92 MHz (`R00`–`R05`, `R07`, `R10`–`R12`).
     - `433850000` Hz (433,85 MHz) para barridos y *hopping* (`R06`, `R06F`, `R09A`, `R09B`, `R09C`).
     - `433700000` Hz (433,70 MHz) para `R08` (CW + CW / IM3).
   - **Ganancia RF manual (`rf_gain`):** empieza en **0 dB** (AGC siempre desactivado). En pruebas de mesa a < 1 m con 0 dBm, 15 dB satura el ADC de 8 bits del RTL-SDR y crea réplicas espurias; comprueba que el suelo de ruido permanece plano y los picos quedan al menos 10–15 dB bajo `0 dBFS`.
   - **Etiqueta de prueba (`test_tag`):** p. ej. `R01_bw_max_lineal` o `R09B_cruce_x_lineal`.
4. **Inicia la grabación sincronizada con el orquestador:**
   ```bash
   python3 pruebas_resiliencia/scripts/orquestador_tx.py \
     --port-a /dev/ttyUSB0 --test R01 --gain 0 --wait-enter   # o --port-a COM5 en Windows
   ```
   Marca **`Grabar IQ raw (.cf32)`**, espera **2–3 s** de silencio inicial y pulsa **Enter** en el orquestador.
5. **Finaliza la grabación:** cuando muestre `END,done`, espera 2–3 s y desmarca `Grabar IQ raw (.cf32)`.

---

## 4. Verificación rápida de un archivo `.cf32` grabado

```bash
# Análisis rápido de PSD y ocupación espectral:
python3 pruebas_resiliencia/analisis/psd_analysis.py \
  pruebas_resiliencia/capturas_iq/<archivo>.cf32 \
  --fs 2400000 --fc 433820000 --nominal 433920000 --max-hold

# Análisis completo de campaña (genera informe .md, resumen .json y gráficas en resultados/):
python3 pruebas_resiliencia/scripts/analizar_resiliencia.py \
  pruebas_resiliencia/capturas_iq/<archivo>.cf32
```

> **Nota sobre Git:** todos los archivos `.cf32` y demás formatos IQ en `capturas_iq/` están excluidos en [`.gitignore`](../.gitignore).

</div>
