<div align="justify">

# Resilience capture analysis - R09B

- **File:** `20261201_120321_R09B_cruce_x_lineal_fc433850k_fs2400k_g0.cf32`
- **fc / fs / gain:** 433.8500 MHz / 2.4000 MS/s / 0.0 dB
- **Samples / duration:** 230,400,000 / 96.00 s
- **Analysis:** nfft 2048, RBW 1.76 kHz, waterfall row 199.7 ms (max-hold of 234 frames), step window = [start + 0.4 s, end - 0.3 s]
- **Time alignment:** events.t_iq_s
- **Overall clipping ratio:** 2.361e-04 (PASS)
- **OVERALL VERDICT: PASS**


## Checks

| Check | Status | Detail |
|---|---|---|
| Sample count vs expected duration | **PASS** | 230,400,000 samples vs 230,400,000 expected (0.000 % deviation) |
| No zero-filled dropouts / non-finite samples | **PASS** | 0 exact-zero samples, longest zero run 0 samples (0.00 ms), 0 rows with runs >= 32, 0 non-finite floats |
| Event-to-IQ time alignment | **PASS** | events.t_iq_s |
| ADC linearity (overall clipping ratio) | **PASS** | 2.361e-04 of samples with /I/ or /Q/ > 0.98 |
| ADC clipping step S0 | **PASS** | 0.000e+00 |
| ADC clipping step S1 | **PASS** | 2.145e-04 |
| ADC clipping step S2 | **PASS** | 3.961e-04 |
| ADC clipping step S3 | **PASS** | 5.206e-04 |
| ADC clipping step S4 | **PASS** | 6.218e-04 |
| ADC clipping step S5 | **PASS** | 4.013e-04 |
| ADC clipping step S6 | **PASS** | 1.520e-04 |
| ADC clipping step S7 | **PASS** | 9.063e-05 |
| ADC clipping step S8 | **PASS** | 8.846e-06 |
| Step-to-step relative frequency accuracy (+-15 kHz; wideband scaled) | **PASS** | 14 measurements, worst +1.35 kHz (S4 TX-B, tol +-15 kHz) |
| Combined crystal + RTL-SDR offset TX-A | **INFO** | -24.29 kHz = -56.0 ppm at 433.92 MHz (constant across steps expected) |
| Combined crystal + RTL-SDR offset TX-B | **INFO** | -24.89 kHz = -57.4 ppm at 433.92 MHz (constant across steps expected) |
| R09B TX-A sweeps upward (+100 kHz/step) | **PASS** | measured +100.0 kHz/step vs expected +100 (7 non-overlapped steps) |
| R09B TX-B sweeps downward (-100 kHz/step) | **PASS** | measured -99.9 kHz/step vs expected -100 (7 non-overlapped steps) |
| R09B collision on a single channel at S4 | **PASS** | centroid 433.8965 MHz, blind peak 433.8488 MHz; expected ~433.8954 MHz (433.92 + offset -24.6 kHz) |
| R09B two signals resolved when >= 400 kHz apart | **PASS** | 6/6 steps with 2 blind peaks |

## Per-step metrics

