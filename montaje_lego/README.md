<div align="justify">

# Manual de Montaje 3D Estilo LEGO (`montaje_lego/`)

<p align="center">
  <img src="hero_3d.jpg" alt="Satélite CanSat montado — render 3D" width="70%">
</p>

Manual horizontal A4 (`297 × 210 mm`) de 18 pasos para montar el satélite CanSat sobre la placa redonda (`2250789A-Y8-201103`), inspirado en el lenguaje visual de instrucciones de montaje por capas.

- **PDFs finales:** [`montaje.pdf`](montaje.pdf) (manual 18 pasos) y [`catalogo_piezas_3d.pdf`](catalogo_piezas_3d.pdf) (catálogo de las 20 piezas)
- **Motor CAD 3D procedural:** [`piezas_3d/`](piezas_3d/) (Python puro → SVG ortográfico isométrico → PNG con `rsvg-convert`, sin Blender ni licencias CAD):
  - `engine.py` (cámara ortográfica, sombras, iluminación y paleta oficial de pines)
  - `placas.py` (placas redonda `2250789A-Y8-201103`, cuadrada `2250789A_Y6`, shield UNO y adaptador radio)
  - `micros.py` (Pro Mini 3,3 V / 8 MHz, FT232RL YP-05 y Arduino UNO R3)
  - `radio_sensores.py` (RFM69HW, GY-BMP280, GY-521 MPU-6050 y lector microSD HW-125)
  - `pasivos_electromec.py` (zumbador pasivo, DPDT, LEDs/RGB, resistencias, pulsador, potenciómetro, tiras, antena)
  - `__init__.py` (re-exportaciones)
- **Renders intermedios (regenerables, ignorados por Git):** `renders/montaje/` (43 PNG de pasos e iconos) y `renders/catalogo/` (40 PNG anverso/reverso)
- **Generadores y fuentes LaTeX:** [`generar_montaje.py`](generar_montaje.py) → [`montaje.tex`](montaje.tex) y [`generar_catalogo_piezas.py`](generar_catalogo_piezas.py) → [`catalogo_piezas_3d.tex`](catalogo_piezas_3d.tex)

## Regenerar

```bash
make montaje    # Regenera los renders 3D y compila montaje.pdf (alias: make lego)
make catalogo   # Regenera catalogo_piezas_3d.pdf
```

</div>
