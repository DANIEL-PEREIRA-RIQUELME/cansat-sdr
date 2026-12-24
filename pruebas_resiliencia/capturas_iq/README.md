<div align="justify">

# Capturas IQ en bruto (`capturas_iq/`)

Esta carpeta almacena **en local** los archivos de muestras IQ sin procesar grabados desde GNU Radio (`.cf32`) o `rtl_sdr` (`.cu8`), junto con sus archivos de metadatos `.json` (pequeños).

> **Política de Git:** Todos los archivos binarios IQ (`*.cf32`, `*.cu8`, `*.cs8`, `*.c64`, `*.cf64`, `*.raw`, `*.iq`, `*.fc32`, `*.sc16`, `*.cs16`, `*.cu16`, `*.cs32`, `*.complex*`, `*.bin`, `*.dat`, `*.sigmf-data`, `*.wav`) y el contenido de esta carpeta están **excluidos en `.gitignore`** para no subir gigabytes al repositorio de GitHub.

## Convención de nombres (UTC, unificada entre GNU Radio y `orquestador_tx.py`)

```text
YYYYMMDD_HHMMSS_<ETIQUETA>_fc<kHz>k_fs2400k_g<dB>.cf32
```

Ejemplos:
- `20261201_120000_R00_bringup_tx2_fc433820k_fs2400k_g0.cf32`
- `20261201_121500_R01_escalera_bw_max_fc433820k_fs2400k_g0.cf32`
- `20261201_130000_R09A_fhss_colision_fc433850k_fs2400k_g0.cf32`

## Compatibilidad con `pruebas_resiliencia/analisis/`

El módulo [`pruebas_resiliencia/analisis/cansat_rf.py`](../analisis/cansat_rf.py) soporta de forma nativa los `.cf32` (`complex64`, 8 bytes/muestra) generados por GNU Radio y lee automáticamente `center_freq_hz`, `sample_rate` y `rx_ppm_correction` del archivo `<archivo>.cf32.json` generado por `scripts/orquestador_tx.py` (dejando el diccionario completo, incluidas `events` con `t_iq_s` y `hops`, accesible en `cap.meta` para trocear tramos de 10 s con `skip_seconds`/`max_seconds` en scripts de análisis).

</div>
