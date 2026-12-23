#!/usr/bin/env python3
"""Exporta el modelo CAD 3D exacto de la placa redonda satélite (2250789A-Y8-201103)
desde montaje_lego/piezas_3d/ (misma geometría que montaje_lego/montaje.pdf) a
panel_web/placa_3d_data.js para renderizado interactivo 3D en el navegador.

Uso:
    python3 panel_web/export_placa_3d.py
"""
import json
import math
import os
import sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "montaje_lego"))

import generar_montaje as gm
from piezas_3d import Scene3D
from piezas_3d.engine import INK_DARK


class LayerTag(float):
    """Etiqueta de capa que conserva (side, offset, zaxis_world) para ordenación 3D dinámica en JS."""
    def __new__(cls, val, side, offset, zaxis):
        obj = super().__new__(cls, val)
        obj.side = int(side)
        obj.offset = float(offset)
        obj.zaxis = tuple(round(float(v), 4) for v in zaxis)
        return obj

    def __add__(self, other):
        d = float(other)
        return LayerTag(float(self) + d, self.side, self.offset + d, self.zaxis)

    def __sub__(self, other):
        d = float(other)
        return LayerTag(float(self) - d, self.side, self.offset - d, self.zaxis)


class ExportScene3D(Scene3D):
    """Subclase de Scene3D que captura la geometría 3D en coordenadas de mundo (sin culling)."""

    def __init__(self):
        super().__init__(azim_deg=-38.0, elev_deg=34.0)
        self.colors = []
        self._col_map = {}
        self.strokes = ["", "self", INK_DARK]
        self._st_map = {"": 0, "self": 1, INK_DARK: 2}
        self.parts = []
        self._cur = None

    def begin_part(self, name, face, ctr, dyn=0):
        part = {
            "name": name,
            "face": int(face),  # 0=PCB, +1=Cara A, -1=Cara B
            "ctr": [round(float(v), 2) for v in ctr],
            "dyn": int(dyn),    # 1=LED RGB S12 (color dinámico en runtime)
            "polys": [],
            "lines": [],
            "texts": [],
        }
        self.parts.append(part)
        self._cur = part

    def _cid(self, rgb):
        key = tuple(max(0, min(255, int(round(v)))) for v in rgb)
        idx = self._col_map.get(key)
        if idx is None:
            idx = len(self.colors)
            self._col_map[key] = idx
            self.colors.append(list(key))
        return idx

    def _sid(self, st):
        if st is None:
            return 0
        key = str(st)
        idx = self._st_map.get(key)
        if idx is None:
            idx = len(self.strokes)
            self._st_map[key] = idx
            self.strokes.append(key)
        return idx

    def _to_world(self, pts):
        arr = np.asarray(pts, dtype=float)
        if arr.ndim == 1:
            arr = arr[None, :]
        ones = np.ones((arr.shape[0], 1), dtype=float)
        hom = np.hstack([arr, ones])
        return (hom @ self.M.T)[:, :3]

    def _zaxis_world(self):
        z = self.M[:3, :3] @ np.array([0.0, 0.0, 1.0])
        n = float(np.linalg.norm(z))
        if n > 1e-9:
            z = z / n
        return (float(z[0]), float(z[1]), float(z[2]))

    def side_layer(self, side, offset=0.0):
        za = self._zaxis_world()
        val = self._layer_base + (10.0 + offset if side >= 0 else -10.0 - offset)
        return LayerTag(val, side, offset, za)

    def _decode_layer(self, layer):
        if isinstance(layer, LayerTag):
            return layer.side, round(layer.offset, 2), [round(v, 3) for v in layer.zaxis]
        return 0, round(float(layer) - self._layer_base, 2), [0, 0, 1]

    def _round_pts(self, wpts):
        out = []
        for p in wpts:
            out.append(round(float(p[0]), 2))
            out.append(round(float(p[1]), 2))
            out.append(round(float(p[2]), 2))
        return out

    def add_poly(self, pts, color, layer=0.0, stroke=INK_DARK, stroke_w=0.65,
                 cull=True, metallic=False, opacity=1.0, z_bias=0.0, flat_color=False,
                 depth_override=None, include_bbox=True):
        w = self._to_world(pts)
        # Validar área no degenerada en 3D
        if len(w) < 3:
            return
        v1 = w[1] - w[0]
        v2 = w[2] - w[0]
        if float(np.linalg.norm(np.cross(v1, v2))) < 1e-7:
            return
        side, off, za = self._decode_layer(layer)
        # Marcar si pertenece a la cúpula/cuerpo translúcido del LED RGB S12
        is_rgb_dome = 0
        if self._cur["dyn"] == 1:
            r, g, b = color
            if r > 180 and g > 180 and b > 180:
                is_rgb_dome = 1
        flags = (1 if cull else 0) | (2 if metallic else 0) | (4 if flat_color else 0) | (8 if is_rgb_dome else 0)
        # Formato compacto: [flat_xyz, colIdx, strokeIdx, sw, flags, side, off, zbias, opacity, za_x, za_y, za_z]
        self._cur["polys"].append([
            self._round_pts(w),
            self._cid(color),
            self._sid(stroke),
            round(float(stroke_w), 2),
            flags,
            side,
            off,
            round(float(z_bias), 2),
            round(float(opacity), 2),
            za[0], za[1], za[2],
        ])

    def add_line(self, p0, p1, color="#DCE8F8", width=0.9, layer=1.0, dashed=False, opacity=1.0, z_bias=0.0):
        w = self._to_world([p0, p1])
        side, off, za = self._decode_layer(layer)
        self._cur["lines"].append([
            self._round_pts(w),
            self._sid(color),
            round(float(width), 2),
            (1 if dashed else 0),
            side,
            off,
            round(float(z_bias), 2),
            za[0], za[1], za[2],
        ])

    def add_polyline(self, pts, color="#DCE8F8", width=0.9, layer=1.0, closed=False, opacity=1.0, z_bias=0.0):
        w = self._to_world(pts)
        side, off, za = self._decode_layer(layer)
        self._cur["lines"].append([
            self._round_pts(w),
            self._sid(color),
            round(float(width), 2),
            (2 if closed else 0),
            side,
            off,
            round(float(z_bias), 2),
            za[0], za[1], za[2],
        ])

    def add_plane_text(self, x, y, z, text, size_mm=1.25, color="#F0F6FC",
                       angle_deg=0.0, side=+1, layer=None, bold=True, anchor="middle", z_bias=0.12):
        th = math.radians(angle_deg)
        ct, st = math.cos(th), math.sin(th)
        if side >= 0:
            u_loc = np.array([ct, st, 0.0])
            v_loc = np.array([st, -ct, 0.0])
        else:
            u_loc = np.array([-ct, st, 0.0])
            v_loc = np.array([-st, -ct, 0.0])
        p0 = np.array([x, y, z], dtype=float)
        n_loc = np.array([0.0, 0.0, float(side)])
        n_world = self.M[:3, :3] @ n_loc
        nn = float(np.linalg.norm(n_world))
        if nn > 1e-9:
            n_world /= nn
        w3 = self._to_world([p0, p0 + u_loc, p0 + v_loc])
        if layer is None:
            layer = self.side_layer(side, 2.6)
        l_side, off, za = self._decode_layer(layer)
        self._cur["texts"].append([
            self._round_pts(w3),
            [round(float(n_world[0]), 3), round(float(n_world[1]), 3), round(float(n_world[2]), 3)],
            str(text),
            round(float(size_mm), 2),
            self._sid(color),
            (1 if bold else 0),
            anchor[0],  # 'm', 's', 'e'
            l_side,
            off,
            round(float(z_bias), 2),
            za[0], za[1], za[2],
        ])


