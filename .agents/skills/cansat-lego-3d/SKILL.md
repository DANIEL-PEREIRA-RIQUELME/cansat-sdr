---
name: cansat-lego-3d
description: >-
  Motor CAD 3D procedural (piezas_3d/ + generar_montaje.py) y plantilla LaTeX
  horizontal estilo instrucciones LEGO (montaje_lego/montaje.pdf). Activar al
  añadir pasos de montaje, nuevos componentes 3D o extender a placa cuadrada.
---

<div align="justify">

# Skill: Manuales de Montaje 3D Estilo LEGO

## Pipeline reproducible (sin Blender ni licencias CAD)
```bash
make montaje   # alias: make lego
make catalogo  # regenera catalogo_piezas_3d.pdf
```
1. `montaje_lego/generar_montaje.py` genera los 18 pasos isométricos en proyección ortográfica (`piezas_3d/`), con iluminación de estudio y contornos CAD oscuros, y los rasteriza vía `rsvg-convert` a `montaje_lego/renders/montaje/*.png`.
2. `montaje_lego/montaje.tex` maqueta el PDF horizontal A4 (`297×210 mm`) estilo LEGO (`montaje_lego/montaje.pdf`).
3. `montaje_lego/generar_catalogo_piezas.py` genera los 40 PNG anverso/reverso en `montaje_lego/renders/catalogo/` y maqueta `montaje_lego/catalogo_piezas_3d.tex` → `montaje_lego/catalogo_piezas_3d.pdf`.

## Convenciones de geometría y orientación (100 % sincronizadas con `guia_3D.pdf`)
- Unidades en **milímetros reales**: PCB redonda `R_PCB = 31.0`, `T_PCB = 1.6`, paso de pines `2.54 mm` (`2.0 mm` en almenas SMD de `RFM69HW`).
- **Cara A:** `SH1` vertical en centro-abajo, `BZ1` dentro de `SH1` (soldar primero), `P1` abajo, `J_BMP280` derecha (`1:VCC` abajo), `ANT1` arriba-izquierda.
- **Cara B:** misma orientación que `mapa_redonda_b.png` — `MPU_6050` arriba (`1:VCC` izq.), `SD_ADAPTER1` abajo (`CS` izq., `1:GND□` dcha.), `U1` derecha (`a1 3,3V` arriba-izq.), `SW1`/`J1` arriba-izquierda.
- **Orden de capas (`layer`):** `0` sombra → `1` PCB → `2` pads/serigrafía → `8–12` piezas montadas → `16–20` guías discontinuas → `24–32` piezas flotando/explotadas → `75` flechas rojas LEGO → `80` etiquetas 3D.

## Reglas de diseño
- Mantener la paleta oficial de pines (`PinAlim`, `PinMasa`, `PinSpi`, `PinRadio`, `PinIic`, `PinSat`, `PinAnt`, `PinAviso`) idéntica a `guia_3D.pdf`.
- Verificar visualmente solo las páginas modificadas con `make preview PDF=montaje_lego/montaje.pdf FROM=X TO=Y`.

</div>
