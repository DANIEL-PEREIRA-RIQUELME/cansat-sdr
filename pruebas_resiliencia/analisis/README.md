<div align="justify">

# analisis/ (scripts de análisis RF y telemetría)

Scripts de captura y análisis. El código está en inglés.

Requiere Python 3 con `numpy`, `scipy` y `matplotlib`. Opcionalmente `pyserial` (para `serial_logger.py`) y `cryptography`:

```powershell
python -m pip install -r requirements.txt
```

- **Capturas IQ en bruto:** van a una carpeta local `../capturas_iq/`, que git ignora (`.cu8` a 2,4 MS/s ≈ **4,8 MB/s**; `.cf32` de GNU Radio ≈ **19,2 MB/s**; también se soportan `.cs8` y `.c64` en `cansat_rf.py`).
- **Resultados** (PNG, JSON, CSV): por defecto cada script escribe **junto al archivo de entrada** (salvo `--outdir`/`--out`); los resultados verificados de campaña están en [`../resultados/`](../resultados/README.md).

| Script | Entrada | Salida | Para qué |
|---|---|---|---|
| `capture_iq.sh` | — | `../capturas_iq/<fecha>_<nombre>.cu8` + `.json` (bash; en Windows usar `rtl_sdr` a mano, ver la cabecera) | Grabar la señal |
| `scan_power.sh` + `plot_rtl_power.py` | barrido con `rtl_power` | CSV + PNG + lista de picos | Ver qué hay en una banda ancha y buscar armónicos |
| `psd_analysis.py` | `.cf32`/`.cu8`/`.cs8`/`.c64` | Picos, ancho de banda ocupado al 99 %, centro y desviación de la FSK, error en ppm, saturación, PNG y JSON | Espectro de una o dos radios |
| `freq_drift.py` | `.cf32`/`.cu8`/`.cs8`/`.c64` con portadora (CW) | Frecuencia frente al tiempo, error en ppm y deriva. Con `--calibrate`, el error del propio RTL-SDR | Deriva del transmisor y calibración del receptor |
| `fsk_demod.py` | `.cf32`/`.cu8`/`.cs8`/`.c64` | Tramas de `tx_node` decodificadas (sync, longitud, to/from/ctl, payload, CRC) | Leer los paquetes con el SDR |
| `vna_s1p_plot.py` | `.s1p` (Touchstone) | S11, ROE, carta de Smith, Z y pérdidas por desadaptación | Medir antenas con un VNA |
| `serial_logger.py` | puerto serie | Registro con marca de tiempo del PC | Guardar la salida de `tx_node` y `rx_node` |
| `per_report.py` | registro de `rx_node` | Paquetes perdidos (PER) y RSSI por transmisor | Calidad del enlace |
| `plot_mision.py` | `LOGnn.CSV` de la microSD o registro de la estación | PNG con altura, temperatura, aceleración y giro (o RSSI) | Datos de vuelo de `firmware/cansat_mision` |
| `link_budget.py` | parámetros | Balance de enlace | Cálculos |
| `synth_test_signal.py` | — | Capturas **sintéticas** (perfiles `1k2`, `55k`, `4k8`, dos TX, CW con deriva) | Probar los scripts sin hardware |
| `cansat_rf.py` | — | Funciones comunes | — |

## Autoprueba sin hardware

```bash
# En Windows PowerShell cambia '/' por '\' si hace falta
python3 synth_test_signal.py ../capturas_iq/synth_r01_55k.cf32 --preset 55k --f-tx 433920000 --fc 433820000
python3 fsk_demod.py ../capturas_iq/synth_r01_55k.cf32 --bitrate 55555
python3 psd_analysis.py ../capturas_iq/synth_r01_55k.cf32 --nominal 433920000 --max-hold
python3 synth_test_signal.py ../capturas_iq/synth_cw.cu8 --cw --f-tx 433920000 --ppm-error 12 --drift-hz-per-s 3
python3 freq_drift.py ../capturas_iq/synth_cw.cu8 --nominal 433920000
```

## Convención de frecuencia

`f_real = f_mostrada · (1 + rx_ppm·1e-6)`.

El `rx_ppm` se obtiene así: se graba con el RTL-SDR una señal de frecuencia conocida y se pasa por `freq_drift.py --calibrate`. Después se usa con `--rx-ppm` o en el campo `rx_ppm_correction` del JSON. Si capturas con `rtl_sdr -p <ppm>`, deja `rx_ppm` = 0.

</div>
