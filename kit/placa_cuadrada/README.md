<div align="justify">

# Placa cuadrada (`2250789A_Y6`) — estación de tierra

Placa de circuito impreso cuadrada del kit que actúa como estación de tierra receptora. Comparte la misma base esquemática que la placa redonda e integra la huella SMD `U1` (cara A) para la radio RFM69HW, el zócalo `SH1` para el Arduino Pro Mini, el conector de programación `P1` para el FT232RL, el conector SPI `SD_ADAPTER1` (serigrafía recortada como `ADAPTER1` en el borde izquierdo) y bloques de expansión (`J_BMP280`, `MPU_6050`, `I2C_1`/`I2C_2`, `A0`–`A3`, `D7`/`D6`, `SERIE1`, `SW1`, `J1`). `J_ANT1`, en el borde inferior de la cara B, admite un hilo de 17,3 cm o un conector SMA de borde.

El patillaje completo verificado en cobre, secciones y avisos de diseño están en el Apéndice A de la [guía](../../guia/guia_3D.pdf).

> **Aviso crítico:** el conector de 6 pines de la esquina inferior izquierda rotulado `ADAPTER1` (recorte de `SD_ADAPTER1`) es el **bus SPI del lector microSD** (`GND`, `VCC`, `MISO`, `MOSI`, `SCK`, `CS`), **NO** el puerto del FT232RL. En la placa cuadrada n.º 1 tal como llegó en el kit ([`fotos/pcb_cuadrada_con_zocalos_y_ft232.jpg`](../../fotos/pcb_cuadrada_con_zocalos_y_ft232.jpg)), el FT232RL estaba insertado ahí por error: debe moverse a **`P1`** (debajo de `F1`–`F6`) antes de encenderla.

| Cara A (tal como llegó en el kit) | Cara B |
|---|---|
| ![foto con zócalos](../../guia/img_3d/cuadrada_a.png) | ![reverso](../../guia/img_3d/cuadrada_b.png) |

## Datos verificados

| Parámetro | Valor |
|---|---|
| Tensión de operación | 3,3 V (suministrada por el FT232RL a través de `P1`, con puente interno `F3` → `SH1` izq. 9 del Pro Mini) |
| Microcontrolador | Arduino Pro Mini 3,3 V / 8 MHz (n.º 2), en zócalo `SH1` (**`A4`/`A5` en pareja interior inferior**) |
| Radio | RFM69HW, soldada en `U1` (cara A); `NSS` → **`D10`**, `RESET` (`l1`) → **`D3`**, `SCK` → `D13`, `MISO` → `D12`, `MOSI` → `D11`; **`DIO0`–`DIO5` sin pista** (`DIO0/DIO2 = 0xFF`) |
| **Aviso `D5`** | **`D5` está unido por pista en cara A a `RST` del Pro Mini: nunca poner a nivel bajo** |
| Adaptador USB-serie | FT232RL n.º 1 en **`P1`** (selector en 3,3 V); **`P1.1` y `F6` (`DTR`) están unidos a `GND` por diseño**: dejar fuera la patilla 6 (`DTR`) y usar `SoftBoot` + `cargar.py` o reset manual |
| Conector `ADAPTER1` (`SD_ADAPTER1`) | Bus SPI microSD HW-125: `1□ GND · 2 VCC · 3 MISO(D12) · 4 MOSI(D11) · 5 SCK(D13) · 6 CS(D4)` |
| Conector de antena | `J_ANT1` (cara B): *pad* central a `U1 r7` (`ANT`); *pads* laterales a `GND` |
| Antena de kit | Monopolo λ/4: hilo rígido de 17,3 cm (o SMA de borde) |
| Velocidad del monitor serie | 38 400 baudios |
| Frecuencia de operación | 433,92 MHz (perfil `PRESET_55K` por defecto) |
| Consumo en recepción | ≈ 16 mA (radio) + consumo del Pro Mini |

## Patillaje resumido

Señales del zócalo `SH1` verificadas en el cobre de la placa (referencia: cara A):

| Posición en `SH1` | Señal |
|---|---|
| Izquierda 9 (`VCC`) | 3,3 V hacia `U1 l8`, `SD_ADAPTER1` y conectores de expansión |
| Izquierda 11 (`GND`) | Masa |
| `D10` | `NSS` (radio `U1 r2`) |
| `D3` | `RESET` (radio `U1 l1`, activo en alto) |
| `D5` | **Unido a `RST` (der. 10) por pista en cara A — no usar** |
| `D13`, `D12`, `D11` | Bus SPI (`SCK`, `MISO`, `MOSI`) compartido entre `U1` y `SD_ADAPTER1` |
| `D4` | `CS` de `SD_ADAPTER1` (`ADAPTER1`) |
| `D2` | `INT` de `MPU_6050` |
| `A4`, `A5` (par inf.) | Bus I²C (`SDA`, `SCL`) para `I2C_1`, `I2C_2`, `J_BMP280` y `MPU_6050` |

Tira **`P1`** (6 pines debajo de `F1`–`F6`, izquierda → derecha): `GND` · `CTS (GND)` · `VCC` · `TXD→RXI` · `RXD←TXO` · `DTR (unido a GND por diseño)`.

## Uso en el kit

La placa cuadrada n.º 1 es la **estación de tierra** del satélite CanSat: recibe los paquetes radiados por la placa redonda (satélite) mediante el firmware `rx_node`, que los escribe en CSV por el puerto serie a 38 400 baudios para su registro en el PC con `pruebas_resiliencia/analisis/serial_logger.py`. Consulta la [guía](../../guia/guia_3D.pdf) (Apéndice A).

## Documentación

| Archivo | Contenido |
|---|---|
| [cuadrada_a.png](../../guia/img_3d/cuadrada_a.png) | Modelo 3D Cara A con secciones `C1`–`C12` y patillaje |
| [cuadrada_b.png](../../guia/img_3d/cuadrada_b.png) | Modelo 3D Cara B con `C13 · J_ANT1` y pista `RESET` |
| [foto real (con zócalos)](../../fotos/pcb_cuadrada_con_zocalos_y_ft232.jpg) | Foto en `fotos/` (FT232RL colocado por error en `SD_ADAPTER1`) |

</div>