def build_model():
    sc = ExportScene3D()

    # 0. PCB redonda (Cara A + Cara B, pads, taladros M3, serigrafía, pista D5=RST!)
    sc.begin_part("pcb", 0, (0.0, 0.0, 0.8))
    sc.set_layer_base(0.0)
    gm.draw_placa_redonda(sc)

    # 1. Cara A — componentes individuales en su posición canónica exacta (pasos 1..17)
    sc.begin_part("bz1", +1, (gm.REDONDA_BZ1_CTR[0], gm.REDONDA_BZ1_CTR[1], 5.6))
    gm._place_bz1(sc, dz=0.0, layer_base=0.0)

    for idx, (lbl, (x0, y0), (x1, y1)) in enumerate(gm.REDONDA_RES):
        sc.begin_part(f"res_{lbl}", +1, ((x0 + x1) / 2.0, y0, 5.5))
        sc.set_layer_base(0.0)
        sc.push_tf(tx=x0, ty=y0, tz=gm.T)
        gm.draw_resistor_axial(sc, ["brown", "black", "brown", "gold"],
                               vertical=True, leg_span=(x1 - x0), leg_down=0.0)
        sc.pop_tf()

    rgb_cy = (gm.REDONDA_RGB[0][1] + gm.REDONDA_RGB[-1][1]) / 2.0
    sc.begin_part("led_rgb", +1, (gm.REDONDA_RGB[0][0], rgb_cy, 5.8), dyn=1)
    gm._place_led_rgb(sc, dz=0.0, layer_base=0.0)

    sc.begin_part("sw1", +1, (gm.REDONDA_SW1_CTR[0], gm.REDONDA_SW1_CTR[1], 4.5))
    gm._place_sw1(sc, dz=0.0, layer_base=0.0)

    j1_cy = (gm.REDONDA_J1[0][1] + gm.REDONDA_J1[1][1]) / 2.0
    sc.begin_part("j1", +1, (gm.REDONDA_J1[0][0], j1_cy, 4.5))
    gm._place_j1(sc, dz=0.0, layer_base=0.0)

    sc.begin_part("sh1_l", +1, (-7.4, -5.8, 5.8))
    gm._place_socket(sc, gm.REDONDA_SH1_L, gm.T, 0.0, show_legs=False,
                     pin_highlights={0: gm.PIN_RADIO, 8: gm.PIN_ALIM})

    sc.begin_part("sh1_r", +1, (+7.8, -5.8, 5.8))
    gm._place_socket(sc, gm.REDONDA_SH1_R, gm.T, 0.0, show_legs=False,
                     pin_highlights={4: gm.PIN_AVISO})

    sc.begin_part("sh1_f", +1, (+0.25, -22.5, 5.8))
    gm._place_socket(sc, gm.REDONDA_SH1_F, gm.T, 0.0, show_legs=False,
                     pin_highlights={2: gm.PIN_ALIM, 5: gm.PIN_AVISO})

    sc.begin_part("sh1_i2c", +1, (-4.9, -9.8, 5.8))
    gm._place_socket(sc, gm.REDONDA_SH1_I2C, gm.T, 0.0, show_legs=False,
                     pin_highlights={0: gm.PIN_I2C, 1: gm.PIN_I2C})

    sc.begin_part("p1", +1, (+0.25, -25.8, 5.8))
    gm._place_p1_socket(sc, dz=0.0, layer_base=0.0)

    sc.begin_part("bmp_soc", +1, (+19.8, -3.55, 5.8))
    gm._place_bmp_socket(sc, dz=0.0, layer_base=0.0)

    sc.begin_part("promini", +1, (+0.2, -5.77, 13.0))
    gm._place_promini(sc, dz=0.0, layer_base=0.0, show_pins=True)

    sc.begin_part("bmp280", +1, (+15.6, -3.55, 13.0))
    gm._place_bmp280(sc, dz=0.0, layer_base=0.0, show_pins=True)

    # HW-125 vertical (centro de referencia en z=11.5 para ordenación exacta frente a Pro Mini y tras R1–R3/RGB)
    sc.begin_part("hw125", +1, (-16.2, +1.05, 11.5))
    gm._place_hw125(sc, dz=0.0, layer_base=0.0)

    sc.begin_part("antena", +1, (gm.REDONDA_ANT1[0], gm.REDONDA_ANT1[1], 14.0))
    gm._place_antena(sc, dz=0.0, layer_base=0.0, length_mm=40.0, tilt_y=-14.0)

    # 2. Cara B — RFM69HW + GY-521 (MPU-6050)
    sc.begin_part("rfm69", -1, (gm.REDONDA_U1_CTR[0], gm.REDONDA_U1_CTR[1], -1.2))
    gm._place_rfm69_cara_b(sc, dz_b=0.0, layer_base=0.0)

    mpu_cy = (gm.REDONDA_MPU[0][1] + gm.REDONDA_MPU[-1][1]) / 2.0
    sc.begin_part("mpu_pins", -1, (gm.REDONDA_MPU[0][0], mpu_cy, -2.2))
    gm._place_mpu_pins_cara_b(sc, dz_b=0.0, layer_base=0.0)

    sc.begin_part("mpu6050", -1, (+19.2, mpu_cy, -4.4))
    gm._place_mpu_cara_b(sc, dz_b=0.0, layer_base=0.0, show_pins=False)

    return {
        "colors": sc.colors,
        "strokes": sc.strokes,
        "parts": sc.parts,
    }


def main():
    model = build_model()
    out_path = os.path.join(ROOT, "panel_web", "placa_3d_data.js")
    raw = json.dumps(model, separators=(",", ":"), ensure_ascii=False)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("// Generado automáticamente por panel_web/export_placa_3d.py desde montaje_lego/piezas_3d/\n")
        f.write("window.PLACA_3D_DATA=")
        f.write(raw)
        f.write(";\n")
    n_p = sum(len(p["polys"]) for p in model["parts"])
    n_l = sum(len(p["lines"]) for p in model["parts"])
    n_t = sum(len(p["texts"]) for p in model["parts"])
    kb = os.path.getsize(out_path) / 1024.0
    print(f"OK {out_path}: {len(model['parts'])} piezas, {n_p} polis, {n_l} líneas, {n_t} textos ({kb:.1f} KB)")


if __name__ == "__main__":
    main()
