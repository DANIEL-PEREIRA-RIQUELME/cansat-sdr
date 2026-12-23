#!/usr/bin/env python3
"""Generador del Catálogo 3D de Verificación de Piezas del Kit CanSat ESERO España 2026/27.

Renderiza en paralelo las vistas 3D FRONTAL (Anverso / Cara A) y TRASERA (Reverso / Cara B)
de TODAS las piezas del kit (20 fichas = 40 renders de alta resolución) en montaje_lego/renders/catalogo/
y genera el documento LaTeX horizontal montaje_lego/catalogo_piezas_3d.tex listo para compilar a PDF.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from piezas_3d import (
    Scene3D,
    draw_placa_redonda,
    draw_placa_cuadrada,
    draw_placa_adaptador_radio,
    draw_shield_uno,
    draw_pro_mini,
    draw_ft232rl,
    draw_arduino_uno,
    draw_cable_usb,
    draw_rfm69hw,
    draw_bmp280,
    draw_mpu6050,
    draw_hw125_sd,
    draw_zumbador,
    draw_interruptor_dpdt,
    draw_pines_y_jumpers,
    draw_led_5mm,
    draw_resistencias,
    draw_pulsador_6x6,
    draw_potenciometro_10k,
    draw_antena_y_borna,
)

OUT_DIR = os.path.join(HERE, "renders", "catalogo")
os.makedirs(OUT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Inventario completo de las 20 piezas del kit con metadatos verificados
# ---------------------------------------------------------------------------
CATALOG = [
    # === GRUPO 1: PLACAS PCB ===
    {
        "id": "01_placa_redonda",
        "code": "P-01",
        "cat": "Placas PCB",
        "cat_col": "LegoBlue",
        "name": "Placa redonda satélite",
        "sub": "PCB ESERO 2250789A-Y8-201103 · Base del CanSat",
        "qty": "2 uds.",
        "dims": "Ø 62,0 × 1,6 mm",
        "uso": "Satélite (Cara A + Cara B)",
        "fn": draw_placa_redonda,
        "front_lbl": "CARA A (SH1, BZ1, P1, J\\_BMP280, ANT1, SERIE1, RGB)",
        "back_lbl": "CARA B (U1 RFM69HW, MPU\\_6050, SD\\_ADAPTER1, SW1, J1)",
        "front_cam": (-32.0, 38.0),
        "back_cam": (-32.0, 38.0),
        "back_tf": dict(ry=180.0, rz=-90.0),
        "pines": (
            r"\textbf{SH1 (34p):} 12 izq. (\pRadio{D10}, \pSpi{D11–D13}, \pExp{A0–A3}, \pAlim{VCC}, \pUart{RST}, \pMasa{GND}, \pLibre{RAW}); "
            r"12 dcha. (\pExp{D9–D7}, \pSat{D6}, \pAviso{D5=RST!}, \pSat{D4}, \pRadio{D3}, \pIic{D2}, \pMasa{GND}, \pUart{RST}, \pUart{RXI/TXO}); "
            r"6 \texttt{F1–F6} (\pAviso{F6=GND}); 2 sup. \pLibre{NC}; 2 inf. \pIic{A4/A5}. "
            r"\textbf{P1 (6p):} \pMasa{GND, CTS}, \pAlim{VCC}, \pUart{TXD, RXD}, \pAviso{P1.1□ DTR=GND!}. "
            r"\textbf{BZ1 (2p):} \pMasa{−GND}, \pSat{+D6}. \textbf{ANT1 (3 SMD):} \pAnt{ANT} + 2\pMasa{GND}. "
            r"\textbf{SERIE1 (4p):} \pMasa{GND}, \pAlim{VCC}, \pExp{D8, D9□}. "
            r"\textbf{J\_BMP280 (6p):} \pIic{SDO..SCL}, \pMasa{GND}, \pAlim{1:VCC}. "
            r"\textbf{MPU\_6050 (8p):} \pIic{INT..SCL}, \pMasa{GND}, \pAlim{1:VCC}. "
            r"\textbf{SD\_ADAPTER1 (6p):} \pMasa{1:GND□}, \pAlim{VCC}, \pSpi{MISO/MOSI/SCK}, \pSat{CS D4}. "
            r"\textbf{U1 (16 SMD):} \pAlim{a1 3,3V}, \pLibre{DIO5–0}, \pRadio{a8 RST}, \pMasa{b1/b3 GND}, \pAnt{b2 ANT}, \pSpi{SPI}, \pRadio{b7 NSS}, \pLibre{b8 NC}. "
            r"\textbf{SW1 (2×3+2)} · \textbf{J1 (2p):} \pAlim{+BAT□}, \pMasa{−GND} · \textbf{LED RGB (4p) + R1–R3 (6p)}."
        ),
        "elementos": (
            r"PCB azul oscuro ENIG Ø 62 mm · 2 taladros M3 dorados en diagonal · huella SMD \texttt{U1} (paso 2 mm) en Cara B · "
            r"pista trampa \pAviso{D5↔RST} resaltada en Cara B · código \texttt{2250789A-Y8-201103} y serigrafía ESERO Spain."
        ),
    },
    {
        "id": "02_placa_cuadrada",
        "code": "P-02",
        "cat": "Placas PCB",
        "cat_col": "LegoBlue",
        "name": "Placa cuadrada estación",
        "sub": "PCB ESERO 2250789A\\_Y6 · Base estación de tierra",
        "qty": "2 uds.",
        "dims": "56,8 × 60,0 × 1,6 mm",
        "uso": "Estación de tierra",
        "fn": draw_placa_cuadrada,
        "front_lbl": "CARA A (U1 SMD, SH1, A0–A3, ADAPTER1, P1, BMP280, SW1)",
        "back_lbl": "CARA B (J\\_ANT1 SMA, pista D3→U1, 2250789A\\_Y6)",
        "front_cam": (-32.0, 38.0),
        "back_cam": (-32.0, 38.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{U1 Cara A (16 SMD):} izq. \pRadio{l1 RST}, \pLibre{DIO0–5}, \pAlim{l8 3,3V}; dcha. \pLibre{r1 NC}, \pRadio{NSS}, \pSpi{SPI}, \pMasa{GND}, \pAnt{r7 ANT}, \pMasa{GND}. "
            r"\textbf{SH1 (34p):} 12+12+6+2+2 (idéntico a satélite; \pAviso{D5↔RST} en Cara A). "
            r"\textbf{Fila inf.:} \textbf{ADAPTER1 (6p)} \pAviso{¡ES SPI microSD, NO FTDI!} (\pMasa{1:GND□}..\pSat{CS}); \textbf{P1 (6p)} (\pAviso{P1.1□ DTR=GND!}); \textbf{J\_BMP280 (6p)} (\pAlim{1:VCC□}). "
            r"\textbf{Ampliación:} \textbf{A0–A3} (4×3p \pMasa{GND□}/\pAlim{VCC}/\pExp{A0–A3}), \textbf{I2C\_1/2} (2×4p), \textbf{MPU\_6050} (8p), \textbf{D7/D6} (2×3p), \textbf{SERIE1} (4p), \textbf{SW1} (2×3p), \textbf{J1} (\pAlim{+BAT□}/\pMasa{−GND}), \textbf{J\_ANT1} (3 SMD Cara B)."
        ),
        "elementos": (
            r"PCB azul oscuro sin taladros de montaje · huella SMD \texttt{U1} en Cara A y \texttt{J\_ANT1} en Cara B · "
            r"pista trampa \pAviso{D5↔RST} visible en Cara A · pista diagonal \pRadio{D3→U1 l1} en Cara B · código \texttt{2250789A\_Y6}."
        ),
    },
    {
        "id": "03_placa_adaptador_radio",
        "code": "P-03",
        "cat": "Placas PCB",
        "cat_col": "LegoBlue",
        "name": "Placa adaptadora de radio",
        "sub": "Adaptador RFM69HW de 2,0 mm SMD a 2×8 pines 2,54 mm + SMA",
        "qty": "2 uds.",
        "dims": "35,5 × 32,8 × 1,6 mm",
        "uso": "Banco de prácticas RF",
        "fn": draw_placa_adaptador_radio,
        "front_lbl": "CARA A (huella U1 2×8 SMD, abanico a 2,54 mm, J3 SMA)",
        "back_lbl": "CARA B (ESERO Spain, 16 pads pasantes, pads GND SMA)",
        "front_cam": (-34.0, 38.0),
        "back_cam": (-34.0, 38.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{Fila izq. (8p, paso 2,54 mm):} \pRadio{1:RST□}, \pLibre{DIO0, DIO1, DIO2, DIO3, DIO4, DIO5}, \pAlim{3V3}. "
            r"\textbf{Fila dcha. (8p, separada 25,4 mm):} \pLibre{1:NC□}, \pRadio{NSS}, \pSpi{MOSI, MISO, SCK}, \pMasa{GND}, \pAnt{ANT}, \pMasa{GND}. "
            r"\textbf{U1 central (16 SMD, paso 2,0 mm):} espejo 1:1 de las dos filas exteriores. "
            r"\textbf{J3 borde inf. (3 SMD):} \pAnt{ANT} central + 2 \pMasa{GND} (ambas caras) para conector SMA de borde."
        ),
        "elementos": (
            r"PCB azul oscuro ENIG · pistas de abanico 2,0 mm → 2,54 mm · pads SMD estañados en \texttt{U1} y \texttt{J3} · "
            r"separación de 25,4 mm (1,0 pulg.) entre cabeceras (requiere puente en protoboard) · no necesaria en placas redonda/cuadrada."
        ),
    },
    {
        "id": "04_shield_uno",
        "code": "P-04",
        "cat": "Placas PCB",
        "cat_col": "LegoBlue",
        "name": "Shield para Arduino UNO",
        "sub": "PCB 22507084A-V2-201103 · Banco de prácticas",
        "qty": "2 uds.",
        "dims": "68,6 × 53,3 × 1,6 mm",
        "uso": "Banco de prácticas UNO",
        "fn": draw_shield_uno,
        "front_lbl": "CARA A (cabeceras UNO, D1–D3, RL1–RL3, J1/J2, J5 SD, RV1, SW1/2)",
        "back_lbl": "CARA B (pistas SPI/I2C y código 22507084A-V2-201103)",
        "front_cam": (-34.0, 36.0),
        "back_cam": (-34.0, 36.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{Cabeceras UNO (32p):} 10p (\pIic{SCL, SDA}, \pLibre{AREF}, \pMasa{GND}, \pSpi{D13–D11}, \pRadio{D10}, \pExp{D9–D8}), "
            r"8p (\pExp{D7–D2}, \pUart{TX1, RX0}), 8p (\pLibre{NC, IOREF}, \pUart{RST}, \pAlim{3V3, 5V}, \pMasa{GND×2}, \pAlim{VIN}), 6p (\pExp{A0–A3}, \pIic{A4–A5}). "
            r"\textbf{Periféricos:} \textbf{D1–D3} (3×2p, cátodo□) + \textbf{RL1–RL3}; \textbf{J1/J2} I2C (2×4p: \pAlim{5V□}, \pMasa{GND}, \pIic{SDA, SCL}); "
            r"\textbf{GND} (6p) + \textbf{J4} (3p); \textbf{J5 microSD} (6p SPI → \pSat{D10 CS□}); \textbf{RV1} (3p pot.); \textbf{SW1/SW2} (2×4p) + \textbf{RPU1/2}."
        ),
        "elementos": (
            r"Formato estándar UNO R3 con 4 taladros de montaje · huellas THT para todos los componentes del banco de prácticas "
            r"(LEDs, resistencias 220 Ω y 4,7 kΩ, potenciómetro, pulsadores, I2C y lector microSD) · código \texttt{22507084A-V2-201103}."
        ),
    },

    # === GRUPO 2: MICROCONTROLADORES Y USB ===
    {
        "id": "05_pro_mini",
        "code": "M-01",
        "cat": "Microcontroladores y USB",
        "cat_col": "PinRadio",
        "name": "Arduino Pro Mini 3,3 V / 8 MHz",
        "sub": "Clon «The Simple Pro-Mini» · ATmega328P TQFP-32",
        "qty": "2 uds.",
        "dims": "18,0 × 33,0 × 1,5 mm",
        "uso": "Satélite + Estación",
        "fn": draw_pro_mini,
        "front_lbl": "ANVERSO (ATmega328P 45°, RESET, 8 MHz, LDO, LEDs, 35 pads)",
        "back_lbl": "REVERSO (sin pines soldados, The Simple Pro-Mini, 8MHz/3V3)",
        "front_cam": (-34.0, 36.0),
        "back_cam": (-34.0, 38.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{35 taladros/pads pasantes sin pines soldados de fábrica (paso 2,54 mm; tiras macho aparte):} "
            r"\textbf{Col. izq. (12):} \pRadio{D10}, \pSpi{D11, D12, D13}, \pExp{A0, A1, A2, A3}, \pAlim{VCC (3,3V)}, \pUart{RST}, \pMasa{GND}, \pLibre{RAW}. "
            r"\textbf{Col. dcha. (12):} \pExp{D9, D8, D7}, \pSat{D6}, \pAviso{D5}, \pSat{D4}, \pRadio{D3}, \pIic{D2}, \pMasa{GND}, \pUart{RST}, \pUart{RXI, TXO}. "
            r"\textbf{FTDI inf. (6):} \pMasa{GND□, GND}, \pAlim{VCC}, \pUart{RXI, TXO}, \pAviso{DTR}. "
            r"\textbf{Borde sup. (3):} \pExp{A7, A6}, \pMasa{GND}. \textbf{Interiores (2):} \pIic{A4 (SDA)}, \pIic{A5 (SCL)}."
        ),
        "elementos": (
            r"MCU \texttt{ATmega328P} TQFP-32 a 45° (32 patillas plateadas) · botón \texttt{RESET} SMD rojo · resonador metálico 8 MHz · "
            r"regulador LDO SOT-23-5 (3,3 V / 150 mA) + diodo SOD-123 · \textbf{2 LEDs SMD:} \texttt{L} (verde, D13) y \texttt{PWR} (rojo) · "
            r"2 tantalios naranjas + resistencias \texttt{102/103/151} + MLCC · viene sin pines soldados (tiras macho en ficha E-03)."
        ),
    },
    {
        "id": "06_ft232rl",
        "code": "M-02",
        "cat": "Microcontroladores y USB",
        "cat_col": "PinRadio",
        "name": "Adaptador USB-serie FT232RL",
        "sub": "Módulo YP-05 · Interfaz USB 3,3 V / 5 V (38 400 baud)",
        "qty": "2 uds.",
        "dims": "36,0 × 17,5 × 1,6 mm",
        "uso": "Programación + Estación",
        "fn": draw_ft232rl,
        "front_lbl": "ANVERSO (Mini-USB, FT232RL SSOP-28, 3,3 V, LEDs, 27 pines)",
        "back_lbl": "REVERSO (YP-05, soldaduras pines acodados y 18 pads)",
        "front_cam": (-34.0, 35.0),
        "back_cam": (-34.0, 35.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{27 puntos de conexión:} "
            r"\textbf{Tira acodada dcha. (6p):} \pMasa{1:GND□}, \pUart{2:CTS}, \pAlim{3:VCC}, \pUart{4:TXD}, \pUart{5:RXD}, \pAviso{6:DTR (¡dejar fuera de P1!)}. "
            r"\textbf{Selector (3p):} \pAlim{3.3V} – común – \pAviso{5V} (jumper negro siempre en \pAlim{3.3V}). "
            r"\textbf{Fila sup. sin poblar (9p):} \pLibre{DCD, DSR, GND, RI, RXD, VCC, RTS, DTR, TXD}. "
            r"\textbf{Fila inf. sin poblar (9p):} \pLibre{PWREN, TEN, SLEEP, CTS, 3.3V, 5V, RXL, TXL, GND}."
        ),
        "elementos": (
            r"PCB roja · Mini-USB hembra SMD dorado (5 pines + 2 pivotes traseros) · IC \texttt{FT232RL} SSOP-28 (14+14 patas) · "
            r"jumper negro puesto en \pAlim{3,3 V} · condensador tantalio \texttt{A106} · matriz 2×3 con resistencias \texttt{0/102}, MLCC y "
            r"\textbf{3 LEDs SMD:} \texttt{TX}, \texttt{RX} y \texttt{PWR} · reverso con recuadro blanco \texttt{YP-05}."
        ),
    },
    {
        "id": "07_arduino_uno",
        "code": "M-03",
        "cat": "Microcontroladores y USB",
        "cat_col": "PinRadio",
        "name": "Arduino UNO R3 (CH340G)",
        "sub": "Clon ATmega328P + CH340G · Banco de prácticas 5 V",
        "qty": "1 ud.",
        "dims": "68,6 × 53,4 × 1,6 mm",
        "uso": "Banco de prácticas (5 V)",
        "fn": draw_arduino_uno,
        "front_lbl": "ANVERSO (USB-B, DC, 328P 0°, CH340G, 12 MHz, 4 LEDs, zócalos)",
        "back_lbl": "REVERSO (soldaduras USB/DC, 32+32 pads, ICSP, pistas)",
        "front_cam": (-34.0, 34.0),
        "back_cam": (-34.0, 34.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{32 pines en zócalos hembra:} \textbf{DIGITAL (10+8):} \pIic{SCL, SDA}, \pLibre{AREF}, \pMasa{GND}, \pSpi{13–11}, \pRadio{10}, \pExp{9–2}, \pUart{TX1, RX0}; "
            r"\textbf{POWER (8):} \pLibre{NC, IOREF}, \pUart{RST}, \pAlim{3.3V, 5V}, \pMasa{GND×2}, \pAlim{VIN}; \textbf{ANALOG IN (6):} \pExp{A0–A3}, \pIic{A4–A5}. "
            r"\textbf{Extras clon:} 32 pads paralelos interiores · \textbf{ICSP (2×3 macho)} (\pSpi{MISO/SCK/MOSI}, \pAlim{5V}, \pUart{RST}, \pMasa{GND}) · "
            r"\textbf{bloque 3×4 (12p)} (\pAlim{3V3/5V}, \pMasa{GND}, \pIic{SCL/SDA}, \pUart{RX/TX}) · cabecera \textbf{X1 (4p)}."
        ),
        "elementos": (
            r"USB-B metálico + Jack DC 7–12 V + pulsador \texttt{RESET} rojo · \texttt{ATmega328P} TQFP-32 (0°) + resonador 16 MHz · "
            r"\texttt{CH340G} SOIC-16 + cristal HC-49S 12 MHz · \texttt{AMS1117-5.0} SOT-223 + \texttt{U5} 3,3 V SOT-23-5 + \texttt{LM358} SOIC-8 · "
            r"2 electrolíticos 47 µF/25 V + fusible \texttt{PT} + diodo \texttt{M7} · \textbf{4 LEDs SMD:} \texttt{L, TX, RX, ON}."
        ),
    },
    {
        "id": "08_cable_usb",
        "code": "M-04",
        "cat": "Microcontroladores y USB",
        "cat_col": "PinRadio",
        "name": "Cable USB 2.0 A–B",
        "sub": "Cable azul translúcido apantallado (~30 cm) para UNO",
        "qty": "1 ud.",
        "dims": "L ≈ 300 mm · Ø 4,5 mm",
        "uso": "Conexión PC ↔ UNO",
        "fn": draw_cable_usb,
        "front_lbl": "VISTA SUPERIOR (conectores macho USB-A y USB-B, aliviadores y blindaje)",
        "back_lbl": "VISTA INFERIOR (ventanas de retención, contactos 1:VBUS..4:GND)",
        "front_cam": (-35.0, 34.0),
        "back_cam": (-35.0, 34.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{Conector USB-A macho (4 contactos planos en fila):} \pAlim{1: VBUS (+5 V)}, \pUart{2: D−}, \pUart{3: D+}, \pMasa{4: GND} + carcasa blindaje. "
            r"\textbf{Conector USB-B macho (4 contactos en matriz 2×2):} \pAlim{1: VBUS (+5 V)}, \pUart{2: D−}, \pUart{3: D+}, \pMasa{4: GND} + carcasa blindaje. "
            r"\textbf{Conexión interna:} 1:1 directa con malla metálica exterior continua."
        ),
        "elementos": (
            r"Cubierta y capuchones sobremoldeados azul translúcido con malla plateada · extremo USB-A con 2 ventanas de retención y 4 relieves · "
            r"extremo USB-B cuadrado con esquinas superiores achaflanadas y nervaduras de agarre · aislante interior blanco."
        ),
    },

    # === GRUPO 3: RADIO, SENSORES Y ALMACENAMIENTO ===
    {
        "id": "09_rfm69hw",
        "code": "R-01",
        "cat": "Radio y Sensores",
        "cat_col": "PinIic",
        "name": "Transceptor RFM69HW 433 MHz",
        "sub": "Módulo SMD HopeRF (SX1231H · +20 dBm · FSK/OOK)",
        "qty": "8 uds.",
        "dims": "19,7 × 16,0 × 1,9 mm",
        "uso": "Satélite + Estación (U1)",
        "fn": draw_rfm69hw,
        "front_lbl": "ANVERSO (SX1231H QFN-28, 32 MHz, 2 SOT-23, red LC, 16 almenas)",
        "back_lbl": "REVERSO (16 almenas, RFM69 REV:2.0, tabla marcada 433MHz)",
        "front_cam": (-34.0, 36.0),
        "back_cam": (-34.0, 36.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{16 almenas SMD doradas (paso 2,0 mm):} "
            r"\textbf{Fila a (sup., a1→a8):} \pAlim{a1: 3.3V}, \pLibre{a2: DIO5}, \pLibre{a3: DIO4}, \pLibre{a4: DIO3}, \pLibre{a5: DIO2}, \pLibre{a6: DIO1}, \pLibre{a7: DIO0}, \pRadio{a8: RESET (D3)}. "
            r"\textbf{Fila b (inf., b1→b8):} \pMasa{b1: GND}, \pAnt{b2: ANA (ANT 50 Ω)}, \pMasa{b3: GND}, \pSpi{b4: SCK (D13)}, \pSpi{b5: MISO (D12)}, \pSpi{b6: MOSI (D11)}, \pRadio{b7: NSS (D10)}, \pLibre{b8: NC}."
        ),
        "elementos": (
            r"PCB verde brillante ENIG (19,7 × 16,0 mm reales) · IC \texttt{RF69/SX1231H} QFN-28 · cristal metálico \texttt{32.000 MHz-H} "
            r"flanqueado por 2 barras doradas con vía · conmutador RF SOT-23-6 (\texttt{100}) + SOT-23 (\texttt{N83}) · "
            r"~18 inductores azules y condensadores RF de adaptación · reverso con recuadro \texttt{433MHz} marcado."
        ),
    },
    {
        "id": "10_bmp280",
        "code": "R-02",
        "cat": "Radio y Sensores",
        "cat_col": "PinIic",
        "name": "Barómetro GY-BMP280",
        "sub": "Sensor Bosch presión y temperatura · I2C 0x76 (¡solo 3,3 V!)",
        "qty": "1 ud.",
        "dims": "11,5 × 15,0 × 1,4 mm",
        "uso": "Satélite (J\\_BMP280)",
        "fn": draw_bmp280,
        "front_lbl": "ANVERSO (cápsula LGA-8 + orificio, 4×103, 2×MLCC, 2×M3)",
        "back_lbl": "REVERSO (6 pads sin soldar con 1:VCC□, GY-BM 280 y etiquetas)",
        "front_cam": (-35.0, 35.0),
        "back_cam": (-35.0, 35.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{6 taladros/pads sin pines soldados de fábrica (paso 2,54 mm; tira macho 6p aparte):} "
            r"\pAlim{1: VCC□ (1,71–3,6 V, ¡SOLO 3,3 V!)}, \pMasa{2: GND}, \pIic{3: SCL (A5)}, \pIic{4: SDA (A4)}, "
            r"\pIic{5: CSB (pull-up 10 kΩ → modo I2C)}, \pIic{6: SDO (pull-down 10 kΩ → dir. 0x76)}."
        ),
        "elementos": (
            r"PCB morada ENIG · cápsula metálica Bosch \texttt{BMP280} LGA-8 (2,0 × 2,5 mm) con orificio barométrico circular · "
            r"\textbf{4 resistencias SMD \texttt{103}} (10 kΩ) + \textbf{2 condensadores MLCC} · sin regulador LDO ni LEDs · "
            r"2 taladros M3 dorados · viene sin tira macho soldada (se suelda aparte en el montaje)."
        ),
    },
    {
        "id": "11_mpu6050",
        "code": "R-03",
        "cat": "Radio y Sensores",
        "cat_col": "PinIic",
        "name": "IMU GY-521 (MPU-6050)",
        "sub": "Acelerómetro + giroscopio 6 ejes · I2C 0x68",
        "qty": "1 ud.",
        "dims": "21,0 × 16,0 × 1,4 mm",
        "uso": "Satélite Cara B (MPU\\_6050)",
        "fn": draw_mpu6050,
        "front_lbl": "ANVERSO (MPU-6050 QFN-24, LDO, LED PWR, 4R+7C, ejes X/Y)",
        "back_lbl": "REVERSO (8 pads sin soldar, serigrafía GY-521 y VCC..INT)",
        "front_cam": (-35.0, 35.0),
        "back_cam": (-35.0, 35.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{8 taladros/pads sin pines soldados de fábrica (paso 2,54 mm; tira macho 8p aparte):} "
            r"\pAlim{1: VCC (3,3–5 V)}, \pMasa{2: GND}, \pIic{3: SCL (A5)}, \pIic{4: SDA (A4)}, "
            r"\pLibre{5: XCL (I2C aux.)}, \pLibre{6: XDA (I2C aux.)}, \pIic{7: AD0 (pull-down → 0x68)}, \pIic{8: INT (D2)}."
        ),
        "elementos": (
            r"PCB azul oscuro · IC MEMS \texttt{MPU-6050} QFN-24 (4 × 4 mm) · regulador LDO 3,3 V SOT-23-5 · "
            r"\textbf{LED SMD verde \texttt{PWR}} + \texttt{R201} (1 kΩ) · 3 resistencias \texttt{472} (4,7 kΩ) + 7 condensadores MLCC · "
            r"flechas de ejes \texttt{X}/\texttt{Y} · 2 taladros M3 · viene sin tira macho soldada (se suelda aparte)."
        ),
    },
    {
        "id": "12_hw125_sd",
        "code": "R-04",
        "cat": "Radio y Sensores",
        "cat_col": "PinIic",
        "name": "Lector microSD HW-125",
        "sub": "Registro SPI a bordo · AMS1117 puenteado para 3,3 V",
        "qty": "3 uds.",
        "dims": "42,0 × 24,0 × 1,5 mm",
        "uso": "Satélite Cara B (SD\\_ADAPTER1)",
        "fn": draw_hw125_sd,
        "front_lbl": "ANVERSO (jaula SD, AMS1117 puente 3,3V, LVC125A, 6 pines 90°)",
        "back_lbl": "REVERSO (MicroSD Card Adapter., pistas SPI, 2 pivotes, 4×M2)",
        "front_cam": (-34.0, 35.0),
        "back_cam": (-34.0, 35.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{Tira acodada de 6 pines J2 (paso 2,54 mm):} "
            r"\pMasa{1: GND□}, \pAlim{2: VCC (3,3 V con puente AMS1117)}, \pSpi{3: MISO (D12)}, "
            r"\pSpi{4: MOSI (D11)}, \pSpi{5: SCK (D13)}, \pSat{6: CS (D4)}."
        ),
        "elementos": (
            r"PCB azul cobalto (42 × 24 mm) · jaula metálica cepillada \emph{push-push} con 8 contactos SMD y 4 anclajes · "
            r"\texttt{AMS1117-3.3} SOT-223 con \textbf{puente dorado VIN↔VOUT} para operar a 3,3 V · "
            r"buffer \texttt{SN74LVC125A} SOIC-14 (7+7 patas) · 4 resistencias \texttt{332} (3,3 kΩ) + 4 MLCC · 4 taladros M2."
        ),
    },

    # === GRUPO 4: ELECTROMECÁNICA, PASIVOS Y CONECTORES ===
    {
        "id": "13_zumbador",
        "code": "E-01",
        "cat": "Electromecánica y Pasivos",
        "cat_col": "PinSat",
        "name": "Zumbador pasivo 12 mm",
        "sub": "Baliza acústica pasiva (tone(6, f)) · S4 · BZ1",
        "qty": "1 ud.",
        "dims": "Ø 12,0 × 8,5 mm",
        "uso": "Satélite Cara A (soldar 1.º)",
        "fn": draw_zumbador,
        "front_lbl": "SUPERIOR (orificio acústico central, marcas '+' y '−')",
        "back_lbl": "INFERIOR (PCB verde abierta, 2 pads, pata larga + / corta −)",
        "front_cam": (-35.0, 34.0),
        "back_cam": (-35.0, 34.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{2 patillas metálicas THT (paso 7,6 mm):} "
            r"\pSat{Patilla larga (+): D6} (bajo marca blanca \texttt{+} superior) · "
            r"\pMasa{Patilla corta (−): GND}. "
            r"\textbf{Tipo:} transductor \textbf{pasivo} sin oscilador interno (requiere onda cuadrada \texttt{tone(6, f)})."
        ),
        "elementos": (
            r"Carcasa cilíndrica negra satinada Ø 12 × 8,5 mm · orificio acústico central y polaridad \texttt{+} marcada · "
            r"reverso característico de zumbador pasivo con \textbf{base abierta dejando ver la PCB verde interna} y dos islotes estañados."
        ),
    },
    {
        "id": "14_interruptor",
        "code": "E-02",
        "cat": "Electromecánica y Pasivos",
        "cat_col": "PinSat",
        "name": "Interruptor deslizante DPDT",
        "sub": "Interruptor general de alimentación · SW1",
        "qty": "1 ud.",
        "dims": "9,6 × 4,6 × 8,0 mm",
        "uso": "Satélite Cara B (SW1)",
        "fn": draw_interruptor_dpdt,
        "front_lbl": "SUPERIOR (carcasa plateada, palanca negra alta con muesca V)",
        "back_lbl": "INFERIOR (base baquelita marrón, 6 pines 2×3 + 2 anclajes)",
        "front_cam": (-36.0, 34.0),
        "back_cam": (-36.0, 34.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{6 pines eléctricos planos (2 filas × 3 cols., paso 2,54 mm):} "
            r"\pAlim{Fila A: 1 (BAT+) – 2 (COM) – 3 (OFF)} · \pAlim{Fila B: 4 (BAT+) – 5 (COM) – 6 (OFF)} (simétrico, sin polaridad). "
            r"\textbf{2 patas laterales extremas:} \pLibre{anclaje mecánico de la carcasa metálica} (sin continuidad eléctrica)."
        ),
        "elementos": (
            r"Carcasa envolvente plateada con 4 lengüetas dobladas atrás · palanca negra alta (recorrido 2 mm) con muesca en V · "
            r"base aislante de baquelita marrón con collarines terracota en cada pin · 6 terminales THT + 2 anclajes extremos."
        ),
    },
    {
        "id": "15_pines_jumpers",
        "code": "E-03",
        "cat": "Electromecánica y Pasivos",
        "cat_col": "PinSat",
        "name": "Tiras de pines y jumpers 2,54 mm",
        "sub": "Tira macho divisible, zócalo hembra (12/8/6/2p) y jumper puente",
        "qty": "Varios",
        "dims": "Paso 2,54 mm · H 8,5 mm",
        "uso": "Satélite, Estación y Prácticas",
        "fn": draw_pines_y_jumpers,
        "front_lbl": "SUPERIOR (tira macho muescas V, hembra 12p, 2 jumpers)",
        "back_lbl": "INFERIOR (patillas 3 mm, alvéolos y clip del jumper)",
        "front_cam": (-34.0, 42.0),
        "back_cam": (-34.0, 42.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{Tira macho 2,54 mm:} agujas cuadradas 0,64 mm (6 mm inserción / 3 mm soldadura), frangible en cualquier posición. "
            r"\textbf{Zócalo hembra 2,54 mm:} en satélite se cortan 2×12p (\texttt{SH1}), 3×6p (\texttt{F1–F6, P1, BMP}), 1×2p (\pIic{A4/A5}), 1×8p (\texttt{MPU}), 1×6p (\texttt{SD}) — cortar sacrifica 1 posición. "
            r"\textbf{Jumper 2 vías:} puentea 2 pines adyacentes (ej. \pAlim{3.3V} en FT232RL)."
        ),
        "elementos": (
            r"Tira macho con bloques segmentados y muescas en V · zócalo hembra negro con alvéolos cuadrados y contactos internos dorados · "
            r"jumpers de 2 vías cerrados por arriba con pestañas laterales y clip metálico puenteador visible por debajo."
        ),
    },
    {
        "id": "16_led_5mm",
        "code": "E-04",
        "cat": "Electromecánica y Pasivos",
        "cat_col": "PinSat",
        "name": "LED rojo difuso de 5 mm",
        "sub": "Diodo emisor T-1¾ · Banco de prácticas (D1–D3 del shield)",
        "qty": "3 uds.",
        "dims": "Ø 5,0 × 8,6 mm",
        "uso": "Banco de prácticas UNO",
        "fn": draw_led_5mm,
        "front_lbl": "FRONTAL (cúpula roja difusa, chaflán cátodo, patas larga/corta)",
        "back_lbl": "BASE (chaflán plano en cátodo −, marcas +/− y paso 2,54 mm)",
        "front_cam": (-34.0, 26.0),
        "back_cam": (-34.0, 34.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{2 patillas THT (paso 2,54 mm, sección 0,5 mm):} "
            r"\pAlim{Patilla larga (+): Ánodo} (requiere resistencia serie 220 Ω) · "
            r"\pMasa{Patilla corta (−): Cátodo} (lado del \textbf{chaflán plano} en el faldón de la cápsula)."
        ),
        "elementos": (
            r"Cápsula epoxi rojo difuso con cúpula hemisférica · faldón inferior Ø 5,9 mm con rebaje plano identificador de cátodo · "
            r"patillas plateadas de distinta longitud (diferencia ≈ 2–3 mm) con marcas de polaridad."
        ),
    },
    {
        "id": "17_resistencias",
        "code": "E-05",
        "cat": "Electromecánica y Pasivos",
        "cat_col": "PinSat",
        "name": "Resistencias axiales 1/4 W",
        "sub": r"Los 3 valores reales del kit: 100 Ω, 220 Ω y 4,7 kΩ (±5\,\%)",
        "qty": "8 uds. (3+3+2)",
        "dims": "6,5 × 2,3 mm (1/4 W)",
        "uso": "Shield UNO / Banco prácticas",
        "fn": draw_resistencias,
        "front_lbl": "SUPERIOR (100 Ω · 220 Ω · 4,7 kΩ con sus 4 bandas reales)",
        "back_lbl": "INFERIOR (patillas THT dobladas y continuidad de bandas)",
        "front_cam": (-34.0, 35.0),
        "back_cam": (-34.0, 35.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{2 terminales axiales plateados por pieza (sin polaridad):} "
            r"\textbf{100 Ω (3 uds.):} marrón–negro–marrón–oro (\texttt{R1–R3}). "
            r"\textbf{220 Ω (3 uds.):} rojo–rojo–marrón–oro (\texttt{RL1–RL3} limitadoras de LEDs; ¡banda oro tenue, comprobar con multímetro!). "
            r"\textbf{4,7 kΩ (2 uds.):} amarillo–violeta–rojo–oro (\texttt{RPU1–RPU2} pull-up)."
        ),
        "elementos": (
            r"Cuerpo cerámico beige con bulbos extremos abombados · código de 4 bandas de color 100\,\% fiel a las fotos reales del kit · "
            r"terminales axiales estañados preformados a paso estándar THT."
        ),
    },
    {
        "id": "18_pulsador",
        "code": "E-06",
        "cat": "Electromecánica y Pasivos",
        "cat_col": "PinSat",
        "name": "Pulsador táctil 6 × 6 mm",
        "sub": "Interruptor momentáneo NA · SW1 y SW2 del shield",
        "qty": "2 uds.",
        "dims": "6,0 × 6,0 × 5,2 mm",
        "uso": "Shield UNO (SW1/SW2)",
        "fn": draw_pulsador_6x6,
        "front_lbl": "SUPERIOR (cuerpo y botón negros, 4 remaches, 4 patas)",
        "back_lbl": "INFERIOR (canales laterales y pares A–A / B–B unidos)",
        "front_cam": (-35.0, 34.0),
        "back_cam": (-35.0, 34.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{4 patillas metálicas THT (separación 6,5 × 4,5 mm, sin polaridad):} "
            r"\pExp{Par lateral A (2 patas izq.): unidas internamente} · "
            r"\pExp{Par lateral B (2 patas dcha.): unidas internamente}. "
            r"Al pulsar se cierra el contacto normalmente abierto (NA) entre A y B."
        ),
        "elementos": (
            r"Cuerpo cuadrado negro 6 × 6 mm con 4 remaches de esquina y botón cilíndrico negro (fiel a la foto real del kit) · "
            r"4 patillas plateadas laterales con hombro de tope · base trasera con dos rebajes longitudinales."
        ),
    },
    {
        "id": "19_potenciometro",
        "code": "E-07",
        "cat": "Electromecánica y Pasivos",
        "cat_col": "PinSat",
        "name": "Potenciómetro rotativo 10 kΩ",
        "sub": "Tipo Alps RK09K · Eje largo en D 30 mm · RV1 del shield",
        "qty": "1 ud.",
        "dims": "9,6 × 9,8 mm + eje 22",
        "uso": "Shield UNO (RV1)",
        "fn": draw_potenciometro_10k,
        "front_lbl": "FRONTAL (cuerpo negro '10K', eje largo en D, brida plateada)",
        "back_lbl": "TRASERA / INFERIOR (chapa plateada, 3 pines 1–2–3 + 2 pestañas)",
        "front_cam": (-42.0, 26.0),
        "back_cam": (-36.0, 28.0),
        "back_tf": dict(rx=180.0),
        "pines": (
            r"\textbf{3 terminales eléctricos en fila (paso 2,54 mm):} "
            r"\pMasa{1: Extremo izq. (GND)} · \pSat{2: Cursor central (salida analógica ADC)} · \pAlim{3: Extremo dcho. (VCC)}. "
            r"\textbf{2 pestañas metálicas laterales:} \pLibre{anclaje mecánico a PCB} (sin conexión eléctrica)."
        ),
        "elementos": (
            r"Cuerpo plástico negro rectangular marcado \texttt{10K} en el lomo · eje largo negro Ø 6 mm con rebaje en D y ranura para destornillador · "
            r"abrazadera y chapa trasera metálica plateada con 2 pestañas anchas de sujeción · 3 pines doblados a 90°."
        ),
    },
    {
        "id": "20_antena_borna",
        "code": "E-08",
        "cat": "Electromecánica y Pasivos",
        "cat_col": "PinAnt",
        "name": "Antena cable 17,5 cm y tira J1",
        "sub": "Cable monopolo λ/4 (433 MHz) y cabecera batería 2p",
        "qty": "1 + 1 ud.",
        "dims": "Cable 175 mm · J1 2p",
        "uso": "Satélite (ANT1 + J1)",
        "fn": draw_antena_y_borna,
        "front_lbl": "FRONTAL (cable 17,5 cm únicamente + tira macho J1 2 pines)",
        "back_lbl": "INFERIOR (punta pelada ANT1 y patillas +BAT / −GND de J1)",
        "front_cam": (-35.0, 30.0),
        "back_cam": (-35.0, 32.0),
        "back_tf": dict(ry=180.0),
        "pines": (
            r"\textbf{Antena (1 punto):} \pAnt{Únicamente un cable de 17,5 cm} con la punta pelada soldada al pad central \texttt{ANT1} (los 2 laterales son \pMasa{GND}). "
            r"\textbf{Cabecera batería J1 (2 pines macho, paso 2,54 mm):} \pAlim{1: +BAT□ (3,0–3,6 V hacia SW1)} · \pMasa{2: −GND}."
        ),
        "elementos": (
            r"Cable monopolo fino de 17,5 cm con punta estañada doblada 90° para soldar en \texttt{ANT1} (sin casquillos ni bornas) · "
            r"tira de 2 pines macho 2,54 mm para alimentación en \texttt{J1}."
        ),
    },
]


def _render_one_piece(idx):
    item = CATALOG[idx]
    pid = item["id"]
    fn = item["fn"]

    # 1. Vista frontal (Anverso / Cara A)
    az_f, el_f = item["front_cam"]
    sc_f = Scene3D(azim_deg=az_f, elev_deg=el_f, width=1080, height=760, auto_fit=True, margin_frac=0.075)
    fn(sc_f)
    p_front = os.path.join(OUT_DIR, f"{pid}_front.png")
    sc_f.render_png(p_front)

    # 2. Vista trasera (Reverso / Cara B — mismo modelo 3D volteado 180°)
    az_b, el_b = item["back_cam"]
    sc_b = Scene3D(azim_deg=az_b, elev_deg=el_b, width=1080, height=760, auto_fit=True, margin_frac=0.075)
    sc_b.push_tf(**item["back_tf"])
    fn(sc_b)
    sc_b.pop_tf()
    p_back = os.path.join(OUT_DIR, f"{pid}_back.png")
    sc_b.render_png(p_back)

    return pid


def generate_tex():
    total = len(CATALOG)

    # Índice visual compacto (tabla de 20 piezas en 2 columnas de 10)
    idx_rows_l = []
    idx_rows_r = []
    for k, it in enumerate(CATALOG):
        page_num = k + 3  # pág 1 portada, pág 2 índice visual, pág 3..22 piezas
        row = (
            f"\\textbf{{{it['code']}}} & {it['name']} & "
            f"\\texttt{{{it['dims']}}} & {it['qty']} & pág.~{page_num} \\\\"
        )
        if k < 10:
            idx_rows_l.append(row)
        else:
            idx_rows_r.append(row)

    # Páginas de cada pieza
    piece_pages = []
    for k, it in enumerate(CATALOG, start=1):
        pid = it["id"]
        piece_pages.append(
            f"\\piecepage{{{it['code']}}}{{{k}/{total}}}{{{it['cat']}}}{{{it['cat_col']}}}"
            f"{{{it['name']}}}{{{it['sub']}}}{{{it['qty']}}}{{{it['dims']}}}{{{it['uso']}}}"
            f"{{renders/catalogo/{pid}_front.png}}{{{it['front_lbl']}}}"
            f"{{renders/catalogo/{pid}_back.png}}{{{it['back_lbl']}}}"
            f"{{{it['pines']}}}{{{it['elementos']}}}\n"
        )

    # Miniaturas para la portada (rejilla 4×2 de piezas representativas)
    cover_thumbs = [
        ("01_placa_redonda", "Placa redonda"),
        ("05_pro_mini", "Pro Mini 3,3 V"),
        ("09_rfm69hw", "RFM69HW 433"),
        ("10_bmp280", "GY-BMP280"),
        ("11_mpu6050", "GY-521 MPU"),
        ("12_hw125_sd", "microSD HW-125"),
        ("06_ft232rl", "FT232RL YP-05"),
        ("07_arduino_uno", "Arduino UNO R3"),
    ]
    thumb_cells = []
    for i, (pid, lbl) in enumerate(cover_thumbs):
        sep = r" \\" if i == 3 else ("" if i == 7 else " & ")
        thumb_cells.append(
            f"\\begin{{minipage}}[c]{{3.85cm}}\\centering"
            f"\\includegraphics[width=3.80cm,height=2.90cm,keepaspectratio]{{renders/catalogo/{pid}_front.png}}\\\\[-1pt]"
            f"{{\\fontsize{{7.8pt}}{{8.8pt}}\\selectfont\\bfseries\\color{{LegoNavy}}{lbl}}}"
            f"\\end{{minipage}}{sep}"
        )
    thumbs_tex = "\n".join(thumb_cells)

    tex = r"""\documentclass[10pt,a4paper,landscape]{article}

