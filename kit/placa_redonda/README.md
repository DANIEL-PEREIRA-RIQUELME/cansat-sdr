<div align="justify">

# Placa redonda (`2250789A-Y8-201103`) — satélite CanSat

Placa de circuito impreso circular de aproximadamente 62 mm de diámetro, diseñada para ajustarse al interior de la lata CanSat (66 mm de diámetro interior). Dos taladros metalizados permiten fijarla con varillas roscadas. La cara A aloja el zócalo `SH1` del microcontrolador (Arduino Pro Mini 3,3 V / 8 MHz), el zumbador `BZ1`, el conector `J_BMP280`, el puerto de programación `P1`, el puerto serie auxiliar `SERIE1` y una huella de LED RGB con `R1`–`R3`; la cara B lleva soldada directamente la radio RFM69HW en la huella SMD `U1` y los conectores de los módulos `MPU_6050` y `SD_ADAPTER1`. La alimentación entra por `J1`, pasa por el interruptor deslizante `SW1`, entra al Pro Mini por `F3` y sale hacia los periféricos desde `SH1` izq. 9 (`VCC` a 3,3 V).

El patillaje completo verificado en cobre, secciones y peculiaridades de diseño están en el Apéndice A de la [guía](../../guia/guia_3D.pdf).

| Cara A | Cara B |
|--------|--------|
| ![cara A](../../guia/img_3d/redonda_a.png) | ![cara B](../../guia/img_3d/redonda_b.png) |

## Datos verificados

| Parámetro | Valor |
|-----------|-------|
| Forma / diámetro | Circular, Ø 62 mm (2 taladros metalizados) |
| Tensión de alimentación (VCC) | 3,3 V (3,0–3,6 V máx.; sin regulador) |
| Ruta de alimentación | `J1+` → `SW1` → `F3` → (Pro Mini interno) → `SH1` izq. 9 → periféricos |
| Microcontrolador | Arduino Pro Mini 3,3 V / 8 MHz (n.º 1), en `SH1` (**`A4`/`A5` en pareja interior inferior**) |
| Radio | RFM69HW en `U1` (cara B); `NSS` → **`D10`**, `RESET` (`a8`) → **`D3`**, `SCK`/`MISO`/`MOSI` → `D13`/`D12`/`D11`; **`DIO0`–`DIO5` sin pista** (`DIO0/DIO2 = 0xFF`) |
| **Aviso `D5`** | **`D5` está unido por pista en cara B a `RST` del Pro Mini: nunca poner a nivel bajo** |
| Zumbador | `BZ1` (cara A, bajo `SH1`); izquierdo `GND`, derecho (+) → **`D6`** (`BUZZER_PIN = 6`, pasivo; liberar a `INPUT` al terminar) |
| LED RGB (`S12`) | LED RGB 5 mm cátodo común + `R1`–`R3` (`100 Ω` en pie en `S11`): `1□ R→R1→A3 · 2 GND · 3 G→R3→A2 · 4 B→R2→A1`. Verde = OK, azul = TX, rojo = fallo |
| Sensores I²C | `J_BMP280` (cara A, **`0x76`**, **pin 1 `VCC` abajo**) y `MPU_6050` (cara B, **`0x68`**, **pin 1 `VCC` izq. en cara B / abajo en cara A**, `INT` → **`D2`**) |
| Lector microSD | `SD_ADAPTER1` (serigrafía en cara B; módulo montado verticalmente por cara A); `CS` → **`D4`**; AMS1117 puenteado a 3,3 V |
| Conector de programación | `P1` (cara A); FT232RL n.º 2 en 3,3 V. **`P1.1` y `F6` (`DTR`) están unidos a `GND` por diseño**: dejar fuera la patilla 6 (`DTR`) del FT232RL y cargar con `SoftBoot` + `cargar.py` o reset manual |
| Ampliación | `SERIE1` (`1□ D9 · 2 D8 · 3 VCC · 4 GND`, `STATUS_LED = D9`) |
| Monitor serie | 38 400 baudios |
| Antena | Hilo rígido de 17,3 cm soldado al *pad* central de `ANT1` (vía a `U1 b2`) |
| Alimentación de vuelo | 2 pilas AA alcalinas en serie por `J1` (nunca LiPo 3,7 V sin regulador) |

## Patillaje resumido

### Conector `P1` — programación (FT232RL n.º 2)

| Pin | Señal FT232RL | Señal en placa / Pro Mini |
|-----|---------------|---------------------------|
| `P1.6` (redondo, izquierda) | `GND` | `GND` (`F1`) |
| `P1.5` | `CTS` | `GND` (`F2`) |
| `P1.4` | `VCC` | `VCC` 3,3 V (`F3`) |
| `P1.3` | `TXD` | `RXI` (`F4`) |
| `P1.2` | `RXD` | `TXO` (`F5`) |
| `P1.1` (cuadrado, derecha) | **no conectar** (`DTR`) | **`GND` por diseño** (`F6` también unido a `GND`) |

### Conector `J1` — alimentación

| Pin | Señal |
|-----|-------|
| Cuadrado (`+`) | `+` batería (3,0–3,6 V) → `SW1` |
| Redondo (`−`) | `GND` |

## Uso en el kit

La placa redonda n.º 1 es el satélite CanSat; reúne todos los subsistemas de vuelo sobre una sola PCB circular que encaja en la lata, según la [guía](../../guia/guia_3D.pdf). La placa redonda n.º 2 se conserva como repuesto.

## Documentación

| Archivo | Contenido |
|---------|-----------|
| [`guia_3D.pdf`](../../guia/guia_3D.pdf) | Guía completa del kit (Apéndice A: mapas 3D sin cruces y patillajes) |
| [`montaje.pdf`](../../montaje_lego/montaje.pdf) | Manual de montaje horizontal estilo LEGO en 18 pasos |
| [Foto PCB cara A](../../fotos/pcb_redonda_satelite_1.jpg) · [cara B](../../fotos/pcb_redonda_reverso.jpg) | PCB virgen en `fotos/` |
| [Satélite montado cara A](../../fotos/satelite_montado_cara_a.jpg) · [cara B](../../fotos/satelite_montado_cara_b.jpg) | Unidad real montada y verificada |

</div>
