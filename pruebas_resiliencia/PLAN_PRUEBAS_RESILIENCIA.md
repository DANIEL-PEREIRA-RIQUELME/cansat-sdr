<div align="justify">

# Plan de Pruebas de Resiliencia y Caracterización RF (1 y 2 Transmisores RFM69HW + SDR 2,4 MHz)

> **Proyecto:** CanSat SDR — GranaSAT (UGR) / ESERO España 2026/27  
> **Hardware TX:** 1 o 2 placas redondas independientes (Arduino Pro Mini 3,3 V / 8 MHz + HopeRF RFM69HW / SX1231H a 433 MHz + antena monopolo $`\lambda/4`$ de 17,3 cm + adaptador USB FT232RL)  
> **Hardware RX:** Receptor RTL-SDR (ancho de banda instantáneo **2,4 MS/s ≈ 2,4 MHz**, ganancia manual) + antena monopolo, grabando **muestras IQ en bruto (`.cf32`)** desde **GNU Radio** sin demodulación ni decodificación en vivo.

---

## 1. Marco técnico, límites físicos y normativa

### 1.1 Capacidades reales del transmisor RFM69HW (SX1231H)

Para diseñar pruebas ingeniosas y que aprovechen al máximo el ancho de banda de **2,4 MHz** del RTL-SDR, conviene partir de los límites reales del chip SX1231H (ver `kit/rfm69hw/SX1231H_Semtech_datasheet.pdf` y `kit/rfm69hw/guia_radio/`):

| Parámetro | Registro SX1231H | Rango soportado | Notas para las pruebas |
|---|---|---|---|
| **Frecuencia portadora** | `RegFrf` (`0x07–0x09`) | 424–510 MHz (banda SRD EU: **433,050–434,790 MHz**, ancho 1,74 MHz) | Paso de sintetizador $`F_{\text{STEP}} = 32\,\text{MHz} / 2^{19} = 61{,}035\,\text{Hz}`$. La banda SRD completa (1,74 MHz) cabe íntegra dentro del espectro de **2,4 MHz** del RTL-SDR centrado en **433,92 MHz** (o desplazado a **433,82 MHz** para alejar el *DC spike* del canal central). |
| **Modulación** | `RegDataModul` (`0x02`) | **FSK**, **GFSK** ($`BT \in \{1{,}0;\, 0{,}5;\, 0{,}3\}`$), **OOK** (con filtro $`f_c = BR`$ o $`2BR`$) | FSK/GFSK modula el PLL $`\Sigma\Delta`$ (envolvente constante); OOK conmuta el PA (envolvente variable, máximo 32,768 kbit/s). |
| **Velocidad de bit ($`BR`$)** | `RegBitrate` (`0x03–0x04`) | 1,2–**300 kbit/s** (FSK/GFSK); hasta 32,768 kbit/s (OOK) | $`BR = 32\,\text{MHz} / \text{RegBitrate}`$. |
| **Desviación ($`F_{\text{dev}}`$)** | `RegFdev` (`0x05–0x06`) | 600 Hz–**300 kHz** | Restricción del sintetizador: $`F_{\text{dev}} + BR/2 \le 500\,\text{kHz}`$. Por regla de Carson, $`B_{\text{Carson}} \approx 2(F_{\text{dev}} + BR/2)`$ puede alcanzar **~900 kHz–1,0 MHz** en un solo transmisor. |
| **Codificación DC-free** | `RegPacketConfig1` (`0x37`, bits 6:5) | Ninguna (`00`), **Manchester** (`01`), **Whitening** PN9 (`10`) | Cambia drásticamente la densidad espectral: con payloads repetitivos sin blanqueo aparecen líneas espectrales discretas; con *whitening* el espectro se vuelve plano y tipo ruido. |
| **Rampa del PA** | `RegPaRamp` (`0x12`, bits 3:0) | **3,4 ms** (`0x00`) hasta **10 µs** (`0x0F`); defecto `0x09` (40 µs) | Una rampa ultrarrápida (10 µs) provoca salpicaduras espectrales (*key-clicks* / *splatter*) visibles como destellos horizontales en el *waterfall*. |
| **Potencia de salida** | `RegPaLevel` (`0x11`) + `RegOcp` (`0x13`) | **−2 a +13 dBm** (PA1), **+14 a +17 dBm** (PA1+PA2), **+18 a +20 dBm** (alta potencia) | Salto físico de arquitectura PA1 → PA1+PA2 entre +13 y +14 dBm. |
| **Tiempo de salto PLL** | `RegOpMode` (`FS` → `TX`) | $`T_{\text{S,FS}} \approx 60\,\mu\text{s}`$, $`T_{\text{S,TX}} \approx 60\,\mu\text{s}`$ | Permite *frequency hopping* (FHSS) ágil entre paquetes a decenas de saltos por segundo sin problema. |

### 1.2 Reglas de seguridad eléctrica, RF y normativa (IMPRESCINDIBLE)

