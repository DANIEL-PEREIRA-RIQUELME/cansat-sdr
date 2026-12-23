# Resultados reales de capturas IQ con GNU Radio (1-dic-2026)

Resultados generados con [`scripts/analizar_resiliencia.py`](../scripts/analizar_resiliencia.py) sobre capturas reales en bruto (`.cf32`, `2,4 MS/s`, `complex64`, AGC desactivado) grabadas con **GNU Radio 3.10.12 (`SoapyRTLSDR`)** recibiendo con antena monopolo de 17,3 cm las dos placas redondas CanSat (**Placa A = `COM6`**, **Placa B = `COM5`**).

> El análisis técnico completo —incluyendo el detalle de la modulación, la interpretación de las curvas PSD y todos los resultados— está en el informe profesional [**`informe_resiliencia.pdf`**](../informe_resiliencia.pdf). Los binarios `.cf32` (0,88–1,84 GB) se conservan en local en `pruebas_resiliencia/capturas_iq/` y se excluyen de GitHub.

---

## 1. Saturación del RTL-SDR a `15 dB` frente a operación lineal a `0 dB`

| Condición de banco (`0 dBm` TX, mesa < 1 m) | `clipping_ratio` (`|I|,|Q| > 0,98`) | Suelo de ruido (`mean`) y SNR | Efecto en el espectro | Estado |
|---|---|---|---|---|
| **Ganancia manual `15 dB`** (`R01`, `R09C`) | `7,12e-2` a `8,52e-1` por paso (`2,82e-1` / `7,43e-1` globales) | Ruido `−71,8` a `−54,6 dBFS/bin`; SNR `29,8–60,4 dB` | Réplicas espurias por recorte del ADC, ensanchamiento artificial del OBW (p. ej. `R01 S1`: `198` vs `105,5 kHz`) | `FAIL_SATURATION` |
| **Ganancia manual `0 dB`** (`R01`, `R09B`) | **`0,00e+0` (`R01`)** / **`2,36e-4` (`R09B`)** | Ruido `−75,6` a `−74,2 dBFS/bin`; **SNR `48,1–62,3 dB`** | Cero réplicas espurias; espectros limpios con lóbulos reales de FSK y GFSK | **`OVERALL: PASS`** |

> En `R09C` a `gain = 0 dB` con ambos transmisores en banda estrecha (`4k8`, ciclo combinado `87 %`), la superposición puntual de ambas envolventes supera `0,98` (`clip = 2,39e-2` global, `3,31e-2` en `S0`): para pruebas duales `4k8` de alto ciclo en mesa conviene bajar la potencia a **`−2 dBm`** o separar las antenas 2–3 m.

---

## 2. Resumen de resultados verificados (cifras exactas de los `*_resumen.json`)

### A. `R01` — Escalera de ancho de banda (1 TX, `COM6`, `gain = 0 dB`) — **`OVERALL: PASS`**
- **Carpeta:** [`20261201_120200_R01_bw_max_lineal_fc433820k_fs2400k_g0/`](20261201_120200_R01_bw_max_lineal_fc433820k_fs2400k_g0/) · [`R01_informe.md`](20261201_120200_R01_bw_max_lineal_fc433820k_fs2400k_g0/R01_informe.md)
- **Captura:** `182 400 000` muestras (`76,00 s`, 0 pérdidas), `clipping = 0,000e+00`, SNR `48,1–62,3 dB`.
- **OBW 99 % medido frente a Carson $2(F_{\text{dev}} + BR/2)$:**
  - `S0` (`4,8k / 5k` GFSK BT 0,5): **14,1 kHz** vs Carson 14,8 kHz (`×0,95` — el filtro gaussiano suprime lóbulos laterales)
  - `S1` (`1,2k / 50k` FSK): **105,5 kHz** vs Carson 101,2 kHz (`×1,04`)
  - `S2` (`55,5k / 50k` FSK): **216,8 kHz** vs Carson 155,6 kHz (`×1,39`)
  - `S3` (`100k / 100k` FSK): **418,4 kHz** vs Carson 300,0 kHz (`×1,39`)
  - `S4` (`150k / 150k` FSK): **612,9 kHz** vs Carson 450,0 kHz (`×1,36`)
  - `S5` (`250k / 250k` FSK): **1027,7 kHz** vs Carson 750,0 kHz (`×1,37`)
  - `S6` (`300k / 300k` FSK): **1197,7 kHz** vs Carson 900,0 kHz (`×1,33` — en FSK rectangular con $h \approx 2$, los lóbulos laterales hacen que el OBW 99 % supere en un 33–39 % la regla de Carson)

