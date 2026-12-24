#!/usr/bin/env python3
"""Motor CAD 3D vectorial de alta precisión para las piezas del kit CanSat ESERO.

Soporta:
- Pila de transformaciones rígidas 3D (traslación + rotaciones X/Y/Z + volteo 180°).
- Proyección isométrica ortográfica con iluminación de estudio de 2 luces + especular metálico.
- Ordenación de capas automática respecto a la cara visible de la PCB (sin artefactos ni z-fighting).
- Texto de serigrafía proyectado en perspectiva real sobre planos 3D (matriz afín SVG).
- Primitivas electrónicas detalladas: pads TH/SMD, almenas, pines macho/hembra, resistencias/condensadores/LEDs SMD,
  encapsulados TQFP/SOIC/SSOP/QFN/SOT-23/SOT-223/DIP con patillas metálicas, cristales, pulsadores, cúpulas y conos de estaño.
- Auto-encuadre exacto para rasterización nítida mediante rsvg-convert.
"""
import math
import os
import subprocess
from xml.sax.saxutils import escape as xml_escape
import numpy as np

# ---------------------------------------------------------------------------
# Paleta física realista + colores semánticos oficiales de guia_3D.pdf
# ---------------------------------------------------------------------------
COL_PCB_BLUE   = (22, 78, 146)     # Azul ESERO / Arduino / MPU / HW-125
COL_PCB_BLUE_S = (14, 48, 92)      # Canto FR-4 azul oscuro
COL_PCB_GREEN  = (26, 118, 68)     # Verde RFM69HW / adaptador / shield
COL_PCB_GREEN_S= (16, 74, 42)
COL_PCB_PURPLE = (102, 54, 152)    # Morado GY-BMP280
COL_PCB_PURP_S = (66, 32, 100)
COL_PCB_RED    = (176, 34, 38)     # Rojo FT232RL (YP-05)
COL_PCB_RED_S  = (114, 20, 24)
COL_PCB_TEAL   = (14, 114, 128)    # Azul-verdoso Arduino UNO R3
COL_PCB_TEAL_S = (10, 74, 84)
COL_PCB_WHITE  = (236, 240, 244)
COL_FR4_EDGE   = (168, 158, 124)   # Canto FR-4 natural visible en taladros

COL_GOLD       = (226, 180, 54)    # Oro ENIG / pines macho
COL_SILVER     = (204, 212, 222)   # Estaño / metal cepillado / jaula SD / USB
COL_STEEL      = (164, 172, 184)   # Acero / chasis metálico
COL_COPPER     = (216, 126, 48)    # Cobre
COL_PLASTIC_BK = (38, 42, 50)      # Plástico negro mate (zócalos, conectores)
COL_PLASTIC_DK = (24, 27, 34)      # Cavidad oscura / encapsulado IC
COL_IC_BODY    = (34, 37, 45)      # Epoxi negro IC
COL_IC_TOP     = (46, 50, 60)      # Cara superior IC
COL_RES_BODY   = (32, 36, 44)      # Cuerpo resistencia SMD
COL_CAP_TAN    = (186, 134, 78)    # Condensador cerámico MLCC ocre
COL_CAP_TANT   = (224, 174, 42)    # Condensador tántalo amarillo
COL_CERAMIC    = (236, 234, 226)   # Base cerámica blanca LED SMD
COL_BTN_RED    = (214, 48, 48)     # Pulsador rojo / blanco
COL_BTN_WHITE  = (238, 242, 248)
COL_SW_BLUE    = (40, 120, 200)
COL_RES_BEIGE  = (218, 194, 154)   # Resistencia axial carbón beige
COL_RES_BLUE   = (92, 166, 218)    # Resistencia axial película metálica azul
COL_POT_GREEN  = (34, 136, 98)     # Potenciómetro RK09K verde/azul
COL_WHITE      = (246, 248, 252)

# Colores LED SMD / THT
LED_COLORS = {
    "red":    (226, 46, 46),
    "green":  (42, 192, 84),
    "blue":   (46, 126, 236),
    "yellow": (238, 196, 36),
    "orange": (236, 128, 32),
}

# Colores código de bandas de resistencias
BAND_COLORS = {
    "black":  (28, 28, 32),
    "brown":  (132, 68, 34),
    "red":    (212, 36, 36),
    "orange": (236, 124, 26),
    "yellow": (242, 208, 32),
    "green":  (38, 152, 66),
    "blue":   (38, 98, 206),
    "violet": (132, 62, 182),
    "grey":   (138, 144, 154),
    "white":  (242, 244, 248),
    "gold":   (212, 170, 52),
    "silver": (188, 196, 206),
}

# Colores semánticos oficiales de pines (AGENTS.md / guia_3D.pdf)
PIN_ALIM  = (200, 30, 30)
PIN_MASA  = (25, 25, 30)
PIN_SPI   = (13, 120, 120)
PIN_RADIO = (37, 99, 235)
PIN_I2C   = (22, 140, 70)
PIN_UART  = (90, 100, 120)
PIN_SAT   = (190, 90, 10)
PIN_ANT   = (160, 110, 0)
PIN_EXP   = (115, 75, 160)
PIN_AVISO = (180, 20, 110)
PIN_LIBRE = (145, 150, 160)

INK_DARK = "#17202A"
INK_SOFT = "#2C3848"


def hex_rgb(c):
    r, g, b = [max(0, min(255, int(round(v)))) for v in c]
    return f"#{r:02x}{g:02x}{b:02x}"


def lighten(c, amt=24):
    return tuple(min(255, v + amt) for v in c)


def darken(c, amt=24):
    return tuple(max(0, v - amt) for v in c)


def mat_translate(tx, ty, tz):
    M = np.eye(4)
    M[0, 3], M[1, 3], M[2, 3] = tx, ty, tz
    return M


def mat_rot_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], dtype=float)


def mat_rot_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], dtype=float)


def mat_rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)


