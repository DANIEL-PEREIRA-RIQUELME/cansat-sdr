<div align="justify">

# Third-Party Materials & Attribution

Este repositorio incluye o referencia documentación técnica, librerías y normativas de terceros. Todos los derechos pertenecen a sus respectivos autores y entidades. **Ningún PDF de terceros bajo `kit/` o `referencias/` está cubierto por la licencia CC BY 4.0** de la documentación original.

## Estándares y normativa externa (NO redistribuidos aquí)

Los siguientes documentos prohíben su redistribución directa, por lo que **no se incluyen en el repositorio**. Consúltalos en sus fuentes oficiales:

| Documento | Entidad | URL oficial |
|---|---|---|
| **ETSI EN 300 220-1 V3.1.1** (SRD 25–1000 MHz) | ETSI | https://www.etsi.org/standards-search |
| **SD Physical Layer Simplified Specification** | SD Association | https://www.sdcard.org/downloads/pls/ |
| **ERC Recommendation 70-03** (bandas SRD Europa) | CEPT / ECO | https://docdb.cept.org/document/845 |
| **CNAF** (Cuadro Nacional de Atribución de Frecuencias) | Gobierno de España | https://avancedigital.mineco.gob.es/espectro/Paginas/cnaf.aspx |

## Hojas de datos, esquemas y referencias de componentes (en `kit/*/`)

Las hojas de datos y esquemas de fabricantes se conservan únicamente con fines educativos y de verificación técnica:

- **Semtech SX1231 / SX1231H** (rev. 2) — Semtech Corporation
- **HopeRF RFM69HW / RFM69HCW** — Hope Microelectronics
- **Bosch Sensortec BMP280** — Bosch Sensortec GmbH
- **Handsontec GY-BMP280** (módulo) — Handsontec
- **InvenSense MPU-6050** (Product Specification & Register Map) y **GY-521** — TDK InvenSense / terceros
- **AMS1117** (en `kit/microsd_hw125/AMS1117_datasheet.pdf`) — Advanced Monolithic Systems
- **SN74LVC125A** y módulo genérico microSD SPI — Texas Instruments / referencia OCW
- **Microchip ATmega328P**, **MIC5205**, **Arduino Pro Mini v14** y referencia **Components101** (`Arduino_Pro_Mini_datasheet_components101.pdf`) — Microchip Technology / SparkFun Electronics / Components101
- **Arduino UNO R3** (datasheet y esquema oficial), esquema clon **CH340G** y **WCH CH340** — Arduino / WCH / Mischianti
- **FTDI FT232RL**, esquema módulo rojo (`FT232RL_modulo_rojo_schematic.pdf`) y esquema **FTDI Basic** (`FTDI_Basic_SparkFun_schematic.pdf`) — FTDI / Waveshare / SparkFun
- **Cable USB A–B** (`Cable_USB_A_B_ref.pdf`) — Farnell / Newark
- **Referencias comerciales de pasivos/electromecánica** (zumbador CUI CEM-1203(42), interruptor DPDT, tiras de pines/jumpers, LED 5 mm, resistencias, pulsador 6×6, potenciómetro Alps RK09K) — sus respectivos fabricantes.

## Librerías incluidas para compilar `cansat_mision.ino`

| Librería | Ubicación | Licencia |
|---|---|---|
| `Adafruit_BMP280_Library` | `kit/bmp280/codigo/Adafruit_BMP280_Library/` | MIT |
| `Adafruit_BusIO` | `kit/bmp280/codigo/Adafruit_BusIO/` | MIT |
| `Adafruit_Sensor` | `kit/bmp280/codigo/Adafruit_Sensor/` | Apache-2.0 |
| `SD` 1.3.0 | `kit/microsd_hw125/codigo/SD-1.3.0/` | GPL-3.0 (Arduino) |

## Material educativo y plantillas

- **ESERO Spain / ESA CanSat** — Bases, guía `T11` y documentación de referencia en [`referencias/`](referencias/README.md).
- **CEPT Report 85** y estudio **GranaSAT SDR 2016** — en [`referencias/`](referencias/README.md).
- **Plantilla LaTeX TeXtured** — Base visual de `guia/guia_3D.tex` y `kit/rfm69hw/guia_radio/guia_radio.tex`. Los archivos `guia/LICENSE` y `kit/rfm69hw/guia_radio/LICENSE` (CC0 1.0) aplican **únicamente a la plantilla base** `TeXtured`; la prosa, figuras y PDFs originales se distribuyen bajo **CC BY 4.0** (ver [`LICENSE`](LICENSE)).
- **Protocolo LowPowerLab RFM69 v1.6.0** — Compatibilidad de formato de paquete en `firmware/libraries/Rfm69Lite/` (implementación propia multi-instancia sin estado estático).

</div>
