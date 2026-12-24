---
name: cansat-pcb-mapas
description: >-
  Generación y ajuste de mapas 3D de interconexión y láminas de patillaje de las
  placas redonda (2250789A-Y8-201103) y cuadrada (2250789A_Y6). Activar al
  modificar guia/scripts/figuras_3d_placas.py, figuras_3d_piezas.py o patillajes.
---

<div align="justify">

# Skill: Mapas 3D de Conexiones y Patillajes PCB

## Scripts y regeneración
```bash
make figuras-3d
```
Ejecuta en orden:
1. `guia/scripts/figuras_3d_piezas.py` → genera `guia/img_3d/kit/` (incluidos `portada_3d.png`, `vision_general.png`, `pro_mini/reverso.png` y `*/imagen_*.png`), `promini.png`, `modulos.png`, `radio_pines.png`, `ft232_pines.png`, `microsd_pines.png`, `antena_ant1.png` y `plot_mision.pdf`.
2. `guia/scripts/figuras_3d_placas.py` → genera las 8 láminas apaisadas (`2650×1620 px`, ≥ 7,01 pt efectivos, **0 cruces verificados geométricamente**): `redonda_{a,b}.png`, `cuadrada_{a,b}.png` y `mapa_{redonda,cuadrada}_{a,b}.png`.

## Reglas obligatorias en `figuras_3d_placas.py`
1. **Tipografía mínima:** `MIN_USED_PX = 26 px` (`7,01 pt` reales a `154 mm` de alto / `251,9 mm` de ancho efectivo).
2. **Cero cruces (`assert_no_crossings`):** el enrutador `route_four_sides` / `keep_order` comprueba intersección de segmentos, solape de pastillas y guías atravesando pastillas ajenas.
3. **Paleta unificada:** mantener sincronizados los RGB con los hex de `AGENTS.md`.
4. **Coordenadas verificadas:** `MPU-6050` sigue el orden real `1:VCC, 2:GND, 3:SCL, 4:SDA, 5:XCL, 6:XDA, 7:AD0, 8:INT·D2`. `VIA_D3_RED = (1.2, 3.2)` unificada entre Cara A y Cara B.

</div>
