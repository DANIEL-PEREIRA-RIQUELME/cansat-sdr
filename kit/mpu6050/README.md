<div align="justify">

# GY-521 (MPU-6050): acelerómetro y giróscopo

Módulo con el InvenSense MPU-6050: un acelerómetro y un giróscopo MEMS de tres ejes con conversores de 16 bits y un sensor de temperatura en un encapsulado de 4 × 4 mm. Cada sensor es una estructura de silicio suspendida cuyo desplazamiento, por aceleración o por giro, cambia una capacidad que se digitaliza. El chip trabaja entre 2,375 y 3,46 V; el módulo incluye un regulador de 3,3 V y resistencias de *pull-up* de 4,7 kΩ en SDA y SCL, por lo que admite 3,3–5 V en VCC. Se lee por I2C sin librería: se despierta escribiendo `0x00` en `PWR_MGMT_1` (`0x6B`) y se leen 14 bytes a partir de `ACCEL_XOUT_H` (`0x3B`).

| Módulo del kit | Ejes de medida | Esquema del módulo |
|:-:|:-:|:-:|
| ![foto](../../guia/img_3d/kit/mpu6050/foto.png) | ![ejes](../../guia/img_3d/kit/mpu6050/imagen_datasheet_ejes.png) | ![esquema](imagen_modulo_esquema.png) |

## Datos

| Parámetro | Valor |
|---|---|
| Alimentación del módulo | 3,3–5 V (regulador de 3,3 V) |
| Alimentación del chip | 2,375–3,46 V |
| Dirección I2C | `0x68` (AD0 a GND en el módulo) |
| `WHO_AM_I` (registro `0x75`) | `0x68` |
| Acelerómetro | ±2 / ±4 / ±8 / ±16 g |
| Giróscopo | ±250 / ±500 / ±1000 / ±2000 °/s |
| Temperatura | T = valor / 340 + 36,53 °C |
| Rangos en `cansat_mision` | ±16 g, ±1000 °/s |

## Patillaje

| Pin | Señal | Función |
|:-:|---|---|
| 1 | VCC | 3,3–5 V |
| 2 | GND | masa |
| 3 | SCL | reloj I2C (A5 del Pro Mini) |
| 4 | SDA | datos I2C (A4 del Pro Mini) |
| 5 | XCL | I2C auxiliar (sin uso) |
| 6 | XDA | I2C auxiliar (sin uso) |
| 7 | AD0 | bit bajo de la dirección |
| 8 | INT | interrupción conectada en cobre a `D2` en ambas PCB (sin uso por firmware actual) |

## Uso en el kit

Va en el satélite (placa redonda), en el conector `MPU_6050` de la cara B, alimentado a 3,3 V y compartiendo el bus I2C con el GY-BMP280. Al ir boca abajo, con la cara A de la placa hacia arriba mide a_z ≈ −1 g en reposo. Programa de prueba: [`mpu6050_test`](../../firmware/pruebas/mpu6050_test/). Detalle en la [guía](../../guia/guia_3D.pdf), capítulo 5.

## Documentación

| Archivo | Contenido |
|---|---|
| [MPU-6000_MPU-6050_Product_Specification.pdf](MPU-6000_MPU-6050_Product_Specification.pdf) | especificación del MPU-6050 (InvenSense) |
| [MPU-6000_MPU-6050_Register_Map.pdf](MPU-6000_MPU-6050_Register_Map.pdf) | mapa de registros (InvenSense) |
| [GY-521_modulo_esquema.pdf](GY-521_modulo_esquema.pdf) | esquema del módulo GY-521 |
| [FUENTES_datasheets.md](FUENTES_datasheets.md) | origen de cada documento |

</div>