1. **Nunca transmitir sin antena conectada** (monopolo $`\lambda/4`$ de 17,3 cm o carga de 50 Ω): la potencia reflejada puede dañar la etapa `PA_BOOST` del RFM69HW.
2. **Alimentación por USB FT232RL (3,3 V):** el regulador interno del FT232RL entrega ~50 mA continuos.
   - A **−2…+5 dBm** el conjunto Pro Mini + RFM69HW consume ~25–35 mA → seguro en USB.
   - A **+10…+13 dBm** (~45–60 mA en pico) conviene vigilar `vcc_mV` en la telemetría (el firmware lo registra en cada trama).
   - Por encima de **+13 dBm** (hasta 95 mA a +17 dBm y 130 mA a +20 dBm) usar fuente externa de 3,3 V / pilas, **no** el regulador del FT232RL, para evitar *brown-outs* o reinicios.
3. **Normativa europea SRD 433 MHz (ETSI EN 300 220-1 / CEPT ERC 70-03):**
   - **Banda permitida:** **433,050 – 434,790 MHz** (1,74 MHz). **Todas las portadoras y sus anchos de banda ocupados (Carson + margen de cristal) de las secuencias automáticas se mantienen dentro de esta banda** (`inBandBw()`).
   - **Potencia al aire:** máximo **+10 dBm ERP** con ciclo de trabajo $`\le 10\,\%`$ (medido en ventana de 1 hora según EN 300 220 $`\Rightarrow \le 360\;\text{s/h}`$), o **0 dBm (1 mW)** sin límite de ciclo de trabajo. Para pruebas de banco al aire en laboratorio, **0 dBm** es la referencia segura por defecto. Las secuencias con $`>+10\;\text{dBm}`$ (`R05H`, pasos altos de `R07B`) o CW continua $`>0\;\text{dBm}`$ (pasos finales de `R08`) deben hacerse preferentemente por cable con atenuación o controlando estrictamente el presupuesto horario de ciclo de trabajo.
   - **+18…+20 dBm:** solo sobre carga/atenuadores por cable y con ciclo de trabajo $`\le 1\,\%`$ (límite térmico del RFM69HW). El firmware bloquea $`>+13`$ dBm por defecto salvo desbloqueo explícito (`unlock`).
4. **Protección y linealidad del RTL-SDR:**
   - El RTL-SDR se satura por encima de unos **−30 dBm** en su entrada de antena y puede dañarse por encima de +10 dBm.
   - **Desactivar siempre el AGC del RTL-SDR** en GNU Radio (`gain_mode = manual`). Con 0 dBm a 1 m la señal recibida ronda −21 dBm (puede saturar): separa las antenas **3–5 m** o usa ganancia baja (**0–15 dB**) y verifica con `clipping_ratio()` que no hay recorte ADC. Si el AGC está activo, los escalones de potencia, colisiones y efecto captura quedan enmascarados.
5. **Peculiaridades críticas de la placa redonda (`CansatBoard.h`):**
   - **`D5` está unido en cobre a `RST` del Pro Mini:** ningún sketch debe configurar `D5` como salida en bajo.
   - **`P1.1`/`F6` (DTR) va a masa:** todos los sketches de esta carpeta incluyen `SoftBoot` (`!BOOT` a 38400 baudios) para poder recargar con `firmware/herramientas/cargar.py` sin pulsar reset manual.
   - **`DIO2` y `DIO0` no están cableados** en la placa redonda: la portadora continua funciona en frecuencia central $`f_0`$ (`cw on|off` en `tx_resiliencia` o `cw` en `prueba_rapida_tx2`) y la modulación de paquetes funciona por FIFO/SPI completo.
   - **Precisión de `vcc_mV`:** la referencia interna *bandgap* de 1,1 V del ATmega328P tiene tolerancia de $`\pm 10\,\%`$ (1,0–1,2 V), por lo que conviene interpretar `vcc_mV` sobre todo por su **caída relativa** entre reposo y TX (o calibrar la constante `1125300L` con multímetro por placa).

---

## 2. Estrategia de captura: por qué varios archivos IQ y cambios cada 10 s

En lugar de un único archivo gigante de varios gigabytes o decenas de micro-capturas sueltas:

- A **2,4 MS/s** en formato `complex64` (`.cf32`, nativo de GNU Radio File Sink y compatible directo con `pruebas_resiliencia/analisis/cansat_rf.py`):
  ```math
  \text{Tasa de disco} = 2{,}4\times 10^6 \;\text{muestras/s} \times 8\;\text{B/muestra} = \mathbf{19{,}2\;\text{MB/s}} \approx 1{,}15\;\text{GB/min}
  ```
- **Decisión óptima:** grabar **un archivo IQ `.cf32` por experimento** (duración típica **30 a 90 s** ⇒ **0,58 a 1,73 GB** por archivo), donde el firmware cambia automáticamente de estado **cada 10 segundos** (deja 2–3 s de silencio manual antes de pulsar Enter y al finalizar la prueba).
- **Ventajas:**
  1. En un solo *waterfall* de 60–90 s ves toda la evolución paramétrica a la vez (escaleras, cruces en X, ensanchamiento de banda, aparición de lóbulos).
  2. Cada tramo de 10 s contiene $`2{,}4\times 10^7`$ muestras (decenas o cientos de paquetes), suficiente para estadística de PSD, OBW 99 %, PER y demodulación *offline* sin sesgo.
  3. Cada archivo tiene su side-car `.cf32.json` con metadatos RF reales (tomados del `.grc.json` de GNU Radio) y las marcas temporales `EVT` + `t_iq_s` (offset en segundos desde el inicio de la grabación).

