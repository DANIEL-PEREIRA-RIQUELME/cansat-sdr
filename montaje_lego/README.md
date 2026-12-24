<div align="justify">

# Manual de Montaje 3D Estilo LEGO (`montaje_lego/`)

<p align="center">
  <img src="hero_3d.jpg" alt="Satélite CanSat montado — render 3D" width="70%">
</p>

Manual horizontal A4 (`297 × 210 mm`) de 18 pasos para montar el satélite CanSat sobre la placa redonda (`2250789A-Y8-201103`), inspirado en el lenguaje visual de instrucciones de montaje por capas.

- **PDF final:** [`montaje.pdf`](montaje.pdf)
- **Motor CAD 3D procedural:** [`piezas_3d/`](piezas_3d/) (Python puro → SVG ortográfico isométrico → PNG con `rsvg-convert`, sin Blender ni licencias CAD)
- **Generador de pasos y fuente LaTeX:** [`generar_montaje.py`](generar_montaje.py) → [`montaje.tex`](montaje.tex)
- **Catálogo de piezas 3D:** [`generar_catalogo_piezas.py`](generar_catalogo_piezas.py) → [`catalogo_piezas_3d.tex`](catalogo_piezas_3d.tex)

## Regenerar

```bash
make montaje    # Regenera los renders 3D y compila montaje.pdf (alias: make lego)
make catalogo   # Regenera catalogo_piezas_3d.pdf
```

</div>
