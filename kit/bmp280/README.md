<div align="justify">

# Sensor GY-BMP280 (presión y temperatura)

El GY-BMP280 es un módulo que integra el barómetro Bosch BMP280: una membrana de silicio con resistencias piezorresistivas, un conversor analógico-digital de hasta 20 bits y coeficientes de calibración grabados en fábrica. El módulo de 6 pines no incluye regulador de tensión; el chip recibe la tensión de VCC directamente y opera entre 1,71 V y 3,6 V. La comunicación se realiza por I2C o SPI; en la configuración del módulo, CSB está unido a VCC (modo I2C) y SDO a GND (dirección `0x76`). La librería de Adafruit aplica la compensación del fabricante y entrega presión en hPa y temperatura en °C.

| Foto del módulo | Esquema del módulo | Imagen del sensor (datasheet) |
|---|---|---|
| ![foto](../../guia/img_3d/kit/bmp280/foto.png) | ![esquema](../../guia/img_3d/kit/bmp280/imagen_modulo_esquema.png) | ![datasheet](imagen_datasheet.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Alimentación del chip (VDD) | 1,71 – 3,6 V |
| Tensión en el kit | 3,3 V |
| Rango de presión | 300 – 1100 hPa |
| Rango de temperatura | −40 a +85 °C |
| Resolución del ADC | hasta 20 bits |
| Dirección I2C | `0x76` (SDO a GND) |
| Registro `id` (`0xD0`) | `0x58` |
| Interfaz | I2C o SPI |

## Patillaje

| Pin | Señal | Función |
|---|---|---|
| 1 | VCC | Alimentación; 1,71–3,6 V (en el kit: 3,3 V) |
| 2 | GND | Masa |
| 3 | SCL | Reloj I2C |
| 4 | SDA | Datos I2C |
| 5 | CSB | A VCC en el módulo: selecciona la interfaz I2C |
| 6 | SDO | A GND en el módulo: fija la dirección `0x76`; a VCC: `0x77` |

El módulo lleva resistencias de 10 kΩ a VCC en SDA, SCL y CSB, por lo que no se requieren pull-ups externos en el bus I2C.

## Uso en el kit

El GY-BMP280 se monta en el satélite (placa redonda), en la huella **J\_BMP280**, compartiendo el bus I2C del Pro Mini (A4 SDA, A5 SCL) con el GY-521 a 3,3 V. Es el sensor primario de misión: mide presión y temperatura durante el descenso para calcular la altitud barométrica mediante la fórmula internacional h = 44 330 [1 − (P/P₀)^(1/5,255)] m; el firmware toma P₀ como la media de ocho lecturas al arrancar. Consulta la [guía](../../guia/guia_3D.pdf) para el detalle de la puesta en marcha y el programa de misión.

## Documentación

| Archivo | Contenido |
|---|---|
| [BMP280_datasheet_BST-BMP280-DS001.pdf](BMP280_datasheet_BST-BMP280-DS001.pdf) | Hoja de datos del BMP280 (Bosch Sensortec) |
| [GY-BMP280_modulo_Handsontec.pdf](GY-BMP280_modulo_Handsontec.pdf) | Guía del módulo GY-BMP280 de 6 pines: patillaje, esquema y ejemplo (Handsontec) |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | Origen de cada archivo de documentación |
| [codigo/](codigo/) | Librerías Adafruit_BMP280_Library, Adafruit_Sensor y Adafruit_BusIO |
| [imagen_modulo_patillaje.png](imagen_modulo_patillaje.png) | Diagrama local de patillaje del módulo GY-BMP280 |

</div>