\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[spanish,es-tabla]{babel}
\usepackage[a4paper,landscape,margin=0cm]{geometry}
\usepackage{helvet}
\renewcommand{\familydefault}{\sfdefault}
\usepackage{graphicx}
\usepackage{xcolor}
\usepackage{tikz}
\usetikzlibrary{calc,shapes.geometric,arrows.meta,positioning}
\usepackage[most]{tcolorbox}
\usepackage{array}
\usepackage{booktabs}
\usepackage{amssymb}
\usepackage{hyperref}

\DeclareUnicodeCharacter{2212}{\ensuremath{-}}
\DeclareUnicodeCharacter{25A1}{\ensuremath{\square}}
\DeclareUnicodeCharacter{2192}{\ensuremath{\rightarrow}}
\DeclareUnicodeCharacter{2194}{\ensuremath{\leftrightarrow}}
\DeclareUnicodeCharacter{00D7}{\ensuremath{\times}}
\DeclareUnicodeCharacter{00F8}{\o}
\DeclareUnicodeCharacter{00D8}{\O}
\DeclareUnicodeCharacter{03A9}{\ensuremath{\Omega}}
\DeclareUnicodeCharacter{00B5}{\ensuremath{\mu}}
\DeclareUnicodeCharacter{00B1}{\ensuremath{\pm}}
\DeclareUnicodeCharacter{03BB}{\ensuremath{\lambda}}
\DeclareUnicodeCharacter{00B0}{\ensuremath{^\circ}}
\DeclareUnicodeCharacter{2013}{--}
\DeclareUnicodeCharacter{00B7}{\ensuremath{\cdot}}
\DeclareUnicodeCharacter{2248}{\ensuremath{\approx}}