| Step | Window [s] | Configuration | Peak [MHz] | Peak [dBFS] | Noise [dBFS/bin] | SNR [dB] | OBW 99 % [kHz] | -20 dB BW [kHz] | Carson [kHz] | Clipping | Duty |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 2.8-12.1 | A: FSK 433.520 BR55.55k/fd50k +0dBm / B: FSK 434.320 BR55.55k/fd50k +0dBm | 434.2396 | -8.6 | -75.4 | 56.9 | 975.0 | 972.7 | 155.6 | 0.0e+00 (PASS) | 16 % |
| S1 | 12.8-22.1 | A: FSK 433.620 BR55.55k/fd50k +0dBm / B: FSK 434.220 BR55.55k/fd50k +0dBm | 433.5400 | -7.4 | -75.5 | 57.9 | 774.6 | 778.1 | 155.6 | 2.1e-04 (PASS) | 16 % |
| S2 | 22.8-32.1 | A: FSK 433.720 BR55.55k/fd50k +0dBm / B: FSK 434.120 BR55.55k/fd50k +0dBm | 434.0398 | -7.6 | -75.5 | 57.3 | 574.2 | 571.9 | 155.6 | 4.0e-04 (PASS) | 16 % |
| S3 | 32.8-42.1 | A: FSK 433.820 BR55.55k/fd50k +0dBm / B: FSK 434.020 BR55.55k/fd50k +0dBm | 433.9399 | -7.3 | -75.4 | 58.2 | 375.0 | 371.5 | 155.6 | 5.2e-04 (PASS) | 16 % |
| S4 | 42.8-52.1 | A: FSK 433.920 BR55.55k/fd50k +0dBm / B: FSK 433.920 BR55.55k/fd50k +0dBm | 433.8401 | -4.9 | -75.5 | 60.9 | 203.9 | 174.6 | 155.6 | 6.2e-04 (PASS) | 16 % |
| S5 | 52.8-62.1 | A: FSK 434.020 BR55.55k/fd50k +0dBm / B: FSK 433.820 BR55.55k/fd50k +0dBm | 433.9403 | -7.4 | -75.5 | 58.3 | 376.2 | 373.8 | 155.6 | 4.0e-04 (PASS) | 17 % |
| S6 | 62.8-72.1 | A: FSK 434.120 BR55.55k/fd50k +0dBm / B: FSK 433.720 BR55.55k/fd50k +0dBm | 434.0404 | -7.7 | -75.5 | 58.0 | 574.2 | 576.6 | 155.6 | 1.5e-04 (PASS) | 17 % |
| S7 | 72.8-82.1 | A: FSK 434.220 BR55.55k/fd50k +0dBm / B: FSK 433.620 BR55.55k/fd50k +0dBm | 433.5401 | -8.6 | -75.4 | 56.7 | 775.8 | 772.3 | 155.6 | 9.1e-05 (PASS) | 16 % |
| S8 | 82.8-92.1 | A: FSK 434.320 BR55.55k/fd50k +0dBm / B: FSK 433.520 BR55.55k/fd50k +0dBm | 433.4402 | -8.1 | -75.5 | 57.4 | 976.2 | 973.8 | 155.6 | 8.8e-06 (PASS) | 17 % |

## Per-transmitter frequency tracking

| Step | TX | Expected [MHz] | Measured [MHz] | Error [kHz] | Rel. error [kHz] | Overlap | Estimator |
|---|---|---|---|---|---|---|---|
| S0 | A | 433.5200 | 433.4952 | -24.83 | -0.54 | clear | tones |
| S0 | B | 434.3200 | 434.2950 | -25.02 | -0.13 | clear | tones |
| S1 | A | 433.6200 | 433.5961 | -23.92 | +0.37 | clear | tones |
| S1 | B | 434.2200 | 434.1945 | -25.54 | -0.65 | clear | tones |
| S2 | A | 433.7200 | 433.6960 | -23.99 | +0.30 | clear | tones |
| S2 | B | 434.1200 | 434.0943 | -25.75 | -0.86 | clear | tones |
| S3 | A | 433.8200 | 433.7896 | -30.39 | -6.10 | partial | tones |
| S3 | B | 434.0200 | 433.9951 | -24.90 | -0.01 | partial | tones |
| S4 | A | 433.9200 | 433.8965 | -23.54 | +0.75 | cochannel | tones |
| S4 | B | 433.9200 | 433.8965 | -23.54 | +1.35 | cochannel | tones |
| S5 | A | 434.0200 | 433.9957 | -24.32 | -0.03 | partial | tones |
| S5 | B | 433.8200 | 433.7890 | -31.05 | -6.16 | partial | tones |
| S6 | A | 434.1200 | 434.0965 | -23.48 | +0.81 | clear | tones |
| S6 | B | 433.7200 | 433.6958 | -24.17 | +0.72 | clear | tones |
| S7 | A | 434.2200 | 434.1951 | -24.86 | -0.57 | clear | tones |
| S7 | B | 433.6200 | 433.5958 | -24.22 | +0.67 | clear | tones |
| S8 | A | 434.3200 | 434.2954 | -24.59 | -0.30 | clear | tones |
| S8 | B | 433.5200 | 433.4952 | -24.76 | +0.13 | clear | tones |

## Figures

### waterfall

![waterfall](R09B_waterfall.png)

### psd

![psd](R09B_psd_tramos.png)

### verification

![verification](R09B_verificacion_trayectoria.png)

</div>