> **Truco anti-DC spike y anti-imagen IQ:**
> - **Pruebas en canal fijo (`R00`–`R05`, `R07`, `R10`–`R12`):** sintonizar el RTL-SDR en **$`f_c = 433{,}82\;\text{MHz}`$** (canal CanSat en +100 kHz, lejos del *DC spike*).
> - **Barridos y *hopping* (`R06`, `R06F`, `R09A`, `R09B`, `R09C`):** sintonizar en **$`f_c = 433{,}85\;\text{MHz}`$** (evita el *DC spike* en 433,92 MHz y rompe la simetría espejo de imágenes IQ en el «Cruce en X»).
> - **Batido e IM3 (`R08`):** sintonizar en **$`f_c = 433{,}70\;\text{MHz}`$** para separar por completo TX-A (433,82), TX-B (434,02), los productos IM3 (433,62 y 434,22) y las imágenes IQ del receptor (433,58 y 433,38 MHz).

---

## 3. Catálogo completo de pruebas de resiliencia

Las pruebas se dividen en tres bloques progresivos:
- **Bloque A (R00):** Puesta en marcha de la 2.ª placa redonda aislada (solo Arduino + RFM69HW + antena + USB).
- **Bloque B (R01–R06):** Caracterización avanzada y pruebas ingeniosas con **1 solo transmisor** (listas para ejecutar en cuanto enchufes la primera placa).
- **Bloque C (R07–R12):** Pruebas de **resiliencia, colisión, hopping e interferencia con 2 transmisores simultáneos** (TX-A y TX-B, cada uno en su placa redonda por USB).

### Resumen rápido de la matriz de pruebas

| ID | Nombre | TX activos | Duración aprox. | Tamaño `.cf32` (2,4 MS/s) | Qué demuestra / valor para CanSat |
|---|---|---|---|---|---|
| **R00** | *Bring-up* 2.ª placa redonda + línea base ruido | 0 → 1 | 30 s | ~580 MB | Verifica SPI `0x24`, alimentación USB, emisión RF real y suelo de ruido del laboratorio |
| **R01** | **Escalera de ancho de banda máximo (Carson)** | 1 | 70 s (7 × 10 s) | ~1,34 GB | Mide el ancho de banda real desde 4,8 kbit/s hasta **300 kbit/s + $`F_{\text{dev}} = 300`$ kHz** (~1 MHz OBW) |
| **R02** | **Morfología de modulación: FSK vs GFSK vs OOK** | 1 | 70 s (7 × 10 s) | ~1,34 GB | Compara faldones espectrales (sin filtro, BT 1,0 / 0,5 / 0,3) y salto a modulación de amplitud OOK |
| **R03** | **Efecto del blanqueo (*Whitening*), Manchester y patrón de bits** | 1 | 60 s (6 × 10 s) | ~1,15 GB | Muestra líneas espectrales discretas (`0x00`/`0xAA`) frente al espectro plano con *Whitening* PN9 y Manchester |
| **R04** | **Rampa del PA (`RegPaRamp`) y *splatter* transitorio** | 1 | 60 s (6 × 10 s) | ~1,15 GB | Visualiza salpicaduras de conmutación desde 3,4 ms hasta 10 µs con ráfagas rápidas |
| **R05** | **Escalera de potencia y linealidad / saturación SDR** | 1 | 70 s (7 × 10 s) | ~1,34 GB | Detecta el salto PA1 → PA1+PA2 (+13/+14 dBm), caída de `vcc_mV` y umbral de *clipping* del RTL-SDR |
| **R06** | **Peine de frecuencias en banda ISM (1,44 MHz)** | 1 | 90 s (9 × 10 s) + 30 s rápido (`R06F`) | ~1,73 GB + 580 MB | Mapea respuesta en frecuencia del monopolo, caída en bordes del filtro del RTL-SDR y ocupación de 433 MHz |
| **R07** | **Co-canal puro: Efecto Captura y colisión frontal** | **2** | 80 s (8 × 10 s) | ~1,54 GB | Ambos en 433,92 MHz; TX-B sube potencia paso a paso: mide el umbral SIR de captura o destrucción total |
| **R08** | **Batido de portadoras (CW + CW) y productos IMD3** | **2** | 60 s (6 × 10 s) | ~1,15 GB | Mide diferencia exacta de cristal ($`\Delta f`$ en Hz/ppm) entre placa 1 y 2 + intermodulación IM3 del SDR |
| **R09** | **Frequency Hopping (FHSS) y «Cruce en X» con colisión** | **2** | 90 s (escalera) + 40 s (FHSS rápido) | ~1,73 GB + 770 MB | TX-A fijo (o barriendo) mientras TX-B salta en frecuencia cruzando y chocando directamente con TX-A |
| **R10** | **Invasión de canal adyacente: agresor de banda ancha** | **2** | 70 s (7 × 10 s) | ~1,34 GB | TX-A estrecho (`4k8` GFSK) en 433,92 MHz; TX-B a +150 kHz ensancha $`F_{\text{dev}}`$ y $`BR`$ hasta tragarse a TX-A |
| **R11** | **Coexistencia FSK vs OOK (bombeo de envolvente)** | **2** | 60 s (6 × 10 s) | ~1,15 GB | TX-A en FSK constante; TX-B cercano en OOK pulsado con separación decreciente (200 → 0 kHz) |
| **R12** | **Saturación de tiempo en aire (Duty-Cycle & TDMA vs ALOHA)** | **2** | 60 s (6 × 10 s) | ~1,15 GB | Compara dos transmisores en el mismo canal con tráfico creciente: sincronizados en ranuras vs colisión aleatoria |