\pagestyle{empty}
\setlength{\parindent}{0pt}

% === Paleta Manual 3D LEGO ===
\definecolor{LegoBg}{HTML}{E9F3FC}
\definecolor{LegoPanel}{HTML}{D4E8FA}
\definecolor{LegoBlue}{HTML}{006CB7}
\definecolor{LegoNavy}{HTML}{102A4C}
\definecolor{LegoRed}{HTML}{D11013}
\definecolor{LegoYellow}{HTML}{FFCF00}
\definecolor{LegoGreen}{HTML}{1B8A4B}
\definecolor{LegoOrange}{HTML}{E06D10}
\definecolor{LegoInk}{HTML}{1A2433}
\definecolor{LegoMuted}{HTML}{56677D}
\definecolor{LegoCard}{HTML}{F7FAFE}

% === Paleta oficial de pines (AGENTS.md / guia_3D.pdf) ===
\definecolor{PinAlim}{HTML}{C81E1E}
\definecolor{PinMasa}{HTML}{19191E}
\definecolor{PinSpi}{HTML}{0D7878}
\definecolor{PinRadio}{HTML}{2563EB}
\definecolor{PinIic}{HTML}{168C46}
\definecolor{PinUart}{HTML}{5A6478}
\definecolor{PinSat}{HTML}{BE5A0A}
\definecolor{PinAnt}{HTML}{A06E00}
\definecolor{PinExp}{HTML}{734BA0}
\definecolor{PinAviso}{HTML}{B4146E}
\definecolor{PinLibre}{HTML}{9196A0}

