<div align="justify">

# analisis/ (scripts de análisis RF y telemetría)

Scripts de captura y análisis. El código está en inglés.

Requiere Python 3 con `numpy`, `scipy` y `matplotlib`. Opcionalmente `pyserial` (para `serial_logger.py`) y `cryptography`:

```powershell
python -m pip install -r requirements.txt
```

- **Capturas IQ en bruto:** van a una carpeta local `../capturas_iq/`, que git ignora (pesan unos 4,8 MB por segundo).
- **Resultados** (PNG, JSON, CSV): van a `resultados/`.

| Script | Entrada | Salida | Para qué |
|---|---|---|---|
| `capture_iq.sh` | — | `../capturas_iq/<fecha>_<nombre>.cu8` + `.json` (bash; en Windows usar `rtl_sdr` a mano, ver la cabecera) | Grabar la señal |
| `scan_power.sh` + `plot_rtl_power.py` | barrido con `rtl_power` | CSV + PNG + lista de picos | Ver qué hay en una banda ancha y buscar armónicos |
| `psd_analysis.py` | `.cu8` | Picos, ancho de banda ocupado al 99 %, centro y desviación de la FSK, error en ppm, saturación, PNG y JSON | Espectro de una o dos radios |
| `freq_drift.py` | `.cu8` con portadora (CW) | Frecuencia frente al tiempo, error en ppm y deriva. Con `--calibrate`, el error del propio RTL-SDR | Deriva del transmisor y calibración del receptor |
| `fsk_demod.py` | `.cu8` | Tramas de `tx_node` decodificadas (sync, longitud, to/from/ctl, payload, CRC) | Leer los paquetes con el SDR |
| `vna_s1p_plot.py` | `.s1p` (Touchstone) | S11, ROE, carta de Smith, Z y pérdidas por desadaptación | Medir antenas con un VNA |
| `serial_logger.py` | puerto serie | Registro con marca de tiempo del PC | Guardar la salida de `tx_node` y `rx_node` |
| `per_report.py` | registro de `rx_node` | Paquetes perdidos (PER) y RSSI por transmisor | Calidad del enlace |
| `plot_mision.py` | `LOGnn.CSV` de la microSD o registro de la estación | PNG con altura, temperatura, aceleración y giro (o RSSI) | Datos de vuelo de `firmware/cansat_mision` |
| `link_budget.py` | parámetros | Balance de enlace | Cálculos |
| `synth_test_signal.py` | — | Capturas **sintéticas** (perfiles `1k2`, `55k`, `4k8`, dos TX, CW con deriva) | Probar los scripts sin hardware |
| `cansat_rf.py` | — | Funciones comunes | — |

## Autoprueba sin hardware

```powershell
python synth_test_signal.py ..\capturas_iq\synth_1k2.cu8 --preset 1k2 --f-tx 433920000 --fc 433670000
python fsk_demod.py ..\capturas_iq\synth_1k2.cu8 --bitrate 1200
python psd_analysis.py ..\capturas_iq\synth_1k2.cu8 --nominal 433920000 --max-hold
python synth_test_signal.py ..\capturas_iq\synth_cw.cu8 --cw --f-tx 433920000 --ppm-error 12 --drift-hz-per-s 3
python freq_drift.py ..\capturas_iq\synth_cw.cu8 --nominal 433920000
```

## Convención de frecuencia

`f_real = f_mostrada · (1 + rx_ppm·1e-6)`.

El `rx_ppm` se obtiene así: se graba con el RTL-SDR una señal de frecuencia conocida y se pasa por `freq_drift.py --calibrate`. Después se usa con `--rx-ppm` o en el campo `rx_ppm_correction` del JSON. Si capturas con `rtl_sdr -p <ppm>`, deja `rx_ppm` = 0.

</div>