---

## 4. Detalle técnico de cada prueba

### Bloque A — Puesta en marcha (1 transmisor nuevo)

#### R00: Verificación de la 2.ª placa redonda + captura de referencia de ruido
- **Objetivo:** Confirmar que la nueva placa redonda recién soldada (solo Pro Mini + RFM69HW + antena + FT232RL) tiene el bus SPI sano, no presenta caídas de tensión al transmitir y emite señal limpia en 433,92 MHz; además registrar el suelo de ruido RF del laboratorio.
- **Sketch:** `pruebas_resiliencia/firmware/prueba_rapida_tx2/prueba_rapida_tx2.ino`
- **Procedimiento (30 s):**
  1. `0–10 s`: Transmisor en **reposo** (captura de ruido ambiente, posibles mandos/sensores ISM cercanos y *DC spike* del RTL-SDR).
  2. `10–20 s`: Portadora continua (`cw c`) a **433,92 MHz**, **0 dBm**. Verificar en *waterfall* una línea vertical fina y estable (anotar el desplazamiento respecto a 433,920 MHz = error combinado cristal + RTL-SDR).
  3. `20–30 s`: Baliza de paquetes `1k2` ($`F_{\text{dev}} = 50`$ kHz, periodo 500 ms, 0 dBm). Verificar los dos tonos nítidos a $`\pm 50`$ kHz.
- **Criterios de aceptación:** `RegVersion == 0x24`, `vcc_mV > 3100` en reposo y caída $`< 150`$ mV en TX a 0 dBm, señal visible $`> 25`$ dB sobre el suelo de ruido en GNU Radio, 0 saturación en el ADC.

---

### Bloque B — Pruebas avanzadas con 1 transmisor (cambios automáticos cada 10 s)

Todos los tests R01–R06 se ejecutan directamente con `tx_resiliencia.ino` escribiendo `run R01` … `run R06` en la consola serie (o desde `orquestador_tx.py`). El RTL-SDR se fija en **$`f_c = 433{,}82\;\text{MHz}`$** (salvo barridos/FHSS `R06`/`R09` en **$`433{,}85\;\text{MHz}`$** y `R08` en **$`433{,}70\;\text{MHz}`$**), $`f_s = 2{,}4\;\text{MS/s}`$, ganancia manual fija.

#### R01: Escalera de ancho de banda máximo (Límite del SX1231H y regla de Carson)
- **Pregunta que responde:** *¿Cuál es el ancho de banda máximo que puede generar un RFM69HW y cómo se compara con $`B_{\text{Carson}} \approx 2(F_{\text{dev}} + BR/2)`$?*
- **Secuencia automática (7 tramos × 10 s = 70 s, $`f_0 = 433{,}92`$ MHz, 0 dBm, *whitening* ON, payload 50 B, periodo adaptado para buena visibilidad sin exceder ciclo de trabajo):**

| Tramo | Tiempo | $`BR`$ (bit/s) | $`F_{\text{dev}}`$ (kHz) | Shaping | $`h = 2F_{\text{dev}}/BR`$ | $`B_{\text{Carson}}`$ teórico | Qué verás en el *waterfall* |
|---|---|---|---|---|---|---|---|
| 0 | 0–10 s | `4 800` | `5` | GFSK BT 0,5 | 2,08 | **14,8 kHz** | Trazo muy fino y limpio (perfil estrecho de alta sensibilidad) |
| 1 | 10–20 s | `1 200` | `50` | FSK (ninguno) | 83,3 | **101,2 kHz** | Dos líneas paralelas nítidas a $`\pm 50`$ kHz |
| 2 | 20–30 s | `55 555` | `50` | FSK (ninguno) | 1,80 | **155,6 kHz** | Espectro relleno con dos jorobas (perfil CanSat por defecto) |
| 3 | 30–40 s | `100 000` | `100` | FSK (ninguno) | 2,00 | **300 kHz** | Ensanchamiento notable, ráfagas mucho más cortas (~5 ms) |
| 4 | 40–50 s | `150 000` | `150` | FSK (ninguno) | 2,00 | **450 kHz** | Banda ancha intermedia |
| 5 | 50–60 s | `250 000` | `250` | FSK (ninguno) | 2,00 | **750 kHz** | Casi la mitad de toda la banda ISM de 433 MHz ocupada por un solo nodo |
| 6 | 60–70 s | **`300 000`** | **`300`** | FSK (ninguno) | 2,00 | **~900 kHz (1+ MHz con lóbulos)** | **Máximo absoluto del silicio SX1231H** (al límite de $`F_{\text{dev}} + BR/2 \approx 450 \le 500`$ kHz) |