class Scene3D:
    """Escena 3D vectorial con pila de transformaciones, auto-encuadre y exportación SVG->PNG."""

    def __init__(self, azim_deg=-35.0, elev_deg=34.0, width=1200, height=840,
                 scale=12.0, cx=None, cy=None, auto_fit=True, margin_frac=0.09):
        self.width = width
        self.height = height
        self.scale = scale
        self.cx = cx if cx is not None else width / 2.0
        self.cy = cy if cy is not None else height / 2.0
        self.auto_fit = auto_fit
        self.margin_frac = margin_frac

        az = math.radians(azim_deg)
        el = math.radians(elev_deg)
        right = np.array([math.cos(az), math.sin(az), 0.0])
        view_dir = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
        up = np.cross(view_dir, right)
        up = up / np.linalg.norm(up)
        self.R = np.vstack([right, up, view_dir])  # 3x3: filas = X_cam, Y_cam, Z_cam (hacia cámara)

        # Iluminación de estudio CAD (2 luces suaves)
        l1 = np.array([-0.46, 0.62, 0.64])
        l2 = np.array([0.64, 0.24, 0.73])
        self.L1 = l1 / np.linalg.norm(l1)
        self.L2 = l2 / np.linalg.norm(l2)

        self._tf_stack = [np.eye(4)]
        self._layer_base = 0.0
        self._items = []  # lista de dicts para poder auto-escalar antes de serializar SVG
        self._last_vp = None  # (sc, cx, cy) cacheado tras render_png para proyectar anotaciones 2D exactas

    # --- Pila de transformaciones 3D ---
    @property
    def M(self):
        return self._tf_stack[-1]

    def push_tf(self, tx=0.0, ty=0.0, tz=0.0, rx=0.0, ry=0.0, rz=0.0):
        T = mat_translate(tx, ty, tz)
        if abs(rz) > 1e-9:
            T = T @ mat_rot_z(rz)
        if abs(ry) > 1e-9:
            T = T @ mat_rot_y(ry)
        if abs(rx) > 1e-9:
            T = T @ mat_rot_x(rx)
        self._tf_stack.append(self.M @ T)

    def pop_tf(self):
        if len(self._tf_stack) > 1:
            self._tf_stack.pop()

    def set_layer_base(self, base):
        self._layer_base = float(base)

    def local_z_facing(self):
        """Devuelve +1 si el eje +Z local apunta hacia la cámara, -1 si apunta al lado opuesto."""
        z_world = self.M[:3, :3] @ np.array([0.0, 0.0, 1.0])
        return 1 if float(np.dot(z_world, self.R[2])) >= 0.0 else -1

    def side_layer(self, side, offset=0.0):
        """Asigna capa relativa: lado visible (+10+offset), PCB (0), lado oculto (-10-offset)."""
        vis = self.local_z_facing()
        if side == 0:
            return self._layer_base + offset
        if side == vis:
            return self._layer_base + 10.0 + offset
        else:
            return self._layer_base - 10.0 - offset

    def _to_cam(self, pts):
        arr = np.asarray(pts, dtype=float)
        if arr.ndim == 1:
            arr = arr[None, :]
        ones = np.ones((arr.shape[0], 1), dtype=float)
        hom = np.hstack([arr, ones])
        world = (hom @ self.M.T)[:, :3]
        cam = world @ self.R.T
        return cam

    def shade(self, base_rgb, normal_cam, metallic=False):
        n = normal_cam / (np.linalg.norm(normal_cam) + 1e-9)
        if n[2] < 0:
            n = -n
        d1 = max(0.0, float(np.dot(n, self.L1)))
        d2 = max(0.0, float(np.dot(n, self.L2)))
        factor = 0.45 + 0.44 * d1 + 0.18 * d2
        if metallic:
            h = self.L1 + np.array([0.0, 0.0, 1.0])
            h /= np.linalg.norm(h)
            spec = max(0.0, float(np.dot(n, h))) ** 14
            return tuple(min(255, c * factor + 98 * spec) for c in base_rgb)
        return tuple(min(255, c * factor) for c in base_rgb)

    # --- Primitivas geométricas de bajo nivel ---
    def add_poly(self, pts, color, layer=0.0, stroke=INK_DARK, stroke_w=0.65,
                 cull=True, metallic=False, opacity=1.0, z_bias=0.0, flat_color=False,
                 depth_override=None, include_bbox=True):
        cam = self._to_cam(pts)
        v1 = cam[1] - cam[0]
        v2 = cam[2] - cam[0]
        n = np.cross(v1, v2)
        if cull and n[2] <= 1e-6:
            return
        fill_rgb = color if flat_color else self.shade(color, n, metallic=metallic)
        fill_hex = hex_rgb(fill_rgb)
        stroke_eff = fill_hex if stroke == "self" else stroke
        depth = (depth_override if depth_override is not None else float(np.mean(cam[:, 2]))) + z_bias
        self._items.append({
            "kind": "poly",
            "cam": cam[:, :2],
            "sort": (float(layer), depth),
            "fill": fill_hex,
            "opacity": opacity,
            "stroke": stroke_eff,
            "stroke_w": stroke_w,
            "bbox": include_bbox,
        })

    def add_line(self, p0, p1, color="#DCE8F8", width=0.9, layer=1.0, dashed=False, opacity=1.0, z_bias=0.0):
        cam = self._to_cam([p0, p1])
        self._items.append({
            "kind": "line",
            "cam": cam[:, :2],
            "sort": (float(layer), float(np.mean(cam[:, 2])) + z_bias),
            "color": color,
            "width": width,
            "dashed": dashed,
            "opacity": opacity,
            "bbox": True,
        })

    def add_polyline(self, pts, color="#DCE8F8", width=0.9, layer=1.0, closed=False, opacity=1.0, z_bias=0.0):
        cam = self._to_cam(pts)
        self._items.append({
            "kind": "polyline",
            "cam": cam[:, :2],
            "sort": (float(layer), float(np.mean(cam[:, 2])) + z_bias),
            "color": color,
            "width": width,
            "closed": closed,
            "opacity": opacity,
            "bbox": True,
        })

    def add_plane_text(self, x, y, z, text, size_mm=1.25, color="#F0F6FC",
                       angle_deg=0.0, side=+1, layer=None, bold=True, anchor="middle", z_bias=0.12):
        """Texto de serigrafía proyectado en perspectiva real sobre un plano paralelo a XY en local z.
        side=+1: normal hacia +Z (cara superior). side=-1: normal hacia -Z (cara inferior, espejo correcto)."""
        # Verificar si esta cara apunta a la cámara
        n_local = np.array([0.0, 0.0, float(side)])
        n_cam = self.R @ (self.M[:3, :3] @ n_local)
        if n_cam[2] <= 0.08:
            return  # oculto o casi de canto

        th = math.radians(angle_deg)
        ct, st = math.cos(th), math.sin(th)
        # Dirección de lectura (+u) y dirección descendente (+v en SVG) en el plano
        if side >= 0:
            u_loc = np.array([ct, st, 0.0])
            v_loc = np.array([st, -ct, 0.0])
        else:
            # Al voltear la placa 180° alrededor de Y, local -X es derecha en pantalla y -Y sigue abajo
            u_loc = np.array([-ct, st, 0.0])
            v_loc = np.array([-st, -ct, 0.0])

        p0 = np.array([x, y, z], dtype=float)
        cam = self._to_cam([p0, p0 + u_loc, p0 + v_loc])
        if layer is None:
            layer = self.side_layer(side, 2.6)
        self._items.append({
            "kind": "plane_text",
            "p0": cam[0, :2],
            "pu": cam[1, :2],
            "pv": cam[2, :2],
            "sort": (float(layer), float(cam[0, 2]) + float(z_bias)),
            "text": text,
            "size_mm": float(size_mm),
            "color": color,
            "bold": bold,
            "anchor": anchor,
            "bbox": False,
        })

    def add_lego_arrow(self, p_from, p_to, color="#E1262D", layer=75.0, head_size=13.0, shaft_w=3.8):
        """Flecha roja/naranja clásica de instrucciones LEGO con halo blanco nítido."""
        cam = self._to_cam([p_from, p_to])
        self._items.append({
            "kind": "lego_arrow",
            "cam": cam[:, :2],
            "sort": (float(layer), float(np.mean(cam[:, 2])) + 10.0),
            "color": color,
            "head_size": float(head_size),
            "shaft_w": float(shaft_w),
            "bbox": True,
        })

    def add_callout_badge(self, p3d, text, bg_rgb, layer=80.0, font_px=11, dx_px=0, dy_px=0):
        cam = self._to_cam([p3d])
        self._items.append({
            "kind": "badge",
            "p": cam[0, :2],
            "dx_px": dx_px,
            "dy_px": dy_px,
            "sort": (float(layer), float(cam[0, 2]) + 5.0),
            "text": text,
            "bg": hex_rgb(bg_rgb),
            "font_px": font_px,
            "bbox": False,
        })

    # --- Sólidos 3D ---
    def add_box(self, cx, cy, z0, dx, dy, dz, color, layer=0.0, stroke=INK_DARK, stroke_w=0.55,
                metallic=False, yaw_deg=0.0, top_color=None, bot_color=None, z_bias=0.0, opacity=1.0):
        hx, hy = dx / 2.0, dy / 2.0
        z1 = z0 + dz
        corners = np.array([
            [-hx, -hy, z0], [hx, -hy, z0], [hx, hy, z0], [-hx, hy, z0],
            [-hx, -hy, z1], [hx, -hy, z1], [hx, hy, z1], [-hx, hy, z1],
        ], dtype=float)
        if abs(yaw_deg) > 1e-6:
            th = math.radians(yaw_deg)
            c, s = math.cos(th), math.sin(th)
            rot = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
            corners = corners @ rot.T
        corners[:, 0] += cx
        corners[:, 1] += cy
        cam_all = self._to_cam(corners)
        center_z = float(np.mean(cam_all[:, 2]))

        faces = [
            ([4, 5, 6, 7], top_color or color),
            ([0, 3, 2, 1], bot_color or color),
            ([0, 1, 5, 4], color),
            ([2, 3, 7, 6], color),
            ([1, 2, 6, 5], color),
            ([3, 0, 4, 7], color),
        ]
        for idxs, fcol in faces:
            f_depth = float(np.mean(cam_all[idxs, 2]))
            # Mezcla centroide + cara para ordenación limpia entre cajas adyacentes
            self.add_poly(corners[idxs], fcol, layer=layer, stroke=stroke, stroke_w=stroke_w,
                          cull=True, metallic=metallic, opacity=opacity,
                          depth_override=0.65 * center_z + 0.35 * f_depth, z_bias=z_bias)

    def add_cylinder(self, cx, cy, z0, z1, r, color, n_seg=24, layer=0.0,
                     side_color=None, stroke=INK_DARK, stroke_w=0.55, metallic=False,
                     top_stroke_w=0.7, axis="z", z_bias=0.0, opacity=1.0):
        """Cilindro a lo largo de eje 'z', 'x' o 'y'. Para axis='x'/'y', (cx,cy,z0..z1) se interpretan
        usando push_tf o pasando directamente axis='z' (por defecto)."""
        if axis == "x":
            self.push_tf(tx=(z0 + z1) / 2.0, ty=cy, tz=cx, ry=90.0)
            # No usar esta firma confusa; usar add_cylinder_between para ejes arbitrarios.
            self.pop_tf()
            return
        ang = np.linspace(0, 2 * math.pi, n_seg, endpoint=False)
        bot = np.column_stack([cx + r * np.cos(ang), cy + r * np.sin(ang), np.full(n_seg, z0)])
        top = np.column_stack([cx + r * np.cos(ang), cy + r * np.sin(ang), np.full(n_seg, z1)])
        scol = side_color or color
        cam_mid = self._to_cam([[cx, cy, (z0 + z1) / 2.0]])[0, 2]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            quad = np.array([bot[i], bot[j], top[j], top[i]])
            self.add_poly(quad, scol, layer=layer, stroke="self", stroke_w=0.45, cull=True, metallic=metallic,
                          opacity=opacity, z_bias=z_bias)
        self.add_poly(top, color, layer=layer, stroke=stroke, stroke_w=top_stroke_w,
                      cull=True, metallic=metallic, opacity=opacity, z_bias=z_bias + 0.03)
        self.add_poly(bot[::-1], scol, layer=layer, stroke=stroke, stroke_w=stroke_w,
                      cull=True, metallic=metallic, opacity=opacity, z_bias=z_bias + 0.03)

    def add_cylinder_between(self, p0, p1, r, color, n_seg=18, layer=0.0,
                             side_color=None, stroke=INK_DARK, stroke_w=0.45,
                             metallic=False, opacity=1.0, caps=True, z_bias=0.0):
        """Cilindro 3D entre dos puntos cualesquiera p0 y p1."""
        p0 = np.asarray(p0, dtype=float)
        p1 = np.asarray(p1, dtype=float)
        v = p1 - p0
        L = float(np.linalg.norm(v))
        if L < 1e-6:
            return
        ez = v / L
        ref = np.array([0.0, 0.0, 1.0]) if abs(ez[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        ex = np.cross(ref, ez)
        ex /= np.linalg.norm(ex)
        ey = np.cross(ez, ex)

        ang = np.linspace(0, 2 * math.pi, n_seg, endpoint=False)
        ca, sa = np.cos(ang)[:, None], np.sin(ang)[:, None]
        ring = r * (ca * ex[None, :] + sa * ey[None, :])
        bot = p0[None, :] + ring
        top = p1[None, :] + ring
        scol = side_color or color
        for i in range(n_seg):
            j = (i + 1) % n_seg
            quad = np.array([bot[i], bot[j], top[j], top[i]])
            self.add_poly(quad, scol, layer=layer, stroke="self", stroke_w=0.45, cull=True,
                          metallic=metallic, opacity=opacity, z_bias=z_bias)
        if caps:
            self.add_poly(top, color, layer=layer, stroke=stroke, stroke_w=stroke_w,
                          cull=True, metallic=metallic, opacity=opacity, z_bias=z_bias + 0.02)
            self.add_poly(bot[::-1], color, layer=layer, stroke=stroke, stroke_w=stroke_w,
                          cull=True, metallic=metallic, opacity=opacity, z_bias=z_bias + 0.02)

    def add_lathe_axis(self, origin, axis_vec, segments, n_seg=20, layer=0.0,
                       cap_start=True, cap_end=True, stroke_cap=INK_DARK, stroke_w=0.45):
        """Superficie de revolución continua SIN solapes a lo largo de axis_vec.
        segments: lista de (s0, r0, s1, r1, color, metallic) contiguos a lo largo del eje.
        Al vivir todos los anillos en la misma capa sin intersecarse, el z-sort 3D es perfecto."""
        p0 = np.asarray(origin, dtype=float)
        ez = np.asarray(axis_vec, dtype=float)
        ez = ez / (np.linalg.norm(ez) + 1e-12)
        ref = np.array([0.0, 0.0, 1.0]) if abs(ez[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        ex = np.cross(ref, ez)
        ex /= np.linalg.norm(ex)
        ey = np.cross(ez, ex)

        ang = np.linspace(0, 2 * math.pi, n_seg, endpoint=False)
        ca, sa = np.cos(ang)[:, None], np.sin(ang)[:, None]
        unit_ring = ca * ex[None, :] + sa * ey[None, :]

        for idx, (s0, r0, s1, r1, col, met) in enumerate(segments):
            ring0 = p0[None, :] + s0 * ez[None, :] + r0 * unit_ring
            ring1 = p0[None, :] + s1 * ez[None, :] + r1 * unit_ring
            for i in range(n_seg):
                j = (i + 1) % n_seg
                quad = np.array([ring0[i], ring0[j], ring1[j], ring1[i]])
                self.add_poly(quad, col, layer=layer, stroke="self", stroke_w=0.45,
                              cull=True, metallic=met)
            if idx == 0 and cap_start and r0 > 1e-4:
                self.add_poly(ring0[::-1], col, layer=layer, stroke=stroke_cap, stroke_w=stroke_w,
                              cull=True, metallic=met)
            if idx == len(segments) - 1 and cap_end and r1 > 1e-4:
                self.add_poly(ring1, col, layer=layer, stroke=stroke_cap, stroke_w=stroke_w,
                              cull=True, metallic=met)

    def add_dome(self, cx, cy, z0, r, h, color, n_lat=7, n_lon=20, layer=0.0,
                 metallic=False, opacity=1.0, z_bias=0.0):
        """Cúpula semiesférica (para LEDs de 5 mm, gotas de estaño, etc.)."""
        lons = np.linspace(0, 2 * math.pi, n_lon, endpoint=False)
        lats = np.linspace(0, math.pi / 2.0, n_lat + 1)
        for il in range(n_lat):
            r0, z_a = r * math.cos(lats[il]), z0 + h * math.sin(lats[il])
            r1, z_b = r * math.cos(lats[il + 1]), z0 + h * math.sin(lats[il + 1])
            for j in range(n_lon):
                jn = (j + 1) % n_lon
                p00 = [cx + r0 * math.cos(lons[j]), cy + r0 * math.sin(lons[j]), z_a]
                p10 = [cx + r0 * math.cos(lons[jn]), cy + r0 * math.sin(lons[jn]), z_a]
                if il == n_lat - 1:
                    p_top = [cx, cy, z0 + h]
                    self.add_poly([p00, p10, p_top], color, layer=layer, stroke="self", stroke_w=0.45,
                                  cull=True, metallic=metallic, opacity=opacity, z_bias=z_bias)
                else:
                    p11 = [cx + r1 * math.cos(lons[jn]), cy + r1 * math.sin(lons[jn]), z_b]
                    p01 = [cx + r1 * math.cos(lons[j]), cy + r1 * math.sin(lons[j]), z_b]
                    self.add_poly([p00, p10, p11, p01], color, layer=layer, stroke="self", stroke_w=0.45,
                                  cull=True, metallic=metallic, opacity=opacity, z_bias=z_bias)

    def add_frustum(self, cx, cy, z0, z1, r0, r1, color, n_seg=14, layer=0.0,
                    metallic=False, stroke=INK_DARK, stroke_w=0.35, z_bias=0.0):
        """Tronco de cono (conos de soldadura, biseles, puntas de pines)."""
        ang = np.linspace(0, 2 * math.pi, n_seg, endpoint=False)
        bot = np.column_stack([cx + r0 * np.cos(ang), cy + r0 * np.sin(ang), np.full(n_seg, z0)])
        top = np.column_stack([cx + r1 * np.cos(ang), cy + r1 * np.sin(ang), np.full(n_seg, z1)])
        if z1 < z0:
            bot, top = top, bot
        for i in range(n_seg):
            j = (i + 1) % n_seg
            self.add_poly([bot[i], bot[j], top[j], top[i]], color, layer=layer, stroke="self", stroke_w=0.4,
                          cull=True, metallic=metallic, z_bias=z_bias)
        self.add_poly(top, color, layer=layer, stroke=stroke, stroke_w=stroke_w,
                      cull=True, metallic=metallic, z_bias=z_bias + 0.01)
        self.add_poly(bot[::-1], color, layer=layer, stroke=stroke, stroke_w=stroke_w,
                      cull=True, metallic=metallic, z_bias=z_bias + 0.01)

    def add_disk(self, cx, cy, z, r, color, n_seg=16, layer=0.0, stroke=INK_DARK, stroke_w=0.45,
                 flat_color=False, z_bias=0.0, side=+1, cull=True):
        ang = np.linspace(0, 2 * math.pi, n_seg, endpoint=False)
        if side < 0:
            ang = ang[::-1]
        pts = np.column_stack([cx + r * np.cos(ang), cy + r * np.sin(ang), np.full(n_seg, z)])
        self.add_poly(pts, color, layer=layer, stroke=stroke, stroke_w=stroke_w,
                      cull=cull, flat_color=flat_color, z_bias=z_bias)

    def add_rect_2d(self, cx, cy, z, dx, dy, color, layer=0.0, stroke=INK_DARK, stroke_w=0.45,
                    flat_color=False, z_bias=0.0, side=+1, cull=True):
        hx, hy = dx / 2.0, dy / 2.0
        pts = np.array([[cx - hx, cy - hy, z], [cx + hx, cy - hy, z],
                        [cx + hx, cy + hy, z], [cx - hx, cy + hy, z]])
        if side < 0:
            pts = pts[::-1]
        self.add_poly(pts, color, layer=layer, stroke=stroke, stroke_w=stroke_w,
                      cull=cull, flat_color=flat_color, z_bias=z_bias)

    # =========================================================================
    # Primitivas electrónicas reutilizables (doble cara automática!)
    # =========================================================================
    def pcb_rect(self, w, h, t=1.6, color=COL_PCB_BLUE, side_color=None, corner_r=0.8,
                 n_corner=4, z0=0.0, bot_color=None):
        """PCB rectangular con esquinas redondeadas opcionales en capa base 0."""
        scol = side_color or darken(color, 34)
        bcol = bot_color or color
        hx, hy = w / 2.0, h / 2.0
        if corner_r <= 0.05:
            pts2d = np.array([[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy]])
        else:
            r = min(corner_r, hx * 0.45, hy * 0.45)
            corners = [
                (hx - r, -hy + r, -math.pi / 2, 0.0),
                (hx - r, hy - r, 0.0, math.pi / 2),
                (-hx + r, hy - r, math.pi / 2, math.pi),
                (-hx + r, -hy + r, math.pi, 1.5 * math.pi),
            ]
            pts_list = []
            for ccx, ccy, a0, a1 in corners:
                for a in np.linspace(a0, a1, n_corner, endpoint=True):
                    pts_list.append([ccx + r * math.cos(a), ccy + r * math.sin(a)])
            pts2d = np.array(pts_list)

        n = len(pts2d)
        bot = np.column_stack([pts2d[:, 0], pts2d[:, 1], np.full(n, z0)])
        top = np.column_stack([pts2d[:, 0], pts2d[:, 1], np.full(n, z0 + t)])
        L = self._layer_base
        for i in range(n):
            j = (i + 1) % n
            self.add_poly([bot[i], bot[j], top[j], top[i]], scol, layer=L,
                          stroke=INK_DARK if corner_r <= 0.05 else None, stroke_w=0.6, cull=True)
        self.add_poly(top, lighten(color, 10), layer=L + 0.1, stroke=INK_DARK, stroke_w=0.95, cull=True)
        self.add_poly(bot[::-1], lighten(bcol, 10), layer=L + 0.1, stroke=INK_DARK, stroke_w=0.95, cull=True)

    def pcb_circle(self, r, t=1.6, color=COL_PCB_BLUE, side_color=None, n_seg=64, z0=0.0):
        scol = side_color or darken(color, 34)
        L = self._layer_base
        self.add_cylinder(0.0, 0.0, z0, z0 + t, r, lighten(color, 10), n_seg=n_seg,
                          layer=L + 0.1, side_color=scol, stroke=INK_DARK, top_stroke_w=1.05)

    def pcb_mounting_hole(self, x, y, r_hole=1.5, r_ring=2.4, t=1.6, z0=0.0, plated=True):
        """Taladro de fijación visible por ambas caras (anillo metálico + hueco claro)."""
        for side, z in [(+1, z0 + t + 0.02), (-1, z0 - 0.02)]:
            L = self.side_layer(side, 0.5)
            if plated:
                self.add_disk(x, y, z, r_ring, COL_GOLD, n_seg=18, layer=L,
                              stroke=INK_DARK, stroke_w=0.4, side=side)
            self.add_disk(x, y, z + side * 0.015, r_hole, (238, 244, 250), n_seg=18,
                          layer=L + 0.15, stroke=INK_DARK, stroke_w=0.55, flat_color=True, side=side)

    def pcb_th_pad(self, x, y, t=1.6, z0=0.0, r_pad=0.92, r_hole=0.46, square=False,
                   pad_col=COL_GOLD, hole_col=(28, 32, 40), ring_highlight=None):
        """Pad pasante (through-hole) en AMBAS caras de la PCB."""
        for side, z in [(+1, z0 + t + 0.02), (-1, z0 - 0.02)]:
            L = self.side_layer(side, 0.8)
            if ring_highlight is not None:
                self.add_disk(x, y, z - side * 0.005, r_pad + 0.28, ring_highlight, n_seg=14,
                              layer=L - 0.1, stroke=None, flat_color=True, side=side)
            if square:
                self.add_rect_2d(x, y, z, r_pad * 1.95, r_pad * 1.95, pad_col, layer=L,
                                 stroke=INK_DARK, stroke_w=0.35, side=side)
            else:
                self.add_disk(x, y, z, r_pad, pad_col, n_seg=12, layer=L,
                              stroke=INK_DARK, stroke_w=0.35, side=side)
            self.add_disk(x, y, z + side * 0.012, r_hole, hole_col, n_seg=10, layer=L + 0.12,
                          stroke=None, flat_color=True, side=side)

    def pcb_smd_pad(self, x, y, w, h, z, side=+1, color=COL_SILVER, stroke_w=0.35):
        L = self.side_layer(side, 0.9)
        self.add_rect_2d(x, y, z + side * 0.02, w, h, color, layer=L,
                         stroke=INK_DARK, stroke_w=stroke_w, side=side)

    def pcb_trace(self, pts2d, z, side=+1, color="#2D78BE", width=0.95):
        """Pista de cobre bajo máscara de soldadura, visible solo desde su cara."""
        n_cam = self.R @ (self.M[:3, :3] @ np.array([0.0, 0.0, float(side)]))
        if n_cam[2] <= 0.05:
            return
        L = self.side_layer(side, 0.35)
        pts3 = [[p[0], p[1], z + side * 0.015] for p in pts2d]
        self.add_polyline(pts3, color=color, width=width, layer=L, opacity=0.85)

    def pcb_silk_rect(self, cx, cy, w, h, z, side=+1, color="#DCE8F8", width=0.85):
        n_cam = self.R @ (self.M[:3, :3] @ np.array([0.0, 0.0, float(side)]))
        if n_cam[2] <= 0.05:
            return
        L = self.side_layer(side, 0.6)
        hx, hy = w / 2.0, h / 2.0
        zz = z + side * 0.025
        pts = [[cx - hx, cy - hy, zz], [cx + hx, cy - hy, zz],
               [cx + hx, cy + hy, zz], [cx - hx, cy + hy, zz]]
        self.add_polyline(pts, color=color, width=width, layer=L, closed=True)

    def pcb_silk_circle(self, cx, cy, r, z, side=+1, color="#DCE8F8", width=0.85, n_seg=28):
        n_cam = self.R @ (self.M[:3, :3] @ np.array([0.0, 0.0, float(side)]))
        if n_cam[2] <= 0.05:
            return
        L = self.side_layer(side, 0.6)
        ang = np.linspace(0, 2 * math.pi, n_seg, endpoint=False)
        zz = z + side * 0.025
        pts = [[cx + r * math.cos(a), cy + r * math.sin(a), zz] for a in ang]
        self.add_polyline(pts, color=color, width=width, layer=L, closed=True)

    def pcb_silk_line(self, p0, p1, z, side=+1, color="#DCE8F8", width=0.85):
        n_cam = self.R @ (self.M[:3, :3] @ np.array([0.0, 0.0, float(side)]))
        if n_cam[2] <= 0.05:
            return
        L = self.side_layer(side, 0.6)
        zz = z + side * 0.025
        self.add_line([p0[0], p0[1], zz], [p1[0], p1[1], zz], color=color, width=width, layer=L)

    def solder_fillet(self, cx, cy, z, side=+1, r_base=0.82, h=0.65):
        """Gota/cono de estaño brillante alrededor de una patilla soldada."""
        L = self.side_layer(side, 4.0)
        self.add_frustum(cx, cy, z, z + side * h, r_base, 0.34, COL_SILVER,
                         n_seg=10, layer=L, metallic=True, stroke=INK_SOFT, stroke_w=0.25)

    def male_header_strip(self, pins_xy, z_bot=0.0, z_top=1.6, side=-1,
                          pin_len=6.0, stub_len=1.6, spacer_h=2.5,
                          pin_colors=None, right_angle_dir=None, show_solder=True):
        """Tira de pines macho 2,54 mm con separador plástico negro + pines dorados + soldadura.
        side=-1: el separador plástico y los pines largos salen hacia -Z (bajo la PCB).
        side=+1: salen hacia +Z (encima de la PCB).
        right_angle_dir: None o tupla unitaria (dx, dy) para pines acodados 90°."""
        xs = [p[0] for p in pins_xy]
        ys = [p[1] for p in pins_xy]
        cx, cy = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
        dx = (max(xs) - min(xs)) + 2.50
        dy = (max(ys) - min(ys)) + 2.50

        L_main = self.side_layer(side, 4.0)
        L_opp  = self.side_layer(-side, 4.0)
        z_surf = z_top if side > 0 else z_bot
        z_opp  = z_bot if side > 0 else z_top

        # Separador plástico negro segmentado + pines en la MISMA capa L_main para z-sort real
        for px, py in pins_xy:
            z0_s = z_surf if side > 0 else (z_surf - spacer_h)
            self.add_box(px, py, z0_s, 2.44, 2.44, spacer_h, COL_PLASTIC_BK,
                         layer=L_main, stroke=INK_DARK, stroke_w=0.4,
                         top_color=lighten(COL_PLASTIC_BK, 12))

        for i, (px, py) in enumerate(pins_xy):
            pcol = pin_colors[i] if (pin_colors and pin_colors[i] is not None) else COL_GOLD
            is_metal = (pcol == COL_GOLD or pcol == COL_SILVER)
            if right_angle_dir is None:
                # Pin recto (sin solape con el bloque plástico; si pin_len<=0 está enchufado en zócalo!)
                if pin_len > 0.05:
                    z0_p = (z_surf + spacer_h) if side > 0 else (z_surf - spacer_h - pin_len)
                    self.add_box(px, py, z0_p, 0.64, 0.64, pin_len, pcol,
                                 layer=L_main, stroke=INK_DARK, stroke_w=0.3, metallic=is_metal)
            else:
                # Pin acodado 90° en la dirección right_angle_dir = (ux, uy)
                ux, uy = right_angle_dir
                z_knee = z_surf + side * (spacer_h + 1.4)
                z_start = z_surf + side * spacer_h
                self.add_box(px, py, min(z_start, z_knee), 0.64, 0.64, abs(z_knee - z_start), pcol,
                             layer=L_main, stroke=INK_DARK, stroke_w=0.3, metallic=is_metal)
                p_start_h = (px + ux * 0.32, py + uy * 0.32, z_knee)
                p_end = (px + ux * pin_len, py + uy * pin_len, z_knee)
                self.add_cylinder_between(p_start_h, p_end, 0.34, pcol, n_seg=8,
                                          layer=L_main, metallic=is_metal, stroke_w=0.25)

            # Punta soldada en el lado opuesto de la PCB
            if show_solder:
                self.solder_fillet(px, py, z_opp, side=-side)
                z0_st = (z_opp + 0.65) if (-side) > 0 else (z_opp - 0.65 - max(0.3, stub_len - 0.65))
                self.add_box(px, py, z0_st, 0.58, 0.58, max(0.3, stub_len - 0.65), pcol,
                             layer=L_opp, stroke=INK_DARK, stroke_w=0.28, metallic=is_metal)

    def female_header_strip(self, pins_xy, z_surf=1.6, side=+1, height=8.5,
                            show_legs=True, leg_len=3.0, z_opp=0.0,
                            pin_highlights=None):
        """Zócalo hembra 2,54 mm segmentado por celda (cada pin tiene su propio bloque 2,54×2,54
        para que la profundidad 3D sea exacta en toda la longitud, sin huecos ocultos ni patas superpuestas)."""
        L_main = self.side_layer(side, 4.0)
        L_opp  = self.side_layer(-side, 4.0)
        z0_b = z_surf if side > 0 else (z_surf - height)
        zt = z_surf + side * (height + 0.04)

        for i, (px, py) in enumerate(pins_xy):
            # Bloque individual 2.54×2.54 mm por pin -> z-sort perfecto en tiras largas (12p, 10p, 8p, 6p)
            self.add_box(px, py, z0_b, 2.54, 2.54, height, COL_PLASTIC_BK, layer=L_main,
                         stroke="#1D222B", stroke_w=0.42, top_color=lighten(COL_PLASTIC_BK, 16),
                         bot_color=lighten(COL_PLASTIC_BK, 16))
            self.add_rect_2d(px, py, zt, 1.32, 1.32, COL_PLASTIC_DK, layer=L_main,
                             stroke="#6A7688", stroke_w=0.40, flat_color=True, side=side, z_bias=0.65)
            self.add_rect_2d(px, py, zt + side * 0.015, 0.56, 0.56, COL_GOLD, layer=L_main,
                             stroke=None, flat_color=True, side=side, z_bias=0.72)
            if pin_highlights and i in pin_highlights:
                self.add_disk(px, py, zt + side * 0.025, 0.84, pin_highlights[i], n_seg=12,
                              layer=L_main, stroke="#FFFFFF", stroke_w=0.4,
                              flat_color=True, side=side, z_bias=0.80)
            if show_legs:
                z0_l = z_opp if (-side) > 0 else (z_opp - leg_len)
                self.add_box(px, py, z0_l, 0.52, 0.52, leg_len, COL_SILVER,
                             layer=L_opp, stroke=INK_DARK, stroke_w=0.28, metallic=True, z_bias=-0.45)

    # --- Componentes SMD detallados (TODO en misma capa L = side_layer(side, 4.0), cero solapes) ---
    def smd_resistor(self, cx, cy, z, size="0603", yaw=0.0, code=None, side=+1):
        dims = {"0402": (1.0, 0.5, 0.35), "0603": (1.6, 0.85, 0.48),
                "0805": (2.0, 1.25, 0.55), "1206": (3.2, 1.6, 0.6)}
        L_body, W, H = dims.get(size, (1.6, 0.85, 0.48))
        L = self.side_layer(side, 4.0)
        z0 = z if side > 0 else (z - H)
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        cap = L_body * 0.24
        mid = L_body - 2.0 * cap
        # Terminales plateados y cuerpo negro contiguos sin solape en la MISMA capa L
        self.add_box(-L_body / 2 + cap / 2, 0, z0, cap, W, H, COL_SILVER,
                     layer=L, stroke=INK_DARK, stroke_w=0.28, metallic=True)
        self.add_box(0, 0, z0, mid, W * 0.96, H * 0.96, COL_RES_BODY,
                     layer=L, stroke=INK_DARK, stroke_w=0.28, top_color=(46, 52, 62))
        self.add_box(+L_body / 2 - cap / 2, 0, z0, cap, W, H, COL_SILVER,
                     layer=L, stroke=INK_DARK, stroke_w=0.28, metallic=True)
        if code:
            self.add_plane_text(0, 0, z + side * (H * 0.96 + 0.03), code, size_mm=W * 0.58,
                                color="#E6EEF8", side=side, layer=L, z_bias=0.14)
        self.pop_tf()

    def smd_cap(self, cx, cy, z, size="0603", yaw=0.0, tantalum=False, side=+1):
        dims = {"0402": (1.0, 0.5, 0.45), "0603": (1.6, 0.85, 0.65),
                "0805": (2.0, 1.25, 0.85), "1206": (3.2, 1.6, 1.1),
                "A": (3.2, 1.6, 1.45)}
        L_body, W, H = dims.get(size, (1.6, 0.85, 0.65))
        L = self.side_layer(side, 4.0)
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        bcol = COL_CAP_TANT if tantalum else COL_CAP_TAN
        if tantalum:
            # Tantalio real: patillas metálicas bajas en extremos + cuerpo moldeado central más alto (0 solape)
            cap = L_body * 0.16
            mid = L_body - 2.0 * cap
            h_leg = H * 0.46
            z0_b = z if side > 0 else (z - H)
            z0_l = z if side > 0 else (z - h_leg)
            self.add_box(-L_body / 2 + cap / 2, 0, z0_l, cap, W * 0.72, h_leg, COL_SILVER,
                         layer=L, stroke=INK_DARK, stroke_w=0.28, metallic=True)
            self.add_box(0, 0, z0_b, mid, W, H, bcol,
                         layer=L, stroke=INK_DARK, stroke_w=0.32, top_color=lighten(bcol, 18))
            self.add_box(+L_body / 2 - cap / 2, 0, z0_l, cap, W * 0.72, h_leg, COL_SILVER,
                         layer=L, stroke=INK_DARK, stroke_w=0.28, metallic=True)
            # Banda polaridad positiva en la cara superior del cuerpo
            self.add_rect_2d(-mid * 0.30, 0, z + side * (H + 0.03), mid * 0.18, W * 0.88,
                             (168, 102, 18), layer=L, stroke=None, side=side, z_bias=0.14)
        else:
            cap = L_body * 0.22
            mid = L_body - 2.0 * cap
            z0 = z if side > 0 else (z - H)
            self.add_box(-L_body / 2 + cap / 2, 0, z0, cap, W, H, COL_SILVER,
                         layer=L, stroke=INK_DARK, stroke_w=0.28, metallic=True)
            self.add_box(0, 0, z0, mid, W * 0.96, H * 0.96, bcol,
                         layer=L, stroke=INK_DARK, stroke_w=0.28, top_color=lighten(bcol, 18))
            self.add_box(+L_body / 2 - cap / 2, 0, z0, cap, W, H, COL_SILVER,
                         layer=L, stroke=INK_DARK, stroke_w=0.28, metallic=True)
        self.pop_tf()

    def smd_led(self, cx, cy, z, color_name="red", size="0603", yaw=0.0, side=+1):
        dims = {"0603": (1.6, 0.85, 0.6), "0805": (2.0, 1.25, 0.75)}
        L_body, W, H = dims.get(size, (1.6, 0.85, 0.6))
        L = self.side_layer(side, 4.0)
        h_base = H * 0.45
        h_lens = H - h_base
        z0 = z if side > 0 else (z - h_base)
        z_lens = (z + h_base) if side > 0 else (z - H)
        lcol = LED_COLORS.get(color_name, LED_COLORS["red"])
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        cap = L_body * 0.20
        mid = L_body - 2.0 * cap
        # Base cerámica + terminales laterales sin solape, lente encima — TODO en capa L
        self.add_box(-L_body / 2 + cap / 2, 0, z0, cap, W, h_base, COL_SILVER, layer=L, metallic=True, stroke_w=0.25)
        self.add_box(0, 0, z0, mid, W, h_base, COL_CERAMIC, layer=L, stroke=INK_DARK, stroke_w=0.28)
        self.add_box(+L_body / 2 - cap / 2, 0, z0, cap, W, h_base, COL_SILVER, layer=L, metallic=True, stroke_w=0.25)
        self.add_box(0, 0, z_lens, mid * 0.96, W * 0.88, h_lens, lcol,
                     layer=L, stroke=INK_DARK, stroke_w=0.30, top_color=lighten(lcol, 32))
        self.pop_tf()

    def smd_inductor(self, cx, cy, z, w=1.6, h=0.85, t=0.8, yaw=0.0, side=+1):
        """Inductor RF SMD (azul/blanco bobinado) sin solape ni planos falsos."""
        L = self.side_layer(side, 4.0)
        z0 = z if side > 0 else (z - t)
        cap = w * 0.23
        mid = w - 2.0 * cap
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        self.add_box(-w / 2 + cap / 2, 0, z0, cap, h, t, COL_SILVER, layer=L, metallic=True, stroke_w=0.25)
        self.add_box(0, 0, z0, mid, h * 0.94, t * 0.96, (64, 118, 184), layer=L,
                     stroke=INK_DARK, stroke_w=0.28, top_color=(88, 146, 214))
        self.add_box(+w / 2 - cap / 2, 0, z0, cap, h, t, COL_SILVER, layer=L, metallic=True, stroke_w=0.25)
        self.pop_tf()

    def smd_ic_tqfp(self, cx, cy, z, body=7.0, h=1.0, pins_per_side=8, yaw=0.0, label="ATmega328P", side=+1):
        """Encapsulado TQFP con patillas gull-wing plateadas en los 4 lados y marca pin 1."""
        L = self.side_layer(side, 4.0)
        z0 = z if side > 0 else (z - h)
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        pitch = (body * 0.78) / max(1, pins_per_side - 1)
        leg_l = 0.95
        leg_w = min(0.38, pitch * 0.52)
        z_leg = z if side > 0 else (z - 0.32)
        for i in range(pins_per_side):
            off = (i - (pins_per_side - 1) / 2.0) * pitch
            # 4 lados estrictamente fuera del cuerpo (sin solape; z_bias=-0.35 mantiene el cuerpo sobre patas planas)
            self.add_box(off, -body / 2 - leg_l / 2, z_leg, leg_w, leg_l, 0.32, COL_SILVER,
                         layer=L, metallic=True, stroke_w=0.22, z_bias=-0.35)
            self.add_box(off, +body / 2 + leg_l / 2, z_leg, leg_w, leg_l, 0.32, COL_SILVER,
                         layer=L, metallic=True, stroke_w=0.22, z_bias=-0.35)
            self.add_box(-body / 2 - leg_l / 2, off, z_leg, leg_l, leg_w, 0.32, COL_SILVER,
                         layer=L, metallic=True, stroke_w=0.22, z_bias=-0.35)
            self.add_box(+body / 2 + leg_l / 2, off, z_leg, leg_l, leg_w, 0.32, COL_SILVER,
                         layer=L, metallic=True, stroke_w=0.22, z_bias=-0.35)
        self.add_box(0, 0, z0, body, body, h, COL_IC_BODY, layer=L,
                     stroke=INK_DARK, stroke_w=0.55, top_color=COL_IC_TOP, bot_color=COL_IC_TOP)
        zt = z + side * (h + 0.03)
        self.add_disk(-body * 0.34, -body * 0.34, zt, 0.45, (140, 148, 162), n_seg=10,
                      layer=L, stroke=None, flat_color=True, side=side, z_bias=0.10)
        if label:
            self.add_plane_text(0, 0, zt + side * 0.02, label, size_mm=min(1.15, body * 0.16),
                                color="#C4CEDC", side=side, layer=L, bold=False, z_bias=0.14)
        self.pop_tf()

    def smd_ic_soic(self, cx, cy, z, w=4.4, length=8.8, h=1.4, pins_per_side=7, yaw=0.0, label="", side=+1):
        """Encapsulado SOIC/SSOP con patillas metálicas en los dos lados largos."""
        L = self.side_layer(side, 4.0)
        z0 = z if side > 0 else (z - h)
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        pitch = (length * 0.84) / max(1, pins_per_side - 1)
        leg_l = 1.05
        leg_w = min(0.42, pitch * 0.52)
        z_leg = z if side > 0 else (z - 0.34)
        for i in range(pins_per_side):
            py = (i - (pins_per_side - 1) / 2.0) * pitch
            self.add_box(-w / 2 - leg_l / 2, py, z_leg, leg_l, leg_w, 0.34, COL_SILVER,
                         layer=L, metallic=True, stroke_w=0.22, z_bias=-0.55)
            self.add_box(+w / 2 + leg_l / 2, py, z_leg, leg_l, leg_w, 0.34, COL_SILVER,
                         layer=L, metallic=True, stroke_w=0.22, z_bias=-0.55)
        self.add_box(0, 0, z0, w, length, h, COL_IC_BODY, layer=L,
                     stroke=INK_DARK, stroke_w=0.55, top_color=COL_IC_TOP, bot_color=COL_IC_TOP)
        zt = z + side * (h + 0.03)
        self.add_disk(-w * 0.30, length * 0.38, zt, 0.38, (140, 148, 162), n_seg=10,
                      layer=L, stroke=None, flat_color=True, side=side, z_bias=0.10)
        if label:
            self.add_plane_text(0, 0, zt + side * 0.02, label, size_mm=min(1.05, w * 0.24),
                                color="#C8D2E0", angle_deg=90, side=side, layer=L, bold=False, z_bias=0.14)
        self.pop_tf()

    def smd_ic_qfn(self, cx, cy, z, body=4.0, h=0.85, pins_per_side=6, yaw=0.0, label="", side=+1):
        """Encapsulado QFN (MPU-6050, SX1231H) con terminaciones perimetrales plateadas."""
        L = self.side_layer(side, 4.0)
        z0 = z if side > 0 else (z - h)
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        pitch = (body * 0.76) / max(1, pins_per_side - 1)
        pw = min(0.32, pitch * 0.5)
        for i in range(pins_per_side):
            off = (i - (pins_per_side - 1) / 2.0) * pitch
            for px, py, dx, dy in [(off, -body / 2 - 0.18, pw, 0.35), (off, body / 2 + 0.18, pw, 0.35),
                                   (-body / 2 - 0.18, off, 0.35, pw), (body / 2 + 0.18, off, 0.35, pw)]:
                self.add_rect_2d(px, py, z + side * 0.04, dx, dy, COL_SILVER,
                                 layer=L, stroke=None, side=side)
        self.add_box(0, 0, z0, body, body, h, COL_IC_BODY, layer=L,
                     stroke=INK_DARK, stroke_w=0.5, top_color=COL_IC_TOP, bot_color=COL_IC_TOP)
        zt = z + side * (h + 0.03)
        self.add_disk(-body * 0.32, body * 0.32, zt, 0.32, (154, 162, 176), n_seg=10,
                      layer=L, stroke=None, flat_color=True, side=side, z_bias=0.10)
        if label:
            self.add_plane_text(0, 0, zt + side * 0.02, label, size_mm=min(0.9, body * 0.20),
                                color="#C4CEDC", side=side, layer=L, bold=False, z_bias=0.14)
        self.pop_tf()

    def smd_ic_sot23(self, cx, cy, z, n_pins=5, yaw=0.0, label="", side=+1):
        """Regulador SOT-23-5 o SOT-23-3."""
        L = self.side_layer(side, 4.0)
        h = 1.05
        z0 = z if side > 0 else (z - h)
        z_leg = z if side > 0 else (z - 0.28)
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        self.add_box(0, 0, z0, 2.9, 1.6, h, COL_IC_BODY, layer=L, stroke=INK_DARK, stroke_w=0.4,
                     top_color=COL_IC_TOP)
        # 3 pines abajo fuera del cuerpo (y = -0.8 - 0.35 = -1.15)
        for px in (-0.95, 0.0, 0.95):
            self.add_box(px, -1.15, z_leg, 0.42, 0.70, 0.28, COL_SILVER, layer=L, metallic=True, stroke_w=0.2)
        top_xs = (-0.95, 0.95) if n_pins >= 5 else (0.0,)
        for px in top_xs:
            self.add_box(px, 1.15, z_leg, 0.42, 0.70, 0.28, COL_SILVER, layer=L, metallic=True, stroke_w=0.2)
        if label:
            self.add_plane_text(0, 0, z + side * (h + 0.03), label, size_mm=0.68,
                                color="#C4CEDC", side=side, layer=L, bold=False, z_bias=0.14)
        self.pop_tf()

    def smd_ic_sot223(self, cx, cy, z, yaw=0.0, label="AMS1117", bridge_3v3=False, side=+1):
        """Regulador SOT-223 (AMS1117-3.3) con aleta ancha + 3 pines + puente 3,3 V opcional."""
        L = self.side_layer(side, 4.0)
        h = 1.55
        z0 = z if side > 0 else (z - h)
        z_leg = z if side > 0 else (z - 0.38)
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        # Aleta superior (y = 1.75 + 0.70 = 2.45) y 3 patillas inferiores (y = -1.75 - 0.80 = -2.55) sin solape
        self.add_box(0, 2.45, z_leg, 3.1, 1.4, 0.38, COL_SILVER, layer=L, metallic=True, stroke_w=0.3)
        for px in (-2.3, 0.0, 2.3):
            self.add_box(px, -2.55, z_leg, 0.8, 1.6, 0.38, COL_SILVER, layer=L, metallic=True, stroke_w=0.28)
        self.add_box(0, 0, z0, 6.5, 3.5, h, COL_IC_BODY, layer=L, stroke=INK_DARK, stroke_w=0.5,
                     top_color=COL_IC_TOP)
        if label:
            txt_ang = 180.0 if (abs((yaw % 360) - 180.0) < 45.0) else 0.0
            self.add_plane_text(0, 0.0, z + side * (h + 0.03), label, size_mm=0.95,
                                color="#D0DAE8", angle_deg=txt_ang, side=side, layer=L, bold=False, z_bias=0.14)
        if bridge_3v3:
            # Puente dorado sobre pin 2 y pin 3 (por encima de z_leg sin solape)
            zb = (z + 0.38) if side > 0 else (z - 0.38 - 0.90)
            self.add_box(1.15, -2.55, zb, 3.3, 1.35, 0.90, (252, 196, 28),
                         layer=L, stroke="#8A4B00", stroke_w=0.55)
        self.pop_tf()

    def smd_crystal(self, cx, cy, z, w=3.2, h=2.5, t=0.85, yaw=0.0, label="", side=+1):
        """Cristal metálico SMD de 4 pads con tapa brillante."""
        L = self.side_layer(side, 4.0)
        h_base = t * 0.42
        h_lid = t - h_base
        z0 = z if side > 0 else (z - h_base)
        z_lid = (z + h_base) if side > 0 else (z - t)
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        self.add_box(0, 0, z0, w, h, h_base, COL_GOLD, layer=L, stroke=INK_DARK, stroke_w=0.32, metallic=True)
        self.add_box(0, 0, z_lid, w * 0.90, h * 0.88, h_lid, COL_SILVER,
                     layer=L, stroke=INK_DARK, stroke_w=0.38, metallic=True,
                     top_color=(224, 232, 240))
        if label:
            self.add_plane_text(0, 0, z + side * (t + 0.03), label, size_mm=min(0.72, h * 0.32),
                                color="#3A4656", side=side, layer=L, bold=True, z_bias=0.14)
        self.pop_tf()

    def tact_switch_smd(self, cx, cy, z, w=4.2, h=3.2, t=1.4, btn_col=COL_BTN_WHITE, yaw=0.0, side=+1):
        """Botón pulsador SMD pequeño (RESET de Pro Mini / UNO)."""
        L = self.side_layer(side, 4.0)
        h_base = t * 0.65
        h_cap = t - h_base
        z0 = z if side > 0 else (z - h_base)
        z_cap = (z + h_base) if side > 0 else (z - t)
        self.push_tf(tx=cx, ty=cy, rz=yaw)
        z_leg = z if side > 0 else (z - 0.28)
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.add_box(sx * (w / 2 + 0.35), sy * (h * 0.30), z_leg, 0.70, 0.55, 0.28,
                             COL_SILVER, layer=L, metallic=True, stroke_w=0.22)
        self.add_box(0, 0, z0, w, h, h_base, COL_CERAMIC, layer=L, stroke=INK_DARK, stroke_w=0.4)
        self.add_box(0, 0, z_cap, w * 0.96, h * 0.96, h_cap, COL_SILVER,
                     layer=L, stroke=INK_DARK, stroke_w=0.4, metallic=True)
        z_b0 = z + side * t
        z_b1 = z + side * (t + 0.95)
        self.add_cylinder(0, 0, min(z_b0, z_b1), max(z_b0, z_b1), min(w, h) * 0.30, btn_col,
                          n_seg=14, layer=L, stroke=INK_DARK, stroke_w=0.4)
        self.pop_tf()

    # =========================================================================
    # Auto-encuadre y renderizado SVG -> PNG
    # =========================================================================
    def _compute_viewport(self):
        if not self.auto_fit:
            return self.scale, self.cx, self.cy
        xs, ys = [], []
        for it in self._items:
            if not it.get("bbox", True):
                continue
            if "cam" in it:
                xs.append(it["cam"][:, 0])
                ys.append(it["cam"][:, 1])
        if not xs:
            return self.scale, self.cx, self.cy
        all_x = np.concatenate(xs)
        all_y = np.concatenate(ys)
        xmin, xmax = float(all_x.min()), float(all_x.max())
        ymin, ymax = float(all_y.min()), float(all_y.max())
        span_x = max(1e-3, xmax - xmin)
        span_y = max(1e-3, ymax - ymin)
        avail_w = self.width * (1.0 - 2.0 * self.margin_frac)
        avail_h = self.height * (1.0 - 2.0 * self.margin_frac)
        sc = min(avail_w / span_x, avail_h / span_y)
        cx = self.width / 2.0 - ((xmin + xmax) / 2.0) * sc
        cy = self.height / 2.0 + ((ymin + ymax) / 2.0) * sc
        return sc, cx, cy

    def project_point(self, p3d):
        """Proyecta un punto 3D (en coordenadas locales actuales de la pila M) a píxeles (sx, sy)
        usando el último viewport calculado por render_png()."""
        if self._last_vp is None:
            sc, cx, cy = self._compute_viewport()
        else:
            sc, cx, cy = self._last_vp
        cam = self._to_cam([p3d])[0]
        return (float(cx + cam[0] * sc), float(cy - cam[1] * sc))

    def render_png(self, png_path, bg=None):
        sc, cx, cy = self._compute_viewport()
        self._last_vp = (sc, cx, cy)
        self._items.sort(key=lambda it: it["sort"])

        parts = []
        if bg:
            parts.append(f'<rect width="{self.width}" height="{self.height}" fill="{bg}"/>')

        for it in self._items:
            k = it["kind"]
            if k == "poly":
                c = it["cam"]
                sx = cx + c[:, 0] * sc
                sy = cy - c[:, 1] * sc
                pts_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(sx, sy))
                op = f' fill-opacity="{it["opacity"]:.2f}"' if it["opacity"] < 0.99 else ""
                if it["stroke"]:
                    st = f' stroke="{it["stroke"]}" stroke-width="{it["stroke_w"]:.2f}" stroke-linejoin="round"'
                else:
                    st = ' stroke="none"'
                parts.append(f'<polygon points="{pts_str}" fill="{it["fill"]}"{op}{st}/>')
            elif k == "line":
                c = it["cam"]
                x0, y0 = cx + c[0, 0] * sc, cy - c[0, 1] * sc
                x1, y1 = cx + c[1, 0] * sc, cy - c[1, 1] * sc
                dash = ' stroke-dasharray="6,4"' if it["dashed"] else ""
                op = f' stroke-opacity="{it["opacity"]:.2f}"' if it["opacity"] < 0.99 else ""
                parts.append(
                    f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
                    f'stroke="{it["color"]}" stroke-width="{it["width"]:.2f}" stroke-linecap="round"{dash}{op}/>'
                )
            elif k == "polyline":
                c = it["cam"]
                sx = cx + c[:, 0] * sc
                sy = cy - c[:, 1] * sc
                pts_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(sx, sy))
                tag = "polygon" if it["closed"] else "polyline"
                op = f' stroke-opacity="{it["opacity"]:.2f}"' if it["opacity"] < 0.99 else ""
                parts.append(
                    f'<{tag} points="{pts_str}" fill="none" stroke="{it["color"]}" '
                    f'stroke-width="{it["width"]:.2f}" stroke-linejoin="round" stroke-linecap="round"{op}/>'
                )
            elif k == "plane_text":
                p0, pu, pv = it["p0"], it["pu"], it["pv"]
                x0, y0 = cx + p0[0] * sc, cy - p0[1] * sc
                xu, yu = cx + pu[0] * sc, cy - pu[1] * sc
                xv, yv = cx + pv[0] * sc, cy - pv[1] * sc
                a, b = xu - x0, yu - y0
                c_m, d_m = xv - x0, yv - y0
                wt = ' font-weight="bold"' if it["bold"] else ""
                txt = xml_escape(it["text"])
                parts.append(
                    f'<text x="0" y="0" transform="matrix({a:.3f},{b:.3f},{c_m:.3f},{d_m:.3f},{x0:.1f},{y0:.1f})" '
                    f'fill="{it["color"]}" font-family="DejaVu Sans, sans-serif" font-size="{it["size_mm"]:.3f}" '
                    f'text-anchor="{it["anchor"]}" dominant-baseline="central"{wt}>{txt}</text>'
                )
            elif k == "badge":
                p = it["p"]
                x = cx + p[0] * sc + it["dx_px"]
                y = cy - p[1] * sc + it["dy_px"]
                fpx = it["font_px"]
                txt = xml_escape(it["text"])
                w = max(28, len(it["text"]) * fpx * 0.64 + 16)
                h = fpx + 7
                parts.append(
                    f'<g>'
                    f'<rect x="{x - w/2 - 1.2:.1f}" y="{y - h/2 - 1.2:.1f}" width="{w+2.4:.1f}" height="{h+2.4:.1f}" rx="4" fill="#FFFFFF"/>'
                    f'<rect x="{x - w/2:.1f}" y="{y - h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3.2" fill="{it["bg"]}"/>'
                    f'<text x="{x:.1f}" y="{y + 0.5:.1f}" fill="#FFFFFF" font-family="DejaVu Sans, sans-serif" '
                    f'font-size="{fpx}" font-weight="bold" text-anchor="middle" dominant-baseline="central">{txt}</text>'
                    f'</g>'
                )
            elif k == "lego_arrow":
                c = it["cam"]
                x0, y0 = cx + c[0, 0] * sc, cy - c[0, 1] * sc
                x1, y1 = cx + c[1, 0] * sc, cy - c[1, 1] * sc
                dx, dy = x1 - x0, y1 - y0
                L_arr = math.hypot(dx, dy)
                if L_arr >= 6.0:
                    ux, uy = dx / L_arr, dy / L_arr
                    nx, ny = -uy, ux
                    hw = it["shaft_w"]
                    ah = min(it["head_size"], L_arr * 0.45)
                    aw = hw * 2.65
                    bx, by = x1 - ux * ah, y1 - uy * ah
                    poly = [
                        (x0 + nx * hw, y0 + ny * hw),
                        (bx + nx * hw, by + ny * hw),
                        (bx + nx * aw, by + ny * aw),
                        (x1, y1),
                        (bx - nx * aw, by - ny * aw),
                        (bx - nx * hw, by - ny * hw),
                        (x0 - nx * hw, y0 - ny * hw),
                    ]
                    pstr = " ".join(f"{px:.1f},{py:.1f}" for px, py in poly)
                    parts.append(
                        f'<g>'
                        f'<polygon points="{pstr}" fill="#FFFFFF" stroke="#FFFFFF" stroke-width="4.2" stroke-linejoin="round"/>'
                        f'<polygon points="{pstr}" fill="{it["color"]}" stroke="#7A0E12" stroke-width="1.2" stroke-linejoin="round"/>'
                        f'</g>'
                    )

        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}">\n'
            + "\n".join(parts) + "\n</svg>\n"
        )
        os.makedirs(os.path.dirname(os.path.abspath(png_path)), exist_ok=True)
        svg_path = png_path.replace(".png", ".svg")
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(svg)
        subprocess.run(["rsvg-convert", "-o", png_path, svg_path], check=True)
        os.remove(svg_path)