\newtcbox{\pinpill}[1]{on line, arc=2pt, outer arc=2pt, colback=#1, colframe=#1,
  coltext=white, boxrule=0pt, left=2.4pt, right=2.4pt, top=0.8pt, bottom=0.8pt,
  boxsep=0pt, fontupper=\sffamily\bfseries\fontsize{7.0pt}{7.5pt}\selectfont}
\newcommand{\pAlim}[1]{\pinpill{PinAlim}{#1}}
\newcommand{\pMasa}[1]{\pinpill{PinMasa}{#1}}
\newcommand{\pSpi}[1]{\pinpill{PinSpi}{#1}}
\newcommand{\pRadio}[1]{\pinpill{PinRadio}{#1}}
\newcommand{\pIic}[1]{\pinpill{PinIic}{#1}}
\newcommand{\pUart}[1]{\pinpill{PinUart}{#1}}
\newcommand{\pSat}[1]{\pinpill{PinSat}{#1}}
\newcommand{\pAnt}[1]{\pinpill{PinAnt}{#1}}
\newcommand{\pExp}[1]{\pinpill{PinExp}{#1}}
\newcommand{\pAviso}[1]{\pinpill{PinAviso}{#1}}
\newcommand{\pLibre}[1]{\pinpill{PinLibre}{#1}}

% === Plantilla de ficha de verificación 3D (1 pieza por página horizontal A4) ===
% Uso: \piecepage{code}{idx}{cat}{catCol}{name}{sub}{qty}{dims}{uso}
%                {imgFront}{lblFront}{imgBack}{lblBack}{pines}{elementos}
\makeatletter
\newcommand{\piecepage}[9]{%
  \def\pp@code{#1}%
  \def\pp@idx{#2}%
  \def\pp@cat{#3}%
  \def\pp@catcol{#4}%
  \def\pp@name{#5}%
  \def\pp@sub{#6}%
  \def\pp@qty{#7}%
  \def\pp@dims{#8}%
  \def\pp@uso{#9}%
  \piecepage@cont
}
\newcommand{\piecepage@cont}[6]{%
\newpage
\begin{tikzpicture}[remember picture, overlay]
  % Fondo azul cielo suave
  \fill[LegoBg] (current page.south west) rectangle (current page.north east);

  % Cabecera azul marino + franja amarilla
  \fill[LegoNavy] (current page.north west) rectangle ($(current page.north east)+(0, -1.78cm)$);
  \fill[LegoYellow] ($(current page.north west)+(0, -1.78cm)$) rectangle ($(current page.north east)+(0, -1.94cm)$);

  % Pastilla código de pieza
  \node[anchor=west] at ($(current page.north west)+(0.75cm, -0.89cm)$) {%
    \begin{tcolorbox}[hbox, colback=\pp@catcol, colframe=white, boxrule=1.2pt, arc=4pt,
      left=7pt, right=7pt, top=3pt, bottom=3pt, boxsep=0pt]
      {\sffamily\bfseries\fontsize{11pt}{11pt}\selectfont\color{white}\pp@code}
    \end{tcolorbox}%
  };
  % Título y subtítulo
  \node[anchor=west, font=\sffamily\bfseries\fontsize{14.5pt}{15.5pt}\selectfont, text=white]
    at ($(current page.north west)+(2.75cm, -0.66cm)$) {\pp@name};
  \node[anchor=west, font=\sffamily\fontsize{8.5pt}{9.5pt}\selectfont, text=LegoYellow]
    at ($(current page.north west)+(2.75cm, -1.30cm)$) {\pp@sub};

  % Metadatos derecha (categoría, medidas, cantidad, índice)
  \node[anchor=east, align=right, font=\sffamily\fontsize{8.2pt}{10.5pt}\selectfont, text=white]
    at ($(current page.north east)+(-0.75cm, -0.89cm)$) {%
      \textbf{\pp@cat} \quad·\quad \pp@dims \quad·\quad \textbf{\pp@qty}\\%
      {\color{LegoPanel}\pp@uso \quad·\quad Ficha \pp@idx \quad·\quad $\square$ Verificada}%
    };

  % === PANEL IZQUIERDO: VISTA FRONTAL / ANVERSO ===
  \fill[white, rounded corners=9pt, draw=LegoBlue!45, line width=1.2pt]
    ($(current page.north west)+(0.70cm, -2.25cm)$) rectangle ($(current page.north west)+(14.65cm, -14.10cm)$);
  \fill[LegoBlue, rounded corners=5pt]
    ($(current page.north west)+(0.92cm, -2.45cm)$) rectangle ($(current page.north west)+(14.43cm, -3.05cm)$);
  \node[anchor=west, font=\sffamily\bfseries\fontsize{7.3pt}{8pt}\selectfont, text=white]
    at ($(current page.north west)+(1.15cm, -2.75cm)$) {DELANTE · #2};
  \node[anchor=center] at ($(current page.north west)+(7.675cm, -8.55cm)$) {%
    \includegraphics[width=13.3cm, height=10.55cm, keepaspectratio]{#1}%
  };

  % === PANEL DERECHO: VISTA TRASERA / REVERSO ===
  \fill[white, rounded corners=9pt, draw=PinSpi!55, line width=1.2pt]
    ($(current page.north west)+(15.05cm, -2.25cm)$) rectangle ($(current page.north east)+(-0.70cm, -14.10cm)$);
  \fill[PinSpi, rounded corners=5pt]
    ($(current page.north west)+(15.27cm, -2.45cm)$) rectangle ($(current page.north east)+(-0.92cm, -3.05cm)$);
  \node[anchor=west, font=\sffamily\bfseries\fontsize{7.3pt}{8pt}\selectfont, text=white]
    at ($(current page.north west)+(15.50cm, -2.75cm)$) {DETRÁS · #4};
  \node[anchor=center] at ($(current page.north west)+(22.025cm, -8.55cm)$) {%
    \includegraphics[width=13.3cm, height=10.55cm, keepaspectratio]{#3}%
  };

  % === FRANJA INFERIOR: PINES COMPLETOS + ELEMENTOS DESTACABLES ===
  \fill[white, rounded corners=8pt, draw=LegoBlue!35, line width=1.0pt]
    ($(current page.south west)+(0.70cm, 0.55cm)$) rectangle ($(current page.south east)+(-0.70cm, 6.55cm)$);

  % Subcaja izquierda: Todos los pines (ancho 17.6 cm)
  \node[anchor=north west, text width=17.6cm, font=\sffamily\fontsize{7.6pt}{10.5pt}\selectfont, text=LegoInk]
    at ($(current page.south west)+(0.95cm, 6.32cm)$) {%
      {\bfseries\color{LegoNavy}\fontsize{8.4pt}{9pt}\selectfont TODOS LOS PINES DE LA PIEZA}\\[3pt]
      #5
    };

  % Separador vertical
  \draw[LegoBlue!25, line width=0.9pt]
    ($(current page.south west)+(18.85cm, 0.80cm)$) -- ($(current page.south west)+(18.85cm, 6.30cm)$);

  % Subcaja derecha: Elementos destacables del modelo 3D (ancho 9.4 cm con margen seguro)
  \node[anchor=north west, text width=9.4cm, font=\sffamily\fontsize{7.5pt}{10.4pt}\selectfont, text=LegoInk]
    at ($(current page.south west)+(19.10cm, 6.32cm)$) {%
      {\bfseries\color{LegoNavy}\fontsize{8.4pt}{9pt}\selectfont ELEMENTOS DESTACABLES EN EL MODELO 3D}\\[3pt]
      #6
    };
\end{tikzpicture}%
\null
}
\makeatother

\begin{document}

% ===========================================================================
% PÁGINA 1: PORTADA DEL CATÁLOGO DE VERIFICACIÓN 3D
% ===========================================================================
\begin{tikzpicture}[remember picture, overlay]
  \fill[LegoBg] (current page.south west) rectangle (current page.north east);
  \fill[LegoNavy] (current page.north west) rectangle ($(current page.north east)+(0, -2.5cm)$);
  \fill[LegoYellow] ($(current page.north west)+(0, -2.5cm)$) rectangle ($(current page.north east)+(0, -2.75cm)$);

  \node[anchor=west] at ($(current page.north west)+(1.0cm, -1.25cm)$) {%
    \begin{tcolorbox}[hbox, colback=LegoRed, colframe=white, boxrule=1.8pt, arc=4pt,
      left=9pt, right=9pt, top=4pt, bottom=4pt, boxsep=0pt]
      {\sffamily\bfseries\fontsize{13pt}{13pt}\selectfont\color{white}CANSAT 3D}
    \end{tcolorbox}%
  };
  \node[anchor=west, font=\sffamily\bfseries\fontsize{19pt}{21pt}\selectfont, text=white]
    at ($(current page.north west)+(5.0cm, -0.98cm)$) {CATÁLOGO 3D DE PIEZAS · VERIFICACIÓN PREVIA AL MONTAJE};
  \node[anchor=west, font=\sffamily\fontsize{10pt}{11pt}\selectfont, text=LegoYellow]
    at ($(current page.north west)+(5.0cm, -1.72cm)$) {KIT CANSAT ESERO ESPAÑA 2026/27 · 20 MODELOS 3D (DELANTE + DETRÁS) · TODOS LOS PINES Y COMPONENTES};

  % Panel izquierdo explicativo
  \node[anchor=north west] at ($(current page.north west)+(1.0cm, -3.35cm)$) {%
    \begin{tcolorbox}[width=10.3cm, colback=white, colframe=LegoBlue, boxrule=1.4pt, arc=10pt,
      left=10pt, right=10pt, top=9pt, bottom=9pt]
      {\sffamily\bfseries\fontsize{11.5pt}{13pt}\selectfont\color{LegoNavy}Objetivo de este catálogo}\\[6pt]
      {\fontsize{8.8pt}{12.5pt}\selectfont\color{LegoInk}
      Este documento reúne los \textbf{20 modelos 3D procedurales} de todas las piezas físicas del kit ESERO para tu verificación visual \emph{antes} de integrarlos en el manual de montaje paso a paso estilo LEGO.\\[7pt]
      \textbf{Cada ficha incluye:}\\[3pt]
      \textbf{1. Vista frontal (delante / Cara A)} con todos los ICs (TQFP, SOIC, SSOP, QFN, SOT-23, SOT-223), LEDs, resistencias, condensadores, cristales, pulsadores, zócalos, taladros y serigrafía en perspectiva real.\\[4pt]
      \textbf{2. Vista trasera (detrás / Cara B)} generada volteando 180° el mismo modelo 3D: pads pasantes, soldaduras, pistas clave, patillas de pines, serigrafía trasera y detalles físicos (base abierta del zumbador, tabla 433 MHz del RFM69HW, \texttt{YP-05}, \texttt{The Simple Pro-Mini}, etc.).\\[4pt]
      \textbf{3. Patillaje completo} con la paleta oficial sincronizada con \texttt{guia\_3D.pdf}:\\[5pt]
      \pAlim{3,3 V / VCC}\ \pMasa{GND}\ \pSpi{SPI}\ \pRadio{Radio}\ \pIic{I2C}\ \pUart{UART}\\[3pt]
      \pSat{BZ1 / SD}\ \pAnt{ANT}\ \pExp{Ampliación}\ \pAviso{Aviso crítico}\ \pLibre{NC / Libre}}
    \end{tcolorbox}%
  };

  % Tarjeta derecha: mosaico 4x2 de modelos reales
  \fill[white, rounded corners=12pt, draw=LegoBlue!40, line width=1.4pt]
    ($(current page.north west)+(11.8cm, -3.35cm)$) rectangle ($(current page.north east)+(-1.0cm, -17.6cm)$);
  \node[anchor=north, font=\sffamily\bfseries\fontsize{10pt}{11pt}\selectfont, text=LegoNavy]
    at ($(current page.north west)+(20.25cm, -3.75cm)$) {MUESTRA DE MODELOS 3D DEL CATÁLOGO (ESCALA REAL EN mm)};
  \node[anchor=center] at ($(current page.north west)+(20.25cm, -10.85cm)$) {%
    \renewcommand{\arraystretch}{2.1}
    \begin{tabular}{cccc}
""" + thumbs_tex + r"""
    \end{tabular}
  };

  % Banda inferior
  \fill[white, rounded corners=8pt, draw=LegoBlue!30, line width=1pt]
    ($(current page.south west)+(1.0cm, 0.70cm)$) rectangle ($(current page.south east)+(-1.0cm, 2.25cm)$);
  \node[anchor=west, font=\sffamily\fontsize{9pt}{11pt}\selectfont, text=LegoNavy]
    at ($(current page.south west)+(1.45cm, 1.48cm)$) {%
      \textbf{CÓDIGO REUTILIZABLE:} \texttt{montaje\_lego/piezas\_3d/} (\texttt{engine.py}, \texttt{placas.py}, \texttt{micros.py}, \texttt{radio\_sensores.py}, \texttt{pasivos\_electromec.py})
    };
  \node[anchor=east, font=\sffamily\bfseries\fontsize{9pt}{10pt}\selectfont, text=LegoBlue]
    at ($(current page.south east)+(-1.45cm, 1.48cm)$) {20 piezas · 40 vistas 3D};
\end{tikzpicture}
\null

% ===========================================================================
% PÁGINA 2: ÍNDICE GENERAL DE LAS 20 PIEZAS DEL KIT
% ===========================================================================
\newpage
\begin{tikzpicture}[remember picture, overlay]
  \fill[LegoBg] (current page.south west) rectangle (current page.north east);
  \fill[LegoNavy] (current page.north west) rectangle ($(current page.north east)+(0, -1.85cm)$);
  \fill[LegoYellow] ($(current page.north west)+(0, -1.85cm)$) rectangle ($(current page.north east)+(0, -2.02cm)$);
  \node[anchor=west, font=\sffamily\bfseries\fontsize{16pt}{18pt}\selectfont, text=white]
    at ($(current page.north west)+(0.9cm, -0.92cm)$) {ÍNDICE DE PIEZAS Y LISTA DE VERIFICACIÓN};
  \node[anchor=east, font=\sffamily\fontsize{9.5pt}{10pt}\selectfont, text=LegoYellow]
    at ($(current page.north east)+(-0.9cm, -0.92cm)$) {4 PLACAS · 4 MICROS/USB · 4 RADIO/SENSORES · 8 ELECTROMECÁNICA/PASIVOS};

  % Tabla izquierda (piezas 1..10)
  \node[anchor=north west] at ($(current page.north west)+(0.8cm, -2.55cm)$) {%
    \begin{tcolorbox}[width=13.8cm, colback=white, colframe=LegoBlue, boxrule=1.2pt, arc=8pt,
      title={\sffamily\bfseries\small PLACAS PCB · MICROCONTROLADORES · RADIO (P-01 a R-02)},
      coltitle=white, colbacktitle=LegoBlue, left=5pt, right=5pt, top=7pt, bottom=7pt]
      \renewcommand{\arraystretch}{1.48}
      {\fontsize{7.5pt}{9pt}\selectfont
      \begin{tabular}{@{}l p{4.25cm} p{3.45cm} c r@{}}
        \toprule
        \textbf{Cód.} & \textbf{Pieza} & \textbf{Dimensiones} & \textbf{Cant.} & \textbf{Ficha} \\
        \midrule
""" + "\n".join(idx_rows_l) + r"""
        \bottomrule
      \end{tabular}}
    \end{tcolorbox}%
  };

  % Tabla derecha (piezas 11..20)
  \node[anchor=north east] at ($(current page.north east)+(-0.8cm, -2.55cm)$) {%
    \begin{tcolorbox}[width=13.8cm, colback=white, colframe=PinSpi, boxrule=1.2pt, arc=8pt,
      title={\sffamily\bfseries\small SENSORES · ELECTROMECÁNICA · PASIVOS (R-03 a E-08)},
      coltitle=white, colbacktitle=PinSpi, left=5pt, right=5pt, top=7pt, bottom=7pt]
      \renewcommand{\arraystretch}{1.48}
      {\fontsize{7.5pt}{9pt}\selectfont
      \begin{tabular}{@{}l p{4.25cm} p{3.45cm} c r@{}}
        \toprule
        \textbf{Cód.} & \textbf{Pieza} & \textbf{Dimensiones} & \textbf{Cant.} & \textbf{Ficha} \\
        \midrule
""" + "\n".join(idx_rows_r) + r"""
        \bottomrule
      \end{tabular}}
    \end{tcolorbox}%
  };

  % Nota de fidelidad hardware abajo
  \fill[white, rounded corners=8pt, draw=LegoBlue!30, line width=1pt]
    ($(current page.south west)+(0.8cm, 0.70cm)$) rectangle ($(current page.south east)+(-0.8cm, 2.55cm)$);
  \node[anchor=west, text width=27.2cm, font=\sffamily\fontsize{8.5pt}{12pt}\selectfont, text=LegoInk]
    at ($(current page.south west)+(1.15cm, 1.62cm)$) {%
      \textbf{Criterio de fidelidad física:} todos los modelos 3D se han contrastado contra las fotografías reales de \texttt{fotos/} y \texttt{pruebas\_hardware/INFORME\_REDONDA\_2026-11-27\_v2.md} (incluyendo detalles que los dibujos 2D simplificados omitían: base abierta con PCB verde del zumbador pasivo, palanca con muesca en V y collarines del DPDT, cuerpo negro \texttt{10K} con eje largo del potenciómetro, 35 pads del \emph{Simple Pro-Mini}, 19,7 × 16,0 mm reales del RFM69HW con tabla \texttt{433MHz} en reverso, 4×\texttt{103} + 2×MLCC del GY-BMP280, y puente dorado \texttt{AMS1117} del HW-125).
    };
\end{tikzpicture}
\null

% ===========================================================================
% FICHAS DE VERIFICACIÓN (20 PIEZAS, PÁGINAS 3..22)
% ===========================================================================
""" + "\n".join(piece_pages) + r"""
\end{document}
"""

    tex_path = os.path.join(HERE, "catalogo_piezas_3d.tex")
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(tex)
    print(f"Generado {tex_path} ({total} piezas)")


def main():
    n_workers = min(os.cpu_count() or 4, 8)
    print(f"Renderizando {len(CATALOG)} piezas ({len(CATALOG)*2} vistas 3D) en {n_workers} procesos...")
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for pid in ex.map(_render_one_piece, range(len(CATALOG))):
            print(f"  OK {pid} (front + back)")
    generate_tex()


if __name__ == "__main__":
    main()