- **Nota ingeniosa:** Con `len 50` y `per 25` ms a 300 kbit/s cada paquete dura solo ~1,6 ms (ciclo de trabajo ~6,5 %, legal y muy brillante en el *waterfall*). En el análisis *offline* (`psd_analysis.py --max-hold`) se obtiene la curva experimental $`\text{OBW}_{99\%}`$ frente a $`B_{\text{Carson}}`$.

#### R02: Morfología de modulación — FSK vs GFSK ($`BT`$) vs OOK
- **Pregunta que responde:** *¿Cuánto reduce el filtro gaussiano la energía en canales adyacentes y qué aspecto tiene OOK frente a FSK en el mismo hardware?*
- **Secuencia automática (7 × 10 s = 70 s, $`f_0 = 433{,}92`$ MHz, 0 dBm, *whitening* ON, periodo 60 ms):**
  1. `0–10 s`: **CW pura** ($`f_0`$) — referencia exacta de frecuencia y fase del VCO.
  2. `10–20 s`: **FSK sin filtro** (`br 38400`, `fd 25000`, `sh 0`) — faldones altos y anchos.
  3. `20–30 s`: **GFSK $`BT = 1{,}0`$** (`sh 1`) — recorte moderado de lóbulos laterales.
  4. `30–40 s`: **GFSK $`BT = 0{,}5`$** (`sh 2`) — caída $`>30`$ dB en canal adyacente.
  5. `40–50 s`: **GFSK $`BT = 0{,}3`$** (`sh 3`) — espectro más compacto posible (a costa de ISI en RX).
  6. `50–60 s`: **OOK sin filtro** (`mod ook`, `br 19200`, `sh 0`) — lóbulo central potente en $`f_0`$ + lóbulos $`\text{sinc}^2`$ simétricos.
  7. `60–70 s`: **OOK filtrado** (`mod ook`, `br 19200`, `sh 1`, $`f_c = BR`$) — reducción dramática de lóbulos OOK.

#### R03: Blanqueo de datos (*Whitening*), codificación Manchester y patrón de bits
- **Pregunta que responde:** *¿Cómo cambia el espectro si transmito ceros, unos alternos o telemetría repetitiva con o sin blanqueo hardware?*
- **Secuencia automática (6 × 10 s = 60 s, $`f_0 = 433{,}92`$ MHz, `br 38400`, `fd 30000`, GFSK BT 0,5, 0 dBm, periodo 50 ms):**
  1. `0–10 s`: Payload todo `0x00`, `DcFree = none` → energía concentrada casi en un único tono ($`f_0 - F_{\text{dev}}`$).
  2. `10–20 s`: Payload todo `0xAA` (`10101010`), `DcFree = none` → **peine de rayas discretas** separadas $`BR/2`$ (19,2 kHz).
  3. `20–30 s`: Payload telemetría ASCII real (`CS,A,...`), `DcFree = none` → espectro asimétrico (los caracteres ASCII tienen bit MSB siempre a 0).
  4. `30–40 s`: Payload todo `0x00`, **`DcFree = Whitening` (PN9)** → ¡mágico en el *waterfall*! La raya única desaparece y se convierte en un bloque espectral uniforme.
  5. `40–50 s`: Payload todo `0xAA`, **`DcFree = Whitening` (PN9)** → desaparecen las rayas periódicas.
  6. `50–60 s`: Payload telemetría ASCII, **`DcFree = Manchester`** → espectro sin componente DC (en el SX1231 `RegBitrate` fija la tasa de chip, por lo que el ancho de banda principal no se duplica, sino que se reduce a la mitad la tasa útil y se duplica la duración de la carga útil en el aire).

#### R04: Rampa del PA (`RegPaRamp`) y *splatter* transitorio
- **Pregunta que responde:** *¿Qué ocurre en los canales vecinos cuando el amplificador se enciende y apaga demasiado rápido?*
- **Secuencia automática (6 × 10 s = 60 s, $`f_0 = 433{,}92`$ MHz, `br 55555`, `fd 25000`, GFSK BT 0,5, payload corto 12 B, periodo 25 ms para maximizar el número de encendidos/apagados por segundo, 0 dBm):**
  1. `0–10 s`: `PaRamp = 0x00` (**3,4 ms**) — transiciones ultrasuaves, cero *splatter*.
  2. `10–20 s`: `PaRamp = 0x02` (**1 ms**) — aún muy limpio.
  3. `20–30 s`: `PaRamp = 0x04` (**250 µs**).
  4. `30–40 s`: `PaRamp = 0x09` (**40 µs**, valor por defecto de fábrica del RFM69).
  5. `40–50 s`: `PaRamp = 0x0C` (**20 µs**).
  6. `50–60 s`: `PaRamp = 0x0F` (**10 µs**, máximo brusco) — aparecen «bigotes» o destellos horizontales anchos al principio y fin de cada ráfaga.

