<div align="justify">

# Resilience capture analysis - R01

- **File:** `20261201_120200_R01_bw_max_lineal_fc433820k_fs2400k_g0.cf32`
- **fc / fs / gain:** 433.8200 MHz / 2.4000 MS/s / 0.0 dB
- **Samples / duration:** 182,400,000 / 76.00 s
- **Analysis:** nfft 2048, RBW 1.76 kHz, waterfall row 199.7 ms (max-hold of 234 frames), step window = [start + 0.4 s, end - 0.3 s]
- **Time alignment:** events.t_iq_s
- **Overall clipping ratio:** 0.000e+00 (PASS)
- **OVERALL VERDICT: PASS**


## Checks

| Check | Status | Detail |
|---|---|---|
| Sample count vs expected duration | **PASS** | 182,400,000 samples vs 182,400,000 expected (0.000 % deviation) |
| No zero-filled dropouts / non-finite samples | **PASS** | 0 exact-zero samples, longest zero run 0 samples (0.00 ms), 0 rows with runs >= 32, 0 non-finite floats |
| Event-to-IQ time alignment | **PASS** | events.t_iq_s |
| ADC linearity (overall clipping ratio) | **PASS** | 0.000e+00 of samples with /I/ or /Q/ > 0.98 |
| ADC clipping step S0 | **PASS** | 0.000e+00 |
| ADC clipping step S1 | **PASS** | 0.000e+00 |
| ADC clipping step S2 | **PASS** | 0.000e+00 |
| ADC clipping step S3 | **PASS** | 0.000e+00 |
| ADC clipping step S4 | **PASS** | 0.000e+00 |
| ADC clipping step S5 | **PASS** | 0.000e+00 |
| ADC clipping step S6 | **PASS** | 0.000e+00 |
| Step-to-step relative frequency accuracy (+-15 kHz; wideband scaled) | **PASS** | 7 measurements, worst -16.16 kHz (S6 TX-A, tol +-18 kHz) |
| Combined crystal + RTL-SDR offset TX-A | **INFO** | -29.34 kHz = -67.6 ppm at 433.92 MHz (constant across steps expected) |
| R01 OBW 99 % increases along the Carson staircase | **PASS** | S0:14k -> S1:105k -> S2:217k -> S3:418k -> S4:613k -> S5:1028k -> S6:1198k |
| R01 widest step (300k/300k) OBW 99 % > 500 kHz | **PASS** | S6: OBW 1198 kHz vs Carson 900 kHz |

## Per-step metrics

| Step | Window [s] | Configuration | Peak [MHz] | Peak [dBFS] | Noise [dBFS/bin] | SNR [dB] | OBW 99 % [kHz] | -20 dB BW [kHz] | Carson [kHz] | Clipping | Duty |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 2.8-12.2 | GFSK BT0.5 433.920 BR4.8k/fd5k +0dBm | 433.8973 | -3.6 | -75.6 | 62.3 | 14.1 | 16.4 | 14.8 | 0.0e+00 (PASS) | 69 % |
| S1 | 12.9-22.2 | FSK 433.920 BR1.2k/fd50k +0dBm | 433.9428 | -3.9 | -75.6 | 62.0 | 105.5 | 107.8 | 101.2 | 0.0e+00 (PASS) | 82 % |
| S2 | 22.9-32.2 | FSK 433.920 BR55.55k/fd50k +0dBm | 433.9471 | -8.4 | -75.5 | 57.3 | 216.8 | 185.2 | 155.6 | 0.0e+00 (PASS) | 19 % |
| S3 | 32.9-42.3 | FSK 433.920 BR100k/fd100k +0dBm | 433.9931 | -7.9 | -75.4 | 57.8 | 418.4 | 403.1 | 300.0 | 0.0e+00 (PASS) | 19 % |
| S4 | 43.0-52.3 | FSK 433.920 BR150k/fd150k +0dBm | 434.0436 | -10.7 | -75.4 | 55.0 | 612.9 | 605.9 | 450.0 | 0.0e+00 (PASS) | 16 % |
| S5 | 53.0-62.4 | FSK 433.920 BR250k/fd250k +0dBm | 434.1436 | -15.0 | -75.1 | 49.4 | 1027.7 | 1005.5 | 750.0 | 0.0e+00 (PASS) | 11 % |
| S6 | 63.0-72.4 | FSK 433.920 BR300k/fd300k +0dBm | 434.1928 | -12.1 | -74.2 | 48.1 | 1197.7 | 1203.5 | 900.0 | 0.0e+00 (PASS) | 10 % |

## Per-transmitter frequency tracking

| Step | TX | Expected [MHz] | Measured [MHz] | Error [kHz] | Rel. error [kHz] | Overlap | Estimator |
|---|---|---|---|---|---|---|---|
| S0 | A | 433.9200 | 433.8929 | -27.14 | +2.19 | clear | centroid |
| S1 | A | 433.9200 | 433.8925 | -27.53 | +1.81 | clear | centroid |
| S2 | A | 433.9200 | 433.8926 | -27.39 | +1.94 | clear | centroid |
| S3 | A | 433.9200 | 433.8888 | -31.22 | -1.89 | clear | centroid |
| S4 | A | 433.9200 | 433.8855 | -34.55 | -5.21 | clear | centroid |
| S5 | A | 433.9200 | 433.8775 | -42.45 | -13.12 | clear | centroid |
| S6 | A | 433.9200 | 433.8745 | -45.50 | -16.16 | clear | centroid |

## Figures

### waterfall

![waterfall](R01_waterfall.png)

### psd

![psd](R01_psd_tramos.png)

### verification

![verification](R01_verificacion_carson.png)

</div>
