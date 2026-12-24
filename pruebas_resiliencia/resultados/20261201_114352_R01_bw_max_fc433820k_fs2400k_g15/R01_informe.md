<div align="justify">

# Resilience capture analysis - R01

- **File:** `20261201_114352_R01_bw_max_fc433820k_fs2400k_g15.cf32`
- **fc / fs / gain:** 433.8200 MHz / 2.4000 MS/s / 15.0 dB
- **Samples / duration:** 182,400,000 / 76.00 s
- **Analysis:** nfft 2048, RBW 1.76 kHz, waterfall row 199.7 ms (max-hold of 234 frames), step window = [start + 0.4 s, end - 0.3 s]
- **Time alignment:** events.t_iq_s
- **Overall clipping ratio:** 2.817e-01 (FAIL_SATURATION)
- **OVERALL VERDICT: FAIL**


## Checks

| Check | Status | Detail |
|---|---|---|
| Sample count vs expected duration | **PASS** | 182,400,000 samples vs 182,400,000 expected (0.000 % deviation) |
| No zero-filled dropouts / non-finite samples | **PASS** | 0 exact-zero samples, longest zero run 0 samples (0.00 ms), 0 rows with runs >= 32, 0 non-finite floats |
| Event-to-IQ time alignment | **PASS** | events.t_iq_s |
| ADC linearity (overall clipping ratio) | **FAIL_SATURATION** | 2.817e-01 of samples with /I/ or /Q/ > 0.98 |
| ADC clipping step S0 | **FAIL_SATURATION** | 6.848e-01 |
| ADC clipping step S1 | **FAIL_SATURATION** | 8.204e-01 |
| ADC clipping step S2 | **FAIL_SATURATION** | 1.790e-01 |
| ADC clipping step S3 | **FAIL_SATURATION** | 1.669e-01 |
| ADC clipping step S4 | **FAIL_SATURATION** | 1.353e-01 |
| ADC clipping step S5 | **FAIL_SATURATION** | 8.345e-02 |
| ADC clipping step S6 | **FAIL_SATURATION** | 7.119e-02 |
| Step-to-step relative frequency accuracy (+-15 kHz) | **PASS** | 7 measurements, worst +4.63 kHz (S6 TX-A) |
| Combined crystal + RTL-SDR offset TX-A | **INFO** | -23.43 kHz = -54.0 ppm at 433.92 MHz (constant across steps expected) |
| R01 OBW 99 % increases along the Carson staircase | **PASS** | S0:14k -> S1:198k -> S2:257k -> S3:442k -> S4:666k -> S5:1129k -> S6:1293k |
| R01 widest step (300k/300k) OBW 99 % > 500 kHz | **PASS** | S6: OBW 1293 kHz vs Carson 900 kHz |

## Per-step metrics

| Step | Window [s] | Configuration | Peak [MHz] | Peak [dBFS] | Noise [dBFS/bin] | SNR [dB] | OBW 99 % [kHz] | -20 dB BW [kHz] | Carson [kHz] | Clipping | Duty |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 2.8-12.2 | GFSK BT0.5 433.920 BR4.8k/fd5k +0dBm | 433.8968 | 1.4 | -69.0 | 58.5 | 14.1 | 16.4 | 14.8 | 6.8e-01 (FAIL_SATURATION) | 69 % |
| S1 | 12.9-22.2 | FSK 433.920 BR1.2k/fd50k +0dBm | 433.9436 | 1.3 | -71.8 | 60.4 | 198.0 | 199.2 | 101.2 | 8.2e-01 (FAIL_SATURATION) | 82 % |
| S2 | 22.9-32.2 | FSK 433.920 BR55.55k/fd50k +0dBm | 433.9488 | -2.1 | -66.5 | 50.0 | 256.6 | 240.2 | 155.6 | 1.8e-01 (FAIL_SATURATION) | 19 % |
| S3 | 32.9-42.3 | FSK 433.920 BR100k/fd100k +0dBm | 433.9936 | -2.4 | -66.2 | 49.4 | 441.8 | 403.1 | 300.0 | 1.7e-01 (FAIL_SATURATION) | 19 % |
| S4 | 43.0-52.3 | FSK 433.920 BR150k/fd150k +0dBm | 434.0439 | -4.1 | -62.3 | 42.0 | 665.6 | 604.7 | 450.0 | 1.4e-01 (FAIL_SATURATION) | 17 % |
| S5 | 53.0-62.3 | FSK 433.920 BR250k/fd250k +0dBm | 434.1437 | -8.9 | -56.6 | 29.8 | 1128.5 | 1607.8 | 750.0 | 8.3e-02 (FAIL_SATURATION) | 11 % |
| S6 | 63.0-72.3 | FSK 433.920 BR300k/fd300k +0dBm | 434.1932 | -5.5 | -56.0 | 31.8 | 1292.6 | 2110.5 | 900.0 | 7.1e-02 (FAIL_SATURATION) | 10 % |

## Per-transmitter frequency tracking

| Step | TX | Expected [MHz] | Measured [MHz] | Error [kHz] | Rel. error [kHz] | Overlap | Estimator |
|---|---|---|---|---|---|---|---|
| S0 | A | 433.9200 | 433.8937 | -26.28 | -2.84 | clear | centroid |
| S1 | A | 433.9200 | 433.8948 | -25.23 | -1.80 | clear | centroid |
| S2 | A | 433.9200 | 433.8946 | -25.45 | -2.01 | clear | centroid |
| S3 | A | 433.9200 | 433.8948 | -25.25 | -1.81 | clear | centroid |
| S4 | A | 433.9200 | 433.8985 | -21.51 | +1.92 | clear | centroid |
| S5 | A | 433.9200 | 433.8992 | -20.81 | +2.63 | clear | centroid |
| S6 | A | 433.9200 | 433.9012 | -18.80 | +4.63 | clear | centroid |

## Figures

### waterfall

![waterfall](R01_waterfall.png)

### psd

![psd](R01_psd_tramos.png)

### verification

![verification](R01_verificacion_carson.png)

</div>