### B. `R09B` — «Cruce en X» con colisión frontal (2 TX simultáneos `COM6` + `COM5`, `gain = 0 dB`) — **`OVERALL: PASS`**
- **Carpeta:** [`20261201_120321_R09B_cruce_x_lineal_fc433850k_fs2400k_g0/`](20261201_120321_R09B_cruce_x_lineal_fc433850k_fs2400k_g0/) · [`R09B_informe.md`](20261201_120321_R09B_cruce_x_lineal_fc433850k_fs2400k_g0/R09B_informe.md)
- **Captura:** `230 400 000` muestras (`96,00 s`, 0 pérdidas), `clipping = 2,36e-4` (`PASS` en los 9 escalones), SNR `56,7–60,9 dB`.
- **Pendientes:** **TX-A `+100,0 kHz/tramo`**, **TX-B `−99,9 kHz/tramo`**, error relativo máximo **`+1,35 kHz`** (en pasos sin solape parcial).
- **Desvío combinado (cristal + RTL-SDR):** `−24,29 kHz` (`−56,0 ppm`) en Placa A y `−24,89 kHz` (`−57,4 ppm`) en Placa B; diferencia entre cristales `≈ 0,6 ± 0,9 kHz` (dentro de la dispersión del estimador por paso).
- **Colisión frontal en `S4` (`433,92 MHz`):** la envolvente conjunta OBW 99 % se contrae simétricamente: `975,0 → 774,6 → 574,2 → 375,0 → 203,9 (choque) → 376,2 → 574,2 → 775,8 → 976,2 kHz`.

### C. `R09C` — *Frequency Hopping* rápido pseudoaleatorio (2 TX simultáneos `COM6` + `COM5`)
- **Secuencia determinista:** LFSR de Galois de 16 bits (`0xB400`, semilla `0xACE1`), 8 canales (`433,52–434,22 MHz`, paso `100 kHz`), 200 saltos en `40 s`. En los 200 saltos, el canal 4 (`433,92 MHz`) coincide deterministamente **34/200 veces (`17,0 %`)** (media asintótica `1/8 = 12,5 %`).
- **Captura a `gain = 0 dB`** ([`20261201_120848_R09C_fhss_lineal_fc433850k_fs2400k_g0/`](20261201_120848_R09C_fhss_lineal_fc433850k_fs2400k_g0/)): válida espectralmente (SNR `56,0 dB`, envolvente conjunta de los 8 canales `710,2 kHz`, `27/167 = 16,2 %` colisiones de canal); la grabación arrancó `6,5 s` tarde (`167/200` saltos) y con desalineación temporal de los eventos `HOP` (tasa de seguimiento `18,6 %` no representativa del hardware; **veredicto automático del JSON: `FAIL`**).
- **Captura a `gain = 15 dB`** ([`20261201_114720_R09C_fhss_rapido_fc433850k_fs2400k_g15/`](20261201_114720_R09C_fhss_rapido_fc433850k_fs2400k_g15/)): saturada (`clip = 7,43e-1` global), pero temporalmente alineada: **200/200 saltos capturados** y **100,0 % de acierto sobre los 166 saltos sin colisión** (34/200 en canal 4).

### D. Referencia diagnóstica de saturación (`gain = 15 dB`)
- Se conserva [`20261201_114352_R01_bw_max_fc433820k_fs2400k_g15/`](20261201_114352_R01_bw_max_fc433820k_fs2400k_g15/) como comparativa directa antes/después del recorte del ADC en `R01`.