#### R05: Escalera de potencia, conmutación PA1 → PA1+PA2 y umbral de saturación del SDR
- **Pregunta que responde:** *¿Es lineal el control de potencia de 1 dB en 1 dB? ¿A qué potencia empieza a saturarse nuestro RTL-SDR en la mesa?*
- **Secuencia automática (7 × 10 s = 70 s, $`f_0 = 433{,}92`$ MHz, `4k8` GFSK, periodo **500 ms** para mantener consumo medio seguro en USB y bajo ciclo de trabajo):**
  - Escalones por defecto (`run R05`, modo seguro USB y $`\le +10`$ dBm ERP): **−2, 0, +2, +4, +6, +8, +10 dBm** (con aviso `WARN,VCC_SAG,<mV>` si `vcc_mV < 2950`).
  - Escalón ampliado opcional (`run R05H`, requiere `unlock` + alimentación externa 3,3 V + atenuación/cable): **+10, +12, +13, +14, +15, +16, +17 dBm** para medir el salto físico entre `PA1` (+13 dBm) y `PA1+PA2` (+14 dBm).
- **Qué buscar en el IQ:**
  - Relación señal/ruido creciendo en escalones limpios en el *waterfall*.
  - En el momento en que el RTL-SDR satura (*clipping* ADC), el suelo de ruido sube de golpe en toda la banda de 2,4 MHz y aparecen réplicas espectrales espurias.

#### R06: Peine de frecuencias a lo largo de la banda SRD (433,20 – 434,64 MHz)
- **Pregunta que responde:** *¿Es plana la respuesta de nuestra antena monopolo y del RTL-SDR en la banda 433 MHz? ¿Hay interferentes locales (mandos de garaje, estaciones meteo)?*
- **Configuración SDR:** $`f_c = \mathbf{433{,}85\;\text{MHz}}`$, $`f_s = 2{,}4\;\text{MS/s}`$ (cubre de 432,65 a 435,05 MHz; evita el *DC spike* y las imágenes espejo sobre los canales del peine).
- **Secuencia automática (9 × 10 s = 90 s, 0 dBm, `55k` FSK, periodo 80 ms):**
  - Salta secuencialmente por 9 canales espaciados **180 kHz** (manteniendo el ancho de Carson completo + margen de cristal dentro de 433,05–434,79 MHz): `433,20 -> 433,38 -> 433,56 -> 433,74 -> 433,92 -> 434,10 -> 434,28 -> 434,46 -> 434,64 MHz`.
  - Crea una **escalera diagonal perfecta** que recorre todo el ancho de la pantalla del *waterfall*.
  - Variante rápida (`run R06F`, 30 s): mismo recorrido saltando cada **250 ms** (4 saltos/s) — patrón de diente de sierra continuo.

---

### Bloque C — Pruebas de resiliencia con 2 transmisores simultáneos (TX-A y TX-B)

Aquí conectas **ambas placas redondas** al PC (por ejemplo `COM5` = TX-A y `COM6` = TX-B). Ambas llevan `tx_resiliencia.ino` (con `id A` y `id B`). El script `scripts/orquestador_tx.py` puede lanzar ambos transmisores de forma sincronizada al milisegundo y registrar ambos flujos de eventos en un mismo JSON de captura.

#### R07: Co-canal puro — Efecto Captura y umbral de destrucción (SIR)
- **Escenario:** Dos CanSat asignados (o derivados por error) a **exactamente la misma frecuencia** ($`433{,}92\;\text{MHz}`$).
- **Configuración:**
  - **TX-A (víctima):** fijo en `433,92 MHz`, **0 dBm**, perfil `55k` (o `4k8`), `per 100` ms, payload `CS,A,...`.
  - **TX-B (interferente co-canal):** en `433,92 MHz`, mismo perfil, `per 103` ms (periodo coprimo para que las ráfagas se vayan deslizando y colisionen en todas las fases posibles!), escalando potencia cada 10 s (8 tramos = 80 s):
    `OFF (ref TX-A) -> -2 dBm -> 0 dBm -> +2 dBm -> +4 dBm -> +6 dBm -> +9 dBm -> +12 dBm`.
- **Qué revela el archivo IQ:**
  - A igualdad de potencia ($`\Delta P \approx 0`$ dB), las colisiones destruyen ambos paquetes.
  - Cuando $`\Delta P`$ supera el umbral de **efecto captura FM/FSK** (~3–6 dB según perfil), el discriminador de frecuencia «se engancha» a la señal más fuerte y la débil desaparece en el ruido de demodulación.
  - Además, en el análisis *offline* puedes demodular el mismo archivo IQ y trazar la curva **PER(TX-A) y PER(TX-B) vs SIR (dB)** sin necesidad de un tercer hardware receptor.

