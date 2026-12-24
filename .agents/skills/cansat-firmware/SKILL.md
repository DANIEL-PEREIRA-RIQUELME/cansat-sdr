---
name: cansat-firmware
description: >-
  Desarrollo, compilación con arduino-cli, protocolo serie y carga en placa
  (SoftBoot + cargar.py) de los sketches Arduino Pro Mini 3.3 V / 8 MHz. Activar
  al editar firmware/, pruebas_resiliencia/firmware/ o librerías Rfm69Lite.
---

<div align="justify">

# Skill: Firmware Arduino Pro Mini 3,3 V / 8 MHz

## Compilación verificada (siempre con `make`)
- **FQBN exacto:** `arduino:avr:pro:cpu=8MHzatmega328`
- **Librerías locales:** `--libraries firmware/libraries` (`Rfm69Lite`, `CansatBoard.h`, `SoftBoot`).
- **Comandos silenciosos:**
  - `make fw-res` → compila `tx_resiliencia.ino` (el más usado en banco y `panel_web`).
  - `make fw` → compila `tx_resiliencia`, `tx_node` y `rx_node` (con salida a `<sketch>/build/`).
  - `make fw-mision` → compila `firmware/cansat_mision/cansat_mision.ino` (requiere `kit/bmp280/codigo` y `kit/microsd_hw125/codigo/SD-1.3.0`; salida a `firmware/cansat_mision/build/`).
- Comprobar siempre que la RAM global quede cómodamente por debajo del 70 % (< 1 400 B de 2 048 B en ATmega328P) y usar `F("...")` / `PROGMEM` para cadenas y tablas.

## Mapa de pines (`firmware/libraries/Rfm69Lite/src/CansatBoard.h`)
- `RADIO_A_NSS = 10`, `RADIO_A_RST = 3`, `RADIO_A_DIO0 = 0xFF`, `RADIO_A_DIO2 = 0xFF`
- `SD_CS = 4` (siempre subir `SD_CS = HIGH` antes de `SPI.begin()` / `radio.begin()`)
- `BUZZER_PIN = 6` (**pasivo**, usar `tone(6, freq, ms)` / `noTone(6)`)
- `MPU_INT_PIN = 2`, `STATUS_LED = 9` (`D13` es `SCK` SPI)
- **Prohibido:** nunca poner `D5` como `OUTPUT LOW` (reset directo) ni usar `115200 baud` (usar `SERIAL_BAUD = 38400`).

## Protocolo serie de `tx_resiliencia.ino` (`38400 baud`, LF)
- Radio: `id A|B`, `f <Hz>` (`433050000..434790000`), `p <dBm>` (`-2..13`, `unlock|lock` hasta `+20`), `m 1k2|4k8|55k|100k|150k|250k|300k`, `br <bps>`, `fd <Hz>`, `sh 0..3`, `mod fsk|ook`, `dc 0|1|2`, `ramp 0..15`, `per <ms>`, `len 0..61`, `pat 0..3`, `off <ms>`, `sync`, `v on|off`, `tx on|off`, `cw on|off`, `run <R00..R12>`, `stop`, `?`, `help`, `temp`, `dump`.
- Periféricos (usados por `panel_web/`): `bz <Hz> [ms]|off` (libera `D6` a `INPUT`), `rgb <0|1> <0|1> <0|1>` (`A3/A2/A1`), `led on|off` (`D9`), `txled on|off` (destello azul en cada TX), `txbip on|off` (clic 15 ms tras TX si `per >= 100`). Reportados en `?` con `# io rgb=... led=... txled=... txbip=...`.
- Bootloader sin DTR: enviar `!BOOT` (sin `\n` requerido) o usar `python3 firmware/herramientas/cargar.py`.
- **Al añadir un comando nuevo:** actualizar también `printHelp()`, `panel_web/index.html` si aplica, y compilar con `make fw-res`.

</div>
