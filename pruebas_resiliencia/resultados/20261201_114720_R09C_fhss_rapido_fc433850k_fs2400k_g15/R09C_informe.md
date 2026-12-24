<div align="justify">

# Resilience capture analysis - R09C

- **File:** `20261201_114720_R09C_fhss_rapido_fc433850k_fs2400k_g15.cf32`
- **fc / fs / gain:** 433.8500 MHz / 2.4000 MS/s / 15.0 dB
- **Samples / duration:** 110,400,000 / 46.00 s
- **Analysis:** nfft 2048, RBW 1.76 kHz, waterfall row 199.7 ms (max-hold of 234 frames), step window = [start + 0.4 s, end - 0.3 s]
- **Time alignment:** events.t_iq_s
- **Overall clipping ratio:** 7.428e-01 (FAIL_SATURATION)
- **OVERALL VERDICT: FAIL**


## Checks

| Check | Status | Detail |
|---|---|---|
| Sample count vs expected duration | **PASS** | 110,400,000 samples vs 110,400,000 expected (0.000 % deviation) |
| No zero-filled dropouts / non-finite samples | **PASS** | 0 exact-zero samples, longest zero run 0 samples (0.00 ms), 0 rows with runs >= 32, 0 non-finite floats |
| Event-to-IQ time alignment | **PASS** | events.t_iq_s |
| ADC linearity (overall clipping ratio) | **FAIL_SATURATION** | 7.428e-01 of samples with /I/ or /Q/ > 0.98 |
| ADC clipping step S0 | **FAIL_SATURATION** | 8.517e-01 |
| Step-to-step relative frequency accuracy (+-15 kHz) | **PASS** | 1 measurements, worst +0.00 kHz (S0 TX-A) |
| Combined crystal + RTL-SDR offset TX-A | **INFO** | -26.41 kHz = -60.9 ppm at 433.92 MHz (constant across steps expected) |
| Hop tracking (detected within +-15 kHz, non-collision hops) | **PASS** | 200 hops in capture, hit rate 100.0 % |
| Hops colliding with the static transmitter | **INFO** | 34/200 = 17.0 % (R09C design: 1/8 = 12.5 %) |

## Per-step metrics

| Step | Window [s] | Configuration | Peak [MHz] | Peak [dBFS] | Noise [dBFS/bin] | SNR [dB] | OBW 99 % [kHz] | -20 dB BW [kHz] | Carson [kHz] | Clipping | Duty |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 2.6-41.9 | A: GFSK BT0.5 433.920 BR4.8k/fd5k +0dBm / B: GFSK BT0.5 433.920 BR4.8k/fd5k +0dBm HOP | 433.8893 | 1.4 | -54.6 | 35.1 | 1367.6 | 713.7 | 14.8 | 8.5e-01 (FAIL_SATURATION) | 86 % |

## Per-transmitter frequency tracking

| Step | TX | Expected [MHz] | Measured [MHz] | Error [kHz] | Rel. error [kHz] | Overlap | Estimator |
|---|---|---|---|---|---|---|---|
| S0 | A | 433.9200 | 433.8936 | -26.41 | +0.00 | clear | tones |

## Hops

- Hops in capture: 200 / 200
- Hit rate (non-collision): 100.0 %
- Collisions with static TX: 34
- Offsets: TX-B -30.95 kHz

## Figures

### waterfall

![waterfall](R09C_waterfall.png)

### psd

![psd](R09C_psd_tramos.png)

### verification

![verification](R09C_verificacion_trayectoria.png)

</div>