#### R08: Batido de dos portadoras (CW + CW) e intermodulación de 3.er orden (IMD3)
- **Escenario:** Prueba de precisión de laboratorio sin modulación de datos (los pasos 4–5 a +6/+10 dBm CW son breves de 10 s; preferiblemente sobre cable + atenuadores o controlando el presupuesto horario EN 300 220).
- **Secuencia (6 × 10 s = 60 s, $`f_c = \mathbf{433{,}70\;\text{MHz}}`$ para evitar el *DC spike* y que la imagen IQ no caiga sobre el producto IM3 `433,62 MHz`):**
  1. `0–10 s`: Solo TX-A en CW a `433,92 MHz` (0 dBm).
  2. `10–20 s`: Solo TX-B en CW a `433,92 MHz` (0 dBm).
  3. `20–30 s`: **Ambos en CW a `433,920000 MHz` nominal (0 dBm).** Como cada cristal de 32 MHz tiene una tolerancia propia ($`\pm 10`$–$`20`$ ppm $`\Rightarrow \pm 4`$–$`9`$ kHz), las dos portadoras estarán separadas por $`\Delta f_{\text{cristal}}`$ y producirán un **batido limpio** (envolvente oscilando a $`\Delta f_{\text{cristal}}`$). Mide la diferencia real entre tus dos placas con precisión de hercios.
  4. `30–40 s`: TX-A en `433,82 MHz` (CW) + TX-B en `434,02 MHz` (CW) ($`\Delta f = 200`$ kHz) a 0 dBm.
  5. `40–50 s`: Igual pero ambos a **+6 dBm**.
  6. `50–60 s`: Igual pero ambos a **+10 dBm**.
- **Qué buscar en el IQ:** Si aparecen tonos fantasma en **`433,62 MHz`** ($`2f_A - f_B`$) y **`434,22 MHz`** ($`2f_B - f_A`$), estás viendo **productos de intermodulación IM3** (para confirmar si nacen en el RTL-SDR o por acoplo inverso en los PA, añade un atenuador delante del SDR: si el IM3 cae ~3 dB por cada dB de atenuación, es del SDR; si cae 1 dB/dB, proviene de los TX).

#### R09: *Frequency Hopping* (FHSS) con colisiones y «Cruce en X»
- **Escenario:** Tu prueba estrella: una señal saltando de frecuencia y chocando frontal y oblicuamente con la otra.
- **Variante R09A — Escalera lenta con colisión controlada (9 × 10 s = 90 s, $`f_c = \mathbf{433{,}85\;\text{MHz}}`$):**
  - **TX-A:** fijo en `433,92 MHz`, `55k` (o `1k2` para ver los dos tonos de $`\pm 50`$ kHz con claridad brutal), 0 dBm, `per 100` ms.
  - **TX-B:** salta cada **10 s** por 9 canales centrados en TX-A:
    `433,52 -> 433,62 -> 433,72 -> 433,82 -> 433,92 (CHOQUE FRONTAL) -> 434,02 -> 434,12 -> 434,22 -> 434,32 MHz`.
  - **Por qué es tan valiosa:** en una sola captura obtienes la curva completa de **resiliencia ante canal adyacente y co-canal** a $`\Delta f \in \{-400, -300, -200, -100, 0, +100, +200, +300, +400\}`$ kHz, incluyendo la asimetría derecha/izquierda.
- **Variante R09B — «Cruce en X» doble barrido (9 × 10 s = 90 s):**
  - **TX-A** sube de `433,52` a `434,32 MHz` (+100 kHz cada 10 s).
  - **TX-B** baja simultáneamente de `434,32` a `433,52 MHz` (−100 kHz cada 10 s).
  - En el *waterfall* dibujan una **X geométrica exacta** que colisiona en `433,92 MHz` durante el tramo `40–50 s`.
- **Variante R09C — FHSS rápido pseudoaleatorio frente a transmisor fijo (40 s):**
  - **TX-A:** fijo en `433,92 MHz`, `4k8` GFSK, `per 120` ms.
  - **TX-B:** salta con secuencia pseudoaleatoria (LFSR determinista conocida, 8 canales en `433,52–434,22 MHz` con paso 100 kHz, incluyendo `433,92 MHz` como canal 4) cambiando de canal **en cada paquete (cada 200 ms)**.
  - Demuestra resiliencia FHSS real: TX-B solo colisiona en 1/8 de sus saltos (~12,5 %) y en el *waterfall* aparece una constelación saltarina atravesando la línea continua de TX-A.

#### R10: Invasión por ancho de banda — Víctima estrecha vs Agresor de banda ancha
- **Escenario:** Comprueba si la separación reglamentaria de ESA/ESERO (100–150 kHz) sobrevive cuando un vecino usa desviación o bitrate excesivos.
- **Configuración (7 × 10 s = 70 s, $`f_c = 433{,}82`$ MHz, ambos a 0 dBm):**
  - **TX-A (víctima):** fijo en `433,92 MHz`, perfil estrecho **`4k8`** ($`F_{\text{dev}} = 5`$ kHz, GFSK BT 0,5, `per 150` ms).
  - **TX-B (agresor):** fijo en `434,07 MHz` (**+150 kHz** de separación), va ensanchando su señal cada 10 s:
    `OFF -> 4k8 (Fdev 5k, BT0.5) -> 55k (Fdev 50k, BT0.5) -> 55k (Fdev 50k, sin filtro) -> 100k (Fdev 100k) -> 200k (Fdev 150k) -> 300k (Fdev 250k)`.
