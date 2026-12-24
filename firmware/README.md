<div align="justify">

# firmware/

Sketches de Arduino del proyecto. El código y los comentarios están en inglés. Los pines están en [`libraries/Rfm69Lite/src/CansatBoard.h`](libraries/Rfm69Lite/src/CansatBoard.h) y coinciden con las placas redonda y cuadrada (Apéndice A de la [guía](../guia/guia_3D.pdf)).

| Sketch | Placa | Para qué |
|---|---|---|
| [`rfm69_register_dump/`](rfm69_register_dump/) | Pro Mini | Comprueba el SPI de las radios A y B y lee `RegVersion` (0x24 = SX1231/RF69). **No transmite**. Es lo primero que se carga |
| [`tx_node/`](tx_node/) | Pro Mini | Transmisor de una o dos radios: tramas numeradas o portadora continua (CW). Consola serie y `SoftBoot` (`!BOOT`) |
| [`rx_node/`](rx_node/) | Pro Mini (segundo) | Receptor de referencia: CSV con RSSI, huecos de secuencia (paquetes perdidos), FEI y `SoftBoot` (`!BOOT`) |
| [`cansat_mision/`](cansat_mision/) | Pro Mini (satélite) | Programa de vuelo: BMP280 + MPU-6050 + microSD + radio + zumbador (`D6`) + LED RGB (`S12`: `A3/A2/A1`) + `SoftBoot` (`!BOOT`). Arranque verde/1 bip OK (rojo/2 bips si falla), destello azul + bip corto opcional (`BIP_TX`) en cada TX y baliza magenta + pitidos tras aterrizar |
| [`pruebas/`](pruebas/) | Pro Mini / UNO | Un programa corto por componente (`i2c_scanner`, `bmp280_test`, `mpu6050_test`, `sd_test`, `zumbador_test`, `interruptor_test`, `shield_test`, `radio_hola_tx`, `radio_hola_rx`) más `diagnostico_redonda`, `sondeo_pines_redonda` y `sondeo_profundo` |
| [`libraries/Rfm69Lite/`](libraries/Rfm69Lite/) | — | Controlador propio del RFM69HW. **Sin estado estático**, para tener dos radios en el mismo bus SPI. Trama compatible con la librería LowPowerLab sin cifrado |
| [`libraries/SoftBoot/`](libraries/SoftBoot/) | — | `!BOOT` por serie → salta al *bootloader* (`0x7800`). Para cargar sin reset manual, ya que `P1.1`/`F6` (DTR) van a GND por diseño en ambas PCB (ver apéndice A de la [guía](../guia/guia_3D.pdf)) |
| [`herramientas/`](herramientas/) | PC | `cargar.py` (cargador STK500 sin avrdude, con verificación y log serie), `ft232_pines.py` (lee las patillas del FT232RL), `sonda_reset.py` (sondea `?` y pulsos DTR/RTS hacia `ATmegaBOOT`) |

**Estado:** todos los sketches usan el mapa de pines verificado de [`CansatBoard.h`](libraries/Rfm69Lite/src/CansatBoard.h) (incluidos `LED_R_PIN=A3`, `LED_G_PIN=A2`, `LED_B_PIN=A1`, `BUZZER_PIN=6` y `STATUS_LED=9`). Ocupación de memoria de referencia en el capítulo 2 de la [guía](../guia/guia_3D.pdf). Los programas con barómetro o microSD (`cansat_mision`, `bmp280_test`, `diagnostico_redonda`, `sd_test`, `sondeo_*`) requieren `--libraries kit/bmp280/codigo --library kit/microsd_hw125/codigo/SD-1.3.0` (ya incluidos en `build.sh` y en `make fw-mision`).

## Instalar y cargar (Windows)

**Con Arduino IDE 2.x:**
1. Copia `firmware/libraries/Rfm69Lite` y `firmware/libraries/SoftBoot` en `Documentos\Arduino\libraries\`.
2. Placa: *Arduino Pro or Pro Mini*. Procesador: *ATmega328P (3.3V, 8 MHz)*.
3. Puerto: el COM/ttyUSB del FT232RL (sin conectar `DTR` a `P1.1`).
4. Monitor serie a **38400 baudios** y fin de línea *Nueva línea*.

**Con arduino-cli / `cargar.py`** (las PCB del kit no tienen auto-reset; usa `SoftBoot` + `cargar.py` o reset manual):

```bash
make fw && make fw-mision
python3 firmware/herramientas/cargar.py firmware/cansat_mision/build --port /dev/ttyUSB0   # o firmware/tx_node/build, firmware/rx_node/build, COM5 en Windows
```

## Consola de `tx_node` (38400 baudios, fin de línea LF)

```text
help                      lista de comandos
?                         estado de las dos radios
sel a | sel b | sel ab    a que radio(s) van los comandos siguientes (acepta mayúsculas)
m 1k2 | m 55k | m 4k8     perfil: 1,2 kbit/s Fdev 50 kHz | 55,5 kbit/s Fdev 50 kHz | 4,8 kbit/s Fdev 5 kHz GFSK BT0,5
f 433920000               frecuencia en Hz (paso 61,035 Hz)
br <bps> / fd <Hz>        bitrate y desviación personalizados
sh 0..3 / bw <hex>        filtro gaussiano (shaping) y RegRxBw en hex
p 0                       potencia en dBm (-2..+20). Arranca en 0 dBm
per 1000                  un paquete por segundo
len 50                    rellenar el payload hasta 50 bytes
off 0 / sync              desfase de arranque y arranque sincronizado de las radios
tx on | tx off            enviar paquetes
cw c | cw hi | cw lo      portadora en f0, f0+Fdev, f0-Fdev (hi/lo necesitan DIO2)
cw off                    parar la portadora
v on | v off              activar/desactivar líneas TX por consola
temp / dump               temperatura interna aproximada y volcado de registros
```

Payload de cada paquete (ASCII): `CS,<id>,<seq>,<ms>,<pwr_dBm>,<freq_kHz>,<vcc_mV>`. Es el formato de este proyecto, no el de ningún firmware del kit.

Ejemplo para T07 (dos radios a 100 kHz transmitiendo a la vez):

```text
sel ab
m 1k2
p 0
per 1000
sel a
f 433900000
sel b
f 434000000
sel ab
sync
tx on
```

## Consola de `rx_node`

Comandos: `?`, `help`, `m 1k2|55k|4k8`, `f <Hz>`, `br <bps>`, `fd <Hz>`, `bw <hex>`, `net <id>`, `boost on|off`, `fei on|off`, `stat <s>`, `reset`, `dump`.

Salida en CSV: `RX,<ms>,<from>,<to>,<len>,<rssi>,<id>,<seq>,<gap>,<payload>` y `STAT,<ms>,<id>,<rx>,<lost>,<PER%>`. Para registrarla: `pruebas_resiliencia/analisis/serial_logger.py`.

</div>