- **Qué buscar:** En los primeros 3 tramos TX-A queda totalmente intacto; al quitar el filtro gaussiano y al subir a 150–250 kHz de desviación, el faldón inferior de TX-B invade `433,92 MHz` y sepulta la señal de TX-A.

#### R11: Coexistencia FSK vs OOK (interferencia de envolvente variable)
- **Escenario:** En la banda libre de 433 MHz conviven sensores/mandos OOK (modulación de amplitud pulsada) con CanSat FSK.
- **Configuración (6 × 10 s = 60 s, $`f_c = 433{,}82`$ MHz, ambos a 0 dBm):**
  - **TX-A:** fijo en `433,92 MHz`, `4k8` GFSK, `per 150` ms.
  - **TX-B:** en **OOK** (`br 19200`, sin filtro, `per 40` ms), acercándose a TX-A cada 10 s:
    `OFF -> 434,12 (+200 kHz) -> 434,02 (+100 kHz) -> 433,97 (+50 kHz) -> 433,94 (+20 kHz) -> 433,92 (0 kHz, co-canal)`.
- **Qué buscar:** Los lóbulos $`\text{sinc}^2`$ del OOK sin filtro son muy anchos y pulsantes; en un receptor con AGC activado o filtro ancho provocan bombeo de ganancia (*AGC pumping*) incluso a 50–100 kHz de distancia.

#### R12: Saturación de canal — Colisión aleatoria (ALOHA) vs Ranuras temporales (TDMA)
- **Escenario:** Dos CanSat comparten el **mismo canal** (`433,92 MHz`, perfil `55k`, 0 dBm) y se evalúa si la sincronización temporal (TDMA) salva el enlace frente a la transmisión libre (ALOHA puro). Para compensar la deriva relativa entre los resonadores cerámicos de ambos Pro Mini, `orquestador_tx.py` envía automáticamente pulsos `sync` cada 2 s durante los tramos sincronizados (0, 1 y 5).
- **Secuencia (6 × 10 s = 60 s, $`f_c = 433{,}82`$ MHz):**
  1. `0–10 s`: **TDMA limpio:** ambos `per 200` ms, TX-B desfasado `+100` ms (`off 100`) → paquetes intercalados A-B-A-B sin ninguna colisión.
  2. `10–20 s`: **TDMA apretado:** ambos `per 50` ms, TX-B desfasado `+25` ms → alta tasa pero todavía sin choques.
  3. `20–30 s`: **ALOHA suave:** TX-A `per 200` ms, TX-B `per 207` ms (deslizamiento continuo → colisiones periódicas).
  4. `30–40 s`: **ALOHA medio:** TX-A `per 80` ms, TX-B `per 83` ms.
  5. `40–50 s`: **ALOHA saturado:** TX-A `per 30` ms, TX-B `per 31` ms (choques muy frecuentes).
  6. `50–60 s`: **Colisión 100 % sincronizada:** ambos `per 100` ms, `off 0`, arrancados a la vez → todos los paquetes chocan simultáneamente.

---

## 5. Flujo de trabajo recomendado en laboratorio

1. **Fase 1 (solo 2.ª placa redonda + USB + antena):**
   - Compilar y cargar `pruebas_resiliencia/firmware/prueba_rapida_tx2` (con `cargar.py` o Arduino IDE).
   - Confirmar `RegVersion = 0x24`, `vcc_mV` estable y ejecutar **R00** grabando con GNU Radio.
2. **Fase 2 (1 transmisor, pruebas espectrales completas):**
   - Cargar `pruebas_resiliencia/firmware/tx_resiliencia` en la placa.
   - Ejecutar y grabar por separado **R01, R02, R03, R04, R05, R06** (archivos independientes en `pruebas_resiliencia/capturas_iq/`).
3. **Fase 3 (2 placas redondas simultáneas por USB):**
   - Cargar `pruebas_resiliencia/firmware/tx_resiliencia` en la 1.ª placa (`id A`) y en la 2.ª placa (`id B`).
   - Usar `scripts/orquestador_tx.py --port-a COMx --port-b COMy --test R07` (hasta **R12**) sincronizado con la grabación en GNU Radio (`gnuradio/captura_iq_raw.grc`).
4. **Fase 4 (análisis *offline* en Python):**
   - Los `.cf32` grabados por GNU Radio son analizados en bloque con `pruebas_resiliencia/scripts/analizar_resiliencia.py` (informes `.md`, `.json`, *waterfalls* y gráficas de verificación en `resultados/`) y en detalle por `pruebas_resiliencia/analisis/cansat_rf.py`, `psd_analysis.py`, `freq_drift.py` y `fsk_demod.py` (el cargador `load_capture()` soporta `.cf32` de forma nativa).

</div>
